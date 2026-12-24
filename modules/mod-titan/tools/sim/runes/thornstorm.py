"""Rune of the Thornstorm (78), damage (rune-rework/78_Thornstorm.md): the Druid's nature AoE rune. src/runes.cpp:
the Thornstorm's section (PlantThorns, SpreadSwarm, ThornTick, StormPull, StormTickMore, TearThorns; constants at
"The Thornstorm's tuning"; spell_titan_rune_thornstorm).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60); the docs' bands are read on
TITAN_SIM_PROFILE=equal (the same spell power, crit and haste).

The design:
- Each tick of the Hero's Insect Swarm plants a Thorn in its enemy, each tick of their Moonfire MOONFIRE_THORNS
  (THORNS_MOST an enemy). The swarm spreads: each Insect Swarm tick also lays it, for the time it has left, on the
  nearest enemy within 10 yards without it (Moonfire stays on its target).
- Hurricane tears the Thorns out: each of its ticks tears every Thorn from the enemies it strikes, THORN_POWER of
  spell power as Nature damage each (a rune strike). Its first tick pulls the enemies within 15 yards of its middle
  in (not modelled: the pack is in it).
- Every option plays on the rune's own kit (Moonfire, Insect Swarm, Hurricane, the Thorns); Starfire is the
  single-target filler.

The kit (no rune; the same Hero): Moonfire (9835: 211.6 + 13% direct, 96 + 13% a tick, 4 of 3 sec) and Insect Swarm
(talent; 24977: 124 + 20% a tick, 6 of 2 sec) kept up on the target, Starfire (25298: 755 + 100%, 3.5 sec) the filler
on one target; on the pack Hurricane (17402: a 10 sec channel, 10 ticks of 190 + 12.9% of spell power, 42233, to each
enemy in it), and Moonfire and Insect Swarm on every enemy by hand when that pays (policies, the best played).

Approximations:
- Expected values; Starfire lands as cast; the spreads land on each tick.
- Pack: 5 enemies within 10 yards of each other, all in the Hurricane; the Hero's target is enemy 0.
- Rune power: the torn Thorns and Lingering Barbs are rune strikes (x2, crit,
  always land); the Hero's own spells x1.3 (engine). Hurricane's ticks never crit (3.3.5).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 78, 'The Thornstorm', 'damage', 'healer'
SLOTS = [                      # three a slot (2026-12-24): burst, sustained, how the build plays
    ['Barbed Gale', 'Into the Thicket', 'Raging Storm'],
    ['Lingering Barbs', 'Gathering Storm', 'Gale of Thorns'],
    ['Swarming Thorns', 'Rebounding Briars', 'Moonthorn'],
]

# ---- the core -------------------------------------------------------------------------------------------------
THORNS_MOST = 5
SWARM_THORNS, MOONFIRE_THORNS = 1, 2
THORN_POWER = 0.25             # of spell power, each Thorn torn
# ---- slot 1: burst (the Hurricane's opening) -------------------------------------------------------------------
BARBED_FIRST = 1.8             # BARBED_GALE_MORE: the first tick of a Hurricane tears its Thorns for 80% more
THICKET_THORNS = 3             # THICKET_THORNS: Hurricane's first tick plants 3 in every enemy it pulls in
RAGING_MORE = 1.25             # RAGING_STORM_MORE
# ---- slot 2: sustained ----------------------------------------------------------------------------------------
BARBS_SHARE, BARBS_SEC = 0.40, 6.0  # LINGERING_BARBS_SHARE
GATHERING_PER = 0.05           # each tick of a Hurricane 5% harder than the last (its own and the Thorns)
GALE_MORE = 2.0                # GALE_OF_THORNS_MORE: Hurricane's own ticks on enemies with Thorns
# ---- slot 3: how the build plays (where the Thorns come from) --------------------------------------------------
SWARMING_THORNS = 2            # Insect Swarm's ticks plant 2 in the Hero's target (its spread copies 1)
REBOUND_FROM, REBOUND_LEFT = 3, 1   # Rebounding Briars: a tick tearing 3 or more leaves 1 behind
MOONTHORN_THORNS = 4           # MOONTHORN_THORNS: Moonfire's ticks plant 4

MOONFIRE, SWARM, HURRICANE = D.rank_at(8921), D.rank_at(5570), D.rank_at(16914)
STARFIRE = D.rank_at(2912)
HURRICANE_TICK = 42233


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    out = []
    for storm in (False, True):
        for spread in ((False, True) if count > 1 else (False,)):
            if picks is not None and spread:
                continue                            # the rune spreads them
            out.append({'storm': storm, 'spread': spread})
    return out


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp = sim.p.spell_power
    n = sim.target.count
    st = {'thorns': [0.0] * n, 'first': False, 'tick': 0}
    dots = {}

    def strike(source, amount, e, targets=1):
        if amount > 0 and targets:
            sim.hit(source, amount, 'nature', 'spell', targets=targets, rune=True, landed=1.0)

    def plant(e, count):
        if not rune or count <= 0:
            return
        st['thorns'][e] = min(THORNS_MOST, st['thorns'][e] + count)

    # ---- damage over time ---------------------------------------------------------------------------------------
    def active(name, e):
        d = dots.get((name, e))
        return d is not None and d['until'] > sim.t + 1e-9

    def left(name, e):
        d = dots.get((name, e))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_apply(name, e, tick, period, seconds, school, thorns):
        d = {'until': sim.t + seconds, 'tick': tick}
        dots[(name, e)] = d

        def tick_fn(s):
            if dots.get((name, e)) is not d or s.t > d['until'] + 1e-6:
                return
            s.hit(name, d['tick'], school, 'dot')
            plant(e, thorns if (e == 0 or name != 'Insect Swarm') else min(thorns, SWARM_THORNS))
            if rune and name == 'Insect Swarm':
                for o in range(n):
                    if o != e and not active(name, o):
                        dot_apply(name, o, d['tick'], period, d['until'] - s.t, school, thorns)
                        break
            s.at(period, tick_fn)
        sim.at(period, tick_fn)

    def moonfire(e):
        def fn(s):
            s.hit('Moonfire', D.effect(MOONFIRE, 1) + coef(MOONFIRE) * sp, 'arcane', 'spell')
            dot_apply('Moonfire (over time)', e, D.effect(MOONFIRE, 0) + coef(MOONFIRE, 'dot') * sp,
                      D.amplitude(MOONFIRE, 0) / 1000.0, D.duration(MOONFIRE), 'arcane',
                      MOONTHORN_THORNS if has('Moonthorn') else MOONFIRE_THORNS)
        return fn

    def swarm(e):
        def fn(s):
            s.hit('Insect Swarm (cast)', 0.0, 'nature', 'spell')
            dot_apply('Insect Swarm', e, D.effect(SWARM, 0) + coef(SWARM, 'dot') * sp,
                      D.amplitude(SWARM, 0) / 1000.0, D.duration(SWARM), 'nature',
                      SWARMING_THORNS if has('Swarming Thorns') else SWARM_THORNS)
        return fn

    # ---- Hurricane: its ticks tear the Thorns ---------------------------------------------------------------------
    def hurricane_tick(s):
        own = D.effect(HURRICANE_TICK, 0) + coef(HURRICANE_TICK) * sp
        gathering = 1.0 + (GATHERING_PER * st['tick'] if has('Gathering Storm') else 0.0)
        if st['first'] and has('Into the Thicket'):
            for e in range(n):
                plant(e, THICKET_THORNS)
        st['tick'] += 1
        for e in range(n):
            m = GALE_MORE if (has('Gale of Thorns') and st['thorns'][e] > 1e-9) else 1.0
            s.hit('Hurricane', own * m * gathering, 'nature', 'spell', can_crit=False)
            thorns = st['thorns'][e]
            if not rune or thorns <= 1e-9:
                continue
            per = sp * THORN_POWER * gathering
            if has('Raging Storm'):
                per *= RAGING_MORE
            times = BARBED_FIRST if (has('Barbed Gale') and st['first']) else 1.0
            amount = per * thorns * times
            strike('Thorns (torn)', amount, e)
            if has('Lingering Barbs'):
                for i in range(1, int(BARBS_SEC) + 1):
                    s.at(float(i), lambda s2, a=amount * BARBS_SHARE / BARBS_SEC, e=e: strike('Lingering Barbs', a, e))
            st['thorns'][e] = REBOUND_LEFT if (has('Rebounding Briars') and thorns >= REBOUND_FROM - 1e-9) else 0.0
        st['first'] = False

    def hurricane():
        st['first'] = True
        st['tick'] = 0
        sim.channel('Hurricane', D.duration(HURRICANE), 10, hurricane_tick)

    def starfire(s):
        s.hit('Starfire', D.effect(STARFIRE, 0) + coef(STARFIRE) * sp, 'arcane', 'spell')

    def rotation(sim):
        if not active('Moonfire (over time)', 0) or left('Moonfire (over time)', 0) < 1.0:
            return lambda: sim.use('Moonfire', moonfire(0))
        if not active('Insect Swarm', 0) or left('Insect Swarm', 0) < 1.0:
            return lambda: sim.use('Insect Swarm', swarm(0))
        if policy['spread']:
            for e in range(1, n):
                if left('Insect Swarm', e) < 1.0:
                    return lambda e=e: sim.use('Insect Swarm', swarm(e))
                if left('Moonfire (over time)', e) < 1.0:
                    return lambda e=e: sim.use('Moonfire', moonfire(e))
        if policy['storm']:
            return hurricane
        return lambda: sim.use('Starfire', starfire, cast=D.cast_time(STARFIRE))

    sim.run(rotation)
    return sim
