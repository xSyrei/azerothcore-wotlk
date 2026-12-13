#!/usr/bin/env python3
"""Areas (WoW 3.3.5a): flying in Dalaran.

Wrath made Dalaran a no-fly zone: AreaTable.dbc's flag 0x20000000 (AREA_FLAG_NO_FLY_ZONE) on the city (4395) and most
of its subzones, so the client refused to summon a flying mount there and would not let one fly. This clears it on
Dalaran and every area in it; the server clears its own copy at startup (src/dalaran_flight.cpp) and drops Restricted
Flight Area's rows (titan_dalaran_flight.sql).

Usage: python3 patch_areas.py <dir with original DBCs> <output dir>
"""

import sys
from pathlib import Path

from patch_items import Dbc

AREA_FIELDS = 36
ZONE_DALARAN = 4395
NO_FLY_ZONE = 0x20000000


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
    areas.save(out / 'AreaTable.dbc')
    print(f'AreaTable.dbc: flying allowed in Dalaran ({opened} areas)')


if __name__ == '__main__':
    main()
