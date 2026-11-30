"""Rune of Guiding Light (38), healer, after the rework (.agents/plans/rune-rework/38_GuidingLight.md): a tank
healer's. Code: src/runes.cpp StarPulse, StarSteps, GrownPulse, StarShelter, MoveStar, StarArrive, PlaceStar,
RedirectStar, GuidingHeal, StarFarewell, StarPulseNow, StarTick; constants after the GuidingModifier enum.
Guardian Star is the core now: each pulse on the same bearer heals GROWTH more than the last, up to GROWTH_MOST, and a
new star placed on the same ally keeps what it had grown. Only Greater Heal moves the star (a tank swap: not in the
model, the star stays on the tank). Slot 2 is about the bearer (Rising Star, Quickened Light, Seeking Light, Chain
Guidance, Holy Passage), Sheltering Light and Moonlit Star are changed, and the farewells are a share of the grown
pulse. Rune power still triples the tooltip's shares here (the repository's convention for this rune). Heals name
their ally for the effective-healing cap (engine.py, TITAN_SIM_EFFECTIVE=1).

Before the rework (the model it grew from; its approximations hold where the above does not change them):

Rune of Guiding Light (38), healer: src/runes.cpp PrayerHeal, StarPulse, PlaceStar, MoveStar, StarArrive,
RedirectStar, GuidingHeal, StarFarewell, StarTick (runes.cpp:8677-8967), spell_titan_rune_prayer_of_mending /
_guiding_heal (runes.cpp:13325-13366), the extended hit's GuidingHeal call (runes.cpp:13519-13524); constants at
runes.cpp:1651-1681. The shares are the tooltip's; rune power triples the star's heals (rune_power.h HEALING: 91282,
91283, 91286, 91287, 91710) and shields (SHIELDS: 91285, 91288, 91711).

The Hero heals a 5-ally group (0 the tank, their Earth Shield bearer; 1-4 the others). Prayer of Mending places the
Guiding Star in its prayer's place (its own heal and jumps never happen): 12 sec on the ally, a pulse every 2 sec of
half a Prayer of Mending heal (PrayerHeal: the rank's base and healing power, the Hero's healing done in it). Flash
Heal or Greater Heal on another ally moves it there (at most every 3 sec, 0.5 sec on the way), where it arrives with
two pulses' heal and its pulse timer starts again.

Rotation, both: Holy Shock, Riptide on cooldown, Earth Shield on the tank, Renew on three allies (one every 5 sec),
Chain Heal (the best filler) on the tank. Without the rune Prayer of Mending on cooldown (5 jumps, each its heal).
With it Prayer of Mending on the tank once the star is gone (the slot-3 farewells need its natural end: a new prayer
replaces it without one), and the filler moves the star whenever it may (it lands 3 sec after the last move):
Flash Heal (Greater Heal with Guardian Star), else Chain Heal; with Chain Guidance, Chain Heal on another ally moves
it; with Holy Passage, Holy Shock does. Riptide goes on the star's bearer.

Approximations:
- Moves go to the others in turn (1, 2, 3, 4, 0, ...); every ally is injured and in reach (Shared Light's and
  Earthen Star's other ally, Seeking Light's lowest: always one).
- Gentle Passage: one injured ally on the star's way (PASSAGE_ON_PATH).
- The prayer's jumps without the rune: all 5 within its 10 sec.
- Moonlit Star: this Hero has no Rejuvenation; the option does nothing.
- Earth Shield's heal: once every 3 sec on the tank, 6 charges. Absorbs count whole; raw healing.
- The star's heals over time (the Renew trail, Afterglow) are pulses (the healing done in them); the core applies
  the healing-done multiplier again on each tick (SpellAuraEffects.cpp:6636), so the code takes it out of their
  tick (TickBeforeHealingDone): paid once. Before the fix (TITAN_SIM_ONCE=0) it was paid twice.
- Prayer of Mending's star arrives where it is placed (PlaceStar calls StarArrive): its arrival heal (Sheltering
  Light's absorb), and on the Earth Shield bearer the other ally's. Before the fix (TITAN_SIM_PLACE_ARRIVES=0) only
  a moved star arrived.
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 38, 'Guiding Light', 'heal', 'healer'
SLOTS = [
    ['Steady Light', 'Shared Light', 'Sheltering Light', 'Earthen Star', 'Moonlit Star'],
    ['Rising Star', 'Quickened Light', 'Seeking Light', 'Chain Guidance', 'Holy Passage'],
    ['Final Benediction', 'Afterglow', 'Parting Grace', 'Tidal Farewell', 'Renewed Farewell'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp:1658-1681, then the rework's (GL_* to tune)
STAR_S, PULSE_S, MOVE_S, TRAVEL_S, AFTERGLOW_S = 12.0, 2.0, 3.0, 0.5, 8.0
PULSE_SHARE, ARRIVAL_SHARE = _e('GL_PULSE', '0.25'), 2.0
GROWTH, GROWTH_MOST = _e('GL_GROWTH', '0.1'), _e('GL_MOST', '0.3')     # Guardian Star in the core
STEADY_LIGHT, SHARED_SHARE = _e('GL_STEADY', '1.3'), _e('GL_SHARED', '0.5')
SHELTER_SHARE = _e('GL_SHELTER', '0.5')               # Sheltering Light: a grown pulse's shield (of the pulse)
RISING_MOST = _e('GL_RISING', '0.6')                  # Rising Star: the growth's ceiling
QUICKENED_EVERY = 4.0                                 # Quickened Light: Flash Heal on the bearer pulses at once
CHAIN_GUIDANCE_SHARE = _e('GL_CHAIN', '0.75')          # Chain Guidance: each ally its Chain Heal jumps to, of a pulse
HOLY_PASSAGE_SHARE = _e('GL_HOLY', '0.9')             # Holy Passage: Holy Shock on the bearer pulses at once
SEEKING_EVERY = 3
BENEDICTION_SHARE, AFTERGLOW_SHARE, GRACE_SHARE = _e('GL_BEN', '2.5'), _e('GL_AFTER', '3.25'), _e('GL_GRACE', '2.5')
RENEWED_EXTEND_S, RENEWED_MOST_S = 4.0, 6.0
GUIDING_WARD_SHARE, EARTH_ARRIVAL_SHARE = 0.75, 0.75
RENEW_PULSE = _e('GL_RENEW', '1.15')                  # the rework's Renew line: a pulse on your Renew target
EARTHEN_SHARE, TIDAL_FAREWELL_SHARE, RENEWED_FAREWELL_SHARE = 0.625, _e('GL_TIDAL', '2.5'), _e('GL_RENEWED', '2.0')
MOONLIT_PULSE, MOONLIT_EXTEND_S, MOONLIT_MOST_S = _e('GL_MOON', '1.35'), 1.0, 4.0

ALLIES, TANK = 5, 0
ES_EVERY, RENEW_EVERY = 3.0, 5.0

POM, POM_HEAL = D.rank_at(33076), 33110
HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(20473), D.rank_at(25914)
RIPTIDE, EARTH_SHIELD, RENEW = D.rank_at(61295), D.rank_at(974), D.rank_at(139)
CHAIN_HEAL, FLASH_HEAL, GREATER_HEAL = D.rank_at(1064), D.rank_at(2061), D.rank_at(2060)
REJUVENATION = D.rank_at(774)
ES_CHARGES = D.row(EARTH_SHIELD)[36] or 6
POM_CHARGES = D.row(D.rank_at(41635))[36] or 5
CHAIN_JUMP = D._float(D.row(CHAIN_HEAL)[D.E['DamageMultiplier']])
CHAIN_TARGETS = D.row(CHAIN_HEAL)[D.E['ChainTarget']] or 3


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def direct(sim, spell_id):
    return D.effect(spell_id, 0) + coef(spell_id) * sim.p.healing_power


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    hp = sim.p.healing_power
    prayer = (D.effect(POM, 0) + coef(POM_HEAL) * hp) * sim.p.healing_done        # PrayerHeal (runes.cpp:8677)
    pulse = prayer * PULSE_SHARE * (STEADY_LIGHT if pick(0, 'Steady Light') else 1.0)
    most = RISING_MOST if pick(1, 'Rising Star') else GROWTH_MOST
    st = sim.state
    st.update(bearer=None, until=-1.0, growth=0.0, pulses=0, gen=0, es_charges=0, renew_turn=0,
              renew={a: [-1.0, 0.0] for a in range(ALLIES)}, riptide=[-1.0] * ALLIES, renew_tick=0.0,
              rejuv=[-1.0, 0.0], quick_at=-99.0, placed=0)

    def star_heal(source, amount, n=1, ally=None):
        sim.heal(source, amount, targets=n, rune=True, modifiers=False, ally=ally)

    def has_es(a):
        return a == TANK and st['es_charges'] > 0

    def grown():
        """The bearer's pulse now (its growth in it; their Renew / Rejuvenation on them)."""
        heal = pulse * (1.0 + st['growth'])
        b = st['bearer']
        if b is not None and sim.t < st['renew'][b][0]:
            heal *= RENEW_PULSE
        if pick(0, 'Moonlit Star') and b == TANK and sim.t < st['rejuv'][0]:
            heal *= MOONLIT_PULSE
        return heal

    def schedule_pulse():
        gen = st['gen']
        sim.at(PULSE_S, lambda s: gen == st['gen'] and star_pulse())

    def pulse_now(scale=1.0):
        """One pulse on the bearer (StarTick's), growing the next."""
        b = st['bearer']
        heal = grown() * scale
        star_heal('Guiding Star', heal, ally=b)
        if pick(0, 'Sheltering Light') and st['growth'] >= most - 1e-9:
            sim.shield('Sheltering Light', heal * SHELTER_SHARE, rune=True)
        if pick(0, 'Earthen Star') and has_es(b):
            star_heal('Earthen Star', pulse * EARTHEN_SHARE)
        if pick(0, 'Shared Light'):
            star_heal('Shared Light', heal * SHARED_SHARE)
        if pick(0, 'Moonlit Star') and b == TANK and sim.t < st['rejuv'][0]:
            r = st['rejuv']
            more = min(MOONLIT_EXTEND_S, MOONLIT_MOST_S - r[1])
            if more > 0:
                r[0] += more
                r[1] += more
                sim.heal('Rejuvenation (Moonlit Star)', st['rejuv_tick'] * more / 3.0, can_crit=False, ally=b)
        st['pulses'] += 1
        if pick(1, 'Seeking Light') and st['pulses'] % SEEKING_EVERY == 0:
            star_heal('Seeking Light', heal)
        st['growth'] = min(most, st['growth'] + GROWTH)

    def star_pulse():
        if st['bearer'] is None or sim.t >= st['until'] - 1e-9:
            return
        pulse_now()
        schedule_pulse()

    def place(ally):
        st['gen'] += 1
        st['placed'] += 1
        if st.get('last_bearer') != ally:
            st['growth'] = 0.0                          # a new bearer: the growth starts over
        st.update(bearer=ally, last_bearer=ally, until=sim.t + STAR_S, pulses=0)
        arrive()
        placed = st['placed']
        sim.at(STAR_S, lambda s: farewell(placed))

    def farewell(placed):
        """StarFarewell (runes.cpp:8851), at the star's natural end; the rework: shares of the grown pulse."""
        if st['bearer'] is None or placed != st['placed']:
            return
        b = st['bearer']
        size = grown()
        if pick(2, 'Final Benediction'):
            star_heal('Final Benediction', size * BENEDICTION_SHARE, ally=b)
        if pick(2, 'Afterglow'):
            tick = size / sim.p.healing_done * AFTERGLOW_SHARE / AFTERGLOW_S
            for i in range(1, int(AFTERGLOW_S) + 1):
                sim.at(float(i), lambda s: s.heal('Afterglow', tick, rune=True, can_crit=False, ally=b))
        if pick(2, 'Parting Grace'):
            sim.shield('Parting Grace', size * GRACE_SHARE, rune=True)
        if pick(2, 'Tidal Farewell') and sim.t < st['riptide'][b]:
            star_heal('Tidal Farewell', size * TIDAL_FAREWELL_SHARE, ally=b)
        if pick(2, 'Renewed Farewell') and sim.t < st['renew'][b][0]:
            r = st['renew'][b]
            more = min(RENEWED_EXTEND_S, RENEWED_MOST_S - r[1])
            if more > 0:
                r[0] += more
                r[1] += more
                sim.heal('Renew (Renewed Farewell)', st['renew_tick'] * more / 3.0, can_crit=False, ally=b)
            star_heal('Renewed Farewell', size * RENEWED_FAREWELL_SHARE, ally=b)
        st['bearer'] = None

    def arrive():
        if pick(0, 'Sheltering Light') and st['growth'] >= most - 1e-9:
            sim.shield('Sheltering Light', grown() * ARRIVAL_SHARE * SHELTER_SHARE, rune=True)
        star_heal('Star Arrival', grown() * ARRIVAL_SHARE, ally=st['bearer'])
        if has_es(st['bearer']):
            star_heal('Star Arrival (Earth Shield)', pulse * EARTH_ARRIVAL_SHARE)
        schedule_pulse()

    def prayer_of_mending(sim):
        if rune:
            place(TANK)
            return
        sim.heal('Prayer of Mending', prayer, modifiers=False, ally=TANK)
        for i in range(1, POM_CHARGES):
            sim.at(1.5 * i, lambda s: s.heal('Prayer of Mending', prayer, modifiers=False))

    def on_bearer():
        return rune and st['bearer'] == TANK and sim.t < st['until'] - 1e-9

    def chain_heal(sim):
        primary = direct(sim, CHAIN_HEAL)
        sim.heal('Chain Heal', primary, ally=TANK)
        for n in range(1, CHAIN_TARGETS):
            sim.heal('Chain Heal', primary * CHAIN_JUMP ** n)
        if pick(1, 'Chain Guidance') and on_bearer():
            star_heal('Chain Guidance', grown() * CHAIN_GUIDANCE_SHARE, CHAIN_TARGETS - 1)

    def flash_heal(sim):
        sim.heal('Flash Heal', direct(sim, FLASH_HEAL), ally=TANK)
        if on_bearer():
            st['quick_at'] = sim.t
            pulse_now()                                 # Quickened Light: a pulse at once (the timer kept)

    def holy_shock(sim):
        sim.heal('Holy Shock', direct(sim, HOLY_SHOCK_HEAL), ally=TANK)
        if pick(1, 'Holy Passage') and on_bearer():
            pulse_now(HOLY_PASSAGE_SHARE)

    def riptide(sim):
        b = TANK
        sim.heal('Riptide', direct(sim, RIPTIDE), ally=b)
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * hp
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Riptide', tick, can_crit=False, ally=b))
        st['riptide'][b] = sim.t + D.duration(RIPTIDE)

    def es_tick(sim):
        if st['es_charges'] > 0:
            st['es_charges'] -= 1
            sim.heal('Earth Shield', D.effect(EARTH_SHIELD, 0) + coef(EARTH_SHIELD) * hp, ally=TANK)

    def earth_shield(sim):
        st['es_charges'] = ES_CHARGES

    def renew(sim):
        ally = [TANK, 1, 2][st['renew_turn'] % 3]
        st['renew_turn'] += 1
        tick = D.effect(RENEW, 0) + coef(RENEW, 'dot') * hp
        st['renew_tick'] = tick
        st['renew'][ally] = [sim.t + D.duration(RENEW), 0.0]
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: sim.t <= st['renew'][ally][0] + 1e-6 and s.heal('Renew', tick, can_crit=False,
                                                                                    ally=ally))

    def rejuvenation(sim):
        """Moonlit Star's Rejuvenation on the tank (the Hero learns it for the option); its ticks while it lasts."""
        tick = D.effect(REJUVENATION, 0) + coef(REJUVENATION, 'dot') * hp
        st['rejuv_tick'] = tick
        st['rejuv'] = [sim.t + D.duration(REJUVENATION), 0.0]
        st['rejuv_gen'] = st.get('rejuv_gen', 0) + 1
        gen = st['rejuv_gen']

        def tick_fn(s):
            if gen == st['rejuv_gen'] and s.t <= st['rejuv'][0] + 1e-6:
                s.heal('Rejuvenation', tick, can_crit=False, ally=TANK)
                s.at(3.0, tick_fn)
        sim.at(3.0, tick_fn)

    sim.every(ES_EVERY, es_tick)

    def rotation(sim):
        if sim.ready('Prayer of Mending') and (not rune or st['bearer'] is None):
            return lambda: sim.use('Prayer of Mending', prayer_of_mending, cooldown=D.cooldown(POM))
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if st['es_charges'] <= 0 and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', earth_shield, cooldown=ES_EVERY)
        if pick(0, 'Moonlit Star') and sim.t >= st['rejuv'][0] - 1.0:
            return lambda: sim.use('Rejuvenation', rejuvenation)
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if pick(1, 'Quickened Light') and on_bearer() and sim.t - st['quick_at'] >= QUICKENED_EVERY - 1e-9:
            return lambda: sim.use('Flash Heal', flash_heal, cast=D.cast_time(FLASH_HEAL))
        return lambda: sim.use('Chain Heal', chain_heal, cast=D.cast_time(CHAIN_HEAL))

    sim.run(rotation)
