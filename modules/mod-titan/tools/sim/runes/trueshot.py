"""Rune of Trueshot (51), hunter (Marksmanship): src/runes.cpp ReleaseTrueshot, TrueshotDamage, TrueshotLanded,
TrueshotCharge, TrueshotAimShot, GiveAim; scripts spell_titan_rune_trueshot (the windups) and
spell_titan_rune_trueshot_shot (the shot's landing); its constants (Trueshot's tuning). The baseline (picks None) is
the kit alone.

The Hero (level 60) with a ranged weapon: the profile with a 2.8 sec bow (its two-hander's bare damage a second,
attack power at 2.8), ranged attack power = attack power. Hunter's Mark on the target before the pull, Rapid Fire at
the pull. The kit: Serpent Sting kept up, Aimed Shot, Chimera Shot, Arcane Shot, Multi-Shot, Silencing Shot on
cooldown, Steady Shot otherwise, Auto Shot throughout.

Aimed Shot becomes Trueshot, a 1.5 sec (hasted) standing windup on Aimed Shot's 10 sec cooldown and
cost, releasing the rune's own shot (rune power x2; ranged crit, armor applies): 100% of the ranged weapon's damage
plus 70% of ranged attack power, plus 25% of ranged attack power for each Aim it spends. Aim: each Steady Shot and
Arcane Shot hit gives one (up to 5, 20 sec); each Steady Shot also takes 1 sec off Trueshot's cooldown. Trueshot
pierces up to 4 enemies behind its target for 20% of its hit (the shot before armor, crit in it; the pierced
enemy's armor reduces it). Exposed Target, the Multi-Shot
and Silencing Shot charges as today.

Approximations: hits are expected values. Pack: 5 enemies close together: the pierce's line finds 2 of the 4 others,
3 on the wide line (after Multi-Shot, or Wide Trajectory); Marked Ricochet's bounces find 2. Execute: an enemy's
health falls evenly over the fight, so it is below 35% for the last 35% of it. The rotation casts Trueshot as soon as
it is ready (Silencing Shot and Multi-Shot just before it when ready), whatever Aim it holds.
"""

import dataclasses

import data as D
from profiles import MELEE as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 51, 'Trueshot', 'damage', 'dixecups'
SLOTS = [
    ['Piercing Shot', 'Wide Trajectory', 'Marked Ricochet', 'Scattered Aim', 'Arcane Calibration'],
    ['Perfect Shot', 'Marked Weakness', 'Arcane Arrow', 'Venom Arrow', 'Steady Aim'],
    ['Deadeye', 'Executioner', 'Follow-Up Shot', 'Steady Recovery', 'Quick Recovery'],
]

_AP_PART = DIXECUPS.attack_power / 14.0
HUNTER = dataclasses.replace(DIXECUPS, name=DIXECUPS.name + ' (bow)', ranged_attack_power=DIXECUPS.attack_power,
                             ranged=tuple([(v - _AP_PART * DIXECUPS.weapon[2]) * 2.8 / DIXECUPS.weapon[2]
                                           + _AP_PART * 2.8 for v in DIXECUPS.weapon[:2]] + [2.8]))

# The kit (unchanged from today's module).
EXPOSED_MORE, EXPOSED_SECONDS, CHARGE_SECONDS = 1.2, 6.0, 8.0
AIMED, ARCANE, STEADY, MULTI, SERPENT = (D.rank_at(19434), D.rank_at(3044), D.rank_at(56641), D.rank_at(2643),
                                         D.rank_at(1978))
CHIMERA, SILENCING, RAPID_FIRE = D.rank_at(53209), D.rank_at(34490), D.rank_at(3045)
SERPENT_TICK_RAP = D.coefficient(SERPENT, 'ap_dot')
CHIMERA_STING = 0.4

# The redesign's numbers.
TRUESHOT_CAST, STEADY_AIM_CAST = 1.5, 2.5          # hasted
TRUESHOT_COOLDOWN = 10.0                           # Aimed Shot's
SHOT_WEAPON, SHOT_RAP, AIM_RAP = 1.0, 0.7, 0.25
AIM_MOST, AIM_SECONDS, STEADY_COOLDOWN_CUT = 5, 20.0, 1.0
PIERCE_SHARE, PIERCES, MULTI_PIERCE_MORE = 0.2, 1000, 1.2
PAYLOAD_RAP = 0.3
PIERCED, PIERCED_WIDE = 2, 3                        # of the 4 others (approximation)
# Slot 1 (the pierce).
PIERCING_SHARE = 0.4
WIDE_PIERCES, WIDE_MORE = 1000, 1.5                                  # Wide Trajectory: the wide line always, up to 6
RICOCHET_SHARE, RICOCHETS = 0.3, 1000
SCATTER_AIM_EACH, SCATTER_AIM_MOST, SCATTER_HOLD = 2, 4, 7    # Scattered Aim: 2 Aim an enemy past the first, 4 most
CALIBRATION_SHARE = 2.5                             # the payload on every pierced enemy: 75% of ranged attack power
# Slot 2 (the mark).
PERFECT_SHOT = 1.25
MARKED_WEAKNESS, WEAKNESS_SHOTS = 1.6, 2            # Exposed Target: 2 shots 60% more instead of one 20%
ARCANE_ARROW_RAP = 1.1                              # the payload
VENOM_ARROW_RAP = 0.4                               # Serpent Sting target: Nature
STEADY_AIM_AIM_RAP = 0.45                           # an Aim 45% instead of 25%; 2.5 sec windup
# Slot 3 (the finish).
DEADEYE_CRIT_PER_AIM = 0.06                         # 6% crit chance a spent Aim
EXECUTE_BELOW, EXECUTE_MORE = 0.35, 1.5
FOLLOW_UP_MORE, FOLLOW_UP_SECONDS, FOLLOW_UP_AIM = 1.35, 6.0, 2
STEADY_RECOVERY, RECOVERY_CUT = 0.5, 2.0                           # the next 2 Steady Shots cast 50% faster
QUICK_RECOVERY_AIM = 2                              # Arcane Shot's cooldown reset; its Aim (normal) too


def simulate(sim, picks):
    sim.p = HUNTER
    p = sim.p
    rap = p.ranged_attack_power
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(sting_until=-1.0, rapid_until=-1.0, exposed_until=-1.0, follow_until=-1.0, multi_until=-1.0,
              arcane_until=-1.0, recovery=0, sting_gen=0, exposed=0, aim=0, aim_until=-1.0)
    others = sim.target.count - 1
    weapon = (p.ranged[0] + p.ranged[1]) / 2.0

    def auto_shot(sim):
        sim.hit('Auto Shot', weapon, 'physical', 'ranged')
        speed = 1.4 if st['rapid_until'] > sim.t else 1.0
        sim.at(p.ranged[2] / speed, auto_shot)
    sim.at(0.0, auto_shot)

    def aim(sim, n=1):
        if not rune:
            return
        held = st['aim'] if st['aim_until'] > sim.t else 0
        st['aim'] = min(SCATTER_HOLD if pick(0, 'Scattered Aim') else AIM_MOST, held + n)
        st['aim_until'] = sim.t + AIM_SECONDS

    sting_tick = D.effect(SERPENT, 0) + SERPENT_TICK_RAP * rap

    def serpent(sim):
        st['sting_until'] = sim.t + D.duration(SERPENT)
        st['sting_gen'] += 1
        gen = st['sting_gen']
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: st['sting_gen'] == gen and s.hit('Serpent Sting', sting_tick, 'nature', 'dot'))

    def spent_on(name, damage):
        if st['exposed_until'] > sim.t and st['exposed'] > 0:
            st['exposed'] -= 1
            damage *= MARKED_WEAKNESS if pick(1, 'Marked Weakness') else EXPOSED_MORE
        if name == 'Arcane Shot' and st['follow_until'] > 0:
            if st['follow_until'] > sim.t:
                damage *= FOLLOW_UP_MORE
                aim(sim, FOLLOW_UP_AIM)
            st['follow_until'] = -1.0
        return damage

    def arcane(sim):
        sim.hit('Arcane Shot', spent_on('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap),
                'arcane', 'ranged')
        aim(sim, QUICK_RECOVERY_AIM if pick(2, 'Quick Recovery') else 1)

    def chimera(sim):
        sim.hit('Chimera Shot', spent_on('Chimera Shot', weapon * D.effect(CHIMERA, 2) / 100.0), 'nature', 'ranged')
        if st['sting_until'] > sim.t:
            sim.hit('Chimera Shot (sting)', sting_tick * 5 * CHIMERA_STING, 'nature', 'ranged')
            serpent(sim)

    def multi(sim):
        sim.hit('Multi-Shot', weapon + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
                targets=3)
        if rune:
            st['multi_until'] = sim.t + CHARGE_SECONDS
            if pick(0, 'Scattered Aim'):
                aim(sim, min(SCATTER_AIM_MOST, SCATTER_AIM_EACH * (min(3, sim.target.count) - 1)))

    def silencing(sim):
        sim.hit('Silencing Shot', weapon * D.effect(SILENCING, 0) / 100.0, 'physical', 'ranged')
        if rune:
            st['arcane_until'] = sim.t + CHARGE_SECONDS

    def steady(sim):
        sim.hit('Steady Shot', weapon + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')
        if rune:
            aim(sim)
            boosted = st.get('boosted', 0) > 0
            st['boosted'] = max(0, st.get('boosted', 0) - 1)
            sim.reduce_cooldown('Aimed Shot', RECOVERY_CUT if boosted else STEADY_COOLDOWN_CUT)

    def aimed(sim):
        sim.hit('Aimed Shot', weapon + D.effect(AIMED, 0), 'physical', 'ranged')

    def trueshot(sim):
        spent = st['aim'] if st['aim_until'] > sim.t else 0
        st['aim'], st['aim_until'] = 0, -1.0
        per_aim = STEADY_AIM_AIM_RAP if pick(1, 'Steady Aim') else AIM_RAP
        amount = weapon * SHOT_WEAPON + rap * (SHOT_RAP + per_aim * spent)
        if pick(1, 'Perfect Shot'):
            amount *= PERFECT_SHOT
        if pick(2, 'Executioner') and sim.t >= sim.duration * (1.0 - EXECUTE_BELOW):
            amount *= EXECUTE_MORE
        crit = p.melee_crit + (DEADEYE_CRIT_PER_AIM * spent if pick(2, 'Deadeye') else 0.0)
        dealt = sim.hit('Trueshot', amount, 'physical', 'ranged', rune=True, crit=min(1.0, crit))
        multi_on = st['multi_until'] > sim.t
        st['multi_until'] = -1.0
        arcane_on = st['arcane_until'] > sim.t
        st['arcane_until'] = -1.0
        share = PIERCING_SHARE if pick(0, 'Piercing Shot') else PIERCE_SHARE
        if multi_on:
            share *= MULTI_PIERCE_MORE
        if pick(0, 'Wide Trajectory'):
            share *= WIDE_MORE
        wide = multi_on or pick(0, 'Wide Trajectory')
        most = WIDE_PIERCES if pick(0, 'Wide Trajectory') else PIERCES
        pierced = min(most, others, PIERCED_WIDE if wide else PIERCED)
        hit = dealt / sim.armor_factor() / 2.0          # the shot as dealt (rune power in it), armor taken out
        if pierced:
            sim.hit('Trueshot pierce', hit * share, 'physical', 'spell', targets=pierced, rune=True, crit=0.0)
        st['exposed_until'] = sim.t + EXPOSED_SECONDS
        st['exposed'] = WEAKNESS_SHOTS if pick(1, 'Marked Weakness') else 1
        if pick(0, 'Marked Ricochet') and others:
            sim.hit('Trueshot ricochet', hit * RICOCHET_SHARE, 'physical', 'spell', targets=min(RICOCHETS, others),
                    rune=True, crit=0.0)
        if arcane_on:
            payload = rap * (ARCANE_ARROW_RAP if pick(1, 'Arcane Arrow') else PAYLOAD_RAP)
            sim.hit('Silenced Payload', payload, 'arcane', 'spell', rune=True)
            if pick(0, 'Arcane Calibration') and pierced:
                sim.hit('Silenced Payload', rap * PAYLOAD_RAP * CALIBRATION_SHARE, 'arcane', 'spell', targets=pierced,
                        rune=True)
        if pick(1, 'Venom Arrow') and st['sting_until'] > sim.t:
            sim.hit('Venom Arrow', rap * VENOM_ARROW_RAP, 'nature', 'spell', rune=True)
        if pick(2, 'Quick Recovery'):
            sim.cooldowns['Arcane Shot'] = sim.t
        if pick(2, 'Follow-Up Shot'):
            st['follow_until'] = sim.t + FOLLOW_UP_SECONDS
        if pick(2, 'Steady Recovery'):
            st['recovery'] = 2

    def rotation(sim):
        t = sim.t
        if t < 1e-6 and sim.ready('Rapid Fire'):
            st['rapid_until'] = t + D.duration(RAPID_FIRE)
            return lambda: sim.use('Rapid Fire', cooldown=D.cooldown(RAPID_FIRE), gcd=0)
        if st['sting_until'] <= t:
            return lambda: sim.use('Serpent Sting', serpent)
        if sim.ready('Aimed Shot'):
            if rune:
                if sim.ready('Silencing Shot'):
                    return lambda: sim.use('Silencing Shot', silencing, cooldown=D.cooldown(SILENCING), gcd=0)
                if sim.ready('Multi-Shot') and sim.target.count > 1:
                    return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
                cast = STEADY_AIM_CAST if pick(1, 'Steady Aim') else TRUESHOT_CAST
                return lambda: (sim.use('Trueshot', trueshot, cast=cast),
                                sim.start_cooldown('Aimed Shot', TRUESHOT_COOLDOWN))
            return lambda: sim.use('Aimed Shot', aimed, cooldown=D.cooldown(AIMED))
        if not rune and sim.ready('Silencing Shot'):
            return lambda: sim.use('Silencing Shot', silencing, cooldown=D.cooldown(SILENCING), gcd=0)
        if sim.ready('Chimera Shot'):
            return lambda: sim.use('Chimera Shot', chimera, cooldown=D.cooldown(CHIMERA))
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane, cooldown=D.cooldown(ARCANE))
        if sim.ready('Multi-Shot') and (not rune or sim.cooldown_left('Aimed Shot') > CHARGE_SECONDS
                                        or sim.target.count == 1):
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        cast = D.cast_time(STEADY)
        if st['recovery'] > 0:
            st['recovery'] -= 1
            cast *= STEADY_RECOVERY
            st['boosted'] = 1
        return lambda: sim.use('Steady Shot', steady, cast=cast, hasted_cast=False)

    sim.run(rotation)
