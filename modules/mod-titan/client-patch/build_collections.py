"""Build the Collections window's catalogs (AddOns/Emberforge_Collections/Data.lua, and the appearances in the
load-on-demand AddOns/Emberforge_Collections_Looks/DataLooks.lua): every mount, companion pet, heirloom and transmog
appearance in the game, from the patched client DBCs (dist/patch-enUS-4.MPQ, which carries our
custom mounts and items; the original 3.3.5a DBCs fill in the rest) and item_template (the base dump plus this
module's own db-world SQL).

  Mounts      spells that mount you (aura 78), taught by an item (Reins, Whistle, ...) or one of ours
  Pets        spells that summon a companion (SummonProperties type 5: a minipet), taught by an item
  Heirlooms   item_template Quality 7, grouped by what kind of piece they are
  Appearances armor and weapons mod-transmog accepts (every quality: Emberforge's transmog has no quality limit),
              one entry per look (slot + display): every item sharing a look is listed under it, and learning any of
              them learns it
  Sets        the client's item sets (ItemSet.dbc: tier sets and the like), their pieces that have a look, for the
              Transmogrifier's Sets tab

The window asks the client for names and icons it already knows (GetSpellInfo, GetItemIcon); only what the client
can't tell without the item cache (item names) is written out.
usage: python3 build_collections.py [dbc dir]   (default: the scratch dbcpack the patch builders use)"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import mpq_fetch  # noqa: E402

ROOT = HERE.parent.parent.parent
BASE_ITEMS = ROOT / 'data/sql/base/db_world/item_template.sql'
MODULE_SQL = HERE.parent / 'data/sql/db-world'
OUT = HERE / 'AddOns/Emberforge_Collections'
OUT_LOOKS = HERE / 'AddOns/Emberforge_Collections_Looks'   # load on demand: only when Appearances opens
PATCH_MPQ = HERE / 'dist/patch-enUS-4.MPQ'

SPELL_FIELDS = 234
ITEMSET_FIELDS = 53                   # ItemSet.dbc: id, name (16 locales + flags), 17 items, spells, thresholds, skill
F_SET_NAME, F_SET_ITEMS = 1, 18
F_EFFECT, F_AURA, F_MISC, F_MISC_B, F_TRIGGER = 71, 95, 110, 113, 116
F_NAME = 136
EFFECT_SUMMON, EFFECT_LEARN_SPELL = 28, 36
AURA_MOUNTED = 78
SUMMON_TYPE_MINIPET = 5
TRIGGER_LEARN = 6

# item_template columns (the base dump's order)
COLUMNS = ['entry', 'class', 'subclass', 'SoundOverrideSubclass', 'name', 'displayid', 'Quality', 'Flags',
           'FlagsExtra', 'BuyCount', 'BuyPrice', 'SellPrice', 'InventoryType', 'AllowableClass', 'AllowableRace',
           'ItemLevel', 'RequiredLevel']
COLUMNS += [None] * (65 - len(COLUMNS))
for k in range(1, 6):
    COLUMNS += [f'spellid_{k}', f'spelltrigger_{k}', None, None, None, None, None]
COLUMNS += ['bonding', 'description']

# Items that are not really in the game: NPC weapons, tests, placeholders.
JUNK = re.compile(r'^(Monster - |OLD|TEST|Test |zz|QA|Deprecated|\[PH\])|DEPRECATED|\(test\)|\bUNUSED\b', re.I)

# Our mounts with no item behind them: where they come from.
CUSTOM_SOURCES = {
    90621: 'Achievement: BONEEEEESTO- Well that was awkward (the Emberforge Firepit)',
}

ARMOR, WEAPON = 4, 2
SLOTS = [  # (key, label, inventory types) in the window's order
    ('HEAD', 'Head', {1}), ('SHOULDER', 'Shoulder', {3}), ('BACK', 'Back', {16}), ('CHEST', 'Chest', {5, 20}),
    ('SHIRT', 'Shirt', {4}), ('TABARD', 'Tabard', {19}), ('WRIST', 'Wrist', {9}), ('HANDS', 'Hands', {10}),
    ('WAIST', 'Waist', {6}), ('LEGS', 'Legs', {7}), ('FEET', 'Feet', {8}),
]
WEAPONS = [  # (key, label, weapon subclasses)
    ('AXE1H', 'One-Handed Axes', {0}), ('AXE2H', 'Two-Handed Axes', {1}), ('MACE1H', 'One-Handed Maces', {4}),
    ('MACE2H', 'Two-Handed Maces', {5}), ('SWORD1H', 'One-Handed Swords', {7}),
    ('SWORD2H', 'Two-Handed Swords', {8}), ('DAGGER', 'Daggers', {15}), ('FIST', 'Fist Weapons', {13}),
    ('POLEARM', 'Polearms', {6}), ('STAFF', 'Staves', {10}), ('BOW', 'Bows', {2}), ('CROSSBOW', 'Crossbows', {18}),
    ('GUN', 'Guns', {3}), ('WAND', 'Wands', {19}), ('THROWN', 'Thrown', {16}),
    ('FISHING', 'Fishing Poles', {20}), ('MISCWEAPON', 'Miscellaneous', {14}),
]
OFFHANDS = [('SHIELD', 'Shields'), ('HELD', 'Held in Off-hand')]
HEIRLOOM_GROUPS = [  # (label, inventory types)
    ('Head', {1}), ('Shoulder', {3}), ('Chest', {5, 20}), ('Back', {16}), ('Legs', {7}), ('Trinkets', {12}),
    ('Rings', {11}), ('Necks', {2}), ('One-Handed', {13, 21, 22}), ('Two-Handed', {17}), ('Off-hand', {14, 23}),
    ('Ranged', {15, 25, 26, 28}),
]


class LocalMPQ(mpq_fetch.RemoteMPQ):
    """mpq_fetch's reader on a file on disk."""

    def __init__(self, path):
        mpq_fetch.get = local_get
        mpq_fetch.BASE = ''
        super().__init__(str(path))


def local_get(path, start, length):
    with open(path, 'rb') as f:
        f.seek(start)
        return f.read(length)


class Dbc:
    def __init__(self, data, fields):
        magic, count, n_fields, size, string_size = struct.unpack_from('<4s4I', data)
        assert magic == b'WDBC' and n_fields == fields, (magic, n_fields, fields)
        self.rows = {}
        for i in range(count):
            row = struct.unpack_from(f'<{fields}I', data, 20 + i * size)
            self.rows[row[0]] = row
        start = 20 + count * size
        self.strings = data[start:start + string_size]

    def string(self, offset):
        return self.strings[offset:self.strings.index(b'\0', offset)].decode('utf-8', 'replace')


def load_dbcs(fallback):
    patched = LocalMPQ(PATCH_MPQ) if PATCH_MPQ.exists() else None

    def dbc(name, fields):
        data = patched.read(f'DBFilesClient\\{name}.dbc') if patched else None
        if data is None:
            data = (Path(fallback) / f'{name}.dbc').read_bytes()
        return Dbc(data, fields)
    return dbc('Spell', SPELL_FIELDS), dbc('SummonProperties', 6), dbc('Item', 8), dbc('ItemSet', ITEMSET_FIELDS)


def sql_values(text, i):
    """Parse one `(...)` tuple at text[i]; return (values, index after it)."""
    assert text[i] == '('
    i += 1
    out, n = [], len(text)
    while True:
        while text[i] in ' \t\r\n':
            i += 1
        if text[i] == "'":
            j, buf = i + 1, []
            while True:
                c = text[j]
                if c == '\\':
                    buf.append({'n': '\n', 'r': '\r', 't': '\t', '0': '\0'}.get(text[j + 1], text[j + 1]))
                    j += 2
                elif c == "'" and text[j + 1:j + 2] == "'":
                    buf.append("'")
                    j += 2
                elif c == "'":
                    break
                else:
                    buf.append(c)
                    j += 1
            out.append(''.join(buf))
            i = j + 1
        else:
            j = i
            depth = 0
            while j < n and (depth or text[j] not in ',)'):
                depth += {'(': 1, ')': -1}.get(text[j], 0)
                j += 1
            out.append(text[i:j].strip())
            i = j
        while text[i] in ' \t\r\n':
            i += 1
        if text[i] == ')':
            return out, i + 1
        i += 1  # ','


def number(value, variables):
    value = value.strip()
    if value.upper() == 'NULL' or value == '':
        return 0
    expr = re.sub(r'@\w+', lambda m: str(variables.get(m.group(0).upper(), 0)), value)
    if not re.fullmatch(r'[-+*/()\d.\s]+', expr):
        return 0
    try:
        return int(eval(expr))  # digits and arithmetic only (checked above)
    except (SyntaxError, ZeroDivisionError):
        return 0


def read_items():
    items = {}
    text = BASE_ITEMS.read_text(encoding='utf-8', errors='replace')
    for m in re.finditer(r'INSERT INTO `item_template` VALUES\s*', text):
        i = m.end()
        while text[i] == '(':
            row, i = sql_values(text, i)
            items[int(row[0])] = dict(zip(COLUMNS, row))
            if text[i] != ',':
                break
            i += 1
            while text[i] in ' \t\r\n':
                i += 1
    base = len(items)
    for path in sorted(MODULE_SQL.glob('*.sql')):
        text = path.read_text(encoding='utf-8', errors='replace')
        variables = {}
        for m in re.finditer(r"SET\s+(@\w+)\s*:?=\s*([^;]+);|INSERT INTO `item_template`\s*\(([^)]*)\)\s*VALUES\s*",
                             text, re.I):
            if m.group(1):
                variables[m.group(1).upper()] = number(m.group(2), variables)
                continue
            cols = [c.strip(' `\n') for c in m.group(3).split(',')]
            i = m.end()
            while text[i] == '(':
                row, i = sql_values(text, i)
                fields = dict(zip(cols, row))
                for key in fields:
                    if key != 'name' and key != 'description':
                        fields[key] = number(fields[key], variables)
                items[fields['entry']] = fields
                while text[i] in ' \t\r\n':
                    i += 1
                if text[i] != ',':
                    break
                i += 1
                while text[i] in ' \t\r\n':
                    i += 1
    print(f'items: {base} base, {len(items) - base} from the module')
    return items


def base_rows(table):
    """Every row of a base dump table, as lists of strings."""
    text = (BASE_ITEMS.parent / f'{table}.sql').read_text(encoding='utf-8', errors='replace')
    for m in re.finditer(rf'INSERT INTO `{table}` VALUES\s*', text):
        i = m.end()
        while text[i] == '(':
            row, i = sql_values(text, i)
            yield row
            if text[i] != ',':
                break
            i += 1
            while text[i] in ' \t\r\n':
                i += 1


def read_sources():
    """Where items come from, for the journal's source lines: item -> (kind, detail). Quests first, then vendors,
    then creatures that drop it themselves; an item only in shared loot tables is a World Drop."""
    names, loot_of = {}, {}
    for row in base_rows('creature_template'):
        names[int(row[0])] = row[6]
        if int(row[34] or 0):
            loot_of.setdefault(int(row[34]), int(row[0]))
    sources = {}
    for row in base_rows('creature_loot_template'):
        item, ref = int(row[1]), int(row[2])
        if not ref and int(row[0]) in loot_of:
            sources.setdefault(item, ('Drop', names[loot_of[int(row[0])]]))
    for row in base_rows('npc_vendor'):
        npc, item = int(row[0]), int(row[2])
        if item > 0 and npc in names:
            sources[item] = ('Vendor', names[npc])
    for row in base_rows('quest_template'):
        for col in (22, 24, 26, 28, 38, 40, 42, 44, 46, 48):
            item = int(row[col] or 0)
            if item > 0:
                sources[item] = ('Quest', row[74])
    print(f'sources: {len(sources)} items')
    return sources


SOURCE_CODE = {'Quest': 'Q', 'Vendor': 'V', 'Drop': 'D'}


def integer(row, key):
    value = row.get(key, 0)
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def lua(text):
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ') + '"'


def build(dbc_dir):
    spells, summons, client_items, item_sets = load_dbcs(dbc_dir)
    items = read_items()
    sources = read_sources()

    def spell_name(sid):
        return spells.string(spells.rows[sid][F_NAME]) if sid in spells.rows else ''

    def mount_creature(sid):
        row = spells.rows.get(sid)
        if not row:
            return None
        for e in range(3):
            if row[F_AURA + e] == AURA_MOUNTED:
                return row[F_MISC + e]
        return None

    def pet_creature(sid):
        row = spells.rows.get(sid)
        if not row:
            return None
        for e in range(3):
            if row[F_EFFECT + e] == EFFECT_SUMMON:
                props = summons.rows.get(row[F_MISC_B + e])
                if props and props[3] == SUMMON_TYPE_MINIPET:
                    return row[F_MISC + e]
        return None

    def taught(row):
        """Spells an item teaches: a learn trigger, or a use spell that learns one."""
        for k in range(1, 6):
            sid, trig = integer(row, f'spellid_{k}'), integer(row, f'spelltrigger_{k}')
            if sid <= 0:
                continue
            if trig == TRIGGER_LEARN:
                yield sid
            srow = spells.rows.get(sid)
            if srow:
                for e in range(3):
                    if srow[F_EFFECT + e] == EFFECT_LEARN_SPELL and srow[F_TRIGGER + e]:
                        yield srow[F_TRIGGER + e]

    mounts, pets = {}, {}
    for entry, row in sorted(items.items()):
        name = row.get('name', '')
        if JUNK.search(name):
            continue
        for sid in set(taught(row)):
            if JUNK.search(spell_name(sid)):
                continue
            kind, detail = sources.get(entry, ('', ''))
            flavor = (row.get('description', '') or '').strip('"')
            if flavor.startswith('Teaches you'):
                flavor = ''  # the stock "Teaches you how to summon this mount." says nothing
            entry_data = (name, '|'.join((kind, detail)) if kind else '', flavor)
            creature = mount_creature(sid)
            if creature is not None:
                mounts.setdefault(sid, (creature,) + entry_data)
            creature = pet_creature(sid)
            if creature is not None:
                pets.setdefault(sid, (creature,) + entry_data)
    for sid, source in CUSTOM_SOURCES.items():
        creature = mount_creature(sid)
        if creature is not None:
            mounts[sid] = (creature, source, source.replace(': ', '|', 1), '')
    print(f'mounts: {len(mounts)}, pets: {len(pets)}')

    heirlooms = {}
    for entry, row in items.items():
        if integer(row, 'Quality') != 7 or JUNK.search(row.get('name', '')):
            continue
        inv = integer(row, 'InventoryType')
        for g, (_, types) in enumerate(HEIRLOOM_GROUPS):
            if inv in types:
                heirlooms[entry] = (g + 1, row['name'])
    print(f'heirlooms: {len(heirlooms)}')

    groups = {}
    keys = [k for k, _, _ in SLOTS] + [k for k, _, _ in WEAPONS] + [k for k, _ in OFFHANDS]
    for entry, row in items.items():
        name, quality = row.get('name', ''), integer(row, 'Quality')
        display, cls, sub = integer(row, 'displayid'), integer(row, 'class'), integer(row, 'subclass')
        inv = integer(row, 'InventoryType')
        if not display or JUNK.search(name):
            continue  # every quality: Emberforge's transmog takes Poor through Artifact and Heirloom
        key = None
        if cls == ARMOR:
            if sub == 6 and inv == 14:
                key = 'SHIELD'
            elif inv == 23:
                key = 'HELD'
            elif sub in (0, 1, 2, 3, 4) or inv in (16, 19, 4):
                key = next((k for k, _, types in SLOTS if inv in types), None)
        elif cls == WEAPON:
            key = next((k for k, _, subs in WEAPONS if sub in subs), None)
        if key is None:
            continue
        if entry not in client_items.rows and entry < 900000:
            continue  # not in the client's Item.dbc: it can't be shown
        code = SOURCE_CODE.get(sources.get(entry, ('',))[0], 'W')
        groups.setdefault((key, display), []).append((entry, f'{name}~{code}', quality))
    print(f'appearances: {len(groups)} looks from {sum(len(v) for v in groups.values())} items')

    # item sets: the pieces that have a look (an item set lists one item per piece)
    lookable = {entry for entries in groups.values() for entry, _, _ in entries}
    sets = []
    for sid, row in item_sets.rows.items():
        name = item_sets.string(row[F_SET_NAME])
        pieces = [e for e in row[F_SET_ITEMS:F_SET_ITEMS + 17] if e in lookable]
        if len(pieces) >= 2 and not JUNK.search(name):
            sets.append((name, sid, pieces))
    sets.sort(key=lambda s: (s[0].lower(), s[1]))
    print(f'sets: {len(sets)}')
    write(mounts, pets, heirlooms, groups, keys, sets)


def write(mounts, pets, heirlooms, groups, keys, sets):
    OUT.mkdir(parents=True, exist_ok=True)
    head = '-- Generated by client-patch/build_collections.py. Do not edit by hand.\n'
    lines = [head, 'EmberforgeCollectionsData = EmberforgeCollectionsData or {}',
             'local D = EmberforgeCollectionsData', '',
             '-- { spell, creature, teaching item, "Kind|where" (Quest/Vendor/Drop/...), the item\'s flavor text }',
             'D.mounts = {']
    for kind in (mounts, pets):
        for sid, fields in sorted(kind.items()):
            lines.append(f'{{{sid},{fields[0]},' + ','.join(lua(f) for f in fields[1:]) + '},')
        if kind is mounts:
            lines += ['}', '', 'D.pets = {']
    lines += ['}', '', '-- { item, group, name }', 'D.heirloomGroups = {']
    lines.append(','.join(lua(label) for label, _ in HEIRLOOM_GROUPS) + ',')
    lines += ['}', 'D.heirlooms = {']
    for entry, (group, name) in sorted(heirlooms.items()):
        lines.append(f'{{{entry},{group},{lua(name)}}},')
    lines += ['}', '']
    path = OUT / 'Data.lua'
    path.write_text('\n'.join(lines))
    print(f'wrote {path} ({path.stat().st_size // 1024} KB)')

    labels = {k: l for k, l, _ in SLOTS} | {k: l for k, l, _ in WEAPONS} | dict(OFFHANDS)
    lines = [head, 'local D = EmberforgeCollectionsData', '', '-- the sections, in order: { key, label }',
             'D.slots = {']
    for k in keys:
        lines.append(f'{{{lua(k)},{lua(labels[k])}}},')
    lines += ['}', '', '-- per section, one look each: { display, best quality, "name~S|name~S", item, item, ... }',
              '-- (up to eight names, the first items\' in order; S: where that item comes from: Q quest, V vendor,',
              '-- D drop, W world drop)',
              'D.looks = {']
    for k in keys:
        looks = [(d, v) for (key, d), v in groups.items() if key == k]
        looks.sort(key=lambda dv: min(n.split('~')[0] for _, n, _ in dv[1]).lower())
        lines.append(f'{k}={{')
        for display, entries in looks:
            # the first eight items by name, each with its source; their ids lead the id list in the same order
            # (the tooltip pairs them up), then the rest by id
            shown = sorted(entries, key=lambda e: (e[1].lower(), e[0]))[:8]
            rest = sorted(e for e in entries if e not in shown)
            best = max(q for _, _, q in entries)
            ids = ','.join(str(e) for e, _, _ in shown + rest)
            lines.append(f'{{{display},{best},{lua("|".join(n for _, n, _ in shown))},{ids}}},')
        lines.append('},')
    lines += ['}', '', '-- item sets, by name: { set, "name", item, item, ... } (the pieces that have a look)',
              'D.sets = {']
    for name, sid, pieces in sets:
        lines.append(f'{{{sid},{lua(name)},' + ','.join(str(e) for e in pieces) + '},')
    lines += ['}', '']
    OUT_LOOKS.mkdir(parents=True, exist_ok=True)
    path = OUT_LOOKS / 'DataLooks.lua'
    path.write_text('\n'.join(lines))
    print(f'wrote {path} ({path.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else
          '/tmp/claude-0/-home-user/dcb9d17c-6a2e-5772-9b51-0cf4d3e73f4e/scratchpad/dbcpack/dbc')
