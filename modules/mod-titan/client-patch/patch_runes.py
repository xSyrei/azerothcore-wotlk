#!/usr/bin/env python3
"""Legendary Runes' spells (src/runes.cpp): data for patch_spells.py, which builds and writes them with the rest.

The Rune of the Sanctified Paragon (the "Rune of the Sanctified Paragon" concept doc), 90730 on:

- 90730 the rune: a buff the Hero wears while their active specialization's rune is the Sanctified Paragon;
- 90731 Sanctified Paragon: Consecration as a lasting aura around the Hero (cast Consecration to turn it on, again
  to turn it off), a tick every second (runes.cpp: the AuraScript deals it); its look: a crown of light, the rest in
  its ring (90740-90743);
- 90732 Consecration: a tick's Holy damage (its amount the script's: the Hero's Consecration rank's with its power
  and bonuses, and the aura's own share of spell power; the Hero's modifiers not again);
- 90733 Condemnation (Sanctified Condemnation): 3% a stack, up to 5, on an enemy, 2 sec (retired, three choices);
- 90734 Merciful Ground: a heal (its amount set by the script);
- 90735 Bulwark of the Paragon: Physical damage taken reduced, an enemy in the aura a stack (the script sets the
  amount: 2% a stack, 10% at most);
- 90736 Weight of the Unworthy: 15% slower, while the enemy stays in the aura (retired, three choices);
- 90737 Shelter of the Paragon: an absorb (its amount set by the script), 6 sec;
- 90738 Seat of the Paragon: 10% more output from the aura while still (a larger sigil beneath you);
- 90739 Hallowed Footsteps: a patch of sanctified ground left behind (fading glyphs), 2 sec (retired, three
  choices);
- 90740-90743 its ring, one a reach (4, 8, 12, 16 yards; runes.cpp keeps the one for the aura's reach on), hidden:
  retail's Remorseless Winter (spells/PAL_SanctifiedParagon: its meshes, gold and see-through) as a storm wall at the
  aura's edge, embers rising within; 90744-90748 retired (with 90740-90743, its first nine markers);
- 90749 its waking: the shockwave and flash as the aura turns on (a hidden 3 sec aura, its look only).

The Rune of the Stormbound Conduit (the "Rune of the Stormbound Conduit" concept doc), 90750 on:

- 90750 the rune: a buff the Hero wears while their active specialization's rune is the Stormbound Conduit; its
  procs (Lightning Bolt and Chain Lightning hits) arc (runes.cpp);
- 90751 Static Ward: an absorb the arcs build (its amount and time set by the script), lightning crackling on it;
- 90752 Stormbound Arc: a secondary arc's Nature damage (its amount set by the script, no caster modifiers), a
  strike of lightning where it lands;
- 90753 its look: Chain Lightning's bolt from the enemy it leaves to the next (cast by that enemy, no effect);
- 90760-90768 its nine modifiers' markers (Arcs, Lightning Shield, Surge: 3 each), hidden.

The Rune of Echoing Thunder (the "Rune of Echoing Thunder" concept doc), 90770 on:

- 90770 the rune: a buff the Hero wears while their active specialization's rune is Echoing Thunder; its procs
  (the Hero's dodges, parries and blocks) charge Thunder (runes.cpp);
- 90771 Thunder: the Thunder held, a stack for each 1% of maximum health (30 at most);
- 90772 Thunder Charge: the first design's storm about the Hero (unused since the redesign);
- 90773 Stormstep: shown while Thunder holds any (the dodge and parry are the script's);
- 90774 Thunder Strike: the releases' Nature damage (its amount set by the script, never a critical strike);
- 90775 Thunder Clap's release about the Hero: Thunder Clap's look (no effect);
- 90776 Thunder Ward: the released Thunder, an absorb (its amount and time set by the script);
- 90777 Deafening Peal: attack speed 9% slower for 6 sec;
- 90778 Commanding Thunder: Revenge's target deals the Hero 10% less (the script's), 6 sec;
- 90780-90788 its nine modifiers' markers (Charge, Echo, Resonance: 3 each), hidden.

The Rune of the Wellspring (the "Rune of the Wellspring" concept doc), 90790 on:

- 90790 the rune (90791, the first draft's Wellspring, is gone);
- 90792 Wellspring: the extra jump's heal (its amount set by the script), Chain Heal's bolt and its look;
- 90793 Tidal Shelter: an absorb, 4 sec; 90794 Renewing Current: healing every sec for 4 sec;
- 90795 the jump's bolt from the ally it leaves to the next (cast by that ally, no effect);
- 90800-90808 its nine modifiers' markers (Spring, Earth, Undertow: 3 each), hidden.

The Rune of the Wandering Mist (the "Rune of the Wandering Mist" concept doc), 90810 on:

- 90810 the rune; 90811 Wandering Mist: a ribbon of jade mist's heal (its amount set by the script), Vivify's
  splash look;
- 90812 lesser Enveloping Mist (Comforting Veil), retired;
- 90813 Rolling Mist: healing every sec for 8 sec;
- 90814 Jade Shelter: an absorb, 4 sec;
- 90820-90828 its first nine markers, retired (its Extended Options' block: 93125-93139, hidden).

The five after them (their own concept docs), each with its markers 20 on from its first:

- the Unbroken Onslaught, 90860 (its procs: melee abilities): Weapon Wake 90861, Bloodletting 90862, the wake's
  ground 90863, Aftershock 90864, Second Wind 90865;
- the Dawnbound Crusader, 90890: the first draft's Dawn Vow 90891 (on the ally 90892; unlearned), the echo's heal
  and damage 90894-90895, their looks 90896-90897, Sunburst's 90898, Sacred Ground 90899, Radiant Ward 90900;
- the Hollow Congregation, 90920: the acolyte's look 90921, (Hollow Flay 90922, retired), Hollow Bolt 90923, Sermon
  90924, Last Rites 90925, Martyrdom 90926;
- the Shattered Sun, 90950 (its third rework): Dawn 90951, Shatter 90953 and its looks 90954 and 90956, Sear
  90955, Burning Ice's ground 90957, Dusk 90958; Eclipse and the options' spells 93265-93273;
- the Spectral Blade, 90980: Phantom Strike 90981, Open Wound 90983 and its tick 90984, Vanishing Act 90985, Marked
  for Murder 90986; modifiers' markers 91120-91128;
- Runes of Enhancement: 91170, the source of the Uncommons' spell modifiers (family 99); the Epics' and Rares'
  strikes 91171-91177, heal 91178, Grasping Mind 91179, Phoenix 91180, Quick Recovery 91181, Alpha 91182, Hunter's
  Leap 91183, Earthen Grip 91184;
- the Wild Hunt, 91130: the Spectral Beast's look 91131, Spectral Bite 91132 (Ghostfang 91133 and its tick 91134,
  retired), Final Pounce 91136 (91135, Parting Howl's aura on the pet, retired); markers 91150-91158 retired (now
  93150-93164);
- five from their own dossiers, each one's markers 10 on from its first: Arcane Mind 91200 (Pressure 91201, Mind
  Echo 91202, Overdraw 91203, Collapse 91204, Mind Unbound 91205 and its action 91207, Deep Focus 91206, Splitting
  Missiles 91208, Arcane Ripple 91209),
  the Splintered Crown 91220 (Icicle 91221, the Splinters 91222, the Crown Volley's Icicle 91223, Frozen Field
  91224-91225, Permafrost 91226, Cold Front 91227, Ice Splinter 91228, Swift Formation 96100, Shatter's freeze
  96101; the ring of Icicles 94960-94974), Phoenix
  Wake 91240 (v4: the Phoenix's dive 91242, the phoenix's aura 91243, Phoenix Wake 91248 and its look 91259, Fire
  Blast's charges 91251, Kindling 91252, Rise of the Phoenix 91253 (the form) and 91255 (the button), Searing Talon
  91256, Cinder Storm 91258; v3's Phoenix Strike 91250 and Phoenix Flight 91254 kept only to take them back; 91241,
  91244-91247, 91249 and 91257
  retired), Astral Horizon 91260 (a Starburst's Star 91261, Ricochet's Star Bolt 91262, Astral Cleave 91263,
  Starburst 91265 and its look 91269, Star Field 91266-91267, Astral Charge 91661, its Stars 94940-94946, its Arcane
  Power 94947; Place Star 91268 kept only to take it back; 91264, 91660 and 91662-91666 retired), Guiding Light
  91280 (the star 91281, its pulse 91282 and arrival 91283, its flight's look 91284, Sheltering Light 91285, Gentle
  Passage 91286; Afterglow 91287 and Parting Grace 91288-91289 retired).
"""

import math
import random
import sys
from pathlib import Path

import patch_player
from patch_player import aura, OWN, HIDDEN, SELF_TEMPLATE, SPELL_ATTR0_NO_AURA_CANCEL, SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD

AURA_DUMMY, AURA_MOD_THREAT = 4, 10
AURA_MOD_DAMAGE_PERCENT_DONE, AURA_MOD_DAMAGE_PERCENT_TAKEN, AURA_MOD_MELEE_HASTE = 79, 87, 138
ALL_SCHOOLS = 0x7F
EFFECT_SCHOOL_DAMAGE = 2
TARGET_UNIT_TARGET_ENEMY = 6
DURATION_10S, DURATION_20S, DURATION_3S, DURATION_INFINITE = 1, 18, 27, 21
DURATION_16S, DURATION_18S = 387, 85        # SpellDuration.dbc
RANGE_VISION = 6                                    # 100 yards: a bolt flies to whoever the script names
PROC_DONE_MELEE_SPELL, PROC_DONE_MAGIC_SPELL_NEGATIVE = 0x10, 0x10000
PROC_DONE_MELEE_AUTO_ATTACK, PROC_TAKEN_MELEE_ATTACKS = 0x4, 0x8 | 0x20     # swings; swings and melee abilities

SPELL_ATTR3_ALWAYS_HIT, SPELL_ATTR3_IGNORE_CASTER_MODIFIERS = 0x40000, 0x20000000
SPELL_ATTR3_REQUIRES_OFF_HAND_WEAPON = 0x01000000
SPELL_ATTR4_CANNOT_BE_RESISTED, SPELL_ATTR4_NO_PARTIAL_IMMUNITY = 0x1, 0x800

PARAGON_ICON = 'Ability_Rune_SanctifiedParagon'    # icons/spells/: the Sanctified Paragon's own
STORM_ICON = 'Ability_Rune_StormboundConduit'     # icons/spells/: the Stormbound Conduit's own
THUNDER_ICON = 'Ability_Rune_EchoingThunder'       # icons/spells/: Echoing Thunder's own
WELLSPRING_ICON = 'Ability_Rune_Wellspring'        # icons/spells/: the Wellspring's own
MIST_ICON = 'Ability_Rune_WanderingMist'           # icons/spells/: the Wandering Mist's own
CHAIN_HEAL, VISUAL_RIPTIDE = 1064, 12994
AURA_PERIODIC_HEAL, DURATION_4S = 8, 35
SHOCKWAVE, THUNDER_CLAP = 46968, 6343
VISUAL_SHOCKWAVE, VISUAL_THUNDER_BURST, VISUAL_THUNDER_HIT = 10703, 7449, 145
SPELL_ATTR2_CANT_CRIT = 0x20000000
SPELL_ATTR2_ALLOW_WHILE_NOT_SHAPESHIFTED = 0x80000       # in a form it allows (Stances) and out of every form
DURATION_6S_INDEX = 32
LIGHTNING_BOLT, CHAIN_LIGHTNING = 403, 421
# Client SpellVisuals the Stormbound Conduit borrows (impact or state only: nothing on the Hero): a crackle looping
# on the chest (Shredder Aura's), a bolt from the sky (Storm's Fury's Call Lightning), and Chain Lightning's strike
# with a bolt from the sky.
VISUAL_CRACKLE, VISUAL_SKY_STRIKE, VISUAL_ARC_STRIKE = 10778, 12145, 12082
NATURE = 0x8
EFFECT_DUMMY, TARGET_UNIT_TARGET_ANY = 3, 25
SPELL_ATTR0_ALLOW_CAST_WHILE_DEAD = 0x800000
CONSECRATION = 26573
EXORCISM = 879                                      # a direct Holy damage spell
CRIPPLING_POISON = 3409                             # a harmful aura on an enemy (slow)
LESSER_HEAL = 2050
POWER_WORD_SHIELD = 17
HOLY = 0x2
EFFECT_HEAL, EFFECT_PERSISTENT_AREA_AURA = 10, 27
AURA_SCHOOL_ABSORB, AURA_MOD_DECREASE_SPEED, AURA_PERIODIC_DUMMY = 69, 33, 226
AURA_MOD_DAMAGE_FROM_CASTER = 271           # more damage taken from the aura's caster, %
AURA_MOD_POWER_REGEN_PERCENT, POWER_ENERGY = 110, 3     # % faster regeneration of a power
AURA_MOD_HEALING_DONE_PERCENT = 136
TARGET_UNIT_TARGET_ALLY, TARGET_DEST_CASTER, TARGET_UNIT_DEST_AREA_ENEMY = 21, 18, 16
# The script lays its grounds where it chooses (CastSpell at x, y, z): at the caster (18) would put every one at the
# Hero's feet.
TARGET_DEST_DEST = 87
RADIUS_8 = 14
DURATION_2S, DURATION_6S = 39, 32
SHOWN = {**OWN, 'Attributes': SPELL_ATTR0_NO_AURA_CANCEL, 'AttributesEx': 0,
         'AttributesEx3': SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD}
# A helper the script casts: free, instant, off the global cooldown, no cooldown of its own.
FREE = {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
        'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'ManaCostPercentage': 0, 'CastingTimeIndex': 1,
        'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0}


def buff(spell_id, name, icon, text, duration, effects, hidden=False, stacks=0):
    return {'id': spell_id, 'copy': SELF_TEMPLATE, 'name': name, 'icon': icon,
            'description': '' if hidden else text, 'tooltip': '' if hidden else text,
            'set': {**(HIDDEN if hidden else SHOWN), 'DurationIndex': duration, 'StackAmount': stacks},
            'clear': [1, 2, 3], 'effects': effects}


SPELLS = []

# The Rune of the Sanctified Paragon (90730 on; runes.cpp's Sanctified Paragon section).
# A debuff's kind (Spell.dbc Dispel, Mechanic): Magic, not the Crippling Poison it is copied from (every rune debuff
# showed as a poison); the physical damage over time a Bleed instead (harmful).
DISPEL_NONE, DISPEL_MAGIC, DISPEL_DISEASE = 0, 1, 3
MECHANIC_BLEED = 15
HARMFUL = {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
           'RangeIndex': RANGE_VISION, 'SpellVisual': 0, 'ProcFlags': 0, 'ProcChance': 101,
           'Dispel': DISPEL_MAGIC, 'SpellMechanic': 0}
SPELLS += [
    buff(90730, 'Rune of the Sanctified Paragon', PARAGON_ICON,
         'Consecration becomes an aura you turn on and off. While on, it follows you and every second deals Holy '
         'damage to each enemy within 8 yards, 5% more for each other enemy in it, for 1% of your base mana a second. '
         'It guards you or heals your group as your choices make it.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {
        **buff(90731, 'Sanctified Paragon', 'Spell_Holy_InnerFire',
               'Sanctifying the ground about you every second, for 1% of your base mana.',
               DURATION_INFINITE, {1: {**aura(AURA_PERIODIC_DUMMY, 1, 0), 'Amplitude': 1000}}),
        'visual': 'SanctifiedParagon',
    },
    {
        'id': 90732, 'copy': EXORCISM, 'name': 'Consecration', 'icon': 'Spell_Holy_InnerFire',
        'description': 'Sanctified ground.', 'tooltip': '',
        'set': {**HARMFUL, 'SchoolMask': HOLY, 'AttributesEx3': SPELL_ATTR3_IGNORE_CASTER_MODIFIERS},
        'effects': {1: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
        'clear': [2, 3],
    },
    {
        'id': 90733, 'copy': CRIPPLING_POISON, 'name': 'Condemnation', 'icon': 'Spell_Holy_RighteousFury',
        'description': 'Taking 3% more damage from Consecration a stack.',
        'tooltip': 'Taking $s1% more damage from the Paragon\'s Consecration a stack.',
        'set': {**HARMFUL, 'DurationIndex': DURATION_2S, 'StackAmount': 5, 'SchoolMask': HOLY},
        'effects': {1: {**aura(AURA_DUMMY, 3, 0), 'TargetA': TARGET_UNIT_TARGET_ENEMY}},
        'clear': [2, 3],
    },
    {
        'id': 90734, 'copy': LESSER_HEAL, 'name': 'Merciful Ground', 'icon': 'Spell_Holy_HealingAura',
        'description': 'Sanctified ground mends you.', 'tooltip': '',
        'set': {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
                'RangeIndex': RANGE_VISION, 'SchoolMask': HOLY},
        'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'TargetA': TARGET_UNIT_TARGET_ALLY, 'TargetB': 0}},
        'clear': [2, 3],
    },
    buff(90735, 'Bulwark of the Paragon', 'Spell_Holy_DevotionAura',
         'Physical damage taken reduced by $s1%: the enemies in your Consecration.', DURATION_2S,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -2, 0x1)}, stacks=5),     # Physical
    {
        'id': 90736, 'copy': CRIPPLING_POISON, 'name': 'Weight of the Unworthy', 'icon': 'Spell_Holy_SealOfWrath',
        'description': 'Movement speed reduced by 15%.', 'tooltip': 'Movement speed reduced by $s1%.',
        'set': {**HARMFUL, 'DurationIndex': DURATION_2S, 'SchoolMask': HOLY},
        'effects': {1: {**aura(AURA_MOD_DECREASE_SPEED, -15, 0), 'TargetA': TARGET_UNIT_TARGET_ENEMY}},
        'clear': [2, 3],
    },
    {
        'id': 90737, 'copy': POWER_WORD_SHIELD, 'name': 'Shelter of the Paragon', 'icon': 'Spell_Holy_PowerWordShield',
        'description': 'Absorbs damage.', 'tooltip': 'Absorbs damage.',
        'set': {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
                'RangeIndex': RANGE_VISION, 'DurationIndex': DURATION_6S, 'SchoolMask': HOLY},
        'effects': {1: {'Effect': 6, 'Aura': AURA_SCHOOL_ABSORB, 'BasePoints': 0, 'DieSides': 1,
                        'RealPointsPerLevel': 0.0, 'MiscValue': ALL_SCHOOLS, 'TargetA': TARGET_UNIT_TARGET_ALLY,
                        'TargetB': 0}},
        'clear': [2, 3],
    },
    {
        **buff(90738, 'Seat of the Paragon', 'Spell_Holy_HolyGuidance',
               'Standing your ground: your Sanctified Paragon\'s output is 10% higher.', DURATION_INFINITE,
               {1: aura(AURA_DUMMY, 10, 0)}),
        'visual': 'SeatOfTheParagon',
    },
    {
        'id': 90739, 'copy': CONSECRATION, 'name': 'Hallowed Footsteps', 'icon': 'Spell_Holy_InnerFire',
        'description': '', 'tooltip': '', 'visual': 'HallowedFootsteps',
        'set': {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
                'DurationIndex': DURATION_2S, 'RangeIndex': RANGE_VISION},
        'effects': {1: {'Effect': EFFECT_PERSISTENT_AREA_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 1,
                        'RealPointsPerLevel': 0.0, 'Amplitude': 0, 'TargetA': TARGET_DEST_DEST,
                        'TargetB': TARGET_UNIT_DEST_AREA_ENEMY, 'RadiusIndex': RADIUS_8}},
    },
]
SPELLS += [{
    'id': 90749, 'copy': SELF_TEMPLATE, 'name': 'Sanctified Paragon', 'icon': 'Spell_Holy_InnerFire',
    'description': '', 'tooltip': '', 'visual': 'SanctifiedParagonAwaken',
    'set': {**HIDDEN, 'DurationIndex': DURATION_3S}, 'clear': [1, 2, 3], 'effects': {1: aura(AURA_DUMMY, 1, 0)},
}]
PARAGON_MODIFIERS = [
    ('Boundless Sanctity', 'Hallowed Footsteps', 'Seat of the Paragon'),
    ('Sanctified Condemnation', 'Merciful Ground', 'Shelter of the Paragon'),
    ('Bulwark of the Paragon', 'Weight of the Unworthy', 'Measured Devotion'),
]
# Its markers: the Extended Options' block (93050, below); 90740-90748 retired (90740-90743 its rings since).
# Its ring, one a reach (runes.cpp's ParagonRing): the storm wall and embers (EFFECTS below), hidden.
PARAGON_REACHES = (4, 8, 12, 16)                    # yards: Hallowed Footsteps, the aura, Boundless Sanctity; + Charge
SPELLS += [{**buff(90740 + i, 'Sanctified Paragon', 'Spell_Holy_InnerFire', '', DURATION_INFINITE,
                   {1: aura(AURA_DUMMY, 1, 0)}, hidden=True), 'visual': f'SanctifiedParagonRing{reach}'}
           for i, reach in enumerate(PARAGON_REACHES)]

# Its look (patch_spells.EFFECTS / VISUALS): a storm of Holy light about the Hero, from two retail Remorseless Winter
# exports (spells/PAL_SanctifiedParagon, wow.export glTFs; every texture made gray so the tint is the color):
# deathknight_remorselesswinter_state's storm (mesh 2, its own smoke band) with blades of light (the crane kick's
# streak) whipping round it and cfx_deathknight_remorselesswinter_aura01's rising funnel (mesh 0), all spread out to a
# low wall at the aura's edge with the middle left clear (hollow, its edge faded in; fade_top: its top fading out;
# stretch: the Hero and what is about them stay in sight), faint as a mist; flakes of light tumbling up through the
# aura (retail's flipping snowflake, an 8-frame flipbook), embers and sparks; a crown of light above the head; a
# shockwave and flash as it wakes (90749). No floor. The sigil and glyph of Seat of the Paragon and Hallowed Footsteps
# are ours (build_paragon_art.py). The storm and the embers are built for 8 yards and copied at each reach (its rings,
# 90740-90743: paragon_ring below); the crown is 90731's own.
PARAGON = 'PAL_SanctifiedParagon'
GOLD, PALE_GOLD, WHITE_GOLD = (1.0, 0.72, 0.25), (1.0, 0.86, 0.5), (1.0, 0.96, 0.82)
DEEP_GOLD = (1.0, 0.55, 0.12)                       # the mist's warmest: vibrant, not white (additive)
STATE = f'{PARAGON}/deathknight_remorselesswinter_state.gltf'
AURA = f'{PARAGON}/cfx_deathknight_remorselesswinter_aura01.gltf'
EFFECTS = {
    'SanctifiedParagon': {'model': 'PAL_SanctifiedParagon', 'effect': 7151, 'shape': 'spun',
                          'textures': (f'{PARAGON}/beam_smokegrey', f'{PARAGON}/streak_halfcircle_01',
                                       f'{PARAGON}/7fx_wavey_mask_02_vert'),
                          'options': {'export': (STATE, AURA), 'layers': (
                              # the storm, spread out to the aura's edge: retail's swirl without its middle
                              # (hollow), stretched to a low wall about 6 to 8 yards out, under 2 yards high
                              {'source': 0, 'mesh': 2, 'texture': 0, 'tint': GOLD, 'alpha': 0.1,
                               'turn': 1.6, 'scroll': (-0.6, 0.0), 'hollow': 1.8, 'fade_top': 0.45,
                               'stretch': (2.8, 2.8, 0.42)},
                              {'source': 0, 'mesh': 2, 'texture': 0, 'tint': DEEP_GOLD, 'alpha': 0.085, 'turn': 2.4,
                               'scroll': (0.4, 0.1), 'hollow': 1.8, 'fade_top': 0.45, 'stretch': (2.6, 2.6, 0.38)},
                              # blades of light whipping round that wall
                              {'source': 0, 'mesh': 2, 'texture': 1, 'tint': PALE_GOLD, 'alpha': 0.17, 'turn': 1.3,
                               'hollow': 1.8, 'fade_top': 0.45, 'stretch': (2.7, 2.7, 0.4)},
                              {'source': 0, 'mesh': 2, 'texture': 1, 'tint': GOLD, 'alpha': 0.13, 'turn': -1.9,
                               'flicker': (0.45, 0.3), 'hollow': 1.8, 'fade_top': 0.45, 'stretch': (2.5, 2.5, 0.35)},
                              # light rising at the boundary (aura01's funnel, its outer part, low)
                              {'source': 1, 'mesh': 0, 'texture': 2, 'tint': GOLD, 'alpha': 0.1, 'turn': 5.0,
                               'scroll': (0.0, -0.8), 'hollow': 2.6, 'fade_top': 0.45,
                               'stretch': (1.85, 1.85, 0.35)})}},
    # Light about the Hero, spread out through the aura (the chest slot): flakes of light tumbling up and spiralling
    # with the storm (retail's flipping snowflake: 8 frames), embers and sparks; the middle left clear.
    'SanctifiedParagonEmbers': {'model': 'PAL_SanctifiedParagonEmbers', 'effect': 7152, 'shape': 'mist',
                                'textures': (f'{PARAGON}/snowflake_flipping_01', f'{PARAGON}/ember_offset_grey',
                                             'MONK_Flare'),
                                'options': {'layers': (
                                    {'texture': 0, 'sheet': (8, 1), 'flip': 0.8, 'tint': WHITE_GOLD, 'alpha': 1.0,
                                     'turn': 3.0, 'pulse': 0, 'rise': (3.0, 1.8),
                                     'cards': tuple((r, -1.0 + 0.15 * (i % 4), 0.32) for i, r in enumerate(
                                         (3.0, 4.2, 5.4, 6.6, 7.4, 3.6, 4.8, 6.0, 7.0, 3.3, 5.1, 6.3, 7.6, 4.5)))},
                                    {'texture': 1, 'tint': WHITE_GOLD, 'alpha': 1.0, 'turn': -3.4, 'pulse': 0.7,
                                     'rise': (3.4, 1.4), 'cards': tuple((r, -1.0, 0.22) for r in
                                                                        (2.8, 3.6, 4.4, 5.2, 6.0, 6.8, 7.6, 3.2, 5.6,
                                                                         4.0, 6.4, 7.2))},
                                    {'texture': 2, 'tint': WHITE_GOLD, 'alpha': 1.0, 'turn': 4.0, 'pulse': 0.5,
                                     'rise': (2.6, 1.2), 'cards': tuple((r, -0.8, 0.16) for r in
                                                                        (3.0, 4.6, 6.2, 7.4, 3.8, 5.4, 7.0, 5.0))})}},
    # A crown of light above the head: motes of light circling a soft halo.
    'SanctifiedParagonCrown': {'model': 'PAL_SanctifiedParagonCrown', 'effect': 7155, 'shape': 'mist',
                               'textures': ('MONK_Flare', 'MONK_Glow'),
                               'options': {'layers': (
                                   {'texture': 1, 'tint': GOLD, 'alpha': 0.5, 'pulse': 1.6,
                                    'cards': ((0.0, 0.45, 0.9),)},
                                   {'texture': 0, 'tint': WHITE_GOLD, 'alpha': 1.0, 'turn': 2.5, 'pulse': 0,
                                    'cards': tuple((0.38, 0.45, 0.16) for _ in range(8))},
                                   {'texture': 0, 'tint': GOLD, 'alpha': 0.9, 'turn': -3.5, 'pulse': 0.8,
                                    'cards': tuple((0.24, 0.55, 0.12) for _ in range(5))})}},
    # Waking (90749, cast as the aura turns on): a golden shockwave rolling out and a flash of light.
    'SanctifiedParagonAwaken': {'model': 'PAL_SanctifiedParagonAwaken', 'effect': 7156, 'shape': 'burst',
                                'textures': (f'{PARAGON}/shockwavewater1extreme', 'MONK_Glow', None),
                                'options': {'size': 16.0, 'ring_tint': GOLD, 'ring_blend': 4, 'flash_sheet': False,
                                            'flash_tint': WHITE_GOLD,
                                            'ring': {'scale': ([0, 250, 650], [1.0, 16.0, 17.0]),
                                                     'fade': ([0, 150, 550, 800], [0x7FFF, 0x7FFF, 0, 0])}}},
    # Seat of the Paragon: a larger holy sigil beneath the Hero while the bonus is on.
    'SeatOfTheParagon': {'model': 'PAL_SeatOfTheParagon', 'effect': 7153, 'shape': 'zone',
                         'textures': (f'{PARAGON}/holy_sigil', f'{PARAGON}/holy_inscriptions'),
                         'options': {'layers': (
                             {'texture': 0, 'size': 12.0, 'height': 0.12, 'tint': GOLD, 'alpha': 0.6, 'turn': 24.0,
                              'blend': 4},
                             {'texture': 1, 'size': 12.5, 'height': 0.16, 'tint': PALE_GOLD, 'alpha': 0.7,
                              'blend': 4})}},
    # Hallowed Footsteps: fading golden inscriptions where the Hero walked.
    'HallowedFootsteps': {'model': 'PAL_HallowedFootsteps', 'effect': 7154, 'shape': 'zone',
                          'textures': (f'{PARAGON}/holy_glyph',),
                          'options': {'layers': (
                              {'texture': 0, 'size': 8.0, 'height': 0.1, 'tint': GOLD, 'alpha': 0.5, 'turn': 18.0,
                               'blend': 4},)}},
}


def paragon_ring(key, reach, effect):
    """EFFECTS[key] (built for the aura's 8 yards) at another reach: the storm's stretch across (x, y) times reach / 8
    (hollow and soft are yards before stretch, so the clear middle grows with it; the wall's height, z, kept); the
    embers' cards that much farther out (their size and height kept), as many more or fewer as keeps them as close
    together about the ring."""
    k = reach / 8.0
    spec = EFFECTS[key]
    layers = []
    for layer in spec['options']['layers']:
        layer = dict(layer)
        if 'stretch' in layer:
            x, y, z = layer['stretch']
            layer['stretch'] = (round(x * k, 3), round(y * k, 3), z)
        if 'cards' in layer:
            cards = layer['cards']
            count = max(4, round(len(cards) * k))
            layer['cards'] = tuple((round(cards[i % len(cards)][0] * k, 3), *cards[i % len(cards)][1:])
                                   for i in range(count))
        layers.append(layer)
    return {**spec, 'model': f'{spec["model"]}{reach}', 'effect': effect,
            'options': {**spec['options'], 'layers': tuple(layers)}}


# The rings' own copies (8 yards: the two above), effects 8100-8105.
for _i, _reach in enumerate(r for r in PARAGON_REACHES if r != 8):
    EFFECTS[f'SanctifiedParagon{_reach}'] = paragon_ring('SanctifiedParagon', _reach, 8100 + _i * 2)
    EFFECTS[f'SanctifiedParagonEmbers{_reach}'] = paragon_ring('SanctifiedParagonEmbers', _reach, 8101 + _i * 2)
# The Rune of the Stormbound Conduit (90750 on; runes.cpp's Stormbound Conduit section).
STORM_RUNE = buff(90750, 'Rune of the Stormbound Conduit', STORM_ICON,
                  'Lightning Bolt, Chain Lightning and Stormstrike add charges to your Lightning Shield, up to 9. '
                  'Earth Shock releases every charge above 3 as Fulmination, 10% stronger for each charge released.',
                  DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)})
# Its procs: Lightning Bolt and Chain Lightning land as harmful spells; the script picks them out.
STORM_RUNE['set'] = {**STORM_RUNE['set'], 'ProcFlags': PROC_DONE_MAGIC_SPELL_NEGATIVE, 'ProcChance': 101}
SPELLS += [
    STORM_RUNE,
    {
        'id': 90751, 'copy': POWER_WORD_SHIELD, 'name': 'Static Ward', 'icon': 'Spell_Nature_LightningOverload',
        'description': 'Absorbs damage.', 'tooltip': 'Absorbs damage.',
        'set': {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
                'RangeIndex': 1, 'DurationIndex': DURATION_6S, 'SchoolMask': NATURE, 'SpellVisual': VISUAL_CRACKLE},
        'effects': {1: {'Effect': 6, 'Aura': AURA_SCHOOL_ABSORB, 'BasePoints': 0, 'DieSides': 1,
                        'RealPointsPerLevel': 0.0, 'MiscValue': ALL_SCHOOLS, 'TargetA': 1, 'TargetB': 0}},
        'clear': [2, 3],
    },
    {
        'id': 90752, 'copy': LIGHTNING_BOLT, 'name': 'Stormbound Arc', 'icon': 'Spell_Nature_ChainLightning',
        'description': 'An arc of lightning (Forked Conduit).', 'tooltip': '',
        'set': {**HARMFUL, 'Speed': 0.0, 'SchoolMask': NATURE, 'SpellVisual': VISUAL_ARC_STRIKE,
                'AttributesEx3': SPELL_ATTR3_ALWAYS_HIT | SPELL_ATTR3_IGNORE_CASTER_MODIFIERS,
                'AttributesEx4': SPELL_ATTR4_NO_PARTIAL_IMMUNITY | SPELL_ATTR4_CANNOT_BE_RESISTED},
        'effects': {1: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'ChainTarget': 0, 'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
        'clear': [2, 3],
    },
    {
        'id': 90753, 'copy': CHAIN_LIGHTNING, 'name': 'Stormbound Arc', 'icon': 'Spell_Nature_ChainLightning',
        'description': '', 'tooltip': '',
        'set': {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0,
                'SpellFamilyFlags2': 0, 'RangeIndex': RANGE_VISION, 'Speed': 0.0, 'ProcFlags': 0,
                'Attributes': SPELL_ATTR0_ALLOW_CAST_WHILE_DEAD},
        'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                        'RealPointsPerLevel': 0.0, 'ChainTarget': 0, 'TargetA': TARGET_UNIT_TARGET_ANY,
                        'TargetB': 0}},
        'clear': [2, 3],
    },
]
# The Stormbound Conduit's markers: the Extended Options' block (93225, below); 90760-90768 retired.

# The Rune of Echoing Thunder (90770 on; runes.cpp's Echoing Thunder section).
THUNDER = 'WAR_EchoingThunder'
STORM_BLUE, PALE_BLUE = (0.45, 0.7, 1.0), (0.75, 0.88, 1.0)
SPELLS += [
    {
        **buff(90770, 'Rune of Echoing Thunder', THUNDER_ICON,
               'Attacks you dodge, parry or block charge Thunder, up to 20% of your maximum health. Revenge and '
               'Thunder Clap release it as Thunder Ward, a shield three times that size, and a Thunder Strike that '
               'deals Nature damage.',
               DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    },
    buff(90771, 'Thunder', 'Spell_Nature_ThunderClap',
         'Thunder held: 1% of your maximum health a stack. Revenge and Thunder Clap release it as Thunder Ward.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=30),
    buff(90773, 'Stormstep', THUNDER_ICON,
         'You dodge and parry your target\'s attacks more often.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {
        **buff(90772, 'Thunder Charge', 'Spell_Nature_ThunderClap',
               'Charged: your next Shield Slam releases a Thunder Echo.', DURATION_INFINITE,
               {1: aura(AURA_DUMMY, 1, 0)}),
        'visual': 'ThunderfieldMarch',
    },
    {
        'id': 90774, 'copy': LIGHTNING_BOLT, 'name': 'Thunder Strike', 'icon': 'Spell_Nature_ThunderClap',
        'description': 'The thunder released.', 'tooltip': '',
        'set': {**HARMFUL, 'Speed': 0.0, 'SchoolMask': NATURE, 'SpellVisual': VISUAL_THUNDER_HIT,
                'AttributesEx2': SPELL_ATTR2_CANT_CRIT,
                'AttributesEx3': SPELL_ATTR3_ALWAYS_HIT | SPELL_ATTR3_IGNORE_CASTER_MODIFIERS,
                'AttributesEx4': SPELL_ATTR4_NO_PARTIAL_IMMUNITY | SPELL_ATTR4_CANNOT_BE_RESISTED},
        'effects': {1: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'ChainTarget': 0, 'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
        'clear': [2, 3],
    },
    {
        'id': 90775, 'copy': SELF_TEMPLATE, 'name': 'Thunder Strike', 'icon': 'Spell_Nature_ThunderClap',
        'description': '', 'tooltip': '',
        'set': {**HIDDEN, 'Attributes': SPELL_ATTR0_ALLOW_CAST_WHILE_DEAD, 'SpellVisual': VISUAL_THUNDER_BURST,
                'DurationIndex': 0},
        'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'TargetA': 1, 'TargetB': 0}},
        'clear': [2, 3],
    },
    {
        'id': 90776, 'copy': POWER_WORD_SHIELD, 'name': 'Thunder Ward',
        'icon': THUNDER_ICON,
        'description': 'Absorbs damage.', 'tooltip': 'Absorbs damage.',
        'set': {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
                'RangeIndex': 1, 'DurationIndex': DURATION_10S, 'SchoolMask': 1},
        'effects': {1: {'Effect': 6, 'Aura': AURA_SCHOOL_ABSORB, 'BasePoints': 0, 'DieSides': 1,
                        'RealPointsPerLevel': 0.0, 'MiscValue': ALL_SCHOOLS, 'TargetA': 1, 'TargetB': 0}},
        'clear': [2, 3],
    },
    {
        'id': 90777, 'copy': CRIPPLING_POISON, 'name': 'Deafening Peal', 'icon': 'Spell_Nature_ThunderClap',
        'description': 'Attack speed reduced by 9%.', 'tooltip': 'Attack speed reduced by 9%.',
        'set': {**HARMFUL, 'DurationIndex': DURATION_6S_INDEX, 'SchoolMask': NATURE},
        'effects': {1: {**aura(AURA_MOD_MELEE_HASTE, -9, 0), 'TargetA': TARGET_UNIT_TARGET_ENEMY}},
        'clear': [2, 3],
    },
    {
        'id': 90778, 'copy': CRIPPLING_POISON, 'name': 'Commanding Thunder', 'icon': 'Spell_Nature_ThunderClap',
        'description': 'Damage dealt to the warrior reduced by 10%.',
        'tooltip': 'Damage dealt to the warrior reduced by 10%.',
        'set': {**HARMFUL, 'DurationIndex': DURATION_6S_INDEX, 'SchoolMask': NATURE},
        'effects': {1: {**aura(AURA_DUMMY, 1, 0), 'TargetA': TARGET_UNIT_TARGET_ENEMY}},
        'clear': [2, 3],
    },
]
# The rune's procs: melee attacks on the Hero; the script keeps the dodged, parried and blocked (spell_proc).
SPELLS[[_s['id'] for _s in SPELLS].index(90770)]['set'].update({'ProcFlags': PROC_TAKEN_MELEE_ATTACKS,
                                                                 'ProcChance': 101})
# Echoing Thunder's markers: the Extended Options' block (93200, below); 90780-90788 retired.

# The Rune of the Wellspring (90790 on) and of the Wandering Mist (90810 on; runes.cpp's sections of theirs).
HEAL_SET = {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
            'RangeIndex': RANGE_VISION, 'SchoolMask': NATURE, 'AttributesEx2': SPELL_ATTR2_CANT_CRIT,
            'AttributesEx3': SPELL_ATTR3_IGNORE_CASTER_MODIFIERS, 'ProcFlags': 0}


def periodic_heal(spell_id, name, icon, text, duration, visual=None):
    """A heal over time the script casts (its tick set by the script), every sec."""
    spell = {'id': spell_id, 'copy': LESSER_HEAL, 'name': name, 'icon': icon, 'description': text,
             'tooltip': 'Healing every second.', 'set': {**HEAL_SET, 'DurationIndex': duration},
             'effects': {1: {'Effect': 6, 'Aura': AURA_PERIODIC_HEAL, 'Amplitude': 1000, 'BasePoints': 0,
                             'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_UNIT_TARGET_ALLY,
                             'TargetB': 0}},
             'clear': [2, 3]}
    if visual:
        spell['visual'] = visual
    return spell


def absorb(spell_id, name, icon, duration):
    return {'id': spell_id, 'copy': POWER_WORD_SHIELD, 'name': name, 'icon': icon, 'description': 'Absorbs damage.',
            'tooltip': 'Absorbs damage.', 'set': {**HEAL_SET, 'DurationIndex': duration},
            'effects': {1: {'Effect': 6, 'Aura': AURA_SCHOOL_ABSORB, 'BasePoints': 0, 'DieSides': 1,
                            'RealPointsPerLevel': 0.0, 'MiscValue': ALL_SCHOOLS, 'TargetA': TARGET_UNIT_TARGET_ALLY,
                            'TargetB': 0}},
            'clear': [2, 3]}


SPELLS += [
    buff(90790, 'Rune of the Wellspring', WELLSPRING_ICON,
         'Healing Wave, Lesser Healing Wave or Riptide places your Wellspring on its target. Your heals on them fill '
         'it. Below 40% health it bursts onto them; Chain Heal on them pours it onto the group.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {
        'id': 90792, 'copy': LESSER_HEAL, 'name': 'Wellspring', 'icon': 'Spell_Nature_HealingWaveGreater',
        'description': 'A current of the Wellspring.', 'tooltip': '',
        'set': {**HEAL_SET, 'SpellVisual': 3659},
        'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'TargetA': TARGET_UNIT_TARGET_ALLY, 'TargetB': 0}},
        'clear': [2, 3],
    },
    absorb(90793, 'Tidal Shelter', 'Spell_Frost_SummonWaterElemental', DURATION_4S),
    periodic_heal(90794, 'Renewing Current', 'Spell_Nature_Rejuvenation', 'Healing over time.', DURATION_4S),
    {
        'id': 90795, 'copy': CHAIN_HEAL, 'name': 'Wellspring', 'icon': 'Spell_Nature_HealingWaveGreater',
        'description': '', 'tooltip': '',
        'set': {**FREE, 'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0,
                'SpellFamilyFlags2': 0, 'RangeIndex': RANGE_VISION, 'Speed': 0.0, 'ProcFlags': 0,
                'Attributes': SPELL_ATTR0_ALLOW_CAST_WHILE_DEAD},
        'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                        'RealPointsPerLevel': 0.0, 'ChainTarget': 0, 'TargetA': TARGET_UNIT_TARGET_ANY,
                        'TargetB': 0}},
        'clear': [2, 3],
    },
    buff(90810, 'Rune of the Wandering Mist', MIST_ICON,
         'While you channel Soothing Mist, every heal of yours on its target spills over: a Wandering Mist heals your '
         'most injured other ally within 20 yards for 180% of it. Vivify and Enveloping Mist on your Soothing Mist '
         'target go off at once without breaking the channel.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {
        'id': 90811, 'copy': LESSER_HEAL, 'name': 'Wandering Mist', 'icon': 'Ability_Monk_SoothingMists',
        'description': 'A ribbon of jade mist.', 'tooltip': '', 'visual': 'VivifySplash',
        'set': {**HEAL_SET},
        'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'TargetA': TARGET_UNIT_TARGET_ALLY, 'TargetB': 0}},
        'clear': [2, 3],
    },
    # 90812 (Comforting Veil's lesser Enveloping Mist): retired with its option by the three choices.
    # Rolling Mist: 8 sec (SpellDuration 31) since the three choices.
    periodic_heal(90813, 'Rolling Mist', 'Ability_Monk_SoothingMists', 'A rolling mist.', 31),
    absorb(90814, 'Jade Shelter', 'Ability_Monk_SoothingMists', DURATION_4S),
]
# The Wellspring's and the Wandering Mist's markers: the Extended Options' blocks (93175, 93125, below); 90800-90808
# and 90820-90828 retired.

# ---- The runes after them (runes.cpp's sections of theirs): 90860 Unbroken Onslaught, 90890 the Dawnbound
# Crusader, 90920 the Hollow Congregation, 90950 the Shattered Sun; each one's modifiers' markers 20 on from its first.
# 90830-90859 were the removed Threefold Grave's, but for Bloodletting 90833 and Hollow Flay 90834.
ONSLAUGHT_ICON = 'Ability_Rune_UnbrokenOnslaught'
DAWN_ICON = 'Ability_Rune_DawnboundCrusader'
HOLLOW_ICON = 'Ability_Rune_HollowCongregation'
SUN_ICON = 'Ability_Rune_ShatteredSun'
PHYSICAL, FIRE, FROST, SHADOW, FROSTFIRE = 0x1, 0x4, 0x10, 0x20, 0x14
AURA_PERIODIC_DAMAGE, AURA_MOD_ROOT = 3, 26
TARGET_UNIT_CASTER = 1
DURATION_8S, DURATION_12S, DURATION_15S = 31, 29, 8
RANGE_40 = 5
MIND_FLAY, SHADOW_BOLT, HOLY_SHOCK_DAMAGE = 15407, 686, 25912
VISUAL_FROST_NOVA, VISUAL_BLAST_WAVE, VISUAL_HOLY_NOVA, VISUAL_MIND_BLAST = 17, 963, 3643, 3057
VISUAL_SHADOW_BOLT, VISUAL_HOLY_SHOCK, VISUAL_HOLY_SHOCK_HEAL, VISUAL_BEACON = 64, 128, 135, 11876
NO_FAMILY = {'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0}
SPELL_ATTR3_DOT_STACKING = 0x80          # stacks separately for each caster
SCRIPTED = {'AttributesEx3': SPELL_ATTR3_IGNORE_CASTER_MODIFIERS}


def action(spell_id, name, icon, text, cooldown, target=TARGET_UNIT_CASTER, range_index=1, visual=0):
    """An action a rune teaches while it is bound: instant, free, off the global cooldown; the script does it."""
    return {'id': spell_id, 'copy': SELF_TEMPLATE, 'name': name, 'icon': icon, 'description': text,
            'tooltip': '', 'set': {**FREE, **NO_FAMILY, 'RecoveryTime': cooldown, 'RangeIndex': range_index,
                                   'DurationIndex': 0, 'SpellVisual': visual, 'ProcFlags': 0},
            'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                            'RealPointsPerLevel': 0.0, 'TargetA': target, 'TargetB': 0}},
            'clear': [2, 3]}


def strike(spell_id, name, icon, school, visual=0, text='', key=None, modifiers=False):
    """Damage on an enemy (its amount set by the script: a share of a hit, the Hero's bonuses already in it; or,
    modifiers, raw power the Hero's damage bonuses and talents then raise as the core applies them)."""
    spell = {'id': spell_id, 'copy': LIGHTNING_BOLT, 'name': name, 'icon': icon, 'description': text,
             'tooltip': '', 'set': {**HARMFUL, 'Speed': 0.0, 'SchoolMask': school, 'SpellVisual': visual,
                                    'AttributesEx3': SPELL_ATTR3_ALWAYS_HIT
                                    | (0 if modifiers else SPELL_ATTR3_IGNORE_CASTER_MODIFIERS),
                                    'AttributesEx4': SPELL_ATTR4_NO_PARTIAL_IMMUNITY | SPELL_ATTR4_CANNOT_BE_RESISTED},
             'effects': {1: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 0, 'DieSides': 1,
                             'RealPointsPerLevel': 0.0, 'ChainTarget': 0, 'TargetA': TARGET_UNIT_TARGET_ENEMY,
                             'TargetB': 0}},
             'clear': [2, 3]}
    if key:
        spell['visual'] = key
    return spell


def harmful(spell_id, name, icon, text, duration, effect, school, key=None):
    """An aura on an enemy: effect (an aura() dict), its tick set by the script for damage over time. Each Hero's
    own (stacks separately for each caster): the same aura of two Heroes on one enemy replaced the first's (a
    second Shattered Sun player's Sunshards took the first's)."""
    spell = {'id': spell_id, 'copy': CRIPPLING_POISON, 'name': name, 'icon': icon, 'description': text,
             'tooltip': text, 'set': {**HARMFUL, 'DurationIndex': duration, 'SchoolMask': school, **SCRIPTED,
                                      'AttributesEx3': SPELL_ATTR3_IGNORE_CASTER_MODIFIERS | SPELL_ATTR3_DOT_STACKING
                                      | SPELL_ATTR3_ALWAYS_HIT,      # a rune's own debuff never misses
                                      'AttributesEx4': SPELL_ATTR4_NO_PARTIAL_IMMUNITY
                                      | SPELL_ATTR4_CANNOT_BE_RESISTED},
             'effects': {1: {**effect, 'TargetA': TARGET_UNIT_TARGET_ENEMY}}, 'clear': [2, 3]}
    if key:
        spell['visual'] = key
    return spell


def dot(spell_id, name, icon, school, duration, text):
    """Damage over time: a periodic dummy each second, its damage the script's own spell (spell_titan_rune_dot).
    Physical damage over time is a Bleed: no dispel type, the bleed mechanic (shown so, and bleed effects count it)."""
    spell = harmful(spell_id, name, icon, text, duration, {**aura(AURA_PERIODIC_DUMMY, 1, 0), 'Amplitude': 1000},
                    school)
    if school == PHYSICAL:
        spell['set'].update({'Dispel': DISPEL_NONE, 'SpellMechanic': MECHANIC_BLEED})
    return spell


def ground(spell_id, name, icon, key, duration):
    """A patch of ground the script lays (a dynamic object: its look only)."""
    return {'id': spell_id, 'copy': CONSECRATION, 'name': name, 'icon': icon, 'description': '', 'tooltip': '',
            'visual': key, 'set': {**FREE, **NO_FAMILY, 'DurationIndex': duration, 'RangeIndex': RANGE_VISION},
            'effects': {1: {'Effect': EFFECT_PERSISTENT_AREA_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 1,
                            'RealPointsPerLevel': 0.0, 'Amplitude': 0, 'TargetA': TARGET_DEST_DEST,
                            'TargetB': TARGET_UNIT_DEST_AREA_ENEMY, 'RadiusIndex': RADIUS_8}}}


def look(spell_id, name, icon, visual, target=1):
    """A look only: cast by a unit on itself (target 1) or at another (TARGET_UNIT_TARGET_ANY), no effect."""
    return {'id': spell_id, 'copy': SELF_TEMPLATE, 'name': name, 'icon': icon, 'description': '', 'tooltip': '',
            'set': {**HIDDEN, 'Attributes': SPELL_ATTR0_ALLOW_CAST_WHILE_DEAD, 'SpellVisual': visual,
                    'DurationIndex': 0, 'RangeIndex': RANGE_VISION},
            'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                            'RealPointsPerLevel': 0.0, 'TargetA': target, 'TargetB': 0}},
            'clear': [2, 3]}


def heal(spell_id, name, icon, text):
    return {'id': spell_id, 'copy': LESSER_HEAL, 'name': name, 'icon': icon, 'description': text, 'tooltip': '',
            'set': {**HEAL_SET, 'SchoolMask': HOLY, 'AttributesEx2': 0},
            'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                            'TargetA': TARGET_UNIT_TARGET_ALLY, 'TargetB': 0}},
            'clear': [2, 3]}


def shown(spell_id, name, icon, text, duration, key=None, effects=None):
    spell = buff(spell_id, name, icon, text, duration, effects or {1: aura(AURA_DUMMY, 1, 0)})
    if key:
        spell['visual'] = key
    return spell


ONSLAUGHT_RUNE = buff(90860, 'Rune of the Unbroken Onslaught', ONSLAUGHT_ICON,
                      'Mortal Strike and Bloodthirst cut a Weapon Wake through their target for 6 sec. Your next '
                      'other melee ability rips it open: 96% of a weapon swing to every enemy in it, its first '
                      'target 25% more.',
                      DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)})
# Its procs: every melee ability that hits; the script picks the ones that reopen the wake.
ONSLAUGHT_RUNE['set'] = {**ONSLAUGHT_RUNE['set'], 'ProcFlags': PROC_DONE_MELEE_SPELL, 'ProcChance': 101}
SPELLS += [
    strike(90833, 'Bloodletting', 'Ability_Gouge', PHYSICAL, modifiers=True),
    strike(90834, 'Hollow Flay', 'Spell_Shadow_SiphonMana', SHADOW),
    ONSLAUGHT_RUNE,
    strike(90861, 'Weapon Wake', 'Ability_Warrior_Cleave', PHYSICAL, key='WakeHit', modifiers=True),
    dot(90862, 'Bloodletting', 'Ability_Gouge', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    ground(90863, 'Weapon Wake', 'Ability_Warrior_Cleave', 'OnslaughtWake', DURATION_10S),
    strike(90864, 'Aftershock', 'Ability_Warrior_Shockwave', PHYSICAL, VISUAL_THUNDER_HIT, modifiers=True),
    {**heal(90865, 'Second Wind', 'Ability_Warrior_Cleave', 'The onslaught carries you on.'),
     'set': {**HEAL_SET, 'SchoolMask': PHYSICAL, 'AttributesEx2': 0, 'SpellVisual': 0}},
    # Battlefield Claim: slowed, and more damage taken from the Hero (the aura counts the caster's damage only).
    {**(claim := harmful(90866, 'Battlefield Claim', 'Ability_Warrior_Rampage',
                         'Movement speed reduced by 30%. Taking 10% more damage from the Hero who claimed you.',
                         DURATION_8S, aura(AURA_MOD_DECREASE_SPEED, -30, 0), PHYSICAL)),
     'set': {**claim['set'], 'Dispel': DISPEL_NONE},
     'effects': {**claim['effects'],
                 2: {**aura(AURA_MOD_DAMAGE_FROM_CASTER, 10, 0), 'TargetA': TARGET_UNIT_TARGET_ENEMY}},
     'clear': [3]},

    buff(90890, 'Rune of the Dawnbound Crusader', DAWN_ICON,
         'Beacon of Light becomes Dawn Vow. Judgment, Crusader Strike or Holy Shock marks its enemy and sends a Dawn '
         'Echo from your vowed ally: it heals the most injured ally near them and strikes your marked enemy.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    action(90891, 'Dawn Vow', 'Ability_Paladin_BeaconofLight',
           'Swear your Dawn Vow to an ally, or yourself: your Dawn Echoes rise from them. Judgment, Crusader '
           'Strike or Holy Shock on an enemy marks it: your echoes strike it.', 6000,
           target=TARGET_UNIT_TARGET_ALLY, range_index=RANGE_40, visual=VISUAL_BEACON),
    shown(90892, 'Dawn Vow', 'Ability_Paladin_BeaconofLight', 'A Dawnbound Crusader\'s echoes rise from you.',
          DURATION_INFINITE, key='DawnVow'),
    heal(90894, 'Dawn Echo', 'Spell_Holy_SearingLight', 'An echo of the dawn.'),
    strike(90895, 'Dawn Echo', 'Spell_Holy_SearingLight', HOLY),
    look(90896, 'Dawn Echo', 'Spell_Holy_SearingLight', VISUAL_HOLY_SHOCK, TARGET_UNIT_TARGET_ANY),
    look(90897, 'Dawn Echo', 'Spell_Holy_SearingLight', VISUAL_HOLY_SHOCK_HEAL, TARGET_UNIT_TARGET_ANY),
    look(90898, 'Sunburst', 'Spell_Holy_HolyBolt', VISUAL_HOLY_NOVA),
    # Sacred Ground: Consecration's own ground.
    {key: value for key, value in ground(90899, 'Sacred Ground', 'Spell_Holy_InnerFire', None, DURATION_6S).items()
     if key != 'visual'},
    {'id': 90900, 'copy': POWER_WORD_SHIELD, 'name': 'Radiant Ward', 'icon': 'Spell_Holy_AuraMastery',
     'description': 'Absorbs damage.', 'tooltip': 'Absorbs damage.',
     'set': {**FREE, **NO_FAMILY, 'RangeIndex': RANGE_40, 'DurationIndex': DURATION_8S, 'SchoolMask': HOLY},
     'effects': {1: {'Effect': 6, 'Aura': AURA_SCHOOL_ABSORB, 'BasePoints': 0, 'DieSides': 1,
                     'RealPointsPerLevel': 0.0, 'MiscValue': ALL_SCHOOLS, 'TargetA': TARGET_UNIT_TARGET_ALLY,
                     'TargetB': 0}},
     'clear': [2, 3]},

    buff(90920, 'Rune of the Hollow Congregation', HOLLOW_ICON,
         'Mind Flay raises a Hollow Acolyte for 20 sec (6 at most): it follows you and casts Hollow Bolt at your '
         'target every 1.5 sec, 10% more for each of your damage over time effects there. Mind Blast leads their '
         'Sermon: each acolyte casts Mind Blast too and starts its 20 sec over. Shadow Word: Death performs Last '
         'Rites: every acolyte is sacrificed, detonating on the target and half of it on enemies within 8 yards.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {**shown(90921, 'Hollow Acolyte', 'Spell_Shadow_Shadowform', '', DURATION_INFINITE, key='HollowEcho',
             effects={1: aura(AURA_MOD_THREAT, -100, ALL_SCHOOLS)}),
     'set': {**HIDDEN, 'DurationIndex': DURATION_INFINITE}},
    {
        'id': 90922, 'copy': MIND_FLAY, 'name': 'Hollow Flay', 'icon': 'Spell_Shadow_SiphonMana',
        'description': 'A hollow echo of Mind Flay.', 'tooltip': 'Shadow damage every second.',
        'set': {**FREE, **NO_FAMILY, 'RangeIndex': RANGE_VISION, 'SchoolMask': SHADOW, 'ProcFlags': 0,
                'InterruptFlags': 0, 'AuraInterruptFlags': 0, 'ChannelInterruptFlags': 0, **SCRIPTED},
        'effects': {1: {**aura(AURA_PERIODIC_DUMMY, 1, 0), 'Amplitude': 1000,
                        'TargetA': TARGET_UNIT_TARGET_ENEMY}},
        'clear': [2, 3],
    },
    # The acolytes' bolt: Shadow Bolt's, flying.
    {**strike(90923, 'Hollow Bolt', 'Spell_Shadow_UnholyFrenzy', SHADOW, VISUAL_SHADOW_BOLT),
     'copy': SHADOW_BOLT},
    strike(90924, 'Sermon', 'Spell_Shadow_UnholyFrenzy', SHADOW, VISUAL_MIND_BLAST),
    strike(90925, 'Last Rites', 'Spell_Shadow_DemonicFortitude', SHADOW, VISUAL_MIND_BLAST),
    # 90926 (Martyrdom's heal): retired with its option (2026-12-24), kept defined.
    {**heal(90926, 'Martyrdom', 'Spell_Shadow_SiphonMana', 'Your sacrificed acolytes mend you.'),
     'set': {**HEAL_SET, 'SchoolMask': SHADOW, 'AttributesEx2': 0, 'SpellVisual': 0}},

    buff(90950, 'Rune of the Shattered Sun', SUN_ICON,
         'Your first Fire or Frost spell raises a sun: Dawn and Dusk for 8 sec each, a 2 sec Eclipse between. '
         'Dawn: Fire spells deal 25% more, Fireball casts 20% faster, Fireball and Fire Blast '
         'sear enemies within 8 yards for 15% of their hit. Dusk: Frost spells deal 25% more, Frostbolt casts 20% '
         'faster, Frostbolt and Ice Lance strike again for 30%. Your first Fire or Frost spell in the Eclipse '
         'shatters the sun (45% of your spell power to enemies within 10 yards) and picks what comes next. Fire '
         'Blast and Ice Lance push the sun 3 sec on, once a phase.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    strike(90953, 'Shatter', 'Spell_Frost_FrostNova', FROSTFIRE),
    look(90954, 'Shatter', 'Spell_Frost_FrostNova', VISUAL_FROST_NOVA),
    strike(90955, 'Sear', 'Spell_Fire_SoulBurn', FIRE),
    look(90956, 'Shatter', 'Spell_Fire_SoulBurn', VISUAL_BLAST_WAVE),
    ground(90957, 'Burning Ice', 'Spell_Fire_Incinerate', 'ScaldingGround', DURATION_6S),
]
# ---- The Spectral Blade (90980; markers 91120 on) and the Wild Hunt (91130; markers 91150 on): 91000-91106 are
# patch_ranks.py's.
BLADE_ICON = 'Ability_Rune_SpectralBlade'
HUNT_ICON = 'Ability_Rune_WildHunt'
AURA_MOD_INCREASE_SPEED = 31
VISUAL_GHOSTLY_STRIKE, VISUAL_GHOST, VISUAL_KILL_COMMAND, VISUAL_DASH = 4159, 886, 8138, 2276
VISUAL_VANISH = 255                         # Vanish: its puff of smoke (the cast kit)
SPELLS += [
    buff(90980, 'Rune of the Spectral Blade', BLADE_ICON,
         "Eviscerate calls a phantom assassin behind its target: a moment later it strikes for 70% of Eviscerate's "
         'damage, sweeping every other enemy within 8 yards for 15% of it.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    {**strike(90981, 'Phantom Strike', 'Ability_Rogue_Eviscerate', SHADOW, VISUAL_GHOSTLY_STRIKE),
     'visual': 'PhantomStrikeLook'},
    shown(90988, 'Phantom Form', BLADE_ICON, '', DURATION_INFINITE, key='PhantomForm'),
    look(90989, 'Phantom Vanish', BLADE_ICON, VISUAL_VANISH),
    dot(90983, 'Open Wound', 'Ability_Rogue_Eviscerate', PHYSICAL, DURATION_4S, 'Bleeding every second.'),
    strike(90984, 'Open Wound', 'Ability_Rogue_Eviscerate', PHYSICAL),
    {**buff(90985, 'Vanishing Act', 'Ability_Rogue_Sprint', 'Movement speed increased by 30%.', DURATION_3S,
            {1: aura(AURA_MOD_INCREASE_SPEED, 30, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_3S, 'SpellVisual': VISUAL_DASH}},
    {**buff(90987, 'Phantom Rush', 'Ability_Rogue_Eviscerate', 'Energy regeneration increased by 100%.',
            DURATION_8S, {1: aura(AURA_MOD_POWER_REGEN_PERCENT, 100, POWER_ENERGY)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_8S}},
    harmful(90986, 'Marked for Murder', 'Ability_Rogue_FindWeakness',
            'Your next phantom on this target deals more damage.', DURATION_10S,
            aura(AURA_DUMMY, 1, 0), SHADOW),

    buff(91130, 'Rune of the Wild Hunt', HUNT_ICON,
         "Kill Command unleashes a Spectral Beast in your pet's likeness for 10 sec, and Multi-Shot one at each enemy "
         'it hits: each bites every 1.5 sec for 11% of your ranged attack power and tears every other enemy '
         'nearby for 90% as much. During Bestial Wrath, Kill Command recovers in 5 sec and a beast joins the hunt '
         'every second.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {**shown(91131, 'Spectral Beast', HUNT_ICON, '', DURATION_INFINITE,
             effects={1: aura(AURA_MOD_THREAT, -100, ALL_SCHOOLS)}),
     'set': {**HIDDEN, 'DurationIndex': DURATION_INFINITE, 'SpellVisual': VISUAL_GHOST}},
    strike(91132, 'Spectral Bite', 'Ability_Hunter_KillCommand', PHYSICAL),
    # 91133-91134 (Ghostfang's bleed and its tick): retired with it (three choices a slot).
    strike(91136, 'Final Pounce', 'Ability_Hunter_KillCommand', PHYSICAL, VISUAL_KILL_COMMAND),
]
next(spell for spell in SPELLS if spell['id'] == 90981)['set']['AttributesEx2'] = SPELL_ATTR2_CANT_CRIT
# The bleeds' ticks: armor never reduces them (Unit::IsDamageReducedByArmor).
for _bleed in (90984,):
    next(spell for spell in SPELLS if spell['id'] == _bleed)['effects'][1]['Mechanic'] = 15

LEGEND_MODIFIERS = [
    (90880, ONSLAUGHT_ICON, [("Executioner's Cut", 'Whirling Steel', 'Raking Passage'),
                             ('Overpowering Echo', 'Bloodletting', 'Aftershock'),
                             ('Relentless', 'Battlefield Claim', 'Second Wind')]),
    # The Dawnbound Crusader's and the Shattered Sun's: the Extended Options' blocks (93275, 93250); 90910-90918 and
    # 90970-90978 retired.
]
next(spell for spell in SPELLS if spell['id'] == 90923)['set']['Speed'] = 20.0
# Bloodletting's tick is a bleed: armor never reduces it (Unit::IsDamageReducedByArmor).
next(spell for spell in SPELLS if spell['id'] == 90833)['effects'][1]['Mechanic'] = 15
SPELLS += [buff(first + slot * 3 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                hidden=True)
           for first, icon, modifiers in LEGEND_MODIFIERS
           for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]

# Their looks on the ground (ground_zone): the scars (Echoing Thunder's cracks iced over, the monk's mist gone sickly
# green, the Illidari sigil ring in blood), the wake's gash (build_wake_art.py), Scalding Ground's frostfire, a shard
# anchored to the ground.
ICE, PLAGUE, BLOOD, WAKE_RED = (0.55, 0.85, 1.0), (0.4, 0.95, 0.2), (0.85, 0.05, 0.05), (1.0, 0.18, 0.1)
FROSTFIRE_TINT, SUN_GOLD = (0.75, 0.45, 1.0), (1.0, 0.6, 0.15)
CRACKS, CLOUDS = f'{THUNDER}/thunder_cracks', 'MONK_Mist_Clouds'
SIGIL, RING, GLYPH = 'DH_SigilOfChains_Sigil', 'DH_SigilOfChains_Ring', 'DH_SigilOfChains_Glyph'


# Layered grounds (mist() with flat layers: rune circles and cracks lying on the ground, animated flipbooks of smoke
# on it, motes rising off it; spells/RUNE_VFX). The plagued one (first made for the removed Threefold Grave) is the
# Hollow Congregation's Hollow Patch.
VFX = 'RUNE_VFX'


def ring(radius, count, height, size, turned=0.0):
    """count spots evenly around a ring, each turned to face along it."""
    return tuple((radius * math.cos(2 * math.pi * k / count), radius * math.sin(2 * math.pi * k / count), height,
                  size, turned + 360.0 * k / count) for k in range(count))


def upright(spots):
    """Spots for camera-facing flames: unturned in their own plane (ring() rolls each one about its middle)."""
    return tuple((x, y, z, size, 0.0) for x, y, z, size, _ in spots)


def grave(model, effect, circle, inner, across, tint, deep, extra):
    """A Grave: a turning rune circle and an inner one turning the other way, its own life on top (extra)."""
    return {'model': model, 'effect': effect, 'shape': 'mist',
            'textures': (f'{VFX}/{circle}', f'{VFX}/{inner}') + tuple(f'{VFX}/{t}' for t, _ in extra),
            'options': {'layers': (
                {'texture': 0, 'flat': True, 'spots': ((0.0, 0.0, 0.08, across, 0.0),), 'tint': tint, 'alpha': 0.95,
                 'turn': 40.0, 'pulse': 0},
                {'texture': 1, 'flat': True, 'spots': ((0.0, 0.0, 0.06, across * 0.86, 0.0),), 'tint': deep,
                 'alpha': 0.7, 'turn': -70.0, 'pulse': 3.0},
            ) + tuple({**layer, 'texture': 2 + k} for k, (_, layer) in enumerate(extra))}}


PLAGUE_TINT, PLAGUE_DEEP = (0.45, 1.0, 0.25), (0.25, 0.7, 0.1)
PLAGUED = grave('DK_GravePlagued', 7160, 'MagicCircle9', 'magic_debuff_circle', 10.5, PLAGUE_TINT, PLAGUE_DEEP, (
    ('generic_smoke_1_sheet_bw', {'flat': True, 'spots': ring(2.4, 6, 0.12, 4.0), 'sheet': (4, 4), 'flip': 2.2,
                                  'tint': PLAGUE_TINT, 'alpha': 0.5, 'pulse': 0, 'turn': -30.0}),
    ('poison_dot_1_sheet', {'spots': ring(3.0, 6, 0.4, 1.5), 'sheet': (4, 4), 'flip': 1.0, 'alpha': 0.9,
                            'rise': (1.2, 1.0), 'pulse': 0}),
    ('skullflip', {'spots': ring(1.8, 2, 0.6, 1.6), 'sheet': (4, 4), 'flip': 1.6, 'tint': PLAGUE_TINT,
                   'alpha': 0.55, 'rise': (2.4, 1.6), 'pulse': 0, 'turn': 6.0}),
))


EFFECTS.update({
    'GraveDiseasedPatch': PLAGUED,
})

# Echoing Thunder, the Unbroken Onslaught and the Shattered Sun, rebuilt on the same layered looks: grounds of
# turning rune rings and cracks with flipbooks lying on them and billboards over them; one-shot bursts and hits
# (fade: played once) for the moments that matter.
def burst(model, effect, layers, duration=900):
    return {'model': model, 'effect': effect, 'shape': 'mist', 'textures': tuple(f'{VFX}/{t}' for t, _ in layers),
            'options': {'layers': tuple({**layer, 'texture': k} for k, (_, layer) in enumerate(layers)),
                        'duration': duration, 'fade': (0, 300)}}


def looping(model, effect, layers):
    return {'model': model, 'effect': effect, 'shape': 'mist', 'textures': tuple(f'{VFX}/{t}' for t, _ in layers),
            'options': {'layers': tuple({**layer, 'texture': k} for k, (_, layer) in enumerate(layers))}}


def thunderfield(model, effect, across):
    """Echoing Thunder's field: faint (it lies where the fighting is: the first one's near-opaque bolts and
    shockwave hid everything in it), the cracks and the ring of lightning a hint, the bolts thin flickers."""
    k = across / 16.0
    return looping(model, effect, (
        ('Circle_Cracks_02', {'flat': True, 'spots': ((0.0, 0.0, 0.08, across, 0.0),), 'tint': STORM_BLUE,
                              'alpha': 0.3, 'turn': 60.0, 'pulse': 0}),
        ('Lightning_Circular_01', {'flat': True, 'spots': ((0.0, 0.0, 0.12, across * 0.94, 0.0),), 'tint': PALE_BLUE,
                                   'alpha': 0.25, 'turn': -18.0, 'pulse': 0.7}),
        ('lightning_bolt_4x4', {'spots': ring(5.2 * k, 4, 1.7 * k, 3.4 * k), 'sheet': (4, 4), 'flip': 0.8,
                                'max_size': 1024, 'tint': (0.82, 0.92, 1.0), 'alpha': 0.3, 'pulse': 0}),
        ('Cast_Shockwave_01', {'flat': True, 'spots': ((0.0, 0.0, 0.1, across * 0.3, 0.0),), 'tint': PALE_BLUE,
                               'alpha': 0.12, 'scale': [(0.0, 0.3), (1.0, 3.2)], 'scale_beat': 1.6, 'pulse': 1.6}),
    ))


SLASH_RED, EMBER = (1.0, 0.16, 0.1), (1.0, 0.55, 0.2)
SUN_ORANGE = (1.0, 0.45, 0.1)
FLAME_ORANGE, FLAME_GOLD = (1.0, 0.42, 0.12), (1.0, 0.72, 0.32)


def flames(spots, alpha=0.9, flicker=0.32):
    """Fire standing at spots (upright, base on the ground): soft wisps of flame flickering between their four
    shapes, thin tongues licking up through them. Both sheets' cells fade out before their edges."""
    tongues = tuple((x, y, z + size * 0.1, size * 0.8, 0.0) for x, y, z, size, _ in spots)
    return (
        ('fire_wisps_2x2', {'spots': tuple((x, y, z + size * 0.15, size * 1.35, 0.0) for x, y, z, size, _ in spots),
                            'sheet': (2, 2), 'flip': flicker, 'tint': FLAME_ORANGE,
                            'alpha': alpha, 'pulse': 0}),
        ('fire_tongues_4x4', {'spots': tongues, 'sheet': (4, 4), 'flip': 0.9, 'tint': FLAME_GOLD,
                              'alpha': alpha, 'pulse': 0}),
    )
WHITE_HOT, ICE_GLINT = (1.0, 0.93, 0.75), (0.65, 0.88, 1.0)
EFFECTS.update({
    'Thunderfield': thunderfield('WAR_Thunderfield', 7157, 16.0),
})

KIT_HEAD, KIT_CHEST, KIT_BASE, KIT_WORLD = 3, 4, 5, 14
KIT_LEFT_HAND, KIT_RIGHT_HAND = 6, 7
HANDS = (KIT_LEFT_HAND, KIT_RIGHT_HAND)
# Blizzard effect models (SpellVisualEffectName ids, the ones their own spells use) for the runes' looks: Echoing
# Thunder's, the Shattered Sun's and the Spectral Blade's are the game's own, not our sheets.
FX_LIGHTNING_HAND = 88              # Spells\\Lightning_PreCast_Low_Hand: lightning crackling in the hands
FX_LIGHTNING_BOLT_IMPACT = 281      # Spells\\LightningBolt_Impact_Chest
FX_LIGHTNING_SHIELD_IMPACT = 173    # Spells\\LightningShield_Impact_Base: sparks at the feet
FX_THUNDERCLAP = 349                # Spells\\ThunderClap_Cast_Base: Thunder Clap's ring of dust and thunder
FX_THUNDERSTORM = 4405              # spells\\shaman_thunder: Thunderstorm's blue shockwave
FX_LIVING_BOMB_STATE = 4048         # spells\\mage_livingbomb_state: Living Bomb's burning bomb on the target
FX_LIVING_BOMB_AREA = 4049          # spells\\mage_livingbomb_area: Living Bomb's explosion
FX_ICE_LANCE_IMPACT = 3075          # spells\\ice_lance_impact: shards of ice
FX_FIRE_NOVA = 714                  # Spells\\FireNova_Area: Blast Wave's ring of fire
FX_FIRE_UBER_IMPACT = 220           # Spells\\Fire_ImpactDD_Uber_Chest: Pyroblast's sized fire hit
FX_FLAMESTRIKE_GROUND = 420         # Spells\\Flamestrike_Impact_Base: Flamestrike's burning ground
FX_SHADOW_DANCE = 4585              # spells\\shadowdance_state: Shadow Dance's purple wisps about the body
FX_SHADOW_BASE = 1703               # Spells\\Shadow_Precast_Med_Base: a pool of shadow at the feet
FX_SHADOW_HIGH_IMPACT = 624         # Spells\\Shadow_ImpactDD_High_Chest: a heavy shadow hit
FX_SHADOWSTEPS = 4185               # spells\\shadowsteps_fx: Shadowstep's smoke
FX_GROUND_RUPTURE = 3696            # spells\\ground_rupture: the ground torn open
FX_CLEAVE_IMPACT = 458              # Spells\\Cleave_Impact_Chest: Cleave's hit
FX_CLEAVE_ARC = 1643                # Spells\\Cleave_Cast_Base: Cleave's swing, a slash across the ground
FX_SHOCKWAVE_IMPACT = 4057          # spells\\warrior_shockwave_impact: Shockwave's hit at the feet
FX_SLAM_IMPACT = 1034               # Spells\\Slam_Impact_Chest: Slam's hit
VISUALS = {
    # 90731's crown; its storm wall and embers its ring's (90740-90743, a reach each: visuals 16830-16833).
    'SanctifiedParagon': {'copy': 32, 'id': 16759, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15708, {KIT_BASE: 0, KIT_CHEST: 0, KIT_HEAD: 'SanctifiedParagonCrown', 'sound': None,
                          'procs': False})}},
    **{f'SanctifiedParagonRing{reach}': {'copy': 32, 'id': 16830 + i, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15770 + i, {KIT_BASE: 'SanctifiedParagon' + ('' if reach == 8 else str(reach)),
                              KIT_CHEST: 'SanctifiedParagonEmbers' + ('' if reach == 8 else str(reach)),
                              'sound': None, 'procs': False})}}
       for i, reach in enumerate(PARAGON_REACHES)},
    'SanctifiedParagonAwaken': {'copy': 58, 'id': 16762, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (15711, {KIT_BASE: 'SanctifiedParagonAwaken', KIT_CHEST: 0, 'sound': None})}},
    'SeatOfTheParagon': {'copy': 32, 'id': 16760, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15709, {KIT_BASE: 'SeatOfTheParagon', 'sound': None, 'procs': False})}},
    'HallowedFootsteps': {'copy': 9735, 'id': 16761, 'clear': ('precast', 'state', 'area'), 'kits': {
        'persistent': (15710, {KIT_WORLD: 'HallowedFootsteps', 'procs': False})}},
    'Thunderfield': {'copy': 9735, 'id': 16763, 'clear': ('precast', 'state', 'area'), 'kits': {
        'persistent': (15712, {KIT_WORLD: 'Thunderfield', 'procs': False})}},
    # Thunder Clap's charge: lightning in the Hero's hands (no storm cloud over them: it hid the fight).
    'ThunderfieldMarch': {'copy': 32, 'id': 16764, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15713, {KIT_HEAD: 0, KIT_LEFT_HAND: FX_LIGHTNING_HAND,
                          KIT_RIGHT_HAND: FX_LIGHTNING_HAND, KIT_BASE: 0, KIT_CHEST: 0, 'sound': None,
                          'procs': False})}},
}
# The five runes': their grounds (the persistent world slot; March of the Dead's on the Hero), and Blizzard looks cut
# to the part we want (a state only, an impact only).
VISUALS.update({
    'GraveDiseasedPatch': {'copy': 9735, 'id': 16766, 'clear': ('precast', 'state', 'area'), 'kits': {
        'persistent': (15715, {KIT_WORLD: 'GraveDiseasedPatch', 'procs': False})}},
    # The Weapon Wake: the ground torn open along it. Its rip, on each enemy: Cleave's hit and swing. Aftershock:
    # Shockwave's hit and Slam's.
    'OnslaughtWake': {'copy': 9735, 'id': 16769, 'clear': ('precast', 'cast', 'state', 'area'), 'kits': {
        'persistent': (15718, {KIT_BASE: FX_GROUND_RUPTURE, KIT_WORLD: 0, 'procs': False})}},
    # Flamestrike's burning ground.
    'ScaldingGround': {'copy': 9735, 'id': 16770, 'clear': ('precast', 'cast', 'state', 'area'), 'kits': {
        'persistent': (15719, {KIT_BASE: FX_FLAMESTRIKE_GROUND, KIT_WORLD: 0, 'procs': False})}},
    # Icy Touch's, Plague Strike's and Blood Boil's hits without their casts on the Hero; Cleave's hit.
    'WakeHit': {'copy': 219, 'id': 16775, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (15723, {KIT_CHEST: FX_CLEAVE_IMPACT, KIT_BASE: FX_CLEAVE_ARC})}},
    # The new hits and bursts (one-shot looks in an impact kit).
    # A Thunder Echo's hit: Lightning Bolt's impact, sparks at the feet. Its burst: Thunder Clap's ring and
    # Thunderstorm's shockwave about Shield Slam's target.
    'ThunderEchoHitLook': {'copy': 145, 'id': 16784, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15721, {KIT_CHEST: FX_LIGHTNING_BOLT_IMPACT, KIT_BASE: FX_LIGHTNING_SHIELD_IMPACT})}},
    'ThunderBurstLook': {'copy': 7449, 'id': 16785, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15722, {KIT_BASE: FX_THUNDERCLAP, KIT_WORLD: FX_THUNDERSTORM, KIT_CHEST: 0})}},
    'WakeAftershockLook': {'copy': 145, 'id': 16786, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15724, {KIT_BASE: FX_SHOCKWAVE_IMPACT, KIT_CHEST: FX_SLAM_IMPACT})}},
    # The shards shattering: Living Bomb's explosion with Ice Lance's shards. Second Sunrise: Blast Wave's ring
    # of fire and a great fire hit.
    'SunFractureLook': {'copy': 17, 'id': 16787, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15726, {KIT_WORLD: FX_LIVING_BOMB_AREA, KIT_CHEST: FX_ICE_LANCE_IMPACT, KIT_BASE: 0})}},
    'SunCollapseLook': {'copy': 963, 'id': 16788, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15727, {KIT_WORLD: FX_FIRE_NOVA, KIT_CHEST: FX_FIRE_UBER_IMPACT, KIT_BASE: 0})}},
    # States: Power Infusion's glow on the vow, Hand of Freedom's on its afterimage, the NPC Shadowform on a Hollow
    # Echo, Living Bomb's on a Sunshard, Deep Freeze's on a Broken Core.
    'DawnVow': {'copy': 7553, 'id': 16779, 'clear': ('precast', 'cast', 'impact'), 'kits': {}},
    'DawnAfterimage': {'copy': 4050, 'id': 16780, 'clear': ('precast', 'cast', 'impact'), 'kits': {}},
    'HollowEcho': {'copy': 3619, 'id': 16781, 'clear': ('precast', 'cast', 'impact'), 'kits': {}},
    'Sunshard': {'copy': 32, 'id': 16782, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15725, {KIT_BASE: FX_LIVING_BOMB_STATE, KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    # The Spectral Blade's phantom: Shadow Dance's purple wisps and a pool of shadow on the Hero's double; its blow:
    # a heavy shadow hit and Shadowstep's smoke.
    'PhantomForm': {'copy': 32, 'id': 16789, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15728, {KIT_CHEST: FX_SHADOW_DANCE, KIT_BASE: FX_SHADOW_BASE, 'sound': None, 'procs': False})}},
    'PhantomStrikeLook': {'copy': 4159, 'id': 16790, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (15729, {KIT_CHEST: FX_SHADOW_HIGH_IMPACT, KIT_BASE: FX_SHADOWSTEPS})}},
})

ICONS = [PARAGON_ICON, STORM_ICON, THUNDER_ICON, WELLSPRING_ICON, MIST_ICON,
         ONSLAUGHT_ICON, DAWN_ICON, HOLLOW_ICON, SUN_ICON, BLADE_ICON, HUNT_ICON, 'Spell_Shadow_DeathPact',
         'Spell_Deathknight_ClassIcon', 'Spell_Deathknight_FrostPresence', 'Spell_Deathknight_UnholyPresence',
         'Spell_Deathknight_BloodPresence', 'Spell_Deathknight_IceTouch', 'Spell_Frost_ChillingBlast',
         'Spell_Shadow_PlagueCloud', 'Spell_Shadow_BlackPlague', 'Spell_Shadow_CreepingPlague',
         'Spell_Deathknight_BloodBoil', 'Spell_Deathknight_DeathStrike', 'Spell_Frost_FrostNova', 'Ability_Gouge',
         'Ability_Warrior_Shockwave',
         'Ability_Paladin_BeaconofLight', 'Spell_Holy_SearingLight', 'Spell_Holy_HolyBolt',
         'Spell_Holy_AuraMastery', 'Spell_Shadow_Shadowform', 'Spell_Shadow_SiphonMana', 'Spell_Shadow_UnholyFrenzy',
         'Spell_Shadow_PsychicScream', 'Spell_Shadow_DemonicFortitude', 'Ability_Mage_LivingBomb',
         'Ability_Mage_FrostFireBolt', 'Spell_Fire_SoulBurn', 'Spell_Fire_Incinerate',
         'Spell_Nature_HealingWaveGreater', 'Spell_Frost_SummonWaterElemental', 'Spell_Nature_Rejuvenation',
         'Ability_Monk_SoothingMists', 'Spell_Monk_EnvelopingMist', 'Spell_Nature_ThunderClap',
         'Ability_Warrior_ShieldWall',
         'Spell_Nature_LightningOverload', 'Spell_Nature_ChainLightning',
         'Spell_Nature_LightningShield', 'Spell_Holy_InnerFire', 'Spell_Holy_RighteousFury', 'Spell_Holy_HealingAura',
         'Spell_Holy_DevotionAura', 'Spell_Holy_SealOfWrath', 'Spell_Holy_PowerWordShield', 'Spell_Holy_HolyGuidance',
         'Spell_Fire_FelFlameRing', 'Ability_Warlock_ChaosBolt', 'Spell_Shadow_SummonFelGuard',
         'Spell_Shadow_SummonImp', 'Ability_Warlock_DemonicEmpowerment', 'Spell_Shadow_DemonForm',
         'Spell_Shadow_DemonicCircleTeleport', 'Ability_Warrior_Cleave', 'Ability_Rogue_Eviscerate',
         'Ability_Rogue_Sprint', 'Ability_Rogue_FindWeakness', 'Ability_Hunter_KillCommand', 'Ability_Druid_Rake',
         'Spell_Nature_StarFall', 'Spell_Fire_FlameBolt', 'Spell_Frost_FrostBolt02', 'Spell_Shadow_ShadowBolt',
         'Spell_Shadow_LifeDrain', 'Spell_Holy_FlashHeal', 'Spell_Fire_SealOfFire', 'Spell_Shadow_ShadowWard',
         'Ability_Devour', 'Ability_Rogue_Feint', 'Spell_Nature_EarthBind']
assert patch_player  # the helpers' module

# The runes' own auras stay off the buff bar (the rune button shows the bound rune): hidden, their words kept.
# Runes of Enhancement's Epic and Rare effects (src/rune_effects.cpp): strikes and a heal of an amount the script
# sets (shares of the Hero's own hits, their bonuses in it already), Grasping Mind (Mind Flay: -5% damage done),
# Phoenix (Combustion: fire spells always strike critically, 6 sec), Quick Recovery (Evasion: heals on a dodge; its
# procs in titan_rune_effects.sql).
ARCANE = 0x40
AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL, PROC_TAKEN_MELEE_AUTO_ATTACK = 71, 0x8
SPELLS += [
    strike(91171, 'Rune Strike', 'Ability_Warrior_Cleave', PHYSICAL),
    strike(91172, 'Rune Strike', 'Spell_Nature_StarFall', ARCANE),
    strike(91173, 'Rune Strike', 'Spell_Fire_FlameBolt', FIRE),
    strike(91174, 'Rune Strike', 'Spell_Frost_FrostBolt02', FROST),
    strike(91175, 'Rune Strike', 'Spell_Shadow_ShadowBolt', SHADOW),
    strike(91176, 'Rune Strike', 'Spell_Holy_HolyBolt', HOLY),
    strike(91177, 'Open Vein', 'Spell_Shadow_LifeDrain', PHYSICAL),
    {**heal(91178, 'Rune Mend', 'Spell_Holy_FlashHeal', 'A rune mends you.'),
     'set': {**HEAL_SET, 'SchoolMask': HOLY, 'AttributesEx2': 0, 'SpellVisual': 0}},
    harmful(91179, 'Grasping Mind', 'Spell_Shadow_SiphonMana', 'Damage done reduced by 5%.', DURATION_4S,
            aura(AURA_MOD_DAMAGE_PERCENT_DONE, -5, ALL_SCHOOLS), SHADOW),
    buff(91180, 'Phoenix', 'Spell_Fire_SealOfFire', 'Your fire spells always strike critically.', DURATION_6S,
         {1: aura(AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL, 100, FIRE)}),
    buff(91181, 'Quick Recovery', 'Spell_Shadow_ShadowWard', '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
         hidden=True),
]
SPELLS[-1]['set'] = {**SPELLS[-1]['set'], 'ProcFlags': PROC_TAKEN_MELEE_AUTO_ATTACK, 'ProcChance': 101}
# Batch two: Alpha (Intimidation: the pet +30% damage, 10 sec), Hunter's Leap (Disengage: +30% speed, 4 sec),
# Earthen Grip (Earth Shock: -50% speed, 3 sec).
SPELLS += [
    buff(91182, 'Alpha', 'Ability_Devour', 'Damage done increased by 30%.', DURATION_10S,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 30, ALL_SCHOOLS)}),
    buff(91183, "Hunter's Leap", 'Ability_Rogue_Feint', 'Movement speed increased by 30%.', DURATION_4S,
         {1: aura(AURA_MOD_INCREASE_SPEED, 30, 0)}),
    harmful(91184, 'Earthen Grip', 'Spell_Nature_EarthBind', 'Movement speed reduced by 50%.', DURATION_3S,
            aura(AURA_MOD_DECREASE_SPEED, -50, 0), NATURE),
]
next(spell for spell in SPELLS if spell['id'] == 91177)['effects'][1]['Mechanic'] = 15     # a bleed: no armor

# Runes of Enhancement (src/rune_tiers.cpp): the source its Uncommons' spell modifiers name. Family 99 (no spell's)
# so the core matches it to nothing; the server's own check matches each modifier to its rune's ability.
SPELLS.append({**buff(91170, 'Runes of Enhancement', BLADE_ICON, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                      hidden=True)})
SPELLS[-1]['set'] = {**SPELLS[-1]['set'], 'SpellFamilyName': 99, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0,
                     'SpellFamilyFlags2': 0}

# ---- Five more (their own dossiers): Arcane Mind 91200, the Splintered Crown 91220, Phoenix Wake 91240, Astral
# Horizon 91260, Guiding Light 91280; each one's markers 10 on from its first (+ slot * 3 + choice).
MIND_ICON, CROWN_ICON = 'Ability_Rune_ArcaneMind', 'Ability_Rune_SplinteredCrown'
PHOENIX_ICON, HORIZON_ICON, GUIDING_ICON = 'Ability_Rune_PhoenixWake', 'Ability_Rune_AstralHorizon', \
    'Ability_Rune_GuidingLight'
AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, SPELLMOD_COST = 108, 10, 14
SPELLMOD_DAMAGE = 0
MAGE_FAMILY = 3
ARCANE_MISSILES_FLAG, ARCANE_EXPLOSION_FLAG, ARCANE_BARRAGE_FLAG1 = 0x800, 0x1000, 0x8000
ARCANE_BLAST_FLAG, FROSTBOLT_FLAG, PYROBLAST_FLAG, FIREBALL_FLAG = 0x20000000, 0x20, 0x400000, 0x1
FLAMESTRIKE_FLAG = 0x4
DURATION_5S, DURATION_8S, DURATION_12S, DURATION_15S = 28, 31, 29, 8
VISUAL_ARCANE_MISSILE, VISUAL_ICE_LANCE, VISUAL_FIRE_BLAST = 268, 7906, 143
VISUAL_ARCANE_BARRAGE, VISUAL_ARCANE_HIT, VISUAL_PRAYER_JUMP = 9947, 13635, 9425
EVOCATION_VISUAL = 2756
FROST_TRAP_GROUND = 3759                # Frost Trap Aura's SpellVisual: ice on the ground
FX_MAGIC_HAND = 272                     # Spells\\Magic_PreCast_Hand: arcane light in the hands
FX_ARCANE_POWER_CHEST = 2122            # spells\\arcanepower_state_chest: Arcane Power's swirl
FX_ARCANE_EXPLOSION_BASE = 734          # Spells\\ArcaneExplosion_Base: Arcane Explosion's ring
FX_HOLY_LIGHT_HEAD = 244                # Spells\\HolyLight_Low_Head: holy light about the head
FX_HOLY_HIGH_IMPACT = 125               # Spells\\Holy_ImpactDD_High_Chest


def missile(spell_id, name, icon, school, visual, speed):
    """A strike that flies (its amount set by the script)."""
    spell = strike(spell_id, name, icon, school, visual)
    spell['set'] = {**spell['set'], 'Speed': speed, 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    return spell


def quickening(spell_id, name, icon, text, duration, flag, pct, stacks=0, charges=0):
    """A mage spell's cast time cut by pct% (a family 3 spell modifier: the engine makes the client honour it)."""
    spell = buff(spell_id, name, icon, text, duration,
                 {1: {**aura(AURA_ADD_PCT_MODIFIER, -pct, SPELLMOD_CASTING_TIME), 'Mask': flag}}, stacks=stacks)
    spell['set'] = {**spell['set'], 'SpellFamilyName': MAGE_FAMILY, 'ProcCharges': charges}
    return spell


SPELLS += [
    # Arcane Mind (its third rework).
    buff(91200, 'Rune of Arcane Mind', MIND_ICON,
         'Pressure: up to 60% more Arcane damage as your mana falls, all of it at 20% or less. Arcane Blast '
         'burns 4% of maximum mana, 1.5% more a stack. Arcane Missiles is free; at 20% or less it deals 30% '
         'more, each missile 3% back (not above 20%). Blast and Missiles deal 20% more. Evocation becomes Mind '
         'Unbound (1 min): all mana back; for 10 sec Arcane spells are free, Blast instant, echoes for 100% and '
         'hits enemies within 10 yards for 50%, Pressure at 60%.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0),
          2: {**aura(AURA_ADD_PCT_MODIFIER, -1000, SPELLMOD_COST), 'Mask': ARCANE_MISSILES_FLAG}}),
    shown(91201, 'Pressure', 'Spell_Arcane_MindMastery',
          'Your Arcane damage is increased by 1% for each application.', DURATION_INFINITE),
    strike(91202, 'Mind Echo', 'Spell_Arcane_Blast', ARCANE, VISUAL_ARCANE_HIT),
    buff(91203, 'Overdraw', 'Spell_Shadow_ManaBurn',
         'Arcane Blast burns no mana; each cast costs 8% of your maximum health instead.', DURATION_INFINITE,
         {1: {**aura(AURA_ADD_PCT_MODIFIER, -1000, SPELLMOD_COST), 'Mask': ARCANE_BLAST_FLAG}}),
    strike(91204, 'Collapse', 'Spell_Arcane_Arcane04', ARCANE, VISUAL_ARCANE_HIT),
    shown(91205, 'Mind Unbound', 'Spell_Arcane_MindMastery',
          'Your Arcane spells cost no mana, Arcane Blast is instant, echoes for 100% of its damage and hits enemies '
          'within 10 yards of its target for 50%, and Pressure holds at 60%.', DURATION_INFINITE, key='MindUnbound',
          effects={1: {**aura(AURA_ADD_PCT_MODIFIER, -1000, SPELLMOD_COST),
                       'Mask': (ARCANE_BLAST_FLAG | ARCANE_MISSILES_FLAG | ARCANE_EXPLOSION_FLAG,
                                ARCANE_BARRAGE_FLAG1, 0)},
                   2: {**aura(AURA_ADD_PCT_MODIFIER, -100, SPELLMOD_CASTING_TIME), 'Mask': ARCANE_BLAST_FLAG}}),
    # 91206 (Deep Focus): retired with its option (2026-12-24), kept defined.
    buff(91206, 'Deep Focus', 'Spell_Arcane_MindMastery', "Arcane Blast's cast time is reduced by 20%.",
         DURATION_INFINITE,
         {1: {**aura(AURA_ADD_PCT_MODIFIER, -20, SPELLMOD_CASTING_TIME), 'Mask': ARCANE_BLAST_FLAG}}),
    # 91207: Mind Unbound, the action (below, after the global cooldown's category).
    strike(91208, 'Splitting Missiles', 'Spell_Nature_StarFall', ARCANE, VISUAL_ARCANE_HIT),
    strike(91209, 'Arcane Ripple', 'Spell_Arcane_StarFire', ARCANE, VISUAL_ARCANE_HIT),
    # The Splintered Crown.
    buff(91220, 'Rune of the Splintered Crown', CROWN_ICON,
         'A Frostbolt that hits looses 2 Icicles at its target and adds 2 Splinters to your crown, 4 on a critical '
         'strike; with the crown full, it looses 2 more Icicles instead. Ice Lance looses the crown: an Icicle for '
         'each Splinter, each shattering onto every enemy near its target. A full crown makes your next Frostbolt '
         'instant. The crown refills itself out of combat.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    missile(91221, 'Icicle', 'Spell_Frost_IceShard', FROST, VISUAL_ICE_LANCE, 30.0),
    shown(91222, 'Splintered Crown', CROWN_ICON,
          'Splinters gathered. Ice Lance looses them all as Icicles; at 15, Frostbolt looses 2 more Icicles.',
          DURATION_INFINITE),
    missile(91223, 'Crown Volley', CROWN_ICON, FROST, VISUAL_ICE_LANCE, 30.0),
    {**ground(91224, 'Frozen Field', 'Spell_Frost_FrostShock', None, DURATION_6S), 'visual': None},
    strike(91225, 'Frozen Field', 'Spell_Frost_FrostShock', FROST),
    # 91226 (Permafrost's slow): retired with its option (2026-12-24), kept defined.
    harmful(91226, 'Permafrost', 'Spell_Frost_FrostShock', 'Movement speed reduced by 20%.', DURATION_3S,
            aura(AURA_MOD_DECREASE_SPEED, -20, 0), FROST),
    quickening(91227, 'Cold Front', 'Spell_Frost_ColdHearted',
               'Your next Frostbolt is instant and adds 4 Splinters to your crown.', DURATION_15S,
               FROSTBOLT_FLAG, 100, charges=1),
    missile(91228, 'Ice Splinter', 'Spell_Frost_IceShard', FROST, VISUAL_ICE_LANCE, 36.0),
    # Phoenix Wake (v4: .agents/plans/phoenix-flame-speaker).
    buff(91240, 'Rune of Phoenix Wake', PHOENIX_ICON,
         'Fireball and Fire Blast build Kindling; Pyroblast spends it for 10% more damage each, and one at full '
         'Kindling calls the Phoenix to dive for as much again. Fire Blast has 2 charges and a crit gives Hot '
         'Streak. Combustion becomes Rise of the Phoenix: 12 sec of sure crits and full Kindling, then the Phoenix '
         'Wake.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    strike(91242, 'Phoenix', PHOENIX_ICON, FIRE, VISUAL_FIRE_BLAST),
    # The phoenix's and the Orb's looks are their auras' states: shown auras (a hidden one's state is not drawn).
    {**shown(91243, 'Phoenix', PHOENIX_ICON, '', DURATION_INFINITE,
             effects={1: aura(AURA_MOD_THREAT, -100, ALL_SCHOOLS)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_INFINITE}},
    # 91244-91245 (Scorched Path): retired by v4.
    strike(91248, 'Phoenix Wake', 'Spell_Fire_SelfDestruct', FIRE),
    look(91259, 'Rebirth', 'Spell_Fire_SelfDestruct', 0),
    # Phoenix Wake v4: Fire Blast's charges, Kindling, the form and its button (below).
    buff(91251, 'Fire Blast', 'Spell_Fire_Fireball', 'Fire Blast charges ready.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=4),
    buff(91252, 'Kindling', 'Spell_Fire_Burnout', 'Your next Pyroblast deals 10% more damage for each Kindling.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=13),
    {**shown(91253, 'Rise of the Phoenix', PHOENIX_ICON,
             'You are the phoenix: your Fire spells always strike critically, Kindling is full and never spent, '
             'Fire Blast recharges 4 times as fast and every Pyroblast calls the Phoenix.', DURATION_12S,
             key='PhoenixForm', effects={1: aura(AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL, 100, FIRE)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_12S}},
    harmful(91256, 'Searing Talon', 'Spell_Fire_FlameBolt', "Taking 15% more damage from the Hero's Pyroblasts.",
            DURATION_8S, aura(AURA_DUMMY, 1, 0), FIRE),
    strike(91258, 'Cinder Storm', 'Spell_Fire_Fireball02', FIRE, VISUAL_FIRE_BLAST),   # retired with its option
    # Astral Horizon (its fourth rework; 91264, the Astral Field, retired).
    buff(91260, 'Rune of Astral Horizon', HORIZON_ICON,
         'Arcane Blast gives an Astral Charge (5 at most), a finished Arcane Missiles 1; they fade after 20 sec. '
         'Arcane Barrage spends them: 25% more damage each, and 50% of its damage to every other enemy within 8 '
         'yards. At 5, it leaves a Star on the target that bursts 2 sec later for 25% within 10 yards. In Arcane '
         'Power (taught if you lack it), Barrage is fully charged and spends nothing. Barrage gives 2% of your '
         'maximum mana back for each charge it spends.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    {**shown(91261, 'Star', HORIZON_ICON, '', DURATION_INFINITE,
             effects={1: aura(AURA_MOD_THREAT, -100, ALL_SCHOOLS)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_INFINITE}},
    missile(91262, 'Star Bolt', 'Spell_Arcane_Arcane04', ARCANE, VISUAL_ARCANE_BARRAGE, 22.0),
    strike(91263, 'Astral Cleave', 'Spell_Arcane_StarFire', ARCANE, VISUAL_ARCANE_HIT),
    strike(91265, 'Starburst', 'Spell_Arcane_Blast', ARCANE, VISUAL_ARCANE_HIT),
    ground(91266, 'Star Field', 'Spell_Arcane_Arcane04', 'AstralRemnant', DURATION_6S),
    strike(91267, 'Star Field', 'Spell_Arcane_Arcane04', ARCANE),
    look(91269, 'Starburst', 'Spell_Arcane_Blast', 0),
    # Guiding Light.
    buff(91280, 'Rune of Guiding Light', GUIDING_ICON,
         'Prayer of Mending places a Guiding Star on its target instead: for 12 sec it heals them every 2 sec, a '
         'little more each time on the same ally. Greater Heal on another ally moves it there.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    {**shown(91281, 'Guiding Star', GUIDING_ICON, 'Healed every 2 sec by a Guiding Star.', DURATION_12S,
             key='GuidingStar'),
     'set': {**SHOWN, 'DurationIndex': DURATION_12S}},
    heal(91282, 'Guiding Star', GUIDING_ICON, 'The star\'s light.'),
    {**heal(91283, 'Guiding Star', GUIDING_ICON, 'The star arrives.'),
     'set': {**HEAL_SET, 'SchoolMask': HOLY, 'AttributesEx2': 0, 'SpellVisual': VISUAL_HOLY_SHOCK_HEAL}},
    look(91284, 'Guiding Star', GUIDING_ICON, VISUAL_PRAYER_JUMP, target=TARGET_UNIT_TARGET_ANY),
    absorb(91285, 'Sheltering Light', 'Spell_Holy_PowerWordShield', DURATION_6S),
    heal(91286, 'Gentle Passage', 'Spell_Holy_FlashHeal', 'The star passes by.'),
    # 91287 (Afterglow) and 91288-91289 (Parting Grace): retired with their options by the three choices.
]
# Their Arcane Echo's and Clinging Embers' ticks, their strikes: no crits of their own.
for _spell in SPELLS:
    if _spell['id'] in (91202, 91208, 91209, 91245):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
# The crown shows its Splinters (up to 15); Frostbite stacks (Deepening Frostbite: up to 5).
next(spell for spell in SPELLS if spell['id'] == 91222)['set']['StackAmount'] = 15
# Frozen Field's ground: Frost Trap's ice (its look only).
next(spell for spell in SPELLS if spell['id'] == 91224)['set']['SpellVisual'] = FROST_TRAP_GROUND
next(spell for spell in SPELLS if spell['id'] == 91224).pop('visual')
# Arcane Mind's spell modifiers: a mage spell's (their family's). Pressure shows its percentage (up to 60; 80 kept
# from Brink, retired).
for _spell in SPELLS:
    if _spell['id'] in (91200, 91203, 91205, 91206):
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': MAGE_FAMILY}
next(spell for spell in SPELLS if spell['id'] == 91201)['set']['StackAmount'] = 80

NEW_MODIFIERS = [
]
SPELLS += [buff(first + slot * 3 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                hidden=True)
           for first, icon, modifiers in NEW_MODIFIERS
           for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
ICONS += [MIND_ICON, CROWN_ICON, PHOENIX_ICON, HORIZON_ICON, GUIDING_ICON, 'Spell_Arcane_MindMastery',
          'Spell_Nature_StarFall', 'Spell_Arcane_StarFire', 'Spell_Shadow_ManaBurn', 'Spell_Frost_IceShard',
          'Spell_Frost_FrostBolt02', 'Spell_Frost_IceStorm', 'Spell_Frost_FrostShock', 'Spell_Frost_ColdHearted',
          'Spell_Fire_Burnout', 'Spell_Fire_Fire', 'Spell_Fire_Immolation', 'Spell_Fire_SelfDestruct',
          'Spell_Arcane_Arcane04', 'Spell_Arcane_PrismaticCloak', 'Spell_Arcane_Blast',
          'Spell_Holy_PowerWordShield', 'Spell_Holy_FlashHeal', 'Spell_Holy_Renew', 'Spell_Holy_DivineSpirit']

VISUALS.update({
    # Insight full: Arcane Power's swirl and arcane light in the hands.
    'MindUnbound': {'copy': 32, 'id': 16791, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15730, {KIT_CHEST: FX_ARCANE_POWER_CHEST, KIT_LEFT_HAND: FX_MAGIC_HAND,
                          KIT_RIGHT_HAND: FX_MAGIC_HAND, KIT_BASE: 0, 'sound': None, 'procs': False})}},
    # The Orb's remnant: Arcane Explosion's ring, lingering.
    'AstralRemnant': {'copy': 9735, 'id': 16793, 'clear': ('precast', 'cast', 'state', 'area'), 'kits': {
        'persistent': (15732, {KIT_BASE: FX_ARCANE_EXPLOSION_BASE, KIT_WORLD: 0, 'procs': False})}},
    # The Guiding Star on its bearer: holy light about the head.
    'GuidingStar': {'copy': 32, 'id': 16794, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15733, {KIT_HEAD: FX_HOLY_LIGHT_HEAD, KIT_CHEST: 0, KIT_BASE: 0, 'sound': None,
                          'procs': False})}},
    # Rebirth and Supernova: Living Bomb's explosion with a great fire hit; Arcane Explosion's ring.
    'RebirthLook': {'copy': 963, 'id': 16795, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15734, {KIT_WORLD: FX_LIVING_BOMB_AREA, KIT_CHEST: FX_FIRE_UBER_IMPACT, KIT_BASE: 0})}},
    'SupernovaLook': {'copy': 965, 'id': 16796, 'clear': ('precast', 'state'), 'kits': {
        'cast': (15735, {KIT_BASE: FX_ARCANE_EXPLOSION_BASE, KIT_LEFT_HAND: 0, KIT_RIGHT_HAND: 0})}},
})
# Retail's own (wow.export glTF, their bone animation kept; spell_effects.retail_effect): Icicle Mastery's icicle as
# the Icicles' missile, Arcane Orb's orb on the Orb, Phoenix Flames' phoenix on the phoenix (both on an invisible
# creature: the look follows it, the phoenix facing where it flies).
VISUAL_MISSILE_MODEL, VISUAL_MISSILE_SOUND, VISUAL_MISSILE_CAST_OFFSET = 8, 11, 26     # SpellVisual's columns
VISUAL_MISSILE_MOTION = 21
FROZEN_ORB_BOLT, ICE_LANCE_MISSILE_SOUND, ICICLE_DROP = 15082, 3256, 3.0
EFFECTS.update({
    # The icicle as a missile: exported_model's (the Fel Barrage ball's path, which flies; a missile built by the
    # creature converter showed nothing), from its glTF's mesh (gltf_to_wowexport.py) and a sidecar written for it.
    'IcicleMissile': {'model': 'MAGE_Icicle', 'effect': 8926, 'shape': 'missile', 'textures': (),
                      'options': {'export': 'MAGE_IcicleObj', 'base': 'mage_icicle', 'size': 1.3, 'center': True,
                                  'two_sided': True}},
    'ArcaneOrbRetail': {'model': 'MAGE_ArcaneOrb', 'effect': 7158, 'shape': 'retail', 'textures': (),
                        'options': {'export': 'MAGE_ArcaneOrb/mage_arcaneorb_missile_fallback.gltf', 'scale': 0.44,
                                    'center': True, 'spin': 3.0, 'lift': 1.2}},
    # Satellite's Orb: the same, circling whatever wears it 4 yards out (a turn every 4 sec), drawn by the client
    # itself (a creature steered around the Hero by the server stuttered).
    'ArcaneOrbSatellite': {'model': 'MAGE_ArcaneOrbSatellite', 'effect': 8927, 'shape': 'retail', 'textures': (),
                           'options': {'export': 'MAGE_ArcaneOrb/mage_arcaneorb_missile_fallback.gltf',
                                       'scale': 0.375, 'center': True, 'spin': 4.0, 'orbit': 4.0}},
    'PhoenixRetail': {'model': 'MAGE_PhoenixFlames', 'effect': 8928, 'shape': 'retail', 'textures': (),
                      'options': {'export': 'MAGE_PhoenixFlames/7fx_mage_phoenixsflames_missile.gltf', 'scale': 0.5,
                                  'center': True}},
})
VISUALS.update({
    # The Icicles: Fel Barrage's bolt (Frozen Orb's visual, flying straight), from just above the Hero's head (3
    # yards up, straight over them) down to their target, Ice Lance's sound and shards where they land.
    'IcicleBolt': {'copy': FROZEN_ORB_BOLT, 'id': 16797,
                   'clear': ('precast', 'cast', 'impact', 'state', 'statedone', 'area'),
                   'set': {VISUAL_MISSILE_MODEL: 'IcicleMissile', VISUAL_MISSILE_SOUND: ICE_LANCE_MISSILE_SOUND,
                           VISUAL_MISSILE_MOTION: 0, VISUAL_MISSILE_CAST_OFFSET: 0.0,
                           VISUAL_MISSILE_CAST_OFFSET + 1: 0.0, VISUAL_MISSILE_CAST_OFFSET + 2: ICICLE_DROP}, 'kits': {
                       'impact': (15738, {KIT_CHEST: FX_ICE_LANCE_IMPACT, 'sound': None})}},
    'ArcaneOrbForm': {'copy': 32, 'id': 16798, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15736, {KIT_BASE: 'ArcaneOrbRetail', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'SatelliteForm': {'copy': 32, 'id': 16800, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15739, {KIT_CHEST: 'ArcaneOrbSatellite', KIT_BASE: 0, 'sound': None, 'procs': False})}},
    'PhoenixForm': {'copy': 32, 'id': 16799, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15737, {KIT_BASE: 'PhoenixRetail', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
})
# The crown's ring (94960-94974): an Icicle about the Hero a Splinter, each its own hidden aura (the server shows as
# many as there are Splinters) and model: the Icicles' icicle, small, hovering in a half circle around the Hero's back
# at shoulder height (from their left side, round the back, to their right; retail's Icicles), each aimed where the
# Hero looks (a little up) and spinning about its own length. Each is nudged at random (a fixed seed: the same every
# build) in place, height, size and spin, a little in aim, so the crown looks gathered rather than set out. The Crown
# Volley's Icicles fly from their own places in it (94975-94989: a look each, CrownVolleyBolt<i>, from Icicle i's
# place as the ring empties, and its landing); the volley's damage (91223) shows nothing of its own.
CROWN_RING, CROWN_RING_RADIUS, CROWN_RING_HEIGHT, CROWN_RING_SIZE = 15, 0.65, -0.35, 0.32
CROWN_RING_FROM, CROWN_RING_TO, CROWN_RING_AIM = 95.0, 265.0, -8.0     # degrees about the Hero (0: ahead, 90: left)
CROWN_HEAD_HEIGHT = 2.15            # the head attachment's height over the Hero's feet (the volley's offsets), yards
_crown_random = random.Random(35)
CROWN_JITTER = [{'angle': _crown_random.uniform(-4.0, 4.0), 'radius': _crown_random.uniform(-0.07, 0.07),
                 'height': _crown_random.uniform(-0.14, 0.14), 'size': _crown_random.uniform(0.85, 1.15),
                 'aim': _crown_random.uniform(-3.0, 3.0), 'yaw': _crown_random.uniform(-4.0, 4.0),
                 'spin': _crown_random.uniform(1.5, 2.7)} for _ in range(CROWN_RING)]


def _crown_arc(i):
    """Where the ring's Icicle i sits (from the head attachment): a loose half circle round the Hero's back."""
    jitter = CROWN_JITTER[i]
    angle = math.radians(CROWN_RING_FROM + (CROWN_RING_TO - CROWN_RING_FROM) * i / (CROWN_RING - 1)
                         + jitter['angle'])
    radius = CROWN_RING_RADIUS + jitter['radius']
    return (round(radius * math.cos(angle), 4), round(radius * math.sin(angle), 4),
            round(CROWN_RING_HEIGHT + jitter['height'], 4))


EFFECTS.update({f'CrownIcicle{_i}': {
    'model': f'MAGE_CrownIcicle{_i}', 'effect': 8910 + _i, 'shape': 'model', 'textures': (),
    'options': {'export': 'MAGE_IcicleObj', 'base': 'mage_icicle',
                'size': round(CROWN_RING_SIZE * CROWN_JITTER[_i]['size'], 4), 'center': True,
                'rotate': (round(CROWN_RING_AIM + CROWN_JITTER[_i]['aim'], 2), round(CROWN_JITTER[_i]['yaw'], 2)),
                'offset': _crown_arc(_i), 'turn': round(CROWN_JITTER[_i]['spin'], 2), 'own_axis': True,
                'two_sided': True}} for _i in range(CROWN_RING)})
VISUALS.update({f'CrownIcicle{_i}': {'copy': 32, 'id': 17070 + _i, 'clear': ('precast', 'cast', 'impact'), 'kits': {
    'state': (16020 + _i, {KIT_HEAD: f'CrownIcicle{_i}', KIT_CHEST: 0, KIT_BASE: 0, 'sound': None, 'procs': False})}}
    for _i in range(CROWN_RING)})
# The volley's damage: nothing of its own (no missile: a missile without a model is the client's error cube). Its
# Icicles' flight and their landing are the looks'.
VISUAL_HAS_MISSILE = 7
VISUALS['CrownVolleyBolt'] = {**VISUALS['IcicleBolt'], 'id': 17085,
                              'set': {**VISUALS['IcicleBolt']['set'], VISUAL_HAS_MISSILE: 0, VISUAL_MISSILE_MODEL: 0,
                                      VISUAL_MISSILE_SOUND: 0},
                              'kits': {}}
# Icicle i's flight from its place in the ring (x forward, y left, z up from the Hero's feet), Ice Lance's shards
# where it lands.
for _i in range(CROWN_RING):
    _x, _y, _z = _crown_arc(_i)
    VISUALS[f'CrownVolleyBolt{_i}'] = {**VISUALS['IcicleBolt'], 'id': 17086 + _i,
                                       'kits': {'impact': (16036 + _i, {KIT_CHEST: FX_ICE_LANCE_IMPACT,
                                                                       'sound': None})},
                                       'set': {**VISUALS['IcicleBolt']['set'], VISUAL_MISSILE_CAST_OFFSET: _x,
                                               VISUAL_MISSILE_CAST_OFFSET + 1: _y,
                                               VISUAL_MISSILE_CAST_OFFSET + 2: round(CROWN_HEAD_HEIGHT + _z, 4)}}
SPELLS += [{**look(94975 + _i, 'Crown Volley', CROWN_ICON, 0, TARGET_UNIT_TARGET_ANY),
            'visual': f'CrownVolleyBolt{_i}'} for _i in range(CROWN_RING)]
SPELLS += [{**buff(94960 + _i, 'Splintered Crown', CROWN_ICON, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                   hidden=True), 'visual': f'CrownIcicle{_i}'} for _i in range(CROWN_RING)]
# Astral Charge's Stars (94940-94946): a small Arcane Orb circling the Hero's chest 1.4 yards out (a turn every 3
# sec) a charge, each its own hidden aura (the server shows as many as there are charges, all of them in Arcane
# Power) and model, drawn by the client (a creature steered round the Hero stuttered). Each sits at its own place
# round the ring, filled across it (0, 180, 90, 270, 45, 225, 135 degrees) so any number of them stands apart.
ASTRAL_STARS, ASTRAL_STAR_PHASES = 7, (0.0, 180.0, 90.0, 270.0, 45.0, 225.0, 135.0)
EFFECTS.update({f'AstralStar{_i}': {
    'model': f'MAGE_AstralStar{_i}', 'effect': 8940 + _i, 'shape': 'retail', 'textures': (),
    'options': {'export': 'MAGE_ArcaneOrb/mage_arcaneorb_missile_fallback.gltf', 'scale': 0.2, 'center': True,
                'spin': 3.0, 'orbit': 1.4, 'phase': ASTRAL_STAR_PHASES[_i]}} for _i in range(ASTRAL_STARS)})
VISUALS.update({f'AstralStar{_i}': {'copy': 32, 'id': 17101 + _i, 'clear': ('precast', 'cast', 'impact'), 'kits': {
    'state': (16060 + _i, {KIT_CHEST: f'AstralStar{_i}', KIT_BASE: 0, 'sound': None, 'procs': False})}}
    for _i in range(ASTRAL_STARS)})
SPELLS += [{**buff(94940 + _i, 'Astral Charge', HORIZON_ICON, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                   hidden=True), 'visual': f'AstralStar{_i}'} for _i in range(ASTRAL_STARS)]
for _spell in SPELLS:
    _key = {91221: 'IcicleBolt', 91223: 'CrownVolleyBolt', 91228: 'IcicleBolt', 91243: 'PhoenixForm',
            91261: 'ArcaneOrbForm'}.get(_spell['id'])
    if _key:
        _spell['visual'] = _key
for _spell in SPELLS:
    _key = {91259: 'RebirthLook', 91269: 'SupernovaLook'}.get(_spell['id'])
    if _key:
        _spell['visual'] = _key

# ---- Three druid runes (their own dossiers): Elune's Guardian 91300, Astral Convergence 91320, Ursoc's Champion
# 91340; each one's markers 10 on from its first (+ slot * 3 + choice). Astral Convergence's are the Extended Options'
# (91600 on, below); 91330-91338, its first nine, are retired.
ELUNE_ICON, CONVERGENCE_ICON = 'Ability_Rune_ElunesGuardian', 'Ability_Rune_AstralConvergence'
URSOC_ICON = 'Ability_Rune_UrsocsChampion'
DRUID_FAMILY = 7
WRATH_FLAG, STARFIRE_FLAG = 0x1, 0x4
AURA_MOD_HEALING_PCT = 118                  # healing taken, %
VISUAL_STARFALL_STAR, VISUAL_LUNAR_ECLIPSE, VISUAL_SOLAR_ECLIPSE = 11040, 11567, 12705


def druid_mod(spell_id, name, icon, text, duration, flag, mods, charges=0):
    """A druid spell's modifiers (family 7: the engine makes the client honour a Hero's): mods, (op, pct) pairs."""
    effects = {n + 1: {**aura(AURA_ADD_PCT_MODIFIER, -pct, op), 'Mask': flag} for n, (op, pct) in enumerate(mods)}
    spell = buff(spell_id, name, icon, text, duration, effects)
    spell['set'] = {**spell['set'], 'SpellFamilyName': DRUID_FAMILY, 'ProcCharges': charges}
    return spell


SPELLS += [
    # Elune's Guardian.
    buff(91300, "Rune of Elune's Guardian", ELUNE_ICON,
         "A Starfire that hits calls a lunar owl: 1 sec later it dives on the same enemy for 50% of the Starfire's "
         'damage and every other enemy nearby for 12% of that. Starfire on its prey calls it back. Up to 3 wait at '
         'once.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    strike(91301, 'Lunar Owl', 'Ability_Hunter_Pet_Owl', ARCANE, VISUAL_STARFALL_STAR),
    dot(91302, 'Lunar Wound', 'Spell_Nature_Moonglow', ARCANE, DURATION_6S, 'Arcane damage every second.'),
    strike(91303, 'Lunar Wound', 'Spell_Nature_Moonglow', ARCANE),
    druid_mod(91304, 'Swift Judgment', ELUNE_ICON, 'Your next Starfire casts 15% faster.', DURATION_5S,
              STARFIRE_FLAG, [(SPELLMOD_CASTING_TIME, 15)], charges=1),
    druid_mod(91305, 'Lunar Flock', ELUNE_ICON, 'Your next Starfire costs 20% less mana.', DURATION_5S,
              STARFIRE_FLAG, [(SPELLMOD_COST, 20)], charges=1),
    druid_mod(91306, 'Guiding Wings', ELUNE_ICON, 'Your next Starfire is instant.', DURATION_5S, STARFIRE_FLAG,
              [(SPELLMOD_CASTING_TIME, 100)], charges=1),
    {**buff(91307, 'Guiding Wings', 'Ability_Druid_Dash', 'Movement speed increased by 20%.', DURATION_5S,
            {1: aura(AURA_MOD_INCREASE_SPEED, 20, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_5S}},
    harmful(91308, 'Twin Moons', 'Ability_Druid_TwilightsWrath',
            'Your next Starfire on this target deals 10% more damage.', DURATION_5S, aura(AURA_DUMMY, 1, 0), ARCANE),
    # Astral Convergence.
    buff(91320, 'Rune of Astral Convergence', CONVERGENCE_ICON,
         'Wrath leaves Sunlight. Starfire on Sunlight collides for 100% of your Arcane spell power, and 90% of that '
         'on every other enemy nearby, and leaves Moonlight. Wrath on Moonlight flares for 40% of your Nature spell '
         'power, and 75% of that on every other enemy nearby, and leaves Sunlight '
         'again.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(91321, 'Sunlight', 'Ability_Druid_EclipseOrange', 'Your Starfire on this target collides with it.',
            DURATION_18S, aura(AURA_DUMMY, 1, 0), NATURE),
    harmful(91322, 'Moonlight', 'Ability_Druid_Eclipse', 'Your Wrath on this target flares.', DURATION_18S,
            aura(AURA_DUMMY, 1, 0), ARCANE),
    strike(91323, 'Lunar Collision', 'Ability_Druid_Eclipse', ARCANE, VISUAL_LUNAR_ECLIPSE),
    strike(91324, 'Solar Flare', 'Ability_Druid_EclipseOrange', NATURE, VISUAL_SOLAR_ECLIPSE),
    dot(91325, 'Astral Rupture', 'Ability_Druid_Eclipse', ARCANE, DURATION_6S, 'Arcane damage every second.'),
    strike(91326, 'Astral Rupture', 'Ability_Druid_Eclipse', ARCANE),
    druid_mod(91327, 'Steady Orbit', CONVERGENCE_ICON, 'Your next Wrath or Starfire casts 50% faster.', DURATION_5S,
              WRATH_FLAG | STARFIRE_FLAG, [(SPELLMOD_CASTING_TIME, 50)], charges=1),
    # Lunar Dominance's (91328): retired with it (2026-12-24).
    druid_mod(91328, 'Lunar Dominance', CONVERGENCE_ICON,
              'Your next Starfire casts 50% faster and costs 20% less mana.', DURATION_5S, STARFIRE_FLAG,
              [(SPELLMOD_CASTING_TIME, 50), (SPELLMOD_COST, 20)], charges=1),
    ground(91329, 'Eventide', 'Spell_Arcane_StarFire', 'AstralRemnant', DURATION_4S),
    strike(91339, 'Eventide', 'Spell_Arcane_StarFire', ARCANE),
    look(91360, 'Astral Rupture', 'Ability_Druid_Eclipse', VISUAL_LUNAR_ECLIPSE),
    # Ursoc's Champion.
    {**buff(91340, "Rune of Ursoc's Champion", URSOC_ICON,
            "Barkskin in Bear Form raises Ursoc's Guard, a shield worth 48% of your maximum health for 16 sec; each "
            'swing in Bear Form brings Barkskin back sooner. Maul during it releases the impact: 15% of your maximum '
            'health on the first enemy, 6% on each other. The guard stays up. Without Maul, the impact releases when '
            'the guard ends.',
            DURATION_INFINITE,
            {1: aura(AURA_DUMMY, 1, 0)}),
     # Its procs: the Hero's swings (the script brings Barkskin back sooner in Bear Form).
     'procs': PROC_DONE_MELEE_AUTO_ATTACK},
    absorb(91341, "Ursoc's Guard", URSOC_ICON, DURATION_6S),
    {**strike(91342, "Ursoc's Blow", 'Ability_Druid_Maul', PHYSICAL), 'visual': 'WakeAftershockLook'},
    look(91343, "Ursoc's Blow", URSOC_ICON, VISUAL_SHOCKWAVE),
    absorb(91346, 'Enduring Champion', URSOC_ICON, DURATION_8S),
]
for _spell in SPELLS:
    if _spell['id'] in (91301, 91303, 91323, 91324, 91326, 91339, 91342):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}

DRUID_MODIFIERS = [
]
SPELLS += [buff(first + slot * 3 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                hidden=True)
           for first, icon, modifiers in DRUID_MODIFIERS
           for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
ICONS += [ELUNE_ICON, CONVERGENCE_ICON, URSOC_ICON, 'Ability_Hunter_Pet_Owl', 'Spell_Nature_Moonglow',
          'Ability_Druid_Dash', 'Ability_Druid_TwilightsWrath', 'Ability_Druid_EclipseOrange', 'Ability_Druid_Eclipse',
          'Ability_Druid_Maul', 'Spell_Nature_StoneClawTotem', 'Ability_Druid_ChallangingRoar',
          'Ability_Druid_DemoralizingRoar']

# ---- The Duelist 91380 and the Stormreaver 91400 (their own dossiers); each one's markers 10 on from its first.
DUELIST_ICON, STORMREAVER_ICON = 'Ability_Rune_Duelist', 'Ability_Rune_Stormreaver'
SHAMAN_FAMILY = 11
THUNDERBOMB_ICON = 'Ability_Shaman_Thunderbomb'     # icons/spells/: ours
THUNDERBOMB_SPEED = 20.0                           # yards a second: the bomb's flight
ROGUE_FAMILY = 8
SPELL_ATTR1_FINISHING_MOVE_DAMAGE = 0x00100000      # a finishing move: needs combo points and spends them
# The spellbook tab of the abilities a rune teaches (build_patch.py: our spells are the Demon Hunter's otherwise).
SPELL_CLASSES = {91370: 'ROGUE', 91371: 'ROGUE', 91382: 'ROGUE'}
# Sabre Slash's hit: designed in the Emberforge Effect Suite (spells/ROGUE_SabreSlash/Sabre_Slash.json, built by
# models/suite_effect.py): a gold slash flashing across the target, a spray of sparks through it, a soft glow; and
# retail's Sabre Slash sound (sounds/spell_ro_saberslash_cast_01).
EFFECTS.update({
    'SabreSlashImpact': {'model': 'ROGUE_SabreSlashImpact', 'effect': 7170, 'shape': 'suite', 'textures': (),
                         'options': {'spec': 'ROGUE_SabreSlash/Sabre_Slash.json'}},
})
SOUNDS = {
    'SabreSlash': {'id': 18136, 'copy': 3091, 'files': ['spell_ro_saberslash_cast_01']},
    # Explosive Shot's impact entry (13590) with the Suite design's explosion (its volume 0.77 and pitch 1.2 baked in).
    'BroadsideBlast': {'id': 18137, 'copy': 13590, 'files': ['fx_grenade_explosion01']},
}
# Broadside's blasts: a cannonball lobbed at each enemy (Blizzard's catapult ball missile at 0.35 and its arcing
# missile motion, as their cannons fire it), bursting as designed in the Effect Suite
# (spells/ROGUE_Broadside/Broadside_Impact.json): fire rings and a scorch on the ground, smoke, sparks and debris.
CANNONBALL_MISSILE, CANNON_LOB = 3778, 701
EFFECTS.update({
    'BroadsideImpact': {'model': 'ROGUE_BroadsideImpact', 'effect': 7171, 'shape': 'suite', 'textures': (),
                        'options': {'spec': 'ROGUE_Broadside/Broadside_Impact.json', 'slot': 'chest'}},
    'BroadsideGround': {'model': 'ROGUE_BroadsideGround', 'effect': 7172, 'shape': 'suite', 'textures': (),
                        'options': {'spec': 'ROGUE_Broadside/Broadside_Impact.json', 'slot': 'base'}},
})
VISUALS.update({
    'BroadsideBlast': {'copy': 11828, 'id': 16802, 'set': {VISUAL_MISSILE_MODEL: CANNONBALL_MISSILE,
                                                         VISUAL_MISSILE_MOTION: CANNON_LOB}, 'kits': {
        'impact': (15741, {KIT_CHEST: 'BroadsideImpact', KIT_BASE: 'BroadsideGround', 'sound': 'BroadsideBlast'})}},
    'SabreSlashHit': {'copy': 253, 'id': 16801, 'clear': ('state', 'statedone', 'area'), 'kits': {
        'impact': (15740, {KIT_CHEST: 'SabreSlashImpact', 'sound': 'SabreSlash'})}},
})
VISUAL_GUNSHOT, VISUAL_SINISTER_STRIKE, VISUAL_THUNDERSTORM, VISUAL_LIGHTNING_BOLT = 8113, 253, 11302, 173
RANGE_20, GCD_CATEGORY = 3, 133
PISTOL_ICON = 'Ability_Rogue_PistolShot'
# The Duelist's rework (2026-12-24): Pistol Shot is always ready (40 Energy, no cooldown); Broadside is no longer a
# finishing move: free, 10 sec, it needs a Round in the Chamber (97050, which every finisher loads) and fires them.
PISTOL_SHOT = action(91382, 'Pistol Shot', PISTOL_ICON,
                   'Fire a conjured pistol at an enemy within 20 yards: 500% of your attack power as Physical damage '
                   'and 1 combo point.', 0, target=TARGET_UNIT_TARGET_ENEMY, range_index=RANGE_20)
PISTOL_SHOT['set'] = {**PISTOL_SHOT['set'], 'PowerType': POWER_ENERGY, 'ManaCost': 40,
                    'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1000}
PISTOL_SHOT['tooltip'] = PISTOL_SHOT['description']
PISTOL_SHOT['unset'] = {'Attributes': 0x10000}      # Evasion's "not while shapeshifted": usable in stealth or a form
BROADSIDE = action(91371, 'Broadside', 'INV_Weapon_Rifle_01',
                   'Fire every Round in the Chamber: a cannonball every 0.2 sec, each dealing 120% of your attack power '
                   '(${$AP*120/100}) as Fire damage to a random enemy within 10 yards of you, or to your target. Your '
                   'finishing moves load a Round for each combo point they spend, up to 15.',
                   10000, target=TARGET_UNIT_TARGET_ENEMY, range_index=RANGE_20)
BROADSIDE['set'] = {**BROADSIDE['set'], 'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1000,
                    'CasterAuraSpell': 97050}
BROADSIDE['tooltip'] = BROADSIDE['description']
BROADSIDE['unset'] = {'Attributes': 0x10000}
VISUAL_EXPLOSIVE_SHOT, VISUAL_SAPPER_CHARGE, SINISTER_STRIKE = 11828, 2899, 1752
SPELLS += [
    # The Duelist: Sabre Slash (Sinister Strike's first rank, its own look; retired with the rework, kept so the
    # server can take it back from those who have it), Broadside and its cannonballs.
    {'id': 91370, 'copy': SINISTER_STRIKE, 'name': 'Sabre Slash', 'icon': 'Ability_Rogue_SabreSlash',
     'description': 'A sabre slash: your Sinister Strike\'s damage and 1 combo point. Every third hit readies '
                    'Opening Shot.',
     'tooltip': '', 'visual': 'SabreSlashHit', 'set': {'SpellFamilyName': ROGUE_FAMILY, 'ManaCost': 30}},
    BROADSIDE,
    {**strike(91372, 'Broadside', 'INV_Weapon_Rifle_01', FIRE, VISUAL_EXPLOSIVE_SHOT), 'visual': 'BroadsideBlast',
     'set': {**strike(91372, '', '', FIRE, VISUAL_EXPLOSIVE_SHOT)['set'], 'Speed': 30.0}},
    look(91373, 'Powder Keg', 'INV_Weapon_Rifle_01', VISUAL_SAPPER_CHARGE),
    # The Duelist (91381, Opening Shot, retired with the rework).
    buff(91380, 'Rune of the Duelist', DUELIST_ICON,
         'Arcane Shot becomes Pistol Shot and Rapid Fire becomes Broadside. Every combo point you gain has a 15% '
         'chance to fire Pistol Shot on its own. Your finishing moves load Rounds in the Chamber, and Broadside fires '
         'them as cannonballs.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    PISTOL_SHOT,
    {**strike(91383, 'Pistol Shot', PISTOL_ICON, PHYSICAL, VISUAL_GUNSHOT)},
    dot(91384, 'Serrated Edge', 'Ability_Rogue_Rupture', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(91385, 'Serrated Edge', 'Ability_Rogue_Rupture', PHYSICAL),
    # Rapid Shots (91386; Advance, Disengaging Shot and Press the Advantage, 91386-91389, retired with Footwork).
    {**buff(91386, 'Rapid Shots', PISTOL_ICON, 'Your next Pistol Shot grants 50 Energy instead of costing it.',
            DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_10S}},
    # 91399 (Sabre Slash's strike) retired with the Duelist's rework.
    # The Stormreaver.
    buff(91400, 'Rune of the Stormreaver', STORMREAVER_ICON,
         'Your swings can reset Stormstrike. Stormstrike charges you for 10 sec, so your melee hits discharge '
         'lightning at their target once a second, arcing to 2 more enemies.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    # 91401, 91402 (Stormfront), 91404 (Echoing Strike), 91408 (Ride the Lightning): retired with their options
    # (three choices a slot), kept defined, never cast.
    {**buff(91401, 'Stormfront', 'Spell_Shaman_ThunderStorm',
            'A storm strikes the enemies around you.', DURATION_6S, {1: aura(AURA_DUMMY, 1, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_6S, 'SpellVisual': VISUAL_THUNDERSTORM}},
    strike(91402, 'Stormfront', 'Spell_Shaman_ThunderStorm', NATURE, VISUAL_LIGHTNING_BOLT),
    # 91403 (Eruption) and 91405-91406 (White-Hot): retired with Lava Lash's half (2026-12-25), kept defined.
    strike(91403, 'Eruption', 'Ability_Shaman_LavaLash', NATURE, VISUAL_THUNDER_HIT),
    strike(91404, 'Echoing Strike', 'Ability_Shaman_Stormstrike', NATURE, VISUAL_THUNDER_HIT),
    dot(91405, 'White-Hot', 'Spell_Fire_Immolation', FIRE, DURATION_6S, 'Fire damage every second.'),
    strike(91406, 'White-Hot', 'Spell_Fire_Immolation', FIRE),
    strike(91407, 'Discharge', 'Spell_Nature_LightningShield', NATURE, VISUAL_THUNDER_HIT),
    {**buff(91408, 'Ride the Lightning', 'Spell_Nature_Lightning', 'Melee attack speed increased by 40%.',
            DURATION_6S, {1: aura(AURA_MOD_MELEE_HASTE, 40, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_6S}},
]
for _spell in SPELLS:
    if _spell['id'] == 91383:
        _spell['set'] = {**_spell['set'], 'Speed': 60.0}
    if _spell['id'] in (91372, 91383, 91385, 91399, 91402, 91403, 91404, 91406, 91407):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
# Its procs: every melee ability that hits; the script discharges while charged (once a second).
for _spell in SPELLS:
    if _spell['id'] == 91400:
        _spell['set'] = {**_spell['set'], 'ProcFlags': PROC_DONE_MELEE_SPELL, 'ProcChance': 101}
# The Stormreaver's markers: the Extended Options' block (93075, below); 91410-91418 retired.
ICONS += ['Ability_Rogue_SabreSlash', PISTOL_ICON, DUELIST_ICON, STORMREAVER_ICON, 'INV_Weapon_Rifle_01',
          'Ability_Rogue_Rupture',
          'Ability_Hunter_RunningShot',
          'Ability_Rogue_SinisterCalling', 'Spell_Shaman_ThunderStorm', 'Ability_Shaman_LavaLash',
          'Spell_Fire_Immolation', 'Spell_Nature_LightningShield', 'Spell_Nature_Lightning']

# ---- Ember's Wrath 91430 and Whitefang 91450 (their own dossiers), their markers 1 on. The Hero's own Fire Blast
# and Icy Touch work in Cat Form at their own costs (Fire Blast's form rule: patch_spells.RUNE_FREED, the server
# keeping it for everyone but a Cat with the rune); 91420 and 91440, the Cat Form copies they first taught, are gone.
EMBERS_ICON, WHITEFANG_ICON = 'Ability_Rune_EmbersWrath', 'Ability_Rune_Whitefang'
VISUAL_FIRE_BLAST, VISUAL_SCORCH, VISUAL_ICE_LANCE, VISUAL_FROST_TRAP = 143, 945, 7906, 3759
AURA_MOD_DODGE_PERCENT = 49
_SPEED = {1: aura(AURA_MOD_INCREASE_SPEED, 30, 0)}
SPELLS += [
    {**dot(91421, 'Cinder Wound', 'Spell_Fire_Incinerate', FIRE, DURATION_10S, 'Fire damage every 2 sec.')},
    strike(91422, 'Cinder Wound', 'Spell_Fire_Incinerate', FIRE),
    {**dot(91423, 'Cinder Wound', 'Spell_Fire_Incinerate', FIRE, DURATION_10S, 'Fire damage every 2 sec.')},
    strike(91424, 'Wild Embers', 'Spell_Fire_Fireball', FIRE, VISUAL_FIRE_BLAST),
    strike(91425, 'Blazing Rake', 'Ability_Druid_Disembowel', FIRE, VISUAL_SCORCH),
    strike(91426, 'Molten Bite', 'Ability_Druid_FerociousBite', FIRE, VISUAL_SCORCH),
    # 91427-91428 (Ember Rush's speed and Energy back): retired with their option (2026-12-24), kept defined.
    {**buff(91427, 'Ember Rush', 'Spell_Fire_BurningSpeed', 'Movement speed increased by 20%.', DURATION_4S,
            {1: aura(AURA_MOD_INCREASE_SPEED, 20, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_4S}},
    {**buff(91428, 'Ember Rush', 'Spell_Fire_BurningSpeed',
            'Your next Blazing Strike or Fiery Explosion gives 10 Energy back.', DURATION_6S,
            {1: aura(AURA_DUMMY, 1, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_6S}},
    buff(91430, "Rune of Ember's Wrath", EMBERS_ICON,
         'Fire Blast works in Cat Form. On an enemy bleeding from your Rake or Rip, it ignites Cinder Wound: 70% of '
         'your attack power plus 100% of your spell power as Fire damage over 6 sec, and turns your next Claw into '
         'Blazing Strike (a stronger Cinder Wound on its target) or your next Swipe into Fiery Explosion.',
         DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(91441, 'Frozen Prey', 'Spell_Frost_FrostShock', 'Marked: the next Shred or Mangle shatters it.',
            DURATION_16S, aura(AURA_DUMMY, 1, 0), FROST),
    strike(91443, 'Shatter', 'Spell_Frost_FrostBlast', FROST, VISUAL_ICE_LANCE),
    dot(91444, 'Winter Wound', 'Spell_Frost_ChainsOfIce', FROST, DURATION_6S, 'Frost damage every second.'),
    strike(91445, 'Winter Wound', 'Spell_Frost_ChainsOfIce', FROST),
    {**buff(91446, 'Cold Pursuit', 'Spell_Frost_ArcticWinds', 'Movement speed increased by 30%.', DURATION_4S,
            {1: aura(AURA_MOD_INCREASE_SPEED, 30, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_4S}},
    # 91447 (Lingering Frost's slow): retired, kept defined, never cast
    harmful(91447, 'Snowblind', 'Spell_Frost_FrostNova', 'Movement slowed by 30%.', DURATION_3S,
            aura(AURA_MOD_DECREASE_SPEED, -30, 0), FROST),
    {**buff(91448, 'Snowblind', 'Spell_Frost_FrostNova', 'Dodge chance increased by 15%.', DURATION_3S,
            {1: aura(AURA_MOD_DODGE_PERCENT, 15, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_3S}},
    buff(91450, 'Rune of Whitefang', WHITEFANG_ICON,
         'Icy Touch, in Cat Form too, lays Frozen Prey on its enemy: your next Shred or Mangle on it shatters it for '
         '200% of your attack power as Frost damage, and turns your next Claw into Frostfang '
         'Strike.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    strike(91460, 'Frozen Trail', 'Spell_Frost_FrostNova', FROST),
]
# The shocks' empowered strikes: Flame Shock's Kindled (Blazing Strike, its bleed; Fiery Explosion, a Fire Nova),
# Frost Shock's Frostbitten (Frostfang Strike, Frostbite and its slow; Glacial Burst, a Frost Nova, and its slow).
VISUAL_FROST_SHOCK, VISUAL_FIRE_NOVA, VISUAL_FROST_NOVA = 144, 14908, 17
SPELLS += [
    {**buff(91463, 'Kindled', 'Spell_Fire_FlameShock',
            'Your next Claw is a Blazing Strike; your next Swipe a Fiery Explosion.', DURATION_10S,
            {1: aura(AURA_DUMMY, 1, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_10S}},
    strike(91464, 'Blazing Strike', 'Spell_Fire_FlameShock', FIRE, VISUAL_FIRE_BLAST),
    dot(91465, 'Blazing Bleed', 'Ability_Druid_Rake', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(91466, 'Blazing Bleed', 'Ability_Druid_Rake', PHYSICAL),
    strike(91467, 'Fiery Explosion', 'Spell_Fire_SealOfFire', FIRE, VISUAL_SCORCH),
    {**buff(91468, 'Frostbitten', 'Spell_Frost_FrostShock',
            'Your next Claw is a Frostfang Strike (with Glacial Burst, your next Swipe a Glacial Burst).',
            DURATION_10S,
            {1: aura(AURA_DUMMY, 1, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_10S}},
    strike(91469, 'Frostfang Strike', 'Spell_Frost_FrostShock', FROST, VISUAL_FROST_SHOCK),
    dot(91470, 'Frostbite', 'Spell_Frost_FrostArmor', FROST, DURATION_6S, 'Frost damage every second.'),
    strike(91471, 'Frostbite', 'Spell_Frost_FrostArmor', FROST),
    harmful(91472, 'Frostbite', 'Spell_Frost_FrostArmor', 'Movement slowed by 30%.', DURATION_6S,
            aura(AURA_MOD_DECREASE_SPEED, -30, 0), FROST),
    strike(91473, 'Glacial Burst', 'Spell_Frost_FrostNova', FROST, VISUAL_ICE_LANCE),
    harmful(91474, 'Glacial Burst', 'Spell_Frost_FrostNova', 'Movement slowed by 50%.', DURATION_4S,
            aura(AURA_MOD_DECREASE_SPEED, -50, 0), FROST),
    look(91475, 'Fiery Explosion', 'Spell_Fire_SealOfFire', VISUAL_FIRE_NOVA),
    look(91476, 'Glacial Burst', 'Spell_Frost_FrostNova', VISUAL_FROST_NOVA),
]
for _spell in SPELLS:
    if _spell['id'] in (91464, 91466, 91467, 91469, 91471, 91473):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
# Blazing Bleed's tick is a bleed, as Rake's and Rip's are (the server's copy also ignores armor: hero_resources.cpp).
next(spell for spell in SPELLS if spell['id'] == 91466)['effects'][1]['Mechanic'] = MECHANIC_BLEED
ICONS += ['Spell_Fire_FlameShock', 'Spell_Fire_SealOfFire', 'Spell_Frost_FrostArmor', 'Ability_Druid_Rake']
# The empowered Swipes' looks, designed in the Emberforge Effect Suite (spells/DRUID_CatSwipe: Swipe (Fire Cat),
# Swipe (Frost Cat)): their flames and bits on each enemy Fiery Explosion or Glacial Burst hits (slot 'chest'), and
# their sparks at the cat's own feet with the impact sound (slot 'caster', on the look the cat casts on itself). The
# Swipe's own arc (SwipeCaster) plays as ever; its tint in the Suite is a Game model layer, not carried yet.
EFFECTS.update({
    'FieryExplosionImpact': {'model': 'DRUID_FieryExplosionImpact', 'effect': 7173, 'shape': 'suite', 'textures': (),
                             'options': {'spec': 'DRUID_CatSwipe/Swipe_Fire_Cat.json'}},
    'GlacialBurstImpact': {'model': 'DRUID_GlacialBurstImpact', 'effect': 7174, 'shape': 'suite', 'textures': (),
                           'options': {'spec': 'DRUID_CatSwipe/Swipe_Frost_Cat.json'}},
    'FieryExplosionCaster': {'model': 'DRUID_FieryExplosionCaster', 'effect': 7175, 'shape': 'suite', 'textures': (),
                             'options': {'spec': 'DRUID_CatSwipe/Swipe_Fire_Cat.json', 'slot': 'caster'}},
    'GlacialBurstCaster': {'model': 'DRUID_GlacialBurstCaster', 'effect': 7176, 'shape': 'suite', 'textures': (),
                           'options': {'spec': 'DRUID_CatSwipe/Swipe_Frost_Cat.json', 'slot': 'caster'}},
})
# Blazing Bleed's look (spells/DRUID_CatSwipe/Blazing_Bleed.json): flames streaming from the bleeding enemy's
# chest, looping for as long as the bleed lasts (its state kit).
EFFECTS['BlazingBleedState'] = {
    'model': 'DRUID_BlazingBleedState', 'effect': 7177, 'shape': 'suite', 'textures': (),
    'options': {'spec': 'DRUID_CatSwipe/Blazing_Bleed.json', 'loop': True}}
VISUALS['BlazingBleedBurn'] = {
    'copy': 253, 'id': 16807, 'clear': ('precast', 'cast', 'impact', 'statedone', 'area'),
    'kits': {'state': (15746, {KIT_CHEST: 'BlazingBleedState', 'sound': None, 'procs': False})}}
SWIPE_IMPACT_SOUND = 3134                      # the Suite effects' impact sound (SoundEntries)
_LOOK_CLEAR = ('precast', 'cast', 'state', 'statedone', 'area')
VISUALS.update({
    'FieryExplosionHit': {'copy': 253, 'id': 16803, 'clear': _LOOK_CLEAR, 'kits': {
        'impact': (15742, {KIT_CHEST: 'FieryExplosionImpact', 'sound': None})}},
    'GlacialBurstHit': {'copy': 253, 'id': 16804, 'clear': _LOOK_CLEAR, 'kits': {
        'impact': (15743, {KIT_CHEST: 'GlacialBurstImpact', 'sound': None})}},
    'FieryExplosionCast': {'copy': 253, 'id': 16805, 'clear': _LOOK_CLEAR, 'kits': {
        'impact': (15744, {KIT_BASE: 'FieryExplosionCaster', KIT_CHEST: 0, 'sound': SWIPE_IMPACT_SOUND})}},
    'GlacialBurstCast': {'copy': 253, 'id': 16806, 'clear': _LOOK_CLEAR, 'kits': {
        'impact': (15745, {KIT_BASE: 'GlacialBurstCaster', KIT_CHEST: 0, 'sound': SWIPE_IMPACT_SOUND})}},
})
for _spell in SPELLS:
    _look = {91465: 'BlazingBleedBurn', 91467: 'FieryExplosionHit', 91473: 'GlacialBurstHit',
             91475: 'FieryExplosionCast', 91476: 'GlacialBurstCast'}.get(_spell['id'])
    if _look:
        _spell['visual'] = _look
# Frozen Trail's patch: Frost Trap's frost on the ground.
_trail = ground(91449, 'Frozen Trail', 'Spell_Frost_FrostNova', None, DURATION_4S)
_trail.pop('visual')
_trail['set']['SpellVisual'] = VISUAL_FROST_TRAP
SPELLS.append(_trail)
for _spell in SPELLS:
    if _spell['id'] in (91421, 91423):          # Cinder Wound ticks every 2 sec
        _spell['effects'][1]['Amplitude'] = 2000
    if _spell['id'] in (91422, 91424, 91425, 91426, 91443, 91445, 91460):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
ICONS += [EMBERS_ICON, WHITEFANG_ICON, 'Spell_Fire_Fireball', 'Spell_Fire_Incinerate', 'Ability_Druid_Disembowel',
          'Ability_Druid_FerociousBite', 'Spell_Fire_BurningSpeed', 'Spell_DeathKnight_IceTouch',
          'Spell_Frost_FrostShock', 'Spell_Frost_FrostBlast', 'Spell_Frost_ChainsOfIce', 'Spell_Frost_ArcticWinds',
          'Spell_Frost_FrostNova', 'Spell_Frost_ColdHearted']

RUNE_AURAS = {90730, 90750, 90770, 90790, 90810, 90860, 90890, 90920, 90950, 90980, 91130, 91200, 91220,
              91240, 91260, 91280, 91300, 91320, 91340, 91380, 91400, 91430, 91450}
for _spell in SPELLS:
    if _spell['id'] in RUNE_AURAS:
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}

# The spells that wear the new hits and bursts.
for _spell in SPELLS:
    _key = {90774: 'ThunderEchoHitLook', 90775: 'ThunderBurstLook', 90864: 'WakeAftershockLook',
            90954: 'SunFractureLook', 90956: 'SunCollapseLook'}.get(_spell['id'])
    if _key:
        _spell['visual'] = _key

# ---- The Tank Collection (its own compendium): Red Communion 91490, Primal Worldwarden 91510, Black Covenant 91530,
# their markers 1 on; the collection's Tank Foundation 91543 (NPC attacks never critically strike) and Challenge 91542.
COMMUNION_ICON, WORLDWARDEN_ICON, COVENANT_ICON = ('Ability_Rune_RedCommunion', 'Ability_Rune_PrimalWorldwarden',
                                                   'Ability_Rune_BlackCovenant')
TAUNT = 355
LASH_ICON, SIPHON_ICON = 'Ability_Covenant_Lash', 'Ability_Covenant_SoulSiphon'
DRAIN_LIFE = 689
RANGE_10, RANGE_30 = 7, 4
DURATION_30MIN, DURATION_30S = 30, 9
CAST_2S = 5
AURA_MOD_INCREASE_HEALTH_PERCENT, AURA_MOD_BASE_RESISTANCE_PCT, AURA_MOD_RESISTANCE = 133, 142, 22
AURA_MOD_ATTACKER_SPELL_CRIT, AURA_MOD_ATTACKER_MELEE_CRIT, AURA_MOD_ATTACKER_RANGED_CRIT = 179, 187, 188
SPELL_ATTR5_ALLOW_ACTION_DURING_CHANNEL = 0x1
SHADOWFLAME = SHADOW | FIRE
MAGIC_SCHOOLS = 0x7E
EFFECT_APPLY_AURA = 6
VISUAL_SHADOW_BOLT_HIT, VISUAL_BLOOD_BOIL = 64, 13005


def tank_action(spell_id, name, icon, text, cooldown, gcd=False, cast=1, target=TARGET_UNIT_CASTER, range_index=1):
    spell = action(spell_id, name, icon, text, cooldown, target, range_index)
    spell['set'] = {**spell['set'], 'CastingTimeIndex': cast}
    if gcd:
        spell['set'].update({'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1500})
    spell['tooltip'] = ''
    # Usable in any form or stance (the template's "not while shapeshifted" kept a tank in Defensive Stance or Bear
    # Form from casting them at all; Bind: Voidwalker refuses a form itself, on the server).
    spell['unset'] = {'Attributes': 0x10000}
    return spell


SPELLS += [
    # Red Communion: the link, its pulse, Sanguine Recall and its blow, ward and heal, Shared Weakness, Arterial Echo.
    harmful(91480, 'Crimson Link', 'Spell_DeathKnight_BloodBoil', 'Linked by blood.', DURATION_15S,
            aura(AURA_DUMMY, 1, 0), SHADOW),
    strike(91481, 'Communion Pulse', 'Spell_DeathKnight_BloodBoil', SHADOW, VISUAL_SHADOW_BOLT_HIT),
    tank_action(91482, 'Sanguine Recall', COMMUNION_ICON,
                'Each enemy linked to you within 20 yards takes 30% of your attack power as Shadow damage, and you '
                'gain an absorb of 3% of your maximum health plus 0.5% for each further enemy, up to 5%, for 5 sec. '
                'Needs a linked enemy in range.', 18000),
    strike(91483, 'Sanguine Recall', COMMUNION_ICON, SHADOW, VISUAL_SHADOW_BOLT_HIT),
    absorb(91484, 'Sanguine Ward', COMMUNION_ICON, DURATION_5S),
    heal(91485, 'Blood Reclamation', 'Spell_DeathKnight_DeathStrike', ''),
    harmful(91486, 'Shared Weakness', 'Spell_Shadow_ShadowWordPain', 'Magic damage dealt to the warden reduced.',
            DURATION_4S, aura(AURA_DUMMY, 1, 0), SHADOW),
    harmful(91487, 'Arterial Echo', 'Spell_DeathKnight_BloodPlague', 'Shadow damage every second.', DURATION_4S,
            {**aura(AURA_PERIODIC_DAMAGE, 0, 0), 'Amplitude': 1000}, SHADOW),
    strike(91488, 'Crimson Strike', 'Spell_Deathknight_BloodPresence', SHADOW, VISUAL_SHADOW_BOLT_HIT),
    # Blood Boil while bound: the client checks a Blood rune itself ("Not enough runes") whatever the server
    # waives, so the rune puts this in its place: Rage and a cooldown, the script casting the Hero's Blood Boil.
    tank_action(91544, 'Crimson Communion', 'Spell_DeathKnight_BloodBoil',
                'Your Blood Boil, boiling the blood of all enemies within 10 yards and linking every one of them to '
                'you. Costs Rage instead of a Blood rune.', 6000, gcd=True),
    buff(91490, 'Rune of Red Communion', COMMUNION_ICON,
         'Blood Boil becomes Crimson Communion, linking every enemy it hits to you, and 22.5% of the damage you deal '
         'them '
         'heals you. Blood Strike on a linked enemy hits it harder and the other linked enemies too. Death Strike '
         'becomes Sanguine Recall.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    # Primal Worldwarden: the totem and its anchor, Worldguard, the three commands, Magma Lash, Striding Heart and
    # Stoneblood Lash.
    tank_action(91500, 'Worldheart Totem', WORLDWARDEN_ICON,
                'Summons the Worldheart Totem for 30 min: it follows 3 yards in front of you. With a shield on, it '
                'gives you Worldguard: 8% less damage taken and 200% more threat. Your Earth, Flame and Frost Shocks '
                'command it.', 6000, gcd=True),
    tank_action(91501, 'Place Worldheart', 'Spell_Nature_StoneClawTotem',
                'Moves the Worldheart Totem to your target, or to you, within 20 yards and anchors it there for 6 '
                'sec.', 8000),
    {**buff(91502, 'Worldguard', WORLDWARDEN_ICON, 'Damage taken reduced; threat increased.', DURATION_INFINITE,
            {1: aura(AURA_MOD_THREAT, 200, ALL_SCHOOLS), 2: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -8, ALL_SCHOOLS)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_INFINITE}},
    absorb(91503, 'Earthen Command', 'Spell_Nature_EarthShock', DURATION_4S),
    strike(91504, 'Flame Command', 'Spell_Fire_FlameShock', FIRE, VISUAL_FIRE_NOVA),
    harmful(91505, 'Frost Command', 'Spell_Frost_FrostShock', 'Movement slowed; damage to the warden reduced.',
            DURATION_12S, aura(AURA_MOD_DECREASE_SPEED, -35, 0), FROST),
    strike(91506, 'Magma Lash', 'Ability_Shaman_LavaLash', FIRE, VISUAL_SCORCH),
    {**buff(91508, 'Striding Heart', 'Spell_Nature_EarthBindTotem', 'Movement speed increased by 25%.', DURATION_3S,
            {1: aura(AURA_MOD_INCREASE_SPEED, 25, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_3S}},
    heal(91509, 'Stoneblood Lash', 'Ability_Shaman_LavaLash', ''),
    buff(91510, 'Rune of the Primal Worldwarden', WORLDWARDEN_ICON,
         'Stoneskin Totem becomes the Worldheart Totem, which follows you and gives you Worldguard while you have a '
         'shield equipped. Your Earth, Flame and Frost Shocks command it, Stormstrike repeats the last command, and '
         'Lava Lash lays a magma line to it. Totemic Recall becomes Place Worldheart.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    # Black Covenant: Bind Guardian, Covenant Armor and its pact, Covenant Lash, Soul Siphon, its ward and slow,
    # Dark Intercession.
    tank_action(91520, 'Bind: Voidwalker', 'Spell_Shadow_SummonVoidWalker',
                'Binds a Voidwalker to you as Covenant Armor until you cast this again: 50% more armor plus 2,500, '
                '15% more maximum health, 200% more threat; armor past the cap lowers physical damage taken. Searing '
                'Pain becomes Covenant Lash and Drain Life Soul Siphon.', 10000, cast=CAST_2S),
    {**buff(91521, 'Covenant Armor', COVENANT_ICON,
            'Armor, maximum health and threat increased.', DURATION_INFINITE,
            # 1: 50% of the Hero's armor, flat (the script's amount). The first design's 6% less damage taken went
            # (armor past the cap, the script's, took its place).
            {1: aura(AURA_MOD_RESISTANCE, 0, 1), 2: aura(AURA_MOD_INCREASE_HEALTH_PERCENT, 15, 0)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_INFINITE}},
    buff(91522, 'Covenant Pact', COVENANT_ICON, '', DURATION_INFINITE,
         {1: aura(AURA_MOD_THREAT, 200, ALL_SCHOOLS), 2: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, 0, MAGIC_SCHOOLS),
          3: aura(AURA_MOD_RESISTANCE, 0, 1)},          # the pact's 2,500 armor at 60 (the script's amount)
         hidden=True),
    tank_action(91523, 'Covenant Lash', LASH_ICON,
                'An instant lash: 80% of your spell power as Shadowflame damage, with 100% more threat. Its '
                'victim is scarred for 8 sec, dealing you 6% less damage.', 0,
                gcd=True, target=TARGET_UNIT_TARGET_ENEMY, range_index=RANGE_10),
    strike(91524, 'Covenant Lash', LASH_ICON, SHADOWFLAME, VISUAL_SHADOW_BOLT_HIT),
    {'id': 91525, 'copy': DRAIN_LIFE, 'name': 'Soul Siphon', 'icon': SIPHON_ICON,
     'description': 'Channels for 3 sec, moving at 70% speed: each second 45% of your spell power as Shadow damage '
                    'and a heal of 1.25% of your maximum health. Its victim is Hollowed for 15 sec, dealing you 16% '
                    'less damage.', 'tooltip': '',
     'set': {**NO_FAMILY, 'DurationIndex': DURATION_3S, 'RangeIndex': RANGE_30, 'RecoveryTime': 15000,
             'ManaCost': 0, 'ManaCostPercentage': 6, 'ChannelInterruptFlags': 0,
             'AttributesEx5': SPELL_ATTR5_ALLOW_ACTION_DURING_CHANNEL, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0},
     'unset': {'Attributes': 0x10000},
     'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_PERIODIC_DUMMY, 'Amplitude': 1000, 'BasePoints': 0,
                     'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
     'clear': [2, 3]},
    strike(91526, 'Soul Siphon', SIPHON_ICON, SHADOW),
    heal(91527, 'Soul Siphon', SIPHON_ICON, ''),
    absorb(91528, 'Siphoning Ward', 'Spell_Shadow_LifeDrain02', DURATION_3S),
    tank_action(91529, 'Dark Intercession', 'Spell_Shadow_AntiShadow',
                '15% less damage taken for 6 sec; Covenant Lash also strikes every enemy within 6 yards of its '
                'victim for 50% of its damage.', 30000),
    buff(91530, 'Rune of the Black Covenant', COVENANT_ICON,
         'Summon Voidwalker becomes Bind: Voidwalker, which binds your Voidwalker to you as Covenant Armor. While '
         'bound, Searing Pain becomes Covenant Lash and Drain Life becomes Soul Siphon. Shadow Ward becomes Dark '
         'Intercession.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    {**buff(91540, 'Dark Intercession', 'Spell_Shadow_AntiShadow', 'Damage taken reduced.', DURATION_6S,
            {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -15, ALL_SCHOOLS)}),
     'set': {**SHOWN, 'DurationIndex': DURATION_6S}},
    buff(91541, 'Soul Siphon', 'Spell_Shadow_LifeDrain02', '', DURATION_3S,
         {1: aura(AURA_MOD_DECREASE_SPEED, -30, 0)}, hidden=True),
    # The collection's foundation: Challenge (a free 30-yard taunt, off the global cooldown, 8 sec) and the passive.
    {'id': 91542, 'copy': TAUNT, 'name': 'Challenge', 'icon': 'Spell_Nature_Reincarnation',
     'description': 'Taunts an enemy within 30 yards to attack you for 3 sec.', 'tooltip': '',
     'set': {**NO_FAMILY, 'Stances': 0, 'StancesNot': 0, 'RangeIndex': RANGE_30, 'RecoveryTime': 8000,
             'ManaCost': 0, 'PowerType': 0, 'StartRecoveryCategory': 0, 'StartRecoveryTime': 0,
             'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0}},
    buff(91543, 'Tank Foundation', COVENANT_ICON, '', DURATION_INFINITE,
         {1: aura(AURA_MOD_ATTACKER_MELEE_CRIT, -100, 0), 2: aura(AURA_MOD_ATTACKER_RANGED_CRIT, -100, 0),
          3: aura(AURA_MOD_ATTACKER_SPELL_CRIT, -100, ALL_SCHOOLS)}, hidden=True),
]
# The Worldheart's magma line: Flamestrike's burning ground, laid along it by the script.
_magma = ground(91507, 'Magma Lash', 'Ability_Shaman_LavaLash', None, DURATION_4S)
_magma.pop('visual')
_magma['set']['SpellVisual'] = FX_FLAMESTRIKE_GROUND
SPELLS.append(_magma)
for _spell in SPELLS:
    if _spell['id'] in (91481, 91483, 91488, 91504, 91506, 91524, 91526):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    if _spell['id'] == 91544:       # 20 Rage (tenths)
        _spell['set'] = {**_spell['set'], 'PowerType': 1, 'ManaCost': 200}
    if _spell['id'] == 91523:       # 8% of base mana, on the global cooldown
        _spell['set'] = {**_spell['set'], 'PowerType': 0, 'ManaCostPercentage': 8}
    if _spell['id'] == 91521:       # bound: Shadowform's look in the Voidwalker's purple
        _spell['visual'] = 'CovenantBound'
# The Black Covenant's markers: the Extended Options' block (93100, below); 91531-91539 retired.
for _spell in SPELLS:
    if _spell['id'] in (91490, 91510, 91530):
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
ICONS += [COMMUNION_ICON, WORLDWARDEN_ICON, COVENANT_ICON, 'Spell_DeathKnight_BloodBoil',
          'Spell_DeathKnight_DeathStrike', 'Spell_Shadow_ShadowWordPain', 'Spell_DeathKnight_BloodPlague',
          'Spell_Nature_StoneClawTotem', 'Spell_Nature_EarthShock', 'Spell_Nature_EarthBindTotem',
          'Spell_Fire_SoulBurn', 'Spell_Shadow_LifeDrain02', 'Spell_Shadow_AntiShadow', 'Spell_Nature_Reincarnation',
          LASH_ICON, SIPHON_ICON, 'Spell_Shadow_SummonVoidWalker']
# The spellbook's class tabs for what the Tank Collection teaches (the default for our own spells is the Demon
# Hunter's): the Worldheart's Shaman, Sanguine Recall Death Knight, the Covenant's Warlock, Challenge Warrior.
SPELL_CLASSES.update({91482: 'DEATHKNIGHT', 91544: 'DEATHKNIGHT', 91500: 'SHAMAN', 91501: 'SHAMAN',
                      91520: 'WARLOCK', 91523: 'WARLOCK', 91525: 'WARLOCK', 91529: 'WARLOCK', 91542: 'WARRIOR'})
# Covenant Armor's look: Shadowform's (its darkening character effect and the shadow at the feet) tinted the
# Voidwalker's purple, with Shadow Dance's purple wisps about the body.
COVENANT_TINT = 0x6A5010A0                      # ARGB: Shadowform's own is 0x4A1C0108, near-black red
KIT_TINT = 21                                   # the kit's first character effect's first parameter: its colour
VISUALS['CovenantBound'] = {'copy': 3619, 'id': 16808, 'kits': {
    'state': (15747, {KIT_TINT: COVENANT_TINT, KIT_CHEST: FX_SHADOW_DANCE})}}

AURA_ADD_FLAT_MODIFIER = 107
SHRED_FLAG, MAUL_FLAG = 0x8000, 0x800
MANGLE_CAT_FLAG1 = 0x400                            # SpellFamilyFlags1: Mangle (Cat)
SINISTER_STRIKE_FLAG = 0x2
BUILDER_FLAGS = 0x2 | 0x4 | 0x2000000 | 0x4000000    # Sinister Strike, Backstab, Hemorrhage, Ghostly Strike
EVISCERATE_FLAG = 0x20000                              # Eviscerate (SpellEffects.cpp's own test)


def family_mod(spell_id, name, icon, text, duration, family, flag, aura_type, op, value):
    """A spell modifier of a class's (its family: the engine makes the client honour a Hero's), one charge."""
    spell = buff(spell_id, name, icon, text, duration, {1: {**aura(aura_type, value, op), 'Mask': flag}})
    spell['set'] = {**spell['set'], 'SpellFamilyName': family, 'ProcCharges': 1}
    return spell


# ---- The Extended Options (5 choices a slot): 20 ids a rune from 91600, its 15 markers (+ slot * 5 + choice) and
# then its new spells.
# The updated compendium's new runes: their own icons (icons/spells/).
RIFT_ICON, NORTH_ICON, TRUESHOT_ICON = ('Ability_Rune_HungeringRift', 'Ability_Rune_HowlingNorth',
                                       'Ability_Rune_Trueshot')
STEADY_SHOT, HUNTER_FAMILY = 56641, 9
ARCANE_SHOT_SPELL, AIMED_SHOT_VISUAL, CAST_1_5S = 3044, 7955, 16
# Aimed Shot's family: what the Hero's Aimed Shot talents touch.
AIMED_SHOT_FAMILY = {'SpellFamilyName': HUNTER_FAMILY, 'SpellFamilyFlags0': 0x20000, 'SpellFamilyFlags1': 0,
                     'SpellFamilyFlags2': 0}
AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL = 71
# The healer and tank runes after them: their own icons too.
SCARLET_ICON, GROVE_ICON, IRON_ICON = ('Ability_Rune_ScarletBenediction', 'Ability_Rune_Evergrove',
                                       'Ability_Rune_IronReckoning')
EXTENDED_MODIFIERS = [
    # Three a slot (runes.cpp's Layout): Resonant Echo, Scarlet Bloom, Shielded Echo, Reversion, Lingering Light and
    # Spiritbloom are retired.
    (93401, SCARLET_ICON, [('Echoing Shock', 'Resonant Echo', 'Scarlet Bloom', 'Shielded Echo', 'Renewing Echo'),
                           ('Reversion', 'Echo Chamber', 'Vow of the Wounded', 'Lingering Light', 'Drifting Petals'),
                           ('Crimson Tide', 'Spiritbloom', 'Temporal Anomaly', 'Stasis', 'Crimson Absolution')]),
    # Three a slot (runes.cpp's Layout): Tending Roots, Barkwoven, Far Seeking, Swift Seeding, Grove Shelter and
    # Blooming Ground are retired.
    (93426, GROVE_ICON, [('Deep Roots', 'Fourfold Grove', 'Heartwood', 'Tending Roots', 'Barkwoven'),
                         ('Far Seeking', 'Evergreen', 'Seed Drift', 'Swift Seeding', 'Quickening Grove'),
                         ('Verdant Swiftmend', 'Overgrowth', 'Grove Shelter', 'Blooming Ground', 'Verdant Surge')]),
    (93451, IRON_ICON, [('Crushing Reprisal', 'Wide Reckoning', 'Immovable', 'Aftershock', 'Iron Brand'),
                        ('Retaliation', 'Shaking Ground', 'Stored Force', 'Echoing Slam', 'Rending Impact'),
                        ('Fortified Bulwark', 'Shielded Advance', 'Commanding Force', 'Last Bastion',
                         'Wall of Iron')]),
    # Astral Convergence, three a slot (2026-12-24): Starfall Shards, Dawn Chorus, Shared Light, Lunar Dominance, Solar
    # Scorch and Total Eclipse retired (their hidden markers kept, never reused).
    (91600, CONVERGENCE_ICON, [('Perfect Alignment', 'Converging Skies', 'Astral Rupture', 'Starfall Shards',
                                'Lunar Aftershock'),
                               ('Long Twilight', 'Crossed Horizons', 'Steady Orbit', 'Dawn Chorus', 'Shared Light'),
                               ('Solar Return', 'Lunar Dominance', 'Eventide', 'Solar Scorch', 'Total Eclipse')]),
    # Phoenix Wake, three a slot (2026-12-24): Searing Blast, Firestarter, Fuel the Fire, Heat Wave, Ashes to Ashes and
    # Cinder Storm retired (their hidden markers kept, never reused).
    (91620, PHOENIX_ICON, [('Searing Blast', 'Ember Heart', 'Firestarter', 'Lingering Heat', 'Fuel the Fire'),
                           ('Twin Phoenix', 'Searing Talon', 'Pyromaniac', 'Blazing Talon', 'Heat Wave'),
                           ('Long Rise', 'Phoenix Fury', 'Reborn', 'Ashes to Ashes', 'Cinder Storm')]),
    # Astral Horizon, three a slot (2026-12-24): Deep Charge, Overcharged Blast, Missile Charge, Steady Charge,
    # Afterglow and Free Power retired (their hidden markers kept, never reused).
    (91645, HORIZON_ICON, [('Deep Charge', 'Quick Start', 'Overcharged Blast', 'Missile Charge', 'Steady Charge'),
                           ('Wide Barrage', 'Focused Barrage', 'Bigger Starburst', 'Ricochet', 'Star Field'),
                           ('Endless Power', 'Afterglow', 'Empowered Cleave', 'Recharged Power', 'Free Power')]),
    # Arcane Mind's, three a slot since 2026-12-24 (runes.cpp's Layout): Steep Descent, Brink, Deep Focus, Downward
    # Spiral, Restful Missiles and Unbidden Mind retired (their markers never worn).
    (91670, MIND_ICON, [('Steep Descent', 'Brink', 'Overdraw', 'Last Reserve', 'Deep Focus'),
                        ('Splitting Missiles', 'Arcane Ripple', 'Downward Spiral', 'Heavy Blast',
                         'Restful Missiles'),
                        ('Long Unbound', 'Perfect Echo', 'Unbidden Mind', 'Collapse', 'Mind Rush')]),
    # Three a slot (runes.cpp's Layout): Desperate Light, Lingering Light, Final Benediction, Afterglow, Parting
    # Grace and Greater Farewell are retired.
    (91695, GUIDING_ICON, [('Steady Light', 'Shared Light', 'Sheltering Light', 'Desperate Light',
                            'Lingering Light'),
                           ('Rising Star', 'Quickened Light', 'Seeking Light', 'Trail of Light', 'Steady Passage'),
                           ('Final Benediction', 'Afterglow', 'Parting Grace', 'Starburst Farewell',
                            'Greater Farewell')]),
    # The Spectral Blade, three a slot (2026-12-24): Shadow Cleave, Shadow Twin, Fatal Opening, Death Follows,
    # Vanishing Act and Blood Price retired (their hidden markers kept, never reused).
    (91720, BLADE_ICON, [('Executioner', 'Thousand Cuts', 'Shadow Cleave', 'Shadow Twin', 'Coup de Grace'),
                         ('Fatal Opening', 'Perfect Ambush', 'Open Wound', 'Second Shadow', 'Cutthroat Tempo'),
                         ('Death Follows', 'Vanishing Act', 'Marked for Murder', 'Blood Price', 'Lingering Edge')]),
    # Elune's Guardian, three a slot (2026-12-24): Silver Wings, Elder Sentinel, Watchful Owl, Sun and Moon, Hunted by
    # Moonlight and Elune's Chosen retired (their hidden markers kept, never reused).
    (91745, ELUNE_ICON, [('Moonpiercer', 'Silver Wings', 'Lunar Flock', 'Elder Sentinel', 'Watchful Owl'),
                         ('Swift Judgment', 'Patient Vigil', 'Gathering Flight', 'Talons of Night', 'Sun and Moon'),
                         ('Lunar Wound', 'Guiding Wings', 'Twin Moons', 'Hunted by Moonlight', "Elune's Chosen")]),
    # The Splintered Crown's, three a slot since 2026-12-24 (runes.cpp's Layout): Shard Volley, Crystal Burst, Glacial
    # Spear, Splintering Ice, Permafrost and Shatter retired (their markers never worn).
    (91795, CROWN_ICON, [('Shard Volley', 'Frozen Echo', 'Crystal Burst', 'Splitting Bolt', 'Swift Formation'),
                         ('Glacial Spear', 'Splintering Ice', 'Permafrost', 'Deepening Frostbite', 'Shatter'),
                         ('Avalanche', 'Shatterpoint', 'Frozen Field', 'Refreeze', 'Cold Front')]),
    # The Duelist's rework: Grapeshot, Powder Keg, Deep Magazine and Hair Trigger took Gunslinger's, Flame Pistol's,
    # Loaded Powder's and Cut and Run's markers; Ricochet, Powder and Steel, Fourth Blast, Efficient Duelist, Riposte
    # Draw and Arcane Powder are retired (runes.cpp's Layout no longer reaches them).
    (91820, DUELIST_ICON, [('Heavy Caliber', 'Grapeshot', 'Scattershot', 'Powder Keg', 'Ricochet'),
                           ('Powder and Steel', 'Between the Eyes', 'Deep Magazine', 'Coup de Gr\u00e2ce',
                            'Fourth Blast'),
                           ('Quick Draw', 'Hair Trigger', 'Efficient Duelist', 'Riposte Draw', 'Arcane Powder')]),
    # Whitefang, three a slot since 2026-12-24 (its Catalog Layout): Predator's Fang, Cold Blood, Rime Trail, Winter's
    # Recovery, Lingering Frost and Feast of Winter retired (markers never worn).
    (91870, WHITEFANG_ICON, [('Predator\'s Fang', 'Killing Frost', 'Glacial Claws', 'Brittle Bones',
                              "Winter's Echo"),
                             ('Frozen Wound', 'Cold Blood', 'Stalking Chill', 'Pack Prey', 'Rime Trail'),
                             ('Glacial Burst', "Winter's Recovery", 'Lingering Frost', 'Feast of Winter',
                              'Cold Pursuit')]),
    (91895, URSOC_ICON, [('Crushing Champion', 'Packbreaker', 'Unbroken Champion', 'Heavy Paws', 'Ursine Quake'),
                         ('Rolling Guard', 'Earthen Hide', "Ursoc's Challenge", 'Rending Maul', 'Bark Mantle'),
                         ('Defiant Roar', 'Restoring Force', "Bear's Momentum", 'Hibernating Heart',
                          'Rooted Stance')]),
    (93000, COMMUNION_ICON, [('Sovereign Bond', 'Bloodbound Court', 'Long Veins', 'Crimson Tithe',
                              'Blood Chain'),
                             ('Crimson Feast', 'Arterial Echo', 'Shared Weakness', 'Overflowing Veins',
                              'Pulse Ward'),
                             ('Coagulated Throne', 'Rapid Recall', 'Blood for Blood', 'Bloodburst',
                              'Crimson Bulwark')]),
    (93025, WORLDWARDEN_ICON, [('Earthen Command', 'Flame Dominion', 'Winter Command', 'Rippling Commands',
                                'Echoing Totem'),
                               ('Deepstone Heart', 'Wide Communion', 'Striding Heart', 'Heartstone Ward',
                                'Worldguard Surge'),
                               ('Resonant Strikes', 'Molten Causeway', 'Stoneblood Lash', 'Totemic Surge',
                                'Emberline Ward')]),
    # The Sanctified Paragon laid out in three choices (2026-12-24), a tank and healer rune: Hallowed Footsteps,
    # Sanctified Condemnation, Radiant Pulse, Weight of the Unworthy, Dawnward and Paragon's Aegis retired (their
    # markers never worn again); Bulwark of the Paragon takes Bastion of Faith's marker (93060).
    (93050, PARAGON_ICON, [('Boundless Sanctity', 'Hallowed Footsteps', 'Seat of the Paragon', 'Rekindled Presence',
                            'Tithe of the Throng'),
                           ('Sanctified Condemnation', 'Merciful Ground', 'Shelter of the Paragon', 'Radiant Pulse',
                            "Paragon's Mercy"),
                           ('Bulwark of the Paragon', 'Weight of the Unworthy', 'Measured Devotion', 'Dawnward',
                            "Paragon's Aegis")]),
    (93100, COVENANT_ICON, [('Abyssal Plate', 'Nether Insulation', 'Hungry Covenant', 'Void Shell', 'Ablative Void'),
                            ('Deep Extraction', 'Siphoning Ward', 'Unfettered Drain', 'Deepening Drain',
                             'Hollow Hunger'),
                            ('Guardian Manifest', "Legion's Rebuke", 'Frequent Petition', 'Void Rebuke',
                             "Petitioner's Lash")]),
    # Three a slot (runes.cpp's Layout): Flowing Currents, Gathering Mists, Clinging Mist, Comforting Veil, Lingering
    # Mist and Enveloped Breath are retired.
    (93125, MIST_ICON, [('Flowing Currents', 'Drifting Mist', 'Gathering Mists', 'Clinging Mist', 'Rippling Mist'),
                        ('Comforting Veil', 'Vivacious Flow', 'Peaceful Focus', 'Surging Thread',
                         'Deepening Channel'),
                        ('Lingering Mist', 'Rolling Mist', 'Jade Shelter', 'Enveloped Breath',
                         'Earthen Cocoon')]),
    # The Wild Hunt's and the Hungering Rift's 15 markers keep their places; three a slot, each plays nine of them
    # (runes.cpp's Laid). Retired with their options: Pack Ravager, Ghostfang, Pack Leader, Pack Tactics, Fixed Prey,
    # Spirit Bond; Brood Maw, Rending Maw, Starving Maw, Fourth Mouth, Corrupt Anchor, Last Gasp.
    (93150, HUNT_ICON, [('Alpha Predator', 'Pack Ravager', 'Ghostfang', 'Pack Leader', 'Pack Tactics'),
                        ('Fixed Prey', 'Long Hunt', 'Scattering Volley', 'Volley Hunt', 'Call of the Pack'),
                        ('Final Pounce', 'Frenzied Farewell', 'Parting Howl', 'Return to Master', 'Spirit Bond')]),
    # Three a slot (runes.cpp's Layout): Still Waters took Split Tributary's marker, Wide Spring Brimming Current's;
    # Flowing Waters, Widening Waters, Bursting Spring, Undying Tide, Long Reach and Spillway Shield are retired.
    (93175, WELLSPRING_ICON, [('Flowing Waters', 'Lasting Spring', 'Widening Waters', 'Bursting Spring',
                                'Undying Tide'),
                               ('Deep Current', 'Still Waters', 'Concentrated Current', 'Overflow',
                                'Wide Spring'),
                               ('Tidal Shelter', 'Long Reach', 'Renewing Current', 'Ebb and Flow',
                                'Spillway Shield')]),
    (93200, THUNDER_ICON, [('Storm Reflexes', 'Bulwark Thunder', 'Rolling Front', 'Rumbling Heart',
                            'Eye of the Storm'),
                           ('Reverberating Impact', 'Focused Peal', 'Deafening Peal', 'Grounding Echo', 'Heavy Peal'),
                           ('Commanding Thunder', 'Sheltering Reverberation', 'Deafening Impact',
                            'Revenge of the Storm', 'Resounding Ward')]),
    # The Stormbound Conduit's, three a slot since 2026-12-24 (runes.cpp's Layout): Overload, Supercharge, Lightning
    # Rod, Storm Battery, Storm Lance and Aftershock retired (their markers never worn); Ball Lightning rides
    # Fulmination now (its marker kept); Grounded Current took Static Field's marker (2026-12-25).
    (93225, STORM_ICON, [('Ball Lightning', 'Overload', 'Forked Conduit', 'Supercharge', 'Maelstrom Conduit'),
                         ('Grounded Current', 'Reflux', 'Lightning Rod', 'Galvanize', 'Storm Battery'),
                         ('Storm Lance', 'Chain Fulmination', 'Aftershock', 'Overflow', 'Static Surge')]),
    # The Shattered Sun laid out in three choices (2026-12-24): Warm Dawn, Midsummer, Deep Dusk, Shattering Dusk,
    # Twilight Ward and Frostfire Eclipse retired (their markers never worn again).
    (93250, SUN_ICON, [('Kindling Dawn', 'Blazing Dawn', 'Wildfire Dawn', 'Warm Dawn', 'Midsummer'),
                       ('Deep Dusk', 'Howling Dusk', 'Shattering Dusk', 'Twilight Ward', 'Midwinter'),
                       ('Long Eclipse', 'Burning Ice', 'Total Eclipse', 'Orbiting Shards', 'Frostfire Eclipse')]),
    (93301, RIFT_ICON, [('Devouring Maw', 'Gaping Maw', 'Brood Maw', 'Rending Maw', 'Starving Maw'),
                        ('Lingering Rift', 'Open Wound', 'Fourth Mouth', 'Corrupt Anchor', 'Seeded Ground'),
                        ('Lingering Torment', 'Last Gasp', 'Endless Appetite', "Glutton's Echo", 'Collapsing Rift')]),
    # Howling North's, three a slot since 2026-12-24 (runes.cpp's Layout): Deep Winter new in Cold Recovery's marker
    # (93338); Winter's Reach, Rime Shards, Sharpened Wind, Frozen Ground, Rallying Gust and Icy Wound retired (their
    # markers never worn).
    (93326, NORTH_ICON, [('Glacial Edge', 'Rimeblade', "Winter's Reach", 'Eye of the Storm', 'Rime Shards'),
                         ('Sharpened Wind', 'Frozen Ground', "Winter's Return", 'Rallying Gust', 'Deepening Cold'),
                         ('Shattering Sentence', 'Icy Wound', 'Deep Winter', 'Relentless North', "Winter's Herald")]),
    # Trueshot, three a slot (2026-12-24): Rapid Reload, Overflowing Aim, Arcane Arrow, Splintering Arrow, Deadeye and
    # Steady Recovery retired (their hidden markers kept, never reused).
    (93361, TRUESHOT_ICON, [('Steady Hand', 'Focused Aim', 'Snap Shot', 'Rapid Reload', 'Overflowing Aim'),
                            ('Perfect Shot', 'Marked Weakness', 'Arcane Arrow', 'Splintering Arrow', 'Full Quiver'),
                            ('Deadeye', 'Executioner', 'Follow-Up Shot', 'Steady Recovery', 'Quick Recovery')]),
    # Three a slot (runes.cpp's Layout), healer only: Retribution, Sunfire, Dawnfire, Reaffirmation, Shared
    # Pilgrimage and Lasting Dawn are retired.
    (93275, DAWN_ICON, [('Mercy', 'Retribution', 'Communion', 'Aegis', 'Sunfire'),
                        ('Dawnwave', 'Sunburst', 'Sacred Ground', 'Dawnfire', 'Reaffirmation'),
                        ('Steadfast', 'Passing the Torch', 'Shared Pilgrimage', 'Lasting Dawn', 'Searing Vow')]),
    # The Stormreaver, three a slot since 2026-12-24 (its Catalog Layout); pure lightning since 2026-12-25: Crackling
    # Blade, Long Charge and Quickened Bolt in the markers of Eye of the Tempest, Echoing Strike and Molten Brand
    # (retired 2026-12-24, never worn since), Rolling Thunder in Tempo's, Chain Discharge in Violent Grounding's;
    # Magma Breaker, White-Hot, Hot Hand, Cinder Echo, Stormfront and Ride the Lightning retired (never reused).
    (93075, STORMREAVER_ICON, [('Thunderbomb', 'Static Strikes', 'Crackling Blade', 'Long Charge', 'Overcharge'),
                               ('Magma Breaker', 'Quickened Bolt', 'White-Hot', 'Hot Hand', 'Cinder Echo'),
                               ('Stormfront', 'Rolling Thunder', 'Ride the Lightning', 'Thunderhead',
                                'Chain Discharge')]),
    # Ember's Wrath's, three a slot since 2026-12-24 (runes.cpp's Layout): Wildfire Claws, Living Flame, Ember Rush,
    # Wildfire Swipe, Ashen Renewal and Cauterize retired (their markers never worn).
    (91845, EMBERS_ICON, [('Cinderclaw', 'Wildfire Claws', 'Living Flame', 'Kindled Claws', 'Flashpoint'),
                          ('Ember Rush', 'Smoldering Rake', 'Firestorm Pounce', 'Searing Rend', 'Wildfire Swipe'),
                          ('Ashen Renewal', 'Flame-Tipped Claws', 'Phoenix Scar', 'Cauterize', 'Burning Rake')]),
    # The Hollow Congregation's, three a slot since 2026-12-24 (runes.cpp's Layout): Fervor, Haunted Ground, Unison,
    # Dissonance, Procession and Martyrdom retired (their markers never worn).
    (91770, HOLLOW_ICON, [('Swelling Choir', 'Zealots', 'Fervor', 'Twin Shadows', 'Haunted Ground'),
                          ('Unison', 'Dissonance', 'Accusation', 'Litany', 'Procession'),
                          ('Last Word', 'Martyrdom', 'Rising Again', 'Unholy Detonation', 'Void Communion')]),
]
SPELLS += [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                hidden=True)
           for first, icon, modifiers in EXTENDED_MODIFIERS
           for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
# The Wild Hunt's Scattering Volley (93157): its marker also lets Multi-Shot (the Hunter's, its family flag) hit one
# more enemy (4).
SPELLMOD_JUMP_TARGETS, MULTI_SHOT_FLAG = 17, 0x1000
_volley = next(spell for spell in SPELLS if spell['id'] == 93157)
_volley['effects'] = {**_volley['effects'],
                      2: {**aura(AURA_ADD_FLAT_MODIFIER, 1, SPELLMOD_JUMP_TARGETS), 'Mask': MULTI_SHOT_FLAG}}
_volley['set'] = {**_volley['set'], 'SpellFamilyName': HUNTER_FAMILY}
# The Stormbound Conduit's Forked Conduit (93227): its marker also lets Chain Lightning (the Shaman's, its family
# flag) jump to 2 more enemies (runes.cpp's ModifierNeeds: Chain Lightning).
CHAIN_LIGHTNING_FLAG = 0x2
_forked = next(spell for spell in SPELLS if spell['id'] == 93227)
_forked['effects'] = {**_forked['effects'],
                      2: {**aura(AURA_ADD_FLAT_MODIFIER, 2, SPELLMOD_JUMP_TARGETS), 'Mask': CHAIN_LIGHTNING_FLAG}}
_forked['set'] = {**_forked['set'], 'SpellFamilyName': SHAMAN_FAMILY}
SPELLS += [
    # Astral Convergence (91615: Flame Eclipse's strike until the own-kit pass, then Starfall Shards'; retired with it
    # 2026-12-24).
    strike(91615, 'Starfall Shards', 'Spell_Nature_StarFall', ARCANE, VISUAL_STARFALL_STAR),
    # 91616-91618 (Frozen Eclipse's buff, Insect Renewal's haste, Astral Ward's absorb): retired by the rework.
    strike(91619, 'Lunar Aftershock', 'Spell_Arcane_StarFire', ARCANE, VISUAL_LUNAR_ECLIPSE),
    # Solar Scorch (the own-kit pass): its burn, and its tick (retired with it, 2026-12-24).
    dot(96200, 'Solar Scorch', 'Ability_Druid_EclipseOrange', NATURE, DURATION_6S, 'Nature damage every second.'),
    strike(96201, 'Solar Scorch', 'Ability_Druid_EclipseOrange', NATURE),
    # Phoenix Wake: Blazing Talon's burn (v4).
    dot(91635, 'Blazing Talon', 'Spell_Fire_Fire', FIRE, DURATION_6S, 'Fire damage every second.'),
    strike(91636, 'Blazing Talon', 'Spell_Fire_Fire', FIRE),
    # 91642-91643 (Phoenix Nest), 91257 (Nest Call): retired by v4.
    # 91637-91641 (Phoenix Eruption, Flamekeeper, Blazing Path, Hot Pursuit, Emberguard): retired by v3.
]
VISUAL_COMBUSTION = 7634                         # Combustion's own look
# Phoenix Wake's Rise of the Phoenix (Combustion's place: free, off the global cooldown, 2 min; the script does the
# rest). v3's Phoenix Strike (91250) and Phoenix Flight (91254) are retired: the server takes them off the Heroes.
RISE_OF_THE_PHOENIX = action(91255, 'Rise of the Phoenix', PHOENIX_ICON,
                             'Become the phoenix for 12 sec: your Kindling is full and never spent, Fire Blast '
                             'recharges 4 times as fast and every Pyroblast calls the Phoenix. As it ends, the Phoenix '
                             'Wake: each enemy takes 50% of the damage you dealt it.', 120000,
                             visual=VISUAL_COMBUSTION)
RISE_OF_THE_PHOENIX['set'] = {**RISE_OF_THE_PHOENIX['set'], 'SchoolMask': FIRE}
RISE_OF_THE_PHOENIX['tooltip'] = RISE_OF_THE_PHOENIX['description']
SPELL_CLASSES[91255] = 'MAGE'
SPELLS += [RISE_OF_THE_PHOENIX]
# v3's Phoenix Strike and Phoenix Flight: still defined, so the server can take them off the Heroes who had them and
# put Fire Blast and Fireball back on their bars; never taught again.
for _id, _name, _base in ((91250, 'Phoenix Strike', 'Fire Blast'), (91254, 'Phoenix Flight', 'Fireball')):
    _spell = action(_id, _name, PHOENIX_ICON, 'Retired: Phoenix Wake uses your own %s now.' % _base, 0)
    _spell['set'] = {**_spell['set'], 'SchoolMask': FIRE}
    _spell['tooltip'] = _spell['description']
    SPELL_CLASSES[_id] = 'MAGE'
    SPELLS.append(_spell)
# Arcane Mind's Mind Unbound (Evocation's place): free, on the global cooldown, 1 min; the script does the rest.
MIND_UNBOUND = action(91207, 'Mind Unbound', MIND_ICON,
                      'Restores all your mana. For 10 sec your Arcane spells cost no mana, Arcane Blast is instant, '
                      'echoes for 100% of its damage and hits enemies within 10 yards of its target for 50%, and '
                      'Pressure holds at 60%.', 60000, visual=EVOCATION_VISUAL)
MIND_UNBOUND['set'] = {**MIND_UNBOUND['set'], 'SchoolMask': ARCANE, 'StartRecoveryCategory': GCD_CATEGORY,
                       'StartRecoveryTime': 1500}
MIND_UNBOUND['tooltip'] = MIND_UNBOUND['description']
SPELL_CLASSES[91207] = 'MAGE'
SPELLS.append(MIND_UNBOUND)
# Astral Horizon's Place Star (its third rework's, retired by the fourth): still defined, so the server can take it
# off the Heroes who had it and put Arcane Barrage back on their bars; never taught again.
PLACE_STAR = action(91268, 'Place Star', HORIZON_ICON, 'Retired: Astral Horizon charges Arcane Barrage now.', 0,
                    target=TARGET_UNIT_TARGET_ENEMY, range_index=RANGE_40, visual=VISUAL_ARCANE_BARRAGE)
# Arcane Barrage's family flags: what changes Arcane Barrage changes it (Mind Unbound's free Arcane spells).
PLACE_STAR['set'] = {**PLACE_STAR['set'], 'ManaCost': 0, 'ManaCostPercentage': 18, 'SchoolMask': ARCANE,
                     'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1500,
                     'SpellFamilyName': MAGE_FAMILY, 'SpellFamilyFlags0': 0,
                     'SpellFamilyFlags1': ARCANE_BARRAGE_FLAG1, 'SpellFamilyFlags2': 0}
PLACE_STAR['tooltip'] = PLACE_STAR['description']
SPELL_CLASSES[91268] = 'MAGE'
SPELL_CLASSES[94947] = 'MAGE'
SPELLS.append(PLACE_STAR)
SPELLS += [
    # Astral Horizon (its fourth rework; 91660 and 91662-91666 retired).
    buff(91661, 'Astral Charge', HORIZON_ICON, 'Your next Arcane Barrage deals 25% more damage for each charge.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=5),
    # Its Arcane Power, taught to a Hero without the Mage's own (Arcane Power itself, as it is).
    {'id': 94947, 'copy': 12042, 'name': 'Arcane Power', 'icon': 'Spell_Nature_Lightning',
     'description': 'When activated, your spells deal 20% more damage while costing 20% more mana to cast. This '
                    'effect lasts 15 sec.',
     'tooltip': 'Spell damage increased by 20%. Mana cost increased by 20%.',
     'set': {'SpellFamilyName': MAGE_FAMILY}},
    # 91685-91690 (Arcane Mind's Mind Flow, Storm Conduit, Starfall Equation, Arcane Charge, Shocking Clarity):
    # retired by its third rework.
    # Guiding Light.
    # 91710 (Lingering Light's glow) and 96104 (Greater Farewell's buff): retired with their options by the three
    # choices.
    absorb(91711, 'Guiding Ward', 'Spell_Holy_PowerWordShield', DURATION_6S),
    # The Spectral Blade (91735-91740: Phantom Wound and its tick, Frost Phantom, Flame Phantom, Corrupted Blade and
    # its tick, retired by its own-kit rework).
    heal(91741, 'Blood Price', 'Spell_Shadow_LifeDrain02', 'The phantom restores you.'),   # retired with it
    family_mod(91742, 'Phantom Opening', BLADE_ICON, 'Your next combo point builder costs 10 less Energy.',
               DURATION_6S, ROGUE_FAMILY, BUILDER_FLAGS, AURA_ADD_FLAT_MODIFIER, SPELLMOD_COST, -10),
    family_mod(91743, 'Lingering Edge', 'Ability_Rogue_Eviscerate',
               'Your next Eviscerate deals 15% more damage, and so its phantom too.', DURATION_INFINITE, ROGUE_FAMILY,
               EVISCERATE_FLAG, AURA_ADD_PCT_MODIFIER, SPELLMOD_DAMAGE, 15),
    buff(91744, 'Cutthroat Tempo', 'Ability_Rogue_SliceDice',
         'Your next ability that gives a combo point gives 1 more.', DURATION_6S, {1: aura(AURA_DUMMY, 1, 0)}),
    # Elune's Guardian.
    harmful(91760, 'Moonlit Prey', 'Spell_Nature_Moonglow', 'Your Starfire on this target calls the owl back.',
            DURATION_8S, aura(AURA_DUMMY, 1, 0), ARCANE),
    strike(91761, "Owl's Return", 'Ability_Hunter_Pet_Owl', ARCANE, VISUAL_SOLAR_ECLIPSE),
    # 91762-91764: Frostfeather, Winter's Blessing's Moonfrost and Exposed Prey, retired.
    # The Hollow Congregation.
    ground(91785, 'Hollow Patch', 'Spell_Shadow_ShadowWordPain', 'GraveDiseasedPatch', DURATION_4S),
    strike(91786, 'Hollow Patch', 'Spell_Shadow_ShadowWordPain', SHADOW),
    strike(91787, 'Moonlit Congregation', 'Spell_Nature_StarFall', ARCANE, VISUAL_ARCANE_HIT),
    strike(91788, 'Devouring Command', 'Spell_Shadow_ShadowBolt', SHADOW, VISUAL_SHADOW_BOLT),
    # The Splintered Crown.
    harmful(91810, 'Frostbite', 'Spell_Frost_FrostArmor',
            'Your Frostbolt and Ice Lance deal 3.5% more to this target for each stack.',
            DURATION_6S, aura(AURA_DUMMY, 1, 0), FROST),
    harmful(91811, 'Frozen Field', 'Spell_Frost_FrostShock', 'Movement speed reduced by 50%.', DURATION_2S,
            aura(AURA_MOD_DECREASE_SPEED, -50, 0), FROST),
    # Swift Formation: Frostbolt 0.4 sec faster a stack (a stack every 3 Splinters, 5 at most; a family 3 modifier).
    buff(96100, 'Swift Formation', 'Spell_Frost_FrostBolt02', 'Frostbolt casts 0.4 sec faster for each application.',
         DURATION_INFINITE, {1: {**aura(AURA_ADD_FLAT_MODIFIER, -400, SPELLMOD_CASTING_TIME), 'Mask': FROSTBOLT_FLAG}},
         stacks=5),
    # 96101 (Shatter's freeze): retired with its option (2026-12-24), kept defined.
    harmful(96101, 'Shatter', 'Spell_Frost_FrostNova', 'Frozen in place.', DURATION_2S, aura(AURA_MOD_ROOT, 0, 0),
            FROST),
    # The Duelist: Powder Keg's burst (the powder's blast before the rework) and Grapeshot's hits (Ricochet's
    # before; Storm Pistol's until the own-kit pass); the Rounds in the Chamber (97050, a stack each: 25 with Deep
    # Magazine). 91835, 91836, 91839 and 91841-91844 (Loaded Steel, Loaded Powder, Coup de Grace's slash, Cut and
    # Run, Riposte Draw, Arcane Powder, Dead Aim) retired with the rework; 91840 (Frozen Powder's strike) by the
    # own-kit pass.
    strike(91837, 'Powder Keg', 'Spell_Fire_Fireball', FIRE, VISUAL_FIRE_BLAST),
    strike(91838, 'Grapeshot', 'INV_Weapon_Rifle_01', FIRE, VISUAL_EXPLOSIVE_SHOT),
    buff(97050, 'Rounds in the Chamber', 'INV_Weapon_Rifle_01',
         'Broadside fires a cannonball for each Round.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=25),
    # Ember's Wrath.
    strike(91860, 'Searing Wound', 'Spell_Fire_Incinerate', FIRE, VISUAL_SCORCH),
    # 91861 and 91862: Frozen Embers and Phoenix Claws, retired.
    strike(91863, 'Phoenix Scar', 'Spell_Fire_SelfDestruct', FIRE, VISUAL_SCORCH),
    # 91864 (Cauterize's heal): retired with its option (2026-12-24), kept defined.
    heal(91864, 'Cauterize', 'Spell_Fire_Incinerate', 'The wound cauterizes yours.'),
    buff(91865, 'Burning Rake', 'Ability_Druid_Disembowel', 'Your next Blazing Strike deals 85% more damage.',
         DURATION_6S, {1: aura(AURA_DUMMY, 1, 0)}),
    # Whitefang.
    strike(91885, 'Brittle Bones', 'Spell_DeathKnight_FrostFever', FROST, VISUAL_ICE_LANCE),
    strike(91886, "Winter's Echo", 'Spell_Frost_FrostBlast', FROST, VISUAL_ICE_LANCE),
    # 91887 (Lingering Frost), 91889 (Feast of Winter's heal): retired, kept defined, never cast
    family_mod(91887, 'Lingering Frost', 'Spell_Frost_ArcticWinds', 'Your next Shred deals 30% more damage.',
               DURATION_10S, DRUID_FAMILY, SHRED_FLAG, AURA_ADD_PCT_MODIFIER, SPELLMOD_DAMAGE, 30),
    family_mod(91888, 'Cold Pursuit', 'Spell_Frost_ChillingBlast', 'Your next Shred or Mangle costs 5 less Energy.',
               DURATION_6S, DRUID_FAMILY, (SHRED_FLAG, MANGLE_CAT_FLAG1, 0), AURA_ADD_FLAT_MODIFIER, SPELLMOD_COST,
               -5),
    heal(91889, 'Feast of Winter', 'Spell_Frost_FrostBlast', 'The hunt mends you.'),
    # Ursoc's Champion.
    harmful(91910, "Ursoc's Mark", 'Ability_Druid_Mangle2',
            "Deals the druid 5% less damage; the druid's Maul here strikes those near it too.",
            DURATION_6S, aura(AURA_DUMMY, 1, 0), PHYSICAL),
    # 91911-91912 (Rending Maul), 91914 and 96202 (Ursine Quake) and 91915 (Bear's Momentum): retired with their
    # options (three choices a slot); still defined, nothing casts them.
    dot(91911, 'Rending Maul', 'Ability_Druid_Maul', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(91912, 'Rending Maul', 'Ability_Druid_Maul', PHYSICAL),
    # 91913 (Earthen Fury, Earth Shock's) and 91919 (the impact's Nature half): retired by the own-kit pass.
    strike(91914, 'Ursine Quake', 'Spell_Nature_ThunderClap', PHYSICAL, VISUAL_THUNDER_HIT),
    family_mod(91915, "Bear's Momentum", URSOC_ICON, 'Your next Maul deals 20% more damage.', DURATION_6S,
               DRUID_FAMILY, MAUL_FLAG, AURA_ADD_PCT_MODIFIER, SPELLMOD_DAMAGE, 20),
    heal(91916, "Ursoc's Mend", URSOC_ICON, 'The impact mends you.'),
    # 91917: Rooted Stance (Shielding Roots' absorb before the own-kit pass); held on by the script.
    buff(91917, 'Rooted Stance', 'Spell_Nature_StoneClawTotem', 'Damage taken reduced by 7%.', DURATION_INFINITE,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -7, ALL_SCHOOLS)}),
    # 91918 (Ursoc's Challenge's -15% damage done) went: the mark's own cut is the script's.
    # Ursine Quake's slow, Hibernating Heart's heal over time (the own-kit pass).
    harmful(96202, 'Ursine Quake', 'Spell_Nature_ThunderClap', 'Movement speed reduced by 30%.', DURATION_2S,
            aura(AURA_MOD_DECREASE_SPEED, -30, 0), PHYSICAL),
    periodic_heal(96203, 'Hibernating Heart', URSOC_ICON, 'The guard\'s strength flows back.', DURATION_6S),
    # Red Communion (Bloodburst and Crimson Bulwark: the own-kit pass).
    strike(93015, 'Crimson Tithe', 'Spell_DeathKnight_BloodBoil', SHADOW, VISUAL_SHADOW_BOLT_HIT),
    absorb(93016, 'Overflowing Veins', 'Spell_DeathKnight_DeathStrike', DURATION_6S),
    absorb(93017, 'Pulse Ward', 'Spell_Deathknight_BloodPresence', DURATION_4S),
    strike(96207, 'Bloodburst', COMMUNION_ICON, SHADOW, VISUAL_SHADOW_BOLT_HIT),
    harmful(96208, 'Crimson Bulwark', 'Spell_Deathknight_BloodPresence', 'Damage dealt to the warden reduced by 8%.',
            DURATION_6S, aura(AURA_DUMMY, 1, 0), SHADOW),
    # The Primal Worldwarden (93042, Runic Renewal, retired).
    absorb(93040, 'Emberline Ward', 'Ability_Shaman_LavaLash', DURATION_4S),
    absorb(93041, 'Heartstone Ward', 'Spell_Nature_StoneClawTotem', DURATION_4S),
    # The Sanctified Paragon.
    strike(93065, 'Sanctified Burst', 'Spell_Holy_RighteousFury', HOLY, VISUAL_HOLY_SHOCK),
    # 93066-93068 retired with their options (three choices): never cast again.
    heal(93066, "Paragon's Mercy", 'Spell_Holy_SearingLight', 'The aura mends you.'),
    absorb(93067, 'Dawnward', 'Spell_Holy_PowerWordShield', DURATION_4S),
    absorb(93068, "Paragon's Aegis", 'Ability_Paladin_ShieldofVengeance', DURATION_4S),
    # The Stormreaver (its redesign: 93091, the ability it teaches, below; 93093, Magma Breaker, retired with Lava
    # Lash's half on 2026-12-25, as 93090 and 93094: kept defined, never cast).
    buff(93090, 'Molten Charge', 'Ability_Warlock_MoltenCore', 'Your next Lava Lash deals 40% more damage.',
         DURATION_8S, {1: aura(AURA_DUMMY, 1, 0)}),
    strike(93092, 'Thunderbomb', THUNDERBOMB_ICON, NATURE, VISUAL_THUNDER_BURST, modifiers=True),
    strike(93094, 'Magma Breaker', 'Spell_Shaman_LavaFlow', FIRE, VISUAL_FIRE_BLAST, modifiers=True),
    family_mod(93095, 'Stormbringer', 'Ability_Shaman_Stormstrike', 'Stormstrike is ready, and your next one is free.',
               DURATION_10S, SHAMAN_FAMILY, (0, 0x10, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_COST, -100),
    # Rolling Thunder's chain (Tempo's buff, reworked 2026-12-25): the damage is the script's.
    buff(93096, 'Rolling Thunder', 'Spell_Nature_UnleashedRage',
         'Your Discharges at the same enemy deal 10% more a stack.', DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)},
         stacks=8),
    # Crackling Blade's strike (Cinder Echo's, retired, before).
    strike(93097, 'Crackling Blade', 'Spell_Nature_LightningOverload', NATURE, VISUAL_THUNDER_HIT),
    {**look(93098, 'Thunderbomb', THUNDERBOMB_ICON, 0, TARGET_UNIT_TARGET_ANY), 'visual': 'ThunderbombBurst'},
    # Quickened Bolt: the next Lightning Bolt instant (its 50% more and its Discharge: the script's).
    family_mod(93099, 'Quickened Bolt', 'Spell_Nature_Lightning',
               'Your next Lightning Bolt is instant and deals 50% more.',
               DURATION_10S, SHAMAN_FAMILY, (0x1, 0, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -100),
    buff(96204, 'Charged', 'Spell_Nature_LightningShield',
         'Your melee hits discharge lightning at their target, once a second.', DURATION_10S,
         {1: aura(AURA_DUMMY, 1, 0)}),
    buff(96205, 'Thunderhead', 'Spell_Nature_StormReach',
         'At 3, your next Stormstrike blasts every enemy within 8 yards.', DURATION_30S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=3),
    strike(96206, 'Thunderhead', 'Spell_Nature_StormReach', NATURE, VISUAL_THUNDER_BURST),
    # The Black Covenant (93116 and 93117, Earthen Pact and Frostbound Siphon, retired; Covenant Scar and Ablative
    # Void: the own-kit pass).
    absorb(93115, 'Void Shell', 'Spell_Shadow_SummonVoidWalker', DURATION_6S),
    absorb(93118, "Petitioner's Lash", 'Spell_Shadow_AntiShadow', DURATION_4S),
    harmful(96209, 'Covenant Scar', LASH_ICON, 'Damage dealt to the warlock reduced by 6%.', DURATION_8S,
            aura(AURA_DUMMY, 1, 0), SHADOW),
    buff(96210, 'Ablative Void', COVENANT_ICON, 'Armor increased by 50 a stack.', DURATION_10S,
         {1: aura(AURA_MOD_RESISTANCE, 50, 1)}, stacks=10),
    harmful(93119, 'Hollowed', SIPHON_ICON, 'Damage dealt to the warlock reduced.', DURATION_15S,
            aura(AURA_DUMMY, 1, 0), SHADOW),
    # The Wandering Mist.
    heal(93140, 'Rippling Mist', 'Spell_Nature_HealingWaveGreater', 'The mist ripples outward.'),
    heal(93141, 'Holy Thread', 'Spell_Holy_HolyBolt', 'A thread of holy light.'),
    absorb(93142, 'Earthen Cocoon', 'Spell_Nature_SkinofEarth', DURATION_4S),
    # 93143 (Lingering Mist): retired with its option by the three choices.
    # The Wild Hunt (93165: Frostfang's strike, retired by its own-kit rework; 93166-93167, Spirit Bond's buff and
    # heal, retired with it: three choices a slot).
    # The Wellspring.
    {**shown(93190, 'Wellspring', 'Spell_Nature_HealingWaveGreater',
             "Your caster's heals here fill a Wellspring. Below 40% health it bursts onto you; their Chain Heal here "
             "pours it onto the group. The count: how full it is, in percent.", DURATION_20S),
     'set': {**SHOWN, 'DurationIndex': DURATION_20S, 'StackAmount': 100}},
    # 93191-93193 (Flowing Waters, Widening Waters, Bursting Spring) and 93195 (Spillway Shield): retired with their
    # options by the three choices.
    family_mod(93194, 'Ebb and Flow', 'Spell_Nature_HealingWaveLesser', 'Your next Chain Heal casts 50% faster.',
               DURATION_6S, SHAMAN_FAMILY, (0x100, 0, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -50),
    # Echoing Thunder.
    ground(93215, 'Thunderfield', 'Spell_Nature_ThunderClap', 'Thunderfield', DURATION_10S),
    # 93216 (Thunder Burst) and 93217 (Stormheart's strike) went with the echo. 93218-93221 (Grounding Echo and Heavy
    # Peal): retired with their options (three choices a slot); still defined, nothing casts them.
    dot(93218, 'Grounding Echo', 'Spell_Nature_EarthShock', NATURE, DURATION_6S, 'Nature damage every second.'),
    strike(93219, 'Grounding Echo', 'Spell_Nature_EarthShock', NATURE),
    strike(93220, 'Heavy Peal', 'Spell_Nature_ThunderClap', NATURE, VISUAL_THUNDER_HIT),
    harmful(93221, 'Heavy Peal', 'Spell_Nature_ThunderClap', 'Movement speed reduced by 25%.', DURATION_3S,
            aura(AURA_MOD_DECREASE_SPEED, -25, 0), NATURE),
    # 93222 (Tidal Shield's absorb) went with the echo: Tidal Shield charges Thunder.
    # The Stormbound Conduit (its second redesign: 93241 and 93244, the abilities it taught, below; retired on
    # 2026-12-24, as Storm Lance's lance 93245: Ball Lightning's orb (93243) rides Fulmination now).
    strike(93240, 'Fulmination', 'Spell_Nature_EarthShock', NATURE, VISUAL_SKY_STRIKE, modifiers=True),
    # 93242 (the orb's zap): retired on 2026-12-25 (the orbs only burst), kept defined, never cast.
    strike(93242, 'Ball Lightning Zap', 'Spell_Nature_StormReach', NATURE, VISUAL_THUNDER_HIT, modifiers=True),
    strike(93243, 'Ball Lightning', 'Spell_Nature_StormReach', NATURE, VISUAL_THUNDER_BURST, modifiers=True),
    strike(93245, 'Storm Lance', 'Ability_ThunderBolt', NATURE, VISUAL_SKY_STRIKE, modifiers=True),
    family_mod(93246, 'Full Charge', 'Spell_Nature_LightningShield',
               'Your next Earth Shock is free, and its Fulmination deals 50% more.',
               DURATION_30S, SHAMAN_FAMILY, (0x100000, 0, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_COST, -100),
    family_mod(93247, 'Static Surge', 'Spell_Shaman_StaticShock', 'Your next Lightning Bolt is instant.',
               DURATION_10S, SHAMAN_FAMILY, (0x1, 0, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -100),
    # runes.cpp's GALVANIZE_PCT.
    buff(93248, 'Galvanize', 'Spell_Nature_LightningOverload', 'Nature damage done increased by 4% a stack.',
         DURATION_INFINITE, {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 4, NATURE)}, stacks=9),
    # 93249: Thunderstorm Release's slow, retired by the rework; its new spells, 95460 on (the block was full):
    # Lightning Rod's mark, Aftershock's damage over time and its tick (all three retired with their options on
    # 2026-12-24, kept defined).
    harmful(95460, 'Lightning Rod', 'Spell_Nature_Lightning',
            'Lightning Bolts at this target add 1 more charge to their caster\'s Lightning Shield.', DURATION_6S,
            aura(AURA_DUMMY, 1, 0), NATURE),
    dot(95461, 'Aftershock', 'Spell_Nature_EarthShock', NATURE, DURATION_6S, 'Nature damage every second.'),
    strike(95462, 'Aftershock', 'Spell_Nature_EarthShock', NATURE, modifiers=True),
    # The Shattered Sun (its third rework): the sun's turns, then its options' spells.
    quickening(90951, 'Dawn', 'Spell_Fire_Fireball02',
               'Dawn: your Fire spells deal 25% more and Fireball casts 20% faster. Fireball and Fire Blast sear.',
               DURATION_10S, FIREBALL_FLAG, 20),
    quickening(90958, 'Dusk', 'Spell_Frost_FrostBolt02',
               'Dusk: your Frost spells deal 25% more and Frostbolt casts 20% faster. Frostbolt and Ice Lance call '
               'Moonfrost.', DURATION_10S, FROSTBOLT_FLAG, 20),
    shown(93265, 'Eclipse', SUN_ICON, 'The first Fire or Frost spell you cast shatters the sun.', DURATION_5S),
    strike(93266, 'Moonfrost', 'Spell_Frost_FrostBolt02', FROST, VISUAL_ICE_LANCE),
    strike(93267, 'Burning Ice', 'Spell_Fire_Incinerate', FROSTFIRE),
    strike(93268, 'Orbiting Shard', 'Spell_Frost_IceShard', FROST, VISUAL_ICE_LANCE),
    quickening(93269, 'Blazing Dawn', 'Spell_Fire_SelfDestruct', 'Your next Fireball is instant.',
               DURATION_10S, FIREBALL_FLAG, 100, charges=1),
    absorb(93270, 'Twilight Ward', 'Spell_Frost_FrostArmor', DURATION_8S),     # retired (three choices)
    buff(93271, 'Kindling', 'Spell_Fire_Fireball02', 'Your Fireball deals 6% more for each application.',
         DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=5),
    heal(93272, 'Warm Dawn', 'Spell_Fire_SoulBurn', 'The dawn mends you.'),     # retired (three choices)
    buff(93273, 'Orbiting Shards', 'Spell_Frost_IceShard',
         'Your next Fireball, Fire Blast, Frostbolt, Ice Lance or Frostfire Bolt sends a shard at its target.',
         DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=3),
    # The Dawnbound Crusader.
    harmful(93290, 'Dawn Mark', 'Spell_Holy_SearingLight', 'Marked by the dawn.', DURATION_10S,
            aura(AURA_DUMMY, 1, 0), HOLY),
    strike(93291, "Crusader's Flame", 'Spell_Fire_FlameShock', FIRE, VISUAL_FIRE_BLAST),   # retired
    # 96004 (Sunfire) and 93292 (Dawnfire): retired with their options by the three choices.
    {**shown(93293, 'Dawn Afterimage', 'Spell_Holy_SearingLight', 'Your next Dawn Echo goes off again.',
             DURATION_6S, key='DawnAfterimage'), 'set': {**SHOWN, 'DurationIndex': DURATION_6S}},
    # The Hungering Rift.
    buff(93300, 'Rune of the Hungering Rift', RIFT_ICON,
         'Shadow Bolt on your Corruption target, or your Seed of Corruption exploding, opens a Hungering Rift (3 at '
         'most). Every 2 sec each Rift lashes its enemy, and your other Corruption targets near it, for Shadow '
         'damage.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(93316, 'Hungering Rift', RIFT_ICON,
            'A rift hungers here, lashing this enemy and its caster\'s Corruption targets near it.', DURATION_6S,
            aura(AURA_DUMMY, 1, 0), SHADOW),
    strike(93317, 'Rift Lash', RIFT_ICON, SHADOW),
    dot(93318, 'Lingering Torment', 'Spell_Shadow_ShadowWordPain', SHADOW, DURATION_6S, 'Shadow damage every second.'),
    strike(93319, 'Lingering Torment', 'Spell_Shadow_ShadowWordPain', SHADOW),
    # 93320-93321 (Last Gasp's eruption, Rending Maw's strike): retired with them (three choices a slot).
    strike(93322, "Glutton's Echo", 'Spell_Shadow_ShadowWordPain', SHADOW),
    # 93323: Siphon Conduit's heal, retired by the rework.
    strike(93324, 'Collapsing Rift', RIFT_ICON, SHADOW),
    # Howling North.
    buff(93325, 'Rune of Howling North', NORTH_ICON,
         'Howling Blast marks every enemy it hits with Northwind and gives back a rune; a gale hits them every second. '
         'Howling Blast, Frost Strike and Icy Touch build Gale Force; Obliterate on a marked enemy spends it all on '
         'the Howling Storm.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(93341, 'Northwind', NORTH_ICON, 'The Northwind gale shreds this enemy every second.', DURATION_18S,
            aura(AURA_DUMMY, 1, 0), FROST),
    strike(93342, 'Rimeblade', 'Spell_Frost_FrostBolt02', FROST),
    strike(93343, 'Howling North', 'Spell_DeathKnight_EmpowerRuneBlade2', FROST),
    {**{key: value for key, value in ground(93344, 'Northern Field', NORTH_ICON, None, DURATION_6S).items()
        if key != 'visual'}},
    strike(93345, 'Northern Field', NORTH_ICON, FROST),
    # 93346-93347, 93351-93352 and 96300 (Frozen Ground's slow, Rime Shards, Icy Wound, Rallying Gust): retired with
    # their options (2026-12-24), kept defined.
    harmful(93346, 'Frozen Ground', 'Spell_Frost_ChillingBlast', 'Movement speed reduced by 25%.', DURATION_3S,
            aura(AURA_MOD_DECREASE_SPEED, -25, 0), FROST),
    strike(93347, 'Rime Shards', 'Spell_Frost_IceShard', FROST),
    # 93348: Horn of the North's gust, retired by the own-kit rework.
    strike(93349, 'Howling Storm', 'Spell_Frost_IceStorm', FROST),
    strike(93350, 'Northwind Gale', 'Spell_Frost_ArcticWinds', FROST),
    dot(93351, 'Icy Wound', 'Spell_Frost_FrostArmor', FROST, DURATION_6S, 'Frost damage every second.'),
    strike(93352, 'Icy Wound', 'Spell_Frost_FrostArmor', FROST),
    {**buff(93353, "Winter's Herald", 'Spell_Frost_ArcticWinds',
            'The Northwind gale howls 200% harder. Your next Howling Blast, Icy Touch or Frost Strike whips it to '
            'full Gale Force.',
            DURATION_8S, {1: aura(AURA_DUMMY, 1, 0)}), 'set': {**SHOWN, 'DurationIndex': DURATION_8S}},
    buff(93354, 'Gale Force', 'Spell_Frost_ArcticWinds',
         'The Northwind gale howls 8% harder for each stack. Obliterate on a marked enemy spends them all on the '
         'Howling Storm.', DURATION_20S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=8),   # 5, Deep Winter's 8
    strike(93355, 'Shattering Sentence', 'Spell_Frost_FrostShock', FROST),
    family_mod(96300, 'Rallying Gust', 'Spell_Frost_ArcticWinds', 'Your next Frost Strike costs no runic power.',
               DURATION_10S, 15, (0, 0x4, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_COST, -100),  # the Death Knight's
    # Trueshot.
    buff(93360, 'Rune of Trueshot', TRUESHOT_ICON,
         'Steady Shot and Arcane Shot build Aim, which empowers your next Aimed Shot. Arcane Shot loads 3 arrows, a '
         'critical Steady Shot 2, and each Aimed Shot an empowered one. Trueshot replaces Rapid Fire and looses '
         'every loaded arrow at your target in a quick volley and leaves Exposed Target on it.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(93378, 'Exposed Target', 'Ability_Hunter_SniperShot',
            'Your next Arcane Shot here deals more damage and loads an arrow more.', DURATION_6S,
            aura(AURA_DUMMY, 1, 0),
            PHYSICAL),
    strike(93379, 'Trueshot', TRUESHOT_ICON, PHYSICAL),
    strike(93380, 'Charged Payload', 'Ability_TheBlackArrow', ARCANE),
    # Splintering Arrow (93381, once Venom Arrow): a share of an arrow that already rolled its crit (never again);
    # retired with its option (2026-12-24).
    {**(_splinter := strike(93381, 'Splintering Arrow', 'Ability_Hunter_Quickshot', PHYSICAL)),
     'set': {**_splinter['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}},
    # The shot itself (93382, once Concussive Pierce): Arcane Shot's copy, a ranged attack (the Hero's ranged crit,
    # armor applies; its amount the script's), Aimed Shot's arrow. It is Aimed Shot (its family), so the Hero's
    # talents for Aimed Shot raise it (Barrage, Improved Barrage, Marked for Death, Piercing Shots...), and their
    # damage bonuses as the core applies them.
    {'id': 93382, 'copy': ARCANE_SHOT_SPELL, 'name': 'Trueshot', 'icon': TRUESHOT_ICON, 'description': '',
     'tooltip': '',
     'set': {**FREE, **AIMED_SHOT_FAMILY, 'SchoolMask': PHYSICAL, 'SpellVisual': AIMED_SHOT_VISUAL,
             'RangeIndex': RANGE_VISION, 'DurationIndex': 0, 'ProcFlags': 0, 'AttributesEx3': 0,
             'AttributesEx4': SPELL_ATTR4_NO_PARTIAL_IMMUNITY | SPELL_ATTR4_CANNOT_BE_RESISTED},
     'effects': {1: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                     'ChainTarget': 0, 'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
     'clear': [2, 3]},
    # Aim (93383, once Hunter's Mobility): Steady Shot's and Arcane Shot's, spent by Trueshot.
    buff(93383, 'Aim', 'Ability_Hunter_FocusedAim',
         'Your next Aimed Shot deals more damage for each Aim, and loads a stronger arrow.', DURATION_20S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=8),
    # Trueshot v2: the loaded arrows (95464), on the Hero until Trueshot looses them.
    buff(95464, 'Loaded Arrows', 'Ability_Hunter_SniperShot',
         'Arrows loaded by Arcane Shot, Steady Shot and Aimed Shot. Trueshot looses them all.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=7),
    # Steady Recovery (93384) and Deadeye (93385): retired with their options (2026-12-24).
    {**family_mod(93384, 'Steady Recovery', 'Ability_Hunter_SteadyShot', 'Your next 2 Steady Shots cast 50% faster.',
                  DURATION_15S, HUNTER_FAMILY, (0, 0x1, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -50)},
    # Deadeye (93385, once Mending Aim's heal): the shot's crit chance, on the Hero for its cast only.
    buff(93385, 'Deadeye', TRUESHOT_ICON, '', DURATION_3S,
         {1: aura(AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL, 1, PHYSICAL)}, hidden=True),
]
# The Shattered Sun's Sear and Moonfrost: a share of a hit that already rolled its crit, so they never crit again.
for _spell in SPELLS:
    if _spell['id'] in (90955, 93266):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
next(spell for spell in SPELLS if spell['id'] == 93384)['set']['ProcCharges'] = 2
# Frostbite stacks (the Splintered Crown's Deepening Frostbite: up to 5).
next(spell for spell in SPELLS if spell['id'] == 91810)['set']['StackAmount'] = 5
# Swift Formation is a mage's modifier (the engine makes the client honour it); Shatter's freeze shows Freeze's ice
# (8058) and is a root (mechanic 7).
next(spell for spell in SPELLS if spell['id'] == 96100)['set']['SpellFamilyName'] = MAGE_FAMILY
next(spell for spell in SPELLS if spell['id'] == 96101)['set'].update({'SpellVisual': 8058, 'SpellMechanic': 7})
# Trueshot in Aimed Shot's place: Steady Shot's windup (1.5 sec, hasted as Steady Shot is; 2.5 with Steady Aim),
# Aimed Shot's cooldown, cost and family (its talents' cost and cooldown cuts); released, the script looses the
# rune's shot (93382).
for _id, _cast, _text in ((93376, CAST_1_5S, '1.5 sec'), (93377, 19, '2.5 sec')):
    SPELLS.append({'id': _id, 'copy': STEADY_SHOT, 'name': 'Trueshot', 'icon': TRUESHOT_ICON,
                   'description': 'Wind up for ' + _text + ', standing still, and loose a shot for 100% of your '
                                  'ranged weapon damage plus 70% of your ranged attack power, plus '
                                  + ('45' if _id == 93377 else '25') + '% of it for each Aim you spend, piercing '
                                  'every enemy behind its target.', 'tooltip': '',
                   'set': {**AIMED_SHOT_FAMILY, 'CastingTimeIndex': _cast, 'RecoveryTime': 10000, 'ManaCost': 0,
                           'ManaCostPercentage': 8, 'SpellVisual': 0, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0},
                   'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                                   'RealPointsPerLevel': 0.0, 'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
                   'clear': [2, 3]})
SPELL_CLASSES.update({93376: 'HUNTER', 93377: 'HUNTER'})
# Trueshot v2 (95463) in Rapid Fire's place: instant, 20 sec, Steady Shot's copy with no family flags (no talent of
# Steady Shot's touches it); the script looses the loaded arrows (93382 each). 93376-93377 (v1's windups in Aimed
# Shot's place) stay defined only so the server can take them back.
SPELLS.append({'id': 95463, 'copy': STEADY_SHOT, 'name': 'Trueshot', 'icon': TRUESHOT_ICON,
               'description': 'Loose every arrow your Aimed Shots loaded at the target in a quick volley. Each '
                              'arrow deals 50% of your ranged weapon damage plus 35% of your ranged attack power, '
                              'more for the Aim its Aimed Shot spent. With no arrow loaded, fires one.',
               'tooltip': '',
               'set': {'SpellFamilyName': HUNTER_FAMILY, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0,
                       'SpellFamilyFlags2': 0, 'CastingTimeIndex': 1, 'RecoveryTime': 20000, 'ManaCost': 0,
                       'ManaCostPercentage': 5, 'SpellVisual': 0, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0},
               'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                               'RealPointsPerLevel': 0.0, 'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
               'clear': [2, 3]})
SPELL_CLASSES[95463] = 'HUNTER'
# ---- The Rune of the Coiled Serpent (94870 on; runes.cpp's Coiled Serpent section) --------------------------------
# Its modifier markers (94871 + slot x 5 + choice), the Venom it builds, the bite Chimera Shot sets loose, Paralytic
# Fang's weakness and Spitting Cobra's spit (94888, 94890: retired with them), Festering Bite's burn (94889, once
# Scorpid Venom's stand-in sting). Three a slot (2026-12-24): Twin Fangs (its marker let Serpent Sting's ticks crit;
# a plain marker now), Lingering Toxin, Venom Splash, Spitting Cobra, Paralytic Fang and Shed Skin retired (their
# hidden markers kept, never reused); Potent Venom took Venom Surge's marker (94884).
COILED_ICON = 'Ability_Rune_CoiledSerpent'
COILED_MODIFIERS = [('Deep Coil', 'Lingering Venom', 'Twin Fangs', 'Lingering Toxin', 'Venom Splash'),
                    ('Gaping Fang', 'Spitting Cobra', 'Paralytic Fang', 'Rearming Fang', 'Festering Bite'),
                    ("Serpent's Patience", 'Shed Skin', 'Coiled Strike', 'Potent Venom', 'Black Venom')]
VISUAL_VIPER_STING, VISUAL_CHIMERA_SERPENT = 3181, 11725
COILED_SPELLS = [buff(94871 + slot * 5 + choice, name, COILED_ICON, '', DURATION_INFINITE,
                      {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                 for slot, names in enumerate(COILED_MODIFIERS) for choice, name in enumerate(names)]
COILED_SPELLS += [
    {**buff(94870, 'Rune of the Coiled Serpent', COILED_ICON,
            'Each Steady Shot that hits casts your Serpent Sting on its target. Your Serpent Sting ticks, and your '
            'Arcane Shots and Steady Shots on a stung enemy, build Venom on it, up to 10. Each Venom makes your '
            'Nature damage to that enemy 2% stronger. Chimera Shot bites with the Venom for extra Nature damage and '
            'spends all but 2; below 20% health it bites 25% harder and spends none.',
            DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)})},
    {**harmful(94886, 'Venom', 'Ability_Hunter_Quickshot',
               "Taking 2% more Nature damage from the Hunter for each Venom.", DURATION_INFINITE,
               aura(AURA_DUMMY, 1, 0), NATURE)},
    strike(94887, 'Venom Bite', 'Ability_Hunter_ChimeraShot2', NATURE, VISUAL_CHIMERA_SERPENT),
    harmful(94888, 'Paralytic Fang', 'Spell_Nature_SlowPoison', 'Damage dealt reduced by 10%.', DURATION_6S,
            aura(AURA_MOD_DAMAGE_PERCENT_DONE, -10, ALL_SCHOOLS), NATURE),
    harmful(94889, 'Festering Bite', 'Ability_Hunter_CriticalShot', 'Nature damage every second.', DURATION_6S,
            {**aura(AURA_PERIODIC_DAMAGE, 0, 0), 'Amplitude': 1000}, NATURE),
    strike(94890, 'Spitting Cobra', 'Ability_PoisonSting', NATURE),
]
for _spell in COILED_SPELLS:
    if _spell['id'] == 94870:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _spell['id'] == 94886:                       # Venom: up to 15 (Deep Coil), Viper Sting's look
        _spell['set'] = {**_spell['set'], 'StackAmount': 15, 'SpellVisual': VISUAL_VIPER_STING}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += COILED_SPELLS
SPELL_CLASSES[90891] = 'PALADIN'                    # Dawn Vow: Beacon of Light's place, the Paladin's tab
# The Stormreaver's and the Stormbound Conduit's abilities in their bases' places (Thunderbomb, Magma Breaker; Ball
# Lightning, Storm Lance, the Conduit's retired on 2026-12-24 and kept defined): each its base's copy, cost,
# cooldown and Shaman family (so the Hero's talents and the runes' own modifiers, Stormbringer, Full Charge, Static
# Surge, touch it), its effect a dummy the script does.
STORMSTRIKE_SPELL, LAVA_LASH_SPELL, EARTH_SHOCK_SPELL = 17364, 60103, 8042
for _id, _copy, _name, _icon, _text, _flags, _set, _target in (
        (93091, STORMSTRIKE_SPELL, 'Thunderbomb', THUNDERBOMB_ICON,
         'Hurl a bomb of lightning at an enemy up to 20 yards away. After 1 sec it bursts for 80% of your weapon '
         'damage as Nature damage to every enemy within 8 yards. Stormbringer resets it.', (0, 0x10, 0),
         {'RangeIndex': RANGE_20, 'Speed': THUNDERBOMB_SPEED}, TARGET_UNIT_TARGET_ENEMY),
        (93093, LAVA_LASH_SPELL, 'Magma Breaker', 'Spell_Shaman_LavaFlow',
         'Break the ground before you: 110% of your weapon damage as Fire damage to every enemy in a 10 yard '
         'cone. Molten Charge and Eruption apply to every one of them you hit with Stormstrike in the last '
         '8 sec.', (0, 0, 0x4),
         {'RangeIndex': 1, 'FacingCasterFlags': 0, 'EquippedItemClass': -1, 'EquippedItemSubClassMask': 0,
          'EquippedItemInventoryTypeMask': 0}, TARGET_UNIT_CASTER),
        (93241, LIGHTNING_BOLT, 'Ball Lightning', 'Spell_Nature_StormReach',
         'Loose a slow orb of lightning at an enemy. On its way it zaps the nearest enemy every 0.5 sec; reaching '
         'its target, it bursts on every enemy within 8 yards. Adds 2 charges to your Lightning Shield.', (0x1, 0, 0),
         {'CastingTimeIndex': 19, 'Speed': 0.0, 'ManaCost': 0, 'ManaCostPercentage': 10}, TARGET_UNIT_TARGET_ENEMY),
        (93244, EARTH_SHOCK_SPELL, 'Storm Lance', 'Ability_ThunderBolt',
         'Hurl a lance of lightning 30 yards long: 20% of your power plus 10% for each Lightning Shield charge you '
         'hold to its target, and a quarter of that to every other enemy in its line. It spends no charges.',
         (0x100000, 0, 0),
         {'ManaCost': 0, 'ManaCostPercentage': 18}, TARGET_UNIT_TARGET_ENEMY)):
    SPELLS.append({'id': _id, 'copy': _copy, 'name': _name, 'icon': _icon, 'description': _text, 'tooltip': '',
                   'set': {'SpellFamilyName': SHAMAN_FAMILY, 'SpellFamilyFlags0': _flags[0],
                           'SpellFamilyFlags1': _flags[1], 'SpellFamilyFlags2': _flags[2], 'BaseLevel': 1,
                           'SpellLevel': 1, 'MaxLevel': 0, **_set},
                   'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                                   'RealPointsPerLevel': 0.0, 'TargetA': _target, 'TargetB': 0}},
                   'clear': [2, 3]})
    # Magma Breaker with any weapon (Lava Lash's copy asks for one in the off hand: never with a two-hander).
    if _id == 93093:
        SPELLS[-1]['unset'] = {'AttributesEx3': SPELL_ATTR3_REQUIRES_OFF_HAND_WEAPON}
    SPELL_CLASSES[_id] = 'SHAMAN'
ICONS += [THUNDERBOMB_ICON, 'Spell_Shaman_LavaFlow', 'Spell_Nature_StormReach', 'Ability_ThunderBolt',
          'Ability_Warlock_MoltenCore', 'Ability_Shaman_Stormstrike', 'Spell_Nature_UnleashedRage',
          'Spell_Fire_MoltenBlood', 'Spell_Shaman_StaticShock', 'Spell_Nature_LightningOverload',
          'Spell_Shaman_ThunderStorm', 'Spell_Nature_EarthShock', 'Spell_Nature_LightningShield']
# The Firepit's world affixes (src/firepit.cpp): Cinder Winds' slow, Searing Brand's mark (its burn the server's).
SPELLS += [
    harmful(93480, 'Cinder Winds', 'Spell_Fire_Fire', 'Movement speed reduced by 50%.', DURATION_5S,
            aura(AURA_MOD_DECREASE_SPEED, -50, 0), FIRE),
    harmful(93481, 'Searing Brand', 'Spell_Fire_Immolation',
            'Burning for 3% of your maximum health every second, 1% more each second, and spreading to anyone within '
            '8 yards. Stay 8 yards from everyone for 3 sec to put it out.',
            DURATION_12S, aura(AURA_DUMMY, 1, 0), FIRE),
]
ICONS += ['Spell_Fire_Fire', 'Spell_Fire_Immolation']
# The expanded pool's: marks on enemies (Blizzard's looks: Hunter's Mark, Rejuvenation, Sacred Shield, Death Wish,
# Clearcasting, Curse of the Elements), Cinder Shield's absorb (its amount the server's), Ashen Echo's empowerment and
# Burning Pursuit's speed (real), Shackling Chains' mark and Cracked Earth's slow on Heroes.
AURA_MOD_CASTING_SPEED = 65
_FIREPIT_MARKS = [
    (93482, 'Bolstered', 'Ability_Warrior_BattleShout', 'Bolstered by fallen allies: 12% more damage and health a '
     'stack.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, 3239, 10),
    (93483, 'Mending Embers', 'Spell_Fire_SealOfFire', 'Mending every enemy within 20 yards for 5% every 2 sec.',
     DURATION_12S, {1: aura(AURA_DUMMY, 1, 0)}, 32, 0),
    (93485, 'Ashen Empowerment', 'Spell_Shadow_DemonicEmpathy', 'Attack and casting speed increased by 15%, damage '
     'by 25%.', DURATION_20S, {1: aura(AURA_MOD_MELEE_HASTE, 15, 0), 2: aura(AURA_MOD_CASTING_SPEED, 15, 0)}, 4599, 0),
    (93486, 'Burning Pursuit', 'Ability_Rogue_Sprint', 'Hunting a Hero: 30% faster, 50% more damage, leaving fire '
     'behind.', DURATION_12S, {1: aura(AURA_MOD_INCREASE_SPEED, 30, 0)}, 4599, 0),
    (93487, 'Vengeful Flame', 'Spell_Fire_Incinerate', 'Damage done increased by 8% a stack.', DURATION_20S,
     {1: aura(AURA_DUMMY, 1, 0)}, 2736, 10),
    (93488, 'Flamebound', 'Spell_Fire_TotemOfWrath', 'Bound to another: 30% more damage and half the damage taken '
     'while within 10 yards.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, 785, 0),
]
for _id, _name, _icon, _text, _duration, _effects, _visual, _stacks in _FIREPIT_MARKS:
    _spell = buff(_id, _name, _icon, _text, _duration, _effects, stacks=_stacks)
    _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
    SPELLS.append(_spell)
SPELLS += [
    {**absorb(93484, 'Cinder Shield', 'Spell_Fire_FireArmor', DURATION_INFINITE),
     'description': 'Absorbs damage; while it holds, 30% more damage done. It bursts when it breaks.',
     'tooltip': 'Absorbs damage; while it holds, 30% more damage done. It bursts when it breaks.'},
    harmful(93489, 'Shackling Chains', 'Spell_Shadow_ShadowWordDominate',
            'Chained: burning every second while apart. Stay close to your partner (or your point) for 3 sec to '
            'break it.', DURATION_12S, aura(AURA_DUMMY, 1, 0), FIRE),
    harmful(93490, 'Cracked Earth', 'Spell_Nature_Earthquake', 'Frozen ground: movement speed reduced by 50%.',
            DURATION_2S, aura(AURA_MOD_DECREASE_SPEED, -50, 0), FIRE),
    # The Cinder Matron's web lines (a major boss's, src/firepit.cpp).
    harmful(93491, 'Cinderweb', 'Spell_Nature_Web', 'Movement speed reduced by 30%.', DURATION_3S,
            aura(AURA_MOD_DECREASE_SPEED, -30, 0), FIRE),
]
ICONS += ['Spell_Nature_Web']
for _spell in SPELLS:
    if _spell['id'] == 93489:
        _spell['set'] = {**_spell['set'], 'SpellVisual': 12328}
# The Ashfleet Captain's cannonball (src/firepit.cpp CannonShot): fired from a cannon on the rim at a point, the
# Icecrown gunship's cannonball (SpellVisual 14685: its muzzle flash, the ball in flight, its blast where it lands),
# 32 yards a second; a look only (its blow the server's, as it lands).
TARGET_DEST_DEST = 87
SPELLS.append({**look(93492, 'Ashfleet Cannonball', 'Spell_Fire_Fire', 14685, TARGET_DEST_DEST),
               'set': {**HIDDEN, 'Attributes': SPELL_ATTR0_ALLOW_CAST_WHILE_DEAD, 'SpellVisual': 14685,
                       'DurationIndex': 0, 'RangeIndex': RANGE_VISION, 'Speed': 32.0}})
ICONS += ['Ability_Warrior_BattleShout', 'Spell_Fire_SealOfFire', 'Spell_Shadow_DemonicEmpathy', 'Ability_Rogue_Sprint',
          'Spell_Fire_Incinerate', 'Spell_Fire_TotemOfWrath', 'Spell_Fire_FireArmor', 'Spell_Shadow_ShadowWordDominate',
          'Spell_Nature_Earthquake']
# The Firepit's party tactics (src/firepit.cpp PartyTactics: three Heroes or more): the enemies' bleeds, hexes,
# wounds and curses on Heroes (each enemy's own, the burns the server's), and the Flame Wave they cast: 2.5 sec,
# interruptible, its burn on every Hero the server's (spell_titan_firepit_flame_wave).
DISPEL_CURSE = 2
_rending = harmful(93493, 'Rending Wound', 'Ability_Gouge', 'Bleeding for 1% of your maximum health every second '
                   'a stack.', DURATION_10S, aura(AURA_DUMMY, 1, 0), PHYSICAL)
_rending['set'].update({'Dispel': DISPEL_NONE, 'SpellMechanic': MECHANIC_BLEED, 'StackAmount': 3})
_curse = harmful(93496, 'Curse of Ash', 'Spell_Shadow_CurseOfMannoroth', 'Damage done reduced by 20%.',
                 DURATION_15S, aura(AURA_MOD_DAMAGE_PERCENT_DONE, -20, ALL_SCHOOLS), SHADOW)
_curse['set']['Dispel'] = DISPEL_CURSE
_wound = harmful(93495, 'Mortal Wound', 'Ability_CriticalStrike', 'Healing taken reduced by 40%.', DURATION_8S,
                 aura(AURA_MOD_HEALING_PCT, -40, 0), PHYSICAL)
_wound['set']['Dispel'] = DISPEL_NONE
# One of each a Hero (the hex, the wound, the curse): a second enemy's refreshes it rather than adding its own.
_hex = harmful(93494, 'Searing Hex', 'Spell_Fire_Incinerate', 'Burning for 1.5% of your maximum health every second.',
               DURATION_12S, aura(AURA_DUMMY, 1, 0), FIRE)
for _spell in (_hex, _wound, _curse):
    _spell['set']['AttributesEx3'] &= ~SPELL_ATTR3_DOT_STACKING
_flame_wave = strike(93497, 'Flame Wave', 'Spell_Fire_SelfDestruct', FIRE, 5199,
                     'Gathers a wave of fire that burns every Hero in the Ring.')
_flame_wave['set'].update({'CastingTimeIndex': 19, 'RangeIndex': 1})
_flame_wave['effects'][1].update({'Effect': EFFECT_DUMMY, 'TargetA': TARGET_UNIT_CASTER})
SPELLS += [
    _rending, _hex, _wound, _curse, _flame_wave,
]
ICONS += ['Ability_Gouge', 'Spell_Shadow_CurseOfMannoroth', 'Ability_CriticalStrike', 'Spell_Fire_SelfDestruct']
# The Firepit's test raid, Lord Marrowgar supercharged (src/firepit_raid.cpp): his debuffs (the effects the server's
# but Brittle Bones' damage taken and the root and stun, which are these auras' own) and his blows' names in the log.
MECHANIC_ROOT, MECHANIC_STUN = 7, 12
_bone_chains = harmful(93474, 'Bone Chains', 'Spell_Shadow_ShadowWordDominate',
                       'Chained to another Hero: 8% of your maximum health every second while more than 12 yards '
                       'apart.', DURATION_15S, aura(AURA_DUMMY, 1, 0), SHADOW)
_brittle = harmful(93475, 'Brittle Bones', 'Spell_Frost_FrozenCore', 'Damage taken increased by $s1%.',
                   DURATION_INFINITE, aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, 10, ALL_SCHOOLS), FROST)
_brittle['set']['StackAmount'] = 8
_shackles = harmful(93476, 'Marrow Shackles', 'Spell_Frost_FrostNova', 'Rooted.', DURATION_3S,
                    aura(AURA_MOD_ROOT, 0, 0), FROST)
_shackles['set']['SpellMechanic'] = MECHANIC_ROOT
_prison = harmful(93477, 'Bone Prison', 'Spell_Frost_Glacier', 'Entombed. Break the prison before it shatters!',
                  DURATION_INFINITE, aura(12, 0, 0), FROST)    # AURA_MOD_STUN
for _spell in (_bone_chains, _brittle, _shackles, _prison):
    _spell['set'].update({'Dispel': DISPEL_NONE})
    _spell['set']['AttributesEx3'] &= ~SPELL_ATTR3_DOT_STACKING
SPELLS += [
    _bone_chains, _brittle, _shackles, _prison,
    strike(93478, 'Ossuary Collapse', 'Ability_Warrior_Shockwave', PHYSICAL),
    strike(93479, 'Closing Grave', 'Spell_Frost_ArcticWinds', FROST),
    strike(93446, 'Soul Splinter', 'Spell_Shadow_SoulLeech_3', SHADOW),
    strike(93447, 'Shattered Prison', 'Spell_Frost_Glacier', FROST),
    strike(93448, 'Marrow Blast', 'Spell_Frost_FrostNova', FROST),
]
ICONS += ['Spell_Frost_FrozenCore', 'Spell_Frost_FrostNova', 'Spell_Frost_Glacier', 'Ability_Warrior_Shockwave',
          'Spell_Frost_ArcticWinds', 'Spell_Shadow_SoulLeech_3']
# Onyxia, Queen of the Firepit (wave 105; src/firepit.cpp's Onyxia section): her debuffs on Heroes (Scorched Armor's
# harder swings and Charred Flesh's burn the server's; the healing cut the aura's own), Brood Command (her stacks,
# their effect the server's) and her retired brood's shield, her Brood Commander's Call of the Brood (a 60 sec channel with
# Fire Channeling's look, on an egg: not to be interrupted), her Broodguards' Flame Cleave (2.5 sec, interruptible,
# its effect the server's), her last cast (20 sec, not to be interrupted), and her blows' names in the log.
AURA_DAMAGE_IMMUNITY = 40
DURATION_14S = 305                              # SpellDuration.dbc
_scorched = harmful(93960, 'Scorched Armor', 'Spell_Fire_SoulBurn',
                    "Onyxia's next two melee swings against you deal 50% more damage.", DURATION_14S,
                    aura(AURA_DUMMY, 1, 0), FIRE)
_charred = harmful(93961, 'Charred Flesh', 'Spell_Fire_Immolation',
                   'Healing taken reduced by $s1% and burning for 0.75% of your maximum health every second, a stack.',
                   DURATION_15S, aura(AURA_MOD_HEALING_PCT, -12, 0), FIRE)
_charred['set']['StackAmount'] = 4
for _spell in (_scorched, _charred):
    _spell['set']['Dispel'] = DISPEL_NONE
    _spell['set']['AttributesEx3'] &= ~SPELL_ATTR3_DOT_STACKING
_falls = strike(93966, 'The Firepit Falls', 'Spell_Fire_Volcano', FIRE, 0,
                'The arena collapses into the pit: everyone still standing dies.')
_falls['set'].update({'CastingTimeIndex': 8, 'RangeIndex': 1, 'InterruptFlags': 0})
_falls['effects'][1].update({'Effect': EFFECT_DUMMY, 'TargetA': TARGET_UNIT_CASTER})
FIRE_CHANNELING, DURATION_60S, SPELL_ATTR1_CHANNELED = 45845, 3, 0x4      # Spell.dbc, SpellDuration.dbc
_call = {'id': 93964, 'copy': FIRE_CHANNELING, 'name': 'Call of the Brood', 'icon': 'INV_Misc_Head_Dragon_Black',
         'description': 'Calls a clutch of eggs to hatch: when the channel ends, the whelps pour out, and Onyxia grows '
                        'stronger for every egg left.',
         'tooltip': '', 'set': {'DurationIndex': DURATION_60S, 'RangeIndex': RANGE_30, 'InterruptFlags': 0,
                                'ChannelInterruptFlags': 0, 'AuraInterruptFlags': 0, 'SchoolMask': FIRE,
                                'AttributesEx': SPELL_ATTR1_CHANNELED},
         'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0,
                         'TargetA': TARGET_UNIT_TARGET_ANY}}}
_cleave = strike(93965, 'Flame Cleave', 'Spell_Fire_Flare', FIRE, 0, 'Cleaves fire in a wedge before the Broodguard.')
_cleave['set'].update({'CastingTimeIndex': 19, 'RangeIndex': 1})
_cleave['effects'][1].update({'Effect': EFFECT_DUMMY, 'TargetA': TARGET_UNIT_CASTER})
SPELLS += [
    _scorched, _charred, _call, _cleave, _falls,
    buff(93962, 'Brood Command', 'INV_Misc_Head_Dragon_Black',
         'Damage taken reduced by 25% for each Brood Commander alive (75% at most); her brood deals 5% more damage '
         'for each.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 25, 0)}, stacks=10),
    buff(93963, 'Broodshield', 'Spell_Holy_PowerWordBarrier', 'Immune to damage while a Royal Warder guards the nest.',
         DURATION_INFINITE, {1: aura(AURA_DAMAGE_IMMUNITY, 0, ALL_SCHOOLS)}),
    strike(93967, 'Royal Bite', 'Ability_Druid_Mangle2', PHYSICAL),
    strike(93968, "Queen's Roar", 'Spell_Fire_Fire', FIRE),
    strike(93969, 'Landing Crush', 'Ability_Warrior_Shockwave', PHYSICAL),
    strike(93970, 'Cinderfall', 'Spell_Fire_Fireball02', FIRE),
    strike(93971, 'Burning Floor', 'Spell_Fire_Fire', FIRE),
    strike(93978, 'Fire Eruption', 'Spell_Fire_Volcano', FIRE),
    strike(93979, 'Searing Dive', 'Spell_Fire_SelfDestruct', FIRE),
    strike(93980, 'Searing Spit', 'Spell_Fire_Fireball02', FIRE),
]
ICONS += ['Spell_Fire_SoulBurn', 'Spell_Fire_Immolation', 'Spell_Fire_Volcano', 'Spell_Fire_Fire', 'Spell_Fire_Flare',
          'INV_Misc_Head_Dragon_Black', 'Spell_Holy_PowerWordBarrier', 'Ability_Druid_Mangle2',
          'Spell_Fire_Fireball02']
# Onyxia's Lair, Emberforge's first raid (src/onyxia_raid.cpp): her Lair Guards' Stoke the Clutch (5 sec, to be
# interrupted) and Blast Nova (2.5 sec, its blast the server's), her Fireball (Onyxia's own look, the server's damage
# on impact), and her blows' names in the log.
_stoke = strike(92000, 'Stoke the Clutch', 'Spell_Fire_Incinerate', FIRE, 0,
                'Stokes a clutch of eggs: when the cast ends, the clutch warms and will hatch.')
_stoke['set'].update({'CastingTimeIndex': 6, 'RangeIndex': 1})
_stoke['effects'][1].update({'Effect': EFFECT_DUMMY, 'TargetA': TARGET_UNIT_CASTER})
ONYXIA_FIREBALL, ONYXIA_BLAST_NOVA = 18392, 68958       # Spell.dbc: the stock spells' looks
_ony_fireball = {'id': 92005, 'copy': ONYXIA_FIREBALL, 'name': 'Fireball', 'icon': 'Spell_Fire_FlameBolt',
                 'description': 'Hurls a fireball that burns its target and everyone near it.', 'tooltip': '',
                 'set': {'SchoolMask': FIRE}, 'clear': [2, 3],
                 'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 0,
                                 'TargetA': TARGET_UNIT_TARGET_ENEMY}}}
_ony_nova = {'id': 92006, 'copy': ONYXIA_BLAST_NOVA, 'name': 'Blast Nova', 'icon': 'Spell_Fire_SealOfFire',
             'description': 'Erupts in flame, burning everyone within 12 yards.', 'tooltip': '',
             'set': {'SchoolMask': FIRE, 'CastingTimeIndex': 19, 'RangeIndex': 1}, 'clear': [2, 3],
             'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 0,
                             'TargetA': TARGET_UNIT_CASTER, 'TargetB': 0, 'RadiusIndex': 0}}}
SPELLS += [
    _stoke, _ony_fireball, _ony_nova,
    strike(92001, 'Deep Breath', 'Spell_Fire_SelfDestruct', FIRE, 0,
           'Onyxia breathes fire down a lit lane, burning everyone in it and the clutch at its end.'),
    strike(92002, 'Flame Breath', 'Spell_Fire_Fire', FIRE, 0,
           'A cone of fire before Onyxia: her tank takes it, anyone else is badly burned.'),
    strike(92003, 'Tail Sweep', 'INV_Misc_MonsterScales_05', PHYSICAL, 0,
           'Sweeps everyone behind Onyxia away, perhaps into an egg alcove.'),
    strike(92004, 'Wing Gust', 'Spell_Nature_Cyclone', PHYSICAL, 0,
           'Heroic: a marked flank is blasted away 3 sec later. Leave it.'),
    strike(92007, 'Eruption', 'Spell_Fire_Volcano', FIRE, 0,
           'After Bellowing Roar, marked fissures erupt (Heroic: the lanes scorched in flight, in order).'),
    strike(92008, 'Scorched Lane', 'Spell_Fire_Fire', FIRE, 0,
           'Heroic: a lane Onyxia breathed down stays scorched, burning anyone on it.'),
    strike(92009, 'Cleave', 'Ability_Warrior_Cleave', PHYSICAL, 0,
           'Cleaves everyone in front of Onyxia.'),
    strike(92010, 'Wing Buffet', 'Spell_Nature_Cyclone', PHYSICAL, 0,
           'Buffets everyone in front of Onyxia back.'),
]
ICONS += ['Spell_Fire_Incinerate', 'Spell_Fire_FlameBolt', 'Spell_Fire_SealOfFire', 'INV_Misc_MonsterScales_05',
          'Spell_Nature_Cyclone', 'Ability_Warrior_Cleave']
# The Firepit's world affixes, the Affix Compendium's sixteen (src/firepit.cpp's world affixes; 93480-93491 the old
# pool's, retired): each one's icon ours (icons/spells/Firepit_Affix_*.png, the Firepit tracker's too). A mark on the
# Heroes it singles out (their effects the server's, but Shattered Ground's slow), Fortified on the enemies it
# strengthens, the rest the combat log's names for their blows. Not to be dispelled, but Necrotic (a poison).
DURATION_7S = 165                                   # SpellDuration.dbc
_AFFIX_SPELLS = [
    (93981, 'Molten Ground', 'Molten_Ground', DURATION_3S, 'A lava pool forms where you stand in 3 sec: take it to '
     'the edge of the arena.'),
    (93982, 'Inferno', 'Inferno', DURATION_2S, 'Struck by a firestorm.'),
    (93983, 'Vengeful', 'Vengeful', DURATION_10S, 'A vengeful ghost hunts you, striking as it reaches you. Slow it, '
     'stun it or kill it.'),
    (93984, 'Burning Trail', 'Burning_Trail', DURATION_8S, 'The ground beneath you scorches every second, burning '
     'until the wave ends.'),
    (93985, 'Necrotic', 'Necrotic', DURATION_7S, 'Healing received reduced by 2% a stack.'),
    (93986, 'Fortified', 'Fortified', DURATION_INFINITE, 'Health increased by 25%.'),
    (93987, 'Blazing Winds', 'Blazing_Winds', DURATION_8S, 'Burning for 8% of your maximum health every second.'),
    (93988, 'Eruption', 'Eruption', DURATION_2S, 'Burning in a closed-off section of the ring.'),
    (93989, 'Stampede', 'Stampede', DURATION_2S, 'Trampled by a war beast.'),
    (93990, 'Falling Debris', 'Falling_Debris', DURATION_2S, 'Struck by burning wreckage.'),
    (93991, 'Ashen Winds', 'Ashen_Winds', DURATION_6S, 'A gust drives you across the arena.'),
    (93992, 'Rupture', 'Rupture', DURATION_2S, 'Thrown into the air by an erupting floor.'),
    (93993, 'Marked for Destruction', 'Marked_for_Destruction', DURATION_5S, 'A detonation under you in 5 sec, its '
     'damage shared among everyone in it.'),
    (93994, 'Soul Tethers', 'Soul_Tethers', DURATION_8S, 'Tethered to another Hero: both of you take Shadow damage '
     'every second while more than 10 yards apart.'),
    (93995, 'Flame Jets', 'Flame_Jets', DURATION_2S, 'Struck by a stream of flame.'),
    (93996, 'Shattered Ground', 'Shattered_Ground', DURATION_3S, 'Movement speed reduced by 40%.'),
]
for _id, _name, _icon, _duration, _text in _AFFIX_SPELLS:
    _icon = 'Firepit_Affix_' + _icon
    if _id == 93986:
        SPELLS.append(buff(_id, _name, _icon, _text, _duration, {1: aura(AURA_DUMMY, 25, 0)}))
        ICONS.append(_icon)
        continue
    _school = SHADOW if _id in (93983, 93994) else PHYSICAL if _id in (93989, 93990, 93996) else FIRE
    _effect = aura(AURA_MOD_DECREASE_SPEED, -40, 0) if _id == 93996 else aura(AURA_DUMMY, 1, 0)
    _spell = harmful(_id, _name, _icon, _text, _duration, _effect, _school)
    if _id == 93985:
        _spell['set']['StackAmount'] = 25
    else:
        _spell['set']['Dispel'] = DISPEL_NONE
    SPELLS.append(_spell)
    ICONS.append(_icon)
# Lord Marrowgar, The Bone Tempest (wave 120; src/firepit.cpp's Marrowgar section): Creeping Death (the world affix of
# a group's fight: its damage the server's), Impaled (a root for as long as the script says), Marked for the Storm (a
# bait: the server's), his Bone Storm's look on him (Bone Storm's own spin, nothing triggered), Coldflame's look (the
# real fire on the floor, harmless: the server burns), and his last cast (20 sec, not to be interrupted).
BONE_STORM, COLDFLAME = 69076, 69146               # Spell.dbc: Lord Marrowgar's own
_creeping = harmful(93972, 'Creeping Death', 'Spell_Shadow_DeathScream',
                    'The Bone Tempest draws the life out of you: 5% of your maximum health every 3 seconds.',
                    DURATION_INFINITE, aura(AURA_DUMMY, 1, 0), SHADOW)
_impaled = harmful(93973, 'Impaled', 'Ability_Warrior_Revenge',
                   'Pinned on a Bone Spike. Break Free, or break the spike!', DURATION_INFINITE,
                   aura(AURA_MOD_ROOT, 0, 0), PHYSICAL)
_impaled['set']['SpellMechanic'] = MECHANIC_ROOT
_marked = harmful(93975, 'Marked for the Storm', 'Spell_Shadow_SoulLeech_3',
                  'The Bone Storm comes for you: lead it to a pad.', DURATION_INFINITE, aura(AURA_DUMMY, 1, 0),
                  PHYSICAL)
for _spell in (_creeping, _impaled, _marked):
    _spell['set'].update({'Dispel': DISPEL_NONE})
    _spell['set']['AttributesEx3'] &= ~SPELL_ATTR3_DOT_STACKING
_remains = strike(93976, 'Nothing Remains', 'Spell_Shadow_DeathScream', SHADOW, 0,
                  'The Bone Tempest tears the arena apart: everyone still standing dies.')
_remains['set'].update({'CastingTimeIndex': 8, 'RangeIndex': 1, 'InterruptFlags': 0})
_remains['effects'][1].update({'Effect': EFFECT_DUMMY, 'TargetA': TARGET_UNIT_CASTER})
SPELLS += [
    _creeping, _impaled, _marked, _remains,
    {'id': 93974, 'copy': BONE_STORM, 'name': 'Bone Storm', 'icon': 'Ability_Whirlwind',
     'description': 'Spinning through the arena: everything in his path is struck.', 'tooltip': '',
     'set': {'DurationIndex': DURATION_INFINITE, 'Dispel': DISPEL_NONE},
     'effects': {1: {'Aura': AURA_DUMMY, 'Amplitude': 0, 'TriggerSpell': 0}}, 'clear': [2, 3]},
    {'id': 93977, 'copy': COLDFLAME, 'name': 'Coldflame', 'icon': 'Spell_Fire_BlueFlameRing',
     'description': '', 'tooltip': '', 'set': {'Dispel': DISPEL_NONE},
     'effects': {1: {'Aura': AURA_DUMMY, 'Amplitude': 0, 'TriggerSpell': 0}}, 'clear': [2, 3]},
]
ICONS += ['Spell_Shadow_DeathScream', 'Ability_Warrior_Revenge', 'Ability_Whirlwind', 'Spell_Fire_BlueFlameRing']
# Heigan the Unclean (wave 130; src/firepit.cpp's Heigan section): Plague Brand (a mark: the puddle under the Hero as
# it fades is the server's) and his Plague Attendants' Spoil the Floor (5 sec, interrupt it: its puddle under their
# target as it finishes, spell_titan_firepit_spoil).
_brand = harmful(93997, 'Plague Brand', 'Spell_Shadow_PlagueCloud',
                 'A plague puddle forms where you stand as this fades: leave it at the edge of a section.',
                 DURATION_INFINITE, aura(AURA_DUMMY, 1, 0), NATURE)
_brand['set'].update({'Dispel': DISPEL_NONE})
_brand['set']['AttributesEx3'] &= ~SPELL_ATTR3_DOT_STACKING
_spoil = strike(93998, 'Spoil the Floor', 'Spell_Shadow_CreepingPlague', NATURE, 0,
                'Spoils the floor under a Hero: a plague puddle forms there as the cast finishes. Interrupt it!')
_spoil['set'].update({'CastingTimeIndex': 6, 'RangeIndex': 1})
_spoil['effects'][1].update({'Effect': EFFECT_DUMMY, 'TargetA': TARGET_UNIT_CASTER})
SPELLS += [_brand, _spoil]
ICONS += ['Spell_Shadow_PlagueCloud', 'Spell_Shadow_CreepingPlague']
# The Fireforged bonus effects (tools/scaling/firepit_effects.py: The Firepit Ignites): each one's equip spell (its
# values at item level 90; the server sets each piece's own), its proc's buff (the server's values too), and Thundering
# Strike's hit.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'scaling'))
import firepit_effects  # noqa: E402
_POOL_ICONS = {'T': 'Ability_Warrior_DefensiveStance', 'H': 'Spell_Holy_HolyBolt', 'M': 'Ability_MeleeDamage',
               'R': 'Spell_Fire_FireBolt02', 'X': 'INV_Misc_Gem_Variety_01'}
_BUFF_DURATIONS = {5: DURATION_5S, 6: DURATION_6S, 8: DURATION_8S}
_buffs = firepit_effects.buff_index()
for _i, _effect in enumerate(firepit_effects.EFFECTS):
    _name, _pool, _, _, _equip, _trigger, _buff, _seconds, _, _ = _effect
    _words = firepit_effects.text(_effect, 90)
    _auras = {n + 1: aura(a, firepit_effects.value(v[0], v[1], 90), misc) for n, (a, misc, v) in enumerate(_equip)}
    SPELLS.append(buff(firepit_effects.EQUIP_SPELL_FIRST + _i, _name, _POOL_ICONS[_pool], _words, DURATION_INFINITE,
                       _auras or {1: aura(AURA_DUMMY, 1, 0)}, hidden=True))
    if _i in _buffs:
        SPELLS.append(buff(_buffs[_i], _name, _POOL_ICONS[_pool], _words, _BUFF_DURATIONS[_seconds],
                           {n + 1: aura(a, firepit_effects.value(v[0], v[1], 90), misc)
                            for n, (a, misc, v) in enumerate(_buff)}))
SPELLS.append(strike(firepit_effects.STRIKE_SPELL, 'Thundering Strike', 'Ability_Warrior_Riposte', PHYSICAL))
ICONS += list(_POOL_ICONS.values()) + ['Ability_Warrior_Riposte']
# The replacements' hits (and Fulmination) as their bases' Shaman family, the Hero's modifiers on them: whatever
# raises Stormstrike's hits, Lava Lash, Lightning Bolt or Earth Shock (talents, glyphs, the runes' own) raises them;
# no spell power of their own (spell_bonus_data, titan_runes.sql).
for _spell in SPELLS:
    _flags = {93092: (0, 0x10, 0x1400), 93094: (0, 0, 0x4), 93242: (0x1, 0, 0), 93243: (0x1, 0, 0),
              93240: (0x100000, 0, 0), 93245: (0x100000, 0, 0)}.get(_spell['id'])
    if _flags:
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': SHAMAN_FAMILY, 'SpellFamilyFlags0': _flags[0],
                         'SpellFamilyFlags1': _flags[1], 'SpellFamilyFlags2': _flags[2]}
# Thunderbomb's look (retail's Shrapnel Bomb, spells/SHA_ThunderbombObj): the bomb itself flying to its target (its
# mesh and its glow, a missile: exported_model), and its burst: Thunderstorm's ring and a Lightning Bolt hit, cast on
# the bomb's first victim. (Retail's impact export was only a flat white card without its particles: a white square.)
EFFECTS.update({
    'ThunderbombMissile': {'model': 'SHA_ThunderbombMissile', 'effect': 7178, 'shape': 'missile', 'textures': (),
                           'options': {'export': 'SHA_ThunderbombObj', 'base': 'thunderbomb', 'size': 0.9,
                                       'center': True, 'turn': 0.6, 'two_sided': True}},
})
VISUALS.update({
    'ThunderbombThrow': {'copy': FROZEN_ORB_BOLT, 'id': 16809,
                         'clear': ('precast', 'cast', 'impact', 'state', 'statedone', 'area'),
                         'set': {VISUAL_MISSILE_MODEL: 'ThunderbombMissile', VISUAL_MISSILE_SOUND: 0,
                                 VISUAL_MISSILE_MOTION: 0, VISUAL_MISSILE_CAST_OFFSET: 0.0,
                                 VISUAL_MISSILE_CAST_OFFSET + 1: 0.0, VISUAL_MISSILE_CAST_OFFSET + 2: 1.5}, 'kits': {
                             'impact': (15748, {KIT_CHEST: FX_LIGHTNING_SHIELD_IMPACT, 'sound': None})}},
    'ThunderbombBurst': {'copy': 963, 'id': 16810, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15749, {KIT_BASE: 0, KIT_WORLD: FX_THUNDERSTORM,
                           KIT_CHEST: FX_LIGHTNING_BOLT_IMPACT})}},
})
for _spell in SPELLS:
    if _spell['id'] == 93091:
        _spell['visual'] = 'ThunderbombThrow'
# Verdant Embrace's look (Scarlet Benediction's redesign; retail's cfx_evoker_verdantembrace_cast01 and _impact,
# spells/EVO_VerdantEmbrace): both exports are particles only (no mesh), so they are rebuilt from their own textures:
# green smoke puffs (a 2x2 set), a mint glow, green motes and a flare. Hung on the spell once the redesign is built.
VERDANT = 'EVO_VerdantEmbrace'
# Every Scarlet Benediction look in the rune's reds (the Evoker's greens, teals and bronzes recolored): a deep crimson
# smoke, a scarlet glow, a pale rose for the flares and motes. The retail meshes are recolored the same (tint).
SCARLET_CRIMSON, SCARLET_RED, SCARLET_ROSE = (0.85, 0.06, 0.08), (1.0, 0.22, 0.18), (1.0, 0.62, 0.58)
SCARLET_TINT = {'tint': SCARLET_RED, 'brightness': 1.25}
VERDANT_GREEN, VERDANT_MINT, VERDANT_MOTE = SCARLET_CRIMSON, SCARLET_RED, SCARLET_ROSE


def puffs(count, out, up, across, step=0.0):
    """count mist puffs out yards from the middle, up yards high (each step higher), across yards wide."""
    return tuple((out, up + i * step, across) for i in range(count))


EFFECTS.update({
    # The cast, on the hands: green life gathering and let go, motes spiralling up, gone in 0.8 sec.
    'VerdantEmbraceCast': {'model': 'EVO_VerdantEmbraceCast', 'effect': 7179, 'shape': 'mist',
                           'textures': (f'{VERDANT}/glow_mint', f'{VERDANT}/smoke_puffs', f'{VERDANT}/green_mote',
                                        f'{VERDANT}/flare'),
                           'options': {'duration': 800, 'fade': (0, 450), 'layers': (
                               {'texture': 0, 'tint': VERDANT_MINT, 'alpha': 0.7, 'pulse': 0,
                                'cards': ((0.0, 0.0, 0.9),)},
                               {'texture': 1, 'sheet': (2, 2), 'flip': 0, 'tint': VERDANT_GREEN, 'alpha': 0.7,
                                'turn': 0.9, 'pulse': 0, 'rise': (0.5, 0.8), 'cards': puffs(3, 0.12, 0.0, 0.7)},
                               {'texture': 2, 'tint': VERDANT_MOTE, 'alpha': 1.0, 'turn': 1.1, 'pulse': 0,
                                'rise': (0.7, 0.8), 'cards': puffs(6, 0.25, 0.0, 0.12, 0.05)},
                               {'texture': 3, 'tint': VERDANT_MINT, 'alpha': 0.8, 'pulse': 0,
                                'cards': ((0.0, 0.05, 1.1),)})}},
    # The impact, on the embraced: a flash, green smoke blooming up around the body, a soft light at the chest and
    # motes of life rising past the head, gone in 1.5 sec.
    'VerdantEmbraceImpact': {'model': 'EVO_VerdantEmbraceImpact', 'effect': 7180, 'shape': 'mist',
                             'textures': (f'{VERDANT}/glow_mint', f'{VERDANT}/smoke_puffs',
                                          f'{VERDANT}/green_mote', f'{VERDANT}/flare'),
                             'options': {'duration': 1500, 'fade': (50, 600), 'layers': (
                                 {'texture': 0, 'tint': VERDANT_MINT, 'alpha': 0.45, 'pulse': 0,
                                  'cards': ((0.0, 1.0, 2.2),)},
                                 {'texture': 3, 'tint': VERDANT_MINT, 'alpha': 0.9, 'pulse': 0,
                                  'scale': [(0.0, 0.8), (0.25, 3.2), (1.0, 3.6)], 'cards': ((0.0, 1.0, 1.0),)},
                                 {'texture': 1, 'sheet': (2, 2), 'flip': 0, 'tint': VERDANT_GREEN, 'alpha': 0.8,
                                  'turn': 2.6, 'pulse': 0, 'rise': (1.3, 1.5), 'cards': puffs(5, 0.55, 0.2, 1.4, 0.2)},
                                 {'texture': 1, 'sheet': (2, 2), 'flip': 0, 'tint': VERDANT_MINT, 'alpha': 0.5,
                                  'turn': -2.0, 'pulse': 0, 'rise': (1.0, 1.5), 'cards': puffs(3, 0.35, 0.6, 1.1, 0.3)},
                                 {'texture': 2, 'tint': VERDANT_MOTE, 'alpha': 1.0, 'turn': 2.2, 'pulse': 0.4,
                                  'rise': (1.8, 1.5), 'cards': puffs(10, 0.75, 0.1, 0.16, 0.12)})}},
})
# Reversion's and Dream Breath's looks (retail's cfx_evoker_reversion_impact and cfx_evoker_dreambreath_*,
# spells/EVO_Reversion and EVO_DreamBreath). Reversion's impact and Dream Breath's breath are retail's own meshes and
# animation (the clock-face burst; the fan of tendrils, 27 yards long in retail, scaled to our 15 yard cone); the
# rest are particles only in their exports, rebuilt from their textures.
BREATH = 'EVO_DreamBreath'
BREATH_GREEN, BREATH_TEAL = SCARLET_CRIMSON, SCARLET_RED
EFFECTS.update({
    'ReversionImpact': {'model': 'EVO_ReversionImpact', 'effect': 7181, 'shape': 'retail', 'textures': (),
                        'options': {**SCARLET_TINT,
                                    'export': 'EVO_Reversion/cfx_evoker_reversion_impact.gltf', 'scale': 0.35,
                                    'lift': 1.0}},
    'DreamBreathCone': {'model': 'EVO_DreamBreathCone', 'effect': 7182, 'shape': 'retail', 'textures': (),
                        'options': {**SCARLET_TINT,
                                    'export': f'{BREATH}/cfx_evoker_dreambreath_cast.gltf', 'scale': 0.55,
                                    'lift': 1.2}},
    # The breath gathering in the hands: a blue-green glow, a prism flare and a ring of light flaring out, 0.9 sec.
    'DreamBreathHands': {'model': 'EVO_DreamBreathHands', 'effect': 7183, 'shape': 'mist',
                         'textures': (f'{BREATH}/glow_blue', f'{BREATH}/flare_prism', f'{BREATH}/flare_ring'),
                         'options': {'duration': 900, 'fade': (0, 400), 'layers': (
                             {'texture': 0, 'tint': BREATH_TEAL, 'alpha': 0.7, 'pulse': 0,
                              'cards': ((0.0, 0.0, 0.9),)},
                             {'texture': 1, 'tint': BREATH_TEAL, 'alpha': 1.0, 'turn': 1.5, 'pulse': 0,
                              'cards': ((0.0, 0.0, 0.5),)},
                             {'texture': 2, 'tint': BREATH_GREEN, 'alpha': 0.8, 'pulse': 0,
                              'scale': [(0.0, 0.3), (0.5, 1.3), (1.0, 1.5)], 'cards': ((0.0, 0.0, 1.0),)})}},
    # The breath landing on an ally: green smoke bursting up around the body, a blue-green light and motes.
    'DreamBreathImpact': {'model': 'EVO_DreamBreathImpact', 'effect': 7184, 'shape': 'mist',
                          'textures': (f'{BREATH}/glow_bluegreen', f'{BREATH}/smoke_puffs',
                                       f'{VERDANT}/green_mote'),
                          'options': {'duration': 1300, 'fade': (50, 550), 'layers': (
                              {'texture': 0, 'tint': BREATH_TEAL, 'alpha': 0.5, 'pulse': 0,
                               'cards': ((0.0, 1.0, 2.0),)},
                              {'texture': 1, 'sheet': (2, 2), 'flip': 0, 'tint': BREATH_GREEN, 'alpha': 0.75,
                               'turn': 2.2, 'pulse': 0, 'rise': (1.2, 1.3), 'cards': puffs(5, 0.5, 0.2, 1.3, 0.2)},
                              {'texture': 2, 'tint': VERDANT_MOTE, 'alpha': 1.0, 'turn': -2.0, 'pulse': 0.4,
                               'rise': (1.6, 1.3), 'cards': puffs(8, 0.7, 0.1, 0.16, 0.12)})}},
    # Dream Breath's heal over time, while it lasts: a soft green-blue glow breathing at the chest, a glint across
    # it and a few motes drifting round.
    'DreamBreathState': {'model': 'EVO_DreamBreathState', 'effect': 7185, 'shape': 'mist',
                         'textures': (f'{BREATH}/glow_blue', f'{BREATH}/flare_line', f'{VERDANT}/green_mote'),
                         'options': {'layers': (
                             {'texture': 0, 'tint': BREATH_TEAL, 'alpha': 0.3, 'pulse': 2.0,
                              'cards': ((0.0, 1.0, 1.6),)},
                             {'texture': 1, 'tint': BREATH_GREEN, 'alpha': 0.6, 'pulse': 1.5,
                              'cards': ((0.0, 1.1, 1.2),)},
                             {'texture': 2, 'tint': VERDANT_MOTE, 'alpha': 0.9, 'turn': 3.0, 'pulse': 0.8,
                              'cards': puffs(5, 0.6, 0.6, 0.14, 0.25)})}},
})
# Spiritbloom's and Temporal Anomaly's looks: retail's own meshes and animation (cfx_evoker_spiritbloom_* and
# cfx_evoker_temporalanomaly*, spells/EVO_Spiritbloom and EVO_TemporalAnomaly). The Spiritbloom channel's two
# Emerald Dream flower meshes are left out (their texture was not in the export). Temporal Anomaly's bubble is
# retail's 2.6 yards across, grown to about 6.5. Reversion's heal over time has no glow of its own in retail: ours,
# from its impact's textures, is a bronze light breathing at the chest, a ring turning about it and golden wisps.
BLOOM, ANOMALY, REVERSION = 'EVO_Spiritbloom', 'EVO_TemporalAnomaly', 'EVO_Reversion'
BRONZE, PALE_BRONZE = SCARLET_RED, SCARLET_ROSE
EFFECTS.update({
    'SpiritbloomCast': {'model': 'EVO_SpiritbloomCast', 'effect': 7186, 'shape': 'retail', 'textures': (),
                        'options': {**SCARLET_TINT, 'export': f'{BLOOM}/cfx_evoker_spiritbloom_cast.gltf'}},
    'SpiritbloomChannel': {'model': 'EVO_SpiritbloomChannel', 'effect': 7187, 'shape': 'retail', 'textures': (),
                           'options': {**SCARLET_TINT, 'export': f'{BLOOM}/cfx_evoker_spiritbloom_channel.gltf',
                                       'meshes': (0, 1, 2, 5, 6, 7)}},
    'SpiritbloomImpact': {'model': 'EVO_SpiritbloomImpact', 'effect': 7188, 'shape': 'retail', 'textures': (),
                          'options': {**SCARLET_TINT,
                                      'export': f'{BLOOM}/cfx_evoker_spiritbloom_impact.gltf', 'lift': 1.0}},
    'TemporalAnomalyPrecast': {'model': 'EVO_TemporalAnomalyPrecast', 'effect': 7189, 'shape': 'retail',
                               'textures': (),
                               'options': {**SCARLET_TINT,
                                           'export': f'{ANOMALY}/cfx_evoker_temporalanomaly_precast.gltf'}},
    'TemporalAnomaly': {'model': 'EVO_TemporalAnomaly', 'effect': 7190, 'shape': 'retail', 'textures': (),
                        'options': {**SCARLET_TINT,
                                    'export': f'{ANOMALY}/cfx_evoker_temporalanomaly.gltf', 'scale': 2.5,
                                    'center': True, 'lift': 1.5}},
    'TemporalAnomalyImpact': {'model': 'EVO_TemporalAnomalyImpact', 'effect': 7191, 'shape': 'retail',
                              'textures': (),
                              'options': {**SCARLET_TINT, 'export': f'{ANOMALY}/cfx_evoker_temporalanomaly_impact.gltf',
                                          'lift': 1.0}},
    'ReversionState': {'model': 'EVO_ReversionState', 'effect': 7192, 'shape': 'mist',
                       'textures': (f'{REVERSION}/7fx_alphamask_glow_yelloworange',
                                    f'{REVERSION}/11fx_voidorbexplode01_3221733',
                                    f'{REVERSION}/7fx_smoke_wispymask_yellow'),
                       'options': {'layers': (
                           {'texture': 0, 'tint': BRONZE, 'alpha': 0.35, 'pulse': 2.0,
                            'cards': ((0.0, 1.0, 1.6),)},
                           {'texture': 1, 'tint': PALE_BRONZE, 'alpha': 0.35, 'pulse': 2.0,
                            'cards': ((0.0, 1.0, 1.4),)},
                           {'texture': 2, 'sheet': (2, 2), 'flip': 0, 'tint': BRONZE, 'alpha': 0.7, 'turn': 4.0,
                            'pulse': 1.4, 'cards': puffs(4, 0.55, 0.5, 0.5, 0.25)})}},
})
# The Firepit's area decals (src/firepit.cpp Telegraph; build_firepit_decals.py), in six colours (danger, safe, soak,
# heal, arcane, frost: build_firepit_decals.PALETTES; for now red and light blue only, danger the red), their glows
# breathing (PULSE): each shape's outline (its faint fill, and its rim's glow and
# pale core, drawn additive) and its timer (the fill the server grows to the edge as the blow comes), flat on the
# floor and drawn over it (never cut by its bumps or hidden by props; the server lifts each a touch, as their height
# would grow with their size); a 1 yard radius at 92% of the square (a line's piece: 1 yard either side of its axis,
# 2 yards long). Every colour tints the same white textures (one copy of each in the patch). The objects that wear
# them: patch_creatures.GAMEOBJECTS (displays 9701 on: 16 a colour, its 8 outlines then its 8 timers).
import build_firepit_decals  # noqa: E402
FIREPIT_DECALS = ('circle', 'ring', 'cone90', 'cone180', 'cone180L', 'cone120L', 'line_mid', 'line_cap')
DECAL_COLOURS = tuple(build_firepit_decals.PALETTES)
DECAL_SQUARE = 2.0 / 0.92
for _c, (_colour, (_fill, _timer, _core, _glow)) in enumerate(build_firepit_decals.PALETTES.items()):
    _tint = lambda rgb: tuple(round(v / 255.0, 3) for v in rgb)  # noqa: E731
    for _i, _shape in enumerate(FIREPIT_DECALS):
        _tex = f'FP_Decals/{_shape}'
        EFFECTS[f'FirepitDecal_{_colour}_{_shape}'] = {
            'model': f'FP_Decal_{_colour}_{_shape}', 'effect': 7193 + _c * 16 + _i, 'shape': 'zone',
            'textures': (f'{_tex}_fill', f'{_tex}_glow', f'{_tex}_core'),
            'options': {'layers': (
                {'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 2, 'tint': _tint(_fill),
                 'blp': f'FP_Decal_{_shape}_fill'},
                {'texture': 1, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4, 'tint': _tint(_glow),
                 'pulse': build_firepit_decals.PULSE, 'blp': f'FP_Decal_{_shape}_glow'},
                {'texture': 2, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4, 'tint': _tint(_core),
                 'blp': f'FP_Decal_{_shape}_core'})}}
        EFFECTS[f'FirepitTimer_{_colour}_{_shape}'] = {
            'model': f'FP_Timer_{_colour}_{_shape}', 'effect': 7201 + _c * 16 + _i, 'shape': 'zone',
            'textures': (f'{_tex}_timer',),
            'options': {'layers': ({'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 2,
                                    'tint': _tint(_timer), 'blp': f'FP_Decal_{_shape}_timer'},)}}
# The timers the server lays (src/firepit.cpp TIMER_WIND_UPS_MS, LayTimers): the same fill, grown in the model over
# each wind-up (the client never redraws an object at a new size), from the middle (a cone's apex; a line's axis,
# across only, so its pieces stay joined) to the edge; 48 a wind-up (8 a colour), effects 7481 on, displays 9989 on.
FIREPIT_WIND_UPS_MS = (1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000, 10000, 12000)
for _w, _ms in enumerate(FIREPIT_WIND_UPS_MS):
    for _c, (_colour, (_fill, _timer, _core, _glow)) in enumerate(build_firepit_decals.PALETTES.items()):
        for _i, _shape in enumerate(FIREPIT_DECALS):
            EFFECTS[f'FirepitTimer{_ms}_{_colour}_{_shape}'] = {
                'model': f'FP_Timer{_ms}_{_colour}_{_shape}', 'effect': 7481 + _w * 48 + _c * 8 + _i,
                'shape': 'zone', 'textures': (f'FP_Decals/{_shape}_timer',),
                'options': {'layers': ({'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True,
                                        'blend': 2, 'tint': tuple(round(v / 255.0, 3) for v in _timer),
                                        'grow': (_ms, _shape.startswith('line')),
                                        'blp': f'FP_Decal_{_shape}_timer'},)}}
# Their textured overlays (build_firepit_decals.STYLES: runic, cracked, hazard, swirl), laid over a decal's fill in its
# colour's glow (drawn additive): 48 a style (6 colours x 8 shapes), effects 7289 on, displays 9797 on. On a circle
# or a ring, the runic sigil and the swirl turn slowly.
DECAL_STYLES = build_firepit_decals.STYLES
for _s, _style in enumerate(DECAL_STYLES):
    for _c, (_colour, (_fill, _timer, _core, _glow)) in enumerate(build_firepit_decals.PALETTES.items()):
        for _i, _shape in enumerate(FIREPIT_DECALS):
            _turn = {'runic': 40.0, 'swirl': -18.0}.get(_style, 0) if _shape in ('circle', 'ring') else 0
            EFFECTS[f'FirepitStyle_{_style}_{_colour}_{_shape}'] = {
                'model': f'FP_Style_{_style}_{_colour}_{_shape}', 'effect': 7289 + _s * 48 + _c * 8 + _i,
                'shape': 'zone', 'textures': (f'FP_Decals/{_shape}_{_style}',),
                'options': {'layers': ({'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4,
                                        'tint': tuple(round(v / 255.0 * (0.6 if _style == 'hazard' else 0.8), 3)
                                                     for v in _glow), 'turn': _turn,
                                        'pulse': build_firepit_decals.PULSE,
                                        'blp': f'FP_Decal_{_shape}_{_style}'},)}}
# Toxic green (build_firepit_decals.TOXIC): Heigan the Unclean's plague (wave 130), a colour of its own past the six,
# and with a ninth shape, a sixth of the arena (cone60L: his wedges). Its outlines (effects 9100 on, displays 11163 on),
# their styles (9109 on, 11172 on: 9 a style) and timers (9145 on, 11208 on: 9 a wind-up); the server's
# GO_TOXIC_FIRST (911600 on, the same order).
FIREPIT_TOXIC = FIREPIT_DECALS + ('cone60L',)
_fill, _timer, _core, _glow = (tuple(round(v / 255.0, 3) for v in c) for c in build_firepit_decals.TOXIC)
for _i, _shape in enumerate(FIREPIT_TOXIC):
    _tex = f'FP_Decals/{_shape}'
    EFFECTS[f'FirepitDecal_toxic_{_shape}'] = {
        'model': f'FP_Decal_toxic_{_shape}', 'effect': 9100 + _i, 'shape': 'zone',
        'textures': (f'{_tex}_fill', f'{_tex}_glow', f'{_tex}_core'),
        'options': {'layers': (
            {'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 2, 'tint': _fill,
             'blp': f'FP_Decal_{_shape}_fill'},
            {'texture': 1, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4, 'tint': _glow,
             'pulse': build_firepit_decals.PULSE, 'blp': f'FP_Decal_{_shape}_glow'},
            {'texture': 2, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4, 'tint': _core,
             'blp': f'FP_Decal_{_shape}_core'})}}
    for _s, _style in enumerate(DECAL_STYLES):
        _turn = {'runic': 40.0, 'swirl': -18.0}.get(_style, 0) if _shape in ('circle', 'ring') else 0
        EFFECTS[f'FirepitStyle_{_style}_toxic_{_shape}'] = {
            'model': f'FP_Style_{_style}_toxic_{_shape}', 'effect': 9109 + _s * 9 + _i,
            'shape': 'zone', 'textures': (f'FP_Decals/{_shape}_{_style}',),
            'options': {'layers': ({'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4,
                                    'tint': tuple(round(v * (0.6 if _style == 'hazard' else 0.8), 3) for v in _glow),
                                    'turn': _turn, 'pulse': build_firepit_decals.PULSE,
                                    'blp': f'FP_Decal_{_shape}_{_style}'},)}}
    for _w, _ms in enumerate(FIREPIT_WIND_UPS_MS):
        EFFECTS[f'FirepitTimer{_ms}_toxic_{_shape}'] = {
            'model': f'FP_Timer{_ms}_toxic_{_shape}', 'effect': 9145 + _w * 9 + _i,
            'shape': 'zone', 'textures': (f'FP_Decals/{_shape}_timer',),
            'options': {'layers': ({'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True,
                                    'blend': 2, 'tint': _timer, 'grow': (_ms, _shape.startswith('line')),
                                    'blp': f'FP_Decal_{_shape}_timer'},)}}
# Onyxia's bait pad (src/onyxia_raid.cpp GO_BAIT_BEACON, ClutchLook; build_firepit_decals.BEACON): "send the breath
# here", after retail's marker for a spot to bait a blow to. A dark violet pool, two vortices turning against each
# other (violet, cyan), a breathing cyan rim, and a beam of pink light standing on it with a cyan haze about its foot.
# A yard of radius (the server lays it at the pad's); effect 9244, display 11307 (patch_creatures.GAMEOBJECTS).
_rgb = lambda rgb, gain=1.0: tuple(round(v / 255.0 * gain, 3) for v in rgb)  # noqa: E731
EFFECTS['OnyxiaBaitBeacon'] = {
    'model': 'FP_OnyxiaBait', 'effect': 9244, 'shape': 'zone',
    'textures': ('FP_Decals/circle_fill', 'FP_Decals/beacon_vortex', 'FP_Decals/circle_glow', 'FP_Decals/circle_core',
                 'FP_Decals/beacon_beam'),
    'options': {'layers': (
        {'texture': 0, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 2, 'tint': _rgb((70, 22, 130)),
         'blp': 'FP_Decal_circle_fill'},
        {'texture': 1, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4,
         'tint': _rgb((176, 72, 255), 0.95), 'turn': -5.0, 'blp': 'FP_Beacon_vortex'},
        {'texture': 1, 'size': DECAL_SQUARE * 0.82, 'height': 0.0, 'over': True, 'blend': 4,
         'tint': _rgb((64, 220, 255), 0.7), 'turn': 8.0, 'blp': 'FP_Beacon_vortex'},
        {'texture': 2, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4, 'tint': _rgb((84, 226, 255)),
         'pulse': (1.2, 0.55), 'blp': 'FP_Decal_circle_glow'},
        {'texture': 3, 'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'blend': 4, 'tint': _rgb((222, 250, 255)),
         'blp': 'FP_Decal_circle_core'},
        {'texture': 4, 'size': 1.1, 'upright': (1.1, 2.2), 'height': 0.0, 'blend': 4, 'alpha': 0.45,
         'tint': _rgb((70, 214, 255)), 'turn': -6.0, 'blp': 'FP_Beacon_beam'},
        {'texture': 4, 'size': 0.5, 'upright': (0.5, 4.0), 'height': 0.0, 'blend': 4, 'tint': _rgb((255, 92, 222)),
         'pulse': (0.9, 0.6), 'turn': 3.0, 'blp': 'FP_Beacon_beam'},
        {'texture': 4, 'size': 0.16, 'upright': (0.16, 4.0), 'height': 0.0, 'blend': 4,
         'tint': _rgb((255, 228, 250)), 'blp': 'FP_Beacon_beam'})}}
# A line's pieces lie end to end, 2 yards apart: each cut to its length (and a cap past it on its end), so they meet
# at hard edges, not the textures' faded ones (blurred into dark seams at a distance).
for _key, _effect in EFFECTS.items():
    if _key.startswith('Firepit') and _key.endswith(('_line_mid', '_line_cap')):
        _span = (-1.0, 1.0) if _key.endswith('_line_mid') else (-1.0, DECAL_SQUARE / 2)
        for _layer in _effect['options']['layers']:
            _layer['x_range'] = _span
# The long lines (src/firepit.cpp LayLine): each one model, not pieces laid end to end. A line of an even number of
# yards of a 1 yard half-width (FIREPIT_LINES; the server picks the nearest and scales it to the line's half-width),
# drawn from its start (the model's origin) along +X: its start (line_start_*), its middle the strip repeating every
# 8 (line_strip_*, its texture's U running on past 1), its end (line_end<phase>_*, the phase where the strip stops).
# Red (danger) only. Outlines (effects 8200 on, displays 10600 on), their styles (runic, cracked, hazard, swirl:
# 8240 on, 10650 on, 33 a style) and timers growing across over each wind-up (8380 on, 10800 on, 33 a wind-up).
FIREPIT_LINES = tuple(range(6, 72, 2))
_S = DECAL_SQUARE / 2


def line_layers(length, part, **options):
    """A line's three pieces (start, middle, end) of one of its textures (part: fill, glow, core, timer, a style)."""
    phase = (length - 4) % 8
    pieces = ((f'line_start_{part}', (1 - _S, 2.0, 0.0, (1 + _S) / (2 * _S))),
              (f'line_strip_{part}', (2.0, length - 2.0, 0.0, (length - 4) / 8.0)),
              (f'line_end{phase}_{part}', (length - 2.0, length - 1 + _S, (_S - 1) / (2 * _S), 1.0)))
    return [{'size': DECAL_SQUARE, 'height': 0.0, 'over': True, 'quad': quad, 'blp': f'FP_{name}',
             'texture_name': f'FP_Decals/{name}', **options} for name, quad in pieces]


def line_effect(model, effect, layers):
    textures = []
    for layer in layers:
        name = layer.pop('texture_name')
        if name not in textures:
            textures.append(name)
        layer['texture'] = textures.index(name)
    return {'model': model, 'effect': effect, 'shape': 'zone', 'textures': tuple(textures),
            'options': {'layers': tuple(layers)}}


_fill, _timer, _core, _glow = (tuple(round(v / 255.0, 3) for v in c) for c in build_firepit_decals.RED)
for _i, _length in enumerate(FIREPIT_LINES):
    EFFECTS[f'FirepitLine{_length}'] = line_effect(
        f'FP_Line{_length}', 8200 + _i,
        line_layers(_length, 'fill', blend=2, tint=_fill)
        + line_layers(_length, 'glow', blend=4, tint=_glow, pulse=build_firepit_decals.PULSE)
        + line_layers(_length, 'core', blend=4, tint=_core))
    for _s, _style in enumerate(DECAL_STYLES):
        _scale = 0.6 if _style == 'hazard' else 0.8
        EFFECTS[f'FirepitLineStyle_{_style}{_length}'] = line_effect(
            f'FP_LineStyle_{_style}{_length}', 8240 + _s * 33 + _i,
            line_layers(_length, _style, blend=4, tint=tuple(round(v * _scale, 3) for v in _glow),
                        pulse=build_firepit_decals.PULSE))
    for _w, _ms in enumerate(FIREPIT_WIND_UPS_MS):
        EFFECTS[f'FirepitLineTimer{_ms}_{_length}'] = line_effect(
            f'FP_LineTimer{_ms}_{_length}', 8380 + _w * 33 + _i,
            line_layers(_length, 'timer', blend=2, tint=_timer, grow=(_ms, True)))
# Scarlet Benediction's abilities once in their bases' places (Verdant Embrace: Binding Heal or Divine Favor;
# Reversion: Renew; Dream Breath: Prayer of Healing; Spiritbloom: Greater Heal or Holy Light), each its base's copy and
# cost: all retired (Reversion and Spiritbloom by the three choices), kept for the server to take them back.
# Spiritbloom's heals (93397, 93422) are retired with it.
PRIEST_FAMILY, PALADIN_FAMILY = 6, 10
BINDING_HEAL_SPELL, RENEW_SPELL, PRAYER_OF_HEALING_SPELL, GREATER_HEAL_SPELL = 32546, 139, 596, 2060
CAST_2S, CAST_2_5S = 5, 19
for _id, _copy, _name, _icon, _text, _set, _target in (
        (93389, BINDING_HEAL_SPELL, 'Verdant Embrace', 'Ability_Evoker_VerdantEmbrace',
         'Leap to an ally and heal them for 350% of your spell power, Echoing them.',
         {'CastingTimeIndex': 1, 'RecoveryTime': 12000, 'RangeIndex': RANGE_30}, TARGET_UNIT_TARGET_ALLY),
        (93391, RENEW_SPELL, 'Reversion', 'Ability_Evoker_Reversion',
         'Heal an ally for 25% of your spell power every 2 sec for 12 sec, twice as often while they are below half '
         'health. Counts as Renew for Scarlet Benediction.', {'CastingTimeIndex': 1, 'DurationIndex': 0},
         TARGET_UNIT_TARGET_ALLY),
        (93393, PRAYER_OF_HEALING_SPELL, 'Dream Breath', 'Ability_Evoker_DreamBreath',
         'Breathe a 15 yard cone of life before you: up to 5 allies healed for 80% of your spell power and 30% more '
         'over 6 sec. With 5 Benediction, spends them: 4.5 times as much, and Echoes everyone it heals.',
         {'CastingTimeIndex': CAST_2S, 'RangeIndex': 1}, TARGET_UNIT_CASTER),
        (93396, GREATER_HEAL_SPELL, 'Spiritbloom', 'Ability_Evoker_Spiritbloom',
         'Heal an ally for 200% of your spell power and each of the 3 most injured allies within 15 yards for half '
         'of it. With 5 Benediction, the others are healed in full and the Crimson Burst still goes off.',
         {'CastingTimeIndex': CAST_2_5S},
         TARGET_UNIT_TARGET_ALLY)):
    SPELLS.append({'id': _id, 'copy': _copy, 'name': _name, 'icon': _icon, 'description': _text, 'tooltip': '',
                   'set': {**NO_FAMILY, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0, 'SpellVisual': 0, **_set},
                   'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1,
                                   'RealPointsPerLevel': 0.0, 'TargetA': _target, 'TargetB': 0}},
                   'clear': [2, 3]})
    SPELL_CLASSES[_id] = 'PRIEST'
ICONS += ['Ability_Evoker_VerdantEmbrace', 'Ability_Evoker_Reversion', 'Ability_Evoker_DreamBreath',
          'Ability_Evoker_Spiritbloom', 'Ability_Evoker_TemporalAnomaly', 'Spell_Holy_Restoration']
# Their looks (the Evoker's, above): Verdant Embrace's green life on the hands and blooming on the embraced; Reversion's
# clock-face burst and bronze glow; Dream Breath's breath gathering in the hands, its fan of tendrils before the Hero,
# the burst and glow on the healed; Spiritbloom's charge while it casts, its flash and bloom; Temporal Anomaly's
# bubble (the body it drifts as) and its shield landing; Stasis on the hands; an Echo the Dream Breath glow.
VISUALS.update({
    'VerdantEmbrace': {'copy': 32, 'id': 16811, 'clear': ('precast', 'impact', 'state'), 'kits': {
        'cast': (15750, {HANDS: 'VerdantEmbraceCast', 'sound': None})}},
    'VerdantEmbraceHeal': {'copy': 32, 'id': 16812, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15751, {KIT_BASE: 'VerdantEmbraceImpact', KIT_CHEST: 0})}},
    'ReversionHot': {'copy': 32, 'id': 16813, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (15752, {KIT_BASE: 'ReversionImpact', KIT_CHEST: 0}),
        'state': (15753, {KIT_BASE: 'ReversionState', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'DreamBreath': {'copy': 32, 'id': 16814, 'clear': ('impact', 'state'), 'kits': {
        'precast': (15754, {HANDS: 'DreamBreathHands', 'sound': None}),
        'cast': (15755, {KIT_BASE: 'DreamBreathCone', 'sound': None})}},
    'DreamBreathHeal': {'copy': 32, 'id': 16815, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15756, {KIT_BASE: 'DreamBreathImpact', KIT_CHEST: 0})}},
    'DreamBreathHot': {'copy': 32, 'id': 16816, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15757, {KIT_BASE: 'DreamBreathState', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'Spiritbloom': {'copy': 32, 'id': 16817, 'clear': ('impact', 'state'), 'kits': {
        'precast': (15758, {KIT_CHEST: 'SpiritbloomChannel', 'sound': None}),
        'cast': (15759, {HANDS: 'SpiritbloomCast', 'sound': None})}},
    'SpiritbloomHeal': {'copy': 32, 'id': 16818, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15760, {KIT_BASE: 'SpiritbloomImpact', KIT_CHEST: 0})}},
    'TemporalAnomalyForm': {'copy': 32, 'id': 16819, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15761, {KIT_BASE: 'TemporalAnomaly', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'TemporalAnomalyShield': {'copy': 32, 'id': 16820, 'clear': ('precast', 'cast', 'state'), 'kits': {
        'impact': (15762, {KIT_BASE: 'TemporalAnomalyImpact', KIT_CHEST: 0})}},
    'StasisState': {'copy': 32, 'id': 16821, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15763, {HANDS: 'TemporalAnomalyPrecast', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'ScarletEchoState': {'copy': 32, 'id': 16822, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15764, {KIT_BASE: 'DreamBreathState', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
})
for _spell in SPELLS:
    _key = {93389: 'VerdantEmbrace', 93393: 'DreamBreath', 93396: 'Spiritbloom'}.get(_spell['id'])
    if _key:
        _spell['visual'] = _key
SPELLS += [
    # Scarlet Benediction (its redesign: the Preservation Evoker's Echo; the abilities it teaches below).
    buff(93400, 'Rune of Scarlet Benediction', SCARLET_ICON,
         'Holy Shock, Power Word: Shield and Renew place an Echo on their target. Your next Holy Light, Flash of '
         'Light, Flash Heal or Greater Heal releases every Echo, healing each Echoed ally for 45% of it. Each release '
         'gives a Benediction; at 5, your next of those heals sets off a Crimson '
         'Burst.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    # 93416 (Scarlet Bloom), 93419 (Lingering Light), 93399 (Scarlet Bloom's heal), 96302 (Shielded Echo), 93392 and
    # 93423 (Reversion's heal over time): retired with their options by the three choices.
    heal(93417, 'Scarlet Echo', SCARLET_ICON, 'The Echo heals again.'),
    {**absorb(93418, 'Temporal Anomaly', 'Ability_Evoker_TemporalAnomaly', DURATION_8S),
     'visual': 'TemporalAnomalyShield'},
    {**shown(93386, 'Scarlet Echo', SCARLET_ICON,
             "Your caster's next Holy Light, Flash of Light, Flash Heal or Greater Heal heals you again.",
             DURATION_15S), 'visual': 'ScarletEchoState'},
    buff(93387, 'Benediction', 'Spell_Holy_Restoration',
         'At 5, your next Holy Light, Flash of Light, Flash Heal or Greater Heal releases a Crimson Burst.',
         DURATION_30S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=5),
    heal(93388, 'Crimson Burst', 'Spell_Holy_Restoration', 'The Benediction released.'),
    heal(96301, 'Echoing Shock', SCARLET_ICON, 'The Holy Shock echoes.'),
    {**heal(93390, 'Verdant Embrace', 'Ability_Evoker_VerdantEmbrace', ''), 'visual': 'VerdantEmbraceHeal'},
    {**heal(93394, 'Dream Breath', 'Ability_Evoker_DreamBreath', ''), 'visual': 'DreamBreathHeal'},
    periodic_heal(93395, 'Dream Breath', 'Ability_Evoker_DreamBreath', 'Healing every second.', DURATION_6S,
                  'DreamBreathHot'),
    {**look(93420, 'Temporal Anomaly', 'Ability_Evoker_TemporalAnomaly', 0), 'visual': 'TemporalAnomalyForm',
     'set': {**HIDDEN, 'DurationIndex': DURATION_INFINITE, 'RangeIndex': RANGE_VISION},
     'effects': {1: aura(AURA_DUMMY, 1, 0)}},
    # Stasis: Holy Light, Flash of Light, Flash Heal and Greater Heal instant, 2 casts (the server keeps the two in
    # step).
    {**family_mod(93398, 'Stasis', 'Ability_Evoker_TemporalAnomaly',
                  'Your next 2 Holy Light, Flash of Light, Flash Heal or Greater Heal are instant.', DURATION_10S,
                  PRIEST_FAMILY, (0x1800, 0, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -100),
     'visual': 'StasisState'},
    family_mod(93421, 'Stasis', 'Ability_Evoker_TemporalAnomaly',
               'Your next 2 Holy Light, Flash of Light, Flash Heal or Greater Heal are instant.', DURATION_10S,
               PALADIN_FAMILY, (0xC0000000, 0, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -100),
]
# Their heals are their bases' (the Priest's family: Binding Heal, Renew, Prayer of Healing), so the Hero's talents
# for them raise them (Spiritual Healing, Improved Renew, Divine Providence...), with the Hero's healing bonuses as
# the core applies them (the script's amounts are raw spell power).
for _spell in SPELLS:
    _flags = {93390: (0, 0x4, 0), 93394: (0x200, 0, 0), 93395: (0x200, 0, 0)}.get(_spell['id'])
    if _flags:
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': PRIEST_FAMILY, 'SpellFamilyFlags0': _flags[0],
                         'SpellFamilyFlags1': _flags[1], 'SpellFamilyFlags2': _flags[2], 'AttributesEx3': 0}
for _spell in SPELLS:
    if _spell['id'] in (93398, 93421):
        _spell['set'] = {**_spell['set'], 'ProcCharges': 2}
SPELLS += [
    # The Evergrove: Rejuvenation's extra stacks, each its own heal over time.
    buff(93425, 'Rune of the Evergrove', GROVE_ICON,
         'Rejuvenation stacks up to 3 times on one ally. Swiftmend heals more for each extra Rejuvenation and sends '
         'a stack seeking.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    *[{**periodic_heal(93441 + extra, name + ' Rejuvenation', 'Spell_Nature_Rejuvenation',
                       'Heals every 3 sec.', DURATION_15S)}
      for extra, name in enumerate(('Second', 'Third', 'Fourth'))],
    # 93444 (Grove Shelter) and 96303 (Blooming Ground): retired with their options by the three choices.
    heal(93445, 'Overgrowth', 'Ability_Druid_Flourish', 'The grove overflows.'),
    # Verdant Surge: the next Rejuvenation free (1 charge; the server adds its second stack).
    family_mod(96304, 'Verdant Surge', 'Spell_Nature_Rejuvenation',
               'Your next Rejuvenation costs no mana and adds 2 stacks.', DURATION_10S, DRUID_FAMILY, (0x10, 0, 0),
               AURA_ADD_PCT_MODIFIER, SPELLMOD_COST, -100),
    # Iron Reckoning.
    {**buff(93450, 'Rune of Iron Reckoning', IRON_ICON,
            'Each attack you block, dodge or parry gives Iron, and each Shield Slam 3. Shield Slam releases the Iron '
            'impact on its target and nearby enemies: 6% of your maximum health for each Iron, half that to the '
            'others, healing you for each enemy hit. Shield Block raises an Iron Bulwark.',
            DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
     # Its procs: melee attacks on the Hero (the script keeps the blocked).
     'procs': PROC_TAKEN_MELEE_ATTACKS},
    absorb(93466, 'Iron Bulwark', IRON_ICON, DURATION_4S),
    strike(93467, 'Iron Reckoning', IRON_ICON, PHYSICAL),
    dot(93468, 'Rending Impact', 'Ability_Gouge', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(93469, 'Rending Impact', 'Ability_Gouge', PHYSICAL),
    {**buff(93470, 'Shielded Advance', 'Ability_Warrior_ShieldWall', 'Movement speed increased by 20%.',
            DURATION_4S, {1: aura(AURA_MOD_INCREASE_SPEED, 20, 0)}), 'set': {**SHOWN, 'DurationIndex': DURATION_4S}},
    absorb(93471, 'Shielded Advance', 'Ability_Warrior_ShieldWall', DURATION_4S),
    heal(93472, 'Iron Mending', 'Ability_Warrior_ShieldWall', 'The bulwark mends you.'),
    strike(96305, 'Aftershock', IRON_ICON, PHYSICAL),
    harmful(96306, 'Iron Brand', IRON_ICON, "Taking 10% more damage from the warrior's Shield Slam.", DURATION_6S,
            aura(AURA_DUMMY, 1, 0), PHYSICAL),
    harmful(93473, 'Commanding Force', 'Ability_Warrior_ShieldWall', 'Damage dealt to the warrior reduced by 10%.',
            DURATION_6S, aura(AURA_DUMMY, 1, 0), PHYSICAL),
    # Its redesign (2026-12-30): the Iron held, a stack an Iron (10, Retaliation 14), spent by the Iron impact.
    buff(96310, 'Iron', IRON_ICON, 'Iron: your next Iron impact deals 6% of your maximum health for each.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=14),
]
for _spell in SPELLS:
    if 93441 <= _spell['id'] <= 93443:              # as Rejuvenation: every 3 sec
        _spell['effects'][1]['Amplitude'] = 3000
        _spell['tooltip'] = 'Heals every 3 sec.'
# ---- The rune rework's new runes (runes.cpp's sections of theirs; each one's doc in the rework's plans): 93750 the
# Sworn Aegis, 93780 the Ashen Pyre, 93810 the Silver Aegis, 93870 the Soul Reliquary, 93900 the Thousand Whispers,
# 93930 the Seraphic Form; each the rune, its 15 markers (+ slot * 5 + choice) and then its spells.
SWORN_ICON, PYRE_ICON, SILVER_ICON = ('Ability_Rune_SwornAegis', 'Ability_Rune_AshenPyre',
                                      'Ability_Rune_SilverAegis')
RELIQUARY_ICON, WHISPERS_ICON, SERAPH_ICON = ('Ability_Rune_SoulReliquary', 'Ability_Rune_ThousandWhispers',
                                              'Ability_Rune_SeraphicForm')
WARLOCK_FAMILY = 5
AURA_SPLIT_DAMAGE_PCT, AURA_ABILITY_PERIODIC_CRIT, SPELLMOD_CRITICAL_CHANCE = 81, 286, 7
DURATION_5MIN, DURATION_6S_SET = 5, 32
PROC_TAKEN_HITS = 0x8 | 0x20 | 0x80 | 0x200 | 0x20000 | 0x80000   # swings, melee, ranged and harmful spells, ticks
PROC_DONE_HEALS = 0x4000 | 0x40000                                 # helpful spells and their ticks
# The heals the Seraphic Form's Ascending Light makes critical: the Priest's (Flash Heal, Greater Heal, Renew, Prayer
# of Healing, Circle of Healing; Binding Heal, Prayer of Mending, Penance) and the Druid's (Rejuvenation, Healing
# Touch, Regrowth; Lifebloom, Swiftmend, Nourish, Wild Growth).
PRIEST_HEALS = (0x10001A40, 0x800024, 0)
DRUID_HEALS = (0x70, 0x6000012, 0)
EXTENDED_MODIFIERS_REWORK = [
    (93751, SWORN_ICON, [('Heavy Oath', "Martyr's Resolve", 'Shield of Grace', 'Many Hands',
                          'Returning Burden'),
                         ('Lasting Aegis', 'Bulwark of Faith', 'Shared Aegis', 'Renewed Aegis', "Avenger's Return"),
                         ('Oathbound', 'Vow of Shelter', 'Humbling Aegis', 'Sanctified Oath',
                          'Unbroken Vow')]),
    # The Ashen Pyre, three a slot since 2026-12-24 (its Catalog Layout): Dry Tinder, Fanned Flames, Smoldering
    # Brand, Updraft, Soul Ash and Ashen Brand retired (markers never worn).
    (93781, PYRE_ICON, [('Dry Tinder', 'Deep Pyre', 'Fanned Flames', 'Smoldering Brand', 'Roaring Pyre'),
                        ('Cataclysm', 'Wildfire', 'Updraft', 'Chaos Collapse', 'Rekindle'),
                        ('Smoldering Ash', 'Soul Ash', 'Rain of Ash', 'Kindled Soul', 'Ashen Brand')]),
    # Three a slot (runes.cpp's Layout): Layered Ward, Shared Ward, Deep Vigil, Echoing Vigil, Last Vigil and Wide
    # Nova are retired.
    (93811, SILVER_ICON, [('Tempered Ward', 'Hallowed Ward', 'Layered Ward', 'Shared Ward', 'Passing Ward'),
                          ('Steadfast Vigil', 'Deep Vigil', 'Echoing Vigil', 'Penitent Vigil', 'Last Vigil'),
                          ('Radiant Penance', 'Swift Penance', 'Mending Penance', 'Heart of the Nova',
                           'Wide Nova')]),
    (93871, RELIQUARY_ICON, [('Rending Shear', 'Searing Harvest', 'Death Harvest', 'Rekindled Souls',
                              'Thorned Harvest'),
                             ('Deep Reliquary', 'Ripened Souls', 'Soul Ward', 'Full Reliquary',
                              'Soul Shroud'),
                             ('Gorge', 'Lingering Feast', 'Volatile Souls', 'Bulwark of Souls', 'Spiked Feast')]),
    # The Thousand Whispers' 15 markers keep their places; three a slot, it plays nine of them (runes.cpp's Laid).
    # Retired with their options: Echoing Pain, Searing Whispers, Crashing Tide, Rising Tide, Wide Tide, Lingering
    # Madness.
    (93901, WHISPERS_ICON, [('Restless Whispers', 'Echoing Pain', 'Deep Flay', 'Searing Whispers',
                             'Insidious Whispers'),
                            ('Crashing Tide', 'Rising Tide', 'Tide of Pain', 'Undertow', 'Wide Tide'),
                            ('Contagion', 'Lingering Madness', 'Shadowy Apparitions', 'Deathly Silence',
                             'Echoing Madness')]),
    # Three a slot (runes.cpp's Layout): Searing Halo, Radiant Surge, Gathering Feathers, Sheltering Wings, Blinding
    # Flare and Lingering Flare are retired.
    (93931, SERAPH_ICON, [('Searing Halo', 'Radiant Surge', 'Afterglow', 'Gathering Feathers',
                           'Ascending Light'),
                          ('Wide Wings', "Guardian's Grace", 'Blessed Echo', 'Sheltering Wings', 'Radiant Presence'),
                          ('Blinding Flare', 'Ascension', 'Guardian Flare', 'Lingering Flare', 'Radiant Cascade')]),
]
SPELLS += [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                hidden=True)
           for first, icon, modifiers in EXTENDED_MODIFIERS_REWORK
           for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
# Searing Halo's marker (93931) once carried the Priest's heals' 5% more crit: retired with it by the three choices
# (its Druid half, 93959, stays for the server to take off).


def ally_buff(spell_id, name, icon, text, duration, effect):
    """An aura the script lays on an ally (the Oath, Guardian Flare)."""
    spell = buff(spell_id, name, icon, text, duration, {1: {**effect, 'TargetA': TARGET_UNIT_TARGET_ALLY}})
    spell['set'] = {**spell['set'], 'RangeIndex': RANGE_VISION}
    return spell


SPELLS += [
    # The Sworn Aegis.
    {**buff(93750, 'Rune of the Sworn Aegis', SWORN_ICON,
            "While Holy Shield is up, you take 10% of your party's damage. Damage you take fills your Burden; "
            "Avenger's Shield releases it as Holy damage and as Aegis Ward shields on you and your "
            'party.', DURATION_INFINITE,
            {1: aura(AURA_DUMMY, 1, 0)})},
    buff(93766, 'Burden', 'Spell_Holy_AvengersShield',
         'Burden: 1% of your maximum health a stack. Your next Avenger\'s Shield sets it loose as Aegis Wards.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=100),
    {**absorb(93767, 'Aegis Ward', 'Ability_Paladin_BlessedMending', DURATION_15S)},
    strike(93768, 'Aegis Strike', 'Spell_Holy_AvengersShield', HOLY, 7886, modifiers=True),
    ally_buff(93769, 'Oath', 'Spell_Holy_SealOfSacrifice', 'A Sworn Aegis takes 10% of your damage.', DURATION_3S,
              aura(AURA_SPLIT_DAMAGE_PCT, 10, ALL_SCHOOLS)),
    heal(93770, 'Unbroken Vow', 'Spell_Holy_AvengersShield', 'Your vow holds.'),
    harmful(93771, 'Humbling Aegis', 'INV_Shoulder_37', 'Deals less damage to the Sworn Aegis.', DURATION_6S,
            aura(AURA_DUMMY, 1, 0), HOLY),
    ally_buff(96402, 'Oathbound', SWORN_ICON, 'Damage taken reduced by 10% while your Aegis Ward holds.',
              DURATION_15S, aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -10, ALL_SCHOOLS)),
    # The Ashen Pyre.
    {**buff(93780, 'Rune of the Ashen Pyre', PYRE_ICON,
            'Immolate raises a Pyre on its target; Incinerate and Shadow Bolt on that enemy add Cinders that make it '
            'burn. Conflagrate collapses it in a burst of fire, stronger for each Cinder.',
            DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)})},
    harmful(93796, 'Pyre', 'Spell_Fire_Immolation', 'Cinders burn here; Conflagrate collapses them.', DURATION_15S,
            aura(AURA_DUMMY, 1, 0), FIRE),
    strike(93797, 'Pyre', 'Spell_Fire_Immolation', FIRE, 46),
    strike(93798, 'Pyre Collapse', 'Spell_Fire_Fireball', FIRE, 5199),
    dot(93799, 'Smoldering Ash', 'Spell_Fire_Incinerate', FIRE, DURATION_6S, 'Fire damage every second.'),
    strike(93800, 'Smoldering Ash', 'Spell_Fire_Incinerate', FIRE),
    {**{key: value for key, value in ground(93801, 'Rain of Ash', 'Spell_Shadow_RainOfFire', None,
                                            DURATION_6S).items() if key != 'visual'}},
    strike(93802, 'Rain of Ash', 'Spell_Shadow_RainOfFire', FIRE),
    {**buff(93803, 'Kindled Soul', 'Spell_Fire_Fireball02', 'Fire damage increased.', DURATION_10S,
            {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 4, FIRE)})},
    # 93804 (Updraft) and 93805 (Soul Ash): retired with their options, kept defined, never cast.
    family_mod(93804, 'Updraft', 'Spell_Fire_Incinerate', 'Your next 3 Incinerates or Shadow Bolts cast 30% faster.',
               DURATION_15S, WARLOCK_FAMILY, (0x1, 0x40, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -30),
    family_mod(93805, 'Soul Ash', 'Spell_Fire_Fireball02', 'Your next Soul Fire casts faster.', DURATION_10S,
               WARLOCK_FAMILY, (0, 0x80, 0), AURA_ADD_FLAT_MODIFIER, SPELLMOD_CASTING_TIME, -1200),
    look(93806, 'Pyre Collapse', 'Spell_Fire_Fireball', 5423),
    # The Silver Aegis.
    {**buff(93810, 'Rune of the Silver Aegis', SILVER_ICON,
            'Power Word: Shield also gives a Silver Ward. Each of your shields that breaks gives a Vigil; Penance on '
            'an ally spends them in a Silver Nova that shields that ally and the 4 allies nearest '
            'it.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)})},
    absorb(93826, 'Silver Ward', 'Spell_Holy_DevineAegis', DURATION_15S),
    buff(93827, 'Vigil', 'Spell_Holy_PowerWordShield', 'Your next Penance spends every Vigil in a Silver Nova.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=10),
    look(93828, 'Silver Nova', 'Spell_Holy_HolyNova', 3643),
    heal(93829, 'Hallowed Ward', 'Spell_Holy_DevineAegis', 'The broken ward heals you.'),
    heal(93830, 'Mending Penance', 'Spell_Holy_Penance', 'The nova heals you.'),
    # The Soul Reliquary.
    {**buff(93870, 'Rune of the Soul Reliquary', RELIQUARY_ICON,
            'Shear and Immolation Aura shatter Soul Fragments from your enemies; up to 10 circle you. Soul Cleave '
            'consumes them all, each healing you for 6% of your maximum health; Demon Spikes, Spirit Bomb and Soul '
            'Barrier spend them too.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)})},
    buff(93886, 'Soul Fragments', 'Spell_Shadow_SoulGem',
         'Souls circle you. Soul Cleave, Demon Spikes, Spirit Bomb and Soul Barrier consume them.', DURATION_30S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=15),
    {**heal(93887, 'Soul Fragment', 'Spell_Shadow_SoulGem', 'A soul consumed.')},
    strike(93888, 'Soul Burst', 'Spell_Shadow_SoulGem', FIRE, modifiers=True),
    absorb(93889, 'Soul Barrier', 'Spell_Shadow_SoulGem', DURATION_12S),
    absorb(93890, 'Soul Shroud', 'Spell_Shadow_SoulGem', DURATION_10S),        # retired with its option
    {**periodic_heal(93891, 'Lingering Feast', 'Spell_Shadow_SoulGem', 'Healing every 2 sec.', DURATION_6S),
     'tooltip': 'Healing every 2 sec.'},
    # Soul Ward: retired with its option (the server still clears it).
    {**buff(93892, 'Soul Ward', 'Spell_Shadow_AntiShadow', 'Damage taken reduced by 5%.', DURATION_INFINITE,
            {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -5, ALL_SCHOOLS)})},
    # The Thousand Whispers.
    {**buff(93900, 'Rune of the Thousand Whispers', WHISPERS_ICON,
            'Each tick of your Shadow Word: Pain, Mind Sear or Mind Flay adds a Whisper to the enemy; each makes it '
            'take 3% more of your Shadow damage. At 10 its mind Breaks: Psychic Shatter deals 125% of your Shadow '
            'spell power and 3 Whispers leap to each enemy within 10 yards. Mind Blast '
            'strikes with their Whispers and adds 3 to every enemy within 10 yards; Shadow Word: Death spends them '
            'all in a Final Whisper.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)})},
    harmful(93916, 'Whisper', 'Spell_Shadow_MindShear',
            'Takes 3% more Shadow damage from its priest for each Whisper. At 10 the mind Breaks.',
            DURATION_20S, aura(AURA_DUMMY, 1, 0), SHADOW),
    strike(93917, 'Psychic Tide', 'Spell_Shadow_PsychicScream', SHADOW, 3057),
    look(93918, 'Psychic Tide', 'Spell_Shadow_PsychicScream', 247),
    # 93919-93920 (Lingering Madness and its tick): retired with it (three choices a slot).
    missile(93921, 'Shadowy Apparition', 'Spell_Shadow_Dispersion', SHADOW, 64, 20.0),
    strike(93922, 'Echoing Madness', 'Spell_Shadow_PsychicScream', SHADOW, 3057),
    harmful(93923, 'Undertow', 'Spell_Shadow_ShadowWordPain', 'Takes 10% more Shadow damage from its priest.',
            DURATION_8S, aura(AURA_DUMMY, 1, 0), SHADOW),
    strike(93924, 'Psychic Shatter', 'Spell_Shadow_PsychicScream', SHADOW, 3057),
    # 93925 (Searing Whispers' half tick): retired with it.
    strike(93926, 'Final Whisper', 'Spell_Shadow_DemonicFortitude', SHADOW, VISUAL_MIND_BLAST),
    harmful(93927, 'Broken Mind', 'Spell_Shadow_PsychicScream', 'Its mind cannot Break again yet.', DURATION_6S,
            aura(AURA_DUMMY, 1, 0), SHADOW),
    # The Seraphic Form.
    {**buff(93930, 'Rune of the Seraphic Form', SERAPH_ICON,
            'Your healing is 15% more effective. Your critical heals spill onto nearby allies and give Radiance (up '
            'to 5); Seraphic Flare spends it to heal your target and the 4 allies nearest it.', DURATION_INFINITE,
            {1: aura(AURA_DUMMY, 1, 0), 2: aura(AURA_MOD_HEALING_DONE_PERCENT, 15, ALL_SCHOOLS)})},
    action(93946, 'Seraphic Flare', 'Spell_Holy_GuardianSpirit',
           'Spend your Radiance: your target and the 4 injured allies nearest it are healed for 30% of your spell '
           'power for each Radiance. Needs 1 Radiance.', 0, TARGET_UNIT_TARGET_ALLY, RANGE_40),
    buff(93947, 'Radiance', 'Spell_Holy_GuardianSpirit', 'Seraphic Flare spends your Radiance.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=5),
    heal(93948, 'Wings of the Light', 'Spell_Holy_HolyNova', 'Holy energy bursts from a critical heal.'),
    heal(93949, "Guardian's Blessing", 'Spell_Shaman_AncestralAwakening', 'The seraph blesses you.'),
    heal(93950, 'Divine Presence', 'Spell_Holy_InnerFire', 'The seraph watches over you.'),
    buff(93951, 'Guardian Seraph recharging', 'Spell_Holy_GuardianSpirit',
         'Guardian Seraph saves no one again until this ends.', DURATION_5MIN, {1: aura(AURA_DUMMY, 1, 0)}),
    ally_buff(93952, 'Guardian Flare', 'Spell_Holy_GuardianSpirit',
              'Healing received from the seraph increased by 40%.', DURATION_10S, aura(AURA_DUMMY, 1, 0)),
    action(93953, 'Seraphic Form', 'Ability_Druid_TreeofLife',
           'Change the seraph\'s look: wings of light, the Tree of Life, or none.', 0),
    look(93954, 'Seraphic Flare', 'Spell_Holy_CircleOfRenewal', 8253),
    heal(93955, 'Seraphic Flare', 'Spell_Holy_GuardianSpirit', ''),
    heal(93956, 'Guardian Seraph', 'Spell_Holy_GuardianSpirit', 'The seraph saves you.'),
    buff(93957, 'Seraphic Wings', SERAPH_ICON, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, hidden=True),
    buff(93958, 'Seraphic Tree', 'Ability_Druid_TreeofLife', '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
         hidden=True),
    {**buff(93959, 'Searing Halo', SERAPH_ICON, '', DURATION_INFINITE,
            {1: {**aura(AURA_ADD_FLAT_MODIFIER, 5, SPELLMOD_CRITICAL_CHANCE), 'Mask': DRUID_HEALS}}, hidden=True)},
    # Its options' own (96403 on): Afterglow and Blessed Echo (their ticks set by the script), Guardian's Grace's
    # shield, Ascending Light's next critical heal (the Priest's heals, the Druid's). 96405 (Lingering Flare): retired
    # with its option by the three choices.
    periodic_heal(96403, 'Afterglow', 'Spell_Holy_GuardianSpirit', 'The seraph\'s light lingers.', DURATION_3S),
    periodic_heal(96404, 'Blessed Echo', 'Spell_Shaman_AncestralAwakening', 'The seraph\'s blessing lingers.',
                  DURATION_6S),
    absorb(96406, "Guardian's Grace", 'Spell_Holy_GuardianSpirit', DURATION_6S),
    buff(96407, 'Ascending Light', SERAPH_ICON, 'Your next heal is a critical heal.', DURATION_INFINITE,
         {1: {**aura(AURA_ADD_FLAT_MODIFIER, 100, SPELLMOD_CRITICAL_CHANCE), 'Mask': PRIEST_HEALS}}),
    buff(96408, 'Ascending Light', SERAPH_ICON, 'Your next heal is a critical heal.', DURATION_INFINITE,
         {1: {**aura(AURA_ADD_FLAT_MODIFIER, 100, SPELLMOD_CRITICAL_CHANCE), 'Mask': DRUID_HEALS}}),
]
SPELL_CLASSES.update({93946: 'PRIEST', 93953: 'DRUID'})
for _spell in SPELLS:
    _id = _spell['id']
    if _id in (93959, 96408):
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': DRUID_FAMILY}
    if _id == 96407:
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': PRIEST_FAMILY}
    # The runes' procs: the Sworn Aegis what its Hero takes, the Seraphic Form the Hero's heals and their ticks (its
    # crits). (The Ashen Pyre's, Dry Tinder's crits, retired with it.)
    _procs = {93750: PROC_TAKEN_HITS, 93930: PROC_DONE_HEALS}.get(_id)
    if _procs:
        _spell['set'] = {**_spell['set'], 'ProcFlags': _procs, 'ProcChance': 101}
    if _id in (93796, 93916):                       # a stack a Cinder (Deep Pyre 7), a Whisper (Restless 15)
        _spell['set'] = {**_spell['set'], 'StackAmount': 8 if _id == 93796 else 15}
    if _id == 93891:                                # Lingering Feast: 3 ticks over 6 sec
        _spell['effects'][1]['Amplitude'] = 2000
    # The rune's own heals that never crit (Wings, the Blessing, Divine Presence and the Flare roll their own),
    # the fragments' heal.
    if _id in (93887, 93948, 93949, 93950, 93955, 93956):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    if _id in (93804, 93805):                       # Updraft 3 casts, Soul Ash 1
        _spell['set'] = {**_spell['set'], 'ProcCharges': 3 if _id == 93804 else 1}
# Their looks: Blizzard's (Immolate's flames on the Pyre, Conflagrate's impact, Hellfire's ring, Rain of Fire's
# ground; Divine Aegis on the Silver Ward, Holy Nova's ring; Sacred Shield on the Aegis Ward, Avenger's Shield's gold;
# Psychic Scream's nova and Mind Blast's impact; Avenging Wrath's wings on the seraph, Circle of Healing's ring,
# Ancestral Awakening's spirit; the soul gem's shadow; the Soul Fragments' circling souls, visual 17046, below).
for _visual, _ids in ((46, (93796,)), (10379, (93801,)), (10895, (93826,)), (11956, (93767,)),
                      (784, (93827,)), (3077, (93770, 93829, 93830, 93887, 93948, 93950, 93955)),
                      (12114, (93949, 93951, 93952, 93956)), (7880, (93957,)), (8253, (93947,)),
                      (3582, (93916,)), (785, (93923, 93771)), (2736, (93803, 93804, 93805)),
                      (17046, (93886,)), (343, (93889, 93890, 93892)), (32, (93891,)), (299, (93769,)),
                      (5620, (93766,))):
    for _spell in SPELLS:
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
# The runes' own spells the scripts cast land wherever their target stands: no facing it (the copies of Exorcism,
# Lightning Bolt... needed their caster to face the target, so the Paragon's aura hurt only what stood before the
# Hero, and every other rune's strikes behind them failed). Those a Hero casts (SPELL_CLASSES) keep it.
for _spell in SPELLS:
    if _spell['id'] not in SPELL_CLASSES:
        _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
for _spell in SPELLS:
    # the new runes' own auras: hidden as every rune's
    if _spell['id'] in (93300, 93325, 93360, 93400, 93425, 93450, 93750, 93780, 93810, 93870, 93900, 93930):
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
# ---- The Rune of the Infernal Bastion (94830 on; runes.cpp's Infernal Bastion section) ---------------------------
# Its modifier markers (94831 + slot x 5 + choice; runes.cpp's Layout shows 9 of them, the cut ones hidden and
# unused), the Embers on the Hero (Molten Armor's orange glow), the brand on
# each enemy (Fiery Brand's own look), its burn, Searing Skin, Molten Bulwark, Cauterize and the brand's leap. Its
# aura hears the melee attacks on the Hero (spell_proc has the rest of its rule). Its icon: the user's painting; the
# rest Blizzard's and the Demon Hunter's own (the rune's icon joins ICONS last, at the end of this file).
BASTION_ICON = 'Ability_Rune_InfernalBastion'
BASTION_MODIFIERS = [('Stoked Aura', 'Banked Coals', 'Searing Skin', 'Fanned Embers', 'Smoldering Coals'),
                     ('Wide Brand', 'Searing Brand', 'Brand of Ruin', 'Spreading Brand', 'Aura Brand'),
                     ('Molten Bulwark', 'Cauterize', 'Smoldering Retreat', 'Brand Wall', 'Blazing Bastion')]
VISUAL_MOLTEN_ARMOR, VISUAL_FIRE_WARD = 7757, 290
PROC_TAKEN_MELEE = 0x8 | 0x20                       # swings and melee abilities on the Hero
BASTION_SPELLS = [buff(94831 + slot * 5 + choice, name, BASTION_ICON, '', DURATION_INFINITE,
                       {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                  for slot, names in enumerate(BASTION_MODIFIERS) for choice, name in enumerate(names)]
BASTION_SPELLS += [
    {**buff(94830, 'Rune of the Infernal Bastion', BASTION_ICON,
            'While Immolation Aura burns, each melee attack an enemy lands on you, or that you dodge or parry, adds '
            'an Ember (up to 10). Each Ember: 1% less damage taken. Fiery Brand spends them all to brand its target '
            'and one more enemy for every 2 Embers: branded enemies deal you 30% less damage and burn.',
            DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
     'procs': PROC_TAKEN_MELEE},
    {**buff(94846, 'Embers', 'Spell_Fire_Fire',
            'Damage taken reduced by 1% for each Ember (1.5% with Blazing Bastion). Your next Fiery Brand spends them '
            'all.', DURATION_20S,
            {1: aura(AURA_DUMMY, 1, 0)}, stacks=20),
     'set': {**SHOWN, 'DurationIndex': DURATION_20S, 'StackAmount': 20, 'SpellVisual': VISUAL_MOLTEN_ARMOR}},
    harmful(94847, 'Infernal Brand', 'Ability_DemonHunter_FieryBrand',
            'Branded: deals the demon hunter 30% less damage, and burns every second.', DURATION_10S,
            {**aura(AURA_PERIODIC_DUMMY, 1, 0), 'Amplitude': 1000}, FIRE, key='FieryBrand'),
    strike(94848, 'Infernal Brand', 'Ability_DemonHunter_FieryBrand', FIRE),
    strike(94849, 'Searing Skin', 'Spell_Fire_Fire', FIRE, VISUAL_FIRE_BLAST),   # retired with its option
    {**absorb(94850, 'Molten Bulwark', 'Spell_Fire_Fire', DURATION_8S)},
    {**heal(94851, 'Cauterize', 'Spell_Fire_Incinerate', 'The brand sears your wounds shut.')},
    {**look(94852, 'Infernal Brand', 'Ability_DemonHunter_FieryBrand', 0, TARGET_UNIT_TARGET_ANY),
     'visual': 'FieryBrand'},
]
for _spell in BASTION_SPELLS:
    if _spell['id'] == 94830:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _spell['id'] == 94850:
        _spell['set'] = {**_spell['set'], 'SpellVisual': VISUAL_FIRE_WARD}
    if _spell['id'] in (94848, 94851):              # the brand's seconds and the heal never crit
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    if 'procs' in _spell:
        _spell['set'] = {**_spell['set'], 'ProcFlags': _spell.pop('procs'), 'ProcChance': 101}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += BASTION_SPELLS
for _spell in SPELLS:
    if _spell['id'] in (93015, 93065, 93117, 93216, 93217, 93219, 93220, 93291):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
for _spell in SPELLS:                               # the runes' procs (spell_proc has their rules)
    if 'procs' in _spell:
        _spell['set'] = {**_spell['set'], 'ProcFlags': _spell.pop('procs'), 'ProcChance': 101}
for _spell in SPELLS:
    if _spell['id'] in (91885, 91886, 91912, 91914, 95462):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
for _spell in SPELLS:
    if _spell['id'] in (91615, 91619, 91636, 91257, 91258, 91736, 91737,
                        91738, 91740, 91761, 91762, 91786, 91787, 91788, 91837, 91838, 91840, 91860, 91861, 91862,
                        91863):
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
# Blizzard's own looks for the runes' spells that had none (SpellVisual ids of existing spells; no new art):
# hits by school, damage and healing over time, slows, marks on enemies and buffs on the Hero.
BORROWED_VISUALS = {
    6: (91183, 91307, 91408, 91427, 91446, 91508, 91841),  # Sprint: speed
    32: (90794, 90813),  # Rejuvenation: Nature heals over time
    68: (90736, 90777, 91184),  # Earthbind: slows
    128: (90895, 91176),  # Holy Shock: Holy hits
    143: (91173, 91248),  # Fire Blast: Fire hits
    250: (90862, 90983, 91384, 91911),  # Rupture: bleeds
    556: (90866,),  # Hamstring: a physical slow
    785: (90986, 91179, 91480, 91486, 91487),  # Curse of the Elements: shadowy marks
    1263: (91302, 91325),  # Moonfire: Arcane damage over time
    # Clearcasting: empowerments
    2736: (90987, 91180, 91227, 91304, 91305, 91306, 91327, 91328, 91381, 91386, 91428, 91448,
            91463, 91468, 91742, 91743, 91744, 91835, 91836, 91839, 91843, 91844, 91865,
            91887, 91888, 91913, 91915, 93090, 93095, 93269, 93293),
    3057: (91175,),  # Mind Blast: Shadow hits
    3077: (90865, 90926, 91178),  # Flash Heal: heals
    3239: (90733, 91308, 91322, 91760, 91764, 91910, 93290),  # Hunter's Mark: marks
    3444: (91919, 93218),  # Earth Shock: Nature hits (Grounding Echo's shock)
    3445: (91405, 91421, 91423, 91635),  # Flame Shock: Fire damage over time
    4599: (91182,),  # Death Wish: damage done
    5119: (91132, 91171, 91177, 93015),  # Hemorrhage: physical hits
    7660: (91321,),  # Stormstrike: Nature marks
    7906: (91174,),  # Ice Lance: Frost hits
    8629: (91735, 91739),  # Corruption: Shadow damage over time
    11956: (90735, 91502, 91540),  # Sacred Shield: defences
    # Chains of Ice: Frost marks, slows and damage over time
    12328: (91226, 91441, 91444, 91447, 91470, 91472, 91474, 91505, 91763, 91810, 91811),
    12994: (93190,),  # Riptide: the Wellspring
    13635: (91172,),  # Arcane hits
}
# The updated compendium's new runes: Haunt for the Rift, Frost Strike for the blade, Frost Trap for the field.
BORROWED_VISUALS.update({
    10731: (93316,),  # Haunt: the Hungering Rift on its host
    11612: (93342,),  # Frost Strike: Rimeblade
    # Howling North's gale: a whirl of driven snow about each marked enemy (Snow Storm State), Arctic Winds' icy
    # gust for its tick, Howling Blast's frost burst for the storm, the icy winds about the Hero (Icy Winds).
    12018: (93341,),
    11378: (93350,),
    11617: (93349,),
    11151: (93354,),
    3759: (93344,),  # Frost Trap: the Northern Field
})
for _visual, _ids in ((3057, (93317, 93322, 93324)), (7906, (93343, 93347)), (8629, (93318,)),
                      (12328, (93346, 93351)), (3179, (93381,)),
                      (6, (93353,)), (3239, (93378,)), (5119, (93379,)), (13635, (93380,)), (2736, (93384,)),
                      (3077, (93417, 93445, 93472)), (11956, (93418, 93466, 93471)),
                      (32, (93441, 93442, 93443)), (5119, (93467,)), (250, (93468,)), (6, (93470,))):
    BORROWED_VISUALS[_visual] = tuple(BORROWED_VISUALS.get(_visual, ())) + _ids
for _spell in SPELLS:
    for _visual, _ids in BORROWED_VISUALS.items():
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
ICONS += [SCARLET_ICON, GROVE_ICON, IRON_ICON, 'Spell_Nature_ProtectionformNature', 'Ability_Druid_Flourish',
          'Ability_Warrior_ShieldWall', 'Spell_Nature_Rejuvenation', 'Spell_Holy_PowerWordShield']
ICONS += [RIFT_ICON, NORTH_ICON, TRUESHOT_ICON, 'Spell_Shadow_Twilight', 'Ability_TrueShot',
          'Spell_DeathKnight_EmpowerRuneBlade2', 'Spell_Arcane_Blast',
          'Ability_Hunter_SteadyShot', 'Spell_Frost_ArcticWinds', 'Ability_Hunter_SniperShot',
          'Spell_Frost_ChillingBlast', 'Spell_Shadow_LifeDrain02', 'Spell_Fire_Immolation', 'Inv_Staff_15',
          'Inv_Misc_Horn_02', 'Spell_Shadow_DeathAndDecay', 'Spell_Deathknight_Butcher2', 'Ability_Hunter_Quickshot',
          'Spell_Frost_Stun', 'Ability_Hunter_MendPet', 'Ability_TheBlackArrow']
ICONS += ['Spell_Nature_InsectSwarm', 'Spell_Fire_SoulBurn', 'Spell_Fire_FireArmor', 'Spell_Arcane_Arcane04',
          'Spell_Nature_WispSplode', 'Spell_Nature_Lightning', 'Spell_Nature_LightningShield',
          'Spell_Shadow_AbominationExplosion', 'Spell_Frost_ChillingBlast', 'Ability_Hunter_SniperShot',
          'Ability_Gouge', 'Spell_Shadow_ShadowWordPain', 'Spell_Shadow_ShadowBolt', 'Spell_Nature_StarFall',
          'Spell_DeathKnight_IceTouch', 'Spell_Fire_FlameShock', 'Spell_Holy_Renew', 'Ability_Rogue_FindWeakness',
          'Spell_Nature_Moonglow', 'Ability_Hunter_Pet_Owl', 'Spell_Frost_FrostBolt02', 'Spell_Frost_FrostArmor',
          'Spell_Frost_IceShard', 'Spell_Frost_IceStorm', 'Ability_Rogue_SabreSlash', 'Spell_Fire_Fireball',
          'Spell_Frost_FrostShock', 'Ability_Rogue_Sprint', 'Spell_Arcane_StarFire', 'Spell_Fire_Incinerate',
          'Spell_Fire_Burnout', 'Spell_Fire_SelfDestruct', 'Spell_Nature_Rejuvenation', 'Ability_Druid_Disembowel',
          PISTOL_ICON, 'Ability_Druid_Mangle2', 'Ability_Druid_Maul', 'Spell_Nature_EarthShock',
          'Spell_Nature_ThunderClap', 'Ability_Druid_ChallangingRoar', 'Spell_Frost_ArcticWinds',
          'Spell_Nature_SkinofEarth', 'Spell_Holy_SearingLight', 'Spell_Deathknight_BloodPresence',
          'Spell_Holy_InnerFire', 'Spell_Shadow_DeathCoil', 'Spell_Holy_RighteousFury',
          'Ability_Paladin_ShieldofVengeance']


# ---- The new runes (93600 on: 30 ids a rune by its number, 93600 + (rune - 55) x 30): the aura, the 15 markers, the
# spells (src/runes.cpp's striker runes). Each its own icon (icons/spells/).
TEMPO_ICON, HOST_ICON, GLAIVE_ICON = ('Ability_Rune_CrimsonTempo', 'Ability_Rune_FesteringHost',
                                      'Ability_Rune_ReturningGlaive')
CONDEMNED_ICON, VERDICT_ICON, DRAGON_ICON = ('Ability_Rune_Condemned', 'Ability_Rune_FinalVerdict',
                                             'Ability_Rune_RisingDragon')
STRIKER_MODIFIERS = [
    # The Crimson Tempo, three a slot (2026-12-24): Fifth Beat, Sweeping Rhythm, Bloodied Crescendo, Battle Trance,
    # Second Wind and Accelerando retired (their hidden markers kept, never reused).
    (93601, TEMPO_ICON, [('Quickened Tempo', 'Forgiving Rhythm', 'Fifth Beat', 'Rending Beat', 'Sweeping Rhythm'),
                         ('Thundering Crescendo', 'Bloodied Crescendo', "Executioner's Crescendo",
                          'Rolling Thunder', 'Overpowering Crescendo'),
                         ('Battle Trance', 'Second Wind', 'Lingering Tempo', 'Accelerando', 'Victorious Cadence')]),
    # The Festering Host, three a slot (2026-12-24): Enduring Ghouls, Gluttonous Feast, Grave Feast, Frenzied Feast,
    # Ebon Plague and Restless Legion retired (their hidden markers kept, never reused).
    (93631, HOST_ICON, [('Swollen Ghouls', 'Shambling Horde', 'Enduring Ghouls', 'Gnawing Ghouls', 'Plagueborn'),
                        ('Gluttonous Feast', 'Corpse Echo', 'Bursting Feast', 'Runic Feast', 'Grave Feast'),
                        ('Endless Frenzy', 'Frenzied Feast', 'Plague Volley', 'Ebon Plague', 'Restless Legion')]),
    # The Returning Glaive's, three a slot since 2026-12-24 (runes.cpp's Layout): Searing Anchor, Dancing Anchor,
    # Hungering Glaive, Glaive Momentum, Blurred Catch and Glaive Frenzy retired (their markers never worn).
    (93661, GLAIVE_ICON, [('Deep Anchor', 'Twin Glaives', 'Searing Anchor', 'Dancing Anchor', 'Barbed Anchor'),
                          ('Wide Recall', 'Rending Recall', 'Ricochet Recall', 'Shattering Recall', 'Whetted Edge'),
                          ('Hungering Glaive', 'Glaive Momentum', 'Blurred Catch', 'Rebound Throw',
                           'Glaive Frenzy')]),
    # The Condemned's, three a slot since 2026-12-24 (runes.cpp's Layout): Twin Gallows and Bloodbath new in Deep
    # Cuts' and Rending Cuts' markers (93691, 93693); Measured Slam, Headsman's Due, Blood Price, Grim Resolve, Open
    # Wounds and Bloodsworn Oath retired (their markers never worn).
    (93691, CONDEMNED_ICON, [('Twin Gallows', 'Patient Blade', 'Bloodbath', 'Measured Slam', 'Cruel Strikes'),
                             ('Heavy Sentence', 'Public Execution', 'Bleeding Sentence', "Headsman's Due",
                              'Final Sentence'),
                             ('Blood Price', 'Grim Resolve', 'Open Wounds', 'Bloodsworn Oath', 'Wrathful Oath')]),
    # The Final Verdict's, three a slot since 2026-12-24 (runes.cpp's Layout): Consecrated Verdict new in Sentence's
    # marker (93731); Exorcist Zeal, Hammer's Fervor, Heavy Hammer, Final Judgement, Burning Sentence and Zealous
    # Momentum retired (their markers never worn).
    (93721, VERDICT_ICON, [('Fervent Strikes', 'Exorcist Zeal', "Hammer's Fervor", 'Storm of Zeal',
                            'Swift Judgement'),
                           ('Heavy Hammer', 'Echoing Verdict', 'Storm Verdict', 'Exorcist Verdict',
                            'Crusader Verdict'),
                           ('Consecrated Verdict', 'Final Judgement', 'Burning Sentence', 'Zealous Momentum',
                            "Hammer's Sentence")]),
    # The Rising Dragon laid out in three choices (2026-12-24): Crane Flow, Greater Dragon, Twin Dragons, Blackout
    # Strike (93860 with it), Dragon Combo and Ancient Dragon retired; Dragon Scales takes Blackout Combo's marker.
    (93841, DRAGON_ICON, [('Tiger Flow', 'Dragon Scales', 'Fists of the Dragon', 'Crane Flow', 'Unbroken Flow'),
                          ('Greater Dragon', 'Twin Dragons', 'Coiling Dragon', "Dragon's Breath", "Serpent's Wake"),
                          ("Dragon's Spirit", 'Inner Peace', 'Blackout Strike', 'Dragon Combo', 'Ancient Dragon')]),
]
STRIKER_SPELLS = [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                       hidden=True)
                  for first, icon, modifiers in STRIKER_MODIFIERS
                  for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
AURA_ADD_FLAT_MODIFIER_, SPELLMOD_COOLDOWN, AURA_MOD_STUN = 107, 11, 12
DMG_CLASS_MELEE_STRIKE = 2
MONK_FAMILY = 16
JUDGEMENT_FLAGS, EXORCISM_FLAGS = (0x800000, 0, 0x8), (0, 0x2, 0)
WINDWALKER_FLAGS = 0xFF8000                          # Tiger Palm to Whirling Dragon Punch's strikes (patch_monk.py)


def melee_strike(spell_id, name, icon, school, visual=0):
    """A strike of the script's amount that is a melee blow: the Hero's melee crit, crits doubling."""
    spell = strike(spell_id, name, icon, school, visual)
    spell['set'] = {**spell['set'], 'DmgClass': DMG_CLASS_MELEE_STRIKE}
    return spell


def stacked(spell_id, name, icon, text, duration, effect, stacks):
    return buff(spell_id, name, icon, text, duration, {1: effect}, stacks=stacks)


STRIKER_SPELLS += [
    # The Crimson Tempo.
    buff(93600, 'Rune of the Crimson Tempo', TEMPO_ICON,
         'Mortal Strike or Bloodthirst opens a Tempo; each different melee ability in it adds a Beat (5% Physical '
         'damage each). At 4 Beats, your next Mortal Strike or Bloodthirst is a Crescendo that deals 150% more and '
         'sends a Wave through nearby enemies.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    stacked(93616, 'Beat', 'Ability_Warrior_BattleShout', 'Physical damage done increased by 5% a Beat.',
            DURATION_10S, aura(AURA_MOD_DAMAGE_PERCENT_DONE, 5, PHYSICAL), 5),
    look(93617, 'Lost Beat', TEMPO_ICON, 0),
    strike(93618, 'Crescendo Wave', TEMPO_ICON, PHYSICAL, VISUAL_SHOCKWAVE, modifiers=True),
    # 93619-93622: Bloodied Crescendo's, Sweeping Rhythm's and Second Wind's, retired with them (2026-12-24).
    dot(93619, 'Bloodied Crescendo', 'Ability_Gouge', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(93620, 'Bloodied Crescendo', 'Ability_Gouge', PHYSICAL),
    strike(93621, 'Sweeping Rhythm', 'Ability_Rogue_SliceDice', PHYSICAL),
    heal(93622, 'Second Wind', 'Ability_Warrior_SecondWind', 'The Crescendo mends you.'),
    look(93623, 'Crescendo', TEMPO_ICON, VISUAL_THUNDER_BURST, TARGET_UNIT_TARGET_ANY),
    buff(93624, "Executioner's Crescendo", 'Inv_Sword_48',
         'Your next Execute can be used at any health, costs no Rage, deals 50% more and releases a Crescendo Wave '
         'of 1 Beat.', DURATION_5S,
         {1: aura(AURA_DUMMY, 1, 0)}),
    # The Festering Host.
    buff(93630, 'Rune of the Festering Host', HOST_ICON,
         'Every 2nd hit of your Frost Fever or Blood Plague, and Scourge Strike on a diseased enemy, raises a '
         'Festering Ghoul that attacks that enemy, up to 25. Death Coil and Blood Boil each consume up to 5 '
         'Ghouls for 25% more damage apiece (Death Coil also 60% of attack power a Ghoul). With 8 or more out, they '
         'frenzy; a Death Coil that consumes 5 flies as a volley of 3, each coil diseasing an enemy that has none of '
         'your diseases.',
         DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    strike(93646, 'Festering Ghoul', HOST_ICON, SHADOW, modifiers=True),
    strike(93647, 'Bursting Feast', 'Spell_Shadow_AbominationExplosion', SHADOW, modifiers=True),
    buff(93648, 'Festering Ghoul', HOST_ICON, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, hidden=True),
    look(93649, 'Ghoul Consumed', HOST_ICON, 0, TARGET_UNIT_TARGET_ANY),
    dot(93650, 'Blighted Burst', 'Spell_Shadow_PlagueCloud', SHADOW, DURATION_10S, 'Shadow damage every second.'),
    strike(93651, 'Blighted Burst', 'Spell_Shadow_PlagueCloud', SHADOW),
    # 93652: Ebon Plague's, retired with it (2026-12-24).
    harmful(93652, 'Ebon Plague', 'Spell_Shadow_UnholyStrength', 'Shadow damage taken from the Death Knight increased '
            'by 15%.', DURATION_8S, aura(AURA_DUMMY, 1, 0), SHADOW),
    buff(93653, 'Festering Ghouls', HOST_ICON, 'A Festering Ghoul a stack. Death Coil and Blood Boil consume up to 5.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, stacks=40),
    absorb(93654, 'Anti-Magic Feast', 'Spell_Shadow_AntiMagicShell', DURATION_10S),
    buff(93655, 'Army of the Host', 'Spell_Shadow_UnholyStrength',
         'Death Coil fires a volley of 3 coils, each giving a different disease.', DURATION_30S,
         {1: aura(AURA_DUMMY, 1, 0)}),
    strike(93656, 'Lich Bolt', 'Spell_Shadow_ShadowBolt', SHADOW, VISUAL_SHADOW_BOLT, modifiers=True),
    strike(93657, 'Gargoyle Strike', HOST_ICON, NATURE, modifiers=True),
    buff(93658, 'Frenzied Host', 'Spell_Shadow_UnholyFrenzy', 'Your Festering Ghouls attack 150% faster.',
         DURATION_5S, {1: aura(AURA_DUMMY, 1, 0)}),
    heal(96307, 'Grave Feast', HOST_ICON, 'The feast mends you.'),    # retired with it (2026-12-24)
    # The Returning Glaive.
    buff(93660, 'Rune of the Returning Glaive', GLAIVE_ICON,
         'Throw Glaive buries your glaive in its target; Chaos Strike and Blade Dance on that enemy add Charges. '
         'Recall Glaive pulls it back, hitting every enemy on the line, harder for each '
         'Charge.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {**action(93676, 'Recall Glaive', 'Ability_DemonHunter_ThrowGlaive',
              'Tear your buried glaive back to your hand: every enemy on the line between takes Shadow damage, more '
              'for each Charge, and the Anchored enemy 50% more.', 0)},
    harmful(93677, 'Anchored', GLAIVE_ICON, "A glaive is buried here; each stack a Charge of its recall.",
            DURATION_10S, aura(AURA_DUMMY, 1, 0), SHADOW),
    melee_strike(93678, 'Recall Glaive', GLAIVE_ICON, SHADOW),
    # 93679, 93682 and 96309 (Searing Anchor, Shattering Recall's stun, Glaive Frenzy): retired with their options
    # (2026-12-24), kept defined; Shattering Recall's shatter is the recall's own cut (93678).
    strike(93679, 'Searing Anchor', 'Spell_Fire_FelFireNova', SHADOW),
    dot(93680, 'Rending Recall', 'Ability_Gouge', PHYSICAL, DURATION_6S, 'Bleeding every 2 sec.'),
    strike(93681, 'Rending Recall', 'Ability_Gouge', PHYSICAL),
    harmful(93682, 'Shattering Recall', 'Spell_Fire_FelFireNova', 'Stunned.', DURATION_3S,
            aura(AURA_MOD_STUN, 1, 0), SHADOW),
    # Whetted Edge (96308): the recall's crit chance, on the Hero for its cuts only.
    buff(96308, 'Whetted Edge', GLAIVE_ICON, '', DURATION_3S,
         {1: aura(AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL, 1, SHADOW)}, hidden=True),
    buff(96309, 'Glaive Frenzy', GLAIVE_ICON, 'Attack speed increased.', DURATION_8S,
         {1: aura(AURA_MOD_MELEE_HASTE, 3, 0)}),
    # The Condemned.
    buff(93690, 'Rune of the Condemned', CONDEMNED_ICON,
         "Rend marks its target Condemned; Mortal Strike, Slam and your Rend's ticks on it carve Wounds. At 5 "
         'Wounds, Execute works at any health and an axe falls with it, harder for each '
         'Wound.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(93706, 'Condemned', CONDEMNED_ICON, 'Condemned: Wounds carved here end in the Sentence.', DURATION_30S,
            aura(AURA_DUMMY, 1, 0), PHYSICAL),
    {**harmful(93707, 'Wound', 'Ability_Gouge', "Physical damage taken from the Condemner increased by 3% a Wound.",
               DURATION_30S, aura(AURA_DUMMY, 1, 0), PHYSICAL)},
    strike(93708, 'Sentence', CONDEMNED_ICON, PHYSICAL, VISUAL_SHOCKWAVE, modifiers=True),
    dot(93709, 'Bleeding Sentence', 'Ability_Gouge', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(93710, 'Bleeding Sentence', 'Ability_Gouge', PHYSICAL),
    heal(93711, 'Grim Resolve', 'Ability_Warrior_SecondWind', 'The Sentence mends you.'),  # retired (2026-12-24)
    look(93712, 'Sentence', CONDEMNED_ICON, VISUAL_THUNDER_BURST, TARGET_UNIT_TARGET_ANY),
    # The Final Verdict.
    buff(93720, 'Rune of the Final Verdict', VERDICT_ICON,
         'Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath give Zeal (up to 5). Judgement spends it all on '
         'the Verdict, a hammer of Light that deals more Holy damage for each '
         'Zeal.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(93736, 'Zeal', 'Spell_Holy_HolySmite', 'Your next Judgement calls the Verdict: more for each Zeal.',
         DURATION_20S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=5),
    melee_strike(93737, 'Verdict', VERDICT_ICON, HOLY, VISUAL_HOLY_SHOCK),
    melee_strike(93738, 'Crusader Verdict', 'Spell_Holy_CrusaderStrike', HOLY, VISUAL_HOLY_SHOCK),
    buff(93739, 'Crusader Verdict', 'Spell_Holy_CrusaderStrike', 'Your next Crusader Strike strikes with the Light.',
         DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)}),
    # 93740-93742 and 93744 (Sentence, Burning Sentence, Zealous Momentum): retired with their options (2026-12-24),
    # kept defined (the burn's dot binding stays).
    harmful(93740, 'Sentence', VERDICT_ICON, 'Holy damage taken from the Paladin increased by 15%.', DURATION_10S,
            aura(AURA_DUMMY, 1, 0), HOLY),
    dot(93741, 'Burning Sentence', 'Spell_Holy_SearingLight', HOLY, DURATION_6S, 'Holy damage every second.'),
    {**buff(93742, 'Zealous Momentum', 'Spell_Holy_FanaticWrath', 'Attack and casting speed increased by 25%.',
            DURATION_6S, {1: aura(AURA_MOD_MELEE_HASTE, 25, 0), 2: aura(AURA_MOD_CASTING_SPEED, 25, 0)})},
    family_mod(93743, 'Exorcist Verdict', 'Spell_Holy_Excorcism_02', 'Your next Exorcism is instant.', DURATION_10S,
               PALADIN_FAMILY, EXORCISM_FLAGS, AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -100),
    strike(93744, 'Burning Sentence', 'Spell_Holy_SearingLight', HOLY),
    # Consecrated Verdict (three choices, 2026-12-24): the hallowed ground (Consecration's look) and its tick.
    {key: value for key, value in ground(97000, 'Consecrated Verdict', VERDICT_ICON, None, DURATION_6S).items()
     if key != 'visual'},
    melee_strike(97001, 'Consecrated Verdict', 'Spell_Holy_InnerFire', HOLY),
    # The Rising Dragon.
    buff(93840, 'Rune of the Rising Dragon', DRAGON_ICON,
         'Each Windwalker strike that differs from your last adds a Dragon Coil (up to 5). At 5, Rising Sun Kick '
         'becomes Rising Dragon: a jade dragon bursts from its target for Nature damage.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {**buff(93856, 'Dragon Coil', 'Spell_Nature_LightningShield', 'Windwalker strikes deal more damage a Coil.',
            DURATION_15S, {1: {**aura(AURA_ADD_PCT_MODIFIER, 2, SPELLMOD_DAMAGE), 'Mask': WINDWALKER_FLAGS}},
            stacks=5)},
    melee_strike(93857, 'Rising Dragon', DRAGON_ICON, NATURE, VISUAL_THUNDER_HIT),
    dot(93858, 'Coiling Dragon', DRAGON_ICON, NATURE, DURATION_6S, 'Nature damage every second.'),
    strike(93859, "Dragon's Breath", DRAGON_ICON, NATURE, VISUAL_THUNDER_HIT),
    buff(93860, 'Blackout Strike', 'Ability_Monk_RoundhouseKick', 'Your next Blackout Kick deals 100% more a stack.',
         DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=2),
    buff(93861, "Serpent's Wake", 'Ability_Monk_HurricaneStrike',
         'Your next Whirling Dragon Punch deals 175% more.', DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)}),
    strike(93862, 'Coiling Dragon', DRAGON_ICON, NATURE),
    {**buff(96400, "Dragon's Spirit", DRAGON_ICON,
            'Windwalker strikes deal 10% more damage, and each one that lands looses a jade serpent at its target.',
            DURATION_8S, {1: {**aura(AURA_ADD_PCT_MODIFIER, 10, SPELLMOD_DAMAGE), 'Mask': WINDWALKER_FLAGS}})},
    strike(96401, 'Jade Serpent', DRAGON_ICON, NATURE, VISUAL_THUNDER_HIT),
]
for _spell in STRIKER_SPELLS:
    _id = _spell['id']
    if _id in (93600, 93630, 93660, 93690, 93720, 93840):   # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _id in (93856, 96400):                       # the Monk's spells' family: their flags its modifier's
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': MONK_FAMILY}
    if _id == 93676:                                # Recall Glaive: on the global cooldown
        _spell['set'] = {**_spell['set'], 'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1500}
    if _id == 93677:                                # a stack a Charge (7 with Deep Anchor)
        _spell['set'] = {**_spell['set'], 'StackAmount': 7}
    if _id == 93707:                                # Wounds: 7 with Patient Blade
        _spell['set'] = {**_spell['set'], 'StackAmount': 7}
    if _id == 93680:                                # 3 ticks over 6 sec
        _spell['effects'][1]['Amplitude'] = 2000
    if _id not in SPELL_CLASSES and _id != 93676:
        _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
# Swift Judgement (the Judgements' cooldown 2 sec shorter) is its marker's own spell modifier (the Paladin's family:
# the engine makes the client honour a Hero's). Exorcist Zeal's (93722) went with its option (2026-12-24).
for _spell in STRIKER_SPELLS:
    _change = {93725: (JUDGEMENT_FLAGS, AURA_ADD_FLAT_MODIFIER_, SPELLMOD_COOLDOWN, -2000)}.get(_spell['id'])
    if _change:
        _flags, _type, _op, _value = _change
        _spell['effects'] = {1: {**aura(_type, _value, _op), 'Mask': _flags}}
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': PALADIN_FAMILY}
for _visual, _ids in ((4599, (93616,)), (5119, (93620, 93621, 93710, 93681)), (250, (93619, 93707, 93709, 93680)),
                      (3077, (93622, 93711)), (2736, (93624, 93736, 93739, 93743, 93856, 93860, 93861)),
                      (3057, (93646, 93647, 93651, 93657, 93678, 93679)), (8629, (93648, 93650, 93677)),
                      (785, (93649, 93652, 93682)), (11956, (93654,)), (3239, (93706, 93740)),
                      (280, (93741, 93744)), (6, (93742,)), (7660, (93858, 93862))):
    for _spell in STRIKER_SPELLS:
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
SPELLS += STRIKER_SPELLS
# The rune rework's icons, after every earlier one (their SpellIcon.dbc rows stay): Trueshot's Aim, then the new
# runes'.
ICONS += ['Ability_Hunter_FocusedAim']
ICONS += [TEMPO_ICON, HOST_ICON, GLAIVE_ICON, CONDEMNED_ICON, VERDICT_ICON, DRAGON_ICON,
          'Ability_Warrior_BattleShout', 'Ability_Rogue_SliceDice', 'Ability_Warrior_SecondWind', 'Inv_Sword_48',
          'Spell_Shadow_PlagueCloud', 'Spell_Shadow_UnholyStrength', 'Spell_Shadow_AntiMagicShell',
          'Spell_Holy_HolySmite', 'Spell_Holy_CrusaderStrike', 'Spell_Holy_FanaticWrath', 'Spell_Holy_Excorcism_02',
          'Ability_Monk_RoundhouseKick', 'Ability_Monk_HurricaneStrike']
# The rune rework's new runes' icons (last: the earlier icons keep their SpellIcon.dbc rows).
ICONS += [SWORN_ICON, PYRE_ICON, SILVER_ICON, RELIQUARY_ICON, WHISPERS_ICON, SERAPH_ICON,
          'Spell_Holy_AvengersShield', 'Ability_Paladin_BlessedMending', 'Spell_Holy_SealOfSacrifice',
          'INV_Shoulder_37',
          'Spell_Holy_Restoration', 'Spell_Fire_Immolation', 'Spell_Fire_Fireball', 'Spell_Fire_Incinerate',
          'Spell_Shadow_RainOfFire', 'Spell_Fire_Fireball02', 'Spell_Holy_DevineAegis', 'Spell_Holy_PowerWordShield',
          'Spell_Holy_HolyNova', 'Spell_Holy_Penance', 'Spell_Shadow_SoulGem', 'Spell_Shadow_AntiShadow',
          'Spell_Shadow_MindShear', 'Spell_Shadow_PsychicScream', 'Spell_Shadow_UnholyFrenzy',
          'Spell_Shadow_Dispersion',
          'Spell_Shadow_ShadowWordPain', 'Spell_Holy_GuardianSpirit', 'Spell_Shaman_AncestralAwakening',
          'Spell_Holy_InnerFire', 'Ability_Druid_TreeofLife', 'Spell_Holy_CircleOfRenewal']


# ---- The second batch's new runes (94000 on: 30 ids a rune, 94000 + (rune - 67) x 30; their visuals 16850 + (rune -
# 67) x 12, kits 15800 + (rune - 67) x 12). Existing icons for now (the rune art comes later).
# The Spirit Triad (82, 94450 on): the Windwalker's AoE strikes call the spirits of Fire, Storm and Earth.
TRIAD_ICON = 'Spell_Shaman_ElementalOath'
VISUAL_FIRE_SHIELD, VISUAL_LIGHTNING_SHIELD, VISUAL_EARTH_SHIELD, VISUAL_EARTH_SHOCK = 107, 37, 7362, 3444
VISUAL_FLAME_SHOCK = 3445
# The Void Knight (83, 94480 on; 94990 its Warlock Edge): swings ready the shadow spells, the spells charge the swings.
KNIGHT_ICON = 'Spell_Shadow_ShadowFury'
VISUAL_SHADOW_WORD_DEATH, VISUAL_PSYCHIC_SCREAM, VISUAL_SHADOW_WORD_PAIN = 8069, 247, 71
FX_SHADOW_STRIKES_HAND = 3097           # spells\\shadow_strikes_state_hand: shadow wreathing the hands
WEAVE_SPELL_FLAGS = (0x2000, 0x400, 0)  # Mind Blast and Vampiric Touch: the weave's spells with a cast time
# The Warlock's in the weave with a cast time (Shadow Bolt; Haunt, Seed of Corruption, Unstable Affliction): Void
# Edge's modifier for their family (94990, hidden, worn with the Edge).
FEL_WEAVE_SPELL_FLAGS = (0x1, 0x40110, 0)
MIND_FLAY_HIT_FLAGS = (0x800000, 0, 0)  # Mind Flay's damage (58381): the talents raising Mind Flay
SHADOW_WORD_DEATH = 32379
RANGE_MELEE = 2                          # SpellRange: combat range
# The Spirit Triad's 15 markers keep their places; three a slot, it plays nine of them (runes.cpp's Laid). Retired
# with their options: Lasting Spirits, Spirit Tether, Dragon's Summons, Burning Spirit, Resounding Echo, Triad Renewal.
SECOND_BATCH_MODIFIERS = [
    (94451, TRIAD_ICON, [('Lasting Spirits', 'Spirit Tether', 'Earthen Fists', "Dragon's Summons", "Crane's Call"),
                         ('Fierce Spirits', 'Burning Spirit', 'Resounding Echo', 'Raging Storm', 'Earthen Resonance'),
                         ('Greater Triad', 'Triad Harmony', 'Triad Flow', 'Triad Renewal', 'Triad Echo')]),
    # The Void Knight, three a slot since 2026-12-24 (its Catalog Layout): Keen Edge, Deep Charge, Devouring Edge,
    # Death's Rend, Collapsing Void and Void Shroud retired (markers never worn).
    (94481, KNIGHT_ICON, [('Keen Edge', 'Twin Edge', 'Deep Charge', 'Vampiric Edge', 'Devouring Edge'),
                          ('Greater Rend', 'Lingering Void', 'Void Cleave', "Death's Rend", 'Collapsing Void'),
                          ('Unending Pain', 'Plague Spread', 'Unbroken Weave', 'Void Shroud', 'Tormented Wound')]),
]
SECOND_BATCH_SPELLS = [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE,
                            {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                       for first, icon, modifiers in SECOND_BATCH_MODIFIERS
                       for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
SECOND_BATCH_SPELLS += [
    # The Spirit Triad.
    buff(94450, 'Rune of the Spirit Triad', TRIAD_ICON,
         'Fists of Fury calls the Fire spirit, Spinning Crane Kick the Storm spirit and Whirling Dragon Punch the '
         'Earth spirit. Each spirit echoes those attacks for 11% of their damage, and the third to arrive sets off '
         'the Triad.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94466, 'Fire Spirit', 'Spell_Fire_SealOfFire', 'The Fire spirit echoes your AoE strikes.', DURATION_15S,
         {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94467, 'Storm Spirit', 'Spell_Nature_LightningShield', 'The Storm spirit echoes your AoE strikes.',
         DURATION_15S, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94468, 'Earth Spirit', 'Spell_Nature_StoneSkinTotem', 'The Earth spirit echoes your AoE strikes.',
         DURATION_15S, {1: aura(AURA_DUMMY, 1, 0)}),
    strike(94469, 'Fire Spirit', 'Spell_Fire_FlameShock', FIRE, VISUAL_FIRE_BLAST),
    strike(94470, 'Storm Spirit', 'Spell_Nature_Lightning', NATURE, VISUAL_THUNDER_HIT),
    strike(94471, 'Earth Spirit', 'Spell_Nature_EarthShock', NATURE, VISUAL_EARTH_SHOCK),
    melee_strike(94472, 'Triad', 'Spell_Nature_ElementalPrecision_2', NATURE, VISUAL_THUNDER_HIT),
    look(94473, 'Triad', TRIAD_ICON, VISUAL_THUNDER_BURST),
    # 94474-94475 (Burning Spirit and its tick), 96500 (Triad Renewal): retired with their options (three choices a
    # slot).
    buff(94476, 'Triad Harmony', TRIAD_ICON, "Your spirits' echoes deal 120% more.", DURATION_8S,
         {1: aura(AURA_DUMMY, 1, 0)}),
    # The Void Knight.
    buff(94480, 'Rune of the Void Knight', KNIGHT_ICON,
         'Each melee swing readies your next shadow spell: it is instant, strikes through your weapon and adds a '
         'Weave. Each shadow spell charges your next 2 swings. At 5 Weaves, Mind Blast, Shadow Bolt, Mortal Coil, '
         'Death Coil, Shadowburn or Haunt becomes Void Rend.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    {**buff(94496, 'Void Edge', 'Spell_Shadow_RitualOfSacrifice',
            'Your next shadow spell is instant and strikes through your weapon.', DURATION_10S,
            {1: {**aura(AURA_ADD_PCT_MODIFIER, -100, SPELLMOD_CASTING_TIME), 'Mask': WEAVE_SPELL_FLAGS}}, stacks=2),
     'visual': 'VoidEdge'},
    melee_strike(94497, 'Void Edge', KNIGHT_ICON, SHADOW, VISUAL_SHADOW_BOLT_HIT),
    buff(94498, 'Void Charge', 'Spell_Shadow_GatherShadows', 'Your next swings strike with the void.', DURATION_15S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=2),
    strike(94499, 'Void-Charged Swing', 'Spell_Shadow_UnholyStrength', SHADOW, VISUAL_SHADOW_BOLT_HIT),
    {**buff(94500, 'Weave', 'Spell_Shadow_Twilight',
            'At 5, your Mind Blast, Shadow Bolt, Mortal Coil, Death Coil, Shadowburn or Haunt is Void Rend.',
            DURATION_20S,
            {1: aura(AURA_DUMMY, 1, 0)}, stacks=5), 'visual': 'Weave'},
    melee_strike(94501, 'Void Rend', 'Spell_Shadow_PainSpike', SHADOW, VISUAL_SHADOW_WORD_DEATH),
    melee_strike(94502, 'Void Rend', 'Spell_Shadow_PainSpike', SHADOW, VISUAL_MIND_BLAST),
    dot(94503, 'Lingering Void', 'Spell_Shadow_CurseOfMannoroth', SHADOW, DURATION_6S, 'Shadow damage every second.'),
    strike(94504, 'Lingering Void', 'Spell_Shadow_CurseOfMannoroth', SHADOW),
    absorb(94505, 'Void Shroud', 'Spell_Shadow_AntiShadow', DURATION_10S),     # retired, kept defined, never cast
    harmful(94506, 'Tormented Wound', 'Spell_Shadow_ShadowWordPain',
            "The Void Knight's Shadow Word: Pain deals 150% more here.", DURATION_8S, aura(AURA_DUMMY, 1, 0), SHADOW),
    {'id': 94507, 'copy': SHADOW_WORD_DEATH, 'name': 'Void Lash', 'icon': 'Spell_Shadow_SiphonMana',
     'description': 'Lash the enemy with the void: your Mind Flay\'s whole channel at once, in one blow. Instant, '
                    'melee range.',
     'tooltip': '', 'set': {**NO_FAMILY, 'RecoveryTime': 3000, 'Category': 0, 'CategoryRecoveryTime': 0,
                            'RangeIndex': RANGE_MELEE, 'ManaCostPercentage': 9, 'SpellVisual': 0,
                            'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1500},
     'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                     'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
     'clear': [2, 3]},
    strike(94508, 'Void Lash', 'Spell_Shadow_SiphonMana', SHADOW, VISUAL_SHADOW_BOLT_HIT, modifiers=True),
    look(94509, 'Void Rend', KNIGHT_ICON, VISUAL_PSYCHIC_SCREAM),
    buff(94990, 'Void Edge', 'Spell_Shadow_RitualOfSacrifice', '', DURATION_10S,
         {1: {**aura(AURA_ADD_PCT_MODIFIER, -100, SPELLMOD_CASTING_TIME), 'Mask': FEL_WEAVE_SPELL_FLAGS}},
         hidden=True),
]
for _spell in SECOND_BATCH_SPELLS:
    _id = _spell['id']
    if _id in (94450, 94480):                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _id == 94496:                                # the Priest's family: Void Edge's modifier its spells'
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': PRIEST_FAMILY}
    if _id == 94990:                                # the Warlock's: its spells in the weave
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': WARLOCK_FAMILY}
    if _id == 94508:                                # Mind Flay's damage flags: its talents raise Void Lash
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': PRIEST_FAMILY,
                         'SpellFamilyFlags0': MIND_FLAY_HIT_FLAGS[0], 'SpellFamilyFlags1': MIND_FLAY_HIT_FLAGS[1],
                         'SpellFamilyFlags2': MIND_FLAY_HIT_FLAGS[2]}
    if _id != 94507:
        _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
for _visual, _ids in ((VISUAL_FIRE_SHIELD, (94466,)), (VISUAL_LIGHTNING_SHIELD, (94467,)),
                      (VISUAL_EARTH_SHIELD, (94468,)), (VISUAL_SHADOW_WORD_PAIN, (94503, 94506))):
    for _spell in SECOND_BATCH_SPELLS:
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
SPELL_CLASSES.update({94507: 'PRIEST'})
SPELLS += SECOND_BATCH_SPELLS
# Void Edge's look: shadow wreathing the weapon hands; the Weaves': Shadow Dance's violet wisps about the body.
VISUALS.update({
    'VoidEdge': {'copy': 32, 'id': 17042, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15992, {KIT_HEAD: 0, KIT_CHEST: 0, KIT_BASE: 0, KIT_LEFT_HAND: FX_SHADOW_STRIKES_HAND,
                          KIT_RIGHT_HAND: FX_SHADOW_STRIKES_HAND, 'sound': None, 'procs': False})}},
    'Weave': {'copy': 32, 'id': 17043, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15993, {KIT_HEAD: 0, KIT_CHEST: FX_SHADOW_DANCE, KIT_BASE: 0, 'sound': None, 'procs': False})}},
    # The Soul Reliquary's Soul Fragments (93886): souls circling the Hero (Lightning Shield's orbs, a pale violet:
    # SoulFragmentsOrbs), Demonic Sacrifice's whisper as they come. It was Dispersion's look, a shadow over the Hero.
    'SoulFragments': {'copy': 32, 'id': 17046, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (15996, {KIT_HEAD: 0, KIT_CHEST: 0, KIT_BASE: 'SoulFragmentsOrbs', 'sound': 7594, 'procs': False})}},
})
ICONS += [TRIAD_ICON, KNIGHT_ICON, 'Spell_Fire_SealOfFire', 'Spell_Nature_LightningShield',
          'Spell_Nature_StoneSkinTotem', 'Spell_Fire_FlameShock', 'Spell_Nature_Lightning', 'Spell_Nature_EarthShock',
          'Spell_Nature_ElementalPrecision_2', 'Spell_Shadow_RitualOfSacrifice', 'Spell_Shadow_GatherShadows',
          'Spell_Shadow_UnholyStrength', 'Spell_Shadow_Twilight', 'Spell_Shadow_PainSpike',
          'Spell_Shadow_CurseOfMannoroth', 'Spell_Shadow_AntiShadow', 'Spell_Shadow_ShadowWordPain',
          'Spell_Shadow_SiphonMana']
# ---- The second batch's new runes (runes.cpp's sections of theirs; each one's doc in the rework's plans), 94000 +
# (rune id - 67) x 30: 94180 the Magma Heart, 94210 the Infernal Legion, 94240 the Penitent Flame; each the rune, its
# 15 markers (+ slot * 5 + choice) and then its spells. Their icons are Blizzard's for now (the integrator paints
# theirs).
MAGMA_ICON, LEGION_ICON, PENITENT_ICON = 'Spell_Fire_Volcano', 'Spell_Shadow_SummonImp', 'Spell_Holy_SearingLightPriest'
CHAIN_LIGHTNING_FLAGS, LIGHTNING_BOLT_FLAGS, LAVA_BURST_FLAGS = (0x2, 0, 0), (0x1, 0, 0), (0, 0x1000, 0)
SOUL_FIRE_FLAGS, SMITE_FLAGS, HOLY_FIRE_FLAGS = (0, 0x80, 0), (0x80, 0, 0), (0x100000, 0, 0)
FIRE_AND_SHADOW = FIRE | SHADOW
# The Magma Heart's 15 markers keep their places; three a slot, it plays nine of them (runes.cpp's Laid). Retired with
# their options: Overcharge, Chain Reaction, Kindled Heart, Surging Magma, Shocking Pool, Heartfire Pool; Seismic
# Eruption in Violent Eruption's marker (2026-12-25).
SECOND_BATCH_MODIFIERS = [
    (94181, MAGMA_ICON, [('Overcharge', 'Smoldering Core', 'Chain Reaction', 'Kindled Heart', 'Fulgurite'),
                         ('Seismic Eruption', 'Molten Core', 'Surging Magma', 'Aftershock', 'Flowing Lava'),
                         ('Searing Pool', 'Obsidian Pool', 'Shocking Pool', 'Conductive Pool', 'Heartfire Pool')]),
    # The Infernal Legion, three a slot since 2026-12-24 (its Catalog Layout): Twin Summons, Culling Brood, Violent
    # Implosion, Soul Harvest, Burning Legion and Seared Mark retired (markers never worn).
    (94211, LEGION_ICON, [('Twin Summons', 'Brood Call', "Legion's Reach", 'Felguard Vanguard', 'Culling Brood'),
                          ('Violent Implosion', 'Wide Implosion', 'Soul Harvest', 'Rising Legion',
                           "Felguard's Arrival"),
                          ('Demonic Pact', 'Burning Legion', 'Seared Mark', 'Frenzied Imps', 'Fel Frenzy')]),
    # The Penitent Flame, three a slot since 2026-12-24 (its Catalog Layout): Hallowed Embers new in Searing Brand's
    # marker; Zealous Fire, Penitent's Litany, Consuming Flame, Sacred Kindling, Lashing Penance and Surging Flame
    # retired (markers never worn).
    (94241, PENITENT_ICON, [('Zealous Fire', 'Deep Penitence', "Penitent's Litany", 'Consuming Flame',
                             'Sacred Kindling'),
                            ('Wrath of the Light', 'Spreading Penance', 'Lingering Zeal', 'Kindled Censer',
                             'Lashing Penance'),
                            ('Hallowed Embers', 'Smoldering Penance', 'Sacred Fire', 'Surging Flame',
                             "Martyr's Mark")]),
]
SECOND_BATCH = [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                     hidden=True)
                for first, icon, modifiers in SECOND_BATCH_MODIFIERS
                for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
# The markers that carry what they do to the class's own spells (their family: the client honours it too): Flowing
# Lava (Lava Burst's cooldown 5 sec shorter), Kindled Censer (Holy Fire's 4 sec shorter).
for _spell in SECOND_BATCH:
    _change = {94190: (SHAMAN_FAMILY, LAVA_BURST_FLAGS, -5000),
               94249: (PRIEST_FAMILY, HOLY_FIRE_FLAGS, -4000)}.get(_spell['id'])
    if _change:
        _family, _flags, _value = _change
        _spell['effects'] = {1: {**aura(AURA_ADD_FLAT_MODIFIER_, _value, SPELLMOD_COOLDOWN), 'Mask': _flags}}
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': _family}
SECOND_BATCH += [
    # The Magma Heart.
    buff(94180, 'Rune of the Magma Heart', MAGMA_ICON,
         'Chain Lightning and Lightning Bolt add Magma for each Flame Shocked enemy they hit (up to 10). Lava Burst '
         'on a Flame Shocked enemy erupts it all as Fire damage around it and leaves a Lava Pool for 8 sec. After 3 '
         'sec out of combat the Heart fills to 10 for the next pull.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94196, 'Magma', 'Spell_Fire_MoltenBlood',
         'Magma in your Heart. Lava Burst on an enemy burning with your Flame Shock erupts it all.', DURATION_30S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=10),
    strike(94197, 'Eruption', 'Spell_Shaman_LavaBurst', FIRE, 3445),
    look(94198, 'Eruption', 'Spell_Shaman_LavaBurst', 14908),
    {key: value for key, value in ground(94199, 'Lava Pool', 'Spell_Shaman_LavaFlow', None, DURATION_8S).items()
     if key != 'visual'},
    strike(94200, 'Lava Pool', 'Spell_Shaman_LavaFlow', FIRE),
    strike(94201, 'Aftershock', 'Spell_Nature_Earthquake', FIRE, 3445),    # retired: Aftershock strikes as 94197
    # 94202 (Surging Magma's instant casts): retired with it (three choices a slot).
    family_mod(94203, 'Conductive Pool', 'Spell_Nature_ChainLightning',
               'While your Lava Pool burns, Chain Lightning jumps to every enemy in its reach and deals 30% more to '
               'enemies in the pool.', DURATION_8S,
               SHAMAN_FAMILY, CHAIN_LIGHTNING_FLAGS, AURA_ADD_FLAT_MODIFIER, SPELLMOD_JUMP_TARGETS, 20),
    harmful(94204, 'Obsidian Pool', 'Spell_Shaman_LavaFlow', "Takes 15% more of the shaman's Fire damage.",
            DURATION_2S, aura(AURA_DUMMY, 1, 0), FIRE),
    # The Infernal Legion.
    buff(94210, 'Rune of the Infernal Legion', LEGION_ICON,
         'Shadow Bolt and Incinerate call Wild Imps that hurl Fel Firebolts at your target. Soul Fire casts 1 sec '
         'faster for each imp out, and as it lands every imp implodes on its '
         'target.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94226, 'Legion', LEGION_ICON, 'Wild Imps at your side. Soul Fire casts faster for each and implodes them.',
         DURATION_INFINITE, {1: {**aura(AURA_ADD_FLAT_MODIFIER, -1000, SPELLMOD_CASTING_TIME),
                                 'Mask': SOUL_FIRE_FLAGS}}, stacks=8),
    strike(94227, 'Fel Firebolt', 'Spell_Fire_FelFire', FIRE),
    look(94228, 'Fel Firebolt', 'Spell_Fire_FelFire', 67, TARGET_UNIT_TARGET_ANY),
    strike(94229, 'Implosion', 'Spell_Fire_Felimmolation', FIRE, 5199),
    strike(94230, 'Felguard', 'Spell_Shadow_SummonFelGuard', FIRE),
    buff(94231, 'Demonic Pact', 'Spell_Shadow_DemonicPact', 'Fire and Shadow damage increased.', DURATION_INFINITE,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 4, FIRE_AND_SHADOW)}, stacks=8),
    # 94232, 94233 (Burning Legion, its tick) and 96501 (Seared Mark): retired with their options, kept defined, never
    # cast.
    dot(94232, 'Burning Legion', 'Spell_Fire_FelFlameRing', FIRE, DURATION_6S, 'Fire damage every second.'),
    strike(94233, 'Burning Legion', 'Spell_Fire_FelFlameRing', FIRE),
    buff(94234, 'Fel Frenzy', 'Ability_Warlock_DemonicEmpowerment',
         'Your Wild Imps and Felguards attack twice as fast.', DURATION_6S, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(96501, 'Seared Mark', 'Spell_Fire_Incinerate', "Takes 25% more from the warlock's Fel Firebolts.",
            DURATION_8S, aura(AURA_DUMMY, 1, 0), FIRE),
    # The Penitent Flame.
    harmful(94256, 'Penitent Flame', 'Spell_Holy_SearingLight',
            "Burns harder for each Fervor; the priest's next Holy Fire absolves it.", DURATION_12S,
            aura(AURA_DUMMY, 1, 0), HOLY),
    buff(94240, 'Rune of the Penitent Flame', PENITENT_ICON,
         'Holy Fire lights the Penitent Flame on its target; each Smite on it adds a Fervor (up to 5), and the Flame '
         'burns harder for each. Your next Holy Fire on it absolves it for Holy damage, more for each Fervor.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    strike(94257, 'Penitent Flame', 'Spell_Holy_SearingLight', HOLY),
    strike(94258, 'Absolution', 'Spell_Holy_Absolution', HOLY, 324),
    look(94259, 'Absolution', 'Spell_Holy_Absolution', 3643),
    dot(94260, 'Smoldering Penance', 'Spell_Holy_PurifyingPower', HOLY, DURATION_6S, 'Holy damage every second.'),
    strike(94261, 'Smoldering Penance', 'Spell_Holy_PurifyingPower', HOLY),
    # 94262 (Surging Flame): retired with its option, kept defined, never cast.
    family_mod(94262, 'Surging Flame', 'Spell_Holy_SurgeOfLight', 'Your next Smite is instant.', DURATION_10S,
               PRIEST_FAMILY, SMITE_FLAGS, AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME, -100),
    harmful(94263, "Martyr's Mark", 'Spell_Holy_SealOfWrath', "Takes 12% more of the priest's Holy damage.",
            DURATION_10S, aura(AURA_DUMMY, 1, 0), HOLY),
    # Hallowed Embers' ground (new with the three choices a slot, the hybrid batch's 97100-97149; Consecration's
    # look): its strikes are the Absolution's (94258).
    {key: value for key, value in ground(97100, 'Hallowed Embers', 'Spell_Holy_SearingLight', None,
                                         DURATION_6S).items() if key != 'visual'},
]
for _spell in SECOND_BATCH:
    _id = _spell['id']
    if _id in (94180, 94210, 94240):                # the runes' own auras: hidden as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _id in (94203, 94226):                       # held as long as the server says, never spent by a cast
        _spell['set'] = {**_spell['set'], 'ProcCharges': 0}
    if _id == 94226:                                # Soul Fire's cast: the Warlock's family
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': WARLOCK_FAMILY}
    if _id == 94228:                                # the imp's missile flies (Firebolt's speed)
        _spell['set'] = {**_spell['set'], 'Speed': 16.0}
    if _id == 94256:                                # a stack a Fervor (Deep Penitence 8)
        _spell['set'] = {**_spell['set'], 'StackAmount': 8}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}    # they land wherever their target stands
# Their looks: Blizzard's (Elemental Mastery's fire on the Hero holding Magma, Flamestrike's burning ground, a surge
# on Conductive Pool and Surging Flame; Demonic Empowerment's glow on the legion's buffs; Holy Fire's flames on the
# Penitent Flame;
# the marks' glow on the pool's and the Martyr's marks).
for _visual, _ids in ((290, (94196,)), (10383, (94199,)), (2736, (94203, 94262)),
                      (13422, (94226, 94231, 94234)), (3400, (94256, 94260)), (785, (94204, 94263, 96501))):
    for _spell in SECOND_BATCH:
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
SPELLS += SECOND_BATCH
ICONS += [MAGMA_ICON, LEGION_ICON, PENITENT_ICON, 'Spell_Fire_MoltenBlood', 'Spell_Shaman_LavaBurst',
          'Spell_Shaman_LavaFlow', 'Spell_Nature_Earthquake', 'Spell_Fire_LavaSpawn', 'Spell_Nature_ChainLightning',
          'Spell_Fire_FelFire', 'Spell_Fire_Felimmolation', 'Spell_Shadow_SummonFelGuard', 'Spell_Shadow_DemonicPact',
          'Spell_Fire_FelFlameRing', 'Ability_Warlock_DemonicEmpowerment', 'Spell_Holy_SearingLight',
          'Spell_Holy_Absolution', 'Spell_Holy_PurifyingPower', 'Spell_Holy_SurgeOfLight', 'Spell_Holy_SealOfWrath']


# ---- The second batch's new runes (67 on: 94000 + (rune - 67) x 30): 94360 the Soul Harvest, 94390 the Fel Barrage,
# 94420 the Spellblade; each the rune, its 15 markers (+ slot * 5 + choice) and then its spells. Their icons are
# Blizzard's for now (the rune art comes later).
HARVEST_ICON, FEL_BARRAGE_ICON, SPELLBLADE_ICON = 'Spell_Shadow_SoulLeech_3', 'INV_FelBarrage', 'Spell_Fire_FlameBlades'
ARCANE_SCHOOL = 0x40
UNSTABLE_AFFLICTION_FLAGS = (0, 0x100, 0)           # the Warlock's Unstable Affliction
SPELLMOD_DOT = 22
MAGE_SPELLS = (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF)  # every Mage spell
BATCH2_MODIFIERS = [
    # The Soul Harvest's, three a slot since 2026-12-24 (runes.cpp's Layout): Twin Afflictions, Soul Siphon, Unstable
    # Harvest, Wailing Harvest, Gathered Souls and Tormented Souls retired (their markers never worn).
    (94361, HARVEST_ICON, [('Bountiful Harvest', 'Twin Afflictions', 'Soul Siphon', 'Unstable Harvest',
                            'Wailing Harvest'),
                           ('Ravenous Reaping', 'Soul Rend', 'Final Harvest', 'Soul Flood', 'Corrupting Reap'),
                           ('Gathered Souls', 'Soul Echo', 'Wailing Souls', 'Tormented Souls', 'Soul Trance')]),
    # The Fel Barrage's, three a slot since 2026-12-24 (runes.cpp's Layout): Lingering Glaives, Glaive Legion,
    # Ricochet Glaives, Searing Gaze, Gaze Glaives and Burning Gaze retired (their markers never worn).
    (94391, FEL_BARRAGE_ICON, [('Lingering Glaives', 'Glaive Legion', 'Ricochet Glaives', 'Glaive Storm',
                                'Splitting Glaive'),
                               ('Fel Bombardment', 'Searing Bolts', 'Focused Fire', 'Volatile Glaives',
                                'Searing Gaze'),
                               ('Lasting Overcharge', 'Chaos Gaze', 'Gaze Glaives', 'Overcharged Afterglow',
                                'Burning Gaze')]),
    # The Spellblade, three a slot (2026-12-24): Bound Rush, Rebind, Spellcleave, Elemental Rhythm, Warding Steel and
    # Siphoning Edge retired (their hidden markers kept, never reused).
    (94421, SPELLBLADE_ICON, [('Critical Edge', 'Flurry', 'Bound Rush', 'Tempered Store', 'Lingering Charge'),
                              ('Steelcaster', 'Spell Echo', 'Rebind', 'Spellcleave', 'Spellweaver'),
                              ('Battle Tempo', 'Spellsurge', 'Elemental Rhythm', 'Warding Steel',
                               'Siphoning Edge')]),
]
BATCH2_SPELLS = [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                      hidden=True)
                 for first, icon, modifiers in BATCH2_MODIFIERS
                 for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
BATCH2_SPELLS += [
    # The Soul Harvest.
    buff(94360, 'Rune of the Soul Harvest', HARVEST_ICON,
         'Each tick of your Corruption or Unstable Affliction harvests a Soul Fragment (up to 10). Each tick of Drain '
         'Soul reaps up to 4 of them as Shadow damage to its target and nearby enemies.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94376, 'Soul Fragments', 'Spell_Shadow_SoulGem',
         'Soul Fragments harvested. Each tick of your Drain Soul reaps up to 4.', DURATION_30S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=10),
    look(94377, 'Soul Harvest', HARVEST_ICON, 64, TARGET_UNIT_TARGET_ANY),
    strike(94378, 'Soul Reap', HARVEST_ICON, SHADOW, 3057),
    strike(94379, 'Soul Echo', HARVEST_ICON, SHADOW, 3057),
    strike(94380, 'Wailing Souls', 'Spell_Shadow_PsychicScream', SHADOW, 3057),
    look(94381, 'Wailing Souls', 'Spell_Shadow_PsychicScream', 4801),
    # 94382-94384 (Tormented Souls' burn and tick, Gathered Souls): retired with their options (2026-12-24), kept
    # defined (the server only takes Gathered Souls off; the burn's dot binding stays).
    dot(94382, 'Tormented Souls', 'Spell_Shadow_AbominationExplosion', SHADOW, DURATION_6S,
        'Shadow damage every second.'),
    strike(94383, 'Tormented Souls', 'Spell_Shadow_AbominationExplosion', SHADOW),
    buff(94384, 'Gathered Souls', 'Spell_Shadow_Haunting', 'Shadow damage increased.', DURATION_12S,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 1, SHADOW)}),
    buff(94385, 'Soul Trance', 'Spell_Shadow_Twilight',
         'Your next Unstable Affliction is instant and its ticks deal 250% more.', DURATION_15S,
         {1: {**aura(AURA_ADD_PCT_MODIFIER, -100, SPELLMOD_CASTING_TIME), 'Mask': UNSTABLE_AFFLICTION_FLAGS},
          2: {**aura(AURA_ADD_PCT_MODIFIER, 250, SPELLMOD_DOT), 'Mask': UNSTABLE_AFFLICTION_FLAGS}}),
    # The Fel Barrage.
    buff(94390, 'Rune of the Fel Barrage', FEL_BARRAGE_ICON,
         'Chaos Strike and Blade Dance hang Fel Glaives over every enemy they hit (up to 4 over each), each dropping a '
         'fel bolt every second. Eye Beam overcharges them: a bolt every 0.25 sec, and their time renewed.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(94406, 'Fel Glaive', FEL_BARRAGE_ICON, 'A Fel Glaive hangs overhead, raining fel bolts; a stack a glaive.',
            DURATION_10S, aura(AURA_DUMMY, 1, 0), SHADOW),
    melee_strike(94407, 'Fel Bolt', FEL_BARRAGE_ICON, SHADOW),
    melee_strike(94408, 'Volatile Glaive', FEL_BARRAGE_ICON, SHADOW),
    dot(94409, 'Searing Bolts', 'Spell_Fire_FelFireNova', SHADOW, DURATION_4S, 'Shadow damage every second.'),
    strike(94410, 'Searing Bolts', 'Spell_Fire_FelFireNova', SHADOW),
    # 94411 (Burning Gaze's mark): retired with its option (2026-12-24).
    buff(94412, 'Overcharged Afterglow', FEL_BARRAGE_ICON, 'Your Fel Glaives deal 50% more.', DURATION_6S,
         {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94413, 'Overcharge', FEL_BARRAGE_ICON, 'Your Fel Glaives fire four times as fast.', DURATION_3S,
         {1: aura(AURA_DUMMY, 1, 0)}),
    # The Spellblade.
    buff(94420, 'Rune of the Spellblade', SPELLBLADE_ICON,
         'Bind a damage spell to your weapons: every melee hit adds a Spellstrike of its school, and each melee '
         'ability adds a Spellbound stack (up to 15). Your Bound Spell spends the stacks to cast faster and hit '
         'harder; at 15 it is Unleashed: instant, free and 100% stronger. Your Bound Spell deals 25% more to an enemy '
         'you have struck in melee in the last 5 sec.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94436, 'Spellbound', SPELLBLADE_ICON,
         'Each stack makes your next Bound Spell cast faster and hit harder. At 10, your Spellstrikes deal 50% more; '
         'at 15, the Bound Spell is Unleashed.',
         DURATION_20S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=15),
    buff(94437, 'Unleashed', 'Spell_Arcane_ArcanePotency',
         'Your next Bound Spell is instant, free, deals 100% more and bursts around its target.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(94438, 'Sigil-bound', 'Spell_Arcane_MindMastery',
            "Bound by a Spell Sigil: the Spellblade's Bound Spell cashes in on it.", DURATION_10S,
            aura(AURA_DUMMY, 1, 0), ARCANE_SCHOOL),
    *[strike(first + i, name, icon, school, visual) for first, name, schools in (
        (94439, 'Spellstrike', ((FIRE, 'Spell_Fire_FlameBolt', 143), (FROST, 'Spell_Frost_FrostBolt02', 7906),
                                (ARCANE_SCHOOL, 'Spell_Arcane_Arcane04', 268))),
        (94512, 'Spellstrike', ((NATURE, 'Spell_Nature_Lightning', 3444), (SHADOW, 'Spell_Shadow_ShadowBolt', 8069),
                                (HOLY, 'Spell_Holy_HolyBolt', 128))),
        (94442, 'Unleashed', ((FIRE, 'Spell_Fire_Fireball', 2253), (FROST, 'Spell_Frost_FrostNova', 13),
                              (ARCANE_SCHOOL, 'Spell_Nature_WispSplode', 7749))),
        (94515, 'Unleashed', ((NATURE, 'Spell_Nature_StormReach', 173), (SHADOW, 'Spell_Shadow_ShadowFury', 3057),
                              (HOLY, 'Spell_Holy_HolyNova', 7250))))
      for i, (school, icon, visual) in enumerate(schools)],
    buff(94445, 'Battle Tempo', 'Ability_Warrior_InnerRage', 'Attack speed increased by 50%.', DURATION_6S,
         {1: aura(AURA_MOD_MELEE_HASTE, 50, 0)}),
    absorb(94446, 'Warding Steel', 'Spell_Arcane_ArcaneResilience', DURATION_10S),        # retired with it
    buff(94447, 'Spellsurge', 'Spell_Arcane_FocusedPower', 'Your Spellstrikes deal 4% more a stack.', DURATION_10S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=10),
    dot(94448, 'Blade Burn', 'Spell_Fire_Immolation', FIRE, DURATION_4S, 'Fire damage every second.'),
    strike(94449, 'Blade Burn', 'Spell_Fire_Immolation', FIRE),
    action(94510, 'Bind Spell School', SPELLBLADE_ICON,
           'Bind one of your damage spells to your weapon: its school charges your swings, and it spends your '
           'Spellbound stacks.', 30000),
    harmful(94533, 'Spellchill', 'Spell_Frost_FrostArmor02', 'Movement speed reduced.', DURATION_4S,
            aura(AURA_MOD_DECREASE_SPEED, -30, 0), FROST),
    heal(94534, 'Shadow Mend', 'Spell_Shadow_LifeDrain02', 'Heals the Spellblade.'),
    heal(94535, 'Holy Mend', 'Spell_Holy_FlashHeal', 'Heals the Spellblade.'),
    heal(94536, 'Siphoning Edge', 'Spell_Shadow_LifeDrain02', 'Heals the Spellblade.'),   # retired with it
    look(94537, 'Spell Sigil', 'Spell_Arcane_MindMastery', 268, TARGET_UNIT_TARGET_ANY),
    look(94538, 'Spellcatch', 'Spell_Frost_IceShock', 7962),
    look(94539, 'Unleashed', 'Spell_Arcane_ArcanePotency', 965),
    *[buff(94540 + school * 3 + strength, 'Spellblade', SPELLBLADE_ICON, '', DURATION_INFINITE,
           {1: aura(AURA_DUMMY, 1, 0)}, hidden=True) for school in range(6) for strength in range(3)],
    *[strike(94558 + i, 'Sigil Burst', 'Spell_Arcane_MindMastery', school, visual)
      for i, (school, visual) in enumerate(((FIRE, 2253), (FROST, 13), (ARCANE_SCHOOL, 7749), (NATURE, 173),
                                             (SHADOW, 3057), (HOLY, 7250)))],
]
for _spell in BATCH2_SPELLS:
    _id = _spell['id']
    if _id in (94360, 94390, 94420):                # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _id == 94420:                                # the melee hits that land (spell_proc has its rules)
        _spell['set'] = {**_spell['set'], 'ProcFlags': PROC_DONE_MELEE_AUTO_ATTACK | PROC_DONE_MELEE_SPELL,
                         'ProcChance': 101}
    if _id == 94385:                                # Soul Trance: the Warlock's family, one Unstable Affliction
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': WARLOCK_FAMILY, 'ProcCharges': 1}
    if 94975 <= _id <= 94989:                       # the Crown Volley's Icicles, each from its place in the ring
        _spell['set'] = {**_spell['set'], 'Speed': 30.0}
    if _id == 94537:                                # the tether flies from the Bound Spell's target to the mark
        _spell['set'] = {**_spell['set'], 'Speed': 30.0}
    if 94540 <= _id <= 94557:                       # the weapon's glow: its school, its strength
        _spell['visual'] = 'BladeGlow%d' % (_id - 94540)
    if _id == 94402:                                # Chaos Gaze: Eye Beam (DH family 14, flag 0x40) 10 sec sooner,
        _spell['effects'] = {1: {**aura(AURA_ADD_FLAT_MODIFIER_, -10000, SPELLMOD_COOLDOWN), 'Mask': 0x40}}
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': 14}    # a modifier, so the client's button agrees
    if _id == 94406:                                # a stack a glaive, 4 over each enemy
        _spell['set'] = {**_spell['set'], 'StackAmount': 4}
    if _id == 94383:
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    if _id == 94377:                                # the wisp flies from the enemy to the Hero
        _spell['set'] = {**_spell['set'], 'Speed': 20.0}
    # Their looks: Soul Link's on the Fragments, Corruption's on the Tormented and the Fel Glaive, Immolate's flames
    # on the Searing Bolts and the Blade Burn, Sprint's on Momentum,
    # Chains of Ice's on the Sigil-bound, Arcane Power's glow on Unleashed and Spellsurge.
    _visual = {94376: 969, 94382: 8629, 94406: 8629, 94409: 46, 94412: 6, 94384: 2736, 94385: 2736,
               94437: 4370, 94438: 12328, 94445: 2736, 94447: 4370, 94448: 46}.get(_id)
    if _visual:
        _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
    if _id == 94413:                                # Fel Barrage's fel hands while the overcharge lasts
        _spell['visual'] = 'FelBarrage'
    if _id in (94407, 94408):                       # a small fel fire hit as the bolt lands
        _spell['visual'] = 'ImmolationAuraPulse'
    # Struck wherever their target stands (none is a spell the Hero casts).
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += BATCH2_SPELLS
# The Spellblade's weapon glow (94540-94557): the Bound school's in the Hero's hands, faint, bright and at Spellsteel
# (10) blazing, then on the weapons too. Blizzard's own effects: Fire's, Frost's, Arcane's, lightning, shadow, holy.
KIT_LEFT_WEAPON, KIT_RIGHT_WEAPON = 9, 10
BLADE_GLOWS = ((45, 4313, 3350, 4094), (117, 121, 127, 3985), (272, 392, 392, 3371), (146, 88, 293, 0),
               (17, 3097, 623, 0), (135, 130, 119, 0))
for _school, (_faint, _bright, _blazing, _weapon) in enumerate(BLADE_GLOWS):
    for _strength, _fx in enumerate((_faint, _bright, _blazing)):
        _i = _school * 3 + _strength
        _slots = {KIT_LEFT_HAND: _fx, KIT_RIGHT_HAND: _fx, KIT_HEAD: 0, KIT_CHEST: 0, KIT_BASE: 0, 'sound': None,
                  'procs': False}
        if _strength == 2 and _weapon:
            _slots.update({KIT_LEFT_WEAPON: _weapon, KIT_RIGHT_WEAPON: _weapon})
        VISUALS[f'BladeGlow{_i}'] = {'copy': 32, 'id': 17047 + _i, 'clear': ('precast', 'cast', 'impact'),
                                     'kits': {'state': (15997 + _i, _slots)}}
ICONS += [HARVEST_ICON, FEL_BARRAGE_ICON, SPELLBLADE_ICON, 'Spell_Shadow_Haunting', 'Spell_Shadow_Twilight',
          'Ability_DemonHunter_EyeBeam', 'Ability_DemonHunter_FelRush', 'Ability_Mage_MoltenArmor',
          'Spell_Frost_FrostArmor02', 'Spell_MageArmor', 'Ability_Warrior_InnerRage', 'Spell_Arcane_FocusedPower',
          'Spell_Fire_FelFireNova', 'Spell_Shadow_AbominationExplosion', 'Spell_Shadow_PsychicScream',
          'Spell_Shadow_SoulGem', 'Spell_Fire_FlameBolt', 'Spell_Frost_FrostBolt02', 'Spell_Arcane_Arcane04',
          'Spell_Fire_Fireball', 'Spell_Nature_Lightning', 'Spell_Shadow_ShadowBolt', 'Spell_Holy_HolyBolt',
          'Spell_Frost_FrostNova', 'Spell_Nature_WispSplode', 'Spell_Nature_StormReach', 'Spell_Shadow_ShadowFury',
          'Spell_Holy_HolyNova', 'Spell_Arcane_ArcanePotency', 'Spell_Arcane_MindMastery',
          'Spell_Arcane_ArcaneResilience', 'Spell_Fire_Immolation', 'Spell_Shadow_LifeDrain02', 'Spell_Holy_FlashHeal',
          'Spell_Frost_IceShock']

# ---- Batch 2's runes (94000 on: 30 ids a rune by its number, 94000 + (rune - 67) x 30): the aura, the 15 markers,
# the spells (src/runes.cpp's striker runes). Their icons are the game's own until their art is painted.
VENOM_ICON, NIGHT_ICON, TEMPEST_ICON = 'Ability_Rogue_Disembowel', 'Ability_Rogue_Rupture', 'Ability_Whirlwind'
SPELLMOD_CHANCE_OF_SUCCESS = 18
POISON_FLAGS = (0x2000 | 0x10000 | 0x10000000, 0, 0)    # Instant, Deadly and Wound Poison
AMBUSH_FLAGS = (0x200, 0, 0)
FAN_OF_KNIVES, DISTRACT, FAN_OF_KNIVES_FLAG = 51723, 1725, 0x40000     # Fan of Knives' family flag: its second word
POISON_BOMB_ICON = 'INV_Misc_Bomb_08'
PROC_DONE_RANGED_SPELL = 0x100
# The abilities the Venomweaver teaches (and the Nightmantle's retired Shadow Ambush): the Rogue's spellbook tab, their
# own facing.
SPELL_CLASSES.update({94021: 'ROGUE', 94023: 'ROGUE', 94026: 'ROGUE', 94027: 'ROGUE', 94049: 'ROGUE'})
# The Nightmantle's Shadow Ambush, retired with it (the Scarlet Craving took its place; the server takes it back from
# whoever holds it): kept, unused, so its id stays the same spell.
SHADOW_AMBUSH = action(94049, 'Shadow Ambush', 'Ability_Rogue_Ambush',
                       'Ambush your target from the shadows, in or out of stealth: your Ambush, for 3 Shades (none in '
                       'Stealth or Vanish). Each calls a Shadow Clone.', 0,
                       target=TARGET_UNIT_TARGET_ENEMY, range_index=RANGE_MELEE)
SHADOW_AMBUSH['set'] = {**SHADOW_AMBUSH['set'], 'PowerType': POWER_ENERGY, 'ManaCost': 40,
                        'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1000}
SHADOW_AMBUSH['tooltip'] = SHADOW_AMBUSH['description']
BATCH2_MODIFIERS = [
    # The Venomweaver, three a slot since 2026-12-24 (its Catalog Layout): Seeping Venom, Lethal Dose, Pandemic,
    # Leeching Venom, Venom Cycle and Envenomed Blades retired (markers never worn).
    (94001, VENOM_ICON, [('Virulent Coating', 'Mutilating Venom', 'Concentrated Dose', 'Seeping Venom',
                          'Cruel Venom'),
                         ('Lethal Dose', 'Clinging Cloud', 'Pandemic', 'Spreading Venom', 'Hungering Venom'),
                         ('Venom Rush', 'Leeching Venom', 'Relentless Venom', 'Venom Cycle', 'Envenomed Blades')]),
    # The Scarlet Craving, three a slot (2026-12-24): Lacerate, Deep Gash, Open Veins, Crimson Fuel, Bursting Veins and
    # Blood Frenzy retired (their hidden markers kept, never reused).
    (94031, NIGHT_ICON, [('Serrated Edge', 'Lacerate', 'Deep Gash', 'Open Veins', 'Crimson Fuel'),
                         ('Lingering Dosage', 'Quickened Dosage', 'Virulent Blood', 'Sanguine Toxin',
                          'Hemorrhagic Fever'),
                         ('Sanguine Pact', 'Blood in the Water', 'Bursting Veins', 'Red Harvest', 'Blood Frenzy')]),
    # The Tempest of Steel, three a slot since 2026-12-24 (its Catalog Layout): Teeming Gale new in Converging Gale's
    # marker; Honed, Bleeding, Shredding and Executing Steel, Storm Rage and Steel Wind retired (markers never worn).
    (94061, TEMPEST_ICON, [('Long Gale', 'Wide Gale', 'Twin Gale', 'Teeming Gale', 'Storm Lash'),
                           ('Honed Steel', 'Bleeding Steel', 'Gathering Storm', 'Shredding Steel', 'Executing Steel'),
                           ('Storm Rage', 'Steel Wind', 'Ceaseless Whirl', 'Tailwind', 'Steel Squall')]),
]
BATCH2_SPELLS = [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                      hidden=True)
                 for first, icon, modifiers in BATCH2_MODIFIERS
                 for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
BATCH2_SPELLS += [
    # The Venomweaver.
    buff(94000, 'Rune of the Venomweaver', VENOM_ICON,
         'Your poisons and Mutilate add Toxin to enemies, up to 12. Envenom bursts it for Nature damage that grows '
         'with every Toxin, and Energy back, and a Venom Cloud spreads your Deadly Poison to enemies nearby.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(94016, 'Toxin', 'Ability_Rogue_DualWeild', 'Toxin gathers here; Envenom bursts it.', DURATION_20S,
            aura(AURA_DUMMY, 1, 0), NATURE),
    strike(94017, 'Toxin Burst', VENOM_ICON, NATURE, modifiers=True),
    {key: value for key, value in ground(94018, 'Venom Cloud', 'Ability_Poisons', None, DURATION_3S).items()
     if key != 'visual'},
    # 94019 (Leeching Venom's heal), 94020 (Envenomed Blades): retired, kept defined, never cast
    heal(94019, 'Leeching Venom', 'Ability_Rogue_DualWeild', 'The burst mends you.'),
    family_mod(94020, 'Envenomed Blades', 'Ability_Poisons', 'Your poisons have a 15% higher chance to apply.',
               DURATION_6S, ROGUE_FAMILY, POISON_FLAGS, AURA_ADD_FLAT_MODIFIER, SPELLMOD_CHANCE_OF_SUCCESS, 15),
    # Its abilities: Venom Burst (Fan of Knives' copy: its cost, its knives' look; the burst about the Hero is the
    # script's) and its hit in Fan of Knives' family (its talents raise it); Poison Bomb (Distract's throw at a spot
    # within 20 yards), its cloud and second; Lethal Dosage (a melee ability on its target); Assassin's Edge, the buff
    # whose proc applies every poison.
    {'id': 94021, 'copy': FAN_OF_KNIVES, 'name': 'Venom Burst', 'icon': 'Ability_Rogue_FanofKnives',
     'description': 'A burst of venom about you: every enemy within 10 yards takes 15% of your attack power as '
                    'Nature damage and 2 Toxin, and your weapons\' poisons as Fan of Knives would apply them.',
     'tooltip': '', 'set': {'SpellFamilyName': ROGUE_FAMILY, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0},
     'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                     'TargetA': TARGET_UNIT_CASTER, 'TargetB': 0, 'RadiusIndex': 0}},
     'clear': [2, 3]},
    strike(94022, 'Venom Burst', 'Ability_Rogue_FanofKnives', NATURE, modifiers=True),
    {'id': 94023, 'copy': DISTRACT, 'name': 'Poison Bomb', 'icon': POISON_BOMB_ICON,
     'description': 'Throw a bomb of poison at a spot within 20 yards: a cloud of 8 yards for 6 sec, each second '
                    'dealing 35% of your attack power as Nature damage and a Toxin to every enemy in it.',
     'tooltip': '', 'set': {'SpellFamilyName': ROGUE_FAMILY, 'SpellFamilyFlags0': 0, 'Category': 0,
                            'CategoryRecoveryTime': 0, 'RecoveryTime': 15000, 'ManaCost': 35, 'SpellMechanic': 0,
                            'RangeIndex': RANGE_20, 'AuraInterruptFlags': 0, 'BaseLevel': 1, 'SpellLevel': 1},
     'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                     'TargetA': TARGET_UNIT_DEST_AREA_ENEMY, 'TargetB': 0, 'RadiusIndex': RADIUS_8}},
     'clear': [2, 3]},
    {key: value for key, value in ground(94024, 'Poison Bomb', POISON_BOMB_ICON, None, DURATION_6S).items()
     if key != 'visual'},
    strike(94025, 'Poison Bomb', POISON_BOMB_ICON, NATURE, modifiers=True),
    {'id': 94026, 'copy': SINISTER_STRIKE, 'name': 'Lethal Dosage', 'icon': 'Ability_Rogue_DeadlyBrew',
     'description': 'Doubles the Toxin on the enemy (up to 12) and sets your Deadly Poison on it to 5 doses: your '
                    'best one, laid if it is not there. Melee range.',
     'tooltip': '', 'set': {'SpellFamilyName': ROGUE_FAMILY, 'SpellFamilyFlags0': 0, 'ManaCost': 10,
                            'RecoveryTime': 45000, 'SpellVisual': 5100},
     'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                     'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
     'clear': [2, 3]},
    {**action(94027, "Assassin's Edge", 'Ability_Rogue_HungerforBlood',
              'For 10 sec, each of your Rogue abilities that lands on an enemy applies every poison you can use, '
              'fills its Toxin to 12, and discharges 6% of your attack power as Nature damage for each Toxin on it '
              'to every enemy within 8 yards.',
              60000),
     'tooltip': 'Your Rogue abilities apply every poison, fill Toxin and discharge it around the enemy.',
     'unset': {'Attributes': 0x10000}, 'procs': PROC_DONE_MELEE_SPELL | PROC_DONE_RANGED_SPELL,
     'effects': {1: aura(AURA_DUMMY, 1, 0)}, 'clear': [1, 2, 3]},
    # The Scarlet Craving (the Nightmantle once: its old mantle, 94047, kept unused; its Cravings and Scarlet Clones
    # gone, 94048 and 94053 with them). Bloody Dosage and the Bloody poisons: BLOODY_SPELLS (95560 on).
    buff(94030, 'Rune of the Scarlet Craving', NIGHT_ICON,
         'Each of your bleeds on an enemy makes your bleeds on it deal 20% more. Shadow Dance becomes Bloody Dosage: '
         'for 10 sec, the poisons you apply land as bleeds.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94046, 'Open Wounds', 'Ability_Rogue_HungerforBlood',
         'Your bleeds on your target: each makes your bleeds on it deal 20% more.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=10),
    family_mod(94047, 'Nightmantle', NIGHT_ICON, 'You fight as in Shadow Dance; Ambush costs 30 less Energy.',
               DURATION_6S, ROGUE_FAMILY, AMBUSH_FLAGS, AURA_ADD_FLAT_MODIFIER, SPELLMOD_COST, -30),
    SHADOW_AMBUSH,
    dot(94050, 'Serrated Edge', 'Spell_Shadow_LifeDrain', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(94051, 'Serrated Edge', 'Spell_Shadow_LifeDrain', PHYSICAL),
    strike(94052, 'Red Harvest', 'Spell_DeathKnight_BloodBoil', PHYSICAL),
    # The Tempest of Steel.
    buff(94060, 'Rune of the Tempest of Steel', TEMPEST_ICON,
         'Whirlwind pulls your Steel Cyclones to you and sets a new one spinning through the pack for 8 sec, cutting '
         'nearby enemies every second. Heroic Strike and Cleave whip it: its next cut deals 100% more.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    strike(94076, 'Steel Cyclone', TEMPEST_ICON, PHYSICAL, modifiers=True),
    buff(94077, 'Steel Cyclone', TEMPEST_ICON, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}, hidden=True),
    buff(94078, 'Whipped', 'Ability_Warrior_Cleave', '', DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)}, hidden=True),
    # 94079-94081 (Bleeding Steel, its tick, Steel Wind): retired with their options, kept defined, never cast.
    dot(94079, 'Bleeding Steel', 'Ability_Gouge', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(94080, 'Bleeding Steel', 'Ability_Gouge', PHYSICAL),
    heal(94081, 'Steel Wind', 'Ability_Warrior_SecondWind', 'A cyclone fading mends you.'),
]
for _spell in BATCH2_SPELLS:
    _id = _spell['id']
    if _id in (94000, 94030, 94060):               # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if 'procs' in _spell:
        _spell['set'] = {**_spell['set'], 'ProcFlags': _spell.pop('procs'), 'ProcChance': 101}
    if _id == 94016:                                # a stack a Toxin, 12 at most
        _spell['set'] = {**_spell['set'], 'StackAmount': 12}
    if _id in (94020, 94027, 94047):                # lasting buffs, not one use
        _spell['set'] = {**_spell['set'], 'ProcCharges': 0}
    if _id in (94017, 94022, 94025, 94051, 94076, 94080):   # the rune's strikes never crit
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    if _id == 94022:                                # Fan of Knives' family: its talents raise Venom Burst
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': ROGUE_FAMILY, 'SpellFamilyFlags1': FAN_OF_KNIVES_FLAG}
    if _id == 94027:                                # Assassin's Edge: 10 sec, 15 Energy, on the global cooldown
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': ROGUE_FAMILY, 'DurationIndex': DURATION_10S,
                         'PowerType': POWER_ENERGY, 'ManaCost': 15, 'StartRecoveryCategory': GCD_CATEGORY,
                         'StartRecoveryTime': 1000, 'SpellVisual': 11821}      # Hunger for Blood's look
    if _id not in SPELL_CLASSES:                    # the abilities taught keep their own facing
        _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
# Their looks, Blizzard's: Envenom's impact on the burst, Poison Cloud's green ground (the Venom Cloud's and Poison
# Bomb's), the poisons' drip on the Toxin and on Venom Burst's and Poison Bomb's hits; Hunger for Blood's for the
# Shadow Dance's wisps for the old mantle, Rupture's blood on Serrated Edge, Blood Boil's burst on Red Harvest;
# Cyclone's tornado on the Steel Cyclone,
# Whirlwind's swirl on its cuts, Sweeping Strikes' gleam on a whipped one, Rupture's blood, Flash Heal's light,
# Clearcasting's glow.
for _visual, _ids in ((8144, (94017,)), (10397, (94018, 94024)), (5100, (94016, 94022, 94025)),
                      (3077, (94019, 94081)),
                      (2736, (94020,)), (11827, (94047,)), (8206, (94077,)),
                      (223, (94076,)), (211, (94078,)), (250, (94079, 94050)), (5119, (94080, 94051)),
                      (11117, (94052,))):
    for _spell in BATCH2_SPELLS:
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
SPELLS += BATCH2_SPELLS
ICONS += [VENOM_ICON, NIGHT_ICON, TEMPEST_ICON, 'Ability_Rogue_DualWeild', 'Ability_Poisons', 'Ability_Vanish',
          'Ability_Rogue_Ambush', 'Ability_Warrior_Cleave', 'Ability_Rogue_FanofKnives', POISON_BOMB_ICON,
          'Ability_Rogue_DeadlyBrew', 'Ability_Rogue_HungerforBlood', 'Ability_Rogue_Rupture',
          'Spell_Shadow_LifeDrain']
# ---- The second batch of new runes (67-83; runes.cpp's sections of theirs, each one's doc in the rework's plans):
# 94000 + (rune id - 67) x 30, each the rune, its 15 markers (+ slot * 5 + choice) and then its spells. Here 94270 the
# Exorcist, 94300 the Deathcaller, 94330 the Thornstorm.
EXORCIST_ICON, DEATHCALLER_ICON, THORNSTORM_ICON = ('Spell_Holy_Excorcism_02', 'Spell_Shadow_DeathCoil',
                                                    'Spell_Nature_Thorns')
DEATHKNIGHT_FAMILY = 15
SPELLMOD_RANGE = 5
HOLY_WRATH_FLAGS = (0, 0x200000, 0)
BLOOD_PLAGUE = 55078
ROTTING_PLAGUE_VISUAL = 11095                   # Unholy Blight's green swarm
MISSILE_SPEED = 28.0


def flying(spell_id, name, icon, school, visual):
    """A strike that flies to its target and can crit (its amount set by the script)."""
    spell = strike(spell_id, name, icon, school, visual)
    spell['set'] = {**spell['set'], 'Speed': MISSILE_SPEED}
    return spell


# The Deathcaller's and the Thornstorm's 15 markers keep their places; three a slot, each plays nine of them
# (runes.cpp's Laid). Wraith Hoard took Hungering Dead's marker (94301). Retired with their options: Plague Wraiths,
# Frozen Wraiths, Rebound, Reaper's Coil, Bitter Frost, Necrotic Mark; Overgrowth, Cyclone of Thorns, Festering
# Thorns, Lunar Thorns, Bursting Bramble, Nature's Fury.
SECOND_BATCH_MODIFIERS = [
    # The Exorcist, three a slot since 2026-12-24 (its Catalog Layout): Divine Fervor, Crowded Hallow, Exorcist's
    # Wrath, Hastened Judgement, Hallowed Echo and Zealous Exorcism retired (markers never worn).
    (94271, EXORCIST_ICON, [('Deep Sanctity', 'Searing Exorcism', 'Divine Fervor', 'Crowded Hallow',
                             'Sacred Soil'),
                            ("Exorcist's Wrath", 'Lingering Sanctity', 'Hastened Judgement', 'Wrath Unleashed',
                             'Judged'),
                            ('Purging Flames', 'Sanctified Wrath', 'Censure', 'Hallowed Echo', 'Zealous Exorcism')]),
    (94301, DEATHCALLER_ICON, [('Wraith Hoard', 'Plague Wraiths', 'Restless Dead', "Death's Chorus",
                                'Frozen Wraiths'),
                               ('Long Ricochet', 'Rebound', "Reaper's Coil", 'Festering Coil', 'Rotting Ricochet'),
                               ('Bitter Frost', 'Soul Harvest', 'Wraith Bomb', 'Necrotic Mark',
                                'Howling Legion')]),
    (94331, THORNSTORM_ICON, [('Moonthorn', 'Swarming Thorns', 'Into the Thicket', 'Overgrowth',
                               'Rebounding Briars'),
                              ('Raging Storm', 'Gale of Thorns', 'Gathering Storm', 'Cyclone of Thorns',
                               'Barbed Gale'),
                              ('Festering Thorns', 'Lingering Barbs', 'Lunar Thorns', 'Bursting Bramble',
                               "Nature's Fury")]),
]
SECOND_BATCH = [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                     hidden=True)
                for first, icon, modifiers in SECOND_BATCH_MODIFIERS
                for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
SECOND_BATCH += [
    # The Exorcist: its aura frees Exorcism of its cooldown and lets the Judgements reach 30 yards (the Paladin's
    # family: the client shows both).
    buff(94270, 'Rune of the Exorcist', EXORCIST_ICON,
         'Exorcism has no cooldown and hallows the ground around its target, adding Sanctity. Judgement on an enemy '
         'there, or Holy Wrath, detonates it for Holy damage to every enemy in the ground. From 3 Sanctity the '
         'ground burns.',
         DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0),
          2: {**aura(AURA_ADD_FLAT_MODIFIER_, -15000, SPELLMOD_COOLDOWN), 'Mask': EXORCISM_FLAGS},
          3: {**aura(AURA_ADD_FLAT_MODIFIER, 20, SPELLMOD_RANGE), 'Mask': JUDGEMENT_FLAGS}}),
    {key: value for key, value in ground(94286, 'Hallowed Ground', 'Spell_Holy_Excorcism', None,
                                         DURATION_12S).items() if key != 'visual'},
    buff(94287, 'Sanctity', 'Spell_Holy_Excorcism',
         'Your Judgement or Holy Wrath detonates your Hallowed Ground: 30% of your spell power for each Sanctity.',
         DURATION_30S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=8),
    strike(94288, 'Hallowed Detonation', 'Spell_Holy_Excorcism', HOLY, 324),
    look(94289, 'Hallowed Detonation', 'Spell_Holy_Excorcism', VISUAL_HOLY_NOVA),
    strike(94290, 'Hallowed Burn', 'Spell_Holy_InnerFire', HOLY),
    dot(94291, 'Purging Flames', 'Spell_Holy_SearingLight', HOLY, DURATION_6S, 'Holy damage every second.'),
    strike(94292, 'Purging Flames', 'Spell_Holy_SearingLight', HOLY),
    # 94293 (Hallowed Echo) and 94296 (Zealous Exorcism): retired with their options, kept defined, never cast.
    strike(94293, 'Hallowed Echo', 'Spell_Holy_Excorcism', HOLY, 324),
    buff(94294, 'Sanctified Wrath', 'Spell_Holy_RighteousFury', 'Holy damage increased.', DURATION_10S,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 4, HOLY)}),
    harmful(94295, 'Censure', 'Spell_Holy_SealOfWrath', 'Takes 18% more Holy damage from its exorcist.', DURATION_8S,
            aura(AURA_DUMMY, 1, 0), HOLY),
    buff(94296, 'Zealous Exorcism', 'Spell_Holy_Excorcism_02', 'Your next Exorcisms add 2 Sanctity each.',
         DURATION_20S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=2),
    strike(94297, 'Searing Exorcism', 'Spell_Holy_Excorcism_02', HOLY, 324),
    # The Deathcaller: the Wraiths' buffs only count them (Death Coil costs its Runic Power: a Wraith once made it
    # free, and one nearly always waited).
    buff(94300, 'Rune of the Deathcaller', DEATHCALLER_ICON,
         'Spell power powers your Death Knight spells. Your diseases raise Wraiths and give Runic Power; Death Coil '
         'hurls a Wraith for half its damage and may ready a Death rune. Blood Strike lays Blood Plague; Plague '
         'Strike and Scourge Strike lay Rotting Plague.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94316, 'Frost Wraith', 'Spell_DeathKnight_FrostFever',
         'A Frost Wraith waits at your side. Your next Death Coil hurls it.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=7),        # 5 at most, Wraith Hoard 7
    buff(94317, 'Shadow Wraith', 'Spell_DeathKnight_BloodPlague',
         'A Shadow Wraith waits at your side. Your next Death Coil hurls it.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=7),
    flying(94318, 'Frost Wraith', 'Spell_DeathKnight_FrostFever', FROST, 13),
    flying(94319, 'Shadow Wraith', 'Spell_DeathKnight_BloodPlague', SHADOW, 10755),
    flying(94320, 'Frost Wraith', 'Spell_DeathKnight_FrostFever', FROST, 11152),
    flying(94321, 'Shadow Wraith', 'Spell_DeathKnight_BloodPlague', SHADOW, VISUAL_MIND_BLAST),
    # 94322-94324 (Bitter Frost and its tick, Plague Wraiths' burst): retired with their options.
    flying(94325, 'Wraith Strike', 'Spell_Shadow_Haunting', SHADOW, 10755),
    flying(94326, 'Wraith Bomb', 'Spell_Shadow_CorpseExplode', SHADOW, 11452),
    # 94327 (Necrotic Mark): retired with it.
    buff(94328, 'Soul Harvest', 'Spell_Shadow_SoulLeech_3', 'Frost and Shadow damage increased by 4% a stack.',
         DURATION_10S, {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 4, FROST | SHADOW)}, stacks=5),
    # Scourge Strike's disease: Blood Plague's copy (a disease the Death Knight's strikes and Blood Boil count), its
    # tick the script's; no family (nothing of Blood Plague's reaches it), no caster modifiers (in its tick already).
    {'id': 94329, 'copy': BLOOD_PLAGUE, 'name': 'Rotting Plague', 'icon': 'Spell_Shadow_CreepingPlague',
     'description': 'Scourge Strike lays Rotting Plague: Shadow damage every 3 sec for 15 sec.',
     'tooltip': 'Shadow damage every 3 sec.',
     'set': {**NO_FAMILY, **SCRIPTED, 'SpellVisual': ROTTING_PLAGUE_VISUAL},
     'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_PERIODIC_DAMAGE}}},
    # The Thornstorm.
    buff(94330, 'Rune of the Thornstorm', THORNSTORM_ICON,
         'Moonfire and your spreading Insect Swarm plant Thorns in enemies, up to 5 each. Each Hurricane strike tears '
         'every Thorn out for Nature damage, and its first strike pulls nearby enemies in.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    harmful(94346, 'Thorn', 'Spell_Nature_Thorns', 'Thorns grow here; Hurricane tears them out.', DURATION_20S,
            aura(AURA_DUMMY, 1, 0), NATURE),
    strike(94347, 'Thornstorm', 'Spell_Nature_Thorns', NATURE, 201),
    # 94348 (Cyclone of Thorns), 94351-94353 (Bursting Bramble, Festering Thorns, Nature's Fury): retired with their
    # options.
    dot(94349, 'Lingering Barbs', 'Spell_Nature_NatureTouchDecay', NATURE, DURATION_6S, 'Nature damage every second.'),
    strike(94350, 'Lingering Barbs', 'Spell_Nature_NatureTouchDecay', NATURE),
]
# Their looks (Blizzard's: Exorcism's impact and Holy Nova's ring, Holy Fire's burn, the Judgement's mark; Icy Veins'
# frost and Bone Shield's circling bones on the Wraiths, Frostbolt's and Death Coil's flight, Icy Touch's and Mind
# Blast's impacts; Thorns' brambles, a bleed),
# their families (the rune aura's and Wrath Unleashed's modifiers the Paladin's, the Wraiths' the Death Knight's),
# Thorns' stacks.
for _spell in SECOND_BATCH:
    _id = _spell['id']
    if _id in (94270, 94300, 94330):                # the runes' own auras: hidden as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _id == 94270:
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': PALADIN_FAMILY}
    if _id in (94316, 94317):
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': DEATHKNIGHT_FAMILY}
    if _id == 94279:                                # Wrath Unleashed: Holy Wrath 15 sec sooner
        _spell['effects'] = {1: {**aura(AURA_ADD_FLAT_MODIFIER_, -15000, SPELLMOD_COOLDOWN), 'Mask': HOLY_WRATH_FLAGS}}
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': PALADIN_FAMILY}
    if _id == 94346:                                # a stack a Thorn
        _spell['set'] = {**_spell['set'], 'StackAmount': 5}
    _visual = {94316: 10148, 94317: 11539, 94291: 3400, 94349: 250, 94346: 201, 94294: 2736,
               94328: 2736, 94295: 5651}.get(_id)
    if _visual:
        _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += SECOND_BATCH
# The Wraiths' coils: Death Coil's own missile and impact (spells/DK_DeathCoil, Blizzard's), half again as large, in
# the Wraith's colors (recolored: icy blue, deep violet), on the hurled Wraiths, their ricochets and rebounds; the
# violet one on the Wraiths' area strikes too (Wraith Bomb, the waiting Wraiths' strikes):
# a skull flies to every enemy they reach.
DEATH_COIL_VISUAL = 10755
WRAITH_COILS = {'Frost': ((0.45, 0.8, 1.0), 8901, 17044, 15994, (94318, 94320)),
                'Shadow': ((0.62, 0.25, 1.0), 8903, 17045, 15995, (94319, 94321, 94325, 94326))}
# The Soul Fragments' souls (visual 17046): Lightning Shield's circling orbs (Blizzard's, spells/DH_SoulFragments) in
# a pale spectral violet.
EFFECTS['SoulFragmentsOrbs'] = {'model': 'DH_SoulFragmentsOrbs', 'effect': 8905, 'shape': 'recolor', 'textures': (),
                                'scale': 1.0, 'options': {'export': 'DH_SoulFragments',
                                                          'base': 'LightningShield_State_Base',
                                                          'tint': (0.72, 0.5, 1.0)}}
for _kind, (_tint, _effect, _visual_id, _kit, _ids) in WRAITH_COILS.items():
    EFFECTS[f'{_kind}WraithCoil'] = {'model': f'DK_{_kind}WraithCoil', 'effect': _effect, 'shape': 'recolor',
                                     'textures': (), 'scale': 1.6,
                                     'options': {'export': 'DK_DeathCoil', 'base': 'DeathKnight_DeathCoil_Missile',
                                                 'tint': _tint}}
    EFFECTS[f'{_kind}WraithCoilImpact'] = {'model': f'DK_{_kind}WraithCoilImpact', 'effect': _effect + 1,
                                           'shape': 'recolor', 'textures': (), 'scale': 1.6,
                                           'options': {'export': 'DK_DeathCoil', 'base': 'DeathCoil_Impact_Chest',
                                                       'tint': _tint}}
    VISUALS[f'{_kind}WraithCoil'] = {'copy': DEATH_COIL_VISUAL, 'id': _visual_id, 'clear': ('precast', 'cast'),
                                     'set': {VISUAL_MISSILE_MODEL: f'{_kind}WraithCoil'},
                                     'kits': {'impact': (_kit, {KIT_CHEST: f'{_kind}WraithCoilImpact'})}}
    for _spell in SPELLS:
        if _spell['id'] in _ids:
            _spell['visual'] = f'{_kind}WraithCoil'
ICONS += [EXORCIST_ICON, DEATHCALLER_ICON, THORNSTORM_ICON, 'Spell_Shadow_CreepingPlague', 'Spell_Holy_Excorcism',
          'Spell_Holy_SearingLight', 'Spell_Holy_RighteousFury', 'Spell_Holy_SealOfWrath', 'Spell_DeathKnight_FrostFever',
          'Spell_DeathKnight_BloodPlague', 'Spell_Frost_ChillingBlast', 'Spell_Shadow_Haunting',
          'Spell_Shadow_CorpseExplode', 'Spell_Shadow_DeathScream', 'Spell_Shadow_SoulLeech_3', 'Spell_Nature_Cyclone',
          'Spell_Nature_NatureTouchDecay', 'Spell_Nature_StrangleVines', 'Spell_Nature_InsectSwarm',
          'Spell_Nature_StarFall']


# ---- The second batch of new runes (67-83: 94000 + (rune - 67) x 30, 30 ids a rune): the Wildfire Trapper (70,
# 94090), the Fel Tempest (71, 94120), the Plaguefield (72, 94150); each the rune, its 15 markers (+ slot * 5 +
# choice) and then its spells (src/runes.cpp's sections of theirs). Blizzard's looks on them (no new art).
TRAPPER_ICON, TEMPEST_ICON, PLAGUEFIELD_ICON = ('Spell_Fire_SelfDestruct', 'Ability_DemonHunter_GlaiveTempest',
                                                'Spell_Shadow_PlagueCloud')
WILD_MODIFIERS = [
    # The Wildfire Trapper, three a slot since 2026-12-24 (its Catalog Layout): Packed Powder, Deep Satchel, Live
    # Fuse, Shrapnel Bomb, Powder Keg and Last Rites retired (markers never worn).
    (94091, TRAPPER_ICON, [('Packed Powder', 'Black Powder', 'Deep Satchel', 'Live Fuse', 'Tripwire'),
                           ('Shrapnel Bomb', 'Heavy Charge', 'Wide Blast', 'Napalm', 'Kindling'),
                           ('Chain Reaction', 'Cluster Volley', "Trapper's Ambush", 'Powder Keg', 'Last Rites')]),
    # The Fel Tempest, three a slot (2026-12-24): Hurricane, Twin Dance, Storm Chaser, Raging Winds, Fel Brand and Fel
    # Scar retired (their hidden markers kept, never reused).
    (94121, TEMPEST_ICON, [('Hurricane', 'Gaze of the Tempest', 'Twin Dance', 'Storm Chaser', 'Eye of Chaos'),
                           ('Raging Winds', 'Wide Gale', 'Dancing Winds', 'Searing Winds', 'Fel Surge'),
                           ('Fel Brand', 'Eye in the Storm', 'Dancing Tempest', 'Fel Scar', 'Gathering Storm')]),
    # The Plaguefield laid out in three choices (2026-12-24): Unending Decay, Mass Grave, Chain Eruption, Heartrot,
    # Grave Hunger and Shifting Grave retired (their markers never worn again).
    (94151, PLAGUEFIELD_ICON, [('Virulent Ground', 'Desecration', 'Festering Ground', 'Unending Decay', 'Mass Grave'),
                               ('Boiling Ground', 'Chain Eruption', 'Heartrot', 'Seething Eruption',
                                'Bursting Rot'),
                               ('Lingering Rot', 'Rotting Blades', 'Plague Burst', 'Grave Hunger',
                                'Shifting Grave')]),
]
WILD_SPELLS = [buff(first + slot * 5 + choice, name, icon, '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
                    hidden=True)
               for first, icon, modifiers in WILD_MODIFIERS
               for slot, names in enumerate(modifiers) for choice, name in enumerate(names)]
WILD_SPELLS += [
    # The Wildfire Trapper.
    buff(94090, 'Rune of the Wildfire Trapper', TRAPPER_ICON,
         'Your traps and Black Arrow load Wildfire Bombs, up to 4. Raptor Strike and Mongoose Bite throw them all, '
         'and every Bomb that bursts brings your traps and Black Arrow back 1 sec '
         'sooner.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94106, 'Wildfire Bombs', 'INV_Misc_Bomb_05', 'A Wildfire Bomb a stack. Your next Raptor Strike throws them '
         'all.', DURATION_30S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=6),
    melee_strike(94107, 'Wildfire Bomb', 'INV_Misc_Bomb_05', FIRE),
    # 94108, 94109 (Shrapnel Bomb): retired, kept defined, never cast
    dot(94108, 'Shrapnel', 'Ability_Gouge', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    strike(94109, 'Shrapnel', 'Ability_Gouge', PHYSICAL),
    {**{key: value for key, value in ground(94110, 'Napalm', 'Spell_Fire_Incinerate', None, DURATION_6S).items()
        if key != 'visual'}},
    strike(94111, 'Napalm', 'Spell_Fire_Incinerate', FIRE),
    # The Fel Tempest.
    buff(94120, 'Rune of the Fel Tempest', TEMPEST_ICON,
         'Blade Dance spins up a Fel Storm and Eye Beam a stronger Greater Fel Storm. Each storm moves through the '
         'pack, striking nearby enemies every second for Fire damage, stronger for each different enemy it has '
         'hit or each time it strikes.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    melee_strike(94136, 'Fel Storm', 'Spell_Nature_Cyclone', FIRE),
    shown(94137, 'Fel Storm', 'Spell_Nature_Cyclone', '', DURATION_INFINITE),
    dot(94138, 'Searing Winds', 'Spell_Fire_FelFireNova', FIRE, DURATION_6S, 'Fire damage every second.'),
    strike(94139, 'Searing Winds', 'Spell_Fire_FelFireNova', FIRE),
    # 94140-94141: Fel Brand's and Fel Scar's, retired with them (2026-12-24).
    harmful(94140, 'Fel Brand', 'Ability_DemonHunter_FieryBrand', 'Takes 8% more damage from the Demon Hunter.',
            DURATION_3S, aura(AURA_MOD_DAMAGE_FROM_CASTER, 8, ALL_SCHOOLS), FIRE),
    melee_strike(94141, 'Fel Scar', 'Spell_Fire_FelFireNova', FIRE),
    # The Plaguefield.
    buff(94150, 'Rune of the Plaguefield', PLAGUEFIELD_ICON,
         'Death and Decay turns the ground into a Plaguefield for 30 sec: enemies in it catch your diseases and '
         'gather Rot, ripe at 10. Blood Boil and Heart Strike erupt the Rot for Shadow '
         'damage.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    {**{key: value for key, value in ground(94166, 'Plaguefield', 'Spell_Shadow_DeathAndDecay', None,
                                            DURATION_30S).items() if key != 'visual'}},
    strike(94167, 'Rot', 'Spell_Shadow_PlagueCloud', SHADOW),
    strike(94168, 'Eruption', 'Spell_DeathKnight_BloodBoil', SHADOW),
    dot(94169, 'Seething Eruption', 'Spell_Shadow_CreepingPlague', SHADOW, DURATION_6S, 'Shadow damage every second.'),
    strike(94170, 'Seething Eruption', 'Spell_Shadow_CreepingPlague', SHADOW),
    harmful(94171, 'Desecration', 'Spell_Shadow_UnholyStrength', 'Takes 13% more damage from the Death Knight.',
            DURATION_2S, aura(AURA_MOD_DAMAGE_FROM_CASTER, 13, ALL_SCHOOLS), SHADOW),
    harmful(94172, 'Rot', PLAGUEFIELD_ICON, 'Rot gathers here: Blood Boil or Heart Strike erupts it. Ripe at 10.',
            DURATION_2S, aura(AURA_DUMMY, 1, 0), SHADOW),
]
for _spell in WILD_SPELLS:
    _id = _spell['id']
    if _id in (94090, 94120, 94150):                # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
# Their looks: Living Bomb's explosion on each Bomb, Rupture's bleed, Hemorrhage's hit, Explosive Trap's burning
# ground for Napalm, Clearcasting on the satchel; Fel Fire's green flames on the storm (its body the Tornado,
# creature 913710), Fel Fireball's impact for the Fel Scar, Flame Shock's burn, Curse of the Elements' mark;
# Desecration's rotting ground for the field, Corpse Explosion's blast for the eruption, Plague Cloud's fumes on the
# rotting, Corruption's seething.
for _visual, _ids in ((10693, (94107,)), (250, (94108,)), (5119, (94109,)), (10389, (94110,)), (8417, (94137,)),
                      (8312, (94141,)), (3445, (94138,)), (785, (94140, 94171)), (8506, (94166,)), (11080, (94168,)),
                      (761, (94172,)), (8629, (94169,)), (2736, (94106,))):
    for _spell in WILD_SPELLS:
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
SPELLS += WILD_SPELLS
# The Rot gathered in the Plaguefield: a stack a disease a second, 10 at most (ripe).
next(spell for spell in SPELLS if spell['id'] == 94172)['set']['StackAmount'] = 10
ICONS += ['INV_Misc_Bomb_05', 'Spell_Nature_Cyclone', 'Spell_DeathKnight_BloodBoil', 'Spell_Shadow_CreepingPlague',
          'Ability_DemonHunter_GlaiveTempest', 'Ability_DemonHunter_FieryBrand']

# ---- The Rune of the Raptor Pack (94910 on; runes.cpp's Raptor Pack section) -------------------------------------
# Its modifier markers (94911 + slot x 5 + choice), its Ferocity, Raptor Rend and its tick, the rakes (Raptor
# Strike's: a share of its hit, armor already in it, never critting again; the Raptors': a melee blow of their own),
# the Raptors' red glow (Enrage's), Alpha Leap's stun, Feeding Frenzy's heal and Circling Pack's ward (96600: group
# 6's own-kit range). The Raptors are creature 913900.
RAPTOR_ICON = 'Ability_Rune_RaptorPack'
# Laid out in three choices (2026-12-24): Deep Rend, Blood Frenzy, Blood Scent, Feeding Frenzy (94933), Circling Pack
# (96600), Bloodlust and Alpha Leap's stun (94932) retired (their markers never worn again); Savage Rakes takes Wide
# Rake's marker (94911).
RAPTOR_MODIFIERS = [('Savage Rakes', 'Deep Rend', 'Blood Frenzy', 'Torn Flesh', 'Blood Scent'),
                    ('Matriarch', 'Long Hunt', 'Pack Tactics', 'Pack Pounce', 'Marked Prey'),
                    ('Feeding Frenzy', 'Primal Bond', 'Alpha Leap', 'Circling Pack', 'Bloodlust')]
RAPTOR_SPELLS = [buff(94911 + slot * 5 + choice, name, RAPTOR_ICON, '', DURATION_INFINITE,
                      {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                 for slot, names in enumerate(RAPTOR_MODIFIERS) for choice, name in enumerate(names)]
_alpha_leap = harmful(94932, 'Alpha Leap', 'Ability_Hunter_Pet_Raptor', 'Stunned.', DURATION_2S,
                      aura(AURA_MOD_STUN, 1, 0), PHYSICAL)
_alpha_leap['set'].update({'Dispel': DISPEL_NONE, 'SpellMechanic': MECHANIC_STUN})
_alpha_leap['set']['AttributesEx3'] &= ~SPELL_ATTR3_DOT_STACKING
RAPTOR_SPELLS += [
    buff(94910, 'Rune of the Raptor Pack', RAPTOR_ICON,
         'Raptor Strike rakes every other enemy within 5 yards in front of you for 50% of its damage. Every enemy it '
         'hits bleeds and gives you a Ferocity, up to 10. Mongoose Bite spends 2 Ferocity for each Raptor it calls, '
         'up to 5. For 10 sec each Raptor leaps to a bleeding enemy every 1.5 sec and rakes it and every enemy '
         'near it.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94926, 'Ferocity', 'Ability_Hunter_Pet_Raptor',
         'Ferocity a stack. Your Mongoose Bite calls a Raptor for every 2.', DURATION_20S,
         {1: aura(AURA_DUMMY, 1, 0)}, stacks=14),
    dot(94927, 'Raptor Rend', 'Ability_Druid_Disembowel', PHYSICAL, DURATION_8S, 'Bleeding every second.'),
    strike(94928, 'Raptor Rend', 'Ability_Druid_Disembowel', PHYSICAL),
    strike(94929, 'Raptor Strike', 'Ability_Druid_Rake', PHYSICAL),
    melee_strike(94930, 'Raptor Rake', 'Ability_Hunter_Pet_Raptor', PHYSICAL),
    buff(94931, 'Raptor', 'Ability_Hunter_Pet_Raptor', '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
         hidden=True),
    _alpha_leap,
    heal(94933, 'Feeding Frenzy', 'Ability_Druid_Disembowel', 'The pack feeds you.'),
    buff(96600, 'Circling Pack', 'Ability_Hunter_Pet_Raptor', 'Your Raptors circle you: damage taken reduced by 10%.',
         DURATION_INFINITE, {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -10, ALL_SCHOOLS)}),
]
for _spell in RAPTOR_SPELLS:
    if _spell['id'] == 94910:                       # the rune's own aura: hidden, as every rune's; its procs: the
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes'],        # attacks on the Hero (spell_proc
                         'ProcFlags': PROC_TAKEN_MELEE_ATTACKS | 0x80 | 0x200,      # keeps the dodged, parried and
                         'ProcChance': 101}                                          # deflected)
    if _spell['id'] in (94928, 94929):              # the bleed's seconds and the share of a hit never crit
        _spell['set'] = {**_spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
# Their looks: Rupture's bleed on Raptor Rend, Swipe's on Raptor Strike's rake, Shred's on the Raptors' rake,
# Enrage's red glow on the Raptors, Clearcasting on the Ferocity; none on the Feeding Frenzy (not the holy light).
for _visual, _ids in ((250, (94927,)), (189, (94929,)), (3950, (94930,)), (870, (94931,)), (0, (94933,)),
                      (2736, (94926,))):
    for _spell in RAPTOR_SPELLS:
        if _spell['id'] in _ids:
            _spell['set'] = {**_spell['set'], 'SpellVisual': _visual}
SPELLS += RAPTOR_SPELLS
# Its painting joins ICONS at the end of the file (a new SpellIcon row: the rows before it keep their ids).
ICONS += ['Ability_Hunter_Pet_Raptor', 'Ability_Druid_Disembowel', 'Ability_Druid_Rake']

# The second batch's rune paintings (icons/spells/Ability_Rune_*.png): each rune's own spell wears its painting.
BATCH2_PAINTINGS = {
    94000: 'Ability_Rune_Venomweaver',
    94030: 'Ability_Rune_ScarletCraving',
    94060: 'Ability_Rune_TempestOfSteel',
    94090: 'Ability_Rune_WildfireTrapper',
    94120: 'Ability_Rune_FelTempest',
    94150: 'Ability_Rune_Plaguefield',
    94180: 'Ability_Rune_MagmaHeart',
    94210: 'Ability_Rune_InfernalLegion',
    94240: 'Ability_Rune_PenitentFlame',
    94270: 'Ability_Rune_Exorcist',
    94300: 'Ability_Rune_Deathcaller',
    94330: 'Ability_Rune_Thornstorm',
    94360: 'Ability_Rune_SoulHarvest',
    94390: 'Ability_Rune_FelBarrage',
    94420: 'Ability_Rune_Spellblade',
    94450: 'Ability_Rune_SpiritTriad',
    94480: 'Ability_Rune_VoidKnight',
}
for _spell in SPELLS:
    if _spell['id'] in BATCH2_PAINTINGS:
        _spell['icon'] = BATCH2_PAINTINGS[_spell['id']]
ICONS += list(BATCH2_PAINTINGS.values())

# The Fel Tempest's storm (94137, worn by creature 913710, an invisible body): our own fel green tornado
# (build_fel_storm.py): two funnels turning opposite ways, their wind flowing up them, the churn at its foot, all
# glowing (additive), and Fel Fire's flames (3282) about it. Effect 8900, visual 16898, kit 15848 (the Fel Tempest's
# blocks: 8800 + 4 x 25, 16850 + 4 x 12, 15800 + 4 x 12).
FEL_GREEN, FEL_PALE, FEL_DARK = (0.35, 1.0, 0.15), (0.7, 1.0, 0.4), (0.15, 0.6, 0.08)
FEL_STORM_EXPORT = 'FelStorm/FelStorm.gltf'
EFFECTS['FelStormFunnel'] = {
    'model': 'DH_FelStormFunnel', 'effect': 8900, 'shape': 'spun',
    'textures': ('FelStorm/wind', 'FelStorm/smoke', 'FelStorm/swirl'),
    # Its scale 1.67: the server sizes the storm 0.6 (Greater 0.9), so it stands 7 yards high, 5 across its top.
    'options': {'export': FEL_STORM_EXPORT, 'scale': 1.67, 'layers': (
        {'mesh': 0, 'texture': 1, 'tint': FEL_DARK, 'alpha': 0.5, 'turn': 1.6, 'scroll': (-0.25, 0.6),
         'fade_top': 0.4},
        {'mesh': 0, 'texture': 0, 'tint': FEL_GREEN, 'alpha': 0.75, 'turn': 1.0, 'scroll': (0.5, 0.45),
         'fade_top': 0.3},
        {'mesh': 1, 'texture': 0, 'tint': FEL_PALE, 'alpha': 0.6, 'turn': -0.7, 'scroll': (-0.8, 0.8),
         'fade_top': 0.35},
        {'mesh': 2, 'texture': 2, 'tint': FEL_GREEN, 'alpha': 0.7, 'turn': 0.9, 'scroll': (0.3, 0.0)})}}
VISUALS['FelStorm'] = {'copy': 32, 'id': 16898, 'clear': ('precast', 'cast', 'impact'), 'kits': {
    'state': (15848, {KIT_BASE: 'FelStormFunnel', KIT_CHEST: 3282, 'sound': None, 'procs': False})}}
for _spell in SPELLS:
    if _spell['id'] == 94137:
        _spell['visual'] = 'FelStorm'

# ---- The Rune of Arctic Ascension (94610 on; runes.cpp's Arctic Ascension section) --------------------------------
# Its modifier markers (94611 + slot x 5 + choice), its three buttons (Glacial Storm in Blizzard's place, Glacial
# Guardian in Summon Water Elemental's, Arctic Ascension in Deep Freeze's: free of their talents, the rune teaches
# them), its strikes and auras. Its icons: the user's painting of the three (icons/spells, large/ for the cards).
# Three a slot (2026-12-24): Widening Gyre, Biting Gale, Iron Grip, Bulwark of Winter (94640 with it), Endless
# Winter and Absolute Zero retired (their hidden markers kept, never reused).
ARCTIC_ICON = 'Ability_Rune_ArcticAscension'
GLACIAL_STORM_ICON, GLACIAL_GUARDIAN_ICON = 'Ability_Mage_GlacialStorm', 'Ability_Mage_GlacialGuardian'
ARCTIC_MODIFIERS = [('Raging Squall', 'Widening Gyre', 'Deep Frostbite', 'Twin Gale', 'Biting Gale'),
                    ('Eternal Watch', 'Iron Grip', 'Glacial Cataclysm', 'Cold Heart', 'Bulwark of Winter'),
                    ('Endless Winter', 'Blizzard Unbound', 'Frozen Throne', 'Absolute Zero', 'Final Whiteout')]
AURA_HOVER = 106
VISUAL_BLIZZARD_SHARDS, VISUAL_FROST_NOVA, VISUAL_FREEZE, VISUAL_ICE_BARRIER = 9487, 17, 8058, 4302
VISUAL_DEEP_FREEZE, VISUAL_ICY_VEINS = 9963, 10148
ARCTIC_SPELLS = [buff(94611 + slot * 5 + choice, name, ARCTIC_ICON, '', DURATION_INFINITE,
                      {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                 for slot, names in enumerate(ARCTIC_MODIFIERS) for choice, name in enumerate(names)]
GLACIAL_STORM = action(94626, 'Glacial Storm', GLACIAL_STORM_ICON,
                       'Summon a Glacial Storm on your target that rages through enemies for 12 sec: every second it '
                       'deals 15% of your spell power as Frost damage to every enemy within 6 yards and gives each a '
                       'stack of Frostbite (3% more damage taken from you, up to 12%), then rages on to another '
                       'enemy. Up to 2 at a time. Each cast takes 5 sec off Glacial Guardian\'s cooldown.', 6000,
                       target=TARGET_UNIT_TARGET_ENEMY, range_index=RANGE_40,
                       visual=VISUAL_ICE_LANCE)
GLACIAL_GUARDIAN = action(94627, 'Glacial Guardian', GLACIAL_GUARDIAN_ICON,
                          'A Glacial Guardian crashes down on your target: 60% of your spell power as Frost damage to '
                          'every enemy within 10 yards, frozen for 2 sec. It stands 15 sec, dragging them to its feet '
                          'and slamming them every 3 sec, and your Glacial Storms rage only around it. As it ends it '
                          'shatters, dealing 15% of the damage you did to each enemy near it while it stood.', 60000,
                          target=TARGET_UNIT_TARGET_ENEMY, range_index=RANGE_40, visual=VISUAL_DEEP_FREEZE)
ARCTIC_ASCENSION = action(94628, 'Arctic Ascension', ARCTIC_ICON,
                          'Ascend for 20 sec: a Glacial Storm falls at once and every 5 sec onto the densest group of '
                          "enemies (the Glacial Guardian's while it stands), beyond your limit of 2.", 120000,
                          visual=VISUAL_ICY_VEINS)
for _spell, _mana in ((GLACIAL_STORM, 8), (GLACIAL_GUARDIAN, 10), (ARCTIC_ASCENSION, 0)):
    _spell['set'] = {**_spell['set'], 'ManaCost': 0, 'ManaCostPercentage': _mana, 'SchoolMask': FROST,
                     'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1500}
    _spell['tooltip'] = _spell['description']
    SPELL_CLASSES[_spell['id']] = 'MAGE'
ARCTIC_SPELLS += [
    buff(94610, 'Rune of Arctic Ascension', ARCTIC_ICON,
         'Blizzard becomes Glacial Storm, a storm of ice that rages through enemies and leaves them Frostbitten. '
         'You also gain Glacial Guardian, an ice colossus that pins one group in place, and Arctic Ascension, '
         'which drops a storm on the densest group every 5 sec.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    GLACIAL_STORM, GLACIAL_GUARDIAN, ARCTIC_ASCENSION,
    {**buff(94629, 'Arctic Ascension', ARCTIC_ICON,
            'Ascended: a Glacial Storm falls on the densest group every 5 sec.', DURATION_20S,
            {1: aura(AURA_HOVER, 1, 0), 2: aura(AURA_DUMMY, 1, 0)}), 'visual': 'ArcticAscended'},
    strike(94630, 'Glacial Storm', GLACIAL_STORM_ICON, FROST, VISUAL_BLIZZARD_SHARDS),
    shown(94631, 'Glacial Storm', GLACIAL_STORM_ICON, '', DURATION_INFINITE, key='GlacialStorm'),
    harmful(94632, 'Frostbite', GLACIAL_STORM_ICON, 'Takes more damage from the Mage: 3% a stack.', DURATION_6S,
            aura(AURA_MOD_DAMAGE_FROM_CASTER, 3, ALL_SCHOOLS), FROST),
    strike(94633, 'Glacial Guardian', GLACIAL_GUARDIAN_ICON, FROST, VISUAL_FROST_NOVA),
    strike(94634, 'Glacial Slam', GLACIAL_GUARDIAN_ICON, FROST, VISUAL_FROST_NOVA),
    strike(94635, 'Shatter', GLACIAL_GUARDIAN_ICON, FROST, VISUAL_DEEP_FREEZE),
    harmful(94636, 'Frozen', GLACIAL_GUARDIAN_ICON, 'Frozen in place.', DURATION_2S, aura(AURA_MOD_ROOT, 0, 0), FROST),
    shown(94637, 'Glacial Guardian', GLACIAL_GUARDIAN_ICON, '', DURATION_INFINITE, key='GlacialGuardian'),
    strike(94638, 'Final Whiteout', ARCTIC_ICON, FROST, VISUAL_FROST_NOVA),
    harmful(94639, 'Chilled', GLACIAL_GUARDIAN_ICON, 'Movement slowed by 50%.', DURATION_2S,
            aura(AURA_MOD_DECREASE_SPEED, -50, 0), FROST),
    buff(94640, 'Bulwark of Winter', GLACIAL_GUARDIAN_ICON, 'Damage taken reduced by 20%.', DURATION_20S,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -20, ALL_SCHOOLS)}),          # retired with Bulwark of Winter
]
for _spell in ARCTIC_SPELLS:
    if _spell['id'] == 94610:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
    if _spell['id'] == 94636:
        _spell['set']['SpellVisual'] = VISUAL_FREEZE
    if _spell['id'] == 94640:
        _spell['set']['SpellVisual'] = VISUAL_ICE_BARRIER
SPELLS += ARCTIC_SPELLS
# Frostbite: a stack a strike, 5 at most (Deep Frostbite's; the server stops at 4 without it and sets the amount).
next(spell for spell in SPELLS if spell['id'] == 94632)['set']['StackAmount'] = 5
BATCH2_PAINTINGS[94610] = ARCTIC_ICON
next(spell for spell in SPELLS if spell['id'] == 94610)['icon'] = ARCTIC_ICON
ICONS += [ARCTIC_ICON, GLACIAL_STORM_ICON, GLACIAL_GUARDIAN_ICON]

# Its looks (effects 8970-8972, visuals 17120-17122, kits 16070-16072). The Glacial Storm (94631, worn by creature
# 913840, an invisible body): retail's blistering tornado of Jaina's (spells/MAGE_GlacialStorm, the user's export):
# its outer funnel and its inner wisps (meshes 0-3; the glow masks, solid white without retail's texture blending,
# left out), all in ice blue, a quarter of retail's size (11 yards high) and raised out of the ground. Arctic
# Ascension's (94629, on the Hero): the same tornado small about their feet, Icy Veins' glow on them. The Glacial
# Guardian's (94637, on creature 913841): the small tornado under it, its swirl of snow.
ICE_BLUE = (0.45, 0.8, 1.0)
# Its funnel (meshes 0 and 3) and wisps (1, 2), posed as retail's Stand has them 1 sec in (models/bake_gltf.py:
# glacial_storm_baked.gltf) and drawn by spun_model as the Fel Storm's funnel is: plain layers turning on their own,
# their textures scrolling. Retail grows and twists the funnel with its bones (a flat ring scaled up); converted with
# them it drew flat, then nothing at all, in the 3.3.5 client. The funnel in the swirl retail scrolls through its mask
# (glacial_storm_swirl, squared), the wisps in their mist, all additive, in ice blue.
GLACIAL_STORM_BAKED = 'MAGE_GlacialStorm/glacial_storm_baked.gltf'
GLACIAL_STORM_TEXTURES = ('MAGE_GlacialStorm/glacial_storm_swirl',
                          'MAGE_GlacialStorm/wispymagic_vert_azeritemist_blue_128_lessalpha2')
ICE_PALE = (0.7, 0.95, 1.0)
GLACIAL_STORM_LAYERS = (
    {'mesh': 0, 'texture': 0, 'tint': ICE_BLUE, 'alpha': 0.85, 'turn': 1.5, 'scroll': (0.3, 0.2)},
    {'mesh': 3, 'texture': 0, 'tint': ICE_PALE, 'alpha': 0.6, 'turn': 1.1, 'scroll': (-0.4, 0.3)},
    {'mesh': 1, 'texture': 1, 'tint': ICE_PALE, 'alpha': 0.8, 'turn': 0.9, 'scroll': (0.0, 0.5)},
    {'mesh': 2, 'texture': 1, 'tint': ICE_BLUE, 'alpha': 0.8, 'turn': -1.3, 'scroll': (0.0, 0.4)})
EFFECTS.update({
    'GlacialStormFunnel': {'model': 'MAGE_GlacialStorm', 'effect': 8970, 'shape': 'spun',
                           'textures': GLACIAL_STORM_TEXTURES,
                           'options': {'export': GLACIAL_STORM_BAKED, 'layers': GLACIAL_STORM_LAYERS,
                                       'scale': 0.25, 'lift': 0.7}},
    'ArcticAscendSwirl': {'model': 'MAGE_ArcticAscendSwirl', 'effect': 8971, 'shape': 'spun',
                          'textures': GLACIAL_STORM_TEXTURES,
                          'options': {'export': GLACIAL_STORM_BAKED, 'layers': GLACIAL_STORM_LAYERS,
                                      'scale': 0.07, 'lift': 0.3}},
    'GlacialGuardianSwirl': {'model': 'MAGE_GlacialGuardianSwirl', 'effect': 8972, 'shape': 'spun',
                             'textures': GLACIAL_STORM_TEXTURES,
                             'options': {'export': GLACIAL_STORM_BAKED, 'layers': GLACIAL_STORM_LAYERS,
                                         'scale': 0.045, 'lift': 0.2}},
})
VISUALS.update({
    'GlacialStorm': {'copy': 32, 'id': 17120, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16070, {KIT_BASE: 'GlacialStormFunnel', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'ArcticAscended': {'copy': 32, 'id': 17121, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16071, {KIT_BASE: 'ArcticAscendSwirl', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'GlacialGuardian': {'copy': 32, 'id': 17122, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16072, {KIT_BASE: 'GlacialGuardianSwirl', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
})

# ---- The Rune of the Flame Speaker (94650 on; runes.cpp's Flame Speaker section) ----------------------------------
# Its modifier markers (94651 + slot x 5 + choice), the Inferno Sermon in Dragon's Breath's place (the talent: free of
# it, the rune teaches it), its Words, eruptions, pillars and burns. Its icons: the user's paintings of the hooded
# Flame Speaker (the rune) and the burning book (the Sermon).
SPEAKER_ICON, SERMON_ICON = 'Ability_Rune_FlameSpeaker', 'Ability_Mage_InfernoSermon'
# Laid out in three choices (2026-12-24): Wide Words, Searing Ground, Chain Eruption, Searing Brand, Dragon Tongue and
# Ashen Litany retired (their markers never worn again); Measured Speech takes Sermon of Ash's marker (94665).
SPEAKER_MODIFIERS = [('Wide Words', 'Last Words', 'Fourth Word', 'Searing Ground', 'Kindled Ground'),
                     ('Chain Eruption', 'Molten Burst', 'Echoing Speech', 'Searing Brand', 'Pillar of Flame'),
                     ('Long Sermon', 'Dragon Tongue', 'Ashen Litany', 'Final Word', 'Measured Speech')]
VISUAL_DRAGONS_BREATH, VISUAL_FLAMESTRIKE = 7860, 10383
SPEAKER_SPELLS = [buff(94651 + slot * 5 + choice, name, SPEAKER_ICON, '', DURATION_INFINITE,
                       {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                  for slot, names in enumerate(SPEAKER_MODIFIERS) for choice, name in enumerate(names)]
INFERNO_SERMON = action(94666, 'Inferno Sermon', SERMON_ICON,
                        'Preach fire in a cone 12 yards ahead: 100% of your spell power as Fire damage to every enemy '
                        'in it, and a Word of Flame under them. For 10 sec your Flamestrike is instant and your Words '
                        'burn twice as fast.', 90000, visual=VISUAL_DRAGONS_BREATH)
INFERNO_SERMON['set'] = {**INFERNO_SERMON['set'], 'ManaCost': 0, 'ManaCostPercentage': 7, 'SchoolMask': FIRE,
                         'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1500}
INFERNO_SERMON['tooltip'] = INFERNO_SERMON['description']
SPELL_CLASSES[94666] = 'MAGE'
SPEAKER_SPELLS += [
    buff(94650, 'Rune of the Flame Speaker', SPEAKER_ICON,
         'Flamestrike lays a Word of Flame that burns every enemy in it for 12 sec, 3 at once. Blast Wave makes '
         'every Word within 30 yards erupt and grow. Dragon\'s Breath becomes the Inferno Sermon.', DURATION_INFINITE,
         {1: aura(AURA_DUMMY, 1, 0)}),
    INFERNO_SERMON,
    {**quickening(94667, 'Inferno Sermon', SERMON_ICON,
                  'Flamestrike is instant and your Words of Flame burn twice as fast.', DURATION_18S,
                  FLAMESTRIKE_FLAG, 100),
     'visual': None},
    ground(94668, 'Word of Flame', SPEAKER_ICON, 'ScaldingGround', DURATION_30S),
    strike(94669, 'Word of Flame', SPEAKER_ICON, FIRE),
    strike(94670, 'Eruption', SPEAKER_ICON, FIRE, VISUAL_FIRE_NOVA),
    strike(94671, 'Inferno Sermon', SERMON_ICON, FIRE, VISUAL_FIRE_BLAST),
    ground(94672, 'Pillar of Flame', 'Spell_Fire_SelfDestruct', 'ScaldingGround', DURATION_3S),
    strike(94673, 'Pillar of Flame', 'Spell_Fire_SelfDestruct', FIRE),
    # 94674-94676 (Searing Ground's slow, Dragon Tongue's burn and tick) and 96102 (Searing Brand): retired by
    # three choices.
    harmful(94674, 'Searing Ground', SPEAKER_ICON, 'Movement speed reduced by 40%.', DURATION_2S,
            aura(AURA_MOD_DECREASE_SPEED, -40, 0), FIRE),
    dot(94675, 'Dragon Tongue', SERMON_ICON, FIRE, DURATION_6S, 'Fire damage every second.'),
    strike(94676, 'Dragon Tongue', SERMON_ICON, FIRE),
    look(94677, 'Eruption', SPEAKER_ICON, VISUAL_BLAST_WAVE),
    # Searing Brand on the enemy (the server burns it, as Word of Flame's seconds, 94669).
    harmful(96102, 'Searing Brand', 'Spell_Fire_Incinerate', 'Burning: Fire damage every second.', DURATION_6S,
            aura(AURA_DUMMY, 1, 0), FIRE),
]
for _spell in SPEAKER_SPELLS:
    if _spell.get('visual', 1) is None:
        _spell.pop('visual')
    if _spell['id'] == 94650:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _spell['id'] == 94667:
        _spell['set'] = {**_spell['set'], 'SpellVisual': VISUAL_FIRE_SHIELD}
    if _spell['id'] in (94669, 94673, 94676):       # the burning ground's seconds never crit
        _spell['set'] = {**_spell.get('set', {}), 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += SPEAKER_SPELLS
BATCH2_PAINTINGS[94650] = SPEAKER_ICON
ICONS += [SPEAKER_ICON, SERMON_ICON]
# The Infernal Bastion's painting (its spells: after the Soul Reliquary's), after every earlier icon.
ICONS += [BASTION_ICON]

# ---- The Rune of the Crane's Teachings (94750 on; runes.cpp's Crane's Teachings section) ---------------------------
# Its modifier markers (94751 + slot x 5 + choice), the Teachings (a stack each, 20 sec), the extra kicks (Blackout
# Kick's look; the Hero's own Blackout Kick in a share, not the rune's output: rune_power.py HEROS_OWN), the gusts and
# their look (Chi-Ji's Crane's Gust, flying from the kicked enemy to the ally), Rising Mist, the retired Quickened
# Lesson buff (a hidden dummy now: the option gives Teachings), the retired Thunder Focus Tea lesson, the Crane Spin's
# heal (96001), Rising Echo (96002) and Cocooning Rise (96003). Three a slot (runes.cpp's Layout): Palm of the Crane,
# Patient Lessons, Sharp Lesson, Sheltering Gust, Renewing Gust and Deep Rising are retired (94771 and 94772 with
# them).
# The heals and the shield are the script's amounts; the tooltips' numbers are as they land (rune power x3).
CRANES_ICON = 'Ability_Rune_CranesTeachings'
CRANE_MODIFIERS = [('Diligent Student', 'Palm of the Crane', 'Patient Lessons', 'Sharp Lesson', 'Quickened Lesson'),
                   ('Twin Gusts', 'Sheltering Gust', 'Renewing Gust', 'Risen Gust', 'Crane Wings'),
                   ('Deep Rising', 'Mist Burst', 'Rising Echo', 'Cocooning Rise', 'Turning Wheel')]
CRANE_GUST_SPEED = 20.0                             # Crane's Gust's (patch_monk.py 90312)
CRANE_SPELLS = [buff(94751 + slot * 5 + choice, name, CRANES_ICON, '', DURATION_INFINITE,
                     {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                for slot, names in enumerate(CRANE_MODIFIERS) for choice, name in enumerate(names)]


def crane_heal(spell_id, name, icon, text, visual=None):
    """A heal of the script's amount: Nature, no crit, the Hero's modifiers already in it."""
    spell = {'id': spell_id, 'copy': LESSER_HEAL, 'name': name, 'icon': icon, 'description': text, 'tooltip': '',
             'set': {**HEAL_SET},
             'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                             'TargetA': TARGET_UNIT_TARGET_ALLY, 'TargetB': 0}},
             'clear': [2, 3]}
    if visual:
        spell['visual'] = visual
    return spell


QUICKENED_LESSON = buff(94773, 'Quickened Lesson', 'Ability_Monk_Vivify', '', DURATION_20S,
                        {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)  # retired: nothing applies it
CRANE_SPELLS += [
    buff(94750, "Rune of the Crane's Teachings", CRANES_ICON,
         'Each Tiger Palm that hits gives a Teaching. Blackout Kick spends them all and kicks once more for each, '
         'and every kick sends a Gust of Mist to your most injured ally within 30 yards for 225% of your spell '
         'power. Rising Sun Kick heals every ally with your Renewing Mist or Enveloping Mist for 150% of your spell '
         'power and makes those mists last 4 sec longer.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    buff(94766, 'Teachings', CRANES_ICON,
         'Your next Blackout Kick spends your Teachings: one more kick and one more Gust of Mist for each.',
         DURATION_20S, {1: aura(AURA_DUMMY, 1, 0)}, stacks=6),
    {**melee_strike(94767, 'Teaching Kick', 'Ability_Monk_RoundhouseKick', PHYSICAL), 'visual': 'BlackoutKick'},
    crane_heal(94768, 'Gust of Mist', CRANES_ICON, 'A gust of healing mist.'),
    {**look(94769, 'Gust of Mist', CRANES_ICON, 0, TARGET_UNIT_TARGET_ANY), 'visual': 'CranesGust'},
    crane_heal(94770, 'Rising Mist', 'Ability_Monk_RisingSunKick', 'Your mists rise.', 'EssenceFontBolt'),
    QUICKENED_LESSON,
    buff(94774, 'Focused Lesson', 'Ability_Monk_ThunderFocusTea', '', DURATION_30S,
         {1: aura(AURA_DUMMY, 1, 0)}, hidden=True),  # retired: nothing applies it
    crane_heal(96001, 'Crane Spin', 'Ability_Monk_CraneKick', 'The spin heals those near.'),
    periodic_heal(96002, 'Rising Echo', 'Ability_Monk_RisingSunKick', 'Healing over time.', DURATION_6S),
    absorb(96003, 'Cocooning Rise', 'Ability_Monk_ChiCocoon', DURATION_6S),
]
for _spell in CRANE_SPELLS:
    if _spell['id'] == 94750:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _spell['id'] == 94769:                       # the gust flies as Chi-Ji's does
        _spell['set'] = {**_spell['set'], 'Speed': CRANE_GUST_SPEED}
    if _spell['id'] == 96002:                       # Rising Echo: Rejuvenation's look (a heal over time)
        _spell['set'] = {**_spell['set'], 'SpellVisual': 32}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += CRANE_SPELLS
BATCH2_PAINTINGS[94750] = CRANES_ICON
ICONS += [CRANES_ICON]

# The Raptor Pack's painting (its block follows the Wildfire Trapper's, above): its new SpellIcon row after the rest.
BATCH2_PAINTINGS[94910] = RAPTOR_ICON
ICONS += [RAPTOR_ICON]
# The Coiled Serpent's painting (its spells above): last, so every icon id before it stays put.
ICONS += [COILED_ICON, 'Ability_Hunter_Quickshot', 'Ability_Hunter_ChimeraShot2', 'Spell_Nature_SlowPoison',
          'Ability_Hunter_CriticalShot', 'Ability_PoisonSting']

# ---- The Rune of the Rising Tide (94790 on; runes.cpp's Rising Tide section) --------------------------------------
# Its modifier markers (94791 + slot x 5 + choice), the Tidewell Totem in Healing Stream Totem's place (on the totem
# bar too: it can be multi-cast, and stands for the water totem it replaces), its buff, surge, shield and
# looks. Its icon: the user's painting of the rune; the button wears Healing Stream Totem's own.
TIDE_ICON, TIDEWELL_ICON = 'Ability_Rune_RisingTide', 'INV_Spear_04'
# Three a slot (runes.cpp's Layout): High Water took Deep Well's marker, Full Tide Spring Tide's; Overflow, Cresting
# Surge, Undertow, Wandering Spring, Cleansing Spring and Spring of Plenty are retired.
TIDE_MODIFIERS = [('High Water', 'Overflow', 'Wave Anchor', 'Swift Tide', 'Living Tide'),
                  ('Cresting Surge', 'Breaking Wave', 'Undertow', 'Lingering Swell', 'Tidal Recall'),
                  ('Rooted Spring', 'Wandering Spring', 'Full Tide', 'Cleansing Spring', 'Spring of Plenty')]
SPELL_ATTR7_CAN_BE_MULTI_CAST = 0x20
VISUAL_HEALING_STREAM, VISUAL_HEALING_STREAM_TOTEM = 366, 319
VISUAL_WATER_NOVA, VISUAL_GEYSER = 11731, 7680
TIDE_SPELLS = [buff(94791 + slot * 5 + choice, name, TIDE_ICON, '', DURATION_INFINITE,
                    {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
               for slot, names in enumerate(TIDE_MODIFIERS) for choice, name in enumerate(names)]
TIDEWELL_TOTEM = action(94806, 'Tidewell Totem', TIDEWELL_ICON,
                        'Plant a Tidewell Totem for 15 sec. It heals as your Healing Stream Totem does, and 100% of '
                        'every heal you cast on an ally within 30 yards of it is stored as Tide (Healing Wave '
                        '200%), up to 1200% of your spell power. When it fades, or you plant another, or the first '
                        'time 3 allies near it fall below 60% health with the Tide at least half full, the Tidal '
                        'Surge heals the 6 most injured allies within 30 yards of it for the Tide, the most injured '
                        'healed most.', 20000, visual=VISUAL_HEALING_STREAM_TOTEM)
TIDEWELL_TOTEM['set'] = {**TIDEWELL_TOTEM['set'], 'ManaCost': 0, 'ManaCostPercentage': 3, 'SchoolMask': NATURE,
                         'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1000,
                         'AttributesEx7': SPELL_ATTR7_CAN_BE_MULTI_CAST}
TIDEWELL_TOTEM['tooltip'] = TIDEWELL_TOTEM['description']
SPELL_CLASSES[94806] = 'SHAMAN'
TIDE_SPELLS += [
    buff(94790, 'Rune of the Rising Tide', TIDE_ICON,
         'Healing Stream Totem becomes the Tidewell Totem. Your heals on allies near it store Tide. When 3 allies '
         'near it fall below 60% health, or it fades or is planted again, the Tidal Surge pours the Tide onto the '
         'most injured allies around it.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    TIDEWELL_TOTEM,
    {**shown(94807, 'Tidewell', TIDEWELL_ICON,
             'Your heals near your Tidewell Totem store Tide for its Tidal Surge. The count: how full it is, in '
             'percent.', DURATION_20S),
     'set': {**SHOWN, 'DurationIndex': DURATION_20S, 'StackAmount': 100}},
    {
        'id': 94808, 'copy': LESSER_HEAL, 'name': 'Tidal Surge', 'icon': TIDE_ICON,
        'description': 'The Tide pours out.', 'tooltip': '',
        'set': {**HEAL_SET, 'SpellVisual': VISUAL_HEALING_STREAM},
        'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'TargetA': TARGET_UNIT_TARGET_ALLY, 'TargetB': 0}},
        'clear': [2, 3],
    },
    look(94809, 'Tidal Surge', TIDE_ICON, VISUAL_WATER_NOVA),
    look(94810, 'Tidewell', TIDEWELL_ICON, VISUAL_GEYSER),
    absorb(94811, 'Breaking Wave', TIDE_ICON, DURATION_8S),
    # 94812 (Undertow) and 94814 (Spring of Plenty): retired with their options by the three choices.
    look(94813, 'Tidal Surge', TIDE_ICON, 0),
    periodic_heal(96000, 'Lingering Swell', TIDE_ICON, 'Healing over time.', DURATION_6S),
]
for _spell in TIDE_SPELLS:
    if _spell['id'] == 94790:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    if _spell['id'] == 96000:                       # Lingering Swell: Rejuvenation's look (a heal over time)
        _spell['set'] = {**_spell['set'], 'SpellVisual': 32}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += TIDE_SPELLS
BATCH2_PAINTINGS[94790] = TIDE_ICON
ICONS += [TIDE_ICON, TIDEWELL_ICON, 'Ability_Shaman_WaterShield']
# The own-kit pass: Greater Farewell, Ebb and Flow, Crane Spin.
ICONS += ['Spell_Holy_GreaterHeal', 'Spell_Nature_HealingWaveLesser', 'Ability_Monk_CraneKick']

# ---- The Rune of the Radiant Blade (95470 on; runes.cpp's Radiant Blade section) ----------------------------------
# Its modifier markers (95471 + slot x 5 + choice), Divine Guidance and its brighter look, the Radiant Echo, Light Sear
# in Holy Shock's place (the Paladin's tab, Holy Shock's cost and cooldown), its Searing Lance and Sunburst, the Radiant
# Blade (its fall a look; the strike on its own enemy and the splash on those about it), the Seared mark, Mending Echo's
# heal, Exposing Light's mark and Scorched Ground. Each strike is a melee blow of the script's amount.
RADIANT_ICON = 'Ability_Rune_RadiantBlade'
# Laid out in three choices (2026-12-24): Judged by Light, Guided Fervor, Blade Tempest, Mending Echo (95497 with
# it), Wide Sunburst and Echoing Sear retired (their markers never worn again).
RADIANT_MODIFIERS = [('Boundless Guidance', "Crusader's Calling", 'Judged by Light', 'Guided Fervor', 'Patient Light'),
                     ('Twin Echo', 'Blade Tempest', 'Mending Echo', 'Exposing Light', 'Searing Echo'),
                     ('Piercing Lance', 'Wide Sunburst', 'Scorched Ground', 'Consuming Light', 'Echoing Sear')]
HOLY_SHOCK_SPELL = 20473
RADIANT_SPELLS = [buff(95471 + slot * 5 + choice, name, RADIANT_ICON, '', DURATION_INFINITE,
                       {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                  for slot, names in enumerate(RADIANT_MODIFIERS) for choice, name in enumerate(names)]
LIGHT_SEAR = {
    'id': 95490, 'copy': HOLY_SHOCK_SPELL, 'name': 'Light Sear', 'icon': 'Spell_Holy_SearingLightPriest',
    'description': 'Sear an enemy with the Light. Alone (no other enemy within 8 yards of it), a Searing Lance falls '
                   'from the sky on it for Holy damage equal to 110% of your power (the higher of your Holy spell '
                   'power and half your attack power). Among others, a Sunburst strikes it and every enemy within 8 '
                   'yards for a share of that (50%, 5% less for each enemy past the second, 25% at least). A Seared '
                   'enemy takes both. 4% more for each Divine Guidance you hold.',
    'tooltip': '', 'visual': 'LightSear',
    'set': {'SpellFamilyName': PALADIN_FAMILY, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
            'CastingTimeIndex': 1, 'RecoveryTime': 6000, 'CategoryRecoveryTime': 0, 'Category': 0,
            'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1500, 'PowerType': 0, 'ManaCost': 0,
            'ManaCostPercentage': 18, 'RangeIndex': RANGE_20, 'SchoolMask': HOLY, 'DurationIndex': 0,
            'ProcFlags': 0, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0},
    'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                    'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
    'clear': [2, 3],
}
SPELL_CLASSES[95490] = 'PALADIN'
RADIANT_SPELLS += [
    buff(95470, 'Rune of the Radiant Blade', RADIANT_ICON,
         'Your melee abilities give Divine Guidance (up to 10): Crusader Strike and Judgements 2, others 1. Divine '
         'Storm spends it all on a Radiant Echo, 100% of its hit plus 15% for each Guidance, to every enemy within 8 '
         'yards. With 5 Guidance, Crusader Strike calls a Radiant Blade down on its target. Holy Shock becomes Light '
         'Sear.', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    shown(95486, 'Divine Guidance', 'Spell_Holy_HolyGuidance',
          'Divine Guidance a stack. Divine Storm spends it all on a Radiant Echo; from 5, Crusader Strike calls a '
          'Radiant Blade. Light Sear deals 4% more for each.', DURATION_20S, key='RadiantGuidance',
          effects={1: aura(AURA_MOD_MELEE_HASTE, 0, 0)}),
    {**buff(95487, 'Divine Guidance', 'Spell_Holy_HolyGuidance', '', DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)},
            hidden=True), 'visual': 'RadiantGuidanceBright'},
    melee_strike(95488, 'Radiant Echo', 'Ability_Paladin_DivineStorm', HOLY),
    look(95489, 'Radiant Echo', 'Ability_Paladin_DivineStorm', 0),
    LIGHT_SEAR,
    melee_strike(95491, 'Searing Lance', 'Spell_Holy_SearingLight', HOLY),
    melee_strike(95492, 'Sunburst', 'Spell_Holy_HolyNova', HOLY),
    look(95493, 'Sunburst', 'Spell_Holy_HolyNova', 0, TARGET_UNIT_TARGET_ANY),
    melee_strike(95494, 'Radiant Blade', RADIANT_ICON, HOLY),
    look(95495, 'Radiant Blade', RADIANT_ICON, 0, TARGET_UNIT_TARGET_ANY),
    harmful(95496, 'Seared', 'Spell_Holy_SealOfWrath', "Seared: the Paladin's next Light Sear on it strikes both ways.",
            DURATION_10S, aura(AURA_DUMMY, 1, 0), HOLY, key='SearedMark'),
    {**heal(95497, 'Mending Echo', 'Spell_Holy_LightsGrace', 'The Radiant Echo mends you.'),
     'set': {**HEAL_SET, 'SchoolMask': HOLY, 'AttributesEx2': 0, 'SpellVisual': VISUAL_HOLY_SHOCK_HEAL}},
    harmful(95498, 'Exposing Light', 'Ability_Paladin_TouchedbyLight',
            "Taking 20% more damage from the Paladin's Radiant Blade.", DURATION_6S, aura(AURA_DUMMY, 1, 0), HOLY),
    ground(95499, 'Scorched Ground', 'Spell_Holy_InnerFire', 'ScorchedGround', DURATION_6S),
    melee_strike(95500, 'Scorched Ground', 'Spell_Holy_InnerFire', HOLY),
    melee_strike(95501, 'Radiant Blade', RADIANT_ICON, HOLY),
]
# Their looks (the strikes', looks' and auras' visuals: VISUALS below).
RADIANT_LOOKS = {95488: 'RadiantEchoHit', 95489: 'RadiantEcho', 95491: 'SearingLance', 95492: 'RadiantEchoHit',
                 95493: 'Sunburst', 95494: 'RadiantBladeStrike', 95495: 'RadiantBladeFall', 95500: 'RadiantEchoHit',
                 95501: 'RadiantEchoHit'}
for _spell in RADIANT_SPELLS:
    if _spell['id'] == 95470:                       # the rune's own aura: hidden, as every rune's; its procs: melee
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes'],        # abilities and swings landed
                         'ProcFlags': PROC_DONE_MELEE_SPELL | PROC_DONE_MELEE_AUTO_ATTACK, 'ProcChance': 101}
    if _spell['id'] == 95486:                       # Divine Guidance: 15 at most (Boundless Guidance)
        _spell['set'] = {**_spell['set'], 'StackAmount': 15}
    if _spell['id'] in RADIANT_LOOKS:
        _spell['visual'] = RADIANT_LOOKS[_spell['id']]
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += RADIANT_SPELLS

# Its looks (spells/PAL_RadiantBlade, build_radiant_blade_art.py: white-hot cores, molten gold, a red-orange fringe of
# fire, all drawn into the textures; drawn additive and untinted, the sword's own steel blended):
# - Divine Guidance: motes of light circling the Hero's chest, a soft glow; from 5 (a Blade ready) a holy sigil
#   turning under their feet, small flames licking round it, embers rising and a ring of light about the head.
# - the Radiant Echo: a shockwave ring of light sweeping out over 8 yards, three crescents of light whirling with it,
#   a sunburst flaring at the Hero's feet, fire bursting up around the edge; each enemy struck a flash of light.
# - Light Sear: a sigil flaring under the Hero as they cast (Holy Shock's hands and sound).
# - the Searing Lance: a column of light from the sky (a scrolling cylinder, its core white-hot, its top fading out
#   high above, a flared foot) slamming into the enemy, Hammer of Wrath's hit, a sigil and a shockwave on the ground,
#   fire bursting up around it, sparks rising.
# - the Sunburst: a great flat sunburst and a ring of light rolling out over 8 yards from the enemy, a flare of rays,
#   fire bursting up at its edge.
# - the Radiant Blade: a burning sword falling point down out of the sky with a streak of light behind it, a sigil
#   opening under the enemy; as it lands, the sword stands driven into the ground through them (a model: blade,
#   crossguard, grip, pommel and a shell of light about the blade) amid a shockwave and fire, Hammer of Wrath's sound.
# - Seared: a brand of fire and a sun-blade over the enemy's head, little flames about it.
# - Scorched Ground: a burning sigil and cracks of fire on the ground, flames standing round its edge, embers.
RB = 'PAL_RadiantBlade'
RADIANT_FIRE = (1.0, 0.6, 0.22)                   # the fire's tint: red-orange at its edges, gold at heart
FX_HOLY_UBER_CHEST = 110             # Hammer of Wrath's hit (its impact kit's chest)


def radiant_mist(model, effect, layers, duration=1000, fade=None):
    """A mist from (texture, layer) pairs: our own textures by their names under spells/, RUNE_VFX's by theirs."""
    return {'model': model, 'effect': effect, 'shape': 'mist', 'textures': tuple(t for t, _ in layers),
            'options': {'layers': tuple({**layer, 'texture': k} for k, (_, layer) in enumerate(layers)),
                        'duration': duration, 'fade': fade}}


def radiant_flames(spots, alpha=0.8):
    return tuple((f'{VFX}/{texture}', layer) for texture, layer in flames(spots, alpha))


def fire_bursts(spots, alpha=1.0):
    """Bursts of fire standing at spots, played once over an impact's length (the sun fireburst flipbook)."""
    return (f'{VFX}/sun_fireburst_4x4', {'spots': spots, 'sheet': (4, 4), 'flip': 0.9, 'max_size': 1024,
                                          'tint': RADIANT_FIRE, 'alpha': alpha, 'pulse': 0})


EFFECTS.update({
    'RadiantGuidance': radiant_mist('PAL_RadiantGuidance', 9245, (
        (f'{RB}/glow', {'cards': ((0.0, 0.0, 1.3),), 'alpha': 0.22, 'pulse': 1.6}),
        (f'{RB}/mote', {'cards': tuple((0.75, 0.05 * (k % 2), 0.28) for k in range(4)), 'alpha': 0.9,
                        'turn': 2.2, 'pulse': 0.8}),
        (f'{RB}/mote', {'cards': tuple((0.5, 0.35, 0.2) for _ in range(3)), 'alpha': 0.8, 'turn': -3.0,
                        'pulse': 1.1}),
    )),
    'RadiantGuidanceBright': radiant_mist('PAL_RadiantGuidanceBright', 9246, (
        (f'{RB}/sigil', {'flat': True, 'spots': ((0.0, 0.0, 0.06, 2.8, 0.0),), 'alpha': 0.75, 'turn': 12.0,
                         'pulse': 0, 'max_size': 256}),
        (f'{RB}/ray_burst', {'flat': True, 'spots': ((0.0, 0.0, 0.08, 2.2, 0.0),), 'alpha': 0.5, 'turn': -8.0,
                             'pulse': 1.2, 'max_size': 256}),
        *radiant_flames(upright(ring(1.15, 6, 0.0, 0.6)), alpha=0.55),
        (f'{RB}/mote', {'cards': tuple((0.9, 0.1, 0.24) for _ in range(8)), 'alpha': 1.0, 'turn': 3.5,
                        'pulse': 1.4, 'rise': (2.4, 1.4)}),
        (f'{RB}/mote', {'cards': tuple((0.45, 2.35, 0.22) for _ in range(5)), 'alpha': 0.9, 'turn': -2.4,
                        'pulse': 0.9}),
    )),
    'RadiantEchoSweep': radiant_mist('PAL_RadiantEchoSweep', 9247, (
        (f'{RB}/holy_ring', {'flat': True, 'spots': ((0.0, 0.0, 0.1, 17.0, 0.0),), 'alpha': 1.0, 'pulse': 0,
                             'scale': [(0.0, 0.08), (0.45, 1.0), (1.0, 1.08)], 'max_size': 1024}),
        (f'{RB}/sweep_arc', {'flat': True, 'spots': tuple((0.0, 0.0, 0.4 + 0.1 * k, 14.0, 120.0 * k) for k in range(3)),
                             'alpha': 1.0, 'turn': 0.55, 'pulse': 0,
                             'scale': [(0.0, 0.3), (0.55, 1.0), (1.0, 1.12)]}),
        (f'{RB}/sweep_arc', {'flat': True, 'spots': tuple((0.0, 0.0, 1.0, 9.0, 180.0 * k) for k in range(2)),
                             'alpha': 0.8, 'turn': 0.75, 'pulse': 0, 'scale': [(0.0, 0.4), (0.5, 1.0), (1.0, 1.1)]}),
        (f'{RB}/ray_burst', {'flat': True, 'spots': ((0.0, 0.0, 0.12, 7.0, 0.0),), 'alpha': 1.0, 'turn': 2.0,
                             'pulse': 0, 'scale': [(0.0, 0.3), (0.25, 1.2), (1.0, 1.4)]}),
        (f'{RB}/glow', {'cards': ((0.0, 1.0, 4.0),), 'alpha': 0.7, 'pulse': 0,
                        'scale': [(0.0, 0.5), (0.15, 1.2), (1.0, 0.6)]}),
        fire_bursts(upright(ring(5.5, 10, 0.4, 2.4))),
        (f'{RB}/mote', {'cards': tuple((r, 0.2, 0.3) for r in (2.0, 3.5, 5.0, 6.5, 2.8, 4.2, 5.8, 7.2, 3.0, 6.0)),
                        'alpha': 1.0, 'turn': 1.2, 'pulse': 0, 'rise': (3.0, 0.9)}),
    ), duration=900, fade=(0, 380)),
    'RadiantHit': radiant_mist('PAL_RadiantHit', 9248, (
        (f'{RB}/glow', {'cards': ((0.0, 0.0, 1.8),), 'alpha': 0.8, 'pulse': 0,
                        'scale': [(0.0, 0.5), (0.2, 1.1), (1.0, 0.8)]}),
        (f'{RB}/ray_burst', {'cards': ((0.0, 0.0, 2.0),), 'alpha': 1.0, 'turn': 1.5, 'pulse': 0, 'max_size': 256,
                             'scale': [(0.0, 0.3), (0.2, 1.0), (1.0, 0.7)]}),
        (f'{RB}/mote', {'cards': tuple((0.4, -0.2, 0.22) for _ in range(5)), 'alpha': 1.0, 'turn': 0.8,
                        'pulse': 0, 'rise': (1.2, 0.7)}),
    ), duration=700, fade=(0, 350)),
    # The Lance's column: 30 yards of light (the cylinder stretched; its top third fading out), its white core, its
    # flared foot spinning.
    'SearingLanceColumn': {'model': 'PAL_SearingLanceColumn', 'effect': 9249, 'shape': 'spun',
                           'textures': (f'{RB}/lance_flow', f'{RB}/lance_core'),
                           'options': {'export': f'{RB}/column.gltf', 'duration': 900, 'fade': (0, 500), 'layers': (
                               {'mesh': 0, 'texture': 0, 'alpha': 1.0, 'scroll': (0.0, 3.0), 'fade_top': 0.6,
                                'stretch': (1.3, 1.3, 30.0)},
                               {'mesh': 0, 'texture': 0, 'alpha': 0.6, 'scroll': (1.0, 5.0), 'fade_top': 0.6,
                                'stretch': (1.8, 1.8, 30.0)},
                               {'mesh': 0, 'texture': 1, 'alpha': 1.0, 'scroll': (0.0, 4.0), 'fade_top': 0.5,
                                'stretch': (0.6, 0.6, 30.0)},
                               {'mesh': 1, 'texture': 0, 'alpha': 0.9, 'turn': 0.8, 'scroll': (0.0, 2.0),
                                'stretch': (2.6, 2.6, 2.5)})}},
    'SearingLanceImpact': radiant_mist('PAL_SearingLanceImpact', 9250, (
        (f'{RB}/holy_ring', {'flat': True, 'spots': ((0.0, 0.0, 0.1, 8.0, 0.0),), 'alpha': 1.0, 'pulse': 0,
                             'scale': [(0.0, 0.2), (0.35, 1.0), (1.0, 1.2)]}),
        (f'{RB}/sigil', {'flat': True, 'spots': ((0.0, 0.0, 0.08, 5.0, 0.0),), 'alpha': 0.9, 'turn': 3.0,
                         'pulse': 0, 'scale': [(0.0, 0.6), (0.2, 1.0), (1.0, 1.05)]}),
        (f'{RB}/ray_burst', {'cards': ((0.0, 1.0, 4.5),), 'alpha': 1.0, 'turn': 3.0, 'pulse': 0,
                             'scale': [(0.0, 0.4), (0.15, 1.2), (1.0, 0.6)]}),
        fire_bursts(upright(ring(1.8, 6, 0.3, 2.0))),
        (f'{RB}/mote', {'cards': tuple((r, 0.2, 0.28) for r in (0.6, 1.2, 1.8, 0.9, 1.5, 2.1, 0.7, 1.6, 2.4, 1.1)),
                        'alpha': 1.0, 'turn': 1.4, 'pulse': 0, 'rise': (4.0, 1.0)}),
    ), duration=1000, fade=(0, 500)),
    'SunburstBlast': radiant_mist('PAL_SunburstBlast', 9251, (
        (f'{RB}/ray_burst', {'flat': True, 'spots': ((0.0, 0.0, 0.12, 18.0, 0.0),), 'alpha': 1.0, 'turn': 4.0,
                             'pulse': 0, 'max_size': 1024, 'scale': [(0.0, 0.1), (0.3, 1.0), (1.0, 1.1)]}),
        (f'{RB}/holy_ring', {'flat': True, 'spots': ((0.0, 0.0, 0.1, 18.0, 0.0),), 'alpha': 1.0, 'pulse': 0,
                             'max_size': 1024, 'scale': [(0.0, 0.1), (0.4, 1.0), (1.0, 1.15)]}),
        (f'{RB}/ray_burst', {'cards': ((0.0, 1.2, 6.0),), 'alpha': 1.0, 'turn': -2.0, 'pulse': 0,
                             'scale': [(0.0, 0.3), (0.12, 1.3), (1.0, 0.8)]}),
        (f'{RB}/glow', {'cards': ((0.0, 1.0, 5.0),), 'alpha': 0.8, 'pulse': 0,
                        'scale': [(0.0, 0.4), (0.12, 1.2), (1.0, 0.7)]}),
        fire_bursts(upright(ring(6.5, 12, 0.3, 2.4))),
    ), duration=1000, fade=(0, 450)),
    # The Blade falling: the burning sword 15 yards up dropping to the ground in its 0.46 sec (its streak behind it),
    # a sigil opening below. The last, unseen card keeps the model's bounds over where the sword starts.
    'RadiantBladeFall': radiant_mist('PAL_RadiantBladeFall', 9252, (
        (f'{RB}/streak', {'cards': ((0.0, 20.0, 8.0),), 'alpha': 0.8, 'pulse': 0, 'rise': (-12.5, 0.46)}),
        (f'{RB}/sword', {'cards': ((0.0, 15.0, 5.5),), 'alpha': 1.0, 'pulse': 0, 'rise': (-12.5, 0.46)}),
        (f'{RB}/sigil', {'flat': True, 'spots': ((0.0, 0.0, 0.08, 4.5, 0.0),), 'alpha': 0.9, 'turn': 2.0,
                         'pulse': 0, 'scale': [(0.0, 0.15), (1.0, 1.0)]}),
        (f'{RB}/glow', {'flat': True, 'spots': ((0.0, 0.0, 0.1, 3.5, 0.0),), 'alpha': 0.7, 'pulse': 0,
                        'scale': [(0.0, 0.3), (1.0, 1.0)]}),
        (f'{RB}/glow', {'cards': ((0.0, 24.0, 1.0),), 'alpha': 0.0, 'pulse': 0}),
    ), duration=460, fade=(0, 40)),
    # The Blade driven into the ground (4 yards of it standing, its tip under the ground): its steel and gold blended,
    # a shell of light about the blade; settling from a little larger as it lands.
    'RadiantBladeImpaled': {'model': 'PAL_RadiantBladeImpaled', 'effect': 9253, 'shape': 'spun',
                            'textures': (f'{RB}/sword_atlas', f'{RB}/lance_core'),
                            'options': {'export': f'{RB}/sword.gltf', 'duration': 1700, 'fade': (0, 600),
                                        'scale': 1.0, 'layers': (
                                            {'mesh': 0, 'texture': 0, 'alpha': 1.0, 'blend': 2, 'grow': (1.12, 1.0)},
                                            {'mesh': 1, 'texture': 0, 'alpha': 1.0, 'blend': 2, 'grow': (1.12, 1.0)},
                                            {'mesh': 2, 'texture': 1, 'alpha': 0.4, 'scroll': (0.0, 1.0),
                                             'flicker': (0.3, 0.0), 'grow': (1.3, 1.0)})}},
    'RadiantBladeBurst': radiant_mist('PAL_RadiantBladeBurst', 9254, (
        (f'{RB}/holy_ring', {'flat': True, 'spots': ((0.0, 0.0, 0.1, 11.0, 0.0),), 'alpha': 1.0, 'pulse': 0,
                             'scale': [(0.0, 0.15), (0.35, 1.0), (1.0, 1.15)]}),
        (f'{RB}/ray_burst', {'flat': True, 'spots': ((0.0, 0.0, 0.12, 6.0, 0.0),), 'alpha': 1.0, 'turn': 3.0,
                             'pulse': 0, 'scale': [(0.0, 0.3), (0.2, 1.2), (1.0, 1.3)]}),
        (f'{RB}/glow', {'cards': ((0.0, 1.5, 5.0),), 'alpha': 0.9, 'pulse': 0,
                        'scale': [(0.0, 0.4), (0.1, 1.2), (1.0, 0.5)]}),
        fire_bursts(upright(ring(2.8, 8, 0.2, 1.8)), alpha=0.85),
        (f'{RB}/mote', {'cards': tuple((r, 0.3, 0.3) for r in (0.8, 1.6, 2.4, 1.2, 2.0, 2.8, 1.0, 2.2)),
                        'alpha': 1.0, 'turn': 1.0, 'pulse': 0, 'rise': (3.5, 0.9)}),
    ), duration=900, fade=(0, 400)),
    'SearedMark': radiant_mist('PAL_SearedMark', 9255, (
        (f'{RB}/seared_mark', {'cards': ((0.0, 0.7, 0.95),), 'alpha': 0.95, 'pulse': 1.2}),
        *radiant_flames(upright(ring(0.32, 3, 0.4, 0.42)), alpha=0.55),
    )),
    'ScorchedGround': {'model': 'PAL_ScorchedGround', 'effect': 9256, 'shape': 'zone',
                       'textures': (f'{RB}/sigil', f'{VFX}/Circle_Cracks_01'),
                       'options': {'layers': (
                           {'texture': 0, 'size': 16.0, 'height': 0.12, 'alpha': 0.55, 'turn': 30.0, 'blend': 4},
                           {'texture': 1, 'size': 15.0, 'height': 0.1, 'tint': RADIANT_FIRE, 'alpha': 0.7,
                            'blend': 4, 'pulse': (1.4, 0.5)})}},
    'ScorchedFlames': radiant_mist('PAL_ScorchedFlames', 9257, (
        *radiant_flames(upright(ring(6.5, 12, 0.0, 1.5)), alpha=0.7),
        (f'{RB}/mote', {'cards': tuple((r, 0.0, 0.3) for r in (1.5, 3.0, 4.5, 6.0, 7.0, 2.2, 3.8, 5.2, 6.6, 2.8)),
                        'alpha': 1.0, 'turn': 6.0, 'pulse': 1.5, 'rise': (2.5, 1.5)}),
    )),
    'LightSearSigil': radiant_mist('PAL_LightSearSigil', 9258, (
        (f'{RB}/sigil', {'flat': True, 'spots': ((0.0, 0.0, 0.08, 3.2, 0.0),), 'alpha': 0.9, 'turn': 1.5,
                         'pulse': 0, 'max_size': 256, 'scale': [(0.0, 0.5), (0.3, 1.0), (1.0, 1.1)]}),
        (f'{RB}/mote', {'cards': tuple((0.8, 0.1, 0.25) for _ in range(6)), 'alpha': 1.0, 'turn': 1.0,
                        'pulse': 0, 'rise': (2.0, 0.7)}),
    ), duration=700, fade=(0, 300)),
})
VISUAL_DIVINE_STORM_SOUND, VISUAL_HAMMER_OF_WRATH_SOUND, VISUAL_HOLY_IMPACT_SOUND = 13444, 10014, 1272
VISUALS.update({
    'RadiantGuidance': {'copy': 32, 'id': 17162, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16112, {KIT_CHEST: 'RadiantGuidance', KIT_BASE: 0, 'sound': None, 'procs': False})}},
    'RadiantGuidanceBright': {'copy': 32, 'id': 17163, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16113, {KIT_BASE: 'RadiantGuidanceBright', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'RadiantEcho': {'copy': 58, 'id': 17164, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (16114, {KIT_BASE: 'RadiantEchoSweep', KIT_CHEST: 0, 'sound': VISUAL_DIVINE_STORM_SOUND})}},
    'RadiantEchoHit': {'copy': 58, 'id': 17165, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (16115, {KIT_CHEST: 'RadiantHit', KIT_BASE: 0, 'sound': VISUAL_HOLY_IMPACT_SOUND})}},
    'SearingLance': {'copy': 58, 'id': 17166, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (16116, {KIT_BASE: 'SearingLanceColumn', KIT_WORLD: 'SearingLanceImpact',
                           KIT_CHEST: FX_HOLY_UBER_CHEST, 'sound': VISUAL_HAMMER_OF_WRATH_SOUND})}},
    'Sunburst': {'copy': 58, 'id': 17167, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (16117, {KIT_BASE: 'SunburstBlast', KIT_CHEST: 0, 'sound': VISUAL_HAMMER_OF_WRATH_SOUND})}},
    'RadiantBladeFall': {'copy': 58, 'id': 17168, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (16118, {KIT_BASE: 'RadiantBladeFall', KIT_CHEST: 0, 'sound': None})}},
    'RadiantBladeStrike': {'copy': 58, 'id': 17169, 'clear': ('precast', 'cast'), 'kits': {
        'impact': (16119, {KIT_BASE: 'RadiantBladeImpaled', KIT_WORLD: 'RadiantBladeBurst',
                           KIT_CHEST: FX_HOLY_UBER_CHEST, 'sound': VISUAL_HAMMER_OF_WRATH_SOUND})}},
    'SearedMark': {'copy': 32, 'id': 17170, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16120, {KIT_HEAD: 'SearedMark', KIT_CHEST: 0, KIT_BASE: 0, 'sound': None, 'procs': False})}},
    'ScorchedGround': {'copy': 9735, 'id': 17171, 'clear': ('precast', 'cast', 'state', 'area'), 'kits': {
        'persistent': (16121, {KIT_WORLD: 'ScorchedGround', KIT_BASE: 'ScorchedFlames', 'procs': False})}},
    'LightSear': {'copy': VISUAL_HOLY_SHOCK, 'id': 17172, 'clear': ('impact',), 'kits': {
        'cast': (16122, {KIT_BASE: 'LightSearSigil'})}},
})
ICONS += ['Spell_Holy_HolyGuidance', 'Ability_Paladin_DivineStorm', 'Spell_Holy_SearingLightPriest',
          'Spell_Holy_SearingLight', 'Spell_Holy_HolyNova', 'Spell_Holy_SealOfWrath', 'Spell_Holy_LightsGrace',
          'Ability_Paladin_TouchedbyLight', 'Spell_Holy_InnerFire']
# The Radiant Blade's painting: last, so every icon id before it stays put.
BATCH2_PAINTINGS[95470] = RADIANT_ICON
ICONS += [RADIANT_ICON]

# ---- The Rune of the Veilblade (95510 on; runes.cpp's Veilblade section; .agents/plans/veilblade) ------------------
# Its modifier markers (95511 + slot x 5 + choice), Secret Technique in Blade Flurry's place (its look and cooldown),
# Predator's Fury in Vanish's (Shadow Dance's look), the strikes on the enemies ahead and about (a share of a hit: never
# a crit), its bleeds (Veiled Rupture, Crimson Opening, Crimson Crescendo: rune damage over time), Crimson Tempest in
# Slice and Dice's place (a finisher on an enemy, Eviscerate's; its bleed's stacks the enemy's own, a tick every
# 2 sec), Crimson Haste, the Veiled Mark, Veil of Blood and Final Performance. Its paintings: Syrei's (icons/spells).
VEIL_ICON = 'Ability_Rune_Veilblade'
SECRET_TECHNIQUE_ICON = 'Ability_Rogue_SecretTechnique'
SHADOW_STALKER_ICON = 'Ability_Rogue_ShadowStalker'
CRIMSON_TEMPEST_ICON = 'Ability_Rogue_CrimsonTempest'
# Throat Slit, Crimson Crescendo, Fan of Blades, Severance, Veil of Blood and Final Performance: retired (three choices
# a slot, 2026-12-24), their markers kept defined, never laid out; Crimson Crescendo's bleed, Veil of Blood's and Final
# Performance's strikes kept defined, never cast.
VEIL_MODIFIERS = [('Crimson Opening', 'Sweeping Shadows', "Predator's Opportunity", 'Quickened Veil', 'Throat Slit'),
                  ('Crimson Tempest', 'Crimson Crescendo', 'Fan of Blades', 'Relentless Tempo', 'Severance'),
                  ('Death from Every Direction', 'Lingering Shadows', 'Veiled Mark', 'Veil of Blood',
                   'Final Performance')]
BLADE_FLURRY_SPELL, SHADOW_DANCE_SPELL, EVISCERATE_SPELL = 13877, 51713, 2098
VEIL_DURATION_15S, VEIL_DURATION_30S = 8, 9                 # SpellDuration.dbc
VEIL_SPELLS = [buff(95511 + slot * 5 + choice, name, VEIL_ICON, '', DURATION_INFINITE,
                    {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
               for slot, names in enumerate(VEIL_MODIFIERS) for choice, name in enumerate(names)]
SECRET_TECHNIQUE_TEXT = ('For 15 sec, your combo point generators give 5 combo points when they hit, your damaging '
                         'finishers also strike up to 5 more enemies within 10 yards in front of you for 50% of '
                         'their hit (Rupture bleeds them for 50%), your finishers cost 20% less Energy, and your '
                         'abilities need no position. Each combo point you spend takes 1 sec off its cooldown.')
SHADOW_STALKER_TEXT = ('For 15 sec, you deal 15% more damage, and your abilities need no position. It does not '
                       'stealth you or drop threat. Each combo point you spend takes 1 sec off its cooldown.')
SECRET_TECHNIQUE = buff(95526, 'Secret Technique', SECRET_TECHNIQUE_ICON, SECRET_TECHNIQUE_TEXT, VEIL_DURATION_15S,
                        {1: aura(AURA_DUMMY, 1, 0)})
SECRET_TECHNIQUE['copy'] = BLADE_FLURRY_SPELL               # its look, its 2 min cooldown, the global cooldown
SECRET_TECHNIQUE['set'] = {**SECRET_TECHNIQUE['set'], 'Attributes': 0x40010, 'RecoveryTime': 120000,
                           'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1000,
                           'SpellVisual': 211, 'PowerType': POWER_ENERGY, 'ManaCost': 0}
SHADOW_STALKER = buff(95527, 'Predator\'s Fury', SHADOW_STALKER_ICON, SHADOW_STALKER_TEXT, VEIL_DURATION_15S,
                      {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 15, ALL_SCHOOLS)})
SHADOW_STALKER['copy'] = SHADOW_DANCE_SPELL                 # its look (the purple shadow about the Hero)
SHADOW_STALKER['set'] = {**SHADOW_STALKER['set'], 'Attributes': 0x50010, 'RecoveryTime': 90000,
                         'SpellVisual': 11827, 'PowerType': POWER_ENERGY, 'ManaCost': 0,
                         'AttributesEx2': SPELL_ATTR2_ALLOW_WHILE_NOT_SHAPESHIFTED}
SHADOW_STALKER['stances'] = 1                               # Cat Form too (as Secret Technique and Crimson Tempest)
CRIMSON_TEMPEST = {
    'id': 95536, 'copy': EVISCERATE_SPELL, 'name': 'Crimson Tempest', 'icon': CRIMSON_TEMPEST_ICON,
    # Per combo point, as Envenom lists its doses: what a finisher's stacks bleed over their time on its own target
    # (4 sec + 2 a point, a tick every 2 sec of 2% of attack power a stack: runes.cpp, CRIMSON_TEMPEST_AP times
    # TEMPEST_OWN_SHARE; 4% on the enemies ahead, TEMPEST_SPREAD_SHARE), and Crimson Haste's time (6 sec + 3 a point).
    'description': 'Finishing move that slashes your target and increases your attack speed by 30%. Every finisher '
                   'you use, this one too, leaves a Crimson Tempest on its target: 1 stack a combo point (10 at '
                   'most, each enemy its own), each stack bleeding it for 2% of your attack power every 2 sec. '
                   'Another finisher adds stacks and renews it. During Secret Technique it also lands on up to 5 '
                   'more enemies in front of you, each stack there bleeding for 4%. Lasts longer per combo point:'
                   + ''.join(f'\r\n   {n} point{"s" if n > 1 else "  "}: ${{$AP*0.02*{n}*{2 + n}}} bleed damage over '
                             f'{4 + 2 * n} sec, {6 + 3 * n} sec attack speed' for n in range(1, 6)),
    'tooltip': '',
    'set': {'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0, 'ManaCost': 35,
            'RecoveryTime': 0, 'CategoryRecoveryTime': 0, 'Category': 0, 'ProcFlags': 0},
    'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                    'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0}},
    'clear': [2, 3],
}
SPELL_CLASSES.update({95526: 'ROGUE', 95527: 'ROGUE', 95536: 'ROGUE'})


def veil_tick(spell_id, name, icon, school):
    spell = strike(spell_id, name, icon, school)
    spell['set'] = {**spell['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
    return spell


CRIMSON_TEMPEST_BLEED = dot(95537, 'Crimson Tempest', CRIMSON_TEMPEST_ICON, PHYSICAL, VEIL_DURATION_15S,   # 6-14
                            # $w1: the aura's own amount, the tick's damage the server set (TempestOn: its stacks in)
                            'Bleeding for $w1 Physical damage every 2 sec.')
CRIMSON_TEMPEST_BLEED['effects'][1]['Amplitude'] = 2000
CRIMSON_TEMPEST_BLEED['set'] = {**CRIMSON_TEMPEST_BLEED['set'], 'StackAmount': 10}
VEIL_SPELLS += [
    buff(95510, 'Rune of the Veilblade', VEIL_ICON,
         'Blade Flurry becomes Secret Technique: for 15 sec, generators give 5 combo points and finishers strike up '
         'to 5 more enemies in front of you for 50%. Vanish becomes Predator\'s Fury: for 15 sec, 15% more damage. '
         'Each combo point you spend takes 1 sec off both.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    SECRET_TECHNIQUE,
    SHADOW_STALKER,
    veil_tick(95528, 'Secret Technique', SECRET_TECHNIQUE_ICON, PHYSICAL),
    veil_tick(95529, 'Sweeping Shadows', 'Ability_Rogue_FanOfKnives', PHYSICAL),
    dot(95530, 'Veiled Rupture', 'Ability_Rogue_Rupture', PHYSICAL, VEIL_DURATION_30S,     # as long as Rupture
        'Bleeding every second.'),
    veil_tick(95531, 'Veiled Rupture', 'Ability_Rogue_Rupture', PHYSICAL),
    dot(95532, 'Crimson Opening', 'Ability_Rogue_BloodyEye', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    veil_tick(95533, 'Crimson Opening', 'Ability_Rogue_BloodyEye', PHYSICAL),
    # 95534, 95535 (Crimson Crescendo): retired, kept defined, never cast
    dot(95534, 'Crimson Crescendo', 'Ability_Rogue_Eviscerate', PHYSICAL, DURATION_6S, 'Bleeding every second.'),
    veil_tick(95535, 'Crimson Crescendo', 'Ability_Rogue_Eviscerate', PHYSICAL),
    CRIMSON_TEMPEST,
    CRIMSON_TEMPEST_BLEED,
    veil_tick(95538, 'Crimson Tempest', CRIMSON_TEMPEST_ICON, PHYSICAL),
    shown(95539, 'Crimson Haste', 'Ability_Rogue_SliceDice', 'Attack speed increased by 30%.', VEIL_DURATION_30S,
          effects={1: aura(AURA_MOD_MELEE_HASTE, 30, 0)}),
    harmful(95540, 'Veiled Mark', 'Ability_Rogue_FindWeakness', "Taking 35% more damage from the Rogue.",
            VEIL_DURATION_15S, aura(AURA_MOD_DAMAGE_FROM_CASTER, 35, ALL_SCHOOLS), PHYSICAL),
    # 95541 (Veil of Blood), 95542 (Final Performance): retired, kept defined, never cast
    veil_tick(95541, 'Veil of Blood', 'Spell_Shadow_RitualOfSacrifice', SHADOW),
    veil_tick(95542, 'Final Performance', SHADOW_STALKER_ICON, SHADOW),
]
for _spell in VEIL_SPELLS:
    if _spell['id'] == 95510:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
CRIMSON_TEMPEST['set']['FacingCasterFlags'] = 1     # a finisher on the enemy before you, as Eviscerate
SPELLS += VEIL_SPELLS
ICONS += ['Ability_Rogue_FanOfKnives', 'Ability_Rogue_Rupture', 'Ability_Rogue_BloodyEye', 'Ability_Rogue_Eviscerate',
          'Ability_Rogue_SliceDice', 'Ability_Rogue_FindWeakness', 'Spell_Shadow_RitualOfSacrifice',
          SECRET_TECHNIQUE_ICON, SHADOW_STALKER_ICON, CRIMSON_TEMPEST_ICON]
# The Veilblade's painting: last, so every icon id before it stays put.
BATCH2_PAINTINGS[95510] = VEIL_ICON
ICONS += [VEIL_ICON]

# ---- The Scarlet Craving's Bloody Dosage (95560 on; runes.cpp's Scarlet Craving section) ------------------------
# Bloody Dosage in Shadow Dance's place (its own painting, last of the icons; 1 min, 10 sec: the options' time and
# cooldown are the server's). The Bloody poisons (95561-95585, runes.cpp BLOODY_POISONS: Instant Poison's 9 ranks,
# Deadly Poison's 9, Wound Poison's 7), cast in their poison's place during it: their rank's copy (its family flags,
# so the poison talents keep to it), Physical, a bleed, in Rupture's red. Deadly Poison's doses bleed as its own did
# (5 stacks, a tick every 3 sec); Instant and Wound Poison's hit (Wound Poison's healing cut no more) bleeds over 4
# sec, a tick a second. Lacerate's bleed (Eviscerate's and Envenom's option) and its tick: retired with it
# (2026-12-24).
BLOODY_DOSAGE_ICON = 'Ability_Rogue_BloodyDosage'        # Syrei's painting (icons/spells)
DURATION_4S = 35                                    # SpellDuration.dbc
BLOODY_RED = 250                                    # Rupture's bleed
ROMAN = ['', ' II', ' III', ' IV', ' V', ' VI', ' VII', ' VIII', ' IX']
# Each poison: its ranks, and (Instant and Wound Poison) each rank's hit as the game rolls it on average.
BLOODY_POISONS = [
    ('Instant Poison', 'Ability_Poisons', [8680, 8685, 8689, 11335, 11336, 11337, 26890, 57964, 57965],
     [15, 23, 34, 51, 71, 88, 188, 286, 350]),
    ('Deadly Poison', 'Ability_Rogue_DualWeild', [2818, 2819, 11353, 11354, 25349, 26968, 27187, 57969, 57970],
     None),
    ('Wound Poison', 'INV_Misc_Herb_16', [13218, 13222, 13223, 13224, 27189, 57974, 57975],
     [17, 25, 38, 53, 112, 188, 231]),
]
BLOODY_DOSAGE = buff(95560, 'Bloody Dosage', BLOODY_DOSAGE_ICON,
                     'For 10 sec, the poisons you apply land as bleeds: Deadly Poison bleeds as it would poison, and '
                     'Instant and Wound Poison\'s hit bleeds over 4 sec instead. Each counts as a bleed of yours.',
                     DURATION_10S, {1: aura(AURA_DUMMY, 1, 0)})
BLOODY_DOSAGE['copy'] = SHADOW_DANCE_SPELL          # its cooldown's place on the bars, off the global cooldown
BLOODY_DOSAGE['set'] = {**BLOODY_DOSAGE['set'], 'Attributes': 0x50010, 'RecoveryTime': 60000,
                        'SpellVisual': 11821, 'PowerType': POWER_ENERGY, 'ManaCost': 0,
                        'SpellFamilyName': ROGUE_FAMILY, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0,
                        'SpellFamilyFlags2': 0}
BLOODY_DOSAGE['tooltip'] = 'Your poisons land as bleeds.'
BLOODY_SPELLS = [BLOODY_DOSAGE]
_bloody = 95561
for _name, _icon, _ranks, _hits in BLOODY_POISONS:
    for _rank, _source in enumerate(_ranks):
        _spell = {'id': _bloody, 'copy': _source, 'name': 'Bloody ' + _name + ROMAN[_rank],
                  'icon': _icon, 'description': '', 'tooltip': 'Bleeding every $t1 sec.',
                  'set': {'SchoolMask': PHYSICAL, 'SpellMechanic': MECHANIC_BLEED, 'Dispel': DISPEL_NONE,
                          'SpellVisual': BLOODY_RED, 'FacingCasterFlags': 0,
                          'SpellFamilyName': ROGUE_FAMILY}}   # its family flags kept: the poison talents
        if _hits:                                   # the hit over 4 sec, a tick a second
            _spell['set']['DurationIndex'] = DURATION_4S
            _spell['effects'] = {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_PERIODIC_DAMAGE,
                                     'BasePoints': max(1, round(_hits[_rank] / 4)) - 1, 'DieSides': 1,
                                     'RealPointsPerLevel': 0.0, 'Amplitude': 1000, 'MiscValue': 0,
                                     'TargetA': TARGET_UNIT_TARGET_ENEMY, 'TargetB': 0, 'TriggerSpell': 0}}
            _spell['clear'] = [2, 3]
        BLOODY_SPELLS.append(_spell)
        _bloody += 1
assert _bloody == 95586
_lacerate_tick = strike(95587, 'Lacerate', 'Ability_Rogue_Eviscerate', PHYSICAL)
_lacerate_tick['set'] = {**_lacerate_tick['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT, 'SpellVisual': 5119}
_lacerate = dot(95586, 'Lacerate', 'Ability_Rogue_Eviscerate', PHYSICAL, DURATION_6S, 'Bleeding every second.')
_lacerate['set'] = {**_lacerate['set'], 'SpellVisual': BLOODY_RED, 'FacingCasterFlags': 0}
BLOODY_SPELLS += [_lacerate, _lacerate_tick]
SPELL_CLASSES.update({95560: 'ROGUE'})
SPELLS += BLOODY_SPELLS
ICONS += ['Ability_Poisons', 'Ability_Rogue_DualWeild', 'INV_Misc_Herb_16', 'Ability_Rogue_Eviscerate']
# Bloody Dosage's painting: last, so every icon id before it stays put.
BATCH2_PAINTINGS[95560] = BLOODY_DOSAGE_ICON
ICONS += [BLOODY_DOSAGE_ICON]

# ---- The Rune of the Forgebrand (95600 on; runes.cpp's Forgebrand section; .agents/plans/shaman-runes) -------------
# Its modifier markers (95601 + slot x 3 + choice: three a slot from the start), the Brands on an enemy (the Hero's
# own, 7 at most: Tempered Steel), Forge Burst (Lava Lash's blast of the Brands and its sparks), Molten Wound (rune
# damage over time, Flame Shock's look), Forge Fire's ground and its tick (never a crit). Its painting: the owner's,
# a flaming molten rock (icons/spells, large/ for the card).
FORGE_ICON = 'Ability_Rune_Forgebrand'
FORGE_MODIFIERS = [('Wildfire Sparks', 'Forge Fire', 'Searing Shock'),
                   ('White-Hot', 'Tempered Steel', 'Quench'),
                   ('Hot Hand', 'Slow Forge', 'Storm and Forge')]
VISUAL_FLAME_SHOCK_DOT = 3445                       # Flame Shock's burning (SpellVisual)
FORGE_SPELLS = [buff(95601 + slot * 3 + choice, name, FORGE_ICON, '', DURATION_INFINITE,
                     {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                for slot, names in enumerate(FORGE_MODIFIERS) for choice, name in enumerate(names)]
_forge_brand = harmful(95610, 'Forge Brand', 'Spell_Fire_SealOfFire',
                       "Branded by the Shaman's forge: their Lava Lash bursts every Brand.", DURATION_15S,
                       aura(AURA_DUMMY, 1, 0), FIRE)
_forge_brand['set'] = {**_forge_brand['set'], 'StackAmount': 7}
_molten_wound = dot(95612, 'Molten Wound', 'Spell_Fire_Immolation', FIRE, DURATION_6S, 'Fire damage every second.')
_molten_wound['set'] = {**_molten_wound['set'], 'SpellVisual': VISUAL_FLAME_SHOCK_DOT}
_molten_tick = strike(95613, 'Molten Wound', 'Spell_Fire_Immolation', FIRE)
_forge_fire_tick = strike(95615, 'Forge Fire', 'Spell_Shaman_LavaFlow', FIRE)
for _tick in (_molten_tick, _forge_fire_tick):
    _tick['set'] = {**_tick['set'], 'AttributesEx2': SPELL_ATTR2_CANT_CRIT}
FORGE_SPELLS += [
    buff(95600, 'Rune of the Forgebrand', FORGE_ICON,
         'Your melee swings brand their target (up to 5 Brands, 15 sec) and Flame Shock brands it twice. Lava Lash '
         'bursts the Brands for 30% of your attack power each as Fire damage, and sparks leap to nearby enemies. A '
         'burst of 5 leaves a Molten Wound.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    _forge_brand,
    strike(95611, 'Forge Burst', 'Spell_Fire_FlameTounge', FIRE, VISUAL_FIRE_BLAST),
    _molten_wound,
    _molten_tick,
    ground(95614, 'Forge Fire', 'Spell_Shaman_LavaFlow', 'ScaldingGround', DURATION_6S),
    _forge_fire_tick,
]
for _spell in FORGE_SPELLS:
    if _spell['id'] == 95600:                       # the rune's own aura: hidden, as every rune's; its procs: swings
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes'],     # and harmful spells landed
                         'ProcFlags': PROC_DONE_MELEE_AUTO_ATTACK | PROC_DONE_MAGIC_SPELL_NEGATIVE, 'ProcChance': 101}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += FORGE_SPELLS
ICONS += ['Spell_Fire_SealOfFire', 'Spell_Fire_FlameTounge', 'Spell_Fire_Immolation', 'Spell_Shaman_LavaFlow']
# The Forgebrand's painting: last, so every icon id before it stays put.
BATCH2_PAINTINGS[95600] = FORGE_ICON
ICONS += [FORGE_ICON]

# ---- The Rune of the Kindled Effigy (95640 on; runes.cpp's Kindled Effigy section; .agents/plans/shaman-runes) -----
# Its modifier markers (95641 + slot x 3 + choice: three a slot from the start), the Kindled Effigy in Searing Totem's
# place (the fire totem: on the totem bar too, multi-cast, standing for the totem it replaces), the Heat on the Hero
# (15 at most: White Heat), the Effigy's bolts and their missiles (Searing Totem's own flying fire, Lava Burst's for the
# Lava Bolt), Effigy Nova (Fire Nova's ring about its target) and Branding Bolts (the Hero's own stacks on an enemy).
# Its painting: the owner's, a burning carved totem (icons/spells, large/ for the card).
EFFIGY_ICON = 'Ability_Rune_KindledEffigy'
EFFIGY_MODIFIERS = [('Spitfire', 'Wildfire Idol', 'Effigy Nova'),
                    ('White Heat', 'Branding Bolts', 'Stoked Fury'),
                    ('Quick Kindling', 'Slow Burn', 'Walking Flame')]
VISUAL_SEARING_TOTEM, VISUAL_SEARING_BOLT, VISUAL_LAVA_BURST = 221, 67, 11565
EFFIGY_SPELLS = [buff(95641 + slot * 3 + choice, name, EFFIGY_ICON, '', DURATION_INFINITE,
                      {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                 for slot, names in enumerate(EFFIGY_MODIFIERS) for choice, name in enumerate(names)]
_effigy_button = action(95650, 'Kindled Effigy', 'Spell_Fire_SearingTotem',
                        'Plant a Kindled Effigy for 1 min in place of your fire totem. Every 2 sec it hurls an Effigy '
                        'Bolt at your target within 30 yards of it: 10% of your Fire spell power as Fire damage, 10% '
                        'more for each Heat. Your Fire hits stoke the Heat; at 10, your Lava Burst on its target makes '
                        'it hurl a Lava Bolt too.', 0, visual=VISUAL_SEARING_TOTEM)
_effigy_button['set'] = {**_effigy_button['set'], 'ManaCost': 0, 'ManaCostPercentage': 7, 'SchoolMask': FIRE,
                         'StartRecoveryCategory': GCD_CATEGORY, 'StartRecoveryTime': 1000,
                         'AttributesEx7': SPELL_ATTR7_CAN_BE_MULTI_CAST}
_effigy_button['tooltip'] = _effigy_button['description']
SPELL_CLASSES[95650] = 'SHAMAN'
_effigy_heat = shown(95651, 'Heat', 'Spell_Fire_Fire',
                     'Your Kindled Effigy burns hotter: its bolts deal 10% more for each Heat. At 10, your Lava Burst '
                     'on its target makes it hurl a Lava Bolt.', DURATION_INFINITE)
_effigy_heat['set'] = {**_effigy_heat['set'], 'StackAmount': 15}
_effigy_bolt_look = look(95653, 'Effigy Bolt', 'Spell_Fire_SearingTotem', VISUAL_SEARING_BOLT, TARGET_UNIT_TARGET_ANY)
_effigy_bolt_look['set'] = {**_effigy_bolt_look['set'], 'Speed': 19.0}          # Searing Totem's Attack's
_lava_bolt_look = look(95655, 'Lava Bolt', 'Spell_Shaman_LavaBurst', VISUAL_LAVA_BURST, TARGET_UNIT_TARGET_ANY)
_lava_bolt_look['set'] = {**_lava_bolt_look['set'], 'Speed': 24.0}              # Lava Burst's
_branding = harmful(95658, 'Branding Bolts', 'Spell_Fire_Fireball',
                    "Takes 2% more of the shaman's Fire damage for each stack.", DURATION_6S, aura(AURA_DUMMY, 1, 0),
                    FIRE)
_branding['set'] = {**_branding['set'], 'StackAmount': 5}
EFFIGY_SPELLS += [
    buff(95640, 'Rune of the Kindled Effigy', EFFIGY_ICON,
         'Searing Totem becomes the Kindled Effigy: every 2 sec it hurls an Effigy Bolt at your target, stronger for '
         'each Heat your Fire hits stoke (up to 10). At 10 Heat, your Lava Burst on its target makes it hurl a Lava '
         'Bolt too. The Heat cools 1 every 3 sec.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    _effigy_button,
    _effigy_heat,
    strike(95652, 'Effigy Bolt', 'Spell_Fire_SearingTotem', FIRE),
    _effigy_bolt_look,
    strike(95654, 'Lava Bolt', 'Spell_Shaman_LavaBurst', FIRE),
    _lava_bolt_look,
    strike(95656, 'Effigy Nova', 'Spell_Fire_SealOfFire', FIRE),
    look(95657, 'Effigy Nova', 'Spell_Fire_SealOfFire', VISUAL_FIRE_NOVA),
    _branding,
]
for _spell in EFFIGY_SPELLS:
    if _spell['id'] == 95640:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += EFFIGY_SPELLS
ICONS += [name for name in ('Spell_Fire_SearingTotem', 'Spell_Fire_Fire', 'Spell_Fire_Fireball') if name not in ICONS]
# The Kindled Effigy's painting: last, so every icon id before it stays put.
BATCH2_PAINTINGS[95640] = EFFIGY_ICON
ICONS += [EFFIGY_ICON]

# ---- The Rune of the Gathering Squall (95680 on; runes.cpp's Gathering Squall section; .agents/plans/shaman-runes) --
# Its modifier markers (95681 + slot x 3 + choice: three a slot from the start; Downpour's also lets Chain Lightning,
# the Shaman's, jump to 2 more enemies), the Static on the Hero (14 at most: Heavy Static), the Squall's strike (one
# meter line: forks and Thunderous Bolt's strike too; a strike from the sky), Downpour's Drenched (the Hero's own, on an
# enemy) and Quickening Squall's instant Lightning Bolt or Chain Lightning (one charge). The cloud is a creature
# (titan_gathering_squall.sql). Its painting: the owner's, a lightning storm swirl
# (icons/spells, large/ for the card).
SQUALL_ICON = 'Ability_Rune_GatheringSquall'
SQUALL_MODIFIERS = [('Wide Squall', 'Forking Strikes', 'Downpour'),
                    ('Eye of the Squall', 'Heavy Static', 'Thunderous Bolt'),
                    ('Lingering Squall', 'Racing Squall', 'Quickening Squall')]
SQUALL_SPELLS = [buff(95681 + slot * 3 + choice, name, SQUALL_ICON, '', DURATION_INFINITE,
                      {1: aura(AURA_DUMMY, 1, 0)}, hidden=True)
                 for slot, names in enumerate(SQUALL_MODIFIERS) for choice, name in enumerate(names)]
_downpour = next(spell for spell in SQUALL_SPELLS if spell['id'] == 95683)
_downpour['effects'] = {**_downpour['effects'],
                        2: {**aura(AURA_ADD_FLAT_MODIFIER, 2, SPELLMOD_JUMP_TARGETS), 'Mask': CHAIN_LIGHTNING_FLAG}}
_downpour['set'] = {**_downpour['set'], 'SpellFamilyName': SHAMAN_FAMILY}
_squall_static = shown(95690, 'Static', 'Spell_Shaman_StaticShock',
                       'Your Gathering Squall strikes once every 2 sec for every 2 Static. With none added for 3 sec, '
                       'Static fades.', DURATION_INFINITE)
_squall_static['set'] = {**_squall_static['set'], 'StackAmount': 14}
_drenched = harmful(95692, 'Drenched', 'Spell_Nature_Tranquility',
                    "Takes 50% more from the shaman's Gathering Squall.", DURATION_6S, aura(AURA_DUMMY, 1, 0), NATURE)
SQUALL_SPELLS += [
    buff(95680, 'Rune of the Gathering Squall', SQUALL_ICON,
         'Your Lightning Bolt and Chain Lightning gather a storm cloud over the enemy they hit and add Static '
         '(Lightning Bolt 2, each enemy Chain Lightning hits 1; up to 10). Once every 2 sec for every 2 Static, the '
         'Squall strikes every enemy within 10 yards of its enemy for 5% of your Nature spell power.',
         DURATION_INFINITE, {1: aura(AURA_DUMMY, 1, 0)}),
    _squall_static,
    strike(95691, 'Squall', 'Spell_Nature_CallStorm', NATURE, VISUAL_SKY_STRIKE),
    _drenched,
    family_mod(95693, 'Quickening Squall', 'Spell_Nature_UnrelentingStorm',
               'Your next Lightning Bolt or Chain Lightning is instant.', DURATION_10S, SHAMAN_FAMILY,
               (LIGHTNING_BOLT_FLAGS[0] | CHAIN_LIGHTNING_FLAG, 0, 0), AURA_ADD_PCT_MODIFIER, SPELLMOD_CASTING_TIME,
               -100),
]
for _spell in SQUALL_SPELLS:
    if _spell['id'] == 95680:                       # the rune's own aura: hidden, as every rune's
        _spell['set'] = {**_spell['set'], 'Attributes': HIDDEN['Attributes']}
    _spell['set'] = {**_spell.get('set', {}), 'FacingCasterFlags': 0}
SPELLS += SQUALL_SPELLS
ICONS += [name for name in ('Spell_Shaman_StaticShock', 'Spell_Nature_CallStorm', 'Spell_Nature_Tranquility',
                            'Spell_Nature_UnrelentingStorm') if name not in ICONS]
# The Gathering Squall's painting: last, so every icon id before it stays put.
BATCH2_PAINTINGS[95680] = SQUALL_ICON
ICONS += [SQUALL_ICON]
