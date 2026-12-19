"""Rune of the Silver Aegis (62), a new rune (rune-rework/62_SilverAegis.md): the Discipline Priest's healer
rune, the absorb healer. src/runes.cpp: the Silver Aegis's section
(LaySilverWard, ShieldAbsorbed, SilverNova, SilverHit; constants by the SilverModifier enum).

Profile 'healer' (2658 healing, 23.27% spell crit, 16% haste at 60; the Healer role's 30% less on core heals and on
Power Word: Shield, healing_done 0.7). Its shares are the tooltip's, rune power in them (stored as thirds in the code,
RUNE_THIRD, as Scarlet Benediction's): "of your spell power" is RuneHealing, the healing power with the healing-done
multiplier (2658 x 0.7 = 1861).

The design:
- Power Word: Shield also lays a Silver Ward on its ally: a second shield of WARD_PWS of spell power for WARD_SEC (a
  new Ward adds to what is left of the old, up to WARD_CAP of spell power on one ally).
- Each of the Hero's shields that breaks (absorbs its last point: Power Word: Shield or a Silver Ward) gives a Vigil
  (VIGIL_MOST); the Silver Nova's own Wards give none (Echoing Vigil: half each).
- Penance spends every Vigil as its last bolt lands: its target and the 4 allies nearest it each gain a Silver Ward
  of NOVA_PER of spell power per Vigil (the Silver Nova).
- Interactions: each Penance bolt on an ally lays a Silver Ward of WARD_BOLT (giving no Vigils); once every
  LAST_STAND_EVERY sec, Power Word: Shield on an ally below LAST_STAND_BELOW health fills the Vigils and lays a Ward
  of LAST_STAND_WARD more; Penance on a Silver Ward's ally keeps the Ward 15 sec longer (not modelled: at the model's
  incoming damage no shield runs out unused).

Absorbs: only what a shield actually absorbs counts (the brief: absorbs consumed). The model runs the group's damage
itself: 5 allies take DTPS damage a second (the tank 40%, the others 15% each; Evergrove's effective-healing model,
53_Evergrove.md), drained every DRAIN_EVERY sec through the shields on each ally (oldest first); a shield that
expires unused is wasted. Pain Suppression's 40% less damage taken is counted as prevented (with the absorbs), for
the kit and the rune alike. Heals count raw, as every healer module does; the effective view (a heal fills only what
its ally is missing, 12,000 at most) is in sim.state['effective'] for the doc.

The kit (no rune): Penance (rank 1, the healer capstone, level 60: 3 bolts of 713 + 53.62% over 2 sec, 12 sec) on
cooldown on the tank, Prayer of Mending (rank 1, level 68: reachable at 48; 5 jumps of 800 + 80.57%, 10 sec) on
cooldown, Power Word: Shield (942 + 80.68%, 4 sec cooldown, Weakened Soul 15 sec on its ally) on every ally it may,
the tank first, Renew (194 + 37.6% a tick, 5 ticks of 3 sec) kept on the tank and two others, Flash Heal (902 +
80.57%, 1.5 sec) the filler on the most injured; Pain Suppression on the tank on cooldown (3 min). The options' spells
all ride on Power Word: Shield, Penance and the Silver Ward itself. Wide Nova reaches no one more in the model's
5-man group (the core's Nova already wards all 5).
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 62, 'The Silver Aegis', 'heal', 'healer'
SLOTS = [
    ['Tempered Ward', 'Hallowed Ward', 'Layered Ward', 'Shared Ward', 'Passing Ward'],
    ['Steadfast Vigil', 'Deep Vigil', 'Echoing Vigil', 'Penitent Vigil', 'Last Vigil'],
    ['Radiant Penance', 'Swift Penance', 'Mending Penance', 'Heart of the Nova', 'Wide Nova'],
]

_e = lambda k, v: float(os.environ.get(k, v))
# ---- the core (actual amounts, rune power in) -----------------------------------------------------------------
WARD_PWS = _e('SA_WARD', '1.2')           # Power Word: Shield's Silver Ward
WARD_SEC, WARD_CAP = 15.0, _e('SA_CAP', '4.0')
VIGIL_MOST = int(_e('SA_MOST', '10'))
NOVA_PER = _e('SA_NOVA', '0.5')          # per Vigil, on each of 5 allies
NOVA_ALLIES = 5
WARD_BOLT = _e('SA_BOLT', '0.2')          # each Penance bolt on an ally (no Vigils)
LAST_STAND_WARD, LAST_STAND_BELOW, LAST_STAND_EVERY = 3.0, 0.35, 60.0
# ---- slot 1: Ward ---------------------------------------------------------------------------------------------
TEMPERED = _e('SA_TEMPERED', '1.4')
HALLOWED_HEAL = _e('SA_HALLOWED', '0.3')  # a Silver Ward that breaks heals its ally for 30% of its size
LAYERED = _e('SA_LAYERED', '1.5')         # Power Word: Shield on a Warded ally
SHARED_WARD = _e('SA_SHARED', '0.3')      # the most injured ally near its target
PASSING_WARD = _e('SA_PASSING', '0.4')    # a broken Ward passes to an ally without one
# ---- slot 2: Vigil --------------------------------------------------------------------------------------------
DEEP_PER = _e('SA_DEEP', '0.04')          # Deep Vigil: the Nova's Wards 4% stronger for each Vigil it spends
ECHOING_VIGIL = _e('SA_ECHOING', '0.5')   # Echoing Vigil: the Nova's Wards give half a Vigil each as they break
LAST_VIGIL_BELOW, LAST_VIGIL_EVERY = 0.5, 30.0
# ---- slot 3: Penance ------------------------------------------------------------------------------------------
RADIANT = _e('SA_RADIANT', '1.3')
SWIFT_CD = 8.0
MENDING_PENANCE = _e('SA_MPEN', '0.25')    # each ally the nova wards is healed for 40% of its Ward
HEART = _e('SA_HEART', '2.0')             # the Penance target's Nova Ward twice (400% at most)
WIDE_NOVA_ALLIES = 7

# ---- the group ------------------------------------------------------------------------------------------------
DTPS = _e('TITAN_SIM_DTPS', '8000')
TANK_SHARE, ALLIES, ALLY_HEALTH = 0.4, 5, 12000.0
DRAIN_EVERY = 0.2
SUPPRESSION = 0.4

PWS, PENANCE, PENANCE_HEAL = D.rank_at(17), D.rank_at(47540), 47750
POM, RENEW, FLASH = D.rank_at(33076), D.rank_at(139), D.rank_at(2061)
PWS_COEF = 0.8068                         # spell_bonus_data (17): the core's
POM_COEF = 0.8057                         # 33110's


def rate(a):
    return DTPS * (TANK_SHARE if a == 0 else (1 - TANK_SHARE) / (ALLIES - 1))


def simulate(sim, picks):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    hp = sim.p.healing_power
    done = sim.p.healing_done
    power = hp * done                                   # RuneHealing
    crit = 1.0 + sim.p.spell_crit * 0.5
    shields = [[] for _ in range(ALLIES)]
    deficit = [0.0] * ALLIES
    weakened = [-1.0] * ALLIES
    renew_until = [-1.0] * ALLIES
    suppressed = [-1.0] * ALLIES
    effective = {}
    st = {'vigil': 0.0, 'placed': 0.0, 'wasted': 0.0, 'last_stand': -1e9}
    vigil_most = VIGIL_MOST
    ward_sec = WARD_SEC

    # ---- heals ----------------------------------------------------------------------------------------------------
    def heal(source, amount, ally=None, core=True, can_crit=True):
        """amount before crit; core: the healing-done multiplier applies (sim.heal's modifiers)."""
        got = sim.heal(source, amount, modifiers=core, can_crit=can_crit)
        a = ally if ally is not None else max(range(ALLIES), key=lambda x: deficit[x])
        fill = min(got, deficit[a])
        deficit[a] -= fill
        effective[source] = effective.get(source, 0.0) + fill

    def gain_vigil(n=1.0):
        if rune:
            st['gained'] = st.get('gained', 0.0) + n
            st['over'] = st.get('over', 0.0) + max(0.0, st['vigil'] + n - vigil_most)
            st['vigil'] = min(vigil_most, st['vigil'] + n)


    # ---- shields --------------------------------------------------------------------------------------------------
    def warded(a):
        return any(s['ward'] and s['until'] > sim.t + 1e-9 for s in shields[a])

    def shield(a, source, amount, seconds, ward=False, worth=1.0, passes=True):
        if amount <= 0:
            return
        st['placed'] += amount
        if ward:
            amount *= TEMPERED if has('Tempered Ward') else 1.0
            old = next((s for s in shields[a] if s['ward'] and s['until'] > sim.t + 1e-9), None)
            if old:
                room = max(0.0, max(WARD_CAP * power, amount) - old['left'])     # a big Ward keeps all it lays
                old['left'] += min(room, amount)
                old['until'] = sim.t + seconds
                old['half'] = old['left'] * 0.5
                old['worth'] = max(old['worth'], worth)
                old['passes'] = old['passes'] and passes
                return
        shields[a].append({'source': source, 'left': amount, 'until': sim.t + seconds, 'ward': ward,
                           'half': amount * 0.5, 'half_given': False, 'size': amount,
                           'worth': worth, 'passes': passes})

    def ward(a, amount, source='Silver Ward', worth=1.0, passes=True):
        if rune:
            shield(a, source, amount, ward_sec, ward=True, worth=worth, passes=passes)

    def drain(s):
        broke = []
        for a in range(ALLIES):
            dmg = rate(a) * DRAIN_EVERY
            if suppressed[a] > s.t + 1e-9:
                sim.absorbs['Pain Suppression (prevented)'] += dmg * SUPPRESSION
                dmg *= 1 - SUPPRESSION
            keep = []
            for sh in shields[a]:
                if sh['until'] <= s.t + 1e-9:
                    st['wasted'] += sh['left']
                    continue
                if dmg > 0:
                    take = min(dmg, sh['left'])
                    sh['left'] -= take
                    dmg -= take
                    sim.absorbs[sh['source']] += take
                    if sh['worth'] >= 1.0 and has('Steadfast Vigil') and not sh['half_given'] \
                            and sh['left'] <= sh['half'] + 1e-9:
                        sh['half_given'] = True
                        gain_vigil()
                    if sh['left'] <= 1e-6:
                        gain_vigil(sh['worth'])
                        if rune and sh['ward'] and has('Hallowed Ward'):
                            heal('Hallowed Ward', sh['size'] * HALLOWED_HEAL, a, core=False)
                        if rune and sh['ward'] and sh['passes'] and has('Passing Ward'):
                            broke.append(a)
                        continue
                keep.append(sh)
            shields[a] = keep
            deficit[a] = min(ALLY_HEALTH, deficit[a] + dmg)
        for a in broke:                                 # Passing Ward: the next ally without a Ward (all in reach)
            to = next((b for b in range(ALLIES) if b != a and not warded(b)), None)
            if to is not None:
                ward(to, power * PASSING_WARD, 'Passing Ward', passes=False)
        s.at(DRAIN_EVERY, drain)

    sim.at(DRAIN_EVERY, drain)

    def nova(target):
        n = st['vigil']
        st['vigil'] = 0.0
        if n <= 0:
            return
        each = power * NOVA_PER * n * (RADIANT if has('Radiant Penance') else 1.0)
        if has('Deep Vigil'):
            each *= 1.0 + DEEP_PER * n
        own = min(each * HEART, power * WARD_CAP) if has('Heart of the Nova') else each
        order = [target] + [a for a in range(ALLIES) if a != target]
        most = WIDE_NOVA_ALLIES if has('Wide Nova') else NOVA_ALLIES
        worth = ECHOING_VIGIL if has('Echoing Vigil') else 0.0
        for i, a in enumerate(order[:most]):
            amount = own if i == 0 else each
            ward(a, amount, 'Silver Nova', worth=worth, passes=False)
            if has('Mending Penance'):
                heal('Mending Penance', amount * MENDING_PENANCE, a, core=False)

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def most_injured():
        return max(range(ALLIES), key=lambda a: deficit[a])

    def pws(a):
        def fn(s):
            weakened[a] = s.t + 15.0
            fresh = power * WARD_PWS * (LAYERED if has('Layered Ward') and warded(a) else 1.0)
            shield(a, 'Power Word: Shield', (D.effect(PWS, 0) + PWS_COEF * hp) * done, D.duration(PWS))
            below, every = (LAST_VIGIL_BELOW, LAST_VIGIL_EVERY) if has('Last Vigil') \
                else (LAST_STAND_BELOW, LAST_STAND_EVERY)
            if rune and 1.0 - deficit[a] / ALLY_HEALTH < below and s.t - st['last_stand'] >= every:
                st['last_stand'] = s.t
                st['vigil'] = vigil_most
                fresh += power * LAST_STAND_WARD
            ward(a, fresh)
            if has('Shared Ward'):
                hurt = max((b for b in range(ALLIES) if b != a), key=lambda b: deficit[b])
                if deficit[hurt] > 0:
                    ward(hurt, power * SHARED_WARD, 'Shared Ward')
        return fn

    def penance_bolt(a, last):
        def fn(s):
            heal('Penance', D.effect(PENANCE_HEAL, 0) + D.coefficient(PENANCE_HEAL) * hp, a)
            ward(a, power * WARD_BOLT, worth=0.0)
            if has('Penitent Vigil'):
                gain_vigil()
            if rune and last:
                nova(a)
        return fn

    def mending(s):
        amount = D.effect(POM, 0) + POM_COEF * hp
        for i in range(5):
            def jump(s2, i=i):
                a = most_injured()
                heal('Prayer of Mending', amount, a)
            s.at(1.0 * i, jump)

    def renew(a):
        def fn(s):
            renew_until[a] = s.t + D.duration(RENEW)
            tick = D.effect(RENEW, 0) + D.coefficient(RENEW, 'dot') * hp
            for i in range(1, 6):
                s.at(3.0 * i, lambda s2: heal('Renew', tick, a, can_crit=False))
        return fn

    def flash(a):
        def fn(s):
            heal('Flash Heal', D.effect(FLASH, 0) + D.coefficient(FLASH) * hp, a)
        return fn

    def suppression(s):
        suppressed[0] = s.t + 8.0

    penance_cd = SWIFT_CD if has('Swift Penance') else D.cooldown(PENANCE)
    suppression_cd = 180.0

    def penance(target):
        def cast():
            sim.channel('Penance', 2.0, 2, lambda s: None, cooldown=penance_cd)
            length = sim.hasted(2.0)
            penance_bolt(target, False)(sim)
            sim.at(length / 2, penance_bolt(target, False))
            sim.at(length, penance_bolt(target, True))
        return cast

    def filler(name, fn, spell):
        return lambda: sim.use(name, fn, cast=D.cast_time(spell))

    def rotation(sim):
        if sim.ready('Pain Suppression'):
            return lambda: sim.use('Pain Suppression', suppression, cooldown=suppression_cd, gcd=0)
        if sim.ready('Penance'):
            return penance(0)
        if sim.ready('Prayer of Mending'):
            return lambda: sim.use('Prayer of Mending', mending, cooldown=D.cooldown(POM))
        if sim.ready('Power Word: Shield'):
            free = [a for a in range(ALLIES) if weakened[a] <= sim.t + 1e-9]
            if free:
                a = free[0]
                return lambda: sim.use('Power Word: Shield', pws(a), cooldown=D.cooldown(PWS))
        for a in (0, 1, 2):
            if renew_until[a] <= sim.t + 1e-9:
                return lambda a=a: sim.use('Renew', renew(a))
        a = most_injured()
        return filler('Flash Heal', flash(a), FLASH)

    sim.run(rotation)
    sim.state['vigils'] = (st.get('gained', 0.0), st.get('over', 0.0))
    sim.state['effective'] = {k: v / sim.duration for k, v in effective.items()}
    sim.state['ehps'] = sum(effective.values()) / sim.duration
    sim.state['placed'] = st['placed'] / sim.duration
    sim.state['wasted'] = st['wasted'] / sim.duration
