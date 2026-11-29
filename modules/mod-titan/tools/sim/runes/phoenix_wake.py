"""Rune of Phoenix Wake (36), ranged spell damage, AoE (its rework: .agents/plans/rune-rework/
36_PhoenixWake.md): src/runes.cpp PhoenixImpact (:8191), ReleasePhoenix (:8229), PhoenixLands (:8292), NestTick
(:8353), FlightTick (:8411); constants at runes.cpp:1607-1645; spell scripts spell_titan_rune_pyroblast_ember and
spell_titan_rune_fire_blast_phoenix. Hot Pursuit raises every hit of that release (its spiral and visits too).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Pyroblast (18809), Fire Blast (10199), Scorch (10207) and, in a pack,
Flamestrike (10216, 15% more for a Hero). Without the rune: Fire Blast on cooldown, Scorch the filler, Flamestrike
kept burning in a pack (by trial).

The rune (its rework's numbers): Pyroblast leaves the Ember (8 sec); Fire Blast on it calls the phoenix: it dives
onto the host at 20 yards a second, burning enemies under its path for 25% of the Pyroblast's damage; it strikes
the host for 65% (was 55%) and its impact burns every other enemy within 8 yards (up to 4) for 40% (new); Phoenix
Burn (30% of spell power over 6 sec) on every enemy the strike or impact hits (was the host alone). Pyroblast deals
15% more to a Phoenix Burn target (kept).

Approximations (as today): the Hero 32 yards off; 5 enemies within 6 yards of the host; the path crosses 1 of the
others (Broadwing 2, each of Ashen Flock's birds 1); Wild Flight visits 2; Rebirth and Phoenix Nest (where it lands)
all 5
(the Nest: 4 sec of its 6 the pack stays in it, the host alone all 6); Scorched Earth's trail holds half an enemy alone,
1.5 in a pack. Flame Shock (29228) / Lava Burst (51505, a Hero's first rank from 55) cast when their option needs
them. "Alone" = no other enemy within 8 yards of the host.
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, flamestrike, power, rune

RUNE, NAME, ROLE, PROFILE = 36, 'Phoenix Wake', 'damage', 'healer'
SLOTS = [
    ['Sun Talon', 'Broadwing', 'Ashen Flock', 'Flamekeeper', 'Lava Flock'],
    ['Homeward Flame', 'Death Spiral', 'Wild Flight', 'Blazing Path', 'Hot Pursuit'],
    ['Scorched Earth', 'Clinging Embers', 'Rebirth', 'Wildfire Return', 'Phoenix Nest'],
]

# ---- the core (rework) ---------------------------------------------------------------------------------------
EMBER_S, PHOENIX_HOST, PHOENIX_CROSS = 8.0, 0.5, 0.25
IMPACT_SHARE, IMPACT_TARGETS = 0.4, 4
PHOENIX_BURN_S, PHOENIX_BURN_POWER, BURNING_PYROBLAST = 6.0, 0.3, 1.15
PHOENIX_SPEED, HOMEWARD_SPEED, DISTANCE = 20.0, 40.0, 32.0
CROSS_TARGETS = 4
# ---- the options ---------------------------------------------------------------------------------------------
SUN_TALON = 1.35
BROADWING_CROSS, BROADWING_IMPACT = 0.35, 0.5            # path 6 yd, crossing 35%, impact 50%
FLOCK_BIRDS, FLOCK_SHARE, FLOCK_STEP, FLOCK_STACKS, FLOCK_S = 3, 0.4, 0.05, 3, 6.0   # 3 birds, 40% each
FLAMEKEEPER = 1.35                                       # on your Flame Shock target: the strike 35% more
LAVA_FLOCK_SHARE = 0.6                                   # Lava Burst on the host: a bird of 60% more
HOMEWARD_S = 2.0
SPIRAL_S, SPIRAL_SHARE = 2.0, 0.35
WILD_FLIGHT_VISITS, WILD_FLIGHT_SHARE, WILD_FLIGHT_ALONE = 2, 0.4, 1.3
BLAZING_PATH_POWER, BLAZING_PATH_TARGETS, BLAZING_ALONE = 0.4, 4, 1.25
HOT_PURSUIT, HOT_PURSUIT_S = 1.3, 8.0                  # all the next phoenix's hits
SCORCH_SHARE, SCORCH_TICKS, SCORCH_ON_TRAIL, PACK_SCORCH_ON_TRAIL = 0.12, 4, 0.5, 1.5
CLINGING_SHARE, CLINGING_S = 0.4, 6.0
REBIRTH_SHARE, REBIRTH_TARGETS = 0.3, 5
# Wildfire Return: spreads Flame Shock; alone the strike 35% more
WILDFIRE_TARGETS, WILDFIRE_ALONE, WILDFIRE_IMPACT = 4, 1.35, 1.3
PYRE_SHARE, PYRE_S, PYRE_TARGETS, PACK_PYRE_TICKS = 0.06, 6, 5, 4

PYROBLAST, FIRE_BLAST, SCORCH, FLAMESTRIKE = D.rank_at(11366), D.rank_at(2136), D.rank_at(2948), D.rank_at(2120)
FLAME_SHOCK, LAVA_BURST = D.rank_at(8050), D.rank_at(51505)


def simulate(sim, picks):
    strategies = ['single'] + (['flamestrike'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    alone = not pack
    sp = sim.p.spell_power
    st = sim.state
    st.update(ember=None, ember_until=0.0, burn_until=0.0, fs=0.0, flock=0, flock_until=0.0, shock_until={},
              lava=False)
    burn = RuneDot(sim, 'Phoenix Burn', 'fire', can_crit=False)
    clinging = RuneDot(sim, 'Clinging Embers', 'fire')
    shock_needed = pick(0, 'Flamekeeper') or pick(2, 'Wildfire Return')

    def flight_hit(source, amount, targets=1, key='A'):
        dealt = rune(sim, source, amount, 'fire', targets=targets)
        if pick(2, 'Clinging Embers') and dealt:
            clinging.add(key, amount * CLINGING_SHARE, CLINGING_S, targets=targets)

    def shocked(key):
        return st['shock_until'].get(key, -1) > sim.t

    def release(pyro):
        flock = pick(0, 'Ashen Flock')
        birds = FLOCK_BIRDS if flock else 1
        share = FLOCK_SHARE if flock else 1.0
        shares = [share] * birds
        if pick(0, 'Lava Flock') and st['lava']:
            shares.append(LAVA_FLOCK_SHARE)
        st['lava'] = False
        broad = pick(0, 'Broadwing')
        cross = pyro * (BROADWING_CROSS if broad else PHOENIX_CROSS)
        impact = pyro * (BROADWING_IMPACT if broad else IMPACT_SHARE)
        speed = HOMEWARD_SPEED if pick(1, 'Homeward Flame') else PHOENIX_SPEED
        travel = DISTANCE / speed
        bonus = SUN_TALON if pick(0, 'Sun Talon') else 1.0
        pursuit = 1.0
        if pick(0, 'Flamekeeper') and shocked('A'):
            bonus *= FLAMEKEEPER
        if sim.aura('Hot Pursuit'):
            sim.remove('Hot Pursuit')
            bonus *= HOT_PURSUIT
            pursuit = HOT_PURSUIT
            cross *= HOT_PURSUIT
            impact *= HOT_PURSUIT
        if pick(2, 'Wildfire Return') and pack and shocked('A'):
            impact *= WILDFIRE_IMPACT
        if alone:
            if pick(1, 'Wild Flight'):
                bonus *= WILD_FLIGHT_ALONE
            if pick(1, 'Blazing Path'):
                bonus *= BLAZING_ALONE
            if pick(2, 'Wildfire Return') and shocked('A'):
                bonus *= WILDFIRE_ALONE
        crossed = ((2 if broad else 1) if pack else 0)
        others = min(IMPACT_TARGETS, n - 1)

        def strike(sim):
            for sh in shares:
                if crossed:
                    flight_hit('Phoenix (crossing)', cross * sh, targets=min(crossed, CROSS_TARGETS, n - 1),
                               key='cross')
                if pick(1, 'Blazing Path') and pack and st['fs'] > sim.t:
                    rune(sim, 'Blazing Path', sp * BLAZING_PATH_POWER * sh, 'fire',
                         targets=min(BLAZING_PATH_TARGETS, n), can_crit=False)
                flight_hit('Phoenix', pyro * PHOENIX_HOST * sh * bonus)
                if others:
                    flight_hit('Phoenix (impact)', impact * sh, targets=others, key='impact')
            burn.add('A', sp * PHOENIX_BURN_POWER, PHOENIX_BURN_S)
            if others:
                burn.add('impact', sp * PHOENIX_BURN_POWER, PHOENIX_BURN_S, targets=others)
            st['burn_until'] = sim.t + PHOENIX_BURN_S
            after = 0.0
            if pick(1, 'Death Spiral'):
                after = SPIRAL_S
                sim.at(SPIRAL_S, lambda s: [flight_hit('Phoenix (spiral)', pyro * SPIRAL_SHARE * sh * pursuit)
                                            for sh in shares])
            elif pick(1, 'Wild Flight') and pack:
                visits = min(WILD_FLIGHT_VISITS, n - 1)
                after = visits * 6.0 / speed
                sim.at(after, lambda s: [flight_hit('Phoenix (visits)', pyro * WILD_FLIGHT_SHARE * sh * pursuit,
                                                    targets=visits, key='visit') for sh in shares])
            sim.at(after, lands)

        def lands(sim):
            if flock:
                st['flock'] = min(FLOCK_STACKS, (st['flock'] if st['flock_until'] > sim.t else 0) + birds)
                st['flock_until'] = sim.t + FLOCK_S
            if pick(1, 'Homeward Flame'):
                sim.reduce_cooldown('Fire Blast', HOMEWARD_S)
            if pick(2, 'Rebirth'):
                rune(sim, 'Rebirth', pyro * REBIRTH_SHARE, 'fire', targets=min(REBIRTH_TARGETS, n))
            if pick(2, 'Wildfire Return') and pack and shocked('A'):
                for i in range(WILDFIRE_TARGETS if n > 1 else 0):
                    if not shocked('T%d' % i):
                        flame_shock_dot('T%d' % i)
            if pick(2, 'Phoenix Nest'):
                for i in range(1, PYRE_S + 1):
                    on = min(PYRE_TARGETS, n) if (not pack or i <= PACK_PYRE_TICKS) else 1
                    sim.at(float(i), lambda s, on=on: rune(s, 'Phoenix Nest', pyro * PYRE_SHARE, 'fire', targets=on))

        if pick(2, 'Scorched Earth'):
            on = PACK_SCORCH_ON_TRAIL if pack else SCORCH_ON_TRAIL
            for i in range(1, SCORCH_TICKS + 1):
                sim.at(travel + i - 0.5, lambda s: rune(s, 'Scorched Earth', pyro * SCORCH_SHARE, 'fire', targets=on))
        sim.at(travel, strike)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def pyroblast(sim):
        amount = power(sim, D.effect(PYROBLAST, 0), D.coefficient(PYROBLAST))
        if rune_on and st['burn_until'] > sim.t:
            amount *= BURNING_PYROBLAST
        dealt = core(sim, 'Pyroblast', amount, 'fire')
        tick = power(sim, D.effect(PYROBLAST, 1), D.coefficient(PYROBLAST, 'dot')) * sim.spell_land()
        for i in range(1, 5):
            sim.at(3.0 * i, lambda s: core(s, 'Pyroblast', tick, 'fire', kind='dot'))
        if rune_on:
            st['ember'], st['ember_until'] = dealt, sim.t + EMBER_S

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')
        if rune_on and st['ember'] is not None and st['ember_until'] > sim.t:
            pyro = st['ember'] * sim.spell_land()
            st['ember'] = None
            release(pyro)

    def scorch(sim):
        core(sim, 'Scorch', power(sim, D.effect(SCORCH, 0), D.coefficient(SCORCH)), 'fire')
        if pick(1, 'Hot Pursuit') and st['ember'] is not None and st['ember_until'] > sim.t:
            sim.apply('Hot Pursuit', HOT_PURSUIT_S)

    def flame_shock_dot(key):
        tick = power(sim, D.effect(FLAME_SHOCK, 1), D.coefficient(FLAME_SHOCK, 'dot')) * sim.spell_land()
        st['shock_until'][key] = sim.t + D.duration(FLAME_SHOCK)
        for i in range(1, 7):
            sim.at(3.0 * i, lambda s: core(s, 'Flame Shock', tick, 'fire', kind='dot'))

    def flame_shock(sim):
        core(sim, 'Flame Shock', power(sim, D.effect(FLAME_SHOCK, 0), D.coefficient(FLAME_SHOCK)), 'fire')
        flame_shock_dot('A')

    def lava_burst(sim):
        core(sim, 'Lava Burst', power(sim, D.effect(LAVA_BURST, 0), D.coefficient(LAVA_BURST)), 'fire')
        if st['ember'] is not None and st['ember_until'] > sim.t:
            st['lava'] = True

    def pyro_cast(spend=True):
        cast = D.cast_time(PYROBLAST)
        if st['flock_until'] > sim.t and st['flock']:
            cast *= 1.0 - FLOCK_STEP * st['flock']
        if spend:
            st['flock'], st['flock_until'] = 0, 0.0
        return cast

    def rotation(sim):
        ember = st['ember'] is not None and st['ember_until'] > sim.t + 1e-9
        if strategy == 'flamestrike' and st['fs'] <= sim.t + 1e-9:
            def fs(sim):
                st['fs'] = flamestrike(sim, n)
            return lambda: sim.use('Flamestrike', fs, cast=D.cast_time(FLAMESTRIKE))
        if shock_needed and not shocked('A') and sim.ready('Flame Shock'):
            return lambda: sim.use('Flame Shock', flame_shock, cooldown=D.cooldown(FLAME_SHOCK))
        if sim.ready('Fire Blast') and (not rune_on or ember):
            if pick(1, 'Hot Pursuit') and ember and not sim.aura('Hot Pursuit'):
                return lambda: sim.use('Scorch', scorch, cast=D.cast_time(SCORCH))
            if pick(0, 'Lava Flock') and ember and not st['lava'] and sim.ready('Lava Burst'):
                return lambda: sim.use('Lava Burst', lava_burst, cast=D.cast_time(LAVA_BURST),
                                       cooldown=D.cooldown(LAVA_BURST))
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if rune_on and not ember:
            cast = sim.hasted(pyro_cast(False))
            if sim.cooldown_left('Fire Blast') <= cast + sim.gcd():
                return lambda: sim.use('Pyroblast', pyroblast, cast=pyro_cast())
        return lambda: sim.use('Scorch', scorch, cast=D.cast_time(SCORCH))

    sim.run(rotation)
