"""Rune of Astral Convergence (40), spell damage: src/runes.cpp Mark, SolarFlare, ConvergenceWrath, ConvergenceBolt,
ConvergenceFrostbolt, ConvergenceStarfire, AdvanceRupture, EventideTick (runes.cpp:9212-9452; constants at
runes.cpp:1723-1745); hooked from spell_titan_rune_starfire (runes.cpp:13336), spell_titan_rune_wrath
(runes.cpp:13364) and spell_titan_rune_extended_hit (Lightning Bolt, Frostbolt: runes.cpp:13485-13521).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster; Dixecups'
spell power is too low for a spell damage rune.

The Hero plays a Balance kit at 60: Moonfire and Insect Swarm kept up, Starfire the filler (the baseline: the same,
no rune). With the rune: Wrath leaves Sunlight, Starfire on it collides (80% of spell power) and leaves Moonlight,
Wrath on that flares (40%) and leaves Sunlight again; the rotation alternates them on the main target (or, in the
pack, Wraths on 3 or 5 enemies then a Starfire on each: whichever deals more): each combination is run with every
candidate rotation and the best kept. Every option works on the rune's own kit (the own-kit pass).

Approximations:
- Rune power: Lunar Collision (91323), Solar Flare (91324), Astral Rupture's tick (91326) and Eventide (91339) are
  on rune_power.h's damage list: doubled; they cannot crit (patch_runes.py:1479, 2874) and always hit. The Hero's
  own spells take rune_power.cpp's PLAYER_DAMAGE_POWER (1.3, rune_power.cpp:34): engine.hit applies both.
  ConvergencePower: spell power (2681, above Starfire's average).
- A Wrath or Starfire that misses leaves no mark: the rune's damage is scaled by the chance to land, the marks are
  not.
- Distance 25 yards: Wrath and Lightning Bolt 1.25 sec in flight, Frostbolt 0.89; Starfire hits as it is cast.
- Pack: all 5 within 6 yards of each other (Converging Skies, Crossed Horizons, Eventide, the Moonfire echo).
- Eventide's field ticks 4 times: its timer gets the update's diff in the same update the flare opens it
  (EventideTick after the spell's hit), so the 4th tick comes one update before the 4 sec end.
- Starfall and Hurricane are not played. A collision alone (no other enemy within 8 yards: one enemy) deals 30% more
  (LoneCollision). The server has no Moonfire echo and no Insect Swarm extension any more (2026-12-24: dropped
  here too).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 40, 'Astral Convergence', 'damage', 'healer'
# Three a slot (2026-12-24): 1 burst, 2 sustained, 3 how the build plays.
SLOTS = [
    ['Perfect Alignment', 'Converging Skies', 'Lunar Aftershock'],
    ['Eventide', 'Astral Rupture', 'Solar Return'],
    ['Crossed Horizons', 'Long Twilight', 'Steady Orbit'],
]

# runes.cpp, Astral Convergence's tuning.
MARK_SEC, LONG_TWILIGHT_SEC, RUPTURE_SEC = 18.0, 22.0, 6.0
EVENTIDE_SEC, EVENTIDE_TICK, TWILIGHT_STEP_SEC = 4.0, 1.0, 1.0
COLLISION_POWER, FLARE_POWER, LONE_COLLISION = 1.0, 0.4, 1.3
SPLASH_SHARE, SPLASH_TARGETS = 0.9, 4                   # the collision on the others within 8 yards
FLARE_SPLASH, FLARE_TARGETS = 0.75, 4                   # the flare on the others within 8 yards
EVENTIDE_TARGETS = 5
# Its options.
PERFECT_ALIGNMENT, CONVERGING = 1.3, 1.3                # Converging Skies: both splashes 30% more, 12 yards
AFTERSHOCK_SEC, AFTERSHOCK_SHARE, AFTERSHOCK_TARGETS = 2.0, 0.3, 5
EVENTIDE_POWER, RUPTURE_SHARE, SOLAR_RETURN = 0.1, 1.5, 2.0
CROSSED_MOON_SEC, CROSSED = 6.0, 1.8                    # the splash leaves Moonlight; the flare's splash on it x1.8
TWILIGHT_STEP, TWILIGHT_MOST = 0.05, 0.25               # Long Twilight: 5% a second of Sunlight, 25% at most
STEADY_SPEED = 0.5                                      # Steady Orbit: the next Wrath or Starfire 50% faster

EVENTIDE_TICKS = 4                                      # EventideTick (runes.cpp:9434): see the docstring
BUFF_SEC = 5.0                                          # Steady Orbit's 5 sec (patch_runes.py)

DISTANCE = 25.0
STARFIRE, WRATH, MOONFIRE, SWARM = D.rank_at(2912), D.rank_at(5176), D.rank_at(8921), D.rank_at(5570)


def travel(spell_id):
    s = D._float(D.row(spell_id)[D.F['Speed']])
    return DISTANCE / s if s > 0 else 0.0


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    """The rotations a good player would weigh (each run; the best kept)."""
    spread = ((True, True), (False, True), (False, False)) if count > 1 else ((True, True),)
    if picks is None:
        return [{'moonfire_all': m, 'swarm_all': w} for m, w in spread]
    names = {SLOTS[s][picks[s]] for s in range(3)}
    out = []
    for m in spread:
        for batch in ((1, 3, 5) if count > 1 else (1,)):
            out.append({'moonfire_all': m[0], 'swarm_all': m[1], 'batch': batch})
    return out


def trial(sim):
    """A fresh Sim as the one given, with its balancing plan (the rotation is chosen as it is scored)."""
    fresh = Sim(sim.p, sim.target, sim.duration)
    for name in ('kit_sources', 'rune_scale', 'kit_bonus', 'amplify'):
        if hasattr(sim, name):
            setattr(fresh, name, getattr(sim, name))
    return fresh


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(trial(sim), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp = sim.p.spell_power
    land = sim.spell_land()
    enemies = list(range(sim.target.count))
    st = sim.state
    st.update(opener=True, phase='W', eventide=0)
    dots = {}
    marks = {e: {'sun': -1.0, 'sun_start': 0.0, 'moon': -1.0, 'sun_at': None} for e in enemies}

    def others(e):
        return [o for o in enemies if o != e]

    # ---- damage over time ---------------------------------------------------------------------------------------
    def dot_active(name, enemy):
        d = dots.get((name, enemy))
        return d is not None and d['until'] > sim.t + 1e-9

    def dot_left(name, enemy):
        d = dots.get((name, enemy))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_apply(name, enemy, tick, period, seconds, school, rune_dot=False):
        d = dots.get((name, enemy))
        if d and d['alive'] and d['until'] > sim.t + 1e-9:
            d.update(until=sim.t + seconds, tick=tick, ext=0.0)
            return d
        d = {'until': sim.t + seconds, 'tick': tick, 'alive': True, 'ext': 0.0}
        dots[(name, enemy)] = d

        def tick_fn(s):
            if s.t > d['until'] + 1e-6 or dots.get((name, enemy)) is not d:
                d['alive'] = False
                return
            s.hit(name, d['tick'], school, 'dot', rune=rune_dot)
            s.at(period, tick_fn)
        sim.at(period, tick_fn)
        return d

    def rune_dot(name, enemy, fresh, seconds, school='arcane'):
        """AddDot (runes.cpp:7290): what is left kept, up to twice a fresh one; a tick a second."""
        d = dots.get((name, enemy))
        left = d['tick'] * int(dot_left(name, enemy) + 1e-6) if d and dot_active(name, enemy) else 0.0
        total = min(left + fresh, 2.0 * fresh)
        dot_apply(name, enemy, total / seconds, 1.0, seconds, school, rune_dot=True)

    # ---- hits -----------------------------------------------------------------------------------------------------
    def core(source, amount, school='arcane'):
        return sim.hit(source, amount, school, 'spell')

    def rune_strike(source, amount, school='arcane', targets=1):
        if amount > 0 and targets > 0:
            sim.hit(source, amount, school, 'spell', targets=targets, rune=True, can_crit=False, landed=1.0)

    def moonfire_tick():
        return (D.effect(MOONFIRE, 0) + coef(MOONFIRE, 'dot') * sp)

    def moonfire(enemy):
        def effect(s):
            core('Moonfire', D.effect(MOONFIRE, 1) + coef(MOONFIRE) * sp)
            dot_apply('Moonfire (over time)', enemy, moonfire_tick(), D.amplitude(MOONFIRE, 0) / 1000.0,
                      D.duration(MOONFIRE), 'arcane')
        return effect

    def swarm(enemy):
        def effect(s):
            tick = (D.effect(SWARM, 0) + coef(SWARM, 'dot') * sp)
            dot_apply('Insect Swarm', enemy, tick, D.amplitude(SWARM, 0) / 1000.0, D.duration(SWARM), 'nature')
        return effect

    # ---- the rune -------------------------------------------------------------------------------------------------
    def mark_ms():
        return LONG_TWILIGHT_SEC if has('Long Twilight') else MARK_SEC

    def sunlit(e):
        return marks[e]['sun'] > sim.t + 1e-9

    def moonlit(e):
        return marks[e]['moon'] > sim.t + 1e-9

    def mark_sun(e):
        marks[e].update(sun=sim.t + mark_ms(), sun_start=sim.t)

    def advance_rupture(e):
        d = dots.get(('Astral Rupture', e))
        if d and d['alive'] and d['until'] > sim.t + 1e-9:
            sim.hit('Astral Rupture', d['tick'], 'arcane', 'dot', rune=True)
            d['until'] -= 1.0

    def eventide_tick(s, field):
        if True:                                        # CHANGED: fields overlap
            rune_strike('Eventide', sp * EVENTIDE_POWER, targets=min(EVENTIDE_TARGETS, len(enemies)))

    def solar_flare(e, scale, bolt):
        marks[e]['moon'] = -1.0
        flare = sp * FLARE_POWER * scale * (SOLAR_RETURN if has('Solar Return') else 1.0)
        rune_strike('Solar Flare', flare * land, 'nature')
        fshare = FLARE_SPLASH * (CONVERGING if has('Converging Skies') else 1.0)
        for o in others(e)[:FLARE_TARGETS]:
            boost = CROSSED if has('Crossed Horizons') and marks[o]['moon'] > sim.t + 1e-9 else 1.0
            if boost > 1.0:
                marks[o]['moon'] = -1.0
            rune_strike('Solar Flare (splash)', flare * fshare * boost * land, 'nature')
        advance_rupture(e)
        if has('Steady Orbit'):
            sim.apply('Steady Orbit', BUFF_SEC)
        if has('Eventide'):
            st['eventide'] += 1
            for i in range(EVENTIDE_TICKS):
                sim.at(EVENTIDE_TICK * (i + 1) - 0.01, eventide_tick, st['eventide'])

    def wrath_lands(s, e):
        marks[e]['sun_at'] = None
        core('Wrath', D.effect(WRATH, 0) + coef(WRATH) * sp, 'nature')
        if not rune:
            return
        if moonlit(e):
            solar_flare(e, 1.0, False)
        mark_sun(e)

    def collide(e):
        bonus = 1.0
        if has('Long Twilight'):
            held = sim.t - marks[e]['sun_start']
            bonus += min(TWILIGHT_MOST, TWILIGHT_STEP * int(held / TWILIGHT_STEP_SEC + 1e-9))
        marks[e]['sun'] = -1.0
        collision = sp * COLLISION_POWER * bonus * (PERFECT_ALIGNMENT if has('Perfect Alignment') else 1.0) * land
        share = SPLASH_SHARE * (CONVERGING if has('Converging Skies') else 1.0)
        splashed = others(e)[:SPLASH_TARGETS]
        main = collision * (LONE_COLLISION if not others(e) else 1.0)
        if has('Astral Rupture'):
            rune_dot('Astral Rupture', e, main * RUPTURE_SHARE, RUPTURE_SEC)
            for o in splashed:
                rune_dot('Astral Rupture', o, collision * share * RUPTURE_SHARE, RUPTURE_SEC)
        else:
            rune_strike('Lunar Collision', main)
            rune_strike('Lunar Collision (splash)', collision * share, targets=len(splashed))
        if has('Crossed Horizons'):
            for o in splashed:
                if not sunlit(o):
                    marks[o]['moon'] = sim.t + CROSSED_MOON_SEC
        if has('Lunar Aftershock'):
            sim.at(AFTERSHOCK_SEC, lambda s2, c=collision: rune_strike('Lunar Aftershock', c * AFTERSHOCK_SHARE,
                                                                     targets=min(AFTERSHOCK_TARGETS, len(enemies))))
        marks[e]['moon'] = sim.t + mark_ms()

    def starfire(e):
        def effect(s):
            core('Starfire', D.effect(STARFIRE, 0) + coef(STARFIRE) * sp)
            if rune and sunlit(e):
                collide(e)
            elif rune and st['opener']:                 # the caster's opener: the first Starfire collides unlit
                st['opener'] = False
                marks[e]['sun_start'] = s.t
                collide(e)
        return effect

    # ---- the rotation ----------------------------------------------------------------------------------------------
    def instant(spell):
        """Steady Orbit (the next Wrath or Starfire 50% faster): spent as the cast begins."""
        base = D.cast_time(STARFIRE if spell == 'Starfire' else WRATH)
        if sim.aura('Steady Orbit'):
            return base * (1 - STEADY_SPEED), 'Steady Orbit'
        return base, None

    def cast_wrath(e):
        cast, spent = instant('Wrath')
        if spent:
            sim.remove(spent)

        def effect(s):
            marks[e]['sun_at'] = s.t + travel(WRATH)
            s.at(travel(WRATH), wrath_lands, e)
        return lambda: sim.use('Wrath', effect, cast=cast)

    def cast_starfire(e):
        cast, spent = instant('Starfire')
        if spent:
            sim.remove(spent)
        return lambda: sim.use('Starfire', starfire(e), cast=cast)

    def rotation(sim):
        for enemy in (enemies if policy.get('moonfire_all', True) else enemies[:1]):
            if dot_left('Moonfire (over time)', enemy) < 1.0:
                return lambda e=enemy: sim.use('Moonfire', moonfire(e))
        for enemy in (enemies if policy.get('swarm_all', True) else enemies[:1]):
            if dot_left('Insect Swarm', enemy) < 1.0:
                return lambda e=enemy: sim.use('Insect Swarm', swarm(e))
        if not rune:
            return lambda: sim.use('Starfire', starfire(0), cast=D.cast_time(STARFIRE))
        if st['opener']:                                # the caster's opener: Starfire first, colliding unlit
            cast, _ = instant('Starfire')
            return lambda: sim.use('Starfire', starfire(0), cast=cast)
        batch = enemies[:policy.get('batch', 1)]
        lit = [e for e in batch if sunlit(e) or marks[e]['sun_at'] is not None]
        if st['phase'] == 'W' and len(lit) == len(batch):
            st['phase'] = 'S'
        if st['phase'] == 'S' and not lit:
            st['phase'] = 'W'
        if st['phase'] == 'W':
            e = next(e for e in batch if e not in lit)
            return cast_wrath(e)
        cast, _ = instant('Starfire')
        ready = [e for e in lit if sunlit(e) or (marks[e]['sun_at'] or 0.0) <= sim.t + sim.hasted(cast)]
        if not ready:
            return None
        e = ready[0]
        return cast_starfire(e)

    sim.run(rotation)
    return sim
