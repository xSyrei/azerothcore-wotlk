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
Clap every 6 sec, 16 sec field); every enemy within Thunder Clap's reach (5 at most); Rage never short.

Own-kit rework: Rumbling Heart (a landed, unblocked hit charges 5% of what it landed, 2 sec apart), Eye of the Storm
(in the Thunderfield, which is always under the Hero here: 30% more), Grounding Echo (every enemy struck stands in the
field: 40% of the strike as Nature), Heavy Peal (a release of 10% of maximum health or more: 25% of attack power as
Nature), Resounding Ward (a ward used up: 10% of it back as Thunder, 6 sec apart; here each ward is taken to break
when the next release comes, so 10% of the last ward at most once every 6 sec).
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
        amount *= self.sim.sustain_planned(name)     # the plan in the shield as it is laid (2026-12-30)
        old = self.shields.get(name)
        if keep_larger and old and old[1] > self.sim.t:
            amount = max(amount, old[0])
        self.shields[name] = [amount, self.sim.t + seconds, share]

    def left(self, name):
        s = self.shields.get(name)
        return s[0] if s and s[1] > self.sim.t else 0.0

    def heal(self, name, amount):
        amount *= self.sim.sustain_planned(name)     # the plan in the heal as it lands
        done = min(amount, self.missing)
        self.missing -= done
        if done > 0:
            self.sim.heal_landed(name, done)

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
                sim.shield_landed(name, used)
                if name in self.on_absorb:
                    self.on_absorb[name](used)
            if s[0] <= 1e-6:
                del self.shields[name]
                if name in self.on_gone:
                    self.on_gone[name]()
        self.missing += damage


def rune_strike(sim, source, amount, school, targets=1, cap=None):
    """A rune strike (tank_runes.cpp Strike: always hits, ignores caster modifiers, rune power doubles it); cap: its
    health-based hit at most that much as it lands (HealthCapped, the 2026-12-30 hotfix)."""
    if targets > 0:
        sim.hit(source, amount, school, 'spell', targets=targets, rune=True, landed=1.0, cap=cap)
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
STRIKE_HP, STRIKE_SHARE = 0.06, 0.5         # Revenge's release: its target, 6% of max health + 50% of the released
# a hit as it lands at most this share of max health, after rune power and the plan (HealthCapped, 2026-12-30 hotfix)
STRIKE_HIT, CLAP_HIT = 0.4, 0.15
CLAP_HP, CLAP_SHARE, CLAP_TARGETS = 0.03, 0.25, 5   # Thunder Clap's: every enemy it hits, 5 at most: 3% + 25%
THUNDERFIELD_SEC = 16.0
# options
REFLEX_STORMSTEP = 0.07                     # Storm Reflexes: 7% each
SHIELDWALL_BLOCK = 0.0                      # Bulwark Thunder: a block charges 22% of the blow
SHIELDWALL_BLOW = 0.22                      # (22% of the blow)
ROLLING_FRONT_PCT = 2.5                     # Rolling Front: Thunder Clap charges 2.5% of maximum health
RUMBLING_SHARE, RUMBLING_EVERY = 0.04, 2.0         # Rumbling Heart: a landed hit charges 4% of it, 2 sec apart
EYE_MORE = 1.22                             # Eye of the Storm: in your Thunderfield, 22% more
REVERB_SHARE, REVERB_TARGETS = 0.5, 8       # Reverberating Impact: Thunder Clap's strike 50% of the released, 8
FOCUSED_MORE = 1.3                          # Focused Peal (retired)
DEAFENING_LESS, DEAFENING_SEC = 0.09, 6.0   # Deafening Peal: those a Thunder Strike hits attack 9% slower
GROUNDING_SHARE = 0.4                       # Grounding Echo: an enemy in the field shocked for 40% of the strike
HEAVY_PEAL_HP, HEAVY_PEAL_PCT = 0.03, 10.0  # Heavy Peal (retired): a release of 10% of health or more: 3% of it
COMMANDING_MORE = 1.1                       # Commanding Thunder: Revenge's strike twice the threat, 10% more
COMMANDING_LESS, COMMANDING_SEC = 0.10, 6.0     # ... and the target deals 10% less to the Hero for 6 sec
SHELTER_MORE = 1.15                         # Sheltering Reverberation: Thunder Ward 15% more
DEAF_TC_LESS = 0.06                         # Deafening Impact: Thunder Clap's victims deal 6% less physical
STORM_REVENGE_MORE = 1.7                    # Revenge of the Storm: Revenge's release 70% more, and 10 Rage
RESOUNDING_SHARE, RESOUNDING_EVERY = 0.09, 6.0  # Resounding Ward: a broken ward gives back 9% of it, 6 sec apart

THUNDER_CLAP, SHIELD_SLAM, REVENGE = D.rank_at(6343), D.rank_at(23922), D.rank_at(6572)
DEVASTATE = D.rank_at(20243)

RUNE, NAME, ROLE, PROFILE = 24, 'Echoing Thunder', 'tank', 'dixecups'
# The redesign's slots (Charge, Release, Resonance): slot * 5 + choice, as the enum ThunderModifier.
SLOTS = [
    ['Eye of the Storm', 'Deafening Peal', 'Deafening Impact'],
    ['Rumbling Heart', 'Storm Reflexes', 'Commanding Thunder'],
    ['Resounding Ward', 'Rolling Front', 'Revenge of the Storm'],
]


def simulate(sim, picks):
    global DODGE, PARRY, BLOCK
    # The sheet's avoidance when the profile gives it (the controlled test), else the assumed sheet's.
    DODGE = sim.p.dodge if sim.p.dodge is not None else 0.10
    PARRY = sim.p.parry if sim.p.parry is not None else 0.10
    BLOCK = sim.p.block if sim.p.block is not None else 0.25
    rune = picks is not None
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    tank = Tank(sim)
    ap, sp, hp = sim.p.attack_power, sim.p.spell_power, sim.p.max_health
    n = sim.target.count
    st = sim.state
    st.update(thunder=0.0, field_until=-1e9, rumbling_at=-1e9, resounding_at=-1e9, last_ward=0.0)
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
        more = EYE_MORE if pick(0, 'Eye of the Storm') and sim.t < st['field_until'] else 1.0
        each = (avoid * blow * CHARGE_AVOID + BLOCK * (blocked * block_part + blow * block_blow)) * target_share
        charge(each * more)
        if pick(0, 'Rumbling Heart') and sim.t - st['rumbling_at'] >= RUMBLING_EVERY - 1e-9:
            st['rumbling_at'] = sim.t               # a landed, unblocked hit: what it landed
            charge(physical / swings * RUMBLING_SHARE)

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
        if pick(2, 'Resounding Ward') and st['last_ward'] > 0 \
                and sim.t - st['resounding_at'] >= RESOUNDING_EVERY - 1e-9:
            st['resounding_at'] = sim.t             # the last ward taken as used up by now
            st['thunder'] = min(hold(), st['last_ward'] * RESOUNDING_SHARE)
        # what is left taken back before the plan (Tank.shield lays it in again)
        st['last_ward'] = (tank.left('Thunder Ward') / sim.sustain_planned('Thunder Ward') + ward * RUNE_SHIELD)
        tank.shield('Thunder Ward', st['last_ward'], WARD_SEC)
        return thunder

    def strike(sim, thunder, clap):
        """The release's Thunder Strike (Nature, rune power): Revenge's on its target, 6% of maximum health (attack
        power's 50% until 2026-12-30) + 50% of the released Thunder; Thunder Clap's on every enemy it hits (5 at
        most; Reverberating Impact 8), 3% + 25% (Reverberating Impact: 50% of the Thunder)."""
        if clap:
            share = REVERB_SHARE if pick(1, 'Reverberating Impact') else CLAP_SHARE
            struck = min(n, REVERB_TARGETS if pick(1, 'Reverberating Impact') else CLAP_TARGETS)
            damage = hp * CLAP_HP + thunder * share
            rune_strike(sim, 'Thunder Strike', damage, 'nature', targets=struck, cap=hp * CLAP_HIT)
        else:
            struck = 1
            damage = (hp * STRIKE_HP + thunder * STRIKE_SHARE) * (
                COMMANDING_MORE if pick(2, 'Commanding Thunder') else 1.0)
            rune_strike(sim, 'Thunder Strike', damage, 'nature', cap=hp * STRIKE_HIT)
            if pick(2, 'Commanding Thunder'):
                tank.reduce('Commanding Thunder', COMMANDING_LESS / n, COMMANDING_SEC)
        if pick(1, 'Grounding Echo') and sim.t < st['field_until']:    # those struck stand in the field
            rune_strike(sim, 'Grounding Echo', damage * GROUNDING_SHARE, 'nature', targets=struck)
        if pick(1, 'Heavy Peal') and thunder >= tank.hp * HEAVY_PEAL_PCT / 100.0:
            rune_strike(sim, 'Heavy Peal', hp * HEAVY_PEAL_HP, 'nature', targets=struck)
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

    needs = []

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
