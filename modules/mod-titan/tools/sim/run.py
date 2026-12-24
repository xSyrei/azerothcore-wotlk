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


# TITAN_SIM_PLAN=<plan.json>: the balancing plan, by rune name: rune_scale (on every source the kit lacks: the rune's
# own), amplify (a multiplier) on the kit sources in amplified. The baseline (no rune) is never changed.
PLAN = json.loads(Path(os.environ['TITAN_SIM_PLAN']).read_text()) if os.environ.get('TITAN_SIM_PLAN') else {}


def run_module(module):
    # TITAN_SIM_PROFILE: every damage rune on that profile instead of its own (one Hero for all of them).
    forced = os.environ.get('TITAN_SIM_PROFILE')
    profile = PROFILES[forced if forced and module.ROLE == 'damage' else module.PROFILE]
    if CONTROL:
        profile = control_profile(module)
    out = {'rune': module.RUNE, 'name': module.NAME, 'role': module.ROLE, 'profile': profile.name,
           'slots': module.SLOTS, 'scenarios': {}}
    plan = PLAN.get(module.NAME)
    # The kit: every source the Hero has without the rune, in any scenario (Starfire on one enemy is the kit's on a
    # pack too, where the kit alone casts Hurricane instead).
    bases, kit = {}, set()
    for scenario, target in SCENARIOS.items():
        base = Sim(profile, target, DURATION)
        module.simulate(base, None)
        bases[scenario] = base.result()
        kit |= set(base.damage) | set(base.healing) | set(base.absorbs) | set(base.reductions)
    for scenario, target in SCENARIOS.items():
        base_result = bases[scenario]
        combos = []
        for picks in itertools.product(*(range(len(s)) for s in module.SLOTS)):
            sim = Sim(profile, target, DURATION)
            if plan:
                sim.kit_sources = kit | set(plan.get('replacements', []))
                sim.rune_scale = plan['rune_scale']
                sim.kit_bonus = plan.get('kit_bonus', 1.0)
                sim.amplify = {name: plan['amplify'] for name in plan['amplified']}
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
        # By rune and name: a rune with two lines (the Sanctified Paragon's healer and tank) keeps both.
        old = {(r['rune'], r['name']): r for r in json.loads(target.read_text())}
        old.update({(r['rune'], r['name']): r for r in results})
        results = sorted(old.values(), key=lambda r: (r['rune'], r['name']))
    target.write_text(json.dumps(results, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
