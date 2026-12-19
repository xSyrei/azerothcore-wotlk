"""Rune of the Sanctified Paragon (22), own-kit rework (.agents/plans/rune-own-kit): Judgment, Crusader Strike, Holy
Shock and Shield of Righteousness no longer feed the aura. Turning it on bursts for 2 ticks on every enemy (BURST, once
every 15 sec: here once, at the pull); an enemy 3 ticks in a row in it takes 10% more (DWELL). Rekindled Presence (the
first 6 sec 15% more), Radiant Pulse (every fifth tick doubled), Tithe of the Throng (mana: not modelled), Paragon's
Mercy (Merciful Ground at 75%), Bastion of Faith (threat), Dawnward and Paragon's Aegis (shields: no damage).

Before that:
Rune of the Sanctified Paragon (22), reworked (.agents/plans/rune-rework/22_SanctifiedParagon.md): the aura at
100% of a Consecration tick (PARAGON_SHARE), 5% more for each other enemy in it (DENSITY; Boundless Sanctity 8%, no
longer weaker), Crusader Strike doubling the aura's next tick on its enemy (CRUSADE_MORE), Sanctified Condemnation 3%
a stack, Measured Devotion no longer weaker; the healing and protection Manifestations pulse at today's 40% of a tick
(SUPPORT_SHARE) and are scored as healing (run with TITAN_SIM_PROFILE=healer). The baseline (picks None) unchanged.
Rune of the Sanctified Paragon (22), "any role" (Catalog.lua:52: damage, healer and tank), modelled here as a damage
rune on Dixecups: src/runes.cpp ParagonTick, SanctifiedGround, ParagonJudgment, ParagonAbility (runes.cpp:3158-3460;
constants at runes.cpp:856-880 and 1917-1935). Its healing and protection options (Merciful Ground, Shelter of the
Paragon, Healing Light, Dawnward, Paragon's Aegis) and its Holy Shock / Shield of Righteousness interactions are not
scored by a damage run: they show as no damage (the three healing / shielding Manifestations as a loss: the aura stops
dealing damage).

Dixecups plays a Retribution-style kit at 60 on a two-hander: Seal of Righteousness up (its swings' and strikes'
Holy proc), Judgement of Light (Judgement of Righteousness) on cooldown, Crusader Strike, Divine Storm, Consecration,
Exorcism (1.5 sec cast) as filler, auto attacks. Baseline: Consecration cast on cooldown (8 sec, ground that ticks
every second). The rune: Consecration cast once (t=0) turns the aura on for the fight (runes.cpp:11878-11903); its
GCDs go to the rest of the kit; the aura ticks every second (90731's 1 sec period) on every enemy within its reach.

Approximations:
- The pack stands within 4 yards of the Hero (melee): every radius option reaches all 5; Boundless Sanctity's 12
  yards buys nothing, Hallowed Footsteps' 4 yards loses nothing (and its trail, made only when moving, adds nothing:
  the Hero stands still).
- Standing still the whole fight: Seat of the Paragon's 10% from the tick 3 sec after the first (StillSince is the
  first tick's time, runes.cpp:3352-3366).
- Tithe of the Throng's and Measured Devotion's cheaper upkeep: mana is not modelled. The upkeep
  (1% of base mana a second: 15 mana at 60) is assumed paid all fight.
- Bastion of Faith (threat), Weight of the Unworthy (a slow), Dawnward and Paragon's Aegis (shields): no damage.
- Seal of Righteousness' proc (25742): spell crit, no miss (triggered); on autos, Crusader Strike and Divine Storm.
- The players' 1.3x on their own damage to creatures (rune_power.cpp PLAYER_DAMAGE_POWER) is not in the engine:
  neither the baseline's nor the rune's core abilities take it (rune spells' 2x do).
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 22, 'Sanctified Paragon', 'damage', 'dixecups'
SLOTS = [
    ['Boundless Sanctity', 'Hallowed Footsteps', 'Seat of the Paragon', 'Rekindled Presence', 'Tithe of the Throng'],
    ['Sanctified Condemnation', 'Merciful Ground', 'Shelter of the Paragon', 'Radiant Pulse', "Paragon's Mercy"],
    ['Bastion of Faith', 'Weight of the Unworthy', 'Measured Devotion', 'Dawnward', "Paragon's Aegis"],
]

PARAGON_SHARE = 1.0             # of a Consecration tick (rework; runes.cpp:1918 today 0.4)
PARAGON_POWER = 0.15            # runes.cpp:1919, of max(Holy spell power, attack power / 2)
BOUNDLESS_OUTPUT = 1.0
DENSITY, DENSITY_MOST, BOUNDLESS_DENSITY = 0.05, 4, 0.08
BURST = 2.0                     # turning the aura on: two ticks on every enemy in it
DWELL_TICKS, DWELL = 3, 1.1     # in the aura 3 ticks in a row: 10% more from it
SEAT_MS, SEAT_OUTPUT = 3.0, 1.1  # runes.cpp:1927-1928
CONDEMNATION_PCT, CONDEMNATION_STACKS = 0.03, 5  # runes.cpp:1929
DEVOTION_OUTPUT = 1.0           # runes.cpp:1935
REKINDLED_TICKS, REKINDLED_OUTPUT = 6, 1.15     # Rekindled Presence: the first 6 sec
RADIANT_PULSE_EVERY, RADIANT_PULSE = 5, 2.0
TICK_EVERY = 1.0                # 90731's period (patch_runes.py:260-262)
SUPPORT_SHARE, SUPPORT_COEFFICIENT = 0.4, 0.08     # the support pulse: 40% of a tick, as today
MERCIFUL_SHARE, LIGHT_SHARE, SHELTER_TICKS, SHELTER_EVERY = 1.0, 0.75, 5.0, 5.0
NO_DAMAGE = {'Merciful Ground', 'Shelter of the Paragon', "Paragon's Mercy"}   # runes.cpp:3383-3416: they return first

CONSECRATION = D.rank_at(26573)     # 20924 at 60: 56 a tick
JUDGEMENT = D.rank_at(20271)
JOR = 20187                         # Judgement of Righteousness (Seal of Righteousness's)
CRUSADER_STRIKE, DIVINE_STORM, EXORCISM = D.rank_at(35395), D.rank_at(53385), D.rank_at(879)


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    sp, ap = p.spell_power, p.attack_power
    st = sim.state
    st.update(condemned=0, ticks=0)

    # Consecration's tick as the core makes one (its rank, 4% of spell power and of attack power: spell_bonus_data).
    cons_tick = D.effect(CONSECRATION, 0) + D.coefficient(CONSECRATION, 'dot') * sp \
        + D.coefficient(CONSECRATION, 'ap_dot') * ap

    def seal(sim, hits=1):
        """Seal of Righteousness: (2.2% of attack power and 4.4% of Holy spell power) x weapon speed a hit
        (spell_paladin.cpp:1220)."""
        amount = (ap * 0.022 + 0.044 * sp) * p.weapon[2]
        sim.hit('Seal of Righteousness', amount, 'holy', 'spell', targets=hits, landed=1.0)

    def on_swing(sim, hand):
        seal(sim)

    def judgement(sim):
        amount = D.effect(JOR, 0) + D.coefficient(JOR) * sp + D.coefficient(JOR, 'ap') * ap
        sim.hit('Judgement of Righteousness', amount, 'holy', 'spell')

    def crusader(sim):
        sim.hit('Crusader Strike', sim.normalized() * D.effect(CRUSADER_STRIKE, 1) / 100.0, 'physical', 'melee')
        seal(sim)

    def storm(sim):
        targets = min(n, D.row(DIVINE_STORM)[D.F['MaxTargets']] or 4)
        sim.hit('Divine Storm', sim.weapon() * D.effect(DIVINE_STORM, 2) / 100.0, 'physical', 'melee', targets=targets)
        seal(sim, targets)

    def exorcism(sim):
        sim.hit('Exorcism', D.effect(EXORCISM, 0) + D.coefficient(EXORCISM) * sp + D.coefficient(EXORCISM, 'ap') * ap,
                'holy', 'spell')

    def consecration(sim):
        """The core's ground: a tick a second for 8 sec on every enemy in it (no miss, no crit)."""
        for i in range(1, int(D.duration(CONSECRATION)) + 1):
            sim.at(float(i), lambda s: s.hit('Consecration', cons_tick, 'holy', 'dot', targets=n))

    # ---- the aura ---------------------------------------------------------------------------------------------
    output = (cons_tick + max(sp, ap / 2.0) * PARAGON_POWER) * PARAGON_SHARE    # ParagonTick x PARAGON_SHARE
    if pick(0, 'Boundless Sanctity'):
        output *= BOUNDLESS_OUTPUT
    if pick(2, 'Measured Devotion'):
        output *= DEVOTION_OUTPUT
    first_tick = TICK_EVERY

    def aura_tick(sim):
        st['ticks'] += 1
        amount = output
        if pick(0, 'Seat of the Paragon') and sim.t - first_tick >= SEAT_MS - 1e-6:
            amount *= SEAT_OUTPUT
        if st['ticks'] <= REKINDLED_TICKS and pick(0, 'Rekindled Presence'):
            amount *= REKINDLED_OUTPUT
        if rune and SLOTS[1][picks[1]] in NO_DAMAGE:
            support = (amount / PARAGON_SHARE * SUPPORT_SHARE + p.healing_power * SUPPORT_COEFFICIENT * SUPPORT_SHARE)
            if pick(1, 'Merciful Ground') or pick(1, "Paragon's Mercy"):
                share = MERCIFUL_SHARE if pick(1, 'Merciful Ground') else LIGHT_SHARE
                sim.heal('Paragon heal', support * share, rune=True, modifiers=True)
            elif st['ticks'] % int(SHELTER_EVERY) == 1:
                sim.shield('Shelter of the Paragon', support * p.healing_done * SHELTER_TICKS, rune=True)
            return
        if pick(1, 'Sanctified Condemnation'):
            amount *= 1.0 + CONDEMNATION_PCT * st['condemned']             # the stacks before this tick
            st['condemned'] = min(CONDEMNATION_STACKS, st['condemned'] + 1)
        amount *= 1.0 + (BOUNDLESS_DENSITY if pick(0, 'Boundless Sanctity') else DENSITY) * min(DENSITY_MOST, n - 1)
        if st['ticks'] % RADIANT_PULSE_EVERY == 0 and pick(1, 'Radiant Pulse'):
            amount *= RADIANT_PULSE
        if st['ticks'] > DWELL_TICKS:                                      # the pack stands in it all fight
            amount *= DWELL
        sim.hit('Sanctified Paragon', amount, 'holy', 'spell', targets=n, rune=True)

    def awaken(sim):
        """Turning the aura on: its burst (2 ticks, every enemy), then a tick a second."""
        if SLOTS[1][picks[1]] not in NO_DAMAGE:
            burst = output * BURST * (REKINDLED_OUTPUT if pick(0, 'Rekindled Presence') else 1.0)
            sim.hit('Sanctified Burst', burst, 'holy', 'spell', targets=n, rune=True)
        sim.every(TICK_EVERY, aura_tick)

    sim.start_autos()
    sim.on_swing.append(on_swing)

    def rotation(sim):
        if rune and not st.get('on'):
            st['on'] = True
            return lambda: sim.use('Consecration', awaken)
        if sim.ready('Judgement'):
            return lambda: sim.use('Judgement', judgement, cooldown=D.cooldown(JUDGEMENT))
        if sim.ready('Crusader Strike'):
            return lambda: sim.use('Crusader Strike', crusader, cooldown=D.cooldown(CRUSADER_STRIKE))
        if sim.ready('Divine Storm'):
            return lambda: sim.use('Divine Storm', storm, cooldown=D.cooldown(DIVINE_STORM))
        if not rune and sim.ready('Consecration'):
            return lambda: sim.use('Consecration', consecration, cooldown=D.cooldown(CONSECRATION))
        if sim.ready('Exorcism'):
            return lambda: sim.use('Exorcism', exorcism, cast=D.cast_time(EXORCISM), cooldown=D.cooldown(EXORCISM))
        return None

    sim.run(rotation)
