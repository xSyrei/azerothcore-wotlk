"""Rune of the Hollow Congregation (30), its second rework (The Congregation Grows): src/runes.cpp's Hollow
Congregation section (RaiseAcolyte, HollowFlay, AcolyteBolt, HollowSermon, HollowRites, AcolyteDetonate; constants
by the HollowModifier enum), the acolyte's AI npc_titan_rune_hollow_echo; spell scripts spell_titan_rune_mind_flay
(OnCast: an acolyte), spell_titan_rune_mind_blast (AfterHit: the Sermon) and spell_titan_rune_thousand_whispers
(Shadow Word: Death's AfterHit: Last Rites).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60).

The design:
- Each Mind Flay raises a Hollow Acolyte for ACOLYTE_S (MAX_ACOLYTES at most, one past it taking the oldest's
  place). Every BOLT_S each casts a Hollow Bolt at the Hero's target: BOLT_POWER of spell power, DOT_STEP more for
  each of the Hero's damage over time effects there (DOTS_MOST at most).
- Mind Blast's Sermon: each acolyte casts its own Mind Blast (SERMON_POWER) at the target, 0.15 sec apart, and its
  ACOLYTE_S start over.
- Shadow Word: Death's Last Rites: every acolyte sacrificed, each detonating on the target for RITES_POWER (half of
  it to every other enemy within 8 yards).

The kit: Shadow Word: Pain, Vampiric Touch and Devouring Plague kept up on the target, Mind Blast on cooldown,
Shadow Word: Death on cooldown (with the rune: when enough acolytes stand, a policy), Mind Flay the filler; in the
pack Mind Sear the filler when that pays (a policy: it raises no acolytes).

Approximations:
- Expected values; the acolytes' strikes are the Hero's (EchoStrike: their crit), rune power x2 (90923-90925 in
  rune_power.h); the Hero's own spells x1.3 (engine).
- The acolytes' first bolt: a random 0.3 sec to BOLT_S after they rise (taken as half of BOLT_S).
- Pack: 5 enemies clumped; Accusation's line through the target hits 2 of them; the Hero's dots on the target only
  (Dissonance's other targets with the Hero's damage over time: none, so it does nothing here).
- Not modelled: Haunted Ground's reach (only its 20%), Martyrdom (a heal).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 30, 'Hollow Congregation', 'damage', 'healer'
SLOTS = [
    ['Swelling Choir', 'Zealots', 'Fervor', 'Twin Shadows', 'Haunted Ground'],
    ['Unison', 'Dissonance', 'Accusation', 'Litany', 'Procession'],
    ['Last Word', 'Martyrdom', 'Rising Again', 'Unholy Detonation', 'Void Communion'],
]

# ---- the core -------------------------------------------------------------------------------------------------
ACOLYTE_S, BOLT_S, MAX_ACOLYTES = 20.0, 1.5, 6
BOLT_POWER, DOT_STEP, DOTS_MOST = 0.08, 0.10, 3
SERMON_POWER, SERMON_STAGGER = 0.27, 0.15
RITES_POWER, RITES_SPLASH = 0.55, 0.5
OPENER_RAISED = 3
# ---- slot 1: Congregation -------------------------------------------------------------------------------------
SWELLING = 8
ZEALOT_S, ZEALOT_BOLT_S = 15.0, 1.0
FERVOR_STEP = 0.04
TWIN_RAISED, TWIN_SHADOWS = 2, 0.85
HAUNTED = 1.2
# ---- slot 2: Sermon -------------------------------------------------------------------------------------------
UNISON_MORE = 1.25
ACCUSATION_SHARE, PACK_LINE = 0.8, 2
LITANY_MORE, LITANY_S = 1.3, 6.0
PROCESSION_CUT, PROCESSION_MOST = 0.5, 3.0
# ---- slot 3: Rites --------------------------------------------------------------------------------------------
LAST_WORD_SHARE = 0.5
RISING_KEPT = 2
COMMUNION_RAISED = 3

SWP, VT, DP = D.rank_at(589), D.rank_at(34914), D.rank_at(2944)
MIND_BLAST, SWD, MIND_FLAY, MIND_SEAR = D.rank_at(8092), D.rank_at(32379), D.rank_at(15407), D.rank_at(48045)
SEAR_TICK = 49821
FLAY_BASE, FLAY_POWER = 121.0, 0.257


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    out = []
    for rites_at in ((3, 6, 99) if picks is not None else (99,)):
        for sear in ((False, True) if count > 1 else (False,)):
            out.append({'rites_at': rites_at, 'sear': sear})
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
    others = sim.target.count - 1
    dots = {}
    st = {'acolytes': [], 'opener': True, 'litany': -1.0, 'communion': False}
    most = SWELLING if has('Swelling Choir') else MAX_ACOLYTES
    life = ZEALOT_S if has('Zealots') else ACOLYTE_S
    every = ZEALOT_BOLT_S if has('Zealots') else BOLT_S

    def strike(source, amount, targets=1):
        if amount > 0:
            sim.hit(source, amount, 'shadow', 'spell', targets=targets, rune=True, landed=1.0)

    # ---- the Hero's damage over time ---------------------------------------------------------------------------
    def dot_left(name):
        d = dots.get(name)
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_apply(name, tick, period, seconds):
        old = dots.get(name)
        if old and old['until'] > sim.t + 1e-9:
            old['until'] = sim.t + seconds + (period - ((sim.t - old['start']) % period))
            return
        d = {'until': sim.t + seconds, 'start': sim.t}
        dots[name] = d

        def tick_fn(s):
            if dots.get(name) is not d or s.t > d['until'] + 1e-6:
                return
            sim.hit(name, tick, 'shadow', 'dot')
            s.at(period, tick_fn)
        sim.at(period, tick_fn)

    def dots_up():
        return min(DOTS_MOST, sum(1 for d in dots.values() if d['until'] > sim.t + 1e-9))

    # ---- the acolytes ------------------------------------------------------------------------------------------
    def live():
        st['acolytes'] = [a for a in st['acolytes'] if a['alive']]
        return st['acolytes']

    def bolt_amount():
        amount = sp * BOLT_POWER * (1.0 + DOT_STEP * dots_up())
        if has('Fervor'):
            amount *= 1.0 + FERVOR_STEP * (max(1, len(live())) - 1)
        if has('Twin Shadows'):
            amount *= TWIN_SHADOWS
        if has('Haunted Ground'):
            amount *= HAUNTED
        if sim.t < st['litany'] - 1e-9:
            amount *= LITANY_MORE
        return amount

    def detonate(share):
        amount = sp * RITES_POWER * share
        strike('Last Rites', amount)
        if others:
            strike('Last Rites', amount * (1.0 if has('Unholy Detonation') else RITES_SPLASH), targets=others)

    def bolt(s, a):
        if not a['alive']:
            return
        strike('Hollow Bolt', bolt_amount())
        s.at(every, bolt, a)

    def expire(s, a):
        if not a['alive'] or s.t < a['until'] - 1e-9:
            return
        a['alive'] = False
        if has('Last Word'):
            detonate(LAST_WORD_SHARE)

    def raise_one():
        acolytes = live()
        if len(acolytes) >= most:
            acolytes[0]['alive'] = False
        a = {'alive': True, 'until': sim.t + life}
        st['acolytes'].append(a)
        sim.at(every / 2.0, bolt, a)
        sim.at(life, expire, a)

    def hollow_flay():
        if not rune:
            return
        calls = TWIN_RAISED if has('Twin Shadows') else 1
        if st['opener'] or st['communion']:
            calls = max(calls, COMMUNION_RAISED if st['communion'] else OPENER_RAISED)
        st['opener'] = st['communion'] = False
        for _ in range(calls):
            raise_one()

    def sermon():
        acolytes = live()
        if not acolytes:
            return
        unison, accusation = has('Unison'), has('Accusation')
        amount = sp * SERMON_POWER * (UNISON_MORE if unison else 1.0)
        for i, a in enumerate(acolytes):
            a['until'] = sim.t + life
            sim.at(life, expire, a)

            def blast(s, a=a):
                if not a['alive']:
                    return
                if accusation:
                    strike('Sermon', amount * ACCUSATION_SHARE, targets=min(1 + others, PACK_LINE))
                else:
                    strike('Sermon', amount)
            sim.at(0.0 if unison else SERMON_STAGGER * i, blast)
        if has('Litany'):
            st['litany'] = sim.t + LITANY_S
        if has('Procession'):
            sim.reduce_cooldown('Mind Blast', min(PROCESSION_MOST, PROCESSION_CUT * len(acolytes)))

    def rites():
        acolytes = live()
        kept = min(RISING_KEPT, len(acolytes)) if has('Rising Again') else 0
        gone = acolytes[:len(acolytes) - kept]
        if not gone:
            return
        for a in gone:
            a['alive'] = False
            detonate(1.0)
        if has('Void Communion'):
            sim.reduce_cooldown('Mind Blast', 99.0)
            st['communion'] = True

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def mind_blast(s):
        sim.hit('Mind Blast', D.effect(MIND_BLAST, 0) + coef(MIND_BLAST) * sp, 'shadow', 'spell')
        if rune:
            sermon()

    def death(s):
        sim.hit('Shadow Word: Death', D.effect(SWD, 0) + coef(SWD) * sp, 'shadow', 'spell')
        if rune:
            rites()

    def flay():
        hollow_flay()
        sim.channel('Mind Flay', 3.0, 3,
                    lambda s: sim.hit('Mind Flay', FLAY_BASE + FLAY_POWER * sp, 'shadow', 'spell'))

    def sear_tick(s):
        sim.hit('Mind Sear', D.effect(SEAR_TICK, 0) + coef(SEAR_TICK) * sp, 'shadow', 'spell', targets=others)

    # ---- the rotation ------------------------------------------------------------------------------------------
    death_cd = D.cooldown(SWD)

    def rotation(sim):
        if rune and st['opener']:                       # the caster's opener: Mind Flay first, 3 acolytes
            return flay
        if dot_left('Vampiric Touch') < sim.hasted(D.cast_time(VT)) + 0.1:
            return lambda: sim.use('Vampiric Touch', lambda s: dot_apply(
                'Vampiric Touch', D.effect(VT, 1) + coef(VT, 'dot') * sp, 3.0, D.duration(VT)),
                cast=D.cast_time(VT))
        if dot_left('Shadow Word: Pain') < 0.1:
            return lambda: sim.use('Shadow Word: Pain', lambda s: dot_apply(
                'Shadow Word: Pain', D.effect(SWP, 0) + coef(SWP, 'dot') * sp, 3.0, D.duration(SWP)))
        if dot_left('Devouring Plague') < 0.1:
            return lambda: sim.use('Devouring Plague', lambda s: dot_apply(
                'Devouring Plague', D.effect(DP, 0) + coef(DP, 'dot') * sp, 3.0, D.duration(DP)))
        if sim.ready('Mind Blast'):
            return lambda: sim.use('Mind Blast', mind_blast, cast=D.cast_time(MIND_BLAST),
                                   cooldown=D.cooldown(MIND_BLAST))
        if sim.ready('Shadow Word: Death') and (not rune or len(live()) >= min(policy['rites_at'], most)):
            return lambda: sim.use('Shadow Word: Death', death, cooldown=death_cd)
        if policy['sear'] and others:
            return lambda: sim.channel('Mind Sear', 5.0, 5, sear_tick)
        return flay

    sim.run(rotation)
    return sim
