#!/usr/bin/env python3
"""Check the world's spawns against the tiles edited in Noggit (maps/World/Maps/{Azeroth,Kalimdor}/).

The server keeps every creature, game object, waypoint and start point as a position in the world database. They do
not move when a tile's ground is raised, lowered or built on. For each one standing on an edited tile this compares
Blizzard's ground under it with the edited ground:

- it stood on the ground and the ground moved: its height follows the ground (written to the SQL file);
- it stood on the ground and there is a hole there now, or a new building or doodad sits on it: listed to check;
- it stood on a floor of a building that was moved or taken away: listed to check (left as it is).

Spawns are read the way the server loads them: the base dump, then the merged and pending updates, then this
module's SQL (a later INSERT of a GUID replaces it, a later DELETE or position UPDATE by GUID is followed).

usage: python3 audit_spawns.py [--sql FILE] [--report FILE]
       (default: ../data/sql/db-world/titan_terrain_spawns.sql and audit_spawns.md next to it in .cache)
"""

import argparse
import math
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_seething_grotto as grotto  # noqa: E402  (source(): Blizzard's tile, from the CDN, cached)
import restore_unique_ids as uids  # noqa: E402  (placements(), the edited tiles)
from adt import ADT  # noqa: E402

ROOT = HERE.parents[2]
WORLD_SQL = ROOT / 'data' / 'sql'
MODULE_SQL = HERE.parent / 'data' / 'sql' / 'db-world'
MAP_ID = {'Azeroth': 0, 'Kalimdor': 1}
TILE = 1600 / 3
CHUNK = TILE / 16
UNIT = CHUNK / 8
CENTER = 32 * TILE                      # ADT placement coordinates are measured from the map's corner

ON_GROUND = 2.0                         # a spawn this close to Blizzard's ground stood on it
MOVED = 0.3                             # ground that moved less than this is left alone
OUTPUT = MODULE_SQL / 'titan_terrain_spawns.sql'
SMALL = ('grass', 'flower', 'weed', 'fern', 'leaves', 'shrub')   # doodads a spawn can stand in
DOODAD_REACH = 1.5                      # a spawn this close to a new doodad's spot may stand inside it
TABLES = {
    'creature': ('guid', ('id1', 'id')),
    'gameobject': ('guid', ('id',)),
    'waypoint_data': (('id', 'point'), ()),
    'waypoints': (('entry', 'pointid'), ()),
}


# --- ground ----------------------------------------------------------------------------------------------------

class Ground:
    """Terrain height of one tile at a world position (None over a hole or off the tile)."""

    def __init__(self, adt, tx, ty):
        self.top_x, self.left_y = (32 - ty) * TILE, (32 - tx) * TILE
        self.chunks = {}
        for c in adt.chunks:
            ix, iy = struct.unpack_from('<II', c.header, 4)
            holes = struct.unpack_from('<H', c.header, 0x3C)[0]
            base = struct.unpack_from('<f', c.header, 0x70)[0]
            self.chunks[(ix, iy)] = (base, struct.unpack('<145f', c.get('MCVT')), holes)

    def __call__(self, x, y):
        dx, dy = self.top_x - x, self.left_y - y
        if not (0 <= dx < TILE and 0 <= dy < TILE):
            return None
        iy, ix = int(dx // CHUNK), int(dy // CHUNK)
        base, v, holes = self.chunks[(ix, iy)]
        r, c = (dx - iy * CHUNK) / UNIT, (dy - ix * CHUNK) / UNIT
        i, j = min(int(r), 7), min(int(c), 7)
        if holes & (1 << ((i // 2) * 4 + j // 2)):
            return None
        a, b = r - i, c - j
        h00, h01 = v[i * 17 + j], v[i * 17 + j + 1]
        h10, h11 = v[(i + 1) * 17 + j], v[(i + 1) * 17 + j + 1]
        hc = v[i * 17 + 9 + j]
        # each cell is four triangles around its middle vertex
        if a <= b and a <= 1 - b:
            tri = ((0, 0, h00), (0, 1, h01))
        elif a >= b and a >= 1 - b:
            tri = ((1, 0, h10), (1, 1, h11))
        elif a < b:
            tri = ((0, 1, h01), (1, 1, h11))
        else:
            tri = ((0, 0, h00), (1, 0, h10))
        return base + barycentric((a, b), tri[0], tri[1], (0.5, 0.5, hc))


def barycentric(p, p1, p2, p3):
    det = (p2[1] - p3[1]) * (p1[0] - p3[0]) + (p3[0] - p2[0]) * (p1[1] - p3[1])
    w1 = ((p2[1] - p3[1]) * (p[0] - p3[0]) + (p3[0] - p2[0]) * (p[1] - p3[1])) / det
    w2 = ((p3[1] - p1[1]) * (p[0] - p3[0]) + (p1[0] - p3[0]) * (p[1] - p3[1])) / det
    return w1 * p1[2] + w2 * p2[2] + (1 - w1 - w2) * p3[2]


def world(position):
    """ADT placement (x, height, z) to world (X, Y, Z)."""
    return CENTER - position[2], CENTER - position[0], position[1]


class Tile:
    def __init__(self, path):
        self.name = path.stem
        self.world, tx, ty = self.name.split('_')
        self.map = MAP_ID[self.world]
        tx, ty = int(tx), int(ty)
        edited, original = ADT(path.read_bytes()), ADT(grotto.source(path.name))
        self.new, self.old = Ground(edited, tx, ty), Ground(original, tx, ty)
        new, old = self.placed(edited, 'MODF', 64), self.placed(original, 'MODF', 64)
        self.added_wmos = [(m, box) for uid, (m, box, _, _) in new.items() if uid not in old]
        self.removed_wmos = [(m, box) for uid, (m, box, _, _) in old.items() if uid not in new]
        self.moved_wmos, self.turned_wmos = [], []        # moved: (model, Blizzard's box, (dX, dY, dZ))
        for uid in new.keys() & old.keys():
            (model, _, spot, turn), (_, box, was, turned) = new[uid], old[uid]
            delta = tuple(a - b for a, b in zip(spot, was))
            if abs((turn - turned + 180) % 360 - 180) > 0.01:       # Noggit writes -211.5 as 148.5
                self.turned_wmos.append((model, box))
            elif max(map(abs, delta)) > 0.05:
                self.moved_wmos.append((model, box, delta))
        new, old = self.placed(edited, 'MDDF', 36), self.placed(original, 'MDDF', 36)
        self.added_doodads = [(m, spot + (scale,)) for uid, (m, scale, spot, _) in new.items() if uid not in old]

    @staticmethod
    def placed(adt, chunk, size):
        """{unique ID: (model, box (buildings) or scale (doodads), world spot, turn about the up axis)}.
        restore_unique_ids.py has run: a building or doodad that stayed or moved has Blizzard's ID."""
        names_tag, ids_tag = ('MWMO', 'MWID') if size == 64 else ('MMDX', 'MMID')
        data, out = bytes(adt.top.get(chunk, b'')), {}
        for row, uid, (model, _) in uids.placements(adt, chunk, size, names_tag, ids_tag):
            spot = world(struct.unpack_from('<3f', data, row + 8))
            turn = struct.unpack_from('<f', data, row + 24)[0]
            if size == 64:
                lo, hi = struct.unpack_from('<3f', data, row + 32), struct.unpack_from('<3f', data, row + 44)
                (x1, y1, z1), (x2, y2, z2) = world(lo), world(hi)
                shape = (min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2), min(z1, z2), max(z1, z2))
            else:
                shape = struct.unpack_from('<H', data, row + 32)[0] / 1024
            out[uid] = (model, shape, spot, turn)
        return out


def inside(box, x, y, z):
    return box[0] <= x <= box[1] and box[2] <= y <= box[3] and box[4] - 1 <= z <= box[5]


def short(model):
    return model.rsplit('\\', 1)[-1]


# --- the world database ----------------------------------------------------------------------------------------

def sql_files():
    yield WORLD_SQL / 'base' / 'db_world'
    for folder in ('db_world', 'pending_db_world'):
        yield from sorted((WORLD_SQL / 'updates' / folder).glob('*.sql'))
    yield from sorted(p for p in MODULE_SQL.glob('*.sql') if p.name != OUTPUT.name)   # never its own fixes


def columns(table):
    text = (WORLD_SQL / 'base' / 'db_world' / f'{table}.sql').read_text(errors='replace')
    body = text[text.index(f'CREATE TABLE `{table}`'):]
    body = body[:body.index(') ENGINE')]
    return re.findall(r'^\s+`(\w+)`', body, re.M)


def tuples(text, i):
    """Every `(...)` tuple of a VALUES list starting at text[i]."""
    from build_collections import sql_values
    while True:
        while text[i] in ' \t\r\n':
            i += 1
        if text[i] != '(':
            return
        values, i = sql_values(text, i)
        yield values
        while text[i] in ' \t\r\n':
            i += 1
        if text[i] != ',':
            return
        i += 1


def value(text, variables):
    text = text.strip().strip('`')
    if text.upper() == 'NULL':
        return None
    expr = re.sub(r'@\w+', lambda m: repr(variables.get(m.group(0).upper(), 0)), text)
    if re.fullmatch(r'[-+*/().\deE\s]+', expr):
        try:
            return eval(expr)  # digits and arithmetic only (checked above)
        except (SyntaxError, ZeroDivisionError):
            pass
    return text


def keys_in(where, variables):
    """GUIDs named by a WHERE clause: `guid` = N, IN (...), BETWEEN A AND B. None if it names no GUIDs."""
    m = re.search(r'`?guid`?\s*=\s*([@\w+\-\s]+?)(?:\s+AND|\s*$)', where, re.I)
    if m:
        return {value(m.group(1), variables)}
    m = re.search(r'`?guid`?\s+IN\s*\(([^)]*)\)', where, re.I)
    if m:
        return {value(v, variables) for v in m.group(1).split(',')}
    m = re.search(r'`?guid`?\s+BETWEEN\s+([@\w+\-\s]+?)\s+AND\s+([@\w+\-\s]+?)(?:\s+AND|\s*$)', where, re.I)
    if m:
        a, b = value(m.group(1), variables), value(m.group(2), variables)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return set(range(int(a), int(b) + 1))
    return None


def load(table):
    """{key: row dict} as the server would have it, with 'file' naming where each row last came from."""
    names, rows = columns(table), {}
    key_col = TABLES[table][0]
    insert = re.compile(r'INSERT\s+(?:IGNORE\s+)?INTO\s+`?' + table + r'`?\s*(\(([^)]*)\))?\s*VALUES\s*', re.I)
    delete = re.compile(r'DELETE\s+FROM\s+`?' + table + r'`?\s+WHERE\s+([^;]*);', re.I)
    update = re.compile(r'UPDATE\s+`?' + table + r'`?\s+SET\s+([^;]*?)\s+WHERE\s+([^;]*);', re.I)
    for path in sql_files():
        if path.is_dir():
            path = path / f'{table}.sql'
        text = path.read_text(errors='replace')
        if table not in text:
            continue
        variables = {m.group(1).upper(): value(m.group(2), {})
                     for m in re.finditer(r'SET\s+(@\w+)\s*:?=\s*([^;]+);', text, re.I)}
        events = [(m.start(), 'insert', m) for m in insert.finditer(text)]
        if path.parent.name != 'db_world' or path.parent.parent.name != 'base':
            events += [(m.start(), 'delete', m) for m in delete.finditer(text)]
            events += [(m.start(), 'update', m) for m in update.finditer(text)]
        for _, kind, m in sorted(events, key=lambda e: e[0]):
            if kind == 'insert':
                cols = [c.strip(' `\n') for c in m.group(2).split(',')] if m.group(1) else names
                for values in tuples(text, m.end()):
                    row = {c: value(v, variables) if not v.startswith("'") else v for c, v in zip(cols, values)}
                    row['file'] = path
                    key = tuple(row.get(k) for k in key_col) if isinstance(key_col, tuple) else row.get(key_col)
                    rows[key] = row
            elif isinstance(key_col, str):
                keys = keys_in(m.group(1) if kind == 'delete' else m.group(2), variables)
                if keys is None:
                    continue
                if kind == 'delete':
                    for k in keys:
                        rows.pop(k, None)
                    continue
                sets = dict(re.findall(r'`?(position_[xyz])`?\s*=\s*([-\d.]+)', m.group(1)))
                for k in keys:
                    if k in rows and sets:
                        rows[k].update({c: float(v) for c, v in sets.items()})
                        rows[k]['file'] = path
    return rows


def template_names(table):
    path = WORLD_SQL / 'base' / 'db_world' / f'{table}.sql'
    cols = columns(table)
    entry, name = cols.index('entry'), cols.index('name')
    text, out = path.read_text(errors='replace'), {}
    for m in re.finditer(r'INSERT INTO `' + table + r'` VALUES\s*', text):
        for values in tuples(text, m.end()):
            out[int(values[entry])] = values[name]
    return out


# --- the audit -------------------------------------------------------------------------------------------------

def audit(tiles):
    fixes, notes = [], []
    creatures, objects = load('creature'), load('gameobject')
    paths, points = load('waypoint_data'), load('waypoints')
    names = {'creature': template_names('creature_template'), 'gameobject': template_names('gameobject_template')}
    spots = []
    for table, rows in (('creature', creatures), ('gameobject', objects)):
        for key, row in rows.items():
            entry = next((row[c] for c in TABLES[table][1] if row.get(c)), 0)
            label = f'{table} {key} ({names[table].get(entry, entry)})'
            spots.append((table, key, label, row))
    for table, rows in (('waypoint_data', paths), ('waypoints', points)):
        for key, row in rows.items():
            walker = creatures.get(row.get('id'), {}) if table == 'waypoint_data' else {}
            row = dict(row, map=walker.get('map'))         # a path's map is its walker's (None: unknown, any)
            spots.append((table, key, f'{table} {key[0]} point {key[1]}', row))
    for table, key, label, row in spots:
        try:
            x, y, z = float(row['position_x']), float(row['position_y']), float(row['position_z'])
        except (KeyError, TypeError, ValueError):
            continue
        for t in tiles:
            if row.get('map') not in (t.map, None) or t.old(x, y) is None:
                continue
            check(t, table, key, label, row, x, y, z, fixes, notes)
    return fixes, notes


def check(t, table, key, label, row, x, y, z, fixes, notes):
    old, new = t.old(x, y), t.new(x, y)
    where = f'{t.name} ({x:.1f}, {y:.1f}, {z:.1f})'
    fix = (table, key, label, Path(row['file']).name, (x, y, z), t.name)
    on_ground = abs(z - old) <= ON_GROUND
    for model, box, (dx, dy, dz) in t.moved_wmos:
        if inside(box, x, y, z):
            # in or around a building that was shifted: it goes along (on the ground: onto the ground there)
            ground_there = t.new(x + dx, y + dy)
            if on_ground and ground_there is not None:
                height = z - old + ground_there
            else:
                height = z + dz
            fixes.append(fix + ((round(x + dx, 2), round(y + dy, 2), round(height, 2)), f'moves with {short(model)}'))
            return
    for model, box in t.turned_wmos:
        if inside(box, x, y, z):
            notes.append((t.name, 'turned', f'{label} at {where}: in the {short(model)}, which was turned'))
    if on_ground:
        if new is None:
            notes.append((t.name, 'hole', f'{label} at {where}: stood on the ground, there is a hole there now'))
        elif abs(new - old) > MOVED and abs(z - new) > MOVED:     # (already on the new ground: placed for it)
            fixes.append(fix + ((x, y, round(z + new - old, 2)), f'ground {new - old:+.1f}'))
        for model, box in t.added_wmos:
            if inside(box, x, y, z + (new - old if new is not None else 0)):
                notes.append((t.name, 'building', f'{label} at {where}: inside the new {short(model)}'))
        for model, spot in t.added_doodads:
            if any(w in short(model) for w in SMALL):
                continue
            reach = DOODAD_REACH * max(spot[3], 1)
            if math.hypot(spot[0] - x, spot[1] - y) <= reach and abs(spot[2] - (new or old)) < 3:
                notes.append((t.name, 'doodad', f'{label} at {where}: on the new {short(model)}'))
    else:
        for model, box in t.removed_wmos:
            if inside(box, x, y, z):
                notes.append((t.name, 'floor', f'{label} at {where}: stood in the {short(model)}, which was '
                              f'taken away ({z - old:+.1f} yd above Blizzard\'s ground)'))
        if new is not None and new > z + 0.5 and new - old > MOVED:
            notes.append((t.name, 'buried', f'{label} at {where}: {new - z:.1f} yd under the raised ground'))


def write_sql(path, fixes, tiles):
    key_sql = {'creature': '`guid` = {}', 'gameobject': '`guid` = {}',
               'waypoint_data': '`id` = {} AND `point` = {}', 'waypoints': '`entry` = {} AND `pointid` = {}'}
    lines = [
        '-- Spawns on ground raised or lowered in Noggit, and in buildings moved there. Generated by',
        '-- client-patch/audit_spawns.py against ' + ', '.join(t.name for t in tiles) + ';',
        '-- regenerate it after saving those tiles again. A spawn on the ground keeps its spot and follows the',
        '-- ground up or down; one in or around a moved building moves with it.',
    ]
    for table, key, label, source, was, _, now, why in sorted(fixes, key=lambda f: (f[0], str(f[1]))):
        if source.startswith('titan_'):
            continue                            # this module's own spawns: fixed in their file (the report)
        where = key_sql[table].format(*(key if isinstance(key, tuple) else (key,)))
        sets = ', '.join(f'`position_{c}` = {v}' for c, v, w in zip('xyz', now, was) if abs(v - w) > 0.004)
        lines.append(f'UPDATE `{table}` SET {sets} WHERE {where};')
        lines.append(f'    -- {label[:70]}: {why}')
    path.write_text('\n'.join(lines) + '\n')


def write_report(path, fixes, notes, tiles):
    out = ['# Spawn audit', '', f'Tiles: {", ".join(t.name for t in tiles)}', '',
           f'{len(fixes)} spawns fixed (SQL). {len(notes)} spots to look at in game:', '']
    for tile in tiles:
        mine = [n for n in notes if n[0] == tile.name]
        moved = [f for f in fixes if f[5] == tile.name]
        out += [f'## {tile.name}', '', f'{len(moved)} spawns fixed; buildings: {len(tile.added_wmos)} added, '
                f'{len(tile.moved_wmos)} moved, {len(tile.turned_wmos)} turned, {len(tile.removed_wmos)} '
                'taken away.', '']
        for kind in ('building', 'turned', 'floor', 'hole', 'buried', 'doodad'):
            rows = sorted({n[2] for n in mine if n[1] == kind})
            if rows:
                out += [f'### {kind}', ''] + [f'- {r}' for r in rows] + ['']
        own = [f for f in moved if f[3].startswith('titan_')]
        if own:
            out += ['### this module\'s spawns (edit their file)', '']
            out += [f'- {f[2]}: {fmt(f[4])} -> {fmt(f[6])}, {f[7]} ({f[3]})' for f in own] + ['']
        if moved:
            out += ['### fixed', ''] + [f'- {f[2]}: {fmt(f[4])} -> {fmt(f[6])}, {f[7]} ({f[3]})' for f in moved]
            out += ['']
    path.write_text('\n'.join(out) + '\n')


def fmt(spot):
    return '(' + ', '.join(f'{v:.1f}' for v in spot) + ')'


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--sql', type=Path, default=OUTPUT)
    parser.add_argument('--report', type=Path, default=HERE / '.cache' / 'audit_spawns.md')
    args = parser.parse_args()
    tiles = [Tile(p) for w in MAP_ID for p in sorted((uids.MAPS / w).glob(f'{w}_*.adt'))]
    fixes, notes = audit(tiles)
    write_sql(args.sql, fixes, tiles)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    write_report(args.report, fixes, notes, tiles)
    print(f'{len(fixes)} fixes -> {args.sql}; {len(notes)} notes -> {args.report}')


if __name__ == '__main__':
    main()
