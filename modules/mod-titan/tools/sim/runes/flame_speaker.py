"""Rune of the Flame Speaker (85), ranged spell damage, the Fire AoE rune (.agents/plans/phoenix-flame-speaker):
src/runes.cpp LayWord, Erupt, SpeakWords, SpeakerFlamestrike, InfernoSermon, EndSermon, WordBurn, PillarTick,
SpeakerTick; spell scripts spell_titan_rune_speaker_word and
spell_titan_rune_inferno_sermon. Constants at the SpeakerModifier enum.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Fireball (25306), Fire Blast (10199) on cooldown, Living Bomb (44457) kept on
its target, and in a pack Flamestrike (10216, 15% more for a Hero), Blast Wave (13021) and Dragon's Breath (33041)
on cooldown. With the rune, Dragon's Breath becomes the Inferno Sermon (1.5 min) and Flamestrike is cast on one
enemy too (its Words are the rune).

The rune:
- Flamestrike lays a Word of Flame (8 yards, 12 sec, 3 at once: a 4th takes the oldest's place): every second 4.5%
  of Fire spell power to every enemy in it (a rune strike that cannot crit).
- Blast Wave speaks them: every Word within 30 yards erupts (60% of spell power to every enemy in it) and grows 2
  yards (3 times at most).
- The Inferno Sermon: a cone (100% of spell power to every enemy in it), a Word under them; for 10 sec Flamestrike
  is instant and the Words burn twice as fast.

The rotation: Sermon on cooldown; Blast Wave on cooldown once a Word is down; Fire Blast on cooldown; Living Bomb
(the kit's, no part of the rune) on its target when it has none; Flamestrike while fewer Words than the most are
down or the oldest has under 3 sec left (in the Sermon: always, it is instant); Fireball the filler (Flamestrike as a filler would cost far more
mana than a Hero has). Without the rune, in a pack: Flamestrike kept
burning, Blast Wave and Dragon's Breath on cooldown.

Approximations: expected values. The pack: 5 enemies close together, every one in each Word, cone and eruption
(the Words' growth adds reach the sim does not need); a pillar finds 3.
Three choices (2026-12-24): Wide Words, Searing Ground, Chain Eruption, Searing Brand, Dragon Tongue, Ashen Litany
and Sermon of Ash cut; Measured Speech new (Blast Wave's cooldown 50% longer, eruptions 80% more).
"""

import data as D
from runes._batch_d_caster import core, flamestrike, periodic, power, rune

RUNE, NAME, ROLE, PROFILE = 85, 'Flame Speaker', 'damage', 'healer'
SLOTS = [                                       # three choices (2026-12-24): burst, sustained, how it plays
    ['Final Word', 'Molten Burst', 'Pillar of Flame'],
    ['Fourth Word', 'Last Words', 'Kindled Ground'],
    ['Echoing Speech', 'Long Sermon', 'Measured Speech'],
]

# ---- the core (runes.cpp, the Flame Speaker's tuning) --------------------------------------------------------------
WORD_S, WORDS_MOST, WORD_POWER, ERUPT_POWER = 12.0, 3, 0.045, 0.6
BOMBS_MOST, SERMON_S, SERMON_POWER, SERMON_COOLDOWN, SERMON_SPEED = 6, 10.0, 1.0, 90.0, 2.0
STEP_S = 0.25
# ---- the options --------------------------------------------------------------------------------------------------
LAST_WORDS_SHARE, FOURTH_WORDS_MOST, KINDLED_PER_SECOND, KINDLED_MOST = 0.4, 4, 0.2, 2.0
MOLTEN_MORE, ECHOING_CUT, PILLAR_S, PILLAR_POWER, PILLAR_FINDS = 1.5, 0.2, 3, 0.15, 3
LONG_SERMON_S = 18.0
MEASURED_MORE, MEASURED_LONGER = 1.8, 1.5       # Measured Speech: eruptions 80% more, Blast Wave's cooldown 50% longer

FIREBALL, FIRE_BLAST, FLAMESTRIKE = D.rank_at(133), D.rank_at(2136), D.rank_at(2120)
BLAST_WAVE, DRAGONS_BREATH, LIVING_BOMB = D.rank_at(11113), D.rank_at(31661), D.rank_at(44457)


def simulate(sim, picks):
    play(sim, picks)


def play(sim, picks):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    sp = sim.p.spell_power
    st = sim.state
    word_s = WORD_S
    most = FOURTH_WORDS_MOST if pick(1, 'Fourth Word') else WORDS_MOST
    erupt_more = (MOLTEN_MORE if pick(0, 'Molten Burst') else 1.0) \
        * (MEASURED_MORE if pick(2, 'Measured Speech') else 1.0)
    wave_cooldown = D.cooldown(BLAST_WAVE) * ((1.0 - ECHOING_CUT) if pick(2, 'Echoing Speech') else 1.0) \
        * (MEASURED_LONGER if pick(2, 'Measured Speech') else 1.0)
    sermon_s = LONG_SERMON_S if pick(2, 'Long Sermon') else SERMON_S
    st.update(words=[], sermon_until=0.0, bombs=[0.0] * n, fs=0.0)

    def sermon():
        return st['sermon_until'] > sim.t + 1e-9

    def words():
        st['words'] = [w for w in st['words'] if w['until'] > sim.t + 1e-9]
        return st['words']

    # ---- the Words -------------------------------------------------------------------------------------------------
    def lay_word():
        kind = words()
        if len(kind) >= most:
            if pick(1, 'Last Words'):
                erupt(kind[0], LAST_WORDS_SHARE)
            st['words'].remove(kind[0])
        st['words'].append({'laid': sim.t, 'until': sim.t + word_s, 'timer': 0.0})

    def burn(sim, word):
        more = 1.0
        if pick(1, 'Kindled Ground'):
            more += min(KINDLED_MOST, KINDLED_PER_SECOND * int(sim.t - word['laid'] + 1e-6))
        rune(sim, 'Word of Flame', sp * WORD_POWER * more, 'fire', targets=n, can_crit=False)

    def step(sim):
        speed = SERMON_SPEED if sermon() else 1.0
        for word in words():
            word['timer'] += STEP_S * speed
            while word['timer'] >= 1.0 - 1e-9:
                word['timer'] -= 1.0
                burn(sim, word)
        sim.at(STEP_S, step)

    def pillar(sim):
        for i in range(1, PILLAR_S + 1):
            sim.at(float(i), lambda s: rune(s, 'Pillar of Flame', sp * PILLAR_POWER, 'fire',
                                            targets=min(n, PILLAR_FINDS), can_crit=False))

    def erupt(word, share):
        hit = sp * ERUPT_POWER * share * erupt_more
        rune(sim, 'Eruption', hit, 'fire', targets=n)
        if pick(0, 'Pillar of Flame'):
            pillar(sim)

    def speak():
        for word in list(words()):
            erupt(word, 1.0)

    # ---- Living Bomb -------------------------------------------------------------------------------------------------
    def bombs_up():
        return sum(1 for until in st['bombs'] if until > sim.t + 1e-9)

    def plant(i):
        if st['bombs'][i] > sim.t + 1e-9 or bombs_up() >= BOMBS_MOST:
            return False
        ends = periodic(sim, 'Living Bomb', LIVING_BOMB, 0, 'fire')
        st['bombs'][i] = ends
        sim.at(ends - sim.t, explode, i)
        return True

    def explode(sim, i):
        blast = power(sim, D.effect(44461, 0), D.coefficient(44461))
        core(sim, 'Living Bomb (blast)', blast, 'fire', targets=n)

    # ---- the Sermon --------------------------------------------------------------------------------------------------
    def inferno_sermon(sim):
        hit = sp * SERMON_POWER
        rune(sim, 'Inferno Sermon', hit, 'fire', targets=n)
        lay_word()
        st['sermon_until'] = sim.t + sermon_s
        sim.at(sermon_s, end_sermon)

    def end_sermon(sim):
        if st['sermon_until'] > sim.t + 1e-6:
            return
        st['sermon_until'] = 0.0
        if pick(0, 'Final Word'):
            for _ in range(2):
                for word in words():
                    erupt(word, 1.0)

    # ---- the Hero's spells ---------------------------------------------------------------------------------------
    def fireball(sim):
        core(sim, 'Fireball', power(sim, D.effect(FIREBALL, 0), D.coefficient(FIREBALL)), 'fire')

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')

    def cast_flamestrike(sim):
        st['fs'] = flamestrike(sim, n)
        if rune_on:
            lay_word()

    def blast_wave(sim):
        core(sim, 'Blast Wave', power(sim, D.effect(BLAST_WAVE, 0), D.coefficient(BLAST_WAVE)), 'fire', targets=n)
        if rune_on:
            speak()

    def dragons_breath(sim):
        core(sim, "Dragon's Breath", power(sim, D.effect(DRAGONS_BREATH, 0), D.coefficient(DRAGONS_BREATH)),
             'fire', targets=n)

    def wants_word():
        up = words()
        return len(up) < most or up[0]['until'] - sim.t < 3.0

    def rotation(sim):
        if rune_on:
            if sim.ready('Inferno Sermon'):
                return lambda: sim.use('Inferno Sermon', inferno_sermon, cooldown=SERMON_COOLDOWN)
            if sim.ready('Blast Wave') and words():
                return lambda: sim.use('Blast Wave', blast_wave, cooldown=wave_cooldown)
            if sermon():
                return lambda: sim.use('Flamestrike', cast_flamestrike)
        elif pack:
            if sim.ready("Dragon's Breath"):
                return lambda: sim.use("Dragon's Breath", dragons_breath, cooldown=D.cooldown(DRAGONS_BREATH))
            if sim.ready('Blast Wave'):
                return lambda: sim.use('Blast Wave', blast_wave, cooldown=D.cooldown(BLAST_WAVE))
        if st['bombs'][0] <= sim.t + 1e-9 and bombs_up() < BOMBS_MOST:
            return lambda: sim.use('Living Bomb', lambda s: plant(0))
        if rune_on and wants_word():
            return lambda: sim.use('Flamestrike', cast_flamestrike, cast=D.cast_time(FLAMESTRIKE))
        if not rune_on and pack and st['fs'] <= sim.t + 1e-9:
            return lambda: sim.use('Flamestrike', cast_flamestrike, cast=D.cast_time(FLAMESTRIKE))
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        return lambda: sim.use('Fireball', fireball, cast=D.cast_time(FIREBALL))

    if rune_on:
        sim.at(STEP_S, step)
    sim.run(rotation)
