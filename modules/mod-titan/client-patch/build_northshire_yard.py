"""RETIRED: the tile is now hand-built in Noggit (Syrei's Azeroth_32_48.adt in maps/, the drill yard's fences, props,
paths and ground), so this script refuses to run unless asked with --force, which would throw that work away.
After a new save from Noggit, run restore_unique_ids.py (Noggit renumbers the tile's objects; see the README).

The Northshire drill yard: Northshire Abbey's lawn, south of Silas Darkmoon and the Keeper of the Ember, levelled
for the training grounds (.trainingground, src/starter_zones.cpp, lays its stations on it).

Edits the map tile World\\Maps\\Azeroth\\Azeroth_32_48.adt (the newest copy is in the client's patch.MPQ) in place:
- the ground inside an ellipse about YARD_CENTER (YARD_AX yd north-south, YARD_AY yd east-west) is set to
  YARD_HEIGHT, and blended back to the old ground out to BLEND times the ellipse (smoothstep);
- its lighting normals are recomputed where the ground moved (stored as (-dz/dx, -dz/dy, 1) * 127, world X Y Z);
- tree T597 (an Elwynn tree whose trunk stood in the yard's south-east corner, uniqueId 10449) is removed: sunk
  far under the ground and shrunk, so no chunk's doodad references change, and its baked shadow is cleared;
- every other doodad in the moved ground (bushes, grass, the trees at the edge) moves up or down with it.

The server keeps its own copy of this ground: after a client patch with this tile, extract maps and vmaps again from
a client with the patch (the tile is maps/0004832.map there) and copy them to the server; until then the server's
ground there is up to a few yards off and still has the old tree for line of sight.

usage: python3 build_northshire_yard.py <original Azeroth_32_48.adt>
       (fetch it with: python3 mpq_fetch.py 'World\\Maps\\Azeroth\\Azeroth_32_48.adt' <out> patch.MPQ)
writes maps/World/Maps/Azeroth/Azeroth_32_48.adt, which build_patch.py packs into patch-6.MPQ.
"""
import math
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).parent
OUT = HERE / 'maps' / 'World' / 'Maps' / 'Azeroth' / 'Azeroth_32_48.adt'

TILE = 533.3333333
UNIT = TILE / 16 / 8
MAX_COORD = 32 * TILE

YARD_CENTER = (-8975.0, -146.0)  # world X (north), Y (west)
YARD_AX, YARD_AY = 28.0, 21.0    # semi-axes, yd: along X (north-south), along Y (east-west)
YARD_HEIGHT = 82.5
BLEND = 1.6                      # the old ground returns at 1.6 times the ellipse
REMOVED_DOODADS = {10449: 9.0}   # uniqueId: radius (yd) of baked shadow to clear
ORIGINAL_SIZE = 1824447


def chunks(d, start, end):
    i = start
    while i + 8 <= end:
        tag = d[i:i + 4][::-1].decode('latin1')
        size = struct.unpack_from('<I', d, i + 4)[0]
        yield tag, i + 8, size
        i += 8 + size


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def weight(x, y):
    """1 inside the yard, easing to 0 at BLEND times its ellipse."""
    r = math.hypot((x - YARD_CENTER[0]) / YARD_AX, (y - YARD_CENTER[1]) / YARD_AY)
    return 1.0 - smoothstep((r - 1.0) / (BLEND - 1.0))


def vertex_xy(px, py, v):
    row, col = divmod(v, 17)
    if col < 9:
        return px - row * UNIT, py - col * UNIT
    return px - (row + 0.5) * UNIT, py - (col - 9 + 0.5) * UNIT


def build(src):
    d = bytearray(pathlib.Path(src).read_bytes())
    if len(d) != ORIGINAL_SIZE:
        raise SystemExit(f'{src}: {len(d)} bytes, expected the patch.MPQ tile ({ORIGINAL_SIZE})')
    top, mcnk = {}, []
    for tag, off, size in chunks(d, 0, len(d)):
        if tag == 'MCNK':
            mcnk.append(off)
        else:
            top[tag] = (off, size)

    # The ground: new absolute heights, and how far each vertex moved.
    heights, moved = {}, {}
    chunk_info = []
    for off in mcnk:
        ofs_h, ofs_n = struct.unpack_from('<II', d, off + 0x14)
        ofs_sh, size_sh = struct.unpack_from('<II', d, off + 0x2C)
        px, py, pz = struct.unpack_from('<3f', d, off + 0x68)
        flags = struct.unpack_from('<I', d, off)[0]
        hoff, noff = off + ofs_h, off + ofs_n           # the offsets count from the chunk's header (off - 8)
        chunk_info.append((off, hoff, noff, off + ofs_sh if flags & 1 else None, size_sh, px, py, pz))
        for v in range(145):
            x, y = vertex_xy(px, py, v)
            h = pz + struct.unpack_from('<f', d, hoff + 4 * v)[0]
            w = weight(x, y)
            new = h + (YARD_HEIGHT - h) * w
            heights[(round(x * 4), round(y * 4))] = new
            if w > 0:
                moved[(round(x * 4), round(y * 4))] = new - h
                struct.pack_into('<f', d, hoff + 4 * v, new - pz)

    def height_at(x, y):
        return heights.get((round(x * 4), round(y * 4)))

    def ground_shift(x, y):
        """How far the ground moved at (x, y): the nearest outer vertex's move."""
        best = min(moved, key=lambda k: (k[0] / 4 - x) ** 2 + (k[1] / 4 - y) ** 2, default=None)
        if best is None or math.hypot(best[0] / 4 - x, best[1] / 4 - y) > UNIT:
            return 0.0
        return moved[best]

    # Normals where the ground moved (and one ring around it).
    for off, hoff, noff, _, _, px, py, pz in chunk_info:
        for v in range(145):
            x, y = vertex_xy(px, py, v)
            if weight(x, y) <= 0 and weight(x, y + 2 * UNIT) <= 0 and weight(x + 2 * UNIT, y) <= 0 \
                    and weight(x - 2 * UNIT, y) <= 0 and weight(x, y - 2 * UNIT) <= 0:
                continue
            xs = [height_at(x + UNIT, y), height_at(x - UNIT, y)]
            ys = [height_at(x, y + UNIT), height_at(x, y - UNIT)]
            if None in xs or None in ys:
                continue
            dzdx, dzdy = (xs[0] - xs[1]) / (2 * UNIT), (ys[0] - ys[1]) / (2 * UNIT)
            length = math.sqrt(dzdx * dzdx + dzdy * dzdy + 1)
            struct.pack_into('<3b', d, noff + 3 * v, *(round(127 * c / length) for c in (-dzdx, -dzdy, 1.0)))

    # Doodads: the removed tree sinks out of sight, the rest ride the ground.
    off, size = top['MDDF']
    removed = []
    for k in range(size // 36):
        at = off + 36 * k
        uid = struct.unpack_from('<I', d, at + 4)[0]
        fx, fy, fz = struct.unpack_from('<3f', d, at + 8)
        x, y = MAX_COORD - fz, MAX_COORD - fx
        if uid in REMOVED_DOODADS:
            struct.pack_into('<f', d, at + 12, fy - 500.0)
            struct.pack_into('<H', d, at + 32, 1)              # scale 1/1024
            removed.append((x, y, REMOVED_DOODADS[uid]))
            continue
        shift = ground_shift(x, y)
        if shift:
            struct.pack_into('<f', d, at + 12, fy + shift)
    if len(removed) != len(REMOVED_DOODADS):
        raise SystemExit('a doodad to remove was not found')

    # Baked shadows (64 x 64 bits a chunk, rows along X) under the removed trees.
    for off, hoff, noff, shoff, size_sh, px, py, pz in chunk_info:
        if shoff is None:
            continue
        sh = shoff + 8
        for row in range(64):
            for col in range(64):
                x, y = px - (row + 0.5) * TILE / 16 / 64, py - (col + 0.5) * TILE / 16 / 64
                if any(math.hypot(x - rx, y - ry) < r for rx, ry, r in removed):
                    byte = sh + row * 8 + col // 8
                    d[byte] &= ~(1 << (col % 8)) & 0xFF

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(bytes(d))
    print(f'wrote {OUT.relative_to(HERE)}: {len(moved)} vertices moved, {len(removed)} tree removed')


if __name__ == '__main__':
    if '--force' not in sys.argv:
        sys.exit('Retired: maps/.../Azeroth_32_48.adt is hand-built in Noggit now; --force would overwrite it.')
    build([a for a in sys.argv[1:] if a != '--force'][0])
