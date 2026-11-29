"""Rune of Iron Reckoning (54), tank: src/runes.cpp RaiseBulwark, IronImpact, IronAbility, IronDamage, BulwarkEnded
(constants at runes.cpp:1320-1358), spell_titan_rune_iron_bulwark (runes.cpp:13665-13686).

The Hero tanks as a Warrior: Shield Block on cooldown (the rune: the Iron Bulwark, 15% of maximum health, tripled by
rune power: 93466; 14 sec), Shield Slam, Revenge, Thunder Clap on cooldown, Devastate between; Shield Slam, Revenge
and Devastate bring Shield Block 4, 2 and 1 sec sooner. In the bulwark Revenge and Devastate go before the Shield
Slam that releases the impact (each makes it stronger); the impact mends the Hero 2% of maximum health an enemy
hit, 10% at most (tripled: 93472). Shockwave on cooldown (held for the bulwark with Shockwave Reckoning),
Concussion Blow on cooldown, Last Stand and Shield Wall on cooldown in both runs (their own reductions left out of
both: only what the rune adds to them is scored). The baseline: the same, Shield Block on its own 60 sec.

Shockwave Reckoning's impact uses IronSlamHit (the bulwark's last Shield Slam, stored whatever the pick): Shockwave
is held for it until the slam has released the first impact.

Tank model: see red_communion.py (the same block). Iron Reckoning is a runes.cpp rune: no Tank Foundation.

Approximations: the pack all within 8 yards of the Hero (Shaking Ground's 12 yards and Thunder Clap's 10 add
nothing; every impact hits all 5); Shield Block's own block chance left out of both runs (the sheet shows no
shield or block value; Shield Slam's hit is its base points alone); Revenge always usable on cooldown; Rage never
short; Rend kept on the target with Rending Impact; the kit's damage rough (threat context only).

The rework (rune-rework/54_IronReckoning.md): blocks in the bulwark mend the Hero. Blocks are modelled from the
sheet Echoing Thunder's prototype assumes (a level 60 shield tank: 25% block, every enemy swinging every 2.0 sec);
Shield Block's own 100% block chance for its 10 sec (stock 2565) makes every swing a block then. Expected values:
blocks a second = swings a second x block chance, each mending (into missing health only).
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 54, 'Iron Reckoning', 'tank', 'dixecups'
# Catalog.lua (Rune of Iron Reckoning), the enum IronModifier (runes.cpp:1321-1329): slot * 5 + choice.
SLOTS = [
    ['Crushing Reprisal', 'Wide Reckoning', 'Immovable', 'Shockwave Reckoning', 'Concussive Reckoning'],
    ['Retaliation', 'Shaking Ground', 'Sundering Force', 'Vengeful Devastation', 'Rending Impact'],
    ['Fortified Bulwark', 'Shielded Advance', 'Commanding Force', 'Last Bastion', 'Wall of Iron'],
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
        old = self.shields.get(name)
        if keep_larger and old and old[1] > self.sim.t:
            amount = max(amount, old[0])
        self.shields[name] = [amount, self.sim.t + seconds, share]

    def left(self, name):
        s = self.shields.get(name)
        return s[0] if s and s[1] > self.sim.t else 0.0

    def heal(self, name, amount):
        done = min(amount, self.missing)
        self.missing -= done
        if done > 0:
            self.sim.heal(name, done, modifiers=False, can_crit=False)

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
                sim.shield(name, used)
                if name in self.on_absorb:
                    self.on_absorb[name](used)
            if s[0] <= 1e-6:
                del self.shields[name]
                if name in self.on_gone:
                    self.on_gone[name]()
        self.missing += damage


def rune_strike(sim, source, amount, school, targets=1):
    """A rune strike (tank_runes.cpp Strike: always hits, ignores caster modifiers, rune power doubles it)."""
    if targets > 0:
        sim.hit(source, amount, school, 'spell', targets=targets, rune=True, landed=1.0)
# -----------------------------------------------------------------------------------------------------------------

IRON_BULWARK_PCT, IRON_SLAM_SHARE, IRON_ABSORBED_SHARE, IRON_AP_CAP = 15.0, 0.2, 0.5, 0.5     # runes.cpp:1338
IRON_REVENGE, IRON_DEVASTATE = 1.2, 1.15                # :1339
IRON_BULWARK_SEC = 14.0                                 # :1340
IRON_SLAM_SOONER, IRON_REVENGE_SOONER, IRON_DEVASTATE_SOONER = 4.0, 2.0, 1.0            # :1341
IRON_MEND_PCT, IRON_MEND_MOST_PCT = 2.0, 10.0           # :1342
CRUSHING_REPRISAL, IMMOVABLE_MORE, SHOCKWAVE_RECKONING, CONCUSSIVE_AP = 1.3, 1.25, 0.6, 0.25  # :1351
RETALIATION, SUNDERING_FORCE, VENGEFUL_REVENGE = 1.4, 1.3, 1.2                          # :1352
RENDING_IMPACT_SHARE, FORTIFIED_BULWARK, SHIELDED_ADVANCE_PCT = 0.3, 1.2, 3.0           # :1353
LAST_BASTION_PCT = 5.0                                  # :1354
WALL_OF_IRON_PCT, WALL_OF_IRON_WALL = 2.0, 5.0          # :1355
SHIELDED_ADVANCE_SEC = 4.0                              # :1356
WALL_OF_IRON_EVERY = 10.0                               # :1357
WIDE_RECKONING = 1.3                                    # :1358
# ---- the rework ----
IRON_MEND_PCT, IRON_MEND_MOST_PCT = 3.5, 28.0           # 2% an enemy, 10% at most -> 3.5% an enemy, 28% (8 enemies)
BLOCK_MEND_PCT = 0.4                                    # a blocked attack in the bulwark mends 0.4% (x3: 1.2%)
BLOCK_MEND_EVERY = 0.0                                  # no limit: more attackers, more blocks, more mending
BLOCK, SWING, SHIELD_BLOCK_SEC = 0.25, 2.0, 10.0        # the assumed sheet (see above); Shield Block's 100%, 10 sec
SHIELDED_ADVANCE_PCT = 1.2                              # Shielded Advance: 3% -> 1.2%
BULWARK_NEW_PCT = 20.0                                  # the bulwark: 15% -> 20% of maximum health (x3: 60%)
BASTION_PCT, BASTION_MOST = 0.5, 4.0                    # Last Bastion: Revenge in the bulwark mends 0.5% an enemy
IRON_ABSORBED_SHARE, IRON_AP_CAP = 1.0, 1.5             # the impact: all it absorbed, up to 150% of AP (was half, 50%)
MEND_FLOOR = 2                                          # the mend counts at least 2 enemies (a lone foe: 7%)
SHOCKWAVE_MEND = 0.25                                   # Shockwave Reckoning's second impact mends at 25%
COMMANDING_LESS, COMMANDING_SEC = 0.04, 6.0             # Commanding Force: those the impact hits deal 4% less, 6 sec
IRON_SLAM_SOONER, IRON_REVENGE_SOONER, IRON_DEVASTATE_SOONER = 5.0, 3.0, 2.0   # 4/2/1 -> 5/3/2 sec sooner

SHIELD_BLOCK, SHIELD_SLAM, REVENGE = D.rank_at(2565), D.rank_at(23922), D.rank_at(6572)
DEVASTATE, THUNDER_CLAP, SHOCKWAVE = D.rank_at(20243), D.rank_at(6343), D.rank_at(46968)
CONCUSSION_BLOW, LAST_STAND, SHIELD_WALL = D.rank_at(12809), D.rank_at(12975), D.rank_at(871)
LAST_STAND_SEC = 20.0                                   # Last Stand's 12976: 20 sec


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap = sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(until=-1e9, absorbed=0.0, slam_hit=0.0, released=True, shockwave=False, revenge=False,
              devastate=False, concussive=False, vengeful=False, mend_at=-1e9, last_stand_until=-1e9,
              wall_until=-1e9)
    immovable = pick(0, 'Immovable')
    crit = 1.0 + sim.p.melee_crit * (engine.MELEE_CRIT_MULT - 1.0)

    def in_bulwark():
        return sim.t < st['until']

    def block_tick(sim):                        # the rework: blocks in the bulwark mend
        if not rune or not in_bulwark():
            return
        chance = 1.0 if sim.t < st.get('block_until', -1e9) else BLOCK
        blocks = n / SWING * chance             # a second
        tank.heal('Iron Mending (blocks)', tank.hp * BLOCK_MEND_PCT / 100.0 * blocks * RUNE_HEALING * 0.5)

    sim.every(0.5, block_tick, first=0.5)

    def impact(slam_hit, more, mend=1.0):
        """IronImpact (runes.cpp:6680-6729)."""
        absorbed = min(st['absorbed'] * IRON_ABSORBED_SHARE, ap * IRON_AP_CAP)
        damage = (slam_hit * IRON_SLAM_SHARE + absorbed) * more
        if pick(0, 'Crushing Reprisal'):
            damage *= CRUSHING_REPRISAL
        if st['revenge']:
            damage *= RETALIATION if pick(1, 'Retaliation') else IRON_REVENGE
        if st['devastate']:
            damage *= SUNDERING_FORCE if pick(1, 'Sundering Force') else IRON_DEVASTATE
        if damage < 1.0:
            return
        first = damage + (ap * CONCUSSIVE_AP if st['concussive'] else 0.0)
        others = damage * (WIDE_RECKONING if pick(0, 'Wide Reckoning') else 1.0)
        rune_strike(sim, 'Iron Impact', first, 'physical')
        rune_strike(sim, 'Iron Impact', others, 'physical', targets=n - 1)
        if pick(1, 'Rending Impact'):           # their Rend on each: 30% of its hit over 6 sec
            rune_strike(sim, 'Rending Impact', first * RENDING_IMPACT_SHARE, 'physical')
            rune_strike(sim, 'Rending Impact', others * RENDING_IMPACT_SHARE, 'physical', targets=n - 1)
        mended = min(IRON_MEND_PCT * max(n, MEND_FLOOR), IRON_MEND_MOST_PCT)       # rework: 2 enemies' worth at least
        tank.heal('Iron Mending', tank.hp * mended / 100.0 * RUNE_HEALING * mend)
        if pick(2, 'Commanding Force'):
            tank.reduce('Commanding Force', COMMANDING_LESS, COMMANDING_SEC)
        if pick(2, 'Wall of Iron') and sim.t - st['mend_at'] >= WALL_OF_IRON_EVERY - 1e-9:
            st['mend_at'] = sim.t
            share = WALL_OF_IRON_WALL if sim.t < st['wall_until'] else WALL_OF_IRON_PCT
            tank.heal('Iron Mending (Wall of Iron)', tank.hp * share / 100.0 * RUNE_HEALING)

    def bulwark_ended():
        """BulwarkEnded: Immovable's impact as the bulwark goes (used up, run out or raised again)."""
        if immovable and not st['released'] and st['until'] > -1e8:
            st['released'] = True
            impact(st['slam_hit'], IMMOVABLE_MORE)

    tank.on_gone['Iron Bulwark'] = bulwark_ended
    tank.on_absorb['Iron Bulwark'] = lambda amount: st.__setitem__('absorbed', st['absorbed'] + amount)

    def shield_block(sim):
        st['block_until'] = sim.t + SHIELD_BLOCK_SEC
        if not rune:
            return
        if 'Iron Bulwark' in tank.shields:      # the last one ends first (its Gone runs)
            del tank.shields['Iron Bulwark']
            bulwark_ended()
        st.update(until=sim.t + IRON_BULWARK_SEC, absorbed=0.0, slam_hit=0.0, released=False, shockwave=False,
                  revenge=False, devastate=False, concussive=False)
        share = BULWARK_NEW_PCT
        amount = tank.hp * share / 100.0 * (FORTIFIED_BULWARK if pick(2, 'Fortified Bulwark') else 1.0)
        tank.shield('Iron Bulwark', amount * RUNE_SHIELD, IRON_BULWARK_SEC)

    def sooner(seconds):
        if rune:
            sim.reduce_cooldown('Shield Block', seconds)

    def shield_slam(sim):
        slam = D.effect(SHIELD_SLAM, 1)
        hit = slam * crit * sim.melee_land(True) * sim.armor_factor()     # GetHitDamage: after armor
        sim.hit('Shield Slam', slam, 'physical', 'melee')
        if not rune:
            return
        sooner(IRON_SLAM_SOONER)
        if pick(2, 'Shielded Advance'):
            tank.shield('Shielded Advance', tank.hp * SHIELDED_ADVANCE_PCT / 100.0 * RUNE_SHIELD,
                        SHIELDED_ADVANCE_SEC)
        if not in_bulwark():
            return
        st['slam_hit'] = hit                    # IronSlamHit: Immovable's and Shockwave Reckoning's share
        if not immovable and not st['released']:
            st['released'] = True
            impact(hit, 1.0)

    def revenge(sim):
        more = 1.0
        if rune and st['vengeful']:             # IronDamage: Vengeful Devastation
            st['vengeful'] = False
            more = VENGEFUL_REVENGE
        sim.hit('Revenge', (D.effect(REVENGE, 0) + D.coefficient(REVENGE, 'ap') * ap) * more, 'physical', 'melee')
        if rune:
            sooner(IRON_REVENGE_SOONER)
            if in_bulwark():
                st['revenge'] = True
                if pick(2, 'Last Bastion'):     # rework: within 8 yards, every enemy
                    tank.heal('Last Bastion', tank.hp * min(BASTION_PCT * n, BASTION_MOST) / 100.0 * RUNE_HEALING)

    def devastate(sim):
        sim.hit('Devastate', 1.2 * (sim.normalized() + D.effect(DEVASTATE, 2)), 'physical', 'melee')
        if rune:
            sooner(IRON_DEVASTATE_SOONER)
            if in_bulwark():
                st['devastate'] = True
                if pick(1, 'Vengeful Devastation'):
                    st['vengeful'] = True

    def thunder_clap(sim):
        sim.hit('Thunder Clap', D.effect(THUNDER_CLAP, 0) + D.coefficient(THUNDER_CLAP, 'ap') * ap, 'physical',
                'melee', targets=n)

    def shockwave(sim):
        sim.hit('Shockwave', 0.75 * ap, 'physical', 'melee', targets=n)
        if pick(0, 'Shockwave Reckoning') and in_bulwark() and not st['shockwave']:
            st['shockwave'] = True
            impact(st['slam_hit'], SHOCKWAVE_RECKONING, SHOCKWAVE_MEND)   # rework: its mending at 25%

    def concussion_blow(sim):
        sim.hit('Concussion Blow', 0.75 * ap, 'physical', 'melee')
        if pick(0, 'Concussive Reckoning') and in_bulwark():
            st['concussive'] = True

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
        priming = rune and in_bulwark() and not st['released'] and not immovable
        if priming and sim.ready('Revenge') and not st['revenge']:
            return lambda: sim.use('Revenge', revenge, cooldown=D.cooldown(REVENGE))
        if priming and not st['devastate']:
            return lambda: sim.use('Devastate', devastate)
        if pick(0, 'Concussive Reckoning') and priming and sim.ready('Concussion Blow'):
            return lambda: sim.use('Concussion Blow', concussion_blow, cooldown=D.cooldown(CONCUSSION_BLOW))
        if sim.ready('Shield Slam'):
            return lambda: sim.use('Shield Slam', shield_slam, cooldown=D.cooldown(SHIELD_SLAM))
        if sim.ready('Shockwave') and (not pick(0, 'Shockwave Reckoning')
                                       or (in_bulwark() and not st['shockwave'] and st['slam_hit'] > 0)):
            return lambda: sim.use('Shockwave', shockwave, cooldown=D.cooldown(SHOCKWAVE))
        if sim.ready('Revenge'):
            return lambda: sim.use('Revenge', revenge, cooldown=D.cooldown(REVENGE))
        if sim.ready('Thunder Clap'):
            return lambda: sim.use('Thunder Clap', thunder_clap, cooldown=D.cooldown(THUNDER_CLAP))
        if sim.ready('Concussion Blow') and not pick(0, 'Concussive Reckoning'):
            return lambda: sim.use('Concussion Blow', concussion_blow, cooldown=D.cooldown(CONCUSSION_BLOW))
        return lambda: sim.use('Devastate', devastate)

    sim.start_autos()
    sim.run(rotation)
