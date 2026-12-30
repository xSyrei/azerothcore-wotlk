#!/usr/bin/env python3
"""The balancing plan (plan.py's plan_1201.json) for the server: src/rune_plan.h, read by src/rune_power.cpp.

Each rune of the plan, by its marker aura (the bound rune's: 'Rune of ...' in client-patch/patch_runes.py), with its
three multipliers and what they reach:
- rune scale: the rune's own output, its spells (rune_power.h's damage, healing and shield spells) that are its own:
  a spell is the rune's whose id block it is in (the block after its marker, or one of its option tables', by icon);
  and the player abilities the simulation counts as the rune's (used only with it: Soul Fire for the Ashen Pyre),
  by name;
- amplify: the kit abilities it names (the plan's amplified, by name: every rank and triggered spell of the class's);
- kit bonus: the rest of the Hero's output of the rune's role (damage, or healing and shields).
Tanks: the rune scale alone on their damage, and their own heals and shields its sustain in place of it (the plan's
sustain: 2026-12-30, a tank's own heals and shields about 10% of what it takes). And each ability tuned on its own
(the plan's amplify_by and own_by: TUNES, by name).

Also the Runes window's account of it (client-patch/AddOns/Emberforge_Runes/Plan.lua: each rune's multipliers and
the abilities it amplifies, shown over its medallion).

A rune's own spells are mapped by id: a name several runes' spells share ("Eruption") goes to each rune its own
spell only (its id block, OWN_KIT or SPELL_OWNER). It warns on any rune whose amplify is under plan.py's
AMPLIFY_LEAST (1.0: a rune never weakens the abilities it names).

Usage: python3 plan_to_server.py <plan.json> <results.json (the plan's After run)> <dir with Spell.dbc>
Writes src/rune_plan.h and Plan.lua.
"""

import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULE = HERE.parents[1]
HEADER = MODULE / 'src' / 'rune_plan.h'
ADDON_PLAN = MODULE / 'client-patch' / 'AddOns' / 'Emberforge_Runes' / 'Plan.lua'
sys.path.insert(0, str(MODULE / 'client-patch'))
sys.path.insert(0, str(MODULE / 'tools' / 'runes'))
sys.path.insert(0, str(HERE))

import patch_runes  # noqa: E402
import patch_spells  # noqa: E402
from plan import AMPLIFY_LEAST, base_name, norm  # noqa: E402
from rune_power import kinds  # noqa: E402

ROLES = {'damage': 0, 'heal': 1, 'tank': 2}
SPELL_NAME, SPELL_FAMILY = 136, 208
# The simulation's names for what the game names otherwise (the rune's spell, or the ability a rune ability casts)
ALIASES = {'Shadow Ambush': 'Ambush'}
FIREFORGED = range(93500, 93600)
# The Runes of Enhancement's own spells (rune_effects.cpp: the Epics' and Rares' strikes, Rune Mend, Phoenix, ...,
# 91170-91184): no Legendary Rune's, though in the Wild Hunt's id block (until 2026-12-28 they took its scale: its
# holder's Enhancement strikes and heals 3.2 times).
ENHANCEMENT = range(91170, 91185)

# The own-kit rework's new spells (96000-96699, outside every rune's id block): each one's rune, by its plan name.
OWN_KIT = {
    96000: 'Rising Tide', 96001: "Crane's Teachings", 96002: "Crane's Teachings", 96003: "Crane's Teachings",
    96004: 'Dawnbound Crusader',
    96100: 'Splintered Crown', 96101: 'Splintered Crown', 96102: 'Flame Speaker', 96104: 'Guiding Light',
    96300: 'Howling North', 96301: 'Scarlet Benediction', 96302: 'Scarlet Benediction', 96303: 'Evergrove',
    96304: 'Evergrove', 96305: 'Iron Reckoning', 96306: 'Iron Reckoning', 96307: 'Festering Host',
    96308: 'Returning Glaive', 96309: 'Returning Glaive',
    96200: 'Astral Convergence', 96201: 'Astral Convergence', 96202: "Ursoc's Champion",
    96203: "Ursoc's Champion", 96204: 'Stormreaver', 96205: 'Stormreaver', 96206: 'Stormreaver',
    96207: 'Red Communion', 96208: 'Red Communion', 96209: 'Black Covenant', 96210: 'Black Covenant',
    96400: 'Rising Dragon', 96401: 'Rising Dragon', 96402: 'Sworn Aegis', 96403: 'Seraphic Form',
    96404: 'Seraphic Form', 96405: 'Seraphic Form', 96406: 'Seraphic Form', 96407: 'Seraphic Form',
    96408: 'Seraphic Form',
    96500: 'Spirit Triad', 96501: 'Infernal Legion',
    96600: 'Raptor Pack',
    # Three choices a slot (2026-12-24), hybrid batch A's new spells (97000-97049).
    97000: 'Final Verdict', 97001: 'Final Verdict',
}
# Rune spells whose id block is another rune's (the rune's id range ran past its marker): their rune, by id. Read
# where a name several runes' spells share is told apart by id (Whitefang's Shatter beside the Shattered Sun's).
SPELL_OWNER = {
    91443: 'Whitefang',                     # SPELL_FANG_SHATTER (runes.cpp), in Ember's Wrath's block
    95462: 'Stormbound Conduit',            # SPELL_CONDUIT_AFTERSHOCK_TICK (retired), in the Raptor Pack's block
    # The Spellblade's second range, 94510-94563 (runes.cpp: Spellstrike and Unleashed for Nature, Shadow and Holy,
    # the Attuned heals, Sigil Burst), after the Void Knight's marker
    **{i: 'Spellblade' for i in range(94510, 94564)},
    # Found by the step 8 audit (runes.cpp / tank_runes.cpp's enums against the blocks): spells laid out before their
    # rune's marker, so their block reads the rune before. Their simulations named the live ones, so OWNED already had
    # them right; these keep it so by id. The tanks' strikes, wards and commands (tank_runes.cpp) before 91490, 91510
    # and 91530; Blood Reclamation (91485) stays out: the Red Communion's and the Black Covenant's both (by name).
    **{i: 'Red Communion' for i in range(91480, 91489) if i != 91485},
    **{i: 'Primal Worldwarden' for i in range(91500, 91509)},
    **{i: 'Black Covenant' for i in range(91520, 91530)},
    # The Scarlet Benediction's spells before its marker 93400 (Echo, Benediction, Crimson Burst, the retired
    # stand-ins' heals: they read as the Trueshot's), and the Scarlet Craving's retired Lacerate (the Veilblade's).
    **{i: 'Scarlet Benediction' for i in range(93386, 93400)},
    95586: 'Scarlet Craving', 95587: 'Scarlet Craving',
}
BY_ID = {**OWN_KIT, **SPELL_OWNER}


def markers():
    found = {}
    for spell in patch_runes.SPELLS:
        if spell['name'].startswith('Rune of'):
            found[spell['id']] = (spell['name'], spell.get('icon'))
    return found


def blocks(marks):
    """(first id, marker) of every block a rune's spells are in, sorted: its marker's and its option tables'."""
    by_icon = {}
    for marker, (_, icon) in marks.items():
        by_icon.setdefault(icon, []).append(marker)
    starts = [(marker, marker) for marker in marks]
    for value in vars(patch_runes).values():
        if (isinstance(value, list) and value and all(isinstance(x, tuple) and len(x) == 3 and isinstance(x[0], int)
                                                       and isinstance(x[1], str) and isinstance(x[2], list)
                                                       for x in value)):
            for first, icon, _ in value:
                owners = by_icon.get(icon)
                if owners and len(owners) == 1:
                    starts.append((first, owners[0]))
    return sorted(set(starts))


def owner(spell_id, starts):
    found = None
    for first, marker in starts:
        if first > spell_id:
            break
        found = marker
    return found


def class_spells(dbc_dir):
    """Spell name -> ids, of the classes' spells (a spell family) and our own (the Demon Hunter's, the Monk's)."""
    data = (Path(dbc_dir) / 'Spell.dbc').read_bytes()
    _, count, fields, size, _ = struct.unpack_from('<4s4I', data)
    strings = data[20 + count * size:]
    rune_ids = {s['id'] for s in patch_runes.SPELLS}
    own = {s['id'] for s in patch_spells.SPELLS} - rune_ids
    names = {}
    for i in range(count):
        row = struct.unpack_from(f'<{fields}I', data, 20 + i * size)
        if row[0] in rune_ids or not (row[SPELL_FAMILY] or row[0] in own):
            continue
        offset = row[SPELL_NAME]
        name = strings[offset:strings.index(b'\0', offset)].decode('utf-8', 'replace')
        names.setdefault(name.lower(), set()).add(row[0])
    return names


def spell_names(dbc_dir):
    """Spell id -> name, from Spell.dbc."""
    data = (Path(dbc_dir) / 'Spell.dbc').read_bytes()
    _, count, fields, size, _ = struct.unpack_from('<4s4I', data)
    strings = data[20 + count * size:]
    names = {}
    for i in range(count):
        row = struct.unpack_from(f'<{fields}I', data, 20 + i * size)
        offset = row[SPELL_NAME]
        names[row[0]] = strings[offset:strings.index(b'\0', offset)].decode('utf-8', 'replace')
    return names


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    plan = json.loads(Path(sys.argv[1]).read_text())
    results = {r['name']: r for r in json.loads(Path(sys.argv[2]).read_text())}
    marks = markers()
    by_name = {norm(name): marker for marker, (name, _) in marks.items()}
    starts = blocks(marks)
    damage, healing, shields = kinds()
    rune_output = [i for i in sorted(set(damage) | set(healing) | set(shields)) if i not in FIREFORGED
                   and i not in ENHANCEMENT]
    names = class_spells(sys.argv[3])
    id_names = spell_names(sys.argv[3])

    rune_names = {}
    for spell in patch_runes.SPELLS:
        rune_names.setdefault(spell['name'].lower(), set()).add(spell['id'])

    def simulated(rune):
        """(the kit's sources, every source) of the rune's simulation, by base name."""
        result = results.get(rune)
        kit, every = set(), set()
        if result:
            for scenario in result['scenarios'].values():
                for key in ('damage', 'healing', 'absorbs', 'reductions'):
                    kit |= {base_name(n) for n in scenario['baseline_result'].get(key) or {}}
                for combo in scenario['combos']:
                    for key in ('damage', 'healing', 'absorbs'):
                        every |= {base_name(n) for n in combo['result'].get(key) or {}}
        return kit, every

    # A rune spell named in a rune's simulation is that rune's (two runes naming it: both's); the rest go by block.
    # A name several runes' spells share ("Eruption": the Stormreaver's 91403, the Plaguefield's 94168, the Magma
    # Heart's 94197, the Flame Speaker's 94670) is resolved by id, each rune its own spell only (before, every rune
    # naming it owned all four, and PlanPower gave the Magma Heart's eruption the Stormreaver's scale beside it).
    output_ids = set(rune_output)

    def evidence(spell_id):
        """The rune a spell is, by id: OWN_KIT / SPELL_OWNER, else its id block's (normalized name)."""
        if spell_id in BY_ID:
            return norm(BY_ID[spell_id])
        marker = owner(spell_id, starts)
        return norm(marks[marker][0]) if marker in marks else None

    naming = {}
    for rune in plan:
        kit, every = simulated(rune)
        for source in every - kit:
            if source.lower() in rune_names:
                naming.setdefault(source.lower(), set()).add(rune)
    named = {}
    for source, runes in naming.items():
        ids = sorted(rune_names[source])
        shared = [i for i in ids if i in output_ids]
        by_id = {i: {r for r in runes if norm(r) == evidence(i)} for i in shared}
        if len(shared) < 2 or not any(by_id.values()):
            # one spell of that name (shared by the runes naming it, if several), or several none of the naming
            # runes' ids tells apart (one rune's spells outside its id block): every naming rune's, as before
            for spell_id in ids:
                named.setdefault(spell_id, set()).update(runes)
            continue
        # several spells of that name: each to the naming rune it is by id; one no naming rune's by id goes by
        # its own id (OWN_KIT, SPELL_OWNER or block), not to every rune naming it
        for spell_id in shared:
            if by_id[spell_id]:
                named.setdefault(spell_id, set()).update(by_id[spell_id])

    entries, owned, made, amplified, missing = [], [], [], [], []
    for rune, p in sorted(plan.items()):
        marker = by_name.get(norm(rune))
        if marker is None:
            missing.append(f'{rune}: no marker')
            continue
        index = len(entries)
        entries.append((marker, ROLES[p['role']], p['rune_scale'], p['amplify'], p['kit_bonus'],
                        p.get('sustain', 1.0), rune))
        owned += [(i, index) for i in rune_output
                  if (norm(BY_ID[i]) == norm(rune) if i in BY_ID
                      else rune in named[i] if i in named else owner(i, starts) == marker)]
        for source in p.get('amplified') or []:
            ids = names.get(ALIASES.get(base_name(source), base_name(source)).lower())
            if ids:
                amplified += [(i, index) for i in sorted(ids)]
            elif source.lower() not in ('auto attack', 'melee', 'auto shot', 'wand'):
                missing.append(f'{rune}: amplified {source}')
        # what the simulation counts as the rune's beyond its own spells: the player abilities used only with it
        kit, every = simulated(rune)
        for source in sorted(every - kit):
            if source.lower() in rune_names:
                continue
            ids = names.get(ALIASES.get(source, source).lower())
            if ids:
                made += [(i, index) for i in sorted(ids)]

    lines = ['// Generated by tools/sim/plan_to_server.py from the balancing plan (tools/sim/plan_1201.json), for',
             '// src/rune_power.cpp. Do not edit.',
             '#ifndef MOD_TITAN_RUNE_PLAN_H', '#define MOD_TITAN_RUNE_PLAN_H', '', '#include "Define.h"', '',
             'namespace RunePlan', '{',
             '    enum Role : uint8 { ROLE_DAMAGE, ROLE_HEAL, ROLE_TANK };', '',
             '    struct Rune', '    {', '        uint32 Marker;          // the bound rune\'s aura',
             '        Role RuneRole;', '        float Scale, Amplify, KitBonus;',
             '        float Sustain;          // a tank rune\'s own heals and shields, in place of its scale',
             '    };', '',
             '    constexpr Rune RUNES[] = {']
    for marker, role, scale, amplify, bonus, sustain, rune in entries:
        lines.append(f'        {{ {marker}, Role({role}), {scale}f, {amplify}f, {bonus}f, {sustain}f }},   // {rune}')
    lines.append('    };')

    def pairs(name, items, comment):
        lines.append(f'    // {comment}')
        lines.append(f'    constexpr uint32 {name}[][2] = {{')
        row = []
        for spell_id, index in items:
            row.append(f'{{ {spell_id}, {index} }}')
            if len(row) == 8:
                lines.append('        ' + ', '.join(row) + ',')
                row = []
        if row:
            lines.append('        ' + ', '.join(row) + ',')
        lines.append('    };')

    pairs('OWNED', owned + made, 'spell -> rune (RUNES index) whose own output it is: its spells, and the player '
          'abilities used only with it')
    pairs('AMPLIFIED', amplified, 'spell -> rune amplifying it (a kit ability it names)')

    # One ability's tuning on top of the rune's amplify (a kit ability it names) or rune scale (its own spell), by
    # the spell's name, every rank and triggered copy: the plan's amplify_by and own_by.
    lines += ['', '    struct Tune', '    {', '        uint32 Marker;', '        char const* Name;',
              '        float Power;', '    };', '', '    constexpr Tune TUNES[] = {']
    tunes = 0
    known_names = set(id_names.values())
    for marker, _, _, _, _, _, rune in entries:
        p = plan[rune]
        for spell, power in sorted({**(p.get('amplify_by') or {}), **(p.get('own_by') or {})}.items()):
            lines.append(f'        {{ {marker}, "{spell}", {power}f }},   // {rune}')
            tunes += 1
            if spell not in known_names:
                missing.append(f'{rune}: tuned {spell} (no spell of that name)')
    if not tunes:
        lines.append('        { 0, "", 1.0f },')
    lines += ['    };', '}', '', '#endif', '']
    HEADER.write_text('\n'.join(lines))

    lua = ['-- Generated by tools/sim/plan_to_server.py from the balancing plan (tools/sim/plan_1201.json): each rune\'s',
           '-- tuning (rune_power.cpp applies it), by its name as plan.py normalizes it: its multipliers, the kit',
           '-- abilities it amplifies and its own effects (OWNED: its spells and the abilities used only with it). Do',
           '-- not edit.',
           'EMBERFORGE_RUNE_PLAN = {']

    def quoted(items):
        return ', '.join('"' + n.replace('"', '\\"') + '"' for n in items)

    index_of = {entry[6]: i for i, entry in enumerate(entries)}
    for rune, p in sorted(plan.items()):
        kit_names = sorted({base_name(n) for n in p.get('amplified') or []
                            if n.lower() not in ('auto attack', 'melee', 'auto shot', 'wand')})
        own_names = sorted({id_names[i] for i, index in owned + made
                            if index == index_of.get(rune) and i in id_names and id_names[i]
                            and not id_names[i].startswith('Rune of')})
        lua.append(f'    ["{norm(rune)}"] = {{ role = "{p["role"]}", scale = {p["rune_scale"]}, '
                   f'amplify = {p["amplify"]}, kit = {p["kit_bonus"]}, amplified = {{ {quoted(kit_names)} }},')
        by = ', '.join(f'["{n}"] = {v}' for n, v in sorted((p.get('amplify_by') or {}).items()))
        own_by = ', '.join(f'["{n}"] = {v}' for n, v in sorted((p.get('own_by') or {}).items()))
        sustain = f', sustain = {p["sustain"]}' if p.get('sustain', 1.0) != 1.0 else ''
        lua.append(f'        own = {{ {quoted(own_names)} }}' + (f', amplify_by = {{ {by} }}' if by else '')
                   + (f', own_by = {{ {own_by} }}' if own_by else '') + sustain + ' },')
    lua.append('}')
    ADDON_PLAN.write_text('\n'.join(lua) + '\n')
    print(f'Wrote {HEADER}: {len(entries)} runes, {len(owned)} own spells and {len(made)} abilities of theirs, '
          f'{len(amplified)} amplified, {tunes} abilities tuned')
    for m in missing:
        print('  missing:', m)
    # The rule (plan.py's AMPLIFY_LEAST): no rune makes the abilities it names weaker than no rune does.
    under = sorted((p['amplify'], rune) for rune, p in plan.items() if p['amplify'] < AMPLIFY_LEAST)
    if under:
        print(f'  warning: {len(under)} runes amplify under {AMPLIFY_LEAST} (re-solve the plan with plan.py):')
        for amplify, rune in under:
            print(f'    {rune}: {amplify}')


if __name__ == '__main__':
    main()
