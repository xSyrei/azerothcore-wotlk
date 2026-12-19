"""Rune of the Wandering Mist (26), healer, after the rework (.agents/plans/rune-rework/26_WanderingMist.md).
Code: src/runes.cpp MistHeal, MistOwnHeal, Wander (titan_runes_unit's heal hook), spell_titan_rune_soothing_mist /
_mist_technique; constants after the MistModifier enum. Every heal of the Hero's on their Soothing Mist target (its
ticks, the woven Vivify and Enveloping Mist ticks, any other) spills over: a Wandering Mist of WANDER_SHARE of it to
the most injured other ally. The own-kit pass: a Mist on the Hero's Enveloping Mist target 15% more (was Renew's);
Clinging Mist, Rippling Mist, Surging Thread, Deepening Channel and Enveloped Breath replace Renewing Mist, Tidal
Mist, Holy Thread, Chain of Jade and Renewing Breath. Vivacious Flow, Peaceful Focus, Flowing Currents, Gathering
Mists, Lingering Mist (Effortless Breathing's place), Jade Shelter and Earthen Cocoon are new or changed. The stored
shares are the tooltip's; rune power triples them. The most injured ally is the one the engine's deficits say (in
turn while none is hurt); heals name their ally for the effective-healing cap.

Before the rework (the model it grew from; its approximations hold where the above does not change them):

Rune of the Wandering Mist (26), healer: src/runes.cpp MistChannelTarget, SecondaryAlly, MistHeal, Wander, MistWatch,
MistTechnique (runes.cpp:3944-4058), spell_titan_rune_soothing_mist / _mist_technique (runes.cpp:12135-12273),
Peaceful Focus (runes.cpp:13012-13018), the extended hit's MistTechnique call (runes.cpp:13483-13485); constants at
runes.cpp:1001-1026; the Monk's spells in src/monk.cpp. Rune power triples its heals (rune_power.h HEALING: 90811,
90812, 90813, 93140, 93141) and shields (SHIELDS: 90814, 93142).

The rune's scripts were bound to the Monk spells' first ranks only, so past level 10 it did nothing (a level 60
Hero knows Soothing Mist rank 6); fixed: they bind every rank (titan_runes.sql) and compare first ranks (runes.cpp).
TITAN_SIM_MIST_FIXED=0 models the old code (every pick = the baseline).

The Hero heals a 5-ally group (0 the tank, 1-4 the others). Both: Renewing Mist (9 sec), Riptide and Holy Shock on
cooldown, Renew on three others (one every 5 sec); Enveloping Mist kept on the tank (its 30% on the Hero's heals there,
monk.cpp:642), Vivify the rest (on the tank: its splash, half of it, on every Renewing Mist wearer, monk.cpp:145).
With the rune (as meant): Soothing Mist channelled on the tank; while it lasts, Enveloping Mist and Vivify on it are
instant (the weave: a global cooldown each, the channel kept) and each tick sends a Wandering Mist, 25% of the tick,
to the most injured other ally. The upkeep's instants (they end the channel) wait for its end.

Approximations:
- "The most injured other ally" is the others in turn (1, 2, 3, 4); Gathering Mists: below half a quarter of the time.
- Renewing Mist (the Monk's) never jumps (no ally reaches full health); 2-3 wear it, by its duration.
- Enveloping Mist's 30% on the tank: every heal of the Hero's there (Vivify, Soothing Mist, Holy Shock, Riptide, the
  tank's Renew ticks, Enveloping's own ticks).
- Vivify's splash (90310, not ignoring caster modifiers) is half of what was cast with the healing-done multiplier
  taken out (monk.cpp Splash), since it takes it again as it lands: paid once (baseline too). Before the fix
  (TITAN_SIM_ONCE=0) it was paid twice.
- Flowing Currents (range), Effortless Breathing (mana) change nothing; Earthen Cocoon needs a Wandering Mist on the
  Earth Shield bearer, the tank: the channel's target, never its Wandering Mist's (and the Hero has no Earth Shield).
- Rolling Mist: the next channel starts at once on another ally when its 12 sec are ready (the upkeep waits); the
  weave's Enveloping Mist counted as on the channel target.
- The upkeep's instants after every second channel (UPKEEP_EVERY), the others run back to back.
- Enveloping Mist is only ever on the tank (the channel's target), so a Wandering Mist (on the others) never finds
  it: the 15% (Enveloped Breath's 60%) and Clinging Mist do nothing in this model.
- Deepening Channel: the tick at each fourth second of a channel (by the hasted tick spacing) spills twice as much.
- Raw healing, absorbs whole.
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 26, 'Wandering Mist', 'heal', 'healer'
SLOTS = [
    ['Flowing Currents', 'Drifting Mist', 'Gathering Mists', 'Clinging Mist', 'Rippling Mist'],
    ['Comforting Veil', 'Vivacious Flow', 'Peaceful Focus', 'Surging Thread', 'Deepening Channel'],
    ['Lingering Mist', 'Rolling Mist', 'Jade Shelter', 'Enveloped Breath', 'Earthen Cocoon'],
]
ONCE = os.environ.get('TITAN_SIM_ONCE', '1') == '1'          # the splash pays healing done once (monk.cpp)
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp:1011-1025, then the rework's (WM_* to tune)
WANDER_SHARE = _e('WM_SHARE', '0.6')        # of each heal on the mist target (a tick: its aura amount)
FLOWING_SHARE = _e('WM_FLOWING', '0.2')     # Flowing Currents: the mist jumps on to one more for this much of it
DRIFTING_SHARE = _e('WM_DRIFT', '0.6')      # Drifting Mist: two allies, this much each
GATHERING_MISTS = _e('WM_GATHER', '1.6')    # below half health
VEIL_SHARE, VIVACIOUS_MORE, PEACEFUL_PCT = 0.3, _e('WM_VIV', '1.15'), _e('WM_PEACE', '60')
JADE_SHELTER_SHARE = _e('WM_SHELTER', '0.15')     # of every Wandering Mist (no cooldown now)
LINGERING_SHARE, LINGERING_TICKS = _e('WM_LINGER', '0.15'), 4
COCOON_SHARE = _e('WM_COCOON', '0.6')       # Earthen Cocoon: below half health, a shield of this much of it
SOOTHING_MIST_TICKS, ROLLING_TICKS = 8, int(_e('WM_ROLL', '4'))
MIST_ENVELOPED, BREATH_ENVELOPED = 1.15, _e('WM_BREATH', '1.6')
SURGING_THREAD = _e('WM_THREAD', '2.0')     # Surging Thread: Vivify's Wandering Mist this much bigger
DEEPENING = _e('WM_DEEPEN', '2.0')          # Deepening Channel: every fourth second's Wandering Mist
RIPPLING_SHARE, RIPPLING_EVERY = _e('WM_RIPPLE', '1.5'), 5
ROLLING_SWITCH_S, SURGING_THREAD_EVERY, DEEPENING_EVERY = 1.0, 6.0, 4.0
ROLLING_EVERY = 12.0
ENVELOPING_PCT, SPLASH_PCT = 0.3, 0.5                  # monk.cpp:648, 152

ALLIES, TANK, OTHERS = 5, 0, [1, 2, 3, 4]
BELOW_HALF, RENEW_EVERY = 0.25, 5.0
UPKEEP_EVERY = 2

SOOTHING_MIST, VIVIFY, RENEWING_MIST, ENVELOPING_MIST = (D.rank_at(90300), D.rank_at(90301), D.rank_at(90302),
                                                         D.rank_at(90303))
RIPTIDE, HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(61295), D.rank_at(20473), D.rank_at(25914)
RENEW = D.rank_at(139)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    hp = sim.p.healing_power
    st = sim.state
    st.update(env_until=-1.0, rm=[], renew={a: [-1.0, 0.0] for a in range(ALLIES)}, riptide=[-1.0] * ALLIES,
              renew_turn=0, riptide_turn=0, turn=0, channel_until=-1.0, channel_gen=0, last_end=-99.0, at={},
              renew_tick=0.0, channels=0, ripples=0)

    def ready(key, every):
        return sim.t - st['at'].get(key, -99.0) >= every - 1e-9

    def stamp(key):
        st['at'][key] = sim.t

    def enveloped():
        return sim.t < st['env_until'] - 1e-9

    def on_tank(amount):
        return amount * (1.0 + ENVELOPING_PCT) if enveloped() else amount

    def channelling():
        return sim.t < st['channel_until'] - 1e-9

    def next_other(skip=None):
        """The most injured other ally (the engine's deficits), in turn while none is hurt."""
        sim._bleed()
        a = OTHERS[st['turn'] % 4]
        st['turn'] += 1
        pool = [x for x in OTHERS if x != skip]
        worst = max(pool, key=lambda x: sim.deficit[x])
        return worst if sim.deficit[worst] > 0 else (a if a != skip else pool[0])

    def enveloped_ally(a):
        return a == TANK and enveloped()                 # Enveloping Mist: on the tank only

    def mist_heal(ally, amount, source='Wandering Mist'):
        """MistHeal (runes.cpp:3965): 90811 (can't crit, no caster modifiers)."""
        sim.heal(source, amount, rune=True, modifiers=False, can_crit=False, ally=ally)
        if pick(0, 'Rippling Mist'):
            st['ripples'] += 1
            if st['ripples'] >= RIPPLING_EVERY:
                st['ripples'] = 0
                sim.heal('Rippling Mist', amount * RIPPLING_SHARE, rune=True, modifiers=False, can_crit=False,
                         ally=next_other(skip=ally))
        if pick(2, 'Jade Shelter'):
            sim.shield('Jade Shelter', amount * JADE_SHELTER_SHARE, rune=True)
        if pick(2, 'Lingering Mist'):
            tick = amount * LINGERING_SHARE / LINGERING_TICKS / sim.p.healing_done      # paid once
            for i in range(1, LINGERING_TICKS + 1):
                sim.at(float(i), lambda s: s.heal('Lingering Mist', tick, rune=True, can_crit=False, ally=ally))
        if pick(2, 'Earthen Cocoon'):
            sim.shield('Earthen Cocoon', amount * COCOON_SHARE * BELOW_HALF, rune=True)

    def spill(heal, vivify=False, deep=False):
        """The rework's Wander: a heal on the mist target (as it landed, before its crit) spills over."""
        if not (rune and channelling()) or heal <= 0:
            return
        if vivify and pick(1, 'Surging Thread') and ready('surging', SURGING_THREAD_EVERY):
            stamp('surging')
            heal *= SURGING_THREAD
        if deep and pick(1, 'Deepening Channel'):
            heal *= DEEPENING
        drifting = pick(0, 'Drifting Mist')
        first = None
        for _ in range(2 if drifting else 1):
            ally = next_other(skip=first)
            first = ally
            amount = heal * WANDER_SHARE * (DRIFTING_SHARE if drifting else 1.0)
            if enveloped_ally(ally):
                amount *= BREATH_ENVELOPED if pick(2, 'Enveloped Breath') else MIST_ENVELOPED
            if pick(0, 'Gathering Mists'):
                amount *= 1.0 + BELOW_HALF * (GATHERING_MISTS - 1.0)
            mist_heal(ally, amount)
            if pick(0, 'Flowing Currents'):
                mist_heal(next_other(skip=ally), amount * FLOWING_SHARE)

    def soothing_tick(sim, n, every):
        tick = D.effect(SOOTHING_MIST, 0) + coef(SOOTHING_MIST, 'dot') * hp
        heal = on_tank(tick)
        if pick(1, 'Peaceful Focus') and enveloped():
            heal *= 1.0 + PEACEFUL_PCT / 100.0
        sim.heal('Soothing Mist', heal, can_crit=False, ally=TANK)
        spill(heal, deep=int(n * every / DEEPENING_EVERY + 1e-9) > int((n - 1) * every / DEEPENING_EVERY + 1e-9))

    def soothing(sim):
        if pick(2, 'Rolling Mist') and sim.t - st['last_end'] <= ROLLING_SWITCH_S + 1e-9 \
                and ready('rolling', ROLLING_EVERY):
            stamp('rolling')
            tick = D.effect(SOOTHING_MIST, 0) + coef(SOOTHING_MIST, 'dot') * hp
            for i in range(1, 5):
                sim.at(float(i), lambda s: s.heal('Rolling Mist', tick * ROLLING_TICKS / 4, rune=True,
                                                   can_crit=False, ally=TANK))
        length = sim.hasted(D.duration(SOOTHING_MIST))
        st['channel_gen'] += 1
        gen = st['channel_gen']
        st['channel_until'] = sim.t + length
        for i in range(1, SOOTHING_MIST_TICKS + 1):
            sim.at(length * i / SOOTHING_MIST_TICKS,
                   lambda s, n=i: gen == st['channel_gen'] and soothing_tick(s, n, length / SOOTHING_MIST_TICKS))
        sim.at(length, lambda s: gen == st['channel_gen'] and end_channel())

    def end_channel():
        st['channel_until'] = -1.0
        st['last_end'] = sim.t
        st['channel_gen'] += 1

    def rm_count():
        st['rm'] = [u for u in st['rm'] if u > sim.t + 1e-9]
        return len(st['rm'])

    def vivify(sim):
        cast = (D.effect(VIVIFY, 0) + coef(VIVIFY) * hp) * sim.p.healing_done       # _castHeal
        if pick(1, 'Vivacious Flow') and channelling():
            cast *= VIVACIOUS_MORE
        landed = on_tank(cast)
        sim.heal('Vivify', landed, modifiers=False, ally=TANK)
        splash = cast * SPLASH_PCT / (sim.p.healing_done if ONCE else 1.0)              # 0.7 again on landing
        sim.heal('Vivify (splash)', splash, targets=rm_count())
        spill(landed, vivify=True)

    def enveloping(sim):
        st['env_until'] = sim.t + D.duration(ENVELOPING_MIST)
        tick = D.effect(ENVELOPING_MIST, 0) + coef(ENVELOPING_MIST, 'dot') * hp
        woven = channelling()

        def env_tick(s):
            heal = on_tank(tick)
            s.heal('Enveloping Mist', heal, can_crit=False, ally=TANK)
            if woven:
                spill(heal)
        for i in range(1, int(D.duration(ENVELOPING_MIST)) + 1):
            sim.at(float(i), env_tick)
        if pick(1, 'Comforting Veil') and channelling():
            veil = next_other()
            for i in range(1, 7):
                sim.at(float(i), lambda s: s.heal('Lesser Enveloping Mist', tick * VEIL_SHARE, rune=True,
                                                   can_crit=False, ally=veil))

    def renewing_mist(sim):
        tick = D.effect(RENEWING_MIST, 0) + coef(RENEWING_MIST, 'dot') * hp
        st['rm'].append(sim.t + D.duration(RENEWING_MIST))
        for i in range(1, int(D.duration(RENEWING_MIST) / 2) + 1):
            sim.at(2.0 * i, lambda s: s.heal('Renewing Mist', tick, can_crit=False))

    def renew(sim):
        ally = OTHERS[st['renew_turn'] % 3]
        st['renew_turn'] += 1
        tick = D.effect(RENEW, 0) + coef(RENEW, 'dot') * hp
        st['renew_tick'] = tick
        st['renew'][ally] = [sim.t + D.duration(RENEW), 0.0]
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Renew', tick, can_crit=False, ally=ally))

    def riptide(sim):
        ally = TANK
        heal = D.effect(RIPTIDE, 0) + coef(RIPTIDE) * hp
        sim.heal('Riptide', on_tank(heal) if ally == TANK else heal, ally=ally)
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * hp
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Riptide', on_tank(tick) if ally == TANK else tick, can_crit=False,
                                             ally=ally))
        st['riptide'][ally] = sim.t + D.duration(RIPTIDE)

    def holy_shock(sim):
        cast = (D.effect(HOLY_SHOCK_HEAL, 0) + coef(HOLY_SHOCK_HEAL) * hp) * sim.p.healing_done
        landed = on_tank(cast)
        sim.heal('Holy Shock', landed, modifiers=False, ally=TANK)
        spill(landed)                                   # cast outside the channel: spills nothing

    def rotation(sim):
        weaving = rune and channelling()
        if weaving:
            if not enveloped():
                return lambda: sim.use('Enveloping Mist', enveloping)
            return lambda: sim.use('Vivify', vivify)
        rolling = pick(2, 'Rolling Mist') and ready('rolling', ROLLING_EVERY) and sim.t - st['last_end'] <= 1.0
        if rune and (rolling or (UPKEEP_EVERY and st['channels'] % UPKEEP_EVERY)):
            st['channels'] += 1
            return lambda: sim.use('Soothing Mist', soothing)
        if sim.ready('Renewing Mist'):
            return lambda: sim.use('Renewing Mist', renewing_mist, cooldown=D.cooldown(RENEWING_MIST))
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if rune:
            st['channels'] += 1
            return lambda: sim.use('Soothing Mist', soothing)
        if not enveloped():
            return lambda: sim.use('Enveloping Mist', enveloping, cast=D.cast_time(ENVELOPING_MIST))
        return lambda: sim.use('Vivify', vivify, cast=D.cast_time(VIVIFY))

    sim.run(rotation)
