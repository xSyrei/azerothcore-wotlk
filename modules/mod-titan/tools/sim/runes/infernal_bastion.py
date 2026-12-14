"""Rune of the Infernal Bastion (88), tank: a NEW rune (the 86-90 dossiers). Demon Hunter, Vengeance: fire and
mitigation.

The Hero tanks as a Vengeance Demon Hunter, as the Soul Reliquary's module (soul_reliquary.py): Shear to 5 points,
then Soul Cleave (and Spirit Bomb in turn on a pack); Immolation Aura (15 sec: 20% of attack power as Fire to all, at
once and each sec for 6 sec), Fiery Brand (60 sec, 50% of attack power; the kit's own 40% for 8 sec is not scored),
Demon Spikes (15 sec, 6 sec, 20% parry), Soul Barrier (30 sec), Sigil of Chains (60 sec, packs), Fel Metamorphosis
(180 sec, 30 sec: 20% more damage) and Throw Glaive (9 sec, 2 enemies) on cooldown. With the rune, Torment (8 sec) is
cast as its Embers come off their 8 sec wait, and Felblade / Chaos Nova on cooldown when an option uses them (their
own effects left out of both runs, as the other tank modules' option abilities).

The rune (src/runes.cpp, BastionTick and the rest of its section): Embers, up to EMBERS_MOST (a stacking buff on the
Hero, fading EMBER_SEC after the newest), each EMBER_LESS less damage taken.
- Gained: while Immolation Aura burns, each enemy melee attack on the Hero, landed, dodged or parried; while Demon
  Spikes is up each parry gives SPIKES_PARRY instead (with or without Immolation Aura); Shear on a branded enemy 1;
  Torment TORMENT_EMBERS (once every TORMENT_EVERY sec).
- Spent: Fiery Brand spends them all, branding its target and one more enemy for every EMBERS_PER_BRAND for
  BRAND_SEC: a branded enemy deals the Hero BRAND_LESS less (on top of the kit's Fiery Brand on its target) and
  burns for BRAND_AP of attack power an Ember spent each second (a rune hit: x2). Sigil of Chains brands every enemy
  it pulls for CHAINED_SEC at the Embers held, spending none.

The tank model is the Echoing Thunder module's (the pack model's incoming, reductions and shields scored; heals fill
only what is missing). Every enemy swings every SWING sec at the sheet's 10% dodge and 10% parry; a pack enemy's share
of the incoming (and so of a brand's reduction) is one in n, as the other tank modules' per-enemy reductions.

Approximations: the pack all within 8 yards of the target (every brand finds its enemies) and never dies in the
fight (a brand never leaps; Brand of Ruin and the burns score damage only); misses are left out (every swing counts);
Fiery Brand waits for BRAND_AT of the most Embers once ready (10 sec at most); Rage and Fury never short.
"""

import data as D
import engine

RUNE, NAME, ROLE, PROFILE = 88, 'Infernal Bastion', 'tank', 'dixecups'
SLOTS = [
    ['Stoked Aura', 'Banked Coals', 'Searing Skin', 'Spiked Embers', 'Felblade Kindling'],
    ['Wide Brand', 'Searing Brand', 'Brand of Ruin', 'Glaive Brand', 'Nova Brand'],
    ['Molten Bulwark', 'Cauterize', 'Smoldering Retreat', 'Brandshield', 'Infernal Form'],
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
        self.shields[name] = [amount, self.sim.t + seconds]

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
            sim.shield(name, used)
        self.missing += damage


# ---- the rune (tuned; src/runes.cpp's BASTION_* constants) -------------------------------------------------------
EMBERS_MOST, EMBER_SEC, EMBER_LESS = 10, 20.0, 0.02
EMBERS_PER_BRAND, SPIKES_PARRY, TORMENT_EMBERS, TORMENT_EVERY = 2, 2, 2, 8.0
BRAND_SEC, CHAINED_SEC, BRAND_LESS, BRAND_AP = 10.0, 4.0, 0.30, 0.04
BRAND_AT = 0.8
# options
STOKED_SEC = 3.0                        # Stoked Aura: Immolation Aura 3 sec longer
BANKED_MOST = 13                        # Banked Coals: 13 Embers
SEARING_SKIN_AP = 0.06                  # Searing Skin: each Ember burns its giver for 6% of attack power
SPIKED_EMBERS = 3                       # Spiked Embers: Demon Spikes 3
FELBLADE_EMBERS = 2                     # Felblade Kindling: Felblade 2
SEARING_BRAND = 1.5                     # Searing Brand: brands burn 50% harder
RUIN_MORE = 0.10                        # Brand of Ruin: branded enemies take 10% more of the Hero's damage
GLAIVE_SEC, NOVA_SEC = 3.0, 6.0         # Glaive Brand / Nova Brand: at the Embers held, none spent
BULWARK_PER, BULWARK_SEC = 0.02, 8.0    # Molten Bulwark: 2% of maximum health an Ember spent (a rune shield: x3)
CAUTERIZE_PER = 0.015                   # Cauterize: 1.5% an Ember spent (a rune heal: x3)
RETREAT_KEPT = 5                        # Smoldering Retreat: 5 of those spent kept
BRANDSHIELD_PER = 0.20                  # Brandshield: Soul Barrier 20% more a branded enemy near
FORM_MOST, FORM_LESS = 20, 0.025        # Infernal Form: in Fel Metamorphosis 20 Embers, 2.5% each

SHEAR, SOUL_CLEAVE, SPIRIT_BOMB = D.rank_at(90124), D.rank_at(90125), 90135
IMMOLATION, FIERY_BRAND, DEMON_SPIKES, SOUL_BARRIER = 90119, 90128, 90127, 90138
SIGIL, METAMORPHOSIS, THROW_GLAIVE, TORMENT, FELBLADE, CHAOS_NOVA = 90132, 90116, 90111, 90129, 90117, 90112
SOUL_CLEAVE_SHARE = 0.75                # hero_resources.cpp, titan_hero_damage_tuning
BARRIER_BASE, BARRIER_PER_POINT = 0.20, 0.05    # demon_hunter.cpp spell_titan_dh_soul_barrier


def simulate(sim, picks):
    global DODGE, PARRY
    DODGE = sim.p.dodge if sim.p.dodge is not None else 0.10
    PARRY = sim.p.parry if sim.p.parry is not None else 0.10
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    tank = Tank(sim)
    hp, ap = sim.p.max_health, sim.p.attack_power
    n = sim.target.count
    st = sim.state
    st.update(points=0, finishers=0, embers=0.0, ember_at=-1e9, torment_at=-1e9, aura_until=-1e9,
              spikes_until=-1e9, meta_until=-1e9, brand_ready_at=None,
              brands=[[-1e9, 0.0] for _ in range(n)])     # each enemy (0: the target): [until, Embers]
    swings = n / SWING

    def form():
        return pick(2, 'Infernal Form') and sim.t < st['meta_until']

    def most():
        if form():
            return FORM_MOST
        return BANKED_MOST if pick(0, 'Banked Coals') else EMBERS_MOST

    def embers():
        if sim.t - st['ember_at'] >= EMBER_SEC - 1e-9:
            st['embers'] = 0.0
        st['embers'] = min(st['embers'], most())
        return st['embers']

    def stoke(count, givers=1.0):
        if not rune or count <= 0:
            return
        st['embers'] = min(most(), embers() + count)
        st['ember_at'] = sim.t
        if pick(0, 'Searing Skin') and givers > 0:
            sim.hit('Searing Skin', SEARING_SKIN_AP * ap * count, 'fire', 'spell', rune=True, landed=1.0)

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
        """The pack's swings as expected values: Embers in Immolation Aura, and parries in Demon Spikes."""
        if not rune:
            return
        spikes = sim.t < st['spikes_until']
        parry = PARRY + (SPIKES_PARRY_MORE if spikes else 0.0)
        if spikes:
            stoke(parry * SPIKES_PARRY + ((1.0 - parry) if sim.t < st['aura_until'] else 0.0))
        elif sim.t < st['aura_until']:
            stoke(1.0)

    def rune_tick(sim):
        """Each tick: the Embers' and the brands' reductions (each enemy one in n of the incoming)."""
        if not rune:
            return
        less = embers() * (FORM_LESS if form() else EMBER_LESS)
        tank.reductions['Embers'] = [min(0.95, less), sim.t + TICK + 1e-6]
        share = sum(1 for i in range(n) if branded(i)) / n
        tank.reductions['Infernal Brand'] = [BRAND_LESS * share, sim.t + TICK + 1e-6]

    def burn_tick(sim):
        if not rune:
            return
        for i in range(n):
            if branded(i) and st['brands'][i][1] > 0:
                burn = BRAND_AP * ap * st['brands'][i][1] * (SEARING_BRAND if pick(1, 'Searing Brand') else 1.0)
                sim.hit('Infernal Brand', burn * ruin(), 'fire', 'spell', rune=True, landed=1.0)

    if rune:
        sim.every(1.0 / swings, swing_tick, first=0.0)
        sim.every(TICK, rune_tick, first=0.0)
        sim.every(1.0, burn_tick, first=1.0)

    def shear(sim):
        sim.hit('Shear', (sim.normalized() + D.effect(SHEAR, 0)) * more_damage(), 'physical', 'melee')
        st['points'] = min(5, st['points'] + 1)
        if branded(0):
            stoke(1)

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
        sim.hit('Immolation Aura', 0.20 * ap * more_damage(), 'fire', 'spell', targets=n)
        for i in range(1, last + 1):
            sim.at(float(i), lambda s: s.hit('Immolation Aura', 0.20 * ap * more_damage(), 'fire', 'spell',
                                             targets=n))

    def fiery_brand(sim):
        sim.hit('Fiery Brand', 0.5 * ap * more_damage(), 'fire', 'spell')
        st['brand_ready_at'] = None
        spent = embers() if rune else 0.0
        if spent <= 0:
            return
        whole = int(spent + 1e-6)
        others = whole if pick(1, 'Wide Brand') else whole // EMBERS_PER_BRAND
        brand(0, spent, BRAND_SEC)
        for i in range(1, min(n, 1 + others)):
            brand(i, spent, BRAND_SEC)
        st['embers'] = min(spent, RETREAT_KEPT) if pick(2, 'Smoldering Retreat') else 0.0
        st['ember_at'] = sim.t
        if pick(2, 'Molten Bulwark'):
            tank.shield('Molten Bulwark', hp * BULWARK_PER * RUNE_SHIELD * spent, BULWARK_SEC)
        if pick(2, 'Cauterize'):
            tank.heal('Cauterize', hp * CAUTERIZE_PER * RUNE_HEALING * spent)

    def demon_spikes(sim):
        st['spikes_until'] = sim.t + D.duration(DEMON_SPIKES)
        if pick(0, 'Spiked Embers'):
            stoke(SPIKED_EMBERS, 0)

    def soul_barrier(sim):
        points, st['points'] = st['points'], 0
        if pick(2, 'Brandshield'):
            near = sum(1 for i in range(n) if branded(i))
            if near:
                base = hp * (BARRIER_BASE + BARRIER_PER_POINT * points)
                tank.shield('Brandshield', base * BRANDSHIELD_PER * near, D.duration(SOUL_BARRIER))

    def sigil(sim):
        def pull(sim):
            for i in range(n):
                brand(i, embers() if rune else 0.0, CHAINED_SEC)
        if rune:
            sim.at(1.5, pull)

    def throw_glaive(sim):
        sim.hit('Throw Glaive', 0.45 * ap * more_damage(), 'physical', 'ranged', targets=min(n, 2))
        if pick(1, 'Glaive Brand'):
            for i in range(min(n, 2)):
                brand(i, embers(), GLAIVE_SEC)

    def torment(sim):
        st['torment_at'] = sim.t
        stoke(TORMENT_EMBERS)

    def felblade(sim):
        stoke(FELBLADE_EMBERS)

    def chaos_nova(sim):
        for i in range(n):
            brand(i, embers(), NOVA_SEC)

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
        if pick(1, 'Nova Brand') and sim.ready('Chaos Nova'):
            return lambda: sim.use('Chaos Nova', chaos_nova, cooldown=D.cooldown(CHAOS_NOVA))
        if rune and sim.ready('Torment') and sim.t - st['torment_at'] >= TORMENT_EVERY - 1e-9 \
                and embers() < most():
            return lambda: sim.use('Torment', torment, cooldown=D.cooldown(TORMENT))
        if pick(0, 'Felblade Kindling') and sim.ready('Felblade'):
            return lambda: sim.use('Felblade', felblade, cooldown=D.cooldown(FELBLADE))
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
