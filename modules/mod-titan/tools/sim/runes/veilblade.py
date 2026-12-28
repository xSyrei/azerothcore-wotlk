"""Rune of the Veilblade (92), a new rune (.agents/plans/veilblade/veilblade.PLAN.md): Rogue melee DPS. src/runes.cpp:
the Veilblade's section (VeilCast, VeilHit, CrimsonTempest, StalkerBegin; its constants VEIL_*).

The design:
- Blade Flurry becomes Secret Technique (2 min, 30 sec): generators give 5 combo points; damaging finishers also
  strike up to VEIL_CLEAVE_MOST more enemies ahead for VEIL_CLEAVE_SHARE of their hit (no crit: a rune strike); Rupture
  leaves them a Veiled Rupture of the same share; finishers cost 20% less Energy (refunded); no positional rules.
- Vanish becomes Shadow Stalker (90 sec, 15 sec): 15% more damage; Ambush, Garrote and Premeditation without Stealth.
- Each combo point spent takes 1 sec off both cooldowns (Quickened Veil 1.5).

The Hero (level 60): scarlet_craving.py's daggers, from behind (positions are not modelled). Backstab (1 point; 5 in
Secret Technique), Ambush in Predator's Fury (2; 5), Eviscerate at 5 points, Slice and Dice kept up (Crimson Tempest in its
place when picked), every Rogue spell 30% more (ROGUE_SHARE). Energy 10 a second.

Approximations: expected values; the pack: 5 enemies, all ahead of the Hero within 10 yards. Laid out in three
choices a slot (2026-12-24): 1 the pack, 2 one enemy, 3 how often the windows come and how long.
"""

import data as D
from runes.scarlet_craving import ROGUE, DAGGER_NORMALIZED

ROGUE_SHARE = 1.3 * 4.0     # hero_tuning.h: every Rogue spell 30% more, then 300% more (the Veilblade's shares of it)
ROGUE_BUILDER_MORE = 1.5    # hero_resources.cpp: Backstab 50% more on top (2026-12-28)

RUNE, NAME, ROLE, PROFILE = 92, 'Veilblade', 'damage', 'striker'
SLOTS = [
    ['Crimson Tempest', 'Death from Every Direction', 'Sweeping Shadows'],
    ["Predator's Opportunity", 'Veiled Mark', 'Crimson Opening'],
    ['Relentless Tempo', 'Lingering Shadows', 'Quickened Veil'],
]

# ---- the core (src/runes.cpp, the Veilblade's tuning) --------------------------------------------------------------
TECHNIQUE_CD, TECHNIQUE_S = 120.0, 30.0
STALKER_CD, STALKER_S, STALKER_MORE = 90.0, 15.0, 1.15
POINT_SOONER = 1.0                      # VEIL_POINT_SOONER_MS
CLEAVE_MOST, CLEAVE_SHARE = 5, 0.5      # VEIL_CLEAVE_MOST, VEIL_CLEAVE_SHARE
SPENDER_REFUND = 0.2                    # VEIL_SPENDER_REFUND
BLEED_S = 6.0                           # VEIL_BLEED_MS
# ---- slot 1: the pack ------------------------------------------------------------------------------------------------
# Crimson Tempest (Slice and Dice's place): every finisher lays a stack a point on its target (10 at most) for 4 sec +
# 2 a point, a tick every 2 sec of TEMPEST_AP of attack power a stack; on its own target only TEMPEST_OWN of that
# (small: Decision 11), during Secret Technique copies on up to 5 enemies ahead at TEMPEST_SPREAD (the AoE).
TEMPEST_STACKS, TEMPEST_BASE_S, TEMPEST_POINT_S, TEMPEST_AP, TEMPEST_TICK = 10, 4.0, 2.0, 0.2, 2.0
TEMPEST_OWN, TEMPEST_SPREAD = 0.1, 0.2
TEMPEST_ENERGY, HASTE_BASE, HASTE_POINT, TEMPEST_HASTE = 35, 6.0, 3.0, 0.30
SWEEP_SHARE = 0.4     # VEIL_SWEEP_SHARE: Death from Every Direction's strikes on others
SWEEPING_SHARE = 0.6   # Sweeping Shadows' share
SWEEP_MOST = 3
DIRECTION_MOST = 3
# ---- slot 2: one enemy ----------------------------------------------------------------------------------------------
OPPORTUNITY_REFUND, OPPORTUNITY_MORE = 0.2, 1.12
MARK_MORE = 1.35                        # the Veiled Mark aura (95540): 35%
CRIMSON_OPENING_SHARE = 0.6
# ---- slot 3: how often the windows come, and how long -----------------------------------------------------------
TEMPO_ENERGY = 10
LINGERING_S, LINGERING_MOST = 2.0, 12.0
QUICKENED_POINT_SOONER = 1.5            # Quickened Veil: each combo point spent 1.5 sec off both

# ---- the kit ----------------------------------------------------------------------------------------------------------
BS, AMBUSH, EVIS, SND, RUPTURE = (D.rank_at(53), D.rank_at(8676), D.rank_at(2098), D.rank_at(5171),
                                  D.rank_at(1943))
ENERGY = {'Backstab': D.row(BS)[D.F['ManaCost']], 'Ambush': D.row(AMBUSH)[D.F['ManaCost']],
          'Eviscerate': D.row(EVIS)[D.F['ManaCost']], 'Slice and Dice': D.row(SND)[D.F['ManaCost']],
          'Rupture': D.row(RUPTURE)[D.F['ManaCost']], 'Crimson Tempest': TEMPEST_ENERGY}
SND_HASTE = D.effect(SND, 1) / 100.0
EVIS_PER_POINT = D._float(D.row(EVIS)[D.E['ComboPoints']])
EVIS_AP = 0.07
RUPTURE_AP = [0.0, 0.015, 0.024, 0.03, 0.03428571, 0.0375]     # a tick, by combo points (SpellEffects.cpp)
RUPTURE_BASE = D.effect(RUPTURE, 0)


def simulate(sim, picks):
    sim.p = ROGUE
    p = sim.p
    rune = picks is not None
    chosen = {SLOTS[slot][choice] for slot, choice in enumerate(picks)} if rune else set()
    pick = (lambda name: name in chosen)
    st = sim.state
    n = sim.target.count
    ap = p.attack_power
    st.update(cp=0, snd_until=-1.0, technique_until=-1.0, stalker_until=-1.0, lingered=0.0, marked_until=-1.0,
              tempest=0, tempest_until=-1.0, ahead=0, ahead_until=-1.0, haste_until=-1.0, rupture_until=-1.0,
              stealth=True)
    sim.resource('energy', 100, 100, 10)
    cleave_most, cleave_share = CLEAVE_MOST, CLEAVE_SHARE
    point_sooner = QUICKENED_POINT_SOONER if pick('Quickened Veil') else POINT_SOONER

    def technique():
        return st['technique_until'] > sim.t + 1e-9

    def stalker():
        return st['stalker_until'] > sim.t + 1e-9

    def more():
        m = STALKER_MORE if stalker() else 1.0
        if st['marked_until'] > sim.t + 1e-9:
            m *= MARK_MORE
        return m

    def strike(source, amount, school='physical', targets=1):
        """A rune strike: a share of a hit as dealt, never a crit."""
        return sim.hit(source, amount * more(), school, 'spell', targets=targets, rune=True, landed=1.0, crit=0.0)

    def bleed(source, total, targets=1):
        for i in range(1, int(BLEED_S) + 1):
            sim.at(float(i), lambda s, a=total / BLEED_S: s.hit(source, a, 'physical', 'dot', targets=targets,
                                                                 rune=True))

    def sooner(seconds, both=True):
        sim.reduce_cooldown('Secret Technique', seconds)
        if both:
            sim.reduce_cooldown('Shadow Stalker', seconds)

    # ---- autos ---------------------------------------------------------------------------------------------------
    def swing(sim, hand):
        w = p.weapon if hand == 'main' else p.offhand
        sim.hit('Auto attack', sim.weapon(hand) * (0.5 if hand == 'off' else 1.0) * more(), 'physical', 'auto')
        speed = 1.0 + (SND_HASTE if st['snd_until'] > sim.t else 0.0) \
            + (TEMPEST_HASTE if st['haste_until'] > sim.t else 0.0)
        sim.at(sim.hasted(w[2]) / speed, swing, hand)

    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- Crimson Tempest's bleed: its tick every 2 sec, on the target and on the copies ahead ----------------------
    def tempest_tick(s):
        if s.t <= st['tempest_until'] + 1e-9 and st['tempest']:
            s.hit('Crimson Tempest', TEMPEST_AP * ap * st['tempest'] * TEMPEST_OWN * more(), 'physical', 'dot',
                  rune=True)
        if n > 1 and s.t <= st['ahead_until'] + 1e-9 and st['ahead']:
            s.hit('Crimson Tempest', TEMPEST_AP * ap * st['ahead'] * TEMPEST_SPREAD * more(), 'physical', 'dot',
                  targets=min(CLEAVE_MOST, n - 1), rune=True)
        s.at(TEMPEST_TICK, tempest_tick)

    if pick('Crimson Tempest'):
        sim.at(TEMPEST_TICK, tempest_tick)

    def crimson_bleed(cp):
        lasts = TEMPEST_BASE_S + TEMPEST_POINT_S * cp
        if st['tempest_until'] <= sim.t:
            st['tempest'] = 0
        st['tempest'] = min(TEMPEST_STACKS, st['tempest'] + cp)
        st['tempest_until'] = sim.t + lasts
        if technique():
            if st['ahead_until'] <= sim.t:
                st['ahead'] = 0
            st['ahead'] = min(TEMPEST_STACKS, st['ahead'] + cp)
            st['ahead_until'] = sim.t + lasts

    # ---- generators -------------------------------------------------------------------------------------------------
    def dagger():
        return sim.normalized('main', DAGGER_NORMALIZED)

    def generator(name):
        cost = ENERGY[name]
        opportunity = pick("Predator's Opportunity") and stalker()
        if opportunity:
            cost *= 1.0 - OPPORTUNITY_REFUND
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            if name == 'Backstab':
                amount = dagger() * D.effect(BS, 1) / 100.0 + D.effect(BS, 0)
                points = 1
            else:
                amount = dagger() * D.effect(AMBUSH, 1) / 100.0 + D.effect(AMBUSH, 0)
                points = 2
                st['stealth'] = False
            amount *= ROGUE_SHARE * more() * (ROGUE_BUILDER_MORE if name == 'Backstab' else 1.0)
            if opportunity:
                amount *= OPPORTUNITY_MORE
            dealt = sim.hit(name, amount, 'physical', 'melee')
            st['cp'] = 5 if technique() else min(5, st['cp'] + points)
            if technique() and pick('Crimson Opening'):
                bleed('Crimson Opening', dealt * CRIMSON_OPENING_SHARE)
            if technique() and pick('Sweeping Shadows') and n > 1:
                strike('Sweeping Shadows', dealt * SWEEPING_SHARE, targets=min(SWEEP_MOST, n - 1))
            if stalker() and pick('Death from Every Direction') and n > 1:
                strike('Death from Every Direction', dealt * SWEEP_SHARE, targets=min(DIRECTION_MOST, n - 1))
            sim.use(name, gcd=1.0)
        return go

    # ---- finishers --------------------------------------------------------------------------------------------------
    def finisher(name):
        cost = ENERGY[name]
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            cp, st['cp'] = st['cp'], 0
            if technique():
                sim.gain('energy', cost * SPENDER_REFUND)
            if cp >= 5 and pick('Relentless Tempo'):
                sim.gain('energy', TEMPO_ENERGY)
            if cp >= 5 and stalker() and pick('Lingering Shadows') and st['lingered'] < LINGERING_MOST:
                st['lingered'] += LINGERING_S
                st['stalker_until'] += LINGERING_S
            if rune:
                sooner(point_sooner * cp)
            if pick('Crimson Tempest') and cp:
                crimson_bleed(cp)
            dealt = 0.0
            if name == 'Eviscerate':
                amount = (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * ap * cp) * ROGUE_SHARE * more()
                dealt = sim.hit('Eviscerate', amount, 'physical', 'melee')
            elif name == 'Rupture':
                ticks = 3 + cp
                total = (RUPTURE_BASE + RUPTURE_AP[cp] * ap) * ticks * ROGUE_SHARE * more()
                for i in range(1, ticks + 1):
                    sim.at(2.0 * i, lambda s, a=total / ticks: s.hit('Rupture', a, 'physical', 'dot'))
                st['rupture_until'] = sim.t + 2.0 * ticks
                if technique() and n > 1:
                    bleed('Veiled Rupture', total * cleave_share, targets=min(cleave_most, n - 1))
            elif name == 'Slice and Dice':
                st['snd_until'] = sim.t + 6.0 + (21.0 - 6.0) * cp / 5.0
            else:                                           # Crimson Tempest: the haste (its bleed above)
                st['haste_until'] = sim.t + HASTE_BASE + HASTE_POINT * cp
            if dealt and technique() and n > 1:
                strike('Secret Technique', dealt * cleave_share, targets=min(cleave_most, n - 1))
            sim.use(name, gcd=1.0)
        return go

    # ---- the cooldowns ----------------------------------------------------------------------------------------------
    def secret_technique():
        sim.start_cooldown('Secret Technique', TECHNIQUE_CD)
        st['technique_until'] = sim.t + TECHNIQUE_S
        sim.use('Secret Technique', gcd=1.0)

    def shadow_stalker():
        sim.start_cooldown('Shadow Stalker', STALKER_CD)
        st.update(stalker_until=sim.t + STALKER_S, lingered=0.0)
        if pick('Veiled Mark'):
            st['marked_until'] = sim.t + 15.0
        sim.use('Shadow Stalker', gcd=0.0)
        sim.busy_until = sim.t

    def rotation(sim):
        t = sim.t
        if st['stealth']:
            return generator('Ambush')
        if rune and sim.ready('Shadow Stalker'):
            return shadow_stalker
        if rune and sim.ready('Secret Technique'):
            return secret_technique
        if st['cp'] >= 5:
            haste_out = (st['haste_until'] if pick('Crimson Tempest') else st['snd_until']) <= t + 2.0
            if pick('Crimson Tempest') and haste_out:
                return finisher('Crimson Tempest')
            if not pick('Crimson Tempest') and haste_out:
                return finisher('Slice and Dice')
            if technique() and n > 1 and st['rupture_until'] <= t + 1.0:
                return finisher('Rupture')
            return finisher('Eviscerate')
        if rune and stalker():
            return generator('Ambush')
        return generator('Backstab')

    sim.run(rotation)
