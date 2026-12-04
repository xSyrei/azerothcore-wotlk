"""Rune of the Spellblade (81), the rework (.agents/plans/spellblade-rework/spellblade-rework.PLAN.md): any caster's
damage spell bound to a melee Hero's weapons. src/runes.cpp's Spellblade section has the same constants (by the
SpellbladeModifier enum).

Profile 'equal' (Dixecups at the healer's budget: 1,534 attack power, 2,681 spell power, 23.27% crit, 16% haste;
a 3.30 sec two-hander).

The kit (no rune): a battlemage in melee: Mortal Strike (6 sec), Crusader Strike (4 sec) and Whirlwind (10 sec, up to
4 enemies) on cooldown, the Bound Spell's school spell hard cast between them (a cast holds the next swing). Rage is
not modelled (a classless Hero's melee abilities are paid for).

The rune:
- Bind Spell School: the Bound Spell, its school on the weapons. Played: the best of Frostbolt, Fireball, Lightning
  Bolt and Fire Blast (Twin Bind: one of the three cast spells with Fire Blast in the off hand).
- Spellstrike: every melee hit that lands (swings and abilities), STRIKE of blade power (spell power, or half attack
  power if higher) of the school (a rune strike, a spell crit). Spellsteel (10+): SPELLSTEEL_MORE. Whirlwind's
  (Spellstorm): STORM_MORE, and a spin on 3 or more enemies adds 2 stacks.
- Spellbound stacks: 1 a melee ability that lands (15 at most). Each stores STACK_SEC of casting (STEEL_STACK_SEC at
  10+): the Bound Spell's cast cut by what is stored, the stacks it used spent (rounded up). An instant Bound Spell
  spends 2 for INSTANT_MORE. At 15: Unleashed (instant, UNLEASHED_MORE, a burst of BURST of blade power).
- Attuned (5+): Fire burns (30% of the strike over 4 sec), Nature arcs to 1 more enemy for 50%; the others' (a slow,
  a stack on an Arcane crit, heals) are not damage here (Arcane is not bound in the kit's choice).
Policies: 'any' (cast the Bound Spell whenever nothing melee is ready, with what is stored), 'instant' (only once it
is instant), 'hold' (hold for Unleashed); the best is played.

Not in the 125 combinations (measured on their own, plan): Spell Sigil, the Frost Nova and Death Grip marks,
Spellcatch, Spellblade Images. Warding Steel and Siphoning Edge (a shield, a heal) are not scored.

Approximations: expected values; swings land as the engine (from behind); the pack: 5 enemies within 8 yards;
mana not modelled; Elemental Rhythm: every Unleashed alternates its school (a rebind before each, Bind Spell School's
30 sec fits between them).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 81, 'Spellblade', 'damage', 'equal'
SLOTS = [
    ['Critical Edge', 'Flurry', 'Blinkstep', 'Tempered Store', 'Lingering Charge'],
    ['Overdraw', 'Spell Echo', 'Rebind', 'Spellcleave', 'Twin Bind'],
    ['Battle Tempo', 'Spellsurge', 'Elemental Rhythm', 'Warding Steel', 'Siphoning Edge'],
]

# ---- the core (src/runes.cpp) ----------------------------------------------------------------------------------
STRIKE = 0.42
MOST, ATTUNED, SPELLSTEEL = 15, 5, 10
SPELLSTEEL_MORE, INSTANT_MORE, UNLEASHED_MORE, BURST = 1.5, 1.4, 2.0, 2.5
STORED_POWER = float(__import__('os').environ.get('SB_STORED', '0.35'))  # a spend's stack: of blade power
STACK_SEC, STEEL_STACK_SEC, INSTANT_COST = 0.5, 0.75, 2
BURN_SHARE, ARC_SHARE = 0.3, 0.5
STORM_MORE, STORM_STACKS, STORM_ENEMIES = 1.5, 2, 3
# ---- slot 1: Steel ---------------------------------------------------------------------------------------------
CRITICAL_EDGE_STACKS, FLURRY_CHANCE, BLINKSTEP_STACKS = 2, 0.30, 3
TEMPERED_SEC, TEMPERED_STEEL_SEC, LINGERING_LEFT = 1.0, 1.25, 3
# ---- slot 2: Spell ---------------------------------------------------------------------------------------------
OVERDRAW_MORE, ECHO_SHARE, ECHO_SEC, REBIND_STACKS, CLEAVE_SHARE, CLEAVE_TARGETS = 1.25, 0.5, 1.0, 2, 0.2, 2
# ---- slot 3: Bond ----------------------------------------------------------------------------------------------
TEMPO_FASTER, TEMPO_SEC = 0.20, 6.0
SURGE_PER, SURGE_MOST, SURGE_SEC = 0.04, 0.40, 10.0
RHYTHM_MORE = 1.3

MORTAL_STRIKE, CRUSADER_STRIKE, WHIRLWIND = D.rank_at(12294), D.rank_at(35395), D.rank_at(1680)
FROSTBOLT, FIREBALL, LIGHTNING_BOLT, FIRE_BLAST = D.rank_at(116), D.rank_at(133), D.rank_at(403), D.rank_at(2136)
BLINK = 1953
BOUND = {'Frostbolt': (FROSTBOLT, 'frost'), 'Fireball': (FIREBALL, 'fire'),
         'Lightning Bolt': (LIGHTNING_BOLT, 'nature'), 'Fire Blast': (FIRE_BLAST, 'fire')}


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks):
    if picks is None:
        return [{'bound': b, 'spend': 'any'} for b in ('Frostbolt', 'Fireball', 'Lightning Bolt')]
    twin = 'Twin Bind' in {SLOTS[1][picks[1]]}
    bounds = ('Frostbolt', 'Fireball', 'Lightning Bolt') if twin else tuple(BOUND)
    return [{'bound': b, 'spend': s} for b in bounds for s in ('any', 'instant', 'hold')]


def simulate(sim, picks):
    options = candidates(picks)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    p = sim.p
    sp = p.spell_power
    power = max(sp, p.attack_power / 2.0)
    n = sim.target.count
    bound_id, school = BOUND[policy['bound']]
    twin = has('Twin Bind')
    st = {'stacks': 0.0, 'cast_until': 0.0, 'tempo': -1.0, 'surge': 0.0, 'surge_until': -1.0}
    land = sim.melee_land(True)
    swing_land = sim.melee_land(False)

    def per_stack():
        steel = st['stacks'] >= SPELLSTEEL - 1e-6
        if has('Tempered Store'):
            return TEMPERED_STEEL_SEC if steel else TEMPERED_SEC
        return STEEL_STACK_SEC if steel else STACK_SEC

    def gain(k):
        st['stacks'] = min(float(MOST), st['stacks'] + k)

    # ---- the Spellstrike ---------------------------------------------------------------------------------------
    def spellstrike(landed, more=1.0, s_school=None):
        if not rune or landed <= 0:
            return
        s_school = s_school or school
        amount = power * STRIKE * more * landed
        if st['stacks'] >= SPELLSTEEL - 1e-6:
            amount *= SPELLSTEEL_MORE
        if st['surge_until'] > sim.t + 1e-9:
            amount *= 1.0 + st['surge']
        sim.hit('Spellstrike', amount, s_school, 'spell', rune=True, landed=1.0)
        if has('Spellcleave') and n > 1:
            sim.hit('Spellcleave', amount * CLEAVE_SHARE, s_school, 'spell', targets=min(CLEAVE_TARGETS, n - 1),
                    rune=True, landed=1.0)
        if st['stacks'] >= ATTUNED - 1e-6:
            # Twin Bind: both schools' effects, each at half.
            for each, share in (((s_school, 0.5), ('fire', 0.5)) if twin else ((s_school, 1.0),)):
                if each == 'fire':
                    sim.hit('Blade Burn', amount * BURN_SHARE * share, 'fire', 'dot', rune=True)
                if each == 'nature' and n > 1:
                    sim.hit('Spellstrike arc', amount * ARC_SHARE * share, 'nature', 'spell', rune=True, landed=1.0)

    # ---- swings ------------------------------------------------------------------------------------------------
    def swing(s):
        if st['cast_until'] > s.t + 1e-9:
            s.at(st['cast_until'] - s.t, swing)
            return
        s.hit('Auto attack', s.weapon(), 'physical', 'auto')
        spellstrike(swing_land)
        if rune and has('Flurry'):
            gain(FLURRY_CHANCE * swing_land)
        faster = 1.0 + (TEMPO_FASTER if st['tempo'] > s.t + 1e-9 else 0.0)
        s.at(s.hasted(p.weapon[2]) / faster, swing)
    sim.at(0.0, swing)

    # ---- melee abilities ---------------------------------------------------------------------------------------
    def ability(name, amount, targets=1, storm=False):
        def fn(s):
            s.hit(name, amount, 'physical', 'melee', targets=targets)
            if not rune:
                return
            hit = min(targets, n)
            for _ in range(hit):
                spellstrike(land, STORM_MORE if storm else 1.0)
            k = STORM_STACKS if storm and hit >= STORM_ENEMIES else 1
            if has('Critical Edge'):
                k += p.melee_crit * (CRITICAL_EDGE_STACKS - 1)
            gain(k * land)
        return fn

    def mortal_strike():
        return ability('Mortal Strike', sim.normalized() + D.effect(MORTAL_STRIKE, 1))

    def crusader_strike():
        return ability('Crusader Strike', sim.normalized() * 0.75)

    def whirlwind():
        return ability('Whirlwind', sim.normalized(), targets=min(n, 4), storm=True)

    # ---- the Bound Spell ---------------------------------------------------------------------------------------
    def base_hit(spell_id):
        return D.effect(spell_id, 0) + coef(spell_id) * sp

    def bound_cast(spell_id):
        return D.cast_time(spell_id)

    def spend(spent):
        st['stacks'] = max(0.0, st['stacks'] - spent)
        if has('Spellsurge') and spent > 0:
            st['surge'] = min(SURGE_MOST, (st['surge'] if st['surge_until'] > sim.t else 0.0) + SURGE_PER * spent)
            st['surge_until'] = sim.t + SURGE_SEC
        if has('Battle Tempo') and spent > 0:
            st['tempo'] = sim.t + TEMPO_SEC

    def cast_bound(spell_id, sch, name):
        cast = bound_cast(spell_id)
        more = 1.0
        stored = 0.0
        if rune and cast <= 0:
            if st['stacks'] >= INSTANT_COST - 1e-6:
                spend(INSTANT_COST)
                more = INSTANT_MORE
                stored = power * STORED_POWER * INSTANT_COST
            sim.use(name, lambda s: s.hit(name, base_hit(spell_id) * more + stored, sch, 'spell'),
                    cooldown=D.cooldown(spell_id))
            return
        left = cast
        if rune and st['stacks'] > 0:
            stored = st['stacks'] * per_stack()
            used = min(st['stacks'], -(-cast // per_stack())) if stored >= cast else st['stacks']
            left = max(0.0, cast - used * per_stack())
            if left <= 1e-9 and has('Overdraw'):
                more *= OVERDRAW_MORE
            spend(used)
            stored = power * STORED_POWER * used
        st['cast_until'] = sim.t + sim.hasted(left)
        sim.use(name, lambda s: s.hit(name, base_hit(spell_id) * more + stored, sch, 'spell'), cast=left,
                cooldown=D.cooldown(spell_id))

    st['last_unleashed'] = None

    def unleash():
        spells = [(bound_id, school, policy['bound'])]
        if twin:
            spells.append((FIRE_BLAST, 'fire', 'Fire Blast'))
        more = UNLEASHED_MORE
        if has('Elemental Rhythm'):
            more *= RHYTHM_MORE
        burst_school = school

        def fire(s, share=1.0):
            for spell_id, sch, name in spells:
                s.hit('Unleashed ' + name, base_hit(spell_id) * more * share, sch, 'spell')
            s.hit('Unleashed burst', power * BURST * share, burst_school, 'spell', rune=True, landed=1.0)
        sim.use('Unleashed', fire)
        if has('Spell Echo'):
            sim.at(ECHO_SEC, lambda s: fire(s, ECHO_SHARE))
        spend(MOST)
        if has('Lingering Charge'):
            gain(LINGERING_LEFT)
        if has('Rebind'):
            gain(REBIND_STACKS)

    def blink(s):
        gain(BLINKSTEP_STACKS)

    def rotation(sim):
        if rune and st['stacks'] >= MOST - 1e-6:
            return unleash
        if rune and has('Blinkstep') and sim.ready('Blink') and st['stacks'] <= MOST - BLINKSTEP_STACKS:
            return lambda: sim.use('Blink', blink, cooldown=D.cooldown(BLINK))
        if sim.ready('Mortal Strike'):
            return lambda: sim.use('Mortal Strike', mortal_strike(), cooldown=D.cooldown(MORTAL_STRIKE))
        if sim.ready('Whirlwind'):
            return lambda: sim.use('Whirlwind', whirlwind(), cooldown=D.cooldown(WHIRLWIND))
        if sim.ready('Crusader Strike'):
            return lambda: sim.use('Crusader Strike', crusader_strike(), cooldown=D.cooldown(CRUSADER_STRIKE))
        if twin and sim.ready('Fire Blast') and policy['spend'] != 'hold' and st['stacks'] >= INSTANT_COST:
            return lambda: cast_bound(FIRE_BLAST, 'fire', 'Fire Blast')
        if not sim.ready(policy['bound']):
            return None
        cast = bound_cast(bound_id)
        if rune and policy['spend'] == 'hold':
            return None
        if rune and policy['spend'] == 'instant':
            need = INSTANT_COST if cast <= 0 else cast / per_stack()
            if st['stacks'] + 1e-6 < need:
                return None
        return lambda: cast_bound(bound_id, school, policy['bound'])

    sim.run(rotation)
    return sim
