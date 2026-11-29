"""Rune of Astral Horizon (37), ranged spell damage, AoE (its rework: .agents/plans/rune-rework/
37_AstralHorizon.md): src/runes.cpp OrbStrike (:8606), OrbBurst (:8625), HorizonStrike (:8678), HorizonMissile
(:8700), LaunchOrb (:8752), OrbVolley (:8811), OrbEnding (:8864); constants at runes.cpp:1653-1690; spell scripts
spell_titan_rune_arcane_barrage, _arcane_blast, _arcane_explosion, _arcane_missile (Arcane Resonance),
spell_titan_rune_extended_hit (Lightning Bolt, Fire Blast).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Arcane Barrage (44425), Arcane Blast (30451) and, in a pack, Arcane Explosion
(10202). Without the rune: 4 Arcane Blasts then Barrage; in a pack Arcane Explosion spam.

The rune (its rework's numbers): Barrage sets the Orb loose (12 sec apart, 6 sec); it strikes its victim for 2
bolts as it goes, then a bolt a second (20% of the Barrage's damage) at its victim within 10 yards. New: each bolt
bursts on impact, hitting every other enemy within 6 yards of its victim (up to 4) for 60% of the bolt. Arcane
Blast on the victim: the next bolt 35% more; Arcane Explosion within 8 yards of the Orb: a bolt to up to 5 near it
(4 sec apart) (both kept). Starfire's interaction is retired (Orbital Lightning and the burst cover it).

Approximations (as today): the Hero 30 yards off; the Orb at its victim in about 1.3 sec, drifting on 4 yards;
Event Horizon's from the second bolt; 5 enemies clumped within 4 yards of the victim (the burst finds all 4 others,
Prismatic Lance's line 1.5, Wandering Star passes 3); at the end Supernova 4 (Event Horizon 5), Astral Remnant 3
(5); Satellite's end is at the Hero (none at range, all 5 in the Arcane Explosion rotation). Lightning Bolt /
Moonfire / Arcane Missiles / Fire Blast cast when their option needs them, at their level 60 ranks.
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 37, 'Astral Horizon', 'damage', 'healer'
SLOTS = [
    ['Wandering Star', 'Event Horizon', 'Satellite', 'Orbital Lightning', 'Starward Satellite'],
    ['Astral Focus', 'Constellation', 'Prismatic Lance', 'Arcane Resonance', 'Distant Spark'],
    ['Supernova', 'Dying Light', 'Astral Remnant', 'Unstable Orb', 'Binary Star'],
]

# ---- the core (rework) ---------------------------------------------------------------------------------------
ORB_COOLDOWN_S, ORB_S, SATELLITE_S, ORB_BOLT_S = 12.0, 6.0, 8.0, 1.0
ORB_BOLT_SHARE, ORB_LAUNCH_SHARE, BLAST_EMPOWER = 0.2, 1.0, 1.35
BURST_SHARE, BURST_TARGETS = 0.6, 4
ORB_PULSE_EVERY_S, ORB_PULSE_TARGETS = 4.0, 5
# ---- the options ---------------------------------------------------------------------------------------------
WANDERING_SHARE, WANDERING_TARGETS, PACK_WANDERING = 2.0, 5, 3
EVENT_HORIZON = 1.2
SATELLITE_ALONE = 1.0
ORBITAL_EVERY_S, ORBITAL_BOLTS = 4.0, 3.0             # Lightning Bolt on the victim: a 2-bolt Nature strike
STARWARD = 1.3                                       # bolts on your Moonfire target 30% more; they spread Moonfire
ASTRAL_FOCUS = 1.2
CONSTELLATION_SHARE, CONSTELLATION_TARGETS, CONSTELLATION_ALONE = 0.5, 2, 0.35
LANCE_SHARE, PACK_LANCE, LANCE_ALONE = 0.8, 1.5, 1.15
RESONANCE_MOST = 5                                    # Arcane Missiles at the victim: a bolt with each missile
SPARK_EVERY_S, SPARK_BOLTS = 8.0, 2.0                 # Fire Blast on the victim: 2 bolts' worth to it and all near
SUPERNOVA_BOLTS, SUPERNOVA_TARGETS = 4.5, 5
DYING_BOLTS, DYING_SHARE, DYING_SPACING_S = 3, 1.3, 0.25
REMNANT_TICKS, REMNANT_TARGETS, REMNANT_SHARE = 5, 5, 0.8
UNSTABLE_MOST, UNSTABLE_TARGETS, UNSTABLE_SHARE = 5, 5, 1.5
BINARY_S, BINARY_SHARE = 4, 0.85
END_COVER = {'drift': {'supernova': 4, 'remnant': 3}, 'horizon': {'supernova': 5, 'remnant': 5},
             'satellite': {'supernova': 0, 'remnant': 0}, 'satellite near': {'supernova': 5, 'remnant': 5}}
BLAST_STEP, BLAST_STACKS, BLAST_S, RESET_STACKS = 0.15, 4, 6.0, 4

ARCANE_BLAST, ARCANE_BARRAGE, ARCANE_EXPLOSION = D.rank_at(30451), D.rank_at(44425), D.rank_at(1449)
LIGHTNING_BOLT, MOONFIRE, ARCANE_MISSILES, FIRE_BLAST = D.rank_at(403), D.rank_at(8921), D.rank_at(5143), \
    D.rank_at(2136)
MISSILE = D.row(ARCANE_MISSILES)[D.E['Trigger'] + 1]


def simulate(sim, picks):
    strategies = ['cycle', 'orb'] + (['explosion', 'explosion lite'] if sim.target.count > 1 else [])
    if picks is None:
        strategies = ['cycle'] + (['explosion'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    near = strategy in ('explosion', 'explosion lite')
    lite = strategy == 'explosion lite'          # no other spell woven in: Arcane Explosion and Barrage only
    st = sim.state
    st.update(orb_ready=0.0, orb=None, pulse_at=-99.0, bolt_at=-99.0, spark_at=-99.0, moon_until=0.0,
              moon_spread=0.0)

    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def orb_out():
        return st['orb'] is not None and st['orb']['until'] > sim.t + 1e-9

    def kind():
        return ('horizon' if pick(0, 'Event Horizon') else
                ('satellite near' if near else 'satellite') if pick(0, 'Satellite') else 'drift')

    def bursts():
        # the burst reaches the others about the victim; a Satellite away from the pack reaches them too (its bolt
        # lands at the victim)
        return min(BURST_TARGETS, n - 1)

    # ---- the Orb -----------------------------------------------------------------------------------------------
    def strike(orb, share, source='Orb Bolt', victim=True, targets=1, horizon=False, can_crit=True):
        amount = orb['bolt'] * share * orb.get('scale', 1.0)
        if horizon and pick(0, 'Event Horizon'):
            amount *= EVENT_HORIZON
        if victim and pick(1, 'Astral Focus'):
            amount *= ASTRAL_FOCUS
        if victim and pick(0, 'Starward Satellite') and st['moon_until'] > sim.t:
            amount *= STARWARD
        rune(sim, source, amount, targets=targets, can_crit=can_crit)
        return amount

    def bolt(orb, share, horizon, source='Orb Bolt'):
        """One bolt at the victim and its burst about it."""
        amount = strike(orb, share, source, horizon=horizon)
        if pack:
            rune(sim, source + ' (burst)', amount * BURST_SHARE / (ASTRAL_FOCUS if pick(1, 'Astral Focus') else 1.0),
                 targets=bursts())
            if pick(0, 'Starward Satellite'):
                st['moon_spread'] = sim.t + 12.0

    def volley(sim, orb, i):
        if st['orb'] is not orb:
            return
        first = orb['empower']
        orb['empower'] = 1.0
        horizon = i >= 2
        if pick(1, 'Prismatic Lance'):
            bolt(orb, first * (LANCE_ALONE if not pack else 1.0), horizon, 'Prismatic Lance')
            if pack:
                strike(orb, LANCE_SHARE, 'Prismatic Lance', victim=False, targets=min(PACK_LANCE, n - 1),
                       horizon=horizon)
        else:
            bolt(orb, first, horizon)
        if pick(1, 'Constellation'):
            strike(orb, CONSTELLATION_SHARE if pack else CONSTELLATION_ALONE, 'Constellation', victim=not pack,
                   targets=min(CONSTELLATION_TARGETS, n - 1) if pack else 1, horizon=horizon)

    def ending(sim, orb):
        if st['orb'] is not orb:
            return
        cover = END_COVER[kind()]
        k = kind()
        if pick(2, 'Supernova'):
            hit = min(cover['supernova'], n) if pack else (0 if k == 'satellite' else 1)
            if hit:
                strike(orb, SUPERNOVA_BOLTS, 'Supernova', victim=False, targets=hit, horizon=True)
        if pick(2, 'Dying Light'):
            for j in range(DYING_BOLTS):
                sim.at(j * DYING_SPACING_S, lambda s: bolt(orb, DYING_SHARE, True, 'Dying Light'))
        if pick(2, 'Astral Remnant'):
            hit = min(cover['remnant'], n) if pack else (0 if k == 'satellite' else 1)
            for j in range(1, REMNANT_TICKS + 1):
                if hit:
                    sim.at(float(j), lambda s: strike(orb, REMNANT_SHARE, 'Astral Remnant', victim=False,
                                                      targets=hit))
        if pick(2, 'Unstable Orb') and orb['charges']:
            hit = min(cover['supernova'], n) if pack else (0 if k == 'satellite' else 1)
            if hit:
                strike(orb, UNSTABLE_SHARE * orb['charges'], 'Unstable Orb', victim=False, targets=hit,
                       horizon=True)
        if pick(2, 'Binary Star'):
            small = dict(orb, scale=BINARY_SHARE, empower=1.0)
            st['binary'] = small
            for j in range(1, BINARY_S + 1):
                sim.at(float(j), lambda s: bolt(small, 1.0, False, 'Binary Star') if st.get('binary') is small
                       else None)

    def launch(dealt):
        if sim.t < st['orb_ready'] - 1e-9 or dealt <= 0:
            return
        st['orb_ready'] = sim.t + ORB_COOLDOWN_S
        satellite = pick(0, 'Satellite')
        orb = {'bolt': dealt * ORB_BOLT_SHARE, 'until': sim.t + (SATELLITE_S if satellite else ORB_S),
               'empower': 1.0, 'charges': 0}
        st['orb'] = orb
        st['binary'] = None
        strike(orb, ORB_LAUNCH_SHARE, 'Orb Launch', can_crit=False)
        if pick(0, 'Wandering Star'):
            strike(orb, WANDERING_SHARE, 'Wandering Star', victim=False,
                   targets=min(PACK_WANDERING, WANDERING_TARGETS, n) if pack else 1)
        bolts = int(round((SATELLITE_S if satellite else ORB_S) / ORB_BOLT_S))
        for i in range(1, bolts + 1):
            sim.at(i * ORB_BOLT_S, volley, orb, i)
        sim.at(bolts * ORB_BOLT_S, ending, orb)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def arcane_blast(sim):
        dealt = core(sim, 'Arcane Blast', power(sim, D.effect(ARCANE_BLAST, 0), D.coefficient(ARCANE_BLAST))
                     * blast_mult())
        sim.apply('Arcane Blast', BLAST_S, 1, most=BLAST_STACKS)
        if rune_on and orb_out() and dealt:
            st['orb']['empower'] = BLAST_EMPOWER
            if pick(2, 'Unstable Orb'):
                st['orb']['charges'] = min(UNSTABLE_MOST, st['orb']['charges'] + 1)

    def arcane_explosion(sim):
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult(), targets=n)
        if rune_on and orb_out():
            if pick(2, 'Unstable Orb') and sim.t - st['pulse_at'] >= ORB_PULSE_EVERY_S / 2:
                st['orb']['charges'] = min(UNSTABLE_MOST, st['orb']['charges'] + 1)
            if sim.t - st['pulse_at'] >= ORB_PULSE_EVERY_S:
                st['pulse_at'] = sim.t
                strike(st['orb'], 1.0, 'Orb Pulse', victim=False, targets=min(ORB_PULSE_TARGETS, n), can_crit=False,
                       horizon=True)

    def arcane_barrage(sim):
        sim.remove('Arcane Blast')
        dealt = core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE)))
        if rune_on:
            launch(dealt)

    def lightning_bolt(sim):
        core(sim, 'Lightning Bolt', power(sim, D.effect(LIGHTNING_BOLT, 0), D.coefficient(LIGHTNING_BOLT)), 'nature')
        if orb_out() and sim.t - st['bolt_at'] >= ORBITAL_EVERY_S:
            st['bolt_at'] = sim.t
            bolt(st['orb'], ORBITAL_BOLTS, True, 'Orbital Lightning')

    def moonfire(sim):
        core(sim, 'Moonfire', power(sim, D.effect(MOONFIRE, 1), D.coefficient(MOONFIRE)), 'arcane')
        tick = power(sim, D.effect(MOONFIRE, 0), D.coefficient(MOONFIRE, 'dot')) * sim.spell_land()
        for i in range(1, 5):
            # Starward Satellite: the bursts spread it to the others about the victim while they come
            sim.at(3.0 * i, lambda s: core(s, 'Moonfire', tick, 'arcane', kind='dot',
                                           targets=n if st['moon_spread'] > s.t else 1))
        st['moon_until'] = sim.t + D.duration(MOONFIRE)

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')
        if orb_out() and sim.t - st['spark_at'] >= SPARK_EVERY_S:
            st['spark_at'] = sim.t
            strike(st['orb'], SPARK_BOLTS, 'Distant Spark', victim=False, targets=n, horizon=True)

    def missiles(sim):
        sim.remove('Arcane Blast')
        missile = power(sim, D.effect(MISSILE, 0), D.coefficient(MISSILE))
        orb = st['orb']
        count = {'n': 0}

        def tick(s):
            core(s, 'Arcane Missiles', missile)
            if st['orb'] is orb and orb_out() and count['n'] < RESONANCE_MOST:
                count['n'] += 1
                bolt(orb, 1.0, True, 'Arcane Resonance')
        sim.channel('Arcane Missiles', D.duration(ARCANE_MISSILES), 5, tick)

    def barrage():
        return lambda: sim.use('Arcane Barrage', arcane_barrage, cooldown=D.cooldown(ARCANE_BARRAGE))

    def rotation(sim):
        orb_ready = rune_on and sim.t >= st['orb_ready'] - 1e-9
        if rune_on and pick(0, 'Starward Satellite') and st['moon_until'] <= sim.t + 1.0:
            return lambda: sim.use('Moonfire', moonfire)
        if rune_on and orb_out() and not lite:
            if pick(1, 'Distant Spark') and sim.ready('Fire Blast') and sim.t - st['spark_at'] >= SPARK_EVERY_S:
                return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
            if pick(1, 'Arcane Resonance') and st['orb']['until'] - sim.t >= 3.0 and not st['orb'].get('resonated'):
                st['orb']['resonated'] = True
                return lambda: missiles(sim)
            if pick(0, 'Orbital Lightning') and sim.t - st['bolt_at'] >= ORBITAL_EVERY_S:
                return lambda: sim.use('Lightning Bolt', lightning_bolt, cast=D.cast_time(LIGHTNING_BOLT))
        if near:
            if orb_ready and sim.ready('Arcane Barrage'):
                return barrage()
            return lambda: sim.use('Arcane Explosion', arcane_explosion)
        if sim.ready('Arcane Barrage') and (sim.stacks('Arcane Blast') >= RESET_STACKS
                                            or (strategy == 'orb' and orb_ready)):
            return barrage()
        return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))

    sim.run(rotation)
