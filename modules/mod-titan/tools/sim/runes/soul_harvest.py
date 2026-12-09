"""Rune of the Soul Harvest (79), NEW RUNE PROTOTYPE (rune-rework/79_SoulHarvest.md): the Affliction Warlock's
single-target rune (the Hungering Rift, 49, is the family's AoE rune).

Profile 'equal' (2681 spell power, 23.27% spell crit, 16% haste at 60).

The design (src/runes.cpp's Soul Harvest section has the same constants):
- Every tick of the Hero's Corruption or Unstable Affliction on any enemy harvests a Soul Fragment: the Hero holds up
  to MOST (a stacking buff on the Hero, a wisp flying from the enemy to them).
- Each tick of the Hero's Drain Soul reaps up to REAP_EACH Fragments: each one a Soul Reap on Drain Soul's target,
  REAP_POWER of spell power as Shadow damage (a rune strike: rune power, crits).
- Haunt harvests HAUNT_HARVEST Fragments as it lands (the interaction; Haunt is a capstone).

The kit (no rune): Corruption, Unstable Affliction (talent, level 50: rank 2 at 60) and Curse of Agony kept up, Shadow
Bolt the filler, Drain Soul below 25% health (four times as strong there, as the core does). Haunt (the ranged
capstone, a level 60 roll) on cooldown when HAUNT is set (TITAN_SIM_HAUNT=0: without it). In the pack the kit
spreads its DoTs over every enemy, or keeps them on one: the best is played, with and without the rune.

Data (data.py, the patched Spell.dbc at 60): Corruption 25311 (137 + 20% a tick, 6 ticks of 3 sec), Unstable
Affliction 30404 (140 + 20%, 5 of 3 sec, 1.5 sec cast), Curse of Agony 11713 (87 + 10%, 12 of 2 sec), Drain Soul
11675 (91 + 42.9% a tick, 5 of 3 sec, hasted: a channel), Drain Life 11700 (71 + 14.3%, 5 of 1 sec), Shadow Bolt
25307 (510 + 85.7%, 3 sec), Haunt 48181 (439 + 42.86%, 8 sec; the Hero's Shadow ticks 20% more for 12 sec).

Approximations:
- Expected values; Shadow Bolt and Haunt fly 1 sec (25 yards); the rune's strikes land at once.
- The enemy's health falls evenly over the fight (below 25% the last quarter, below 35% the last 35%).
- Drain Soul is channelled a tick at a time and clipped between ticks when a DoT needs renewing (the game lets a
  channel be broken and cast again).
- Pack: 5 enemies within 8 yards of each other.
"""

import os

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 79, 'Soul Harvest', 'damage', 'equal'
SLOTS = [
    ['Bountiful Harvest', 'Agonized Souls', 'Siphoning Harvest', 'Unstable Harvest', 'Haunted Harvest'],
    ['Ravenous Reaping', 'Soul Rend', 'Final Harvest', 'Haunting Reap', 'Shadow Reaping'],
    ['Gathered Souls', 'Soul Echo', 'Wailing Souls', 'Tormented Souls', 'Soul Trance'],
]
HAUNT = os.environ.get('TITAN_SIM_HAUNT', '1') != '0'

# ---- the core -------------------------------------------------------------------------------------------------
MOST, REAP_EACH, REAP_POWER = 10, 4, 0.31       # Fragments held; reaped a Drain Soul tick; each reap's spell power
HAUNT_HARVEST = 2
SPLASH, SPLASH_TARGETS = 0.15, 4                 # each reap's share on up to 4 others within 8 yards
# ---- slot 1: Harvest ------------------------------------------------------------------------------------------
BOUNTIFUL = 2                                    # Corruption's ticks harvest 2
AGONY_EVERY = 2                                  # every other Curse of Agony tick harvests 1
SIPHON_HARVEST = 2                               # Drain Life's ticks harvest 2
UNSTABLE_HARVEST = 2                             # Unstable Affliction's ticks harvest 2
HAUNTED_HARVEST = 5                              # Haunt harvests 5 (not 2)
# ---- slot 2: Reaping ------------------------------------------------------------------------------------------
RAVENOUS = 1.3
REND_SHARE = 0.45                                # Soul Rend: the others' share 45% (not 15%)
FINAL_BELOW, FINAL_MORE = 0.35, 2.0
HAUNTING_MORE = 1.3                              # Haunt reaps every Fragment held (not harvesting), 30% more each
SHADOW_REAP = 2                                  # Shadow Bolt reaps up to 2
# ---- slot 3: Soulbound ----------------------------------------------------------------------------------------
GATHERED_PER, GATHERED_MOST, GATHERED_SEC = 0.01, 0.10, 12.0
ECHO_SHARE, ECHO_SEC = 0.35, 2.0                 # each reap again 2 sec later at 35%
WAILING_EVERY, WAILING_POWER, WAILING_TARGETS = 5, 0.3, 5
TORMENT_SHARE, TORMENT_SEC = 0.3, 6.0
TRANCE_EVERY, TRANCE_MORE = 3, 1.5               # every 3 reaped: the next Shadow Bolt instant, 50% more

HAUNT_DOTS = 1.2
TRAVEL = 1.0
CORRUPTION, UNSTABLE, AGONY = D.rank_at(172), D.rank_at(30108), D.rank_at(980)
DRAIN_SOUL, DRAIN_LIFE, SHADOW_BOLT, HAUNT_SPELL = D.rank_at(1120), D.rank_at(689), D.rank_at(686), D.rank_at(48181)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    names = {SLOTS[s][picks[s]] for s in range(3)} if picks is not None else set()
    out = []
    for filler in (('drain', 'bolt') if picks is not None else ('bolt',)):
        if 'Siphoning Harvest' in names:
            filler_set = (filler, 'life') if filler == 'drain' else (filler,)
        else:
            filler_set = (filler,)
        for f in filler_set:
            for spread in ((False, True) if count > 1 else (False,)):
                out.append({'filler': f, 'spread': spread})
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
    dots, haunted = {}, {}
    most, reap_each = MOST, REAP_EACH
    st = {'souls': float(MOST),  # the caster's opener: Fragments refill out of combat
           'opening': True, 'reaped': 0.0, 'gathered': 0.0, 'gathered_until': -1.0, 'trance': False}
    haunt_on = HAUNT or has('Haunted Harvest') or has('Haunting Reap')

    def health():
        return 1.0 - sim.t / sim.duration

    def shadow_more():
        return 1.0 + (st['gathered'] if st['gathered_until'] > sim.t + 1e-9 else 0.0)

    def strike(source, amount, targets=1):
        if amount > 0 and targets:
            sim.hit(source, amount * shadow_more(), 'shadow', 'spell', targets=targets, rune=True, landed=1.0)

    def harvest(n):
        if rune:
            st['souls'] = min(float(most), st['souls'] + n)

    def is_haunted(e):
        return haunted.get(e, -1.0) > sim.t + 1e-9

    # ---- damage over time --------------------------------------------------------------------------------------
    def dot_left(name, e):
        d = dots.get((name, e))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_apply(name, e, spell, harvests):
        tick = D.effect(spell, 0) + coef(spell, 'dot') * sp
        period = D.amplitude(spell, 0) / 1000.0
        d = dots.get((name, e))
        if d and d['until'] > sim.t + 1e-9:
            d['until'] = sim.t + D.duration(spell)
            d['ext'] = 0.0
            return
        d = {'until': sim.t + D.duration(spell), 'ext': 0.0}
        dots[(name, e)] = d

        def tick_fn(s):
            if dots.get((name, e)) is not d or s.t > d['until'] + 1e-6:
                return
            more = HAUNT_DOTS if is_haunted(e) else 1.0
            s.hit(name, tick * more * shadow_more(), 'shadow', 'dot')
            d['ticks'] = d.get('ticks', 0) + 1
            n = harvests(d['ticks']) if callable(harvests) else harvests
            harvest(n)
            s.at(period, tick_fn)
        sim.at(period, tick_fn)

    def corruption_harvest():
        return BOUNTIFUL if has('Bountiful Harvest') else 1

    # ---- the reap --------------------------------------------------------------------------------------------------
    def reap(count, share=1.0):
        n = min(st['souls'], float(count))
        if n <= 0:
            return
        st['souls'] -= n
        amount = sp * REAP_POWER * share
        if has('Ravenous Reaping'):
            amount *= RAVENOUS
        if has('Final Harvest') and health() < FINAL_BELOW:
            amount *= FINAL_MORE
        strike('Soul Reap', amount * n)
        strike('Soul Reap (others)', amount * n * (REND_SHARE if has('Soul Rend') else SPLASH),
               min(SPLASH_TARGETS, len(enemies) - 1))
        if has('Tormented Souls'):
            per = amount * n * TORMENT_SHARE / TORMENT_SEC
            for i in range(1, int(TORMENT_SEC) + 1):
                sim.at(float(i), lambda s, a=per: strike('Tormented Souls', a))
        if has('Gathered Souls'):
            st['gathered'] = min(GATHERED_MOST, st['gathered'] + GATHERED_PER * n) \
                if st['gathered_until'] > sim.t else min(GATHERED_MOST, GATHERED_PER * n)
            st['gathered_until'] = sim.t + GATHERED_SEC
        if has('Soul Echo'):
            sim.at(ECHO_SEC, lambda s, a=amount * n * ECHO_SHARE: strike('Soul Echo', a))
        before = st['reaped']
        st['reaped'] += n
        if has('Wailing Souls'):
            for _ in range(int(st['reaped'] // WAILING_EVERY) - int(before // WAILING_EVERY)):
                strike('Wailing Souls', sp * WAILING_POWER, min(WAILING_TARGETS, len(enemies)))
        if has('Soul Trance') and int(st['reaped'] // TRANCE_EVERY) > int(before // TRANCE_EVERY):
            st['trance'] = True

    # ---- the Hero's spells -------------------------------------------------------------------------------------------
    def drain_soul_tick(s):
        amount = D.effect(DRAIN_SOUL, 1) + coef(DRAIN_SOUL, 'dot') * sp
        if health() <= 0.25:
            amount *= 4.0
        more = HAUNT_DOTS if is_haunted(0) else 1.0
        s.hit('Drain Soul', amount * more * shadow_more(), 'shadow', 'dot')
        reap(reap_each)

    def drain_life_tick(s):
        amount = D.effect(DRAIN_LIFE, 0) + coef(DRAIN_LIFE, 'dot') * sp
        more = HAUNT_DOTS if is_haunted(0) else 1.0
        s.hit('Drain Life', amount * more * shadow_more(), 'shadow', 'dot')
        harvest(SIPHON_HARVEST)

    def shadow_bolt(s, more=1.0):
        s.hit('Shadow Bolt', (D.effect(SHADOW_BOLT, 0) + coef(SHADOW_BOLT) * sp) * shadow_more() * more, 'shadow',
              'spell')
        if has('Shadow Reaping'):
            reap(SHADOW_REAP)

    def haunt(s):
        s.hit('Haunt', (D.effect(HAUNT_SPELL, 0) + coef(HAUNT_SPELL) * sp) * shadow_more(), 'shadow', 'spell')
        haunted[0] = s.t + D.duration(HAUNT_SPELL)
        if has('Haunting Reap'):
            reap(most, HAUNTING_MORE)
        else:
            harvest(HAUNTED_HARVEST if has('Haunted Harvest') else HAUNT_HARVEST)

    # ---- the rotation -----------------------------------------------------------------------------------------------
    def rotation(sim):
        ua_cast = sim.hasted(D.cast_time(UNSTABLE))
        if rune and st['opening'] and st['souls'] >= reap_each:   # the caster's opener: reap the full Fragments
            if has('Haunting Reap') and sim.ready('Haunt'):
                return lambda: sim.use('Haunt', lambda s: s.at(TRAVEL, haunt), cast=D.cast_time(HAUNT_SPELL),
                                       cooldown=D.cooldown(HAUNT_SPELL))
            drain_tick = sim.hasted(D.amplitude(DRAIN_SOUL, 1) / 1000.0)

            def open_drain():
                sim.busy_until = sim.t + max(drain_tick, sim.gcd())
                sim.counts['Drain Soul (ticks)'] += 1
                sim.at(drain_tick, drain_soul_tick)
            return open_drain
        st['opening'] = False
        targets = enemies if policy['spread'] else [0]
        for e in targets:
            if dot_left('Corruption', e) < 0.1:
                return lambda e=e: sim.use('Corruption', lambda s: dot_apply('Corruption', e, CORRUPTION,
                                                                          corruption_harvest()))
        for e in targets:
            if dot_left('Unstable Affliction', e) < ua_cast + 0.1:
                return lambda e=e: sim.use('Unstable Affliction',
                                           lambda s: dot_apply('Unstable Affliction', e, UNSTABLE,
                                                               UNSTABLE_HARVEST if has('Unstable Harvest') else 1),
                                           cast=D.cast_time(UNSTABLE))
        for e in targets:
            if dot_left('Curse of Agony', e) < 0.1:
                return lambda e=e: sim.use('Curse of Agony', lambda s: dot_apply(
                    'Curse of Agony', e, AGONY,
                    (lambda n: 1 if n % AGONY_EVERY == 0 else 0) if has('Agonized Souls') else 0))
        if haunt_on and sim.ready('Haunt'):
            return lambda: sim.use('Haunt', lambda s: s.at(TRAVEL, haunt), cast=D.cast_time(HAUNT_SPELL),
                                   cooldown=D.cooldown(HAUNT_SPELL))
        if st['trance']:
            st['trance'] = False
            return lambda: sim.use('Shadow Bolt', lambda s: s.at(TRAVEL, shadow_bolt, TRANCE_MORE))
        tick = sim.hasted(D.amplitude(DRAIN_SOUL, 1) / 1000.0)
        if policy['filler'] == 'life' and st['souls'] < reap_each and health() > 0.25:
            life_tick = sim.hasted(D.amplitude(DRAIN_LIFE, 0) / 1000.0)

            def life():
                sim.busy_until = sim.t + max(life_tick * 2, sim.gcd())
                sim.counts['Drain Life (ticks)'] += 2
                sim.at(life_tick, drain_life_tick)
                sim.at(life_tick * 2, drain_life_tick)
            return life
        if health() <= 0.25 or policy['filler'] in ('drain', 'life'):
            def drain():
                sim.busy_until = sim.t + max(tick, sim.gcd())
                sim.counts['Drain Soul (ticks)'] += 1
                sim.at(tick, drain_soul_tick)
            return drain
        return lambda: sim.use('Shadow Bolt', lambda s: s.at(TRAVEL, shadow_bolt), cast=D.cast_time(SHADOW_BOLT))

    sim.run(rotation)
    return sim
