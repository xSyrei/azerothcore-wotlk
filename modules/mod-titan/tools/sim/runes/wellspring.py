"""Rune of the Wellspring (25), healer, after the rework (.agents/plans/rune-rework/25_Wellspring.md). Code:
src/runes.cpp WellBearer, WellMost, PlaceWell, WellHeal, WellFill (titan_runes_unit's heal hook), WellTouch, WellTick,
ReleaseWell, spell_titan_rune_chain_heal; constants after the WellspringModifier enum. The Wellspring is a reservoir
on the Hero's Riptide target now (20 sec, renewed by each Riptide there, moved by a Riptide on another ally; not
Earth Shield's bearer: its charges are gone in seconds on a tank). Every heal of the Hero's on the bearer fills it
with WELL_FILL of what it healed (up to WELL_MOST of spell power), and Chain Heal on the bearer releases it: to the
most injured other allies, at most FLOW_EACH of spell power each, the rest kept. The own-kit pass: Bursting Spring
(Riptide on the bearer over half full), Undying Tide (Riptide's ticks fill it 3x), Brimming Current (a release from
75% full: one more ally), Ebb and Flow (a release leaving it under 10%: the next Chain Heal 50% faster) and Spillway
Shield (40% of the release's overhealing as an absorb) replace Riptide Spring, Renewing Spring, Guided Current, Jade
Current and Shielded Spring. Flowing Waters (its own 6 sec pulse), Lasting Spring and Overflow are new or changed. The
model's Riptide is always on the tank, so the bearer never moves; the kit's Earth Shield heals there fill it like any
heal (WS_EARTH_SHIELD=0: a Hero without it). The stored shares are the tooltip's; rune power triples them. Heals
name their ally for the effective-healing cap (engine.py, TITAN_SIM_EFFECTIVE=1).

Before the rework (the model it grew from; its approximations hold where the above does not change them):

Rune of the Wellspring (25), healer: src/runes.cpp WellTouch, WellShield, WellHeal, ReleaseWell
(runes.cpp:3805-3935), spell_titan_rune_chain_heal (runes.cpp:12070-12112), spell_titan_rune_earth_shield_heal
(runes.cpp:12115-12132); constants at runes.cpp:966-999. The stored shares are the tooltip's; rune power
(rune_power.h HEALING: 90792, 90794, 93191-93194; SHIELDS: 90793, 93195) triples them.

The Hero heals a 5-ally group (0 the tank, their Earth Shield bearer; 1-3 the others; 4 the Hero): Earth Shield kept
on the tank, Holy Shock and Riptide on cooldown on the tank, a shield every 6 sec and Renew on three allies (one every
5 sec), Chain Heal on the tank the rest of the time. With the rune Chain Heal heals the bearer 20% more, and each
Chain Heal after the first releases the Wellspring: 40% of what it healed the bearer, to the most injured other ally.

Approximations:
- "The most injured other ally" (the release, Flowing Waters, Bursting Spring) is the others in turn (1, 2, 3, 4); an
  injured one is always in reach (the ranges of Widening Waters / Long Reach change nothing).
- Deep Current: that ally is below half health a quarter of the time (BELOW_HALF).
- Earth Shield's heal: once every 3 sec on the tank (ES_EVERY), its 6 charges, recast when spent.
- Undertow's shares are of the release's own amount (the code's `effective` is the 1x heal before rune power, no
  overhealing in the model); Spillway Shield's overhealing: what the release gives beyond the ally's deficit.
- Absorbs count whole (never wasted); raw healing (no overhealing).
- Renewing Current's tick is a share of the release's heal (the Healer's 0.7 already in it) with the Hero's healing
  done taken out (TickBeforeHealingDone), since the core applies it again at each tick: paid once. Before the fix
  (TITAN_SIM_ONCE=0) it was paid twice.
- Tidal Surge: the release never lands on a Riptide wearer while Riptide stays on the tank (the bearer); moving it to
  the others in turn (TIDAL_ON_OTHERS) loses the 20% Riptide charge on nearly every release and is worse (3471 against
  3607 hps on average), so a good player keeps it on the tank and Tidal Surge does nothing.
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 25, 'Wellspring', 'heal', 'healer'
SLOTS = [
    ['Flowing Waters', 'Lasting Spring', 'Widening Waters', 'Bursting Spring', 'Undying Tide'],
    ['Deep Current', 'Split Tributary', 'Concentrated Current', 'Overflow', 'Brimming Current'],
    ['Tidal Shelter', 'Long Reach', 'Renewing Current', 'Ebb and Flow', 'Spillway Shield'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp:979-999, then the rework's (WS_* to tune). Tooltip shares; rune power triples the heals.
WELL_FILL = _e('WS_FILL', '0.6')          # of each heal on the bearer, into the Wellspring
WELL_MOST = _e('WS_MOST', '3.0')           # it holds up to this much of spell power (x3 when released)
BEARER_SHARE, WEARER_BONUS, WELL_RIPTIDE = 0.2, 1.2, 1.2
WELL_CHARGE_MS = 8.0
FLOWING_POWER, WIDENING_POWER = 0.2, 0.1
LASTING_MOST = _e('WS_LASTING', '1.3')     # Lasting Spring: it holds this much more
BURSTING_POWER, BURSTING_FULL, UNDYING_FILL = 0.25, 0.5, _e('WS_UNDYING', '3.0')
DEEP_CURRENT, DEEP_CURRENT_ABOVE = 1.4, 1.1
SPLIT_MORE, CONCENTRATED_CURRENT, BRIMMING_SHARE = _e('WS_SPLIT', '1.3'), 1.3, _e('WS_BRIMMING', '0.25')
BRIMMING_FULL, EBB_BELOW, EBB_FASTER, EBB_S = 0.75, 0.1, 0.5, 6.0
FLOW_ALLIES = 3
FLOW_EACH = _e('WS_EACH', '1.5')   # the rework: each ally the release reaches takes at most this much of spell power
FLOW_ALL = os.environ.get('WS_FLOW', '1') == '1'   # the rework's flow (0: all to one ally, as before)
OVERFLOW_SHARE = _e('WS_OVERFLOW', '0.7')  # Overflow: what it can't hold, at once to the most injured other ally
UNDERTOW_SHARE, LONG_REACH_MORE, SPILLWAY_SHARE = 0.25, _e('WS_LONG', '1.2'), _e('WS_SPILLWAY', '0.4')
UNDERTOW_TICKS, WIDENING_TICKS = 4, 6
FLOWING_EVERY, BURSTING_EVERY = 6.0, 8.0

ALLIES, TANK = 5, 0
OTHERS = [1, 2, 3, 4]
BELOW_HALF = 0.25
ES_EVERY = 3.0
SHIELD_EVERY, RENEW_EVERY = 6.0, 5.0
ONCE = os.environ.get('TITAN_SIM_ONCE', '1') == '1'                 # healing done paid once on Renewing Current
# The rune does not need Earth Shield (WS_EARTH_SHIELD=0: the Hero with the rune never casts it).
WITH_EARTH_SHIELD = os.environ.get('WS_EARTH_SHIELD', '1') == '1'

CHAIN_HEAL, EARTH_SHIELD, RIPTIDE = D.rank_at(1064), D.rank_at(974), D.rank_at(61295)
HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(20473), D.rank_at(25914)
RENEW, PWS = D.rank_at(139), D.rank_at(17)
ES_CHARGES = D.row(EARTH_SHIELD)[36] or 6      # ProcCharges
CHAIN_JUMP = D._float(D.row(CHAIN_HEAL)[D.E['DamageMultiplier']])      # 0.6 a jump
CHAIN_TARGETS = D.row(CHAIN_HEAL)[D.E['ChainTarget']] or 3


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def direct(sim, spell_id):
    """A core direct heal's amount before the healing-done multiplier and crit."""
    return D.effect(spell_id, 0) + coef(spell_id) * sim.p.healing_power


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    power = sim.p.healing_power          # WellPower: SpellBaseHealingBonusDone, no multiplier (runes.cpp:3793)
    st = sim.state
    most = power * WELL_MOST * (LASTING_MOST if pick(0, 'Lasting Spring') else 1.0)
    st.update(well=0.0, riptide_charge=-1.0, ebb_until=-1.0, flowing_at=-99.0, spring_at=-99.0, next_other=0,
              es_charges=0, renew_turn=0, shield_turn=0)

    def next_other():
        """The most injured other ally (the engine's deficits; in turn while none is hurt)."""
        sim._bleed()
        ally = OTHERS[st['next_other'] % len(OTHERS)]
        st['next_other'] += 1
        worst = max(OTHERS, key=lambda a: sim.deficit[a])
        return worst if sim.deficit[worst] > 0 else ally

    def fill(landed, share=1.0):
        """The rework: a heal of the Hero's landed on the bearer (landed: as it healed) fills the Wellspring."""
        if not rune:
            return
        more = landed * WELL_FILL * share
        room = most - st['well']
        st['well'] += min(more, room)
        if more > room and pick(1, 'Overflow'):
            well_heal(next_other(), (more - room) * OVERFLOW_SHARE, 'Overflow')

    def hot(source, tick, ticks, every, rune_spell=False, ally=None, bearer=False, share=1.0):
        for i in range(1, ticks + 1):
            def land(s):
                got = s.heal(source, tick, rune=rune_spell, can_crit=False, ally=ally)
                if bearer:
                    fill(got, share)
            sim.at(every * i, land)

    def well_heal(ally, amount, source='Wellspring'):
        """WellHeal (runes.cpp:3870): Deep Current, the heal (90792: can't crit), Undertow."""
        if pick(1, 'Deep Current'):
            amount *= BELOW_HALF * DEEP_CURRENT + (1 - BELOW_HALF) * DEEP_CURRENT_ABOVE
        sim._bleed()
        missing = sim.deficit[ally]
        sim.heal(source, amount, rune=True, modifiers=False, can_crit=False, ally=ally)
        if pick(0, 'Widening Waters'):
            hot('Widening Waters', power * WIDENING_POWER / WIDENING_TICKS, WIDENING_TICKS, 1.0, True, ally=ally)
        effective = amount
        if pick(2, 'Tidal Shelter'):
            sim.shield('Tidal Shelter', effective * UNDERTOW_SHARE, rune=True)
        if pick(2, 'Renewing Current'):
            tick = effective * UNDERTOW_SHARE / UNDERTOW_TICKS
            if ONCE:
                tick /= sim.p.healing_done        # TickBeforeHealingDone (WellHeal)
            hot('Renewing Current', tick, UNDERTOW_TICKS, 1.0, True, ally=ally)
        if pick(2, 'Spillway Shield') and amount * 3.0 > missing:     # rune power triples the heal
            sim.shield('Spillway Shield', (amount * 3.0 - missing) / 3.0 * SPILLWAY_SHARE, rune=True)

    def release():
        """ReleaseWell, the rework: the Wellspring's store, not a share of the Chain Heal."""
        amount = st['well']
        brimming = pick(1, 'Brimming Current') and amount >= most * BRIMMING_FULL
        st['well'] = 0.0
        if amount <= 0:
            return
        if pick(2, 'Long Reach'):
            amount *= LONG_REACH_MORE
        if st['riptide_charge'] > 0 and sim.t < st['riptide_charge']:
            amount *= WELL_RIPTIDE
        st['riptide_charge'] = -1.0
        split = pick(1, 'Split Tributary')
        if split:
            amount *= SPLIT_MORE
        each = power * FLOW_EACH
        # The rework: it flows to the most injured other ally, at most FLOW_EACH of spell power each, the rest on to
        # the next most injured (up to FLOW_ALLIES); what is left goes back into the Wellspring.
        sim._bleed()
        left = amount
        order = sorted(OTHERS, key=lambda a: -sim.deficit[a])
        if not FLOW_ALL:                                   # before: all of it to one (Split: two halves)
            order = order[:2] if split else order[:1]
        for i, ally in enumerate(order[:FLOW_ALLIES]):
            if left <= 1e-6:
                break
            give = min(left, each) if FLOW_ALL else left / (len(order) - i)
            if split and FLOW_ALL:
                give = min(give, amount / 2.0)                 # Split Tributary: at most half on one
            if give > 1e-6:
                more = CONCENTRATED_CURRENT if pick(1, 'Concentrated Current') and i == 0 else 1.0
                well_heal(ally, give * more)
                left -= give
        if FLOW_ALL and left > 1e-6:
            st['well'] = min(most, st['well'] + left)
        if brimming:
            well_heal(next_other(), amount * BRIMMING_SHARE)
        if pick(2, 'Ebb and Flow') and st['well'] < most * EBB_BELOW:
            st['ebb_until'] = sim.t + EBB_S

    def chain_heal(sim):
        primary = direct(sim, CHAIN_HEAL) * sim.p.healing_done        # GetHitHeal (before crit)
        if rune:
            primary *= WEARER_BONUS                                     # runes.cpp:12096
        landed = sim.heal('Chain Heal', primary, modifiers=False, ally=TANK)
        jump = primary / (WEARER_BONUS if rune else 1.0)
        for n in range(1, CHAIN_TARGETS):
            sim.heal('Chain Heal', jump * CHAIN_JUMP ** n, modifiers=False)
        if rune:
            release()
            fill(landed)                       # its own heal fills the next one

    def es_tick(sim):
        if st['es_charges'] <= 0:
            return
        st['es_charges'] -= 1
        landed = sim.heal('Earth Shield', D.effect(EARTH_SHIELD, 0) + coef(EARTH_SHIELD) * power, ally=TANK)
        fill(landed)                          # a heal of the Hero's on the bearer like any other

    def flowing(sim):
        """Flowing Waters: every 6 sec the Wellspring heals the most injured ally within 8 yards of its bearer."""
        sim.heal('Flowing Waters', power * FLOWING_POWER, rune=True, modifiers=False, ally=next_other())

    def earth_shield(sim):
        st['es_charges'] = ES_CHARGES

    def riptide(sim):
        landed = sim.heal('Riptide', direct(sim, RIPTIDE), ally=TANK)
        fill(landed)
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * power
        hot('Riptide', tick, 5, 3.0, ally=TANK, bearer=True,
            share=UNDYING_FILL if pick(0, 'Undying Tide') else 1.0)
        if rune:                                                      # WellTouch
            st['riptide_charge'] = sim.t + WELL_CHARGE_MS
            if (pick(0, 'Bursting Spring') and st['well'] > most * BURSTING_FULL
                    and sim.t - st['spring_at'] >= BURSTING_EVERY - 1e-9):
                st['spring_at'] = sim.t
                sim.heal('Bursting Spring', power * BURSTING_POWER, rune=True, modifiers=False)

    def holy_shock(sim):
        landed = sim.heal('Holy Shock', direct(sim, HOLY_SHOCK_HEAL), ally=TANK)
        fill(landed)

    def renew(sim):
        ally = [TANK, 1, 2][st['renew_turn'] % 3]
        st['renew_turn'] += 1
        hot('Renew', D.effect(RENEW, 0) + coef(RENEW, 'dot') * power, 5, 3.0, ally=ally, bearer=ally == TANK)

    def shield(sim):
        st['shield_turn'] += 1
        sim.shield('Power Word: Shield', (D.effect(PWS, 0) + 0.8068 * power) * sim.p.healing_done)

    sim.every(ES_EVERY, es_tick)
    if pick(0, 'Flowing Waters'):
        sim.every(FLOWING_EVERY, flowing)

    def rotation(sim):
        if st['es_charges'] <= 0 and sim.ready('Earth Shield') and (not rune or WITH_EARTH_SHIELD):
            return lambda: sim.use('Earth Shield', earth_shield, cooldown=ES_EVERY)
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Power Word: Shield'):
            return lambda: sim.use('Power Word: Shield', shield, cooldown=SHIELD_EVERY)
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        cast = D.cast_time(CHAIN_HEAL)
        if sim.t < st['ebb_until'] - 1e-9:                    # Ebb and Flow: this one 50% faster, spent
            cast *= EBB_FASTER
            st['ebb_until'] = -1.0
        return lambda: sim.use('Chain Heal', chain_heal, cast=cast)

    sim.run(rotation)
