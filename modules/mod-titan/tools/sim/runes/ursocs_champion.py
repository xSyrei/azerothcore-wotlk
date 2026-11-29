"""Rune of Ursoc's Champion (41), tank: src/runes.cpp RaiseGuard, Release, MaulRelease, UrsocAbility, GuardTick
(constants at runes.cpp:1748-1773), spell_titan_rune_barkskin / spell_titan_rune_maul (runes.cpp:13736-13771).

The Hero tanks in Bear Form (both runs): Barkskin on cooldown (20% less damage taken for 12 sec, stock), Mangle on
cooldown, Swipe between, Maul on the swing. With the rune Barkskin raises Ursoc's Guard (30% of maximum health,
tripled by rune power: 91341; 16 sec) and comes back 30 sec sooner, each Maul in Bear Form 3 sec sooner; Maul in
the guard releases the impact and ends the guard. A good tank lets the guard soak first: Maul is held in the guard
until what is left of it is under 5% of maximum health or it ends before the next swing (Unbroken Champion: the
guard releases as it runs out, so Maul never waits), and Barkskin is not recast over a guard still up.

Bugs modelled: Release counts "all the guard absorbed" as GuardShield - what is left, but GuardShield is the amount
before rune power (runes.cpp:9507: the shield cast, not the aura's tripled amount) and what is left is tripled, so
nothing counts until two thirds of the guard is gone (absorbed = max(0, consumed - 2 x the cast amount)).

Options that do nothing here: Earthshock Roar (and Earth Shock's Earthen Fury: Earth Shock cannot be cast in Bear
Form, Spell.dbc SPELL_ATTR0_NOT_SHAPESHIFTED, and the guard ends out of it, GuardTick); Rending Maul (Rake is a Cat
Form ability: their Rake on the target means leaving Bear Form); Lifebloom Hide (Lifebloom is a level 64 spell: not
at 60). Defiant Roar is threat, Thunderbear, Packbreaker, Crushing Champion, Stoneguard and Bear's Momentum damage.
Shielding Roots needs their Rejuvenation as Barkskin is cast: the Hero leaves Bear Form for it (Rejuvenation and
Bear Form again: two global cooldowns, no Mauls) before each Barkskin, with no guard up. Ursoc's Challenge: the
Mangled (marked) enemy deals 15% less for 3 sec, a fifth of the pack's damage.

Tank model: see red_communion.py (the same block). Ursoc's Champion is a runes.cpp rune: no Tank Foundation.

Approximations: the pack all in the impact's cone; Rage never short; Maul every main-hand swing (the sheet's 3.3
sec); Stoneguard's Earth Shield heal in every guard; the kit's damage rough (threat context only).
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 41, "Ursoc's Champion", 'tank', 'dixecups'
# Catalog.lua (Rune of Ursoc's Champion), the enum UrsocModifier (runes.cpp:1751-1756).
SLOTS = [
    ['Crushing Champion', 'Packbreaker', 'Unbroken Champion', 'Stoneguard', 'Thunderbear'],
    ['Long Guard', 'Earthen Hide', "Ursoc's Challenge", 'Rending Maul', 'Earthshock Roar'],
    ['Defiant Roar', 'Restoring Force', "Bear's Momentum", 'Lifebloom Hide', 'Shielding Roots'],
]

# ---- the tank model (shared text across the tank modules) ------------------------------------------------------
INCOMING = engine.TANK_INCOMING_PCT / 100.0
PHYSICAL_SHARE = 0.8
TICK = 0.1
RUNE_SHIELD, RUNE_HEALING = engine.RUNE_SHIELD, engine.RUNE_HEALING
# The Tank Foundation: no NPC crits (5% at a same-level Hero with no defense over the cap; melee x2, spells x1.5).
FOUNDATION = PHYSICAL_SHARE * 0.05 / 1.05 + (1 - PHYSICAL_SHARE) * 0.025 / 1.025


class Tank:
    def __init__(self, sim):
        self.sim = sim
        self.hp = sim.p.max_health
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
            sim.reduce(name, fraction, TICK)
            kept *= 1.0 - fraction
        raw = damage = INCOMING * self.hp * TICK * kept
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
URSOC_AP, ABSORBED_SHARE, ABSORBED_MOST_AP, CRUSHING_CHAMPION = 0.75, 1.0, 2.5, 1.3  # :1768
UNBROKEN_CHAMPION, STONEGUARD, THUNDERBEAR_AP = 1.25, 1.2, 0.2                  # :1769
MARK_AP = 0.2                                           # :1770
RESTORING_SHARE = 0.2                                   # :1771
URSOC_TARGETS, PACKBREAKER_TARGETS, MARK_TARGETS = 5, 8, 4                      # :1773
CHALLENGE_LESS = 0.15                                   # patch_runes.py 91918 (-15% damage done)
MOMENTUM_MORE = 0.2                                     # patch_runes.py 91915 (Maul +20%)
ROOTS_SEC = 4.0                                         # patch_runes.py 91917 (4 sec)
FERAL = 1.25 * 1.5                                      # hero_resources.cpp titan_hero_damage_tuning FERAL_SHARE
HOLD_LEFT_PCT = 5.0                                     # Maul released with this little left of the guard

BARKSKIN, MAUL, MANGLE, SWIPE = D.rank_at(22812), D.rank_at(6807), D.rank_at(33878), D.rank_at(779)
THUNDER_CLAP = D.rank_at(6343)
BARKSKIN_LESS = -D.effect(BARKSKIN, 1) / 100.0          # 20%


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap = sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(guard=0.0, guard_until=-1e9, swiped=False, thunder=False, marked=False, momentum=False,
              shifting_until=-1e9, rejuv=False)
    unbroken = pick(0, 'Unbroken Champion')
    roots = pick(2, 'Shielding Roots')
    guard_pre = tank.hp * GUARD_PCT / 100.0 * (EARTHEN_HIDE if pick(1, 'Earthen Hide') else 1.0)

    def guard_up():
        return st['guard'] > 0 and sim.t < st['guard_until']

    def end_guard():
        st.update(guard=0.0, guard_until=-1e9, swiped=False, thunder=False)
        tank.shields.pop("Ursoc's Guard", None)

    def release(scale):
        """Release (runes.cpp:9524-9598)."""
        left = tank.left("Ursoc's Guard")
        absorbed = max(0.0, st['guard'] - left)         # the bug: the cast amount less the tripled left
        blow = (ap * URSOC_AP + min(absorbed * ABSORBED_SHARE, ap * ABSORBED_MOST_AP)) * scale
        if pick(0, 'Crushing Champion'):
            blow *= CRUSHING_CHAMPION
        if pick(0, 'Stoneguard'):               # their Earth Shield healed them in the guard
            blow *= STONEGUARD
        struck = min(n, PACKBREAKER_TARGETS if pick(0, 'Packbreaker') else URSOC_TARGETS)
        rune_strike(sim, "Ursoc's Impact", blow, 'physical', targets=struck)
        if st['thunder']:
            rune_strike(sim, 'Thunderbear', ap * THUNDERBEAR_AP, 'nature', targets=struck)
        if st['marked']:
            st['marked'] = False
            rune_strike(sim, "Ursoc's Impact (mark)", ap * MARK_AP, 'physical', targets=min(n - 1, MARK_TARGETS))
        if pick(2, 'Restoring Force'):
            heal = min(blow * struck * RESTORING_SHARE, tank.hp * RESTORING_CAP_PCT / 100.0)
            tank.heal("Ursoc's Mend", heal * RUNE_HEALING)
        if pick(2, "Bear's Momentum"):
            st['momentum'] = True
        end_guard()

    def guard_gone():                           # used up, or run out (GuardTick: Unbroken Champion's release)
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
        seconds = GUARD_SEC + (LONG_GUARD_SEC if pick(1, 'Long Guard') else 0.0)
        st['guard'] = guard_pre
        st['guard_until'] = sim.t + seconds
        tank.shield("Ursoc's Guard", guard_pre * RUNE_SHIELD, seconds)
        if roots and st['rejuv']:
            st['rejuv'] = False
            tank.shield('Shielding Roots', tank.hp * ROOTS_PCT / 100.0 * RUNE_SHIELD, ROOTS_SEC)
        sim.reduce_cooldown('Barkskin', BARKSKIN_SOONER)

    def lengthen(seconds):
        st['guard_until'] += seconds
        if "Ursoc's Guard" in tank.shields:
            tank.shields["Ursoc's Guard"][1] += seconds

    def mangle(sim):
        sim.hit('Mangle (Bear)', 1.15 * (sim.weapon() + D.effect(MANGLE, 0)) * FERAL, 'physical', 'melee')
        if rune and guard_up():
            st['marked'] = True
            if pick(1, "Ursoc's Challenge"):
                tank.reduce("Ursoc's Challenge", CHALLENGE_LESS / n, CHALLENGE_SEC)

    def swipe(sim):
        sim.hit('Swipe (Bear)', (D.effect(SWIPE, 0) + 0.07 * ap) * FERAL, 'physical', 'melee', targets=n)
        if rune and guard_up() and not st['swiped'] and not pick(1, 'Long Guard'):
            st['swiped'] = True
            lengthen(SWIPE_GUARD_SEC)

    def thunder_clap(sim):
        sim.hit('Thunder Clap', D.effect(THUNDER_CLAP, 0) + D.coefficient(THUNDER_CLAP, 'ap') * ap, 'physical',
                'melee', targets=n)
        if guard_up():
            st['thunder'] = True

    def maul_wanted(sim):
        if sim.t < st['shifting_until']:
            return False                        # out of Bear Form
        if not rune or unbroken or not guard_up():
            return True
        left = tank.left("Ursoc's Guard")
        return left < tank.hp * HOLD_LEFT_PCT / 100.0 or st['guard_until'] - sim.t < sim.p.weapon[2]

    def swing(sim, hand):
        if hand != 'main' or not maul_wanted(sim):
            return
        more = 1.0 + (MOMENTUM_MORE if st['momentum'] else 0.0)
        st['momentum'] = False
        # The swing becomes Maul (the auto attack logged with it is its weapon part's stand-in).
        sim.hit('Maul', (sim.weapon() * (FERAL * more - 1.0) + D.effect(MAUL, 0) * FERAL * more), 'physical',
                'melee')
        sim.counts['Maul'] += 1
        if rune:
            if guard_up() and not unbroken:
                release(1.0)
            sim.reduce_cooldown('Barkskin', MAUL_SOONER)

    sim.on_swing.append(swing)

    def shift_out(sim):
        st['rejuv'] = True

    def rotation(sim):
        if sim.ready('Barkskin') and not (rune and guard_up()):
            if roots and not st['rejuv']:       # Rejuvenation out of Bear Form, then Bear Form again
                st['shifting_until'] = sim.t + 2 * sim.gcd()
                return lambda: sim.use('Rejuvenation + Bear Form', shift_out, gcd=2 * engine.GCD)
            return lambda: sim.use('Barkskin', barkskin, cooldown=D.cooldown(BARKSKIN), gcd=D.gcd(BARKSKIN))
        if sim.ready('Mangle (Bear)'):
            return lambda: sim.use('Mangle (Bear)', mangle, cooldown=D.cooldown(MANGLE))
        if pick(0, 'Thunderbear') and guard_up() and not st['thunder'] and sim.ready('Thunder Clap'):
            return lambda: sim.use('Thunder Clap', thunder_clap, cooldown=D.cooldown(THUNDER_CLAP))
        return lambda: sim.use('Swipe (Bear)', swipe)

    sim.start_autos()
    sim.run(rotation)
