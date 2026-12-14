"""Rune of the Coiled Serpent (89), hunter (single target): src/runes.cpp's Coiled Serpent section (AddVenom,
TickVenom, CoiledDotTick, CoiledMore, CoiledLaySting, CoiledBite, CoiledChimera, CoiledShot, CoiledKillShot,
CoiledMercy, CoiledReadiness), the scripts spell_titan_rune_coiled_serpent / _aura / _venom; its constants. The
baseline (picks None) is the kit alone.

The Hero (level 60) with a ranged weapon: Trueshot's profile (a 2.8 sec bow). Hunter's Mark on the target before the
pull. The kit: Rapid Fire at the pull, Serpent Sting kept up, Black Arrow, Aimed Shot, Chimera Shot, Arcane Shot,
Multi-Shot (a pack), Silencing Shot on cooldown, Kill Shot below 20% health, Steady Shot otherwise, Auto Shot
throughout (Black Arrow in the kit, not only with Black Venom: a rune-only source would count as the rune's own in the
plan, and Black Arrow is the Hero's).

The rune: each Steady Shot that hits casts the Hero's Serpent Sting on its target (triggered: no cost, no global
cooldown, its tick timer kept), so the sting is never cast by hand. Venom (10 at most, fades with the sting): 1 a
sting tick (50% more on the Hunter's Mark target, which the target always is here), 1 an Arcane Shot or Steady Shot
on the stung target, Aimed Shot 2, Multi-Shot 1 on each stung enemy (the target). Each Venom makes the Hero's Nature
damage to that enemy 2% stronger (the sting's ticks, Chimera Shot and its sting part, the bite). Chimera Shot bites
for 25% of ranged attack power plus 12% a Venom (Nature, the rune's own) and leaves 2. Kill Shot with 6 or more deals
4% more a Venom. Readiness (the rune's rotation: once, as Rapid Fire ends) fills the Venom to 10 and readies the
Hunter's cooldowns.

Approximations: hits are expected values. Kill Shot: an enemy's health falls evenly over the fight, so it is below 20%
for its last 20%. The Venom is the target's alone (in a pack the others are not stung: Multi-Shot gives only the
target its Venom); Shed Skin (an enemy dying) is not modelled, the enemies here never die. Paralytic Fang lowers the
enemy's damage (a damage rune: nothing counted).
"""

import data as D
from runes.trueshot import HUNTER

RUNE, NAME, ROLE, PROFILE = 89, 'Coiled Serpent', 'damage', 'dixecups'
SLOTS = [
    ['Deep Coil', 'Lingering Venom', 'Twin Fangs', 'Scorpid Venom', 'Viper Coil'],
    ['Gaping Fang', 'Spitting Cobra', 'Paralytic Fang', 'Aimed Fang', 'Silent Fang'],
    ["Serpent's Mercy", 'Shed Skin', 'Coiled Strike', 'Rapid Venom', 'Black Venom'],
]

AIMED, ARCANE, STEADY, MULTI, SERPENT = (D.rank_at(19434), D.rank_at(3044), D.rank_at(56641), D.rank_at(2643),
                                         D.rank_at(1978))
CHIMERA, SILENCING, RAPID_FIRE = D.rank_at(53209), D.rank_at(34490), D.rank_at(3045)
KILL_SHOT, BLACK_ARROW, VIPER, SCORPID = D.rank_at(53351), D.rank_at(3674), D.rank_at(3034), D.rank_at(3043)
READINESS = D.rank_at(23989)
SERPENT_TICK_RAP = D.coefficient(SERPENT, 'ap_dot')
BLACK_ARROW_TICK_RAP = D.coefficient(BLACK_ARROW, 'ap_dot')
CHIMERA_STING = 0.4
KILL_SHOT_WEAPON, KILL_SHOT_RAP, KILL_BELOW = 2.0, 0.4, 0.2
STING_TICK = 3.0

# The rune (src/runes.cpp:1752-1755, the Coiled Serpent's tuning).
VENOM_MOST, CHIMERA_KEPT, KILL_SHOT_LEAST, AIMED_VENOM, MULTI_VENOM, READINESS_VENOM = 10, 2, 6, 2, 1, 10
VENOM_MORE, BITE_RAP, BITE_PER_VENOM, KILL_SHOT_PER_VENOM, MARKED_TICK = 0.02, 0.25, 0.12, 0.04, 1.5
# Slot 1 (Venom; src/runes.cpp:1769, 1772: Scorpid Venom's twice).
DEEP_COIL_MOST, LINGERING_KEPT, TWIN_FANGS_VENOM, SCORPID_TIMES, VIPER_VENOM = 15, 4, 1, 2.0, 3
# Slot 2 (Fang; src/runes.cpp:1770, 1772-1773, 1775).
GAPING_PER_VENOM, SPIT_SHARE, SPIT_TARGETS, AIMED_FANG_AT, SILENT_SHARE = 0.15, 0.3, 2, 10, 0.6
# Slot 3 (Coil; src/runes.cpp:1770-1771, 1773-1774, 1776-1777).
MERCY_AT, MERCY_SECONDS, STRIKE_AT, STRIKE_MORE, RAPID_GAIN, RAPID_TRUESHOT_SECONDS = 10, 15.0, 10, 1.25, 2, 6.0
BLACK_AT, BLACK_MORE = 10, 1.3


def simulate(sim, picks):
    sim.p = HUNTER
    p = sim.p
    rap = p.ranged_attack_power
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(sting_until=-1.0, rapid_until=-1.0, sting_gen=0, venom=0.0, ticking=False, mercy_at=-1e9,
              struck=False, scorpid_until=-1.0, ready_used=False)
    weapon = (p.ranged[0] + p.ranged[1]) / 2.0
    most = DEEP_COIL_MOST if pick(0, 'Deep Coil') else VENOM_MOST

    def auto_shot(sim):
        sim.hit('Auto Shot', weapon, 'physical', 'ranged')
        speed = 1.4 if st['rapid_until'] > sim.t else 1.0
        sim.at(p.ranged[2] / speed, auto_shot)
    sim.at(0.0, auto_shot)

    def stung(sim):
        return st['sting_until'] > sim.t

    def held(sim):
        return int(st['venom']) if rune and stung(sim) else 0

    def add_venom(sim, amount):
        if rune and stung(sim):
            st['venom'] = min(float(most), st['venom'] + amount)

    def set_venom(n):
        st['venom'] = float(min(most, n)) + (st['venom'] - int(st['venom']) if n else 0.0)

    def more(sim):
        return 1.0 + VENOM_MORE * held(sim)

    def tick_venom(sim, sting):
        gain = MARKED_TICK if sting else 1.0
        if pick(0, 'Scorpid Venom') and st['scorpid_until'] > sim.t:
            gain *= SCORPID_TIMES
        return gain

    sting_tick = D.effect(SERPENT, 0) + SERPENT_TICK_RAP * rap
    crit = p.melee_crit

    def sting_hit(sim):
        amount = sting_tick * more(sim)
        if pick(0, 'Twin Fangs'):
            amount *= 1.0 + crit * 0.5                      # periodic crits: 150%
        sim.hit('Serpent Sting', amount, 'nature', 'dot')
        if rune:
            add_venom(sim, tick_venom(sim, True) * (1.0 + (TWIN_FANGS_VENOM * crit if pick(0, 'Twin Fangs')
                                                           else 0.0)))

    # Without the rune: each cast restarts the sting's 5 ticks. With it: renewed by every Steady Shot, the tick timer
    # kept (TRIGGERED_NO_PERIODIC_RESET), ticking every 3 sec while it stays up.
    def serpent(sim):
        if rune and stung(sim):
            st['sting_until'] = sim.t + D.duration(SERPENT)
            return
        if not stung(sim):
            st['venom'] = 0.0
        st['sting_until'] = sim.t + D.duration(SERPENT)
        st['sting_gen'] += 1
        gen = st['sting_gen']

        def tick(s):
            if st['sting_gen'] != gen or not stung(s):
                return
            sting_hit(s)
            s.at(STING_TICK, tick)
        sim.at(STING_TICK, tick)

    def rapid_venom(sim):
        return pick(2, 'Rapid Venom') and st['rapid_until'] > sim.t

    def bite(sim, share, venom):
        if not rune:
            return
        per = GAPING_PER_VENOM if pick(1, 'Gaping Fang') else BITE_PER_VENOM
        amount = rap * (BITE_RAP + per * venom) * share
        sim.hit('Venom Bite', amount * more(sim), 'nature', 'spell', rune=True)
        if pick(1, 'Spitting Cobra'):
            sim.hit('Spitting Cobra', amount * SPIT_SHARE, 'nature', 'spell', rune=True,
                    targets=min(SPIT_TARGETS, sim.target.count - 1))

    def arcane(sim):
        sim.hit('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap, 'arcane', 'ranged')
        add_venom(sim, RAPID_GAIN if rapid_venom(sim) else 1.0)

    def steady(sim):
        sim.hit('Steady Shot', weapon + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')
        if rune:
            add_venom(sim, RAPID_GAIN if rapid_venom(sim) else 1.0)
            serpent(sim)

    def aimed(sim):
        sim.hit('Aimed Shot', weapon + D.effect(AIMED, 0), 'physical', 'ranged')
        add_venom(sim, AIMED_VENOM)

    def multi(sim):
        sim.hit('Multi-Shot', weapon + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
                targets=3)
        add_venom(sim, MULTI_VENOM)

    def chimera(sim):
        sim.hit('Chimera Shot', weapon * D.effect(CHIMERA, 2) / 100.0 * more(sim), 'nature', 'ranged')
        if stung(sim):
            sim.hit('Chimera Shot (sting)', sting_tick * 5 * CHIMERA_STING * more(sim), 'nature', 'ranged')
            st['sting_until'] = sim.t + D.duration(SERPENT)
        if rune and stung(sim):
            venom = held(sim)
            bite(sim, 1.0, venom)
            if pick(1, 'Aimed Fang') and venom >= AIMED_FANG_AT:
                sim.cooldowns['Aimed Shot'] = sim.t
            set_venom(min(venom, LINGERING_KEPT if pick(0, 'Lingering Venom') else CHIMERA_KEPT))

    def silencing(sim):
        sim.hit('Silencing Shot', weapon * D.effect(SILENCING, 0) / 100.0, 'physical', 'ranged')
        if pick(1, 'Silent Fang') and held(sim):
            venom = held(sim)
            bite(sim, SILENT_SHARE, venom)
            set_venom(venom // 2)

    def kill_shot(sim):
        amount = weapon * KILL_SHOT_WEAPON + D.effect(KILL_SHOT, 0) + KILL_SHOT_RAP * rap
        venom = held(sim)
        if rune and venom >= KILL_SHOT_LEAST:
            amount *= 1.0 + KILL_SHOT_PER_VENOM * venom
        if pick(2, 'Coiled Strike') and venom >= STRIKE_AT and not st['struck']:
            st['struck'] = True
            amount *= STRIKE_MORE
            sim.at(0.0, lambda s: s.cooldowns.__setitem__('Kill Shot', s.t))
        if sim.t < sim.duration * (1.0 - KILL_BELOW):
            st['mercy_at'] = sim.t
        sim.hit('Kill Shot', amount, 'physical', 'ranged')

    def viper(sim):
        if stung(sim):
            add_venom(sim, VIPER_VENOM)

    def scorpid(sim):
        st['scorpid_until'] = sim.t + D.duration(SCORPID)

    black_tick = D.effect(BLACK_ARROW, 0) + BLACK_ARROW_TICK_RAP * rap

    def black_arrow(sim):
        ticks = int(D.duration(BLACK_ARROW) / STING_TICK)
        for i in range(1, ticks + 1):
            def tick(s):
                amount = black_tick
                if pick(2, 'Black Venom') and held(s) >= BLACK_AT:
                    amount *= BLACK_MORE
                s.hit('Black Arrow', amount, 'shadow', 'dot')
                if pick(2, 'Black Venom'):
                    add_venom(s, tick_venom(s, False))
            sim.at(STING_TICK * i, tick)

    def readiness(sim):
        st['ready_used'] = True
        if stung(sim):
            set_venom(max(held(sim), READINESS_VENOM))
        for name in ('Aimed Shot', 'Chimera Shot', 'Arcane Shot', 'Multi-Shot', 'Silencing Shot', 'Kill Shot',
                     'Rapid Fire', 'Viper Sting', 'Black Arrow'):
            sim.cooldowns[name] = sim.t

    def rotation(sim):
        t = sim.t
        if sim.ready('Rapid Fire') and (t < 1e-6 or (rune and st['ready_used'])):
            st['rapid_until'] = t + D.duration(RAPID_FIRE)
            return lambda: sim.use('Rapid Fire', cooldown=D.cooldown(RAPID_FIRE), gcd=0)
        # Without the rune the sting is cast by hand; with it the opener is a Steady Shot.
        if not rune and not stung(sim):
            return lambda: sim.use('Serpent Sting', serpent)
        if rune and not stung(sim):
            return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY), hasted_cast=False)
        if (rune and not st['ready_used'] and sim.ready('Readiness') and st['rapid_until'] <= t
                and not sim.ready('Chimera Shot') and not sim.ready('Rapid Fire')):
            return lambda: sim.use('Readiness', readiness, cooldown=D.cooldown(READINESS), gcd=0)
        if pick(0, 'Scorpid Venom') and st['scorpid_until'] <= t:
            return lambda: sim.use('Scorpid Sting', scorpid)
        if sim.ready('Black Arrow'):
            return lambda: sim.use('Black Arrow', black_arrow, cooldown=D.cooldown(BLACK_ARROW))
        execute = t >= sim.duration * (1.0 - KILL_BELOW)
        mercy = (pick(2, "Serpent's Mercy") and held(sim) >= MERCY_AT and t - st['mercy_at'] >= MERCY_SECONDS)
        if sim.ready('Kill Shot') and (execute or mercy):
            return lambda: sim.use('Kill Shot', kill_shot, cooldown=D.cooldown(KILL_SHOT))
        if sim.ready('Silencing Shot'):
            return lambda: sim.use('Silencing Shot', silencing, cooldown=D.cooldown(SILENCING), gcd=0)
        if sim.ready('Aimed Shot'):
            return lambda: sim.use('Aimed Shot', aimed, cooldown=D.cooldown(AIMED))
        # The bite at a full coil (or whenever without the rune).
        if sim.ready('Chimera Shot') and (not rune or held(sim) >= most):
            return lambda: sim.use('Chimera Shot', chimera, cooldown=D.cooldown(CHIMERA))
        if pick(0, 'Viper Coil') and sim.ready('Viper Sting'):
            return lambda: sim.use('Viper Sting', viper, cooldown=D.cooldown(VIPER))
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane, cooldown=D.cooldown(ARCANE))
        if sim.ready('Multi-Shot') and sim.target.count > 1:
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY), hasted_cast=False)

    sim.run(rotation)
