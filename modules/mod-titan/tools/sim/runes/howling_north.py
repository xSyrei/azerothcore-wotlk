"""Rune of Howling North (50), damage: the Northwind gale (src/runes.cpp NorthGale, NorthStorm, NorthHit, NorthHorn,
NorthStrikeDamage, NorthTick; constants at runes.cpp "Howling North's tuning"; design:
.agents/plans/rune-rework/50_HowlingNorth.md). The baseline (picks None) is the Frost kit alone.

The rune: Howling Blast marks every enemy it hits (up to 5) with Northwind for 18 sec and raises the Northwind gale
about them: every second ice and wind shred each marked enemy for a share of attack power as Frost damage, 8% more
for each stack of Gale Force (up to 5). Obliterate and Frost Strike on a marked enemy whip the gale up a stack (Icy
Touch 2); Frost Strike there also deals 15% of attack power as Frost (the wind behind it). At 5 stacks the next
Obliterate on a marked enemy unleashes the Howling Storm: a share of attack power as Frost damage to every marked
enemy, and the gale calms to no stacks (it keeps howling). Chains of Ice on a marked enemy freezes the ground under
it: 4 sec, 10% of the higher of spell power and attack power a second on up to 3 enemies.

The kit: six runes (two each of Blood, Frost and Unholy, each back 10 sec after it is spent), Runic Power as Rage
(hero_resources.cpp: SpellRuneCost.dbc's gains give Rage: 15 a two-rune strike, 10 a one-rune one; Frost Strike
costs 40), Rage from auto attacks. Icy Touch and Plague Strike keep the diseases up; Howling Blast (Frost + Unholy,
8 sec); Obliterate (Frost + Unholy; it consumes the diseases: no Annihilation); Blood Strike on the Blood runes; Frost
Strike with the Rage; Horn of Winter on cooldown. The baseline casts Howling Blast only on the pack.

Approximations: the pack clumped (every marked enemy in the gale, the Death and Decay and Horn's reach; Rimeblade's
pierce finds 2 of the other 4, Rime Shards' chip one). Death and Decay (Decaying Ice's enabler) is cast on its
cooldown only when Decaying Ice is picked; its own damage counted. Winter's Mending (Death Strike's heal) and
Northern Endurance's speed are not damage. The rotation is played three ways, the best kept.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 50, 'Howling North', 'damage', 'dixecups'
SLOTS = [
    ['Glacial Edge', 'Rimeblade', "Winter's Reach", 'Eye of the Storm', 'Rime Shards'],
    ['Sharpened Wind', 'Frozen Ground', "Winter's Return", 'Horn of the North', 'Decaying Ice'],
    ['Northern Endurance', 'Icy Wound', 'Cold Recovery', "Winter's Mending", 'Glacial Flow'],
]

NORTHWIND_S, NORTH_FIELD_S, NORTH_DOT_S, GALE_FORCE_S = 18.0, 4.0, 6.0, 20.0
GALE_AP, GALE_STACK, GALE_MOST = 0.07, 0.08, 5                # a tick each second; +8% a stack, up to 5
STORM_AP, NORTH_WIND_AP, NORTH_FIELD_POWER = 1.0, 0.12, 0.1
NORTHWIND_TARGETS, NORTH_FIELD_TARGETS, ICY_WHIP = 1000, 1000, 2
PIERCED = 2                                                     # of the pack's other 4
# Slot 1
GLACIAL_EDGE = 1.25
RIMEBLADE_AP, RIMEBLADE_PIERCE = 0.4, 0.5
REACH_WHIP = 2                                                  # Winter's Reach: 2 stacks a strike
EYE_STORM = 1.6                                                 # Eye of the Storm
SHARD_SHARE = 0.3                                               # Rime Shards: one other enemy
# Slot 2
SHARPENED_WHIP, FROZEN_GROUND_MORE = 4, 1.5
WINTERS_RETURN_AP, HORN_OF_THE_NORTH_AP, HORN_WHIP = 0.24, 0.3, 2
DECAYING_ICE = 1.4
# Slot 3
ENDURANCE_STRIKE, ENDURANCE_S, ICY_WOUND_SHARE, COLD_RECOVERY_KEEP, GLACIAL_FLOW = 1.5, 6.0, 0.3, 1, 1.5
DND, DND_TICK = 43265, 52212

HOWLING_BLAST, OBLITERATE, FROST_STRIKE = D.rank_at(49184), D.rank_at(49020), D.rank_at(49143)
ICY_TOUCH, PLAGUE_STRIKE, BLOOD_STRIKE = D.rank_at(45477), D.rank_at(45462), D.rank_at(45902)
CHAINS_OF_ICE, HORN_OF_WINTER = D.rank_at(45524), D.rank_at(57330)
FROST_FEVER, BLOOD_PLAGUE = 55095, 55078
RUNE_CD = 10.0
# SpellRuneCost.dbc's runic power (Rage here) a cast gives, in whole points.
GAIN = {'Death and Decay': 15, 'Obliterate': 15, 'Howling Blast': 15, 'Icy Touch': 10, 'Plague Strike': 10,
        'Blood Strike': 10, 'Chains of Ice': 10, 'Horn of Winter': 10}
COST = {'Death and Decay': 'BFU', 'Obliterate': 'FU', 'Howling Blast': 'FU', 'Icy Touch': 'F', 'Plague Strike': 'U',
        'Blood Strike': 'B', 'Chains of Ice': 'F', 'Horn of Winter': ''}
FROST_STRIKE_RAGE = D.row(FROST_STRIKE)[42] / 10.0                             # 400 tenths


def _play(sim, picks, eager):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap, sp = p.attack_power, p.spell_power
    st = sim.state
    most = GALE_MOST
    st.update(runes={'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, ff=-1.0, bp=-1.0, marked=-1.0, gale=0,
              dnd=-1.0, field=-1.0, force=-1.0,
              endurance=-1.0)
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

    def marks():
        return min(n, NORTHWIND_TARGETS) if marked() else 0

    def whip(stacks):
        if marked():
            st['gale'] = min(most, (st['gale'] if sim.t < st['force'] else 0) + stacks)
            st['force'] = sim.t + GALE_FORCE_S

    def strike_whip():
        return REACH_WHIP if pick(0, "Winter's Reach") else 1

    def icy_touch(sim):
        sim.hit('Icy Touch', D.effect(ICY_TOUCH, 0) + D.coefficient(ICY_TOUCH, 'ap') * ap, 'frost', 'spell')
        st['ff'] = sim.t + D.duration(FROST_FEVER)
        disease_ticks('Frost Fever', FROST_FEVER, st['ff'])
        whip(SHARPENED_WHIP if pick(1, 'Sharpened Wind') else ICY_WHIP)

    def plague_strike(sim):
        sim.hit('Plague Strike', weapon_strike(PLAGUE_STRIKE), 'physical', 'melee')
        st['bp'] = sim.t + D.duration(BLOOD_PLAGUE)
        disease_ticks('Blood Plague', BLOOD_PLAGUE, st['bp'])

    def howling_blast(sim):
        sim.hit('Howling Blast', D.effect(HOWLING_BLAST, 1) + D.coefficient(HOWLING_BLAST, 'ap') * ap, 'frost',
                'spell', targets=n)
        if rune:
            st['marked'] = sim.t + NORTHWIND_S                 # every enemy it hits (up to 5: the pack's 5)

    def obliterate(sim):
        sim.hit('Obliterate', weapon_strike(OBLITERATE) * (1 + D.effect(OBLITERATE, 2) / 200.0 * diseases()),
                'physical', 'melee')
        st['ff'] = st['bp'] = -1.0                              # consumed (no Annihilation)
        if not marked():
            return
        if pick(0, 'Rimeblade'):
            amount = ap * RIMEBLADE_AP
            sim.hit('Rimeblade', amount, 'frost', 'spell', landed=1.0, rune=True)
            sim.hit('Rimeblade (pierce)', amount * RIMEBLADE_PIERCE, 'frost', 'spell', targets=min(n - 1, PIERCED),
                    landed=1.0, rune=True)
        if st['gale'] >= most:
            storm(sim)
        else:
            whip(strike_whip())

    def blood_strike(sim):
        sim.hit('Blood Strike', weapon_strike(BLOOD_STRIKE) * (1 + D.effect(BLOOD_STRIKE, 2) / 200.0 * diseases()),
                'physical', 'melee')

    def frost_strike(sim):
        more = ENDURANCE_STRIKE if sim.t < st['endurance'] else 1.0
        st['endurance'] = -1.0
        sim.hit('Frost Strike', weapon_strike(FROST_STRIKE) * more, 'frost', 'melee')
        if not marked():
            return
        wind = WINTERS_RETURN_AP if pick(1, "Winter's Return") else NORTH_WIND_AP
        sim.hit('Howling North (wind)', ap * wind, 'frost', 'spell', landed=1.0, rune=True)
        whip(strike_whip())

    def chains(sim):
        if not marked():
            return
        st['field'] = sim.t + NORTH_FIELD_S                    # one field at a time
        tick = max(sp, ap) * NORTH_FIELD_POWER * (FROZEN_GROUND_MORE if pick(1, 'Frozen Ground') else 1.0)
        for i in range(1, int(NORTH_FIELD_S) + 1):
            sim.at(float(i), lambda s: s.hit('Northern Field', tick, 'frost', 'spell',
                                             targets=min(n, NORTH_FIELD_TARGETS), landed=1.0, rune=True))

    def death_and_decay(sim):
        st['dnd'] = sim.t + D.duration(DND)
        tick = D.effect(DND, 0) + D.coefficient(DND_TICK, 'ap') * ap
        for i in range(1, int(D.duration(DND)) + 1):
            sim.at(float(i), lambda s: s.hit('Death and Decay (enabler)', tick, 'shadow', 'dot', targets=n))

    def horn(sim):
        if pick(1, 'Horn of the North') and marked():
            sim.hit('Horn of the North', ap * HORN_OF_THE_NORTH_AP, 'frost', 'spell', targets=marks(), landed=1.0,
                    rune=True)
            whip(HORN_WHIP)

    # ---- the gale and the storm ------------------------------------------------------------------------------------
    def gale(sim):
        count = marks()
        if not count:
            return
        if sim.t >= st['force']:
            st['gale'] = 0
        tick = ap * GALE_AP * (1.0 + GALE_STACK * st['gale'])
        if pick(0, 'Glacial Edge'):
            tick *= GLACIAL_EDGE
        if pick(1, 'Decaying Ice') and sim.t < st['dnd']:
            tick *= DECAYING_ICE
        frozen = 1 if pick(2, 'Glacial Flow') and sim.t < st['ff'] else 0     # the Frost Fever target
        sim.hit('Northwind Gale', tick, 'frost', 'spell', targets=count - frozen, landed=1.0, rune=True)
        if frozen:
            sim.hit('Northwind Gale', tick * GLACIAL_FLOW, 'frost', 'spell', landed=1.0, rune=True)
        if pick(0, 'Rime Shards') and n > 1:
            sim.hit('Rime Shards', tick * SHARD_SHARE, 'frost', 'spell', targets=count, landed=1.0, rune=True)

    sim.every(1.0, gale)

    def storm(sim):
        amount = ap * STORM_AP * (EYE_STORM if pick(0, 'Eye of the Storm') else 1.0)
        sim.hit('Howling Storm', amount, 'frost', 'spell', targets=marks(), landed=1.0, rune=True)
        st['gale'] = COLD_RECOVERY_KEEP if pick(2, 'Cold Recovery') else 0
        if pick(2, 'Icy Wound'):
            # AddDot on each enemy: 6 sec, a tick a second (a storm every ~15 sec: no overlap kept).
            for i in range(1, int(NORTH_DOT_S) + 1):
                sim.at(float(i), lambda s, c=marks(): s.hit('Icy Wound', amount * ICY_WOUND_SHARE / NORTH_DOT_S,
                                                            'frost', 'dot', targets=c, rune=True))
        if pick(2, 'Northern Endurance'):
            st['endurance'] = sim.t + ENDURANCE_S                   # the next Frost Strike 50% more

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
        if pick(1, 'Decaying Ice') and sim.ready('Death and Decay') and can('Death and Decay') and marked():
            return lambda: cast('Death and Decay', death_and_decay, cooldown=D.cooldown(DND))
        hb = sim.ready('Howling Blast') and can('Howling Blast')
        if rune and hb and st['marked'] - sim.t < 3.0:
            return lambda: cast('Howling Blast', howling_blast, cooldown=D.cooldown(HOWLING_BLAST))
        if eager == 2 and marked() and can('Obliterate'):
            return lambda: cast('Obliterate', obliterate)
        if sim.t >= st['ff'] and can('Icy Touch'):
            return lambda: cast('Icy Touch', icy_touch)
        if sim.t >= st['bp'] and can('Plague Strike'):
            return lambda: cast('Plague Strike', plague_strike)
        if not rune and n > 1 and hb:
            return lambda: cast('Howling Blast', howling_blast, cooldown=D.cooldown(HOWLING_BLAST))
        storm_ready = marked() and st['gale'] >= most
        if can('Obliterate') and (diseases() == 2 or (eager and storm_ready)):
            return lambda: cast('Obliterate', obliterate)
        if marked() and sim.t >= st['field'] and rune_ready('F') and not rune_ready('U'):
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
    """The rune's rotation three ways (Obliterate only on both diseases; also when the storm waits; or before the
    diseases whenever marked), each a fresh run; the better is played."""
    if picks is None:
        return _play(sim, None, 0)
    best, value = 0, -1.0
    for eager in (0, 1, 2):
        trial = Sim(sim.p, sim.target, sim.duration)
        _play(trial, picks, eager)
        if sum(trial.damage.values()) > value + 1e-6:
            best, value = eager, sum(trial.damage.values())
    _play(sim, picks, best)
