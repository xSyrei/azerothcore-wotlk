"""Rune of the Rising Tide (87), healer: the group healer of the Shaman pair (the Wellspring is the single-target
one). Code: src/runes.cpp's Rising Tide section (TideFill, the heal hook's; PlantTide, TidalSurge, TideTick,
TeachTide), spell_titan_rune_tidewell_totem and spell_titan_rune_totemic_recall; constants after the TideModifier
enum. Healing Stream Totem becomes the Tidewell Totem (20 sec cooldown, 15 sec up): it heals as the Hero's Healing
Stream Totem does, and a share of every heal the Hero casts on an ally within 30 yards of it is stored as Tide
(TIDE_SHARE, Healing Wave WAVE_SHARE; an Earth Shield charge like any heal), overhealing too, up to TIDE_MOST of spell
power. The Tidal Surge splits the Tide among the 6 most injured allies near it, the most injured healed most (shares
n:n-1:...:1), as it fades, is planted again or Totemic Recall takes it back, and (the rework of 2026-12-25,
.agents/plans/shaman-runes/drafts/rising-tide.md) by itself the first time 3 or more allies near it are below 60%
health while the Tide is at least half full: once a totem, and the totem stays. The shares are stored a third: rune
power triples the surge (the card's numbers are three times these). The healer's cut (rune_power.cpp
HEALER_HEALING_POWER, the profile's healing_done here) applies to the surge (TT_SURGE_CUT=0: not).

Three choices a slot: group healing (Living Tide: the stream stores 300%; Breaking Wave: half the surge's overhealing
as a shield; Full Tide, in Spring Tide's marker: a surge from a Tide at least 75% full heals 25% more and gives 3%
mana), single target (Wave Anchor: 400%; Lingering Swell: 30% again; Swift Tide: a crit five times) and when the
surge lands (Rooted Spring: 25 sec, moved from slot 1; Tidal Recall: a recalled surge heals 20% more; High Water, in
Deep Well's marker: holds 2400% and surges 30% stronger, never by itself). Spring Tide and Deep Well are cut.
Changed from the draft (scored on effective healing): the Tide a third of what it was (100%, Healing Wave 200%, up to
1200%; Living Tide 300%, Wave Anchor 400%): the surge had landed 55,000-100,000 healing on a group missing about
30,000; Breaking Wave half (all of it: +26%); Full Tide 25% from 75% full (8 allies did nothing in a party of 5);
Tidal Recall 20% more instead of 5 sec off the cooldown (+6%); High Water 2400% and 30% stronger (5400% and nothing
else: -7%); the surge by itself from half full (it fired at once on a near-empty Tide).

The Hero heals a 5-ally group (0 the tank; 1-3 the others; 4 the Hero): Earth Shield kept on the tank, Riptide on
cooldown on the tank, the Tidewell (without the rune: Healing Stream Totem, kept up) when ready, then Chain Heal and
Healing Wave in turn (TT_FILLER=chain: Chain Heal alone). Without the rune the same kit with Healing Stream Totem
standing the whole fight.

Approximations:
- Allies near the totem: NEAR of the heals land within 30 yards of it. Wave Anchor: Healing Wave's own heals always
  count as near and store WAVE_ANCHOR_SHARE (the anchored ally's other heals are not followed).
- Overhealing (stored like any heal; Breaking Wave's shield) and the allies' health (the surge by itself) are the
  effective view's: engine.py's deficits (raw runs keep them too). The group takes 8,000 damage a second, so 3 allies
  are below 60% most of the time: the surge by itself comes once the Tide is half full.
- Earthliving: a fifth of the direct heals leave its heal over time (4 ticks, 3 sec apart) on their ally, rune or not.
- Nature's Swiftness: every 2 min an instant Healing Wave. Swift Tide: a Healing Wave's crit stores five times as
  much, taken at its average (the profile's spell crit).
- Living Tide: the stream's own heals (every 2 sec on each ally) store LIVING_SHARE.
- Lingering Swell: the 2 most injured the surge heals: 30% of their share again over 6 sec (6 ticks).
- Tidal Recall: Totemic Recall (a global cooldown) 12 sec into each Tidewell.
- The surge's mana (from a Tide at least 75% full) is not scored.
- Healers are judged on the effective run (TITAN_SIM_EFFECTIVE=1): High Water reads +12% raw, -2.5% effective (its
  bigger surge overheals).
"""

import os

import data as D
from engine import ALLY_HEALTH

RUNE, NAME, ROLE, PROFILE = 87, 'Rising Tide', 'heal', 'healer'
# Three choices a slot (2026-12-24): 1 group healing, 2 single-target healing, 3 how the build plays.
SLOTS = [
    ['Living Tide', 'Breaking Wave', 'Full Tide'],
    ['Wave Anchor', 'Lingering Swell', 'Swift Tide'],
    ['Rooted Spring', 'Tidal Recall', 'High Water'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp's tuning (TT_* to tune), the card's numbers: the code stores a third (rune power triples the surge).
# The rework (2026-12-25) scored on effective healing: the Tide had been doubled on raw healing (150%, Healing Wave
# 300%, up to 3600%) and its surge landed as 55,000-100,000 healing on a group missing about 30,000 (60% of it
# overhealing): every option that added Tide was worth nothing, Breaking Wave everything. Now 100%, Healing Wave 200%,
# up to 1200% (TT_SHARE, TT_WAVE, TT_MOST, the card's).
TIDE_SHARE = _e('TT_SHARE', '1.0') / 3.0         # of every heal near the totem
WAVE_SHARE = _e('TT_WAVE', '2.0') / 3.0          # Healing Wave's
WAVE_ANCHOR_SHARE = _e('TT_WA', '4.0') / 3.0     # Wave Anchor: 400% instead of 200%
TIDE_MOST = _e('TT_MOST', '12.0') / 3.0          # of spell power
HIGH_WATER_MOST = TIDE_MOST * _e('TT_HW', '2.0')     # High Water: 2400%, no surge by itself ...
HIGH_WATER_MORE = _e('TT_HWMORE', '1.3')        # ... and its surge 30% stronger
SWIFT_MORE = _e('TT_SW', '5.0')
AUTO_COUNT, AUTO_BELOW = 3, 0.6                 # the surge by itself: 3 allies near the totem below 60% health ...
AUTO_FULL = _e('TT_AUTO', '0.5')                # ... once a totem, from a Tide this full
FULL_TIDE_AT, FULL_TIDE_MORE = 0.75, _e('TT_FULL', '1.25')   # Full Tide: from 75% full, the surge 25% more
LIVING_SHARE = _e('TT_LIV', '3.0') / 3.0         # Living Tide: the stream stores 300%
SWELL_SHARE, SWELL_TICKS, SWELL_ALLIES = _e('TT_SWELL', '0.3'), 6, 2
RECALL_MORE = _e('TT_REC', '1.2')                # Tidal Recall: a recalled surge 20% more
TIDEWELL_S, ROOTED_S, TIDEWELL_CD = 15.0, _e('TT_ROOT', '25.0'), 20.0
SURGE_ALLIES = 6
BREAKING_SHARE = _e('TT_BW', '0.5')            # Breaking Wave: half of the surge's overhealing as a shield
SURGE_CUT = os.environ.get('TT_SURGE_CUT', '1') == '1'

ALLIES, TANK = 5, 0
NEAR = _e('TT_NEAR', '0.9')
FILLER = os.environ.get('TT_FILLER', 'both')
ES_EVERY = 3.0
EARTHLIVING_CHANCE, EARTHLIVING_TICKS, EARTHLIVING_EVERY = 0.2, 4, 3.0
NS_EVERY = 120.0
RECALL_AT = 12.0
HST_EVERY = 2.0

CHAIN_HEAL, EARTH_SHIELD, RIPTIDE = D.rank_at(1064), D.rank_at(974), D.rank_at(61295)
HEALING_WAVE, EARTHLIVING = D.rank_at(331), D.rank_at(51945)
HST_TICK = 52049                                 # the level 60 rank's (10463) stream: 14 a tick to each ally
ES_CHARGES = D.row(EARTH_SHIELD)[36] or 6
CHAIN_JUMP = D._float(D.row(CHAIN_HEAL)[D.E['DamageMultiplier']])
CHAIN_TARGETS = D.row(CHAIN_HEAL)[D.E['ChainTarget']] or 3


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def direct(sim, spell_id):
    return D.effect(spell_id, 0) + coef(spell_id) * sim.p.healing_power


def simulate(sim, picks):
    rune = picks is not None
    chosen = {SLOTS[s][picks[s]] for s in range(len(SLOTS))} if rune else set()
    pick = (lambda slot, name: name in chosen)      # by name: an option's slot moved with the layout
    power = sim.p.healing_power          # WellPower: SpellBaseHealingBonusDone
    st = sim.state
    most = power * (HIGH_WATER_MOST if pick(2, 'High Water') else TIDE_MOST)
    lasts = ROOTED_S if pick(2, 'Rooted Spring') else TIDEWELL_S
    near = NEAR
    st.update(tide=0.0, totem_until=-1.0, totem_gen=0, es_charges=0, filler=0, hst_on=not rune, auto_done=False)

    def standing():
        return sim.t < st['totem_until'] - 1e-9

    def landed_heal(source, amount, ally=None, can_crit=True, store=None):
        """A heal of the Hero's: its raw amount and overhealing (the effective view's), and its Tide."""
        before = sim.effective[source]
        got = sim.heal(source, amount, can_crit=can_crit, ally=ally)
        over = max(0.0, got - (sim.effective[source] - before))
        if store is not None:
            fill(got, over, store)
        return got

    def fill(got, over, share, always=False):
        """TideFill: share of the heal near the totem (overhealing too)."""
        if not rune or not standing() or got <= 0:
            return
        more = got * share
        st['tide'] = min(most, st['tide'] + more * (1.0 if always else near))

    def hot(source, tick, ticks, every, ally, share):
        for i in range(1, ticks + 1):
            sim.at(every * i, lambda s: landed_heal(source, tick, ally=ally, can_crit=False, store=share))

    def earthliving(ally):
        tick = (D.effect(EARTHLIVING, 0) + coef(EARTHLIVING, 'dot') * power) * EARTHLIVING_CHANCE
        hot('Earthliving', tick, EARTHLIVING_TICKS, EARTHLIVING_EVERY, ally, TIDE_SHARE)

    def surge(recalled=False, ends=True):
        """TidalSurge: the Tide to the most injured allies, the lowest most; then the totem is gone (ends; the surge
        by itself leaves it standing). Full Tide: from 75% full, 25% more."""
        tide, st['tide'] = st['tide'], 0.0
        if pick(0, 'Full Tide') and tide >= most * FULL_TIDE_AT - 1e-6:
            tide *= FULL_TIDE_MORE
        if pick(2, 'High Water'):
            tide *= HIGH_WATER_MORE
        if ends:
            st['totem_until'] = -1.0
            st['totem_gen'] += 1
        if recalled and pick(2, 'Tidal Recall'):
            tide *= RECALL_MORE
        if tide <= 0:
            return
        sim._bleed()
        order = sorted(range(ALLIES), key=lambda a: -sim.deficit[a])
        order = order[:SURGE_ALLIES]
        n = len(order)
        weights = n * (n + 1) / 2.0
        for i, ally in enumerate(order):
            give = tide * (n - i) / weights                # rune power triples it
            before = sim.effective['Tidal Surge']
            got = sim.heal('Tidal Surge', give, rune=True, modifiers=SURGE_CUT, can_crit=False, ally=ally)
            over = max(0.0, got - (sim.effective['Tidal Surge'] - before))
            if pick(0, 'Breaking Wave') and over > 0:
                sim.shield('Breaking Wave', over * BREAKING_SHARE / 3.0, rune=True)    # the overhealing as it landed
            if pick(1, 'Lingering Swell') and i < SWELL_ALLIES:
                tick = give * SWELL_SHARE / SWELL_TICKS
                for k in range(1, SWELL_TICKS + 1):
                    sim.at(float(k), lambda s, a=ally, t=tick: s.heal('Lingering Swell', t, rune=True,
                                                                      modifiers=False, can_crit=False, ally=a))

    def auto_watch(sim):
        """TideTick: 3 allies near the totem below 60% health, the Tide surges by itself (once a totem, from half
        full); never with High Water."""
        if not rune or not standing() or st['auto_done']:
            return
        if pick(2, 'High Water') or st['tide'] < most * AUTO_FULL - 1e-6:
            return
        sim._bleed()
        if sum(1 for a in range(ALLIES) if sim.deficit[a] > (1.0 - AUTO_BELOW) * ALLY_HEALTH) >= AUTO_COUNT:
            st['auto_done'] = True
            surge(ends=False)

    def plant(sim):
        if standing():
            surge()
        st['auto_done'] = False
        st['totem_until'] = sim.t + lasts
        st['totem_gen'] += 1
        gen = st['totem_gen']
        sim.at(lasts, lambda s: gen == st['totem_gen'] and surge())
        if pick(2, 'Tidal Recall'):
            sim.at(RECALL_AT, lambda s: gen == st['totem_gen'] and recall(s))

    def recall(sim):
        sim.counts['Totemic Recall'] += 1
        sim.busy_until = max(sim.busy_until, sim.t + sim.gcd())
        surge(recalled=True)

    def hst_tick(sim):
        """The stream (the Tidewell's while it stands; Healing Stream Totem's without the rune): every ally."""
        if not (st['hst_on'] or standing()):
            return
        amount = D.effect(HST_TICK, 0) + coef(52042) * power
        for ally in range(ALLIES):
            if rune and pick(0, 'Living Tide'):                # Living Tide: the stream's own heals store
                landed_heal('Healing Stream Totem', amount, ally=ally, can_crit=False, store=LIVING_SHARE)
            else:
                sim.heal('Healing Stream Totem', amount, can_crit=False, ally=ally)

    def es_tick(sim):
        if st['es_charges'] <= 0:
            return
        st['es_charges'] -= 1
        before = sim.effective['Earth Shield']
        got = sim.heal('Earth Shield', (D.effect(EARTH_SHIELD, 0) + coef(EARTH_SHIELD) * power)
                       * sim.p.healing_done, modifiers=False, ally=TANK)
        over = max(0.0, got - (sim.effective['Earth Shield'] - before))
        fill(got, over, TIDE_SHARE)

    def riptide_on(ally):
        got = landed_heal('Riptide', direct(sim, RIPTIDE), ally=ally, store=TIDE_SHARE)
        tick = D.effect(RIPTIDE, 1) + coef(RIPTIDE, 'dot') * power
        hot('Riptide', tick, 5, 3.0, ally, TIDE_SHARE)
        earthliving(ally)
        return got

    def riptide(sim):
        riptide_on(TANK)

    def chain_heal(sim):
        primary = direct(sim, CHAIN_HEAL)
        landed_heal('Chain Heal', primary, ally=TANK, store=TIDE_SHARE)
        earthliving(TANK)
        for n in range(1, CHAIN_TARGETS):
            landed_heal('Chain Heal', primary * CHAIN_JUMP ** n, store=TIDE_SHARE)

    def healing_wave(sim):
        anchor = pick(1, 'Wave Anchor')
        share = WAVE_ANCHOR_SHARE if anchor else WAVE_SHARE
        if pick(1, 'Swift Tide'):                       # a crit stores five times as much (its average)
            share *= 1.0 + sim.p.spell_crit * (SWIFT_MORE - 1.0)
        sim._bleed()
        ally = max(range(ALLIES), key=lambda a: sim.deficit[a])
        before = sim.effective['Healing Wave']
        got = sim.heal('Healing Wave', direct(sim, HEALING_WAVE), ally=ally)
        fill(got, max(0.0, got - (sim.effective['Healing Wave'] - before)), share, always=anchor)
        earthliving(ally)

    def earth_shield(sim):
        st['es_charges'] = ES_CHARGES

    def natures_swiftness(sim):
        pass

    sim.every(ES_EVERY, es_tick)
    sim.every(HST_EVERY, hst_tick)
    sim.every(0.25, auto_watch, first=0.0)

    def rotation(sim):
        if st['es_charges'] <= 0 and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', earth_shield, cooldown=ES_EVERY)
        if rune and sim.ready('Tidewell Totem'):
            return lambda: sim.use('Tidewell Totem', plant, cooldown=TIDEWELL_CD, gcd=1.0)
        if sim.ready('Riptide'):
            return lambda: sim.use('Riptide', riptide, cooldown=D.cooldown(RIPTIDE))
        if sim.ready("Nature's Swiftness"):
            sim.use("Nature's Swiftness", natures_swiftness, cooldown=NS_EVERY, gcd=0.0)
            return lambda: sim.use('Healing Wave', healing_wave)
        st['filler'] += 1
        if FILLER == 'both' and st['filler'] % 2 == 0:
            return lambda: sim.use('Healing Wave', healing_wave, cast=D.cast_time(HEALING_WAVE))
        return lambda: sim.use('Chain Heal', chain_heal, cast=D.cast_time(CHAIN_HEAL))

    sim.run(rotation)
