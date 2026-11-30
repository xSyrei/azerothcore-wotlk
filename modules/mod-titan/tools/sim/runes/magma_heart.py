"""Rune of the Magma Heart (73; rune-rework/73_MagmaHeart.md): the Elemental Shaman's AoE rune.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60; TITAN_SIM_PROFILE=equal plays the same
caster numbers).

The rune (src/runes.cpp, the Magma Heart's section; MAGMA_* there):
- Chain Lightning and Lightning Bolt: each enemy they strike that burns with the Hero's Flame Shock adds a Magma to
  the Heart (a buff on the Hero, MAGMA_MOST at most).
- Lava Burst on an enemy burning with the Hero's Flame Shock erupts: ERUPT_BASE + ERUPT_PER a Magma of spell power
  as Fire damage to every enemy within 8 yards of it (ERUPT_TARGETS at most), the Magma spent, and leaves a Lava Pool
  there for POOL_SEC: POOL_POWER of spell power a second to every enemy in it; every enemy in it without the Hero's
  Flame Shock catches it (the aura only, its full 18 sec).
- Lava Burst crits a Flame Shocked enemy (Unit.cpp: 100%), rune or not.

The kit (no rune): Flame Shock kept up, Lava Burst on cooldown, Chain Lightning on cooldown, Lightning Bolt the
filler; in the pack it may also keep Flame Shock on every enemy (the shock's 6 sec cooldown): the best of those is
played. Earth Shock and Thunderstorm when an option needs them (rune or not: the same Hero).

Data (data.py, the patched Spell.dbc at 60): Flame Shock 29228 (309 + 21.4%; 86 + 10% a tick, 6 ticks of 3 sec; 6 sec
shock cooldown), Lava Burst 51505 (a Hero's first rank from 55: 1151 + 57.1%, 2 sec, 8 sec), Chain Lightning 10605
(534 + 57.1%, 2 sec, 6 sec, 3 targets, 70% a jump), Lightning Bolt 15208 (452 + 71.4%, 2.5 sec), Earth Shock 10414
(531 + 38.6%, the shocks' 6 sec), Thunderstorm 51490 (the ranged capstone: 590, 45 sec, every enemy within 10 yards).

Approximations:
- Expected values; bolts land as their cast ends; the rune's strikes land at once.
- Pack: 5 enemies within 8 yards of each other (every eruption and pool holds all five); Lava Burst on enemy 0.
- Rune power: the eruption, the pool and Aftershock are rune strikes (x2, crit, always land); the Hero's spells x1.3.
- Elemental Mastery (a talent: the Heart filled) is not in the kit.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 73, 'The Magma Heart', 'damage', 'healer'
SLOTS = [
    ['Overcharge', 'Smoldering Core', 'Earthen Core', 'Thunderous Heart', 'Fulgurite'],
    ['Violent Eruption', 'Molten Core', 'Surging Magma', 'Aftershock', 'Flowing Lava'],
    ['Searing Pool', 'Obsidian Pool', 'Shocking Pool', 'Conductive Pool', 'Heartfire Pool'],
]

# ---- the core -------------------------------------------------------------------------------------------------
MAGMA_MOST = 10
ERUPT_BASE, ERUPT_PER, ERUPT_TARGETS = 0.40, 0.18, 8      # of spell power, every enemy within 8 yards
POOL_SEC, POOL_POWER, POOL_TARGETS = 8.0, 0.05, 8         # a second, every enemy in the pool
# ---- slot 1: Overload -----------------------------------------------------------------------------------------
OVERCHARGE_CRIT = 3                    # a critical Chain Lightning or Lightning Bolt hit adds 3
SMOLDER_EVERY = 1.0                    # Flame Shock's ticks: a Magma, at most 1 a second
EARTHEN_MAGMA = 3                      # Earth Shock on a Flame Shocked enemy
THUNDER_FILLS = True                   # Thunderstorm fills the Heart
FULGURITE_MAGMA = 2                    # Lightning Bolt adds 2
# ---- slot 2: Eruption -----------------------------------------------------------------------------------------
VIOLENT_MORE = 1.30
SURGE_CASTS = 2                        # Surging Magma: the next 2 Chain Lightnings or Lightning Bolts instant
MOLTEN_CORE_MORE = 1.60                # to Lava Burst's own target
AFTERSHOCK_SEC, AFTERSHOCK_SHARE = 2.0, 0.35
FLOWING_CUT = 3.0                      # Lava Burst's cooldown 3 sec shorter
# ---- slot 3: Pool ---------------------------------------------------------------------------------------------
SEARING_POOL = 2.0
OBSIDIAN_MORE = 1.10                   # enemies in the pool take 10% more of the Hero's Fire damage
SHOCKING_MORE = 1.60                   # the Hero's Flame Shock on enemies in a pool
CONDUCTIVE_JUMPS = 2                   # Chain Lightning on an enemy in a pool: 2 more
HEARTFIRE_AT, HEARTFIRE_EVERY = 2, 2   # every 2 sec the pool burns 2 or more: a Magma

FLAME_SHOCK, LAVA_BURST, CHAIN = D.rank_at(8050), D.rank_at(51505), D.rank_at(421)
BOLT, EARTH_SHOCK, THUNDERSTORM = D.rank_at(403), D.rank_at(8042), D.rank_at(51490)
CHAIN_TARGETS = D.row(CHAIN)[D.E['ChainTarget']] or 3
CHAIN_JUMP = 0.7
SHOCK_SEC = D.cooldown(FLAME_SHOCK)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    return [{'spread': spread} for spread in ((False, True) if count > 1 else (False,))]


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp = sim.p.spell_power
    crit = sim.p.spell_crit
    enemies = list(range(sim.target.count))
    shock = {}                                  # enemy -> its Flame Shock {'until', 'tick'}
    st = {'magma': 0.0, 'pools': [], 'smolder_at': -9.0, 'surge': 0}

    def obsidian():
        return OBSIDIAN_MORE if has('Obsidian Pool') and pooled() else 1.0

    def strike(source, amount, victims):
        if amount > 0 and victims > 0:
            sim.hit(source, amount * obsidian(), 'fire', 'spell', targets=victims, rune=True, landed=1.0)

    def shocked(e):
        d = shock.get(e)
        return d is not None and d['until'] > sim.t + 1e-9

    def pooled():
        return any(p['until'] > sim.t + 1e-9 for p in st['pools'])      # the pack stands together

    def add_magma(n):
        if rune and n > 0:
            st['magma'] = min(MAGMA_MOST, st['magma'] + n)

    def apply_shock(e, direct):
        if direct:
            sim.hit('Flame Shock', D.effect(FLAME_SHOCK, 0) + coef(FLAME_SHOCK) * sp, 'fire', 'spell')
        d = {'until': sim.t + D.duration(FLAME_SHOCK), 'tick': D.effect(FLAME_SHOCK, 1) + coef(FLAME_SHOCK, 'dot') * sp}
        shock[e] = d

        def tick(s):
            if shock.get(e) is not d or s.t > d['until'] + 1e-6:
                return
            more = SHOCKING_MORE if has('Shocking Pool') and pooled() else 1.0
            s.hit('Flame Shock', d['tick'] * more * obsidian(), 'fire', 'dot')
            if has('Smoldering Core') and s.t - st['smolder_at'] >= SMOLDER_EVERY - 1e-6:
                st['smolder_at'] = s.t
                add_magma(1)
            s.at(3.0, tick)
        sim.at(3.0, tick)

    def cast_shock(e):
        def act():
            sim.use('Flame Shock', lambda s: apply_shock(e, True))
            sim.start_cooldown('Shock', SHOCK_SEC)
        return act

    # ---- the Heart's eruption and its pool -----------------------------------------------------------------------
    def pool_tick(p):
        def fn(s):
            if p['until'] < s.t - 1e-6 or p not in st['pools']:
                return
            victims = min(len(enemies), POOL_TARGETS)
            power = POOL_POWER * (SEARING_POOL if has('Searing Pool') else 1.0)
            strike('Lava Pool', sp * power, victims)
            for e in enemies[:victims]:
                if not shocked(e):
                    apply_shock(e, False)
            p['ticks'] += 1
            if has('Heartfire Pool') and victims >= HEARTFIRE_AT and p['ticks'] % HEARTFIRE_EVERY == 0:
                add_magma(1)
            s.at(1.0, fn)
        return fn

    def erupt(s):
        m = st['magma']
        victims = min(len(enemies), ERUPT_TARGETS)
        amount = sp * (ERUPT_BASE + ERUPT_PER * m) * (VIOLENT_MORE if has('Violent Eruption') else 1.0)
        main = amount * (MOLTEN_CORE_MORE if has('Molten Core') else 1.0)
        strike('Eruption', main, 1)
        strike('Eruption', amount, victims - 1)
        if has('Aftershock'):
            def after(s2):
                strike('Aftershock', main * AFTERSHOCK_SHARE, 1)
                strike('Aftershock', amount * AFTERSHOCK_SHARE, victims - 1)
            s.at(AFTERSHOCK_SEC, after)
        p = {'until': s.t + POOL_SEC, 'ticks': 0}
        st['pools'] = [p]                       # one pool: a new eruption moves it
        for e in enemies[:victims]:
            if not shocked(e):
                apply_shock(e, False)
        s.at(1.0, pool_tick(p))
        if has('Surging Magma'):
            st['surge'] = SURGE_CASTS
        st['magma'] = 0.0

    # ---- the Hero's spells ---------------------------------------------------------------------------------------
    def lava_burst(s):
        lit = shocked(0)
        s.hit('Lava Burst', (D.effect(LAVA_BURST, 0) + coef(LAVA_BURST) * sp) * obsidian(), 'fire', 'spell',
              crit=1.0 if lit else None)
        if rune and lit:
            erupt(s)

    def chain(s):
        jumps = CHAIN_TARGETS + (CONDUCTIVE_JUMPS if has('Conductive Pool') and pooled() else 0)   # while it burns
        base = D.effect(CHAIN, 0) + coef(CHAIN) * sp
        for n, e in enumerate(enemies[:jumps]):
            s.hit('Chain Lightning', base * CHAIN_JUMP ** n, 'nature', 'spell')
            if shocked(e):
                add_magma(1 + (OVERCHARGE_CRIT - 1) * crit if has('Overcharge') else 1)

    def bolt(s):
        s.hit('Lightning Bolt', D.effect(BOLT, 0) + coef(BOLT) * sp, 'nature', 'spell')
        if shocked(0):
            n = FULGURITE_MAGMA if has('Fulgurite') else 1
            add_magma(n + (OVERCHARGE_CRIT - 1) * crit if has('Overcharge') else n)

    def earth_shock(s):
        s.hit('Earth Shock', D.effect(EARTH_SHOCK, 1) + coef(EARTH_SHOCK) * sp, 'nature', 'spell')
        if shocked(0):
            add_magma(EARTHEN_MAGMA)

    def thunderstorm(s):
        s.hit('Thunderstorm', D.effect(THUNDERSTORM, 0) + coef(THUNDERSTORM) * sp, 'nature', 'spell',
              targets=len(enemies))
        add_magma(MAGMA_MOST)

    def surged(seconds):
        if st['surge']:
            st['surge'] -= 1
            return 0.0
        return seconds

    def rotation(sim):
        if sim.ready('Shock') and (not shocked(0) or shock[0]['until'] - sim.t < 2.0):
            return cast_shock(0)
        if has('Thunderous Heart') and sim.ready('Thunderstorm'):
            return lambda: sim.use('Thunderstorm', thunderstorm, cooldown=D.cooldown(THUNDERSTORM))
        if sim.ready('Lava Burst') and shocked(0):
            return lambda: sim.use('Lava Burst', lava_burst, cast=D.cast_time(LAVA_BURST),
                                   cooldown=D.cooldown(LAVA_BURST) - (FLOWING_CUT if has('Flowing Lava') else 0.0))
        if sim.ready('Chain Lightning'):
            return lambda: sim.use('Chain Lightning', chain, cast=surged(D.cast_time(CHAIN)),
                                   cooldown=D.cooldown(CHAIN))
        if policy['spread'] and sim.ready('Shock'):
            for e in enemies[1:]:
                if not shocked(e):
                    return cast_shock(e)
        if has('Earthen Core') and sim.ready('Shock') and shocked(0):
            def act():
                sim.use('Earth Shock', earth_shock)
                sim.start_cooldown('Shock', SHOCK_SEC)
            return act
        return lambda: sim.use('Lightning Bolt', bolt, cast=surged(D.cast_time(BOLT)))

    sim.run(rotation)
    return sim
