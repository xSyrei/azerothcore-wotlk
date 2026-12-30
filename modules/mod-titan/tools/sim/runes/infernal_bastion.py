"""Rune of the Infernal Bastion (88), tank: a NEW rune (the 86-90 dossiers). Demon Hunter, Vengeance: fire and
mitigation.

The Hero tanks as a Vengeance Demon Hunter, as the Soul Reliquary's module (soul_reliquary.py): Shear to 5 points,
then Soul Cleave (and Spirit Bomb in turn on a pack); Immolation Aura (15 sec: 20% of attack power as Fire to all, at
once and each sec for 6 sec), Fiery Brand (60 sec, 50% of attack power; the kit's own 40% for 8 sec is not scored),
Demon Spikes (15 sec, 6 sec, 20% parry), Soul Barrier (30 sec), Sigil of Chains (60 sec, packs), Fel Metamorphosis
(180 sec, 30 sec: 20% more damage) and Throw Glaive (9 sec, 2 enemies) on cooldown.

The rune (src/runes.cpp, BastionTick and the rest of its section): Embers, up to EMBERS_MOST (a stacking buff on the
Hero, fading EMBER_SEC after the newest), each EMBER_LESS less damage taken.
- Gained: while Immolation Aura burns, each enemy melee attack on the Hero, landed, dodged or parried; without it,
  each attack a branded enemy lands; casting Immolation Aura one for each enemy within 8 yards (AURA_EMBERS_MOST at
  most).
- Spent: Fiery Brand spends them all, branding its target and one more enemy for every EMBERS_PER_BRAND for
  BRAND_SEC: a branded enemy deals the Hero BRAND_LESS less (on top of the kit's Fiery Brand on its target) and
  burns for BRAND_HP of maximum health an Ember spent each second (a rune hit: x2; attack power's 4% until
  2026-12-30).

The tank model is the Echoing Thunder module's (the pack model's incoming, reductions and shields scored; heals fill
only what is missing). Every enemy swings every SWING sec at the sheet's 10% dodge and 10% parry; a pack enemy's share
of the incoming (and so of a brand's reduction) is one in n, as the other tank modules' per-enemy reductions.

Approximations: the pack all within 8 yards of the target (every brand finds its enemies) and never dies in the
fight (a brand never leaps; Brand of Ruin and the burns score damage only); misses are left out (every swing counts);
Fiery Brand waits for BRAND_AT of the most Embers once ready (10 sec at most); Rage and Fury never short; Spreading
Brand and Brand Wall find every pack enemy in reach.
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 88, 'Infernal Bastion', 'tank', 'dixecups'
SLOTS = [
    ['Banked Coals', 'Blazing Bastion', 'Brand Wall'],
    ['Molten Bulwark', 'Cauterize', 'Searing Brand'],
    ['Aura Brand', 'Smoldering Retreat', 'Stoked Aura'],
]

# ---- the tank model (as the Echoing Thunder module's) ------------------------------------------------------------
TICK = 0.1
RUNE_SHIELD, RUNE_HEALING = engine.RUNE_SHIELD, engine.RUNE_HEALING
DODGE, PARRY, SWING, SPIKES_PARRY_MORE = 0.10, 0.10, 2.0, 0.20


class Tank:
    def __init__(self, sim):
        self.sim = sim
        self.hp = sim.p.max_health
        self.rate = sim.tank_incoming()
        self.shields = {}           # name -> [left, until]
        self.reductions = {}        # name -> [fraction of all incoming, until]
        self.missing = 0.0
        sim.every(TICK, self._tick)

    def shield(self, name, amount, seconds):
        amount *= self.sim.sustain_planned(name)     # the plan in the shield as it is laid (2026-12-30)
        self.shields[name] = [amount, self.sim.t + seconds]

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
            if fraction > 0:
                sim.reduce(name, fraction, TICK)
                kept *= 1.0 - fraction
        damage = self.rate * self.hp * TICK * kept
        for name, s in sorted(self.shields.items(), key=lambda kv: kv[1][1]):
            if s[1] <= t - 1e-9 or s[0] <= 1e-6:
                del self.shields[name]
                continue
            used = min(s[0], damage)
            s[0] -= used
            damage -= used
            sim.shield_landed(name, used)
        self.missing += damage


# ---- the rune (tuned; src/runes.cpp's BASTION_* constants) -------------------------------------------------------
EMBERS_MOST, EMBER_SEC, EMBER_LESS = 10, 20.0, 0.01
EMBERS_PER_BRAND, AURA_EMBERS_MOST = 2, 3
BRAND_SEC, BRAND_LESS, BRAND_HP = 10.0, 0.30, 0.005     # the burn: 1% of max health for every 2 Embers
# a hit as it lands at most this share of max health, after rune power and the plan (HealthCapped, 2026-12-30 hotfix) (an Ember)
BRAND_HIT = 0.01
BRAND_AT = 0.8
# options
STOKED_SEC = 6.0                        # Stoked Aura: Immolation Aura 6 sec longer
BANKED_MOST = 14                        # Banked Coals: 14 Embers
SEARING_SKIN_HP = 0.007                 # Searing Skin (retired): each Ember burns its giver for 0.7% of health
FANNED_EMBERS, FANNED_OUT = 2, 2.0      # Fanned Embers (retired)
COALS_SEC = 40.0                        # Smoldering Coals (retired)
SEARING_BRAND = 1.5                     # (the old Searing Brand's: retired)
RUIN_MORE = 0.10                        # Brand of Ruin: branded enemies take 10% more of the Hero's damage
SPREAD_EVERY, SPREAD_SEC = 3.0, 3.0     # Spreading Brand: every 3 sec, each brand to one unbranded enemy, 3 sec
AURA_BRAND_SEC = 2.0                    # Aura Brand: Immolation Aura's cast, 2 sec at the Embers held, none spent
BULWARK_PER, BULWARK_SEC = 0.016, 8.0   # Molten Bulwark: 1.6% of maximum health an Ember spent (a rune shield: x3)
CAUTERIZE_PER = 0.015                   # Cauterize: 1.5% an Ember spent (a rune heal: x3)
RETREAT_KEPT = 7                        # Smoldering Retreat: 7 of those spent kept
WALL_BRAND_SEC = 20.0                   # Brand Wall: Fiery Brand's brands 20 sec, and
WALL_PER, WALL_MOST = 0.035, 0.14       # 3.5% less damage taken a branded enemy near, 14% at most
SEARED_MORE, SEARED_SEC = 0.12, 15.0    # Searing Brand: the branded target 42% less (30% + 12%), its brand 15 sec
BLAZING_MOST, BLAZING_LESS = 15, 0.015   # Blazing Bastion: in Immolation Aura 15 Embers, 1.5% each

SHEAR, SOUL_CLEAVE, SPIRIT_BOMB = D.rank_at(90124), D.rank_at(90125), 90135
IMMOLATION, FIERY_BRAND, DEMON_SPIKES, SOUL_BARRIER = 90119, 90128, 90127, 90138
SIGIL, METAMORPHOSIS, THROW_GLAIVE = 90132, 90116, 90111
SOUL_CLEAVE_SHARE = 0.75                # hero_resources.cpp, titan_hero_damage_tuning


def simulate(sim, picks):
    global DODGE, PARRY
    DODGE = sim.p.dodge if sim.p.dodge is not None else 0.10
    PARRY = sim.p.parry if sim.p.parry is not None else 0.10
    rune = picks is not None
    pick = (lambda slot, name: rune and name in [SLOTS[s][picks[s]] for s in range(len(SLOTS))])
    tank = Tank(sim)
    hp, ap = sim.p.max_health, sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(points=0, finishers=0, embers=0.0, ember_at=-1e9, aura_until=-1e9,
              spikes_until=-1e9, meta_until=-1e9, brand_ready_at=None,
              brands=[[-1e9, 0.0] for _ in range(n)])     # each enemy (0: the target): [until, Embers]
    swings = n / SWING

    def form():
        return pick(2, 'Blazing Bastion') and sim.t < st['aura_until']

    def most():
        base = BANKED_MOST if pick(0, 'Banked Coals') else EMBERS_MOST
        return max(base, BLAZING_MOST) if form() else base

    ember_sec = COALS_SEC if pick(0, 'Smoldering Coals') else EMBER_SEC

    def embers():
        if sim.t - st['ember_at'] >= ember_sec - 1e-9:
            st['embers'] = 0.0
        st['embers'] = min(st['embers'], most())
        return st['embers']

    def stoke(count, givers=1.0):
        if not rune or count <= 0:
            return
        st['embers'] = min(most(), embers() + count)
        st['ember_at'] = sim.t
        if pick(0, 'Searing Skin') and givers > 0:
            sim.hit('Searing Skin', SEARING_SKIN_HP * hp * count, 'fire', 'spell', rune=True, landed=1.0)

    def branded(i):
        return sim.t < st['brands'][i][0]

    def brand(i, count, seconds):
        b = st['brands'][i]
        b[1] = max(count, b[1]) if branded(i) else count
        b[0] = max(b[0], sim.t + seconds)

    def ruin():
        if not pick(1, 'Brand of Ruin'):
            return 1.0
        return 1.0 + RUIN_MORE * sum(1 for i in range(n) if branded(i)) / n

    def more_damage():
        return (1.2 if sim.t < st['meta_until'] else 1.0) * ruin()

    def swing_tick(sim):
        """The pack's swings as expected values: Embers in Immolation Aura (Fanned Embers: avoided ones 2), and a
        branded enemy's landed ones without it."""
        if not rune:
            return
        parry = PARRY + (SPIKES_PARRY_MORE if sim.t < st['spikes_until'] else 0.0)
        if sim.t < st['aura_until']:
            stoke(1.0 + ((DODGE + parry) * (FANNED_EMBERS - 1) if pick(0, 'Fanned Embers') else 0.0))
        else:
            stoke((1.0 - DODGE - parry) * sum(1 for i in range(n) if branded(i)) / n
                  + ((DODGE + parry) * FANNED_OUT if pick(0, 'Fanned Embers') else 0.0))

    def rune_tick(sim):
        """Each tick: the Embers' and the brands' reductions (each enemy one in n of the incoming)."""
        if not rune:
            return
        less = embers() * (BLAZING_LESS if form() else EMBER_LESS)
        tank.reductions['Embers'] = [min(0.95, less), sim.t + TICK + 1e-6]
        share = sum(1 for i in range(n) if branded(i)) / n
        if pick(1, 'Searing Brand') and branded(0):
            share += SEARED_MORE / BRAND_LESS / n
        tank.reductions['Infernal Brand'] = [BRAND_LESS * share, sim.t + TICK + 1e-6]
        if pick(2, 'Brand Wall'):
            wall = min(WALL_MOST, WALL_PER * sum(1 for i in range(n) if branded(i)))
            tank.reductions['Brand Wall'] = [wall, sim.t + TICK + 1e-6]

    def spread_tick(sim):
        """Spreading Brand: each brand to one unbranded enemy (the brands at the tick's start)."""
        sources = [st['brands'][i][1] for i in range(n) if branded(i)]
        free = [i for i in range(n) if not branded(i)]
        for count, i in zip(sources, free):
            brand(i, count, SPREAD_SEC)

    def burn_tick(sim):
        if not rune:
            return
        for i in range(n):
            if branded(i) and st['brands'][i][1] > 0:
                burn = BRAND_HP * hp * st['brands'][i][1] * (SEARING_BRAND if pick(1, 'Searing Brand') else 1.0)
                sim.hit('Infernal Brand', burn * ruin(), 'fire', 'spell', rune=True, landed=1.0,
                        cap=BRAND_HIT * hp * st['brands'][i][1])      # HealthCapped (2026-12-30 hotfix)

    if rune:
        sim.every(1.0 / swings, swing_tick, first=0.0)
        sim.every(TICK, rune_tick, first=0.0)
        sim.every(1.0, burn_tick, first=1.0)
        if pick(1, 'Spreading Brand'):
            sim.every(SPREAD_EVERY, spread_tick, first=SPREAD_EVERY)

    def shear(sim):
        sim.hit('Shear', (sim.normalized() + D.effect(SHEAR, 0)) * more_damage(), 'physical', 'melee')
        st['points'] = min(5, st['points'] + 1)

    def soul_cleave(sim):
        points, st['points'] = st['points'], 0
        hit = (D.effect(SOUL_CLEAVE, 0) + 0.75 * ap) * points / 5.0 * SOUL_CLEAVE_SHARE * more_damage()
        sim.hit('Soul Cleave', hit, 'physical', 'melee', targets=min(n, 5))

    def spirit_bomb(sim):
        points, st['points'] = st['points'], 0
        sim.hit('Spirit Bomb', 0.30 * ap * points * more_damage(), 'fire', 'spell', targets=n)

    def immolation(sim):
        last = int(D.duration(IMMOLATION) + (STOKED_SEC if pick(0, 'Stoked Aura') else 0.0))
        st['aura_until'] = sim.t + last
        if pick(1, 'Aura Brand'):
            for i in range(n):
                brand(i, embers(), AURA_BRAND_SEC)
        stoke(min(n, AURA_EMBERS_MOST), 0)
        sim.hit('Immolation Aura', 0.20 * ap * more_damage(), 'fire', 'spell', targets=n)

        def pulse(s, final):
            s.hit('Immolation Aura', 0.20 * ap * more_damage(), 'fire', 'spell', targets=n)
            if final and pick(0, 'Smoldering Coals'):
                stoke(min(n, AURA_EMBERS_MOST), 0)
        for i in range(1, last + 1):
            sim.at(float(i), lambda s, i=i: pulse(s, i == last))

    def fiery_brand(sim):
        sim.hit('Fiery Brand', 0.5 * ap * more_damage(), 'fire', 'spell')
        st['brand_ready_at'] = None
        spent = embers() if rune else 0.0
        if spent <= 0:
            return
        whole = int(spent + 1e-6)
        others = whole if pick(1, 'Wide Brand') else whole // EMBERS_PER_BRAND
        bsec = WALL_BRAND_SEC if pick(2, 'Brand Wall') else BRAND_SEC
        brand(0, spent, max(bsec, SEARED_SEC if pick(1, 'Searing Brand') else 0))
        for i in range(1, min(n, 1 + others)):
            brand(i, spent, bsec)
        st['embers'] = min(spent, RETREAT_KEPT) if pick(2, 'Smoldering Retreat') else 0.0
        st['ember_at'] = sim.t
        if pick(2, 'Molten Bulwark'):
            tank.shield('Molten Bulwark', hp * BULWARK_PER * RUNE_SHIELD * spent, BULWARK_SEC)
        if pick(2, 'Cauterize'):
            tank.heal('Cauterize', hp * CAUTERIZE_PER * RUNE_HEALING * spent)

    def demon_spikes(sim):
        st['spikes_until'] = sim.t + D.duration(DEMON_SPIKES)

    def soul_barrier(sim):
        st['points'] = 0

    def sigil(sim):
        pass

    def throw_glaive(sim):
        sim.hit('Throw Glaive', 0.45 * ap * more_damage(), 'physical', 'ranged', targets=min(n, 2))

    def metamorphosis(sim):
        st['meta_until'] = sim.t + D.duration(METAMORPHOSIS)

    def brand_now():
        if not rune:
            return True
        if st['brand_ready_at'] is None:
            st['brand_ready_at'] = sim.t
        return embers() >= BRAND_AT * most() - 1e-6 or sim.t - st['brand_ready_at'] >= 10.0

    def rotation(sim):
        if sim.ready('Fel Metamorphosis'):
            return lambda: sim.use('Fel Metamorphosis', metamorphosis, cooldown=D.cooldown(METAMORPHOSIS), gcd=0)
        if sim.ready('Demon Spikes'):
            return lambda: sim.use('Demon Spikes', demon_spikes, cooldown=D.cooldown(DEMON_SPIKES), gcd=0)
        if sim.ready('Immolation Aura'):
            return lambda: sim.use('Immolation Aura', immolation, cooldown=D.cooldown(IMMOLATION))
        if n > 1 and sim.ready('Sigil of Chains'):
            return lambda: sim.use('Sigil of Chains', sigil, cooldown=D.cooldown(SIGIL))
        if sim.ready('Fiery Brand') and brand_now():
            return lambda: sim.use('Fiery Brand', fiery_brand, cooldown=D.cooldown(FIERY_BRAND))
        if sim.ready('Soul Barrier') and st['points'] >= 5:
            return lambda: sim.use('Soul Barrier', soul_barrier, cooldown=D.cooldown(SOUL_BARRIER))
        if st['points'] >= 5:
            st['finishers'] += 1
            if n > 1 and st['finishers'] % 2 == 1:
                return lambda: sim.use('Spirit Bomb', spirit_bomb)
            return lambda: sim.use('Soul Cleave', soul_cleave)
        if sim.ready('Throw Glaive'):
            return lambda: sim.use('Throw Glaive', throw_glaive, cooldown=D.cooldown(THROW_GLAIVE))
        return lambda: sim.use('Shear', shear)

    sim.start_autos()
    sim.run(rotation)
