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
- The opener: 3 sec out of combat fill the Heart (MAGMA_MOST), the pull's first eruption spends it (15 sec window).

Reworked lightly on 2026-12-25 (.agents/plans/shaman-runes, drafts/magma-heart.md): the eruption slot is three
different bursts, measured on the mean of one enemy and the pack (each leads one of them by about 8%): Aftershock
35% (was 32%; struck as the Eruption, one meter line), Seismic Eruption (new, in Violent Eruption's place: 12 yards,
10% more for each enemy struck; the draft's 5% left it behind), Molten Core 70%. Conductive Pool raised (30% more
Chain Lightning on enemies in the pool), Smoldering Core 2 Magma a second at most (was 1).

The kit (no rune): Flame Shock kept up, Lava Burst on cooldown, Chain Lightning on cooldown, Lightning Bolt the
filler; in the pack it may also keep Flame Shock on every enemy (the shock's 6 sec cooldown): the best of those is
played.

Data (data.py, the patched Spell.dbc at 60): Flame Shock 29228 (309 + 21.4%; 86 + 10% a tick, 6 ticks of 3 sec; 6 sec
shock cooldown), Lava Burst 51505 (a Hero's first rank from 55: 1151 + 57.1%, 2 sec, 8 sec), Chain Lightning 10605
(534 + 57.1%, 2 sec, 6 sec, 3 targets, 70% a jump), Lightning Bolt 15208 (452 + 71.4%, 2.5 sec), Earth Shock 10414
(531 + 38.6%, the shocks' 6 sec).

Approximations:
- Expected values; bolts land as their cast ends; the rune's strikes land at once.
- Pack: 5 enemies within 8 yards of each other (every eruption and pool holds all five); Lava Burst on enemy 0.
- Rune power: the eruption, the pool and Aftershock are rune strikes (x2, crit, always land); the Hero's spells x1.3.
- Elemental Mastery is not in the kit (the rune no longer answers it).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 73, 'The Magma Heart', 'damage', 'healer'
SLOTS = [                              # three a slot (2026-12-25, shaman-runes step 4): burst, sustained, how it plays
    ['Aftershock', 'Seismic Eruption', 'Molten Core'],
    ['Searing Pool', 'Conductive Pool', 'Obsidian Pool'],
    ['Fulgurite', 'Smoldering Core', 'Flowing Lava'],
]

# ---- the core -------------------------------------------------------------------------------------------------
MAGMA_MOST = 10
ERUPT_BASE, ERUPT_PER, ERUPT_TARGETS = 0.40, 0.18, 8      # of spell power, every enemy within 8 yards
POOL_SEC, POOL_POWER, POOL_TARGETS = 8.0, 0.05, 8         # a second, every enemy in the pool
# ---- slot 1: burst (the eruption) -----------------------------------------------------------------------------
AFTERSHOCK_SEC, AFTERSHOCK_SHARE = 2.0, 0.35   # MAGMA_AFTERSHOCK_MS, MAGMA_AFTERSHOCK_SHARE (shown as Eruption)
MOLTEN_CORE_MORE = 1.70                # MOLTEN_CORE_MORE: to Lava Burst's own target
SEISMIC_STEP = 0.10                    # SEISMIC_STEP: 10% more for each enemy it strikes (12 yards: all 5 here)
# ---- slot 2: sustained (the pool) -----------------------------------------------------------------------------
SEARING_POOL = 1.8                     # SEARING_POOL_MORE
CONDUCTIVE_JUMPS = 20                  # Chain Lightning jumps to every enemy in reach while the pool burns (94203)
CONDUCTIVE_MORE = 1.3                  # CONDUCTIVE_MORE: and deals 30% more to enemies in the pool
OBSIDIAN_MORE = 1.15                   # OBSIDIAN_MORE: enemies in the pool take 15% more of the Hero's Fire damage
# ---- slot 3: how the build plays (how the Heart fills and empties) -------------------------------------------
FULGURITE_MAGMA = 2                    # FULGURITE_MAGMA: Lightning Bolt adds 2
SMOLDER_EVERY = 0.5                    # SMOLDERING_CORE_MS: Flame Shock's ticks, a Magma, at most 2 a second
FLOWING_CUT = 5.0                      # Lava Burst's cooldown 5 sec shorter (its marker, 94190)

FLAME_SHOCK, LAVA_BURST, CHAIN = D.rank_at(8050), D.rank_at(51505), D.rank_at(421)
BOLT = D.rank_at(403)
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
    enemies = list(range(sim.target.count))
    shock = {}                                  # enemy -> its Flame Shock {'until', 'tick'}
    st = {'magma': float(MAGMA_MOST) if rune else 0.0, 'pools': [], 'smolder_at': -9.0}  # the opener: a full Heart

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
            s.hit('Flame Shock', d['tick'] * obsidian(), 'fire', 'dot')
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
            s.at(1.0, fn)
        return fn

    def erupt(s):
        m = st['magma']
        victims = min(len(enemies), ERUPT_TARGETS)
        amount = sp * (ERUPT_BASE + ERUPT_PER * m) * (1.0 + SEISMIC_STEP * victims if has('Seismic Eruption')
                                                       else 1.0)
        main = amount * (MOLTEN_CORE_MORE if has('Molten Core') else 1.0)
        strike('Eruption', main, 1)
        strike('Eruption', amount, victims - 1)
        if has('Aftershock'):             # one meter line: the server strikes it as the eruption's own spell
            def after(s2):
                strike('Eruption', main * AFTERSHOCK_SHARE, 1)
                strike('Eruption', amount * AFTERSHOCK_SHARE, victims - 1)
            s.at(AFTERSHOCK_SEC, after)
        p = {'until': s.t + POOL_SEC}
        st['pools'] = [p]                       # one pool: a new eruption moves it
        for e in enemies[:victims]:
            if not shocked(e):
                apply_shock(e, False)
        s.at(1.0, pool_tick(p))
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
        more = CONDUCTIVE_MORE if has('Conductive Pool') and pooled() else 1.0    # the pack stands in the pool
        for n, e in enumerate(enemies[:jumps]):
            s.hit('Chain Lightning', base * CHAIN_JUMP ** n * more, 'nature', 'spell')
            if shocked(e):
                add_magma(1)

    def bolt(s):
        s.hit('Lightning Bolt', D.effect(BOLT, 0) + coef(BOLT) * sp, 'nature', 'spell')
        if shocked(0):
            add_magma(FULGURITE_MAGMA if has('Fulgurite') else 1)

    def rotation(sim):
        if sim.ready('Shock') and (not shocked(0) or shock[0]['until'] - sim.t < 2.0):
            return cast_shock(0)
        if sim.ready('Lava Burst') and shocked(0):
            return lambda: sim.use('Lava Burst', lava_burst, cast=D.cast_time(LAVA_BURST),
                                   cooldown=D.cooldown(LAVA_BURST) - (FLOWING_CUT if has('Flowing Lava') else 0.0))
        if sim.ready('Chain Lightning'):
            return lambda: sim.use('Chain Lightning', chain, cast=D.cast_time(CHAIN),
                                   cooldown=D.cooldown(CHAIN))
        if policy['spread'] and sim.ready('Shock'):
            for e in enemies[1:]:
                if not shocked(e):
                    return cast_shock(e)
        return lambda: sim.use('Lightning Bolt', bolt, cast=D.cast_time(BOLT))

    sim.run(rotation)
    return sim
