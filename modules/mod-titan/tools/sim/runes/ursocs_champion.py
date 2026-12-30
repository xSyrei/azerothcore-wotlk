"""Rune of Ursoc's Champion (41), tank: src/runes.cpp RaiseGuard, Release, MaulRelease, UrsocSwing, GuardTick
(its constants after the enum UrsocModifier), spell_titan_rune_barkskin / spell_titan_rune_maul /
spell_titan_rune_ursocs_champion.

The Hero tanks in Bear Form (both runs): Barkskin on cooldown (20% less damage taken for 12 sec, stock), Mangle on
cooldown, Swipe between, Maul on the swing. With the rune Barkskin raises Ursoc's Guard (16% of maximum health,
tripled by rune power: 91341; 16 sec) and comes back 30 sec sooner, each main-hand swing in Bear Form 3 sec sooner.
Each main-hand swing in the guard (Maul's too) adds 0.5% of maximum health to it (x3), 3% a guard at most (Rolling
Guard 2%, 18%). Maul in the guard releases the impact once; the guard stays up after it. A good tank lets the guard
soak first: Maul is held in the guard until the incoming would use up what is left of it before the next swing, or
it ends before then (Unbroken Champion: the guard releases as it runs out, so Maul never waits), and Barkskin is not
recast over a guard still up.

Release counts all the guard absorbed: GuardShield (the aura's amount as raised, rune power's x3 in it) less what
is left. It strikes every enemy in its cone (no cap) and leaves Ursoc's Mark on each for 6 sec (5% less damage to
the Hero; Ursoc's Challenge 16%): with the whole pack in the cone, the mark covers the pack. Maul on a marked enemy
deals 20% of attack power to every other enemy within 8 yards.

The options: Rooted Stance (the tank stands still: 7% less damage taken from 2 sec into each guard), Restoring
Force (the impact heals 20% of its damage before rune power, 6% of maximum health at most: x3), Packbreaker (10% more
an enemy past the first, 50% at most; each adds 3% (x3) to what is left of the guard); Rolling Guard, Earthen Hide
(15% more guard), Ursoc's Challenge; Unbroken Champion (the guard's end releases it, 125%, Barkskin 5 sec sooner),
Hibernating Heart (when the guard ends, 15% of all it absorbed back over 6 sec, 8% of maximum health at most: x3),
Bark Mantle (the first guard used up reforms at 8% (x3) for 6 sec).

Tank model: see red_communion.py (the same block). Ursoc's Champion is a runes.cpp rune: no Tank Foundation.

Approximations: the pack all in the impact's cone; Rage never short; Maul every main-hand swing (the sheet's 3.3
sec); the kit's damage rough (threat context only).
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 41, "Ursoc's Champion", 'tank', 'dixecups'
# Catalog.lua (Rune of Ursoc's Champion), the enum UrsocModifier (runes.cpp:1751-1756).
SLOTS = [
    ['Rooted Stance', 'Restoring Force', 'Packbreaker'],
    ['Rolling Guard', 'Earthen Hide', "Ursoc's Challenge"],
    ['Unbroken Champion', 'Hibernating Heart', 'Bark Mantle'],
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

GUARD_SEC, LONG_GUARD_SEC, SWIPE_GUARD_SEC = 16.0, 2.0, 1.0     # runes.cpp:1764
CHALLENGE_SEC = 3.0                                     # :1765
BARKSKIN_SOONER, MAUL_SOONER = 30.0, 3.0                # :1766
GUARD_PCT, EARTHEN_HIDE, ROOTS_PCT, RESTORING_CAP_PCT = 30.0, 1.15, 3.0, 6.0    # Earthen Hide 15%, Restoring 6% (x3)
GUARD_PCT = 16.0              # rework: 16% (x3), the swings' top-up on it
URSOC_HP, ABSORBED_SHARE, ABSORBED_MOST_AP, CRUSHING_CHAMPION = 0.09, 1.0, 2.5, 1.3  # :1768
# (the impact's own part: 9% of maximum health, 75% of attack power until 2026-12-30)
# ---- the rework (rune-rework/41_UrsocsChampion.md) ----
ABSORBED_MOST_PCT = 40.0      # the impact's absorbed part: at most 40% of maximum health (was 250% of attack power)
# The guard's top-up (runes.cpp UrsocSwing): each main-hand swing in the guard, Maul's too, adds 0.5% of maximum
# health (x3 as it lands), 3% a guard at most; Rolling Guard 2%, 18%.
SWING_ADD_PCT, SWING_ADD_MOST_PCT, ROLLING_ADD_PCT, ROLLING_ADD_MOST_PCT = 0.5, 3.0, 2.0, 18.0   # Rolling: 2%, 18%
MARK_LESS, MARK_SEC = 0.05, 6.0     # Release: Ursoc's Mark on every enemy the impact strikes, 5% less for 6 sec
CHALLENGE_NEW_LESS = 0.16          # Ursoc's Challenge: the mark's 16% instead

UNBROKEN_CHAMPION = 1.25                                # :1769
MARK_HP, RENDING_SHARE = 0.02, 0.3                      # :1770 (the mark's strike: 2% of maximum health)
# a hit as it lands at most this share of max health, after rune power and the plan (HealthCapped, 2026-12-30 hotfix)
URSOC_HIT_FIRST, URSOC_HIT_OTHER = 0.15, 0.06
RESTORING_SHARE = 0.2                                   # :1771
# ---- the own-kit pass ----
HEAVY_PAWS_STEP, HEAVY_PAWS_SWINGS = 0.04, 6            # Heavy Paws: 4% a swing in the guard, 24% at most
QUAKE_HP, QUAKE_SEC = 0.01, 4                           # Ursine Quake (retired): 1% of max health a second
MANTLE_PCT, MANTLE_SEC = 8.0, 6.0                       # Bark Mantle: 8% (x3 as it lands: 24%) for 6 sec
HIBERNATING_SHARE, HIBERNATING_CAP_PCT = 0.15, 8.0       # Hibernating Heart: 15% / 8% (x3: 45% / 24%)
ROOTED_LESS, ROOTED_STILL = 0.07, 2.0                   # Rooted Stance: 7% less from 2 sec standing still
MARK_TARGETS = 1000                         # runes.cpp URSOC_TARGETS / MARK_TARGETS: UNCAPPED (no cap)
CHALLENGE_LESS = 0.15                                   # patch_runes.py 91918 (-15% damage done)
PACK_GROW_PCT, UNBROKEN_SOONER = 3.0, 5.0       # Packbreaker 3% (x3) an enemy past the first; Barkskin 5 sec
MOMENTUM_MORE = 0.2                                     # patch_runes.py 91915 (Maul +20%)
FERAL = 1.25 * 1.5                                      # hero_resources.cpp titan_hero_damage_tuning FERAL_SHARE

BARKSKIN, MAUL, MANGLE, SWIPE = D.rank_at(22812), D.rank_at(6807), D.rank_at(33878), D.rank_at(779)
BARKSKIN_LESS = -D.effect(BARKSKIN, 1) / 100.0          # 20%


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    tank = Tank(sim)
    ap = sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(guard=0.0, guard_until=-1e9, guard_born=-1e9, added=0.0, marked_until=-1e9, momentum=False,
              paws=0, mantled=False, shifting_until=-1e9)
    unbroken = pick(0, 'Unbroken Champion')
    guard_pre = tank.hp * GUARD_PCT / 100.0 * (EARTHEN_HIDE if pick(1, 'Earthen Hide') else 1.0)

    def guard_up():
        return st['guard'] > 0 and sim.t < st['guard_until']

    def end_guard():
        if pick(2, 'Hibernating Heart') and st['guard'] > 0:
            absorbed = max(0.0, st['guard'] - tank.left("Ursoc's Guard"))
            heal = min(absorbed * HIBERNATING_SHARE, tank.hp * HIBERNATING_CAP_PCT / 100.0) * RUNE_HEALING
            for i in range(6):                  # over 6 sec, a second at a time
                sim.at(i + 1.0, lambda s, h=heal / 6.0: tank.heal('Hibernating Heart', h))
        st.update(guard=0.0, guard_until=-1e9, added=0.0, released=False, paws=0)
        tank.shields.pop("Ursoc's Guard", None)

    def release(scale):
        """Release (runes.cpp:9524-9598)."""
        left = tank.left("Ursoc's Guard")
        absorbed = max(0.0, st['guard'] - left)         # GuardShield (as raised) less what is left
        blow = (tank.hp * URSOC_HP + min(absorbed * ABSORBED_SHARE, tank.hp * ABSORBED_MOST_PCT / 100.0)) * scale
        if pick(0, 'Crushing Champion'):
            blow *= CRUSHING_CHAMPION
        if pick(0, 'Heavy Paws'):
            blow *= 1.0 + HEAVY_PAWS_STEP * min(HEAVY_PAWS_SWINGS, st['paws'])
        struck = n                              # every enemy in the cone (the pack all in it), no cap
        if pick(0, 'Packbreaker'):              # 10% more for each enemy past the first, 50% at most
            blow *= 1.0 + min(0.5, 0.1 * (struck - 1))
        rune_strike(sim, "Ursoc's Impact", blow, 'physical', cap=tank.hp * URSOC_HIT_FIRST)
        rune_strike(sim, "Ursoc's Impact", blow, 'physical', targets=struck - 1, cap=tank.hp * URSOC_HIT_OTHER)
        if pick(1, 'Rending Maul'):             # each enemy struck: 30% of the impact over 6 sec
            rune_strike(sim, 'Rending Maul', blow * RENDING_SHARE, 'physical', targets=struck)
        if pick(0, 'Ursine Quake'):
            for i in range(QUAKE_SEC):
                sim.at(i + 1.0, lambda s, k=struck: rune_strike(s, 'Ursine Quake', tank.hp * QUAKE_HP, 'physical',
                                                                targets=k))
        # Ursoc's Mark on every enemy it strikes: each deals 5% less (Ursoc's Challenge 14%), a share of the pack's
        # damage each.
        less = CHALLENGE_NEW_LESS if pick(1, "Ursoc's Challenge") else MARK_LESS
        tank.reduce("Ursoc's Mark", less * struck / n, MARK_SEC)
        st['marked_until'] = sim.t + MARK_SEC
        cap = tank.hp * RESTORING_CAP_PCT / 100.0
        heal = 0.0
        if pick(2, 'Restoring Force'):
            heal += min(blow * struck * RESTORING_SHARE, cap)
        if heal >= 1.0:
            tank.heal("Ursoc's Mend", heal * RUNE_HEALING)
        if pick(0, 'Packbreaker') and not unbroken and guard_up():
            grow(PACK_GROW_PCT * (struck - 1))
        if unbroken:
            sim.reduce_cooldown('Barkskin', UNBROKEN_SOONER)
        if pick(2, "Bear's Momentum"):
            st['momentum'] = True
        if unbroken:
            end_guard()
        else:                                   # rework: Maul's impact leaves what is left of the guard up
            st['released'] = True

    def guard_gone():                           # used up, or run out (GuardTick: Unbroken Champion's release)
        if st['guard'] > 0 and pick(1, 'Bark Mantle') and not st['mantled'] and sim.t < st['guard_until'] - 1e-9:
            st['mantled'] = True                # used up before it ran out: it reforms, once a guard
            if unbroken:
                release(UNBROKEN_CHAMPION)
            else:
                end_guard()
            tank.shield('Bark Mantle', tank.hp * MANTLE_PCT / 100.0 * RUNE_SHIELD, MANTLE_SEC)
            return
        if st['guard'] > 0:
            if unbroken:
                release(UNBROKEN_CHAMPION)
            else:
                end_guard()

    tank.on_gone["Ursoc's Guard"] = guard_gone

    def barkskin(sim):
        tank.reduce('Barkskin', BARKSKIN_LESS, D.duration(BARKSKIN))
        if not rune:
            return
        end_guard()                             # RaiseGuard: EndGuard first
        seconds = GUARD_SEC
        # GuardShield: the aura's amount (rune power's x3 and the plan's sustain in it)
        st['guard'] = guard_pre * RUNE_SHIELD * sim.sustain_planned("Ursoc's Guard")
        st['guard_until'] = sim.t + seconds
        st['guard_born'] = sim.t
        st['mantled'] = False
        tank.shield("Ursoc's Guard", guard_pre * RUNE_SHIELD, seconds)
        if pick(2, 'Rooted Stance'):            # standing still: 8% less from 2 sec in, until the guard ends
            sim.at(ROOTED_STILL, lambda s: guard_up() and tank.reduce('Rooted Stance', ROOTED_LESS,
                                                                      st['guard_until'] - s.t))
        sim.reduce_cooldown('Barkskin', BARKSKIN_SOONER)

    def grow(pct):                              # the rework: a top-up of the guard, sized by health (x3 as it lands)
        amount = tank.hp * pct / 100.0 * RUNE_SHIELD
        st['guard'] += amount
        if "Ursoc's Guard" in tank.shields:
            tank.shields["Ursoc's Guard"][0] += amount

    def lengthen(seconds):
        st['guard_until'] += seconds
        if "Ursoc's Guard" in tank.shields:
            tank.shields["Ursoc's Guard"][1] += seconds

    def mangle(sim):
        sim.hit('Mangle (Bear)', 1.15 * (sim.weapon() + D.effect(MANGLE, 0)) * FERAL, 'physical', 'melee')

    def swipe(sim):
        sim.hit('Swipe (Bear)', (D.effect(SWIPE, 0) + 0.07 * ap) * FERAL, 'physical', 'melee', targets=n)

    def top_up():                               # UrsocSwing: every main-hand swing in the guard, Maul's too
        rolling = pick(1, 'Rolling Guard')
        add = min(ROLLING_ADD_PCT if rolling else SWING_ADD_PCT,
                  (ROLLING_ADD_MOST_PCT if rolling else SWING_ADD_MOST_PCT) - st['added'])
        if add > 0:
            st['added'] += add
            grow(add)

    def maul_wanted(sim):
        if sim.t < st['shifting_until']:
            return False                        # out of Bear Form
        if not rune or unbroken or not guard_up() or st.get('released'):
            return True
        left = tank.left("Ursoc's Guard")
        swing_time = sim.p.weapon[2] / (1.0 + sim.p.haste)
        kept = 1.0
        for fraction, until in tank.reductions.values():
            if until > sim.t:
                kept *= 1.0 - fraction
        return left < tank.rate * tank.hp * kept * swing_time or st['guard_until'] - sim.t < swing_time

    def swing(sim, hand):
        if hand != 'main' or sim.t < st['shifting_until']:
            return
        if rune and guard_up():
            st['paws'] += 1                     # Heavy Paws: every main-hand swing in the guard, Maul included
            top_up()
        if rune and not maul_wanted(sim):       # rework: a swing held from Maul still brings Barkskin sooner
            sim.reduce_cooldown('Barkskin', MAUL_SOONER)
            return
        if not maul_wanted(sim):
            return
        more = 1.0 + (MOMENTUM_MORE if st['momentum'] else 0.0)
        st['momentum'] = False
        # The swing becomes Maul (the auto attack logged with it is its weapon part's stand-in).
        sim.hit('Maul', (sim.weapon() * (FERAL * more - 1.0) + D.effect(MAUL, 0) * FERAL * more), 'physical',
                'melee')
        sim.counts['Maul'] += 1
        if rune and sim.t < st['marked_until']:     # Maul on the marked: 20% of attack power to every other enemy
            rune_strike(sim, "Ursoc's Impact (mark)", tank.hp * MARK_HP, 'physical', targets=min(n - 1, MARK_TARGETS),
                        cap=tank.hp * MARK_HP)
        if rune:
            if guard_up() and not unbroken and not st.get('released'):
                release(1.0)
            sim.reduce_cooldown('Barkskin', MAUL_SOONER)

    sim.on_swing.append(swing)

    def rotation(sim):
        if sim.ready('Barkskin') and not (rune and guard_up()):
            return lambda: sim.use('Barkskin', barkskin, cooldown=D.cooldown(BARKSKIN), gcd=D.gcd(BARKSKIN))
        if sim.ready('Mangle (Bear)'):
            return lambda: sim.use('Mangle (Bear)', mangle, cooldown=D.cooldown(MANGLE))
        return lambda: sim.use('Swipe (Bear)', swipe)

    sim.start_autos()
    sim.run(rotation)
