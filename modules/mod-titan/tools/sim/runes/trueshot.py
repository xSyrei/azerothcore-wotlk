"""Rune of Trueshot (51), hunter (Marksmanship): src/runes.cpp ReleaseTrueshot (5889), TrueshotDamage (5899, in the
hit's OnHit: before armor and crit, runes.cpp:13590), TrueshotLanded (5937, in AfterHit: the hit as dealt,
runes.cpp:13456), TrueshotCharge (6016), TeachTrueshot (6026), spell_titan_rune_trueshot (12431); constants
runes.cpp:1215-1235.

The Hero (level 60) with a ranged weapon: a local copy of Dixecups with a 2.8 sec bow (the two-hander's bare damage a
second; 375.9-513.3 with attack power), ranged attack power = attack power (1028); no ammo, no pet (the pet adds the
same to both runs; Mending Aim only heals it). Hunter's Mark on the target before the pull (both runs; its 110
ranged attack power not modelled), Rapid Fire at the pull (40% faster Auto Shots for 15 sec).
Baseline: Serpent Sting kept up, Aimed Shot (instant, 10 sec), Chimera Shot (the Ranged capstone; refreshes the
sting and deals 40% of it), Arcane Shot, Multi-Shot on cooldown, Silencing Shot on cooldown (off the global
cooldown), Steady Shot otherwise, Auto Shot throughout. With the rune: Aimed Shot is Trueshot (a 2 sec cast, Steady
Aim's 2.5; the same cooldown), cast with Multi-Shot and Silencing Shot just before it (their charges); Concussive Shot
just before it when Concussive Pierce is picked; the rest as the baseline.

Approximations: hits are expected values. Auto Shot keeps its timer through casts. Pack: 5 enemies close together
behind the target: the pierce (1.5 yard half-width) finds 2 of the 4 others, 3 after Multi-Shot (3.0 yards);
Marked Ricochet finds one. The pierce and the ricochet take a share of the Aimed Shot as dealt (after armor) and
ignore armor (93379, Physical: hero_resources.cpp:360, MITIGATED_SHARES); Physical rune spells cannot crit (a
player's spell crit for the Physical school is 0: Player::UpdateSpellCritChance). Mana not modelled.
Options that do nothing here: Wide Trajectory (its 2 more pierces past the 4 most are never reached by 4 others),
Hunter's Mobility (speed), Mending Aim (heals the pet).
"""

import dataclasses

import data as D
from profiles import MELEE as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 51, 'Trueshot', 'damage', 'dixecups'
SLOTS = [
    ['Perfect Shot', 'Piercing Shot', 'Steady Aim', 'Venom Arrow', 'Concussive Pierce'],
    ['Marked Weakness', 'Wide Trajectory', 'Arcane Arrow', 'Arcane Calibration', 'Marked Ricochet'],
    ['Quick Recovery', "Hunter's Mobility", 'Follow-Up Shot', 'Steady Recovery', 'Mending Aim'],
]

_AP_PART = DIXECUPS.attack_power / 14.0
HUNTER = dataclasses.replace(DIXECUPS, name='Dixecups (bow)', ranged_attack_power=DIXECUPS.attack_power,
                             ranged=tuple([(v - _AP_PART * DIXECUPS.weapon[2]) * 2.8 / DIXECUPS.weapon[2]
                                           + _AP_PART * 2.8 for v in DIXECUPS.weapon[:2]] + [2.8]))

# runes.cpp:1215-1235
TRUESHOT_MORE, PIERCE_SHARE, MULTI_PIERCE_MORE, EXPOSED_MORE = 1.45, 0.4, 1.2, 1.2
ARCANE_PAYLOAD_POWER, TRUESHOT_PIERCES, EXPOSED_SECONDS, CHARGE_SECONDS = 0.3, 4, 6.0, 8.0
PERFECT_SHOT, PIERCING_SHARE, STEADY_AIM_MORE, STEADY_AIM_PIERCE = 1.3, 0.65, 1.3, 1.2
VENOM_ARROW_RAP, CONCUSSIVE_RAP, MARKED_WEAKNESS = 0.25, 0.25, 1.35
ARCANE_ARROW_POWER, CALIBRATION_SHARE, RICOCHET_SHARE = 0.5, 0.4, 0.25
FOLLOW_UP_MORE, WIDE_MORE_PIERCES, CALIBRATION_TARGETS = 1.2, 2, 2
QUICK_RECOVERY, FOLLOW_UP_SECONDS = 2.0, 6.0
STEADY_RECOVERY = 0.8           # 93384: the next Steady Shot's cast 20% shorter (spell mod), 6 sec
PIERCED, PIERCED_WIDE = 2, 3    # of the 4 others (approximation)
TRUESHOT_CAST, STEADY_AIM_CAST = D.cast_time(93376), D.cast_time(93377)

AIMED, ARCANE, STEADY, MULTI, SERPENT = (D.rank_at(19434), D.rank_at(3044), D.rank_at(56641), D.rank_at(2643),
                                         D.rank_at(1978))
CHIMERA, SILENCING, CONCUSSIVE, RAPID_FIRE = D.rank_at(53209), D.rank_at(34490), D.rank_at(5116), D.rank_at(3045)
SERPENT_TICK_RAP = D.coefficient(SERPENT, 'ap_dot')       # spell_bonus_data 1978: 0.04
CHIMERA_STING = 0.4             # Chimera Shot on Serpent Sting: 40% of the sting's damage (spell_hunter.cpp)


def simulate(sim, picks):
    sim.p = HUNTER
    p = sim.p
    rap = p.ranged_attack_power
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(sting_until=-1.0, rapid_until=-1.0, exposed_until=-1.0, follow_until=-1.0, multi_until=-1.0,
              arcane_until=-1.0, recovery_until=-1.0, concussive_until=-1.0, sting_gen=0)
    others = sim.target.count - 1
    weapon = (p.ranged[0] + p.ranged[1]) / 2.0                      # 2.8 sec: its normalized hit too

    def auto_shot(sim):
        sim.hit('Auto Shot', weapon, 'physical', 'ranged')
        speed = 1.4 if st['rapid_until'] > sim.t else 1.0           # Rapid Fire 3045: 40%
        sim.at(p.ranged[2] / speed, auto_shot)
    sim.at(0.0, auto_shot)

    # ---- the kit -----------------------------------------------------------------------------------------------
    sting_tick = D.effect(SERPENT, 0) + SERPENT_TICK_RAP * rap

    def serpent(sim):
        st['sting_until'] = sim.t + D.duration(SERPENT)
        st['sting_gen'] += 1
        gen = st['sting_gen']
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: st['sting_gen'] == gen and s.hit('Serpent Sting', sting_tick, 'nature', 'dot'))

    def spent_on(name, damage):
        """Arcane Shot or Chimera Shot: Exposed Target (spent), Follow-Up Shot (Arcane Shot)."""
        if st['exposed_until'] > sim.t:
            st['exposed_until'] = -1.0
            damage *= MARKED_WEAKNESS if pick(1, 'Marked Weakness') else EXPOSED_MORE
        if name == 'Arcane Shot' and st['follow_until'] > 0:
            if st['follow_until'] > sim.t:
                damage *= FOLLOW_UP_MORE
            st['follow_until'] = -1.0
        return damage

    def arcane(sim):
        sim.hit('Arcane Shot', spent_on('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap),
                'arcane', 'ranged')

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

    def silencing(sim):
        sim.hit('Silencing Shot', weapon * D.effect(SILENCING, 0) / 100.0, 'physical', 'ranged')
        if rune:
            st['arcane_until'] = sim.t + CHARGE_SECONDS

    def steady(sim):
        sim.hit('Steady Shot', weapon + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')

    def concussive(sim):
        st['concussive_until'] = sim.t + D.duration(CONCUSSIVE)

    def aimed(sim, trueshot=False):
        amount = weapon + D.effect(AIMED, 0)
        if trueshot:
            amount *= TRUESHOT_MORE
            if pick(0, 'Perfect Shot'):
                amount *= PERFECT_SHOT
            if pick(0, 'Steady Aim'):
                amount *= STEADY_AIM_MORE
        dealt = sim.hit('Trueshot (Aimed Shot)' if trueshot else 'Aimed Shot', amount, 'physical', 'ranged')
        if trueshot:
            landed(sim, dealt)

    def landed(sim, hit):
        multi_on = st['multi_until'] > sim.t
        st['multi_until'] = -1.0
        arcane_on = st['arcane_until'] > sim.t
        st['arcane_until'] = -1.0
        share = PIERCING_SHARE if pick(0, 'Piercing Shot') else PIERCE_SHARE
        if pick(0, 'Steady Aim'):
            share *= STEADY_AIM_PIERCE
        if multi_on:
            share *= MULTI_PIERCE_MORE
        most = TRUESHOT_PIERCES + (WIDE_MORE_PIERCES if multi_on and pick(1, 'Wide Trajectory') else 0)
        pierced = min(most, others, PIERCED_WIDE if multi_on else PIERCED)
        hit /= sim.armor_factor()           # armor is in the hit as dealt: 93379 ignores it (the engine's taken out)
        if pierced:
            sim.hit('Trueshot pierce', hit * share, 'physical', 'spell', targets=pierced, rune=True, crit=0.0)
        st['exposed_until'] = sim.t + EXPOSED_SECONDS                   # the Hunter's Mark target
        if pick(1, 'Marked Ricochet') and others:
            sim.hit('Trueshot pierce', hit * RICOCHET_SHARE, 'physical', 'spell', rune=True, crit=0.0)
        if arcane_on:
            payload = rap * (ARCANE_ARROW_POWER if pick(1, 'Arcane Arrow') else ARCANE_PAYLOAD_POWER)
            sim.hit('Silenced Payload', payload, 'arcane', 'spell', rune=True)
            if pick(1, 'Arcane Calibration') and pierced:
                sim.hit('Silenced Payload', payload * CALIBRATION_SHARE, 'arcane', 'spell',
                        targets=min(CALIBRATION_TARGETS, pierced), rune=True)
        if pick(0, 'Venom Arrow') and st['sting_until'] > sim.t:
            sim.hit('Venom Arrow', rap * VENOM_ARROW_RAP, 'nature', 'spell', rune=True)
        if pick(0, 'Concussive Pierce') and st['concussive_until'] > sim.t:
            sim.hit('Concussive Pierce', rap * CONCUSSIVE_RAP, 'physical', 'spell', rune=True, crit=0.0)
        if pick(2, 'Quick Recovery'):
            sim.reduce_cooldown('Arcane Shot', QUICK_RECOVERY)
        if pick(2, 'Follow-Up Shot'):
            st['follow_until'] = sim.t + FOLLOW_UP_SECONDS
        if pick(2, 'Steady Recovery'):
            st['recovery_until'] = sim.t + 6.0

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
                if sim.ready('Multi-Shot'):
                    return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
                if pick(0, 'Concussive Pierce') and sim.ready('Concussive Shot'):
                    return lambda: sim.use('Concussive Shot', concussive, cooldown=D.cooldown(CONCUSSIVE))
                cast = STEADY_AIM_CAST if pick(0, 'Steady Aim') else TRUESHOT_CAST
                return lambda: (sim.use('Trueshot', lambda s: aimed(s, True), cast=cast, hasted_cast=False),
                                sim.start_cooldown('Aimed Shot', D.cooldown(93376)))
            return lambda: sim.use('Aimed Shot', aimed, cooldown=D.cooldown(AIMED))
        if not rune and sim.ready('Silencing Shot'):
            return lambda: sim.use('Silencing Shot', silencing, cooldown=D.cooldown(SILENCING), gcd=0)
        if sim.ready('Chimera Shot'):
            return lambda: sim.use('Chimera Shot', chimera, cooldown=D.cooldown(CHIMERA))
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane, cooldown=D.cooldown(ARCANE))
        if sim.ready('Multi-Shot') and (not rune or sim.cooldown_left('Aimed Shot') > CHARGE_SECONDS):
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        cast = D.cast_time(STEADY)
        if st['recovery_until'] > t:
            st['recovery_until'] = -1.0
            cast *= STEADY_RECOVERY
        return lambda: sim.use('Steady Shot', steady, cast=cast, hasted_cast=False)

    sim.run(rotation)
