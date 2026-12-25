"""Rune of the Kindled Effigy (94), damage, new on 2026-12-25 (shaman-runes, drafts/new-fire.md): the single-target
fire caster of the Shaman pair (the Magma Heart the AoE one). Three choices a slot (1 the pack, 2 one enemy, 3 how it
plays). src/runes.cpp's Kindled Effigy section (the numbers here are the server's, by the same names).

Profile 'healer' (TITAN_SIM_CONTROL=1: the ranged sheet, 3000 spell power). The kit (no rune) is the Magma Heart's
Elemental kit: Flame Shock kept up, Lava Burst on cooldown, Chain Lightning on cooldown, Lightning Bolt the filler (in
the pack it may also keep Flame Shock on every enemy: the best of both is played), and Searing Totem kept down (its
Attack every 2.2 sec at the Hero's target: its rank at 60's).

The rune:
- Searing Totem becomes the Kindled Effigy (the same button, the fire totem, 1 min): every BOLT_EVERY sec it hurls an
  Effigy Bolt at the Hero's target, BOLT_POWER of their Fire spell power, HEAT_STEP more a Heat.
- Heat (the Hero's, HEAT_MOST at most): each Fire hit of the Hero's on an enemy stokes 1 (Lava Burst LAVA_BURST_HEAT;
  every Flame Shock tick, on every enemy, 1). The Effigy's own hits never stoke it. It cools: 1 Heat every COOL_EVERY
  sec, always (Slow Burn: never in combat).
- Blazing: a Lava Burst that lands on the Effigy's target with BLAZING_HEAT Heat (its own 3 stoked first) makes the
  Effigy hurl a Lava Bolt: LAVA_BOLT_POWER of Fire spell power.

Tuned on the control sheet untuned (2026-12-25), from the draft (changes from it marked in runes.cpp):
- The core: the bolt 10% (draft 20%) and the Lava Bolt 60% (draft 100%): with the draft's the rune doubled the kit
  (5.6K single), the target 4K.
- It cools always, 1 every 3 sec (draft: after 4 sec without a Fire hit): Flame Shock's ticks every 3 sec kept the
  draft's Heat at 10 the whole fight, and the play slot's three did nothing.
- Spitfire 40% (draft 50%: 10% ahead in the pack). Wildfire Idol: each bolt, while an enemy near the target lacks the
  Hero's Flame Shock, a second bolt (300%; 200% before the plan's re-solve) flies at it and lights it (draft: the
  Flame Shock only, 5% behind). Effigy Nova 200% of the bolt (draft 150%).
- Walking Flame: no weaker (draft 10%): nobody moves in the sim, so it was a trap by its 10%; its worth is the Effigy
  staying in reach.

Approximations:
- Expected values: a hit's stoking scaled by its chance to land; Heat is a fraction.
- The pack stands clumped about the target: Spitfire's 5 yards and the Nova's 8 reach all 5.
- The Effigy stands in reach of the target (Walking Flame's worth, moving, is not simulated).
- Rune power: the Effigy's bolts, the Lava Bolt and the Nova are rune strikes (x2, crit, always land); the Hero's
  spells x1.3. Searing Totem's Attack is the kit's.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 94, 'Kindled Effigy', 'damage', 'healer'
SLOTS = [
    ['Spitfire', 'Wildfire Idol', 'Effigy Nova'],
    ['White Heat', 'Branding Bolts', 'Stoked Fury'],
    ['Quick Kindling', 'Slow Burn', 'Walking Flame'],
]

# ---- the core (runes.cpp EFFIGY_MS, BOLT_EVERY_MS, BOLT_POWER, HEAT_STEP, HEAT_MOST, LAVA_BURST_HEAT, COOL_EVERY_MS,
# BLAZING_HEAT, LAVA_BOLT_POWER) ---------------------------------------------------------------------------------------
EFFIGY_SEC, BOLT_EVERY, BOLT_POWER, HEAT_STEP = 60.0, 2.0, 0.10, 0.10
HEAT_MOST, LAVA_BURST_HEAT, COOL_EVERY = 10, 3, 3.0
BLAZING_HEAT, LAVA_BOLT_POWER = 10, 0.60
# ---- slot 1, the pack: Spitfire (the bolts splash SPITFIRE_SHARE onto every other enemy within 5 yards of their
# target); Wildfire Idol (with each bolt, a second, WILDFIRE_SHARE of it, at an enemy within 10 yards of its target
# without the Hero's Flame Shock, lighting it);
# Effigy Nova (a bolt with BLAZING_HEAT Heat explodes on every enemy within 8 yards of its target, NOVA_SHARE of a bolt,
# and the Heat drops to NOVA_LEFT) ------------------------------------------------------------------------------------
SPITFIRE_SHARE = 0.4
WILDFIRE_SHARE = 3.0           # runes.cpp WILDFIRE_IDOL_SHARE (2.0 before the plan's re-solve: 8% under Nova)
NOVA_SHARE, NOVA_LEFT = 2.0, 5
# ---- slot 2, one enemy: White Heat (Heat up to WHITE_HEAT_MOST); Branding Bolts (each bolt: its target takes
# BRANDING_STEP more of the Hero's Fire damage for BRANDING_SEC sec, up to BRANDING_MOST); Stoked Fury (Lava Burst
# stokes STOKED_HEAT, the Lava Bolt STOKED_MORE as strong) --------------------------------------------------------------
WHITE_HEAT_MOST = 15
BRANDING_STEP, BRANDING_MOST, BRANDING_SEC = 0.02, 0.10, 6.0
STOKED_HEAT, STOKED_MORE = 5, 1.5
# ---- slot 3, how it plays: Quick Kindling (Flame Shock's ticks stoke QUICK_TICK_HEAT; it cools twice as fast);
# Slow Burn (it never cools in combat; a Fire hit stokes only every other time); Walking Flame (the Effigy follows the
# Hero, 4 yards behind) -------------------------------------------------------------------------------------------------
QUICK_TICK_HEAT, QUICK_COOL = 2, 2.0

FLAME_SHOCK, LAVA_BURST, CHAIN = D.rank_at(8050), D.rank_at(51505), D.rank_at(421)
BOLT = D.rank_at(403)
SEARING_ATTACK, SEARING_EVERY = D.rank_at(3606), 2.2
CHAIN_TARGETS = D.row(CHAIN)[D.E['ChainTarget']] or 3
CHAIN_JUMP = 0.7
SHOCK_SEC = D.cooldown(FLAME_SHOCK)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def simulate(sim, picks):
    options = [{'spread': spread} for spread in ((False, True) if sim.target.count > 1 else (False,))]
    best = options[0]
    if len(options) > 1:
        def trial(pol):
            s = Sim(sim.p, sim.target, sim.duration)
            s.kit_sources, s.rune_scale, s.amplify, s.kit_bonus = (sim.kit_sources, sim.rune_scale, sim.amplify,
                                                                   sim.kit_bonus)
            return sum(play(s, picks, pol).damage.values())
        best = max(options, key=trial)
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp, n = sim.p.spell_power, sim.target.count
    enemies = list(range(n))
    most = WHITE_HEAT_MOST if has('White Heat') else HEAT_MOST
    shock = {}                                  # enemy -> its Flame Shock {'until'}
    st = sim.state
    st.update(heat=0.0, effigy_until=-1.0, brand=0.0, brand_until=-1.0, totem_until=-1.0)

    def branded(e):
        """Branding Bolts: the target's more Fire damage taken from the Hero."""
        if e == 0 and st['brand_until'] > sim.t + 1e-9:
            return 1.0 + st['brand']
        return 1.0

    def stoke(amount):
        if not rune:
            return
        if has('Slow Burn'):
            amount *= 0.5                       # every other hit
        st['heat'] = min(float(most), st['heat'] + amount)

    def cool(s):
        if not has('Slow Burn'):
            st['heat'] = max(0.0, st['heat'] - 1.0)

    def shocked(e):
        d = shock.get(e)
        return d is not None and d['until'] > sim.t + 1e-9

    def apply_shock(e, direct):
        if direct:
            landed = sim.spell_land()
            sim.hit('Flame Shock', (D.effect(FLAME_SHOCK, 0) + coef(FLAME_SHOCK) * sp) * branded(e), 'fire', 'spell')
            stoke(landed)
        d = {'until': sim.t + D.duration(FLAME_SHOCK)}
        shock[e] = d
        tick_amount = D.effect(FLAME_SHOCK, 1) + coef(FLAME_SHOCK, 'dot') * sp

        def tick(s):
            if shock.get(e) is not d or s.t > d['until'] + 1e-6:
                return
            s.hit('Flame Shock', tick_amount * branded(e), 'fire', 'dot')
            stoke(QUICK_TICK_HEAT if has('Quick Kindling') else 1)
            s.at(3.0, tick)
        sim.at(3.0, tick)

    def cast_shock(e):
        def act():
            sim.use('Flame Shock', lambda s: apply_shock(e, True))
            sim.start_cooldown('Shock', SHOCK_SEC)
        return act

    # ---- the Effigy ------------------------------------------------------------------------------------------------
    def rune_hit(source, amount, targets=1):
        if amount > 0 and targets > 0:
            sim.hit(source, amount, 'fire', 'spell', targets=targets, rune=True, landed=1.0)

    def bolt_tick(until):
        def fn(s):
            if s.t > until + 1e-6 or abs(until - st['effigy_until']) > 1e-6:
                return
            bolt = sp * BOLT_POWER * (1.0 + HEAT_STEP * st['heat'])
            if has('Effigy Nova') and st['heat'] >= BLAZING_HEAT - 1e-6:
                rune_hit('Effigy Nova', bolt * NOVA_SHARE * branded(0))
                rune_hit('Effigy Nova', bolt * NOVA_SHARE, n - 1)
                st['heat'] = min(st['heat'], float(NOVA_LEFT))
            else:
                rune_hit('Effigy Bolt', bolt * branded(0))
                if has('Spitfire'):
                    rune_hit('Effigy Bolt', bolt * SPITFIRE_SHARE, n - 1)
            if has('Branding Bolts'):
                held = st['brand'] if st['brand_until'] > s.t + 1e-9 else 0.0
                st['brand'] = min(BRANDING_MOST, held + BRANDING_STEP)
                st['brand_until'] = s.t + BRANDING_SEC
            if has('Wildfire Idol'):             # a second bolt at an enemy without the Hero's Flame Shock, lit
                for e in enemies[1:]:
                    if not shocked(e):
                        rune_hit('Effigy Bolt', bolt * WILDFIRE_SHARE)
                        apply_shock(e, False)
                        break
            s.at(BOLT_EVERY, fn)
        return fn

    def plant_effigy(s):
        st['effigy_until'] = s.t + EFFIGY_SEC
        s.at(BOLT_EVERY, bolt_tick(st['effigy_until']))

    def searing_tick(until):
        def fn(s):
            if s.t > until + 1e-6:
                return
            s.hit('Searing Totem', D.effect(SEARING_ATTACK, 0) + coef(SEARING_ATTACK) * sp, 'fire', 'spell')
            s.at(SEARING_EVERY, fn)
        return fn

    def plant_searing(s):
        st['totem_until'] = s.t + D.duration(D.rank_at(3599))
        s.at(SEARING_EVERY, searing_tick(st['totem_until']))

    # ---- the Hero's spells -----------------------------------------------------------------------------------------
    def lava_burst(s):
        lit = shocked(0)
        landed = s.spell_land()
        s.hit('Lava Burst', (D.effect(LAVA_BURST, 0) + coef(LAVA_BURST) * sp) * branded(0), 'fire', 'spell',
              crit=1.0 if lit else None)
        stoke((STOKED_HEAT if has('Stoked Fury') else LAVA_BURST_HEAT) * landed)
        if rune and st['effigy_until'] > s.t + 1e-9 and st['heat'] >= BLAZING_HEAT - 1e-6:
            rune_hit('Lava Bolt', sp * LAVA_BOLT_POWER * (STOKED_MORE if has('Stoked Fury') else 1.0) * landed
                     * branded(0))

    def chain(s):
        base = D.effect(CHAIN, 0) + coef(CHAIN) * sp
        for k, e in enumerate(enemies[:CHAIN_TARGETS]):
            s.hit('Chain Lightning', base * CHAIN_JUMP ** k, 'nature', 'spell')

    def bolt(s):
        s.hit('Lightning Bolt', D.effect(BOLT, 0) + coef(BOLT) * sp, 'nature', 'spell')

    if rune:
        sim.every(COOL_EVERY / (QUICK_COOL if has('Quick Kindling') else 1.0), cool)

    def rotation(sim):
        if rune and st['effigy_until'] <= sim.t + 1e-9:
            return lambda: sim.use('Kindled Effigy', plant_effigy)
        if not rune and st['totem_until'] <= sim.t + 1e-9:
            return lambda: sim.use('Searing Totem', plant_searing)
        if sim.ready('Shock') and (not shocked(0) or shock[0]['until'] - sim.t < 2.0):
            return cast_shock(0)
        if sim.ready('Lava Burst') and shocked(0):
            return lambda: sim.use('Lava Burst', lava_burst, cast=D.cast_time(LAVA_BURST),
                                   cooldown=D.cooldown(LAVA_BURST))
        if sim.ready('Chain Lightning'):
            return lambda: sim.use('Chain Lightning', chain, cast=D.cast_time(CHAIN), cooldown=D.cooldown(CHAIN))
        if policy['spread'] and sim.ready('Shock'):
            for e in enemies[1:]:
                if not shocked(e):
                    return cast_shock(e)
        return lambda: sim.use('Lightning Bolt', bolt, cast=D.cast_time(BOLT))

    sim.run(rotation)
    return sim
