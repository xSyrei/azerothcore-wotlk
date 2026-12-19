"""Rune of Ursoc's Champion (41), tank: src/runes.cpp RaiseGuard, Release, MaulRelease, UrsocAbility, GuardTick
(constants at runes.cpp:1748-1773), spell_titan_rune_barkskin / spell_titan_rune_maul (runes.cpp:13736-13771).

The Hero tanks in Bear Form (both runs): Barkskin on cooldown (20% less damage taken for 12 sec, stock), Mangle on
cooldown, Swipe between, Maul on the swing. With the rune Barkskin raises Ursoc's Guard (30% of maximum health,
tripled by rune power: 91341; 16 sec) and comes back 30 sec sooner, each Maul in Bear Form 3 sec sooner; Maul in
the guard releases the impact and ends the guard. A good tank lets the guard soak first: Maul is held in the guard
until the incoming would use up what is left of it before the next swing, or it ends before then (Unbroken
Champion: the guard releases as it runs out, so Maul never waits), and Barkskin is not recast over a guard still up.

Release counts all the guard absorbed: GuardShield (the aura's amount as raised, rune power's x3 in it) less what
is left.

Every option works on the rune's own kit (the own-kit pass: no Earth Shock, Thunder Clap, Earth Shield, Regrowth or
Rejuvenation). Rending Maul: the impact bleeds for 30% of it over 6 sec. Heavy Paws: 4% more for each main-hand swing
in the guard (6 at most). Ursine Quake: 10% of attack power a second for 4 sec on the impact's targets. Bark Mantle:
the first guard used up reforms at 12% of maximum health for 6 sec. Hibernating Heart: when the guard ends, 30% of all
it absorbed back as healing (18% of maximum health at most). Rooted Stance: the tank stands still, so 8% less damage
taken from 2 sec into each guard. Defiant Roar is threat, Packbreaker, Crushing Champion and Bear's Momentum damage.
Ursoc's Challenge: the Mangled (marked) enemy deals 11% less, a fifth of the pack's damage.

Tank model: see red_communion.py (the same block). Ursoc's Champion is a runes.cpp rune: no Tank Foundation.

Approximations: the pack all in the impact's cone; Rage never short; Maul every main-hand swing (the sheet's 3.3
sec); the kit's damage rough (threat context only).
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 41, "Ursoc's Champion", 'tank', 'dixecups'
# Catalog.lua (Rune of Ursoc's Champion), the enum UrsocModifier (runes.cpp:1751-1756).
SLOTS = [
    ['Crushing Champion', 'Packbreaker', 'Unbroken Champion', 'Heavy Paws', 'Ursine Quake'],
    ['Rolling Guard', 'Earthen Hide', "Ursoc's Challenge", 'Rending Maul', 'Bark Mantle'],
    ['Defiant Roar', 'Restoring Force', "Bear's Momentum", 'Hibernating Heart', 'Rooted Stance'],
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

GUARD_SEC, LONG_GUARD_SEC, SWIPE_GUARD_SEC = 16.0, 2.0, 1.0     # runes.cpp:1764
CHALLENGE_SEC = 3.0                                     # :1765
BARKSKIN_SOONER, MAUL_SOONER = 30.0, 3.0                # :1766
GUARD_PCT, EARTHEN_HIDE, ROOTS_PCT, RESTORING_CAP_PCT = 30.0, 1.2, 3.0, 3.0     # :1767
GUARD_PCT = 16.0              # rework: 30 -> 28 (the Swipe top-up and the every-swing Barkskin pay it back)
URSOC_AP, ABSORBED_SHARE, ABSORBED_MOST_AP, CRUSHING_CHAMPION = 0.75, 1.0, 2.5, 1.3  # :1768
# ---- the rework (rune-rework/41_UrsocsChampion.md) ----
ABSORBED_MOST_PCT = 40.0      # the impact's absorbed part: at most 40% of maximum health (was 250% of attack power)
SWIPE_ADD_PCT = 3.0           # Swipe in the guard adds 3% of maximum health to it (x3 as it lands), once
ROLLING_TIMES = 3             # Rolling Guard: every Swipe adds it, 3 times a guard
MARK_LESS, MARK_SEC = 0.05, 6.0     # the core: Mangle's mark has its target deal 5% less to the Hero for 6 sec
CHALLENGE_NEW_LESS = 0.11          # Ursoc's Challenge: the mark's 11% instead

UNBROKEN_CHAMPION = 1.25                                # :1769
MARK_AP, RENDING_SHARE = 0.2, 0.3                       # :1770
RESTORING_SHARE = 0.2                                   # :1771
# ---- the own-kit pass ----
HEAVY_PAWS_STEP, HEAVY_PAWS_SWINGS = 0.04, 6            # Heavy Paws: 4% a swing in the guard, 24% at most
QUAKE_AP, QUAKE_SEC = 0.1, 4                            # Ursine Quake: 10% of attack power a second, 4 sec
MANTLE_PCT, MANTLE_SEC = 4.0, 6.0                       # Bark Mantle: 4% (x3 as it lands: 12%) for 6 sec
HIBERNATING_SHARE, HIBERNATING_CAP_PCT = 0.1, 6.0       # Hibernating Heart: 10% / 6% (x3: 30% / 18%)
ROOTED_LESS, ROOTED_STILL = 0.08, 2.0                   # Rooted Stance: 8% less from 2 sec standing still
URSOC_TARGETS, PACKBREAKER_TARGETS, MARK_TARGETS = 5, 8, 4                      # :1773
URSOC_TARGETS, PACKBREAKER_TARGETS = 3, 6     # rework: the impact up to 3 (Packbreaker 6): a boss tank's damage line
CHALLENGE_LESS = 0.15                                   # patch_runes.py 91918 (-15% damage done)
MOMENTUM_MORE = 0.2                                     # patch_runes.py 91915 (Maul +20%)
FERAL = 1.25 * 1.5                                      # hero_resources.cpp titan_hero_damage_tuning FERAL_SHARE

BARKSKIN, MAUL, MANGLE, SWIPE = D.rank_at(22812), D.rank_at(6807), D.rank_at(33878), D.rank_at(779)
BARKSKIN_LESS = -D.effect(BARKSKIN, 1) / 100.0          # 20%


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap = sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(guard=0.0, guard_until=-1e9, guard_born=-1e9, swiped=0, marked=False, momentum=False, paws=0,
              mantled=False, shifting_until=-1e9)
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
        st.update(guard=0.0, guard_until=-1e9, swiped=0, released=False, paws=0)
        tank.shields.pop("Ursoc's Guard", None)

    def release(scale):
        """Release (runes.cpp:9524-9598)."""
        left = tank.left("Ursoc's Guard")
        absorbed = max(0.0, st['guard'] - left)         # GuardShield (as raised) less what is left
        blow = (ap * URSOC_AP + min(absorbed * ABSORBED_SHARE, tank.hp * ABSORBED_MOST_PCT / 100.0)) * scale
        if pick(0, 'Crushing Champion'):
            blow *= CRUSHING_CHAMPION
        if pick(0, 'Heavy Paws'):
            blow *= 1.0 + HEAVY_PAWS_STEP * min(HEAVY_PAWS_SWINGS, st['paws'])
        struck = min(n, PACKBREAKER_TARGETS if pick(0, 'Packbreaker') else URSOC_TARGETS)
        rune_strike(sim, "Ursoc's Impact", blow, 'physical', targets=struck)
        if pick(1, 'Rending Maul'):             # each enemy struck: 30% of the impact over 6 sec
            rune_strike(sim, 'Rending Maul', blow * RENDING_SHARE, 'physical', targets=struck)
        if pick(0, 'Ursine Quake'):
            for i in range(QUAKE_SEC):
                sim.at(i + 1.0, lambda s, k=struck: rune_strike(s, 'Ursine Quake', ap * QUAKE_AP, 'physical',
                                                                targets=k))
        if st['marked']:
            st['marked'] = False
            rune_strike(sim, "Ursoc's Impact (mark)", ap * MARK_AP, 'physical', targets=min(n - 1, MARK_TARGETS))
        cap = tank.hp * RESTORING_CAP_PCT / 100.0
        heal = 0.0
        if pick(2, 'Restoring Force'):
            heal += min(blow * struck * RESTORING_SHARE, cap)
        if heal >= 1.0:
            tank.heal("Ursoc's Mend", heal * RUNE_HEALING)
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
        st['guard'] = guard_pre * RUNE_SHIELD     # GuardShield: the aura's amount (rune power's x3 in it)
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
        if rune and guard_up():
            st['marked'] = True
        if rune:                                # rework: the mark, in or out of the guard
            less = CHALLENGE_NEW_LESS if pick(1, "Ursoc's Challenge") else MARK_LESS
            tank.reduce("Ursoc's Mark", less / n, MARK_SEC)

    def swipe(sim):
        sim.hit('Swipe (Bear)', (D.effect(SWIPE, 0) + 0.07 * ap) * FERAL, 'physical', 'melee', targets=n)
        times = ROLLING_TIMES if pick(1, 'Rolling Guard') else 1
        if rune and guard_up() and st['swiped'] < times:
            st['swiped'] += 1
            grow(SWIPE_ADD_PCT)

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
