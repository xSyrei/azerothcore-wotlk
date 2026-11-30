"""Rune of the Fel Barrage (80), NEW RUNE PROTOTYPE (rune-rework/80_FelBarrage.md): a ranged Demon Hunter's AoE rune,
fel artillery: thrown glaives hang over the enemy and fire.

Profile 'striker' (5,362 attack power, 23.27% crit, 16% haste, no spell power). The Hero fights from range: no auto
attacks, no Demon's Bite, so no Rage but the rune's.

The design (src/runes.cpp's Fel Barrage section has the same constants):
- Throw Glaive's cooldown is THROW_CD (9 sec: 6 sec off as it is thrown), and its glaive stays over its first target
  as a Fel Glaive for GLAIVE_SEC. The Hero has up to MOST at once (over one enemy or several: a stack each on it); a
  new one past MOST replaces the oldest.
- Every BOLT_EVERY each Fel Glaive fires a fel bolt down at its enemy: BOLT_AP of attack power as Shadow damage to it
  and BURST_SHARE of that to every other enemy within 6 yards (up to 4). A melee-class rune strike: melee crit,
  crits doubling, rune power. Each bolt gives the Hero 1 Rage.
- Eye Beam overcharges them: while the Hero channels it (2 sec), every Fel Glaive fires every OVERCHARGE_EVERY and is
  renewed to its full time. Fel Barrage (the capstone, an interaction) overcharges them too while it lasts.

The kit (no rune; the same Hero at range): Throw Glaive on cooldown (45% of attack power, Physical, its ricochet on a
second enemy), Fel Metamorphosis at the pull (20% more damage, 30 sec), Eye Beam when Rage allows (none at range
without the rune: the kit has no Rage). Fel Barrage only where an option needs it (a melee capstone: a ranged Hero
seldom has it).

Data: Throw Glaive 90111 (spell_bonus_data 0.45 of attack power, 9 sec), Eye Beam 90105 (30 Rage, 30 sec, 2 sec: 10
ticks of 90106, 130 flat each, no attack power share), Fel Barrage 90121 (90 sec, 10 Rage, 12 pulses of 15% within 8
yards of the Hero, 5 Rage each: out of reach at range), Fel Rush 90103 (10 sec; 90104 157 flat), Vengeful Retreat
90109 (25 sec), Fel Metamorphosis 90116 (180 sec).

Approximations:
- Expected values; the throw flies 1 sec (25 yards); bolts land at once.
- Pack: 5 enemies within 6 yards of each other (every burst reaches all); Eye Beam's lane crosses EYE_LANE of them.
- Throw Glaive is physical: the enemy's armor (3,750) applies; bolts are Shadow.
"""

import data as D
from profiles import MELEE as STRIKER  # noqa: F401  (the forced profile; this module plays sim.p)

RUNE, NAME, ROLE, PROFILE = 80, 'Fel Barrage', 'damage', 'striker'
SLOTS = [
    ['Lingering Glaives', 'Glaive Legion', 'Ricochet Glaives', 'Demonic Glaives', 'Vengeful Glaives'],
    ['Fel Bombardment', 'Searing Bolts', 'Focused Fire', 'Volatile Glaives', 'Searing Gaze'],
    ['Lasting Overcharge', 'Chaos Gaze', 'Barrage Glaives', 'Momentum', 'Burning Gaze'],
]

# ---- the core -------------------------------------------------------------------------------------------------
THROW_CD, GLAIVE_SEC, MOST = 3.0, 8.0, 4
BOLT_EVERY, BOLT_AP, BURST_SHARE, BURST_OTHERS = 1.0, 0.043, 0.5, 4
BOLT_RAGE = 1.0
OVERCHARGE_EVERY = 0.25
# ---- slot 1: Glaives ------------------------------------------------------------------------------------------
LINGERING_SEC = 10.0
LEGION_CD = 2.5                              # Throw Glaive's cooldown 2.5 sec (not 3)
DEMONIC_FASTER = 2.0                         # during Metamorphosis: twice as fast
RICOCHET_MOST = 5                            # Ricochet Glaives: up to 5
VENGEFUL_GLAIVES = 2                         # Vengeful Retreat leaves 2 over the Hero's target
# ---- slot 2: Barrage ------------------------------------------------------------------------------------------
BOMBARD_SHARE = 0.75                         # the others take 75% of the bolt (not 50%)
SEARING_SHARE, SEARING_SEC = 0.25, 4.0       # the bolt's enemy burns for 25% of it over 4 sec
FOCUSED_MORE = 1.3                           # an enemy alone (none other within 6 yards)
VOLATILE_AP = 0.15                           # a Fel Glaive ending: every enemy within 8 yards
GAZE_AP = 0.08                               # Eye Beam's ticks: 8% of attack power more
# ---- slot 3: Overcharge ---------------------------------------------------------------------------------------
LASTING_SEC = 2.0                            # the overcharge lasts 2 sec past the channel
CHAOS_GAZE_CD = 20.0
BARRAGE_GLAIVES = 3                          # Fel Barrage throws 3 Fel Glaives (at up to 3 enemies)
MOMENTUM_MORE, MOMENTUM_SEC = 1.3, 5.0       # after Fel Rush: the bolts 30% more for 5 sec
BURNING_MORE, BURNING_SEC = 1.2, 8.0         # Eye Beam's enemies take 20% more from the glaives for 8 sec

META_MORE = 1.2
EYE_LANE = 3                                 # of a pack of 5
TRAVEL = 1.0
GLAIVE, EYE_BEAM, EYE_TICK, BARRAGE, BARRAGE_PULSE = 90111, 90105, 90106, 90121, 90122
FEL_RUSH, RUSH_HIT, RETREAT, META = 90103, 90104, 90109, 90116
EYE_RAGE = D.row(EYE_BEAM)[D.F['ManaCost']] / 10.0
BARRAGE_RAGE, BARRAGE_DRAIN, BARRAGE_PULSES = D.row(BARRAGE)[D.F['ManaCost']] / 10.0, 5.0, 12


def simulate(sim, picks):
    p = sim.p
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    n = sim.target.count
    ap = p.attack_power
    st = {'meta_until': -1.0, 'over_until': -1.0, 'momentum_until': -1.0, 'burning_until': -1.0, 'barrage': -1.0}
    glaives = []                                         # each: its end (sim time)
    sim.resource('rage', 0, 100, 0)
    most = RICOCHET_MOST if has('Ricochet Glaives') else MOST
    glaive_sec = LINGERING_SEC if has('Lingering Glaives') else GLAIVE_SEC
    throw_cd = (LEGION_CD if has('Glaive Legion') else THROW_CD) if rune else D.cooldown(GLAIVE)
    eye_cd = CHAOS_GAZE_CD if has('Chaos Gaze') else D.cooldown(EYE_BEAM)
    barrage_known = has('Barrage Glaives')

    def mult():
        return META_MORE if st['meta_until'] > sim.t + 1e-9 else 1.0

    def up():
        return [g for g in glaives if g > sim.t + 1e-9]

    def add_glaive(count=1):
        for _ in range(count):
            live = sorted(up())
            if len(live) >= most:
                live.pop(0)
            live.append(sim.t + glaive_sec)
            if has('Volatile Glaives'):
                end = live[-1]
                sim.at(glaive_sec, lambda s, e=end: volatile(s, e))
            glaives[:] = live

    def volatile(s, end):
        # Only a glaive that ran its course (not replaced, not renewed).
        if any(abs(g - end) < 1e-6 for g in glaives) and end <= s.t + 1e-6:
            s.hit('Volatile Glaive', ap * VOLATILE_AP * mult(), 'shadow', 'melee', targets=n, rune=True, landed=1.0)

    def bolt(s):
        more = mult()
        if st['momentum_until'] > s.t + 1e-9:
            more *= MOMENTUM_MORE
        if st['burning_until'] > s.t + 1e-9:
            more *= BURNING_MORE
        amount = ap * BOLT_AP * more
        main = amount * (FOCUSED_MORE if has('Focused Fire') and n == 1 else 1.0)
        if has('Searing Bolts'):
            main *= 1.0 + SEARING_SHARE          # its burn: the same share, later (expected)
        s.hit('Fel Glaive', main, 'shadow', 'melee', rune=True, landed=1.0)
        if n > 1:
            share = BOMBARD_SHARE if has('Fel Bombardment') else BURST_SHARE
            s.hit('Fel Glaive (burst)', amount * share, 'shadow', 'melee', targets=min(BURST_OTHERS, n - 1),
                  rune=True, landed=1.0)
        s.gain('rage', BOLT_RAGE)

    def fire_every():
        if st['over_until'] > sim.t + 1e-9:
            return OVERCHARGE_EVERY
        if has('Demonic Glaives') and st['meta_until'] > sim.t + 1e-9:
            return BOLT_EVERY / DEMONIC_FASTER
        return BOLT_EVERY

    # One clock for the glaives: each live one fires at the current pace.
    def glaive_clock(s):
        for _ in up():
            bolt(s)
        s.at(fire_every(), glaive_clock)
    if rune:
        sim.at(BOLT_EVERY, glaive_clock)

    def throw(s):
        s.hit('Throw Glaive', ap * D.coefficient(GLAIVE, 'ap') * mult(), 'physical', 'ranged', targets=min(n, 2))
        if rune:
            add_glaive(2 if has('Ricochet Glaives') and n > 1 else 1)

    def overcharge(seconds):
        st['over_until'] = max(st['over_until'], sim.t + seconds)
        glaives[:] = [sim.t + glaive_sec for _ in up()]
        if has('Volatile Glaives'):
            sim.at(glaive_sec, lambda s, e=sim.t + glaive_sec: volatile(s, e))

    def eye_beam():
        sim.spend('rage', EYE_RAGE)
        lane = min(n, EYE_LANE)
        tick = D.effect(EYE_TICK, 0) + (ap * GAZE_AP if has('Searing Gaze') else 0.0)
        sim.channel('Eye Beam', D.duration(EYE_BEAM), 10,
                    lambda s: s.hit('Eye Beam', tick * mult(), 'shadow', 'spell', targets=lane), cooldown=eye_cd)
        if rune:
            overcharge(sim.hasted(D.duration(EYE_BEAM)) + (LASTING_SEC if has('Lasting Overcharge') else 0.0))
            if has('Burning Gaze'):
                st['burning_until'] = sim.t + BURNING_SEC

    def barrage():
        sim.spend('rage', BARRAGE_RAGE)
        if has('Barrage Glaives'):
            add_glaive(BARRAGE_GLAIVES)
        st['barrage'] = sim.t + 3.0
        overcharge(3.0)
        sim.busy_until = sim.t + sim.gcd()
        sim.start_cooldown('Fel Barrage', D.cooldown(BARRAGE))
        sim.counts['Fel Barrage'] += 1

    def meta(s):
        st['meta_until'] = s.t + D.duration(META)

    def rotation(sim):
        if sim.ready('Metamorphosis'):
            return lambda: sim.use('Metamorphosis', meta, cooldown=D.cooldown(META), gcd=0)
        if barrage_known and sim.ready('Fel Barrage') and sim.has('rage', BARRAGE_RAGE) and up():
            return barrage
        if sim.ready('Throw Glaive'):
            return lambda: sim.use('Throw Glaive', lambda s: s.at(TRAVEL, throw), cooldown=throw_cd)
        if sim.ready('Eye Beam') and sim.has('rage', EYE_RAGE) and (not rune or len(up()) >= min(most, 3)):
            return eye_beam
        if has('Vengeful Glaives') and sim.ready('Vengeful Retreat'):
            return lambda: sim.use('Vengeful Retreat', lambda s: add_glaive(VENGEFUL_GLAIVES),
                                   cooldown=D.cooldown(RETREAT))
        if has('Momentum') and sim.ready('Fel Rush'):
            def rush(s):
                s.hit('Fel Rush', D.effect(RUSH_HIT, 0) * mult(), 'shadow', 'spell', targets=n)
                st['momentum_until'] = s.t + MOMENTUM_SEC
            return lambda: sim.use('Fel Rush', rush, cooldown=D.cooldown(FEL_RUSH))
        return None

    sim.run(rotation)
    return sim
