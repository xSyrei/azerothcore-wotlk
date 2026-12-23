"""Rune of the Scarlet Craving (68; the Nightmantle once): .agents/plans/nightmantle-rework; src/runes.cpp's "Scarlet
Craving" block (CRAVING_* and CLONE_* constants) holds the same numbers.

The rune: every combo point generator that lands gives a Craving, up to 5 (30 sec, renewed). Rupture spends them all
(2 at least) to call a Scarlet Clone behind its target for 3 sec a Craving, 3 at most (a 4th replaces the oldest).
Each clone repeats the Hero's ability hits (generators and finishers, never a swing) for 25% of what they dealt, as a
rune strike; while they stand the Hero's bleeds deal 15% more a clone.

The Hero (level 60, Subtlety): daggers in both hands (spectral_blade.py's weapon at 1.8 sec), from behind. Backstab (60
Energy), Hemorrhage (Open Veins and the pack's spare points: not modelled, Backstab only), Rupture (25 Energy, 3 ticks +
1 a combo point, 2 sec apart), Eviscerate (35 Energy), Slice and Dice (the baseline only). Every Rogue spell 30% more,
then 300% more (hero_tuning.h; the clones repeat the whole hit). Energy 10 a second, 100 most. Rotation: Backstab to 5
combo points; with the rune Rupture at 5 points when Cravings are 5 or more (Deep Craving: 8) or Rupture is about to
fall off, else Eviscerate; the baseline keeps Slice and Dice up and Rupture up.

Approximations: hits and procs are expected values; combo points and Energy deterministic. Clones repeat what is dealt
(after armor and crits): no armor, no crit, rune power on it. The pack: 5 enemies close together (Crimson Sweep finds
the 4 others). The enemy's health falls evenly over the fight (below 35% the last 35%). Unseen Blade's Backstab from
any side is a position the simulation does not model (it stands behind): only its 15 more Energy counts."""

import dataclasses

import data as D
from profiles import MELEE

RUNE, NAME, ROLE, PROFILE = 68, 'Scarlet Craving', 'damage', 'striker'
SLOTS = [
    ['Deep Craving', 'Hungering Strikes', 'Open Veins', 'Serrated Edge', 'Unseen Blade'],
    ['Twin Cravings', 'Lasting Clones', 'Blood Mirror', 'Crimson Sweep', 'Sanguine Pact'],
    ['Deep Gash', 'Crimson Fuel', 'Bursting Veins', 'Lingering Craving', 'Blood in the Water'],
]

_BARE = [(v - MELEE.attack_power / 14.0 * 3.3) * 1.8 / 3.3 + MELEE.attack_power / 14.0 * 1.8 for v in MELEE.weapon[:2]]
ROGUE = dataclasses.replace(MELEE, name=MELEE.name + ' (daggers)', weapon=(_BARE[0], _BARE[1], 1.8),
                            offhand=(_BARE[0], _BARE[1], 1.8))
DAGGER_NORMALIZED = 1.7
ROGUE_SHARE = 1.3 * 4.0         # hero_tuning.h: every Rogue ability 30% more, then 300% more

# ---- the rune's numbers --------------------------------------------------------------------------------------------
CRAVINGS, CRAVINGS_TO_CALL = 5, 2
CLONE_CRAVING_S, CLONES = 3.0, 3
CLONE_SHARE = 0.25              # a clone's repeat of an ability hit
CLONE_BLEED_MORE = 0.15         # bleeds more, a clone standing
# Slot 1
DEEP_CRAVINGS, DEEP_CLONE_CRAVING_S = 8, 2.0
HUNGERING_CRAVINGS = 2          # Backstab (and Mutilate)
OPEN_VEINS_MORE = 1             # a generator on an enemy bleeding from the Hero
SERRATED_SHARE, SERRATED_S = 0.3, 6.0
UNSEEN_BLADE_ENERGY = 15
# Slot 2
TWIN_AT, TWIN_TIME = 5, 2.0 / 3.0
LASTING_S = 4.0
BLOOD_MIRROR = 0.35
CRIMSON_SWEEP = 0.35
SANGUINE_PACT_MORE = 0.2
# Slot 3
DEEP_GASH = 1.3
CRIMSON_FUEL_ENERGY = 3
BURSTING_VEINS_AP = 1.0
LINGERING_CRAVINGS = 2
BLOOD_WATER_MORE, BLOOD_WATER_BELOW = 1.3, 0.35

# ---- the kit -------------------------------------------------------------------------------------------------------
BS, EVIS, SND, RUPTURE = D.rank_at(53), D.rank_at(2098), D.rank_at(5171), D.rank_at(1943)
ENERGY = {'Backstab': D.row(BS)[D.F['ManaCost']], 'Eviscerate': D.row(EVIS)[D.F['ManaCost']],
          'Slice and Dice': D.row(SND)[D.F['ManaCost']], 'Rupture': D.row(RUPTURE)[D.F['ManaCost']]}
SND_HASTE = D.effect(SND, 1) / 100.0
EVIS_PER_POINT = D._float(D.row(EVIS)[D.E['ComboPoints']])
EVIS_AP = 0.07
RUPTURE_AP = [0.0, 0.015, 0.024, 0.03, 0.03428571, 0.0375]     # a tick, by combo points (SpellEffects.cpp)
RUPTURE_BASE = D.effect(RUPTURE, 0)


def simulate(sim, picks):
    sim.p = ROGUE
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    n = sim.target.count
    others = n - 1
    ap = p.attack_power
    st.update(cp=0, snd_until=-1.0, rupture_until=-1.0, rupture=0, cravings=0, clones=[])
    sim.resource('energy', 100, 100, 10)
    cap = DEEP_CRAVINGS if pick(0, 'Deep Craving') else CRAVINGS
    per_craving = DEEP_CLONE_CRAVING_S if pick(0, 'Deep Craving') else CLONE_CRAVING_S
    share = BLOOD_MIRROR if pick(1, 'Blood Mirror') else CLONE_SHARE
    bleed_more = SANGUINE_PACT_MORE if pick(1, 'Sanguine Pact') else CLONE_BLEED_MORE

    def low():
        return 1.0 - sim.t / sim.duration < BLOOD_WATER_BELOW

    # ---- autos (never repeated) ----------------------------------------------------------------------------------
    def swing(sim, hand):
        w = p.weapon if hand == 'main' else p.offhand
        sim.hit('Auto attack', sim.weapon(hand) * (0.5 if hand == 'off' else 1.0), 'physical', 'auto')
        speed = 1.0 + (SND_HASTE if st['snd_until'] > sim.t else 0.0)
        sim.at(sim.hasted(w[2]) / speed, swing, hand)
    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- the clones ------------------------------------------------------------------------------------------------
    def live():
        kept = [c for c in st['clones'] if c > sim.t + 1e-9]
        for _ in range(len(st['clones']) - len(kept)):
            fade()
        st['clones'] = kept
        return kept

    def fade():
        if pick(2, 'Bursting Veins'):
            sim.hit('Bursting Veins', ap * BURSTING_VEINS_AP, 'physical', 'spell', rune=True, landed=1.0, crit=0.0)
        if pick(2, 'Lingering Craving'):
            gain(LINGERING_CRAVINGS)

    def repeated(dealt):
        for _ in live():
            sim.hit('Scarlet Clone', dealt * share, 'shadow', 'spell', rune=True, landed=1.0, crit=0.0)
            if others and pick(1, 'Crimson Sweep'):
                sim.hit('Scarlet Clone', dealt * share * CRIMSON_SWEEP, 'shadow', 'spell', targets=others,
                        rune=True, landed=1.0, crit=0.0)

    def bleeding():
        """What the clones (and the options) make of a bleed's tick now."""
        more = 1.0 + (len(live()) * bleed_more if rune else 0.0)
        if pick(2, 'Blood in the Water') and low():
            more *= BLOOD_WATER_MORE
        return more

    def call(cravings, target_s):
        count = 2 if pick(1, 'Twin Cravings') and cravings >= TWIN_AT else 1
        lasts = (cravings * per_craving + (LASTING_S if pick(1, 'Lasting Clones') else 0.0)) \
            * (TWIN_TIME if count == 2 else 1.0)
        for _ in range(count):
            live()
            if len(st['clones']) >= CLONES:
                st['clones'].sort()
                st['clones'].pop(0)
                fade()
            st['clones'].append(sim.t + lasts)

    def gain(count):
        if rune:
            st['cravings'] = min(cap, st['cravings'] + count)

    # ---- the kit ---------------------------------------------------------------------------------------------------
    def dagger():
        return sim.normalized('main', DAGGER_NORMALIZED)

    def backstab():
        cost = ENERGY['Backstab'] + (UNSEEN_BLADE_ENERGY if pick(0, 'Unseen Blade') else 0)
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            dealt = sim.hit('Backstab', (dagger() * D.effect(BS, 1) / 100.0 + D.effect(BS, 0)) * ROGUE_SHARE,
                            'physical', 'melee')
            st['cp'] = min(5, st['cp'] + 1)
            repeated(dealt)
            if rune:
                count = HUNGERING_CRAVINGS if pick(0, 'Hungering Strikes') else 1
                if pick(0, 'Open Veins') and st['rupture_until'] > sim.t:
                    count += OPEN_VEINS_MORE
                gain(count)
            if pick(0, 'Serrated Edge') and dealt > 0:
                total = dealt * SERRATED_SHARE
                for i in range(1, int(SERRATED_S) + 1):
                    sim.at(float(i), lambda s, a=total / SERRATED_S: s.hit('Serrated Edge', a * bleeding(),
                                                                           'physical', 'dot', rune=True))
            sim.use('Backstab', gcd=1.0)
        return go

    def finisher(name):
        if not sim.has('energy', ENERGY[name]):
            return None

        def go():
            sim.spend('energy', ENERGY[name])
            cp, st['cp'] = st['cp'], 0
            if name == 'Eviscerate':
                dealt = sim.hit('Eviscerate', (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * ap * cp)
                                * ROGUE_SHARE, 'physical', 'melee')
                repeated(dealt)
            elif name == 'Rupture':
                ticks = 3 + cp
                each = (RUPTURE_BASE + RUPTURE_AP[cp] * ap) * ROGUE_SHARE * (DEEP_GASH if pick(2, 'Deep Gash')
                                                                             else 1.0)

                st['rupture'] += 1              # a new Rupture replaces the one ticking

                def tick(s, a=each, which=st['rupture']):
                    if which != st['rupture']:
                        return
                    s.hit('Rupture', a * bleeding(), 'physical', 'dot')
                    if pick(2, 'Crimson Fuel'):
                        s.gain('energy', CRIMSON_FUEL_ENERGY)
                for i in range(1, ticks + 1):
                    sim.at(2.0 * i, tick)
                st['rupture_until'] = sim.t + 2.0 * ticks
                if rune and st['cravings'] >= CRAVINGS_TO_CALL:
                    cravings, st['cravings'] = st['cravings'], 0
                    call(cravings, 2.0 * ticks)
            else:
                st['snd_until'] = sim.t + 6.0 + (21.0 - 6.0) * cp / 5.0
            sim.use(name, gcd=1.0)
        return go

    def rotation(sim):
        t = sim.t
        if st['cp'] >= 5:
            if not rune and st['snd_until'] <= t + 2.0:
                return finisher('Slice and Dice')
            if st['rupture_until'] <= t + 1.0 or (rune and st['cravings'] >= min(cap, 5)):
                return finisher('Rupture')
            return finisher('Eviscerate')
        return backstab()

    sim.run(rotation)
