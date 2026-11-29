"""Rune of Phoenix Wake (36), ranged spell damage: src/runes.cpp PlaceEmber (:7886), PhoenixStrike (:7901),
FlightHit (:7934), ReleasePhoenix (:7946), PhoenixLands (:8005), ScorchTick (:8049), FlightTick (:8086); constants
at runes.cpp:1567-1602; spell scripts spell_titan_rune_pyroblast_ember (:13168: 15% on a Phoenix Burn target, the
Ember holding the hit's damage dealt) and spell_titan_rune_fire_blast_phoenix (:13207: Fire Blast on the Ember's
host releases the phoenix).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster. Level 60.

The kit (the same with and without the rune): the rune's abilities (Pyroblast 18809, Fire Blast 10199:
runes.cpp:2059) and the ones its options name (:2330-2338) a fire mage casts: Scorch (10207) and, in a pack,
Flamestrike (10216, 15% more for a Hero: hero_resources.cpp:551). Without the rune: Fire Blast on cooldown, Scorch
the filler (Pyroblast's 5 sec cast is worth less a second) and in a pack Flamestrike kept burning (picked by trial).
With it: Pyroblast leaves the Ember (8 sec), Fire Blast on it releases the phoenix: it dives from above the Hero onto
the host, burning up to 4 enemies under its path for 25% of the Pyroblast's damage dealt, and strikes the host for
55% of it; Phoenix Burn, 30% of spell power over 6 sec on the host. The player casts Pyroblast so that its Ember is
ready as Fire Blast comes back, Scorch otherwise (and on the host before Fire Blast, with Hot Pursuit).

Approximations and findings:
- Rune power doubles the phoenix's hits (91242), Scorched Earth (91245), Clinging Embers (91247), Rebirth (91248),
  Phoenix Burn (91636: cannot crit), the eruption, Flamekeeper and Blazing Path (91637-91639: cannot crit); the
  core spells take rune_power.cpp's 1.3, and the Ember holds the Pyroblast's damage dealt (crit and 1.3 in it), the
  phoenix's hits then crit again.
- Geometry: the Hero 30 yards from the host; the phoenix appears 2 yards behind and 8 above them (:1588) and dives
  at 20 yards a second (Homeward Flame 40): about 1.6 sec (0.8). Pack: 5 enemies clumped within 6 yards of the host;
  its path crosses 1 of the others (Broadwing's wider path 2; Ashen Flock's birds, 2 yards apart, 1 each); Wild Flight
  visits 2; Rebirth (where it lands) finds 5 (4 after Wild Flight's visits); Scorched Earth's trail (patches every 4
  yards, 4 sec, 1.5 yards and half a combat reach wide) holds half an enemy alone (the host at its end) and 1.5 in a
  pack, for 4 ticks; Blazing Path: the pack stands in the Hero's Flamestrike (up to 4, once a bird).
- Ashen Flock: 3 birds, a third of the hits each (the same in all: only the crossing and Blazing Path, once a bird,
  gain), and each landing the next Pyroblast 5% faster (3 stacks, 91249: 15%).
- Homeward Flame: Fire Blast's cooldown 2 sec shorter as it lands (6 sec a phoenix at best; the Ember is still 8 sec
  and needs a Pyroblast each time).
- Not modelled (no such spell in the kit, or nothing for damage): Flamekeeper and Wildfire Return (Flame Shock), Lava
  Flock (Lava Burst), Emberguard (an absorb, in Fire Ward); the eruption (crossing a Flame Shock target).
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, flamestrike, power, rune

RUNE, NAME, ROLE, PROFILE = 36, 'Phoenix Wake', 'damage', 'healer'
SLOTS = [
    ['Sun Talon', 'Broadwing', 'Ashen Flock', 'Flamekeeper', 'Lava Flock'],
    ['Homeward Flame', 'Death Spiral', 'Wild Flight', 'Blazing Path', 'Hot Pursuit'],
    ['Scorched Earth', 'Clinging Embers', 'Rebirth', 'Wildfire Return', 'Emberguard'],
]

# runes.cpp:1576-1602
EMBER_S, CLINGING_S, SPIRAL_S, HOMEWARD_S, SCORCH_S = 8.0, 6.0, 2.0, 2.0, 4.0
FLOCK_BIRDS = 3
PHOENIX_HOST, PHOENIX_CROSS, SUN_TALON, BROADWING_CROSS = 0.55, 0.25, 1.5, 0.3
SPIRAL_SHARE, CLINGING_SHARE, REBIRTH_SHARE, SCORCH_SHARE = 0.25, 0.25, 0.35, 0.06
PHOENIX_SPEED, HOMEWARD_SPEED = 20.0, 40.0
CROSS_TARGETS, WILD_FLIGHT_VISITS, REBIRTH_TARGETS, SCORCH_TARGETS = 4, 2, 5, 5
PHOENIX_BURN_S, PHOENIX_BURN_POWER, BURNING_PYROBLAST = 6.0, 0.3, 1.15
BLAZING_PATH_POWER, HOT_PURSUIT, BLAZING_PATH_TARGETS = 0.2, 1.25, 4
HOT_PURSUIT_S = 8.0                                          # 91640 (Spell.dbc)
FLOCK_STEP, FLOCK_STACKS, FLOCK_S = 0.05, 3, 6.0             # 91249: -5% cast time a stack, 3 stacks, 6 sec
# Geometry (docstring).
DISTANCE = 32.0
PACK_CROSS, PACK_CROSS_BROAD, PACK_VISITS, PACK_REBIRTH_AFTER_VISITS = 1, 2, 2, 4
SCORCH_ON_TRAIL, PACK_SCORCH_ON_TRAIL, SCORCH_TICKS = 0.5, 1.5, 4

PYROBLAST, FIRE_BLAST, SCORCH, FLAMESTRIKE = D.rank_at(11366), D.rank_at(2136), D.rank_at(2948), D.rank_at(2120)


def simulate(sim, picks):
    strategies = ['single'] + (['flamestrike'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    sp = sim.p.spell_power
    st = sim.state
    st.update(ember=None, ember_until=0.0, burn_until=0.0, fs=0.0, flock=0, flock_until=0.0)
    burn = RuneDot(sim, 'Phoenix Burn', 'fire', can_crit=False)
    clinging = RuneDot(sim, 'Clinging Embers', 'fire')

    # ---- the phoenix -------------------------------------------------------------------------------------------
    def flight_hit(source, amount, targets=1, key='A'):
        dealt = rune(sim, source, amount, 'fire', targets=targets)
        if pick(2, 'Clinging Embers') and dealt:
            clinging.add(key, amount * CLINGING_SHARE, CLINGING_S, targets=targets)

    def release(pyro):
        flock = pick(0, 'Ashen Flock')
        birds = FLOCK_BIRDS if flock else 1
        share = 1.0 / birds
        broad = pick(0, 'Broadwing')
        cross = pyro * (BROADWING_CROSS if broad else PHOENIX_CROSS)
        speed = HOMEWARD_SPEED if pick(1, 'Homeward Flame') else PHOENIX_SPEED
        travel = DISTANCE / speed
        bonus = SUN_TALON if pick(0, 'Sun Talon') else 1.0
        if sim.aura('Hot Pursuit'):
            sim.remove('Hot Pursuit')
            bonus *= HOT_PURSUIT
        crossed = (PACK_CROSS_BROAD if broad else PACK_CROSS) if pack else 0

        def strike(sim):
            for _ in range(birds):
                if crossed:
                    flight_hit('Phoenix (crossing)', cross * share, targets=min(crossed, CROSS_TARGETS, n - 1),
                               key='cross')
                if pick(1, 'Blazing Path') and pack and st['fs'] > sim.t:
                    rune(sim, 'Blazing Path', sp * BLAZING_PATH_POWER, 'fire', targets=min(BLAZING_PATH_TARGETS, n),
                         can_crit=False)
                flight_hit('Phoenix', pyro * PHOENIX_HOST * share * bonus)
            burn.add('A', sp * PHOENIX_BURN_POWER, PHOENIX_BURN_S)
            st['burn_until'] = sim.t + PHOENIX_BURN_S
            after = 0.0
            if pick(1, 'Death Spiral'):
                after = SPIRAL_S
                sim.at(SPIRAL_S, lambda s: [flight_hit('Phoenix (spiral)', pyro * SPIRAL_SHARE * share)
                                            for _ in range(birds)])
            elif pick(1, 'Wild Flight') and pack:
                visits = min(WILD_FLIGHT_VISITS, n - 1)
                after = visits * 6.0 / speed
                sim.at(after, lambda s: [flight_hit('Phoenix (visits)', cross * share, targets=visits, key='visit')
                                         for _ in range(birds)])
            sim.at(after, lands)

        def lands(sim):
            if flock:
                st['flock'] = min(FLOCK_STACKS, (st['flock'] if st['flock_until'] > sim.t else 0) + birds)
                st['flock_until'] = sim.t + FLOCK_S
            if pick(1, 'Homeward Flame'):
                sim.reduce_cooldown('Fire Blast', HOMEWARD_S)
            if pick(2, 'Rebirth'):
                hit = PACK_REBIRTH_AFTER_VISITS if pick(1, 'Wild Flight') else REBIRTH_TARGETS
                rune(sim, 'Rebirth', pyro * REBIRTH_SHARE, 'fire', targets=min(hit, n) if pack else 1)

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
            pyro = st['ember'] * sim.spell_land()            # a missed Fire Blast releases nothing
            st['ember'] = None
            release(pyro)

    def scorch(sim):
        core(sim, 'Scorch', power(sim, D.effect(SCORCH, 0), D.coefficient(SCORCH)), 'fire')
        if pick(1, 'Hot Pursuit') and st['ember'] is not None and st['ember_until'] > sim.t:
            sim.apply('Hot Pursuit', HOT_PURSUIT_S)

    def pyro_cast():
        cast = D.cast_time(PYROBLAST)
        if st['flock_until'] > sim.t and st['flock']:
            cast *= 1.0 - FLOCK_STEP * st['flock']
        st['flock'], st['flock_until'] = 0, 0.0              # spent by the cast (:13202 AfterCast)
        return cast

    def rotation(sim):
        ember = st['ember'] is not None and st['ember_until'] > sim.t + 1e-9
        if strategy == 'flamestrike' and st['fs'] <= sim.t + 1e-9:
            def fs(sim):
                st['fs'] = flamestrike(sim, n)
            return lambda: sim.use('Flamestrike', fs, cast=D.cast_time(FLAMESTRIKE))
        if sim.ready('Fire Blast') and (not rune_on or ember):
            if pick(1, 'Hot Pursuit') and ember and not sim.aura('Hot Pursuit'):
                return lambda: sim.use('Scorch', scorch, cast=D.cast_time(SCORCH))
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if rune_on and not ember:
            cast = sim.hasted(pyro_cast_preview())
            if sim.cooldown_left('Fire Blast') <= cast + sim.gcd():
                return lambda: sim.use('Pyroblast', pyroblast, cast=pyro_cast())
        return lambda: sim.use('Scorch', scorch, cast=D.cast_time(SCORCH))

    def pyro_cast_preview():
        cast = D.cast_time(PYROBLAST)
        if st['flock_until'] > sim.t and st['flock']:
            cast *= 1.0 - FLOCK_STEP * st['flock']
        return cast

    sim.run(rotation)
