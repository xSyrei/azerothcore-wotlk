"""Rune of the Sworn Aegis (60), tank: a NEW rune (rune-rework/60_SwornAegis.md). Paladin, Protection: the bodyguard.

The Hero tanks as a Protection Paladin (level 60 kit, src/wildcard.cpp: Holy Shield and Avenger's Shield are talent
abilities from 40 and 50, Hammer of the Righteous the tank capstone at 60, Shield of Righteousness and Divine
Protection level one, Hand of Sacrifice 46, Righteous Defense 14, Sacred Shield 80 -> 59, Divine Plea 71 -> 51):
Holy Shield on cooldown (8 sec, 10 sec, 8 charges), Avenger's Shield on cooldown, Hammer of the Righteous and Shield
of Righteousness (6 sec each), Consecration (8 sec), Judgement (10 sec), Seal of Righteousness on the swings, Divine
Protection, Hand of Sacrifice (on an ally) and Righteous Defense on cooldown. The baseline: the same rotation, no
rune. As every tank module, the kit's own mitigation (Holy Shield's block, Divine Protection's 50%) is left out of
both runs: only what the rune adds is scored.

The rune (designed here; no code yet):
- The Oath: while Holy Shield is on you, OATH_SHARE of the damage each party member takes is taken by you instead.
  Scored against the tank: what the Oath moves onto you is subtracted from the tank's score (a cost), and counted
  in the party's.
- Burden: a pool, from the damage you take (after the kit's mitigation, before absorbs): BURDEN_TARGET of your
  target's, BURDEN_OTHERS of every other enemy's, and all of what you take for the party (the Oath and Hand of
  Sacrifice); at most BURDEN_MOST of your maximum health.
- Avenger's Shield releases it: STRIKE_SHARE of the Burden as Holy damage to each enemy it hits (a rune hit: x2),
  then an Aegis Ward on you of WARD_SELF of the Burden and on each party member of WARD_ALLY of it (rune shields:
  x3), for WARD_SEC, added to what is left of the last. The Burden empties.
- Hammer of the Righteous and Shield of Righteousness take AS_SOONER sec off Avenger's Shield's cooldown.
- Hand of Sacrifice: its ally's next ward is twice the size. Righteous Defense adds RD_BURDEN of your maximum health
  (plus RD_PER_ENEMY a taunted enemy). Divine Protection: the Burden gathers twice as fast while it is up.

The party (the scoring this rune adds, because the simulator scores the tank alone): 4 allies of the healer's health
(5,641), each taking PARTY_PCT of its maximum health a second, + 10% for each enemy past the first (the tank's pack
model). Kept off the party: what the Oath and Hand of Sacrifice move onto the Hero, plus what the allies' Aegis
Wards absorb. Reported in % of the Hero's maximum health a second (the tank score's unit) and as a share of the
party's incoming. Hand of Sacrifice is the kit's: its 30% counts for the party in both runs (the baseline's party
score), never against the tank.

Approximations: the pack all within reach (Avenger's Shield hits 3, Hammer of the Righteous 3, Consecration all);
every ally within 30 yards; Shield of Righteousness without block value (the sheet has none), Hammer of the
Righteous at 4x the weapon's damage a second; the assumed sheet for blocks (Echoing Thunder's: 25% block, Holy
Shield +30%, every enemy swinging every 2.0 sec); mana never short; Righteous Defense on cooldown, taunting no
enemy on a boss and one loose enemy in a pack.
"""

import data as D
import engine
import profiles

RUNE, NAME, ROLE, PROFILE = 60, 'Sworn Aegis', 'tank', 'dixecups'
SLOTS = [
    ['Heavy Oath', "Martyr's Resolve", 'Shield of Grace', 'Consecrated Burden', 'Judged Burden'],
    ['Lasting Aegis', 'Bulwark of Faith', 'Shared Aegis', 'Righteous Echo', "Avenger's Return"],
    ['Hand of the Sworn', 'Divine Guardian', 'Righteous Intercession', 'Sanctified Oath', 'Unbroken Vow'],
]

# ---- the tank model (as the tank modules') ----------------------------------------------------------------------
INCOMING = engine.TANK_INCOMING_PCT / 100.0
TICK = 0.1
RUNE_SHIELD, RUNE_HEALING = engine.RUNE_SHIELD, engine.RUNE_HEALING
PACK_GROWTH = 0.10
BLOCK, HOLY_SHIELD_BLOCK, SWING = 0.25, 0.30, 2.0

# ---- the party model (this rune's) ------------------------------------------------------------------------------
ALLIES = 4
ALLY_HEALTH = profiles.HEALER.max_health
PARTY_PCT = 0.02

# ---- the rune (tuned) -------------------------------------------------------------------------------------------
OATH_SHARE = 0.10
BURDEN_TARGET, BURDEN_OTHERS, BURDEN_MOST = 0.25, 0.03, 1.00
STRIKE_SHARE = 0.10
WARD_SELF, WARD_ALLY, WARD_SEC = 0.50, 0.025, 15.0
AS_SOONER = 3.0
RD_BURDEN, RD_PER_ENEMY = 0.03, 0.01
# options
HEAVY_OATH, HEAVY_BURDEN = 0.15, 1.25   # Heavy Oath: the Oath's share; the Burden gathers 125% of it
MARTYR_TARGET = 0.33                    # Burden from the target
GRACE_PER_BLOCK = 0.005                 # a block's Burden (of maximum health)
CONSECRATED_PER_ENEMY, CONSECRATED_MOST = 0.0025, 0.01      # a tick
JUDGED_BURDEN = 0.05                    # Judged Burden: Judgement adds 5% of maximum health
LASTING_SEC, LASTING_MORE = 22.0, 1.05        # Lasting Aegis: 22 sec, 5% more
BULWARK_SELF, BULWARK_ALLY = 0.535, 0.0125   # Bulwark of Faith: yours 7% larger, the party's half
SHARED_SELF, SHARED_ALLY = 0.50, 0.05         # Shared Aegis: the party's twice as large
ECHO_ADD = 0.015                        # Hammer of the Righteous: to each ward holding (of maximum health)
RETURN_TARGETS, RETURN_STRIKE = 1000, 1.6  # Avenger's Return: 2 more enemies, its strike 60% more
SWORN_CD, SWORN_MORE = 60.0, 1.5        # Hand of the Sworn: 60 sec; the Burden gathers 50% more meanwhile
GUARDIAN_CD, GUARDIAN_ALLY, GUARDIAN_MORE = 60.0, 0.05, 3.0   # Divine Guardian: 60 sec shorter; allies' wards
# 5% of your health; the Burden gathers three times as fast in it
INTERCESSION_BURDEN, INTERCESSION_LESS = 0.05, 0.06   # Righteous Intercession: 5% (not 3%); the target
# deals you 6% less for 6 sec
SANCTIFIED_LESS = 0.35                  # Sanctified Oath: the Oath's damage reaches you 35% lower
VOW_HEAL = 0.03                         # Unbroken Vow: your ward used up: 3% (x3)

HOLY_SHIELD, AVENGERS_SHIELD, HOTR = D.rank_at(20925), D.rank_at(31935), D.rank_at(53595)
SOR, CONSECRATION, JUDGEMENT = 53600, D.rank_at(26573), 54158
DIVINE_PROTECTION, HAND_OF_SACRIFICE, RIGHTEOUS_DEFENSE = 498, 6940, 31789


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p = sim.p
    hp, ap, sp = p.max_health, p.attack_power, p.spell_power
    n = sim.target.count
    grow = 1.0 + PACK_GROWTH * (n - 1)
    st = sim.state
    st.update(burden=0.0, ward=0.0, ward_until=-1e9, ally_ward=0.0, ally_until=-1e9, holy_until=-1e9, charges=0,
              dp_until=-1e9, hos_until=-1e9, sworn=False, intercession_until=-1e9, party_in=0.0, moved=0.0,
              ally_absorbed=0.0, oath_taken=0.0, ward_self_absorbed=0.0)
    oath_share = HEAVY_OATH if pick(0, 'Heavy Oath') else OATH_SHARE
    target_share = MARTYR_TARGET if pick(0, "Martyr's Resolve") else BURDEN_TARGET
    self_share, ally_share = WARD_SELF, WARD_ALLY
    if pick(1, 'Bulwark of Faith'):
        self_share, ally_share = BULWARK_SELF, BULWARK_ALLY
    if pick(1, 'Shared Aegis'):
        self_share, ally_share = SHARED_SELF, SHARED_ALLY
    ward_sec = LASTING_SEC if pick(1, 'Lasting Aegis') else WARD_SEC
    ward_more = LASTING_MORE if pick(1, 'Lasting Aegis') else 1.0
    crit = 1.0 + p.melee_crit * (engine.MELEE_CRIT_MULT - 1.0)

    def add_burden(amount):
        if rune and amount > 0:
            if sim.t < st['dp_until']:
                amount *= GUARDIAN_MORE if pick(2, 'Divine Guardian') else 2.0
            if pick(2, 'Hand of the Sworn') and sim.t < st['hos_until']:
                amount *= SWORN_MORE
            st['burden'] = min(hp * BURDEN_MOST, st['burden'] + amount)

    def tick(sim):
        t = sim.t
        # the party
        party = ALLIES * ALLY_HEALTH * PARTY_PCT * grow * TICK
        st['party_in'] += party
        hos = ALLY_HEALTH * PARTY_PCT * grow * TICK * 0.30 if t < st['hos_until'] else 0.0
        oath = (party - hos) * oath_share if rune and t < st['holy_until'] else 0.0
        st['moved'] += hos + oath
        left = party - hos - oath
        if rune and st['ally_ward'] > 0 and t < st['ally_until']:
            used = min(st['ally_ward'], left)
            st['ally_ward'] -= used
            st['ally_absorbed'] += used
        oath_in = oath * (1.0 - SANCTIFIED_LESS if pick(2, 'Sanctified Oath') else 1.0)
        # the Hero: the enemies' (scored reductions: Righteous Intercession) and what is taken for the party
        raw = INCOMING * grow * hp * TICK
        if t < st['intercession_until']:
            sim.reduce('Righteous Intercession', INTERCESSION_LESS * grow * min(1.0, 1.0 / n), TICK)
            raw *= 1.0 - INTERCESSION_LESS * min(1.0, 1.0 / n)
        if rune:
            st['oath_taken'] += oath_in
            add_burden(raw / n * target_share + raw * (n - 1) / n * BURDEN_OTHERS)
            add_burden(oath * (HEAVY_BURDEN if pick(0, 'Heavy Oath') else 1.0) + hos)   # all of it, before Sanctified
        damage = raw + oath_in + hos
        if rune and st['ward'] > 0:
            if t < st['ward_until']:
                used = min(st['ward'], damage)
                st['ward'] -= used
                sim.shield('Aegis Ward', used)
                if st['ward'] <= 1e-6 and pick(2, 'Unbroken Vow'):
                    sim.heal('Unbroken Vow', hp * VOW_HEAL * RUNE_HEALING, modifiers=False, can_crit=False)
            else:
                st['ward'] = 0.0

    sim.every(TICK, tick)

    def block_tick(sim):                        # Holy Shield's blocks (8 charges a Holy Shield)
        if sim.t >= st['holy_until'] or st['charges'] <= 0:
            return
        blocks = min(st['charges'], n / SWING * (BLOCK + HOLY_SHIELD_BLOCK) * 0.5)
        st['charges'] -= blocks
        sim.hit('Holy Shield', D.effect(HOLY_SHIELD, 1) * blocks + (0.09 * sp + 0.056 * ap) * blocks, 'holy',
                'spell')
        if pick(0, 'Shield of Grace'):
            add_burden(hp * GRACE_PER_BLOCK * blocks)

    sim.every(0.5, block_tick, first=0.5)

    def holy_shield(sim):
        st['holy_until'] = sim.t + D.duration(HOLY_SHIELD)
        st['charges'] = 8

    def avengers_shield(sim):
        targets = min(n, 3 + (RETURN_TARGETS if pick(1, "Avenger's Return") else 0))
        base = D.effect(AVENGERS_SHIELD, 0) + 0.07 * sp + 0.07 * ap
        sim.hit("Avenger's Shield", base, 'holy', 'spell', targets=min(n, 3))
        if not rune:
            return
        burden = st['burden']
        strike = burden * STRIKE_SHARE * (RETURN_STRIKE if pick(1, "Avenger's Return") else 1.0)
        sim.hit('Aegis Strike', strike, 'holy', 'spell', targets=targets, rune=True, landed=1.0, can_crit=False)
        st['ward'] = (st['ward'] if sim.t < st['ward_until'] else 0.0) + burden * self_share * ward_more * RUNE_SHIELD
        st['ward_until'] = sim.t + ward_sec
        ally = burden * ally_share * ward_more * RUNE_SHIELD * ALLIES
        if st['sworn']:
            ally += burden * ally_share * ward_more * RUNE_SHIELD      # the Sacrificed ally's: twice
            st['sworn'] = False
        st['ally_ward'] = (st['ally_ward'] if sim.t < st['ally_until'] else 0.0) + ally
        st['ally_until'] = sim.t + ward_sec
        st['burden'] = 0.0

    def sooner():
        if rune:
            sim.reduce_cooldown("Avenger's Shield", AS_SOONER)

    def hotr(sim):
        weapon_dps = sim.weapon() / p.weapon[2]
        sim.hit('Hammer of the Righteous', 4 * weapon_dps, 'holy', 'melee', targets=min(n, 3))
        sooner()
        if pick(1, 'Righteous Echo'):
            if sim.t < st['ward_until'] and st['ward'] > 0:
                st['ward'] += hp * ECHO_ADD * RUNE_SHIELD
            if sim.t < st['ally_until'] and st['ally_ward'] > 0:
                st['ally_ward'] += hp * ECHO_ADD * RUNE_SHIELD * ALLIES

    def sor(sim):
        sim.hit('Shield of Righteousness', D.effect(SOR, 0), 'holy', 'melee')
        sooner()

    def consecration(sim):
        for i in range(8):
            def tick_c(sim):
                sim.hit('Consecration', D.effect(CONSECRATION, 0) + 0.04 * sp + 0.04 * ap, 'holy', 'dot', targets=n)
                if pick(0, 'Consecrated Burden'):
                    add_burden(hp * min(CONSECRATED_PER_ENEMY * n, CONSECRATED_MOST))
            sim.at(i + 1.0, tick_c)

    def judgement(sim):
        sim.hit('Judgement', 1 + 0.25 * sp + 0.16 * ap, 'holy', 'spell')
        if pick(0, 'Judged Burden'):
            add_burden(hp * JUDGED_BURDEN)

    def divine_protection(sim):
        st['dp_until'] = sim.t + D.duration(DIVINE_PROTECTION)
        if pick(2, 'Divine Guardian'):
            st['ally_ward'] = (st['ally_ward'] if sim.t < st['ally_until'] else 0.0) \
                + hp * GUARDIAN_ALLY * RUNE_SHIELD * ALLIES
            st['ally_until'] = max(st['ally_until'], sim.t + D.duration(DIVINE_PROTECTION))

    def hand_of_sacrifice(sim):
        st['hos_until'] = sim.t + D.duration(HAND_OF_SACRIFICE)
        st['sworn'] = rune

    def righteous_defense(sim):
        taunted = min(1, n - 1)
        if not rune:
            return
        add_burden(hp * ((INTERCESSION_BURDEN if pick(2, 'Righteous Intercession') else RD_BURDEN)
                         + RD_PER_ENEMY * taunted))
        if pick(2, 'Righteous Intercession'):
            st['intercession_until'] = sim.t + 6.0

    def seal(sim, hand):
        sim.hit('Seal of Righteousness', p.weapon[2] * (0.022 * ap + 0.044 * sp), 'holy', 'dot')

    sim.on_swing.append(seal)

    dp_cd = D.cooldown(DIVINE_PROTECTION) - (GUARDIAN_CD if pick(2, 'Divine Guardian') else 0.0)
    hos_cd = SWORN_CD if pick(2, 'Hand of the Sworn') else D.cooldown(HAND_OF_SACRIFICE)

    def rotation(sim):
        if sim.ready('Divine Protection'):
            return lambda: sim.use('Divine Protection', divine_protection, cooldown=dp_cd)
        if sim.ready('Holy Shield'):
            return lambda: sim.use('Holy Shield', holy_shield, cooldown=D.cooldown(HOLY_SHIELD))
        if sim.ready("Avenger's Shield"):
            return lambda: sim.use("Avenger's Shield", avengers_shield, cooldown=D.cooldown(AVENGERS_SHIELD))
        if sim.ready('Hammer of the Righteous'):
            return lambda: sim.use('Hammer of the Righteous', hotr, cooldown=6.0)
        if sim.ready('Shield of Righteousness'):
            return lambda: sim.use('Shield of Righteousness', sor, cooldown=6.0)
        if sim.ready('Hand of Sacrifice'):
            return lambda: sim.use('Hand of Sacrifice', hand_of_sacrifice, cooldown=hos_cd)
        if sim.ready('Righteous Defense'):
            return lambda: sim.use('Righteous Defense', righteous_defense, cooldown=D.cooldown(RIGHTEOUS_DEFENSE))
        if sim.ready('Consecration'):
            return lambda: sim.use('Consecration', consecration, cooldown=D.cooldown(CONSECRATION))
        if sim.ready('Judgement'):
            return lambda: sim.use('Judgement', judgement, cooldown=10.0)
        return None

    sim.start_autos()
    sim.run(rotation)
    # the Oath's cost to the tank (scored net), and the party's line (reported, not scored)
    if st['oath_taken'] > 0:
        sim.absorbs['Oath (taken for the party)'] -= st['oath_taken']
    d = sim.duration
    sim.counts['party_kept_pct_x100'] = round(100 * 100 * (st['moved'] + st['ally_absorbed']) / d / hp)
    sim.counts['party_moved_pct_x100'] = round(100 * 100 * st['moved'] / d / hp)
    sim.counts['party_warded_pct_x100'] = round(100 * 100 * st['ally_absorbed'] / d / hp)
    sim.counts['party_share_x1000'] = round(1000 * (st['moved'] + st['ally_absorbed']) / max(1.0, st['party_in']))
