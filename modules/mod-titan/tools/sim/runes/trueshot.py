"""Rune of Trueshot (51), hunter (Marksmanship), v2: src/runes.cpp GiveAim, LoadArrow, LooseArrow, ReleaseTrueshot,
TrueshotDamage, TrueshotLoad, TrueshotAimShot; the script spell_titan_rune_trueshot (the volley, in
Rapid Fire's place); its constants. The baseline (picks None) is the kit alone.

The Hero (level 60) with a ranged weapon: the profile with a 2.8 sec bow (its two-hander's bare damage a second,
attack power at 2.8), ranged attack power = attack power. Hunter's Mark on the target before the pull. The kit:
Rapid Fire at the pull, Serpent Sting kept up, Aimed Shot, Chimera Shot, Arcane Shot, Multi-Shot (a pack), Silencing
Shot on cooldown, Steady Shot otherwise, Auto Shot throughout.

The rune: each Steady Shot and Arcane Shot hit gives an Aim (5 at most, 20 sec); each Steady Shot takes 1 sec off
Aimed Shot's cooldown. Aimed Shot spends the Aim, 15% more for each, and loads an arrow of that strength (5 at most).
Trueshot takes Rapid Fire's place (no Rapid Fire with the rune): 20 sec cooldown, every loaded arrow at the target
(none: one at no boost), each 50% of the ranged weapon's damage plus 35% of ranged attack power times its strength
(the rune's own; ranged crit, armor applies). Exposed Target on its target (the next Arcane Shot 20% more and an arrow
more); an Aimed Shot that spends 5 Aim charges the next volley within 8 sec (30% of ranged attack power as Arcane).

Approximations: hits are expected values. The volley's arrows land together (0.2 sec apart in game). Execute: an
enemy's health falls evenly over the fight, so it is below 35% for the last 35% of it. The rotation looses Trueshot
as soon as it is ready with an arrow loaded. Single target by design: in a pack the arrows still hit one enemy
(Splintering Arrow's splinters reach 2 of the pack). Overflowing Aim: an arrow whenever Aim overflows (2 sec apart).
"""

import dataclasses

import data as D
from profiles import MELEE as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 51, 'Trueshot', 'damage', 'dixecups'
SLOTS = [
    ['Steady Hand', 'Focused Aim', 'Snap Shot', 'Rapid Reload', 'Overflowing Aim'],
    ['Perfect Shot', 'Marked Weakness', 'Arcane Arrow', 'Splintering Arrow', 'Full Quiver'],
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
TRUESHOT_COOLDOWN = 20.0
ARROW_WEAPON, ARROW_RAP, AIM_MORE = 0.5, 0.35, 0.15
AIM_MOST, ARROWS_MOST, AIM_SECONDS, STEADY_COOLDOWN_CUT = 5, 5, 20.0, 1.0
ARCANE_ARROWS, STEADY_CRIT_ARROWS, EXPOSED_ARROWS = 3, 2, 1     # no boost (Snap Shot: the held Aim's)
PAYLOAD_RAP, CHARGING_AIM = 0.3, 5
# Slot 1 (the shot).
STEADY_HAND_MORE = 0.25
FOCUSED_AIM_MOST = 8
RAPID_RELOAD_CUT = 2.0
OVERFLOW_SECONDS = 2.0
# Slot 2 (the arrows).
PERFECT_SHOT = 1.25
MARKED_WEAKNESS, WEAKNESS_SHOTS = 1.6, 2
ARCANE_ARROW_RAP = 1.1
SPLINTER_SHARE, SPLINTER_TARGETS, ARROW_CRIT = 0.3, 2, 2.0     # a critical arrow, to 2 others
FULL_QUIVER_MOST = 7
# Slot 3 (the volley).
DEADEYE_STEP = 0.05                                 # crit chance an arrow's place in the volley
EXECUTE_BELOW, EXECUTE_MORE = 0.35, 1.5
FOLLOW_UP_MORE, FOLLOW_UP_SECONDS, FOLLOW_UP_AIM = 1.35, 6.0, 2
STEADY_RECOVERY, RECOVERY_CUT, RECOVERY_SHOTS, RECOVERY_SECONDS = 0.5, 2.0, 2, 15.0


def simulate(sim, picks):
    sim.p = HUNTER
    p = sim.p
    rap = p.ranged_attack_power
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(sting_until=-1.0, rapid_until=-1.0, exposed_until=-1.0, follow_until=-1.0, follow_aim=False,
              arcane_until=-1.0, recovery=0, recovery_until=-1.0, sting_gen=0, exposed=0, aim=0, aim_until=-1.0,
              arrows=[], boost=1.0, overflow=-10.0, exposed_arrow=False)
    weapon = (p.ranged[0] + p.ranged[1]) / 2.0
    aim_most = FOCUSED_AIM_MOST if pick(0, 'Focused Aim') else AIM_MOST
    arrows_most = FULL_QUIVER_MOST if pick(1, 'Full Quiver') else ARROWS_MOST

    def auto_shot(sim):
        sim.hit('Auto Shot', weapon, 'physical', 'ranged')
        speed = 1.4 if st['rapid_until'] > sim.t else 1.0
        sim.at(p.ranged[2] / speed, auto_shot)
    sim.at(0.0, auto_shot)

    def held(sim):
        return st['aim'] if st['aim_until'] > sim.t else 0

    def aim(sim, n=1):
        if not rune:
            return
        if held(sim) + n > aim_most and pick(0, 'Overflowing Aim') and sim.t - st['overflow'] >= OVERFLOW_SECONDS:
            st['overflow'] = sim.t
            load(1.0)
        st['aim'] = min(aim_most, held(sim) + n)
        st['aim_until'] = sim.t + AIM_SECONDS

    def load(boost):
        if len(st['arrows']) < arrows_most:
            st['arrows'].append(boost)
        elif min(st['arrows']) < boost:
            st['arrows'][st['arrows'].index(min(st['arrows']))] = boost

    def quick_arrows(sim, n):
        boost = 1.0
        if pick(0, 'Snap Shot'):
            boost += (STEADY_HAND_MORE if pick(0, 'Steady Hand') else AIM_MORE) * held(sim)
        for _ in range(n):
            load(boost)

    sting_tick = D.effect(SERPENT, 0) + SERPENT_TICK_RAP * rap

    def serpent(sim):
        st['sting_until'] = sim.t + D.duration(SERPENT)
        st['sting_gen'] += 1
        gen = st['sting_gen']
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: st['sting_gen'] == gen and s.hit('Serpent Sting', sting_tick, 'nature', 'dot'))

    def spent_on(name, damage):
        if rune and name == 'Arcane Shot' and st['exposed_until'] > sim.t and st['exposed'] > 0:
            st['exposed'] -= 1
            st['exposed_arrow'] = True
            damage *= MARKED_WEAKNESS if pick(1, 'Marked Weakness') else EXPOSED_MORE
        if name == 'Arcane Shot' and st['follow_until'] > 0:
            if st['follow_until'] > sim.t:
                damage *= FOLLOW_UP_MORE
                st['follow_aim'] = True
            st['follow_until'] = -1.0
        return damage

    def arcane(sim):
        sim.hit('Arcane Shot', spent_on('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap),
                'arcane', 'ranged')
        if rune:
            quick_arrows(sim, ARCANE_ARROWS + (EXPOSED_ARROWS if st['exposed_arrow'] else 0))
            st['exposed_arrow'] = False
            aim(sim, 1 + (FOLLOW_UP_AIM if st['follow_aim'] else 0))
            st['follow_aim'] = False

    def chimera(sim):
        sim.hit('Chimera Shot', weapon * D.effect(CHIMERA, 2) / 100.0, 'nature', 'ranged')
        if st['sting_until'] > sim.t:
            sim.hit('Chimera Shot (sting)', sting_tick * 5 * CHIMERA_STING, 'nature', 'ranged')
            serpent(sim)

    def multi(sim):
        sim.hit('Multi-Shot', weapon + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
                targets=3)

    def silencing(sim):
        sim.hit('Silencing Shot', weapon * D.effect(SILENCING, 0) / 100.0, 'physical', 'ranged')

    def steady(sim):
        sim.hit('Steady Shot', weapon + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')
        if rune:
            # Expected values: a crit's 2 arrows as whole arrows once the crit chance adds up to one.
            st['crit_owed'] = st.get('crit_owed', 0.0) + p.melee_crit
            if st['crit_owed'] >= 1.0:
                st['crit_owed'] -= 1.0
                quick_arrows(sim, STEADY_CRIT_ARROWS)
            aim(sim)
            cut = RAPID_RELOAD_CUT if pick(0, 'Rapid Reload') else STEADY_COOLDOWN_CUT
            if st.get('boosted'):
                cut = max(cut, RECOVERY_CUT)
                st['boosted'] = 0
            sim.reduce_cooldown('Aimed Shot', cut)

    def aimed(sim):
        boost = 1.0
        if rune:
            boost += (STEADY_HAND_MORE if pick(0, 'Steady Hand') else AIM_MORE) * held(sim)
            if held(sim) >= CHARGING_AIM:
                st['arcane_until'] = sim.t + CHARGE_SECONDS     # the next volley charged
            st['aim'], st['aim_until'] = 0, -1.0
        sim.hit('Aimed Shot', (weapon + D.effect(AIMED, 0)) * boost, 'physical', 'ranged')
        if rune:
            load(boost)

    def trueshot(sim):
        arrows = st['arrows'] or [1.0]
        st['arrows'] = []
        for i, boost in enumerate(arrows):
            amount = (weapon * ARROW_WEAPON + rap * ARROW_RAP) * boost
            if pick(1, 'Perfect Shot'):
                amount *= PERFECT_SHOT
            if pick(2, 'Executioner') and sim.t >= sim.duration * (1.0 - EXECUTE_BELOW):
                amount *= EXECUTE_MORE
            crit = p.melee_crit + (DEADEYE_STEP * i if pick(2, 'Deadeye') else 0.0)
            sim.hit('Trueshot', amount, 'physical', 'ranged', rune=True, crit=min(1.0, crit))
            if pick(1, 'Splintering Arrow') and sim.target.count > 1:
                sim.hit('Splintering Arrow', amount * ARROW_CRIT * SPLINTER_SHARE * min(1.0, crit), 'physical',
                        'dot', targets=min(sim.target.count - 1, SPLINTER_TARGETS), rune=True)
        st['exposed_until'] = sim.t + EXPOSED_SECONDS
        st['exposed'] = WEAKNESS_SHOTS if pick(1, 'Marked Weakness') else 1
        if st['arcane_until'] > sim.t:
            payload = rap * (ARCANE_ARROW_RAP if pick(1, 'Arcane Arrow') else PAYLOAD_RAP)
            sim.hit('Charged Payload', payload, 'arcane', 'spell', rune=True)
        st['arcane_until'] = -1.0
        if pick(2, 'Quick Recovery'):
            sim.cooldowns['Aimed Shot'] = sim.t
        if pick(2, 'Follow-Up Shot'):
            st['follow_until'] = sim.t + FOLLOW_UP_SECONDS
        if pick(2, 'Steady Recovery'):
            st['recovery'], st['recovery_until'] = RECOVERY_SHOTS, sim.t + RECOVERY_SECONDS

    def rotation(sim):
        t = sim.t
        if not rune and t < 1e-6 and sim.ready('Rapid Fire'):
            st['rapid_until'] = t + D.duration(RAPID_FIRE)
            return lambda: sim.use('Rapid Fire', cooldown=D.cooldown(RAPID_FIRE), gcd=0)
        if st['sting_until'] <= t:
            return lambda: sim.use('Serpent Sting', serpent)
        if rune and sim.ready('Trueshot') and st['arrows']:
            return lambda: sim.use('Trueshot', trueshot, cooldown=TRUESHOT_COOLDOWN)
        if sim.ready('Aimed Shot'):
            return lambda: sim.use('Aimed Shot', aimed, cooldown=D.cooldown(AIMED))
        if sim.ready('Silencing Shot'):
            return lambda: sim.use('Silencing Shot', silencing, cooldown=D.cooldown(SILENCING), gcd=0)
        if sim.ready('Chimera Shot'):
            return lambda: sim.use('Chimera Shot', chimera, cooldown=D.cooldown(CHIMERA))
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane, cooldown=D.cooldown(ARCANE))
        if sim.ready('Multi-Shot') and sim.target.count > 1:
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        cast = D.cast_time(STEADY)
        if st['recovery'] > 0 and st['recovery_until'] > t:
            st['recovery'] -= 1
            cast *= STEADY_RECOVERY
            st['boosted'] = 1
        return lambda: sim.use('Steady Shot', steady, cast=cast, hasted_cast=False)

    sim.run(rotation)
