"""Rune of Howling North (50), damage: src/runes.cpp FrostBlade, LooseBlade, NorthHit, NorthHorn, NorthStrikeDamage,
NorthTick (runes.cpp:5647-5876; constants at runes.cpp:1162-1197) and its hooks (runes.cpp:13447-13452, 13586).

Dixecups (two-hander, 1028 attack power, 1797 spell power) plays a Frost Death Knight's kit at 60: six runes (two
each of Blood, Frost and Unholy, each back 10 sec after it is spent), Runic Power as Rage (hero_resources.cpp:237-240:
the runes' gains, SpellRuneCost.dbc's, give Rage: 15 a two-rune strike, 10 a one-rune one; Frost Strike costs 40),
Rage from auto attacks (Unit::RewardRage). Icy Touch and Plague Strike keep the diseases up; Howling Blast
(Frost + Unholy, 8 sec); Obliterate (Frost + Unholy; it consumes the diseases: no Annihilation); Blood Strike on the
Blood runes; Frost Strike with the Rage; Horn of Winter on cooldown (Rage). The baseline casts Howling Blast only on
the pack (Obliterate is the better use of a Frost and Unholy pair on one enemy). With the rune, Howling Blast whenever
its blades are spent (or its mark is running out), Chains of Ice (a spare Frost rune) on a marked enemy.

Approximations:
- The pack stands clumped about the target: Howling Blast marks all 5; a blade's pierce (a line 2 yards either side,
  beyond the target) finds 2 of the other 4 (Icy Touch's one: 1; Winter's Reach's four: 2); Plaguewind's 8 yards and
  the field's 6 reach them.
- Shattering Cold (Hungering Cold's freeze) and Decaying Ice (Death and Decay's ground) need abilities outside this
  kit: nothing. Winter's Mending (Death Strike's heal) and Northern Endurance's speed are not damage (its next Frost
  Strike's 10% is).
- Rimeblade's three blades each take Icy Touch's charge and Horn of the North's strike (both are spent only by the
  last, runes.cpp:5700, 5714-5715): as the code does.
- Icy Wound's dot (AddDot: what is left kept, up to twice a fresh one, 6 sec, a tick a second).
- Weapon strikes: (normalized weapon + the effect's bonus) x its weapon percent; Obliterate and Blood Strike 12.5%
  more a disease (half their effect 2). The players' 1.3x (rune_power.cpp) is not in the engine.
"""

import math

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 50, 'Howling North', 'damage', 'dixecups'
SLOTS = [
    ['Glacial Edge', 'Rimeblade', "Winter's Reach", 'Shattering Cold', 'Plaguewind'],
    ['Sharpened Wind', 'Frozen Ground', "Winter's Return", 'Horn of the North', 'Decaying Ice'],
    ['Northern Endurance', 'Icy Wound', 'Cold Recovery', "Winter's Mending", 'Glacial Flow'],
]

NORTHWIND_S, NORTH_FIELD_S, NORTH_FOLLOW_S, NORTH_DOT_S = 18.0, 4.0, 6.0, 6.0   # runes.cpp:1175
BLADE_EVERY, RIMEBLADE_SPACING, NORTH_BLADES = 1.5, 0.3, 2                     # runes.cpp:1176-1177
OBLITERATE_BLADE_AP, FROST_STRIKE_BLADE_AP, NORTH_ICY = 0.6, 0.35, 1.2         # runes.cpp:1178
NORTH_PIERCE_SHARE, NORTH_FOLLOW_AP, NORTH_FIELD_POWER = 0.5, 0.15, 0.1        # runes.cpp:1179-1180
NORTHWIND_TARGETS, NORTH_FIELD_TARGETS = 5, 3                                  # runes.cpp:1182
GLACIAL_EDGE, RIMEBLADE_SHARE, RIMEBLADES = 1.4, 0.4, 3                        # runes.cpp:1193, 1199
PLAGUEWIND_SHARE, SHARPENED_WIND, FROZEN_GROUND_MORE = 0.5, 1.35, 1.5          # runes.cpp:1194-1195
WINTERS_RETURN_AP, HORN_OF_THE_NORTH_AP = 0.25, 0.25                           # runes.cpp:1195-1196
ENDURANCE_STRIKE, ICY_WOUND_SHARE, GLACIAL_FLOW = 1.1, 0.3, 1.2                # runes.cpp:1196-1197
WINTERS_REACH_TARGETS, COLD_RECOVERY, COLD_RECOVERY_EVERY = 4, 1.0, 8.0         # runes.cpp:1199-1201
PIERCED_ICY, PIERCED_REACH = 1, 2                                              # of the pack (approximation)

HOWLING_BLAST, OBLITERATE, FROST_STRIKE = D.rank_at(49184), D.rank_at(49020), D.rank_at(49143)
ICY_TOUCH, PLAGUE_STRIKE, BLOOD_STRIKE = D.rank_at(45477), D.rank_at(45462), D.rank_at(45902)
CHAINS_OF_ICE, HORN_OF_WINTER = D.rank_at(45524), D.rank_at(57330)
FROST_FEVER, BLOOD_PLAGUE = 55095, 55078
RUNE_CD = 10.0
# SpellRuneCost.dbc's runic power (Rage here) a cast gives, in whole points.
GAIN = {'Obliterate': 15, 'Howling Blast': 15, 'Icy Touch': 10, 'Plague Strike': 10, 'Blood Strike': 10,
        'Chains of Ice': 10, 'Horn of Winter': 10}
COST = {'Obliterate': 'FU', 'Howling Blast': 'FU', 'Icy Touch': 'F', 'Plague Strike': 'U', 'Blood Strike': 'B',
        'Chains of Ice': 'F', 'Horn of Winter': ''}
FROST_STRIKE_RAGE = D.row(FROST_STRIKE)[42] / 10.0                             # 400 tenths


def _play(sim, picks, eager):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap, sp = p.attack_power, p.spell_power
    st = sim.state
    st.update(runes={'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, ff=-1.0, bp=-1.0, blades=0, blade_at=-99.0,
              marked=-1.0, icy=False, field=False, horn=False, follow=-1.0, more=1.0, more_until=-1.0,
              cold_at=-99.0, wound_tick=0.0, wound_until=-1.0)
    sim.resource('rage', 0, 100, 0)

    # ---- runes -----------------------------------------------------------------------------------------------
    def rune_ready(kind):
        return any(t <= sim.t + 1e-9 for t in st['runes'][kind])

    def can(name):
        return all(rune_ready(k) for k in COST[name])

    def pay(name):
        for k in COST[name]:
            times = st['runes'][k]
            i = min(range(2), key=lambda j: times[j])
            times[i] = sim.t + RUNE_CD
        sim.gain('rage', GAIN.get(name, 0))

    def cast(name, fn, cooldown=0.0):
        pay(name)
        return sim.use(name, fn, cooldown=cooldown)

    # ---- the kit -----------------------------------------------------------------------------------------------
    def diseases():
        return (sim.t < st['ff']) + (sim.t < st['bp'])

    def weapon_strike(spell_id):
        return (sim.normalized() + D.effect(spell_id, 0)) * D.effect(spell_id, 1) / 100.0

    def disease_ticks(name, spell_id, until):
        period = D.amplitude(spell_id, 0) / 1000.0
        tick = D.effect(spell_id, 0) + D.coefficient(spell_id, 'ap_dot') * ap
        school = 'frost' if spell_id == FROST_FEVER else 'shadow'
        key = 'ff' if spell_id == FROST_FEVER else 'bp'

        def land(sim):
            if abs(st[key] - until) < 1e-6 and sim.t <= until + 1e-6:
                sim.hit(name, tick, school, 'dot')
        for i in range(1, int(D.duration(spell_id) / period + 1e-6) + 1):
            sim.at(period * i, land)

    def marked():
        return rune and sim.t < st['marked']

    def icy_touch(sim):
        sim.hit('Icy Touch', D.effect(ICY_TOUCH, 0) + D.coefficient(ICY_TOUCH, 'ap') * ap, 'frost', 'spell')
        st['ff'] = sim.t + D.duration(FROST_FEVER)
        disease_ticks('Frost Fever', FROST_FEVER, st['ff'])
        if marked():
            st['icy'] = True

    def plague_strike(sim):
        sim.hit('Plague Strike', weapon_strike(PLAGUE_STRIKE), 'physical', 'melee')
        st['bp'] = sim.t + D.duration(BLOOD_PLAGUE)
        disease_ticks('Blood Plague', BLOOD_PLAGUE, st['bp'])

    def howling_blast(sim):
        sim.hit('Howling Blast', D.effect(HOWLING_BLAST, 1) + D.coefficient(HOWLING_BLAST, 'ap') * ap, 'frost',
                'spell', targets=n)
        if rune:
            st['marked'] = sim.t + NORTHWIND_S                 # every enemy it hits (up to 5: the pack's 5)
            st['blades'] = NORTH_BLADES

    def obliterate(sim):
        sim.hit('Obliterate', weapon_strike(OBLITERATE) * (1 + D.effect(OBLITERATE, 2) / 200.0 * diseases()),
                'physical', 'melee')
        st['ff'] = st['bp'] = -1.0                              # consumed (no Annihilation)
        if rune:
            loose(sim, OBLITERATE_BLADE_AP)

    def blood_strike(sim):
        sim.hit('Blood Strike', weapon_strike(BLOOD_STRIKE) * (1 + D.effect(BLOOD_STRIKE, 2) / 200.0 * diseases()),
                'physical', 'melee')

    def frost_strike(sim):
        more = 1.0
        if rune and st['more_until'] > 0:
            if sim.t < st['more_until']:
                more = st['more']
            st['more_until'] = -1.0
        sim.hit('Frost Strike', weapon_strike(FROST_STRIKE) * more, 'frost', 'melee')
        if not rune:
            return
        if sim.t < st['follow']:
            st['follow'] = -1.0
            follow = WINTERS_RETURN_AP if pick(1, "Winter's Return") else NORTH_FOLLOW_AP
            sim.hit('Howling North (follow-up)', ap * follow, 'frost', 'spell', landed=1.0, rune=True)
        loose(sim, FROST_STRIKE_BLADE_AP)

    def chains(sim):
        if marked():
            st['field'] = True

    def horn(sim):
        if pick(1, 'Horn of the North'):
            st['horn'] = True

    # ---- the blades --------------------------------------------------------------------------------------------
    def loose(sim, power):
        if not st['blades'] or not marked() or sim.t - st['blade_at'] < BLADE_EVERY - 1e-9:
            return
        st['blades'] -= 1
        st['blade_at'] = sim.t
        if not pick(0, 'Rimeblade'):
            blade(sim, power, True)
            return
        for i in range(RIMEBLADES):
            sim.at(i * RIMEBLADE_SPACING, lambda s, last=(i + 1 == RIMEBLADES): blade(s, power * RIMEBLADE_SHARE,
                                                                                    last))

    def blade(sim, power, last):
        amount = ap * power
        if pick(0, 'Glacial Edge'):
            amount *= GLACIAL_EDGE
        icy = st['icy']
        if icy:
            amount *= SHARPENED_WIND if pick(1, 'Sharpened Wind') else NORTH_ICY
        sim.hit('Frost Blade', amount, 'frost', 'spell', landed=1.0, rune=True)
        pierces = PIERCED_REACH if pick(0, "Winter's Reach") else PIERCED_ICY if icy else 0
        if pierces and n > 1:
            sim.hit('Frost Blade (pierce)', amount * NORTH_PIERCE_SHARE, 'frost', 'spell',
                    targets=min(n - 1, pierces), landed=1.0, rune=True)
        if pick(0, 'Plaguewind') and sim.t < st['bp'] and n > 1:
            sim.hit('Plaguewind', amount * PLAGUEWIND_SHARE, 'frost', 'spell', landed=1.0, rune=True)
        if st['horn']:
            sim.hit('Horn of the North', ap * HORN_OF_THE_NORTH_AP, 'frost', 'spell', landed=1.0, rune=True)
        if pick(2, 'Icy Wound'):
            add_wound(sim, amount * ICY_WOUND_SHARE)
        if not last:
            return
        st['icy'] = st['horn'] = False
        if st['field']:
            st['field'] = False
            tick = sp * NORTH_FIELD_POWER * (FROZEN_GROUND_MORE if pick(1, 'Frozen Ground') else 1.0)
            for i in range(1, int(NORTH_FIELD_S) + 1):
                sim.at(float(i), lambda s: s.hit('Northern Field', tick, 'frost', 'spell',
                                                 targets=min(n, NORTH_FIELD_TARGETS), landed=1.0, rune=True))
        st['follow'] = sim.t + NORTH_FOLLOW_S
        more = 1.0
        if pick(2, 'Northern Endurance'):
            more *= ENDURANCE_STRIKE
        if pick(2, 'Glacial Flow') and sim.t < st['ff']:
            more *= GLACIAL_FLOW
        st['more'] = more
        st['more_until'] = sim.t + NORTH_FOLLOW_S if more > 1.0 else -1.0
        if pick(2, 'Cold Recovery') and sim.t - st['cold_at'] >= COLD_RECOVERY_EVERY - 1e-9:
            st['cold_at'] = sim.t
            sim.reduce_cooldown('Howling Blast', COLD_RECOVERY)

    def add_wound(sim, fresh):
        """AddDot: what is left kept (its ticks to come), up to twice a fresh one; 6 sec again; its timer runs on."""
        left = st['wound_tick'] * math.ceil(st['wound_until'] - sim.t - 1e-6) if sim.t < st['wound_until'] else 0.0
        total = min(left + fresh, 2.0 * fresh)
        st['wound_tick'] = total / NORTH_DOT_S
        st['wound_until'] = sim.t + NORTH_DOT_S

    def wound(sim):
        if sim.t <= st['wound_until'] + 1e-6 and st['wound_tick']:
            sim.hit('Icy Wound', st['wound_tick'], 'frost', 'dot', rune=True)

    if pick(2, 'Icy Wound'):
        sim.every(1.0, wound)

    # ---- autos and their Rage --------------------------------------------------------------------------------
    level = p.level
    conversion = 0.0091107836 * level * level + 3.225598133 * level + 4.2652911

    def swing(sim):
        dealt = sim.hit('Auto attack', sim.weapon(), 'physical', 'auto')
        landed = sim.melee_land(False)
        hit_factor = p.weapon[2] * 3.5 * (1 + p.melee_crit)     # 3.5 a hit, 7 a crit
        if landed:
            per = dealt / landed
            rage = min((per / conversion * 7.5 + hit_factor) / 2.0, per / conversion * 15.0)
            sim.gain('rage', rage * landed)
        sim.at(p.weapon[2] / (1.0 + p.haste), swing)

    sim.at(0.0, swing)

    def rotation(sim):
        if sim.ready('Horn of Winter'):
            return lambda: cast('Horn of Winter', horn, cooldown=D.cooldown(HORN_OF_WINTER))
        hb = sim.ready('Howling Blast') and can('Howling Blast')
        if rune and hb and (st['blades'] == 0 or st['marked'] - sim.t < 3.0):
            return lambda: cast('Howling Blast', howling_blast, cooldown=D.cooldown(HOWLING_BLAST))
        if sim.t >= st['ff'] and can('Icy Touch'):
            return lambda: cast('Icy Touch', icy_touch)
        if sim.t >= st['bp'] and can('Plague Strike'):
            return lambda: cast('Plague Strike', plague_strike)
        if not rune and n > 1 and hb:
            return lambda: cast('Howling Blast', howling_blast, cooldown=D.cooldown(HOWLING_BLAST))
        blade_ready = marked() and st['blades'] and sim.t - st['blade_at'] >= BLADE_EVERY - 1e-9
        if can('Obliterate') and (diseases() == 2 or (eager and blade_ready)):
            return lambda: cast('Obliterate', obliterate)
        if rune and marked() and not st['field'] and rune_ready('F') and not rune_ready('U'):
            return lambda: cast('Chains of Ice', chains)
        if can('Blood Strike'):
            return lambda: cast('Blood Strike', blood_strike)
        if sim.has('rage', FROST_STRIKE_RAGE):
            def fs():
                sim.spend('rage', FROST_STRIKE_RAGE)
                sim.use('Frost Strike', frost_strike)
            return fs
        return None

    sim.run(rotation)


def simulate(sim, picks):
    """The rune's rotation two ways (Obliterate only on both diseases, or also whenever a blade is ready for it), each
    a fresh run; the better is played."""
    if picks is None:
        return _play(sim, None, False)
    best, value = False, -1.0
    for eager in (False, True):
        trial = Sim(sim.p, sim.target, sim.duration)
        _play(trial, picks, eager)
        if sum(trial.damage.values()) > value + 1e-6:
            best, value = eager, sum(trial.damage.values())
    _play(sim, picks, best)
