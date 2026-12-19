"""Rune of the Coiled Serpent (89), hunter (single target): src/runes.cpp's Coiled Serpent section (AddVenom,
TickVenom, CoiledDotTick, CoiledMore, CoiledLaySting, CoiledBite, CoiledChimera, CoiledShot, CoiledWatch), the
scripts spell_titan_rune_coiled_aura / _venom; its constants. The baseline (picks None) is the kit alone.

The Hero (level 60) with a ranged weapon: Trueshot's profile (a 2.8 sec bow). The kit: Rapid Fire at the pull,
Serpent Sting kept up, Black Arrow, Aimed Shot, Chimera Shot, Arcane Shot, Multi-Shot (a pack), Silencing Shot on
cooldown, Kill Shot below 20% health, Steady Shot otherwise, Auto Shot throughout.

The rune: each Steady Shot that hits casts the Hero's Serpent Sting on its target (triggered: no cost, no global
cooldown, its tick timer kept), so the sting is never cast by hand. Venom (10 at most, fades with the sting): 1 a
sting tick (50% more for 6 sec after a bite there), 1 an Arcane Shot or Steady Shot on the stung target. Each Venom
makes the Hero's Nature damage to that enemy 2% stronger (the sting's ticks, Chimera Shot and its sting part, the
bite). Chimera Shot bites for 45% of ranged attack power plus 15% a Venom (Nature, the rune's own) and leaves 2; below
20% health it bites 25% harder and spends none. Steady Shot on 10 Venom takes 1 sec off Chimera Shot.

Approximations: hits are expected values. Execute: an enemy's health falls evenly over the fight, so it is below 20%
for its last 20%. The Venom is the target's alone (in a pack the others are not stung: Venom Splash finds none);
Shed Skin (an enemy dying) is not modelled, the enemies here never die; Lingering Toxin neither (the sting never
drops). Paralytic Fang lowers the enemy's damage (a damage rune: nothing counted). Black Venom: a tick at 10 counts
twice.
"""

import data as D
from runes.trueshot import HUNTER

RUNE, NAME, ROLE, PROFILE = 89, 'Coiled Serpent', 'damage', 'dixecups'
SLOTS = [
    ['Deep Coil', 'Lingering Venom', 'Twin Fangs', 'Lingering Toxin', 'Venom Splash'],
    ['Gaping Fang', 'Spitting Cobra', 'Paralytic Fang', 'Rearming Fang', 'Festering Bite'],
    ["Serpent's Patience", 'Shed Skin', 'Coiled Strike', 'Venom Surge', 'Black Venom'],
]

AIMED, ARCANE, STEADY, MULTI, SERPENT = (D.rank_at(19434), D.rank_at(3044), D.rank_at(56641), D.rank_at(2643),
                                         D.rank_at(1978))
CHIMERA, SILENCING, RAPID_FIRE = D.rank_at(53209), D.rank_at(34490), D.rank_at(3045)
KILL_SHOT, BLACK_ARROW = D.rank_at(53351), D.rank_at(3674)
SERPENT_TICK_RAP = D.coefficient(SERPENT, 'ap_dot')
BLACK_ARROW_TICK_RAP = D.coefficient(BLACK_ARROW, 'ap_dot')
CHIMERA_STING = 0.4
KILL_SHOT_WEAPON, KILL_SHOT_RAP, KILL_BELOW = 2.0, 0.4, 0.2
STING_TICK = 3.0

# The rune (src/runes.cpp, the Coiled Serpent's tuning).
VENOM_MOST, CHIMERA_KEPT, FULL_AT, STEADY_CHIMERA_CUT = 10, 2, 10, 1.0
VENOM_MORE, BITE_RAP, BITE_PER_VENOM, LOW_MORE, BITTEN_TICK, BITE_WINDOW = 0.02, 0.45, 0.15, 1.25, 1.5, 6.0
# Slot 1 (Venom).
DEEP_COIL_MOST, LINGERING_KEPT, TWIN_FANGS_VENOM = 12, 7, 2
# Slot 2 (Fang).
GAPING_PER_VENOM, SPIT_SHARE, SPIT_TARGETS = 0.19, 0.24, 2
REARMING_AT, REARMING_CUT, REARMING_VENOM, REARMING_SECONDS = 7, 4.0, 3, 6.0
FESTERING_AT, FESTERING_SHARE = 10, 0.4
# Slot 3 (Coil).
PATIENCE_AT, PATIENCE_MORE, PATIENCE_WINDOW, PATIENCE_SECONDS = 10, 1.25, 10.0, 20.0
STRIKE_AT, STRIKE_SHARE, STRIKE_SECONDS, SURGE_GAIN, BLACK_AT, BLACK_TIMES = 10, 0.3, 6.0, 2, 10, 2.0


def simulate(sim, picks):
    sim.p = HUNTER
    p = sim.p
    rap = p.ranged_attack_power
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(sting_until=-1.0, rapid_until=-1.0, sting_gen=0, venom=0.0, ticking=False, bitten=-1e9,
              patience_at=-1e9, patience_until=-1.0, rearm_until=-1.0, strike_at=-1e9)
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
            before = held(sim)
            st['venom'] = min(float(most), st['venom'] + amount)
            if (pick(2, "Serpent's Patience") and before < PATIENCE_AT <= held(sim)
                    and sim.t - st['patience_at'] >= PATIENCE_SECONDS):
                st['patience_at'], st['patience_until'] = sim.t, sim.t + PATIENCE_WINDOW
                sim.cooldowns['Chimera Shot'] = sim.t

    def set_venom(n):
        st['venom'] = float(min(most, n)) + (st['venom'] - int(st['venom']) if n else 0.0)

    def more(sim):
        return 1.0 + VENOM_MORE * held(sim)

    def tick_venom(sim):
        return BITTEN_TICK if sim.t - st['bitten'] < BITE_WINDOW else 1.0

    sting_tick = D.effect(SERPENT, 0) + SERPENT_TICK_RAP * rap
    crit = p.melee_crit

    def sting_hit(sim):
        times = BLACK_TIMES if pick(2, 'Black Venom') and held(sim) >= BLACK_AT else 1.0
        amount = sting_tick * more(sim) * times
        if pick(0, 'Twin Fangs'):
            amount *= 1.0 + crit * 0.5                      # periodic crits: 150%
        sim.hit('Serpent Sting', amount, 'nature', 'dot')
        if rune:
            add_venom(sim, tick_venom(sim) * times * (1.0 + (TWIN_FANGS_VENOM * crit if pick(0, 'Twin Fangs')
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

    def gain(sim):
        return SURGE_GAIN if pick(2, 'Venom Surge') and sim.t - st['bitten'] < BITE_WINDOW else 1.0

    def bite(sim, share, venom):
        if not rune:
            return
        per = GAPING_PER_VENOM if pick(1, 'Gaping Fang') else BITE_PER_VENOM
        amount = rap * (BITE_RAP + per * venom) * share
        dealt = amount * more(sim)
        sim.hit('Venom Bite', dealt, 'nature', 'spell', rune=True)
        st['bitten'] = sim.t
        if pick(1, 'Spitting Cobra'):
            sim.hit('Spitting Cobra', amount * SPIT_SHARE, 'nature', 'spell', rune=True,
                    targets=min(SPIT_TARGETS, sim.target.count - 1))
        if pick(1, 'Rearming Fang') and venom >= REARMING_AT:
            sim.reduce_cooldown('Chimera Shot', REARMING_CUT)
            st['rearm_until'] = sim.t + REARMING_SECONDS
        if pick(1, 'Festering Bite') and venom >= FESTERING_AT:
            for i in range(1, 7):
                sim.at(float(i), lambda s, d=dealt: s.hit('Festering Bite', d * FESTERING_SHARE / 6.0, 'nature',
                                                          'dot', rune=True))

    def arcane(sim):
        sim.hit('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap, 'arcane', 'ranged')
        add_venom(sim, gain(sim))

    def steady(sim):
        sim.hit('Steady Shot', weapon + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')
        if rune:
            amount = gain(sim)
            if st['rearm_until'] > 0:
                if st['rearm_until'] > sim.t:
                    amount = max(amount, REARMING_VENOM)
                st['rearm_until'] = -1.0
            venom = held(sim)
            if venom >= FULL_AT:
                sim.reduce_cooldown('Chimera Shot', STEADY_CHIMERA_CUT)
                if pick(2, 'Coiled Strike') and sim.t - st['strike_at'] >= STRIKE_SECONDS:
                    st['strike_at'] = sim.t
                    bite(sim, STRIKE_SHARE, venom)
            add_venom(sim, amount)
            serpent(sim)

    def aimed(sim):
        sim.hit('Aimed Shot', weapon + D.effect(AIMED, 0), 'physical', 'ranged')

    def multi(sim):
        sim.hit('Multi-Shot', weapon + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
                targets=3)

    def chimera(sim):
        sim.hit('Chimera Shot', weapon * D.effect(CHIMERA, 2) / 100.0 * more(sim), 'nature', 'ranged')
        if stung(sim):
            sim.hit('Chimera Shot (sting)', sting_tick * 5 * CHIMERA_STING * more(sim), 'nature', 'ranged')
            st['sting_until'] = sim.t + D.duration(SERPENT)
        if rune and stung(sim):
            venom = held(sim)
            low = sim.t >= sim.duration * (1.0 - KILL_BELOW)
            share = LOW_MORE if low else 1.0
            if st['patience_until'] > sim.t:
                share *= PATIENCE_MORE
            st['patience_until'] = -1.0
            bite(sim, share, venom)
            if not low:
                set_venom(min(venom, LINGERING_KEPT if pick(0, 'Lingering Venom') else CHIMERA_KEPT))

    def silencing(sim):
        sim.hit('Silencing Shot', weapon * D.effect(SILENCING, 0) / 100.0, 'physical', 'ranged')

    def kill_shot(sim):
        sim.hit('Kill Shot', weapon * KILL_SHOT_WEAPON + D.effect(KILL_SHOT, 0) + KILL_SHOT_RAP * rap, 'physical',
                'ranged')

    black_tick = D.effect(BLACK_ARROW, 0) + BLACK_ARROW_TICK_RAP * rap

    def black_arrow(sim):
        ticks = int(D.duration(BLACK_ARROW) / STING_TICK)
        for i in range(1, ticks + 1):
            sim.at(STING_TICK * i, lambda s: s.hit('Black Arrow', black_tick, 'shadow', 'dot'))

    def rotation(sim):
        t = sim.t
        if sim.ready('Rapid Fire') and t < 1e-6:
            st['rapid_until'] = t + D.duration(RAPID_FIRE)
            return lambda: sim.use('Rapid Fire', cooldown=D.cooldown(RAPID_FIRE), gcd=0)
        # Without the rune the sting is cast by hand; with it the opener is a Steady Shot.
        if not rune and not stung(sim):
            return lambda: sim.use('Serpent Sting', serpent)
        if rune and not stung(sim):
            return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY), hasted_cast=False)
        if sim.ready('Black Arrow'):
            return lambda: sim.use('Black Arrow', black_arrow, cooldown=D.cooldown(BLACK_ARROW))
        execute = t >= sim.duration * (1.0 - KILL_BELOW)
        if sim.ready('Kill Shot') and execute:
            return lambda: sim.use('Kill Shot', kill_shot, cooldown=D.cooldown(KILL_SHOT))
        if sim.ready('Silencing Shot'):
            return lambda: sim.use('Silencing Shot', silencing, cooldown=D.cooldown(SILENCING), gcd=0)
        if sim.ready('Aimed Shot'):
            return lambda: sim.use('Aimed Shot', aimed, cooldown=D.cooldown(AIMED))
        # The bite at a full coil (or whenever without the rune, or below 20% health).
        if sim.ready('Chimera Shot') and (not rune or held(sim) >= most or execute or st['patience_until'] > t):
            return lambda: sim.use('Chimera Shot', chimera, cooldown=D.cooldown(CHIMERA))
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane, cooldown=D.cooldown(ARCANE))
        if sim.ready('Multi-Shot') and sim.target.count > 1:
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY), hasted_cast=False)

    sim.run(rotation)
