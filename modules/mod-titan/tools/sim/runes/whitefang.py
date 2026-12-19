"""Rune of Whitefang (45), after its rework (.agents/plans/rune-rework/45_Whitefang.md): Glacial Burst (Frost Shock's
chilled Swipe) leaves the core for a slot 3 option (Swift Hunt's place), Killing Frost (an execute) takes Pack of
Winter's place, the shatter's numbers reworked (marked "rework"); the baseline (picks None) unchanged. Execute: an
enemy's health falls evenly over the fight (below 35% for its last 35%).
Rune of Whitefang (45), Cat Form: src/runes.cpp CatIcyTouch (10813), FangFrostbolt (10829), Shatter (10846),
FangBite (10935), EmpoweredClaw (10957), EmpoweredSwipe (11004), CatFormGate (11065), ExtendAura (7251), AddDot
(7304); scripts spell_titan_rune_whitefang_icy_touch (14007), spell_titan_rune_cat_shock (13936),
spell_titan_rune_cat_cast (13973), spell_titan_rune_cat_strike (14071), spell_titan_rune_ferocious_bite,
spell_titan_rune_cat_swipe; constants runes.cpp:1898-1915.

The Hero (level 60) in Cat Form: Dixecups' two-hander becomes the cat's paws (bare damage over its speed, a 1.0 sec
swing, attack power at 1.0); 1028 attack power, 1797 spell power. Feral abilities 87.5% more (hero_resources.cpp:570),
the engine's 1.3 on everything not the rune's. Energy 10 a second, 100 most; combo points one a builder. Icy Touch
(no "not while shapeshifted" rule: castable in Cat Form, rune or not) on the Hero's two Frost runes, each back 10 sec
after it is spent.
Baseline: Icy Touch whenever a Frost rune is up (its damage and Frost Fever), Mangle (Cat) kept up (bleeds 30% more),
Rake kept up, Rip at 5 points when it is down, else Ferocious Bite (it eats up to 30 more Energy), Shred (one target)
or Swipe (Cat) (the pack) otherwise. Frost Shock is refused in Cat Form without the rune (CatFormGate).
With the rune (the own-kit pass: no Frost Shock, Flame Shock, Frostbolt or Moonfire): Icy Touch for Frozen Prey
whenever none is up and a rune is, a second Icy Touch on it (15% more, 2 sec longer, once a mark), then Shred or
Mangle to shatter it (each run both ways, the higher kept: Mangle leaves Frozen Wound, Shred hits harder up front;
Shred on the wound deals its next second at once). Each shatter readies the chilled strike: Claw (Frostfang Strike)
or, with Glacial Burst, Swipe, the better of the two (each run both ways).

Approximations: hits and procs are expected values; combo points and Energy deterministic. Pack: 5 enemies close
together (every 5 or 8 yard reach finds them). Pack Prey's new mark is shattered by the Hero's next Shred or Mangle
as if on the main target. Rime Trail: the main target's Frost Fever ticks on the others for the time it had left.
The rune's Frost does not crit less than the Hero's spells (22%). Feral talents, Tiger's Fury, Savage Roar not
modelled; mana not modelled.
Options that do nothing here: Feast of Winter (a heal), Cold Pursuit's speed (its Energy discount is modelled).
"""

import dataclasses

import data as D
from engine import Sim
from profiles import MELEE_HYBRID as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 45, 'Whitefang', 'damage', 'dixecups'
SLOTS = [
    ["Predator's Fang", 'Killing Frost', 'Glacial Claws', 'Brittle Bones', "Winter's Echo"],
    ['Frozen Wound', 'Cold Blood', 'Stalking Chill', 'Pack Prey', 'Rime Trail'],
    ['Glacial Burst', "Winter's Recovery", 'Lingering Frost', 'Feast of Winter', 'Cold Pursuit'],
]

_AP_PART = DIXECUPS.attack_power / 14.0
CAT = dataclasses.replace(DIXECUPS, name='Dixecups (Cat Form)', weapon=tuple(
    [(v - _AP_PART * DIXECUPS.weapon[2]) / DIXECUPS.weapon[2] + _AP_PART for v in DIXECUPS.weapon[:2]] + [1.0]))

FERAL = 1.25 * 1.5              # hero_resources.cpp:570 FERAL_SHARE
MANGLE_BLEED = 1.3              # Mangle (Cat) 33982 effect 1: bleeds 30% more
RUNE_REGEN = 10.0               # a Death Knight rune's 10 sec (two Frost runes)

# runes.cpp:1898-1905, 1912-1915
PREY_SECONDS, WINTER_WOUND_SECONDS, STALKING_PREY_SECONDS = 16.0, 6.0, 24.0
FANG_REFUND, RECOVERY_EVERY = 8, 9.0      # rework: 10 Energy, 6 sec
SHATTER_AP, WHITEFANG_BONUS, ICEFANG_SHARE = 2.0, 1.15, 0.4
KILLING_FROST_BELOW, KILLING_FROST = 0.35, 1.45    # rework: Killing Frost
FROZEN_WOUND_AP, FROZEN_WOUND_MORE, FANG_COLD_BLOOD_AP, COLD_BLOOD_EVERY = 0.25, 2.0, 0.2, 3.0
GLACIAL_CLAWS_TARGETS = 1000
EMPOWER_SECONDS, CLAW_DOT_SECONDS = 10.0, 6.0
CLAW_SECOND_SHARE, CLAW_DOT_AP, NOVA_AP, NOVA_TARGETS = 1.0, 1.0, 1.0, 8     # rework: Glacial Burst 0.75, no shatter
CHILL_LAST = 5.0                # the rotation: the chilled strike once its chill has under 5 sec left
LINGERING_MORE, LINGERING_SECONDS = 1.3, 10.0       # 91887: the next Shred 30% more (10 sec)
SECOND_TOUCH_CHILL, SECOND_TOUCH_PREY = 1.15, 2.0   # the core: a second Icy Touch on the mark
# ---- the own-kit pass ----
BRITTLE_BONES, WINTERS_ECHO, WINTERS_ECHO_SECONDS = 1.3, 0.3, 3.0
STALKING_STEP, STALKING_STEP_SECONDS, STALKING_MOST = 0.05, 4.0, 0.2
PACK_PREY_SECONDS, PACK_PREY_EVERY = 8.0, 12.0
COLD_PURSUIT, COLD_PURSUIT_SECONDS = 5, 6.0         # 91888: the next Shred or Mangle 5 less Energy (6 sec)

MANGLE, SHRED, RAKE, RIP, BITE, CLAW, SWIPE = (D.rank_at(33876), D.rank_at(5221), D.rank_at(1822), D.rank_at(1079),
                                              D.rank_at(22568), D.rank_at(1082), D.rank_at(62078))
IT, FROST_FEVER = D.rank_at(45477), 55095
COST = {s: D.row(s)[D.F['ManaCost']] for s in (MANGLE, SHRED, RAKE, RIP, BITE, CLAW, SWIPE)}
RAKE_AP, RAKE_TICK_AP = D.coefficient(RAKE, 'ap'), D.coefficient(RAKE, 'ap_dot')       # spell_bonus_data 1822
RIP_PER_POINT = D._float(D.row(RIP)[D.E['ComboPoints']])
BITE_PER_POINT = D._float(D.row(BITE)[D.E['ComboPoints']])
BITE_ENERGY_MULT = D._float(D.row(BITE)[D.E['DamageMultiplier']])     # SpellEffects.cpp:495


class Dot:
    """A damage over time: a tick each period; AddDot (left + fresh, at most twice fresh; runes.cpp:7290) or a fresh
    cast; its tick timer runs on while it lasts."""
    def __init__(self, sim, source, school, period, targets=1, rune=True):
        self.sim, self.source, self.school, self.period = sim, source, school, period
        self.targets, self.rune = targets, rune
        self.tick, self.until, self.running, self.mult = 0.0, -1.0, False, 1.0

    def up(self):
        return self.until > self.sim.t + 1e-9

    def left(self):
        return self.tick * int((self.until - self.sim.t) / self.period + 1e-6) if self.up() else 0.0

    def set(self, tick, seconds, mult=1.0):
        self.tick, self.until, self.mult = tick, self.sim.t + seconds, mult
        if not self.running:
            self.running = True
            self.sim.at(self.period, self._tick)

    def add(self, fresh, seconds):
        total = min(self.left() + fresh, 2.0 * fresh)
        self.set(total / max(1, int(seconds / self.period + 1e-6)), seconds)

    def now(self):
        """Shred on the Frozen Wound: its next tick at once, the aura a period shorter."""
        if not self.up():
            return
        self._deal()
        self.until -= self.period
        if not self.up():
            self.until = -1.0

    def _deal(self):
        return self.sim.hit(self.source, self.tick * self.mult, self.school, 'dot', targets=self.targets,
                            rune=self.rune)

    def _tick(self, sim):
        if not self.up() and self.until < sim.t - 1e-6:
            self.running = False
            return
        self._deal()
        if self.until > sim.t + 1e-6:
            sim.at(self.period, self._tick)
        else:
            self.running = False


def play(sim, picks, chilled_swipe, mangle_shatter=False, chill_last=0.0):
    sim.p = CAT
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(cp=0, mangle_until=-1.0, prey_until=-1.0, prey_at=-1.0, frostbitten_until=-1.0, lingering_until=-1.0,
              recovery_at=-99.0, runes=[0.0, 0.0], chilled=False, chill_used=False, pursuit_until=-1.0,
              ff_until=-1.0, cold_blood_at=-99.0, pack_prey_at=-99.0)
    sim.resource('energy', 100, 100, 10)
    pack = sim.target.count > 1
    others = sim.target.count - 1
    ap = p.attack_power

    def swing(sim, hand):
        sim.hit('Auto attack', sim.weapon(), 'physical', 'auto')
        sim.at(sim.hasted(p.weapon[2]), swing, hand)
    sim.at(0.0, swing, 'main')

    def feral(source, amount, targets=1):
        return sim.hit(source, amount * FERAL, 'physical', 'melee', targets=targets)

    rake = Dot(sim, 'Rake', 'bleed', 3.0, rune=False)
    rip = Dot(sim, 'Rip', 'bleed', 2.0, rune=False)
    winter = Dot(sim, 'Frozen Wound', 'frost', 1.0)                        # 91444 / 91445
    frostbite = Dot(sim, 'Frostbite', 'frost', 1.0)                        # 91470 / 91471
    frostbite_other = Dot(sim, 'Frostbite', 'frost', 1.0, targets=min(1, others))
    ff_gen = [0]

    def bleed_mult():
        return MANGLE_BLEED if st['mangle_until'] > sim.t else 1.0

    def cp(n=1):
        st['cp'] = min(5, st['cp'] + n)

    # ---- the shatter -----------------------------------------------------------------------------------------
    def ff_left():
        """Frost Fever's damage still to come on the main target (its ticks left)."""
        if st['ff_until'] <= sim.t:
            return 0.0
        return ff_tick() * int((st['ff_until'] - sim.t) / 3.0 + 1e-6)

    def shatter(sim, mangled):
        damage = ap * SHATTER_AP
        if pick(0, "Predator's Fang"):
            damage *= WHITEFANG_BONUS
        if pick(0, 'Killing Frost') and sim.t >= sim.duration * (1.0 - KILLING_FROST_BELOW):
            damage *= KILLING_FROST
        if st['chilled']:
            damage *= SECOND_TOUCH_CHILL
        st['chilled'] = False
        if pick(1, 'Stalking Chill') and st['prey_at'] >= 0:
            steps = int((sim.t - st['prey_at']) / STALKING_STEP_SECONDS + 1e-6)
            damage *= 1.0 + min(STALKING_MOST, STALKING_STEP * steps)
        dealt = sim.hit('Shatter', damage, 'frost', 'spell', rune=True)
        if pick(0, 'Glacial Claws') and others:
            sim.hit('Shatter', damage * ICEFANG_SHARE, 'frost', 'spell', targets=min(GLACIAL_CLAWS_TARGETS, others),
                    rune=True)
        if pick(0, "Winter's Echo"):
            sim.at(WINTERS_ECHO_SECONDS, lambda s: s.hit("Winter's Echo", damage * WINTERS_ECHO, 'frost', 'spell',
                                                         rune=True))
        if pick(1, 'Rime Trail') and others and st['ff_until'] > sim.t:
            sim.hit('Frost Fever (Rime Trail)', ff_left(), 'frost', 'dot', targets=others)
        if pick(0, 'Brittle Bones') and st['ff_until'] > sim.t:
            sim.hit('Brittle Bones', ff_left() * BRITTLE_BONES, 'frost', 'spell', rune=True)
            st['ff_until'] = -1.0
            ff_gen[0] += 1                                  # used up: its ticks stop
        if mangled:                                         # a shatter from Mangle leaves the wound
            winter.add(ap * FROZEN_WOUND_AP * (FROZEN_WOUND_MORE if pick(1, 'Frozen Wound') else 1.0),
                       WINTER_WOUND_SECONDS)
        st['frostbitten_until'] = sim.t + EMPOWER_SECONDS   # the chilled Claw (Glacial Burst: or Swipe)
        if pick(2, "Winter's Recovery") and sim.t - st['recovery_at'] >= RECOVERY_EVERY:
            st['recovery_at'] = sim.t
            sim.gain('energy', FANG_REFUND)
        if pick(2, 'Lingering Frost'):
            st['lingering_until'] = sim.t + LINGERING_SECONDS
        if pick(1, 'Pack Prey') and others and sim.t - st['pack_prey_at'] >= PACK_PREY_EVERY:
            st['pack_prey_at'] = sim.t
            st['prey_until'], st['prey_at'], st['chill_used'] = sim.t + PACK_PREY_SECONDS, sim.t, False
        return dealt

    def struck(sim, mangled):
        """A Shred or Mangle on the main target: its mark shattered."""
        if rune and st['prey_until'] > sim.t:
            st['prey_until'] = -1.0
            shatter(sim, mangled)

    # ---- the kit -----------------------------------------------------------------------------------------------
    def mangle(sim):
        feral('Mangle (Cat)', (sim.weapon() + D.effect(MANGLE, 0)) * D.effect(MANGLE, 2) / 100.0)
        st['mangle_until'] = sim.t + D.duration(MANGLE)
        cp()
        struck(sim, True)

    def shred(sim):
        more = 1.0
        if st['lingering_until'] > sim.t:
            st['lingering_until'] = -1.0
            more = LINGERING_MORE
        feral('Shred', (sim.weapon() + D.effect(SHRED, 0)) * D.effect(SHRED, 2) / 100.0 * more)
        cp()
        if rune and winter.up():                            # Shred on the Frozen Wound: its next second at once
            if pick(1, 'Cold Blood') and sim.t - st['cold_blood_at'] >= COLD_BLOOD_EVERY:
                st['cold_blood_at'] = sim.t
                sim.hit('Cold Blood', ap * FANG_COLD_BLOOD_AP, 'frost', 'spell', rune=True)
            winter.now()
        struck(sim, False)

    def rake_cast(sim):
        feral('Rake', D.effect(RAKE, 0) + RAKE_AP * ap)
        rake.set((D.effect(RAKE, 1) + RAKE_TICK_AP * ap) * FERAL, D.duration(RAKE), bleed_mult())
        cp()

    def rip_cast(sim):
        points, st['cp'] = st['cp'], 0
        rip.set((D.effect(RIP, 0) + RIP_PER_POINT * points + ap * points / 100.0) * FERAL, D.duration(RIP),
                bleed_mult())

    def bite(sim):
        points, st['cp'] = st['cp'], 0
        extra = min(30.0, sim.resources['energy'][0])
        sim.spend('energy', extra)
        feral('Ferocious Bite', D.effect(BITE, 0) + BITE_PER_POINT * points + 0.07 * ap * points
              + extra * (BITE_ENERGY_MULT + ap / 410.0))

    def claw(sim):
        dealt = feral('Claw', sim.weapon() + D.effect(CLAW, 0))
        cp()
        if st['frostbitten_until'] > sim.t:
            st['frostbitten_until'] = -1.0
            if others:
                sim.hit('Frostfang Strike', dealt * CLAW_SECOND_SHARE, 'frost', 'spell', rune=True)
                frostbite_other.add(ap * CLAW_DOT_AP, CLAW_DOT_SECONDS)
            frostbite.add(ap * CLAW_DOT_AP, CLAW_DOT_SECONDS)

    def swipe(sim):
        feral('Swipe (Cat)', sim.weapon() * D.effect(SWIPE, 0) / 100.0, targets=sim.target.count)
        if st['frostbitten_until'] > sim.t:
            st['frostbitten_until'] = -1.0
            sim.hit('Glacial Burst', ap * NOVA_AP, 'frost', 'spell', targets=min(NOVA_TARGETS, sim.target.count),
                    rune=True)
            # rework: Glacial Burst no longer shatters (the shatter is the Shred's)

    def ff_tick():
        return D.effect(FROST_FEVER, 0) + 0.06325 * ap                  # spell_bonus_data 55095

    def icy_touch(sim):
        runes = st['runes']
        i = 0 if runes[0] <= runes[1] else 1
        runes[i] = sim.t + RUNE_REGEN
        sim.hit('Icy Touch', D.effect(IT, 0) + D.coefficient(IT, 'ap') * ap, 'frost', 'spell')
        ff_gen[0] += 1
        gen = ff_gen[0]
        tick = ff_tick()
        st['ff_until'] = sim.t + 15.0
        for k in range(1, 6):
            sim.at(3.0 * k, lambda s: ff_gen[0] == gen and s.hit('Frost Fever', tick, 'frost', 'dot'))
        if not rune:
            return
        if pick(2, 'Cold Pursuit'):
            st['pursuit_until'] = sim.t + COLD_PURSUIT_SECONDS
        if st['prey_until'] > sim.t:                        # a second Icy Touch on the mark, once a mark
            if not st['chill_used']:
                st['chill_used'] = st['chilled'] = True
                st['prey_until'] += SECOND_TOUCH_PREY
            return
        st['prey_until'] = sim.t + (STALKING_PREY_SECONDS if pick(1, 'Stalking Chill') else PREY_SECONDS)
        st['prey_at'] = sim.t
        st['chilled'] = st['chill_used'] = False

    def strike(spell, name, effect):
        cost = COST[spell]
        if spell in (SHRED, MANGLE) and st['pursuit_until'] > sim.t:  # Cold Pursuit: spent by the Shred or Mangle
            cost -= COLD_PURSUIT
            effect = (lambda e: lambda s: (st.update(pursuit_until=-1.0), e(s)))(effect)
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            effect(sim)
            sim.use(name, gcd=1.0)
        return go

    def rune_up():
        return min(st['runes']) <= sim.t + 1e-9

    def rotation(sim):
        t = sim.t
        if rune_up() and (not rune or st['prey_until'] <= t or not st['chill_used']):
            return lambda: sim.use('Icy Touch', icy_touch)
        if st['mangle_until'] <= t + 1.0:
            return strike(MANGLE, 'Mangle (Cat)', mangle)
        if not rake.up():
            return strike(RAKE, 'Rake', rake_cast)
        if rune and st['prey_until'] > t and not (t < st['frostbitten_until'] < t + chill_last):
            if mangle_shatter:                                    # the shatter first: Mangle for the wound
                return strike(MANGLE, 'Mangle (Cat)', mangle)
            return strike(SHRED, 'Shred', shred)
        if rune and st['frostbitten_until'] > t:
            return strike(SWIPE, 'Swipe (Cat)', swipe) if chilled_swipe else strike(CLAW, 'Claw', claw)
        if st['cp'] >= 5:
            if not rip.up():
                return strike(RIP, 'Rip', rip_cast)
            return strike(BITE, 'Ferocious Bite', bite)
        return strike(SWIPE, 'Swipe (Cat)', swipe) if pack else strike(SHRED, 'Shred', shred)

    sim.run(rotation)


def simulate(sim, picks):
    if picks is None:
        play(sim, None, False)
        return
    names = [SLOTS[i][k] for i, k in enumerate(picks)]
    burst = 'Glacial Burst' in names                    # rework: the chilled Swipe only with Glacial Burst
    ways = [(swipe, mangled, last) for swipe in ((False, True) if burst else (False,))
            for mangled in (False, True) for last in (0.0, CHILL_LAST)]
    best = max(ways, key=lambda way: _trial(sim, picks, way))
    play(sim, picks, *best)


def _trial(sim, picks, way):
    trial = Sim(sim.p, sim.target, sim.duration)
    play(trial, picks, *way)
    return trial.result()['dps']
