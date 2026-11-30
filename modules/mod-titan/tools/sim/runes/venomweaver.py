"""Rune of the Venomweaver (67), new rune: prototype for .agents/plans/rune-rework/67_Venomweaver.md (this file is
67_Venomweaver.sim.py there); src/runes.cpp's "Venomweaver" block (VENOM_* constants) holds the same numbers.

The rune: each of the Hero's poisons landing on an enemy (Instant Poison's hit, a Deadly Poison dose, Wound Poison)
and each Mutilate adds a Toxin to it (up to 12). Envenom bursts the Toxin on its target: a Toxin Burst of 31% of
attack power for each Toxin as Nature damage (a rune strike: no miss, no crit, the Hero's Nature bonuses in it), 3
Energy back for each, and a Venom Cloud rises where it stood for 3 sec: as it settles it coats every other enemy in
it (8 yards) with a dose of the Hero's Deadly Poison (which adds Toxin as any dose does). Envenom also bursts the
Toxin of every other enemy within 8 yards of its target, at 10%.

Its abilities (runes.cpp VenomAbility / PoisonBombTick / LethalDosage / AssassinsEdge):
- Venom Burst, in Fan of Knives' place (50 Energy, no cooldown): every enemy within 10 yards takes 10% of attack
  power as Nature (a rune strike in Fan of Knives' family: the Rogue's 30% too) and 2 Toxin, and both weapons'
  poisons as Fan of Knives' throw would apply them (Instant Poison's chance on the main hand, Deadly's 30% on the
  off hand).
- Poison Bomb (35 Energy, 15 sec): an 8 yard cloud for 6 sec at the spot (the target); each second 16% of attack
  power as Nature and 1 Toxin to every enemy in it.
- Lethal Dosage (10 Energy, 45 sec, melee): the target's Toxin doubled (12 at most), the Hero's Deadly Poison on
  it set to 5 doses.
- Assassin's Edge, in Hunger for Blood's place for a Hero who knows it (15 Energy, 60 sec): 10 sec in which each
  Rogue ability's hit on an enemy applies every poison (Instant, Deadly, Wound, Crippling, Mind-numbing), each
  adding Toxin as a poison does (Virulent Coating's Deadly Poison 2). Hungering Venom: the burst 100% more in it.

The Hero (level 60, Assassination): daggers in both hands (Mutilate needs them; spectral_blade.py's local copy of the
profile's weapon at 1.8 sec), Instant Poison VI on the main hand, Deadly Poison V on the off hand (the Poisons
ability; poison vendors). Mutilate 34412 (60 Energy, 2 combo points: both daggers, normalized 1.7 sec, + 88 each;
the off hand at half; 20% more on a poisoned enemy, SpellEffects.cpp), Envenom 32645 (35 Energy: 118 a Deadly
Poison dose it eats, up to the combo points, + 9% of attack power a point; only the first rank is reachable at 60),
Slice and Dice (the baseline only: 40% attack speed), Fan of Knives 51723 (50 Energy: 105% of the main-hand dagger
on every enemy within 8 yards, its poison; the baseline's pack filler). Every Rogue spell 30% more
(hero_resources.cpp ROGUE_SHARE, the poisons too). Energy 10 a second (no talents), 100 most.

Poisons: Instant Poison 8.53 a minute (spell_enchant_proc_data: 25.6% a 1.8 sec swing or strike), 88 + 10% of attack
power Nature (spell_bonus_data); Deadly Poison 30% a hit, a dose of (24 + 3% of attack power) every 3 sec for 12
sec, 5 doses; Wound Poison IV 53 + 4% of attack power. Both on swings and on Mutilate's strikes (each hand its own
poison), as spells (they can miss).

Approximations: hits and procs are expected values (a poison's Toxin its chance's worth, Toxin a fraction);
combo points and Energy deterministic. The pack: 5 enemies close together, the cloud's 8 yards and Venom Burst's 10
find all; the Hero strikes the one target, so the others' Toxin comes from the cloud, Venom Burst and Poison Bomb.
The rotation is the best of a few (how many Venom Bursts an Envenom; the baseline: Fan of Knives the same way).
Options' spells (Shiv, Cold Blood, Hunger for Blood) only when picked, their own damage counted; Hunger for Blood
known only with Hungering Venom, so Assassin's Edge is played with it alone. Leeching Venom (a heal) deals nothing.
Mana not modelled.
"""

import dataclasses

import data as D
from engine import Sim
from profiles import MELEE

RUNE, NAME, ROLE, PROFILE = 67, 'Venomweaver', 'damage', 'striker'
SLOTS = [
    ['Virulent Coating', 'Mutilating Venom', 'Shivved Venom', 'Seeping Venom', 'Cruel Venom'],
    ['Lethal Dose', 'Clinging Cloud', 'Pandemic', 'Spreading Venom', 'Hungering Venom'],
    ['Venom Rush', 'Leeching Venom', 'Relentless Venom', 'Cold Venom', 'Envenomed Blades'],
]

# Daggers: the profile's two-hander bare damage a second at 1.8 sec (spectral_blade.py's).
_BARE = [(v - MELEE.attack_power / 14.0 * 3.3) * 1.8 / 3.3 + MELEE.attack_power / 14.0 * 1.8 for v in MELEE.weapon[:2]]
ROGUE = dataclasses.replace(MELEE, name=MELEE.name + ' (daggers)', weapon=(_BARE[0], _BARE[1], 1.8),
                            offhand=(_BARE[0], _BARE[1], 1.8))
DAGGER_NORMALIZED = 1.7
ROGUE_SHARE = 1.3

# ---- the rune's numbers (the doc; runes.cpp's VENOM_* and the abilities') -------------------------------------------
TOXIN_MOST = 12
BURST_AP = 0.31                 # a Toxin burst: of attack power
BURST_ENERGY = 3                # Energy back a Toxin
CLOUD_S, CLOUD_EVERY = 3.0, 3.0      # the cloud: 3 sec, its coating as it settles (at 3)
OTHERS_SHARE = 0.10             # the other enemies within 8 yards: their own Toxin burst at 10%
# The abilities
VENOM_BURST_AP, VENOM_BURST_TOXIN, VENOM_BURST_ENERGY = 0.10, 2, 50     # Fan of Knives' cost, no cooldown
BOMB_AP, BOMB_TICKS, BOMB_TOXIN, BOMB_ENERGY, BOMB_COOLDOWN = 0.16, 6, 1, 35, 15.0
DOSAGE_ENERGY, DOSAGE_COOLDOWN, DOSAGE_DOSES = 10, 45.0, 5
EDGE_ENERGY, EDGE_COOLDOWN, EDGE_S = 15, 60.0, 10.0
# Slot 1
MUTILATE_TOXIN = 1              # a Mutilate's Toxin
MUTILATING_TOXIN = 2            # Mutilating Venom: a Mutilate's (one for each hand)
VIRULENT_TOXIN = 2               # Virulent Coating: a Deadly Poison dose's Toxin
SHIV_TOXIN = 5                  # Shivved Venom: Shiv's Toxin
SEEPING_TOXIN = 1               # Seeping Venom: a Deadly Poison tick (every 3 sec)
CRUEL_PCT = 0.015               # Cruel Venom, a Toxin: the Hero's Nature damage to its enemy
# Slot 2
LETHAL_MORE = 0.15
PANDEMIC_SHARE = 0.5            # Pandemic: half the Toxin burst jumps to every other enemy in the cloud
SPREADING_SHARE = 0.25          # Spreading Venom: the others' Toxin burst at 25%
HUNGER_MORE = 1.00              # Hungering Venom: the burst 100% more in Assassin's Edge
# Slot 3
RUSH_ENERGY = 5
LEECH_PCT = 0.10
RELENTLESS_EVERY = 6            # a combo point back for each 6 Toxin burst
COLD_MORE = 1.00                # Cold Venom: Cold Blood's Envenom bursts the Toxin 100% more
COLD_SOONER = 15.0              # and each burst takes 15 sec off Cold Blood's cooldown
BLADES_S, BLADES_MORE = 6.0, 0.15   # Envenomed Blades: 15% more chance to apply poisons for 6 sec after a burst

# ---- the kit -------------------------------------------------------------------------------------------------------
MUTILATE, ENVENOM, SND = D.rank_at(1329), 32645, D.rank_at(5171)
INSTANT, DEADLY, WOUND = D.rank_at(8680), D.rank_at(2818), D.rank_at(13218)
SHIV = D.rank_at(5938)
FAN_OF_KNIVES = 51723
MUTILATE_HIT = D.effect(D.row(MUTILATE)[D.E['Trigger'] + 1], 0)
ENERGY = {'Mutilate': D.row(MUTILATE)[D.F['ManaCost']], 'Envenom': D.row(ENVENOM)[D.F['ManaCost']],
          'Slice and Dice': D.row(SND)[D.F['ManaCost']], 'Shiv': 20 + 18,    # Shiv: 20 and 10 a sec of the off hand
          'Fan of Knives': D.row(FAN_OF_KNIVES)[D.F['ManaCost']]}
SND_HASTE = D.effect(SND, 1) / 100.0
ENVENOM_DOSE, ENVENOM_AP = D.effect(ENVENOM, 0), 0.09
INSTANT_HIT, INSTANT_AP, INSTANT_PPM = D.effect(INSTANT, 0), 0.10, 8.53
DEADLY_TICK, DEADLY_AP, DEADLY_CHANCE, DEADLY_DOSES = D.effect(DEADLY, 0), 0.03, 0.30, 5
DEADLY_S, DEADLY_PERIOD = D.duration(DEADLY), 3.0
WOUND_HIT, WOUND_AP = D.effect(WOUND, 1), 0.04
FAN_DAGGERS = D.effect(FAN_OF_KNIVES, 0) / 100.0 * 1.5     # 150% of its share with daggers (SpellEffects.cpp)
COLD_BLOOD_COOLDOWN = D.cooldown(14177)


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
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    edge_known = pick(1, 'Hungering Venom')         # the Hero who knows Hunger for Blood
    st = sim.state
    n = sim.target.count
    others = n - 1
    ap = p.attack_power
    st.update(last=None, cp=0, snd_until=-1.0, cloud_gen=0, doses=0.0, deadly_until=-1.0, toxin=0.0, other_toxin=0.0,
              other_doses=0.0, other_deadly_until=-1.0, blades_until=-1.0, edge_until=-1.0, fillers=0)
    sim.resource('energy', 100, 100, 10)
    most = TOXIN_MOST

    def nature_more(toxin):
        return 1.0 + (CRUEL_PCT * toxin if pick(0, 'Cruel Venom') else 0.0)

    def add_toxin(count, main=True):
        if not rune:
            return
        key = 'toxin' if main else 'other_toxin'
        st[key] = min(most, st[key] + count)

    def per_poison():
        return VIRULENT_TOXIN if pick(0, 'Virulent Coating') else 1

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
        sim.hit('Instant Poison', (INSTANT_HIT + INSTANT_AP * ap) * ROGUE_SHARE * nature_more(toxin) * chance,
                'nature', 'spell', targets=1 if main else others)
        add_toxin(chance * land, main)

    def poison_proc(sim, hand, speed, landed, main=True):
        more = BLADES_MORE if sim.t < st['blades_until'] else 0.0       # a flat chance (SPELLMOD_CHANCE_OF_SUCCESS)
        if hand == 'main':
            instant(sim, min(1.0, INSTANT_PPM * speed / 60.0 + more) * landed, main)
        else:
            deadly_dose(sim, min(1.0, DEADLY_CHANCE + more) * sim.spell_land() * landed, main)

    def every_poison(sim, landed, main=True):
        """Assassin's Edge: each poison on the enemy (each target the ability struck), each its Toxin."""
        land = sim.spell_land() * landed
        instant(sim, landed, main)
        deadly_dose(sim, land, main)
        toxin = st['toxin'] if main else st['other_toxin']
        sim.hit('Wound Poison', (WOUND_HIT + WOUND_AP * ap) * ROGUE_SHARE * nature_more(toxin) * landed, 'nature',
                'spell', targets=1 if main else others)
        add_toxin(3 * land, main)                       # Wound, Crippling and Mind-numbing Poison

    def struck(sim, landed, main=True):
        """A Rogue ability's hit: Assassin's Edge's poisons."""
        if in_edge():
            every_poison(sim, landed, main)

    def deadly_tick(sim):
        if st['deadly_until'] > sim.t and st['doses'] > 0:
            if pick(0, 'Seeping Venom'):
                add_toxin(SEEPING_TOXIN * min(1.0, st['doses']))
            sim.hit('Deadly Poison', (DEADLY_TICK + DEADLY_AP * ap) * st['doses'] * ROGUE_SHARE
                    * nature_more(st['toxin']), 'nature', 'dot')
        elif st['deadly_until'] <= sim.t:
            st['doses'] = 0.0
        if others and st['other_deadly_until'] > sim.t and st['other_doses'] > 0:
            if pick(0, 'Seeping Venom'):
                add_toxin(SEEPING_TOXIN * min(1.0, st['other_doses']), False)
            sim.hit('Deadly Poison', (DEADLY_TICK + DEADLY_AP * ap) * st['other_doses'] * ROGUE_SHARE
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
        if pick(1, 'Clinging Cloud'):
            deadly_dose(sim, 1.0, True)             # its own enemy coated too

    def raise_cloud(sim):
        st['cloud_gen'] += 1
        every = CLOUD_EVERY
        for i in range(1, int(CLOUD_S / every + 1e-6) + 1):
            sim.at(every * i, cloud_tick, st['cloud_gen'])

    def burst(sim, cold=False):
        toxin, st['toxin'] = st['toxin'], 0.0
        more = 1.0
        if pick(1, 'Lethal Dose'):
            more *= 1.0 + LETHAL_MORE
        if pick(1, 'Hungering Venom') and in_edge():
            more *= 1.0 + HUNGER_MORE
        if cold:
            more *= 1.0 + COLD_MORE
        amount = BURST_AP * ap * toxin * more * nature_more(toxin)
        sim.hit('Toxin Burst', amount, 'nature', 'spell', rune=True, landed=1.0, crit=0.0)
        if pick(2, 'Leeching Venom'):
            sim.heal('Leeching Venom', amount * 2.0 * LEECH_PCT, modifiers=False)
        if others:
            other, st['other_toxin'] = st['other_toxin'], 0.0
            share_others = SPREADING_SHARE if pick(1, 'Spreading Venom') else OTHERS_SHARE
            sim.hit('Toxin Burst', BURST_AP * ap * other * more * share_others * nature_more(other), 'nature',
                    'spell', targets=others, rune=True, landed=1.0, crit=0.0)
        sim.gain('energy', (RUSH_ENERGY if pick(2, 'Venom Rush') else BURST_ENERGY) * toxin)
        if pick(2, 'Relentless Venom'):
            st['cp'] = min(5, st['cp'] + int(toxin // RELENTLESS_EVERY))
        if pick(2, 'Cold Venom'):
            sim.reduce_cooldown('Cold Blood', COLD_SOONER)
        if pick(2, 'Envenomed Blades'):
            st['blades_until'] = sim.t + BLADES_S
        if pick(1, 'Pandemic') and others:
            add_toxin(toxin * PANDEMIC_SHARE, False)
        raise_cloud(sim)

    # ---- the kit -----------------------------------------------------------------------------------------------
    def mutilate():
        if not sim.has('energy', ENERGY['Mutilate']):
            return None

        def go():
            sim.spend('energy', ENERGY['Mutilate'])
            poisoned = 1.2                      # its enemy poisoned (Deadly Poison, or the Toxin)
            base = sim.normalized('main', DAGGER_NORMALIZED)
            sim.hit('Mutilate', (base + MUTILATE_HIT) * poisoned * ROGUE_SHARE, 'physical', 'melee')
            sim.hit('Mutilate', (base * 0.5 + MUTILATE_HIT) * poisoned * ROGUE_SHARE, 'physical', 'melee')
            land = sim.melee_land(True)
            add_toxin((MUTILATING_TOXIN if pick(0, 'Mutilating Venom') else MUTILATE_TOXIN) * land)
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
            cold = pick(2, 'Cold Venom') and sim.ready('Cold Blood')
            if cold:
                sim.start_cooldown('Cold Blood', COLD_BLOOD_COOLDOWN)
            crit = 1.0 if cold else None
            sim.hit('Envenom', (ENVENOM_DOSE * doses + ENVENOM_AP * ap * cp) * ROGUE_SHARE
                    * nature_more(st['toxin']), 'nature', 'spell', crit=crit)
            st['doses'] -= doses
            if rune:
                burst(sim, cold)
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

    def shiv():
        if not sim.has('energy', ENERGY['Shiv']):
            return None

        def go():
            sim.spend('energy', ENERGY['Shiv'])         # Spell.cpp: SPELL_ATTR4_WEAPON_SPEED_COST_SCALING
            sim.hit('Shiv', sim.weapon('off') * 0.5 * ROGUE_SHARE, 'physical', 'melee')
            deadly_dose(sim, sim.spell_land())          # Shiv: its off hand's poison at once
            add_toxin(SHIV_TOXIN)
            struck(sim, sim.melee_land(True))
            st['cp'] = min(5, st['cp'] + 1)
            sim.use('Shiv', gcd=1.0)
        return go

    def venom_burst():
        """The rune's Venom Burst (Fan of Knives' place); without the rune, Fan of Knives itself."""
        if not sim.has('energy', ENERGY['Fan of Knives']):
            return None

        def go():
            sim.spend('energy', ENERGY['Fan of Knives'])
            if rune:
                sim.hit('Venom Burst', VENOM_BURST_AP * ap * ROGUE_SHARE * nature_more(st['toxin']), 'nature',
                        'spell', rune=True, landed=1.0, crit=0.0)
                if others:
                    sim.hit('Venom Burst', VENOM_BURST_AP * ap * ROGUE_SHARE * nature_more(st['other_toxin']),
                            'nature', 'spell', targets=others, rune=True, landed=1.0, crit=0.0)
                land = 1.0
                add_toxin(VENOM_BURST_TOXIN)
                add_toxin(VENOM_BURST_TOXIN, False)
            else:
                sim.hit('Fan of Knives', sim.weapon('main') * FAN_DAGGERS * ROGUE_SHARE, 'physical', 'melee',
                        targets=n)
                land = sim.melee_land(True)
            for main in (True, False) if others else (True,):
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
            st['toxin'] = min(most, st['toxin'] * 2.0)
            st['doses'] = float(DOSAGE_DOSES)
            st['deadly_until'] = sim.t + DEADLY_S
            struck(sim, sim.melee_land(True))
            sim.use('Lethal Dosage', cooldown=DOSAGE_COOLDOWN, gcd=1.0)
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
        if pick(0, 'Shivved Venom') and st['cp'] == 2:
            return shiv()
        return mutilate()

    sim.run(rotation)
    return sim
