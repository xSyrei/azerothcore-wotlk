#!/usr/bin/env python3
"""Add Leveling Scaled gear's suffixes to the client's ItemRandomSuffix.dbc (WoW 3.3.5a), and Fireforged gear's
Titanforged suffixes and modifiers (SpellItemEnchantment.dbc: firepit_gear.json, tools/scaling/firepit_gear.py).

The server reads the same rows from the world DB (itemrandomsuffix_dbc in data/sql/db-world/titan_scaled_gear.sql);
the client needs them in its own file to name the suffix ("(Leveling Scaled)") and show its stats in the tooltip.
They come from scaled_gear.json, which tools/scaling/scaled_gear.py writes along with the SQL. The pool's Item.dbc
rows (a template per piece and level) are added by patch_items.py.

Usage: python3 patch_scaled_gear.py <dir with original DBCs> <output dir>
"""

import json
import sys
from pathlib import Path

from patch_items import Dbc

HERE = Path(__file__).resolve().parent
SUFFIX_FIELDS = 29        # ID, Name_Lang[16] + mask, InternalName, Enchantment[5], AllocationPct[5]
GREEN = '|cff00ff00'      # the tooltip's Equip: lines' green, for the Fireforged effects' lines
ENCHANT_FIELDS = 38       # SpellItemEnchantment: ID, Charges, Effect, Min, Max, Arg (3 each), Name_Lang[16]...
LANG_MASK = 16712190


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads((HERE / 'scaled_gear.json').read_text())
    # Fireforged gear's Titanforged suffixes (tools/scaling/firepit_gear.py): every stat doubled.
    data['suffixes'] += json.loads((HERE / 'firepit_gear.json').read_text())['suffixes']

    suffixes = Dbc(source / 'ItemRandomSuffix.dbc', SUFFIX_FIELDS)
    for suffix_id, name, internal, enchant_ids, allocations in data['suffixes']:
        row = [0] * SUFFIX_FIELDS
        row[0] = suffix_id
        row[1] = suffixes.add_string(name)    # Name_Lang enUS
        row[17] = LANG_MASK
        row[18] = suffixes.add_string(internal)
        row[19:19 + len(enchant_ids)] = enchant_ids
        row[24:24 + len(allocations)] = allocations
        suffixes.rows[suffix_id] = tuple(row[:SUFFIX_FIELDS])
    suffixes.save(out / 'ItemRandomSuffix.dbc')
    print(f'Wrote {out / "ItemRandomSuffix.dbc"} ({len(data["suffixes"])} suffixes)')

    # Fireforged gear's modifiers (firepit_gear.json): famous procs as enchantments, named for the tooltip.
    enchants = Dbc(source / 'SpellItemEnchantment.dbc', ENCHANT_FIELDS)
    ours = json.loads((HERE / 'firepit_gear.json').read_text())['enchants']
    for enchant_id, effect, amount, spell, name in ours:
        row = [0] * ENCHANT_FIELDS
        row[0] = enchant_id
        row[2] = effect                         # Effect[0]
        row[5] = row[8] = amount                # EffectPointsMin[0], Max[0]: a combat spell's chance on hit
        row[11] = spell                         # EffectArg[0]
        row[14] = enchants.add_string(f'{GREEN}{name}|r')  # Name_Lang enUS, green as an Equip: line is
        row[30] = LANG_MASK
        enchants.rows[enchant_id] = tuple(row)
    # Our own white stats (Hit Chance): a stat enchantment the suffix sizes ("+$i% Hit Chance").
    for enchant_id, stat, name in data.get('stat_enchants', []):
        row = [0] * ENCHANT_FIELDS
        row[0] = enchant_id
        row[2] = 5                              # Effect[0]: ITEM_ENCHANTMENT_TYPE_STAT
        row[11] = stat                          # EffectArg[0]: the stat
        row[14] = enchants.add_string(name)     # white, as the suffix's other stats
        row[30] = LANG_MASK
        enchants.rows[enchant_id] = tuple(row)
    # Fireforged gear's socket bonuses (firepit_gear.json): a white stat with its amount ("Socket Bonus: +12 ...").
    bonuses = json.loads((HERE / 'firepit_gear.json').read_text())['socket_bonuses']
    for enchant_id, stat, amount, name in bonuses:
        row = [0] * ENCHANT_FIELDS
        row[0] = enchant_id
        row[2] = 5                              # Effect[0]: ITEM_ENCHANTMENT_TYPE_STAT
        row[5] = row[8] = amount                # EffectPointsMin[0], Max[0]
        row[11] = stat                          # EffectArg[0]: the stat
        row[14] = enchants.add_string(name)
        row[30] = LANG_MASK
        enchants.rows[enchant_id] = tuple(row)
    # Wrath's enchantments asking for more than the cap's level (spellthreads 70, Earthen Leg Armor 80, ...) ask for
    # the cap's, as on the server (src/gem_lord.cpp): the Gem Lord sells them.
    capped = 0
    for enchant_id, row in enchants.rows.items():
        if row[37] > 60:
            enchants.rows[enchant_id] = row[:37] + (60,) + row[38:]
            capped += 1
    enchants.save(out / 'SpellItemEnchantment.dbc')
    print(f'Wrote {out / "SpellItemEnchantment.dbc"} ({len(ours)} Fireforged modifiers, {len(bonuses)} socket bonuses, '
          f'{capped} level requirements capped)')


if __name__ == '__main__':
    main()
