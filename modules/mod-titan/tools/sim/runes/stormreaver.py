"""Rune of the Stormreaver (43), damage, reworked on 2026-12-25 (shaman-runes, drafts/stormreaver.md): pure lightning,
the storm in the weapon; three choices a slot (1 the pack, 2 one enemy, 3 how it plays). src/runes.cpp Stormbringer,
StormReset, StormDischarge, Discharge, StormArc, RollingThunder, QuickenBolt, CracklingReady, Stormstruck,
StaticStrikes, ThunderheadBlast, ThrowThunderbomb and their scripts (the numbers here are the server's, by the same
names, but for ARC_SHARE: DISCHARGE_ARC_SHARE there, and QUICKENED_MORE: QUICKENED_BOLT_MORE).

The melee sheet (a two-hander) plays an Enhancement kit: Stormstrike (or Thunderbomb) on cooldown, Lava Lash on
cooldown (a plain kit button now: the rune no longer reads it), Flame Shock kept up and Earth Shock otherwise (the
shocks share 6 sec), auto attacks; an instant Lightning Bolt whenever Quickened Bolt makes one (the kit's spell: its
hard cast is never worth it on this sheet). Lava Lash (60103) takes any weapon (hero_resources.cpp): with no off-hand
weapon it strikes with the main hand, 100% of weapon damage as Fire.

The rune:
- Stormbringer: each swing that lands has STORMBRINGER_CHANCE to reset Stormstrike (the next one free).
- Storm Charged: Stormstrike charges the Hero for STORM_CHARGED_S; meanwhile every melee hit (swings, Stormstrike,
  Lava Lash, Thunderbomb's throw) looses a Discharge at its target, at most once every DISCHARGE_EVERY: DISCHARGE_AP of
  attack power plus DISCHARGE_SP of Nature spell power, as Nature.
- Arcing: each Discharge arcs to ARC_TARGETS other enemies within 8 yards for ARC_SHARE of it.

Approximations:
- Procs are expected values on accumulators: a reset when the chance the swings built up while Stormstrike cooled
  reaches one.
- The pack stands clumped before the Hero: Thunderbomb's 8 yards, the arcs' 8, Thunderhead's 8 reach all 5. The
  Hero hits one enemy all fight (Rolling Thunder's chain never breaks).
- Stormstrike's 20% Nature debuff (4 charges): on Earth Shock only (the rune's Discharges would take and spend it
  too: not modelled), the same in the baseline.
- Windfury / Flametongue weapons are not modelled (Windfury's extra swings would discharge and reset more); the
  players' 1.3x (rune_power.cpp) is in the engine.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 43, 'Stormreaver', 'damage', 'dixecups'
SLOTS = [
    ['Chain Discharge', 'Thunderbomb', 'Thunderhead'],
    ['Static Strikes', 'Rolling Thunder', 'Crackling Blade'],
    ['Overcharge', 'Long Charge', 'Quickened Bolt'],
]

# The core (runes.cpp STORMBRINGER_CHANCE, STORM_CHARGED_MS, DISCHARGE_EVERY_MS, DISCHARGE_AP, DISCHARGE_SP,
# ARC_TARGETS, DISCHARGE_ARC_SHARE: ARC_SHARE here).
STORMBRINGER_CHANCE = 0.20
STORM_CHARGED_S, DISCHARGE_EVERY = 10.0, 1.0
DISCHARGE_AP, DISCHARGE_SP = 0.3, 0.3
ARC_TARGETS, ARC_SHARE = 2, 0.5
# Slot 1, the pack: Chain Discharge (the arcs reach every enemy within 8 yards); Thunderbomb (Stormstrike's place:
# THUNDERBOMB_WEAPON of weapon damage to all within 8 yards after THUNDERBOMB_FUSE); Thunderhead (a Stormbringer reset
# a stack; at THUNDERHEAD_STACKS the next Stormstrike blasts all within 8 yards for THUNDERHEAD_AP of attack power).
THUNDERBOMB_WEAPON, THUNDERBOMB_FUSE = 1.5, 1.0        # 100% before the plan's re-solve: 5% under the slot
THUNDERHEAD_AP, THUNDERHEAD_STACKS, THUNDERHEAD_S = 2.0, 3, 30.0
# Slot 2, one enemy: Static Strikes (Stormstrike STATIC_STRIKES Discharges at once, outside the limit); Rolling
# Thunder (each Discharge at the same enemy as the last ROLLING_STEP more, up to ROLLING_MOST steps); Crackling Blade
# (Stormstrike also strikes its target for CRACKLING_AP of attack power as Nature, a free one CRACKLING_FREE_AP).
STATIC_STRIKES = 2
ROLLING_STEP, ROLLING_MOST = 0.1, 8
CRACKLING_AP, CRACKLING_FREE_AP = 0.5, 1.0
# Slot 3, how it plays: Overcharge (Stormbringer OVERCHARGE_CHANCE); Long Charge (charged LONG_CHARGE_S, a Discharge
# at most every LONG_EVERY, LONG_MORE as strong; the draft's double was 12% over the slot); Quickened Bolt (every
# QUICKENED_EVERY Discharges the next Lightning Bolt instant, QUICKENED_MORE, and a Discharge at its target outside
# the limit, not counted toward the next).
OVERCHARGE_CHANCE = 0.50
LONG_CHARGE_S, LONG_EVERY, LONG_MORE = 20.0, 2.0, 1.8   # 1.6 before the plan's re-solve: 3% under
QUICKENED_EVERY, QUICKENED_MORE = 4, 1.5
STORMSTRIKE_DEBUFF = 0.2                                        # 17364 effect 0

STORMSTRIKE = D.rank_at(17364)
FLAME_SHOCK, EARTH_SHOCK = D.rank_at(8050), D.rank_at(8042)
LAVA_LASH, LIGHTNING_BOLT = D.rank_at(60103), D.rank_at(403)
THUNDERBOMB = 93091


def simulate(sim, picks):
    rune = picks is not None
    chosen = {SLOTS[slot][choice] for slot, choice in enumerate(picks)} if rune else set()
    pick = (lambda name: name in chosen)
    p, n = sim.p, sim.target.count
    sp, ap = p.spell_power, p.attack_power
    st = sim.state
    st.update(charged_until=-1.0, last_discharge=-99.0, storm_acc=0.0, ss_debuff=-99.0, fs_until=-1.0,
              thunderhead=0, thunderhead_until=-1.0, free=False, rolling=0, discharges=0, quickened=False)
    ss_name = 'Thunderbomb' if pick('Thunderbomb') else 'Stormstrike'
    charged_s = LONG_CHARGE_S if pick('Long Charge') else STORM_CHARGED_S
    every = LONG_EVERY if pick('Long Charge') else DISCHARGE_EVERY
    if not rune:
        sim.damage['Lightning Bolt'] += 0.0     # the kit's (it knows Lightning Bolt): Quickened Bolt's bolts are kit

    def strike(source, amount, targets=1, crit=True):
        """A rune strike (always hits)."""
        return sim.hit(source, amount, 'nature', 'spell', targets=targets, landed=1.0, rune=True, can_crit=crit)

    # ---- Discharge ----------------------------------------------------------------------------------------------
    def discharge(sim, quick=False):
        """Discharge: its arcs (Chain Discharge: every other); Rolling Thunder; Long Charge; Quickened Bolt."""
        amount = (sp * DISCHARGE_SP + ap * DISCHARGE_AP) * (LONG_MORE if pick('Long Charge') else 1.0)
        if pick('Rolling Thunder'):
            amount *= 1.0 + ROLLING_STEP * st['rolling']
            st['rolling'] = min(ROLLING_MOST, st['rolling'] + 1)
        strike('Discharge', amount, crit=False)                              # 91407: no crit
        others = n - 1 if pick('Chain Discharge') else min(n - 1, ARC_TARGETS)
        if others > 0:
            strike('Discharge', amount * ARC_SHARE, targets=others, crit=False)
        if pick('Quickened Bolt') and not quick:
            st['discharges'] += 1
            if st['discharges'] % QUICKENED_EVERY == 0:
                st['quickened'] = True

    def melee_hit(sim):
        """StormDischarge: a melee hit while charged, at most once a second (Long Charge: 2)."""
        if rune and sim.t < st['charged_until'] and sim.t - st['last_discharge'] >= every - 1e-9:
            st['last_discharge'] = sim.t
            discharge(sim)

    # ---- resets (Stormbringer, StormReset) ----------------------------------------------------------------------
    def storm_reset(sim):
        st['free'] = True
        if pick('Thunderhead'):
            if sim.t > st['thunderhead_until']:
                st['thunderhead'] = 0
            st['thunderhead'] = min(THUNDERHEAD_STACKS, st['thunderhead'] + 1)
            st['thunderhead_until'] = sim.t + THUNDERHEAD_S

    def thunderhead_blast(sim):
        if st['thunderhead'] >= THUNDERHEAD_STACKS and sim.t <= st['thunderhead_until']:
            st['thunderhead'] = 0
            strike('Thunderhead', ap * THUNDERHEAD_AP, targets=n, crit=False)

    # ---- autos --------------------------------------------------------------------------------------------------
    def swing(sim):
        landed = sim.melee_land(False)
        sim.hit('Auto attack', sim.weapon(), 'physical', 'auto')
        if rune:
            melee_hit(sim)
            chance = OVERCHARGE_CHANCE if pick('Overcharge') else STORMBRINGER_CHANCE
            if not sim.ready(ss_name):
                st['storm_acc'] += chance * landed
                if st['storm_acc'] >= 1.0:
                    st['storm_acc'] -= 1.0
                    sim.cooldowns[ss_name] = sim.t
                    storm_reset(sim)
        sim.at(p.weapon[2] / (1.0 + p.haste), swing)

    # ---- Stormstrike, Thunderbomb -------------------------------------------------------------------------------
    def crackling(sim):
        """Crackling Blade: Stormstrike's lightning at its target, a free one's (Stormbringer's) twice as strong."""
        if pick('Crackling Blade'):
            strike('Crackling Blade', ap * (CRACKLING_FREE_AP if st['free'] else CRACKLING_AP))
        st['free'] = False

    def stormstruck(sim):
        st['charged_until'] = sim.t + charged_s
        thunderhead_blast(sim)
        if pick('Static Strikes'):
            for _ in range(STATIC_STRIKES):
                discharge(sim)

    def stormstrike(sim):
        st['ss_debuff'] = sim.t
        if rune:
            crackling(sim)
            stormstruck(sim)
        melee_hit(sim)
        sim.hit('Stormstrike', sim.weapon() + D.effect(32175, 0), 'physical', 'melee')

    def thunderbomb(sim):
        melee_hit(sim)                                         # the throw (93091, a melee ability)
        blast = sim.normalized() * THUNDERBOMB_WEAPON           # CalculateDamage(BASE_ATTACK, normalized)

        def burst(sim):
            strike('Thunderbomb', blast, targets=n)
            crackling(sim)
            st['ss_debuff'] = sim.t
            stormstruck(sim)
        sim.at(THUNDERBOMB_FUSE, burst)

    # ---- Lava Lash (the kit's) ----------------------------------------------------------------------------------
    def lava_lash(sim):
        melee_hit(sim)
        sim.hit('Lava Lash', sim.weapon() * D.effect(LAVA_LASH, 0) / 100.0, 'fire', 'melee')

    # ---- shocks, Lightning Bolt ---------------------------------------------------------------------------------
    fs_ticks = int(D.duration(FLAME_SHOCK) * 1000 // D.amplitude(FLAME_SHOCK, 1))
    fs_tick = D.effect(FLAME_SHOCK, 1) + D.coefficient(FLAME_SHOCK, 'dot') * sp

    def flame_shock(sim):
        sim.hit('Flame Shock', D.effect(FLAME_SHOCK, 0) + D.coefficient(FLAME_SHOCK) * sp, 'fire', 'spell')
        st['fs_until'] = sim.t + D.duration(FLAME_SHOCK)
        until = st['fs_until']
        period = D.amplitude(FLAME_SHOCK, 1) / 1000.0
        for i in range(1, fs_ticks + 1):
            sim.at(period * i, lambda s: fs_tick_land(s, until))

    def fs_tick_land(sim, until):
        if abs(until - st['fs_until']) > 1e-6:
            return                                              # refreshed: the new one ticks
        sim.hit('Flame Shock', fs_tick, 'fire', 'dot')

    def earth_shock(sim):
        debuff = 1.0 + STORMSTRIKE_DEBUFF if sim.t - st['ss_debuff'] < D.duration(STORMSTRIKE) else 1.0
        sim.hit('Earth Shock', (D.effect(EARTH_SHOCK, 1) + D.coefficient(EARTH_SHOCK) * sp) * debuff, 'nature',
                'spell')

    def quickened_bolt(sim):
        sim.hit('Lightning Bolt', (D.effect(LIGHTNING_BOLT, 0) + D.coefficient(LIGHTNING_BOLT) * sp) * QUICKENED_MORE,
                'nature', 'spell')
        discharge(sim, quick=True)

    sim.at(0.0, swing)
    ss_cd = D.cooldown(THUNDERBOMB if ss_name == 'Thunderbomb' else STORMSTRIKE)
    shock_cd = D.cooldown(EARTH_SHOCK)

    def rotation(sim):
        if sim.ready(ss_name):
            return lambda: sim.use(ss_name, thunderbomb if ss_name == 'Thunderbomb' else stormstrike, cooldown=ss_cd)
        if sim.ready('Lava Lash'):
            return lambda: sim.use('Lava Lash', lava_lash, cooldown=D.cooldown(LAVA_LASH))
        if st['quickened']:
            st['quickened'] = False
            return lambda: sim.use('Lightning Bolt', quickened_bolt)
        if sim.ready('Shock'):
            if st['fs_until'] - sim.t < 1.5:
                return lambda: sim.use('Flame Shock', flame_shock, cooldown=0) or sim.start_cooldown('Shock', shock_cd)
            return lambda: sim.use('Earth Shock', earth_shock) or sim.start_cooldown('Shock', shock_cd)
        return None

    sim.run(rotation)
