"""A deterministic, expected-value combat simulator for the Legendary Runes (tools/sim/README.md).

Time moves from event to event: casts and the global cooldown keep the Hero busy, cooldowns and buffs expire, damage
and heals over time tick, auto attacks swing. Every hit is its expected value (the chance to land, to crit, the
armor it goes through), never a dice roll, so a run is exact and repeatable; procs are their chance times what they
do. Each rune module (tools/sim/runes/) plays its own rotation on it.
"""

import heapq
import math
import os
from collections import defaultdict
from dataclasses import dataclass, field

# Rune power (src/rune_power.cpp): the runes' own spells' damage, healing and shields.
RUNE_DAMAGE, RUNE_HEALING, RUNE_SHIELD = 2.0, 3.0, 3.0
# A healer's heals (their kit's healer heals and a healer rune's), after every other bonus: rune_power.cpp
# HEALER_HEALING_POWER; shields are not cut. The heal role's score takes it (run.py metric, from 2026-12-28): the
# controlled healer sheet has no healer cut of its own (before, the score counted heals uncut).
HEALER_HEALING = 0.42
# Everything else a player deals to a creature (their abilities, swings, pets): rune_power.cpp PLAYER_DAMAGE_POWER.
PLAYER_DAMAGE = 1.3
# A tank's incoming damage, for their score: this share of maximum health a second before mitigation (a hard Firepit
# pack: 5% left the strong runes all at the ceiling).
TANK_INCOMING_PCT = 15.0
# The tank pack model: each enemy past the first adds this share of a lone enemy's damage (a pack of 5 deals 1.4x, 21%
# a second), and a tank's damage reductions are scored at that incoming (Sim.tank_incoming). On by default;
# TITAN_SIM_PACK=0 turns it off (every enemy count takes TANK_INCOMING_PCT, as before the rune rework).
TANK_PACK_GROWTH = 0.0 if os.environ.get('TITAN_SIM_PACK', '1') == '0' else 0.10
GCD = 1.5
# Effective healing (TITAN_SIM_EFFECTIVE=1 scores healers by it; raw hps otherwise): a 5-ally group takes GROUP_DTPS
# damage a second (TITAN_SIM_DTPS; the tank TANK_SHARE of it, the others the rest evenly), and a heal fills only what
# its ally is missing (at most ALLY_HEALTH). A heal naming its ally (ally=: 0 is the tank) goes there; one that does
# not goes to the most injured (a smart heal: kind to it). Absorbs still count whole.
GROUP_DTPS = float(os.environ.get('TITAN_SIM_DTPS', '8000'))
TANK_SHARE, GROUP, ALLY_HEALTH = 0.4, 5, 12000.0
MELEE_CRIT_MULT, SPELL_CRIT_MULT, HEAL_CRIT_MULT = 2.0, 1.5, 1.5
# The tank runes' damage (2026-12-30): a share of maximum health; the Sworn Aegis, the Silver Aegis and the Sanctified
# Paragon's tank also 1% more for every DEFENSE_PER_PCT Defense rating (all of it: the skill itself sits at its cap),
# DEFENSE_MOST at most (runes.cpp TankHealth, DefenseBonus).
DEFENSE_PER_PCT, DEFENSE_MOST = 10.0, 0.30


def defense_bonus(p):
    """The defense-rating bonus on a tank rune's damage: 1% every DEFENSE_PER_PCT rating, DEFENSE_MOST at most."""
    return min(DEFENSE_MOST, p.defense_rating / DEFENSE_PER_PCT / 100.0)


@dataclass
class Profile:
    """A Hero's character sheet (the numbers it shows already include their gear, buffs and talents)."""
    name: str
    level: int = 60
    strength: float = 0
    agility: float = 0
    stamina: float = 0
    intellect: float = 0
    spirit: float = 0
    armor: float = 0
    attack_power: float = 0
    ranged_attack_power: float = 0
    weapon: tuple = (0, 0, 0)           # main hand: min, max damage (the sheet's, attack power included), speed
    offhand: tuple = None               # (min, max, speed), or None
    ranged: tuple = None
    spell_power: float = 0              # Bonus Damage
    healing_power: float = 0            # Bonus Healing
    melee_crit: float = 0.05            # fractions
    spell_crit: float = 0.05
    haste: float = 0.0                  # from rating, melee and spell alike
    hit: float = 0.0                    # hit chance bonus (fraction)
    expertise: float = 0.0              # dodge and parry chance removed (fraction)
    max_health: float = 10000
    max_mana: float = 10000
    healing_done: float = 1.0           # the healing-done multiplier on core heals (the Healer role's -30%: 0.7)
    dodge: float = None                 # a tank's avoidance (fractions); None: the tank module's assumed sheet
    parry: float = None
    block: float = None
    defense_rating: float = 0           # Defense rating (the tank runes' bonus on it: defense_bonus)
    notes: list = field(default_factory=list)


@dataclass
class Target:
    """The enemies: their count, level (to the Hero's: 0 a same-level enemy, 3 a boss) and armor."""
    count: int = 1
    level_diff: int = 0
    armor: float = 3750.0               # a level 60 warrior creature's (creature_classlevelstats)
    behind: bool = True                 # melee from behind: no dodge, parry or block


class Sim:
    def __init__(self, profile, target=None, duration=180.0):
        self.p = profile
        self.target = target or Target()
        self.duration = duration
        self.t = 0.0
        self.busy_until = 0.0
        self.events = []
        self._seq = 0
        self.cooldowns = {}
        self.auras = {}                 # name -> {'until': t, 'stacks': n, ...}
        self.damage = defaultdict(float)
        self.healing = defaultdict(float)
        self.absorbs = defaultdict(float)
        self.reductions = defaultdict(float)  # source -> fraction-seconds of damage taken reduced
        self.counts = defaultdict(int)
        self.resources = {}             # name -> [value, max, regen per sec]
        self.on_swing = []              # callbacks(sim, hand) after each auto attack
        self.state = {}                 # the rune module's own
        self.effective = defaultdict(float)
        self.deficit = [0.0] * GROUP    # each ally's missing health (the effective view)
        self._dmg_t = 0.0
        # The balancing plan (run.py, TITAN_SIM_PLAN): the kit's own sources (the baseline's), a scale on every other
        # (the rune's own), and a multiplier on the kit abilities the rune amplifies. None: no plan.
        self.kit_sources = None
        self.rune_scale = 1.0
        self.amplify = {}
        self.own_by = {}                # a rune source's own tuning on top of rune_scale (rune_plan.h TUNES, generated)
        self.kit_bonus = 1.0
        self.sustain = None             # a tank rune's own heals and shields (rune_plan.h Rune::Sustain): in place
                                        # of its scale (2026-12-30), so the scale moves its damage alone

    def sustain_planned(self, source):
        """The plan's multiplier on a heal or shield: a tank rune's own take its sustain alone (not its scale), anything
        else the plan's multiplier (planned)."""
        if self.sustain is None or self.kit_sources is None or source in self.amplify or source in self.kit_sources:
            return self.planned(source)
        return self.sustain

    def planned(self, source):
        """The plan's multiplier on a source: an amplified kit ability's, the rune's scale on what the rune makes."""
        if self.kit_sources is None:
            return 1.0
        if source in self.amplify:
            return self.amplify[source]
        if source in self.kit_sources:
            return self.kit_bonus
        return self.rune_scale * self.own_by.get(source, 1.0)

    # ---- time ---------------------------------------------------------------------------------------------------
    def at(self, delay, fn, *args):
        """fn(sim, *args) in delay seconds."""
        self._seq += 1
        heapq.heappush(self.events, (self.t + max(0.0, delay), self._seq, fn, args))

    def every(self, period, fn, until=None, first=None):
        """fn(sim) every period sec (first after `first`, default period) until `until` (absolute) or the end."""
        def tick(sim):
            if until is not None and sim.t > until + 1e-6:
                return
            fn(sim)
            sim.at(period, tick)
        self.at(period if first is None else first, tick)

    def run(self, rotation):
        """rotation(sim) -> None, or a callable doing the next action (it should call use() or cast())."""
        while self.t < self.duration:
            while self.events and self.events[0][0] <= self.t + 1e-9:
                _, _, fn, args = heapq.heappop(self.events)
                fn(self, *args)
            self._regen_to(self.t)
            if self.t + 1e-9 >= self.busy_until:
                action = rotation(self)
                if action:
                    before = self.busy_until
                    action()
                    if self.busy_until > before:
                        continue
            nxt = min([self.events[0][0]] if self.events else [self.duration])
            if self.busy_until > self.t:
                nxt = min(nxt, self.busy_until)
            else:
                nxt = min(nxt, self.t + 0.1)
            self._advance(max(nxt, self.t + 1e-6))
        return self

    def _advance(self, t):
        self._regen_to(t)
        self.t = min(t, self.duration)

    _last_regen = 0.0

    def _regen_to(self, t):
        dt = t - self._last_regen
        if dt > 0:
            for res in self.resources.values():
                res[0] = min(res[1], res[0] + res[2] * dt)
            self._last_regen = t

    # ---- the Hero's actions ---------------------------------------------------------------------------------------
    def hasted(self, seconds):
        return seconds / (1.0 + self.p.haste)

    def gcd(self, base=GCD):
        return max(1.0, self.hasted(base)) if base else 0.0

    def ready(self, name):
        return self.cooldowns.get(name, 0.0) <= self.t + 1e-9

    def cooldown_left(self, name):
        return max(0.0, self.cooldowns.get(name, 0.0) - self.t)

    def start_cooldown(self, name, seconds):
        self.cooldowns[name] = self.t + seconds

    def reduce_cooldown(self, name, seconds):
        if name in self.cooldowns:
            self.cooldowns[name] -= seconds

    def use(self, name, effect=None, cast=0.0, cooldown=0.0, gcd=GCD, hasted_cast=True):
        """Use an ability: busy for its cast (hasted) or the global cooldown, whichever is longer; its effect
        (effect(sim)) lands as the cast ends; its cooldown starts at once."""
        cast_time = self.hasted(cast) if hasted_cast else cast
        self.busy_until = self.t + max(cast_time, self.gcd(gcd) if gcd else 0.0)
        if cooldown:
            self.start_cooldown(name, cooldown)
        self.counts[name] += 1
        if effect:
            if cast_time > 0:
                self.at(cast_time, effect)
            else:
                effect(self)

    def channel(self, name, seconds, ticks, on_tick, cooldown=0.0):
        """A channel: busy for its (hasted) length, on_tick(sim) at each of its ticks."""
        length = self.hasted(seconds)
        self.busy_until = self.t + max(length, self.gcd())
        if cooldown:
            self.start_cooldown(name, cooldown)
        self.counts[name] += 1
        for i in range(1, ticks + 1):
            self.at(length * i / ticks, on_tick)

    # ---- resources ------------------------------------------------------------------------------------------------
    def resource(self, name, start, most, regen):
        self.resources[name] = [float(start), float(most), float(regen)]

    def has(self, name, amount):
        return self.resources[name][0] + 1e-9 >= amount

    def spend(self, name, amount):
        self.resources[name][0] -= amount

    def gain(self, name, amount):
        res = self.resources[name]
        res[0] = min(res[1], res[0] + amount)

    # ---- buffs ----------------------------------------------------------------------------------------------------
    def aura(self, name):
        a = self.auras.get(name)
        return a if a and a['until'] > self.t + 1e-9 else None

    def apply(self, name, seconds, stacks=1, most=None, **data):
        a = self.aura(name)
        if a and most:
            a['stacks'] = min(most, a['stacks'] + stacks)
            a['until'] = self.t + seconds
            a.update(data)
            return a
        self.auras[name] = {'until': self.t + seconds, 'stacks': stacks, **data}
        return self.auras[name]

    def remove(self, name):
        self.auras.pop(name, None)

    def stacks(self, name):
        a = self.aura(name)
        return a['stacks'] if a else 0

    # ---- hits ----------------------------------------------------------------------------------------------------
    def melee_land(self, special=False):
        """Expected share of melee attacks that land (miss, and dodge and parry unless from behind)."""
        miss = max(0.0, 0.05 + 0.01 * self.target.level_diff - self.p.hit)
        if not special and self.p.offhand:
            miss = max(0.0, 0.24 + 0.01 * self.target.level_diff - self.p.hit)       # dual wield's autos
        avoid = 0.0 if self.target.behind else max(0.0, 0.065 - self.p.expertise) + max(0.0, 0.14 - self.p.expertise)
        return max(0.0, 1.0 - miss - avoid)

    def spell_land(self):
        return max(0.0, 1.0 - max(0.0, 0.04 + 0.01 * self.target.level_diff - self.p.hit))

    def armor_factor(self):
        """Physical damage left after the target's armor (Unit::CalcArmorReducedDamage, attacker at the Hero's
        level)."""
        level = self.p.level
        if level > 59:
            level += 4.5 * (level - 59)
        k = 85.0 * level + 400.0
        reduction = min(0.75, self.target.armor / (self.target.armor + k))
        return 1.0 - reduction

    def weapon(self, hand='main'):
        w = self.p.weapon if hand == 'main' else self.p.offhand
        return (w[0] + w[1]) / 2.0

    def normalized(self, hand='main', speed=3.3):
        """A normalized weapon hit's base (weapon damage at its own speed, attack power at a fixed one)."""
        w = self.p.weapon if hand == 'main' else self.p.offhand
        bare = self.weapon(hand) - self.p.attack_power / 14.0 * w[2]
        return bare + self.p.attack_power / 14.0 * speed

    def hit(self, source, amount, school='physical', kind='spell', targets=1, crit=None, rune=False,
            can_crit=True, landed=None, cap=None, exact=False):
        """Damage to `targets` enemies: amount each before armor (physical) and crits. kind: melee (a special),
        auto, ranged, spell or dot (ticks: spell or physical by school, never miss). cap: a tank rune's health-based
        hit, at most this much each after rune power and the plan (runes.cpp HealthCapped, the 2026-12-30 hotfix).
        exact: amount is what lands on each, every multiplier, armor and crit left out (runes.cpp HealthExact: Iron
        Reckoning's impact, through no armor). Returns the expected damage."""
        targets = max(0, min(targets, self.target.count))
        if not targets or amount <= 0:
            return 0.0
        if exact:
            self.damage[source] += amount * targets
            return amount
        if landed is None:
            landed = {'melee': self.melee_land(True), 'auto': self.melee_land(False), 'ranged': self.melee_land(True),
                      'spell': self.spell_land(), 'dot': 1.0}[kind]
        physical = school == 'physical'
        if crit is None:
            crit = self.p.melee_crit if kind in ('melee', 'auto', 'ranged') else self.p.spell_crit
        mult = (MELEE_CRIT_MULT if kind in ('melee', 'auto', 'ranged') else SPELL_CRIT_MULT)
        crit_factor = 1.0 + (crit * (mult - 1.0) if can_crit and kind != 'dot' else 0.0)
        if kind == 'auto':
            crit_factor -= 0.10 * 0.05                       # glancing blows (same level)
        power = (RUNE_DAMAGE if rune else PLAYER_DAMAGE) * self.planned(source)
        if cap is not None:
            amount = min(amount, cap / power)
        value = amount * landed * crit_factor * (self.armor_factor() if physical else 1.0) * targets
        value *= power
        self.damage[source] += value
        return value / targets if targets else 0.0

    def _bleed(self):
        """The group's damage taken up to now (the effective view)."""
        dt = self.t - self._dmg_t
        if dt > 0:
            for a in range(GROUP):
                rate = GROUP_DTPS * (TANK_SHARE if a == 0 else (1 - TANK_SHARE) / (GROUP - 1))
                self.deficit[a] = min(ALLY_HEALTH, self.deficit[a] + rate * dt)
            self._dmg_t = self.t

    def _land(self, source, each, targets, ally):
        """A heal's share on its allies, as much as each is missing (the effective view)."""
        self._bleed()
        if ally is None:
            allies = sorted(range(GROUP), key=lambda a: -self.deficit[a])[:targets]
        elif isinstance(ally, int):
            allies = [ally] * targets
        else:
            allies = list(ally)[:targets]
        for a in allies:
            got = min(each, self.deficit[a])
            self.deficit[a] -= got
            self.effective[source] += got

    def heal(self, source, amount, targets=1, crit=None, rune=False, modifiers=True, can_crit=True, ally=None):
        """Healing to `targets` allies (raw: overhealing not taken out; the effective view beside it). modifiers:
        the Hero's healing-done multiplier applies (a rune's own heal ignores caster modifiers: False). ally: the
        ally index (0 the tank) or indexes it lands on, else the most injured."""
        if amount <= 0 or targets <= 0:
            return 0.0
        crit = self.p.spell_crit if crit is None else crit
        value = amount * (1.0 + (crit * (HEAL_CRIT_MULT - 1.0) if can_crit else 0.0)) * targets
        if modifiers:
            value *= self.p.healing_done
        if rune:
            value *= RUNE_HEALING
        value *= self.sustain_planned(source)
        self.healing[source] += value
        self._land(source, value / targets, targets, ally)
        return value / targets

    def shield(self, source, amount, rune=False):
        value = amount * (RUNE_SHIELD if rune else 1.0) * self.sustain_planned(source)
        self.absorbs[source] += value
        return value

    def heal_landed(self, source, value):
        """A heal on the tank as it landed (a tank module's: the plan already in its amount, what was missing)."""
        self.healing[source] += value
        self._land(source, value, 1, None)

    def shield_landed(self, source, value):
        """What a tank module's shield absorbed (the plan already in the shield as it was laid)."""
        self.absorbs[source] += value

    def tank_incoming(self):
        """A tank's raw incoming, a share of maximum health a second: TANK_INCOMING_PCT, grown by the pack model."""
        return TANK_INCOMING_PCT / 100.0 * (1.0 + TANK_PACK_GROWTH * (self.target.count - 1))

    def reduce(self, source, fraction, seconds):
        """Damage taken reduced by fraction for seconds (from now; clipped at the fight's end). A tank rune with a
        sustain keeps its own reductions as they are (the game's plan scales damage, heals and shields, not them)."""
        if self.sustain is None or self.kit_sources is None or source in self.amplify or source in self.kit_sources:
            fraction *= self.planned(source)
        self.reductions[source] += fraction * max(0.0, min(seconds, self.duration - self.t))

    # ---- autos ----------------------------------------------------------------------------------------------------
    def start_autos(self, school='physical'):
        def swing(sim, hand):
            w = self.p.weapon if hand == 'main' else self.p.offhand
            self.hit('Auto attack', self.weapon(hand) * (0.5 if hand == 'off' else 1.0), school, 'auto')
            for cb in self.on_swing:
                cb(self, hand)
            self.at(self.hasted(w[2]), swing, hand)
        self.at(0.0, swing, 'main')
        if self.p.offhand:
            self.at(0.2, swing, 'off')

    # ---- results --------------------------------------------------------------------------------------------------
    def result(self):
        d = max(1e-9, self.duration)
        kept = 1.0
        for v in self.reductions.values():
            kept *= 1.0 - min(0.95, v / d)
        reduction = 1.0 - kept
        sustain = 100.0 * (sum(self.healing.values()) + sum(self.absorbs.values())) / d / max(1.0, self.p.max_health)
        return {
            'reduction': reduction,
            'reductions': {k: v / d for k, v in self.reductions.items()},
            # A tank's score: the share of maximum health a second their rune keeps off them (healed, absorbed, or
            # not taken from their incoming: TANK_INCOMING_PCT, grown by the pack model).
            'mitigated_pct': sustain + 100.0 * self.tank_incoming() * reduction,
            'dps': sum(self.damage.values()) / d,
            'hps': sum(self.healing.values()) / d,
            'ehps': sum(self.effective.values()) / d,
            'effective': {k: v / d for k, v in sorted(self.effective.items(), key=lambda kv: -kv[1])},
            'aps': sum(self.absorbs.values()) / d,
            'sustain_pct': sustain,
            'damage': {k: v / d for k, v in sorted(self.damage.items(), key=lambda kv: -kv[1])},
            'healing': {k: v / d for k, v in sorted(self.healing.items(), key=lambda kv: -kv[1])},
            'absorbs': {k: v / d for k, v in sorted(self.absorbs.items(), key=lambda kv: -kv[1])},
            'casts': dict(self.counts),
        }
