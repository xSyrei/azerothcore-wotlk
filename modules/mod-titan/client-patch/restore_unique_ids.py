#!/usr/bin/env python3
"""Give an edited tile (maps/World/Maps/<map>/) back Blizzard's object IDs.

Every placed model and building (MDDF, MODF) carries a unique ID. A building that spans tiles, Stormwind's city
above all, is placed in each of them under the same ID, and the client draws it once. Noggit numbers everything
afresh when it saves a tile, so Syrei's Northshire tile (Azeroth_32_48) placed a second Stormwind beside the one
the tiles next to it place: the two copies fought, and the city's doodads, its NPCs and the players in it blinked in
and out. A few new doodad IDs also clashed with doodads of Azeroth_31_49.

Each placement found in Blizzard's tile (same model, same spot, or within MOVED yards) gets its original ID back;
one added in Noggit gets an ID from EDITED_IDS up, which no Blizzard tile uses. Each tile has its own block of PER_TILE IDs there, so
the new doodads of two neighbouring tiles never share one.

usage: python3 restore_unique_ids.py [Azeroth_X_Y Kalimdor_X_Y ...]       (default: every edited world tile)
"""

import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_seething_grotto as grotto  # noqa: E402  (source(): Blizzard's tile, from the CDN, cached)
from adt import ADT  # noqa: E402

MAPS = HERE / 'maps' / 'World' / 'Maps'
WORLDS = ['Azeroth', 'Kalimdor']
EDITED_IDS = 0x7E000000                 # far above Blizzard's (under a million) and Noggit's own counters
MOVED = 30                              # yards a placement may have moved and keep its ID
PER_TILE = 4096                         # (world, x, y) picks the block; tops out under 0x80000000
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


def restore(tile, shared):
    """shared: (model name, position) -> ID of the new placements already numbered in this run, so a new building
    that spans tiles (Noggit writes it into each) gets one ID everywhere."""
    path = MAPS / tile.split('_')[0] / f'{tile}.adt'
    adt, original = ADT(path.read_bytes()), ADT(grotto.source(f'{tile}.adt'))
    world, x, y = tile.split('_')
    next_id = EDITED_IDS + ((WORLDS.index(world) * 64 + int(x)) * 64 + int(y)) * PER_TILE
    first, report = next_id, []
    for chunk, size, names_tag, ids_tag in KINDS:
        known = {}
        for _, uid, key in placements(original, chunk, size, names_tag, ids_tag):
            known.setdefault(key, []).append(uid)
        data, kept, moved, added = adt.top.get(chunk, bytearray()), 0, 0, 0
        rows, unmatched = placements(adt, chunk, size, names_tag, ids_tag), []
        for row, _, key in rows:
            if known.get(key):
                struct.pack_into('<I', data, row + 4, known[key].pop(0))
                kept += 1
            else:
                unmatched.append((row, key))
        # Moved a little (the Goldshire inn, by two yards): keep the ID of the nearest leftover copy of the model.
        left = [(key, uid) for key, uids in known.items() for uid in uids]
        for row, key in unmatched:
            near = [(distance(key[1], k[1]), i) for i, (k, _) in enumerate(left) if k[0] == key[0]]
            near = min(near, default=None)
            if near and near[0] <= MOVED:
                uid = left.pop(near[1])[1]
                moved += 1
            elif key in shared:
                uid = shared[key]
                added += 1
            else:
                uid, next_id = next_id, next_id + 1
                shared[key] = uid
                added += 1
            struct.pack_into('<I', data, row + 4, uid)
        report.append(f'{chunk}: {kept} with Blizzard\'s ID, {moved} moved, {added} new')
    if next_id - first > PER_TILE:
        raise SystemExit(f'{tile}: {next_id - first} new placements, more than PER_TILE')
    path.write_bytes(adt.pack())
    print(f'{tile}: ' + '; '.join(report))


def distance(a, b):
    return ((a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


def main():
    tiles = sys.argv[1:] or sorted(p.stem for world in WORLDS for p in (MAPS / world).glob(f'{world}_*.adt'))
    shared = {}
    for tile in tiles:
        restore(tile, shared)


if __name__ == '__main__':
    main()
