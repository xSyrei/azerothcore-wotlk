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
     'Crimson Communion links the pack to you; Blood Strike and Sanguine Recall take their blood back.',
     'Crimson Communion and Blood Strike',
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
        'core': 'Consecration becomes the **Sanctified Paragon**: an **aura** you turn on and off that follows you, '
                'costing **1% of your base mana** a second. Every second it deals Holy damage to each enemy within '
                '**8 yards**: a second of your **Consecration** plus 15% of your power, **5% more** for each other '
                'enemy in it. **Judgment**, **Crusader Strike**, **Holy Shock** and **Shield of Righteousness** used '
                'in it give extra.',
        'slots': ['Presence', 'Manifestation', 'Covenant'],
        'asks': ['How the aura covers the ground', 'Whether it damages, heals or shields', 'What else it gives you'],
        'texts': [
            'The aura reaches 12 yards instead of 8, and each other enemy in it adds 8% more damage instead of 5%.',
            'The aura shrinks to 4 yards, but as you move you leave holy footprints, 4 yards around, that last 2 sec '
            "and deal the aura's damage. An enemy is hit once a second, however many it stands in.",
            "Standing still for 3 sec raises the aura's damage, healing and shields by 10% until you move.",
            'After you Charge, the aura reaches 4 yards farther for 4 sec and its next hit is 15% stronger. Once '
            'every 12 sec.',
            'Divine Shield while the aura is on makes its next 3 seconds cost no mana. Once every 60 sec.',
            'Damage: each second the aura hits an enemy, that enemy takes 3% more damage from the aura, up to 15% at '
            '5 stacks. The stacks fade 2 sec after it leaves the aura.',
            'Healing: the aura no longer deals damage. Every second it heals you and each injured party member in it '
            'for 60% of the damage it would deal one enemy, plus 9.6% of your spell power.',
            'Protection: the aura no longer deals damage. Every 5 sec it shields the most injured party member in it '
            '(you included) for 6 sec, absorbing three times the damage the aura would deal one enemy each second '
            'plus 48% of your spell power. One shield at a time.',
            "Damage: Judgment's extra hit in the aura is a whole second of the aura's damage instead of half. The "
            'aura keeps dealing damage.',
            'Healing: the aura no longer deals damage. Every second it heals you and each injured party member in it '
            'for 45% of the damage it would deal one enemy, plus 7.2% of your spell power. Your Flash Heal on the '
            'most injured of them heals them again for 90% of its amount, once every 8 sec.',
            "The aura's damage, and Judgment's extra hit, cause 50% more threat. Needs Sanctified Condemnation or "
            'Radiant Judgment, which keep the aura dealing damage.',
            'An enemy the aura hits 3 seconds in a row moves 15% slower while it stays in the aura. Needs Sanctified '
            'Condemnation or Radiant Judgment, which keep the aura dealing damage.',
            'The aura costs 0.75% of your base mana a second instead of 1%.',
            "When Holy Shock's heal spreads to a second ally in the aura, that ally is also shielded for 20% of that "
            'second heal for 4 sec, once every 8 sec.',
            "Shield of Righteousness's shield in the aura absorbs 12% of your maximum health instead of 9%.",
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
        'core': '**Lightning Bolt** (1 charge, 2 if instant) and **Chain Lightning** (2) charge your **Lightning '
                'Shield**, up to **9**. **Earth Shock** releases every charge above 3 as **Fulmination**: **25%** of '
                'your power each as Nature damage, **8% stronger** for each charge released. At 9, your next Earth '
                'Shock is free and deals **50% more**. Lightning Bolt arcs **20%** of its damage to another enemy.',
        'slots': ['Bolt', 'Shield', 'Release'],
        'asks': ['How your spells charge the shield', 'What a charged shield does', 'How Earth Shock releases it'],
        'texts': [
            'Lightning Bolt becomes Ball Lightning, a slow orb that zaps the nearest enemy within 8 yards every 0.5 '
            'sec for 10% of your power. On reaching its target it bursts for 38% of your power, half that to others '
            'within 8 yards. Adds 2 charges.',
            'Lightning Bolt has a 25% chance to strike its target again for half its damage and add 1 more charge.',
            'Lightning Bolt deals 20% more, and its arc hits 2 other enemies for 40% of its damage each instead of 1 '
            'for 20%.',
            'Chain Lightning adds 1 more charge for each enemy it hits, on top of its 2.',
            'Lightning Bolt adds 2 charges instead of 1 (4 if cast instantly), plus 1 more for each Maelstrom Weapon '
            'stack it uses up.',
            'While you hold 6 charges or more in combat, your shield zaps an enemy within 10 yards of you every 2 sec '
            'for 30% of your power. It uses up no charges.',
            'Each charge you gain while your shield is already full strikes your target at once for 40% of your power '
            'instead of being lost.',
            'Earth Shock (or Storm Lance) marks its target with a Lightning Rod for 6 sec: your Lightning Bolts at it '
            'add 1 more charge (2 if cast instantly).',
            'You deal 3% more Nature damage for each charge above 3 your shield holds (18% more at 9).',
            'While you are in combat, your shield gains a charge every 3 sec.',
            'Earth Shock becomes Storm Lance, a 30-yard line of lightning. It strikes its target for 20% of your '
            'power plus 10% for each charge you hold, and up to 4 other enemies in the line for a quarter of that. It '
            'uses up no charges.',
            'Fulmination deals 20% more, and arcs to 2 more enemies within 10 yards of its target for 30% of its '
            'damage each.',
            'Fulmination also burns its target for 40% of its damage again as Nature damage over 6 sec.',
            'Your shield holds up to 12 charges instead of 9. Full Charge then needs 12, and its Fulmination deals '
            '75% more instead of 50%.',
            'Releasing 5 or more charges with Fulmination makes your next Lightning Bolt instant, so it adds 2 '
            'charges.',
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
        'core': '**Attacks you dodge, parry or block** charge **Thunder** (27% of a dodged or parried blow, 13% of a '
                'blocked one), up to **20%** of your health. **Revenge** and **Thunder Clap** release it all as '
                '**Thunder Ward**, a shield three times that size for 10 sec, and a **Thunder Strike** of Nature '
                'damage. Thunder Clap also lays a **Thunderfield** for 16 sec.',
        'slots': ['Charge', 'Release', 'Resonance'],
        'asks': ['What charges your Thunder', 'What its release does to enemies', 'How Thunder protects you'],
        'texts': [
            "Stormstep makes you dodge and parry your target's attacks 5% more often each instead of 3%.",
            'A blocked attack adds 22% of the blow to your Thunder instead of 13%.',
            'Thunder Clap first adds 2% of your maximum health to your Thunder, then releases it.',
            "Each time an enemy's hit uses up one of your Lightning Shield orbs, you gain Thunder equal to 1% of your "
            'maximum health, once every 3 sec.',
            'While you stand in your own Consecration, attacks you dodge, parry or block add 30% more Thunder.',
            "Thunder Clap's Thunder Strike deals 50% of the Thunder released instead of 25%, and hits up to 8 enemies "
            'instead of 5.',
            "Revenge's Thunder Ward is 15% larger.",
            'Enemies hit by a Thunder Strike attack 4% slower for 6 sec.',
            "A Thunder Strike on an enemy with your Flame Shock also burns it for 40% of the strike's damage over 6 "
            'sec.',
            'A Thunder Strike on an enemy with your Frost Fever also deals 25% of your attack power as Frost damage '
            'and slows its movement by 25% for 3 sec.',
            "Revenge's Thunder Strike deals 10% more and causes twice the threat, and its target deals you 3% less "
            'damage for 6 sec.',
            'Every Thunder Ward, from Revenge or Thunder Clap, absorbs 15% more.',
            "Enemies with your Thunder Clap's slow on them deal you 4% less physical damage.",
            "Revenge's Thunder Ward is 35% larger. Revenge also gives you 10 Rage, once every 8 sec.",
            'When your Earth Shield heals you, you gain Thunder equal to 8% of the heal, once every 6 sec.',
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
        'core': '**Riptide** places your **Wellspring** on its target for 20 sec. Your heals on them fill it with '
                '**180%** of each heal, up to **900%** of your spell power. **Chain Heal** on them heals them 20% '
                'more and pours it out: up to **450%** of your spell power each to the **3** most injured allies '
                'within 12.5 yards.',
        'slots': ['Spring', 'Current', 'Undertow'],
        'asks': ['What the Wellspring does as it fills', 'Where the release flows', 'What the release leaves behind'],
        'texts': [
            'In combat, every 6 sec the Wellspring heals the most injured ally within 8 yards of its bearer (not the '
            'bearer) for 60% of your spell power.',
            'The Wellspring holds 30% more: up to 1170% of your spell power.',
            'The release reaches 18 yards instead of 12.5, and each ally it heals is also healed for 30% of your '
            'spell power over 6 sec.',
            'Healing Wave on the bearer also heals the most injured ally within 10 yards of them for 75% of your '
            'spell power, once every 8 sec.',
            "Your Renew's healing on the bearer fills the Wellspring three times as much (540% of each heal).",
            'The release heals 40% more on an ally below half health and 10% more on anyone else.',
            'The release heals 30% more in total, but no single ally gets more than half of it.',
            'The first ally the release reaches is healed 30% more.',
            'When a heal would overfill the Wellspring, 70% of what does not fit heals the most injured ally within '
            '12.5 yards of the bearer at once.',
            'Holy Shock healing the bearer makes the next release within 8 sec also heal one more ally, for 25% of '
            'the release.',
            'Each ally the release heals is also shielded for 25% of that heal for 4 sec.',
            'The release reaches 20 yards instead of 12.5 and heals 20% more.',
            'Each ally the release heals is healed for 25% of that heal again over 4 sec.',
            'The first two Chain Heals you cast on your Soothing Mist target while channelling it go off at once '
            'without breaking the channel. Soothing Mist on the bearer fills the Wellspring like any heal.',
            'An ally the release heals who has your Power Word: Shield is also shielded for 30% of that heal for 4 '
            'sec.',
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
        'core': 'While you channel **Soothing Mist**, every heal of yours on its target spills over: a **Wandering '
                'Mist** heals your most injured other ally within **20 yards** for **180%** of it. **Vivify** and '
                '**Enveloping Mist** on your Soothing Mist target go off at once without breaking the channel.',
        'slots': ['Mistflow', 'Technique', 'Approach'],
        'asks': ['Where the mist goes', 'What you weave into the channel', 'What the mist leaves behind'],
        'texts': [
            'Wandering Mist reaches 30 yards instead of 20, and each one also heals the next most injured ally for '
            '20% of its healing.',
            'Each Wandering Mist heals the 2 most injured allies instead of 1, for 60% as much each (108% of your '
            'heal).',
            'Wandering Mist heals allies below half health for 60% more.',
            'A Wandering Mist on an ally with your Renew makes that Renew last 2 sec longer (up to 6 sec more per '
            'Renew), once every 3 sec.',
            'A Wandering Mist on an ally with your Riptide also heals the most injured ally within 8 yards of them '
            'for 150% of it, once every 6 sec.',
            'Enveloping Mist cast on your Soothing Mist target also wraps the most injured ally within 20 yards of '
            'them in a Lesser Enveloping Mist that heals 90% as much over 6 sec. One at a time.',
            'Vivify cast on your Soothing Mist target while you channel heals 15% more.',
            'Soothing Mist heals 60% more on an ally who has your Enveloping Mist.',
            'Holy Shock on your Soothing Mist target goes off at once without breaking the channel, and its Wandering '
            'Mist heals twice as much.',
            'Chain Heal on your Soothing Mist target goes off at once without breaking the channel, once every 8 sec.',
            'Each Wandering Mist also heals its ally for 15% of it again over 4 sec.',
            'Starting Soothing Mist on a new ally within 1 sec of ending it on the last one leaves that last ally 4 '
            "more seconds of healing at three times Soothing Mist's rate, once every 12 sec.",
            'Every Wandering Mist also shields its ally for 15% of its healing for 4 sec.',
            'A Wandering Mist on an ally with your Renew heals 60% more instead of 15%.',
            'A Wandering Mist on an ally below half health also shields them for 60% of its healing for 4 sec.',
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
        'core': '**Beacon of Light** becomes **Dawn Vow**: vow yourself or an ally. **Judgment**, **Crusader Strike** '
                'or **Holy Shock** marks its enemy and sends a **Dawn Echo** from your vow, once every **3 sec**: it '
                'heals the most injured ally near them for **420%** of your power and strikes your marked enemy for '
                '**15%**.',
        'slots': ['Doctrine', 'Dawn', 'Pilgrimage'],
        'asks': ['What each echo heals and strikes', 'How far the dawn spreads', 'What your vow carries'],
        'texts': [
            'The echo heals for 465% of your power instead of 420%. Its strike stays at 15%.',
            'The echo strikes your marked enemy for 100% of your power instead of 15%, and heals for 315% instead of '
            '420%.',
            'Echoes take turns: one heals for 465% of your power and strikes for 15%, the next heals for 270% and '
            'strikes for 100%.',
            'While your Earth Shield is on your vowed ally, each echo also shields them for 75% of your power for 4 '
            'sec. The heal stays at 420%.',
            'The echo strikes your marked enemy for 80% of your power and heals for 315%. If your Flame Shock is on '
            'that enemy, it also deals 50% of your power as Fire damage.',
            'The echo runs in a line from your vowed ally to your marked enemy, healing up to 3 allies and striking '
            'up to 3 enemies along it for 70% each. A lone marked enemy takes the full strike.',
            'Each echo also heals up to 2 more allies near your vow for 25% of its heal each.',
            'Each echo leaves holy ground 4 yards around your vowed ally for 4 sec. Every second it heals the most '
            'injured ally standing in it for 30% of your power.',
            "The echo's strike deals 50% more as an extra Dawnfire hit, and the most injured ally near your vow is "
            'healed for what that extra hit dealt.',
            'Chain Heal on your vowed ally makes your next echo within 6 sec heal one more ally for 40% of its heal.',
            'Holy Shock leaves an afterimage on your vowed ally for 6 sec: the next echo after it goes off a second '
            'time at 30% strength.',
            'Moving your Dawn Vow to a different ally heals them for 90% of your power.',
            'Once you or your vowed ally have moved 8 yards since the last echo, the next echo heals one more ally '
            'for 40% of its heal (the most injured again if no one else is hurt).',
            'Every echo while your Renew is on your vowed ally makes that Renew last 2 sec longer (up to 6 sec more '
            'per Renew).',
            'Lava Lash on your marked enemy also sends an echo (still at most once every 3 sec).',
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
        'core': '**Mind Flay** calls a **Hollow Echo** for 10 sec (up to **3**): it follows you and channels Mind '
                'Flay on your target for **45%** of yours, **5% more** for each of your damage over time effects '
                'there. **Mind Blast** turns every echo on its target in a **barrage** of **3 bolts**, each 60% of '
                'one second of your Mind Flay.',
        'slots': ['Congregation', 'Sermon', 'Command'],
        'asks': ['Where your echoes stand', 'How they answer Mind Blast', 'What else they do'],
        'texts': [
            'Your echoes keep following you, and their Mind Flay deals 15% more damage.',
            'Your echoes stay where they were called instead of following you, reach enemies up to 50 yards away '
            'instead of 40, and their Mind Flay deals 20% more damage.',
            'Each echo stays on the enemy it was called for and follows it while it lives, and their Mind Flay deals '
            '20% more damage.',
            'Barrage bolts deal 20% more damage to an enemy with your Corruption.',
            "An echo's Mind Flay on an enemy with your Moonfire also deals 10% of your spell power as Arcane damage, "
            'once every 2 sec for each echo.',
            'Your echoes fire their barrages together instead of one after another, and each bolt deals 20% more: 72% '
            'of one second of your Mind Flay.',
            "Mind Blast sends each echo's barrage at a different enemy with your Shadow Word: Pain, your target "
            'first. Echoes left over fire at your target.',
            "Instead of bolts, each echo screams in a line toward Mind Blast's target, hitting up to 5 enemies along "
            'it for 90% of one second of your Mind Flay each.',
            'Shadow Bolt turns your oldest echo on its target with a Shadow hit of 30% of your spell power, once '
            'every 8 sec. It fires no barrage.',
            "A Frostbolt on an echo's enemy makes that echo's next barrage hit one other enemy within 8 yards with "
            'each bolt, for half damage.',
            "As a Hollow Echo's 10 sec run out, it strikes its enemy for 3 seconds of its own Mind Flay at once.",
            "Mind Blast moves your echoes beside their barrage's target, and the first bolt of each barrage deals 30% "
            'more damage.',
            "While you are moving, your echoes' Mind Flay deals 25% more damage.",
            "While you channel Drain Soul on an echo's enemy, that echo's Mind Flay deals 20% more damage.",
            'A barrage that finishes while your Renew is on you heals you for 90% of your spell power, once every 8 '
            'sec.',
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
        'core': '**Fireball** embeds a **Sunshard** (up to 5 enemies). **Frostbolt** on it **fractures** it: **90%** '
                'of your spell power as Frostfire to that enemy, **55%** to others within 8 yards, and its core '
                'breaks. Your next **Fireball** on the **Broken Core** collapses it for **60%** to it and enemies '
                'near it, and shards them all.',
        'slots': ['Sunshard', 'Fracture', 'Collapse'],
        'asks': ['Where Sunshards go', 'How a fracture breaks out', 'What the collapse brings'],
        'texts': [
            'A fracture embeds a Sunshard in every enemy it splashes that has neither a Sunshard nor a Broken Core. '
            'With no other enemy within 8 yards, it deals 25% more to its target.',
            "2 sec after a fracture, its shard swings back and strikes the same enemy for 35% of the fracture's "
            'damage.',
            'A Sunshard stays where its enemy stood for its 10 sec, even if that enemy dies, and Frostbolt on any '
            'enemy within 6 yards of it fractures it. Fractures deal 30% more to their target.',
            'A fracture on an enemy with your Moonfire also deals 45% of your spell power as Arcane damage to it and '
            'to every enemy the fracture splashes.',
            'Chain Lightning embeds a Sunshard in every enemy it hits. Fracturing those Sunshards also deals 65% of '
            'your spell power as Nature damage to their enemy.',
            'A fracture also bursts in a cone up to 12 yards away from you, hitting up to 4 other enemies for 60% of '
            "the fracture's damage. With no other enemy within 8 yards, the target takes 25% more.",
            "A fracture also pierces up to 3 enemies behind its target, within 15 yards, for 110% of the fracture's "
            'damage. With no other enemy within 8 yards, the target takes 25% more.',
            'A fracture leaves scalding ground 6 yards around it for 4 sec, dealing 11% of your spell power as '
            'Frostfire damage each second to up to 5 enemies in it.',
            'Ice Lance also fractures a Sunshard, once every 6 sec.',
            'Fractures deal 25% more to an enemy with your Flame Shock, and such a fracture spreads your Flame Shock '
            'to every enemy it splashes, once every 6 sec.',
            'The collapse deals 50% more damage.',
            'The collapse also fractures one other Sunshard within 8 yards at half damage. With none near, it strikes '
            'its own target for half a fracture (45% of your spell power).',
            '1 sec after the collapse, it strikes again for 60% of its damage on every enemy it hit.',
            'Ice Lance on a Broken Core deals 70% of your spell power instead of 35%, to it and up to 2 other enemies '
            'within 6 yards, and your next Fireball within 6 sec casts 20% faster.',
            'Frostfire Bolt does both jobs, 15% stronger: it fractures a Sunshard, collapses a Broken Core, or embeds '
            'a Sunshard in an enemy with neither.',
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
        'core': '**Eviscerate** calls a **phantom assassin**: **0.6 sec** later it strikes for **290%** of '
                "Eviscerate's damage and sweeps up to **2** other enemies for 30% of that. Each strike makes your "
                '**Energy** regenerate **100%** faster for 8 sec. **Backstab** marks its target so the phantom deals '
                '**25%** more.',
        'slots': ['Execution Style', 'Timing', 'Aftermath'],
        'asks': ['How the phantom strikes', 'When the phantom strikes', 'What follows its strike'],
        'texts': [
            "The phantom deals 30% more damage: 377% of Eviscerate's damage.",
            "The phantom strikes 3 times, 0.2 sec apart, for 334% of Eviscerate's damage in all. Each cut sweeps "
            'nearby enemies too.',
            "The phantom's sweep hits up to 3 other enemies for 40% of its strike (116% of Eviscerate's damage each) "
            'instead of 2 for 30%.',
            "The phantom's strike on an enemy with your Frost Fever also deals 20% of your attack power as Frost "
            'damage.',
            "The phantom's strike on an enemy with your Flame Shock also deals 20% of your spell power as Fire "
            'damage.',
            'The phantom strikes 0.1 sec after Eviscerate instead of 0.6, and your next Sinister Strike, Backstab, '
            'Hemorrhage or Ghostly Strike within 6 sec costs 10 less Energy.',
            "The phantom waits 2 sec instead of 0.6, then strikes 30% harder: 377% of Eviscerate's damage.",
            "Instead of striking, the phantom opens a bleed: 348% of Eviscerate's damage over 4 sec, on its sweep "
            'targets too. A new bleed refreshes the old one rather than stacking.',
            "The phantom's strike on an enemy with your Hunter's Mark also hits one other enemy within 8 yards for "
            'half its damage.',
            "The phantom's strike on an enemy with your Corruption also deals 25% of its damage as Shadow damage over "
            '6 sec.',
            'If its target dies before the phantom strikes, it strikes the nearest enemy within 10 yards instead.',
            'Each phantom strike gives you 30% more movement speed for 3 sec.',
            "Backstab's mark makes the phantom deal 40% more damage instead of 25%.",
            'A phantom strike while your Renew is on you heals you for 90% of your spell power, once every 10 sec.',
            "The phantom's strike on an enemy with your Rend makes your next Sinister Strike within 6 sec deal 20% "
            'more damage.',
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
        'core': '**Kill Command** and **Multi-Shot** unleash **Spectral Beasts**, ghostly copies of your pet, for '
                '**10 sec** (up to **8**). Each bites its prey every **1.5 sec** for **11%** of your ranged attack '
                'power and tears up to **2** enemies near it for 90% as much. During **Bestial Wrath**, a beast joins '
                'every second.',
        'slots': ['Spectral Beast', 'The Hunt', 'Final Attack'],
        'asks': ['How the beasts bite', 'How the pack hunts', 'What a beast does as it fades'],
        'texts': [
            'Spectral Beasts bite and tear 25% harder.',
            "A beast's tear reaches up to 3 other enemies instead of 2, for 80% of its bite instead of 90%.",
            'Each bite and tear also makes its enemy bleed for 10% of it every second for 4 sec. A new bleed '
            'refreshes the old one rather than stacking.',
            "A beast's bite deals 50% more to an enemy with your Hunter's Mark instead of 15%.",
            'Each bite on an enemy with your Frost Fever also deals 2.5% of your ranged attack power as Frost damage.',
            'Spectral Beasts bite the first enemy they were sent at 20% harder (they still hunt on when it dies).',
            "Spectral Beasts hunt for 14 sec instead of 10, and Bestial Wrath's beasts for 6 sec instead of 4.",
            'Multi-Shot hits up to 4 enemies, sending a beast at each.',
            "Arcane Shot's stronger next bite deals 80% more instead of 20%.",
            'Lightning Bolt sends all your beasts to its target, and the next beast bite within 6 sec adds 20% of '
            'your spell power as Nature damage. Once every 6 sec.',
            "As a Spectral Beast's time runs out, it pounces for 150% of a bite, tearing nearby enemies too.",
            "As a Spectral Beast's time runs out, it bites 4 times in a quick flurry, each 40% of a bite and each "
            'tearing too.',
            "As a Spectral Beast's time runs out, Multi-Shot's cooldown drops by 1 sec.",
            "As a Spectral Beast's time runs out, it pounces on the enemy with your Hunter's Mark for 45% of your "
            'ranged attack power, and up to 2 enemies within 5 yards of it for half that.',
            "As a Spectral Beast's time runs out with your Mend Pet on your pet, it heals your pet for 15% of its "
            'maximum health and bites its prey for 40% of your ranged attack power, tearing too.',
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
        'core': '**Arcane Blast** gives you **Arcane Insight** (up to **4**). At **3 or more**, your next **Arcane '
                'Missiles** spends it all: it costs no mana and fires **2 Insight missiles** for each Insight, each '
                "**75%** of an Arcane Missile's damage. When it finishes, your next **Arcane Blast** is instant.",
        'slots': ['Invocation', 'Manifestation', 'Adaptation'],
        'asks': ['What gives you more Insight', 'What the Insight missiles do', 'What the empowered channel does'],
        'texts': [
            'Every third Arcane Blast that hits gives 2 Insight instead of 1.',
            'A critical Arcane Blast gives 2 extra Insight. An Arcane Explosion that gives Insight and crits gives 1 '
            'extra.',
            'Insight stacks up to 6 instead of 4. The volley still caps at 8 missiles, but spending 5 or 6 makes each '
            'deal 30% more for each Insight above 4 (60% more at 6).',
            'A Lightning Bolt hit on an enemy your Arcane Blast hit in the last 15 sec makes the Insight missiles of '
            'your next empowered Arcane Missiles within 8 sec deal 50% more.',
            'A Starfire hit gives 2 Insight and makes your next Arcane Blast within 6 sec deal 50% more. Once every 6 '
            'sec.',
            'Insight missiles deal 25% more damage to their target.',
            'Each Insight missile also hits up to 2 other enemies within 8 yards of its target for 35% of its damage. '
            'With no other enemy that close, it deals 25% more instead.',
            'Insight missiles leave Arcane Echo on their target: 40% of their damage again over 6 sec. A new Echo '
            'adds to what is left of the last.',
            'A Frostbolt hit gives 1 Insight (once every 8 sec) and readies your next empowered Arcane Missiles '
            'within 15 sec: it fires 4 extra Insight missiles, and its first one also hits 2 other enemies within 8 '
            'yards for half.',
            'Finishing an empowered Arcane Missiles charges you for 6 sec: your next Arcane Blast also deals 60% of '
            'your Arcane spell power, or your next Arcane Explosion also deals 30% of it to up to 5 enemies within 8 '
            'yards.',
            'An empowered Arcane Missiles does not channel: you fire only its Insight missiles, one every 0.3 sec, '
            '10% stronger, and you are free to move and cast.',
            'Finishing an empowered Arcane Missiles restores 3% of your maximum mana, and your Arcane Blasts deal 30% '
            'more for 6 sec.',
            'All the Insight missiles fly as the channel starts, 0.15 sec apart, and deal 20% more. Interrupting the '
            'channel no longer loses them.',
            'A Fire Blast hit within 6 sec of finishing an empowered Arcane Missiles fires 4 Insight missiles at its '
            'target (once for each empowered channel).',
            'Finishing an empowered Arcane Missiles while your Lightning Shield is up strikes its target for 20% of '
            'your Nature spell power as Nature damage for each Insight spent.',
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
            'Volley**: **15 Icicles**, 30% of your power each, split among its target and every enemy near it.',
        'slots': ['Formation', 'Winter', 'Arctic Force'],
        'asks': ['What forms more Icicles', 'How your Icicles strike', 'How the crown is unleashed'],
        'texts': [
            'Howling Blast looses an Icicle at each enemy it hits (up to 5), 15% of your power each.',
            'Icy Touch forms 2 Icicles above you: 1 sec later they strike its target for 25% of your power each.',
            'Frost Shock looses 2 Icicles at its target, 25% of your power each, and each adds 2 Splinters instead of '
            '1.',
            "Every second of Blizzard's channel looses an Icicle at the enemy it damaged with the most health, 20% of "
            'your power.',
            'Cone of Cold looses an Icicle at each enemy it hits (up to 5), 15% of your power each.',
            "Frostbolt's Icicles deal 50% more: 60% of the Frostbolt's damage.",
            'Your Icicles also hit up to 2 other enemies within 8 yards for half their damage. With no other enemy '
            "that close, they deal 30% more instead. Not the Crown Volley's.",
            'Your Icicles slow their enemy by 20% for 3 sec and deal 25% more to a slowed enemy.',
            'Frostbite stacks up to 5 times: your Frostbolt and Ice Lance deal 10% more to that enemy for each stack '
            'beyond the first (60% more at 5).',
            'Your Icicles deal 50% more to a rooted or frozen enemy (Frost Nova, Freeze) and to one below 35% health.',
            "The Crown Volley's Icicles deal 45% of your power each instead of 30%.",
            "All 15 of the Crown Volley's Icicles strike Ice Lance's target, 30% more each.",
            'The Crown Volley freezes the ground where it strikes for 6 sec: enemies within 8 yards of it take 10% of '
            'your power every second and are slowed by 50%.',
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
        'core': '**Pyroblast** leaves a **Phoenix Ember** on its target for **8 sec**. **Fire Blast** on that enemy '
                'calls a **phoenix** that dives from behind you onto it, burning the enemies it flies over, striking '
                "it for **50%** of the Pyroblast's damage and enemies near it for **40%**. Everything it strikes "
                'catches **Phoenix Burn**.',
        'slots': ['Phoenix', 'Flight', 'Wake'],
        'asks': ['How strong the phoenix is', 'How the phoenix flies', 'What it leaves when its flight ends'],
        'texts': [
            "The phoenix's strike on its target deals 35% more: about 68% of the Pyroblast's damage instead of 50%.",
            "The phoenix's path is 6 yards wide instead of 3. Enemies it flies over take 35% of the Pyroblast's "
            'damage instead of 25%, and enemies near its target 50% instead of 40%.',
            'Three smaller phoenixes dive instead of one, each dealing 40% of the usual damage (120% in all). Each '
            'one that ends its flight makes your next Pyroblast cast 5% faster, up to 15%, for 6 sec.',
            "If the Ember's target has your Flame Shock, the phoenix strikes it for 35% more.",
            "A Lava Burst hit on the Ember's target adds one more, smaller phoenix to the next dive, dealing 60% of "
            'the usual damage (once for each Ember).',
            "The phoenix flies twice as fast, 40 yards a second. When its flight ends, your Fire Blast's cooldown is "
            '2 sec shorter.',
            'After its strike, the phoenix circles its target for 2 sec, then strikes it again for 35% of the '
            "Pyroblast's damage.",
            'After its strike, the phoenix swoops through up to 2 other enemies within 10 yards of its target, '
            "striking each for 40% of the Pyroblast's damage. Alone, its strike deals 30% more.",
            'The first time each phoenix flies through your Flamestrike, it deals 40% of your Fire spell power to up '
            'to 4 enemies in it. Alone, its strike deals 25% more.',
            "A Scorch hit on the Ember's target makes every hit of your next phoenix deal 30% more (lasts 8 sec).",
            'The phoenix leaves a trail of fire that lasts 4 sec: each second, up to 5 enemies on it burn for 12% of '
            "the Pyroblast's damage. Standing on several patches still burns once.",
            'Every enemy the phoenix hits also burns for 40% of that hit over 6 sec. A new burn adds to what is left '
            'of the last.',
            "When the phoenix's flight ends, it bursts for 30% of the Pyroblast's damage on up to 5 enemies within 6 "
            "yards of it. Ashen Flock's three phoenixes burst only once.",
            "When the phoenix's flight ends, your Flame Shock on its target spreads to up to 4 enemies within 8 "
            'yards. Its hits on enemies near its target deal 30% more to those with your Flame Shock. Alone, its '
            'strike on a Flame Shocked target deals 35% more.',
            "When the phoenix's flight ends, it leaves a nest of fire for 6 sec: each second, up to 5 enemies within "
            "6 yards of it take 6% of the Pyroblast's damage.",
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
        'core': '**Arcane Barrage** sets an **Arcane Orb** loose, once every **12 sec**. For **6 sec** it fires a '
                "**bolt** every second, **20%** of the Barrage's damage, at its target or the nearest enemy. Each "
                'bolt **bursts** for **60%** on up to **4** enemies near the one it hits.',
        'slots': ['Orbit', 'Discharge', 'Ending'],
        'asks': ['How the Orb moves', 'How its bolts hit', 'What it does when its time ends'],
        'texts': [
            "Each enemy the Orb flies through takes 2 bolts' damage (40% of the Barrage's damage), once per enemy, up "
            'to 5 enemies.',
            "The Orb flies to its target's spot and stays there. Its bolts deal 20% more to enemies within 5 yards of "
            'it.',
            'The Orb circles you for 8 sec instead of 6, and fires its bolts from you at enemies up to 40 yards away '
            'instead of 10.',
            "A Lightning Bolt hit on the Orb's target calls down 3 bolts' worth of Nature damage on it, bursting like "
            'a bolt. Once every 4 sec.',
            "The Orb's bolts deal 30% more to your Moonfire target, and their bursts spread that Moonfire to the "
            'enemies they hit.',
            "The Orb's hits deal 20% more to its target.",
            "Each bolt also strikes up to 2 other enemies within the Orb's reach for 50% of its damage. With no other "
            'enemy in reach, it strikes its target again for 35%.',
            'Each bolt becomes a lance that also pierces up to 3 enemies up to 10 yards behind its target for 80% of '
            'its damage. With no other enemy within 8 yards of its target, it deals 15% more.',
            'While the Orb is out, each of your Arcane Missiles that hits its target makes the Orb fire an extra bolt '
            'at it (up to 5 for each channel).',
            "A Fire Blast hit on the Orb's target makes the Orb flare: 2 bolts' worth of damage to every enemy within "
            '8 yards of the Orb. Once every 8 sec.',
            "When the Orb's time ends, it explodes for 4.5 bolts (90% of the Barrage's damage) on up to 5 enemies "
            'within 8 yards.',
            "When the Orb's time ends, it fires 3 last bolts at your current target (else its own), each worth 1.3 "
            "bolts (26% of the Barrage's damage) and bursting like any bolt.",
            "When the Orb's time ends, it leaves a field for 6 sec: each second, up to 5 enemies within 6 yards of it "
            'take 80% of a bolt.',
            "Each Arcane Blast hit on the Orb's target, and each Arcane Explosion within 8 yards of it (once every 2 "
            'sec), gives it a charge, up to 5. When its time ends, it bursts for 1.5 bolts per charge on up to 5 '
            'enemies within 8 yards.',
            "When the Orb's time ends, it shrinks and lasts 4 sec longer, firing 4 more bolts, one a second, at 85% "
            'strength. They burst too.',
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
        'core': '**Prayer of Mending** places a **Guiding Star** on its target for **12 sec**: it heals them every '
                '**2 sec** for **135%** of a Prayer of Mending, each heal **10%** stronger than the last (up to '
                '**30%**). Only **Greater Heal** on another ally moves it there.',
        'slots': ['Radiance', 'Guidance', 'Farewell'],
        'asks': ["What the star's heals do",
                 'What your other heals do with the star',
                 'What the star does when it ends'],
        'texts': [
            'Star heals heal 30% more.',
            'Each star heal also heals the most injured other ally within 10 yards of the bearer for 50% of it.',
            "Once the star's growth is at its maximum, each star heal also shields the bearer for 50% of that heal "
            'for 6 sec.',
            'Each star heal on your Earth Shield target also heals one injured ally within 10 yards of them for 62.5% '
            'of a star heal (before growth). No Earth Shield charge is used.',
            'Star heals on your Rejuvenation target heal 35% more, and each makes that Rejuvenation last 1 sec '
            'longer, up to 4 sec more for each cast.',
            "The star's growth goes up to 60% instead of 30% (six heals in a row).",
            "Flash Heal on the star's bearer makes the star heal them at once, without delaying its next regular "
            'heal. Once every 4 sec.',
            'Every third star heal also heals the most injured ally within 15 yards of the bearer for the same '
            'amount. If the bearer dies, the star moves to that ally instead of fading.',
            "Chain Heal cast on the star's bearer also heals each ally it jumps to for 75% of a star heal.",
            "Holy Shock on the star's bearer makes the star heal them at once for 90% of a star heal.",
            "When the star's 12 sec run out, it heals its bearer at once for 2.5 star heals, at their grown size.",
            "When the star's 12 sec run out, it leaves Afterglow on its bearer: 3.25 star heals, at their grown size, "
            'spread over 8 sec.',
            "When the star's 12 sec run out, it shields its bearer for 2.5 star heals, at their grown size, for 6 "
            'sec, and they move 30% faster for 3 sec.',
            "When the star's 12 sec run out, it heals its bearer for 2.5 star heals, at their grown size, and "
            'refreshes your Riptide on them to its full time (or places it, if you know Riptide).',
            "When the star's 12 sec run out, it heals its bearer for 2.5 star heals, at their grown size, and "
            'refreshes your Renew on them to its full time (or places it, if you know Renew).',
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
        'core': 'Each **Starfire** that hits calls a **lunar owl**: 1 sec later it dives on that enemy for **75%** of '
                "the Starfire's damage, hits up to **2** enemies near it for 30% of that, and leaves **Moonlit "
                'Prey**. **Wrath** on Moonlit Prey calls the owl back for **30%** of your spell power.',
        'slots': ['Guardian', 'Descent', 'Blessing'],
        'asks': ['What kind of owl comes', 'When and where the owls strike', 'What the owls give you'],
        'texts': [
            "Owls deal 20% more to the enemy they dive on: 90% of the Starfire's damage. Their hits on nearby enemies "
            'are unchanged.',
            'Each dive strikes up to 4 other enemies within 6 yards for 35% of its damage, instead of 2 for 30%.',
            'Each owl strikes 3 times, 1 sec apart, for 40% of its damage each (120% in all). Every strike hits '
            'nearby enemies; only the first lays Moonlit Prey. The last makes your next Starfire within 5 sec cost '
            '20% less mana.',
            "With your Hunter's Mark on an enemy, Starfire calls a Sentinel instead of an owl: it strikes your marked "
            "target at once, after 3 sec and after 6 sec, each for 45% of an owl's damage, following the mark. While "
            'it hunts, Starfire calls owls as usual.',
            'Half of each dive is Frost damage, and 1 sec later the owl strikes again for 20% of the dive as Frost. A '
            'Frostbolt hit on an enemy an owl is about to dive on bursts for 25% of your Frost spell power on it and '
            'up to 2 others within 6 yards (once per owl).',
            'Owls dive 0.1 sec after Starfire instead of 1 sec. Each owl makes your next Starfire within 5 sec cast '
            '10% faster.',
            'Owls wait 3 sec instead of 1, then dive for 20% more damage.',
            'Owls dive 15% harder on your Moonfire target and make that Moonfire last 4 sec longer instead of 2, up '
            'to 8 sec more for each cast.',
            "Your Arcane Shot or Aimed Shot on your Hunter's Mark target, while an owl is waiting to dive or a "
            'Sentinel is hunting, makes it strike that target for 25% of your Arcane spell power. Once every 6 sec.',
            'The return strike also deals 15% of your Nature spell power to up to 4 other enemies within 6 yards.',
            'Each owl strike wounds its target for 60% of that strike again over 6 sec. A new wound adds to what is '
            'left of the last.',
            'Every third owl makes your next Starfire within 5 sec instant, and you move 20% faster for 5 sec.',
            "Your Wrath on Moonlit Prey also calls an owl that dives for 65% of that Wrath's damage, and the return "
            'strike makes your next Wrath on that enemy within 5 sec deal 25% more.',
            "An owl or Sentinel striking your Hunter's Mark target leaves Exposed Prey on it for 6 sec (once every 4 "
            'sec): your next Starfire on it deals 25% more, or your next Arcane Shot, Aimed Shot or Steady Shot on it '
            'deals an extra 50% of your Arcane spell power.',
            'Every second owl dives twice: a second full dive 0.5 sec after the first.',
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
        'core': '**Wrath** leaves **Sunlight**. **Starfire** on Sunlight **collides** for **100%** of your Arcane '
                'spell power (**90%** to 4 enemies near it) and leaves **Moonlight**. **Wrath** on Moonlight '
                '**flares** for **40%** of your Nature spell power (**75%** to 4 near it) and leaves Sunlight again.',
        'slots': ['Collision', 'Alignment', 'Flare'],
        'asks': ['What the collision does', 'What changes between your casts', 'What the flare does'],
        'texts': [
            'The collision deals 40% more: 140% of your Arcane spell power.',
            "The collision's and the flare's hits on nearby enemies deal 30% more and reach 12 yards instead of 8.",
            'Instead of hitting at once, the collision ruptures each enemy it strikes for 150% of that hit over 6 '
            "sec. A new rupture adds to what is left of the last. A flare on a ruptured enemy deals the rupture's "
            'next second of damage at once.',
            'A collision on your Flame Shock target also deals 45% of your Fire spell power as Fire damage to every '
            'enemy the collision strikes.',
            '2 sec after a collision, an aftershock hits up to 5 enemies within 8 yards of its target for 30% of the '
            "collision's damage.",
            'Sunlight and Moonlight last 22 sec instead of 18. Each full second Sunlight was on an enemy adds 5% to '
            'the collision on it, up to 25%.',
            "The collision leaves Moonlight for 6 sec on the nearby enemies it hits that carry no mark. Your flare's "
            'hit on a nearby enemy with Moonlight deals 80% more and uses up that Moonlight.',
            'Each flare makes your next Wrath or Starfire within 5 sec cast 40% faster.',
            "Lightning Bolt's flare deals 100% of a normal flare instead of 75%, and leaves Sunlight.",
            'A collision on your Moonfire target spreads that Moonfire, with the time it has left, to every nearby '
            'enemy the collision hits that does not have it.',
            'The flare deals 80% more: 72% of your Nature spell power.',
            'Each flare makes your next Starfire within 5 sec cast 50% faster and cost 20% less mana.',
            'Each flare leaves a field for 4 sec: each second, up to 5 enemies within 6 yards of it take 12% of your '
            'Arcane spell power. Up to 4 fields can be out at once.',
            'Flares on your Insect Swarm target deal 40% more and spread that Insect Swarm, with the time it has '
            'left, to up to 4 enemies within 8 yards that lack it.',
            'Every third flare also sets off a collision on its target (nearby hits included), without using up or '
            'leaving Sunlight or Moonlight.',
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
        'core': "**Barkskin** in Bear Form raises **Ursoc's Guard** for **16 sec**, absorbing **48%** of your maximum "
                'health. **Maul** releases the **impact**: **75%** of your attack power plus everything the guard has '
                'absorbed, on up to **3** enemies in front of you. The guard stays up.',
        'slots': ['Impact', 'Guard', 'Resolve'],
        'asks': ['What the impact does', 'How the guard grows and protects', 'What the impact gives back'],
        'texts': [
            'The impact deals 30% more damage.',
            'The impact hits up to 6 enemies instead of 3.',
            'Maul no longer releases the impact. It comes on its own when the guard is used up or runs out, deals 25% '
            'more, and counts everything the guard absorbed.',
            'If your Earth Shield heals you during the guard, the impact deals 20% more. No extra Earth Shield charge '
            'is used.',
            'Thunder Clap during the guard makes the impact also deal 20% of your attack power as Nature damage to '
            'each enemy it hits.',
            'Swipe adds its 9% of your maximum health to the guard up to 3 times per guard instead of once.',
            'The guard absorbs 20% more when raised: 57.6% of your maximum health.',
            "An enemy with Mangle's mark deals you 11% less damage instead of 5%.",
            "The impact makes each enemy it hits that has your Mangle bleed for 30% of the impact's damage over 6 "
            'sec.',
            'Earth Shock during the guard adds 12% of your maximum health to it, once per guard.',
            'The impact causes 50% more threat.',
            'The impact heals you for 30% of the damage the impact deals, up to 9% of your maximum health.',
            'After the impact, your next Maul within 6 sec deals 20% more damage.',
            'An impact while your Regrowth is on you heals you for 180% of your Nature spell power, up to 18% of your '
            'maximum health.',
            'Barkskin in Bear Form while your Rejuvenation is on you also shields you for 18% of your maximum health '
            'for 4 sec.',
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
                'Fire** becomes **Broadside**. Every **third** Sabre Slash readies **Opening Shot**, which lets you '
                'fire Pistol Shot: **110%** of your attack power and a combo point. **Broadside** spends combo points '
                'on **three** exploding blasts.',
        'slots': ['Pistol', 'Powder', 'Footwork'],
        'asks': ['How Pistol Shot fires', 'What boosts your shots and slashes', 'What Pistol Shot gives you'],
        'texts': [
            'Pistol Shot deals 40% more damage.',
            'Pistol Shot fires twice, 0.25 sec apart, each for 65% of its damage; it still grants only 1 combo point.',
            'Pistol Shot spreads in a cone: up to 3 other enemies in front of you, as far as 10 yards past its '
            'target, take half its damage.',
            "Fire Blast's powder explosion deals 35% more and hits up to 5 enemies instead of 3.",
            'Pistol Shot while your Lightning Shield is up also deals 25% of your Nature spell power as Nature damage '
            'to its target.',
            'The Sabre Slash after a Pistol Shot deals 30% more instead of 15%.',
            'Eviscerate while Opening Shot is ready makes your next Pistol Shot deal 15% more per combo point instead '
            'of 10% (up to 75%).',
            'A Fire Blast hit loads 2 powder explosions instead of 1, and they wait 16 sec instead of 8: each of your '
            'next 2 Pistol Shots explodes.',
            "Pistol Shot on your Hunter's Mark target makes your next Sabre Slash within 6 sec deal 25% more damage.",
            'Pistol Shot on an enemy with your Frost Fever bursts for 20% of your attack power as Frost damage on up '
            'to 3 enemies within 6 yards of it. Once every 8 sec.',
            'Every second Sabre Slash that hits readies Opening Shot, instead of every third.',
            'Pistol Shot makes you move 25% faster for 4 sec.',
            'Pistol Shot gives back its 10 Energy, once every 6 sec.',
            'Pistol Shot while your Renew is on you heals you for 90% of your Holy spell power. Once every 10 sec.',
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
        'core': '**Stormbringer**: your swings can reset **Stormstrike** (**20%**). **Molten Charge**: Stormstrike '
                'makes your next **Lava Lash** deal **40%** more, and **Flame Shock** can reset Lava Lash. '
                '**Eruption**: Lava Lash on an enemy you Stormstruck hits enemies near it for **55%** of your attack '
                'power. Your melee abilities also strike with **Lightning Shield**.',
        'slots': ['Stormstrike', 'Lava Lash', 'Storm'],
        'asks': ['What Stormstrike does', 'What Lava Lash does', 'What the resets and strikes give you'],
        'texts': [
            'Stormstrike becomes Thunderbomb: you throw a bomb at an enemy up to 20 yards away that bursts 1 sec '
            'later for 65% of your weapon damage as Nature damage to up to 10 enemies within 8 yards. Each enemy hit '
            'counts as hit by Stormstrike, and Stormbringer resets it.',
            'Stormstrike uses up to 3 of your Lightning Shield charges, never the last one, each striking its target '
            'with a discharge.',
            'Stormstrike deals 100% more damage when no other enemy is within 8 yards of its target.',
            'Stormstrike strikes its target twice more, 1 sec apart, each for 40% of its damage as Nature damage.',
            "Stormbringer's chance is 45% instead of 20%.",
            'Lava Lash becomes Magma Breaker: 35% of your weapon damage as Fire damage to up to 8 enemies in a '
            '10-yard cone in front of you, and your Flame Shock on any of them spreads to all of them.',
            'Lava Lash spreads your Flame Shock from its target to up to 4 enemies within 8 yards that lack it.',
            'Lava Lash burns its target for 40% of your attack power as Fire damage over 6 sec, and each other enemy '
            'its Eruption hits for a quarter of that. A new burn adds to what is left of the last.',
            "Flame Shock finishes Lava Lash's cooldown 60% of the time instead of 25%, and a Lava Lash reset this way "
            'deals 60% more.',
            "Lava Lash deals your last Stormstrike's damage again as Fire damage to its target, and 40% of that to "
            'each other enemy its Eruption hits.',
            'Stormstrike and Lava Lash raise a storm around you for 16 sec: every 2 sec it deals 8% of your attack '
            'power as Nature damage to up to 5 enemies within 8 yards.',
            'Each time you follow Stormstrike with Lava Lash, or Lava Lash with Stormstrike, you gain a stack of '
            'Tempo for 10 sec: 4% more damage each, up to 5 stacks.',
            'Each time Stormbringer or Flame Shock resets Stormstrike or Lava Lash, your melee attack speed rises by '
            '40% for 6 sec.',
            'Each time Stormbringer or Flame Shock resets Stormstrike or Lava Lash, you gain 3 stacks of Maelstrom '
            'Weapon.',
            'Each discharge also strikes up to 3 other enemies within 8 yards of its target for half its damage.',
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
        'core': '**Fire Blast** works in Cat Form: on your **Rake** or **Rip** victim it ignites **Cinder Wound**, '
                '**70%** of your attack power plus **100%** of your spell power as Fire over **6 sec**. **Shred** and '
                '**Ferocious Bite** feed it. **Flame Shock** turns your next **Claw** into **Blazing Strike** or your '
                'next **Swipe** into **Fiery Explosion**.',
        'slots': ['Ignition', 'Claws', 'Instinct'],
        'asks': ['What the wound or Blazing Strike adds', 'How the fire spreads and bites', 'What the fire gives back'],
        'texts': [
            'Cinder Wound deals 30% more damage.',
            'Blazing Strike hits up to 2 other enemies within 5 yards for half its damage, instead of one for its '
            'full damage. With no other enemy that close, its target takes 25% more.',
            'Cinder Wound deals 15% more damage.',
            'Blazing Strike on your Flame Shock target deals 25% more, as extra Fire damage.',
            'Fire Blast on your Frost Fever target also deals 20% of your attack power as Frost damage, once every 6 '
            'sec.',
            'Fire Blast makes you move 20% faster for 4 sec, and your next Shred within 6 sec gives you 10 Energy '
            'back.',
            "Ferocious Bite on your Cinder Wound also deals the wound's next 2-sec hit at once. The wound loses that "
            'hit, so it deals the same damage, sooner.',
            'Fire Blast on your Flame Shock target copies its Cinder Wound to up to 3 enemies instead of 1.',
            'Pyroblast works in Cat Form. Pyroblast on your Cinder Wound target bursts for 40% of your spell power as '
            'Fire damage, once every 8 sec.',
            'Swipe with an enemy that has your Cinder Wound within 8 yards copies half of what is left of it to one '
            'more enemy within 8 yards of that one, once every 8 sec.',
            'Igniting a Cinder Wound gives you 10 Energy, once every 8 sec.',
            'Blazing Strike deals 40% more damage to its target, as extra Fire damage.',
            'When a Cinder Wound runs out on a living enemy, it deals 20% of your attack power as Fire damage to it.',
            'Fire Blast on a bleeding enemy while your Rejuvenation is on you heals you for 6% of your maximum '
            'health, once every 10 sec.',
            'Rake on your Cinder Wound target makes your next Blazing Strike within 6 sec deal 30% more damage, as '
            'extra Fire damage.',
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
        'core': '**Icy Touch**, in Cat Form too, lays **Frozen Prey** on an enemy for 16 sec; your next **Shred** or '
                '**Mangle** on it shatters it for **200%** of your attack power as Frost. With your **Rake** there, '
                'the shatter leaves **Frozen Wound**. **Frostbolt** makes the shatter **15%** stronger; **Frost '
                'Shock** turns your next **Claw** into **Frostfang Strike**.',
        'slots': ['Shatter', 'Hunt', 'Instinct'],
        'asks': ['What makes the shatter hit harder', 'What else feeds the hunt', 'What the shatter gives you'],
        'texts': [
            'The shatter deals 15% more damage.',
            'The shatter deals 45% more to an enemy below 35% health.',
            'The shatter also hits up to 3 other enemies within 8 yards of its target for 40% of its damage.',
            'A shatter while your Lightning Shield is on you also deals 20% of your spell power as Nature damage.',
            'Flame Shock works in Cat Form. A shatter on your Flame Shock target also deals 20% of your spell power '
            'as Fire damage.',
            'Frozen Wound deals 100% more damage: 50% of your attack power over 6 sec.',
            'Ferocious Bite on your Frozen Wound also deals 20% of your attack power as Frost damage for each combo '
            'point.',
            'Frostbolt works in Cat Form, and a Frostbolt on your Frozen Prey makes the shatter deal 20% more instead '
            'of 15%.',
            "A shatter on your Hunter's Mark target also hits one other enemy within 8 yards for half its damage.",
            'Moonfire works in Cat Form. A shatter on your Moonfire target makes that Moonfire last 2 sec longer, up '
            'to 6 sec more for each cast.',
            'Frost Shock also readies your next Swipe (whichever of Claw or Swipe comes first): it becomes Glacial '
            'Burst, 100% of your attack power as Frost damage to up to 8 enemies within 8 yards, each slowed by 50% '
            'for 4 sec. It does not shatter Frozen Prey.',
            'Shattering Frozen Prey gives you 8 Energy, once every 9 sec.',
            'Shattering slows the enemy by 30% for 3 sec, and your next Shred within 10 sec deals 30% more damage.',
            'Shattering while your Rejuvenation is on you heals you for 6% of your maximum health, once every 10 sec.',
            'Frostbolt works in Cat Form. Shattering a Frozen Prey your Frostbolt hit makes your next Shred within 6 '
            'sec cost 5 less Energy.',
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
        'core': '**Crimson Communion** (Blood Boil) links up to **5** enemies to you for 10 sec; **22.5%** of the '
                'damage you deal them heals you. **Blood Strike** on a linked enemy adds **Crimson Strike** and a '
                '**Communion Pulse** to the other links. **Death Strike** becomes **Sanguine Recall**: Shadow damage '
                'to every link and an absorb.',
        'slots': ['Communion', 'Reclamation', 'Recall'],
        'asks': ['How your links hold', 'What your strikes on links add', 'What Sanguine Recall gives'],
        'texts': [
            'Your selected enemy deals you 5% less damage while it is linked and within 20 yards of you.',
            "Crimson Communion links up to 8 enemies instead of 5, and the rune's own damage to linked enemies is 12% "
            'higher.',
            'Links last 15 sec instead of 10 and reach 30 yards instead of 20, and Crimson Strike deals 80% of your '
            'attack power instead of 55%.',
            'Crimson Communion also puts your Corruption on one enemy it links (your selected enemy first), once '
            'every 18 sec.',
            'Mangle (Bear) on a linked enemy also deals Crimson Strike and sends a Communion Pulse, as Blood Strike '
            'does (sharing its once every 2 sec).',
            'Blood Reclamation heals you for 27% of the damage instead of 22.5%.',
            'Blood Strike on a linked enemy also deals 35% of your attack power as Shadow damage to it over 4 sec. A '
            'new one adds what the last had left, up to twice a fresh one.',
            'Enemies hit by your Communion Pulse deal you 8% less magic damage for 4 sec.',
            'When Blood Strike on a linked enemy sends a Communion Pulse, that enemy also takes 25% of your attack '
            'power as Physical damage if it has your Rend.',
            'When Blood Strike on a linked enemy sends a Communion Pulse while your Earth Shield is on you, you get '
            'an absorb of 3% of your maximum health for 4 sec, once every 6 sec.',
            "Sanguine Recall's absorb starts at 15% of your maximum health instead of 9%, up to 21% instead of 15%.",
            "Sanguine Recall's cooldown is 14 sec instead of 18.",
            'Sanguine Recall deals 45% of your attack power to each link instead of 30%, and heals you for 6% of your '
            'maximum health.',
            "Death Coil on a linked enemy takes 2 sec off Sanguine Recall's cooldown, once every 8 sec.",
            'Your Holy Shock healing you while you have a linked enemy gives you an absorb of 6% of your maximum '
            'health for 4 sec, once every 10 sec.',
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
        'core': '**Stoneskin Totem** becomes the **Worldheart Totem**, which follows you; with a shield equipped it '
                'gives you **Worldguard**, **8%** less damage taken. Your **Shocks** command it: **Earth** absorbs, '
                '**Flame** burns, **Frost** holds the pack for **12 sec**. **Stormstrike** repeats the last command '
                'at **60%**; **Lava Lash** lays a magma line to it.',
        'slots': ['Shockcraft', 'Worldheart', 'Enhancement'],
        'asks': ['Which command grows stronger', 'What the totem gives you', 'What your strikes add'],
        'texts': [
            "Earth Shock's absorb is 15% of your maximum health instead of 9% (9% from a repeat).",
            "Flame Shock's command deals 60% of your attack power instead of 40% and heals you for 6% of your maximum "
            'health plus 1.5% for each enemy it hits. A repeat gives 60% of that.',
            'The Frost hold makes enemies deal you 9% less instead of 6% (plus 1% for each enemy held) and slows them '
            'by 45% instead of 35%. A repeat gives 60% of that.',
            "Blood Strike within 6 sec of Earth Shock's command gives you an absorb of 6% of your maximum health for "
            '4 sec, once for each command.',
            'Judgment repeats your last command (if given within 10 sec) at half strength, once every 8 sec.',
            'Worldguard reduces damage taken by 11% instead of 8%. It still needs a shield equipped.',
            "Your commands reach 12 yards from the totem, Flame Shock's hits up to 8 enemies, and the Frost hold "
            'grows by 1.6% for each enemy held instead of 1% (9.6% at most).',
            "Place Worldheart's cooldown is 5 sec instead of 8, and placing the totem makes you move 25% faster for 3 "
            'sec; meanwhile enemies in your Frost hold deal you 10% less.',
            'Standing in your Consecration while Worldguard is up gives you an absorb of 6% of your maximum health '
            'for 4 sec, once every 8 sec.',
            "Your Earth Shield healing you while Worldguard is up makes your next Shock's command within 6 sec 20% "
            'stronger, once every 8 sec.',
            'Lava Lash also repeats your last command at 60% strength, and repeats from Stormstrike and Lava Lash can '
            'come once every 4 sec instead of 6.',
            "Magma Lash's line deals 30% of your attack power each second instead of 20% and is 5 yards wide instead "
            'of 3.',
            'Lava Lash heals you for 4.5% of your maximum health, once every 4 sec.',
            'Thunder Clap repeats your last command (if given within 10 sec) at half strength, once every 8 sec.',
            'Death Coil while Worldguard is up heals you for 90% of your spell power (at most 6% of your maximum '
            'health), once every 8 sec.',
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
        'core': '**Bind: Voidwalker** wears your Voidwalker as **Covenant Armor**: **50%** more armor, **15%** more '
                'health, **200%** more threat, and armor past the cap still cuts physical damage. **Searing Pain** '
                'becomes **Covenant Lash**, **Drain Life** becomes **Soul Siphon** (its target deals you **16%** '
                'less), **Shadow Ward** becomes **Dark Intercession**.',
        'slots': ['Covenant Armor', 'Siphon', 'Intercession'],
        'asks': ['What the armor gives', 'What Soul Siphon draws', 'What Dark Intercession gives'],
        'texts': [
            'Armor past the cap counts for more: 1.6% less physical damage for each 1,000 instead of 0.8% (18% at '
            'most instead of 10%).',
            'While bound, you take 18% less magic damage.',
            'Covenant Lash gives you back 1% of your base mana and heals you for 1.5% of your maximum health, once '
            'every 2 sec.',
            'While bound, Blood Strike gives you an absorb of 6% of your maximum health for 4 sec, once every 8 sec.',
            'While bound, your own Earth Shield healing you also gives you an absorb of 3% of your maximum health for '
            '4 sec, once every 8 sec.',
            'Soul Siphon heals you for 6.75% of your maximum health each second instead of 3.75%.',
            'Each second of Soul Siphon also gives you an absorb of 3% of your maximum health for 3 sec, added to '
            'what is left of it, up to 9%.',
            'Soul Siphon no longer slows you and reaches 30 yards instead of 20, and its target deals you 20% less '
            'instead of 16%.',
            'Soul Siphon on your Corruption target deals 15% more, heals 1.5% more each second, and makes that '
            'Corruption last 1 sec longer each second (up to 6 sec more).',
            'Soul Siphon on your Frost Fever target also deals 10% of your spell power as Frost damage and heals '
            '0.75% more each second.',
            'Dark Intercession reduces damage taken by 22% instead of 15%.',
            'During Dark Intercession, Covenant Lash hits up to 7 other enemies for 75% of its damage, instead of 4 '
            'for 50%.',
            "Dark Intercession's cooldown is 24 sec instead of 30, and it heals you for 6% of your maximum health.",
            'While bound, Judgment during Dark Intercession lashes its target for 25% of your spell power as '
            'Shadowflame damage, with extra threat, once every 6 sec.',
            "While bound, Blood Boil takes 2 sec off Dark Intercession's cooldown and gives you an absorb of 3% of "
            'your maximum health for 4 sec, once every 8 sec.',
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
        'core': '**Shadow Bolt** on your **Corruption** target opens a **Hungering Rift** on it for **6 sec** (**3** '
                'at most). Every **2 sec** a Rift lashes its enemy for **25%** of your spell power and your other '
                'Corruption targets within 8 yards for 30% of that. **Seed of Corruption** opens Rifts and spreads '
                'Corruption.',
        'slots': ['Maw', 'Anchor', 'Appetite'],
        'asks': ['What makes the lashes bite harder',
                 'How long and where a Rift holds',
                 'What the lashes leave behind'],
        'texts': [
            'Lashes deal 60% more to their host.',
            "Lashes hit your other Corruption targets within 12 yards instead of 8, for 50% of the host's damage "
            'instead of 30%.',
            'Seed of Corruption exploding on an enemy that already hosts your Rift makes that Rift lash at once, as '
            'an extra lash; its 2 sec rhythm goes on.',
            'Each enemy a lash hits that carries your Immolate also takes 20% of your Fire spell power as Fire '
            'damage.',
            'Lashes deal 60% more to a host carrying your Haunt and make that Haunt last 1 sec longer (up to 4 sec '
            'more for each Haunt).',
            'Rifts last 8 sec instead of 6, so each lashes 4 times.',
            'A Rift stays where it opened and lashes its host only while the host is within 20 yards of that spot. '
            'Each lash in a row deals 15% more than the last (45% more at most).',
            'Up to 4 Rifts can be open at once instead of 3.',
            'Lashes deal 30% more to enemies carrying your Shadow Word: Pain.',
            'A new Rift that Seed of Corruption opens lashes at once.',
            'Each lash also deals 50% of its damage again as Shadow damage over 6 sec to every enemy it hits.',
            'Every third lash of a Rift erupts for 27% of your spell power on up to 5 enemies within 8 yards of its '
            'host. If the host dies before then, it erupts for half.',
            'Each lash makes its Rift last 1 sec longer (up to 4 sec more for each Rift). When the host dies, the '
            'Rift moves to another of your Corruption targets within 15 yards.',
            'Every third lash of a Rift also deals 60% of your spell power as Shadow damage to each enemy it hits '
            'that carries your Curse of Agony.',
            'When a Rift closes because it runs out or a new one replaces it, it collapses for 27% of your spell '
            'power on its host and on every Corruption target within 8 yards.',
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
        'core': '**Howling Blast** marks up to **5** enemies with **Northwind**: a gale hits each for **7%** of your '
                'attack power every second. **Obliterate**, **Frost Strike** and **Icy Touch** on a marked enemy '
                'build **Gale Force** (**8%** more each, 5 at most). At **5**, **Obliterate** unleashes the **Howling '
                'Storm**: **100%** of your attack power to every marked enemy.',
        'slots': ['Gale', 'Wind', 'Winter'],
        'asks': ['What makes the gale and storm hit harder',
                 'What builds Gale Force or adds damage',
                 'What the storm leaves behind'],
        'texts': [
            'The gale deals 25% more damage.',
            'Obliterate on a marked enemy also deals 40% of your attack power as Frost damage to it, and half that to '
            'up to 2 enemies in a line behind it.',
            'Obliterate and Frost Strike give 2 stacks of Gale Force instead of 1.',
            'The Howling Storm deals 60% more damage.',
            'Each second, the gale also hits one other enemy within 5 yards of each marked enemy for 30% of the '
            "gale's damage to it.",
            'Icy Touch on a marked enemy gives 4 stacks of Gale Force instead of 2.',
            'The frozen ground from Chains of Ice deals 50% more damage and slows its enemies by 25%.',
            "Frost Strike's extra Frost damage on a marked enemy is 24% of your attack power instead of 12%.",
            'Horn of Winter deals 30% of your attack power as Frost damage to every marked enemy and gives you 2 '
            'stacks of Gale Force.',
            'The gale deals 40% more damage to enemies standing in your Death and Decay.',
            'The Howling Storm makes you move 10% faster for 5 sec, and your next Frost Strike within 6 sec deals 50% '
            'more damage.',
            'The Howling Storm also deals 30% of its damage again to each enemy as Frost damage over 6 sec.',
            'After the Howling Storm you keep 1 stack of Gale Force instead of none.',
            'After the Howling Storm, your next Death Strike within 6 sec heals 30% more.',
            'The gale deals 50% more damage to enemies carrying your Frost Fever.',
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
        'core': '**Steady Shot** and **Arcane Shot** build **Aim** (5 at most). **Aimed Shot** becomes **Trueshot**: '
                'a **1.5 sec** cast standing still that uses all your Aim, adding **25%** of your ranged attack power '
                'for each, and pierces up to **4** enemies behind its target for **20%**.',
        'slots': ['Shot', 'Mark', 'Recovery'],
        'asks': ['What the shot hits besides its target',
                 'What makes the shot hit harder',
                 'What comes with or after the shot'],
        'texts': [
            "Trueshot's pierce deals 40% of its damage instead of 20%.",
            'Trueshot always pierces the wider line, as after Multi-Shot, hits up to 6 enemies behind its target '
            'instead of 4, and the pierced take 50% more.',
            "Trueshot on your Hunter's Mark target also bounces to up to 2 other enemies within 8 yards of it for 30% "
            'of its damage.',
            'Multi-Shot gives 2 Aim for each enemy it hits besides your target (4 at most), and you can hold up to 7 '
            'Aim instead of 5.',
            "Silencing Shot's extra Arcane damage also hits every enemy Trueshot pierces, for 75% of your ranged "
            'attack power each.',
            'Trueshot deals 25% more to its target.',
            'Exposed Target lasts for your next 2 Arcane Shots or Chimera Shots on that enemy, and each deals 60% '
            'more instead of 20%.',
            "Silencing Shot's extra Arcane damage is 110% of your ranged attack power instead of 30%.",
            'Trueshot on your Serpent Sting target also deals 40% of your ranged attack power as Nature damage.',
            'Trueshot takes 2.5 sec to cast instead of 1.5, but each Aim adds 45% of your ranged attack power instead '
            'of 25%.',
            'Trueshot has 6% more critical strike chance for each Aim it uses (30% at 5).',
            'Trueshot deals 50% more to an enemy below 35% health.',
            'After Trueshot, your next Arcane Shot within 6 sec deals 35% more and gives 2 more Aim.',
            'After Trueshot, your next 2 Steady Shots within 15 sec cast 50% faster, and each takes 2 sec off '
            "Trueshot's cooldown instead of 1.",
            'Trueshot makes Arcane Shot ready to use again at once, and Arcane Shot gives 2 Aim instead of 1.',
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
        'core': '**Holy Shock**, **Power Word: Shield** and **Renew** place an **Echo** on their target (**4** at '
                'most). Your next **Holy Light**, **Flash of Light**, **Flash Heal** or **Greater Heal** releases '
                'them all: each Echoed ally healed for **45%** of it. Each release gives a **Benediction**; at **5**, '
                'the next heal sets off a **Crimson Burst** on up to 5 allies.',
        'slots': ['Echo', 'Bloom', 'Benediction'],
        'asks': ['How you place Echoes', 'What your released Echoes do', 'What your 5th Benediction does'],
        'texts': [
            'Binding Heal or Divine Favor becomes Verdant Embrace (12 sec cooldown): leap to an ally, heal them for '
            '350% of your spell power, and place an Echo on them.',
            'Released Echoes heal for 60% of the releasing heal instead of 45%.',
            'Renew (or Reversion) also plants a Bloom on its ally for as long as it lasts. Your next Holy Light, '
            'Flash of Light, Flash Heal or Greater Heal on that ally opens it: the most injured other ally within 10 '
            'yards is healed for 100% of your spell power.',
            "Holy Shock also places an Echo on your Beacon of Light's ally.",
            'Each ally your Prayer of Mending lands on gets an Echo.',
            'Renew becomes Reversion: it heals an ally for 25% of your spell power every 2 sec for 12 sec, twice as '
            'often while they are below half health. It places an Echo, as Renew does.',
            'When you release your Echoes, one of them heals but stays in place to be released again, once every 8 '
            'sec.',
            "An Echo on your Beacon of Light's ally heals for 90% of the releasing heal instead of 45%.",
            'Each released Echo also heals its ally for another 20% of its heal over 4 sec.',
            'Circle of Healing places an Echo on up to 2 of the allies it heals.',
            'Prayer of Healing becomes Dream Breath: a 2 sec cast that heals up to 5 other allies in a 15 yard cone '
            'in front of you for 80% of your spell power, plus 30% of that over 6 sec. With 5 Benediction it uses '
            'them up, heals 4.5 times as much, and places an Echo on everyone it heals.',
            'Greater Heal or Holy Light becomes Spiritbloom: a 2.5 sec cast that heals an ally for 200% of your spell '
            'power and the 3 most injured allies within 15 yards for half that. It counts as the heal it replaces. '
            'With 5 Benediction, the 3 others get the full heal and the Crimson Burst still goes off.',
            'Reaching 5 Benediction sends a bubble drifting 20 yards ahead of you over 6 sec: each ally it touches '
            'gets an absorb of 20% of your spell power, and the first one gets an Echo.',
            'Reaching 5 Benediction makes your next 2 Holy Light, Flash of Light, Flash Heal or Greater Heal within '
            '10 sec instant.',
            'The Crimson Burst heals 25% more and removes one harmful magic effect or disease from each ally it '
            'heals.',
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
        'core': '**Rejuvenation** stacks up to **3** times on one ally: each extra one heals for half again as much '
                'as your Rejuvenation. Cast on an ally at **90%** health or more, or on a full stack, it also '
                '**seeks** the most injured ally nearby. **Swiftmend** heals **20%** more for each extra '
                'Rejuvenation, and **Wild Growth** adds stacks.',
        'slots': ['Grove', 'Seeking', 'Bloom'],
        'asks': ['How deep the stack grows', 'What else grows or keeps your stacks', 'What a full stack gives'],
        'texts': [
            'Your extra Rejuvenations heal 20% more.',
            'Rejuvenation stacks up to 4 times instead of 3 (a Fourth Rejuvenation).',
            'Your own Rejuvenation heals 25% more for each extra Rejuvenation on its ally.',
            'Nourish heals 8% more for each of your Rejuvenations on its target, and on a full stack it renews them '
            'all, your own too.',
            'Extra Rejuvenations you add to an ally with your Thorns heal 25% more.',
            'Wild Growth adds a stack to up to 4 allies instead of 2.',
            'Your Rejuvenations, your own and the extra ones, last 18 sec instead of 15.',
            'When your Lifebloom blooms, it renews a full stack on its ally (your own Rejuvenation too), or else adds '
            'a stack, or puts your Rejuvenation on them if they have none.',
            'Tranquility adds a stack to each ally it heals who has your Rejuvenation, once every 8 sec for each '
            'ally.',
            'Swiftmend on a full stack does not use up your own Rejuvenation there.',
            'Swiftmend heals 40% more for each extra Rejuvenation instead of 20%.',
            'Swiftmend on a full stack also heals up to 4 injured allies within 10 yards for 50% of its heal.',
            "When you fill an ally's stack or renew a full one, they get an absorb of 60% of your spell power for 6 "
            'sec, once every 12 sec for each ally.',
            'Wild Growth heals 15% more on an ally for each of your Rejuvenations on them.',
            'Innervate on an ally with your Rejuvenation fills their stack at once.',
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
        'core': '**Shield Block** raises an **Iron Bulwark** for **14 sec** that absorbs up to **60%** of your '
                'maximum health; each attack you block in it heals you. Your first **Shield Slam** in it releases the '
                '**Iron impact**: 20% of the slam plus all the bulwark absorbed, to every enemy within **8 yards**, '
                'healing you **10.5%** of your maximum health for each enemy hit.',
        'slots': ['Impact', 'Empowerment', 'Hold'],
        'asks': ['How the impact strikes', 'What makes the impact stronger', 'What the bulwark gives you'],
        'texts': [
            'The Iron impact deals 30% more damage.',
            'The Iron impact deals 30% more damage to every enemy it hits other than its first target.',
            'The Iron impact is released when the bulwark ends (time runs out or its shield breaks) instead of on '
            'Shield Slam, for 25% more. Shield Slam in the bulwark still adds 20% of its damage.',
            'Shockwave in the bulwark releases the Iron impact once more, at 60% of its damage and 25% of its healing '
            '(once per bulwark).',
            'Concussion Blow in the bulwark makes the Iron impact also deal 25% of your attack power to its first '
            'target.',
            'Revenge makes the Iron impact 40% stronger instead of 20%.',
            'After Thunder Clap, the Iron impact reaches 12 yards instead of 10.',
            'Devastate makes the Iron impact 30% stronger instead of 15%.',
            'Devastate in the bulwark also makes your next Revenge deal 20% more damage.',
            "Enemies the Iron impact hits that carry your Rend also bleed for 30% of the impact's damage over 6 sec.",
            'The Iron Bulwark absorbs 20% more (up to 72% of your maximum health).',
            'Shield Slam gives you 20% movement speed and a shield that absorbs 3.6% of your maximum health, both for '
            '4 sec.',
            'The Iron impact causes 60% more threat, and the enemies it hits deal you 4% less damage for 6 sec.',
            'Revenge in the bulwark heals you for 1.5% of your maximum health for each enemy within 8 yards of you '
            '(12% at most).',
            'The Iron impact also heals you for 6% of your maximum health (15% while Shield Wall is on you), once '
            'every 10 sec.',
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
        'core': '**Mortal Strike** or **Bloodthirst** opens an 8 sec **Tempo**. In it, each different melee ability '
                'adds a **Beat** (up to **4**, **5%** Physical damage each); repeating one loses a Beat. At 4 Beats, '
                'your next Mortal Strike or Bloodthirst is a **Crescendo**: **150%** more damage, and a **Crescendo '
                'Wave** hits up to 5 enemies for **57%** of your attack power per Beat.',
        'slots': ['Rhythm', 'Crescendo', 'Cadence'],
        'asks': ['How you gain Beats', 'What the Crescendo does', 'What you get between Crescendos'],
        'texts': [
            'The Tempo lasts 10 sec instead of 8.',
            'Using the same ability twice in a row adds a Beat instead of losing one.',
            'You hold up to 5 Beats, and the Crescendo needs all 5. It deals 190% more instead of 150%, and its Wave '
            'deals 285% of your attack power.',
            'Rend adds 2 Beats instead of 1, and your Rend deals 20% more damage while a Tempo is open.',
            'While Sweeping Strikes is on you, each Beat you gain also strikes another enemy within 8 yards of your '
            'target for 40% of your weapon damage.',
            'The Crescendo Wave hits up to 8 other enemies instead of 4, and deals 20% more to them.',
            'The Crescendo also makes its target bleed for 60% of its damage over 6 sec.',
            'After a Crescendo, your next Execute within 5 sec can be used at any health, costs no Rage and deals 80% '
            'more.',
            'Bladestorm at full Beats spends them: while it spins, each spin deals 25% more and sends out a Crescendo '
            'Wave at 40% strength.',
            'A Crescendo lets you use Overpower for 5 sec, as if your target had dodged.',
            'A Crescendo gives you 20 Rage.',
            'A Crescendo heals you for 3% of your maximum health.',
            'The new Tempo after a Crescendo starts with 1 Beat, once every 15 sec.',
            'While Death Wish is on you, each Beat gives 6% instead of 5%. Each Crescendo takes 15 sec off Death '
            "Wish's cooldown.",
            'A Crescendo lets you use Victory Rush for 10 sec. Victory Rush adds a Beat like your other abilities.',
        ],
        'abilities': ['Longer', 'Forgiving', 'Five', 'Rend', 'Sweeping Strikes', 'Eight', 'Bleed', 'Execute',
                      'Bladestorm', 'Overpower', 'Rage', 'Heal', 'One left', 'Death Wish', 'Victory Rush'],
        'icons': [],
    },
    56: {
        'core': 'Every 3rd hit of your **Frost Fever** or **Blood Plague**, and **Scourge Strike** on a diseased '
                'enemy, raises a **Festering Husk**: a ghoul that attacks that enemy for 15 sec. Up to **3** at once. '
                '**Death Coil** bursts every Husk near its target, each hitting harder for every Husk bursting with '
                'it (**93%** of your attack power each at 3), and gives a rune back at 3.',
        'slots': ['Rot', 'Burst', 'Plague'],
        'asks': ['How your Husks rise and fight', 'How the Husks burst', 'What the bursts leave behind'],
        'texts': [
            'Bursting Husks deal 40% more damage.',
            'You can have up to 5 Husks at once instead of 3. Blood Strike on an enemy with your Frost Fever or Blood '
            'Plague also raises one, once every 30 sec.',
            'Husks stay 20 sec instead of 15, and their attacks deal 15% more.',
            'Husks deal 25% more to the enemy your ghoul is attacking, and each Husk raised takes 10 sec off Raise '
            "Dead's cooldown.",
            'While Bone Shield is up, raising a Husk restores one of its charges (up to 3 every 20 sec), and your '
            'Husks deal 35% more.',
            'Each bursting Husk has a 20% chance to raise a new Husk beside its enemy.',
            'A Husk standing in your Death and Decay bursts for 250% more instead of 50%.',
            'Pestilence bursts Husks at 130% strength instead of 70%.',
            'Corpse Explosion, while one of your Husks is within 30 yards of you, bursts every Husk you have at 130% '
            'strength. No corpse needed.',
            "Enemies a burst hits also take 15% of that burst's damage again over 10 sec, as Shadow damage.",
            'Bursts make your Frost Fever and Blood Plague last 2 sec longer on every enemy they hit.',
            'Enemies a burst hits take 15% more Shadow damage from you for 8 sec.',
            'Death Pact sacrifices one of your Husks instead of your ghoul when you have one, healing you for 20% of '
            'your maximum health.',
            "Your Gargoyle's attacks raise a Husk beside their target, once every 8 sec.",
            'Each Husk that bursts while Anti-Magic Shell is on you gives you a 10 sec shield absorbing 2% of your '
            'maximum health (they add up).',
        ],
        'abilities': ['Stronger', 'Five', 'Longer', 'Raise Dead', 'Bone Shield', 'Echo', 'Death and Decay',
                      'Pestilence', 'Corpse Explosion', 'Unholy Blight', 'Diseases', 'Shadow', 'Death Pact',
                      'Summon Gargoyle', 'Anti-Magic Shell'],
        'icons': [],
    },
    57: {
        'core': '**Throw Glaive** buries your glaive in its target (**Anchored**) for 10 sec. **Chaos Strike**, '
                '**Blade Dance** and **Eye Beam** on that enemy add **Charges**, up to **5**. **Recall Glaive** pulls '
                'it back: every enemy on the line takes **120%** of your attack power plus **15%** per Charge as '
                'Shadow damage, the Anchored enemy **50%** more.',
        'slots': ['Anchor', 'Recall', 'Fury'],
        'asks': ['How the glaive gains Charges', 'How the glaive comes back', 'What catching the glaive gives you'],
        'texts': [
            'The glaive stays buried 15 sec instead of 10 and holds up to 7 Charges.',
            'Throw Glaive also buries a second glaive in the enemy it bounces to (the same enemy if none). It shares '
            "the first glaive's Charges, and its recall deals 30% of the first's.",
            'The Anchored enemy takes 4% of your attack power as Shadow damage every second.',
            'During Metamorphosis, Chaos Strike adds 2 Charges instead of 1.',
            'Felblade on the Anchored enemy adds 3 Charges.',
            'The recall hits enemies within 3 yards of its line instead of 1.5.',
            'Enemies the recall hits also bleed for 20% of its damage over 6 sec.',
            'Fel Rush through the Anchored enemy recalls the glaive at full strength instead of 60%.',
            'Chaos Nova within 8 yards of the Anchored enemy adds 3 Charges, then recalls the glaive, stunning every '
            'enemy it hits for 1 sec.',
            'Eye Beam adds a Charge every 0.2 sec instead of every 0.5 sec.',
            'Catching the glaive gives you 5 Rage for each Charge it held.',
            "Catching the glaive with 5 or more Charges takes 4 sec off Throw Glaive's cooldown.",
            'Catching the glaive with 5 or more Charges gives you Blur for 4 sec, and your Chaos Strikes deal 25% '
            'more while it lasts.',
            'Vengeful Retreat recalls the glaive at full strength as you leap away.',
            'Fel Barrage within 8 yards of the Anchored enemy adds a Charge every 0.25 sec.',
        ],
        'abilities': ['Longer', 'Two', 'Burn', 'Metamorphosis', 'Felblade', 'Wider', 'Bleed', 'Fel Rush',
                      'Chaos Nova', 'Eye Beam', 'Rage', 'Throw Glaive', 'Blur', 'Vengeful Retreat', 'Fel Barrage'],
        'icons': [],
    },
    58: {
        'core': '**Rend** marks its target **Condemned**. **Mortal Strike**, **Overpower**, **Slam** and '
                '**Whirlwind** on it carve **Wounds** (up to **5**), each **3%** more Physical damage to it. At 5 '
                'Wounds, **Execute** works at any health and passes the **Sentence**: an axe for **70%** of your '
                'attack power per Wound.',
        'slots': ['Cut', 'Sentence', 'Oath'],
        'asks': ['How you carve Wounds', 'What the Sentence does', 'What the Sentence gives you'],
        'texts': [
            'Each Wound makes your Physical damage to the Condemned 5% higher instead of 3%.',
            'The Condemned holds up to 7 Wounds, and the Sentence needs 7 (5 if it is below 20% health).',
            'Your Rend on the Condemned deals 15% more for each Wound on it.',
            'Slam on the Condemned carves 2 Wounds instead of 1.',
            'Heroic Strike and Cleave on the Condemned carve a Wound and give you back 5 Rage.',
            "The Sentence's axe deals 30% more.",
            'The axe deals 10% more, and also strikes up to 4 other enemies within 8 yards of the Condemned for 25% '
            'of its damage.',
            "The Sentence also makes the Condemned bleed for 15% of the axe's damage over 6 sec.",
            'Each Bladestorm spin that hits the Condemned carves a Wound, and each Sentence takes 30 sec off '
            "Bladestorm's cooldown.",
            'The axe deals 60% more to an enemy below 35% health.',
            'Each Sentence gives you 20 Rage.',
            'Each Sentence heals you for 4% of your maximum health.',
            'After a Sentence, 1 Wound stays on the Condemned.',
            'Berserker Rage carves 2 Wounds into the Condemned, wherever it is, and gives you 10 Rage.',
            'While Death Wish is on you, Mortal Strike carves 3 Wounds instead of 2. Each Sentence takes 10 sec off '
            "Death Wish's cooldown.",
        ],
        'abilities': ['Deeper', 'Seven', 'Rend', 'Slam', 'Heroic Strike', 'Heavier', 'Pack', 'Bleed', 'Bladestorm',
                      'Below 35%', 'Rage', 'Heal', 'One left', 'Berserker Rage', 'Death Wish'],
        'icons': [],
    },
    59: {
        'core': '**Crusader Strike**, **Divine Storm**, **Exorcism** and **Hammer of Wrath** each give **1 Zeal** (up '
                'to **5**). **Judgement** spends it all on the **Verdict**: a hammer of Light for **40%** of your '
                'power plus **45%** per Zeal as Holy damage. Your power is your Holy spell power or half your attack '
                'power, whichever is higher.',
        'slots': ['Zeal', 'Verdict', 'Sentence'],
        'asks': ['How you gain Zeal', 'What makes the Verdict stronger', 'What the Verdict leaves behind'],
        'texts': [
            'Crusader Strike gives 2 Zeal instead of 1.',
            'Exorcism gives 2 Zeal instead of 1, and casts 50% faster.',
            "Every 4th hit of your Seal of Righteousness gives 1 Zeal (the Verdict's own seal strikes do not count).",
            'Divine Storm gives 1 Zeal for each enemy it hits, up to 3 (2 if it hits only one).',
            "Judgement's cooldown is 8 sec instead of 10: more Verdicts, each with less Zeal.",
            'The Verdict deals 25% more.',
            '1.5 sec after the Verdict, a second hammer falls on the same enemy for 30% of its damage.',
            'The Verdict deals 30% more to an enemy standing in your Consecration, and also hits every other enemy in '
            'it for 20% of that damage.',
            "The Verdict finishes Exorcism's cooldown and makes your next Exorcism instant. Exorcism also calls a "
            'lesser Verdict at 50% strength for the Zeal you hold, without spending it.',
            "The Verdict finishes Crusader Strike's cooldown, and your next Crusader Strike within 10 sec also deals "
            '80% of your power as Holy damage.',
            'The Verdict marks its target for 10 sec: your Holy damage to it is 15% higher, the Verdict itself '
            'included.',
            'The Verdict deals 60% more to an enemy below 35% health.',
            "The Verdict's target also burns for 25% of the Verdict's damage over 6 sec.",
            'A Verdict that spends 4 or more Zeal gives you 25% attack and casting speed for 6 sec.',
            "Each Zeal the Verdict spends takes 4 sec off Avenging Wrath's cooldown.",
        ],
        'abilities': ['Crusader Strike', 'Exorcism', 'Seal', 'Divine Storm', 'Judgement', 'Heavier', 'Echo',
                      'Consecration', 'Exorcism', 'Crusader Strike', 'Holy', 'Below 35%', 'Burn', 'Haste',
                      'Avenging Wrath'],
        'icons': [],
    },
    63: {
        'core': 'Each **Windwalker strike** that differs from your last adds a **Dragon Coil** (up to **5**, **2%** '
                'more Windwalker damage each). **Rising Sun Kick** at 5 Coils becomes **Rising Dragon**: it spends '
                'them, and a jade dragon bursts from its target for **75%** of your attack power as Nature damage.',
        'slots': ['Flow', 'Dragon', 'Spirit'],
        'asks': ['How you gain Coils', 'What makes the dragon stronger', 'What the dragon gives you'],
        'texts': [
            'Tiger Palm adds 2 Coils instead of 1.',
            'Blackout Kick right after Tiger Palm adds 2 Coils instead of 1.',
            'Each hit of Fists of Fury also adds a Coil (4 per channel), even when Fists of Fury repeats your last '
            'strike.',
            'Spinning Crane Kick adds 1 more Coil for each combo point it spends beyond 2 (3 more at 5).',
            'Repeating a strike adds a Coil too, and each Coil gives 3% instead of 2%.',
            'The dragon deals 35% more.',
            "A second dragon strikes the same enemy 1 sec later for 35% of the first's damage.",
            'The dragon wraps around its target, dealing 40% of its damage again over 6 sec.',
            'The dragon also breathes on every enemy within 8 yards of its target, the target included, for 25% of '
            'its damage.',
            "Rising Dragon finishes Whirling Dragon Punch's cooldown, and your next Whirling Dragon Punch within 10 "
            'sec deals 50% more.',
            "Each Rising Dragon takes 10 sec off Storm, Earth, and Fire's cooldown.",
            'Rising Dragon restores 40 Energy.',
            "Rising Dragon finishes Blackout Kick's cooldown, and your next 2 Blackout Kicks within 10 sec deal 100% "
            'more.',
            'Rising Dragon gives you 3 combo points.',
            'The dragon deals 60% more to an enemy below 35% health.',
        ],
        'abilities': ['Tiger Palm', 'Blackout Kick', 'Fists of Fury', 'Spinning Crane Kick', 'Repeats', 'Stronger',
                      'Two', 'Coil', 'Breath', 'Whirling Dragon Punch', 'Storm, Earth, and Fire', 'Energy',
                      'Blackout Kick', 'Combo points', 'Below 35%'],
        'icons': [],
    },
    60: {
        'core': "While **Holy Shield** is up, you take **10%** of your party's damage. Damage you take fills your "
                "**Burden**. **Avenger's Shield** releases it: Holy damage to each enemy hit, then an **Aegis Ward** "
                'shield on you worth **150%** of the Burden and on each party member worth **7.5%**.',
        'slots': ['Burden', 'Aegis', 'Vow'],
        'asks': ['How the Burden fills', 'What the Aegis Wards do', 'How you protect your party'],
        'texts': [
            "The Oath moves 15% of your party's damage onto you instead of 10%, and that damage fills the Burden with "
            '125% of its amount.',
            'The Burden gathers 33% of what your target deals you instead of 25%.',
            'Each attack you block while Holy Shield is up adds 0.5% of your maximum health to the Burden.',
            'Each enemy your Consecration damages adds 0.25% of your maximum health to the Burden (1% per second at '
            'most).',
            'Your Judgements add 5% of your maximum health to the Burden.',
            'Aegis Wards last 22 sec instead of 15 and absorb 5% more.',
            "Your own Aegis Ward is 7% larger; your party's are half as large.",
            "Your party's Aegis Wards are twice as large (15% of the Burden each).",
            'Hammer of the Righteous adds 4.5% of your maximum health to every Aegis Ward of yours still holding.',
            "Avenger's Shield also hits 2 more enemies near its target, and its Burden damage is 60% higher.",
            "Hand of Sacrifice's cooldown is 1 min shorter, and the Burden fills 50% faster while it lasts.",
            "Divine Protection's cooldown is 1 min shorter. It gives each party member within 30 yards a 12 sec "
            'shield worth 15% of your maximum health, and the Burden fills three times as fast in it.',
            'Righteous Defense adds 5% instead of 3%, and your target deals you 6% less damage for 6 sec.',
            'Damage the Oath moves onto you is 35% lower; the Burden still gathers the full amount.',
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
        'core': '**Immolate** raises a **Pyre** on its target. **Incinerate** and **Shadow Bolt** on that enemy add '
                '**Cinders** (up to **5**), and the Pyre burns it every 2 sec for **5%** of your Fire spell power per '
                'Cinder. **Conflagrate** collapses it for **50%** of your spell power plus **40%** per Cinder, and '
                '30% of that to up to 4 enemies nearby.',
        'slots': ['Kindling', 'Collapse', 'Ash'],
        'asks': ['How the Pyre gains Cinders', 'What the collapse does', 'What the collapse leaves behind'],
        'texts': [
            "A critical Incinerate or Shadow Bolt on the Pyre's enemy adds 2 Cinders instead of 1.",
            'The Pyre holds up to 8 Cinders instead of 5.',
            "Searing Pain on the Pyre's enemy adds 2 Cinders.",
            "Each time your Immolate deals its damage over time to the Pyre's enemy, it adds a Cinder.",
            "While your Curse of Doom is on the Pyre's enemy, the Pyre's burn deals twice as much.",
            "The collapse deals 35% more to the Pyre's enemy.",
            'The collapse hits the other enemies for 60% of its damage instead of 30%.',
            'After a collapse, your next 3 Incinerates or Shadow Bolts cast 30% faster.',
            "Chaos Bolt on the Pyre's enemy collapses the Pyre at 60% strength without spending its Cinders, then "
            'adds 1 Cinder instead of 2.',
            'After a collapse, 2 of its Cinders stay in the Pyre.',
            'Every enemy the collapse hits also burns for 45% of the damage it took over 6 sec.',
            'Each Cinder a collapse spends takes 1.2 sec off the cast time of your next Soul Fire within 10 sec (6 '
            'sec at 5 Cinders).',
            "A collapse rains ash where the Pyre's enemy stood for 6 sec: each second, up to 5 enemies within 8 yards "
            'take 10% of your Fire spell power as Fire damage.',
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
        'core': '**Power Word: Shield** also gives a **Silver Ward**, a shield of **120%** of your spell power. Each '
                'of your shields that breaks gives a **Vigil** (up to **10**). **Penance** on an ally spends them in '
                'a **Silver Nova**: that ally and the **4** allies nearest it each gain a Ward of **50%** of your '
                'spell power per Vigil.',
        'slots': ['Ward', 'Vigil', 'Penance'],
        'asks': ['What gives Silver Wards', 'How you gain Vigils', 'What Penance and your Vigils do'],
        'texts': [
            'Every Silver Ward you give absorbs 40% more (still 400% of your spell power at most).',
            'A Silver Ward that breaks heals its ally for 30% of what it held.',
            'Renew also gives its target a Silver Ward of 100% of your spell power.',
            'Binding Heal gives a Silver Ward of 25% of your spell power to its target and to you.',
            'Each heal of your Prayer of Mending gives that ally a Silver Ward of 40% of your spell power.',
            'Your Power Word: Shields and Silver Wards also give a Vigil once they have absorbed half their amount '
            "(not the Nova's Wards).",
            "The Silver Nova's Wards are 4% stronger for each Vigil it spends (40% at 10).",
            "The Silver Nova's Wards give half a Vigil each when they break.",
            'The first 3 heals of each Prayer of Mending give you a Vigil each.',
            "Pain Suppression's cooldown is 2 min 15 sec shorter (45 sec instead of 3 min).",
            "The Silver Nova's Wards are 30% stronger.",
            "Penance's cooldown is 4 sec shorter (8 sec instead of 12).",
            'The Silver Nova also heals each ally it shields for 25% of the Ward it gives.',
            'Greater Heal also spends all your Vigils: its target gains a Silver Ward of 260% of your spell power for '
            'each Vigil (400% at most).',
            'Prayer of Healing also spends all your Vigils in a Silver Nova 30% stronger, on every ally it heals.',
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
        'core': '**Shear** and **Immolation Aura** shatter **Soul Fragments** from enemies; up to **10** circle you '
                'for **30 sec**. **Soul Cleave** consumes them all, each healing you for **6%** of your maximum '
                'health; **Demon Spikes** consumes up to **3**. **Spirit Bomb** turns them into Fire damage around '
                'you, and **Soul Barrier** into a shield of **6%** each.',
        'slots': ['Harvest', 'Reliquary', 'Feast'],
        'asks': ['What shatters more fragments', 'How your fragments are kept', 'What consuming them does'],
        'texts': [
            'Each Shear has a 35% chance to shatter a second fragment.',
            "Immolation Aura's middle burn shatters fragments too: 2 from your current target and 1 from each other "
            'enemy it burns.',
            "Sigil of Chains' cooldown is 30 sec shorter. As it pulls, your current target shatters 3 fragments and "
            'each other enemy it pulls shatters 1.',
            "Fiery Brand's cooldown is 30 sec shorter. Each time you hit the branded enemy, it shatters a fragment, "
            'at most once every 1 sec.',
            'Each enemy Throw Glaive hits shatters a fragment.',
            'Up to 15 fragments circle you instead of 10.',
            'A fragment that has circled you for 4 sec or more heals 30% more when consumed.',
            'While 4 or more fragments circle you, you take 5% less damage.',
            'During Fel Metamorphosis, fragments heal 35% more and each Shear shatters one more.',
            'Blur also consumes every fragment into an absorb shield of 9% of your maximum health each, lasting 10 '
            'sec.',
            'Fragments consumed by Soul Cleave heal 20% more.',
            'Each fragment Soul Cleave consumes also heals you for 1.8% of your maximum health over 6 sec.',
            "Spirit Bomb's fragments deal 14% of your attack power each instead of 8%, and heal you for 110% of a "
            "fragment's normal heal instead of half.",
            "Soul Barrier's cooldown is 10 sec shorter, and each fragment adds 7.5% of your maximum health to its "
            'shield instead of 6%.',
            'Demon Spikes consumes up to 5 fragments instead of 3, and they heal 20% more.',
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
        'core': 'Each tick of **Shadow Word: Pain**, **Mind Sear** or **Mind Flay** adds a **Whisper** to the enemy '
                '(up to **5**). **Mind Blast** or **Shadow Word: Death** unleashes a **Psychic Tide** that spends '
                'them: every enemy within **10 yards** takes **16%** of your Shadow spell power per Whisper, and the '
                "spell's target takes **60%** more.",
        'slots': ['Whispers', 'Tide', 'Madness'],
        'asks': ['What adds more Whispers', 'What the Tide does', 'What the Tide leaves behind'],
        'texts': [
            'Up to 8 Whispers gather on an enemy instead of 5.',
            'Each tick of your Vampiric Touch adds a Whisper to its target and to every enemy within 10 yards of it.',
            'Each tick of your Devouring Plague adds 2 Whispers to its target and deals 25% more damage.',
            'The Tide leaves up to 2 Whispers on each enemy it hits instead of spending them all.',
            "Each Mind Sear tick also hits the enemy you channel it on for half that tick's damage, and adds a "
            'Whisper to it.',
            'The Tide deals 30% more damage.',
            'Enemies the Tide hits take 10% more Shadow damage from you for 8 sec.',
            'A Tide from Shadow Word: Death counts every Whisper twice.',
            "Each enemy the Tide hits takes 0.5 sec off Mind Blast's cooldown, up to 2.5 sec per Tide.",
            'The Tide deals 15% more damage and puts a fresh Shadow Word: Pain on every enemy it hits.',
            'Every enemy the Tide hits takes 40% of that damage again as Shadow damage over 6 sec.',
            'Each enemy the Tide hits that had 3 or more Whispers sends a Shadowy Apparition at another enemy within '
            '20 yards: 30% of your Shadow spell power as Shadow damage.',
            'Each enemy the Tide hits without your Devouring Plague catches Devouring Madness: your Devouring '
            "Plague's full damage over the same time. The Tide deals 20% more to enemies with either.",
            'For 5 sec after a Tide, your Mind Sear deals 35% more damage.',
            '2 sec after a Tide, it hits each enemy it hit again for 35% of the damage it dealt them.',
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
        'core': 'Your healing is **15%** more effective. Your **critical heals** give **Radiance** (up to **5**), '
                "spill onto nearby allies (**Wings of the Light**) and heal the most injured ally (**Guardian's "
                'Blessing**). **Seraphic Flare** spends Radiance to heal 5 allies. Every **5 sec** **Divine '
                'Presence** heals the party, and **Guardian Seraph** saves a dying ally once every **5 min**.',
        'slots': ['Radiance', 'Wings', 'Flare'],
        'asks': ['What gives more Radiance', 'What your crits and Divine Presence do', 'What Seraphic Flare does'],
        'texts': [
            'Your heals have 5% more critical strike chance.',
            'Circle of Healing heals 20% more, and each of its critical heals gives 2 Radiance instead of 1.',
            "Your Rejuvenation's ticks (its heals over time) can be critical, bringing Wings of the Light and "
            "Guardian's Blessing; each critical tick gives half a Radiance.",
            'Every heal of your Prayer of Mending gives a Radiance, critical or not: its first heal and each heal '
            'after it jumps.',
            'Swiftmend is always a critical heal, and gives 2 Radiance instead of 1.',
            'Wings of the Light comes with every critical heal instead of half of them, and reaches up to 4 allies '
            'instead of 3.',
            "Guardian's Blessing heals for 10% more of the critical heal for each rank of Ancestral Awakening you "
            'know (120% instead of 90% at rank 3).',
            "Guardian's Blessing has a 40% chance to put your Renew on its ally if they don't have it.",
            'Wings of the Light heals allies who have your Rejuvenation for 105% of the critical heal instead of 30%.',
            'Divine Presence heals every 3 sec instead of 5, and its heals can be critical (50% more); every two '
            'critical heals give a Radiance.',
            'Seraphic Flare heals 40% more.',
            "Seraphic Flare's chance to be a critical heal is your Holy critical chance plus 50%.",
            "Seraphic Flare's target receives 40% more of your healing for 10 sec, and each Flare takes 10 sec off "
            "Guardian Seraph's 5 min wait.",
            "Seraphic Flare puts a 9 sec Rejuvenation on each ally it heals who doesn't have yours.",
            'Prayer of Healing also spends your Radiance as a Seraphic Flare on its first target, 25% stronger.',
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
        'core': '**Fists of Fury**, **Spinning Crane Kick** and **Whirling Dragon Punch** call the **Fire**, '
                '**Storm** and **Earth** spirits for **15 sec**. Each spirit at your side echoes their hits for '
                '**11%** of the damage. When the third spirit arrives, the **Triad** bursts: **30%** of your attack '
                'power as Nature damage to every enemy within **8 yards**.',
        'slots': ['Call', 'Echo', 'Triad'],
        'asks': ['What calls the spirits', "What the spirits' echoes do", 'What the Triad does'],
        'texts': [
            'Your spirits stay 20 sec instead of 15.',
            'Rising Sun Kick also calls the Earth spirit.',
            'Tiger Palm also calls the Fire spirit.',
            'Storm, Earth, and Fire calls all three spirits at once and sets off a Triad.',
            'Spinning Crane Kick at 5 combo points also calls one spirit that is away: the Fire spirit first, else '
            'the Earth spirit.',
            "Your spirits' echoes deal 30% more.",
            "Each Fire spirit echo also burns its enemy for 50% of the echo's damage over 6 sec.",
            'Your spirits also echo Tiger Palm, Blackout Kick and Rising Sun Kick, for half as much (5.5% of the '
            'damage).',
            "The Storm spirit's echoes deal twice as much.",
            'Fists of Fury, Spinning Crane Kick and Whirling Dragon Punch deal 4% more for each spirit at your side '
            '(12% with all three).',
            'The Triad deals 60% more.',
            "For 8 sec after a Triad, your spirits' echoes deal 50% more.",
            "Each Triad takes 10 sec off Fists of Fury's cooldown.",
            'Each Triad gives you 5 combo points.',
            '3 sec after a Triad, it bursts again for half its damage.',
        ],
        'abilities': ['Longer', 'Rising Sun Kick', 'Tiger Palm', 'Storm, Earth, and Fire', 'Spinning Crane Kick',
                      'Stronger', 'Burn', 'Tiger Palm', 'Storm', 'Resonance', 'Stronger', 'Harmony',
                      'Fists of Fury', 'Combo points', 'Again'],
        'icons': [],
    },
    83: {
        'core': 'Each melee **swing** puts a **Void Edge** on your blade: your next **shadow spell** is instant, '
                'strikes through your weapon and adds a **Weave** (up to **5**). Each shadow spell charges your next '
                '**2 swings** with Shadow damage. At **5 Weaves**, Mind Blast, Shadow Bolt, Mortal Coil, Death Coil, '
                'Shadowburn or Haunt becomes **Void Rend**: **66%** of your Shadow spell power per Weave.',
        'slots': ['Edge', 'Rend', 'Pain'],
        'asks': ['What readies your spells', 'What Void Rend does', 'What Void Rend leaves behind'],
        'texts': [
            "A Void Edge's strike through your weapon deals 100% of a weapon swing instead of 50%.",
            'Your blade holds up to 2 Void Edges, and a critical swing puts on 2 at once.',
            'Your charged swings deal 50% more.',
            'Every third tick of your Vampiric Touch (its damage over time) puts a Void Edge on your blade.',
            'Every second tick of your Devouring Plague on the enemy you are attacking in melee adds a Weave.',
            'Void Rend deals 30% more.',
            "Void Rend's target takes 40% of its damage again as Shadow damage over 6 sec.",
            'Void Rend hits the other enemies within 8 yards for 45% of its damage instead of 15%.',
            'Shadow Word: Death cast with a Void Edge adds 3 Weaves instead of 1.',
            'Void Rend deals 60% more to an enemy below 35% health.',
            'Void Rend renews your Shadow Word: Pain and Corruption on its target and every enemy it hits, and your '
            'Shadow Word: Pain deals 20% more.',
            "If Void Rend's target has your Devouring Plague, Void Rend spreads it to the other enemies it hits.",
            'Void Rend leaves you 1 Weave instead of none.',
            'Void Rend shields you for 15% of the damage it deals to its target, for 10 sec.',
            'For 8 sec after a Void Rend, your Shadow Word: Pain deals 60% more to its target.',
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
        'core': '**Chain Lightning** and **Lightning Bolt** add a **Magma** (up to **10**) for each enemy they hit '
                'that burns with your **Flame Shock**. **Lava Burst** on a Flame Shocked enemy erupts: **40%** of '
                'your Fire spell power plus **18% per Magma** to enemies within **8 yards**, leaving a **Lava Pool** '
                'for **8 sec** that burns them and spreads Flame Shock.',
        'slots': ['Overload', 'Eruption', 'Pool'],
        'asks': ['What adds more Magma', 'What the eruption does', 'What the Lava Pool does'],
        'texts': [
            'A critical Chain Lightning or Lightning Bolt hit on a Flame Shocked enemy adds 3 Magma instead of 1.',
            'Your Flame Shock adds a Magma each time it deals its damage over time, at most once a second.',
            'Earth Shock on an enemy burning with your Flame Shock adds 3 Magma.',
            'Thunderstorm fills the Heart to 10 Magma.',
            'Lightning Bolt on a Flame Shocked enemy adds 2 Magma instead of 1.',
            'The eruption deals 30% more.',
            "The eruption deals 60% more to Lava Burst's target.",
            'After an eruption, your next 2 Chain Lightnings or Lightning Bolts within 15 sec are instant.',
            '2 sec after an eruption, the ground erupts again for 35% of its damage.',
            "Lava Burst's cooldown is 3 sec shorter.",
            'Your Lava Pool deals twice as much damage.',
            'Enemies in your Lava Pool take 10% more Fire damage from you.',
            'Your Flame Shock deals 60% more to enemies in your Lava Pool.',
            'While your Lava Pool lasts, Chain Lightning jumps to 2 more enemies.',
            'Every 2 sec, if your Lava Pool burned 2 or more enemies that second, it adds a Magma.',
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
        'core': 'Each **Shadow Bolt** or **Incinerate** that hits calls a **Wild Imp** for **15 sec** (up to **6**); '
                'every **2 sec** each hurls a **Fel Firebolt** at your target. **Soul Fire** casts **1 sec** faster '
                'per imp, and as it lands every imp **implodes** on its target for **55%** of your Fire spell power, '
                'splashing up to 4 nearby enemies.',
        'slots': ['Summoning', 'Command', 'Pact'],
        'asks': ['What calls more imps', 'What the implosion does', 'What your imps do while out'],
        'texts': [
            'A critical Shadow Bolt or Incinerate calls 1 more imp.',
            'Searing Pain calls an imp, at most once every 6 sec.',
            'Your imps stay 20 sec instead of 15, and up to 8 can be out instead of 6.',
            'Every 4th imp you call brings a Felguard for 12 sec: every 2 sec it strikes its enemy and the 2 nearest '
            'enemies within 5 yards for 22% of your Fire spell power.',
            'Immolate calls 2 imps.',
            "Each imp's implosion deals 35% more.",
            'The implosion hits the other enemies for 80% of its damage instead of 35%.',
            'Soul Fire deals 12% more for each imp it implodes.',
            'After the imps implode, Soul Fire calls 1 fresh imp.',
            'A Soul Fire that implodes 5 or more imps calls a Felguard for 10 sec: every 2 sec it strikes its enemy '
            'and the 2 nearest enemies within 5 yards for 22% of your Fire spell power.',
            'Each imp out raises your Fire and Shadow damage by 2%.',
            'Each Fel Firebolt also burns its enemy for 40% of its damage over 6 sec.',
            'Fel Firebolts deal 25% more to an enemy with your Corruption.',
            'Your imps hurl a Fel Firebolt every 1.5 sec instead of 2.',
            'Demonic Empowerment calls 3 imps at your target, and for 6 sec your imps and Felguards attack twice as '
            'fast.',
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
        'core': '**Holy Fire** lights the **Penitent Flame** on its target for **12 sec**; it burns every second, '
                'harder for each **Fervor**. Each **Smite** on that enemy adds a Fervor (up to **5**). Your next '
                '**Holy Fire** on it **absolves** it: **50%** of your Holy spell power plus **40% per Fervor**, '
                'splashing up to 4 nearby enemies.',
        'slots': ['Fervor', 'Absolution', 'Radiance'],
        'asks': ['What adds more Fervor', 'What the absolution does', 'What else the Flame does'],
        'texts': [
            'A critical Smite on the Penitent enemy adds 2 Fervor instead of 1.',
            'The Flame holds up to 8 Fervor instead of 5.',
            'Mind Blast on the Penitent enemy adds 2 Fervor.',
            'Each time your Shadow Word: Pain deals damage to the Penitent enemy, it adds a Fervor.',
            "Holy Fire's own burn on the Penitent enemy adds a Fervor, at most once every 2 sec.",
            'The absolution deals 35% more to the Penitent enemy.',
            'The absolution hits the other enemies for 60% of its damage instead of 25%.',
            'After an absolution, the new Flame keeps up to 2 of the spent Fervor.',
            "Holy Fire's cooldown is 4 sec shorter.",
            "When Penance's channel on the Penitent enemy runs its full length, it absolves the enemy at half "
            'strength without spending the Fervor.',
            "The Flame's burn deals 50% more.",
            'Every enemy the absolution hits also burns for 35% of that damage over 6 sec.',
            'Smite and Holy Fire deal 20% more to the Penitent enemy.',
            'A critical Smite on the Penitent enemy makes your next Smite within 10 sec instant.',
            'An absolution marks its target: it takes 10% more Holy damage from you for 10 sec.',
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
        'core': 'Each tick of your **Corruption** or **Unstable Affliction** harvests a **Soul Fragment** (up to '
                '**10**). Each tick of **Drain Soul** reaps up to **4**: a **Soul Reap** of **31%** of your Shadow '
                'spell power per Fragment on its target, and **15%** of that to up to 4 enemies near it. **Haunt** '
                'harvests **2**.',
        'slots': ['Harvest', 'Reaping', 'Soulbound'],
        'asks': ['What harvests more Fragments', 'What the Soul Reap does', 'What reaping gives you'],
        'texts': [
            'Each tick of your Corruption harvests 2 Fragments instead of 1.',
            'Every second tick of your Curse of Agony harvests a Fragment.',
            'Each tick of your Drain Life harvests 2 Fragments.',
            'Each tick of your Unstable Affliction harvests 2 Fragments instead of 1.',
            'Haunt harvests 5 Fragments instead of 2.',
            'Your Soul Reaps deal 30% more.',
            'Your Soul Reaps hit the other enemies for 45% of their damage instead of 15%.',
            'Your Soul Reaps deal twice as much to an enemy below 35% health.',
            'Haunt reaps every Fragment you hold, each 30% stronger, instead of harvesting any (this replaces Haunted '
            'Harvest).',
            'Shadow Bolt also reaps up to 2 Fragments on its target.',
            'Each Fragment you reap raises your Shadow damage by 1% for 12 sec, up to 10%.',
            'Each Soul Reap hits its target again 2 sec later for 35% of its damage.',
            'Every 5th Fragment you reap makes the souls wail: 30% of your Shadow spell power as Shadow damage to up '
            'to 5 enemies within 10 yards of the target.',
            "Each Soul Reap's target also burns for 30% of the reap's damage over 6 sec.",
            'Every 3 Fragments you reap make your next Shadow Bolt within 15 sec instant and 50% stronger.',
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
        'core': '**Throw Glaive** (**3 sec** cooldown) leaves a **Fel Glaive** over its target for **8 sec** (up to '
                '**4**). Every second each drops a **fel bolt**: **4.3%** of your attack power as Shadow damage, half '
                'to enemies near it, and **1 Rage**. **Eye Beam** and **Fel Barrage** overcharge them: a bolt every '
                '**0.25 sec**, and their time renewed.',
        'slots': ['Glaives', 'Barrage', 'Overcharge'],
        'asks': ['What hangs more Fel Glaives', 'What the fel bolts do', 'What the overcharge does'],
        'texts': [
            'Your Fel Glaives stay 10 sec instead of 8.',
            "Throw Glaive's cooldown is 2.5 sec instead of 3.",
            'Every enemy Throw Glaive hits gets a Fel Glaive, not only the first, and up to 5 hang instead of 4.',
            'During Metamorphosis, your Fel Glaives drop a bolt every 0.5 sec instead of every second.',
            'Vengeful Retreat leaves 2 Fel Glaives over your target, if it is within 30 yards.',
            'Fel bolts hit the other enemies for 75% of their damage instead of half.',
            'Each fel bolt also burns its enemy for 25% of its damage over 4 sec.',
            'A fel bolt deals 30% more to an enemy with no other enemy within 6 yards of it.',
            "When a Fel Glaive's time runs out, it bursts: 15% of your attack power as Shadow damage to every enemy "
            'within 8 yards of its enemy.',
            'Each tick of Eye Beam (every 0.2 sec) deals an extra 8% of your attack power.',
            "Eye Beam's overcharge lasts 2 sec longer: 4 sec in all.",
            "Eye Beam's cooldown is 20 sec instead of 30.",
            'Fel Barrage also hangs a Fel Glaive over up to 3 enemies within 30 yards.',
            'For 5 sec after Fel Rush, your fel bolts deal 30% more.',
            'Enemies hit by your Eye Beam take 20% more from your fel bolts for 8 sec.',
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
        'core': '**Bind Spell School** binds one of your **damage spells** to your weapons: your **Bound Spell**. '
                'Every melee hit adds a **Spellstrike** of its school (**42%** of your blade power). Each melee '
                'ability adds a **Spellbound** stack (up to **15**); the Bound Spell spends them to cast faster and '
                'hit harder. At **15** it is **Unleashed**: instant, free, **100% more**. Your other abilities of its '
                'school deal **25% more**.',
        'slots': ['Steel', 'Spell', 'Bond'],
        'asks': ['What adds more stacks', 'How your Bound Spell hits', 'What spending stacks gives you'],
        'texts': [
            'A melee ability that lands as a critical hit adds 2 Spellbound stacks instead of 1.',
            'Each auto attack that lands has a 30% chance to add a Spellbound stack.',
            'Blink, Charge, Intercept, Shadowstep and Fel Rush each add 3 Spellbound stacks (you need one of them).',
            'Each stack stores 1 sec of casting instead of 0.5 sec (1.25 sec instead of 0.75 at 10 or more stacks).',
            'Your Spellbound stacks last 40 sec instead of 20, and Unleashed leaves you 3 stacks instead of none.',
            'A Bound Spell that spends stacks deals extra damage equal to 100% of your attack power (140% for an '
            "instant spell's spend, 200% when Unleashed).",
            'Unleashed casts your Bound Spell again at the same target 1 sec later, for 50% of its damage.',
            "Unleashed resets Bind Spell School's cooldown, and binding a spell of a different school gives you 2 "
            'Spellbound stacks.',
            'Your Spellstrikes also hit up to 2 other enemies within 8 yards of the target for 20% of their damage.',
            'A Bound Spell that spends stacks deals damage as if your spell power were 75% higher (140% of that bonus '
            "for an instant spell's spend, 200% when Unleashed).",
            'Each time your Bound Spell spends stacks, your attack speed rises by 20% for 6 sec.',
            'Each stack your Bound Spell spends makes your Spellstrikes 4% stronger for 10 sec, up to 40%.',
            'Unleashed deals 30% more when your Bound Spell is of a different school than at your last Unleashed.',
            'Unleashed shields you for 45% of the damage it deals (the spell and the weapon burst) for 10 sec.',
            'Your Spellstrikes heal you for 15% of the damage they deal.',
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
        'core': 'Your **poisons** and **Mutilate** add **Toxin** to an enemy (up to **12**). **Envenom** bursts it: '
                '**31%** of your attack power as Nature damage and **3 Energy** back for each Toxin, and nearby '
                "enemies' Toxin bursts at 10%. A **Venom Cloud** then gives the enemies around a dose of your "
                '**Deadly Poison**. Also: **Venom Burst**, **Poison Bomb**, **Lethal Dosage**.',
        'slots': ['Venom', 'Burst', 'Recovery'],
        'asks': ['What adds more Toxin', 'What makes the burst stronger', 'What the burst gives back'],
        'texts': [
            'Each Deadly Poison dose adds 2 Toxin instead of 1.',
            'Mutilate adds 2 Toxin instead of 1.',
            'Shiv adds 5 Toxin to its target.',
            'Your Deadly Poison also adds 1 Toxin each time it deals damage over time (every 3 sec).',
            'Each Toxin on an enemy makes your Nature damage to it 1.5% higher (18% at 12 Toxin).',
            'The Toxin Burst deals 15% more.',
            'The Venom Cloud also gives a dose of your Deadly Poison to the enemy you used Envenom on.',
            'After a Toxin Burst, every other enemy within 8 yards gains half of the Toxin you burst (rounded down).',
            'Envenom bursts the Toxin on the other enemies within 8 yards at 25% instead of 10%.',
            "While Assassin's Edge is on you, the Toxin Burst deals 100% more.",
            'The Toxin Burst gives 5 Energy back for each Toxin instead of 3.',
            'The Toxin Burst heals you for 10% of the damage it deals.',
            'The Toxin Burst leaves 1 combo point on its target for every 6 Toxin it burst.',
            "Each Envenom takes 15 sec off Cold Blood's cooldown, and Envenom used under Cold Blood bursts the Toxin "
            'for 100% more.',
            'After each Envenom, your poisons have a 15% higher chance to apply for 6 sec.',
        ],
        'abilities': ['Deadly Poison', 'Mutilate', 'Shiv', 'Seeping', 'Nature', 'Stronger', 'Cloud', 'Pandemic',
                      'Pack', "Assassin's Edge", 'Energy', 'Heal', 'Combo', 'Cold Blood', 'Poisons'],
        'icons': [],
    },
    68: {
        'core': '**Ambush** becomes **Shadow Ambush**: usable in combat for **3 Shades**. **Backstab** gives **2 '
                'Shades**, **Hemorrhage 1** (up to 5). Every Ambush calls a **Shadow Clone** for **8 sec** (up to 3) '
                'that repeats the Ambush for **240%**, then your swings, Backstabs, Hemorrhages and Eviscerates for '
                '**85%**. From **Stealth** or **Vanish**, two clones.',
        'slots': ['Shade', 'Clone', 'Mantle'],
        'asks': ['What gives more Shades', 'What your clones do', 'What fading clones give back'],
        'texts': [
            'You hold up to 8 Shades instead of 5, and they last 60 sec instead of 30.',
            'Backstab gives 3 Shades instead of 2.',
            'You gain 1 Shade each time your Rupture deals damage (every 2 sec).',
            'Shadowstep makes your next Shadow Ambush cost no Shades.',
            'Backstab no longer needs you behind your target, but costs 75 Energy instead of 60.',
            'Each Ambush calls two clones instead of one, but each stays 6 sec instead of 8.',
            'Clones stay 11 sec instead of 8.',
            'Clones repeat your auto attacks, Backstabs and Hemorrhages for 130% of their damage instead of 85%.',
            'Each clone strike hits up to 4 other enemies for 35% instead of 2 for 25%.',
            'Shadow Dance lasts 2 sec longer, and each Shadow Ambush during it calls two clones.',
            'Each clone called gives you 7 Energy.',
            "Ambush deals 40% more, and so does its clone's repeat.",
            "Each clone that fades takes 30 sec off Vanish's cooldown.",
            'Each clone that fades gives you 1 Shade.',
            'Clones repeat your Eviscerate for 200% of its damage instead of 85%.',
        ],
        'abilities': ['Deeper', 'Backstab', 'Rupture', 'Shadowstep', 'All Five', 'Two', 'Lasting', 'Mirror',
                      'Pack', 'Shadow Dance', 'Energy', 'Ambush', 'Vanish', 'Shade', 'Eviscerate'],
        'icons': [],
    },
    69: {
        'core': '**Whirlwind** sets a **Steel Cyclone** spinning for **8 sec** (up to **2**). Every second it cuts '
                'enemies within **5 yards** for **34%** of your attack power, then drifts to the next enemy. **Heroic '
                'Strike** and **Cleave** whip it: its next cut deals **100% more**. In **Bladestorm** they circle '
                'you; **Thunder Clap** pulls them to you.',
        'slots': ['Gale', 'Edge', 'Wind'],
        'asks': ['What changes your cyclones', 'What makes cuts hit harder', 'What cyclones give back'],
        'texts': [
            'Cyclones spin 10 sec instead of 8.',
            'Cyclones cut enemies within 8 yards instead of 5.',
            'Whirlwind sets two cyclones spinning, but each cuts for 55% of the usual damage.',
            'Cuts deal 25% more to enemies bleeding from your Rend.',
            'Mortal Strike and Bloodthirst also whip your cyclones, 2 whips each.',
            'Cuts deal 25% more.',
            "Each cut makes its enemy bleed for 40% of the cut's damage over 6 sec.",
            "Each cut makes that cyclone's next cut 8% stronger, up to 56% stronger.",
            'Each cut puts your Sunder Armor on its enemy, and cuts deal 4% more for each Sunder Armor on it (you '
            'need Sunder Armor).',
            'Cuts deal 60% more to enemies below 35% health.',
            'Each enemy a cut hits gives you 1 Rage, up to 3 Rage a second.',
            'Each cyclone that fades heals you for 2% of your maximum health.',
            "Each whip takes 1 sec off Whirlwind's cooldown.",
            "Each cyclone set spinning takes 3 sec off Bladestorm's cooldown.",
            'While Death Wish is on you, your cyclones cut 50% more often.',
        ],
        'abilities': ['Longer', 'Wider', 'Two', 'Rend', 'Mortal Strike', 'Sharper', 'Bleed', 'Growing',
                      'Sunder Armor', 'Execute', 'Rage', 'Heal', 'Whirlwind', 'Bladestorm', 'Death Wish'],
        'icons': [],
    },
    76: {
        'core': '**Exorcism** has no cooldown and hallows the ground around its target (**8 yards**, **12 sec**). '
                'Each Exorcism there adds a **Sanctity** (up to **5**). **Judgement** on an enemy in the ground, or '
                '**Holy Wrath**, detonates it: **30%** of your spell power as Holy damage for each Sanctity to every '
                'enemy in it. **Consecration** burns the ground.',
        'slots': ['Hallowing', 'Detonation', 'Aftermath'],
        'asks': ['What adds more Sanctity', 'What makes the detonation stronger', 'What the detonation leaves'],
        'texts': [
            'You can hold up to 8 Sanctity instead of 5.',
            'Exorcism also hits every other enemy in the Hallowed Ground for 50% of its damage.',
            'An Exorcism that lands as a critical hit adds 3 Sanctity instead of 1.',
            'Holy Shock on an enemy in the Hallowed Ground adds 3 Sanctity instead of 1 and hits every other enemy in '
            'it for 50% of its damage.',
            'Your Consecration burns the Hallowed Ground for 50% more and adds 1 Sanctity every 2 sec.',
            'The detonation deals 30% more.',
            'A detonation keeps up to 3 of the Sanctity it spent.',
            "Each detonation takes 4 sec off your Judgements' cooldown.",
            "Holy Wrath's cooldown is 15 sec shorter, and its detonation counts each Sanctity twice instead of 1.5 "
            'times.',
            "The Judgement's target takes 150% more from the detonation instead of 50%.",
            'Every enemy the detonation hits burns for 30% of that damage over 6 sec.',
            'Each detonation raises your Holy damage by 3% for each Sanctity it spent, up to 15%, for 10 sec.',
            'Enemies the detonation hits take 15% more Holy damage from you for 8 sec.',
            '2 sec after a detonation, every enemy it hit takes 30% of that damage again.',
            'After a detonation, your next 2 Exorcisms add 2 Sanctity each instead of 1.',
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
        'core': '**Spell power** powers your Death Knight spells. Each time your **diseases** deal damage, you gain '
                '**5 Runic Power** and a **Wraith** rises at your side (up to **5**). **Death Coil** hurls your '
                "oldest Wraith: it strikes for **50%** of the coil's damage, then bounces to another enemy for "
                '**25%** and leaves its disease. Death Coil may ready a **Death rune** (**30%**).',
        'slots': ['Wraiths', 'Ricochet', 'Deathcall'],
        'asks': ['What your Wraiths do', 'How hurled Wraiths hit', 'What Wraith strikes leave'],
        'texts': [
            'When Death Coil lands as a critical hit, its Wraith strikes the target twice.',
            'Shadow Wraiths strike 15% harder, and each strike also hits every other enemy within 8 yards for 12% of '
            'it.',
            'In combat, every Wraith waiting at your side strikes your target every 4 sec for 22% of a hurled '
            "Wraith's strike.",
            "Horn of Winter makes every Wraith at your side strike your target for 72% of a hurled Wraith's strike, "
            'and you keep them.',
            'Frost Wraiths strike 40% harder.',
            'A hurled Wraith bounces to 2 other enemies instead of 1, each for 40% of its strike instead of 25%.',
            "After bouncing, the Wraith strikes the coil's target again for 25% of its strike.",
            'Wraiths strike 60% harder at enemies below 35% health.',
            'Wraiths strike 12% harder for each of your diseases on their enemy (36% with all three).',
            'Wraiths strike 60% harder at enemies standing in your Death and Decay.',
            'Each Frost Wraith strike also deals 30% of its damage again as Frost damage over 6 sec.',
            'Each Wraith strike raises your Frost and Shadow damage by 2% for 10 sec, stacking up to 10%.',
            "Every fifth Wraith you hurl also explodes, dealing 51% of a hurled Wraith's strike as Shadow damage to "
            'every enemy within 8 yards of its target.',
            'Enemies a Wraith strikes take 10% more Frost and Shadow damage from you for 8 sec.',
            "Death and Decay makes every Wraith at your side strike every enemy in it for 51% of a hurled Wraith's "
            'strike, and you keep them.',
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
        'core': '**Moonfire** (**2**) and **Insect Swarm** (**1**) plant **Thorns** each time they deal damage, up to '
                '**5** on an enemy, and your Insect Swarm **spreads** to nearby enemies. Each **Hurricane** strike '
                'tears every Thorn out for **25%** of your spell power each. Its first strike **pulls** enemies '
                'within 15 yards to its center.',
        'slots': ['Thorns', 'Storm', 'Bramble'],
        'asks': ['What plants more Thorns', 'How Hurricane tears them', 'What torn Thorns leave'],
        'texts': [
            'Your Moonfire plants 3 Thorns each time it deals damage instead of 2.',
            'Your Insect Swarm plants 2 Thorns each time instead of 1 on the enemy you cast it on (its spread copies '
            'still plant 1).',
            "Hurricane's first strike plants 2 Thorns in every enemy within 15 yards of its center.",
            'While your Thorns spell is on you, torn Thorns deal 25% more.',
            'Typhoon plants 3 Thorns in every enemy it hits.',
            'Torn Thorns deal 30% more.',
            "Hurricane's own damage is 80% higher against enemies carrying Thorns.",
            'For each second a Hurricane has lasted, it deals 5% more, both its own damage and the Thorns it tears.',
            'Thorns torn from an enemy also hit one other enemy within 10 yards of it for 50% of their damage.',
            "Hurricane's first strike tears the Thorns for double damage.",
            'Enemies hit by torn Thorns take 10% more Nature damage from you for 8 sec.',
            'Torn Thorns deal 40% of their damage again over 6 sec.',
            'Thorns torn from an enemy with your Moonfire on it deal 40% more.',
            'Every 15th Thorn you tear bursts, dealing 30% of your spell power as Nature damage to every enemy within '
            '10 yards.',
            'Each Thorn torn raises your Nature damage by 1% for 10 sec, stacking up to 10%.',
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
        'core': 'Your **traps** and **Black Arrow** load **Wildfire Bombs** (up to **4**): Fire traps and Black Arrow '
                '**2**, other traps and **Explosive Shot 1**. **Raptor Strike** and **Mongoose Bite** throw them all: '
                'each bursts for **64%** of your attack power as Fire damage and takes **1 sec** off your traps and '
                'Black Arrow.',
        'slots': ['Satchel', 'Blast', 'Chain'],
        'asks': ['What loads more Bombs', 'What a Bomb does', 'What a volley sets off'],
        'texts': [
            'Immolation Trap, Explosive Trap and Black Arrow load 3 Bombs instead of 2.',
            'Bombs deal 50% more to an enemy with your Black Arrow on it.',
            'Serpent Sting loads a Bomb when the enemy did not already have your Serpent Sting.',
            'Wing Clip loads a Bomb, once every 12 sec.',
            'Arcane Shot loads a Bomb, once every 12 sec.',
            'Every enemy a Bomb hits also bleeds for 30% of that damage over 6 sec.',
            'Bombs deal 25% more to the enemy you throw them at.',
            'Each Bomb also hits up to 4 other enemies within 8 yards of its target for 20% of its damage.',
            'Each volley sets the ground under its target on fire for 6 sec: every second, up to 5 enemies within 6 '
            'yards take 3.5% of your attack power as Fire damage.',
            'Bombs deal 15% more to an enemy with your Serpent Sting on it, and each volley puts your Serpent Sting '
            'on its target and up to 4 other enemies within 8 yards.',
            'Every Bomb that bursts takes 2.5 sec off your traps and Black Arrow instead of 1 sec.',
            'Each Bomb deals 20% more for every other Bomb in the same volley (60% more in a volley of 4).',
            'When one of your traps goes off on an enemy, a free Bomb bursts on it for 50% damage (not Freezing '
            'Trap).',
            'A volley of 3 or more Bombs throws 1 extra Bomb.',
            'Bombs deal 50% more to an enemy below 35% health.',
        ],
        'abilities': ['Fire traps', 'Black Arrow', 'Serpent Sting', 'Wing Clip', 'Arcane Shot', 'Bleed', 'Heavier',
                      'Splash', 'Explosive Trap', 'Serpent Sting', 'Faster traps', 'Volleys', 'Traps', 'One more',
                      'Execute'],
        'icons': [],
    },
    71: {
        'core': '**Blade Dance** spins up a **Fel Storm** for **6 sec**; **Eye Beam** a **Greater Fel Storm** for '
                '**12 sec** (**50%** stronger, wider). Up to **3** at a time. Every second each storm strikes enemies '
                'near it for **13%** of your attack power as Fire damage, then moves to the next enemy, **20%** '
                'stronger for each different enemy it has hit (up to 5).',
        'slots': ['Storm', 'Fury', 'Wake'],
        'asks': ['What raises more storms', 'What makes storms stronger', 'What storms give back'],
        'texts': [
            "Up to 5 storms can be up at a time instead of 3, and Blade Dance's storms last 10 sec instead of 6.",
            "Eye Beam's Greater Fel Storm lasts 20 sec instead of 12.",
            'Immolation Aura also spins up a Fel Storm where you stand.',
            'Fel Rush leaves a Fel Storm where your dash ends.',
            'Each time Fel Barrage fires, every storm strikes at once.',
            'Storms deal 30% more.',
            'Storms strike every enemy within 8 yards instead of 5 (a Greater storm 10 instead of 7).',
            'Chaos Strike on an enemy within 8 yards of a storm makes the nearest storm strike at once and last 1 sec '
            'longer (up to twice its normal time).',
            'Every enemy a storm hits burns for 40% of that strike over 6 sec.',
            'Metamorphosis opens a Greater Fel Storm where you stand, and while Metamorphosis lasts, storms strike '
            'and move twice a second.',
            'Enemies a storm hits take 8% more damage from you for 3 sec.',
            "Each storm that fades takes 6 sec off Eye Beam's cooldown.",
            "Each time a storm strikes, it takes 0.3 sec off Blade Dance's cooldown.",
            'A storm that fades bursts, dealing 3% of your attack power as Fire damage for each different enemy it '
            'hit (up to 5) to every enemy within 8 yards.',
            'A storm that has hit 5 different enemies deals 50% more.',
        ],
        'abilities': ['Five', 'Eye Beam', 'Immolation Aura', 'Fel Rush', 'Fel Barrage', 'Stronger', 'Wider',
                      'Chaos Strike', 'Burn', 'Metamorphosis', 'Brand', 'Eye Beam', 'Blade Dance', 'Scar',
                      'Five struck'],
        'icons': [],
    },
    72: {
        'core': '**Death and Decay** turns the ground into a **Plaguefield** for **30 sec**. Enemies in it catch your '
                'diseases and gather **Rot**, **2 stacks a second** up to **10** (ripe), taking **0.9%** of your '
                'attack power as Shadow damage per stack each second. **Blood Boil** and **Heart Strike** erupt it: '
                '**5%** per stack, **30% more** when ripe.',
        'slots': ['Ground', 'Eruption', 'Harvest'],
        'asks': ['What the field does', 'What makes eruptions stronger', 'What else erupts the Rot'],
        'texts': [
            'Enemies with both your Frost Fever and Blood Plague gather 3 Rot a second instead of 2.',
            'Enemies in the Plaguefield take 8% more damage from you.',
            'The Rot deals 10% more for every 5 sec the field has stood, up to 40% more.',
            "Your Death and Decay keeps dealing its damage to enemies in the field for the field's full 30 sec.",
            'The Rot deals 8% more for each enemy in the field beyond the first, up to 32% more.',
            'Eruptions deal 40% more.',
            'Pestilence also erupts the whole field, for double damage.',
            "Heart Strike's eruption deals 60% more.",
            'Every enemy an eruption hits takes 40% of that damage again over 6 sec.',
            "Each eruption also deals 1.5 sec worth of the Rot's damage at once to every enemy it hits.",
            'Death Coil on an enemy in the field erupts the whole field at 16% strength without spending the Rot.',
            "Heart Strike's eruption hits every enemy in the field instead of only the ones it strikes, and deals 30% "
            'more.',
            'Scourge Strike on an enemy in the field erupts its Rot at 50% strength without spending it.',
            'The Rot deals 30% more to enemies below 35% health.',
            'Horn of Winter also erupts the whole field.',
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
