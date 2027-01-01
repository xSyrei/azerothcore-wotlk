"""Rune of the Venomweaver (67), new rune: prototype for .agents/plans/rune-rework/67_Venomweaver.md (this file is
67_Venomweaver.sim.py there); src/runes.cpp's "Venomweaver" block (VENOM_* constants) holds the same numbers.

The rune: each of the Hero's poisons landing on an enemy (Instant Poison's hit, a Deadly Poison dose, Wound Poison)
and each Mutilate adds a Toxin to it (up to 12). Envenom bursts the Toxin on its target: a Toxin Burst of 25% of
attack power for each Toxin as Nature damage, each Toxin 10% more for every one with it (a rune strike: no miss, no
crit, the Hero's Nature bonuses in it), 3 Energy back for each, and a Venom Cloud rises where it stood for 3 sec: as
it settles it coats every other enemy in it (8 yards) with a dose of the Hero's Deadly Poison (which adds Toxin as
any dose does). Envenom also bursts the Toxin of every other enemy within 8 yards of its target, at 50%. The burst
deals 10% more when the Hero's Deadly Poison was at 5 doses on its target as Envenom began.

Its abilities (runes.cpp VenomAbility / PoisonBombTick / LethalDosage / AssassinsEdge):
- Venom Burst, in Fan of Knives' place (50 Energy, no cooldown): every enemy within 10 yards takes 15% of attack
  power as Nature (a rune strike in Fan of Knives' family: the Rogue's 30% too) and 2 Toxin, and both weapons'
  poisons as Fan of Knives' throw would apply them (Instant Poison's chance on the main hand, Deadly's 30% on the
  off hand).
- Poison Bomb (35 Energy, 15 sec): an 8 yard cloud for 6 sec at the spot (the target); each second 35% of attack
  power as Nature and 1 Toxin to every enemy in it.
- Lethal Dosage (10 Energy, 45 sec, melee): the target's Toxin doubled (12 at most), the Hero's Deadly Poison on
  it set to 5 doses.
- Assassin's Edge, in Hunger for Blood's place for a Hero who knows it (15 Energy, 60 sec): 10 sec in which each
  Rogue ability's hit on an enemy applies every poison (Instant, Deadly, Wound, Crippling, Mind-numbing), each
  adding Toxin as a poison does (Virulent Coating's Deadly Poison 2), then fills its Toxin to 12 and discharges 6%
  of attack power a Toxin to every enemy within 8 yards. Hungering Venom: the burst 125% more in it.

The Hero (level 60, Assassination): daggers in both hands (Mutilate needs them; spectral_blade.py's local copy of the
profile's weapon at 1.8 sec), Instant Poison VI on the main hand, Deadly Poison V on the off hand (the Poisons
ability; poison vendors). Mutilate 34412 (60 Energy, 2 combo points: both daggers, normalized 1.7 sec, + 88 each;
the off hand at half; 20% more on a poisoned enemy, SpellEffects.cpp), Envenom 32645 (35 Energy: 118 a Deadly
Poison dose it eats, up to the combo points, + 9% of attack power a point; only the first rank is reachable at 60),
Slice and Dice (the baseline only: 40% attack speed), Fan of Knives 51723 (50 Energy: 105% of the main-hand dagger
on every enemy within 8 yards, its poisons on the first alone; the baseline's pack filler). Every Rogue spell 30%
more, then 300% (hero_resources.cpp), the poisons 100% (2027-01-01). Energy 10 a second (no talents), 100 most.

Poisons: Instant Poison 8.53 a minute (spell_enchant_proc_data: 25.6% a 1.8 sec swing or strike), 88 + 10% of attack
power Nature (spell_bonus_data); Deadly Poison 30% a hit, a dose of (24 + 3% of attack power) every 3 sec for 12
sec, 5 doses; Wound Poison IV 53 + 4% of attack power. Both on swings and on Mutilate's strikes (each hand its own
poison), as spells (they can miss).

Approximations: hits and procs are expected values (a poison's Toxin its chance's worth, Toxin a fraction);
combo points and Energy deterministic. The pack: 5 enemies close together, the cloud's 8 yards and Venom Burst's 10
find all; the Hero strikes the one target, so the others' Toxin comes from the cloud, Venom Burst and Poison Bomb.
The rotation is the best of a few (how many Venom Bursts an Envenom; the baseline: Fan of Knives the same way).
Options' spells (Hunger for Blood) only when picked, their own damage counted; Hunger for Blood
known only with Hungering Venom, so Assassin's Edge is played with it alone. Mana not modelled. Laid out in three
choices a slot (2026-12-24): 1 the pack, 2 one enemy, 3 where the Toxin comes from.
"""

import dataclasses

import data as D
from engine import Sim
from profiles import MELEE

RUNE, NAME, ROLE, PROFILE = 67, 'Venomweaver', 'damage', 'striker'
SLOTS = [
    ['Relentless Venom', 'Venom Rush', 'Spreading Venom'],
    ['Cruel Venom', 'Clinging Cloud', 'Hungering Venom'],
    ['Mutilating Venom', 'Virulent Coating', 'Concentrated Dose'],
]

# Daggers: the profile's two-hander bare damage a second at 1.8 sec (spectral_blade.py's).
_BARE = [(v - MELEE.attack_power / 14.0 * 3.3) * 1.8 / 3.3 + MELEE.attack_power / 14.0 * 1.8 for v in MELEE.weapon[:2]]
ROGUE = dataclasses.replace(MELEE, name=MELEE.name + ' (daggers)', weapon=(_BARE[0], _BARE[1], 1.8),
                            offhand=(_BARE[0], _BARE[1], 1.8))
DAGGER_NORMALIZED = 1.7
# hero_resources.cpp titan_hero_damage_tuning: every Rogue ability (the poisons too) 30% more, then 300% more
# (hero_tuning.h ROGUE_ABILITY_SHARE x ROGUE_ABILITY_BOOST); Mutilate and Envenom 50% more on top (ROGUE_BUILDER_MORE,
# ENVENOM_MORE). The rune's own Rogue spell (Venom Burst) the 30% alone (VENOM_SHARE). Until 2026-12-28 every one
# read 1.3: the 300% (2026-12-23) had not reached the simulation.
ROGUE_SHARE = 1.3 * 4.0
POISON_SHARE = 1.3 * 2.0        # the poisons: 100% more on top of their 30% (x2, 2027-01-01)
ROGUE_BUILDER_MORE = ENVENOM_MORE = 1.5
VENOM_SHARE = 1.3

# ---- the rune's numbers (the doc; runes.cpp's VENOM_* and the abilities') -------------------------------------------
TOXIN_MOST = 12
BURST_AP = 0.25                 # a Toxin burst: of attack power, each Toxin 10% more for every one with it
TOXIN_RAMP = 0.1
BURST_ENERGY = 3                # Energy back a Toxin
CLOUD_S, CLOUD_EVERY = 3.0, 3.0      # the cloud: 3 sec, its coating as it settles (at 3)
OTHERS_SHARE = 0.5              # the other enemies within 8 yards: their own Toxin burst at 50% (35% to 2027-01-01)
DOSED_AT, DOSED_MORE = 5, 0.10  # Deadly Poison at 5 doses on the target as Envenom begins: the burst 10% more
# The abilities
VENOM_BURST_AP, VENOM_BURST_TOXIN, VENOM_BURST_ENERGY = 0.15, 2, 50     # Fan of Knives' cost, no cooldown
BOMB_AP, BOMB_TICKS, BOMB_TOXIN, BOMB_ENERGY, BOMB_COOLDOWN = 0.35, 6, 1, 35, 15.0
DOSAGE_ENERGY, DOSAGE_COOLDOWN, DOSAGE_DOSES = 10, 45.0, 5
EDGE_ENERGY, EDGE_COOLDOWN, EDGE_S = 15, 60.0, 10.0
EDGE_DISCHARGE_AP = 0.06        # Assassin's Edge: a Rogue ability's hit fills its enemy's Toxin, 6% of AP a Toxin
MUTILATE_TOXIN = 1              # a Mutilate's Toxin
# Slot 1, the pack (2026-12-24: three choices a slot)
RELENTLESS_EVERY = 6            # Relentless Venom: a combo point back for each 6 Toxin burst
RUSH_ENERGY = 6                 # Venom Rush: Energy back a Toxin
SPREADING_SHARE = 0.7           # Spreading Venom: the others' Toxin burst at 70%
# Slot 2, one enemy
CRUEL_PCT = 0.015               # Cruel Venom, a Toxin: the Hero's Nature damage to its enemy
CLINGING_DOSES = 2              # Clinging Cloud: the cloud's doses on its own enemy
HUNGER_MORE = 1.25              # Hungering Venom: the burst 125% more in Assassin's Edge
# Slot 3, where the Toxin comes from
MUTILATING_TOXIN = 2            # Mutilating Venom: a Mutilate's (one for each hand)
VIRULENT_TOXIN = 2              # Virulent Coating: a Deadly Poison dose's Toxin
CONCENTRATED_TOXIN = 3          # Concentrated Dose: Lethal Dosage adds 3 before it doubles,
CONCENTRATED_COOLDOWN = 25.0    # and its cooldown is 25 sec

# ---- the kit -------------------------------------------------------------------------------------------------------
MUTILATE, ENVENOM, SND = D.rank_at(1329), 32645, D.rank_at(5171)
INSTANT, DEADLY, WOUND = D.rank_at(8680), D.rank_at(2818), D.rank_at(13218)
FAN_OF_KNIVES = 51723
MUTILATE_HIT = D.effect(D.row(MUTILATE)[D.E['Trigger'] + 1], 0)
ENERGY = {'Mutilate': D.row(MUTILATE)[D.F['ManaCost']], 'Envenom': D.row(ENVENOM)[D.F['ManaCost']],
          'Slice and Dice': D.row(SND)[D.F['ManaCost']],
          'Fan of Knives': D.row(FAN_OF_KNIVES)[D.F['ManaCost']]}
SND_HASTE = D.effect(SND, 1) / 100.0
ENVENOM_DOSE, ENVENOM_AP = D.effect(ENVENOM, 0), 0.09
INSTANT_HIT, INSTANT_AP, INSTANT_PPM = D.effect(INSTANT, 0), 0.10, 8.53
DEADLY_TICK, DEADLY_AP, DEADLY_CHANCE, DEADLY_DOSES = D.effect(DEADLY, 0), 0.03, 0.30, 5
DEADLY_S, DEADLY_PERIOD = D.duration(DEADLY), 3.0
WOUND_HIT, WOUND_AP = D.effect(WOUND, 1), 0.04
FAN_DAGGERS = D.effect(FAN_OF_KNIVES, 0) / 100.0 * 1.5     # 150% of its share with daggers (SpellEffects.cpp)


def candidates(picks, count):
    """The rotations tried: Venom Bursts (Fan of Knives without the rune) an Envenom, 0 to 2."""
    if picks is None and count == 1:
        return [{'fillers': 0}]                     # Fan of Knives on one enemy: never worth it
    return [{'fillers': k} for k in (0, 1, 2)]


def simulate(sim, picks):
    best = max(candidates(picks, sim.target.count),
               key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    sim.p = ROGUE
    p = sim.p
    rune = picks is not None
    chosen = {SLOTS[slot][choice] for slot, choice in enumerate(picks)} if rune else set()
    pick = (lambda name: name in chosen)
    edge_known = pick('Hungering Venom')         # the Hero who knows Hunger for Blood
    st = sim.state
    n = sim.target.count
    others = n - 1
    ap = p.attack_power
    st.update(last=None, cp=0, snd_until=-1.0, cloud_gen=0, doses=0.0, deadly_until=-1.0, toxin=0.0, other_toxin=0.0,
              other_doses=0.0, other_deadly_until=-1.0, edge_until=-1.0, fillers=0)
    sim.resource('energy', 100, 100, 10)
    most = TOXIN_MOST

    def worth(toxin):
        return toxin * (1.0 + TOXIN_RAMP * toxin)

    def nature_more(toxin):
        return 1.0 + (CRUEL_PCT * toxin if pick('Cruel Venom') else 0.0)

    def add_toxin(count, main=True):
        if not rune:
            return
        key = 'toxin' if main else 'other_toxin'
        st[key] = min(most, st[key] + count)

    def per_poison():
        return VIRULENT_TOXIN if pick('Virulent Coating') else 1

    def in_edge():
        return sim.t < st['edge_until']

    # ---- poisons -----------------------------------------------------------------------------------------------
    def deadly_dose(sim, chance, main=True):
        """A Deadly Poison dose's worth (chance) on the target (main) or each other enemy."""
        if main:
            st['doses'] = min(DEADLY_DOSES, st['doses'] + chance)
            st['deadly_until'] = sim.t + DEADLY_S
        else:
            st['other_doses'] = min(DEADLY_DOSES, st['other_doses'] + chance)
            st['other_deadly_until'] = sim.t + DEADLY_S
        add_toxin(per_poison() * chance, main)

    def instant(sim, chance, main=True):
        land = sim.spell_land()
        toxin = st['toxin'] if main else st['other_toxin']
        sim.hit('Instant Poison', (INSTANT_HIT + INSTANT_AP * ap) * POISON_SHARE * nature_more(toxin) * chance,
                'nature', 'spell', targets=1 if main else others)
        add_toxin(chance * land, main)

    def poison_proc(sim, hand, speed, landed, main=True):
        if hand == 'main':
            instant(sim, min(1.0, INSTANT_PPM * speed / 60.0) * landed, main)
        else:
            deadly_dose(sim, DEADLY_CHANCE * sim.spell_land() * landed, main)

    def every_poison(sim, landed, main=True):
        """Assassin's Edge: each poison on the enemy (each target the ability struck), each its Toxin."""
        land = sim.spell_land() * landed
        instant(sim, landed, main)
        deadly_dose(sim, land, main)
        toxin = st['toxin'] if main else st['other_toxin']
        sim.hit('Wound Poison', (WOUND_HIT + WOUND_AP * ap) * POISON_SHARE * nature_more(toxin) * landed, 'nature',
                'spell', targets=1 if main else others)
        add_toxin(3 * land, main)                       # Wound, Crippling and Mind-numbing Poison

    def struck(sim, landed, main=True):
        """A Rogue ability's hit: Assassin's Edge's poisons, then its discharge (the enemy's Toxin filled to 12, 6%
        of attack power a Toxin to every enemy within 8 yards)."""
        if in_edge():
            every_poison(sim, landed, main)
            key = 'toxin' if main else 'other_toxin'
            st[key] = st[key] + (most - st[key]) * landed
            sim.hit('Toxin Burst', EDGE_DISCHARGE_AP * ap * st[key] * landed * nature_more(st[key]), 'nature',
                    'spell', targets=n if main else others * n, rune=True, landed=1.0, crit=0.0)

    def deadly_tick(sim):
        if st['deadly_until'] > sim.t and st['doses'] > 0:
            sim.hit('Deadly Poison', (DEADLY_TICK + DEADLY_AP * ap) * st['doses'] * POISON_SHARE
                    * nature_more(st['toxin']), 'nature', 'dot')
        elif st['deadly_until'] <= sim.t:
            st['doses'] = 0.0
        if others and st['other_deadly_until'] > sim.t and st['other_doses'] > 0:
            sim.hit('Deadly Poison', (DEADLY_TICK + DEADLY_AP * ap) * st['other_doses'] * POISON_SHARE
                    * nature_more(st['other_toxin']), 'nature', 'dot', targets=others)
        elif st['other_deadly_until'] <= sim.t:
            st['other_doses'] = 0.0
    sim.every(DEADLY_PERIOD, deadly_tick)

    # ---- autos -------------------------------------------------------------------------------------------------
    def swing(sim, hand):
        w = p.weapon if hand == 'main' else p.offhand
        sim.hit('Auto attack', sim.weapon(hand) * (0.5 if hand == 'off' else 1.0), 'physical', 'auto')
        poison_proc(sim, hand, w[2], sim.melee_land(False))
        speed = 1.0 + (SND_HASTE if st['snd_until'] > sim.t else 0.0)
        sim.at(sim.hasted(w[2]) / speed, swing, hand)
    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- the cloud ---------------------------------------------------------------------------------------------
    def cloud_tick(sim, gen):
        if gen != st['cloud_gen']:
            return                                  # a newer cloud took its place
        if others:
            deadly_dose(sim, 1.0, False)
        if pick('Clinging Cloud'):
            deadly_dose(sim, float(CLINGING_DOSES), True)       # its own enemy coated too, 2 doses

    def raise_cloud(sim):
        st['cloud_gen'] += 1
        every = CLOUD_EVERY
        for i in range(1, int(CLOUD_S / every + 1e-6) + 1):
            sim.at(every * i, cloud_tick, st['cloud_gen'])

    def burst(sim, dosed=False):
        toxin, st['toxin'] = st['toxin'], 0.0
        more = 1.0
        if pick('Hungering Venom') and in_edge():
            more *= 1.0 + HUNGER_MORE
        amount = BURST_AP * ap * worth(toxin) * more * nature_more(toxin) * (1.0 + DOSED_MORE if dosed else 1.0)
        sim.hit('Toxin Burst', amount, 'nature', 'spell', rune=True, landed=1.0, crit=0.0)
        if others:
            other, st['other_toxin'] = st['other_toxin'], 0.0
            share_others = SPREADING_SHARE if pick('Spreading Venom') else OTHERS_SHARE
            sim.hit('Toxin Burst', BURST_AP * ap * worth(other) * more * share_others * nature_more(other), 'nature',
                    'spell', targets=others, rune=True, landed=1.0, crit=0.0)
        sim.gain('energy', (RUSH_ENERGY if pick('Venom Rush') else BURST_ENERGY) * toxin)
        if pick('Relentless Venom'):
            st['cp'] = min(5, st['cp'] + int(toxin // RELENTLESS_EVERY))
        raise_cloud(sim)

    # ---- the kit -----------------------------------------------------------------------------------------------
    def mutilate():
        if not sim.has('energy', ENERGY['Mutilate']):
            return None

        def go():
            sim.spend('energy', ENERGY['Mutilate'])
            poisoned = 1.2                      # its enemy poisoned (Deadly Poison, or the Toxin)
            base = sim.normalized('main', DAGGER_NORMALIZED)
            more = poisoned * ROGUE_SHARE * ROGUE_BUILDER_MORE
            sim.hit('Mutilate', (base + MUTILATE_HIT) * more, 'physical', 'melee')
            sim.hit('Mutilate', (base * 0.5 + MUTILATE_HIT) * more, 'physical', 'melee')
            land = sim.melee_land(True)
            add_toxin((MUTILATING_TOXIN if pick('Mutilating Venom') else MUTILATE_TOXIN) * land)
            poison_proc(sim, 'main', p.weapon[2], land)
            poison_proc(sim, 'off', p.offhand[2], land)
            struck(sim, land)
            st['cp'] = min(5, st['cp'] + 2)
            sim.use('Mutilate', gcd=1.0)
        return go

    def envenom():
        if not sim.has('energy', ENERGY['Envenom']):
            return None

        def go():
            sim.spend('energy', ENERGY['Envenom'])
            cp, st['cp'] = st['cp'], 0
            doses = min(cp, st['doses'])
            dosed = st['doses'] >= DOSED_AT - 1e-6
            sim.hit('Envenom', (ENVENOM_DOSE * doses + ENVENOM_AP * ap * cp) * ROGUE_SHARE * ENVENOM_MORE
                    * nature_more(st['toxin']), 'nature', 'spell')
            st['doses'] -= doses
            if rune:
                burst(sim, dosed)
            struck(sim, sim.spell_land())       # its poisons land after the burst (procs after the hit)
            st['fillers'] = 0
            sim.use('Envenom', gcd=1.0)
        return go

    def slice_and_dice():
        if not sim.has('energy', ENERGY['Slice and Dice']):
            return None

        def go():
            sim.spend('energy', ENERGY['Slice and Dice'])
            cp, st['cp'] = st['cp'], 0
            st['snd_until'] = sim.t + 6.0 + (21.0 - 6.0) * cp / 5.0
            sim.use('Slice and Dice', gcd=1.0)
        return go

    def venom_burst():
        """The rune's Venom Burst (Fan of Knives' place); without the rune, Fan of Knives itself."""
        if not sim.has('energy', ENERGY['Fan of Knives']):
            return None

        def go():
            sim.spend('energy', ENERGY['Fan of Knives'])
            if rune:
                sim.hit('Venom Burst', VENOM_BURST_AP * ap * VENOM_SHARE * nature_more(st['toxin']), 'nature',
                        'spell', rune=True, landed=1.0, crit=0.0)
                if others:
                    sim.hit('Venom Burst', VENOM_BURST_AP * ap * VENOM_SHARE * nature_more(st['other_toxin']),
                            'nature', 'spell', targets=others, rune=True, landed=1.0, crit=0.0)
                land = 1.0
                add_toxin(VENOM_BURST_TOXIN)
                add_toxin(VENOM_BURST_TOXIN, False)
            else:
                sim.hit('Fan of Knives', sim.weapon('main') * FAN_DAGGERS * ROGUE_SHARE, 'physical', 'melee',
                        targets=n)
                land = sim.melee_land(True)
            # Fan of Knives' poisons on its primary target alone (rune_effects.cpp WeaponProcs, 2027-01-01); Venom
            # Burst applies them to every enemy on purpose.
            for main in (True, False) if others and rune else (True,):
                poison_proc(sim, 'main', p.weapon[2], land, main)
                if rune:                                # both weapons thrown: the off hand's poison too
                    poison_proc(sim, 'off', p.offhand[2], land, main)
                struck(sim, land, main)
            st['fillers'] += 1
            sim.use('Venom Burst' if rune else 'Fan of Knives', gcd=1.0)
        return go

    def poison_bomb():
        if not sim.has('energy', BOMB_ENERGY):
            return None

        def tick(sim):
            sim.hit('Poison Bomb', BOMB_AP * ap * nature_more(st['toxin']), 'nature', 'spell', rune=True,
                    landed=1.0, crit=0.0)
            if others:
                sim.hit('Poison Bomb', BOMB_AP * ap * nature_more(st['other_toxin']), 'nature', 'spell',
                        targets=others, rune=True, landed=1.0, crit=0.0)
            add_toxin(BOMB_TOXIN)
            add_toxin(BOMB_TOXIN, False)

        def go():
            sim.spend('energy', BOMB_ENERGY)
            for i in range(1, BOMB_TICKS + 1):
                sim.at(float(i), tick)
            sim.use('Poison Bomb', cooldown=BOMB_COOLDOWN, gcd=1.0)
        return go

    def lethal_dosage():
        if not sim.has('energy', DOSAGE_ENERGY):
            return None

        def go():
            sim.spend('energy', DOSAGE_ENERGY)
            if pick('Concentrated Dose'):
                add_toxin(CONCENTRATED_TOXIN)
            st['toxin'] = min(most, st['toxin'] * 2.0)
            st['doses'] = float(DOSAGE_DOSES)
            st['deadly_until'] = sim.t + DEADLY_S
            struck(sim, sim.melee_land(True))
            cooldown = CONCENTRATED_COOLDOWN if pick('Concentrated Dose') else DOSAGE_COOLDOWN
            sim.use('Lethal Dosage', cooldown=cooldown, gcd=1.0)
        return go

    def assassins_edge():
        if not sim.has('energy', EDGE_ENERGY):
            return None

        def go():
            sim.spend('energy', EDGE_ENERGY)
            st['edge_until'] = sim.t + EDGE_S
            sim.use("Assassin's Edge", cooldown=EDGE_COOLDOWN, gcd=1.0)
        return go

    def rotation(sim):
        t = sim.t
        if rune and edge_known and sim.ready("Assassin's Edge"):
            return assassins_edge()
        if rune and sim.ready('Poison Bomb'):
            return poison_bomb()
        if st['cp'] >= 4:
            if not rune and st['snd_until'] <= t + 2.0:
                return slice_and_dice()
            if rune and sim.ready('Lethal Dosage') and st['toxin'] >= 5:
                return lethal_dosage()
            if st['fillers'] < policy['fillers']:
                return venom_burst()
            return envenom()
        return mutilate()

    sim.run(rotation)
    return sim
