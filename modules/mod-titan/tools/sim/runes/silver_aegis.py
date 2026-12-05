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
- Interactions: Flash Heal (and Binding Heal) on an ally with Weakened Soul lays a Silver Ward of FLASH_WARD; Pain
  Suppression fills the Vigils and lays a Ward of SUPPRESSION_WARD on its ally; Renew on a Silver Ward's ally keeps
  the Ward 15 sec longer (not modelled: at the model's incoming damage no shield runs out unused).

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
are cast where they pay (Binding Heal, Greater Heal, Prayer of Healing), with or without the rune.
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 62, 'The Silver Aegis', 'heal', 'healer'
SLOTS = [
    ['Tempered Ward', 'Hallowed Ward', 'Renewed Ward', 'Binding Ward', 'Mending Ward'],
    ['Steadfast Vigil', 'Deep Vigil', 'Echoing Vigil', 'Mending Vigil', 'Suppressing Vigil'],
    ['Radiant Penance', 'Swift Penance', 'Mending Penance', 'Greater Aegis', 'Prayer of Shielding'],
]

_e = lambda k, v: float(os.environ.get(k, v))
# ---- the core (actual amounts, rune power in) -----------------------------------------------------------------
WARD_PWS = _e('SA_WARD', '1.2')           # Power Word: Shield's Silver Ward
WARD_SEC, WARD_CAP = 15.0, _e('SA_CAP', '4.0')
VIGIL_MOST = int(_e('SA_MOST', '10'))
NOVA_PER = _e('SA_NOVA', '0.5')          # per Vigil, on each of 5 allies
NOVA_ALLIES = 5
FLASH_WARD = _e('SA_FLASH', '0.5')        # Flash Heal on a Weakened Soul ally
SUPPRESSION_WARD = 3.0
# ---- slot 1: Ward ---------------------------------------------------------------------------------------------
TEMPERED = _e('SA_TEMPERED', '1.4')
HALLOWED_HEAL = _e('SA_HALLOWED', '0.3')  # a Silver Ward that breaks heals its ally for 30% of its size
RENEWED_WARD = _e('SA_RENEWED', '1.0')
BINDING_WARD = _e('SA_BINDING', '0.25')    # on both
MENDING_WARD = _e('SA_MENDING', '0.4')    # each jump
# ---- slot 2: Vigil --------------------------------------------------------------------------------------------
DEEP_PER = _e('SA_DEEP', '0.04')          # Deep Vigil: the Nova's Wards 4% stronger for each Vigil it spends
ECHOING_VIGIL = _e('SA_ECHOING', '0.5')   # Echoing Vigil: the Nova's Wards give half a Vigil each as they break
MENDING_VIGILS = int(_e('SA_MVIG', '3'))  # Mending Vigil: Prayer of Mending's first 3 jumps a Vigil each
SUPPRESSION_CD = _e('SA_SUPCD', '45')
# ---- slot 3: Penance ------------------------------------------------------------------------------------------
RADIANT = _e('SA_RADIANT', '1.3')
SWIFT_CD = 8.0
MENDING_PENANCE = _e('SA_MPEN', '0.25')    # each ally the nova wards is healed for 40% of its Ward
GREATER_PER = _e('SA_GREATER', '2.6')     # Greater Heal: its ally a Ward of 160% per Vigil
SHIELDING_SHARE = _e('SA_SHIELDING', '1.3')   # Prayer of Healing spends them as Penance does, on its 5
SPEND_AT = 6                              # the rotation: the second spender at 6 Vigils or more

# ---- the group ------------------------------------------------------------------------------------------------
DTPS = _e('TITAN_SIM_DTPS', '8000')
TANK_SHARE, ALLIES, ALLY_HEALTH = 0.4, 5, 12000.0
DRAIN_EVERY = 0.2
SUPPRESSION = 0.4

PWS, PENANCE, PENANCE_HEAL = D.rank_at(17), D.rank_at(47540), 47750
POM, RENEW, FLASH = D.rank_at(33076), D.rank_at(139), D.rank_at(2061)
GREATER, POH, BINDING = D.rank_at(2060), D.rank_at(596), D.rank_at(32546)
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
    st = {'vigil': 0.0, 'placed': 0.0, 'wasted': 0.0}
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
    def shield(a, source, amount, seconds, ward=False):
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
                return
        shields[a].append({'source': source, 'left': amount, 'until': sim.t + seconds, 'ward': ward,
                           'half': amount * 0.5, 'half_given': False, 'size': amount,
                           'vigils': source != 'Silver Nova'})

    def ward(a, amount, source='Silver Ward'):
        if rune:
            shield(a, source, amount, ward_sec, ward=True)

    def drain(s):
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
                    if sh['vigils'] and has('Steadfast Vigil') and not sh['half_given'] \
                            and sh['left'] <= sh['half'] + 1e-9:
                        sh['half_given'] = True
                        gain_vigil()
                    if sh['left'] <= 1e-6:
                        if sh['vigils']:
                            gain_vigil()
                        elif has('Echoing Vigil'):
                            gain_vigil(ECHOING_VIGIL)
                        if rune and sh['ward'] and has('Hallowed Ward'):
                            heal('Hallowed Ward', sh['size'] * HALLOWED_HEAL, a, core=False)
                        continue
                keep.append(sh)
            shields[a] = keep
            deficit[a] = min(ALLY_HEALTH, deficit[a] + dmg)
        s.at(DRAIN_EVERY, drain)

    sim.at(DRAIN_EVERY, drain)

    def nova(target, share=1.0):
        n = st['vigil']
        st['vigil'] = 0.0
        if n <= 0:
            return
        each = power * NOVA_PER * n * share * (RADIANT if has('Radiant Penance') else 1.0)
        if has('Deep Vigil'):
            each *= 1.0 + DEEP_PER * n
        order = [target] + [a for a in range(ALLIES) if a != target]
        for a in order[:NOVA_ALLIES]:
            ward(a, each, 'Silver Nova')
            if has('Mending Penance'):
                heal('Mending Penance', each * MENDING_PENANCE, a, core=False)

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def most_injured():
        return max(range(ALLIES), key=lambda a: deficit[a])

    def pws(a):
        def fn(s):
            weakened[a] = s.t + 15.0
            shield(a, 'Power Word: Shield', (D.effect(PWS, 0) + PWS_COEF * hp) * done, D.duration(PWS))
            ward(a, power * WARD_PWS)
        return fn

    def penance_bolt(a, last):
        def fn(s):
            heal('Penance', D.effect(PENANCE_HEAL, 0) + D.coefficient(PENANCE_HEAL) * hp, a)
            if rune and last:
                nova(a)
        return fn

    def mending(s):
        amount = D.effect(POM, 0) + POM_COEF * hp
        for i in range(5):
            def jump(s2, i=i):
                a = most_injured()
                heal('Prayer of Mending', amount, a)
                if rune and has('Mending Ward'):
                    ward(a, power * MENDING_WARD)
                if rune and has('Mending Vigil') and i < MENDING_VIGILS:
                    gain_vigil()
            s.at(1.0 * i, jump)

    def renew(a):
        def fn(s):
            renew_until[a] = s.t + D.duration(RENEW)
            tick = D.effect(RENEW, 0) + D.coefficient(RENEW, 'dot') * hp
            for i in range(1, 6):
                s.at(3.0 * i, lambda s2: heal('Renew', tick, a, can_crit=False))
            if rune and has('Renewed Ward'):
                ward(a, power * RENEWED_WARD)
        return fn

    def flash(a):
        def fn(s):
            heal('Flash Heal', D.effect(FLASH, 0) + D.coefficient(FLASH) * hp, a)
            if rune and weakened[a] > s.t + 1e-9:
                ward(a, power * FLASH_WARD)
        return fn

    def binding(a):
        def fn(s):
            amount = D.effect(BINDING, 0) + D.coefficient(BINDING) * hp
            heal('Binding Heal', amount, a)
            heal('Binding Heal', amount, 4)                    # the Hero: ally 4
            if rune and has('Binding Ward'):
                ward(a, power * BINDING_WARD)
                ward(4, power * BINDING_WARD)
            if rune and weakened[a] > s.t + 1e-9:
                ward(a, power * FLASH_WARD)
        return fn

    def greater(a):
        def fn(s):
            heal('Greater Heal', D.effect(GREATER, 0) + D.coefficient(GREATER) * hp, a)
            if rune and has('Greater Aegis'):
                n = st['vigil']
                st['vigil'] = 0.0
                ward(a, power * GREATER_PER * n, 'Greater Aegis')
        return fn

    def prayer(s):
        amount = D.effect(POH, 0) + D.coefficient(POH) * hp
        for a in range(ALLIES):
            heal('Prayer of Healing', amount, a)
        if rune and has('Prayer of Shielding'):
            nova(0, SHIELDING_SHARE)

    def suppression(s):
        suppressed[0] = s.t + 8.0
        if rune:
            st['vigil'] = vigil_most
            ward(0, power * SUPPRESSION_WARD)

    penance_cd = SWIFT_CD if has('Swift Penance') else D.cooldown(PENANCE)
    suppression_cd = SUPPRESSION_CD if has('Suppressing Vigil') else 180.0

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
        # The second spender: once the Vigils are nearly full and Penance is not about to come back.
        spend = rune and st['vigil'] >= SPEND_AT - 1e-9 and sim.cooldown_left('Penance') > 3.0
        if has('Prayer of Shielding') and spend:
            return filler('Prayer of Healing', prayer, POH)
        if has('Greater Aegis') and spend:
            return filler('Greater Heal', greater(0), GREATER)
        renew_on = (0, 1, 2, 3) if has('Renewed Ward') else (0, 1, 2)
        for a in renew_on:
            if renew_until[a] <= sim.t + 1e-9:
                return lambda a=a: sim.use('Renew', renew(a))
        a = most_injured()
        if has('Binding Ward'):
            return filler('Binding Heal', binding(a), BINDING)
        return filler('Flash Heal', flash(a), FLASH)

    sim.run(rotation)
    sim.state['vigils'] = (st.get('gained', 0.0), st.get('over', 0.0))
    sim.state['effective'] = {k: v / sim.duration for k, v in effective.items()}
    sim.state['ehps'] = sum(effective.values()) / sim.duration
    sim.state['placed'] = st['placed'] / sim.duration
    sim.state['wasted'] = st['wasted'] / sim.duration
