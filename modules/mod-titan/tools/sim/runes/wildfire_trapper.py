"""Rune of the Wildfire Trapper (70), a new rune prototype (.agents/plans/rune-rework/70_WildfireTrapper.md): the
melee Hunter's (Survival) single-target rune. src/runes.cpp: the Wildfire Trapper's section (TrapperLoad,
TrapperVolley, TrapperBurst, TrapperTick; its constants by the TrapperModifier enum).

Profile 'striker' (5,362 attack power, 23.27% crit, 16% haste), its two-hander for melee (3.3 sec) and a 2.8 sec bow
for the shots (the two-hander's bare damage a second, attack power at 2.8; ranged attack power = attack power, as
runes/trueshot.py).

The design:
- Laying a trap or firing Black Arrow loads Wildfire Bombs into the Hero's satchel (SATCHEL most): a Fire trap
  (Immolation, Explosive) or Black Arrow LOAD_FIRE, a Frost trap (Freezing, Frost) or Snake Trap LOAD_OTHER.
- Raptor Strike (and Mongoose Bite) that hits throws every loaded Bomb at its enemy (a volley): each bursts for BOMB_AP
  of attack power as Fire to it, SPLASH of that to up to 4 other enemies within 8 yards (a rune strike: melee crit,
  always lands, rune power).
- Every Bomb that bursts takes CHAIN_CUT sec off the Hero's traps' and Black Arrow's cooldowns.
- Explosive Shot (the ranged capstone) loads a Bomb: not in the model's kit (EXPLOSIVE_SHOT False: the Hero has
  Arcane Shot in its place, the common case); True plays it.

The kit (no rune): melee autos, Raptor Strike on cooldown (on the next swing: weapon + 140, a special), Serpent Sting
kept up, Black Arrow on cooldown (it shares the Fire traps' 30 sec; on packs Explosive Trap may take its place: the
better is played), Arcane Shot on cooldown, Multi-Shot on packs, Steady Shot the filler (a 1.5 sec cast, hasted).
With the rune it also lays the Frost Trap and the Snake Trap when they are ready (each loads a Bomb).

Data (data.py, the patched Spell.dbc at 60): Raptor Strike 14266 (weapon + 140, 6 sec, next swing), Serpent Sting
25295 (111 + 4% of ranged attack power every 3 sec, 15 sec), Black Arrow 63668 (188 + 2% a tick, 5 ticks, +6% damage
taken from the Hunter; 30 sec shared with the Fire traps, category 1250), Immolation Trap 14301 (138 + 2% a tick, 5
ticks), Explosive Trap 14315 (236 + 10% at once, 33 + 10% every 2 sec for 20 sec, to all), Explosive Shot 53301 (3
hits, 158 + 16%, 6 sec shared with Arcane Shot, category 1173), Arcane Shot 14287 (200 + 15%), Multi-Shot 25294
(weapon + 150 + 20%, 3 targets), Steady Shot 56641 (weapon + 45 + 10%), Kill Shot 53351 (200% weapon + 40% of ranged
attack power + 410, 15 sec, under 20% health).

Approximations: expected values; a Raptor Strike's volley flies whatever its landing (the bombs are thrown with it).
A trap springs TRAP_SPRING sec after it is laid (armed, the enemy on it). The pack: 5 enemies close together (the
bombs' 8 yards, Explosive Trap's ground and Napalm find all). Mongoose Bite and Counterattack need a dodge or a parry
(from behind: none); Snake Trap's snakes deal little: not counted. Kill Shot (Last Rites only): an enemy's health
falls evenly over the fight, so it is under 20% for its last 20%.
"""

import dataclasses

import data as D
from engine import Sim
from profiles import MELEE as STRIKER

EXPLOSIVE_SHOT = False

RUNE, NAME, ROLE, PROFILE = 70, 'Wildfire Trapper', 'damage', 'striker'
SLOTS = [
    ['Packed Powder', 'Black Powder', 'Deep Satchel', 'Live Fuse', 'Tripwire'],
    ['Shrapnel Bomb', 'Heavy Charge', 'Wide Blast', 'Napalm', 'Kindling'],
    ['Chain Reaction', 'Cluster Volley', "Trapper's Ambush", 'Powder Keg', 'Last Rites'],
]

# ---- the core -------------------------------------------------------------------------------------------------
SATCHEL, LOAD_FIRE, LOAD_OTHER = 4, 2, 1
BOMB_AP, SPLASH, OTHERS = 0.64, 0.0, 4
CHAIN_CUT = 1.0
# ---- slot 1: Satchel ------------------------------------------------------------------------------------------
PACKED_FIRE = 3
BLACK_POWDER_MORE = 1.50                           # Bombs on the enemy carrying the Hero's Black Arrow
DEEP_SATCHEL = 6                                   # Deep Satchel: 6 Bombs (45 sec: never runs out here)
LIVE_FUSE_EVERY = 10.0                             # Live Fuse: a throw with none loaded loads 1, once every 10 sec
TRIPWIRE_LOAD = 1                                  # Tripwire: a trap going off loads 1
# ---- slot 2: Blast --------------------------------------------------------------------------------------------
SHRAPNEL_SHARE, SHRAPNEL_SEC = 0.30, 6.0
HEAVY_MORE = 1.25
WIDE_SPLASH, WIDE_OTHERS = 0.20, 4
NAPALM_AP, NAPALM_SEC, NAPALM_TARGETS = 0.035, 6.0, 5
# ---- slot 3: Chain --------------------------------------------------------------------------------------------
CHAIN_REACTION_CUT = 2.5
CLUSTER_PER = 0.20                                 # each Bomb 10% more for each other Bomb in its volley
AMBUSH_SHARE = 0.50                                # a trap springing: a Bomb's burst at 60%
KEG_FROM = 3                                       # a volley of 3 or more: one more Bomb in it
LAST_RITES_MORE, LAST_RITES_BELOW = 1.5, 0.35
KINDLING_MORE, KINDLING_SEC = 1.20, 6.0            # Kindling: 20% more on the burning; a volley's burn 6 sec

TRAP_SPRING = 2.0
BOW = 2.8
_AP_PART = STRIKER.attack_power / 14.0
HUNTER = dataclasses.replace(STRIKER, name=STRIKER.name + ' (two-hander and bow)',
                             ranged_attack_power=STRIKER.attack_power,
                             ranged=tuple([(v - _AP_PART * STRIKER.weapon[2]) * BOW / STRIKER.weapon[2]
                                           + _AP_PART * BOW for v in STRIKER.weapon[:2]] + [BOW]))

RAPTOR, SERPENT, BLACK_ARROW = D.rank_at(2973), D.rank_at(1978), D.rank_at(3674)
IMMOLATION_TRAP, EXPLOSIVE_TRAP, EXPLOSIVE_SHOT_HIT = D.rank_at(13797), D.rank_at(13812), 53352
MULTI, STEADY, ARCANE, KILL_SHOT = D.rank_at(2643), D.rank_at(56641), D.rank_at(3044), 53351
BLACK_ARROW_MORE = 1.0 + D.effect(BLACK_ARROW, 1) / 100.0       # 6% more from the Hunter


def candidates(picks, count):
    """The rotations tried (the best kept): the Fire trap category on Black Arrow, or (packs) on Explosive Trap."""
    return [{'fire': 'arrow'}, {'fire': 'explosive'}] if count > 1 else [{'fire': 'arrow'}]


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)


def play(sim, picks, policy):
    sim.p = HUNTER
    p = sim.p
    rap = ap = p.attack_power
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    n = sim.target.count
    st = sim.state
    st.update(bombs=0, sting=-1.0, arrow=-1.0, raptor_queued=False, guerrilla_until=-1.0, napalm_gen=0,
              sting_gen=0, fuse=-99.0, burn=-1.0, burn_gen=0)
    satchel = DEEP_SATCHEL if has('Deep Satchel') else SATCHEL
    bow = (p.ranged[0] + p.ranged[1]) / 2.0
    cut = CHAIN_REACTION_CUT if has('Chain Reaction') else CHAIN_CUT

    def more():
        return BLACK_ARROW_MORE if sim.t < st['arrow'] else 1.0

    def deal(source, amount, school, kind, targets=1, rune_hit=False, landed=None):
        return sim.hit(source, amount * more(), school, kind, targets=targets, rune=rune_hit, landed=landed)

    # ---- the satchel ---------------------------------------------------------------------------------------
    def load(k):
        if rune:
            st['bombs'] = min(satchel, st['bombs'] + k)

    def trap_load(fire):
        load((PACKED_FIRE if has('Packed Powder') else LOAD_FIRE) if fire else LOAD_OTHER)

    def burst(sim, volley, execute=False, share=1.0):
        """One Bomb of a volley of `volley` bursting on the enemy (share: Trapper's Ambush's 60%): the blast, the
        chain."""
        amount = ap * BOMB_AP * share
        if has('Cluster Volley'):
            amount *= 1.0 + CLUSTER_PER * (volley - 1)
        if has('Last Rites') and sim.t >= sim.duration * (1 - LAST_RITES_BELOW):
            amount *= LAST_RITES_MORE
        if has('Kindling') and sim.t < st['burn']:
            amount *= KINDLING_MORE
        main = amount * (HEAVY_MORE if has('Heavy Charge') else 1.0)
        if has('Black Powder') and sim.t < st['arrow']:
            main *= BLACK_POWDER_MORE
        splash = amount * (WIDE_SPLASH if has('Wide Blast') else SPLASH)
        others = min(n - 1, WIDE_OTHERS if has('Wide Blast') else OTHERS)
        deal('Wildfire Bomb', main, 'fire', 'melee', rune_hit=True, landed=1.0)
        if others:
            deal('Wildfire Bomb (splash)', splash, 'fire', 'melee', targets=others, rune_hit=True, landed=1.0)
        if has('Shrapnel Bomb'):
            per = (main + splash * others) * SHRAPNEL_SHARE / SHRAPNEL_SEC
            for i in range(1, int(SHRAPNEL_SEC) + 1):
                sim.at(float(i), lambda s, a=per: s.hit('Shrapnel', a * more(), 'physical', 'dot', rune=True))
        for name in ('Black Arrow', 'Frost Trap', 'Snake Trap'):
            sim.reduce_cooldown(name, cut)

    def volley(sim, execute=False):
        """Every loaded Bomb thrown at once (Powder Keg: one more in a volley of 2 or more)."""
        count = st['bombs']
        if rune and count <= 0 and has('Live Fuse') and sim.t - st['fuse'] >= LIVE_FUSE_EVERY:
            st['fuse'] = sim.t
            load(1)
            return
        if not rune or count <= 0:
            return
        st['bombs'] = 0
        if has('Powder Keg') and count >= KEG_FROM:
            count += 1
        for _ in range(count):
            burst(sim, count, execute)
        if has('Kindling'):                         # Immolation Trap's burn on the target and every enemy near it
            st['burn'] = sim.t + KINDLING_SEC
            st['burn_gen'] += 1
            gen = st['burn_gen']
            period = D.amplitude(IMMOLATION_TRAP, 0) / 1000.0
            tick = D.effect(IMMOLATION_TRAP, 0) + D.coefficient(IMMOLATION_TRAP, 'ap_dot') * rap
            for i in range(1, int(KINDLING_SEC / period + 1e-6) + 1):
                sim.at(period * i, lambda s: st['burn_gen'] == gen and deal(
                    'Immolation Trap (Kindling)', tick, 'fire', 'dot', targets=min(n, OTHERS + 1)))
        if has('Napalm'):
            st['napalm_gen'] += 1
            gen = st['napalm_gen']
            for i in range(1, int(NAPALM_SEC) + 1):
                sim.at(float(i), lambda s: st['napalm_gen'] == gen and deal(
                    'Napalm', ap * NAPALM_AP, 'fire', 'spell', targets=min(n, NAPALM_TARGETS), rune_hit=True,
                    landed=1.0))

    # ---- melee: autos and Raptor Strike (on the next swing) -----------------------------------------------------
    raptor_bonus = D.effect(RAPTOR, 0)

    def swing(sim):
        if st['raptor_queued']:
            st['raptor_queued'] = False
            deal('Raptor Strike', sim.weapon() + raptor_bonus, 'physical', 'melee')
            volley(sim)
        else:
            deal('Auto attack', sim.weapon(), 'physical', 'auto')
        sim.at(sim.hasted(p.weapon[2]), swing)

    sim.at(0.0, swing)

    def raptor_ready(sim):
        """Raptor Strike queued for the next swing as soon as it is off cooldown (off the global cooldown)."""
        if not st['raptor_queued'] and sim.ready('Raptor Strike'):
            st['raptor_queued'] = True
            sim.start_cooldown('Raptor Strike', D.cooldown(RAPTOR))
            sim.counts['Raptor Strike'] += 1

    sim.every(0.1, raptor_ready, first=0.0)

    # ---- the shots and traps ----------------------------------------------------------------------------------
    sting_tick = D.effect(SERPENT, 0) + D.coefficient(SERPENT, 'ap_dot') * rap

    def serpent(sim):
        st['sting'] = sim.t + D.duration(SERPENT)
        st['sting_gen'] += 1
        gen = st['sting_gen']
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: st['sting_gen'] == gen and deal('Serpent Sting', sting_tick, 'nature', 'dot'))

    def sting(sim):
        serpent(sim)

    def black_arrow(sim):
        st['arrow'] = sim.t + D.duration(BLACK_ARROW)
        tick = D.effect(BLACK_ARROW, 0) + D.coefficient(BLACK_ARROW, 'ap_dot') * rap
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: deal('Black Arrow', tick, 'shadow', 'dot'))
        load(PACKED_FIRE if has('Packed Powder') else LOAD_FIRE)

    def ambush(sim):
        if has("Trapper's Ambush"):
            sim.at(TRAP_SPRING, lambda s: burst(s, 1, share=AMBUSH_SHARE))
        if has('Tripwire'):
            sim.at(TRAP_SPRING, lambda s: load(TRIPWIRE_LOAD))

    def explosive_trap(sim):
        trap_load(True)
        ambush(sim)
        sim.at(TRAP_SPRING, lambda s: deal('Explosive Trap', D.effect(EXPLOSIVE_TRAP, 0)
                                           + D.coefficient(EXPLOSIVE_TRAP, 'ap') * rap, 'fire', 'ranged', targets=n))
        tick = D.effect(EXPLOSIVE_TRAP, 1) + D.coefficient(EXPLOSIVE_TRAP, 'ap_dot') * rap
        for i in range(1, 11):
            sim.at(TRAP_SPRING + 2.0 * i, lambda s: deal('Explosive Trap', tick, 'fire', 'dot', targets=n))

    def other_trap(sim):
        trap_load(False)
        ambush(sim)

    def explosive_shot(sim):
        hit = D.effect(53301, 0) + D.coefficient(EXPLOSIVE_SHOT_HIT, 'ap') * rap
        for i in range(3):
            sim.at(float(i), lambda s: deal('Explosive Shot', hit, 'fire', 'ranged'))
        load(1)

    def arcane_shot(sim):
        deal('Arcane Shot', D.effect(ARCANE, 0) + D.coefficient(ARCANE, 'ap') * rap, 'arcane', 'ranged')

    def multi(sim):
        deal('Multi-Shot', bow + D.effect(MULTI, 0) + D.coefficient(MULTI, 'ap') * rap, 'physical', 'ranged',
             targets=min(n, 3))

    def steady(sim):
        deal('Steady Shot', bow + D.effect(STEADY, 0) + D.coefficient(STEADY, 'ap') * rap, 'physical', 'ranged')

    def kill_shot(sim):
        deal('Kill Shot', bow * 2.0 + 0.4 * rap + 410, 'physical', 'ranged')
        volley(sim, execute=True)

    fire_trap = policy['fire']

    def rotation(sim):
        t = sim.t
        if t >= st['sting']:
            return lambda: sim.use('Serpent Sting', sting)
        if sim.ready('Black Arrow'):
            # Black Arrow and the Fire traps share their 30 sec (one name for the category's cooldown here).
            if fire_trap == 'arrow':
                return lambda: sim.use('Black Arrow', black_arrow, cooldown=30.0)
            return lambda: sim.use('Explosive Trap', explosive_trap, cooldown=30.0) or sim.start_cooldown(
                'Black Arrow', 30.0)
        if sim.ready('Arcane Shot'):
            # Arcane Shot and Explosive Shot share their 6 sec.
            if EXPLOSIVE_SHOT:
                return lambda: sim.use('Explosive Shot', explosive_shot) or sim.start_cooldown('Arcane Shot', 6.0)
            return lambda: sim.use('Arcane Shot', arcane_shot, cooldown=D.cooldown(ARCANE))
        if rune:
            for name in ('Frost Trap', 'Snake Trap'):
                if sim.ready(name):
                    return lambda nm=name: sim.use(nm, other_trap, cooldown=30.0)
        if n > 1 and sim.ready('Multi-Shot'):
            return lambda: sim.use('Multi-Shot', multi, cooldown=D.cooldown(MULTI))
        return lambda: sim.use('Steady Shot', steady, cast=D.cast_time(STEADY))

    return sim.run(rotation)
