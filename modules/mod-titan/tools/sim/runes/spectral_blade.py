"""Rune of the Spectral Blade (32), rogue, after its light touch (the phantom 290%, its sweep, Phantom Rush 8 sec;
marked "rework"): src/runes.cpp QueuePhantom (6993), Phantom (6935), PhantomBlow (6877),
PhantomAftermath (6892); Eviscerate's script spell_titan_rune_eviscerate (14324), Backstab's mark
spell_titan_rune_marked_strike (14344); constants runes.cpp:1451-1471.

The Hero (level 60) duel-wields daggers (Backstab needs one): a local copy of Dixecups, same 1028 attack power, the
two-hander's bare damage per second on each 1.8 sec dagger (241.7-330.0 with attack power), dual wield's 24% miss on
swings. Rotation: the baseline Slice and Dice at 5 points when it has under 2 sec left (else Eviscerate); with the rune
every finisher is Eviscerate (Energy-starved without talents: one finisher in ~20 sec, and the phantom makes it worth
far more than Slice and Dice's 40% swing speed); Shadow Word: Pain kept up (the core's Phantom Wound reads it; in the
baseline too), Sinister Strike to 5 combo points (with the rune: Backstab as the 5th, to mark for the phantom),
Eviscerate at 5. Energy 10 a second, 100 most; combo points one a builder.

The phantom: 2.9x Eviscerate's damage as dealt (GetHitDamage in AfterHit: after armor, crit and the Hero's 1.3 and
1.3; runes.cpp:14332), Shadow (90981: no armor), it cannot crit, then rune power doubles it. Its sweep: up to 2
others within 8 yards for 30% of it (PhantomSweep; Shadow Cleave 3 for 40%; Thousand Cuts sweeps a third with each
cut, modelled as one sweep). Phantom Rush: Energy regenerating twice as fast for 8 sec on every phantom.

Approximations: hits and procs are expected values; combo points and Energy are deterministic (a missed builder
still gives its point). Enablers of the cross-class options are kept up only when that option is picked (their own
damage counted: Icy Touch + Frost Fever, Flame Shock, Corruption, Rend; Hunter's Mark is cast before the pull):
'... (enabler)' in the breakdown. Pack: 5 enemies within 8 yards of the victim. The phantom never misses its victim
(it does not die). Rogue talents and poisons not modelled. Mana not modelled.
Options that do nothing here: Death Follows (the victim never dies first), Vanishing Act (speed), Restoring Phantom
(a heal).
"""

import dataclasses

import data as D
from profiles import MELEE_HYBRID as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 32, 'Spectral Blade', 'damage', 'dixecups'
SLOTS = [
    ['Executioner', 'Thousand Cuts', 'Shadow Cleave', 'Frost Phantom', 'Flame Phantom'],
    ['Fatal Opening', 'Perfect Ambush', 'Open Wound', 'Marked Execution', 'Corrupted Blade'],
    ['Death Follows', 'Vanishing Act', 'Marked for Murder', 'Restoring Phantom', 'Bleeding Follow-Through'],
]

# Daggers: the two-hander's (443-605, 3.3 sec, 1028 attack power in it) bare damage a second at 1.8 sec.
_BARE = [(v - DIXECUPS.attack_power / 14.0 * 3.3) * 1.8 / 3.3 + DIXECUPS.attack_power / 14.0 * 1.8
         for v in DIXECUPS.weapon[:2]]
ROGUE = dataclasses.replace(DIXECUPS, name='Dixecups (daggers)', weapon=(_BARE[0], _BARE[1], 1.8),
                            offhand=(_BARE[0], _BARE[1], 1.8))
DAGGER_NORMALIZED = 1.7
USE_SND = True           # the baseline's Slice and Dice (the rune's rotation spends every finisher on Eviscerate)

PLAYER_POWER = 1.0              # rune_power.cpp:35's 1.3 on a player's non-rune hits: the engine applies it
ROGUE_SHARE = 1.3               # hero_resources.cpp:570: every Rogue ability 30% more

# runes.cpp:1451-1471
PHANTOM_RUSH = 8.0              # rework: 4
PHANTOM_SHARE, EXECUTIONER, THOUSAND_CUTS, CLEAVE_SHARE = 2.9, 1.3, 1.15, 0.4    # rework: 2.0, 1.4, 0.5
CORE_CLEAVE_SHARE, CORE_CLEAVE_TARGETS = 0.3, 1000  # rework: the phantom's sweep (new, core)
PATIENT_KILLER, OPEN_WOUND = 1.3, 1.2          # rework: 1.4
PHANTOM_DELAY, QUICK_DEATH, PATIENT_KILLER_DELAY, CUT_SPACING, CUTS = 0.6, 0.1, 2.0, 0.2, 3
OPEN_WOUND_SECONDS, OPEN_WOUND_TICKS = 4.0, 4
CLEAVE_TARGETS = 1000              # rework: (Shadow Cleave: 3 others for 40%, instead of the core's 2 for 30%)
BACKSTAB_MARK_SECONDS, PHANTOM_DOT_SECONDS = 6.0, 6.0
BACKSTAB_MARK, MARKED_FOR_MURDER, PHANTOM_WOUND_SHARE, FROST_PHANTOM = 1.25, 1.4, 0.2, 0.2
FLAME_PHANTOM, MARKED_EXECUTION, CORRUPTED_SHARE = 0.2, 0.5, 0.25
OPENING_DISCOUNT, OPENING_SECONDS = 10, 6.0     # 91742 / 91743: -10 Energy (spell mod), 6 sec
BLEEDING_FOLLOW = 1.2                           # 91744: +20%, 6 sec

SS, BS, EVIS, SND = D.rank_at(1752), D.rank_at(53), D.rank_at(2098), D.rank_at(5171)
SWP, IT, FROST_FEVER, FS, CORR, REND = (D.rank_at(589), D.rank_at(45477), 55095, D.rank_at(8050), D.rank_at(172),
                                        D.rank_at(772))
SND_HASTE = D.effect(SND, 1) / 100.0
ENERGY = {SS: 30, BS: D.row(BS)[D.F['ManaCost']], EVIS: D.row(EVIS)[D.F['ManaCost']], SND: D.row(SND)[D.F['ManaCost']]}
EVIS_PER_POINT = D._float(D.row(EVIS)[D.E['ComboPoints']])      # 170 a combo point
EVIS_AP = 0.07                                                   # SpellEffects.cpp:570: 7% AP a combo point


class Dot:
    """A damage over time of the core's AddDot / Lasting (runes.cpp:7290, 4196): a tick each period, its tick and
    duration renewed on the existing aura (its tick timer runs on)."""
    def __init__(self, sim, source, school, period=1.0, targets=1, rune=True):
        self.sim, self.source, self.school, self.period, self.targets, self.rune = (sim, source, school, period,
                                                                                    targets, rune)
        self.tick, self.until, self.running = 0.0, -1.0, False

    def left(self):
        if self.until <= self.sim.t + 1e-9:
            return 0.0
        return self.tick * int((self.until - self.sim.t) / self.period + 1e-6)

    def set(self, tick, seconds):
        self.tick, self.until = tick, self.sim.t + seconds
        if not self.running:
            self.running = True
            self.sim.at(self.period, self._tick)

    def add(self, fresh, seconds):
        """AddDot: what is left plus fresh, at most twice fresh."""
        total = min(self.left() + fresh, 2.0 * fresh)
        self.set(total / max(1, int(seconds / self.period)), seconds)

    def _tick(self, sim):
        if self.until < sim.t - 1e-6:
            self.running = False
            return
        hit = sim.hit(self.source, self.tick * (1.0 if self.rune else PLAYER_POWER), self.school, 'dot',
                      targets=self.targets, rune=self.rune)
        if self.until > sim.t + 1e-6:
            sim.at(self.period, self._tick)
        else:
            self.running = False
        return hit


def simulate(sim, picks):
    sim.p = ROGUE
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    st.update(cp=0, rush_until=-1.0, snd_until=-1.0, mark_until=-1.0, opening_until=-1.0, fatal_until=-1.0,
              follow_until=-1.0)
    sim.resource('energy', 100, 100, 10)
    others = sim.target.count - 1

    def regen(sim):
        sim.resources['energy'][2] = 20.0 if st['rush_until'] > sim.t + 1e-9 else 10.0

    # ---- autos (own loop: Slice and Dice's attack speed) ----------------------------------------------------------
    def swing(sim, hand):
        w = p.weapon if hand == 'main' else p.offhand
        sim.hit('Auto attack', sim.weapon(hand) * (0.5 if hand == 'off' else 1.0) * PLAYER_POWER, 'physical', 'auto')
        speed = 1.0 + (SND_HASTE if st['snd_until'] > sim.t else 0.0)
        sim.at(sim.hasted(w[2]) / speed, swing, hand)
    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- dots: Shadow Word: Pain (both), the rune's ----------------------------------------------------------------
    swp_tick = D.effect(SWP, 0) + D.coefficient(SWP, 'dot') * p.spell_power
    swp = {'until': -1.0}
    phantom_wound = Dot(sim, 'Phantom Wound', 'shadow')
    corrupted = Dot(sim, 'Corrupted Blade', 'shadow')
    open_wounds = Dot(sim, 'Open Wound', 'bleed')               # 90984 ignores armor (hero_resources.cpp)
    open_cleave = Dot(sim, 'Open Wound', 'bleed', targets=min(CLEAVE_TARGETS, others))
    open_core = Dot(sim, 'Open Wound', 'bleed', targets=min(CORE_CLEAVE_TARGETS, others))
    open_marked = Dot(sim, 'Open Wound', 'bleed', targets=min(1, others))
    enab = {'ff': -1.0, 'fs': -1.0, 'corr': -1.0, 'rend': -1.0}

    gens = {}

    def ticking(key, source, tick, ticks, period, school):
        """A core damage over time (re)cast: its ticks from now, the earlier cast's left ones gone."""
        gens[key] = gens.get(key, 0) + 1
        gen = gens[key]
        for i in range(1, ticks + 1):
            sim.at(period * i, lambda s: gens[key] == gen and s.hit(source, tick * PLAYER_POWER, school, 'dot'))

    def cast_swp(sim):
        swp['until'] = sim.t + D.duration(SWP)
        ticking('swp', 'Shadow Word: Pain', swp_tick, 6, 3.0, 'shadow')

    # ---- the phantom ---------------------------------------------------------------------------------------------
    def blow(sim, amount, targets=1, dot=None):
        if not targets:
            return
        if pick(1, 'Open Wound'):
            (dot or open_wounds).set(amount / OPEN_WOUND_TICKS, OPEN_WOUND_SECONDS)
        else:
            sim.hit('Phantom Strike', amount, 'shadow', 'spell', targets=targets, rune=True, can_crit=False)

    def phantom(sim, amount):
        if st['mark_until'] > sim.t:
            st['mark_until'] = -1.0
            amount *= MARKED_FOR_MURDER if pick(2, 'Marked for Murder') else BACKSTAB_MARK
        if pick(0, 'Executioner'):
            blow(sim, amount * EXECUTIONER)
        elif pick(0, 'Thousand Cuts') and not pick(1, 'Open Wound'):
            cut = amount * THOUSAND_CUTS / CUTS
            for i in range(CUTS):
                sim.at(i * CUT_SPACING, lambda s: blow(s, cut))
        elif pick(0, 'Thousand Cuts'):
            blow(sim, amount * THOUSAND_CUTS)
        else:
            blow(sim, amount)
        if pick(0, 'Shadow Cleave'):
            blow(sim, amount * CLEAVE_SHARE, min(CLEAVE_TARGETS, others), open_cleave)
        elif others:
            blow(sim, amount * CORE_CLEAVE_SHARE, min(CORE_CLEAVE_TARGETS, others), open_core)
        st['rush_until'] = sim.t + PHANTOM_RUSH
        regen(sim)
        sim.at(PHANTOM_RUSH + 1e-6, regen)
        # The aftermath (amount: the mark's in, the option's not).
        st['opening_until'] = sim.t + OPENING_SECONDS
        if pick(1, 'Fatal Opening'):
            st['fatal_until'] = sim.t + OPENING_SECONDS
        if swp['until'] > sim.t:
            phantom_wound.add(amount * PHANTOM_WOUND_SHARE, PHANTOM_DOT_SECONDS)
        if pick(0, 'Frost Phantom') and enab['ff'] > sim.t:
            sim.hit('Frost Phantom', p.attack_power * FROST_PHANTOM, 'frost', 'spell', rune=True)
        if pick(0, 'Flame Phantom') and enab['fs'] > sim.t:
            sim.hit('Flame Phantom', max(p.spell_power, D.effect(EVIS, 0)) * FLAME_PHANTOM, 'fire', 'spell',
                    rune=True)
        if pick(1, 'Marked Execution') and others:
            blow(sim, amount * MARKED_EXECUTION, 1, open_marked)
        if pick(1, 'Corrupted Blade') and enab['corr'] > sim.t:
            corrupted.add(amount * CORRUPTED_SHARE, PHANTOM_DOT_SECONDS)
        if pick(2, 'Bleeding Follow-Through') and enab['rend'] > sim.t:
            st['follow_until'] = sim.t + OPENING_SECONDS

    # ---- the kit -----------------------------------------------------------------------------------------------
    def builder_cost(spell):
        cost = ENERGY[spell]
        if spell == SS and st['opening_until'] > sim.t:
            cost -= OPENING_DISCOUNT
        if st['fatal_until'] > sim.t:
            cost -= OPENING_DISCOUNT
        return cost

    def builder(spell):
        cost = builder_cost(spell)
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            if spell == SS and st['opening_until'] > sim.t:
                st['opening_until'] = -1.0
            st['fatal_until'] = -1.0
            if spell == SS:
                more = BLEEDING_FOLLOW if st['follow_until'] > sim.t else 1.0
                st['follow_until'] = -1.0
                sim.hit('Sinister Strike', (sim.normalized('main', DAGGER_NORMALIZED) + D.effect(SS, 0)) * more
                        * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
            else:
                sim.hit('Backstab', (sim.normalized('main', DAGGER_NORMALIZED) + D.effect(BS, 0))
                        * D.effect(BS, 1) / 100.0 * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
                if rune:
                    st['mark_until'] = sim.t + BACKSTAB_MARK_SECONDS
            st['cp'] = min(5, st['cp'] + 1)
            sim.use('Sinister Strike' if spell == SS else 'Backstab', gcd=1.0)
        return go

    def eviscerate():
        if not sim.has('energy', ENERGY[EVIS]):
            return None

        def go():
            sim.spend('energy', ENERGY[EVIS])
            cp, st['cp'] = st['cp'], 0
            dealt = sim.hit('Eviscerate', (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * p.attack_power * cp)
                            * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
            if rune:
                amount = dealt * PHANTOM_SHARE
                delay = PHANTOM_DELAY
                if pick(1, 'Fatal Opening'):
                    delay = QUICK_DEATH
                elif pick(1, 'Perfect Ambush'):
                    delay, amount = PATIENT_KILLER_DELAY, amount * PATIENT_KILLER
                elif pick(1, 'Open Wound'):
                    amount *= OPEN_WOUND
                sim.at(delay, lambda s: phantom(s, amount))
            sim.use('Eviscerate', gcd=1.0)
        return go

    def slice_and_dice():
        if not sim.has('energy', ENERGY[SND]):
            return None

        def go():
            sim.spend('energy', ENERGY[SND])
            cp, st['cp'] = st['cp'], 0
            st['snd_until'] = sim.t + 6.0 + (21.0 - 6.0) * cp / 5.0      # SpellDuration 185: 6 to 21 sec by points
            sim.use('Slice and Dice', gcd=1.0)
        return go

    def enabler(name, key, seconds, effect):
        def go():
            enab[key] = sim.t + seconds
            effect(sim)
            sim.use(name)
        return go

    def icy_touch(sim):
        sim.hit('Icy Touch (enabler)', (D.effect(IT, 0) + D.coefficient(IT, 'ap') * p.attack_power) * PLAYER_POWER,
                'frost', 'spell')
        tick = D.effect(FROST_FEVER, 0) + 0.06325 * p.attack_power      # spell_bonus_data 55095: 0.06325 AP a tick
        ticking('ff', 'Frost Fever (enabler)', tick, 5, 3.0, 'frost')

    def flame_shock(sim):
        sim.hit('Flame Shock (enabler)', (D.effect(FS, 0) + D.coefficient(FS) * p.spell_power) * PLAYER_POWER,
                'fire', 'spell')
        tick = D.effect(FS, 1) + D.coefficient(FS, 'dot') * p.spell_power
        ticking('fs', 'Flame Shock (enabler)', tick, 6, 3.0, 'fire')

    def corruption(sim):
        tick = D.effect(CORR, 0) + D.coefficient(CORR, 'dot') * p.spell_power
        ticking('corr', 'Corruption (enabler)', tick, 6, 3.0, 'shadow')

    def rend(sim):
        ticking('rend', 'Rend (enabler)', D.effect(REND, 0), 5, 3.0, 'bleed')

    def rotation(sim):
        t = sim.t
        if swp['until'] <= t:
            return lambda: (cast_swp(sim), sim.use('Shadow Word: Pain'))
        if pick(0, 'Frost Phantom') and enab['ff'] <= t and sim.ready('Icy Touch'):
            return lambda: (enabler('Icy Touch', 'ff', D.duration(FROST_FEVER), icy_touch)(),
                            sim.start_cooldown('Icy Touch', 5.0))
        if pick(0, 'Flame Phantom') and enab['fs'] <= t and sim.ready('Flame Shock'):
            return lambda: (enabler('Flame Shock', 'fs', D.duration(FS), flame_shock)(),
                            sim.start_cooldown('Flame Shock', D.cooldown(FS)))
        if pick(1, 'Corrupted Blade') and enab['corr'] <= t:
            return enabler('Corruption', 'corr', D.duration(CORR), corruption)
        if pick(2, 'Bleeding Follow-Through') and enab['rend'] <= t:
            return enabler('Rend', 'rend', D.duration(REND), rend)
        if st['cp'] >= 5:
            return slice_and_dice() if USE_SND and not rune and st['snd_until'] <= t + 2.0 else eviscerate()
        if rune and st['cp'] == 4 and st['opening_until'] <= t and st['fatal_until'] <= t:
            return builder(BS)
        return builder(SS)

    sim.run(rotation)
