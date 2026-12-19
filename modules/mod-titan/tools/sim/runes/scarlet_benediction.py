"""Rune of Scarlet Benediction (52), healer, after the rework
(.agents/plans/rune-rework/52_ScarletBenediction.md). Code: src/runes.cpp ScarletDirectHeal (a direct heal releases
every Echo), CrimsonBurst, GainBenediction, AnomalyTick, Spiritbloom, ScarletHit; constants after the ScarletModifier
enum (RUNE_THIRD: every share is a third, rune power triples it). The Echo's repeat and the Crimson Burst are bigger
(SB_* to tune), and the rotation builds four Echoes with the instants, then releases them with one Holy Light.
Vow of the Wounded is 90% on an ally below 35% (SB_VOW; a fifth of the releases, SB_VOW_SHARE). Heals name their
ally where the model knows it (the effective-healing cap, engine.py, TITAN_SIM_EFFECTIVE=1); the Echoed ally, the
burst's five and the rest go to the most injured.

Before the rework (the model it grew from; its approximations hold where the above does not change them):

Rune of Scarlet Benediction (52), healer: src/runes.cpp ScarletHit, ScarletDirectHeal, GainBenediction,
CrimsonBurst, AddEcho (constants at runes.cpp:1239-1287; RUNE_THIRD: every share is a third, rune power triples it).

The Hero heals a 5-ally group: Holy Shock on cooldown, Power Word: Shield and Renew place Echoes (4 at most), the
direct heal (Flash of Light, or Holy Light / Spiritbloom) goes on an Echoed ally, spending it for a 50% repeat and a
Benediction; at 5, the next direct heal releases the Crimson Burst (60% of it to 5 allies).

Its heals over time (Reversion, Lingering Light) are built from RuneHealing or a repeat of a heal,
the healing-done multiplier already in them; the core applies it again on each tick (SpellAuraEffects.cpp:6636), so
the code takes it out of their tick (TickBeforeHealingDone): paid once. Before the fix (TITAN_SIM_ONCE=0) it was paid
twice.
"""

import os

import data as D

ONCE = os.environ.get('TITAN_SIM_ONCE', '1') == '1'

RUNE, NAME, ROLE, PROFILE = 52, 'Scarlet Benediction', 'heal', 'healer'
SLOTS = [
    ['Echoing Shock', 'Resonant Echo', 'Scarlet Bloom', 'Shielded Echo', 'Renewing Echo'],
    ['Reversion', 'Echo Chamber', 'Vow of the Wounded', 'Lingering Light', 'Drifting Petals'],
    ['Crimson Tide', 'Spiritbloom', 'Temporal Anomaly', 'Stasis', 'Crimson Absolution'],
]

THIRD = 1.0 / 3.0
_e = lambda k, v: float(os.environ.get(k, v))
# The rework (SB_* to tune): the tooltip's shares, stored as thirds.
ECHO_SHARE, RESONANT_SHARE = _e('SB_ECHO', '0.45') * THIRD, _e('SB_RESONANT', '0.6') * THIRD
VOW_SHARE, VOW_PART = _e('SB_VOW', '0.9') * THIRD, _e('SB_VOW_SHARE', '0.2')
BURST_SHARE, BURST_ALLIES, ECHOES_MOST, BENEDICTION_MOST = _e('SB_BURST', '1.2') * THIRD, 5, 4, 5
TIDE_ALLIES = 8                                     # Crimson Tide: the burst's allies (each Echoed)
SHOCK_POWER, SHOCK_EVERY = _e('SB_SHOCK', '1.0') * THIRD, 12.0     # Echoing Shock
SHIELDED_SHARE = _e('SB_SHIELDED', '0.3') * THIRD                  # Shielded Echo: the absorb's share
DRIFT_EVERY = 10.0                                                 # Drifting Petals
SPEND_ALL = os.environ.get('SB_ALL', '1') == '1'             # the rework: a direct heal spends every Echo
ECHO_CHAMBER_KEPT = 1
CHAMBER_EVERY = _e('SB_CHAMBER_EVERY', '8')   # Echo Chamber: once every this many sec
RELEASE_AT = int(_e('SB_RELEASE', '4'))     # the rotation: release the Echoes once this many are up
ABSOLUTION_MORE = _e('SB_ABSOLUTION', '1.25')            # the rework: Crimson Absolution's burst this much more
BLOOM_POWER = _e('SB_BLOOM', '1.0') * THIRD
REVERSION_TICK, LINGERING_SHARE = _e('SB_REVERSION', '0.25') * THIRD, _e('SB_LINGER', '0.2')
SPIRITBLOOM_POWER, SPIRITBLOOM_SPLIT = _e('SB_SPIRIT', '2.0') * THIRD, 0.5
ANOMALY_SHIELD, ANOMALY_ALLIES, STASIS_CHARGES = _e('SB_ANOM', '0.2') * THIRD, 4, int(_e('SB_STASIS', '2'))
ANOMALY_ECHOES = int(_e('SB_ANOM_ECHOES', '1'))      # the rework: the bubble Echoes this many
ALLIES = 5
SHIELD_EVERY, RENEW_EVERY = 6.0, 5.0

HOLY_SHOCK, HOLY_LIGHT, FLASH_OF_LIGHT = D.rank_at(25914), D.rank_at(635), D.rank_at(19750)
RENEW, PWS = D.rank_at(139), D.rank_at(17)


def core_heal(sim, spell_id, coef_kind='direct'):
    """A core heal's amount as cast (before its crit): its base and its share of healing power, with the Hero's
    healing-done multiplier (what the rune repeats a share of: runes.cpp _castHeal)."""
    coef = D.coefficient(spell_id, coef_kind)
    coef = D.default_coefficient(spell_id) if coef is None else coef
    return (D.effect(spell_id, 0) + coef * sim.p.healing_power) * sim.p.healing_done


def rune_power(sim):
    """RuneHealing: spell power with the healing-done multiplier."""
    return sim.p.healing_power * sim.p.healing_done


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(echoes=0, shield_echoes=0, benediction=0, bloom=0, stasis=0)

    def again():
        """The healing-done multiplier on a heal over time's tick of the rune's: 1 once it is taken out of the
        tick (TickBeforeHealingDone), the core's again on landing before the fix."""
        return 1.0 if ONCE else sim.p.healing_done

    def add_echo(n=1):
        if rune:
            st['echoes'] = min(ECHOES_MOST, st['echoes'] + n)

    def gain_benediction():
        st['benediction'] = min(BENEDICTION_MOST, st['benediction'] + 1)
        if st['benediction'] == BENEDICTION_MOST:
            if pick(2, 'Temporal Anomaly'):
                for _ in range(ANOMALY_ALLIES):
                    sim.shield('Temporal Anomaly', rune_power(sim) * ANOMALY_SHIELD, rune=True)
                add_echo(ANOMALY_ECHOES)
            if pick(2, 'Stasis'):
                st['stasis'] = STASIS_CHARGES

    def spend_benediction():
        if st['benediction'] >= BENEDICTION_MOST:
            st['benediction'] = 0
            return True
        return False

    def direct_heal(sim, source, amount_cast, land=None):
        """A direct heal landed (amount as cast, the healing-done multiplier in it): its own heal (land(); a core
        heal by default), then the rune's (ScarletDirectHeal)."""
        if land:
            land()
        else:
            sim.heal(source, amount_cast / sim.p.healing_done)
        if not rune:
            return
        if spend_benediction():
            burst = BURST_SHARE * (ABSOLUTION_MORE if pick(2, 'Crimson Absolution') else 1.0)
            allies = min(ALLIES, TIDE_ALLIES) if pick(2, 'Crimson Tide') else BURST_ALLIES
            sim.heal('Crimson Burst', amount_cast * burst, targets=allies, rune=True, modifiers=False)
            tide = allies if pick(2, 'Crimson Tide') else 0
        else:
            tide = 0
        # The rework: the heal spends every Echo (each Echoed ally healed again for a share of it), not one.
        spent = st['echoes'] if SPEND_ALL else min(1, st['echoes'])
        shielded = min(spent, st['shield_echoes'])
        st['echoes'] -= spent
        st['shield_echoes'] -= shielded
        for i in range(spent):
            share = RESONANT_SHARE if pick(0, 'Resonant Echo') else ECHO_SHARE
            if pick(1, 'Vow of the Wounded'):
                share = share * (1 - VOW_PART) + VOW_SHARE * VOW_PART        # an ally below 35% part of the time
            repeat = sim.heal('Scarlet Echo', amount_cast * share, rune=True, modifiers=False)
            if i < shielded and pick(0, 'Shielded Echo'):
                sim.shield('Shielded Echo', amount_cast * SHIELDED_SHARE, rune=True)
            if pick(0, 'Renewing Echo') and st.get('renews', 0) > 0:
                renew_ticks(sim, 1)                                         # the Renew renewed: one more round
            if pick(1, 'Lingering Light'):
                sim.heal('Lingering Light', repeat * LINGERING_SHARE * again(), modifiers=False)
            gain_benediction()
            if pick(1, 'Echo Chamber') and not SPEND_ALL:
                add_echo()
        if spent and pick(1, 'Echo Chamber') and SPEND_ALL and sim.t - st.get('chamber_at', -99.0) >= CHAMBER_EVERY:
            st['chamber_at'] = sim.t
            add_echo(ECHO_CHAMBER_KEPT)                                     # the rework: one stays
        if tide:
            add_echo(tide)                                                  # Crimson Tide: after the release
        if spent and pick(1, 'Drifting Petals') and sim.t - st.get('drift_at', -99.0) >= DRIFT_EVERY:
            st['drift_at'] = sim.t
            add_echo()
        if st['bloom'] > 0:
            st['bloom'] -= 1
            sim.heal('Scarlet Bloom', rune_power(sim) * BLOOM_POWER, rune=True, modifiers=False)

    def holy_shock(sim):
        sim.heal('Holy Shock', D.effect(HOLY_SHOCK, 0) + D.coefficient(HOLY_SHOCK) * sim.p.healing_power)
        add_echo()
        if pick(0, 'Echoing Shock') and sim.t - st.get('shock_at', -99.0) >= SHOCK_EVERY:
            st['shock_at'] = sim.t
            sim.heal('Echoing Shock', rune_power(sim) * SHOCK_POWER, rune=True, modifiers=False)
            add_echo()

    def renew_ticks(sim, rounds):
        per_tick = D.effect(RENEW, 0) + D.coefficient(RENEW, 'dot') * sim.p.healing_power   # dot_bonus is per tick
        for i in range(1, 1 + rounds):
            sim.at(3.0 * i, lambda s: s.heal('Renew', per_tick, can_crit=False))

    def renew(sim):
        if pick(1, 'Reversion'):
            tick = rune_power(sim) * REVERSION_TICK
            for i in range(1, 7):                                       # every 2 sec for 12 (twice below half: 25%)
                sim.at(2.0 * i, lambda s: s.heal('Reversion', tick * 1.25 * again(), rune=True,
                                                 modifiers=False, can_crit=False))
        else:
            renew_ticks(sim, 5)
        st['renews'] = st.get('renews', 0) + 1
        sim.at(15.0, lambda s: st.update(renews=max(0, st['renews'] - 1)))
        add_echo()
        if pick(0, 'Scarlet Bloom'):
            st['bloom'] = min(ECHOES_MOST, st['bloom'] + 1)

    def shield(sim):
        sim.shield('Power Word: Shield', (D.effect(PWS, 0) + 0.8068 * sim.p.healing_power) * sim.p.healing_done)
        if rune and st['echoes'] < ECHOES_MOST:
            st['shield_echoes'] = min(ECHOES_MOST, st['shield_echoes'] + 1)
        add_echo()

    def spiritbloom(sim):
        # The rework: with 5 Benediction its others are healed in full and the Crimson Burst still goes off (the
        # direct heal spends the Benediction).
        spent = st['benediction'] >= BENEDICTION_MOST if SPEND_ALL else spend_benediction()
        heal = sim.p.healing_power * SPIRITBLOOM_POWER          # SpellBaseHealingBonusDone, no multiplier
        # Its heal is a rune spell with caster modifiers (as Greater Heal or Holy Light: MendAs), counted as a direct
        # heal for the rune (its amount as cast: the multiplier in, rune power not yet).
        # The rework: its Echoes and burst repeat what it heals (rune power in), not a third of it.
        direct_heal(sim, 'Spiritbloom', heal * sim.p.healing_done * (3.0 if SPEND_ALL else 1.0),
                    lambda: sim.heal('Spiritbloom', heal, rune=True))
        sim.heal('Spiritbloom (others)', heal * (1.0 if spent else SPIRITBLOOM_SPLIT), targets=3, rune=True)

    def flash(sim):
        direct_heal(sim, 'Flash of Light', core_heal(sim, FLASH_OF_LIGHT))

    def holy_light(sim):
        direct_heal(sim, 'Holy Light', core_heal(sim, HOLY_LIGHT))

    def rotation(sim):
        instant = st['stasis'] > 0
        if not (rune and SPEND_ALL):
            return old_rotation(sim, instant)
        # The rework's rotation: build Echoes with the instants, release them with one direct heal when they are
        # full (or when nothing builds), the Crimson Burst with it when it is charged.
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(D.rank_at(20473)))
        full = st['echoes'] >= RELEASE_AT or (st['benediction'] >= BENEDICTION_MOST and st['echoes'] > 0)
        if not full and sim.ready('Power Word: Shield'):
            return lambda: sim.use('Power Word: Shield', shield, cooldown=SHIELD_EVERY)
        if not full and sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if pick(2, 'Spiritbloom'):
            if instant:
                st['stasis'] -= 1
            return lambda: sim.use('Spiritbloom', spiritbloom, cast=0.0 if instant else 2.5)
        if instant:
            st['stasis'] -= 1
            return lambda: sim.use('Holy Light', holy_light)
        if st['echoes'] > 0:
            return lambda: sim.use('Holy Light', holy_light, cast=D.cast_time(HOLY_LIGHT))
        return lambda: sim.use('Flash of Light', flash, cast=D.cast_time(FLASH_OF_LIGHT))

    def old_rotation(sim, instant):
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(D.rank_at(20473)))
        # A healer's upkeep: a shield every 6 sec, Renew kept on three allies (one every 5 sec); the rest of the
        # time direct heals.
        if sim.ready('Power Word: Shield'):
            return lambda: sim.use('Power Word: Shield', shield, cooldown=SHIELD_EVERY)
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if pick(2, 'Spiritbloom'):
            if instant:
                st['stasis'] -= 1
            return lambda: sim.use('Spiritbloom', spiritbloom, cast=0.0 if instant else 2.5)
        if instant:
            st['stasis'] -= 1
            return lambda: sim.use('Holy Light', holy_light)
        if st['echoes'] > 0 or not rune:
            return lambda: sim.use('Holy Light', holy_light, cast=D.cast_time(HOLY_LIGHT))
        return lambda: sim.use('Flash of Light', flash, cast=D.cast_time(FLASH_OF_LIGHT))

    sim.run(rotation)
