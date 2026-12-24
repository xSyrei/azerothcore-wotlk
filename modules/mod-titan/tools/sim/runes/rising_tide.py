"""Rune of the Rising Tide (87), healer. Code: src/runes.cpp's Rising Tide section (TideFill, the heal hook's; PlantTide,
TidalSurge, TideTick, TeachTide), spell_titan_rune_tidewell_totem and spell_titan_rune_totemic_recall; constants
after the TideModifier enum. Healing Stream Totem becomes the Tidewell Totem (20 sec cooldown, 15 sec up): it heals
as the Hero's Healing Stream Totem does, and a share of every heal the Hero casts on an ally within 30 yards of it is
stored as Tide (TIDE_SHARE, Healing Wave WAVE_SHARE; an Earth Shield charge like any heal), overhealing too, up to
TIDE_MOST of spell power. As it fades or is planted again (or Totemic Recall takes it back) the Tidal Surge splits the
Tide among the 6 most injured allies near it, the most injured healed most (shares n:n-1:...:1). The shares are the
code's: rune power triples the surge (the card's numbers are three times these, as the Wellspring's). The healer's
cut (rune_power.cpp HEALER_HEALING_POWER, the profile's healing_done here) applies to the surge (TT_SURGE_CUT=0: not,
as the Wellspring's model leaves its release). Three choices a slot (2026-12-24): group healing (Living Tide: the
stream stores 400%; Rooted Spring: 25 sec; Breaking Wave: half the surge's overhealing as a shield), single target
(Lingering Swell: 15% again; Wave Anchor: 540%; Swift Tide: a crit five times) and how it plays (Spring Tide, Tidal
Recall: a recalled surge takes 5 sec off the cooldown, Deep Well). Overflow, Cresting Surge, Undertow, Wandering
Spring, Cleansing Spring and Spring of Plenty are cut.

The Hero heals a 5-ally group (0 the tank; 1-3 the others; 4 the Hero): Earth Shield kept on the tank, Riptide on
cooldown on the tank, the Tidewell (without the rune: Healing Stream Totem, kept up) when ready, then Chain Heal and
Healing Wave in turn (TT_FILLER=chain: Chain Heal alone). Without the rune the same kit with Healing Stream Totem
standing the whole fight.

Approximations:
- Allies near the totem: NEAR of the heals land within 30 yards of it. Wave Anchor: Healing Wave's own heals always
  count as near and store WAVE_ANCHOR_SHARE (the anchored ally's other heals are not followed).
- Overhealing (stored like any heal; Breaking Wave's shield) is the effective view's: what a heal
  landed beyond its ally's missing health (engine.py's deficits; raw runs keep them too).
- Earthliving: a fifth of the direct heals leave its heal over time (4 ticks, 3 sec apart) on their ally, rune or not.
- Nature's Swiftness: every 2 min an instant Healing Wave. Swift Tide: a Healing Wave's crit stores five times as
  much, taken at its average (the profile's spell crit). Spring Tide: the totem's last 5 sec store twice as much.
- Living Tide: the stream's own heals (every 2 sec on each ally) store LIVING_SHARE.
- Lingering Swell: the 2 most injured the surge heals: 15% of their share again over 6 sec (6 ticks).
- Tidal Recall: Totemic Recall (a global cooldown) 12 sec into each Tidewell: 5 sec off the cooldown, so the next is
  planted 3 sec later.
- The surge's mana (from a Tide at least 75% full) is not scored.
- Effective healing: the group is mostly full when the surge lands, so a bigger Tide (Spring Tide, Deep Well) scores
  little there; when it lands (Tidal Recall) scores most. Raw healing reads the other way.
"""

import os

import data as D

RUNE, NAME, ROLE, PROFILE = 87, 'Rising Tide', 'heal', 'healer'
# Three choices a slot (2026-12-24): 1 group healing, 2 single-target healing, 3 how the build plays.
SLOTS = [
    ['Living Tide', 'Rooted Spring', 'Breaking Wave'],
    ['Lingering Swell', 'Wave Anchor', 'Swift Tide'],
    ['Spring Tide', 'Tidal Recall', 'Deep Well'],
]
_e = lambda k, v: float(os.environ.get(k, v))

# runes.cpp's tuning (TT_* to tune). The shares are the card's: what the surge heals.
# The design's shares (25%, Healing Wave 50%, Earth Shield 100%, up to 600% of spell power) left the rune far behind
# the other healers' (x1.26 raw; read as rune power's thirds, x1.72): every share doubled and the most twice that
# (TT_SCALE=0.5 TT_MOST=6: the design's).
SCALE = _e('TT_SCALE', '1.0')                 # every share at once (the tuning)
TIDE_SHARE = 0.5 * SCALE                        # of every heal near the totem
WAVE_SHARE = 1.0 * SCALE                        # Healing Wave's
WAVE_ANCHOR_SHARE = _e('TT_WA', '1.8') * SCALE
TIDE_MOST = _e('TT_MOST', '12.0')              # of spell power
DEEP_WELL_MOST = TIDE_MOST * _e('TT_DW', '1.5')
SWIFT_MORE, SPRING_TIDE_MORE, SPRING_TIDE_S = _e('TT_SW', '5.0'), _e('TT_ST', '2.0'), _e('TT_STS', '5.0')
LIVING_SHARE = _e('TT_LIV', '4.0') / 3.0 * SCALE   # the card's 400% (Healing Wave's 300% is WAVE_SHARE 1.0)
SWELL_SHARE, SWELL_TICKS, SWELL_ALLIES = _e('TT_SWELL', '0.15'), 6, 2
RECALL_MORE, RECALL_CUT = _e('TT_REC', '1.0'), _e('TT_CUT', '5.0')
TIDEWELL_S, ROOTED_S, TIDEWELL_CD = 15.0, _e('TT_ROOT', '25.0'), 20.0
SURGE_ALLIES = 6
BREAKING_SHARE = _e('TT_BW', '0.5')            # Breaking Wave: this much of the surge's overhealing as a shield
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
    most = power * (DEEP_WELL_MOST if pick(2, 'Deep Well') else TIDE_MOST)
    lasts = ROOTED_S if pick(0, 'Rooted Spring') else TIDEWELL_S
    near = NEAR
    st.update(tide=0.0, totem_until=-1.0, totem_gen=0, es_charges=0, filler=0, hst_on=not rune)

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
        if pick(2, 'Spring Tide') and st['totem_until'] - sim.t <= SPRING_TIDE_S + 1e-9:
            more *= SPRING_TIDE_MORE
        st['tide'] = min(most, st['tide'] + more * (1.0 if always else near))

    def hot(source, tick, ticks, every, ally, share):
        for i in range(1, ticks + 1):
            sim.at(every * i, lambda s: landed_heal(source, tick, ally=ally, can_crit=False, store=share))

    def earthliving(ally):
        tick = (D.effect(EARTHLIVING, 0) + coef(EARTHLIVING, 'dot') * power) * EARTHLIVING_CHANCE
        hot('Earthliving', tick, EARTHLIVING_TICKS, EARTHLIVING_EVERY, ally, TIDE_SHARE)

    def surge(recalled=False):
        """TidalSurge: the Tide to the most injured allies, the lowest most; then the totem is gone."""
        tide, st['tide'] = st['tide'], 0.0
        st['totem_until'] = -1.0
        st['totem_gen'] += 1
        if recalled and pick(2, 'Tidal Recall'):
            tide *= RECALL_MORE
            sim.reduce_cooldown('Tidewell Totem', RECALL_CUT)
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

    def plant(sim):
        if standing():
            surge()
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
