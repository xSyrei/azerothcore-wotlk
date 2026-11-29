"""Rune of the Wandering Mist (26), healer: src/runes.cpp MistChannelTarget, SecondaryAlly, MistHeal, Wander, MistWatch,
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
- Holy Thread / Chain of Jade: casting Holy Shock / Chain Heal into the channel (ending it) costs more than they give
  (BREAK_FOR_THREAD / BREAK_FOR_JADE): never done, the options do nothing.
- Raw healing, absorbs whole.
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 26, 'Wandering Mist', 'heal', 'healer'
SLOTS = [
    ['Flowing Currents', 'Drifting Mist', 'Gathering Mists', 'Renewing Mist', 'Tidal Mist'],
    ['Comforting Veil', 'Vivacious Flow', 'Peaceful Focus', 'Holy Thread', 'Chain of Jade'],
    ['Effortless Breathing', 'Rolling Mist', 'Jade Shelter', 'Renewing Breath', 'Earthen Cocoon'],
]
FIXED = os.environ.get('TITAN_SIM_MIST_FIXED', '1') == '1'   # the scripts bind every rank now (titan_runes.sql)
ONCE = os.environ.get('TITAN_SIM_ONCE', '1') == '1'          # the splash pays healing done once (monk.cpp)

# runes.cpp:1011-1025
WANDER_SHARE, DRIFTING_SHARE, VEIL_SHARE, VIVACIOUS_SHARE = 0.25, 0.15, 0.3, 0.3
JADE_SHELTER_SHARE, PEACEFUL_PCT, SOOTHING_MIST_TICKS, ROLLING_TICKS = 0.3, 15.0, 8, 2
MIST_RENEW, GATHERING_MISTS, TIDAL_MIST_SHARE, HOLY_THREAD_SHARE, CHAIN_OF_JADE_SHARE = 1.15, 1.25, 0.4, 0.25, 0.3
MIST_RENEW_S, MIST_RENEW_MOST_S, ROLLING_SWITCH_S = 2.0, 6.0, 1.0
RENEWING_MIST_EVERY, TIDAL_MIST_EVERY, HOLY_THREAD_EVERY, CHAIN_OF_JADE_EVERY = 6.0, 6.0, 8.0, 8.0
ROLLING_EVERY, JADE_SHELTER_EVERY, RENEWING_BREATH_TICK = 12.0, 8.0, 3
ENVELOPING_PCT, SPLASH_PCT = 0.3, 0.5                  # monk.cpp:648, 152

ALLIES, TANK, OTHERS = 5, 0, [1, 2, 3, 4]
BELOW_HALF, RENEW_EVERY = 0.25, 5.0
# The upkeep (its instants end the channel) after every second channel only: the best of every 1-4 channels (a pick
# that does nothing averaged 3117 hps with the upkeep after each, 3219 every second, 3192 every third).
UPKEEP_EVERY = 2
# Holy Thread / Chain of Jade need Holy Shock / Chain Heal begun during the channel (MistWatch, runes.cpp:3997),
# ending it: worth less than the channel they end (2912 / 2951 hps on average against 3135 for Peaceful Focus), so
# a good player never does it and the options never fire.
BREAK_FOR_THREAD = BREAK_FOR_JADE = False

SOOTHING_MIST, VIVIFY, RENEWING_MIST, ENVELOPING_MIST = (D.rank_at(90300), D.rank_at(90301), D.rank_at(90302),
                                                         D.rank_at(90303))
RIPTIDE, HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(61295), D.rank_at(20473), D.rank_at(25914)
RENEW, CHAIN_HEAL = D.rank_at(139), D.rank_at(1064)
CHAIN_JUMP = D._float(D.row(CHAIN_HEAL)[D.E['DamageMultiplier']])
CHAIN_TARGETS = D.row(CHAIN_HEAL)[D.E['ChainTarget']] or 3


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def simulate(sim, picks):
    rune = picks is not None and FIXED
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    hp = sim.p.healing_power
    st = sim.state
    st.update(env_until=-1.0, rm=[], renew={a: [-1.0, 0.0] for a in range(ALLIES)}, riptide=[-1.0] * ALLIES,
              renew_turn=0, riptide_turn=0, turn=0, channel_until=-1.0, channel_gen=0, last_end=-99.0, at={},
              renew_tick=0.0, channels=0)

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

    def next_other():
        a = OTHERS[st['turn'] % 4]
        st['turn'] += 1
        return a

    def extend_renew(a, more):
        r = st['renew'][a]
        if sim.t < r[0]:
            more = min(more, MIST_RENEW_MOST_S - r[1])
            if more > 0:
                r[0] += more
                r[1] += more
                sim.heal('Renew (extended)', st['renew_tick'] * more / 3.0, can_crit=False)

    def mist_heal(ally, amount):
        """MistHeal (runes.cpp:3938): 90811 (can't crit, no caster modifiers)."""
        sim.heal('Wandering Mist', amount, rune=True, modifiers=False, can_crit=False)
        if pick(0, 'Renewing Mist') and ready('renewing', RENEWING_MIST_EVERY) and sim.t < st['renew'][ally][0]:
            stamp('renewing')
            extend_renew(ally, MIST_RENEW_S)
        if pick(0, 'Tidal Mist') and sim.t < st['riptide'][ally] and ready('tidal', TIDAL_MIST_EVERY):
            stamp('tidal')
            sim.heal('Tidal Mist', amount * TIDAL_MIST_SHARE, rune=True, modifiers=False)
        if pick(2, 'Jade Shelter') and ready('shelter', JADE_SHELTER_EVERY):
            stamp('shelter')
            sim.shield('Jade Shelter', amount * JADE_SHELTER_SHARE, rune=True)

    def wander(tick):
        """Wander (runes.cpp:3980): the tick's aura amount (no healing done in it)."""
        drifting = pick(0, 'Drifting Mist')
        for _ in range(2 if drifting else 1):
            ally = next_other()
            amount = tick * (DRIFTING_SHARE if drifting else WANDER_SHARE)
            if sim.t < st['renew'][ally][0]:
                amount *= MIST_RENEW
            if pick(0, 'Gathering Mists'):
                amount *= 1.0 + BELOW_HALF * (GATHERING_MISTS - 1.0)
            mist_heal(ally, amount)

    def soothing_tick(sim, n):
        tick = D.effect(SOOTHING_MIST, 0) + coef(SOOTHING_MIST, 'dot') * hp
        heal = on_tank(tick)
        if pick(1, 'Peaceful Focus') and enveloped():
            heal *= 1.0 + PEACEFUL_PCT / 100.0
        sim.heal('Soothing Mist', heal, can_crit=False)
        if pick(2, 'Renewing Breath') and n == RENEWING_BREATH_TICK:
            extend_renew(TANK, MIST_RENEW_S)
        wander(tick)

    def soothing(sim):
        if pick(2, 'Rolling Mist') and sim.t - st['last_end'] <= ROLLING_SWITCH_S + 1e-9 \
                and ready('rolling', ROLLING_EVERY):
            stamp('rolling')
            tick = D.effect(SOOTHING_MIST, 0) + coef(SOOTHING_MIST, 'dot') * hp
            for i in range(1, 5):
                sim.at(float(i), lambda s: s.heal('Rolling Mist', tick * ROLLING_TICKS / 4, rune=True,
                                                   can_crit=False))
        length = sim.hasted(D.duration(SOOTHING_MIST))
        st['channel_gen'] += 1
        gen = st['channel_gen']
        st['channel_until'] = sim.t + length
        for i in range(1, SOOTHING_MIST_TICKS + 1):
            sim.at(length * i / SOOTHING_MIST_TICKS,
                   lambda s, n=i: gen == st['channel_gen'] and soothing_tick(s, n))
        sim.at(length, lambda s: gen == st['channel_gen'] and end_channel())

    def end_channel():
        st['channel_until'] = -1.0
        st['last_end'] = sim.t
        st['channel_gen'] += 1

    def break_channel():
        if channelling():
            end_channel()

    def rm_count():
        st['rm'] = [u for u in st['rm'] if u > sim.t + 1e-9]
        return len(st['rm'])

    def vivify(sim):
        cast = (D.effect(VIVIFY, 0) + coef(VIVIFY) * hp) * sim.p.healing_done       # _castHeal
        sim.heal('Vivify', on_tank(cast), modifiers=False)
        splash = cast * SPLASH_PCT / (sim.p.healing_done if ONCE else 1.0)              # 0.7 again on landing
        sim.heal('Vivify (splash)', splash, targets=rm_count())
        if pick(1, 'Vivacious Flow') and channelling():
            sim.heal('Wandering Mist (Vivacious Flow)', cast * VIVACIOUS_SHARE, rune=True, modifiers=False,
                     can_crit=False)

    def enveloping(sim):
        st['env_until'] = sim.t + D.duration(ENVELOPING_MIST)
        tick = D.effect(ENVELOPING_MIST, 0) + coef(ENVELOPING_MIST, 'dot') * hp
        for i in range(1, int(D.duration(ENVELOPING_MIST)) + 1):
            sim.at(float(i), lambda s: s.heal('Enveloping Mist', on_tank(tick), can_crit=False))
        if pick(1, 'Comforting Veil') and channelling():
            for i in range(1, 7):
                sim.at(float(i), lambda s: s.heal('Lesser Enveloping Mist', tick * VEIL_SHARE, rune=True,
                                                   can_crit=False))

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
            sim.at(3.0 * i, lambda s: s.heal('Renew', tick, can_crit=False))

    def riptide(sim):
        ally = next_other() if pick(0, 'Tidal Mist') else TANK
        heal = D.effect(RIPTIDE, 0) + coef(RIPTIDE) * hp
        sim.heal('Riptide', on_tank(heal) if ally == TANK else heal)
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * hp
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Riptide', on_tank(tick) if ally == TANK else tick, can_crit=False))
        st['riptide'][ally] = sim.t + D.duration(RIPTIDE)

    def holy_shock(watched):
        def land(sim):
            cast = (D.effect(HOLY_SHOCK_HEAL, 0) + coef(HOLY_SHOCK_HEAL) * hp) * sim.p.healing_done
            sim.heal('Holy Shock', on_tank(cast), modifiers=False)
            if watched and pick(1, 'Holy Thread') and ready('thread', HOLY_THREAD_EVERY):
                stamp('thread')
                sim.heal('Holy Thread', cast * HOLY_THREAD_SHARE, rune=True, modifiers=False)
        return land

    def chain_heal(sim):
        primary = (D.effect(CHAIN_HEAL, 0) + coef(CHAIN_HEAL) * hp) * sim.p.healing_done
        for n in range(CHAIN_TARGETS):
            sim.heal('Chain Heal', on_tank(primary) if n == 0 else primary * CHAIN_JUMP ** n, modifiers=False)
        if pick(1, 'Chain of Jade') and ready('jade', CHAIN_OF_JADE_EVERY):
            stamp('jade')
            mist_heal(next_other(), primary * CHAIN_OF_JADE_SHARE)

    def rotation(sim):
        weaving = rune and channelling()
        if weaving:
            if BREAK_FOR_THREAD and pick(1, 'Holy Thread') and sim.ready('Holy Shock') \
                    and ready('thread', HOLY_THREAD_EVERY):
                break_channel()
                return lambda: sim.use('Holy Shock', holy_shock(True), cooldown=D.cooldown(HOLY_SHOCK))
            if BREAK_FOR_JADE and pick(1, 'Chain of Jade') and ready('jade', CHAIN_OF_JADE_EVERY):
                break_channel()
                return lambda: sim.use('Chain Heal', chain_heal, cast=D.cast_time(CHAIN_HEAL))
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
            return lambda: sim.use('Holy Shock', holy_shock(False), cooldown=D.cooldown(HOLY_SHOCK))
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
