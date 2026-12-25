"""Rune of the Wellspring (25), healer: the single-target healer of the Shaman pair (the Rising Tide is the group
one). Code: src/runes.cpp's Wellspring section (WellBearer, WellMost, PlaceWell, WellHeal, WellFill from
titan_runes_unit's heal hook, WellTouch, WellTick, SpringBurst, PourWell, spell_titan_rune_chain_heal); constants
after the WellspringModifier enum. The rework of 2026-12-25 (.agents/plans/shaman-runes/drafts/wellspring.md):

- The bearer: Healing Wave, Lesser Healing Wave or Riptide (no longer Riptide alone) places the Wellspring on its
  target for 20 sec (renewed there; moved, with what it holds, by one on another ally).
- Filling: every heal of the Hero's on the bearer fills it with 100% of the heal, overhealing included, up to 600% of
  spell power (stored a third: rune power triples what it heals).
- Spring Burst: the bearer below 40% health, it heals them for all it holds at once, up to their full health (what
  does not fit stays: a burst of everything into a tank at 40% overhealed half of it); once every 10 sec.
- The pour: Chain Heal cast on the bearer pours what it holds into Chain Heal's other targets, split evenly (no one
  else hit: onto the bearer).

Three choices a slot: the pour (Tidal Shelter: a shield of 25% of each heal; Renewing Current: 25% again over 4 sec;
Wide Spring, in Brimming Current's marker: 2 more injured allies), the burst (Deep Current: at 50% and
20% more; Concentrated Current: 50% more; Still Waters: the Hero's heals on the bearer 20% stronger) and how it plays
(Lasting Spring: holds 50% more; Ebb and Flow: after a burst or a pour, half of what it healed flows back in and the
next Chain Heal within 6 sec is 50% faster; Overflow: 50% of what does not fit heals the most injured other ally). The
Riptide charge and Chain Heal's 20% on the bearer are gone. Changed from the draft: the burst stops at full health
(the rest kept); Ebb and Flow's flow back (its faster Chain Heal alone added nothing: the kit is cooldown-bound, -4%);
Overflow 50% (70%: the Wellspring is full most of the time, +6%); it holds 600% (500%: the pour too small to
matter, -8%).

The Hero heals a 5-ally group (0 the tank and the bearer; 1-3 the others; 4 the Hero): Earth Shield kept on the tank,
Riptide and Holy Shock on cooldown on the tank, a shield every 6 sec, Renew on three allies (one every 5 sec), then
Healing Wave on the tank when they are the most injured, else Chain Heal on the most injured other ally (it jumps to
the next most injured: the tank's jump fills it like any heal). With the rune, a Chain Heal on the tank pours the
Wellspring once it is at least POUR_FULL full (WS_POUR) and the tank is above the burst's line (or the burst is
cooling: it cannot save them now). Without the rune the same kit, no pour.

Approximations:
- Allies' health is the engine's effective view (deficits; raw runs keep them too): Spring Burst watches the tank's
  deficit every 0.2 sec; the group takes 8,000 damage a second (engine.GROUP_DTPS), so the tank is often low.
- Every ally is within reach (12 yards of the bearer for Wide Spring and Overflow).
- Tidal Shelter's and Renewing Current's shares are of the pour's own heal (before rune power, as the code's).
- Renewing Current's tick has the Hero's healing done taken out (TickBeforeHealingDone): paid once.
- Absorbs count whole. Healers are judged on the effective run (TITAN_SIM_EFFECTIVE=1).
"""

import os

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 25, 'Wellspring', 'heal', 'healer'
# Three choices a slot: 1 the pour (group healing), 2 the burst (single target), 3 how it plays.
SLOTS = [
    ['Tidal Shelter', 'Renewing Current', 'Wide Spring'],
    ['Deep Current', 'Concentrated Current', 'Still Waters'],
    ['Lasting Spring', 'Ebb and Flow', 'Overflow'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp's tuning (WS_* to tune). Stored a third: rune power triples what the Wellspring heals.
WELL_FILL = _e('WS_FILL', '1.0') / 3.0          # the card's 100% of each heal on the bearer
WELL_MOST = _e('WS_MOST', '6.0') / 3.0          # the card's 600% of spell power (draft 500%)
BURST_BELOW, DEEP_BELOW = 0.40, 0.50            # Spring Burst: the bearer below 40% (Deep Current 50%)
BURST_EVERY = 10.0
DEEP_MORE = _e('WS_DEEP', '1.2')                # Deep Current: 20% more
CONCENTRATED_MORE = _e('WS_CONC', '1.5')        # Concentrated Current: 50% more
STILL_WATERS = _e('WS_STILL', '1.2')            # Still Waters: the Hero's heals on the bearer 20% stronger
SHELTER_SHARE = _e('WS_SHELTER', '0.25')        # Tidal Shelter: a shield of 25% of each pour's heal
RENEWING_SHARE = _e('WS_RENEW', '0.25')         # Renewing Current: 25% again over 4 sec
RENEWING_TICKS = 4
# Wide Spring: 2 more allies (its 25% more went in the plan's re-solve, 2026-12-25: 8% over the slot, effective)
WIDE_ALLIES, WIDE_MORE = 2, _e('WS_WIDE', '1.0')
LASTING_MOST = _e('WS_LASTING', '1.5')          # Lasting Spring: holds 50% more
EBB_FASTER, EBB_S = 0.5, 6.0                    # Ebb and Flow: the next Chain Heal within 6 sec 50% faster ...
EBB_BACK = _e('WS_EBB_BACK', '0.5')             # ... and half of what the burst or pour healed flows back
OVERFLOW_SHARE = _e('WS_OVERFLOW', '0.5')       # Overflow: 50% of what does not fit, to the most injured other
FIT = os.environ.get('WS_FIT', '1') == '1'      # the burst stops at full health, the rest kept (0: all of it)
POUR_FULL = _e('WS_POUR', '0.5')                # the rotation pours from half full (the player's choice)
ALLIES, TANK = 5, 0
OTHERS = [1, 2, 3, 4]
ES_EVERY = 3.0
SHIELD_EVERY, RENEW_EVERY = 6.0, 5.0
WATCH = 0.2

CHAIN_HEAL, EARTH_SHIELD, RIPTIDE = D.rank_at(1064), D.rank_at(974), D.rank_at(61295)
HEALING_WAVE = D.rank_at(331)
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
    chosen = {SLOTS[s][picks[s]] for s in range(len(SLOTS))} if rune else set()
    pick = (lambda name: name in chosen)
    power = sim.p.healing_power          # WellPower: SpellBaseHealingBonusDone
    st = sim.state
    most = power * WELL_MOST * (LASTING_MOST if pick('Lasting Spring') else 1.0)
    below = DEEP_BELOW if pick('Deep Current') else BURST_BELOW
    st.update(well=0.0, burst_ready=0.0, ebb_until=-1.0, es_charges=0, renew_turn=0)

    def most_injured(exclude=()):
        sim._bleed()
        return sorted((a for a in range(ALLIES) if a not in exclude), key=lambda a: -sim.deficit[a])

    def mine(source, amount, ally, can_crit=True, modifiers=True):
        """A heal of the Hero's (Still Waters on the bearer); one on the bearer fills the Wellspring."""
        if rune and ally == TANK and pick('Still Waters'):
            amount *= STILL_WATERS
        got = sim.heal(source, amount, can_crit=can_crit, modifiers=modifiers, ally=ally)
        if ally == TANK:
            fill(got)
        return got

    def fill(landed):
        """WellFill: 100% of the heal (overhealing too); Overflow: 70% of what does not fit to the most injured."""
        if not rune or landed <= 0:
            return
        more = landed * WELL_FILL
        room = max(0.0, most - st['well'])
        st['well'] += min(more, room)
        if more > room and pick('Overflow'):
            well_heal('Overflow', most_injured((TANK,))[0], (more - room) * OVERFLOW_SHARE)

    def hot(source, tick, ticks, every, ally, rune_spell=False):
        for i in range(1, ticks + 1):
            if rune_spell:
                sim.at(every * i, lambda s: s.heal(source, tick, rune=True, modifiers=False, can_crit=False,
                                                   ally=ally))
            else:
                sim.at(every * i, lambda s: mine(source, tick, ally, can_crit=False))

    def well_heal(source, ally, amount, poured=False):
        """WellHeal: the Wellspring's heal (90792: can't crit); a pour's leaves Tidal Shelter or Renewing Current."""
        sim.heal(source, amount, rune=True, modifiers=False, can_crit=False, ally=ally)
        if not poured:
            return
        if pick('Tidal Shelter'):
            sim.shield('Tidal Shelter', amount * SHELTER_SHARE, rune=True)
        if pick('Renewing Current'):
            tick = amount * RENEWING_SHARE / RENEWING_TICKS / sim.p.healing_done     # TickBeforeHealingDone
            hot('Renewing Current', tick, RENEWING_TICKS, 1.0, ally, rune_spell=True)

    def burst_watch(sim):
        """SpringBurst: the bearer below 40% (Deep Current 50%), it heals them for all it holds, up to their full
        health (what does not fit stays); 10 sec apart."""
        if not rune or st['well'] <= 0 or sim.t < st['burst_ready'] - 1e-9:
            return
        sim._bleed()
        missing = sim.deficit[TANK]
        if missing < (1.0 - below) * engine.ALLY_HEALTH:
            return
        st['burst_ready'] = sim.t + BURST_EVERY
        more = (DEEP_MORE if pick('Deep Current') else 1.0) * (CONCENTRATED_MORE if pick('Concentrated Current')
                                                                else 1.0)
        per = more * engine.RUNE_HEALING * sim.planned('Spring Burst')     # what a stored point heals
        spent = min(st['well'], missing / per) if FIT else st['well']
        st['well'] -= spent
        well_heal('Spring Burst', TANK, spent * more)
        if pick('Ebb and Flow'):
            st['ebb_until'] = sim.t + EBB_S
            st['well'] = min(most, st['well'] + spent * EBB_BACK)

    def pour(others):
        """PourWell: what it holds split evenly among Chain Heal's other targets (Wide Spring: 2 more);
        Ebb and Flow: half of it flows back."""
        amount, st['well'] = st['well'], 0.0
        if amount <= 0:
            return
        spent = amount
        allies = list(others)
        if pick('Wide Spring'):
            amount *= WIDE_MORE
            allies += [a for a in most_injured((TANK,)) if a not in allies][:WIDE_ALLIES]
        if not allies:
            allies = [TANK]
        for ally in allies:
            well_heal('Wellspring', ally, amount / len(allies), poured=True)
        if pick('Ebb and Flow'):
            st['ebb_until'] = sim.t + EBB_S
            st['well'] = min(most, st['well'] + spent * EBB_BACK)

    def chain_heal_on(primary):
        def land(sim):
            order = [primary] + most_injured((primary,))[:CHAIN_TARGETS - 1]
            amount = direct(sim, CHAIN_HEAL)
            if rune and primary == TANK:              # cast on the bearer: it pours first
                pour(order[1:])
            for n, ally in enumerate(order):
                mine('Chain Heal', amount * CHAIN_JUMP ** n, ally)
        return land

    def es_tick(sim):
        if st['es_charges'] <= 0:
            return
        st['es_charges'] -= 1
        mine('Earth Shield', D.effect(EARTH_SHIELD, 0) + coef(EARTH_SHIELD) * power, TANK)

    def earth_shield(sim):
        st['es_charges'] = ES_CHARGES

    def riptide(sim):
        mine('Riptide', direct(sim, RIPTIDE), TANK)
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * power
        hot('Riptide', tick, 5, 3.0, TANK)

    def healing_wave(sim):
        mine('Healing Wave', direct(sim, HEALING_WAVE), TANK)

    def holy_shock(sim):
        mine('Holy Shock', direct(sim, HOLY_SHOCK_HEAL), TANK)

    def renew(sim):
        ally = [TANK, 1, 2][st['renew_turn'] % 3]
        st['renew_turn'] += 1
        hot('Renew', D.effect(RENEW, 0) + coef(RENEW, 'dot') * power, 5, 3.0, ally)

    def shield(sim):
        sim.shield('Power Word: Shield', (D.effect(PWS, 0) + 0.8068 * power) * sim.p.healing_done)

    sim.every(ES_EVERY, es_tick)
    sim.every(WATCH, burst_watch, first=0.0)

    def rotation(sim):
        if st['es_charges'] <= 0 and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', earth_shield, cooldown=ES_EVERY)
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Power Word: Shield'):
            return lambda: sim.use('Power Word: Shield', shield, cooldown=SHIELD_EVERY)
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        def chain(primary):
            cast = D.cast_time(CHAIN_HEAL)
            if sim.t < st['ebb_until'] - 1e-9:                # Ebb and Flow: 50% faster
                cast *= EBB_FASTER
                st['ebb_until'] = -1.0
            return lambda: sim.use('Chain Heal', chain_heal_on(primary), cast=cast)

        sim._bleed()
        # The tank above the burst's line, or the burst cooling (it cannot save them now): pour.
        tank_safe = sim.deficit[TANK] < (1.0 - below) * engine.ALLY_HEALTH or sim.t < st['burst_ready'] - 1e-9
        if rune and st['well'] >= most * POUR_FULL - 1e-6 and tank_safe:
            return chain(TANK)
        worst = most_injured()[0]
        if worst == TANK:
            return lambda: sim.use('Healing Wave', healing_wave, cast=D.cast_time(HEALING_WAVE))
        return chain(worst)

    sim.run(rotation)
