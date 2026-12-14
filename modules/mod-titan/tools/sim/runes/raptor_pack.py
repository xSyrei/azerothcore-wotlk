"""Rune of the Raptor Pack (90), a new rune (its dossier, runes 86-90): the melee Hunter's (Survival) pack rune.
src/runes.cpp: the Raptor Pack's section (RaptorStrikeRake, RaptorBite, CallRaptors, RaptorLeap, RaptorRake,
RaptorRend, RaptorTick; its constants by the RaptorModifier enum).

Profile 'striker', the Wildfire Trapper's Hunter (runes/wildfire_trapper.py): its two-hander for melee (3.3 sec) and
a 2.8 sec bow for the shots.

The design:
- Raptor Strike that lands rakes every other enemy within 5 yards in front of the Hero (Wide Rake: around) for
  RAKE_SHARE of its hit (94929: the hit's armor already in it, never critting again: MITIGATED_SHARES). Every enemy
  it hit bleeds (Raptor Rend, 94927: REND_AP of attack power over REND_SEC, its ticks 94928 ignoring armor:
  BLEED_TICKS) and gives a Ferocity (FEROCITY_MOST at most, 20 sec).
- Mongoose Bite spends FEROCITY_PER_RAPTOR for each Raptor it calls (RAPTORS_A_CALL at most): a guardian for
  RAPTOR_SEC; RAPTORS_MOST out at once, a new one sending the oldest away.
- A Raptor leaps RAPTOR_FIRST_LEAP sec after it is called (+0.1 sec for each before it in the call), then every
  RAPTOR_LEAP sec, to a bleeding enemy within 15 yards, and rakes it and every enemy within 4 yards of it for
  RAPTOR_RAKE_AP of attack power (94930: a melee blow, melee crit, armor), renewing their Raptor Rend; 20% more on
  enemies slowed by the Hero's Wing Clip (they are leapt to first).

The kit (no rune): the Wildfire Trapper's (melee autos, Raptor Strike on cooldown on the next swing, Serpent Sting
kept up, Black Arrow on cooldown (on packs Explosive Trap in its place when it is better), Arcane Shot on cooldown,
Multi-Shot on packs, Steady Shot the filler), with Mongoose Bite on cooldown (Wrath's needs no dodge: its
CasterAuraState is 0 in Spell.dbc, so the baseline plays it too).

Data (data.py, the patched Spell.dbc at 60): Raptor Strike 14266 (weapon + 140, 6 sec, next swing), Mongoose Bite
14271 (115 + 20% of attack power, 5 sec), Wing Clip 2974 (no cooldown), Frost Trap 13809 (30 sec), Kill Command 34026
(60 sec); the rest as runes/wildfire_trapper.py.

Approximations: expected values. The pack: 5 enemies close together; Raptor Strike's cone (120 degrees, 5 yards)
finds CONE_OTHERS of the other 4, Wide Rake and Clipped Wings (5 yards about the Hero) find all 4, a Raptor's rake (4
yards about its prey) finds RAKE_NEAR_OTHERS of them. A Raptor always finds bleeding prey (Raptor Strike opens the
fight); its rake lands as it leaps (the leap's 0.3 sec flight not counted). Raptor Rend renewed keeps ticking (the
aura's timer runs on: a renewed Rend loses nothing). The Hero fights from behind and is not attacked: Counterattack
(needs a parry), Monkey Rake (dodges) and Pack Guard (Deterrence) give nothing here; Disengage is not played in a
damage rotation; Alpha Leap's leap and stun and Feeding Frenzy's heal deal nothing. Trapped Prey: the Frost Trap is
laid on the pack on cooldown (its ground lasts its 30 sec: the pack is in it from TRAP_SPRING on). Scent of Blood:
Explosive Trap (on packs) burns every enemy. Raptor Command: Kill Command on cooldown sends every Raptor leaping at
once (each then leaps RAPTOR_LEAP sec later). Clipped Wings makes Wing Clip a pack builder: played (on packs) when
Mongoose Bite is ready within a global cooldown and the Hero holds too little Ferocity for a full call (once a
Mongoose Bite: Wing Clip has no cooldown, its mana, not modelled, is what keeps it from being the filler).
"""

import dataclasses

import data as D
from engine import Sim
from profiles import MELEE as STRIKER

RUNE, NAME, ROLE, PROFILE = 90, 'Raptor Pack', 'damage', 'striker'
SLOTS = [
    ['Wide Rake', 'Deep Rend', 'Blood Frenzy', 'Clipped Wings', 'Monkey Rake'],
    ['Matriarch', 'Long Hunt', 'Pack Tactics', 'Raptor Command', 'Trapped Prey'],
    ['Feeding Frenzy', 'Primal Bond', 'Alpha Leap', 'Pack Guard', 'Scent of Blood'],
]

# ---- the core (src/runes.cpp, the Raptor Pack's tuning) ---------------------------------------------------------
FEROCITY_MOST, FEROCITY_PER_RAPTOR = 10, 2          # FEROCITY_MOST, FEROCITY_PER_RAPTOR
RAPTORS_MOST, RAPTORS_A_CALL = 5, 5                 # RAPTORS_MOST, RAPTORS_A_CALL
REND_AP, REND_SEC = 0.15, 6.0                       # RAPTOR_REND_AP, RAPTOR_REND_MS
RAPTOR_SEC, RAPTOR_LEAP, RAPTOR_FIRST_LEAP = 10.0, 1.5, 0.3     # RAPTOR_MS, RAPTOR_LEAP_MS, RAPTOR_FIRST_LEAP_MS
RAKE_SHARE = 0.5                                    # RAKE_SHARE
RAPTOR_RAKE_AP = 0.16                               # RAPTOR_RAKE_AP (the dossier's 0.12)
CLIPPED_MORE = 1.2                                  # RAPTOR_CLIPPED_MORE
# ---- the options ------------------------------------------------------------------------------------------------
DEEP_REND_AP, DEEP_REND_SEC = 0.25, 8.0             # DEEP_REND_AP, DEEP_REND_MS
FRENZY_MOST, FRENZY_PER = 14, 0.02                  # FRENZY_FEROCITY_MOST, BLOOD_FRENZY_PER
MATRIARCH_MORE = 2.0                                # MATRIARCH_MORE
LONG_HUNT_SEC = 15.0                                # RAPTOR_LONG_HUNT_MS
PACK_TACTICS_LEAP = 1.0                             # PACK_TACTICS_LEAP_MS
TRAPPED_MORE = 1.3                                  # TRAPPED_PREY_MORE
# ---- the pack ---------------------------------------------------------------------------------------------------
CONE_OTHERS, RAKE_NEAR_OTHERS = 3, 3
TRAP_SPRING = 2.0
BOW = 2.8

_AP_PART = STRIKER.attack_power / 14.0
HUNTER = dataclasses.replace(STRIKER, name=STRIKER.name + ' (two-hander and bow)',
                             ranged_attack_power=STRIKER.attack_power,
                             ranged=tuple([(v - _AP_PART * STRIKER.weapon[2]) * BOW / STRIKER.weapon[2]
                                           + _AP_PART * BOW for v in STRIKER.weapon[:2]] + [BOW]))

RAPTOR, MONGOOSE, SERPENT, BLACK_ARROW = D.rank_at(2973), D.rank_at(1495), D.rank_at(1978), D.rank_at(3674)
EXPLOSIVE_TRAP = D.rank_at(13812)
MULTI, STEADY, ARCANE = D.rank_at(2643), D.rank_at(56641), D.rank_at(3044)
BLACK_ARROW_MORE = 1.0 + D.effect(BLACK_ARROW, 1) / 100.0       # 6% more from the Hunter


def candidates(picks, count):
    """The rotations tried (the best kept): the Fire trap category on Black Arrow, or (packs) on Explosive Trap."""
    return [{'fire': 'arrow'}, {'fire': 'explosive'}] if count > 1 else [{'fire': 'arrow'}]


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)


def play(sim, picks, policy):
    sim.p = HUNTER
    p = sim.p
    rap = ap = p.attack_power
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    n = sim.target.count
    st = sim.state
    # rend[i]: when enemy i's Raptor Rend ends (0 the target); raptors: [until, matriarch] of each out.
    st.update(sting=-1.0, arrow=-1.0, raptor_queued=False, ferocity=0, ferocity_until=-1.0, rend=[-1.0] * n,
              raptors=[], frost_from=99999.0, frost_until=-1.0, clipped_until=-1.0, gen=0)
    bow = (p.ranged[0] + p.ranged[1]) / 2.0
    most = FRENZY_MOST if has('Blood Frenzy') else FEROCITY_MOST
    rend_ap, rend_sec = (DEEP_REND_AP, DEEP_REND_SEC) if has('Deep Rend') else (REND_AP, REND_SEC)
    rend_tick = ap * rend_ap / rend_sec
    raptor_sec = LONG_HUNT_SEC if has('Long Hunt') else RAPTOR_SEC
    leap_every = PACK_TACTICS_LEAP if has('Pack Tactics') else RAPTOR_LEAP
    near = min(n - 1, RAKE_NEAR_OTHERS)

    def more():
        return BLACK_ARROW_MORE if sim.t < st['arrow'] else 1.0

    def deal(source, amount, school, kind, targets=1, rune_hit=False, landed=None, can_crit=True):
        return sim.hit(source, amount * more(), school, kind, targets=targets, rune=rune_hit, landed=landed,
                       can_crit=can_crit)

    # ---- Ferocity, Raptor Rend --------------------------------------------------------------------------------
    def ferocity():
        if sim.t >= st['ferocity_until']:
            st['ferocity'] = 0
        return st['ferocity']

    def gain(count):
        if rune and count > 0:
            st['ferocity'] = min(most, ferocity() + count)
            st['ferocity_until'] = sim.t + 20.0

    def rend(enemies):
        for i in enemies:
            st['rend'][i] = sim.t + rend_sec

    def rend_ticks(sim):
        bleeding = sum(1 for until in st['rend'] if sim.t <= until + 1e-6)
        if bleeding:
            # 94928: a bleed's tick, armor never reduces it, never crits; rune power's.
            deal('Raptor Rend', rend_tick, 'bleed', 'dot', targets=bleeding, rune_hit=True)

    if rune:
        sim.every(1.0, rend_ticks)

    # ---- Raptor Strike's rake ------------------------------------------------------------------------------
    raptor_bonus = D.effect(RAPTOR, 0)

    def raptor_strike(sim):
        amount = sim.weapon() + raptor_bonus
        if has('Blood Frenzy'):
            amount *= 1.0 + FRENZY_PER * ferocity()
        each = deal('Raptor Strike', amount, 'physical', 'melee')      # landed, crits and armor in it
        if not rune:
            return
        landed = sim.melee_land(True)
        others = min(n - 1, 4 if has('Wide Rake') else CONE_OTHERS)
        if others:
            # 94929: a share of the hit as it landed (armor and crit in it already), rune power's.
            per = each / max(1e-9, landed) / 1.3 * RAKE_SHARE
            deal('Raptor Strike (rake)', per * landed / more(), 'mitigated', 'melee', targets=others,
                 rune_hit=True, landed=1.0, can_crit=False)
        rend(range(1 + others))
        gain(round((1 + others) * landed, 3))

    # ---- the Raptors ---------------------------------------------------------------------------------------
    def rake(sim, matriarch):
        amount = ap * RAPTOR_RAKE_AP * (MATRIARCH_MORE if matriarch else 1.0)
        main, others = amount, amount
        if sim.t < st['clipped_until']:
            main *= CLIPPED_MORE
            if has('Clipped Wings'):
                others *= CLIPPED_MORE
        if has('Trapped Prey') and st['frost_from'] <= sim.t < st['frost_until']:
            main *= TRAPPED_MORE
            others *= TRAPPED_MORE
        # 94930: a melee blow of the rune's (always lands, melee crit, armor), rune power's.
        deal('Raptor Rake', main, 'physical', 'melee', rune_hit=True, landed=1.0)
        if near:
            deal('Raptor Rake', others, 'physical', 'melee', targets=near, rune_hit=True, landed=1.0)
        rend(range(1 + near))

    def leap(sim, raptor):
        if raptor not in st['raptors'] or sim.t >= raptor['until'] - 1e-6:
            return
        rake(sim, raptor['matriarch'])
        raptor['gen'] += 1
        gen = raptor['gen']
        sim.at(leap_every, lambda s: raptor['gen'] == gen and leap(s, raptor))

    def left(sim, raptor):
        if raptor in st['raptors']:
            st['raptors'].remove(raptor)
            if has('Primal Bond'):
                gain(1)

    def call(sim, count):
        for i in range(count):
            while len(st['raptors']) >= RAPTORS_MOST:
                left(sim, st['raptors'][0])
            raptor = {'until': sim.t + raptor_sec, 'matriarch': has('Matriarch') and i == 0, 'gen': 0}
            st['raptors'].append(raptor)
            sim.counts['Raptor'] += 1
            sim.at(RAPTOR_FIRST_LEAP + 0.1 * i, lambda s, r=raptor: leap(s, r))
            sim.at(raptor_sec, lambda s, r=raptor: left(s, r))

    mongoose_hit = D.effect(MONGOOSE, 0) + D.coefficient(MONGOOSE, 'ap') * rap

    def mongoose(sim):
        deal('Mongoose Bite', mongoose_hit, 'physical', 'melee')
        if rune:
            count = min(RAPTORS_A_CALL, int(ferocity() + 1e-6) // FEROCITY_PER_RAPTOR)
            if count:
                st['ferocity'] -= count * FEROCITY_PER_RAPTOR
                call(sim, count)

    def kill_command(sim):
        """Raptor Command: every Raptor leaps at once (its next leap RAPTOR_LEAP sec on)."""
        for raptor in list(st['raptors']):
            raptor['gen'] += 1
            leap(sim, raptor)

    # ---- melee: autos and Raptor Strike (on the next swing) -----------------------------------------------------
    def swing(sim):
        if st['raptor_queued']:
            st['raptor_queued'] = False
            raptor_strike(sim)
        else:
            deal('Auto attack', sim.weapon(), 'physical', 'auto')
        sim.at(sim.hasted(p.weapon[2]), swing)

    sim.at(0.0, swing)

    def raptor_ready(sim):
        if not st['raptor_queued'] and sim.ready('Raptor Strike'):
            st['raptor_queued'] = True
            sim.start_cooldown('Raptor Strike', D.cooldown(RAPTOR))
            sim.counts['Raptor Strike'] += 1

    sim.every(0.1, raptor_ready, first=0.0)
    if has('Raptor Command'):
        sim.every(D.cooldown(D.rank_at(34026)), kill_command, first=1.0)

    # ---- the shots and traps ----------------------------------------------------------------------------------
    sting_tick = D.effect(SERPENT, 0) + D.coefficient(SERPENT, 'ap_dot') * rap

    def sting(sim):
        st['sting'] = sim.t + D.duration(SERPENT)
        st['gen'] += 1
        gen = st['gen']
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: st['gen'] == gen and deal('Serpent Sting', sting_tick, 'nature', 'dot'))

    def black_arrow(sim):
        st['arrow'] = sim.t + D.duration(BLACK_ARROW)
        tick = D.effect(BLACK_ARROW, 0) + D.coefficient(BLACK_ARROW, 'ap_dot') * rap
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: deal('Black Arrow', tick, 'shadow', 'dot'))

    def explosive_trap(sim):
        def blast(s):
            deal('Explosive Trap', D.effect(EXPLOSIVE_TRAP, 0) + D.coefficient(EXPLOSIVE_TRAP, 'ap') * rap, 'fire',
                 'ranged', targets=n)
            if has('Scent of Blood'):
                gain(n)
        sim.at(TRAP_SPRING, blast)
        tick = D.effect(EXPLOSIVE_TRAP, 1) + D.coefficient(EXPLOSIVE_TRAP, 'ap_dot') * rap
        for i in range(1, 11):
            sim.at(TRAP_SPRING + 2.0 * i, lambda s: deal('Explosive Trap', tick, 'fire', 'dot', targets=n))

    def frost_trap(sim):
        st['frost_from'], st['frost_until'] = sim.t + TRAP_SPRING, sim.t + TRAP_SPRING + 30.0

    def wing_clip(sim):
        st['clipped_until'] = sim.t + D.duration(D.rank_at(2974))
        if has('Clipped Wings'):
            rend(range(n))
            gain(n)

    def arcane_shot(sim):
        deal('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap, 'arcane', 'ranged')

    def multi(sim):
        deal('Multi-Shot', bow + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
             targets=min(n, 3))

    def steady(sim):
        deal('Steady Shot', bow + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')

    fire_trap = policy['fire']
    clip_filler = has('Clipped Wings') and n > 1

    def rotation(sim):
        t = sim.t
        if t >= st['sting']:
            return lambda: sim.use('Serpent Sting', sting)
        if sim.ready('Mongoose Bite') and (not rune or ferocity() >= FEROCITY_PER_RAPTOR):
            return lambda: sim.use('Mongoose Bite', mongoose, cooldown=D.cooldown(MONGOOSE))
        if clip_filler and ferocity() < RAPTORS_A_CALL * FEROCITY_PER_RAPTOR \
                and sim.cooldown_left('Mongoose Bite') <= sim.gcd():
            return lambda: sim.use('Wing Clip', wing_clip)
        if sim.ready('Black Arrow'):
            if fire_trap == 'arrow':
                return lambda: sim.use('Black Arrow', black_arrow, cooldown=30.0)
            return lambda: sim.use('Explosive Trap', explosive_trap, cooldown=30.0) or sim.start_cooldown(
                'Black Arrow', 30.0)
        if has('Trapped Prey') and sim.ready('Frost Trap'):
            return lambda: sim.use('Frost Trap', frost_trap, cooldown=D.cooldown(D.rank_at(13809)))
        if sim.ready('Arcane Shot'):
            return lambda: sim.use('Arcane Shot', arcane_shot, cooldown=D.cooldown(ARCANE))
        if n > 1 and sim.ready('Multi-Shot'):
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        if sim.ready('Mongoose Bite') and rune:
            return lambda: sim.use('Mongoose Bite', mongoose, cooldown=D.cooldown(MONGOOSE))
        return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY))

    return sim.run(rotation)
