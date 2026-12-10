"""Rune of the Hollow Congregation (30), ranged spell damage: src/runes.cpp CallEcho (:4860), the echo's AI
npc_titan_rune_hollow_echo (:12522, its Channel :12608), CommandEchoes (:4996), HollowBolt (:4893), BarrageDone
(:4923), HollowPatchTick (:4950); constants at runes.cpp:1370-1395; spell scripts spell_titan_rune_mind_flay
(:12371, OnCast) and spell_titan_rune_mind_blast (:12389, AfterHit).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster (Dixecups'
spell power is low). Level 60.

The Hero (a shadow caster): Shadow Word: Pain and Corruption kept up, Mind Blast on cooldown, Mind Flay the filler
(ranks at 60: Mind Flay 18807, Mind Blast 10947, Shadow Word: Pain 10894, Corruption 25311). Each Mind Flay calls a
Hollow Echo (10 sec, 3 at most, a fourth replacing the oldest) that channels a weaker Mind Flay on the target: 40% of
the Hero's Mind Flay tick (FlayTick: its rank's 121 and 0.257 of spell power, :4822), 5% more for each damage over
time of the Hero's there (SW:P and Corruption: 10%). Mind Blast commands every echo: a barrage of 3 bolts of 60% of a
tick, 0.4 sec apart; a barrage ending on the Hero's SW:P target leaves a patch (10% of spell power a second to up to
3 enemies, 3 sec, renewed).

Approximations and findings:
- The echoes cast with the Hero as original caster (EchoStrike; spell_titan_rune_dot's tick for a summon's dot):
  their channel ticks, bolts, screams and Last Word crit at the Hero's spell crit (Spell.cpp:8781-8794). Rune power
  doubles them (90834, 90923-90925, 91786-91788 are in rune_power.h's list); 1.3 on the Hero's own spells
  (rune_power.cpp:34).
- The echo's channel: tried every 0.5 sec from 0.2 sec after it appears (:12536-12540), a 3 sec channel of 3 ticks
  (Hollow Flay 90922: 1 sec amplitude), the next one at the next try after it ends (3 ticks every 3.5 sec); quiet
  1.5 sec after a command (:5036; its channel interrupted, :5029); its tick fixed as each channel starts (DotsOn).
- The patch: renewed as each echo's barrage ends; it ticks at 1 and 2 sec after the last renewal and is gone at 3
  (HollowPatchTick's timer resets to 0 at each tick and is checked against PatchUntil first). Hollow Patch ticks
  cannot crit (patch_runes.py:2875).
- Pack: 5 enemies clumped; Accusation's scream (a 2 yard half-width line from the echo through its victim and 3
  yards on) hits 2 of them; the patch 3. The Hero flays and blasts one target; their dots are on it alone, so the
  Corruption split (another Corruption target) and Dissonance (other SW:P targets) find nobody.
- Possession (CallEcho, Target()): each echo keeps to the enemy it was called for (not the Hero's target) and
  follows it; a fourth replaces the oldest as without it, so on one target 3 echoes, 20% more each.
- Last Word fires 9.6 sec after an echo appears (:12542) only if it was not replaced first: with Mind Flay as the
  filler a fourth echo replaces the oldest at about 3 Mind Flays (~8-10 sec), so it often never fires.
- Not modelled (no such spell in the kit, or nothing for damage): Moonlit Congregation (Moonfire), Devouring Command
  (Shadow Bolt), Frostbound Sermon (Frostbolt), Feeding the Void (Drain Soul), Silent Witness (the Hero moving: a
  standing fight), Renewed Witness (a heal, in their Renew). Dissonance does nothing here (above).
"""

import data as D
from runes._batch_d_caster import core, power, rune

RUNE, NAME, ROLE, PROFILE = 30, 'Hollow Congregation', 'damage', 'healer'
SLOTS = [
    ['Following Shadows', 'Haunted Ground', 'Possession', 'Plague Sermon', 'Moonlit Congregation'],
    ['Unison', 'Dissonance', 'Accusation', 'Devouring Command', 'Frostbound Sermon'],
    ['Last Word', 'Procession', 'Silent Witness', 'Feeding the Void', 'Renewed Witness'],
]

# runes.cpp:1374-1395
HOLLOW_ECHO_S, BARRAGE_SPACING_S, MAX_HOLLOW_ECHOES, BARRAGE_BOLTS = 10.0, 0.4, 3, 3
HOLLOW_SHARE, BARRAGE_SHARE, UNISON_BARRAGE, SCREAM_SHARE = 0.4, 0.6, 1.2, 1.5
# ---- the light touch (rune-rework/30_HollowCongregation.md) ----
HOLLOW_SHARE = 0.45                                        # CHANGED (40% today)
CORRUPTION_SHARE, SPLIT_EVERY_BOLT = 0.5, False            # KEPT: the first bolt splits (runes.cpp:4934)
LAST_WORD_TICKS = 3.0
PATCH_S, PATCH_POWER = 4.0, 0.18                           # CHANGED (3 sec, 10% today)
DOT_STEP, MAX_DOTS = 0.05, 5
FOLLOWING, HAUNTED, POSSESSION, PLAGUE_SERMON, PROCESSION = 1.15, 1.2, 1.2, 1.2, 1.3
PATCH_TARGETS, SCREAM_TARGETS = 1000, 1000
QUIET_S = (BARRAGE_BOLTS * 400 + 300) / 1000.0             # runes.cpp:5036
FIRST_TRY_S, TRY_EVERY_S, LAST_WORD_AT_S = 0.2, 0.5, HOLLOW_ECHO_S - 0.4     # runes.cpp:12536-12542
ECHO_STAGGER_S = 0.15                                      # runes.cpp:5053, :5065 (150 ms an echo, unless Unison)
FLAY_POWER = 0.257                                         # runes.cpp:4830 (the Mind Flay tick's spell_bonus_data)
# Pack geometry (docstring).
PACK_SCREAM, PACK_PATCH = 2, 5                             # PATCH_TARGETS CHANGED: 5 (3 today)

MIND_FLAY, MIND_BLAST = D.rank_at(15407), D.rank_at(8092)
SWP, CORRUPTION = D.rank_at(589), D.rank_at(172)


def simulate(sim, picks):
    from engine import Sim
    if sim.target.count > 1:
        best = max((False, True), key=lambda split: _play(Sim(sim.p, sim.target, sim.duration), picks, split)
                   .result()['dps'])
        _play(sim, picks, best)
        sim.state['split'] = best
        return sim
    return _play(sim, picks, False)


def _play(sim, picks, split):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    pack = sim.target.count > 1
    st = sim.state
    st.update(echoes=[], serial=0, patch=0, dots={}, opener=True)
    land = sim.spell_land()

    flay_tick = power(sim, D.effect(MIND_FLAY, 2), D.coefficient(58381))     # 121 + 0.257 SP (58381's row)
    hollow_tick = D.effect(MIND_FLAY, 2) + FLAY_POWER * sim.p.spell_power      # FlayTick (:4822)

    # ---- the Hero's damage over time -----------------------------------------------------------------------
    def dot(name, spell_id):
        per_tick = power(sim, D.effect(spell_id, 0), D.coefficient(spell_id, 'dot'))
        period = D.amplitude(spell_id, 0) / 1000.0
        ticks = int(round(D.duration(spell_id) / period))
        st['dots'][name] = sim.t + period * ticks
        for i in range(1, ticks + 1):
            sim.at(period * i, lambda s: core(s, name, per_tick * land, 'shadow', kind='dot'))

    def dots_up():
        return min(MAX_DOTS, sum(1 for name, until in st['dots'].items()
                                 if until > sim.t + 1e-9 and '(other)' not in name))

    # ---- the echoes ------------------------------------------------------------------------------------------
    def alive(e):
        return e['alive'] and sim.t < e['born'] + HOLLOW_ECHO_S - 1e-9

    def live():
        return [e for e in st['echoes'] if alive(e)]

    def echo_tick_amount():
        tick = hollow_tick * HOLLOW_SHARE * (1.0 + DOT_STEP * dots_up())
        if pick(0, 'Following Shadows'):
            tick *= FOLLOWING
        if pick(0, 'Haunted Ground'):
            tick *= HAUNTED
        if pick(0, 'Possession'):
            tick *= POSSESSION
        return tick

    def try_channel(sim, e):
        if not alive(e):
            return
        sim.at(TRY_EVERY_S, try_channel, e)
        if sim.t < e['quiet'] - 1e-9 or sim.t < e['chan_until'] - 1e-9:
            return
        e['chan'] += 1
        e['chan_until'] = sim.t + 3.0 + 0.01
        chan, amount = e['chan'], echo_tick_amount()
        for i in (1, 2, 3):
            sim.at(float(i), lambda s, c=chan: alive(e) and e['chan'] == c
                   and rune(s, 'Hollow Flay', amount, 'shadow'))

    def last_word(sim, e):
        if alive(e) and pick(2, 'Last Word'):
            rune(sim, 'Last Word', hollow_tick * HOLLOW_SHARE * LAST_WORD_TICKS, 'shadow')

    def call_echo():
        echoes = live()
        if len(echoes) >= MAX_HOLLOW_ECHOES:
            echoes[0]['alive'] = False
        st['serial'] += 1
        e = {'id': st['serial'], 'born': sim.t, 'alive': True, 'quiet': 0.0, 'chan': 0, 'chan_until': 0.0}
        st['echoes'].append(e)
        sim.at(FIRST_TRY_S, try_channel, e)
        sim.at(LAST_WORD_AT_S, last_word, e)

    def patch_tick(sim, serial):
        if st['patch'] == serial:
            rune(sim, 'Hollow Patch', sim.p.spell_power * PATCH_POWER, 'shadow',
                 targets=PACK_PATCH if pack else 1, can_crit=False)

    def barrage_done(sim):
        if st['dots'].get('Shadow Word: Pain', 0) > sim.t:     # :4926: their SW:P target
            st['patch'] += 1
            serial = st['patch']
            for i in range(1, int(PATCH_S)):                  # ticks 1 sec apart, gone at PATCH_S
                sim.at(float(i), patch_tick, serial)

    def command():
        unison, accusation = pick(1, 'Unison'), pick(1, 'Accusation')
        bolt = hollow_tick * BARRAGE_SHARE * (UNISON_BARRAGE if unison else 1.0)
        corrupted = st['dots'].get('Corruption', 0) > sim.t
        other = st['dots'].get('Corruption (other)', 0) > sim.t
        for i, e in enumerate(live()):
            e['chan'] += 1                                      # interrupted
            e['chan_until'] = sim.t
            e['quiet'] = sim.t + QUIET_S
            offset = 0.0 if unison else ECHO_STAGGER_S * i
            if accusation:
                def scream(s, e=e):
                    if alive(e):
                        rune(s, 'Accusation', hollow_tick * BARRAGE_SHARE * SCREAM_SHARE, 'shadow',
                             targets=PACK_SCREAM if pack else 1)
                        barrage_done(s)
                sim.at(offset, scream)
                continue
            for b in range(BARRAGE_BOLTS):
                def fire(s, e=e, b=b):
                    if not alive(e):
                        return
                    amount = bolt * (PROCESSION if b == 0 and pick(2, 'Procession') else 1.0)
                    amount *= PLAGUE_SERMON if pick(0, 'Plague Sermon') and corrupted else 1.0
                    rune(s, 'Hollow Barrage', amount, 'shadow')
                    if other and (SPLIT_EVERY_BOLT or b == 0):
                        rune(s, 'Hollow Barrage (Corruption split)', amount * CORRUPTION_SHARE, 'shadow')
                    if b + 1 == BARRAGE_BOLTS:
                        barrage_done(s)
                sim.at(b * BARRAGE_SPACING_S + offset, fire)

    # ---- the Hero's spells -----------------------------------------------------------------------------------
    def mind_blast(sim):
        core(sim, 'Mind Blast', power(sim, D.effect(MIND_BLAST, 0), D.coefficient(MIND_BLAST)), 'shadow')
        if rune_on:
            command()

    def mind_flay():
        if rune_on:
            for _ in range(MAX_HOLLOW_ECHOES if st['opener'] else 1):   # the caster's opener: the first, 3
                call_echo()                                     # OnCast: as the channel begins
            st['opener'] = False
        sim.channel('Mind Flay', D.duration(MIND_FLAY), 3,
                    lambda s: core(s, 'Mind Flay', flay_tick, 'shadow'))

    def rotation(sim):
        if rune_on and st['opener']:                    # the caster's opener: Mind Flay first, 3 echoes
            return mind_flay
        if st['dots'].get('Shadow Word: Pain', 0) <= sim.t + 1e-9:
            return lambda: sim.use('Shadow Word: Pain', lambda s: dot('Shadow Word: Pain', SWP))
        if st['dots'].get('Corruption', 0) <= sim.t + 1e-9:
            return lambda: sim.use('Corruption', lambda s: dot('Corruption', CORRUPTION))
        if split and st['dots'].get('Corruption (other)', 0) <= sim.t + 1e-9:
            return lambda: sim.use('Corruption', lambda s: dot('Corruption (other)', CORRUPTION))
        if sim.ready('Mind Blast'):
            return lambda: sim.use('Mind Blast', mind_blast, cast=D.cast_time(MIND_BLAST),
                                   cooldown=D.cooldown(MIND_BLAST))
        return mind_flay

    sim.run(rotation)
    return sim
