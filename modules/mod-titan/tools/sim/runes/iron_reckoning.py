"""Rune of Iron Reckoning (54), tank: src/runes.cpp's Iron Reckoning section (RaiseBulwark, IronImpact, IronStrike,
IronAbility, BulwarkEnded, IronAvoided), its redesign of 2026-12-30 (the owner's, and their second pass the same day).

One health payoff, the Iron impact; the rest feeds it Iron, a count. Shield Block raises the Iron Bulwark (12 sec,
10% of maximum health, survival only). Each attack blocked, dodged or parried gives 1 Iron at any time, each Shield
Slam 3 (10 at most). Shield Slam releases the impact on its target and up to 5 others within 8 yards: 6% of maximum
health an Iron on the target, half on the others, as it lands (HealthExact: every multiplier and armor left out),
spending all the Iron, at most once every 6 sec; it heals 1% of maximum health an enemy hit (2 at least). Shield Slam
takes 3 sec off Shield Block.

The Hero tanks as a Warrior: Shield Block on cooldown (stock 60 sec, 100% block chance for 10 sec), Shield Slam,
Shockwave, Revenge, Thunder Clap, Concussion Blow on cooldown, Devastate between; Last Stand and Shield Wall on
cooldown in both runs. The baseline: the same, no rune.

Avoidance, honestly (the attack table, one roll a swing): every enemy swings every 2.0 sec at the Hero's front; a
swing is missed 5%, dodged and parried at the sheet's chances, blocked at the sheet's block chance (Shield Block:
everything left after miss, dodge and parry); expected (fractional) Iron. The control sheet: 25% dodge, 25% parry,
25% block, so 75% of swings give Iron (95% under Shield Block).

Tank model: see red_communion.py (the same block). The pack all within 8 yards of the Hero.
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 54, 'Iron Reckoning', 'tank', 'dixecups'
# Catalog.lua (Rune of Iron Reckoning), the enum IronModifier (runes.cpp:1321-1329): slot * 5 + choice.
SLOTS = [
    ['Last Bastion', 'Commanding Force', 'Wide Reckoning'],
    ['Shielded Advance', 'Wall of Iron', 'Fortified Bulwark'],
    ['Immovable', 'Retaliation', 'Echoing Slam'],
]

# ---- the tank model (shared text across the tank modules) ------------------------------------------------------
INCOMING = engine.TANK_INCOMING_PCT / 100.0
PHYSICAL_SHARE = 0.8
TICK = 0.1
RUNE_SHIELD, RUNE_HEALING = engine.RUNE_SHIELD, engine.RUNE_HEALING
# The Tank Foundation: no NPC crits (5% at a same-level Hero with no defense over the cap; melee x2, spells x1.5).
FOUNDATION = PHYSICAL_SHARE * 0.05 / 1.05 + (1 - PHYSICAL_SHARE) * 0.025 / 1.025
# The pack model is the engine's (engine.TANK_PACK_GROWTH, Sim.tank_incoming): a pack of 5 deals 1.4x a lone
# enemy's, and reductions are scored at that incoming.


class Tank:
    def __init__(self, sim):
        self.sim = sim
        self.hp = sim.p.max_health
        self.rate = sim.tank_incoming()             # share of health a second, raw (the pack model's)
        self.shields = {}           # name -> [left, until, share of the incoming it can take]
        self.reductions = {}        # name -> [fraction of all incoming, until]
        self.missing = 0.0
        self.on_absorb = {}         # name -> fn(amount)
        self.on_gone = {}           # name -> fn() (used up or run out)
        sim.every(TICK, self._tick)

    def reduce(self, name, fraction, seconds, school='all'):
        share = {'all': 1.0, 'physical': PHYSICAL_SHARE, 'magic': 1.0 - PHYSICAL_SHARE}[school]
        self.reductions[name] = [fraction * share, self.sim.t + seconds]

    def shield(self, name, amount, seconds, keep_larger=False, share=1.0):
        """An absorb as it lands (rune power already in), replacing the last of its name; share: the part of the
        incoming its school covers."""
        amount *= self.sim.sustain_planned(name)     # the plan in the shield as it is laid (2026-12-30)
        old = self.shields.get(name)
        if keep_larger and old and old[1] > self.sim.t:
            amount = max(amount, old[0])
        self.shields[name] = [amount, self.sim.t + seconds, share]

    def left(self, name):
        s = self.shields.get(name)
        return s[0] if s and s[1] > self.sim.t else 0.0

    def heal(self, name, amount):
        amount *= self.sim.sustain_planned(name)     # the plan in the heal as it lands
        done = min(amount, self.missing)
        self.missing -= done
        if done > 0:
            self.sim.heal_landed(name, done)

    def _tick(self, sim):
        t = sim.t
        kept = 1.0
        for name, (fraction, until) in list(self.reductions.items()):
            if until <= t - 1e-9:
                del self.reductions[name]
                continue
            sim.reduce(name, fraction, TICK)            # scored at the engine's incoming
            kept *= 1.0 - fraction
        raw = damage = self.rate * self.hp * TICK * kept
        for name, s in sorted(self.shields.items(), key=lambda kv: kv[1][1]):
            if s[1] <= t - 1e-9:
                del self.shields[name]
                if name in self.on_gone:
                    self.on_gone[name]()
                continue
            used = min(s[0], damage, raw * s[2])
            if used > 0:
                s[0] -= used
                damage -= used
                sim.shield_landed(name, used)
                if name in self.on_absorb:
                    self.on_absorb[name](used)
            if s[0] <= 1e-6:
                del self.shields[name]
                if name in self.on_gone:
                    self.on_gone[name]()
        self.missing += damage


def rune_strike(sim, source, amount, school, targets=1, cap=None):
    """A rune strike (tank_runes.cpp Strike: always hits, ignores caster modifiers, rune power doubles it); cap: its
    health-based hit at most that much as it lands (HealthCapped, the 2026-12-30 hotfix)."""
    if targets > 0:
        sim.hit(source, amount, school, 'spell', targets=targets, rune=True, landed=1.0, cap=cap)
# -----------------------------------------------------------------------------------------------------------------

# runes.cpp's constants (the redesign). Heal and shield shares are thirds (rune power triples them).
BULWARK_PCT, BULWARK_SEC = 10.0 / 3.0, 12.0             # the bulwark: 10% of maximum health, 12 sec
PER_IRON, OTHERS_SHARE, OTHERS_MOST = 0.06, 0.5, 5      # the impact: 6% an Iron on the target, half on 5 others
IRON_MOST, RETALIATION_MOST, LAST_BASTION_IRON, SLAM_IRON = 10, 14, 2, 3     # Shield Slam: 3 Iron
IMPACT_EVERY, SLAM_SOONER = 6.0, 3.0                    # once every 6 sec; Shield Slam 3 sec off Shield Block
MEND_PCT, MEND_FLOOR = 1.0 / 3.0, 2                     # 1% an enemy hit, 2 at least (6 at most)
WIDE_SOONER = 1.0                                       # Wide Reckoning: each other enemy 1 sec off Shield Block
IMMOVABLE_MORE, ECHO_SHARE, ECHO_SEC = 1.25, 0.5, 6.0
FORTIFIED_BULWARK, FORTIFIED_SEC = 1.25, 4.0
SHIELDED_ADVANCE_PCT, SHIELDED_ADVANCE_SEC = 1.0 / 3.0, 4.0
WALL_OF_IRON_PCT, WALL_OF_IRON_LOW, WALL_OF_IRON_BELOW = 1.0 / 3.0, 2.0 / 3.0, 0.35
LAST_BASTION_BELOW = 0.5
COMMANDING_LESS, COMMANDING_SEC = 0.10, 6.0
# The attack table (see above): every enemy swings every 2.0 sec; 5% missed.
SWING, MISS = 2.0, 0.05

SHIELD_BLOCK, SHIELD_SLAM, REVENGE = D.rank_at(2565), D.rank_at(23922), D.rank_at(6572)
DEVASTATE, THUNDER_CLAP, SHOCKWAVE = D.rank_at(20243), D.rank_at(6343), D.rank_at(46968)
CONCUSSION_BLOW, LAST_STAND, SHIELD_WALL = D.rank_at(12809), D.rank_at(12975), D.rank_at(871)
LAST_STAND_SEC = 20.0                                   # Last Stand's 12976: 20 sec


def avoid_share(p, shield_block):
    """The share of an enemy's swings the Hero blocks, dodges or parries (one roll: miss, dodge, parry, then block;
    Shield Block: everything left after miss, dodge and parry is blocked)."""
    left = max(0.0, 1.0 - MISS - p.dodge - p.parry)
    return p.dodge + p.parry + (left if shield_block else min(p.block, left))


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    tank = Tank(sim)
    ap = sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(until=-1e9, iron=0.0, impact_at=-1e9, echo=0.0, echo_until=-1e9, block_until=-1e9,
              last_stand_until=-1e9, wall_until=-1e9, iron_gained=0.0, impacts=0)
    immovable = pick(2, 'Immovable')
    most = RETALIATION_MOST if pick(2, 'Retaliation') else IRON_MOST
    bulwark_sec = BULWARK_SEC + (FORTIFIED_SEC if pick(1, 'Fortified Bulwark') else 0.0)
    struck_n = min(n, 1 + OTHERS_MOST)

    def in_bulwark():
        return sim.t < st['until'] and tank.left('Iron Bulwark') > 0

    def below(share):
        return tank.missing > tank.hp * (1.0 - share)

    def gain(iron):
        gained = min(most - st['iron'], iron)
        st['iron'] += gained
        st['iron_gained'] += gained

    def block_tick(sim):                        # IronAvoided: Iron from blocks, dodges and parries, at any time
        if not rune:
            return
        avoided = n / SWING * avoid_share(sim.p, sim.t < st['block_until']) * 0.5     # this half second
        gain(avoided * (LAST_BASTION_IRON if pick(0, 'Last Bastion') and below(LAST_BASTION_BELOW) else 1))

    sim.every(0.5, block_tick, first=0.5)

    def strike(iron, more):
        """IronStrike: iron's worth on the target and the others, exact."""
        others = struck_n - 1
        share = PER_IRON * iron * more
        sim.hit('Iron Impact', tank.hp * share, 'physical', exact=True)
        if others:
            other = share if pick(0, 'Wide Reckoning') else share * OTHERS_SHARE
            sim.hit('Iron Impact', tank.hp * other, 'physical', targets=others, exact=True)
            if pick(0, 'Wide Reckoning'):
                sim.reduce_cooldown('Shield Block', WIDE_SOONER * others)
        if pick(0, 'Commanding Force'):
            tank.reduce('Commanding Force', COMMANDING_LESS, COMMANDING_SEC)

    def impact(more):
        """IronImpact: all the Iron, once every 6 sec; heals; Echoing Slam's window."""
        if st['iron'] <= 1e-9 or sim.t - st['impact_at'] < IMPACT_EVERY - 1e-9:
            return
        iron, st['iron'] = st['iron'], 0.0
        st['impact_at'] = sim.t
        st['impacts'] += 1
        strike(iron, more)
        pct = MEND_PCT * max(struck_n, MEND_FLOOR)
        if pick(1, 'Wall of Iron'):
            pct += WALL_OF_IRON_LOW if below(WALL_OF_IRON_BELOW) else WALL_OF_IRON_PCT
        tank.heal('Iron Mending', tank.hp * pct * more / 100.0 * RUNE_HEALING)
        if pick(2, 'Echoing Slam'):
            st['echo'], st['echo_until'] = iron * more * ECHO_SHARE, sim.t + ECHO_SEC

    def bulwark_ended():
        """BulwarkEnded: Immovable's impact as the bulwark goes (used up, run out or raised again)."""
        if immovable:
            impact(IMMOVABLE_MORE)

    tank.on_gone['Iron Bulwark'] = bulwark_ended

    def shield_block(sim):
        st['block_until'] = sim.t + D.duration(SHIELD_BLOCK)
        if not rune:
            return
        if 'Iron Bulwark' in tank.shields:      # the last one ends first (its Gone runs)
            del tank.shields['Iron Bulwark']
            bulwark_ended()
        st['until'] = sim.t + bulwark_sec
        amount = tank.hp * BULWARK_PCT / 100.0 * (FORTIFIED_BULWARK if pick(1, 'Fortified Bulwark') else 1.0)
        tank.shield('Iron Bulwark', amount * RUNE_SHIELD, bulwark_sec)

    def shield_slam(sim):
        sim.hit('Shield Slam', D.effect(SHIELD_SLAM, 1), 'physical', 'melee')
        if not rune:
            return
        sim.reduce_cooldown('Shield Block', SLAM_SOONER)
        if pick(1, 'Shielded Advance'):
            tank.shield('Shielded Advance', tank.hp * SHIELDED_ADVANCE_PCT / 100.0 * RUNE_SHIELD,
                        SHIELDED_ADVANCE_SEC)
        gain(SLAM_IRON)
        if st['echo'] > 0 and sim.t < st['echo_until']:
            echo, st['echo'] = st['echo'], 0.0
            strike(echo, 1.0)
            return
        if not immovable:
            impact(1.0)

    def revenge(sim):
        sim.hit('Revenge', D.effect(REVENGE, 0) + D.coefficient(REVENGE, 'ap') * ap, 'physical', 'melee')

    def devastate(sim):
        sim.hit('Devastate', 1.2 * (sim.normalized() + D.effect(DEVASTATE, 2)), 'physical', 'melee')

    def thunder_clap(sim):
        sim.hit('Thunder Clap', D.effect(THUNDER_CLAP, 0) + D.coefficient(THUNDER_CLAP, 'ap') * ap, 'physical',
                'melee', targets=n)

    def shockwave(sim):
        sim.hit('Shockwave', 0.75 * ap, 'physical', 'melee', targets=n)

    def concussion_blow(sim):
        sim.hit('Concussion Blow', 0.75 * ap, 'physical', 'melee')

    def last_stand(sim):
        st['last_stand_until'] = sim.t + LAST_STAND_SEC

    def shield_wall(sim):
        st['wall_until'] = sim.t + D.duration(SHIELD_WALL)

    def rotation(sim):
        if sim.ready('Shield Wall'):
            return lambda: sim.use('Shield Wall', shield_wall, cooldown=D.cooldown(SHIELD_WALL), gcd=0)
        if sim.ready('Shield Block'):
            if sim.ready('Last Stand'):
                return lambda: sim.use('Last Stand', last_stand, cooldown=D.cooldown(LAST_STAND), gcd=0)
            return lambda: sim.use('Shield Block', shield_block, cooldown=D.cooldown(SHIELD_BLOCK), gcd=0)
        if sim.ready('Shield Slam'):
            return lambda: sim.use('Shield Slam', shield_slam, cooldown=D.cooldown(SHIELD_SLAM))
        if sim.ready('Shockwave'):
            return lambda: sim.use('Shockwave', shockwave, cooldown=D.cooldown(SHOCKWAVE))
        if sim.ready('Revenge'):
            return lambda: sim.use('Revenge', revenge, cooldown=D.cooldown(REVENGE))
        if sim.ready('Thunder Clap'):
            return lambda: sim.use('Thunder Clap', thunder_clap, cooldown=D.cooldown(THUNDER_CLAP))
        if sim.ready('Concussion Blow'):
            return lambda: sim.use('Concussion Blow', concussion_blow, cooldown=D.cooldown(CONCUSSION_BLOW))
        return lambda: sim.use('Devastate', devastate)

    sim.start_autos()
    sim.run(rotation)
