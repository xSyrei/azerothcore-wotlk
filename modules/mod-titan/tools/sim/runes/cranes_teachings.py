"""Rune of the Crane's Teachings (86), healer: the Mistweaver who heals with her fists, never Soothing Mist.
Code: src/runes.cpp's Crane's Teachings section (CraneTeach, CraneGust, CraneKick, RisingMist, ...), the extended
hit's Crane calls (Tiger Palm, Blackout Kick, Rising Sun Kick, Spinning Crane Kick's strikes, Thunder Focus Tea,
Revival, Essence Font's bolts) and spell_titan_rune_mist_technique's Quickened Lesson; constants after the
CraneModifier enum. The stored shares are the tooltip's thirds: rune power triples them.

The rune: each Tiger Palm that hits gives a Teaching (4 most, 20 sec, renewed as one comes). Blackout Kick spends
them all and strikes once more for each (60% of its damage); every kick, the first too, sends a Gust of Mist to the
most injured ally within 30 yards (GUST_POWER of spell power, 20% more on an ally with the Hero's Renewing Mist).
Rising Sun Kick is a Rising Mist: every ally with the Hero's Renewing or Enveloping Mist healed for RISING_POWER of
spell power, each of those mists 4 sec longer (twice its full length at most). Thunder Focus Tea: the next Blackout
Kick counts 4 Teachings and keeps the ones held, its gusts 50% more. Spinning Crane Kick: a spin that strikes 3 or more
enemies gives a Teaching (once a channel). Renewing Mist: a gust on an ally whose Renewing Mist has 3 sec or less
left renews it for 6 sec. Invoke Chi-Ji: while Chi-Ji is out each gust heals a second ally too.

The Hero heals a 5-ally group (0 the tank). Without the rune: the Wandering Mist's kit rotation (Renewing Mist,
Holy Shock, Riptide on cooldown, Renew on three others, Enveloping Mist kept on the tank, Vivify), its baseline.
With the rune: Thunder Focus Tea and Invoke Chi-Ji on cooldown (both on the global cooldown); Renewing Mist, Riptide
and Holy Shock on cooldown; Rising Sun Kick, Blackout Kick on cooldown; Tiger Palm with 50 Energy (100 most, 10 a
second, the Rogue's: hero_resources.cpp); on a pack Spinning Crane Kick at 5 combo points (Tiger Palm's 2); Renew,
Enveloping Mist on the tank (a Rising Mist's target), then Vivify. Options asking for a cooldown use it on cooldown
(Essence Font for Font Gust, Refreshing Jade Wind for Jade Rising, Life Cocoon for Woven Cocoon, Revival for Echo
of Revival); its own healing counts.

Approximations:
- Gusts' allies: the most injured by the engine's deficits (the tank first while none is hurt is fine: full-health
  heals count raw).
- Renewing Mist goes on the most injured ally without one; it never jumps. Its ticks every 2 sec while it lasts, so
  extensions heal on.
- Chi-Ji's own Crane's Gust, the kicks' damage, Thunder Focus Tea's free Vivify: not modelled (the score is
  healing).
- Sheltering Gust: an ally below 35% health by the deficits (12000 health); 5% of it, rune power taken out by the
  server (the shield is 5% as it lands).
- Raw healing, absorbs whole.
- With Blackout Kick on its 4 sec cooldown and Tiger Palm held back by Energy (one every 5 sec), Teachings rarely pass
  2: Diligent Student (6 at most) and Quickened Lesson (3 spent on a Vivify: mana and movement, not healing) change
  little or nothing here.
"""

import os

import data as D
from engine import ALLY_HEALTH

RUNE, NAME, ROLE, PROFILE = 86, "Crane's Teachings", 'heal', 'healer'
SLOTS = [
    ['Diligent Student', 'Palm of the Crane', 'Whirling Lessons', 'Focused Study', 'Quickened Lesson'],
    ['Twin Gusts', 'Sheltering Gust', 'Renewing Gust', 'Font Gust', 'Crane Wings'],
    ['Deep Rising', 'Mist Burst', 'Jade Rising', 'Woven Cocoon', 'Echo of Revival'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# The rune (runes.cpp's constants; CT_* to tune). Shares of spell power before rune power (x3).
TEACHINGS_MOST, DILIGENT_MOST, TEACHING_S = 4, 6, 20.0
GUST_POWER = _e('CT_GUST', '0.75')              # each gust
RISING_POWER = _e('CT_RISING', '0.5')           # each ally a Rising Mist reaches
GUST_RENEWING_MORE = 1.2                        # on an ally with the Hero's Renewing Mist
FOCUS_TEACHINGS, FOCUS_MORE = 4, 1.5            # Thunder Focus Tea's next Blackout Kick
RISING_S, RENEW_LEFT_S, RENEW_FOR_S = 4.0, 3.0, 6.0
KICK_DELAY = 0.3
# Slot 1.
PALM_POWER = _e('CT_PALM', '0.25')              # Palm of the Crane
FOCUSED_TEACHINGS, FOCUSED_RSK_S = 4, 5.0
QUICKENED_TEACHINGS = 3
# Slot 2.
TWIN_SHARE = _e('CT_TWIN', '0.4')
SHELTER_BELOW, SHELTER_PCT = 0.35, 0.05
RENEWING_GUST_S = 6.0
FONT_MORE, FONT_S = _e('CT_FONT', '1.5'), 8.0
WINGS_TEACHINGS = 2
# Slot 3.
DEEP_S = 6.0
BURST_PER, BURST_MOST = 0.05, 0.5
COCOON_S, REVIVAL_S = 8.0, 6.0

ALLIES, TANK, OTHERS = 5, 0, [1, 2, 3, 4]
RENEW_EVERY = 5.0

TIGER_PALM, BLACKOUT_KICK, RSK = D.rank_at(90320), D.rank_at(90321), D.rank_at(90322)
VIVIFY, RENEWING_MIST, ENVELOPING_MIST = D.rank_at(90301), D.rank_at(90302), D.rank_at(90303)
ESSENCE_FONT, FONT_BOLT, LIFE_COCOON, REVIVAL = 90304, 90305, 90306, D.rank_at(90307)
TFT, CHI_JI, JADE_WIND, JADE_WIND_HEAL, SCK = 90308, 90311, 90313, 90314, 90325
RIPTIDE, HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(61295), D.rank_at(20473), D.rank_at(25914)
RENEW = D.rank_at(139)
TP_ENERGY = D.row(TIGER_PALM)[D.F['ManaCost']]
ENVELOPING_PCT, SPLASH_PCT = 0.3, 0.5           # monk.cpp:648, 152
COCOON_PCT = 0.3                                # Life Cocoon: 30% of the Monk's maximum health (monk.cpp)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    hp = sim.p.healing_power
    n = sim.target.count
    st = sim.state
    rm_full = D.duration(RENEWING_MIST)
    env_full = D.duration(ENVELOPING_MIST)
    st.update(rm={a: [-1.0, 0.0] for a in range(ALLIES)}, env={a: [-1.0, 0.0] for a in range(ALLIES)},
              renew={a: -1.0 for a in range(ALLIES)}, renew_turn=0, teach=0, teach_until=-1.0, focused=False,
              chi_until=-1.0, font={a: -1.0 for a in range(ALLIES)}, rjw_until=-1.0, cp=0)
    sim.resource('energy', 100, 100, 10)
    most = DILIGENT_MOST if pick(0, 'Diligent Student') else TEACHINGS_MOST

    # ---- mists ---------------------------------------------------------------------------------------------------
    def active(m, a):
        return st[m][a][0] > sim.t + 1e-9

    def lay(m, a, seconds):
        st[m][a] = [sim.t + seconds, seconds]

    def extend(m, a, seconds, full):
        mist = st[m][a]
        more = min(seconds, 2.0 * full - mist[1])
        if more > 0:
            mist[0] += more
            mist[1] += more

    rm_tick = D.effect(RENEWING_MIST, 0) + coef(RENEWING_MIST, 'dot') * hp
    env_tick = D.effect(ENVELOPING_MIST, 0) + coef(ENVELOPING_MIST, 'dot') * hp

    def rm_ticks(s):
        for a in range(ALLIES):
            if active('rm', a):
                s.heal('Renewing Mist', rm_tick, can_crit=False, ally=a)

    def env_ticks(s):
        for a in range(ALLIES):
            if active('env', a):
                s.heal('Enveloping Mist', on(a, env_tick), can_crit=False, ally=a)

    sim.every(2.0, rm_ticks)
    sim.every(1.0, env_ticks)

    def on(a, amount):
        return amount * (1.0 + ENVELOPING_PCT) if active('env', a) else amount

    def injured(count=1, skip=()):
        sim._bleed()
        pool = sorted((a for a in range(ALLIES) if a not in skip), key=lambda a: -sim.deficit[a])
        return pool[:count]

    def rm_count():
        return sum(1 for a in range(ALLIES) if active('rm', a))

    # ---- the rune ------------------------------------------------------------------------------------------------
    def teachings():
        return st['teach'] if st['teach_until'] > sim.t + 1e-9 else 0

    def teach(k):
        if rune and k:
            st['teach'] = min(most, teachings() + k)
            st['teach_until'] = sim.t + TEACHING_S

    def gust_on(a, share, more):
        amount = hp * GUST_POWER * share * more
        if active('rm', a):
            amount *= GUST_RENEWING_MORE
        if pick(1, 'Font Gust') and st['font'][a] > sim.t + 1e-9:
            amount *= FONT_MORE
        if pick(1, 'Sheltering Gust') and sim.deficit[a] > (1.0 - SHELTER_BELOW) * ALLY_HEALTH:
            sim.shield('Sheltering Gust', SHELTER_PCT * ALLY_HEALTH)
        sim.heal('Gust of Mist', amount, rune=True, modifiers=False, can_crit=False, ally=a)
        if active('rm', a):
            if st['rm'][a][0] - sim.t <= RENEW_LEFT_S:
                st['rm'][a][0] = sim.t + RENEW_FOR_S
        elif pick(1, 'Renewing Gust'):
            lay('rm', a, RENEWING_GUST_S)

    def gust(more=1.0):
        shares = [1.0]
        if st['chi_until'] > sim.t + 1e-9:
            shares.append(1.0)
        if pick(1, 'Twin Gusts'):
            shares.append(TWIN_SHARE)
        for a, share in zip(injured(len(shares)), shares):
            gust_on(a, share, more)

    def rising_mist():
        reached = [a for a in range(ALLIES) if active('rm', a) or active('env', a)]
        more = 1.0 + min(BURST_MOST, BURST_PER * len(reached)) if pick(2, 'Mist Burst') else 1.0
        seconds = DEEP_S if pick(2, 'Deep Rising') else RISING_S
        for a in reached:
            sim.heal('Rising Mist', hp * RISING_POWER * more, rune=True, modifiers=False, can_crit=False, ally=a)
            if active('rm', a):
                extend('rm', a, seconds, rm_full)
            if active('env', a):
                extend('env', a, seconds, env_full)

    # ---- the kit -------------------------------------------------------------------------------------------------
    def tiger_palm(sim):
        st['cp'] = min(5, st['cp'] + 2)
        teach(1)
        if pick(0, 'Palm of the Crane'):
            a = injured()[0]
            sim.heal('Palm of the Crane', hp * PALM_POWER, rune=True, modifiers=False, can_crit=False, ally=a)

    def blackout_kick(sim):
        more = 1.0
        if st['focused']:
            # Thunder Focus Tea's: it counts 4 whatever is held, and leaves those for the next kick.
            st['focused'] = False
            count = FOCUS_TEACHINGS
            more = FOCUS_MORE
        else:
            count = teachings()
            st['teach'] = 0
        if pick(1, 'Crane Wings') and st['chi_until'] > sim.t + 1e-9:
            count += WINGS_TEACHINGS
        gust(more)
        for i in range(1, count + 1):
            sim.at(KICK_DELAY * i, lambda s: gust(more))
        sim.reduce_cooldown('Rising Sun Kick', 1.0)

    def rising_sun_kick(sim):
        rising_mist()
        if pick(2, 'Jade Rising') and st['rjw_until'] > sim.t + 1e-9:
            jade_wind_until(sim.t + D.duration(JADE_WIND))
        if pick(2, 'Woven Cocoon'):
            sim.reduce_cooldown('Life Cocoon', COCOON_S)
        if pick(2, 'Echo of Revival'):
            sim.reduce_cooldown('Revival', REVIVAL_S)

    def spinning(sim):
        st['cp'] = 0
        st['spun'] = False

        def spin(s):
            if n >= 3 and (pick(0, 'Whirling Lessons') or not st['spun']):
                st['spun'] = True
                teach(1)
        sim.channel('Spinning Crane Kick', D.duration(SCK), 3, spin)

    def thunder_focus(sim):
        st['focused'] = True
        if pick(0, 'Focused Study'):
            teach(FOCUSED_TEACHINGS)
            sim.reduce_cooldown('Rising Sun Kick', FOCUSED_RSK_S)

    def chi_ji(sim):
        st['chi_until'] = sim.t + D.duration(CHI_JI)

    def renewing_mist(sim):
        a = next((x for x in injured(ALLIES) if not active('rm', x)), TANK)
        lay('rm', a, rm_full)

    def enveloping(sim):
        lay('env', TANK, env_full)

    def vivify(sim, ally=TANK):
        cast = (D.effect(VIVIFY, 0) + coef(VIVIFY) * hp) * sim.p.healing_done
        sim.heal('Vivify', on(ally, cast), modifiers=False, ally=ally)
        sim.heal('Vivify (splash)', cast * SPLASH_PCT / sim.p.healing_done, targets=rm_count())

    def quick_vivify(sim):
        st['teach'] = teachings() - QUICKENED_TEACHINGS
        vivify(sim, injured()[0])

    def renew(sim):
        ally = OTHERS[st['renew_turn'] % 3]
        st['renew_turn'] += 1
        tick = D.effect(RENEW, 0) + coef(RENEW, 'dot') * hp
        st['renew'][ally] = sim.t + D.duration(RENEW)
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Renew', tick, can_crit=False, ally=ally))

    def riptide(sim):
        heal = D.effect(RIPTIDE, 0) + coef(RIPTIDE) * hp
        sim.heal('Riptide', on(TANK, heal), ally=TANK)
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * hp
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Riptide', on(TANK, tick), can_crit=False, ally=TANK))

    def holy_shock(sim):
        cast = (D.effect(HOLY_SHOCK_HEAL, 0) + coef(HOLY_SHOCK_HEAL) * hp) * sim.p.healing_done
        sim.heal('Holy Shock', on(TANK, cast), modifiers=False, ally=TANK)

    def essence_font(sim):
        bolt = D.effect(FONT_BOLT, 0) + coef(FONT_BOLT) * hp

        def pulse(s):
            for a in range(ALLIES):
                s.heal('Essence Font', bolt, ally=a)
                st['font'][a] = s.t + FONT_S
        sim.channel('Essence Font', D.duration(ESSENCE_FONT), 3, pulse, cooldown=D.cooldown(ESSENCE_FONT))

    jade_tick = D.effect(JADE_WIND_HEAL, 0) + coef(JADE_WIND_HEAL) * hp

    def jade_wind_until(until):
        start = sim.t if st['rjw_until'] <= sim.t + 1e-9 else st['rjw_until']
        st['rjw_until'] = until
        k = 1
        while start + 0.75 * k <= until + 1e-9:
            sim.at(start + 0.75 * k - sim.t, lambda s: s.heal('Refreshing Jade Wind', jade_tick, targets=ALLIES))
            k += 1

    def jade_wind(sim):
        jade_wind_until(sim.t + D.duration(JADE_WIND))

    def life_cocoon(sim):
        sim.shield('Life Cocoon', COCOON_PCT * sim.p.max_health)

    def revival(sim):
        heal = D.effect(REVIVAL, 0) + coef(REVIVAL) * hp
        sim.heal('Revival', heal, targets=ALLIES)
        if pick(2, 'Echo of Revival'):
            rising_mist()

    # ---- the rotation --------------------------------------------------------------------------------------------
    def baseline(sim):
        if sim.ready('Renewing Mist'):
            return lambda: sim.use('Renewing Mist', renewing_mist, cooldown=D.cooldown(RENEWING_MIST))
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if not active('env', TANK):
            return lambda: sim.use('Enveloping Mist', enveloping, cast=D.cast_time(ENVELOPING_MIST))
        return lambda: sim.use('Vivify', vivify, cast=D.cast_time(VIVIFY))

    def rotation(sim):
        if not rune:
            return baseline(sim)
        if sim.ready('Thunder Focus Tea'):
            return lambda: sim.use('Thunder Focus Tea', thunder_focus, cooldown=D.cooldown(TFT))
        if sim.ready('Invoke Chi-Ji'):
            return lambda: sim.use('Invoke Chi-Ji', chi_ji, cooldown=D.cooldown(CHI_JI))
        if pick(2, 'Echo of Revival') and sim.ready('Revival'):
            return lambda: sim.use('Revival', revival, cooldown=D.cooldown(REVIVAL))
        if pick(2, 'Woven Cocoon') and sim.ready('Life Cocoon'):
            return lambda: sim.use('Life Cocoon', life_cocoon, cooldown=D.cooldown(LIFE_COCOON))
        if pick(2, 'Jade Rising') and sim.ready('Refreshing Jade Wind'):
            return lambda: sim.use('Refreshing Jade Wind', jade_wind, cooldown=D.cooldown(JADE_WIND))
        if pick(1, 'Font Gust') and sim.ready('Essence Font'):
            return lambda: essence_font(sim)
        if sim.ready('Renewing Mist'):
            return lambda: sim.use('Renewing Mist', renewing_mist, cooldown=D.cooldown(RENEWING_MIST))
        if sim.ready('Rising Sun Kick'):
            return lambda: sim.use('Rising Sun Kick', rising_sun_kick, cooldown=D.cooldown(RSK))
        if sim.ready('Blackout Kick'):
            return lambda: sim.use('Blackout Kick', blackout_kick, cooldown=D.cooldown(BLACKOUT_KICK))
        if n >= 3 and st['cp'] >= 5:
            return lambda: spinning(sim)
        if sim.has('energy', TP_ENERGY) and teachings() < most:
            def palm():
                sim.spend('energy', TP_ENERGY)
                sim.use('Tiger Palm', tiger_palm)
            return palm
        if pick(0, 'Quickened Lesson') and teachings() >= most - 1 and teachings() >= QUICKENED_TEACHINGS \
                and sim.cooldown_left('Blackout Kick') > sim.gcd():
            return lambda: sim.use('Vivify', quick_vivify)
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if not active('env', TANK):
            return lambda: sim.use('Enveloping Mist', enveloping, cast=D.cast_time(ENVELOPING_MIST))
        if sim.cooldown_left('Blackout Kick') < sim.gcd() or sim.cooldown_left('Rising Sun Kick') < sim.gcd():
            return None                                     # a kick within a global cooldown: wait for it
        return lambda: sim.use('Vivify', vivify, cast=D.cast_time(VIVIFY))

    sim.run(rotation)
