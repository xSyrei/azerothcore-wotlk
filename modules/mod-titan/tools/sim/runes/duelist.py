"""Rune of the Duelist (42), rogue (Combat), after its light touch (Pistol Shot 110%, Broadside 45% + 7% a point
on a 12 sec cooldown, Arcane Powder 12 sec; marked "rework" below): src/runes.cpp SabreBonus (9727), SabreSlash
(9748), FirePistol (9781), DuelistEviscerate (9882), SabreRankBonus (9893), FireBroadside (9908), TeachDuelist
(9945); scripts spell_titan_rune_sinister_strike (13804), the Pistol Shot and Broadside scripts after it,
titan_runes_duelist_finisher (14030); constants runes.cpp:1791-1808.

The Hero (level 60) keeps Dixecups' two-hander (Sinister Strike takes any weapon; 3.3 normalized). Arcane Shot (and
Pistol Shot in its place) wants a ranged weapon: a 2.8 sec one is assumed in the slot (its damage unused; ranged attack
power = attack power, 1028). Fire Blast is the Hero's in both runs (the powder explosion reads it).
Baseline: Sinister Strike (30 Energy for a Hero) to 5 points; Slice and Dice at 5 points when it has under 2 sec left,
else Eviscerate; Arcane Shot and Fire Blast on cooldown. With the rune: Sabre Slash (30 Energy, as Sinister Strike:
hero_resources.cpp:357, SABRE_SLASH), Pistol Shot whenever Opening Shot is ready (Eviscerate first at 5 points, for
Dead Aim), Broadside at 5 points when ready (before Slice and Dice and Eviscerate), Fire Blast on cooldown.

Approximations: hits and procs are expected values, combo points and Energy deterministic. Pack: 5 enemies close
together: Loaded Steel's splash finds one, Broadside all 5, the powder 3 (5), Scattershot's 45-degree cone 2 of the 4
others. Loaded Steel's splash (91399, Physical) takes 40% of the Sabre Slash as dealt (after armor) and ignores
armor (hero_resources.cpp:360, MITIGATED_SHARES). The rune's Physical spells (Pistol Shot, the splash) cannot crit:
a player's spell crit chance for the Physical school is 0 (Player::UpdateSpellCritChance). Enablers kept up only
when their option is picked: Lightning Shield (Storm Pistol) and Hunter's Mark (Marked Shot) are on before the pull
(free); Icy Touch and Frost Fever for Frozen Powder (its damage counted, as '(enabler)'). Rogue talents and poisons
not modelled; mana not modelled.
Arcane Powder: each Pistol Shot makes the next within 12 sec 25% more (FirePistol: spent as the shot is fired, renewed
after it).
In a pack the rogue holds 5 combo points for Broadside when it is less than 4 sec away.
Options that do nothing here: Cut and Run (speed), Healing Powder (a heal).
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 42, 'Duelist', 'damage', 'dixecups'
SLOTS = [
    ['Heavy Caliber', 'Gunslinger', 'Scattershot', 'Flame Pistol', 'Storm Pistol'],
    ['Powder and Steel', 'Between the Eyes', 'Loaded Powder', 'Marked Shot', 'Frozen Powder'],
    ['Quick Draw', 'Cut and Run', 'Efficient Duelist', 'Healing Powder', 'Arcane Powder'],
]

PLAYER_POWER = 1.0              # rune_power.cpp:35's 1.3 on a player's non-rune hits: the engine applies it
ROGUE_SHARE = 1.3               # hero_resources.cpp:570 (Sabre Slash 91370 is a Rogue spell too)
TWO_HAND_NORMALIZED = 3.3

# runes.cpp:1791-1808
OPENING_EVERY, QUICK_DRAW_EVERY, OPENING_SECONDS, PISTOL_COST = 3, 2, 8.0, 10
FROZEN_POWDER_EVERY, EFFICIENT_EVERY = 8.0, 6.0
PISTOL_AP, HEAVY_CALIBER, GUNSLINGER_SHARE, SCATTER_SHARE = 1.1, 1.4, 0.65, 0.5     # rework: 0.6 -> 1.1
LOADED_STEEL, POWDER_AND_STEEL, LOADED_STEEL_SPLASH, MARKED_SHOT = 1.15, 1.3, 0.4, 1.25
EVISCERATE_STEP, EVISCERATE_MOST, EYES_STEP, EYES_MOST = 0.1, 0.5, 0.15, 0.75
POWDER_AP, POWDER_SP, FLAME_PISTOL = 0.2, 0.2, 1.6
LOADED_POWDER_LOADS, LOADED_POWDER_SECONDS = 2, 16.0   # Loaded Powder: a Fire Blast loads 2, for 16 sec
STORM_PISTOL_POWER, FROZEN_POWDER_AP = 0.25, 0.2
ARCANE_POWDER, ARCANE_POWDER_SECONDS = 1.25, 12.0   # runes.cpp:1801; 91843 lasts 12 sec (patch_runes.py)
POWDER_TARGETS, FLAME_PISTOL_TARGETS, FROZEN_POWDER_TARGETS = 1000, 1000, 1000
SCATTER_IN_CONE = 2             # of the 4 others (approximation)
BROADSIDE_BLASTS, BROADSIDE_AP, BROADSIDE_AP_PER_POINT, BROADSIDE_TARGETS = 3, 0.45, 0.07, 8   # rework: 0.3, 0.05
BROADSIDE_COOLDOWN = 12.0       # 91371's (patch_runes.py); rework: 20
POOL_FOR_BROADSIDE = 4.0        # the rotation holds 5 points for Broadside this close (a pack)
BUFF_SECONDS = 6.0              # Loaded Steel 91835, Marked Shot 91839; Loaded Powder 91836 and Dead Aim 91844: 8

SS, EVIS, SND, ARCANE, FIRE_BLAST = (D.rank_at(1752), D.rank_at(2098), D.rank_at(5171), D.rank_at(3044),
                                     D.rank_at(2136))
IT, FROST_FEVER = D.rank_at(45477), 55095
PISTOL, BROADSIDE = 91382, 91371
ENERGY = {'ss': 30, 'sabre': 30, 'evis': D.row(EVIS)[D.F['ManaCost']],        # hero_resources.cpp:355-357
          'snd': D.row(SND)[D.F['ManaCost']], 'pistol': D.row(PISTOL)[D.F['ManaCost']],
          'broadside': D.row(BROADSIDE)[D.F['ManaCost']]}
SND_HASTE = D.effect(SND, 1) / 100.0
EVIS_PER_POINT = D._float(D.row(EVIS)[D.E['ComboPoints']])
EVIS_AP = 0.07                  # SpellEffects.cpp:570


def simulate(sim, picks):
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(cp=0, snd_until=-1.0, hits=0, opening_until=-1.0, steel_until=-1.0, marked_until=-1.0,
              aim_until=-1.0, aim=0.0, powder_until=-1.0, frozen_at=-99.0, efficient_at=-99.0, ff_until=-1.0,
              arcane_until=-1.0)
    sim.resource('energy', 100, 100, 10)
    others = sim.target.count - 1
    ff_gen = [0]

    def swing(sim, hand):
        sim.hit('Auto attack', sim.weapon() * PLAYER_POWER, 'physical', 'auto')
        speed = 1.0 + (SND_HASTE if st['snd_until'] > sim.t else 0.0)
        sim.at(sim.hasted(p.weapon[2]) / speed, swing, hand)
    sim.at(0.0, swing, 'main')

    def strike(spell_cost, name, effect, gcd=1.0):
        if not sim.has('energy', spell_cost):
            return None

        def go():
            sim.spend('energy', spell_cost)
            effect(sim)
            sim.use(name, gcd=gcd)
        return go

    # ---- builders ------------------------------------------------------------------------------------------------
    def sinister(sim):
        sim.hit('Sinister Strike', (sim.normalized('main', TWO_HAND_NORMALIZED) + D.effect(SS, 0)) * ROGUE_SHARE
                * PLAYER_POWER, 'physical', 'melee')
        st['cp'] = min(5, st['cp'] + 1)

    def sabre(sim):
        # Sabre Slash: rank 1's +3 and the known rank's bonus (SabreRankBonus): Sinister Strike's damage.
        more = 1.0
        steel = st['steel_until'] > sim.t
        if steel:
            st['steel_until'] = -1.0
            more *= POWDER_AND_STEEL if pick(1, 'Powder and Steel') else LOADED_STEEL
        if st['marked_until'] > sim.t:
            st['marked_until'] = -1.0
            more *= MARKED_SHOT
        dealt = sim.hit('Sabre Slash', (sim.normalized('main', TWO_HAND_NORMALIZED) + D.effect(SS, 0)) * more
                        * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
        st['cp'] = min(5, st['cp'] + 1)
        st['hits'] += 1
        if st['hits'] >= (QUICK_DRAW_EVERY if pick(2, 'Quick Draw') else OPENING_EVERY):
            st['hits'] = 0
            st['opening_until'] = sim.t + OPENING_SECONDS
        if steel and others:
            # A share of the hit as dealt, armor in it: 91399 ignores armor (the engine's taken back out).
            sim.hit('Sabre Slash (Loaded Steel)', dealt * LOADED_STEEL_SPLASH / sim.armor_factor(), 'physical',
                    'spell', rune=True, crit=0.0)

    # ---- the pistol ----------------------------------------------------------------------------------------------
    def pistol(sim):
        st['opening_until'] = -1.0
        shot = p.attack_power * PISTOL_AP * (HEAVY_CALIBER if pick(0, 'Heavy Caliber') else 1.0)
        if st['aim_until'] > sim.t:
            shot *= 1.0 + st['aim']
        st['aim_until'] = -1.0
        if st['arcane_until'] > sim.t:
            shot *= ARCANE_POWDER
        st['arcane_until'] = -1.0
        if pick(0, 'Gunslinger'):
            sim.hit('Pistol Shot', shot * GUNSLINGER_SHARE, 'physical', 'spell', rune=True, crit=0.0)
            sim.at(0.25, lambda s: s.hit('Pistol Shot', shot * GUNSLINGER_SHARE, 'physical', 'spell', rune=True,
                                         crit=0.0))
        else:
            sim.hit('Pistol Shot', shot, 'physical', 'spell', rune=True, crit=0.0)
        if pick(0, 'Scattershot'):
            sim.hit('Pistol Shot (Scattershot)', shot * SCATTER_SHARE, 'physical', 'spell',
                    targets=min(SCATTER_IN_CONE, others), rune=True, crit=0.0)
        st['steel_until'] = sim.t + BUFF_SECONDS
        if st['powder_until'] > sim.t and st.get('powder_loads', 1) > 0:
            st['powder_loads'] = st.get('powder_loads', 1) - 1
            if st['powder_loads'] <= 0:
                st['powder_until'] = -1.0
            flame = pick(0, 'Flame Pistol')
            blast = (p.attack_power * POWDER_AP + p.spell_power * POWDER_SP) * (FLAME_PISTOL if flame else 1.0)
            sim.hit('Powder Blast', blast, 'fire', 'spell', rune=True,
                    targets=FLAME_PISTOL_TARGETS if flame else POWDER_TARGETS)
        if pick(0, 'Storm Pistol'):                                     # Lightning Shield on before the pull
            sim.hit('Storm Pistol', max(p.spell_power, D.effect(SS, 0)) * STORM_PISTOL_POWER, 'nature', 'spell',
                    rune=True)
        if pick(1, 'Marked Shot'):                                      # Hunter's Mark on before the pull
            st['marked_until'] = sim.t + BUFF_SECONDS
        if pick(1, 'Frozen Powder') and st['ff_until'] > sim.t and sim.t - st['frozen_at'] >= FROZEN_POWDER_EVERY:
            st['frozen_at'] = sim.t
            sim.hit('Frozen Powder', p.attack_power * FROZEN_POWDER_AP, 'frost', 'spell', rune=True,
                    targets=FROZEN_POWDER_TARGETS)
        if pick(2, 'Efficient Duelist') and sim.t - st['efficient_at'] >= EFFICIENT_EVERY:
            st['efficient_at'] = sim.t
            sim.gain('energy', PISTOL_COST)
        if pick(2, 'Arcane Powder'):
            st['arcane_until'] = sim.t + ARCANE_POWDER_SECONDS
        st['cp'] = min(5, st['cp'] + 1)

    # ---- finishers -----------------------------------------------------------------------------------------------
    def eviscerate(sim):
        cp, st['cp'] = st['cp'], 0
        if rune and st['opening_until'] > sim.t:
            eyes = pick(1, 'Between the Eyes')
            st['aim'] = min(EYES_MOST if eyes else EVISCERATE_MOST, (EYES_STEP if eyes else EVISCERATE_STEP) * cp)
            st['aim_until'] = sim.t + 8.0
        sim.hit('Eviscerate', (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * p.attack_power * cp)
                * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')

    def slice_and_dice(sim):
        cp, st['cp'] = st['cp'], 0
        st['snd_until'] = sim.t + 6.0 + 15.0 * cp / 5.0                # SpellDuration 185: 6 to 21 sec

    def broadside(sim):
        cp, st['cp'] = st['cp'], 0
        blast = p.attack_power * (BROADSIDE_AP + BROADSIDE_AP_PER_POINT * cp)
        for i in range(BROADSIDE_BLASTS):
            sim.at(0.25 * i, lambda s: s.hit('Broadside', blast, 'fire', 'spell', rune=True,
                                             targets=BROADSIDE_TARGETS))

    # ---- spells --------------------------------------------------------------------------------------------------
    def fire_blast(sim):
        sim.hit('Fire Blast', (D.effect(FIRE_BLAST, 0) + D.coefficient(FIRE_BLAST) * p.spell_power) * PLAYER_POWER,
                'fire', 'spell')
        if rune:
            loaded = pick(1, 'Loaded Powder')
            st['powder_until'] = sim.t + (LOADED_POWDER_SECONDS if loaded else 8.0)
            st['powder_loads'] = LOADED_POWDER_LOADS if loaded else 1

    def arcane_shot(sim):
        sim.hit('Arcane Shot', (D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * p.attack_power) * PLAYER_POWER,
                'arcane', 'ranged')

    def icy_touch(sim):
        st['ff_until'] = sim.t + D.duration(FROST_FEVER)
        sim.hit('Icy Touch (enabler)', (D.effect(IT, 0) + D.coefficient(IT, 'ap') * p.attack_power) * PLAYER_POWER,
                'frost', 'spell')
        ff_gen[0] += 1
        gen = ff_gen[0]
        tick = D.effect(FROST_FEVER, 0) + 0.06325 * p.attack_power      # spell_bonus_data 55095
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: ff_gen[0] == gen and s.hit('Frost Fever (enabler)', tick * PLAYER_POWER,
                                                                 'frost', 'dot'))

    def rotation(sim):
        t = sim.t
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if pick(1, 'Frozen Powder') and st['ff_until'] <= t:
            return lambda: sim.use('Icy Touch', icy_touch)
        if not rune:
            if sim.ready('Arcane Shot'):
                return lambda: sim.use('Arcane Shot', arcane_shot, cooldown=D.cooldown(ARCANE))
            if st['cp'] >= 5:
                if st['snd_until'] <= t + 2.0:
                    return strike(ENERGY['snd'], 'Slice and Dice', slice_and_dice)
                return strike(ENERGY['evis'], 'Eviscerate', eviscerate)
            return strike(ENERGY['ss'], 'Sinister Strike', sinister)
        opening = st['opening_until'] > t
        if opening and sim.ready('Pistol Shot'):
            if st['cp'] >= 5:
                if sim.ready('Broadside'):
                    return strike(ENERGY['broadside'], 'Broadside',
                                  lambda s: (broadside(s), s.start_cooldown('Broadside', BROADSIDE_COOLDOWN)))
                return strike(ENERGY['evis'], 'Eviscerate', eviscerate)
            return strike(ENERGY['pistol'], 'Pistol Shot',
                          lambda s: (pistol(s), s.start_cooldown('Pistol Shot', D.cooldown(PISTOL))))
        if st['cp'] >= 5:
            if sim.ready('Broadside'):
                return strike(ENERGY['broadside'], 'Broadside',
                              lambda s: (broadside(s), s.start_cooldown('Broadside', BROADSIDE_COOLDOWN)))
            if sim.cooldown_left('Broadside') < POOL_FOR_BROADSIDE and sim.target.count > 1:
                return None                                         # rework's rotation: pool for Broadside
            if st['snd_until'] <= t + 2.0:
                return strike(ENERGY['snd'], 'Slice and Dice', slice_and_dice)
            return strike(ENERGY['evis'], 'Eviscerate', eviscerate)
        return strike(ENERGY['sabre'], 'Sabre Slash', sabre)

    sim.run(rotation)
