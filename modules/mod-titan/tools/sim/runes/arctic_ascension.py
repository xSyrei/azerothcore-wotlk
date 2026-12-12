"""Rune of Arctic Ascension (84), ranged spell damage, the Frost AoE rune (.agents/plans/arctic-ascension):
src/runes.cpp GlacialRaise, GlacialStrike, GlacialRage, GuardianRaise, GuardianImpact, GuardianSlam, GuardianEnd,
ArcticDealt, AscendCast, AscendDrop, AscendEnd, ArcticTick; constants at the ArcticModifier enum.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Frostbolt (25304), Fire Blast (10199) on cooldown, Cone of Cold (10161) and
Blizzard (10187) in a pack. The rune takes Blizzard's place with Glacial Storm (an enemy, 6 sec cooldown), and gives
Glacial Guardian (1 min) and Arctic Ascension (2 min): all three cast on cooldown, Frostbolt between them.

The rune:
- Glacial Storm raises a storm on its enemy for 12 sec, 2 at a time. Every second it strikes every enemy within 6
  yards for 15% of Frost spell power (a rune strike) and gives each a stack of Frostbite (3% more damage taken from
  the Hero, up to 4, 6 sec), then rages on to another enemy.
- Glacial Guardian crashes down: 60% of spell power to every enemy within 10 yards (frozen 2 sec). It stands 15 sec,
  slamming every 3 sec (every enemy within 10 yards dragged to it, 30% of spell power, 10% more a Frostbite stack).
  While it stands the storms rage only within its reach. As it ends it shatters: each enemy within its reach takes
  15% of the damage the Hero dealt it while the Guardian stood.
- Arctic Ascension: 20 sec, a storm falling at once and every 5 sec on the densest group, outside the cap of 2.

Approximations: expected values. The pack: 5 enemies close together; a storm's strike finds REACH_HITS of them
(the Guardian standing: all of them, dragged to its feet), the Guardian's every one. Frostbite: each enemy's stacks
as an expected value (a strike finding 4 of 5 gives each 0.8 of a stack); its 6 sec runs out only when no storm is
up. The shatter counts every hit the Hero lands while the Guardian stands (every enemy in its reach).
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 84, 'Arctic Ascension', 'damage', 'healer'
SLOTS = [
    ['Raging Squall', 'Widening Gyre', 'Deep Frostbite', 'Twin Gale', 'Biting Gale'],
    ['Eternal Watch', 'Iron Grip', 'Glacial Cataclysm', 'Cold Heart', 'Bulwark of Winter'],
    ['Endless Winter', 'Blizzard Unbound', 'Frozen Throne', 'Absolute Zero', 'Final Whiteout'],
]

# ---- the core (runes.cpp:3000) -------------------------------------------------------------------------------
STORM_S, STRIKE_S, FIRST_STRIKE_S, FROSTBITE_S, STORMS = 12.0, 1.0, 0.5, 6.0, 2
FROSTBITE_STACKS, FROSTBITE_PCT = 4, 0.03
STORM_POWER, STORM_COOLDOWN = 0.15, 6.0
STORM_GUARDIAN_SOONER = 5.0                      # each Glacial Storm cast: 5 sec off Glacial Guardian
REACH_HITS = {6: 4, 9: 5}                           # a storm's reach (yards): the pack's enemies it finds
GUARDIAN_S, SLAM_S, LAND_S, GUARDIAN_COOLDOWN = 15.0, 3.0, 0.6, 60.0
IMPACT_POWER, SLAM_POWER, SLAM_PER_STACK, SHATTER_SHARE = 0.6, 0.3, 0.1, 0.15
ARCTIC_RUNE_POWER = 2.0                             # taken out of the shatter's share (runes.cpp ARCTIC_RUNE_POWER)
ASCENSION_S, ASCENSION_EVERY_S, ASCENSION_COOLDOWN = 20.0, 5.0, 120.0
# ---- the options ---------------------------------------------------------------------------------------------
RAGING_SQUALL_S, WIDENING_GYRE_REACH, DEEP_STACKS, DEEP_PCT = 18.0, 9, 5, 0.04
TWIN_GALE_STORMS, TWIN_GALE_SOONER, BITING_PER_STACK = 3, 2.0, 0.04
ETERNAL_WATCH_S, IRON_GRIP_SLAM_S, CATACLYSM_SHARE = 20.0, 2.0, 0.3
ENDLESS_WINTER_S, UNBOUND_EVERY_S, WHITEOUT_POWER = 25.0, 3.0, 1.5

FROSTBOLT, CONE, BLIZZARD = D.rank_at(116), D.rank_at(120), D.rank_at(10)
BLIZZARD_TICK = D.row(BLIZZARD)[D.E['Trigger'] + 1]
FIRE_BLAST = D.rank_at(2136)


def simulate(sim, picks):
    strategies = ['frostbolt'] + (['blizzard'] if sim.target.count > 1 and picks is None else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    sp = sim.p.spell_power
    st = sim.state
    deep = pick(0, 'Deep Frostbite')
    most_stacks = DEEP_STACKS if deep else FROSTBITE_STACKS
    pct = DEEP_PCT if deep else FROSTBITE_PCT
    reach = WIDENING_GYRE_REACH if pick(0, 'Widening Gyre') else 6
    storm_s = RAGING_SQUALL_S if pick(0, 'Raging Squall') else STORM_S
    cap = TWIN_GALE_STORMS if pick(0, 'Twin Gale') else STORMS
    storm_cooldown = STORM_COOLDOWN - (TWIN_GALE_SOONER if pick(0, 'Twin Gale') else 0.0)
    guardian_s = ETERNAL_WATCH_S if pick(1, 'Eternal Watch') else GUARDIAN_S
    slam_s = IRON_GRIP_SLAM_S if pick(1, 'Iron Grip') else SLAM_S
    shatter_share = CATACLYSM_SHARE if pick(1, 'Glacial Cataclysm') else SHATTER_SHARE
    ascension_s = ENDLESS_WINTER_S if pick(2, 'Endless Winter') else ASCENSION_S
    every_s = UNBOUND_EVERY_S if pick(2, 'Blizzard Unbound') else ASCENSION_EVERY_S
    st.update(bite=[0.0] * n, bite_until=[-1.0] * n, storms=[], guardian_until=-1.0, dealt=0.0, serial=0,
              ascended_until=-1.0)

    def stacks(i):
        return st['bite'][i] if st['bite_until'][i] > sim.t + 1e-9 else 0.0

    def bite_avg(targets):
        return sum(stacks(i) for i in range(targets)) / targets

    def guardian_up():
        return st['guardian_until'] > sim.t + 1e-9

    # Every hit the Hero lands: Frostbite's more damage taken, the Guardian's count of it for its shatter.
    hit = sim.hit

    def hooked(source, amount, school='physical', kind='spell', targets=1, **kw):
        if rune_on:
            amount *= 1.0 + pct * bite_avg(max(1, min(targets, n)))
        each = hit(source, amount, school, kind, targets=targets, **kw)
        if rune_on and guardian_up() and source != 'Guardian Shatter':
            st['dealt'] += each * max(1, min(targets, n))
        return each
    sim.hit = hooked

    def frostbite(found, full=False):
        share = found / n
        for i in range(n):
            st['bite'][i] = float(most_stacks) if full else min(float(most_stacks), stacks(i) + share)
            st['bite_until'][i] = sim.t + FROSTBITE_S

    # ---- the storms ------------------------------------------------------------------------------------------
    def storm_strike(sim, storm):
        if storm not in st['storms'] or sim.t > storm['until'] + 1e-9:
            return
        found = n if guardian_up() else min(n, REACH_HITS[reach])
        more = 1.0 + (BITING_PER_STACK * bite_avg(n) if pick(0, 'Biting Gale') else 0.0)
        rune(sim, 'Glacial Storm', sp * STORM_POWER * more, 'frost', targets=found)
        zero = storm['ascended'] and not storm['struck'] and pick(2, 'Absolute Zero')
        storm['struck'] = True
        frostbite(found, zero)
        sim.at(STRIKE_S, storm_strike, storm)

    def storm_end(sim, storm):
        if storm in st['storms']:
            st['storms'].remove(storm)

    def raise_storm(ascended):
        if not ascended:
            up = [s for s in st['storms'] if not s['ascended']]
            while len(up) >= cap:
                st['storms'].remove(up.pop(0))
        st['serial'] += 1
        storm = {'until': sim.t + storm_s, 'ascended': ascended, 'struck': False, 'id': st['serial']}
        st['storms'].append(storm)
        sim.at(FIRST_STRIKE_S, storm_strike, storm)
        sim.at(storm_s, storm_end, storm)

    # ---- the Guardian ----------------------------------------------------------------------------------------
    def guardian_end(sim, serial):
        if st.get('guardian') != serial:
            return
        st['guardian'] = None
        rune(sim, 'Guardian Shatter', st['dealt'] / n * shatter_share / ARCTIC_RUNE_POWER, 'frost', targets=n)
        st['dealt'] = 0.0
        if pick(1, 'Cold Heart'):
            sim.cooldowns['Glacial Storm'] = sim.t
            raise_storm(False)

    def slam(sim, serial):
        if st.get('guardian') != serial or not guardian_up():
            return
        amount = sp * SLAM_POWER * (1.0 + SLAM_PER_STACK * bite_avg(n))
        rune(sim, 'Guardian Slam', amount, 'frost', targets=n)
        sim.at(slam_s, slam, serial)

    def impact(sim, serial):
        if st.get('guardian') != serial:
            return
        rune(sim, 'Guardian Impact', sp * IMPACT_POWER, 'frost', targets=n)

    def guardian(sim):
        if st.get('guardian') is not None:
            guardian_end(sim, st['guardian'])
        st['serial'] += 1
        serial = st['guardian'] = st['serial']
        st['guardian_until'] = sim.t + LAND_S + guardian_s
        st['dealt'] = 0.0
        sim.at(LAND_S, impact, serial)
        sim.at(LAND_S + slam_s, slam, serial)
        sim.at(LAND_S + guardian_s, guardian_end, serial)

    # ---- Arctic Ascension ------------------------------------------------------------------------------------
    def ascend_drop(sim):
        if sim.t < st['ascended_until'] - 1e-6:
            raise_storm(True)
            sim.at(every_s, ascend_drop)

    def ascend_end(sim):
        if not pick(2, 'Final Whiteout'):
            return
        for storm in list(st['storms']):
            found = n if guardian_up() else min(n, REACH_HITS[9 if reach > 8 else 6] if pack else 1)
            rune(sim, 'Final Whiteout', sp * WHITEOUT_POWER, 'frost', targets=max(1, min(n, found)))
        st['storms'].clear()

    def ascension(sim):
        st['ascended_until'] = sim.t + ascension_s
        if pick(2, 'Frozen Throne'):
            sim.cooldowns['Glacial Guardian'] = sim.t
        ascend_drop(sim)
        sim.at(ascension_s, ascend_end)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def frostbolt(sim):
        core(sim, 'Frostbolt', power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT)), 'frost')

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')

    def cone(sim):
        core(sim, 'Cone of Cold', power(sim, D.effect(CONE, 1), D.coefficient(CONE)), 'frost', targets=n)

    def blizzard():
        tick = power(sim, D.effect(BLIZZARD_TICK, 0), D.coefficient(BLIZZARD_TICK))
        ticks = int(round(D.duration(BLIZZARD) / (D.amplitude(BLIZZARD, 1) / 1000.0)))
        sim.channel('Blizzard', D.duration(BLIZZARD), ticks, lambda s: core(s, 'Blizzard', tick, 'frost', targets=n))

    def storm_cast(sim):
        raise_storm(False)
        sim.reduce_cooldown('Glacial Guardian', STORM_GUARDIAN_SOONER)

    def rotation(sim):
        if rune_on:
            if sim.ready('Arctic Ascension'):
                return lambda: sim.use('Arctic Ascension', ascension, cooldown=ASCENSION_COOLDOWN)
            if sim.ready('Glacial Guardian'):
                return lambda: sim.use('Glacial Guardian', guardian, cooldown=GUARDIAN_COOLDOWN)
            if sim.ready('Glacial Storm'):
                return lambda: sim.use('Glacial Storm', storm_cast, cooldown=storm_cooldown)
        if sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if pack and sim.ready('Cone of Cold'):
            return lambda: sim.use('Cone of Cold', cone, cooldown=D.cooldown(CONE))
        if strategy == 'blizzard':
            return blizzard
        return lambda: sim.use('Frostbolt', frostbolt, cast=D.cast_time(FROSTBOLT))

    sim.run(rotation)
    sim.hit = hit
