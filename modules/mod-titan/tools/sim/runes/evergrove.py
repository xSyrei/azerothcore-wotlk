"""Rune of the Evergrove (53), healer: src/runes.cpp GroveStacks, GrowExtra, GrowStack, GrowFull, GroveRejuvenation,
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
  first, is a weaker Rejuvenation (LIFEBLOOM_ROLLING): never cast, the option does nothing. Regrowth's Root: Regrowth as the filler, on the ally whose stack runs out first (on a full stack its growth
  renews them all), heals less than Nourish (ROOT_FILLER), so it is never cast: the option does nothing.
- Rooted Touch: Healing Touch renews only the extra ones, not their own; a Rejuvenation renews both in a global
  cooldown against Healing Touch's 3 sec cast, so it is never cast: it does nothing in the model.
- Grove Shelter: only when a stack becomes full by a growth; Swiftmend's eaten Rejuvenation comes back with the extra
  ones still there (full at once, no growth), so it is mostly the opening's five.
- Nourish: 20% more on a target with the Hero's heal over time (always here).
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 53, 'Evergrove', 'heal', 'healer'
SLOTS = [
    ['Deep Roots', 'Fourfold Grove', "Regrowth's Root", 'Nourishing Grove', 'Thorned Grove'],
    ['Wild Seeding', 'Gentle Seeking', 'Lifebound', 'Tranquil Grove', 'Swift Grove'],
    ['Verdant Swiftmend', 'Overgrowth', 'Grove Shelter', 'Rooted Touch', 'Innervating Grove'],
]

# runes.cpp:1301-1318
GROVE_STACK, GROVE_SWIFTMEND, GROVE_ECHO_S, GROVE_WILD_GROWTHS = 3, 0.2, 15.0, 2
DEEP_ROOTS, NOURISHING_GROVE, THORNED_GROVE = 1.2, 0.08, 1.25
VERDANT_SWIFTMEND, OVERGROWTH_SHARE, GROVE_SHELTER = 0.4, 0.3, 0.4
TRANQUIL_GROVE_S, WILD_SEEDING_GROWTHS, OVERGROWTH_ALLIES = 8.0, 4, 3

ALLIES = 5
REFRESH_WITHIN = 3.0
NOURISH_HOT_BONUS = 1.2
# Regrowth's Root: Regrowth as the filler (renewing the stack that runs out first) heals less than Nourish with the
# Rejuvenations doing the growing (9946 against 10008 hps on average without it): a good player never casts it, so False.
ROOT_FILLER = False
# Lifebound: a Lifebloom kept rolling (a global cooldown each, its bloom growing a stack) is a weaker Rejuvenation
# (10660 against 10891 hps on average for Gentle Seeking, which does nothing): False, never cast.
LIFEBLOOM_ROLLING = False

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
    st = sim.state
    # own[a]: their own Rejuvenation's end; extra[a][i]: the (i+2)th's end; gen: restarts cancel pending ticks.
    st.update(own=[-1.0] * ALLIES, extra=[[-1.0] * (most - 1) for _ in range(ALLIES)], gen={}, swift=False,
              tranquil_at=[-99.0] * ALLIES, lifebloom_until=-1.0, innervated=False, swift_used=False)

    def bump(key):
        st['gen'][key] = st['gen'].get(key, 0) + 1
        return st['gen'][key]

    def hot(key, source, tick, ticks, every, rune_spell=False):
        gen = bump(key)
        for i in range(1, ticks + 1):
            sim.at(every * i, lambda s, g=gen: st['gen'][key] == g and s.heal(source, tick, rune=rune_spell,
                                                                               can_crit=False))

    def has_own(a):
        return sim.t < st['own'][a] - 1e-9

    def extras(a):
        return sum(1 for e in st['extra'][a] if sim.t < e - 1e-9)

    def stacks(a):
        return 1 + extras(a) if has_own(a) else 0

    def own_rejuv(a):
        st['own'][a] = sim.t + D.duration(REJUVENATION)
        hot(('own', a), 'Rejuvenation', rejuv_tick, REJUV_TICKS, 3.0)

    def grow_extra(a, i):
        """GrowExtra (runes.cpp:6476)."""
        if not has_own(a):
            return
        tick = rejuv_tick
        if pick(0, 'Deep Roots'):
            tick *= DEEP_ROOTS
        if pick(0, 'Thorned Grove'):
            tick *= THORNED_GROVE
        st['extra'][a][i] = sim.t + GROVE_ECHO_S
        hot(('extra', a, i), ['Second', 'Third', 'Fourth'][i] + ' Rejuvenation', tick, int(GROVE_ECHO_S / 3), 3.0,
            True)

    def grow_stack(a):
        """GrowStack (runes.cpp:6493)."""
        n = stacks(a)
        if not n:
            own_rejuv(a)                              # their known rank, triggered (free)
            return
        if n >= most:
            for i in range(most - 1):
                grow_extra(a, i)
            return
        for i in range(most - 1):
            if sim.t >= st['extra'][a][i] - 1e-9:
                grow_extra(a, i)
                break
        if n + 1 >= most and pick(2, 'Grove Shelter'):
            sim.shield('Grove Shelter', hp * sim.p.healing_done * GROVE_SHELTER, rune=True)    # RuneHealing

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
            if before >= most:                        # GroveRejuvenation (runes.cpp:6532)
                seeker = seek(a)
                if seeker is not None:
                    grow_stack(a)
                    grows = seeker
            if pick(1, 'Swift Grove') and st['swift']:
                st['swift'] = False
                grow_full(grows)
                return
            if grows != a or before:
                grow_stack(grows)
        return land

    def wild_growth(sim):
        tick = D.effect(WILD_GROWTH, 0) + coef(WILD_GROWTH, 'dot') * hp
        for a in range(ALLIES):
            hot(('wg', a), 'Wild Growth', tick, int(D.duration(WILD_GROWTH)), 1.0)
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
            sim.heal('Swiftmend', heal, modifiers=False)
            st['own'][a] = -1.0                       # eaten (no Glyph of Swiftmend)
            bump(('own', a))
            if pick(2, 'Overgrowth') and n_extras + 1 >= most:
                sim.heal('Overgrowth', heal * OVERGROWTH_SHARE, targets=OVERGROWTH_ALLIES, rune=True,
                         modifiers=False)
        return land

    def nourish(a):
        def land(sim):
            heal = (D.effect(NOURISH, 0) + coef(NOURISH) * hp) * NOURISH_HOT_BONUS
            if pick(0, 'Nourishing Grove'):
                heal *= 1.0 + stacks(a) * NOURISHING_GROVE
            sim.heal('Nourish', heal)
        return land

    def regrowth(a):
        def land(sim):
            sim.heal('Regrowth', D.effect(REGROWTH, 0) + coef(REGROWTH) * hp)
            hot(('regrowth', a), 'Regrowth', D.effect(REGROWTH, 1) + coef(REGROWTH, 'dot') * hp,
                int(D.duration(REGROWTH) / 3), 3.0)
            if stacks(a) > 0:
                grow_stack(a)
        return land

    def lifebloom(a):
        def land(sim):
            st['lifebloom_until'] = sim.t + D.duration(LIFEBLOOM)
            hot(('lifebloom', a), 'Lifebloom', D.effect(LIFEBLOOM, 0) + coef(LIFEBLOOM, 'dot') * hp,
                int(D.duration(LIFEBLOOM)), 1.0)

            def bloom(s):
                s.heal('Lifebloom (bloom)', D.effect(LIFEBLOOM, 1) + coef(LIFEBLOOM_BLOOM) * hp)
                grow_stack(a)                         # Lifebound: on any ally (runes.cpp:6586)
            sim.at(D.duration(LIFEBLOOM), bloom)
        return land

    def tranquility_tick(sim):
        sim.heal('Tranquility', D.effect(TRANQUILITY_HEAL, 0) + coef(TRANQUILITY_HEAL) * hp, targets=ALLIES)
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
        if pick(1, 'Swift Grove') and not st['swift_used']:
            st['swift_used'] = st['swift'] = True                     # Nature's Swiftness, off the global cooldown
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
        a = rejuvenation_target()
        if a is not None:
            return lambda: sim.use('Rejuvenation', rejuvenation(a))
        if sim.t >= 20.0 and sim.ready('Tranquility'):
            sim.start_cooldown('Tranquility', D.cooldown(TRANQUILITY))
            return lambda: sim.channel('Tranquility', D.duration(TRANQUILITY), 4, tranquility_tick)
        if LIFEBLOOM_ROLLING and pick(1, 'Lifebound') and sim.t >= st['lifebloom_until'] - 1e-9:
            target = min(range(ALLIES), key=soonest)
            return lambda: sim.use('Lifebloom', lifebloom(target))
        if ROOT_FILLER and pick(0, "Regrowth's Root"):
            target = min((x for x in range(ALLIES) if stacks(x) > 0), key=soonest, default=None)
            if target is not None:
                return lambda: sim.use('Regrowth', regrowth(target), cast=D.cast_time(REGROWTH))
        target = min(range(ALLIES), key=lambda x: stacks(x))
        return lambda: sim.use('Nourish', nourish(target), cast=D.cast_time(NOURISH))

    sim.run(rotation)
