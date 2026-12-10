"""Rune of the Wild Hunt (33), hunter with a pet: src/runes.cpp Unleash, HuntMultiShot, KillCommand, BestialWrath,
WrathTick, HuntArcane, HuntStorm; npc_titan_rune_spectral_beast (Bite, Tear, Prey, Farewell); its constants (the Wild
Hunt's tuning). The baseline (picks None) is the kit alone.

A Spectral Beast bites every 1.5 sec for 11% of the Hero's ranged attack power, and each bite also tears up to 2
other enemies within 5 yards for 90% as much. Multi-Shot looses a beast at each enemy it hits (3 at most; 10 sec
each), as do Kill Command (10 sec) and Bestial Wrath (one a second, 4 sec each); up to 8 hunt at once (the oldest
goes). A beast whose prey dies hunts on (the Hero's target, else the nearest enemy). Hunter's Mark: 15% more there;
Arcane Shot on a beast's target: the next bite there 20% more.

The Hero: the profile with a 2.8 sec bow, ranged attack power = attack power; the pet as before (its own swings and
Claw count in both runs). Kill Command at 46 (wildcard.cpp Reachable).
Approximations: hits are expected values; a bite lands as a creature's spell (4% miss, 5% crit at 50% more), through
armor, then rune power (the beast's strike on the server always lands and cannot crit: about 1.5% less here). The
target never dies (hunting on is not modelled: it only keeps beasts busy).
Pack: 5 enemies within 5 yards of each other: Multi-Shot's 3 beasts on 3 of them, the tear always finds 2 more.
Enablers kept up only when their option is picked: Icy Touch for Frost Fever (Frostfang), Lightning Bolt (Storm
Hunt), Mend Pet (Healing Companion): their own damage counted ('(enabler)').
"""

import dataclasses

import data as D
from profiles import MELEE_HYBRID as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 33, 'Wild Hunt', 'damage', 'dixecups'
SLOTS = [
    ['Alpha Predator', 'Pack Ravager', 'Ghostfang', 'Marked Alpha', 'Frostfang'],
    ['Fixed Prey', 'Long Hunt', 'Scattering Volley', 'Arcane Hunt', 'Storm Hunt'],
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

# runes.cpp, the Wild Hunt's tuning.
BEAST_SECONDS, WRATH_BEAST_SECONDS, WRATH_CALL, WRATH_KILL_COMMAND = 10.0, 4.0, 1.0, 5.0
MAX_BEASTS, BITE_EVERY, FIRST_BITE, FAREWELL_SPACING, FAREWELL_BITES = 8, 1.5, 0.3, 0.15, 4
BITE_RAP = 0.11                                 # a bite: 11% of ranged attack power
CLEAVE_SHARE, CLEAVE_TARGETS = 0.9, 1000           # the core's tear (Pack Ravager's today)
MULTI_BEASTS = 3                                # Multi-Shot: a beast at each enemy it hits
HUNT_MARK, ARCANE_CHARGE, HUNT_CHARGE_SECONDS = 1.15, 1.2, 6.0
# Slot 1
ALPHA_PREDATOR = 1.25
RAVAGER_SHARE, RAVAGER_TARGETS = 1.0, 1000         # Pack Ravager: the tear reaches 3
GHOSTFANG_SHARE, GHOSTFANG_SECONDS = 0.1, 4.0   # a bleed of 10% of the bite a second, 4 sec (one a target)
MARKED_ALPHA = 1.5                              # the marked target 50% more instead of 15%
FROSTFANG_RAP = 0.025                           # Frost Fever target: 2.5% of ranged attack power as Frost a bite
# Slot 2
FIXED_PREY = 1.2
LONG_HUNT_SECONDS, LONG_WRATH_SECONDS = 14.0, 6.0
VOLLEY_TARGETS = 1000                              # Scattering Volley: Multi-Shot on every enemy (a beast at each)
ARCANE_HUNT = 1.8                               # Arcane Shot: the next bite there 80% more
STORM_HUNT_SP, STORM_HUNT_EVERY = 0.2, 6.0      # spell power: nothing on striker
# Slot 3
POUNCE = 1.5                                    # Final Pounce: 150% of a bite, its tear too
FAREWELL_SHARE = 0.4                            # Frenzied Farewell: 4 bites of 40% (tear too)
PARTING_MULTI_CUT = 1.0                         # Parting Howl: Multi-Shot 1 sec sooner as a beast fades
MARKED_FINALE_RAP, MARKED_FINALE_SHARE = 0.45, 0.5
COMPANION_RAP = 0.4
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
              ghost_tick=0.0, ghost_running=False, sting_gen=0, ff_gen=0, charged=set())
    sim.resource('focus', 100, 100, PET_FOCUS_REGEN)
    others = sim.target.count - 1
    weapon = (p.ranged[0] + p.ranged[1]) / 2.0

    # ---- the pet -----------------------------------------------------------------------------------------------
    pet_ap = 2 * PET_STRENGTH - 20 + PET_OWNER_RAP * rap
    pet_weapon = (PET_LEVEL - PET_LEVEL // 4 + PET_LEVEL + PET_LEVEL // 4) / 2.0      # 45-75 at 60
    pet_swing = (pet_weapon + pet_ap / 14.0 * PET_SPEED) * PET_HAPPY

    def pet_mult():
        return 1.5 if st['wrath_until'] > sim.t else 1.0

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

    ghost = {}

    def ghostfang(sim, prey, tick, n=1):
        g = ghost.setdefault(prey, {'until': -1.0, 'tick': 0.0, 'running': False})
        g['tick'], g['until'] = tick, sim.t + GHOSTFANG_SECONDS
        if not g['running']:
            g['running'] = True

            def tick_fn(s):
                if g['until'] < s.t - 1e-6:
                    g['running'] = False
                    return
                s.hit('Ghostfang', g['tick'], 'bleed', 'dot', rune=True, targets=n)
                s.at(1.0, tick_fn)
            sim.at(1.0, tick_fn)

    def tear(sim, amount):
        if not others:
            return
        share, most = (RAVAGER_SHARE, RAVAGER_TARGETS) if pick(0, 'Pack Ravager') else (CLEAVE_SHARE, CLEAVE_TARGETS)
        bite_hit(sim, amount * share, 'Spectral Tear', targets=min(most, others))

    def bite(sim, beast, share, source='Spectral Bite'):
        marked = beast['prey'] == 0
        amount = rap * BITE_RAP * share * (ALPHA_PREDATOR if pick(0, 'Alpha Predator') else 1.0) \
            * (FIXED_PREY if pick(1, 'Fixed Prey') else 1.0)
        prey_amount = amount * ((MARKED_ALPHA if pick(0, 'Marked Alpha') else HUNT_MARK) if marked else 1.0)
        if st['charge_until'] > sim.t and beast['prey'] in st['charged']:
            st['charged'].discard(beast['prey'])
            prey_amount *= ARCANE_HUNT if pick(1, 'Arcane Hunt') else ARCANE_CHARGE
        bite_hit(sim, prey_amount, source)
        tear(sim, amount)
        if st['storm_charge'] > sim.t:
            st['storm_charge'] = -1.0
            sim.hit('Storm Hunt', p.spell_power * STORM_HUNT_SP, 'nature', 'spell', rune=True, crit=BITE_CRIT)
        if pick(0, 'Frostfang') and st['ff_until'] > sim.t and marked:
            sim.hit('Frostfang', rap * FROSTFANG_RAP, 'frost', 'spell', rune=True, crit=BITE_CRIT)
        if pick(0, 'Ghostfang'):
            ghostfang(sim, beast['prey'], prey_amount * GHOSTFANG_SHARE)
            if others:
                ghostfang(sim, ('tear', beast['prey']), amount * GHOSTFANG_SHARE, min(CLEAVE_TARGETS, others))

    def farewell(sim, beast):
        if pick(2, 'Parting Howl'):
            sim.reduce_cooldown('Multi-Shot', PARTING_MULTI_CUT)
        elif pick(2, 'Marked Finale'):
            pounce = rap * MARKED_FINALE_RAP
            bite_hit(sim, pounce, 'Final Pounce')
            if others:
                bite_hit(sim, pounce * MARKED_FINALE_SHARE, 'Final Pounce', targets=min(2, others))
        elif pick(2, 'Healing Companion'):
            if st['mend_until'] > sim.t:
                bite_hit(sim, rap * COMPANION_RAP, 'Final Pounce')
                tear(sim, rap * COMPANION_RAP)
        elif pick(2, 'Final Pounce'):
            bite(sim, beast, POUNCE, 'Final Pounce')
        elif pick(2, 'Frenzied Farewell'):
            for i in range(FAREWELL_BITES):
                sim.at(i * FAREWELL_SPACING, lambda s: beast['alive'] and bite(s, beast, FAREWELL_SHARE))

    def unleash(sim, seconds, prey=0):
        if pick(1, 'Long Hunt'):
            seconds = LONG_HUNT_SECONDS if seconds >= BEAST_SECONDS else LONG_WRATH_SECONDS
        live = [b for b in st['beasts'] if b['alive']]
        if len(live) >= MAX_BEASTS:
            live[0]['alive'] = False                    # the oldest goes, no farewell
            live = live[1:]
        beast = {'alive': True, 'prey': prey}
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
        if rune and any(b['alive'] and b['prey'] == 0 for b in st['beasts']):
            st['charge_until'] = sim.t + HUNT_CHARGE_SECONDS
            st['charged'] = {0}

    def multi(sim):
        most = VOLLEY_TARGETS if pick(1, 'Scattering Volley') else MULTI_BEASTS
        sim.hit('Multi-Shot', weapon + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
                targets=most)
        if rune:
            for i in range(min(most, sim.target.count)):
                unleash(sim, BEAST_SECONDS, prey=i)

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
