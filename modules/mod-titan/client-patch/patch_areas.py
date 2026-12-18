#!/usr/bin/env python3
"""Areas (WoW 3.3.5a): flying in Dalaran, and Seething Grotto's zone.

Wrath made Dalaran a no-fly zone: AreaTable.dbc's flag 0x20000000 (AREA_FLAG_NO_FLY_ZONE) on the city (4395) and most
of its subzones, so the client refused to summon a flying mount there and would not let one fly. This clears it on
Dalaran and every area in it; the server clears its own copy at startup (src/dalaran_flight.cpp) and drops Restricted
Flight Area's rows (titan_dalaran_flight.sql).

Seething Grotto (map 725, build_seething_grotto.py) gets a zone of its own (Elwynn Forest's row under the map's name,
no faction's) and a subzone over the withered raid entrance (The Withering: Deadwind Pass's ambience and music); the
map's tiles name them. The server's copy: titan_seething_grotto.sql (areatable_dbc).

Usage: python3 patch_areas.py <dir with original DBCs> <output dir>
"""

import sys
from pathlib import Path

import build_seething_grotto as grotto
from patch_items import Dbc

AREA_FIELDS = 36
ZONE_DALARAN = 4395
NO_FLY_ZONE = 0x20000000
ELWYNN, DEADWIND, RIDGEPOINT = 12, 41, 798


def grotto_areas(areas):
    """Seething Grotto's zone and subzone rows: ID, map, parent, explore bit, flags, sounds, ambience, music, intro,
    level, name (16 locales, mask), factions, liquids, min elevation, ambient multiplier, light."""
    zone = list(areas.rows[ELWYNN])
    zone[0:4] = [grotto.ZONE_AREA, grotto.MAP_ID, 0, grotto.ZONE_BIT]
    zone[11:27] = [areas.add_string(grotto.MAP_NAME)] + [0] * 15
    zone[28] = 0
    sub = list(areas.rows[RIDGEPOINT])
    sub[0:4] = [grotto.SUBZONE_AREA, grotto.MAP_ID, grotto.ZONE_AREA, grotto.SUBZONE_BIT]
    sub[5:11] = list(areas.rows[DEADWIND][5:10]) + [0]
    sub[11:27] = [areas.add_string(grotto.SUBZONE_NAME)] + [0] * 15
    sub[28] = 0
    for row in (zone, sub):
        assert row[0] not in areas.rows
        assert all(r[3] != row[3] for r in areas.rows.values())
        areas.rows[row[0]] = tuple(row)
    return zone, sub


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    areas = Dbc(source / 'AreaTable.dbc', AREA_FIELDS)
    opened = 0
    for key, row in list(areas.rows.items()):
        # ID, map, zone (0: a zone itself), explore flag, flags
        if (row[0] == ZONE_DALARAN or row[2] == ZONE_DALARAN) and row[4] & NO_FLY_ZONE:
            row = list(row)
            row[4] &= ~NO_FLY_ZONE
            areas.rows[key] = tuple(row)
            opened += 1
    zone, sub = grotto_areas(areas)
    areas.save(out / 'AreaTable.dbc')
    print(f'AreaTable.dbc: flying allowed in Dalaran ({opened} areas); {grotto.MAP_NAME} {zone[0]}, '
          f'{grotto.SUBZONE_NAME} {sub[0]}')


if __name__ == '__main__':
    main()
