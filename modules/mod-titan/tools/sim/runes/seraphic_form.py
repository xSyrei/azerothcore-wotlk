"""Rune of the Seraphic Form (66), a new rune (rune-rework/66_SeraphicForm.md): the user's own concept, a
Priest / Druid hybrid healer rune (the crit healer with a safety net). It replaces Guardian Spirit (Priest) and Tree
of Life (Druid): a permanent seraph transformation. src/runes.cpp: the Seraphic Form's section
(SeraphCrit, SeraphFlare, SeraphTick, GuardianSeraph; constants by the SeraphModifier enum).

Profile 'healer' (2658 healing, 23.27% spell crit, 16% haste at 60; the Healer role's 30% less on core heals,
healing_done 0.7). Seraphic Healing multiplies with the role (0.7 x 1.15 = 0.805: both are healing-done percent
auras, which the core multiplies). "Of your spell power" is RuneHealing: the healing power with the healing-done
multipliers (2658 x 0.805 = 2140 with the form).

The design (the user's five effects, then the loop the doc adds):
- Seraphic Healing: your heals are SERAPHIC more effective.
- Wings of the Light: a critical heal has WINGS_CHANCE to release a burst: up to WINGS_ALLIES other injured allies
  near its target are healed for WINGS_SHARE of the crit's amount.
- Divine Presence: every PRESENCE_EVERY sec, each ally in the party is healed for PRESENCE_PCT of their maximum
  health.
- Guardian's Blessing (Ancestral Awakening, for all your heals): a critical heal also heals the lowest-health ally
  for BLESSING_SHARE of its amount.
- Guardian Seraph: an ally who would die is healed for 50% of their maximum health instead (one save every 5 min
  for the party). Not valued in hps (the model has no deaths): the doc describes it.
- The loop (the doc's): every critical heal gives a Radiance (up to RADIANCE_MOST). Seraphic Flare (Guardian
  Spirit's button) spends them all: its target and the FLARE_ALLIES - 1 injured allies nearest it are each healed
  for FLARE_PER of spell power per Radiance. The Flare can crit (Wings and Blessing follow), its crits give none.
  The Wings' and the Blessing's own heals cannot crit (no chains).

Expected values: every heal is its expected value (engine.py), so a proc is chance x crit chance x the crit's size,
and Radiance accrues in fractions (crit chance per ally a heal lands on).

The group and the effective view: the engine's effective-healing model (engine.py) runs 8,000 incoming a second
(the tank 40%, the other four 15% each) and a heal fills only what its ally misses (12,000 at most); heals naming no
ally go to the most injured. sim.result()['ehps'] is the effective healing.

The class kit (no rune), a Holy Priest / Restoration Druid hybrid (Guardian Spirit is the Hero's healer capstone, so
no Wild Growth or Penance; Tree of Life not worn: its form locks out the Priest's heals): Guardian Spirit on the tank
on cooldown (40% more healing received for 10 sec), Circle of Healing (5 allies) and Prayer of Mending (5 jumps) on
cooldown, Swiftmend on cooldown on the tank (eating their Rejuvenation), Rejuvenation and Renew kept on the tank,
Rejuvenation on two others, Nourish (20% more on an ally with a heal over time) the filler on the most injured.

The options ride on the rune's own parts only (crits, Radiance, the Wings, the Blessing, the Flare). "Below X%
health" reads the effective view's missing health (out of its 12,000) as the heal lands. Guardian's Grace's shield
counts as absorbed whole (the model's incoming always eats it within 6 sec). Ascending Light's next heal is the next
cast of the Hero's (every target of a Circle of Healing critical; its first gives 2 Radiance).

Three choices a slot (2026-12-24): group healing (Wide Wings: 50%; Radiant Presence; Guardian Flare: 25%), single
target (Afterglow: 10% over 3 sec, a quarter Radiance a critical tick; Guardian's Grace: 225%; Blessed Echo: 180%)
and how it plays (Ascension: 60%; Radiant Cascade; Ascending Light: every 7 sec). Searing Halo, Radiant Surge,
Gathering Feathers, Sheltering Wings, Blinding Flare and Lingering Flare are cut. Afterglow's Radiance comes from the
number of its ticks, not its share (each critical tick a quarter), so its 3 sec is what holds it level: at 6 sec it
led raw healing by 9 points.
"""

import os

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 66, 'The Seraphic Form', 'heal', 'healer'
# Three choices a slot (2026-12-24): 1 group healing, 2 single-target healing, 3 how the build plays.
SLOTS = [
    ['Wide Wings', 'Radiant Presence', 'Guardian Flare'],
    ['Afterglow', "Guardian's Grace", 'Blessed Echo'],
    ['Ascension', 'Radiant Cascade', 'Ascending Light'],
]

_e = lambda k, v: float(os.environ.get(k, v))
AS_WRITTEN = os.environ.get('SF_AS_WRITTEN', '0') == '1'       # the user's five effects alone (no loop, no options)
CORE_ONLY = os.environ.get('SF_CORE_ONLY', '0') == '1'          # the core with its loop, no options
# ---- the core -------------------------------------------------------------------------------------------------
SERAPHIC = _e('SF_SERAPHIC', '1.15')
WINGS_CHANCE = _e('SF_WCH', '0.5')
WINGS_SHARE = _e('SF_WINGS', '0.10')
WINGS_ALLIES = int(_e('SF_WALLIES', '3'))
PRESENCE_PCT = _e('SF_PRES', '0.02')
PRESENCE_EVERY = _e('SF_PEVERY', '5')
BLESSING_SHARE = _e('SF_BLESS', '0.30')
RADIANCE_MOST = int(_e('SF_RMOST', '5'))
FLARE_PER = _e('SF_FLARE', '0.30')        # of spell power, per Radiance, on each ally
FLARE_ALLIES = 5
# ---- slot 1: group healing ------------------------------------------------------------------------------------
WIDE_ALLIES = 4                            # Wide Wings: always (100%) and up to 4 allies,
WIDE_SHARE = _e('SF_WIDE', '0.5') / 3.0    # and the card's 50% (stored as a third, as WINGS_SHARE)
RADIANT_EVERY = _e('SF_RPEVERY', '3')      # Radiant Presence: every 3 sec, and each pulse can crit (Radiance)
GUARDIAN_RECEIVED = _e('SF_GUARD', '0.25')  # Guardian Flare: each ally it heals takes 25% more of your healing
# ---- slot 2: single-target healing ----------------------------------------------------------------------------
AFTERGLOW_SHARE = _e('SF_GLOW', '0.1')    # Afterglow: 10% of a crit again over 3 sec;
AFTERGLOW_TICKS = int(_e('SF_GLOW_T', '3'))
AFTERGLOW_RADIANCE = _e('SF_GLOW_R', '0.25')   # its ticks crit, a quarter Radiance each crit (Decision 13)
GRACE_SHARE, GRACE_BELOW, GRACE_SHIELD = _e('SF_GRACE', '0.75'), 0.35, 0.3   # Guardian's Grace: the Blessing 225%
# (stored as a third), and below 35% health a shield of 30% of it
ECHO_SHARE, ECHO_TICKS = _e('SF_ECHO', '1.8'), 6    # Blessed Echo: 180% of the Blessing again over 6 sec
# ---- slot 3: how it plays -------------------------------------------------------------------------------------
ASCENSION_CRIT = _e('SF_ASC', '0.6')       # Ascension: Seraphic Flare's crit chance +60%
CASCADE_BELOW = 0.5                         # Radiant Cascade: a Radiance back for each ally below 50% health
ASCEND_EVERY = _e('SF_ASCEND', '7.0')      # Ascending Light: every 7 sec in combat, the next heal crits (2)

ALLIES = 5
SPEND_AT = RADIANCE_MOST

COH, POM, POM_HEAL = D.rank_at(34861), D.rank_at(33076), 33110
REJUV, RENEW, NOURISH = D.rank_at(774), D.rank_at(139), D.rank_at(50464)
SWIFTMEND = 18562
GUARDIAN_SPIRIT = 47788
NOURISH_HOT_BONUS = 1.2
# Allies' maximum health (Divine Presence, Guardian Seraph): a tank's 12,000, three of 7,000, the Hero's (profile).
MAX_HEALTH = [12000.0, 7000.0, 7000.0, 7000.0, None]


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def simulate(sim, picks):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    if CORE_ONLY:
        names = set()
    has = (lambda n: rune and not AS_WRITTEN and n in names)
    loop = rune and not AS_WRITTEN
    hp = sim.p.healing_power
    seraphic = SERAPHIC if rune else 1.0
    done = sim.p.healing_done * seraphic
    power = hp * done                                            # RuneHealing
    max_health = [m if m else sim.p.max_health for m in MAX_HEALTH]
    st = {'radiance': 0.0, 'gained': 0.0, 'lost': 0.0, 'flares': 0, 'spent': 0.0, 'ascend_at': 0.0}
    hot_until = {}                                               # (spell, ally) -> end
    gen = {}
    guarded = [-1.0] * ALLIES                                    # Guardian Spirit / Guardian Flare: until

    def crit_chance():
        return min(1.0, sim.p.spell_crit)

    def below(a, share):
        sim._bleed()
        return 1.0 - sim.deficit[a] / engine.ALLY_HEALTH < share

    def over_time(source, total, ticks, a, crit=0.0, radiance=0.0):
        """A rune heal over time (total before crits, as healed: no modifiers), a tick a second."""
        for i in range(1, ticks + 1):
            def fn(s):
                s.heal(source, total / ticks, crit=crit, modifiers=False, can_crit=crit > 0, ally=a)
                gain(crit * radiance)
            sim.at(float(i), fn)

    def most_injured(exclude=()):
        sim._bleed()
        order = sorted((a for a in range(ALLIES) if a not in exclude), key=lambda a: -sim.deficit[a])
        return order

    def gain(n):
        if not loop or n <= 0:
            return
        st['gained'] += n
        room = RADIANCE_MOST - st['radiance']
        st['lost'] += max(0.0, n - room)
        st['radiance'] = min(float(RADIANCE_MOST), st['radiance'] + n)

    def received(a):
        return 1.0 + (GUARDIAN_RECEIVED if not rune else GUARDIAN_RECEIVED) * (guarded[a] > sim.t + 1e-9)

    def cast_heal(source, amount, allies, crit=None, can_crit=True, radiance=1.0, procs=True, direct=True,
                  glow=True):
        """A core heal of `amount` (before modifiers and crit) on each of `allies`. The form's 15% and the
        role's 30% less (done); crits' procs as expected values. radiance: Radiance a crit gives. direct: a cast
        of the Hero's (Ascending Light's next heal); glow: its crits bring Afterglow (not the Flare's)."""
        c = crit_chance() if crit is None else crit
        if not can_crit:
            c = 0.0
        ascend = direct and can_crit and has('Ascending Light') and sim.t - st['ascend_at'] >= ASCEND_EVERY - 1e-9
        if ascend:
            st['ascend_at'] = sim.t
            c = 1.0
        for i, a in enumerate(allies):
            base = amount * seraphic * received(a)
            sim.heal(source, base, crit=c, can_crit=can_crit, ally=a)
            if rune and procs and c > 0:
                crit_size = base * sim.p.healing_done * 1.5          # the crit's heal
                r = radiance
                if ascend and i == 0:
                    r = max(r, 2.0)
                proc(a, crit_size, c, r, glow)

    def proc(a, crit_size, c, radiance, glow=True):
        # Wings of the Light
        wide = has('Wide Wings')
        chance = 1.0 if wide else WINGS_CHANCE
        n = WIDE_ALLIES if wide else WINGS_ALLIES
        near = most_injured(exclude=(a,))[:n]
        for b in near:
            sim.heal('Wings of the Light', c * chance * (WIDE_SHARE if wide else WINGS_SHARE) * crit_size,
                     modifiers=False, can_crit=False, ally=b)
        # Guardian's Blessing
        grace = has("Guardian's Grace")
        share = GRACE_SHARE if grace else BLESSING_SHARE
        for b in most_injured()[:1]:
            low = below(b, GRACE_BELOW)
            blessing = c * share * crit_size
            sim.heal("Guardian's Blessing", blessing, modifiers=False, can_crit=False, ally=b)
            if grace and low:
                sim.shield("Guardian's Grace", blessing * GRACE_SHIELD)
            if has('Blessed Echo'):
                over_time('Blessed Echo', blessing * ECHO_SHARE, ECHO_TICKS, b)
        if glow and has('Afterglow'):
            over_time('Afterglow', c * AFTERGLOW_SHARE * crit_size, AFTERGLOW_TICKS, a, crit=crit_chance(),
                      radiance=AFTERGLOW_RADIANCE)
        # Radiance
        gain(c * radiance)

    # ---- heals over time ------------------------------------------------------------------------------------------
    def hot(key, source, tick, ticks, every, a, share=1.0):
        gen[key] = gen.get(key, 0) + 1
        g = gen[key]
        for i in range(1, ticks + 1):
            def fn(s, g=g):
                if gen[key] != g:
                    return
                cast_heal(source, tick * share, [a], can_crit=False, direct=False)
            sim.at(every * i, fn)

    def rejuvenation(a, source='Rejuvenation', ticks=5):
        hot_until[('Rejuvenation', a)] = sim.t + 3.0 * ticks
        tick = D.effect(REJUV, 0) + coef(REJUV, 'dot') * hp
        hot(('Rejuvenation', a), source, tick, ticks, 3.0, a)

    def renew(a, source='Renew'):
        tick = D.effect(RENEW, 0) + coef(RENEW, 'dot') * hp
        hot_until[('Renew', a)] = sim.t + D.duration(RENEW)
        hot(('Renew', a), source, tick, 5, 3.0, a)

    def has_hot(a):
        return any(hot_until.get((n, a), -1) > sim.t + 1e-9 for n in ('Rejuvenation', 'Renew'))

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def circle(s):
        cast_heal('Circle of Healing', D.effect(COH, 0) + coef(COH) * hp, most_injured()[:5])

    def mending(s):
        amount = D.effect(POM, 0) + coef(POM_HEAL) * hp
        for i in range(5):
            def jump(s2):
                a = most_injured()[0]
                cast_heal('Prayer of Mending', amount, [a])
            s.at(1.0 * i, jump)

    def swiftmend(a):
        def fn(s):
            if hot_until.get(('Rejuvenation', a), -1) <= s.t + 1e-9:
                return
            tick = D.effect(REJUV, 0) + coef(REJUV, 'dot') * hp
            cast_heal('Swiftmend', tick * 4, [a])
            hot_until[('Rejuvenation', a)] = -1.0
            gen[('Rejuvenation', a)] = gen.get(('Rejuvenation', a), 0) + 1
        return fn

    def nourish(a):
        def fn(s):
            bonus = NOURISH_HOT_BONUS if has_hot(a) else 1.0
            cast_heal('Nourish', (D.effect(NOURISH, 0) + coef(NOURISH) * hp) * bonus, [a])
        return fn

    def flare_heal(target, n, source='Seraphic Flare'):
        each = FLARE_PER * n * power / done
        allies = [target] + [a for a in most_injured(exclude=(target,))][:FLARE_ALLIES - 1]
        crit = min(1.0, crit_chance() + ASCENSION_CRIT) if has('Ascension') else None
        back = sum(1 for a in allies if below(a, CASCADE_BELOW)) if has('Radiant Cascade') else 0
        cast_heal(source, each, allies, radiance=0.0, crit=crit, direct=False, glow=False)
        gain(back)
        st['flares'] += 1
        st['spent'] += n
        if has('Guardian Flare'):
            for a in allies:
                guarded[a] = sim.t + 10.0

    def flare(target):
        def fn(s):
            n = st['radiance']
            st['radiance'] = 0.0
            if n > 0:
                flare_heal(target, n)
        return fn

    def guardian_spirit(s):
        guarded[0] = s.t + D.duration(GUARDIAN_SPIRIT)

    # ---- Divine Presence ------------------------------------------------------------------------------------------
    if rune:
        every = RADIANT_EVERY if has('Radiant Presence') else PRESENCE_EVERY

        def presence(s):
            for a in range(ALLIES):
                amount = PRESENCE_PCT * max_health[a]
                if has('Radiant Presence'):
                    c = crit_chance()
                    s.heal('Divine Presence', amount, crit=c, modifiers=False, ally=a)
                    gain(c * 0.5)          # a pulse crit gives half a Radiance
                else:
                    s.heal('Divine Presence', amount, modifiers=False, can_crit=False, ally=a)
        sim.every(every, presence)

    # ---- the rotation ---------------------------------------------------------------------------------------------
    def rotation(sim):
        if not rune and sim.ready('Guardian Spirit'):
            return lambda: sim.use('Guardian Spirit', guardian_spirit, cooldown=D.cooldown(GUARDIAN_SPIRIT))
        if loop and st['radiance'] >= SPEND_AT - 1e-6:
            return lambda: sim.use('Seraphic Flare', flare(most_injured()[0] if not has('Guardian Flare') else 0))
        if sim.ready('Circle of Healing'):
            return lambda: sim.use('Circle of Healing', circle, cooldown=D.cooldown(COH))
        if sim.ready('Prayer of Mending'):
            return lambda: sim.use('Prayer of Mending', mending, cooldown=D.cooldown(POM))
        if sim.ready('Swiftmend') and hot_until.get(('Rejuvenation', 0), -1) > sim.t + 1e-9:
            return lambda: sim.use('Swiftmend', swiftmend(0), cooldown=D.cooldown(SWIFTMEND))
        for name, a in (('Rejuvenation', 0), ('Renew', 0), ('Rejuvenation', 1), ('Rejuvenation', 2)):
            if hot_until.get((name, a), -1) <= sim.t + 1e-9:
                fn = (lambda s, a=a: rejuvenation(a)) if name == 'Rejuvenation' else (lambda s, a=a: renew(a))
                return lambda fn=fn, name=name: sim.use(name, fn)
        a = most_injured()[0]
        return lambda: sim.use('Nourish', nourish(a), cast=D.cast_time(NOURISH))

    sim.run(rotation)
    sim.state['radiance'] = {k: v for k, v in st.items()}
    sim.state['ehps'] = sum(sim.effective.values()) / sim.duration
