#!/usr/bin/env python3
"""Write data/sql/db-world/titan_gem_lord.sql: the Gem Lord, Orous (src/gem_lord.cpp), Dalaran's vendor of every Wrath
gem and enchantment, his template, spawn and lists, from the base item_template (data/sql/base/db_world).

A vendor list holds 150 items at most (MAX_VENDOR_ITEMS), so his wares are kept under list keys of their own (LISTS),
one a gossip option; the script opens each with SendListInventory. The items' prices are set here (most of them had
none: they were never sold), their sell prices kept under that, and their level requirement capped at 60.

Usage: python3 gem_lord.py
"""

import re
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parents[2] / 'data/sql/db-world/titan_gem_lord.sql'
GOLD = 10000

# Gem colors (item_template.subclass for class 3).
RED, BLUE, YELLOW, PURPLE, GREEN, ORANGE, META, PRISMATIC = 0, 1, 2, 3, 4, 5, 6, 8
# Not sold: Dragon's Eyes (Jewelcrafters' own), test and unused gems, Burning Crusade gems with Wrath's entries.
GEMS_LEFT_OUT = {36766, 36767, 37430, 37503, 38292, 38498, 40232, *range(42142, 42159), *range(38545, 38551)}
GEM_PRICE = {2: 1 * GOLD, 3: 4 * GOLD, 4: 12 * GOLD}        # by quality; metas below
META_PRICE = 10 * GOLD

# Wrath's enchanting scrolls (Deathfrost, 38998, is the Burning Crusade's; 38952 an NPC's).
SCROLLS = [e for e in range(38950, 39007) if e not in (38952, 38998)] + [
    43987, 44449, 44453, 44455, 44456, 44457, 44458, 44463, 44465, 44466, 44467, 44469, 44470, 44493, 44497, 44815,
    44946, 44947, 45056, 45060, 45628, 46026, 46098, 50816]
SCROLL_PRICE = {1: 3 * GOLD, 2: 5 * GOLD, 3: 8 * GOLD, 4: 15 * GOLD}

# Everything else anyone can put on gear: head arcanums (no reputation's), shoulder inscriptions, leg armors, armor
# kits, spellthreads, the buckle, the chain, spike and plating, scopes. Profession-only enchantments (fur linings,
# tinkers, embroideries, Leatherworkers' leg armors) are left out.
OTHERS = [44875, 44876, 44877, 44878, 44879, 44880, 44881, 44882, 44883, 44884,
          44871, 44872, 44873, 44874, 44067, 44068, 44069, 44075, 44957,
          38371, 38372, 38373, 38374, 44963, 38375, 38376, 41601, 41602, 41603, 41604,
          41611, 41976, 42500, 44936, 41146, 41167, 44739]
OTHER_PRICE = {1: 2 * GOLD, 2: 5 * GOLD, 3: 10 * GOLD, 4: 20 * GOLD}

NPC = 910118
GUID = 9101500
LIST = 9101180          # the lists' keys: LIST + index (src/gem_lord.cpp's GemLord::LISTS)
LISTS = [
    ('Meta and prismatic gems', lambda r: r['subclass'] in (META, PRISMATIC)),
    ('Red, yellow and blue gems', lambda r: r['subclass'] in (RED, YELLOW, BLUE)),
    ('Purple and green gems', lambda r: r['subclass'] in (PURPLE, GREEN)),
    ('Orange gems', lambda r: r['subclass'] == ORANGE),
]


def load_items():
    txt = (ROOT / 'data/sql/base/db_world/item_template.sql').read_text(encoding='utf8')
    head = txt[txt.index('CREATE TABLE'):txt.index(') ENGINE')]
    cols = re.findall(r'^\s+`(\w+)`', head, re.M)
    tok = re.compile(r"'(?:[^'\\]|\\.)*'|-?[\d.]+(?:e-?\d+)?|NULL")
    items = {}
    for line in txt.splitlines():
        if not line.startswith('('):
            continue
        v = tok.findall(line)
        if len(v) < len(cols):
            continue
        r = dict(zip(cols, v))
        for k, x in r.items():
            if re.fullmatch(r'-?\d+', x):
                r[k] = int(x)
        r['name'] = r['name'][1:-1].replace("\\'", "'")
        items[r['entry']] = r
    return items


def in_list(ids, width=110):
    out, line = [], ''
    for i in ids:
        part = f'{i}, '
        if len(line) + len(part) > width:
            out.append(line.rstrip())
            line = ''
        line += part
    out.append(line.rstrip().rstrip(','))
    return '\n    '.join(out)


def wrap(text, width=118):
    return '\n'.join(textwrap.wrap(text, width, initial_indent='-- ', subsequent_indent='-- '))


def main():
    items = load_items()
    gems = [r for r in items.values() if r['class'] == 3 and r['entry'] >= 36000 and r['GemProperties']
            and r['entry'] not in GEMS_LEFT_OUT and 'Unused' not in r['name']]
    gems.sort(key=lambda r: (r['subclass'], -r['Quality'], r['name']))
    lists = [[r['entry'] for r in gems if pick(r)] for _, pick in LISTS]
    assert sum(map(len, lists)) == len(gems)
    scrolls = sorted(SCROLLS, key=lambda e: items[e]['name'])
    lists.append(scrolls)
    lists.append(OTHERS)
    names = [n for n, _ in LISTS] + ['Enchanting scrolls', 'Arcanums, inscriptions and more']
    for ids in lists:
        assert len(ids) <= 150, len(ids)

    price = {}
    for r in gems:
        price[r['entry']] = META_PRICE if r['subclass'] == META else GEM_PRICE[r['Quality']]
    for e in SCROLLS:
        price[e] = SCROLL_PRICE[items[e]['Quality']]
    for e in OTHERS:
        price[e] = OTHER_PRICE[items[e]['Quality']]
    for e in price:
        r = items[e]
        assert not r['RequiredReputationFaction'] and not r['RequiredSkill'] and not r['FlagsExtra'] & 3, r['name']

    total = sum(map(len, lists))
    contents = ', '.join(f'{i} {n.lower()} ({len(ids)})' for i, (n, ids) in enumerate(zip(names, lists)))
    sql = [wrap(f"The Gem Lord, Orous (src/gem_lord.cpp): every Wrath gem and enchantment for sale, in Dalaran's "
                f"jewelers' shop (Cartier & Co.), between its trainers. Written by tools/gem_lord/gem_lord.py: do not "
                f"edit by hand. A vendor list holds 150 items at most, so his {total} wares sit under list keys of "
                f"their own ({LIST} on), each a menu option; the script opens it. Not sold: Dragon's Eyes "
                f"(Jewelcrafters' own), profession-only enchantments (fur linings, tinkers, embroideries, "
                f"Leatherworkers' leg armors) and the reputation copies of the arcanums.")
           + f"""
SET @NPC := {NPC};
SET @GUID := {GUID};
SET @LIST := {LIST};

DELETE FROM `creature_template` WHERE `entry` = @NPC;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@NPC, 0, 0, 0, 0, 0, 'Gem Lord, Orous', 'Gems & Enchantments', 'Buy', 0, 60, 60, 0, 35, 129, 1, 1.14286, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 768, 2048, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 1, 0, 0, 1, 0, 2,
    'npc_titan_gem_lord', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @NPC;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@NPC, 0, 18660, 1.15, 1, 0);

DELETE FROM `creature` WHERE `guid` = @GUID AND `id` = @NPC;
INSERT INTO `creature` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`,
    `orientation`, `spawntimesecs`, `Comment`) VALUES
(@GUID, @NPC, 571, 1, 1, 5873.4, 711.6, 643.2, 1.55, 300, 'Gem Lord, Orous, Dalaran');

{wrap(f'His lists (@LIST + index): {contents}.')}
DELETE FROM `npc_vendor` WHERE `entry` BETWEEN @LIST AND @LIST + 9 OR `entry` = @NPC;
INSERT INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`, `VerifiedBuild`) VALUES"""]
    rows = []
    for i, ids in enumerate(lists):
        for slot, e in enumerate(ids):
            rows.append(f'(@LIST + {i}, {slot}, {e}, 0, 0, 0, 0)')
    sql.append(',\n'.join(rows) + ';')

    sql.append('\n-- Their prices (most were never sold, so had none), sell prices under them, and the cap\'s level at '
               'most.')
    by_price = {}
    for e, p in price.items():
        by_price.setdefault(p, []).append(e)
    for p in sorted(by_price):
        ids = sorted(by_price[p])
        sql.append(f'UPDATE `item_template` SET `BuyPrice` = {p}, `SellPrice` = LEAST(`SellPrice`, {p // 4}) '
                   f'WHERE `entry` IN (\n    {in_list(ids)});')
    capped = sorted(e for e in price if items[e]['RequiredLevel'] > 60)
    sql.append(f'UPDATE `item_template` SET `RequiredLevel` = 60 WHERE `entry` IN (\n    {in_list(capped)});')
    OUT.write_text('\n'.join(sql) + '\n')
    print(f'Wrote {OUT}: {sum(map(len, lists))} items in {len(lists)} lists ({[len(x) for x in lists]}), '
          f'{len(capped)} level requirements capped')


if __name__ == '__main__':
    main()
