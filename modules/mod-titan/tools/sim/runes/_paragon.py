"""The Rune of the Sanctified Paragon (22), laid out in three choices a slot (2026-12-24) as a tank and healer rune
(Syrei, 2026-12-23): the shared model of its two lines, sanctified_paragon.py (healer: hps + aps) and
sanctified_paragon_tank.py (tank: the share of maximum health a second kept off the Hero). Code: src/runes.cpp
ParagonTick, ParagonSupport, ParagonAwaken, SanctifiedGround, ParagonPlace (the constants after the ParagonModifier
enum and in the Sanctified Paragon's tuning block).

The aura (both lines): Consecration cast once turns it on for the fight; every second it deals a whole Consecration
tick plus 15% of max(Holy spell power, attack power / 2) to every enemy in it, 5% more for each other enemy (8% with
Boundless Sanctity; up to 4), 10% more on one in it 3 ticks in a row; turning it on bursts for 2 ticks (once). Its
damage always lands (reported as dps, never scored). Its heal and shield: the support pulse, 40% of the tick to one
enemy plus 8% x 40% of healing power (ParagonSupport), rune healing and shields x3.

Options:
- Bulwark of the Paragon: 2% less Physical damage taken an enemy in the aura (5 at most), Boundless Sanctity's density
  and Seat and Rekindled Presence on it, 10% at most (BULWARK_MOST); PHYSICAL_SHARE of the incoming is Physical.
- Merciful Ground: every second the Hero and each injured party member in it healed for a support pulse.
- Paragon's Mercy: that heal 75%, and the aura placed on the tank (Consecration with them selected) for 20 sec of
  every 60.
- Boundless Sanctity: 12 yards (BOUNDLESS_REACH more injured allies where it stands away from the pack), 8% an other
  enemy. Shelter of the Paragon: every 5 sec a shield of SHELTER_TICKS pulses on the most injured in it. Seat of the
  Paragon: still 3 sec (the Hero stands still all fight): 20% more of all it does.
- Measured Devotion: half the upkeep; Tithe of the Throng: half while it hits 3 or more. Rekindled Presence: turned
  on again every REKINDLE_EVERY sec (off free, on a global cooldown, its mana given back): 60% more for 6 sec, its
  burst each time (10 sec apart at most).

Mana: the upkeep (1% of base mana a second, BASE_MANA a level 60 Paladin's) and each Consecration cast are paid from
the Hero's mana; what an option saves (or costs) against the 1% upkeep is spent on Holy Light (the healer: its
healing per mana) or on Flash of Light on themselves (the tank: MANA_TANK_VALUE of it), scored with the rest.

Approximations: the group of 5 (the tank, two melee at the pack, a ranged ally and the healer back from it); the
healer's aura where they stand holds RANGED_INJURED injured allies (the healer included) and no enemy, the tank's
(Paragon's Mercy's placed aura) MELEE_INJURED and the whole pack; the tank's own aura holds the pack and the Hero,
who is always the most injured (Shelter's shield theirs). Overhealing not taken out (raw).

Tuned (2026-12-24) on the healer line, Merciful Ground and Paragon's Mercy builds: Shelter 2.5 pulses (was 5), Seat
20% (was 10%), Rekindled Presence 60% and free to turn on (was 20%). The tank line is not balanced within a slot:
Bulwark of the Paragon's 2% an enemy (10% at most: 0.3% of maximum health a second on one enemy, 1.9% on five) is
small beside a support pulse on the Hero (Merciful Ground's heal, Shelter's shield: several % a second), and Seat and
Boundless Sanctity add to Bulwark only below its cap; left for a decision on Bulwark's size.
"""

import data as D
import engine

SLOTS = [
    ['Bulwark of the Paragon', 'Merciful Ground', "Paragon's Mercy"],
    ['Boundless Sanctity', 'Shelter of the Paragon', 'Seat of the Paragon'],
    ['Measured Devotion', 'Rekindled Presence', 'Tithe of the Throng'],
]

# ---- runes.cpp's numbers -------------------------------------------------------------------------------------------
PARAGON_SHARE, PARAGON_POWER = 1.0, 0.15
PARAGON_HEALTH = 0.04                   # the tank's own power: 4% of maximum health a tick (2026-12-30)
# a hit as it lands at most this share of max health, after rune power and the plan (HealthCapped, 2026-12-30 hotfix) (the tank)
PARAGON_TANK_HIT = 0.05
DENSITY, BOUNDLESS_DENSITY, DENSITY_MOST = 0.05, 0.08, 4
BURST, DWELL_TICKS, DWELL = 2.0, 3, 1.1
SUPPORT_SHARE, SUPPORT_COEFFICIENT = 0.4, 0.08
MERCIFUL_SHARE, MERCY_SHARE = 1.0, 0.75
MERCY_PLACED, MERCY_EVERY = 20.0, 60.0
SHELTER_EVERY, SHELTER_TICKS = 5, 2.5
SEAT_S, SEAT_OUTPUT = 3.0, 1.2
BULWARK_PCT, BULWARK_ENEMIES, BULWARK_MOST = 0.02, 5, 0.10
REKINDLED_S, REKINDLED_OUTPUT, REKINDLE_EVERY = 6, 1.6, 10.0
UPKEEP_PCT, DEVOTION_UPKEEP, TITHE_UPKEEP, TITHE_ENEMIES = 0.01, 0.5, 0.5, 3

# ---- the model's ------------------------------------------------------------------------------------------------
BASE_MANA = 1512                            # a level 60 Paladin's base mana (profiles.mana's)
PHYSICAL_SHARE = 0.9                        # of a tank's incoming
RANGED_INJURED, MELEE_INJURED = 1.65, 3.0   # injured allies in the healer's aura, in the tank's
BOUNDLESS_REACH = 0.35                      # more injured allies in the healer's aura at 12 yards
MANA_TANK_VALUE = 0.5                       # of the tank's mana saved, spent on Flash of Light on themselves
BEACON_OTHERS = 0.6

CONSECRATION = D.rank_at(26573)
HOLY_LIGHT, FLASH_OF_LIGHT, HOLY_SHOCK_HEAL = D.rank_at(635), D.rank_at(19750), D.rank_at(25914)
HOLY_SHOCK = D.rank_at(20473)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def mana_cost(spell_id):
    row = D.row(spell_id)
    return row[D.F['ManaCost']] or row[D.F['ManaCostPercentage']] / 100.0 * BASE_MANA


def simulate(sim, picks, line):
    """line: 'heal' (the healer's group) or 'tank' (the Hero tanking the pack)."""
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    st = sim.state
    st.update(ticks=0, placed_until=-1.0, placed_at=-99.0, rekindled_until=-1.0, on=False, mana=0.0, burst_at=-99.0,
              rekindled_at=-99.0)
    heal_line = line == 'heal'
    cons_tick = D.effect(CONSECRATION, 0) + D.coefficient(CONSECRATION, 'dot') * p.spell_power \
        + D.coefficient(CONSECRATION, 'ap_dot') * p.attack_power
    # The aura's own power: the healer's the higher of spell power and half attack power; the tank's (2026-12-30) a
    # share of maximum health, its Defense rating's bonus on it (runes.cpp ParagonTick).
    power = (p.max_health * PARAGON_HEALTH * (1.0 + engine.defense_bonus(p)) if line == 'tank'
             else max(p.spell_power, p.attack_power / 2.0) * PARAGON_POWER)
    output = (cons_tick + power) * PARAGON_SHARE
    hl_heal = D.effect(HOLY_LIGHT, 0) + coef(HOLY_LIGHT) * p.healing_power
    fol_heal = D.effect(FLASH_OF_LIGHT, 0) + coef(FLASH_OF_LIGHT) * p.healing_power
    per_mana = (hl_heal * p.healing_done * (1.0 + BEACON_OTHERS) / mana_cost(HOLY_LIGHT) if heal_line
                else fol_heal * MANA_TANK_VALUE / mana_cost(FLASH_OF_LIGHT))
    boundless = pick(1, 'Boundless Sanctity')

    def where(sim):
        """(enemies, injured allies) in the aura now."""
        if not heal_line:
            return n, 1.0
        if sim.t < st['placed_until']:
            return n, MELEE_INJURED
        return 0, RANGED_INJURED + (BOUNDLESS_REACH if boundless else 0.0)

    def more(sim):
        m = SEAT_OUTPUT if pick(1, 'Seat of the Paragon') and sim.t >= SEAT_S + 1.0 - 1e-6 else 1.0
        return m * (REKINDLED_OUTPUT if sim.t < st['rekindled_until'] else 1.0)

    def spend(sim, mana):
        """Mana against the plain 1% upkeep: what an option saves or costs, as healing (scored; no crit)."""
        st['mana'] += mana
        sim.healing['Mana (Holy Light)' if heal_line else 'Mana (Flash of Light)'] -= mana * per_mana  # a cost too

    def aura_tick(sim):
        st['ticks'] += 1
        enemies, injured = where(sim)
        upkeep = UPKEEP_PCT * BASE_MANA
        if pick(2, 'Measured Devotion'):
            spend(sim, upkeep * (DEVOTION_UPKEEP - 1.0))
        if pick(2, 'Tithe of the Throng') and st.get('struck', 0) >= TITHE_ENEMIES:
            spend(sim, upkeep * (TITHE_UPKEEP - 1.0))
        st['struck'] = enemies
        m = more(sim)
        density = 1.0 + (BOUNDLESS_DENSITY if boundless else DENSITY) * min(DENSITY_MOST, max(0, enemies - 1))
        each = output * m * density
        if enemies:
            sim.hit('Sanctified Paragon', each * (DWELL if st['ticks'] > DWELL_TICKS else 1.0), 'holy', 'spell',
                    targets=enemies, rune=True,
                    cap=p.max_health * PARAGON_TANK_HIT * (1.0 + engine.defense_bonus(p)) if line == 'tank' else None)
        support = each / PARAGON_SHARE * SUPPORT_SHARE + p.healing_power * SUPPORT_COEFFICIENT * SUPPORT_SHARE
        if pick(0, 'Bulwark of the Paragon') and not heal_line:
            count = min(BULWARK_ENEMIES, enemies)
            pct = min(BULWARK_MOST, BULWARK_PCT * count * m * (density if boundless else 1.0))
            sim.reduce('Bulwark of the Paragon', pct * PHYSICAL_SHARE, 1.0)
        if pick(0, 'Merciful Ground') or pick(0, "Paragon's Mercy"):
            share = MERCY_SHARE if pick(0, "Paragon's Mercy") else MERCIFUL_SHARE
            sim.heal('Merciful Ground', support * share * injured, rune=True, modifiers=False)
        if pick(1, 'Shelter of the Paragon') and st['ticks'] % SHELTER_EVERY == 1:
            sim.shield('Shelter of the Paragon', support * SHELTER_TICKS, rune=True)

    def awaken(sim):
        st['on'] = True
        rekindled = pick(2, 'Rekindled Presence')
        if rekindled:                                       # turning it on costs no mana (given back)
            st['rekindled_at'] = sim.t
            st['rekindled_until'] = sim.t + REKINDLED_S
        enemies, _ = where(sim)
        if enemies and sim.t - st['burst_at'] >= REKINDLE_EVERY - 1e-6:
            st['burst_at'] = sim.t
            burst = output * BURST * more(sim)
            sim.hit('Sanctified Burst', burst, 'holy', 'spell', targets=enemies, rune=True)
        if not st['ticks']:
            sim.every(1.0, aura_tick)

    def place(sim):
        """Paragon's Mercy: Consecration with the tank selected: the aura on them for 20 sec (turned on if off)."""
        st['placed_at'] = sim.t
        st['placed_until'] = sim.t + MERCY_PLACED
        if not st['on']:
            awaken(sim)

    # ---- the healer's kit: Beacon of Light on the tank, Holy Shock on cooldown, Holy Light ------------------------
    def holy_light(sim):
        landed = sim.heal('Holy Light', hl_heal)
        sim.heal('Beacon of Light', landed * BEACON_OTHERS, modifiers=False, can_crit=False)

    def holy_shock(sim):
        landed = sim.heal('Holy Shock', D.effect(HOLY_SHOCK_HEAL, 0) + coef(HOLY_SHOCK_HEAL) * p.healing_power)
        sim.heal('Beacon of Light', landed * BEACON_OTHERS, modifiers=False, can_crit=False)

    def consecration(sim):
        for i in range(1, int(D.duration(CONSECRATION)) + 1):
            sim.at(float(i), lambda s: s.hit('Consecration', cons_tick, 'holy', 'dot', targets=n))

    if not heal_line:
        sim.start_autos()

    def rotation(sim):
        if rune and not st['on']:
            if pick(0, "Paragon's Mercy") and heal_line:
                return lambda: sim.use('Consecration', place)
            return lambda: sim.use('Consecration', awaken)
        if rune and heal_line and pick(0, "Paragon's Mercy") and sim.t - st['placed_at'] >= MERCY_EVERY - 1e-6:
            return lambda: sim.use('Consecration', place)
        if rune and pick(2, 'Rekindled Presence') and sim.t - st['rekindled_at'] >= REKINDLE_EVERY - 1e-6 \
                and sim.ready('Consecration'):
            return lambda: sim.use('Consecration', awaken, cooldown=D.cooldown(CONSECRATION))
        if not heal_line:
            if not rune and sim.ready('Consecration'):
                return lambda: sim.use('Consecration', consecration, cooldown=D.cooldown(CONSECRATION))
            return None
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        return lambda: sim.use('Holy Light', holy_light, cast=D.cast_time(HOLY_LIGHT))

    sim.run(rotation)
