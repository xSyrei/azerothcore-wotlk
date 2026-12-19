"""Rune of the Evergrove (53), healer, after the rework (.agents/plans/rune-rework/53_Evergrove.md). Code:
src/runes.cpp GroveLasts, GroveRenewOwn, GrowExtra, GroveShelter, GroveSurge, GrowStack, GroveRejuvenation,
GroveHealing, GroveTick (Heartwood, Tending Roots: titan_runes_unit's heal hook), GroveSwiftmend, GroveWatch (Seed
Drift, Blooming Ground); constants after the GroveModifier enum. Every rune share is stored as a third (RUNE_THIRD:
rune power triples it to the tooltip's number): the extra Rejuvenations heal EXTRA_SHARE of the Hero's own; the 90% seeking threshold is the
core's (the model's allies are always injured: no change); Heartwood, Evergreen, Quickening Grove and Grove Shelter
are new or changed. Its own kit: Swiftmend sends a stack seeking (Wild Growth no longer grows stacks); Tending Roots,
Barkwoven, Far Seeking, Seed Drift, Swift Seeding, Blooming Ground and Verdant Surge took the options built on Nourish,
Thorns, Wild Growth, Lifebloom, Tranquility and Innervate. Heals name their ally for the effective-healing cap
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
- Tending Roots: TENDING_LOW of the extra ones' ticks land on an ally below half health. Barkwoven cuts damage taken
  (no healing: it scores nothing). Blooming Ground's patch heals BLOOM_ALLIES allies a second.
- Every ally is injured (never at full health: Gentle Seeking changes nothing) and no heal overheals.
- Refreshing a heal over time restarts it (its remaining ticks lost), as Lasting (runes.cpp:4196) does for the extra
  ones; the Hero's own Rejuvenation is restarted the same way (the core keeps its tick timer: a small undercount).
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
    ['Deep Roots', 'Fourfold Grove', 'Heartwood', 'Tending Roots', 'Barkwoven'],
    ['Far Seeking', 'Evergreen', 'Seed Drift', 'Swift Seeding', 'Quickening Grove'],
    ['Verdant Swiftmend', 'Overgrowth', 'Grove Shelter', 'Blooming Ground', 'Verdant Surge'],
]
import os
THIRD = 1.0 / 3.0
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp:1301-1318
GROVE_STACK, GROVE_SWIFTMEND, GROVE_ECHO_S, SWIFTMEND_SEEKERS, SWIFT_SEEDING_SEEKERS = 3, 0.2, 15.0, 1, 2
DEEP_ROOTS, TENDING_ROOTS, TENDING_LOW = 1.2, 1.3, _e('EG_TENDING_LOW', '0.25')
FAR_SEEK_MORE, SEED_DRIFT_S = 1.2, 6.0
BLOOM_POWER, BLOOM_S, BLOOM_ALLIES = _e('EG_GROUND', '0.15') * THIRD, 6, int(_e('EG_GROUND_ALLIES', '3'))
SURGE_EVERY = 12.0
VERDANT_SWIFTMEND = 0.4
# The rework: the tooltip's shares, stored as thirds where rune power triples them.
EXTRA_SHARE = _e('EG_EXTRA', '1.5') * THIRD        # each extra Rejuvenation: this much of the Hero's own, after x3
OVERGROWTH_SHARE = _e('EG_OVER', '0.5') * THIRD      # of Swiftmend's heal, to up to OVERGROWTH_ALLIES
OVERGROWTH_ALLIES = 4
GROVE_SHELTER = _e('EG_SHELTER', '0.6') * THIRD      # of spell power, an ally whose full stack is grown or renewed
GROVE_SHELTER_EVERY = 12.0
HEARTWOOD = _e('EG_HEART', '0.25')                   # their own Rejuvenation: this much more an extra one
EVERGREEN_S = 18.0                                   # Evergreen: own and extra Rejuvenations last this long

ALLIES = 5
REFRESH_WITHIN = 3.0
NOURISH_HOT_BONUS = 1.2

REJUVENATION, WILD_GROWTH, SWIFTMEND = D.rank_at(774), D.rank_at(48438), 18562
NOURISH = D.rank_at(50464)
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
    st.update(own=[-1.0] * ALLIES, extra=[[-1.0] * (most - 1) for _ in range(ALLIES)], gen={},
              shelter_at=[-99.0] * ALLIES, surge=False, surge_at=-99.0)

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

    def grow_extra(a, i, more=1.0, lasts=None, drifted=False):
        """GrowExtra: the share is EXTRA_SHARE of their own tick now (more: Far Seeking's seeking stack)."""
        if not has_own(a):
            return
        tick = rejuv_tick * EXTRA_SHARE * more
        if pick(0, 'Deep Roots'):
            tick *= DEEP_ROOTS
        if pick(0, 'Tending Roots'):
            tick *= 1.0 + (TENDING_ROOTS - 1.0) * TENDING_LOW
        lasts = extra_s if lasts is None else lasts
        st['extra'][a][i] = sim.t + lasts
        hot(('extra', a, i), ['Second', 'Third', 'Fourth'][i] + ' Rejuvenation', tick, int(lasts / 3), 3.0,
            True, ally=a)
        if pick(1, 'Seed Drift') and not drifted:
            end = st['extra'][a][i]
            sim.at(lasts, lambda s: abs(st['extra'][a][i] - end) < 1e-9 and drift(a))

    def drift(source):
        """Seed Drift: an extra one ran out; it drifts once to an ally with a stack not full, 6 sec left."""
        for a in sorted(range(ALLIES), key=stacks):
            if a != source and 0 < stacks(a) < most:
                for i in range(most - 1):
                    if sim.t >= st['extra'][a][i] - 1e-9:
                        grow_extra(a, i, lasts=SEED_DRIFT_S, drifted=True)
                        return
                return

    def surge():
        """Verdant Surge: a stack filled arms the next Rejuvenation (free, one stack more), once every 12 sec."""
        if pick(2, 'Verdant Surge') and sim.t - st['surge_at'] >= SURGE_EVERY - 1e-9:
            st['surge_at'] = sim.t
            st['surge'] = True

    def grow_stack(a, more=1.0):
        """GrowStack."""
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
                grow_extra(a, i, more)
                break
        if n + 1 >= most:
            shelter(a)
            surge()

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
            if before >= most:                        # GroveRejuvenation
                seeker = seek(a)
                if seeker is not None:
                    grow_stack(a)
                    grows = seeker
            more = FAR_SEEK_MORE if grows != a and pick(1, 'Far Seeking') else 1.0
            armed, st['surge'] = st['surge'], False
            if grows != a or before:
                grow_stack(grows, more)
            if armed:
                grow_stack(grows, more)
        return land

    def wild_growth(sim):
        tick = D.effect(WILD_GROWTH, 0) + coef(WILD_GROWTH, 'dot') * hp
        for a in range(ALLIES):
            hot(('wg', a), 'Wild Growth', tick, int(D.duration(WILD_GROWTH)), 1.0, ally=a)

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
            if rune:                                  # a stack sent seeking (Swift Seeding: 2)
                seekers = SWIFT_SEEDING_SEEKERS if pick(1, 'Swift Seeding') else SWIFTMEND_SEEKERS
                for x in sorted(range(ALLIES), key=stacks):
                    if seekers and x != a and 0 < stacks(x) < most:
                        grow_stack(x)
                        seekers -= 1
            if pick(2, 'Blooming Ground') and n_extras + 1 >= most:
                ground = hp * sim.p.healing_done * BLOOM_POWER                      # RuneHealing
                for i in range(1, BLOOM_S + 1):
                    sim.at(float(i), lambda s: s.heal('Blooming Ground', ground, targets=BLOOM_ALLIES, rune=True,
                                                      modifiers=False, ally=list(range(BLOOM_ALLIES))))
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
            sim.heal('Nourish', heal, ally=a)
        return land

    def tranquility_tick(sim):
        sim.heal('Tranquility', D.effect(TRANQUILITY_HEAL, 0) + coef(TRANQUILITY_HEAL) * hp, targets=ALLIES,
                 ally=list(range(ALLIES)))

    def rotation(sim):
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
        target = min(range(ALLIES), key=lambda x: stacks(x))
        return lambda: sim.use('Nourish', nourish(target), cast=D.cast_time(NOURISH))

    sim.run(rotation)
