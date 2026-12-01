#!/usr/bin/env python3
"""Runs every rune module (runes/*.py) for its profile: without the rune (its class kit alone), then every
combination of its options, against 1 enemy and a pack of 5; writes out/results.json and prints a summary.

Usage: TITAN_SIM_DBC=<patched DBCs> TITAN_SIM_STOCK_DBC=<stock DBCs> python3 run.py [rune module names...]
"""

import importlib
import os
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from engine import Sim, Target   # noqa: E402
from profiles import CONTROL, PROFILES, control_profile    # noqa: E402

DURATION = 180.0
SCENARIOS = {'single': Target(count=1), 'pack': Target(count=5)}


def metric(role, result):
    # TITAN_SIM_EFFECTIVE=1: healers scored by the healing that lands on missing health (engine.py's effective view).
    if role == 'heal' and os.environ.get('TITAN_SIM_EFFECTIVE') == '1':
        return result['ehps'] + result['aps']
    return {'damage': result['dps'], 'heal': result['hps'] + result['aps'],
            'tank': result['mitigated_pct']}[role]


def run_module(module):
    # TITAN_SIM_PROFILE: every damage rune on that profile instead of its own (one Hero for all of them).
    forced = os.environ.get('TITAN_SIM_PROFILE')
    profile = PROFILES[forced if forced and module.ROLE == 'damage' else module.PROFILE]
    if CONTROL:
        profile = control_profile(module)
    out = {'rune': module.RUNE, 'name': module.NAME, 'role': module.ROLE, 'profile': profile.name,
           'slots': module.SLOTS, 'scenarios': {}}
    for scenario, target in SCENARIOS.items():
        base = Sim(profile, target, DURATION)
        module.simulate(base, None)
        base_result = base.result()
        combos = []
        for picks in itertools.product(*(range(len(s)) for s in module.SLOTS)):
            sim = Sim(profile, target, DURATION)
            module.simulate(sim, picks)
            res = sim.result()
            combos.append({'picks': list(picks), 'names': [module.SLOTS[i][p] for i, p in enumerate(picks)],
                           'value': metric(module.ROLE, res), 'result': res})
        combos.sort(key=lambda c: -c['value'])
        out['scenarios'][scenario] = {'baseline': metric(module.ROLE, base_result), 'baseline_result': base_result,
                                      'combos': combos}
    return out


def main(names):
    folder = HERE / 'runes'
    modules = sorted(p.stem for p in folder.glob('*.py') if not p.stem.startswith('_'))
    if names:
        modules = [m for m in modules if m in names]
    results = []
    for name in modules:
        module = importlib.import_module(f'runes.{name}')
        res = run_module(module)
        results.append(res)
        for scenario, data in res['scenarios'].items():
            best, worst = data['combos'][0], data['combos'][-1]
            unit = {'damage': 'dps', 'heal': 'hps', 'tank': '% hp/s'}[res['role']]
            base = data['baseline'] or 1e-9
            print(f"{res['name']:<28} {scenario:<6} base {data['baseline']:8.1f} {unit}  best {best['value']:8.1f} "
                  f"(x{best['value'] / base:4.2f}: {' / '.join(best['names'])})  worst {worst['value']:8.1f} "
                  f"(x{worst['value'] / base:4.2f})")
    (HERE / 'out').mkdir(exist_ok=True)
    target = HERE / 'out' / os.environ.get('TITAN_SIM_OUT', 'results.json')
    if names and target.exists():
        old = {r['rune']: r for r in json.loads(target.read_text())}
        old.update({r['rune']: r for r in results})
        results = sorted(old.values(), key=lambda r: r['rune'])
    target.write_text(json.dumps(results, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
