"""Rune of the Shattered Sun (31), ranged spell damage (its third rework: .agents/plans/mage-runes-v3/
mage-runes-v3.SUN.md): src/runes.cpp SunCast (the rise, the Eclipse's shatter, the pushes), SunHit (Sear and
Moonfrost), SunMore (Dawn's and Dusk's 25%), SunTick (the cycle); spell_titan_rune_shattered_sun.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit: Fireball (25306), Frostbolt (25304), Fire Blast (10199), Ice Lance (30455); Flamestrike, Blizzard and
Frostfire Bolt when an option needs them. Without the rune: Fireball.

The rune (its hits rune strikes):
- A sun rides over the Hero: it rises with their first Fire or Frost spell (which shatters it), then turns between
  Dawn and Dusk, 8 sec each, with a 2 sec Eclipse between them.
- Dawn: Fire spells 25% more, Fireball casts 20% faster, and each Fireball or Fire Blast sears every other enemy
  within 8 yards of its target for 25% of its hit.
- Dusk: Frost spells 25% more, Frostbolt casts 20% faster, and each Frostbolt or Ice Lance strikes its target again
  as Moonfrost for 50% of its hit.
- The Eclipse: the first Fire or Frost spell cast in it shatters the sun (Frostfire, a share of spell power, to its
  target and every enemy within 10 yards); a Fire spell brings Dawn next, a Frost spell Dusk (Frostfire Bolt the
  other half). Unshattered, the sun turns to the other half.
- Fire Blast and Ice Lance push the sun 3 sec on, twice a half.
Options: SLOTS below.

Approximations: 5 enemies clumped within 8 yards; a spell's school at the time it lands (its cast time from when it
starts); the player's plan by trial: which half they keep (Dawn, Dusk, or each in turn) and how many pushes a half
(0-2).
"""

import data as D
from runes._batch_d_caster import best_of, core, flamestrike, power, rune

RUNE, NAME, ROLE, PROFILE = 31, 'Shattered Sun', 'damage', 'healer'
SLOTS = [
    ['Kindling Dawn', 'Blazing Dawn', 'Wildfire Dawn', 'Warm Dawn', 'Midsummer'],
    ['Deep Dusk', 'Howling Dusk', 'Shattering Dusk', 'Twilight Ward', 'Midwinter'],
    ['Long Eclipse', 'Burning Ice', 'Total Eclipse', 'Orbiting Shards', 'Frostfire Eclipse'],
]

# ---- the core (v3) --------------------------------------------------------------------------------------------
HALF_S, ECLIPSE_S, HALF_MORE, HALF_QUICK = 8.0, 2.0, 1.25, 0.8
SEAR_SHARE, MOONFROST_SHARE, SHATTER_POWER = 0.15, 0.3, 0.45
PUSH_S, PUSHES_MOST = 3.0, 1
# ---- the options ---------------------------------------------------------------------------------------------
KINDLING_STEP, KINDLING_MOST = 0.06, 5          # Kindling Dawn: each Fireball at Dawn the next 6% more (5 most)
BLAZING_COUNT = 1                               # Blazing Dawn: an instant Flamestrike a Dawn
WILDFIRE_SHARE = 0.18                           # Wildfire Dawn: Sear 18%
MIDSUMMER_MORE, MIDWINTER_MORE = 1.35, 1.5      # Midsummer 35% more, Midwinter 50%
DEEP_SHARE = 0.45                               # Deep Dusk: Moonfrost 45%
HOWLING_MORE = 1.6                              # Howling Dusk: Blizzard 60% more at Dusk
SHATTERING_SHARE = 0.25                         # Shattering Dusk: Moonfrost bursts on the others for half
LONG_ECLIPSE_S, LONG_SHATTERS, LONG_SECOND = 3.0, 2, 1.0   # Long Eclipse: 3 sec, two shatters
BURNING_POWER, BURNING_S = 0.12, 4              # Burning Ice: a tick a second
TOTAL_EVERY, TOTAL_MORE = 3, 2.0                # Total Eclipse: every third shatter, 100% more
ORBIT_SHARDS, ORBIT_POWER, ORBIT_S = 3, 0.4, 10.0
FROSTFIRE_MORE, FROSTFIRE_SHATTER = 1.3, 1.5    # Frostfire Eclipse: 30% more; its shatter 50% more

FIREBALL, FROSTBOLT, ICE_LANCE, FIRE_BLAST = D.rank_at(133), D.rank_at(116), D.rank_at(30455), D.rank_at(2136)
FROSTFIRE, BLIZZARD = D.rank_at(44614), D.rank_at(10)
BLIZZARD_TICK = D.row(BLIZZARD)[D.E['Trigger'] + 1]
FIRE, FROST, BOTH = 'fire', 'frost', 'frostfire'


def simulate(sim, picks):
    if picks is None:
        best_of(sim, ['fireball'], lambda s, strategy: play(s, picks, strategy))
        return
    strategies = [(keep, pushes) for keep in ('dawn', 'dusk', 'swing') for pushes in range(PUSHES_MOST + 1)]
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    sp = sim.p.spell_power
    st = sim.state
    keep, push_plan = strategy if rune_on else ('dawn', 0)
    eclipse_s = LONG_ECLIPSE_S if pick(2, 'Long Eclipse') else ECLIPSE_S
    st.update(phase='down', ends=0.0, last='dusk', pushes=0, kindled=0, shattered=0, shatters=0, orbits=0,
              orbit_until=0.0, blazing=0, burning_until=0.0)

    # ---- the sun ------------------------------------------------------------------------------------------------
    def half_more(half):
        if half == 'dawn':
            return MIDSUMMER_MORE if pick(0, 'Midsummer') else HALF_MORE
        return MIDWINTER_MORE if pick(1, 'Midwinter') else HALF_MORE

    def begin(phase):
        st['phase'] = phase
        if phase == 'eclipse':
            st['ends'] = sim.t + eclipse_s
            st['shattered'] = 0
        else:
            st['ends'] = sim.t + HALF_S
            st['last'], st['pushes'], st['kindled'], st['blazing'] = phase, 0, 0, 0

    def advance():
        while st['phase'] != 'down' and sim.t >= st['ends'] - 1e-9:
            if st['phase'] == 'eclipse':
                begin('dusk' if st['last'] == 'dawn' else 'dawn')
            else:
                begin('eclipse')

    def phase_at(t):
        """The phase at time t, as things stand (no pushes)."""
        phase, ends, last = st['phase'], st['ends'], st['last']
        while phase != 'down' and t >= ends - 1e-9:
            if phase == 'eclipse':
                phase, ends = ('dusk' if last == 'dawn' else 'dawn'), ends + HALF_S
                last = phase
            else:
                phase, ends = 'eclipse', ends + eclipse_s
        return phase

    def shatter(school):
        st['shatters'] += 1
        more = TOTAL_MORE if pick(2, 'Total Eclipse') and st['shatters'] % TOTAL_EVERY == 0 else 1.0
        if st['shattered']:
            more *= LONG_SECOND
        if pick(2, 'Frostfire Eclipse') and school == BOTH:
            more *= FROSTFIRE_SHATTER
        rune(sim, 'Shatter', sp * SHATTER_POWER * more, 'frost', targets=n)
        if pick(2, 'Burning Ice'):
            st['burning_until'] = sim.t + BURNING_S
        if pick(2, 'Orbiting Shards'):
            st['orbits'], st['orbit_until'] = ORBIT_SHARDS, sim.t + ORBIT_S
        nxt = 'dawn' if school == FIRE else 'dusk' if school == FROST else ('dusk' if st['last'] == 'dawn'
                                                                              else 'dawn')
        st['shattered'] += 1
        most = LONG_SHATTERS if pick(2, 'Long Eclipse') else 1
        if st['phase'] == 'down' or st['shattered'] >= most:
            begin(nxt)
        else:
            st['last'] = 'dusk' if nxt == 'dawn' else 'dawn'     # the Eclipse's end turns to nxt

    def cast_done(school):
        """A Fire or Frost spell cast: the rise, or the Eclipse's shatter."""
        if not rune_on:
            return
        advance()
        if st['phase'] in ('down', 'eclipse'):
            shatter(school)

    def push():
        advance()
        if st['phase'] in ('dawn', 'dusk') and st['pushes'] < PUSHES_MOST:
            st['pushes'] += 1
            st['ends'] = max(sim.t, st['ends'] - PUSH_S)
            advance()

    def burning_tick(sim):
        if st['burning_until'] > sim.t + 1e-9:
            rune(sim, 'Burning Ice', sp * BURNING_POWER, 'frost', targets=n)

    sim.every(1.0, burning_tick)

    def more_for(school):
        advance()
        phase = st['phase']
        if phase == 'dawn' and school in (FIRE, BOTH):
            return half_more('dawn')
        if phase == 'dusk' and school in (FROST, BOTH):
            return half_more('dusk')
        if phase == 'eclipse' and pick(2, 'Long Eclipse'):
            return HALF_MORE                            # Long Eclipse: both halves' 25% hold through it
        return 1.0

    def after_hit(school, dealt, single=True):
        """Sear (Dawn), Moonfrost (Dusk), an Orbiting Shard."""
        if not rune_on:
            return
        phase = st['phase']
        if single and phase == 'dawn' and school in (FIRE, BOTH):
            share = WILDFIRE_SHARE if pick(0, 'Wildfire Dawn') else SEAR_SHARE
            rune(sim, 'Sear', dealt * share, 'fire', targets=n, can_crit=False)
        if single and phase == 'dusk' and school in (FROST, BOTH):
            echo = rune(sim, 'Moonfrost', dealt * (DEEP_SHARE if pick(1, 'Deep Dusk') else MOONFROST_SHARE), 'frost',
                        can_crit=False)
            if pick(1, 'Shattering Dusk') and pack:
                rune(sim, 'Moonfrost (burst)', echo * SHATTERING_SHARE, 'frost', targets=n - 1, can_crit=False)
        if st['orbits'] and st['orbit_until'] > sim.t:
            st['orbits'] -= 1
            rune(sim, 'Orbiting Shard', sp * ORBIT_POWER, 'frost')

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def bolt(name, spell, index, school, extra=1.0):
        def land(sim):
            cast_done(school)
            kindled = 1.0 + KINDLING_STEP * st['kindled'] if spell == FIREBALL and st['phase'] == 'dawn' else 1.0
            dealt = core(sim, name, power(sim, D.effect(spell, index), D.coefficient(spell)) * more_for(school)
                         * extra * kindled, school if school != BOTH else 'frost')
            if spell == FIREBALL:
                tick = D.effect(FIREBALL, 1) * sim.spell_land() * more_for(FIRE)
                for i in range(1, 5):
                    sim.at(2.0 * i, lambda s: core(s, 'Fireball', tick, 'fire', kind='dot'))
                if pick(0, 'Kindling Dawn') and st['phase'] == 'dawn':
                    st['kindled'] = min(KINDLING_MOST, st['kindled'] + 1)
            after_hit(school, dealt)
            if spell in (FIRE_BLAST, ICE_LANCE):
                push()
        return land

    def fireball_cast(at):
        cast = D.cast_time(FIREBALL)
        return cast * HALF_QUICK if rune_on and phase_at(at) == 'dawn' else cast

    def frostbolt_cast(at):
        cast = D.cast_time(FROSTBOLT)
        return cast * HALF_QUICK if rune_on and phase_at(at) == 'dusk' else cast

    def flamestrike_now(sim):
        cast_done(FIRE)
        more = more_for(FIRE)
        flamestrike(sim, n) if more == 1.0 else _flamestrike_more(sim, more)

    def _flamestrike_more(sim, more):
        fs = D.rank_at(2120)
        core(sim, 'Flamestrike', power(sim, D.effect(fs, 0), D.coefficient(fs)) * 1.15 * more, 'fire', targets=n)
        per_tick = power(sim, D.effect(fs, 1), D.coefficient(fs, 'dot') or 0.0) * 1.15 * more
        period = D.amplitude(fs, 1) / 1000.0
        for i in range(1, int(round(D.duration(fs) / period)) + 1):
            sim.at(period * i, lambda s: core(s, 'Flamestrike', per_tick * s.spell_land(), 'fire', targets=n,
                                              kind='dot'))

    def blizzard(sim):
        cast_done(FROST)
        tick = power(sim, D.effect(BLIZZARD_TICK, 0), D.coefficient(BLIZZARD_TICK))
        ticks = int(round(D.duration(BLIZZARD) / (D.amplitude(BLIZZARD, 1) / 1000.0)))

        def on_tick(s):
            more = more_for(FROST) * (HOWLING_MORE if pick(1, 'Howling Dusk') and st['phase'] == 'dusk' else 1.0)
            core(s, 'Blizzard', tick * more, 'frost', targets=n)
        sim.channel('Blizzard', D.duration(BLIZZARD), ticks, on_tick)

    def use_fireball():
        return lambda: sim.use('Fireball', bolt('Fireball', FIREBALL, 0, FIRE), cast=fireball_cast(sim.t))

    def use_frostbolt():
        return lambda: sim.use('Frostbolt', bolt('Frostbolt', FROSTBOLT, 1, FROST), cast=frostbolt_cast(sim.t))

    def use_frostfire():
        return lambda: sim.use('Frostfire Bolt', bolt('Frostfire Bolt', FROSTFIRE, 1, BOTH, FROSTFIRE_MORE),
                               cast=D.cast_time(FROSTFIRE))

    def use_fire_blast():
        return lambda: sim.use('Fire Blast', bolt('Fire Blast', FIRE_BLAST, 0, FIRE), cooldown=D.cooldown(FIRE_BLAST))

    def use_ice_lance():
        return lambda: sim.use('Ice Lance', bolt('Ice Lance', ICE_LANCE, 0, FROST))

    def rotation(sim):
        if not rune_on:
            return use_fireball()
        advance()
        phase = st['phase']
        want = keep if keep != 'swing' else ('dusk' if st['last'] == 'dawn' else 'dawn')
        frostfire = pick(2, 'Frostfire Eclipse')
        if phase in ('down', 'eclipse'):
            # the shatter: an instant of the half wanted next, else a cast that ends in time
            if frostfire and keep == 'swing':
                if sim.hasted(D.cast_time(FROSTFIRE)) < st['ends'] - sim.t or phase == 'down':
                    return use_frostfire()
            room = st['ends'] - sim.t
            if want == 'dawn' and (phase == 'down' or sim.hasted(D.cast_time(FIREBALL)) < room):
                return use_fireball()
            if want == 'dusk' and (phase == 'down' or sim.hasted(D.cast_time(FROSTBOLT)) < room):
                return use_frostbolt()
            if want == 'dawn' and sim.ready('Fire Blast'):
                return use_fire_blast()
            return use_ice_lance()
        left = st['ends'] - sim.t
        if pick(0, 'Blazing Dawn') and phase == 'dawn' and st['blazing'] < BLAZING_COUNT and pack:
            st['blazing'] += 1
            return lambda: sim.use('Flamestrike', flamestrike_now)
        if pick(1, 'Howling Dusk') and phase == 'dusk' and pack and left > 4.0:
            return _blizzard_now()
        if st['pushes'] < push_plan and left > PUSH_S:
            if phase == 'dawn' and sim.ready('Fire Blast'):
                return use_fire_blast()
            if phase == 'dusk':
                return use_ice_lance()
        # a cast that lands in the coming Eclipse: the school of the half wanted next
        lands = phase_at(sim.t + sim.hasted(fireball_cast(sim.t) if phase == 'dawn' else frostbolt_cast(sim.t)))
        if lands == 'eclipse':
            if frostfire and keep == 'swing':
                return use_frostfire()
            return use_fireball() if want == 'dawn' else use_frostbolt()
        if frostfire and phase_at(sim.t + sim.hasted(D.cast_time(FROSTFIRE))) == phase:
            return use_frostfire()
        return use_fireball() if phase == 'dawn' else use_frostbolt()

    def _blizzard_now():
        def go():
            blizzard(sim)
        return go

    sim.run(rotation)
