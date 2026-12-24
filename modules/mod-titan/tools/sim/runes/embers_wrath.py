"""Rune of Ember's Wrath (44), after its trim (.agents/plans/rune-rework/44_EmbersWrath.md): today's module with the
trimmed numbers (marked "rework"); the baseline (picks None) unchanged.
Rune of Ember's Wrath (44), Cat Form: src/runes.cpp CinderFresh (10643), SpreadCinder (10670), CatFireBlast
(10691), CinderSwipe (10741), EmberClawHit (10757), EmberBite (10779), EmberPyroblast (10800), EmpoweredClaw
(10957), EmpoweredSwipe (11004), CatFormGate (11065), ExtendAura (7251), AddDot (7304); scripts
spell_titan_rune_embers_fire_blast (13894), spell_titan_rune_pyroblast_ember (13195), spell_titan_rune_cat_shock
(13936), spell_titan_rune_cat_cast (13973), spell_titan_rune_cat_strike (14071), spell_titan_rune_ferocious_bite,
spell_titan_rune_cat_swipe, the dot's Phoenix Scar (spell_titan_rune_dot); constants runes.cpp:1868-1915.

The Hero (level 60) in Cat Form: Dixecups' two-hander becomes the cat's paws (Player::CalculateMinMaxDamage: the
weapon's bare damage over its speed, a 1.0 sec swing, attack power at 1.0: the same damage a second); 1028 attack
power, 1797 spell power. Feral abilities 87.5% more (hero_resources.cpp:570), everything a player's 30% more
(rune_power.cpp:35). Energy 10 a second, 100 most; combo points one a builder.
Baseline: Mangle (Cat) kept up (bleeds 30% more), Rake kept up, Rip at 5 points when it is down, else Ferocious Bite
(it eats up to 30 more Energy), Shred (one target) or Swipe (Cat) (the pack) otherwise. Fire Blast is refused in
Cat Form without the rune (CatFormGate).
With the rune (the own-kit pass: no Flame Shock, Pyroblast or Icy Touch): Fire Blast on cooldown once the target
bleeds from the Hero's Rake or Rip (the ignition, which kindles the next Claw or Swipe): Claw (Blazing Strike) or Swipe
(Fiery Explosion), the better of the two for the picks (each run both ways, the higher kept: a player learns which).
Rake or Rip on the wound adds 25% of attack power as Fire, once every 6 sec; Rip makes the wound 1 sec longer a combo
point (5 sec at most); Fire Blast on a wound copies it to one more enemy, once every 8 sec.

Approximations: hits and procs are expected values; combo points and Energy deterministic. Pack: 5 enemies close
together (every reach of 5 or 8 yards finds them). Blazing Bleed's tick (91466) is a bleed: no armor
(hero_resources.cpp, BLEED_TICKS), Mangle's 30% on it (its bleed mechanic), as on Rake and Rip (taken as the tick is
laid); the rune's Fire takes no armor either. Rip's extension of a Cinder Wound: up to 5 sec over the 6 sec the
wound is given; a new ignition starts it again (CatFireBlast resets the wound's maximum). Flashpoint: the spell crit
chance as an expected share of each ignition. Tiger's Fury, feral talents and Savage Roar not modelled; mana not
modelled.
Blazing Strike (2026-12-24) also lays a whole Cinder Wound on its target (as Fiery Explosion does on each it hits):
the kindled Claw for one enemy, the kindled Swipe for a pack.
"""

import dataclasses

import data as D
from engine import Sim
from profiles import MELEE_HYBRID as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 44, "Ember's Wrath", 'damage', 'dixecups'
# Three choices a slot (2026-12-24): the pack, one enemy (the kindled Claw's), the build's play.
SLOTS = [
    ['Searing Rend', 'Phoenix Scar', 'Firestorm Pounce'],
    ['Cinderclaw', 'Flame-Tipped Claws', 'Burning Rake'],
    ['Smoldering Rake', 'Flashpoint', 'Kindled Claws'],
]

_AP_PART = DIXECUPS.attack_power / 14.0
CAT = dataclasses.replace(DIXECUPS, name='Dixecups (Cat Form)', weapon=tuple(
    [(v - _AP_PART * DIXECUPS.weapon[2]) / DIXECUPS.weapon[2] + _AP_PART for v in DIXECUPS.weapon[:2]] + [1.0]))

PLAYER_POWER = 1.0              # rune_power.cpp:35's 1.3 on a player's non-rune hits: the engine applies it
FERAL = 1.25 * 1.5              # hero_resources.cpp:570 FERAL_SHARE
MANGLE_BLEED = 1.3              # Mangle (Cat) 33982 effect 1: bleeds 30% more

# runes.cpp:1868-1882, 1912-1915
CINDER_SECONDS, RIP_EXTEND, RIP_EXTEND_MOST = 6.0, 1.0, 5.0
SEARING_RAKE_EVERY, FLAME_SPREAD_EVERY = 6.0, 8.0     # own kit: Rake or Rip on the wound; Fire Blast's copy
CINDER_AP, CINDER_SP = 0.7, 1.0
SEARING_RAKE_AP = 0.25
EMPOWER_SECONDS, CLAW_DOT_SECONDS = 10.0, 6.0
CLAW_SECOND_SHARE, CLAW_DOT_AP, NOVA_AP, FIERY_WOUND_SHARE, NOVA_TARGETS = 1.0, 0.6, 0.55, 1.0, 1000
BLAZING_WOUND_SHARE = 1.5       # Blazing Strike: a Cinder Wound 50% stronger than a fresh one on its target
# Slot 1, the pack: Searing Rend (Fiery Explosion's Blazing Bleed, 70% of it, on all); Phoenix Scar (a wound running
# out bursts for 35% of attack power on it and every other within 8 yards); Firestorm Pounce (an ignition also lays
# 45% of its Cinder Wound on every other enemy within 8 yards).
PHOENIX_SCAR_AP, FIRESTORM_SHARE, SEARING_REND = 0.35, 0.45, 0.7
# Slot 2, one enemy (the kindled Claw's): Cinderclaw (Blazing Strike's Cinder Wound 65% stronger than a fresh one,
# not 50%); Flame-Tipped Claws (Blazing Strike 80% more, as Fire); Burning Rake (Rake on the wound: the next Blazing
# Strike 85% more).
CINDERCLAW, FLAME_TIPPED, BURNING_RAKE, BURNING_RAKE_SECONDS = 1.1, 0.8, 0.85, 6.0     # 91865
# Slot 3, the play: Smoldering Rake; Flashpoint (a crit's wound 50% stronger); Kindled Claws (every 2nd ignition
# kindles, the kindled strike twice as strong).
FLASHPOINT, KINDLED_CLAWS_EVERY, KINDLED_CLAWS = 1.5, 2, 2.0

MANGLE, SHRED, RAKE, RIP, BITE, CLAW, SWIPE = (D.rank_at(33876), D.rank_at(5221), D.rank_at(1822), D.rank_at(1079),
                                              D.rank_at(22568), D.rank_at(1082), D.rank_at(62078))
FIRE_BLAST = D.rank_at(2136)
COST = {s: D.row(s)[D.F['ManaCost']] for s in (MANGLE, SHRED, RAKE, RIP, BITE, CLAW, SWIPE)}
RAKE_AP, RAKE_TICK_AP = D.coefficient(RAKE, 'ap'), D.coefficient(RAKE, 'ap_dot')       # spell_bonus_data 1822
RIP_PER_POINT = D._float(D.row(RIP)[D.E['ComboPoints']])
BITE_PER_POINT = D._float(D.row(BITE)[D.E['ComboPoints']])
BITE_ENERGY_MULT = D._float(D.row(BITE)[D.E['DamageMultiplier']])     # SpellEffects.cpp:495: ($f1 + AP/410) an Energy


class Dot:
    """A damage over time: a tick each period; AddDot (left + fresh, at most twice fresh; runes.cpp:7290) or a fresh
    cast; its tick timer runs on while it lasts. on_expire: when it runs out by itself."""
    def __init__(self, sim, source, school, period, targets=1, rune=True, on_expire=None):
        self.sim, self.source, self.school, self.period = sim, source, school, period
        self.targets, self.rune, self.on_expire = targets, rune, on_expire
        self.tick, self.until, self.running, self.mult = 0.0, -1.0, False, 1.0
        self.max_dur = 0.0

    def up(self):
        return self.until > self.sim.t + 1e-9

    def left(self):
        return self.tick * int((self.until - self.sim.t) / self.period + 1e-6) if self.up() else 0.0

    def set(self, tick, seconds, mult=1.0):
        was = self.up()
        self.tick, self.until, self.mult = tick, self.sim.t + seconds, mult
        self.max_dur = max(self.max_dur, seconds) if was else seconds
        if not self.running:
            self.running = True
            self.sim.at(self.period, self._tick)

    def add(self, fresh, seconds, mult=1.0):
        total = min(self.left() + fresh, 2.0 * fresh)
        self.set(total / max(1, int(seconds / self.period + 1e-6)), seconds, mult)

    def extend(self, seconds, most, given):
        """ExtendAura with the duration the script gave it (none extended yet when the aura is shorter)."""
        more = min(seconds, most - max(0.0, self.max_dur - given))
        if more > 0 and self.up():
            self.max_dur += more
            self.until += more

    def now(self):
        """A tick at once, the aura a period shorter (Smoldering Rake)."""
        if not self.up():
            return
        self._deal()
        self.until -= self.period
        if not self.up():
            self.until = -1.0                   # removed: no Phoenix Scar

    def _deal(self):
        amount = self.tick * self.mult * (1.0 if self.rune else PLAYER_POWER)
        return self.sim.hit(self.source, amount, self.school, 'dot', targets=self.targets, rune=self.rune)

    def _tick(self, sim):
        if not self.up() and self.until < sim.t - 1e-6:
            self.running = False
            return
        self._deal()
        if self.until > sim.t + 1e-6:
            sim.at(self.period, self._tick)
        else:
            self.running = False
            if self.until > 0 and self.on_expire:
                self.on_expire(sim)


def play(sim, picks, kindled_swipe):
    sim.p = CAT
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(cp=0, mangle_until=-1.0, kindled_until=-1.0, burning_until=-1.0, seared_at=-99.0, spread_at=-99.0,
              ignited=0)
    sim.resource('energy', 100, 100, 10)
    pack = sim.target.count > 1
    others = sim.target.count - 1
    ap, sp = p.attack_power, p.spell_power

    def swing(sim, hand):
        sim.hit('Auto attack', sim.weapon() * PLAYER_POWER, 'physical', 'auto')
        sim.at(sim.hasted(p.weapon[2]), swing, hand)
    sim.at(0.0, swing, 'main')

    def feral(source, amount, targets=1, kind='melee'):
        return sim.hit(source, amount * FERAL * PLAYER_POWER, 'physical', kind, targets=targets)

    def phoenix_scar(wounds):
        """Phoenix Scar: each wound running out bursts on it and every other enemy within 8 yards."""
        def scar(sim):
            if pick(0, 'Phoenix Scar'):
                sim.hit('Phoenix Scar', ap * PHOENIX_SCAR_AP, 'fire', 'spell', targets=wounds() * sim.target.count,
                        rune=True)
        return scar

    rake = Dot(sim, 'Rake', 'bleed', 3.0, rune=False)
    rip = Dot(sim, 'Rip', 'bleed', 2.0, rune=False)
    wound = Dot(sim, 'Cinder Wound', 'fire', 2.0, on_expire=phoenix_scar(lambda: 1))          # 91421 on the target
    spread_main = Dot(sim, 'Cinder Wound', 'fire', 2.0, on_expire=phoenix_scar(lambda: 1))    # 91423 on the target
    spread_others = Dot(sim, 'Cinder Wound', 'fire', 2.0, targets=others,
                        on_expire=phoenix_scar(lambda: spread_others.targets))
    blazing = Dot(sim, 'Blazing Bleed', 'bleed', 1.0)                                          # 91466: a bleed
    blazing_others = Dot(sim, 'Blazing Bleed', 'bleed', 1.0, targets=others)

    def bleed_mult():
        return MANGLE_BLEED if st['mangle_until'] > sim.t else 1.0

    def bleeding():
        return rake.up() or rip.up() or blazing.up()

    def cp(n=1):
        st['cp'] = min(5, st['cp'] + n)

    def cinder_fresh():
        return ap * CINDER_AP + sp * CINDER_SP

    def kindled_more():
        """Kindled Claws: the kindled Blazing Strike or Fiery Explosion twice as strong."""
        return KINDLED_CLAWS if pick(2, 'Kindled Claws') else 1.0

    def has_wound():
        return wound.up() or spread_main.up()

    def the_wound():
        return wound if wound.up() else spread_main

    def searing(sim):                               # Rake or Rip on the wound: 25% of attack power, every 6 sec
        if rune and has_wound() and sim.t - st['seared_at'] >= SEARING_RAKE_EVERY:
            st['seared_at'] = sim.t
            sim.hit('Searing Wound', ap * SEARING_RAKE_AP, 'fire', 'spell', rune=True)

    # ---- the kit -----------------------------------------------------------------------------------------------
    def mangle(sim):
        feral('Mangle (Cat)', (sim.weapon() + D.effect(MANGLE, 0)) * D.effect(MANGLE, 2) / 100.0)
        st['mangle_until'] = sim.t + D.duration(MANGLE)
        cp()

    def shred(sim):
        feral('Shred', (sim.weapon() + D.effect(SHRED, 0)) * D.effect(SHRED, 2) / 100.0)
        cp()

    def rake_cast(sim):
        feral('Rake', D.effect(RAKE, 0) + RAKE_AP * ap)
        rake.set((D.effect(RAKE, 1) + RAKE_TICK_AP * ap) * FERAL, D.duration(RAKE), bleed_mult())
        cp()
        searing(sim)
        if pick(2, 'Smoldering Rake') and has_wound():
            the_wound().now()
        if pick(1, 'Burning Rake') and has_wound():
            st['burning_until'] = sim.t + BURNING_RAKE_SECONDS

    def rip_cast(sim):
        points, st['cp'] = st['cp'], 0
        rip.set((D.effect(RIP, 0) + RIP_PER_POINT * points + ap * points / 100.0) * FERAL, D.duration(RIP),
                bleed_mult())
        searing(sim)
        if rune and has_wound():
            the_wound().extend(RIP_EXTEND * points, RIP_EXTEND_MOST, CINDER_SECONDS)

    def bite(sim):
        points, st['cp'] = st['cp'], 0
        extra = min(30.0, sim.resources['energy'][0])
        sim.spend('energy', extra)
        feral('Ferocious Bite', D.effect(BITE, 0) + BITE_PER_POINT * points + 0.07 * ap * points
              + extra * (BITE_ENERGY_MULT + ap / 410.0))

    def claw(sim):
        dealt = feral('Claw', sim.weapon() + D.effect(CLAW, 0))
        cp()
        if st['kindled_until'] > sim.t:
            st['kindled_until'] = -1.0
            double = kindled_more()
            more = (FLAME_TIPPED if pick(1, 'Flame-Tipped Claws') else 0.0) + (double - 1.0)
            if st['burning_until'] > sim.t:
                st['burning_until'] = -1.0
                more += BURNING_RAKE
            if more:
                sim.hit('Blazing Strike', dealt * more, 'fire', 'spell', rune=True)
            seconds = min(1, others)
            if seconds:
                sim.hit('Blazing Strike', dealt * CLAW_SECOND_SHARE * double, 'fire', 'spell', targets=seconds,
                        rune=True)
            blazing.add(ap * CLAW_DOT_AP * double, CLAW_DOT_SECONDS, bleed_mult())
            if seconds:
                blazing_others.targets = seconds
                blazing_others.add(ap * CLAW_DOT_AP * double, CLAW_DOT_SECONDS, bleed_mult())
            claw_wound = BLAZING_WOUND_SHARE * (CINDERCLAW if pick(1, 'Cinderclaw') else 1.0)
            spread_main.add(cinder_fresh() * claw_wound * double, CINDER_SECONDS)

    def swipe(sim):
        feral('Swipe (Cat)', sim.weapon() * D.effect(SWIPE, 0) / 100.0, targets=sim.target.count)
        if st['kindled_until'] > sim.t:
            st['kindled_until'] = -1.0
            double = kindled_more()
            n = min(NOVA_TARGETS, sim.target.count)
            sim.hit('Fiery Explosion', ap * NOVA_AP * double, 'fire', 'spell', targets=n, rune=True)
            if pick(0, 'Searing Rend'):                                 # Blazing Bleed on every enemy it hits
                rend = ap * CLAW_DOT_AP * SEARING_REND * double
                blazing.add(rend, CLAW_DOT_SECONDS, bleed_mult())
                if others:
                    blazing_others.targets = others
                    blazing_others.add(rend, CLAW_DOT_SECONDS, bleed_mult())
            half = cinder_fresh() * FIERY_WOUND_SHARE * double
            spread_main.add(half, CINDER_SECONDS)
            if others:
                spread_others.targets = others
                spread_others.add(half, CINDER_SECONDS)

    # ---- the rune's spells -------------------------------------------------------------------------------------
    def fire_blast(sim):
        sim.hit('Fire Blast', (D.effect(FIRE_BLAST, 0) + D.coefficient(FIRE_BLAST) * sp) * PLAYER_POWER, 'fire',
                'spell')
        # Fire Blast on a wound: the copy, 8 sec apart, to an enemy without one.
        if others and has_wound() and sim.t - st['spread_at'] >= FLAME_SPREAD_EVERY and not spread_others.up():
            st['spread_at'] = sim.t
            source = wound if wound.up() else spread_main
            spread_others.targets = 1
            spread_others.add(source.left(), source.until - sim.t)
        if bleeding():
            fresh = cinder_fresh()
            if pick(2, 'Flashpoint'):                   # a crit ignites it twice as strong (expected value)
                fresh *= 1.0 + (FLASHPOINT - 1.0) * p.spell_crit
            wound.add(fresh, CINDER_SECONDS)
            wound.max_dur = CINDER_SECONDS              # a new wound: Rip's 5 sec its own again
            if pick(0, 'Firestorm Pounce') and others:  # half of it on every other enemy within 8 yards
                spread_others.targets = others
                spread_others.add(fresh * FIRESTORM_SHARE, CINDER_SECONDS)
            st['ignited'] += 1
            if not pick(2, 'Kindled Claws') or st['ignited'] % KINDLED_CLAWS_EVERY == 0:
                st['kindled_until'] = sim.t + EMPOWER_SECONDS

    def strike(spell, name, effect):
        cost = COST[spell]
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            effect(sim)
            sim.use(name, gcd=1.0)
        return go

    def rotation(sim):
        t = sim.t
        if rune:
            if sim.ready('Fire Blast') and bleeding():
                return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if st['mangle_until'] <= t + 1.0:
            return strike(MANGLE, 'Mangle (Cat)', mangle)
        if rune and not bleeding():
            return strike(RAKE, 'Rake', rake_cast)
        if rune and st['kindled_until'] > t:
            return strike(SWIPE, 'Swipe (Cat)', swipe) if kindled_swipe else strike(CLAW, 'Claw', claw)
        if st['cp'] >= 5:
            if not rip.up():
                return strike(RIP, 'Rip', rip_cast)
            return strike(BITE, 'Ferocious Bite', bite)
        if not rake.up():
            return strike(RAKE, 'Rake', rake_cast)
        return strike(SWIPE, 'Swipe (Cat)', swipe) if pack else strike(SHRED, 'Shred', shred)

    sim.run(rotation)


def simulate(sim, picks):
    if picks is None:
        play(sim, None, False)
        return
    ways = [(swipe,) for swipe in (False, True)]
    best = max(ways, key=lambda way: _trial(sim, picks, way))
    play(sim, picks, *best)


def _trial(sim, picks, way):
    trial = Sim(sim.p, sim.target, sim.duration)
    play(trial, picks, *way)
    return trial.result()['dps']
