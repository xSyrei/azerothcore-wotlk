"""Rune of the Veilblade (92), a new rune (.agents/plans/veilblade/veilblade.PLAN.md): Rogue melee DPS. src/runes.cpp:
the Veilblade's section (VeilCast, VeilHit, CrimsonTempest, StalkerBegin, StalkerEnd; its constants VEIL_*).

The design:
- Blade Flurry becomes Secret Technique (2 min, 30 sec): generators give 5 combo points; damaging finishers also
  strike up to VEIL_CLEAVE_MOST more enemies ahead for VEIL_CLEAVE_SHARE of their hit (no crit: a rune strike); Rupture
  leaves them a Veiled Rupture of the same share; finishers cost 20% less Energy (refunded); no positional rules.
- Vanish becomes Shadow Stalker (90 sec, 15 sec): 15% more damage; Ambush, Garrote and Premeditation without Stealth.
- Each combo point spent takes 1 sec off both cooldowns.

The Hero (level 60): scarlet_craving.py's daggers, from behind (positions are not modelled). Backstab (1 point; 5 in
Secret Technique), Ambush in Predator's Fury (2; 5), Eviscerate at 5 points, Slice and Dice kept up (Crimson Tempest in its
place when picked), every Rogue spell 30% more (ROGUE_SHARE). Energy 10 a second.

Approximations: expected values; the pack: 5 enemies, all ahead of the Hero within 10 yards. The enemy's health falls
evenly over the fight (below 35% the last 35%). Severance: an enemy dies every 30 sec of a pack fight (none alone).
Veil of Blood: once a second at most, on an enemy bleeding (Rupture is kept up only with a bleed pick). Final
Performance: the finishers' direct hits on the target during the Stalker, shared by the pack.
"""

import data as D
from runes.scarlet_craving import ROGUE, DAGGER_NORMALIZED

ROGUE_SHARE = 1.3 * 4.0     # hero_tuning.h: every Rogue spell 30% more, then 300% more (the Veilblade's shares of it)

RUNE, NAME, ROLE, PROFILE = 92, 'Veilblade', 'damage', 'striker'
SLOTS = [
    ['Crimson Opening', 'Sweeping Shadows', "Predator's Opportunity", 'Quickened Veil', 'Throat Slit'],
    ['Crimson Tempest', 'Crimson Crescendo', 'Fan of Blades', 'Relentless Tempo', 'Severance'],
    ['Death from Every Direction', 'Lingering Shadows', 'Veiled Mark', 'Veil of Blood', 'Final Performance'],
]

# ---- the core (src/runes.cpp, the Veilblade's tuning) --------------------------------------------------------------
TECHNIQUE_CD, TECHNIQUE_S = 120.0, 30.0
STALKER_CD, STALKER_S, STALKER_MORE = 90.0, 15.0, 1.15
POINT_SOONER = 1.0                      # VEIL_POINT_SOONER_MS
CLEAVE_MOST, CLEAVE_SHARE = 5, 0.5      # VEIL_CLEAVE_MOST, VEIL_CLEAVE_SHARE
SPENDER_REFUND = 0.2                    # VEIL_SPENDER_REFUND
BLEED_S = 6.0                           # VEIL_BLEED_MS
# ---- the options ----------------------------------------------------------------------------------------------------
CRIMSON_OPENING_SHARE = 0.4
SWEEP_MOST = 3
OPPORTUNITY_REFUND, OPPORTUNITY_MORE = 0.3, 1.2
QUICKENED_SOONER = 2.0
THROAT_MORE, THROAT_BELOW, THROAT_SOONER = 1.5, 0.35, 1.0
TEMPEST_STACKS, TEMPEST_S, TEMPEST_AP, TEMPEST_TICK = 10, 10.0, 0.2, 2.0
TEMPEST_ENERGY, HASTE_BASE, HASTE_POINT, TEMPEST_HASTE = 35, 6.0, 3.0, 0.30
CRESCENDO_SHARE = 0.5
FAN_MOST, FAN_SHARE = 8, 0.6
SWEEP_SHARE = 0.3      # VEIL_SWEEP_SHARE: the generators' strikes on others
TEMPO_ENERGY = 15
SEVERANCE_SOONER, SEVERANCE_EVERY = 5.0, 30.0
DIRECTION_MOST = 3
LINGERING_S, LINGERING_MOST = 1.0, 8.0
MARK_MORE = 1.2
BLOOD_SHARE = 0.2
FINALE_SHARE, FINALE_MOST = 0.4, 6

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
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    n = sim.target.count
    ap = p.attack_power
    st.update(cp=0, snd_until=-1.0, technique_until=-1.0, stalker_until=-1.0, lingered=0.0, marked_until=-1.0,
              tempest=0, tempest_until=-1.0, haste_until=-1.0, rupture_until=-1.0, blood_at=-1.0, finale=0.0,
              stealth=True)
    sim.resource('energy', 100, 100, 10)
    cleave_most, cleave_share = (FAN_MOST, FAN_SHARE) if pick(1, 'Fan of Blades') else (CLEAVE_MOST, CLEAVE_SHARE)
    bleeding = pick(0, 'Crimson Opening') or pick(1, 'Crimson Tempest') or pick(1, 'Crimson Crescendo')

    def technique():
        return st['technique_until'] > sim.t + 1e-9

    def stalker():
        return st['stalker_until'] > sim.t + 1e-9

    def low():
        return 1.0 - sim.t / sim.duration < THROAT_BELOW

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

    def blood(dealt):
        if pick(2, 'Veil of Blood') and stalker() and (bleeding or st['rupture_until'] > sim.t) \
                and sim.t >= st['blood_at'] + 1.0:
            st['blood_at'] = sim.t
            strike('Veil of Blood', dealt * BLOOD_SHARE, 'shadow')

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

    if pick(1, 'Severance') and n > 1:
        sim.every(SEVERANCE_EVERY, lambda s: (sooner(SEVERANCE_SOONER, False),
                                              st.update(cp=5) if technique() else None))

    # ---- generators -------------------------------------------------------------------------------------------------
    def dagger():
        return sim.normalized('main', DAGGER_NORMALIZED)

    def generator(name):
        cost = ENERGY[name]
        opportunity = pick(0, "Predator's Opportunity") and stalker()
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
            amount *= ROGUE_SHARE * more()
            if opportunity:
                amount *= OPPORTUNITY_MORE
            if pick(0, 'Throat Slit') and low():
                amount *= THROAT_MORE
                sooner(THROAT_SOONER, False)
            dealt = sim.hit(name, amount, 'physical', 'melee')
            st['cp'] = 5 if technique() else min(5, st['cp'] + points)
            if pick(0, 'Quickened Veil'):
                sooner(QUICKENED_SOONER * p.melee_crit)         # the expected value of a crit's 2 sec
            if technique() and pick(0, 'Crimson Opening'):
                bleed('Crimson Opening', dealt * CRIMSON_OPENING_SHARE)
            if technique() and pick(0, 'Sweeping Shadows') and n > 1:
                strike('Sweeping Shadows', dealt * SWEEP_SHARE, targets=min(SWEEP_MOST, n - 1))
            if stalker() and pick(2, 'Death from Every Direction') and n > 1:
                strike('Death from Every Direction', dealt * SWEEP_SHARE, targets=min(DIRECTION_MOST, n - 1))
            blood(dealt)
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
            if cp >= 5 and pick(1, 'Relentless Tempo'):
                sim.gain('energy', TEMPO_ENERGY)
            if cp >= 5 and stalker() and pick(2, 'Lingering Shadows') and st['lingered'] < LINGERING_MOST:
                st['lingered'] += LINGERING_S
                st['stalker_until'] += LINGERING_S
            if rune:
                sooner(POINT_SOONER * cp)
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
            else:                                           # Crimson Tempest
                st['haste_until'] = sim.t + HASTE_BASE + HASTE_POINT * cp
                if st['tempest_until'] <= sim.t:
                    st['tempest'] = 0
                st['tempest'] = min(TEMPEST_STACKS, st['tempest'] + cp)
                st['tempest_until'] = sim.t + TEMPEST_S
                stacks = st['tempest']
                for i in range(1, int(TEMPEST_S / TEMPEST_TICK) + 1):
                    def tick(s, k=stacks, spread=technique()):
                        if s.t <= st['tempest_until'] + 1e-9 and st['tempest'] == k:
                            each = TEMPEST_AP * ap * k * more()
                            s.hit('Crimson Tempest', each, 'physical', 'dot', rune=True)
                            if spread and n > 1:
                                s.hit('Crimson Tempest', each * CLEAVE_SHARE, 'physical', 'dot',
                                      targets=min(CLEAVE_MOST, n - 1), rune=True)
                    sim.at(TEMPEST_TICK * i, tick)
            if dealt:
                if technique() and n > 1:
                    strike('Secret Technique', dealt * cleave_share, targets=min(cleave_most, n - 1))
                if technique() and pick(1, 'Crimson Crescendo'):
                    bleed('Crimson Crescendo', dealt * CRESCENDO_SHARE,
                          targets=1 + (min(cleave_most, n - 1) * cleave_share if n > 1 else 0))
                if stalker() and pick(2, 'Final Performance'):
                    st['finale'] += dealt
                blood(dealt)
            sim.use(name, gcd=1.0)
        return go

    # ---- the cooldowns ----------------------------------------------------------------------------------------------
    def secret_technique():
        sim.start_cooldown('Secret Technique', TECHNIQUE_CD)
        st['technique_until'] = sim.t + TECHNIQUE_S
        sim.use('Secret Technique', gcd=1.0)

    def end_stalker(s):
        if st['finale'] > 0.0:
            strike('Final Performance', st['finale'] * FINALE_SHARE / min(FINALE_MOST, n), 'shadow',
                   targets=min(FINALE_MOST, n))
        st['finale'] = 0.0

    def shadow_stalker():
        sim.start_cooldown('Shadow Stalker', STALKER_CD)
        st.update(stalker_until=sim.t + STALKER_S, lingered=0.0, finale=0.0)
        if pick(2, 'Veiled Mark'):
            st['marked_until'] = sim.t + 15.0
        sim.use('Shadow Stalker', gcd=0.0)
        sim.busy_until = sim.t

        def check(s):
            if s.t + 1e-9 >= st['stalker_until']:
                end_stalker(s)
            else:
                s.at(st['stalker_until'] - s.t, check)
        sim.at(STALKER_S, check)

    def rotation(sim):
        t = sim.t
        if st['stealth']:
            return generator('Ambush')
        if rune and sim.ready('Shadow Stalker'):
            return shadow_stalker
        if rune and sim.ready('Secret Technique'):
            return secret_technique
        if st['cp'] >= 5:
            haste_out = (st['haste_until'] if pick(1, 'Crimson Tempest') else st['snd_until']) <= t + 2.0
            if pick(1, 'Crimson Tempest') and (haste_out or st['tempest'] < TEMPEST_STACKS
                                               or st['tempest_until'] <= t + 3.0):
                return finisher('Crimson Tempest')
            if not pick(1, 'Crimson Tempest') and haste_out:
                return finisher('Slice and Dice')
            if (pick(2, 'Veil of Blood') or (technique() and n > 1)) and st['rupture_until'] <= t + 1.0:
                return finisher('Rupture')
            return finisher('Eviscerate')
        if rune and stalker():
            return generator('Ambush')
        return generator('Backstab')

    sim.run(rotation)
