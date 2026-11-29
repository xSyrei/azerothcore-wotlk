"""Rune of the Sanctified Paragon (22), reworked (.agents/plans/rune-rework/22_SanctifiedParagon.md): the aura at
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
- Consecrated Charge: Charge (11578) once at the pull (it cannot be used in combat): the first tick 15% more.
- Sanctuary March (Divine Shield: free upkeep), Measured Devotion's cheaper upkeep: mana is not modelled. The upkeep
  (1% of base mana a second: 15 mana at 60) is assumed paid all fight.
- Bastion of Faith (threat), Weight of the Unworthy (a slow): no damage.
- Judgment's bonus in the aura (ParagonJudgment): Judgement of Light landing on its enemy (in the aura: melee), a
  Holy hit of half the aura's last tick (Radiant Judgment a whole one; the tick before Consecrated Charge's 15%),
  6 sec apart; none with a healing or shielding Manifestation. Not raised by Sanctified Condemnation (its stacks
  are on the aura's own tick only).
- Seal of Righteousness' proc (25742): spell crit, no miss (triggered); on autos, Crusader Strike and Divine Storm.
- The players' 1.3x on their own damage to creatures (rune_power.cpp PLAYER_DAMAGE_POWER) is not in the engine:
  neither the baseline's nor the rune's core abilities take it (rune spells' 2x do).
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 22, 'Sanctified Paragon', 'damage', 'dixecups'
SLOTS = [
    ['Boundless Sanctity', 'Hallowed Footsteps', 'Seat of the Paragon', 'Consecrated Charge', 'Sanctuary March'],
    ['Sanctified Condemnation', 'Merciful Ground', 'Shelter of the Paragon', 'Radiant Judgment', 'Healing Light'],
    ['Bastion of Faith', 'Weight of the Unworthy', 'Measured Devotion', 'Dawnward', "Paragon's Aegis"],
]

PARAGON_SHARE = 1.0             # of a Consecration tick (rework; runes.cpp:1918 today 0.4)
PARAGON_POWER = 0.15            # runes.cpp:1919, of max(Holy spell power, attack power / 2)
BOUNDLESS_OUTPUT = 1.0
DENSITY, DENSITY_MOST, BOUNDLESS_DENSITY = 0.05, 4, 0.08
CRUSADE_MORE = 1.0              # Crusader Strike on an enemy in the aura: its next tick there 100% more
SEAT_MS, SEAT_OUTPUT = 3.0, 1.1  # runes.cpp:1927-1928
CONDEMNATION_PCT, CONDEMNATION_STACKS = 0.03, 5  # runes.cpp:1929
DEVOTION_OUTPUT = 1.0           # runes.cpp:1935
CHARGE_TICK = 1.15              # runes.cpp:880
PARAGON_JUDGMENT, RADIANT_JUDGMENT = 0.5, 1.0   # runes.cpp:878
PARAGON_JUDGMENT_EVERY = 6.0    # runes.cpp:874
TICK_EVERY = 1.0                # 90731's period (patch_runes.py:260-262)
SUPPORT_SHARE, SUPPORT_COEFFICIENT = 0.4, 0.08     # the support pulse: 40% of a tick, as today
MERCIFUL_SHARE, LIGHT_SHARE, SHELTER_TICKS, SHELTER_EVERY = 1.0, 0.75, 5.0, 5.0
NO_DAMAGE = {'Merciful Ground', 'Shelter of the Paragon', 'Healing Light'}   # runes.cpp:3383-3416: they return first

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
    st.update(condemned=0, ticks=0, last_output=0.0, judged_at=-99.0)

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
        # ParagonJudgment: the aura's last tick (state.ParagonOutput), on Judgement's enemy, 6 sec apart.
        if (not rune or SLOTS[1][picks[1]] in NO_DAMAGE or st['last_output'] <= 0.0
                or sim.t - st['judged_at'] < PARAGON_JUDGMENT_EVERY - 1e-9):
            return
        st['judged_at'] = sim.t
        share = RADIANT_JUDGMENT if pick(1, 'Radiant Judgment') else PARAGON_JUDGMENT
        sim.hit('Paragon Judgment', st['last_output'] * share, 'holy', 'spell', rune=True)

    def crusader(sim):
        sim.hit('Crusader Strike', sim.normalized() * D.effect(CRUSADER_STRIKE, 1) / 100.0, 'physical', 'melee')
        if rune:
            st['crusade'] = True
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
        st['last_output'] = amount                                         # ParagonOutput, before the charge
        if st['ticks'] == 1 and pick(0, 'Consecrated Charge'):
            amount *= CHARGE_TICK
        if rune and SLOTS[1][picks[1]] in NO_DAMAGE:
            support = (amount / PARAGON_SHARE * SUPPORT_SHARE + p.healing_power * SUPPORT_COEFFICIENT * SUPPORT_SHARE)
            if pick(1, 'Merciful Ground') or pick(1, 'Healing Light'):
                share = MERCIFUL_SHARE if pick(1, 'Merciful Ground') else LIGHT_SHARE
                sim.heal('Paragon heal', support * share, rune=True, modifiers=True)
            elif st['ticks'] % int(SHELTER_EVERY) == 1:
                sim.shield('Shelter of the Paragon', support * p.healing_done * SHELTER_TICKS, rune=True)
            return
        if pick(1, 'Sanctified Condemnation'):
            amount *= 1.0 + CONDEMNATION_PCT * st['condemned']             # the stacks before this tick
            st['condemned'] = min(CONDEMNATION_STACKS, st['condemned'] + 1)
        amount *= 1.0 + (BOUNDLESS_DENSITY if pick(0, 'Boundless Sanctity') else DENSITY) * min(DENSITY_MOST, n - 1)
        sim.hit('Sanctified Paragon', amount, 'holy', 'spell', targets=n, rune=True)
        if st.get('crusade'):
            st['crusade'] = False
            sim.hit('Sanctified Paragon (Crusader Strike)', amount * CRUSADE_MORE, 'holy', 'spell', rune=True)

    sim.start_autos()
    sim.on_swing.append(on_swing)

    def rotation(sim):
        if rune and not st.get('on'):
            st['on'] = True
            return lambda: sim.use('Consecration', lambda s: s.every(TICK_EVERY, aura_tick))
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
