"""Rune of the Black Covenant (48), tank: src/tank_runes.cpp Bind, Pact, CovenantArmor, Lash, SiphonTick,
Intercession, BloodIntercession, TankAbility, TakenShare (constants at tank_runes.cpp:253-283); patch_runes.py
91521 Covenant Armor (15% more maximum health, 6% less damage taken), 91540 Dark Intercession; the Tank Foundation
(no NPC crits: tank_runes.cpp:1375-1385, patch_runes.py 91543).

The Hero tanks as a Warlock: Bind: Voidwalker (2 sec cast) as the pull begins, Dark Intercession (taught in Shadow
Ward's place, off the global cooldown) and Soul Siphon (3 sec channel, 15 sec, in Drain Life's place) on cooldown,
Covenant Lash (instant, in Searing Pain's place) between; Covenant Lash scars its victim (it deals the Hero 6% less
for 8 sec, TakenShare), and the Hero keeps lashing the one they siphon (Hollowed, scarred). The baseline: Summon
Voidwalker, the curses, Shadow Ward on cooldown (875 and 80.68% of spell power, spell_warlock.cpp
spell_warl_shadow_ward, Shadow damage only), Drain Life every 15 sec (5 sec channel, healing what it drains: 71 and
14.3% of spell power a tick) and Searing Pain.

Covenant Armor: 50% more of the Hero's armor (the sheet's 15924 taken as the armor before percentages): 23886 is
past the 75% armor cap against a level 60 attacker (Unit::CalcArmorReducedDamage: 15924 armor is 73.0%), so it is
worth 7.3% less physical damage and Voidforged Plate's 2500 more armor nothing. Its 15% more maximum health raises
every share of maximum health the rune heals or absorbs (the incoming stays 5% of the unbound health); the bigger
health pool itself (more effective health, no less damage) is not scored.

Tank model: see red_communion.py (the same block). Shadow is taken as half the magic incoming (Shadow Ward's).

Approximations: the pack all within 6 yards of the Lash's victim (the cleave hits every other enemy); mana never
short (Hungry Covenant's mana worth nothing here); every enemy strikes the Hero in melee every 2 sec (Ablative Void
full from the first seconds, Void Rebuke on each of them every 2 sec in Intercession); health falls evenly over the
fight (Void Shell from its second half, 45 sec apart). The kit's damage rough (threat context only).
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 48, 'Black Covenant', 'tank', 'dixecups'
# Catalog.lua (Rune of the Black Covenant), the enum CovenantModifier (tank_runes.cpp:188-194).
SLOTS = [
    ['Abyssal Plate', 'Nether Insulation', 'Void Rebuke'],
    ['Hollow Hunger', 'Unfettered Drain', 'Guardian Manifest'],
    ['Frequent Petition', "Petitioner's Lash", 'Hungry Covenant'],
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


def rune_strike(sim, source, amount, school, targets=1):
    """A rune strike (tank_runes.cpp Strike: always hits, ignores caster modifiers, rune power doubles it)."""
    if targets > 0:
        sim.hit(source, amount, school, 'spell', targets=targets, rune=True, landed=1.0)
# -----------------------------------------------------------------------------------------------------------------

SHADOW_SHARE = (1.0 - PHYSICAL_SHARE) / 2
ARMOR_SHARE, VOIDFORGED_ARMOR = 0.5, 2500               # tank_runes.cpp:257, :260 (full at 60, :266)
HEALTH_MORE, COVENANT_LESS = 0.15, 0.06                 # patch_runes.py 91521 (15, -6)
INSULATION_PCT = 8                                      # :254
LASH_CLEAVE, REBUKE_CLEAVE = 0.5, 0.75                  # tank_runes.cpp LASH_CLEAVE, REBUKE_CLEAVE (uncapped)
SIPHON_SP, SIPHON_HEAL, DEEP_HEAL = 0.25, 1.5, 2.5      # :265
SIPHON_COOLDOWN, SIPHON_SEC, SIPHON_TICKS = 15.0, 3.0, 3    # patch_runes.py 91525 (15000, 3 sec, 1 sec ticks)
INTERCESSION_PCT, MANIFEST_PCT, INTERCESSION_SEC = 15, 32, 6.0  # :267
INTERCESSION_COOLDOWN = 30.0                            # patch_runes.py 91529 (30000)
PETITION_CUT, PETITION_HEAL = 6.0, 2.0                  # :268-269
SCAR_LESS, SCAR_SEC = 0.06, 8.0                         # SCAR_SHARE, SCAR_MS
SIPHON_WARD_PCT, SIPHON_WARD_CAP, SIPHON_WARD_SEC = 1.0, 3.0, 3.0
VOID_SHELL_BELOW, VOID_SHELL_PCT, VOID_SHELL_SEC, VOID_SHELL_EVERY = 0.5, 5.0, 6.0, 45.0
ABLATIVE_ARMOR, ABLATIVE_STACKS = 50, 10                # patch_runes.py 96210 (50 a stack), ABLATIVE_STACKS
DEEPENING_MORE, DEEPENING_HEAL = 1.15, 0.25
HOLLOW_HUNGER_CUT, HOLLOW_HUNGER_HEAL, HOLLOW_HUNGER_EVERY = 3.0, 0.25, 3.0
VOID_REBUKE_SP, VOID_REBUKE_EVERY = 0.15, 4.0
VR_SCAR = 1.0                                   # Void Rebuke: scars as Covenant Lash does
PETITIONERS_CUT, PETITIONERS_EVERY, PETITIONERS_PCT, PETITIONERS_SEC = 1.0, 4.0, 2.0 / 3.0, 4.0
SHADOW_WARD_SP = 0.8068                                 # spell_warlock.cpp spell_warl_shadow_ward
# ---- the rework (rune-rework/48_BlackCovenant.md) ----
CORE_PLATE_ARMOR = 2500         # Voidforged Plate's 2500 armor (at 60) now in Covenant Armor itself
OVERCAP_PER_1000, OVERCAP_MOST = 0.8, 10.0      # armor past the 75% cap: 0.8% less physical a 1,000, 10% at most
ABYSSAL_PER_1000, ABYSSAL_MOST = 1.4, 16.0      # Abyssal Plate: 1.4% a 1,000, 16% at most
INSULATION_NEW_PCT = 22                         # Nether Insulation: 22% less magic damage
HUNGRY_HEAL_PCT, HUNGRY_EVERY = 0.5, 2.0        # Hungry Covenant: Lash also heals 0.5%, 2 sec apart
SIPHON_NEW_SP, SIPHON_NEW_HEAL, DEEP_NEW_HEAL = 0.45, 1.25, 2.25   # Soul Siphon: 45% of spell power, 1.25% a tick
HOLLOW_LESS, HOLLOW_SEC = 0.16, 15.0            # Soul Siphon's victim Hollowed: deals the Hero 16% less, 15 sec
UNFETTERED_HOLLOW_LESS = 0.22                   # Unfettered Drain: Hollowed 22%
LASH_SP = 0.8                   # Covenant Lash: 100% -> 80% of spell power (the damage line)
COVENANT_NEW_LESS = 0.0         # Covenant Armor: its flat 6% less damage taken goes (armor past the cap instead)

SEARING_PAIN, DRAIN_LIFE, SHADOW_WARD = D.rank_at(5676), D.rank_at(689), D.rank_at(6229)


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
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    tank = Tank(sim)
    ap, sp = sim.p.attack_power, sim.p.spell_power
    n = sim.target.count
    st = sim.state
    st.update(bound=False, cursed=0, shell_at=-1e9, hunger_at=-1e9, petition_at=-1e9)
    health = tank.hp * (1.0 + HEALTH_MORE) if rune else tank.hp

    def pct(p):                                 # of the Hero's (bound) maximum health
        return health * p / 100.0

    def bind(sim):
        st['bound'] = True
        tank.reduce('Tank Foundation', FOUNDATION, sim.duration + 1)
        tank.reduce('Covenant Armor', COVENANT_NEW_LESS, sim.duration + 1)
        armor = sim.p.armor * (1 + ARMOR_SHARE) + CORE_PLATE_ARMOR
        if pick(0, 'Ablative Void'):            # full stacks under a steady beating (see above)
            armor += ABLATIVE_ARMOR * ABLATIVE_STACKS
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

    def interceding():
        return sim.t < st.get('intercession_until', -1)

    def lash(sim):
        damage = sp * LASH_SP
        rune_strike(sim, 'Covenant Lash', damage, 'shadow')
        tank.reduce('Covenant Scar', SCAR_LESS / n, SCAR_SEC)         # the scarred one: a share of the pack
        if pick(2, "Petitioner's Lash"):
            if interceding():
                tank.shield("Petitioner's Lash", pct(PETITIONERS_PCT) * RUNE_SHIELD, PETITIONERS_SEC)
            elif sim.t - st['petition_at'] >= PETITIONERS_EVERY - 1e-9:
                st['petition_at'] = sim.t
                sim.reduce_cooldown('Dark Intercession', PETITIONERS_CUT)
        if pick(1, 'Hollow Hunger') and st.get('siphoned') and sim.t - st['hunger_at'] >= HOLLOW_HUNGER_EVERY - 1e-9:
            st['hunger_at'] = sim.t                 # the Siphon's victim, Hollowed 15 sec (its cooldown)
            sim.reduce_cooldown('Soul Siphon', HOLLOW_HUNGER_CUT)
            tank.heal('Hollow Hunger', pct(HOLLOW_HUNGER_HEAL) * RUNE_HEALING)
        if pick(0, 'Hungry Covenant') and sim.t - st.get('hungry_at', -1e9) >= HUNGRY_EVERY - 1e-9:
            st['hungry_at'] = sim.t
            tank.heal('Hungry Covenant', pct(HUNGRY_HEAL_PCT) * RUNE_HEALING)
        if interceding():
            rebuke = pick(2, "Legion's Rebuke")
            more = n - 1
            rune_strike(sim, 'Covenant Lash (cleave)', damage * (REBUKE_CLEAVE if rebuke else LASH_CLEAVE), 'shadow',
                        targets=more)

    def siphon_tick(sim):
        """SiphonTick (tank_runes.cpp)."""
        st['siphoned'] = True
        tick = st['siphon_tick'] = st.get('siphon_tick', 0) % SIPHON_TICKS + 1
        damage = sp * SIPHON_NEW_SP
        heal = DEEP_NEW_HEAL if pick(1, 'Deep Extraction') else SIPHON_NEW_HEAL
        if pick(1, 'Deepening Drain'):          # each second more than the last
            damage *= DEEPENING_MORE ** (tick - 1)
            heal += DEEPENING_HEAL * (tick - 1)
        rune_strike(sim, 'Soul Siphon', damage, 'shadow')
        hollow = UNFETTERED_HOLLOW_LESS if pick(1, 'Unfettered Drain') else HOLLOW_LESS
        tank.reduce('Hollowed (Soul Siphon)', hollow / n, HOLLOW_SEC)       # the drained one: a share of the pack
        tank.heal('Soul Siphon', pct(heal) * RUNE_HEALING)
        if pick(1, 'Siphoning Ward'):
            # What is left (the aura's amount, tripled) taken back before rune power, added to a fresh 1% before
            # the cap (SiphonTick, as Shield's keepLarger).
            ward = min(pct(SIPHON_WARD_PCT) + tank.left('Siphoning Ward') / RUNE_SHIELD
                       / sim.sustain_planned('Siphoning Ward'), pct(SIPHON_WARD_CAP))
            tank.shield('Siphoning Ward', ward * RUNE_SHIELD, SIPHON_WARD_SEC)

    def intercession(sim):
        st['intercession_until'] = sim.t + INTERCESSION_SEC
        tank.reduce('Dark Intercession', (MANIFEST_PCT if pick(2, 'Guardian Manifest') else INTERCESSION_PCT) / 100.0,
                    INTERCESSION_SEC)
        if pick(2, 'Frequent Petition'):
            sim.reduce_cooldown('Dark Intercession', PETITION_CUT)
            tank.heal('Blood Reclamation (Frequent Petition)', pct(PETITION_HEAL) * RUNE_HEALING)

    def void_rebuke(sim):                       # every enemy's melee hit, 2 sec apart each (see above)
        if pick(2, 'Void Rebuke') and st['bound']:     # rework: always on, scars every attacker
            rune_strike(sim, 'Void Rebuke', sp * VOID_REBUKE_SP, 'shadow', targets=n)
            tank.reduce('Void Rebuke (scars)', SCAR_LESS * VR_SCAR * (n - 1) / n, SCAR_SEC)

    def void_shell(sim):                        # below 50% health from mid-fight (see above)
        if st['bound'] and pick(0, 'Void Shell') and sim.t >= sim.duration * VOID_SHELL_BELOW \
                and sim.t - st['shell_at'] >= VOID_SHELL_EVERY - 1e-9:
            st['shell_at'] = sim.t
            tank.shield('Void Shell', pct(VOID_SHELL_PCT) * RUNE_SHIELD, VOID_SHELL_SEC)

    sim.every(VOID_REBUKE_EVERY, void_rebuke, first=VOID_REBUKE_EVERY)
    sim.every(0.5, void_shell, first=0.0)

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
        if not rune and st['cursed'] < n:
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
        return lambda: sim.use('Covenant Lash', lash)

    sim.start_autos()
    sim.run(rotation)
