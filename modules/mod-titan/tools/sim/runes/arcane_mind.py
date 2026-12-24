"""Rune of Arcane Mind (34), ranged spell damage (its third rework: .agents/plans/mage-runes-v3/
mage-runes-v3.ARCANE.md; its own-kit rework: Arcane Explosion and Arcane Barrage out of the rune): src/runes.cpp
Pressure, MindPressure, MindTick, LastReserveVolley, UnleashMind, MindCollapse, MindBurn, MindCast, MindBlast,
MindRipple, MindMissile, MindMissilesDone; spell scripts spell_titan_rune_arcane_blast, _arcane_missile,
_arcane_missiles_channel and _mind_unbound.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60, 381 mana per 5 sec). Level 60.

The kit: Arcane Blast (30451), Arcane Missiles (25345), Arcane Barrage (44425) and, in a pack, Arcane Explosion
(10202). Arcane Blast's buff (36032: 15% Arcane damage a stack, 4, 6 sec) goes as Missiles or Barrage is cast.
Without the rune: 4 Arcane Blasts, then Barrage or Missiles (the better, by trial); in a pack Arcane Explosion spam;
its mana not modelled (a Hero's costs are 35% of the game's: they hardly dent the pool).

The rune (mana modelled: the burns are the rune's own, the core costs left out): Arcane Blast and Missiles only.
- Pressure: Arcane damage up to 60% more as the mana falls, all of it at 20% or less (Mind Unbound: held at 60%).
- Arcane Blast burns 4% of maximum mana, 1.5% more a stack of its own buff (it needs it).
- Arcane Missiles: free; at the bottom 30% more and 3% of maximum mana back a missile (not above the bottom).
- Arcane Blast and Arcane Missiles 20% more.
- Mind Unbound (60 sec): all the mana back; 10 sec of free Arcane spells, instant Arcane Blasts, each echoed for 100%
  (Mind Echo, a rune strike, no crit) and splashing every other enemy within 10 yards for 50%, Pressure held at 60%.
Options: SLOTS below.

Approximations: the pack is 5 enemies within 8 yards of the target; the Hero always has a target (Last Reserve,
Collapse); Overdraw's health comes back 0.5% a second.
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 34, 'Arcane Mind', 'damage', 'healer'
# Three choices a slot (2026-12-24): the pack, one enemy, the build's play.
SLOTS = [
    ['Arcane Ripple', 'Collapse', 'Splitting Missiles'],
    ['Heavy Blast', 'Perfect Echo', 'Last Reserve'],
    ['Overdraw', 'Mind Rush', 'Long Unbound'],
]

# ---- the core (v3) --------------------------------------------------------------------------------------------
PRESSURE_MOST, PRESSURE_FULL_AT = 0.6, 0.2
BLAST_BURN, BLAST_BURN_STEP = 0.04, 0.015
MISSILE_MANA, MISSILE_BOTTOM_MORE, FOCUS_MORE = 0.03, 1.3, 1.2
UNBOUND_S, UNBOUND_CD, ECHO_SHARE, UNBOUND_SPLASH = 10.0, 60.0, 1.0, 0.5
MANA_PER_S = 381 / 5.0
# ---- the options ---------------------------------------------------------------------------------------------
# Slot 1, the pack: Arcane Ripple; Collapse (Unbound's splash 100%, its end 150% of spell power on every enemy within
# 10 yards); Splitting Missiles (every other enemy within 8 yards, 85%).
RIPPLE_SHARE, RIPPLE_STACKS = 0.3, 3
COLLAPSE_SPLASH, COLLAPSE_POWER = 1.0, 1.5
SPLITTING_SHARE = 0.85
# Slot 2, one enemy: Heavy Blast; Perfect Echo; Last Reserve (10 missiles at 20% mana, once every 12 sec).
HEAVY_STEP, HEAVY_MORE, PERFECT_ECHO = 0.02, 0.06, 1.5
LAST_RESERVE_AT, LAST_RESERVE_EVERY = 0.2, 12.0
LAST_RESERVE_MISSILES, LAST_RESERVE_SPACING = 10, 0.2
# Slot 3, the play: Overdraw (8% of health a Blast, above 40%); Mind Rush (a channel begun at the bottom: 4 sec off
# Mind Unbound); Long Unbound (15 sec, its cooldown 80 sec).
OVERDRAW_AT, OVERDRAW_HEALTH, OVERDRAW_FLOOR, HEALTH_BACK_PER_S = 0.1, 0.08, 0.4, 0.005   # healed 0.5% a second
MIND_RUSH_S = 4.0
LONG_UNBOUND_S, LONG_UNBOUND_CD = 15.0, 80.0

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
        strategies = [(None, unbound) for unbound in ('cooldown', 'empty')]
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
    full_at = PRESSURE_FULL_AT
    unbound_s = LONG_UNBOUND_S if pick(2, 'Long Unbound') else UNBOUND_S
    unbound_cd = LONG_UNBOUND_CD if pick(2, 'Long Unbound') else UNBOUND_CD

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
        return 1.0 + value

    def health():
        st['health'] = min(1.0, st['health'] + (sim.t - st['health_at']) * HEALTH_BACK_PER_S)
        st['health_at'] = sim.t
        return st['health']

    def overdrawn():
        return (pick(2, 'Overdraw') and share() <= OVERDRAW_AT and not unbound()
                and health() > OVERDRAW_FLOOR + OVERDRAW_HEALTH)

    def spend(fraction):
        sim.spend('mana', min(sim.resources['mana'][0], fraction * most))

    def blast_burn():
        step = BLAST_BURN_STEP + (HEAVY_STEP if pick(1, 'Heavy Blast') else 0.0)
        return (BLAST_BURN + step * sim.stacks('Arcane Blast')) * most

    def bottom():
        return unbound() or share() <= full_at

    def can_blast():
        return not rune_on or unbound() or overdrawn() or sim.has('mana', blast_burn())

    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def check(sim):
        """MindTick: Last Reserve as the mana falls to 20%."""
        if not rune_on:
            return
        low = share() <= LAST_RESERVE_AT
        if low and not st['low'] and pick(1, 'Last Reserve') and sim.t - st['reserve_at'] >= LAST_RESERVE_EVERY:
            st['reserve_at'] = sim.t
            for i in range(LAST_RESERVE_MISSILES):
                sim.at(i * LAST_RESERVE_SPACING, own_missile)
        st['low'] = low

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def arcane_blast(sim):
        stacks = sim.stacks('Arcane Blast')
        if rune_on and overdrawn():
            st['health'] -= OVERDRAW_HEALTH
        elif rune_on and not unbound():
            spend(blast_burn() / most)
        more = (FOCUS_MORE * (1.0 + HEAVY_MORE * stacks if pick(1, 'Heavy Blast') else 1.0)) if rune_on else 1.0
        dealt = core(sim, 'Arcane Blast', power(sim, D.effect(ARCANE_BLAST, 0), D.coefficient(ARCANE_BLAST))
                     * blast_mult() * pressure() * more)
        sim.apply('Arcane Blast', BLAST_S, 1, most=BLAST_STACKS)
        if rune_on and unbound():
            rune(sim, 'Mind Echo', dealt * (PERFECT_ECHO if pick(1, 'Perfect Echo') else ECHO_SHARE), can_crit=False)
            if pack:
                splash = COLLAPSE_SPLASH if pick(0, 'Collapse') else UNBOUND_SPLASH
                rune(sim, 'Mind Echo', dealt * splash, targets=n - 1, can_crit=False)
        if pack and pick(0, 'Arcane Ripple') and stacks >= RIPPLE_STACKS:
            rune(sim, 'Arcane Ripple', dealt * RIPPLE_SHARE, targets=n - 1, can_crit=False)
        check(sim)

    def arcane_explosion(sim):
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult() * pressure(), targets=n)

    def own_missile(sim):
        at_bottom = rune_on and bottom()
        more = 1.0
        if rune_on:
            more = FOCUS_MORE * (MISSILE_BOTTOM_MORE if at_bottom else 1.0)
        dealt = core(sim, 'Arcane Missiles', missile * pressure() * more)
        if not rune_on:
            return
        if at_bottom and not unbound():
            back = min(MISSILE_MANA, full_at - share())
            if back > 0.0:
                sim.gain('mana', back * most)
        if pack and pick(0, 'Splitting Missiles'):
            rune(sim, 'Splitting Missiles', dealt * SPLITTING_SHARE, targets=n - 1, can_crit=False)
        check(sim)

    def missiles(sim):
        sim.remove('Arcane Blast')
        begun = share() <= full_at + 1e-6                       # Mind Rush: a channel begun at the bottom
        sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own_missile)
        if pick(2, 'Mind Rush') and begun:
            sim.at(sim.hasted(MISSILE_BASE_S) + 1e-6, lambda s: s.reduce_cooldown('Mind Unbound', MIND_RUSH_S))

    def arcane_barrage(sim):
        sim.remove('Arcane Blast')
        core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE))
             * pressure())

    def unleash(sim):
        sim.gain('mana', most)
        st['unbound_until'] = sim.t + unbound_s
        if pick(0, 'Collapse'):
            sim.at(unbound_s, lambda s: rune(s, 'Collapse', sp * COLLAPSE_POWER * pressure(), targets=n))

    def blast_cast():
        if rune_on and unbound():
            return 0.0
        return D.cast_time(ARCANE_BLAST)

    def rotation(sim):
        unbound_when = strategy[1] if rune_on else None
        explode = strategy == 'explosion'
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
            return lambda: sim.use('Mind Unbound', go, cooldown=unbound_cd)
        # At the bottom, Missiles (their mana back) unless Overdraw rides the bottom down to its 10% on Arcane Blast.
        ride = pick(2, 'Overdraw') and health() > OVERDRAW_FLOOR + OVERDRAW_HEALTH
        if can_blast() and (ride or not (bottom() and not unbound() and not overdrawn())):
            return lambda: sim.use('Arcane Blast', arcane_blast, cast=blast_cast())
        return lambda: missiles(sim)

    sim.run(rotation)
