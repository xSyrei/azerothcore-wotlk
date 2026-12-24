"""Rune of the Ashen Pyre (61), a new rune (rune-rework/61_AshenPyre.md): the Destruction Warlock's
single-target rune. src/runes.cpp: the Ashen Pyre's section (PyreTick, CollapsePyre,
PyreHit; its constants by the PyreModifier enum).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60).

The design:
- Immolate raises a Pyre on its enemy while that Immolate lasts (one Pyre: Immolate on another enemy moves it, its
  Cinders with it).
- Incinerate or Shadow Bolt hitting the Pyre's enemy adds a Cinder (CINDERS_MOST). The Pyre burns its enemy every 2
  sec for BURN_POWER of spell power per Cinder (Fire, a rune strike).
- Conflagrate on the Pyre's enemy collapses it: COLLAPSE_BASE + COLLAPSE_PER per Cinder of spell power as Fire
  damage to it, and SPLASH of that to up to 4 other enemies within 8 yards; the Cinders are spent. Conflagrate no
  longer consumes the Immolate on the Pyre (its own hit unchanged).
- Interactions: Chaos Bolt on the Pyre adds 2 Cinders; Soul Fire on the Pyre fills it; Shadowburn collapses it at
  70% (Shadowburn is not in the model's kit: it costs a Soul Shard).

The kit (no rune): Immolate kept up (Conflagrate consumes it: renewed), Conflagrate on cooldown, Chaos Bolt (the
ranged capstone, level 60) on cooldown, Incinerate the filler (25% more on an Immolate target, SpellEffects.cpp:393),
In the pack the kit may also channel Rain
of Fire (rank 5, 11678: 4 ticks of 322 + 28.6% of spell power to every enemy within 8 yards, 42226), or Immolate
every enemy: the best of those policies is played, with and without the rune.

Data (data.py, the patched Spell.dbc at 60): Immolate 25309 (279 + 20% direct; 102 + 20% a tick, 5 ticks of 3 sec),
Incinerate 29722 (rank 1, level 64: reachable at 44; 435 + 71.4%, 2.5 sec), Conflagrate 17962 (talent; 10 sec: 60%
of the Immolate's whole periodic damage at once and 40% over 6 sec, SpellEffects.cpp:399-445), Chaos Bolt 50796
(949 + 71.4%, 2.5 sec, 12 sec), Shadow Bolt 25307, Soul Fire 17924 (804 + 115%, 6 sec), Rain of Fire 11678 /
42226.

Approximations:
- Expected values; Fire bolts fly 1 sec (25 yards); the rune's strikes land at once.
- Laid out in three choices a slot (2026-12-24): 1 the pack, 2 one enemy, 3 the collapse's rhythm.
- Pack: 5 enemies within 8 yards of each other; the Pyre stays on enemy 0.
- Rune power: the Pyre's burn, the collapse, its splash, Smoldering Ash and Rain of Ash are rune strikes (x2, crit,
  always land); the Hero's own spells x1.3 (engine).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 61, 'The Ashen Pyre', 'damage', 'healer'
SLOTS = [
    ['Wildfire', 'Rain of Ash', 'Smoldering Ash'],
    ['Cataclysm', 'Kindled Soul', 'Roaring Pyre'],
    ['Deep Pyre', 'Rekindle', 'Chaos Collapse'],
]

# ---- the core -------------------------------------------------------------------------------------------------
CINDERS_MOST = 5
BURN_EVERY, BURN_POWER = 2.0, 0.05             # a second Pyre tick: 5% of spell power per Cinder every 2 sec
COLLAPSE_BASE, COLLAPSE_PER = 0.50, 0.40       # the collapse: 50% + 40% of spell power per Cinder
SPLASH, SPLASH_TARGETS = 0.30, 4               # to up to 4 others within 8 yards
CHAOS_CINDERS, SOUL_FIRE_CINDERS = 2, 3
# ---- slot 1: the pack -----------------------------------------------------------------------------------------
WILDFIRE_SPLASH = 0.65
RAIN_SEC, RAIN_POWER, RAIN_TARGETS = 6.0, 0.10, 5          # a second, every enemy within 8 yards
SMOLDER_SHARE, SMOLDER_SEC = 0.70, 6.0         # of the collapse again over 6 sec, every enemy it struck
# ---- slot 2: one enemy ----------------------------------------------------------------------------------------
CATACLYSM = 1.35                               # the Pyre's enemy
KINDLED_PER, KINDLED_MOST, KINDLED_SEC = 0.04, 0.2, 10.0    # Fire damage 4% a Cinder spent, 20% at most
ROARING_AT, ROARING_BURN = 3, 2.5              # Roaring Pyre: the burn 150% more at 3 Cinders or more
# ---- slot 3: the collapse's rhythm ----------------------------------------------------------------------------
DEEP_PYRE_MOST = 7                             # 7 Cinders
REKINDLE_KEPT = 3
CHAOS_COLLAPSE = 0.45                          # Chaos Bolt collapses at 45%, the Cinders kept

DISTANCE, BOLT_SPEED = 25.0, 25.0
IMMOLATE, INCINERATE, CONFLAGRATE = D.rank_at(348), D.rank_at(29722), D.rank_at(17962)
CHAOS_BOLT, SHADOW_BOLT, SOUL_FIRE = D.rank_at(50796), D.rank_at(686), D.rank_at(6353)
RAIN = D.rank_at(5740)
RAIN_TICK = 42226


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    out = []
    for filler in ('incinerate',):
        for rain in ((False, True) if count > 1 else (False,)):
            for spread in ((False, True) if count > 1 else (False,)):
                out.append({'filler': filler, 'rain': rain, 'spread': spread})
    return out


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp = sim.p.spell_power
    enemies = list(range(sim.target.count))
    dots = {}
    st = {'cinders': 0, 'kindled': 0.0, 'kindled_until': -1.0}
    most = DEEP_PYRE_MOST if has('Deep Pyre') else CINDERS_MOST
    travel = DISTANCE / BOLT_SPEED

    def fire_more():
        return 1.0 + (st['kindled'] if st['kindled_until'] > sim.t + 1e-9 else 0.0)

    def strike(source, amount, victims, school='fire'):
        if amount > 0 and victims:
            sim.hit(source, amount * (fire_more() if school == 'fire' else 1.0), school, 'spell',
                    targets=len(victims), rune=True, landed=1.0)

    def spell_hit(source, amount, victims=1, school='fire', can_crit=True):
        return sim.hit(source, amount * (fire_more() if school == 'fire' else 1.0), school, 'spell',
                       targets=victims, can_crit=can_crit)

    def dot_left(name, e):
        d = dots.get((name, e))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_active(name, e):
        return dot_left(name, e) > 1e-9

    def dot_apply(name, e, tick, period, seconds, school, on_tick=None, rune_dot=False):
        d = {'until': sim.t + seconds, 'tick': tick}
        dots[(name, e)] = d

        def tick_fn(s):
            if dots.get((name, e)) is not d or s.t > d['until'] + 1e-6:
                return
            if rune_dot:
                strike(name, d['tick'], [e], school)
            else:
                sim.hit(name, d['tick'] * (fire_more() if school == 'fire' else 1.0), school, 'dot')
            if on_tick:
                on_tick(s)
            s.at(period, tick_fn)
        sim.at(period, tick_fn)

    def add_cinders(n):
        if rune:
            st['cinders'] = min(most, st['cinders'] + n)

    # ---- the Pyre -----------------------------------------------------------------------------------------------
    def pyre_up():
        return rune and dot_active('Immolate', 0)

    def burn(s):
        if pyre_up() and st['cinders'] > 0:
            power = BURN_POWER * st['cinders']
            if has('Roaring Pyre') and st['cinders'] >= ROARING_AT - 1e-6:
                power *= ROARING_BURN
            strike('Pyre (burn)', sp * power, [0])
        s.at(BURN_EVERY, burn)

    def collapse(share=1.0, keep=False):
        if not pyre_up():
            return
        c = st['cinders']
        amount = sp * (COLLAPSE_BASE + COLLAPSE_PER * c) * share
        main = amount * (CATACLYSM if has('Cataclysm') else 1.0)
        strike('Pyre (collapse)', main, [0])
        others = enemies[1:1 + SPLASH_TARGETS]
        split = amount * (WILDFIRE_SPLASH if has('Wildfire') else SPLASH)
        strike('Pyre (splash)', split, others)
        if has('Smoldering Ash'):
            per = 1.0 / SMOLDER_SEC
            for e, total in [(0, main)] + [(o, split) for o in others]:
                dot_apply('Smoldering Ash', e, total * SMOLDER_SHARE * per, 1.0, SMOLDER_SEC, 'fire', rune_dot=True)
        if has('Rain of Ash'):
            for i in range(1, int(RAIN_SEC) + 1):
                sim.at(float(i), lambda s: strike('Rain of Ash', sp * RAIN_POWER, enemies[:RAIN_TARGETS]))
        if has('Kindled Soul') and c:
            st['kindled'] = min(KINDLED_MOST, KINDLED_PER * c)
            st['kindled_until'] = sim.t + KINDLED_SEC
        if not keep:
            st['cinders'] = min(st['cinders'], REKINDLE_KEPT) if has('Rekindle') else 0

    # ---- the Hero's spells --------------------------------------------------------------------------------------
    def immolate_lands(e):
        def fn(s):
            spell_hit('Immolate', D.effect(IMMOLATE, 1) + coef(IMMOLATE) * sp)
            tick = D.effect(IMMOLATE, 0) + coef(IMMOLATE, 'dot') * sp
            dot_apply('Immolate', e, tick, 3.0, D.duration(IMMOLATE), 'fire')
        return fn

    def bolt_lands(name, base, c, cinders=1):
        def fn(s):
            amount = base + c * sp
            if name == 'Incinerate' and dot_active('Immolate', 0):
                amount *= 1.25
            spell_hit(name, amount)
            if pyre_up():
                add_cinders(cinders)
        return fn

    def conflagrate(s):
        d = dots.get(('Immolate', 0))
        if not d or not dot_active('Immolate', 0):
            return
        total = d['tick'] * 5
        spell_hit('Conflagrate', total * 0.6)
        for i in (2.0, 4.0, 6.0):
            sim.at(i, lambda s2, a=total * 0.4 / 3: sim.hit('Conflagrate (over time)', a, 'fire', 'dot'))
        if rune:
            collapse()
        else:
            dots.pop(('Immolate', 0), None)              # consumed (no Glyph)

    def chaos_bolt(s):
        spell_hit('Chaos Bolt', D.effect(CHAOS_BOLT, 0) + coef(CHAOS_BOLT) * sp)
        if pyre_up():
            if has('Chaos Collapse'):
                collapse(CHAOS_COLLAPSE, keep=True)
                add_cinders(1)
            else:
                add_cinders(CHAOS_CINDERS)

    def soul_fire(s):
        spell_hit('Soul Fire', D.effect(SOUL_FIRE, 0) + coef(SOUL_FIRE) * sp)
        if pyre_up():
            add_cinders(SOUL_FIRE_CINDERS)

    def rain_tick(s):
        sim.hit('Rain of Fire', D.effect(RAIN_TICK, 0) + coef(RAIN_TICK) * sp, 'fire', 'spell', targets=len(enemies))

    if rune:
        sim.at(BURN_EVERY, burn)

    # ---- the rotation -----------------------------------------------------------------------------------------------
    def rotation(sim):
        imm_cast = sim.hasted(D.cast_time(IMMOLATE))
        if dot_left('Immolate', 0) < imm_cast + travel:
            return lambda: sim.use('Immolate', lambda s: s.at(0.0, immolate_lands(0)), cast=D.cast_time(IMMOLATE))
        # With the rune: Conflagrate once the Pyre is nearly full (4; Deep Pyre's 7: 6, Rekindle's: 5); Chaos
        # Collapse's Chaos Bolt once 3 Cinders are in.
        conflag_at = 6 if has('Deep Pyre') else 5 if has('Rekindle') else 4
        if sim.ready('Conflagrate') and dot_active('Immolate', 0) and (not rune or st['cinders'] >= conflag_at - 1e-6):
            return lambda: sim.use('Conflagrate', conflagrate, cooldown=D.cooldown(CONFLAGRATE))
        if sim.ready('Chaos Bolt') and (not has('Chaos Collapse') or st['cinders'] >= 3 - 1e-6):
            return lambda: sim.use('Chaos Bolt', lambda s: s.at(travel, chaos_bolt),
                                   cast=D.cast_time(CHAOS_BOLT), cooldown=D.cooldown(CHAOS_BOLT))
        if policy['spread']:
            for e in enemies[1:]:
                if dot_left('Immolate', e) < imm_cast:
                    return lambda e=e: sim.use('Immolate', lambda s: s.at(0.0, immolate_lands(e)),
                                               cast=D.cast_time(IMMOLATE))
        if policy['rain']:
            return lambda: sim.channel('Rain of Fire', 8.0, 4, rain_tick)
        t = D.cast_time(INCINERATE)
        return lambda: sim.use('Incinerate', lambda s: s.at(travel, bolt_lands('Incinerate', D.effect(INCINERATE, 0),
                                                                                 coef(INCINERATE))), cast=t)

    sim.run(rotation)
    return sim
