#!/usr/bin/env python3
"""The balancing plan: each rune's rune scale and amplified kit abilities, solved from a controlled-test run.

Three levers a rune: its rune scale (a multiplier on everything it makes itself: its strikes, clones, storms,
heals), amplify (a multiplier, from AMPLIFY_LEAST (1.0: a rune never weakens what it names) to AMPLIFY_MOST, on the
kit abilities it names, the Catalog's builtFrom and spentWith: Rupture for the Scarlet Craving), and a kit bonus (at
most KIT_BONUS_MOST) on the rest of the kit, for a rune whose named abilities are too small a share to carry it. A
replacement ability (Sabre Slash for Sinister Strike, Recall Glaive for Throw Glaive: REPLACEMENTS) is the rune's
own, an interaction with it (counted as the kit's, amplified with it, only with REPLACEMENTS_ARE_KIT). A pass after
the first takes half its step (the square root of the correction): full steps overshot and swung back.
Each rune's levers are solved against its best build:
- single target: a damage rune's best build TARGET_DPS on its sheet, whatever its kit does alone (kits differ:
  a Warrior's 750, a caster's 2,500; the kit's multiple left the weak kits' runes at a few hundred), a healer's
  TARGET_SINGLE times its kit;
- pack of 5: a damage rune at most PACK_DPS_MOST (and TARGET_DPS at least), a healer at most PACK_MOST times;
- both: what the rune makes about RUNE_SHARE_TARGET of the total, a little more than the rest of the kit (its own
  effects and the kit abilities it plays into both matter; the rune's slightly more, to play into it).
Tanks (scored on the rune alone, no kit baseline): one scale on all the rune does, to TANK_TARGET % of maximum
health a second on one enemy, at most TANK_PACK_MOST on a pack.

Usage: python3 plan.py <results.json> <out plan.json> [<previous plan.json> (a second pass on its After run)]
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATALOG = HERE.parent.parent / 'client-patch' / 'AddOns' / 'Emberforge_Runes' / 'Catalog.lua'
TARGET_SINGLE, PACK_MOST, PACK_LEAST, RUNE_SHARE_TARGET = 2.0, 3.5, 1.5, 0.52
TARGET_DPS, PACK_DPS_MOST = 4000.0, 12000.0              # damage runes, on the controlled test's sheets
RUNE_SHARE_LEAST, RUNE_SHARE_MOST = 0.45, 0.60          # the band a rune is on target in, on one enemy
PACK_SHARE_MOST = 0.70                                  # on a pack (its own area effects carry more there)
# A rune never makes the kit abilities it names weaker than no rune does (the owner's rule, 2026-12-25, every rune):
# amplify at least 1.0; a rune too strong is balanced with its rune scale and kit bonus. Was 0.70 (the Conduit's
# Lightning Bolt 20% and the Magma Heart's four spells 30% under no rune). plan_to_server.py warns on any below.
AMPLIFY_LEAST = 1.0
RUNE_SCALE_MOST = 2.0                                   # a weak rune's own effects may double to reach its share
TANK_TARGET, TANK_PACK_MOST = 6.0, 9.0
AMPLIFY_MOST, KIT_BONUS_MOST = 2.0, 1.5
# Runes whose kit is too weak to reach TARGET_DPS within the usual bounds: (amplify, kit bonus, rune scale) at most.
WIDER_BOUNDS = {name: (2.5, 2.0, 3.0) for name in ('The Deathcaller', 'Tempest of Steel', 'Duelist', 'Crimson Tempo')}
WIDER_SHARE = 0.65                                      # and the rune carries more: its own effects about 65%
RUNE_SCALE_LEAST = 0.10                 # a rune keeps at least a tenth of its own effects: its mechanic stays
# The rune abilities that take a kit ability's place (runes.cpp STAND_INS): the kit's, in their new form.
REPLACEMENTS = {'Trueshot', 'Pistol Shot', 'Sabre Slash', 'Broadside', 'Ball Lightning', 'Storm Lance', 'Thunderbomb',
                'Magma Breaker', 'Verdant Embrace', 'Reversion', 'Dream Breath', 'Spiritbloom', 'Seraphic Flare',
                'Dawn Vow', 'Recall Glaive', 'Void Lash', 'Venom Burst', "Assassin's Edge", 'Shadow Ambush'}


# Hand-tuned entries a re-solve keeps as they are (rune -> its levers; the amplified list is still found as usual).
# amplify_by / own_by: one ability's tuning on top of amplify / rune_scale (generated into rune_plan.h TUNES, by name).
# - Stormbound Conduit (2026-12-26, the owner in game: Chain Lightning and Lightning Bolt out-damaged the rune's own
#   Fulmination and Ball Lightning): the solve had amplify 1.077, rune scale 0.344; now amplify 1.0 and scale 0.365,
#   the same total (best single 4,016 -> 4,029 on the controlled sheets), the 7% moved from the kit abilities to the
#   rune's own strikes; Ball Lightning's burst 100% -> 110% (runes.cpp). The kit at full strength is its floor: on
#   one enemy the rune's own share can't pass ~58% without the total rising.
#   Then the owner asked for its own strikes 75% stronger (scale 0.365 -> 0.64): best single 4,029 -> 5,770, best
#   pack 8,995 -> 14,133 on the controlled sheets, deliberately above the other damage runes. Then Chain Lightning
#   50% and Lightning Bolt 20% above its amplify (amplify_by), Ball Lightning 110% -> 94%;
#   then Chain Lightning 110% and Lightning Bolt 80% above it. Then the owner's goal, 60-100K damage a second on a
#   pack in game (it sat at 35-40K with the Gathering Squall): everything the Conduit does 2.5x (scale 1.6, Chain
#   Lightning 5x, Lightning Bolt 4.5x, Earth Shock 2.5x), far above the other runes on purpose; then tightened in game:
#   Chain Lightning 6x (then 5.1x), Lightning Bolt 3.75x, Fulmination 32% a charge (runes.cpp, was 40%, 35%), Ball
#   Lightning 85%.
PINNED = {
    'Stormbound Conduit': {'rune_scale': 1.6, 'amplify': 1.0, 'kit_bonus': 1.0,
                           'amplify_by': {'Chain Lightning': 5.1, 'Lightning Bolt': 3.75, 'Earth Shock': 2.5}},
    # The Magma Heart and the Kindled Effigy (2026-12-26, the owner in game): Flame Shock 3x, Lava Burst 2.5x, the
    # Effigy Bolt 4x, Lava Bolt 1.5x and Lava Pool 4.8x, the lines stacked tight; then 25% more on everything they
    # touch (scale 0.535 -> 0.67 and 1.81 -> 2.26, amplify 1.0 -> 1.25), and 25% more again (0.84, 2.83, 1.56).
    'The Magma Heart': {'rune_scale': 0.84, 'amplify': 1.56, 'kit_bonus': 1.0,
                        'amplify_by': {'Lava Burst': 2.5, 'Flame Shock': 3.0}, 'own_by': {'Lava Pool': 4.8}},
    'Kindled Effigy': {'rune_scale': 2.83, 'amplify': 1.56, 'kit_bonus': 1.0,
                       'amplify_by': {'Lava Burst': 2.5, 'Flame Shock': 3.0},
                       'own_by': {'Effigy Bolt': 4.0, 'Lava Bolt': 1.5}},
    # The Stormreaver and the Forgebrand (2026-12-26, the owner in game: 16.6K a second on a pack): Lava Lash 4x, Flame
    # Shock 3x, Molten Wound and Thunderbomb 1.5x, the lines stacked tight; then 3x on everything they touch (scale
    # 0.61 -> 1.83 and 0.74 -> 2.22, amplify 2.0 -> 6.0 and 1.709 -> 5.13).
    # The balance pass (2026-12-28): its own strikes 60% stronger (scale 1.83 -> 2.9), into the band of the runes
    # that do both (it stood at half of it: 7.9K on one enemy, 17.7K on a pack in the controlled test), and the Forgebrand's
    # Quench cut (runes.cpp QUENCH_STEP 0.5 -> 0.2): the pair stays in the owner's 70-100K on a pack.
    # The Tempest of Steel and the Fel Tempest (2026-12-29, the owner in game: the pair read 327K a second on 4
    # dummies, Steel Cyclone 48% of it, Fel Storm 18%; the band's pair is about 75K): calibrated on that reading
    # (the simulation's storms corrected: tempest_of_steel.py GAME_CYCLONE / GAME_WHIRLWIND, fel_tempest.py
    # GAME_STORM), each line cut to stack close: Steel Cyclone 16K, Whirlwind 12K, Fel Storm 15K, Blade Dance 12K,
    # the rest of the kit 21K (kit bonus 1.0: the Tempest's 3.0 raised both kits, Deep Wounds, Seal of Command and
    # Windfury with them).
    'Tempest of Steel': {'rune_scale': 0.87, 'amplify': 1.71, 'kit_bonus': 1.0},
    'Fel Tempest': {'rune_scale': 0.294, 'amplify': 1.37, 'kit_bonus': 1.0},
    # The Veilblade and the Spectral Blade (2026-12-29, the owner in game: the pair read 4.21M in 8 sec of their
    # own time on two Creeping Sludges in Maraudon, 527K a second; Secret Technique's cleave 745K a hit): each
    # copies a share of a hit as dealt, the kit's bonus and the other's amplify already in it, then takes its own
    # scale on top (Secret Technique's "half the hit" read 4.65 times it). Kit bonus and amplify 1.0, scales cut
    # so that reading lands near 78K with its lines close: Eviscerate 16K, Secret Technique 15K, Hemorrhage and
    # Sweeping Shadows 14K, Phantom Strike 12K.
    'Veilblade': {'rune_scale': 1.5, 'amplify': 1.0, 'kit_bonus': 1.0},
    'Spectral Blade': {'rune_scale': 0.3, 'amplify': 1.0, 'kit_bonus': 1.0},
    'Stormreaver': {'rune_scale': 2.9, 'amplify': 6.0, 'kit_bonus': 1.5, 'own_by': {'Thunderbomb': 1.5}},
    'Forgebrand': {'rune_scale': 2.22, 'amplify': 5.13, 'kit_bonus': 1.237,
                   'amplify_by': {'Lava Lash': 4.0, 'Flame Shock': 3.0}, 'own_by': {'Molten Wound': 1.5}},
}

# The tank runes' sustain: their own heals and shields times this (rune_plan.h Rune::Sustain). 2026-12-28 (the owner:
# tanks "virtually unkillable"): on top of the scale, at most about 15% of what the typical tank takes. 2026-12-30 (the
# owner: tanks trade survival for damage): in place of the scale, which now moves their damage alone (band.py, the
# tank damage band), so they cover about 10% of what the typical tank takes, the mean of one enemy and a pack
# (survive.py on the controlled run). Iron Reckoning's is folded into its own numbers (1.0: its card reads what it
# heals and shields).
TANK_SUSTAIN = {
    'Black Covenant': 0.41, 'Echoing Thunder': 0.037, 'Infernal Bastion': 0.7, 'Iron Reckoning': 1.0,
    'Primal Worldwarden': 0.275, 'Red Communion': 0.111, 'Sanctified Paragon (tank)': 0.072, 'Soul Reliquary': 0.117,
    'Sworn Aegis': 0.222, "Ursoc's Champion": 0.116,
}

# Runes that amplify nothing of the kit, whatever their Catalog names: the Duelist (2026-12-24, the owner: its own
# Pistol Shot and Broadside carry it; the re-solve of 2026-12-25 had put Sinister Strike, Eviscerate, Fire Blast and
# Arcane Shot back under its amplify, and Sinister Strike out-hit Pistol Shot again).
NO_AMPLIFY = {'Duelist'}

REPLACEMENTS_ARE_KIT = False
KIT_REPLACEMENTS = REPLACEMENTS if REPLACEMENTS_ARE_KIT else set()


def base_name(source):
    return re.sub(r'\s*\(.*\)$', '', source)


AUTOS = {'auto attack', 'melee', 'auto shot', 'auto attack (off hand)', 'wand'}
STOP = {'your', 'the', 'on', 'in', 'a', 'and', 'or', 'then', 'automatic', 'cat', 'form', 'too', 'target', 'ticks',
        'ticking', 'their', 'own', 'its', 'with', 'at', 'every', 'new'}


def norm(name):
    return re.sub(r'^(rune of )?(the )?', '', name.lower()).strip()


def catalog_links():
    """Rune (normalized name) -> the kit ability names it builds on and spends with (Catalog.lua)."""
    text = CATALOG.read_text()
    links = {}
    for block in re.split(r'\n    \{ id = ', text)[1:]:
        name = re.search(r'name = "([^"]*)"', block)
        if not name:
            continue
        parts = []
        for field in ('builtFrom', 'spentWith', 'role'):
            m = re.search(field + r' = "([^"]*)"', block)
            if m:
                parts.append(m.group(1))
        phrases = []
        for part in parts:
            for piece in re.split(r'[,;()]| and | or | then |: ', part):
                piece = piece.strip()
                if piece:
                    phrases.append(piece)
        links[norm(name.group(1))] = phrases
    return links


def linked_sources(phrases, kit_names):
    """The kit sources a rune names: a source whose name is in a phrase, or a phrase's name in it."""
    out = set()
    for source in kit_names:
        s = source.lower()
        if s in AUTOS or len(s) < 4:
            continue
        base = re.sub(r'\s*\(.*\)$', '', s)
        for phrase in phrases:
            p = phrase.lower()
            words = [w for w in re.findall(r"[a-z':]+", p) if w not in STOP]
            if base in p or (words and ' '.join(words) in base):
                out.add(source)
                break
    return out


def parts(role, scen, amplified):
    """(base, kit other, linked, rune) of a scenario's best build, by the plan's split."""
    res = scen['combos'][0]['result']
    keys = ['damage'] if role == 'damage' else ['healing', 'absorbs']
    kit = scen['kit']
    other = linked = rune = 0.0
    for k in keys:
        for name, v in (res.get(k) or {}).items():
            if name not in kit and base_name(name) not in KIT_REPLACEMENTS:
                rune += v
            elif name in amplified:
                linked += v
            else:
                other += v
    return scen['baseline'], other, linked, rune


def solve(single, pack, prev=(1.0, 1.0, 1.0), role='damage', bounds=(AMPLIFY_MOST, KIT_BONUS_MOST, RUNE_SCALE_MOST),
          share_target=RUNE_SHARE_TARGET):
    """Multipliers (on linked, on the rest of the kit, on rune) for the targets, by a grid search: relative to the
    previous pass's (prev: amplify, kit bonus, rune scale), the results kept in their absolute bounds."""
    import numpy as np
    pa, pg, pr = prev
    amp_most, bonus_most, rune_most = bounds
    k, g, r = np.meshgrid(np.arange(AMPLIFY_LEAST, amp_most + 1e-9, 0.02) / pa,
                          np.arange(1.0, bonus_most + 1e-9, 0.02) / pg,
                          np.arange(RUNE_SCALE_LEAST, rune_most + 1e-9, 0.01) / pr, indexing='ij')
    score = np.zeros_like(k)
    for i, (b, o, l, n) in enumerate((single, pack)):
        if b <= 0:
            continue
        t = o * g + l * k + n * r
        share = np.where(t > 0, n * r / np.maximum(t, 1e-9), 0.0)
        if i == 0:
            score += (share - share_target) ** 2 * 400
        else:
            score += (np.maximum(0.0, share - max(PACK_SHARE_MOST, share_target + 0.1)) ** 2
                      + np.maximum(0.0, RUNE_SHARE_LEAST - share) ** 2) * 400
        if role == 'damage':            # the same weights, on TARGET_DPS in the kit multiple's place
            m = t / TARGET_DPS
            if i == 0:
                score += ((m - 1.0) * TARGET_SINGLE) ** 2 * 10
            else:
                most = PACK_DPS_MOST / TARGET_DPS
                score += (np.maximum(0.0, m - most) * TARGET_SINGLE) ** 2 * 10
                score += (np.maximum(0.0, 1.0 - m) * TARGET_SINGLE) ** 2 * 5
            continue
        m = t / b
        if i == 0:
            score += (m - TARGET_SINGLE) ** 2 * 10
        else:
            score += np.maximum(0.0, m - PACK_MOST) ** 2 * 10 + np.maximum(0.0, PACK_LEAST - m) ** 2 * 5
    # the smallest change that fits
    score += (1.0 - r * pr) ** 2 * 0.05 + (k * pa - 1.0) ** 2 * 0.01 + (g * pg - 1.0) ** 2 * 0.05
    i = np.unravel_index(np.argmin(score), score.shape)
    return float(k[i]), float(g[i]), float(r[i])


def main():
    results = json.loads(Path(sys.argv[1]).read_text())
    previous = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else {}
    links = catalog_links()
    plan = {}
    for r in results:
        name, role = r['name'], r['role']
        prev = previous.get(name, {'rune_scale': 1.0, 'amplify': 1.0, 'kit_bonus': 1.0, 'amplified': None})
        sc = r['scenarios']
        kit = set()                     # the kit's sources in either scenario (run.py's)
        for s in sc.values():
            for k in ('damage', 'healing', 'absorbs', 'reductions'):
                kit |= set(s['baseline_result'].get(k) or {})
        for s in sc.values():
            s['kit'] = kit
        if role == 'tank':
            m1, m2 = sc['single']['combos'][0]['value'], sc['pack']['combos'][0]['value']
            t = min(TANK_TARGET / m1 if m1 > 0 else 1.0, TANK_PACK_MOST / m2 if m2 > 0 else 1.0)
            plan[name] = {'role': role, 'rune_scale': round(prev['rune_scale'] * t, 3), 'amplify': 1.0,
                          'kit_bonus': 1.0, 'amplified': [], 'replacements': [], 'whole_kit': False}
            continue
        kit_names, replacements = set(), set()
        for s in sc.values():
            for k in ('damage', 'healing', 'absorbs'):
                kit_names |= set(s['baseline_result'].get(k) or {})
                for c in s['combos']:
                    replacements |= {n for n in (c['result'].get(k) or {}) if base_name(n) in KIT_REPLACEMENTS}
        kit_names |= replacements
        amplified = prev['amplified']
        whole = prev.get('whole_kit', False)
        if name in NO_AMPLIFY:
            amplified = []
        elif amplified is None:
            amplified = sorted(linked_sources(links.get(norm(name), []), kit_names))
            whole = False
            if not amplified or parts(role, sc['single'], set(amplified))[2] <= 0:
                amplified = sorted(n for n in kit_names if n.lower() not in AUTOS)
                whole = True
        amplified = sorted(set(amplified) | replacements)     # a replacement is the named ability in its new form
        single, pack = parts(role, sc['single'], set(amplified)), parts(role, sc['pack'], set(amplified))
        k, g, rs = solve(single, pack, (prev['amplify'], prev.get('kit_bonus', 1.0), prev['rune_scale']), role,
                         WIDER_BOUNDS.get(name, (AMPLIFY_MOST, KIT_BONUS_MOST, RUNE_SCALE_MOST)),
                         WIDER_SHARE if name in WIDER_BOUNDS else RUNE_SHARE_TARGET)
        if previous:                    # half a step: the square root of the correction
            k, g, rs = k ** 0.5, g ** 0.5, rs ** 0.5
        # a half step from a plan made before the rule (amplify 0.7) may land under it: AMPLIFY_LEAST at least
        plan[name] = {'role': role, 'rune_scale': round(prev['rune_scale'] * rs, 3),
                      'amplify': round(max(AMPLIFY_LEAST, prev['amplify'] * k), 3),
                      'kit_bonus': round(prev.get('kit_bonus', 1.0) * g, 3),
                      'amplified': amplified, 'replacements': sorted(replacements), 'whole_kit': whole}
        if name in TANK_SUSTAIN:
            plan[name]['sustain'] = TANK_SUSTAIN[name]
        if name in PINNED:              # hand-tuned: kept through every re-solve (PINNED)
            plan[name].update(PINNED[name], pinned=True)
    Path(sys.argv[2]).write_text(json.dumps(plan, indent=1))
    print(f'{len(plan)} runes planned -> {sys.argv[2]}')


if __name__ == '__main__':
    main()
