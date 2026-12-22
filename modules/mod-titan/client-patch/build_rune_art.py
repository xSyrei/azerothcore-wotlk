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
    (87, (60, 190, 235), 'Restoration · Rising Tide',
     'Heal near your Tidewell Totem to raise the Tide; it surges onto the group.',
     'Healing Stream Totem and Healing Wave',
     'M12 3v12M9 6h6M8 15h8l-1 6H9ZM3 12c2-2 4-2 6 0M15 12c2-2 4-2 6 0'),
    (26, (90, 225, 140), 'Mistweaver · Jade Mist',
     'Every heal you weave into Soothing Mist spills to the next ally.',
     'Soothing Mist',
     'M4 9c3-3 6-3 8 0s5 3 8 0M4 15c3-3 6-3 8 0s5 3 8 0'),
    (86, (120, 230, 190), "Mistweaver · Crane's Teachings",
     'Heal with your fists: every kick sends a gust of mist to the wounded.',
     'Tiger Palm, Blackout Kick and Rising Sun Kick',
     'M4 18c4-1 7-4 8-8 1 4 4 7 8 8M12 10V4M9 6l3-2 3 2'),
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
     'Kindling feeds your Pyroblast; at full, the Phoenix dives with it.',
     'Fireball, Fire Blast, Pyroblast and Combustion',
     'M3 10c4 0 6 2 9 6 3-4 5-6 9-6-2 4-5 8-9 10-4-2-7-6-9-10ZM12 4v5'),
    (37, (205, 120, 255), 'Arcane · Astral Horizon',
     'Arcane Blast charges Arcane Barrage with circling Stars.',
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
     'Stormstrike and Lava Lash feed each other; your swings keep resetting them.',
     'Stormstrike and Lava Lash',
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
     'Howling Blast calls the Northwind gale over the pack; Frost Strike builds it, Obliterate unleashes the storm.',
     'Howling Blast, Obliterate and Frost Strike',
     'M3 8h11a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h8'),
    (51, (240, 200, 110), 'Marksmanship · Trueshot',
     'Steady Shot and Arcane Shot build Aim; Trueshot spends it in one piercing shot.',
     'Aimed Shot, Steady Shot and Arcane Shot',
     'M3 12h18M17 8l4 4-4 4M8 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0'),
    (89, (120, 210, 90), 'Hunter · Coiled Serpent',
     'Steady Shot lays your Serpent Sting and Venom builds on its target; Chimera Shot bites with it.',
     'Serpent Sting, Chimera Shot, Steady Shot and Arcane Shot',
     'M7 20c-3 0-4-3-1-4l10-3c3-1 3-5 0-6L8 5c-2-1-1-3 1-3h6M15 2l2 1-2 1'),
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
     'Your diseases raise a horde of Festering Ghouls; Death Coil and Blood Boil feast on them.',
     'Your diseases, Death Coil and Blood Boil',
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
    (88, (255, 120, 40), 'Vengeance · Infernal Bastion',
     'Burn while the pack hits you, then brand them all with your Embers.',
     'Immolation Aura and Fiery Brand',
     'M12 3l7 3v6c0 5-3 8-7 9-4-1-7-4-7-9V6zM12 8c1.5 2 3 3 3 5.5a3 3 0 0 1-6 0c0-2.5 1.5-3.5 3-5.5Z'),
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
    22: {
        'core': 'Consecration becomes the **Sanctified Paragon**: an **aura** you turn on and off that follows you, '
                'costing **1% of your base mana** a second. Every second it deals Holy damage to each enemy within '
                '**8 yards**: a second of your **Consecration** plus 15% of your power, **5% more** for each other '
                'enemy in it. Turning it on **bursts** for 2 seconds of its damage (once every **15 sec**), and an '
                'enemy that stays in it for **3 sec** takes **10% more** from it.',
        'slots': ['Presence', 'Manifestation', 'Covenant'],
        'asks': ['How the aura covers the ground', 'Whether it damages, heals or shields', 'What else it gives you'],
        'texts': [
            'The aura reaches 12 yards instead of 8, and each other enemy in it adds 8% more damage instead of 5%.',
            'The aura shrinks to 4 yards, but as you move you leave holy footprints, 4 yards around, that last 2 sec '
            "and deal the aura's damage. An enemy is hit once a second, however many it stands in.",
            "Standing still for 3 sec raises the aura's damage, healing and shields by 10% until you move.",
            'Turning the aura on makes it reach 4 yards farther and hit 15% harder for its first 6 sec.',
            'While the aura hits 3 or more enemies, it costs half as much mana each second.',
            'Damage: each second the aura hits an enemy, that enemy takes 3% more damage from the aura, up to 15% at '
            '5 stacks. The stacks fade 2 sec after it leaves the aura.',
            'Healing: the aura no longer deals damage. Every second it heals you and each injured party member in it '
            'for 60% of the damage it would deal one enemy, plus 9.6% of your spell power.',
            'Protection: the aura no longer deals damage. Every 5 sec it shields the most injured party member in it '
            '(you included) for 6 sec, absorbing three times the damage the aura would deal one enemy each second '
            'plus 48% of your spell power. One shield at a time.',
            'Damage: every fifth second the aura pulses with radiance, hitting each enemy in it for double damage. '
            'The aura keeps dealing damage.',
            'Healing: the aura no longer deals damage. Every second it heals you and each injured party member in it '
            'for 45% of the damage it would deal one enemy, plus 7.2% of your spell power. An ally in it who drops '
            'below 35% health is healed at once for three seconds of that healing, once every 8 sec per ally.',
            "The aura's damage causes 50% more threat, and twice as much on an enemy in it that is not attacking "
            'you. Needs Sanctified Condemnation or Radiant Pulse, which keep the aura dealing damage.',
            'An enemy the aura hits 3 seconds in a row moves 15% slower while it stays in the aura. Needs Sanctified '
            'Condemnation or Radiant Pulse, which keep the aura dealing damage.',
            'The aura costs 0.75% of your base mana a second instead of 1%.',
            "A party member who stays in the aura for 4 sec is shielded for three seconds of the aura's damage for 4 "
            'sec, once every 12 sec per ally.',
            'Each time the aura hits 2 or more enemies, it shields you for 6% of your maximum health for 4 sec, once '
            'every 15 sec.',
        ],
        'abilities': [
            'Radius',
            'Footsteps',
            'Standing still',
            'Rekindle',
            'Mana',
            'Condemnation',
            'Healing',
            'Shields',
            'Pulse',
            'Mercy',
            'Threat',
            'Slow',
            'Mana',
            'Dawnward',
            'Aegis',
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
            'Lightning Bolt deals 20% more, and its arc hits every other enemy within 10 yards for 40% of its damage '
            'each, instead of one for 20%.',
            'Chain Lightning adds 1 more charge for each enemy it hits, on top of its 2.',
            'Lightning Bolt adds 2 charges instead of 1 (4 if cast instantly). A Lightning Bolt that crits adds 1 '
            'more.',
            'While you hold 6 charges or more in combat, your shield zaps an enemy within 10 yards of you every 2 sec '
            'for 30% of your power. It uses up no charges.',
            'Each charge you gain while your shield is already full strikes your target at once for 40% of your power '
            'instead of being lost.',
            'Earth Shock (or Storm Lance) marks its target with a Lightning Rod for 6 sec: your Lightning Bolts at it '
            'add 1 more charge (2 if cast instantly).',
            'You deal 3% more Nature damage for each charge above 3 your shield holds (18% more at 9).',
            'While you are in combat, your shield gains a charge every 3 sec.',
            'Earth Shock becomes Storm Lance, a 30-yard line of lightning. It strikes its target for 20% of your '
            'power plus 10% for each charge you hold, and every other enemy in the line for a quarter of that. It '
            'uses up no charges.',
            'Fulmination deals 20% more, and arcs to every other enemy within 10 yards of its target for 30% of its '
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
            'Crits',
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
            'Each attack you fail to dodge, parry or block adds 5% of the blow to your Thunder, once every 2 sec.',
            'While you stand in your Thunderfield, attacks you dodge, parry or block add 30% more Thunder.',
            "Thunder Clap's Thunder Strike deals 50% of the Thunder released instead of 25%.",
            "Revenge's Thunder Ward is 15% larger.",
            'Enemies hit by a Thunder Strike attack 4% slower for 6 sec.',
            "A Thunder Strike on an enemy standing in your Thunderfield also shocks it for 40% of the strike's damage "
            'as Nature over 6 sec.',
            'A Thunder Strike that releases Thunder worth 10% of your maximum health or more also deals 25% of your '
            "attack power as Nature damage and slows its target's movement by 25% for 3 sec.",
            "Revenge's Thunder Strike deals 10% more and causes twice the threat, and its target deals you 3% less "
            'damage for 6 sec.',
            'Every Thunder Ward, from Revenge or Thunder Clap, absorbs 15% more.',
            "Enemies with your Thunder Clap's slow on them deal you 4% less physical damage.",
            "Revenge's Thunder Ward is 35% larger. Revenge also gives you 10 Rage, once every 8 sec.",
            'When a Thunder Ward breaks, you gain Thunder equal to 10% of the damage it absorbed, once every 6 sec.',
        ],
        'abilities': [
            'Dodge, parry',
            'Block',
            'Thunder Clap',
            'Hits taken',
            'Thunderfield',
            'Thunder Clap',
            'Revenge',
            'Slow',
            'Thunderfield',
            'Big release',
            'Revenge',
            'Ward',
            'Thunder Clap',
            'Revenge',
            'Ward breaks',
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
            'Riptide on the bearer while the Wellspring is over half full also heals the most injured ally within '
            '10 yards of them for 75% of your spell power, once every 8 sec.',
            "Your Riptide's healing over time on the bearer fills the Wellspring three times as much (540% of each "
            'tick).',
            'The release heals 40% more on an ally below half health and 10% more on anyone else.',
            'The release heals 30% more in total, but no single ally gets more than half of it.',
            'The first ally the release reaches is healed 30% more.',
            'When a heal would overfill the Wellspring, 70% of what does not fit heals the most injured ally within '
            '12.5 yards of the bearer at once.',
            'A release made while the Wellspring is at least 75% full also heals one more ally, for 25% of the '
            'release.',
            'Each ally the release heals is also shielded for 25% of that heal for 4 sec.',
            'The release reaches 20 yards instead of 12.5 and heals 20% more.',
            'Each ally the release heals is healed for 25% of that heal again over 4 sec.',
            'A release that leaves the Wellspring below 10% full makes your next Chain Heal within 6 sec cast 50% '
            'faster.',
            'An ally the release heals to full health is shielded for 40% of the overhealing for 4 sec.',
        ],
        'abilities': [
            'Every 6 sec',
            '30% more',
            '18 yards',
            'Half full',
            'Riptide ticks',
            'Low health',
            'Split',
            'First ally',
            'Overflow',
            '75% full',
            'Shield',
            '20 yards',
            'Over time',
            'Below 10%',
            'Overhealing',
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
    87: {
        'core': '**Healing Stream Totem** becomes the **Tidewell Totem**: **15 sec**, healing as your stream does. '
                '**150%** of every heal you cast on an ally within **30 yards** of it is stored as **Tide** '
                '(**Healing Wave 300%**), up to **3600%** of your spell power. As it fades or is planted again, the '
                '**Tidal Surge** heals the **6** most injured allies near it for the Tide, the lowest most.',
        'slots': ['Tide', 'Surge', 'Totem'],
        'asks': ['How the Tide fills', 'What the surge does', 'How the totem stands'],
        'texts': [
            'The Tide holds up to 5400% of your spell power.',
            'Overhealing near the totem is stored at 300%, whatever the heal.',
            'An ally you heal with Healing Wave counts as near the totem wherever they are for 10 sec, and your '
            'Healing Waves on them store 450% instead of 300%.',
            'A Healing Wave that crits stores three times as much.',
            "The Tidewell Totem's own healing stores Tide too, at 300% of each heal.",
            'The Tidal Surge reaches up to 8 allies.',
            "The surge's overhealing on each ally becomes a shield for 8 sec.",
            '30% of what the surge heals is also dealt as Nature damage, split among the enemies within 10 yards '
            'of the totem.',
            'The 2 most injured allies the surge heals are healed for 40% as much again over 6 sec.',
            "A surge released by Totemic Recall heals 20% more and takes 10 sec off the Tidewell Totem's cooldown.",
            'The Tidewell Totem stands for 20 sec.',
            'The Tidewell Totem follows you, 4 yards behind.',
            'For the last 5 sec before the Tidewell Totem fades, every heal near it stores twice as much.',
            'Each surge removes one poison and one disease from every ally it heals.',
            'Each surge restores 1% of your maximum mana for every ally it heals.',
        ],
        'abilities': ['5400%', 'Overflow', 'Anchor', 'Crits', 'Totem heals', '8 allies',
                      'Shield', 'Undertow', 'Over time', 'Totemic Recall', '20 sec', 'Follows', 'Last 5 sec',
                      'Cleansing Totem', 'Water Shield'],
        'icons': [],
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
            'A Wandering Mist on an ally with your Enveloping Mist makes that Enveloping Mist last 2 sec longer (up '
            'to 6 sec more per Enveloping Mist), once every 3 sec.',
            'Every fifth Wandering Mist also heals the most injured ally within 8 yards of its target for 150% of '
            'it.',
            'Enveloping Mist cast on your Soothing Mist target also wraps the most injured ally within 20 yards of '
            'them in a Lesser Enveloping Mist that heals 90% as much over 6 sec. One at a time.',
            'Vivify cast on your Soothing Mist target while you channel heals 15% more.',
            'Soothing Mist heals 60% more on an ally who has your Enveloping Mist.',
            'Vivify cast on your Soothing Mist target makes its Wandering Mist heal twice as much, once every 6 sec.',
            'Every fourth second you keep Soothing Mist on the same ally, its Wandering Mist heals twice as much.',
            'Each Wandering Mist also heals its ally for 15% of it again over 4 sec.',
            'Starting Soothing Mist on a new ally within 1 sec of ending it on the last one leaves that last ally 4 '
            "more seconds of healing at three times Soothing Mist's rate, once every 12 sec.",
            'Every Wandering Mist also shields its ally for 15% of its healing for 4 sec.',
            'A Wandering Mist on an ally with your Enveloping Mist heals 60% more instead of 15%.',
            'A Wandering Mist on an ally below half health also shields them for 60% of its healing for 4 sec.',
        ],
        'abilities': [
            '30 yards',
            '2 allies',
            'Below half',
            'Clinging',
            'Every fifth',
            'Enveloping Mist',
            'Vivify',
            'Enveloping Mist',
            'Surging Vivify',
            'Every 4 sec',
            'Over time',
            'Rolling',
            'Shield',
            'Enveloped',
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
    86: {
        'core': '**Tiger Palm** gives a **Teaching** (up to **4**). **Blackout Kick** spends them and kicks once more '
                'for each; every kick sends a **Gust of Mist** to your most injured ally for **225%** of your spell '
                'power. **Rising Sun Kick** heals every ally with your **Renewing** or **Enveloping Mist** for '
                '**150%** and makes those mists last **4 sec** longer.',
        'slots': ['Teachings', 'Gust', 'Rising Mist'],
        'asks': ['How you learn', 'What each gust does', 'What Rising Mist does'],
        'texts': [
            'Each Tiger Palm gives 2 Teachings instead of 1, and your Teachings stack up to 6 instead of 4.',
            'Tiger Palm also heals your most injured ally within 30 yards for 75% of your spell power.',
            'Every third Tiger Palm in a row on the same enemy gives 1 more Teaching.',
            'A Tiger Palm that crits gives 1 more Teaching and makes your next Gust of Mist heal 20% more.',
            'Rising Sun Kick also gives you 2 Teachings.',
            'Each Gust of Mist also heals your next most injured ally for 40% as much.',
            'A Gust of Mist on an ally below 35% health also shields them for 5% of their maximum health for 6 sec.',
            'A Gust of Mist on an ally without your Renewing Mist gives them one for 6 sec.',
            'A Gust of Mist on an ally your Rising Mist healed in the last 8 sec heals 40% more.',
            'Each extra kick from a Teaching has a 25% chance to send a second Gust of Mist.',
            'Rising Mist makes your mists last 6 sec longer instead of 4.',
            'Rising Mist heals 5% more for each ally it reaches, up to 50% more.',
            'Each ally Rising Mist heals is healed again for 40% of it over 6 sec.',
            'Rising Mist on an ally below 35% health also shields them for 100% of its heal for 6 sec, once every 20 '
            'sec per ally.',
            "Each extra kick from a Teaching takes 1 sec off Rising Sun Kick's cooldown.",
        ],
        'abilities': ['Six', 'Palm', 'Patient', 'Crit', 'Vivify', 'Twin', 'Shield',
                      'Renewing Mist', 'Risen', 'Wings', 'Deeper', 'Burst', 'Echo',
                      'Cocoon', 'Wheel'],
        'icons': [],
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
            'Each echo also shields your vowed ally for 75% of your power for 4 sec, and heals for 360% of your power '
            'instead of 420%. Its strike stays at 15%.',
            'The echo strikes your marked enemy for 80% of your power and heals for 315%. Each strike also burns the '
            'marked enemy for 50% of your power as Fire damage over 6 sec.',
            'The echo runs in a line from your vowed ally to your marked enemy, healing up to 3 allies and striking '
            'every enemy along it for 70% each. A lone marked enemy takes the full strike.',
            'Each echo also heals up to 2 more allies near your vow for 25% of its heal each.',
            'Each echo leaves holy ground 4 yards around your vowed ally for 4 sec. Every second it heals the most '
            'injured ally standing in it for 30% of your power.',
            "The echo's strike deals 50% more as an extra Dawnfire hit, and the most injured ally near your vow is "
            'healed for what that extra hit dealt.',
            'Casting Dawn Vow again on the ally already vowed makes your next echo within 6 sec heal one more ally for '
            '40% of its heal.',
            'Holy Shock leaves an afterimage on your vowed ally for 6 sec: the next echo after it goes off a second '
            'time at 30% strength.',
            'Moving your Dawn Vow to a different ally heals them for 90% of your power.',
            'Once you or your vowed ally have moved 8 yards since the last echo, the next echo heals one more ally '
            'for 40% of its heal (the most injured again if no one else is hurt).',
            'Every echo that strikes your marked enemy makes its Dawn Mark last 2 sec longer (up to 6 sec more per '
            'mark).',
            'The first Judgment, Crusader Strike or Holy Shock on an enemy without your Dawn Mark sends an echo even '
            'within the 3 sec limit, once every 6 sec.',
        ],
        'abilities': [
            'Heal',
            'Strike',
            'Both',
            'Aegis',
            'Sunfire',
            'Path',
            '2 more',
            'Ground',
            'Dawnfire',
            'Vow again',
            'Holy Shock',
            'Vow',
            '8 yards',
            'Longer mark',
            'First strike',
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
        'core': '**Mind Flay** raises a **Hollow Acolyte** for 20 sec (up to **6**): it casts **Hollow Bolt** at your '
                'target every **1.5 sec**, **10% more** for each of your damage over time effects there. **Mind '
                'Blast** leads their **Sermon**: each casts Mind Blast too and starts its 20 sec over. **Shadow Word: '
                'Death** performs **Last Rites**: every acolyte detonates on the target.',
        'slots': ['Congregation', 'Sermon', 'Rites'],
        'asks': ['How your acolytes stand', 'How they answer Mind Blast', 'What Last Rites does'],
        'texts': [
            'Up to 8 acolytes stand at once instead of 6.',
            'Your acolytes cast Hollow Bolt every 1 sec instead of 1.5, but last 15 sec instead of 20.',
            "Each acolyte's Hollow Bolt deals 4% more damage for each other acolyte standing.",
            'Mind Flay raises 2 acolytes instead of 1, but their Hollow Bolts deal 15% less damage.',
            'Your acolytes stay where they were raised instead of following you, reach enemies 10 yards farther, and '
            'their Hollow Bolts deal 20% more damage.',
            'Your acolytes cast their Sermon all at once, and it deals 25% more damage.',
            'Each acolyte casts its Sermon at a different enemy carrying one of your damage over time effects, your '
            'target first. Acolytes left over cast at your target.',
            'Instead of Mind Blast, each acolyte screams in a line through your target, hitting every enemy along it '
            "for 80% of the Sermon's damage.",
            "For 6 sec after a Sermon, your acolytes' Hollow Bolts deal 30% more damage.",
            "Each acolyte in a Sermon takes 0.5 sec off Mind Blast's cooldown, up to 3 sec.",
            "An acolyte whose time runs out detonates on its enemy for half of Last Rites' damage.",
            'Last Rites heals you for 5% of your maximum health for each acolyte sacrificed.',
            'Last Rites spares your 2 newest acolytes.',
            'Last Rites deals its full damage to every other enemy within 12 yards instead of half within 8.',
            "Last Rites finishes Mind Blast's cooldown, and your next Mind Flay raises 3 acolytes.",
        ],
        'abilities': [
            'Eight',
            'Faster',
            'Fervor',
            'Two',
            'Haunt',
            'Unison',
            'Spread',
            'Scream',
            'Litany',
            'Quicker',
            'Last Word',
            'Heal',
            'Spare two',
            'Wider',
            'Communion',
        ],
        'icons': [],
    },
    31: {
        'core': 'A **sun** turns over you: **Dawn** and **Dusk**, 8 sec each, with a 2 sec **Eclipse** between. '
                '**Dawn**: Fire **25%** more, **Fireball** 20% faster, Fireball and Fire Blast **sear** enemies near '
                'their target for 15%. **Dusk**: Frost **25%** more, **Frostbolt** 20% faster, Frostbolt and Ice '
                'Lance strike again as **Moonfrost** for 30%. The first spell in the **Eclipse** **shatters** the sun '
                '(**90%** of spell power around its target) and its school picks the next half.',
        'slots': ['Dawn', 'Dusk', 'Eclipse'],
        'asks': ['What Dawn gives', 'What Dusk gives', 'What the Eclipse brings'],
        'texts': [
            'Each Fireball you cast at Dawn makes your next Fireball that Dawn deal 6% more, up to 30%.',
            'Your first Fireball each Dawn is instant.',
            'Dawn sears harder and wider: 18% of the hit, to every enemy within 10 yards of the target.',
            'Dawn mends you for 1% of your maximum health every second.',
            'Your Fire spells deal 35% more at Dawn instead of 25%.',
            'Moonfrost strikes for 45% of the hit instead of 30%.',
            'Your first Ice Lance each Dusk also strikes every other enemy within 8 yards of its target for its '
            'full damage.',
            'Moonfrost also bursts on every other enemy within 8 yards of its target for 25% of its damage.',
            'Dusk shields you for 10% of your maximum health for 8 sec as it begins.',
            'Your Frost spells deal 50% more at Dusk instead of 25%.',
            "The Eclipse lasts 3 sec and keeps both halves' 25% through it, and the first two spells you cast in it "
            'each shatter the sun.',
            'The shatter leaves burning ice 8 yards around it for 4 sec, dealing 12% of your spell power as Frost '
            'damage each second to every enemy in it.',
            'Every third shatter deals 100% more damage.',
            'The shatter leaves 3 shards orbiting you for 10 sec: each Fireball, Fire Blast, Frostbolt, Ice Lance or '
            'Frostfire Bolt that hits sends one at its target for 40% of your spell power.',
            'Frostfire Bolt deals 30% more, and when it shatters the sun the shatter deals 50% more.',
        ],
        'abilities': [
            'Kindle',
            'Fireball',
            'Wildfire',
            'Warmth',
            'Midsummer',
            'Deep Dusk',
            'Ice Lance',
            'Shatter',
            'Ward',
            'Midwinter',
            'Long',
            'Burning Ice',
            'Total',
            'Shards',
            'Frostfire Bolt',
        ],
        'icons': [
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 2 2 3 3 3 0-3-1-5 0-7Z',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 2 2 3 3 3 0-3-1-5 0-7Z',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 2 2 3 3 3 0-3-1-5 0-7Z',
            'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v3M12 19v3M2 12h3M19 12h3',
            'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v3M12 19v3M2 12h3M19 12h3',
            'M15 4a8 8 0 1 0 5 13 7 7 0 0 1-5-13Z',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 3v8M12 11 5 21M12 11l7 10',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M15 4a8 8 0 1 0 5 13 7 7 0 0 1-5-13Z',
            'M4 12a8 8 0 0 1 14-5l2-2v6h-6l2-2a5 5 0 0 0-9 3',
            'M12 3c2 4 6 6 6 11a6 6 0 0 1-12 0c0-3 2-5 3-7 1 2 2 3 3 3 0-3-1-5 0-7Z',
            'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v3M12 19v3M2 12h3M19 12h3',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M4 20 20 4',
        ],
    },
    32: {
        'core': '**Eviscerate** calls a **phantom assassin**: **0.6 sec** later it strikes for **290%** of '
                "Eviscerate's damage and sweeps every other enemy within 8 yards for 30% of that. Each strike makes "
                'your **Energy** regenerate **100%** faster for 8 sec and your next **combo point** ability cheaper. '
                'Reaching **5 combo points** marks your target so the phantom deals **25%** more.',
        'slots': ['Execution Style', 'Timing', 'Aftermath'],
        'asks': ['How the phantom strikes', 'When the phantom strikes', 'What follows its strike'],
        'texts': [
            "The phantom deals 30% more damage: 377% of Eviscerate's damage.",
            "The phantom strikes 3 times, 0.2 sec apart, for 334% of Eviscerate's damage in all. Each cut sweeps "
            'nearby enemies too.',
            "The phantom's sweep hits the other enemies for 40% of its strike (116% of Eviscerate's damage each) "
            'instead of 30%.',
            'A 5-combo-point Eviscerate calls a second phantom at another enemy within 10 yards. It strikes 0.6 sec '
            "later for 60% of the first phantom's strike and sweeps too.",
            'The phantom deals 50% more to an enemy below 35% health.',
            'The phantom strikes 0.1 sec after Eviscerate instead of 0.6, and its Energy surge lasts 12 sec instead '
            'of 8.',
            "The phantom waits 2 sec instead of 0.6, then strikes 30% harder: 377% of Eviscerate's damage.",
            "Instead of striking, the phantom opens a bleed: 348% of Eviscerate's damage over 4 sec, on its sweep "
            'targets too. A new bleed refreshes the old one rather than stacking.',
            '3 sec after its strike, the phantom strikes its target once more for 40% of its first strike, without '
            'the sweep.',
            'A phantom strike makes your next ability that gives a combo point within 6 sec give 1 more.',
            'If its target dies before the phantom strikes, it strikes the nearest enemy within 10 yards instead.',
            'Each phantom strike gives you 30% more movement speed for 3 sec.',
            'Your 5-combo-point mark makes the phantom deal 40% more instead of 25%, and lasts 10 sec instead of 6.',
            'A phantom strike heals you for 3% of your maximum health for each enemy it hits, 12% at most. Once '
            'every 6 sec.',
            'A phantom strike makes your next Eviscerate within 6 sec deal 20% more, and so its phantom too.',
        ],
        'abilities': [
            'Execute',
            'Cuts',
            'Cleave',
            'Twin',
            'Low health',
            'Fatal',
            'Ambush',
            'Bleed',
            'Again',
            'Tempo',
            'Follow',
            'Speed',
            '5 points',
            'Heal',
            'Eviscerate',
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
                'power and tears **every** other enemy near it for 90% as much. During **Bestial Wrath**, a beast '
                'joins every second.',
        'slots': ['Spectral Beast', 'The Hunt', 'Final Attack'],
        'asks': ['How the beasts bite', 'How the pack hunts', 'What a beast does as it fades'],
        'texts': [
            'Spectral Beasts bite and tear 25% harder.',
            "A beast's tear reaches enemies within 8 yards instead of 5 and deals 100% of its bite instead of 90%.",
            'Each bite and tear also makes its enemy bleed for 10% of it every second for 4 sec. A new bleed '
            'refreshes the old one rather than stacking.',
            "A beast's bite deals 50% more to your pet's enemy instead of 15%.",
            'Each other Spectral Beast hunting the same enemy makes a beast bite it 5% harder, 25% at most.',
            'Spectral Beasts bite the first enemy they were sent at 20% harder (they still hunt on when it dies).',
            "Spectral Beasts hunt for 14 sec instead of 10, and Bestial Wrath's beasts for 6 sec instead of 4.",
            'Multi-Shot hits every enemy, sending a beast at each.',
            "Multi-Shot's stronger next bite deals 80% more instead of 20%.",
            "Kill Command sends all your beasts to your pet's enemy, and each one's next bite there deals 30% more. "
            'Once every 6 sec.',
            "As a Spectral Beast's time runs out, it pounces for 150% of a bite, tearing nearby enemies too.",
            "As a Spectral Beast's time runs out, it bites 4 times in a quick flurry, each 40% of a bite and each "
            'tearing too.',
            "As a Spectral Beast's time runs out, Multi-Shot's cooldown drops by 1 sec.",
            "As a Spectral Beast's time runs out, it pounces on your pet's enemy for 45% of your ranged attack "
            'power, and every other enemy within 5 yards of it for half that.',
            "As a Spectral Beast's time runs out, it melts into your pet: your pet heals 8% of its maximum health "
            'and deals 10% more damage for 6 sec, stacking up to 3 times.',
        ],
        'abilities': [
            'Alpha',
            'Ravage',
            'Bleed',
            "Pet's enemy",
            'Pack',
            'Fixed',
            'Long Hunt',
            'Multi-Shot',
            'Multi-Shot',
            'Kill Command',
            'Pounce',
            'Flurry',
            'Multi-Shot',
            "Pet's enemy",
            'Your pet',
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
        'core': '**Pressure**: your Arcane damage is up to **60%** higher as your mana falls, all of it at **20%** '
                'mana or less. **Arcane Blast** burns **4%** of your maximum mana, **1.5%** more for each of its '
                'stacks. **Arcane Missiles** is free; at **20%** or less it deals **30%** more and each missile '
                'gives **3%** back (never above 20%). Arcane Blast and Arcane Missiles deal **20%** more. Evocation '
                'becomes **Mind Unbound** (1 min): all your mana back, **10 sec** of free Arcane spells and instant '
                'Arcane Blasts that echo for **100%**.',
        'slots': ['Pressure', 'Steering', 'Unbound'],
        'asks': ['How Pressure builds', 'How you steer your mana', 'What Mind Unbound does'],
        'texts': [
            'Pressure reaches its full 60% at 40% mana instead of 20%.',
            'At 10% mana or less, Pressure gives 20% more on top (80% in all).',
            'At 10% mana or less, Arcane Blast burns no mana: each cast costs 4% of your maximum health instead (not '
            'below 35% health).',
            'Falling to 20% mana or less fires a free 5-missile Arcane Missiles volley at your target, with the '
            "bottom's bonus and mana return. Once every 20 sec.",
            'Below 50% mana, Arcane Blast casts 20% faster.',
            'Each Arcane Missile also hits another enemy within 8 yards of its target for 40% of its damage.',
            'At 3 or more stacks, Arcane Blast also strikes every other enemy within 8 yards of its target for 35% '
            'of its damage.',
            'Above 20% mana, Arcane Missiles deals 15% more and each missile burns 2% of your maximum mana.',
            'Arcane Blast burns 2% more of your maximum mana for each of its own stacks (3.5% in all) and deals 8% '
            'more for each of them.',
            'At the bottom, each Arcane Missile gives 4% of your maximum mana back instead of 3%.',
            'Mind Unbound lasts 15 sec instead of 10.',
            "Mind Unbound's echoes deal 150% of Arcane Blast's damage instead of 100%.",
            'Falling to 10% mana or less in combat while Mind Unbound is ready unleashes it on its own (its cooldown '
            'starts).',
            'As Mind Unbound ends, it collapses on your target: 150% of your spell power as Arcane damage to it and '
            'every enemy within 10 yards.',
            "Each Arcane Missiles channel you finish at 20% mana or less takes 5 sec off Mind Unbound's cooldown.",
        ],
        'abilities': [
            'Descent',
            'Brink',
            'Overdraw',
            'Reserve',
            'Focus',
            'Split',
            'Ripple',
            'Spiral',
            'Heavy',
            'Rest',
            'Long',
            'Perfect',
            'Unbidden',
            'Collapse',
            'Rush',
        ],
        'icons': [
            'M4 4l16 16M14 20h6v-6',
            'M3 20h18M6 20l6-14 6 14',
            'M12 21s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.5-7 10-7 10Z',
            'M12 3v12M7 10l5 5 5-5M5 21h14',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 3v6M12 15v6M3 12h6M15 12h6M6 6l3 3M15 15l3 3',
            'M3 12h4l3-7 4 14 3-7h4',
            'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11Z',
            'M12 3v14M6 11l6 6 6-6M4 21h16',
            'M6 4h12v4l-4 4 4 4v4H6v-4l4-4-4-4Z',
            'M12 7v5l3 3M12 3a9 9 0 1 0 0 18',
            'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2Z',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12h.01',
            'M4 18l6-6-6-6M12 18h8',
        ],
    },
    35: {
        'core': '**Frostbolt** looses **2 Icicles** at its target and adds **2 Splinters** to your crown, **4** on a '
                'critical strike; with the crown full, it looses **2 more Icicles** instead. **Ice Lance** looses '
                'the crown: an **Icicle** for each Splinter, **40%** of your power each, and each **shatters** onto '
                'every enemy near its target. A full crown makes your next **Frostbolt instant**. The crown refills '
                'itself out of combat.',
        'slots': ['Formation', 'Winter', 'Arctic Force'],
        'asks': ['What fills the crown', 'How your Icicles strike', 'What a full crown does'],
        'texts': [
            'Ice Lance with fewer than 5 Splinters keeps them: instead it adds 3 Splinters and looses 3 Icicles at '
            'its target, 10% of your power each.',
            'Each Icicle a Frostbolt forms adds a Splinter when it strikes.',
            'A critical Frostbolt forms 4 Icicles instead of 2.',
            'A Frostbolt that hits also forms an Icicle over one other enemy within 8 yards: 1 sec later it strikes '
            "that enemy for 20% of the Frostbolt's damage and adds a Splinter.",
            'Frostbolt casts 0.1 sec faster for every 3 Splinters in your crown (0.5 sec faster at 15).',
            "Frostbolt's Icicles deal 50% more: 30% of the Frostbolt's damage each.",
            "Your other Icicles shatter too, not only the crown's: each also hits every other enemy within 8 yards "
            'for 35% of its damage. With no other enemy that close, it deals 30% more instead.',
            'Your Icicles and shatters slow their enemy by 20% for 3 sec and deal 25% more to a slowed enemy.',
            'Your Icicles leave Frostbite for 6 sec, stacking up to 5 times: your Frostbolt and Ice Lance deal 10% '
            'more to that enemy for each stack (50% more at 5).',
            'A critical Frostbolt freezes its target for 2 sec (bosses are slowed by 50% instead). Your Icicles and '
            'shatters deal double damage to a frozen enemy, and 50% more to one below 35% health.',
            "The crown's Icicles deal 50% more: 60% of your power each.",
            "The crown's shatters deal 60% more: 19% of your power onto every enemy near the target.",
            'Loosing a full crown freezes the ground under the target for 6 sec: enemies within 8 yards take 15% of '
            'your power every second and are slowed by 50%.',
            'After you loose a full crown, the next one starts with 5 Splinters.',
            'Loosing a full crown makes your next 3 Frostbolts instant instead of 1, and each adds 4 Splinters.',
        ],
        'abilities': [
            'Ice Lance',
            'Icicles',
            'Frostbolt',
            'Frostbolt',
            'Frostbolt',
            'Frostbolt',
            'Icicles',
            'Icicles',
            'Frostbite',
            'Shatter',
            'Crown',
            'Shatters',
            'Crown',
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
        'core': '**Fireball** and **Fire Blast** build **Kindling** (**10**); **Pyroblast** spends it for **10%** '
                'more each, and at full Kindling calls the **Phoenix** to dive for as much again. Fire Blast holds '
                '**2 charges**; a crit gives **Hot Streak**. **Combustion** becomes **Rise of the Phoenix**: **12 '
                'sec** of sure crits and full Kindling, every Pyroblast a Phoenix, then the **Phoenix Wake**: **50%** '
                'of what you dealt.',
        'slots': ['Kindling', 'Pyroblast', 'Rise'],
        'asks': ['How you build Kindling', 'What your Pyroblasts do', 'How the Rise plays'],
        'texts': [
            'Fire Blast holds 4 charges instead of 2.',
            'You hold up to 15 Kindling instead of 10 (150% more for a full Pyroblast).',
            'Fireball and Fire Blast give twice the Kindling on an enemy above 80% health.',
            'Pyroblast spends only half your Kindling: the rest stays for the next.',
            'A critical Fire Blast gives 3 Kindling more.',
            'A second, smaller Phoenix dives a moment after the first, for half its damage.',
            'The Phoenix sears its target for 8 sec: your Pyroblasts deal 25% more to it.',
            'Each Pyroblast gives you back a Fire Blast charge.',
            "The Phoenix's dive sets its target burning for 40% of the dive more over 6 sec.",
            'A critical Pyroblast leaves you 5 Kindling (not in Rise of the Phoenix).',
            'Rise of the Phoenix lasts 18 sec instead of 12.',
            'The Phoenix Wake deals 75% of the damage you dealt in the window instead of 50%.',
            "Each critical Pyroblast takes 10 sec off Rise of the Phoenix's cooldown.",
            'An enemy that falls in Rise of the Phoenix sends its Wake on to the nearest enemy at once, and the '
            'window lasts 4 sec longer (3 times at most).',
            'In Rise of the Phoenix, each Pyroblast also strikes every other enemy within 8 yards of its target for '
            '60% of its damage.',
        ],
        'abilities': [
            'Charges',
            'Heart',
            'Firestarter',
            'Lingering',
            'Fuel',
            'Twin',
            'Talon',
            'Pyromaniac',
            'Burn',
            'Heat Wave',
            'Longer',
            'Fury',
            'Reborn',
            'Ashes',
            'Cinders',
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
        'core': '**Arcane Blast** gives an **Astral Charge** (up to **5**), a finished **Arcane Missiles** 1, each a '
                'small **Star** circling you. **Arcane Barrage** spends them: **25% more** damage each, and **50%** '
                'of its damage to every other enemy within 8 yards, and **2%** of your maximum mana back each. At '
                '**5**, it leaves a **Starburst** on its target: **25%** to every enemy within 10 yards 2 sec later. '
                'In **Arcane Power** (taught if you lack it), Barrage is **fully charged** and spends nothing.',
        'slots': ['Charging', 'Barrage', 'Arcane Power'],
        'asks': ['How you charge', 'What Arcane Barrage does with them', 'What Arcane Power adds'],
        'texts': [
            'You can hold up to 7 Astral Charges instead of 5.',
            'An Arcane Blast with no charges gives 2 instead of 1.',
            'At full charges (or in Arcane Power), Arcane Blast deals 20% more damage.',
            'A finished Arcane Missiles channel gives 2 charges instead of 1.',
            'Your charges never fade while you are in combat.',
            "Arcane Barrage's cleave deals 75% of its damage instead of 50%, within 10 yards instead of 8.",
            'Arcane Barrage no longer cleaves, but deals 40% more for each charge instead of 25%.',
            "The Starburst deals 40% of the Barrage's damage instead of 25%.",
            'For each charge it spends, Arcane Barrage also looses a Star Bolt at another enemy within 15 yards of '
            'its target for 25% of its damage.',
            "Arcane Barrage's cleave leaves a Star Field for 6 sec: each second, every enemy within 8 yards takes 6% "
            "of the Barrage's damage.",
            "In Arcane Power, each Arcane Blast that hits resets Arcane Barrage's cooldown.",
            'When Arcane Power ends, you gain full Astral Charges.',
            "In Arcane Power, Arcane Barrage's cleave deals 100% of its damage.",
            "Each Arcane Barrage that spends 5 charges or more takes 5 sec off Arcane Power's cooldown.",
            'In Arcane Power, Arcane Barrage costs no mana.',
        ],
        'abilities': [
            'Deep',
            'Quick',
            'Overcharge',
            'Missile',
            'Steady',
            'Wide',
            'Focused',
            'Starburst',
            'Ricochet',
            'Field',
            'Endless',
            'Afterglow',
            'Empowered',
            'Recharge',
            'Free',
        ],
        'icons': [
            'M4 18 20 6M14 6h6v6',
            'M5 5h14v14H5Z',
            'M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0M12 3a9 9 0 0 1 9 9',
            'M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M3 12h4M17 12h4M12 3v4M12 17v4',
            'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2Z',
            'M3 12h18M7 8l-4 4 4 4M17 8l4 4-4 4',
            'M12 4 21 20H3Z',
            'M4 20 20 4M4 20h.01M20 4h.01',
            'M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
            'M12 2 23 21H1Z',
            'M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3',
            'M3 17c3-3 6-3 9 0s6 3 9 0M12 4v8',
            'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12h.01',
            'M4 12a8 8 0 0 1 14-5M20 12a8 8 0 0 1-14 5M18 3v4h-4M6 21v-4h4',
            'M13 2 4 14h7l-1 8 9-12h-7Z',
        ],
    },
    38: {
        'core': '**Prayer of Mending** places a **Guiding Star** on its target for **12 sec**: it heals them every '
                '**2 sec** for **135%** of a Prayer of Mending, each heal **10%** stronger than the last (up to '
                '**30%**). Only **Greater Heal** on another ally moves it there; on the bearer it heals **15%** '
                'more.',
        'slots': ['Radiance', 'Guidance', 'Farewell'],
        'asks': ["What the star's heals do",
                 'What your other heals do with the star',
                 'What the star does when it ends'],
        'texts': [
            'Star heals heal 30% more.',
            'Each star heal also heals the most injured other ally within 10 yards of the bearer for 50% of it.',
            "Once the star's growth is at its maximum, each star heal also shields the bearer for 50% of that heal "
            'for 6 sec.',
            'Star heals on a bearer below 35% health heal 40% more.',
            'Each star heal also leaves a glow on its bearer that heals 20% of it over 4 sec. The next star heal '
            'refreshes the glow rather than stacking.',
            "The star's growth goes up to 60% instead of 30% (six heals in a row).",
            "Greater Heal on the star's current bearer makes the star heal them at once, without delaying its next "
            'regular heal. Once every 4 sec.',
            'Every third star heal also heals the most injured ally within 15 yards of the bearer for the same '
            'amount. If the bearer dies, the star moves to that ally instead of fading.',
            'When Greater Heal moves the star, it streaks to the new bearer and heals up to 3 injured allies within '
            '10 yards of the old bearer for 50% of a star heal.',
            "Moving the star keeps its growth instead of starting it over, and the move's shield is 25% stronger.",
            "When the star's 12 sec run out, it heals its bearer at once for 2.5 star heals, at their grown size.",
            "When the star's 12 sec run out, it leaves Afterglow on its bearer: 3.25 star heals, at their grown "
            'size, spread over 8 sec.',
            "When the star's 12 sec run out, it shields its bearer for 2.5 star heals, at their grown size, for 6 "
            'sec, and they move 30% faster for 3 sec.',
            "When the star's 12 sec run out, it bursts: it heals its bearer and every injured ally within 10 yards "
            'of them for 1 star heal each, at its grown size.',
            "When the star's 12 sec run out, it heals its bearer for 1.5 star heals, at their grown size, and your "
            'next Greater Heal within 8 sec is instant and heals 30% more.',
        ],
        'abilities': [
            'Steady',
            'Shared',
            'Shelter',
            'Desperate',
            'Lingering',
            'Rising',
            'Greater Heal',
            'Seeking',
            'Trail',
            'Passage',
            'Benediction',
            'Afterglow',
            'Grace',
            'Starburst',
            'Greater Heal',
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
        'core': 'Each **Starfire** that hits calls a **lunar owl**: 1 sec later it dives on that enemy for **75%** '
                "of the Starfire's damage, hits **every** other enemy near it for 30% of that, and leaves **Moonlit "
                'Prey**. **Starfire** on Moonlit Prey calls the owl back for **30%** of your Arcane spell power.',
        'slots': ['Guardian', 'Descent', 'Blessing'],
        'asks': ['What kind of owl comes', 'When and where the owls strike', 'What the owls give you'],
        'texts': [
            "Owls deal 20% more to the enemy they dive on: 90% of the Starfire's damage. Their hits on nearby "
            'enemies are unchanged.',
            'Each dive strikes the other enemies within 6 yards for 35% of its damage instead of 30%.',
            'Each owl strikes 3 times, 1 sec apart, for 40% of its damage each (120% in all). Every strike hits '
            'nearby enemies; only the first lays Moonlit Prey. The last makes your next Starfire within 5 sec cost '
            '20% less mana.',
            'Every fourth Starfire calls a Sentinel instead of an owl: it strikes that enemy at once, after 3 sec '
            "and after 6 sec, each for 45% of an owl's damage, following it.",
            'An owl whose target dies before it dives does not fade: it dives on the nearest enemy within 10 yards '
            'instead, 20% harder.',
            'Owls dive 0.1 sec after Starfire instead of 1 sec. Each owl makes your next Starfire within 5 sec cast '
            '10% faster.',
            'Owls wait 3 sec instead of 1, then dive for 20% more damage.',
            'Your owls hold until 3 are waiting, or 4 sec after the first, then dive together, each 20% harder.',
            "An owl's dive deals 40% more to an enemy below 35% health.",
            'The return strike also deals 15% of your Nature spell power to every other enemy within 6 yards.',
            'Each owl strike wounds its target for 60% of that strike again over 6 sec. A new wound adds to what is '
            'left of the last.',
            'Every third owl makes your next Starfire within 5 sec instant, and you move 20% faster for 5 sec.',
            "The return strike also calls an owl that dives on that enemy for 50% of the Starfire's damage, and "
            'makes your next Starfire on it within 5 sec deal 15% more.',
            'Moonlit Prey also makes its enemy take 10% more damage from your Starfire and your owls until it is '
            'used up.',
            'Every second owl dives twice: a second full dive 0.5 sec after the first.',
        ],
        'abilities': [
            'Pierce',
            'Wings',
            'Flock',
            'Sentinel',
            'Watchful',
            'Swift',
            'Vigil',
            'Gather',
            'Talons',
            'Sun',
            'Wound',
            'Guide',
            'Twin Moons',
            'Hunted',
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
                'spell power (**90%** to every other enemy near it) and leaves **Moonlight**. **Wrath** on Moonlight '
                '**flares** for **40%** of your Nature spell power (**75%** to every other enemy near it) and leaves '
                'Sunlight again.',
        'slots': ['Collision', 'Alignment', 'Flare'],
        'asks': ['What the collision does', 'What changes between your casts', 'What the flare does'],
        'texts': [
            'The collision deals 40% more: 140% of your Arcane spell power.',
            "The collision's and the flare's hits on nearby enemies deal 30% more and reach 12 yards instead of 8.",
            'Instead of hitting at once, the collision ruptures each enemy it strikes for 150% of that hit over 6 '
            "sec. A new rupture adds to what is left of the last. A flare on a ruptured enemy deals the rupture's "
            'next second of damage at once.',
            'A collision that crits also fires 3 shards at random enemies within 12 yards, each for 20% of the '
            "collision's damage.",
            '2 sec after a collision, an aftershock hits every enemy within 8 yards of its target for 30% of the '
            "collision's damage.",
            'Sunlight and Moonlight last 22 sec instead of 18. Each full second Sunlight was on an enemy adds 5% to '
            'the collision on it, up to 25%.',
            "The collision leaves Moonlight for 6 sec on the nearby enemies it hits that carry no mark. Your flare's "
            'hit on a nearby enemy with Moonlight deals 80% more and uses up that Moonlight.',
            'Each flare makes your next Wrath or Starfire within 5 sec cast 40% faster.',
            'When Wrath leaves Sunlight, it also lays Sunlight for 9 sec on the nearest unmarked enemy within 8 '
            'yards, once every 6 sec. It still counts toward the 5-mark cap.',
            'When an enemy with your Sunlight or Moonlight dies, its mark jumps, with the time it had left, to the '
            'nearest unmarked enemy within 10 yards.',
            'The flare deals 80% more: 72% of your Nature spell power.',
            'Each flare makes your next Starfire within 5 sec cast 50% faster and cost 20% less mana.',
            'Each flare leaves a field for 4 sec: each second, every enemy within 6 yards of it takes 12% of your '
            'Arcane spell power. Up to 4 fields can be out at once.',
            "Each flare scorches its target for 50% of the flare's damage as Nature damage over 6 sec. A new scorch "
            'adds to what is left of the last.',
            'Every third flare also sets off a collision on its target (nearby hits included), without using up or '
            'leaving Sunlight or Moonlight.',
        ],
        'abilities': [
            'Align',
            'Skies',
            'Rupture',
            'Shards',
            'Aftershock',
            'Twilight',
            'Crossed',
            'Orbit',
            'Chorus',
            'Shared',
            'Return',
            'Dominance',
            'Eventide',
            'Scorch',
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
                'absorbed, on **every** enemy in front of you. The guard stays up.',
        'slots': ['Impact', 'Guard', 'Resolve'],
        'asks': ['What the impact does', 'How the guard grows and protects', 'What the impact gives back'],
        'texts': [
            'The impact deals 30% more damage.',
            'The impact deals 10% more for each enemy it strikes past the first (50% more at most).',
            'Maul no longer releases the impact. It comes on its own when the guard is used up or runs out, deals 25% '
            'more, and counts everything the guard absorbed.',
            'Each main-hand swing during the guard (Maul included) makes the impact deal 4% more, up to 24%.',
            'The impact leaves the ground shaking in its cone for 4 sec: each second, enemies there take 10% of your '
            'attack power and are slowed by 30%.',
            'Main-hand swings during the guard add 3% of your maximum health to it instead of 1.5%, up to 27% per '
            'guard.',
            'The guard absorbs 20% more when raised: 57.6% of your maximum health.',
            "An enemy with Ursoc's Mark deals you 11% less damage instead of 5%.",
            "The impact makes each enemy it hits bleed for 30% of the impact's damage over 6 sec. Maul on a bleeding "
            'enemy refreshes its bleed.',
            'The first time a guard is used up before it runs out, it reforms at 12% of your maximum health for 6 '
            'sec.',
            'The impact causes 50% more threat.',
            'The impact heals you for 30% of the damage the impact deals, up to 9% of your maximum health.',
            'After the impact, your next Maul within 6 sec deals 20% more damage.',
            'When the guard ends, you heal for 30% of everything it absorbed over 6 sec, up to 18% of your maximum '
            'health.',
            'While the guard is up, standing still for 2 sec makes you take 8% less damage until you move or the '
            'guard ends.',
        ],
        'abilities': [
            'Crush',
            'Pack',
            'Maul',
            'Paws',
            'Quake',
            'Rolling',
            'Hide',
            'Challenge',
            'Rend',
            'Mantle',
            'Roar',
            'Force',
            'Maul',
            'Hibernate',
            'Rooted',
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
            'Pistol Shot spreads in a cone: every other enemy in front of you, as far as 10 yards past its target, '
            'take half its damage.',
            'The powder explosion Broadside loads deals 60% more.',
            'A Pistol Shot that crits ricochets to one other enemy within 10 yards for 60% of its damage.',
            'The Sabre Slash after a Pistol Shot deals 30% more instead of 15%.',
            'Broadside while Opening Shot is ready makes your next Pistol Shot deal 15% more per combo point instead '
            'of 10% (up to 75%).',
            'Broadside loads 2 powder explosions instead of 1, and they wait 16 sec instead of 8: each of your next 2 '
            'Pistol Shots explodes.',
            'Pistol Shot on an enemy below 35% health deals 40% more and makes your next Sabre Slash within 6 sec '
            'deal 15% more.',
            'Broadside spent with 5 combo points fires a fourth blast.',
            'Every second Sabre Slash that hits readies Opening Shot, instead of every third.',
            'Pistol Shot makes you move 25% faster for 4 sec.',
            'Pistol Shot gives back its 10 Energy, once every 6 sec.',
            'After you dodge or parry, your next Pistol Shot within 6 sec needs no Opening Shot and heals you for 4% '
            'of your maximum health. Once every 10 sec.',
            'Pistol Shot makes your next Pistol Shot within 12 sec deal 25% more damage.',
        ],
        'abilities': [
            'Caliber',
            'Gunslinger',
            'Scatter',
            'Flame',
            'Ricochet',
            'Steel',
            'Eyes',
            'Loaded',
            'Coup',
            'Fourth',
            'Draw',
            'Run',
            'Efficient',
            'Riposte',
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
        'core': '**Stormbringer**: your swings can reset **Stormstrike** (**20%**). **Molten Charge**: '
                'Stormstrike makes your next **Lava Lash** deal **40%** more. **Magma Surge**: your swings on an '
                'enemy you Stormstruck can reset Lava Lash (**10%**). **Eruption**: Lava Lash on an enemy you '
                'Stormstruck hits enemies near it for **55%** of your attack power. **Discharge**: after Stormstrike, '
                'your melee abilities also strike with a discharge.',
        'slots': ['Stormstrike', 'Lava Lash', 'Storm'],
        'asks': ['What Stormstrike does', 'What Lava Lash does', 'What the resets and strikes give you'],
        'texts': [
            'Stormstrike becomes Thunderbomb: you throw a bomb at an enemy up to 20 yards away that bursts 1 sec '
            'later for 65% of your weapon damage as Nature damage to every enemy within 8 yards. Each enemy hit '
            'counts as hit by Stormstrike, and Stormbringer resets it.',
            'Stormstrike unleashes 3 discharges on its target at once, outside the once-a-second limit.',
            'Stormstrike deals 100% more damage when no other enemy is within 8 yards of its target.',
            'Stormstrike strikes its target twice more, 1 sec apart, each for 40% of its damage as Nature damage.',
            "Stormbringer's chance is 45% instead of 20%.",
            'Lava Lash becomes Magma Breaker: 35% of your weapon damage as Fire damage to every enemy in a 10-yard '
            'cone in front of you. Molten Charge and Eruption apply to every enemy it hits that you hit with '
            'Stormstrike in the last 8 sec.',
            'Eruption brands every enemy it hits as hit by Stormstrike for 8 sec, so your next Lava Lash on any of '
            'them erupts again.',
            'Lava Lash burns its target for 40% of your attack power as Fire damage over 6 sec, and each other enemy '
            'its Eruption hits for a quarter of that. A new burn adds to what is left of the last.',
            "Magma Surge's chance is 20% instead of 10%, and a Lava Lash reset this way deals 60% more.",
            "Lava Lash deals your last Stormstrike's damage again as Fire damage to its target, and 40% of that to "
            'each other enemy its Eruption hits.',
            'Stormstrike and Lava Lash raise a storm around you for 16 sec: every 2 sec it deals 8% of your attack '
            'power as Nature damage to every enemy within 8 yards.',
            'Each time you follow Stormstrike with Lava Lash, or Lava Lash with Stormstrike, you gain a stack of '
            'Tempo for 10 sec: 4% more damage each, up to 5 stacks.',
            'Each time Stormbringer or Magma Surge resets Stormstrike or Lava Lash, your melee attack speed rises by '
            '40% for 6 sec.',
            'Each time Stormbringer or Magma Surge resets Stormstrike or Lava Lash, you gain a Thunderhead. At 3, '
            'your next Stormstrike or Lava Lash also blasts every enemy within 8 yards for 60% of your attack power '
            'as Nature damage.',
            'Each discharge also strikes every other enemy within 8 yards of its target for half its damage.',
        ],
        'abilities': [
            'Replaces',
            'Static',
            'Lone',
            'Echo',
            '45%',
            'Breaker',
            'Brand',
            'Burn',
            'Hot Hand',
            'Echo',
            'Storm',
            'Stacks',
            'Ride',
            'Thunderhead',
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
        'core': '**Fire Blast** works in Cat Form: on your **Rake** or **Rip** victim it ignites **Cinder '
                'Wound**, **70%** of your attack power plus **100%** of your spell power as Fire over **6 sec**. '
                '**Rake** and **Rip** feed it. Igniting it turns your next **Claw** into **Blazing Strike** or your '
                'next **Swipe** into **Fiery Explosion**.',
        'slots': ['Ignition', 'Claws', 'Instinct'],
        'asks': ['What the wound or Blazing Strike adds', 'How the fire spreads and bites', 'What the fire gives back'],
        'texts': [
            'Cinder Wound deals 30% more damage.',
            'Blazing Strike hits every other enemy within 5 yards for half its damage, instead of one for its full '
            'damage. With no other enemy that close, its target takes 25% more.',
            'Cinder Wound deals 15% more damage.',
            'Blazing Strike on your Cinder Wound target makes the wound last 2 sec longer (up to 6 sec more for each '
            'wound).',
            'A Fire Blast that crits ignites a Cinder Wound 50% stronger.',
            'Fire Blast makes you move 20% faster for 4 sec, and your next Blazing Strike or Fiery Explosion within 6 '
            'sec gives you 10 Energy back.',
            "Rake on your Cinder Wound also deals the wound's next 2-sec hit at once. The wound loses that hit, so it "
            'deals the same damage, sooner.',
            "Fire Blast's wound copy reaches every enemy within 8 yards that has none, instead of one.",
            'Fiery Explosion also leaves Blazing Bleed on every enemy it hits.',
            'Swipe with an enemy that has your Cinder Wound within 8 yards copies half of what is left of it to one '
            'more enemy within 8 yards of that one, once every 8 sec.',
            'Igniting a Cinder Wound gives you 10 Energy, once every 8 sec.',
            'Blazing Strike deals 40% more damage to its target, as extra Fire damage.',
            'When a Cinder Wound runs out on a living enemy, it deals 20% of your attack power as Fire damage to it.',
            'Each hit of your Cinder Wound heals you for 15% of its damage, up to 2% of your maximum health per hit.',
            'Rake on your Cinder Wound target makes your next Blazing Strike within 6 sec deal 30% more damage, as '
            'extra Fire damage.',
        ],
        'abilities': [
            'Cinder',
            'Flame Shock',
            'Living',
            'Kindled',
            'Flashpoint',
            'Rush',
            'Smolder',
            'Pounce',
            'Rend',
            'Swipe',
            'Renewal',
            'Claws',
            'Scar',
            'Cauterize',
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
        'core': '**Icy Touch**, in Cat Form too, lays **Frozen Prey** on an enemy for 16 sec; your next '
                '**Shred** or **Mangle** on it shatters it for **200%** of your attack power as Frost. A shatter from '
                'Mangle leaves **Frozen Wound**. A second **Icy Touch** makes the shatter **15%** stronger; each '
                'shatter turns your next **Claw** into **Frostfang Strike**.',
        'slots': ['Shatter', 'Hunt', 'Instinct'],
        'asks': ['What makes the shatter hit harder', 'What else feeds the hunt', 'What the shatter gives you'],
        'texts': [
            'The shatter deals 15% more damage.',
            'The shatter deals 45% more to an enemy below 35% health.',
            'The shatter also hits every other enemy within 8 yards of its target for 40% of its damage.',
            'A shatter uses up your Frost Fever on its enemy and deals all the damage it had left at once, plus 30%.',
            '3 sec after a shatter, a second shatter hits the same enemy for 30% of the first.',
            'Frozen Wound deals 100% more damage: 50% of your attack power over 6 sec.',
            'Shred on your Frozen Wound also deals 20% of your attack power as Frost damage, once every 3 sec.',
            'Frozen Prey lasts 24 sec instead of 16, and each full 4 sec it stays on its enemy adds 5% to its shatter '
            '(up to 20%).',
            'When a shatter uses up Frozen Prey, the nearest other enemy within 8 yards gets Frozen Prey for 8 sec, '
            'once every 12 sec.',
            'A shatter spreads your Frost Fever, with the time it has left, to every enemy within 8 yards that lacks '
            'it.',
            'A shatter also readies your next Swipe (whichever of Claw or Swipe comes first): it becomes Glacial '
            'Burst, 100% of your attack power as Frost damage to every enemy within 8 yards, each slowed by 50% for 4 '
            'sec. It does not shatter Frozen Prey.',
            'Shattering Frozen Prey gives you 8 Energy, once every 9 sec.',
            'Shattering slows the enemy by 30% for 3 sec, and your next Shred within 10 sec deals 30% more damage.',
            "Shattering heals you for 30% of the shatter's damage, up to 6% of your maximum health, once every 10 "
            'sec.',
            'Icy Touch makes you move 30% faster for 4 sec, and your next Shred or Mangle within 6 sec costs 5 less '
            'Energy.',
        ],
        'abilities': [
            'Fang',
            'Execute',
            'Claws',
            'Brittle',
            'Echo',
            'Rake',
            'Cold Blood',
            'Stalking',
            'Pack',
            'Rime',
            'Burst',
            'Recovery',
            'Shred',
            'Feast',
            'Pursuit',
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
            "The rune's own damage to linked enemies is 25% higher.",
            'Links last 15 sec instead of 10 and reach 30 yards instead of 20, and Crimson Strike deals 80% of your '
            'attack power instead of 55%.',
            'Crimson Communion deals 25% of your attack power as Shadow damage to every enemy it links, and each '
            'enemy past the first gives you 3 Rage (12 at most).',
            'When a linked enemy dies, its link jumps, with the time it had left, to every unlinked enemy within 8 '
            'yards of it.',
            'Blood Reclamation heals you for 27% of the damage instead of 22.5%.',
            'Blood Strike on a linked enemy also deals 35% of your attack power as Shadow damage to it over 4 sec. A '
            'new one adds what the last had left, up to twice a fresh one.',
            'Enemies hit by your Communion Pulse deal you 8% less magic damage for 4 sec.',
            'Blood Reclamation healing past your maximum health becomes an absorb for 6 sec, up to 6% of your maximum '
            'health.',
            'When Blood Strike sends a Communion Pulse, you get an absorb of 1% of your maximum health for each enemy '
            'it hits (4% at most) for 4 sec, once every 6 sec.',
            "Sanguine Recall's absorb starts at 15% of your maximum health instead of 9%, up to 21% instead of 15%.",
            "Sanguine Recall's cooldown is 14 sec instead of 18.",
            'Sanguine Recall deals 45% of your attack power to each link instead of 30%, and heals you for 6% of your '
            'maximum health.',
            "When Sanguine Recall's absorb is used up, it bursts for 25% of your attack power as Shadow damage to "
            'every linked enemy within 20 yards.',
            'Sanguine Recall also makes each linked enemy it hits deal you 8% less damage for 6 sec.',
        ],
        'abilities': [
            'Bond',
            'Court',
            'Veins',
            'Tithe',
            'Chain',
            'Feast',
            'Echo',
            'Weakness',
            'Overflow',
            'Pulse',
            'Throne',
            'Rapid',
            'Blood',
            'Burst',
            'Bulwark',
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
            'A command of a different Shock than your last one, given within 6 sec of it, is 25% stronger.',
            'Place Worldheart repeats your last command (if given within 10 sec) at half strength where the totem '
            'lands, once every 8 sec.',
            'Worldguard reduces damage taken by 11% instead of 8%. It still needs a shield equipped.',
            'Your commands reach 12 yards from the totem, and the Frost hold grows by 1.6% for each enemy held '
            'instead of 1% (9.6% at most).',
            "Place Worldheart's cooldown is 5 sec instead of 8, and placing the totem makes you move 25% faster for 3 "
            'sec; meanwhile enemies in your Frost hold deal you 10% less.',
            'Standing within 8 yards of your placed Worldheart while Worldguard is up gives you an absorb of 6% of '
            'your maximum health for 4 sec, once every 8 sec.',
            "Taking a hit worth more than 10% of your maximum health while Worldguard is up makes your next Shock's "
            'command within 6 sec 20% stronger, once every 8 sec.',
            'Lava Lash also repeats your last command at 60% strength, and repeats from Stormstrike and Lava Lash can '
            'come once every 4 sec instead of 6.',
            "Magma Lash's line deals 30% of your attack power each second instead of 20% and is 5 yards wide instead "
            'of 3.',
            'Lava Lash heals you for 4.5% of your maximum health, once every 4 sec.',
            'Stormstrike with the totem within 8 yards of you repeats your last command at 80% strength instead of '
            '60%.',
            'Each second your magma line hits at least one enemy, you get an absorb of 1.5% of your maximum health '
            'for 4 sec, added to what is left, up to 6%.',
        ],
        'abilities': [
            'Earth',
            'Flame',
            'Winter',
            'Ripple',
            'Echo',
            'Deepstone',
            'Wide',
            'Striding',
            'Heartstone',
            'Surge',
            'Resonant',
            'Molten',
            'Stone',
            'Totemic',
            'Emberline',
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
            'While bound, falling below 50% health gives you an absorb of 15% of your maximum health for 6 sec, once '
            'every 45 sec.',
            'While bound, each melee hit you take adds 50 armor for 10 sec, up to 10 times, feeding armor past the '
            'cap.',
            'Soul Siphon heals you for 6.75% of your maximum health each second instead of 3.75%.',
            'Each second of Soul Siphon also gives you an absorb of 3% of your maximum health for 3 sec, added to '
            'what is left of it, up to 9%.',
            'Soul Siphon no longer slows you and reaches 30 yards instead of 20, and its target deals you 20% less '
            'instead of 16%.',
            'Each second of Soul Siphon deals 15% more than the last and heals 0.75% more of your maximum health than '
            'the last.',
            "Covenant Lash on a Hollowed enemy takes 3 sec off Soul Siphon's cooldown and heals you for 1.5% of your "
            'maximum health, once every 3 sec.',
            'Dark Intercession reduces damage taken by 22% instead of 15%.',
            'During Dark Intercession, Covenant Lash hits the other enemies within 6 yards for 75% of its damage '
            'instead of 50%.',
            "Dark Intercession's cooldown is 24 sec instead of 30, and it heals you for 6% of your maximum health.",
            'During Dark Intercession, each enemy that hits you in melee is lashed for 15% of your spell power as '
            'Shadowflame damage, with extra threat, once every 2 sec per enemy.',
            "Covenant Lash takes 1 sec off Dark Intercession's cooldown, once every 4 sec. During Dark Intercession "
            'it gives you an absorb of 2% of your maximum health for 4 sec instead.',
        ],
        'abilities': [
            'Abyssal',
            'Nether',
            'Hunger',
            'Shell',
            'Ablative',
            'Deep',
            'Ward',
            'Unfettered',
            'Deepening',
            'Hollow',
            'Manifest',
            'Legion',
            'Petition',
            'Rebuke',
            'Petitioner',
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
            'A lash that crits also strikes the nearest enemy within 8 yards of its host that lacks your Corruption, '
            "for 30% of the host's damage, and puts your Corruption on it.",
            'Lashes deal 50% more to a host below 35% health.',
            'Rifts last 8 sec instead of 6, so each lashes 4 times.',
            'A Rift stays where it opened and lashes its host only while the host is within 20 yards of that spot. '
            'Each lash in a row deals 15% more than the last (45% more at most).',
            'Up to 4 Rifts can be open at once instead of 3.',
            'Each lash makes your Corruption on every enemy it hits last 1 sec longer (up to 6 sec more for each '
            'Corruption).',
            'A new Rift that Seed of Corruption opens lashes at once.',
            'Each lash also deals 50% of its damage again as Shadow damage over 6 sec to every enemy it hits.',
            'Every third lash of a Rift erupts for 27% of your spell power on every enemy within 8 yards of its host. '
            'If the host dies before then, it erupts for half.',
            'Each lash makes its Rift last 1 sec longer (up to 4 sec more for each Rift). When the host dies, the '
            'Rift moves to another of your Corruption targets within 15 yards.',
            'Every third lash of a Rift also deals 40% of your spell power as Shadow damage to each enemy it hits '
            'that carries your Corruption.',
            'When a Rift closes because it runs out or a new one replaces it, it collapses for 27% of your spell '
            'power on its host and on every Corruption target within 8 yards.',
        ],
        'abilities': [
            'Bite',
            'Gaping',
            'Seed',
            'Rending',
            'Starving',
            'Lingering',
            'Stays put',
            'Four',
            'Anchor',
            'Seed',
            'Over time',
            'Every third',
            'Grows',
            'Glutton',
            'Collapse',
        ],
        'icons': [],
    },
    50: {
        'core': '**Howling Blast** marks enemies with **Northwind** (a gale hits each for **7%** of your attack power '
                'every second), gives back its **Unholy rune** and builds **Gale Force** for each enemy hit (3 at '
                'most). **Frost Strike** (2) and **Icy Touch** (2) on a marked enemy build it too (**8%** more gale '
                'each, 5 at most). **Obliterate** on a marked enemy spends it all on the **Howling Storm**: **40%** '
                'of your attack power per stack to every marked enemy.',
        'slots': ['Gale', 'Wind', 'Sentence'],
        'asks': ['What makes the gale and storm hit harder',
                 'What builds Gale Force or adds damage',
                 'How the storm pays out'],
        'texts': [
            'The gale deals 25% more damage.',
            'Obliterate on a marked enemy also deals 40% of your attack power as Frost damage to it, and half that to '
            'every enemy in a line behind it.',
            'Frost Strike on a marked enemy gives 3 stacks of Gale Force instead of 2.',
            'The Howling Storm deals 60% more damage.',
            'Each second, the gale also hits one other enemy within 5 yards of each marked enemy for 30% of the '
            "gale's damage to it.",
            'Icy Touch on a marked enemy gives 4 stacks of Gale Force instead of 2.',
            'The frozen ground from Chains of Ice deals 50% more damage and slows its enemies by 25%.',
            "Frost Strike's extra Frost damage on a marked enemy is 40% of your attack power instead of 20%.",
            'Horn of Winter deals 30% of your attack power as Frost damage to every marked enemy and gives you 2 '
            'stacks of Gale Force.',
            'The gale deals 40% more damage to enemies standing in your Death and Decay.',
            'Each enemy the Howling Storm hits shatters, dealing 25% of its storm damage to every other enemy within '
            '8 yards. In a pack the shards chain from enemy to enemy.',
            'The Howling Storm also deals 30% of its damage again to each enemy as Frost damage over 6 sec.',
            'After the Howling Storm you keep 2 stacks of Gale Force instead of none.',
            'The Howling Storm resets the cooldown of Howling Blast, and your next Howling Blast gives back both of '
            'its runes.',
            'After the Howling Storm, your next Howling Blast, Icy Touch or Frost Strike within 10 sec deals 100% '
            'more damage and gives you 5 stacks of Gale Force.',
        ],
        'abilities': [
            'Sharper',
            'Rime blade',
            'Frost Strike',
            'The storm',
            'Shards',
            'Icy Touch',
            'Chains of Ice',
            'Frost Strike',
            'Horn of Winter',
            'Death and Decay',
            'Chain reaction',
            'Over time',
            'The calm',
            'Howling Blast',
            'Double',
        ],
        'icons': [],
    },
    51: {
        'core': '**Steady Shot** and **Arcane Shot** build **Aim** (5 at most). **Aimed Shot** becomes **Trueshot**: '
                'a **1.5 sec** cast standing still that uses all your Aim, adding **25%** of your ranged attack power '
                'for each, and pierces **every** enemy behind its target for **20%**.',
        'slots': ['Shot', 'Mark', 'Recovery'],
        'asks': ['What the shot hits besides its target',
                 'What makes the shot hit harder',
                 'What comes with or after the shot'],
        'texts': [
            "Trueshot's pierce deals 40% of its damage instead of 20%.",
            'Trueshot always pierces the wider line, as after Multi-Shot, and the pierced take 50% more.',
            "Trueshot on your Hunter's Mark target also bounces to every other enemy within 8 yards of it for 30% "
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
    89: {
        'core': 'Each **Steady Shot** that hits casts your **Serpent Sting** on its target. The sting\'s ticks and '
                'your **Arcane Shots** and **Steady Shots** on a stung enemy build **Venom** (**10** at most): your '
                'Nature damage to it **2%** stronger for each. **Chimera Shot** bites for **45%** of your ranged '
                'attack power plus **15%** a Venom and leaves **2**; **Kill Shot** at **6** or more deals **4%** '
                'more a Venom.',
        'slots': ['Venom', 'Fang', 'Coil'],
        'asks': ['How your Venom builds', 'What the bite does', 'What Kill Shot and your cooldowns do'],
        'texts': [
            'An enemy holds up to 12 Venom instead of 10.',
            'Chimera Shot leaves 7 Venom instead of 2.',
            "Your Serpent Sting's ticks can critically strike, and each one that does adds 3 Venom instead of 1.",
            'Your Serpent Sting and Scorpid Sting can both be on an enemy; while both are, the ticks build Venom '
            'three times as fast.',
            'Viper Sting on an enemy with your Serpent Sting adds 8 Venom, and the Serpent Sting stays.',
            'The bite deals 15% of your ranged attack power for each Venom instead of 15%.',
            'The bite also hits up to 2 other enemies within 8 yards for 24% of its damage.',
            'A bite with 8 or more Venom makes the enemy deal 10% less damage for 6 sec.',
            'Chimera Shot with 7 or more Venom on the target makes Aimed Shot ready to use again, and Aimed Shot '
            'adds 5 Venom instead of 2.',
            'Silencing Shot bites too, at 60% strength, and leaves half the Venom.',
            'Kill Shot can be used on an enemy with 10 Venom at any health, once every 15 sec.',
            'When an enemy with 6 or more Venom dies, its Venom and your sting jump to the nearest enemy within '
            '15 yards.',
            'Kill Shot on an enemy with 10 Venom deals 25% more and is ready again at once, once for each enemy.',
            'While Rapid Fire is on (or for 6 sec after each Trueshot), Arcane Shot and Steady Shot add 2 Venom.',
            'Your Black Arrow\'s ticks add Venom too, and Black Arrow deals 30% more to an enemy with 10 Venom.',
        ],
        'abilities': ['Deeper', 'Lingering', 'Twin Fangs', 'Scorpid Sting', 'Viper Sting', 'Gaping', 'Spit',
                      'Paralytic', 'Aimed Shot', 'Silencing Shot', 'Mercy', 'Shed Skin', 'Coiled Strike',
                      'Rapid Fire', 'Black Arrow'],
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
                'Wave** hits every enemy for **57%** of your attack power per Beat.',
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
            'The Crescendo Wave deals 50% more to the other enemies it hits.',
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
        'core': 'Every 2nd hit of your **Frost Fever** or **Blood Plague**, and **Scourge Strike** on a diseased '
                'enemy, raises a **Festering Ghoul** beside that enemy, with no limit. **Death Coil** and **Blood '
                'Boil** each consume up to **5** Ghouls, **25%** more damage apiece (**Death Coil** also **60%** of '
                'your attack power a Ghoul). **Ghoul Frenzy** speeds them up; **Army of the Dead** raises 10 '
                'Ghouls, 5 Liches and 5 Gargoyles and makes Death Coil a volley of 3.',
        'slots': ['Horde', 'Feast', 'Legion'],
        'asks': ['How your Ghouls rise and fight', 'What a feast gives', 'Ghoul Frenzy and the Army'],
        'texts': [
            "Your Ghouls' attacks deal 40% more damage.",
            'Scourge Strike on an enemy with your Frost Fever or Blood Plague raises 2 Ghouls instead of 1, and '
            'Blood Strike on one raises 2 as well.',
            'Ghouls stay 25 sec instead of 15.',
            'Each Ghoul attack adds 1 sec to your Frost Fever and Blood Plague on its enemy (never past their full '
            'duration).',
            'Every hit of your Frost Fever or Blood Plague raises a Ghoul, not every 2nd.',
            'Death Coil and Blood Boil consume up to 8 Ghouls instead of 5.',
            'Each Ghoul consumed has a 20% chance to raise a new Ghoul beside its enemy.',
            'Each Ghoul consumed bursts on its enemy for 25% of your attack power as Shadow damage, and 40% of that '
            'to other enemies within 6 yards, giving them both diseases.',
            'Consuming 3 or more Ghouls at once makes your rune closest to ready usable at once.',
            'While Bone Shield is up, each Ghoul consumed restores one of its charges (up to 3 every 20 sec).',
            'Ghoul Frenzy lasts 10 sec instead of 5 and raises 3 Ghouls beside your target.',
            'While your Ghouls are frenzied, each one consumed adds 40% damage instead of 25%, and Death Coil 90% of '
            'your attack power a Ghoul instead of 60%.',
            'Your Army stands 40 sec instead of 30, and its Liches and Gargoyles deal 30% more.',
            'Enemies hit by a Death Coil or Blood Boil that consumed Ghouls take 15% more Shadow damage from you '
            'for 8 sec.',
            "Army of the Dead's cooldown is reduced to 4 min (2 min with Night of the Dead).",
        ],
        'abilities': ['Stronger', 'Two', 'Longer', 'Diseases', 'Every tick', 'Eight', 'Echo', 'Burst', 'Rune',
                      'Bone Shield', 'Ghoul Frenzy', 'Frenzy', 'Army of the Dead', 'Shadow', 'Cooldown'],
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
            'The axe deals 10% more, and also strikes every other enemy within 8 yards of the Condemned for 25% '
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
            "Hammer of Wrath gives 3 Zeal instead of 1. A Verdict that finishes Hammer of Wrath's cooldown also gives "
            'you 1 Zeal.',
            'Divine Storm gives 1 Zeal for each enemy it hits, up to 3 (2 if it hits only one).',
            "Judgement's cooldown is 8 sec instead of 10: more Verdicts, each with less Zeal.",
            'The Verdict deals 25% more.',
            '1.5 sec after the Verdict, a second hammer falls on the same enemy for 30% of its damage.',
            'The Verdict also strikes every other enemy within 8 yards of its target for 25% of its damage, 40% if '
            'your Divine Storm hit them in the last 6 sec.',
            "The Verdict finishes Exorcism's cooldown and makes your next Exorcism instant. Exorcism also calls a "
            'lesser Verdict at 50% strength for the Zeal you hold, without spending it.',
            "The Verdict finishes Crusader Strike's cooldown, and your next Crusader Strike within 10 sec also deals "
            '80% of your power as Holy damage.',
            'The Verdict marks its target for 10 sec: your Holy damage to it is 15% higher, the Verdict itself '
            'included.',
            'The Verdict deals 60% more to an enemy below 35% health.',
            "The Verdict's target also burns for 25% of the Verdict's damage over 6 sec.",
            'A Verdict that spends 4 or more Zeal gives you 25% attack and casting speed for 6 sec.',
            "A Verdict that spends 5 Zeal finishes Hammer of Wrath's cooldown and lets you use it on its target "
            'whatever its health for 8 sec.',
        ],
        'abilities': ['Crusader Strike', 'Exorcism', 'Hammer of Wrath', 'Divine Storm', 'Judgement', 'Heavier',
                      'Echo', 'Divine Storm', 'Exorcism', 'Crusader Strike', 'Holy', 'Below 35%', 'Burn', 'Haste',
                      'Hammer of Wrath'],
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
            'For 8 sec after Rising Dragon, your Windwalker strikes deal 10% more, and each one that lands looses a '
            'jade serpent at its target for 15% of your attack power as Nature damage.',
            'Rising Dragon restores 40 Energy.',
            "Rising Dragon finishes Blackout Kick's cooldown, and your next 2 Blackout Kicks within 10 sec deal 100% "
            'more.',
            'Rising Dragon gives you 3 combo points.',
            'The dragon deals 60% more to an enemy below 35% health.',
        ],
        'abilities': ['Tiger Palm', 'Blackout Kick', 'Fists of Fury', 'Spinning Crane Kick', 'Repeats', 'Stronger',
                      'Two', 'Coil', 'Breath', 'Whirling Dragon Punch', 'Jade serpents', 'Energy',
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
            'Every 2 sec, each enemy other than your target that is attacking you adds 0.5% of your maximum health '
            'to the Burden (2% per tick at most).',
            "After Avenger's Shield releases the Burden, it starts again with 2% of your maximum health for each "
            'enemy the shield hit (6% at most).',
            'Aegis Wards last 22 sec instead of 15 and absorb 5% more.',
            "Your own Aegis Ward is 7% larger; your party's are half as large.",
            "Your party's Aegis Wards are twice as large (15% of the Burden each).",
            'Each attack you block while Holy Shield is up adds 1% of your maximum health to your own Aegis Ward '
            'while it holds, at most once every 1 sec.',
            "Avenger's Shield also hits every other enemy near its target, and its Burden damage is 60% higher.",
            "Your Sworn ally's Aegis Ward is three times as large instead of twice, and while it holds they take "
            '10% less damage.',
            'When a party member within 30 yards drops below 35% health, the Oath moves 30% of their damage onto '
            'you for 6 sec, even without Holy Shield. Once every 30 sec for each ally.',
            "Enemies Avenger's Shield hits deal you 8% less damage for 6 sec, 12% if it released a Burden worth 20% "
            'of your maximum health or more.',
            'Damage the Oath moves onto you is 35% lower; the Burden still gathers the full amount.',
            'When your own Aegis Ward is used up, you are healed for 9% of your maximum health.',
        ],
        'abilities': [
            'Party',
            'Your target',
            'Holy Shield',
            'Many enemies',
            "Avenger's Shield",
            'Longer',
            'Your ward',
            'Party',
            'Blocks',
            'Two more',
            'Sworn ally',
            'Shelter',
            'Humbled',
            'Blessing of Sanctuary',
            'Heal',
        ],
        'icons': [],
    },
    61: {
        'core': '**Immolate** raises a **Pyre** on its target. **Incinerate** and **Shadow Bolt** on that enemy add '
                '**Cinders** (up to **5**), and the Pyre burns it every 2 sec for **5%** of your Fire spell power per '
                'Cinder. **Conflagrate** collapses it for **50%** of your spell power plus **40%** per Cinder, and '
                '30% of that to every other enemy nearby.',
        'slots': ['Kindling', 'Collapse', 'Ash'],
        'asks': ['How the Pyre gains Cinders', 'What the collapse does', 'What the collapse leaves behind'],
        'texts': [
            "A critical Incinerate or Shadow Bolt on the Pyre's enemy adds 2 Cinders instead of 1.",
            'The Pyre holds up to 8 Cinders instead of 5.',
            'Each time the Pyre burns, it has a 20% chance to add a Cinder.',
            "Each time your Immolate deals its damage over time to the Pyre's enemy, it adds a Cinder.",
            'While the Pyre holds 4 or more Cinders, its burn deals twice as much.',
            "The collapse deals 35% more to the Pyre's enemy.",
            'The collapse hits the other enemies for 60% of its damage instead of 30%.',
            'After a collapse, your next 3 Incinerates or Shadow Bolts cast 30% faster.',
            "Chaos Bolt on the Pyre's enemy collapses the Pyre at 60% strength without spending its Cinders, then "
            'adds 1 Cinder instead of 2.',
            'After a collapse, 2 of its Cinders stay in the Pyre.',
            'Every enemy the collapse hits also burns for 45% of the damage it took over 6 sec.',
            'Each Cinder a collapse spends takes 1.2 sec off the cast time of your next Soul Fire within 10 sec (6 '
            'sec at 5 Cinders).',
            "A collapse rains ash where the Pyre's enemy stood for 6 sec: each second, every enemy within 8 yards "
            'takes 10% of your Fire spell power as Fire damage.',
            'Each Cinder a collapse spends raises your Fire damage by 5% for 10 sec (25% at most).',
            "Conflagrate and your Immolate deal 40% more to the Pyre's enemy.",
        ],
        'abilities': [
            'Crits',
            'Eight',
            'Fanned',
            'Immolate',
            'Roaring',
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
            'Power Word: Shield on an ally who still has a Silver Ward gives a Ward 50% stronger.',
            'Power Word: Shield also gives a Silver Ward of 30% of your spell power to the most injured ally within '
            '15 yards of its target.',
            'When one of your Silver Wards breaks, the nearest ally within 15 yards without a Ward gains one of 40% '
            "of your spell power (not from the Nova's Wards, and this Ward does not pass on).",
            'Your Power Word: Shields and Silver Wards also give a Vigil once they have absorbed half their amount '
            "(not the Nova's Wards).",
            "The Silver Nova's Wards are 4% stronger for each Vigil it spends (40% at 10).",
            "The Silver Nova's Wards give half a Vigil each when they break.",
            'Each bolt of your Penance on an ally gives you a Vigil before the Nova spends them.',
            'The Power Word: Shield that fills your Vigils works once every 30 sec instead of 60, and on allies below '
            '50% health instead of 35%.',
            "The Silver Nova's Wards are 30% stronger.",
            "Penance's cooldown is 4 sec shorter (8 sec instead of 12).",
            'The Silver Nova also heals each ally it shields for 25% of the Ward it gives.',
            'The Silver Nova gives its Penance target a Ward of 100% of your spell power for each Vigil instead of 50% '
            '(400% at most).',
            'The Silver Nova reaches the 6 allies nearest its target instead of 4.',
        ],
        'abilities': [
            'Stronger',
            'Heal',
            'Layer',
            'Share',
            'Pass',
            'Half',
            'Stronger',
            'Echo',
            'Penance',
            'Last Stand',
            'Stronger',
            'Faster',
            'Heal',
            'Heart',
            'Wide',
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
            'An enemy that dies within 3 sec of your Shear or Immolation Aura hitting it shatters 2 fragments.',
            'After Spirit Bomb explodes, each enemy it hit shatters a fragment (3 at most).',
            'Raising Demon Spikes shatters a fragment from each enemy attacking you (3 at most) after it consumes its '
            'own.',
            'Up to 15 fragments circle you instead of 10.',
            'A fragment that has circled you for 4 sec or more heals 30% more when consumed.',
            'While 4 or more fragments circle you, you take 5% less damage.',
            'While 8 or more fragments circle you, fragments heal 35% more and each Shear shatters one more.',
            'When you drop below 30% health, every fragment you hold is consumed into an absorb shield of 9% of your '
            'maximum health each, lasting 10 sec. Once every 60 sec.',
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
            'Death',
            'Spirit Bomb',
            'Demon Spikes',
            'Fifteen',
            'Ripened',
            'Less damage',
            'Full',
            'Shroud',
            'Stronger',
            'Over time',
            'Spirit Bomb',
            'Soul Barrier',
            'Demon Spikes',
        ],
        'icons': [],
    },
    88: {
        'core': 'While **Immolation Aura** burns, each melee attack on you, dodged or parried, adds an **Ember** '
                '(**10**, **20 sec**), each **2%** less damage taken. **Fiery Brand** spends them all to brand its '
                'target and **1** more enemy per **2** Embers: **30%** less damage to you and **4%** of your attack '
                'power as Fire each second per Ember, **10 sec**. A brand leaps from the dead.',
        'slots': ['Kindling', 'Brand', 'Bastion'],
        'asks': ['How you gain Embers', 'What your brands do', 'What spending Embers gives you'],
        'texts': [
            'Immolation Aura lasts 3 sec longer.',
            'You hold up to 13 Embers instead of 10.',
            'Each Ember you gain burns the enemy that gave it for 6% of your attack power as Fire damage.',
            'While Immolation Aura burns, each attack you dodge or parry adds 2 Embers instead of 1.',
            "Your Embers last 30 sec instead of 20, and Immolation Aura's last burn adds an Ember for each enemy it "
            'burns (3 at most).',
            'Fiery Brand brands one more enemy for every Ember instead of every 2.',
            'Your brands burn 50% harder.',
            'Branded enemies take 10% more damage from you.',
            'Every 3 sec, each of your brands spreads to one unbranded enemy within 5 yards of its enemy, for 3 sec at '
            'the Embers it was spent with.',
            'Casting Immolation Aura brands every enemy within 8 yards for 4 sec at your current Embers, without '
            'spending them.',
            'Fiery Brand also shields you for 6% of your maximum health for each Ember it spends, for 8 sec.',
            'Fiery Brand also heals you for 4.5% of your maximum health for each Ember it spends.',
            'Fiery Brand keeps 5 of the Embers it spends.',
            'You take 3% less damage for each branded enemy within 10 yards of you (12% at most).',
            'While Immolation Aura burns, Embers stack up to 15 and each makes you take 2.5% less damage.',
        ],
        'abilities': ['Immolation Aura', 'Fifteen', 'Searing', 'Fanned', 'Coals', 'Wider', 'Hotter',
                      'Ruin', 'Spread', 'Aura', 'Shield', 'Heal', 'Kept', 'Wall',
                      'Blazing'],
        'icons': [],
    },
    65: {
        'core': 'Each tick of **Shadow Word: Pain**, **Mind Flay** or **Mind Sear** adds a **Whisper** (each: **3%** '
                'more of your Shadow damage there). At **10** the mind **Breaks**: **Psychic Shatter** for **125%** '
                'of your spell power, and **3 Whispers leap** to every enemy nearby. **Mind Blast** strikes with them '
                'and adds **3** to all around; **Shadow Word: Death** spends them in a **Final Whisper**.',
        'slots': ['Whispers', 'Tide', 'Madness'],
        'asks': ['What adds or does more with Whispers', 'What the Tide does', 'What a Break does'],
        'texts': [
            'Up to 15 Whispers gather on an enemy and it Breaks at 15 instead of 10. Psychic Shatter deals 20% more '
            'damage.',
            'Each tick of your Shadow Word: Pain also adds a Whisper to one other enemy within 10 yards of its target, '
            'preferring one without your Shadow Word: Pain.',
            'Each tick of your Mind Flay adds 2 Whispers instead of 1 and deals 15% more damage.',
            "Each Mind Sear tick also hits the enemy you channel it on for half that tick's damage, and adds a "
            'Whisper to it.',
            'Each Whisper makes its enemy take 4% more of your Shadow damage instead of 3%.',
            'The Psychic Tide deals 30% more damage.',
            "Each enemy the Tide hits takes 0.5 sec off Mind Blast's cooldown, up to 2.5 sec per Tide.",
            'The Tide puts a fresh Shadow Word: Pain on every enemy it reaches and adds 5 Whispers instead of 3.',
            'Enemies the Tide reaches take 10% more Shadow damage from you for 8 sec.',
            'The Tide reaches enemies within 20 yards of its target instead of 10.',
            'A Break sends 5 Whispers leaping to each enemy within 15 yards instead of 3 within 10.',
            'Every enemy Psychic Shatter hits takes 40% of that damage again as Shadow damage over 6 sec.',
            'Each Break looses 3 Shadowy Apparitions at enemies within 20 yards, each dealing 30% of your Shadow '
            'spell power.',
            'The Final Whisper deals 50% more damage, and on a target with 10 or more Whispers it also Breaks its '
            'mind.',
            '2 sec after a Break, Psychic Shatter hits each enemy it hit again for 30% of its damage.',
        ],
        'abilities': [
            'Fifteen',
            'Echo',
            'Mind Flay',
            'Mind Sear',
            'Insidious',
            'Stronger',
            'Rising',
            'Pain',
            'Weakened',
            'Wider',
            'Contagion',
            'Over time',
            'Apparitions',
            'Silence',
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
            'Your critical heals on an ally below 50% health give 2 Radiance instead of 1.',
            'Each critical heal also heals its target for 20% of it again over 6 sec. These ticks can be critical, '
            'and each critical tick gives half a Radiance.',
            'Every 3 allies Wings of the Light heals give you a Radiance.',
            'Every 8 sec in combat, your next heal is a critical heal and gives 2 Radiance instead of 1.',
            'Wings of the Light comes with every critical heal instead of half of them, and reaches up to 4 allies '
            'instead of 3.',
            "Guardian's Blessing heals for 120% of the critical heal instead of 90%. On an ally below 35% health it "
            'also shields them for 30% of it for 6 sec.',
            "Guardian's Blessing also heals its ally for 40% of its heal again over 6 sec.",
            'Wings of the Light heals allies below 50% health for 90% of the critical heal instead of 30%.',
            'Divine Presence heals every 3 sec instead of 5, and its heals can be critical (50% more); every two '
            'critical heals give a Radiance.',
            'Seraphic Flare heals 40% more.',
            "Seraphic Flare's chance to be a critical heal is your Holy critical chance plus 50%.",
            "Each ally Seraphic Flare heals receives 40% more of your healing for 10 sec, and each Flare takes 10 sec "
            "off Guardian Seraph's 5 min wait.",
            'Each ally Seraphic Flare heals is healed again for 30% of it over 9 sec.',
            'Seraphic Flare gives back 1 Radiance for each ally it heals who is below 50% health.',
        ],
        'abilities': [
            'Crit',
            'Surge',
            'Afterglow',
            'Feathers',
            'Ascending',
            'Wider',
            'Grace',
            'Echo',
            'Shelter',
            'Faster',
            'Stronger',
            'Crit',
            'Guardian',
            'Lingering',
            'Cascade',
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
            'Calling a spirit that is already at your side renews every spirit at your side to full time.',
            'A Fists of Fury that runs its full channel also calls the Earth spirit.',
            'Whirling Dragon Punch calls all three spirits at once and sets off a Triad. This can happen once every '
            '60 sec.',
            'Spinning Crane Kick that hits 3 or more enemies also calls one spirit that is away: the Fire spirit '
            'first, else the Earth spirit. This can happen once every 10 sec.',
            "Your spirits' echoes deal 30% more.",
            "Each Fire spirit echo also burns its enemy for 50% of the echo's damage over 6 sec.",
            'While all three spirits are at your side, each echo also strikes up to 2 other enemies within 8 yards '
            'for half its damage.',
            "The Storm spirit's echoes deal twice as much.",
            'Fists of Fury, Spinning Crane Kick and Whirling Dragon Punch deal 4% more for each spirit at your side '
            '(12% with all three).',
            'The Triad deals 60% more.',
            "For 8 sec after a Triad, your spirits' echoes deal 50% more.",
            "Each Triad takes 10 sec off Fists of Fury's cooldown.",
            'Each Triad renews your spirits to full time, and your next Spinning Crane Kick within 10 sec deals 50% '
            'more.',
            '3 sec after a Triad, it bursts again for half its damage.',
        ],
        'abilities': ['Longer', 'Tether', 'Fists of Fury', 'Whirling Dragon Punch', 'Spinning Crane Kick',
                      'Stronger', 'Burn', 'Resound', 'Storm', 'Resonance', 'Stronger', 'Harmony',
                      'Fists of Fury', 'Spinning Crane Kick', 'Again'],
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
                'for **8 sec** that burns them and spreads Flame Shock. After **3 sec** out of combat the Heart fills '
                'to **10** for the pull.',
        'slots': ['Overload', 'Eruption', 'Pool'],
        'asks': ['What adds more Magma', 'What the eruption does', 'What the Lava Pool does'],
        'texts': [
            'A critical Chain Lightning or Lightning Bolt hit on a Flame Shocked enemy adds 3 Magma instead of 1.',
            'Your Flame Shock adds a Magma each time it deals its damage over time, at most once a second.',
            'A Chain Lightning that hits 3 or more enemies burning with your Flame Shock adds 2 more Magma.',
            'Flame Shock fills the Heart to 10 Magma. This can happen once every 45 sec.',
            'Lightning Bolt on a Flame Shocked enemy adds 2 Magma instead of 1.',
            'The eruption deals 30% more.',
            "The eruption deals 60% more to Lava Burst's target.",
            'After an eruption, your next 2 Chain Lightnings or Lightning Bolts within 15 sec are instant.',
            '2 sec after an eruption, the ground erupts again for 35% of its damage.',
            "Lava Burst's cooldown is 3 sec shorter.",
            'Your Lava Pool deals twice as much damage.',
            'Enemies in your Lava Pool take 10% more Fire damage from you.',
            'Your Flame Shock deals 60% more to enemies in your Lava Pool.',
            'While your Lava Pool lasts, Chain Lightning jumps to every enemy in its reach.',
            'Every 2 sec, if your Lava Pool burned 2 or more enemies that second, it adds a Magma.',
        ],
        'abilities': [
            'Crits',
            'Flame Shock',
            'Chain Lightning',
            'Flame Shock',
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
                'splashing every other enemy nearby.',
        'slots': ['Summoning', 'Command', 'Pact'],
        'asks': ['What calls more imps', 'What the implosion does', 'What your imps do while out'],
        'texts': [
            'A critical Shadow Bolt or Incinerate calls 1 more imp.',
            'Every 3rd Shadow Bolt or Incinerate that hits calls 1 more imp.',
            'Your imps stay 20 sec instead of 15, and up to 8 can be out instead of 6.',
            'Every 4th imp you call brings a Felguard for 12 sec: every 2 sec it strikes its enemy and every other '
            'enemy within 5 yards for 22% of your Fire spell power.',
            'A Shadow Bolt or Incinerate that hits an enemy below 35% health calls 2 imps instead of 1.',
            "Each imp's implosion deals 35% more.",
            'The implosion hits the other enemies for 80% of its damage instead of 35%.',
            'Soul Fire deals 12% more for each imp it implodes.',
            'After the imps implode, Soul Fire calls 1 fresh imp.',
            'A Soul Fire that implodes 5 or more imps calls a Felguard for 10 sec: every 2 sec it strikes its enemy '
            'and every other enemy within 5 yards for 22% of your Fire spell power.',
            'Each imp out raises your Fire and Shadow damage by 2%.',
            'Each Fel Firebolt also burns its enemy for 40% of its damage over 6 sec.',
            "Each Incinerate that hits marks its target for 8 sec: your imps' Fel Firebolts deal 25% more to it.",
            'Your imps hurl a Fel Firebolt every 1.5 sec instead of 2.',
            'When your 6th imp is out at once, for 6 sec your imps and Felguards attack twice as fast. This can '
            'happen once every 30 sec.',
        ],
        'abilities': [
            'Crits',
            'Every third',
            'Longer',
            'Felguard',
            'Below 35%',
            'Stronger',
            'Splash',
            'Soul Fire',
            'Fresh imp',
            'Felguard',
            'Damage',
            'Burn',
            'Incinerate',
            'Faster',
            'Frenzy',
        ],
        'icons': [],
    },
    75: {
        'core': '**Holy Fire** lights the **Penitent Flame** on its target for **12 sec**; it burns every second, '
                'harder for each **Fervor**. Each **Smite** on that enemy adds a Fervor (up to **5**). Your next '
                '**Holy Fire** on it **absolves** it: **50%** of your Holy spell power plus **40% per Fervor**, '
                'splashing every other enemy nearby.',
        'slots': ['Fervor', 'Absolution', 'Radiance'],
        'asks': ['What adds more Fervor', 'What the absolution does', 'What else the Flame does'],
        'texts': [
            'A critical Smite on the Penitent enemy adds 2 Fervor instead of 1.',
            'The Flame holds up to 8 Fervor instead of 5.',
            'A Penance channel on the Penitent enemy that runs its full length adds 2 more Fervor when it ends.',
            "Each time the Flame's burn critically strikes, it adds a Fervor.",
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
            'Penance',
            'Burn crits',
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
                'spell power per Fragment on its target, and **15%** of that to every other enemy near it.',
        'slots': ['Harvest', 'Reaping', 'Soulbound'],
        'asks': ['What harvests more Fragments', 'What the Soul Reap does', 'What reaping gives you'],
        'texts': [
            'Each tick of your Corruption harvests 2 Fragments instead of 1.',
            'A tick on an enemy that has both your Corruption and your Unstable Affliction harvests 1 more Fragment, '
            'at most once every 3 sec for each enemy.',
            'Each tick of your Drain Soul harvests 1 Fragment after it reaps.',
            'Each tick of your Unstable Affliction harvests 2 Fragments instead of 1.',
            'A critical tick of your Corruption or Unstable Affliction harvests 3 Fragments instead of 1.',
            'Your Soul Reaps deal 30% more.',
            'Your Soul Reaps hit the other enemies for 45% of their damage instead of 15%.',
            'Your Soul Reaps deal twice as much to an enemy below 35% health.',
            'While you hold 10 Fragments, your next Drain Soul tick reaps all 10 instead of up to 4, each 30% '
            'stronger.',
            'Casting Corruption or Unstable Affliction on an enemy reaps up to 2 Fragments on it.',
            'Each Fragment you reap raises your Shadow damage by 1% for 12 sec, up to 10%.',
            'Each Soul Reap hits its target again 2 sec later for 35% of its damage.',
            'Every 5th Fragment you reap makes the souls wail: 30% of your Shadow spell power as Shadow damage to '
            'every enemy within 10 yards of the target.',
            "Each Soul Reap's target also burns for 30% of the reap's damage over 6 sec.",
            'Every 4 Fragments you reap make your next Unstable Affliction within 15 sec instant, and its ticks deal '
            '30% more.',
        ],
        'abilities': [
            'Corruption',
            'Twin',
            'Drain Soul',
            'Unstable Affliction',
            'Critical',
            'Stronger',
            'Splash',
            'Execute',
            'Flood',
            'Corruption',
            'Shadow damage',
            'Echo',
            'Wail',
            'Burn',
            'Unstable Affliction',
        ],
        'icons': [],
    },
    80: {
        'core': '**Throw Glaive** (**3 sec** cooldown) leaves a **Fel Glaive** over its target for **8 sec** (up to '
                '**4**). Every second each drops a **fel bolt**: **4.3%** of your attack power as Shadow damage, half '
                'to enemies near it, and **1 Rage**. **Eye Beam** overcharges them: a bolt every **0.25 sec**, and '
                'their time renewed.',
        'slots': ['Glaives', 'Barrage', 'Overcharge'],
        'asks': ['What hangs more Fel Glaives', 'What the fel bolts do', 'What the overcharge does'],
        'texts': [
            'Your Fel Glaives stay 10 sec instead of 8.',
            "Throw Glaive's cooldown is 2.5 sec instead of 3.",
            'Every enemy Throw Glaive hits gets a Fel Glaive, not only the first, and up to 5 hang instead of 4.',
            'While 4 Fel Glaives hang at once, each drops a bolt every 0.75 sec instead of every second.',
            'Every third Throw Glaive leaves 2 Fel Glaives over its enemy.',
            'Fel bolts hit the other enemies for 75% of their damage instead of half.',
            'Each fel bolt also burns its enemy for 25% of its damage over 4 sec.',
            'A fel bolt deals 30% more to an enemy with no other enemy within 6 yards of it.',
            "When a Fel Glaive's time runs out, it bursts: 15% of your attack power as Shadow damage to every enemy "
            'within 8 yards of its enemy.',
            'Each tick of Eye Beam (every 0.2 sec) deals an extra 8% of your attack power.',
            "Eye Beam's overcharge lasts 2 sec longer: 4 sec in all.",
            "Eye Beam's cooldown is 20 sec instead of 30.",
            'Eye Beam hangs a Fel Glaive over every enemy it hits, up to your glaive limit.',
            'For 5 sec after an overcharge ends, your fel bolts deal 30% more.',
            'Enemies hit by your Eye Beam take 20% more from your fel bolts for 8 sec.',
        ],
        'abilities': [
            'Longer',
            'Faster throws',
            'Ricochet',
            'Storm',
            'Split',
            'Wider',
            'Burn',
            'Alone',
            'Burst',
            'Eye Beam',
            'Longer',
            'Eye Beam',
            'Eye Beam',
            'Afterglow',
            'Eye Beam',
        ],
        'icons': [],
    },
    81: {
        'core': '**Bind Spell School** binds one of your **damage spells** to your weapons: your **Bound Spell**. '
                'Every melee hit adds a **Spellstrike** of its school (**14%** of your blade power). Each melee '
                'ability adds a **Spellbound** stack (up to **15**); the Bound Spell spends them to cast faster and '
                'hit harder. At **15** it is **Unleashed**: instant, free, **100% more**. Your Bound Spell deals '
                '**25% more** to an enemy you struck in melee in the last **5 sec**.',
        'slots': ['Steel', 'Spell', 'Bond'],
        'asks': ['What adds more stacks', 'How your Bound Spell hits', 'What spending stacks gives you'],
        'texts': [
            'A melee ability that lands as a critical hit adds 2 Spellbound stacks instead of 1.',
            'Each auto attack that lands has a 30% chance to add a Spellbound stack.',
            'The first melee ability that lands on a new target adds 3 Spellbound stacks. This can happen once every '
            '15 sec.',
            'Each stack stores 1 sec of casting instead of 0.5 sec (1.25 sec instead of 0.75 at 10 or more stacks).',
            'Your Spellbound stacks last 40 sec instead of 20, and Unleashed leaves you 3 stacks instead of none.',
            'A Bound Spell that spends stacks deals extra damage equal to 100% of your attack power (140% for an '
            "instant spell's spend, 200% when Unleashed).",
            'Unleashed casts your Bound Spell again at the same target 1 sec later, for 50% of its damage.',
            "Unleashed resets Bind Spell School's cooldown, and binding a spell of a different school gives you 2 "
            'Spellbound stacks.',
            'Your Spellstrikes also hit every other enemy within 8 yards of the target for 20% of their damage.',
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
            'New target',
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
                '**31%** of your attack power as Nature damage (**10%** more at **5** Deadly Poison doses) and '
                '**3 Energy** back for each Toxin, and nearby '
                "enemies' Toxin bursts at 10%. A **Venom Cloud** then gives the enemies around a dose of your "
                '**Deadly Poison**. Also: **Venom Burst**, **Poison Bomb**, **Lethal Dosage**.',
        'slots': ['Venom', 'Burst', 'Recovery'],
        'asks': ['What adds more Toxin', 'What makes the burst stronger', 'What the burst gives back'],
        'texts': [
            'Each Deadly Poison dose adds 2 Toxin instead of 1.',
            'Mutilate adds 2 Toxin instead of 1.',
            'Lethal Dosage adds 3 Toxin before it doubles, and its cooldown is 30 sec instead of 45.',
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
            "Each Envenom takes 3 sec off Poison Bomb's cooldown and 10 sec off Lethal Dosage's.",
            'After each Envenom, your poisons have a 15% higher chance to apply for 6 sec.',
        ],
        'abilities': ['Deadly Poison', 'Mutilate', 'Lethal Dosage', 'Seeping', 'Nature', 'Stronger', 'Cloud',
                      'Pandemic', 'Pack', "Assassin's Edge", 'Energy', 'Heal', 'Combo', 'Poison Bomb', 'Poisons'],
        'icons': [],
    },
    68: {
        'core': '**Ambush** becomes **Shadow Ambush**: usable in combat for **3 Shades**. **Backstab** gives **2 '
                'Shades**, **Hemorrhage 1** (up to 5). Every Ambush calls a **Shadow Clone** for **8 sec** (up to 3) '
                'that repeats the Ambush for **240%**, then your swings, Backstabs, Hemorrhages and Shadow Ambushes '
                'for **85%**. From **Stealth** or **Vanish**, two clones.',
        'slots': ['Shade', 'Clone', 'Mantle'],
        'asks': ['What gives more Shades', 'What your clones do', 'What fading clones give back'],
        'texts': [
            'You hold up to 8 Shades instead of 5, and they last 60 sec instead of 30.',
            'Backstab gives 3 Shades instead of 2.',
            'Hemorrhage gives 1 more Shade for each clone standing.',
            'Every 3rd Backstab makes your next Shadow Ambush cost no Shades.',
            'Backstab no longer needs you behind your target, but costs 75 Energy instead of 60.',
            'Each Ambush calls two clones instead of one, but each stays 6 sec instead of 8.',
            'Clones stay 11 sec instead of 8.',
            'Clones repeat your auto attacks, Backstabs, Hemorrhages and Shadow Ambushes for 130% of their damage '
            'instead of 85%.',
            'Each clone strike hits the other enemies for 35% instead of 25%.',
            'A Shadow Ambush made while 2 or more clones stand calls two clones.',
            'Each clone called gives you 7 Energy.',
            "Ambush deals 40% more, and so does its clone's repeat.",
            "Each clone that fades takes 30 sec off Vanish's cooldown.",
            'Each clone that fades gives you 1 Shade.',
            'Clones repeat your Backstabs for 150% of their damage instead of 85% against an enemy below 35% health.',
        ],
        'abilities': ['Deeper', 'Backstab', 'Hemorrhage', 'Surge', 'All Five', 'Two', 'Lasting', 'Mirror',
                      'Pack', 'Chorus', 'Energy', 'Ambush', 'Vanish', 'Shade', 'Execute'],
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
            'A hurled Wraith bounces to every other enemy within 15 yards instead of one, each for 40% of its '
            'strike instead of 25%.',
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
# The Rune of the Raptor Pack (90, its own dossier): its card's words and glyph (three claw marks).
RUNES += [
    (90, (200, 60, 50), 'Survival · Raptor Pack',
     'Rake the pack bleeding; Mongoose Bite spends your Ferocity on Raptors that leap from wound to wound.',
     'Raptor Strike and Mongoose Bite',
     'M6 4c3 5 3 11 0 16M12 3c3 6 3 12 0 18M18 4c3 5 3 11 0 16'),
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
            'Each Bomb also hits every other enemy within 8 yards of its target for 20% of its damage.',
            'Each volley sets the ground under its target on fire for 6 sec: every second, every enemy within 6 '
            'yards takes 3.5% of your attack power as Fire damage.',
            'Bombs deal 15% more to an enemy with your Serpent Sting on it, and each volley puts your Serpent Sting '
            'on its target and every other enemy within 8 yards.',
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
    90: {
        'core': '**Raptor Strike** rakes every other enemy within **5 yards** in front of you for **50%** of its '
                'damage; every enemy hit bleeds (**Raptor Rend**, **15%** of attack power over **6 sec**) and gives '
                'a **Ferocity** (up to **10**). **Mongoose Bite** spends **2** for each **Raptor** (up to **5**, '
                '**10 sec**): every **1.5 sec** each leaps to a bleeding enemy and rakes it and those within '
                '**4 yards** for **16%** of attack power.',
        'slots': ['Rake', 'Pack', 'Instinct'],
        'asks': ['How you rake', 'What the pack does', 'What drives the hunt'],
        'texts': [
            'Raptor Strike rakes every enemy within 5 yards around you, not just in front.',
            'Raptor Rend deals 25% of your attack power over 8 sec.',
            'Ferocity stacks to 14, and each Ferocity you hold makes Raptor Strike deal 2% more.',
            'Wing Clip rakes too: every enemy within 5 yards of you is slowed by it, bleeds and gives you a '
            'Ferocity.',
            'Each attack you dodge while Aspect of the Monkey is on gives you 2 Ferocity.',
            'The first Raptor of each call is a Matriarch, twice the size, and her rakes deal double.',
            'Raptors stay 15 sec instead of 10.',
            'Raptors leap every 1 sec instead of every 1.5 sec.',
            "Kill Command sends every Raptor leaping at once at your pet's target.",
            'Raptors rake enemies in your Frost Trap for 30% more.',
            'Each Raptor rake heals you for 0.5% of your maximum health.',
            'Each Raptor that leaves gives you a Ferocity.',
            'Mongoose Bite with 10 Ferocity leaps you to its target and stuns it for 1 sec.',
            'Each attack you parry or deflect during Deterrence calls a Raptor, at most one a second.',
            "Each enemy your Explosive Trap's blast burns gives you a Ferocity.",
        ],
        'abilities': ['Wide Rake', 'Deep Rend', 'Blood Frenzy', 'Wing Clip', 'Monkey', 'Matriarch', 'Longer',
                      'Faster', 'Kill Command', 'Frost Trap', 'Heal', 'Primal Bond', 'Alpha Leap', 'Deterrence',
                      'Explosive Trap'],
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
# The Rune of Arctic Ascension (84, .agents/plans/arctic-ascension): its card's words and glyph.
RUNES += [
    (84, (130, 205, 255), 'Frost · Arctic Ascension',
     'Your Blizzard becomes a raging tempest of ice; the Guardian pins one group for it.',
     'Blizzard, Summon Water Elemental and Deep Freeze',
     'M12 3v18M4.5 7.5l15 9M19.5 7.5l-15 9M9 4l3 2 3-2M9 20l3-2 3 2'),
]
BUILT.update({
    84: {
        'core': '**Blizzard** becomes **Glacial Storm**: a storm of ice that rages through enemies for **12 sec**, '
                '**15%** of your Frost spell power every second and a stack of **Frostbite** (**3%**, up to '
                '**12%**). **Glacial Guardian** pins a group for **15 sec** and **shatters** for **15%** of what you '
                'dealt it; **Arctic Ascension** drops a storm on the densest group every **5 sec** for **20 sec**.',
        'slots': ['Storm', 'Guardian', 'Ascension'],
        'asks': ['What the storms do', 'What the Guardian does', 'What Ascension does'],
        'texts': [
            'Your Glacial Storms last 18 sec instead of 12.',
            'Your Glacial Storms strike every enemy within 9 yards instead of 6.',
            'Frostbite stacks up to 5 times at 4% a stack (20% in all) instead of 4 times at 3%.',
            'Up to 3 Glacial Storms at a time instead of 2, and Glacial Storm comes back 2 sec sooner.',
            'Your Glacial Storms deal 4% more to an enemy for each stack of Frostbite on it.',
            'Your Glacial Guardian stands 20 sec instead of 15.',
            'Your Glacial Guardian slams every 2 sec instead of 3, and reaches 15 yards instead of 10.',
            "Your Glacial Guardian's shatter deals 30% of the damage you did instead of 15%.",
            'When your Glacial Guardian shatters, Glacial Storm is ready again and a storm rises where it stood.',
            'While your Glacial Guardian stands, you take 20% less damage.',
            'Arctic Ascension lasts 25 sec instead of 20.',
            'During Arctic Ascension a storm falls every 3 sec instead of 5.',
            'Arctic Ascension makes Glacial Guardian ready again.',
            'The first strike of each storm Arctic Ascension drops gives full Frostbite.',
            'As Arctic Ascension ends, every Glacial Storm collapses: 150% of your spell power as Frost damage to '
            'every enemy within 8 yards of it.',
        ],
        'abilities': ['Longer', 'Wider', 'Deeper', 'Three', 'Biting', 'Longer', 'Iron Grip', 'Cataclysm',
                      'Cold Heart', 'Bulwark', 'Longer', 'Faster', 'Guardian', 'Full Frostbite', 'Whiteout'],
        'icons': [],
    },
})

# The Rune of the Flame Speaker (85, .agents/plans/phoenix-flame-speaker): its card's words and glyph.
RUNES += [
    (85, (255, 110, 40), 'Fire · Flame Speaker',
     'Your Flamestrikes write burning Words; Blast Wave makes them erupt.',
     "Flamestrike, Blast Wave and Dragon's Breath",
     'M12 3c2 3 5 5 5 9a5 5 0 0 1-10 0c0-4 3-6 5-9ZM5 21h14M8 18h8'),
]
BUILT.update({
    85: {
        'core': '**Flamestrike** lays a **Word of Flame**: **12 sec**, **3** at once, **4.5%** of your Fire spell '
                'power every second to every enemy in it. **Blast Wave** makes every Word **erupt** (**60%**) and '
                "grow. **Dragon's Breath** becomes the **Inferno Sermon**: a cone, a Word, and **10 sec** of instant "
                'Flamestrikes and Words burning twice as fast.',
        'slots': ['Word', 'Eruption', 'Sermon'],
        'asks': ['What your Words do', 'How they erupt', 'What the Sermon does'],
        'texts': [
            'Your Words of Flame are 11 yards across instead of 8.',
            'A Word that a new one takes the place of erupts as it goes, for half an eruption.',
            'Up to 4 Words of Flame at once instead of 3.',
            'Enemies in your Words of Flame move 40% slower.',
            'A Word of Flame burns 6% harder for each second it has burned, up to 60%.',
            'An erupting Word sets off another Word within 10 yards of it once more, for half.',
            'Eruptions deal 30% more damage.',
            "Blast Wave's cooldown is 30% shorter.",
            'An eruption brands the healthiest enemy in the Word: it burns for 50% of the eruption over 6 sec. A new '
            'brand refreshes the old one rather than stacking.',
            'An eruption leaves a pillar of flame for 3 sec: 10% of your spell power every second to every enemy '
            'within 4 yards.',
            'The Inferno Sermon lasts 15 sec instead of 10.',
            "The Sermon's cone sets its enemies burning for 60% of its hit more over 6 sec.",
            'During the Sermon, each enemy that dies in one of your Words lays a small Word under it (5 yards, 6 '
            'sec) that does not count toward your limit.',
            'As the Sermon ends, every Word erupts twice.',
            'The Inferno Sermon makes Blast Wave ready again.',
        ],
        'abilities': ['Wider', 'Last Words', 'Four', 'Searing', 'Kindled', 'Chain', 'Molten', 'Echo', 'Brand',
                      'Pillar', 'Longer', 'Tongue', 'Ashen', 'Final Word', 'Ash'],
        'icons': [],
    },
})

# The Rune of the Radiant Blade (91, .agents/plans/radiant-blade): its card's words and glyph (a sword point down
# in a sunburst).
RUNES += [
    (91, (255, 200, 90), 'Retribution · Radiant Blade',
     'Your strikes gather Divine Guidance; Divine Storm looses it as a Radiant Echo, and Blades fall from the sky.',
     'Crusader Strike, Judgements and Divine Storm',
     'M12 2v15M9 6h6M12 17l-2-3h4l-2 3ZM4 12h3M17 12h3M6 6l2 2M18 6l-2 2M6 18l2-2M18 18l-2-2M8 21h8'),
]
BUILT.update({
    91: {
        'core': 'Your melee abilities give **Divine Guidance** (up to **10**): **Crusader Strike** and '
                '**Judgements** **2**, others **1**; a Judgement **Sears** its target. **Divine Storm** spends it '
                'all: a **Radiant Echo** of **100%** of its hit plus **15%** a Guidance to every enemy within '
                '**8 yards**. From **5** Guidance, Crusader Strike calls a **Radiant Blade** (**70%** of power). '
                '**Holy Shock** becomes **Light Sear**: a **Searing Lance** (**110%**) on a lone enemy, a '
                '**Sunburst** among many, both on a Seared one.',
        'slots': ['Guidance', 'Echo', 'Sear'],
        'asks': ['How you gather Guidance', 'What the Echo does', 'How Light Sear burns'],
        'texts': [
            'You hold up to 15 Guidance, and each Guidance Divine Storm spends adds 30% to the Echo instead of 15%.',
            'Crusader Strike gives 3 Guidance, and calls a Radiant Blade from 4 Guidance instead of 5.',
            'Judgements give 5 Guidance instead of 2.',
            'Every second melee swing that lands gives a Guidance, and each Guidance you hold gives you 2% attack '
            'speed.',
            'Divine Storm keeps 2 of the Guidance it spends: the Echo counts it all, and you start again from 2.',
            '0.5 sec after the Echo, a second Echo sweeps out for 50% of its damage.',
            'An Echo that spent 7 or more Guidance also calls a Radiant Blade down on each of the 3 nearest enemies '
            'it struck.',
            'The Echo heals you and each ally within 8 yards for 5% of all the damage it dealt.',
            'Enemies the Echo strikes take 15% more damage from the Echo, Light Sear, the Blades and Scorched Ground '
            'for 6 sec.',
            'The Echo Sears every enemy it strikes, and Light Sear also sends a Searing Lance for 50% at every other '
            'Seared enemy within 8 yards of its target, spending their marks.',
            'The Searing Lance deals 40% more.',
            'The Sunburst reaches 12 yards and deals 30% more.',
            "Light Sear leaves the ground burning for 6 sec: each second it deals 4% of the Lance's damage to every "
            'enemy within 8 yards.',
            'Light Sear spends up to 5 Guidance for 45% more damage each, instead of 4% for each held.',
            "The Echo finishes Light Sear's cooldown, and your next Light Sear deals 25% more.",
        ],
        'abilities': ['Boundless', 'Calling', 'Judged', 'Fervor', 'Patient', 'Twin Echo', 'Tempest', 'Mending',
                      'Exposing', 'Searing Echo', 'Piercing', 'Wide', 'Scorched', 'Consuming', 'Echoing'],
        'icons': [],
    },
})

# The Rune of the Veilblade (92, .agents/plans/veilblade): its card's words and glyph (two daggers crossed in a
# veil).
RUNES += [
    (92, (200, 90, 255), 'Rogue · Veilblade',
     'Secret Technique fills your combo points and your finishers carve through the enemies ahead.',
     'Your combo point generators and finishers',
     'M5 4l14 16M19 4L5 20M3 7l3-3M21 7l-3-3M8 20h8M4 12c3-4 13-4 16 0'),
]
BUILT.update({
    92: {
        'core': '**Blade Flurry** becomes **Secret Technique** (**30 sec**): generators give **5** combo points, '
                'finishers strike up to **5** more enemies ahead for **50%**. **Vanish** becomes **Shadow Stalker** '
                '(**15 sec**): **15%** more damage, stealth abilities without Stealth. Each combo point spent takes '
                '**1 sec** off both.',
        'slots': ['Opening', 'Technique', 'Stalker'],
        'asks': ['What your generators do', 'What your finishers do', 'What Shadow Stalker does'],
        'texts': [
            'During Secret Technique, your generators make their target bleed for 40% of the damage they dealt over '
            '6 sec, added to what is left of it.',
            'During Secret Technique, your generators also strike up to 3 more enemies within 10 yards in front of '
            'you for 50% of their hit.',
            'During Shadow Stalker, your generators cost 30% less Energy and deal 20% more damage.',
            "A generator's critical strike takes 2 more sec off Secret Technique and Shadow Stalker.",
            'Your generators deal 50% more damage to enemies below 35% health, and each one there takes 1 more sec '
            'off Secret Technique.',
            'Slice and Dice becomes Crimson Tempest (35 Energy finisher): 1 stack a combo point on its target (10 at '
            'most, each enemy its own, 10 sec, renewed as you add more), each stack bleeding it for 3% of your '
            'attack power every 2 sec, and 30% attack speed for 6 sec, 3 sec more a combo point. During Secret '
            'Technique it also lands on up to 5 more enemies in front of you, at 50% a stack.',
            'During Secret Technique, your damaging finishers make each enemy they strike bleed for 30% of the '
            'damage it took over 6 sec, added to what is left of it.',
            'Secret Technique strikes up to 8 more enemies instead of 5, for 60% of the hit instead of 50%.',
            'A finisher of 5 combo points gives you 15 Energy back.',
            'A damaging finisher that kills its target gives you 5 combo points on the nearest enemy within 10 yards '
            'and takes 5 sec off Secret Technique.',
            'During Shadow Stalker, your generators also strike up to 3 more enemies within 8 yards of their target '
            'for 50% of their hit.',
            'During Shadow Stalker, each finisher of 5 combo points makes it last 1 sec longer (8 sec more at most).',
            'Shadow Stalker marks your target for 15 sec: it takes 20% more damage from you. If it dies, the mark '
            'passes to your next hostile target for the time left.',
            'During Shadow Stalker, your abilities that hit an enemy bleeding from you deal 20% more as Shadow '
            'damage (once a sec).',
            'As Shadow Stalker ends, up to 6 enemies within 10 yards in front of you share 40% of the direct damage '
            'your finishers dealt their targets during it, as Shadow damage.',
        ],
        'abilities': ['Crimson', 'Sweeping', 'Opportunity', 'Quickened', 'Throat Slit', 'Tempest', 'Crescendo',
                      'Fan', 'Tempo', 'Severance', 'Every Direction', 'Lingering', 'Mark', 'Blood', 'Finale'],
        'icons': [],
    },
})

# Every slot name a built rune uses, by name (the key its letters and digits only: the panel does the same).
for _name in dict.fromkeys(name for built in BUILT.values() for name in built.get('slots', [])):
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
