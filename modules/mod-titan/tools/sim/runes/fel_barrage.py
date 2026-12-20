"""Rune of the Fel Barrage (80), v2: a melee Havoc Demon Hunter's rune. Chaos Strike and Blade Dance hang Fel
Glaives over the enemies they hit; the glaives rain fel bolts; Eye Beam overcharges them.

The Hero and the kit are runes/returning_glaive.py's (two 2.6 sec weapons, Rage from autos, Demon's Bite, Chaos
Strike, Blade Dance, Throw Glaive, Immolation Aura, Felblade, the Fel Barrage ability, Metamorphosis, Chaos Nova),
imported from there; the baseline is that kit alone (no Eye Beam: its ticks are 130 flat, worth less than a Chaos
Strike).

The rune (src/runes.cpp, the Fel Barrage section, FEL_* and the option constants):
- Chaos Strike hangs a Fel Glaive over every enemy it hits, Blade Dance over every enemy its last strike hits. Up to
  MOST over each enemy for GLAIVE_SEC, each new one renewing them all (FelGlaiveHit, AddFelGlaive).
- Every BOLT_EVERY each enemy's glaives drop their bolts on it: BOLT_AP of attack power as Shadow a glaive, a
  melee-class rune strike (FelBolt). 1 Rage a glaive's bolt, RAGE_MOST a volley at most (FelGlaiveTick).
- Eye Beam overcharges them: a volley every OVERCHARGE_EVERY while the channel lasts (2 sec), every enemy's renewed.

Approximations:
- Expected values. A pack is 5 enemies within 8 yards of each other: Blade Dance and Chaos Nova reach all, Eye
  Beam's lane crosses EYE_LANE of them. The others are one symmetric group (each the same count and end); Ricochet
  Glaives' extra glaive is spread over them as an expected value. Cleave talents (Chaos Cleave, Sweeping Strikes,
  Blade Flurry) are not modelled: the Hero has none.
- Burning Gaze's 20% on every enemy (its lane's are most of a pack).
"""

import data as D
from runes import returning_glaive as RG

RUNE, NAME, ROLE, PROFILE = 80, 'Fel Barrage', 'damage', 'striker'
SLOTS = [
    ['Lingering Glaives', 'Glaive Legion', 'Ricochet Glaives', 'Glaive Storm', 'Splitting Glaive'],
    ['Fel Bombardment', 'Searing Bolts', 'Focused Fire', 'Volatile Glaives', 'Searing Gaze'],
    ['Lasting Overcharge', 'Chaos Gaze', 'Gaze Glaives', 'Overcharged Afterglow', 'Burning Gaze'],
]

# ---- the core (runes.cpp FEL_GLAIVES_MOST, FEL_GLAIVE_MS, FEL_BOLT_MS, FEL_OVERCHARGED_MS, FEL_BOLT_AP) -----------
MOST, GLAIVE_SEC, BOLT_EVERY, OVERCHARGE_EVERY, BOLT_AP = 4, 8.0, 1.0, 0.25, 0.032
BOLT_RAGE, RAGE_MOST = 1.0, 4
# ---- slot 1: Glaives ------------------------------------------------------------------------------------------
LINGERING_SEC = 10.0                         # LINGERING_GLAIVE_MS
LEGION_GLAIVES = 2                           # Chaos Strike 2 over its target
STORM_AT, STORM_EVERY = 4, 0.75              # an enemy under 4: a volley every 0.75 sec
SPLITTING_GLAIVES = 2                        # Blade Dance 2 over each enemy
# ---- slot 2: Barrage ------------------------------------------------------------------------------------------
BOMBARD_AT, BOMBARD_MORE = 3, 1.25           # 25% more while 3 or more enemies carry glaives
SEARING_SHARE = 0.25                         # the bolt's enemy burns for 25% of it over 4 sec
FOCUSED_MORE = 1.3                           # an enemy alone (none other within 6 yards)
VOLATILE_AP = 0.08                           # an enemy's glaives ending: 8% a glaive to every enemy within 8 yards
GAZE_AP = 0.08                               # Eye Beam's ticks: 8% of attack power more
# ---- slot 3: Overcharge ---------------------------------------------------------------------------------------
LASTING_SEC = 2.0
CHAOS_GAZE_CD = 20.0
AFTERGLOW_MORE, AFTERGLOW_SEC = 1.3, 5.0
BURNING_MORE, BURNING_SEC = 1.2, 8.0

EYE_LANE = 3                                 # of a pack of 5
EYE_BEAM, EYE_TICK = 90105, 90106
EYE_RAGE = D.row(EYE_BEAM)[D.F['ManaCost']] / 10.0
EYE_AT = 3                                   # Eye Beam once the target carries 3 or more glaives


def simulate(sim, picks):
    sim.p = RG.HAVOC
    p = sim.p
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    st = sim.state
    n = sim.target.count
    ap = p.attack_power
    st.update(meta_until=-1.0, over_until=-1.0, afterglow_until=-1.0, burning_until=-1.0)
    sim.resource('rage', 0, 100, 0)
    glaive_sec = LINGERING_SEC if has('Lingering Glaives') else GLAIVE_SEC
    eye_cd = CHAOS_GAZE_CD if has('Chaos Gaze') else D.cooldown(EYE_BEAM)
    # The glaives: the target's and each other enemy's (one symmetric group): count, end, volley clock.
    groups = {'target': {'count': 0.0, 'until': -1.0, 'clock': 0.0, 'size': 1},
              'others': {'count': 0.0, 'until': -1.0, 'clock': 0.0, 'size': n - 1}}

    def mult():
        return RG.META_MORE if st['meta_until'] > sim.t + 1e-9 else 1.0

    def hit(source, amount, school, kind, targets=1, rune_hit=False):
        return sim.hit(source, amount * mult(), school, kind, targets=targets, rune=rune_hit)

    def live(g):
        return g['size'] > 0 and g['count'] > 1e-9 and g['until'] > sim.t + 1e-9

    def ended(g):
        if has('Volatile Glaives') and g['count'] > 1e-9:
            hit('Volatile Glaive', ap * VOLATILE_AP * g['count'], 'shadow', 'melee', targets=n * g['size'],
                rune_hit=True)
        g['count'] = 0.0

    def add(name, count=1.0, renew=True):
        # renew False: a glaive over one of the group (Ricochet's), its count spread, the others' ends kept.
        g = groups[name]
        if g['size'] <= 0:
            return
        if not live(g):
            g['count'] = 0.0
            renew = True
        g['count'] = min(float(MOST), g['count'] + count)
        if renew:
            g['until'] = sim.t + glaive_sec

    # ---- the glaives' clock ----------------------------------------------------------------------------------
    def tick(s):
        step = 0.05
        over = st['over_until'] > s.t + 1e-9
        carrying = sum(g['size'] for g in groups.values() if live(g))
        rage = 0.0
        for g in groups.values():
            if g['size'] <= 0:
                continue
            if g['count'] > 1e-9 and g['until'] <= s.t + 1e-9:
                ended(g)
            if not live(g):
                g['clock'] = 0.0
                continue
            period = OVERCHARGE_EVERY if over else (STORM_EVERY if has('Glaive Storm') and g['count'] >= STORM_AT
                                                    else BOLT_EVERY)
            g['clock'] += step
            if g['clock'] + 1e-9 < period:
                continue
            g['clock'] = 0.0
            more = 1.0
            if st['afterglow_until'] > s.t + 1e-9:
                more *= AFTERGLOW_MORE
            if st['burning_until'] > s.t + 1e-9:
                more *= BURNING_MORE
            if has('Fel Bombardment') and carrying >= BOMBARD_AT:
                more *= BOMBARD_MORE
            if has('Focused Fire') and n == 1:
                more *= FOCUSED_MORE
            if has('Searing Bolts'):
                more *= 1.0 + SEARING_SHARE                 # its burn: the same share, later (expected)
            hit('Fel Glaive', ap * BOLT_AP * g['count'] * more, 'shadow', 'melee', targets=g['size'], rune_hit=True)
            rage += BOLT_RAGE * g['count'] * g['size']
        if rage:
            sim.gain('rage', min(rage, RAGE_MOST))
        if over is False and 0 < st['over_until'] <= s.t + 1e-9 and st.get('over_open'):
            st['over_open'] = False
            if has('Overcharged Afterglow'):
                st['afterglow_until'] = s.t + AFTERGLOW_SEC
        s.at(step, tick)
    if rune:
        sim.at(0.05, tick)

    # ---- autos and their Rage (returning_glaive.py's) --------------------------------------------------------
    conversion = 0.0091107836 * p.level * p.level + 3.225598133 * p.level + 4.2652911

    def swing(sim, hand):
        share = 0.5 if hand == 'off' else 1.0
        dealt = hit('Auto attack', sim.weapon(hand) * share, 'physical', 'auto')
        landed = sim.melee_land(False)
        factor = RG.SPEED * (1.75 if hand == 'off' else 3.5) * (1 + p.melee_crit)
        if landed:
            per = dealt / landed
            sim.gain('rage', landed * min((per / conversion * 7.5 + factor) / 2.0, per / conversion * 15.0))
        haste = 1.0 + (RG.META_HASTE if st['meta_until'] > sim.t else 0.0)
        sim.at(sim.hasted(RG.SPEED) / haste, swing, hand)

    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- the kit -------------------------------------------------------------------------------------------------
    def demons_bite(sim):
        hit("Demon's Bite", (sim.normalized(speed=RG.NORMALIZED_1H) + D.effect(RG.BITE, 0)) * RG.DH_STRIKE_SHARE,
            'physical', 'melee')
        sim.gain('rage', RG.BITE_RAGE)

    def chaos_strike(sim):
        hit('Chaos Strike', sim.weapon() * D.effect(RG.CHAOS, 0) / 100.0 * RG.DH_STRIKE_SHARE, 'shadow', 'melee')
        if rune:
            add('target', LEGION_GLAIVES if has('Glaive Legion') else 1)
            if has('Ricochet Glaives') and n > 1:
                add('others', 1.0 / (n - 1), renew=False)

    def blade_dance(sim):
        for i, share in enumerate((0.2475, 0.2475, 0.2475, 0.742)):
            sim.at(0.25 * (i + 1), lambda s, a=share: hit('Blade Dance', ap * a * RG.DANCE_SHARE, 'physical',
                                                           'melee', targets=n))
        if rune:
            k = SPLITTING_GLAIVES if has('Splitting Glaive') else 1
            sim.at(1.0, lambda s: (add('target', k), add('others', k)))

    def throw_glaive(sim):
        hit('Throw Glaive', ap * D.coefficient(RG.GLAIVE, 'ap'), 'physical', 'ranged', targets=min(n, 2))

    def immolation(sim):
        sim.gain('rage', RG.IMMOLATION_RAGE)
        pulse = ap * D.coefficient(RG.IMMOLATION_PULSE, 'ap')
        for i in range(7):
            sim.at(float(i), lambda s: hit('Immolation Aura', pulse, 'fire', 'spell', targets=n))

    def felblade(sim):
        hit('Felblade', ap * D.coefficient(RG.FELBLADE, 'ap'), 'fire', 'melee')
        sim.gain('rage', RG.FELBLADE_RAGE)

    def barrage(sim):
        sim.spend('rage', RG.BARRAGE_RAGE)
        pulse = ap * D.coefficient(RG.BARRAGE_PULSE, 'ap')

        def pulse_tick(s):
            if not s.has('rage', RG.BARRAGE_DRAIN):
                return
            s.spend('rage', RG.BARRAGE_DRAIN)
            hit('Fel Barrage', pulse, 'shadow', 'spell', targets=n)
        for i in range(1, RG.BARRAGE_PULSES + 1):
            sim.at(0.25 * i, pulse_tick)

    def nova(sim):
        sim.spend('rage', RG.NOVA_RAGE)
        hit('Chaos Nova', ap * D.coefficient(RG.NOVA, 'ap'), 'shadow', 'melee', targets=n)

    def meta(sim):
        st['meta_until'] = sim.t + RG.META_SECONDS

    def eye_beam():
        sim.spend('rage', EYE_RAGE)
        lane = min(n, EYE_LANE)
        tick_damage = D.effect(EYE_TICK, 0) + (ap * GAZE_AP if has('Searing Gaze') else 0.0)
        sim.channel('Eye Beam', D.duration(EYE_BEAM), 10,
                    lambda s: hit('Eye Beam', tick_damage, 'shadow', 'spell', targets=lane), cooldown=eye_cd)
        seconds = sim.hasted(D.duration(EYE_BEAM)) + (LASTING_SEC if has('Lasting Overcharge') else 0.0)
        st['over_until'] = max(st['over_until'], sim.t + seconds)
        st['over_open'] = True
        for g in groups.values():
            if live(g):
                g['until'] = max(g['until'], sim.t + glaive_sec)
        if has('Gaze Glaives'):
            add('target')
            if n > 1:
                add('others', (lane - 1) / (n - 1))
        if has('Burning Gaze'):
            st['burning_until'] = sim.t + BURNING_SEC

    # ---- the rotation ------------------------------------------------------------------------------------------
    use_nova = n > 1

    def rotation(sim):
        if sim.ready('Metamorphosis'):
            return lambda: sim.use('Metamorphosis', meta, cooldown=D.cooldown(RG.META), gcd=0)
        if sim.ready('Fel Barrage') and sim.has('rage', 60):
            return lambda: sim.use('Fel Barrage', barrage, cooldown=D.cooldown(RG.BARRAGE))
        if rune and sim.ready('Eye Beam') and sim.has('rage', EYE_RAGE) and groups['target']['count'] >= EYE_AT \
                and live(groups['target']):
            return eye_beam
        if sim.ready('Blade Dance') and sim.has('rage', RG.DANCE_RAGE):
            def dance():
                sim.spend('rage', RG.DANCE_RAGE)
                sim.use('Blade Dance', blade_dance, cooldown=D.cooldown(RG.DANCE))
            return dance
        if sim.ready('Throw Glaive'):
            return lambda: sim.use('Throw Glaive', throw_glaive, cooldown=D.cooldown(RG.GLAIVE))
        if use_nova and sim.ready('Chaos Nova') and sim.has('rage', RG.NOVA_RAGE):
            return lambda: sim.use('Chaos Nova', nova, cooldown=D.cooldown(RG.NOVA))
        if sim.ready('Immolation Aura'):
            return lambda: sim.use('Immolation Aura', immolation, cooldown=D.cooldown(RG.IMMOLATION))
        if sim.ready('Felblade'):
            return lambda: sim.use('Felblade', felblade, cooldown=D.cooldown(RG.FELBLADE))
        if sim.has('rage', RG.CHAOS_RAGE):
            def chaos():
                sim.spend('rage', RG.CHAOS_RAGE)
                sim.use('Chaos Strike', chaos_strike)
            return chaos
        return lambda: sim.use("Demon's Bite", demons_bite)

    sim.run(rotation)
    return sim
