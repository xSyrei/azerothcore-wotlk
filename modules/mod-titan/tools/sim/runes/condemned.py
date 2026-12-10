"""Rune of the Condemned (58), new rune: prototype for .agents/plans/rune-rework/58_Condemned.md (this file is
58_Condemned.sim.py there). Nothing of it is built yet: every constant here is the doc's.

The rune: Rend condemns its target (one at a time, 30 sec); Mortal Strike (two), Overpower (two), Slam and Whirlwind
striking the Condemned carve Wounds into it, up to 5, each raising the Hero's Physical damage to it by 3%. At 5
Wounds (3 below 20% health), Execute can be used on the Condemned at any health: the Sentence, Execute's own hit and
the axe (a rune strike: 70% of attack power for each Wound), the Wounds spent.

The Hero (level 60, Arms) and the kit as in crimson_tempo.py (55_CrimsonTempo.sim.py: the same warrior, the same
rotation without the rune: Mortal Strike, Whirlwind, Slam, Overpower, Execute, Heroic Strike, Cleave, Rend; their
numbers there). Options' spells (Bladestorm, Berserker Rage, Death Wish) only when picked, their own damage counted.
Berserker Rage 18499: 30 sec, free, on the global cooldown (its Rage from damage taken not modelled).

Approximations: as crimson_tempo.py (Overpower: a dodge every 14 sec; health falls evenly over the fight: below 20%
for its last 20%, below 35% for its last 35%). The pack: 5 enemies close together; Whirlwind and Bladestorm's spins
find the Condemned among them; Public Execution's 8 yards all 4 others. Grim Resolve is a heal (no damage). The
Sentence's axe, a Physical rune strike (a Lightning Bolt copy: never misses, cannot crit, through armor), has the
Hero's Physical bonuses (the Wounds' among them) in it. Rotation: Rend when the Condemned mark has a global cooldown
left; the Sentence as soon as the Wounds are there; Mortal Strike, Overpower, Whirlwind, then Slam.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 58, 'Condemned', 'damage', 'striker'
SLOTS = [
    ['Deep Cuts', 'Patient Blade', 'Rending Cuts', 'Measured Slam', 'Cruel Strikes'],
    ['Heavy Sentence', 'Public Execution', 'Bleeding Sentence', 'Sentence of Steel', "Final Sentence"],
    ["Blood Price", 'Grim Resolve', 'Open Wounds', "Berserker's Oath", 'Wrathful Oath'],
]

# ---- the rune's numbers (the doc) ----------------------------------------------------------------------------------
CONDEMNED_S = 30.0
WOUNDS = 5
WOUND_PHYSICAL = 0.03           # a Wound: the Hero's Physical damage to the Condemned
SENTENCE_AP = 0.70               # the axe: of attack power, a Wound spent
MS_WOUNDS = 2
OVERPOWER_WOUNDS = 2            # interaction: Overpower on the Condemned
EXECUTE_RANGE_WOUNDS = 3        # interaction: below 20% health the Sentence needs 3
# Slot 1
DEEP_CUTS = 0.05
PATIENT_WOUNDS, PATIENT_RANGE_WOUNDS = 7, 5
RENDING_CUTS = 0.15             # Rend on the Condemned, a Wound
SLAM_WOUNDS = 2
CRUEL_LESS = 5.0                # Cruel Strikes: Heroic Strike and Cleave on the Condemned, Rage less
# Slot 2
HEAVY_SENTENCE = 0.30
PUBLIC_SHARE, PUBLIC_TARGETS, PUBLIC_MORE = 0.25, 1000, 0.10
BLEEDING_SHARE, BLEEDING_S = 0.15, 6.0
STEEL_SOONER = 30.0             # a Sentence, off Bladestorm's cooldown
REACH_BELOW, REACH_MORE = 0.35, 0.60
# Slot 3
DUE_RAGE = 20
GRIM_RESOLVE_PCT = 4.0
OPEN_WOUNDS = 1
BERSERKER_WOUNDS, BERSERKER_RAGE = 2, 10
WRATH_MS_WOUNDS, WRATH_SOONER = 3, 10.0

# ---- the kit (crimson_tempo.py's) ----------------------------------------------------------------------------------
MS, WW, SLAM, OP, EXECUTE = D.rank_at(12294), D.rank_at(1680), D.rank_at(1464), D.rank_at(7384), D.rank_at(5308)
HS, CLEAVE, REND = D.rank_at(78), D.rank_at(845), D.rank_at(772)
BLADESTORM, DEATH_WISH, BERSERKER_RAGE_SPELL = D.rank_at(46924), D.rank_at(12292), D.rank_at(18499)
GCD = 1.5
COST = {name: D.row(s)[D.F['ManaCost']] / 10.0 for name, s in
        (('Mortal Strike', MS), ('Whirlwind', WW), ('Slam', SLAM), ('Overpower', OP), ('Execute', EXECUTE),
         ('Heroic Strike', HS), ('Cleave', CLEAVE), ('Rend', REND), ('Bladestorm', BLADESTORM),
         ('Death Wish', DEATH_WISH), ('Berserker Rage', BERSERKER_RAGE_SPELL))}
EXECUTE_EXTRA_MOST, EXECUTE_PER_RAGE = 15.0, D._float(D.row(EXECUTE)[D.E['DamageMultiplier']]) * 10.0
EXECUTE_AP, REND_WEAPON = 0.2, 0.2                                      # spell_warr_execute, spell_warr_rend
REND_TICKS, REND_PERIOD = 5, D.amplitude(REND, 0) / 1000.0
DEATH_WISH_MORE = D.effect(DEATH_WISH, 0) / 100.0
OVERPOWER_EVERY, OVERPOWER_WINDOW = 14.0, 5.0
EXECUTE_FROM = 0.8


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(condemned=-1.0, wounds=0, op_until=-1.0, queued=None, swing_at=0.0, rend_until=-1.0, dw_until=-1.0,
              bleed_tick=0.0, bleed_until=-1.0, casting=False, wrath_ms=False)
    sim.resource('rage', 0, 100, 0)
    most = PATIENT_WOUNDS if pick(0, 'Patient Blade') else WOUNDS
    per_wound = DEEP_CUTS if pick(0, 'Deep Cuts') else WOUND_PHYSICAL
    health = (lambda: 1.0 - sim.t / sim.duration)                       # the target's, falling evenly

    def condemned():
        return rune and sim.t < st['condemned']

    def mult(on_condemned=True):
        m = 1.0 + (DEATH_WISH_MORE if sim.t < st['dw_until'] else 0.0)
        if on_condemned and condemned():
            m *= 1.0 + per_wound * st['wounds']
        return m

    def deal(source, amount, kind='melee', targets=1, school='physical'):
        """A Physical hit on the Condemned (and targets - 1 others, without its Wounds)."""
        sim.hit(source, amount * mult(), school, kind)
        if targets > 1:
            sim.hit(source, amount * mult(False), school, kind, targets=targets - 1)

    def carve(count):
        if condemned():
            st['wounds'] = min(most, st['wounds'] + count)

    def sentence_needs():
        if health() < 0.2:
            return PATIENT_RANGE_WOUNDS if pick(0, 'Patient Blade') else EXECUTE_RANGE_WOUNDS
        return most

    def sentence_ready():
        return condemned() and st['wounds'] >= sentence_needs()

    # ---- the Sentence -------------------------------------------------------------------------------------------
    def sentence(wounds):
        amount = wounds * SENTENCE_AP * ap * mult()
        if pick(1, 'Heavy Sentence'):
            amount *= 1.0 + HEAVY_SENTENCE
        if pick(1, 'Public Execution'):
            amount *= 1.0 + PUBLIC_MORE
        if pick(1, "Final Sentence") and health() < REACH_BELOW:
            amount *= 1.0 + REACH_MORE
        sim.hit('Sentence', amount, 'physical', 'spell', rune=True, landed=1.0, crit=0.0)
        if pick(1, 'Public Execution') and n > 1:
            sim.hit('Sentence (Public Execution)', amount * PUBLIC_SHARE, 'physical', 'spell',
                    targets=min(n - 1, PUBLIC_TARGETS), rune=True, landed=1.0, crit=0.0)
        if pick(1, 'Bleeding Sentence'):
            bleed(amount * BLEEDING_SHARE)
        if pick(1, 'Sentence of Steel'):
            sim.reduce_cooldown('Bladestorm', STEEL_SOONER)
        if pick(2, "Blood Price"):
            sim.gain('rage', DUE_RAGE)
        if pick(2, 'Wrathful Oath'):
            sim.reduce_cooldown('Death Wish', WRATH_SOONER)
        st['wounds'] = OPEN_WOUNDS if pick(2, 'Open Wounds') else 0

    def bleed(total):
        left = st['bleed_tick'] * max(0, round(st['bleed_until'] - sim.t)) if sim.t < st['bleed_until'] else 0.0
        st['bleed_tick'] = min(left + total, 2 * total) / BLEEDING_S
        st['bleed_until'] = sim.t + BLEEDING_S

    def bleed_tick(sim):
        if sim.t <= st['bleed_until'] + 1e-6 and st['bleed_tick']:
            sim.hit('Bleeding Sentence', st['bleed_tick'], 'bleed', 'dot', rune=True)
    if pick(1, 'Bleeding Sentence'):
        sim.every(1.0, bleed_tick)

    # ---- the kit's abilities --------------------------------------------------------------------------------------
    def mortal_strike(sim):
        deal('Mortal Strike', sim.normalized() + D.effect(MS, 1))
        carve(WRATH_MS_WOUNDS if pick(2, 'Wrathful Oath') and sim.t < st['dw_until'] else MS_WOUNDS)

    def whirlwind(sim):
        deal('Whirlwind', sim.normalized(), targets=min(n, 4))
        carve(1)

    def slam(sim):
        deal('Slam', sim.weapon() + D.effect(SLAM, 0))
        st['swing_at'] = sim.t + sim.hasted(p.weapon[2])
        carve(SLAM_WOUNDS if pick(0, 'Measured Slam') else 1)

    def overpower(sim):
        deal('Overpower', sim.normalized())
        st['op_until'] = -1.0
        carve(OVERPOWER_WOUNDS)

    def execute(sim, extra):
        is_sentence = sentence_ready()
        wounds = st['wounds']
        deal('Execute (Sentence)' if is_sentence else 'Execute',
             D.effect(EXECUTE, 0) + EXECUTE_PER_RAGE * extra + EXECUTE_AP * ap)
        if is_sentence:
            sentence(wounds)

    def rend(sim):
        st['rend_until'] = sim.t + REND_TICKS * REND_PERIOD
        if rune:
            st['condemned'] = sim.t + CONDEMNED_S
        until = st['rend_until']
        tick = D.effect(REND, 0) + REND_WEAPON * sim.weapon()

        def land(sim):
            if abs(st['rend_until'] - until) < 1e-6:
                more = 1.0 + (RENDING_CUTS * st['wounds'] if pick(0, 'Rending Cuts') and condemned() else 0.0)
                sim.hit('Rend', tick * more * mult(), 'bleed', 'dot')
        for i in range(1, REND_TICKS + 1):
            sim.at(REND_PERIOD * i, land)

    def bladestorm():
        sim.spend('rage', COST['Bladestorm'])
        sim.counts['Bladestorm'] += 1
        sim.start_cooldown('Bladestorm', D.cooldown(BLADESTORM))
        sim.busy_until = sim.t + D.duration(BLADESTORM)

        def spin(sim):
            deal('Bladestorm', sim.normalized(), targets=min(n, 4))
            carve(1)
        for i in range(1, 7):
            sim.at(float(i), spin)

    # ---- swings and Rage ----------------------------------------------------------------------------------------
    level = p.level
    conversion = 0.0091107836 * level * level + 3.225598133 * level + 4.2652911

    def swing(sim):
        if sim.t + 1e-9 < st['swing_at']:
            sim.at(st['swing_at'] - sim.t, swing)
            return
        if sim.t + 1e-9 < sim.busy_until and st['casting']:
            sim.at(sim.busy_until - sim.t, swing)
            return
        queued = st['queued']
        st['queued'] = None
        if queued == 'Heroic Strike':
            deal('Heroic Strike', sim.weapon() + D.effect(HS, 0))
            if pick(0, 'Cruel Strikes'):
                carve(1)
        elif queued == 'Cleave':
            deal('Cleave', sim.weapon() + D.effect(CLEAVE, 0), targets=min(n, 2))
            if pick(0, 'Cruel Strikes'):
                carve(1)
        else:
            dealt = sim.hit('Auto attack', sim.weapon() * mult(), 'physical', 'auto')
            landed = sim.melee_land(False)
            if landed:
                per = dealt / landed
                hit_factor = p.weapon[2] * 3.5 * (1 + p.melee_crit)
                rage = min((per / conversion * 7.5 + hit_factor) / 2.0, per / conversion * 15.0)
                sim.gain('rage', rage * landed)
        st['swing_at'] = sim.t + sim.hasted(p.weapon[2])
        sim.at(st['swing_at'] - sim.t, swing)

    sim.at(0.0, swing)
    sim.every(0.1, lambda s: None)                                    # crimson_tempo.py's step (one kit)

    def dodge(sim):
        st['op_until'] = max(st['op_until'], sim.t + OVERPOWER_WINDOW)
    sim.every(OVERPOWER_EVERY, dodge)

    # ---- the rotation -----------------------------------------------------------------------------------------
    def act(name, fn, cooldown=0.0, cast=0.0):
        sim.spend('rage', COST.get(name, 0.0))
        sim.counts[name] += 1
        if cooldown:
            sim.start_cooldown(name, cooldown)
        if cast:
            length = sim.hasted(cast)
            st['casting'] = True
            sim.busy_until = sim.t + max(length, GCD)

            def done(sim):
                st['casting'] = False
                fn(sim)
            sim.at(length, done)
        else:
            sim.busy_until = sim.t + GCD
            fn(sim)

    def can(name, reserve=True):
        need = COST.get(name, 0.0)
        if reserve and name != 'Mortal Strike' and sim.cooldown_left('Mortal Strike') < 2.0:
            need += COST['Mortal Strike']
        return sim.has('rage', need)

    def ready(name):
        return sim.ready(name) and can(name)

    execute_phase = (lambda: sim.t >= EXECUTE_FROM * sim.duration)

    def execute_now():
        extra = max(0.0, min(EXECUTE_EXTRA_MOST, sim.resources['rage'][0] - COST['Execute']))
        act('Execute', lambda s: execute(s, extra))
        sim.spend('rage', extra)

    def queue_swing():
        if st['queued']:
            return
        name = 'Cleave' if n > 1 else 'Heroic Strike'
        spare = 45.0
        cost = COST[name] - (CRUEL_LESS if pick(0, 'Cruel Strikes') and condemned() else 0.0)
        if sim.has('rage', cost + spare):
            sim.spend('rage', cost)
            sim.counts[name] += 1
            st['queued'] = name

    def rotation(sim):
        queue_swing()
        if pick(2, 'Wrathful Oath') and ready('Death Wish'):
            def wish(sim):
                st['dw_until'] = sim.t + D.duration(DEATH_WISH)
            return lambda: act('Death Wish', wish, cooldown=D.cooldown(DEATH_WISH))
        if pick(2, "Berserker's Oath") and sim.ready('Berserker Rage') and condemned():
            def rage(sim):
                carve(BERSERKER_WOUNDS)
                sim.gain('rage', BERSERKER_RAGE)
            return lambda: act('Berserker Rage', rage, cooldown=D.cooldown(BERSERKER_RAGE_SPELL))
        if rune and sim.t >= st['condemned'] - GCD and can('Rend', False):
            return lambda: act('Rend', rend)
        if sentence_ready() and can('Execute', False):
            return execute_now
        if pick(1, 'Sentence of Steel') and ready('Bladestorm') and condemned():
            return bladestorm
        if ready('Mortal Strike'):
            return lambda: act('Mortal Strike', mortal_strike, cooldown=D.cooldown(MS))
        if sim.t < st['op_until'] and ready('Overpower'):
            return lambda: act('Overpower', overpower, cooldown=D.cooldown(OP))
        if ready('Whirlwind'):
            return lambda: act('Whirlwind', whirlwind, cooldown=D.cooldown(WW))
        if not rune and sim.t >= st['rend_until'] - 0.5 and can('Rend') and not execute_phase():
            return lambda: act('Rend', rend)
        if execute_phase() and can('Execute') and not (rune and condemned() and st['wounds'] >= 1):
            return execute_now
        if can('Slam') and sim.has('rage', COST['Slam'] + (10 if rune else 0)):
            return lambda: act('Slam', slam, cast=D.cast_time(SLAM))
        return None

    sim.run(rotation)
