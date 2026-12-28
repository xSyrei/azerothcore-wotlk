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

from engine import HEALER_HEALING, Sim, Target   # noqa: E402
from profiles import CONTROL, PROFILES, control_profiles    # noqa: E402

DURATION = 180.0
SCENARIOS = {'single': Target(count=1), 'pack': Target(count=5)}


def metric(role, result):
    # A healer's score is what the game shows: their heals HEALER_HEALING times (rune_power.cpp's healer cut), their
    # shields whole. TITAN_SIM_EFFECTIVE=1: by the healing that lands on missing health (engine.py's effective view).
    if role == 'heal':
        heals = result['ehps'] if os.environ.get('TITAN_SIM_EFFECTIVE') == '1' else result['hps']
        return heals * HEALER_HEALING + result['aps']
    return {'damage': result['dps'], 'tank': result['mitigated_pct']}[role]


# TITAN_SIM_PLAN=<plan.json>: the balancing plan, by rune name: rune_scale (on every source the kit lacks: the rune's
# own), amplify (a multiplier) on the kit sources in amplified. The baseline (no rune) is never changed.
PLAN = json.loads(Path(os.environ['TITAN_SIM_PLAN']).read_text()) if os.environ.get('TITAN_SIM_PLAN') else {}


def mean(results):
    """The mean of several sheets' results (a hybrid rune played either way): every number and every source's."""
    if len(results) == 1:
        return results[0]
    out = {}
    for key, value in results[0].items():
        if isinstance(value, dict):
            names = {n for r in results for n in r[key]}
            merged = {n: sum(r[key].get(n, 0.0) for r in results) / len(results) for n in names}
            out[key] = dict(sorted(merged.items(), key=lambda kv: -kv[1]))
        else:
            out[key] = sum(r[key] for r in results) / len(results)
    return out


def run_module(module):
    # TITAN_SIM_PROFILE: every damage rune on that profile instead of its own (one Hero for all of them).
    forced = os.environ.get('TITAN_SIM_PROFILE')
    profiles = [PROFILES[forced if forced and module.ROLE == 'damage' else module.PROFILE]]
    if CONTROL:
        profiles = control_profiles(module)     # a hybrid played either way: both sheets, scored on their mean
    out = {'rune': module.RUNE, 'name': module.NAME, 'role': module.ROLE,
           'profile': ' + '.join(p.name for p in profiles) + (' (mean)' if len(profiles) > 1 else ''),
           'slots': module.SLOTS, 'scenarios': {}}
    plan = PLAN.get(module.NAME)
    # The kit: every source the Hero has without the rune, in any scenario (Starfire on one enemy is the kit's on a
    # pack too, where the kit alone casts Hurricane instead).
    bases, kit = {}, set()
    for scenario, target in SCENARIOS.items():
        runs = []
        for profile in profiles:
            base = Sim(profile, target, DURATION)
            module.simulate(base, None)
            runs.append(base.result())
            kit |= set(base.damage) | set(base.healing) | set(base.absorbs) | set(base.reductions)
        bases[scenario] = runs
    for scenario, target in SCENARIOS.items():
        base_result = mean(bases[scenario])
        combos = []
        for picks in itertools.product(*(range(len(s)) for s in module.SLOTS)):
            runs = []
            for profile in profiles:
                sim = Sim(profile, target, DURATION)
                if plan:
                    sim.kit_sources = kit | set(plan.get('replacements', []))
                    sim.rune_scale = plan['rune_scale']
                    sim.kit_bonus = plan.get('kit_bonus', 1.0)
                    sim.amplify = {name: plan['amplify'] * plan.get('amplify_by', {}).get(name, 1.0)
                                   for name in plan['amplified']}   # amplify_by: rune_plan.h TUNES
                    sim.own_by = plan.get('own_by', {})
                    sim.sustain = plan.get('sustain', 1.0) if module.ROLE == 'tank' else 1.0
                module.simulate(sim, picks)
                runs.append(sim.result())
            res = mean(runs)
            combo = {'picks': list(picks), 'names': [module.SLOTS[i][p] for i, p in enumerate(picks)],
                     'value': metric(module.ROLE, res), 'result': res}
            if len(profiles) > 1:
                combo['sheets'] = {p.name: metric(module.ROLE, r) for p, r in zip(profiles, runs)}
            combos.append(combo)
        combos.sort(key=lambda c: -c['value'])
        out['scenarios'][scenario] = {'baseline': metric(module.ROLE, base_result), 'baseline_result': base_result,
                                      'combos': combos}
        if len(profiles) > 1:                   # each sheet's own: its baseline (each combo's under 'sheets')
            out['scenarios'][scenario]['baseline_sheets'] = {p.name: metric(module.ROLE, r)
                                                             for p, r in zip(profiles, bases[scenario])}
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
