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
(it eats up to 30 more Energy), Shred (one target) or Swipe (Cat) (the pack) otherwise. Fire Blast and Flame Shock
are refused in Cat Form without the rune (CatFormGate).
With the rune: Fire Blast on cooldown once the target bleeds from the Hero's Rake or Rip (the ignition), Flame Shock
on cooldown (its own damage too) for the kindled strike (after Mangle and a bleed for the ignition): Claw (Blazing
Strike) or Swipe (Fiery Explosion), the better of the two for the picks (each run both ways, the higher kept: a player
learns which). Phoenix Claws: Pyroblast (castable in Cat Form with the option: spell_titan_rune_cat_cast) on the
Cinder Wound target whenever its burst is ready (8 sec), its own damage too; played with and without it, the higher
kept (a 5 sec cast in a cat's rotation).

Approximations: hits and procs are expected values; combo points and Energy deterministic. Pack: 5 enemies close
together (every reach of 5 or 8 yards finds them). Blazing Bleed's tick (91466) is a bleed: no armor
(hero_resources.cpp, BLEED_TICKS), Mangle's 30% on it (its bleed mechanic), as on Rake and Rip (taken as the tick is
laid); the rune's Fire and Frost take no armor either. Ferocious Bite's extension of a Cinder Wound: up to 5 sec over
the 6 sec the wound is given (EmberBite passes CinderMs); a new ignition starts it again (CatFireBlast resets the
wound's maximum). Frost Fever for Frozen Embers: Icy Touch (castable in Cat Form) kept up when picked, its damage
counted as '(enabler)'. Melee swings go on through Pyroblast's cast. Tiger's Fury, feral talents and Savage Roar not
modelled; mana not modelled.
Options that do nothing here: Healing Flame (a heal), Ember Rush's speed (its Energy back is modelled).
"""

import dataclasses

import data as D
from engine import Sim
from profiles import MELEE_HYBRID as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 44, "Ember's Wrath", 'damage', 'dixecups'
SLOTS = [
    ['Cinderclaw', 'Wildfire Claws', 'Living Flame', 'Flame Shock Claws', 'Frozen Embers'],
    ['Ember Rush', 'Smoldering Bite', 'Firestorm Pounce', 'Phoenix Claws', 'Wildfire Swipe'],
    ['Ashen Renewal', 'Flame-Tipped Claws', 'Phoenix Scar', 'Healing Flame', 'Burning Rake'],
]

_AP_PART = DIXECUPS.attack_power / 14.0
CAT = dataclasses.replace(DIXECUPS, name='Dixecups (Cat Form)', weapon=tuple(
    [(v - _AP_PART * DIXECUPS.weapon[2]) / DIXECUPS.weapon[2] + _AP_PART for v in DIXECUPS.weapon[:2]] + [1.0]))

PLAYER_POWER = 1.0              # rune_power.cpp:35's 1.3 on a player's non-rune hits: the engine applies it
FERAL = 1.25 * 1.5              # hero_resources.cpp:570 FERAL_SHARE
MANGLE_BLEED = 1.3              # Mangle (Cat) 33982 effect 1: bleeds 30% more

# runes.cpp:1868-1882, 1912-1915
CINDER_SECONDS, EMBER_RUSH_REFUND_SECONDS, BITE_EXTEND, BITE_EXTEND_MOST = 6.0, 6.0, 1.0, 5.0
EMBER_REFUND, ASHEN_ENERGY = 10, 10
SHRED_EMBER_EVERY, FLAME_SPREAD_EVERY, FROZEN_EMBERS_EVERY = 3.0, 8.0, 6.0
WILDFIRE_SWIPE_EVERY, ASHEN_EVERY = 8.0, 8.0
CINDER_AP, CINDER_SP, CINDERCLAW, LIVING_FLAME = 0.7, 1.0, 1.3, 1.15     # rework: 1.5 AP, Cinderclaw 1.4
SHRED_EMBER_AP, WILDFIRE_CLAWS_SHARE, WILDFIRE_ALONE, FS_CLAWS = 0.1, 0.5, 0.25, 0.25
FROZEN_EMBERS_AP, WILDFIRE_SWIPE_SHARE = 0.2, 0.5      # rework: Frozen Embers 0.25
FLAME_TIPPED, PHOENIX_SCAR_AP, BURNING_RAKE = 0.4, 0.2, 0.3     # rework: Phoenix Scar 0.25
WILDFIRE_CLAWS_TARGETS, FIRESTORM_TARGETS = 1000, 1000
EMPOWER_SECONDS, CLAW_DOT_SECONDS = 10.0, 6.0
# rework: 1.0, 0.75, 0.5
CLAW_SECOND_SHARE, CLAW_DOT_AP, NOVA_AP, FIERY_WOUND_SHARE, NOVA_TARGETS = 1.0, 0.6, 0.55, 1.0, 1000
BURNING_RAKE_SECONDS = 6.0      # 91865
PHOENIX_CLAWS_EVERY, PHOENIX_CLAWS_POWER = 8.0, 0.4

MANGLE, SHRED, RAKE, RIP, BITE, CLAW, SWIPE = (D.rank_at(33876), D.rank_at(5221), D.rank_at(1822), D.rank_at(1079),
                                              D.rank_at(22568), D.rank_at(1082), D.rank_at(62078))
FIRE_BLAST, FLAME_SHOCK, IT, FROST_FEVER = D.rank_at(2136), D.rank_at(8050), D.rank_at(45477), 55095
PYROBLAST = D.rank_at(11366)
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
        """A tick at once, the aura a period shorter (Smoldering Bite)."""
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


def play(sim, picks, kindled_swipe, pyroblast=False):
    sim.p = CAT
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(cp=0, mangle_until=-1.0, kindled_until=-1.0, rush_until=-1.0, burning_until=-1.0, shred_at=-99.0,
              spread_at=-99.0, frozen_at=-99.0, swipe_at=-99.0, ashen_at=-99.0, ff_until=-1.0, claws_at=-99.0)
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

    def phoenix_scar(targets):
        def scar(sim):
            if pick(2, 'Phoenix Scar'):
                sim.hit('Phoenix Scar', ap * PHOENIX_SCAR_AP, 'fire', 'spell', targets=targets, rune=True)
        return scar

    rake = Dot(sim, 'Rake', 'bleed', 3.0, rune=False)
    rip = Dot(sim, 'Rip', 'bleed', 2.0, rune=False)
    wound = Dot(sim, 'Cinder Wound', 'fire', 2.0, on_expire=phoenix_scar(1))                   # 91421 on the target
    spread_main = Dot(sim, 'Cinder Wound', 'fire', 2.0, on_expire=phoenix_scar(1))             # 91423 on the target
    spread_others = Dot(sim, 'Cinder Wound', 'fire', 2.0, targets=others, on_expire=phoenix_scar(others))
    blazing = Dot(sim, 'Blazing Bleed', 'bleed', 1.0)                                          # 91466: a bleed
    blazing_others = Dot(sim, 'Blazing Bleed', 'bleed', 1.0, targets=others)
    ff_gen = [0]

    def bleed_mult():
        return MANGLE_BLEED if st['mangle_until'] > sim.t else 1.0

    def bleeding():
        return rake.up() or rip.up() or blazing.up()

    def cp(n=1):
        st['cp'] = min(5, st['cp'] + n)

    def cinder_fresh():
        fresh = ap * CINDER_AP + sp * CINDER_SP
        if pick(0, 'Cinderclaw'):
            fresh *= CINDERCLAW
        elif pick(0, 'Living Flame'):
            fresh *= LIVING_FLAME
        return fresh

    def has_wound():
        return wound.up() or spread_main.up()

    # ---- the kit -----------------------------------------------------------------------------------------------
    def mangle(sim):
        feral('Mangle (Cat)', (sim.weapon() + D.effect(MANGLE, 0)) * D.effect(MANGLE, 2) / 100.0)
        st['mangle_until'] = sim.t + D.duration(MANGLE)
        cp()

    def shred(sim):
        feral('Shred', (sim.weapon() + D.effect(SHRED, 0)) * D.effect(SHRED, 2) / 100.0)
        cp()
        if rune and has_wound() and sim.t - st['shred_at'] >= SHRED_EMBER_EVERY:
            st['shred_at'] = sim.t
            sim.hit('Searing Shred', ap * SHRED_EMBER_AP, 'fire', 'spell', rune=True)

    def rake_cast(sim):
        feral('Rake', D.effect(RAKE, 0) + RAKE_AP * ap)
        rake.set((D.effect(RAKE, 1) + RAKE_TICK_AP * ap) * FERAL, D.duration(RAKE), bleed_mult())
        cp()
        if pick(2, 'Burning Rake') and has_wound():
            st['burning_until'] = sim.t + BURNING_RAKE_SECONDS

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
        if rune:
            target = wound if wound.up() else spread_main
            if target.up():
                target.extend(BITE_EXTEND * points, BITE_EXTEND_MOST, CINDER_SECONDS)
                if pick(1, 'Smoldering Bite'):
                    target.now()

    def claw(sim):
        dealt = feral('Claw', sim.weapon() + D.effect(CLAW, 0))
        cp()
        if st['kindled_until'] > sim.t:
            st['kindled_until'] = -1.0
            more = FLAME_TIPPED if pick(2, 'Flame-Tipped Claws') else 0.0
            if st['burning_until'] > sim.t:
                st['burning_until'] = -1.0
                more += BURNING_RAKE
            if pick(0, 'Flame Shock Claws'):                            # Flame Shock just cast: on the target
                more += FS_CLAWS
            if more:
                sim.hit('Blazing Strike', dealt * more, 'fire', 'spell', rune=True)
            wildfire = pick(0, 'Wildfire Claws')
            seconds = min(WILDFIRE_CLAWS_TARGETS if wildfire else 1, others)
            if seconds:
                sim.hit('Blazing Strike', dealt * (WILDFIRE_CLAWS_SHARE if wildfire else CLAW_SECOND_SHARE), 'fire',
                        'spell', targets=seconds, rune=True)
            elif wildfire:
                sim.hit('Blazing Strike', dealt * WILDFIRE_ALONE, 'fire', 'spell', rune=True)
            blazing.add(ap * CLAW_DOT_AP, CLAW_DOT_SECONDS, bleed_mult())
            if seconds:
                blazing_others.targets = seconds
                blazing_others.add(ap * CLAW_DOT_AP, CLAW_DOT_SECONDS, bleed_mult())

    def swipe(sim):
        feral('Swipe (Cat)', sim.weapon() * D.effect(SWIPE, 0) / 100.0, targets=sim.target.count)
        if st['kindled_until'] > sim.t:
            st['kindled_until'] = -1.0
            n = min(NOVA_TARGETS, sim.target.count)
            sim.hit('Fiery Explosion', ap * NOVA_AP, 'fire', 'spell', targets=n, rune=True)
            half = cinder_fresh() * FIERY_WOUND_SHARE
            spread_main.add(half, CINDER_SECONDS)
            if others:
                spread_others.add(half, CINDER_SECONDS)
        if pick(1, 'Wildfire Swipe') and others and sim.t - st['swipe_at'] >= WILDFIRE_SWIPE_EVERY and has_wound():
            st['swipe_at'] = sim.t
            source = wound if wound.up() else spread_main
            if not spread_others.up():
                spread_others.targets = 1
                spread_others.add(source.left() * WILDFIRE_SWIPE_SHARE, source.until - sim.t)

    # ---- the rune's spells -------------------------------------------------------------------------------------
    def fire_blast(sim):
        sim.hit('Fire Blast', (D.effect(FIRE_BLAST, 0) + D.coefficient(FIRE_BLAST) * sp) * PLAYER_POWER, 'fire',
                'spell')
        if pick(1, 'Ember Rush'):
            st['rush_until'] = sim.t + EMBER_RUSH_REFUND_SECONDS
        if pick(0, 'Frozen Embers') and st['ff_until'] > sim.t and sim.t - st['frozen_at'] >= FROZEN_EMBERS_EVERY:
            st['frozen_at'] = sim.t
            sim.hit('Frozen Embers', ap * FROZEN_EMBERS_AP, 'frost', 'spell', rune=True)
        # Flame Shock is up (cast on cooldown): the spread, 8 sec apart, to enemies without a wound.
        if others and has_wound() and sim.t - st['spread_at'] >= FLAME_SPREAD_EVERY and not spread_others.up():
            st['spread_at'] = sim.t
            source = wound if wound.up() else spread_main
            spread_others.targets = min(FIRESTORM_TARGETS if pick(1, 'Firestorm Pounce') else 1, others)
            spread_others.add(source.left(), source.until - sim.t)
        if bleeding():
            wound.add(cinder_fresh(), CINDER_SECONDS)
            wound.max_dur = CINDER_SECONDS              # a new wound: Ferocious Bite's 5 sec its own again
            if pick(2, 'Ashen Renewal') and sim.t - st['ashen_at'] >= ASHEN_EVERY:
                st['ashen_at'] = sim.t
                sim.gain('energy', ASHEN_ENERGY)

    fs_gen = [0]

    def flame_shock(sim):
        sim.hit('Flame Shock', (D.effect(FLAME_SHOCK, 0) + D.coefficient(FLAME_SHOCK) * sp) * PLAYER_POWER, 'fire',
                'spell')
        fs_gen[0] += 1
        gen = fs_gen[0]
        tick = D.effect(FLAME_SHOCK, 1) + D.coefficient(FLAME_SHOCK, 'dot') * sp
        for i in range(1, 7):
            sim.at(3.0 * i, lambda s: fs_gen[0] == gen and s.hit('Flame Shock', tick * PLAYER_POWER, 'fire', 'dot'))
        st['kindled_until'] = sim.t + EMPOWER_SECONDS

    py_gen = [0]

    def pyroblast_cast(sim):
        sim.hit('Pyroblast', (D.effect(PYROBLAST, 0) + D.coefficient(PYROBLAST) * sp) * PLAYER_POWER, 'fire', 'spell')
        py_gen[0] += 1
        gen = py_gen[0]
        tick = D.effect(PYROBLAST, 1) + D.coefficient(PYROBLAST, 'dot') * sp
        for i in range(1, int(D.duration(PYROBLAST) / 3.0) + 1):
            sim.at(3.0 * i, lambda s: py_gen[0] == gen and s.hit('Pyroblast', tick * PLAYER_POWER, 'fire', 'dot'))
        if has_wound() and sim.t - st['claws_at'] >= PHOENIX_CLAWS_EVERY:
            st['claws_at'] = sim.t
            sim.hit('Phoenix Claws', sp * PHOENIX_CLAWS_POWER, 'fire', 'spell', rune=True)

    def icy_touch(sim):
        st['ff_until'] = sim.t + D.duration(FROST_FEVER)
        sim.hit('Icy Touch (enabler)', (D.effect(IT, 0) + D.coefficient(IT, 'ap') * ap) * PLAYER_POWER, 'frost',
                'spell')
        ff_gen[0] += 1
        gen = ff_gen[0]
        tick = D.effect(FROST_FEVER, 0) + 0.06325 * ap                  # spell_bonus_data 55095
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: ff_gen[0] == gen and s.hit('Frost Fever (enabler)', tick * PLAYER_POWER,
                                                                 'frost', 'dot'))

    def strike(spell, name, effect):
        cost = COST[spell]
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            effect(sim)
            if spell == SHRED and st['rush_until'] > sim.t:
                st['rush_until'] = -1.0
                sim.gain('energy', EMBER_REFUND)
            sim.use(name, gcd=1.0)
        return go

    def rotation(sim):
        t = sim.t
        if rune:
            if sim.ready('Fire Blast') and bleeding():
                return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
            if sim.ready('Flame Shock') and st['kindled_until'] <= t:
                return lambda: sim.use('Flame Shock', flame_shock, cooldown=D.cooldown(FLAME_SHOCK))
            if pick(0, 'Frozen Embers') and st['ff_until'] <= t:
                return lambda: sim.use('Icy Touch', icy_touch)
            if (pyroblast and pick(1, 'Phoenix Claws') and has_wound()
                    and t + D.cast_time(PYROBLAST) - st['claws_at'] >= PHOENIX_CLAWS_EVERY):
                return lambda: sim.use('Pyroblast', pyroblast_cast, cast=D.cast_time(PYROBLAST))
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
    ways = [(swipe, pyro) for swipe in (False, True)
            for pyro in ((False, True) if SLOTS[1][picks[1]] == 'Phoenix Claws' else (False,))]
    best = max(ways, key=lambda way: _trial(sim, picks, way))
    play(sim, picks, *best)


def _trial(sim, picks, way):
    trial = Sim(sim.p, sim.target, sim.duration)
    play(trial, picks, *way)
    return trial.result()['dps']
