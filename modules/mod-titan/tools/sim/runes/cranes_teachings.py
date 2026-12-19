"""Rune of the Crane's Teachings (86), healer: the Mistweaver who heals with her fists, never Soothing Mist.
Code: src/runes.cpp's Crane's Teachings section (CraneTeach, CraneGust, CraneKick, CraneSpin, RisingMist, ...), the
extended hit's Crane calls (Tiger Palm, Blackout Kick, Rising Sun Kick, Spinning Crane Kick's strikes); constants
after the CraneModifier enum. The stored shares are the tooltip's thirds: rune power triples them.

The rune: each Tiger Palm that hits gives a Teaching (4 most, 20 sec, renewed as one comes). Blackout Kick spends
them all and strikes once more for each (60% of its damage); every kick, the first too, sends a Gust of Mist to the
most injured ally within 30 yards (GUST_POWER of spell power, 20% more on an ally with the Hero's Renewing Mist).
Rising Sun Kick is a Rising Mist: every ally with the Hero's Renewing or Enveloping Mist healed for RISING_POWER of
spell power, each of those mists 4 sec longer (twice its full length at most). A Blackout Kick spending a full 4
Teachings: its gusts 30% more. Spinning Crane Kick is a Crane Spin: every spin heals each injured ally within 8 yards
(SPIN_POWER of spell power), and a spin that strikes 3 or more enemies gives a Teaching (once a channel). Renewing
Mist: a gust on an ally whose Renewing Mist has 3 sec or less left renews it for 6 sec.

The Hero heals a 5-ally group (0 the tank). Without the rune: the Wandering Mist's kit rotation (Renewing Mist,
Holy Shock, Riptide on cooldown, Renew on three others, Enveloping Mist kept on the tank, Vivify), its baseline.
With the rune: Renewing Mist, Riptide and Holy Shock on cooldown; Rising Sun Kick, Blackout Kick on cooldown; Tiger
Palm with 50 Energy (100 most, 10 a second, the Rogue's: hero_resources.cpp); on a pack Spinning Crane Kick at 5
combo points (Tiger Palm's 2); Renew, Enveloping Mist on the tank (a Rising Mist's target), then Vivify.

Approximations:
- Gusts' allies: the most injured by the engine's deficits (the tank first while none is hurt is fine: full-health
  heals count raw).
- Renewing Mist goes on the most injured ally without one; it never jumps. Its ticks every 2 sec while it lasts, so
  extensions heal on.
- The kicks' damage: not modelled (the score is healing).
- The Crane Spin's allies within 8 yards: the tank and the Hero (melee), when injured.
- Chances (Sharp Lesson's Tiger Palm crit at the profile's melee crit, Crane Wings' 25%) come due on an accumulator:
  every 1/chance-th one, deterministic. Patient Lessons: every Tiger Palm is on the same enemy.
- Cocooning Rise: an ally below 35% health by the deficits; the shield is the Rising Mist's heal as it lands.
- Sheltering Gust: an ally below 35% health by the deficits (12000 health); 5% of it, rune power taken out by the
  server (the shield is 5% as it lands).
- Raw healing, absorbs whole.
- Diligent Student: Tiger Palm gives 2 Teachings, 6 at most. Quickened Lesson: Rising Sun Kick gives 2.
"""

import os

import data as D
from engine import ALLY_HEALTH

RUNE, NAME, ROLE, PROFILE = 86, "Crane's Teachings", 'heal', 'healer'
SLOTS = [
    ['Diligent Student', 'Palm of the Crane', 'Patient Lessons', 'Sharp Lesson', 'Quickened Lesson'],
    ['Twin Gusts', 'Sheltering Gust', 'Renewing Gust', 'Risen Gust', 'Crane Wings'],
    ['Deep Rising', 'Mist Burst', 'Rising Echo', 'Cocooning Rise', 'Turning Wheel'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# The rune (runes.cpp's constants; CT_* to tune). Shares of spell power before rune power (x3).
TEACHINGS_MOST, DILIGENT_MOST, TEACHING_S = 4, 6, 20.0
GUST_POWER = _e('CT_GUST', '0.75')              # each gust
RISING_POWER = _e('CT_RISING', '0.5')           # each ally a Rising Mist reaches
GUST_RENEWING_MORE = 1.2                        # on an ally with the Hero's Renewing Mist
FULL_TEACHINGS, FULL_MORE = 4, 1.3              # a Blackout Kick spending a full 4: its gusts
SPIN_POWER, SPIN_ALLIES = 0.4 / 3.0, (0, 4)     # the Crane Spin: each injured ally within 8 yards
RISING_S, RENEW_LEFT_S, RENEW_FOR_S = 4.0, 3.0, 6.0
KICK_DELAY = 0.3
# Slot 1.
PALM_POWER = _e('CT_PALM', '0.25')              # Palm of the Crane
PATIENT_EVERY, SHARP_MORE = 3, 1.2
QUICKENED_TEACHINGS, DILIGENT_PALM = 2, 2
# Slot 2.
TWIN_SHARE = _e('CT_TWIN', '0.4')
SHELTER_BELOW, SHELTER_PCT = 0.35, 0.05
RENEWING_GUST_S = 6.0
RISEN_MORE, RISEN_S = _e('CT_RISEN', '1.4'), 8.0
WINGS_CHANCE = 0.25
# Slot 3.
DEEP_S = 6.0
BURST_PER, BURST_MOST = 0.05, 0.5
ECHO_SHARE, ECHO_TICKS = 0.4, 6
COCOON_BELOW, COCOON_EVERY = 0.35, 20.0
WHEEL_S = 1.0

ALLIES, TANK, OTHERS = 5, 0, [1, 2, 3, 4]
RENEW_EVERY = 5.0

TIGER_PALM, BLACKOUT_KICK, RSK = D.rank_at(90320), D.rank_at(90321), D.rank_at(90322)
VIVIFY, RENEWING_MIST, ENVELOPING_MIST = D.rank_at(90301), D.rank_at(90302), D.rank_at(90303)
SCK = 90325
RIPTIDE, HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(61295), D.rank_at(20473), D.rank_at(25914)
RENEW = D.rank_at(139)
TP_ENERGY = D.row(TIGER_PALM)[D.F['ManaCost']]
ENVELOPING_PCT, SPLASH_PCT = 0.3, 0.5           # monk.cpp:648, 152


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
              renew={a: -1.0 for a in range(ALLIES)}, renew_turn=0, teach=0, teach_until=-1.0, cp=0,
              risen={a: -1.0 for a in range(ALLIES)}, cocoon={a: -99.0 for a in range(ALLIES)}, sharp=False,
              palms=0, crit_acc=0.0, wings_acc=0.0)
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
        if pick(1, 'Risen Gust') and st['risen'][a] > sim.t + 1e-9:
            amount *= RISEN_MORE
        if st['sharp']:
            st['sharp'] = False
            amount *= SHARP_MORE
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
        if pick(1, 'Twin Gusts'):
            shares.append(TWIN_SHARE)
        for a, share in zip(injured(len(shares)), shares):
            gust_on(a, share, more)

    def rising_mist():
        reached = [a for a in range(ALLIES) if active('rm', a) or active('env', a)]
        more = 1.0 + min(BURST_MOST, BURST_PER * len(reached)) if pick(2, 'Mist Burst') else 1.0
        seconds = DEEP_S if pick(2, 'Deep Rising') else RISING_S
        sim._bleed()
        for a in reached:
            low = sim.deficit[a] > (1.0 - COCOON_BELOW) * ALLY_HEALTH
            got = sim.heal('Rising Mist', hp * RISING_POWER * more, rune=True, modifiers=False, can_crit=False,
                           ally=a)
            if pick(1, 'Risen Gust'):
                st['risen'][a] = sim.t + RISEN_S
            if pick(2, 'Rising Echo'):
                tick = hp * RISING_POWER * more * ECHO_SHARE / ECHO_TICKS
                for k in range(1, ECHO_TICKS + 1):
                    sim.at(float(k), lambda s, x=a, t=tick: s.heal('Rising Echo', t, rune=True, modifiers=False,
                                                                   can_crit=False, ally=x))
            if pick(2, 'Cocooning Rise') and low and sim.t - st['cocoon'][a] >= COCOON_EVERY - 1e-9:
                st['cocoon'][a] = sim.t
                sim.shield('Cocooning Rise', got)
            if active('rm', a):
                extend('rm', a, seconds, rm_full)
            if active('env', a):
                extend('env', a, seconds, env_full)

    # ---- the kit -------------------------------------------------------------------------------------------------
    def tiger_palm(sim):
        st['cp'] = min(5, st['cp'] + 2)
        k = DILIGENT_PALM if pick(0, 'Diligent Student') else 1
        if pick(0, 'Patient Lessons'):
            st['palms'] += 1
            if st['palms'] >= PATIENT_EVERY:
                st['palms'] = 0
                k += 1
        if pick(0, 'Sharp Lesson'):
            st['crit_acc'] += sim.p.melee_crit
            if st['crit_acc'] >= 1.0:
                st['crit_acc'] -= 1.0
                st['sharp'] = True
                k += 1
        teach(k)
        if pick(0, 'Palm of the Crane'):
            a = injured()[0]
            sim.heal('Palm of the Crane', hp * PALM_POWER, rune=True, modifiers=False, can_crit=False, ally=a)

    def blackout_kick(sim):
        count = teachings()
        st['teach'] = 0
        more = FULL_MORE if count >= FULL_TEACHINGS else 1.0
        gust(more)

        def extra(s):
            gust(more)
            if pick(1, 'Crane Wings'):
                st['wings_acc'] += WINGS_CHANCE
                if st['wings_acc'] >= 1.0:
                    st['wings_acc'] -= 1.0
                    gust(more)
            if pick(2, 'Turning Wheel'):
                s.reduce_cooldown('Rising Sun Kick', WHEEL_S)
        for i in range(1, count + 1):
            sim.at(KICK_DELAY * i, extra)
        sim.reduce_cooldown('Rising Sun Kick', 1.0)

    def rising_sun_kick(sim):
        rising_mist()
        if pick(0, 'Quickened Lesson'):
            teach(QUICKENED_TEACHINGS)

    def spinning(sim):
        st['cp'] = 0
        st['spun'] = False

        def spin(s):
            if rune:                                    # the Crane Spin: the injured allies within 8 yards
                s._bleed()
                for a in SPIN_ALLIES:
                    if s.deficit[a] > 0:
                        s.heal('Crane Spin', hp * SPIN_POWER, rune=True, modifiers=False, can_crit=False, ally=a)
            if n >= 3 and not st['spun']:
                st['spun'] = True
                teach(1)
        sim.channel('Spinning Crane Kick', D.duration(SCK), 3, spin)

    def renewing_mist(sim):
        a = next((x for x in injured(ALLIES) if not active('rm', x)), TANK)
        lay('rm', a, rm_full)

    def enveloping(sim):
        lay('env', TANK, env_full)

    def vivify(sim, ally=TANK):
        cast = (D.effect(VIVIFY, 0) + coef(VIVIFY) * hp) * sim.p.healing_done
        sim.heal('Vivify', on(ally, cast), modifiers=False, ally=ally)
        sim.heal('Vivify (splash)', cast * SPLASH_PCT / sim.p.healing_done, targets=rm_count())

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
