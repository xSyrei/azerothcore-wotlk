"""Rune of the Final Verdict (59), new rune prototype (.agents/plans/rune-rework/59_FinalVerdict.md): Paladin,
Retribution, single target.

The Hero (level 60) plays Retribution on the profile's two-hander. The kit (as runes/sanctified_paragon.py's, with
Hammer of Wrath and Avenging Wrath added; ranks at 60 from the patched Spell.dbc, spell_bonus_data's shares):
- Seal of Righteousness up: each swing, Crusader Strike and Divine Storm target takes (2.2% of attack power + 4.4% of
  Holy spell power) x weapon speed as Holy (spell_paladin.cpp:1220).
- Judgement of Light (20271, 10 sec): Judgement of Righteousness' hit (20187: 1 + 32% of spell power + 20% of
  attack power, Holy; a melee-class spell: melee crit, crits double).
- Crusader Strike (35395, 4 sec): 75% normalized weapon damage, Physical.
- Divine Storm (53385, the Retribution capstone, a level 60 roll; 10 sec): 110% weapon damage to 4 enemies, Physical.
- Consecration (20924, 8 sec): 56 + 4% of spell power + 4% of attack power a second to every enemy in it, 8 sec.
- Exorcism (10314, 15 sec, 1.5 sec cast): 596 + 15% of spell power + 15% of attack power, Holy.
- Hammer of Wrath (24239, 6 sec, the enemy below 20% health): 599 + 15% / 15%, Holy (ranged: melee crit).
- Avenging Wrath (31884: level 70, Wildcard Reachable 50; 180 sec): 20% more damage for 20 sec, at the pull.

The rune: Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath each grant 1 Zeal (5 most, 20 sec).
Judgement spends every Zeal and calls the Verdict on its enemy (a rune strike: Holy, melee crit, crits double, rune
power x2): VERDICT_BASE + VERDICT_PER_ZEAL x Zeal of the Hero's power, the higher of Holy spell power and half the
attack power (the Dawnbound Crusader's and the Paragon's rule). A critical Crusader Strike grants 1 more Zeal (its
expected share: the melee crit chance). Hammer of Wrath: the Verdict on an enemy below 20% finishes Hammer of Wrath's
cooldown. Zeal is kept as an expected (fractional) count.

Rotation: Avenging Wrath on cooldown, Judgement when ready, Hammer of Wrath when usable, Crusader Strike, Divine
Storm, Consecration, Exorcism (cast) on cooldown. Approximations: an enemy's health falls evenly, so it is below 35%
for the last 35% of the fight and below 20% for the last 20%. The pack stands in Consecration and in melee (Divine
Storm reaches 4; the Verdict's target and Divine Storm's 4 the same). Mana is not modelled.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 59, 'Final Verdict', 'damage', 'striker'
SLOTS = [
    ['Fervent Strikes', 'Exorcist Zeal', "Hammer's Fervor", 'Storm of Zeal', 'Swift Judgement'],
    ['Heavy Hammer', 'Echoing Verdict', 'Storm Verdict', 'Exorcist Verdict', 'Crusader Verdict'],
    ['Sentence', 'Final Judgement', 'Burning Sentence', 'Zealous Momentum', "Hammer's Sentence"],
]

JUDGEMENT, JOR = D.rank_at(20271), 20187
CRUSADER_STRIKE, DIVINE_STORM, EXORCISM = D.rank_at(35395), D.rank_at(53385), D.rank_at(879)
CONSECRATION, HAMMER, WRATH = D.rank_at(26573), D.rank_at(24275), D.rank_at(31884)
WRATH_MORE, WRATH_SECONDS = 1.0 + D.effect(WRATH, 0) / 100.0, D.duration(WRATH)
EXECUTE, HAMMER_BELOW = 0.35, 0.20

# The rune (tuned).
ZEAL_MOST, ZEAL_SECONDS = 5, 20.0
VERDICT_BASE, VERDICT_PER_ZEAL = 0.40, 0.45
CRIT_ZEAL = 1                              # a critical Crusader Strike's Zeal more
# Slot 1: Zeal.
FERVENT_ZEAL = 2                           # Crusader Strike's
EXORCIST_ZEAL, EXORCIST_CAST = 2, 0.5      # Exorcism's Zeal; its cast this much shorter
FERVOR_ZEAL = 3                            # Hammer's Fervor: Hammer of Wrath's; a Verdict readying it 1 more
STORM_ZEAL_MOST = 3                        # Divine Storm: a Zeal an enemy struck, 3 most (2 on one)
STORM_ZEAL_ALONE = 2
SWIFT_COOLDOWN = 8.0                       # Swift Judgement: Judgement's cooldown
# Slot 2: Verdict.
HEAVY_MORE = 1.25
ECHO_SHARE, ECHO_DELAY = 0.30, 1.5
STORM_SHARE, STORM_STORMED_SHARE, STORM_STORMED_SECONDS = 0.25, 0.40, 6.0   # Storm Verdict: the others' share
CRUSADER_VERDICT_POWER = 0.80              # the next Crusader Strike's Holy rider, of power
EXORCIST_VERDICT = 0.5                     # Exorcism's Verdict, of a Verdict for the Zeal held (none spent)
# Slot 3: Sentence.
SENTENCE_MORE, SENTENCE_SECONDS = 1.15, 10.0
FINAL_MORE = 1.6
BURNING_SHARE, BURNING_TICKS = 0.25, 3     # of the Verdict as dealt, over 6 sec
MOMENTUM_HASTE, MOMENTUM_SECONDS, MOMENTUM_AT = 0.25, 6.0, 4
SENTENCE_ZEAL, HAMMER_FREE_SECONDS = 5, 8.0   # Hammer's Sentence: 5 spent frees Hammer of Wrath on the target


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    sp, ap = p.spell_power, p.attack_power
    power = max(sp, ap / 2.0)
    st = sim.state
    st.update(zeal=0, zeal_until=-1.0, wrath_until=-1.0, sentence_until=-1.0, momentum_until=-1.0,
              crusader_rider=False, exo_free=False, holy_more_until=-1.0, stormed_at=-99.0, hammer_free_until=-1.0)
    most, per_zeal = ZEAL_MOST, VERDICT_PER_ZEAL

    def execute(below):
        return sim.t >= sim.duration * (1.0 - below)

    def mult(school='holy'):
        m = WRATH_MORE if st['wrath_until'] > sim.t + 1e-9 else 1.0
        if school == 'holy' and st['sentence_until'] > sim.t + 1e-9:
            m *= SENTENCE_MORE
        return m

    def hit(source, amount, school, kind, targets=1, rune_hit=False, crit=None):
        return sim.hit(source, amount * mult(school), school, kind, targets=targets, rune=rune_hit, crit=crit)

    def haste():
        return 1.0 + (MOMENTUM_HASTE if st['momentum_until'] > sim.t + 1e-9 else 0.0)

    def zeal(k=1):
        if not rune:
            return
        if st['zeal_until'] <= sim.t + 1e-9:
            st['zeal'] = 0
        st['zeal'] = min(most, st['zeal'] + k)
        st['zeal_until'] = sim.t + ZEAL_SECONDS

    def seal(sim, hits=1):
        amount = (ap * 0.022 + 0.044 * sp) * p.weapon[2]
        hit('Seal of Righteousness', amount, 'holy', 'spell', targets=hits)

    def swing(sim):
        hit('Auto attack', sim.weapon(), 'physical', 'auto')
        seal(sim)
        sim.at(sim.hasted(p.weapon[2]) / haste(), swing)

    sim.at(0.0, swing)

    # ---- the Verdict ---------------------------------------------------------------------------------------------
    def verdict(sim, zeal_spent):
        amount = power * (VERDICT_BASE + per_zeal * zeal_spent)
        if pick(1, 'Heavy Hammer'):
            amount *= HEAVY_MORE
        if pick(2, 'Final Judgement') and execute(EXECUTE):
            amount *= FINAL_MORE
        if pick(2, 'Sentence'):
            st['sentence_until'] = sim.t + SENTENCE_SECONDS     # this Verdict too (the debuff lands first)
        dealt = hit('Verdict', amount, 'holy', 'melee', rune_hit=True)
        if pick(1, 'Storm Verdict') and n > 1:
            stormed = min(n, 4) - 1 if sim.t - st['stormed_at'] <= STORM_STORMED_SECONDS + 1e-9 else 0
            hit('Verdict (Storm)', amount * STORM_STORMED_SHARE, 'holy', 'melee', targets=stormed, rune_hit=True)
            hit('Verdict (Storm)', amount * STORM_SHARE, 'holy', 'melee', targets=n - 1 - stormed, rune_hit=True)
        if pick(1, 'Echoing Verdict'):
            sim.at(ECHO_DELAY, lambda s: hit('Verdict (echo)', amount * ECHO_SHARE, 'holy', 'melee', rune_hit=True))
        if pick(1, 'Exorcist Verdict'):
            sim.cooldowns['Exorcism'] = sim.t
            st['exo_free'] = True
        if pick(1, 'Crusader Verdict'):
            sim.cooldowns['Crusader Strike'] = sim.t
            st['crusader_rider'] = True
        if pick(2, 'Burning Sentence'):
            per = dealt * BURNING_SHARE / BURNING_TICKS
            for i in range(1, BURNING_TICKS + 1):
                sim.at(2.0 * i, lambda s, a=per: s.damage.__setitem__('Burning Sentence',
                                                                      s.damage['Burning Sentence'] + a))
        if pick(2, 'Zealous Momentum') and zeal_spent >= MOMENTUM_AT:
            st['momentum_until'] = sim.t + MOMENTUM_SECONDS
        readied = execute(HAMMER_BELOW)
        if pick(2, "Hammer's Sentence") and zeal_spent >= SENTENCE_ZEAL - 1e-9:
            st['hammer_free_until'] = sim.t + HAMMER_FREE_SECONDS
            readied = True
        if readied:
            sim.cooldowns['Hammer of Wrath'] = sim.t
            if pick(0, "Hammer's Fervor"):
                zeal(1)

    # ---- the kit -------------------------------------------------------------------------------------------------
    def judgement(sim):
        hit('Judgement of Righteousness', D.effect(JOR, 0) + D.coefficient(JOR) * sp + D.coefficient(JOR, 'ap') * ap,
            'holy', 'melee')
        if rune:
            spent = st['zeal'] if st['zeal_until'] > sim.t + 1e-9 else 0
            st['zeal'] = 0
            if spent:
                verdict(sim, spent)

    def crusader(sim):
        hit('Crusader Strike', sim.normalized() * D.effect(CRUSADER_STRIKE, 1) / 100.0, 'physical', 'melee')
        seal(sim)
        if st['crusader_rider']:
            st['crusader_rider'] = False
            hit('Crusader Verdict', power * CRUSADER_VERDICT_POWER, 'holy', 'melee', rune_hit=True)
        k = FERVENT_ZEAL if pick(0, 'Fervent Strikes') else 1
        zeal(k + CRIT_ZEAL * p.melee_crit * sim.melee_land(True))

    def storm(sim):
        targets = min(n, D.row(DIVINE_STORM)[D.F['MaxTargets']] or 4)
        hit('Divine Storm', sim.weapon() * D.effect(DIVINE_STORM, 2) / 100.0, 'physical', 'melee', targets=targets)
        st['stormed_at'] = sim.t
        seal(sim, targets)
        if pick(0, 'Storm of Zeal'):
            zeal(STORM_ZEAL_ALONE if targets == 1 else min(STORM_ZEAL_MOST, targets))
        else:
            zeal(1)

    def exorcism(sim):
        hit('Exorcism', D.effect(EXORCISM, 0) + D.coefficient(EXORCISM) * sp + D.coefficient(EXORCISM, 'ap') * ap,
            'holy', 'spell')
        if pick(1, 'Exorcist Verdict') and st['zeal_until'] > sim.t + 1e-9 and st['zeal']:
            hit('Verdict (Exorcism)', power * (VERDICT_BASE + per_zeal * st['zeal']) * EXORCIST_VERDICT, 'holy',
                'melee', rune_hit=True)
        zeal(EXORCIST_ZEAL if pick(0, 'Exorcist Zeal') else 1)

    def hammer(sim):
        hit('Hammer of Wrath', D.effect(HAMMER, 0) + D.coefficient(HAMMER) * sp + D.coefficient(HAMMER, 'ap') * ap,
            'holy', 'ranged')
        zeal(FERVOR_ZEAL if pick(0, "Hammer's Fervor") else 1)

    cons_tick = D.effect(CONSECRATION, 0) + D.coefficient(CONSECRATION, 'dot') * sp \
        + D.coefficient(CONSECRATION, 'ap_dot') * ap

    def consecration(sim):
        st['consecrated_until'] = sim.t + D.duration(CONSECRATION)
        for i in range(1, int(D.duration(CONSECRATION)) + 1):
            sim.at(float(i), lambda s: hit('Consecration', cons_tick, 'holy', 'dot', targets=n))

    def wrath(sim):
        st['wrath_until'] = sim.t + WRATH_SECONDS

    def rotation(sim):
        if sim.ready('Avenging Wrath'):
            return lambda: sim.use('Avenging Wrath', wrath, cooldown=D.cooldown(WRATH), gcd=0)
        if sim.ready('Judgement'):
            return lambda: sim.use('Judgement', judgement, cooldown=SWIFT_COOLDOWN if pick(0, 'Swift Judgement')
                                    else D.cooldown(JUDGEMENT))
        if (execute(HAMMER_BELOW) or st['hammer_free_until'] > sim.t + 1e-9) and sim.ready('Hammer of Wrath'):
            return lambda: sim.use('Hammer of Wrath', hammer, cooldown=D.cooldown(HAMMER))
        if sim.ready('Crusader Strike'):
            return lambda: sim.use('Crusader Strike', crusader, cooldown=D.cooldown(CRUSADER_STRIKE))
        if sim.ready('Divine Storm'):
            return lambda: sim.use('Divine Storm', storm, cooldown=D.cooldown(DIVINE_STORM))
        if sim.ready('Consecration'):
            return lambda: sim.use('Consecration', consecration, cooldown=D.cooldown(CONSECRATION))
        if sim.ready('Exorcism'):
            cast = D.cast_time(EXORCISM)
            if st['exo_free']:
                cast, st['exo_free'] = 0.0, False
            elif pick(0, 'Exorcist Zeal'):
                cast *= 1.0 - EXORCIST_CAST
            return lambda: sim.use('Exorcism', exorcism, cast=cast / haste(), cooldown=D.cooldown(EXORCISM))
        return None

    sim.run(rotation)
