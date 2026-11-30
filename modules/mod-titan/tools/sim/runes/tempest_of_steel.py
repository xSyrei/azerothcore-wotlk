"""Rune of the Tempest of Steel (69), new rune: prototype for .agents/plans/rune-rework/69_TempestOfSteel.md (this file
is 69_TempestOfSteel.sim.py there); src/runes.cpp's "Tempest of Steel" block (TEMPEST_* constants) holds the same
numbers.

The rune: Whirlwind sets a Steel Cyclone spinning at its target (8 sec; 2 at most, a third takes the oldest's place).
It drifts through the pack, from enemy to enemy, and every second cuts every enemy within 5 yards of it for 34% of
the Hero's attack power as Physical damage (a rune strike: no miss, no crit, through armor, the Hero's Physical
bonuses in it). Heroic Strike and Cleave whip the cyclones: each one's next cut deals 100% more (a cyclone holds 2
whips). With the rune Whirlwind leads (its Rage kept back), and a Heroic Strike or Cleave that would whip is queued
from 10 spare Rage (45 otherwise).

The Hero (level 60, Arms) and the kit as in crimson_tempo.py (55_CrimsonTempo.sim.py: the same warrior, the same
rotation without the rune: Mortal Strike, Whirlwind, Slam, Overpower, Execute, Heroic Strike, Cleave, Rend; their
numbers there). Options' spells (Bladestorm, Sunder Armor, Death Wish) only when picked, their own
damage counted; Thunder Clap and Sweeping Strikes (interactions) are not played.

Approximations: as crimson_tempo.py (Overpower: a dodge every 14 sec; health falls evenly over the fight: below 20%
for its last 20%). The pack: 5 enemies close together; a cyclone's 5 yards find 4 of them each cut (it drifts
through them), Wide Gale's 8 all 5. Rending Gale: Rend kept on the main target only (one Rend in a pack), so its
25% is on 1 of the enemies a cut finds. Sunder Steel: each cut a Sunder Armor (5 at most, 4% of the armor each, 30 sec).
Steel Wind (a heal) deals nothing.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 69, 'Tempest of Steel', 'damage', 'striker'
SLOTS = [
    ['Long Gale', 'Wide Gale', 'Twin Gale', 'Rending Gale', 'Mortal Gale'],
    ['Honed Steel', 'Bleeding Steel', 'Gathering Storm', 'Sunder Steel', 'Executing Steel'],
    ['Storm Rage', 'Steel Wind', 'Ceaseless Whirl', "Bladestorm's Eye", 'Death Wind'],
]

# ---- the rune's numbers (the doc) ----------------------------------------------------------------------------------
CYCLONE_S = 8.0
CYCLONES = 2
CUT_AP = 0.34                   # a cut: of attack power
WHIP_MORE = 1.00                # a whipped cyclone's next cut
WHIPS_MOST = 2                  # whips a cyclone holds (each its next cut)
WHIP_SPARE = 10.0               # the Rage kept for the rest when a Heroic Strike or Cleave would whip
CUT_REACH_ENEMIES = 4           # a pack of 5: the enemies 5 yards of a drifting cyclone find
BLADESTORM_RATE = 2.0           # interaction: in Bladestorm the cyclones cut twice a second
# Slot 1
LONG_GALE_S = 10.0
TWIN_SHARE = 0.55              # Twin Gale: two cyclones a Whirlwind, each cutting for 55%
RENDING_MORE = 0.25
MORTAL_WHIPS = 2                # Mortal Gale: Mortal Strike and Bloodthirst whip the next two cuts
# Slot 2
HONED_MORE = 0.25
BLEED_SHARE, BLEED_S = 0.40, 6.0
GATHER_STEP, GATHER_MOST = 0.08, 0.56   # each cut its cyclone 8% more, at most 56% more
SUNDER_PCT, SUNDER_MOST = 0.04, 5      # Sunder Armor 7386: 4% of the armor a stack
SUNDER_MORE = 0.04              # Sunder Steel: and each cut 4% more for each Sunder Armor on its enemy
EXECUTING_BELOW, EXECUTING_MORE = 0.35, 0.60
# Slot 3
STORM_RAGE, STORM_RAGE_MOST = 1.0, 3.0  # a Rage a cut that lands, 3 a second at most
STEEL_WIND_PCT = 2.0
CEASELESS_SOONER = 1.0          # each whip, off Whirlwind's cooldown
EYE_SOONER = 3.0                # each cyclone set spinning, off Bladestorm's cooldown
DEATH_WIND_RATE = 1.5           # cuts a second while Death Wish is on the Hero

# ---- the kit (crimson_tempo.py's) ----------------------------------------------------------------------------------
MS, WW, SLAM, OP, EXECUTE = D.rank_at(12294), D.rank_at(1680), D.rank_at(1464), D.rank_at(7384), D.rank_at(5308)
HS, CLEAVE, REND = D.rank_at(78), D.rank_at(845), D.rank_at(772)
SWEEPING, BLADESTORM, DEATH_WISH = D.rank_at(12328), D.rank_at(46924), D.rank_at(12292)
THUNDER_CLAP, SUNDER = D.rank_at(6343), D.rank_at(7386)
GCD = 1.5
COST = {name: D.row(s)[D.F['ManaCost']] / 10.0 for name, s in
        (('Mortal Strike', MS), ('Whirlwind', WW), ('Slam', SLAM), ('Overpower', OP), ('Execute', EXECUTE),
         ('Heroic Strike', HS), ('Cleave', CLEAVE), ('Rend', REND), ('Bladestorm', BLADESTORM),
         ('Death Wish', DEATH_WISH), ('Thunder Clap', THUNDER_CLAP), ('Sunder Armor', SUNDER))}
COST['Sweeping Strikes'] = 0.0                                          # its glyph (talent_glyphs.cpp)
EXECUTE_EXTRA_MOST, EXECUTE_PER_RAGE = 15.0, D._float(D.row(EXECUTE)[D.E['DamageMultiplier']]) * 10.0
EXECUTE_AP, REND_WEAPON = 0.2, 0.2                                      # spell_warr_execute, spell_warr_rend
REND_TICKS, REND_PERIOD = 5, D.amplitude(REND, 0) / 1000.0
DEATH_WISH_MORE = D.effect(DEATH_WISH, 0) / 100.0
THUNDER_CLAP_HIT, THUNDER_CLAP_AP = D.effect(THUNDER_CLAP, 0), 0.12      # spell_bonus_data: 12% of attack power
SWEEPING_CHARGES = 5
OVERPOWER_EVERY, OVERPOWER_WINDOW = 14.0, 5.0
EXECUTE_FROM = 0.8


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(op_until=-1.0, queued=None, swing_at=0.0, rend_until=-1.0, dw_until=-1.0, casting=False, sweep=0,
              sweep_on=False, storm_until=-1.0, sunders=0, sunder_until=-1.0, rage_second=-1.0, rage_got=0.0)
    sim.resource('rage', 0, 100, 0)
    cyclones = []                       # each {'until', 'whips', 'gather', 'gen'}
    most = CYCLONES
    length = LONG_GALE_S if pick(0, 'Long Gale') else CYCLONE_S
    reach = n if pick(0, 'Wide Gale') else min(n, CUT_REACH_ENEMIES)
    health = (lambda: 1.0 - sim.t / sim.duration)
    base_armor = sim.target.armor

    def mult():
        return 1.0 + (DEATH_WISH_MORE if sim.t < st['dw_until'] else 0.0)

    def armor_now(sim):
        if sim.t >= st['sunder_until']:
            st['sunders'] = 0
        sim.target.armor = base_armor * (1.0 - SUNDER_PCT * st['sunders'])

    def deal(source, amount, kind='melee', targets=1, school='physical', sweep=True):
        armor_now(sim)
        each = sim.hit(source, amount * mult(), school, kind, targets=targets)
        if sweep and st['sweep'] and kind in ('melee', 'auto') and n > 1:
            st['sweep'] -= 1
            sim.hit('Sweeping Strikes', amount * mult(), school, kind)
        return each

    # ---- the cyclones ----------------------------------------------------------------------------------------
    def spin_up(share=1.0):
        if len(cyclones) >= most:
            cyclones.sort(key=lambda c: c['until'])
            cyclones.pop(0)
        cyclone = {'until': sim.t + length, 'whips': 0, 'gather': 0.0, 'share': share}
        cyclones.append(cyclone)
        if pick(2, "Bladestorm's Eye"):
            sim.reduce_cooldown('Bladestorm', EYE_SOONER)

    def live():
        cyclones[:] = [c for c in cyclones if c['until'] > sim.t + 1e-9]
        return cyclones

    def cut(sim, cyclone, share=1.0):
        armor_now(sim)
        more = 1.0
        if cyclone['whips']:
            more += WHIP_MORE
            cyclone['whips'] -= 1
        if pick(1, 'Honed Steel'):
            more *= 1.0 + HONED_MORE
        if pick(1, 'Gathering Storm'):
            more *= 1.0 + cyclone['gather']
            cyclone['gather'] = min(GATHER_MOST, cyclone['gather'] + GATHER_STEP)
        if pick(1, 'Sunder Steel'):
            more *= 1.0 + SUNDER_MORE * st['sunders']
        if pick(1, 'Executing Steel') and health() < EXECUTING_BELOW:
            more *= 1.0 + EXECUTING_MORE
        amount = CUT_AP * ap * more * mult() * share * cyclone['share']
        if pick(0, 'Rending Gale') and sim.t < st['rend_until']:
            sim.hit('Steel Cyclone', amount * (1.0 + RENDING_MORE), 'physical', 'spell', rune=True, landed=1.0,
                    crit=0.0)
            if reach > 1:
                sim.hit('Steel Cyclone', amount, 'physical', 'spell', targets=reach - 1, rune=True, landed=1.0,
                        crit=0.0)
        else:
            sim.hit('Steel Cyclone', amount, 'physical', 'spell', targets=reach, rune=True, landed=1.0, crit=0.0)
        if pick(1, 'Bleeding Steel'):
            bleed(amount * BLEED_SHARE, reach)
        if pick(1, 'Sunder Steel'):
            st['sunders'] = min(SUNDER_MOST, st['sunders'] + 1)
            st['sunder_until'] = sim.t + 30.0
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
        rate = 1.0
        if sim.t < st['storm_until']:
            rate = BLADESTORM_RATE
        elif pick(2, 'Death Wind') and sim.t < st['dw_until']:
            rate = DEATH_WIND_RATE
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
            c['whips'] = min(WHIPS_MOST, c['whips'] + times)
        if live() and pick(2, 'Ceaseless Whirl'):
            sim.reduce_cooldown('Whirlwind', CEASELESS_SOONER * times)

    # ---- the kit's abilities --------------------------------------------------------------------------------------
    def mortal_strike(sim):
        deal('Mortal Strike', sim.normalized() + D.effect(MS, 1))
        if pick(0, 'Mortal Gale'):
            whip(MORTAL_WHIPS)

    def whirlwind(sim):
        deal('Whirlwind', sim.normalized(), targets=min(n, 4))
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
                deal('Rend', tick, 'dot', school='bleed', sweep=False)
        for i in range(1, REND_TICKS + 1):
            sim.at(REND_PERIOD * i, land)

    def sunder(sim):
        st['sunders'] = min(SUNDER_MOST, st['sunders'] + 1)
        st['sunder_until'] = sim.t + 30.0

    def bladestorm():
        sim.spend('rage', COST['Bladestorm'])
        sim.counts['Bladestorm'] += 1
        sim.start_cooldown('Bladestorm', D.cooldown(BLADESTORM))
        sim.busy_until = sim.t + D.duration(BLADESTORM)
        if rune:
            st['storm_until'] = sim.t + D.duration(BLADESTORM)
        for i in range(1, 7):
            sim.at(float(i), lambda s: deal('Bladestorm', s.normalized(), targets=min(n, 4), sweep=False))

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
            whip()
        elif queued == 'Cleave':
            deal('Cleave', sim.weapon() + D.effect(CLEAVE, 0), targets=min(n, 2))
            whip()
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
        if sim.has('rage', COST[name] + spare):
            sim.spend('rage', COST[name])
            sim.counts[name] += 1
            st['queued'] = name

    def rotation(sim):
        queue_swing()
        if pick(2, 'Death Wind') and ready('Death Wish'):
            def wish(sim):
                st['dw_until'] = sim.t + D.duration(DEATH_WISH)
            return lambda: act('Death Wish', wish, cooldown=D.cooldown(DEATH_WISH))
        if pick(2, "Bladestorm's Eye") and ready('Bladestorm') and live():
            return bladestorm
        if rune and ready('Whirlwind'):
            return lambda: act('Whirlwind', whirlwind, cooldown=D.cooldown(WW))
        if pick(1, 'Sunder Steel') and st['sunders'] < SUNDER_MOST and not live() and can('Sunder Armor'):
            return lambda: act('Sunder Armor', sunder)
        if ready('Mortal Strike'):
            return lambda: act('Mortal Strike', mortal_strike, cooldown=D.cooldown(MS))
        if sim.t < st['op_until'] and ready('Overpower'):
            return lambda: act('Overpower', overpower, cooldown=D.cooldown(OP))
        if not rune and ready('Whirlwind'):
            return lambda: act('Whirlwind', whirlwind, cooldown=D.cooldown(WW))
        if sim.t >= st['rend_until'] - 0.5 and can('Rend') and not execute_phase() \
                and (not rune or pick(0, 'Rending Gale') or n == 1):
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
    sim.target.armor = base_armor
