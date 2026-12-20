#!/usr/bin/env python3
"""Seething Grotto (map 725): eastern Elwynn Forest as a map of its own, and a withered raid entrance in it.

The map is nine of Azeroth's tiles (33-35 x 48-50: Stone Cairn Lake, Eastvale Logging Camp, the Tower of Azora,
Brackwell Pumpkin Patch, Ridgepoint Tower and the river down to the Duskwood and Redridge borders), copied under the
same X_Y as World\\Maps\\SeethingGrotto\\SeethingGrotto_X_Y.adt, with a WDT listing them and a WDL (the far-off
ground) holding only theirs. Map.dbc's row (hd/make_atmosphere.py), its zone and subzone (patch_areas.py) and its
lights (make_atmosphere.py: Elwynn's sky for the whole map, Deadwind Pass's over the site) come from the constants
here.

The raid entrance, east of Ridgepoint Tower where the ground runs flat up to the rocky knoll of Three Corners: a
small deserted hollow withering badly. Everything is placed in the "site frame": yards east (E) and south (S) of
tile 34_50's north-west corner.
- The blight: a ragged circle round CENTER (full inside R_IN, gone at R_OUT, its edge pushed in and out by noise)
  and round the gate. The grass gives way to Eastern Plaguelands' dead grass with patches of Deadwind Pass's dirt;
  rock stays rock; a dirt track runs from the hollow to the gate, and the ground cracks green near it
  (Felwood's GreenCracks). Vertex shading (MCCV) darkens it brown-grey, sickly green by the gate; the grass and
  baked shadows go there.
- The gate: the Blasted Lands' broken gate arch on its pillars, at the knoll's west foot, facing west, an instance
  portal's green swirl in it, broken walls running into the rock either side, on ground levelled for it (PAD).
- About it: Elwynn's living trees turn to dead ones in place (Deadwind Pass, Blasted Lands, Stranglethorn and
  Duskwood's), bushes thin out and the butterflies and birds go; more dead trees, stumps and fallen logs; a ruined
  cottage with its chimney and a hanging tree; a few graves; standing stones along the track; bones and skeletons;
  green slime pools and a green fog by the gate. The deserted camp already there (crates, barrels, a chair, a
  lantern, a sword) stays.

Every random choice is seeded (725), so the same tiles come out each time. Noggit opens the map once the client has
Map.dbc's row (patch-enUS-8.MPQ); hand edits made there replace this script's output (copy them into maps/).

The server needs the map too: map_dbc and areatable_dbc rows (data/sql/db-world/titan_seething_grotto.sql), then
maps, vmaps and mmaps extracted for map 725 from a client with the patch. .tele SeethingGrotto goes to the gate.

usage: python3 build_seething_grotto.py
       (fetches Azeroth's tiles, WDT and WDL from the client's MPQs on the CDN into .cache/azeroth/ the first time)
writes maps/World/Maps/SeethingGrotto/, which build_patch.py packs into patch-6.MPQ.
"""
import math
import random
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MAP_ID = 725
MAP_DIR = 'SeethingGrotto'
MAP_NAME = 'Seething Grotto'
ZONE_AREA, SUBZONE_AREA = 4988, 4989     # AreaTable.dbc (stock's last is 4987)
ZONE_BIT, SUBZONE_BIT = 3618, 3619       # their exploration bits (stock's last is 3617)
SUBZONE_NAME = 'The Withering'
TILES = [(x, y) for x in (33, 34, 35) for y in (48, 49, 50)]
ARCHIVES = ['patch-3.MPQ', 'patch-2.MPQ', 'patch.MPQ', 'lichking.MPQ', 'expansion.MPQ', 'common-2.MPQ', 'common.MPQ']
CACHE = HERE / '.cache' / 'azeroth'
OUT = HERE / 'maps' / 'World' / 'Maps' / MAP_DIR

TILE = 1600 / 3
CHUNK = TILE / 16
UNIT = CHUNK / 8
MAXC = 32 * TILE
FRAME = (34, 50)                         # the site frame's tile

CENTER = (505.0, 145.0)
R_IN, R_OUT = 62.0, 120.0
GATE = (574.0, 135.0)
GATE_SCALE = 0.75
PAD, PAD_BLEND, PAD_HEIGHT = 20.0, 36.0, 55.0
TRACK = ((468.0, 149.0), (GATE[0] - 6, GATE[1]))
HOUSE = (445.0, 100.0)
GRAVES = (470.0, 192.0)

DEAD_GRASS = 'TILESET\\PlagueLandsEast\\EastPlaguedDeadGrass.blp'
DIRT = 'TILESET\\Deadwind Pass\\DeadwindPassDirt.blp'
CRACKS = 'TILESET\\FELWOOD\\GreenCracks.blp'
WITHERED = (112, 100, 84)                # vertex shade, RGB (127: as painted)
SICKLY = (92, 122, 86)

# Light: the whole map Elwynn's sky (Light 1's params), the site Deadwind Pass's (Light 5's), falling off between
# SITE_LIGHT_REACH yards from the hollow's middle.
MAP_LIGHT_PARAMS = (12, 13, 10, 13, 4)
SITE_LIGHT_PARAMS = (19, 20, 463, 20, 4)
SITE_LIGHT_REACH = (70.0, 150.0)

D = 'World\\AZEROTH\\'
DEAD_TREES = [  # model, weight, scale range
    (D + 'DEADWINDPASS\\PASSIVEDOODADS\\TREES\\DeadwindPassMidTree01.m2', 3, (0.8, 1.15)),
    (D + 'DEADWINDPASS\\PASSIVEDOODADS\\TREES\\DeadwindPassMidTree02.m2', 3, (0.8, 1.15)),
    (D + 'STRANGLETHORN\\PASSIVEDOODADS\\Trees\\StrangleDeadTreeNoVine.m2', 2, (0.75, 1.0)),
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\Trees\\BlastedLandsAshTree02.m2', 2, (1.1, 1.5)),
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\Trees\\BlastedLandsAshTree03.m2', 2, (1.1, 1.5)),
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\Trees\\BlastedLandsBlastedTree01.m2', 2, (1.2, 1.7)),
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\Trees\\BlastedLandsBlastedTree03.m2', 2, (1.2, 1.7)),
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskwoodSpookyTree01.m2', 1, (0.35, 0.5)),
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskwoodSpookyTree03.m2', 1, (0.35, 0.5)),
]
BIG_DEAD_TREES = [  # in place of Elwynn's big canopy trees
    (D + 'DEADWINDPASS\\PASSIVEDOODADS\\TREES\\DeadwindPassMidTree01.m2', 3, (1.0, 1.35)),
    (D + 'DEADWINDPASS\\PASSIVEDOODADS\\TREES\\DeadwindPassMidTree02.m2', 3, (1.0, 1.35)),
    (D + 'STRANGLETHORN\\PASSIVEDOODADS\\Trees\\StrangleDeadTreeNoVine.m2', 2, (0.9, 1.15)),
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskwoodSpookyTree01.m2', 1, (0.45, 0.6)),
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskwoodSpookyTree02.m2', 1, (0.4, 0.5)),
]
LOGS = [
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskwoodTreeStump01.m2', 1, (0.35, 0.5)),
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskwoodTreeStump02.m2', 1, (0.35, 0.5)),
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskWoodFallenTree.m2', 2, (1.4, 2.0)),
    (D + 'DUSKWOOD\\PASSIVEDOODADS\\Trees\\DuskWoodFallenTree02.m2', 1, (2.0, 2.8)),
    (D + 'DEADWINDPASS\\PASSIVEDOODADS\\RockTrees\\DeadwindPassRockTreeBroken01.m2', 1, (1.4, 2.0)),
    (D + 'DEADWINDPASS\\PASSIVEDOODADS\\RockTrees\\DeadwindPassRockTreeBroken02.m2', 1, (2.0, 3.0)),
]
BONES = [
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\BONES\\BlastedLandsBonePile02.m2', 3, (1.6, 2.4)),
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\BONES\\BlastedLandsBonePile03.m2', 3, (1.6, 2.4)),
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\BONES\\BlastedLandsSkull01.m2', 2, (1.6, 2.2)),
    (D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\BONES\\BlastedLandsSpine01.m2', 2, (1.6, 2.2)),
]
SKELETONS = [
    (D + 'ELWYNN\\PASSIVEDOODADS\\SKELETON\\BattleGladebskeletonhumandark.m2', 1, (1.0, 1.1)),
    (D + 'WESTFALL\\PASSIVEDOODADS\\WestfallSkeleton\\WestfallSkeleton.m2', 1, (1.0, 1.1)),
]
TOMBS = [D + 'DUSKWOOD\\PASSIVEDOODADS\\tombs\\TombStone0%d.m2' % n for n in (5, 6, 7)]
TOMB_MONUMENT = D + 'DUSKWOOD\\PASSIVEDOODADS\\tombs\\TombStoneMonument01.m2'
RUINS = D + 'DUSKWOOD\\PASSIVEDOODADS\\Ruins\\'
GATE_DIR = D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\RUINS\\'
PORTAL = 'World\\GENERIC\\ACTIVEDOODADS\\INSTANCEPORTAL\\InstancePortal_Green.m2'
HANGING_TREE = D + 'DEADWINDPASS\\PASSIVEDOODADS\\HANGINGTREE\\DeadwindHangingTree.m2'
COW = D + 'THEBLASTEDLANDS\\PASSIVEDOODADS\\BONES\\BlastedLandsBlastedCow.m2'
SLIME = 'World\\Expansion02\\Doodads\\Generic\\Scourge\\SC_SlimePool_Green.M2'
FOG = 'World\\GENERIC\\HUMAN\\PASSIVE DOODADS\\Fog\\SFX_Fog_Nasty_Green.M2'
# Half the models' footprints (yards, at scale 1), for the chunks that draw them and the ground they stand on.
RADIUS = {'DeadwindPassMidTree0': 12, 'StrangleDeadTree': 9, 'AshTree': 7, 'BlastedTree': 3, 'SpookyTree': 40,
          'Stump': 7, 'FallenTree': 7, 'RockTree': 2, 'HangingTree': 32, 'Ruins': 4, 'Chimney': 2, 'Beam': 3,
          'BrokenGateArch': 27, 'BrokenGateSide': 5, 'BrokenGateWall': 6, 'PortalRuins': 5, 'InstancePortal': 5,
          'SlimePool': 7, 'Fog': 30, 'Cow': 3}

LIVING_TREES = ('elwynntreecanopy', 'elwynntreemid', 'elwynntree0')
BUSHES = ('bush', 'flower', 'fern', 'grass', 'shrub')
CRITTERS = ('butterfly', 'bird', 'squirrel', 'rabbit', 'firefly', 'dragonfly')

FIRST_UID = 0x00E70000                   # new doodads' unique IDs


# --- noise and shapes ------------------------------------------------------------------------------------------

def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, seed):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy


def fbm(x, y, seed):
    return 0.6 * noise(x, y, seed) + 0.3 * noise(2 * x, 2 * y, seed + 1) + 0.1 * noise(4 * x, 4 * y, seed + 2)


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def segment_distance(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / (ax * ax + ay * ay)))
    return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)


def wither(E, S):
    """1 where the blight is full, 0 where the forest is untouched."""
    d = math.hypot(E - CENTER[0], (S - CENTER[1]) * 1.15) + (fbm(E / 45, S / 45, 1) - 0.5) * 44
    near_gate = 1 - smoothstep((math.hypot(E - GATE[0], S - GATE[1]) - 38) / 30)
    return max(1 - smoothstep((d - R_IN) / (R_OUT - R_IN)), near_gate)


def track(E, S):
    d = segment_distance((E, S), *TRACK) - (fbm(E / 14, S / 14, 5) - 0.5) * 6
    return 1 - smoothstep((d - 4.5) / 6)


def blight(E, S):
    """The green cracks, round the gate."""
    d = math.hypot(E - GATE[0], S - GATE[1]) - (fbm(E / 12, S / 12, 9) - 0.5) * 18
    return 1 - smoothstep((d - 14) / 16)


def dirt_patches(E, S):
    return smoothstep((fbm(E / 16, S / 16, 7) - 0.47) / 0.16)


def pad(E, S):
    return 1 - smoothstep((math.hypot(E - GATE[0], S - GATE[1]) - PAD) / (PAD_BLEND - PAD))


def world(E, S):
    """World X (north) and Y (west) of a site-frame point."""
    return MAXC - FRAME[1] * TILE - S, MAXC - FRAME[0] * TILE - E


# --- the source files ------------------------------------------------------------------------------------------

def source(name):
    """Blizzard's copy of a tile (Azeroth_X_Y.adt, Kalimdor_X_Y.adt, ...), from the CDN, cached."""
    world = name.split('_')[0]
    path = CACHE.parent / world.lower() / name
    if not path.exists():
        from mpq_fetch import RemoteMPQ
        archive = f'World\\Maps\\{world}\\' + name
        for mpq in ARCHIVES:
            data = RemoteMPQ(mpq).read(archive)
            if data:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                break
        else:
            raise SystemExit(f'{archive} is in none of {ARCHIVES}')
    return path.read_bytes()


# --- the tiles -------------------------------------------------------------------------------------------------

class Tile:
    def __init__(self, tx, ty):
        from adt import ADT
        self.tx, self.ty = tx, ty
        self.adt = ADT(source(f'Azeroth_{tx}_{ty}.adt'))
        self.E0, self.S0 = (tx - FRAME[0]) * TILE, (ty - FRAME[1]) * TILE

    def chunk_origin(self, c):
        ix, iy = struct.unpack_from('<II', c.header, 4)
        return self.E0 + ix * CHUNK, self.S0 + iy * CHUNK

    def doodads(self):
        o = self.adt.top['MDDF']
        out = []
        for k in range(len(o) // 36):
            out.append(list(struct.unpack_from('<II3f3fHH', o, 36 * k)))
        return out

    def model_name(self, name_id):
        names, ids = bytes(self.adt.top['MMDX']), self.adt.top['MMID']
        at = struct.unpack_from('<I', ids, 4 * name_id)[0]
        return names[at:names.index(b'\0', at)].decode('latin1')


def vertex_positions(E0, S0):
    """The 145 vertices of a chunk (9 x 9 outer, 8 x 8 inner, row by row) in the site frame."""
    out = []
    for row in range(17):
        for col in range(9 if row % 2 == 0 else 8):
            off = 0.0 if row % 2 == 0 else 0.5
            out.append((E0 + (col + off) * UNIT, S0 + (row // 2 + off) * UNIT))
    return out


class Ground:
    """Heights across the tiles (their outer vertices), bilinear between."""

    def __init__(self, tiles):
        self.grids = {}
        for t in tiles:
            g = [[0.0] * 129 for _ in range(129)]
            for c in t.adt.chunks:
                ix, iy = struct.unpack_from('<II', c.header, 4)
                base = struct.unpack_from('<f', c.header, 0x70)[0]
                v = struct.unpack('<145f', c.get('MCVT'))
                for r in range(9):
                    for col in range(9):
                        g[iy * 8 + r][ix * 8 + col] = base + v[r * 17 + col]
            self.grids[(t.tx, t.ty)] = g

    def __call__(self, E, S):
        tx, ty = FRAME[0] + math.floor(E / TILE), FRAME[1] + math.floor(S / TILE)
        g = self.grids[(tx, ty)]
        c, r = (E - (tx - FRAME[0]) * TILE) / UNIT, (S - (ty - FRAME[1]) * TILE) / UNIT
        i, j = min(int(r), 127), min(int(c), 127)
        fr, fc = r - i, c - j
        return (g[i][j] * (1 - fr) * (1 - fc) + g[i + 1][j] * fr * (1 - fc) + g[i][j + 1] * (1 - fr) * fc
                + g[i + 1][j + 1] * fr * fc)


def level_pad(tiles):
    """The ground under the gate, levelled to PAD_HEIGHT (blended back by PAD_BLEND), and its normals."""
    moved = []
    for t in tiles:
        for c in t.adt.chunks:
            E0, S0 = t.chunk_origin(c)
            if E0 > GATE[0] + PAD_BLEND + CHUNK or E0 + CHUNK < GATE[0] - PAD_BLEND - CHUNK \
                    or S0 > GATE[1] + PAD_BLEND + CHUNK or S0 + CHUNK < GATE[1] - PAD_BLEND - CHUNK:
                continue
            base = struct.unpack_from('<f', c.header, 0x70)[0]
            v = list(struct.unpack('<145f', c.get('MCVT')))
            for k, (E, S) in enumerate(vertex_positions(E0, S0)):
                w = pad(E, S)
                if w > 0:
                    v[k] += (PAD_HEIGHT - base - v[k]) * w
            c.set('MCVT', struct.pack('<145f', *v))
            moved.append((t, c))
    ground = Ground(tiles)
    for t, c in moved:
        E0, S0 = t.chunk_origin(c)
        normals = bytearray(c.get('MCNR'))
        for k, (E, S) in enumerate(vertex_positions(E0, S0)):
            if pad(E, S) <= 0 and math.hypot(E - GATE[0], S - GATE[1]) > PAD_BLEND + 2 * UNIT:
                continue
            dzde = (ground(E + UNIT, S) - ground(E - UNIT, S)) / (2 * UNIT)
            dzds = (ground(E, S + UNIT) - ground(E, S - UNIT)) / (2 * UNIT)
            n = math.sqrt(dzde * dzde + dzds * dzds + 1)     # stored (-dz/dX, -dz/dY, 1): X north, Y west
            struct.pack_into('<3b', normals, 3 * k, *(round(127 * x / n) for x in (dzds, dzde, 1.0)))
        c.set('MCNR', bytes(normals))
    return ground


# --- texture layers --------------------------------------------------------------------------------------------

def decode_alpha(data):
    out = []
    for row in range(64):
        line = []
        for b in data[row * 32:row * 32 + 32]:
            line += [(b & 15) / 15, (b >> 4) / 15]
        out.append(line)
    return out


def encode_alpha(alpha, fix):
    rows = [list(r) for r in alpha]
    if fix:                                      # the client reads 63 x 63 and repeats the last row and column
        for r in rows:
            r[63] = r[62]
        rows[63] = list(rows[62])
    out = bytearray()
    for r in rows:
        for k in range(32):
            lo, hi = round(r[2 * k] * 15), round(r[2 * k + 1] * 15)
            out.append(lo | hi << 4)
    return bytes(out)


CELLS = [[(cy * 8 + r) * 64 + cx * 8 + col for r in range(8) for col in range(8)] for cy in range(8) for cx in range(8)]


def is_rock(name):
    n = name.lower().rsplit('\\', 1)[-1]
    return 'rock' in n and 'road' not in n and 'gravel' not in n


def ground_kind(name):
    n = name.lower().rsplit('\\', 1)[-1]
    if is_rock(name):
        return 'rock'
    if any(k in n for k in ('dirt', 'road', 'cobble', 'gravel', 'shale', 'cracks')):
        return 'dirt'
    return 'grass'


def repaint(tile, c, names):
    """A chunk's layers repainted: the blight (dead grass, dirt), the track and the cracks. True if it changed."""
    E0, S0 = tile.chunk_origin(c)
    mx, my = E0 + CHUNK / 2, S0 + CHUNK / 2
    if math.hypot(mx - CENTER[0], (my - CENTER[1]) * 1.15) > R_OUT + 24 + CHUNK \
            and math.hypot(mx - GATE[0], my - GATE[1]) > 70 + CHUNK:
        return False
    step = CHUNK / 64
    samples = [(E0 + (col + 0.5) * step, S0 + (row + 0.5) * step) for row in range(64) for col in range(64)]
    fields = [(wither(E, S), track(E, S), blight(E, S), dirt_patches(E, S)) for E, S in samples]
    if max(max(f[0], f[1], f[2]) for f in fields) < 0.004:
        return False
    mcly = c.get('MCLY')
    layers = [list(struct.unpack_from('<4I', mcly, 16 * k)) for k in range(len(mcly) // 16)]
    mcal = c.get('MCAL') or b''
    weights = {}                                  # texture: per-pixel weight (over-blending: each layer on those below)
    info = {}
    for k, (tex, flags, ofs, effect) in enumerate(layers):
        if flags & 0x200:
            raise SystemExit(f'{tile.tx}_{tile.ty}: compressed alpha maps are not handled')
        info[tex] = (flags & ~0x300, effect)
        if k == 0:
            w = [1.0] * 4096
        else:
            a = [x for row in decode_alpha(mcal[ofs:ofs + 2048]) for x in row]
            for t in weights:
                weights[t] = [x * (1 - y) for x, y in zip(weights[t], a)]
            w = a
        weights[tex] = [x + y for x, y in zip(weights.get(tex, [0.0] * 4096), w)]
    dead, dirt, cracks = (tile.adt.index_of('MTEX', None, n) for n in (DEAD_GRASS, DIRT, CRACKS))
    for t in (dead, dirt, cracks):
        weights.setdefault(t, [0.0] * 4096)
        info.setdefault(t, (0, 0))
    rocks = {t for t in weights if is_rock(names[t] if t < len(names) else '')}
    for p, (f, tr, bl, patch) in enumerate(fields):
        if max(f, tr, bl) <= 0:
            continue
        soft = sum(weights[t][p] for t in weights if t not in rocks)
        rock_keep = 1 - 0.25 * f
        share = soft * f + sum(weights[t][p] for t in rocks) * (1 - rock_keep)
        for t in weights:
            weights[t][p] *= rock_keep if t in rocks else (1 - f)
        weights[dead][p] += share * (1 - patch)
        weights[dirt][p] += share * patch
        for amount, target in ((tr * 0.9, dirt), (bl * 0.85, cracks)):
            if amount > 0:
                for t in weights:
                    if t != target:
                        weights[target][p] += weights[t][p] * amount
                        weights[t][p] *= 1 - amount
    kept = sorted(weights, key=lambda t: -sum(weights[t]))[:4]
    kept = [t for t in kept if sum(weights[t]) > 0.5] or kept[:1]
    all_names = tile.adt.names('MTEX')
    for t in list(weights):                       # a dropped texture's share goes to a kept one of its kind (grass to
        if t in kept:                             # grass, dirt to dirt), else to the strongest kept one there
            continue
        alike = [k for k in kept if ground_kind(all_names[k]) == ground_kind(all_names[t])]
        for p, x in enumerate(weights[t]):
            if x:
                best = max(alike or kept, key=lambda k: weights[k][p])
                weights[best][p] += x
        del weights[t]
    for p in range(4096):
        total = sum(weights[t][p] for t in kept) or 1.0
        for t in kept:
            weights[t][p] /= total

    fix = not c.u32(0) & 0x8000
    new_layers, alpha_maps, running = [], b'', [0.0] * 4096
    for k, t in enumerate(kept):
        flags, effect = info[t]
        running = [x + y for x, y in zip(running, weights[t])]
        if k == 0:
            new_layers.append(struct.pack('<4I', t, flags, 0, effect))
            continue
        a = [weights[t][p] / running[p] if running[p] > 1e-6 else 0.0 for p in range(4096)]
        new_layers.append(struct.pack('<4I', t, flags | 0x100, len(alpha_maps), effect))
        alpha_maps += encode_alpha([a[r * 64:r * 64 + 64] for r in range(64)], fix)
    c.set('MCLY', b''.join(new_layers))
    c.set('MCAL', alpha_maps, after='MCSH' if c.get('MCSH') is not None else 'MCRF')
    c.u32(0x0C, len(kept))

    # The low-detail texture map (8 x 8, 2 bits: the strongest layer), and no grass where it withered.
    pred, no_grass = bytearray(16), bytearray(8)
    for cy in range(8):
        for cx in range(8):
            cell = CELLS[cy * 8 + cx]
            best = max(range(len(kept)), key=lambda k: sum(weights[kept[k]][p] for p in cell))
            i = cy * 8 + cx
            pred[i // 4] |= best << (2 * (i % 4))
            if sum(fields[p][0] for p in cell) / len(cell) > 0.35:
                no_grass[cy] |= 1 << cx
    c.header[0x40:0x50] = pred
    old = c.header[0x50:0x58]
    c.header[0x50:0x58] = bytes(a | b for a, b in zip(old, no_grass))

    # Baked shadows go where it withered (the living trees that cast them are gone).
    shadow = c.get('MCSH')
    if shadow is not None and c.u32(0) & 1:
        shadow = bytearray(shadow)
        for p, f in enumerate(fields):
            if f[0] > 0.45:
                row, col = divmod(p, 64)
                shadow[row * 8 + col // 8] &= ~(1 << (col % 8)) & 0xFF
        c.set('MCSH', bytes(shadow))

    # Vertex shading: brown-grey, sickly green by the gate.
    shade = bytearray()
    for E, S in vertex_positions(E0, S0):
        f, g = wither(E, S), blight(E, S) * 0.8
        rgb = [127 + (w - 127) * f for w in WITHERED]
        rgb = [x + (s - x) * g for x, s in zip(rgb, SICKLY)]
        r, gr, b = (max(0, min(255, round(x))) for x in rgb)
        shade += bytes((b, gr, r, 127))
    c.set('MCCV', bytes(shade))
    c.u32(0, c.u32(0) | 0x40)
    return True


# --- doodads ---------------------------------------------------------------------------------------------------

def radius_of(name):
    for key, r in RADIUS.items():
        if key.lower() in name.lower():
            return r
    return 2


def pick(rng, choices):
    total = sum(w for _, w, _ in choices)
    x = rng.uniform(0, total)
    for name, w, scales in choices:
        x -= w
        if x <= 0:
            return name, rng.uniform(*scales)
    return choices[-1][0], rng.uniform(*choices[-1][2])


def yaw_along(direction_deg):
    """rot_y that lays the model's X axis along a ground direction (degrees from east toward south)."""
    return -90.0 - direction_deg


def design(rng, ground, kept_spots, camp):
    """The new doodads: (model, E, S, rot_y, scale, z offset, z) with z None for the ground under it."""
    out = []

    def add(name, E, S, rot, scale, dz=0.0, z=None):
        out.append((name, E, S, rot, scale, dz, z))

    # The gate: arch on its pillars, the portal in it, walls into the rock either side; on the levelled pad.
    g, rot = GATE_SCALE, yaw_along(0)
    add(GATE_DIR + 'BrokenGateArch.m2', GATE[0], GATE[1], rot, g, -1.2 * g, PAD_HEIGHT)
    add(GATE_DIR + 'BrokenGateSide01.m2', GATE[0], GATE[1] + 22 * g, rot, g, 0, PAD_HEIGHT)
    add(GATE_DIR + 'BrokenGateSide02.m2', GATE[0], GATE[1] - 22 * g, rot, g, 0, PAD_HEIGHT)
    add(GATE_DIR + 'BrokenGateWall.m2', GATE[0] + 3, GATE[1] + 33 * g, rot - 12, g, -1.0)
    add(GATE_DIR + 'BrokenGateWall.m2', GATE[0] + 3, GATE[1] - 33 * g, rot + 12, g, -1.0)
    add(PORTAL, GATE[0], GATE[1], rot, 1.8, 1.0, PAD_HEIGHT)
    add(FOG, GATE[0] - 10, GATE[1], 0, 0.3, 0)

    # Standing stones along the track.
    (ax, ay), (bx, by) = TRACK
    length = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / length, (bx - ax) / length
    for k, t in enumerate((0.22, 0.48, 0.74)):
        for side in (-1, 1):
            name = GATE_DIR + ('BlastedLandsPortalRuins02.m2' if (k + side) % 2 else 'BlastedLandsPortalRuins03.m2')
            px, py = ax + (bx - ax) * t + side * 11 * nx, ay + (by - ay) * t + side * 11 * ny
            add(name, px + rng.uniform(-1.5, 1.5), py + rng.uniform(-1.5, 1.5), rng.uniform(0, 360),
                rng.uniform(0.85, 1.1), -0.8)
    add(GATE_DIR + 'BlastedLandsPortalRuins01.m2', 505, 168, rng.uniform(0, 360), 0.9, -0.6)
    add(GATE_DIR + 'BlastedLandsPortalRuins01.m2', 532, 118, rng.uniform(0, 360), 0.8, -0.6)

    # The ruined cottage, its chimney, a beam, a hanging tree.
    hx, hy = HOUSE
    add(RUINS + 'DuskwoodRuinsFoundation01.m2', hx, hy, yaw_along(0), 1.2, -0.3)
    add(RUINS + 'DuskwoodRuins01.m2', hx - 1, hy - 6.5, yaw_along(0), 1.2, -0.2)
    add(RUINS + 'DuskwoodRuins03.m2', hx - 8, hy, yaw_along(90), 1.2, -0.2)
    add(RUINS + 'DuskwoodChimney01.m2', hx - 7, hy - 6, yaw_along(0), 1.1, -0.3)
    add(RUINS + 'DuskwoodRuinsBeam.m2', hx + 5, hy + 9, rng.uniform(0, 360), 1.2, -0.1)
    add(RUINS + 'DuskwoodRuins04.m2', hx + 9, hy + 3, yaw_along(80), 1.1, -0.2)
    add(HANGING_TREE, hx - 22, hy + 16, rng.uniform(0, 360), 0.45, -1.0)

    # Graves.
    gx, gy = GRAVES
    for row in range(2):
        for col in range(3):
            add(rng.choice(TOMBS), gx + col * 4.2 + rng.uniform(-0.6, 0.6), gy + row * 4.5 + rng.uniform(-0.6, 0.6),
                rng.uniform(-10, 10), rng.uniform(1.1, 1.4), -0.1)
    add(TOMB_MONUMENT, gx - 6, gy + 2.2, yaw_along(-90), 1.1, -0.1)

    # Slime pools by the gate (not on the track).
    for angle, r in ((130, 26), (232, 27), (168, 40)):
        a = math.radians(angle)
        add(SLIME, GATE[0] + r * math.cos(a), GATE[1] + r * math.sin(a), rng.uniform(0, 360),
            rng.uniform(0.75, 1.0), -0.6)

    # Dead trees, stumps and logs scattered through the hollow, clear of the track, ruins, graves, camp and gate.
    taken = list(kept_spots)

    def clear(E, S, gap):
        if segment_distance((E, S), *TRACK) < 14 or math.hypot(E - hx, S - hy) < 24 \
                or math.hypot(E - gx, S - gy) < 15 or math.hypot(E - GATE[0], S - GATE[1]) < 36 \
                or (camp and math.hypot(E - camp[0], S - camp[1]) < 18) or ground(E, S) < 33:
            return False
        return all(math.hypot(E - x, S - y) >= gap for x, y in taken)

    def scatter(choices, count, rmin, rmax, gap, dz):
        placed, tries = 0, 0
        while placed < count and tries < 4000:
            tries += 1
            a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(rmin * rmin, rmax * rmax))
            E, S = CENTER[0] + r * math.cos(a), CENTER[1] + r * math.sin(a) / 1.15
            if wither(E, S) < 0.5 or not clear(E, S, gap):
                continue
            name, scale = pick(rng, choices)
            add(name, E, S, rng.uniform(0, 360), scale, dz)
            taken.append((E, S))
            placed += 1

    scatter(DEAD_TREES, 18, 28, 112, 15, -0.6)
    scatter(LOGS, 9, 10, 105, 9, -0.3)

    # Bones about the gate and the track, skeletons through the hollow, a long-dead cow.
    for _ in range(22):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(10, 42)
        E, S = GATE[0] - 6 + r * math.cos(a), GATE[1] + r * math.sin(a)
        if ground(E, S) > PAD_HEIGHT + 8:
            continue
        name, scale = pick(rng, BONES)
        add(name, E, S, rng.uniform(0, 360), scale, -0.05)
    for _ in range(7):
        t = rng.uniform(0, 1)
        E, S = ax + (bx - ax) * t + rng.uniform(-14, 14), ay + (by - ay) * t + rng.uniform(-14, 14)
        name, scale = pick(rng, SKELETONS)
        add(name, E, S, rng.uniform(0, 360), scale, -0.05)
    add(COW, 488, 122, rng.uniform(0, 360), 1.2, -0.2)
    return out


def place(tiles, ground):
    """Doodads: the living ones in the blight turn dead or go; the design's added. Returns a summary."""
    rng = random.Random(MAP_ID)
    by_tile = {(t.tx, t.ty): t for t in tiles}
    camp_spots, kept_spots, summary = [], [], {'turned dead': 0, 'removed': 0, 'added': 0}
    removals = {}
    for t in tiles:
        rows = t.doodads()
        gone = set()
        for k, d in enumerate(rows):
            name = t.model_name(d[0]).lower().rsplit('\\', 1)[-1]
            E, S = d[2] - FRAME[0] * TILE, d[4] - FRAME[1] * TILE
            f = wither(E, S)
            if any(n in name for n in ('barrel', 'crate', 'westfallchair', 'lantern', 'battlegladesword')) and f > 0.5:
                camp_spots.append((E, S))
            if f <= 0 and math.hypot(E - CENTER[0], S - CENTER[1]) > R_OUT + 40:
                continue
            if any(name.startswith(p) for p in LIVING_TREES):
                if rng.random() < f * 2.5:
                    model, scale = pick(rng, BIG_DEAD_TREES if 'canopy' in name else DEAD_TREES)
                    d[0] = t.adt.index_of('MMDX', 'MMID', model)
                    d[8] = round(scale * 1024)
                    d[5], d[6], d[7] = 0.0, rng.uniform(0, 360), 0.0
                    d[3] = ground(E, S) - 0.6
                    summary['turned dead'] += 1
                kept_spots.append((E, S))
            elif any(b in name for b in BUSHES):
                if rng.random() < f * 1.8:
                    gone.add(k)
            elif any(c in name for c in CRITTERS):
                if f > 0.01 or math.hypot(E - CENTER[0], S - CENTER[1]) < R_OUT + 30:
                    gone.add(k)
            if pad(E, S) > 0 and k not in gone:
                d[3] = ground(E, S)
        removals[(t.tx, t.ty)] = gone
        t.rows = rows
        summary['removed'] += len(gone)
    camp = (sum(e for e, _ in camp_spots) / len(camp_spots), sum(s for _, s in camp_spots) / len(camp_spots)) \
        if camp_spots else None

    added = {key: [] for key in by_tile}
    uid = FIRST_UID
    for name, E, S, rot, scale, dz, z in design(rng, ground, kept_spots, camp):
        key = (FRAME[0] + math.floor(E / TILE), FRAME[1] + math.floor(S / TILE))
        t = by_tile[key]
        r = radius_of(name) * scale
        if z is None:
            z = ground(E, S)
            if r > 3:
                z = min([z] + [ground(E + 0.6 * r * math.cos(a), S + 0.6 * r * math.sin(a))
                               for a in (0, 1.05, 2.1, 3.14, 4.2, 5.25)])
        name_id = t.adt.index_of('MMDX', 'MMID', name)
        added[key].append(([name_id, uid, FRAME[0] * TILE + E, z + dz, FRAME[1] * TILE + S, 0.0, rot, 0.0,
                            round(scale * 1024), 0], r))
        uid += 1
    summary['added'] = uid - FIRST_UID

    for t in tiles:
        gone = removals[(t.tx, t.ty)]
        remap, rows = {}, []
        for k, d in enumerate(t.rows):
            if k not in gone:
                remap[k] = len(rows)
                rows.append(d)
        new_refs = {}
        for d, r in added[(t.tx, t.ty)]:
            index = len(rows)
            rows.append(d)
            E, S = d[2] - FRAME[0] * TILE - t.E0, d[4] - FRAME[1] * TILE - t.S0
            for iy in range(max(0, int((S - r) // CHUNK)), min(15, int((S + r) // CHUNK)) + 1):
                for ix in range(max(0, int((E - r) // CHUNK)), min(15, int((E + r) // CHUNK)) + 1):
                    new_refs.setdefault(iy * 16 + ix, []).append(index)
        t.adt.top['MDDF'] = bytearray(b''.join(struct.pack('<II3f3fHH', *d) for d in rows))
        for k, c in enumerate(t.adt.chunks):
            n_doodads, n_wmos = c.u32(0x10), c.u32(0x38)
            refs = c.get('MCRF') or b''
            ids = struct.unpack(f'<{len(refs) // 4}I', refs)
            doodad_refs = [remap[i] for i in ids[:n_doodads] if i in remap] + new_refs.get(k, [])
            wmo_refs = list(ids[n_doodads:n_doodads + n_wmos])
            if len(doodad_refs) == n_doodads and k not in new_refs and not gone:
                continue
            c.set('MCRF', struct.pack(f'<{len(doodad_refs) + len(wmo_refs)}I', *doodad_refs, *wmo_refs))
            c.u32(0x10, len(doodad_refs))
    summary['camp'] = camp
    return summary


# --- areas, WDT, WDL -------------------------------------------------------------------------------------------

def set_areas(tiles):
    for t in tiles:
        for c in t.adt.chunks:
            E0, S0 = t.chunk_origin(c)
            mid = wither(E0 + CHUNK / 2, S0 + CHUNK / 2)
            c.u32(0x34, SUBZONE_AREA if mid > 0.3 else ZONE_AREA)


def wdt():
    src = source('Azeroth.wdt')
    flags = struct.unpack_from('<I', src, 20)[0] | 0x2          # MPHD: the tiles have vertex shading (MCCV)
    main = bytearray(64 * 64 * 8)
    for tx, ty in TILES:
        struct.pack_into('<I', main, 8 * (ty * 64 + tx), 1)
    return (b'REVM' + struct.pack('<II', 4, 18) + b'DHPM' + struct.pack('<I', 32) + struct.pack('<I', flags)
            + bytes(28) + b'NIAM' + struct.pack('<I', len(main)) + main + b'OMWM' + struct.pack('<I', 0))


def wdl():
    """The far-off ground: Azeroth's WDL with only our tiles' low-detail heights (and holes)."""
    src = source('Azeroth.wdl')
    head = bytearray()
    i, maof = 0, None
    while i + 8 <= len(src):
        tag, size = src[i:i + 4][::-1], struct.unpack_from('<I', src, i + 4)[0]
        if tag == b'MAOF':
            maof = struct.unpack_from('<4096I', src, i + 8)
            break
        head += src[i:i + 8 + size]
        i += 8 + size
    offsets = [0] * 4096
    body = bytearray()
    base = len(head) + 8 + 16384
    for tx, ty in TILES:
        at = maof[ty * 64 + tx]
        if not at:
            continue
        offsets[ty * 64 + tx] = base + len(body)
        size = struct.unpack_from('<I', src, at + 4)[0]
        body += src[at:at + 8 + size]
        nxt = at + 8 + size
        if src[nxt:nxt + 4] == b'OHAM':
            body += src[nxt:nxt + 8 + 32]
    return bytes(head + b'FOAM' + struct.pack('<I', 16384) + struct.pack('<4096I', *offsets) + body)


def main():
    tiles = [Tile(tx, ty) for tx, ty in TILES]
    ground = level_pad(tiles)
    painted = 0
    for t in tiles:
        names = t.adt.names('MTEX')
        for c in t.adt.chunks:
            painted += repaint(t, c, names)
    summary = place(tiles, ground)
    set_areas(tiles)
    OUT.mkdir(parents=True, exist_ok=True)
    for t in tiles:
        (OUT / f'{MAP_DIR}_{t.tx}_{t.ty}.adt').write_bytes(t.adt.pack())
    (OUT / f'{MAP_DIR}.wdt').write_bytes(wdt())
    (OUT / f'{MAP_DIR}.wdl').write_bytes(wdl())
    gx, gy = world(*GATE)
    print(f'{MAP_NAME} (map {MAP_ID}): {len(tiles)} tiles, {painted} chunks withered; doodads: '
          f'{summary["turned dead"]} trees turned dead, {summary["removed"]} removed, {summary["added"]} added '
          f'(the camp at {summary["camp"]}); the gate at world {gx:.1f}, {gy:.1f}, {PAD_HEIGHT}')


if __name__ == '__main__':
    main()
