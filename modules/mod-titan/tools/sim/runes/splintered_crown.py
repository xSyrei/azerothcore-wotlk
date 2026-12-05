"""Rune of the Splintered Crown (35), ranged spell damage (its second rework: Splinters and the Crown Volley):
src/runes.cpp IcicleStrike, AddSplinters, FormIcicles, CrownVolley, CrownIceLance, CrownFormation, HailTick,
CrownFieldTick, CrownBoltDamage; constants at the CrownModifier enum; spell scripts spell_titan_rune_frostbolt_icicle,
spell_titan_rune_extended_hit, spell_titan_rune_blizzard_hit.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Frostbolt (25304), Fire Blast (10199) on cooldown, Ice Lance (30455, a Hero's
first rank from 46), Cone of Cold (10161), Blizzard (10187); an option's own ability (Howling Blast, Icy Touch, Frost
Shock) woven on cooldown when picked. Rotations by trial: Frostbolt filler with Ice Lance only to unleash the crown;
Frostbolt with Ice Lance woven after each; Ice Lance filler; in a pack Cone of Cold on cooldown and Blizzard.

The rune: a Frostbolt that hits forms an Icicle; 1 sec later it strikes that enemy for 40% of the Frostbolt's damage.
Ice Lance looses 2 Icicles (25% of spell power each). Every Icicle that strikes leaves Frostbite (6 sec: Frostbolt
and Ice Lance 20% more there) and adds a Splinter; at 15 the next Ice Lance unleashes the Crown Volley, 15 Icicles of
30% of spell power split among the enemies within 10 yards of its target. Options: SLOTS below.

Tuning (controlled test): the volley is the rune's payoff, 30% of spell power an Icicle (Avalanche 45%, Shatterpoint
30% more), about half the damage of most builds; the plan's rune scale lowered from 0.674 to 0.52 for it (Frostbolt's
1.188 kept). Best 4,888 on one target (Frost Shards / Permafrost / Refreeze), the pack's best 6,547 (Cone of Icicles /
Splintering Ice / Cold Front), near the first rework's 4,705 and 6,602. At 10% of spell power (Avalanche 16%,
Shatterpoint 75% more) the volley was 5 to 10% of the damage. Frost Shards first doubled every Icicle's Splinters on a
slowed enemy (always, Frost Shock's slow): now its own 2 Icicles add 2 each. The server's crown power is also half the
attack power when that is higher (a melee Hero's crown); this profile's spell power is higher.

Approximations: the pack 5 enemies close together (every cleave and the volley find them all); Hailstorm's Icicle at
the main target; health falls evenly over the fight (Brittle: below 35% for its last 35%); no roots (Frost Nova's
breaks on the first Icicle). Howling Blast and Icy Touch: their level 60 ranks via data.py, attack power based (their
own damage is small for a caster); Frost Shock's slow (and Cone of Cold's) counts for Frost Shards and Permafrost.
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 35, 'Splintered Crown', 'damage', 'healer'
SLOTS = [
    ['Howling Icicles', 'Icy Grasp', 'Frost Shards', 'Hailstorm', 'Cone of Icicles'],
    ['Glacial Spear', 'Splintering Ice', 'Permafrost', 'Deepening Frostbite', 'Brittle'],
    ['Avalanche', 'Shatterpoint', 'Frozen Field', 'Refreeze', 'Cold Front'],
]

# ---- the core ------------------------------------------------------------------------------------------------
ICICLE_SHARE, MAX_ICICLES, ICICLE_DELAY_S, TWIN_SPACING_S = 0.4, 5, 1.0, 0.2
LANCE_POWER, CROWN_SPLINTERS, VOLLEY_POWER = 0.25, 15, 0.3
FROSTBITE_S, FROSTBITE_BONUS = 6.0, 1.20
# ---- the options ---------------------------------------------------------------------------------------------
AREA_POWER, AREA_ICICLES, GRASP_POWER, SHARDS_POWER, HAILSTORM_POWER, HAILSTORM_S = 0.15, 5, 0.25, 0.25, 0.2, 1.0
SHARDS_SPLINTERS = 2
GLACIAL_SPEAR = 1.5
SPLINTERING_SHARE, SPLINTERING_TARGETS, SPLINTERING_ALONE = 0.5, 2, 1.3
PERMAFROST_S, PERMAFROST = 3.0, 1.25
FROSTBITE_STACKS, FROSTBITE_STACK_BONUS = 5, 0.1
BRITTLE, BRITTLE_BELOW = 1.5, 0.35
AVALANCHE_POWER, SHATTERPOINT = 0.45, 1.3
FIELD_S, FIELD_POWER = 6, 0.1
REFREEZE_SPLINTERS, COLD_FRONT_BOLTS, COLD_FRONT_S = 5, 2, 15.0
SLOW_S = 8.0                                        # Frost Shock's and Cone of Cold's own slows

FROSTBOLT, ICE_LANCE, CONE, BLIZZARD = D.rank_at(116), D.rank_at(30455), D.rank_at(120), D.rank_at(10)
BLIZZARD_TICK = D.row(BLIZZARD)[D.E['Trigger'] + 1]
FIRE_BLAST, ICY_TOUCH = D.rank_at(2136), D.rank_at(45477)
FROST_SHOCK, HOWLING_BLAST = D.rank_at(8056), D.rank_at(49184)
FORMATION_SPELL = {'Howling Icicles': 'Howling Blast', 'Icy Grasp': 'Icy Touch', 'Frost Shards': 'Frost Shock'}


def simulate(sim, picks):
    strategies = ['frostbolt', 'weave', 'ice lance'] + (['aoe'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    keys = ['A'] + ['T%d' % i for i in range(1, n)]
    sp = sim.p.spell_power
    st = sim.state
    st.update(frostbite={}, slowed={}, waiting=0, splinters=0, front=0)

    def health():
        return 1.0 - sim.t / sim.duration

    def bite(key):
        stacks, until = st['frostbite'].get(key, (0, -1.0))
        return stacks if until > sim.t + 1e-9 else 0

    def slowed(key):
        return st['slowed'].get(key, -1.0) > sim.t + 1e-9

    def bolt_bonus(key):
        stacks = bite(key)
        return FROSTBITE_BONUS + FROSTBITE_STACK_BONUS * (stacks - 1) if stacks else 1.0

    def icicle_strike(key, amount, volley=False, splinters=1):
        if pick(1, 'Permafrost') and slowed(key):
            amount *= PERMAFROST
        if pick(1, 'Brittle') and health() < BRITTLE_BELOW:
            amount *= BRITTLE
        if not volley and pick(1, 'Splintering Ice'):
            if pack:
                rune(sim, 'Ice Splinter', amount * SPLINTERING_SHARE, 'frost', targets=min(SPLINTERING_TARGETS, n - 1))
            else:
                amount *= SPLINTERING_ALONE
        rune(sim, 'Crown Volley' if volley else 'Icicle', amount, 'frost')
        stacks = bite(key)
        most = FROSTBITE_STACKS if pick(1, 'Deepening Frostbite') else 1
        st['frostbite'][key] = (min(most, stacks + 1), sim.t + FROSTBITE_S)
        if pick(1, 'Permafrost'):
            st['slowed'][key] = max(st['slowed'].get(key, -1.0), sim.t + PERMAFROST_S)
        if not volley:
            st['splinters'] = min(CROWN_SPLINTERS, st['splinters'] + splinters)

    def loosen(sim, key, icicle):
        st['waiting'] = max(0, st['waiting'] - 1)
        icicle_strike(key, icicle)

    def form(key, icicle, count):
        for i in range(count):
            if st['waiting'] < MAX_ICICLES:
                st['waiting'] += 1
                sim.at(ICICLE_DELAY_S + TWIN_SPACING_S * i, loosen, key, icicle)

    def field_tick(sim, left):
        for key in keys:
            rune(sim, 'Frozen Field', sp * FIELD_POWER, 'frost')
            st['slowed'][key] = max(st['slowed'].get(key, -1.0), sim.t + 1.5)
        if left > 1:
            sim.at(1.0, field_tick, left - 1)

    def volley():
        st['splinters'] = REFREEZE_SPLINTERS if pick(2, 'Refreeze') else 0
        shatter = pick(2, 'Shatterpoint')
        icicle = sp * (AVALANCHE_POWER if pick(2, 'Avalanche') else VOLLEY_POWER) * (SHATTERPOINT if shatter else 1.0)
        for i in range(CROWN_SPLINTERS):
            key = 'A' if shatter else keys[i % n]
            sim.at(0.05 * i, lambda s, k=key: icicle_strike(k, icicle, volley=True))
        if pick(2, 'Frozen Field'):
            sim.at(1.0, field_tick, FIELD_S)
        if pick(2, 'Cold Front'):
            st['front'] = COLD_FRONT_BOLTS
            sim.apply('Cold Front', COLD_FRONT_S)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def frostbolt(sim):
        amount = power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT))
        if rune_on:
            amount *= bolt_bonus('A')
        dealt = core(sim, 'Frostbolt', amount, 'frost')
        if rune_on:
            form('A', dealt * ICICLE_SHARE * (GLACIAL_SPEAR if pick(1, 'Glacial Spear') else 1.0), 1)

    def ice_lance(sim):
        amount = power(sim, D.effect(ICE_LANCE, 0), D.coefficient(ICE_LANCE))
        if rune_on:
            amount *= bolt_bonus('A')
        core(sim, 'Ice Lance', amount, 'frost')
        if not rune_on:
            return
        if st['splinters'] >= CROWN_SPLINTERS:
            volley()
        icicle = sp * LANCE_POWER * sim.spell_land()
        icicle_strike('A', icicle)
        sim.at(TWIN_SPACING_S, lambda s: icicle_strike('A', icicle))

    def area_icicles(name):
        if rune_on and pick(0, name):
            for key in keys[:AREA_ICICLES]:
                icicle_strike(key, sp * AREA_POWER * sim.spell_land())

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
        form('A', sp * GRASP_POWER * sim.spell_land(), 2)

    def frost_shock(sim):
        core(sim, 'Frost Shock', power(sim, D.effect(FROST_SHOCK, 0), D.coefficient(FROST_SHOCK)), 'frost')
        st['slowed']['A'] = max(st['slowed'].get('A', -1.0), sim.t + SLOW_S)
        icicle = sp * SHARDS_POWER * sim.spell_land()
        icicle_strike('A', icicle, splinters=SHARDS_SPLINTERS)
        sim.at(TWIN_SPACING_S, lambda s: icicle_strike('A', icicle, splinters=SHARDS_SPLINTERS))

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')

    def hail(sim, until):
        if sim.t > until + 1e-6:
            return
        icicle_strike('A', sp * HAILSTORM_POWER)
        sim.at(HAILSTORM_S, hail, until)

    def blizzard():
        tick = power(sim, D.effect(BLIZZARD_TICK, 0), D.coefficient(BLIZZARD_TICK))
        length = sim.hasted(D.duration(BLIZZARD))
        ticks = int(round(D.duration(BLIZZARD) / (D.amplitude(BLIZZARD, 1) / 1000.0)))
        sim.channel('Blizzard', D.duration(BLIZZARD), ticks, lambda s: core(s, 'Blizzard', tick, 'frost', targets=n))
        if rune_on and pick(0, 'Hailstorm'):
            sim.at(HAILSTORM_S, hail, sim.t + length)

    def frostbolt_cast():
        if st['front'] and sim.aura('Cold Front'):
            st['front'] -= 1
            if not st['front']:
                sim.remove('Cold Front')
            return 0.0
        return D.cast_time(FROSTBOLT)

    formation = [name for name in FORMATION_SPELL if rune_on and pick(0, name)]
    formation_use = {'Howling Icicles': ('Howling Blast', howling_blast, 8.0),
                     'Icy Grasp': ('Icy Touch', icy_touch, 6.0),
                     'Frost Shards': ('Frost Shock', frost_shock, D.cooldown(FROST_SHOCK) or 6.0)}

    def rotation(sim):
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if rune_on and st['splinters'] >= CROWN_SPLINTERS:
            return lambda: sim.use('Ice Lance', ice_lance)
        for name in formation:
            spell, effect, cooldown = formation_use[name]
            if sim.ready(spell):
                return lambda: sim.use(spell, effect, cooldown=cooldown)
        if rune_on and pick(0, 'Cone of Icicles') or strategy == 'aoe':
            if sim.ready('Cone of Cold'):
                return lambda: sim.use('Cone of Cold', cone, cooldown=D.cooldown(CONE))
        if strategy == 'aoe':
            return blizzard
        if strategy == 'weave' and not st.get('lanced'):
            st['lanced'] = True
            return lambda: sim.use('Ice Lance', ice_lance)
        if strategy == 'ice lance' and not sim.aura('Cold Front'):
            return lambda: sim.use('Ice Lance', ice_lance)

        def bolt():
            st['lanced'] = False
            sim.use('Frostbolt', frostbolt, cast=frostbolt_cast())
        return bolt

    sim.run(rotation)
