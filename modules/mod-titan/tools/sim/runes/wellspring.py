"""Rune of the Wellspring (25), healer: src/runes.cpp WellTouch, WellShield, WellHeal, ReleaseWell
(runes.cpp:3805-3935), spell_titan_rune_chain_heal (runes.cpp:12070-12112), spell_titan_rune_earth_shield_heal
(runes.cpp:12115-12132); constants at runes.cpp:966-999. The stored shares are the tooltip's; rune power
(rune_power.h HEALING: 90792, 90794, 93191-93194; SHIELDS: 90793, 93195) triples them.

The Hero heals a 5-ally group (0 the tank, their Earth Shield bearer; 1-3 the others; 4 the Hero): Earth Shield kept
on the tank, Holy Shock and Riptide on cooldown on the tank, a shield every 6 sec and Renew on three allies (one every
5 sec), Chain Heal on the tank the rest of the time. With the rune Chain Heal heals the bearer 20% more, and each
Chain Heal after the first releases the Wellspring: 40% of what it healed the bearer, to the most injured other ally.

Approximations:
- "The most injured other ally" (the release, Flowing Waters, Riptide Spring) is the others in turn (1, 2, 3, 4); an
  injured one is always in reach (the ranges of Widening Waters / Long Reach change nothing).
- Deep Current: that ally is below half health a quarter of the time (BELOW_HALF).
- Earth Shield's heal: once every 3 sec on the tank (ES_EVERY), its 6 charges, recast when spent.
- Undertow's shares are of the release's own amount (the code's `effective` is the 1x heal before rune power, no
  overhealing in the model); Shielded Spring's shield is up on an ally for 12 sec after Power Word: Shield (consumed).
- Absorbs count whole (never wasted); raw healing (no overhealing).
- Jade Current: Chain Heal cast while channelling Soothing Mist is woven into it (instant, the channel kept;
  spell_titan_rune_chain_heal Weave). The Hero channels Soothing Mist (8 sec) on one of the others (the others in
  turn, a channel each) and weaves Chain Heals on the tank through it; the upkeep's instants (they end the channel)
  wait for its end. The release lands on the misted ally when it is their turn (a quarter of the releases); there
  Jade Current heals 25% of the mist's tick amount (no healing done in it) with the Hero's healing done (WellHeal:
  paid once). Before the fix (TITAN_SIM_JADE_WEAVE=0) Chain Heal's cast broke the channel and it never fired.
- Renewing Current's tick is a share of the release's heal (the Healer's 0.7 already in it) with the Hero's healing
  done taken out (TickBeforeHealingDone), since the core applies it again at each tick: paid once. Before the fix
  (TITAN_SIM_ONCE=0) it was paid twice.
- Tidal Surge: the release never lands on a Riptide wearer while Riptide stays on the tank (the bearer); moving it to
  the others in turn (TIDAL_ON_OTHERS) loses the 20% Riptide charge on nearly every release and is worse (3471 against
  3607 hps on average), so a good player keeps it on the tank and Tidal Surge does nothing.
- Renewing Spring: the tank's Renew (every third Renew) charges the next release; recasting Renew on the tank every
  5 sec only to charge it clips more Renew than the 20% is worth.
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 25, 'Wellspring', 'heal', 'healer'
SLOTS = [
    ['Flowing Waters', 'Lasting Spring', 'Widening Waters', 'Riptide Spring', 'Renewing Spring'],
    ['Deep Current', 'Split Tributary', 'Concentrated Current', 'Tidal Surge', 'Guided Current'],
    ['Tidal Shelter', 'Long Reach', 'Renewing Current', 'Jade Current', 'Shielded Spring'],
]

# runes.cpp:979-999
WELLSPRING_SHARE, BEARER_SHARE, WEARER_BONUS, WELL_RIPTIDE = 0.4, 0.2, 1.2, 1.2
WELL_MS, LASTING_WELL_MS, WELL_CHARGE_MS = 18.0, 22.0, 8.0
FLOWING_POWER, LASTING_SPRING, WIDENING_POWER = 0.2, 1.1, 0.1
RIPTIDE_SPRING_POWER, RENEWING_SPRING = 0.25, 1.2
DEEP_CURRENT, DEEP_CURRENT_ABOVE = 1.4, 1.1
SPLIT_SHARE, CONCENTRATED_CURRENT, TIDAL_SURGE, GUIDED_SHARE = 0.65, 1.3, 1.3, 0.4
UNDERTOW_SHARE, LONG_REACH_MORE, SHIELDED_SHARE = 0.25, 1.1, 0.15
UNDERTOW_TICKS, WIDENING_TICKS, TIDAL_SURGE_S, TIDAL_SURGE_MOST_S = 4, 6, 2.0, 6.0
FLOWING_EVERY, RIPTIDE_SPRING_EVERY, GUIDED_S = 6.0, 8.0, 8.0

ALLIES, TANK = 5, 0
OTHERS = [1, 2, 3, 4]
BELOW_HALF = 0.25
ES_EVERY = 3.0
# Tidal Surge needs the release's ally to wear Riptide; Riptide on the others (in turn) instead of the tank loses the
# release's 20% Riptide charge, worth more (see the docstring): False, Riptide stays on the tank.
TIDAL_ON_OTHERS = False
SHIELD_EVERY, RENEW_EVERY, SHIELD_HELD = 6.0, 5.0, 12.0
JADE_CURRENT_SHARE, SOOTHING_MIST_TICKS = 0.25, 8                   # runes.cpp:996; Soothing Mist's 8 ticks
JADE_WEAVE = os.environ.get('TITAN_SIM_JADE_WEAVE', '1') == '1'     # Chain Heal woven into Soothing Mist
ONCE = os.environ.get('TITAN_SIM_ONCE', '1') == '1'                 # healing done paid once on Renewing Current

CHAIN_HEAL, EARTH_SHIELD, RIPTIDE = D.rank_at(1064), D.rank_at(974), D.rank_at(61295)
HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(20473), D.rank_at(25914)
RENEW, PWS = D.rank_at(139), D.rank_at(17)
SOOTHING_MIST = D.rank_at(90300)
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
    st.update(well_until=-1.0, riptide_charge=-1.0, renew_charge=False, guided=-1.0, flowing_at=-99.0,
              spring_at=-99.0, next_other=0, es_charges=0, renew_turn=0, shield_turn=0, riptide_turn=0,
              riptide_tick=0.0, shield_until={a: -1.0 for a in range(ALLIES)},
              riptide={a: [-1.0, 0.0] for a in range(ALLIES)}, channel_until=-1.0, channel_gen=0,
              mist_ally=-1, mist_turn=0)
    jade = JADE_WEAVE and pick(2, 'Jade Current')
    mist_tick = D.effect(SOOTHING_MIST, 0) + coef(SOOTHING_MIST, 'dot') * power      # the aura's amount

    def channelling():
        return sim.t < st['channel_until'] - 1e-9

    def well_on():
        return rune and sim.t < st['well_until'] - 1e-9

    def lay_well():
        st['well_until'] = sim.t + (LASTING_WELL_MS if pick(0, 'Lasting Spring') else WELL_MS)

    def next_other():
        ally = OTHERS[st['next_other'] % len(OTHERS)]
        st['next_other'] += 1
        return ally

    def hot(source, tick, ticks, every, rune_spell=False):
        # A heal over time: the Hero's healing done is applied each tick even to a rune's own (SpellAuraEffects.cpp:
        # 6636, whatever its attributes), so modifiers=True for theirs too.
        for i in range(1, ticks + 1):
            sim.at(every * i, lambda s: s.heal(source, tick, rune=rune_spell, can_crit=False))

    def well_heal(ally, amount):
        """WellHeal (runes.cpp:3866): Deep Current, Tidal Surge, the heal (90792: can't crit), Undertow."""
        if pick(1, 'Deep Current'):
            amount *= BELOW_HALF * DEEP_CURRENT + (1 - BELOW_HALF) * DEEP_CURRENT_ABOVE
        if pick(1, 'Tidal Surge'):
            rip = st['riptide'][ally]
            if sim.t < rip[0] - 1e-9:
                amount *= TIDAL_SURGE
                more = min(TIDAL_SURGE_S, TIDAL_SURGE_MOST_S - rip[1])      # ExtendAura (runes.cpp:7264)
                if more > 0:
                    rip[0] += more
                    rip[1] += more
                    # Riptide's heal over time 2 sec longer: two thirds of a 3 sec tick
                    sim.heal('Riptide (Tidal Surge)', st['riptide_tick'] * more / 3.0, can_crit=False)
        sim.heal('Wellspring', amount, rune=True, modifiers=False, can_crit=False)
        if pick(0, 'Widening Waters'):
            hot('Widening Waters', power * WIDENING_POWER / WIDENING_TICKS, WIDENING_TICKS, 1.0, True)
        effective = amount                   # the 1x heal (runes.cpp:3878): no overhealing in the model
        if pick(2, 'Tidal Shelter'):
            sim.shield('Tidal Shelter', effective * UNDERTOW_SHARE, rune=True)
        if jade and channelling() and ally == st['mist_ally']:
            # 93194 ignores caster modifiers: the healing done goes on in the code (WellHeal)
            sim.heal('Jade Current', mist_tick * JADE_CURRENT_SHARE * sim.p.healing_done, rune=True,
                     modifiers=False, can_crit=False)
        if pick(2, 'Renewing Current'):
            tick = effective * UNDERTOW_SHARE / UNDERTOW_TICKS
            if ONCE:
                tick /= sim.p.healing_done        # TickBeforeHealingDone (WellHeal)
            hot('Renewing Current', tick, UNDERTOW_TICKS, 1.0, True)
        if pick(2, 'Shielded Spring') and sim.t < st['shield_until'][ally] - 1e-9:
            sim.shield('Shielded Spring', effective * SHIELDED_SHARE, rune=True)

    def release(received):
        """ReleaseWell (runes.cpp:3903)."""
        amount = received * WELLSPRING_SHARE
        if pick(0, 'Lasting Spring'):
            amount *= LASTING_SPRING
        if pick(2, 'Long Reach'):
            amount *= LONG_REACH_MORE
        if pick(1, 'Concentrated Current'):
            amount *= CONCENTRATED_CURRENT
        if st['riptide_charge'] > 0 and sim.t < st['riptide_charge']:
            amount *= WELL_RIPTIDE
        st['riptide_charge'] = -1.0
        if st['renew_charge']:
            amount *= RENEWING_SPRING
        st['renew_charge'] = False
        split = pick(1, 'Split Tributary')
        guided = st['guided'] > 0 and sim.t < st['guided']
        st['guided'] = -1.0
        for _ in range(2 if split else 1):
            well_heal(next_other(), amount * (SPLIT_SHARE if split else 1.0))
        if guided:
            well_heal(next_other(), amount * GUIDED_SHARE)

    def chain_heal(sim):
        primary = direct(sim, CHAIN_HEAL) * sim.p.healing_done        # GetHitHeal (before crit)
        if rune:
            primary *= WEARER_BONUS                                     # runes.cpp:12096
        sim.heal('Chain Heal', primary, modifiers=False)
        jump = primary / (WEARER_BONUS if rune else 1.0)
        for n in range(1, CHAIN_TARGETS):
            sim.heal('Chain Heal', jump * CHAIN_JUMP ** n, modifiers=False)
        if rune:
            if well_on():
                release(primary)
            lay_well()

    def es_tick(sim):
        if st['es_charges'] <= 0:
            return
        st['es_charges'] -= 1
        sim.heal('Earth Shield', D.effect(EARTH_SHIELD, 0) + coef(EARTH_SHIELD) * power)
        if well_on():                                                 # WellShield (runes.cpp:3849)
            lay_well()
            if pick(0, 'Flowing Waters') and sim.t - st['flowing_at'] >= FLOWING_EVERY - 1e-9:
                st['flowing_at'] = sim.t
                sim.heal('Flowing Waters', power * FLOWING_POWER, rune=True, modifiers=False)

    def earth_shield(sim):
        st['es_charges'] = ES_CHARGES

    def riptide(sim):
        on_others = TIDAL_ON_OTHERS and pick(1, 'Tidal Surge')
        ally = OTHERS[st['riptide_turn'] % 4] if on_others else TANK
        st['riptide_turn'] += 1
        sim.heal('Riptide', direct(sim, RIPTIDE))
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * power
        st['riptide_tick'] = tick
        hot('Riptide', tick, 5, 3.0)
        st['riptide'][ally] = [sim.t + D.duration(RIPTIDE), 0.0]
        if ally == TANK and well_on():                                # WellTouch (runes.cpp:3820)
            st['riptide_charge'] = sim.t + WELL_CHARGE_MS
            if pick(0, 'Riptide Spring'):
                lay_well()
                if sim.t - st['spring_at'] >= RIPTIDE_SPRING_EVERY - 1e-9:
                    st['spring_at'] = sim.t
                    sim.heal('Riptide Spring', power * RIPTIDE_SPRING_POWER, rune=True, modifiers=False)

    def holy_shock(sim):
        sim.heal('Holy Shock', direct(sim, HOLY_SHOCK_HEAL))
        if well_on() and pick(1, 'Guided Current'):
            st['guided'] = sim.t + GUIDED_S

    def renew(sim):
        ally = [TANK, 1, 2][st['renew_turn'] % 3]
        st['renew_turn'] += 1
        hot('Renew', D.effect(RENEW, 0) + coef(RENEW, 'dot') * power, 5, 3.0)     # 0.376 a tick
        if ally == TANK and well_on() and pick(0, 'Renewing Spring'):
            lay_well()
            st['renew_charge'] = True

    def shield(sim):
        ally = OTHERS[st['shield_turn'] % 4]
        st['shield_turn'] += 1
        sim.shield('Power Word: Shield', (D.effect(PWS, 0) + 0.8068 * power) * sim.p.healing_done)
        st['shield_until'][ally] = sim.t + SHIELD_HELD

    sim.every(ES_EVERY, es_tick)

    def soothing(sim):
        st['mist_ally'] = OTHERS[st['mist_turn'] % len(OTHERS)]
        st['mist_turn'] += 1
        length = sim.hasted(D.duration(SOOTHING_MIST))
        st['channel_gen'] += 1
        gen = st['channel_gen']
        st['channel_until'] = sim.t + length
        for i in range(1, SOOTHING_MIST_TICKS + 1):
            sim.at(length * i / SOOTHING_MIST_TICKS,
                   lambda s: gen == st['channel_gen'] and s.heal('Soothing Mist', mist_tick, can_crit=False))

    def rotation(sim):
        if jade and channelling():
            return lambda: sim.use('Chain Heal', chain_heal)                  # woven: instant, a global cooldown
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
        if jade:
            return lambda: sim.use('Soothing Mist', soothing)
        return lambda: sim.use('Chain Heal', chain_heal, cast=D.cast_time(CHAIN_HEAL))

    sim.run(rotation)
