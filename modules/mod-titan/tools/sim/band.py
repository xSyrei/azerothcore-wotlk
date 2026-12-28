#!/usr/bin/env python3
"""The balancing pass of 2026-12-28: every rune brought into its role's band, set by the runes the owner tuned in
game (the Shaman runes of 2026-12-26: the Stormbound Conduit, the Magma Heart, the Kindled Effigy, the Forgebrand).

Weak runes come up and strong ones down: each rune's three levers (plan.py's rune scale, amplify and kit bonus) are
solved from a controlled run of the current plan, so that its best build lands in its band and its own effects stay
about half of what it deals (never dwarfed by the kit abilities, never towering over them). The bands, on the
controlled test's sheets (sim units; in game about 1.35 times that, the owner's meter against the simulation, see
.agents/plans/balance-pass/balance-pass.ANALYSIS.md):
- damage, by what the rune is for (its best pack over its best single now: KIND_SINGLE_MOST / KIND_PACK_LEAST):
  single target 15,000 on one enemy (at most 25,000 on a pack); both 13,500 and 30,000; packs 33,000 on a pack (at
  least 9,000 on one enemy);
- healers HEAL_TARGET healing a second; tanks TANK_TARGET % of maximum health a second on one enemy, at most
  TANK_PACK_MOST on a pack (plan.py's scale alone).
Hand-tuned runes (plan.py PINNED) are kept as they are.

Usage: python3 band.py <results.json (a controlled run of plan.json)> <plan.json> <out plan.json>
"""

import json
import os
import sys
from pathlib import Path

import numpy as np

import plan as P

KIND_SINGLE_MOST, KIND_PACK_LEAST = 1.6, 2.6        # pack / single: under it a single-target rune, from it a pack one
BANDS = {   # kind: (single target, pack target, pack most, single least)
    'single': (15000.0, None, 25000.0, None),
    'both': (13500.0, 30000.0, None, None),
    'pack': (None, 33000.0, None, 9000.0),
}
SHARE_TARGET, SHARE_LEAST, SHARE_MOST, PACK_SHARE_MOST = 0.55, 0.45, 0.65, 0.80
HEAL_TARGET = 10500.0
TANK_TARGET, TANK_PACK_MOST = 6.0, 9.0
AMPLIFY = (1.0, 3.0)        # a named ability at most 3 times (the owner's tuned runes reach 6, on one ability each)
KIT_BONUS = (1.0, 3.0)
SCALE = (0.1, 15.0)
DAMP = os.environ.get('BAND_DAMP') == '1'
TOP_LINE_MOST, TOP_LINE_MOST_PACK = 0.45, 0.55     # the largest line's share of the best build


# A rune's own bounds on a lever, where the shared ones mislead:
# - the Spectral Blade's phantom strikes for a share of Eviscerate as dealt, so its amplify lifts both and keeps the
#   owner's tuned shape (phantom against Eviscerate); its scale stays as it was;
# - the Spellblade's best build turns to Fireball once it is amplified (79% of it at 6), and its kit is a sliver;
# - the Gathering Squall carries itself: its Lightning Bolt, Chain Lightning and the rest of the kit as they are (the
#   owner: "fine as is"; a kit bonus would lift a paired rune's kit too);
# - Arcane Mind: Arcane Blast carried 64% of it on one enemy at 1.35, the rune's own echo 31%.
BOUNDS = {
    'Spectral Blade': {'rune_scale': (0.94, 0.94)},
    'Spellblade': {'amplify': (1.0, 1.5), 'kit_bonus': (1.0, 1.5)},
    'Gathering Squall': {'amplify': (1.0, 1.0), 'kit_bonus': (1.0, 1.0)},
    'Arcane Mind': {'amplify': (1.0, 1.0)},
}


def kind(single, pack):
    ratio = pack / single if single > 0 else 1.0
    return 'single' if ratio < KIND_SINGLE_MOST else 'pack' if ratio >= KIND_PACK_LEAST else 'both'


def lines(r, amplified):
    """The best build's lines, single and pack: [(its damage or healing, 'o' other kit / 'l' amplified / 'n' own)]."""
    keys = ['damage'] if r['role'] == 'damage' else ['healing', 'absorbs']
    kit = set()
    for s in r['scenarios'].values():
        for k in keys + ['reductions']:
            kit |= set(s['baseline_result'].get(k) or {})
    out = []
    for sc in ('single', 'pack'):
        res = r['scenarios'][sc]['combos'][0]['result']
        row = []
        for k in keys:
            for name, v in (res.get(k) or {}).items():
                if v > 0:
                    row.append((v, 'n' if name not in kit else 'l' if name in amplified else 'o'))
        out.append(row)
    return out


def solve(r, prev):
    single, pack = lines(r, set(prev['amplified']))
    pa, pg, pr = prev['amplify'], prev['kit_bonus'], prev['rune_scale']
    bounds = {'amplify': AMPLIFY, 'kit_bonus': KIT_BONUS, 'rune_scale': SCALE, **BOUNDS.get(r['name'], {})}
    a, g, s = np.meshgrid(np.geomspace(*bounds['amplify'], 70), np.linspace(*bounds['kit_bonus'], 41),
                          np.geomspace(*bounds['rune_scale'], 160), indexing='ij')
    lever = {'o': g / pg, 'l': a / pa, 'n': s / pr}

    def evaluate(row):
        values = [v * lever[c] for v, c in row]
        total = sum(values)
        own = sum((x for x, (_, c) in zip(values, row) if c == 'n'), np.zeros_like(a))
        top = np.max(np.stack(values), axis=0) if values else np.zeros_like(a)
        return total, own / np.maximum(total, 1e-9), top / np.maximum(total, 1e-9)

    t1, share1, top1 = evaluate(single)
    t2, share2, top2 = evaluate(pack)
    score = np.zeros_like(a)
    if r['role'] == 'damage':
        k = prev.get('band') or kind(sum(v for v, _ in single), sum(v for v, _ in pack))   # kept from the first pass
        st, pt, pmost, sleast = BANDS[k]
        if st:
            score += np.log(t1 / st) ** 2 * 40
        if pt:
            score += np.log(t2 / pt) ** 2 * 40
        if pmost:
            score += np.maximum(0.0, np.log(t2 / pmost)) ** 2 * 40
        if sleast:
            score += np.maximum(0.0, np.log(sleast / t1)) ** 2 * 40
        score += (np.maximum(0.0, share2 - PACK_SHARE_MOST) ** 2 + np.maximum(0.0, SHARE_LEAST - share2) ** 2) * 20
        score += np.maximum(0.0, top2 - TOP_LINE_MOST_PACK) ** 2 * 20
    else:
        k = 'heal'
        score += np.log(t1 / HEAL_TARGET) ** 2 * 40
    score += (share1 - SHARE_TARGET) ** 2 * 4
    score += (np.maximum(0.0, share1 - SHARE_MOST) ** 2 + np.maximum(0.0, SHARE_LEAST - share1) ** 2) * 20
    # one line on the meter carrying the rune (tightly stacked: the owner's rule)
    score += np.maximum(0.0, top1 - TOP_LINE_MOST) ** 2 * 20
    # the smallest reshaping: the levers moving together, the kit bonus as little as it can
    score += (np.log(a / pa) - np.log(s / pr)) ** 2 * 0.02 + np.log(g) ** 2 * 0.3 + np.log(a) ** 2 * 0.02
    i = np.unravel_index(np.argmin(score), score.shape)
    return (k, float(a[i]), float(g[i]), float(s[i]), float(t1[i]), float(t2[i]), float(share1[i]),
            float(top1[i]))


def main():
    results = json.loads(Path(sys.argv[1]).read_text())
    plan = json.loads(Path(sys.argv[2]).read_text())
    out = json.loads(json.dumps(plan))
    for r in results:
        name = r['name']
        p = plan.get(name)
        if not p or p.get('pinned') or name in P.PINNED:
            continue
        if r['role'] == 'tank':
            m1, m2 = r['scenarios']['single']['combos'][0]['value'], r['scenarios']['pack']['combos'][0]['value']
            t = min(TANK_TARGET / m1 if m1 > 0 else 1.0, TANK_PACK_MOST / m2 if m2 > 0 else 1.0)
            out[name]['rune_scale'] = round(p['rune_scale'] * t, 3)
            print(f'{name:<26} tank   scale {p["rune_scale"]} -> {out[name]["rune_scale"]}')
            continue
        k, a, g, s, t1, t2, share, top = solve(r, p)
        if DAMP:                        # a pass after the first: half the step (the best build can change)
            a, g, s = (a * p['amplify']) ** 0.5, (g * p['kit_bonus']) ** 0.5, (s * p['rune_scale']) ** 0.5
        out[name].update(amplify=round(a, 2), kit_bonus=round(g, 2), rune_scale=round(s, 3))
        if r['role'] == 'damage':
            out[name]['band'] = k
        print(f'{name:<26} {k:<6} amp {p["amplify"]:.2f}->{a:.2f} kit {p["kit_bonus"]:.2f}->{g:.2f} '
              f'scale {p["rune_scale"]:.3f}->{s:.3f}  single {t1:7.0f} pack {t2:7.0f} own {share:.2f} top {top:.2f}')
    Path(sys.argv[3]).write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
