"""Rune of Guiding Light (38), healer: src/runes.cpp PrayerHeal, StarPulse, PlaceStar, MoveStar, StarArrive,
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
    ['Gentle Passage', 'Guardian Star', 'Seeking Light', 'Chain Guidance', 'Holy Passage'],
    ['Final Benediction', 'Afterglow', 'Parting Grace', 'Tidal Farewell', 'Renewed Farewell'],
]

# runes.cpp:1658-1681
STAR_S, PULSE_S, MOVE_S, TRAVEL_S, AFTERGLOW_S = 12.0, 2.0, 3.0, 0.5, 8.0
PULSE_SHARE, ARRIVAL_SHARE, STEADY_LIGHT, SHARED_SHARE = 0.5, 2.0, 1.5, 0.75
SHELTER_SHARE, PASSAGE_SHARE, GUARDIAN_STEP, BENEDICTION_SHARE = 2.0, 0.5, 0.1, 2.5
AFTERGLOW_SHARE, GRACE_SHARE, GUARDIAN_STEPS, SEEKING_EVERY = 3.25, 2.0, 3, 3
RENEWED_EXTEND_S, RENEWED_MOST_S = 4.0, 6.0
TRAIL_SHARE, GUIDING_WARD_SHARE, EARTH_ARRIVAL_SHARE = 0.375, 0.75, 0.75
EARTHEN_SHARE, TIDAL_FAREWELL_SHARE, RENEWED_FAREWELL_SHARE = 0.625, 1.5, 0.75
TRAIL_TICKS = 3                                        # 91710: 6 sec, every 2
ONCE = os.environ.get('TITAN_SIM_ONCE', '1') == '1'                     # healing done paid once on its HoTs
PLACE_ARRIVES = os.environ.get('TITAN_SIM_PLACE_ARRIVES', '1') == '1'   # a placed star arrives

ALLIES, TANK = 5, 0
PASSAGE_ON_PATH = 1
ES_EVERY, RENEW_EVERY = 3.0, 5.0

POM, POM_HEAL = D.rank_at(33076), 33110
HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(20473), D.rank_at(25914)
RIPTIDE, EARTH_SHIELD, RENEW = D.rank_at(61295), D.rank_at(974), D.rank_at(139)
CHAIN_HEAL, FLASH_HEAL, GREATER_HEAL = D.rank_at(1064), D.rank_at(2061), D.rank_at(2060)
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
    # A heal over time's tick from pulses: the healing done in them taken out (TickBeforeHealingDone), the core puts
    # it back on each tick.
    hot_pulse = pulse / sim.p.healing_done if ONCE else pulse
    st = sim.state
    st.update(bearer=None, until=-1.0, travelling=False, moved_at=-99.0, focus=0, pulses=0, gen=0, next_ally=1,
              es_charges=0, renew_turn=0, renew={a: [-1.0, 0.0] for a in range(ALLIES)},
              riptide=[-1.0] * ALLIES, renew_tick=0.0)

    def star_heal(source, amount, n=1):
        sim.heal(source, amount, targets=n, rune=True, modifiers=False)

    def has_es(a):
        return a == TANK and st['es_charges'] > 0

    def schedule_pulse():
        gen = st['gen']
        sim.at(PULSE_S, lambda s: gen == st['gen'] and star_pulse())

    def star_pulse():
        """StarTick's pulse (runes.cpp:8927)."""
        if st['bearer'] is None or sim.t >= st['until'] - 1e-9:
            return
        heal = pulse
        if pick(1, 'Guardian Star'):
            heal *= 1.0 + GUARDIAN_STEP * st['focus']
            st['focus'] = min(GUARDIAN_STEPS, st['focus'] + 1)
        star_heal('Guiding Star', heal)
        if pick(0, 'Earthen Star') and has_es(st['bearer']):
            star_heal('Earthen Star', pulse * EARTHEN_SHARE)
        if pick(0, 'Shared Light'):
            star_heal('Shared Light', heal * SHARED_SHARE)
        st['pulses'] += 1
        if pick(1, 'Seeking Light') and st['pulses'] % SEEKING_EVERY == 0:
            star_heal('Seeking Light', pulse)
        schedule_pulse()

    def place(ally):
        st['gen'] += 1
        st['placed'] = st.get('placed', 0) + 1
        st.update(bearer=ally, until=sim.t + STAR_S, travelling=False, focus=0, pulses=0, moved_at=-99.0)
        if PLACE_ARRIVES:
            arrive()                                    # PlaceStar -> StarArrive: its heal, the pulse timer anew
        else:
            schedule_pulse()
        placed = st['placed']
        sim.at(STAR_S, lambda s: farewell(placed))

    def farewell(placed):
        """StarFarewell (runes.cpp:8851), at the star's natural end (not replaced by a new prayer)."""
        if st['bearer'] is None or placed != st['placed']:
            return
        b = st['bearer']
        if pick(2, 'Final Benediction'):
            star_heal('Final Benediction', pulse * BENEDICTION_SHARE)
        if pick(2, 'Afterglow'):
            tick = hot_pulse * AFTERGLOW_SHARE / AFTERGLOW_S
            for i in range(1, int(AFTERGLOW_S) + 1):
                sim.at(float(i), lambda s: s.heal('Afterglow', tick, rune=True, can_crit=False))
        if pick(2, 'Parting Grace'):
            sim.shield('Parting Grace', pulse * GRACE_SHARE, rune=True)
        if pick(2, 'Tidal Farewell') and sim.t < st['riptide'][b]:
            star_heal('Tidal Farewell', pulse * TIDAL_FAREWELL_SHARE)
        if pick(2, 'Renewed Farewell') and sim.t < st['renew'][b][0]:
            r = st['renew'][b]
            more = min(RENEWED_EXTEND_S, RENEWED_MOST_S - r[1])
            if more > 0:
                r[0] += more
                r[1] += more
                sim.heal('Renew (Renewed Farewell)', st['renew_tick'] * more / 3.0, can_crit=False)
            star_heal('Renewed Farewell', pulse * RENEWED_FAREWELL_SHARE)
        st['bearer'] = None

    def can_move():
        return (rune and st['bearer'] is not None and not st['travelling']
                and sim.t - st['moved_at'] >= MOVE_S - 1e-9 and sim.t < st['until'] - 1e-9)

    def move(to, greater=False):
        """RedirectStar / MoveStar (runes.cpp:8826, 8745)."""
        if not can_move() or to == st['bearer']:
            return
        frm = st['bearer']
        if sim.t < st['renew'][frm][0]:
            for i in range(1, TRAIL_TICKS + 1):
                sim.at(2.0 * i, lambda s: s.heal('Guiding Trail', hot_pulse * TRAIL_SHARE, rune=True,
                                                  can_crit=False))
        if pick(1, 'Gentle Passage'):
            star_heal('Gentle Passage', pulse * PASSAGE_SHARE, PASSAGE_ON_PATH)
        st['gen'] += 1
        st.update(bearer=to, travelling=True, moved_at=sim.t, focus=0)
        if greater:
            sim.shield('Guiding Ward', pulse * GUIDING_WARD_SHARE, rune=True)
        gen = st['gen']
        sim.at(TRAVEL_S, lambda s: gen == st['gen'] and arrive())

    def arrive():
        st['travelling'] = False
        if sim.t >= st['until'] - 1e-9:
            return
        if pick(0, 'Sheltering Light'):
            sim.shield('Sheltering Light', pulse * SHELTER_SHARE, rune=True)
        else:
            star_heal('Star Arrival', pulse * ARRIVAL_SHARE)
        if has_es(st['bearer']):
            star_heal('Star Arrival (Earth Shield)', pulse * EARTH_ARRIVAL_SHARE)
        schedule_pulse()

    def next_ally():
        b = st['bearer'] if st['bearer'] is not None else TANK
        a = st['next_ally'] % ALLIES
        if a == b:
            a = (a + 1) % ALLIES
        st['next_ally'] = a + 1
        return a

    def prayer_of_mending(sim):
        if rune:
            place(TANK)
            return
        sim.heal('Prayer of Mending', prayer, modifiers=False)
        for i in range(1, POM_CHARGES):
            sim.at(1.5 * i, lambda s: s.heal('Prayer of Mending', prayer, modifiers=False))

    def chain_heal(target):
        def land(sim):
            primary = direct(sim, CHAIN_HEAL)
            for n in range(CHAIN_TARGETS):
                sim.heal('Chain Heal', primary * CHAIN_JUMP ** n)
            if pick(1, 'Chain Guidance') and target != st['bearer']:
                move(target)
        return land

    def single(spell, name, target, greater):
        def land(sim):
            sim.heal(name, direct(sim, spell))
            if not (pick(1, 'Guardian Star') and not greater):
                move(target, greater)
        return land

    def holy_shock(target):
        def land(sim):
            sim.heal('Holy Shock', direct(sim, HOLY_SHOCK_HEAL))
            if pick(1, 'Holy Passage') and target != st['bearer']:
                move(target)
        return land

    def riptide(sim):
        b = st['bearer'] if (rune and st['bearer'] is not None) else TANK
        sim.heal('Riptide', direct(sim, RIPTIDE))
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * hp
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Riptide', tick, can_crit=False))
        st['riptide'][b] = sim.t + D.duration(RIPTIDE)

    def es_tick(sim):
        if st['es_charges'] > 0:
            st['es_charges'] -= 1
            sim.heal('Earth Shield', D.effect(EARTH_SHIELD, 0) + coef(EARTH_SHIELD) * hp)

    def earth_shield(sim):
        st['es_charges'] = ES_CHARGES

    def renew(sim):
        ally = [TANK, 1, 2][st['renew_turn'] % 3]
        st['renew_turn'] += 1
        tick = D.effect(RENEW, 0) + coef(RENEW, 'dot') * hp
        st['renew_tick'] = tick
        st['renew'][ally] = [sim.t + D.duration(RENEW), 0.0]
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Renew', tick, can_crit=False))

    sim.every(ES_EVERY, es_tick)

    def lands_movable(cast):
        """The star may move when a heal cast now lands."""
        return (rune and st['bearer'] is not None and not st['travelling']
                and sim.t + cast - st['moved_at'] >= MOVE_S - 1e-9 and sim.t + cast < st['until'] - 1e-9)

    def rotation(sim):
        if sim.ready('Prayer of Mending') and (not rune or st['bearer'] is None):
            return lambda: sim.use('Prayer of Mending', prayer_of_mending, cooldown=D.cooldown(POM))
        if sim.ready('Holy Shock'):
            target = next_ally() if pick(1, 'Holy Passage') and lands_movable(0.0) else TANK
            return lambda: sim.use('Holy Shock', holy_shock(target), cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if st['es_charges'] <= 0 and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', earth_shield, cooldown=ES_EVERY)
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if pick(1, 'Chain Guidance'):
            target = next_ally() if lands_movable(sim.hasted(D.cast_time(CHAIN_HEAL))) else TANK
            return lambda: sim.use('Chain Heal', chain_heal(target), cast=D.cast_time(CHAIN_HEAL))
        greater_only = pick(1, 'Guardian Star')
        spell, name = (GREATER_HEAL, 'Greater Heal') if greater_only else (FLASH_HEAL, 'Flash Heal')
        if lands_movable(sim.hasted(D.cast_time(spell))):
            target = next_ally()
            return lambda: sim.use(name, single(spell, name, target, greater_only), cast=D.cast_time(spell))
        return lambda: sim.use('Chain Heal', chain_heal(TANK), cast=D.cast_time(CHAIN_HEAL))

    sim.run(rotation)
