#!/usr/bin/env python3
"""Add Emberforge's own spells (the Demon Hunter's) to Spell.dbc and SpellIcon.dbc (WoW 3.3.5a),
their own visuals to SpellVisual.dbc, SpellVisualKit.dbc and SpellVisualEffectName.dbc, and their own
sounds to SoundEntries.dbc.

Each spell is a copy of a Blizzard spell (its attributes, visuals, targeting) with some fields
changed, so it behaves and looks like a real ability. The same rows go to the client (the patched
DBCs, in the client patch) and to the server (`spell_dbc` rows, written with --sql to
data/sql/db-world/): both must agree on every spell.

Resources: Emberforge has no Runic Power: every spell costing or giving it uses Rage instead, the
Demon Hunter's included (convert_runic_power; the server: src/hero_resources.cpp), and every spell
text that says Runic Power says Rage.

Visuals: a spell with a "visual" gets one of VISUALS, a copy of a Blizzard visual whose kits carry
our trails and Blizzard's own effect models. The trail models are built by models/spell_effects.py
from spells/<model>.png (build_patch.py puts them in the client patch under Spells\\Emberforge).

Usage: python3 patch_spells.py <dir with original DBCs> <output dir> [--sql <out.sql>]
"""

import re
import struct
import sys
from pathlib import Path

import cooldown_groups
import patch_monk
import patch_player
import patch_ranks
import patch_runes
import patch_talents
import patch_tier_sets

HERE = Path(__file__).resolve().parent
SPELL_FIELDS = 234
ICON_FIELDS = 2
FIRST_ICON_ID = 4400            # SpellIcon.dbc ends at 4375

# Spell.dbc columns (3.3.5a, as AzerothCore's SpellEntry / spell_dbc), by name. Effects are 1-3.
FIELDS = {
    'Category': 1, 'Dispel': 2, 'SpellMechanic': 3, 'Attributes': 4, 'AttributesEx': 5, 'AttributesEx2': 6, 'AttributesEx3': 7,
    'AttributesEx4': 8, 'AttributesEx5': 9, 'AttributesEx6': 10, 'AttributesEx7': 11, 'Stances': 12, 'StancesNot': 14,
    'TargetAuraState': 21,
    'CastingTimeIndex': 28, 'RecoveryTime': 29, 'CategoryRecoveryTime': 30, 'InterruptFlags': 31,
    'AuraInterruptFlags': 32, 'ChannelInterruptFlags': 33, 'MaxLevel': 37, 'BaseLevel': 38,
    'SpellLevel': 39, 'DurationIndex': 40, 'PowerType': 41, 'ManaCost': 42, 'RangeIndex': 46,
    'EquippedItemClass': 68, 'EquippedItemSubClassMask': 69,
    'EquippedItemInventoryTypeMask': 70, 'SpellVisual': 131, 'SpellIconID': 133,
    'ActiveIconID': 134, 'ManaCostPercentage': 204, 'StartRecoveryCategory': 205, 'StartRecoveryTime': 206,
    'SpellFamilyName': 208, 'SpellFamilyFlags0': 209, 'SpellFamilyFlags1': 210, 'SpellFamilyFlags2': 211,
    'MaxAffectedTargets': 212, 'DmgClass': 213, 'Speed': 47, 'ProcFlags': 34, 'ProcChance': 35, 'ProcCharges': 36, 'StackAmount': 49,
    'SchoolMask': 225, 'RuneCostID': 226,
    'CasterAuraSpell': 24, 'FacingCasterFlags': 19,
}
EFFECT_FIELDS = {       # name: (first column, is float); effect n is first column + n - 1
    'Effect': (71, False), 'DieSides': (74, False), 'RealPointsPerLevel': (77, True), 'BasePoints': (80, False),
    'Mechanic': (83, False), 'TargetA': (86, False), 'TargetB': (89, False), 'RadiusIndex': (92, False),
    'Aura': (95, False), 'Amplitude': (98, False), 'ValueMultiplier': (101, True), 'ChainTarget': (104, False),
    'ItemType': (107, False), 'MiscValue': (110, False), 'MiscValueB': (113, False), 'TriggerSpell': (116, False),
    'PointsPerComboPoint': (119, True), 'DamageMultiplier': (216, True), 'BonusMultiplier': (229, True),
}
CLASS_MASK = 122        # 3 x 3 columns: the effects' spell class masks
NAME, RANK, DESCRIPTION, TOOLTIP = 136, 153, 170, 187     # 16 locales each, then a flags column
FLOAT_COLUMNS = {47} | {first + n for first, flt in EFFECT_FIELDS.values() if flt for n in range(3)}
STRING_COLUMNS = {base + n for base in (NAME, RANK, DESCRIPTION, TOOLTIP) for n in range(16)}

# SpellVisual.dbc (32 columns), SpellVisualKit.dbc (38), SpellVisualEffectName.dbc (7: id, name,
# file, area size, scale, min scale, max scale).
VISUAL_FIELDS, KIT_FIELDS, EFFECT_NAME_FIELDS = 32, 38, 7
# SpellChainEffects.dbc (beams): 177-byte records, 39 four-byte fields, then bytes (the first four: the beam's color,
# alpha, red, green, blue, multiplying its texture).
CHAIN_RECORD, CHAIN_TEXTURE, CHAIN_COLOR = 177, 7, 156
CHAIN_FIELDS = {'AvgSegLen': (1, True), 'Width': (2, True), 'NoiseScale': (3, True), 'TexCoordScale': (4, True),
                'SegDuration': (5, False), 'SegDelay': (6, False)}
VISUAL_MISSILE_MODEL, VISUAL_MISSILE_SOUND, VISUAL_MISSILE_CAST_OFFSET = 8, 11, 26     # offset: x, y, z
VISUAL_MISSILE_MOTION = 21      # SpellMissileMotion: a scripted flight path (0: straight)
# SpellVisual columns; 'persistent' is the kit a persistent area (a dynamic object) shows for as long as it lasts,
# 'area' the one it shows (a sound) as it appears, 'impactarea' the one a missile shows where it lands on the ground.
VISUAL_KITS = {'precast': 1, 'cast': 2, 'impact': 3, 'state': 4, 'statedone': 5, 'channel': 6, 'area': 23,
               'impactarea': 24, 'persistent': 25}
KIT_HEAD, KIT_CHEST, KIT_BASE, KIT_LEFT_HAND, KIT_RIGHT_HAND, KIT_BREATH = 3, 4, 5, 6, 7, 8
KIT_LEFT_WEAPON, KIT_RIGHT_WEAPON, KIT_WORLD = 9, 10, 14
HANDS, WEAPONS = (KIT_LEFT_HAND, KIT_RIGHT_HAND), (KIT_LEFT_WEAPON, KIT_RIGHT_WEAPON)
KIT_ANIM = 2
KIT_PROCS, KIT_PROC_PARAMS = range(17, 21), range(21, 37)   # character effects (tints, ground decals)
NO_ANIM = 0xFFFFFFFF
# The Demon Hunter's own animations, in slots no Blizzard model uses: the retail ones, added to the character
# models (models/retarget_character.py) and the demon forms (models/creature_gltf_to_m2.py). A model without
# them (a race not converted yet) stands still instead.
ANIM_BLADE_DANCE, ANIM_FEL_RUSH, ANIM_BACK_FLIP, ANIM_GLAIVE_THROW = 215, 216, 217, 219
ANIM_GLAIVE_STRIKE, ANIM_GLAIVE_BIG_STRIKE = 220, 221
# Their AnimationData rows (the client's) are made like the Blizzard animation each stands in for, which is also
# the fallback a model without the new one plays: its weapon and body flags make it an action that plays over
# the idle and ready stances (a custom spell row has none: full body, lowest priority). Body flags, as Blizzard
# uses them: 0x20 plays on the upper body over running legs (attacks, specials), 0x8 lets a hit's flinch
# (CombatWound) cut it short (attacks, casts), 0x100 an action. A moving character's legs always play the movement
# animation: without 0x20 an action does not play at all while moving (tried for Blade Dance: a whole-body 0x100,
# and Knockdown's 0x180, which also stops the player in place). Blade Dance's full body while moving is the demon
# form's Blade Dance variant (models/creature_gltf_to_m2.py).
# (slot, Blizzard animation copied, body flags or None to copy them too)
BODY_UPPER = 0x120
ANIMATION_ROWS = [
    (ANIM_BLADE_DANCE, 126, None),              # Whirlwind: upper body over running legs
    (ANIM_FEL_RUSH, 126, None),                 # Whirlwind's flags; no fallback (Fel Rush had no animation)
    (ANIM_BACK_FLIP, 37, None),                 # JumpStart
    (ANIM_BACK_FLIP + 1, 38, None),             # Jump
    (ANIM_GLAIVE_THROW, 107, BODY_UPPER),       # AttackThrown, not cut by hits
    (ANIM_GLAIVE_STRIKE, 17, BODY_UPPER),       # Attack1H, not cut by hits
    (ANIM_GLAIVE_BIG_STRIKE, 57, None),         # Special1H (not cut by hits already)
]
ANIMATION_FIELDS = 8
ANIM_WEAPON_FLAGS, ANIM_BODY_FLAGS, ANIM_FALLBACK = 2, 3, 5   # weapon, body, flags, fallback: columns 2 to 5
BLANK_KIT = 3049    # Sinister Strike's impact: a chest effect and its hit sound (set them to 0 / None)
EFFECTS_DIR = 'Spells\\Emberforge'     # client folder of our effect models
# SoundEntries.dbc (30 columns): id, type, name, 10 files, 10 weights, folder, volume, flags, min
# distance, distance cutoff, EAX, advanced id.
SOUND_FIELDS = 30
SOUND_NAME, SOUND_FILES, SOUND_WEIGHTS, SOUND_FOLDER = 2, 3, 13, 23
SOUNDS_DIR = 'Sound\\Spells\\Emberforge'     # client folder of our sounds (from sounds/*.wav)
KIT_SOUND = 15

# Values used below.
SHADOW = 0x20                   # the Demon Hunter's school (Chaos, every school, before)
PHYSICAL = 0x1
DMG_CLASS_MELEE = 2
RAGE = 1                        # the Demon Hunter's power (Fury, the client's Runic Power, before)
ONE_HANDED_WEAPONS = 0xA091     # one-handed axes, maces and swords, fist weapons, daggers
TWO_HANDED_WEAPONS = 0x0562     # two-handed axes, maces and swords, polearms, staves (in the off hand: Titan's Grip)
ITEM_CLASS_WEAPON = 2
SPELL_ATTR3_REQUIRES_MAIN_HAND_WEAPON = 0x400
SPELL_ATTR3_DEATH_PERSISTENT = 0x100000
# The client starts (and keeps) auto-attacking on a melee ability with this (Sinister Strike has it); without it,
# using one turned auto-attack off.
SPELL_ATTR1_INITIATE_COMBAT, SPELL_ATTR0_PASSIVE, DMG_CLASS_MELEE_ATTACK = 0x200, 0x40, 2
# Targets that are an enemy: one, around a point or the caster, a cone.
ENEMY_TARGETS = {6, 15, 16, 24, 53, 104}
# Melee abilities cast on the caster whose strikes hit the enemies around (spins and channels): Blade Dance, Fists of
# Fury, Spinning Crane Kick, Whirling Dragon Punch. They start auto-attack too.
STRIKES_AROUND = {90102, 90323, 90325, 90327}
EFFECT_SCHOOL_DAMAGE, EFFECT_APPLY_AURA, EFFECT_ENERGIZE = 2, 6, 30
EFFECT_WEAPON_PERCENT_DAMAGE, EFFECT_TRIGGER_SPELL, EFFECT_NORMALIZED_WEAPON_DMG = 31, 64, 121
EFFECT_CHARGE_DEST = 149
AURA_PERIODIC_TRIGGER_SPELL, AURA_MOD_DECREASE_SPEED, AURA_MOD_DODGE_PERCENT = 23, 33, 49
INTERRUPT_MOVEMENT = 0x1        # InterruptFlags: casting is stopped by moving
CHANNEL_INTERRUPT_MOVE = 0x8    # ChannelInterruptFlags: the channel is broken by moving
TARGET_UNIT_CASTER, TARGET_SRC_CASTER, TARGET_UNIT_SRC_AREA_ENEMY, TARGET_UNIT_CONE_ENEMY = 1, 22, 15, 104
TARGET_UNIT_TARGET_ENEMY = 6
EFFECT_ADD_COMBO_POINTS = 80
DURATION_1S, DURATION_2S, DURATION_3S = 36, 39, 27
RANGE_30 = 4
GLOBAL_COOLDOWN = 133           # StartRecoveryCategory of spells on the global cooldown
EFFECT_DISPEL_MECHANIC, EFFECT_LEAP_BACK = 108, 138
MECHANIC_SNARE = 11
SPELLFAMILY_HUNTER = 9
BLEND_ADD = 4                   # M2 blend mode: additive
DURATION_10S, RANGE_20 = 1, 3
AURA_STUN, AURA_MOD_DAMAGE_PERCENT_TAKEN = 12, 87
AURA_MOD_ATTACKER_MELEE_HIT_CHANCE, AURA_MOD_ATTACKER_RANGED_HIT_CHANCE = 184, 185
AURA_DUMMY, AURA_MOD_DAMAGE_PERCENT_DONE, AURA_MOD_MELEE_RANGED_HASTE = 4, 79, 192
CAST_INSTANT = 1
ATTR0_DO_NOT_DISPLAY, ATTR0_DO_NOT_LOG = 0x80, 0x100
EFFECT_DISPEL, EFFECT_INTERRUPT_CAST = 38, 68
DISPEL_MAGIC = 1
ALL_SCHOOLS = 0x7F
RADIUS_8, RADIUS_15, RADIUS_20 = 14, 18, 9
FIRE, SHADOW = 0x4, 0x20
EFFECT_CHARGE, EFFECT_PERSISTENT_AREA_AURA, EFFECT_DUMMY = 96, 27, 3
AURA_SCHOOL_ABSORB = 69
TARGET_DEST_CASTER, TARGET_UNIT_DEST_AREA_ENEMY, TARGET_UNIT_DEST_AREA_ALLY, TARGET_DEST_DEST = 18, 16, 31, 87
RANGE_15, DURATION_6S, DURATION_8S = 11, 32, 31
DURATION_20S, DURATION_12S = 18, 29
EFFECT_HEAL, EFFECT_PULL_TOWARDS_DEST = 10, 145
AURA_PERIODIC_DUMMY, RADIUS_12 = 226, 32
EFFECT_HEAL_PCT = 136
AURA_MOD_PARRY_PERCENT, AURA_MOD_RESISTANCE_PCT = 47, 101
ARMOR = 1                       # resistance MiscValue: armor (normal school)

# Icons: Interface\Icons\<name>. Ours come from icons/spells/<name>.png (in the client patch); the
# client already has the rest, found by name in SpellIcon.dbc.
ICONS = ['Ability_DemonHunter_ChaosStrike', 'Ability_DemonHunter_BladeDance', 'Ability_DemonHunter_FelRush',
         'Ability_DemonHunter_EyeBeam', 'INV_Weapon_Glave_01', 'Ability_DemonHunter_VengefulRetreat',
         'Ability_DemonHunter_ThrowGlaive', 'Spell_Fire_FelFireNova', 'Ability_DemonHunter_Blur',
         'Ability_DemonHunter_ConsumeMagic', 'Spell_Shadow_DemonForm',
         'Ability_DemonHunter_Metamorphosis', 'Ability_DemonHunter_Felblade', 'Ability_DemonHunter_Darkness',
         'Spell_Fire_Incinerate', 'INV_FelBarrage', 'Ability_DemonHunter_Shear', 'Ability_DemonHunter_SoulCleave',
         'Ability_DemonHunter_DemonSpikes', 'Ability_DemonHunter_FieryBrand', 'Ability_DemonHunter_Torment',
         'Spell_Shadow_SoulGem', 'Ability_DemonHunter_SpiritBomb', 'Ability_DemonHunter_SoulBarrier',
         'Ability_DemonHunter_SigilOfChains']
ICONS += [name for name in patch_talents.ICONS + patch_monk.ICONS + patch_player.ICONS + patch_runes.ICONS
          + patch_tier_sets.ICONS
          if name not in ICONS]
ICONS.append('Ability_Mount_SpectralTiger')         # the Swift Phantom Stalker's (the client's own)
ICONS.append('Ability_Mount_RedFrostWyrm_01')       # the Scorched Frostblood Vanquisher's (the client's own)
ICONS.append('Achievement_Boss_LordMarrowgar')     # the Wings of the Frozen Monstrosity's (the client's own)
ICONS.append('Spell_Emberforge_ElysianWings')      # the Wings of the Elysian's (icons/spells/, rendered from them)
# The Firepit's cosmetics (the client's own icons): the weapon glows, Ember Footprints, Flamewreath.
ICONS += ['Spell_Fire_FlameTounge', 'Spell_Frost_FrostBrand', 'Spell_Fire_SealOfFire', 'Spell_Fire_BurningSpeed',
          'Spell_Fire_SunKey']
ICONS += [name for name in ('Spell_Fire_Incinerate', 'Spell_Shaman_LavaFlow', 'Spell_Shadow_RainOfFire',
                            'Spell_Shadow_SummonInfernal', 'Spell_Fire_SelfDestruct',
                            'Spell_DeathKnight_EmpowerRuneBlade') if name not in ICONS]
ICONS.append('INV_Emberforge_ZerethOverseer')     # the Zereth Overseer's (icons/, the owner's own; its reins too)

# Our effect models and their SpellVisualEffectName ids. "shape" picks the builder in
# models/spell_effects.py: "weapon" (weapon_trail, for both weapons; the default) or "body"
# (body_trail, for the chest), from spells/<model>.png, or "beam" (beam, for the head slot),
# "burst" (ground_burst, for the world slot) or "zone" (ground_zone, lasting on the ground) from the
# spells/<texture>.png in "textures" (beam: flare, flow; burst: ring, flash, trail or None; zone: those
# its layers name) or "missile" (missile, a spell missile from a wow.export model in spells/<export>, with a trail
# from the spells/<texture>.png in "textures") or "model" (the same without a trail, for a kit's slot), or "recolor"
# (recolored: a Blizzard spell model of spells/<export> in other colors). "options" go to that builder (an "export"
# folder is under spells/); "scale" sizes the model in its SpellVisualEffectName row.
EFFECTS = {
    'DemonsBite': {'model': 'DH_DemonsBite_Trail', 'effect': 7100},
    'ChaosStrike': {'model': 'DH_ChaosStrike_Trail', 'effect': 7101},
    # Blade Dance: the gray smoke trail, tinted fel green, for the whole spin.
    'BladeDance': {'model': 'DH_BladeDance_Trail', 'effect': 7103,
                   'options': {'duration': 900, 'lifetime': 0.3, 'color': (0.55, 1.0, 0.3)}},
    # Fel Rush: behind the body for the length of the dash.
    'FelRush': {'model': 'DH_FelRush_Trail', 'effect': 7102, 'shape': 'body', 'options': {'lifetime': 0.5}},
    # Vengeful Retreat: the burst left where the Demon Hunter leaps from. The trail is Blade Dance's
    # gray smoke tinted red until retail's (weapontrail_deathknight_marrowrend) is here.
    'VengefulRetreatBurst': {'model': 'DH_VengefulRetreat_Burst', 'effect': 7105, 'shape': 'burst',
                             'textures': ('DH_VengefulRetreat_Shockwave', 'DH_VengefulRetreat_FlowerStar',
                                          'DH_BladeDance_Trail')},
    # Chaos Nova: the void eruption swirl (retail's cfx_demonhunter_chaosnova_impact) on the ground,
    # tinted fel green, fading as retail's, with a fel flare at its center.
    'ChaosNovaBurst': {'model': 'DH_ChaosNova_Burst', 'effect': 7106, 'shape': 'burst',
                       'textures': ('DH_ChaosNova_Eruption', 'DH_ChaosNova_Flare', None),
                       'options': {'size': 16.0, 'ring_tint': (0.45, 1.0, 0.25),
                                   'ring_blend': BLEND_ADD, 'flash_sheet': False, 'flash_tint': (0.6, 1.0, 0.4),
                                   'ring': {'scale': ([0, 134, 850], [6.0, 16.0, 17.0]),
                                            'fade': ([0, 34, 134, 367, 634, 834, 900],
                                                     [0, 0, 18149, 18149, 4658, 0, 0])}}},
    # Felblade: a fel slash trail on both weapons (retail's texture).
    'Felblade': {'model': 'DH_Felblade_Trail', 'effect': 7107},
    # Darkness: retail's (cfx_demonhunter_darkness_state, its dark purple ground at 90%) under two slow,
    # opposite turning layers of its shadow smoke (rounded off) instead of the smoke particles.
    'Darkness': {'model': 'DH_Darkness', 'effect': 7108, 'shape': 'zone',
                 'textures': ('DH_Darkness_Base', 'DH_Darkness_Smoke'),
                 'options': {'layers': (
                     {'texture': 0, 'size': 17.0, 'height': 0.1, 'tint': (0.055, 0.0, 0.078), 'alpha': 0.9},
                     {'texture': 1, 'size': 16.0, 'height': 0.3, 'alpha': 0.75, 'turn': 24.0, 'round': True},
                     {'texture': 1, 'size': 12.0, 'height': 0.6, 'alpha': 0.6, 'turn': -16.0, 'round': True})}},
    # Immolation Aura: the cast's fel shockwave and flash (retail's cfx_demonhunter_immolationaura_castbase
    # textures).
    'ImmolationAuraBurst': {'model': 'DH_ImmolationAura_Burst', 'effect': 7109, 'shape': 'burst',
                            'textures': ('DH_ImmolationAura_Shockwave', 'DH_ImmolationAura_Flash', None),
                            'options': {'size': 16.0, 'ring_tint': (1.0, 1.0, 1.0), 'ring_blend': BLEND_ADD,
                                        'flash_sheet': False,
                                        'ring': {'scale': ([0, 300, 600], [1.0, 16.0, 17.0]),
                                                 'fade': ([0, 200, 600, 900], [0x7FFF, 0x7FFF, 0, 0])}}},
    # Fel Barrage: retail's fel ball (fel_balllightning_creature) as the missile raining down, with Fel Rush's trail.
    'FelBarrageBall': {'model': 'DH_FelBarrage_Ball', 'effect': 7111, 'shape': 'missile',
                       'textures': ('DH_FelRush_Trail',),
                       'options': {'export': 'DH_FelBarrage_Ball', 'base': 'fel_balllightning_creature', 'size': 1.2,
                                   'trail_height': 0.3, 'lifetime': 0.4, 'turn': 1.0}},
    # Shear and Soul Cleave: retail's Shear swipe (gray, tinted fel green) on both weapons.
    'Shear': {'model': 'DH_Shear_Trail', 'effect': 7112, 'options': {'color': (0.55, 1.0, 0.3)}},
    # Demon Spikes: retail's spikes on the back and shoulders (cfx_demonhunter_demonspikes_statechest), for as
    # long as it lasts; a little smaller and pulled back off the body (made for retail's chest, they went through
    # the 3.3.5 models').
    'DemonSpikes': {'model': 'DH_DemonSpikes', 'effect': 7113, 'shape': 'model', 'textures': (),
                    'options': {'export': 'DH_DemonSpikes', 'base': 'cfx_demonhunter_demonspikes_statechest',
                                'max_texture': 512, 'scale': 0.8, 'offset': (-0.25, 0.0, 0.0)}},
    # Seraph Wings (the cloak's): wings of flowing light on the back, made by models/angel_wings.py (no textures of
    # ours: it draws its own).
    'SeraphWings': {'model': 'Seraph_Wings', 'effect': 8950, 'shape': 'wings', 'textures': ()},
    # Its violet and crimson wings (the cloaks 910041 and 910042): the same wings in other colors.
    'SeraphWingsViolet': {'model': 'Seraph_Wings_Violet', 'effect': 8951, 'shape': 'wings', 'textures': (),
                          'options': {'core': (1.0, 0.92, 1.0), 'edge': (0.66, 0.32, 1.0)}},
    'SeraphWingsCrimson': {'model': 'Seraph_Wings_Crimson', 'effect': 8952, 'shape': 'wings', 'textures': (),
                           'options': {'core': (1.0, 0.92, 0.82), 'edge': (1.0, 0.18, 0.10)}},
    # The Blazing Champion's Wings (the Firepit's wave 105): the wings ablaze (angel_wings.py's BLAZE: bigger, faster,
    # embers rising), a white-gold heart, an orange-red glow.
    'BlazingWings': {'model': 'Blazing_Champion_Wings', 'effect': 8953, 'shape': 'wings', 'textures': (),
                     'options': {'core': (1.0, 0.93, 0.6), 'edge': (1.0, 0.32, 0.04), 'blaze': True}},
    # Ember Footprints (the Firepit's): a low ribbon of glowing embers left behind the feet as the Hero walks (the
    # base slot: the model's own frame, Z up, so the ribbon stands 0.35 yards tall, lifted 0.2 off the ground; it lives
    # 1.2 seconds).
    'EmberFootprints': {'model': 'FP_EmberFootprints', 'effect': 8954, 'shape': 'ribbon',
                        'textures': ('FP_Cosmetics/EmberFootprints_Trail',),
                        'options': {'above': 0.35, 'below': 0.0, 'turn': (0.0, 0.0, 0.0, 1.0), 'lifetime': 1.2,
                                    'edges_per_second': 20.0, 'position': (0.0, 0.0, 0.2)}},
    # Flamewreath (the Firepit's deathless run): a halo of fire over the head (the head slot): a thin golden ring
    # lying flat, turning, and small flames standing up all around it (the runes' fire flipbooks, RUNE_VFX: soft
    # wisps flickering, thin tongues licking up through them), circling with it.
    'Flamewreath': {'model': 'FP_Flamewreath', 'effect': 8955, 'shape': 'mist',
                    'textures': ('FP_Cosmetics/Flamewreath_Ring', 'RUNE_VFX/fire_wisps_2x2',
                                 'RUNE_VFX/fire_tongues_4x4'),
                    'options': {'layers': (
                        {'texture': 0, 'flat': True, 'spots': ((0.0, 0.0, 0.4, 0.6, 0.0),),
                         'tint': (1.0, 0.78, 0.36), 'alpha': 0.95, 'turn': 8.0, 'pulse': 2.2},
                        {'texture': 1, 'sheet': (2, 2), 'flip': 0.32, 'tint': (1.0, 0.42, 0.12), 'alpha': 0.8,
                         'turn': 6.0, 'pulse': 0, 'cards': tuple((0.235, 0.46, 0.2) for _ in range(9))},
                        {'texture': 2, 'sheet': (4, 4), 'flip': 0.9, 'tint': (1.0, 0.72, 0.32), 'alpha': 0.9,
                         'turn': 6.0, 'pulse': 0, 'cards': tuple((0.235, 0.47, 0.16) for _ in range(9))})}},
    # The Firepit legends' wings (its hardest achievements): angel_wings.py's PROFILES, each its own shape and motion.
    # Phoenix Wings: seven swept feathers of flame a side, comets of fire racing out, a white-gold heart, a gold edge.
    'PhoenixWings': {'model': 'Phoenix_Wings', 'effect': 8956, 'shape': 'wings', 'textures': (),
                     'options': {'core': (1.0, 0.96, 0.72), 'edge': (1.0, 0.58, 0.08), 'profile': 'phoenix'}},
    # Molten Wings: heavy, slow slabs of molten rock, a white-hot heart, a deep orange glow, slag dripping.
    'MoltenWings': {'model': 'Molten_Wings', 'effect': 8957, 'shape': 'wings', 'textures': (),
                    'options': {'core': (1.0, 0.86, 0.55), 'edge': (0.85, 0.22, 0.02), 'profile': 'molten'}},
    # Ashen Wings: ragged plumes of drifting smoke, pale ash at the heart, smouldering ember at the edge.
    'AshenWings': {'model': 'Ashen_Wings', 'effect': 8958, 'shape': 'wings', 'textures': (),
                   'options': {'core': (0.82, 0.80, 0.78), 'edge': (0.75, 0.24, 0.08), 'profile': 'ashen'}},
    # Wings of the Inferno: the greatest; eight towering tongues of hellfire a side, light rays turning behind, a
    # storm of embers; a white-gold heart, a blood-red glow.
    'InfernoWings': {'model': 'Inferno_Wings', 'effect': 8959, 'shape': 'wings', 'textures': (),
                     'options': {'core': (1.0, 0.90, 0.55), 'edge': (0.95, 0.10, 0.02), 'profile': 'inferno'}},
    # Wings of the Frozen Monstrosity (the Firepit's Lord Marrowgar, wave 120): no wings at all; five frozen spines of
    # bone a side (angel_wings.py's 'frozen': jointed vertebrae, hooked tips, rime), a frost-white heart, a cold blue
    # glow, frost motes falling.
    'FrozenMonstrosityWings': {'model': 'Frozen_Monstrosity_Wings', 'effect': 8961, 'shape': 'wings', 'textures': (),
                               'options': {'core': (0.92, 0.96, 1.0), 'edge': (0.30, 0.62, 1.0),
                                           'profile': 'frozen'}},
    # Wings of the Elysian: a seraph's six wings of radiant light (angel_wings.py's 'elysian': three tiers a side,
    # blades of light with chevron barbs, a runic halo turning behind the head), a white heart, a gold glow.
    'ElysianWings': {'model': 'Elysian_Wings', 'effect': 8962, 'shape': 'wings', 'textures': (),
                     'options': {'core': (1.0, 0.98, 0.92), 'edge': (1.0, 0.68, 0.14), 'profile': 'elysian'}},
    # Cinderstorm (Wildfire Run): a whirlwind of fire about the body (the base slot, Z up): flame wisps circling at
    # three heights one way, thin tongues the other, sparks climbing through them.
    'Cinderstorm': {'model': 'FP_Cinderstorm', 'effect': 8960, 'shape': 'mist',
                    'textures': ('RUNE_VFX/fire_wisps_2x2', 'RUNE_VFX/fire_tongues_4x4', 'RUNE_VFX/sun_star'),
                    'options': {'layers': (
                        {'texture': 0, 'sheet': (2, 2), 'flip': 0.36, 'tint': (1.0, 0.45, 0.12), 'alpha': 0.7,
                         'turn': 2.4, 'pulse': 1.2,
                         'cards': tuple((0.85, z, 0.42) for z in (0.3, 0.9, 1.5) for _ in range(4))},
                        {'texture': 1, 'sheet': (4, 4), 'flip': 0.8, 'tint': (1.0, 0.68, 0.28), 'alpha': 0.75,
                         'turn': -3.2, 'pulse': 0, 'cards': tuple((0.7, 0.35, 0.36) for _ in range(6))},
                        {'texture': 2, 'tint': (1.0, 0.8, 0.4), 'alpha': 0.9, 'turn': 1.8, 'pulse': 1.6,
                         'rise': (1.8, 1.6), 'cards': tuple((0.6 + 0.08 * (i % 3), 0.1, 0.09) for i in range(10))},
                    )}},
    # Fiery Brand: retail's Illidari sigil flashing over the target's head for a second
    # (cfx_demonhunter_fierybrand_impactplayername), centered, a little smaller, seen from both sides.
    'FieryBrand': {'model': 'DH_FieryBrand', 'effect': 7114, 'shape': 'model', 'textures': (),
                   'options': {'export': 'DH_FieryBrand', 'base': 'cfx_demonhunter_fierybrand_impactplayername',
                               'scale': 0.6, 'center': True, 'offset': (0.0, 0.0, 0.9), 'duration': 1033,
                               'fade': 1033, 'two_sided': True}},
    # Sigil of Chains: retail's sigil (cfx_demonhunter_sigilofchains_castworld's art) glowing gold on the ground
    # while it arms: the sigil turning slowly, its ring at the 8-yard edge, its glyph turning the other way.
    'SigilOfChains': {'model': 'DH_SigilOfChains', 'effect': 7115, 'shape': 'zone',
                      'textures': ('DH_SigilOfChains_Sigil', 'DH_SigilOfChains_Ring', 'DH_SigilOfChains_Glyph'),
                      'options': {'layers': (
                          {'texture': 0, 'size': 16.0, 'height': 0.1, 'turn': 20.0, 'blend': BLEND_ADD},
                          {'texture': 1, 'size': 16.5, 'height': 0.15, 'tint': (1.0, 0.85, 0.3), 'alpha': 0.8,
                           'blend': BLEND_ADD},
                          {'texture': 2, 'size': 6.0, 'height': 0.2, 'turn': -6.0, 'blend': BLEND_ADD})}},
    # Spell Sigil (the Spellblade's Sigil of Chains): the same sigil in arcane blue and violet (its art made gray,
    # DH_SpellSigil_*, so the tints are its colors), the glyph a deep violet.
    'SpellSigil': {'model': 'DH_SpellSigil', 'effect': 8906, 'shape': 'zone',
                   'textures': ('DH_SpellSigil_Sigil', 'DH_SpellSigil_Ring', 'DH_SpellSigil_Glyph'),
                   'options': {'layers': (
                       {'texture': 0, 'size': 16.0, 'height': 0.1, 'turn': 20.0, 'tint': (0.45, 0.55, 1.0),
                        'blend': BLEND_ADD},
                       {'texture': 1, 'size': 16.5, 'height': 0.15, 'tint': (0.75, 0.4, 1.0), 'alpha': 0.85,
                        'blend': BLEND_ADD},
                       {'texture': 2, 'size': 6.0, 'height': 0.2, 'turn': -6.0, 'tint': (0.65, 0.3, 1.0),
                        'blend': BLEND_ADD})}},
    # Eye Beam: from the face, as long as the channel and its 20-yard reach.
    'EyeBeam': {'model': 'DH_EyeBeam', 'effect': 7104, 'shape': 'beam',
                'textures': ('DH_EyeBeam_Beam', 'DH_EyeBeam_Fel')},
}

# Sounds: SoundEntries ids, a Blizzard entry copied (volume, distances), and the files (sounds/,
# without .wav); the game plays one of them at random each time.
SOUNDS = {
    'BladeDance': {'id': 18100, 'copy': 5674, 'files': [f'spell_dh_bladedance_cast_0{n}' for n in range(1, 5)]},
    'ChaosStrike': {'id': 18101, 'copy': 3091, 'files': [f'spell_dh_chaos_strike_cast_0{n}' for n in range(1, 6)]},
    'FelRush': {'id': 18102, 'copy': 5674, 'files': [f'spell_dh_felrush_cast_0{n}' for n in range(1, 4)]},
    'DemonsBite': {'id': 18103, 'copy': 3091, 'files': [f'spell_dh_demonbite_cast_0{n}' for n in range(1, 6)]},
    'EyeBeamCast': {'id': 18104, 'copy': 5674, 'files': [f'spell_dh_player_eyebeam_cast_0{n}' for n in range(1, 5)]},
    'ThrowGlaiveImpact': {'id': 18107, 'copy': 5530,
                          'files': [f'spell_dh_throwglaives_impact_0{n}' for n in range(1, 6)]},
    'ThrowGlaiveCast': {'id': 18108, 'copy': 5530,
                        'files': [f'spell_dh_throw_glaives_cast_0{n}' for n in range(1, 5)]},
    'VengefulRetreat': {'id': 18109, 'copy': 5674,
                        'files': [f'spell_dh_vengefullretreat_cast_0{n}' for n in range(1, 4)]},
    'EyeBeamChannel': {'id': 18106, 'copy': 5674,
                       'files': [f'spell_dh_player_eyebeam_1shot_0{n}' for n in range(1, 4)]},
    'Metamorphosis': {'id': 18110, 'copy': 5674,
                      'files': [f'spell_dh_metamorph_jumpland_0{n}' for n in range(1, 5)]},
    'FelBarrage': {'id': 18111, 'copy': 5674, 'files': [f'spell_dh_fel_barrage_comp_cast_0{n}' for n in (5, 6)]},
    'Shear': {'id': 18112, 'copy': 3091, 'files': [f'spell_dh_shear_cast_0{n}' for n in range(1, 8)]},
    'SoulCleave': {'id': 18113, 'copy': 3091, 'files': [f'spell_dh_soul_cleave_cast_0{n}' for n in range(1, 7)]},
    'FieryBrand': {'id': 18114, 'copy': 5674, 'files': [f'spell_dh_firebrand_cast_0{n}' for n in (5, 6)]},
    'EyeBeamEnd': {'id': 18105, 'copy': 5674, 'files': [f'spell_dh_player_eyebeam_end_0{n}' for n in range(1, 5)]},
}

# Blizzard effect models (SpellVisualEffectName ids) used below.
CONSUME_MAGIC_IMPACT = 3196     # Spells\\Consume_Magic_Impact: the Burning Crusade original, unused by any spell
MANGLE_IMPACT_DEMON = 4697      # Spells\\Mangle_Impact_Demon: a demon's bite
FEL_PRECAST_HAND = 3169         # Spells\\Fel_Fire_Precast_Hand: fel flames on the hands
FEL_FIRE_IMPACT = 3221          # Spells\\Fel_Fire_ImpactDD_High_Chest: a big fel fire hit
FEL_FLAMESHOCK_IMPACT = 3111    # Spells\\Fel_FlameShock_Impact_Chest: a small fel fire hit
FEL_FIREBLAST_IMPACT = 3227     # Spells\\Fel_FireBlast_Impact_Chest
FEL_HELLFIRE_BASE = 3312        # Spells\\Fel_Hellfire_Impact_Caster_Base: fel flames at the feet
XPLOSION_FEL_IMPACT = 4714      # spells\\Xplosion_Fel_Impact: a fel explosion
FEL_RAIN_OF_FIRE_IMPACT = 3215  # Spells\\Fel_RainOfFire_Impact_Base: fel fire bursting from the ground
FEL_IMMOLATE_STATE = 3231       # Spells\\Fel_Immolate_State_Base: fel flames rising around the body
SOULSHATTER_IMPACT = 3123       # spells\\soulshatter_impact: souls bursting from the body
SHADOW_NOVA_8_YARDS = 5358      # spells\\shadow_nova_area, 8 yards: a purple shadow nova on the ground
SHADOW_IMPACT_BASE = 150        # Spells\\Shadow_ImpactDD_Med_Base: a purple shadow hit at the feet
SHADOW_SHIELD_STATE = 3120      # spells\\shadowshield_state_base: a shadow shield around the body

# Visuals: the Blizzard visual copied, the new visual's id, and per kit (precast, cast or impact)
# the new kit's id and what goes in its slots, a copy of the copied visual's kit (or of BLANK_KIT
# if it has none). A slot's effect is a Blizzard effect id (0: none) or one of EFFECTS; "anim" sets the kit's
# animation (NO_ANIM: none), "sound" its sound (one of SOUNDS, or None: silent), "procs": False drops the copied kit's
# character effects (its tints and ground decals). "clear" drops kits; "set" sets visual columns (a missile model: one
# of EFFECTS).
VISUALS = {
    'DemonsBite': {'copy': 253, 'id': 16700, 'kits': {
        'cast': (15600, {WEAPONS: 'DemonsBite', 'anim': ANIM_GLAIVE_STRIKE, 'sound': 'DemonsBite'}),
        'impact': (15604, {KIT_CHEST: MANGLE_IMPACT_DEMON, 'sound': None})}},
    'ChaosStrike': {'copy': 253, 'id': 16701, 'kits': {
        'cast': (15601, {WEAPONS: 'ChaosStrike', HANDS: FEL_PRECAST_HAND, 'anim': ANIM_GLAIVE_BIG_STRIKE,
                         'sound': 'ChaosStrike'}),
        'impact': (15605, {KIT_CHEST: FEL_FIRE_IMPACT, 'sound': None})}},
    # Blade Dance is a Whirlwind; it only targets the Demon Hunter (the dodge), so no impact: its
    # strikes (90107, 90108) bring their own.
    'BladeDance': {'copy': 223, 'id': 16703, 'clear': ('impact',), 'kits': {
        'cast': (15603, {WEAPONS: 'BladeDance', KIT_BASE: FEL_HELLFIRE_BASE, 'anim': ANIM_BLADE_DANCE,
                         'sound': 'BladeDance'})}},
    # The strikes of Blade Dance (and Vengeful Retreat's and Fel Rush's hits) are melee spells cast on their own:
    # without an animation of their own the client stabs with the weapon each time, over Blade Dance. Their cast
    # kit says no animation (Sinister Strike's swing is gone with its kit; the blank kit's effect and sound too).
    'BladeDanceStrike': {'copy': 253, 'id': 16704, 'clear': ('cast',), 'kits': {
        'cast': (15620, {KIT_CHEST: 0, 'anim': NO_ANIM, 'sound': None}),
        'impact': (15606, {KIT_CHEST: FEL_FLAMESHOCK_IMPACT, 'sound': None})}},
    'BladeDanceFinalStrike': {'copy': 253, 'id': 16705, 'clear': ('cast',), 'kits': {
        'cast': (15621, {KIT_CHEST: 0, 'anim': NO_ANIM, 'sound': None}),
        'impact': (15607, {KIT_CHEST: FEL_FIRE_IMPACT, 'sound': None})}},
    # Fel Rush was a Blink: fel hands instead of shadow ones, the trail behind the body, and the retail
    # dash pose. The warlock teleport flame stays where the dash starts.
    'FelRush': {'copy': 10694, 'id': 16702, 'clear': ('precast',), 'kits': {
        'cast': (15602, {KIT_CHEST: 'FelRush', HANDS: FEL_PRECAST_HAND, 'anim': ANIM_FEL_RUSH, 'sound': 'FelRush'})}},
    # Eye Beam is a Fel Breath; its channel is an aura on the Demon Hunter, kept for the channel
    # ("state"): the beam from the face, on the head (characters have no breath attachment; the
    # mage's Dragon's Breath does the same), instead of the breath's flames, and the channel sound
    # (cut to the 2 sec channel), over the cast sound. Its end ("statedone") plays the end sound.
    'EyeBeam': {'copy': 8536, 'id': 16707, 'kits': {
        'cast': (15609, {KIT_BREATH: 0, 'sound': 'EyeBeamCast'}),
        'state': (15611, {KIT_HEAD: 'EyeBeam', 'sound': 'EyeBeamChannel'}),
        'statedone': (15610, {KIT_CHEST: 0, 'sound': 'EyeBeamEnd'})}},
    # Throw Glaive is Heroic Throw's visual: the same throw animations as the night elf glaive throw,
    # but no missile model of its own, so the client throws (and spins) the caster's main-hand
    # weapon. Its sound on the throw, the impact sound (instead of Heroic Throw's) on each enemy.
    'ThrowGlaive': {'copy': 13222, 'id': 16708, 'kits': {
        'cast': (15613, {'anim': ANIM_GLAIVE_THROW, 'sound': 'ThrowGlaiveCast'}),
        'impact': (15612, {'sound': 'ThrowGlaiveImpact'})}},
    # Vengeful Retreat is Disengage (its leap animation is the precast kit); the cast kit, new,
    # carries the sound, Fel Rush's smoke trail behind the body for the leap, and the burst on the
    # ground where it starts.
    'VengefulRetreat': {'copy': 12305, 'id': 16709, 'kits': {
        'cast': (15614, {KIT_CHEST: 'FelRush', KIT_WORLD: 'VengefulRetreatBurst', 'anim': ANIM_BACK_FLIP,
                         'sound': 'VengefulRetreat'})}},
    # Chaos Nova is the Burning Crusade demons' (fel hands, the fel fire nova, fel fire on the
    # stunned), with our fel eruption left on the ground.
    'ChaosNova': {'copy': 8451, 'id': 16710, 'kits': {
        'cast': (15615, {KIT_WORLD: 'ChaosNovaBurst'})}},
    # Blur is Evasion with fel hands.
    'Blur': {'copy': 72, 'id': 16711, 'kits': {
        'cast': (15616, {HANDS: FEL_PRECAST_HAND})}},
    # Consume Magic is Counterspell with fel hands, and the original Consume Magic impact.
    'ConsumeMagic': {'copy': 239, 'id': 16712, 'kits': {
        'cast': (15617, {HANDS: FEL_PRECAST_HAND}),
        'impact': (15618, {KIT_CHEST: CONSUME_MAGIC_IMPACT})}},
    # Metamorphosis is the warlock's: its transformation burst (no shadow hands: it is instant), with
    # the Demon Hunter's landing roar instead of its sound.
    'Metamorphosis': {'copy': 12118, 'id': 16713, 'clear': ('precast',), 'kits': {
        'impact': (15619, {'sound': 'Metamorphosis'})}},
    # Felblade is Intercept's charge (its sound, the dust where it lands), with Fel Rush's trail behind the body,
    # the fel slash trail on the weapons and a big fel fire hit.
    'Felblade': {'copy': 29, 'id': 16714, 'kits': {
        'cast': (15623, {KIT_CHEST: 'FelRush', WEAPONS: 'Felblade', HANDS: FEL_PRECAST_HAND}),
        'impact': (15624, {KIT_CHEST: FEL_FIRE_IMPACT, 'sound': None})}},
    # Darkness is Death and Decay's shadow hands and its persistent area, the runes on the ground now the darkness;
    # none of the rest of Death and Decay (its ground decal, the tint on those in it, its area sound).
    'Darkness': {'copy': 9735, 'id': 16715, 'clear': ('precast', 'state', 'area'), 'kits': {
        'persistent': (15625, {KIT_WORLD: 'Darkness', 'procs': False})}},
    # Immolation Aura is the Metamorphosis warlock's: fel hands and the fel shockwave on the cast; while it lasts
    # (instead of its embers) the Demon Hunter burns: fel flames rising around the body (the Burning Crusade
    # demons' Fel Flames) and fel fire on the hands. Each pulse's hit is a small fel fire one.
    'ImmolationAura': {'copy': 12038, 'id': 16716, 'kits': {
        'cast': (15626, {HANDS: FEL_PRECAST_HAND, KIT_WORLD: 'ImmolationAuraBurst'}),
        'state': (15627, {KIT_HEAD: 0, KIT_CHEST: 0, KIT_BASE: FEL_IMMOLATE_STATE, HANDS: FEL_PRECAST_HAND})}},
    'ImmolationAuraPulse': {'copy': 11111, 'id': 16717, 'kits': {
        'impact': (15628, {KIT_BASE: 0, KIT_CHEST: FEL_FLAMESHOCK_IMPACT})}},
    # Fel Barrage: fel fire on the hands while it lasts, and one of its two sounds on the cast. Each pulse (no
    # animation: a triggered spell's own would stab with the weapon) rains fel balls down on the ground around the
    # Demon Hunter: Frozen Orb's visual (a missile from above the caster to a spot on the ground, its hit shown
    # there), with our ball dropping straight from 10 yards up (not the orb's drifting flight; silent: a dozen at
    # once) and a fel fire burst where it lands (not the orb's frost).
    'FelBarrage': {'copy': 12038, 'id': 16718, 'kits': {
        'cast': (15629, {HANDS: FEL_PRECAST_HAND, 'sound': 'FelBarrage'}),
        'state': (15630, {KIT_HEAD: 0, KIT_CHEST: 0, KIT_BASE: 0, HANDS: FEL_PRECAST_HAND})}},
    'FelBarragePulse': {'copy': 253, 'id': 16719, 'clear': ('cast', 'impact'), 'kits': {
        'cast': (15631, {KIT_CHEST: 0, 'anim': NO_ANIM, 'sound': None})}},
    'FelBarrageBolt': {'copy': 15082, 'id': 16720,
                       'clear': ('precast', 'cast', 'impact', 'state', 'statedone', 'area'),
                       'set': {VISUAL_MISSILE_MODEL: 'FelBarrageBall', VISUAL_MISSILE_SOUND: 0,
                               VISUAL_MISSILE_MOTION: 0, VISUAL_MISSILE_CAST_OFFSET + 2: 10.0}, 'kits': {
        'cast': (15632, {KIT_CHEST: 0, 'anim': NO_ANIM, 'sound': None}),
        'impactarea': (15633, {KIT_WORLD: FEL_RAIN_OF_FIRE_IMPACT, 'sound': None})}},
    # Shear and Soul Cleave are Sinister Strike's visual with the Shear swipe, the glaive strikes (Soul Cleave the
    # big one) and their own sounds. Soul Cleave's healing from Soul Fragments bursts souls from the Demon Hunter.
    'Shear': {'copy': 253, 'id': 16721, 'kits': {
        'cast': (15634, {WEAPONS: 'Shear', 'anim': ANIM_GLAIVE_STRIKE, 'sound': 'Shear'}),
        'impact': (15635, {KIT_CHEST: FEL_FLAMESHOCK_IMPACT, 'sound': None})}},
    'SoulCleave': {'copy': 253, 'id': 16722, 'kits': {
        'cast': (15636, {WEAPONS: 'Shear', HANDS: FEL_PRECAST_HAND, 'anim': ANIM_GLAIVE_BIG_STRIKE,
                         'sound': 'SoulCleave'}),
        'impact': (15637, {KIT_CHEST: FEL_FIRE_IMPACT, 'sound': None})}},
    'SoulCleaveHeal': {'copy': 253, 'id': 16723, 'clear': ('cast',), 'kits': {
        'cast': (15638, {KIT_CHEST: 0, 'anim': NO_ANIM, 'sound': None}),
        'impact': (15639, {KIT_CHEST: SOULSHATTER_IMPACT, 'sound': None})}},
    # Demon Spikes is Evasion's (its cast, without the magic hands), the spikes on the back while it lasts.
    'DemonSpikes': {'copy': 72, 'id': 16724, 'clear': ('precast', 'impact'), 'kits': {
        'cast': (15640, {HANDS: 0}),
        'state': (15641, {KIT_CHEST: 'DemonSpikes', 'sound': None, 'procs': False})}},  # not Evasion's fade
    # Seraph Wings: no cast, no sound, the wings on the back for as long as the cloak is worn.
    'SeraphWings': {'copy': 72, 'id': 17150, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16100, {KIT_CHEST: 'SeraphWings', 'sound': None, 'procs': False})}},
    'SeraphWingsViolet': {'copy': 72, 'id': 17151, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16101, {KIT_CHEST: 'SeraphWingsViolet', 'sound': None, 'procs': False})}},
    'SeraphWingsCrimson': {'copy': 72, 'id': 17152, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16102, {KIT_CHEST: 'SeraphWingsCrimson', 'sound': None, 'procs': False})}},
    'BlazingWings': {'copy': 72, 'id': 17153, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16103, {KIT_CHEST: 'BlazingWings', 'sound': None, 'procs': False})}},
    'EmberFootprints': {'copy': 72, 'id': 17154, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16104, {KIT_BASE: 'EmberFootprints', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'Flamewreath': {'copy': 72, 'id': 17155, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16105, {KIT_HEAD: 'Flamewreath', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'PhoenixWings': {'copy': 72, 'id': 17156, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16106, {KIT_CHEST: 'PhoenixWings', 'sound': None, 'procs': False})}},
    'MoltenWings': {'copy': 72, 'id': 17157, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16107, {KIT_CHEST: 'MoltenWings', 'sound': None, 'procs': False})}},
    'AshenWings': {'copy': 72, 'id': 17158, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16108, {KIT_CHEST: 'AshenWings', 'sound': None, 'procs': False})}},
    'InfernoWings': {'copy': 72, 'id': 17159, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16109, {KIT_CHEST: 'InfernoWings', 'sound': None, 'procs': False})}},
    'Cinderstorm': {'copy': 72, 'id': 17160, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16110, {KIT_BASE: 'Cinderstorm', KIT_CHEST: 0, 'sound': None, 'procs': False})}},
    'FrozenMonstrosityWings': {'copy': 72, 'id': 17161, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16111, {KIT_CHEST: 'FrozenMonstrosityWings', 'sound': None, 'procs': False})}},
    'ElysianWings': {'copy': 72, 'id': 17173, 'clear': ('precast', 'cast', 'impact'), 'kits': {
        'state': (16123, {KIT_CHEST: 'ElysianWings', 'sound': None, 'procs': False})}},
    # Spirit Bomb is purple: the fragments burst from the Demon Hunter and a shadow nova spreads over the 8 yards;
    # each enemy it hits takes a shadow hit at its feet.
    'SpiritBomb': {'copy': 253, 'id': 16726, 'clear': ('impact',), 'kits': {
        'cast': (15644, {KIT_CHEST: SOULSHATTER_IMPACT, KIT_BASE: SHADOW_NOVA_8_YARDS, 'anim': ANIM_GLAIVE_BIG_STRIKE,
                         'sound': None})}},
    'SpiritBombBlast': {'copy': 253, 'id': 16727, 'clear': ('cast',), 'kits': {
        'cast': (15645, {KIT_CHEST: 0, 'anim': NO_ANIM, 'sound': None}),
        'impact': (15646, {KIT_BASE: SHADOW_IMPACT_BASE, KIT_CHEST: 0, 'sound': None})}},
    # Soul Barrier: the fragments burst from the Demon Hunter, then a shadow shield around them while it lasts.
    'SoulBarrier': {'copy': 12038, 'id': 16728, 'kits': {
        'cast': (15647, {HANDS: 0, KIT_CHEST: SOULSHATTER_IMPACT}),
        'state': (15648, {KIT_HEAD: 0, KIT_CHEST: 0, KIT_BASE: SHADOW_SHIELD_STATE})}},
    # Sigil of Chains is Death and Decay's ground targeting and persistent area, the sigil on the ground (as
    # Darkness: none of Death and Decay's own look).
    'SigilOfChains': {'copy': 9735, 'id': 16729, 'clear': ('precast', 'state', 'area'), 'kits': {
        'persistent': (15649, {KIT_WORLD: 'SigilOfChains', 'procs': False})}},
    'SpellSigil': {'copy': 9735, 'id': 17065, 'clear': ('precast', 'state', 'area'), 'kits': {
        'persistent': (16015, {KIT_WORLD: 'SpellSigil', 'procs': False})}},
    # Fiery Brand is Fire Blast's (fire on the hands, a fire hit), with its own sound and the brand over the
    # target's head.
    'FieryBrand': {'copy': 143, 'id': 16725, 'kits': {
        'cast': (15642, {'sound': 'FieryBrand'}),
        'impact': (15643, {KIT_HEAD: 'FieryBrand'})}},
    'FelRushHit': {'copy': 253, 'id': 16706, 'clear': ('cast',), 'kits': {
        'cast': (15622, {KIT_CHEST: 0, 'anim': NO_ANIM, 'sound': None}),
        'impact': (15608, {KIT_CHEST: FEL_FIREBLAST_IMPACT, 'sound': None})}},
}

# Spells: id, the Blizzard spell copied, name, tooltip text, aura text, icon, then column changes.
# "two_weapons": needs a melee weapon in each hand, one- or two-handed (two two-handers with Titan's Grip); the main
# hand checked here, the off hand by the server's spell_titan_dh_dual_weapons, src/demon_hunter.cpp.
# The ones that move, defend or taunt (Fel Rush, Vengeful Retreat, Blur, Darkness, Demon Spikes, Torment...) and
# Immolation Aura need no weapon.
# Effects not listed keep the copied spell's; "clear" empties effects (numbers 1-3); "unset" clears
# bits of the copied spell's flag columns.
SPELLS = [
    {
        'id': 90100, 'copy': 1752, 'name': "Demon's Bite", 'icon': 'INV_Weapon_Glave_01',
        'visual': 'DemonsBite', 'two_weapons': True,
        'description': 'Quickly attack for your weapon damage plus $s1 Physical damage. '
                       'Generates 20 to 30 Rage.',
        'set': {'Category': 0, 'AttributesEx': 0, 'PowerType': RAGE, 'ManaCost': 0,
                'StartRecoveryTime': 1500, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 80},
        'effects': {
            1: {'Effect': EFFECT_NORMALIZED_WEAPON_DMG, 'BasePoints': 4, 'DieSides': 1, 'RealPointsPerLevel': 1.0},
            2: {'Effect': EFFECT_ENERGIZE, 'BasePoints': 199, 'DieSides': 101, 'MiscValue': RAGE,
                'TargetA': TARGET_UNIT_CASTER, 'TargetB': 0},
        },
    },
    {
        'id': 90101, 'copy': 1752, 'name': 'Chaos Strike', 'icon': 'Ability_DemonHunter_ChaosStrike',
        'visual': 'ChaosStrike', 'two_weapons': True,
        'description': 'Slice your target for $s1% weapon damage as Shadow.',
        'set': {'Category': 0, 'AttributesEx': 0, 'PowerType': RAGE, 'ManaCost': 400,
                'StartRecoveryTime': 1500, 'BaseLevel': 1, 'SpellLevel': 1, 'SchoolMask': SHADOW},
        'clear': [2],
        'effects': {1: {'Effect': EFFECT_WEAPON_PERCENT_DAMAGE, 'BasePoints': 199, 'DieSides': 1}},
    },
    {
        # The strikes are 90107 (three) and 90108 (the last), cast on a timer by the server's
        # spell_titan_dh_blade_dance; their attack power share is in spell_bonus_data.
        'id': 90102, 'copy': 1680, 'name': 'Blade Dance', 'icon': 'Ability_DemonHunter_BladeDance',
        'two_weapons': True, 'visual': 'BladeDance',
        'description': 'Strike all enemies within 8 yards three times for 24.75% of your attack power as '
                       'Physical damage, then once more for 74.2%, and evade every attack for $d.',
        'tooltip': 'Evading all attacks.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 10000, 'PowerType': RAGE,
                'ManaCost': 350, 'MaxAffectedTargets': 0, 'DurationIndex': DURATION_1S, 'BaseLevel': 10,
                'SpellLevel': 10},
        'clear': [1, 2],
        # Every attack misses (100% more chance to miss it) rather than being dodged: a dodge plays the Dodge
        # animation, which cut the spin short every time an enemy swung.
        'effects': {
            1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_ATTACKER_MELEE_HIT_CHANCE, 'BasePoints': -101,
                'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER},
            2: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_ATTACKER_RANGED_HIT_CHANCE, 'BasePoints': -101,
                'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER},
        },
    },
    {
        'id': 90103, 'copy': 1953, 'name': 'Fel Rush', 'icon': 'Ability_DemonHunter_FelRush',
        'visual': 'FelRush',
        'description': 'Rush forward 17 yards in a burst of fel energy, dealing $90104s1 Shadow damage to '
                       'enemies in your path.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 10000, 'ManaCostPercentage': 0,
                'SchoolMask': SHADOW, 'BaseLevel': 1, 'SpellLevel': 1},
        'clear': [2, 3],
        # Blink's leap is now a charge: the Demon Hunter dashes along the ground to the point Blink
        # would land on; 90104 hits the enemies in the way (spell_titan_dh_fel_rush_damage).
        'effects': {
            1: {'Effect': EFFECT_CHARGE_DEST, 'RadiusIndex': RADIUS_15},
            2: {'Effect': EFFECT_TRIGGER_SPELL, 'TargetA': TARGET_UNIT_CASTER, 'TriggerSpell': 90104},
        },
    },
    {
        'id': 90104, 'copy': 5857, 'name': 'Fel Rush', 'icon': 'Ability_DemonHunter_FelRush',
        'description': '',
        'visual': 'FelRushHit',
        'set': {'SchoolMask': SHADOW, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 80},
        'effects': {1: {'BasePoints': 9, 'DieSides': 1, 'RealPointsPerLevel': 2.5, 'TargetA': TARGET_SRC_CASTER,
                        'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_15,
                        'BonusMultiplier': 0.0}},
    },
    {
        'id': 90105, 'copy': 1949, 'name': 'Eye Beam', 'icon': 'Ability_DemonHunter_EyeBeam',
        'two_weapons': True, 'visual': 'EyeBeam',
        'description': 'Blast all enemies in a line in front of you with fel energy for $d, dealing $90106s1 '
                       'Shadow damage every $t1 sec. You can move while channeling, at 5% speed.',
        'tooltip': 'Channeling Eye Beam. Movement speed slowed by 95%.',
        # Hellfire's channel, but cast and kept while moving (turning was already allowed), with the
        # Demon Hunter slowed by 95% (effect 2) for as long as it lasts.
        'set': {'PowerType': RAGE, 'ManaCost': 300, 'ManaCostPercentage': 0, 'RecoveryTime': 30000,
                'DurationIndex': DURATION_2S, 'BaseLevel': 20, 'SpellLevel': 20, 'MaxLevel': 0,
                'SchoolMask': SHADOW},
        'unset': {'InterruptFlags': INTERRUPT_MOVEMENT, 'ChannelInterruptFlags': CHANNEL_INTERRUPT_MOVE},
        'clear': [2, 3],
        'effects': {1: {'Amplitude': 200, 'TriggerSpell': 90106},
                    2: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_DECREASE_SPEED, 'BasePoints': -96,
                        'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER}},
    },
    {
        'id': 90106, 'copy': 5857, 'name': 'Eye Beam', 'icon': 'Ability_DemonHunter_EyeBeam',
        'description': '',
        'set': {'SchoolMask': SHADOW, 'SpellVisual': 0, 'BaseLevel': 20, 'SpellLevel': 20, 'MaxLevel': 80},
        # Everything within 20 yards, cut to the beam's lane by spell_titan_dh_eye_beam_damage.
        'effects': {1: {'BasePoints': 9, 'DieSides': 1, 'RealPointsPerLevel': 3.0, 'TargetA': TARGET_SRC_CASTER,
                        'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_20, 'BonusMultiplier': 0.0}},
    },
    {
        # Blade Dance: the three quick strikes. 1 damage plus attack power (spell_bonus_data).
        'id': 90107, 'copy': 5857, 'name': 'Blade Dance', 'icon': 'Ability_DemonHunter_BladeDance',
        'visual': 'BladeDanceStrike',
        'description': '',
        'set': {'SchoolMask': PHYSICAL, 'DmgClass': DMG_CLASS_MELEE, 'MaxAffectedTargets': 0,
                'BaseLevel': 10, 'SpellLevel': 10, 'MaxLevel': 80},
        'effects': {1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_SRC_CASTER,
                        'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_8, 'BonusMultiplier': 0.0}},
    },
    {
        # Blade Dance: the final strike. 1 damage plus attack power (spell_bonus_data).
        'id': 90108, 'copy': 5857, 'name': 'Blade Dance', 'icon': 'Ability_DemonHunter_BladeDance',
        'visual': 'BladeDanceFinalStrike',
        'description': '',
        'set': {'SchoolMask': PHYSICAL, 'DmgClass': DMG_CLASS_MELEE, 'MaxAffectedTargets': 0,
                'BaseLevel': 10, 'SpellLevel': 10, 'MaxLevel': 80},
        'effects': {1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_SRC_CASTER,
                        'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_8, 'BonusMultiplier': 0.0}},
    },
    {
        # Disengage's backward leap (farther), clearing snares; 90110 hits and slows the enemies left behind.
        'id': 90109, 'copy': 781, 'name': 'Vengeful Retreat', 'icon': 'Ability_DemonHunter_VengefulRetreat',
        'visual': 'VengefulRetreat',
        'description': 'Remove all snares and vault away. Nearby enemies take 40% of your attack power as '
                       'Physical damage and have their movement speed reduced by 70% for 3 sec.',
        # A hunter-family spell (no class flags, so no hunter talent or glyph touches it): the core
        # leaps backward only for hunter spells (Spell::EffectLeapBack), forward for any other.
        'set': {'RecoveryTime': 25000, 'ManaCostPercentage': 0, 'BaseLevel': 14, 'SpellLevel': 14,
                'SpellFamilyName': SPELLFAMILY_HUNTER, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0,
                'SpellFamilyFlags2': 0},
        'effects': {
            1: {'BasePoints': 79, 'MiscValue': 220},       # leap back: up speed 8, back speed 22
            2: {'Effect': EFFECT_TRIGGER_SPELL, 'BasePoints': 0, 'DieSides': 0, 'TargetA': TARGET_UNIT_CASTER,
                'TriggerSpell': 90110},
            3: {'Effect': EFFECT_DISPEL_MECHANIC, 'BasePoints': 0, 'DieSides': 0, 'TargetA': TARGET_UNIT_CASTER,
                'MiscValue': MECHANIC_SNARE},
        },
    },
    {
        # Vengeful Retreat's hit: everything within 8 yards, 1 damage plus attack power (spell_bonus_data),
        # slowed by 70% for 3 sec.
        'id': 90110, 'copy': 5857, 'name': 'Vengeful Retreat', 'icon': 'Ability_DemonHunter_VengefulRetreat',
        'visual': 'BladeDanceStrike', 'description': '', 'tooltip': 'Movement speed reduced by 70%.',
        'set': {'SchoolMask': PHYSICAL, 'DmgClass': DMG_CLASS_MELEE, 'MaxAffectedTargets': 0,
                'DurationIndex': DURATION_3S, 'BaseLevel': 14, 'SpellLevel': 14, 'MaxLevel': 80},
        'clear': [2, 3],
        'effects': {
            1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_SRC_CASTER,
                'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_8, 'BonusMultiplier': 0.0},
            2: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_DECREASE_SPEED, 'BasePoints': -71, 'DieSides': 1,
                'TargetA': TARGET_SRC_CASTER, 'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_8},
        },
    },
    {
        # The night elf "Glaive" throw, with Heroic Throw's visual (the main-hand weapon flies),
        # bouncing once (10 yards, spell_jump_distance); 1 damage plus attack power (spell_bonus_data).
        'id': 90111, 'copy': 36500, 'name': 'Throw Glaive', 'icon': 'Ability_DemonHunter_ThrowGlaive',
        'two_weapons': True, 'visual': 'ThrowGlaive',
        'description': 'Throw a demonic glaive at the target for 45% of your attack power as Physical damage. '
                       'The glaive ricochets to 1 additional enemy within 10 yards.',
        'set': {'RecoveryTime': 9000, 'RangeIndex': RANGE_30, 'StartRecoveryCategory': GLOBAL_COOLDOWN,
                'StartRecoveryTime': 1500, 'BaseLevel': 4, 'SpellLevel': 4, 'MaxLevel': 80,
                'SchoolMask': PHYSICAL},
        'clear': [2],
        'effects': {1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'ChainTarget': 2,
                        'BonusMultiplier': 0.0, 'DamageMultiplier': 1.0}},
    },
    {
        # The Burning Crusade demons' Chaos Nova: everything within 8 yards takes 1 damage plus attack
        # power (spell_bonus_data) and is stunned for 2 sec.
        'id': 90112, 'copy': 36225, 'name': 'Chaos Nova', 'icon': 'Spell_Fire_FelFireNova',
        'visual': 'ChaosNova',
        'description': 'Unleash an eruption of fel energy, dealing 40% of your attack power as Shadow damage '
                       'and stunning all enemies within 8 yards for 2 sec.',
        'tooltip': 'Stunned.',
        'set': {'PowerType': RAGE, 'ManaCost': 300, 'RecoveryTime': 60000, 'DurationIndex': DURATION_2S,
                'CastingTimeIndex': CAST_INSTANT, 'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500,
                'SchoolMask': SHADOW, 'DmgClass': DMG_CLASS_MELEE, 'MaxAffectedTargets': 0, 'BaseLevel': 24,
                'SpellLevel': 24, 'MaxLevel': 80},
        'clear': [3],
        'effects': {
            1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'RadiusIndex': RADIUS_8,
                'BonusMultiplier': 0.0},
            2: {'Aura': AURA_STUN, 'BasePoints': 0, 'DieSides': 0, 'RadiusIndex': RADIUS_8},
        },
    },
    {
        # Evasion's dodge, and 35% less damage taken instead of its ranged miss chance.
        'id': 90113, 'copy': 26669, 'name': 'Blur', 'icon': 'Ability_DemonHunter_Blur',
        'visual': 'Blur',
        'description': 'Increases your chance to dodge by 50% and reduces all damage taken by 35% for $d.',
        'tooltip': 'Dodge chance increased by 50%. Damage taken reduced by 35%.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 60000, 'DurationIndex': DURATION_10S,
                'PowerType': 0, 'ManaCost': 0, 'BaseLevel': 18, 'SpellLevel': 18},
        'effects': {2: {'Aura': AURA_MOD_DAMAGE_PERCENT_TAKEN, 'BasePoints': -36, 'DieSides': 1,
                        'MiscValue': ALL_SCHOOLS}},
    },
    {
        # Demon Form: the Demon Hunter's demon shape for as long as it lasts (male or female, by the
        # character), hidden from the buff bar. Eye Beam holds it for its channel, Chaos Nova for a moment
        # (spell_titan_dh_demon_form and the scripts of both).
        'id': 90115, 'copy': 26669, 'name': 'Demon Form', 'icon': 'Spell_Shadow_DemonForm',
        'description': '', 'tooltip': '',
        'set': {'Attributes': ATTR0_DO_NOT_DISPLAY | ATTR0_DO_NOT_LOG, 'Category': 0, 'CategoryRecoveryTime': 0,
                'RecoveryTime': 0, 'StartRecoveryCategory': 0, 'StartRecoveryTime': 0, 'PowerType': 0,
                'ManaCost': 0, 'DurationIndex': DURATION_1S, 'SpellVisual': 0, 'BaseLevel': 1, 'SpellLevel': 1},
        'clear': [2],
        'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0,
                        'TargetA': TARGET_UNIT_CASTER}},
    },
    {
        # The warlock's Metamorphosis, without the shapeshift: the demon shape (effect 1, a dummy aura the
        # server's spell_titan_dh_demon_form turns into the model), 25% haste (effect 2, instead of its
        # armor) and its 20% damage (effect 3).
        'id': 90116, 'copy': 47241, 'name': 'Fel Metamorphosis', 'icon': 'Ability_DemonHunter_Metamorphosis',
        'visual': 'Metamorphosis',
        'description': 'Transform into a demon for $d, increasing your attack speed by $s2% and all damage '
                       'you deal by $s3%.',
        'tooltip': 'Demon form. Attack speed increased by $s2%. Damage dealt increased by $s3%.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 180000, 'PowerType': 0, 'ManaCost': 0,
                'ManaCostPercentage': 0, 'BaseLevel': 30, 'SpellLevel': 30, 'MaxLevel': 0},
        'effects': {
            1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0, 'MiscValue': 0},
            2: {'Aura': AURA_MOD_MELEE_RANGED_HASTE, 'BasePoints': 24, 'DieSides': 1, 'MiscValue': 0},
            3: {'Aura': AURA_MOD_DAMAGE_PERCENT_DONE, 'BasePoints': 19, 'DieSides': 1},
        },
    },
    {
        # Intercept's charge: the hit (effect 2) and the Fury (effect 3) land as the Demon Hunter arrives (the
        # spell travels at charge speed, as the charge does, Spell::EffectCharge). 1 damage plus attack power
        # (spell_bonus_data).
        'id': 90117, 'copy': 20252, 'name': 'Felblade', 'icon': 'Ability_DemonHunter_Felblade',
        'two_weapons': True, 'visual': 'Felblade',
        'description': 'Charge to your target and deal 50% of your attack power as Fire damage. Generates 40 Rage.',
        'set': {'RecoveryTime': 15000, 'RangeIndex': RANGE_15, 'PowerType': 0, 'ManaCost': 0,
                'ManaCostPercentage': 0, 'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500,
                'SchoolMask': FIRE, 'DmgClass': DMG_CLASS_MELEE, 'Speed': 42.0, 'BaseLevel': 16, 'SpellLevel': 16,
                'MaxLevel': 80},
        'clear': [2, 3],
        'effects': {
            2: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 0, 'DieSides': 1, 'TargetA': TARGET_UNIT_TARGET_ENEMY,
                'BonusMultiplier': 0.0},
            3: {'Effect': EFFECT_ENERGIZE, 'BasePoints': 399, 'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER,
                'MiscValue': RAGE},
        },
    },
    {
        # Consecration's persistent area, on allies: a shield of no size (-1) that spell_titan_dh_darkness turns
        # into a 20% chance to take nothing from each hit.
        'id': 90118, 'copy': 26573, 'name': 'Darkness', 'icon': 'Ability_DemonHunter_Darkness',
        'visual': 'Darkness',
        'description': 'Summon darkness around you in an 8 yard radius for $d. Allies in it have a 20% chance to '
                       'avoid all damage from an attack.',
        'tooltip': '20% chance to avoid all damage from an attack.',
        'set': {'RecoveryTime': 180000, 'DurationIndex': DURATION_8S, 'PowerType': 0, 'ManaCost': 0,
                'ManaCostPercentage': 0, 'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500,
                'SchoolMask': SHADOW, 'DmgClass': 0, 'BaseLevel': 26, 'SpellLevel': 26, 'MaxLevel': 0},
        'effects': {1: {'Effect': EFFECT_PERSISTENT_AREA_AURA, 'Aura': AURA_SCHOOL_ABSORB, 'BasePoints': -2,
                        'DieSides': 1, 'TargetA': TARGET_DEST_CASTER, 'TargetB': TARGET_UNIT_DEST_AREA_ALLY,
                        'RadiusIndex': RADIUS_8, 'Amplitude': 0, 'MiscValue': ALL_SCHOOLS}},
    },
    {
        # The Metamorphosis warlock's: a pulse (90120) every second and one at once (effect 3, instead of its
        # immunity), and 20 Fury (effect 2).
        'id': 90119, 'copy': 50589, 'name': 'Immolation Aura', 'icon': 'Spell_Fire_Incinerate',
        'visual': 'ImmolationAura',
        'description': 'Engulf yourself in flames for $d, dealing 10% of your attack power as Fire damage to '
                       'enemies within 8 yards at once and every sec. Generates 20 Rage.',
        'tooltip': 'Burning nearby enemies every sec.',
        'set': {'RecoveryTime': 15000, 'DurationIndex': DURATION_6S, 'PowerType': 0, 'ManaCost': 0,
                'ManaCostPercentage': 0, 'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500,
                'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0},
        'clear': [2, 3],
        'effects': {
            1: {'TriggerSpell': 90120},
            2: {'Effect': EFFECT_ENERGIZE, 'BasePoints': 199, 'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER,
                'MiscValue': RAGE},
            3: {'Effect': EFFECT_TRIGGER_SPELL, 'TargetA': TARGET_UNIT_CASTER, 'TriggerSpell': 90120},
        },
    },
    {
        # Immolation Aura's pulse: everything within 8 yards, 1 damage plus attack power (spell_bonus_data).
        'id': 90120, 'copy': 50590, 'name': 'Immolation Aura', 'icon': 'Spell_Fire_Incinerate',
        'visual': 'ImmolationAuraPulse', 'description': '',
        'set': {'SchoolMask': FIRE, 'MaxAffectedTargets': 0, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 80},
        'effects': {1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_DEST_CASTER,
                        'TargetB': TARGET_UNIT_DEST_AREA_ENEMY, 'RadiusIndex': RADIUS_8, 'BonusMultiplier': 0.0}},
    },
    {
        # Havoc's capstone (Dragonflight's): Immolation Aura's pulsing on the Demon Hunter, a pulse (90122) every
        # 0.25 sec for 3 sec, each draining 5 Fury; it ends when the Fury runs out (spell_titan_dh_fel_barrage).
        'id': 90121, 'copy': 50589, 'name': 'Fel Barrage', 'icon': 'INV_FelBarrage',
        'two_weapons': True, 'visual': 'FelBarrage',
        'description': 'Unleash a torrent of Fel energy over $d, bombarding the ground around you: every 0.25 '
                       'sec, all enemies within 8 yards take 15% of your attack power as Shadow damage. Each burst '
                       'drains 5 Rage; it ends when your Rage runs out.',
        'tooltip': 'Unleashing Fel energy on nearby enemies.',
        'set': {'RecoveryTime': 90000, 'DurationIndex': DURATION_3S, 'PowerType': RAGE, 'ManaCost': 100,
                'ManaCostPercentage': 0, 'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500,
                'SchoolMask': SHADOW, 'BaseLevel': 30, 'SpellLevel': 30, 'MaxLevel': 0},
        'clear': [2, 3],
        'effects': {1: {'Amplitude': 250, 'TriggerSpell': 90122}},
    },
    {
        # Fel Barrage's pulse: everything within 8 yards, 1 damage plus attack power (spell_bonus_data); fel balls
        # (90123) rain down around the Demon Hunter with it (spell_titan_dh_fel_barrage_pulse).
        'id': 90122, 'copy': 50590, 'name': 'Fel Barrage', 'icon': 'INV_FelBarrage',
        'visual': 'FelBarragePulse', 'description': '',
        'set': {'SchoolMask': SHADOW, 'MaxAffectedTargets': 0, 'BaseLevel': 30, 'SpellLevel': 30, 'MaxLevel': 80},
        'effects': {1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_DEST_CASTER,
                        'TargetB': TARGET_UNIT_DEST_AREA_ENEMY, 'RadiusIndex': RADIUS_8, 'BonusMultiplier': 0.0}},
    },
    {
        # Fel Barrage's fel ball: falls on a spot on the ground (24 yards a second) and bursts there; only a look,
        # the pulse deals the damage.
        'id': 90123, 'copy': 50590, 'name': 'Fel Barrage', 'icon': 'INV_FelBarrage',
        'visual': 'FelBarrageBolt', 'description': '',
        'set': {'Speed': 24.0, 'RangeIndex': RANGE_20, 'MaxAffectedTargets': 0, 'BaseLevel': 30, 'SpellLevel': 30,
                'MaxLevel': 80},
        'effects': {1: {'Effect': EFFECT_DUMMY, 'BasePoints': 0, 'DieSides': 0, 'RealPointsPerLevel': 0.0,
                        'TargetA': TARGET_DEST_DEST, 'TargetB': 0, 'RadiusIndex': 0, 'BonusMultiplier': 0.0}},
    },
    {
        # Vengeance's builder: Demon's Bite's strike, 10 Fury and 1 combo point (effect 3: 0 + 1 die side).
        'id': 90124, 'copy': 1752, 'name': 'Shear', 'icon': 'Ability_DemonHunter_Shear',
        'visual': 'Shear', 'two_weapons': True,
        'description': 'Shear your target\'s flesh for your weapon damage plus $s1 Physical damage. Awards 1 combo '
                       'point and generates 10 Rage.',
        'set': {'Category': 0, 'AttributesEx': 0, 'PowerType': RAGE, 'ManaCost': 0,
                'StartRecoveryTime': 1500, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 80},
        'effects': {
            1: {'Effect': EFFECT_NORMALIZED_WEAPON_DMG, 'BasePoints': 4, 'DieSides': 1, 'RealPointsPerLevel': 1.0},
            2: {'Effect': EFFECT_ENERGIZE, 'BasePoints': 99, 'DieSides': 1, 'MiscValue': RAGE,
                'TargetA': TARGET_UNIT_CASTER, 'TargetB': 0},
            3: {'Effect': EFFECT_ADD_COMBO_POINTS, 'BasePoints': 0, 'DieSides': 1, 'TargetA': TARGET_UNIT_TARGET_ENEMY,
                'TriggerSpell': 0},
        },
    },
    {
        # A finisher (spell_titan_dh_soul_cleave): up to 5 enemies in a cone in front, a base and 15% of attack power a
        # combo point (the 5-point values here and in spell_bonus_data, scaled), and 8% of maximum health plus 3% a
        # combo point (90131).
        'id': 90125, 'copy': 1752, 'name': 'Soul Cleave', 'icon': 'Ability_DemonHunter_SoulCleave',
        'visual': 'SoulCleave', 'two_weapons': True,
        'description': 'Finishing move that viciously strikes up to 5 enemies in front of you and heals you. Physical '
                       'damage and healing per combo point:\r\n'
                       + patch_monk.per_point('$m1', 0.15, extra=lambda points: f', heals {(8 + 3 * points) / 2:g}% '
                                              'of maximum health per enemy struck'),
        'set': {'Category': 0, 'AttributesEx': 0, 'PowerType': RAGE, 'ManaCost': 0,
                'StartRecoveryTime': 1500, 'MaxAffectedTargets': 5, 'BaseLevel': 1, 'SpellLevel': 1},
        'clear': [2, 3],
        'effects': {
            1: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 9, 'DieSides': 1, 'RealPointsPerLevel': 5.0,
                'TargetA': TARGET_UNIT_CONE_ENEMY, 'RadiusIndex': RADIUS_8},
        },
    },
    {
        # Retired: Vengeance's Soul Fragments are combo points now. Kept (a spell players may still have).
        'id': 90126, 'copy': 26669, 'name': 'Soul Fragments', 'icon': 'Spell_Shadow_SoulGem',
        'description': '', 'tooltip': 'Soul Fragments shattered from your enemies, for Soul Cleave to consume.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
                'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': DURATION_20S,
                'StackAmount': 5, 'SpellVisual': 0, 'BaseLevel': 1, 'SpellLevel': 1},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0,
                        'TargetA': TARGET_UNIT_CASTER}},
    },
    {
        # Evasion's self buff: 20% parry and 30% more armor for 6 sec, off the global cooldown.
        'id': 90127, 'copy': 26669, 'name': 'Demon Spikes', 'icon': 'Ability_DemonHunter_DemonSpikes',
        'visual': 'DemonSpikes',
        'description': 'Surge with fel power, increasing your chance to parry by $s1% and your armor by $s2% for '
                       '$d.',
        'tooltip': 'Parry chance increased by $s1%. Armor increased by $s2%.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 15000, 'StartRecoveryCategory': 0,
                'StartRecoveryTime': 0, 'PowerType': RAGE, 'ManaCost': 200, 'DurationIndex': DURATION_6S,
                'BaseLevel': 10, 'SpellLevel': 10},
        'clear': [1, 2, 3],
        'effects': {
            1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_PARRY_PERCENT, 'BasePoints': 19, 'DieSides': 1,
                'TargetA': TARGET_UNIT_CASTER},
            2: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_RESISTANCE_PCT, 'BasePoints': 29, 'DieSides': 1,
                'MiscValue': ARMOR, 'TargetA': TARGET_UNIT_CASTER},
        },
    },
    {
        # Fire Blast's: 1 damage plus attack power (spell_bonus_data), and the target deals 40% less damage for
        # 8 sec. Effect 3 ticks every 2 sec for Burning Alive (talent) to spread it (spell_titan_dh_fiery_brand).
        'id': 90128, 'copy': 2136, 'name': 'Fiery Brand', 'icon': 'Ability_DemonHunter_FieryBrand',
        'visual': 'FieryBrand',
        'description': 'Brand an enemy with a demonic symbol, dealing 50% of your attack power as Fire damage. The '
                       'branded enemy deals 40% less damage for $d.',
        'tooltip': 'Branded: damage dealt reduced by 40%.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 60000, 'RangeIndex': RANGE_30,
                'PowerType': 0, 'ManaCost': 0, 'ManaCostPercentage': 0, 'DurationIndex': DURATION_8S,
                'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500, 'SchoolMask': FIRE,
                'BaseLevel': 20, 'SpellLevel': 20, 'MaxLevel': 80},
        'clear': [1, 2, 3],
        'effects': {
            1: {'Effect': EFFECT_SCHOOL_DAMAGE, 'BasePoints': 0, 'DieSides': 1, 'TargetA': TARGET_UNIT_TARGET_ENEMY,
                'BonusMultiplier': 0.0},
            2: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_DAMAGE_PERCENT_DONE, 'BasePoints': -41, 'DieSides': 1,
                'MiscValue': ALL_SCHOOLS, 'TargetA': TARGET_UNIT_TARGET_ENEMY},
            3: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_PERIODIC_DUMMY, 'Amplitude': 2000,
                'TargetA': TARGET_UNIT_TARGET_ENEMY},
        },
    },
    {
        # Taunt, at 30 yards, every 8 sec, no Rage.
        'id': 90129, 'copy': 355, 'name': 'Torment', 'icon': 'Ability_DemonHunter_Torment',
        'description': 'Taunt the target to attack you.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 8000, 'RangeIndex': RANGE_30,
                'PowerType': 0, 'ManaCost': 0, 'BaseLevel': 6, 'SpellLevel': 6},
    },
    {
        # Soul Cleave's healing, for each enemy struck: an amount set by the script (half of 8% and 3% a combo point
        # of maximum health); never a critical heal.
        'id': 90131, 'copy': 26669, 'name': 'Soul Cleave', 'icon': 'Ability_DemonHunter_SoulCleave',
        'visual': 'SoulCleaveHeal', 'description': '',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
                'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': 0, 'BaseLevel': 1,
                'SpellLevel': 1, 'AttributesEx2': 0x20000000},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                        'TargetA': TARGET_UNIT_CASTER}},
    },
    {
        # Vengeance's capstone, a finisher. Spends every combo point (at least 1): spell_titan_dh_spirit_bomb sets
        # off 90136 for 30% of attack power per point.
        'id': 90135, 'copy': 26669, 'name': 'Spirit Bomb', 'icon': 'Ability_DemonHunter_SpiritBomb',
        'visual': 'SpiritBomb', 'two_weapons': True,
        'description': 'Finishing move that explodes, dealing Fire damage to enemies within 8 yards and inflicting '
                       'Frailty for 8 sec: you heal for 8% of the damage you deal to them. Fire damage per combo '
                       'point:\r\n' + patch_monk.per_point(None, 0.3),
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'PowerType': RAGE, 'ManaCost': 0,
                'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500, 'DurationIndex': 0,
                'BaseLevel': 30, 'SpellLevel': 30},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_DUMMY, 'TargetA': TARGET_UNIT_CASTER}},
    },
    {
        # Spirit Bomb's explosion: its damage set by the script; Frailty (90137) on every enemy hit.
        'id': 90136, 'copy': 5857, 'name': 'Spirit Bomb', 'icon': 'Ability_DemonHunter_SpiritBomb',
        'visual': 'SpiritBombBlast', 'description': '',
        'set': {'SchoolMask': FIRE, 'MaxAffectedTargets': 0, 'BaseLevel': 30, 'SpellLevel': 30, 'MaxLevel': 80},
        'effects': {1: {'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0, 'TargetA': TARGET_SRC_CASTER,
                        'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_8, 'BonusMultiplier': 0.0},
                    2: {'Effect': EFFECT_TRIGGER_SPELL, 'TargetA': TARGET_SRC_CASTER,
                        'TargetB': TARGET_UNIT_SRC_AREA_ENEMY, 'RadiusIndex': RADIUS_8, 'TriggerSpell': 90137}},
    },
    {
        # A mark on the enemy: its damage taken from the Demon Hunter heals them (spell_titan_dh_frailty, 90139).
        'id': 90137, 'copy': 5857, 'name': 'Frailty', 'icon': 'Ability_DemonHunter_SpiritBomb',
        'description': '', 'tooltip': 'The Demon Hunter heals for 8% of the damage they deal to you.',
        'set': {'SchoolMask': SHADOW, 'DurationIndex': DURATION_8S, 'RangeIndex': RANGE_30, 'ProcFlags': 0x100000,
                'ProcChance': 100, 'BaseLevel': 30, 'SpellLevel': 30, 'SpellVisual': 0},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 7, 'DieSides': 1,
                        'TargetA': TARGET_UNIT_TARGET_ENEMY}},
    },
    {
        # Frailty's healing: set by the script.
        'id': 90139, 'copy': 26669, 'name': 'Frailty', 'icon': 'Ability_DemonHunter_SpiritBomb', 'description': '',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
                'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': 0, 'SpellVisual': 0,
                'BaseLevel': 1, 'SpellLevel': 1},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_HEAL, 'BasePoints': 0, 'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER}},
    },
    {
        # A shield of 20% of maximum health, 5% more per combo point it spends (all of them):
        # spell_titan_dh_soul_barrier.
        'id': 90138, 'copy': 26669, 'name': 'Soul Barrier', 'icon': 'Ability_DemonHunter_SoulBarrier',
        'visual': 'SoulBarrier', 'two_weapons': True,
        'description': 'Shield yourself for $d, absorbing damage equal to 20% of your maximum health. Spends all '
                       'your combo points, each adding 5% more.',
        'tooltip': 'Absorbs damage.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 30000, 'PowerType': 0, 'ManaCost': 0,
                'StartRecoveryCategory': GLOBAL_COOLDOWN, 'StartRecoveryTime': 1500, 'DurationIndex': DURATION_12S,
                'BaseLevel': 24, 'SpellLevel': 24},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_SCHOOL_ABSORB, 'BasePoints': 0, 'DieSides': 1,
                        'MiscValue': ALL_SCHOOLS, 'TargetA': TARGET_UNIT_CASTER}},
    },
    {
        # Death and Decay's ground-targeted persistent area: the sigil arms for 1.5 sec, slowing enemies in it,
        # then spell_titan_dh_sigil_of_chains pulls every enemy within 8 yards to its center (90133).
        'id': 90132, 'copy': 43265, 'name': 'Sigil of Chains', 'icon': 'Ability_DemonHunter_SigilOfChains',
        'visual': 'SigilOfChains',
        'description': 'Place a Sigil of Chains at the target location. After 1.5 sec, it pulls all enemies '
                       'within 8 yards to its center and slows them by 70% for 6 sec.',
        'tooltip': 'Movement speed reduced by 70%.',
        'set': {'RecoveryTime': 60000, 'RangeIndex': RANGE_30, 'PowerType': 0, 'ManaCost': 0, 'RuneCostID': 0,
                'DurationIndex': DURATION_2S, 'SchoolMask': SHADOW, 'BaseLevel': 16, 'SpellLevel': 16,
                'MaxLevel': 0},
        'clear': [2, 3],
        'effects': {1: {'Aura': AURA_MOD_DECREASE_SPEED, 'BasePoints': -71, 'DieSides': 1, 'Amplitude': 0,
                        'RadiusIndex': RADIUS_8}},
    },
    {
        # Spell Sigil: Sigil of Chains while the Rune of the Spellblade is bound (taught in its place): the same sigil
        # (spell_titan_dh_sigil_of_chains: its arming and pull), blue and violet; the rune marks every enemy it pulls
        # Sigil-bound (runes.cpp).
        'id': 94511, 'copy': 43265, 'name': 'Spell Sigil', 'icon': 'Ability_DemonHunter_SigilOfChains',
        'visual': 'SpellSigil',
        'description': 'Place a Spell Sigil at the target location. After 1.5 sec, it pulls all enemies within 8 yards '
                       'to its center, slows them by 70% for 6 sec and Sigil-binds them for 10 sec: every Bound Spell '
                       'you spend stacks on also strikes each Sigil-bound enemy for its full damage.',
        'tooltip': 'Movement speed reduced by 70%.',
        'set': {'RecoveryTime': 60000, 'RangeIndex': RANGE_30, 'PowerType': 0, 'ManaCost': 0, 'RuneCostID': 0,
                'DurationIndex': DURATION_2S, 'SchoolMask': 0x40, 'BaseLevel': 16, 'SpellLevel': 16,
                'MaxLevel': 0},
        'clear': [2, 3],
        'effects': {1: {'Aura': AURA_MOD_DECREASE_SPEED, 'BasePoints': -71, 'DieSides': 1, 'Amplitude': 0,
                        'RadiusIndex': RADIUS_8}},
    },
    {
        # The pull: every enemy within 8 yards of the sigil jumps to it (the core's pull to a point, Black Hole's,
        # at 25 yards a second), slowed by 70% for 6 sec. The radius is 12 (Concentrated Sigils, talent), the
        # script keeping the 8 without it.
        'id': 90133, 'copy': 5857, 'name': 'Sigil of Chains', 'icon': 'Ability_DemonHunter_SigilOfChains',
        'description': '', 'tooltip': 'Movement speed reduced by 70%.',
        'set': {'SchoolMask': SHADOW, 'MaxAffectedTargets': 0, 'RangeIndex': RANGE_30, 'DurationIndex': DURATION_6S,
                'SpellVisual': 0, 'BaseLevel': 16, 'SpellLevel': 16},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_PULL_TOWARDS_DEST, 'MiscValue': 250, 'TargetA': TARGET_DEST_DEST,
                        'TargetB': TARGET_UNIT_DEST_AREA_ENEMY, 'RadiusIndex': RADIUS_12},
                    2: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_MOD_DECREASE_SPEED, 'BasePoints': -71,
                        'DieSides': 1, 'TargetA': TARGET_DEST_DEST, 'TargetB': TARGET_UNIT_DEST_AREA_ENEMY,
                        'RadiusIndex': RADIUS_12}},
    },
    {
        # Counterspell: interrupts and locks the school out for 3 sec; also removes one magic buff
        # from the target and gives 20 Fury.
        'id': 90114, 'copy': 2139, 'name': 'Consume Magic', 'icon': 'Ability_DemonHunter_ConsumeMagic',
        'visual': 'ConsumeMagic',
        'description': "Interrupt the target's spellcasting, preventing any spell in that school from being "
                       'cast for $d, and consume 1 beneficial Magic effect from it. Generates 20 Rage.',
        'set': {'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 15000, 'RangeIndex': RANGE_20,
                'DurationIndex': DURATION_3S, 'ManaCostPercentage': 0, 'SchoolMask': SHADOW, 'BaseLevel': 12,
                'SpellLevel': 12},
        'effects': {
            2: {'Effect': EFFECT_DISPEL, 'BasePoints': 0, 'DieSides': 1, 'TargetA': TARGET_UNIT_TARGET_ENEMY,
                'MiscValue': DISPEL_MAGIC},
            3: {'Effect': EFFECT_ENERGIZE, 'BasePoints': 199, 'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER,
                'MiscValue': RAGE},
        },
    },
]
# Mounts: the Swift Phantom Stalker (Reins of the Swift Phantom Stalker, item 910030), the Swift Spectral Tiger's
# spell (42777: a 100% ground mount, its aura's creature) on creature 910031 (display 90213, patch_creatures.py).
SPELLS.append({
    'id': 90620, 'copy': 42777, 'name': 'Swift Phantom Stalker', 'icon': 'Ability_Mount_SpectralTiger',
    'description': 'Summons and dismisses a rideable Swift Phantom Stalker. This is a very fast mount.',
    'tooltip': 'Increases speed by $s2%.',
    'set': {'SpellFamilyName': 0},
    'effects': {1: {'MiscValue': 910031}},
})
# The Scorched Frostblood Vanquisher (BONEEEEESTO- Well that was awkward, achievement 5163: Lord Marrowgar within 4
# min, src/firepit_achievements.cpp): the Icebound Frostbrood Vanquisher's spell (72807: a 310% flying mount) on
# creature 910032 (display 90216, patch_creatures.py).
SPELLS.append({
    'id': 90621, 'copy': 72807, 'name': 'Scorched Frostblood Vanquisher',
    'icon': 'Ability_Mount_RedFrostWyrm_01',
    'description': 'Summons and dismisses a rideable Scorched Frostblood Vanquisher, still smoldering from the '
                   'Firepit. This is a very fast flying mount.',
    'set': {'SpellFamilyName': 0},
    'effects': {1: {'MiscValue': 910032}},
})
# The Zereth Overseer (Reins of the Zereth Overseer, item 910034, a GM's gift: titan_mounts.sql): the Icebound
# Frostbrood Vanquisher's spell too (72807: a 310% flying mount, its summon visual) on creature 910033 (display 90218,
# patch_creatures.py).
SPELLS.append({
    'id': 90622, 'copy': 72807, 'name': 'Zereth Overseer', 'icon': 'INV_Emberforge_ZerethOverseer',
    'description': 'Summons and dismisses a rideable Zereth Overseer, a golden construct of the Progenitors. This is '
                   'a very fast flying mount.',
    'set': {'SpellFamilyName': 0},
    'effects': {1: {'MiscValue': 910033}},
})
# Cosmetics: Seraph Wings (item 910040, titan_cosmetics.sql) teaches this spell (the General tab): Evasion's spell
# made a dummy aura on the caster that lasts until cancelled (through death too), its visual the wings; cast again
# it folds them away (spell_titan_cosmetic_toggle, src/cosmetics.cpp).
SPELLS.append({
    'id': 94700, 'copy': 26669, 'name': 'Seraph Wings', 'icon': 'Spell_Holy_DivineSpirit', 'visual': 'SeraphWings',
    'description': 'Unfurl wings of flowing light from your back. Cast again to fold them away.',
    'tooltip': 'Wings of flowing light.',
    'set': {'Attributes': ATTR0_DO_NOT_LOG, 'AttributesEx3': SPELL_ATTR3_DEATH_PERSISTENT,
            'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
            'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': 21, 'BaseLevel': 1,
            'SpellLevel': 1, 'SpellFamilyName': 0},
    'clear': [1, 2, 3],
    'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0,
                    'TargetA': TARGET_UNIT_CASTER}},
})
# Its violet and crimson wings (items 910041, 910042): the same spell, its visual in their colors.
SPELLS.append({
    'id': 94701, 'copy': 26669, 'name': 'Violet Seraph Wings', 'icon': 'Spell_Holy_DivineSpirit',
    'visual': 'SeraphWingsViolet',
    'description': 'Unfurl wings of flowing light from your back. Cast again to fold them away.',
    'tooltip': 'Wings of flowing light.',
    'set': {'Attributes': ATTR0_DO_NOT_LOG, 'AttributesEx3': SPELL_ATTR3_DEATH_PERSISTENT,
            'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
            'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': 21, 'BaseLevel': 1,
            'SpellLevel': 1, 'SpellFamilyName': 0},
    'clear': [1, 2, 3],
    'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0,
                    'TargetA': TARGET_UNIT_CASTER}},
})
SPELLS.append({
    'id': 94702, 'copy': 26669, 'name': 'Crimson Seraph Wings', 'icon': 'Spell_Holy_DivineSpirit',
    'visual': 'SeraphWingsCrimson',
    'description': 'Unfurl wings of flowing light from your back. Cast again to fold them away.',
    'tooltip': 'Wings of flowing light.',
    'set': {'Attributes': ATTR0_DO_NOT_LOG, 'AttributesEx3': SPELL_ATTR3_DEATH_PERSISTENT,
            'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
            'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': 21, 'BaseLevel': 1,
            'SpellLevel': 1, 'SpellFamilyName': 0},
    'clear': [1, 2, 3],
    'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0,
                    'TargetA': TARGET_UNIT_CASTER}},
})
# The Blazing Champion's Wings (item 910043): earned by clearing the Firepit's wave 105 (src/firepit.cpp teaches it).
SPELLS.append({
    'id': 94703, 'copy': 26669, 'name': "Blazing Champion's Wings", 'icon': 'Spell_Fire_Burnout',
    'visual': 'BlazingWings',
    'description': 'Unfurl blazing wings of flame from your back, earned by breaking the Firepit. Cast again to fold '
                   'them away.',
    'tooltip': 'Wings of living flame.',
    'set': {'Attributes': ATTR0_DO_NOT_LOG, 'AttributesEx3': SPELL_ATTR3_DEATH_PERSISTENT,
            'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
            'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': 21, 'BaseLevel': 1,
            'SpellLevel': 1, 'SpellFamilyName': 0},
    'clear': [1, 2, 3],
    'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_DUMMY, 'BasePoints': 0, 'DieSides': 0,
                    'TargetA': TARGET_UNIT_CASTER}},
})
# The Firepit's cosmetics, each a toggle as the wings are (spell_titan_cosmetic_toggle, src/cosmetics.cpp), taught by
# its achievement (src/firepit_achievements.cpp). The weapon glows: no visual of their own; while one is on, the
# server shows a stock enchantment's glow on the weapons (Fiery Weapon's, Icy Weapon's, Berserking's), its aura
# ticking every 5 seconds to keep it shown over a new enchantment.
def _cosmetic(spell_id, name, icon, description, tooltip, visual=None, periodic=False):
    spell = {
        'id': spell_id, 'copy': 26669, 'name': name, 'icon': icon, 'description': description, 'tooltip': tooltip,
        'set': {'Attributes': ATTR0_DO_NOT_LOG, 'AttributesEx3': SPELL_ATTR3_DEATH_PERSISTENT,
                'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
                'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'DurationIndex': 21, 'BaseLevel': 1,
                'SpellLevel': 1, 'SpellFamilyName': 0},
        'clear': [1, 2, 3],
        'effects': {1: {'Effect': EFFECT_APPLY_AURA, 'Aura': AURA_PERIODIC_DUMMY if periodic else AURA_DUMMY,
                        'Amplitude': 5000 if periodic else 0, 'BasePoints': 0, 'DieSides': 0,
                        'TargetA': TARGET_UNIT_CASTER}},
    }
    if visual:
        spell['visual'] = visual
    else:
        spell['set']['SpellVisual'] = 0
    return spell


SPELLS += [
    _cosmetic(94704, 'Emberglow', 'Spell_Fire_FlameTounge',
              'Wreathe your weapons in a smouldering ember glow. Cast again to put it out.', 'Weapons aglow.',
              periodic=True),
    _cosmetic(94705, 'Frostfire Glow', 'Spell_Frost_FrostBrand',
              'Wreathe your weapons in the cold blue fire of the Depths. Cast again to put it out.',
              'Weapons aglow.', periodic=True),
    _cosmetic(94706, 'Searing Glow', 'Spell_Fire_SealOfFire',
              'Wreathe your weapons in a searing crimson glow. Cast again to put it out.', 'Weapons aglow.',
              periodic=True),
    _cosmetic(94707, 'Ember Footprints', 'Spell_Fire_BurningSpeed',
              'Leave a trail of glowing embers wherever you walk. Cast again to put them out.',
              'Walking on embers.', visual='EmberFootprints'),
    _cosmetic(94708, 'Flamewreath', 'Spell_Fire_SunKey',
              'Crown yourself with a halo of living flame, earned by a deathless climb of the Firepit. Cast again '
              'to put it out.', 'Crowned in flame.', visual='Flamewreath'),
    # The Firepit legends' rewards (its hardest achievements).
    _cosmetic(94709, 'Phoenix Wings', 'Spell_Fire_Incinerate',
              'Unfurl the wings of a phoenix, earned by clearing the Hundred in a minute. Cast again to fold them '
              'away.', 'Wings of the phoenix.', visual='PhoenixWings'),
    _cosmetic(94710, 'Molten Wings', 'Spell_Shaman_LavaFlow',
              'Unfurl wings of molten rock, earned by a hundred waves alone without falling. Cast again to fold them '
              'away.', 'Wings of molten rock.', visual='MoltenWings'),
    _cosmetic(94711, 'Ashen Wings', 'Spell_Shadow_RainOfFire',
              'Unfurl wings of smoke and smouldering ash, earned by six crowns in one run. Cast again to fold them '
              'away.', 'Wings of ash.', visual='AshenWings'),
    _cosmetic(94712, 'Wings of the Inferno', 'Spell_Shadow_SummonInfernal',
              'Unfurl the towering wings of the Inferno, earned by surviving two hundred waves of the Firepit. Cast '
              'again to fold them away.', 'Wings of the Inferno.', visual='InfernoWings'),
    _cosmetic(94713, 'Cinderstorm', 'Spell_Fire_SelfDestruct',
              'Wrap yourself in a whirlwind of fire, earned by racing to wave 50. Cast again to put it out.',
              'In a whirlwind of fire.', visual='Cinderstorm'),
    _cosmetic(94714, 'Runeforged Glow', 'Spell_DeathKnight_EmpowerRuneBlade',
              'Wreathe your weapons in the runeforges\' pale glow, earned by a flawless Forgewarden. Cast again to '
              'put it out.', 'Weapons aglow.', periodic=True),
    # Lord Marrowgar's (the Firepit's wave 120, src/firepit.cpp teaches it).
    _cosmetic(94735, 'Wings of the Frozen Monstrosity', 'Achievement_Boss_LordMarrowgar',
              'Raise frozen tendrils of bone from your back, torn from Lord Marrowgar in the Firepit. Cast again to '
              'fold them away.', 'Tendrils of frozen bone.', visual='FrozenMonstrosityWings'),
    _cosmetic(94736, 'Wings of the Elysian', 'Spell_Emberforge_ElysianWings',
              'Unfurl the six radiant wings of the Elysian, a halo of light turning behind you. Cast again to fold '
              'them away.', 'Six wings of radiant light.', visual='ElysianWings'),
]
SPELLS += patch_talents.SPELLS      # the talents' ranks and helper spells
SPELLS += patch_monk.SPELLS         # the Monk's
SPELLS += patch_player.SPELLS       # every Hero's (Emberforged Hero)
SPELLS += patch_runes.SPELLS        # the Legendary Runes'
SPELLS += patch_tier_sets.SPELLS    # Firepit Tier II's tier sets' bonuses
RANK_SPELLS, RANK_CHAINS = patch_ranks.ranks(SPELLS)
SPELLS += RANK_SPELLS               # the Demon Hunter's and Monk's later ranks
EFFECTS.update(patch_monk.EFFECTS)
VISUALS.update(patch_monk.VISUALS)
EFFECTS.update(patch_runes.EFFECTS)
VISUALS.update(patch_runes.VISUALS)
SOUNDS.update(patch_monk.SOUNDS)
SOUNDS.update(patch_runes.SOUNDS)
CHAIN_EFFECTS = dict(patch_monk.CHAIN_EFFECTS)      # beams: id, the Blizzard beam copied, our texture, changes


class Dbc:
    def __init__(self, path, fields):
        data = Path(path).read_bytes()
        magic, count, n_fields, record_size, string_size = struct.unpack_from('<4s4I', data)
        if magic != b'WDBC' or n_fields != fields or record_size != fields * 4:
            raise ValueError(f'{path}: unexpected layout ({n_fields} fields / {record_size} bytes). '
                             'Is this a 3.3.5a file?')
        self.fields = fields
        self.rows = {}
        for i in range(count):
            row = struct.unpack_from(f'<{fields}I', data, 20 + i * record_size)
            self.rows[row[0]] = row
        start = 20 + count * record_size
        self.strings = bytearray(data[start:start + string_size])

    def string(self, offset):
        return self.strings[offset:self.strings.index(b'\0', offset)].decode('utf-8')

    def add_string(self, text):
        if not text:
            return 0
        encoded = text.encode('utf-8') + b'\0'
        found = self.strings.find(b'\0' + encoded)
        if found != -1:
            return found + 1
        offset = len(self.strings)
        self.strings += encoded
        return offset

    def save(self, path):
        body = b''.join(struct.pack(f'<{self.fields}I', *self.rows[key]) for key in sorted(self.rows))
        header = struct.pack('<4s4I', b'WDBC', len(self.rows), self.fields, self.fields * 4, len(self.strings))
        Path(path).write_bytes(header + body + self.strings)


def raw(value):
    """A column value as the DBC stores it (floats by their bits, negatives as two's complement)."""
    if isinstance(value, float):
        return struct.unpack('<I', struct.pack('<f', value))[0]
    return value & 0xFFFFFFFF


def icon_ids(icons):
    """SpellIcon.dbc id for every icon: the client's own if it has one, else a new row."""
    ids, next_id = {}, FIRST_ICON_ID
    for path, icon_id in ((icons.string(row[1]).lower(), key) for key, row in icons.rows.items()):
        ids.setdefault(path, icon_id)
    result = {}
    for name in ICONS:
        path = f'interface\\icons\\{name}'.lower()
        if path not in ids:
            icons.rows[next_id] = (next_id, icons.add_string(f'Interface\\Icons\\{name}'))
            ids[path] = next_id
            next_id += 1
        result[name] = ids[path]
    return result


def build_sounds(source, out):
    """SOUNDS' entries, copies of Blizzard's with our files."""
    sounds = Dbc(source / 'SoundEntries.dbc', SOUND_FIELDS)
    for key, spec in SOUNDS.items():
        if len(spec['files']) > 10:
            raise ValueError(f'{key}: a sound entry holds at most 10 files')
        row = list(sounds.rows[spec['copy']])
        row[0] = spec['id']
        row[SOUND_NAME] = sounds.add_string(f'Emberforge {key}')
        for n in range(10):
            has = n < len(spec['files'])
            row[SOUND_FILES + n] = sounds.add_string(f'{spec["files"][n]}.wav') if has else 0
            row[SOUND_WEIGHTS + n] = 1 if has else 0
        row[SOUND_FOLDER] = sounds.add_string(SOUNDS_DIR)
        sounds.rows[spec['id']] = tuple(row)
    sounds.save(out / 'SoundEntries.dbc')


def build_visuals(source, out):
    """The trails' effect names, and VISUALS' kits and visuals."""
    visuals = Dbc(source / 'SpellVisual.dbc', VISUAL_FIELDS)
    kits = Dbc(source / 'SpellVisualKit.dbc', KIT_FIELDS)
    names = Dbc(source / 'SpellVisualEffectName.dbc', EFFECT_NAME_FIELDS)
    for key, effect in EFFECTS.items():
        model = f'{EFFECTS_DIR}\\{effect["model"]}.mdx'
        names.rows[effect['effect']] = (effect['effect'], names.add_string(f'Emberforge {key}'),
                                       names.add_string(model), raw(0.0), raw(effect.get('scale', 1.0)), raw(0.01),
                                       raw(100.0))
    for spec in VISUALS.values():
        visual = list(visuals.rows[spec['copy']])
        visual[0] = spec['id']
        for kind in spec.get('clear', ()):
            visual[VISUAL_KITS[kind]] = 0
        for column, value in spec.get('set', {}).items():
            visual[column] = EFFECTS[value]['effect'] if isinstance(value, str) else raw(value)
        for kind, (kit_id, slots) in spec['kits'].items():
            kit = list(kits.rows[visual[VISUAL_KITS[kind]] or BLANK_KIT])
            kit[0] = kit_id
            for where, effect in slots.items():
                if where == 'anim':
                    kit[KIT_ANIM] = effect
                    continue
                if where == 'procs':
                    kit[KIT_PROCS.start:KIT_PROCS.stop] = [0xFFFFFFFF] * len(KIT_PROCS)
                    kit[KIT_PROC_PARAMS.start:KIT_PROC_PARAMS.stop] = [0] * len(KIT_PROC_PARAMS)
                    continue
                if where == 'sound':
                    kit[KIT_SOUND] = SOUNDS[effect]['id'] if isinstance(effect, str) else (effect or 0)  # or a game id
                    continue
                if where == 'beam':     # a beam to the channel's target: character effect 0, its chain effect
                    chain = CHAIN_EFFECTS[effect]['id'] if isinstance(effect, str) else effect
                    kit[KIT_PROCS.start] = 0
                    kit[KIT_PROC_PARAMS.start] = raw(float(chain))
                    continue
                for slot in where if isinstance(where, tuple) else (where,):
                    kit[slot] = EFFECTS[effect]['effect'] if isinstance(effect, str) else effect
            kits.rows[kit_id] = tuple(kit)
            visual[VISUAL_KITS[kind]] = kit_id
        visuals.rows[spec['id']] = tuple(visual)
    visuals.save(out / 'SpellVisual.dbc')
    kits.save(out / 'SpellVisualKit.dbc')
    names.save(out / 'SpellVisualEffectName.dbc')


def build_chain_effects(source, out):
    """CHAIN_EFFECTS' beams, copies of Blizzard's with our texture and changes (the records kept as bytes: their
    tail is not four-byte fields)."""
    data = (source / 'SpellChainEffects.dbc').read_bytes()
    magic, count, fields, record_size, string_size = struct.unpack_from('<4s4I', data)
    if magic != b'WDBC' or record_size != CHAIN_RECORD:
        raise ValueError(f'SpellChainEffects.dbc: unexpected layout ({record_size}-byte records). Is it 3.3.5a?')
    rows = {}
    for i in range(count):
        record = data[20 + i * record_size:20 + (i + 1) * record_size]
        rows[struct.unpack_from('<I', record)[0]] = record
    start = 20 + count * record_size
    strings = bytearray(data[start:start + string_size])
    for spec in CHAIN_EFFECTS.values():
        row = bytearray(rows[spec['copy']])
        struct.pack_into('<I', row, 0, spec['id'])
        struct.pack_into('<I', row, CHAIN_TEXTURE * 4, len(strings))
        strings += f'{EFFECTS_DIR}\\{spec["texture"]}.blp'.encode() + b'\0'
        for name, value in spec.get('set', {}).items():
            index, is_float = CHAIN_FIELDS[name]
            struct.pack_into('<f' if is_float else '<I', row, index * 4, value)
        row[CHAIN_COLOR:CHAIN_COLOR + 4] = bytes(spec.get('color', (255, 255, 255, 255)))
        rows[spec['id']] = bytes(row)
    header = struct.pack('<4s4I', b'WDBC', len(rows), fields, record_size, len(strings))
    (out / 'SpellChainEffects.dbc').write_bytes(header + b''.join(rows[key] for key in sorted(rows)) + strings)


def build_animations(source, out):
    """AnimationData rows of the Demon Hunter's animation slots (ANIMATION_ROWS)."""
    animations = Dbc(source / 'AnimationData.dbc', ANIMATION_FIELDS)
    for slot, like, body in ANIMATION_ROWS:
        row = list(animations.rows[slot])
        row[ANIM_WEAPON_FLAGS:ANIM_FALLBACK] = animations.rows[like][ANIM_WEAPON_FLAGS:ANIM_FALLBACK]
        if body is not None:
            row[ANIM_BODY_FLAGS] = body
        row[ANIM_FALLBACK] = 0 if slot == ANIM_FEL_RUSH else like
        animations.rows[slot] = tuple(row)
    animations.save(out / 'AnimationData.dbc')


def build_spells(spells, icon_id):
    for spell in SPELLS:
        row = list(spells.rows[spell['copy']])
        row[0] = spell['id']
        for n in spell.get('clear', []):
            for name, (first, is_float) in EFFECT_FIELDS.items():
                row[first + n - 1] = raw(1.0 if name == 'DamageMultiplier' else 0.0) if is_float else 0
            for word in range(3):
                row[CLASS_MASK + (n - 1) * 3 + word] = 0
        for name, value in spell.get('set', {}).items():
            row[FIELDS[name]] = raw(value)
        for name, bits in spell.get('unset', {}).items():
            row[FIELDS[name]] &= ~bits
        for n, changes in spell.get('effects', {}).items():
            for name, value in changes.items():
                if name == 'Mask':          # the spells a modifier affects: family flags (first word, or all three)
                    words = list(value) if isinstance(value, tuple) else [value, 0, 0]
                    row[CLASS_MASK + (n - 1) * 3:CLASS_MASK + n * 3] = words
                    continue
                first, is_float = EFFECT_FIELDS[name]
                row[first + n - 1] = raw(float(value) if is_float else value)
        # Our own spells: the Demon Hunter's family (no class talent or glyph touches them; our talents do, by
        # their flag), one rank.
        if 'SpellFamilyName' not in spell.get('set', {}):
            row[FIELDS['SpellFamilyName']] = patch_talents.DH_FAMILY
            row[FIELDS['SpellFamilyFlags0']] = patch_talents.FAMILY_FLAGS.get(spell['id'], 0)
            row[FIELDS['SpellFamilyFlags1']] = row[FIELDS['SpellFamilyFlags2']] = 0
        if spell.get('two_weapons'):
            row[FIELDS['EquippedItemClass']] = ITEM_CLASS_WEAPON
            row[FIELDS['EquippedItemSubClassMask']] = ONE_HANDED_WEAPONS | TWO_HANDED_WEAPONS
            row[FIELDS['EquippedItemInventoryTypeMask']] = 0
            row[FIELDS['AttributesEx3']] |= SPELL_ATTR3_REQUIRES_MAIN_HAND_WEAPON
        # A melee ability used on enemies starts auto-attack, as Blizzard's do (not a self buff, not a passive).
        targets = {row[EFFECT_FIELDS[name][0] + n] for name in ('TargetA', 'TargetB') for n in range(3)}
        if (row[FIELDS['DmgClass']] == DMG_CLASS_MELEE_ATTACK and not row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE
                and (targets & ENEMY_TARGETS or spell['id'] in STRIKES_AROUND)):
            row[FIELDS['AttributesEx']] |= SPELL_ATTR1_INITIATE_COMBAT
        if 'visual' in spell:
            row[FIELDS['SpellVisual']] = VISUALS[spell['visual']]['id']
        # No stance or form needed (or forbidden): Blade Dance's Whirlwind wanted Berserker Stance.
        for column in range(FIELDS['Stances'], FIELDS['StancesNot'] + 2):
            row[column] = 0
        row[FIELDS['Stances']] = spell.get('stances', 0)   # the forms it may be used in, out of form too (its own)
        row[FIELDS['SpellIconID']] = icon_id[spell['icon']]
        row[FIELDS['ActiveIconID']] = 0
        # A two weapon ability: the client's own line names the main hand's weapon types; the description says both
        # hands (the server checks the off hand, spell_titan_dh_dual_weapons).
        description = spell.get('description', '')
        if spell.get('two_weapons') and description:
            description += "\n\nRequires a melee weapon in each hand (two-handers with Titan's Grip)."
        for base, text in ((NAME, spell['name']), (RANK, spell.get('rank', '')),
                           (DESCRIPTION, description),
                           (TOOLTIP, spell.get('tooltip', ''))):
            row[base] = spells.add_string(text)     # enUS; no text in the other locales
            for locale in range(1, 16):
                row[base + locale] = 0
        spells.rows[spell['id']] = tuple(row)


TALENT_FIELDS, TALENT_TAB_FIELDS = 23, 24
TALENT_TAB_TEMPLATE = 164       # Fury: its name flags and race mask
TAB_NAME, TAB_ICON, TAB_CLASS_MASK, TAB_PET_MASK, TAB_ORDER, TAB_BACKGROUND = 1, 18, 20, 21, 22, 23
TALENT_RANKS, TALENT_REQUIRES, TALENT_REQUIRES_RANK = 4, 13, 16


def build_talents(source, out, icon_id):
    """The Demon Hunter's talent trees (patch_talents.py) in Talent.dbc and TalentTab.dbc."""
    tabs = Dbc(source / 'TalentTab.dbc', TALENT_TAB_FIELDS)
    talents = Dbc(source / 'Talent.dbc', TALENT_FIELDS)
    for tab_id, name, order, icon, class_mask in patch_talents.TABS:
        row = list(tabs.rows[TALENT_TAB_TEMPLATE])
        row[0] = tab_id
        row[TAB_NAME:TAB_NAME + 16] = [tabs.add_string(name)] + [0] * 15
        row[TAB_ICON] = icon_id[icon]
        row[TAB_CLASS_MASK] = class_mask
        row[TAB_PET_MASK] = 0
        row[TAB_ORDER] = order
        owner = 'DemonHunter' if class_mask == patch_talents.TALENT_CLASS_MASK else 'Monk'
        row[TAB_BACKGROUND] = tabs.add_string(f'{owner}{name}')     # no art: the Classless window brings its own
        tabs.rows[tab_id] = tuple(row)
    for talent_id, tab_id, tier, column, ranks, requires in patch_talents.talents():
        row = [0] * TALENT_FIELDS
        row[:4] = [talent_id, tab_id, tier, column]
        row[TALENT_RANKS:TALENT_RANKS + len(ranks)] = ranks
        row[TALENT_REQUIRES] = requires     # its first rank (TALENT_REQUIRES_RANK 0) is enough
        talents.rows[talent_id] = tuple(row)
    tabs.save(out / 'TalentTab.dbc')
    talents.save(out / 'Talent.dbc')
    return tabs, talents


# Effects and auras whose MiscValue is a power type (energize, drain, burn; power regen, maximum power).
POWER_EFFECTS = (8, 30, 62, 137)
POWER_AURAS = (24, 35, 85, 110, 132)
POWER_RUNIC_POWER, POWER_RAGE = 6, 1


def convert_runic_power(spells):
    """Emberforge has no Runic Power: every spell costing it costs Rage (the same tenths), every effect giving,
    taking or raising it does so to Rage, and every name, rank, description and tooltip says Rage. The server does
    the same to its own copy (hero_resources.cpp, titan_runic_power_to_rage)."""
    pattern = re.compile(r'runic power', re.I)
    effect, aura, misc = (EFFECT_FIELDS[name][0] for name in ('Effect', 'Aura', 'MiscValue'))
    converted = 0
    for key, row in spells.rows.items():
        row = list(row)
        changed = False
        if row[FIELDS['PowerType']] == POWER_RUNIC_POWER:
            row[FIELDS['PowerType']] = POWER_RAGE
            changed = True
        for n in range(3):
            if row[misc + n] == POWER_RUNIC_POWER and (row[effect + n] in POWER_EFFECTS
                                                      or (row[effect + n] == 6 and row[aura + n] in POWER_AURAS)):
                row[misc + n] = POWER_RAGE
                changed = True
        for base in (NAME, RANK, DESCRIPTION, TOOLTIP):
            if row[base] and pattern.search(spells.string(row[base])):
                row[base] = spells.add_string(pattern.sub('Rage', spells.string(row[base])))
                changed = True
        if changed:
            spells.rows[key] = tuple(row)
            converted += 1
    return converted


def drop_client_rune_costs(spells):
    """The client leaves a rune cost to the server: the 3.3.5 client only recharges a real Death Knight's runes for
    casting, so a Hero's rune spells stayed refused ("Not enough runes") after their runes were spent, though the
    server had them ready again and the rune bar showed them (hero_runes, src/hero_resources.cpp, sends their
    state). Without a rune cost the client lets the cast through, and the server, whose copy keeps the cost, checks
    the runes and spends them. Our own spells (SPELLS, also in spell_dbc) have none."""
    own = {spell['id'] for spell in SPELLS}
    dropped = {}
    for key, row in spells.rows.items():
        if row[FIELDS['RuneCostID']] and key not in own:
            dropped[key] = row[FIELDS['RuneCostID']]
            row = list(row)
            row[FIELDS['RuneCostID']] = 0
            spells.rows[key] = tuple(row)
    return dropped


# Spell.dbc columns of what a spell consumes or needs to hold: Totem[2], Reagent[8], ReagentCount[8], TotemCategory[2].
REAGENT_COLUMNS = list(range(50, 68)) + [222, 223]
# Spell families of no class: generic, events, potions, pets, and the two-spell one.
NON_CLASS_FAMILIES = {0, 1, 12, 13, 17}


def drop_class_reagents(spells):
    """Class abilities need no reagents, tools or totems (Rune of Portals, Soul Shards, a Fire Totem...): a Hero has
    every class's. Professions keep theirs (their spells have no class family). The server does the same to its
    copy (hero_resources.cpp, titan_runic_power_to_rage)."""
    dropped = 0
    for key, row in spells.rows.items():
        if row[FIELDS['SpellFamilyName']] in NON_CLASS_FAMILIES or not any(row[c] for c in REAGENT_COLUMNS):
            continue
        row = list(row)
        for column in REAGENT_COLUMNS:
            row[column] = 0
        spells.rows[key] = tuple(row)
        dropped += 1
    return dropped


SPELLFAMILY_WARRIOR, SPELLFAMILY_DEATHKNIGHT = 4, 15
STANCES_COLUMNS = (12, 13)                          # Stances (a 64-bit mask)
UNHOLY_PRESENCE, UNHOLY_PRESENCE_GCD_EFFECT = 48265, 1    # its effect 2: -0.5 sec GCD on the masked spells
DK_GCD, DK_UNHOLY_GCD = 1500, 1000


MANA, MANA_COLUMNS = 0, (42, 43, 204)              # PowerType; ManaCost, ManaCostPerlevel, ManaCostPercentage


MANA_SHARE_PCT, HEAL_MANA_SHARE_PCT = 35, 50       # src/hero_resources.cpp: the same
TARGET_UNIT_CASTER, EFFECT_APPLY_AURA = 1, 6
SHARE_HEAL_EFFECTS = {10, 67, 136}                  # heal, heal max health, heal pct
SHARE_HEAL_AURAS = {8, 69}                          # periodic heal, school absorb


def mana_share(cost, pct=MANA_SHARE_PCT):
    """A share of a mana cost, rounded half up (as the server's ManaShare, src/hero_resources.cpp)."""
    return (cost * pct + 50) // 100


def is_heal(row):
    """A heal (as the server's IsHealSpell): not passive, an effect healing or shielding someone besides the caster."""
    if row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE:
        return False
    effect, aura, target = (EFFECT_FIELDS[name][0] for name in ('Effect', 'Aura', 'TargetA'))
    for n in range(3):
        if row[target + n] == TARGET_UNIT_CASTER:
            continue
        if row[effect + n] in SHARE_HEAL_EFFECTS:
            return True
        if row[effect + n] == EFFECT_APPLY_AURA and row[aura + n] in SHARE_HEAL_AURAS:
            return True
    return False


def reduce_mana_costs(spells):
    """Every mana cost at 35% of the game's, a heal's at 50%: the server cuts its copy at load (hero_resources.cpp),
    our own spells' spell_dbc rows included, so this runs after write_sql (their rows there keep the full cost)."""
    reduced = 0
    for key, row in spells.rows.items():
        if row[FIELDS['PowerType']] != MANA or not any(row[c] for c in MANA_COLUMNS):
            continue
        pct = HEAL_MANA_SHARE_PCT if is_heal(row) else MANA_SHARE_PCT
        row = list(row)
        for column in MANA_COLUMNS:
            row[column] = mana_share(row[column], pct)
        spells.rows[key] = tuple(row)
        reduced += 1
    return reduced


DAMAGE_EFFECTS = {2, 9, 17, 31, 58, 121}     # school damage, health leech, the weapon damages
HEAL_EFFECTS = {10, 67, 136}                 # heal, heal max health, heal pct
DAMAGE_AURAS, HEAL_AURAS = {3, 53, 89}, {8}  # periodic damage, leech, damage percent; periodic heal


def cast_share(time):
    """65% of a cast time, rounded half up (as the server's FasterCast, src/hero_resources.cpp)."""
    return (time * 65 + 50) // 100


def faster_damage_casts(spells, source, out):
    """Damage spells cast 35% faster, heals keep theirs: a class's spell (or one of our own of a class's family), not
    passive, with a cast time, dealing damage (directly, by weapon or over time) and healing nobody. Each cast time
    used gets a copy at 65% in SpellCastTimes.dbc. The server does the same at load (hero_resources.cpp,
    IsHeroDamageCast), so this runs after write_sql (spell_dbc rows keep the game's cast time)."""
    times = Dbc(source / 'SpellCastTimes.dbc', 4)
    lines = {key: row[1] for key, row in Dbc(source / 'SkillLine.dbc', 56).rows.items()}
    class_spells = {row[2] for row in Dbc(source / 'SkillLineAbility.dbc', 14).rows.values()
                    if lines.get(row[1]) == SKILL_CATEGORY_CLASS}
    effect, aura = EFFECT_FIELDS['Effect'][0], EFFECT_FIELDS['Aura'][0]
    faster, next_id, changed = {}, max(times.rows) + 1, 0
    for key, row in spells.rows.items():
        own = key in OWN_SPELLS and row[FIELDS['SpellFamilyName']]
        if not (own or key in class_spells) or row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE:
            continue
        index = row[FIELDS['CastingTimeIndex']]
        entry = times.rows.get(index)
        if not entry or struct.unpack('<i', struct.pack('<I', entry[1]))[0] <= 0:
            continue
        effects = [row[effect + n] for n in range(3)]
        auras = [row[aura + n] for n in range(3)]
        if any(e in HEAL_EFFECTS for e in effects) or any(a in HEAL_AURAS for a in auras):
            continue
        if not (any(e in DAMAGE_EFFECTS for e in effects) or any(a in DAMAGE_AURAS for a in auras)):
            continue
        if index not in faster:
            faster[index] = next_id
            times.rows[next_id] = (next_id, cast_share(entry[1]), entry[2], cast_share(entry[3]))
            next_id += 1
        row = list(row)
        row[FIELDS['CastingTimeIndex']] = faster[index]
        spells.rows[key] = tuple(row)
        changed += 1
    times.save(out / 'SpellCastTimes.dbc')
    return changed


SPELL_ATTR0_NOT_SHAPESHIFTED, SPELL_ATTR2_ALLOW_WHILE_NOT_SHAPESHIFTED = 0x10000, 0x80000
ENERGY, SPELLFAMILY_DRUID = 3, 7
FORM_CAT_MASK, FORM_BEARS_MASK = 1 << 0, (1 << 4) | (1 << 7)          # Cat Form; Bear and Dire Bear Form
OWN_SPELLS = range(90000, 95000)                                      # Emberforge's (the Monk's, the Demon Hunter's...)


def physical_forms(spells):
    """A Hero in Cat Form uses any class's Energy abilities (a Rogue's, a Monk's), in Bear or Dire Bear Form any
    class's Rage abilities (a Warrior's, a Death Knight's: Runic Power is Rage, convert_runic_power). Those the game
    keeps out of every form ("not while shapeshifted") are allowed in that form too, and still out of it; the others
    already work in a form. Emberforge's own that cost nothing work in every physical form. The server does the same to its copy (hero_resources.cpp, PhysicalForms)."""
    allowed = 0
    for key, row in spells.rows.items():
        family, power = row[FIELDS['SpellFamilyName']], row[FIELDS['PowerType']]
        if ((family in NON_CLASS_FAMILIES and key not in OWN_SPELLS) or family == SPELLFAMILY_DRUID
                or row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE
                or not row[FIELDS['Attributes']] & SPELL_ATTR0_NOT_SHAPESHIFTED):
            continue
        # Emberforge's own costing nothing (the Demon Hunter's Immolation Aura, Fel Rush, Fiery Brand...): every
        # physical form.
        free = key in OWN_SPELLS and power == 0 and not row[FIELDS['ManaCost']] \
            and not row[FIELDS['ManaCostPercentage']]
        if power not in (RAGE, ENERGY) and not free:
            continue
        row = list(row)
        row[STANCES_COLUMNS[0]] |= (FORM_CAT_MASK | FORM_BEARS_MASK) if free \
            else FORM_CAT_MASK if power == ENERGY else FORM_BEARS_MASK
        row[FIELDS['AttributesEx2']] |= SPELL_ATTR2_ALLOW_WHILE_NOT_SHAPESHIFTED
        spells.rows[key] = tuple(row)
        allowed += 1
    return allowed


def free_warrior_stances(spells):
    """A Hero uses a Warrior's abilities in any stance (or none): Battle Stance's Charge, Berserker Stance's
    Whirlwind... The passives keep theirs (a stance's own passive applies only in it). The server does the same to
    its copy (hero_resources.cpp, titan_runic_power_to_rage)."""
    freed = 0
    for key, row in spells.rows.items():
        if (row[FIELDS['SpellFamilyName']] != SPELLFAMILY_WARRIOR or row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE
                or not any(row[c] for c in STANCES_COLUMNS)):
            continue
        row = list(row)
        for column in STANCES_COLUMNS:
            row[column] = 0
        spells.rows[key] = tuple(row)
        freed += 1
    return freed


# Runes of Enhancement's usability (src/rune_effects.cpp): what a rune lifts the client must not refuse first. The
# server's copy loses the same rules and checks them itself, for everyone without the rune.
# Aura state rules stay (Execute, Hammer of Wrath and Kill Shot at 20% health, Deep Freeze on a frozen target, Revenge
# after a block, dodge or parry), so their buttons light up only when the cast would work: the server sends a Hero
# whose rune lifts one the state as met (rune_effects.cpp AuraStateLifts, through the core's AuraStateViewer).
CASTER_AURA_STATE, SPELL_ATTR0_ONLY_STEALTHED = 20, 0x00020000     # Overpower's state (overpower_reactive)
SPELL_ATTR0_NOT_SHAPESHIFTED = 0x00010000
RUNE_FREED = {('Ambush', 8): None,                  # the Shadow Dance rune (the Veilblade's Predator's Fury no more)
              ('Fire Blast', 3): 'form', ('Flame Shock', 11): 'form',     # Ember's Wrath: in Cat Form
              ('Frost Shock', 11): 'form',                                # Whitefang (src/runes.cpp, CatFormGate)
              ('Earth Shock', 11): 'form',                                # Ursoc's Champion (BearShockGate)
              # Their options' spells in Cat Form (spell_titan_rune_cat_cast): Phoenix Claws; Predator's Chill and
              # Clawing Cold; Moonfrost (Moonfire keeps its other forms' rule: Cat Form joins Moonkin Form).
              ('Pyroblast', 3): 'form', ('Frostbolt', 3): 'form', ('Moonfire', 7): 'cat'}
FORM_CAT_STANCE = 1 << 0


def rune_usability(spells):
    """Ambush out of Stealth, Fire Blast or a Shock in a form, Moonfire in Cat Form: allowed
    here (the server says no without the rune)."""
    freed = 0
    for key, row in spells.rows.items():
        name = spells.string(row[NAME])
        rule = (name, row[FIELDS['SpellFamilyName']])
        if rule not in RUNE_FREED or row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE:
            continue
        row = list(row)
        if RUNE_FREED[rule] is None:
            row[FIELDS['Attributes']] &= ~SPELL_ATTR0_ONLY_STEALTHED
        elif RUNE_FREED[rule] == 'form':
            row[FIELDS['Attributes']] &= ~SPELL_ATTR0_NOT_SHAPESHIFTED
        elif RUNE_FREED[rule] == 'cat':
            if not row[FIELDS['Stances']]:      # no forms of its own: any form already (adding one would need it)
                continue
            row[FIELDS['Stances']] |= FORM_CAT_STANCE
        else:
            row[RUNE_FREED[rule]] = 0
        spells.rows[key] = tuple(row)
        freed += 1
    return freed


# Overpower (7384): readied by the target's dodge as an aura state (6, unused by the game; the core's
# Unit::ProcDamageAndSpell, the server's copy: rune_effects.cpp), not a combo point, so no longer a finishing move: it
# neither needs nor spends the Hero's combo points, which a dodge used to wipe 5 sec later.
AURA_STATE_OVERPOWER = 6


def overpower_reactive(spells):
    """Every rank of Overpower (7384 first)."""
    for key, row in spells.rows.items():
        if spells.string(row[NAME]) != 'Overpower' or row[FIELDS['SpellFamilyName']] != SPELLFAMILY_WARRIOR:
            continue
        row = list(row)
        row[FIELDS['AttributesEx']] &= ~FINISHING_MOVE
        row[CASTER_AURA_STATE] = AURA_STATE_OVERPOWER
        spells.rows[key] = tuple(row)


# Talent glyphs baked into their talents (src/talent_glyphs.cpp gives a Hero who knows the talent its glyph's effect):
# each rank's tooltip ends with the glyph's line. First rank -> (glyph effect, every rank). Generated from Spell.dbc,
# Talent.dbc and TalentTab.dbc: every inscribable glyph named after a talent of its own class, less those that trade
# something away (Insect Swarm, Avenger's Shield, Blast Wave, Thunderstorm, Typhoon).
TALENT_GLYPHS = {
    13750: (56808, [13750]),   # Adrenaline Rush
    19434: (56824, [19434]),   # Aimed Shot
    44425: (63092, [44425]),   # Arcane Barrage
    12042: (56381, [12042]),   # Arcane Power
    53563: (63218, [53563]),   # Beacon of Light
    50334: (62969, [50334]),   # Berserk
    19574: (56830, [19574]),   # Bestial Wrath
    13877: (56818, [13877]),   # Blade Flurry
    46924: (63324, [46924]),   # Bladestorm
    23881: (58369, [23881]),   # Bloodthirst
    49222: (58673, [49222]),   # Bone Shield
    50796: (63304, [50796]),   # Chaos Bolt
    53209: (63065, [53209]),   # Chimera Shot
    34861: (55675, [34861]),   # Circle of Healing
    17962: (56235, [17962]),   # Conflagrate
    49158: (59307, [49158]),   # Corpse Explosion
    35395: (54927, [35395]),   # Crusader Strike
    49028: (63330, [49028]),   # Dancing Rune Weapon
    44572: (63090, [44572]),   # Deep Freeze
    20243: (58388, [20243]),   # Devastate
    47585: (63229, [47585]),   # Dispersion
    53385: (63220, [53385]),   # Divine Storm
    974: (63279, [974]),   # Earth Shield
    16166: (55452, [16166]),   # Elemental Mastery
    53301: (63066, [53301]),   # Explosive Shot
    51533: (63271, [51533]),   # Feral Spirit
    49143: (58647, [49143]),   # Frost Strike
    14278: (56814, [14278]),   # Ghostly Strike
    53595: (63219, [53595]),   # Hammer of the Righteous
    48181: (63302, [48181]),   # Haunt
    55050: (58616, [55050]),   # Heart Strike
    16511: (56807, [16511]),   # Hemorrhage
    20473: (63224, [20473]),   # Holy Shock
    49184: (63335, [49184]),   # Howling Blast
    51662: (63249, [51662]),   # Hunger For Blood
    49203: (63331, [49203]),   # Hungering Cold
    11426: (63095, [11426]),   # Ice Barrier
    12472: (56374, [12472]),   # Icy Veins
    51690: (63252, [51690]),   # Killing Spree
    12975: (58376, [12975]),   # Last Stand
    60103: (55444, [60103]),   # Lava Lash
    724: (55673, [724]),   # Lightwell
    44457: (63091, [44457]),   # Living Bomb
    59672: (63303, [59672]),   # Metamorphosis
    15407: (55687, [15407]),   # Mind Flay
    12294: (58368, [12294]),   # Mortal Strike
    1329: (63268, [1329]),   # Mutilate
    33206: (63248, [33206]),   # Pain Suppression
    47540: (63235, [47540]),   # Penance
    14185: (56819, [14185]),   # Preparation
    61295: (63273, [61295]),   # Riptide
    48982: (59327, [48982]),   # Rune Tap
    19503: (63069, [19503]),   # Scatter Shot
    20375: (54925, [20375]),   # Seal of Command
    51713: (63253, [51713]),   # Shadow Dance
    17877: (56229, [17877]),   # Shadowburn
    46968: (63325, [46968]),   # Shockwave
    63108: (56216, [63108]),   # Siphon Life
    19028: (63312, [19028]),   # Soul Link
    20711: (55685, [20711]),   # Spirit of Redemption
    31785: (54924, [31785, 33776]),   # Spiritual Attunement
    48505: (54828, [48505]),   # Starfall
    17364: (55446, [17364]),   # Stormstrike
    61336: (65243, [61336]),   # Survival Instincts
    12328: (58384, [12328]),   # Sweeping Strikes
    18562: (54824, [18562]),   # Swiftmend
    30706: (63280, [30706]),   # Totem of Wrath
    19506: (56842, [19506]),   # Trueshot Aura
    51271: (58635, [51271]),   # Unbreakable Armor
    49194: (63332, [49194]),   # Unholy Blight
    30108: (56233, [30108]),   # Unstable Affliction
    55233: (58676, [55233]),   # Vampiric Blood
    14983: (56805, [14983]),   # Vigor
    48438: (62970, [48438]),   # Wild Growth
    19386: (56848, [19386]),   # Wyvern Sting
}
GLYPH_COLOR = '|cff71d5ff'


def bake_talent_glyphs(spells):
    """Each talent rank's description gains its glyph's: 'Glyph of Vigor: Vigor grants an additional 10 maximum
    energy.' The glyph's own tokens ($s1, ${$m1/-1000}, $d) are pointed at the glyph's spell ($56805s1), the talent's
    tooltip being the one that shows them."""
    baked = 0
    for glyph, ranks in TALENT_GLYPHS.values():
        source = spells.rows.get(glyph)
        if not source:
            continue
        text = re.sub(r'\$(?![0-9{])([smdotax])(\d?)', lambda m: f'${glyph}{m.group(1)}{m.group(2)}',
                      spells.string(source[DESCRIPTION]))
        line = f'{GLYPH_COLOR}{spells.string(source[NAME])}:|r {text}'
        for rank in ranks:
            row = spells.rows.get(rank)
            if not row:
                continue
            row = list(row)
            current = spells.string(row[DESCRIPTION])
            if line in current:
                continue
            row[DESCRIPTION] = spells.add_string(f'{current}\n\n{line}' if current else line)
            spells.rows[rank] = tuple(row)
            baked += 1
    return baked


THUNDER_CLAP = (6343, 8198, 8204, 8205, 11580, 11581, 25264, 47501, 47502)
SINISTER_STRIKE = (1752, 1757, 1758, 1759, 1760, 8621, 11293, 11294, 26861, 26862, 48637, 48638)
HEARTHSTONE = 8690
BLINK = 1953
RIGHTEOUS_FURY = 25780
ELEMENTAL_MASTERY, SPELL_ATTR0_COOLDOWN_ON_EVENT = 16166, 0x02000000
NATURES_GRACE, WARLOCK_FAMILY = (16880, 61345, 61346), 5
VIGOR, VIGOR_ENERGY = 14983, 40           # +40 maximum Energy (and Glyph of Vigor's 10: 50 in all)
VITALITY = {31122: 20, 31123: 40, 61329: 60}   # Energy regenerating 20/40/60% faster (8/16/25%)
ENVENOM = (32645, 32684, 57992, 57993)     # any poison opens it (the server checks), not Deadly Poison's aura state
# Holy Nova's damage (its spells, every rank) and its heal (linked: spell_linked_spell): half of each (2026-12-28).
HOLY_NOVA = (15237, 15430, 15431, 27799, 27800, 27801, 25331, 48077, 48078,
             23455, 23458, 23459, 27803, 27804, 27805, 25329, 48075, 48076)


LAVA_LASH = 60103
SPELL_ATTR3_REQUIRES_OFF_HAND_WEAPON = 0x01000000


def lava_lash_any_weapon(spells):
    """Lava Lash with any weapon, as Stormstrike: a two-hander, or one weapon and a shield (no off-hand weapon
    needed; it strikes with the main hand). The server does the same (hero_resources.cpp,
    titan_runic_power_to_rage)."""
    row = list(spells.rows[LAVA_LASH])
    row[FIELDS['AttributesEx3']] &= ~SPELL_ATTR3_REQUIRES_OFF_HAND_WEAPON
    row[FIELDS['EquippedItemInventoryTypeMask']] = 0
    spells.rows[LAVA_LASH] = tuple(row)


DAGGER, FIST_WEAPON = 1 << 15, 1 << 13


def dagger_or_fist(spells):
    """A dagger ability (not a passive: Dagger Specialization stays the dagger's) takes a fist weapon too. The server
    does the same (hero_resources.cpp, DaggerOrFist) and wants either in the main hand (titan_main_hand_daggers);
    ItemSubClass.dbc's names make the requirement "Requires Fist Weapon, Dagger in Main Hand" (patch_items.py)."""
    for key, row in spells.rows.items():
        if (row[FIELDS['EquippedItemClass']] == ITEM_CLASS_WEAPON and row[FIELDS['EquippedItemSubClassMask']] == DAGGER
                and not row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE):
            row = list(row)
            row[FIELDS['EquippedItemSubClassMask']] = DAGGER | FIST_WEAPON
            spells.rows[key] = tuple(row)


# Any mount anywhere (the server: src/mount_anywhere.cpp): a flying mount loses SPELL_ATTR4_ONLY_FLYING_AREAS, by
# which the client refused it outside Outland and Northrend ("You can't use that here"); it is then a ground mount
# there, the server not letting it fly.
SPELL_ATTR4_ONLY_FLYING_AREAS = 0x04000000
SPELL_EFFECT_APPLY_AURA, SPELL_AURA_MOUNTED = 6, 78


def clear_mount_flying_areas(spells):
    cleared = 0
    for spell_id, row in list(spells.rows.items()):
        if not row[FIELDS['AttributesEx4']] & SPELL_ATTR4_ONLY_FLYING_AREAS:
            continue
        if not any(row[71 + k] == SPELL_EFFECT_APPLY_AURA and row[95 + k] == SPELL_AURA_MOUNTED for k in range(3)):
            continue
        row = list(row)
        row[FIELDS['AttributesEx4']] &= ~SPELL_ATTR4_ONLY_FLYING_AREAS
        spells.rows[spell_id] = tuple(row)
        cleared += 1
    return cleared


# Ranged weapon ranges (SpellRange.dbc, flagged ranged: the client refuses a shot inside melee range, "Target too
# close") -> the same reach unflagged; Auto Shot, Shoot, Throw and the wand's Shoot.
POINT_BLANK_RANGES = {114: 35, 74: 4, 155: 36}
RANGED_WEAPON_SPELLS = {75, 3018, 2764, 5019}


def point_blank(spells):
    """No dead zone: a Hero's shots (the Hunter's, Auto Shot, Shoot, Throw) can be fired at a target in melee range.
    The server does the same (hero_resources.cpp, PointBlank)."""
    changed = 0
    for key, row in spells.rows.items():
        if row[FIELDS['RangeIndex']] not in POINT_BLANK_RANGES or (
                row[FIELDS['SpellFamilyName']] in NON_CLASS_FAMILIES and key not in OWN_SPELLS
                and key not in RANGED_WEAPON_SPELLS):
            continue
        row = list(row)
        row[FIELDS['RangeIndex']] = POINT_BLANK_RANGES[row[FIELDS['RangeIndex']]]
        spells.rows[key] = tuple(row)
        changed += 1
    return changed


WRECKING_CREW = (46867, 56611, 56612, 56613, 56614, 57518, 57519, 57520, 57521, 57522)


def hero_tuning(spells):
    """Thunder Clap (every rank) costs 10 Rage, not 20; Sinister Strike 30 Energy, not 45; the Hearthstone cools down
    in 5 minutes, not 30. Blink keeps its 15 second cooldown but leaves category 44: it shared it with Sprint and Dash,
    so a Hero who sprinted saw Blink greyed for their 3 minutes. The server does the same (hero_resources.cpp,
    titan_runic_power_to_rage)."""
    for spell_id, changes in [(rank, {'ManaCost': 100}) for rank in THUNDER_CLAP] + \
            [(rank, {'ManaCost': 30}) for rank in SINISTER_STRIKE] + \
            [(HEARTHSTONE, {'CategoryRecoveryTime': 5 * 60 * 1000})] + \
            [(BLINK, {'Category': 0, 'RecoveryTime': 15 * 1000, 'CategoryRecoveryTime': 0})]:
        row = list(spells.rows[spell_id])
        for name, value in changes.items():
            row[FIELDS[name]] = value
        spells.rows[spell_id] = tuple(row)
    # Vigor: 40 more maximum Energy, not 10 (50 with its glyph's 10, which a Hero holds with it). The server does the
    # same (hero_resources.cpp); its tooltip reads the value ($s1).
    row = list(spells.rows[VIGOR])
    row[EFFECT_FIELDS['BasePoints'][0]] = VIGOR_ENERGY - 1
    spells.rows[VIGOR] = tuple(row)
    # Vitality (the Rogue's): Energy 20/40/60% faster, not 8/16/25% (the Spectral Blade's Phantom Rush's place).
    for rank, pct in VITALITY.items():
        row = list(spells.rows[rank])
        row[EFFECT_FIELDS['BasePoints'][0]] = pct - 1
        spells.rows[rank] = tuple(row)
    # Wrecking Crew's Enrage raises Physical damage only (its aura's school mask): its talent and buff text say so
    # (they read "all damage").
    for spell_id in WRECKING_CREW:
        row = list(spells.rows[spell_id])
        text = spells.string(row[DESCRIPTION])
        if 'increasing all damage caused' in text:
            row[DESCRIPTION] = spells.add_string(text.replace('increasing all damage caused',
                                                              'increasing Physical damage caused'))
            spells.rows[spell_id] = tuple(row)
    # Elemental Mastery's cooldown starts as it is cast (not once its instant cast is used: unused, it stayed unusable).
    row = list(spells.rows[ELEMENTAL_MASTERY])
    row[FIELDS['Attributes']] &= ~SPELL_ATTR0_COOLDOWN_ON_EVENT
    spells.rows[ELEMENTAL_MASTERY] = tuple(row)
    # The Warlock's Death Coil is Mortal Coil (its later name): the Death Knight's shares its name, and the game and
    # Wildcard (its reroll blacklist, its lists) tell abilities apart by name. hero_resources.cpp renames it too.
    for key, row in list(spells.rows.items()):
        if row[FIELDS['SpellFamilyName']] == WARLOCK_FAMILY and spells.string(row[NAME]) == 'Death Coil':
            row = list(row)
            row[NAME] = spells.add_string('Mortal Coil')
            spells.rows[key] = tuple(row)
    # Nature's Grace: any of the Hero's Nature or Arcane spells (hero_class.sql's spell_proc row), not only the
    # Druid's.
    for rank in NATURES_GRACE:
        row = list(spells.rows[rank])
        row[DESCRIPTION] = spells.add_string(
            'Your non-periodic critical strikes with Nature and Arcane spells (any class\'s) have a $h% chance to '
            'grace you with a blessing of nature, increasing your spell casting speed by $16886s1% for $16886d.')
        spells.rows[rank] = tuple(row)
    # Righteous Fury: more threat from every ability and attack, not only Holy spells (hero_resources.cpp).
    row = list(spells.rows[RIGHTEOUS_FURY])
    row[EFFECT_FIELDS['MiscValue'][0]] = ALL_SCHOOLS
    row[DESCRIPTION] = spells.add_string(
        'Increases the threat generated by all of your abilities and attacks by $s1%.  Lasts $d.')
    spells.rows[RIGHTEOUS_FURY] = tuple(row)
    # Envenom on a target with any of the Hero's poisons (hero_equipment.cpp checks): no aura state needed.
    for rank in ENVENOM:
        row = list(spells.rows[rank])
        row[FIELDS['TargetAuraState']] = 0
        spells.rows[rank] = tuple(row)
    # Holy Nova: half its damage and half its healing, every rank (the server halves what lands, spell power's part
    # too: hero_resources.cpp, titan_hero_damage_tuning); the tooltip's numbers ($s1, $23455s1) halved here.
    for rank in HOLY_NOVA:
        row = list(spells.rows[rank])
        base, die = EFFECT_FIELDS['BasePoints'][0], EFFECT_FIELDS['DieSides'][0]
        low = row[base] + 1
        high = row[base] + max(1, row[die])
        row[base] = round(low / 2) - 1
        row[die] = max(1, round(high / 2) - row[base])
        per_level = EFFECT_FIELDS['RealPointsPerLevel'][0]
        row[per_level] = raw(struct.unpack('<f', struct.pack('<I', row[per_level]))[0] / 2)
        spells.rows[rank] = tuple(row)


# The caster forms' balance (caster_forms): Furor's ranks, Shadowform, Improved Shadowform's ranks, Moonkin Form.
FUROR = (17056, 17058, 17059, 17060, 17061)
FUROR_INTELLECT_PER_RANK = 1
SHADOWFORM, SHADOWFORM_SHADOW_DAMAGE = 15473, 20
IMPROVED_SHADOWFORM = (47569, 47570)
IMPROVED_SHADOWFORM_SPELL_DAMAGE_PER_RANK = 4
MOONKIN_FORM = 24858
FORM_SHADOW = 0x1C
SPELL_EFFECT_APPLY_AURA, SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, TARGET_UNIT_CASTER = 6, 79, 1
MAGIC_SCHOOLS = 126


def caster_forms(spells):
    """Furor raises Intellect in Moonkin Form by 1% a rank (5% at 5/5, was 10%); Moonkin Form's armor counts on cloth
    and leather pieces only (the server's titan_hero_item_armor, as for the bear forms); Shadowform raises Shadow
    damage by 20% (was 15%); Improved Shadowform works in Shadowform only and also raises every magic school's damage
    by 4% a rank (its third effect). The server does the same (hero_resources.cpp)."""
    def set_points(row, n, amount):
        row[EFFECT_FIELDS['BasePoints'][0] + n] = (amount - 1) & 0xFFFFFFFF
        row[EFFECT_FIELDS['DieSides'][0] + n] = 1
        row[EFFECT_FIELDS['RealPointsPerLevel'][0] + n] = 0

    for rank, spell_id in enumerate(FUROR, 1):
        row = list(spells.rows[spell_id])
        set_points(row, 1, rank * FUROR_INTELLECT_PER_RANK)
        spells.rows[spell_id] = tuple(row)
    row = list(spells.rows[SHADOWFORM])
    set_points(row, 1, SHADOWFORM_SHADOW_DAMAGE)
    spells.rows[SHADOWFORM] = tuple(row)
    for rank, spell_id in enumerate(IMPROVED_SHADOWFORM, 1):
        row = list(spells.rows[spell_id])
        row[FIELDS['Stances']] = 1 << (FORM_SHADOW - 1)
        row[EFFECT_FIELDS['Effect'][0] + 2] = SPELL_EFFECT_APPLY_AURA
        row[EFFECT_FIELDS['Aura'][0] + 2] = SPELL_AURA_MOD_DAMAGE_PERCENT_DONE
        row[EFFECT_FIELDS['MiscValue'][0] + 2] = MAGIC_SCHOOLS
        row[EFFECT_FIELDS['TargetA'][0] + 2] = TARGET_UNIT_CASTER
        set_points(row, 2, rank * IMPROVED_SHADOWFORM_SPELL_DAMAGE_PER_RANK)
        row[DESCRIPTION] = spells.add_string(
            'While in Shadowform, increases the damage of all your spells by $s3%, your Fade ability has a $s1% chance '
            'to remove all movement impairing effects, and casting or channeling time lost when damaged is reduced by '
            '$s2% when casting any Shadow spell.')
        spells.rows[spell_id] = tuple(row)
    row = list(spells.rows[MOONKIN_FORM])
    text = spells.string(row[DESCRIPTION])
    assert 'armor contribution from items' in text
    row[DESCRIPTION] = spells.add_string(text.replace('armor contribution from items',
                                                      'armor contribution from cloth and leather items'))
    spells.rows[MOONKIN_FORM] = tuple(row)


# Class buffs last 30 min (buff_durations): SpellDuration.dbc's 30 min, the shortest and longest they may last
# before, the longest cooldown, the effects (an aura, on the caster or a party or raid) and targets (the caster or
# friends) that make one, and the spells that would pass but are no buffs (Feign Death, Lesser Invisibility, a QA
# spell).
BUFF_DURATION_INDEX = 30
BUFF_SHORTEST_MS, BUFF_LONGEST_MS, BUFF_MOST_COOLDOWN_MS = 2 * 60 * 1000, 60 * 60 * 1000, 30 * 1000
BUFF_EFFECTS = {6, 35, 65, 119, 128}
BUFF_TARGETS = {1, 20, 21, 25, 30, 31, 33, 37, 45, 56, 57, 61}
NOT_BUFFS = {5384, 7870, 45659}
SKILL_CATEGORY_CLASS = 7


def buff_durations(spells, source):
    """Class buffs last 30 min: a spell of a class's skill line, not passive, lasting 2 min to an hour, at most a
    30 sec cooldown, every effect an aura on the caster or friends (Battle Shout, Horn of Winter, Mage Armor, Power
    Word: Fortitude, the Blessings, Gift of the Wild...). The server does the same (hero_resources.cpp,
    IsClassBuff)."""
    durations = {key: row[1] for key, row in Dbc(source / 'SpellDuration.dbc', 4).rows.items()}
    lines = {key: row[1] for key, row in Dbc(source / 'SkillLine.dbc', 56).rows.items()}
    class_spells = {row[2] for row in Dbc(source / 'SkillLineAbility.dbc', 14).rows.values()
                    if lines.get(row[1]) == SKILL_CATEGORY_CLASS}
    effect_column, target_column = EFFECT_FIELDS['Effect'][0], EFFECT_FIELDS['TargetA'][0]
    changed = 0
    for key in sorted(class_spells - NOT_BUFFS):
        row = spells.rows.get(key)
        if not row or row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE:
            continue
        duration = durations.get(row[FIELDS['DurationIndex']], 0)
        if not BUFF_SHORTEST_MS <= duration <= BUFF_LONGEST_MS \
                or max(row[FIELDS['RecoveryTime']], row[FIELDS['CategoryRecoveryTime']]) > BUFF_MOST_COOLDOWN_MS:
            continue
        effects = [n for n in range(3) if row[effect_column + n]]
        if not effects or any(row[effect_column + n] not in BUFF_EFFECTS
                              or row[target_column + n] not in BUFF_TARGETS for n in effects):
            continue
        row = list(row)
        row[FIELDS['DurationIndex']] = BUFF_DURATION_INDEX
        spells.rows[key] = tuple(row)
        changed += 1
    return changed


def unholy_presence_gcd(spells):
    """Unholy Presence takes 0.5 sec off the Death Knight's global cooldown with a spell modifier, which the client
    applies only to its own class's spells (ChrClasses' SpellClassSet: a Hero is a Paladin), so it kept a Hero's
    Death Knight abilities at 1.5 sec and held the cast back. The client's copy of each ability the presence covers
    starts a 1 sec global cooldown; the server keeps 1.5 sec, 1 sec in Unholy Presence, and its spell queue
    (SpellQueue.Window) holds a press that comes early."""
    presence = spells.rows[UNHOLY_PRESENCE]
    mask = [presence[CLASS_MASK + UNHOLY_PRESENCE_GCD_EFFECT * 3 + k] for k in range(3)]
    flags = ('SpellFamilyFlags0', 'SpellFamilyFlags1', 'SpellFamilyFlags2')
    changed = 0
    for key, row in spells.rows.items():
        if (row[FIELDS['SpellFamilyName']] != SPELLFAMILY_DEATHKNIGHT or row[FIELDS['StartRecoveryTime']] != DK_GCD
                or row[FIELDS['Attributes']] & SPELL_ATTR0_PASSIVE
                or not any(row[FIELDS[name]] & bits for name, bits in zip(flags, mask))):
            continue
        row = list(row)
        row[FIELDS['StartRecoveryTime']] = DK_UNHOLY_GCD
        spells.rows[key] = tuple(row)
        changed += 1
    return changed


FINISHERS_LUA = HERE / 'AddOns' / 'Emberforge_Resources' / 'ComboFinishers.lua'
# Finishers by their spell attributes (AttributesEx: finishing move, damage or duration).
FINISHING_MOVE = 0x00100000 | 0x00400000
# Ours spend combo points in their scripts (src/demon_hunter.cpp, src/monk.cpp), without the attribute.
CUSTOM_FINISHERS = ['Soul Cleave', 'Spirit Bomb', 'Spinning Crane Kick']
# Not finishers for a Hero though a spell of the name is (an NPC's Overpower): the Hero's is readied by a dodge.
NOT_FINISHERS = {'Overpower', 'Test Overpower'}


def write_finishers(spells):
    """The names of the spells that need a combo point, for Emberforge_Resources (Combo.lua): it dims their action
    buttons while the Hero has none, which the client does not know for a Hero."""
    names = set(CUSTOM_FINISHERS)
    for row in spells.rows.values():
        if row[FIELDS['AttributesEx']] & FINISHING_MOVE and row[NAME]:
            names.add(spells.string(row[NAME]))
    lines = ['-- Generated by client-patch/patch_spells.py (write_finishers): the spells that need a combo point,',
             '-- by name. Do not edit by hand.',
             'EmberforgeComboFinishers = {']
    names -= NOT_FINISHERS
    lines += [f'    ["{name}"] = true,' for name in sorted(names) if '"' not in name and '\\' not in name]
    lines.append('}')
    FINISHERS_LUA.write_text('\n'.join(lines) + '\n')


RUNE_COSTS_LUA = HERE / 'AddOns' / 'Emberforge_Resources' / 'RuneCosts.lua'


def write_rune_costs(source, dropped):
    """The costs the client no longer has, for Emberforge_Resources: it dims a rune spell's action button while its
    runes are not ready and lists them on its tooltip. From SpellRuneCost.dbc: blood, unholy, frost."""
    path = source / 'SpellRuneCost.dbc'
    if not path.exists():
        print(f'{path} missing: {RUNE_COSTS_LUA.name} left as it is')
        return
    data = path.read_bytes()
    count, _, size = struct.unpack_from('<4x3I', data)
    costs = {}
    for i in range(count):
        cost_id, blood, unholy, frost, _ = struct.unpack_from('<5I', data, 20 + i * size)
        costs[cost_id] = (blood, unholy, frost)
    lines = ['-- Generated by client-patch/patch_spells.py (write_rune_costs) from the client\'s SpellRuneCost.dbc:',
             '-- the rune costs the client patch takes out of Spell.dbc (the server checks them).',
             '-- Spell id = { blood, unholy, frost }. Do not edit by hand.',
             'EmberforgeRuneCosts = {']
    for spell_id in sorted(dropped):
        cost = costs.get(dropped[spell_id])
        if cost and any(cost):
            lines.append(f'    [{spell_id}] = {{ {cost[0]}, {cost[1]}, {cost[2]} }},')
    lines.append('}')
    RUNE_COSTS_LUA.write_text('\n'.join(lines) + '\n')


def sql_columns():
    """spell_dbc's columns and their types, from the base schema."""
    schema = (HERE.parents[2] / 'data' / 'sql' / 'base' / 'db_world' / 'spell_dbc.sql').read_text()
    table = schema[schema.index('CREATE TABLE `spell_dbc`'):]
    return re.findall(r'^\s+`(\w+)` (\w+)( unsigned)?', table[:table.index('PRIMARY KEY')], re.M)


def sql_text_limits():
    """spell_dbc's varchar columns' lengths, by column index: a longer text fails the server's import."""
    schema = (HERE.parents[2] / 'data' / 'sql' / 'base' / 'db_world' / 'spell_dbc.sql').read_text()
    table = schema[schema.index('CREATE TABLE `spell_dbc`'):]
    columns = re.findall(r'^\s+`\w+` (\w+)(?:\((\d+)\))?', table[:table.index('PRIMARY KEY')], re.M)
    return {i: int(size) for i, (kind, size) in enumerate(columns) if kind == 'varchar' and size}


def talent_sql(tabs, talents):
    """`talenttab_dbc` and `talent_dbc` rows of the Demon Hunter's trees."""
    tab_ids = [tab[0] for tab in patch_talents.TABS]
    talent_ids = [talent[0] for talent in patch_talents.talents()]
    lines = ['', '-- The Demon Hunter\'s talent trees (patch_talents.py). Never delete a talent players have.',
             f'DELETE FROM `talenttab_dbc` WHERE `ID` IN ({", ".join(map(str, tab_ids))});',
             'INSERT INTO `talenttab_dbc` VALUES']
    values = []
    for tab_id in tab_ids:
        row = tabs.rows[tab_id]
        names = ["'" + tabs.string(row[TAB_NAME]) + "'"] + ["''"] * 15
        values.append('(' + ','.join([str(row[0])] + names + [str(v) for v in row[17:TAB_BACKGROUND]]
                                     + ["'" + tabs.string(row[TAB_BACKGROUND]) + "'"]) + ')')
    lines.append(',\n'.join(values) + ';')
    lines += [f'DELETE FROM `talent_dbc` WHERE `ID` IN ({", ".join(map(str, talent_ids))});',
              'INSERT INTO `talent_dbc` VALUES']
    lines.append(',\n'.join('(' + ','.join(map(str, talents.rows[talent_id])) + ')' for talent_id in talent_ids)
                 + ';')
    return lines


def write_sql(spells, path, talent_lines=()):
    columns = sql_columns()
    if len(columns) != SPELL_FIELDS:
        raise ValueError(f'spell_dbc has {len(columns)} columns, expected {SPELL_FIELDS}')
    ids = ', '.join(str(spell['id']) for spell in SPELLS)
    lines = ['-- Emberforge spells (Demon Hunter): written by client-patch/patch_spells.py --sql, which also',
             '-- puts the same rows in the client patch. Edit the definitions there, not this file.',
             f'DELETE FROM `spell_dbc` WHERE `ID` IN ({ids});',
             'INSERT INTO `spell_dbc` VALUES']
    values = []
    limits = sql_text_limits()
    too_long = [f"{spell['id']} column {columns[c][0]}: {len(spells.string(spells.rows[spell['id']][c]))} > {size}"
                for spell in SPELLS for c, size in limits.items()
                if c in STRING_COLUMNS and len(spells.string(spells.rows[spell['id']][c])) > size]
    if too_long:
        raise ValueError('texts too long for spell_dbc (the server would refuse the import):\n  '
                         + '\n  '.join(too_long))
    for spell in SPELLS:
        row = spells.rows[spell['id']]
        out = []
        for column, ((_, kind, unsigned), value) in enumerate(zip(columns, row)):
            if column in STRING_COLUMNS:
                out.append("'" + spells.string(value).replace('\\', '\\\\').replace("'", "''")
                           .replace('\r', '\\r').replace('\n', '\\n') + "'"
                           if value else "''")
            elif kind == 'float':
                out.append(repr(round(struct.unpack('<f', struct.pack('<I', value))[0], 6)))
            elif unsigned or value < 0x80000000:
                out.append(str(value))
            else:
                out.append(str(value - 0x100000000))
        values.append('(' + ','.join(out) + ')')
    lines.append(',\n'.join(values) + ';')
    lines += talent_lines
    lines += patch_ranks.sql(RANK_CHAINS)
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    args = sys.argv[1:]
    sql = None
    if '--sql' in args:
        sql = args[args.index('--sql') + 1]
        del args[args.index('--sql'):args.index('--sql') + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    source, out = Path(args[0]), Path(args[1])
    out.mkdir(parents=True, exist_ok=True)

    icons = Dbc(source / 'SpellIcon.dbc', ICON_FIELDS)
    icon_id = icon_ids(icons)
    icons.save(out / 'SpellIcon.dbc')

    build_sounds(source, out)
    build_visuals(source, out)
    build_chain_effects(source, out)
    build_animations(source, out)
    spells = Dbc(source / 'Spell.dbc', SPELL_FIELDS)
    build_spells(spells, icon_id)
    renamed = convert_runic_power(spells)
    runes = drop_client_rune_costs(spells)
    write_rune_costs(source, runes)
    reagents = drop_class_reagents(spells)
    stances = free_warrior_stances(spells)
    forms = physical_forms(spells)
    rune_usability(spells)
    hero_tuning(spells)
    caster_forms(spells)
    point_blank(spells)
    lava_lash_any_weapon(spells)
    dagger_or_fist(spells)
    mounts = clear_mount_flying_areas(spells)
    buffs = buff_durations(spells, source)
    overpower_reactive(spells)
    bake_talent_glyphs(spells)
    # unholy_presence_gcd is no longer run: the Emberforge engine applies every class's spell modifiers on the
    # client (engine/src/spellmods.cpp), Unholy Presence's 0.5 sec off the Death Knight's global cooldown included.
    write_finishers(spells)
    # Every player ability of a cooldown category another class's shares gets one of its own (cooldown_groups.py).
    moves, groups = cooldown_groups.split(spells, source, out, [spell['id'] for spell in SPELLS])
    tabs, talents = build_talents(source, out, icon_id)
    if sql:
        write_sql(spells, sql, talent_sql(tabs, talents))
        here = Path(__file__).resolve().parent
        cooldown_groups.write_server(moves, groups, here.parent / 'src' / 'cooldown_groups.h',
                                     Path(sql).parent / 'titan_cooldown_groups.sql')
    mana = reduce_mana_costs(spells)
    faster = faster_damage_casts(spells, source, out)
    spells.save(out / 'Spell.dbc')
    print(f'Wrote {out / "Spell.dbc"} ({len(SPELLS)} spells, Runic Power turned into Rage in {renamed} spells, '
          f'rune costs left to the server in {len(runes)}, '
          f'reagents dropped from {reagents}, stances freed in {stances}, usable in Cat or Bear Form {forms}, '
          f'mana costs cut in {mana}, {faster} damage casts 35% faster, {buffs} buffs at 30 min, {mounts} flying mounts usable anywhere) '
          f'and {out / "SpellIcon.dbc"}; {len(groups)} abilities out of shared cooldown categories '
          f'({len(moves)} spells)')
    if sql:
        print(f'Wrote {sql}')


if __name__ == '__main__':
    main()
