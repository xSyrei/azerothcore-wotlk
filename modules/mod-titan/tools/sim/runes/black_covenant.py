"""Rune of the Black Covenant (48), tank: src/tank_runes.cpp Bind, Pact, CovenantArmor, Lash, SiphonTick,
Intercession, BloodIntercession, TankAbility, TakenShare (constants at tank_runes.cpp:253-283); patch_runes.py
91521 Covenant Armor (15% more maximum health, 6% less damage taken), 91540 Dark Intercession; the Tank Foundation
(no NPC crits: tank_runes.cpp:1375-1385, patch_runes.py 91543).

The Hero tanks as a Warlock: Bind: Voidwalker (2 sec cast) as the pull begins, Curse of Weakness on every enemy (the
rune: a cursed enemy deals the Hero 6% less physical damage, TakenShare :1336-1337), Dark Intercession (taught in
Shadow Ward's place, off the global cooldown) and Soul Siphon (3 sec channel, 15 sec, in Drain Life's place) on
cooldown, Covenant Lash (instant, in Searing Pain's place) between. The baseline: Summon Voidwalker, the curses, Shadow
Ward on cooldown (875 and 80.68% of spell power, spell_warlock.cpp spell_warl_shadow_ward, Shadow damage only), Drain
Life every 15 sec (5 sec channel, healing what it drains: 71 and 14.3% of spell power a tick) and Searing Pain.

Covenant Armor: 50% more of the Hero's armor (the sheet's 15924 taken as the armor before percentages): 23886 is
past the 75% armor cap against a level 60 attacker (Unit::CalcArmorReducedDamage: 15924 armor is 73.0%), so it is
worth 7.3% less physical damage and Voidforged Plate's 2500 more armor nothing. Its 15% more maximum health raises
every share of maximum health the rune heals or absorbs (the incoming stays 5% of the unbound health); the bigger
health pool itself (more effective health, no less damage) is not scored.

Tank model: see red_communion.py (the same block). Shadow is taken as half the magic incoming (Shadow Ward's).

Approximations: the pack all within 6 yards of the Lash's victim (Intercession's cleave hits 4 more; Legion's
Rebuke 7: 4 with a pack of 5); Earthen Pact's Earth Shield heals the Hero at least every 8 sec; mana never short
(Hungry Covenant's mana worth nothing here). The options' abilities (Blood Strike, Blood Boil on Blood runes, Earth
Shield, Judgement, Corruption, Icy Touch for Frost Fever) cost their global cooldowns; their own effects are left
out of both runs. The kit's damage rough (threat context only).
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 48, 'Black Covenant', 'tank', 'dixecups'
# Catalog.lua (Rune of the Black Covenant), the enum CovenantModifier (tank_runes.cpp:188-194).
SLOTS = [
    ['Abyssal Plate', 'Nether Insulation', 'Hungry Covenant', 'Blood Pact', 'Earthen Pact'],
    ['Deep Extraction', 'Siphoning Ward', 'Unfettered Drain', 'Corrupted Drain', 'Frostbound Siphon'],
    ["Guardian Manifest", "Legion's Rebuke", 'Frequent Petition', 'Judgment of the Void', 'Blood Intercession'],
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

SHADOW_SHARE = (1.0 - PHYSICAL_SHARE) / 2
ARMOR_SHARE, VOIDFORGED_ARMOR = 0.5, 2500               # tank_runes.cpp:257, :260 (full at 60, :266)
HEALTH_MORE, COVENANT_LESS = 0.15, 0.06                 # patch_runes.py 91521 (15, -6)
INSULATION_PCT = 8                                      # :254
LASH_SP, LASH_CLEAVE, REBUKE_CLEAVE = 1.0, 0.5, 0.75    # :261
LASH_CLEAVE_TARGETS, REBUKE_TARGETS = 4, 7              # :262
SIPHON_SP, SIPHON_HEAL, DEEP_HEAL = 0.25, 1.5, 2.5      # :265
SIPHON_COOLDOWN, SIPHON_SEC, SIPHON_TICKS = 15.0, 3.0, 3    # patch_runes.py 91525 (15000, 3 sec, 1 sec ticks)
INTERCESSION_PCT, MANIFEST_PCT, INTERCESSION_SEC = 15, 22, 6.0  # :267
INTERCESSION_COOLDOWN = 30.0                            # patch_runes.py 91529 (30000)
PETITION_CUT, PETITION_HEAL = 6.0, 2.0                  # :268-269
CURSE_LESS = 0.06                                       # :270 (0.94 kept)
BLOOD_PACT_PCT, EARTHEN_PACT_PCT, SIPHON_WARD_PCT, SIPHON_WARD_CAP = 2.0, 1.0, 1.0, 3.0  # :277
PACT_SEC, SIPHON_WARD_SEC = 4.0, 3.0                    # :278
PACT_EVERY, VOID_JUDGMENT_EVERY, BLOOD_INTERCESSION_EVERY = 8.0, 6.0, 8.0               # :279
UNFETTERED_SP = 0.3                                     # :280
CORRUPTED_DRAIN, FROSTBOUND_SP, FROSTBOUND_HEAL = 1.15, 0.1, 0.25                       # :281
BLOOD_INTERCESSION_CUT = 2.0                            # :282
VOID_JUDGMENT_SP, BLOOD_INTERCESSION_PCT = 0.25, 1.0    # :283
SHADOW_WARD_SP = 0.8068                                 # spell_warlock.cpp spell_warl_shadow_ward
RUNE_BACK = 10.0
# ---- the rework (rune-rework/48_BlackCovenant.md) ----
CORE_PLATE_ARMOR = 2500         # Voidforged Plate's 2500 armor (at 60) now in Covenant Armor itself
OVERCAP_PER_1000, OVERCAP_MOST = 0.8, 10.0      # armor past the 75% cap: 0.8% less physical a 1,000, 10% at most
ABYSSAL_PER_1000, ABYSSAL_MOST = 1.6, 18.0      # Abyssal Plate: 1.6% a 1,000, 18% at most
INSULATION_NEW_PCT = 18                         # Nether Insulation: 8% -> 18% less magic damage
HUNGRY_HEAL_PCT, HUNGRY_EVERY = 0.5, 2.0        # Hungry Covenant: Lash also heals 0.5%, 2 sec apart
SIPHON_NEW_SP, SIPHON_NEW_HEAL, DEEP_NEW_HEAL = 0.45, 1.25, 2.25   # Soul Siphon: 45% of spell power, 1.25% a tick
HOLLOW_LESS, HOLLOW_SEC = 0.16, 15.0            # Soul Siphon's victim Hollowed: deals the Hero 16% less, 15 sec
UNFETTERED_HOLLOW_LESS = 0.20                   # Unfettered Drain: Hollowed 20%
CORRUPTED_HEAL = 0.5                            # Corrupted Drain: 0.5% more healed a tick
LASH_SP = 0.8                   # Covenant Lash: 100% -> 80% of spell power (the damage line)
COVENANT_NEW_LESS = 0.0         # Covenant Armor: its flat 6% less damage taken goes (armor past the cap instead)

SEARING_PAIN, DRAIN_LIFE, SHADOW_WARD = D.rank_at(5676), D.rank_at(689), D.rank_at(6229)
BLOOD_STRIKE, BLOOD_BOIL, JUDGEMENT = D.rank_at(45902), D.rank_at(48721), D.rank_at(20271)


def armor_kept(sim, armor):
    """Physical damage taken after armor (Unit::CalcArmorReducedDamage, a level 60 attacker; 75% at most)."""
    level = sim.p.level
    level = level + 4.5 * (level - 59) if level > 59 else level
    return 1.0 - min(0.75, armor / (armor + 85.0 * level + 400.0))


def cap_armor(sim):
    """The armor that reaches the 75% cap against a level 60 attacker."""
    level = sim.p.level
    level = level + 4.5 * (level - 59) if level > 59 else level
    return 3.0 * (85.0 * level + 400.0)


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    ap, sp = sim.p.attack_power, sim.p.spell_power
    n = sim.target.count
    st = sim.state
    st.update(bound=False, cursed=0, pact_at=-1e9, judgment_at=-1e9, blood_at=-1e9)
    sim.resource('blood', 2, 2, 2 / RUNE_BACK)
    health = tank.hp * (1.0 + HEALTH_MORE) if rune else tank.hp

    def pct(p):                                 # of the Hero's (bound) maximum health
        return health * p / 100.0

    def bind(sim):
        st['bound'] = True
        tank.reduce('Tank Foundation', FOUNDATION, sim.duration + 1)
        tank.reduce('Covenant Armor', COVENANT_NEW_LESS, sim.duration + 1)
        armor = sim.p.armor * (1 + ARMOR_SHARE) + CORE_PLATE_ARMOR
        tank.reduce('Covenant Armor (armor)', 1.0 - armor_kept(sim, armor) / armor_kept(sim, sim.p.armor),
                    sim.duration + 1, 'physical')
        over = max(0.0, armor - cap_armor(sim)) / 1000.0     # armor past the cap: TakenShare, before armor
        per, most = (ABYSSAL_PER_1000, ABYSSAL_MOST) if pick(0, 'Abyssal Plate') else (OVERCAP_PER_1000, OVERCAP_MOST)
        st['overcap'] = min(most, over * per)
        tank.reduce('Covenant Armor (past the cap)', st['overcap'] / 100.0, sim.duration + 1, 'physical')
        if pick(0, 'Nether Insulation'):
            tank.reduce('Nether Insulation', INSULATION_NEW_PCT / 100.0, sim.duration + 1, 'magic')

    def curse(sim):
        st['cursed'] += 1
        if rune:                                # TakenShare: a cursed attacker's physical damage
            tank.reduce('Curse of Weakness', CURSE_LESS * st['cursed'] / n, sim.duration + 1, 'physical')

    def interceding():
        return sim.t < st.get('intercession_until', -1)

    def lash(sim):
        damage = sp * LASH_SP
        rune_strike(sim, 'Covenant Lash', damage, 'shadow')
        if pick(0, 'Hungry Covenant') and sim.t - st.get('hungry_at', -1e9) >= HUNGRY_EVERY - 1e-9:
            st['hungry_at'] = sim.t
            tank.heal('Hungry Covenant', pct(HUNGRY_HEAL_PCT) * RUNE_HEALING)
        if interceding():
            rebuke = pick(2, "Legion's Rebuke")
            more = min(n - 1, REBUKE_TARGETS if rebuke else LASH_CLEAVE_TARGETS)
            rune_strike(sim, 'Covenant Lash (cleave)', damage * (REBUKE_CLEAVE if rebuke else LASH_CLEAVE), 'shadow',
                        targets=more)

    def siphon_tick(sim):
        """SiphonTick (tank_runes.cpp:1236-1277)."""
        damage = sp * SIPHON_NEW_SP
        if pick(1, 'Corrupted Drain'):          # their Corruption kept on the victim
            damage *= CORRUPTED_DRAIN
        rune_strike(sim, 'Soul Siphon', damage, 'shadow')
        heal = DEEP_NEW_HEAL if pick(1, 'Deep Extraction') else SIPHON_NEW_HEAL
        if pick(1, 'Corrupted Drain'):
            heal += CORRUPTED_HEAL
        hollow = UNFETTERED_HOLLOW_LESS if pick(1, 'Unfettered Drain') else HOLLOW_LESS
        tank.reduce('Hollowed (Soul Siphon)', hollow / n, HOLLOW_SEC)       # the drained one: a share of the pack
        if pick(1, 'Frostbound Siphon'):        # their Frost Fever kept on the victim
            rune_strike(sim, 'Frostbound Siphon', sp * FROSTBOUND_SP, 'frost')
            heal += FROSTBOUND_HEAL
        tank.heal('Soul Siphon', pct(heal) * RUNE_HEALING)
        if pick(1, 'Siphoning Ward'):
            # What is left (the aura's amount, tripled) taken back before rune power, added to a fresh 1% before
            # the cap (SiphonTick, as Shield's keepLarger).
            ward = min(pct(SIPHON_WARD_PCT) + tank.left('Siphoning Ward') / RUNE_SHIELD, pct(SIPHON_WARD_CAP))
            tank.shield('Siphoning Ward', ward * RUNE_SHIELD, SIPHON_WARD_SEC)

    def intercession(sim):
        st['intercession_until'] = sim.t + INTERCESSION_SEC
        tank.reduce('Dark Intercession', (MANIFEST_PCT if pick(2, 'Guardian Manifest') else INTERCESSION_PCT) / 100.0,
                    INTERCESSION_SEC)
        if pick(2, 'Frequent Petition'):
            sim.reduce_cooldown('Dark Intercession', PETITION_CUT)
            tank.heal('Blood Reclamation (Frequent Petition)', pct(PETITION_HEAL) * RUNE_HEALING)

    def pact(source, share):
        if sim.t - st['pact_at'] >= PACT_EVERY - 1e-9:
            st['pact_at'] = sim.t
            tank.shield(source, pct(share) * RUNE_SHIELD, PACT_SEC)

    def blood_strike(sim):
        sim.hit('Blood Strike', 0.4 * (sim.normalized() + D.effect(BLOOD_STRIKE, 0)), 'physical', 'melee')
        pact('Blood Pact', BLOOD_PACT_PCT)

    def blood_boil(sim):
        sim.hit('Blood Boil', D.effect(BLOOD_BOIL, 0) + D.coefficient(BLOOD_BOIL, 'ap') * ap, 'shadow', 'spell',
                targets=n)
        if sim.t - st['blood_at'] >= BLOOD_INTERCESSION_EVERY - 1e-9:
            st['blood_at'] = sim.t
            sim.reduce_cooldown('Dark Intercession', BLOOD_INTERCESSION_CUT)
            tank.shield('Blood Intercession', pct(BLOOD_INTERCESSION_PCT) * RUNE_SHIELD, PACT_SEC)

    def judgement(sim):
        sim.hit('Judgement', 0.2 * ap + 0.32 * sp, 'holy', 'spell')
        if interceding() and sim.t - st['judgment_at'] >= VOID_JUDGMENT_EVERY - 1e-9:
            st['judgment_at'] = sim.t
            rune_strike(sim, 'Judgment of the Void', sp * VOID_JUDGMENT_SP, 'shadow')

    def earth_pact_tick(sim):
        if st['bound'] and pick(0, 'Earthen Pact'):     # their Earth Shield's heal on them (see above)
            pact('Earthen Pact', EARTHEN_PACT_PCT)

    sim.every(0.5, earth_pact_tick, first=0.0)

    # ---- the baseline's kit ----
    def shadow_ward(sim):
        tank.shield('Shadow Ward', D.effect(SHADOW_WARD, 0) + SHADOW_WARD_SP * sp, D.duration(SHADOW_WARD),
                    share=SHADOW_SHARE)

    def drain_tick(sim):
        tick = D.effect(DRAIN_LIFE, 0) + D.coefficient(DRAIN_LIFE, 'dot') * sp
        sim.hit('Drain Life', tick, 'shadow', 'dot')
        tank.heal('Drain Life', tick)

    def searing(sim):
        sim.hit('Searing Pain', D.effect(SEARING_PAIN, 0) + D.coefficient(SEARING_PAIN) * sp, 'fire', 'spell')

    def rotation(sim):
        if not st.get('summoned'):
            st['summoned'] = True
            if rune:
                return lambda: sim.use('Bind: Voidwalker', bind, cast=2.0, cooldown=10.0)
            return lambda: sim.use('Summon Voidwalker', None, cast=D.cast_time(D.rank_at(697)))
        if st['cursed'] < n:
            return lambda: sim.use('Curse of Weakness', curse)
        if not rune:
            if sim.ready('Shadow Ward'):
                return lambda: sim.use('Shadow Ward', shadow_ward, cooldown=D.cooldown(SHADOW_WARD))
            if sim.ready('Drain Life'):
                sim.start_cooldown('Drain Life', SIPHON_COOLDOWN)
                return lambda: sim.channel('Drain Life', D.duration(DRAIN_LIFE), 5, drain_tick)
            return lambda: sim.use('Searing Pain', searing, cast=D.cast_time(SEARING_PAIN))
        if sim.ready('Dark Intercession'):
            return lambda: sim.use('Dark Intercession', intercession, cooldown=INTERCESSION_COOLDOWN, gcd=0)
        if sim.ready('Soul Siphon'):
            return lambda: sim.channel('Soul Siphon', SIPHON_SEC, SIPHON_TICKS, siphon_tick, cooldown=SIPHON_COOLDOWN)
        if pick(0, 'Blood Pact') and sim.t - st['pact_at'] >= PACT_EVERY and sim.has('blood', 1):
            sim.spend('blood', 1)
            return lambda: sim.use('Blood Strike', blood_strike)
        if pick(2, 'Blood Intercession') and sim.t - st['blood_at'] >= BLOOD_INTERCESSION_EVERY \
                and sim.has('blood', 1):
            sim.spend('blood', 1)
            return lambda: sim.use('Blood Boil', blood_boil)
        if pick(2, 'Judgment of the Void') and interceding() and sim.ready('Judgement'):
            return lambda: sim.use('Judgement', judgement, cooldown=D.cooldown(JUDGEMENT))
        if pick(0, 'Earthen Pact') and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', None, cooldown=60.0)
        if pick(1, 'Corrupted Drain') and sim.ready('Corruption'):
            return lambda: sim.use('Corruption', None, cooldown=D.duration(D.rank_at(172)))
        if pick(1, 'Frostbound Siphon') and sim.ready('Icy Touch'):
            return lambda: sim.use('Icy Touch', None, cooldown=15.0)
        return lambda: sim.use('Covenant Lash', lash)

    sim.start_autos()
    sim.run(rotation)
