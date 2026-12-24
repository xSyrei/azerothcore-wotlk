"""Shared helpers for batch D's caster runes (30, 31, 34, 35, 36, 37): kept out of engine.py on purpose (a module
starting with '_' is not a rune: run.py skips it).

- src/rune_power.cpp:34 (PLAYER_DAMAGE_POWER 1.3) and :49-54 (DamagePower): every damage spell of a player's on a
  creature that is not one of the runes' own (rune_power.h's DAMAGE list) is raised 1.3 times; the runes' own are
  raised RUNE_DAMAGE_POWER (2.0) instead, never both. The engine applies both (engine.PLAYER_DAMAGE / RUNE_DAMAGE).
- The hook runs in Unit::CalculateSpellDamageTaken (Unit.cpp:1518) before the crit, and a spell script's AfterHit
  GetHitDamage() is the damage dealt (Spell.cpp:2973: crit, the 1.3 and everything in it): a rune share of a hit
  (an Icicle of a Frostbolt, the Ember of a Pyroblast, the Orb of an Arcane Barrage) is a share of that.
- The runes' strikes (client-patch/patch_runes.py:634 strike()): SPELL_ATTR3_ALWAYS_HIT and IGNORE_CASTER_MODIFIERS
  (no spell power added: Unit.cpp:10118), they can crit unless patch_runes.py:2869-2876 gives them
  SPELL_ATTR2_CANT_CRIT; their crit chance is their caster's (Spell.cpp:8781-8794): the Hero's, or the original
  caster's when one is passed (the Orb, a Hollow Echo: the Hero's).
- RuneDot: the runes' damage over time (runes.cpp:7286 AddDot, :12450 spell_titan_rune_dot): a tick a second on its
  own timer; a new application keeps what is left of the old one, up to twice a fresh one, over the new duration.
"""

import math

from engine import Sim

def core(sim, source, amount, school='arcane', targets=1, kind='spell'):
    """A core spell's hit (not one of the runes': the engine's 1.3 on it). Returns the expected damage dealt to each
    target (miss, crit and the 1.3 in it): what a rune's share of the hit is taken from."""
    return sim.hit(source, amount, school, kind, targets=targets)


def rune(sim, source, amount, school='arcane', targets=1, crit=None, can_crit=True):
    """A rune strike (always hits; rune power's 2.0 in the engine). Returns the expected damage to each target."""
    return sim.hit(source, amount, school, 'spell', targets=targets, crit=crit, rune=True, can_crit=can_crit,
                   landed=1.0)


def power(sim, base, coef):
    return base + coef * sim.p.spell_power


class RuneDot:
    """runes.cpp:7286 AddDot over :7275 DotLeft: a rune damage over time on a target (key), ticking each second
    (add's most: AddDot's other cap, else twice the fresh one)."""

    def __init__(self, sim, source, school, crit=None, can_crit=True):
        self.sim, self.source, self.school, self.crit, self.can_crit = sim, source, school, crit, can_crit
        self.state = {}             # key -> [tick, until, targets, running]

    def left(self, key):
        s = self.state.get(key)
        if not s or s[1] <= self.sim.t + 1e-9:
            return 0.0
        return s[0] * math.floor((s[1] - self.sim.t) + 1e-6)

    def add(self, key, fresh, seconds, targets=1, most=None):
        total = min(self.left(key) + fresh, 2.0 * fresh if most is None else most)
        tick = total / max(1, int(seconds))
        s = self.state.get(key)
        running = s is not None and s[3] and s[1] > self.sim.t + 1e-9
        self.state[key] = [tick, self.sim.t + seconds, targets, running]
        if not running:
            self.state[key][3] = True
            self.sim.at(1.0, self._tick, key)

    def set(self, key, tick, seconds, targets=1):
        """runes.cpp Lasting with an amount: the tick set outright (Lingering Equation), the timer kept."""
        s = self.state.get(key)
        running = s is not None and s[3] and s[1] > self.sim.t + 1e-9
        self.state[key] = [tick, self.sim.t + seconds, targets, running]
        if not running:
            self.state[key][3] = True
            self.sim.at(1.0, self._tick, key)

    def _tick(self, sim, key):
        s = self.state[key]
        if sim.t > s[1] + 1e-6:
            s[3] = False
            return
        rune(sim, self.source, s[0], self.school, targets=s[2], crit=self.crit, can_crit=self.can_crit)
        if sim.t + 1.0 <= s[1] + 1e-6:
            sim.at(1.0, self._tick, key)
        else:
            s[3] = False


def best_of(sim, strategies, play, planned=False):
    """A good player's pick: each strategy played on a trial fight like this one, the best (by damage) played on
    sim. play(sim, strategy) sets up and runs the fight. planned: the trial fights carry sim's balancing plan (its
    rune scale, kit bonus and amplified abilities) too; without it they are judged unscaled, and a plan that halves
    the rune's own strikes can pick a strategy that loses (the Shattered Sun's Dusk, 2026-12-24)."""
    if len(strategies) == 1:
        play(sim, strategies[0])
        return strategies[0]
    best, value = None, -1.0
    for strategy in strategies:
        trial = Sim(sim.p, sim.target, sim.duration)
        if planned:
            trial.kit_sources, trial.rune_scale = sim.kit_sources, sim.rune_scale
            trial.kit_bonus, trial.amplify = sim.kit_bonus, sim.amplify
        play(trial, strategy)
        dps = trial.result()['dps']
        if dps > value:
            best, value = strategy, dps
    play(sim, best)
    sim.state['strategy'] = best
    return best


# ---- a fire mage's kit (Living Bomb, Flamestrike, Fire Blast, Fireball), the same with or without the rune --------
def _rank(first):
    import data as D
    return D.rank_at(first)


def periodic(sim, source, spell_id, index, school, targets=1, coef_kind='dot', extra=1.0):
    """A core spell's damage over time (effect index): its ticks as the game data has them, each landing as the
    cast did (the land chance once, no crits). Returns when it ends."""
    import data as D
    per_tick = power(sim, D.effect(spell_id, index), D.coefficient(spell_id, coef_kind) or 0.0) * extra
    period = D.amplitude(spell_id, index) / 1000.0
    ticks = int(round(D.duration(spell_id) / period))
    land = sim.spell_land()
    for i in range(1, ticks + 1):
        sim.at(period * i, lambda s: core(s, source, per_tick * land, school, targets=targets, kind='dot'))
    return sim.t + period * ticks


def living_bomb(sim, targets_hit):
    """Living Bomb (44457, a talent ability: from level 60, wildcard.cpp TALENT_ABILITIES): 4 ticks over 12 sec,
    then its blast (44461) on every enemy about the target (targets_hit). Returns when it ends."""
    import data as D
    bomb = _rank(44457)
    ends = periodic(sim, 'Living Bomb', bomb, 0, 'fire')
    blast = power(sim, D.effect(44461, 0), D.coefficient(44461))
    sim.at(ends - sim.t, lambda s: core(s, 'Living Bomb (blast)', blast, 'fire', targets=targets_hit))
    return ends


FLAMESTRIKE_SHARE = 1.15     # src/hero_resources.cpp:551-552 (titan_hero_damage_tuning: Flamestrike 15% more)


def flamestrike(sim, targets):
    """Flamestrike at 60 (10216): its blast and its burning ground, 15% more for a Hero. Returns when it ends."""
    import data as D
    fs = _rank(2120)
    core(sim, 'Flamestrike', power(sim, D.effect(fs, 0), D.coefficient(fs)) * FLAMESTRIKE_SHARE, 'fire',
         targets=targets)
    return periodic(sim, 'Flamestrike', fs, 1, 'fire', targets=targets, extra=FLAMESTRIKE_SHARE)
