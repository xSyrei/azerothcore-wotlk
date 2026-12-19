"""Rune of the Hungering Rift (49), REDESIGN PROTOTYPE (rune-rework/49_HungeringRift.md): the Affliction AoE rune.

Today's code: src/runes.cpp OwnDots, OpenRift, CloseRift, RiftEruption, Lash, RiftTick, RiftHit (runes.cpp:5404-5650;
constants at runes.cpp:1121-1160). This module plays the design in the doc, not the code: every constant below that
differs from runes.cpp is a proposal (marked NEW or CHANGED).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60).

The redesign:
- Up to 3 Rifts at once (NEW), each on its own host; a fourth closes the oldest. Shadow Bolt on a Corruption target
  and each Seed of Corruption detonation (on the seeded enemy, NEW) open one, or renew the one there.
- Every 2 sec a Rift lashes its host for 25% of spell power and every other enemy with the Hero's Corruption within 8
  yards of it for OTHERS_SHARE (NEW: today only Many Tongues' 2 at 60%), 5% more for each of the Hero's damage over
  time effects on the enemy struck (5 at most).
- Shadow Bolt on a Rift's host: its next lash 20% stronger (today's Many Tongues pending; the half split is gone).
- Seed of Corruption's detonation leaves the Hero's Corruption (rank at 60) on each enemy it strikes that lacks it
  (NEW): the pack's Corruption comes from the Seeds.

The kit: Affliction at 60 (Corruption, Curse of Agony, Unstable Affliction rank 2, Immolate, Haunt rank 1, Death Coil,
Shadow Bolt) plus Seed of Corruption (rank 1: level 70, reachable at 50, wildcard.cpp Reachable). Seed: a buffer of
1044 (Effect 1; spell_bonus_data 27243 has no direct share: SpellDamageBonusDone adds none) of the Hero's damage
taken, then it detonates for 1200 + 21.29% of spell power (27285, spell_bonus_data) on every enemy within 15 yards,
the seeded one included (TARGET_UNIT_DEST_AREA_ENEMY at its owner); its ticks (174 + 25% every 3 sec) until then.
The baseline (no rune) is the same Hero choosing among the same rotations (Seed spam or not), so the pack's kit is
stronger than today's module (which did not play Seed).

Approximations:
- Expected values; a Seed's buffer counts the expected damage of each hit on its owner (misses and crits in it).
  Chains: a detonation's hit on a seeded enemy can detonate it at once.
- Distance 25 yards: Shadow Bolt and Haunt 1.25 sec in flight, Seed 0.89, Death Coil 1.04.
- Pack: all 5 within 8 yards of each other (every Rift reaches all, the Seed's 15 yards hits all). Nobody dies:
  Endless Appetite's move never fires. Health falls evenly over the fight: below 25% (lashes every 1.5 sec) and
  below 35% (Starving Maw) are the fight's last quarter and last 35%.
- Rending Maw: its crit chance as an expected share of each host lash; its Corruption lands once a crit's worth of
  chances has gathered.
- Rune power: the Rift's strikes (lash, Lingering Torment, Last Gasp, Rending Maw, Glutton's Echo, Collapse) doubled,
  crit, always hit; the Hero's own spells 1.3 (engine).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 49, 'The Hungering Rift', 'damage', 'healer'
SLOTS = [
    ['Devouring Maw', 'Gaping Maw', 'Brood Maw', 'Rending Maw', 'Starving Maw'],
    ['Lingering Rift', 'Open Wound', 'Fourth Mouth', 'Corrupt Anchor', 'Seeded Ground'],
    ['Lingering Torment', 'Last Gasp', 'Endless Appetite', "Glutton's Echo", 'Collapsing Rift'],
]

# ---- the core -------------------------------------------------------------------------------------------------
RIFT_SEC, LASH_SEC, MAX_RIFTS = 6.0, 2.0, 3                 # runes.cpp:1134-1135; MAX_RIFTS NEW
LASH_POWER, LASH_PER_DOT, LASH_MOST_DOTS = 0.25, 0.05, 5    # runes.cpp:1136-1137
OTHERS_SHARE = 0.3                                          # NEW: every other Corruption target near the Rift
PENDING = 1.2                                               # CHANGED: Shadow Bolt on the host, next lash 20% more
STARVED_LASH_SEC, STARVED_PCT = 1.5, 0.25                   # own kit: a host below 25% health lashes every 1.5 sec
# ---- slot 1: the Maw ------------------------------------------------------------------------------------------
DEVOURING_MAW = 1.6                                         # CHANGED (35% today): the host
GAPING_SHARE = 0.5                                          # NEW: others' share with Gaping Maw
RENDING_SHARE = 0.3                                         # own kit: a host's lash that crits, 30% on an enemy
STARVING_MAW, STARVING_PCT = 1.5, 0.35                      # own kit: 50% more on a host below 35% health
# ---- slot 2: the Rift -----------------------------------------------------------------------------------------
LINGERING_RIFT_SEC = 8.0                                    # NEW
OPEN_WOUND_STEP, OPEN_WOUND_MOST = 0.15, 0.45               # CHANGED (10% / 30% today)
FOURTH_MOUTH = 4                                            # NEW
ANCHOR_SEC, ANCHOR_MOST = 1.0, 6.0                          # own kit: Corruption 1 sec longer a lash, 6 at most
# ---- slot 3: the Appetite -------------------------------------------------------------------------------------
TORMENT_SHARE, TORMENT_SEC = 0.5, 6.0                       # CHANGED: every enemy struck (today: the host only)
LAST_GASP_POWER, LAST_GASP_TARGETS = 0.27, 5                # CHANGED (30% today)
APPETITE_SEC, APPETITE_MOST = 1.0, 4.0                      # CHANGED: the Rift 1 sec longer a lash, 4 at most
GLUTTON_POWER = 0.4                                         # own kit: every Corruption enemy struck, third lash
COLLAPSE_POWER = 0.27                                       # NEW: a closing Rift, its host and Corruption enemies

HAUNT_DOTS = 1.2                                            # Haunt (48181) effect 2: +20%
SEED_RADIUS_ALL = True                                      # pack clumped
DISTANCE = 25.0
SHADOW_BOLT, CORRUPTION, AGONY, IMMOLATE = D.rank_at(686), D.rank_at(172), D.rank_at(980), D.rank_at(348)
UNSTABLE, HAUNT, DEATH_COIL, PAIN = D.rank_at(30108), D.rank_at(48181), D.rank_at(6789), D.rank_at(589)
SEED, SEED_BLAST = D.rank_at(27243), 27285


def travel(spell_id):
    s = D._float(D.row(spell_id)[D.F['Speed']])
    return DISTANCE / s if s > 0 else 0.0


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


DOTS = {'Corruption': CORRUPTION, 'Curse of Agony': AGONY, 'Unstable Affliction': UNSTABLE,
        'Immolate (over time)': IMMOLATE, 'Shadow Word: Pain': PAIN}
WARLOCK_DOTS = {'Corruption', 'Curse of Agony', 'Unstable Affliction', 'Immolate (over time)', 'Seed of Corruption'}


def candidates(picks, count):
    names = {SLOTS[s][picks[s]] for s in range(3)} if picks is not None else set()
    spreads = ('all', 'corruption', 'main') if count > 1 else ('main',)
    seeds = (True, False) if count > 1 else (False,)
    out = []
    for s in spreads:
        for seed in seeds:
            for lean in ((False, True) if seed else (False,)):
                out.append({'spread': s, 'seed': seed, 'lean': lean})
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
    land = sim.spell_land()
    enemies = list(range(sim.target.count))
    dots, debuffs, seeds = {}, {}, {}
    rifts = []                                  # open Rifts: dicts
    st = {'gen': 0, 'opener': True}
    most_rifts = FOURTH_MOUTH if has('Fourth Mouth') else MAX_RIFTS
    rift_sec = LINGERING_RIFT_SEC if has('Lingering Rift') else RIFT_SEC
    others_share = GAPING_SHARE if has('Gaping Maw') else OTHERS_SHARE

    def others(e):
        return [o for o in enemies if o != e]

    # Health: the enemies fall evenly over the fight (no health model), so below a share once that much is left.
    def below(share):
        return sim.t >= sim.duration * (1.0 - share)

    # ---- damage, and the Seeds' buffers ---------------------------------------------------------------------
    def took(e, amount):
        s = seeds.get(e)
        if s and s['until'] > sim.t + 1e-9:
            s['buffer'] -= amount
            if s['buffer'] <= 0:
                detonate(e)

    def deal(source, amount, school, kind, victims, rune_hit=False, can_crit=True):
        if amount <= 0 or not victims:
            return 0.0
        if rune_hit:
            each = sim.hit(source, amount, school, 'spell', targets=len(victims), rune=True, landed=1.0)
        else:
            each = sim.hit(source, amount, school, kind, targets=len(victims), can_crit=can_crit)
        for e in victims:
            took(e, each)
        return each

    # ---- damage over time ---------------------------------------------------------------------------------------
    def dot_active(name, enemy):
        d = dots.get((name, enemy))
        return d is not None and d['until'] > sim.t + 1e-9

    def dot_left(name, enemy):
        d = dots.get((name, enemy))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def debuff(name, enemy):
        return debuffs.get((name, enemy), -1.0) > sim.t + 1e-9

    def dot_apply(name, enemy, tick, period, seconds, school, rune_dot=False, haunted=False):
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
            amount = d['tick'] * (HAUNT_DOTS if haunted and debuff('Haunt', enemy) else 1.0)
            if rune_dot:
                deal(name, amount, school, 'spell', [enemy], rune_hit=True)
            else:
                deal(name, amount, school, 'dot', [enemy])
            s.at(period, tick_fn)
        sim.at(period, tick_fn)
        return d

    def rune_dot(name, enemy, fresh, seconds):
        d = dots.get((name, enemy))
        left = d['tick'] * int(dot_left(name, enemy) + 1e-6) if d and dot_active(name, enemy) else 0.0
        total = min(left + fresh, 2.0 * fresh)
        dot_apply(name, enemy, total / seconds, 1.0, seconds, 'shadow', rune_dot=True)

    def corruption_on(e):
        tick = D.effect(CORRUPTION, 0) + coef(CORRUPTION, 'dot') * sp
        dot_apply('Corruption', e, tick, D.amplitude(CORRUPTION, 0) / 1000.0, D.duration(CORRUPTION), 'shadow',
                  haunted=True)

    def dot_spell(name, enemy):
        spell = DOTS[name]
        tick = D.effect(spell, 0) + coef(spell, 'dot') * sp
        period = D.amplitude(spell, 0) / 1000.0
        school = 'fire' if spell == IMMOLATE else 'shadow'

        def effect(s):
            if spell == IMMOLATE:
                deal('Immolate', D.effect(IMMOLATE, 1) + coef(IMMOLATE) * sp, 'fire', 'spell', [enemy])
            dot_apply(name, enemy, tick, period, D.duration(spell), school, haunted=name in WARLOCK_DOTS)
        return effect

    # ---- Seed of Corruption ---------------------------------------------------------------------------------------
    def seed_lands(s, e):
        if seeds.get(e) and seeds[e]['until'] > s.t + 1e-9:
            return
        seeds[e] = {'buffer': D.effect(SEED, 1), 'until': s.t + D.duration(SEED)}
        tick = D.effect(SEED, 0) + coef(SEED, 'dot') * sp
        dot_apply('Seed of Corruption', e, tick, 3.0, D.duration(SEED), 'shadow', haunted=True)

    def detonate(e):
        seeds.pop(e, None)
        dots.pop(('Seed of Corruption', e), None)
        victims = enemies if SEED_RADIUS_ALL else [e]
        deal('Seed of Corruption (detonation)', D.effect(SEED_BLAST, 0) + coef(SEED_BLAST) * sp, 'shadow', 'spell',
             victims)
        if not rune:
            return
        for v in victims:                                       # NEW: the Seed spreads Corruption
            if not dot_active('Corruption', v):
                corruption_on(v)
        r = open_rift(e)
        if has('Seeded Ground') and r is not None and r.get('fresh'):
            lash(r)
        elif has('Brood Maw') and r is not None and not r.get('fresh'):
            lash(r)

    # ---- the Rifts ------------------------------------------------------------------------------------------------
    def live():
        return [r for r in rifts if r['until'] > sim.t - 1e-9 and r['open']]

    def own_dots(e):
        n = sum(1 for name in list(DOTS) + ['Seed of Corruption', 'Lingering Torment'] if dot_active(name, e))
        return min(LASH_MOST_DOTS, n)

    def lash(r):
        host = r['host']
        base = sp * LASH_POWER
        if r['pending']:
            base *= PENDING
            r['pending'] = False
        if has('Open Wound'):
            base *= 1.0 + min(OPEN_WOUND_MOST, OPEN_WOUND_STEP * r['inrow'])
            r['inrow'] += 1
        r['lashes'] += 1
        third = r['lashes'] % 3 == 0
        struck = [host] + [o for o in others(host) if dot_active('Corruption', o)]
        for e in struck:
            amount = base * (1.0 + LASH_PER_DOT * own_dots(e)) * (1.0 if e == host else others_share)
            if e == host and has('Devouring Maw'):
                amount *= DEVOURING_MAW
            if e == host and has('Starving Maw') and below(STARVING_PCT):
                amount *= STARVING_MAW
            corrupted = dot_active('Corruption', e)
            if corrupted and has('Corrupt Anchor'):
                d = dots[('Corruption', e)]
                more = min(ANCHOR_SEC, ANCHOR_MOST - d['ext'])
                if more > 0:
                    d['ext'] += more
                    d['until'] += more
            deal('Rift Lash', amount, 'shadow', 'spell', [e], rune_hit=True)
            if e == host and has('Rending Maw'):
                # Expected value: the host's lash crits at the spell crit chance; 30% of it on an enemy without the
                # Hero's Corruption, which it then carries.
                bare = [o for o in others(host) if not dot_active('Corruption', o)]
                if bare:
                    deal('Rending Maw', amount * RENDING_SHARE * sim.p.spell_crit, 'shadow', 'spell', [bare[0]],
                         rune_hit=True)
                    st['rend'] = st.get('rend', 0.0) + sim.p.spell_crit
                    if st['rend'] >= 1.0:          # a crit's worth of chances: the Corruption lands
                        st['rend'] -= 1.0
                        corruption_on(bare[0])
            if has('Lingering Torment'):
                rune_dot('Lingering Torment', e, amount * TORMENT_SHARE, TORMENT_SEC)
            if third and has("Glutton's Echo") and corrupted:
                deal("Glutton's Echo", sp * GLUTTON_POWER, 'shadow', 'spell', [e], rune_hit=True)
        if has('Endless Appetite') and r['ext'] < APPETITE_MOST - 1e-9:
            more = min(APPETITE_SEC, APPETITE_MOST - r['ext'])
            r['ext'] += more
            r['until'] += more
        if third and has('Last Gasp'):
            deal('Last Gasp', sp * LAST_GASP_POWER, 'shadow', 'spell', enemies[:LAST_GASP_TARGETS], rune_hit=True)

    def collapse(r):
        if has('Collapsing Rift'):
            host = r['host']
            victims = [host] + [o for o in others(host) if dot_active('Corruption', o)]
            deal('Collapsing Rift', sp * COLLAPSE_POWER, 'shadow', 'spell', victims, rune_hit=True)

    def close(r):
        if r['open']:
            r['open'] = False
            collapse(r)

    def rift_tick(s, r):
        if not r['open']:
            return
        if s.t > r['until'] + 1e-9:
            close(r)
            return
        lash(r)                         # a lash on the Rift's last moment still lands (RiftTick)
        s.at(STARVED_LASH_SEC if below(STARVED_PCT) else LASH_SEC, rift_tick, r)

    def open_rift(host):
        for r in live():
            if r['host'] == host:
                r['until'] = sim.t + rift_sec
                r['ext'] = 0.0
                r['fresh'] = False
                return r
        opened = live()
        if len(opened) >= most_rifts:
            close(min(opened, key=lambda x: x['born']))
        r = {'host': host, 'until': sim.t + rift_sec, 'born': sim.t, 'lashes': 0, 'inrow': 0, 'pending': False,
             'ext': 0.0, 'open': True, 'fresh': True}
        rifts.append(r)
        sim.at(LASH_SEC, rift_tick, r)
        return r

    def rift_on(e):
        return next((r for r in live() if r['host'] == e), None)

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def shadow_bolt_lands(s, e):
        deal('Shadow Bolt', D.effect(SHADOW_BOLT, 0) + coef(SHADOW_BOLT) * sp, 'shadow', 'spell', [e])
        if not rune:
            return
        r = rift_on(e)
        if r:
            r['pending'] = True
        opener = not r and st.pop('opener', False)      # the caster's opener: a Rift, no Corruption, lashing now
        if opener or dot_active('Corruption', e):
            r = open_rift(e)
            if opener:
                lash(r)

    def death_coil_lands(s, e):
        deal('Death Coil', D.effect(DEATH_COIL, 0) + coef(DEATH_COIL) * sp, 'shadow', 'spell', [e])

    def haunt_lands(s, e):
        deal('Haunt', D.effect(HAUNT, 0) + coef(HAUNT) * sp, 'shadow', 'spell', [e])
        debuffs[('Haunt', e)] = s.t + D.duration(HAUNT)

    # ---- the rotation ----------------------------------------------------------------------------------------------
    spread = policy.get('spread', 'main')
    kit = ['Corruption', 'Curse of Agony'] if policy.get('lean') else \
        ['Corruption', 'Curse of Agony', 'Unstable Affliction', 'Immolate (over time)']
    seeding = policy.get('seed')

    def targets_of(name):
        if spread == 'all' or (spread == 'corruption' and name in ('Corruption', 'Curse of Agony')):
            return enemies
        if name == 'Shadow Word: Pain' and spread != 'main':
            return enemies
        return enemies[:1]

    def rotation(sim):
        if rune and st.get('opener') and not seeding:   # the caster's opener: Shadow Bolt first, a Rift at once
            return lambda: sim.use('Shadow Bolt', lambda s: s.at(travel(SHADOW_BOLT), shadow_bolt_lands, 0),
                                   cast=D.cast_time(SHADOW_BOLT))
        for name in kit:
            spell = DOTS[name]
            cast = sim.hasted(D.cast_time(spell))
            for e in targets_of(name):
                if name == 'Corruption' and seeding and rune and e != 0:
                    continue                                   # the Seeds spread it
                if dot_left(name, e) < cast + 0.5:
                    return lambda n=name, e=e, sp_=spell: sim.use(n.replace(' (over time)', ''),
                                                                  dot_spell(n, e), cast=D.cast_time(sp_))
        if sim.ready('Haunt'):
            return lambda: sim.use('Haunt', lambda s: s.at(travel(HAUNT), haunt_lands, 0),
                                   cast=D.cast_time(HAUNT), cooldown=D.cooldown(HAUNT))
        if sim.ready('Death Coil'):
            return lambda: sim.use('Death Coil', lambda s: s.at(travel(DEATH_COIL), death_coil_lands, 0),
                                   cooldown=D.cooldown(DEATH_COIL))
        if seeding:
            free = [e for e in enemies if not (seeds.get(e) and seeds[e]['until'] > sim.t + 1e-9)]
            if free:
                riftless = [e for e in free if not rift_on(e)]
                e = (riftless or free)[0]
                return lambda: sim.use('Seed of Corruption', lambda s: s.at(travel(SEED), seed_lands, e),
                                       cast=D.cast_time(SEED))
        return lambda: sim.use('Shadow Bolt', lambda s: s.at(travel(SHADOW_BOLT), shadow_bolt_lands, 0),
                               cast=D.cast_time(SHADOW_BOLT))

    sim.run(rotation)
    return sim
