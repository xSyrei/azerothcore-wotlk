"""Rune of the Hungering Rift (49), spell damage: src/runes.cpp OwnDots, OpenRift, CloseRift, RiftEruption, Lash,
RiftTick, RiftHit (runes.cpp:5382-5651; constants at runes.cpp:1120-1157); hooked from spell_titan_rune_extended_hit
(Shadow Bolt and Death Coil, the Hero's own: runes.cpp:13464) and the Hero's update (RiftTick: runes.cpp:12897).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster; Dixecups'
spell power is too low for a spell damage rune.

The Hero plays an Affliction kit at 60: Corruption, Curse of Agony, Unstable Affliction (rank 2) and Immolate kept
up, Haunt (rank 1: the ranged capstone at 60, wildcard.cpp:252) on cooldown, Death Coil on cooldown, Shadow Bolt the
filler (the baseline: the same, no rune). With the rune, Shadow Bolt on the Corruption target opens the Rift (6 sec,
a lash every 2 sec) and, on its host, renews it (RiftHit) with the next lash's split pending; Death Coil is held to
renew it as it ends (Necrotic Appetite: 2 sec more on top of the renewal, once a Rift). Painful Anchoring adds
Shadow Word: Pain (a level-1 ability) to the kit. In the pack, the damage over time effects go on all 5, on
Corruption and Curse of Agony only, or on the main target only: each combination is run with every candidate
rotation and the best kept.

Approximations:
- Rune power: Rift Lash (93317), Lingering Torment's tick (93319), Last Gasp (93320), Hellmaw (93321) and Doom Echo
  (93322) are on rune_power.h's damage list: doubled; they can crit (not in patch_runes.py's cannot-crit lists) and
  always hit. The Hero's own spells take rune_power.cpp's PLAYER_DAMAGE_POWER (1.3, rune_power.cpp:34): engine.hit
  applies both. RunePower: spell power (2681, above Shadow Bolt's average).
- The lashes are timed from the opening (RiftTick: LashAt, game time), 2, 4 and 6 sec after it, the one on the
  Rift's last moment still landing: a 6 sec Rift lashes 3 times whatever the update order; a renewal keeps their
  rhythm. Every third lash (Last Gasp, Doom Echo) counts them.
- Haunt's 20% more damage over time: the Hero's warlock damage over time effects on its target only.
- Distance 25 yards: Shadow Bolt and Haunt 1.25 sec in flight, Death Coil 1.04.
- Pack: all 5 within 8 yards of the host (Many Tongues, the pending lash, Painful Anchoring, Last Gasp); Black Breath's
  12 yard cone beyond the host takes 2 of the 4 others. Enemies stand still: Haunting Rift never fires. Nobody dies in
  180 sec: Last Gasp's and Endless Appetite's death effects never fire.
- Siphon Conduit heals only (and needs a Drain Life channel): nothing for damage. Drain Soul (faster lashes while
  channelled on the host) is not played: its channel deals far less than Shadow Bolt at 60 (no execute phase).
  Seed of Corruption and Rain of Fire are not played in the pack.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 49, 'The Hungering Rift', 'damage', 'healer'
SLOTS = [
    ['Devouring Maw', 'Many Tongues', 'Black Breath', 'Hellmaw', 'Haunted Maw'],
    ['Haunting Rift', 'Open Wound', 'At Your Back', 'Painful Anchoring', 'Siphon Conduit'],
    ['Lingering Torment', 'Last Gasp', 'Endless Appetite', 'Doom Echo', 'Necrotic Appetite'],
]

RIFT_SEC, LASH_SEC = 6.0, 2.0                           # runes.cpp:1133-1134
LASH_POWER, LASH_PER_DOT, RIFT_PENDING_SHARE = 0.25, 0.05, 0.5          # runes.cpp:1135
LASH_MOST_DOTS = 5                                      # runes.cpp:1136
DEVOURING_MAW, MANY_TONGUES_SHARE, MANY_TONGUES_PENDING = 1.35, 0.6, 1.2  # runes.cpp:1149
BLACK_BREATH_SHARE = 0.5                                # runes.cpp:1150
HELLMAW_POWER, HAUNTED_MAW = 0.15, 1.2                  # runes.cpp:1151
OPEN_WOUND_STEP, OPEN_WOUND_MOST = 0.1, 0.3             # runes.cpp:1152
AT_YOUR_BACK_SHARE, PAINFUL_SHARE = 0.5, 0.5            # runes.cpp:1153
TORMENT_SHARE = 0.25                                    # runes.cpp:1154
LAST_GASP_POWER, DOOM_ECHO_POWER = 0.3, 0.25            # runes.cpp:1155
MANY_TONGUES_TARGETS, BLACK_BREATH_TARGETS, LAST_GASP_TARGETS = 2, 4, 5   # runes.cpp:1157
HAUNTED_MAW_SEC, HAUNTED_MAW_MOST, APPETITE_SEC, APPETITE_MOST = 1.0, 4.0, 1.0, 4.0  # runes.cpp:1158
TORMENT_SEC, NECROTIC_SEC = 6.0, 2.0                    # runes.cpp:1159
AT_YOUR_BACK_EVERY = 4.0                                # runes.cpp:1160
BLACK_BREATH_IN_CONE = 2                                # assumed (docstring)
HAUNT_DOTS = 1.2                                        # Haunt (48181) effect 2: +20% (Spell.dbc)

DISTANCE = 25.0
SHADOW_BOLT, CORRUPTION, AGONY, IMMOLATE = D.rank_at(686), D.rank_at(172), D.rank_at(980), D.rank_at(348)
UNSTABLE, HAUNT, DEATH_COIL, PAIN = D.rank_at(30108), D.rank_at(48181), D.rank_at(6789), D.rank_at(589)


def travel(spell_id):
    s = D._float(D.row(spell_id)[D.F['Speed']])
    return DISTANCE / s if s > 0 else 0.0


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


# name -> (spell, effect index of the tick, dot coefficient kind); the order is the refresh priority
DOTS = {'Corruption': CORRUPTION, 'Curse of Agony': AGONY, 'Unstable Affliction': UNSTABLE,
        'Immolate (over time)': IMMOLATE, 'Shadow Word: Pain': PAIN}
WARLOCK_DOTS = {'Corruption', 'Curse of Agony', 'Unstable Affliction', 'Immolate (over time)'}


def candidates(picks, count):
    """The rotations a good player would weigh (each run; the best kept): where the damage over time goes in the
    pack; with Painful Anchoring, Shadow Word: Pain played or not."""
    spreads = ('all', 'corruption', 'main') if count > 1 else ('main',)
    pains = (True, False) if picks is not None and SLOTS[1][picks[1]] == 'Painful Anchoring' else (False,)
    return [{'spread': s, 'pain': p} for s in spreads for p in pains]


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
    st = sim.state
    rift = {'gen': 0, 'until': -1.0, 'host': None, 'lashes': 0, 'pending': False, 'inrow': 0, 'extended': False,
            'back_at': -99.0}
    dots = {}
    debuffs = {}

    def others(e):
        return [o for o in enemies if o != e]

    # ---- damage over time ---------------------------------------------------------------------------------------
    def dot_active(name, enemy):
        d = dots.get((name, enemy))
        return d is not None and d['until'] > sim.t + 1e-9

    def dot_left(name, enemy):
        d = dots.get((name, enemy))
        return max(0.0, d['until'] - sim.t) if d else 0.0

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
            if rune_dot:                    # a rune tick: a strike of its own (it can crit, always hits)
                s.hit(name, amount, school, 'spell', rune=True, landed=1.0)
            else:
                s.hit(name, amount, school, 'dot')
            s.at(period, tick_fn)
        sim.at(period, tick_fn)
        return d

    def extend(name, enemy, seconds, most):
        """ExtendAura (runes.cpp:7240)."""
        d = dots.get((name, enemy))
        if not d or d['until'] <= sim.t + 1e-9:
            return
        more = min(seconds, most - d['ext'])
        if more > 0:
            d['ext'] += more
            d['until'] += more

    def rune_dot(name, enemy, fresh, seconds):
        """AddDot (runes.cpp:7290): what is left kept, up to twice a fresh one; a tick a second."""
        d = dots.get((name, enemy))
        left = d['tick'] * int(dot_left(name, enemy) + 1e-6) if d and dot_active(name, enemy) else 0.0
        total = min(left + fresh, 2.0 * fresh)
        dot_apply(name, enemy, total / seconds, 1.0, seconds, 'shadow', rune_dot=True)

    def debuff(name, enemy):
        return debuffs.get((name, enemy), -1.0) > sim.t + 1e-9

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def core(source, amount, school='shadow'):
        return sim.hit(source, amount, school, 'spell')

    def strike(source, amount, school='shadow', targets=1):
        if amount > 0 and targets > 0:
            sim.hit(source, amount, school, 'spell', targets=targets, rune=True, landed=1.0)

    def dot_spell(name, enemy):
        spell = DOTS[name]
        index = 0
        tick = (D.effect(spell, index) + coef(spell, 'dot') * sp)
        period = D.amplitude(spell, index) / 1000.0
        school = 'fire' if spell == IMMOLATE else 'shadow'

        def effect(s):
            if spell == IMMOLATE:
                core('Immolate', D.effect(IMMOLATE, 1) + coef(IMMOLATE) * sp, 'fire')
            dot_apply(name, enemy, tick, period, D.duration(spell), school, haunted=name in WARLOCK_DOTS)
        return effect

    def haunt_lands(s, e):
        core('Haunt', D.effect(HAUNT, 0) + coef(HAUNT) * sp)
        debuffs[('Haunt', e)] = s.t + D.duration(HAUNT)

    # ---- the Rift -------------------------------------------------------------------------------------------------
    def rift_on(e=None):
        return rift['until'] > sim.t + 1e-9 and (e is None or rift['host'] == e)

    def own_dots(e):
        n = sum(1 for name in DOTS if dot_active(name, e)) + (1 if dot_active('Lingering Torment', e) else 0)
        return min(LASH_MOST_DOTS, n)

    def lash(host, share):
        lash_amount = sp * LASH_POWER * (1.0 + LASH_PER_DOT * own_dots(host)) * share
        if has('Devouring Maw'):
            lash_amount *= DEVOURING_MAW
        if has('Open Wound'):
            lash_amount *= 1.0 + min(OPEN_WOUND_MOST, OPEN_WOUND_STEP * rift['inrow'])
            rift['inrow'] += 1
        if has('Haunted Maw') and debuff('Haunt', host):
            lash_amount *= HAUNTED_MAW
            # Haunt 1 sec longer (4 at most an application): it is recast on cooldown (8 sec) before its 12 run out
        pending, rift['pending'] = rift['pending'], False
        tongues = has('Many Tongues')
        if pending and tongues:
            lash_amount *= MANY_TONGUES_PENDING
        strike('Rift Lash', lash_amount)
        rift['lashes'] += 1
        struck = {host}

        def also(enemy, part):
            if enemy is not None and enemy not in struck:
                struck.add(enemy)
                strike('Rift Lash (others)', lash_amount * part)
        corrupted = [o for o in others(host) if dot_active('Corruption', o)]
        if pending and not tongues and corrupted:
            also(corrupted[0], RIFT_PENDING_SHARE)
        if tongues:
            for o in corrupted[:MANY_TONGUES_TARGETS]:
                also(o, MANY_TONGUES_SHARE)
        if has('Black Breath'):
            for o in others(host)[:min(BLACK_BREATH_TARGETS, BLACK_BREATH_IN_CONE)]:
                also(o, BLACK_BREATH_SHARE)
        if has('Painful Anchoring') and dot_active('Shadow Word: Pain', host):
            pained = [o for o in others(host) if dot_active('Shadow Word: Pain', o)]
            if pained:
                also(pained[0], PAINFUL_SHARE)
        if has('Hellmaw') and dot_active('Immolate (over time)', host):
            strike('Hellmaw', sp * HELLMAW_POWER, 'fire')
        if has('Lingering Torment'):
            rune_dot('Lingering Torment', host, lash_amount * TORMENT_SHARE, TORMENT_SEC)
        if has('Endless Appetite'):
            extend('Corruption', host, APPETITE_SEC, APPETITE_MOST)
        if rift['lashes'] % 3 == 0:
            if has('Last Gasp'):
                strike('Last Gasp', sp * LAST_GASP_POWER, targets=min(LAST_GASP_TARGETS, len(enemies)))
            if has('Doom Echo') and dot_active('Curse of Agony', host):
                strike('Doom Echo', sp * DOOM_ECHO_POWER)

    def rift_tick(s, gen):
        if gen != rift['gen'] or s.t > rift['until'] + 1e-9:
            return
        lash(rift['host'], 1.0)
        s.at(LASH_SEC, rift_tick, gen)

    def open_rift(host):
        if rift_on(host):
            rift['until'] = sim.t + RIFT_SEC
            return
        rift.update(gen=rift['gen'] + 1, until=sim.t + RIFT_SEC, host=host, lashes=0, pending=False, inrow=0,
                    extended=False, back_at=-99.0)
        sim.at(LASH_SEC, rift_tick, rift['gen'])

    def follow(e):
        """At Your Back (RiftTick): the Rift onto the Hero's selected Corruption target; a new one, a half lash."""
        if not (rune and has('At Your Back') and rift_on() and rift['host'] != e and dot_active('Corruption', e)):
            return
        rift['host'] = e
        if sim.t - rift['back_at'] >= AT_YOUR_BACK_EVERY - 1e-9:
            rift['back_at'] = sim.t
            lash(e, AT_YOUR_BACK_SHARE)

    def shadow_bolt_lands(s, e):
        core('Shadow Bolt', D.effect(SHADOW_BOLT, 0) + coef(SHADOW_BOLT) * sp)
        if not rune:
            return
        if rift_on(e):
            rift['pending'] = True
        if dot_active('Corruption', e):
            open_rift(e)

    def death_coil_lands(s, e):
        core('Death Coil', D.effect(DEATH_COIL, 0) + coef(DEATH_COIL) * sp)
        if not rune:
            return
        if not dot_active('Corruption', e):
            return
        on_host = rift_on(e)
        open_rift(e)
        if on_host and has('Necrotic Appetite') and not rift['extended']:
            rift['extended'] = True
            rift['until'] += NECROTIC_SEC

    # ---- the rotation ----------------------------------------------------------------------------------------------
    spread = policy.get('spread', 'main')
    kit = ['Corruption', 'Curse of Agony', 'Unstable Affliction', 'Immolate (over time)']
    if policy.get('pain'):
        kit.append('Shadow Word: Pain')

    def targets_of(name):
        if spread == 'all' or (spread == 'corruption' and name in ('Corruption', 'Curse of Agony')):
            return enemies
        if name == 'Shadow Word: Pain' and spread != 'main':
            return enemies
        return enemies[:1]

    def on(e, action):
        def act():
            follow(e)
            action()
        return act

    def rotation(sim):
        for name in kit:
            spell = DOTS[name]
            cast = sim.hasted(D.cast_time(spell))
            for e in targets_of(name):
                if dot_left(name, e) < cast + 0.5:
                    return on(e, lambda n=name, e=e, sp_=spell: sim.use(n.replace(' (over time)', ''),
                                                                         dot_spell(n, e), cast=D.cast_time(sp_)))
        if sim.ready('Haunt'):
            return on(0, lambda: sim.use('Haunt', lambda s: s.at(travel(HAUNT), haunt_lands, 0),
                                         cast=D.cast_time(HAUNT), cooldown=D.cooldown(HAUNT)))
        if sim.ready('Death Coil'):
            left = rift['until'] - sim.t
            fly = travel(DEATH_COIL)
            if not rune or (rift_on(0) and fly + 0.05 < left < fly + 1.0):
                return on(0, lambda: sim.use('Death Coil', lambda s: s.at(fly, death_coil_lands, 0),
                                             cooldown=D.cooldown(DEATH_COIL)))
        return on(0, lambda: sim.use('Shadow Bolt', lambda s: s.at(travel(SHADOW_BOLT), shadow_bolt_lands, 0),
                                     cast=D.cast_time(SHADOW_BOLT)))

    sim.run(rotation)
    return sim
