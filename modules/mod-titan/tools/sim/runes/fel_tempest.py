"""Rune of the Fel Tempest (71), a new rune prototype (.agents/plans/rune-rework/71_FelTempest.md): the Demon
Hunter's (Havoc) AoE rune. src/runes.cpp: the Fel Tempest's section (TempestRaise, TempestTick, TempestStrike; its
constants by the TempestModifier enum).

The Hero (level 60) plays Havoc on two one-handed weapons, as runes/returning_glaive.py (its kit, numbers and Rage
model are that module's): the profile's two-hander's bare damage a second on each 2.6 sec weapon, attack power at
2.6; dual wield's 24% miss on swings; Rage from auto attacks, Demon's Bite, Immolation Aura and Felblade.

The design:
- Blade Dance spins up a Fel Storm where the Hero stands (STORM_SEC); Eye Beam tears open a Greater Fel Storm at its
  target (GREATER_SEC, GREATER_MORE as strong, a wider reach). STORMS at a time (the oldest fades).
- A storm whirls to another enemy every second (one within 10 yards of it that it is not on, if any) and strikes
  every enemy within its reach for STORM_AP of attack power as Fire (a rune strike: melee crit, always lands, rune
  power). For each different enemy it has struck it deals GROW more (up to GROW_MOST enemies).
- Eye Beam and Blade Dance keep their own damage.

The kit (no rune; the Returning Glaive's baseline): Metamorphosis at the pull, Fel Barrage (the Havoc capstone),
Blade Dance, Immolation Aura, Felblade and Throw Glaive on cooldown, Chaos Strike with 40 Rage, Demon's Bite otherwise,
Chaos Nova on packs. Eye Beam is not in the kit's rotation (its ticks are 130 flat: less than a Chaos Strike for 30
Rage and a 2 sec channel); with the rune it is cast on cooldown.

Approximations: expected values. The pack: 5 enemies close together; a storm's first strike finds REACH_HITS of them
(5 yards: 3, the greater's 7: 4, Wide Gale's 8 and 10: 5), and it has struck 2 more different enemies with each
whirl after (all 5 by its third strike). One enemy: the storm stays on it (struck by every strike, one enemy: GROW
once). Storm Chaser changes nothing here (the pack stands together). Dancing Winds: the Hero dances within 8 yards
of the newest storm (it whirls about the pack they fight in). Twin Dance's storm counts toward the cap like the others.
"""

import dataclasses

import data as D
from profiles import MELEE as STRIKER

RUNE, NAME, ROLE, PROFILE = 71, 'Fel Tempest', 'damage', 'striker'
SLOTS = [
    ['Hurricane', 'Gaze of the Tempest', 'Twin Dance', 'Storm Chaser', 'Eye of Chaos'],
    ['Raging Winds', 'Wide Gale', 'Dancing Winds', 'Searing Winds', 'Fel Surge'],
    ['Fel Brand', 'Eye in the Storm', 'Dancing Tempest', 'Fel Scar', 'Gathering Storm'],
]

# ---- the core -------------------------------------------------------------------------------------------------
STORM_SEC, GREATER_SEC, STORMS = 6.0, 12.0, 3
STORM_AP, GREATER_MORE = 0.13, 1.5            # was 0.0125 (1.25x: far under the band)
GROW, GROW_MOST = 0.20, 5
REACH_HITS = {5: 3, 7: 4, 8: 5, 10: 5}               # a storm's reach (yards): the pack's enemies it first finds
# ---- slot 1: Storm --------------------------------------------------------------------------------------------
HURRICANE_STORMS, HURRICANE_SEC = 5, 10.0
GAZE_SEC = 20.0
TWIN_SEC = 4.0                                     # TWIN_DANCE_MS
EYE_OF_CHAOS_GROW = 1                              # EYE_OF_CHAOS_GROW
# ---- slot 2: Fury ---------------------------------------------------------------------------------------------
RAGING_MORE = 1.30
WIDE_REACH, WIDE_GREATER_REACH = 8, 10
SEARING_SHARE, SEARING_SEC = 0.40, 6.0
DANCING_WINDS_SEC = 2.0                            # DANCING_WINDS_MS
SURGE_SEC, SURGE_EVERY = 4.0, 0.5                  # FEL_SURGE_MS, FEL_SURGE_EVERY_MS
# ---- slot 3: Wake ---------------------------------------------------------------------------------------------
BRAND_MORE, BRAND_SEC = 1.08, 3.0                  # enemies a storm struck: 6% more from the Hero for 3 sec
EYE_CUT = 6.0                                      # a storm ending: 4 sec off Eye Beam
DANCE_CUT = 0.3                                    # a storm strike: 0.3 sec off Blade Dance
SCAR_AP = 0.03                                     # a storm fading: 4% of attack power an enemy it struck
GATHERING_MORE = 1.5                               # a storm that has struck 5 different enemies

SPEED = 2.6
_BARE = [(v - STRIKER.attack_power / 14.0 * STRIKER.weapon[2]) * SPEED / STRIKER.weapon[2]
         + STRIKER.attack_power / 14.0 * SPEED for v in STRIKER.weapon[:2]]
HAVOC = dataclasses.replace(STRIKER, name=STRIKER.name + ' (two 2.6 sec weapons)', weapon=(_BARE[0], _BARE[1], SPEED),
                            offhand=(_BARE[0], _BARE[1], SPEED))
NORMALIZED_1H = 2.4

BITE, CHAOS, DANCE, GLAIVE = D.rank_at(90100), 90101, 90102, 90111
IMMOLATION, IMMOLATION_PULSE, FELBLADE, BARRAGE, BARRAGE_PULSE = 90119, 90120, 90117, 90121, 90122
META, NOVA, EYE_BEAM, EYE_TICK = 90116, 90112, 90105, 90106
DH_STRIKE_SHARE, DANCE_SHARE = 0.75, 0.85                  # hero_resources.cpp:610 (and 605)
BITE_RAGE = D.effect(BITE, 1) / 10.0
CHAOS_RAGE = D.row(CHAOS)[D.F['ManaCost']] / 10.0
DANCE_RAGE = D.row(DANCE)[D.F['ManaCost']] / 10.0
NOVA_RAGE = D.row(NOVA)[D.F['ManaCost']] / 10.0
EYE_RAGE = D.row(EYE_BEAM)[D.F['ManaCost']] / 10.0
BARRAGE_RAGE, BARRAGE_DRAIN, BARRAGE_PULSES = D.row(BARRAGE)[D.F['ManaCost']] / 10.0, 5.0, 12
IMMOLATION_RAGE = D.effect(IMMOLATION, 1) / 10.0
FELBLADE_RAGE = D.effect(FELBLADE, 2) / 10.0
META_HASTE, META_MORE, META_SECONDS = 0.25, 1.2, D.duration(META)


def simulate(sim, picks):
    sim.p = HAVOC
    p = sim.p
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    st = sim.state
    n = sim.target.count
    ap = p.attack_power
    st.update(meta_until=-1.0, storms=[], gen=0, brand_until=-1.0, brand_hits=0)
    sim.resource('rage', 0, 100, 0)
    most = HURRICANE_STORMS if has('Hurricane') else STORMS

    def mult():
        return META_MORE if st['meta_until'] > sim.t + 1e-9 else 1.0

    def branded(targets):
        """Fel Brand: the share of `targets` a storm struck lately take 6% more from the Hero."""
        if not has('Fel Brand') or sim.t >= st['brand_until']:
            return 1.0
        return 1.0 + (BRAND_MORE - 1.0) * min(1.0, st['brand_hits'] / max(1, targets))

    def hit(source, amount, school, kind, targets=1, rune_hit=False, landed=None):
        return sim.hit(source, amount * mult() * branded(targets), school, kind, targets=targets, rune=rune_hit,
                       landed=landed)

    # ---- autos and their Rage --------------------------------------------------------------------------------
    conversion = 0.0091107836 * p.level * p.level + 3.225598133 * p.level + 4.2652911

    def swing(sim, hand):
        share = 0.5 if hand == 'off' else 1.0
        dealt = hit('Auto attack', sim.weapon(hand) * share, 'physical', 'auto')
        landed = sim.melee_land(False)
        factor = SPEED * (1.75 if hand == 'off' else 3.5) * (1 + p.melee_crit)
        if landed:
            per = dealt / landed
            sim.gain('rage', landed * min((per / conversion * 7.5 + factor) / 2.0, per / conversion * 15.0))
        haste = 1.0 + (META_HASTE if st['meta_until'] > sim.t else 0.0)
        sim.at(sim.hasted(SPEED) / haste, swing, hand)

    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- the storms --------------------------------------------------------------------------------------------
    def reach(greater):
        if has('Wide Gale'):
            return WIDE_GREATER_REACH if greater else WIDE_REACH
        return 7 if greater else 5

    def raise_storm(sim, greater, seconds=None):
        if not rune:
            return
        if seconds is None:
            seconds = (GAZE_SEC if has('Gaze of the Tempest') else GREATER_SEC) if greater \
                else (HURRICANE_SEC if has('Hurricane') else STORM_SEC)
        st['gen'] += 1
        storm = {'id': st['gen'], 'until': sim.t + seconds, 'longest': sim.t + 2 * seconds, 'greater': greater,
                 'strikes': 0, 'struck': 0, 'grown': 0,
                 'surge': sim.t + SURGE_SEC if greater and has('Fel Surge') else -1.0}
        st['storms'].append(storm)
        while len(st['storms']) > most:
            fade(sim, st['storms'].pop(0))

        def every():
            return SURGE_EVERY if sim.t < storm['surge'] - 1e-9 else 1.0

        def tick(sim):
            if storm not in st['storms']:
                return
            if sim.t > storm['until'] + 1e-6:
                st['storms'].remove(storm)
                fade(sim, storm)
                return
            strike(sim, storm)
            sim.at(every(), tick)
        sim.at(every(), tick)

    def strike(sim, storm, share=1.0):
        """A storm whirls on and strikes everything in its reach (more for each different enemy it has struck)."""
        hits = 1 if n == 1 else min(n, REACH_HITS[reach(storm['greater'])])
        storm['strikes'] += 1
        storm['struck'] = 1 if n == 1 else min(n, hits + 2 * (storm['strikes'] - 1))
        size = max(storm['struck'], storm['strikes']) + storm['grown']                   # a strike grows it too
        grown = 1.0 + GROW * min(GROW_MOST, size)
        amount = ap * STORM_AP * grown * share
        if storm['greater']:
            amount *= GREATER_MORE
        if has('Raging Winds'):
            amount *= RAGING_MORE
        if has('Gathering Storm') and size >= 5:
            amount *= GATHERING_MORE
        hit('Fel Storm', amount, 'fire', 'melee', targets=hits, rune_hit=True, landed=1.0)
        if has('Searing Winds'):
            per = amount * SEARING_SHARE / SEARING_SEC
            for i in range(1, int(SEARING_SEC) + 1):
                sim.at(float(i), lambda s, a=per, k=hits: s.hit('Searing Winds', a * mult(), 'fire', 'dot', targets=k,
                                                                 rune=True))
        if has('Fel Brand'):
            st['brand_until'] = sim.t + BRAND_SEC
            st['brand_hits'] = hits
        if has('Dancing Tempest'):
            sim.reduce_cooldown('Blade Dance', DANCE_CUT)

    def fade(sim, storm):
        if has('Eye in the Storm'):
            sim.reduce_cooldown('Eye Beam', EYE_CUT)
        if has('Fel Scar') and storm['struck']:
            hit('Fel Scar', ap * SCAR_AP * storm['struck'], 'fire', 'melee', targets=storm['struck'] if n > 1 else 1,
                rune_hit=True, landed=1.0)

    # ---- the kit ------------------------------------------------------------------------------------------------
    def demons_bite(sim):
        hit("Demon's Bite", (sim.normalized(speed=NORMALIZED_1H) + D.effect(BITE, 0)) * DH_STRIKE_SHARE, 'physical',
            'melee')
        sim.gain('rage', BITE_RAGE)

    def chaos_strike(sim):
        hit('Chaos Strike', sim.weapon() * D.effect(CHAOS, 0) / 100.0 * DH_STRIKE_SHARE, 'shadow', 'melee')

    def blade_dance(sim):
        for i, share in enumerate((0.2475, 0.2475, 0.2475, 0.742)):
            sim.at(0.25 * (i + 1), lambda s, a=share: hit('Blade Dance', ap * a * DANCE_SHARE, 'physical', 'melee',
                                                           targets=n))
        if has('Dancing Winds') and st['storms']:
            storm = st['storms'][-1]
            storm['until'] = min(storm['longest'], storm['until'] + DANCING_WINDS_SEC)    # twice its time at most
            strike(sim, storm)
        raise_storm(sim, False)
        if has('Twin Dance'):
            raise_storm(sim, False, TWIN_SEC)

    def immolation(sim):
        sim.gain('rage', IMMOLATION_RAGE)
        pulse = ap * D.coefficient(IMMOLATION_PULSE, 'ap')
        for i in range(7):
            sim.at(float(i), lambda s: hit('Immolation Aura', pulse, 'fire', 'spell', targets=n))

    def felblade(sim):
        hit('Felblade', ap * D.coefficient(FELBLADE, 'ap'), 'fire', 'melee')
        sim.gain('rage', FELBLADE_RAGE)

    def throw_glaive(sim):
        hit('Throw Glaive', ap * D.coefficient(GLAIVE, 'ap'), 'physical', 'ranged', targets=min(n, 2))

    def barrage(sim):
        sim.spend('rage', BARRAGE_RAGE)
        pulse = ap * D.coefficient(BARRAGE_PULSE, 'ap')

        def tick(s):
            if not s.has('rage', BARRAGE_DRAIN):
                return
            s.spend('rage', BARRAGE_DRAIN)
            hit('Fel Barrage', pulse, 'shadow', 'spell', targets=n)
        for i in range(1, BARRAGE_PULSES + 1):
            sim.at(0.25 * i, tick)

    def nova(sim):
        sim.spend('rage', NOVA_RAGE)
        hit('Chaos Nova', ap * D.coefficient(NOVA, 'ap'), 'shadow', 'melee', targets=n)

    def eye_beam(sim):
        sim.spend('rage', EYE_RAGE)
        sim.channel('Eye Beam', D.duration(EYE_BEAM), 10,
                    lambda s: hit('Eye Beam', D.effect(EYE_TICK, 0), 'shadow', 'spell', targets=n),
                    cooldown=D.cooldown(EYE_BEAM))
        if has('Eye of Chaos'):
            for storm in list(st['storms']):
                strike(sim, storm)
                storm['grown'] += EYE_OF_CHAOS_GROW
        raise_storm(sim, True)

    def meta(sim):
        st['meta_until'] = sim.t + META_SECONDS

    use_nova = n > 1

    def rotation(sim):
        if sim.ready('Metamorphosis'):
            return lambda: sim.use('Metamorphosis', meta, cooldown=D.cooldown(META), gcd=0)
        if sim.ready('Fel Barrage') and sim.has('rage', 60):
            return lambda: sim.use('Fel Barrage', barrage, cooldown=D.cooldown(BARRAGE))
        if rune and sim.ready('Eye Beam') and sim.has('rage', EYE_RAGE):
            return lambda: eye_beam(sim)
        if sim.ready('Blade Dance') and sim.has('rage', DANCE_RAGE):
            def dance():
                sim.spend('rage', DANCE_RAGE)
                sim.use('Blade Dance', blade_dance, cooldown=D.cooldown(DANCE))
            return dance
        if use_nova and sim.ready('Chaos Nova') and sim.has('rage', NOVA_RAGE):
            return lambda: sim.use('Chaos Nova', nova, cooldown=D.cooldown(NOVA))
        if sim.ready('Immolation Aura'):
            return lambda: sim.use('Immolation Aura', immolation, cooldown=D.cooldown(IMMOLATION))
        if sim.ready('Felblade'):
            return lambda: sim.use('Felblade', felblade, cooldown=D.cooldown(FELBLADE))
        if sim.ready('Throw Glaive'):
            return lambda: sim.use('Throw Glaive', throw_glaive, cooldown=D.cooldown(GLAIVE))
        if sim.has('rage', CHAOS_RAGE):
            def chaos():
                sim.spend('rage', CHAOS_RAGE)
                sim.use('Chaos Strike', chaos_strike)
            return chaos
        return lambda: sim.use("Demon's Bite", demons_bite)

    sim.run(rotation)
