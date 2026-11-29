"""Rune of the Wild Hunt (33), hunter with a pet: src/runes.cpp Unleash (7087), KillCommand (7119), HuntArcane
(7130), HuntStorm (7144), HuntCharge (7160), BestialWrath (7180), WrathTick (7189); the Spectral Beast's AI
npc_titan_rune_spectral_beast (14481: its bite 14499, Bite 14565, Farewell 14620, SetData 14508); constants
runes.cpp:1484-1502.

LEVEL 60: Kill Command's trainer level is 66 (trainer_spell 34026), but a Hero's ability first learned past 60 comes
at 40 + its level past 60 (wildcard.cpp:843, Reachable): Kill Command from 46, so a level 60 Hero has it (a beast for
10 sec on its 60 sec cooldown, 5 sec in Bestial Wrath) besides Bestial Wrath's (a beast a second while it lasts: 10
of them, 4 sec each, every 2 min). KILL_COMMAND = False plays a Hero who has not rolled it, for comparison.

The Hero: a local copy of Dixecups with a 2.8 sec bow (the two-hander's bare damage a second), ranged attack power =
attack power (1028); no ammo. The pet (a level 60 hunter pet, AC Pet::InitStatsForLevel and Guardian::
UpdateAttackPowerAndDamage): pet_levelstats 60's 136 Strength (2 x 136 - 20 attack power) plus 22% of the Hero's
ranged attack power, 45-75 weapon damage, 2.0 sec swings, happy (25% more): 160 a swing; Claw (25 Focus) on 6 Focus
a second (24 every 4 sec). Bestial Wrath: the pet 50% more for 10 sec. A Spectral Beast bites for 60% of the pet's
swing as it was when the beast came (Bestial Wrath's 50% in it: BITE_SHARE x max(swing, 2 x level)), 0.3 sec after
it comes and every 1.5 sec, its farewell 0.8 sec before it ends.
Rotation: Rapid Fire at the pull, Hunter's Mark on the target before it (beasts 15% more), Serpent Sting kept up,
Bestial Wrath on cooldown, Arcane Shot, Multi-Shot on cooldown, Steady Shot otherwise, Auto Shot throughout.

Approximations: hits are expected values; a beast's bite (91132, Physical, from a creature) lands as a spell (4%
miss), crits as a creature's spell (5%, 50% more), goes through armor, then rune power. The target never dies.
Pack: 5 enemies within 5 yards of the prey. Enablers kept up only when their option is picked: Icy Touch for Frost
Fever (Frostfang), Lightning Bolt (Storm Hunt: once a 6 sec while beasts hunt), Mend Pet before Bestial Wrath
(Healing Companion): their own damage counted ('(enabler)'). Mana not modelled.
Options that do nothing here: Hunter's Command and Blood Scent (the prey never dies or changes), Healing Companion's
heal (its bite is modelled).
"""

import dataclasses

import data as D
from profiles import MELEE as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 33, 'Wild Hunt', 'damage', 'dixecups'
SLOTS = [
    ['Alpha Predator', 'Pack Ravager', 'Ghostfang', 'Marked Alpha', 'Frostfang'],
    ['Fixed Prey', "Hunter's Command", 'Blood Scent', 'Arcane Hunt', 'Storm Hunt'],
    ['Final Pounce', 'Frenzied Farewell', 'Parting Howl', 'Marked Finale', 'Healing Companion'],
]
KILL_COMMAND = True             # trainer level 66, a Hero's from 46 (wildcard.cpp:843, Reachable)

_AP_PART = DIXECUPS.attack_power / 14.0
HUNTER = dataclasses.replace(DIXECUPS, name='Dixecups (bow)', ranged_attack_power=DIXECUPS.attack_power,
                             ranged=tuple([(v - _AP_PART * DIXECUPS.weapon[2]) * 2.8 / DIXECUPS.weapon[2]
                                           + _AP_PART * 2.8 for v in DIXECUPS.weapon[:2]] + [2.8]))

# The pet (Pet::InitStatsForLevel, Guardian::UpdateAttackPowerAndDamage / UpdateDamagePhysical, pet_levelstats 1/60).
PET_LEVEL, PET_STRENGTH, PET_SPEED, PET_HAPPY, PET_OWNER_RAP = 60, 136, 2.0, 1.25, 0.22
PET_FOCUS_REGEN, CLAW_FOCUS = 24 / 4.0, 25     # CreatureData.h PET_FOCUS_REGEN_INTERVAL, Creature.cpp:1012
CLAW, CLAW_AP = 3009, 0.07                      # pet Claw at 56; spell_bonus_data 16827: 0.07 AP

# runes.cpp:1484-1502
BEAST_SECONDS, WRATH_BEAST_SECONDS, WRATH_CALL, WRATH_KILL_COMMAND = 10.0, 4.0, 1.0, 5.0
MAX_BEASTS, BITE_EVERY, FIRST_BITE, FAREWELL_SPACING, FAREWELL_BITES = 8, 1.5, 0.3, 0.15, 4
BITE_SHARE, ALPHA_PREDATOR, RAVAGER_SHARE, GHOSTFANG_SHARE = 0.6, 1.3, 0.5, 0.25
POUNCE, FAREWELL_SHARE, GHOSTFANG_SECONDS, RAVAGER_TARGETS = 2.0, 0.6, 4.0, 2
HUNT_MARK, ARCANE_CHARGE, ARCANE_HUNT, MARKED_ALPHA_SHARE = 1.15, 1.2, 1.4, 0.5
FROSTFANG_RAP, FIXED_PREY, STORM_HUNT_SP, MARKED_FINALE_RAP = 0.1, 1.2, 0.2, 0.35
MARKED_FINALE_SHARE, COMPANION_RAP = 0.4, 0.25
HUNT_CHARGE_SECONDS, STORM_HUNT_EVERY = 6.0, 6.0
PARTING_HOWL, PARTING_SECONDS = 1.3, 6.0        # 91135: the pet 30% more, 6 sec
BITE_CRIT = 0.05                                # a creature's spell crit (approximation)

ARCANE, STEADY, MULTI, SERPENT = D.rank_at(3044), D.rank_at(56641), D.rank_at(2643), D.rank_at(1978)
BESTIAL_WRATH, RAPID_FIRE, LIGHTNING_BOLT, IT, FROST_FEVER = (D.rank_at(19574), D.rank_at(3045), D.rank_at(403),
                                                              D.rank_at(45477), 55095)
SERPENT_TICK_RAP = D.coefficient(SERPENT, 'ap_dot')       # spell_bonus_data 1978: 0.04


def simulate(sim, picks):
    sim.p = HUNTER
    p = sim.p
    rap = p.ranged_attack_power
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(sting_until=-1.0, rapid_until=-1.0, wrath_until=-1.0, howl_until=-1.0, charge_until=-1.0,
              storm_charge=-1.0, storm_at=-99.0, ff_until=-1.0, mend_until=-1.0, beasts=[], ghost_until=-1.0,
              ghost_tick=0.0, ghost_running=False, sting_gen=0, ff_gen=0)
    sim.resource('focus', 100, 100, PET_FOCUS_REGEN)
    others = sim.target.count - 1
    weapon = (p.ranged[0] + p.ranged[1]) / 2.0

    # ---- the pet -----------------------------------------------------------------------------------------------
    pet_ap = 2 * PET_STRENGTH - 20 + PET_OWNER_RAP * rap
    pet_weapon = (PET_LEVEL - PET_LEVEL // 4 + PET_LEVEL + PET_LEVEL // 4) / 2.0      # 45-75 at 60
    pet_swing = (pet_weapon + pet_ap / 14.0 * PET_SPEED) * PET_HAPPY

    def pet_mult():
        return ((1.5 if st['wrath_until'] > sim.t else 1.0)
                * (PARTING_HOWL if st['howl_until'] > sim.t else 1.0))

    def pet_auto(sim):
        sim.hit('Pet', pet_swing * pet_mult(), 'physical', 'auto')
        sim.at(PET_SPEED, pet_auto)
    sim.at(0.0, pet_auto)

    def pet_claw(sim):
        if sim.has('focus', CLAW_FOCUS):
            sim.spend('focus', CLAW_FOCUS)
            sim.hit('Pet', (D.effect(CLAW, 0) + CLAW_AP * pet_ap) * pet_mult(), 'physical', 'melee')
        sim.at(1.5, pet_claw)
    sim.at(0.5, pet_claw)

    def auto_shot(sim):
        sim.hit('Auto Shot', weapon, 'physical', 'ranged')
        sim.at(p.ranged[2] / (1.4 if st['rapid_until'] > sim.t else 1.0), auto_shot)
    sim.at(0.0, auto_shot)

    # ---- the beasts --------------------------------------------------------------------------------------------
    def bite_hit(sim, amount, source='Spectral Bite', targets=1):
        return sim.hit(source, amount, 'physical', 'spell', targets=targets, rune=True, crit=BITE_CRIT)

    def ghostfang(sim, tick):
        st['ghost_tick'], st['ghost_until'] = tick, sim.t + GHOSTFANG_SECONDS
        if not st['ghost_running']:
            st['ghost_running'] = True

            def tick_fn(s):
                if st['ghost_until'] < s.t - 1e-6:
                    st['ghost_running'] = False
                    return
                s.hit('Ghostfang', st['ghost_tick'], 'bleed', 'dot', rune=True)       # 91134 ignores armor
                if st['ghost_until'] > s.t + 1e-6:
                    s.at(1.0, tick_fn)
                else:
                    st['ghost_running'] = False
            sim.at(1.0, tick_fn)

    def bite(sim, beast, share, source='Spectral Bite'):
        amount = beast['bite'] * share * (ALPHA_PREDATOR if pick(0, 'Alpha Predator') else 1.0) \
            * (FIXED_PREY if pick(1, 'Fixed Prey') else 1.0) * HUNT_MARK
        if st['charge_until'] > sim.t:
            st['charge_until'] = -1.0
            amount *= ARCANE_HUNT if pick(1, 'Arcane Hunt') else ARCANE_CHARGE
        bite_hit(sim, amount, source)
        if st['storm_charge'] > sim.t:
            st['storm_charge'] = -1.0
            sim.hit('Storm Hunt', p.spell_power * STORM_HUNT_SP, 'nature', 'spell', rune=True, crit=BITE_CRIT)
        if pick(0, 'Frostfang') and st['ff_until'] > sim.t:
            sim.hit('Frostfang', rap * FROSTFANG_RAP, 'frost', 'spell', rune=True, crit=BITE_CRIT)
        if pick(0, 'Marked Alpha') and others:
            bite_hit(sim, amount * MARKED_ALPHA_SHARE)
        if pick(0, 'Pack Ravager') and others:
            bite_hit(sim, amount * RAVAGER_SHARE, targets=min(RAVAGER_TARGETS, others))
        if pick(0, 'Ghostfang'):
            ghostfang(sim, amount * GHOSTFANG_SHARE)

    def farewell(sim, beast):
        if pick(2, 'Parting Howl'):
            st['howl_until'] = sim.t + PARTING_SECONDS
        elif pick(2, 'Marked Finale'):
            pounce = rap * MARKED_FINALE_RAP
            bite_hit(sim, pounce, 'Final Pounce')
            if others:
                bite_hit(sim, pounce * MARKED_FINALE_SHARE, targets=min(RAVAGER_TARGETS, others))
        elif pick(2, 'Healing Companion'):
            if st['mend_until'] > sim.t:
                bite_hit(sim, rap * COMPANION_RAP)
        elif pick(2, 'Final Pounce'):
            bite(sim, beast, POUNCE, 'Final Pounce')
        elif pick(2, 'Frenzied Farewell'):
            for i in range(FAREWELL_BITES):
                sim.at(i * FAREWELL_SPACING, lambda s: beast['alive'] and bite(s, beast, FAREWELL_SHARE))

    def unleash(sim, seconds):
        live = [b for b in st['beasts'] if b['alive']]
        if len(live) >= MAX_BEASTS:
            live[0]['alive'] = False                    # the oldest goes, no farewell
            live = live[1:]
        beast = {'alive': True, 'bite': max(pet_swing * (1.5 if st['wrath_until'] > sim.t else 1.0),
                                            2.0 * p.level) * BITE_SHARE}
        st['beasts'] = live + [beast]
        sim.counts['Spectral Beast'] += 1
        end = sim.t + seconds

        def biting(s):
            if beast['alive'] and s.t < end - 1e-6:
                bite(s, beast, 1.0)
                s.at(BITE_EVERY, biting)
        sim.at(FIRST_BITE, biting)
        sim.at(seconds - FAREWELL_BITES * FAREWELL_SPACING - 0.2, lambda s: beast['alive'] and farewell(s, beast))

        def gone(s):
            beast['alive'] = False
        sim.at(seconds, gone)

    def any_beast():
        return any(b['alive'] for b in st['beasts'])

    # ---- the Hero ----------------------------------------------------------------------------------------------
    sting_tick = D.effect(SERPENT, 0) + SERPENT_TICK_RAP * rap

    def serpent(sim):
        st['sting_until'] = sim.t + D.duration(SERPENT)
        st['sting_gen'] += 1
        gen = st['sting_gen']
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: st['sting_gen'] == gen and s.hit('Serpent Sting', sting_tick, 'nature', 'dot'))

    def arcane(sim):
        sim.hit('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap, 'arcane', 'ranged')
        if rune and any_beast():
            st['charge_until'] = sim.t + HUNT_CHARGE_SECONDS

    def multi(sim):
        sim.hit('Multi-Shot', weapon + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
                targets=3)

    def steady(sim):
        sim.hit('Steady Shot', weapon + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')

    def bestial_wrath(sim):
        st['wrath_until'] = sim.t + D.duration(BESTIAL_WRATH)
        if rune:
            if KILL_COMMAND and sim.cooldown_left('Kill Command') > WRATH_KILL_COMMAND:
                sim.start_cooldown('Kill Command', WRATH_KILL_COMMAND)
            for i in range(int(D.duration(BESTIAL_WRATH) / WRATH_CALL)):
                sim.at(i * WRATH_CALL, lambda s: unleash(s, WRATH_BEAST_SECONDS))

    def kill_command(sim):
        if rune:
            unleash(sim, BEAST_SECONDS)
            if st['wrath_until'] > sim.t:
                sim.start_cooldown('Kill Command', WRATH_KILL_COMMAND)

    def lightning_bolt(sim):
        sim.hit('Lightning Bolt (enabler)', D.effect(LIGHTNING_BOLT, 0) + D.coefficient(LIGHTNING_BOLT) * p.spell_power,
                'nature', 'spell')
        if any_beast() and sim.t - st['storm_at'] >= STORM_HUNT_EVERY:
            st['storm_at'] = sim.t
            st['storm_charge'] = sim.t + STORM_HUNT_EVERY

    def icy_touch(sim):
        st['ff_until'] = sim.t + D.duration(FROST_FEVER)
        sim.hit('Icy Touch (enabler)', D.effect(IT, 0) + D.coefficient(IT, 'ap') * p.attack_power, 'frost', 'spell')
        st['ff_gen'] += 1
        gen = st['ff_gen']
        tick = D.effect(FROST_FEVER, 0) + 0.06325 * p.attack_power      # spell_bonus_data 55095
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: st['ff_gen'] == gen and s.hit('Frost Fever (enabler)', tick, 'frost', 'dot'))

    def mend_pet(sim):
        st['mend_until'] = sim.t + D.duration(D.rank_at(136))

    def rotation(sim):
        t = sim.t
        if t < 1e-6 and sim.ready('Rapid Fire'):
            st['rapid_until'] = t + D.duration(RAPID_FIRE)
            return lambda: sim.use('Rapid Fire', cooldown=D.cooldown(RAPID_FIRE), gcd=0)
        if sim.ready('Bestial Wrath'):
            if pick(2, 'Healing Companion') and st['mend_until'] < t + D.duration(BESTIAL_WRATH):
                return lambda: sim.use('Mend Pet', mend_pet)
            return lambda: sim.use('Bestial Wrath', bestial_wrath, cooldown=D.cooldown(BESTIAL_WRATH), gcd=0)
        if KILL_COMMAND and sim.ready('Kill Command'):
            return lambda: sim.use('Kill Command', kill_command, cooldown=D.cooldown(34026), gcd=0)
        if st['sting_until'] <= t:
            return lambda: sim.use('Serpent Sting', serpent)
        if pick(0, 'Frostfang') and st['ff_until'] <= t:
            return lambda: sim.use('Icy Touch', icy_touch)
        if pick(1, 'Storm Hunt') and any_beast() and t - st['storm_at'] >= STORM_HUNT_EVERY:
            return lambda: sim.use('Lightning Bolt', lightning_bolt, cast=D.cast_time(LIGHTNING_BOLT))
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane, cooldown=D.cooldown(ARCANE))
        if sim.ready('Multi-Shot'):
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY), hasted_cast=False)

    sim.run(rotation)
