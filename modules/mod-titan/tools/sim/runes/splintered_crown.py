"""Rune of the Splintered Crown (35), ranged spell damage, single target (its rework:
.agents/plans/rune-rework/35_SplinteredCrown.md): src/runes.cpp IcicleStrike (:7841), LoosenIcicle (:7879),
FormIcicle (:7915), CrownIceLance (:7956), CrownCone (:7992), HailTick (:8042), CrownBoltDamage (:8083); constants at
runes.cpp:1568-1597; spell scripts spell_titan_rune_frostbolt_icicle, spell_titan_rune_extended_hit,
spell_titan_rune_blizzard_hit. Deep Freeze and Cold Front count every Icicle strike, on any enemy (IcicleStrike).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Frostbolt (25304), Fire Blast (10199) on cooldown, Ice Lance (30455, a Hero's
first rank from 46), Cone of Cold (10161), Blizzard (10187). Rotations by trial: Frostbolt filler; Frostbolt with
Ice Lance woven (after each Frostbolt, or when an option asks); Ice Lance filler; in a pack Cone of Cold on
cooldown and Blizzard (with Ice Lance after a full Gathering Blizzard).

The rune (its rework's numbers): a Frostbolt that hits forms an Icicle; 1 sec later it flies at that enemy for 40%
of the Frostbolt's damage (was 30%). Ice Lance looses 2 Icicles (25% of spell power each, was 20%); Cone of Cold one
at each enemy hit (15%); Blizzard one each 2 sec (20%). Frostbite (6 sec): Frostbolt and Ice Lance 20% more there
(was 8%). Options: SLOTS below; "alone" = no other enemy within 8 yards of the target.
(BOLT_ICICLES 2 was tried: 5,535 on one target, far over the band.)

Approximations: the pack 5 enemies within 6 yards (every cleave finds 2); Hailstorm's Icicle at the main target;
Icy Touch (Runic Rime, AP-based: its own damage is small) is cast at its level 60 rank via data.py.
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 35, 'Splintered Crown', 'damage', 'healer'
SLOTS = [
    ['Glacial Spear', 'Twin Fangs', 'Frozen Volley', 'Hailstorm Crown', 'Splintering Ice'],
    ['Cold Snap', 'Brittle Impact', 'Gathering Blizzard', 'Frostfire Fracture', 'Runic Rime'],
    ['Deep Freeze', 'Glacial Wound', 'Permafrost', 'Whiteout', 'Cold Front'],
]

# ---- the core (rework) ---------------------------------------------------------------------------------------
BOLT_ICICLES, ICICLE_SHARE = 1, 0.4
MAX_ICICLES, ICICLE_DELAY_S, TWIN_SPACING_S = 5, 1.0, 0.2
TWIN_POWER, FRONT_POWER, HAILSTORM_POWER, HAILSTORM_S = 0.25, 0.15, 0.2, 2.0
FROSTBITE_S, FROSTBITE_BONUS = 6.0, 1.20
# ---- the options ---------------------------------------------------------------------------------------------
GLACIAL_SPEAR = 1.35
TWIN_FANGS_POWER, TWIN_WOUND_POWER, TWIN_WOUND_S = 0.35, 0.2, 4.0
VOLLEY_ICICLES, VOLLEY_POWER, VOLLEY_ALONE_EVERY = 2, 0.15, 3      # alone: every third Frostbolt one more Icicle
HAILSTORM_CROWN_S, HAILSTORM_CROWN_POWER, HAILSTORM_ALONE = 1.0, 0.15, 1.25
SPLINTERING_SHARE, SPLINTERING_TARGETS, SPLINTERING_ALONE = 0.5, 2, 1.3
COLD_SNAP_CAST, COLD_SNAP_S = 0.75, 6.0
BRITTLE_S, BRITTLE_CONE, BRITTLE_BOLT = 6.0, 1.3, 1.25
GATHERING_STEP, GATHERING_STACKS, GATHERING_S = 0.0, 3, 8.0     # an Icicle a stack on the next Ice Lance
FRACTURE_POWER, FRACTURE_TARGETS, FRACTURE_EVERY_S = 0.6, 2, 8.0
RIME_BOLTS, RIME_S, RIME_SHARE = 2, 10.0, 0.7
DEEP_FREEZE_EVERY, DEEP_FREEZE_BOLT = 5, 1.4                     # every fifth Icicle: the next Frostbolt 40% more
GLACIAL_WOUND_POWER, GLACIAL_WOUND_S = 0.55, 6.0
PERMAFROST_S, PERMAFROST = 3.0, 1.4
WHITEOUT_SHARE, WHITEOUT_TARGETS, WHITEOUT_ALONE = 0.4, 2, 1.3
COLD_FRONT_EVERY, COLD_FRONT_S = 6, 5.0

FROSTBOLT, ICE_LANCE, CONE, BLIZZARD = D.rank_at(116), D.rank_at(30455), D.rank_at(120), D.rank_at(10)
BLIZZARD_TICK = D.row(BLIZZARD)[D.E['Trigger'] + 1]
FIRE_BLAST, ICY_TOUCH = D.rank_at(2136), D.rank_at(45477)


def simulate(sim, picks):
    strategies = ['frostbolt', 'ice lance'] + (['aoe', 'aoe+lance'] if sim.target.count > 1 else [])
    if picks is not None:
        strategies.insert(1, 'weave')
        strategies.insert(2, 'frostbolt+cone')
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    alone = not pack
    others = ['T%d' % i for i in range(1, n)]
    sp = sim.p.spell_power
    st = sim.state
    st.update(frostbite={}, slowed={}, waiting=0, strikes=0, freeze=0, fracture_at=-99.0, gathering=0,
              gathering_until=0.0, bolts=0, rime=0, rime_until=0.0, deep=False, crown=[], lanced=False)
    wound = RuneDot(sim, 'Frost Wound', 'frost')

    def bitten(key):
        return st['frostbite'].get(key, -1) > sim.t + 1e-9

    def icicle_strike(key, amount, frostbolt=False, source='Icicle', gather=False):
        if frostbolt and pick(2, 'Permafrost') and st['slowed'].get(key, -1) > sim.t + 1e-9:
            amount *= PERMAFROST
        rune(sim, source, amount, 'frost')
        st['frostbite'][key] = sim.t + FROSTBITE_S
        if pick(2, 'Permafrost'):
            st['slowed'][key] = sim.t + PERMAFROST_S
        if pick(1, 'Gathering Blizzard') and gather:
            have = st['gathering'] if st['gathering_until'] > sim.t else 0
            st['gathering'] = min(GATHERING_STACKS, have + 1)
            st['gathering_until'] = sim.t + GATHERING_S
        if pick(2, 'Deep Freeze'):
            st['freeze'] += 1
            if st['freeze'] >= DEEP_FREEZE_EVERY:
                st['freeze'] = 0
                st['deep'] = True
        if pick(2, 'Cold Front'):
            st['strikes'] += 1
            if st['strikes'] >= COLD_FRONT_EVERY:
                st['strikes'] = 0
                sim.apply('Cold Front', COLD_FRONT_S)

    def loosen(sim, key, icicle):
        st['waiting'] = max(0, st['waiting'] - 1)
        if pick(0, 'Splintering Ice'):
            if pack:
                rune(sim, 'Ice Splinter', icicle * SPLINTERING_SHARE, 'frost', targets=min(SPLINTERING_TARGETS, n - 1))
            else:
                icicle *= SPLINTERING_ALONE
        if pick(0, 'Hailstorm Crown') and alone:
            icicle *= HAILSTORM_ALONE
        if pick(2, 'Whiteout') and alone:
            icicle *= WHITEOUT_ALONE
        icicle_strike(key, icicle, frostbolt=True, gather=True)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def frostbolt(sim):
        amount = power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT))
        if rune_on:
            if bitten('A'):
                amount *= FROSTBITE_BONUS
            if st['deep']:
                st['deep'] = False
                amount *= DEEP_FREEZE_BOLT
            if pick(1, 'Brittle Impact') and bitten('A'):
                amount *= BRITTLE_BOLT
        dealt = core(sim, 'Frostbolt', amount, 'frost')
        if not rune_on:
            return
        count = BOLT_ICICLES
        st['bolts'] += 1
        if pick(0, 'Frozen Volley') and alone and st['bolts'] % VOLLEY_ALONE_EVERY == 0:
            count += 1
        icicle = dealt * ICICLE_SHARE * (GLACIAL_SPEAR if pick(0, 'Glacial Spear') else 1.0)
        extra = []
        if pick(1, 'Runic Rime') and st['rime'] and st['rime_until'] > sim.t:
            st['rime'] -= 1
            extra = [icicle * RIME_SHARE]
        for i, amount in enumerate([icicle] * count + extra):
            if st['waiting'] < MAX_ICICLES:
                st['waiting'] += 1
                sim.at(ICICLE_DELAY_S + TWIN_SPACING_S * i, loosen, 'A', amount)

    def ice_lance(sim):
        amount = power(sim, D.effect(ICE_LANCE, 0), D.coefficient(ICE_LANCE))
        if rune_on:
            if bitten('A'):
                amount *= FROSTBITE_BONUS
        core(sim, 'Ice Lance', amount, 'frost')
        if not rune_on:
            return
        icicle = sp * (TWIN_FANGS_POWER if pick(0, 'Twin Fangs') else TWIN_POWER) * sim.spell_land()
        gathered = 0
        if pick(1, 'Gathering Blizzard') and st['gathering_until'] > sim.t:
            gathered = st['gathering']
        st['gathering'], st['gathering_until'] = 0, 0.0
        icicle_strike('A', icicle)
        for i in range(gathered):
            sim.at(TWIN_SPACING_S * (i + 2), lambda s: icicle_strike('A', icicle))

        def second(sim):
            icicle_strike('A', icicle)
            if pick(0, 'Twin Fangs'):
                wound.add('A', sp * TWIN_WOUND_POWER, TWIN_WOUND_S)
            if pick(2, 'Glacial Wound'):
                wound.add('A', sp * GLACIAL_WOUND_POWER, GLACIAL_WOUND_S)
            if pick(1, 'Cold Snap'):
                sim.apply('Cold Snap', COLD_SNAP_S)
        sim.at(TWIN_SPACING_S, second)

    def cone(sim):
        core(sim, 'Cone of Cold', power(sim, D.effect(CONE, 1), D.coefficient(CONE)), 'frost', targets=n)
        if not rune_on:
            return
        volley = pick(0, 'Frozen Volley')
        for key in (['A'] + others)[:5]:
            icicle = sp * (VOLLEY_POWER if volley else FRONT_POWER) * sim.spell_land()
            if pick(1, 'Brittle Impact') and bitten(key):
                icicle *= BRITTLE_CONE
            for _ in range(VOLLEY_ICICLES if volley else 1):
                if pick(2, 'Whiteout') and pack:
                    rune(sim, 'Ice Splinter', icicle * WHITEOUT_SHARE, 'frost', targets=min(WHITEOUT_TARGETS, n - 1))
                icicle_strike(key, icicle)

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')
        if (rune_on and pick(1, 'Frostfire Fracture') and bitten('A')
                and sim.t - st['fracture_at'] >= FRACTURE_EVERY_S):
            st['fracture_at'] = sim.t
            icicle = sp * FRACTURE_POWER * sim.spell_land()
            icicle_strike('A', icicle)
            for key in others[:FRACTURE_TARGETS]:
                icicle_strike(key, icicle)

    def icy_touch(sim):
        core(sim, 'Icy Touch', D.effect(ICY_TOUCH, 0) + 0.1 * sim.p.attack_power, 'frost')
        st['rime'], st['rime_until'] = RIME_BOLTS, sim.t + RIME_S

    def hail(sim, until):
        if sim.t > until + 1e-6:
            return
        crown = pick(0, 'Hailstorm Crown')
        icicle = sp * (HAILSTORM_CROWN_POWER if crown else HAILSTORM_POWER)
        if pick(2, 'Whiteout') and pack:
            rune(sim, 'Ice Splinter', icicle * WHITEOUT_SHARE, 'frost', targets=min(WHITEOUT_TARGETS, n - 1))
        icicle_strike('A', icicle, gather=True)
        sim.at(HAILSTORM_CROWN_S if crown else HAILSTORM_S, hail, until)

    def blizzard():
        tick = power(sim, D.effect(BLIZZARD_TICK, 0), D.coefficient(BLIZZARD_TICK))
        length = sim.hasted(D.duration(BLIZZARD))
        ticks = int(round(D.duration(BLIZZARD) / (D.amplitude(BLIZZARD, 1) / 1000.0)))
        sim.channel('Blizzard', D.duration(BLIZZARD), ticks, lambda s: core(s, 'Blizzard', tick, 'frost', targets=n))
        if rune_on:
            sim.at(HAILSTORM_CROWN_S if pick(0, 'Hailstorm Crown') else HAILSTORM_S, hail, sim.t + length)

    def frostbolt_cast():
        if sim.aura('Cold Front'):
            sim.remove('Cold Front')
            return 0.0
        cast = D.cast_time(FROSTBOLT)
        if sim.aura('Cold Snap'):
            sim.remove('Cold Snap')
            cast *= COLD_SNAP_CAST
        return cast

    def rotation(sim):
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if pick(1, 'Runic Rime') and not (st['rime'] and st['rime_until'] > sim.t):
            return lambda: sim.use('Icy Touch', icy_touch)
        if strategy in ('aoe', 'aoe+lance'):
            if sim.ready('Cone of Cold'):
                return lambda: sim.use('Cone of Cold', cone, cooldown=D.cooldown(CONE))
            if strategy == 'aoe+lance' and st['gathering'] >= GATHERING_STACKS and st['gathering_until'] > sim.t:
                return lambda: sim.use('Ice Lance', ice_lance)
            return blizzard
        if strategy == 'frostbolt+cone' and sim.ready('Cone of Cold'):
            return lambda: sim.use('Cone of Cold', cone, cooldown=D.cooldown(CONE))
        if strategy == 'weave':
            # Ice Lance after each Frostbolt (Gathering Blizzard: once it is full)
            want = (st['gathering'] >= GATHERING_STACKS and st['gathering_until'] > sim.t) \
                if pick(1, 'Gathering Blizzard') else st['lanced'] is False
            if want and not sim.aura('Cold Front'):
                st['lanced'] = True
                return lambda: sim.use('Ice Lance', ice_lance)
        if strategy == 'ice lance' and not sim.aura('Cold Front'):
            return lambda: sim.use('Ice Lance', ice_lance)

        def bolt():
            st['lanced'] = False
            sim.use('Frostbolt', frostbolt, cast=frostbolt_cast())
        return bolt

    sim.run(rotation)
