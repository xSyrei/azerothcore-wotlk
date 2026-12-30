"""Rune of Iron Reckoning (54), tank: src/runes.cpp RaiseBulwark, IronImpact, IronAbility, IronDamage, BulwarkEnded
(constants at runes.cpp:1320-1358), spell_titan_rune_iron_bulwark (runes.cpp:13665-13686).

The Hero tanks as a Warrior: Shield Block on cooldown (the rune: the Iron Bulwark, 15% of maximum health, tripled by
rune power: 93466; 14 sec), Shield Slam, Revenge, Thunder Clap on cooldown, Devastate between; Shield Slam, Revenge
and Devastate bring Shield Block 4, 2 and 1 sec sooner. In the bulwark Revenge and Devastate go before the Shield
Slam that releases the impact (each makes it stronger); the impact mends the Hero 2% of maximum health an enemy
hit, 10% at most (tripled: 93472). Shockwave on cooldown,
Concussion Blow on cooldown, Last Stand and Shield Wall on cooldown in both runs (their own reductions left out of
both: only what the rune adds to them is scored). The baseline: the same, Shield Block on its own 60 sec.

Its own kit: Revenge, Devastate and Thunder Clap no longer feed the impact or Shield Block's cooldown; each attack
blocked in the bulwark takes 1 sec off Shield Block (once every 2 sec) and, before the impact, makes it 5% stronger
(40% at most; 10 yards at 4). Aftershock, Iron Brand, Stored Force and Echoing Slam took the options built on
Shockwave, Concussion Blow, Devastate and Revenge; Retaliation, Shaking Ground, Rending Impact, Last Bastion and Wall
of Iron were rebuilt on blocks and the Hero's health. Blocks before the impact: the expected count (fractional).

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

IRON_BULWARK_PCT, IRON_SLAM_SHARE, IRON_ABSORBED_SHARE, IRON_AP_CAP = 15.0, 0.2, 0.5, 0.5     # runes.cpp:1338
IRON_REVENGE, IRON_DEVASTATE = 1.2, 1.15                # :1339
IRON_BULWARK_SEC = 14.0                                 # :1340
IRON_SLAM_SOONER, IRON_REVENGE_SOONER, IRON_DEVASTATE_SOONER = 4.0, 2.0, 1.0            # :1341
IRON_MEND_PCT, IRON_MEND_MOST_PCT = 2.0, 10.0           # :1342
CRUSHING_REPRISAL, IMMOVABLE_MORE, SHOCKWAVE_RECKONING, CONCUSSIVE_AP = 1.3, 1.25, 0.6, 0.25  # :1351
RETALIATION, SUNDERING_FORCE, VENGEFUL_REVENGE = 1.4, 1.3, 1.2                          # :1352
RENDING_IMPACT_SHARE, FORTIFIED_BULWARK, SHIELDED_ADVANCE_PCT = 0.3, 1.25, 3.0           # :1353
LAST_BASTION_PCT = 5.0                                  # :1354
WALL_OF_IRON_PCT, WALL_OF_IRON_WALL = 2.5, 5.0          # :1355
SHIELDED_ADVANCE_SEC = 4.0                              # :1356
WALL_OF_IRON_EVERY = 10.0                               # :1357
WIDE_RECKONING = 1.3
IMMOVABLE_MEND = 1.25                                   # Immovable: its mend 25% more
# Retaliation: the mend 10% more a block; Wide Reckoning: Shield Block 2 sec sooner an extra enemy; Echoing Slam:
# the second slam mends 30% of a release's
RETALIATION_MEND, WIDE_SOONER, ECHO_MEND = 0.10, 2.0, 0.3
# ---- the rework ----
# 2026-12-30: its sustain folded into its own numbers (rune_plan.h's sustain 1.0 for it), so its card reads what it
# does: every share here is a third (rune power x3), the card's number in the comment.
IRON_MEND_PCT, IRON_MEND_MOST_PCT = 1.0 / 3.0, 8.0 / 3.0    # the impact: 1% an enemy, 8% at most (8 enemies)
BLOCK_MEND_PCT = 0.25 / 3.0                             # a blocked attack in the bulwark mends 0.25% (1% every 4)
BLOCK_MEND_EVERY = 0.0                                  # no limit: more attackers, more blocks, more mending
BLOCK, SWING, SHIELD_BLOCK_SEC = 0.25, 2.0, 10.0        # the assumed sheet (see above); Shield Block's 100%, 10 sec
SHIELDED_ADVANCE_PCT = 1.0 / 3.0                        # Shielded Advance: 1%
BULWARK_NEW_PCT = 10.0 / 3.0                            # the bulwark: 10% of maximum health (60% until 12-30)
BASTION_PCT, BASTION_MOST = 0.5, 4.0                    # Last Bastion: Revenge in the bulwark mends 0.5% an enemy
IRON_ABSORBED_SHARE, IRON_HP_CAP = 2.0, 0.2             # the impact: twice all it absorbed, up to 20% of max health
# a hit as it lands at most this share of max health, after rune power and the plan (HealthCapped, 2026-12-30 hotfix)
IRON_HIT_FIRST, IRON_HIT_OTHER = 0.20, 0.08
                                                        # (150% of attack power until 2026-12-30)
MEND_FLOOR = 2                                          # the mend counts at least 2 enemies (a lone foe: 7%)
COMMANDING_LESS, COMMANDING_SEC = 0.10, 6.0             # Commanding Force: those the impact hits deal 10% less, 6 sec
IRON_SLAM_SOONER, IRON_REVENGE_SOONER, IRON_DEVASTATE_SOONER = 5.0, 3.0, 2.0   # 4/2/1 -> 5/3/2 sec sooner
# ---- its own kit ----
BLOCK_SOONER, BLOCK_SOONER_EVERY = 1.0, 2.0             # a block in the bulwark: Shield Block 1 sec sooner, 2 sec apart
BLOCK_MORE, RETALIATION_MORE, BLOCKS_MOST = 0.05, 0.08, 8   # the impact 5% (8%) stronger a block before it, 8 at most
STORED_FORCE_CAP = 0.23                                 # Stored Force (retired): the absorbed part up to 23%
AFTERSHOCK_SHARE, AFTERSHOCK_TICKS = 0.15, 4            # Aftershock: 15% of the impact each second for 4 sec
IRON_BRAND_HP, IRON_BRAND_MORE, IRON_BRAND_SEC = 0.03, 1.1, 6.0     # Iron Brand (retired)
ECHOING_SLAM_SHARE, ECHOING_SLAM_HP_CAP = 0.5, 0.09  # at most 9% of max health
LAST_BASTION_PCT, LAST_BASTION_BELOW = 0.5 / 3.0, 0.5   # a block below half health: twice (0.5%)
WALL_OF_IRON_PCT = 1.0 / 3.0                            # Wall of Iron: 1%
WALL_OF_IRON_LOW, WALL_OF_IRON_BELOW = 2.0 / 3.0, 0.35  # Wall of Iron: 2% below 35% health

SHIELD_BLOCK, SHIELD_SLAM, REVENGE = D.rank_at(2565), D.rank_at(23922), D.rank_at(6572)
DEVASTATE, THUNDER_CLAP, SHOCKWAVE = D.rank_at(20243), D.rank_at(6343), D.rank_at(46968)
CONCUSSION_BLOW, LAST_STAND, SHIELD_WALL = D.rank_at(12809), D.rank_at(12975), D.rank_at(871)
LAST_STAND_SEC = 20.0                                   # Last Stand's 12976: 20 sec


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    tank = Tank(sim)
    ap = sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(until=-1e9, absorbed=0.0, slam_hit=0.0, released=True, blocks=0.0, slams=0, absorbed_at=0.0,
              mend_at=-1e9, last_stand_until=-1e9, wall_until=-1e9, brand_until=-1e9, sooner_at=-1e9,
              block_acc=0.0)
    immovable = pick(0, 'Immovable')
    crit = 1.0 + sim.p.melee_crit * (engine.MELEE_CRIT_MULT - 1.0)

    def in_bulwark():
        return sim.t < st['until']

    def below(share):
        return tank.missing > tank.hp * (1.0 - share)

    def block_tick(sim):                        # the rework: blocks in the bulwark mend
        if not rune or not in_bulwark():
            return
        chance = 1.0 if sim.t < st.get('block_until', -1e9) else BLOCK
        blocks = n / SWING * chance * 0.5       # this half second
        pct = LAST_BASTION_PCT if pick(2, 'Last Bastion') and below(LAST_BASTION_BELOW) else BLOCK_MEND_PCT
        tank.heal('Iron Mending (blocks)', tank.hp * pct / 100.0 * blocks * RUNE_HEALING)
        if not st['released']:
            st['blocks'] = min(BLOCKS_MOST, st['blocks'] + blocks)
        st['block_acc'] += blocks
        if st['block_acc'] >= 1.0 and sim.t - st['sooner_at'] >= BLOCK_SOONER_EVERY - 1e-9:
            st['block_acc'] = 0.0
            st['sooner_at'] = sim.t
            sooner(BLOCK_SOONER)

    sim.every(0.5, block_tick, first=0.5)

    def impact(slam_hit, more, mend=1.0):
        """IronImpact (runes.cpp:6680-6729)."""
        cap = STORED_FORCE_CAP if pick(1, 'Stored Force') else IRON_HP_CAP
        absorbed = min(st['absorbed'] * IRON_ABSORBED_SHARE, tank.hp * cap)
        st['absorbed_at'] = st['absorbed']
        damage = (slam_hit * IRON_SLAM_SHARE + absorbed) * more
        damage *= 1.0 + st['blocks'] * (RETALIATION_MORE if pick(1, 'Retaliation') else BLOCK_MORE)
        if pick(0, 'Crushing Reprisal'):
            damage *= CRUSHING_REPRISAL
        if damage < 1.0:
            return
        brand = pick(0, 'Iron Brand')
        first = damage + (tank.hp * IRON_BRAND_HP if brand else 0.0)
        others = damage * (WIDE_RECKONING if pick(0, 'Wide Reckoning') else 1.0)
        rune_strike(sim, 'Iron Impact', first, 'physical', cap=tank.hp * IRON_HIT_FIRST)
        rune_strike(sim, 'Iron Impact', others, 'physical', targets=n - 1, cap=tank.hp * IRON_HIT_OTHER)
        if brand:
            st['brand_until'] = sim.t + IRON_BRAND_SEC
        if pick(0, 'Aftershock'):
            for i in range(1, AFTERSHOCK_TICKS + 1):
                sim.at(float(i), lambda s, d=damage * AFTERSHOCK_SHARE: rune_strike(s, 'Aftershock', d, 'physical',
                                                                                  targets=n))
        if pick(1, 'Rending Impact'):           # every enemy it hits: 30% of its hit over 6 sec
            rune_strike(sim, 'Rending Impact', first * RENDING_IMPACT_SHARE, 'physical')
            rune_strike(sim, 'Rending Impact', others * RENDING_IMPACT_SHARE, 'physical', targets=n - 1)
        mended = min(IRON_MEND_PCT * max(n, MEND_FLOOR), IRON_MEND_MOST_PCT)       # rework: 2 enemies' worth at least
        if pick(1, 'Retaliation'):
            mend *= 1.0 + st['blocks'] * RETALIATION_MEND
        tank.heal('Iron Mending', tank.hp * mended / 100.0 * RUNE_HEALING * mend)
        if pick(0, 'Wide Reckoning'):
            sooner(WIDE_SOONER * (n - 1))
        if pick(2, 'Commanding Force'):
            tank.reduce('Commanding Force', COMMANDING_LESS, COMMANDING_SEC)
        if pick(2, 'Wall of Iron') and sim.t - st['mend_at'] >= WALL_OF_IRON_EVERY - 1e-9:
            st['mend_at'] = sim.t
            share = WALL_OF_IRON_LOW if below(WALL_OF_IRON_BELOW) else WALL_OF_IRON_PCT
            tank.heal('Iron Mending (Wall of Iron)', tank.hp * share / 100.0 * RUNE_HEALING)

    def bulwark_ended():
        """BulwarkEnded: Immovable's impact as the bulwark goes (used up, run out or raised again)."""
        if immovable and not st['released'] and st['until'] > -1e8:
            st['released'] = True
            impact(st['slam_hit'], IMMOVABLE_MORE, mend=IMMOVABLE_MEND)

    tank.on_gone['Iron Bulwark'] = bulwark_ended
    tank.on_absorb['Iron Bulwark'] = lambda amount: st.__setitem__('absorbed', st['absorbed'] + amount)

    def shield_block(sim):
        st['block_until'] = sim.t + SHIELD_BLOCK_SEC
        if not rune:
            return
        if 'Iron Bulwark' in tank.shields:      # the last one ends first (its Gone runs)
            del tank.shields['Iron Bulwark']
            bulwark_ended()
        st['echoed'] = False
        st.update(until=sim.t + IRON_BULWARK_SEC, absorbed=0.0, slam_hit=0.0, released=False, blocks=0.0, slams=0,
                  absorbed_at=0.0)
        share = BULWARK_NEW_PCT
        amount = tank.hp * share / 100.0 * (FORTIFIED_BULWARK if pick(2, 'Fortified Bulwark') else 1.0)
        tank.shield('Iron Bulwark', amount * RUNE_SHIELD, IRON_BULWARK_SEC)

    def sooner(seconds):
        if rune:
            sim.reduce_cooldown('Shield Block', seconds)

    def shield_slam(sim):
        slam = D.effect(SHIELD_SLAM, 1)
        if rune and sim.t < st['brand_until']:                          # IronDamage: Iron Brand
            slam *= IRON_BRAND_MORE
        if pick(1, 'Echoing Slam') and in_bulwark() and st['released'] and st['slams'] == 1:
            slam += min((st['absorbed'] - st['absorbed_at']) * ECHOING_SLAM_SHARE, tank.hp * ECHOING_SLAM_HP_CAP)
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
        st['slam_hit'] = hit                    # IronSlamHit: Immovable's share
        st['slams'] = min(2, st['slams'] + 1)
        if not immovable and not st['released']:
            st['released'] = True
            impact(hit, 1.0)
        elif pick(1, 'Echoing Slam') and st['released'] and st['slams'] == 2 and not st.get('echoed'):
            st['echoed'] = True
            mended = min(IRON_MEND_PCT * max(n, MEND_FLOOR), IRON_MEND_MOST_PCT)
            tank.heal('Iron Mending (echo)', tank.hp * mended / 100.0 * RUNE_HEALING * ECHO_MEND)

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
