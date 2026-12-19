"""Rune of the Stormbound Conduit (23), REWORK PROTOTYPE (rune-rework/23_StormboundConduit.md): the shaman's
single-target caster rune, "charge, then dump".

Today's code: src/runes.cpp ConduitPower, AddCharges, ConduitCast, ConduitBolt, Fulminate, LoosenBall / BallTick,
ConduitTick, ConduitHit (runes.cpp:10000-10290; constants at runes.cpp:882-922). This module plays the design in the
doc: constants that differ from runes.cpp are proposals (NEW / CHANGED).

Profile 'healer' (2681 spell power, 23.27% crit, 16% haste), forced: the module's own profile is dixecups.

The Hero: Lightning Shield up, Chain Lightning on cooldown, Earth Shock (6 sec) held for a number of charges (each
threshold tried, the best played), Lightning Bolt as filler. Storm Lance (Earth Shock's place) is cast on cooldown:
it holds the charges.

The rework:
- Fulmination: each charge above 3 released strikes for FULM_POWER of power (25% today), and the whole strike is
  FULM_STEP more for each charge released (NEW: a big dump beats small ones). At full charge (Full Charge) the next
  Earth Shock is free and its Fulmination 25% stronger (NEW).
- Storm Lance (CHANGED): spends no charges; its lance is LANCE_BASE + LANCE_A_CHARGE for each charge held.

Approximations:
- Charges are expected values (fractions: Overload's chance, a miss), 3 (Lightning Shield's own) to 9 (12).
- The shield is never struck. Earth Shock's release always lands (ConduitHit on a landed hit: scaled by the chance).
- Pack: 5 clumped; Storm Lance's line through 3; Ball Lightning from 20 yards: zaps at 1.5 and 2.0 sec, bursts at
  2.14 sec. Chain Fulmination's arcs reach 2 more.
- Rune power: Fulmination, Ball Lightning, the arc, Overload, Static Field, Storm Lance, Aftershock, Reflux: rune
  strikes (doubled, crit, always hit). The Hero's own spells 1.3 (engine).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 23, 'Stormbound Conduit', 'damage', 'dixecups'
SLOTS = [
    ['Ball Lightning', 'Overload', 'Forked Conduit', 'Supercharge', 'Maelstrom Conduit'],
    ['Static Field', 'Reflux', 'Lightning Rod', 'Galvanize', 'Storm Battery'],
    ['Storm Lance', 'Chain Fulmination', 'Aftershock', 'Overflow', 'Static Surge'],
]

CONDUIT_KEPT, CONDUIT_MOST, OVERFLOW_MOST = 3, 9, 12          # runes.cpp:897
CONDUIT_ARC = 0.2                                              # CHANGED (30% today, runes.cpp:898)
CL_CHARGES = 2                                                 # CHANGED: Chain Lightning 2 (one an enemy today)
FULM_POWER, FULM_STEP, FULL_CHARGE = 0.25, 0.08, 1.5            # CHANGED (25%, none, none today)
BALL_ZAP, BALL_BURST, BALL_CHARGES = 0.1, 0.38, 2              # CHANGED burst (60% today); runes.cpp:910, 918
BALL_OTHERS = 0.5                                              # CHANGED: the burst's others half of it (all today)
OVERFLOW_FULL = 1.75                                           # CHANGED: Overflow, Full Charge's 50% (25%)
LANCE_OTHERS = 0.25                                            # CHANGED: Storm Lance's others in the line, 25%
OVERLOAD_CHANCE, OVERLOAD_SHARE = 0.25, 0.5                    # runes.cpp:911
FORKED_ARC, FORKED_BOLT = 0.4, 1.2                             # CHANGED: Forked Conduit, Lightning Bolt 10% more
SUPERCHARGE_CHARGES = 1                                        # CHANGED: Supercharge, 1 more an enemy hit
MAELSTROM_BOLT_CHARGES = 2                                     # CHANGED: Maelstrom Conduit, a bolt adds 2
MAELSTROM_CRIT_CHARGES = 1                                     # own-kit: and 1 more when it crits (no stacks)
STATIC_FIELD_POWER, STATIC_FIELD_EVERY, STATIC_FIELD_CHARGES = 0.3, 2.0, 6   # runes.cpp:912, 917, 918
REFLUX_POWER = 0.4                                             # CHANGED: a charge past full, released at once
ROD_SEC, ROD_CHARGES = 6.0, 1                                  # NEW: Lightning Rod
GALVANIZE_PCT = 0.03                                           # CHANGED (2% today)
BATTERY_EVERY = 3.0                                            # NEW: Storm Battery, a charge every 3 sec
LANCE_BASE, LANCE_A_CHARGE, LANCE_HITS = 0.2, 0.1, 3           # CHANGED (30% + 10% of it a charge today)
CHAIN_FULMINATION_SHARE, CHAIN_FULMINATION_ARCS, CHAIN_BONUS = 0.3, 1000, 1.2    # CHANGED: 20% more on its target
AFTERSHOCK_SHARE, AFTERSHOCK_SEC = 0.4, 6.0                    # NEW (replaces Thunderstorm Release)
STATIC_SURGE_CHARGES, STATIC_SURGE_SECONDS = 5, 10.0           # runes.cpp:918; 93247's duration
BALL_ZAPS_AT, BALL_BURST_AT = (1.5, 2.0), 2.14

LIGHTNING_BOLT, CHAIN_LIGHTNING = D.rank_at(403), D.rank_at(421)
EARTH_SHOCK, LIGHTNING_SHIELD = D.rank_at(8042), D.rank_at(324)
BALL_LIGHTNING, STORM_LANCE = 93241, 93244
THRESHOLDS = (0, 4, 6, 7, 8, 9, 10, 12)


def _play(sim, picks, threshold):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    p, n = sim.p, sim.target.count
    sp = p.spell_power
    power = max(sp, p.attack_power)
    most = OVERFLOW_MOST if has('Overflow') else CONDUIT_MOST
    land = sim.spell_land()
    st = sim.state
    st.update(charges=0.0, field_at=-99.0, full=False)

    def strike(source, amount, targets=1):
        if amount > 0 and targets > 0:
            return sim.hit(source, amount, 'nature', 'spell', targets=targets, landed=1.0, rune=True)
        return 0.0

    def galvanize():
        if not has('Galvanize'):
            return 1.0
        return 1.0 + GALVANIZE_PCT * max(0.0, st['charges'] - CONDUIT_KEPT)

    def add(count):
        if not rune or st['charges'] <= 0 or count <= 0:
            return
        room = most - st['charges']
        if has('Reflux') and count > room:
            strike('Reflux', power * REFLUX_POWER * (count - max(0.0, room)) * galvanize())
        st['charges'] = min(most, st['charges'] + count)
        if st['charges'] >= most - 1e-9:
            st['full'] = True
        field(sim)

    def field(sim):
        if has('Static Field') and st['charges'] >= STATIC_FIELD_CHARGES - 1e-9 \
                and sim.t - st['field_at'] >= STATIC_FIELD_EVERY - 1e-9:
            st['field_at'] = sim.t
            strike('Static Field', power * STATIC_FIELD_POWER * galvanize())

    def shield(sim):
        st['charges'] = float(D.row(LIGHTNING_SHIELD)[36])        # its 3 charges (ProcCharges)

    def bolt_charges(instant):
        c = MAELSTROM_BOLT_CHARGES if has('Maelstrom Conduit') else 1
        if sim.aura('Lightning Rod'):
            c += ROD_CHARGES
        return c * (2 if instant else 1)

    def bolt(sim, instant):
        add(bolt_charges(instant) * land)
        base = (D.effect(LIGHTNING_BOLT, 0) + D.coefficient(LIGHTNING_BOLT) * sp) * galvanize()
        if has('Forked Conduit'):
            base *= FORKED_BOLT
        hit = sim.hit('Lightning Bolt', base, 'nature', 'spell')
        if not rune:
            return
        if has('Maelstrom Conduit'):
            add(MAELSTROM_CRIT_CHARGES * sim.p.spell_crit * land)   # a critical bolt: a charge more
        if n > 1:
            forked = has('Forked Conduit')
            strike('Stormbound Arc', hit * (FORKED_ARC if forked else CONDUIT_ARC),
                   targets=min(n - 1, 1000 if forked else 1))
        if has('Overload'):
            strike('Overload', hit * OVERLOAD_SHARE * OVERLOAD_CHANCE)
            add(OVERLOAD_CHANCE)

    def ball(sim, instant):
        add(BALL_CHARGES * (2 if instant else 1) + (ROD_CHARGES * (2 if instant else 1) if sim.aura('Lightning Rod')
                                                    else 0))
        orb = max(power, D.effect(LIGHTNING_BOLT, 0))
        for at in BALL_ZAPS_AT:
            sim.at(at, lambda s: strike('Ball Lightning (zap)', orb * BALL_ZAP * galvanize()))

        def burst(s):
            main = strike('Ball Lightning', orb * BALL_BURST * galvanize())
            strike('Ball Lightning', orb * BALL_BURST * BALL_OTHERS * galvanize(), targets=n - 1)
            if n > 1:
                strike('Stormbound Arc', main * CONDUIT_ARC)
        sim.at(BALL_BURST_AT, burst)

    def chain(sim):
        hits = min(n, D.row(CHAIN_LIGHTNING)[D.E['ChainTarget']])
        mult = D._float(D.row(CHAIN_LIGHTNING)[D.E['DamageMultiplier']])
        base = (D.effect(CHAIN_LIGHTNING, 0) + D.coefficient(CHAIN_LIGHTNING) * sp) * galvanize()
        for i in range(hits):
            sim.hit('Chain Lightning', base * mult ** i, 'nature', 'spell')
        add((CL_CHARGES + (hits * SUPERCHARGE_CHARGES if has('Supercharge') else 0)) * land)

    def fulminate(sim):
        released = max(0.0, st['charges'] - CONDUIT_KEPT)
        if released <= 0:
            return
        full = st['full']
        full_more = (OVERFLOW_FULL if has('Overflow') else FULL_CHARGE) if full else 1.0
        hit = power * FULM_POWER * released * (1.0 + FULM_STEP * released) * full_more
        hit *= galvanize() * land
        if has('Chain Fulmination'):
            hit *= CHAIN_BONUS
        dealt = strike('Fulmination', hit)
        st['charges'], st['full'] = float(CONDUIT_KEPT), False
        if has('Chain Fulmination') and n > 1:
            strike('Chain Fulmination', hit * CHAIN_FULMINATION_SHARE, targets=min(n - 1, CHAIN_FULMINATION_ARCS))
        if has('Aftershock'):
            # 40% of the Fulmination's damage again over 6 sec (a rune dot: what is left kept, AddDot)
            per = dealt * AFTERSHOCK_SHARE / AFTERSHOCK_SEC / 2.0       # dealt has rune power in it: halve it back
            for i in range(1, int(AFTERSHOCK_SEC) + 1):
                sim.at(float(i), lambda s, a=per: s.hit('Aftershock', a, 'nature', 'dot', rune=True))
        if has('Static Surge') and released >= STATIC_SURGE_CHARGES - 1e-9:
            sim.apply('Static Surge', STATIC_SURGE_SECONDS)

    def earth_shock(sim):
        sim.hit('Earth Shock', (D.effect(EARTH_SHOCK, 1) + D.coefficient(EARTH_SHOCK) * sp) * galvanize(),
                'nature', 'spell')
        if rune:
            if has('Lightning Rod'):
                sim.apply('Lightning Rod', ROD_SEC)
            fulminate(sim)

    def lance(sim):
        held = st['charges']
        hit = power * (LANCE_BASE + LANCE_A_CHARGE * held) * galvanize()
        strike('Storm Lance', hit)
        strike('Storm Lance', hit * LANCE_OTHERS, targets=min(n, LANCE_HITS) - 1)
        if has('Lightning Rod'):
            sim.apply('Lightning Rod', ROD_SEC)

    if has('Static Field'):
        sim.every(0.5, field)
    if has('Storm Battery'):
        sim.every(BATTERY_EVERY, lambda s: add(1.0))

    shock_cd = D.cooldown(EARTH_SHOCK)
    cl_cd = D.cooldown(CHAIN_LIGHTNING)

    def rotation(sim):
        if not st.get('shielded'):
            st['shielded'] = True
            return lambda: sim.use('Lightning Shield', shield)
        if sim.ready('Chain Lightning'):
            return lambda: sim.use('Chain Lightning', chain, cast=D.cast_time(CHAIN_LIGHTNING), cooldown=cl_cd)
        if has('Storm Lance') and sim.ready('Earth Shock'):
            return lambda: sim.use('Storm Lance', lance, cooldown=D.cooldown(STORM_LANCE))
        if sim.ready('Earth Shock') and not has('Storm Lance') and \
                (not rune or st['charges'] >= min(threshold, most) - 1e-9):
            return lambda: sim.use('Earth Shock', earth_shock, cooldown=shock_cd)
        instant = rune and sim.aura('Static Surge') is not None
        if instant:
            sim.remove('Static Surge')
        name, fn = ('Ball Lightning', ball) if has('Ball Lightning') else ('Lightning Bolt', bolt)
        cast = 0.0 if instant else D.cast_time(BALL_LIGHTNING if fn is ball else LIGHTNING_BOLT)
        return lambda: sim.use(name, lambda s: fn(s, instant), cast=cast)

    sim.run(rotation)


def simulate(sim, picks):
    if picks is None:
        return _play(sim, None, 0)
    best, value = 0, -1.0
    for threshold in THRESHOLDS:
        trial = Sim(sim.p, sim.target, sim.duration)
        _play(trial, picks, threshold)
        total = sum(trial.damage.values())
        if total > value + 1e-6:
            best, value = threshold, total
    _play(sim, picks, best)
    sim.state['threshold'] = best
