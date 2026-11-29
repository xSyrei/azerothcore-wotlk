"""Rune of Astral Horizon (37), ranged spell damage: src/runes.cpp OrbStrike (:8285), OrbLaunched (:8312),
HorizonBlast (:8336), HorizonExplosion (:8366), LaunchOrb (:8409), OrbVolley (:8455), OrbEnding (:8512),
RemnantTick (:8560), OrbTick (:8581); constants at runes.cpp:1604-1645; spell scripts
spell_titan_rune_arcane_barrage (:13236, AfterHit: the Orb from the Barrage's damage dealt),
spell_titan_rune_arcane_blast (:13022) and spell_titan_rune_arcane_explosion (:13049).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster. Level 60.

The kit (the same with and without the rune): the rune's ability (Arcane Barrage 44425, a talent ability from 59:
runes.cpp:2063) and the two its Orb answers, Arcane Blast (30451, a Hero's first rank from 44: wildcard.cpp:840-848)
and, in a pack, Arcane Explosion (10202). Arcane Blast's buff (36032: 15% Arcane damage a stack, 4, 6 sec) goes as
Barrage is cast. Rotations (the trial picks a good player's best): 4 Arcane Blasts then Barrage; Barrage also
whenever the Orb is ready (12 sec); and in a pack Arcane Explosion spam (the Hero among the enemies) with Barrage for
the Orb. Mana is not modelled: the reset after 4 stacks stands in for it.

The rune: Barrage sets the Orb loose (12 sec apart, 6 sec; Satellite 8): two bolts at its victim as it goes (40% of
the Barrage's damage dealt, crit and 1.3 in it), then a bolt a second at its victim within 10 yards, 20% each;
Arcane Blast on its victim makes the next bolt 35% more; Arcane Explosion within 8 yards of it, a bolt to up to 5
about it (4 sec apart).

Approximations and findings:
- The Orb casts with the Hero as original caster (:8309): its bolts crit at the Hero's chance (Spell.cpp:8787) and
  rune power doubles them (91262-91265, 91267, 91660-91662); the launch, the pulse and Orbital Lightning cannot crit
  (patch_runes.py:2873).
- Geometry: the Hero 30 yards off (12 with Satellite, whose bolts reach only 15 yards from the Hero: :8458); the Orb
  reaches its first enemy in about 1.3 sec (20 yards a second) and drifts on at 1.5, ending about 4 yards past its
  victim; Event Horizon's Orb goes to the victim (1.4 sec) and stays: its 50% (within 5 yards) from the second bolt
  on. Pack: 5 enemies clumped within 4 yards of the victim: Wandering Star passes 3, Constellation finds 2, Prismatic
  Lance's line 1.5; at the end Supernova (8 yards) 4 (Event Horizon 5), Astral Remnant (6 yards, 5 ticks: its timer
  resets each tick) 3 (5); Satellite's end is at the Hero: none at range, all 5 in the Arcane Explosion rotation.
- The comments at runes.cpp:1613-1620 and :8282-8283, :8509-8511 are stale: Event Horizon 20%, Astral Focus 40%,
  Supernova 4 bolts, Dying Light twice a bolt, the Remnant every 2 sec; the code: 50%, 60%, 6 bolts, 3 bolts of 3x, a
  tick a second (EVENT_HORIZON 1.5, ASTRAL_FOCUS 1.6, SUPERNOVA_BOLTS 6, DYING_SHARE 3.0, REMNANT_TICK_MS 1000).
- Not modelled (no such spell in the kit, or nothing for damage): Orbital Lightning (Lightning Bolt), Starward
  Satellite (Moonfire), Shattering Orbit (Frost Nova), Distant Spark (Arcane Shot), Evoked Remnant (Evocation),
  Astral Shelter (an absorb, in Power Word: Shield).
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 37, 'Astral Horizon', 'damage', 'healer'
SLOTS = [
    ['Wandering Star', 'Event Horizon', 'Satellite', 'Orbital Lightning', 'Starward Satellite'],
    ['Astral Focus', 'Constellation', 'Prismatic Lance', 'Shattering Orbit', 'Distant Spark'],
    ['Supernova', 'Dying Light', 'Astral Remnant', 'Evoked Remnant', 'Astral Shelter'],
]

# runes.cpp:1613-1645
ORB_COOLDOWN_S, ORB_S, SATELLITE_S, ORB_BOLT_S = 12.0, 6.0, 8.0, 1.0
REMNANT_TICKS, DYING_BOLTS, DYING_SPACING_S = 5, 3, 0.25
ORB_BOLT_SHARE, EVENT_HORIZON, ASTRAL_FOCUS, WANDERING_SHARE = 0.2, 1.5, 1.6, 2.0
CONSTELLATION_SHARE, LANCE_SHARE, SUPERNOVA_BOLTS, DYING_SHARE = 0.75, 0.8, 6.0, 3.0
CONSTELLATION_TARGETS, LANCE_TARGETS, WANDERING_TARGETS, SUPERNOVA_TARGETS, REMNANT_TARGETS = 2, 3, 5, 5, 5
ORB_PULSE_EVERY_S, ORB_PULSE_TARGETS = 4.0, 5
ORB_LAUNCH_SHARE, BLAST_EMPOWER = 2.0, 1.35
# Arcane Blast's buff (36032, Spell.dbc): 15% Arcane damage done a stack, 4 stacks, 6 sec.
BLAST_STEP, BLAST_STACKS, BLAST_S, RESET_STACKS = 0.15, 4, 6.0, 4
# Geometry (docstring).
PACK_WANDERING, PACK_LANCE = 3, 1.5
END_COVER = {'drift': {'supernova': 4, 'remnant': 3}, 'horizon': {'supernova': 5, 'remnant': 5},
             'satellite': {'supernova': 0, 'remnant': 0}, 'satellite near': {'supernova': 5, 'remnant': 5}}

ARCANE_BLAST, ARCANE_BARRAGE, ARCANE_EXPLOSION = D.rank_at(30451), D.rank_at(44425), D.rank_at(1449)


def simulate(sim, picks):
    strategies = ['cycle', 'orb'] + (['explosion'] if sim.target.count > 1 else [])
    if picks is None:
        strategies = ['cycle'] + (['explosion'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    near = strategy == 'explosion'                       # the Hero among the enemies
    st = sim.state
    st.update(orb_ready=0.0, orb=None, pulse_at=-99.0)

    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def orb_out():
        return st['orb'] is not None and st['orb']['until'] > sim.t + 1e-9

    # ---- the Orb -----------------------------------------------------------------------------------------------
    def strike(orb, share, source='Orb Bolt', victim=True, targets=1, horizon=False, can_crit=True):
        amount = orb['bolt'] * share
        if horizon and pick(0, 'Event Horizon'):
            amount *= EVENT_HORIZON
        if victim and pick(1, 'Astral Focus'):
            amount *= ASTRAL_FOCUS
        rune(sim, source, amount, targets=targets, can_crit=can_crit)

    def volley(sim, orb, i):
        if st['orb'] is not orb:
            return
        first = orb['empower']
        orb['empower'] = 1.0
        horizon = i >= 2                                # Event Horizon: there from the second bolt
        if pick(1, 'Prismatic Lance'):
            strike(orb, first, 'Prismatic Lance', horizon=horizon)
            if pack:
                strike(orb, LANCE_SHARE, 'Prismatic Lance', victim=False, targets=min(PACK_LANCE, n - 1),
                       horizon=horizon)
        else:
            strike(orb, first, horizon=horizon)
        if pick(1, 'Constellation') and pack:
            strike(orb, CONSTELLATION_SHARE, victim=False, targets=min(CONSTELLATION_TARGETS, n - 1),
                   horizon=horizon)

    def ending(sim, orb):
        if st['orb'] is not orb:
            return
        kind = ('horizon' if pick(0, 'Event Horizon') else
                ('satellite near' if near else 'satellite') if pick(0, 'Satellite') else 'drift')
        cover = END_COVER[kind]
        if pick(2, 'Supernova'):
            hit = min(cover['supernova'], n) if pack else (0 if kind == 'satellite' else 1)
            if hit:
                strike(orb, SUPERNOVA_BOLTS, 'Supernova', victim=False, targets=hit, horizon=True)
        if pick(2, 'Dying Light'):
            for j in range(DYING_BOLTS):
                sim.at(j * DYING_SPACING_S, lambda s: strike(orb, DYING_SHARE, 'Dying Light', horizon=True))
        if pick(2, 'Astral Remnant'):
            hit = min(cover['remnant'], n) if pack else (0 if kind == 'satellite' else 1)
            for j in range(1, REMNANT_TICKS + 1):
                if hit:
                    sim.at(float(j), lambda s: rune(s, 'Astral Remnant', orb['bolt'], targets=hit))

    def launch(dealt):
        if sim.t < st['orb_ready'] - 1e-9 or dealt <= 0:
            return
        st['orb_ready'] = sim.t + ORB_COOLDOWN_S
        satellite = pick(0, 'Satellite')
        orb = {'bolt': dealt * ORB_BOLT_SHARE, 'until': sim.t + (SATELLITE_S if satellite else ORB_S),
               'empower': 1.0}
        st['orb'] = orb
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

    def arcane_explosion(sim):
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult(), targets=n)
        if rune_on and orb_out() and sim.t - st['pulse_at'] >= ORB_PULSE_EVERY_S:
            st['pulse_at'] = sim.t
            strike(st['orb'], 1.0, 'Orb Pulse', victim=False, targets=min(ORB_PULSE_TARGETS, n), can_crit=False,
                   horizon=True)

    def arcane_barrage(sim):
        sim.remove('Arcane Blast')                          # spell_proc 36032: gone as it is cast
        dealt = core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE)))
        if rune_on:
            launch(dealt)

    def barrage():
        return lambda: sim.use('Arcane Barrage', arcane_barrage, cooldown=D.cooldown(ARCANE_BARRAGE))

    def rotation(sim):
        orb_ready = rune_on and sim.t >= st['orb_ready'] - 1e-9
        if strategy == 'explosion':
            if orb_ready and sim.ready('Arcane Barrage'):
                return barrage()
            return lambda: sim.use('Arcane Explosion', arcane_explosion)
        if sim.ready('Arcane Barrage') and (sim.stacks('Arcane Blast') >= RESET_STACKS
                                            or (strategy == 'orb' and orb_ready)):
            return barrage()
        return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))

    sim.run(rotation)
