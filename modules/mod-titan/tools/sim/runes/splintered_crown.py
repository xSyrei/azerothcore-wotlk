"""Rune of the Splintered Crown (35), ranged spell damage: src/runes.cpp IcicleStrike (:7662), LoosenIcicle
(:7685), FormIcicle (:7714), CrownIceLance (:7750), CrownCone (:7774), CrownStrike (:7788), HailTick (:7812),
CrownBoltDamage (:7865); constants at runes.cpp:1540-1565; spell scripts spell_titan_rune_frostbolt_icicle (:13149,
AfterHit: the Frostbolt's damage dealt), spell_titan_rune_extended_hit (:13501 Ice Lance, :13505 Cone of Cold, :13513
Fire Blast; :13583 CrownBoltDamage in its OnHit), spell_titan_rune_blizzard_hit (:13691).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster. Level 60.

The kit (the same with and without the rune): the rune's ability (Frostbolt 25304: runes.cpp:2056) and the ones its
options name (:2463-2475): Ice Lance (30455, a Hero's first rank from 46: wildcard.cpp:840-848), Cone of Cold
(10161), Blizzard (10187, its ticks 42213) and Fire Blast (10199). Each rotation the trial picks (a good player's
best): Frostbolt the filler; Ice Lance the filler (Frostbolt only when Cold Front makes it instant); and in a pack
Cone of Cold on cooldown and Blizzard (with or without an Ice Lance after a full Gathering Blizzard). Fire Blast on
cooldown in each.

The rune: a direct Frostbolt hit forms an Icicle, 30% of the Frostbolt's damage dealt (crit and rune_power.cpp's 1.3
in it), loosed 1 sec later at it; Ice Lance looses 2 (20% of spell power each, 0.2 sec apart), Cone of Cold one at
each enemy it hit (15%), Blizzard one each 2 sec of its channel (20%); every Icicle leaves Frostbite (6 sec):
Frostbolt and Ice Lance 8% more there. CrownPower (:7649) is Frost spell power (no bonuses on the sheet).

Approximations and findings:
- Rune power doubles the Icicles (91221), the wound ticks (91225) and the splinters (91228); all three can crit.
- The Frostbolt Icicle takes a share of the Frostbolt's crit (its AfterHit damage) and then crits again itself.
- Pack: 5 enemies clumped within 6 yards; Splintering Ice, Frostfire Fracture and Whiteout find 2 others each;
  Hailstorm's Icicle goes to the one with the most health (all even: the main target). Cone of Cold hits all 5.
- Hailstorm: Blizzard's hasted channel (6.9 sec) gives 3 Icicles (6 with Hailstorm Crown), the timer counting from
  the channel's start.
- Cold Front (every third Icicle strike: splinters do not count) and Cold Snap: the next Frostbolt instant / 15%
  faster (91227 / 91811: cast time -100% / -15%, 5 / 6 sec).
- Not modelled: Runic Rime (Icy Touch: no such spell in the kit).
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 35, 'Splintered Crown', 'damage', 'healer'
SLOTS = [
    ['Glacial Spear', 'Twin Fangs', 'Frozen Volley', 'Hailstorm Crown', 'Splintering Ice'],
    ['Cold Snap', 'Brittle Impact', 'Gathering Blizzard', 'Frostfire Fracture', 'Runic Rime'],
    ['Deep Freeze', 'Glacial Wound', 'Permafrost', 'Whiteout', 'Cold Front'],
]

# runes.cpp:1549-1565
MAX_ICICLES, AFTERMATH_EVERY, GATHERING_STACKS = 5, 3, 4
ICICLE_DELAY_S, TWIN_SPACING_S, FRACTURE_EVERY_S = 1.0, 0.2, 8.0
HAILSTORM_S, HAILSTORM_CROWN_S = 2.0, 1.0
ICICLE_SHARE, GLACIAL_SPEAR = 0.3, 1.4
FROSTBITE_S, TWIN_WOUND_S, GLACIAL_WOUND_S, PERMAFROST_S = 6.0, 4.0, 6.0, 3.0
TWIN_POWER, TWIN_FANGS_POWER, TWIN_WOUND_POWER, GLACIAL_WOUND_POWER = 0.2, 0.25, 0.1, 0.2
FRONT_POWER, VOLLEY_POWER, BRITTLE_IMPACT, PERMAFROST = 0.15, 0.1, 1.3, 1.25
HAILSTORM_POWER, HAILSTORM_CROWN_POWER, WHITEOUT_SHARE, WHITEOUT_ALONE = 0.2, 0.15, 0.4, 1.2
FROSTBITE_BONUS, GATHERING_STEP, DEEP_FREEZE = 1.08, 0.05, 1.2
FRACTURE_POWER, SPLINTERING_SHARE = 0.25, 0.5
SPLINTERING_TARGETS, FROSTFIRE_TARGETS, WHITEOUT_TARGETS, CONE_ICICLES = 2, 2, 2, 5
COLD_FRONT_S, COLD_SNAP_S, COLD_SNAP_CAST, GATHERING_S = 5.0, 6.0, 0.85, 8.0      # Spell.dbc 91227 / 91811 / 91812

FROSTBOLT, ICE_LANCE, CONE, BLIZZARD = D.rank_at(116), D.rank_at(30455), D.rank_at(120), D.rank_at(10)
BLIZZARD_TICK = D.row(BLIZZARD)[D.E['Trigger'] + 1]                     # 42213
FIRE_BLAST = D.rank_at(2136)


def simulate(sim, picks):
    strategies = ['frostbolt', 'ice lance'] + (['aoe', 'aoe+lance'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    others = ['T%d' % i for i in range(1, n)]
    sp = sim.p.spell_power
    st = sim.state
    st.update(frostbite={}, permafrost={}, waiting=0, attacks=0, fracture_at=-99.0, gathering=0, gathering_until=0.0)
    wound = RuneDot(sim, 'Frost Wound', 'frost')

    def bitten(key):
        return st['frostbite'].get(key, -1) > sim.t + 1e-9

    def icicle_strike(key, amount, frostbolt=False, source='Icicle'):
        if pick(2, 'Deep Freeze') and bitten(key):
            amount *= DEEP_FREEZE
        if frostbolt and st['permafrost'].get(key, -1) > sim.t + 1e-9:
            st['permafrost'].pop(key)
            amount *= PERMAFROST
        rune(sim, source, amount, 'frost')
        st['frostbite'][key] = sim.t + FROSTBITE_S
        if pick(2, 'Cold Front'):
            st['attacks'] += 1
            if st['attacks'] >= AFTERMATH_EVERY:
                st['attacks'] = 0
                sim.apply('Cold Front', COLD_FRONT_S)

    def loosen(sim, key, icicle):
        st['waiting'] = max(0, st['waiting'] - 1)
        if pick(0, 'Splintering Ice') and pack:
            rune(sim, 'Ice Splinter', icicle * SPLINTERING_SHARE, 'frost', targets=min(SPLINTERING_TARGETS, n - 1))
        icicle_strike(key, icicle, frostbolt=True)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def frostbolt(sim):
        amount = power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT))
        if rune_on and bitten('A'):
            amount *= FROSTBITE_BONUS
        dealt = core(sim, 'Frostbolt', amount, 'frost')
        if rune_on and st['waiting'] < MAX_ICICLES:
            st['waiting'] += 1
            icicle = dealt * ICICLE_SHARE * (GLACIAL_SPEAR if pick(0, 'Glacial Spear') else 1.0)
            sim.at(ICICLE_DELAY_S, loosen, 'A', icicle)

    def ice_lance(sim):
        amount = power(sim, D.effect(ICE_LANCE, 0), D.coefficient(ICE_LANCE))
        if rune_on:
            if bitten('A'):
                amount *= FROSTBITE_BONUS
            if st['gathering_until'] > sim.t:
                amount *= 1.0 + GATHERING_STEP * st['gathering']
            st['gathering'], st['gathering_until'] = 0, 0.0
        core(sim, 'Ice Lance', amount, 'frost')
        if not rune_on:
            return
        icicle = sp * (TWIN_FANGS_POWER if pick(0, 'Twin Fangs') else TWIN_POWER) * sim.spell_land()
        icicle_strike('A', icicle)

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
        for key in (['A'] + others)[:CONE_ICICLES]:
            icicle = sp * (VOLLEY_POWER if volley else FRONT_POWER) * sim.spell_land()
            if pick(1, 'Brittle Impact') and bitten(key):
                icicle *= BRITTLE_IMPACT
            icicle_strike(key, icicle)
            if volley:
                icicle_strike(key, icicle)
            if pick(2, 'Permafrost'):
                st['permafrost'][key] = sim.t + PERMAFROST_S

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')
        if (rune_on and pick(1, 'Frostfire Fracture') and bitten('A')
                and sim.t - st['fracture_at'] >= FRACTURE_EVERY_S):
            st['fracture_at'] = sim.t
            icicle = sp * FRACTURE_POWER * sim.spell_land()
            icicle_strike('A', icicle)
            for key in others[:FROSTFIRE_TARGETS]:
                icicle_strike(key, icicle)

    def hail(sim, until):
        if sim.t > until + 1e-6:
            return
        crown = pick(0, 'Hailstorm Crown')
        icicle = sp * (HAILSTORM_CROWN_POWER if crown else HAILSTORM_POWER)
        if pick(2, 'Whiteout'):
            if pack:
                rune(sim, 'Ice Splinter', icicle * WHITEOUT_SHARE, 'frost', targets=min(WHITEOUT_TARGETS, n - 1))
            else:
                icicle *= WHITEOUT_ALONE
        icicle_strike('A', icicle)
        if pick(1, 'Gathering Blizzard'):
            have = st['gathering'] if st['gathering_until'] > sim.t else 0
            st['gathering'] = min(GATHERING_STACKS, have + 1)
            st['gathering_until'] = sim.t + GATHERING_S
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
        if strategy in ('aoe', 'aoe+lance'):
            if sim.ready('Cone of Cold'):
                return lambda: sim.use('Cone of Cold', cone, cooldown=D.cooldown(CONE))
            if strategy == 'aoe+lance' and st['gathering'] >= GATHERING_STACKS and st['gathering_until'] > sim.t:
                return lambda: sim.use('Ice Lance', ice_lance)
            return blizzard
        if strategy == 'ice lance' and not sim.aura('Cold Front'):
            return lambda: sim.use('Ice Lance', ice_lance)
        return lambda: sim.use('Frostbolt', frostbolt, cast=frostbolt_cast())

    sim.run(rotation)
