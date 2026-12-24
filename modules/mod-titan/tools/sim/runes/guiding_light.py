"""Rune of Guiding Light (38), healer, after the rework (.agents/plans/rune-rework/38_GuidingLight.md): a tank
healer's. Code: src/runes.cpp StarPulse, StarSteps, GrownPulse, StarShelter, MoveStar, StarArrive, PlaceStar,
RedirectStar, GuidingHeal, StarFarewell, StarPulseNow, StarTick; constants after the GuidingModifier enum.
Guardian Star is the core now: each pulse on the same bearer heals GROWTH more than the last, up to GROWTH_MOST, and a
new star placed on the same ally keeps what it had grown. Only Greater Heal moves the star (see the three choices
below for how the model moves it). The own-kit rework: Greater Heal on the bearer 15% more (the Renew and Earth
Shield lines gone). Rune power still triples the tooltip's shares here (the repository's convention for this rune).
Heals name their ally for the effective-healing cap (engine.py, TITAN_SIM_EFFECTIVE=1).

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

Three choices a slot (2026-12-24): group healing (Starburst Farewell, Shared Light, Seeking Light), single target
(Rising Star, Sheltering Light, Steady Light) and how it plays, all about moving the star (Steady Passage, Trail of
Light, Quickened Light). Desperate Light, Lingering Light, Final Benediction, Afterglow, Parting Grace and Greater
Farewell are cut. The star moves now (it never did, so the play slot scored nothing): every MOVE_EVERY sec, once it
may move, the filler is a Greater Heal on the most injured ally other than the bearer (by the engine's deficits:
the tank and the others in turn), which takes the star there (0.5 sec on the way; Guiding Ward on the new bearer;
Trail of Light's heals around the old one; the growth starting over but with Steady Passage). With Quickened Light
the star stays where Prayer of Mending put it and Greater Heal goes on the bearer once it may pulse (every 4 sec).
The arrival is a pulse (ARRIVAL_SHARE 1, runes.cpp's; it was 2 here).
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 38, 'Guiding Light', 'heal', 'healer'
# Three choices a slot (2026-12-24): 1 group healing, 2 single-target healing, 3 how the build plays (the star moving).
SLOTS = [
    ['Starburst Farewell', 'Shared Light', 'Seeking Light'],
    ['Rising Star', 'Sheltering Light', 'Steady Light'],
    ['Steady Passage', 'Trail of Light', 'Quickened Light'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp:1658-1681, then the rework's (GL_* to tune)
STAR_S, PULSE_S, MOVE_S, TRAVEL_S = 12.0, 2.0, 3.0, 0.5
PULSE_SHARE, ARRIVAL_SHARE = _e('GL_PULSE', '0.45'), 1.0
GROWTH, GROWTH_MOST = _e('GL_GROWTH', '0.1'), _e('GL_MOST', '0.3')     # Guardian Star in the core
MOVE_EVERY = _e('GL_MOVE_EVERY', '6.0')               # the star moved by Greater Heal this long after it came
GUIDING_WARD_SHARE = 0.75                             # a move's ward on the new bearer, of an ungrown pulse
BEARER_GREATER_HEAL = 1.15                            # the core: Greater Heal on the bearer
# Slot 1: group healing.
STARBURST_SHARE = _e('GL_STARBURST', '0.6')           # Starburst Farewell: of the grown pulse, each
STARBURST_FINDS = 4                                   # the others, all injured, near the bearer
SHARED_SHARE = _e('GL_SHARED', '0.55')
SEEKING_EVERY = int(_e('GL_SEEKING_EVERY', '2'))
SEEKING_SHARE = _e('GL_SEEKING', '1.2')               # Seeking Light: of the pulse
# Slot 2: single-target healing.
RISING_MOST = _e('GL_RISING', '0.9')                  # Rising Star: the growth's ceiling (steps of 10%)
SHELTER_SHARE = _e('GL_SHELTER', '0.35')              # Sheltering Light: a grown pulse's shield (of the pulse)
STEADY_LIGHT = _e('GL_STEADY', '1.25')
# Slot 3: how it plays.
PASSAGE_WARD = _e('GL_PASSAGE_WARD', '1.25')          # Steady Passage: the growth goes with the star, ward 25% more
TRAIL_SHARE, TRAIL_ALLIES = _e('GL_TRAIL', '0.35'), 3  # Trail of Light: of an ungrown pulse, around the old bearer
QUICKENED_EVERY = _e('GL_QUICK_EVERY', '4.0')         # Quickened Light: Greater Heal on the bearer pulses at once
QUICKENED_MOVES = os.environ.get('GL_QUICK_MOVES', '0') == '1'   # Quickened Light: the star stays
QUICKENED_HURT = _e('GL_QUICK_HURT', '1.0')           # Greater Heal on the bearer once they miss this many of it
QUICKENED_MORE = _e('GL_QUICK_MORE', '1.4')           # and heals this much more (instead of BEARER_GREATER_HEAL)

ALLIES, TANK = 5, 0
ES_EVERY, RENEW_EVERY = 3.0, 5.0

POM, POM_HEAL = D.rank_at(33076), 33110
HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(20473), D.rank_at(25914)
RIPTIDE, EARTH_SHIELD, RENEW = D.rank_at(61295), D.rank_at(974), D.rank_at(139)
CHAIN_HEAL, GREATER_HEAL = D.rank_at(1064), D.rank_at(2060)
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
    chosen = {SLOTS[s][picks[s]] for s in range(len(SLOTS))} if rune else set()
    pick = (lambda slot, name: name in chosen)      # by name: an option's slot moved with the layout
    hp = sim.p.healing_power
    prayer = (D.effect(POM, 0) + coef(POM_HEAL) * hp) * sim.p.healing_done        # PrayerHeal (runes.cpp:8677)
    pulse = prayer * PULSE_SHARE * (STEADY_LIGHT if pick(1, 'Steady Light') else 1.0)
    most = RISING_MOST if pick(1, 'Rising Star') else GROWTH_MOST
    quickened = pick(2, 'Quickened Light')
    st = sim.state
    st.update(bearer=None, until=-1.0, growth=0.0, pulses=0, gen=0, es_charges=0, renew_turn=0,
              renew={a: [-1.0, 0.0] for a in range(ALLIES)}, riptide=[-1.0] * ALLIES, renew_tick=0.0,
              quick_at=-99.0, placed=0, moved_at=-99.0, travelling=False)

    def star_heal(source, amount, n=1, ally=None):
        sim.heal(source, amount, targets=n, rune=True, modifiers=False, ally=ally)

    def grown():
        """The bearer's pulse now (its growth in it)."""
        return pulse * (1.0 + st['growth'])

    def schedule_pulse():
        gen = st['gen']
        sim.at(PULSE_S, lambda s: gen == st['gen'] and star_pulse())

    def pulse_now(scale=1.0):
        """One pulse on the bearer (StarTick's), growing the next."""
        b = st['bearer']
        heal = grown() * scale
        star_heal('Guiding Star', heal, ally=b)
        if pick(1, 'Sheltering Light') and st['growth'] >= most - 1e-9:
            sim.shield('Sheltering Light', heal * SHELTER_SHARE, rune=True)
        if pick(0, 'Shared Light'):
            star_heal('Shared Light', heal * SHARED_SHARE, ally=others(b)[:1])
        st['pulses'] += 1
        if pick(0, 'Seeking Light') and st['pulses'] % SEEKING_EVERY == 0:
            star_heal('Seeking Light', heal * SEEKING_SHARE)
        st['growth'] = min(most, st['growth'] + GROWTH)

    def others(b, count=ALLIES):
        """The allies other than b, most injured first (by the engine's deficits)."""
        sim._bleed()
        return sorted((a for a in range(ALLIES) if a != b), key=lambda a: -sim.deficit[a])[:count]

    def star_pulse():
        if st['bearer'] is None or st['travelling'] or sim.t >= st['until'] - 1e-9:
            return
        pulse_now()
        schedule_pulse()

    def place(ally):
        st['gen'] += 1
        st['placed'] += 1
        if st.get('last_bearer') != ally:
            st['growth'] = 0.0                          # a new bearer: the growth starts over
        st.update(bearer=ally, last_bearer=ally, until=sim.t + STAR_S, pulses=0, moved_at=sim.t, travelling=False)
        arrive()
        placed = st['placed']
        sim.at(STAR_S, lambda s: farewell(placed))

    def farewell(placed):
        """StarFarewell, at the star's natural end: Starburst Farewell, 60% of the grown pulse on the bearer and each
        injured ally within 10 yards."""
        if st['bearer'] is None or placed != st['placed']:
            return
        b = st['bearer']
        if pick(0, 'Starburst Farewell') and not st['travelling']:
            size = grown() * STARBURST_SHARE
            star_heal('Starburst Farewell', size, ally=b)
            for a in others(b, STARBURST_FINDS):
                star_heal('Starburst Farewell', size, ally=a)
        st['bearer'] = None

    def arrive():
        st['travelling'] = False
        if pick(1, 'Sheltering Light') and st['growth'] >= most - 1e-9:
            sim.shield('Sheltering Light', grown() * ARRIVAL_SHARE * SHELTER_SHARE, rune=True)
        star_heal('Star Arrival', grown() * ARRIVAL_SHARE, ally=st['bearer'])
        schedule_pulse()

    def move(to):
        """RedirectStar: Greater Heal on another ally takes the star there (0.5 sec on the way, its lifetime running
        on); a ward on them; Trail of Light around the old bearer; the growth over but with Steady Passage."""
        st['gen'] += 1                                  # the old bearer's pulse timer stops
        st.update(bearer=to, last_bearer=to, moved_at=sim.t, travelling=True)
        if not pick(2, 'Steady Passage'):
            st['growth'] = 0.0
        sim.shield('Guiding Ward', pulse * GUIDING_WARD_SHARE * (PASSAGE_WARD if pick(2, 'Steady Passage') else 1.0),
                   rune=True)
        if pick(2, 'Trail of Light'):
            sim._bleed()
            near = [a for a in others(to) if sim.deficit[a] > 0]   # around the old bearer: all in reach
            for a in near[:TRAIL_ALLIES]:
                star_heal('Trail of Light', pulse * TRAIL_SHARE, ally=a)
        sim.at(TRAVEL_S, lambda s, g=st['gen']: g == st['gen'] and st['bearer'] is not None and arrive())

    def prayer_of_mending(sim):
        if rune:
            place(TANK)
            return
        sim.heal('Prayer of Mending', prayer, modifiers=False, ally=TANK)
        for i in range(1, POM_CHARGES):
            sim.at(1.5 * i, lambda s: s.heal('Prayer of Mending', prayer, modifiers=False))

    def on_bearer(ally=TANK):
        return rune and st['bearer'] == ally and not st['travelling'] and sim.t < st['until'] - 1e-9

    def hurt(a):
        """Worth a Greater Heal: missing QUICKENED_HURT of one (by the engine's deficits)."""
        sim._bleed()
        return sim.deficit[a] >= QUICKENED_HURT * direct(sim, GREATER_HEAL) * sim.p.healing_done

    def can_move():
        return (rune and (QUICKENED_MOVES or not quickened) and st['bearer'] is not None and not st['travelling']
                and sim.t < st['until'] - 1e-9 and sim.t - st['moved_at'] >= max(MOVE_S, MOVE_EVERY) - 1e-9)

    def chain_heal(sim):
        primary = direct(sim, CHAIN_HEAL)
        sim.heal('Chain Heal', primary, ally=TANK)
        for n in range(1, CHAIN_TARGETS):
            sim.heal('Chain Heal', primary * CHAIN_JUMP ** n)

    def greater_heal(sim):
        """Greater Heal on the star's bearer: 15% more (Quickened Light: 40%)."""
        b = st['bearer'] if st['bearer'] is not None else TANK
        amount = direct(sim, GREATER_HEAL) * ((QUICKENED_MORE if quickened else BEARER_GREATER_HEAL)
                                              if on_bearer(b) else 1.0)
        sim.heal('Greater Heal', amount, ally=b)
        if quickened and on_bearer(b) and sim.t - st['quick_at'] >= QUICKENED_EVERY - 1e-9:
            st['quick_at'] = sim.t
            pulse_now()                                 # Quickened Light: a pulse at once (the timer kept)

    def moving_heal(sim):
        """Greater Heal on the most injured ally other than the bearer: the star goes there."""
        if not can_move():                              # it ran out while casting
            sim.heal('Greater Heal', direct(sim, GREATER_HEAL))
            return
        to = others(st['bearer'], 1)[0]
        sim.heal('Greater Heal', direct(sim, GREATER_HEAL), ally=to)
        move(to)

    def holy_shock(sim):
        sim.heal('Holy Shock', direct(sim, HOLY_SHOCK_HEAL), ally=TANK)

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
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if quickened and on_bearer(st['bearer']) and sim.t - st['quick_at'] >= QUICKENED_EVERY - 1e-9 \
                and hurt(st['bearer']):
            return lambda: sim.use('Greater Heal', greater_heal, cast=D.cast_time(GREATER_HEAL))
        if can_move():
            return lambda: sim.use('Greater Heal', moving_heal, cast=D.cast_time(GREATER_HEAL))
        return lambda: sim.use('Chain Heal', chain_heal, cast=D.cast_time(CHAIN_HEAL))

    sim.run(rotation)
