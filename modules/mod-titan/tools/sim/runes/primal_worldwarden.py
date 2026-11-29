"""Rune of the Primal Worldwarden (47), tank: src/tank_runes.cpp Command, Echo, LavaLash, MagmaTick, WorldwardenTick,
TankAbility, ConsecratedHeart, TakenShare (constants at tank_runes.cpp:224-251); the Tank Foundation (no NPC crits:
tank_runes.cpp:1375-1385, patch_runes.py 91543).

The Hero tanks as a Shaman: the Worldheart Totem (taught in Stoneskin Totem's place) out from the pull, a Shock on
the shared 6 sec cooldown (Earth Shock; Flame Shock with Flame Dominion, Frost Shock with Winter Command: the
command the pick is for), Stormstrike on cooldown (it echoes the last command), Place Worldheart on cooldown (off
the global cooldown: the totem on the Hero's target 6 sec in 8). The baseline casts Stoneskin Totem instead (its
rank at 60, 640 armor: 15924 -> 16564 armor against a level 60 attacker, Unit::CalcArmorReducedDamage, 2.85% less
physical damage) and the same Shocks and strikes.

Worldguard (8% less damage taken) needs a shield in the off-hand (WorldwardenTick: Player::GetShield(true)); Lava
Lash takes any weapon (hero_resources.cpp OnLoadSpellCustomAttr drops its off-hand requirement: it strikes with the
main hand), so the Hero carries a weapon and a shield: Worldguard on and Lava Lash on cooldown, whatever the picks
(the baseline casts Lava Lash too). Dixecups' sheet shows a two-hander: its numbers are kept for the weapon.
Resonant Strikes: Lava Lash echoes the last command too (Echo, on the same timer as Stormstrike's), 4 sec apart.

Tank model: see red_communion.py (the same block): 5% of maximum health a second raw, 80% physical; reductions,
shields drained by it (a shield replaced or run out loses the rest), self-heals only into missing health.

Approximations: every enemy of the pack within 8 yards of the totem (on the target, or 4 yards behind the Hero), so
Wide Communion's 12 yards and 8 targets add nothing for a pack of 5; the magma line (Hero to the anchored totem on
the target) crosses the target and one more of the pack (Molten Causeway's wider line: two more); Earthen
Communion's Earth Shield heals the Hero at least every 8 sec (its next original command 20% more). The options'
abilities (Blood Strike on its Blood runes, Judgement, Consecration, Earth Shield, Death Coil, Thunder Clap) cost
their global cooldowns; their own effects are left out of both runs. Mana and Rage never short; the kit's damage
rough (threat context only).
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 47, 'Primal Worldwarden', 'tank', 'dixecups'
# Catalog.lua (Rune of the Primal Worldwarden), the enum WorldwardenModifier (tank_runes.cpp:181-186).
SLOTS = [
    ['Earthen Command', 'Flame Dominion', 'Winter Command', 'Bloodstone Command', 'Judgment of the Elements'],
    ['Deepstone Heart', 'Wide Communion', 'Striding Heart', 'Consecrated Heart', 'Earthen Communion'],
    ['Resonant Strikes', 'Molten Causeway', 'Stoneblood Lash', 'Thunderheart', 'Runic Renewal'],
]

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

PLACE_COOLDOWN, ANCHOR_SEC, STRIDING_CUT = 8.0, 6.0, 3.0     # patch_runes.py 91501 (8000); :227
WORLDGUARD_PCT, DEEPSTONE_PCT = 8.0, 11.0               # :228
EARTH_ABSORB, EARTHEN_ABSORB = 3.0, 5.0                 # :229
FLAME_AP, DOMINION_AP = 0.25, 0.4                       # :230
FROST_REDUCTION, WINTER_REDUCTION = 6.0, 9.0            # :231
COMMAND_TARGETS, WIDE_TARGETS = 5, 8                    # :233
COMMAND_SEC, COMMAND_MEMORY = 4.0, 10.0                 # :234
ECHO_SHARE = 0.6                                        # :235
ECHO_EVERY, RESONANT_EVERY = 6.0, 4.0                   # :236
MAGMA_AP, MOLTEN_AP = 0.1, 0.16                         # :237
MAGMA_TARGETS, MAGMA_TICKS = 5, 4                       # :239
STONEBLOOD_PCT, STONEBLOOD_EVERY = 1.5, 4.0             # :240-241
BLOODSTONE_WINDOW, ELEMENTS_EVERY, CONSECRATED_EVERY = 6.0, 8.0, 8.0     # :247
COMMUNION_EVERY, COMMUNION_WINDOW, RENEWAL_EVERY = 8.0, 6.0, 8.0         # :248
PRIMAL_WARD_SEC = 4.0                                   # :249
ELEMENTS_SHARE, BLOODSTONE_PCT, CONSECRATED_PCT, EARTHEN_COMMUNION = 0.5, 2.0, 2.0, 1.2  # :250
RENEWAL_SP, RENEWAL_CAP_PCT = 0.3, 2.0                  # :251
STONESKIN_ARMOR = D.effect(10405, 0)                    # Stoneskin (rank 6, the totem at 60): 640 armor
RUNE_BACK = 10.0
# ---- the rework (rune-rework/47_PrimalWorldwarden.md): control ----
FROST_NEW_PCT, WINTER_NEW_PCT = 6.0, 9.0       # Frost's hold: 6% less damage (Winter Command 9%) ...
FROST_PER_ENEMY, FROST_MOST = 1.0, 6.0         # ... plus 1% for each enemy it holds (6% more at most)
WIDE_NEW_PER_ENEMY = 1.6                       # Wide Communion: 1.6% for each instead (and 12 yards)
DOMINION_HEAL_PCT, DOMINION_PER_ENEMY = 2.0, 0.5   # Flame Dominion: Flame's command heals 2% + 0.5% an enemy
FLAME_AP, DOMINION_AP = 0.4, 0.6                   # Flame's command 25% -> 40% of AP (Dominion 40% -> 60%)
MAGMA_AP, MOLTEN_AP = 0.2, 0.3                     # the magma line 10% -> 20% of AP a tick (Molten Causeway 30%)
FROST_HOLD_SEC = 12.0                          # 4 -> 12 sec: Frost and the other Shock alternate, the hold stays
FROST_TARGETS = 8                              # up to 8 within 10 yards of the totem (was 5 within 8)
STRIDING_LESS, STRIDING_SEC = 0.10, 3.0        # Striding Heart: placing: held enemies deal 10% less for 3 sec (kited)

EARTH_SHOCK, FLAME_SHOCK, FROST_SHOCK = D.rank_at(8042), D.rank_at(8050), D.rank_at(8056)
STORMSTRIKE, LAVA_LASH, BLOOD_STRIKE = D.rank_at(17364), D.rank_at(60103), D.rank_at(45902)
JUDGEMENT, CONSECRATION, THUNDER_CLAP = D.rank_at(20271), D.rank_at(26573), D.rank_at(6343)
DEATH_COIL = D.rank_at(47541)
LINE_HIT, MOLTEN_LINE_HIT = 2, 3                        # enemies the magma line crosses (see above)


def armor_kept(sim, armor):
    """Physical damage taken after armor (Unit::CalcArmorReducedDamage, a level 60 attacker)."""
    level = sim.p.level
    level = level + 4.5 * (level - 59) if level > 59 else level
    return 1.0 - min(0.75, armor / (armor + 85.0 * level + 400.0))


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap, sp = sim.p.attack_power, sim.p.spell_power
    n = sim.target.count
    st = sim.state
    st.update(command=0, command_at=-1e9, echo_at=-1e9, stoneblood_at=-1e9, earth_at=-1e9, bloodstone_spent=True,
              elements_at=-1e9, consecrated_at=-1e9, communion_at=-1e9, communion_until=-1e9, renewal_at=-1e9,
              frost_pct=0.0, frost_until=-1e9, anchor_until=-1e9, consecration_until=-1e9)
    guard = rune                                # a shield on: Worldguard (Lava Lash takes any weapon)
    shock = (FLAME_SHOCK if pick(0, 'Flame Dominion') else FROST_SHOCK if pick(0, 'Winter Command')
             else EARTH_SHOCK)
    sim.resource('blood', 2, 2, 2 / RUNE_BACK)
    wide = pick(1, 'Wide Communion')
    hit_n = min(n, WIDE_TARGETS if wide else COMMAND_TARGETS)
    frost_n = min(n, FROST_TARGETS)
    st['shock'] = shock

    def pct(p):
        return tank.hp * p / 100.0

    if rune:
        tank.reduce('Tank Foundation', FOUNDATION, sim.duration + 1)
        if guard:       # the totem out from the pull and a shield on: Worldguard (WorldwardenTick, :905-916)
            tank.reduce('Worldguard', (DEEPSTONE_PCT if pick(1, 'Deepstone Heart') else WORLDGUARD_PCT) / 100.0,
                        sim.duration + 1)

    def command(kind, share, echo):
        """Command (tank_runes.cpp:750-822)."""
        if not echo and sim.t < st['communion_until']:
            st['communion_until'] = -1e9
            share *= EARTHEN_COMMUNION
        if not echo and kind == 1:
            st['earth_at'] = sim.t
            st['bloodstone_spent'] = False
        if kind == 1:
            pre = pct((EARTHEN_ABSORB if pick(0, 'Earthen Command') else EARTH_ABSORB) * share)
            # Shield(keepLarger): the larger of it and what is left / rune power, then tripled as it lands.
            tank.shield('Earthen Command', pre * RUNE_SHIELD, COMMAND_SEC, keep_larger=True)
        elif kind == 2:
            rune_strike(sim, 'Flame Command', ap * (DOMINION_AP if pick(0, 'Flame Dominion') else FLAME_AP) * share,
                        'fire', targets=hit_n)
            if pick(0, 'Flame Dominion'):
                tank.heal('Flame Dominion', pct(DOMINION_HEAL_PCT + DOMINION_PER_ENEMY * hit_n) * share * RUNE_HEALING)
        elif kind == 3:
            reduction = (WINTER_NEW_PCT if pick(0, 'Winter Command') else FROST_NEW_PCT) * share
            per = WIDE_NEW_PER_ENEMY if wide else FROST_PER_ENEMY
            reduction += min(FROST_MOST * per / FROST_PER_ENEMY, per * frost_n) * share
            # Per enemy: a hold run out or weaker takes the new one; either way 4 sec more (:806-809).
            if st['frost_until'] < sim.t or st['frost_pct'] < reduction:
                st['frost_pct'] = reduction
            st['frost_until'] = sim.t + FROST_HOLD_SEC
            tank.reduce('Frost Command', st['frost_pct'] / 100.0 * frost_n / n, FROST_HOLD_SEC)
        if not echo:
            st['command'], st['command_at'] = kind, sim.t

    def remembered():
        return st['command'] and sim.t - st['command_at'] <= COMMAND_MEMORY

    def shock_hit(sim):
        shock = st['shock']
        if shock == EARTH_SHOCK:
            sim.hit('Earth Shock', D.effect(shock, 1) + D.coefficient(shock) * sp, 'nature', 'spell')
        elif shock == FLAME_SHOCK:
            sim.hit('Flame Shock', D.effect(shock, 0) + D.coefficient(shock) * sp, 'fire', 'spell')
            sim.hit('Flame Shock', D.effect(shock, 1) * 6 + D.coefficient(shock, 'dot') * sp, 'fire', 'dot')
        else:
            sim.hit('Frost Shock', D.effect(shock, 1) + D.coefficient(shock) * sp, 'frost', 'spell')
        if rune:
            command({EARTH_SHOCK: 1, FLAME_SHOCK: 2, FROST_SHOCK: 3}[shock], 1.0, False)

    def echo():
        """Echo (tank_runes.cpp): the last command at 60%, 6 sec apart (Resonant Strikes 4)."""
        every = RESONANT_EVERY if pick(2, 'Resonant Strikes') else ECHO_EVERY
        if rune and remembered() and sim.t - st['echo_at'] >= every - 1e-9:
            st['echo_at'] = sim.t
            command(st['command'], ECHO_SHARE, True)

    def stormstrike(sim):
        sim.hit('Stormstrike', sim.weapon(), 'physical', 'melee')
        echo()

    def lava_lash(sim):
        sim.hit('Lava Lash', sim.weapon(), 'fire', 'melee')
        if not rune:
            return
        if pick(2, 'Resonant Strikes'):         # LavaLash: Lava Lash echoes too
            echo()
        if pick(2, 'Stoneblood Lash') and sim.t - st['stoneblood_at'] >= STONEBLOOD_EVERY - 1e-9:
            st['stoneblood_at'] = sim.t
            tank.heal('Stoneblood Lash', pct(STONEBLOOD_PCT) * RUNE_HEALING)
        if sim.t < st['anchor_until']:          # the line to the anchored totem (20 yards at most)
            molten = pick(2, 'Molten Causeway')
            per = ap * (MOLTEN_AP if molten else MAGMA_AP)
            hit = min(n, MOLTEN_LINE_HIT if molten else LINE_HIT, MAGMA_TARGETS)
            for i in range(1, MAGMA_TICKS + 1):
                sim.at(float(i), lambda s, per=per, hit=hit: rune_strike(s, 'Magma Lash', per, 'fire', targets=hit))

    def place(sim):
        st['anchor_until'] = sim.t + ANCHOR_SEC
        if pick(1, 'Striding Heart') and sim.t < st['frost_until']:     # rework: kiting the held enemies
            tank.reduce('Striding Heart (kited)', STRIDING_LESS * frost_n / n, STRIDING_SEC)
        if pick(1, 'Striding Heart'):
            sim.reduce_cooldown('Place Worldheart', STRIDING_CUT)

    def blood_strike(sim):
        sim.hit('Blood Strike', 0.4 * (sim.normalized() + D.effect(BLOOD_STRIKE, 0)), 'physical', 'melee')
        if pick(0, 'Bloodstone Command') and sim.t - st['earth_at'] <= BLOODSTONE_WINDOW \
                and not st['bloodstone_spent']:
            st['bloodstone_spent'] = True
            tank.shield('Bloodstone Command', pct(BLOODSTONE_PCT) * RUNE_SHIELD, PRIMAL_WARD_SEC)

    def elements(sim):
        """Judgment of the Elements, Thunderheart: the latest command again at half (8 sec apart)."""
        if remembered() and sim.t - st['elements_at'] >= ELEMENTS_EVERY - 1e-9:
            st['elements_at'] = sim.t
            command(st['command'], ELEMENTS_SHARE, True)

    def judgement(sim):
        sim.hit('Judgement', 0.2 * ap + 0.32 * sp, 'holy', 'spell')
        elements(sim)

    def thunder_clap(sim):
        sim.hit('Thunder Clap', D.effect(THUNDER_CLAP, 0) + D.coefficient(THUNDER_CLAP, 'ap') * ap, 'physical',
                'melee', targets=n)
        elements(sim)

    def consecration(sim):
        st['consecration_until'] = sim.t + D.duration(CONSECRATION)

    def death_coil(sim):
        sim.hit('Death Coil', D.effect(DEATH_COIL, 0) + 0.15 * ap, 'shadow', 'spell')
        if guard and sim.t - st['renewal_at'] >= RENEWAL_EVERY - 1e-9:
            st['renewal_at'] = sim.t
            tank.heal('Runic Renewal', min(sp * RENEWAL_SP, pct(RENEWAL_CAP_PCT)) * RUNE_HEALING)

    def heart_tick(sim):
        """ConsecratedHeart (every update): in the Hero's Consecration with Worldguard, 8 sec apart."""
        if pick(1, 'Consecrated Heart') and guard and sim.t < st['consecration_until'] \
                and sim.t - st['consecrated_at'] >= CONSECRATED_EVERY - 1e-9:
            st['consecrated_at'] = sim.t
            tank.shield('Consecrated Heart', pct(CONSECRATED_PCT) * RUNE_SHIELD, PRIMAL_WARD_SEC)
        if pick(1, 'Earthen Communion') and guard and sim.t - st['communion_at'] >= COMMUNION_EVERY - 1e-9:
            st['communion_at'] = sim.t          # an Earth Shield heal on the Hero (see above)
            st['communion_until'] = sim.t + COMMUNION_WINDOW

    sim.every(0.5, heart_tick, first=0.0)

    def rotation(sim):
        if rune and not st.get('totem'):
            st['totem'] = True
            return lambda: sim.use('Worldheart Totem', None)
        if not rune and not st.get('totem'):
            st['totem'] = True
            tank.reduce('Stoneskin Totem', 1.0 - armor_kept(sim, sim.p.armor + STONESKIN_ARMOR)
                        / armor_kept(sim, sim.p.armor), sim.duration + 1, 'physical')
            return lambda: sim.use('Stoneskin Totem', None)
        if rune and sim.ready('Place Worldheart'):
            return lambda: sim.use('Place Worldheart', place, cooldown=PLACE_COOLDOWN, gcd=0)
        if sim.ready('Shock'):
            if rune:            # rework: Frost Shock and the other Shock (Earth; Flame with Flame Dominion) in turn
                other = FLAME_SHOCK if pick(0, 'Flame Dominion') else EARTH_SHOCK
                st['shock'] = other if st.get('last_shock') == FROST_SHOCK else FROST_SHOCK
                st['last_shock'] = st['shock']
            return lambda: sim.use('Shock', shock_hit, cooldown=D.cooldown(st['shock']))
        if sim.ready('Stormstrike'):
            return lambda: sim.use('Stormstrike', stormstrike, cooldown=D.cooldown(STORMSTRIKE))
        if sim.ready('Lava Lash'):
            return lambda: sim.use('Lava Lash', lava_lash, cooldown=D.cooldown(LAVA_LASH))
        if pick(0, 'Bloodstone Command') and not st['bloodstone_spent'] and sim.has('blood', 1):
            sim.spend('blood', 1)
            return lambda: sim.use('Blood Strike', blood_strike)
        if pick(0, 'Judgment of the Elements') and sim.ready('Judgement') and remembered():
            return lambda: sim.use('Judgement', judgement, cooldown=D.cooldown(JUDGEMENT))
        if pick(2, 'Thunderheart') and sim.ready('Thunder Clap') and remembered():
            return lambda: sim.use('Thunder Clap', thunder_clap, cooldown=D.cooldown(THUNDER_CLAP))
        if pick(1, 'Consecrated Heart') and sim.ready('Consecration'):
            return lambda: sim.use('Consecration', consecration, cooldown=D.cooldown(CONSECRATION))
        if pick(1, 'Earthen Communion') and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', None, cooldown=60.0)
        if pick(2, 'Runic Renewal') and sim.t - st['renewal_at'] >= RENEWAL_EVERY:
            return lambda: sim.use('Death Coil', death_coil)
        return None

    sim.start_autos()
    sim.run(rotation)
