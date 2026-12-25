"""Rune of the Stormbound Conduit (23), its rework (rune-rework/23_StormboundConduit.md), reworked again on
2026-12-25 (shaman-runes, drafts/stormbound-conduit.md): "store the storm, release it in one Earth Shock",
Fulmination the centre, Stormstrike the melee way in; three choices a slot.

The code: src/runes.cpp ConduitPower, AddCharges, ConduitCast, ConduitHit, ConduitStormstrike, Fulminate,
LoosenBalls / BallTick; constants at the StormModifier enum (the numbers here are the server's, by the same names).

Played either way (profiles.HYBRID_PLAYED_AS): the caster sheet (Lightning Shield up, Chain Lightning on cooldown,
Earth Shock held for a number of charges, Lightning Bolt as filler) and the melee sheet (the same, plus auto attacks
and Stormstrike on cooldown; whether to hard-cast Lightning Bolt and Chain Lightning between swings is tried both ways,
as each Earth Shock threshold is, and the best played). Its score is the two sheets' mean.

The rune:
- Charges: Lightning Shield's 3 and up to 6 more (9). Lightning Bolt 1 (2 if instant), Chain Lightning 1 for each
  enemy it hits, Stormstrike 3.
- Fulmination: Earth Shock releases every charge above 3 at its target, FULM_POWER of power each, the whole strike
  FULM_STEP more for each charge released. Full Charge: at 9, the next Earth Shock is free and its Fulmination 50%
  stronger.

Approximations:
- Charges are expected values (fractions: a miss, Maelstrom Conduit's crit), 3 (Lightning Shield's own) to 9 (12).
- The shield is never struck. Earth Shock's release always lands (ConduitHit on a landed hit: scaled by the chance).
- Pack: 5 clumped. Ball Lightning's orbs reach their enemy 1 sec after the Fulmination and each bursts on every other
  enemy (all clumped within 8 yards), never Fulmination's target; at most one orb for each other enemy. Chain
  Fulmination's strikes reach every other.
- Melee: a hard cast holds the next swing until it ends (no swing during a cast). Stormstrike's 20% Nature debuff is
  not modelled (in the baseline neither). No Windfury, no Maelstrom Weapon.
- Rune power: Fulmination (Chain Fulmination's and Reflux's strikes too) and Ball Lightning: rune strikes (doubled,
  crit, always hit). The Hero's own spells and swings 1.3 (engine).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 23, 'Stormbound Conduit', 'damage', 'dixecups'
# Three choices a slot (2026-12-25): the pack, one enemy, how it plays.
SLOTS = [
    ['Chain Fulmination', 'Ball Lightning', 'Forked Conduit'],
    ['Overflow', 'Galvanize', 'Maelstrom Conduit'],
    ['Static Surge', 'Reflux', 'Grounded Current'],
]

# runes.cpp CONDUIT_KEPT, CONDUIT_MOST, OVERFLOW_MOST; BOLT_CHARGES, CHAIN_CHARGES (a hit), STORMSTRIKE_CHARGES.
CONDUIT_KEPT, CONDUIT_MOST, OVERFLOW_MOST = 3, 9, 12
BOLT_CHARGES, CHAIN_CHARGES, STORMSTRIKE_CHARGES = 1, 1, 3
FULM_POWER, FULM_STEP, FULL_CHARGE = 0.32, 0.1, 1.5           # FULMINATION_POWER, FULMINATION_STEP, FULL_CHARGE
# Slot 1, the pack: Chain Fulmination (CHAIN_FULMINATION_SHARE of the strike to every other enemy within 10 yards);
# Ball Lightning (an orb for every BALL_CHARGES charges released, each bursting for BALL_BURST of power on every enemy
# within 8 yards of the enemy it reaches but Fulmination's target); Forked Conduit (Chain Lightning FORKED_JUMPS more
# enemies, each a charge like the rest, and each enemy it jumps to struck for FORKED_ARC of power: Stormbound Arc).
CHAIN_FULMINATION_SHARE = 0.35
BALL_CHARGES, BALL_BURST, BALL_FLIGHT = 3, 0.85, 1.0     # BALL_BURST 1.0, 1.1, 0.94, 0.85 since 2026-12-26 (PINNED)
FORKED_JUMPS, FORKED_ARC = 2, 2.0
# Slot 2, one enemy: Overflow (12 charges, Full Charge OVERFLOW_FULL); Galvanize (GALVANIZE_PCT more Nature damage a
# charge over 3); Maelstrom Conduit (a bolt MAELSTROM_CONDUIT_CHARGES, a crit one more).
OVERFLOW_FULL = 1.6
GALVANIZE_PCT = 0.04       # runes.cpp GALVANIZE_PCT: 4 (93248's effect; 5 before the re-solve: 7% over the slot)
MAELSTROM_CONDUIT_CHARGES, MAELSTROM_CONDUIT_CRIT_CHARGES = 2, 1
# Slot 3, how it plays: Static Surge (STATIC_SURGE_CHARGES or more released: the next Lightning Bolt instant); Reflux
# (a charge past full strikes at once, REFLUX_POWER); Grounded Current (Stormstrike GROUNDED_CHARGES instead of 3;
# the draft's "Lightning Bolt and Chain Lightning a charge less" dropped: the melee sheet hard-casts bolts between
# swings, and with it the option lost 20% there, a trap).
STATIC_SURGE_CHARGES, STATIC_SURGE_SECONDS = 5, 10.0           # 93247's duration
REFLUX_POWER = 0.5
GROUNDED_CHARGES = 5

LIGHTNING_BOLT, CHAIN_LIGHTNING = D.rank_at(403), D.rank_at(421)
EARTH_SHOCK, LIGHTNING_SHIELD = D.rank_at(8042), D.rank_at(324)
STORMSTRIKE, STORMSTRIKE_HIT = D.rank_at(17364), 32175
THRESHOLDS = (0, 4, 6, 7, 8, 9, 10, 12)


def melee_sheet(profile):
    """The melee sheet (its attack power the higher): Stormstrike and swings in the rotation."""
    return profile.attack_power > profile.spell_power


def _play(sim, picks, threshold, casts):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    p, n = sim.p, sim.target.count
    sp = p.spell_power
    power = max(sp, p.attack_power)
    melee = melee_sheet(p)
    most = OVERFLOW_MOST if has('Overflow') else CONDUIT_MOST
    land = sim.spell_land()
    st = sim.state
    st.update(charges=0.0, full=False, cast_until=-1.0)

    def strike(source, amount, targets=1):
        if amount > 0 and targets > 0:
            return sim.hit(source, amount, 'nature', 'spell', targets=targets, landed=1.0, rune=True)
        return 0.0

    def galvanize():
        if not has('Galvanize'):
            return 1.0
        return 1.0 + GALVANIZE_PCT * max(0.0, st['charges'] - CONDUIT_KEPT)

    def add(count):
        """AddCharges: up to the most; Reflux, each past full at the target."""
        if not rune or st['charges'] <= 0 or count <= 0:
            return
        room = most - st['charges']
        if has('Reflux') and count > room:
            strike('Reflux', power * REFLUX_POWER * (count - max(0.0, room)) * galvanize())
        st['charges'] = min(most, st['charges'] + count)
        if st['charges'] >= most - 1e-9:
            st['full'] = True

    def shield(sim):
        st['charges'] = float(D.row(LIGHTNING_SHIELD)[36])        # its 3 charges (ProcCharges)

    def bolt(sim, instant):
        c = MAELSTROM_CONDUIT_CHARGES if has('Maelstrom Conduit') else BOLT_CHARGES
        add(c * (2 if instant else 1) * land)
        sim.hit('Lightning Bolt', (D.effect(LIGHTNING_BOLT, 0) + D.coefficient(LIGHTNING_BOLT) * sp) * galvanize(),
                'nature', 'spell')
        if rune and has('Maelstrom Conduit'):
            add(MAELSTROM_CONDUIT_CRIT_CHARGES * sim.p.spell_crit * land)   # a critical bolt: a charge more

    def chain(sim):
        jumps = D.row(CHAIN_LIGHTNING)[D.E['ChainTarget']] + (FORKED_JUMPS if has('Forked Conduit') else 0)
        hits = min(n, jumps)
        mult = D._float(D.row(CHAIN_LIGHTNING)[D.E['DamageMultiplier']])
        base = (D.effect(CHAIN_LIGHTNING, 0) + D.coefficient(CHAIN_LIGHTNING) * sp) * galvanize()
        for i in range(hits):
            sim.hit('Chain Lightning', base * mult ** i, 'nature', 'spell')
        if has('Forked Conduit') and hits > 1:
            strike('Stormbound Arc', power * FORKED_ARC * galvanize(), targets=hits - 1)
        add(CHAIN_CHARGES * hits * land)                  # a charge for each enemy it hits

    def balls(released, hit):
        """Ball Lightning: an orb for every 3 released, each to another enemy, bursting on all but the target."""
        orbs = min(int(released + 1e-9) // BALL_CHARGES, n - 1)
        if orbs > 0:
            burst = power * BALL_BURST * galvanize()
            sim.at(BALL_FLIGHT, lambda s: strike('Ball Lightning', burst * orbs, targets=n - 1))

    def fulminate(sim):
        released = max(0.0, st['charges'] - CONDUIT_KEPT)
        if released <= 0:
            return
        full = st['full']
        full_more = (OVERFLOW_FULL if has('Overflow') else FULL_CHARGE) if full else 1.0
        hit = power * FULM_POWER * released * (1.0 + FULM_STEP * released) * full_more
        hit *= galvanize() * land
        strike('Fulmination', hit)
        if has('Chain Fulmination') and n > 1:
            strike('Chain Fulmination', hit * CHAIN_FULMINATION_SHARE, targets=n - 1)
        if has('Ball Lightning') and n > 1:
            balls(released, hit)
        st['charges'], st['full'] = float(CONDUIT_KEPT), False
        if has('Static Surge') and released >= STATIC_SURGE_CHARGES - 1e-9:
            sim.apply('Static Surge', STATIC_SURGE_SECONDS)

    def earth_shock(sim):
        sim.hit('Earth Shock', (D.effect(EARTH_SHOCK, 1) + D.coefficient(EARTH_SHOCK) * sp) * galvanize(),
                'nature', 'spell')
        if rune:
            fulminate(sim)

    def stormstrike(sim):
        sim.hit('Stormstrike', sim.weapon() * D.effect(STORMSTRIKE_HIT, 0), 'physical', 'melee')
        if rune:
            add((GROUNDED_CHARGES if has('Grounded Current') else STORMSTRIKE_CHARGES) * sim.melee_land(True))

    def swing(sim):
        """Auto attacks (melee sheet): a swing due during a cast waits for its end."""
        if st['cast_until'] > sim.t + 1e-9:
            sim.at(st['cast_until'] - sim.t, swing)
            return
        sim.hit('Auto attack', sim.weapon(), 'physical', 'auto')
        sim.at(sim.hasted(p.weapon[2]), swing)

    if melee:
        sim.at(0.0, swing)

    shock_cd = D.cooldown(EARTH_SHOCK)
    cl_cd = D.cooldown(CHAIN_LIGHTNING)
    ss_cd = D.cooldown(STORMSTRIKE)

    def casting(name, effect, cast, cooldown=0.0):
        st['cast_until'] = sim.t + sim.hasted(cast)
        return sim.use(name, effect, cast=cast, cooldown=cooldown)

    def rotation(sim):
        if not st.get('shielded'):
            st['shielded'] = True
            return lambda: sim.use('Lightning Shield', shield)
        if melee and sim.ready('Stormstrike'):
            return lambda: sim.use('Stormstrike', stormstrike, cooldown=ss_cd)
        if sim.ready('Earth Shock') and (not rune or st['charges'] >= min(threshold, most) - 1e-9):
            return lambda: sim.use('Earth Shock', earth_shock, cooldown=shock_cd)
        instant = rune and sim.aura('Static Surge') is not None
        if instant:
            sim.remove('Static Surge')
            return lambda: sim.use('Lightning Bolt', lambda s: bolt(s, True))
        if not casts:
            return None
        if sim.ready('Chain Lightning'):
            return lambda: casting('Chain Lightning', chain, D.cast_time(CHAIN_LIGHTNING), cl_cd)
        return lambda: casting('Lightning Bolt', lambda s: bolt(s, False), D.cast_time(LIGHTNING_BOLT))

    sim.run(rotation)


def simulate(sim, picks):
    """The best play: each Earth Shock threshold, and on the melee sheet with and without hard casts."""
    modes = (True, False) if melee_sheet(sim.p) else (True,)
    thresholds = THRESHOLDS if picks is not None else (0,)
    best, value = (0, True), -1.0
    for casts in modes:
        for threshold in thresholds:
            trial = Sim(sim.p, sim.target, sim.duration)
            trial.kit_sources, trial.rune_scale = sim.kit_sources, sim.rune_scale
            trial.amplify, trial.kit_bonus = sim.amplify, sim.kit_bonus
            _play(trial, picks, threshold, casts)
            total = sum(trial.damage.values())
            if total > value + 1e-6:
                best, value = (threshold, casts), total
    _play(sim, picks, *best)
    sim.state['threshold'], sim.state['casts'] = best
