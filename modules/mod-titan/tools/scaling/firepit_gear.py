#!/usr/bin/env python3
"""Fireforged gear: the Firepit's spoils (src/firepit.cpp), always better than what the Hero wears.

Each spoil is made for the Hero who earned it: the slot they are weakest in, a piece some item levels above what is
there, with stats for their role. The 3.3.5 client caches an item's level, armor and damage per template, so the
pieces (the Leveling Scaled pool's slots and looks: scaled_gear.py) have a template per item level tier
(FIRST_ITEM_LEVEL, then every ITEM_LEVEL_STEP, TIERS of them), epic, soulbound on pickup, required level 10 (the
Firepit's). Stats come from a random suffix, as Leveling Scaled gear's: the same stat mixes (its suffixes
2000-2008), their amounts scaled by the core from the template's item level and quality. A Titanforged Fireforged
piece (a rare roll) is the same piece with every stat doubled: a template of its own (its tag) and suffixes of its
own (TITAN_SUFFIX, each mix's allocations x2).

Firepit Tier II (the Depths, past wave 105): every spoil carries a Tier II suffix (TIER2_SUFFIX: the mix's stats
x TIER2_STATS; the client tags it "Firepit Tier II"), and one in five of the armor ones is a piece of the Hero's role's
tier set (TIER_SETS: eight pieces, 2/4/6 piece bonuses, the looks of a Black Temple set), a template per tier as the
other pieces' (TIER_SET_FIRST), in its ItemSet (ITEM_SET_FIRST; the bonuses' spells: client-patch/patch_tier_sets.py),
with a Titanforged piece's prismatic socket: with its effects (src/firepit.cpp) it outdoes a Titanforged one.

The gear pass (Firepit Tier II to wave 210, item level 180): new pieces come from a block of their own (NEW_FIRST),
TIERS item level tiers (12-180), each tier in LAYOUTS socket layouts (layout 0 none: the only one written here; the
server makes the others at start-up, src/firepit.cpp, with their sockets and socket bonus). A layout's sockets are
red, yellow and blue (a head's first a meta socket); its socket bonus a stat by the piece's armor (cloth spell power,
leather and mail attack power, the rest stamina), per socket, by item level (SOCKET_BONUS_FIRST). Titanforged is no
template of its own any more: one stat of the piece x TITAN_BOOST, a suffix per mix and stat (TITAN_FIRE_FIRST,
TITAN_TIER2_FIRST), the client paints that stat green. The Firepit's stats are its own suffixes (FIRE_SUFFIX: the
Leveling Scaled mixes x FIRE_STATS), Tier II's those x TIER2_STATS. The first version's blocks (FIRST_ITEM, RARE_FIRST,
TIER_SET_FIRST: OLD_TIERS a piece) stay for the pieces made with them; Rare spoils still come from RARE_FIRST.

Modifiers: from wave 30 a spoil may carry a chance-on-hit or equip effect, from wave 90 a second (src/firepit.cpp
says how likely): the procs of the game's famous weapons and trinkets (Hand of Justice, Dragonspine Trophy,
Thunderfury, Darkmoon Cards ...) and its weapon enchantments, in the item's free random-property enchantment slots
(PROP_ENCHANTMENT_SLOT_3 and 4: the suffix uses the first three). Each is for some roles (a caster never gets a melee
proc), from some level (the Burning Crusade's from 40, Wrath's from 50: their ratings are for those levels), and a
weapon's or any piece's. Ours are SpellItemEnchantment rows (MODIFIER_FIRST on) naming the item's proc spell; the
game's own enchantments are used as they are.

Writes:
- data/sql/db-world/titan_firepit_gear.sql: the templates, the Firepit's suffixes (itemrandomsuffix_dbc), the
  modifiers and socket bonuses (spellitemenchantment_dbc);
- data/sql/db-characters/titan_firepit_suffixes.sql: the Firepit pieces made before onto the Firepit's own suffixes;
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
MIGRATE = MODULE / 'data' / 'sql' / 'db-characters' / 'titan_firepit_suffixes.sql'
ADDON = MODULE / 'client-patch' / 'AddOns' / 'Emberforge_Resources' / 'Emberforge_Resources.lua'
CLIENT = MODULE / 'client-patch' / 'firepit_gear.json'

FIRST_ITEM = 916000             # Fireforged: + piece * TIERS + tier; Titanforged: + TITAN_OFFSET
FIRST_ITEM_LEVEL, ITEM_LEVEL_STEP, OLD_TIERS = 12, 3, 37    # the first version's blocks: item levels 12-120
OLD_PIECES = 51                 # the pieces the first version's Epic and Titanforged blocks were made for (fixed)
TIERS = 57                      # the new block's: item levels 12-180
TIER1_MAX_ITEM_LEVEL = 120      # Firepit Tier I's spoils at most; Tier II's climb to the last tier's (180)
NEW_FIRST = 1100000             # + (piece * TIERS + tier) * LAYOUTS + layout
SET2_FIRST = 1130000            # + ((set * SET_PIECES + slot) * TIERS + tier) * LAYOUTS + layout
# Socket layouts: their colors (meta 1, red 2, yellow 4, blue 8) and the socket roll each answers (0 none, 1, 2, 3:
# Titanforged's third). A head's first socket is a meta socket, and one more of a color for each the roll gives
# (three at most: a head's third roll is its two).
META, RED, YELLOW, BLUE = 1, 2, 4, 8
LAYOUT_ROLL = (0, 1, 1, 1, 2, 2, 2, 3)
LAYOUTS = len(LAYOUT_ROLL)
OTHER_LAYOUTS = ((), (RED,), (YELLOW,), (BLUE,), (RED, YELLOW), (RED, BLUE), (YELLOW, BLUE), (RED, YELLOW, BLUE))
HEAD_LAYOUTS = ((), (META, RED), (META, YELLOW), (META, BLUE), (META, RED, YELLOW), (META, RED, BLUE),
                (META, YELLOW, BLUE), (META, RED, BLUE))
INVTYPE_HEAD = 1
# Socket bonuses: a stat by the piece's armor, per socket, by item level (rounded, at least 1 a socket).
BONUS_SPELL_POWER, BONUS_ATTACK_POWER, BONUS_STAMINA = 0, 1, 2
BONUS_STAT = {BONUS_SPELL_POWER: (45, 'Spell Power', 1 / 36), BONUS_ATTACK_POWER: (38, 'Attack Power', 2 / 36),
              BONUS_STAMINA: (7, 'Stamina', 1 / 30)}
BONUS_OF_ARMOR = {'cloth': BONUS_SPELL_POWER, 'leather': BONUS_ATTACK_POWER, 'mail': BONUS_ATTACK_POWER}
SOCKET_BONUS_FIRST = 58000      # + (kind * TIERS + tier) * 3 + sockets - 1
ENCHANT_STAT = 5                # ITEM_ENCHANTMENT_TYPE_STAT
# The Firepit's own stats: the Leveling Scaled mixes x FIRE_STATS (the gear pass: a little less power); Titanforged:
# one of them x TITAN_BOOST.
FIRE_SUFFIX = 22400             # + mix index
FIRE_STATS = 0.85
TITAN_FIRE_FIRST, TITAN_TIER2_FIRST = 22200, 22300      # + mix index * 3 + stat
TITAN_BOOST = 1.35
REQUIRED_LEVEL = 10             # the Firepit's
QUALITY_EPIC = 4
# The Firepit Ignites: Rare Fireforged pieces (waves 15 and 30), their own templates; a Titanforged piece (Epic, a rare
# roll) carries a prismatic socket (no longer doubled stats: its suffixes stay for the pieces made before).
QUALITY_RARE = 3
RARE_FIRST = 930000             # + piece * TIERS + tier
SOCKET_PRISMATIC = 14
BIND_ON_PICKUP = 1
ARMOR_FACTOR, DPS_FACTOR = 1.2, 1.25    # an epic's armor and weapon damage over a green's at the same item level
TITAN_SUFFIX = 22000            # + mix index (2000-21999 are titan_scaled_gear.sql's to clear): the first version's
TITAN_STATS = 2                 # a Titanforged piece's stats: twice a Fireforged one's
SUFFIX_GROUP = scaled.SUFFIX_GROUP
TIER2_SUFFIX = 22100            # + mix index: Firepit Tier II's suffixes, the Firepit's (FIRE_SUFFIX) x TIER2_STATS
# (1: stats follow the item level alone, Tier II's higher item levels its only rise; Fireforged stays under raid gear
# of the same item level, src/onyxia_raid.cpp's LOOT_STAT_BONUS over a stock budget)
TIER2_STATS = 1.0

# Firepit Tier II's tier sets: one a role, eight pieces, a template per piece and item level tier (TIER_SET_FIRST + set
# x 8 x TIERS + slot x TIERS + tier), in an ItemSet of their own (ITEM_SET_FIRST + set) whose bonuses are spells
# (SET_SPELL_FIRST on, three a set: 2, 4 and 6 pieces; client-patch/patch_tier_sets.py writes them). Looks: Black
# Temple and Sunwell's sets, by slot (inventory type: head, shoulders, chest/robe, wrists, hands, waist, legs, feet).
TIER_SET_FIRST = 1040000        # past Dungeon Scaled gear's copies (920000 on, made at start-up)
ITEM_SET_FIRST = 950            # the client's ItemSet.dbc ends at 901
SET_ITEM_LEVEL_MIN = 130        # a tier set piece's item level: at least this, else SET_OVER above the spoil it replaces
SET_OVER = 10                   # (the new block's: never past the last tier's, 180)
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
    effects' (a steady stat's at MINOR_SHARE of its numbers), an Equip: line. The first version's blocks (OLD_TIERS)
    and the new ones (TIERS), their words the numbers as they are now (the server sets the amounts)."""
    assert (effects.ENCHANT_FIRST_LEVEL, effects.ENCHANT_LEVEL_STEP, effects.ENCHANT_TIERS) == \
        (FIRST_ITEM_LEVEL, ITEM_LEVEL_STEP, TIERS)
    assert effects.OLD_ENCHANT_TIERS == OLD_TIERS
    rows = []
    for first, minor_first, tiers in ((effects.ENCHANT_FIRST, effects.MINOR_ENCHANT_FIRST, OLD_TIERS),
                                      (effects.ENCHANT2_FIRST, effects.MINOR2_FIRST, TIERS)):
        for i, effect in enumerate(effects.EFFECTS):
            for tier in range(tiers):
                rows.append({'id': first + i * tiers + tier, 'type': EQUIP_SPELL, 'amount': 0,
                             'spell': effects.EQUIP_SPELL_FIRST + i,
                             'name': f'{effect[0]}: {effects.text(effect, item_level(tier))}'})
        for i, effect in enumerate(effects.EFFECTS):
            if effects.minor(effect):
                for tier in range(tiers):
                    rows.append({'id': minor_first + i * tiers + tier, 'type': EQUIP_SPELL,
                                 'amount': 0, 'spell': effects.EQUIP_SPELL_FIRST + i,
                                 'name': f'Equip: {effects.text(effect, item_level(tier), effects.MINOR_SHARE)}'})
    return rows


def socket_bonuses():
    """The socket bonuses: a stat by kind, tier and socket count (SOCKET_BONUS_FIRST on), white as Blizzard's."""
    rows = []
    for kind, (stat, name, per_level) in BONUS_STAT.items():
        for tier in range(TIERS):
            for sockets in (1, 2, 3):
                amount = max(1, round(item_level(tier) * per_level)) * sockets
                rows.append({'id': socket_bonus(kind, tier, sockets), 'type': ENCHANT_STAT, 'amount': amount,
                             'spell': stat, 'name': f'+{amount} {name}'})
    return rows


def socket_bonus(kind, tier, sockets):
    return SOCKET_BONUS_FIRST + (kind * TIERS + tier) * 3 + sockets - 1


def bonus_of(piece):
    return BONUS_OF_ARMOR.get(piece['armor'], BONUS_STAMINA)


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


def old_set_item_level(tier):
    """A first version tier set piece's item level: SET_OVER above the spoil it replaced, at least SET_ITEM_LEVEL_MIN."""
    return max(SET_ITEM_LEVEL_MIN, item_level(tier) + SET_OVER)


def set_item_level(tier):
    """A tier set piece's item level: SET_OVER above the spoil it replaces, never under SET_ITEM_LEVEL_MIN, never past
    the last tier's."""
    return min(item_level(TIERS - 1), max(SET_ITEM_LEVEL_MIN, item_level(tier) + SET_OVER))


def armor_and_damage(piece, il):
    armor = 0
    if piece['armor']:
        armor = round(scaled.ARMOR_PER_LEVEL[piece['armor']] * il * piece['share'] * ARMOR_FACTOR)
    low = high = 0
    if piece['weapon']:
        average = scaled.DPS_PER_LEVEL[piece['weapon']] * DPS_FACTOR * il * scaled.SPEED[piece['weapon']] / 1000
        low = max(1, round(average * (1 - scaled.DAMAGE_SPREAD)))
        high = max(2, round(average * (1 + scaled.DAMAGE_SPREAD)))
    return armor, (low, high)


def set_piece(pieces, armor, inventory):
    want = (20, 5) if inventory == 5 else (inventory,)
    return next(p for p in pieces if p['armor'] == armor and p['inventory'] in want and not p['weapon'])


def build():
    pieces, _, base_suffixes = scaled.build()
    titan_offset = OLD_PIECES * OLD_TIERS
    templates = []
    for index, piece in enumerate(pieces):
        piece['fire_first'] = FIRST_ITEM + index * OLD_TIERS
        piece['titan_first'] = FIRST_ITEM + titan_offset + index * OLD_TIERS
        piece['new_first'] = NEW_FIRST + index * TIERS * LAYOUTS
        piece['bonus'] = bonus_of(piece)
        delay = scaled.SPEED[piece['weapon']] if piece['weapon'] else 0
        # The first version's: Epic, Titanforged (a prismatic socket) and Rare, OLD_TIERS each; a piece added since
        # (past OLD_PIECES) has only the Rare ones, which the Rare spoils still come from.
        kinds = ((False, False), (False, True), (True, False)) if index < OLD_PIECES else ((False, True),)
        for titan, rare in kinds:                       # (Titanforged, Rare)
            first = piece['titan_first'] if titan else piece['fire_first']
            for tier in range(OLD_TIERS):
                il = item_level(tier)
                armor, damage = armor_and_damage(piece, il)
                entry = (RARE_FIRST + index * OLD_TIERS + tier) if rare else first + tier
                templates.append({**piece, 'display': look_of(piece), 'name': name_of(piece['name']),
                                  'entry': entry, 'item_level': il, 'armor_value': armor, 'damage': damage,
                                  'delay': delay, 'quality': QUALITY_RARE if rare else QUALITY_EPIC,
                                  'socket': SOCKET_PRISMATIC if titan else 0})
        # The new block: TIERS tiers, layout 0 (the server makes the socketed layouts from it).
        for tier in range(TIERS):
            il = item_level(tier)
            armor, damage = armor_and_damage(piece, il)
            templates.append({**piece, 'display': look_of(piece), 'name': name_of(piece['name']),
                              'entry': piece['new_first'] + tier * LAYOUTS, 'item_level': il, 'armor_value': armor,
                              'damage': damage, 'delay': delay, 'quality': QUALITY_EPIC, 'socket': 0})
    for set_index, (set_name, _, armor, names, looks) in enumerate(TIER_SETS):
        for slot, inventory in enumerate(SET_SLOTS):
            piece = set_piece(pieces, armor, inventory)
            common = {**piece, 'display': looks[slot], 'name': f"{set_name}'s {names[slot]}", 'damage': (0, 0),
                      'delay': 0, 'quality': QUALITY_EPIC, 'itemset': ITEM_SET_FIRST + set_index}
            for tier in range(OLD_TIERS):
                il = old_set_item_level(tier)
                templates.append({**common, 'entry': TIER_SET_FIRST + (set_index * len(SET_SLOTS) + slot) * OLD_TIERS
                                  + tier, 'item_level': il, 'socket': SOCKET_PRISMATIC,
                                  'armor_value': round(scaled.ARMOR_PER_LEVEL[armor] * il * piece['share']
                                                       * ARMOR_FACTOR)})
            for tier in range(TIERS):
                il = set_item_level(tier)
                templates.append({**common, 'entry': set2_entry(set_index, slot, tier, 0), 'item_level': il,
                                  'socket': 0, 'armor_value': round(scaled.ARMOR_PER_LEVEL[armor] * il
                                                                    * piece['share'] * ARMOR_FACTOR)})
    # The suffixes: the first version's Titanforged (doubled, kept for its pieces), the Firepit's own, Tier II's, and
    # the Titanforged ones (a mix's stat x TITAN_BOOST, Tier I's and Tier II's).
    fire = [[round(a * FIRE_STATS) for a in x['alloc']] for x in base_suffixes]
    tier2 = [[round(a * TIER2_STATS) for a in alloc] for alloc in fire]
    titan = [{'id': TITAN_SUFFIX + i, 'mix': x['mix'], 'name': '', 'internal': f"titanforged_{x['mix']}",
              'enchants': x['enchants'], 'alloc': [a * TITAN_STATS for a in x['alloc']]}
             for i, x in enumerate(base_suffixes)]
    titan += [{'id': TIER2_SUFFIX + i, 'mix': x['mix'], 'name': x['name'], 'internal': f"firepit_tier2_{x['mix']}",
               'enchants': x['enchants'], 'alloc': tier2[i]} for i, x in enumerate(base_suffixes)]
    titan += [{'id': FIRE_SUFFIX + i, 'mix': x['mix'], 'name': '', 'internal': f"firepit_{x['mix']}",
               'enchants': x['enchants'], 'alloc': fire[i]} for i, x in enumerate(base_suffixes)]
    for first, allocs, tag in ((TITAN_FIRE_FIRST, fire, 'titanforged2'), (TITAN_TIER2_FIRST, tier2, 'titanforged3')):
        for i, x in enumerate(base_suffixes):
            for k in range(len(x['alloc'])):
                titan.append({'id': first + i * 3 + k, 'mix': x['mix'], 'name': '', 'boost': k,
                              'internal': f"{tag}_{x['mix']}_{k}", 'enchants': x['enchants'],
                              'alloc': [round(a * TITAN_BOOST) if j == k else a for j, a in enumerate(allocs[i])]})
    return pieces, templates, base_suffixes, titan, titan_offset


def set2_entry(set_index, slot, tier, layout):
    return SET2_FIRST + ((set_index * len(SET_SLOTS) + slot) * TIERS + tier) * LAYOUTS + layout


def item_sets():
    """[(id, name, the first tier's pieces, the bonuses' spells, thresholds)] for ItemSet rows."""
    rows = []
    for set_index, (set_name, *_rest) in enumerate(TIER_SETS):
        first = TIER_SET_FIRST + set_index * len(SET_SLOTS) * OLD_TIERS
        rows.append((ITEM_SET_FIRST + set_index, set_name, [first + slot * OLD_TIERS for slot in range(len(SET_SLOTS))],
                     [SET_SPELL_FIRST + set_index * 4 + i for i in range(len(SET_THRESHOLDS))], SET_THRESHOLDS))
    return rows


# The server's spellitemenchantment_dbc and itemrandomsuffix_dbc hold a name of 100 characters at most (the client's
# DBC, which players read, keeps the whole text): longer, and the import fails ("Data too long").
DBC_NAME_MOST = 100


def sql_text(text):
    return "'" + text.replace("'", "''") + "'"


def write_sql(pieces, templates, titan):
    sets = [t for t in templates if 'itemset' in t]
    templates = [t for t in templates if 'itemset' not in t]
    old_last = FIRST_ITEM + OLD_PIECES * OLD_TIERS * 2 - 1
    rare_last = RARE_FIRST + len(pieces) * OLD_TIERS - 1
    new_last = NEW_FIRST + len(pieces) * TIERS * LAYOUTS - 1
    old_set_last = TIER_SET_FIRST + len(TIER_SETS) * len(SET_SLOTS) * OLD_TIERS - 1
    set2_last = SET2_FIRST + len(TIER_SETS) * len(SET_SLOTS) * TIERS * LAYOUTS - 1
    columns = ('`entry`, `class`, `subclass`, `name`, `displayid`, `Quality`, `SellPrice`, `InventoryType`, '
               '`ItemLevel`, `RequiredLevel`, `stackable`, `armor`, `dmg_min1`, `dmg_max1`, `delay`, `ammo_type`, '
               '`RangedModRange`, `bonding`, `Material`, `sheath`, `MaxDurability`, `RandomSuffix`, `itemset`, '
               '`socketColor_1`, `VerifiedBuild`')

    def row(t):
        ranged = t['weapon'] in ('ranged', 'wand')
        ammo = scaled.AMMO_TYPE.get(t['subclass'], 0) if t['class'] == 2 else 0
        return (f"({t['entry']},{t['class']},{t['subclass']},{sql_text(t['name'])},{t['display']},{t['quality']},"
                f"{t['item_level'] * 4},{t['inventory']},{t['item_level']},{REQUIRED_LEVEL},1,{t['armor_value']},"
                f"{t['damage'][0]},{t['damage'][1]},{t['delay']},{ammo},{scaled.RANGED_RANGE if ranged else 0},"
                f"{BIND_ON_PICKUP},{t['material']},{t['sheath']},{t['durability']},{SUFFIX_GROUP},"
                f"{t.get('itemset', 0)},{t['socket']},0)")

    def insert(rows, every=500):
        out = []
        for k in range(0, len(rows), every):
            out.append(f'INSERT INTO `item_template` ({columns}) VALUES\n' + ',\n'.join(map(row, rows[k:k + every]))
                       + ';')
        return out

    lines = [
        '-- Generated by tools/scaling/firepit_gear.py: Fireforged gear, the Firepit\'s spoils (src/firepit.cpp).',
        '-- Do not edit by hand; see the script for how it scales.',
        '-- (SoundOverrideSubclass, AllowableClass and AllowableRace: their default, -1.)',
        '-- The first version\'s blocks (kept for the pieces made with them; Rare spoils still come from theirs).',
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {FIRST_ITEM} AND {old_last};',
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {RARE_FIRST} AND {rare_last};',
        *insert([t for t in templates if t['entry'] < NEW_FIRST]),
        '',
        f'-- The new block: {TIERS} tiers (item levels {FIRST_ITEM_LEVEL}-{item_level(TIERS - 1)}), layout 0 of '
        f'{LAYOUTS} each (the',
        '-- server makes the socketed layouts at start-up: src/firepit.cpp).',
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {NEW_FIRST} AND {new_last};',
        *insert([t for t in templates if t['entry'] >= NEW_FIRST]),
        '',
        "-- Firepit Tier II's tier sets: their pieces (in their ItemSet; the first version's and the new block's) and",
        "-- the sets (the bonuses' spells: the client patch's patch_tier_sets.py, in titan_demon_hunter_spells.sql).",
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {TIER_SET_FIRST} AND {old_set_last};',
        f'DELETE FROM `item_template` WHERE `entry` BETWEEN {SET2_FIRST} AND {set2_last};',
        *insert(sets),
        '',
        f'DELETE FROM `itemset_dbc` WHERE `ID` BETWEEN {ITEM_SET_FIRST} AND {ITEM_SET_FIRST + len(TIER_SETS) - 1};',
        'INSERT INTO `itemset_dbc` (`ID`, `Name_Lang_enUS`, `Name_Lang_Mask`, `ItemID_1`, `ItemID_2`, `ItemID_3`,',
        '    `ItemID_4`, `ItemID_5`, `ItemID_6`, `ItemID_7`, `ItemID_8`, `SetSpellID_1`, `SetSpellID_2`,',
        '    `SetSpellID_3`, `SetThreshold_1`, `SetThreshold_2`, `SetThreshold_3`) VALUES',
        ',\n'.join(f"({x[0]}, {sql_text(x[1])}, 16712190, " + ', '.join(map(str, x[2] + x[3] + list(x[4]))) + ')'
                   for x in item_sets()) + ';',
        '',
        "-- The suffixes: the first version's Titanforged (every stat doubled, nameless), the Firepit's own (the",
        "-- Leveling Scaled mixes x FIRE_STATS), Tier II's (those x TIER2_STATS; the client tags them) and the",
        "-- Titanforged ones (one stat x TITAN_BOOST; the client tags them and paints that stat green).",
        f'DELETE FROM `itemrandomsuffix_dbc` WHERE `ID` BETWEEN {TITAN_SUFFIX} AND {FIRE_SUFFIX + 99};',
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

    def enchants(rows, every=1000):
        out = []
        for k in range(0, len(rows), every):
            out.append('INSERT INTO `spellitemenchantment_dbc` (`ID`, `Charges`, `Effect_1`, `EffectPointsMin_1`, '
                       '`EffectPointsMax_1`, `EffectArg_1`, `Name_Lang_enUS`, `Name_Lang_Mask`) VALUES\n'
                       + ',\n'.join(f"({x['id']},0,{x['type']},{x['amount']},{x['amount']},{x['spell']},"
                                    f"{sql_text(x['name'][:DBC_NAME_MOST])},16712190)" for x in rows[k:k + every])
                       + ';')
        return out

    ours = [m[4] for m in modifiers() if m[4]] + effect_enchants()
    lines += [
        '',
        '-- The modifiers: famous procs as enchantments (their name is the item\'s; the client shows it on the piece),',
        '-- no longer rolled (pieces made before keep them); and the bonus effects (tools/scaling/firepit_effects.py),',
        '-- one per effect and item level tier, its words its numbers (the first version\'s blocks and the new ones).',
        f'DELETE FROM `spellitemenchantment_dbc` WHERE `ID` BETWEEN {MODIFIER_FIRST} AND {MODIFIER_FIRST + 5999};',
        f'DELETE FROM `spellitemenchantment_dbc` WHERE `ID` BETWEEN {effects.ENCHANT2_FIRST} AND '
        f'{SOCKET_BONUS_FIRST + 999};',
        *enchants(ours),
        '',
        '-- The socket bonuses: a stat by armor (cloth spell power, leather and mail attack power, the rest stamina),',
        '-- per socket, by item level tier.',
        *enchants(socket_bonuses()),
        '',
    ]
    SQL.write_text('\n'.join(lines))


def write_migration(pieces):
    """The Firepit pieces made before the gear pass (the Leveling Scaled suffixes, 2000 on) onto the Firepit's own
    (FIRE_SUFFIX: the same stats, a little less of them). Run at every start-up: it only finds the ones not moved."""
    base = scaled.SUFFIX_BASE
    count = len(scaled.MIXES)
    ranges = [(FIRST_ITEM, FIRST_ITEM + OLD_PIECES * OLD_TIERS * 2 - 1),
              (RARE_FIRST, RARE_FIRST + len(pieces) * OLD_TIERS - 1)]
    lines = [
        '-- Generated by tools/scaling/firepit_gear.py: the Firepit\'s pieces made before the gear pass, from the',
        '-- Leveling Scaled suffixes onto the Firepit\'s own (the same stats, a little less of them). Do not edit.',
        *[f'UPDATE `item_instance` SET `randomPropertyId` = `randomPropertyId` - {FIRE_SUFFIX - base} WHERE '
          f'`itemEntry` BETWEEN {first} AND {last} AND `randomPropertyId` BETWEEN -{base + count - 1} AND -{base};'
          for first, last in ranges],
        '',
    ]
    MIGRATE.write_text('\n'.join(lines))


def write_header(pieces, base, titan, titan_offset):
    mixes = [x['mix'] for x in base]
    color = {0: '0', META: 'SOCKET_META', RED: 'SOCKET_RED', YELLOW: 'SOCKET_YELLOW', BLUE: 'SOCKET_BLUE'}

    def layouts(table):
        return ',\n'.join('            { ' + ', '.join(color[c] for c in (list(lay) + [0, 0, 0])[:3]) + ' }'
                          for lay in table)

    lines = [
        '// Generated by tools/scaling/firepit_gear.py: Fireforged gear, the Firepit\'s spoils. Do not edit.',
        '#ifndef MOD_TITAN_FIREPIT_GEAR_H',
        '#define MOD_TITAN_FIREPIT_GEAR_H',
        '',
        '#include "Define.h"',
        '',
        'namespace FirepitGear',
        '{',
        '    // The first version\'s blocks (OLD_TIERS a piece, item levels 12-120): kept for the pieces made with them.',
        f'    constexpr uint32 FIRST_ITEM = {FIRST_ITEM};',
        f'    constexpr uint32 TITAN_OFFSET = {titan_offset};     // a Titanforged piece: its Fireforged entry + this',
        f'    constexpr uint32 RARE_OFFSET = {RARE_FIRST - FIRST_ITEM};     // a Rare piece: its Epic entry + this',
        f'    constexpr uint32 OLD_TIERS = {OLD_TIERS};',
        f'    constexpr uint32 OLD_LAST = {FIRST_ITEM + titan_offset * 2 - 1};',
        '',
        '    // The new block: TIERS tiers (item levels FIRST_ITEM_LEVEL on, ITEM_LEVEL_STEP apart), LAYOUTS socket',
        '    // layouts a tier (layout 0 none, in item_template; the others made at start-up).',
        f'    constexpr uint32 TIERS = {TIERS}, LAYOUTS = {LAYOUTS};',
        f'    constexpr uint32 FIRST_ITEM_LEVEL = {FIRST_ITEM_LEVEL}, ITEM_LEVEL_STEP = {ITEM_LEVEL_STEP};',
        f'    constexpr uint32 MAX_ITEM_LEVEL = {item_level(TIERS - 1)}, TIER1_MAX_ITEM_LEVEL = {TIER1_MAX_ITEM_LEVEL};',
        f'    constexpr uint32 NEW_FIRST = {NEW_FIRST}, NEW_LAST = {NEW_FIRST + len(pieces) * TIERS * LAYOUTS - 1};',
        '',
        '    // Socket layouts: their colors (a head\'s, [1], begin with its meta socket) and the socket roll each',
        '    // answers (0 none; 3: Titanforged\'s third).',
        '    enum SocketColor : uint8 { SOCKET_META = 1, SOCKET_RED = 2, SOCKET_YELLOW = 4, SOCKET_BLUE = 8 };',
        '    constexpr uint8 LAYOUT_ROLL[LAYOUTS] = { ' + ', '.join(map(str, LAYOUT_ROLL)) + ' };',
        '    constexpr uint8 LAYOUT_COLORS[2][LAYOUTS][3] = {',
        '        {',
        layouts(OTHER_LAYOUTS),
        '        },',
        '        {',
        layouts(HEAD_LAYOUTS),
        '        },',
        '    };',
        '    // Socket bonuses: a stat by the piece\'s armor (Piece::Bonus), per socket, by tier.',
        '    enum SocketBonus : uint8 { BONUS_SPELL_POWER, BONUS_ATTACK_POWER, BONUS_STAMINA };',
        f'    constexpr uint32 SOCKET_BONUS_FIRST = {SOCKET_BONUS_FIRST};',
        '    inline uint32 SocketBonusOf(uint8 kind, uint32 tier, uint32 sockets)',
        '    {',
        '        return sockets ? SOCKET_BONUS_FIRST + (kind * TIERS + tier) * 3 + sockets - 1 : 0;',
        '    }',
        '',
        '    // The stat mixes: the Leveling Scaled ones (SUFFIX, the first version\'s pieces\' and the Cache\'s), the',
        '    // Firepit\'s own (FIRE_SUFFIX: a little less), Tier II\'s (TIER2_SUFFIX: those x 1.25), the first',
        '    // version\'s Titanforged (TITAN_SUFFIX, doubled), and the Titanforged ones: one stat (0 to STAT_COUNT - 1)',
        '    // x 1.35, TITAN_FIRE_FIRST (Tier I) or TITAN_TIER2_FIRST (Tier II) + mix x 3 + stat.',
        '    enum Mix : uint8',
        '    {',
    ]
    lines += [f'        MIX_{m.upper()},' for m in mixes]
    lines += [
        '        MAX_MIXES',
        '    };',
        f'    constexpr uint16 SUFFIX[MAX_MIXES] = {{ {", ".join(str(x["id"]) for x in base)} }};',
        f'    constexpr uint16 FIRE_SUFFIX[MAX_MIXES] = {{ {", ".join(str(FIRE_SUFFIX + i) for i in range(len(base)))} }};',
        '    constexpr uint16 TITAN_SUFFIX[MAX_MIXES] = {{ {} }};'.format(
            ', '.join(str(TITAN_SUFFIX + i) for i in range(len(base)))),
        '    constexpr uint16 TIER2_SUFFIX[MAX_MIXES] = {{ {} }};'.format(
            ', '.join(str(TIER2_SUFFIX + i) for i in range(len(base)))),
        f'    constexpr uint16 TITAN_FIRE_FIRST = {TITAN_FIRE_FIRST}, TITAN_TIER2_FIRST = {TITAN_TIER2_FIRST};',
        f'    constexpr uint8 STAT_COUNT[MAX_MIXES] = {{ {", ".join(str(len(x["alloc"])) for x in base)} }};',
        '',
        "    // Firepit Tier II's tier sets (TIER_SETS): a piece's template is SET2_FIRST + ((set x SET_PIECES + its",
        "    // slot) x TIERS + tier) x LAYOUTS + layout (the first version's: TIER_SET_FIRST, OLD_TIERS, no layouts);",
        '    // the slots by inventory type in SET_INVENTORY order (a chest: any chest or robe).',
        '    enum TierSet : uint8',
        '    {',
        *[f"        SET_{name.upper().replace(' ', '_')},   // {role}, {armor}" for name, role, armor, *_ in TIER_SETS],
        '        MAX_TIER_SETS',
        '    };',
        f'    constexpr uint32 TIER_SET_FIRST = {TIER_SET_FIRST}, SET_PIECES = {len(SET_SLOTS)};',
        f'    constexpr uint32 SET2_FIRST = {SET2_FIRST};',
        f'    constexpr uint32 ITEM_SET_FIRST = {ITEM_SET_FIRST};',
        f'    constexpr uint8 SET_INVENTORY[SET_PIECES] = {{ {", ".join(map(str, SET_SLOTS))} }};',
        '    constexpr char const* SET_NAMES[MAX_TIER_SETS] = {',
        *[f'        "{name}",' for name, *_ in TIER_SETS],
        '    };',
        '    constexpr uint8 SET_ARMOR[MAX_TIER_SETS] = { '
        + ', '.join(str(ARMOR_TYPES[armor]) for _, _, armor, *_ in TIER_SETS) + ' };',
        '    constexpr uint8 SET_BONUS[MAX_TIER_SETS] = { '
        + ', '.join(str(BONUS_OF_ARMOR.get(armor, BONUS_STAMINA)) for _, _, armor, *_ in TIER_SETS) + ' };',
        '',
        '    // A piece: its new block\'s first template (tier t, layout l: First + t x LAYOUTS + l), the first',
        '    // version\'s (OldFirst: its Rare is OldFirst + RARE_OFFSET + t), its item class and subclass, inventory',
        '    // type, armor type (ITEM_SUBCLASS_ARMOR_CLOTH..PLATE for the armor sets, 0 otherwise) and socket bonus.',
        '    struct Piece',
        '    {',
        '        uint32 First;',
        '        uint32 OldFirst;',
        '        uint8 Class;',
        '        uint8 SubClass;',
        '        uint8 InventoryType;',
        '        uint8 ArmorType;',
        '        uint8 Bonus;',
        '    };',
        '',
        '    constexpr Piece PIECES[] = {',
    ]
    for piece in pieces:
        lines.append(f"        {{ {piece['new_first']}, {piece['fire_first']}, {piece['class']}, {piece['subclass']}, "
                     f"{piece['inventory']}, {piece['armor_type']}, {piece['bonus']} }},   // {name_of(piece['name'])}")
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
        '    inline uint32 ItemLevelOf(uint32 tier)',
        '    {',
        '        return FIRST_ITEM_LEVEL + tier * ITEM_LEVEL_STEP;',
        '    }',
        '',
        '    // The tier of an item level: the lowest at or above it (the last if none).',
        '    inline uint32 TierAtLeast(uint32 itemLevel)',
        '    {',
        '        if (itemLevel <= FIRST_ITEM_LEVEL)',
        '            return 0;',
        '        uint32 tier = (itemLevel - FIRST_ITEM_LEVEL + ITEM_LEVEL_STEP - 1) / ITEM_LEVEL_STEP;',
        '        return tier < TIERS ? tier : TIERS - 1;',
        '    }',
        '',
        '    inline uint32 EntryOf(Piece const& piece, uint32 tier, uint32 layout)',
        '    {',
        '        return piece.First + tier * LAYOUTS + layout;',
        '    }',
        '',
        '    inline uint32 SetEntryOf(uint32 set, uint32 slot, uint32 tier, uint32 layout)',
        '    {',
        '        return SET2_FIRST + ((set * SET_PIECES + slot) * TIERS + tier) * LAYOUTS + layout;',
        '    }',
        '}',
        '',
        '#endif',
        '',
    ]
    HEADER.write_text('\n'.join(lines))


def write_client(pieces, templates, titan):
    # Every template's Item.dbc row: the first version's one by one, the new block's (every layout) as blocks of a
    # piece's consecutive entries [first, count, class, subclass, sound, material, display, inventory, sheath].
    old = [t for t in templates if t['entry'] < NEW_FIRST]
    blocks = [[p['new_first'], TIERS * LAYOUTS, p['class'], p['subclass'], -1, p['material'], look_of(p),
               p['inventory'], p['sheath']] for p in pieces]
    for set_index, (_, _, armor, _, looks) in enumerate(TIER_SETS):
        for slot, inventory in enumerate(SET_SLOTS):
            p = set_piece(pieces, armor, inventory)
            blocks.append([set2_entry(set_index, slot, 0, 0), TIERS * LAYOUTS, p['class'], p['subclass'], -1,
                           p['material'], looks[slot], p['inventory'], p['sheath']])
    CLIENT.write_text(json.dumps({
        'items': [[t['entry'], t['class'], t['subclass'], -1, t['material'], t['display'], t['inventory'],
                   t['sheath']] for t in old],
        'blocks': blocks,
        'suffixes': [[x['id'], x['name'], x['internal'], x['enchants'], x['alloc']] for x in titan],
        'sets': [[set_id, name, items, spells, list(thresholds)]
                 for set_id, name, items, spells, thresholds in item_sets()],
        'enchants': [[x['id'], x['type'], x['amount'], x['spell'], x['name']]
                     for x in [m[4] for m in modifiers() if m[4]] + effect_enchants()],
        'socket_bonuses': [[x['id'], x['spell'], x['amount'], x['name']] for x in socket_bonuses()],
    }, separators=(',', ':')))


# Blizzard's generic stat enchantments' words on the tooltip (the suffix's lines: "+56 Intellect"), for the client's
# Titanforged stat in green.
STAT_WORDS = {scaled.AGI: 'Agility', scaled.STA: 'Stamina', scaled.INT: 'Intellect', scaled.STR: 'Strength',
              scaled.SPI: 'Spirit', scaled.SP: 'Spell Power', scaled.AP: 'Attack Power', scaled.DEF: 'Defense Rating',
              scaled.MP5: 'Mana Per 5 sec.', scaled.HIT: 'Hit Chance'}
ADDON_BEGIN = '    -- BEGIN firepit_gear.py: generated, do not edit'
ADDON_END = '    -- END firepit_gear.py'


def write_addon(pieces, titan):
    """The client's tags and Titanforged stats (Emberforge_Resources.lua, between its markers)."""
    boosted = {x['id']: STAT_WORDS[x['enchants'][x['boost']]] for x in titan if 'boost' in x}
    body = [
        ADDON_BEGIN,
        f'    local FIREFORGED_FIRST, FIREFORGED_TITAN, FIREFORGED_LAST = {FIRST_ITEM}, '
        f'{OLD_PIECES * OLD_TIERS}, {FIRST_ITEM + OLD_PIECES * OLD_TIERS * 2 - 1}',
        f'    local RARE_FIRST, RARE_LAST = {RARE_FIRST}, {RARE_FIRST + len(pieces) * OLD_TIERS - 1}',
        f'    local NEW_FIRST, NEW_LAST = {NEW_FIRST}, {NEW_FIRST + len(pieces) * TIERS * LAYOUTS - 1}',
        f'    local TIER_SET_RANGES = {{ {{ {TIER_SET_FIRST}, '
        f'{TIER_SET_FIRST + len(TIER_SETS) * len(SET_SLOTS) * OLD_TIERS - 1} }}, {{ {SET2_FIRST}, '
        f'{SET2_FIRST + len(TIER_SETS) * len(SET_SLOTS) * TIERS * LAYOUTS - 1} }} }}',
        f'    local TIER2_SUFFIXES = {{ {{ {TIER2_SUFFIX}, {TIER2_SUFFIX + len(scaled.MIXES) - 1} }}, '
        f'{{ {TITAN_TIER2_FIRST}, {TITAN_TIER2_FIRST + 99} }} }}',
        f'    local TITAN_SUFFIXES = {{ {{ {TITAN_FIRE_FIRST}, {TITAN_FIRE_FIRST + 99} }}, '
        f'{{ {TITAN_TIER2_FIRST}, {TITAN_TIER2_FIRST + 99} }} }}',
        '    -- A Titanforged suffix\'s boosted stat (its tooltip line in green).',
        '    local TITAN_STAT = {',
        *[f'        [{k}] = "{v}",' for k, v in sorted(boosted.items())],
        '    }',
        ADDON_END,
    ]
    text = ADDON.read_text()
    begin, end = text.index(ADDON_BEGIN), text.index(ADDON_END) + len(ADDON_END)
    ADDON.write_text(text[:begin] + '\n'.join(body) + text[end:])


def main():
    if len(sys.argv) != 1:
        sys.exit(__doc__)
    pieces, templates, base, titan, titan_offset = build()
    write_sql(pieces, templates, titan)
    write_migration(pieces)
    write_header(pieces, base, titan, titan_offset)
    write_client(pieces, templates, titan)
    write_addon(pieces, titan)
    print(f'{len(pieces)} pieces, {len(templates)} templates in item_template ({TIERS * LAYOUTS} entries a new piece), '
          f'{len(titan)} suffixes: {SQL.name}, {MIGRATE.name}, {HEADER.name}, {CLIENT.name}, {ADDON.name}')


if __name__ == '__main__':
    main()
