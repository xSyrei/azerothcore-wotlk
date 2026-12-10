"""Rune of Astral Horizon (37), ranged spell damage (its fourth rework, Astral Charges): src/runes.cpp HorizonBlast,
HorizonBlastMore, HorizonMissiles, BarrageMore, HorizonBarrageCast, HorizonBarrageHit, Burst, BurnStarField,
HorizonTick; spell scripts spell_titan_rune_arcane_blast, _arcane_barrage, _arcane_missiles_channel.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit: Arcane Blast (30451), Arcane Missiles (25345), Arcane Barrage (44425), Arcane Power (12042; the rune teaches
it to a Hero without it, so both sides of the comparison have it) and, in a pack, Arcane Explosion (10202). Arcane
Blast's buff (36032: 15% Arcane damage a stack, 4, 6 sec) goes as Missiles or Barrage is cast. Without the rune: 4
Arcane Blasts then Barrage; in a pack Arcane Explosion spam.

The rune:
- An Arcane Blast hit: an Astral Charge, up to 5; a finished Arcane Missiles channel: 1. They fade 20 sec after the
  last (never here: the Hero keeps casting).
- Arcane Barrage spends them all: 25% more a charge; with 1 or more it cleaves 50% of its hit to every other enemy
  within 8 yards (rune strikes, a share of the hit); at 5 a Starburst: 2 sec later 25% of the hit on every enemy
  within 10 yards of the target.
- In Arcane Power Barrage is fully charged and spends nothing.
Options: SLOTS below. Mana is not modelled (Free Power scores as nothing; Arcane Mind's refunds belong to it).

Approximations: one boss, or 5 enemies within about 5 yards of the target (all of them in the cleave, the Starburst
and Star Field's ground).
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 37, 'Astral Horizon', 'damage', 'healer'
SLOTS = [
    ['Deep Charge', 'Quick Start', 'Overcharged Blast', 'Missile Charge', 'Steady Charge'],
    ['Wide Barrage', 'Focused Barrage', 'Bigger Starburst', 'Ricochet', 'Star Field'],
    ['Endless Power', 'Afterglow', 'Empowered Cleave', 'Recharged Power', 'Free Power'],
]

# ---- the core (v4) --------------------------------------------------------------------------------------------
CHARGES_MOST, DEEP_CHARGES_MOST, CHARGES_FULL = 5, 7, 5
QUICK_START_CHARGES, MISSILE_CHARGES, MISSILE_CHARGE_CHARGES = 2, 1, 2
CHARGE_MORE, FOCUSED_CHARGE_MORE, OVERCHARGED_MORE = 0.25, 0.4, 1.2
CLEAVE_SHARE, WIDE_CLEAVE_SHARE, EMPOWERED_CLEAVE_SHARE = 0.5, 0.75, 1.0
STARBURST_S, STARBURST_SHARE, BIGGER_STARBURST_SHARE = 2.0, 0.25, 0.4
RICOCHET_SHARE = 0.25
STAR_FIELD_S, STAR_FIELD_SHARE = 6, 0.06
RECHARGED_POWER_S = 5.0

BLAST_STEP, BLAST_STACKS, BLAST_S, RESET_STACKS = 0.15, 4, 6.0, 4

ARCANE_BLAST, ARCANE_MISSILES, ARCANE_BARRAGE = D.rank_at(30451), D.rank_at(5143), D.rank_at(44425)
ARCANE_EXPLOSION, ARCANE_POWER = D.rank_at(1449), 12042
MISSILE = D.row(ARCANE_MISSILES)[D.E['Trigger'] + 1]
MISSILE_BASE_S = D.duration(ARCANE_MISSILES)
MISSILE_COUNT = int(round(MISSILE_BASE_S / (D.amplitude(ARCANE_MISSILES, 1) / 1000.0)))


def simulate(sim, picks):
    pack = sim.target.count > 1
    if picks is None:
        strategies = ['blast'] + (['explosion'] if pack else [])
    else:
        # Spend at full, or whenever Barrage is ready with 3 or more; with Missiles woven in after a full spend.
        strategies = [(spend, missiles) for spend in ('full', 'ready') for missiles in (False, True)]
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    st = sim.state
    sp = sim.p.spell_power
    most = DEEP_CHARGES_MOST if pick(0, 'Deep Charge') else CHARGES_MOST
    st.update(charges=0, power_until=-1.0, field_until=-1.0, field_tick=0.0, after_missiles=False)
    spend, weave = strategy if rune_on else ('full', False)
    missile = power(sim, D.effect(MISSILE, 0), D.coefficient(MISSILE))
    power_more = 1.0 + D.effect(ARCANE_POWER, 0) / 100.0
    power_s, power_cd = D.duration(ARCANE_POWER), D.cooldown(ARCANE_POWER)

    def powered():
        return st['power_until'] > sim.t + 1e-9

    def to_spend():
        return most if powered() else st['charges']

    def gain(count):
        st['charges'] = min(most, st['charges'] + count)

    # ---- Arcane Power ---------------------------------------------------------------------------------------------
    def power_ends(sim):
        if pick(2, 'Afterglow'):
            gain(most)

    def arcane_power(sim):
        st['power_until'] = sim.t + power_s
        if rune_on:
            sim.at(power_s, power_ends)

    def own_more():
        return power_more if powered() else 1.0

    # ---- Star Field's ground --------------------------------------------------------------------------------------
    def field_tick(sim):
        if st['field_until'] > sim.t + 1e-9:
            rune(sim, 'Star Field', st['field_tick'], targets=n)

    sim.every(1.0, field_tick)

    # ---- the Hero's spells ----------------------------------------------------------------------------------------
    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def arcane_blast(sim):
        over = OVERCHARGED_MORE if pick(0, 'Overcharged Blast') and to_spend() >= most else 1.0
        core(sim, 'Arcane Blast', power(sim, D.effect(ARCANE_BLAST, 0), D.coefficient(ARCANE_BLAST))
             * blast_mult() * own_more() * over)
        sim.apply('Arcane Blast', BLAST_S, 1, most=BLAST_STACKS)
        if not rune_on:
            return
        gain(QUICK_START_CHARGES if pick(0, 'Quick Start') and not st['charges'] else 1)
        if pick(2, 'Endless Power') and powered():
            sim.cooldowns['Arcane Barrage'] = sim.t

    def arcane_explosion(sim):
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult() * own_more(), targets=n)

    def own_missile(sim):
        core(sim, 'Arcane Missiles', missile * blast_mult() * own_more())

    def missiles_done(sim):
        gain(MISSILE_CHARGE_CHARGES if pick(0, 'Missile Charge') else MISSILE_CHARGES)

    def missiles(sim):
        sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own_missile)
        sim.remove('Arcane Blast')
        st['after_missiles'] = False
        if rune_on:
            sim.at(sim.hasted(MISSILE_BASE_S), missiles_done)

    def barrage(sim):
        spent = to_spend() if rune_on else 0
        sim.remove('Arcane Blast')
        each = FOCUSED_CHARGE_MORE if pick(1, 'Focused Barrage') else CHARGE_MORE
        hit = core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE))
                   * own_more() * (1.0 + spent * each))
        if not spent:
            return
        if not powered():
            st['charges'] = 0
            if spent >= CHARGES_FULL and pick(2, 'Recharged Power'):
                sim.cooldowns['Arcane Power'] = sim.cooldowns.get('Arcane Power', 0.0) - RECHARGED_POWER_S
        st['after_missiles'] = weave
        if not pick(1, 'Focused Barrage'):
            share = WIDE_CLEAVE_SHARE if pick(1, 'Wide Barrage') else CLEAVE_SHARE
            if powered() and pick(2, 'Empowered Cleave'):
                share = EMPOWERED_CLEAVE_SHARE
            if n > 1:
                rune(sim, 'Astral Cleave', hit * share, targets=n - 1)
            if pick(1, 'Star Field'):
                st['field_until'] = sim.t + STAR_FIELD_S + 1e-6
                st['field_tick'] = hit * STAR_FIELD_SHARE
        if pick(1, 'Ricochet') and n > 1:
            rune(sim, 'Star Bolt', hit * RICOCHET_SHARE, targets=min(spent, n - 1))
        if spent >= CHARGES_FULL:
            share = BIGGER_STARBURST_SHARE if pick(1, 'Bigger Starburst') else STARBURST_SHARE

            def burst(sim):
                rune(sim, 'Starburst', hit * share, targets=n)
            sim.at(STARBURST_S, burst)

    def rotation(sim):
        if sim.ready('Arcane Power'):
            return lambda: sim.use('Arcane Power', arcane_power, cooldown=power_cd, gcd=0.0)
        if not rune_on:
            if strategy == 'explosion':
                return lambda: sim.use('Arcane Explosion', arcane_explosion)
            if sim.stacks('Arcane Blast') >= RESET_STACKS and sim.ready('Arcane Barrage'):
                return lambda: sim.use('Arcane Barrage', barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
            return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))
        if sim.ready('Arcane Barrage') and (to_spend() >= most or (spend == 'ready' and to_spend() >= 3)):
            return lambda: sim.use('Arcane Barrage', barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
        if st['after_missiles'] and not powered():
            return lambda: missiles(sim)
        return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))

    sim.run(rotation)
