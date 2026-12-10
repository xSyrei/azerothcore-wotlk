"""Rune of Phoenix Wake (36), ranged spell damage, AoE (v3: .agents/plans/mage-runes-v3/mage-runes-v3.PHOENIX.md):
src/runes.cpp PhoenixStrike, LaunchPhoenix, PhoenixImpact, PhoenixPyroblast, PhoenixFlamestrike, PhoenixInstant,
Ascend, EndAscension, PhoenixDash, NestTick, PhoenixTick; spell scripts spell_titan_rune_pyroblast_ember,
spell_titan_rune_flamestrike_nest, spell_titan_rune_fireball_phoenix, spell_titan_rune_phoenix_strike and
spell_titan_rune_phoenix_flight.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit: Fireball (25306), Pyroblast (18809), Fire Blast (10199), Scorch (10207), Living Bomb when an option needs
it and, in a pack, Flamestrike (10216, 15% more for a Hero). Without the rune: Fire Blast on cooldown, Fireball the
filler, Flamestrike kept burning in a pack (by trial).

The rune: Fire Blast becomes Phoenix Strike (2 charges, 12 sec each, one at a time; instant, on the global
cooldown): 150% of spell power to its target and 60% to every other enemy within 8 yards, each burning (Phoenix
Burn, 30% of spell power over 6 sec), and 2 Phoenix Flames (4 at most): Pyroblast and Flamestrike instant. An
instant Pyroblast burns its target; any Pyroblast deals 50% more to a burning enemy. An instant Flamestrike leaves a
Phoenix Nest (6% of spell power a second, 6 sec; one at a time). A critical Fireball: the recharge 2 sec sooner (its expected
value: the crit chance times 2 sec). The 6th instant: Ascension (8 sec): recharge twice as fast, Fireball becomes
Phoenix Flight (instant, 60% of spell power to every enemy within 3 yards of a 10 yard path), Rebirth as it ends
(100% to every enemy within 10 yards).

Approximations: the pack is 5 enemies within 6 yards of the target, all in the impact, the Nest and Rebirth; a
Phoenix Flight crosses 3 of them (alone, the target); Scorched Path's trail holds half an enemy alone, 1.5 in a
pack. Phoenix Flames last long enough to be spent (they are, at once). Hot Streak's instant Pyroblasts are not
modelled (the profile has no Hot Streak).
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, flamestrike, living_bomb, power, rune

RUNE, NAME, ROLE, PROFILE = 36, 'Phoenix Wake', 'damage', 'healer'
SLOTS = [
    ['Third Talon', 'Broadwing', 'Searing Talon', 'Twin Phoenix', 'Hot Scorch'],
    ['Spreading Burn', 'Nest Call', 'Living Flames', 'Cleaving Pyre', 'Eternal Flame'],
    ['Long Ascension', 'Swift Ascension', 'Scorched Path', 'Endless Ascension', 'Healing Ashes'],
]

# ---- the core (v3) --------------------------------------------------------------------------------------------
STRIKE_CHARGES, THIRD_TALON_CHARGES, RECHARGE_S, FIREBALL_CUT_S = 2, 3, 12.0, 2.0
STRIKE_POWER, STRIKE_SPLASH, STRIKE_FLAMES, FLAMES_MOST = 1.5, 0.4, 2, 4
PHOENIX_BURN_S, PHOENIX_BURN_POWER, BURNING_PYROBLAST = 6.0, 0.3, 1.5
NEST_SHARE, NEST_S = 0.06, 6
ASCEND_AT, ASCENSION_S = 6, 8.0
FLIGHT_POWER, FLIGHT_PACK_TARGETS, REBIRTH_POWER = 0.6, 3, 1.0
TRAVEL_S = 32.0 / 20.0                                   # the dive: 32 yards at 20 a second
# ---- the options ---------------------------------------------------------------------------------------------
BROADWING_SPLASH, SEARING_TALON, SEARING_TALON_S, TWIN_SHARE, HOT_SCORCH_EVERY = 0.6, 1.25, 8.0, 0.5, 10.0
NEST_CALL_POWER, LIVING_FLAMES_TARGETS, PYRE_OTHERS, PYRE_SHARE = 0.6, 1000, 1000, 0.5
LONG_ASCENSION_S, SWIFT_ASCEND_AT, ENDLESS_STEP_S, ENDLESS_MOST_S = 12.0, 4, 1.0, 6.0
SCORCH_SHARE, SCORCH_TICKS, SCORCH_ON_TRAIL, PACK_SCORCH_ON_TRAIL = 0.15, 4, 0.5, 1.5

FIREBALL, PYROBLAST, FIRE_BLAST = D.rank_at(133), D.rank_at(11366), D.rank_at(2136)
SCORCH, FLAMESTRIKE = D.rank_at(2948), D.rank_at(2120)


def simulate(sim, picks):
    strategies = ['single'] + (['flamestrike'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    sp = sim.p.spell_power
    crit = sim.p.spell_crit
    st = sim.state
    most = THIRD_TALON_CHARGES if pick(0, 'Third Talon') else STRIKE_CHARGES
    st.update(charges=most, progress=0.0, last=0.0, flames=0, eternal=0.0, rising=0, ascend_until=0.0, grown=0.0,
              burn_until=0.0, talon_until=0.0, fs=0.0, hot_scorch=-99.0, bombs_until=0.0, nest=0)
    burn = RuneDot(sim, 'Phoenix Burn', 'fire', can_crit=False)
    ascend_at = SWIFT_ASCEND_AT if pick(2, 'Swift Ascension') else ASCEND_AT

    def ascended():
        return st['ascend_until'] > sim.t + 1e-9

    def recharge():
        """Phoenix Strike's charges, one at a time, twice as fast in Ascension (its time counted lazily)."""
        dt = sim.t - st['last']
        st['last'] = sim.t
        if st['charges'] >= most:
            st['progress'] = 0.0
            return
        st['progress'] += dt * (2.0 if ascended() else 1.0)
        while st['progress'] >= RECHARGE_S and st['charges'] < most:
            st['progress'] -= RECHARGE_S
            st['charges'] += 1
        if st['charges'] >= most:
            st['progress'] = 0.0

    def lay_burn(targets=1, key='A'):
        burn.add(key, sp * PHOENIX_BURN_POWER, PHOENIX_BURN_S, targets=targets)
        if key == 'A':
            st['burn_until'] = sim.t + PHOENIX_BURN_S

    def add_flames(count):
        st['flames'] = min(FLAMES_MOST, st['flames'] + count)

    # ---- Ascension -----------------------------------------------------------------------------------------------
    def ascend():
        st['rising'] = 0
        st['grown'] = 0.0
        st['ascend_until'] = sim.t + (LONG_ASCENSION_S if pick(2, 'Long Ascension') else ASCENSION_S)
        sim.at(st['ascend_until'] - sim.t, form_ends)

    def form_ends(sim):
        if st['ascend_until'] > sim.t + 1e-6:
            sim.at(st['ascend_until'] - sim.t, form_ends)          # Endless Ascension moved its end
            return
        recharge()
        st['ascend_until'] = 0.0
        rune(sim, 'Rebirth', sp * REBIRTH_POWER, 'fire', targets=n)

    def instant():
        if ascended():
            if pick(2, 'Endless Ascension') and st['grown'] < ENDLESS_MOST_S:
                st['grown'] += ENDLESS_STEP_S
                st['ascend_until'] += ENDLESS_STEP_S
            return
        st['rising'] += 1
        if st['rising'] >= ascend_at:
            recharge()
            ascend()

    def living_flames(targets):
        if st['bombs_until'] <= sim.t + 1e-9:
            ends = sim.t
            for _ in range(targets):
                ends = living_bomb(sim, n)
            st['bombs_until'] = ends

    # ---- the Hero's spells ---------------------------------------------------------------------------------------
    def phoenix_strike(sim):
        recharge()
        st['charges'] -= 1
        others = n - 1
        splash = BROADWING_SPLASH if pick(0, 'Broadwing') else STRIKE_SPLASH
        birds = [1.0] + ([TWIN_SHARE] if pick(0, 'Twin Phoenix') else [])

        def impact(sim):
            for share in birds:
                rune(sim, 'Phoenix Strike', sp * STRIKE_POWER * share, 'fire')
                if others:
                    rune(sim, 'Phoenix Strike (impact)', sp * STRIKE_POWER * splash * share, 'fire', targets=others)
            lay_burn()
            if others:
                lay_burn(others, 'impact')

        sim.at(TRAVEL_S, impact)
        add_flames(STRIKE_FLAMES)
        if pick(0, 'Searing Talon'):
            st['talon_until'] = sim.t + SEARING_TALON_S

    def pyroblast(sim, quick):
        amount = power(sim, D.effect(PYROBLAST, 0), D.coefficient(PYROBLAST))
        if rune_on and st['burn_until'] > sim.t:
            amount *= BURNING_PYROBLAST
        if st['talon_until'] > sim.t:
            amount *= SEARING_TALON
        dealt = core(sim, 'Pyroblast', amount, 'fire')
        tick = power(sim, D.effect(PYROBLAST, 1), D.coefficient(PYROBLAST, 'dot')) * sim.spell_land()
        for i in range(1, 5):
            sim.at(3.0 * i, lambda s: core(s, 'Pyroblast', tick, 'fire', kind='dot'))
        if not quick:
            return
        lay_burn()
        if pick(1, 'Spreading Burn') and pack:
            lay_burn(n - 1, 'impact')
        if pick(1, 'Cleaving Pyre') and pack:
            rune(sim, 'Cleaving Pyre', dealt * PYRE_SHARE, 'fire', targets=min(PYRE_OTHERS, n - 1), can_crit=False)
        if pick(1, 'Living Flames'):
            living_flames(1)
        if pick(1, 'Eternal Flame'):
            st['eternal'] += crit
            if st['eternal'] >= 1.0:
                st['eternal'] -= 1.0
                add_flames(1)
        instant()

    def instant_flamestrike(sim):
        st['fs'] = flamestrike(sim, n)
        # One Nest at a time: a new one takes the last one's place (no Nest Call for the one replaced).
        st['nest'] += 1
        nest = st['nest']

        def nest_tick(s, last):
            if st['nest'] != nest:
                return
            rune(s, 'Phoenix Nest', sp * NEST_SHARE, 'fire', targets=n, can_crit=False)
            if last and pick(1, 'Nest Call'):
                rune(s, 'Nest Call', sp * NEST_CALL_POWER, 'fire', targets=n, can_crit=False)

        for i in range(1, NEST_S + 1):
            sim.at(float(i), nest_tick, i == NEST_S)
        if pick(1, 'Living Flames'):
            living_flames(min(LIVING_FLAMES_TARGETS, n))
        instant()

    def phoenix_flight(sim):
        rune(sim, 'Phoenix Flight', sp * FLIGHT_POWER, 'fire', targets=min(FLIGHT_PACK_TARGETS, n))
        if pick(2, 'Scorched Path'):
            on = PACK_SCORCH_ON_TRAIL if pack else SCORCH_ON_TRAIL
            for i in range(1, SCORCH_TICKS + 1):
                sim.at(float(i), lambda s: rune(s, 'Scorched Path', sp * SCORCH_SHARE, 'fire', targets=on,
                                                can_crit=False))

    def fireball(sim):
        core(sim, 'Fireball', power(sim, D.effect(FIREBALL, 0), D.coefficient(FIREBALL)), 'fire')
        if rune_on:
            recharge()
            if st['charges'] < most:
                st['progress'] += crit * FIREBALL_CUT_S

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')

    def scorch(sim):
        core(sim, 'Scorch', power(sim, D.effect(SCORCH, 0), D.coefficient(SCORCH)), 'fire')
        if pick(0, 'Hot Scorch') and sim.t - st['hot_scorch'] >= HOT_SCORCH_EVERY:
            st['hot_scorch'] = sim.t
            add_flames(1)

    def rotation(sim):
        if not rune_on:
            if strategy == 'flamestrike' and st['fs'] <= sim.t + 1e-9:
                def fs(sim):
                    st['fs'] = flamestrike(sim, n)
                return lambda: sim.use('Flamestrike', fs, cast=D.cast_time(FLAMESTRIKE))
            if sim.ready('Fire Blast'):
                return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
            return lambda: sim.use('Fireball', fireball, cast=D.cast_time(FIREBALL))
        recharge()
        if st['flames']:
            st['flames'] -= 1
            if strategy == 'flamestrike':
                return lambda: sim.use('Flamestrike', instant_flamestrike)
            return lambda: sim.use('Pyroblast', lambda s: pyroblast(s, True))
        if st['charges'] > 0:
            return lambda: sim.use('Phoenix Strike', phoenix_strike)
        if ascended():
            return lambda: sim.use('Phoenix Flight', phoenix_flight)
        if pick(0, 'Hot Scorch') and sim.t - st['hot_scorch'] >= HOT_SCORCH_EVERY:
            return lambda: sim.use('Scorch', scorch, cast=D.cast_time(SCORCH))
        return lambda: sim.use('Fireball', fireball, cast=D.cast_time(FIREBALL))

    sim.run(rotation)
