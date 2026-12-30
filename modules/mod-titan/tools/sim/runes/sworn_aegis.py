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
- Each Holy Shield charge a block spends takes AS_SOONER sec off Avenger's Shield's cooldown.
- The party member who sent the most through the Oath since the last Avenger's Shield is Sworn: their next ward is
  twice the size (the allies are alike here: one is Sworn whenever the Oath moved anything). Raising Holy Shield adds
  RAISE_BURDEN of your maximum health, plus RAISE_PER_ENEMY for each enemy attacking you (3 at most).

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
enemy on a boss and one loose enemy in a pack. Vow of Shelter: one ally below 35% health every 30 sec (its 6 sec in
each 30); the allies' health is not modelled otherwise.
"""

import data as D
import engine
import profiles

RUNE, NAME, ROLE, PROFILE = 60, 'Sworn Aegis', 'tank', 'dixecups'
SLOTS = [
    ['Many Hands', 'Humbling Aegis', 'Returning Burden'],
    ["Martyr's Resolve", 'Bulwark of Faith', 'Lasting Aegis'],
    ['Heavy Oath', 'Unbroken Vow', 'Shared Aegis'],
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
# a hit as it lands at most this share of max health, after rune power and the plan (HealthCapped, 2026-12-30 hotfix)
STRIKE_HIT = 1.0
WARD_SELF, WARD_ALLY, WARD_SEC = 0.50, 0.025, 15.0
AS_SOONER = 1.0                         # a Holy Shield charge spent
RAISE_BURDEN, RAISE_PER_ENEMY, RAISE_MOST = 0.03, 0.01, 3
# options
HEAVY_OATH, HEAVY_BURDEN = 0.15, 1.5    # Heavy Oath: the Oath's share; the Burden gathers 150% of it
MARTYR_TARGET = 0.40                    # Burden from the target
GRACE_PER_BLOCK = 0.005                 # a block's Burden (of maximum health)
HANDS_PER_ENEMY, HANDS_MOST, HANDS_EVERY = 0.003, 0.012, 2.0   # Many Hands: each enemy but the target, a tick
RETURNING_PER_HIT, RETURNING_MOST = 0.04, 3   # Returning Burden: of maximum health, for each enemy hit (3 at most)
LASTING_SEC, LASTING_MORE = 22.0, 1.05        # Lasting Aegis: 22 sec, 5% more
BULWARK_SELF, BULWARK_ALLY = 0.525, 0.0125   # Bulwark of Faith: yours 5% larger, the party's half
SHARED_SELF, SHARED_ALLY = 0.50, 0.05         # Shared Aegis: the party's twice as large
RENEWED_ADD, RENEWED_EVERY = 0.02, 1.0   # Renewed Aegis (retired)
RETURN_TARGETS, RETURN_STRIKE = 1000, 1.6  # Avenger's Return: 2 more enemies, its strike 60% more
OATHBOUND_MORE, OATHBOUND_LESS = 3.0, 0.10   # Oathbound: the Sworn ally's ward x3 (not x2); 10% less while it holds
SHELTER_SHARE, SHELTER_SEC, SHELTER_EVERY = 0.30, 6.0, 30.0   # Vow of Shelter: the Oath's share of that ally's
HUMBLING_LESS, HUMBLING_HEAVY, HUMBLING_AT, HUMBLING_SEC = 0.10, 0.14, 0.20, 6.0   # Humbling Aegis
SANCTIFIED_LESS = 0.35                  # Sanctified Oath: the Oath's damage reaches you 35% lower
VOW_HEAL = 0.02                         # Unbroken Vow: your ward used up: 2% (x3)

HOLY_SHIELD, AVENGERS_SHIELD, HOTR = D.rank_at(20925), D.rank_at(31935), D.rank_at(53595)
SOR, CONSECRATION, JUDGEMENT = 53600, D.rank_at(26573), 54158
DIVINE_PROTECTION, HAND_OF_SACRIFICE, RIGHTEOUS_DEFENSE = 498, 6940, 31789


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    p = sim.p
    hp, ap, sp = p.max_health, p.attack_power, p.spell_power
    n = sim.target.count
    grow = 1.0 + PACK_GROWTH * (n - 1)
    st = sim.state
    st.update(burden=0.0, ward=0.0, ward_until=-1e9, ally_ward=0.0, ally_until=-1e9, holy_until=-1e9, charges=0,
              hos_until=-1e9, sworn=False, humbled_until=-1e9, humbled=0.0, humbled_share=0.0, party_in=0.0,
              moved=0.0, ally_absorbed=0.0, oath_taken=0.0, ward_self_absorbed=0.0, oathbound_until=-1e9,
              oathbound_kept=0.0, renewed_at=-1e9)
    oath_share = HEAVY_OATH if pick(0, 'Heavy Oath') else OATH_SHARE
    target_share = MARTYR_TARGET if pick(0, "Martyr's Resolve") else BURDEN_TARGET
    self_share, ally_share = WARD_SELF, WARD_ALLY
    if pick(1, 'Bulwark of Faith'):
        self_share, ally_share = BULWARK_SELF, BULWARK_ALLY
    if pick(2, 'Shared Aegis'):                 # twice the party's, on top of Bulwark of Faith's half
        ally_share *= SHARED_ALLY / WARD_ALLY
    ward_sec = LASTING_SEC if pick(1, 'Lasting Aegis') else WARD_SEC
    ward_more = LASTING_MORE if pick(1, 'Lasting Aegis') else 1.0
    crit = 1.0 + p.melee_crit * (engine.MELEE_CRIT_MULT - 1.0)

    def add_burden(amount):
        if rune and amount > 0:
            st['burden'] = min(hp * BURDEN_MOST, st['burden'] + amount)

    def tick(sim):
        t = sim.t
        # the party
        party = ALLIES * ALLY_HEALTH * PARTY_PCT * grow * TICK
        st['party_in'] += party
        one = ALLY_HEALTH * PARTY_PCT * grow * TICK
        hos = one * 0.30 if t < st['hos_until'] else 0.0
        sheltered = pick(2, 'Vow of Shelter') and t % SHELTER_EVERY < SHELTER_SEC
        holding = rune and t < st['holy_until']
        oath = (party - hos - (one if sheltered else 0.0)) * oath_share if holding else 0.0
        if sheltered:
            oath += one * SHELTER_SHARE
        if oath > 0:
            st['sworn'] = True
        st['moved'] += hos + oath
        left = party - hos - oath
        if t < st['oathbound_until'] and st['ally_ward'] > 0:
            kept = min(left, one * OATHBOUND_LESS)
            st['oathbound_kept'] += kept
            left -= kept
        if rune and st['ally_ward'] > 0 and t < st['ally_until']:
            used = min(st['ally_ward'], left)
            st['ally_ward'] -= used
            st['ally_absorbed'] += used
        oath_in = oath * (1.0 - SANCTIFIED_LESS if pick(2, 'Sanctified Oath') else 1.0)
        # the Hero: the enemies' (scored reductions: Humbling Aegis) and what is taken for the party
        raw = INCOMING * grow * hp * TICK
        if t < st['humbled_until']:
            sim.reduce('Humbling Aegis', st['humbled'] * grow * st['humbled_share'], TICK)
            raw *= 1.0 - st['humbled'] * st['humbled_share']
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
        if not rune:
            return
        sim.reduce_cooldown("Avenger's Shield", AS_SOONER * blocks)
        if pick(0, 'Shield of Grace'):
            add_burden(hp * GRACE_PER_BLOCK * blocks)
        if pick(1, 'Renewed Aegis') and sim.t < st['ward_until'] and st['ward'] > 0 \
                and sim.t - st['renewed_at'] >= RENEWED_EVERY - 1e-9:
            st['renewed_at'] = sim.t
            st['ward'] += hp * RENEWED_ADD * min(1.0, blocks)

    sim.every(0.5, block_tick, first=0.5)

    def many_hands(sim):
        add_burden(hp * min(HANDS_MOST, HANDS_PER_ENEMY * (n - 1)))

    if pick(0, 'Many Hands') and n > 1:
        sim.every(HANDS_EVERY, many_hands, first=HANDS_EVERY)

    def holy_shield(sim):
        st['holy_until'] = sim.t + D.duration(HOLY_SHIELD)
        st['charges'] = 8
        add_burden(hp * (RAISE_BURDEN + RAISE_PER_ENEMY * min(n, RAISE_MOST)))

    def avengers_shield(sim):
        targets = min(n, 3 + (RETURN_TARGETS if pick(1, "Avenger's Return") else 0))
        base = D.effect(AVENGERS_SHIELD, 0) + 0.07 * sp + 0.07 * ap
        sim.hit("Avenger's Shield", base, 'holy', 'spell', targets=min(n, 3))
        if not rune:
            return
        burden = st['burden']
        strike = burden * STRIKE_SHARE * (RETURN_STRIKE if pick(1, "Avenger's Return") else 1.0) \
            * (1.0 + engine.defense_bonus(p))       # 2026-12-30: 1% more every 10 Defense rating, 30% at most
        sim.hit('Aegis Strike', strike, 'holy', 'spell', targets=targets, rune=True, landed=1.0, can_crit=False,
                cap=STRIKE_HIT * hp * (1.0 + engine.defense_bonus(p)))      # HealthCapped (2026-12-30 hotfix)
        st['ward'] = (st['ward'] if sim.t < st['ward_until'] else 0.0) + burden * self_share * ward_more * RUNE_SHIELD
        st['ward_until'] = sim.t + ward_sec
        ally = burden * ally_share * ward_more * RUNE_SHIELD * ALLIES
        if st['sworn']:
            more = OATHBOUND_MORE if pick(2, 'Oathbound') else 2.0
            ally += burden * ally_share * ward_more * RUNE_SHIELD * (more - 1.0)   # the Sworn ally's
            st['sworn'] = False
            if pick(2, 'Oathbound'):
                st['oathbound_until'] = sim.t + ward_sec
        st['ally_ward'] = (st['ally_ward'] if sim.t < st['ally_until'] else 0.0) + ally
        st['ally_until'] = sim.t + ward_sec
        if pick(2, 'Humbling Aegis'):
            st['humbled'] = HUMBLING_HEAVY if burden >= hp * HUMBLING_AT else HUMBLING_LESS
            st['humbled_share'] = min(1.0, min(n, 3) / n)
            st['humbled_until'] = sim.t + HUMBLING_SEC
        st['burden'] = 0.0
        if pick(0, 'Returning Burden'):
            add_burden(hp * RETURNING_PER_HIT * min(n, 3, RETURNING_MOST))

    def hotr(sim):
        weapon_dps = sim.weapon() / p.weapon[2]
        sim.hit('Hammer of the Righteous', 4 * weapon_dps, 'holy', 'melee', targets=min(n, 3))

    def sor(sim):
        sim.hit('Shield of Righteousness', D.effect(SOR, 0), 'holy', 'melee')

    def consecration(sim):
        for i in range(8):
            sim.at(i + 1.0, lambda s: s.hit('Consecration', D.effect(CONSECRATION, 0) + 0.04 * sp + 0.04 * ap,
                                            'holy', 'dot', targets=n))

    def judgement(sim):
        sim.hit('Judgement', 1 + 0.25 * sp + 0.16 * ap, 'holy', 'spell')

    def divine_protection(sim):
        pass

    def hand_of_sacrifice(sim):
        st['hos_until'] = sim.t + D.duration(HAND_OF_SACRIFICE)

    def righteous_defense(sim):
        pass

    def seal(sim, hand):
        sim.hit('Seal of Righteousness', p.weapon[2] * (0.022 * ap + 0.044 * sp), 'holy', 'dot')

    sim.on_swing.append(seal)

    dp_cd = D.cooldown(DIVINE_PROTECTION)
    hos_cd = D.cooldown(HAND_OF_SACRIFICE)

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
    kept = st['moved'] + st['ally_absorbed'] + st['oathbound_kept']
    sim.counts['party_kept_pct_x100'] = round(100 * 100 * kept / d / hp)
    sim.counts['party_moved_pct_x100'] = round(100 * 100 * st['moved'] / d / hp)
    sim.counts['party_warded_pct_x100'] = round(100 * 100 * st['ally_absorbed'] / d / hp)
    sim.counts['party_share_x1000'] = round(1000 * kept / max(1.0, st['party_in']))
