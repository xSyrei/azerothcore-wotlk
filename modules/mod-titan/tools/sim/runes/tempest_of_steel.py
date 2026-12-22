"""Rune of the Tempest of Steel (69), new rune: prototype for .agents/plans/rune-rework/69_TempestOfSteel.md (this file
is 69_TempestOfSteel.sim.py there); src/runes.cpp's "Tempest of Steel" block (TEMPEST_* constants) holds the same
numbers.

The rune: Whirlwind sets a Steel Cyclone spinning at its target (8 sec; 2 at most, a third takes the oldest's place).
It drifts through the pack, from enemy to enemy, and every second cuts every enemy within 5 yards of it for 60% of
the Hero's attack power as Physical damage (a rune strike: no miss, no crit, through armor, the Hero's Physical
bonuses in it). Heroic Strike and Cleave whip the cyclones: each one's next cut deals 100% more (a cyclone holds 2
whips). Whirlwind first pulls the cyclones already out to the Hero, each cutting at once. With the rune Whirlwind
leads (its Rage kept back), and a Heroic Strike or Cleave that would whip is queued from 10 spare Rage (45
otherwise).

The Hero (level 60, Arms) and the kit as in crimson_tempo.py (55_CrimsonTempo.sim.py: the same warrior, the same
rotation without the rune: Mortal Strike, Whirlwind, Slam, Overpower, Execute, Heroic Strike, Cleave, Rend; their
numbers there). Every option plays on the rune's own kit (Whirlwind, Heroic Strike, Cleave, the cyclones).

Approximations: as crimson_tempo.py (Overpower: a dodge every 14 sec; health falls evenly over the fight: below 20%
for its last 20%). The pack: 5 enemies close together; a cyclone's 5 yards find 4 of them each cut (it drifts
through them), Wide Gale's 8 all 5. Converging Gale: in a tight pack the two cyclones stay within 8 yards of each
other while both spin. Shredding Steel: the pack is cut every second, so the shreds (4% a stack, 5 at most, 10 sec)
are counted once for all of it. Steel Wind (a heal) deals nothing.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 69, 'Tempest of Steel', 'damage', 'striker'
SLOTS = [
    ['Long Gale', 'Wide Gale', 'Twin Gale', 'Converging Gale', 'Storm Lash'],
    ['Honed Steel', 'Bleeding Steel', 'Gathering Storm', 'Shredding Steel', 'Executing Steel'],
    ['Storm Rage', 'Steel Wind', 'Ceaseless Whirl', 'Tailwind', 'Steel Squall'],
]

# ---- the rune's numbers (the doc) ----------------------------------------------------------------------------------
CYCLONE_S = 8.0
CYCLONES = 2
CUT_AP = 0.1125                 # a cut: of attack power (2026-12-22: 75% off 0.45)
WHIP_MORE = 1.00                # a whipped cyclone's next cut
WHIPS_MOST = 2                  # whips a cyclone holds (each its next cut)
WHIP_SPARE = 10.0               # the Rage kept for the rest when a Heroic Strike or Cleave would whip
CUT_REACH_ENEMIES = 4           # a pack of 5: the enemies 5 yards of a drifting cyclone find
# Slot 1
LONG_GALE_S = 10.0
TWIN_SHARE = 0.55              # Twin Gale: two cyclones a Whirlwind, each cutting for 55%
CONVERGING_MORE = 0.30          # Converging Gale: both cyclones within 8 yards of each other
LASH_WHIPS, LASH_MOST = 2, 3    # Storm Lash: Heroic Strike and Cleave whip twice, 3 held
# Slot 2
HONED_MORE = 0.25
BLEED_SHARE, BLEED_S = 0.40, 6.0
GATHER_STEP, GATHER_MOST = 0.08, 0.56   # each cut its cyclone 8% more, at most 56% more
SHRED_MORE, SHRED_MOST, SHRED_S = 0.04, 5, 10.0  # Shredding Steel: each cut 4% more to its enemy, 5 stacks
EXECUTING_BELOW, EXECUTING_MORE = 0.35, 0.60
# Slot 3
STORM_RAGE, STORM_RAGE_MOST = 1.0, 3.0  # a Rage a cut that lands, 3 a second at most
STEEL_WIND_PCT = 2.0
CEASELESS_SOONER = 1.0          # each whip, off Whirlwind's cooldown
TAILWIND_EVERY, TAILWIND_WHIPS = 6.0, 2   # Tailwind: a fade frees the next Heroic Strike or Cleave, whips twice
SQUALL_EVERY, SQUALL_S, SQUALL_RATE = 15.0, 4.0, 2.0   # Steel Squall: a Whirlwind every 15 sec, cuts twice a second

# ---- the kit (crimson_tempo.py's) ----------------------------------------------------------------------------------
MS, WW, SLAM, OP, EXECUTE = D.rank_at(12294), D.rank_at(1680), D.rank_at(1464), D.rank_at(7384), D.rank_at(5308)
HS, CLEAVE, REND = D.rank_at(78), D.rank_at(845), D.rank_at(772)
GCD = 1.5
COST = {name: D.row(s)[D.F['ManaCost']] / 10.0 for name, s in
        (('Mortal Strike', MS), ('Whirlwind', WW), ('Slam', SLAM), ('Overpower', OP), ('Execute', EXECUTE),
         ('Heroic Strike', HS), ('Cleave', CLEAVE), ('Rend', REND))}
EXECUTE_EXTRA_MOST, EXECUTE_PER_RAGE = 15.0, D._float(D.row(EXECUTE)[D.E['DamageMultiplier']]) * 10.0
EXECUTE_AP, REND_WEAPON = 0.2, 0.2                                      # spell_warr_execute, spell_warr_rend
REND_TICKS, REND_PERIOD = 5, D.amplitude(REND, 0) / 1000.0
OVERPOWER_EVERY, OVERPOWER_WINDOW = 14.0, 5.0
EXECUTE_FROM = 0.8


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(op_until=-1.0, queued=None, swing_at=0.0, rend_until=-1.0, casting=False, shreds=0, shred_until=-1.0,
              rage_second=-1.0, rage_got=0.0, tailwind=False, tailwind_at=0.0, free=False, squall_at=0.0,
              squall_until=-1.0)
    sim.resource('rage', 0, 100, 0)
    cyclones = []                       # each {'until', 'whips', 'gather', 'gen'}
    most = CYCLONES
    length = LONG_GALE_S if pick(0, 'Long Gale') else CYCLONE_S
    reach = n if pick(0, 'Wide Gale') else min(n, CUT_REACH_ENEMIES)
    health = (lambda: 1.0 - sim.t / sim.duration)
    whips_most = LASH_MOST if pick(0, 'Storm Lash') else WHIPS_MOST

    def deal(source, amount, kind='melee', targets=1, school='physical'):
        return sim.hit(source, amount, school, kind, targets=targets)

    def faded():
        if pick(2, 'Tailwind') and not st['tailwind'] and sim.t >= st['tailwind_at']:
            st['tailwind'] = True
            st['tailwind_at'] = sim.t + TAILWIND_EVERY

    # ---- the cyclones ----------------------------------------------------------------------------------------
    def spin_up(share=1.0):
        if len(cyclones) >= most:
            cyclones.sort(key=lambda c: c['until'])
            cyclones.pop(0)
            faded()
        cyclone = {'until': sim.t + length, 'whips': 0, 'gather': 0.0, 'share': share}
        cyclones.append(cyclone)

    def live():
        before = len(cyclones)
        cyclones[:] = [c for c in cyclones if c['until'] > sim.t + 1e-9]
        for _ in range(before - len(cyclones)):
            faded()
        return cyclones

    def cut(sim, cyclone, share=1.0):
        more = 1.0
        if cyclone['whips']:
            more += WHIP_MORE
            cyclone['whips'] -= 1
        if pick(1, 'Honed Steel'):
            more *= 1.0 + HONED_MORE
        if pick(1, 'Gathering Storm'):
            more *= 1.0 + cyclone['gather']
            cyclone['gather'] = min(GATHER_MOST, cyclone['gather'] + GATHER_STEP)
        if pick(0, 'Converging Gale') and len(cyclones) >= CYCLONES:
            more *= 1.0 + CONVERGING_MORE
        if pick(1, 'Shredding Steel'):
            if sim.t >= st['shred_until']:
                st['shreds'] = 0
            more *= 1.0 + SHRED_MORE * st['shreds']
            st['shreds'] = min(SHRED_MOST, st['shreds'] + 1)
            st['shred_until'] = sim.t + SHRED_S
        if pick(1, 'Executing Steel') and health() < EXECUTING_BELOW:
            more *= 1.0 + EXECUTING_MORE
        amount = CUT_AP * ap * more * share * cyclone['share']
        sim.hit('Steel Cyclone', amount, 'physical', 'spell', targets=reach, rune=True, landed=1.0, crit=0.0)
        if pick(1, 'Bleeding Steel'):
            bleed(amount * BLEED_SHARE, reach)
        if pick(2, 'Storm Rage'):
            second = int(sim.t)
            if second != st['rage_second']:
                st['rage_second'], st['rage_got'] = second, 0.0
            got = min(STORM_RAGE * reach, STORM_RAGE_MOST - st['rage_got'])
            if got > 0:
                st['rage_got'] += got
                sim.gain('rage', got)

    def cyclone_tick(sim):
        if not rune:
            return
        rate = SQUALL_RATE if sim.t < st['squall_until'] else 1.0
        for c in live():
            cut(sim, c, rate)                     # several cuts a second: their worth, once a second
        if pick(2, 'Steel Wind'):
            for c in cyclones:
                if c['until'] - sim.t < 1.0:
                    sim.heal('Steel Wind', p.max_health * STEEL_WIND_PCT / 100.0, rune=True, modifiers=False)
    sim.every(1.0, cyclone_tick)

    bleeds = {'tick': 0.0, 'until': -1.0, 'targets': 1}

    def bleed(total, targets):
        left = bleeds['tick'] * max(0, round(bleeds['until'] - sim.t)) if sim.t < bleeds['until'] else 0.0
        bleeds['tick'] = min(left + total, 2 * total) / BLEED_S
        bleeds['until'] = sim.t + BLEED_S
        bleeds['targets'] = targets

    def bleed_tick(sim):
        if sim.t <= bleeds['until'] + 1e-6 and bleeds['tick']:
            sim.hit('Bleeding Steel', bleeds['tick'], 'bleed', 'dot', targets=bleeds['targets'], rune=True)
    if pick(1, 'Bleeding Steel'):
        sim.every(1.0, bleed_tick)

    def whip(times=1):
        for c in live():
            c['whips'] = min(whips_most, c['whips'] + times)
        if live() and pick(2, 'Ceaseless Whirl'):
            sim.reduce_cooldown('Whirlwind', CEASELESS_SOONER * times)

    # ---- the kit's abilities --------------------------------------------------------------------------------------
    def mortal_strike(sim):
        deal('Mortal Strike', sim.normalized() + D.effect(MS, 1))

    def whirlwind(sim):
        deal('Whirlwind', sim.normalized(), targets=min(n, 4))
        if rune:
            for c in list(live()):
                cut(sim, c)                     # pulled in: each cuts at once
        if pick(2, 'Steel Squall') and sim.t >= st['squall_at']:
            st['squall_at'] = sim.t + SQUALL_EVERY
            st['squall_until'] = sim.t + SQUALL_S
        if pick(0, 'Twin Gale'):
            spin_up(TWIN_SHARE)
            spin_up(TWIN_SHARE)
        elif rune:
            spin_up()

    def slam(sim):
        deal('Slam', sim.weapon() + D.effect(SLAM, 0))
        st['swing_at'] = sim.t + sim.hasted(p.weapon[2])

    def overpower(sim):
        deal('Overpower', sim.normalized())
        st['op_until'] = -1.0

    def execute(sim, extra):
        deal('Execute', D.effect(EXECUTE, 0) + EXECUTE_PER_RAGE * extra + EXECUTE_AP * ap)

    def rend(sim):
        st['rend_until'] = sim.t + REND_TICKS * REND_PERIOD
        until = st['rend_until']
        tick = D.effect(REND, 0) + REND_WEAPON * sim.weapon()

        def land(sim):
            if abs(st['rend_until'] - until) < 1e-6:
                deal('Rend', tick, 'dot', school='bleed')
        for i in range(1, REND_TICKS + 1):
            sim.at(REND_PERIOD * i, land)

    def swing_whip():
        times = LASH_WHIPS if pick(0, 'Storm Lash') else 1
        if st['free']:
            st['free'] = False
            times *= TAILWIND_WHIPS
        whip(times)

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
            swing_whip()
        elif queued == 'Cleave':
            deal('Cleave', sim.weapon() + D.effect(CLEAVE, 0), targets=min(n, 2))
            swing_whip()
        else:
            dealt = deal('Auto attack', sim.weapon(), 'auto')
            landed = sim.melee_land(False)
            if landed:
                per = dealt / landed
                hit_factor = p.weapon[2] * 3.5 * (1 + p.melee_crit)
                rage = min((per / conversion * 7.5 + hit_factor) / 2.0, per / conversion * 15.0)
                sim.gain('rage', rage * landed)
        st['swing_at'] = sim.t + sim.hasted(p.weapon[2])
        sim.at(st['swing_at'] - sim.t, swing)

    sim.at(0.0, swing)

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
            length_ = sim.hasted(cast)
            st['casting'] = True
            sim.busy_until = sim.t + max(length_, GCD)

            def done(sim):
                st['casting'] = False
                fn(sim)
            sim.at(length_, done)
        else:
            sim.busy_until = sim.t + GCD
            fn(sim)

    # With the rune Whirlwind leads: its 25 Rage is kept back as it comes round (Mortal Strike's without it).
    key = 'Whirlwind' if rune else 'Mortal Strike'

    def can(name):
        need = COST.get(name, 0.0)
        if name != key and sim.cooldown_left(key) < 2.0:
            need += COST[key]
        return sim.has('rage', need)

    def ready(name):
        return sim.ready(name) and can(name)

    execute_phase = (lambda: sim.t >= EXECUTE_FROM * sim.duration)

    def queue_swing():
        if st['queued']:
            return
        name = 'Cleave' if n > 1 else 'Heroic Strike'
        spare = 45.0
        if rune and live() and not any(c['whips'] for c in cyclones):
            spare = WHIP_SPARE                  # a whip is worth more than a Slam
        if st['tailwind'] and live():
            st['tailwind'], st['free'] = False, True    # Tailwind: this one costs no Rage
            sim.counts[name] += 1
            st['queued'] = name
        elif sim.has('rage', COST[name] + spare):
            sim.spend('rage', COST[name])
            sim.counts[name] += 1
            st['queued'] = name

    def rotation(sim):
        queue_swing()
        if rune and ready('Whirlwind'):
            return lambda: act('Whirlwind', whirlwind, cooldown=D.cooldown(WW))
        if ready('Mortal Strike'):
            return lambda: act('Mortal Strike', mortal_strike, cooldown=D.cooldown(MS))
        if sim.t < st['op_until'] and ready('Overpower'):
            return lambda: act('Overpower', overpower, cooldown=D.cooldown(OP))
        if not rune and ready('Whirlwind'):
            return lambda: act('Whirlwind', whirlwind, cooldown=D.cooldown(WW))
        if sim.t >= st['rend_until'] - 0.5 and can('Rend') and not execute_phase() \
                and (not rune or n == 1):
            return lambda: act('Rend', rend)
        if execute_phase() and can('Execute'):
            def ex():
                extra = min(EXECUTE_EXTRA_MOST, sim.resources['rage'][0] - COST['Execute'])
                act('Execute', lambda s: execute(s, max(0.0, extra)))
                sim.spend('rage', max(0.0, extra))
            return ex
        if can('Slam') and sim.has('rage', COST['Slam'] + (10 if rune else 0)):
            return lambda: act('Slam', slam, cast=D.cast_time(SLAM))
        return None

    sim.run(rotation)
