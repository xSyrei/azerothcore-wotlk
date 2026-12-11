"""Rune of the Splintered Crown (35), ranged spell damage (its third rework: Frostbolt builds the crown, Ice Lance
spends it): src/runes.cpp CrownFrostbolt, CrownIceLance, IcicleStrike, CrownShatter, AddSplinters, CrownFormation,
BlizzardTick, CrownRestTick, CrownFieldTick, CrownBoltDamage; constants at the CrownModifier enum; spell scripts
spell_titan_rune_frostbolt_icicle, spell_titan_rune_extended_hit, spell_titan_rune_blizzard_hit.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Frostbolt (25304), Fire Blast (10199) on cooldown, Ice Lance (30455, a Hero's
first rank from 46), Cone of Cold (10161), Blizzard (10187); an option's own ability (Howling Blast, Icy Touch, Frost
Shock) woven on cooldown when picked. Rotations by trial: Frostbolt to a full crown, then Ice Lance; in a pack,
Blizzard to a full crown, then Ice Lance.

The rune: a Frostbolt that hits looses 2 Icicles at its target (20% of the Frostbolt's damage each) and adds 2
Splinters to the crown (4 on a crit). With the crown already full, it looses 2 more Icicles instead. Ice Lance looses
the crown: an Icicle a Splinter at its target (27% of the crown's power each), each shattering onto every other enemy
within 8 yards (5%). The crown's power is the Hero's Frostbolt: a running average of its hits (each a quarter of it),
the expected hit before the first (CrownPower; CS, SS, AP and GP in the environment override the shares). A full
crown loosed makes the next Frostbolt instant, and it adds 4 Splinters as a crit does.
Every second of Blizzard's channel adds 2 Splinters; out of combat the crown refills (a fight starts with it full).

Approximations: the pack 5 enemies close together (every cleave and shatter finds them all); crits are expected
values (a Frostbolt adds 2 + 2 x crit Splinters); health falls evenly over the fight (Shatter: below 35% for its last
35%); no roots (Frost Nova's breaks on the first Icicle). Howling Blast and Icy Touch: their level 60 ranks via
data.py, attack power based (their own damage is small for a caster).
"""

import os

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 35, 'Splintered Crown', 'damage', 'healer'
SLOTS = [
    ['Howling Icicles', 'Icy Grasp', 'Frost Shards', 'Hailstorm', 'Cone of Icicles'],
    ['Glacial Spear', 'Splintering Ice', 'Permafrost', 'Deepening Frostbite', 'Shatter'],
    ['Avalanche', 'Shatterpoint', 'Frozen Field', 'Refreeze', 'Cold Front'],
]

# ---- the core ------------------------------------------------------------------------------------------------
CROWN, BOLT_ICICLES, BOLT_SHARE, BOLT_SPLINTERS, CRIT_SPLINTERS = 15, 2, 0.2, 2, 4
CROWN_SHARE, SHATTER_SHARE, BLIZZARD_SPLINTERS, ICICLE_DELAY_S, TWIN_SPACING_S, VOLLEY_SPACING_S = \
    float(os.environ.get('CS', 0.27)), float(os.environ.get('SS', 0.05)), 2, 1.0, 0.2, 0.05
BOLT_WEIGHT = 0.25                                  # the crown's power: each Frostbolt hit's share of its average
# ---- the options ---------------------------------------------------------------------------------------------
AREA_POWER, AREA_ICICLES, GRASP_POWER, SHARDS_POWER, SHARDS_SPLINTERS = \
    float(os.environ.get('AP', 0.06)), 5, float(os.environ.get('GP', 0.2)), float(os.environ.get('GP', 0.2)), 1
HAILSTORM_POWER, HAILSTORM_SPLINTERS = float(os.environ.get('AP', 0.06)), 3
GLACIAL_SPEAR, SPLINTERING_SHARE, SPLINTERING_ALONE = 1.5, 0.35, 1.3
PERMAFROST_S, PERMAFROST = 3.0, 1.25
FROSTBITE_S, FROSTBITE_STACKS, FROSTBITE_STACK_BONUS = 6.0, 5, 0.1
SHATTER, SHATTER_BELOW, SHATTER_LOW = 2.0, 0.35, 1.5
AVALANCHE, SHATTERPOINT, FIELD_S, REFREEZE_SPLINTERS, COLD_FRONT_BOLTS = 1.5, 1.6, 6, 5, 3
FIELD_POWER = float(os.environ.get('AP', 0.06))
SLOW_S = 8.0                                        # Frost Shock's and Cone of Cold's own slows

FROSTBOLT, ICE_LANCE, CONE, BLIZZARD = D.rank_at(116), D.rank_at(30455), D.rank_at(120), D.rank_at(10)
BLIZZARD_TICK = D.row(BLIZZARD)[D.E['Trigger'] + 1]
FIRE_BLAST, ICY_TOUCH = D.rank_at(2136), D.rank_at(45477)
FROST_SHOCK, HOWLING_BLAST = D.rank_at(8056), D.rank_at(49184)
FORMATION_SPELL = {'Howling Icicles': 'Howling Blast', 'Icy Grasp': 'Icy Touch', 'Frost Shards': 'Frost Shock'}


def simulate(sim, picks):
    strategies = ['frostbolt'] + (['blizzard'] if sim.target.count > 1 else [])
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

    def health():
        return 1.0 - sim.t / sim.duration

    def bite(key):
        stacks, until = st['frostbite'].get(key, (0, -1.0))
        return stacks if until > sim.t + 1e-9 else 0

    def slowed(key):
        return st['slowed'].get(key, -1.0) > sim.t + 1e-9

    def bolt_bonus(key):
        return 1.0 + FROSTBITE_STACK_BONUS * bite(key) if pick(1, 'Deepening Frostbite') else 1.0

    def winter(key, amount):
        if pick(1, 'Permafrost') and slowed(key):
            amount *= PERMAFROST
        if pick(1, 'Shatter') and health() < SHATTER_BELOW:
            amount *= SHATTER_LOW
        return amount

    def add(count):
        st['splinters'] = min(float(CROWN), st['splinters'] + count)

    def full():
        return st['splinters'] >= CROWN - 1e-9

    def after_strike(key):
        if pick(1, 'Deepening Frostbite'):
            st['frostbite'][key] = (min(FROSTBITE_STACKS, bite(key) + 1), sim.t + FROSTBITE_S)
        if pick(1, 'Permafrost'):
            st['slowed'][key] = max(st['slowed'].get(key, -1.0), sim.t + PERMAFROST_S)

    def icicle_strike(key, amount, splinters=0):
        """One of the Hero's Icicles (not the crown's): Splintering Ice shatters it."""
        amount = winter(key, amount)
        if pick(1, 'Splintering Ice'):
            if pack:
                rune(sim, 'Ice Splinter', amount * SPLINTERING_SHARE, 'frost', targets=n - 1, can_crit=False)
            else:
                amount *= SPLINTERING_ALONE
        rune(sim, 'Icicle', amount, 'frost', can_crit=False)
        after_strike(key)
        add(splinters)

    def crown_icicle(sim, amount, shatter):
        rune(sim, 'Crown Icicle', winter('A', amount), 'frost', can_crit=False)
        if pack:
            rune(sim, 'Shatter', winter('T1', shatter), 'frost', targets=n - 1, can_crit=False)
        after_strike('A')

    def field_tick(sim, left):
        for key in keys:
            rune(sim, 'Frozen Field', winter(key, bolt() * FIELD_POWER), 'frost')
            st['slowed'][key] = max(st['slowed'].get(key, -1.0), sim.t + 1.5)
        if left > 1:
            sim.at(1.0, field_tick, left - 1)

    def loose_crown():
        spent, whole = st['splinters'], full()
        count = int(round(spent))
        st['splinters'] = 0.0
        icicle = bolt() * CROWN_SHARE * (AVALANCHE if pick(2, 'Avalanche') else 1.0)
        shatter = bolt() * SHATTER_SHARE * (SHATTERPOINT if pick(2, 'Shatterpoint') else 1.0)
        for i in range(count):
            sim.at(VOLLEY_SPACING_S * i, crown_icicle, icicle, shatter)
        if not whole:
            return
        st['empowered'] = COLD_FRONT_BOLTS if pick(2, 'Cold Front') else 1
        if pick(2, 'Refreeze'):
            st['splinters'] = float(REFREEZE_SPLINTERS)
        if pick(2, 'Frozen Field'):
            sim.at(1.0, field_tick, FIELD_S)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def frostbolt(sim, empowered=False):
        amount = power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT)) * bolt_bonus('A')
        dealt = core(sim, 'Frostbolt', amount, 'frost')
        if not rune_on:
            return
        st['bolt'] += BOLT_WEIGHT * (dealt - st['bolt'])
        icicles = BOLT_ICICLES * (2 if full() else 1)
        share = dealt * BOLT_SHARE * (GLACIAL_SPEAR if pick(1, 'Glacial Spear') else 1.0)
        for i in range(icicles):
            sim.at(ICICLE_DELAY_S + TWIN_SPACING_S * i, lambda s: icicle_strike('A', share))
        add(CRIT_SPLINTERS if empowered else BOLT_SPLINTERS + (CRIT_SPLINTERS - BOLT_SPLINTERS) * crit)

    def ice_lance(sim):
        amount = power(sim, D.effect(ICE_LANCE, 0), D.coefficient(ICE_LANCE)) * bolt_bonus('A')
        core(sim, 'Ice Lance', amount, 'frost')
        if rune_on and st['splinters'] > 0.5:
            loose_crown()

    def area_icicles(name):
        if rune_on and pick(0, name):
            for key in keys[:AREA_ICICLES]:
                icicle_strike(key, bolt() * AREA_POWER, splinters=1)

    def cone(sim):
        core(sim, 'Cone of Cold', power(sim, D.effect(CONE, 1), D.coefficient(CONE)), 'frost', targets=n)
        for key in keys:
            st['slowed'][key] = max(st['slowed'].get(key, -1.0), sim.t + SLOW_S)
        area_icicles('Cone of Icicles')

    def howling_blast(sim):
        core(sim, 'Howling Blast', D.effect(HOWLING_BLAST, 0) + 0.2 * sim.p.attack_power, 'frost', targets=n)
        area_icicles('Howling Icicles')

    def icy_touch(sim):
        core(sim, 'Icy Touch', D.effect(ICY_TOUCH, 0) + 0.1 * sim.p.attack_power, 'frost')
        for i in range(BOLT_ICICLES):
            sim.at(ICICLE_DELAY_S + TWIN_SPACING_S * i,
                   lambda s: icicle_strike('A', bolt() * GRASP_POWER))
        add(BOLT_SPLINTERS + (CRIT_SPLINTERS - BOLT_SPLINTERS) * crit)

    def frost_shock(sim):
        core(sim, 'Frost Shock', power(sim, D.effect(FROST_SHOCK, 0), D.coefficient(FROST_SHOCK)), 'frost')
        st['slowed']['A'] = max(st['slowed'].get('A', -1.0), sim.t + SLOW_S)
        icicle = bolt() * SHARDS_POWER
        icicle_strike('A', icicle, splinters=SHARDS_SPLINTERS)
        sim.at(TWIN_SPACING_S, lambda s: icicle_strike('A', icicle, splinters=SHARDS_SPLINTERS))

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')

    def blizzard():
        tick = power(sim, D.effect(BLIZZARD_TICK, 0), D.coefficient(BLIZZARD_TICK))
        ticks = int(round(D.duration(BLIZZARD) / (D.amplitude(BLIZZARD, 1) / 1000.0)))

        def on_tick(s):
            core(s, 'Blizzard', tick, 'frost', targets=n)
            if rune_on:
                add(HAILSTORM_SPLINTERS if pick(0, 'Hailstorm') else BLIZZARD_SPLINTERS)
                if pick(0, 'Hailstorm'):
                    icicle_strike('A', bolt() * HAILSTORM_POWER)
        sim.channel('Blizzard', D.duration(BLIZZARD), ticks, on_tick)

    formation = [name for name in FORMATION_SPELL if rune_on and pick(0, name)]
    formation_use = {'Howling Icicles': ('Howling Blast', howling_blast, 8.0),
                     'Icy Grasp': ('Icy Touch', icy_touch, 6.0),
                     'Frost Shards': ('Frost Shock', frost_shock, D.cooldown(FROST_SHOCK) or 6.0)}

    def rotation(sim):
        if rune_on and full():
            return lambda: sim.use('Ice Lance', ice_lance)
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        for name in formation:
            spell, effect, cooldown = formation_use[name]
            if sim.ready(spell):
                return lambda: sim.use(spell, effect, cooldown=cooldown)
        if (rune_on and pick(0, 'Cone of Icicles') or strategy == 'blizzard') and sim.ready('Cone of Cold'):
            return lambda: sim.use('Cone of Cold', cone, cooldown=D.cooldown(CONE))
        if st['empowered']:
            st['empowered'] -= 1
            return lambda: sim.use('Frostbolt', lambda s: frostbolt(s, True), cast=0.0)
        if strategy == 'blizzard' or (not rune_on and pack):
            return blizzard
        return lambda: sim.use('Frostbolt', frostbolt, cast=D.cast_time(FROSTBOLT))

    sim.run(rotation)
