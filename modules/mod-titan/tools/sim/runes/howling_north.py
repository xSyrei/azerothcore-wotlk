"""Rune of Howling North (50), damage: the Northwind gale (src/runes.cpp NorthGale, NorthStorm, NorthHit, NorthHorn,
NorthStrikeDamage, NorthTick; constants at runes.cpp "Howling North's tuning"; design:
.agents/plans/rune-rework/50_HowlingNorth.md). The baseline (picks None) is the Frost kit alone.

The rune (v2, the server's): Howling Blast marks every enemy it hits with Northwind for 18 sec, gives back the Unholy
rune it spent and whips the gale a stack for each enemy it hits (3 at most a cast); the Northwind gale shreds each
marked enemy every second for 5.25% of attack power as Frost, 8% more for each stack of Gale Force (up to 5). On a
marked enemy Frost Strike whips 2 stacks and deals 15% of attack power as Frost (the wind behind it), Icy Touch whips
2. Obliterate on a marked enemy spends every stack on the Howling Storm: 30% of attack power a stack on every marked
enemy. A marked enemy that dies freezes the ground where it fell (not modelled: the enemies here do not die).

The kit: six runes (two each of Blood, Frost and Unholy, each back 10 sec after it is spent), Runic Power as Rage
(hero_resources.cpp: SpellRuneCost.dbc's gains give Rage: 15 a two-rune strike, 10 a one-rune one; Frost Strike
costs 40), Rage from auto attacks. Icy Touch and Plague Strike keep the diseases up; Howling Blast (Frost + Unholy,
8 sec); Obliterate (Frost + Unholy; it consumes the diseases: no Annihilation); Blood Strike on the Blood runes; Frost
Strike with the Rage; Horn of Winter on cooldown. The baseline casts Howling Blast only on the pack.

Approximations: the pack clumped (every marked enemy in the gale; Rimeblade's pierce finds 2 of the other 4;
Shattering Sentence's 8 yards every other one). Deepening Cold counts the seconds since the pack was first marked
(Howling Blast keeps it marked). Winter's Herald doubles the kit hit of the first Howling Blast, Icy Touch or Frost
Strike within 10 sec of the storm (not the wind) and whips the gale full. Relentless North: the storm finishes Howling
Blast's cooldown and the next one costs no rune. The rotation is played four ways, the best kept.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 50, 'Howling North', 'damage', 'dixecups'
# Three choices a slot (2026-12-24): the pack, one enemy, the build's play.
SLOTS = [
    ['Deepening Cold', 'Eye of the Storm', 'Shattering Sentence'],
    ['Rimeblade', 'Glacial Edge', "Winter's Return"],
    ["Winter's Herald", 'Relentless North', 'Deep Winter'],
]

NORTHWIND_S, GALE_FORCE_S = 18.0, 20.0
GALE_AP, GALE_STACK, GALE_MOST = 0.0525, 0.08, 5                # a tick each second; +8% a stack, up to 5
STORM_STACK_AP, NORTH_WIND_AP = 0.3, 0.15                       # the storm a stack spent; Frost Strike's wind
NORTHWIND_TARGETS, ICY_WHIP, STRIKE_WHIP, BLAST_WHIP_MOST = 1000, 2, 2, 3
PIERCED = 2                                                     # of the pack's other 4
# Slot 1: the pack
DEEPENING_STEP, DEEPENING_MOST = 0.05, 20
EYE_STORM = 1.6                                                 # Eye of the Storm
SHATTER_SHARE = 0.15                                            # Shattering Sentence: every other enemy, 8 yards
# Slot 2: one enemy
RIMEBLADE_AP, RIMEBLADE_PIERCE = 0.45, 0.5
GLACIAL_EDGE = 1.35
WINTERS_RETURN_AP = 0.40
# Slot 3: the play
HERALD_MORE, HERALD_S = 3.0, 8.0
DEEP_WINTER_MOST = 8
RELENTLESS_FREE = True                                          # Relentless North: the next Howling Blast free

HOWLING_BLAST, OBLITERATE, FROST_STRIKE = D.rank_at(49184), D.rank_at(49020), D.rank_at(49143)
ICY_TOUCH, PLAGUE_STRIKE, BLOOD_STRIKE = D.rank_at(45477), D.rank_at(45462), D.rank_at(45902)
HORN_OF_WINTER = D.rank_at(57330)
FROST_FEVER, BLOOD_PLAGUE = 55095, 55078
RUNE_CD = 10.0
# SpellRuneCost.dbc's runic power (Rage here) a cast gives, in whole points.
GAIN = {'Obliterate': 15, 'Howling Blast': 15, 'Icy Touch': 10, 'Plague Strike': 10, 'Blood Strike': 10,
        'Horn of Winter': 10}
COST = {'Obliterate': 'FU', 'Howling Blast': 'FU', 'Icy Touch': 'F', 'Plague Strike': 'U', 'Blood Strike': 'B',
        'Horn of Winter': ''}
FROST_STRIKE_RAGE = D.row(FROST_STRIKE)[42] / 10.0                             # 400 tenths


def _play(sim, picks, eager):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap, sp = p.attack_power, p.spell_power
    st = sim.state
    most = DEEP_WINTER_MOST if pick(2, 'Deep Winter') else GALE_MOST
    st.update(runes={'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, ff=-1.0, bp=-1.0, marked=-1.0, gale=0,
              force=-1.0, first_mark=-1.0, herald=-1.0, heralded=False, free_blast=False)
    sim.resource('rage', 0, 100, 0)

    # ---- runes -----------------------------------------------------------------------------------------------
    def rune_ready(kind):
        return any(t <= sim.t + 1e-9 for t in st['runes'][kind])

    def can(name):
        return all(rune_ready(k) for k in COST[name])

    def pay(name):
        kinds = COST[name]
        if rune and name == 'Howling Blast':
            # The rune gives back the Unholy rune it spent (Relentless North's free one: both).
            kinds = '' if st['free_blast'] else 'F'
            st['free_blast'] = False
        for k in kinds:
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

    def herald():
        """Winter's Herald: the first Howling Blast, Icy Touch or Frost Strike within its seconds after the storm
        whips the gale full (the gale's own share is gale()'s)."""
        if pick(2, "Winter's Herald") and sim.t < st['herald'] and not st['heralded'] and marked():
            st['gale'] = most
            st['force'] = sim.t + GALE_FORCE_S
            st['heralded'] = True
        return 1.0

    def icy_touch(sim):
        more = herald()
        sim.hit('Icy Touch', (D.effect(ICY_TOUCH, 0) + D.coefficient(ICY_TOUCH, 'ap') * ap) * more, 'frost', 'spell')
        st['ff'] = sim.t + D.duration(FROST_FEVER)
        disease_ticks('Frost Fever', FROST_FEVER, st['ff'])
        whip(ICY_WHIP)

    def plague_strike(sim):
        sim.hit('Plague Strike', weapon_strike(PLAGUE_STRIKE), 'physical', 'melee')
        st['bp'] = sim.t + D.duration(BLOOD_PLAGUE)
        disease_ticks('Blood Plague', BLOOD_PLAGUE, st['bp'])

    def howling_blast(sim):
        more = herald() if rune else 1.0
        sim.hit('Howling Blast', (D.effect(HOWLING_BLAST, 1) + D.coefficient(HOWLING_BLAST, 'ap') * ap) * more,
                'frost', 'spell', targets=n)
        if rune:
            if not marked():
                st['first_mark'] = sim.t                       # Deepening Cold starts over
            st['marked'] = sim.t + NORTHWIND_S                 # every enemy it hits (up to 5: the pack's 5)
            whip(min(n, BLAST_WHIP_MOST))

    def obliterate(sim):
        sim.hit('Obliterate', weapon_strike(OBLITERATE) * (1 + D.effect(OBLITERATE, 2) / 200.0 * diseases()),
                'physical', 'melee')
        st['ff'] = st['bp'] = -1.0                              # consumed (no Annihilation)
        if not marked():
            return
        if pick(1, 'Rimeblade'):
            amount = ap * RIMEBLADE_AP
            sim.hit('Rimeblade', amount, 'frost', 'spell', landed=1.0, rune=True)
            if n > 1:
                sim.hit('Rimeblade (pierce)', amount * RIMEBLADE_PIERCE, 'frost', 'spell',
                        targets=min(n - 1, PIERCED), landed=1.0, rune=True)
        if sim.t >= st['force']:
            st['gale'] = 0
        if st['gale']:
            storm(sim, st['gale'])

    def blood_strike(sim):
        sim.hit('Blood Strike', weapon_strike(BLOOD_STRIKE) * (1 + D.effect(BLOOD_STRIKE, 2) / 200.0 * diseases()),
                'physical', 'melee')

    def frost_strike(sim):
        more = herald() if rune else 1.0
        sim.hit('Frost Strike', weapon_strike(FROST_STRIKE) * more, 'frost', 'melee')
        if not marked():
            return
        wind = WINTERS_RETURN_AP if pick(1, "Winter's Return") else NORTH_WIND_AP
        sim.hit('Howling North (wind)', ap * wind, 'frost', 'spell', landed=1.0, rune=True)
        whip(STRIKE_WHIP)

    def horn(sim):
        pass

    # ---- the gale and the storm ------------------------------------------------------------------------------------
    def gale(sim):
        count = marks()
        if not count:
            return
        if sim.t >= st['force']:
            st['gale'] = 0
        tick = ap * GALE_AP * (1.0 + GALE_STACK * st['gale'])
        if pick(1, 'Glacial Edge'):
            tick *= GLACIAL_EDGE
        if pick(0, 'Deepening Cold'):
            tick *= 1.0 + DEEPENING_STEP * min(DEEPENING_MOST, int(sim.t - st['first_mark']))
        if pick(2, "Winter's Herald") and sim.t < st['herald']:
            tick *= HERALD_MORE
        sim.hit('Northwind Gale', tick, 'frost', 'spell', targets=count, landed=1.0, rune=True)

    sim.every(1.0, gale)

    def storm(sim, stacks):
        amount = ap * STORM_STACK_AP * stacks * (EYE_STORM if pick(0, 'Eye of the Storm') else 1.0)
        count = marks()
        sim.hit('Howling Storm', amount, 'frost', 'spell', targets=count, landed=1.0, rune=True)
        if pick(0, 'Shattering Sentence') and count > 1:
            # Each struck enemy shatters into every other one: each of them takes count - 1 shards.
            sim.hit('Shattering Sentence', amount * SHATTER_SHARE * (count - 1), 'frost', 'spell', targets=count,
                    landed=1.0, rune=True)
        st['gale'] = 0
        if pick(2, "Winter's Herald"):
            st['herald'] = sim.t + HERALD_S
            st['heralded'] = False
        if pick(2, 'Relentless North'):
            sim.cooldowns['Howling Blast'] = sim.t                  # ready again, its next one free
            st['free_blast'] = RELENTLESS_FREE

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
        hb = sim.ready('Howling Blast') and (can('Howling Blast') or (rune and st['free_blast']))
        if rune and hb and (st['marked'] - sim.t < 3.0 or st['free_blast']):
            return lambda: cast('Howling Blast', howling_blast, cooldown=D.cooldown(HOWLING_BLAST))
        if eager == 3 and marked() and can('Obliterate') and st['gale'] >= most and sim.t < st['force']:
            return lambda: cast('Obliterate', obliterate)
        if eager == 2 and marked() and can('Obliterate'):
            return lambda: cast('Obliterate', obliterate)
        if sim.t >= st['ff'] and can('Icy Touch'):
            return lambda: cast('Icy Touch', icy_touch)
        if sim.t >= st['bp'] and can('Plague Strike'):
            return lambda: cast('Plague Strike', plague_strike)
        if not rune and n > 1 and hb:
            return lambda: cast('Howling Blast', howling_blast, cooldown=D.cooldown(HOWLING_BLAST))
        storm_ready = marked() and st['gale'] >= most
        if can('Obliterate') and eager != 3 and (diseases() == 2 or (eager and storm_ready)):
            return lambda: cast('Obliterate', obliterate)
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
    """The rune's rotation four ways (Obliterate only on both diseases; also when the storm waits; before the
    diseases whenever marked; or only on a full gale), each a fresh run; the best is played."""
    if picks is None:
        return _play(sim, None, 0)
    best, value = 0, -1.0
    for eager in (0, 1, 2, 3):
        trial = Sim(sim.p, sim.target, sim.duration)
        _play(trial, picks, eager)
        if sum(trial.damage.values()) > value + 1e-6:
            best, value = eager, sum(trial.damage.values())
    _play(sim, picks, best)
