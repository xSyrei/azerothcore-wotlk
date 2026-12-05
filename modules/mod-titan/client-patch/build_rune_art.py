#!/usr/bin/env python3
"""Build the Emberforge_Runes addon's Art.lua (each rune's colours and words) and the pieces of the first design's art
still drawn (KEPT: the Soft glow; the rune button's ring), from the "Legendary Rune Panel" mockup. The redesigned
panel's own pieces are build_rune_ui.py's (Art/Ui*.tga); the bake below still paints the first design's cards,
medallions and labels, but only KEPT is written.

The mockup draws everything on a canvas; rune_art/bake.js runs its own drawing code (paintCard, the medallion, the
glows, its lettering) in headless Chromium, one PNG a piece, and this script brings each to a power-of-two size (the
3.3.5a client loads nothing else) as a BLP (large, painted: the cards, the medallion cores, the labels) or a TGA
(small or sharp: the glows, the ring pieces, the buttons). Art.lua tells the addon each rune's colours and words and
where each piece sits in its texture.

The runes' card words and glyphs are here (RUNES): the runes the server builds (the first draft's twenty placeholders
are gone). Fonts: Cinzel and Alegreya Sans (SIL Open
Font License, AddOns/Emberforge_Runes/Fonts/).

Usage: python3 build_rune_art.py
"""

import base64
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'models'))

from PIL import Image  # noqa: E402

import blp  # noqa: E402

ADDON = HERE / 'AddOns' / 'Emberforge_Runes'
OUT = ADDON / 'Art'
FONTS = ADDON / 'Fonts'

# A theme from one colour, the way the mockup's Fel and Arcane themes sit about theirs.
def mix(rgb, to, k):
    return tuple(round(c + (t - c) * k) for c, t in zip(rgb, to))


def css(rgb):
    return ','.join(str(c) for c in rgb)


def hexa(rgb):
    return '#' + ''.join(f'{c:02x}' for c in rgb)


def theme(rgb):
    hue = tuple(min(255, round(c * 1.12 + 20)) for c in rgb)
    return {'rgb': css(rgb), 'hot': css(mix(rgb, (255, 255, 255), 0.65)), 'hue': hexa(hue),
            'inner': hexa(mix(rgb, (255, 255, 255), 0.82)),
            'core': f'rgba({css(tuple(round(c * 0.5) for c in rgb))},0.9)',
            'ink': css(mix(rgb, (255, 255, 255), 0.9)), 'muted': css(mix(rgb, (215, 210, 220), 0.6)),
            'card': hexa(mix(rgb, (232, 232, 232), 0.75)), 'from': hexa(mix(rgb, (160, 160, 160), 0.6)),
            'deep': hexa(tuple(round(c * 0.07) for c in rgb))}


# The mockup's own two themes.
ARCANE = {'rgb': '185,140,255', 'hot': '235,215,255', 'hue': '#c79bff', 'inner': '#efe0ff',
          'core': 'rgba(120,70,220,0.9)', 'ink': '241,230,255', 'muted': '203,184,230', 'card': '#ddd0f0',
          'from': '#a996c8', 'deep': '#12062a'}
FEL = {'rgb': '110,235,80', 'hot': '214,255,196', 'hue': '#8cff6a', 'inner': '#e2ffd6', 'core': 'rgba(40,150,30,0.9)',
       'ink': '236,255,228', 'muted': '184,222,170', 'card': '#d6f0cc', 'from': '#94bd88', 'deep': '#061a0a'}

# Each rune: (id, colour or theme, school, card text, "From your ...", glyph: a 24-point line drawing).
RUNES = [
    (21, FEL, 'Fel · Havoc & Demonology', 'Your strikes and your demon build Fel Command. At 5, Throw Glaive hurls '
     'a volley of Chaos Bolts.', 'Throw Glaive, Chaos Strike and your demon',
     'M3 3c0 6 3.5 9 9 9s9-3 9-9M5.5 16c2 2.6 4.2 3.8 6.5 3.8s4.5-1.2 6.5-3.8c-2-2.4-4.2-3.6-6.5-3.6S7.5 13.6 5.5 '
     '16ZM12 14.6v2.8'),
    (22, (255, 222, 140), 'Holy · Consecration', 'Consecration becomes a sanctuary that follows you: a damage aura, '
     'a defensive zone or a source of healing.', 'Consecration',
     'M12 3v4M12 17v4M3 12h4M17 12h4M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1'
     'M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1'),
    (23, (95, 170, 255), 'Lightning · Stormbound',
     'Lightning Bolt charges your Lightning Shield; Earth Shock releases it.',
     'Lightning Bolt, Lightning Shield and Earth Shock',
     'M13 2 5 13h6l-1 9 8-12h-6l1-8ZM3 8l3 2-3 3M21 8l-3 2 3 3'),
    (24, (120, 160, 255), 'Protection · Thunder',
     'Thunder Clap charges you; Shield Slam echoes it.',
     'Thunder Clap and Shield Slam',
     'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6ZM13 7l-4 6h4l-2 5'),
    (25, (70, 215, 210), 'Restoration · Wellspring',
     'Your heals on the tank fill a Wellspring; Chain Heal pours it out.',
     'Chain Heal and Riptide',
     'M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-4 3-6 6-10ZM8 14c2 2 6 2 8 0'),
    (26, (90, 225, 140), 'Mistweaver · Jade Mist',
     'Every heal you weave into Soothing Mist spills to the next ally.',
     'Soothing Mist',
     'M4 9c3-3 6-3 8 0s5 3 8 0M4 15c3-3 6-3 8 0s5 3 8 0'),
    (27, (150, 200, 235), 'Frost, Unholy & Blood · Grave',
     'Three strikes lay three Graves beneath your enemy.',
     'Icy Touch, Plague Strike and Blood Strike',
     'M12 3a6 6 0 0 0-6 6c0 2.4 1.2 3.8 2 4.6V17h8v-3.4c.8-.8 2-2.2 2-4.6a6 6 0 0 0-6-6ZM10 10h.01M14 10h.01M9 21h6M1'
     '0 17v4M14 17v4'),
    (28, (235, 70, 60), 'Arms & Fury · Onslaught',
     'Mortal Strike cuts a wake; your next strike rips it open.',
     'Mortal Strike or Bloodthirst',
     'M4 20 20 4M14 4h6v6M4 14l6 6M7 11l6 6'),
    (29, (255, 200, 90), 'Holy & Retribution · Dawn',
     'Every echo of your strikes heals beside your vow and burns your mark.',
     'Crusader Strike and Holy Shock',
     'M3 18h18M6 18a6 6 0 0 1 12 0M12 6V3M5.6 9.6 3.5 7.5M18.4 9.6l2.1-2.1M12 12v3'),
    (30, (170, 110, 235), 'Shadow · Congregation',
     'Mind Flay calls hollow echoes; Mind Blast commands them.',
     'Mind Flay and Mind Blast',
     'M12 3c-3 0-5 2.5-5 6v10l2-2 3 3 3-3 2 2V9c0-3.5-2-6-5-6ZM10 10h.01M14 10h.01'),
    (31, (120, 200, 240), 'Fire & Frost · Shattered Sun',
     'Fire embeds burning shards; frost shatters them in a burst.',
     'Your fire and frost spells',
     'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2'),
    (32, (170, 100, 255), 'Rogue · Spectral Blade',
     'Eviscerate calls a phantom assassin that strikes again.',
     'Eviscerate and your combo points',
     'M4 20 15 9M15 9l5-5-1 6-4-1ZM6 14l4 4'),
    (33, (110, 220, 120), 'Hunter · Wild Hunt',
     'Kill Command and Multi-Shot unleash spectral copies of your pet on the pack.',
     'Kill Command, Multi-Shot and your pet',
     'M4 18l3-9 3 3 2-6 2 6 3-3 3 9Z'),
    (34, (120, 150, 255), 'Arcane · Arcane Mind',
     'Arcane Blast builds Insight; Arcane Missiles spends it in a volley.',
     'Arcane Blast and Arcane Missiles',
     'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12ZM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z'),
    (35, (130, 205, 255), 'Frost · Splintered Crown',
     'Frostbolt forms Icicles that strike on their own.',
     'Frostbolt',
     'M4 20 14 10M14 10l6-6-2 7-4-1ZM8 4l2 5M16 16l4 2'),
    (36, (255, 140, 60), 'Fire · Phoenix Wake',
     'Pyroblast leaves an Ember; Fire Blast calls a phoenix diving onto it.',
     'Pyroblast and Fire Blast',
     'M3 10c4 0 6 2 9 6 3-4 5-6 9-6-2 4-5 8-9 10-4-2-7-6-9-10ZM12 4v5'),
    (37, (205, 120, 255), 'Arcane · Astral Horizon',
     'Arcane Barrage sets an Arcane Orb loose that fires on its own.',
     'Arcane Barrage',
     'M12 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0M2 15c6-5 14-9 20-5'),
    (38, (255, 205, 110), 'Holy · Guiding Light',
     'Prayer of Mending places a healing star that grows on the tank.',
     'Prayer of Mending, Flash Heal and Greater Heal',
     'M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5Z'),
    (39, (150, 160, 255), "Arcane · Elune's Guardian",
     'Starfire calls lunar owls that dive on your enemies.',
     'Starfire',
     'M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9ZM9 11h.01M15 11h.01'),
    (40, (255, 170, 90), 'Nature & Arcane · Convergence',
     'Wrath and Starfire in turn: Sunlight, a collision, Moonlight, a flare.',
     'Wrath and Starfire',
     'M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0M12 2v3M12 19v3M2 12h3M19 12h3'),
    (41, (230, 180, 90), "Physical · Ursoc's Champion",
     'Barkskin in Bear Form raises a guard; Maul answers with what it took.',
     'Bear Form, Barkskin and Maul',
     'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6ZM9 10h.01M15 10h.01'),
    (42, (230, 185, 95), 'Physical · Duelist',
     'Sabre Slash, Pistol Shot and Broadside: steel, shot and explosions.',
     'Sinister Strike',
     'M4 20 16 8M14 6l4 4M18 4l2 2M6 12h6l2-2'),
    (43, (90, 200, 255), 'Nature · Stormreaver',
     'Stormstrike and Lava Lash feed each other; your swings and Flame Shock keep resetting them.',
     'Stormstrike, Lava Lash and Lightning Shield',
     'M13 2 4 14h7l-1 8 9-12h-7Z'),
    (44, (255, 125, 55), "Fire · Ember's Wrath",
     'Your Fire Blast, in Cat Form too, ignites your bleeds into Cinder Wounds.',
     'Cat Form, Fire Blast, Rake or Rip',
     'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11ZM9 15l2-3 2 3'),
    (45, (140, 210, 245), 'Frost · Whitefang',
     'Your Icy Touch, in Cat Form too, marks the prey; Shred or Mangle shatters it.',
     'Cat Form, Icy Touch, Shred or Mangle',
     'M12 2v20M4 6l16 12M20 6 4 18M9 3l3 3 3-3M9 21l3-3 3 3'),
    (46, (225, 60, 70), 'Shadow · Red Communion',
     'Blood Boil links the pack to you; Blood Strike and Sanguine Recall take their blood back.',
     'Blood Boil and Blood Strike',
     'M12 3c3 5 6 8 6 11a6 6 0 0 1-12 0c0-3 3-6 6-11ZM4 20h16'),
    (47, (215, 165, 75), 'Nature · Primal Worldwarden',
     'A Worldheart Totem follows you; your Shocks command it, Stormstrike echoes them.',
     'Earth, Flame or Frost Shock',
     'M8 21h8M9 21V5h6v16M7 5h10M10 9h4M10 13h4'),
    (48, (170, 110, 240), 'Shadowflame · Black Covenant',
     'Your Voidwalker becomes Covenant Armor; Covenant Lash and Soul Siphon hold the line.',
     'Summon Voidwalker and Searing Pain',
     'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6ZM12 8v8M8 12h8'),
    (49, (150, 90, 220), 'Shadow · Hungering Rift',
     'Shadow Bolt on your Corruption, or a Seed bursting, opens Rifts that lash the pack.',
     'Shadow Bolt, Corruption and Seed of Corruption',
     'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10ZM12 11v2'),
    (50, (130, 200, 255), 'Frost · Howling North',
     'Howling Blast calls the Northwind gale over the pack; Obliterate at its peak unleashes the Howling Storm.',
     'Howling Blast, Obliterate and Frost Strike',
     'M3 8h11a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h8'),
    (51, (240, 200, 110), 'Marksmanship · Trueshot',
     'Steady Shot and Arcane Shot build Aim; Trueshot spends it in one piercing shot.',
     'Aimed Shot, Steady Shot and Arcane Shot',
     'M3 12h18M17 8l4 4-4 4M8 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0'),
    (52, (225, 70, 80), 'Holy · Scarlet Benediction',
     'One big heal releases every Echo at once; every fifth, a Crimson Burst.',
     'Holy Shock, Power Word: Shield, Renew and your direct heals',
     'M12 20v-6M12 14c-4 0-6-3-6-7 3 0 6 2 6 5 0-3 3-5 6-5 0 4-2 7-6 7z'),
    (53, (110, 220, 120), 'Restoration · Evergrove',
     'Rejuvenation stacks three deep, and finds the injured on its own.',
     'Rejuvenation, Swiftmend and Wild Growth',
     'M12 21V9M12 13l-5-4M12 11l5-5M7 9a3 3 0 1 1 0-.1M17 6a3 3 0 1 1 0-.1M12 9a3 3 0 1 1 0-.1'),
    (54, (170, 180, 200), 'Protection · Iron Reckoning',
     'Shield Block takes the blows; Shield Slam gives them back.',
     'Shield Block and Shield Slam',
     'M12 3l7 3v6c0 5-3 8-7 9-4-1-7-4-7-9V6zM8 12h8M12 8v8'),
    (55, (215, 60, 50), 'Arms & Fury · Crimson Tempo',
     'Every different blow is a Beat; at four, Mortal Strike breaks over the pack.',
     'Mortal Strike or Bloodthirst and your other blows',
     'M4 18 10 6l4 8 6-10M3 21h18'),
    (56, (120, 200, 80), 'Unholy · Festering Host',
     'Your diseases raise Festering Husks; Death Coil bursts them together.',
     'Scourge Strike and Death Coil',
     'M12 3a5 5 0 0 0-5 5v3l-2 3h14l-2-3V8a5 5 0 0 0-5-5ZM9 17v4M15 17v4M12 17v4'),
    (57, (110, 235, 80), 'Havoc · Returning Glaive',
     'Bury the glaive, charge it with Chaos Strike, tear it back through them all.',
     'Throw Glaive and Chaos Strike',
     'M4 12c4-6 12-6 16 0-4 6-12 6-16 0ZM12 9v6M3 12h3M18 12h3'),
    (58, (190, 40, 40), 'Arms · Condemned',
     'Rend condemns, every blow carves a Wound; at five, the axe falls at any health.',
     'Rend, Mortal Strike and Execute',
     'M6 3v18M6 4c6 0 10 2 12 6-4 0-8 1-12 3'),
    (59, (255, 215, 120), 'Retribution · Final Verdict',
     'Your strikes stoke Zeal; Judgement spends it all on the Verdict.',
     'Crusader Strike, Divine Storm, Exorcism and Judgement',
     'M7 4h10v5H7zM12 9v12M8 21h8'),
    (63, (90, 220, 170), 'Windwalker · Rising Dragon',
     'Never strike the same way twice; at five Coils, Rising Sun Kick sets the dragon loose.',
     'Your Windwalker strikes and Rising Sun Kick',
     'M5 19c3-1 4-4 3-7s1-6 4-7c3 1 4 4 2 7s0 6 4 6M14 5l2-2'),
    (60, (255, 205, 110), 'Protection · Sworn Aegis',
     "Carry your party's blows; Avenger's Shield returns them as wards.",
     "Holy Shield and Avenger's Shield",
     'M12 3l7 3v6c0 5-3 8-7 9-4-1-7-4-7-9V6zM12 8v8M9 11h6M5 20l2-2M19 20l-2-2'),
    (61, (255, 120, 50), 'Destruction · Ashen Pyre',
     'Immolate raises the Pyre, Incinerate stokes it, Conflagrate breaks it open.',
     'Immolate, Incinerate and Conflagrate',
     'M12 3c2 3 5 5 5 9a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3 0-5 1-8ZM5 21h14M8 18l-2 3M16 18l2 3'),
    (62, (200, 215, 240), 'Discipline · Silver Aegis',
     'Breaking shields light Vigils; Penance spends them in a Silver Nova.',
     'Power Word: Shield and Penance',
     'M12 3l7 3v6c0 5-3 8-7 9-4-1-7-4-7-9V6zM12 7v10M7 12h10M8.5 8.5l7 7M15.5 8.5l-7 7'),
    (64, (170, 110, 235), 'Vengeance · Soul Reliquary',
     'Tear the souls out of the pack, keep them circling you, eat them when it hurts.',
     'Shear and Soul Cleave',
     'M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0M12 3a3 3 0 0 1 0 4M21 12a3 3 0 0 1-4 0M12 21a3 3 0 0 1 0-4M3 12a3 3 0 0 '
     '1 4 0'),
    (65, (165, 95, 235), 'Shadow · Thousand Whispers',
     'Your pain whispers in every mind; Mind Blast breaks them in a psychic tide.',
     'Shadow Word: Pain, Mind Sear and Mind Blast',
     'M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M12 12m-6 0a6 6 0 1 0 12 0M12 12m-9 0a9 9 0 0 1 18 0'),
    (66, (255, 230, 150), 'Holy & Restoration · Seraphic Form',
     'Every critical heal lights a feather; spread the wings and bathe the group in light.',
     'Guardian Spirit or Tree of Life, and your critical heals',
     'M12 6v12M12 9C9 5 5 5 3 7c2 0 4 1 5 3-2 0-4 1-5 3 3 0 6-1 9-4ZM12 9c3-4 7-4 9-2-2 0-4 1-5 3 2 0 4 1 5 3-3 '
     '0-6-1-9-4Z'),
    (82, (120, 215, 190), 'Windwalker · Spirit Triad',
     'Your AoE strikes call Fire, Storm and Earth; the third to arrive bursts with you.',
     'Fists of Fury, Spinning Crane Kick and Whirling Dragon Punch',
     'M12 4m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M5 17m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M19 17m-2 0a2 2 0 1 0 4 0a2 2 0 '
     '1 0-4 0M11 6 6 15M13 6l5 9M7 17h10'),
    (83, (150, 90, 230), 'Shadow · Void Knight',
     'Swing, spell, swing, spell: every blow readies a shadow spell; every fifth, Mind Blast rends.',
     'Your swings, Mind Blast and Shadow Word: Pain',
     'M5 19 15 9M15 9l4-6-6 4ZM7 13l4 4M4 20l2-2M17 14c2 1 3 3 3 5M14 17c1 1 2 2 2 4'),
    (73, (255, 110, 40), 'Elemental · Magma Heart',
     'Your lightning fills a molten heart; Lava Burst erupts it into a pool that spreads your Flame Shock.',
     'Flame Shock, Chain Lightning and Lava Burst',
     'M3 21l6-10h6l6 10ZM9 11l3-5 3 5M12 6V3M8 4l1 2M16 4l-1 2M7 17h10'),
    (74, (140, 220, 70), 'Demonology · Infernal Legion',
     'Every bolt calls a Wild Imp; Soul Fire, quicker for each, hurls the legion into the blast.',
     'Shadow Bolt and Soul Fire',
     'M7 4l2 4M17 4l-2 4M12 8a5 5 0 1 0 0 10 5 5 0 0 0 0-10ZM10 12h.01M14 12h.01M10 15h4M5 20l2-2M19 20l-2-2'),
    (75, (255, 225, 140), 'Holy · Penitent Flame',
     'Holy Fire lights a penitent flame, every Smite fans it, the next Holy Fire absolves it.',
     'Holy Fire and Smite',
     'M12 3c2 3 5 5 5 9a5 5 0 0 1-10 0c0-4 3-6 5-9ZM12 10v6M9.5 12.5h5M6 21h12'),
    (79, (150, 90, 220), 'Affliction · Soul Harvest',
     'Your afflictions tear the soul out of what they touch; Drain Soul reaps what they gathered.',
     'Corruption, Unstable Affliction and Drain Soul',
     'M6 21c0-6 3-11 9-14M15 7c2-2 5-3 6-2-1 3-4 5-7 5M9 14c-2-1-4-1-5 1M12 3m-1 0a1 1 0 1 0 2 0a1 1 0 1 0-2 0'),
    (80, (110, 235, 80), 'Havoc · Fel Barrage',
     'Your glaives hang over the enemy and rain fel fire; Eye Beam sets them screaming.',
     'Throw Glaive and Eye Beam',
     'M12 3l3 3-3 3-3-3zM5 6h4M15 6h4M8 13l-1 3M12 12v4M16 13l1 3M7 19l-1 2M12 18v3M17 19l1 2'),
    (81, (120, 190, 255), 'Battlemage · Spellblade',
     'Every spell stays in the steel; your swings charge it, your next spell lets it out.',
     'Fire Blast, Arcane Explosion or Frost Nova, and your swings',
     'M4 20l11-11M13 5l6 6-2 2-6-6zM5 15l4 4M19 17v4M17 19h4M17 4l1-1M21 8l1-1'),
    (67, (120, 215, 90), 'Assassination · Venomweaver',
     'Every poison leaves Toxin in the wound; Envenom bursts it, and the cloud poisons the pack.',
     'Mutilate, Envenom and your poisons',
     'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11ZM9 14a3 3 0 0 0 3 3M4 20l3-2M20 20l-3-2'),
    (68, (140, 110, 220), 'Subtlety · Nightmantle',
     'Gather the shadows with your Backstabs; in the mantle, every Ambush calls a clone that strikes with you.',
     'Ambush, and Backstab or Hemorrhage',
     'M12 3a9 9 0 1 0 9 9 7 7 0 1 1-9-9ZM8 14l3 3M16 14l-3 3M12 17v4'),
    (69, (190, 200, 215), 'Arms & Fury · Tempest of Steel',
     'Whirlwind leaves a cyclone of steel drifting through the pack; Cleave whips it into a frenzy.',
     'Whirlwind, and Heroic Strike or Cleave',
     'M4 6h14a3 3 0 1 1-3 3M3 11h16a3 3 0 1 1-3 3M6 16h9a2 2 0 1 1-2 2M12 3l1 2M8 20l1 1'),
    (76, (255, 215, 120), 'Holy · Exorcist',
     'Every Exorcism hallows the ground; Judgement bursts it with light under all of them.',
     'Exorcism, Judgement and Holy Wrath',
     'M12 3v6M9 6h6M5 18c2-3 4.5-4.5 7-4.5s5 1.5 7 4.5M3 21h18M7 21l1-3M17 21l-1-3M12 13.5v-2'),
    (77, (120, 200, 235), 'Frost & Unholy · Deathcaller',
     'Your diseases raise the dead; Death Coil hurls them and they leap on to the next.',
     'Death Coil, Icy Touch and your diseases',
     'M12 4c-3 0-5 2.5-5 5.5 0 2 1 3.5 2 4.5v3h6v-3c1-1 2-2.5 2-4.5C17 6.5 15 4 12 4ZM10 10h.01M14 10h.01'
     'M10 20h4M4 8l2 1M20 8l-2 1'),
    (78, (130, 210, 90), 'Nature · Thornstorm',
     'Your swarm spreads thorns through the pack; Hurricane tears them all out.',
     'Moonfire, Insect Swarm and Hurricane',
     'M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M12 4c4 0 7 3 7 7M20 12c0 4-3 7-7 7M12 20c-4 0-7-3-7-7M4 12c0-4 3-7 '
     '7-7M18 4l1 2M20 18l-2 1M6 20l-1-2M4 6l2-1'),
]

# The runes the panel builds (their build view: the medallion, the slots, the options): the mockup's words for them.
# core: the build view's line (**bold** in the rune's ink); asks: each slot's question; texts and abilities: each
# option's words and its small line; icons: each option's drawing (the mockup's).
BUILT = {
    21: {
        'core': 'Your strikes and your demon build **Fel Command**. At 5, Throw Glaive becomes **Chaos Bolt Volley**: '
                'the glaive and 3 Chaos Bolts.',
        'slots': ['Invocation', 'Manifestation', 'Adaptation'],
        'asks': ['How you build Fel Command', 'What your Chaos Bolt Volley does', 'What your pact brings'],
        'texts': [
            'Your demon grants Fel Command twice as often.',
            'Metamorphosis grants 5 Fel Command.',
            'Shadow Bolt and Incinerate grant 2 each.',
            'The volley fires 2 more bolts.',
            "Critical bolts cut Throw Glaive's cooldown.",
            'The volley calls a Felguard for 8 sec.',
            'In Metamorphosis your demon is tougher and cleaves.',
            'The volley calls a Fel Imp for each bolt.',
            '2 more bolts, 3% of your health each.',
        ],
        'abilities': [
            'Your demon',
            'Metamorphosis',
            'Shadow Bolt · Incinerate',
            'Throw Glaive',
            'Throw Glaive',
            'Felguard',
            'Your demon',
            'Imps',
            'Health',
        ],
        'icons': [
            'M4 5c0 6 3 9 8 9s8-3 8-9M8 18h8M10 21h4',
            'M3 3c0 6 3.5 9 9 9s9-3 9-9M12 12v9',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M9 10h.5M14.5 10h.5M9 15c2 1.5 4 1.5 6 0',
            'M12 2 15 9 22 12 15 15 12 22 9 15 2 12 9 9Z',
            'M5 19 12 5l7 14M8 13h8',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M5 19 19 5M9 5h10v10',
            'M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-4 3-6 6-10Z',
        ],
    },
    22: {
        'core': 'Consecration becomes **Sanctified Paragon**: an aura that follows you within 8 yards at a whole '
                'Consecration tick, more for each enemy in it, for 1% of your base mana a second. Cast Consecration '
                'to turn it on or off.',
        'slots': ['Presence', 'Manifestation', 'Covenant'],
        'asks': ['How your sanctuary covers the ground', 'Damage, healing or protection',
                 'Threat, control or upkeep'],
        'texts': [
            'The aura reaches 12 yards instead of 8, and each other enemy in it adds 8% instead of 5%.',
            'The aura shrinks to 4 yards, but moving leaves sanctified footsteps for 2 sec that tick like the aura. An '
            'enemy is hit once a tick, however many it stands in.',
            "Standing still for 3 sec raises the aura's damage, healing and shields by 10% until you move.",
            'After Charge, the aura reaches 4 yards farther for 4 sec and its next tick is 15% stronger, once every 12 '
            'sec.',
            'Divine Shield while the aura is on makes its next 3 seconds cost no mana, once every 60 sec.',
            'Damage: each tick on an enemy raises its damage taken from your aura by 3%, up to 15%. Lost 2 sec after '
            'it leaves the aura.',
            'Healing: the aura no longer deals damage. Each second it heals every injured party member in range.',
            "Protection: the aura no longer deals damage. Every 5 sec it shields a nearby party member for 5 ticks' "
            "worth. One shield at a time.",
            "Damage: Judgment's bonus in the aura is a whole tick instead of half. The aura keeps dealing damage.",
            'Healing: the aura no longer deals damage; each second it heals every injured party member in range '
            'for 75% of a support pulse, and your Flash Heal on the most injured heals 30% more, once every 8 sec.',
            "The aura's damage generates 50% more threat. Needs a damaging Manifestation (Sanctified Condemnation "
            'or Radiant Judgment).',
            'An enemy hit by 3 ticks in a row has its movement speed reduced by 15% while it stays in the aura. Needs '
            'a damaging Manifestation (Sanctified Condemnation or Radiant Judgment).',
            'The aura costs 0.75% of your base mana a second instead of 1%.',
            "Holy Shock's second heal also shields its ally for 20% of that heal for 4 sec, once every 8 sec.",
            "Shield of Righteousness's shield in the aura is 4% of your maximum health instead of 3%.",
        ],
        'abilities': [
            'Radius',
            'Footsteps',
            'Standing still',
            'Charge',
            'Divine Shield',
            'Condemnation',
            'Healing',
            'Shields',
            'Judgment',
            'Flash Heal',
            'Threat',
            'Slow',
            'Mana',
            'Holy Shock',
            'Shield of Righteousness',
        ],
        'icons': [
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
            'M8 20c-2 0-3-2-2-4l2-4M16 12c2 0 3-2 2-4l-2-4M9 9h.5M15 15h.5',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6ZM9 12h6',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
            'M12 2v20M8 6h8M6 12h12',
            'M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10ZM12 9v6M9 12h6',
            'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 7v10M7 12h10',
            'M12 2v20M8 6h8M6 12h12',
            'M12 2v20M8 6h8M6 12h12',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-4 3-6 6-10Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
        ],
    },
    23: {
        'core': '**Lightning Bolt** and **Chain Lightning** charge your **Lightning Shield** (up to 9); **Earth '
                'Shock** releases every charge above 3 as **Fulmination**, stronger for each one. Lightning Bolt arcs '
                'to a second enemy.',
        'slots': ['Bolt', 'Shield', 'Release'],
        'asks': ['How the bolt charges', 'What the shield holds', 'How it is released'],
        'texts': [
            'Lightning Bolt becomes Ball Lightning: a slow orb that zaps the nearest enemy within 8 yards for 10% of '
            'your power every 0.5 sec on its way, then bursts for 38% of your power on its target and half that on '
            'every other enemy within 8 yards. It adds 2 charges.',
            'Lightning Bolt has a 25% chance to strike its target again for half its damage, adding a charge.',
            'Lightning Bolt deals 20% more, and its arc strikes 2 enemies for 40% each.',
            'Chain Lightning adds 1 more charge for each enemy it hits.',
            'Lightning Bolt adds 2 charges (4 cast instantly); each stack of Maelstrom Weapon it spends adds one more.',
            'At 6 charges or more, your Lightning Shield zaps an enemy within 10 yards every 2 sec in combat for 30% '
            'of your power, spending nothing.',
            'A charge gained while your shield is full is released at once at your target, for 40% of your power.',
            'Earth Shock (or Storm Lance) leaves a Lightning Rod on its target for 6 sec: your Lightning Bolts at it '
            'add 1 more charge.',
            'Each charge above 3 gives you 3% more Nature damage.',
            'In combat, your shield gains a charge every 3 sec.',
            'Earth Shock becomes Storm Lance: a lance 30 yards long that strikes its target for 20% of your power plus '
            '10% for each charge you hold, and up to 4 others in its line for a quarter of that. It spends no '
            'charges.',
            'Fulmination deals 20% more, and arcs to 2 more enemies within 10 yards for 30% of it.',
            'Fulmination leaves 40% of its damage again as Nature damage over 6 sec on its target.',
            "Your Lightning Shield holds up to 12 charges, and Full Charge's Fulmination deals 75% more instead of "
            '50%.',
            'Releasing 5 charges or more makes your next Lightning Bolt instant (2 charges).',
        ],
        'abilities': [
            'Replaces',
            '25%',
            '2 arcs',
            'Chain Lightning',
            'Maelstrom',
            '6 charges',
            'Full',
            'Rod',
            'Nature',
            'Battery',
            'Replaces',
            '2 more',
            'Aftershock',
            '12 charges',
            'Instant',
        ],
        'icons': [
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M4 12c3-6 5-6 8 0s5 6 8 0',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
            'M12 2v14M9 5h6M12 16l-4 6M12 16l4 6',
            'M11 11m-7 0a7 7 0 1 0 14 0a7 7 0 1 0-14 0M11 11h.01',
            'M7 4h10v17H7ZM10 2h4M10 11l3-3v3l-3 3',
            'M4 12h14M14 7l5 5-5 5',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M3 18c3-4 5-4 9 0s6 4 9 0M7 12l2-4 2 4 2-4 2 4',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
        ],
    },
    24: {
        'core': '**Attacks you dodge, parry or block** charge **Thunder**; **Revenge** and **Thunder Clap** '
                'release it as **Thunder Ward** and a **Thunder Strike**.',
        'slots': ['Charge', 'Release', 'Resonance'],
        'asks': ['What charges the thunder', 'How it is released', 'What the thunder leaves'],
        'texts': [
            'Stormstep is 5% more dodge and parry each instead of 3%.',
            'A blocked attack charges 22% of the blow instead of 13%.',
            'Thunder Clap charges Thunder with 2% of your maximum health before it releases.',
            "Each Lightning Shield orb an enemy's hit takes charges Thunder with 1% of your maximum health, once "
            "every 3 sec.",
            'Standing in your Consecration, attacks you avoid or block charge 30% more.',
            "Thunder Clap's Thunder Strike deals 50% of the Thunder released instead of 25%, and hits up to 8 "
            "enemies.",
            "Revenge's Thunder Ward is 15% larger.",
            'Enemies a Thunder Strike hits attack 4% slower for 6 sec.',
            "A Thunder Strike on your Flame Shock target burns it for 40% of the strike's damage over 6 sec.",
            'A Thunder Strike on your Frost Fever target also deals 25% of your attack power as Frost damage and '
            'slows it by 25% for 3 sec.',
            "Revenge's Thunder Strike causes twice the threat and deals 10% more, and its target deals you 3% less "
            "damage for 6 sec.",
            'Thunder Ward absorbs 15% more.',
            'Enemies under your Thunder Clap deal you 4% less physical damage.',
            "Revenge's Thunder Ward is 35% larger, and Revenge gives 10 Rage, once every 8 sec.",
            'Your Earth Shield healing you charges Thunder with 8% of the heal, once every 6 sec.',
        ],
        'abilities': [
            'Dodge, parry',
            'Block',
            'Thunder Clap',
            'Lightning Shield',
            'Consecration',
            'Thunder Clap',
            'Revenge',
            'Slow',
            'Flame Shock',
            'Icy Touch',
            'Revenge',
            'Ward',
            'Thunder Clap',
            'Revenge',
            'Earth Shield',
        ],
        'icons': [
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
            'M5 19 19 5M9 5h10v10',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
            'M5 19 19 5M9 5h10v10',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 2v4M12 18v4M2 12h4M18 12h4M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
            'M3 12h14M13 7l5 5-5 5M21 7v10',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 2v4M12 18v4M2 12h4M18 12h4M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6ZM9 12h6',
            'M4 12c3-6 5-6 8 0s5 6 8 0',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6ZM9 12h6',
        ],
    },
    25: {
        'core': '**Riptide** places your **Wellspring**; your heals there fill it, and **Chain Heal** there pours it '
                'onto the most injured allies nearby.',
        'slots': ['Spring', 'Current', 'Undertow'],
        'asks': ['How the spring holds', 'Where the current runs', 'What the undertow leaves'],
        'texts': [
            'Every 6 sec the Wellspring heals the most injured ally within 8 yards of its bearer for 20% of your '
            'healing power.',
            'The Wellspring holds 30% more (390% of your spell power).',
            'The release reaches 18 yards, and each ally it heals also heals for 10% of your healing power over 6 sec.',
            'Healing Wave on the bearer also heals another injured ally within 10 yards for 25% of your healing power, '
            'once every 8 sec.',
            'Your Renew on the bearer fills the Wellspring three times as much.',
            'The release heals 40% more on an ally below half health, 10% more otherwise.',
            'The release heals 30% more, but no ally takes more than half of it.',
            'The first ally the release reaches is healed 30% more.',
            'Healing the full Wellspring cannot hold heals the most injured other ally at once for 70% of it.',
            'Holy Shock healing the bearer makes the next release within 8 sec also heal one more ally for 25% as '
            'much.',
            'The release also shields each ally it heals for 25% of it for 4 sec.',
            'The release reaches 20 yards and heals 20% more.',
            'The release also heals each ally for 25% of it over 4 sec.',
            'Your Soothing Mist on the bearer fills the Wellspring; your first two Chain Heals on its target while '
            'channelling it are instant and keep the channel.',
            "If your Power Word: Shield is on the release's ally, it also shields them for 30% of the release for 4 "
            "sec.",
        ],
        'abilities': [
            'Every 6 sec',
            '30% more',
            '18 yards',
            'Riptide',
            'Renew',
            'Low health',
            'Split',
            'First ally',
            'Overflow',
            'Holy Shock',
            'Shield',
            '20 yards',
            'Over time',
            'Soothing Mist',
            'Power Word: Shield',
        ],
        'icons': [
            'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 7v10M7 12h10',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
            'M5 19 19 5M9 5h10v10',
            'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 7v10M7 12h10',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
            'M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10ZM12 9v6M9 12h6',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 2v4M12 18v4M2 12h4M18 12h4M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',
            'M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10ZM12 9v6M9 12h6',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-4 3-6 6-10Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
        ],
    },
    26: {
        'core': 'Every heal of yours on your **Soothing Mist** target spills over: a **Wandering Mist** heals your '
                'most injured ally nearby for 60% of it.',
        'slots': ['Mistflow', 'Technique', 'Approach'],
        'asks': ['Where your mist wanders', 'What you weave into it', 'What the mist leaves'],
        'texts': [
            'Wandering Mist reaches 30 yards, and each one jumps on to one more injured ally for 20% of it.',
            'Each Wandering Mist goes to 2 allies, healing 60% as much each.',
            'Wandering Mist heals allies below half health for 60% more.',
            'Wandering Mist on your Renew target makes it last 2 sec longer (up to 6 sec for each cast), once every 3 '
            'sec.',
            'Wandering Mist on your Riptide target also heals another injured ally within 8 yards for 150% of it, '
            'once every 6 sec.',
            'Enveloping Mist woven into the channel also wraps your most injured nearby ally in a Lesser Enveloping '
            'Mist that heals 30% as much.',
            'Vivify woven into the channel heals 15% more.',
            'Soothing Mist heals 60% more on a target with your Enveloping Mist.',
            'Holy Shock on your Soothing Mist target is cast at once and keeps the channel; its Wandering Mist heals '
            'twice as much.',
            'Chain Heal on your Soothing Mist target is cast at once and keeps the channel, once every 8 sec.',
            'Wandering Mist also heals its ally for 15% of it over 4 sec.',
            'Moving your Soothing Mist to another ally leaves 4 more ticks over 4 sec on the last one, once every 12 '
            'sec.',
            'Every Wandering Mist also shields its ally for 15% of its healing for 4 sec.',
            'Wandering Mist on your Renew target heals 60% more instead of 15%.',
            'Wandering Mist on an ally below half health also shields them for 60% of its healing for 4 sec.',
        ],
        'abilities': [
            '30 yards',
            '2 allies',
            'Below half',
            'Renew',
            'Riptide',
            'Enveloping Mist',
            'Vivify',
            'Enveloping Mist',
            'Holy Shock',
            'Chain Heal',
            'Over time',
            'Rolling',
            'Shield',
            'Renew',
            'Below half',
        ],
        'icons': [
            'M5 19 19 5M9 5h10v10',
            'M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10Z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M5 19 19 5M9 5h10v10',
            'M5 19 19 5M9 5h10v10',
            'M4 9c3-3 6-3 8 0s5 3 8 0M4 15c3-3 6-3 8 0s5 3 8 0',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M4 9c3-3 6-3 8 0s5 3 8 0M4 15c3-3 6-3 8 0s5 3 8 0',
            'M4 9c3-3 6-3 8 0s5 3 8 0M4 15c3-3 6-3 8 0s5 3 8 0',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-4 3-6 6-10Z',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
        ],
    },
    27: {
        'core': '**Icy Touch**, **Plague Strike** and **Blood Strike** each lay their **Grave** beneath their target; '
                'enemies in two take more. Blood Strike shields you.',
        'slots': ['Burial Grounds', 'Gravekeeper', 'Shared Burial'],
        'asks': ['How your Graves lie', 'What each Grave keeps', 'What a shared burial gives'],
        'texts': [
            'Your Graves are 50% wider.',
            'Your Graves last 12 sec.',
            'Your Graves follow their enemy.',
            'The Frozen Grave slows by 50%.',
            'The Plagued Grave spreads a disease.',
            "Blood Strike's shield holds up to 25%.",
            'Two or more Graves: 35% more.',
            'Graves deal 25% more below 35% health.',
            'Your Graves heal you each second.',
        ],
        'abilities': [
            'Wider',
            '12 sec',
            'Follow',
            'Frozen Grave',
            'Plagued Grave',
            'Blood Strike',
            'Shared',
            'Execute',
            'Heal',
        ],
        'icons': [
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M8 4c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4ZM16 10c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0',
            'M12 2v20M2 12h20M5 5l14 14M19 5 5 19',
            'M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-4 3-6 6-10Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M6 6h.01M12 6h.01M18 6h.01M6 12h12M6 18h12',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 7v5l3 2',
            'M4 12a8 8 0 0 1 14-5l2-2v6h-6l2-2a5 5 0 0 0-9 3',
        ],
    },
    28: {
        'core': '**Mortal Strike** or **Bloodthirst** cuts a **Weapon Wake**; your next other melee ability rips it '
                'open.',
        'slots': ['Wake', 'Follow-Through', 'Pursuit'],
        'asks': ['The shape of your wake', 'How it rips open', 'What it gives you'],
        'texts': [
            "A narrow cleft through your target: the wake's first target takes 50% more damage instead of 25% more.",
            'The wake is a crescent 8 yards wide in front of you, instead of a line through your target.',
            'The wake reaches 14 yards past your target, hitting the enemies behind it.',
            'The wake rips open twice: once for each of your next two melee abilities, 96% of a weapon swing each '
            'time.',
            "Enemies the wake hits bleed for 30% of the wake's damage every second for 4 sec (120% of its damage in "
            'all).',
            '1.5 sec after the wake rips open, it strikes again for half its damage: 48% of a weapon swing.',
            'Your wake moves with its first target, instead of staying where it was cut.',
            'Enemies the wake hits are claimed for 8 sec: their movement speed is reduced by 30% and they take 10% '
            'more damage from you.',
            'Each enemy the wake hits heals you for 1% of your maximum health.',
        ],
        'abilities': [
            'Cleft',
            'Crescent',
            'Long slash',
            'Twice',
            'Bleed',
            'Aftershock',
            'Follow',
            'Claim',
            'Heal',
        ],
        'icons': [
            'M4 20 20 4',
            'M3 16a9 9 0 0 1 18 0',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M12 3c3 4 6 6 6 10a6 6 0 0 1-12 0c0-4 3-6 6-10Z',
            'M3 18h18M6 14h12M9 10h6',
            'M8 4c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4ZM16 10c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4Z',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 7v5l3 2',
            'M4 8h14l-4-4M20 16H6l4 4',
        ],
    },
    29: {
        'core': "**Dawn Vow** takes Beacon of Light's place; **Judgment**, **Crusader Strike** on your mark, or "
                "**Holy Shock** sends a **Dawn Echo** from your vow: it heals and it strikes.",
        'slots': ['Doctrine', 'Dawn', 'Pilgrimage'],
        'asks': ['What the echo does', 'How the dawn spreads', 'What the vow carries'],
        'texts': [
            'The echo heals for 155% of your power.',
            'The echo strikes your mark for 100% of your power and heals for 105%.',
            'Echoes take turns: a 155% heal with the 15% strike, then a 90% heal with a 100% strike.',
            'While your Earth Shield is on your vow, the echo heals for 140% of your power and shields your vow for '
            '25% for 4 sec.',
            'The echo strikes your mark for 80% of your power (50% more as Fire on your Flame Shock) and heals for '
            '105%.',
            'The echo travels from your vow toward your mark, touching up to 3 on the way for 70% each.',
            'The echo also heals up to 2 more allies near your vow for 25% each.',
            'The echo leaves holy ground 4 yards wide at your vow for 4 sec: each second it heals one injured ally in '
            'it for 10% of your power.',
            "The echo's strike deals 50% more and heals the most injured ally near your vow for all it dealt.",
            'Chain Heal on your vow makes your next echo within 6 sec also heal one more ally for 40%.',
            'Holy Shock leaves an afterimage on your vow for 6 sec: its next echo goes off again at 30%.',
            'Moving your Dawn Vow to another ally heals them for 30% of your power.',
            'Once you or your vow move 8 yards, the next echo touches one more for 40% (the most injured again if '
            'no one else is hurt).',
            'Every echo while your Renew is on your vow makes it last 2 sec longer (up to 6 sec for each cast).',
            'Lava Lash on your marked enemy sends an echo too (still once every 3 sec).',
        ],
        'abilities': [
            'Heal',
            'Strike',
            'Both',
            'Earth Shield',
            'Flame Shock',
            'Path',
            '2 more',
            'Ground',
            'Dawnfire',
            'Chain Heal',
            'Holy Shock',
            'Vow',
            '8 yards',
            'Renew',
            'Lava Lash',
        ],
        'icons': [
            'M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10Z',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M4 8h14l-4-4M20 16H6l4 4',
            'M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10Z',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v3M12 19v3M2 12h3M19 12h3',
            'M3 18h18M6 14h12M9 10h6',
            'M4 12h10M10 8l4 4-4 4M18 5v14',
            'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v3M12 19v3M2 12h3M19 12h3',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M4 12a8 8 0 0 1 14-5l2-2v6h-6l2-2a5 5 0 0 0-9 3',
            'M8 4c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4ZM16 10c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4Z',
            'M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z',
            'M4 12a8 8 0 0 1 14-5l2-2v6h-6l2-2a5 5 0 0 0-9 3',
        ],
    },
    30: {
        'core': '**Mind Flay** calls a **Hollow Echo** to your side; it flays your target, stronger for each of your '
            'damage over time effects there. **Mind Blast** turns every echo on its target in a barrage.',
        'slots': ['Congregation', 'Sermon', 'Command'],
        'asks': ['Where your echoes stand', 'How they answer Mind Blast', 'What else they give'],
        'texts': [
            'Your echoes follow you, and their Mind Flay deals 15% more damage.',
            'Your echoes stay where they were called, reach 10 yards farther (50 yards), and their Mind Flay deals 20% '
            'more damage.',
            'Each echo keeps to the enemy it was called for and follows it, and their Mind Flay deals 20% more '
            'damage.',
            'Barrage bolts deal 20% more damage to your Corruption target.',
            "An echo's Mind Flay on your Moonfire target also deals 10% of your spell power as Arcane damage, once "
            "every 2 sec for each echo.",
            "Mind Blast's barrage lands all at once and deals 20% more damage: 72% of a Mind Flay tick's damage per "
            'bolt.',
            'Your echoes spread out over enemies with your Shadow Word: Pain on them, your target first.',
            'Instead of bolts, each echo screams through up to 5 enemies on the way to your target, dealing 90% of a '
            "Mind Flay tick's damage to each.",
            'A Shadow Bolt hit turns one echo on its target with a Shadow hit of 30% of your spell power, once every 8 '
            'sec. No barrage.',
            "A Frostbolt hit on an echo's target makes that echo's next barrage also strike one other enemy within 8 "
            "yards with each bolt, for half.",
            'When a Hollow Echo fades, it strikes its target for 3 Mind Flay ticks at once.',
            'Mind Blast moves your echoes beside its target, and the first bolt of each barrage deals 30% more damage.',
            "While you move, your echoes' Mind Flay deals 25% more damage.",
            "While you channel Drain Soul on an echo's target, that echo's Mind Flay deals 20% more damage.",
            'A barrage completed while your Renew is on you heals you for 30% of your spell power, once every 8 sec.',
        ],
        'abilities': [
            'Follow',
            'Haunt',
            'Possess',
            'Corruption',
            'Moonfire',
            'Together',
            'Spread',
            'Line',
            'Shadow Bolt',
            'Frostbolt',
            'Fade',
            'Procession',
            'Witness',
            'Drain Soul',
            'Renew',
        ],
        'icons': [
            'M8 4c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4ZM16 10c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M4 20 20 4',
            'M8 4c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4ZM16 10c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4Z',
            'M8 4c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4ZM16 10c1.5 0 2 2 2 4s-1 3-2 3-2-1-2-3 .5-4 2-4Z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M13 2 4 14h7l-1 8 9-12h-7z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M4 20 20 4',
        ],
    },
    31: {
        'core': '**Fireball** embeds a **Sunshard**; **Frostbolt** fractures it on every enemy near and breaks its '
            "host's core; your next Fireball there collapses it and shards them all.",
        'slots': ['Sunshard', 'Fracture', 'Collapse'],
        'asks': ['Where the shards lodge', 'How the fracture breaks', 'What the collapse brings'],
        'texts': [
            'A fracture embeds a Sunshard in every enemy it splashes that holds none. Alone, fractures deal 25% more '
            'to their host.',
            '2 sec after a fracture, its shard swings back and strikes the host again for 35% of its damage.',
            'A Sunshard stays where its host stood for 10 sec: Frostbolt on any enemy within 6 yards of it fractures '
            'it, for 30% more to the host.',
            'A fracture on your Moonfire target also deals 45% of your spell power as Arcane damage to it and to '
            'every enemy the fracture splashes.',
            'Chain Lightning embeds a Sunshard in every enemy it strikes; their fractures also deal 65% of your '
            'spell power as Nature damage to the host.',
            'A fracture also bursts in a 12-yard cone away from you: up to 4 other enemies in it take 60% of the '
            "host's damage. Alone, the host takes 25% more.",
            "A fracture also pierces up to 3 enemies behind its host within 15 yards for 110% of the host's damage. "
            'Alone, the host takes 25% more.',
            'A fracture leaves scalding ground 6 yards wide for 4 sec: 11% of your spell power as Frostfire damage '
            'each second to up to 5 enemies.',
            'Ice Lance fractures a Sunshard too, once every 6 sec.',
            'A fracture on your Flame Shock target spreads it to every enemy the fracture splashes, once every 6 '
            'sec, and fractures deal 25% more to a host with your Flame Shock.',
            'The collapse deals 50% more damage.',
            'The collapse fractures one other Sunshard within 8 yards, at half damage. With none, it strikes its '
            'host for half a fracture.',
            '1 sec after the collapse, it strikes again for 60% of its damage on every enemy it hit.',
            'Ice Lance on a Broken Core deals 70% of your spell power, and to up to 2 other enemies within 6 yards; '
            'your next Fireball within 6 sec casts 20% faster.',
            'Frostfire Bolt does both halves: on a Sunshard it fractures it, on a Broken Core it collapses it (and '
            'embeds), each 15% stronger.',
        ],
        'abilities': [
            'Twin',
            'Orbit',
            'Anchor',
            'Moonfire',
            'Chain Lightning',
            'Splinter',
            'Lance',
            'Scald',
            'Ice Lance',
            'Flame Shock',
            'Implode',
            'Chain',
            'Sunrise',
            'Ice Lance',
            'Frostfire Bolt',
        ],
        'icons': [
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0',
            'M3 18h18M6 14h12M9 10h6',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0',
            'M12 20 4 6h16Z',
            'M4 20 20 4',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 2 2 3 3 3 0-3-1-5 0-7Z',
            'M12 20 4 6h16Z',
            'M4 20 20 4',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M4 12a8 8 0 0 1 14-5l2-2v6h-6l2-2a5 5 0 0 0-9 3',
            'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v3M12 19v3M2 12h3M19 12h3',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M4 12a8 8 0 0 1 14-5l2-2v6h-6l2-2a5 5 0 0 0-9 3',
        ],
    },
    32: {
        'core': "**Eviscerate** calls a **phantom assassin**: 0.6 sec later it strikes for **290%** of Eviscerate's "
            'damage, sweeping 2 more enemies, and your Energy regenerates 100% faster for 8 sec.',
        'slots': ['Execution Style', 'Timing', 'Aftermath'],
        'asks': ['How the phantom strikes', 'When the phantom strikes', 'What follows its blow'],
        'texts': [
            "The phantom deals 30% more damage: 377% of Eviscerate's damage.",
            "The phantom strikes 3 times, 0.2 sec apart, for 334% of Eviscerate's damage in all (each sweeping).",
            "The phantom's sweep reaches up to 3 other enemies for 40% of its strike instead of 2 for 30%.",
            'The phantom on your Frost Fever target also deals 20% of your attack power as Frost damage.',
            'The phantom on your Flame Shock target also deals 20% of your spell power as Fire damage.',
            'The phantom strikes 0.1 sec after Eviscerate instead of 0.6, and your next Sinister Strike, Backstab, '
            'Hemorrhage or Ghostly Strike within 6 sec costs 10 less Energy.',
            "The phantom waits 2 sec, then strikes 30% harder: 377% of Eviscerate's damage.",
            "The phantom leaves a bleed instead: 348% of Eviscerate's damage over 4 sec (its sweep too). Refreshed, "
            'never stacked.',
            "The phantom on your Hunter's Mark target also strikes one other enemy within 8 yards for half its damage.",
            'The phantom on your Corruption target leaves 25% of its damage as Shadow damage over 6 sec.',
            'If its victim dies first, the phantom strikes the nearest enemy within 10 yards.',
            'When the phantom strikes, your movement speed rises by 30% for 3 sec.',
            "Your Backstab's mark makes the phantom deal 40% more damage instead of 25%.",
            "The phantom's strike while your Renew is on you heals you for 30% of your spell power, once every 10 sec.",
            "The phantom's strike on your Rend target makes your next Sinister Strike within 6 sec deal 20% more "
            "damage.",
        ],
        'abilities': [
            'Execute',
            'Cuts',
            'Cleave',
            'Icy Touch',
            'Flame Shock',
            'Fatal',
            'Ambush',
            'Bleed',
            "Hunter's Mark",
            'Corruption',
            'Follow',
            'Speed',
            'Backstab',
            'Renew',
            'Rend',
        ],
        'icons': [
            'M4 20 20 4M14 4h6v6',
            'M5 19 9 15M9 19l4-4M13 19l4-4',
            'M4 20 15 9M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 7v5l3 2',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M4 12h10M10 6l6 6-6 6M18 6v12',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0',
            'M4 20 20 4M14 4h6v6',
            'M4 12h10M10 6l6 6-6 6M18 6v12',
            'M3 12h4M5 8h6M5 16h6M13 12h8',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 7v5l3 2',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
        ],
    },
    33: {
        'core': "**Kill Command** and **Multi-Shot** unleash **Spectral Beasts** in your pet's likeness: each bites "
                'for 11% of your ranged attack power and tears 2 enemies nearby.',
        'slots': ['Spectral Beast', 'The Hunt', 'Final Attack'],
        'asks': ['How the beasts bite', 'How the pack hunts', 'How a beast says farewell'],
        'texts': [
            'Spectral Beasts bite and tear 25% harder.',
            "A beast's tear reaches up to 3 other enemies, for 80% of its bite.",
            'Each bite and tear makes its target bleed for 10% of it every second for 4 sec. Refreshed, never '
            'stacked.',
            'Beasts deal 50% more to your marked target instead of 15%.',
            'Bites on your Frost Fever target also deal 2.5% of your ranged attack power as Frost damage.',
            'Spectral Beasts bite their first prey 20% harder (they hunt on when it dies).',
            "Spectral Beasts hunt for 14 sec instead of 10 (Bestial Wrath's for 6 instead of 4).",
            'Multi-Shot hits up to 4 enemies, a beast at each.',
            "Arcane Shot's empowered bite deals 80% more instead of 20%.",
            'Lightning Bolt sends your beasts to its target, their next bite adding 20% of your spell power as '
            'Nature damage, once every 6 sec.',
            'As a Spectral Beast fades, it pounces for 150% of a bite (and tears).',
            'As a Spectral Beast fades, it bites 4 times in a flurry, 40% of a bite each (each tearing).',
            'As a Spectral Beast fades, Multi-Shot comes back 1 sec sooner.',
            'As a Spectral Beast fades, it pounces your marked target for 45% of your ranged attack power, and up to 2 '
            'enemies within 5 yards for half of that.',
            'As a Spectral Beast fades with your Mend Pet on your pet, it heals your pet for 5% of its health and '
            'bites for 40% of your ranged attack power (tearing).',
        ],
        'abilities': [
            'Alpha',
            'Ravage',
            'Bleed',
            "Hunter's Mark",
            'Icy Touch',
            'Fixed',
            'Long Hunt',
            'Multi-Shot',
            'Arcane Shot',
            'Lightning Bolt',
            'Pounce',
            'Flurry',
            'Multi-Shot',
            "Hunter's Mark",
            'Mend Pet',
        ],
        'icons': [
            'M12 3l3 6 6 1-4 4 1 6-6-3-6 3 1-6-4-4 6-1Z',
            'M3 12h6M15 12h6M12 3v6M12 15v6',
            'M6 4l2 8-2 8M12 4l2 8-2 8M18 4l2 8-2 8',
            'M12 3l3 6 6 1-4 4 1 6-6-3-6 3 1-6-4-4 6-1Z',
            'M12 3l3 6 6 1-4 4 1 6-6-3-6 3 1-6-4-4 6-1Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M4 20 20 4M14 4h6v6',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M4 18 12 4l8 14',
            'M5 19 9 15M9 19l4-4M13 19l4-4',
            'M6 9h4l5-4v14l-5-4H6Z',
            'M4 18 12 4l8 14',
            'M4 18 12 4l8 14',
        ],
    },
    34: {
        'core': '**Arcane Blast** grants **Insight**. At 3, your next **Arcane Missiles** is free and fires 2 '
            'Insight missiles for each, **75%** of a missile each.',
        'slots': ['Invocation', 'Manifestation', 'Adaptation'],
        'asks': ['How Insight builds', 'How the volley strikes', 'How you cast it'],
        'texts': [
            'Every third Arcane Blast that hits grants 2 Insight instead of 1.',
            'A critical Arcane Blast grants 2 more Insight; a critical Arcane Explosion 1 more.',
            'Insight stacks to 6. Spending 5 or 6 still fires 8 missiles, but each deals 30% more for each Insight '
            'above 4 (6: 60% more).',
            'A Lightning Bolt hit on an enemy your Arcane Blast hit in the last 15 sec makes your next Insight '
            'volley deal 50% more damage (8 sec).',
            'A Starfire hit grants 2 Insight, once every 6 sec, and your next Arcane Blast within 6 sec deals 50% '
            'more damage.',
            'Insight missiles deal 25% more damage to their target.',
            'Each Insight missile also hits up to 2 other enemies within 8 yards of its target for 35% of its '
            'damage. With none near, it deals 25% more instead.',
            'The Insight missiles leave Arcane Echo on their target: 40% of their damage again, over 6 sec. A new '
            'Echo keeps what is left of the last.',
            'A Frostbolt hit grants 1 Insight (once every 8 sec) and readies your next volley (15 sec): it fires 4 '
            'more Insight missiles, and its first one also hits 2 other enemies within 8 yards for half.',
            'Finishing an empowered Arcane Missiles charges you for 6 sec: your next Arcane Blast also strikes for '
            '60% of your spell power, or your next Arcane Explosion bursts for 30% of your spell power on up to 5 '
            'enemies within 8 yards.',
            'An empowered Arcane Missiles does not channel: it fires only its Insight missiles, one every 0.3 sec, '
            '10% stronger, and you keep casting.',
            'Finishing an empowered Arcane Missiles restores 3% of your maximum mana, and your Arcane Blasts deal '
            '30% more for 6 sec.',
            'The Insight missiles all fly as the channel starts, 0.15 sec apart, and deal 20% more damage.',
            'A Fire Blast within 6 sec of finishing an empowered Arcane Missiles fires 4 Insight missiles at its '
            'target.',
            'Finishing an empowered Arcane Missiles while your Lightning Shield is up sends a bolt of 20% of your '
            'spell power as Nature damage at its target for each Insight spent.',
        ],
        'abilities': [
            'Accelerate',
            'Expand',
            'Patience',
            'Lightning Bolt',
            'Starfire',
            'Focus',
            'Fracture',
            'Echo',
            'Frostbolt',
            'Charge',
            'Unbound',
            'Reserves',
            'Overclock',
            'Fire Blast',
            'Lightning Shield',
        ],
        'icons': [
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12h.01',
            'M5 4h14M5 20h14M7 4c0 5 10 11 10 16M17 4c0 5-10 11-10 16',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 3v6M12 15v6M3 12h6M15 12h6M6 6l3 3M15 15l3 3',
            'M3 12h4l3-7 4 14 3-7h4',
            'M12 2v20M4 7l16 10M20 7 4 17',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12h.01',
            'M4 18l6-6-6-6M12 18h8',
            'M6 4h12v4l-4 4 4 4v4H6v-4l4-4-4-4Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M3 12c3-6 15-6 18 0M3 12c3 6 15 6 18 0M12 9v6',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6ZM13 7l-3 5h4l-3 5',
        ],
    },
    35: {
        'core': '**Frostbolt** forms an **Icicle** above you that strikes its target 1 sec later for **40%** of its '
            'damage; **Ice Lance** looses **2 Icicles** at its target. Every Icicle that strikes leaves **Frostbite** '
            'and adds a **Splinter** to your crown. At **15 Splinters**, your next **Ice Lance** unleashes the **Crown '
            'Volley**: **15 Icicles** split among its target and every enemy near it.',
        'slots': ['Formation', 'Winter', 'Arctic Force'],
        'asks': ['What forms more Icicles', 'How your Icicles strike', 'How the crown is unleashed'],
        'texts': [
            'Howling Blast looses an Icicle at each enemy it hits (up to 5), 15% of your spell power each.',
            'Icy Touch forms 2 Icicles above you: 1 sec later they strike its target for 25% of your spell power '
            'each.',
            'Frost Shock looses 2 Icicles at its target, 25% of your spell power each, and each adds 2 Splinters '
            'instead of 1.',
            "Every second of Blizzard's channel looses an Icicle at the enemy it damaged with the most health, 20% of "
            'your spell power.',
            'Cone of Cold looses an Icicle at each enemy it hits (up to 5), 15% of your spell power each.',
            "Frostbolt's Icicles deal 50% more: 60% of the Frostbolt's damage.",
            'Your Icicles also hit up to 2 other enemies within 8 yards for half their damage. With no other enemy '
            "that close, they deal 30% more instead. Not the Crown Volley's.",
            'Your Icicles slow their enemy by 20% for 3 sec and deal 25% more to a slowed enemy.',
            'Frostbite stacks up to 5 times: your Frostbolt and Ice Lance deal 10% more to that enemy for each stack '
            'beyond the first (60% more at 5).',
            'Your Icicles deal 50% more to a rooted or frozen enemy (Frost Nova, Freeze) and to one below 35% health.',
            "The Crown Volley's Icicles deal 16% of your spell power each instead of 10%.",
            "All 15 of the Crown Volley's Icicles strike Ice Lance's target, 75% more each.",
            'The Crown Volley freezes the ground where it strikes for 6 sec: enemies within 8 yards of it take 10% of '
            'your spell power every second and are slowed by 50%.',
            'After the Crown Volley, your crown starts again with 5 Splinters.',
            'The Crown Volley makes your next 2 Frostbolts within 15 sec instant.',
        ],
        'abilities': [
            'Howling Blast',
            'Icy Touch',
            'Frost Shock',
            'Blizzard',
            'Cone of Cold',
            'Frostbolt',
            'Icicles',
            'Icicles',
            'Frostbite',
            'Icicles',
            'Crown Volley',
            'Crown Volley',
            'Crown Volley',
            'Crown',
            'Frostbolt',
        ],
        'icons': [
            'M4 20 20 4M14 4h6v6',
            'M6 18 18 6M4 12l4-4M12 20l4-4',
            'M12 2v20M2 12h20M5 5l14 14M19 5 5 19',
            'M2 12h20M16 7l5 5-5 5',
            'M4 18c4-10 12-10 16-12M16 4l4 2-2 4',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M4 12h16M8 8l-4 4 4 4M16 8l4 4-4 4',
            'M3 17c3-3 6-3 9 0s6 3 9 0M3 11c3-3 6-3 9 0s6 3 9 0',
            'M4 20 20 4M14 4h6v6',
            'M6 18 18 6M4 12l4-4M12 20l4-4',
            'M12 2v20M2 12h20M5 5l14 14M19 5 5 19',
            'M2 12h20M16 7l5 5-5 5',
            'M4 18c4-10 12-10 16-12M16 4l4 2-2 4',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
        ],
    },
    36: {
        'core': '**Pyroblast** leaves an **Ember**; **Fire Blast** on it calls a **phoenix** diving from above you '
            "onto it: **50%** of the Pyroblast's damage, **40%** to every enemy about it, and they burn.",
        'slots': ['Phoenix', 'Flight', 'Wake'],
        'asks': ['What wakes in the Ember', 'How it flies', 'What it leaves behind'],
        'texts': [
            "The phoenix strikes the Ember's target for 35% more: 68% of the Pyroblast's damage.",
            "The phoenix's path is 6 yards wide instead of 3; enemies under it take 35% of the Pyroblast's damage, "
            'and its impact 50% instead of 40%.',
            'Three phoenixes dive instead, each with 40% of the damage (120% in all). Each one whose flight ends '
            'makes your next Pyroblast cast 5% faster, up to 15%, for 6 sec.',
            'Released on your Flame Shock target, the phoenix strikes it 35% harder.',
            "A Lava Burst hit on the Ember's target adds one more bird to that phoenix, with 60% of its damage (one "
            'for each Ember).',
            "The phoenix dives twice as fast, 40 yards a second. When its flight ends, Fire Blast's cooldown is 2 "
            'sec shorter.',
            "After its strike, the phoenix circles the Ember's target for 2 sec, then strikes it again for 35% of "
            "the Pyroblast's damage.",
            "After its strike, the phoenix swoops through up to 2 other enemies within 10 yards of the Ember's "
            "target, striking each for 40% of the Pyroblast's damage. Alone, it strikes its target 30% harder.",
            'The first time each bird flies through your Flamestrike, it deals 40% of your spell power as Fire '
            'damage to up to 4 enemies in it. Alone, it strikes its target 25% harder.',
            "A Scorch hit on the Ember's target makes all of your next phoenix's hits deal 30% more (8 sec).",
            "The phoenix leaves a trail of fire for 4 sec: up to 5 enemies on it burn for 12% of the Pyroblast's "
            "damage every second. Trails don't stack.",
            'Enemies the phoenix strikes burn for 40% more of that hit over 6 sec. A new burn keeps what is left of '
            'the last.',
            "When the phoenix's flight ends, it bursts for 30% of the Pyroblast's damage to up to 5 enemies within 6 "
            'yards of it. A flock bursts once.',
            "When the phoenix's flight ends, your Flame Shock on its target spreads to up to 4 enemies within 8 "
            'yards, and its impact deals 30% more to enemies with your Flame Shock. Alone, it strikes your Flame '
            'Shock target 35% harder.',
            "When the phoenix's flight ends, it leaves a nest of fire 6 yards wide for 6 sec: every second, 6% of "
            "the Pyroblast's damage to up to 5 enemies in it.",
        ],
        'abilities': [
            'Talon',
            'Broadwing',
            'Flock',
            'Flame Shock',
            'Lava Burst',
            'Homeward',
            'Spiral',
            'Wild',
            'Flamestrike',
            'Scorch',
            'Trail',
            'Embers',
            'Rebirth',
            'Flame Shock',
            'Nest',
        ],
        'icons': [
            'M4 4l6 6M10 4v6H4M20 20l-6-6M14 20v-6h6',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
            'M4 18l4-6 4 6 4-6 4 6',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11ZM12 21v-6',
            'M4 18c4-6 12-6 16 0M8 10l4-6 4 6',
            'M4 12h14M14 7l5 5-5 5',
            'M12 12m-8 0a8 8 0 1 0 16 0M12 12m-4 0a4 4 0 1 0 8 0',
            'M4 18c4-10 6-10 8-4s4 6 8-6',
            'M3 20h18M7 20l3-8 4 4 3-8',
            'M4 12h14M14 7l5 5-5 5M4 6h6',
            'M3 20h18M6 20c0-5 3-6 3-10M12 20c0-6 3-7 3-12M18 20c0-4 2-5 2-8',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
        ],
    },
    37: {
        'core': '**Arcane Barrage** sets an **Arcane Orb** loose: a bolt a second, each **bursting** on the enemies '
            'about its target.',
        'slots': ['Orbit', 'Discharge', 'Ending'],
        'asks': ['Where the Orb goes', 'How it fires', 'How it ends'],
        'texts': [
            "Each enemy the Orb passes through takes two bolts' damage (40% of the Barrage's damage), once (up to 5).",
            "The Orb flies to its target's position and stays there. Its bolts deal 20% more to enemies within 5 "
            'yards of it.',
            'The Orb circles you, 4 yards out, for 8 sec instead of 6, and its bolts reach 40 yards instead of 10.',
            "A Lightning Bolt hit on the Orb's target commands a strike of three bolts' worth of Nature damage (it "
            'bursts like a bolt), once every 4 sec.',
            "The Orb's bolts deal 30% more to your Moonfire target, and their bursts spread that Moonfire to the "
            'enemies they hit.',
            "Bolts deal 20% more to the Orb's target.",
            'Each bolt also strikes up to 2 other enemies in range for 50% of its damage. Alone, it strikes its '
            'target again for 35%.',
            'Each bolt becomes a lance that also pierces up to 3 enemies behind its target, for 80% of its damage. '
            'Alone, bolts deal 15% more.',
            'While the Orb is out, each Arcane Missile that hits its target makes the Orb fire a bolt too (up to 5 a '
            'channel).',
            "A Fire Blast hit on the Orb's target makes the Orb flare: two bolts' worth to every enemy within 8 "
            'yards of it, once every 8 sec.',
            "When the Orb's time ends, it explodes for 90% of the Barrage's damage (4.5 bolts) to up to 5 enemies "
            'within 8 yards.',
            "When the Orb's time ends, it fires 3 last bolts at your target (else its own), each 26% of the "
            "Barrage's damage, bursting like any bolt.",
            "When the Orb's time ends, it leaves a field 6 yards wide for 6 sec: every second, 80% of a bolt's "
            'damage to up to 5 enemies in it.',
            "Each Arcane Blast hit on the Orb's target (and Arcane Explosion near it, at most every 2 sec) charges "
            'it, up to 5. When its time ends, it bursts for 1.5 bolts a charge on up to 5 enemies within 8 yards.',
            "When the Orb's time ends, a smaller Orb splits off and fires 4 more bolts, one a second, at 85% (they "
            'burst too).',
        ],
        'abilities': [
            'Wander',
            'Horizon',
            'Satellite',
            'Lightning Bolt',
            'Moonfire',
            'Focus',
            'Constellation',
            'Lance',
            'Arcane Missiles',
            'Fire Blast',
            'Nova',
            'Dying',
            'Remnant',
            'Unstable',
            'Binary',
        ],
        'icons': [
            'M4 18 20 6M14 6h6v6',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12h.01',
            'M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0M12 3a9 9 0 0 1 9 9',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M5 5h.01M19 5h.01M12 12h.01M5 19h.01M19 19h.01M5 5l7 7 7-7M5 19l7-7 7 7',
            'M2 12h20M16 7l5 5-5 5',
            'M12 2v20M4 7l16 10M20 7 4 17',
            'M2 12h20M16 7l5 5-5 5M6 7v10',
            'M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3',
            'M12 4v12M8 12l4 4 4-4M6 20h12',
            'M3 17c3-3 6-3 9 0s6 3 9 0M12 4v8',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
        ],
    },
    38: {
        'core': '**Prayer of Mending** places a **Guiding Star**: every 2 sec it heals its bearer, **growing** on the '
            'same ally. Only **Greater Heal** moves it.',
        'slots': ['Radiance', 'Guidance', 'Farewell'],
        'asks': ['How the star heals', 'How it serves its bearer', 'How it says farewell'],
        'texts': [
            "The star's pulses heal 30% more.",
            'Each pulse also heals the most injured other ally within 10 yards for 50% of it.',
            'Once the star has grown in full, each pulse and arrival also shields its bearer for 50% of its healing.',
            'Each pulse on your Earth Shield target also heals one injured ally within 10 yards for 25% of your spell '
            'power. No Earth Shield charge is used.',
            'Pulses on your Rejuvenation target heal 35% more and make that Rejuvenation last 1 sec longer.',
            'The star grows up to 60% instead of 30%.',
            "Flash Heal on the star's bearer makes it pulse at once, once every 4 sec.",
            'Every third pulse also heals the most injured ally within 15 yards of the bearer for a pulse. If the '
            'bearer dies, the star moves on to that ally.',
            "Chain Heal on the star's bearer carries its light: each ally it jumps to is healed for 75% of a pulse.",
            "Holy Shock on the star's bearer makes it pulse at once for 90%.",
            "When the star's 12 sec end, it heals its bearer for 2.5 grown pulses at once.",
            "When the star's 12 sec end, it leaves Afterglow on its bearer: 3.25 grown pulses over 8 sec.",
            "When the star's 12 sec end, it shields its bearer for 2.5 grown pulses, and they move 30% faster.",
            "When the star's 12 sec end, if its bearer has your Riptide, it heals them for 2.5 grown pulses.",
            "When the star's 12 sec end, your Renew on its bearer lasts 4 sec longer, and they are healed for 2 grown "
            'pulses.',
        ],
        'abilities': [
            'Steady',
            'Shared',
            'Shelter',
            'Earth Shield',
            'Rejuvenation',
            'Rising',
            'Flash Heal',
            'Seeking',
            'Chain Heal',
            'Holy Shock',
            'Benediction',
            'Afterglow',
            'Grace',
            'Riptide',
            'Renew',
        ],
        'icons': [
            'M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5Z',
            'M8 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0M16 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6ZM12 8v8M8 12h8',
            'M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9Z',
            'M4 18c4-10 12-10 16-12M16 4l4 2-2 4',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6ZM12 8v8M8 12h8',
            'M11 11m-7 0a7 7 0 1 0 14 0a7 7 0 1 0-14 0M21 21l-5-5',
            'M5 12h4l2-4 2 8 2-4h4',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 4v16M4 12h16',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M4 12h14M14 7l5 5-5 5',
            'M3 17c3-3 6-3 9 0s6 3 9 0M12 4v8',
            'M20 12a8 8 0 1 1-3-6.2M20 4v5h-5',
        ],
    },
    39: {
        'core': 'Each **Starfire** that hits calls a **lunar owl**: 1 sec later it dives on the same enemy for '
            "**75%** of the Starfire's damage and strikes 2 more nearby; **Wrath** on its prey calls it back.",
        'slots': ['Guardian', 'Descent', 'Blessing'],
        'asks': ['What the owl is', 'When it dives', 'What it leaves behind'],
        'texts': [
            "Owls deal 20% more damage to their target: 90% of the Starfire's damage.",
            "Each dive strikes up to 4 other enemies within 6 yards for 35% of its damage (instead of the core's 2 at "
            '30%).',
            "Each owl strikes 3 times, 1 sec apart, for 40% of its damage each (120% in all), each strike with the "
            "core's cleave, laying Moonlit Prey once. The last strike makes your next Starfire cost 20% less mana.",
            "With your Hunter's Mark on an enemy, Starfire calls a Sentinel instead: it strikes your marked target at "
            "once, after 3 sec and after 6 sec, for 45% of an owl's damage each, following your mark. Starfire "
            "while it hunts calls an owl as usual.",
            "Half of each owl's dive is Frost damage, and 1 sec later it strikes again for 20% as Frost. A Frostbolt "
            "hit on an owl's target before it dives bursts for 25% of your spell power on it and up to 2 other "
            'enemies within 6 yards, once for each owl.',
            'Owls dive 0.1 sec after Starfire instead of 1. Each dive makes your next Starfire cast 10% faster.',
            'Owls wait 3 sec, then dive for 20% more damage.',
            'Owls deal 15% more damage to your Moonfire target and extend that Moonfire by 4 sec instead of 2, up to 8 '
            'sec for each cast.',
            "Your Arcane Shot or Aimed Shot on your Hunter's Mark target, while an owl or Sentinel is out, commands it "
            "to strike that target for 25% of your spell power, once every 6 sec.",
            'The return strike also deals 15% of your spell power as Nature damage to up to 4 other enemies within 6 '
            'yards.',
            "An owl's strike wounds its target for 60% of it again over 6 sec. A new wound keeps what is left of the "
            'last.',
            'Every third owl makes your next Starfire within 5 sec instant, and you move 20% faster for 5 sec.',
            "Your Wrath on Moonlit Prey also calls an owl (for 65% of the Wrath's damage), and the return strike makes "
            'your next Wrath on that target within 5 sec deal 25% more.',
            "An owl or Sentinel striking your Hunter's Mark target lays Exposed Prey (6 sec, once every 4 sec): your "
            'next Starfire on it deals 25% more, or your next Arcane Shot, Aimed Shot or Steady Shot on it deals 50% '
            'of your spell power more.',
            'Every second owl dives twice, the second dive 0.5 sec after the first.',
        ],
        'abilities': [
            'Pierce',
            'Wings',
            'Flock',
            "Hunter's Mark",
            'Feather',
            'Swift',
            'Vigil',
            'Moonfire',
            'Arcane Shot',
            'Wrath',
            'Wound',
            'Guide',
            'Wrath',
            "Hunter's Mark",
            'Chosen',
        ],
        'icons': [
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
            'M5 19 9 15M9 19l4-4M13 19l4-4',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M4 12h14M14 7l5 5-5 5',
            'M11 11m-7 0a7 7 0 1 0 14 0a7 7 0 1 0-14 0M21 21l-5-5',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M4 12h14M14 7l5 5-5 5',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M3 9c3-4 7-4 9 0 2-4 6-4 9 0M3 17c3-4 7-4 9 0 2-4 6-4 9 0',
        ],
    },
    40: {
        'core': '**Wrath** leaves **Sunlight**; **Starfire** on it collides for **100%** of your spell power and '
            'splashes 4 more, leaving **Moonlight**; **Wrath** on that flares on 5 and leaves Sunlight again.',
        'slots': ['Collision', 'Alignment', 'Flare'],
        'asks': ['How the energies collide', 'How the marks align', 'How the sequence ends'],
        'texts': [
            'The collision deals 40% more damage: 140% of your Arcane spell power.',
            "The collision's and the flare's splashes deal 30% more and reach 12 yards.",
            'Instead of a hit, the collision ruptures every enemy it strikes for 150% of its damage over 6 sec. A new '
            'rupture keeps what is left of the last; a flare on it deals its next tick at once.',
            'A collision on your Flame Shock target also deals 45% of your Fire spell power as Fire damage to every '
            'enemy it strikes.',
            '2 sec after a collision, an aftershock strikes up to 5 enemies near its target for 30% of it.',
            'Your marks last 22 sec instead of 18. Each second Sunlight was on its target adds 5% to the collision, up '
            'to 25%.',
            "The collision's splash leaves Moonlight on the enemies it strikes for 6 sec; your flare's splash on a "
            'Moonlit enemy deals 80% more and spends it.',
            'Each flare makes your next Wrath or Starfire within 5 sec cast 40% faster.',
            "Lightning Bolt's flare deals 100% instead of 75% and leaves Sunlight.",
            'A collision on your Moonfire target spreads that Moonfire, for what is left of it, to every enemy its '
            'splash strikes that lacks it.',
            'The flare deals 80% more damage: 72% of your Nature spell power.',
            'Each flare makes your next Starfire within 5 sec cast 50% faster and cost 20% less mana.',
            'Each flare leaves a field 6 yards wide for 4 sec: every second, 12% of your Arcane spell power to up to '
            '5 enemies in it. Fields overlap.',
            'Flares on your Insect Swarm target deal 40% more, and spread that Insect Swarm, for what is left of it, '
            'to up to 4 enemies within 8 yards that lack it.',
            'Every third flare also collides on its target (the splash included), without spending or leaving marks.',
        ],
        'abilities': [
            'Align',
            'Skies',
            'Rupture',
            'Flame Shock',
            'Aftershock',
            'Twilight',
            'Crossed',
            'Orbit',
            'Lightning Bolt',
            'Moonfire',
            'Return',
            'Dominance',
            'Eventide',
            'Insect Swarm',
            'Eclipse',
        ],
        'icons': [
            'M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3',
            'M5 5h.01M19 5h.01M12 12h.01M5 19h.01M19 19h.01M5 5l7 7 7-7M5 19l7-7 7 7',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11ZM12 21v-6',
            'M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M12 12m-6 0a6 6 0 1 0 12 0M12 12m-10 0a10 10 0 1 0 20 0',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M2 12h20M16 7l5 5-5 5',
            'M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0M12 3a9 9 0 0 1 9 9',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M9 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9ZM18 4a4 4 0 1 0 2 6',
            'M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0M12 2v3M12 19v3M2 12h3M19 12h3',
            'M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9Z',
            'M3 17c3-3 6-3 9 0s6 3 9 0M12 4v8',
            'M6 8h.01M12 5h.01M18 8h.01M8 14h.01M16 14h.01M12 19h.01',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M15 5a8 8 0 0 1 0 14',
        ],
    },
    41: {
        'core': "**Barkskin** in Bear Form raises **Ursoc's Guard** (16% of your health); **Maul** releases the "
            '**impact**: **75%** of your attack power plus all it absorbed, and the guard stays.',
        'slots': ['Impact', 'Guard', 'Resolve'],
        'asks': ['How the impact lands', 'How the guard holds', 'What it leaves behind'],
        'texts': [
            'The impact deals 30% more damage.',
            'The impact strikes up to 6 enemies instead of 3.',
            'The impact comes when the guard is used up or runs out instead of with Maul, for 125% of its damage (it '
            'counts all the guard absorbed).',
            'Your Earth Shield healing you during the guard makes the impact deal 20% more. No extra charge is used.',
            'Thunder Clap during the guard makes the impact also deal 20% of your attack power as Nature damage to '
            'each enemy it hits.',
            'Every Swipe in the guard adds its 3% of your maximum health, up to 3 times a guard.',
            'The guard absorbs 20% more.',
            "Mangle's mark has its target deal you 11% less instead of 5%.",
            "The impact on your Mangle target makes it bleed for 30% of the impact's damage over 6 sec.",
            'Earth Shock in the guard adds 4% of your maximum health to it, once a guard.',
            'The impact generates 50% more threat.',
            'The impact heals you for 20% of its damage, up to 3% of your maximum health.',
            'After the impact, your next Maul within 6 sec deals 20% more damage.',
            'The impact while your Regrowth is on you heals you for 60% of your spell power, up to 6% of your '
            'maximum health.',
            'Barkskin while your Rejuvenation is on you also shields you for 6% of your maximum health for 4 sec.',
        ],
        'abilities': [
            'Crush',
            'Pack',
            'Maul',
            'Earth Shield',
            'Thunder Clap',
            'Swipe',
            'Hide',
            'Mangle',
            'Mangle',
            'Earth Shock',
            'Roar',
            'Force',
            'Maul',
            'Regrowth',
            'Rejuvenation',
        ],
        'icons': [
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M4 12h14M14 7l5 5-5 5',
            'M4 4l6 6M10 4v6H4M20 20l-6-6M14 20v-6h6',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
            'M3 20h18M6 20 12 4l6 16',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6ZM12 8v8M8 12h8',
            'M6 9h4l5-4v14l-5-4H6Z',
            'M12 2v20M2 12h20',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M4 12h14M14 7l5 5-5 5',
            'M4 4l6 6M10 4v6H4M20 20l-6-6M14 20v-6h6',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
            'M3 20h18M6 20 12 4l6 16',
        ],
    },
    42: {
        'core': '**Sinister Strike** becomes **Sabre Slash**, **Arcane Shot** becomes **Pistol Shot** and **Rapid '
            'Fire** becomes **Broadside**; every third Slash readies **Opening Shot** for the pistol.',
        'slots': ['Pistol', 'Powder', 'Footwork'],
        'asks': ['How the pistol fires', 'What the powder adds', 'How you move'],
        'texts': [
            'Pistol Shot deals 40% more damage.',
            'Pistol Shot fires twice, 65% of its damage each; only the first grants a combo point.',
            'Pistol Shot spreads in a cone: up to 3 other enemies in front of you, as far as 10 yards past its target, '
            'take half its damage.',
            "Fire Blast's powder explosion deals 35% more damage and hits up to 5 enemies.",
            'Pistol Shot while your Lightning Shield is up also deals 25% of your spell power as Nature damage to its '
            'target.',
            'The Sabre Slash after a Pistol Shot deals 30% more instead of 15%.',
            'Eviscerate while Opening Shot is ready makes your next Pistol Shot deal 15% more for each combo point '
            'instead of 10% (75% at most).',
            "Fire Blast's powder explosion deals 25% more damage and hits up to 5 enemies.",
            "Pistol Shot on your Hunter's Mark target makes your next Sabre Slash within 6 sec deal 25% more damage.",
            'Pistol Shot on your Frost Fever target bursts for 20% of your attack power as Frost damage on up to 3 '
            'enemies within 6 yards, once every 8 sec.',
            'Every second Sabre Slash readies Opening Shot instead of every third.',
            'Pistol Shot makes you move 25% faster for 4 sec.',
            'Pistol Shot gives its 10 Energy back when it hits, once every 6 sec.',
            'Pistol Shot while your Renew is on you heals you for 30% of your spell power, once every 10 sec.',
            'Pistol Shot makes your next Pistol Shot within 12 sec deal 25% more damage.',
        ],
        'abilities': [
            'Caliber',
            'Gunslinger',
            'Scatter',
            'Fire Blast',
            'Lightning Shield',
            'Steel',
            'Eviscerate',
            'Fire Blast',
            "Hunter's Mark",
            'Icy Touch',
            'Draw',
            'Run',
            'Efficient',
            'Renew',
            'Arcane Shot',
        ],
        'icons': [
            'M4 20 20 4M14 4h6v6',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0',
            'M4 12 20 4M4 12l16 0M4 12l16 8',
            'M3 12h6M3 7h9M3 17h9M15 12l6 0M18 9l3 3-3 3',
            'M7 9h10a4 4 0 0 1 0 8H7a4 4 0 0 1 0-8ZM17 13h4M5 17l-2 4M11 17l-2 4',
            'M4 6h4M10 6h4M16 6h4M4 12h4M10 12h4M16 12h4',
            'M20 12a8 8 0 1 1-3-6.2M20 4v5h-5',
            'M4 20 20 4M14 4h6v6',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0',
            'M4 12 20 4M4 12l16 0M4 12l16 8',
            'M3 12h6M3 7h9M3 17h9M15 12l6 0M18 9l3 3-3 3',
        ],
    },
    43: {
        'core': '**Stormbringer**: your swings can reset **Stormstrike**. **Molten Charge**: Stormstrike empowers your '
                'next **Lava Lash**, and **Flame Shock** can reset it. **Eruption**: Lava Lash on a Stormstruck '
                'enemy erupts around it.',
        'slots': ['Stormstrike', 'Lava Lash', 'Storm'],
        'asks': ['How Stormstrike lands', 'How Lava Lash lands', 'What the storm gives'],
        'texts': [
            'Stormstrike becomes Thunderbomb: a bomb thrown at an enemy up to 20 yards away that bursts after 1 sec '
            'for 65% of your weapon damage as Nature damage to every enemy within 8 yards. Stormbringer resets it.',
            'Stormstrike spends up to 3 of your Lightning Shield charges (never the last), each a discharge at its '
            'target.',
            'Stormstrike deals 100% more damage when no other enemy is within 8 yards of its target.',
            'Stormstrike strikes its target twice more over 2 sec, each for 40% of its damage as Nature damage.',
            "Stormbringer's chance is 45% instead of 20%.",
            'Lava Lash becomes Magma Breaker: 35% of your weapon damage as Fire damage to up to 8 enemies in a 10 '
            'yard cone before you, spreading your Flame Shock to every one of them.',
            'Lava Lash spreads your Flame Shock from its target to up to 4 enemies within 8 yards.',
            'Lava Lash burns its target for 40% of your attack power as Fire damage over 6 sec, and each other enemy '
            'its Eruption hits for a quarter of that. A new burn keeps what is left of the last.',
            'Flame Shock resets Lava Lash 60% of the time instead of 25%, and a reset Lava Lash deals 60% more.',
            "Lava Lash deals 100% of your last Stormstrike's damage again as Fire damage, and 40% of that to each "
            "other enemy its Eruption hits.",
            'Stormstrike and Lava Lash raise the Stormfront around you for 16 sec: every 2 sec, 8% of your attack '
            'power as Nature damage to up to 5 enemies within 8 yards.',
            'Alternating Stormstrike and Lava Lash gives you a stack of Tempo: 4% more damage each, up to 5, for 10 '
            'sec.',
            'Each reset of Stormstrike or Lava Lash gives you 40% melee haste for 6 sec.',
            'Each reset of Stormstrike or Lava Lash gives you 3 stacks of Maelstrom Weapon.',
            "Each of the rune's discharges also strikes up to 3 other enemies within 8 yards of its target for half "
            "its damage.",
        ],
        'abilities': [
            'Replaces',
            'Shield',
            'Lone',
            'Echo',
            '45%',
            'Replaces',
            'Flame Shock',
            'Burn',
            'Flame Shock',
            'Echo',
            'Storm',
            'Stacks',
            'Haste',
            'Maelstrom',
            'Ground',
        ],
        'icons': [
            'M5 5l3 3M16 16l3 3M12 2v4M12 18v4',
            'M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6Z',
            'M11 11m-7 0a7 7 0 1 0 14 0a7 7 0 1 0-14 0M11 11h.01',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 4v4l3-2',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 4v4l3-2',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
            'M4 12c3-6 5-6 8 0s5 6 8 0',
            'M4 12h14M14 7l5 5-5 5',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M3 20h18M12 4v12M8 12l4 4 4-4',
        ],
    },
    44: {
        'core': 'Your **Fire Blast**, in Cat Form too, ignites your **Rake** or **Rip** victim: **Cinder Wound**, '
            '70% of your attack power plus 100% of your spell power over 6 sec.',
        'slots': ['Ignition', 'Claws', 'Instinct'],
        'asks': ['How the wound burns', 'What your claws add', 'What the hunt gives'],
        'texts': [
            'Cinder Wound deals 30% more damage.',
            'Blazing Strike hits up to 2 other enemies within 5 yards for half its damage; with none near, its target '
            'takes 25% more.',
            'Cinder Wound deals 15% more damage.',
            'Blazing Strike on your Flame Shock target deals 25% more as Fire damage.',
            'Fire Blast on your Frost Fever target also deals 20% of your attack power as Frost damage, once every 6 '
            'sec.',
            'Fire Blast makes you move 20% faster for 4 sec, and your next Shred within 6 sec gives 10 Energy back.',
            'Ferocious Bite on your Cinder Wound deals its next tick at once, without adding a tick.',
            "Flame Shock's spread reaches 3 enemies instead of 1.",
            'Pyroblast on your Cinder Wound target bursts for 40% of your spell power as Fire damage, once every 8 '
            'sec.',
            'Swipe spreads half of what is left of a Cinder Wound in its reach to one more enemy within 8 yards, once '
            'every 8 sec.',
            'Igniting a Cinder Wound gives you 10 Energy, once every 8 sec.',
            'Blazing Strike deals 40% more damage to its target, as Fire.',
            'When a Cinder Wound runs out, it deals 20% of your attack power as Fire damage to its target.',
            'Fire Blast on a bleeding enemy while your Rejuvenation is on you heals you for 2% of your maximum health, '
            'once every 10 sec.',
            'Rake on your Cinder Wound target makes your next Blazing Strike within 6 sec deal 30% more damage.',
        ],
        'abilities': [
            'Cinder',
            'Flame Shock',
            'Living',
            'Flame Shock',
            'Icy Touch',
            'Shred',
            'Bite',
            'Flame Shock',
            'Pyroblast',
            'Swipe',
            'Renewal',
            'Claws',
            'Scar',
            'Rejuvenation',
            'Rake',
        ],
        'icons': [
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0M4 4l3 3M20 4l-3 3M4 20l3-3M20 20l-3-3',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M5 19 9 15M9 19l4-4M13 19l4-4',
            'M4 14c4-6 12-6 16 0M8 14v3M12 14v4M16 14v3',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
            'M4 12h14M14 7l5 5-5 5',
            'M12 3v9l5 5M12 21a9 9 0 1 0 0-18',
            'M2 12h20M16 7l5 5-5 5',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0-10 0M4 4l3 3M20 4l-3 3M4 20l3-3M20 20l-3-3',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M5 19 9 15M9 19l4-4M13 19l4-4',
            'M4 14c4-6 12-6 16 0M8 14v3M12 14v4M16 14v3',
            'M2 12c5-6 15-6 20 0M2 12c5 6 15 6 20 0',
        ],
    },
    45: {
        'core': 'Your **Icy Touch**, in Cat Form too, lays **Frozen Prey**; your next **Shred** or **Mangle** '
            'shatters it for 200% of your attack power as Frost damage.',
        'slots': ['Shatter', 'Hunt', 'Instinct'],
        'asks': ['How the prey shatters', 'How you mark the hunt', 'What the shatter leaves'],
        'texts': [
            'The shatter deals 15% more damage.',
            'The shatter deals 45% more to an enemy below 35% health.',
            'The shatter also hits up to 3 other enemies within 8 yards for 40% of its damage.',
            'The shatter while your Lightning Shield is up also deals 20% of your spell power as Nature damage.',
            'The shatter on your Flame Shock target also deals 20% of your spell power as Fire damage.',
            'Frozen Wound deals 100% more damage.',
            'Ferocious Bite on your Frozen Wound also deals 20% of your attack power as Frost damage for each combo '
            'point.',
            "Frostbolt's empowering makes the shatter deal 20% more instead of 15%.",
            "The shatter on your Hunter's Mark target also hits one other enemy within 8 yards for half its damage.",
            'The shatter on your Moonfire target extends that Moonfire by 2 sec, up to 6 sec for each cast.',
            'Frost Shock also chills your next Swipe: it becomes Glacial Burst, 100% of your attack power as Frost '
            'damage to up to 8 enemies within 8 yards, each slowed 50% for 4 sec. It does not shatter.',
            'Shattering gives you 8 Energy, once every 9 sec.',
            'Shattering slows the enemy by 30% for 3 sec, and your next Shred deals 30% more damage.',
            'Shattering while your Rejuvenation is on you heals you for 2% of your maximum health, once every 10 sec.',
            'Shattering a mark your Frostbolt empowered makes your next Shred within 6 sec cost 5 less Energy.',
        ],
        'abilities': [
            'Fang',
            'Execute',
            'Claws',
            'Lightning Shield',
            'Flame Shock',
            'Rake',
            'Bite',
            'Frostbolt',
            "Hunter's Mark",
            'Moonfire',
            'Frost Shock',
            'Recovery',
            'Shred',
            'Rejuvenation',
            'Frostbolt',
        ],
        'icons': [
            'M8 3l4 18 4-18',
            'M4 20 12 12M12 12l8-8M12 12l8 2M12 12l2 8',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M4 12h14M14 7l5 5-5 5',
            'M6 12h.01M12 6h.01M18 12h.01M12 18h.01M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11ZM12 10v5',
            'M12 2v20M4 6l16 12M20 6 4 18',
            'M5 19 9 15M9 19l4-4M13 19l4-4',
            'M8 3l4 18 4-18',
            'M4 20 12 12M12 12l8-8M12 12l8 2M12 12l2 8',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-5 4-7 6-11Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M4 12h14M14 7l5 5-5 5',
            'M6 12h.01M12 6h.01M18 12h.01M12 18h.01M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0',
        ],
    },
}

BUILT.update({
    46: {
        'core': '**Blood Boil** links up to 5 enemies to you; **7.5%** of the damage you deal them heals you; **Blood '
            '**Strike** on a link strikes it and pulses to the rest; **Death Strike** becomes **Sanguine Recall**.',
        'slots': ['Communion', 'Reclamation', 'Recall'],
        'asks': ['How the links hold', 'What the blood gives back', 'What the Recall gives'],
        'texts': [
            'Your selected linked enemy deals 5% less damage to you while within 20 yards.',
            "Up to 8 enemies are linked, and the rune's own strikes on links deal 12% more.",
            'Links last 15 sec and reach 30 yards, and Crimson Strike deals 80% of your attack power.',
            'Crimson Communion also lays your Corruption on a linked enemy, once every 18 sec.',
            'Mangle on a linked enemy also strikes and pulses, as Blood Strike does (sharing its 2 sec).',
            'Blood Reclamation heals 9% of the damage.',
            'Blood Strike also leaves 35% of your attack power as Shadow damage over 4 sec on its linked victim. A '
            'refresh keeps what is unpaid.',
            'Communion pulses make their enemies deal 8% less magic damage to you for 4 sec.',
            'A Blood Strike on your Rend target also deals 25% of your attack power as Physical damage.',
            'Blood Strike on a link while your Earth Shield is on you also shields you for 1% of your maximum health '
            'for 4 sec, once every 6 sec.',
            "Sanguine Recall's absorb starts at 5% of your maximum health, 7% at most.",
            "Sanguine Recall's cooldown is 14 sec.",
            'Sanguine Recall also heals you for 2% of your maximum health and deals 45% of your attack power to each '
            'link.',
            'Death Coil on a linked enemy brings Sanguine Recall back 2 sec sooner, once every 8 sec.',
            'Holy Shock healing you while you have a link shields you for 2% of your maximum health for 4 sec, once '
            'every 10 sec.',
        ],
        'abilities': [
            'Bond',
            'Court',
            'Veins',
            'Corruption',
            'Mangle',
            'Feast',
            'Echo',
            'Weakness',
            'Rend',
            'Earth Shield',
            'Throne',
            'Rapid',
            'Blood',
            'Death Coil',
            'Holy Shock',
        ],
        'icons': [],
    },
    47: {
        'core': '**Stoneskin Totem** becomes the **Worldheart Totem**, which follows you; **Frost Shock** holds the '
            'pack for 12 sec, the other **Shocks** shield or burn, **Stormstrike** echoes the last command.',
        'slots': ['Shockcraft', 'Worldheart', 'Enhancement'],
        'asks': ['Which command grows', 'What the totem gives', 'What your strikes add'],
        'texts': [
            "Earth Shock's command absorbs 5% of your maximum health; its echo 3%.",
            "Flame's command deals 60% of your attack power and heals you for 2% of your maximum health plus 0.5% "
            "for each enemy it burns; its echo 60% of that.",
            'The Frost hold starts at 9% instead of 6% (its echo 60% of it), and slows by 45%.',
            'Blood Strike within 6 sec of an Earth command shields you for 2% of your maximum health for 4 sec, once '
            'for each command.',
            'Judgment repeats your last Shock command (within 10 sec) at half strength, once every 8 sec.',
            'Worldguard reduces damage taken by 11%. A shield is still needed.',
            'Commands reach 12 yards (Flame up to 8 enemies), and the Frost hold grows 1.6% for each enemy held '
            'instead of 1% (9.6% more at most).',
            "Place Worldheart's cooldown is 5 sec, and placing it makes you move 25% faster for 3 sec: enemies in "
            "your Frost hold deal you 10% less meanwhile.",
            'Standing in your Consecration with Worldguard up shields you for 2% of your maximum health for 4 sec, '
            'once every 8 sec.',
            'Your Earth Shield healing you with Worldguard up makes your next Shock command within 6 sec 20% '
            'stronger, once every 8 sec.',
            'Lava Lash also repeats your last Shock command at 60% strength, and an echo can come every 4 sec.',
            "Magma Lash's line deals 30% of your attack power a tick and is 5 yards wide.",
            'Lava Lash also heals you for 1.5% of your maximum health, once every 4 sec.',
            'Thunder Clap repeats your last Shock command (within 10 sec) at half strength, once every 8 sec.',
            'Death Coil with Worldguard up heals you for 30% of your spell power, at most 2% of your maximum health, '
            'once every 8 sec.',
        ],
        'abilities': [
            'Earth',
            'Flame',
            'Winter',
            'Blood Strike',
            'Judgment',
            'Deepstone',
            'Wide',
            'Striding',
            'Consecration',
            'Earth Shield',
            'Resonant',
            'Molten',
            'Stone',
            'Thunder Clap',
            'Death Coil',
        ],
        'icons': [],
    },
    48: {
        'core': '**Bind: Voidwalker** binds a Voidwalker to you as Covenant Armor (armor past the cap counts); **Soul '
            'Siphon** Hollows its victim; **Shadow Ward** becomes **Dark Intercession**.',
        'slots': ['Covenant Armor', 'Siphon', 'Intercession'],
        'asks': ['What the armor holds', 'What the siphon draws', 'How the guardian intercedes'],
        'texts': [
            'Armor past the cap counts for more: 1.6% less physical damage for each 1,000 (18% at most).',
            'While bound, magic damage taken is 18% lower.',
            'Covenant Lash gives back 1% of your base mana and heals you for 0.5% of your maximum health, once every '
            '2 sec.',
            'While bound, Blood Strike shields you for 2% of your maximum health for 4 sec, once every 8 sec.',
            'While bound, your own Earth Shield healing you also shields you for 1% of your maximum health for 4 '
            'sec, once every 8 sec.',
            'Soul Siphon heals 2.25% of your maximum health a tick.',
            'Each Soul Siphon tick also shields you for 1% of your maximum health for 3 sec, adding to what is left, '
            'up to 3%.',
            'Soul Siphon no longer slows you and reaches 30 yards, and its victim is Hollowed for 20% instead of '
            '16%.',
            'Soul Siphon on your Corruption target deals 15% more, heals 0.5% more a tick, and makes it last 1 sec '
            'longer a tick (up to 6 sec for each cast).',
            'Soul Siphon on your Frost Fever target also deals 10% of your spell power as Frost damage and heals '
            '0.25% more a tick.',
            'Dark Intercession reduces damage taken by 22%.',
            'During Intercession, Covenant Lash hits up to 7 more enemies for 75% of its damage.',
            "Dark Intercession's cooldown is 24 sec, and it heals you for 2% of your maximum health.",
            'Judgment during Dark Intercession lashes its target for 25% of your spell power as Shadowflame damage, '
            'once every 6 sec.',
            'While bound, Blood Boil brings Dark Intercession back 2 sec sooner and shields you for 1% of your '
            'maximum health for 4 sec, once every 8 sec.',
        ],
        'abilities': [
            'Abyssal',
            'Nether',
            'Hunger',
            'Blood Strike',
            'Earth Shield',
            'Deep',
            'Ward',
            'Unfettered',
            'Corruption',
            'Icy Touch',
            'Manifest',
            'Legion',
            'Petition',
            'Judgment',
            'Blood Boil',
        ],
        'icons': [],
    },
    49: {
        'core': '**Shadow Bolt** on your **Corruption** target, or a **Seed of Corruption** bursting, opens a '
            '**Hungering Rift** (3 at most) that lashes it and your Corruption targets near it every 2 sec.',
        'slots': ['Maw', 'Anchor', 'Appetite'],
        'asks': ['How the rift bites', 'Where the rift holds', 'What the rift feeds on'],
        'texts': [
            'Lashes deal 60% more to their host.',
            'Lashes strike the other Corruption targets for 50% instead of 30%, within 12 yards.',
            "A Seed of Corruption detonation on a Rift's host makes that Rift lash at once (it keeps its rhythm).",
            'Each enemy a lash strikes that carries your Immolate also takes 20% of your spell power as Fire damage.',
            'Lashes deal 60% more to a host carrying your Haunt, and make Haunt last 1 sec longer (up to 4 sec a '
            'cast).',
            'Rifts last 8 sec instead of 6 (a fourth lash).',
            'A Rift stays where it opened, reaching its host within 20 yards; each lash in a row deals 15% more (45% '
            'at most).',
            'Up to 4 Rifts at once.',
            'Lashes deal 30% more to enemies carrying your Shadow Word: Pain.',
            'A Rift a Seed of Corruption opens lashes at once.',
            'Each lash leaves 50% of its damage again as Shadow damage over 6 sec on every enemy it strikes.',
            'Every third lash of a Rift erupts for 27% of your spell power on up to 5 enemies near its host; if the '
            'host dies first, it erupts for half.',
            'Each lash makes its Rift last 1 sec longer (up to 4 sec a Rift); when the host dies, the Rift moves to a '
            'Corruption target within 15 yards.',
            'Every third lash of a Rift also deals 60% of your spell power as Shadow damage to each enemy it strikes '
            'that carries your Curse of Agony.',
            'When a Rift closes (it runs out or a new one replaces it), it collapses for 27% of your spell power on '
            'its host and every Corruption target within 8 yards.',
        ],
        'abilities': [
            'Bite',
            'Gaping',
            'Seed',
            'Immolate',
            'Haunt',
            'Lingering',
            'Stays put',
            'Four',
            'Shadow Word: Pain',
            'Seed',
            'Over time',
            'Every third',
            'Grows',
            'Curse of Agony',
            'Collapse',
        ],
        'icons': [],
    },
    50: {        'icons': [],
    },
    50: {
        'core': '**Howling Blast** calls the **Northwind gale** about the pack; **Obliterate** and **Frost Strike** '
            'whip it up, and **Obliterate** at its peak unleashes the **Howling Storm**.',
        'slots': ['Gale', 'Wind', 'Winter'],
        'asks': ['How the gale cuts', 'What whips it up', 'What the storm leaves'],
        'texts': [
            'The gale deals 25% more damage.',
            'Obliterate on a marked enemy tears a rime blade out of the gale: 40% of your attack power as Frost '
            'damage, piercing up to 2 enemies behind it for half.',
            'Obliterate and Frost Strike whip the gale up 2 stacks instead of 1.',
            'The Howling Storm deals 60% more damage.',
            'Each gale tick chips a rime shard off its enemy into one other enemy within 5 yards for 30% of the tick.',
            'Icy Touch on a marked enemy whips the gale up 4 stacks instead of 2.',
            'The frozen ground deals 50% more damage and slows its enemies by 25%.',
            "Frost Strike's wind deals 24% of your attack power instead of 12%.",
            'Horn of Winter blows a gust through the gale: 30% of your attack power as Frost damage to every marked '
            'enemy, and 2 stacks of Gale Force.',
            'The gale deals 40% more damage to enemies in your Death and Decay.',
            'The Howling Storm makes you 10% faster for 5 sec, and your next Frost Strike within 6 sec deals 50% '
            'more.',
            'The Howling Storm leaves 30% of its damage again on each enemy as Frost damage over 6 sec.',
            'The gale calms to 1 stack of Gale Force after the storm instead of none.',
            'After the Howling Storm, your next Death Strike within 6 sec heals 30% more.',
            'The gale deals 50% more damage to your Frost Fever targets.',
        ],
        'abilities': [
            'Sharper',
            'Rime blade',
            'Faster',
            'The storm',
            'Shards',
            'Icy Touch',
            'Chains of Ice',
            'Frost Strike',
            'Horn of Winter',
            'Death and Decay',
            'Frost Strike',
            'Over time',
            'The calm',
            'Death Strike',
            'Frost Fever',
        ],
        'icons': [],
    },
    51: {
        'core': '**Steady Shot** and **Arcane Shot** build **Aim**; **Aimed Shot** becomes **Trueshot**, a 1.5 sec '
            'windup that spends it all in one shot, piercing up to 4 enemies behind its target.',
        'slots': ['Shot', 'Mark', 'Recovery'],
        'asks': ['How the shot lands', 'What the mark adds', 'What follows the shot'],
        'texts': [
            "Trueshot's pierce deals 40% of its hit instead of 20%.",
            'Trueshot always flies the wide line (as after Multi-Shot), pierces up to 6, and the pierced take 50% '
            'more.',
            'Trueshot on your marked target also bounces to 2 enemies within 8 yards for 30% of its hit.',
            'Multi-Shot gives 2 Aim for each enemy it hits past the first (4 at most), and Aim holds up to 7.',
            "Silencing Shot's payload also strikes every pierced enemy for 75% of your ranged attack power as Arcane "
            'damage.',
            'Trueshot deals 25% more to its target.',
            'Exposed Target makes your next 2 Arcane Shots or Chimera Shots there deal 60% more instead of one 20%.',
            "Silencing Shot's payload deals 110% of your ranged attack power instead of 30%.",
            'Trueshot on your Serpent Sting target also deals 40% of your ranged attack power as Nature damage.',
            'Trueshot winds up for 2.5 sec instead, but each Aim adds 45% of your ranged attack power instead of 25%.',
            'Trueshot has 6% more critical strike chance for each Aim it spends (30% at 5).',
            'Trueshot deals 50% more to an enemy below 35% health.',
            'After Trueshot, your next Arcane Shot within 6 sec deals 35% more and gives 2 more Aim.',
            "After Trueshot, your next 2 Steady Shots cast 50% faster and each takes 2 sec off Trueshot's cooldown "
            'instead of 1.',
            "Trueshot finishes Arcane Shot's cooldown, and Arcane Shot gives 2 Aim instead of 1.",
        ],
        'abilities': [
            'Pierce',
            'Wide',
            "Hunter's Mark",
            'Multi-Shot',
            'Silencing Shot',
            'Harder',
            "Hunter's Mark",
            'Silencing Shot',
            'Serpent Sting',
            '2.5 sec',
            'Deadeye',
            'Execute',
            'Arcane Shot',
            'Steady Shot',
            'Arcane Shot',
        ],
        'icons': [],
    },
    52: {
        'core': '**Holy Shock**, **Power Word: Shield** and **Renew** place an **Echo**; your next direct heal '
            'releases them all, and every 5 Echoes released charge a **Crimson Burst**.',
        'slots': ['Echo', 'Bloom', 'Benediction'],
        'asks': ['How your Echoes spread', 'What your heals leave behind', 'What the fifth Benediction does'],
        'texts': [
            'Binding Heal or Divine Favor becomes Verdant Embrace: leap to an ally, heal and Echo them.',
            'Echoes heal for 60% of the releasing heal instead of 45%.',
            'Renew or Reversion plants a Bloom; your next direct heal there heals the most injured ally nearby.',
            "Holy Shock Echoes its target and your Beacon of Light's ally.",
            'Each ally your Prayer of Mending lands on is Echoed.',
            'Renew becomes Reversion: a heal over time that ticks twice below half health.',
            'Releasing your Echoes leaves one of them in place, once every 8 sec.',
            "An Echo on your Beacon of Light's ally heals for 90% instead of 45%.",
            "An Echo's heal also heals 20% more of itself over 4 sec.",
            'Circle of Healing Echoes up to 2 of the allies it heals.',
            'Prayer of Healing becomes Dream Breath: a cone of healing that spends 5 Benediction to Echo everyone.',
            'Greater Heal or Holy Light becomes Spiritbloom: a heal that splits to the 3 most injured nearby.',
            'Your 5th Benediction sends a bubble ahead of you, shielding allies it touches and Echoing the first.',
            'Your 5th Benediction makes your next 2 direct heals instant.',
            'The Crimson Burst heals 25% more and cleanses a magic effect or disease from each ally it heals.',
        ],
        'abilities': [
            'Replaces',
            '60%',
            'Bloom',
            'Holy Shock',
            'Prayer of Mending',
            'Replaces',
            'Kept',
            'Beacon',
            'Heal over time',
            'Circle of Healing',
            'Replaces',
            'Replaces',
            'Bubble',
            'Instant',
            'Cleanse',
        ],
        'icons': [],
    },
    53: {
        'core': '**Rejuvenation** stacks up to 3 times on one ally, each extra one half again as strong, and above 90% '
            'health or on a full stack it **seeks** the most injured instead.',
        'slots': ['Grove', 'Seeking', 'Bloom'],
        'asks': ['How deep the grove grows', 'How it seeks the injured', 'What the full grove does'],
        'texts': [
            'Your extra Rejuvenations heal 20% more.',
            'Rejuvenation stacks up to 4 times.',
            'Your own Rejuvenation heals 25% more for each extra Rejuvenation on its ally.',
            'Nourish on a full stack renews all its Rejuvenations, and heals 8% more for each of them.',
            'Your extra Rejuvenations on an ally with your Thorns heal 25% more.',
            'Wild Growth grows a stack on up to 4 allies instead of 2.',
            'Your Rejuvenations, your own and the extra ones, last 18 sec instead of 15.',
            "Lifebloom's bloom renews the full stack on its ally, or grows a stack there.",
            'Tranquility grows a stack on each ally it heals that carries your Rejuvenation, once every 8 sec.',
            'Swiftmend on a full stack does not consume your Rejuvenation there.',
            'Swiftmend heals 40% more for each extra Rejuvenation instead of 20%.',
            'Swiftmend on a full stack also heals up to 4 injured allies within 10 yards for 50% of its heal.',
            'A stack grown full or renewed in full shields its ally for 60% of your spell power for 6 sec.',
            'Wild Growth heals 15% more on an ally for each of your Rejuvenations on them.',
            'Innervate on an ally with your Rejuvenation grows it to the full stack.',
        ],
        'abilities': [
            'Stronger',
            'Four',
            'Heartwood',
            'Nourish',
            'Thorns',
            'Wild Growth',
            '18 sec',
            'Lifebloom',
            'Tranquility',
            'Swiftmend',
            'Swiftmend',
            'Swiftmend',
            'Shield',
            'Wild Growth',
            'Innervate',
        ],
        'icons': [],
    },
    54: {
        'core': '**Shield Block** raises an **Iron Bulwark**: every block in it mends you; **Shield Slam** releases '
            'what it held as an **Iron impact** that mends you for each enemy it hits.',
        'slots': ['Impact', 'Empowerment', 'Hold'],
        'asks': ['How the impact lands', 'What makes it stronger', 'What the bulwark gives you'],
        'texts': [
            'The Iron impact deals 30% more damage.',
            'The Iron impact deals 30% more damage to every enemy past its first.',
            'The impact is released when the bulwark ends instead of on Shield Slam, for 125%; Shield Slam in the '
            'bulwark still adds its share.',
            'Shockwave in the bulwark releases the impact once more, for 60% of its damage and 25% of its mending.',
            'Concussion Blow in the bulwark makes the impact also deal 25% of your attack power to its first target.',
            'Revenge makes the impact 40% stronger instead of 20%.',
            'After Thunder Clap, the impact reaches 12 yards.',
            'Devastate makes the impact 30% stronger instead of 15%.',
            'Devastate in the bulwark also makes your next Revenge deal 20% more.',
            'The impact on your Rend target also makes it bleed for 30% of the impact over 6 sec.',
            'The bulwark absorbs 20% more.',
            'Shield Slam makes you 20% faster and absorbs 3.6% of your maximum health, for 4 sec.',
            'The impact causes 60% more threat, and the enemies it hits deal you 4% less damage for 6 sec.',
            'Revenge in the bulwark mends you for 1.5% of your maximum health for each enemy within 8 yards (12% at '
            'most).',
            'The impact heals you for 2% of your maximum health, 5% under Shield Wall, once every 10 sec.',
        ],
        'abilities': [
            'Stronger',
            'Eight',
            'Shield Slam',
            'Shockwave',
            'Concussion Blow',
            'Revenge',
            'Thunder Clap',
            'Devastate',
            'Devastate',
            'Rend',
            'Stronger',
            'Shield Slam',
            'Threat',
            'Last Stand',
            'Shield Wall',
        ],
        'icons': [],
    },
    55: {
        'core': '**Mortal Strike** opens a **Tempo**; each different blow is a **Beat**. At 4, the **Crescendo** '
            'breaks over the pack.',
        'slots': ['Rhythm', 'Crescendo', 'Cadence'],
        'asks': ['How the Beats build', 'What the payoff does', 'What carries you between'],
        'texts': [
            'Tempo lasts 10 sec instead of 8.',
            'Repeating an ability no longer loses a Beat: it adds one.',
            'Beats stack to 5; the Crescendo deals 190% more instead of 150%.',
            'Rend counts as two Beats, and your Rend ticks 20% harder in Tempo.',
            'In Sweeping Strikes, each Beat also strikes a second enemy for 40% of your weapon damage.',
            'The Crescendo Wave hits up to 8 other enemies and deals 20% more to them.',
            'The Crescendo also bleeds its target for 60% of its hit over 6 sec.',
            'After a Crescendo, your next Execute within 5 sec works at any health, free, 80% more.',
            'Bladestorm at 4 Beats spends them: each spin 25% more and a Crescendo Wave at 40%.',
            'A Crescendo makes Overpower usable for 5 sec, as if your target had dodged.',
            'A Crescendo refunds 20 Rage.',
            'A Crescendo heals you for 3% of your maximum health.',
            'A Crescendo leaves 1 Beat in the new Tempo, once every 15 sec.',
            'In Death Wish, each Beat gives 6%; each Crescendo takes 15 sec off Death Wish.',
            'Victory Rush can be used for 10 sec after any Crescendo, and counts as a Beat.',
        ],
        'abilities': ['Longer', 'Forgiving', 'Five', 'Rend', 'Sweeping Strikes', 'Eight', 'Bleed', 'Execute',
                      'Bladestorm', 'Overpower', 'Rage', 'Heal', 'One left', 'Death Wish', 'Victory Rush'],
        'icons': [],
    },
    56: {
        'core': '**Your diseases** raise **Festering Husks**; **Death Coil** bursts them together, each '
            'stronger for every Husk.',
        'slots': ['Rot', 'Burst', 'Plague'],
        'asks': ['The Husks themselves', 'How they break', 'What the bursts leave'],
        'texts': [
            'Bursts deal 40% more damage.',
            'Up to 5 Husks, and Blood Strike raises one too, once every 30 sec.',
            'Husks last 20 sec and swing 15% harder.',
            "Husks deal 25% more to your ghoul's target; each Husk takes 10 sec off Raise Dead.",
            'Raising a Husk restores a Bone Shield charge; while it holds, your Husks deal 35% more.',
            'Each bursting Husk has a 20% chance to raise a new Husk where it burst.',
            'A Husk in your Death and Decay bursts for 250% more instead of 50%.',
            'Pestilence bursts Husks at 130% instead of 70%.',
            'Corpse Explosion bursts every Husk for 130%; no corpse needed.',
            'Enemies hit by a burst also take 15% of it over 10 sec as Unholy Blight.',
            'Bursts lengthen your diseases on every enemy they hit by 2 sec.',
            'Enemies hit by a burst take 15% more Shadow damage from you for 8 sec.',
            'Death Pact may consume a Husk instead of your ghoul, healing you for 20%.',
            "Your Gargoyle's strikes raise a Husk on their target, once every 8 sec.",
            'Each Husk bursting in Anti-Magic Shell shields you for 2% of your maximum health.',
        ],
        'abilities': ['Stronger', 'Five', 'Longer', 'Raise Dead', 'Bone Shield', 'Echo', 'Death and Decay',
                      'Pestilence', 'Corpse Explosion', 'Unholy Blight', 'Diseases', 'Shadow', 'Death Pact',
                      'Summon Gargoyle', 'Anti-Magic Shell'],
        'icons': [],
    },
    57: {
        'core': '**Throw Glaive** buries the glaive; **Chaos Strike** charges it; **Recall Glaive** tears it back '
            'through everything between.',
        'slots': ['Anchor', 'Recall', 'Fury'],
        'asks': ['How the glaive holds', 'How it comes back', 'What the catch gives'],
        'texts': [
            'The glaive stays 15 sec and holds up to 7 Charges.',
            'A second glaive in the ricochet target: its Charges the first, 30% of its recall.',
            'The Anchored enemy burns for 4% of your attack power as Shadow damage a second.',
            'During Metamorphosis, Chaos Strike adds two Charges.',
            'Felblade into the Anchored enemy adds three Charges.',
            'The recall cuts a path 3 yards wide on each side instead of 1.5.',
            'Enemies the recall cuts bleed for 20% of its hit over 6 sec.',
            "Fel Rush's recall deals 100% instead of 60%.",
            'Chaos Nova near the Anchored enemy adds 3 Charges, then recalls it, stunning for 1 sec.',
            'Eye Beam adds a Charge every 0.2 sec instead of 0.5.',
            'Catching the glaive generates 5 Rage per Charge.',
            'Catching it at 5 Charges takes 4 sec off Throw Glaive.',
            'Catching it at 5 Charges gives you Blur for 4 sec; Chaos Strike 25% more meanwhile.',
            'Vengeful Retreat recalls the glaive at full strength as you leap.',
            'Fel Barrage near the Anchored enemy adds a Charge every 0.25 sec.',
        ],
        'abilities': ['Longer', 'Two', 'Burn', 'Metamorphosis', 'Felblade', 'Wider', 'Bleed', 'Fel Rush',
                      'Chaos Nova', 'Eye Beam', 'Rage', 'Throw Glaive', 'Blur', 'Vengeful Retreat', 'Fel Barrage'],
        'icons': [],
    },
    58: {
        'core': '**Rend** condemns; every blow carves a **Wound**. At 5, **Execute** passes the **Sentence** at any '
            'health.',
        'slots': ['Cut', 'Sentence', 'Oath'],
        'asks': ['How the Wounds are carved', 'What the payoff does', 'What carries you between'],
        'texts': [
            'Each Wound raises your Physical damage to the Condemned by 5% instead of 3%.',
            'Wounds stack to 7, and the Sentence needs 7 (5 below 20% health).',
            'Your Rend on the Condemned ticks 15% harder for each Wound.',
            'Slam on the Condemned carves 2 Wounds.',
            'Heroic Strike and Cleave on the Condemned carve a Wound and cost 5 less Rage.',
            'The axe deals 30% more.',
            'The axe deals 10% more, and strikes up to 4 others within 8 yards for 25% of it.',
            'The Sentence also bleeds the Condemned for 15% of the axe over 6 sec.',
            'Bladestorm spins carve Wounds; each Sentence takes 30 sec off Bladestorm.',
            'The axe deals 60% more to an enemy below 35% health.',
            'A Sentence refunds 20 Rage.',
            'A Sentence heals you for 4% of your maximum health.',
            'A Sentence leaves 1 Wound on the Condemned.',
            'Berserker Rage carves 2 Wounds into the Condemned and gives 10 Rage.',
            'In Death Wish, Mortal Strike carves 3; each Sentence takes 10 sec off Death Wish.',
        ],
        'abilities': ['Deeper', 'Seven', 'Rend', 'Slam', 'Heroic Strike', 'Heavier', 'Pack', 'Bleed', 'Bladestorm',
                      'Below 35%', 'Rage', 'Heal', 'One left', 'Berserker Rage', 'Death Wish'],
        'icons': [],
    },
    59: {
        'core': 'Your strikes stoke **Zeal**; **Judgement** spends it all and the sky passes the **Verdict**.',
        'slots': ['Zeal', 'Verdict', 'Sentence'],
        'asks': ['How it builds', 'The hammer', 'What the Verdict leaves'],
        'texts': [
            'Crusader Strike grants 2 Zeal.',
            'Exorcism grants 2 Zeal and casts 50% faster.',
            'Every 4th hit of your Seal of Righteousness grants 1 Zeal.',
            'Divine Storm grants 1 Zeal for each enemy it strikes, up to 3 (2 on a lone one).',
            "Judgement's cooldown is 8 sec instead of 10.",
            'The Verdict deals 25% more.',
            '1.5 sec after the Verdict, a second hammer falls for 30% of it.',
            'In your Consecration the Verdict deals 30% more and strikes the others there for 20%.',
            'The Verdict readies Exorcism, instant; Exorcism calls a lesser Verdict.',
            'The Verdict readies Crusader Strike, whose next hit adds 80% of your power as Holy.',
            'The Verdict sentences its enemy: your Holy damage to it 15% higher for 10 sec.',
            'The Verdict deals 60% more to an enemy below 35% health.',
            "The Verdict's enemy burns for 25% of its hit over 6 sec.",
            'A Verdict on 4 or more Zeal: 25% attack and casting speed for 6 sec.',
            'Each Zeal the Verdict spends takes 4 sec off Avenging Wrath.',
        ],
        'abilities': ['Crusader Strike', 'Exorcism', 'Seal', 'Divine Storm', 'Judgement', 'Heavier', 'Echo',
                      'Consecration', 'Exorcism', 'Crusader Strike', 'Holy', 'Below 35%', 'Burn', 'Haste',
                      'Avenging Wrath'],
        'icons': [],
    },
    63: {
        'core': 'Every new strike coils the **dragon**; **Rising Sun Kick** at 5 **Coils** sets it loose.',
        'slots': ['Flow', 'Dragon', 'Spirit'],
        'asks': ['How the Coils build', 'The payoff', 'What follows the dragon'],
        'texts': [
            'Tiger Palm adds 2 Coils.',
            'Blackout Kick right after Tiger Palm adds 2 Coils.',
            'Each Fists of Fury strike adds a Coil (4 a channel).',
            'Spinning Crane Kick adds a Coil for each combo point spent past 2.',
            'A repeated strike adds a Coil too, and each Coil gives 3% instead of 2%.',
            'The dragon deals 35% more.',
            'A second dragon follows 1 sec later for 35% of the first.',
            'The dragon coils around its target, dealing 40% of its hit over 6 sec.',
            'The dragon breathes on every enemy within 8 yards of its target for 25% of its hit.',
            'Rising Dragon readies Whirling Dragon Punch; its next deals 50% more.',
            'Each Rising Dragon takes 10 sec off Storm, Earth, and Fire.',
            'Rising Dragon restores 40 Energy.',
            'Rising Dragon readies Blackout Kick; your next 2 deal 100% more.',
            'Rising Dragon awards 3 combo points.',
            'The dragon deals 60% more to an enemy below 35% health.',
        ],
        'abilities': ['Tiger Palm', 'Blackout Kick', 'Fists of Fury', 'Spinning Crane Kick', 'Repeats', 'Stronger',
                      'Two', 'Coil', 'Breath', 'Whirling Dragon Punch', 'Storm, Earth, and Fire', 'Energy',
                      'Blackout Kick', 'Combo points', 'Below 35%'],
        'icons': [],
    },
    60: {
        'core': "**Holy Shield** takes a share of your party's blows as **Burden**; **Avenger's Shield** returns it "
            'as **Aegis Wards** on you and every ally.',
        'slots': ['Burden', 'Aegis', 'Vow'],
        'asks': ['How the Burden gathers', 'What the shield leaves', 'How you stand for them'],
        'texts': [
            "The Oath takes 15% of your party's damage instead of 10%, and the Burden gathers 125% of what you take "
            'for them.',
            "The Burden gathers 33% of your target's damage instead of 25%.",
            'Each attack Holy Shield blocks adds 0.5% of your maximum health to the Burden.',
            'Each Consecration tick adds 0.25% of your maximum health to the Burden for each enemy in it (1% a second '
            'at most).',
            'Your Judgement adds 5% of your maximum health to the Burden.',
            'The Aegis Wards last 22 sec and absorb 5% more.',
            "Your own ward is 7% larger; the party's are half as large.",
            "The party's wards are twice as large (15% of the Burden each).",
            'Hammer of the Righteous adds 4.5% of your maximum health to every Aegis Ward still holding.',
            "Avenger's Shield hits 2 more enemies, and its Burden strike deals 60% more.",
            "Hand of Sacrifice's cooldown is 1 min shorter, and the Burden gathers 50% more while it lasts.",
            "Divine Protection's cooldown is 1 min shorter; it gives each party member within 30 yards a ward of 15% "
            'of your maximum health, and the Burden gathers three times as fast in it.',
            'Righteous Defense adds 5% instead of 3%, and your target deals you 6% less damage for 6 sec.',
            "The Oath's damage reaches you 35% lower (the Burden still gathers all of it).",
            'When your own Aegis Ward is used up, you are healed for 9% of your maximum health.',
        ],
        'abilities': [
            'Party',
            'Your target',
            'Holy Shield',
            'Consecration',
            'Judgement',
            'Longer',
            'Your ward',
            'Party',
            'Hammer of the Righteous',
            'Two more',
            'Hand of Sacrifice',
            'Divine Protection',
            'Righteous Defense',
            'Blessing of Sanctuary',
            'Heal',
        ],
        'icons': [],
    },
    61: {
        'core': '**Immolate** raises a **Pyre**, **Incinerate** and **Shadow Bolt** add **Cinders**, and '
            '**Conflagrate** collapses it in a burst of fire.',
        'slots': ['Kindling', 'Collapse', 'Ash'],
        'asks': ['How the Pyre fills', 'What the collapse does', 'What the collapse leaves'],
        'texts': [
            "A critical Incinerate or Shadow Bolt on the Pyre's enemy adds 2 Cinders.",
            'The Pyre holds 8 Cinders.',
            "Searing Pain on the Pyre's enemy adds 2 Cinders.",
            "Your Immolate's ticks on the Pyre's enemy each add a Cinder.",
            "While your Curse of Doom is on the Pyre's enemy, the Pyre burns twice as hard.",
            "The collapse deals 35% more to the Pyre's enemy.",
            'The collapse strikes the other enemies for 60% of its damage instead of 30%.',
            'After a collapse, your next 3 Incinerates or Shadow Bolts cast 30% faster.',
            "Chaos Bolt on the Pyre's enemy collapses the Pyre at 60% without spending its Cinders, and adds 1 Cinder "
            '(not 2).',
            'A collapse leaves 2 of its Cinders in the Pyre.',
            'Every enemy the collapse strikes burns for 45% more of its damage over 6 sec.',
            'Each Cinder a collapse spends takes 1.2 sec off your next Soul Fire within 10 sec (5 Cinders: instant).',
            "A collapse rains ash on the Pyre's spot for 6 sec: 10% of your spell power as Fire damage each second to "
            'up to 5 enemies within 8 yards.',
            'Each Cinder a collapse spends raises your Fire damage by 5% for 10 sec (25% at most).',
            "Conflagrate and your Immolate deal 40% more to the Pyre's enemy.",
        ],
        'abilities': [
            'Crits',
            'Eight',
            'Searing Pain',
            'Immolate',
            'Curse of Doom',
            'Stronger',
            'Splash',
            'Faster',
            'Chaos Bolt',
            'Two kept',
            'Burn',
            'Soul Fire',
            'Rain of Fire',
            'Fire damage',
            'Immolate',
        ],
        'icons': [],
    },
    62: {
        'core': '**Power Word: Shield** lays a **Silver Ward**; each shield that breaks gives a **Vigil**, and '
            '**Penance** spends them in a **Silver Nova** that wards the group.',
        'slots': ['Ward', 'Vigil', 'Penance'],
        'asks': ['What the wards do', 'How the ring fills', 'What Penance does'],
        'texts': [
            'Your Silver Wards absorb 40% more.',
            'A Silver Ward that breaks heals its ally for 30% of its size.',
            'Renew lays a Silver Ward of 100% of your spell power on its ally.',
            'Binding Heal lays a Silver Ward of 25% of your spell power on its ally and on you.',
            'Each jump of your Prayer of Mending lays a Silver Ward of 40% of your spell power.',
            'Your shields also give a Vigil once they have absorbed half.',
            "The Silver Nova's Wards are 4% stronger for each Vigil it spends (40% at 10).",
            "The Silver Nova's Wards give half a Vigil each as they break.",
            'The first 3 jumps of each Prayer of Mending give a Vigil each.',
            "Pain Suppression's cooldown is 45 sec.",
            "The Silver Nova's Wards are 30% stronger.",
            "Penance's cooldown is 8 sec.",
            'The Silver Nova also heals each ally it wards for 25% of its Ward.',
            'Greater Heal also spends your Vigils: its ally gains a Silver Ward of 260% of your spell power for each '
            'Vigil.',
            'Prayer of Healing also spends your Vigils, as a Silver Nova 30% stronger on everyone it heals.',
        ],
        'abilities': [
            'Stronger',
            'Heal',
            'Renew',
            'Binding Heal',
            'Prayer of Mending',
            'Half',
            'Stronger',
            'Echo',
            'Prayer of Mending',
            'Pain Suppression',
            'Stronger',
            'Faster',
            'Heal',
            'Greater Heal',
            'Prayer of Healing',
        ],
        'icons': [],
    },
    64: {
        'core': '**Shear** and **Immolation Aura** tear **Soul Fragments** that circle you; **Soul Cleave** and your '
            'other spenders **consume** them to heal or shield you.',
        'slots': ['Harvest', 'Reliquary', 'Feast'],
        'asks': ['How the souls are torn', 'How they are kept', 'How they are spent'],
        'texts': [
            'Each Shear has a 35% chance to shatter a second fragment.',
            "Immolation Aura's middle pulse shatters fragments too: 2 from your target and 1 from each other enemy it "
            'burns.',
            "Sigil of Chains' cooldown is 30 sec shorter; as it pulls, your target shatters 3 fragments and each "
            'other enemy it holds 1.',
            "Fiery Brand's cooldown is 30 sec shorter; the branded enemy shatters a fragment each time you hit it, "
            'once a sec.',
            'Each enemy Throw Glaive hits shatters a fragment.',
            'Up to 15 fragments circle you instead of 10.',
            'A fragment that has circled you 4 sec or more heals 30% more.',
            'While 4 or more fragments circle you, you take 5% less damage.',
            'In Fel Metamorphosis, fragments heal 35% more and each Shear shatters one more.',
            'Blur also consumes every fragment into an absorb of 9% of your maximum health each, for 10 sec.',
            "Soul Cleave's fragments heal 20% more.",
            'Each fragment Soul Cleave consumes also heals 1.8% of your maximum health over 6 sec.',
            "Spirit Bomb's fragments deal 14% of your attack power each and heal 110% of a fragment's instead of "
            'half.',
            "Soul Barrier's cooldown is 10 sec shorter, and its fragments add 7.5% each.",
            'Demon Spikes consumes up to 5 fragments, and they heal 20% more.',
        ],
        'abilities': [
            'Shear',
            'Immolation Aura',
            'Sigil of Chains',
            'Fiery Brand',
            'Throw Glaive',
            'Fifteen',
            'Ripened',
            'Less damage',
            'Fel Metamorphosis',
            'Blur',
            'Stronger',
            'Over time',
            'Spirit Bomb',
            'Soul Barrier',
            'Demon Spikes',
        ],
        'icons': [],
    },
    65: {
        'core': '**Shadow Word: Pain** and **Mind Sear** gather **Whispers** on every enemy; **Mind Blast** unleashes '
            'them all in a **Psychic Tide**.',
        'slots': ['Whispers', 'Tide', 'Madness'],
        'asks': ['How the Whispers gather', 'What the Tide does', 'What the Tide leaves'],
        'texts': [
            'Whispers gather up to 8 on an enemy.',
            "Your Vampiric Touch's ticks add a Whisper to every enemy within 10 yards of its enemy.",
            "Your Devouring Plague's ticks add 2 Whispers to its enemy and deal 25% more damage.",
            'A Tide leaves 2 Whispers on each enemy it strikes.',
            'Your Mind Sear also strikes its own target for half a tick, and adds a Whisper there.',
            'The Tide deals 30% more damage.',
            'Enemies the Tide strikes take 10% more Shadow damage from you for 8 sec.',
            "Shadow Word: Death's Tide counts every Whisper twice.",
            "Each enemy the Tide strikes takes 0.5 sec off Mind Blast's cooldown (2.5 sec at most).",
            'The Tide renews your Shadow Word: Pain on every enemy it strikes and deals 15% more to them.',
            'Every enemy the Tide strikes takes 40% of it again as Shadow damage over 6 sec.',
            'Each enemy the Tide strikes with 3 or more Whispers looses a Shadowy Apparition at another enemy: 30% of '
            'your spell power as Shadow damage.',
            "The Tide infects every enemy it strikes that lacks your Devouring Plague with Devouring Madness (your "
            "Devouring Plague's damage; yours stays where it is), and deals 20% more to enemies carrying either.",
            'For 5 sec after a Tide, your Mind Sear deals 35% more damage.',
            '2 sec after a Tide, its echo strikes each enemy it struck for 35% of its damage.',
        ],
        'abilities': [
            'Eight',
            'Vampiric Touch',
            'Devouring Plague',
            'Two left',
            'Mind Sear',
            'Stronger',
            'Weakened',
            'Shadow Word: Death',
            'Mind Blast',
            'Shadow Word: Pain',
            'Over time',
            'Apparitions',
            'Devouring Plague',
            'Mind Sear',
            'Echo',
        ],
        'icons': [],
    },
    66: {
        'core': 'Your **critical heals** light **Radiance** on your wings; **Seraphic Flare** spends it on the group, '
            'and the seraph saves one ally from death every 5 min.',
        'slots': ['Radiance', 'Wings', 'Flare'],
        'asks': ['How the wings fill', 'What the crits spread', 'What the Flare does'],
        'texts': [
            'Your heals have 5% more critical strike chance.',
            'Circle of Healing heals 20% more, and each of its critical heals gives 2 Radiance.',
            "Your Rejuvenation's ticks can be critical (the Wings and the Blessing follow); every two critical ticks "
            'give a Radiance.',
            'Every heal of your Prayer of Mending gives a Radiance, critical or not: its first as well as each jump.',
            'Swiftmend is always critical, and gives 2 Radiance.',
            'Wings of the Light always releases, and reaches up to 4 allies.',
            "Guardian's Blessing heals for your Ancestral Awakening's share more (180% with its top rank).",
            "Guardian's Blessing has a 40% chance to lay your Renew on its ally if they have none.",
            'Wings of the Light heals allies carrying your Rejuvenation for 105% of the crit instead of 30%.',
            'Divine Presence pulses every 3 sec, and its pulses can be critical; every two critical pulses give a '
            'Radiance.',
            'Seraphic Flare heals 40% more.',
            'Seraphic Flare has 50% more critical strike chance.',
            "Seraphic Flare's target receives 40% more of your healing for 10 sec, and each Flare takes 10 sec off "
            "Guardian Seraph's cooldown.",
            'Seraphic Flare lays a 9 sec Rejuvenation on each ally it heals who has none.',
            'Prayer of Healing also spends your Radiance, as a Seraphic Flare 25% stronger.',
        ],
        'abilities': [
            'Crit',
            'Circle of Healing',
            'Rejuvenation',
            'Prayer of Mending',
            'Swiftmend',
            'Wider',
            'Ancestral Awakening',
            'Renew',
            'Rejuvenation',
            'Faster',
            'Stronger',
            'Crit',
            'Guardian',
            'Rejuvenation',
            'Prayer of Healing',
        ],
        'icons': [],
    },
    82: {
        'core': 'Your **AoE strikes** call the **Fire**, **Storm** and **Earth** spirits; they echo the AoE, and the '
            'third to arrive sets off the **Triad**.',
        'slots': ['Call', 'Echo', 'Triad'],
        'asks': ['How the spirits come', 'What the spirits do', 'The payoff'],
        'texts': [
            'Your spirits stay 20 sec instead of 15.',
            'Rising Sun Kick calls the Earth spirit too.',
            'Tiger Palm calls the Fire spirit too.',
            'Storm, Earth, and Fire calls all three spirits and sets off a Triad.',
            'Spinning Crane Kick at 5 combo points also calls a spirit that is away.',
            "Your spirits' echoes deal 30% more.",
            "The Fire spirit's echoes also burn for 50% of the echo over 6 sec.",
            'Your spirits also echo Tiger Palm, Blackout Kick and Rising Sun Kick, for half.',
            "The Storm spirit's echoes deal twice as much.",
            'Each spirit at your side makes your AoE strikes deal 4% more.',
            'The Triad deals 60% more.',
            "For 8 sec after a Triad your spirits' echoes deal 50% more.",
            "Each Triad takes 10 sec off Fists of Fury's cooldown.",
            'Each Triad awards 5 combo points.',
            '3 sec after a Triad it bursts again for half.',
        ],
        'abilities': ['Longer', 'Rising Sun Kick', 'Tiger Palm', 'Storm, Earth, and Fire', 'Spinning Crane Kick',
                      'Stronger', 'Burn', 'Tiger Palm', 'Storm', 'Resonance', 'Stronger', 'Harmony',
                      'Fists of Fury', 'Combo points', 'Again'],
        'icons': [],
    },
    83: {
        'core': 'Each **swing** readies an instant **shadow spell** (the Priest\'s or the Warlock\'s); each spell '
            'charges your swings; a **shadow strike** at 5 **Weaves** is **Void Rend**.',
        'slots': ['Edge', 'Rend', 'Pain'],
        'asks': ['How the swings ready the spells', 'The payoff', 'The Pain the Rend spreads'],
        'texts': [
            "Void Edge's strike through your weapon deals 100% of a swing instead of 50%.",
            'Your blade holds 2 Void Edges, and a critical swing gives both.',
            'Your void-charged swings deal 50% more.',
            'Every third tick of your Vampiric Touch puts a Void Edge on your blade.',
            'Every second tick of your Devouring Plague on your target weaves a Weave.',
            'Void Rend deals 30% more.',
            'Void Rend leaves 40% of it again over 6 sec.',
            "Void Rend's tear deals 45% of it to the other enemies instead of 15%.",
            'Shadow Word: Death with a Void Edge weaves 3 Weaves.',
            'Void Rend deals 60% more to an enemy below 35% health.',
            'Void Rend renews your Shadow Word: Pain and Corruption everywhere it reaches; your Pain deals 20% more.',
            'Void Rend spreads your Devouring Plague too.',
            'Void Rend leaves 1 Weave.',
            'Void Rend shields you for 15% of its damage.',
            'For 8 sec after a Void Rend your Shadow Word: Pain deals 60% more to its target.',
        ],
        'abilities': ['Keener', 'Two', 'Charge', 'Vampiric Touch', 'Devouring Plague', 'Stronger', 'Over time',
                      'Cleave', 'Shadow Word: Death', 'Below 35%', 'Shadow Word: Pain', 'Devouring Plague', 'Weave',
                      'Shield', 'Shadow Word: Pain'],
        'icons': [],
    },
})

# The second batch's new runes (67-83): the Magma Heart, the Infernal Legion, the Penitent Flame.
BUILT.update({
    73: {
        'core': '**Chain Lightning** on burning enemies fills your **Heart** with **Magma**; **Lava Burst** erupts '
            'it into a **Lava Pool** that spreads your Flame Shock.',
        'slots': ['Overload', 'Eruption', 'Pool'],
        'asks': ['How the Heart fills', 'What the eruption does', 'What the lava does'],
        'texts': [
            'A critical Chain Lightning or Lightning Bolt hit adds 3 Magma instead of 1.',
            "Your Flame Shock's ticks add Magma, 1 a second at most.",
            'Earth Shock on an enemy burning with your Flame Shock adds 3 Magma.',
            'Thunderstorm fills the Heart.',
            'Lightning Bolt adds 2 Magma.',
            'The eruption deals 30% more.',
            "The eruption deals 60% more to Lava Burst's target.",
            'After an eruption, your next 2 Chain Lightnings or Lightning Bolts are instant.',
            '2 sec after an eruption, the ground erupts again for 35% of it.',
            "Lava Burst's cooldown is 3 sec shorter.",
            'Your Lava Pool burns twice as hard.',
            'Enemies in your Lava Pool take 10% more of your Fire damage.',
            'Your Flame Shock deals 60% more to enemies in your Lava Pool.',
            'While your Lava Pool burns, Chain Lightning strikes 2 more enemies.',
            'Every 2 sec your Lava Pool burns 2 or more enemies, it adds a Magma.',
        ],
        'abilities': [
            'Crits',
            'Flame Shock',
            'Earth Shock',
            'Thunderstorm',
            'Lightning Bolt',
            'Stronger',
            'Lava Burst',
            'Instant',
            'Twice',
            'Sooner',
            'Hotter',
            'Fire damage',
            'Flame Shock',
            'Chain Lightning',
            'Magma',
        ],
        'icons': [],
    },
    74: {
        'core': 'Every **bolt** calls a **Wild Imp**; **Soul Fire**, quicker for each, hurls the **legion** into the '
            'blast.',
        'slots': ['Summoning', 'Command', 'Pact'],
        'asks': ['How the legion grows', 'What Soul Fire does with them', 'What the legion gives you'],
        'texts': [
            'A critical Shadow Bolt or Incinerate calls 2 imps.',
            'Searing Pain calls an imp, once every 6 sec.',
            'Your imps stay 20 sec, and up to 8 are out.',
            'Every 4th imp called brings a Felguard for 12 sec: its swings strike its enemy and 2 others for 22% of '
            'your spell power.',
            'Immolate calls 2 imps.',
            "Each imp's implosion deals 35% more.",
            'The implosion strikes the other enemies for 80% of it instead of 35%.',
            'Soul Fire deals 12% more for each imp it implodes.',
            'Soul Fire calls a fresh imp once the legion has imploded.',
            'A Soul Fire that implodes 5 imps or more calls a Felguard for 10 sec.',
            'Each imp out raises your Fire and Shadow damage by 2%.',
            'Fel Firebolts leave their enemy burning for 40% more of their damage over 6 sec.',
            'Fel Firebolts deal 25% more to an enemy with your Corruption.',
            'Your imps hurl a Fel Firebolt every 1.5 sec.',
            'Demonic Empowerment calls 3 imps, and the legion throws twice as fast for 6 sec.',
        ],
        'abilities': [
            'Crits',
            'Searing Pain',
            'Longer',
            'Felguard',
            'Immolate',
            'Stronger',
            'Splash',
            'Soul Fire',
            'Fresh imp',
            'Felguard',
            'Damage',
            'Burn',
            'Corruption',
            'Faster',
            'Demonic Empowerment',
        ],
        'icons': [],
    },
    75: {
        'core': '**Holy Fire** lights the **Penitent Flame**, every **Smite** fans it with **Fervor**, the next '
            '**Holy Fire** absolves it.',
        'slots': ['Fervor', 'Absolution', 'Radiance'],
        'asks': ['How the Flame grows', 'What the absolution does', 'What the Flame adds'],
        'texts': [
            'A critical Smite on the Penitent enemy adds 2 Fervor.',
            'The Flame holds 8 Fervor.',
            'Mind Blast on the Penitent enemy adds 2 Fervor.',
            "Your Shadow Word: Pain's ticks on the Penitent enemy each add a Fervor.",
            "Holy Fire's own burn on the Penitent enemy adds a Fervor every 2 sec.",
            'The absolution deals 35% more to the Penitent enemy.',
            'The absolution strikes the other enemies for 60% of it instead of 25%.',
            'An absolution leaves 2 Fervor in the new Flame.',
            "Holy Fire's cooldown is 4 sec shorter.",
            'Penance on the Penitent enemy absolves it at 50% as it ends, keeping its Fervor.',
            'The Flame burns 50% hotter.',
            'Every enemy the absolution strikes burns for 35% more of its damage over 6 sec.',
            'Smite and Holy Fire deal 20% more to the Penitent enemy.',
            'A critical Smite on the Penitent enemy makes your next Smite instant.',
            'An absolution marks its enemy: it takes 10% more of your Holy damage for 10 sec.',
        ],
        'abilities': [
            'Crits',
            'Eight',
            'Mind Blast',
            'Shadow Word: Pain',
            'Holy Fire',
            'Stronger',
            'Splash',
            'Two kept',
            'Sooner',
            'Penance',
            'Hotter',
            'Burn',
            'Smite',
            'Instant',
            'Mark',
        ],
        'icons': [],
    },
})

BUILT.update({
    79: {
        'core': 'Your **Corruption** and **Unstable Affliction** ticks harvest **Soul Fragments**; each tick of '
            '**Drain Soul** reaps them as Shadow damage.',
        'slots': ['Harvest', 'Reaping', 'Soulbound'],
        'asks': ['How the souls come', 'What the reap does', 'What the reaping leaves'],
        'texts': [
            "Your Corruption's ticks harvest 2 Fragments.",
            'Every other tick of your Curse of Agony harvests a Fragment.',
            "Your Drain Life's ticks harvest 2 Fragments.",
            "Your Unstable Affliction's ticks harvest 2 Fragments.",
            'Haunt harvests 5 Fragments (not 2).',
            'Your Soul Reaps deal 30% more.',
            'The reap strikes the other enemies for 45% of its damage instead of 15%.',
            'Your Soul Reaps deal twice as much to an enemy below 35% health.',
            'Haunt reaps every Fragment you hold (instead of harvesting), each 30% stronger.',
            'Shadow Bolt also reaps up to 2 Fragments.',
            'Each Fragment you reap raises your Shadow damage by 1% for 12 sec (10% at most).',
            'Each reap strikes again 2 sec later for 35% of its damage.',
            'Every 5th Fragment you reap wails: 30% of your spell power as Shadow damage to up to 5 enemies within '
            '10 yards of the target.',
            "Each reap's target burns for 30% more of its damage over 6 sec.",
            'Every 3 Fragments you reap make your next Shadow Bolt instant and 50% stronger.',
        ],
        'abilities': [
            'Corruption',
            'Curse of Agony',
            'Drain Life',
            'Unstable Affliction',
            'Haunt',
            'Stronger',
            'Splash',
            'Execute',
            'Haunt',
            'Shadow Bolt',
            'Shadow damage',
            'Echo',
            'Wail',
            'Burn',
            'Shadow Bolt',
        ],
        'icons': [],
    },
    80: {
        'core': '**Throw Glaive** hangs **Fel Glaives** over the enemy, each raining fel bolts; **Eye Beam** '
            'overcharges them.',
        'slots': ['Glaives', 'Barrage', 'Overcharge'],
        'asks': ['How the glaives hang', 'What the bolts do', "What Eye Beam's surge does"],
        'texts': [
            'Your Fel Glaives hover 10 sec.',
            "Throw Glaive's cooldown is 2.5 sec (not 3).",
            "Throw Glaive's ricochet target gets a Fel Glaive too, and you keep up to 5.",
            'During Metamorphosis your Fel Glaives fire twice as fast.',
            'Vengeful Retreat leaves 2 Fel Glaives over your target.',
            'The bolts strike the enemies around for 75% of their damage instead of half.',
            "Each bolt's enemy burns for 25% more of its damage over 4 sec.",
            'A bolt on an enemy with no other enemy within 6 yards deals 30% more.',
            'A Fel Glaive that runs its course bursts: 15% of your attack power as Shadow damage to every enemy '
            'within 8 yards.',
            "Eye Beam's ticks deal 8% of your attack power more.",
            'The overcharge lasts 2 sec past the channel.',
            "Eye Beam's cooldown is 20 sec.",
            'Fel Barrage throws a Fel Glaive at up to 3 enemies within 30 yards.',
            'After Fel Rush your bolts deal 30% more for 5 sec.',
            'Enemies your Eye Beam strikes take 20% more from your Fel Glaives for 8 sec.',
        ],
        'abilities': [
            'Longer',
            'Faster throws',
            'Ricochet',
            'Metamorphosis',
            'Vengeful Retreat',
            'Wider',
            'Burn',
            'Alone',
            'Burst',
            'Eye Beam',
            'Longer',
            'Eye Beam',
            'Fel Barrage',
            'Fel Rush',
            'Eye Beam',
        ],
        'icons': [],
    },
    81: {
        'core': '**Bind Spell School** (spellbook, General tab) binds any **damage spell** to your weapons: each '
            'melee hit adds a **Spellstrike** of its school, each melee ability stores a **Spellbound** stack, and '
            'the stacks cast it faster and harder, up to **instant**. At 15 it is **Unleashed**. Your other '
            "abilities of its school deal **25% more** (Frostbolt bound: **Frost Strike**).",
        'slots': ['Steel', 'Spell', 'Bond'],
        'asks': ['How the blade stores casting', 'How the Bound Spell is cast', 'What the blade leaves'],
        'texts': [
            'A critical melee ability adds 2 stacks.',
            'Your auto attacks have a 30% chance to add a stack.',
            'Blink, Charge, Intercept, Shadowstep or Fel Rush adds 3 stacks (you need one of them).',
            'Each stack stores 1 sec of casting (1.25 sec at 10 or more).',
            'Your stacks last 40 sec, and Unleashed leaves you 3.',
            'A Bound Spell that spends stacks deals 100% of your attack power more.',
            'Unleashed casts your Bound Spell again 1 sec later, at 50%.',
            'Unleashed resets Bind Spell School; binding another school gives 2 stacks.',
            'Your Spellstrikes also hit up to 2 more enemies within 8 yards for 20%.',
            'A Bound Spell that spends stacks deals damage as if your spell power were 75% higher.',
            'After a Bound Spell cast from your stacks, your swings are 20% faster for 6 sec.',
            'Each stack spent makes your Spellstrikes 4% stronger for 10 sec (40% at most).',
            'Unleashed in another school than your last Unleashed deals 30% more.',
            'Unleashed shields you for 30% of its damage for 10 sec.',
            'Your Spellstrikes heal you for 10% of their damage.',
        ],
        'abilities': [
            'Crits',
            'Auto attacks',
            'Movement',
            'Stored time',
            'Long hold',
            'Attack power',
            'Unleashed',
            'Rebind',
            'Pack',
            'Spell power',
            'Swing speed',
            'Spellstrikes',
            'Alternate',
            'Shield',
            'Healing',
        ],
        'icons': [],
    },
    67: {
        'core': 'Your **poisons**, **Mutilate**, **Venom Burst** and **Poison Bomb** leave **Toxin**; **Envenom** '
            'bursts it, and a **Venom Cloud** poisons the pack.',
        'slots': ['Venom', 'Burst', 'Recovery'],
        'asks': ['How the Toxin builds', 'What Envenom does', 'What carries you between'],
        'texts': [
            'Each Deadly Poison dose adds 2 Toxin.',
            'Mutilate adds 2 Toxin (one for each hand).',
            'Shiv adds 5 Toxin.',
            "Your Deadly Poison's ticks each add a Toxin.",
            'Each Toxin on an enemy raises your Nature damage to it by 1.5%.',
            'The Toxin Burst deals 15% more.',
            'The Venom Cloud coats its own target too.',
            'Half the Toxin you burst jumps to every other enemy in the cloud.',
            "Envenom bursts the other enemies' Toxin at 25% instead of 10%.",
            "While Assassin's Edge is on you, the burst deals 100% more.",
            'The burst gives 5 Energy back for each Toxin instead of 3.',
            'The burst heals you for 10% of its damage.',
            'The burst leaves a combo point on its target for each 6 Toxin.',
            'Each burst takes 15 sec off Cold Blood; under it, the burst deals 100% more.',
            'After a burst, your poisons are 15% likelier to apply for 6 sec.',
        ],
        'abilities': ['Deadly Poison', 'Mutilate', 'Shiv', 'Seeping', 'Nature', 'Stronger', 'Cloud', 'Pandemic',
                      'Pack', "Assassin's Edge", 'Energy', 'Heal', 'Combo', 'Cold Blood', 'Poisons'],
        'icons': [],
    },
    68: {
        'core': '**Backstab** gathers **Shades**; **Shadow Ambush** spends them in combat, and every **Ambush** calls '
            'a **Shadow Clone** that strikes with you.',
        'slots': ['Shade', 'Clone', 'Mantle'],
        'asks': ['How the dark gathers', 'What the clones do', 'What carries you between'],
        'texts': [
            'You hold up to 8 Shades, and they last 60 sec.',
            'Backstab gathers 3 Shades.',
            "Your Rupture's ticks each gather a Shade.",
            'Shadowstep makes your next Shadow Ambush cost no Shades.',
            'A Shadow Ambush at 5 Shades spends them all for two clones.',
            'Each Ambush calls two clones, each for 6 sec.',
            'Clones stay 11 sec.',
            'Clones mirror your swings, Backstabs and Hemorrhages for 130% instead of 85%.',
            "A clone's strikes cut up to 4 other enemies for 35%.",
            'Shadow Dance lasts 2 sec longer; its Shadow Ambushes call two clones.',
            'Each clone called gives you 7 Energy.',
            "Ambush deals 40% more (its clone's mirror with it).",
            'Each clone that fades takes 30 sec off Vanish.',
            'Each clone that fades leaves you a Shade.',
            'Clones mirror your Eviscerate for 200% instead of 85%.',
        ],
        'abilities': ['Deeper', 'Backstab', 'Rupture', 'Shadowstep', 'All Five', 'Two', 'Lasting', 'Mirror',
                      'Pack', 'Shadow Dance', 'Energy', 'Ambush', 'Vanish', 'Shade', 'Eviscerate'],
        'icons': [],
    },
    69: {
        'core': '**Whirlwind** leaves a **Steel Cyclone** drifting through the pack; **Heroic Strike** and **Cleave** '
            'whip it.',
        'slots': ['Gale', 'Edge', 'Wind'],
        'asks': ['How the cyclones form', 'What the cuts do', 'What carries you between'],
        'texts': [
            'Cyclones spin 10 sec.',
            'Cyclones cut enemies within 8 yards.',
            'Whirlwind sets two cyclones spinning, each cutting for 55%.',
            'Cuts deal 25% more to enemies bleeding from your Rend.',
            'Mortal Strike and Bloodthirst whip your cyclones twice.',
            'Cuts deal 25% more.',
            'Cuts make their enemies bleed for 40% of the cut over 6 sec.',
            "Each cut makes its cyclone's next 8% stronger, up to 56%.",
            'Each cut lays a Sunder Armor, and cuts deal 4% more for each one there.',
            'Cuts deal 60% more to enemies below 35% health.',
            'Each enemy a cut finds gives you 1 Rage, 3 a second at most.',
            'A cyclone fading heals you for 2% of your maximum health.',
            "Each whip takes 1 sec off Whirlwind's cooldown.",
            "Each cyclone set spinning takes 3 sec off Bladestorm's cooldown.",
            'While Death Wish is on you, your cyclones cut 50% faster.',
        ],
        'abilities': ['Longer', 'Wider', 'Two', 'Rend', 'Mortal Strike', 'Sharper', 'Bleed', 'Growing',
                      'Sunder Armor', 'Execute', 'Rage', 'Heal', 'Whirlwind', 'Bladestorm', 'Death Wish'],
        'icons': [],
    },
    76: {
        'core': '**Exorcism** hallows the ground and deepens its **Sanctity**; **Judgement** or **Holy Wrath** '
            'detonates it under every enemy there.',
        'slots': ['Hallowing', 'Detonation', 'Aftermath'],
        'asks': ['How the Sanctity grows', 'What the detonation does', 'What the light leaves'],
        'texts': [
            'Sanctity gathers up to 8.',
            'Exorcism also strikes every other enemy in the ground for 50% of its damage.',
            'A critical Exorcism adds 3 Sanctity.',
            'Holy Shock into the ground adds 3 Sanctity and strikes every other enemy in it for 50% of its damage.',
            'Your Consecration burns the ground 50% harder and adds a Sanctity every 2 sec.',
            'The detonation deals 30% more.',
            'A detonation leaves 3 Sanctity behind.',
            "A detonation takes 4 sec off Judgement's cooldown.",
            "Holy Wrath's cooldown is 15 sec shorter, and its detonation counts each Sanctity twice.",
            "The Judgement's target takes 150% more from the detonation (not 50%).",
            'Every enemy the detonation strikes burns for 30% of it over 6 sec.',
            'Each Sanctity a detonation spends raises your Holy damage by 3% for 10 sec (15% at most).',
            'Enemies the detonation strikes take 15% more Holy damage from you for 8 sec.',
            '2 sec after a detonation, it strikes every enemy it struck again for 30%.',
            'After a detonation, your next 2 Exorcisms add 2 Sanctity each.',
        ],
        'abilities': [
            'Eight',
            'Exorcism',
            'Crit',
            'Holy Shock',
            'Consecration',
            'Stronger',
            'Three left',
            'Judgement',
            'Holy Wrath',
            'Judgement',
            'Burn',
            'Holy',
            'Weakened',
            'Echo',
            'Exorcism',
        ],
        'icons': [],
    },
    77: {
        'core': '**Spell power** drives your Death Knight spells; your **diseases** raise **Wraiths**; **Death Coil** '
            'hurls them on to the next enemy and may ready a **Death rune**.',
        'slots': ['Wraiths', 'Ricochet', 'Deathcall'],
        'asks': ['What the Wraiths are', 'How the coil flies', 'What the Wraiths leave'],
        'texts': [
            "A critical Death Coil's Wraith strikes twice.",
            'Shadow Wraiths strike 15% harder and burst on their enemy: 12% of the strike to every other enemy within '
            '8 yards.',
            "Wraiths waiting at your side strike your target every 4 sec, each for 22% of a hurled Wraith's strike.",
            "Horn of Winter sends every Wraith at your side at your target (72% of a hurled Wraith's strike each), "
            'without spending them.',
            'Frost Wraiths strike 40% harder.',
            'The Wraith ricochets to 2 other enemies (not 1), each for 40% (not 25%).',
            "After its ricochet the Wraith rebounds onto the coil's target for 25% of its strike.",
            'Wraiths strike 60% harder at enemies under 35% health.',
            'Wraiths strike 12% harder at their enemy for each of your diseases on it.',
            'Wraiths strike 60% harder at enemies in your Death and Decay.',
            "A Frost Wraith's strike leaves 30% of it again as Frost damage over 6 sec.",
            "Each Wraith's strike raises your Frost and Shadow damage by 2% for 10 sec (10% at most).",
            "Every fifth Wraith you hurl bursts on its target: 51% of a hurled Wraith's strike as Shadow damage to "
            'every enemy within 8 yards.',
            'Enemies a Wraith strikes take 10% more Frost and Shadow damage from you for 8 sec.',
            'Death and Decay calls every Wraith at your side down on it: each strikes every enemy in it for 51% of '
            "a hurled Wraith's strike (not spent).",
        ],
        'abilities': [
            'Crit',
            'Shadow',
            'Waiting',
            'Horn of Winter',
            'Frost',
            'Two more',
            'Rebound',
            'Below 35%',
            'Diseases',
            'Death and Decay',
            'Over time',
            'Shadow and Frost',
            'Every fifth',
            'Weakened',
            'Death and Decay',
        ],
        'icons': [],
    },
    78: {
        'core': '**Moonfire** and your spreading **Insect Swarm** plant **Thorns** in the pack; **Hurricane** pulls '
            'them in and tears every Thorn out.',
        'slots': ['Thorns', 'Storm', 'Bramble'],
        'asks': ['How the Thorns grow', 'How the storm tears', 'What the storm leaves'],
        'texts': [
            "Your Moonfire's ticks plant 3 Thorns (not 2).",
            "Your Insect Swarm's ticks plant 2 Thorns in the enemy you cast it on (its spread copies 1).",
            "Hurricane's first tick plants 2 Thorns in every enemy it pulls in.",
            'While your Thorns is on you, the torn Thorns deal 25% more.',
            'Typhoon plants 3 Thorns in every enemy it strikes.',
            'The torn Thorns deal 30% more.',
            "Hurricane's own ticks deal 80% more to enemies carrying Thorns.",
            'Each tick of a Hurricane strikes 5% harder than the last (its own damage and the Thorns it tears).',
            "Each tick's torn Thorns also strike one other enemy within 10 yards for 50%.",
            "A Hurricane's first tick tears the Thorns twice.",
            'Enemies the torn Thorns strike take 10% more Nature damage from you for 8 sec.',
            'The torn Thorns leave 40% of their damage again over 6 sec.',
            'Thorns torn from an enemy with your Moonfire deal 40% more.',
            'Every 15th Thorn torn bursts: 30% of your spell power as Nature damage to every enemy within 10 yards.',
            'Each Thorn torn raises your Nature damage by 1% for 10 sec (10% at most).',
        ],
        'abilities': [
            'Moonfire',
            'Insect Swarm',
            'The pull',
            'Thorns',
            'Typhoon',
            'Stronger',
            'Hurricane',
            'Gathering',
            'Cyclone',
            'First tick',
            'Weakened',
            'Over time',
            'Moonfire',
            'Every 15th',
            'Nature',
        ],
        'icons': [],
    },
})

# The second batch's new runes (67-83, each its own doc): their cards' words and glyphs.
RUNES += [
    (70, (255, 140, 40), 'Survival · Wildfire Trapper',
     'Pack your traps with wildfire; Raptor Strike throws the whole satchel.',
     'Your traps, Black Arrow and Raptor Strike',
     'M11 14m-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0M15 9l2-2M17 7l1-3M17 7l3-1M8 13a3 3 0 0 1 3-3'),
    (71, FEL, 'Havoc · Fel Tempest',
     'Your blades and your gaze raise fel storms that tear through the pack.',
     'Blade Dance and Eye Beam',
     'M4 5h16M6 9h12M8 13h8M10 17h5M11 21h2M18 5c1 2 0 3-2 4M7 13c-1 1-1 2 1 4'),
    (72, (150, 205, 70), 'Death Knight · Plaguefield',
     'The ground itself rots; let the Rot ripen, then Blood Boil or Heart Strike erupts it.',
     'Death and Decay, Blood Boil and Heart Strike',
     'M3 19h18M6 19c0-3 2-4 2-6M12 19c0-4 3-5 3-8M18 19c0-2-1-3-1-5M8 9m-1.5 0a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 '
     '0M15 5m-1.5 0a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0'),
]
BUILT.update({
    70: {
        'core': 'Your **traps** and **Black Arrow** load **Wildfire Bombs**; **Raptor Strike** throws the whole '
            'satchel, and every burst brings the traps back sooner.',
        'slots': ['Satchel', 'Blast', 'Chain'],
        'asks': ['What loads the satchel', 'What a Bomb does', 'What a burst sets off'],
        'texts': [
            'A Fire trap or Black Arrow loads 3 Bombs (not 2).',
            'Bombs deal 50% more to an enemy carrying your Black Arrow.',
            'Serpent Sting on an enemy without it loads a Bomb.',
            'Wing Clip loads a Bomb (once every 12 sec).',
            'Arcane Shot loads a Bomb (once every 12 sec).',
            'Every enemy a Bomb strikes bleeds for 30% of its damage over 6 sec.',
            'Bombs deal 25% more to the enemy you throw them at.',
            'Bombs also strike up to 4 other enemies within 8 yards for 20% of their damage.',
            'A volley sets the ground ablaze for 6 sec: 3.5% of your attack power a second to up to 5 enemies.',
            'Bombs deal 15% more to an enemy with your Serpent Sting; a volley lays the sting on the pack.',
            'Every Bomb that bursts takes 2.5 sec off your traps and Black Arrow (not 1).',
            'Each Bomb deals 20% more for every other Bomb in its volley.',
            'A trap of yours springing bursts a free Bomb at 50% on the enemy that sprang it.',
            'A volley of 3 or more Bombs throws one more.',
            'Bombs deal 50% more to an enemy below 35% health.',
        ],
        'abilities': ['Fire traps', 'Black Arrow', 'Serpent Sting', 'Wing Clip', 'Arcane Shot', 'Bleed', 'Heavier',
                      'Splash', 'Explosive Trap', 'Serpent Sting', 'Faster traps', 'Volleys', 'Traps', 'One more',
                      'Execute'],
        'icons': [],
    },
    71: {
        'core': '**Blade Dance** spins up a **Fel Storm**, **Eye Beam** a **Greater** one; they whirl through the '
            'pack, harder for every enemy they tear through.',
        'slots': ['Storm', 'Fury', 'Wake'],
        'asks': ['How the storms rise', 'What a storm does', 'What the storms give back'],
        'texts': [
            "Up to 5 storms at a time, and Blade Dance's last 10 sec.",
            "Eye Beam's Greater Fel Storm lasts 20 sec.",
            'Immolation Aura spins up a Fel Storm too.',
            'Fel Rush leaves a Fel Storm where it ends.',
            'Each pulse of Fel Barrage makes every storm strike at once.',
            'Storms deal 30% more.',
            'Storms strike every enemy within 8 yards of them (the Greater 10).',
            'Chaos Strike near a storm makes it strike at once and last 1 sec longer.',
            'Every enemy a storm strikes burns for 40% of the strike over 6 sec.',
            'Metamorphosis tears open a Greater Fel Storm; storms strike twice a second while it lasts.',
            'Enemies a storm strikes take 8% more damage from you for 3 sec.',
            "Each storm that fades takes 6 sec off Eye Beam's cooldown.",
            "Each strike of a storm takes 0.3 sec off Blade Dance's cooldown.",
            'A storm that fades bursts for 3% of your attack power for each different enemy it struck.',
            'A storm that has struck 5 different enemies deals 50% more.',
        ],
        'abilities': ['Five', 'Eye Beam', 'Immolation Aura', 'Fel Rush', 'Fel Barrage', 'Stronger', 'Wider',
                      'Chaos Strike', 'Burn', 'Metamorphosis', 'Brand', 'Eye Beam', 'Blade Dance', 'Scar',
                      'Five struck'],
        'icons': [],
    },
    72: {
        'core': '**Death and Decay** rots the ground: enemies in the **Plaguefield** gather **Rot**; at 10 it is '
            'ripe, and **Blood Boil** and **Heart Strike** erupt it.',
        'slots': ['Ground', 'Eruption', 'Harvest'],
        'asks': ['What the ground does', 'What an eruption does', 'What else erupts'],
        'texts': [
            'Rot gathers 3 a second instead of 2 on enemies carrying both of your diseases.',
            'Enemies in the field take 8% more damage from you.',
            'The rot deals 10% more for every 5 sec the field has stood (40% at most).',
            "Your Death and Decay's own damage lasts as long as the field (30 sec).",
            'The rot deals 8% more for each other enemy in the field (32% at most).',
            'Eruptions deal 40% more.',
            'Pestilence erupts the field too, twice as hard.',
            "Heart Strike's eruption deals 60% more.",
            'Every enemy an eruption strikes seethes for 40% of it over 6 sec.',
            'An eruption also deals 1.5 sec of the rot at once.',
            'Death Coil on an enemy in the field erupts the field at 16%, leaving the Rot.',
            "Heart Strike's eruption reaches every enemy in the field, 30% stronger.",
            'Scourge Strike on an enemy in the field erupts the Rot under it at 50%, leaving it.',
            'The rot deals 30% more to enemies below 35% health.',
            'Horn of Winter erupts the field.',
        ],
        'abilities': ['Third disease', 'Desecrate', 'Festering', 'Death and Decay', 'Pack', 'Stronger',
                      'Pestilence', 'Heart Strike', 'Seethe', 'Rot', 'Death Coil', 'Heart Strike', 'Scourge Strike',
                      'Execute', 'Horn of Winter'],
        'icons': [],
    },
})

# Sizes. The card (300 x 440 points) at CARD_SCALE pixels a point fills the top-left of a 512 square; the medallion's
# pieces span 260 points in a SEG square; the option card (340 x 172) and its glow, the pill and the slot disc.
CARD = {'scale': 512 / 440, 'size': 512}
SEG, CORE, ICON = 256, 256, 64
OPTION = {'scale': 1.1, 'margin': 24, 'size': [512, 256]}
PILL = {'scale': 2, 'margin': 20, 'size': [256, 256]}
NUM = {'scale': 1.6, 'size': 128}

SPRITES = {'SpriteEmber': 'rgb(255,170,70)', 'SpriteCream': 'rgb(255,228,165)', 'SpriteGold': 'rgb(255,180,90)'}

# The mockup's lettering that never changes (scale: pixels a point).
LABELS = {
    'Title': {'text': 'Legendary Runic Enhancements', 'font': '900 44px Cinzel', 'spacing': '6px', 'color': '#ffe2a8',
              'glows': [['rgba(255,150,60,0.55)', 28]], 'shadow': '#000', 'shadowY': 2, 'height': 56, 'pad': 30,
              'scale': 1.0},
    'Eyebrow': {'text': 'LEGENDARY RUNE', 'font': '700 14px Cinzel', 'spacing': '6px', 'color': '#ffb35c',
                'glows': [['rgba(255,140,40,0.6)', 12]], 'height': 18, 'pad': 14, 'scale': 2},
    'DoneEyebrow': {'text': 'YOUR RUNE IS COMPLETE', 'font': '700 14px Cinzel', 'spacing': '5px', 'color': '#ffb35c',
                    'height': 18, 'pad': 4, 'scale': 2},
}
# Every slot name a built rune uses (the doc's three; the Sanctified Paragon's Presence and Covenant; the Stormbound
# Conduit's, Echoing Thunder's, the Wellspring's, the Wandering Mist's and the five after them), by name (the key its
# letters and digits only: the panel does the same).
for _name in dict.fromkeys(['Invocation', 'Manifestation', 'Adaptation']
                          + [name for built in BUILT.values() for name in built.get('slots', [])]):
    _key = ''.join(c for c in _name if c.isalnum())
    LABELS[f'Choose{_key}'] = {'text': 'Choose your ' + _name, 'font': '700 28px Cinzel', 'spacing': '3px',
                                'color': '#ffe2a8', 'glows': [['rgba(255,150,60,0.55)', 20]], 'shadow': '#000',
                                'shadowY': 2, 'height': 36, 'pad': 24, 'scale': 1.5}
    LABELS[f'Slot{_key}'] = {'text': _name.upper(), 'font': '400 13px "Alegreya Sans"', 'spacing': '3px',
                              'color': '#ffffff', 'shadow': '#000', 'shadowBlur': 4, 'height': 16, 'pad': 6,
                              'scale': 2}

# Pieces up to SMALL pixels a side are TGAs (sharp); the larger are DXT BLPs (a quarter of the size or less).
SMALL = 64


# The baked pieces still drawn (the panel's and the rune button's glow); the rest of the first design is not written.
KEPT = {'Soft'}


def pow2(n):
    return 1 << max(0, math.ceil(math.log2(n)))


def save(image, name):
    """The piece at the top-left of a power-of-two canvas; returns the share of it the piece fills (u, v)."""
    w, h = image.size
    size = (pow2(w), pow2(h))
    if size != (w, h):
        canvas = Image.new('RGBA', size, (0, 0, 0, 0))
        canvas.paste(image, (0, 0))
        image = canvas
    if max(size) > SMALL:
        (OUT / f'{name}.blp').write_bytes(blp.encode_dxt(image))
    else:
        image.save(OUT / f'{name}.tga')
    return w / size[0], h / size[1]


def key(k):
    if isinstance(k, int):
        return f'[{k}]'
    return k if k.isidentifier() else '[' + json.dumps(k) + ']'


def lua(value, indent=0):
    pad = '    ' * indent
    if isinstance(value, dict):
        lines = [f'{pad}    {key(k)} = {lua(v, indent + 1).lstrip()},' for k, v in value.items()]
        return pad + '{\n' + '\n'.join(lines) + '\n' + pad + '}'
    if isinstance(value, list):
        if all(isinstance(v, (int, float)) for v in value):
            return pad + '{ ' + ', '.join(lua(v) for v in value) + ' }'
        return pad + '{\n' + '\n'.join(lua(v, indent + 1) + ',' for v in value) + '\n' + pad + '}'
    if isinstance(value, bool):
        return pad + ('true' if value else 'false')
    if isinstance(value, float):
        return pad + f'{value:.4f}'.rstrip('0').rstrip('.')
    if isinstance(value, int):
        return pad + str(value)
    # Long words: in pieces joined with .., so no line passes 120 columns.
    words, pieces, line = value.split(' '), [], ''
    for word in words:
        candidate = (line + ' ' + word) if line else word
        if len(candidate) > 70 and line:
            pieces.append(line + ' ')
            line = word
        else:
            line = candidate
    pieces.append(line)
    joiner = ' ..\n' + pad + '        '
    return pad + joiner.join(json.dumps(piece, ensure_ascii=False) for piece in pieces)


def floats(rgb_text):
    return [round(int(c) / 255, 3) for c in rgb_text.split(',')]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runes, themes = [], {'Arcane': ARCANE}
    for rune_id, colour, school, text, source, glyph in RUNES:
        th = colour if isinstance(colour, dict) else theme(colour)
        entry = {'id': rune_id, 'theme': th, 'school': school, 'text': text, 'from': source, 'glyph': glyph,
                 'deep': th['deep'], 'glow': f'rgba({th["rgb"]},', 'hue': th['hue']}
        if rune_id in BUILT:
            entry['icons'] = BUILT[rune_id]['icons']
            entry['built'] = True
            if th is not ARCANE:
                themes[str(rune_id)] = th
        runes.append(entry)
    names = {}
    catalog = (ADDON / 'Catalog.lua').read_text()
    for rune_id in [r[0] for r in RUNES]:
        start = catalog.index(f'{{ id = {rune_id},')
        names[rune_id] = catalog[catalog.index('name = "', start) + 8:catalog.index('",', catalog.index('name = "',
                                                                                                         start))]
    for entry in runes:
        entry['name'] = names[entry['id']]
        # A rune with its own icon (icons/spells/, as its catalog entry names it) shows it in place of its glyph.
        start = catalog.index(f'{{ id = {entry["id"]},')
        icon = catalog[catalog.index('icon = "', start) + 8:catalog.index('",', catalog.index('icon = "', start))]
        # A larger copy (icons/spells/large/, not in the client patch) for the card, when there is one.
        png = HERE / 'icons' / 'spells' / 'large' / f'{icon}.png'
        if not png.exists():
            png = HERE / 'icons' / 'spells' / f'{icon}.png'
        if png.exists():
            entry['icon'] = 'data:image/png;base64,' + base64.b64encode(png.read_bytes()).decode()
    fonts = {'FONT_CINZEL_700': FONTS / 'Cinzel-Bold.ttf', 'FONT_CINZEL_900': FONTS / 'Cinzel-Black.ttf',
             'FONT_ALEGREYA_400': FONTS / 'AlegreyaSans-Regular.ttf',
             'FONT_ALEGREYA_500': FONTS / 'AlegreyaSans-Medium.ttf',
             'FONT_ALEGREYA_700': FONTS / 'AlegreyaSans-Bold.ttf',
             'FONT_ALEGREYA_ITALIC': FONTS / 'AlegreyaSans-Italic.ttf'}
    job = {'fonts': {k: str(v) for k, v in fonts.items()}, 'runes': runes, 'themes': themes, 'card': CARD,
           'core': CORE, 'seg': SEG, 'icon': ICON, 'option': OPTION, 'pill': PILL, 'num': NUM, 'sprites': SPRITES,
           'labels': LABELS, 'labelScale': 2}
    for spec in LABELS.values():
        spec.setdefault('scale', 2)
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        (work / 'job.json').write_text(json.dumps(job))
        # bake.js reads labelScale per label: one bake per scale.
        shares = {}
        for scale in sorted({spec['scale'] for spec in LABELS.values()}):
            job['labelScale'] = scale
            job['labels'] = {k: v for k, v in LABELS.items() if v['scale'] == scale}
            (work / 'job.json').write_text(json.dumps(job))
            subprocess.run(['node', str(HERE / 'rune_art' / 'bake.js'), str(work / 'job.json'), str(work / 'png')],
                           check=True, cwd=HERE / 'rune_art')
            sizes = json.loads((work / 'png' / 'labels.json').read_text())
            for name, size in sizes.items():
                shares[name] = size
        labels = {}
        for png in sorted((work / 'png').glob('*.png')):
            if png.stem not in KEPT:
                continue
            with Image.open(png) as image:
                u, v = save(image.convert('RGBA'), png.stem)
            if png.stem in shares:
                labels[png.stem] = {'w': shares[png.stem][0], 'h': shares[png.stem][1], 'u': round(u, 4),
                                    'v': round(v, 4)}
    # The rune button's ring (rune_art/rune_ring.png, the gold silhouette): 256 pixels a side, uncompressed (DXT's
    # blocks broke its thin gold rim up into pixels).
    with Image.open(HERE / 'rune_art' / 'rune_ring.png') as ring:
        (OUT / 'RuneRing.blp').write_bytes(blp.encode_raw(ring.convert('RGBA').resize((256, 256), Image.LANCZOS)))
    print(f'  {len(list(OUT.iterdir()))} files in {OUT.relative_to(HERE)}')

    art = {'card': {'u': round(300 * CARD['scale'] / CARD['size'], 4), 'v': round(440 * CARD['scale'] / CARD['size'],
                                                                                  4)},
           'option': {'u': round((340 + 2 * OPTION['margin']) * OPTION['scale'] / OPTION['size'][0], 4),
                      'v': round((172 + 2 * OPTION['margin']) * OPTION['scale'] / OPTION['size'][1], 4),
                      'margin': OPTION['margin']},
           'pill': {'u': round(106 * PILL['scale'] / PILL['size'][0], 4),
                    'v': round((46 + 2 * PILL['margin']) * PILL['scale'] / PILL['size'][1], 4),
                    'margin': PILL['margin'], 'width': 106},
           'num': {'span': NUM['size'] / NUM['scale']}, 'seg': {'span': 260}, 'labels': labels, 'runes': {}}
    for entry in runes:
        th = entry['theme']
        rune = {'rgb': floats(th['rgb']), 'hot': floats(th['hot']), 'ink': floats(th['ink']),
                'muted': floats(th['muted']), 'hue': floats(css(tuple(int(th['hue'][i:i + 2], 16) for i in (1, 3, 5)))),
                'inner': floats(css(tuple(int(th['inner'][i:i + 2], 16) for i in (1, 3, 5))))}
        if entry['id'] in BUILT:
            built = BUILT[entry['id']]
            rune.update({'built': True, 'core': built['core'], 'asks': built['asks'],
                         'abilities': built['abilities'],
                         'texts': built['texts'],
                         'slots': built.get('slots', ['Invocation', 'Manifestation', 'Adaptation'])})
        art['runes'][entry['id']] = rune
    art['arcane'] = {'rgb': floats(ARCANE['rgb']), 'hot': floats(ARCANE['hot']), 'ink': floats(ARCANE['ink']),
                     'muted': floats(ARCANE['muted']),
                     'hue': floats(css(tuple(int(ARCANE['hue'][i:i + 2], 16) for i in (1, 3, 5)))),
                     'inner': floats(css(tuple(int(ARCANE['inner'][i:i + 2], 16) for i in (1, 3, 5))))}
    text = ('-- Generated by client-patch/build_rune_art.py: the rune panel\'s art (Art/), each rune\'s colours and the '
            'words of\n-- the runes the panel builds (the "Legendary Rune Panel" mockup\'s).\nEmberforgeRunesArt = '
            + lua(art).lstrip() + '\n')
    (ADDON / 'Art.lua').write_text(text)
    print('  Art.lua')


if __name__ == '__main__':
    main()
