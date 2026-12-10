"""Rune of the Stormreaver (43), after its rework (.agents/plans/rune-rework/43_Stormreaver.md): today's module with the
reworked numbers (marked "rework"); the baseline (picks None) unchanged.
Rune of the Stormreaver (43), damage: src/runes.cpp StormDischarge, Discharge, StaticStrikes, StormReset,
Stormbringer, LavaReset, Tempo, Stormstruck, ThrowThunderbomb, LavaLashMultiplier, LavaLashed, MagmaBreaker,
StormfrontTick (runes.cpp:10229-10585; constants at runes.cpp:1810-1853) and its scripts (runes.cpp:12945-12968,
13584, 14087-14320).

Dixecups (two-hander, 1028 attack power, 1797 spell power) plays an Enhancement kit: Lightning Shield up, Stormstrike
on cooldown, Lava Lash (or Magma Breaker) on cooldown, Flame Shock kept up and Earth Shock otherwise (the shocks
share 6 sec), auto attacks. Lava Lash (60103) takes any weapon (hero_resources.cpp OnLoadSpellCustomAttr drops its
off-hand requirement): with no off-hand weapon it strikes with the main hand (the core's BASE_ATTACK), 100% of
weapon damage as Fire.

Approximations:
- Procs are expected values on accumulators: a reset when the chance a swing (or Flame Shock tick) built up while the
  ability cooled reaches one (Stormbringer, 20% / 35%; the Flame Shock reset 25%, 1.5 sec apart).
- Lightning Shield: never struck (its charges only spent by Static Strikes; recast to 3 when Static Strikes wants
  them). Its discharge (once a second) on Stormstrike's, Thunderbomb's and Magma Breaker's casts (melee abilities).
- The pack stands clumped before the Hero: Thunderbomb's 8 yards, Magma Breaker's cone, Stormfront's 8 yards and
  Violent Grounding's 8 reach all 5; Eye of the Tempest only on the lone enemy.
- Stormstrike's 20% Nature debuff (4 charges): on Earth Shock only (the rune's strikes would take and spend it too:
  not modelled), the same in the baseline.
- Maelstrom (2 Maelstrom Weapon stacks a reset): an instant Lightning Bolt at 5 stacks (the Hero has no Maelstrom
  Weapon talent: only the option's stacks).
- Thunderbomb: LastStormstrike is its raw blast (before armor and crit, runes.cpp:10473), Echoing Strike repeats 30%
  of that; Stormstrike's is its landed hits (GetHitDamage). Tempo (93096, 5% damage done a stack) on everything.
- Windfury / Flametongue weapons are not modelled (Lava Lash's Flametongue bonus: none); the players' 1.3x
  (rune_power.cpp) is not in the engine.
- Molten Spread: Lava Lash on a Flame Shocked target spreads it to the pack (up to 4) for the time it has left.
  White-Hot: 100% of attack power over 6 sec, a fresh burn each Lava Lash (its 6 sec cooldown: no overlap).
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 43, 'Stormreaver', 'damage', 'dixecups'
SLOTS = [
    ['Thunderbomb', 'Static Strikes', 'Eye of the Tempest', 'Echoing Strike', 'Overcharge'],
    ['Magma Breaker', 'Molten Spread', 'White-Hot', 'Hot Hand', 'Cinder Echo'],
    ['Stormfront', 'Tempo', 'Ride the Lightning', 'Maelstrom', 'Violent Grounding'],
]

STORMBRINGER_CHANCE, OVERCHARGE_CHANCE = 0.20, 0.45            # runes.cpp:1825, 1842
MOLTEN_CHARGE, LAVA_RESET_CHANCE = 1.4, 0.25                    # runes.cpp:1825
ERUPTION_AP = 0.55                                              # runes.cpp:1826
DISCHARGE_SP, DISCHARGE_AP, DISCHARGE_EVERY = 0.33, 0.1, 1.0    # runes.cpp:1827-1828
STORMSTRUCK, MOLTEN_CHARGE_S = 8.0, 8.0                         # runes.cpp:1828, 1847
THUNDERBOMB_WEAPON, EYE_OF_THE_TEMPEST, ECHOING_SHARE = 0.65, 2.0, 0.4   # runes.cpp:1841-1842
MAGMA_WEAPON, MAGMA_TARGETS = 0.35, 8                           # runes.cpp:1843, 1852
STORM_PULSE_AP, STORM_PULSE_EVERY, STORMFRONT_S, STORM_TARGETS = 0.08, 2.0, 16.0, 5   # runes.cpp:1845-1848, 1852
GROUNDING_SHARE, GROUNDING_TARGETS = 0.5, 1000                     # runes.cpp:1845, 1853
RIDE_HASTE, RIDE_S = 0.4, 6.0                                   # 91408 (20% melee haste), runes.cpp:1847
THUNDERBOMB_FUSE, ECHOING_EVERY, ECHOING_STRIKES = 1.0, 1.0, 2  # runes.cpp:1848
LAVA_RESET_EVERY = 1.5                                          # runes.cpp:1849
HOT_HAND_CHANCE, HOT_HAND, WHITE_HOT_AP, CINDER_SHARE = 0.6, 1.6, 0.4, 1.0
WHITE_HOT_SPREAD, CINDER_SPREAD = 0.25, 0.4        # rework: on each other enemy the Eruption hits
STATIC_STRIKES, TEMPO_MOST, MAELSTROM_STACKS = 3, 5, 3          # runes.cpp:1851
TEMPO_PCT, TEMPO_S = 0.04, 10.0                                 # 93096 (patch_runes.py:2231)
THUNDERBOMB_TARGETS = 10                                        # runes.cpp:1852
STORMSTRIKE_DEBUFF = 0.2                                        # 17364 effect 0

STORMSTRIKE, LIGHTNING_SHIELD = D.rank_at(17364), D.rank_at(324)
FLAME_SHOCK, EARTH_SHOCK, LIGHTNING_BOLT = D.rank_at(8050), D.rank_at(8042), D.rank_at(403)
DISCHARGE_RANK = D.rank_at(26364)                               # the shield's rank's damage (26363 at 60)
LAVA_LASH = D.rank_at(60103)
THUNDERBOMB, MAGMA_BREAKER = 93091, 93093


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    sp, ap = p.spell_power, p.attack_power
    st = sim.state
    st.update(charges=0, last_discharge=-99.0, storm_acc=0.0, lava_acc=0.0, lava_reset_at=-99.0, tempo_last=0,
              last_ss=0.0, ss_at=-99.0, fs_until=-1.0, fs_spread_until=-1.0, maelstrom=0, stormfront_until=-1.0,
              molten=-99.0, ss_debuff=-99.0, hot=False)
    ss_name = 'Thunderbomb' if pick(0, 'Thunderbomb') else 'Stormstrike'
    lash_name = 'Magma Breaker' if pick(1, 'Magma Breaker') else 'Lava Lash'

    def tempo():
        return 1.0 + TEMPO_PCT * sim.stacks('Tempo')

    def strike(source, amount, school, kind='spell', targets=1, crit=True, landed=1.0, rune_spell=True, mods=True):
        """A rune strike (always hits): Tempo through the Hero's modifiers or SchoolBonus (mods), not on a share
        of a hit that already had it (Echoing Strike)."""
        return sim.hit(source, amount * (tempo() if mods else 1.0), school, kind, targets=targets, landed=landed,
                       rune=rune_spell, can_crit=crit)

    # ---- resets (StormReset) ------------------------------------------------------------------------------------
    def storm_reset(sim):
        if pick(2, 'Ride the Lightning'):
            sim.apply('Ride the Lightning', RIDE_S)
        if pick(2, 'Maelstrom'):
            st['maelstrom'] = min(5, st['maelstrom'] + MAELSTROM_STACKS)

    def tempo_step(which):
        if not pick(2, 'Tempo'):
            return
        if st['tempo_last'] and st['tempo_last'] != which:
            sim.apply('Tempo', TEMPO_S, stacks=1, most=TEMPO_MOST)
        st['tempo_last'] = which

    # ---- Lightning Shield's discharge ---------------------------------------------------------------------------
    def discharge_amount():
        return (D.effect(DISCHARGE_RANK, 0) + sp * DISCHARGE_SP + ap * DISCHARGE_AP)

    def discharge(sim):
        amount = discharge_amount()
        strike('Lightning Shield discharge', amount, 'nature', crit=False)   # 91407: no crit
        if pick(2, 'Violent Grounding') and n > 1:
            strike('Violent Grounding', amount * GROUNDING_SHARE, 'nature', targets=min(n - 1, GROUNDING_TARGETS),
                   crit=False)

    def melee_ability(sim):
        """StormDischarge: a melee ability's hit, the shield up, once a second."""
        if rune and st['charges'] and sim.t - st['last_discharge'] >= DISCHARGE_EVERY - 1e-9:
            st['last_discharge'] = sim.t
            discharge(sim)

    # ---- autos (their own loop: Ride the Lightning's haste, Tempo) ------------------------------------------------
    def swing(sim):
        landed = sim.melee_land(False)
        sim.hit('Auto attack', sim.weapon() * tempo(), 'physical', 'auto')
        if rune:
            chance = OVERCHARGE_CHANCE if pick(0, 'Overcharge') else STORMBRINGER_CHANCE
            if not sim.ready(ss_name):
                st['storm_acc'] += chance * landed
                if st['storm_acc'] >= 1.0:
                    st['storm_acc'] -= 1.0
                    sim.cooldowns[ss_name] = sim.t
                    storm_reset(sim)
        haste = RIDE_HASTE if sim.aura('Ride the Lightning') else 0.0
        sim.at(p.weapon[2] / (1.0 + p.haste) / (1.0 + haste), swing)

    # ---- Stormstrike, Thunderbomb -------------------------------------------------------------------------------
    def stormstruck(sim, primary_hit):
        st['ss_at'] = sim.t
        st['molten'] = sim.t
        tempo_step(1)
        if pick(2, 'Stormfront'):
            raise_stormfront(sim)
        if pick(0, 'Static Strikes'):
            count = min(STATIC_STRIKES, st['charges'] - 1 if st['charges'] > 1 else 0)
            for _ in range(count):
                discharge(sim)
            st['charges'] -= count
        if pick(0, 'Echoing Strike') and st['last_ss'] > 0:
            echo = st['last_ss'] * ECHOING_SHARE
            for i in range(1, ECHOING_STRIKES + 1):
                sim.at(i * ECHOING_EVERY, lambda s: strike('Echoing Strike', echo, 'nature', crit=False,
                                                                  mods=False))

    def stormstrike(sim):
        st['ss_debuff'] = sim.t
        melee_ability(sim)
        amount = (sim.weapon() + D.effect(32175, 0)) * tempo()
        if pick(0, 'Eye of the Tempest') and n == 1:
            amount *= EYE_OF_THE_TEMPEST
        hit = sim.hit('Stormstrike', amount, 'physical', 'melee')
        st['last_ss'] = hit
        if rune:
            stormstruck(sim, hit)

    def thunderbomb(sim):
        melee_ability(sim)                                     # the throw (93091, a melee ability)
        blast = sim.normalized() * THUNDERBOMB_WEAPON           # CalculateDamage(BASE_ATTACK, normalized)

        def burst(sim):
            strike('Thunderbomb', blast, 'nature', targets=min(n, THUNDERBOMB_TARGETS))
            st['ss_debuff'] = sim.t
            st['last_ss'] = blast
            stormstruck(sim, blast)
        sim.at(THUNDERBOMB_FUSE, burst)

    # ---- Magma Breaker ------------------------------------------------------------------------------------------
    def magma(sim):
        melee_ability(sim)
        more = MOLTEN_CHARGE if sim.t - st['molten'] < MOLTEN_CHARGE_S else 1.0
        st['molten'] = -99.0
        hit = sim.normalized() * MAGMA_WEAPON * more
        strike('Magma Breaker', hit, 'fire', targets=min(n, MAGMA_TARGETS))
        if sim.t < st['fs_until'] and n > 1:                    # the target's Flame Shock spread to all struck
            st['fs_spread_until'] = max(st['fs_spread_until'], st['fs_until'])
        tempo_step(2)
        if pick(2, 'Stormfront'):
            raise_stormfront(sim)
        if sim.t - st['ss_at'] < STORMSTRUCK:                   # Eruption
            strike('Eruption', ap * ERUPTION_AP, 'nature', targets=min(n, 10), crit=False)

    # ---- Lava Lash ----------------------------------------------------------------------------------------------
    def lava_lash(sim):
        melee_ability(sim)
        more = 1.0
        if rune:                                                # LavaLashMultiplier: Molten Charge, Hot Hand
            more = MOLTEN_CHARGE if sim.t - st['molten'] < MOLTEN_CHARGE_S else 1.0
            st['molten'] = -99.0
            if st['hot']:
                st['hot'] = False
                more *= HOT_HAND
        sim.hit('Lava Lash', sim.weapon() * D.effect(LAVA_LASH, 0) / 100.0 * more * tempo(), 'fire', 'melee')
        if not rune:
            return
        # LavaLashed: Tempo, the Stormfront, Eruption; at its target Molten Spread, White-Hot, Cinder Echo.
        tempo_step(2)
        if pick(2, 'Stormfront'):
            raise_stormfront(sim)
        if sim.t - st['ss_at'] < STORMSTRUCK:
            strike('Eruption', ap * ERUPTION_AP, 'nature', targets=min(n, 10), crit=False)
        if pick(1, 'Molten Spread') and sim.t < st['fs_until'] and n > 1:
            st['fs_spread_until'] = max(st['fs_spread_until'], st['fs_until'])
        erupted = min(n, 10) - 1 if sim.t - st['ss_at'] < STORMSTRUCK else 0
        if pick(1, 'White-Hot'):
            strike('White-Hot', ap * WHITE_HOT_AP, 'fire', kind='dot', crit=False)
            if erupted:
                strike('White-Hot', ap * WHITE_HOT_AP * WHITE_HOT_SPREAD, 'fire', kind='dot', crit=False,
                       targets=erupted)
        if pick(1, 'Cinder Echo') and st['last_ss'] > 0:
            strike('Cinder Echo', st['last_ss'] * CINDER_SHARE, 'fire', crit=False, mods=False)
            if erupted:
                strike('Cinder Echo', st['last_ss'] * CINDER_SHARE * CINDER_SPREAD, 'fire', crit=False, mods=False,
                       targets=erupted)

    # ---- Stormfront ---------------------------------------------------------------------------------------------
    def raise_stormfront(sim):
        fresh = sim.t >= st['stormfront_until']
        st['stormfront_until'] = sim.t + STORMFRONT_S
        if fresh:
            st['pulse_from'] = sim.t
            sim.at(STORM_PULSE_EVERY, pulse)

    def pulse(sim):
        if sim.t > st['stormfront_until'] + 1e-9:
            return
        strike('Stormfront', ap * STORM_PULSE_AP, 'nature', targets=min(n, STORM_TARGETS), crit=False)
        sim.at(STORM_PULSE_EVERY, pulse)

    # ---- shocks, Lightning Bolt ---------------------------------------------------------------------------------
    fs_ticks = int(D.duration(FLAME_SHOCK) * 1000 // D.amplitude(FLAME_SHOCK, 1))
    fs_tick = D.effect(FLAME_SHOCK, 1) + D.coefficient(FLAME_SHOCK, 'dot') * sp

    def flame_shock(sim):
        sim.hit('Flame Shock', (D.effect(FLAME_SHOCK, 0) + D.coefficient(FLAME_SHOCK) * sp) * tempo(), 'fire', 'spell')
        st['fs_until'] = sim.t + D.duration(FLAME_SHOCK)
        until = st['fs_until']
        period = D.amplitude(FLAME_SHOCK, 1) / 1000.0
        for i in range(1, fs_ticks + 1):
            sim.at(period * i, lambda s: fs_tick_land(s, until))

    def fs_tick_land(sim, until):
        if abs(until - st['fs_until']) > 1e-6:
            return                                              # refreshed: the new one ticks
        others = n - 1 if sim.t <= st['fs_spread_until'] + 1e-6 else 0
        sim.hit('Flame Shock', fs_tick * tempo(), 'fire', 'dot', targets=1 + others)
        if rune and not sim.ready(lash_name) and sim.t - st['lava_reset_at'] >= LAVA_RESET_EVERY - 1e-9:
            # LavaReset: Lava Lash or Magma Breaker. Each tick of a spread Flame Shock rolls too, all at once: one
            # reset at most (1.5 sec apart). Hot Hand: 50%, the reset one 25% more.
            chance = HOT_HAND_CHANCE if pick(1, 'Hot Hand') else LAVA_RESET_CHANCE
            st['lava_acc'] += 1.0 - (1.0 - chance) ** (1 + others)
            if st['lava_acc'] >= 1.0:
                st['lava_acc'] -= 1.0
                st['lava_reset_at'] = sim.t
                sim.cooldowns[lash_name] = sim.t
                st['hot'] = pick(1, 'Hot Hand')
                storm_reset(sim)

    def earth_shock(sim):
        debuff = 1.0 + STORMSTRIKE_DEBUFF if sim.t - st['ss_debuff'] < D.duration(STORMSTRIKE) else 1.0
        sim.hit('Earth Shock', (D.effect(EARTH_SHOCK, 1) + D.coefficient(EARTH_SHOCK) * sp) * debuff * tempo(),
                'nature', 'spell')

    def bolt(sim):
        st['maelstrom'] = 0
        sim.hit('Lightning Bolt', (D.effect(LIGHTNING_BOLT, 0) + D.coefficient(LIGHTNING_BOLT) * sp) * tempo(),
                'nature', 'spell')

    def shield(sim):
        st['charges'] = D.row(LIGHTNING_SHIELD)[36]

    sim.at(0.0, swing)
    ss_cd = D.cooldown(THUNDERBOMB if ss_name == 'Thunderbomb' else STORMSTRIKE)
    shock_cd = D.cooldown(EARTH_SHOCK)

    def rotation(sim):
        full = D.row(LIGHTNING_SHIELD)[36]
        if not st['charges'] or (pick(0, 'Static Strikes') and st['charges'] < full
                                 and sim.cooldown_left(ss_name) < 1.5):
            return lambda: sim.use('Lightning Shield', shield)
        if sim.ready(ss_name):
            return lambda: sim.use(ss_name, thunderbomb if ss_name == 'Thunderbomb' else stormstrike, cooldown=ss_cd)
        if pick(1, 'Magma Breaker') and sim.ready('Magma Breaker'):
            return lambda: sim.use('Magma Breaker', magma, cooldown=D.cooldown(MAGMA_BREAKER))
        if lash_name == 'Lava Lash' and sim.ready('Lava Lash'):
            return lambda: sim.use('Lava Lash', lava_lash, cooldown=D.cooldown(LAVA_LASH))
        if st['maelstrom'] >= 5:
            return lambda: sim.use('Lightning Bolt', bolt)
        if sim.ready('Shock'):
            if st['fs_until'] - sim.t < 1.5:
                return lambda: sim.use('Flame Shock', flame_shock, cooldown=0) or sim.start_cooldown('Shock', shock_cd)
            return lambda: sim.use('Earth Shock', earth_shock) or sim.start_cooldown('Shock', shock_cd)
        return None

    sim.run(rotation)
