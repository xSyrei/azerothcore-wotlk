"""Rune of the Exorcist (76), damage (rune-rework/76_Exorcist.md): the Paladin's ranged AoE rune. src/runes.cpp: the
Exorcist's section (Hallow, AddSanctity, Detonate, ExorcistHit, ExorcistCast, ExorcistTick; constants at "The
Exorcist's tuning"; spell_titan_rune_exorcist).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60); the docs' bands are read on
TITAN_SIM_PROFILE=equal (the same spell power, crit and haste; 1534 attack power, which Exorcism, Judgement and
Hammer of Wrath also scale on).

The design:
- Exorcism has no cooldown and hallows the ground about its target (8 yards, 12 sec, renewed by each Exorcism into
  it; one ground: an Exorcism outside it moves it there, its Sanctity kept). Each Exorcism into the ground adds a
  Sanctity (SANCTITY_MOST).
- Judgement on an enemy in the ground, or Holy Wrath anywhere, detonates it: every enemy in it takes DETONATE_PER of
  spell power as Holy damage for each Sanctity (a rune strike), the Judgement's target JUDGED_MAIN more; Holy Wrath
  counts each Sanctity HOLY_WRATH_PER times. The Sanctity is spent. The Hero's Judgements reach 30 yards.
- While the Hero holds BURN_SANCTITY Sanctity or more the ground burns (BURN_POWER of spell power a second to each
  enemy in it). Holy Shock and Hammer of Wrath are the kit's own: they add no Sanctity.

The kit (no rune; the same Hero at range): Judgement with Seal of Righteousness (Judgement of Righteousness 20187:
1 + 32% of spell power + 20% of attack power, 10 sec), Exorcism (10314: 596 + 15% of spell power + 15% of attack
power, 1.5 sec cast, 15 sec), Holy Shock (talent; 25902 at 60: 585 + 42.86%, 6 sec), Hammer of Wrath (24239:
599 + 15% + 15%, 6 sec, under 20% health). Holy Wrath strikes only Undead and Demons (Spell.dbc's creature types):
not cast without the rune. Consecration (20924: 56 + 4% + 4% a second, 8 sec) needs the Hero in the pack: not cast
at range without the rune.

Approximations:
- Expected values; Exorcism lands as cast (no travel).
- Pack: 5 enemies within 8 yards of each other, all in the ground; the Hero's target is enemy 0.
- The enemy's health falls evenly: Hammer of Wrath in the last 20% of the fight.
- Rune power: the detonation, the ground's burn, Purging Flames and the echo are rune strikes (x2, crit, always
  land); the Hero's own spells x1.3 (engine); Searing Exorcism's share is of the hit as it landed, off rune power's
  list.
- Crowded Hallow: the pack's 5 all stand in the ground; a lone enemy never crowds it.
"""

import data as D
from engine import Sim  # noqa: F401

RUNE, NAME, ROLE, PROFILE = 76, 'The Exorcist', 'damage', 'healer'
SLOTS = [
    ['Deep Sanctity', 'Searing Exorcism', 'Divine Fervor', 'Crowded Hallow', 'Sacred Soil'],
    ["Exorcist's Wrath", 'Lingering Sanctity', 'Hastened Judgement', 'Wrath Unleashed', 'Judged'],
    ['Purging Flames', 'Sanctified Wrath', 'Censure', 'Hallowed Echo', 'Zealous Exorcism'],
]

# ---- the core -------------------------------------------------------------------------------------------------
SANCTITY_MOST = 5
GROUND_SEC = 12.0
DETONATE_PER = 0.30            # of spell power per Sanctity, each enemy in the ground
JUDGED_MAIN = 1.5              # the Judgement's own target takes 50% more
HOLY_WRATH_PER = 1.5           # Holy Wrath's detonation counts each Sanctity 1.5 times
BURN_POWER = 0.05              # the ground's burn: of spell power a second, each enemy
BURN_SANCTITY = 3              # the ground burns while the Hero holds this many
# ---- slot 1: Hallowing ----------------------------------------------------------------------------------------
DEEP_MOST = 8
SEARING_SHARE = 0.50           # Exorcism's share on every other enemy in the ground
FERVOR_CRIT = 3                # a critical Exorcism adds 3
CROWDED_ENEMIES, CROWDED_SANCTITY = 3, 2   # Crowded Hallow: an Exorcism 2 while 3 enemies stand in the ground
SACRED_MORE, SACRED_EVERY = 1.5, 3.0        # Sacred Soil: the burn at any Sanctity, 50% more, a Sanctity every 3 sec
# ---- slot 2: Detonation ---------------------------------------------------------------------------------------
WRATH_MORE = 1.30
LINGERING_KEPT = 3
SWIFT_CUT = 4.0
UNLEASHED_CD, UNLEASHED_PER = 15.0, 2.0
JUDGED_MORE = 2.5              # Judged: the Judgement's target 150% more (in place of the core's 50%)
# ---- slot 3: Aftermath ----------------------------------------------------------------------------------------
PURGING_SHARE, PURGING_SEC = 0.30, 6.0
SANCT_WRATH_PER, SANCT_WRATH_MOST, SANCT_WRATH_SEC = 0.03, 0.15, 10.0
CENSURE_MORE, CENSURE_SEC = 1.15, 8.0
ECHO_SHARE, ECHO_DELAY = 0.30, 2.0
ZEALOUS_CASTS, ZEALOUS_SANCTITY = 2, 2      # the next 2 Exorcisms after a detonation add 2 each

EXORCISM, JUDGEMENT, HOLY_WRATH = D.rank_at(879), 20271, D.rank_at(2812)
HOLY_SHOCK_DAMAGE, HAMMER = D.rank_at(25912), D.rank_at(24275)
JOR = 20187
SHOCK_CD = 6.0


def simulate(sim, picks):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp, ap = sim.p.spell_power, sim.p.attack_power
    n = sim.target.count
    crit = sim.p.spell_crit
    st = {'opener': True, 'sanctity': 0.0, 'ground': -1.0, 'soil_next': 0.0, 'wrath': 0.0, 'wrath_until': -1.0,
          'censure': -1.0, 'zealous': 0}
    most = DEEP_MOST if has('Deep Sanctity') else SANCTITY_MOST

    def holy_more():
        more = 1.0
        if st['wrath_until'] > sim.t + 1e-9:
            more *= 1.0 + st['wrath']
        if st['censure'] > sim.t + 1e-9:
            more *= CENSURE_MORE
        return more

    def spell(source, amount, targets=1):
        return sim.hit(source, amount * holy_more(), 'holy', 'spell', targets=targets)

    def strike(source, amount, targets=1):
        if amount > 0 and targets:
            sim.hit(source, amount * holy_more(), 'holy', 'spell', targets=targets, rune=True, landed=1.0)

    def share(source, dealt, targets):
        # a share of the Hero's own hit as it landed (its bonuses and crit in it): off rune power, no second crit
        if dealt > 0 and targets:
            sim.damage[source] += dealt * targets

    def ground_up():
        return rune and st['ground'] > sim.t + 1e-9

    def add(count):
        if ground_up():
            st['sanctity'] = min(most, st['sanctity'] + count)

    # ---- the detonation -----------------------------------------------------------------------------------------
    def detonate(per, judged):
        if not ground_up() or st['sanctity'] <= 0:
            return
        s = st['sanctity']
        each = sp * DETONATE_PER * s * per * (WRATH_MORE if has("Exorcist's Wrath") else 1.0)
        main = each * ((JUDGED_MORE if has('Judged') else JUDGED_MAIN) if judged else 1.0)
        strike('Detonation', main)
        strike('Detonation', each, n - 1)
        if has('Purging Flames'):
            total = (main + each * (n - 1)) * PURGING_SHARE
            for i in range(1, int(PURGING_SEC) + 1):
                sim.at(float(i), lambda s2, a=total / PURGING_SEC: strike('Purging Flames', a))
        if has('Hallowed Echo'):
            sim.at(ECHO_DELAY, lambda s2, m=main, e=each: (strike('Hallowed Echo', m * ECHO_SHARE),
                                                           strike('Hallowed Echo', e * ECHO_SHARE, n - 1)))
        if has('Sanctified Wrath'):
            st['wrath'] = min(SANCT_WRATH_MOST, SANCT_WRATH_PER * s)
            st['wrath_until'] = sim.t + SANCT_WRATH_SEC
        if has('Censure'):
            st['censure'] = sim.t + CENSURE_SEC
        if has('Hastened Judgement'):
            sim.reduce_cooldown('Judgement', SWIFT_CUT)
        if has('Zealous Exorcism'):
            st['zealous'] = ZEALOUS_CASTS
        st['sanctity'] = min(s, LINGERING_KEPT) if has('Lingering Sanctity') else 0.0

    # ---- the ground's burn (3 Sanctity or more; Sacred Soil at any) ---------------------------------------------
    def burn_tick(s):
        sacred = has('Sacred Soil')
        if ground_up() and (sacred or st['sanctity'] >= BURN_SANCTITY - 1e-6):
            strike('Hallowed Burn', sp * BURN_POWER * (SACRED_MORE if sacred else 1.0), n)
        if ground_up() and sacred:
            st['soil_next'] += 1.0
            if st['soil_next'] + 1e-9 >= SACRED_EVERY:
                st['soil_next'] = 0.0
                add(1)
        s.at(1.0, burn_tick)

    if rune:
        sim.at(1.0, burn_tick)

    # ---- the Hero's spells --------------------------------------------------------------------------------------
    def exorcism(s):
        dealt = spell('Exorcism', D.effect(EXORCISM, 0) + 0.15 * sp + 0.15 * ap)
        if not rune:
            return
        st['ground'] = s.t + GROUND_SEC
        count = 1.0
        if has('Crowded Hallow') and n >= CROWDED_ENEMIES:
            count = CROWDED_SANCTITY
        if st['zealous'] > 0:
            st['zealous'] -= 1
            count = max(count, ZEALOUS_SANCTITY)
        if st['opener']:                                # the caster's opener: the first Exorcism hallows full
            st['opener'] = False
            count = most
        add(count + ((FERVOR_CRIT - 1) * crit if has('Divine Fervor') else 0.0))
        if has('Searing Exorcism'):
            share('Searing Exorcism', dealt * SEARING_SHARE, n - 1)

    def judgement(s):
        spell('Judgement', 1 + 0.32 * sp + 0.2 * ap)
        detonate(1.0, True)

    def holy_wrath(s):
        detonate(UNLEASHED_PER if has('Wrath Unleashed') else HOLY_WRATH_PER, False)

    def holy_shock(s):
        spell('Holy Shock', D.effect(HOLY_SHOCK_DAMAGE, 0) + 0.4286 * sp)

    def hammer(s):
        spell('Hammer of Wrath', D.effect(HAMMER, 0) + 0.15 * sp + 0.15 * ap)

    wrath_cd = D.cooldown(HOLY_WRATH) - (UNLEASHED_CD if has('Wrath Unleashed') else 0.0)
    detonate_at = min(most - 1, 4)

    def rotation(sim):
        execute = sim.t >= sim.duration * 0.8
        if rune:
            full = st['sanctity'] >= detonate_at - 1e-6
            ending = ground_up() and st['ground'] - sim.t < 1.5 and st['sanctity'] >= 1
            if sim.ready('Judgement') and (full or ending):
                return lambda: sim.use('Judgement', judgement, cooldown=D.cooldown(JUDGEMENT))
            if sim.ready('Holy Wrath') and (full or ending):
                return lambda: sim.use('Holy Wrath', holy_wrath, cooldown=wrath_cd)
        elif sim.ready('Judgement'):
            return lambda: sim.use('Judgement', judgement, cooldown=D.cooldown(JUDGEMENT))
        if execute and sim.ready('Hammer of Wrath'):
            return lambda: sim.use('Hammer of Wrath', hammer, cooldown=D.cooldown(HAMMER))
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=SHOCK_CD)
        if rune or sim.ready('Exorcism'):
            return lambda: sim.use('Exorcism', exorcism, cast=D.cast_time(EXORCISM),
                                   cooldown=0.0 if rune else D.cooldown(EXORCISM))
        return None

    sim.run(rotation)
