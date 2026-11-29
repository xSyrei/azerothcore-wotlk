"""The game's own numbers for the simulator: Spell.dbc (the patched one, our spells in it), cast times, durations,
spell_bonus_data (the base database's, then mod-titan's rows over it) and spell_ranks.

DBC_DIR: the patched client DBCs (patch_spells.py's output: Spell.dbc) and the stock ones (SpellCastTimes.dbc,
SpellDuration.dbc). Set by TITAN_SIM_DBC and TITAN_SIM_STOCK_DBC, or the scratch folders the client patch builds in.
"""

import os
import re

LEVEL = 60          # Emberforge's level cap: the Heroes simulated are 60
import struct
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULE = HERE.parents[1]
REPO = MODULE.parents[1]
PATCHED = Path(os.environ.get('TITAN_SIM_DBC', ''))
STOCK = Path(os.environ.get('TITAN_SIM_STOCK_DBC', ''))

SPELL_FIELDS = 234
F = {
    'CastingTimeIndex': 28, 'RecoveryTime': 29, 'CategoryRecoveryTime': 30, 'BaseLevel': 38, 'SpellLevel': 39,
    'MaxLevel': 37, 'DurationIndex': 40, 'PowerType': 41, 'ManaCost': 42, 'Speed': 47, 'StartRecoveryTime': 206,
    'SchoolMask': 225, 'DmgClass': 213, 'SpellFamilyName': 208, 'ManaCostPercentage': 204, 'MaxTargets': 212,
}
E = {'Effect': 71, 'DieSides': 74, 'PerLevel': 77, 'BasePoints': 80, 'Aura': 95, 'Amplitude': 98, 'Trigger': 116,
     'ComboPoints': 119, 'DamageMultiplier': 216, 'BonusMultiplier': 229, 'ChainTarget': 104, 'Misc': 110}
FLOATS = {47} | {E[k] + n for k in ('PerLevel', 'DamageMultiplier', 'BonusMultiplier', 'ComboPoints')
                 for n in range(3)}
NAME = 136


def _signed(v):
    return v - (1 << 32) if v >= 1 << 31 else v


def _float(v):
    return struct.unpack('<f', struct.pack('<I', v))[0]


class Dbc:
    def __init__(self, path):
        data = Path(path).read_bytes()
        _, count, fields, size, strings = struct.unpack_from('<4s4I', data)
        self.rows = {}
        for i in range(count):
            row = struct.unpack_from(f'<{fields}I', data, 20 + i * size)
            self.rows[row[0]] = row
        self.strings = data[20 + count * size:20 + count * size + strings]

    def string(self, offset):
        return self.strings[offset:self.strings.index(b'\0', offset)].decode('utf-8', 'replace')


def _dbc_dir(name):
    for folder in (PATCHED, STOCK):
        if folder and (folder / name).exists():
            return folder / name
    raise FileNotFoundError(f'{name}: set TITAN_SIM_DBC (patched Spell.dbc) and TITAN_SIM_STOCK_DBC')


@lru_cache(None)
def spells():
    return Dbc(_dbc_dir('Spell.dbc'))


@lru_cache(None)
def cast_times():
    return {k: _signed(r[1]) for k, r in Dbc(_dbc_dir('SpellCastTimes.dbc')).rows.items()}


@lru_cache(None)
def durations():
    return {k: _signed(r[1]) for k, r in Dbc(_dbc_dir('SpellDuration.dbc')).rows.items()}


def _rows(block):
    """The tuples of a VALUES list, quotes respected (a comment may hold parentheses or commas)."""
    rows, row, value, depth, quoted, i = [], [], '', 0, False, 0
    while i < len(block):
        c = block[i]
        if quoted:
            if c == '\\' and i + 1 < len(block):
                value += block[i + 1]
                i += 1
            elif c == "'":
                quoted = False
            else:
                value += c
        elif c == "'":
            quoted = True
        elif c == '(':
            depth += 1
            if depth == 1:
                row, value = [], ''
            else:
                value += c
        elif c == ')':
            depth -= 1
            if depth == 0:
                row.append(value.strip())
                rows.append(tuple(row))
            else:
                value += c
        elif c == ',' and depth == 1:
            row.append(value.strip())
            value = ''
        elif depth >= 1:
            value += c
        i += 1
    return rows


def _sql_rows(text, table):
    """Every row of INSERTs into table in text, as tuples of strings (quotes stripped)."""
    out = []
    for match in re.finditer(r'INSERT INTO `' + table + r'`[^;]*?VALUES', text):
        rest = text[match.end():]
        end, quoted = 0, False
        for end, c in enumerate(rest):
            if c == "'":
                quoted = not quoted
            elif c == ';' and not quoted:
                break
        out.extend(_rows(rest[:end]))
    return out


@lru_cache(None)
def bonus_data():
    """entry -> (direct, dot, ap, ap_dot): the base database's, then mod-titan's (in import order) over it."""
    out = {}
    files = [REPO / 'data/sql/base/db_world/spell_bonus_data.sql'] + sorted((MODULE / 'data/sql/db-world').glob('*.sql'))
    for path in files:
        text = path.read_text(errors='replace')
        for row in _sql_rows(text, 'spell_bonus_data'):
            try:
                out[int(row[0])] = tuple(float(v) for v in row[1:5])
            except ValueError:
                pass
    return out


@lru_cache(None)
def ranks():
    """first rank -> [rank ids in order] (spell_ranks: the base's and mod-titan's)."""
    chains = {}
    files = [REPO / 'data/sql/base/db_world/spell_ranks.sql'] + sorted((MODULE / 'data/sql/db-world').glob('*.sql'))
    for path in files:
        for row in _sql_rows(path.read_text(errors='replace'), 'spell_ranks'):
            try:
                first, spell, rank = int(row[0]), int(row[1]), int(row[2])
            except ValueError:
                continue
            chains.setdefault(first, {})[rank] = spell
    return {first: [chain[r] for r in sorted(chain)] for first, chain in chains.items()}


def row(spell_id):
    r = spells().rows.get(spell_id)
    if r is None:
        raise KeyError(f'spell {spell_id} not in Spell.dbc')
    return r


def name(spell_id):
    return spells().string(row(spell_id)[NAME])


def rank_at(first_rank, level=None):
    """The highest rank of first_rank's chain learnable at level (its SpellLevel; default LEVEL), or first_rank."""
    level = LEVEL if level is None else level
    best = first_rank
    for spell_id in ranks().get(first_rank, [first_rank]):
        if spell_id in spells().rows and row(spell_id)[F['SpellLevel']] <= level:
            best = spell_id
    return best


def effect(spell_id, index, level=None):
    """Effect index (0-2): its average base value at level (default LEVEL; BasePoints + 1 .. + DieSides, plus per
    level)."""
    level = LEVEL if level is None else level
    r = row(spell_id)
    base = _signed(r[E['BasePoints'] + index])
    sides = r[E['DieSides'] + index]
    per_level = _float(r[E['PerLevel'] + index])
    spell_level = r[F['SpellLevel']]
    max_level = r[F['MaxLevel']]
    levels = max(0, (min(level, max_level) if max_level else level) - spell_level)
    return base + (1 + sides) / 2.0 + per_level * levels if sides else base + 1 + per_level * levels


def amplitude(spell_id, index):
    return row(spell_id)[E['Amplitude'] + index]


def cast_time(spell_id):
    """Seconds (before haste)."""
    return max(0, cast_times().get(row(spell_id)[F['CastingTimeIndex']], 0)) / 1000.0


def duration(spell_id):
    return max(0, durations().get(row(spell_id)[F['DurationIndex']], 0)) / 1000.0


def cooldown(spell_id):
    r = row(spell_id)
    return max(r[F['RecoveryTime']], r[F['CategoryRecoveryTime']]) / 1000.0


def gcd(spell_id):
    return row(spell_id)[F['StartRecoveryTime']] / 1000.0


def coefficient(spell_id, kind='direct'):
    """spell_bonus_data's share of power (kind: direct, dot, ap, ap_dot) for the spell's first rank; None if no row
    (the core then derives one from cast time: see default_coefficient)."""
    first = spell_id
    for chain in ranks().values():
        if spell_id in chain:
            first = chain[0]
            break
    data = bonus_data().get(spell_id) or bonus_data().get(first)
    if data is None:
        return None
    return data[('direct', 'dot', 'ap', 'ap_dot').index(kind)]


def default_coefficient(spell_id):
    """The core's own share when spell_bonus_data has none: cast time / 3.5 (1.5 sec floor), at most 1."""
    return min(1.0, max(1.5, cast_time(spell_id)) / 3.5)
