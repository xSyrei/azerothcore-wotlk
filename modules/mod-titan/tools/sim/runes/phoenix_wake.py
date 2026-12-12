"""Rune of Phoenix Wake (36), ranged spell damage, single-target burst (v4: .agents/plans/phoenix-flame-speaker):
src/runes.cpp GainKindling, PhoenixFireball, PhoenixBlastCast, PhoenixBlastHit, SpendKindling, CallPhoenix,
PhoenixPyroblast, RiseOfThePhoenix, PhoenixDealt, EndRise; spell scripts spell_titan_rune_pyroblast_ember,
spell_titan_rune_fireball_phoenix, spell_titan_rune_fire_blast_phoenix and spell_titan_rune_rise_of_the_phoenix.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit: Fireball (25306), Pyroblast (18809), Fire Blast (10199). Without the rune: Fire Blast on cooldown, Fireball
the filler. With it, Combustion becomes Rise of the Phoenix (2 min), cast on cooldown.

The rune:
- Kindling (10 at most): a Fireball hit 2 (a crit 3), a Fire Blast hit 3.
- Fire Blast holds 2 charges (8 sec each, one at a time); a Fire Blast crit gives Hot Streak (the next Pyroblast
  instant).
- Pyroblast spends all the Kindling: 10% more damage a Kindling. A Pyroblast at full Kindling calls the Phoenix:
  it dives for 100% of the Pyroblast's hit (a rune strike).
- Rise of the Phoenix (Combustion's place, 2 min, 12 sec): Fire spells always crit (so every Fire Blast gives Hot
  Streak), Kindling full and never spent, Fire Blast recharging 4 times as fast, every Pyroblast calls the Phoenix.
  As it ends, Phoenix Wake: each enemy takes 60% of what the Hero dealt it in the window.

The rotation (by trial: 'hot' or 'hard'): Rise on cooldown; Fire Blast with a charge; an instant Pyroblast on Hot
Streak (at full Kindling, or in Rise); 'hard' also casts Pyroblast at full Kindling without Hot Streak (and in Rise
always); Fireball the filler.

Approximations: expected values (Hot Streak: the crit chance of each Fire Blast added up, an instant Pyroblast per
whole one; Heat Wave's and Reborn's crits the same way). Firestarter: the enemy above 80% health in the first fifth
of the fight. Ashes to Ashes: the dummies never fall (nothing). The pack: the Hero strikes its first enemy; the
others take only Cinder Storm's splash (all of them within 8 yards) and their own Wake.
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 36, 'Phoenix Wake', 'damage', 'healer'
SLOTS = [
    ['Searing Blast', 'Ember Heart', 'Firestarter', 'Lingering Heat', 'Fuel the Fire'],
    ['Twin Phoenix', 'Searing Talon', 'Pyromaniac', 'Blazing Talon', 'Heat Wave'],
    ['Long Rise', 'Phoenix Fury', 'Reborn', 'Ashes to Ashes', 'Cinder Storm'],
]

# ---- the core (runes.cpp, the Phoenix tuning constants) -----------------------------------------------------------
KINDLING_MOST, FIREBALL_KINDLING, FIREBALL_CRIT_KINDLING, BLAST_KINDLING = 10, 2, 3, 3
BLAST_CHARGES, BLAST_RECHARGE_S, RISE_RECHARGE_SPEED = 2, 8.0, 4.0
KINDLING_MORE, DIVE_SHARE, WAKE_SHARE = 0.1, 1.0, 0.6
RISE_S, RISE_COOLDOWN = 12.0, 120.0
PHOENIX_RUNE_POWER = 2.0
TRAVEL_S = 1.0                                           # the dive from above and behind the Hero
# ---- the options --------------------------------------------------------------------------------------------------
SEARING_BLAST_CHARGES, EMBER_HEART_MOST, FIRESTARTER_FIFTH, FUEL_KINDLING = 4, 15, 0.2, 3
TWIN_SHARE, SEARING_TALON_MORE, SEARING_TALON_S, BLAZING_TALON_SHARE, BURN_S, HEAT_WAVE_KINDLING = \
    0.5, 1.25, 8.0, 0.4, 6.0, 5
LONG_RISE_S, FURY_WAKE_SHARE, REBORN_CUT_S, CINDER_STORM_SHARE = 18.0, 0.9, 10.0, 0.6

FIREBALL, PYROBLAST, FIRE_BLAST = D.rank_at(133), D.rank_at(11366), D.rank_at(2136)


def simulate(sim, picks):
    strategies = ['hot', 'hard'] if picks is not None else ['hot']
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    sp = sim.p.spell_power
    crit = sim.p.spell_crit
    st = sim.state
    most = EMBER_HEART_MOST if pick(0, 'Ember Heart') else KINDLING_MOST
    charges_most = SEARING_BLAST_CHARGES if pick(0, 'Searing Blast') else BLAST_CHARGES
    rise_s = LONG_RISE_S if pick(2, 'Long Rise') else RISE_S
    wake_share = FURY_WAKE_SHARE if pick(2, 'Phoenix Fury') else WAKE_SHARE
    st.update(kindling=0.0, charges=charges_most, progress=0.0, last=0.0, hot=0.0, rise_until=0.0,
              dealt=[0.0] * n, talon_until=0.0)
    burn = RuneDot(sim, 'Blazing Talon', 'fire', can_crit=False)

    def risen():
        return st['rise_until'] > sim.t + 1e-9

    # Every hit the Hero lands in the window: the Wake's count of it (all of it on the first enemy unless spread).
    hit = sim.hit

    def hooked(source, amount, school='physical', kind='spell', targets=1, **kw):
        if rune_on and risen() and school == 'fire' and kind != 'dot' and kw.get('crit') is None:
            kw['crit'] = 1.0                             # the form: Fire spells always crit
        each = hit(source, amount, school, kind, targets=targets, **kw)
        if rune_on and risen() and source != 'Phoenix Wake':
            for i in range(max(1, min(targets, n))):
                st['dealt'][i] += each
        return each
    sim.hit = hooked

    def recharge():
        """Fire Blast's charges, one at a time, 4 times as fast in Rise (its time counted lazily)."""
        dt = sim.t - st['last']
        st['last'] = sim.t
        if st['charges'] >= charges_most:
            st['progress'] = 0.0
            return
        st['progress'] += dt * (RISE_RECHARGE_SPEED if risen() else 1.0)
        while st['progress'] >= BLAST_RECHARGE_S and st['charges'] < charges_most:
            st['progress'] -= BLAST_RECHARGE_S
            st['charges'] += 1
        if st['charges'] >= charges_most:
            st['progress'] = 0.0

    def firestarter(count):
        return count * 2 if pick(0, 'Firestarter') and sim.t < sim.duration * FIRESTARTER_FIFTH else count

    def crit_now():
        return 1.0 if risen() else crit

    def gain(count):
        st['kindling'] = min(float(most), st['kindling'] + count)

    def full():
        return risen() or st['kindling'] >= most - 1e-9

    # ---- the Phoenix ---------------------------------------------------------------------------------------------
    def call_phoenix(dealt):
        dive = dealt * DIVE_SHARE / PHOENIX_RUNE_POWER

        def impact(sim, share):
            rune(sim, 'Phoenix', dive * share, 'fire', can_crit=False)
            if pick(1, 'Searing Talon'):
                st['talon_until'] = sim.t + SEARING_TALON_S
            if pick(1, 'Blazing Talon'):
                burn.add('A', dive * share * BLAZING_TALON_SHARE, BURN_S)

        sim.at(TRAVEL_S, impact, 1.0)
        if pick(1, 'Twin Phoenix'):
            sim.at(TRAVEL_S + 0.25, impact, TWIN_SHARE)

    # ---- the Hero's spells ---------------------------------------------------------------------------------------
    def fireball(sim):
        core(sim, 'Fireball', power(sim, D.effect(FIREBALL, 0), D.coefficient(FIREBALL)), 'fire')
        if rune_on:
            gain(firestarter(FIREBALL_KINDLING + crit_now() * (FIREBALL_CRIT_KINDLING - FIREBALL_KINDLING)))

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')
        if not rune_on:
            return
        gain(firestarter(BLAST_KINDLING + (crit_now() * FUEL_KINDLING if pick(0, 'Fuel the Fire') else 0.0)))
        st['hot'] += crit_now() * sim.spell_land()

    def pyroblast(sim, instant, spent):
        amount = power(sim, D.effect(PYROBLAST, 0), D.coefficient(PYROBLAST))
        if rune_on:
            amount *= 1.0 + KINDLING_MORE * spent
            if st['talon_until'] > sim.t:
                amount *= SEARING_TALON_MORE
        dealt = core(sim, 'Pyroblast', amount, 'fire')
        tick = power(sim, D.effect(PYROBLAST, 1), D.coefficient(PYROBLAST, 'dot')) * sim.spell_land()
        for i in range(1, 5):
            sim.at(3.0 * i, lambda s: core(s, 'Pyroblast', tick, 'fire', kind='dot'))
        if not rune_on:
            return
        up = risen()
        if up or spent >= most - 1e-9:
            call_phoenix(dealt)
        if pick(1, 'Pyromaniac'):
            recharge()
            st['charges'] = min(charges_most, st['charges'] + 1)
        if pick(1, 'Heat Wave') and not up:
            gain(crit * HEAT_WAVE_KINDLING)
        if pick(2, 'Reborn'):
            sim.reduce_cooldown('Rise of the Phoenix', crit_now() * REBORN_CUT_S)
        if up and pick(2, 'Cinder Storm') and n > 1:
            rune(sim, 'Cinder Storm', dealt * CINDER_STORM_SHARE / PHOENIX_RUNE_POWER, 'fire', targets=n - 1,
                 can_crit=False)

    def spend():
        """SpendKindling: all of it (Lingering Heat keeps half); in Rise, full and none spent."""
        if risen():
            return float(most)
        spent = st['kindling']
        st['kindling'] = spent / 2.0 if pick(0, 'Lingering Heat') else 0.0
        return spent

    # ---- Rise of the Phoenix ---------------------------------------------------------------------------------------
    def rise(sim):
        recharge()
        st['rise_until'] = sim.t + rise_s
        st['dealt'] = [0.0] * n
        sim.at(rise_s, end_rise)

    def end_rise(sim):
        if st['rise_until'] > sim.t + 1e-6:
            return
        recharge()
        st['rise_until'] = 0.0
        for i in range(n):
            if st['dealt'][i] > 0.0:
                rune(sim, 'Phoenix Wake', st['dealt'][i] * wake_share / PHOENIX_RUNE_POWER, 'fire',
                     can_crit=False)
        st['dealt'] = [0.0] * n

    def rotation(sim):
        if not rune_on:
            if sim.ready('Fire Blast'):
                return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
            return lambda: sim.use('Fireball', fireball, cast=D.cast_time(FIREBALL))
        recharge()
        if sim.ready('Rise of the Phoenix'):
            return lambda: sim.use('Rise of the Phoenix', rise, cooldown=RISE_COOLDOWN)
        if st['hot'] >= 1.0 and full():
            st['hot'] -= 1.0
            spent = spend()
            return lambda: sim.use('Pyroblast', lambda s: pyroblast(s, True, spent))
        if st['charges'] > 0:
            st['charges'] -= 1
            return lambda: sim.use('Fire Blast', fire_blast)
        if strategy == 'hard' and full():
            def cast(sim):
                pyroblast(sim, False, spend())
            return lambda: sim.use('Pyroblast', cast, cast=D.cast_time(PYROBLAST))
        return lambda: sim.use('Fireball', fireball, cast=D.cast_time(FIREBALL))

    sim.run(rotation)
    sim.hit = hit
