"""Rune of the Radiant Blade (91), a new rune (.agents/plans/radiant-blade/radiant-blade.PLAN.md): Paladin melee
DPS. src/runes.cpp: the Radiant Blade's section (GainGuidance, RadiantEcho, LightSear, RadiantBladeFall, Seared;
its constants by the RadiantModifier enum).

Profile 'striker', the Final Verdict's Paladin (runes/final_verdict.py): its two-hander, Seal of Righteousness up.

The design:
- Divine Guidance (95486: GUIDANCE_MOST at most, 20 sec from the last): every melee ability the Hero lands on an enemy
  gives 1 (the server's rune aura answers any; the Paladin's kit here has none but these), Crusader Strike 2,
  Judgement 2 (and the target is Seared for 10 sec).
- Divine Storm spends all of it: ECHO_DELAY later the Radiant Echo (95488) strikes every enemy within 8 yards of the
  Hero for (ECHO_BASE + ECHO_PER x Guidance spent) of the Divine Storm's average hit, as Holy (a rune strike: melee
  crit, rune power x2).
- Light Sear (95490) takes Holy Shock's place (its 6 sec cooldown). One enemy within 8 yards of the target: the
  Searing Lance (95491), LANCE_POWER of power (the higher of Holy spell power and half the attack power, the Final
  Verdict's rule). More: the Sunburst (95492) on each of them for a share of a Lance (SUNBURST_SHARE, SUNBURST_LESS
  less for each enemy past the second, SUNBURST_LEAST at least). Each Guidance held: SEAR_PER_GUIDANCE more. On a
  Seared target (the mark spent) it strikes both ways: the Lance on the target and the Sunburst on every enemy about
  it, the target too (on a lone one: the share for one, SUNBURST_SHARE).
- Crusader Strike with BLADE_AT or more Guidance held (the 2 it gives counted) calls a Radiant Blade (95494) down on
  its target: BLADE_POWER of power to it and (95501) every enemy within 5 yards.

The options (slot x 5 + choice, runes.cpp's RadiantModifier):
- Guidance: Boundless Guidance (15 at most, each spent 30% of the Echo), Crusader's Calling (Crusader Strike 3, its
  Blade from 4), Judged by Light (a Judgement 5), Guided Fervor (every 2nd swing 1; 2% attack speed a Guidance held),
  Patient Light (Divine Storm keeps 2 after the Echo counts them all).
- Echo: Twin Echo (a second sweep, 50%, ECHO_DELAY later), Blade Tempest (an Echo of 7 or more: a Blade on each of the
  3 nearest it struck, no splash), Mending Echo (5% of its damage healed to the Hero and each ally near), Exposing
  Light (the enemies it struck take 15% more from the rune's strikes for 6 sec, its own hit too), Searing Echo (it
  Sears what it strikes; Light Sear also Lances every other Seared enemy about its target for 50%).
- Sear: Piercing Lance (the Lance 40% more), Wide Sunburst (12 yards, 30% more), Scorched Ground (6 sec of ground: 4%
  of the Lance a second to each in it), Consuming Light (up to 5 Guidance spent, 45% each instead of 4% held),
  Echoing Sear (the Echo finishes Light Sear's cooldown; the next one 25% more).

The kit (no rune): runes/final_verdict.py's (Judgement of Light, Crusader Strike, Divine Storm, Consecration,
Exorcism, Hammer of Wrath, Avenging Wrath, Seal of Righteousness), with Holy Shock (25902 at 60: 585 + 42.86% of
spell power, Holy, 6 sec) on cooldown on the enemy.

Approximations: expected values. The pack: 5 enemies close together, all within 8 yards of the Hero and of each
other (Divine Storm strikes 4, the Echo and the Sunburst all 5, a Blade all 5; Wide Sunburst's 12 yards finds no
more). Mana is not modelled. Mending Echo's heal is scored as healing (the Hero's own share only). Scorched Ground:
the pack stands in it for its 6 sec.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 91, 'Radiant Blade', 'damage', 'striker'
SLOTS = [
    ['Boundless Guidance', "Crusader's Calling", 'Judged by Light', 'Guided Fervor', 'Patient Light'],
    ['Twin Echo', 'Blade Tempest', 'Mending Echo', 'Exposing Light', 'Searing Echo'],
    ['Piercing Lance', 'Wide Sunburst', 'Scorched Ground', 'Consuming Light', 'Echoing Sear'],
]

JUDGEMENT, JOR = D.rank_at(20271), 20187
CRUSADER_STRIKE, DIVINE_STORM, EXORCISM = D.rank_at(35395), D.rank_at(53385), D.rank_at(879)
CONSECRATION, HAMMER, WRATH = D.rank_at(26573), D.rank_at(24275), D.rank_at(31884)
HOLY_SHOCK, HOLY_SHOCK_DAMAGE = D.rank_at(20473), D.rank_at(25912)
WRATH_MORE, WRATH_SECONDS = 1.0 + D.effect(WRATH, 0) / 100.0, D.duration(WRATH)
HAMMER_BELOW = 0.20

# ---- the core (src/runes.cpp, the Radiant Blade's tuning) ---------------------------------------------------------
GUIDANCE_MOST, GUIDANCE_SECONDS = 10, 20.0         # GUIDANCE_MOST, GUIDANCE_MS
CRUSADER_GUIDANCE, JUDGEMENT_GUIDANCE = 2, 2        # CRUSADER_GUIDANCE, JUDGEMENT_GUIDANCE
ECHO_BASE, ECHO_PER, ECHO_DELAY = 1.0, 0.15, 0.5    # ECHO_BASE, ECHO_PER_GUIDANCE, ECHO_DELAY_MS
LANCE_POWER, SEAR_PER_GUIDANCE = 1.1, 0.04          # LANCE_POWER, SEAR_PER_GUIDANCE
SUNBURST_SHARE, SUNBURST_LESS, SUNBURST_LEAST = 0.5, 0.05, 0.25     # SUNBURST_SHARE, SUNBURST_LESS, SUNBURST_LEAST
BLADE_AT, BLADE_POWER = 5, 0.7                      # BLADE_AT, BLADE_POWER
SEARED_SECONDS = 10.0                               # SEARED_MS
# ---- the options --------------------------------------------------------------------------------------------------
BOUNDLESS_MOST, BOUNDLESS_PER = 15, 0.30           # Boundless Guidance: 15 at most, each spent 30% of the Echo
CALLING_GUIDANCE, CALLING_BLADE_AT = 3, 4           # Crusader's Calling: 3 a Crusader Strike, its Blade from 4
JUDGED_GUIDANCE = 5                                 # Judged by Light
FERVOR_HASTE, FERVOR_SWINGS = 0.02, 2              # Guided Fervor: attack speed a Guidance; every 2nd swing 1
TWIN_ECHO_SHARE = 0.5                               # Twin Echo (a second sweep ECHO_DELAY later)
TEMPEST_AT, TEMPEST_BLADES = 7, 3                   # Blade Tempest: an Echo of 7 or more, 3 Blades (no splash)
SEARING_ECHO_SHARE = 0.5                            # Searing Echo: the Lance on each other Seared enemy
MENDING_SHARE = 0.05                                # Mending Echo: of its damage, to the Hero and each ally near
EXPOSING_MORE, EXPOSING_SECONDS = 0.15, 6.0         # Exposing Light: the rune's Holy hits on enemies the Echo hit
PIERCING_MORE = 1.4                                 # Piercing Lance
WIDE_MORE = 1.3                                     # Wide Sunburst (12 yards: no more enemies in this pack)
SCORCHED_SHARE, SCORCHED_TICKS = 0.04, 6            # Scorched Ground: a Lance's share a second to each in it
CONSUMING_MOST, CONSUMING_PER = 5, 0.45             # Consuming Light: Guidance spent, each instead of 4%
PATIENT_KEEP = 2                                    # Patient Light: Guidance kept after the Echo's spend
ECHOING_SEAR_MORE = 1.25                            # Echoing Sear: the Light Sear an Echo readied


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    sp, ap = p.spell_power, p.attack_power
    power = max(sp, ap / 2.0)
    st = sim.state
    st.update(guidance=0, guidance_until=-1.0, wrath_until=-1.0, seared_until=-1.0, exposed_until=-1.0)
    most = BOUNDLESS_MOST if pick(0, 'Boundless Guidance') else GUIDANCE_MOST
    blade_at = CALLING_BLADE_AT if pick(0, "Crusader's Calling") else BLADE_AT

    def mult(school='holy'):
        return WRATH_MORE if st['wrath_until'] > sim.t + 1e-9 else 1.0

    def hit(source, amount, school, kind, targets=1, rune_hit=False):
        return sim.hit(source, amount * mult(school), school, kind, targets=targets, rune=rune_hit)

    def held():
        if st['guidance_until'] <= sim.t + 1e-9:
            st['guidance'] = 0
        return st['guidance']

    def gain(k):
        if not rune:
            return
        st['guidance'] = min(most, held() + k)
        st['guidance_until'] = sim.t + GUIDANCE_SECONDS

    def haste():
        return 1.0 + (FERVOR_HASTE * held() if pick(0, 'Guided Fervor') else 0.0)

    def exposed():
        return 1.0 + (EXPOSING_MORE if st['exposed_until'] > sim.t + 1e-9 else 0.0)

    def radiant(source, amount, targets=1):
        """A rune strike of Holy (melee crit, x2), Exposing Light's 10% on the enemies the Echo hit."""
        return hit(source, amount * exposed(), 'holy', 'melee', targets=targets, rune_hit=True)

    def seal(sim, hits=1):
        hit('Seal of Righteousness', (ap * 0.022 + 0.044 * sp) * p.weapon[2], 'holy', 'spell', targets=hits)

    def swing(sim):
        hit('Auto attack', sim.weapon(), 'physical', 'auto')
        seal(sim)
        if pick(0, 'Guided Fervor'):
            st['swings'] = st.get('swings', 0) + 1
            if st['swings'] % FERVOR_SWINGS == 0:
                gain(1)
        sim.at(sim.hasted(p.weapon[2]) / haste(), swing)

    sim.at(0.0, swing)

    # ---- the rune ------------------------------------------------------------------------------------------------
    def blade(sim, targets):
        radiant('Radiant Blade', power * BLADE_POWER, targets=targets)

    def echo(sim, storm_hit, spent):
        per = BOUNDLESS_PER if pick(0, 'Boundless Guidance') else ECHO_PER
        amount = storm_hit * sim.armor_factor() * (ECHO_BASE + per * spent)
        if pick(1, 'Exposing Light'):
            st['exposed_until'] = sim.t + EXPOSING_SECONDS      # the Echo's own hit too (the mark lands first)
        dealt = radiant('Radiant Echo', amount, targets=n) * n
        if pick(1, 'Mending Echo'):
            sim.heal('Mending Echo', dealt * MENDING_SHARE, rune=True)
        if pick(1, 'Twin Echo'):
            sim.at(ECHO_DELAY, lambda s: radiant('Radiant Echo', amount * TWIN_ECHO_SHARE, targets=n))
        if pick(1, 'Blade Tempest') and spent >= TEMPEST_AT:
            for _ in range(min(TEMPEST_BLADES, n)):
                blade(sim, 1)                                   # each on its own enemy only
        if pick(1, 'Searing Echo'):
            st['seared_until'] = st['echo_seared_until'] = sim.t + SEARED_SECONDS
        if pick(2, 'Echoing Sear'):
            sim.cooldowns['Light Sear'] = sim.t
            st['readied'] = True

    def sunburst_share(k):
        share = max(SUNBURST_LEAST, SUNBURST_SHARE - SUNBURST_LESS * max(0, k - 2)) if k > 1 else SUNBURST_SHARE
        return share * (WIDE_MORE if pick(2, 'Wide Sunburst') else 1.0)

    def light_sear(sim):
        g = held()
        more = 1.0 + SEAR_PER_GUIDANCE * g
        if pick(2, 'Consuming Light'):
            spent = min(CONSUMING_MOST, g)
            st['guidance'] = g - spent
            more = 1.0 + CONSUMING_PER * spent + SEAR_PER_GUIDANCE * (g - spent)
        if st.get('readied'):
            st['readied'] = False
            more *= ECHOING_SEAR_MORE
        lance = power * LANCE_POWER * more
        seared = st['seared_until'] > sim.t + 1e-9
        others = n > 1 and st.get('echo_seared_until', -1.0) > sim.t + 1e-9     # Searing Echo's marks about it
        st['seared_until'] = st['echo_seared_until'] = -1.0
        pierce = PIERCING_MORE if pick(2, 'Piercing Lance') else 1.0
        if n == 1 or seared:
            radiant('Searing Lance', lance * pierce)
        if others:
            radiant('Searing Lance', lance * pierce * SEARING_ECHO_SHARE, targets=n - 1)
        if n > 1 or seared:
            radiant('Sunburst', lance * sunburst_share(n), targets=n)
        if pick(2, 'Scorched Ground'):
            for i in range(1, SCORCHED_TICKS + 1):
                sim.at(float(i), lambda s, a=lance * SCORCHED_SHARE: hit('Scorched Ground', a * exposed(), 'holy',
                                                                       'dot', targets=n, rune_hit=True))

    # ---- the kit -------------------------------------------------------------------------------------------------
    def judgement(sim):
        hit('Judgement of Righteousness', D.effect(JOR, 0) + D.coefficient(JOR) * sp + D.coefficient(JOR, 'ap') * ap,
            'holy', 'melee')
        gain(JUDGED_GUIDANCE if pick(0, 'Judged by Light') else JUDGEMENT_GUIDANCE)
        if rune:
            st['seared_until'] = sim.t + SEARED_SECONDS

    def crusader(sim):
        hit('Crusader Strike', sim.normalized() * D.effect(CRUSADER_STRIKE, 1) / 100.0, 'physical', 'melee')
        seal(sim)
        gain(CALLING_GUIDANCE if pick(0, "Crusader's Calling") else CRUSADER_GUIDANCE)
        if rune and held() >= blade_at:
            blade(sim, n)

    def storm(sim):
        targets = min(n, D.row(DIVINE_STORM)[D.F['MaxTargets']] or 4)
        each = sim.weapon() * D.effect(DIVINE_STORM, 2) / 100.0
        hit('Divine Storm', each, 'physical', 'melee', targets=targets)
        seal(sim, targets)
        g = held()
        if rune and g:
            spent = g
            st['guidance'] = min(g, PATIENT_KEEP) if pick(0, 'Patient Light') else 0
            sim.at(ECHO_DELAY, lambda s: echo(s, each * sim.melee_land(True), spent))

    def holy_shock(sim):
        hit('Holy Shock', D.effect(HOLY_SHOCK_DAMAGE, 0) + D.coefficient(HOLY_SHOCK_DAMAGE) * sp, 'holy', 'spell')

    def exorcism(sim):
        hit('Exorcism', D.effect(EXORCISM, 0) + D.coefficient(EXORCISM) * sp + D.coefficient(EXORCISM, 'ap') * ap,
            'holy', 'spell')

    def hammer(sim):
        hit('Hammer of Wrath', D.effect(HAMMER, 0) + D.coefficient(HAMMER) * sp + D.coefficient(HAMMER, 'ap') * ap,
            'holy', 'ranged')

    cons_tick = D.effect(CONSECRATION, 0) + D.coefficient(CONSECRATION, 'dot') * sp \
        + D.coefficient(CONSECRATION, 'ap_dot') * ap

    def consecration(sim):
        for i in range(1, int(D.duration(CONSECRATION)) + 1):
            sim.at(float(i), lambda s: hit('Consecration', cons_tick, 'holy', 'dot', targets=n))

    def wrath(sim):
        st['wrath_until'] = sim.t + WRATH_SECONDS

    def execute():
        return sim.t >= sim.duration * (1.0 - HAMMER_BELOW)

    def rotation(sim):
        if sim.ready('Avenging Wrath'):
            return lambda: sim.use('Avenging Wrath', wrath, cooldown=D.cooldown(WRATH), gcd=0)
        if sim.ready('Judgement'):
            return lambda: sim.use('Judgement', judgement, cooldown=D.cooldown(JUDGEMENT))
        if execute() and sim.ready('Hammer of Wrath'):
            return lambda: sim.use('Hammer of Wrath', hammer, cooldown=D.cooldown(HAMMER))
        if sim.ready('Crusader Strike'):
            return lambda: sim.use('Crusader Strike', crusader, cooldown=D.cooldown(CRUSADER_STRIKE))
        if sim.ready('Divine Storm'):
            return lambda: sim.use('Divine Storm', storm, cooldown=D.cooldown(DIVINE_STORM))
        if rune and sim.ready('Light Sear'):
            return lambda: sim.use('Light Sear', light_sear, cooldown=D.cooldown(HOLY_SHOCK))
        if not rune and sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if sim.ready('Consecration'):
            return lambda: sim.use('Consecration', consecration, cooldown=D.cooldown(CONSECRATION))
        if sim.ready('Exorcism'):
            return lambda: sim.use('Exorcism', exorcism, cast=D.cast_time(EXORCISM), cooldown=D.cooldown(EXORCISM))
        return None

    sim.run(rotation)
