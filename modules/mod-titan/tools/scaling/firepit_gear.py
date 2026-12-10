#!/usr/bin/env python3
"""Fireforged gear: the Firepit's spoils (src/firepit.cpp), always better than what the Hero wears.

Each spoil is made for the Hero who earned it: the slot they are weakest in, a piece some item levels above what is
there, with stats for their role. The 3.3.5 client caches an item's level, armor and damage per template, so the
pieces (the Leveling Scaled pool's slots and looks: scaled_gear.py) have a template per item level tier
(FIRST_ITEM_LEVEL, then every ITEM_LEVEL_STEP, TIERS of them), epic, soulbound on pickup, required level 10 (the
Firepit's). Stats come from a random suffix, as Leveling Scaled gear's: the same stat mixes (its suffixes 2000-2008),
their amounts scaled by the core from the template's item level and quality. A Titanforged Fireforged piece (a rare
roll) is the same piece with every stat doubled: a template of its own (its tag) and suffixes of its own (TITAN_SUFFIX,
each mix's allocations x2).

Firepit Tier II (the Depths, past wave 105): every spoil carries a Tier II suffix (TIER2_SUFFIX: the mix's stats
x TIER2_STATS; the client tags it "Firepit Tier II"), and one in five of the armor ones is a piece of the Hero's role's
tier set (TIER_SETS: eight pieces, 2/4/6 piece bonuses, the looks of a Black Temple set), a template per tier as the
other pieces' (TIER_SET_FIRST), in its ItemSet (ITEM_SET_FIRST; the bonuses' spells: client-patch/patch_tier_sets.py),
with a Titanforged piece's prismatic socket: with its effects (src/firepit.cpp) it outdoes a Titanforged one.

Modifiers: from wave 30 a spoil may carry a chance-on-hit or equip effect, from wave 90 a second (src/firepit.cpp
says how likely): the procs of the game's famous weapons and trinkets (Hand of Justice, Dragonspine Trophy,
Thunderfury, Darkmoon Cards ...) and its weapon enchantments, in the item's free random-property enchantment slots
(PROP_ENCHANTMENT_SLOT_3 and 4: the suffix uses the first three). Each is for some roles (a caster never gets a melee
proc), from some level (the Burning Crusade's from 40, Wrath's from 50: their ratings are for those levels), and a
weapon's or any piece's. Ours are SpellItemEnchantment rows (MODIFIER_FIRST on) naming the item's proc spell; the
game's own enchantments are used as they are.

Writes:
- data/sql/db-world/titan_firepit_gear.sql: the templates, the Titanforged suffixes (itemrandomsuffix_dbc) and the
  modifiers (spellitemenchantment_dbc);
- src/firepit_gear.h: the pieces, tiers and suffixes for src/firepit.cpp;
- client-patch/firepit_gear.json: the same rows for the client patch (patch_items.py, patch_scaled_gear.py).

Usage: python3 firepit_gear.py
"""

import json
import sys
from pathlib import Path

import firepit_effects as effects
import scaled_gear as scaled

HERE = Path(__file__).resolve().parent
MODULE = HERE.parent.parent
SQL = MODULE / 'data' / 'sql' / 'db-world' / 'titan_firepit_gear.sql'
HEADER = MODULE / 'src' / 'firepit_gear.h'
CLIENT = MODULE / 'client-patch' / 'firepit_gear.json'

FIRST_ITEM = 916000             # Fireforged: + piece * TIERS + tier; Titanforged: + TITAN_OFFSET
FIRST_ITEM_LEVEL, ITEM_LEVEL_STEP, TIERS = 12, 3, 37        # item levels 12-120
REQUIRED_LEVEL = 10             # the Firepit's
QUALITY_EPIC = 4
# The Firepit Ignites: Rare Fireforged pieces (waves 15 and 30), their own templates; a Titanforged piece (Epic, a rare
# roll) carries a prismatic socket (no longer doubled stats: its suffixes stay for the pieces made before).
QUALITY_RARE = 3
RARE_FIRST = 930000             # + piece * TIERS + tier
SOCKET_PRISMATIC = 14
BIND_ON_PICKUP = 1
ARMOR_FACTOR, DPS_FACTOR = 1.2, 1.25    # an epic's armor and weapon damage over a green's at the same item level
TITAN_SUFFIX = 22000            # + mix index (2000-21999 are titan_scaled_gear.sql's to clear)
TITAN_STATS = 2                 # a Titanforged piece's stats: twice a Fireforged one's
SUFFIX_GROUP = scaled.SUFFIX_GROUP
TIER2_SUFFIX = 22100            # + mix index: Firepit Tier II's suffixes, each mix's allocations x TIER2_STATS
TIER2_STATS = 1.25

# Firepit Tier II's tier sets: one a role, eight pieces, a template per piece and item level tier (TIER_SET_FIRST + set
# x 8 x TIERS + slot x TIERS + tier), in an ItemSet of their own (ITEM_SET_FIRST + set) whose bonuses are spells
# (SET_SPELL_FIRST on, three a set: 2, 4 and 6 pieces; client-patch/patch_tier_sets.py writes them). Looks: Black
# Temple and Sunwell's sets, by slot (inventory type: head, shoulders, chest/robe, wrists, hands, waist, legs, feet).
TIER_SET_FIRST = 1040000        # past Dungeon Scaled gear's copies (920000 on, made at start-up)
ITEM_SET_FIRST = 950            # the client's ItemSet.dbc ends at 901
SET_ITEM_LEVEL_MIN = 130        # a tier set piece's item level: at least this, else SET_OVER above the spoil it replaces
SET_OVER = 10
SET_SPELL_FIRST = 94715
SET_SLOTS = (1, 3, 5, 9, 10, 6, 7, 8)       # the inventory types, in set order (a cloth chest is a robe: 20)
SET_THRESHOLDS = (2, 4, 6)
ARMOR_TYPES = {'cloth': 1, 'leather': 2, 'mail': 3, 'plate': 4}
TIER_SETS = [
    # name, role (src/firepit.cpp), armor, piece names in SET_SLOTS order, displays in SET_SLOTS order
    ('Bloodied Contender', 'melee', 'plate',          # Onslaught Battlegear
     ('Helm', 'Pauldrons', 'Breastplate', 'Bracers', 'Gauntlets', 'Girdle', 'Legplates', 'Sabatons'),
     (49684, 45661, 45658, 48347, 45659, 48360, 45660, 48372)),
    ('Unbreaking Guard', 'tank', 'plate',             # Lightbringer Armor
     ('Faceguard', 'Shoulderguards', 'Chestguard', 'Wristguards', 'Handguards', 'Waistguard', 'Legguards',
      'Stompers'),
     (45684, 45884, 45683, 48314, 45685, 48355, 45686, 48366)),
    ('Brilliant Scholar', 'caster', 'cloth',          # Tempest Regalia
     ('Cowl', 'Mantle', 'Robes', 'Cuffs', 'Gloves', 'Cord', 'Leggings', 'Slippers'),
     (45449, 45126, 45119, 48316, 45121, 48354, 45122, 48365)),
    ('Unyielding Medic', 'healer', 'cloth',           # Vestments of Absolution
     ('Hood', 'Shoulderpads', 'Vestments', 'Bracers', 'Handwraps', 'Belt', 'Breeches', 'Treads'),
     (45770, 44978, 44979, 48321, 44977, 48356, 44976, 48367)),
    ('Trained Sniper', 'sniper', 'mail',              # Gronnstalker's Armor
     ('Helmet', 'Spaulders', 'Hauberk', 'Bracers', 'Gloves', 'Belt', 'Leggings', 'Boots'),
     (45680, 45682, 45678, 48315, 45679, 48353, 45681, 48364)),
]

# Modifiers. Roles: P physical (melee, tanks, hunters), C caster, H healer, T tank. Era: from level 10 (0), 40 (1),
# 50 (2). Kind: W a weapon's (chance on hit: a combat spell, its chance in percent), E any piece's (an equip spell).
MODIFIER_FIRST = 40000
COMBAT_SPELL, EQUIP_SPELL = 1, 3
MODIFIERS = [
    # The game's own weapon enchantments (id, name, roles, era, kind).
    (1900, None, 'PT', 0, 'W'), (803, None, 'PT', 0, 'W'), (1898, None, 'PT', 0, 'W'), (1894, None, 'PT', 0, 'W'),
    (1899, None, 'P', 0, 'W'), (2673, None, 'P', 1, 'W'), (3225, None, 'P', 1, 'W'), (3789, None, 'P', 2, 'W'),
    (3273, None, 'P', 2, 'W'), (3241, None, 'PT', 2, 'W'), (3368, None, 'PT', 2, 'W'), (3239, None, 'P', 2, 'W'),
    (2674, None, 'CH', 1, 'E'), (3790, None, 'C', 2, 'E'), (2791, None, 'T', 1, 'E'), (205, None, 'T', 0, 'E'),
    (1704, None, 'T', 0, 'E'), (2714, None, 'T', 1, 'E'),
    # Ours: (spell, name, roles, era, kind, chance on hit %).
    ('new', 15494, "Ironfoe's Fury", 'P', 0, 'W', 3), ('new', 21165, 'Empyrean Haste', 'P', 0, 'W', 5),
    ('new', 21992, 'Thunderfury', 'PT', 0, 'W', 6), ('new', 23605, 'Nightfall', 'PT', 0, 'W', 8),
    ('new', 15600, 'Hand of Justice', 'PT', 0, 'E', 0), ('new', 7598, "Blackhand's Breadth", 'P', 0, 'E', 0),
    ('new', 39438, 'Darkmoon Crusade', 'P', 1, 'E', 0), ('new', 34774, 'Dragonspine Trophy', 'P', 1, 'E', 0),
    ('new', 42083, 'Tsunami', 'P', 1, 'E', 0), ('new', 40475, 'Madness of the Betrayer', 'P', 1, 'E', 0),
    ('new', 39442, 'Darkmoon Wrath', 'PC', 1, 'E', 0), ('new', 57345, 'Darkmoon Greatness', 'P', 2, 'E', 0),
    ('new', 33648, 'Mirror of Truth', 'P', 2, 'E', 0), ('new', 60436, 'Grim Toll', 'P', 2, 'E', 0),
    ('new', 60313, 'Fury of the Five Flights', 'P', 2, 'E', 0), ('new', 57352, 'Darkmoon Death', 'PC', 2, 'E', 0),
    ('new', 60301, 'Meteorite Whetstone', 'P', 2, 'E', 0), ('new', 65013, 'Pyrite Infusion', 'P', 2, 'E', 0),
    ('new', 60442, "Bandit's Insignia", 'P', 2, 'E', 0), ('new', 67702, "Death's Choice", 'P', 2, 'E', 0),
    ('new', 71519, "Deathbringer's Will", 'P', 2, 'E', 0),
    ('new', 39440, 'Darkmoon Crusade', 'CH', 1, 'E', 0), ('new', 33297, "Quagmirran's Eye", 'C', 1, 'E', 0),
    ('new', 38347, 'Sextant of Unstable Currents', 'C', 1, 'E', 0),
    ('new', 34749, 'Eye of Magtheridon', 'C', 1, 'E', 0),
    ('new', 34320, "Shiffar's Nexus-Horn", 'C', 1, 'E', 0), ('new', 60490, 'Embrace of the Spider', 'CH', 2, 'E', 0),
    ('new', 60485, 'Illustration of the Dragon Soul', 'CH', 2, 'E', 0), ('new', 60473, 'Forge Ember', 'CH', 2, 'E', 0),
    ('new', 60063, 'Sundial of the Exiled', 'C', 2, 'E', 0), ('new', 60493, 'Dying Curse', 'C', 2, 'E', 0),
    ('new', 60487, 'Extract of Necromantic Power', 'C', 2, 'E', 0),
    ('new', 64714, 'Flare of the Heavens', 'C', 2, 'E', 0),
    ('new', 65007, 'Eye of the Broodmother', 'CH', 2, 'E', 0),
    ('new', 23688, 'Darkmoon Blue Dragon', 'HC', 0, 'E', 0), ('new', 60537, 'Soul of the Dead', 'HC', 2, 'E', 0),
    ('new', 60524, 'Majestic Dragon Figurine', 'H', 2, 'E', 0), ('new', 60519, 'Spark of Life', 'H', 2, 'E', 0),
    ('new', 49622, "Je'Tze's Bell", 'H', 2, 'E', 0), ('new', 33953, 'Egg of Mortal Essence', 'H', 2, 'E', 0),
    ('new', 60221, 'Essence of Gossamer', 'T', 2, 'E', 0), ('new', 45057, "Commendation of Kael'thas", 'T', 1, 'E', 0),
    ('new', 39444, 'Darkmoon Vengeance', 'T', 1, 'E', 0),
]
ROLE_BITS = {'P': 1, 'C': 2, 'H': 4, 'T': 8}


def modifiers():
    """The modifiers: (enchantment id, roles mask, era, weapon only, our row or None)."""
    out, next_id = [], MODIFIER_FIRST
    for m in MODIFIERS:
        if m[0] == 'new':
            _, spell, name, roles, era, kind, chance = m
            row = {'id': next_id, 'name': name, 'type': COMBAT_SPELL if kind == 'W' else EQUIP_SPELL,
                   'amount': chance, 'spell': spell}
            out.append((next_id, roles, era, kind == 'W', row))
            next_id += 1
        else:
            enchant, _, roles, era, kind = m
            out.append((enchant, roles, era, kind == 'W', None))
    return out


def effect_enchants():
    """The bonus effects' enchantments: one per effect and tier, naming the effect with its numbers; and the minor
    effects' (a steady stat's at MINOR_SHARE of its numbers), an Equip: line."""
    assert (effects.ENCHANT_FIRST_LEVEL, effects.ENCHANT_LEVEL_STEP, effects.ENCHANT_TIERS) == \
        (FIRST_ITEM_LEVEL, ITEM_LEVEL_STEP, TIERS)
    rows = []
    for i, effect in enumerate(effects.EFFECTS):
        for tier in range(TIERS):
            rows.append({'id': effects.ENCHANT_FIRST + i * TIERS + tier, 'type': EQUIP_SPELL, 'amount': 0,
                         'spell': effects.EQUIP_SPELL_FIRST + i,
                         'name': f'{effect[0]}: {effects.text(effect, item_level(tier))}'})
    for i, effect in enumerate(effects.EFFECTS):
        if effects.minor(effect):
            for tier in range(TIERS):
                rows.append({'id': effects.MINOR_ENCHANT_FIRST + i * TIERS + tier, 'type': EQUIP_SPELL,
                             'amount': 0, 'spell': effects.EQUIP_SPELL_FIRST + i,
                             'name': f'Equip: {effects.text(effect, item_level(tier), effects.MINOR_SHARE)}'})
    return rows


# The names: the Leveling Scaled pool's, Ember made Pyre (the tag under the name says Fireforged).
PREFIXES = {'Emberweave': 'Pyreweave', 'Emberhide': 'Pyrehide', 'Emberlink': 'Pyrelink', 'Emberforged': 'Pyreforged',
            'Ember': 'Pyre'}


def name_of(name):
    first, _, rest = name.partition(' ')
    return f'{PREFIXES[first]} {rest}'


# The Firepit's own armor set, not the Leveling Scaled pool's (the Emberforge Cache's): the Blackwing Lair sets' looks,
# fire and dragonfire, by armor and slot (inventory type: head, shoulders, chest/robe, wrists, hands, waist, legs,
# feet): cloth Nemesis Raiment, leather Bloodfang Armor, mail Dragonstalker Armor, plate Battlegear of Wrath.
FIREPIT_LOOKS = {
    'cloth': {1: 34369, 3: 34022, 20: 34014, 9: 34012, 10: 34013, 6: 34011, 7: 29857, 8: 34015},
    'leather': {1: 33743, 3: 33653, 5: 33650, 9: 31127, 10: 33651, 6: 31110, 7: 31115, 8: 31111},
    'mail': {1: 34367, 3: 34091, 5: 33667, 9: 33666, 10: 33668, 6: 33665, 7: 33672, 8: 34269},
    'plate': {1: 34215, 3: 34253, 5: 33983, 9: 33982, 10: 33984, 6: 33990, 7: 33986, 8: 33989},
}


def look_of(piece):
    """A Fireforged piece's look: its armor set's (FIREPIT_LOOKS), else the Leveling Scaled piece's."""
    return FIREPIT_LOOKS.get(piece['armor'], {}).get(piece['inventory'], piece['display'])


def item_level(tier):
    return FIRST_ITEM_LEVEL + tier * ITEM_LEVEL_STEP


def set_item_level(tier):
    """A tier set piece's item level: SET_OVER above the spoil it replaces, never under SET_ITEM_LEVEL_MIN."""
    return max(SET_ITEM_LEVEL_MIN, item_level(tier) + SET_OVER)


def build():
    pieces, _, base_suffixes = scaled.build()
    titan_offset = len(pieces) * TIERS
    templates = []
    for index, piece in enumerate(pieces):
        piece['fire_first'] = FIRST_ITEM + index * TIERS
        piece['titan_first'] = FIRST_ITEM + titan_offset + index * TIERS
        for titan in (False, True):
            first = piece['titan_first'] if titan else piece['fire_first']
            for tier in range(TIERS):
                il = item_level(tier)
                armor = 0
                if piece['armor']:
                    armor = round(scaled.ARMOR_PER_LEVEL[piece['armor']] * il * piece['share'] * ARMOR_FACTOR)
                low = high = 0
                if piece['weapon']:
                    average = (scaled.DPS_PER_LEVEL[piece['weapon']] * DPS_FACTOR * il
                               * scaled.SPEED[piece['weapon']] / 1000)
                    low = max(1, round(average * (1 - scaled.DAMAGE_SPREAD)))
                    high = max(2, round(average * (1 + scaled.DAMAGE_SPREAD)))
                for rare in ((False, True) if not titan else (False,)):
                    entry = (RARE_FIRST + index * TIERS + tier) if rare else first + tier
                    templates.append({**piece, 'display': look_of(piece), 'name': name_of(piece['name']),
                                      'entry': entry, 'item_level': il,
                                      'armor_value': armor, 'damage': (low, high),
                                      'delay': scaled.SPEED[piece['weapon']] if piece['weapon'] else 0,
                                      'quality': QUALITY_RARE if rare else QUALITY_EPIC,
                                      'socket': SOCKET_PRISMATIC if titan else 0})
    for set_index, (set_name, _, armor, names, looks) in enumerate(TIER_SETS):
        for slot, inventory in enumerate(SET_SLOTS):
            want = (20, 5) if inventory == 5 else (inventory,)
            piece = next(p for p in pieces if p['armor'] == armor and p['inventory'] in want and not p['weapon'])
            for tier in range(TIERS):
                il = set_item_level(tier)
                templates.append({**piece, 'display': looks[slot], 'name': f"{set_name}'s {names[slot]}",
                                  'entry': TIER_SET_FIRST + (set_index * len(SET_SLOTS) + slot) * TIERS + tier,
                                  'item_level': il, 'damage': (0, 0), 'delay': 0, 'quality': QUALITY_EPIC,
                                  'armor_value': round(scaled.ARMOR_PER_LEVEL[armor] * il * piece['share']
                                                       * ARMOR_FACTOR),
                                  'socket': SOCKET_PRISMATIC, 'itemset': ITEM_SET_FIRST + set_index})
    titan = [{'id': TITAN_SUFFIX + i, 'mix': x['mix'], 'name': '', 'internal': f"titanforged_{x['mix']}",
              'enchants': x['enchants'], 'alloc': [a * TITAN_STATS for a in x['alloc']]}
             for i, x in enumerate(base_suffixes)]
    titan += [{'id': TIER2_SUFFIX + i, 'mix': x['mix'], 'name': x['name'], 'internal': f"firepit_tier2_{x['mix']}",
               'enchants': x['enchants'], 'alloc': [round(a * TIER2_STATS) for a in x['alloc']]}
              for i, x in enumerate(base_suffixes)]
    return pieces, templates, base_suffixes, titan, titan_offset


def item_sets():
    """[(id, name, the first tier's pieces, the bonuses' spells, thresholds)] for ItemSet rows."""
    rows = []
    for set_index, (set_name, *_rest) in enumerate(TIER_SETS):
        first = TIER_SET_FIRST + set_index * len(SET_SLOTS) * TIERS
        rows.append((ITEM_SET_FIRST + set_index, set_name, [first + slot * TIERS for slot in range(len(SET_SLOTS))],
                     [SET_SPELL_FIRST + set_index * 4 + i for i in range(len(SET_THRESHOLDS))], SET_THRESHOLDS))
    return rows


# The server's spellitemenchantment_dbc and itemrandomsuffix_dbc hold a name of 100 characters at most (the client's
# DBC, which players read, keeps the whole text): longer, and the import fails ("Data too long").
DBC_NAME_MOST = 100


def sql_text(text):
    return "'" + text.replace("'", "''") + "'"


def write_sql(templates, titan):
    sets = [t for t in templates if 'itemset' in t]
    templates = [t for t in templates if 'itemset' not in t]
    epic = [t for t in templates if t['entry'] < RARE_FIRST]
    last = FIRST_ITEM + len(epic) - 1
    last_rare = max(t['entry'] for t in templates)
    lines = [
        '-- Generated by tools/scaling/firepit_gear.py: Fireforged gear, the Firepit\'s spoils (src/firepit.cpp).',
        '-- Do not edit by hand; see the script for how it scales.',
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {FIRST_ITEM} AND {last};',
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {RARE_FIRST} AND {last_rare};',
        '-- (SoundOverrideSubclass, AllowableClass and AllowableRace: their default, -1.)',
        'INSERT INTO `item_template` (`entry`, `class`, `subclass`, `name`, `displayid`,',
        '    `Quality`, `SellPrice`, `InventoryType`, `ItemLevel`, `RequiredLevel`,',
        '    `stackable`, `armor`, `dmg_min1`, `dmg_max1`, `delay`, `ammo_type`, `RangedModRange`, `bonding`,',
        '    `Material`, `sheath`, `MaxDurability`, `RandomSuffix`, `socketColor_1`, `VerifiedBuild`) VALUES',
    ]
    rows = []
    for t in templates:
        ranged = t['weapon'] in ('ranged', 'wand')
        ammo = scaled.AMMO_TYPE.get(t['subclass'], 0) if t['class'] == 2 else 0
        rows.append(f"({t['entry']}, {t['class']}, {t['subclass']}, {sql_text(t['name'])}, {t['display']}, "
                    f"{t['quality']}, {t['item_level'] * 4}, {t['inventory']}, {t['item_level']}, "
                    f"{REQUIRED_LEVEL}, 1, {t['armor_value']}, {t['damage'][0]}, {t['damage'][1]}, {t['delay']}, "
                    f"{ammo}, {scaled.RANGED_RANGE if ranged else 0}, {BIND_ON_PICKUP}, {t['material']}, "
                    f"{t['sheath']}, {t['durability']}, {SUFFIX_GROUP}, {t['socket']}, 0)")
    lines.append(',\n'.join(rows) + ';')
    lines += [
        '',
        "-- Firepit Tier II's tier sets: their pieces (in their ItemSet) and the sets (the bonuses' spells: the client",
        '-- patch\'s patch_tier_sets.py, in titan_demon_hunter_spells.sql).',
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {TIER_SET_FIRST} AND {max(t["entry"] for t in sets)};',
        'INSERT INTO `item_template` (`entry`, `class`, `subclass`, `name`, `displayid`,',
        '    `Quality`, `SellPrice`, `InventoryType`, `ItemLevel`, `RequiredLevel`,',
        '    `stackable`, `armor`, `bonding`, `Material`, `sheath`, `MaxDurability`, `RandomSuffix`, `itemset`,',
        '    `socketColor_1`, `VerifiedBuild`) VALUES',
        ',\n'.join(f"({t['entry']}, {t['class']}, {t['subclass']}, {sql_text(t['name'])}, {t['display']}, "
                   f"{t['quality']}, {t['item_level'] * 4}, {t['inventory']}, {t['item_level']}, {REQUIRED_LEVEL}, "
                   f"1, {t['armor_value']}, {BIND_ON_PICKUP}, {t['material']}, {t['sheath']}, {t['durability']}, "
                   f"{SUFFIX_GROUP}, {t['itemset']}, {t['socket']}, 0)" for t in sets) + ';',
        '',
        f'DELETE FROM `itemset_dbc` WHERE `ID` BETWEEN {ITEM_SET_FIRST} AND {ITEM_SET_FIRST + len(TIER_SETS) - 1};',
        'INSERT INTO `itemset_dbc` (`ID`, `Name_Lang_enUS`, `Name_Lang_Mask`, `ItemID_1`, `ItemID_2`, `ItemID_3`,',
        '    `ItemID_4`, `ItemID_5`, `ItemID_6`, `ItemID_7`, `ItemID_8`, `SetSpellID_1`, `SetSpellID_2`,',
        '    `SetSpellID_3`, `SetThreshold_1`, `SetThreshold_2`, `SetThreshold_3`) VALUES',
        ',\n'.join(f"({x[0]}, {sql_text(x[1])}, 16712190, " + ', '.join(map(str, x[2] + x[3] + list(x[4]))) + ')'
                   for x in item_sets()) + ';',
        '',
        "-- The Titanforged suffixes: each stat mix's, every stat doubled (nameless: the tag is under the item name);",
        "-- and Firepit Tier II's, each stat x TIER2_STATS (the client tags them).",
        f'DELETE FROM `itemrandomsuffix_dbc` WHERE `ID` BETWEEN {TITAN_SUFFIX} AND {TIER2_SUFFIX + 99};',
        'INSERT INTO `itemrandomsuffix_dbc` (`ID`, `Name_Lang_enUS`, `Name_Lang_Mask`, `InternalName`,',
        '    `Enchantment_1`, `Enchantment_2`, `Enchantment_3`, `Enchantment_4`, `Enchantment_5`, `AllocationPct_1`,',
        '    `AllocationPct_2`, `AllocationPct_3`, `AllocationPct_4`, `AllocationPct_5`) VALUES',
    ]
    rows = []
    for x in titan:
        e = x['enchants'] + [0] * (5 - len(x['enchants']))
        a = x['alloc'] + [0] * (5 - len(x['alloc']))
        rows.append(f"({x['id']}, {sql_text(x['name'][:DBC_NAME_MOST])}, 16712190, {sql_text(x['internal'])}, "
                    + ', '.join(map(str, e)) + ', ' + ', '.join(map(str, a)) + ')')
    lines.append(',\n'.join(rows) + ';')
    ours = [m[4] for m in modifiers() if m[4]] + effect_enchants()
    lines += [
        '',
        '-- The modifiers: famous procs as enchantments (their name is the item\'s; the client shows it on the piece),',
        '-- no longer rolled (pieces made before keep them); and the bonus effects (tools/scaling/firepit_effects.py),',
        '-- one per effect and item level tier, its words its numbers.',
        f'DELETE FROM `spellitemenchantment_dbc` WHERE `ID` BETWEEN {MODIFIER_FIRST} AND {MODIFIER_FIRST + 5999};',
        'INSERT INTO `spellitemenchantment_dbc` (`ID`, `Charges`, `Effect_1`, `EffectPointsMin_1`,',
        '    `EffectPointsMax_1`, `EffectArg_1`, `Name_Lang_enUS`, `Name_Lang_Mask`) VALUES',
        ',\n'.join(f"({x['id']}, 0, {x['type']}, {x['amount']}, {x['amount']}, {x['spell']}, "
                   f"{sql_text(x['name'][:DBC_NAME_MOST])}, "
                   "16712190)" for x in ours) + ';',
        '',
    ]
    SQL.write_text('\n'.join(lines))


def write_header(pieces, base, titan, titan_offset):
    mixes = [x['mix'] for x in base]
    lines = [
        '// Generated by tools/scaling/firepit_gear.py: Fireforged gear, the Firepit\'s spoils. Do not edit.',
        '#ifndef MOD_TITAN_FIREPIT_GEAR_H',
        '#define MOD_TITAN_FIREPIT_GEAR_H',
        '',
        '#include "Define.h"',
        '',
        'namespace FirepitGear',
        '{',
        f'    constexpr uint32 FIRST_ITEM = {FIRST_ITEM};',
        f'    constexpr uint32 TITAN_OFFSET = {titan_offset};     // a Titanforged piece: its Fireforged entry + this',
        f'    constexpr uint32 RARE_OFFSET = {RARE_FIRST - FIRST_ITEM};     // a Rare piece: its Epic entry + this',
        f'    constexpr uint32 TIERS = {TIERS};',
        f'    constexpr uint32 FIRST_ITEM_LEVEL = {FIRST_ITEM_LEVEL}, ITEM_LEVEL_STEP = {ITEM_LEVEL_STEP};',
        '',
        '    // The stat mixes (ItemRandomSuffix: Fireforged, and Titanforged, every stat doubled).',
        '    enum Mix : uint8',
        '    {',
    ]
    lines += [f'        MIX_{m.upper()},' for m in mixes]
    lines += [
        '        MAX_MIXES',
        '    };',
        f'    constexpr uint16 SUFFIX[MAX_MIXES] = {{ {", ".join(str(x["id"]) for x in base)} }};',
        '    constexpr uint16 TITAN_SUFFIX[MAX_MIXES] = {{ {} }};'.format(
            ', '.join(str(x['id']) for x in titan[:len(base)])),
        '    // Firepit Tier II\'s (the Depths): every stat x 1.25, the client\'s "Firepit Tier II" tag.',
        '    constexpr uint16 TIER2_SUFFIX[MAX_MIXES] = {{ {} }};'.format(
            ', '.join(str(x['id']) for x in titan[len(base):])),
        '',
        "    // Firepit Tier II's tier sets (TIER_SETS): a piece's template is TIER_SET_FIRST + (set x SET_PIECES"
        " + its",
        '    // slot) x TIERS + tier; the slots by inventory type in SET_INVENTORY order (a chest: any chest or robe).',
        '    enum TierSet : uint8',
        '    {',
        *[f"        SET_{name.upper().replace(' ', '_')},   // {role}, {armor}" for name, role, armor, *_ in TIER_SETS],
        '        MAX_TIER_SETS',
        '    };',
        f'    constexpr uint32 TIER_SET_FIRST = {TIER_SET_FIRST}, SET_PIECES = {len(SET_SLOTS)};',
        f'    constexpr uint32 ITEM_SET_FIRST = {ITEM_SET_FIRST};',
        f'    constexpr uint8 SET_INVENTORY[SET_PIECES] = {{ {", ".join(map(str, SET_SLOTS))} }};',
        '    constexpr char const* SET_NAMES[MAX_TIER_SETS] = {',
        *[f'        "{name}",' for name, *_ in TIER_SETS],
        '    };',
        '    constexpr uint8 SET_ARMOR[MAX_TIER_SETS] = { '
        + ', '.join(str(ARMOR_TYPES[armor]) for _, _, armor, *_ in TIER_SETS) + ' };',
        '',
        '    // A piece: its first tier\'s Fireforged template (tier t: First + t), its item class and subclass,',
        '    // inventory type and armor type (ITEM_SUBCLASS_ARMOR_CLOTH..PLATE for the armor sets, 0 otherwise).',
        '    struct Piece',
        '    {',
        '        uint32 First;',
        '        uint8 Class;',
        '        uint8 SubClass;',
        '        uint8 InventoryType;',
        '        uint8 ArmorType;',
        '    };',
        '',
        '    constexpr Piece PIECES[] = {',
    ]
    for piece in pieces:
        lines.append(f"        {{ {piece['fire_first']}, {piece['class']}, {piece['subclass']}, {piece['inventory']}, "
                     f"{piece['armor_type']} }},   // {name_of(piece['name'])}")
    lines += [
        '    };',
        '',
        '    // The modifiers (tools/scaling/firepit_gear.py MODIFIERS): an enchantment, the roles it is for',
        '    // (ROLE_* bits), the era it comes from (0: level 10, 1: level 40, 2: level 50), a weapon\'s only.',
        '    enum ModifierRole : uint8 { ROLE_PHYSICAL = 1, ROLE_CASTER = 2, ROLE_HEALER = 4, ROLE_TANK = 8 };',
        '    struct Modifier',
        '    {',
        '        uint32 Enchantment;',
        '        uint8 Roles;',
        '        uint8 Era;',
        '        bool WeaponOnly;',
        '    };',
        '    constexpr uint8 ERA_LEVEL[] = { 10, 40, 50 };',
        '',
        '    constexpr Modifier MODIFIERS[] = {',
        *[f"        {{ {e}, {sum(ROLE_BITS[c] for c in roles)}, {era}, {'true' if weapon else 'false'} }},"
          + (f"   // {row['name']}" if row else '') for e, roles, era, weapon, row in modifiers()],
        '    };',
        '',
        '    // The tier of an item level: the lowest at or above it (the last if none).',
        '    inline uint32 TierAtLeast(uint32 itemLevel)',
        '    {',
        '        if (itemLevel <= FIRST_ITEM_LEVEL)',
        '            return 0;',
        '        uint32 tier = (itemLevel - FIRST_ITEM_LEVEL + ITEM_LEVEL_STEP - 1) / ITEM_LEVEL_STEP;',
        '        return tier < TIERS ? tier : TIERS - 1;',
        '    }',
        '}',
        '',
        '#endif',
        '',
    ]
    HEADER.write_text('\n'.join(lines))


def write_client(templates, titan):
    CLIENT.write_text(json.dumps({
        'items': [[t['entry'], t['class'], t['subclass'], -1, t['material'], t['display'], t['inventory'],
                   t['sheath']] for t in templates],
        'suffixes': [[x['id'], x['name'], x['internal'], x['enchants'], x['alloc']] for x in titan],
        'sets': [[set_id, name, items, spells, list(thresholds)]
                 for set_id, name, items, spells, thresholds in item_sets()],
        'enchants': [[x['id'], x['type'], x['amount'], x['spell'], x['name']]
                     for x in [m[4] for m in modifiers() if m[4]] + effect_enchants()],
    }, separators=(',', ':')))


def main():
    if len(sys.argv) != 1:
        sys.exit(__doc__)
    pieces, templates, base, titan, titan_offset = build()
    write_sql(templates, titan)
    write_header(pieces, base, titan, titan_offset)
    write_client(templates, titan)
    print(f'{len(pieces)} pieces, {len(templates)} templates ({FIRST_ITEM}-{FIRST_ITEM + len(templates) - 1}), '
          f'{len(titan)} Titanforged suffixes: {SQL.name}, {HEADER.name}, {CLIENT.name}')


if __name__ == '__main__':
    main()
