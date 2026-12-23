"""Rune of the Scarlet Craving (68; the Nightmantle once, its Cravings and Scarlet Clones gone): src/runes.cpp's
"Scarlet Craving" block (BLEED_MORE and the options' constants) holds the same numbers.

The rune: each different bleed of the Hero's on an enemy (Rupture, Serrated Edge's, Lacerate's, each Bloody poison:
one each, whatever its stacks) makes their bleeds on it deal 15% more. Shadow Dance becomes Bloody Dosage (1 min,
10 sec): the poisons they apply land as bleeds, Physical (the Bloody poisons, their poison's rank copied): Deadly
Poison's doses bleed as its own would (a tick every 3 sec, 12 sec, 5 doses; the poison's doses on the enemy join them
as the first lands); Instant Poison's hit bleeds over 4 sec.

The Hero (level 60): daggers in both hands (spectral_blade.py's weapon at 1.8 sec), from behind, Instant Poison VI on
the main hand, Deadly Poison V on the off hand (venomweaver.py's numbers: Instant 8.53 a minute, Deadly 30% a hit).
Backstab (60 Energy), Rupture (25 Energy, 3 ticks + 1 a combo point, 2 sec apart), Eviscerate (35 Energy); no Slice
and Dice (10 Energy a second keeps only Rupture up). Every Rogue spell, the poisons and their Bloody copies too, 30%
more, then 300% more (hero_tuning.h).
Energy 10 a second, 100 most. Rotation: at 5 points Rupture when it is about to fall off, else Eviscerate; Backstab
to 5 points; Bloody Dosage on cooldown.

Approximations: hits and procs are expected values; combo points and Energy deterministic. One target: the pack
changes nothing (the rune's bleeds are on the one enemy the Hero strikes). The enemy's health falls evenly over the
fight (below 35% the last 35%). A bleed's bonus is read as it ticks."""

import dataclasses

import data as D
from profiles import MELEE

RUNE, NAME, ROLE, PROFILE = 68, 'Scarlet Craving', 'damage', 'striker'
SLOTS = [
    ['Serrated Edge', 'Lacerate', 'Deep Gash', 'Open Veins', 'Crimson Fuel'],
    ['Lingering Dosage', 'Quickened Dosage', 'Virulent Blood', 'Sanguine Toxin', 'Hemorrhagic Fever'],
    ['Sanguine Pact', 'Blood in the Water', 'Bursting Veins', 'Red Harvest', 'Blood Frenzy'],
]

_BARE = [(v - MELEE.attack_power / 14.0 * 3.3) * 1.8 / 3.3 + MELEE.attack_power / 14.0 * 1.8 for v in MELEE.weapon[:2]]
ROGUE = dataclasses.replace(MELEE, name=MELEE.name + ' (daggers)', weapon=(_BARE[0], _BARE[1], 1.8),
                            offhand=(_BARE[0], _BARE[1], 1.8))
DAGGER_NORMALIZED = 1.7
ROGUE_SHARE = 1.3 * 4.0         # hero_tuning.h: every Rogue ability 30% more, then 300% more

# ---- the rune's numbers --------------------------------------------------------------------------------------------
BLEED_MORE = 0.15
DOSAGE_S, DOSAGE_EVERY = 10.0, 60.0
BLOODY_INSTANT_S = 4.0
# Slot 1
SERRATED_SHARE, LACERATE_SHARE, BLEED_S = 0.3, 0.3, 6.0
DEEP_GASH = 1.3
OPEN_VEINS_MORE = 0.05
CRIMSON_FUEL_ENERGY = 3
# Slot 2
LINGERING_S, QUICKENED_EVERY = 15.0, 40.0
VIRULENT_BLOOD = 1.3
SANGUINE_TOXIN = 2
HEMORRHAGIC_FEVER = 1.2
# Slot 3
SANGUINE_PACT_MORE = 0.2
BLOOD_WATER_MORE, BLOOD_WATER_BELOW = 1.3, 0.35
BURSTING_VEINS_MORE = 0.1
RED_HARVEST_AP = 0.5
BLOOD_FRENZY_MORE = 0.1

# ---- the kit -------------------------------------------------------------------------------------------------------
BS, EVIS, SND, RUPTURE = D.rank_at(53), D.rank_at(2098), D.rank_at(5171), D.rank_at(1943)
INSTANT, DEADLY = D.rank_at(8680), D.rank_at(2818)
ENERGY = {'Backstab': D.row(BS)[D.F['ManaCost']], 'Eviscerate': D.row(EVIS)[D.F['ManaCost']],
          'Slice and Dice': D.row(SND)[D.F['ManaCost']], 'Rupture': D.row(RUPTURE)[D.F['ManaCost']]}
SND_HASTE = D.effect(SND, 1) / 100.0
EVIS_PER_POINT = D._float(D.row(EVIS)[D.E['ComboPoints']])
EVIS_AP = 0.07
RUPTURE_AP = [0.0, 0.015, 0.024, 0.03, 0.03428571, 0.0375]     # a tick, by combo points (SpellEffects.cpp)
RUPTURE_BASE = D.effect(RUPTURE, 0)
INSTANT_HIT, INSTANT_AP, INSTANT_PPM = D.effect(INSTANT, 0), 0.10, 8.53
DEADLY_TICK, DEADLY_AP, DEADLY_CHANCE, DEADLY_DOSES = D.effect(DEADLY, 0), 0.03, 0.30, 5
DEADLY_S, DEADLY_PERIOD = D.duration(DEADLY), 3.0


def simulate(sim, picks):
    sim.p = ROGUE
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    ap = p.attack_power
    # Each bleed's end (the enemy's own: Rupture, Serrated Edge, Lacerate, the Bloody poisons); Deadly Poison's doses
    # (the poison, and the Bloody one).
    st.update(cp=0, snd_until=-1.0, dosage_until=-1.0, ends={}, doses=0.0, deadly_until=-1.0, bloody_doses=0.0,
              bloody_deadly_until=-1.0, rupture=0)
    sim.resource('energy', 100, 100, 10)
    dosage_s = LINGERING_S if pick(1, 'Lingering Dosage') else DOSAGE_S
    dosage_every = QUICKENED_EVERY if pick(1, 'Quickened Dosage') else DOSAGE_EVERY
    per_bleed = SANGUINE_PACT_MORE if pick(2, 'Sanguine Pact') else BLEED_MORE

    def low():
        return 1.0 - sim.t / sim.duration < BLOOD_WATER_BELOW

    def dosed():
        return rune and sim.t < st['dosage_until']

    def bleeds():
        count = 0
        for name, end in st['ends'].items():
            if end > sim.t + 1e-9:
                count += SANGUINE_TOXIN if pick(1, 'Sanguine Toxin') and name.startswith('Bloody') else 1
        return count

    def bleed_more(name):
        """What a bleed of the Hero's deals more as it ticks."""
        if not rune:
            return 1.0
        count = bleeds()
        more = 1.0 + count * per_bleed
        if name == 'Rupture':
            more *= (DEEP_GASH if pick(0, 'Deep Gash') else 1.0) \
                * (1.0 + count * BLOOD_FRENZY_MORE if pick(2, 'Blood Frenzy') else 1.0)
        if name.startswith('Bloody') and pick(1, 'Virulent Blood'):
            more *= VIRULENT_BLOOD
        if pick(1, 'Hemorrhagic Fever') and dosed():
            more *= HEMORRHAGIC_FEVER
        if pick(2, 'Blood in the Water') and low():
            more *= BLOOD_WATER_MORE
        return more

    def lay(name, total, seconds, rune_bleed=False):
        """A bleed of total over seconds, a tick a second (renewed: what is left kept)."""
        st['ends'][name] = sim.t + seconds
        each = total / seconds
        for i in range(1, int(seconds) + 1):
            sim.at(float(i), lambda s, a=each: s.hit(name, a * bleed_more(name), 'physical', 'dot', rune=rune_bleed))

    # ---- poisons ---------------------------------------------------------------------------------------------------
    def instant(sim, chance):
        hit = (INSTANT_HIT + INSTANT_AP * ap) * ROGUE_SHARE * chance * sim.spell_land()
        if dosed():
            lay('Bloody Instant Poison', hit, BLOODY_INSTANT_S)
        else:
            sim.hit('Instant Poison', hit, 'nature', 'spell', landed=1.0)

    def deadly(sim, chance):
        land = chance * sim.spell_land()
        if dosed():
            # Deadly Poison changes over: its doses join the Bloody one's.
            st['bloody_doses'] = min(DEADLY_DOSES, st['bloody_doses'] + land + st['doses'])
            st['doses'], st['deadly_until'] = 0.0, -1.0
            st['bloody_deadly_until'] = st['ends']['Bloody Deadly Poison'] = sim.t + DEADLY_S
        else:
            st['doses'] = min(DEADLY_DOSES, st['doses'] + land)
            st['deadly_until'] = sim.t + DEADLY_S

    def deadly_tick(sim):
        each = (DEADLY_TICK + DEADLY_AP * ap) * ROGUE_SHARE
        if st['deadly_until'] > sim.t:
            sim.hit('Deadly Poison', each * st['doses'], 'nature', 'dot')
        else:
            st['doses'] = 0.0
        if st['bloody_deadly_until'] > sim.t:
            sim.hit('Bloody Deadly Poison', each * st['bloody_doses'] * bleed_more('Bloody Deadly Poison'),
                    'physical', 'dot')
        else:
            st['bloody_doses'] = 0.0
    sim.every(DEADLY_PERIOD, deadly_tick)

    def proc(sim, hand, landed):
        if hand == 'main':
            instant(sim, min(1.0, INSTANT_PPM * p.weapon[2] / 60.0) * landed)
        else:
            deadly(sim, DEADLY_CHANCE * landed)

    # ---- autos -----------------------------------------------------------------------------------------------------
    def swing(sim, hand):
        w = p.weapon if hand == 'main' else p.offhand
        sim.hit('Auto attack', sim.weapon(hand) * (0.5 if hand == 'off' else 1.0), 'physical', 'auto')
        proc(sim, hand, sim.melee_land(False))
        speed = 1.0 + (SND_HASTE if st['snd_until'] > sim.t else 0.0)
        sim.at(sim.hasted(w[2]) / speed, swing, hand)
    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- Bloody Dosage ---------------------------------------------------------------------------------------------
    def dosage(sim):
        st['dosage_until'] = sim.t + dosage_s
        if pick(2, 'Red Harvest'):
            sim.at(dosage_s, lambda s: s.hit('Red Harvest', ap * RED_HARVEST_AP * bleeds(), 'physical', 'spell',
                                             rune=True, landed=1.0, crit=0.0))
    if rune:
        sim.every(dosage_every, dosage, first=0.5)

    # ---- the kit ---------------------------------------------------------------------------------------------------
    def backstab():
        if not sim.has('energy', ENERGY['Backstab']):
            return None

        def go():
            sim.spend('energy', ENERGY['Backstab'])
            more = 1.0 + bleeds() * OPEN_VEINS_MORE if pick(0, 'Open Veins') else 1.0
            base = sim.normalized('main', DAGGER_NORMALIZED) * D.effect(BS, 1) / 100.0 + D.effect(BS, 0)
            dealt = sim.hit('Backstab', base * ROGUE_SHARE * more, 'physical', 'melee')
            st['cp'] = min(5, st['cp'] + 1)
            proc(sim, 'main', sim.melee_land(True))
            if pick(0, 'Serrated Edge') and dealt > 0:
                lay('Serrated Edge', dealt * SERRATED_SHARE, BLEED_S, rune_bleed=True)
            sim.use('Backstab', gcd=1.0)
        return go

    def finisher(name):
        if not sim.has('energy', ENERGY[name]):
            return None

        def go():
            sim.spend('energy', ENERGY[name])
            cp, st['cp'] = st['cp'], 0
            if name == 'Eviscerate':
                more = 1.0 + bleeds() * BURSTING_VEINS_MORE if pick(2, 'Bursting Veins') else 1.0
                dealt = sim.hit('Eviscerate', (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * ap * cp)
                                * ROGUE_SHARE * more, 'physical', 'melee')
                if pick(0, 'Lacerate') and dealt > 0:
                    lay('Lacerate', dealt * LACERATE_SHARE, BLEED_S, rune_bleed=True)
            elif name == 'Rupture':
                ticks = 3 + cp
                each = (RUPTURE_BASE + RUPTURE_AP[cp] * ap) * ROGUE_SHARE
                st['rupture'] += 1              # a new Rupture replaces the one ticking

                def tick(s, which=st['rupture']):
                    if which != st['rupture']:
                        return
                    s.hit('Rupture', each * bleed_more('Rupture'), 'physical', 'dot')
                    if pick(0, 'Crimson Fuel'):
                        s.gain('energy', CRIMSON_FUEL_ENERGY)
                for i in range(1, ticks + 1):
                    sim.at(2.0 * i, tick)
                st['ends']['Rupture'] = sim.t + 2.0 * ticks
            else:
                st['snd_until'] = sim.t + 6.0 + (21.0 - 6.0) * cp / 5.0
            sim.use(name, gcd=1.0)
        return go

    def rotation(sim):
        t = sim.t
        if st['cp'] >= 5:
            if st['ends'].get('Rupture', -1.0) <= t + 1.0:
                return finisher('Rupture')
            return finisher('Eviscerate')
        return backstab()

    sim.run(rotation)
