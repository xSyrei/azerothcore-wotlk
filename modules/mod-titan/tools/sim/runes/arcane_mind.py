"""Rune of Arcane Mind (34), ranged spell damage (its third rework: .agents/plans/mage-runes-v3/
mage-runes-v3.ARCANE.md): src/runes.cpp Pressure, MindPressure, MindTick, UnleashMind, MindCollapse,
MindBlastBurn, MindBlastCast, MindBlast, MindMissile, MindExplosion, MindBarrage, MindBarrageHit; spell scripts
spell_titan_rune_arcane_blast, _arcane_explosion, _arcane_missile, _arcane_barrage and _mind_unbound.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60, 381 mana per 5 sec). Level 60.

The kit: Arcane Blast (30451), Arcane Missiles (25345), Arcane Barrage (44425) and, in a pack, Arcane Explosion
(10202). Arcane Blast's buff (36032: 15% Arcane damage a stack, 4, 6 sec) goes as Missiles or Barrage is cast.
Without the rune: 4 Arcane Blasts, then Barrage or Missiles (the better, by trial); in a pack Arcane Explosion spam;
its mana not modelled (a Hero's costs are 35% of the game's: they hardly dent the pool).

The rune (mana modelled: the burns are the rune's own, the core costs left out):
- Pressure: Arcane damage up to 60% more as the mana falls, all of it at 20% or less (Mind Unbound: held at 60%).
- Arcane Blast burns 5% of maximum mana, 2% more a stack of its own buff (it needs it); Arcane Explosion 4%.
- Arcane Missiles: free, 2% of maximum mana back a missile. Arcane Barrage: spends 15% (what is left, at most),
  clears Arcane Blast's stacks.
- Mind Unbound (90 sec): all the mana back; 8 sec of free Arcane spells, instant Arcane Blasts, each echoed for 50%
  (Mind Echo, a rune strike, no crit), Pressure held at 60%.
Options: SLOTS below.

Approximations: the pack is 5 enemies within 8 yards of the target; the Hero always has a target (Last Reserve,
Collapse); Overdraw's health is free here.
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 34, 'Arcane Mind', 'damage', 'healer'
SLOTS = [
    ['Steep Descent', 'Brink', 'Overdraw', 'Last Reserve', 'Deep Focus'],
    ['Splitting Missiles', 'Echoing Barrage', 'Siphoning Explosion', 'Deep Barrage', 'Restful Missiles'],
    ['Long Unbound', 'Perfect Echo', 'Unbidden Mind', 'Collapse', 'Mind Rush'],
]

# ---- the core (v3) --------------------------------------------------------------------------------------------
PRESSURE_MOST, PRESSURE_FULL_AT = 0.6, 0.2
BLAST_BURN, BLAST_BURN_STEP, EXPLOSION_BURN = 0.04, 0.015, 0.02
MISSILE_MANA, BARRAGE_MANA, EXPLOSION_MORE = 0.03, 0.15, 1.5
UNBOUND_S, UNBOUND_CD, ECHO_SHARE = 10.0, 60.0, 1.0
MANA_PER_S = 381 / 5.0
# ---- the options ---------------------------------------------------------------------------------------------
STEEP_FULL_AT, BRINK_AT, BRINK_MORE, OVERDRAW_AT = 0.4, 0.1, 0.2, 0.1
OVERDRAW_HEALTH, OVERDRAW_FLOOR, HEALTH_BACK_PER_S = 0.04, 0.35, 0.005   # the Hero healed 0.5% a second
LAST_RESERVE_AT, LAST_RESERVE_EVERY, DEEP_FOCUS_AT, DEEP_FOCUS = 0.2, 20.0, 0.5, 0.2
SPLITTING_SHARE, ECHOING_SHARE, ECHOING_TARGETS, SIPHON_MORE = 0.4, 0.5, 1000, 1.25
SIPHON_MANA, SIPHON_MOST, DEEP_BARRAGE_MANA, DEEP_BARRAGE_MORE, RESTFUL_MANA = 0.01, 5, 0.25, 1.4, 0.04
LONG_UNBOUND_S, UNBIDDEN_AT, COLLAPSE_POWER, MIND_RUSH_S, PERFECT_ECHO = 15.0, 0.1, 1.5, 5.0, 1.5

BLAST_STEP, BLAST_STACKS, BLAST_S = 0.15, 4, 6.0
RESET_STACKS = 4

ARCANE_BLAST, ARCANE_MISSILES, ARCANE_BARRAGE = D.rank_at(30451), D.rank_at(5143), D.rank_at(44425)
ARCANE_EXPLOSION = D.rank_at(1449)
MISSILE = D.row(ARCANE_MISSILES)[D.E['Trigger'] + 1]                     # 25346
MISSILE_BASE_S = D.duration(ARCANE_MISSILES)
MISSILE_COUNT = int(round(MISSILE_BASE_S / (D.amplitude(ARCANE_MISSILES, 1) / 1000.0)))


def simulate(sim, picks):
    if picks is None:
        strategies = ['barrage', 'missiles'] + (['explosion'] if sim.target.count > 1 else [])
    else:
        strategies = [(barrage, unbound) for barrage in (0.0, 0.2, 0.4) for unbound in ('cooldown', 'empty')]
        if sim.target.count > 1:
            strategies += [('explosion', unbound) for unbound in ('cooldown', 'empty')]
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    st = sim.state
    most = sim.p.max_mana
    sim.resource('mana', most, most, MANA_PER_S)
    st.update(unbound_until=-1.0, reserve_at=-99.0, low=False, health=1.0, health_at=0.0)
    missile = power(sim, D.effect(MISSILE, 0), D.coefficient(MISSILE))
    sp = sim.p.spell_power
    full_at = STEEP_FULL_AT if pick(0, 'Steep Descent') else PRESSURE_FULL_AT
    unbound_s = LONG_UNBOUND_S if pick(2, 'Long Unbound') else UNBOUND_S

    def share():
        return sim.resources['mana'][0] / most

    def unbound():
        return st['unbound_until'] > sim.t + 1e-9

    def pressure():
        if not rune_on:
            return 1.0
        if unbound():
            return 1.0 + PRESSURE_MOST
        mana = share()
        value = PRESSURE_MOST * min(1.0, max(0.0, (1.0 - mana) / (1.0 - full_at)))
        if mana <= BRINK_AT and pick(0, 'Brink'):
            value += BRINK_MORE
        return 1.0 + value

    def health():
        st['health'] = min(1.0, st['health'] + (sim.t - st['health_at']) * HEALTH_BACK_PER_S)
        st['health_at'] = sim.t
        return st['health']

    def overdrawn():
        return (pick(0, 'Overdraw') and share() <= OVERDRAW_AT and not unbound()
                and health() > OVERDRAW_FLOOR + OVERDRAW_HEALTH)

    def spend(fraction):
        sim.spend('mana', min(sim.resources['mana'][0], fraction * most))

    def blast_burn():
        return (BLAST_BURN + BLAST_BURN_STEP * sim.stacks('Arcane Blast')) * most

    def can_blast():
        return not rune_on or unbound() or overdrawn() or sim.has('mana', blast_burn())

    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def check(sim):
        """MindTick: Last Reserve as the mana falls to 20%, Unbidden Mind at 10%."""
        if not rune_on:
            return
        low = share() <= LAST_RESERVE_AT
        if low and not st['low'] and pick(0, 'Last Reserve') and sim.t - st['reserve_at'] >= LAST_RESERVE_EVERY:
            st['reserve_at'] = sim.t
            arcane_barrage(sim, triggered=True)
        st['low'] = low
        if pick(2, 'Unbidden Mind') and share() <= UNBIDDEN_AT and not unbound() and sim.ready('Mind Unbound'):
            sim.start_cooldown('Mind Unbound', UNBOUND_CD)
            unleash(sim)

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def arcane_blast(sim):
        if rune_on and overdrawn():
            st['health'] -= OVERDRAW_HEALTH
        elif rune_on and not unbound():
            spend(blast_burn() / most)
        dealt = core(sim, 'Arcane Blast', power(sim, D.effect(ARCANE_BLAST, 0), D.coefficient(ARCANE_BLAST))
                     * blast_mult() * pressure())
        sim.apply('Arcane Blast', BLAST_S, 1, most=BLAST_STACKS)
        if rune_on and unbound():
            rune(sim, 'Mind Echo', dealt * (PERFECT_ECHO if pick(2, 'Perfect Echo') else ECHO_SHARE), can_crit=False)
        check(sim)

    def arcane_explosion(sim):
        if rune_on and not unbound():
            spend(EXPLOSION_BURN)
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult() * pressure() * (1.0 + (EXPLOSION_MORE if rune_on else 0.0))
             * (SIPHON_MORE if pick(1, 'Siphoning Explosion') else 1.0), targets=n)
        if pick(1, 'Siphoning Explosion'):
            sim.gain('mana', SIPHON_MANA * min(n, SIPHON_MOST) * most)
        check(sim)

    def own_missile(sim):
        dealt = core(sim, 'Arcane Missiles', missile * pressure())
        if not rune_on:
            return
        sim.gain('mana', (RESTFUL_MANA if pick(1, 'Restful Missiles') else MISSILE_MANA) * most)
        if pack and pick(1, 'Splitting Missiles'):
            rune(sim, 'Splitting Missiles', dealt * SPLITTING_SHARE, can_crit=False)

    def missiles(sim):
        sim.remove('Arcane Blast')
        sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own_missile)

    def arcane_barrage(sim, triggered=False):
        sim.remove('Arcane Blast')
        dealt = core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE))
                     * pressure() * (DEEP_BARRAGE_MORE if pick(1, 'Deep Barrage') else 1.0))
        if not rune_on:
            return
        if not triggered and not unbound():
            spend(DEEP_BARRAGE_MANA if pick(1, 'Deep Barrage') else BARRAGE_MANA)
        if pack and pick(1, 'Echoing Barrage'):
            rune(sim, 'Echoing Barrage', dealt * ECHOING_SHARE, targets=min(ECHOING_TARGETS, n - 1),
                 can_crit=False)
        if pick(2, 'Mind Rush'):
            sim.reduce_cooldown('Mind Unbound', MIND_RUSH_S)
        check(sim)

    def unleash(sim):
        sim.gain('mana', most)
        st['unbound_until'] = sim.t + unbound_s
        if pick(2, 'Collapse'):
            sim.at(unbound_s, lambda s: rune(s, 'Collapse', sp * COLLAPSE_POWER * pressure(), targets=n))

    def blast_cast():
        if rune_on and unbound():
            return 0.0
        cast = D.cast_time(ARCANE_BLAST)
        if pick(0, 'Deep Focus') and share() < DEEP_FOCUS_AT:
            cast *= 1.0 - DEEP_FOCUS
        return cast

    def rotation(sim):
        barrage_at, unbound_when = strategy if rune_on else (None, None)
        explode = strategy == 'explosion' or barrage_at == 'explosion'
        if not rune_on:
            if explode:
                return lambda: sim.use('Arcane Explosion', arcane_explosion)
            if sim.stacks('Arcane Blast') >= RESET_STACKS:
                if strategy == 'barrage' and sim.ready('Arcane Barrage'):
                    return lambda: sim.use('Arcane Barrage', arcane_barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
                if strategy == 'missiles':
                    return lambda: missiles(sim)
            return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))
        if sim.ready('Mind Unbound') and not unbound() and (
                unbound_when == 'cooldown' or share() <= PRESSURE_FULL_AT / 2):
            def go(s):
                unleash(s)
            return lambda: sim.use('Mind Unbound', go, cooldown=UNBOUND_CD)
        if explode:
            if unbound() or sim.has('mana', EXPLOSION_BURN * most):
                if sim.ready('Arcane Barrage') and share() > full_at + BARRAGE_MANA and not unbound():
                    return lambda: sim.use('Arcane Barrage', arcane_barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
                return lambda: sim.use('Arcane Explosion', arcane_explosion)
            return lambda: missiles(sim)
        if (sim.ready('Arcane Barrage') and not unbound() and sim.stacks('Arcane Blast') >= 3
                and share() > barrage_at):
            return lambda: sim.use('Arcane Barrage', arcane_barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
        if can_blast():
            return lambda: sim.use('Arcane Blast', arcane_blast, cast=blast_cast())
        return lambda: missiles(sim)

    sim.run(rotation)
