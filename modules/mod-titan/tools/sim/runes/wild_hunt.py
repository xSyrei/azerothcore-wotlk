"""Rune of the Wild Hunt (33), hunter with a pet: src/runes.cpp Unleash, HuntMultiShot, KillCommand, BestialWrath,
WrathTick, CallOfThePack, HuntCharge; npc_titan_rune_spectral_beast (Bite, Tear, Prey, Farewell); its constants (the Wild
Hunt's tuning). The baseline (picks None) is the kit alone.

A Spectral Beast bites every 1.5 sec for 11% of the Hero's ranged attack power, and each bite also tears up to 2
other enemies within 5 yards for 90% as much. Multi-Shot looses a beast at each enemy it hits (3 at most; 10 sec
each), as do Kill Command (10 sec) and Bestial Wrath (one a second, 4 sec each); up to 8 hunt at once (the oldest
goes). A beast whose prey dies hunts on (the Hero's target, else the nearest enemy). The pet's enemy (prey 0, the
main target): 15% more there; Multi-Shot hitting a beast's prey: the next bite there 20% more.

The Hero: the profile with a 2.8 sec bow, ranged attack power = attack power; the pet as before (its own swings and
Claw count in both runs). Kill Command at 46 (wildcard.cpp Reachable).
Approximations: hits are expected values; a bite lands as a creature's spell (4% miss, 5% crit at 50% more), through
armor, then rune power (the beast's strike on the server always lands and cannot crit: about 1.5% less here). The
target never dies (hunting on is not modelled: it only keeps beasts busy).
Pack: 5 enemies within 5 yards of each other: Multi-Shot's 3 beasts on 3 of them, the tear always finds 2 more.
Spirit Bond: the pet's swings and Claw raised by its stacks (its heal not counted).
"""

import dataclasses

import data as D
from profiles import MELEE_HYBRID as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 33, 'Wild Hunt', 'damage', 'dixecups'
SLOTS = [
    ['Alpha Predator', 'Pack Ravager', 'Ghostfang', 'Pack Leader', 'Pack Tactics'],
    ['Fixed Prey', 'Long Hunt', 'Scattering Volley', 'Volley Hunt', 'Call of the Pack'],
    ['Final Pounce', 'Frenzied Farewell', 'Parting Howl', 'Return to Master', 'Spirit Bond'],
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
PET_ENEMY_BITE, VOLLEY_CHARGE, HUNT_CHARGE_SECONDS = 1.15, 1.2, 6.0
# Slot 1
ALPHA_PREDATOR = 1.25
RAVAGER_SHARE, RAVAGER_TARGETS = 1.0, 1000         # Pack Ravager: the tear reaches 3
GHOSTFANG_SHARE, GHOSTFANG_SECONDS = 0.1, 4.0   # a bleed of 10% of the bite a second, 4 sec (one a target)
PACK_LEADER = 1.5                               # the pet's enemy 50% more instead of 15%
PACK_TACTICS_EACH, PACK_TACTICS_MOST = 0.05, 0.25   # 5% a bite for each other beast on its prey
# Slot 2
FIXED_PREY = 1.2
LONG_HUNT_SECONDS, LONG_WRATH_SECONDS = 14.0, 6.0
VOLLEY_TARGETS = 1000                              # Scattering Volley: Multi-Shot on every enemy (a beast at each)
VOLLEY_HUNT = 1.8                               # Multi-Shot: the next bite there 80% more
CALL_OF_THE_PACK, CALL_EVERY = 1.3, 6.0         # Kill Command: every beast on the pet's enemy, next bite 30% more
# Slot 3
POUNCE = 1.5                                    # Final Pounce: 150% of a bite, its tear too
FAREWELL_SHARE = 0.4                            # Frenzied Farewell: 4 bites of 40% (tear too)
PARTING_MULTI_CUT = 1.0                         # Parting Howl: Multi-Shot 1 sec sooner as a beast fades
RETURN_RAP, RETURN_SHARE = 0.45, 0.5            # Return to Master: on the pet's enemy, half to the others near
SPIRIT_BOND, SPIRIT_BOND_SECONDS, SPIRIT_BOND_STACKS = 0.1, 6.0, 3
BITE_CRIT = 0.05                                # a creature's spell crit (approximation)

ARCANE, STEADY, MULTI, SERPENT = D.rank_at(3044), D.rank_at(56641), D.rank_at(2643), D.rank_at(1978)
BESTIAL_WRATH, RAPID_FIRE = D.rank_at(19574), D.rank_at(3045)
SERPENT_TICK_RAP = D.coefficient(SERPENT, 'ap_dot')       # spell_bonus_data 1978: 0.04


def simulate(sim, picks):
    sim.p = HUNTER
    p = sim.p
    rap = p.ranged_attack_power
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(sting_until=-1.0, rapid_until=-1.0, wrath_until=-1.0, howl_until=-1.0, call_at=-99.0, beasts=[],
              ghost_until=-1.0, ghost_tick=0.0, ghost_running=False, sting_gen=0, charged={}, bond=[])
    sim.resource('focus', 100, 100, PET_FOCUS_REGEN)
    others = sim.target.count - 1
    weapon = (p.ranged[0] + p.ranged[1]) / 2.0

    # ---- the pet -----------------------------------------------------------------------------------------------
    pet_ap = 2 * PET_STRENGTH - 20 + PET_OWNER_RAP * rap
    pet_weapon = (PET_LEVEL - PET_LEVEL // 4 + PET_LEVEL + PET_LEVEL // 4) / 2.0      # 45-75 at 60
    pet_swing = (pet_weapon + pet_ap / 14.0 * PET_SPEED) * PET_HAPPY

    def pet_mult():
        bond = len([u for u in st['bond'] if u > sim.t])
        return (1.5 if st['wrath_until'] > sim.t else 1.0) * (1.0 + SPIRIT_BOND * bond)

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
        pets = beast['prey'] == 0
        amount = rap * BITE_RAP * share * (ALPHA_PREDATOR if pick(0, 'Alpha Predator') else 1.0) \
            * (FIXED_PREY if pick(1, 'Fixed Prey') and beast['prey'] == beast['first'] else 1.0)
        prey_amount = amount * ((PACK_LEADER if pick(0, 'Pack Leader') else PET_ENEMY_BITE) if pets else 1.0)
        if st['charged'].pop(beast['prey'], -1.0) > sim.t:
            prey_amount *= VOLLEY_HUNT if pick(1, 'Volley Hunt') else VOLLEY_CHARGE
        if pick(0, 'Pack Tactics'):
            mates = len([b for b in st['beasts'] if b['alive'] and b is not beast and b['prey'] == beast['prey']])
            prey_amount *= 1.0 + min(PACK_TACTICS_MOST, PACK_TACTICS_EACH * mates)
        if beast.get('called') == beast['prey']:
            beast['called'] = None
            prey_amount *= CALL_OF_THE_PACK
        bite_hit(sim, prey_amount, source)
        tear(sim, amount)
        if pick(0, 'Ghostfang'):
            ghostfang(sim, beast['prey'], prey_amount * GHOSTFANG_SHARE)
            if others:
                ghostfang(sim, ('tear', beast['prey']), amount * GHOSTFANG_SHARE, min(CLEAVE_TARGETS, others))

    def farewell(sim, beast):
        if pick(2, 'Parting Howl'):
            sim.reduce_cooldown('Multi-Shot', PARTING_MULTI_CUT)
        elif pick(2, 'Return to Master'):
            pounce = rap * RETURN_RAP
            bite_hit(sim, pounce, 'Final Pounce')
            if others:
                bite_hit(sim, pounce * RETURN_SHARE, 'Final Pounce', targets=others)
        elif pick(2, 'Spirit Bond'):
            live = sorted(u for u in st['bond'] if u > sim.t)
            st['bond'] = (live + [sim.t + SPIRIT_BOND_SECONDS])[-SPIRIT_BOND_STACKS:]
            st['bond'] = [sim.t + SPIRIT_BOND_SECONDS] * len(st['bond'])    # a new stack refreshes them all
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
        beast = {'alive': True, 'prey': prey, 'first': prey, 'called': None}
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

    def multi(sim):
        most = VOLLEY_TARGETS if pick(1, 'Scattering Volley') else MULTI_BEASTS
        sim.hit('Multi-Shot', weapon + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
                targets=most)
        if rune:
            for i in range(min(most, sim.target.count)):
                if any(b['alive'] and b['prey'] == i for b in st['beasts']):
                    st['charged'][i] = sim.t + HUNT_CHARGE_SECONDS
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
            if pick(1, 'Call of the Pack') and sim.t - st['call_at'] >= CALL_EVERY:
                st['call_at'] = sim.t
                for b in st['beasts']:
                    if b['alive']:
                        b['prey'] = b['called'] = 0
            if st['wrath_until'] > sim.t:
                sim.start_cooldown('Kill Command', WRATH_KILL_COMMAND)

    def rotation(sim):
        t = sim.t
        if t < 1e-6 and sim.ready('Rapid Fire'):
            st['rapid_until'] = t + D.duration(RAPID_FIRE)
            return lambda: sim.use('Rapid Fire', cooldown=D.cooldown(RAPID_FIRE), gcd=0)
        if sim.ready('Bestial Wrath'):
            return lambda: sim.use('Bestial Wrath', bestial_wrath, cooldown=D.cooldown(BESTIAL_WRATH), gcd=0)
        if KILL_COMMAND and sim.ready('Kill Command'):
            return lambda: sim.use('Kill Command', kill_command, cooldown=D.cooldown(34026), gcd=0)
        if st['sting_until'] <= t:
            return lambda: sim.use('Serpent Sting', serpent)
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane, cooldown=D.cooldown(ARCANE))
        if sim.ready('Multi-Shot'):
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY), hasted_cast=False)

    sim.run(rotation)
