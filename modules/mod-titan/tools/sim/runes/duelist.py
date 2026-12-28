"""Rune of the Duelist (42), rogue (Combat), after its rework (Syrei, 2026-12-24): src/runes.cpp's Duelist section
(RoundsMost, SetRounds, LoadRounds, DuelistCoup, FirePistol, PistolTarget, DuelistTick, FireBroadside, TeachDuelist),
the scripts spell_titan_rune_pistol_shot and spell_titan_rune_broadside, LegendaryRunes::FinisherSpent (from
combo_points.cpp's ComboPoints::Spent); its constants after enum DuelistModifier in runes.cpp. Pistol Shot (Arcane
Shot's place) is always ready: 40 Energy, no cooldown (client-patch/patch_runes.py PISTOL_SHOT), 500% of attack power
and a combo point. Every combo point gained has a 15% chance (Quick Draw 25%) to fire it again on its own (its own
point firing none). Every finisher loads a Round in the Chamber a point spent (15 at most; Quick Draw 8, Deep
Magazine 25; Hair Trigger 1 more for 5 points). Broadside (Rapid Fire's place; no Energy, 10 sec, Deep Magazine 25:
patch_runes.py BROADSIDE, runes.cpp DEEP_MAGAZINE_MORE_MS) fires them: a cannonball every 0.2 sec, 40% of attack
power as Fire on a random enemy within 10 yards (Deep Magazine's 30% more). Neither spell's numbers are read from
Spell.dbc here (the patched one predates the rework).

The Hero here spends about a finisher every 18 sec (Energy alone, no Rogue talents), so even 25 sec of cooldown rarely fills
15 Rounds: the chamber's size alone is worth nothing, and Deep Magazine's cannonballs deal 30% more to pay for its
cooldown (the draft's "fewer, bigger broadsides" made literal).

The Hero (level 60) keeps Dixecups' two-hander (Sinister Strike takes any weapon; 3.3 normalized). Arcane Shot (and
Pistol Shot in its place) wants a ranged weapon: one is assumed in the slot (its damage unused). Fire Blast is the
Hero's in both runs.
Baseline: Sinister Strike (30 Energy for a Hero) to 5 points; Slice and Dice at 5 points when it has under 2 sec left,
else Eviscerate; Arcane Shot and Fire Blast on cooldown. With the rune: Pistol Shot is the generator (the rune's own,
in Arcane Shot's place; Sinister Strike is not used with it), the same finishers at 5 points, Broadside when ready
and loaded (with Between the Eyes held until the chamber would overflow, its streaks longer), Fire Blast on cooldown.

Approximations: hits and procs are expected values, combo points and Energy deterministic; the automatic shots come
from a running 15% (Quick Draw 25%) share of the points gained (one fired each time it passes a whole shot). A combo
point past 5 is no gain (DuelistTick sees none). Pack: 5 enemies close together, all within 10 yards of the Hero:
each cannonball strikes any of the 5 alike; Grapeshot finds 3 others within 4 yards of it, Scattershot's 45-degree
cone 2 of the 4 others, Powder Keg's 8 yards all 5. Between the Eyes: the expected bonus of each cannonball, its
streak on one enemy (in a pack, the same one again 1 time in 5). The rune's spells (Pistol Shot 91383, the
cannonball 91372, Grapeshot 91838, Powder Keg 91837) cannot crit (SPELL_ATTR2_CANT_CRIT). Coup de Grace: the enemies
fall evenly over the fight, so below 35% health is its last 35%. Rogue talents and poisons not modelled; mana not
modelled.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 42, 'Duelist', 'damage', 'dixecups'
SLOTS = [
    ['Grapeshot', 'Scattershot', 'Powder Keg'],
    ['Heavy Caliber', 'Between the Eyes', 'Coup de Grâce'],
    ['Quick Draw', 'Deep Magazine', 'Hair Trigger'],
]

PLAYER_POWER = 1.0              # rune_power.cpp:35's 1.3 on a player's non-rune hits: the engine applies it
# hero_resources.cpp titan_hero_damage_tuning (Sinister Strike, Eviscerate): every Rogue ability 30% more, then 300%
# more (hero_tuning.h ROGUE_ABILITY_SHARE x ROGUE_ABILITY_BOOST); a builder (Sinister Strike) 50% more on top
# (ROGUE_BUILDER_MORE). Until 2026-12-28 this read 1.3 alone: the 300% (2026-12-23) had not reached the simulation.
ROGUE_SHARE = 1.3 * 4.0
ROGUE_BUILDER_MORE = 1.5
TWO_HAND_NORMALIZED = 3.3

# runes.cpp, the Duelist's tuning (after enum DuelistModifier)
AUTO_PISTOL, QUICK_DRAW_CHANCE = 0.15, 0.25                     # AUTO_PISTOL_PCT, QUICK_DRAW_PCT
PISTOL_AP, HEAVY_CALIBER = 5.0, 1.25                            # PISTOL_AP, HEAVY_CALIBER
ROUNDS_MOST, QUICK_DRAW_ROUNDS, DEEP_MAGAZINE_ROUNDS = 15, 8, 25
CANNONBALL_AP, CANNONBALL_SPACING = 1.2, 0.2                    # CANNONBALL_AP, CANNONBALL_SPACING_MS
BROADSIDE_COOLDOWN, DEEP_MAGAZINE_MORE = 10.0, 15.0             # patch_runes.py BROADSIDE; DEEP_MAGAZINE_MORE_MS
DEEP_MAGAZINE_BALL = 1.3                                        # DEEP_MAGAZINE_BALL: its cannonballs more
GRAPESHOT_SHARE, GRAPESHOT_NEAR = 0.55, 3                       # GRAPESHOT_SHARE (4 yards: 3 of the 4 others)
SCATTER_SHARE, SCATTER_IN_CONE = 0.3, 2                         # SCATTER_SHARE (the cone: 2 of the 4 others)
POWDER_KEG_BALLS = 2                                            # POWDER_KEG_BALLS (8 yards: all 5)
EYES_STEP, EYES_MOST = 0.1, 1.0                                 # EYES_STEP, EYES_MOST
COUP_PCT, COUP = 0.35, 1.5                                      # DUELIST_COUP_PCT, DUELIST_COUP
HAIR_TRIGGER_POINTS, HAIR_TRIGGER_MORE, HAIR_TRIGGER_SECONDS = 5, 1, 20.0
PISTOL_COST = 40                                                # patch_runes.py PISTOL_SHOT

SS, EVIS, SND, ARCANE, FIRE_BLAST = (D.rank_at(1752), D.rank_at(2098), D.rank_at(5171), D.rank_at(3044),
                                     D.rank_at(2136))
ENERGY = {'ss': 30, 'evis': D.row(EVIS)[D.F['ManaCost']], 'snd': D.row(SND)[D.F['ManaCost']],
          'pistol': PISTOL_COST}
SND_HASTE = D.effect(SND, 1) / 100.0
EVIS_PER_POINT = D._float(D.row(EVIS)[D.E['ComboPoints']])
EVIS_AP = 0.07                  # SpellEffects.cpp:570


def eyes_bonus(index, enemies):
    """Between the Eyes' expected bonus on a volley's cannonball (0-based index): its streak on one enemy, each
    cannonball on any of the enemies alike."""
    if enemies <= 1:
        return min(EYES_MOST, EYES_STEP * index)
    same = 1.0 / enemies
    total = 0.0
    for streak in range(index + 1):
        chance = same ** streak * ((1.0 - same) if streak < index else 1.0)
        total += chance * min(EYES_MOST, EYES_STEP * streak)
    return total


def simulate(sim, picks):
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(cp=0, snd_until=-1.0, rounds=0, rounds_at=-99.0, proc=0.0)
    sim.resource('energy', 100, 100, 10)
    enemies = sim.target.count
    others = enemies - 1
    most = (DEEP_MAGAZINE_ROUNDS if pick(2, 'Deep Magazine')
            else QUICK_DRAW_ROUNDS if pick(2, 'Quick Draw') else ROUNDS_MOST)
    chance = QUICK_DRAW_CHANCE if pick(2, 'Quick Draw') else AUTO_PISTOL
    cooldown = BROADSIDE_COOLDOWN + (DEEP_MAGAZINE_MORE if pick(2, 'Deep Magazine') else 0.0)
    hair = pick(2, 'Hair Trigger')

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

    def coup(sim):
        return pick(1, 'Coup de Grâce') and sim.t >= sim.duration * (1.0 - COUP_PCT)

    def expire(sim):
        if hair and st['rounds'] and sim.t - st['rounds_at'] >= HAIR_TRIGGER_SECONDS:
            st['rounds'] = 0

    # ---- builders ------------------------------------------------------------------------------------------------
    def gain(points):
        """Combo points gained (none past 5): how many."""
        before = st['cp']
        st['cp'] = min(5, st['cp'] + points)
        return st['cp'] - before

    def sinister(sim):
        sim.hit('Sinister Strike', (sim.normalized('main', TWO_HAND_NORMALIZED) + D.effect(SS, 0))
                * ROGUE_SHARE * ROGUE_BUILDER_MORE * PLAYER_POWER, 'physical', 'melee')
        gain(1)

    def shot(sim):
        """FirePistol: the shot on its target, Scattershot's cone, its combo point (gained or not)."""
        amount = p.attack_power * PISTOL_AP * (HEAVY_CALIBER if pick(1, 'Heavy Caliber') else 1.0)
        if coup(sim):
            amount *= COUP
        sim.hit('Pistol Shot', amount, 'physical', 'spell', rune=True, crit=0.0)
        if pick(0, 'Scattershot') and others:
            sim.hit('Pistol Shot (Scattershot)', amount * SCATTER_SHARE, 'physical', 'spell',
                    targets=min(SCATTER_IN_CONE, others), rune=True, crit=0.0)
        return gain(1)

    def pistol(sim):
        # DuelistTick: each point gained a chance to fire on its own; those shots' points fire none.
        st['proc'] += chance * shot(sim)
        while st['proc'] >= 1.0:
            st['proc'] -= 1.0
            shot(sim)

    # ---- finishers: each loads the chamber (LoadRounds) --------------------------------------------------------------
    def load(sim, cp):
        if not rune or not cp:
            return
        expire(sim)
        more = HAIR_TRIGGER_MORE if hair and cp >= HAIR_TRIGGER_POINTS else 0
        st['rounds'] = min(most, st['rounds'] + cp + more)
        st['rounds_at'] = sim.t

    def eviscerate(sim):
        cp, st['cp'] = st['cp'], 0
        sim.hit('Eviscerate', (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * p.attack_power * cp)
                * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
        load(sim, cp)

    def slice_and_dice(sim):
        cp, st['cp'] = st['cp'], 0
        st['snd_until'] = sim.t + 6.0 + 15.0 * cp / 5.0                # SpellDuration 185: 6 to 21 sec
        load(sim, cp)

    # ---- Broadside ------------------------------------------------------------------------------------------------
    def broadside(sim):
        rounds, st['rounds'] = st['rounds'], 0
        ball = p.attack_power * CANNONBALL_AP * (DEEP_MAGAZINE_BALL if pick(2, 'Deep Magazine') else 1.0)
        for i in range(rounds):
            def fire(s, i=i, last=i + 1 == rounds):
                amount = ball * (1.0 + (eyes_bonus(i, enemies) if pick(1, 'Between the Eyes') else 0.0))
                if coup(s):
                    amount *= COUP
                s.hit('Broadside', amount, 'fire', 'spell', rune=True, crit=0.0)
                if pick(0, 'Grapeshot') and others:
                    s.hit('Grapeshot', amount * GRAPESHOT_SHARE, 'fire', 'spell', targets=min(GRAPESHOT_NEAR, others),
                          rune=True, crit=0.0)
                if pick(0, 'Powder Keg') and last:
                    s.hit('Powder Keg', ball * POWDER_KEG_BALLS, 'fire', 'spell', targets=enemies, rune=True,
                          crit=0.0)
            sim.at(CANNONBALL_SPACING * i, fire)

    def broadside_now(sim):
        """Broadside when ready and loaded: at once, except Between the Eyes waits for a full chamber (the next 5-point
        finisher would overflow it), the Rounds about to leave (Hair Trigger) or the fight about to end."""
        expire(sim)
        if not st['rounds'] or not sim.ready('Broadside'):
            return False
        if not pick(1, 'Between the Eyes'):
            return True
        return (st['rounds'] + 5 > most or sim.t > sim.duration - 5.0
                or (hair and sim.t - st['rounds_at'] > HAIR_TRIGGER_SECONDS - 2.0))

    # ---- spells --------------------------------------------------------------------------------------------------
    def fire_blast(sim):
        sim.hit('Fire Blast', (D.effect(FIRE_BLAST, 0) + D.coefficient(FIRE_BLAST) * p.spell_power) * PLAYER_POWER,
                'fire', 'spell')

    def arcane_shot(sim):
        sim.hit('Arcane Shot', (D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * p.attack_power) * PLAYER_POWER,
                'arcane', 'ranged')

    def finisher(t):
        if st['snd_until'] <= t + 2.0:
            return strike(ENERGY['snd'], 'Slice and Dice', slice_and_dice)
        return strike(ENERGY['evis'], 'Eviscerate', eviscerate)

    def rotation(sim):
        t = sim.t
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if not rune:
            if sim.ready('Arcane Shot'):
                return lambda: sim.use('Arcane Shot', arcane_shot, cooldown=D.cooldown(ARCANE))
            if st['cp'] >= 5:
                return finisher(t)
            return strike(ENERGY['ss'], 'Sinister Strike', sinister)
        if broadside_now(sim):
            return lambda: sim.use('Broadside', broadside, cooldown=cooldown, gcd=1.0)
        if st['cp'] >= 5:
            return finisher(t)
        return strike(ENERGY['pistol'], 'Pistol Shot', pistol)

    sim.run(rotation)
