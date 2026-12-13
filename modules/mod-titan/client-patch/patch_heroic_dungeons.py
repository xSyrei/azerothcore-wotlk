#!/usr/bin/env python3
"""Heroic Classic dungeons (WoW 3.3.5a): a heroic difficulty for every Classic 5-player dungeon the Dungeon Finder
lists, queueable at level 60 (each one, and in Random Heroic).

The 3.3.5a data has heroic modes only for the Burning Crusade's and Wrath's dungeons. For each Classic dungeon entry
(LFGDungeons.dbc: TypeID 1, expansion 0, a group) this adds:
- a heroic copy of the entry (LFGDungeons.dbc / lfgdungeons_dbc: Difficulty 1, TypeID 5, the heroics' group 3,
  level 60, the normal entry's target level: dungeon_scaling.cpp reads it as the dungeon's own level), from
  HEROIC_LFG_FIRST;
- its map's heroic difficulty (MapDifficulty.dbc / mapdifficulty_dbc: a day's lockout, 5 players), from
  HEROIC_MAP_DIFFICULTY_FIRST. The client's rows go into hd/make_atmosphere.py's MapDifficulty.dbc (patch-enUS-8
  carries that table), which calls map_difficulty_rows;
- its encounters' heroic copies (DungeonEncounter.dbc / dungeonencounter_dbc, from HEROIC_ENCOUNTER_FIRST) and their
  credit (instance_encounters: a last encounter's lastEncounterDungeon its heroic entry, so a Random Heroic ends);
- the Dungeon Finder's entrance for the heroic entry (lfg_dungeon_template, the normal one's);
- the maps' spawns on heroic too (creature, gameobject spawnMask | 2: a heroic instance spawns only what is masked
  for it; Classic creatures have no heroic template, the normal one is used).

The difficulty itself (health and damage) is dungeon_scaling.cpp's; the item level 120 loot dungeon_loot.cpp's.

Usage: python3 patch_heroic_dungeons.py <dir with original DBCs> <output dir> [--sql <world SQL file>]
"""

import re
import struct
import sys
from pathlib import Path

from patch_items import Dbc

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent.parent / 'data' / 'sql' / 'base' / 'db_world'
LFG_FIELDS, ENCOUNTER_FIELDS, DIFFICULTY_FIELDS = 49, 23, 23
HEROIC_LFG_FIRST = 295                  # stock LFGDungeons.dbc ends at 294
HEROIC_MAP_DIFFICULTY_FIRST = 758       # stock MapDifficulty.dbc ends at 753; the Firepit's 754-757
HEROIC_ENCOUNTER_FIRST = 895            # stock DungeonEncounter.dbc ends at 894
HEROIC_GROUP = 3                        # LFGDungeonGroup: the heroics' header
HEROIC_LEVEL = 60
TYPE_DUNGEON, TYPE_HEROIC = 1, 5
LANG_MASK = 16712190


def strings_of(path):
    raw = Path(path).read_bytes()
    count, fields, size, _ = struct.unpack_from('<4I', raw, 4)
    return raw[20 + count * size:]


def signed(value):
    """A DBC field read unsigned as the signed int it is (OrderIndex: -1000 for an optional boss, Death Speaker
    Jargba's; the table's column is a signed int)."""
    return value - (1 << 32) if value >= 1 << 31 else value


def text(block, offset):
    return block[offset:block.index(b'\0', offset)].decode('utf8')


def heroics(source):
    """The Classic dungeon entries (LFGDungeons rows) and their heroic copies' IDs, by entry."""
    lfg = Dbc(Path(source) / 'LFGDungeons.dbc', LFG_FIELDS)
    classic = [r for _, r in sorted(lfg.rows.items())
               if r[26] == TYPE_DUNGEON and r[29] == 0 and r[31] != 0 and not r[25] & 4]
    return {r[0]: (r, HEROIC_LFG_FIRST + i) for i, r in enumerate(classic)}


def classic_maps(source):
    return sorted({r[23] for r, _ in heroics(source).values()})


def map_difficulty_rows(source, difficulties):
    """The heroic MapDifficulty rows (ID, MapID, Difficulty, messages, mask, reset, players, string) for
    hd/make_atmosphere.py: `difficulties` the table's bytes, the string's offset added there by with_strings."""
    rows = []
    for i, map_id in enumerate(classic_maps(source)):
        row = [0] * DIFFICULTY_FIELDS
        row[0], row[1], row[2] = HEROIC_MAP_DIFFICULTY_FIRST + i, map_id, 1
        row[20], row[21] = 86400, 5
        rows.append(row)
    return rows


def sql_text(value):
    return "'" + value.replace('\\', '\\\\').replace("'", "\\'") + "'"


def table_rows(name):
    """A base world table's rows (data/sql/base/db_world/<name>.sql) as lists of SQL tokens."""
    sql = (BASE / f'{name}.sql').read_text(encoding='utf8')
    token = re.compile(r"'(?:[^'\\]|\\.)*'|-?[\d.]+(?:e-?\d+)?|NULL")
    row = re.compile(r"\(((?:'(?:[^'\\]|\\.)*'|[^()'])*)\)")
    return [token.findall(m.group(1)) for m in row.finditer(sql[sql.index('INSERT INTO'):])]


def main():
    args = sys.argv[1:]
    sql_out = None
    if '--sql' in args:
        i = args.index('--sql')
        sql_out = Path(args[i + 1])
        del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    source, out = Path(args[0]), Path(args[1])
    out.mkdir(parents=True, exist_ok=True)

    entries = heroics(source)
    lfg = Dbc(source / 'LFGDungeons.dbc', LFG_FIELDS)
    lfg_strings = strings_of(source / 'LFGDungeons.dbc')
    lfg_sql = []
    for normal_id, (row, heroic_id) in entries.items():
        copy = list(row)
        copy[0] = heroic_id
        copy[18] = HEROIC_LEVEL                     # MinLevel (the core raises MaxLevel to the cap)
        copy[19] = max(row[19], HEROIC_LEVEL)
        copy[24] = 1                                # Difficulty
        copy[26] = TYPE_HEROIC
        copy[31] = HEROIC_GROUP
        lfg.rows[heroic_id] = tuple(copy)
        name, texture = text(lfg_strings, row[1]), text(lfg_strings, row[28])
        description = text(lfg_strings, row[32]) if row[32] else ''
        faction = copy[27] - (1 << 32) if copy[27] >= 1 << 31 else copy[27]
        lfg_sql.append(f'({heroic_id}, {sql_text(name)}, {LANG_MASK}, {copy[18]}, {copy[19]}, {copy[20]}, '
                       f'{copy[21]}, {copy[22]}, {copy[23]}, 1, {copy[25]}, {TYPE_HEROIC}, {faction}, '
                       f'{sql_text(texture)}, 0, {copy[30]}, {HEROIC_GROUP}, {sql_text(description)}, '
                       f'{LANG_MASK if description else 0})')
    lfg.save(out / 'LFGDungeons.dbc')

    # The maps' encounters on heroic, credited as the normal ones are; a last encounter ends its heroic entry.
    maps = classic_maps(source)
    encounters = Dbc(source / 'DungeonEncounter.dbc', ENCOUNTER_FIELDS)
    encounter_strings = strings_of(source / 'DungeonEncounter.dbc')
    normal = [r for _, r in sorted(encounters.rows.items()) if r[1] in maps and r[2] == 0]
    heroic_of = {r[0]: HEROIC_ENCOUNTER_FIRST + i for i, r in enumerate(normal)}
    encounter_sql = []
    for r in normal:
        copy = list(r)
        copy[0], copy[2] = heroic_of[r[0]], 1
        encounters.rows[copy[0]] = tuple(copy)
        encounter_sql.append(f'({copy[0]}, {r[1]}, 1, {signed(r[3])}, {r[4]}, {sql_text(text(encounter_strings, r[5]))}, '
                             f'{LANG_MASK}, {r[22]})')
    encounters.save(out / 'DungeonEncounter.dbc')

    heroic_lfg = {normal_id: heroic_id for normal_id, (_, heroic_id) in entries.items()}
    credit_sql = []
    for entry, credit_type, credit_entry, last, comment in table_rows('instance_encounters'):
        if int(entry) in heroic_of:
            last = heroic_lfg.get(int(last), 0) if int(last) else 0
            credit_sql.append(f'({heroic_of[int(entry)]}, {credit_type}, {credit_entry}, {last}, '
                              f"{comment[:-1]} (Heroic)')")
    entrance_sql = []
    for dungeon, name, x, y, z, o, _ in table_rows('lfg_dungeon_template'):
        if int(dungeon) in heroic_lfg:
            entrance_sql.append(f"({heroic_lfg[int(dungeon)]}, {name[:-1]} (Heroic)', {x}, {y}, {z}, {o})")

    print(f'Wrote {out / "LFGDungeons.dbc"} ({len(entries)} heroic Classic dungeons on {len(maps)} maps) and '
          f'{out / "DungeonEncounter.dbc"} ({len(normal)} heroic encounters)')
    if not sql_out:
        return

    heroic_ids = ', '.join(str(i) for i in heroic_lfg.values())
    map_ids = ', '.join(str(m) for m in maps)
    difficulty_sql = [f"({r[0]}, {r[1]}, 1, 86400, 5, 'DUNGEON_DIFFICULTY_5PLAYER_HEROIC')"
                      for r in map_difficulty_rows(source, b'')]
    encounter_ids = ', '.join(str(i) for i in heroic_of.values())
    lines = [
        '-- Generated by client-patch/patch_heroic_dungeons.py: heroic Classic dungeons (level 60, Random Heroic).',
        '-- Do not edit.',
        '',
        '-- Their maps\' heroic difficulty (a day\'s lockout).',
        f'DELETE FROM `mapdifficulty_dbc` WHERE `ID` BETWEEN {HEROIC_MAP_DIFFICULTY_FIRST} AND '
        f'{HEROIC_MAP_DIFFICULTY_FIRST + 99};',
        'INSERT INTO `mapdifficulty_dbc` (`ID`, `MapID`, `Difficulty`, `RaidDuration`, `MaxPlayers`, '
        '`Difficultystring`) VALUES',
        ',\n'.join(difficulty_sql) + ';',
        '',
        '-- The Dungeon Finder\'s heroic entries (the heroics\' group: each, and in Random Heroic).',
        f'DELETE FROM `lfgdungeons_dbc` WHERE `ID` IN ({heroic_ids});',
        'INSERT INTO `lfgdungeons_dbc` (`ID`, `Name_Lang_enUS`, `Name_Lang_Mask`, `MinLevel`, `MaxLevel`, '
        '`Target_Level`, `Target_Level_Min`, `Target_Level_Max`, `MapID`, `Difficulty`, `Flags`, `TypeID`, '
        '`Faction`, `TextureFilename`, `ExpansionLevel`, `Order_Index`, `Group_Id`, `Description_Lang_enUS`, '
        '`Description_Lang_Mask`) VALUES',
        ',\n'.join(lfg_sql) + ';',
        '',
        '-- Their encounters on heroic, and the credit (a last encounter ends the heroic entry).',
        f'DELETE FROM `dungeonencounter_dbc` WHERE `ID` IN ({encounter_ids});',
        'INSERT INTO `dungeonencounter_dbc` (`ID`, `MapID`, `Difficulty`, `OrderIndex`, `Bit`, `Name_Lang_enUS`, '
        '`Name_Lang_Mask`, `SpellIconID`) VALUES',
        ',\n'.join(encounter_sql) + ';',
        f'DELETE FROM `instance_encounters` WHERE `entry` IN ({encounter_ids});',
        'INSERT INTO `instance_encounters` (`entry`, `creditType`, `creditEntry`, `lastEncounterDungeon`, '
        '`comment`) VALUES',
        ',\n'.join(credit_sql) + ';',
        '',
        '-- The Dungeon Finder\'s entrances.',
        f'DELETE FROM `lfg_dungeon_template` WHERE `dungeonId` IN ({heroic_ids});',
        'INSERT INTO `lfg_dungeon_template` (`dungeonId`, `name`, `position_x`, `position_y`, `position_z`, '
        '`orientation`) VALUES',
        ',\n'.join(entrance_sql) + ';',
        '',
        '-- Their spawns on heroic too.',
        f'UPDATE `creature` SET `spawnMask` = `spawnMask` | 2 WHERE `map` IN ({map_ids});',
        f'UPDATE `gameobject` SET `spawnMask` = `spawnMask` | 2 WHERE `map` IN ({map_ids});',
        '',
    ]
    sql_out.write_text('\n'.join(lines))
    print(f'Wrote {sql_out}')


if __name__ == '__main__':
    main()
