"""Rune of the Stormbound Conduit (23), its rework (rune-rework/23_StormboundConduit.md): the shaman's
single-target caster rune, "charge, then dump"; three choices a slot since 2026-12-24.

The code: src/runes.cpp ConduitPower, AddCharges, ConduitCast, ConduitBolt, Fulminate, LoosenBall / BallTick,
ConduitTick, ConduitHit; constants at the StormModifier enum (the numbers here are the server's).

Profile 'healer' (2681 spell power, 23.27% crit, 16% haste), forced: the module's own profile is dixecups.

The Hero: Lightning Shield up, Chain Lightning on cooldown, Earth Shock (6 sec) held for a number of charges (each
threshold tried, the best played), Lightning Bolt as filler.

The rune:
- Fulmination: each charge above 3 released strikes for FULM_POWER of power, and the whole strike is FULM_STEP more
  for each charge released (a big dump beats small ones). At full charge (Full Charge) the next Earth Shock is free
  and its Fulmination 50% stronger.

Approximations:
- Charges are expected values (fractions: a miss, Maelstrom Conduit's crit), 3 (Lightning Shield's own) to 9 (12).
- The shield is never struck. Earth Shock's release always lands (ConduitHit on a landed hit: scaled by the chance).
- Pack: 5 clumped; Ball Lightning from 20 yards: zaps at 1.5 and 2.0 sec (the nearest enemy, the target alone
  too), bursts at 2.14 sec on the others. Chain Fulmination's arcs reach every other.
- Rune power: Fulmination, Ball Lightning, the arc, Static Field, Reflux: rune strikes (doubled, crit, always hit).
  The Hero's own spells 1.3 (engine).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 23, 'Stormbound Conduit', 'damage', 'dixecups'
# Three choices a slot (2026-12-24): the pack, one enemy, the build's play (when to spend).
SLOTS = [
    ['Forked Conduit', 'Chain Fulmination', 'Ball Lightning'],
    ['Overflow', 'Maelstrom Conduit', 'Galvanize'],
    ['Static Surge', 'Static Field', 'Reflux'],
]

CONDUIT_KEPT, CONDUIT_MOST, OVERFLOW_MOST = 3, 9, 12
CONDUIT_ARC = 0.2                                              # Lightning Bolt's arc to another enemy
CL_CHARGES = 2                                                 # Chain Lightning, 2 a cast
FULM_POWER, FULM_STEP, FULL_CHARGE = 0.25, 0.08, 1.5
# Slot 1, the pack: Forked Conduit (Lightning Bolt 20% more, arcs 40% to every other); Chain Fulmination (20% more,
# 30% of it to every other within 10 yards); Ball Lightning (every 3rd Lightning Bolt also looses an orb: zaps of
# 10% of power every 0.5 sec, bursting on every other enemy within 8 yards for 65%).
FORKED_ARC, FORKED_BOLT = 0.35, 1.2
CHAIN_FULMINATION_SHARE, CHAIN_FULMINATION_ARCS, CHAIN_BONUS = 0.35, 1000, 1.2
BALL_EVERY, BALL_ZAP, BALL_BURST = 2, 0.1, 1.0
# Slot 2, one enemy: Overflow (12 charges, Full Charge 65% more); Maelstrom Conduit (a bolt 2 charges, a crit one
# more); Galvanize (3% more Nature damage a charge over 3).
OVERFLOW_FULL = 1.65
MAELSTROM_BOLT_CHARGES, MAELSTROM_CRIT_CHARGES = 2, 1
GALVANIZE_PCT = 0.03
# Slot 3, the play: Static Surge (5 or more released: the next Lightning Bolt instant); Static Field (6 charges or
# more: a 30% zap every 2 sec); Reflux (a charge past full released at once, 50%).
STATIC_SURGE_CHARGES, STATIC_SURGE_SECONDS = 5, 10.0           # 93247's duration
STATIC_FIELD_POWER, STATIC_FIELD_EVERY, STATIC_FIELD_CHARGES = 0.3, 2.0, 6
REFLUX_POWER = 0.5
BALL_ZAPS_AT, BALL_BURST_AT = (1.5, 2.0), 2.14

LIGHTNING_BOLT, CHAIN_LIGHTNING = D.rank_at(403), D.rank_at(421)
EARTH_SHOCK, LIGHTNING_SHIELD = D.rank_at(8042), D.rank_at(324)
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
    st.update(charges=0.0, field_at=-99.0, full=False, bolts=0)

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

    def ball():
        """Ball Lightning: every 3rd Lightning Bolt cast also looses the orb (no charges of its own)."""
        st['bolts'] += 1
        if st['bolts'] % BALL_EVERY:
            return
        orb = max(power, D.effect(LIGHTNING_BOLT, 0))
        for at in BALL_ZAPS_AT:
            sim.at(at, lambda s: strike('Ball Lightning (zap)', orb * BALL_ZAP * galvanize()))
        sim.at(BALL_BURST_AT, lambda s: strike('Ball Lightning', orb * BALL_BURST * galvanize(), targets=n - 1))

    def chain(sim):
        hits = min(n, D.row(CHAIN_LIGHTNING)[D.E['ChainTarget']])
        mult = D._float(D.row(CHAIN_LIGHTNING)[D.E['DamageMultiplier']])
        base = (D.effect(CHAIN_LIGHTNING, 0) + D.coefficient(CHAIN_LIGHTNING) * sp) * galvanize()
        for i in range(hits):
            sim.hit('Chain Lightning', base * mult ** i, 'nature', 'spell')
        add(CL_CHARGES * land)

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
        strike('Fulmination', hit)
        st['charges'], st['full'] = float(CONDUIT_KEPT), False
        if has('Chain Fulmination') and n > 1:
            strike('Chain Fulmination', hit * CHAIN_FULMINATION_SHARE, targets=min(n - 1, CHAIN_FULMINATION_ARCS))
        if has('Static Surge') and released >= STATIC_SURGE_CHARGES - 1e-9:
            sim.apply('Static Surge', STATIC_SURGE_SECONDS)

    def earth_shock(sim):
        sim.hit('Earth Shock', (D.effect(EARTH_SHOCK, 1) + D.coefficient(EARTH_SHOCK) * sp) * galvanize(),
                'nature', 'spell')
        if rune:
            fulminate(sim)

    if has('Static Field'):
        sim.every(0.5, field)

    shock_cd = D.cooldown(EARTH_SHOCK)
    cl_cd = D.cooldown(CHAIN_LIGHTNING)

    def rotation(sim):
        if not st.get('shielded'):
            st['shielded'] = True
            return lambda: sim.use('Lightning Shield', shield)
        if sim.ready('Chain Lightning'):
            return lambda: sim.use('Chain Lightning', chain, cast=D.cast_time(CHAIN_LIGHTNING), cooldown=cl_cd)
        if sim.ready('Earth Shock') and (not rune or st['charges'] >= min(threshold, most) - 1e-9):
            return lambda: sim.use('Earth Shock', earth_shock, cooldown=shock_cd)
        instant = rune and sim.aura('Static Surge') is not None
        if instant:
            sim.remove('Static Surge')
        cast = 0.0 if instant else D.cast_time(LIGHTNING_BOLT)

        def cast_bolt(s):
            bolt(s, instant)
            if has('Ball Lightning'):
                ball()
        return lambda: sim.use('Lightning Bolt', cast_bolt, cast=cast)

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
