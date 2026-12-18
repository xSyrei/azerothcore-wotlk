#!/usr/bin/env python3
"""Give an edited Azeroth tile (maps/World/Maps/Azeroth/) back Blizzard's object IDs.

Every placed model and building (MDDF, MODF) carries a unique ID. A building that spans tiles, Stormwind's city
above all, is placed in each of them under the same ID, and the client draws it once. Noggit numbers everything
afresh when it saves a tile, so Syrei's Northshire tile (Azeroth_32_48) placed a second Stormwind beside the one
the tiles next to it place: the two copies fought, and the city's doodads, its NPCs and the players in it blinked in
and out. A few new doodad IDs also clashed with doodads of Azeroth_31_49.

Each placement found in Blizzard's tile (same model, same spot) gets its original ID back; one added in Noggit gets
an ID from EDITED_IDS up, which no Blizzard tile uses.

usage: python3 restore_unique_ids.py [Azeroth_X_Y ...]       (default: every edited Azeroth tile)
"""

import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_seething_grotto as grotto  # noqa: E402  (source(): Blizzard's tile, from the CDN, cached)
from adt import ADT  # noqa: E402

TILES = HERE / 'maps' / 'World' / 'Maps' / 'Azeroth'
EDITED_IDS = 0x7E000000                 # far above Blizzard's (under a million) and Noggit's own counters
# (placement chunk, its row size, names chunk, name offsets chunk)
KINDS = [('MDDF', 36, 'MMDX', 'MMID'), ('MODF', 64, 'MWMO', 'MWID')]


def placements(adt, chunk, size, names_tag, ids_tag):
    """(row offset, unique ID, (model name, position)) of each placement."""
    raw, ids = bytes(adt.top[names_tag]), bytes(adt.top[ids_tag])
    offsets = [struct.unpack_from('<I', ids, i)[0] for i in range(0, len(ids), 4)]
    data, out = bytes(adt.top.get(chunk, b'')), []
    for row in range(0, len(data), size):
        name_id, uid = struct.unpack_from('<II', data, row)
        start = offsets[name_id]
        name = raw[start:raw.index(b'\0', start)].decode('latin1').lower().replace('/', '\\')
        position = tuple(round(v, 1) for v in struct.unpack_from('<3f', data, row + 8))
        out.append((row, uid, (name, position)))
    return out


def restore(tile):
    path = TILES / f'{tile}.adt'
    adt, original = ADT(path.read_bytes()), ADT(grotto.source(f'{tile}.adt'))
    next_id, report = EDITED_IDS, []
    for chunk, size, names_tag, ids_tag in KINDS:
        known = {}
        for _, uid, key in placements(original, chunk, size, names_tag, ids_tag):
            known.setdefault(key, []).append(uid)
        data, kept, added = adt.top.get(chunk, bytearray()), 0, 0
        for row, _, key in placements(adt, chunk, size, names_tag, ids_tag):
            if known.get(key):
                uid = known[key].pop(0)
                kept += 1
            else:
                uid, next_id = next_id, next_id + 1
                added += 1
            struct.pack_into('<I', data, row + 4, uid)
        report.append(f'{chunk}: {kept} with Blizzard\'s ID, {added} new')
    path.write_bytes(adt.pack())
    print(f'{tile}: ' + '; '.join(report))


def main():
    tiles = sys.argv[1:] or sorted(p.stem for p in TILES.glob('Azeroth_*.adt'))
    for tile in tiles:
        restore(tile)


if __name__ == '__main__':
    main()
