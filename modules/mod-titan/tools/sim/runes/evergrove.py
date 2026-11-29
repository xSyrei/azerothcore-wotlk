"""Rune of the Evergrove (53), healer, after the rework (.agents/plans/rune-rework/53_Evergrove.md). Code:
src/runes.cpp GroveLasts, GroveRenewOwn, GrowExtra, GroveShelter, GrowStack, GroveRenewAll, GroveRejuvenation,
GroveHeal, GroveHealing, GroveTick (Heartwood, Wild Bloom: titan_runes_unit's heal hook), GroveSwiftmend; constants
after the GroveModifier enum. Every rune share is stored as a third (RUNE_THIRD: rune power triples it to the
tooltip's number): the extra Rejuvenations heal EXTRA_SHARE of the Hero's own; the 90% seeking threshold is the
core's (the model's allies are always injured: no change); Heartwood, Nourishing Grove, Evergreen, Lifebound,
Quickening Grove, Grove Shelter and Wild Bloom are new or changed. Heals name their ally for the effective-healing cap
(engine.py, TITAN_SIM_EFFECTIVE=1).

Before the rework (the model it grew from; its approximations hold where the above does not change them):

Rune of the Evergrove (53), healer: src/runes.cpp GroveStacks, GrowExtra, GrowStack, GrowFull, GroveRejuvenation,
GroveHeal, GroveHealing, GroveOvergrowth (runes.cpp:6440-6600), called from spell_titan_rune_extended_hit
(runes.cpp:13462-13473, 13567-13569, 13617); constants at runes.cpp:1288-1318. Rune power triples the extra
Rejuvenations (rune_power.h HEALING: 93441-93443) and Overgrowth (93445), Grove Shelter's shield (SHIELDS: 93444).

The Hero heals a 5-ally group. Rejuvenation stacks: cast on their own Rejuvenation it grows a Second, then a Third
(each ticking as much as their Rejuvenation's tick, 15 sec); on a full stack it renews them all. The rotation keeps a
full stack on all five (a Rejuvenation on the ally that lacks one, else on the ally whose stack runs out first, once
it has 3 sec or less), Wild Growth on cooldown (it grows 2 allies), Swiftmend on cooldown on a full stack (it eats
their own Rejuvenation: the stack is grown again), Tranquility once, Nourish the rest. Without the rune the same, one
Rejuvenation on each.

The extra Rejuvenations' tick is the Hero's own Rejuvenation's aura amount (its healing power in it, the healing-done
multiplier not: AzerothCore applies that on each tick, SpellAuraEffects.cpp:6636, also on the rune's own heals over
time whatever their attributes): so each extra one heals 3x the Hero's own Rejuvenation.

Approximations:
- Every ally is injured (never at full health: Gentle Seeking changes nothing) and no heal overheals.
- Refreshing a heal over time restarts it (its remaining ticks lost), as Lasting (runes.cpp:4196) does for the extra
  ones; the Hero's own Rejuvenation is restarted the same way (the core keeps its tick timer: a small undercount).
- Thorned Grove: Thorns is on all five before the pull (30 min). Swift Grove: Nature's Swiftness (3 min) on the first
  stack built. Innervating Grove: Innervate (3 min, a global cooldown) on an ally with only their own Rejuvenation.
- Lifebound: Lifebloom kept on one ally (it blooms after 7 sec; a global cooldown each), the ally whose stack runs out
  first, is a weaker Rejuvenation (LIFEBLOOM_ROLLING): never cast, the option does nothing.
- Regrowth's Root: Regrowth as the filler, on the ally whose stack runs out first (on a full stack its growth renews
  them all), heals less than Nourish (ROOT_FILLER), so it is never cast: the option does nothing.
- Rooted Touch: Healing Touch renews only the extra ones, not their own; a Rejuvenation renews both in a global
  cooldown against Healing Touch's 3 sec cast, so it is never cast: it does nothing in the model.
- Grove Shelter: only when a stack becomes full by a growth; Swiftmend's eaten Rejuvenation comes back with the extra
  ones still there (full at once, no growth), so it is mostly the opening's five.
- Nourish: 20% more on a target with the Hero's heal over time (always here).
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 53, 'Evergrove', 'heal', 'healer'
SLOTS = [
    ['Deep Roots', 'Fourfold Grove', 'Heartwood', 'Nourishing Grove', 'Thorned Grove'],
    ['Wild Seeding', 'Evergreen', 'Lifebound', 'Tranquil Grove', 'Quickening Grove'],
    ['Verdant Swiftmend', 'Overgrowth', 'Grove Shelter', 'Wild Bloom', 'Innervating Grove'],
]
import os
THIRD = 1.0 / 3.0
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp:1301-1318
GROVE_STACK, GROVE_SWIFTMEND, GROVE_ECHO_S, GROVE_WILD_GROWTHS = 3, 0.2, 15.0, 2
DEEP_ROOTS, NOURISHING_GROVE, THORNED_GROVE = 1.2, 0.08, 1.25
VERDANT_SWIFTMEND, OVERGROWTH_SHARE, GROVE_SHELTER = 0.4, 0.3, 0.4
TRANQUIL_GROVE_S, WILD_SEEDING_GROWTHS, OVERGROWTH_ALLIES = 8.0, 4, 3
# The rework: the tooltip's shares, stored as thirds where rune power triples them.
EXTRA_SHARE = _e('EG_EXTRA', '1.5') * THIRD        # each extra Rejuvenation: this much of the Hero's own, after x3
OVERGROWTH_SHARE = _e('EG_OVER', '0.5') * THIRD      # of Swiftmend's heal, to up to OVERGROWTH_ALLIES
OVERGROWTH_ALLIES = 4
GROVE_SHELTER = _e('EG_SHELTER', '0.6') * THIRD      # of spell power, an ally whose full stack is grown or renewed
GROVE_SHELTER_EVERY = 12.0
HEARTWOOD = _e('EG_HEART', '0.25')                   # their own Rejuvenation: this much more an extra one
EVERGREEN_S = 18.0                                   # Evergreen: own and extra Rejuvenations last this long
QUICKENING_S = _e('EG_QUICK', '3')                   # Swiftmend's cooldown: this much less an extra Rejuvenation
WILD_BLOOM = _e('EG_BLOOM', '0.15')                  # Wild Growth: this much more a Rejuvenation on its ally

ALLIES = 5
REFRESH_WITHIN = 3.0
NOURISH_HOT_BONUS = 1.2
# Regrowth's Root: Regrowth as the filler (renewing the stack that runs out first) heals less than Nourish with the
# Rejuvenations doing the growing (9946 against 10008 hps on average without it): never cast, so False.
ROOT_FILLER = False      # (the rework: Regrowth's Root is gone)
# Lifebound: a Lifebloom kept rolling (a global cooldown each, its bloom growing a stack) is a weaker Rejuvenation
# (10660 against 10891 hps on average for Gentle Seeking, which does nothing): False, never cast.
LIFEBLOOM_ROLLING = os.environ.get('EG_LIFEBLOOM', '1') == '1'   # the rework: its bloom renews the stack

REJUVENATION, WILD_GROWTH, SWIFTMEND = D.rank_at(774), D.rank_at(48438), 18562
NOURISH, REGROWTH, LIFEBLOOM, LIFEBLOOM_BLOOM = D.rank_at(50464), D.rank_at(8936), D.rank_at(33763), 33778
TRANQUILITY, TRANQUILITY_HEAL = D.rank_at(740), D.rank_at(44203)
REJUV_TICKS = int(D.duration(REJUVENATION) / 3)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    hp = sim.p.healing_power
    most = GROVE_STACK + 1 if pick(0, 'Fourfold Grove') else GROVE_STACK
    rejuv_tick = D.effect(REJUVENATION, 0) + coef(REJUVENATION, 'dot') * hp      # the aura's amount, no multiplier
    rejuv_s = EVERGREEN_S if pick(1, 'Evergreen') else D.duration(REJUVENATION)
    extra_s = EVERGREEN_S if pick(1, 'Evergreen') else GROVE_ECHO_S
    st = sim.state
    # own[a]: their own Rejuvenation's end; extra[a][i]: the (i+2)th's end; gen: restarts cancel pending ticks.
    st.update(own=[-1.0] * ALLIES, extra=[[-1.0] * (most - 1) for _ in range(ALLIES)], gen={}, swift=False,
              tranquil_at=[-99.0] * ALLIES, lifebloom_until=-1.0, innervated=False, swift_used=False,
              shelter_at=[-99.0] * ALLIES)

    def bump(key):
        st['gen'][key] = st['gen'].get(key, 0) + 1
        return st['gen'][key]

    def hot(key, source, tick, ticks, every, rune_spell=False, ally=None):
        """tick: a number, or a callable (sim) -> number read at each tick."""
        gen = bump(key)
        for i in range(1, ticks + 1):
            sim.at(every * i, lambda s, g=gen: st['gen'][key] == g and s.heal(
                source, tick(s) if callable(tick) else tick, rune=rune_spell, can_crit=False, ally=ally))

    def has_own(a):
        return sim.t < st['own'][a] - 1e-9

    def extras(a):
        return sum(1 for e in st['extra'][a] if sim.t < e - 1e-9)

    def stacks(a):
        return 1 + extras(a) if has_own(a) else 0

    def own_rejuv(a):
        st['own'][a] = sim.t + rejuv_s
        tick = rejuv_tick
        if pick(0, 'Heartwood'):
            tick = lambda s: rejuv_tick * (1.0 + HEARTWOOD * extras(a))
        hot(('own', a), 'Rejuvenation', tick, int(rejuv_s / 3), 3.0, ally=a)

    def shelter(a):
        """Grove Shelter (the rework): a stack grown full or renewed in full, once every 12 sec an ally."""
        if pick(2, 'Grove Shelter') and sim.t - st['shelter_at'][a] >= GROVE_SHELTER_EVERY - 1e-9:
            st['shelter_at'][a] = sim.t
            sim.shield('Grove Shelter', hp * sim.p.healing_done * GROVE_SHELTER, rune=True)    # RuneHealing

    def grow_extra(a, i):
        """GrowExtra (runes.cpp:6509): the share is EXTRA_SHARE of their own tick now."""
        if not has_own(a):
            return
        tick = rejuv_tick * EXTRA_SHARE
        if pick(0, 'Deep Roots'):
            tick *= DEEP_ROOTS
        if pick(0, 'Thorned Grove'):
            tick *= THORNED_GROVE
        st['extra'][a][i] = sim.t + extra_s
        hot(('extra', a, i), ['Second', 'Third', 'Fourth'][i] + ' Rejuvenation', tick, int(extra_s / 3), 3.0,
            True, ally=a)

    def grow_stack(a):
        """GrowStack (runes.cpp:6526)."""
        n = stacks(a)
        if not n:
            own_rejuv(a)                              # their known rank, triggered (free)
            return
        if n >= most:
            for i in range(most - 1):
                grow_extra(a, i)
            shelter(a)
            return
        for i in range(most - 1):
            if sim.t >= st['extra'][a][i] - 1e-9:
                grow_extra(a, i)
                break
        if n + 1 >= most:
            shelter(a)

    def grow_full(a):
        for _ in range(GROVE_STACK + 1):
            if stacks(a) >= most:
                break
            grow_stack(a)

    def seek(target):
        for a in sorted(range(ALLIES), key=stacks):
            if a != target and stacks(a) < most:
                return a
        return None

    def soonest(a):
        """When the first part of the ally's stack runs out."""
        return min([st['own'][a]] + st['extra'][a][:most - 1]) if rune else st['own'][a]

    def rejuvenation_target():
        """The ally to cast on now, or None (all full and none running out within REFRESH_WITHIN)."""
        if rune:
            growing = [a for a in range(ALLIES) if 0 < stacks(a) < most]
            if growing:
                return max(growing, key=stacks)
        bare = [a for a in range(ALLIES) if not has_own(a)]
        if bare:
            return bare[0]
        a = min(range(ALLIES), key=soonest)
        return a if soonest(a) - sim.t <= REFRESH_WITHIN else None

    def rejuvenation(a):
        def land(sim):
            before = stacks(a)
            own_rejuv(a)                              # the cast itself
            if not rune:
                return
            grows = a
            if before >= most:                        # GroveRejuvenation (runes.cpp:6572)
                seeker = seek(a)
                if seeker is not None:
                    grow_stack(a)
                    grows = seeker
            if grows != a or before:
                grow_stack(grows)
        return land

    def wild_growth(sim):
        tick = D.effect(WILD_GROWTH, 0) + coef(WILD_GROWTH, 'dot') * hp
        for a in range(ALLIES):
            t = tick
            if pick(2, 'Wild Bloom'):
                t = (lambda s, a=a: tick * (1.0 + WILD_BLOOM * stacks(a)))
            hot(('wg', a), 'Wild Growth', t, int(D.duration(WILD_GROWTH)), 1.0, ally=a)
        if rune:
            grown = 0
            limit = WILD_SEEDING_GROWTHS if pick(1, 'Wild Seeding') else GROVE_WILD_GROWTHS
            for a in sorted(range(ALLIES), key=lambda x: (stacks(x) >= most, soonest(x))):
                if grown < limit and stacks(a) > 0:
                    grown += 1
                    grow_stack(a)

    def swiftmend_target():
        full = [a for a in range(ALLIES) if has_own(a) and (not rune or stacks(a) >= most)]
        return max(full, key=extras) if full else None

    def swiftmend(a):
        def land(sim):
            if not has_own(a):
                return
            heal = rejuv_tick * sim.p.healing_done * 4          # SpellEffects.cpp:1608-1627
            n_extras = extras(a)
            if rune:
                heal *= 1.0 + n_extras * (VERDANT_SWIFTMEND if pick(2, 'Verdant Swiftmend') else GROVE_SWIFTMEND)
            sim.heal('Swiftmend', heal, modifiers=False, ally=a)
            if not (pick(1, 'Quickening Grove') and n_extras + 1 >= most):
                st['own'][a] = -1.0                   # eaten (no Glyph of Swiftmend)
                bump(('own', a))
            if pick(2, 'Overgrowth') and n_extras + 1 >= most:
                sim.heal('Overgrowth', heal * OVERGROWTH_SHARE, targets=OVERGROWTH_ALLIES, rune=True,
                         modifiers=False, ally=[x for x in range(ALLIES) if x != a])
        return land

    def nourish(a):
        def land(sim):
            heal = (D.effect(NOURISH, 0) + coef(NOURISH) * hp) * NOURISH_HOT_BONUS
            if pick(0, 'Nourishing Grove'):
                heal *= 1.0 + stacks(a) * NOURISHING_GROVE
            sim.heal('Nourish', heal, ally=a)
            if pick(0, 'Nourishing Grove') and stacks(a) >= most:     # the rework: it renews a full stack
                own_rejuv(a)
                grow_stack(a)
        return land

    def lifebloom(a):
        def land(sim):
            st['lifebloom_until'] = sim.t + D.duration(LIFEBLOOM)
            hot(('lifebloom', a), 'Lifebloom', D.effect(LIFEBLOOM, 0) + coef(LIFEBLOOM, 'dot') * hp,
                int(D.duration(LIFEBLOOM)), 1.0, ally=a)

            def bloom(s):
                s.heal('Lifebloom (bloom)', D.effect(LIFEBLOOM, 1) + coef(LIFEBLOOM_BLOOM) * hp, ally=a)
                if stacks(a) >= most:                 # the rework: a full stack renewed, their own too
                    own_rejuv(a)
                grow_stack(a)
            sim.at(D.duration(LIFEBLOOM), bloom)
        return land

    def tranquility_tick(sim):
        sim.heal('Tranquility', D.effect(TRANQUILITY_HEAL, 0) + coef(TRANQUILITY_HEAL) * hp, targets=ALLIES,
                 ally=list(range(ALLIES)))
        if pick(1, 'Tranquil Grove'):
            for a in range(ALLIES):
                if stacks(a) > 0 and sim.t - st['tranquil_at'][a] >= TRANQUIL_GROVE_S - 1e-9:
                    st['tranquil_at'][a] = sim.t
                    grow_stack(a)

    def innervate(a):
        def land(sim):
            st['innervated'] = True
            if stacks(a) > 0:
                grow_full(a)
        return land

    def rotation(sim):
        if pick(2, 'Innervating Grove') and not st['innervated']:
            singles = [a for a in range(ALLIES) if stacks(a) == 1]
            if singles:
                return lambda: sim.use('Innervate', innervate(singles[0]))
        if sim.ready('Swiftmend'):
            a = swiftmend_target()
            if a is not None:
                return lambda: sim.use('Swiftmend', swiftmend(a), cooldown=D.cooldown(SWIFTMEND))
        if sim.ready('Wild Growth'):
            return lambda: sim.use('Wild Growth', wild_growth, cooldown=D.cooldown(WILD_GROWTH))
        if LIFEBLOOM_ROLLING and pick(1, 'Lifebound') and sim.t >= st['lifebloom_until'] - 1e-9:
            target = min(range(ALLIES), key=soonest)
            if stacks(target) >= most:
                return lambda: sim.use('Lifebloom', lifebloom(target))
        a = rejuvenation_target()
        if a is not None:
            if pick(0, 'Nourishing Grove') and stacks(a) >= most:
                return lambda: sim.use('Nourish', nourish(a), cast=D.cast_time(NOURISH))
            return lambda: sim.use('Rejuvenation', rejuvenation(a))
        if sim.t >= 20.0 and sim.ready('Tranquility'):
            sim.start_cooldown('Tranquility', D.cooldown(TRANQUILITY))
            return lambda: sim.channel('Tranquility', D.duration(TRANQUILITY), 4, tranquility_tick)
        target = min(range(ALLIES), key=lambda x: stacks(x))
        return lambda: sim.use('Nourish', nourish(target), cast=D.cast_time(NOURISH))

    sim.run(rotation)
