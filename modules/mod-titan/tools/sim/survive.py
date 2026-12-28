#!/usr/bin/env python3
"""A level 60 Hero's survivability: what a tank takes against a dungeon boss and a pack, beside a damage dealer in
the same spot (2026-12-28, the owner: tanks "virtually unkillable"). Expected values a second, no dice.

A creature's blow, in the server's order:
- one roll on the attack table (Unit::RollMeleeOutcomeAgainst): miss, dodge, parry, block, crit, hit. Each is 0.04%
  a point of the attacker's weapon skill over the Hero's Defense the other way (a boss 2 levels over: 10 points).
  Passive dodge, parry and block are held to PASSIVE_CAP each (StatSystem.cpp PASSIVE_AVOIDANCE_CAP), their
  passive sum to PASSIVE_SUM; what a cast gives (Holy Shield, Shield Block) goes on top, past it;
- armor (Unit::CalcArmorReducedDamage, at most ARMOR_MOST: titan_tank_mitigation), then a block takes the block
  value off what is left;
- every "% less damage taken" multiplied, counted in full to DR_FULL and past it at DR_PAST (titan_tank_mitigation);
- the rune's own reduction (its simulation's: script reductions, not auras), then its heals and absorbs (its
  simulation's, as health a second).
Spells (each enemy's MAGIC share) skip the table, armor and block.

A Hero rolls 26 talents by 60 (a talent every other level from 8); about 40% of them (LINKED_PCT) come from the pool
"for everyone suiting the role", which for a Tank holds every class's dodge, parry, block, armor, stamina and
"% less damage taken" talents (wildcard.cpp StatTalentRoles): 57 of its about 110 talents. A Tank Hero ends with
about 5 of them (TYPICAL), a lucky one with twice that (STACKED); the stance or presence they know, the Tank role.

Usage: python3 survive.py [results.json]   (a controlled run's: each tank rune's reduction and heals)
Environment: TITAN_PASSIVE_CAP, TITAN_PASSIVE_SUM, TITAN_ARMOR_MOST, TITAN_DR_FULL, TITAN_DR_PAST, TITAN_TALENT_DR
(the defensive talents' strength), TITAN_STACKED_ARMOR and TITAN_STACKED_STAMINA, to try the levers. The defaults
are the rules since 2026-12-28 (before: TITAN_PASSIVE_CAP=25 TITAN_DR_FULL=0.2 TITAN_DR_PAST=0.5
TITAN_STACKED_ARMOR=0.4 TITAN_STACKED_STAMINA=0.4).
"""

import json
import os
import sys
from dataclasses import dataclass, field, replace

PASSIVE_CAP = float(os.environ.get('TITAN_PASSIVE_CAP', 15.0))   # each of dodge, parry, block
PASSIVE_SUM = float(os.environ.get('TITAN_PASSIVE_SUM', 75.0))   # the three together
ARMOR_MOST = float(os.environ.get('TITAN_ARMOR_MOST', 0.65))
DR_FULL = float(os.environ.get('TITAN_DR_FULL', 0.15))
DR_PAST = float(os.environ.get('TITAN_DR_PAST', 1.0 / 3.0))
TALENT = float(os.environ.get('TITAN_TALENT_DR', 1.0))           # the defensive talents' strength
ROLE_TAKEN = float(os.environ.get('TITAN_ROLE_TAKEN', 0.05))
ROLE_ARMOR = float(os.environ.get('TITAN_ROLE_ARMOR', 0.05))


@dataclass
class Hero:
    name: str
    health: float
    armor: float
    defense: float = 0.0        # Defense skill over the cap (gear's rating)
    dodge: float = 5.0          # passive chances (%), before the caps
    parry: float = 5.0
    block: float = 0.0          # 0: no shield
    miss: float = 0.0           # talents' "chance to be hit" (Frigid Dreadplate, Arctic Winds)
    active_block: float = 0.0   # what casts add, averaged by uptime (Holy Shield's 30%, Shield Block's 100%)
    block_value: float = 0.0
    taken: list = field(default_factory=list)   # "% less damage taken" (fractions, averaged by uptime)


@dataclass
class Enemy:
    name: str
    count: int
    swing: float                # each one's blow, before anything (README: dungeon scaling at the cap)
    speed: float
    level_over: int
    magic: float                # the share of its damage from spells


BOSS = Enemy('boss', 1, 4000.0, 2.0, 2, 0.15)
PACK = Enemy('pack of 4', 4, 1500.0, 2.0, 0, 0.10)
ENEMIES = (BOSS, PACK)


def armor_reduction(armor, level):
    return min(ARMOR_MOST, armor / (armor + 467.5 * level - 22167.5))


def counted(taken):
    """What titan_tank_mitigation counts of the multiplied reductions."""
    kept = 1.0
    for t in taken:
        kept *= 1.0 - t
    red = 1.0 - kept
    return red if red <= DR_FULL else DR_FULL + (red - DR_FULL) * DR_PAST


def table(h, e):
    skill = 10.0 * e.level_over * 0.04
    d = h.defense * 0.04
    passive = [min(h.dodge + d, PASSIVE_CAP), min(h.parry + d, PASSIVE_CAP),
               min(h.block + d, PASSIVE_CAP) if h.block else 0.0]
    total = sum(passive)
    if total > PASSIVE_SUM:
        passive = [p * PASSIVE_SUM / total for p in passive]
    dodge, parry, block = passive
    if h.block:
        block += h.active_block
    chances = [('miss', 5.0 + d + h.miss - skill), ('dodge', dodge - skill), ('parry', parry - skill),
               ('block', block - skill), ('crit', 5.0 + skill - d)]
    left, out = 100.0, {}
    for name, chance in chances:
        out[name] = min(max(0.0, chance), left)
        left -= out[name]
    out['hit'] = left
    return out


def taken_per_sec(h, e, rune_red=0.0):
    t = table(h, e)
    after_armor = e.swing * (1.0 - armor_reduction(h.armor, 60 + e.level_over))
    per_swing = (t['hit'] * after_armor + t['crit'] * 2.0 * after_armor
                 + t['block'] * max(0.0, after_armor - h.block_value)) / 100.0
    kept = (1.0 - counted(h.taken)) * (1.0 - rune_red)
    physical = e.count * per_swing / e.speed * (1.0 - e.magic)
    spells = e.count * e.swing / e.speed * e.magic
    return (physical + spells) * kept, t


def uptime(pct, dur, cd):
    return pct * dur / cd


# The kit's cooldowns (3.3.5) at their uptime: Shield Wall 60% 12 sec / 5 min, Divine Protection 50% 12 sec / 3 min,
# Barkskin 20% 12 sec / 1 min, Icebound Fortitude 30% 12 sec / 2 min, Bone Shield 20% (3 charges: about 15% of the
# time), Ardent Defender 20% under 35% health (about a third of a long fight).
STANCE = 0.10               # Defensive Stance (Frost Presence 8%, Bear Form's armor instead)
TYPICAL_CDS = [uptime(0.5, 12, 180), uptime(0.2, 12, 60)]
STACKED_CDS = [uptime(0.6, 12, 300), uptime(0.5, 12, 180), uptime(0.2, 12, 60), uptime(0.3, 12, 120), 0.2 * 0.15,
               0.2 / 3]

# Level 60 normal dungeon gear (item level 95): plate 9.53 armor an item level a chest's, 5.75 chests a set
# (scaled_gear.py SLOT_ARMOR), the shield 21.24: 5,210 + 2,020. Champion and Bear gear carry 1.4 times the stamina
# (TANK_STAMINA) and Champion Defense rating (about 90 skill over the cap). Health 1,400 + 10 a Stamina past 20.
GEAR_ARMOR, SHIELD_ARMOR = 5210.0, 2020.0


def tank(name, armor_t, dodge_t, parry_t, block_t, stamina_t, taken_t, cds, holy_shield=True, shield_block=False,
         health=9000.0, defense=90.0, miss=0.0):
    armor = (GEAR_ARMOR + SHIELD_ARMOR) * (1.0 + TALENT * armor_t + ROLE_ARMOR)
    active = (30.0 if holy_shield else 0.0) + (100.0 * 10 / 40 if shield_block else 0.0)
    return Hero(name, health * (1.0 + TALENT * stamina_t), armor, defense, 5.0 + 2.0 + TALENT * dodge_t,
                5.0 + TALENT * parry_t, 5.0 + TALENT * block_t, TALENT * miss, active, 250.0,
                [ROLE_TAKEN, STANCE] + [TALENT * t for t in taken_t] + cds)


TYPICAL = tank('typical tank', 0.10, 5.0, 5.0, 0.0, 0.10, [0.06], TYPICAL_CDS)
# Stacked: before 2026-12-28 Toughness three times and Thick Hide (+40% armor), Toughness's Stamina beside them
# (+40%); one talent of a name since (wildcard.cpp DefensiveTalent): Toughness and Thick Hide (+20%), +30% Stamina.
STACKED = tank('stacked tank', float(os.environ.get('TITAN_STACKED_ARMOR', 0.20)), 19.0, 16.0, 5.0,
               float(os.environ.get('TITAN_STACKED_STAMINA', 0.30)), [0.12, 0.06, 0.06, 0.06], STACKED_CDS,
               shield_block=True, miss=3.0)
SCREENSHOT = replace(TYPICAL, name="screenshot (5,670 armor)", armor=5670.0, defense=40.0, dodge=16.46 - 1.6)
DPS = Hero('damage dealer', 6700.0, GEAR_ARMOR, dodge=7.0, parry=5.0)
TANKS = (SCREENSHOT, TYPICAL, STACKED)


def run(rune_red=0.0, sustain=0.0, tanks=TANKS):
    """One row an enemy and tank: (enemy, tank, DPS taken, tank taken, sustain, table)."""
    rows = []
    for e in ENEMIES:
        dps, _ = taken_per_sec(DPS, e)
        for t in tanks:
            got, tb = taken_per_sec(t, e, rune_red)
            rows.append((e, t, dps, got, min(got, sustain), tb))
    return rows


def show(rows, label):
    for e, t, dps, got, sus, tb in rows:
        net = got - sus
        die = t.health / net if net > 1 else float('inf')
        print(f"  {label[:20]:20} {e.name:9} {t.name[:24]:24} DPS {dps:5.0f}/s ({DPS.health / dps:4.1f}s) | tank "
              f"{got:5.0f}/s = {100 * got / dps:3.0f}%  sustain {sus:4.0f} = {100 * sus / got if got else 0:3.0f}%  "
              f"net {net:5.0f}/s, dies in {die:6.1f}s  [miss {tb['miss']:.0f} dodge {tb['dodge']:.0f} parry "
              f"{tb['parry']:.0f} block {tb['block']:.0f} crit {tb['crit']:.0f} hit {tb['hit']:.0f}]")


def ablate(h0):
    """What each contributor is worth: the tank against the boss and pack, without it."""
    base = {e.name: taken_per_sec(h0, e)[0] for e in ENEMIES}
    cases = {
        'Holy Shield (block on top)': replace(h0, active_block=0.0),
        'talent dodge/parry/miss': replace(h0, dodge=7.0, parry=5.0, block=5.0, miss=0.0),
        'gear Defense': replace(h0, defense=0.0),
        'all avoidance': replace(h0, dodge=0.0, parry=0.0, block=0.0, defense=0.0, active_block=0.0, miss=0.0),
        'armor talents + role armor': replace(h0, armor=(GEAR_ARMOR + SHIELD_ARMOR)),
        'stance, role, talent DR': replace(h0, taken=h0.taken[-len(TYPICAL_CDS):] if h0 is TYPICAL else []),
    }
    print(f'  {h0.name}: without ...        boss       pack   (damage taken, times the tank\'s)')
    for name, h in cases.items():
        print(f"    {name:28} " + '  '.join(f"{taken_per_sec(h, e)[0] / base[e.name]:6.2f}x" for e in ENEMIES))


def main():
    show(run(), 'no rune')
    ablate(TYPICAL)
    ablate(STACKED)
    if len(sys.argv) > 1:
        for r in json.load(open(sys.argv[1])):
            if r['role'] != 'tank':
                continue
            for sc, e in (('single', BOSS), ('pack', PACK)):
                res = r['scenarios'][sc]['combos'][0]['result']
                # a rune's heals and shields (not a "Mana (...)" line: its mana's worth, a score, no health)
                sustain = sum(v for k, v in {**res['healing'], **res['absorbs']}.items() if not k.startswith('Mana ('))
                rows = [x for x in run(res['reduction'], sustain, (TYPICAL,)) if x[0] is e]
                show(rows, r['name'])


if __name__ == '__main__':
    main()
