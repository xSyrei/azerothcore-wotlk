"""Rune of the Thousand Whispers (65), its second rework (Contagion of Madness): the Shadow Priest's spreading
rune. src/runes.cpp: the Thousand Whispers's section (AddWhispers, PsychicShatter, PsychicTide, FinalWhisper,
WhisperTick, WhisperTaken; constants by the WhisperModifier enum).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60).

The design:
- Each tick of the Hero's Shadow Word: Pain adds a Whisper to its enemy, each Mind Flay tick one to its target, each
  Mind Sear tick one to every enemy it strikes (and their Pain on those without). Each Whisper: the enemy takes
  WHISPER_STEP more of the Hero's Shadow damage (WHISPERS_MOST at most).
- At WHISPERS_MOST the mind Breaks: Psychic Shatter (BREAK_POWER of spell power) on it, SHATTER_SPLASH of it on
  every other enemy within 10 yards; its Whispers gone, LEAP_WHISPERS leap to each other enemy within 10 yards; Broken Mind: no Break
  there again for 10 sec.
- Mind Blast's Psychic Tide: every enemy within 10 yards with Whispers struck for TIDE_PER a Whisper (the target
  double), none spent; then TIDE_WHISPERS on each.
- Shadow Word: Death's Final Whisper: every Whisper on its target spent, FINAL_PER of spell power each.

The kit (no rune): Shadow Word: Pain, Vampiric Touch (talent, level 50) and Devouring Plague kept up on the target,
Mind Blast and Shadow Word: Death on cooldown, Mind Flay the filler; in the pack Mind Sear the filler (it strikes
every enemy within 10 yards of its target but the target), Shadow Word: Pain on the others by hand when that pays.

Approximations:
- Expected values; Mind Blast and Death land as cast (no travel).
- Pack: 5 enemies within 10 yards of each other; the Hero's target is enemy 0.
- Rune power: the Shatter, Tide, Final Whisper, Lingering Madness, apparitions and Echoing Madness are rune strikes
  (x2, crit, always land); the Hero's own spells x1.3 (engine). Every Shadow hit of the Hero's takes the Whispers'.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 65, 'The Thousand Whispers', 'damage', 'healer'
SLOTS = [
    ['Restless Whispers', 'Echoing Pain', 'Deep Flay', 'Searing Whispers', 'Insidious Whispers'],
    ['Crashing Tide', 'Rising Tide', 'Tide of Pain', 'Undertow', 'Wide Tide'],
    ['Contagion', 'Lingering Madness', 'Shadowy Apparitions', 'Deathly Silence', 'Echoing Madness'],
]

# ---- the core -------------------------------------------------------------------------------------------------
WHISPERS_MOST, WHISPER_STEP = 10, 0.03
BREAK_POWER, SHATTER_SPLASH, LEAP_WHISPERS, BROKEN_SEC = 1.25, 0.1, 3, 12.0
TIDE_PER, TIDE_MAIN, TIDE_WHISPERS = 0.06, 2.0, 3
FINAL_PER = 0.35
OPENER_WHISPERS = 8
# ---- slot 1: Whispers -----------------------------------------------------------------------------------------
RESTLESS_MOST, RESTLESS_SHATTER = 15, 1.2
DEEP_FLAY_WHISPERS, DEEP_FLAY_MORE = 2, 1.15
SEARING_TARGET = 0.5
INSIDIOUS_STEP = 0.04
# ---- slot 2: Tide ---------------------------------------------------------------------------------------------
CRASHING = 1.30
RISING_CUT, RISING_MOST = 0.5, 2.5
PAIN_TIDE_MORE = 2
UNDERTOW, UNDERTOW_SEC = 0.10, 8.0
# Wide Tide: 20 yards (the pack stands within 10: no change here)
# ---- slot 3: Madness ------------------------------------------------------------------------------------------
CONTAGION_WHISPERS = 5
LINGER_SHARE, LINGER_SEC = 0.40, 6.0
APPARITIONS, APPARITION_POWER = 3, 0.30
SILENCE_MORE = 1.5
ECHO_SHARE, ECHO_DELAY = 0.30, 2.0

SWP, VT, DP = D.rank_at(589), D.rank_at(34914), D.rank_at(2944)
MIND_BLAST, SWD, MIND_FLAY, MIND_SEAR = D.rank_at(8092), D.rank_at(32379), D.rank_at(15407), D.rank_at(48045)
SEAR_TICK = 49821
FLAY_BASE, FLAY_POWER = 121.0, 0.257


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    out = []
    for pain_all in ((False, True) if count > 1 else (False,)):
        for sear in ((True, False) if count > 1 else (False,)):
            for vt_all in ((False, True) if count > 1 else (False,)):
                out.append({'pain_all': pain_all, 'sear': sear, 'vt_all': vt_all})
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
    whispers = [0.0] * len(enemies)
    most = RESTLESS_MOST if has('Restless Whispers') else WHISPERS_MOST
    step = INSIDIOUS_STEP if has('Insidious Whispers') else WHISPER_STEP
    st = {'undertow': [-1.0] * len(enemies), 'broken': [-1.0] * len(enemies), 'opener': True, 'breaks': 0}

    def more_on(e):
        if not rune:
            return 1.0
        under = 1.0 + (UNDERTOW if st['undertow'][e] > sim.t + 1e-9 else 0.0)
        return (1.0 + step * whispers[e]) * under

    def strike(source, amount, e):
        if amount > 0:
            return sim.hit(source, amount * more_on(e), 'shadow', 'spell', targets=1, rune=True, landed=1.0)
        return 0.0

    def shatter(e):
        st['breaks'] += 1
        amount = sp * BREAK_POWER * (RESTLESS_SHATTER if has('Restless Whispers') else 1.0)
        struck = [(e, amount)] + [(o, amount * SHATTER_SPLASH) for o in enemies if o != e]
        for v, a in struck:
            strike('Psychic Shatter', a, v)
            if has('Lingering Madness'):
                dot_apply('Lingering Madness', v, a * LINGER_SHARE / LINGER_SEC, 1.0, LINGER_SEC, rune_dot=True)
        whispers[e] = 0.0
        st['broken'][e] = sim.t + BROKEN_SEC
        if has('Shadowy Apparitions'):
            for i in range(APPARITIONS):
                strike('Shadowy Apparition', sp * APPARITION_POWER, enemies[i % len(enemies)])
        if has('Echoing Madness'):
            for v, a in struck:
                sim.at(ECHO_DELAY, lambda s, a=a, v=v: strike('Echoing Madness', a * ECHO_SHARE, v))
        leap = CONTAGION_WHISPERS if has('Contagion') else LEAP_WHISPERS
        for o in enemies:
            if o != e:
                whisper(o, leap)

    def whisper(e, n=1):
        if not rune:
            return
        if st['opener']:                            # the caster's opener: the pull's first Whisper lands 8
            st['opener'] = False
            n = max(n, OPENER_WHISPERS)
        whispers[e] = min(most, whispers[e] + n)
        if whispers[e] >= most - 1e-9 and st['broken'][e] <= sim.t + 1e-9:
            shatter(e)

    def dot_left(name, e):
        d = dots.get((name, e))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_active(name, e):
        return dot_left(name, e) > 1e-9

    def dot_apply(name, e, tick, period, seconds, on_tick=None, rune_dot=False):
        old = dots.get((name, e))
        if old and old['until'] > sim.t + 1e-9 and not rune_dot:
            old['until'] = sim.t + seconds + (period - ((sim.t - old['start']) % period))  # refresh keeps rhythm
            old['tick'] = tick
            return
        d = {'until': sim.t + seconds, 'tick': tick, 'start': sim.t}
        dots[(name, e)] = d

        def tick_fn(s):
            if dots.get((name, e)) is not d or s.t > d['until'] + 1e-6:
                return
            if rune_dot:
                strike(name, d['tick'], e)
            else:
                sim.hit(name, d['tick'] * more_on(e), 'shadow', 'dot')
            if on_tick:
                on_tick(s)
            s.at(period, tick_fn)
        sim.at(period, tick_fn)

    def pain_tick(e):
        def fn(s):
            whisper(e)
            if has('Echoing Pain'):                  # one other enemy, one without Pain first
                others = [o for o in enemies if o != e]
                if others:
                    bare = [o for o in others if not dot_active('Shadow Word: Pain', o)]
                    whisper((bare or others)[0])
        return fn

    def pain_on(e):
        dot_apply('Shadow Word: Pain', e, D.effect(SWP, 0) + coef(SWP, 'dot') * sp, 3.0, D.duration(SWP),
                  on_tick=pain_tick(e))

    def vt_on(e):
        dot_apply('Vampiric Touch', e, D.effect(VT, 1) + coef(VT, 'dot') * sp, 3.0, D.duration(VT))

    def dp_on(e):
        dot_apply('Devouring Plague', e, D.effect(DP, 0) + coef(DP, 'dot') * sp, 3.0, D.duration(DP))

    # ---- the Tide -------------------------------------------------------------------------------------------------
    def tide(main=0):
        if not rune:
            return
        struck = 0
        for e in enemies:
            if has('Undertow'):
                st['undertow'][e] = sim.t + UNDERTOW_SEC
            n = whispers[e]
            if n > 1e-9:
                strike('Psychic Tide', sp * TIDE_PER * n * (TIDE_MAIN if e == main else 1.0)
                       * (CRASHING if has('Crashing Tide') else 1.0), e)
                struck += 1
        for e in enemies:
            if has('Tide of Pain'):
                pain_on(e)
            whisper(e, TIDE_WHISPERS + (PAIN_TIDE_MORE if has('Tide of Pain') else 0))
        if has('Rising Tide') and struck:
            sim.reduce_cooldown('Mind Blast', min(RISING_MOST, RISING_CUT * struck))

    def final_whisper(e=0):
        n = whispers[e]
        if not rune or n < 1e-9:
            return
        silence = has('Deathly Silence')
        amount = sp * FINAL_PER * n * (SILENCE_MORE if silence else 1.0)
        breaks = silence and n >= WHISPERS_MOST - 1e-9 and st['broken'][e] <= sim.t + 1e-9
        strike('Final Whisper', amount, e)
        whispers[e] = 0.0
        if breaks:
            shatter(e)

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def mind_blast(s):
        sim.hit('Mind Blast', (D.effect(MIND_BLAST, 0) + coef(MIND_BLAST) * sp) * more_on(0), 'shadow', 'spell')
        tide()

    def death(s):
        sim.hit('Shadow Word: Death', (D.effect(SWD, 0) + coef(SWD) * sp) * more_on(0), 'shadow', 'spell')
        final_whisper()

    def flay_tick(s):
        deep = has('Deep Flay')
        sim.hit('Mind Flay', (FLAY_BASE + FLAY_POWER * sp) * more_on(0) * (DEEP_FLAY_MORE if deep else 1.0),
                'shadow', 'spell')
        whisper(0, DEEP_FLAY_WHISPERS if deep else 1)

    def sear_tick(s):
        others = enemies[1:]
        if not others:
            return
        amount = D.effect(SEAR_TICK, 0) + coef(SEAR_TICK) * sp
        if has('Searing Whispers'):
            sim.hit('Mind Sear', amount * SEARING_TARGET * more_on(0), 'shadow', 'spell')
            whisper(0)
        for o in others:
            sim.hit('Mind Sear', amount * more_on(o), 'shadow', 'spell')
            if rune:
                whisper(o)
                if not dot_active('Shadow Word: Pain', o):
                    pain_on(o)

    # ---- the rotation ---------------------------------------------------------------------------------------------
    death_cd = D.cooldown(SWD)

    def rotation(sim):
        gcd = sim.gcd()
        if dot_left('Vampiric Touch', 0) < sim.hasted(D.cast_time(VT)) + 0.1:
            return lambda: sim.use('Vampiric Touch', lambda s: vt_on(0), cast=D.cast_time(VT))
        if dot_left('Shadow Word: Pain', 0) < 0.1:
            return lambda: sim.use('Shadow Word: Pain', lambda s: pain_on(0))
        if dot_left('Devouring Plague', 0) < 0.1:
            return lambda: sim.use('Devouring Plague', lambda s: dp_on(0))
        if sim.ready('Mind Blast'):
            return lambda: sim.use('Mind Blast', mind_blast, cast=D.cast_time(MIND_BLAST),
                                   cooldown=D.cooldown(MIND_BLAST))
        if sim.ready('Shadow Word: Death'):
            return lambda: sim.use('Shadow Word: Death', death, cooldown=death_cd)
        if policy['pain_all']:
            for e in enemies[1:]:
                if dot_left('Shadow Word: Pain', e) < 0.1:
                    return lambda e=e: sim.use('Shadow Word: Pain', lambda s: pain_on(e))
        if policy['vt_all']:
            for e in enemies[1:]:
                if dot_left('Vampiric Touch', e) < sim.hasted(D.cast_time(VT)) + 0.1:
                    return lambda e=e: sim.use('Vampiric Touch', lambda s: vt_on(e), cast=D.cast_time(VT))
        if policy['sear'] and len(enemies) > 1:
            return lambda: sim.channel('Mind Sear', 5.0, 5, sear_tick)
        return lambda: sim.channel('Mind Flay', 3.0, 3, flay_tick)

    sim.run(rotation)
    return sim
