"""Rune of Echoing Thunder (24), tank: src/runes.cpp ChargeThunder, ThunderAbility, ThunderEcho (constants at
runes.cpp:925-963), spell_titan_rune_thunder_clap / spell_titan_rune_shield_slam (runes.cpp:12002-12036).

The Hero tanks as a Warrior: Thunder Clap on cooldown (it lays the Thunderfield, 16 sec, where they stand), Shield
Slam on cooldown (in the field: the Thunder Echo, 2 sec apart), Revenge on cooldown, Devastate between. The baseline:
the same rotation, no field. The rune's mitigation is two options only: Sheltering Reverberation (an absorb of 3%
of maximum health an enemy the echo hits, 15% at most, 6 sec; rune power triples it: 90776) and Tidal Shield (30%
of the Hero's last Earth Shield heal on themselves as a 4 sec absorb, 8 sec apart; tripled: 93222). Everything else
is damage, threat, Rage or a slow (Deafening Impact's and Frost Echo's are movement slows, patch_runes.py 90777 and
93221): nothing in the score. Echoing Thunder is a runes.cpp rune: no Tank Foundation (tank_runes.cpp Apply binds it
for Red Communion, the Primal Worldwarden and the Black Covenant only).

Tank model: see red_communion.py (the same block).

Approximations: the Hero stands in the field (Thunder Clap every 6 sec re-lays it under them; the following kinds
and Rolling Front's change nothing then); the pack all in the echo's cone and within 6 yards of the target (5
hit, the target one of them); Shield Slam's hit without block value (the sheet has none) and its echo 42% of the
slam's expected hit before armor; Earth Shield (recast as its charges run out) heals the Hero for its rank's base
and 53.71% of spell power and does so before every echo; Rage never short. The options' abilities (Earth Shield,
Lightning Shield, Consecration, Flame Shock, Icy Touch) cost their global cooldowns, their own effects left out of
both runs.
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 24, 'Echoing Thunder', 'tank', 'dixecups'
# Catalog.lua (Rune of Echoing Thunder), the enum ThunderModifier (runes.cpp:927-933): slot * 5 + choice.
SLOTS = [
    ['Lingering Thunder', 'March of the Storm', 'Rolling Front', 'Stormheart', 'Consecrated Storm'],
    ['Reverberating Impact', 'Focused Peal', 'Distant Rumble', 'Flame Echo', 'Frost Echo'],
    ['Commanding Thunder', 'Sheltering Reverberation', 'Deafening Impact', 'Revenge of the Storm', 'Tidal Shield'],
]

# ---- the tank model (shared text across the tank modules) ------------------------------------------------------
INCOMING = engine.TANK_INCOMING_PCT / 100.0
PHYSICAL_SHARE = 0.8
TICK = 0.1
RUNE_SHIELD, RUNE_HEALING = engine.RUNE_SHIELD, engine.RUNE_HEALING
# The Tank Foundation: no NPC crits (5% at a same-level Hero with no defense over the cap; melee x2, spells x1.5).
FOUNDATION = PHYSICAL_SHARE * 0.05 / 1.05 + (1 - PHYSICAL_SHARE) * 0.025 / 1.025


class Tank:
    def __init__(self, sim):
        self.sim = sim
        self.hp = sim.p.max_health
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
            sim.reduce(name, fraction, TICK)
            kept *= 1.0 - fraction
        raw = damage = INCOMING * self.hp * TICK * kept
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

THUNDERFIELD_SEC, LINGERING_FIELD_SEC, REVENGE_CHARGE_SEC = 16.0, 19.0, 6.0    # runes.cpp:940
ECHO_SHARE, ECHO_TARGETS, ECHO_EVERY = 0.42, 5, 2.0     # :941-943
REVENGE_ECHO = 1.2                                      # :944
LINGERING_ECHO, MARCH_ECHO, ROLLING_FRONT_ECHO = 1.15, 1.1, 1.2                 # :955
STORMHEART_POWER, CONSECRATED_ECHO = 0.2, 1.2           # :956
FOCUSED_ECHO, DISTANT_MORE = 1.6, 1.3                   # :957
FLAME_ECHO_SHARE, FROST_ECHO_AP, COMMANDING_MORE = 0.3, 0.2, 1.1                # :958
SHELTERING_PCT, SHELTERING_CAP_PCT, DEAFENED_MORE = 3.0, 15.0, 1.2              # :959
STORM_REVENGE_ECHO, TIDAL_SHIELD_SHARE = 1.4, 0.3       # :960
SHELTERING_SEC, TIDAL_SHIELD_SEC, TIDAL_SHIELD_EVERY = 6.0, 4.0, 8.0            # :961-963

THUNDER_CLAP, SHIELD_SLAM, REVENGE = D.rank_at(6343), D.rank_at(23922), D.rank_at(6572)
DEVASTATE, EARTH_SHIELD = D.rank_at(20243), D.rank_at(974)


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap, sp = sim.p.attack_power, sim.p.spell_power
    n = sim.target.count
    st = sim.state
    st.update(field_until=-1e9, field_first=False, echo_at=-1e9, revenge_until=-1e9, tidal_at=-1e9)
    crit = 1.0 + sim.p.melee_crit * (engine.MELEE_CRIT_MULT - 1.0)

    def thunder_clap(sim):
        sim.hit('Thunder Clap', D.effect(THUNDER_CLAP, 0) + D.coefficient(THUNDER_CLAP, 'ap') * ap, 'physical',
                'melee', targets=n)
        if rune:                                # ChargeThunder
            st['field_until'] = sim.t + (LINGERING_FIELD_SEC if pick(0, 'Lingering Thunder') else THUNDERFIELD_SEC)
            st['field_first'] = True

    def in_field():
        return sim.t < st['field_until']

    def revenge(sim):
        sim.hit('Revenge', D.effect(REVENGE, 0) + D.coefficient(REVENGE, 'ap') * ap, 'physical', 'melee')
        if rune and in_field():
            st['revenge_until'] = sim.t + REVENGE_CHARGE_SEC

    def echo(slam):
        """ThunderEcho (runes.cpp:3586-3721)."""
        if not in_field() or sim.t - st['echo_at'] < ECHO_EVERY - 1e-9:
            return
        st['echo_at'] = sim.t
        damage = slam * ECHO_SHARE
        if st['field_first'] and pick(0, 'Lingering Thunder'):
            damage *= LINGERING_ECHO
        st['field_first'] = False
        if pick(0, 'March of the Storm'):
            damage *= MARCH_ECHO
        if pick(0, 'Rolling Front'):
            damage *= ROLLING_FRONT_ECHO
        if pick(0, 'Consecrated Storm'):        # standing in their Consecration (kept down)
            damage *= CONSECRATED_ECHO
        if sim.t < st['revenge_until']:
            damage *= STORM_REVENGE_ECHO if pick(2, 'Revenge of the Storm') else REVENGE_ECHO
        st['revenge_until'] = -1e9
        if pick(1, 'Focused Peal'):
            damage *= FOCUSED_ECHO
            hit = 1
        else:
            hit = min(n, ECHO_TARGETS)
        target = damage * (COMMANDING_MORE if pick(2, 'Commanding Thunder') else 1.0)
        # Distant Rumble: 30% more beyond 10 yards; the pack is in melee, none that far.
        deafened = DEAFENED_MORE if pick(2, 'Deafening Impact') else 1.0     # their Thunder Clap on all of them
        rune_strike(sim, 'Thunder Echo', target * deafened, 'nature')
        rune_strike(sim, 'Thunder Echo', damage * deafened, 'nature', targets=hit - 1)
        if pick(0, 'Stormheart'):               # their Lightning Shield up
            rune_strike(sim, 'Stormheart', sp * STORMHEART_POWER, 'nature')
        if pick(1, 'Flame Echo'):               # their Flame Shock on the target: 30% of the echo over 6 sec
            rune_strike(sim, 'Flame Echo', target * deafened * FLAME_ECHO_SHARE, 'fire')
        if pick(1, 'Frost Echo'):               # their Frost Fever on it
            rune_strike(sim, 'Frost Echo', ap * FROST_ECHO_AP, 'frost')
        if pick(2, 'Sheltering Reverberation'):
            share = min(SHELTERING_CAP_PCT, SHELTERING_PCT * hit)
            tank.shield('Sheltering Reverberation', tank.hp * share / 100.0 * RUNE_SHIELD, SHELTERING_SEC)
        if pick(2, 'Tidal Shield') and sim.t - st['tidal_at'] >= TIDAL_SHIELD_EVERY - 1e-9:
            st['tidal_at'] = sim.t
            heal = D.effect(EARTH_SHIELD, 0) + D.coefficient(EARTH_SHIELD) * sp       # its last heal on them
            tank.shield('Tidal Shield', heal * TIDAL_SHIELD_SHARE * RUNE_SHIELD, TIDAL_SHIELD_SEC)

    def shield_slam(sim):
        slam = D.effect(SHIELD_SLAM, 1)         # no block value
        sim.hit('Shield Slam', slam, 'physical', 'melee')
        if rune:
            echo(slam * crit * sim.melee_land(True))

    def devastate(sim):
        sim.hit('Devastate', 1.2 * (sim.normalized() + D.effect(DEVASTATE, 2)), 'physical', 'melee')

    needs = []
    if pick(2, 'Tidal Shield'):
        needs.append(('Earth Shield', 60.0))
    if pick(0, 'Stormheart'):
        needs.append(('Lightning Shield', 60.0))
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
