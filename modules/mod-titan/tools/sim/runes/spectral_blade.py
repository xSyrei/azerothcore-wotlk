"""Rune of the Spectral Blade (32), rogue, after its light touch (the phantom 290%, its sweep, Phantom Rush 8 sec;
marked "rework"): src/runes.cpp QueuePhantom (6993), Phantom (6935), PhantomBlow (6877),
PhantomAftermath (6892), BladeComboTick (the 5-combo-point mark, Cutthroat Tempo); Eviscerate's script
spell_titan_rune_eviscerate (14324); constants runes.cpp:1451-1471. Own-kit rework: the mark comes from reaching 5
combo points, the Energy discount from any combo point builder; Shadow Word: Pain's Phantom Wound and the
cross-class options gone.

The Hero (level 60) duel-wields daggers (Backstab needs one): a local copy of Dixecups, same 1028 attack power, the
two-hander's bare damage per second on each 1.8 sec dagger (241.7-330.0 with attack power), dual wield's 24% miss on
swings. Rotation: the baseline Slice and Dice at 5 points when it has under 2 sec left (else Eviscerate); with the rune
every finisher is Eviscerate (Energy-starved without talents: one finisher in ~20 sec, and the phantom makes it worth
far more than Slice and Dice's 40% swing speed), Sinister Strike to 5 combo points (reaching 5 marks the target for
the phantom), Eviscerate at 5. Energy 10 a second, 100 most; combo points one a builder.

The phantom: 2.9x Eviscerate's damage as dealt (GetHitDamage in AfterHit: after armor, crit and the Hero's 1.3 and
1.3; runes.cpp:14332), Shadow (90981: no armor), it cannot crit, then rune power doubles it. Its sweep: up to 2
others within 8 yards for 30% of it (PhantomSweep; Shadow Cleave 3 for 40%; Thousand Cuts sweeps a third with each
cut, modelled as one sweep). Phantom Rush: Energy regenerating twice as fast for 8 sec on every phantom.

Approximations: hits and procs are expected values; combo points and Energy are deterministic (a missed builder
still gives its point). Pack: 5 enemies within 8 yards of the victim. The phantom never misses its victim (it does
not die). Coup de Grace: the victim spends the last 35% of the fight below 35% health (the bonus on that share of
phantoms). Rogue talents and poisons not modelled. Mana not modelled.
Options that do nothing here: Death Follows (the victim never dies first), Vanishing Act (speed), Blood Price
(a heal).
"""

import dataclasses

import data as D
from profiles import MELEE_HYBRID as DIXECUPS

RUNE, NAME, ROLE, PROFILE = 32, 'Spectral Blade', 'damage', 'dixecups'
SLOTS = [
    ['Executioner', 'Thousand Cuts', 'Shadow Cleave', 'Shadow Twin', 'Coup de Grace'],
    ['Fatal Opening', 'Perfect Ambush', 'Open Wound', 'Second Shadow', 'Cutthroat Tempo'],
    ['Death Follows', 'Vanishing Act', 'Marked for Murder', 'Blood Price', 'Lingering Edge'],
]

# Daggers: the two-hander's (443-605, 3.3 sec, 1028 attack power in it) bare damage a second at 1.8 sec.
_BARE = [(v - DIXECUPS.attack_power / 14.0 * 3.3) * 1.8 / 3.3 + DIXECUPS.attack_power / 14.0 * 1.8
         for v in DIXECUPS.weapon[:2]]
ROGUE = dataclasses.replace(DIXECUPS, name='Dixecups (daggers)', weapon=(_BARE[0], _BARE[1], 1.8),
                            offhand=(_BARE[0], _BARE[1], 1.8))
DAGGER_NORMALIZED = 1.7
USE_SND = True           # the baseline's Slice and Dice (the rune's rotation spends every finisher on Eviscerate)

PLAYER_POWER = 1.0              # rune_power.cpp:35's 1.3 on a player's non-rune hits: the engine applies it
ROGUE_SHARE = 1.3 * 4.0         # hero_tuning.h: every Rogue ability 30% more, then 300% more

# runes.cpp:1451-1471
PHANTOM_RUSH, FATAL_RUSH = 0.0, 0.0      # Phantom Rush removed (Vitality 60% instead)
PHANTOM_SHARE, EXECUTIONER, THOUSAND_CUTS, CLEAVE_SHARE = 0.7, 1.3, 1.15, 0.2    # rework: 2.0, 1.4, 0.5
CORE_CLEAVE_SHARE, CORE_CLEAVE_TARGETS = 0.15, 1000  # rework: the phantom's sweep (new, core)
PATIENT_KILLER, OPEN_WOUND = 1.3, 1.2          # rework: 1.4
PHANTOM_DELAY, QUICK_DEATH, PATIENT_KILLER_DELAY, CUT_SPACING, CUTS = 0.6, 0.1, 2.0, 0.2, 3
OPEN_WOUND_SECONDS, OPEN_WOUND_TICKS = 4.0, 4
CLEAVE_TARGETS = 1000              # rework: (Shadow Cleave: 3 others for 40%, instead of the core's 2 for 30%)
FULL_MARK_SECONDS, MURDER_MARK_SECONDS = 6.0, 10.0
FULL_MARK, MARKED_FOR_MURDER = 1.25, 1.4
SHADOW_TWIN, COUP_DE_GRACE, EXECUTE_SHARE = 0.6, 1.5, 0.35
SECOND_SHADOW, SECOND_SHADOW_DELAY = 0.4, 3.0
OPENING_DISCOUNT, OPENING_SECONDS = 10, 6.0     # 91742: -10 Energy on the next builder (spell mod), 6 sec
LINGERING_EDGE = 1.2                            # 91743: the next Eviscerate +20%, 6 sec

SS, BS, EVIS, SND = D.rank_at(1752), D.rank_at(53), D.rank_at(2098), D.rank_at(5171)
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
    st.update(cp=0, rush_until=-1.0, snd_until=-1.0, mark_until=-1.0, opening_until=-1.0, tempo_until=-1.0,
              edge_until=-1.0)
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

    # ---- the rune's bleeds ----------------------------------------------------------------------------------------
    open_wounds = Dot(sim, 'Open Wound', 'bleed')               # 90984 ignores armor (hero_resources.cpp)
    open_cleave = Dot(sim, 'Open Wound', 'bleed', targets=min(CLEAVE_TARGETS, others))
    open_core = Dot(sim, 'Open Wound', 'bleed', targets=min(CORE_CLEAVE_TARGETS, others))
    open_twin = Dot(sim, 'Open Wound', 'bleed', targets=min(1, others))
    coup = 1.0 + (COUP_DE_GRACE - 1.0) * EXECUTE_SHARE        # Coup de Grace: its share of the fight

    # ---- the phantom ---------------------------------------------------------------------------------------------
    def blow(sim, amount, targets=1, dot=None):
        if not targets:
            return
        if pick(0, 'Coup de Grace'):
            amount *= coup
        if pick(1, 'Open Wound'):
            (dot or open_wounds).set(amount / OPEN_WOUND_TICKS, OPEN_WOUND_SECONDS)
        else:
            sim.hit('Phantom Strike', amount, 'shadow', 'spell', targets=targets, rune=True, can_crit=False)

    def phantom(sim, amount, twin=False):
        if not twin and st['mark_until'] > sim.t:
            st['mark_until'] = -1.0
            amount *= MARKED_FOR_MURDER if pick(2, 'Marked for Murder') else FULL_MARK
        strike = amount
        if pick(0, 'Executioner'):
            strike = amount * EXECUTIONER
            blow(sim, strike, dot=open_twin if twin else None)
        elif pick(0, 'Thousand Cuts') and not pick(1, 'Open Wound'):
            strike = amount * THOUSAND_CUTS
            cut = strike / CUTS
            for i in range(CUTS):
                sim.at(i * CUT_SPACING, lambda s: blow(s, cut))
        elif pick(0, 'Thousand Cuts'):
            strike = amount * THOUSAND_CUTS
            blow(sim, strike, dot=open_twin if twin else None)
        else:
            blow(sim, amount, dot=open_twin if twin else None)
        if pick(0, 'Shadow Cleave'):
            blow(sim, amount * CLEAVE_SHARE, min(CLEAVE_TARGETS, others - (1 if twin else 0)), open_cleave)
        elif others:
            blow(sim, amount * CORE_CLEAVE_SHARE, min(CORE_CLEAVE_TARGETS, others - (1 if twin else 0)), open_core)
        if pick(1, 'Second Shadow'):
            sim.at(SECOND_SHADOW_DELAY, lambda s: blow(s, strike * SECOND_SHADOW, dot=open_twin if twin else None))
        if twin:
            return
        rush = FATAL_RUSH if pick(1, 'Fatal Opening') else PHANTOM_RUSH
        st['rush_until'] = sim.t + rush
        regen(sim)
        sim.at(rush + 1e-6, regen)
        # The aftermath.
        st['opening_until'] = sim.t + OPENING_SECONDS
        if pick(1, 'Cutthroat Tempo'):
            st['tempo_until'] = sim.t + OPENING_SECONDS
        if pick(2, 'Lingering Edge'):
            st['edge_until'] = sim.t + OPENING_SECONDS

    # ---- the kit -----------------------------------------------------------------------------------------------
    def builder_cost(spell):
        cost = ENERGY[spell]
        if st['opening_until'] > sim.t:
            cost -= OPENING_DISCOUNT
        return cost

    def builder(spell):
        cost = builder_cost(spell)
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            st['opening_until'] = -1.0
            if spell == SS:
                sim.hit('Sinister Strike', (sim.normalized('main', DAGGER_NORMALIZED) + D.effect(SS, 0))
                        * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
            else:
                sim.hit('Backstab', (sim.normalized('main', DAGGER_NORMALIZED) + D.effect(BS, 0))
                        * D.effect(BS, 1) / 100.0 * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
            before = st['cp']
            gain = 1
            if st['tempo_until'] > sim.t and before + 1 < 5:
                st['tempo_until'] = -1.0
                gain = 2
            st['cp'] = min(5, before + gain)
            if rune and before < 5 <= st['cp']:
                st['mark_until'] = sim.t + (MURDER_MARK_SECONDS if pick(2, 'Marked for Murder')
                                            else FULL_MARK_SECONDS)
            sim.use('Sinister Strike' if spell == SS else 'Backstab', gcd=1.0)
        return go

    def eviscerate():
        if not sim.has('energy', ENERGY[EVIS]):
            return None

        def go():
            sim.spend('energy', ENERGY[EVIS])
            cp, st['cp'] = st['cp'], 0
            edge = LINGERING_EDGE if st['edge_until'] > sim.t else 1.0
            st['edge_until'] = -1.0
            dealt = sim.hit('Eviscerate', (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * p.attack_power * cp)
                            * edge * ROGUE_SHARE * PLAYER_POWER, 'physical', 'melee')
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
                if pick(0, 'Shadow Twin') and cp >= 5 and others:
                    sim.at(PHANTOM_DELAY, lambda s: phantom(s, amount * SHADOW_TWIN, twin=True))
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

    def rotation(sim):
        t = sim.t
        if st['cp'] >= 5:
            return slice_and_dice() if USE_SND and not rune and st['snd_until'] <= t + 2.0 else eviscerate()
        return builder(SS)

    sim.run(rotation)
