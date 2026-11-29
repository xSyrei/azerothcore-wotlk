"""Rune of the Stormbound Conduit (23), damage: src/runes.cpp ConduitPower, AddCharges, ConduitCast, ConduitBolt,
Fulminate, LoosenBall / BallTick, ConduitTick, ConduitHit (runes.cpp:9936-10227; constants at runes.cpp:882-922).

Played on Dixecups (the coordinator's pick: a hybrid, 1797 spell power, 1028 attack power): the rune is "a caster's
rune, a hybrid's through Maelstrom Weapon" (runes.cpp:891) and its power is the higher of Nature spell power and attack
power (his spell power). He plays its caster loop from range: Lightning Bolt, Chain Lightning, Earth Shock. With no
Maelstrom Weapon (a talent he lacks) and no melee swings while casting, Maelstrom Conduit and Charged Blades do nothing.

The kit: Lightning Shield up (cast at the start), Chain Lightning on cooldown, Earth Shock (the shock, 6 sec), Lightning
Bolt as filler (2.5 sec cast, hasted). Baseline: Earth Shock on cooldown. With the rune, Earth Shock (or Storm Lance)
waits for a number of charges: the module tries several thresholds (every one a fresh run) and plays the best, as a
good player would (Static Field wants 6 held).

Approximations:
- Charges are expected values (fractions: Overload's 25%, a miss's), held from 3 (Lightning Shield's own) to 9 (12).
  The shield is never struck: Reflux (struck at a full shield) never fires, no charge is lost to a blow.
- Earth Shock's release follows its hit (ConduitHit runs on a landed hit); modelled as always releasing.
- The pack: 5 enemies clumped (every other one within 10 yards of the target, 8 of the orb's burst); Storm Lance's
  line (2 yards either side, runes.cpp:915) through 3 of them. The Hero casts from 20 yards: Ball Lightning's orb
  (7 yards a second from 1.5 yards out, reaching 2 yards plus the target's reach) zaps at 1.5 and 2.0 sec and
  bursts at 2.14 sec.
- Ball Lightning's burst on its victim counts as Lightning Bolt (StrikeAs) and ConduitHit lets it through
  (spell_titan_rune_extended_hit): the Conduit's arc, 30% of that hit, to another enemy. Overload and Forked Conduit
  share its slot: never with it.
- Storm Lance: its lance is all its damage (the released charges add none, runes.cpp:10061-10078); Chain Fulmination
  arcs half the lance's hit.
- Maelstrom Conduit, Charged Blades (melee swings), Shared Current (the Stormreaver) and Thunderstorm Release (a
  knockback and slow) do nothing for this caster; Full Charge's free Earth Shock is mana.
- Galvanize: 2% Nature damage done a charge over 3 (93248) on Lightning Bolt, Chain Lightning, Earth Shock, and the
  rune's strikes that take modifiers (Fulmination, Ball Lightning, Storm Lance) and Static Field (ConduitPower with
  bonuses); the arc (no caster modifiers) takes it through the bolt's hit.
- The players' 1.3x on their own damage (rune_power.cpp PLAYER_DAMAGE_POWER) is not in the engine.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 23, 'Stormbound Conduit', 'damage', 'dixecups'
SLOTS = [
    ['Ball Lightning', 'Overload', 'Forked Conduit', 'Supercharge', 'Maelstrom Conduit'],
    ['Static Field', 'Reflux', 'Shared Current', 'Galvanize', 'Charged Blades'],
    ['Storm Lance', 'Chain Fulmination', 'Thunderstorm Release', 'Overflow', 'Static Surge'],
]

CONDUIT_KEPT, CONDUIT_MOST, OVERFLOW_MOST = 3, 9, 12          # runes.cpp:897
FULMINATION_POWER, CONDUIT_ARC = 0.25, 0.3                     # runes.cpp:898
BALL_ZAP, BALL_BURST, BALL_CHARGES = 0.1, 0.6, 2               # runes.cpp:910, 918
OVERLOAD_CHANCE, OVERLOAD_SHARE, FORKED_ARC = 0.25, 0.5, 0.4   # runes.cpp:911
STATIC_FIELD_POWER, STATIC_FIELD_EVERY, STATIC_FIELD_CHARGES = 0.3, 2.0, 6   # runes.cpp:912, 917, 918
GALVANIZE_PCT = 0.02                                           # runes.cpp:913
LANCE_POWER, LANCE_A_CHARGE = 0.3, 0.1                         # runes.cpp:913
CHAIN_FULMINATION_SHARE, CHAIN_FULMINATION_ARCS = 0.5, 2       # runes.cpp:915, 919
SUPERCHARGE_CHARGES, STATIC_SURGE_CHARGES = 2, 5               # runes.cpp:918
LANCE_HITS = 3                                                 # of the pack, in its line (approximation)
BALL_ZAPS_AT, BALL_BURST_AT = (1.5, 2.0), 2.14                 # from 20 yards (approximation)
STATIC_SURGE_SECONDS = 10.0                                    # 93247's duration

LIGHTNING_BOLT, CHAIN_LIGHTNING = D.rank_at(403), D.rank_at(421)
EARTH_SHOCK, LIGHTNING_SHIELD = D.rank_at(8042), D.rank_at(324)
BALL_LIGHTNING, STORM_LANCE = 93241, 93244
THRESHOLDS = (0, 4, 6, 7, 8, 9, 10, 12)


def _play(sim, picks, threshold):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    sp = p.spell_power
    power = max(sp, p.attack_power)                                # ConduitPower (Nature spell power: all of it)
    most = OVERFLOW_MOST if pick(2, 'Overflow') else CONDUIT_MOST
    st = sim.state
    st.update(charges=0.0, field_at=-99.0)

    def galvanize():
        if not pick(1, 'Galvanize'):
            return 1.0
        return 1.0 + GALVANIZE_PCT * max(0.0, st['charges'] - CONDUIT_KEPT)

    def add(count):
        if rune and st['charges'] > 0:
            st['charges'] = min(most, st['charges'] + count)
            field(sim)

    def field(sim):
        """Static Field: a zap when 2 sec have passed and 6 are held (its timer runs on meanwhile)."""
        if pick(1, 'Static Field') and st['charges'] >= STATIC_FIELD_CHARGES - 1e-9 \
                and sim.t - st['field_at'] >= STATIC_FIELD_EVERY - 1e-9:
            st['field_at'] = sim.t
            sim.hit('Static Field', power * STATIC_FIELD_POWER * galvanize(), 'nature', 'spell', landed=1.0, rune=True)

    def shield(sim):
        st['charges'] = float(D.row(LIGHTNING_SHIELD)[36])        # its 3 charges (ProcCharges)

    def bolt(sim, instant):
        add(2 if instant else 1)                                   # ConduitCast (AfterCast): before the hit
        base = D.effect(LIGHTNING_BOLT, 0) + D.coefficient(LIGHTNING_BOLT) * sp
        hit = sim.hit('Lightning Bolt', base * galvanize(), 'nature', 'spell')
        if not rune:
            return
        if n > 1:
            forked = pick(0, 'Forked Conduit')
            sim.hit('Stormbound Arc', hit * (FORKED_ARC if forked else CONDUIT_ARC), 'nature', 'spell',
                    targets=min(n - 1, 2 if forked else 1), landed=1.0, rune=True)
        if pick(0, 'Overload'):
            sim.hit('Overload', hit * OVERLOAD_SHARE * OVERLOAD_CHANCE, 'nature', 'spell', landed=1.0, rune=True)
            add(OVERLOAD_CHANCE)

    def ball(sim, instant):
        add(BALL_CHARGES * (2 if instant else 1))
        orb = max(power, D.effect(LIGHTNING_BOLT, 0))              # max(ConduitPower, RunePower(LB floor)), no bonuses
        for at in BALL_ZAPS_AT:
            sim.at(at, lambda s: s.hit('Ball Lightning (zap)', orb * BALL_ZAP * galvanize(), 'nature', 'spell',
                                       landed=1.0, rune=True))
        def burst(s):
            main = s.hit('Ball Lightning', orb * BALL_BURST * galvanize(), 'nature', 'spell', landed=1.0, rune=True)
            s.hit('Ball Lightning', orb * BALL_BURST * galvanize(), 'nature', 'spell', targets=n - 1, landed=1.0,
                  rune=True)
            if n > 1:                                              # ConduitBolt on the main hit (Lightning Bolt's)
                s.hit('Stormbound Arc', main * CONDUIT_ARC, 'nature', 'spell', landed=1.0, rune=True)
        sim.at(BALL_BURST_AT, burst)

    def chain(sim):
        hits = min(n, D.row(CHAIN_LIGHTNING)[D.E['ChainTarget']])
        mult = D._float(D.row(CHAIN_LIGHTNING)[D.E['DamageMultiplier']])
        base = (D.effect(CHAIN_LIGHTNING, 0) + D.coefficient(CHAIN_LIGHTNING) * sp) * galvanize()
        for i in range(hits):
            sim.hit('Chain Lightning', base * mult ** i, 'nature', 'spell')
        add(hits * sim.spell_land() * (SUPERCHARGE_CHARGES if pick(0, 'Supercharge') else 1))

    def release(sim, lance):
        held = st['charges']
        released = max(0.0, held - CONDUIT_KEPT)
        hit = power * FULMINATION_POWER * released
        struck = 1
        if lance:
            struck = min(n, LANCE_HITS)
            hit = power * LANCE_POWER * (1.0 + LANCE_A_CHARGE * held)
            sim.hit('Storm Lance', hit * galvanize(), 'nature', 'spell', targets=struck, landed=1.0, rune=True)
        if released <= 0:
            return
        if not lance:
            sim.hit('Fulmination', hit * galvanize(), 'nature', 'spell', landed=1.0, rune=True)
        st['charges'] = float(CONDUIT_KEPT)
        if pick(2, 'Chain Fulmination') and n > struck:
            # ArcTo: the strike takes the Hero's modifiers (Galvanize now gone: 3 held).
            sim.hit('Chain Fulmination', hit * CHAIN_FULMINATION_SHARE * galvanize(), 'nature', 'spell',
                    targets=min(n - struck, CHAIN_FULMINATION_ARCS), landed=1.0, rune=True)
        if pick(2, 'Static Surge') and released >= STATIC_SURGE_CHARGES - 1e-9:
            sim.apply('Static Surge', STATIC_SURGE_SECONDS)

    def earth_shock(sim):
        sim.hit('Earth Shock', (D.effect(EARTH_SHOCK, 1) + D.coefficient(EARTH_SHOCK) * sp) * galvanize(),
                'nature', 'spell')
        if rune:
            release(sim, False)

    if pick(1, 'Static Field'):
        sim.every(0.5, field)

    shock_cd = D.cooldown(EARTH_SHOCK)
    cl_cd = D.cooldown(CHAIN_LIGHTNING)

    def rotation(sim):
        if not sim.state.get('shielded'):
            sim.state['shielded'] = True
            return lambda: sim.use('Lightning Shield', shield)
        if sim.ready('Chain Lightning'):
            return lambda: sim.use('Chain Lightning', chain, cast=D.cast_time(CHAIN_LIGHTNING), cooldown=cl_cd)
        if sim.ready('Earth Shock') and (not rune or st['charges'] >= min(threshold, most) - 1e-9):
            if pick(2, 'Storm Lance'):
                # Storm Lance in Earth Shock's place (its cast counted, and its cooldown kept, as Earth Shock's).
                return lambda: sim.use('Earth Shock', lambda s: release(s, True), cooldown=D.cooldown(STORM_LANCE))
            return lambda: sim.use('Earth Shock', earth_shock, cooldown=shock_cd)
        instant = rune and sim.aura('Static Surge') is not None
        if instant:
            sim.remove('Static Surge')
        name, fn = ('Ball Lightning', ball) if pick(0, 'Ball Lightning') else ('Lightning Bolt', bolt)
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
