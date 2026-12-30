"""Rune of the Soul Reliquary (64), tank: a NEW rune (rune-rework/64_SoulReliquary.md). Demon Hunter, Vengeance:
stored healing spent on demand.

The Hero tanks as a Vengeance Demon Hunter (src/demon_hunter.cpp; client-patch/patch_spells.py; every spell here is
learned by 30): Shear (91014 at 60: a normalized weapon strike + 64, 1 combo point; Vengeance's Soul Fragments are
combo points since the retired 90126) to 5 points, then a finisher: Soul Cleave (91024: 305 + 75% of attack power at
5 points, scaled by the points, up to 5 enemies, Soul Cleave's 25% Hero tuning: hero_resources.cpp) on a boss, Soul
Cleave and Spirit Bomb (30% of attack power a point as Fire to all within 8 yards, Frailty 8 sec) in turn on a pack.
Immolation Aura (15 sec: 20% of attack power as Fire to all, at once and each sec for 6 sec), Fiery Brand (60 sec,
50% of attack power), Demon Spikes (15 sec, off the global cooldown), Soul Barrier (30 sec), Sigil of Chains (60
sec, packs), Fel Metamorphosis (180 sec: 20% more damage) and Throw Glaive (9 sec, 45% of attack power, 2 enemies)
on cooldown. The kit's own healing and mitigation (Soul Cleave's heal, Frailty's 8%, Soul Barrier's base, Demon
Spikes, Fiery Brand's 40%) are left out of both runs, as every tank module: only what the rune adds is scored.

The rune (designed here; no code yet): Soul Fragments, a store of up to STORE_MOST (a stacking buff on the Hero; each
lasts STORE_SEC).
- Gathered: each Shear shatters SHEAR_FRAGMENTS from its target; Immolation Aura shatters one from each enemy it
  burns, at its first pulse and its last (2 an enemy, a cast).
- Spent on demand: Soul Cleave consumes every stored fragment, each healing FRAGMENT_HEAL of maximum health (rune
  power: x3). Demon Spikes consumes up to SPIKES_MOST, each healing as much. Spirit Bomb consumes them for damage
  instead (BOMB_HP of maximum health each, Fire, a rune hit: x2, to every enemy it hits), each healing BOMB_HEAL of a
  fragment's heal. Soul Barrier consumes them into the barrier: BARRIER_PER
  of maximum health each (a rune shield: x3).

Approximations: the pack all within 8 yards (Soul Cleave's cone hits all 5, the Sigil pulls all); Dixecups' two-hander
stands in for the two one-handers (a normalized weapon strike as Shear's); Rage never short; a fragment always
reaches the Hero (gathered at once, no walking); fragments never expire (the store is spent long before STORE_SEC);
Spirit Bomb and Soul Cleave in turn on a pack (and on a boss with Volatile Souls); Soul Barrier waits for 5
fragments with the rune; Spirit Bomb's Frailty is the kit's (not scored). Death Harvest: a pack's enemies die one by
one over the fight, each within 3 sec of a Shear or Immolation Aura (a boss's death ends the fight: none). Soul
Shroud: the model keeps no health, so the Hero is taken to drop below 30% as often as it may (once every 60 sec, at
the first moment it holds 5 fragments), its upper bound.
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 64, 'Soul Reliquary', 'tank', 'dixecups'
SLOTS = [
    ['Volatile Souls', 'Thorned Harvest', 'Death Harvest'],
    ['Searing Harvest', 'Rending Shear', 'Lingering Feast'],
    ['Ripened Souls', 'Full Reliquary', 'Spiked Feast'],
]

# ---- the tank model (as the tank modules') ----------------------------------------------------------------------
INCOMING = engine.TANK_INCOMING_PCT / 100.0
TICK = 0.1
RUNE_SHIELD, RUNE_HEALING = engine.RUNE_SHIELD, engine.RUNE_HEALING
PACK_GROWTH = 0.10

# ---- the rune (tuned) -------------------------------------------------------------------------------------------
STORE_MOST, STORE_SEC = 10, 30.0
SHEAR_FRAGMENTS = 1.0
FRAGMENT_HEAL = 0.02
SPIKES_MOST = 3
BOMB_HP, BOMB_HEAL = 0.01, 0.5        # Spirit Bomb: 1% of max health each (8% of AP until 2026-12-30), half a heal
BARRIER_PER = 0.02
# options
REND_SECOND = 0.35                      # Rending Shear: a 35% chance of a second fragment
SEARING_TARGET = 2                      # Searing Harvest: its middle pulse too, 2 from your target
DEATH_FRAGMENTS = 4                     # Death Harvest: each enemy dying shortly after Shear or Immolation Aura
HARVEST_MOST = 3                        # Rekindled Souls, Thorned Harvest: 1 an enemy, 3 at most
THORNED_MOST = 4                        # Thorned Harvest: 1 an enemy but the target, 4 at most
DEEP_MOST = 15                          # Deep Reliquary: holds 15
RIPENED_MORE, RIPENED_AFTER = 0.30, 4.0 # Ripened Souls: a fragment kept 4 sec heals 30% more
SOUL_WARD_AT, SOUL_WARD_LESS = 4, 0.05  # Soul Ward: 4 or more held, 5% less damage taken
FULL_AT, FULL_MORE = 8, 0.40            # Full Reliquary: 8 or more held, fragments heal 40% more, and
FULL_GATHER = 1                         # each Shear shatters one more
SHROUD_PER, SHROUD_EVERY, SHROUD_SEC = 0.03, 60.0, 10.0   # Soul Shroud: all into an absorb, 3% each (x3)
GORGE_MORE = 0.20                       # Gorge: Soul Cleave's fragments heal 20% more
LINGER_PER = 0.012                      # Lingering Feast: each fragment Soul Cleave consumes also 1.2% over 6 sec
VOLATILE_HP, VOLATILE_HEAL = 0.02, 0.9  # Volatile Souls: 2% of max health each, heals 90%; on a boss too
# a hit as it lands at most this share of max health, after rune power and the plan (HealthCapped, 2026-12-30 hotfix) (a fragment)
BOMB_HIT, VOLATILE_HIT = 0.1, 0.2
BULWARK_PER, BULWARK_SOONER = 0.025, 10.0   # Bulwark of Souls: 2.5% each, Soul Barrier 10 sec sooner
SPIKED_MOST, SPIKED_MORE = 5, 0.20      # Spiked Feast: Demon Spikes takes up to 5, 20% more

SHEAR, SOUL_CLEAVE, SPIRIT_BOMB = D.rank_at(90124), D.rank_at(90125), 90135
IMMOLATION, IMMOLATION_PULSE, FIERY_BRAND = 90119, 90120, 90128
DEMON_SPIKES, SOUL_BARRIER, SIGIL, METAMORPHOSIS, THROW_GLAIVE = 90127, 90138, 90132, 90116, 90111
SOUL_CLEAVE_SHARE = 0.75                # hero_resources.cpp, titan_hero_damage_tuning


class Tank:
    """The tank model of the tank modules (red_communion.py's block), with absorbs and a flat reduction."""

    def __init__(self, sim):
        self.sim = sim
        self.hp = sim.p.max_health
        self.rate = INCOMING * (1.0 + PACK_GROWTH * (sim.target.count - 1))
        self.shields = {}
        self.reduction = None       # fn() -> fraction of all incoming kept off now (scored)
        sim.every(TICK, self._tick)

    def shield(self, name, amount, seconds):
        amount *= self.sim.sustain_planned(name)     # the plan in the shield as it is laid (2026-12-30)
        old = self.shields.get(name)
        left = old[0] if old and old[1] > self.sim.t else 0.0
        self.shields[name] = [left + amount, self.sim.t + seconds]

    def heal(self, name, amount):
        amount *= self.sim.sustain_planned(name)     # the plan in the heal as it lands
        if amount > 0:
            self.sim.heal_landed(name, amount)

    def _tick(self, sim):
        damage = self.rate * self.hp * TICK
        if self.reduction:
            less = self.reduction()
            if less > 0:
                sim.reduce('Soul Ward', less * self.rate / INCOMING, TICK)
                damage *= 1.0 - less
        for name, s in list(self.shields.items()):
            if s[1] <= sim.t - 1e-9:
                del self.shields[name]
                continue
            used = min(s[0], damage)
            if used > 0:
                s[0] -= used
                damage -= used
                sim.shield_landed(name, used)


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    tank = Tank(sim)
    p = sim.p
    hp, ap = p.max_health, p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(points=0, store=[], finishers=0, frailty_until=-1e9,
              brand_until=-1e9, meta_until=-1e9, shroud_at=-1e9)
    most = DEEP_MOST if pick(1, 'Deep Reliquary') else STORE_MOST

    def gather(count):
        """Fragments shatter (fractions: an expected value) and fly to the Hero."""
        if not rune or count <= 0:
            return
        st['store'].append([count, sim.t])
        total = sum(c for c, _ in st['store'])
        while total > most + 1e-9:          # the oldest are lost past the store's limit
            over = total - most
            first = st['store'][0]
            if first[0] <= over + 1e-9:
                st['store'].pop(0)
                total -= first[0]
            else:
                first[0] -= over
                total -= over

    def held():
        return sum(c for c, _ in st['store'])

    def take(limit=None):
        """Consume up to `limit` fragments (oldest first): (count, the share that ripened)."""
        count = ripe = 0.0
        while st['store'] and (limit is None or count < limit - 1e-9):
            c, at = st['store'][0]
            use = c if limit is None else min(c, limit - count)
            count += use
            if sim.t - at >= RIPENED_AFTER:
                ripe += use
            if use >= c - 1e-9:
                st['store'].pop(0)
            else:
                st['store'][0][0] -= use
        return count, ripe

    def full():
        return pick(1, 'Full Reliquary') and held() >= FULL_AT - 1e-9

    def fragment_heal(count, ripe, more=0.0, was_full=False):
        heal = FRAGMENT_HEAL * (1.0 + more)
        if was_full:
            heal *= 1.0 + FULL_MORE
        amount = hp * heal * RUNE_HEALING * count
        if pick(1, 'Ripened Souls'):
            amount += hp * heal * RUNE_HEALING * ripe * RIPENED_MORE
        return amount

    if pick(1, 'Soul Ward'):
        tank.reduction = lambda: SOUL_WARD_LESS if held() >= SOUL_WARD_AT - 1e-9 else 0.0

    def more_damage():
        return 1.2 if sim.t < st['meta_until'] else 1.0

    def shear(sim):
        sim.hit('Shear', (sim.normalized() + D.effect(SHEAR, 0)) * more_damage(), 'physical', 'melee')
        st['points'] = min(5, st['points'] + 1)
        count = SHEAR_FRAGMENTS
        if pick(0, 'Rending Shear'):
            count += REND_SECOND
        if full():
            count += FULL_GATHER
        gather(count)

    def soul_cleave(sim):
        points, st['points'] = st['points'], 0
        hit = (D.effect(SOUL_CLEAVE, 0) + 0.75 * ap) * points / 5.0 * SOUL_CLEAVE_SHARE * more_damage()
        sim.hit('Soul Cleave', hit, 'physical', 'melee', targets=min(n, 5))
        if not rune:
            return
        was_full = full()
        count, ripe = take()
        more = GORGE_MORE if pick(2, 'Gorge') else 0.0
        tank.heal('Soul Fragments (Soul Cleave)', fragment_heal(count, ripe, more, was_full))
        if pick(2, 'Lingering Feast') and count > 0:
            for i in range(3):
                sim.at(2.0 * (i + 1), lambda s, c=count: tank.heal('Lingering Feast',
                                                                    hp * LINGER_PER * RUNE_HEALING * c / 3.0))

    def spirit_bomb(sim):
        points, st['points'] = st['points'], 0
        sim.hit('Spirit Bomb', 0.30 * ap * points * more_damage(), 'fire', 'spell', targets=n)
        st['frailty_until'] = sim.t + D.duration(90137)
        if not rune:
            return
        was_full = full()
        count, ripe = take()
        per_hp, share = (VOLATILE_HP, VOLATILE_HEAL) if pick(2, 'Volatile Souls') else (BOMB_HP, BOMB_HEAL)
        hit = VOLATILE_HIT if pick(2, 'Volatile Souls') else BOMB_HIT       # HealthCapped (2026-12-30 hotfix)
        sim.hit('Soul Burst', per_hp * hp * count, 'fire', 'spell', targets=n, rune=True, cap=hit * hp * count)
        tank.heal('Soul Fragments (Spirit Bomb)', fragment_heal(count, ripe, 0.0, was_full) * share)
        if pick(0, 'Rekindled Souls') and count > 0:
            gather(min(n, HARVEST_MOST))

    def immolation(sim):
        def pulse(sim, last=False, first=False, middle=False):
            sim.hit('Immolation Aura', 0.20 * ap * more_damage(), 'fire', 'spell', targets=n)
            if first or last:
                gather(n)
            if middle:
                gather(SEARING_TARGET + (n - 1))
        pulse(sim, first=True)
        for i in range(1, 7):
            sim.at(float(i), lambda s, i=i: pulse(s, last=(i == 6), middle=(i == 3 and pick(0, 'Searing Harvest'))))

    def fiery_brand(sim):
        sim.hit('Fiery Brand', 0.5 * ap * more_damage(), 'fire', 'spell')
        st['brand_until'] = sim.t + D.duration(FIERY_BRAND)

    def demon_spikes(sim):
        if not rune:
            return
        limit = SPIKED_MOST if pick(2, 'Spiked Feast') else SPIKES_MOST
        was_full = full()
        count, ripe = take(limit)
        more = SPIKED_MORE if pick(2, 'Spiked Feast') else 0.0
        tank.heal('Soul Fragments (Demon Spikes)', fragment_heal(count, ripe, more, was_full))
        if pick(0, 'Thorned Harvest'):
            gather(min(n - 1, THORNED_MOST))

    def soul_barrier(sim):
        st['points'] = 0
        if not rune:
            return
        count, _ = take()
        per = BULWARK_PER if pick(2, 'Bulwark of Souls') else BARRIER_PER
        tank.shield('Soul Barrier (fragments)', hp * per * RUNE_SHIELD * count, D.duration(SOUL_BARRIER))

    def shroud(sim):
        if pick(1, 'Soul Shroud') and held() >= 5 - 1e-9 and sim.t - st['shroud_at'] >= SHROUD_EVERY - 1e-9:
            st['shroud_at'] = sim.t
            count, _ = take()
            tank.shield('Soul Shroud', hp * SHROUD_PER * RUNE_SHIELD * count, SHROUD_SEC)

    if pick(1, 'Soul Shroud'):
        sim.every(TICK, shroud)

    if pick(0, 'Death Harvest') and n > 1:      # the pack's enemies die one by one over the fight
        for i in range(n):
            sim.at(sim.duration * (i + 1) / (n + 1), lambda s: gather(DEATH_FRAGMENTS))

    def sigil(sim):
        pass

    def throw_glaive(sim):
        sim.hit('Throw Glaive', 0.45 * ap * more_damage(), 'physical', 'ranged', targets=min(n, 2))

    def metamorphosis(sim):
        st['meta_until'] = sim.t + D.duration(METAMORPHOSIS)

    barrier_cd = D.cooldown(SOUL_BARRIER) - (BULWARK_SOONER if pick(2, 'Bulwark of Souls') else 0.0)

    def rotation(sim):
        if sim.ready('Fel Metamorphosis'):
            return lambda: sim.use('Fel Metamorphosis', metamorphosis, cooldown=D.cooldown(METAMORPHOSIS), gcd=0)
        if sim.ready('Demon Spikes') and (not rune or held() >= 1):
            return lambda: sim.use('Demon Spikes', demon_spikes, cooldown=D.cooldown(DEMON_SPIKES), gcd=0)
        if sim.ready('Immolation Aura'):
            return lambda: sim.use('Immolation Aura', immolation, cooldown=D.cooldown(IMMOLATION))
        if n > 1 and sim.ready('Sigil of Chains'):
            return lambda: sim.use('Sigil of Chains', sigil, cooldown=D.cooldown(SIGIL))
        if sim.ready('Fiery Brand'):
            return lambda: sim.use('Fiery Brand', fiery_brand, cooldown=D.cooldown(FIERY_BRAND))
        if sim.ready('Soul Barrier') and (not rune or held() >= 5):
            return lambda: sim.use('Soul Barrier', soul_barrier, cooldown=barrier_cd)
        if st['points'] >= 5:
            st['finishers'] += 1
            if (n > 1 or pick(2, 'Volatile Souls')) and st['finishers'] % 2 == 1:
                return lambda: sim.use('Spirit Bomb', spirit_bomb)
            return lambda: sim.use('Soul Cleave', soul_cleave)
        if sim.ready('Throw Glaive'):
            return lambda: sim.use('Throw Glaive', throw_glaive, cooldown=D.cooldown(THROW_GLAIVE))
        return lambda: sim.use('Shear', shear)

    sim.start_autos()
    sim.run(rotation)
