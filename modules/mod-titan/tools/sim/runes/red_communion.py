"""Rune of Red Communion (46), tank: src/tank_runes.cpp LinkTargets, Reclaim, BloodStrike, SanguineRecall,
TankAbility, TakenShare (constants at tank_runes.cpp:196-222); the Tank Foundation (tank_runes.cpp:1375-1385,
client-patch/patch_runes.py 91543: NPC melee, ranged and spell crits on the Hero -100%).

The Hero tanks as a Death Knight: Blood Boil (the rune's: 20 Rage, 6 sec, tank_runes.cpp:197-198) links what it
hits, Blood Strike on both Blood runes (every 5 sec), Icy Touch and Plague Strike keep the diseases up, Sanguine
Recall (taught in Death Strike's place, off the global cooldown) on cooldown. The baseline (no rune) casts Death
Strike in Recall's place (its heal: 5% of maximum health a disease, spell_dk.cpp spell_dk_death_strike; both
diseases up) and Blood Boil on a Blood rune (in the pack, alternating with Blood Strike).

Tank model (the same in every tank module): the Hero takes TANK_INCOMING_PCT of maximum health a second raw, 80%
physical and 20% magic (PHYSICAL_SHARE), every 0.1 sec; the rune's reductions cut it, its shields (as they land:
rune power in) drain from it (the soonest to expire first; a shield replaced or expired loses what is left), and
what gets through is missing health, the only thing a self-heal can fill (healing beyond it is wasted). Only what
was absorbed or healed is counted. A reduction is logged by the second it is up (sim.reduce).

Approximations: every enemy of the pack within 10 yards of the Hero (Blood Boil links all 5, every link in range),
the Hero's target the one Sovereign Bond covers (a fifth of the pack's damage); Rage and Runic Power never short
(the tank is hit constantly; Runic Power is Rage for a Hero); Blood runes 2, each back in 10 sec (both at once);
the kit's damage rough (weapon strikes from data.py's base points, no Death Knight level tuning, no 1.3 player
damage power) and only there for threat context. Thorned Communion's Mangle (Bear) needs Bear Form: the Hero is in
it then (Blood Strike and Blood Boil allowed in it, patch_spells.py physical_forms; Holy Shock is not, so Holy
Communion does nothing with it). Blood Strike's 1 sec more Corruption (Corrupt Communion's) is left out. Death's
Recall's Death Coil is the Death Knight's (Rage for a Hero). The
abilities an option needs (Rend, Earth Shield, Holy Shock, Corruption) cost their global cooldowns; their own
effects are left out of both runs. Bear Form's armor is left out of both.
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 46, 'Red Communion', 'tank', 'dixecups'
# Catalog.lua (Rune of Red Communion), the enum CommunionModifier (tank_runes.cpp:174-179): slot * 5 + choice.
SLOTS = [
    ['Sovereign Bond', 'Bloodbound Court', 'Long Veins', 'Corrupt Communion', 'Thorned Communion'],
    ['Crimson Feast', 'Arterial Echo', 'Shared Weakness', 'Rending Communion', 'Earthbound Blood'],
    ['Coagulated Throne', 'Rapid Recall', 'Blood for Blood', "Death's Recall", 'Holy Communion'],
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


BOIL_COOLDOWN = 6.0                                     # tank_runes.cpp:198 (and 20 Rage, :197)
LINKS, COURT_LINKS = 1000, 1000                               # :199
LINK_SEC, LONG_LINK_SEC = 10.0, 15.0                    # :200
RECLAIM_EVERY = 2.0                                     # :202
RECLAIM_PCT, FEAST_PCT, RECLAIM_PER_LINK = 1.5, 2.0, 0.15   # :203
RECLAIM_CAP, FEAST_CAP = 2.1, 2.6                       # :204
PULSE_AP, RECALL_AP, BLOOD_FOR_BLOOD_AP = 0.2, 0.3, 0.45    # :205
RECALL_ABSORB, THRONE_ABSORB, RECALL_PER_LINK = 3.0, 5.0, 0.5   # :206
RECALL_CAP, THRONE_CAP, BLOOD_FOR_BLOOD_HEAL = 5.0, 7.0, 2.0    # :207
RECALL_SEC, RAPID_RECALL_CUT = 5.0, 4.0                 # :208
RECALL_COOLDOWN = 18.0                                  # patch_runes.py 91482 (18000)
SOVEREIGN_LESS, SHARED_WEAKNESS_LESS = 0.08, 0.08       # :209 (0.92 kept)
WEAKNESS_SEC, ARTERIAL_SEC, ARTERIAL_AP, ARTERIAL_CAP = 4.0, 4.0, 0.35, 2.0     # :210-211
COMMUNION_WARD_SEC = 4.0                                # :218
CORRUPT_COMMUNION_EVERY, EARTHBOUND_EVERY = 12.0, 6.0          # :219
DEATHS_RECALL_EVERY, HOLY_COMMUNION_EVERY, CORRUPT_TARGETS = 8.0, 10.0, 2        # :220
DEATHS_RECALL_CUT = 2.0                                 # :221
RENDING_AP, EARTHBOUND_PCT, HOLY_COMMUNION_PCT = 0.25, 1.0, 2.0                   # :222
DEATH_STRIKE_PCT, DISEASES = 5.0, 2                     # spell_dk.cpp (Effects[0].DamageMultiplier 5), both up
RUNE_BACK = 10.0                                        # a Death Knight rune's 10 sec
DISEASE_SEC = 15.0                                      # Frost Fever, Blood Plague
# ---- the rework (rune-rework/46_RedCommunion.md): leech ----
LEECH_PCT, FEAST_LEECH_PCT = 7.5, 9.0      # of all damage dealt to linked enemies, healed (rune power x3: 22.5%, 27%)
PULSE_NEW_AP = 0.3                          # the pulse: 20% -> 30% of attack power to each other link
LEECH_EVERY = 1.0                           # gathered and healed once a second
LEECH_MOST_PCT = 3.0                        # at most 3% of maximum health a second before rune power (9% after)
SOVEREIGN_NEW_LESS = 0.05                   # Sovereign Bond: 8% -> 5%
CRIMSON_STRIKE_AP = 0.55                    # Blood Strike on a linked enemy: 55% of AP more as Shadow (rune strike)
CORRUPT_NEW_TARGETS, CORRUPT_NEW_EVERY = 1000, 18.0     # Corrupt Communion: one linked enemy, 18 sec apart
COURT_MORE = 1.25                           # Bloodbound Court: 8 links, and the rune's strikes on links deal 12% more
LONG_VEINS_STRIKE_AP = 0.8                  # Long Veins: 15 sec links, 30 yards; Crimson Strike 80% of AP

BLOOD_STRIKE, BLOOD_BOIL, DEATH_STRIKE = D.rank_at(45902), D.rank_at(48721), D.rank_at(49998)
ICY_TOUCH, CORRUPTION, DEATH_COIL = D.rank_at(45477), D.rank_at(172), D.rank_at(47541)
MANGLE, REND = D.rank_at(33878), D.rank_at(772)
FERAL = 1.25 * 1.5                                      # hero_resources.cpp titan_hero_damage_tuning FERAL_SHARE


def court_strike(sim, source, amount, school, targets=1):
    rune_strike(sim, source, amount * sim.state.get('court', 1.0), school, targets)


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap = sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(links=0, link_until=0.0, reclaim_at=-1e9, earthbound_at=-1e9, holy_at=-1e9, deaths_at=-1e9,
              corrupt_at=-1e9, boil_turn=False)
    bear = pick(0, 'Thorned Communion')
    st['court'] = COURT_MORE if pick(0, 'Bloodbound Court') else 1.0
    if rune:
        tank.reduce('Tank Foundation', FOUNDATION, sim.duration + 1)
    sim.resource('blood', 2, 2, 2 / RUNE_BACK)          # two Blood runes, each back in 10 sec
    sim.resource('frost_unholy', 2, 2, 2 / RUNE_BACK)   # a Frost and an Unholy rune, two pairs

    def pct(p):
        return tank.hp * p / 100.0

    # The leech: every hit on a linked enemy (the share of its targets that are linked) feeds Blood Reclamation.
    hit = sim.hit
    st['leech'] = 0.0

    def leeching_hit(source, amount, school='physical', kind='spell', targets=1, **kw):
        each = hit(source, amount, school, kind, targets=targets, **kw)
        struck = max(0, min(targets, n))
        if rune and struck and sim.t < st['link_until']:
            st['leech'] += each * min(struck, st['links'])
        return each

    sim.hit = leeching_hit

    def leech_tick(sim):
        if st['leech'] > 0:
            share = FEAST_LEECH_PCT if pick(1, 'Crimson Feast') else LEECH_PCT
            most = tank.hp * LEECH_MOST_PCT / 100.0 * LEECH_EVERY
            heal = min(st['leech'] * share / 100.0, most)
            tank.heal('Blood Reclamation (leech)', heal * RUNE_HEALING)
            # what the cap held back waits for the next second, at most one second's worth
            st['leech'] = min(st['leech'] - heal * 100.0 / share, most * 100.0 / share)

    sim.every(LEECH_EVERY, leech_tick)

    def linked():
        return st['links'] if sim.t < st['link_until'] else 0

    def link_sec():
        return LONG_LINK_SEC if pick(0, 'Long Veins') else LINK_SEC

    # ---- the kit ----
    def blood_boil(sim):
        sim.hit('Blood Boil', D.effect(BLOOD_BOIL, 0) + D.coefficient(BLOOD_BOIL, 'ap') * ap, 'shadow', 'spell',
                targets=n)
        if not rune:
            return
        st['links'] = min(n, COURT_LINKS if pick(0, 'Bloodbound Court') else LINKS)     # LinkTargets
        st['link_until'] = sim.t + link_sec()
        if pick(0, 'Sovereign Bond'):           # the selected linked enemy: a share of the incoming
            tank.reduce('Sovereign Bond', SOVEREIGN_NEW_LESS / n, link_sec())
        if pick(0, 'Corrupt Communion') and sim.t - st['corrupt_at'] >= CORRUPT_NEW_EVERY:
            st['corrupt_at'] = sim.t            # Corruption's damage over time on 2 of them (AddAura)
            tick = D.effect(CORRUPTION, 0) + D.coefficient(CORRUPTION, 'dot') * sim.p.spell_power
            ticks = int(D.duration(CORRUPTION) / 3)
            sim.hit('Corrupt Communion (Corruption)', tick * ticks, 'shadow', 'dot', targets=CORRUPT_NEW_TARGETS)

    def reclaim(victim_linked=True):
        """Reclaim (tank_runes.cpp:595-621), once every 2 sec."""
        if sim.t - st['reclaim_at'] < RECLAIM_EVERY - 1e-9:
            return
        st['reclaim_at'] = sim.t
        if pick(1, 'Rending Communion'):        # on the Hero's Rend target (kept up)
            court_strike(sim, 'Rending Communion', ap * RENDING_AP, 'physical')
        if pick(1, 'Earthbound Blood') and sim.t - st['earthbound_at'] >= EARTHBOUND_EVERY - 1e-9:
            st['earthbound_at'] = sim.t
            tank.shield('Earthbound Blood', pct(EARTHBOUND_PCT) * RUNE_SHIELD, COMMUNION_WARD_SEC)
        others = max(0, linked() - 1)
        feast = pick(1, 'Crimson Feast')
        share = min((FEAST_PCT if feast else RECLAIM_PCT) + RECLAIM_PER_LINK * others,
                    FEAST_CAP if feast else RECLAIM_CAP)
        # rework: Blood Strike's flat heal (1.5% + 0.15% a link) goes; the leech heals instead
        court_strike(sim, 'Communion Pulse', ap * PULSE_NEW_AP, 'shadow', targets=others)
        if pick(1, 'Shared Weakness') and others:
            tank.reduce('Shared Weakness', SHARED_WEAKNESS_LESS * others / n, WEAKNESS_SEC, 'magic')

    def blood_strike(sim):
        base = 0.4 * (sim.normalized() + D.effect(BLOOD_STRIKE, 0))     # 40% of a normalized strike + 295
        sim.hit('Blood Strike', base, 'physical', 'melee')
        if not rune or not linked():
            return
        court_strike(sim, 'Crimson Strike', ap * (LONG_VEINS_STRIKE_AP if pick(0, 'Long Veins') else CRIMSON_STRIKE_AP),
                    'shadow')
        if pick(1, 'Arterial Echo'):            # fresh: the last ran out (Blood Strike every 5 sec, 4 sec dot)
            court_strike(sim, 'Arterial Echo', ap * ARTERIAL_AP, 'shadow')
        reclaim()

    def mangle(sim):
        sim.hit('Mangle (Bear)', 1.15 * (sim.weapon() + D.effect(MANGLE, 0)) * FERAL, 'physical', 'melee')
        if linked():
            reclaim()                           # Thorned Communion (TankAbility, :1020-1021)

    def recall(sim):
        """Sanguine Recall (tank_runes.cpp:648-665)."""
        links = linked()
        blood = pick(2, 'Blood for Blood')
        court_strike(sim, 'Sanguine Recall', ap * (BLOOD_FOR_BLOOD_AP if blood else RECALL_AP), 'shadow', targets=links)
        throne = pick(2, 'Coagulated Throne')
        share = min((THRONE_ABSORB if throne else RECALL_ABSORB) + RECALL_PER_LINK * (links - 1),
                    THRONE_CAP if throne else RECALL_CAP)
        tank.shield('Sanguine Ward', pct(share) * RUNE_SHIELD, RECALL_SEC)
        if blood:
            tank.heal('Blood Reclamation (Blood for Blood)', pct(BLOOD_FOR_BLOOD_HEAL) * RUNE_HEALING)
        if pick(2, 'Rapid Recall'):
            sim.reduce_cooldown('Sanguine Recall', RAPID_RECALL_CUT)

    def death_strike(sim):
        sim.hit('Death Strike', 0.75 * (sim.normalized() + D.effect(DEATH_STRIKE, 0)), 'physical', 'melee')
        tank.heal('Death Strike', pct(DEATH_STRIKE_PCT * DISEASES))

    def diseases(sim):
        sim.hit('Icy Touch', D.effect(ICY_TOUCH, 0) + 0.1 * ap, 'frost', 'spell')
        st['diseased_until'] = sim.t + DISEASE_SEC

    def death_coil(sim):
        sim.hit('Death Coil', D.effect(DEATH_COIL, 0) + 0.15 * ap, 'shadow', 'spell')
        if linked() and sim.t - st['deaths_at'] >= DEATHS_RECALL_EVERY - 1e-9:
            st['deaths_at'] = sim.t
            sim.reduce_cooldown('Sanguine Recall', DEATHS_RECALL_CUT)

    def holy_shock(sim):
        if linked() and sim.t - st['holy_at'] >= HOLY_COMMUNION_EVERY - 1e-9:
            st['holy_at'] = sim.t
            tank.shield('Holy Communion', pct(HOLY_COMMUNION_PCT) * RUNE_SHIELD, COMMUNION_WARD_SEC)

    def rotation(sim):
        if rune and sim.ready('Blood Boil'):
            return lambda: sim.use('Blood Boil', blood_boil, cooldown=BOIL_COOLDOWN)
        if rune and linked() and sim.ready('Sanguine Recall'):
            return lambda: sim.use('Sanguine Recall', recall, cooldown=RECALL_COOLDOWN, gcd=0)
        if sim.state.get('diseased_until', 0) <= sim.t and sim.has('frost_unholy', 1):
            sim.spend('frost_unholy', 1)
            return lambda: sim.use('Icy Touch / Plague Strike', diseases, gcd=2 * engine.GCD)
        if not rune and sim.has('frost_unholy', 1):
            sim.spend('frost_unholy', 1)
            return lambda: sim.use('Death Strike', death_strike)
        if sim.has('blood', 1):
            sim.spend('blood', 1)
            if not rune and n > 1:
                st['boil_turn'] = not st['boil_turn']
                if st['boil_turn']:
                    return lambda: sim.use('Blood Boil', blood_boil)
            return lambda: sim.use('Blood Strike', blood_strike)
        if bear and sim.ready('Mangle (Bear)'):
            return lambda: sim.use('Mangle (Bear)', mangle, cooldown=D.cooldown(MANGLE))
        if pick(2, "Death's Recall") and sim.t - st['deaths_at'] >= DEATHS_RECALL_EVERY and linked():
            return lambda: sim.use('Death Coil', death_coil)
        if pick(2, 'Holy Communion') and not bear and linked() and sim.ready('Holy Shock') \
                and sim.t - st['holy_at'] >= HOLY_COMMUNION_EVERY:
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(D.rank_at(20473)))
        if pick(1, 'Rending Communion') and sim.ready('Rend'):
            return lambda: sim.use('Rend', None, cooldown=D.duration(REND))
        if pick(1, 'Earthbound Blood') and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', None, cooldown=60.0)      # recast as its charges run out
        return None

    sim.start_autos()
    sim.run(rotation)
