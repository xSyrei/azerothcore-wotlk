"""Rune of the Splintered Crown (35), ranged spell damage (its third rework: Frostbolt builds the crown, Ice Lance
spends it; its own-kit rework made Formation its own): src/runes.cpp CrownFrostbolt, CrownIceLance, IcicleStrike,
CrownShatter, AddSplinters, SplittingBolt, CrownFreeze, SwiftFormationTick, CrownRestTick, CrownFieldTick,
CrownBoltDamage; constants at the CrownModifier enum; spell scripts spell_titan_rune_frostbolt_icicle,
spell_titan_rune_extended_hit.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Frostbolt (25304), Fire Blast (10199) on cooldown, Ice Lance (30455, a Hero's
first rank from 46), Cone of Cold (10161), Blizzard (10187) without the rune in a pack. Rotation: Frostbolt to a full
crown, then Ice Lance.

The rune: a Frostbolt that hits looses 2 Icicles at its target (30% of the Frostbolt's damage each) and adds 2
Splinters to the crown (4 on a crit). With the crown already full, it looses 2 more Icicles instead. Ice Lance looses
the crown: an Icicle a Splinter at its target (36% of the crown's power each), each shattering onto every other enemy
within 8 yards (10%; the sim had 20%, 27% and 5% until 2026-12-24). The crown's power is the Hero's Frostbolt: a
running average of its hits (each a quarter of it), the expected hit before the first (CrownPower; CS, SS and AP in
the environment override the shares). A full crown loosed makes the next Frostbolt instant, and it adds 4 Splinters
as a crit does. Out of combat the crown refills (a fight starts with it full).

Approximations: the pack 5 enemies close together (every cleave and shatter finds them all); crits are expected
values (a Frostbolt adds 2 + 2 x crit Splinters).
"""

import os

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 35, 'Splintered Crown', 'damage', 'healer'
# Three choices a slot (2026-12-24): the pack, one enemy, the build's play.
SLOTS = [
    ['Splitting Bolt', 'Shatterpoint', 'Frozen Field'],
    ['Deepening Frostbite', 'Frozen Echo', 'Avalanche'],
    ['Refreeze', 'Cold Front', 'Swift Formation'],
]

# ---- the core ------------------------------------------------------------------------------------------------
CROWN, BOLT_ICICLES, BOLT_SHARE, BOLT_SPLINTERS, CRIT_SPLINTERS = 15, 2, 0.3, 2, 4
CROWN_SHARE, SHATTER_SHARE, ICICLE_DELAY_S, TWIN_SPACING_S, VOLLEY_SPACING_S = \
    float(os.environ.get('CS', 0.36)), float(os.environ.get('SS', 0.1)), 1.0, 0.2, 0.05
BOLT_WEIGHT = 0.25                                  # the crown's power: each Frostbolt hit's share of its average
# ---- the options ---------------------------------------------------------------------------------------------
# Slot 1, the pack: Splitting Bolt (an Icicle over each of the 2 nearest others); Shatterpoint (the crown's shatters
# 120% more: 22% of the crown's power); Frozen Field (a full crown freezes the ground 6 sec, 21% of it a second).
SHATTERPOINT, FIELD_S, SPLITTING_ENEMIES = 2.2, 6, 2
FIELD_POWER = float(os.environ.get('AP', 0.21))
# Slot 2, one enemy: Deepening Frostbite (5 stacks, 3.5% a stack); Frozen Echo (a Frostbolt's first Icicle a
# Splinter); Avalanche (the crown's Icicles 45% more).
FROSTBITE_S, FROSTBITE_STACKS, FROSTBITE_STACK_BONUS = 6.0, 5, 0.035
FROZEN_ECHO_ICICLES = 1
AVALANCHE = 1.45
# Slot 3, the play: Refreeze (the next crown starts at 4); Cold Front (3 instant Frostbolts); Swift Formation
# (Frostbolt 0.4 sec faster every 3 Splinters, a flat cast-time cut).
REFREEZE_SPLINTERS, COLD_FRONT_BOLTS, SWIFT_SPLINTERS, SWIFT_S = 4, 3, 3, 0.4

FROSTBOLT, ICE_LANCE, CONE, BLIZZARD = D.rank_at(116), D.rank_at(30455), D.rank_at(120), D.rank_at(10)
BLIZZARD_TICK = D.row(BLIZZARD)[D.E['Trigger'] + 1]
FIRE_BLAST = D.rank_at(2136)


def simulate(sim, picks):
    strategies = ['frostbolt'] + (['blizzard'] if sim.target.count > 1 and picks is None else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    keys = ['A'] + ['T%d' % i for i in range(1, n)]
    sp = sim.p.spell_power
    # The crown's power: the Hero's Frostbolt (a running average of its hits, every bonus and crit in them), until
    # the first one its expected hit (runes.cpp CrownPower).
    crit = sim.p.spell_crit
    st = sim.state
    st.update(frostbite={}, slowed={}, splinters=float(CROWN) if rune_on else 0.0, empowered=0)
    st['bolt'] = power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT)) * 1.3 * (1.0 + crit * 0.5)

    def bolt():
        return st['bolt']

    def bite(key):
        stacks, until = st['frostbite'].get(key, (0, -1.0))
        return stacks if until > sim.t + 1e-9 else 0

    def bolt_bonus(key):
        return 1.0 + FROSTBITE_STACK_BONUS * bite(key) if pick(1, 'Deepening Frostbite') else 1.0

    def add(count):
        st['splinters'] = min(float(CROWN), st['splinters'] + count)

    def full():
        return st['splinters'] >= CROWN - 1e-9

    def after_strike(key):
        if pick(1, 'Deepening Frostbite'):
            st['frostbite'][key] = (min(FROSTBITE_STACKS, bite(key) + 1), sim.t + FROSTBITE_S)

    def icicle_strike(key, amount, splinters=0):
        """One of the Hero's Icicles (not the crown's)."""
        rune(sim, 'Icicle', amount, 'frost', can_crit=False)
        after_strike(key)
        add(splinters)

    def crown_icicle(sim, amount, shatter):
        rune(sim, 'Crown Icicle', amount, 'frost', can_crit=False)
        if pack:
            rune(sim, 'Shatter', shatter, 'frost', targets=n - 1, can_crit=False)
        after_strike('A')

    def field_tick(sim, left):
        for key in keys:
            rune(sim, 'Frozen Field', bolt() * FIELD_POWER, 'frost')
        if left > 1:
            sim.at(1.0, field_tick, left - 1)

    def loose_crown():
        spent, whole = st['splinters'], full()
        count = int(round(spent))
        st['splinters'] = 0.0
        icicle = bolt() * CROWN_SHARE * (AVALANCHE if pick(1, 'Avalanche') else 1.0)
        shatter = bolt() * SHATTER_SHARE * (SHATTERPOINT if pick(0, 'Shatterpoint') else 1.0)
        for i in range(count):
            sim.at(VOLLEY_SPACING_S * i, crown_icicle, icicle, shatter)
        if not whole:
            return
        st['empowered'] = COLD_FRONT_BOLTS if pick(2, 'Cold Front') else 1
        if pick(2, 'Refreeze'):
            st['splinters'] = float(REFREEZE_SPLINTERS)
        if pick(0, 'Frozen Field'):
            sim.at(1.0, field_tick, FIELD_S)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def frostbolt(sim, empowered=False):
        amount = power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT)) * bolt_bonus('A')
        dealt = core(sim, 'Frostbolt', amount, 'frost')
        if not rune_on:
            return
        st['bolt'] += BOLT_WEIGHT * (dealt - st['bolt'])
        icicles = BOLT_ICICLES * (2 if full() else 1)
        share = dealt * BOLT_SHARE
        echoes = FROZEN_ECHO_ICICLES if pick(1, 'Frozen Echo') else 0
        for i in range(icicles):
            echo = 1 if i < echoes else 0
            sim.at(ICICLE_DELAY_S + TWIN_SPACING_S * i, lambda s, e=echo: icicle_strike('A', share, splinters=e))
        if pick(0, 'Splitting Bolt') and pack:
            for _ in range(min(SPLITTING_ENEMIES, n - 1)):
                sim.at(ICICLE_DELAY_S, lambda s: icicle_strike('T1', share, splinters=1))
        add(CRIT_SPLINTERS if empowered else BOLT_SPLINTERS + (CRIT_SPLINTERS - BOLT_SPLINTERS) * crit)

    def ice_lance(sim):
        amount = power(sim, D.effect(ICE_LANCE, 0), D.coefficient(ICE_LANCE)) * bolt_bonus('A')
        core(sim, 'Ice Lance', amount, 'frost')
        if rune_on and st['splinters'] > 0.5:
            loose_crown()

    def cone(sim):
        core(sim, 'Cone of Cold', power(sim, D.effect(CONE, 1), D.coefficient(CONE)), 'frost', targets=n)

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')

    def blizzard():
        tick = power(sim, D.effect(BLIZZARD_TICK, 0), D.coefficient(BLIZZARD_TICK))
        ticks = int(round(D.duration(BLIZZARD) / (D.amplitude(BLIZZARD, 1) / 1000.0)))

        def on_tick(s):
            core(s, 'Blizzard', tick, 'frost', targets=n)
        sim.channel('Blizzard', D.duration(BLIZZARD), ticks, on_tick)

    def rotation(sim):
        if rune_on and full():
            return lambda: sim.use('Ice Lance', ice_lance)
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if strategy == 'blizzard' and sim.ready('Cone of Cold'):
            return lambda: sim.use('Cone of Cold', cone, cooldown=D.cooldown(CONE))
        if st['empowered']:
            st['empowered'] -= 1
            return lambda: sim.use('Frostbolt', lambda s: frostbolt(s, True), cast=0.0)
        if strategy == 'blizzard' or (not rune_on and pack):
            return blizzard
        cast = D.cast_time(FROSTBOLT)
        if pick(2, 'Swift Formation'):
            cast = max(0.0, cast - SWIFT_S * (int(st['splinters'] + 1e-9) // SWIFT_SPLINTERS))
        return lambda: sim.use('Frostbolt', frostbolt, cast=cast)

    sim.run(rotation)
