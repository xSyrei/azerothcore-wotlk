"""Rune of the Thousand Whispers (65), a new rune (rune-rework/65_ThousandWhispers.md): the Shadow Priest's
AoE rune. src/runes.cpp: the Thousand Whispers's section
(PsychicTide, WhisperTick, AddWhispers; constants by the WhisperModifier enum).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60).

The design:
- Each tick of the Hero's Shadow Word: Pain adds a Whisper to its enemy; each Mind Sear tick adds one to every enemy
  it strikes (WHISPERS_MOST each). Mind Sear's ticks also leave the Hero's Shadow Word: Pain on every enemy they
  strike that lacks it (the pack's Pain comes from the Sear).
- Mind Blast unleashes a Psychic Tide at its target: every enemy within 10 yards carrying Whispers takes TIDE_PER of
  spell power per Whisper as Shadow damage (a rune strike), its Whispers spent. Shadow Word: Death unleashes one too.
- Mind Flay's ticks add a Whisper to its target (the interaction: the single-target builder).

The kit (no rune): Shadow Word: Pain, Vampiric Touch (talent, level 50) and Devouring Plague kept up on the target,
Mind Blast and Shadow Word: Death (rank 1, level 62: reachable at 42) on cooldown, Mind Flay the filler; in the pack
Mind Sear (rank 1, level 75: reachable at 55; it strikes every enemy within 10 yards of its target but the target:
spell_pri_mind_sear) the filler, Shadow Word: Pain on the others by hand when that pays (a policy, tried with and
without the rune).

Data (data.py, the patched Spell.dbc at 60): Shadow Word: Pain 10894 (128 + 18.33% a tick, 6 of 3 sec), Vampiric
Touch 34916 (120 + 40% a tick, 5 of 3 sec, 1.5 sec cast), Devouring Plague 19280 (113 + 18% a tick, 8 of 3 sec),
Mind Blast 10947 (522 + 42.86%, 1.5 sec, 8 sec), Shadow Word: Death 32379 (486 + 42.86%, 12 sec), Mind Flay 18807
(3 ticks of 121 + 25.7% over 3 sec: runes.cpp:4830's FlayTick), Mind Sear 48045 / 49821 (5 ticks of 190 + 28.57%
over 5 sec).

Approximations:
- Expected values; Mind Blast and Death land as cast (no travel).
- Pack: 5 enemies within 10 yards of each other; the Hero's target is enemy 0, Mind Sear channelled on it.
- Rune power: the Tide, Lingering Madness, the apparitions and the echo are rune strikes (x2, crit, always land);
  the Hero's own spells x1.3 (engine).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 65, 'The Thousand Whispers', 'damage', 'healer'
SLOTS = [
    ['Restless Whispers', 'Vampiric Whispers', 'Plague Whispers', 'Echoing Whispers', 'Searing Whispers'],
    ['Crashing Tide', 'Undertow', 'Deathly Tide', 'Rising Tide', 'Tide of Pain'],
    ['Lingering Madness', 'Shadowy Apparitions', 'Devouring Madness', 'Searing Madness', 'Echoing Tide'],
]

# ---- the core -------------------------------------------------------------------------------------------------
WHISPERS_MOST = 5
TIDE_PER = 0.16                 # of spell power per Whisper spent, each enemy
TIDE_MAIN = 1.6                 # the Tide's own target (Mind Blast's or Death's) takes 60% more
FLAY_WHISPERS = 1               # Mind Flay's ticks: a Whisper on its target
# ---- slot 1: Whispers -----------------------------------------------------------------------------------------
RESTLESS_MOST = 8
# Vampiric Whispers: Vampiric Touch's ticks add a Whisper to every enemy within 10 yards of its enemy
PLAGUE_WHISPERS, PLAGUE_MORE = 2, 1.25   # Devouring Plague's ticks add 2 Whispers; its ticks 25% stronger
ECHOING_LEFT = 2                # a Tide leaves 2 Whispers behind on each enemy
SEARING_TARGET = 0.5            # Searing Whispers: Mind Sear also strikes its own target for half, a Whisper there
# ---- slot 2: Tide ---------------------------------------------------------------------------------------------
CRASHING = 1.30
UNDERTOW, UNDERTOW_SEC = 0.10, 8.0
DEATHLY = 2.0                   # Shadow Word: Death's Tide counts every Whisper twice
RISING_CUT, RISING_MOST = 0.5, 2.5      # Mind Blast's cooldown 0.5 sec shorter for each enemy the Tide struck
PAIN_TIDE_MORE = 1.15           # Tide of Pain: refreshes Pain on every enemy struck, and 15% more to them
# ---- slot 3: Madness ------------------------------------------------------------------------------------------
LINGER_SHARE, LINGER_SEC = 0.40, 6.0
APPARITION_AT, APPARITION_POWER = 3, 0.30   # each enemy struck with 3+ Whispers: an apparition for 30% at another
DEVOURING_MORE = 1.2            # the Tide on enemies with your Devouring Plague; and it spreads the Plague
SEARING_MORE, SEARING_SEC = 1.35, 5.0       # Mind Sear 35% more for 5 sec after a Tide
ECHO_SHARE, ECHO_DELAY = 0.35, 2.0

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
    st = {'undertow': [-1.0] * len(enemies), 'searing': -1.0, 'opener': True}

    def more_on(e):
        return 1.0 + (UNDERTOW if has('Undertow') and st['undertow'][e] > sim.t + 1e-9 else 0.0)

    def strike(source, amount, e):
        if amount > 0:
            return sim.hit(source, amount * more_on(e), 'shadow', 'spell', targets=1, rune=True, landed=1.0)
        return 0.0

    def whisper(e, n=1):
        if rune:
            if st['opener']:                            # the caster's opener: the pull's first Whisper lands 8
                st['opener'] = False
                n = RESTLESS_MOST
            whispers[e] = min(most, whispers[e] + n)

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

    def pain_on(e):
        dot_apply('Shadow Word: Pain', e, D.effect(SWP, 0) + coef(SWP, 'dot') * sp, 3.0, D.duration(SWP),
                  on_tick=lambda s: whisper(e))

    def vt_on(e):
        on = (lambda s: [whisper(o) for o in enemies]) if has('Vampiric Whispers') else None
        dot_apply('Vampiric Touch', e, D.effect(VT, 1) + coef(VT, 'dot') * sp, 3.0, D.duration(VT), on_tick=on)

    def plague_tick(e):
        def fn(s):
            if has('Plague Whispers'):
                whisper(e, PLAGUE_WHISPERS)
        return fn

    def dp_on(e):
        dot_apply('Devouring Plague', e, (D.effect(DP, 0) + coef(DP, 'dot') * sp)
                  * (PLAGUE_MORE if has('Plague Whispers') else 1.0), 3.0, D.duration(DP),
                  on_tick=plague_tick(e))

    # ---- the Tide -------------------------------------------------------------------------------------------------
    def tide(source_more=1.0, main=0):
        if not rune:
            return
        struck = [e for e in enemies if whispers[e] > 1e-9]
        for e in struck:
            n = whispers[e]
            amount = sp * TIDE_PER * n * source_more * (TIDE_MAIN if e == main else 1.0)
            if has('Crashing Tide'):
                amount *= CRASHING
            if has('Tide of Pain'):
                amount *= PAIN_TIDE_MORE
            if has('Devouring Madness') and dot_active('Devouring Plague', e):
                amount *= DEVOURING_MORE
            strike('Psychic Tide', amount, e)
            if has('Lingering Madness'):
                dot_apply('Lingering Madness', e, amount * LINGER_SHARE / LINGER_SEC, 1.0, LINGER_SEC,
                          rune_dot=True)
            if has('Shadowy Apparitions') and n >= APPARITION_AT - 1e-9:
                other = (e + 1) % len(enemies)
                strike('Shadowy Apparition', sp * APPARITION_POWER, other)
            if has('Echoing Tide'):
                sim.at(ECHO_DELAY, lambda s, a=amount, e=e: strike('Echoing Tide', a * ECHO_SHARE, e))
            if has('Undertow'):
                st['undertow'][e] = sim.t + UNDERTOW_SEC
            if has('Tide of Pain'):
                pain_on(e)
            if has('Devouring Madness') and not dot_active('Devouring Plague', e):
                dp_on(e)
            whispers[e] = min(ECHOING_LEFT, n) if has('Echoing Whispers') else 0.0
        if has('Rising Tide'):
            sim.reduce_cooldown('Mind Blast', min(RISING_MOST, RISING_CUT * len(struck)))
        if has('Searing Madness'):
            st['searing'] = sim.t + SEARING_SEC

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def mind_blast(s):
        sim.hit('Mind Blast', (D.effect(MIND_BLAST, 0) + coef(MIND_BLAST) * sp) * more_on(0), 'shadow', 'spell')
        tide()

    def death(s):
        sim.hit('Shadow Word: Death', (D.effect(SWD, 0) + coef(SWD) * sp) * more_on(0), 'shadow', 'spell')
        tide(DEATHLY if has('Deathly Tide') else 1.0)

    def flay_tick(s):
        sim.hit('Mind Flay', (FLAY_BASE + FLAY_POWER * sp) * more_on(0), 'shadow', 'spell')
        if rune:
            whisper(0, FLAY_WHISPERS)

    def sear_tick(s):
        others = enemies[1:]
        if not others:
            return
        amount = D.effect(SEAR_TICK, 0) + coef(SEAR_TICK) * sp
        if has('Searing Madness') and st['searing'] > s.t + 1e-9:
            amount *= SEARING_MORE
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
