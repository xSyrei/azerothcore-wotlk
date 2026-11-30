"""Rune of the Venomweaver (67), new rune: prototype for .agents/plans/rune-rework/67_Venomweaver.md (this file is
67_Venomweaver.sim.py there); src/runes.cpp's "Venomweaver" block (VENOM_* constants) holds the same numbers.

The rune: each of the Hero's poisons landing on an enemy (Instant Poison's hit, a Deadly Poison dose, Wound Poison)
and each Mutilate adds a Toxin to it (up to 12). Envenom bursts the Toxin on its target: a Venom Burst of 36% of
attack power for each Toxin as Nature damage (a rune strike: no miss, no crit, the Hero's Nature bonuses in it), 3
Energy back for each, and a Venom Cloud rises where it stood for 3 sec: as it settles it coats every other enemy in
it (8 yards) with a dose of the Hero's Deadly Poison (which adds Toxin as any dose does). Envenom also bursts the
Toxin of every other enemy within 8 yards of its target, at 30%.

The Hero (level 60, Assassination): daggers in both hands (Mutilate needs them; spectral_blade.py's local copy of the
profile's weapon at 1.8 sec), Instant Poison VI on the main hand, Deadly Poison V on the off hand (the Poisons
ability; poison vendors). Mutilate 34412 (60 Energy, 2 combo points: both daggers, normalized 1.7 sec, + 88 each;
the off hand at half; 20% more on a poisoned enemy, SpellEffects.cpp), Envenom 32645 (35 Energy: 118 a Deadly
Poison dose it eats, up to the combo points, + 9% of attack power a point; only the first rank is reachable at 60),
Slice and Dice (the baseline only: 40% attack speed). Every Rogue spell 30% more (hero_resources.cpp ROGUE_SHARE,
the poisons too). Energy 10 a second (no talents), 100 most.

Poisons: Instant Poison 8.53 a minute (spell_enchant_proc_data: 25.6% a 1.8 sec swing or strike), 88 + 10% of attack
power Nature (spell_bonus_data); Deadly Poison 30% a hit, a dose of (24 + 3% of attack power) every 3 sec for 12
sec, 5 doses. Both on swings and on Mutilate's strikes (each hand its own poison), as spells (they can miss).

Approximations: hits and procs are expected values (a poison's Toxin its chance's worth, Toxin a fraction);
combo points and Energy deterministic. The pack: 5 enemies close together, the cloud's 8 yards find all; the Hero
strikes the one target, so the others' Toxin comes from the cloud alone. Options' spells (Shiv, Cold Blood, Hunger
for Blood) only when picked, their own damage counted; Hunger for Blood is cast when it is down (the bleed it asks for
taken as there; its own 5% not counted). Leeching Venom (a heal) deals nothing. Mana not modelled.
"""

import dataclasses

import data as D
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

# ---- the rune's numbers (the doc) ----------------------------------------------------------------------------------
TOXIN_MOST = 12
BURST_AP = 0.36                 # a Toxin burst: of attack power
BURST_ENERGY = 3                # Energy back a Toxin
CLOUD_S, CLOUD_EVERY = 3.0, 3.0      # the cloud: 3 sec, its coating as it settles (at 3)
OTHERS_SHARE = 0.30             # the other enemies in the cloud: their own Toxin burst at 30%
# Slot 1
MUTILATE_TOXIN = 1              # a Mutilate's Toxin
MUTILATING_TOXIN = 2            # Mutilating Venom: a Mutilate's (one for each hand)
VIRULENT_TOXIN = 2               # Virulent Coating: a Deadly Poison dose's Toxin
SHIV_TOXIN = 3
SEEPING_TOXIN = 1               # Seeping Venom: a Deadly Poison tick (every 3 sec)
CRUEL_PCT = 0.04                # a Toxin: the Hero's Nature damage to its enemy
# Slot 2
LETHAL_MORE = 0.15
PANDEMIC_SHARE = 0.5            # Pandemic: half the Toxin burst jumps to every other enemy in the cloud
SPREADING_SHARE = 1.0           # Spreading Venom: the others' Toxin burst whole
HUNGER_MORE = 0.20              # Hungering Venom: the burst in Hunger for Blood (its Toxin a bleed)
HUNGER_S, HUNGER_DAMAGE = 60.0, 0.05     # 63848: 60 sec, 5% damage a bleed (the Toxin: one)
# Slot 3
RUSH_ENERGY = 5
LEECH_PCT = 0.10
RELENTLESS_EVERY = 4            # a combo point back for each 4 Toxin burst
COLD_MORE = 1.00                # Cold Venom: Cold Blood's Envenom bursts the Toxin 100% more
COLD_SOONER = 15.0              # and each burst takes 15 sec off Cold Blood's cooldown
BLADES_S, BLADES_MORE = 6.0, 0.15   # Envenomed Blades: 15% more chance to apply poisons for 6 sec after a burst

# ---- the kit -------------------------------------------------------------------------------------------------------
MUTILATE, ENVENOM, SND = D.rank_at(1329), 32645, D.rank_at(5171)
INSTANT, DEADLY = D.rank_at(8680), D.rank_at(2818)
SHIV = D.rank_at(5938)
MUTILATE_HIT = D.effect(D.row(MUTILATE)[D.E['Trigger'] + 1], 0)
ENERGY = {'Mutilate': D.row(MUTILATE)[D.F['ManaCost']], 'Envenom': D.row(ENVENOM)[D.F['ManaCost']],
          'Slice and Dice': D.row(SND)[D.F['ManaCost']], 'Shiv': 20 + 18, 'Hunger for Blood': 15}    # Shiv: 20 and 10 a sec of the off hand's speed
SND_HASTE = D.effect(SND, 1) / 100.0
ENVENOM_DOSE, ENVENOM_AP = D.effect(ENVENOM, 0), 0.09
INSTANT_HIT, INSTANT_AP, INSTANT_PPM = D.effect(INSTANT, 0), 0.10, 8.53
DEADLY_TICK, DEADLY_AP, DEADLY_CHANCE, DEADLY_DOSES = D.effect(DEADLY, 0), 0.03, 0.30, 5
DEADLY_S, DEADLY_PERIOD = D.duration(DEADLY), 3.0
SHIV_COOLDOWN = 0.0
COLD_BLOOD_COOLDOWN = D.cooldown(14177)


def simulate(sim, picks):
    sim.p = ROGUE
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    n = sim.target.count
    others = n - 1
    ap = p.attack_power
    st.update(last=None, cp=0, snd_until=-1.0, cloud_gen=0, doses=0.0, deadly_until=-1.0, toxin=0.0, other_toxin=0.0,
              other_doses=0.0, other_deadly_until=-1.0, blades_until=-1.0, cold=False,
              hunger_until=-1.0)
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

    # ---- poisons -----------------------------------------------------------------------------------------------
    def deadly_dose(sim, chance, main=True, from_cloud=False):
        """A Deadly Poison dose's worth (chance) on the target (main) or each other enemy."""
        if main:
            st['doses'] = min(DEADLY_DOSES, st['doses'] + chance)
            st['deadly_until'] = sim.t + DEADLY_S
        else:
            st['other_doses'] = min(DEADLY_DOSES, st['other_doses'] + chance)
            st['other_deadly_until'] = sim.t + DEADLY_S
        add_toxin(per_poison() * chance, main)

    def poison_proc(sim, hand, speed, landed):
        more = BLADES_MORE if sim.t < st['blades_until'] else 0.0       # a flat chance (SPELLMOD_CHANCE_OF_SUCCESS)
        if hand == 'main':
            chance = min(1.0, INSTANT_PPM * speed / 60.0 + more) * landed
            land = sim.spell_land()
            sim.hit('Instant Poison', (INSTANT_HIT + INSTANT_AP * ap) * ROGUE_SHARE * nature_more(st['toxin'])
                    * chance, 'nature', 'spell')
            add_toxin(chance * land)
        else:
            chance = min(1.0, DEADLY_CHANCE + more) * sim.spell_land() * landed
            deadly_dose(sim, chance)

    def deadly_tick(sim):
        if st['deadly_until'] > sim.t and st['doses'] > 0:
            if pick(0, 'Seeping Venom'):
                add_toxin(SEEPING_TOXIN * min(1.0, st['doses']))
            sim.hit('Deadly Poison', (DEADLY_TICK + DEADLY_AP * ap) * st['doses'] * ROGUE_SHARE
                    * nature_more(st['toxin']), 'nature', 'dot')
        elif st['deadly_until'] <= sim.t:
            st['doses'] = 0.0
        if others and st['other_deadly_until'] > sim.t and st['other_doses'] > 0:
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
            deadly_dose(sim, 1.0, False, True)
        if pick(1, 'Clinging Cloud'):
            deadly_dose(sim, 1.0, True, True)          # its own enemy coated too

    def raise_cloud(sim):
        st['cloud_gen'] += 1
        every = CLOUD_EVERY
        for i in range(1, int(CLOUD_S / every + 1e-6) + 1):
            sim.at(every * i, cloud_tick, st['cloud_gen'])

    def burst(sim, share=1.0, cold=False):
        toxin, st['toxin'] = st['toxin'], 0.0
        more = share
        if pick(1, 'Lethal Dose'):
            more *= 1.0 + LETHAL_MORE
        if pick(1, 'Hungering Venom') and sim.t < st['hunger_until']:
            more *= 1.0 + HUNGER_MORE
        if cold:
            more *= 1.0 + COLD_MORE
        amount = BURST_AP * ap * toxin * more * nature_more(toxin)
        sim.hit('Venom Burst', amount, 'nature', 'spell', rune=True, landed=1.0, crit=0.0)
        if pick(2, 'Leeching Venom'):
            sim.heal('Leeching Venom', amount * 2.0 * LEECH_PCT, modifiers=False)
        if others:
            other, st['other_toxin'] = st['other_toxin'], 0.0
            share_others = SPREADING_SHARE if pick(1, 'Spreading Venom') else OTHERS_SHARE
            sim.hit('Venom Burst', BURST_AP * ap * other * more * share_others * nature_more(other), 'nature',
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
                burst(sim, 1.0, cold)
            st['last'] = 'Envenom'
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
            st['cp'] = min(5, st['cp'] + 1)
            sim.use('Shiv', gcd=1.0)
        return go

    def rotation(sim):
        t = sim.t
        if pick(1, 'Hungering Venom') and st['hunger_until'] <= t and st['toxin'] >= 1 \
                and sim.has('energy', ENERGY['Hunger for Blood']):
            def hunger():
                sim.spend('energy', ENERGY['Hunger for Blood'])
                st['hunger_until'] = sim.t + HUNGER_S
                sim.use('Hunger for Blood')
            return hunger
        if st['cp'] >= 4:
            if not rune and st['snd_until'] <= t + 2.0:
                return slice_and_dice()
            return envenom()
        if pick(0, 'Shivved Venom') and st['cp'] == 2:
            return shiv()
        return mutilate()

    sim.run(rotation)
