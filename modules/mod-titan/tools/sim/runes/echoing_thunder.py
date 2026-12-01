"""Rune of Echoing Thunder (24), tank, REDESIGN PROTOTYPE (rune-rework/24_EchoingThunder.md): avoidance charges
Thunder; Revenge (the dodge, parry and block reaction) releases it as Thunder Ward with a Thunder Strike on its
target, Thunder Clap releases it the same way with the strike on every enemy it hits (up to 5). Shield Slam is the
Warrior's own, outside the rune (src/runes.cpp ChargeThunder, ThunderAvoided, ReleaseThunder, ThunderStrike).

The Hero tanks as a Warrior with a shield (both runs): Thunder Clap on cooldown, Shield Slam on cooldown, Revenge on
cooldown (always usable: a pull is dodged, parried or blocked every few seconds), Devastate between. The baseline:
the same rotation, no Thunder.

Avoidance (the assumption the design needs; Dixecups' sheet has a two-hander and no shield): a sensible level 60
shield tank's 10% dodge, 10% parry and 25% block with 300 block value, one hit table. Every enemy swings every
2.0 sec; the incoming (TANK_INCOMING_PCT, 80% physical) is what lands after it, so the full blow is worked back from
it: (1 - dodge - parry) * blow - block * block value = what one swing lands (a boss's about 2,100, a pack enemy's
about 650 at 5). The sheet's own avoidance is in both runs and not scored; Stormstep's extra dodge and parry is
scored as the damage it avoids. Charges are expected values a swing (no dice).

Approximations: Shield Slam's hit without block value (as before); the Thunderfield always under the Hero (Thunder
Clap every 6 sec, 16 sec field); every enemy within Thunder Clap's reach (5 at most); Rage never short; Lightning Shield
loses an orb a landed hit at most every 3 sec; Earth Shield (recast as its charges run out) heals the Hero for its
rank's base and 53.71% of spell power every 4 sec while hit; the options' abilities (Lightning Shield, Consecration,
Flame Shock, Icy Touch, Earth Shield) cost their global cooldowns, their own effects left out of both runs.
"""

import data as D
import engine

# ---- the tank model (shared text across the tank modules) ------------------------------------------------------
INCOMING = engine.TANK_INCOMING_PCT / 100.0
PHYSICAL_SHARE = 0.8
TICK = 0.1
RUNE_SHIELD, RUNE_HEALING = engine.RUNE_SHIELD, engine.RUNE_HEALING
# The Tank Foundation: no NPC crits (5% at a same-level Hero with no defense over the cap; melee x2, spells x1.5).
FOUNDATION = PHYSICAL_SHARE * 0.05 / 1.05 + (1 - PHYSICAL_SHARE) * 0.025 / 1.025
# The pack model is the engine's (engine.TANK_PACK_GROWTH, Sim.tank_incoming): a pack of 5 deals 1.4x a lone
# enemy's, and reductions are scored at that incoming.


class Tank:
    def __init__(self, sim):
        self.sim = sim
        self.hp = sim.p.max_health
        self.rate = sim.tank_incoming()             # share of health a second, raw (the pack model's)
        self.shields = {}           # name -> [left, until, share of the incoming it can take]
        self.reductions = {}        # name -> [fraction of all incoming, until]
        self.missing = 0.0
        self.on_absorb = {}         # name -> fn(amount)
        self.on_gone = {}           # name -> fn() (used up or run out)
        sim.every(TICK, self._tick)

    def reduce(self, name, fraction, seconds, school='all'):
        share = {'all': 1.0, 'physical': PHYSICAL_SHARE, 'magic': 1.0 - PHYSICAL_SHARE}[school]
        self.reductions[name] = [fraction * share, self.sim.t + seconds]

    def shield(self, name, amount, seconds, keep_larger=False, share=1.0):
        """An absorb as it lands (rune power already in), replacing the last of its name; share: the part of the
        incoming its school covers."""
        old = self.shields.get(name)
        if keep_larger and old and old[1] > self.sim.t:
            amount = max(amount, old[0])
        self.shields[name] = [amount, self.sim.t + seconds, share]

    def left(self, name):
        s = self.shields.get(name)
        return s[0] if s and s[1] > self.sim.t else 0.0

    def heal(self, name, amount):
        done = min(amount, self.missing)
        self.missing -= done
        if done > 0:
            self.sim.heal(name, done, modifiers=False, can_crit=False)

    def _tick(self, sim):
        t = sim.t
        kept = 1.0
        for name, (fraction, until) in list(self.reductions.items()):
            if until <= t - 1e-9:
                del self.reductions[name]
                continue
            sim.reduce(name, fraction, TICK)            # scored at the engine's incoming
            kept *= 1.0 - fraction
        raw = damage = self.rate * self.hp * TICK * kept
        for name, s in sorted(self.shields.items(), key=lambda kv: kv[1][1]):
            if s[1] <= t - 1e-9:
                del self.shields[name]
                if name in self.on_gone:
                    self.on_gone[name]()
                continue
            used = min(s[0], damage, raw * s[2])
            if used > 0:
                s[0] -= used
                damage -= used
                sim.shield(name, used)
                if name in self.on_absorb:
                    self.on_absorb[name](used)
            if s[0] <= 1e-6:
                del self.shields[name]
                if name in self.on_gone:
                    self.on_gone[name]()
        self.missing += damage


def rune_strike(sim, source, amount, school, targets=1):
    """A rune strike (tank_runes.cpp Strike: always hits, ignores caster modifiers, rune power doubles it)."""
    if targets > 0:
        sim.hit(source, amount, school, 'spell', targets=targets, rune=True, landed=1.0)
# -----------------------------------------------------------------------------------------------------------------

DODGE, PARRY, BLOCK, BLOCK_VALUE, SWING = 0.10, 0.10, 0.25, 300.0, 2.0     # the assumed sheet (see above)

# ---- the redesign's numbers ----
CHARGE_AVOID = 0.27             # a dodged or parried blow charges Thunder with 27% of it
CHARGE_BLOCK = 0.0              # a block: none of the blocked part ...
CHARGE_BLOCK_BLOW = 0.13        # ... but 13% of the blow
OTHERS_SHARE = 0.4              # attacks from enemies other than the Hero's target charge 40% as much
HOLD_PCT, FIELD_HOLD_PCT = 20.0, 30.0       # Thunder holds 20% of maximum health, 30% in the Thunderfield
WARD_SEC = 10.0                 # Thunder Ward: the released Thunder as an absorb (rune power x3), what is left added
STORMSTEP = 0.03                # while Thunder holds any: 3% more dodge and parry each, against the Hero's target
STRIKE_AP, STRIKE_SHARE = 0.5, 0.5          # Revenge's release: its target, 50% of AP + 50% of the released, Nature
CLAP_AP, CLAP_SHARE, CLAP_TARGETS = 0.25, 0.25, 5   # Thunder Clap's: every enemy it hits, 5 at most, a quarter each
THUNDERFIELD_SEC = 16.0
# options
REFLEX_STORMSTEP = 0.05                     # Storm Reflexes: 5% each
SHIELDWALL_BLOCK = 0.0                      # Bulwark Thunder: a block charges 22% of the blow
SHIELDWALL_BLOW = 0.22                      # (22% of the blow)
ROLLING_FRONT_PCT = 2.0                     # Rolling Front: Thunder Clap charges 2% of maximum health
STORMHEART_PCT, STORMHEART_EVERY = 1.0, 3.0         # Stormheart: an orb lost charges 1% of maximum health
CONSECRATED_MORE = 1.3                      # Consecrated Storm: in your Consecration, 30% more
REVERB_SHARE, REVERB_TARGETS = 0.5, 8       # Reverberating Impact: Thunder Clap's strike 50% of the released, 8
FOCUSED_MORE = 1.15                         # Focused Peal: Revenge's release 15% more ward
DEAFENING_LESS, DEAFENING_SEC = 0.04, 6.0   # Deafening Peal: those a Thunder Strike hits attack 4% slower
FLAME_ECHO_SHARE = 0.4                      # Flame Echo: their Flame Shock target burns for 40% of the strike
FROST_ECHO_AP = 0.25                        # Frost Echo: their Frost Fever target: 25% of AP as Frost
COMMANDING_MORE = 1.1                       # Commanding Thunder: Revenge's strike twice the threat, 10% more
COMMANDING_LESS, COMMANDING_SEC = 0.03, 6.0     # ... and the target deals 3% less to the Hero for 6 sec
SHELTER_MORE = 1.15                         # Sheltering Reverberation: Thunder Ward 15% more
DEAF_TC_LESS = 0.04                         # Deafening Impact: Thunder Clap's victims deal 4% less physical
STORM_REVENGE_MORE = 1.35                   # Revenge of the Storm: Revenge's release 25% more, and 10 Rage
TIDAL_SHARE, TIDAL_EVERY = 0.08, 6.0        # Tidal Shield: Earth Shield's heal on you charges 10% of it, 6 sec apart

THUNDER_CLAP, SHIELD_SLAM, REVENGE = D.rank_at(6343), D.rank_at(23922), D.rank_at(6572)
DEVASTATE, EARTH_SHIELD = D.rank_at(20243), D.rank_at(974)

RUNE, NAME, ROLE, PROFILE = 24, 'Echoing Thunder', 'tank', 'dixecups'
# The redesign's slots (Charge, Release, Resonance): slot * 5 + choice, as the enum ThunderModifier.
SLOTS = [
    ['Storm Reflexes', 'Bulwark Thunder', 'Rolling Front', 'Stormheart', 'Consecrated Storm'],
    ['Reverberating Impact', 'Focused Peal', 'Deafening Peal', 'Flame Echo', 'Frost Echo'],
    ['Commanding Thunder', 'Sheltering Reverberation', 'Deafening Impact', 'Revenge of the Storm', 'Tidal Shield'],
]


def simulate(sim, picks):
    global DODGE, PARRY, BLOCK
    # The sheet's avoidance when the profile gives it (the controlled test), else the assumed sheet's.
    DODGE = sim.p.dodge if sim.p.dodge is not None else 0.10
    PARRY = sim.p.parry if sim.p.parry is not None else 0.10
    BLOCK = sim.p.block if sim.p.block is not None else 0.25
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap, sp = sim.p.attack_power, sim.p.spell_power
    n = sim.target.count
    st = sim.state
    st.update(thunder=0.0, field_until=-1e9, stormheart_at=-1e9, tidal_at=-1e9)
    swings = n / SWING                                          # swings a second, the pack's
    physical = tank.rate * tank.hp * PHYSICAL_SHARE             # physical damage landing a second
    blow = (physical / swings + BLOCK * BLOCK_VALUE) / (1.0 - DODGE - PARRY)
    blocked = min(BLOCK_VALUE, blow)
    target_share = (1.0 + OTHERS_SHARE * (n - 1)) / n           # the others' swings charge 40%
    step = REFLEX_STORMSTEP if pick(0, 'Storm Reflexes') else STORMSTEP
    block_part = SHIELDWALL_BLOCK if pick(0, 'Bulwark Thunder') else CHARGE_BLOCK
    block_blow = SHIELDWALL_BLOW if pick(0, 'Bulwark Thunder') else CHARGE_BLOCK_BLOW
    crit = 1.0 + sim.p.melee_crit * (engine.MELEE_CRIT_MULT - 1.0)

    def hold():
        return tank.hp * (FIELD_HOLD_PCT if sim.t < st['field_until'] else HOLD_PCT) / 100.0

    def charge(amount):
        st['thunder'] = min(hold(), st['thunder'] + amount)

    def swing_tick(sim):
        """Every swing (as expected values): what dodges, parries and blocks charge; Stormstep's avoided."""
        if not rune:
            return
        stepping = st['thunder'] > 0
        avoid = DODGE + PARRY + (2 * step if stepping else 0.0)
        more = CONSECRATED_MORE if pick(0, 'Consecrated Storm') else 1.0
        each = (avoid * blow * CHARGE_AVOID + BLOCK * (blocked * block_part + blow * block_blow)) * target_share
        charge(each * more)
        if pick(0, 'Stormheart') and sim.t - st['stormheart_at'] >= STORMHEART_EVERY - 1e-9:
            st['stormheart_at'] = sim.t             # a landed hit takes an orb (their Lightning Shield kept up)
            charge(tank.hp * STORMHEART_PCT / 100.0)

    if rune:
        sim.every(1.0 / swings, swing_tick, first=0.0)

        def step_tick(sim):                         # Stormstep: the extra dodge and parry, as damage not taken
            if st['thunder'] > 0:
                fraction = 2 * step * blow * (swings / n) / (tank.rate * tank.hp)     # the target's swings
                tank.reductions['Stormstep'] = [min(0.5, fraction), sim.t + 0.5]
        sim.every(0.5, step_tick, first=0.0)

    def release(sim, more, slam):
        thunder = st['thunder']
        st['thunder'] = 0.0
        if thunder <= 0:
            return 0.0
        ward = thunder * more * (SHELTER_MORE if pick(2, 'Sheltering Reverberation') else 1.0)
        tank.shield('Thunder Ward', tank.left('Thunder Ward') + ward * RUNE_SHIELD, WARD_SEC)
        return thunder

    def strike(sim, thunder, clap):
        """The release's Thunder Strike (Nature, rune power): Revenge's on its target, 50% of attack power + 50% of the
        released Thunder; Thunder Clap's on every enemy it hits (5 at most; Reverberating Impact 8), 25% + 25%
        (Reverberating Impact: 50% of the Thunder)."""
        if clap:
            share = REVERB_SHARE if pick(1, 'Reverberating Impact') else CLAP_SHARE
            struck = min(n, REVERB_TARGETS if pick(1, 'Reverberating Impact') else CLAP_TARGETS)
            damage = ap * CLAP_AP + thunder * share
            rune_strike(sim, 'Thunder Strike', damage, 'nature', targets=struck)
        else:
            struck = 1
            damage = (ap * STRIKE_AP + thunder * STRIKE_SHARE) * (
                COMMANDING_MORE if pick(2, 'Commanding Thunder') else 1.0)
            rune_strike(sim, 'Thunder Strike', damage, 'nature')
            if pick(2, 'Commanding Thunder'):
                tank.reduce('Commanding Thunder', COMMANDING_LESS / n, COMMANDING_SEC)
        if pick(1, 'Flame Echo'):                   # their Flame Shock target among those struck
            rune_strike(sim, 'Flame Echo', damage * FLAME_ECHO_SHARE, 'fire')
        if pick(1, 'Frost Echo'):                   # their Frost Fever target among those struck
            rune_strike(sim, 'Frost Echo', ap * FROST_ECHO_AP, 'frost')
        if pick(1, 'Deafening Peal'):
            tank.reduce('Deafening Peal', DEAFENING_LESS * struck / n, DEAFENING_SEC, 'physical')

    def thunder_clap(sim):
        sim.hit('Thunder Clap', D.effect(THUNDER_CLAP, 0) + D.coefficient(THUNDER_CLAP, 'ap') * ap, 'physical',
                'melee', targets=n)
        if rune:
            if pick(0, 'Rolling Front'):
                charge(tank.hp * ROLLING_FRONT_PCT / 100.0)
            strike(sim, release(sim, 1.0, False), True)
            st['field_until'] = sim.t + THUNDERFIELD_SEC
            if pick(2, 'Deafening Impact'):
                tank.reduce('Deafening Impact', DEAF_TC_LESS, D.duration(THUNDER_CLAP), 'physical')

    def revenge(sim):
        sim.hit('Revenge', D.effect(REVENGE, 0) + D.coefficient(REVENGE, 'ap') * ap, 'physical', 'melee')
        if rune:
            more = FOCUSED_MORE if pick(1, 'Focused Peal') else 1.0
            if pick(2, 'Revenge of the Storm'):
                more *= STORM_REVENGE_MORE
            strike(sim, release(sim, more, False), False)

    def shield_slam(sim):                           # the Warrior's own: no part in the rune
        sim.hit('Shield Slam', D.effect(SHIELD_SLAM, 1), 'physical', 'melee')

    def devastate(sim):
        sim.hit('Devastate', 1.2 * (sim.normalized() + D.effect(DEVASTATE, 2)), 'physical', 'melee')

    def tidal_tick(sim):
        if pick(2, 'Tidal Shield') and sim.t - st['tidal_at'] >= TIDAL_EVERY - 1e-9:
            st['tidal_at'] = sim.t
            charge((D.effect(EARTH_SHIELD, 0) + D.coefficient(EARTH_SHIELD) * sp) * TIDAL_SHARE)

    sim.every(1.0, tidal_tick, first=1.0)

    needs = []
    if pick(2, 'Tidal Shield'):
        needs.append(('Earth Shield', 60.0))
    if pick(0, 'Stormheart'):
        needs.append(('Lightning Shield', 30.0))
    if pick(0, 'Consecrated Storm'):
        needs.append(('Consecration', D.cooldown(D.rank_at(26573))))
    if pick(1, 'Flame Echo'):
        needs.append(('Flame Shock', D.duration(D.rank_at(8050))))
    if pick(1, 'Frost Echo'):
        needs.append(('Icy Touch', 15.0))

    def rotation(sim):
        if sim.ready('Thunder Clap'):
            return lambda: sim.use('Thunder Clap', thunder_clap, cooldown=D.cooldown(THUNDER_CLAP))
        if sim.ready('Shield Slam'):
            return lambda: sim.use('Shield Slam', shield_slam, cooldown=D.cooldown(SHIELD_SLAM))
        if sim.ready('Revenge'):
            return lambda: sim.use('Revenge', revenge, cooldown=D.cooldown(REVENGE))
        for name, every in needs:
            if sim.ready(name):
                return lambda name=name, every=every: sim.use(name, None, cooldown=every)
        return lambda: sim.use('Devastate', devastate)

    sim.start_autos()
    sim.run(rotation)
