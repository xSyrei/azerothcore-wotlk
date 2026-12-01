"""Rune of the Nightmantle (68), new rune: prototype for .agents/plans/rune-rework/68_Nightmantle.md (this file is
68_Nightmantle.sim.py there); src/runes.cpp's "Nightmantle" block (NIGHT_* constants) holds the same numbers.

The rune (reworked: the 6 sec Nightmantle at 5 Shades left Ambush to once a fight): Backstab (2) and Hemorrhage (1)
gather Shades on the Hero, up to 5. Ambush becomes Shadow Ambush: the Hero's Ambush in combat, out of stealth, for 40
Energy and 3 Shades (none in Stealth, Vanish or Shadow Dance). Each Ambush calls a Shadow Clone out of the dark
behind its target (3 at most, 8 sec each): the first called
mirrors the Ambush for 240% of its damage as Shadow damage (a rune strike); while they stand, every clone mirrors the
Hero's swings, Backstabs and Hemorrhages on its enemy for 85% of theirs (Eviscerate too: the interaction). Each of a
clone's strikes also cuts up to 2 other enemies within 5 yards of its target for 25% of it. Interactions: an Ambush
from Stealth or Vanish calls two clones; Shadowstep gives 2 Shades.

The Hero (level 60, Subtlety): daggers in both hands (Backstab and Ambush need a dagger; spectral_blade.py's copy of
the profile's weapon at 1.8 sec), from behind. Backstab 25300 (60 Energy: 150% of the dagger's normalized hit +
150), Hemorrhage 17348 (35 Energy: 110% normalized, 50% more with a dagger, SpellEffects.cpp), Ambush 11269 (60
Energy, 2 combo points: 275% + 116; from stealth, the fight's first, or Shadow Dance), Eviscerate 31016 (35 Energy:
108 + 7% of attack power a point, SpellEffects.cpp), Slice and Dice (the baseline only). Every Rogue spell 30%
more (hero_resources.cpp ROGUE_SHARE). Energy 10 a second, 100 most. Rotation: Backstab to 5 combo points,
Eviscerate (the baseline keeps Slice and Dice up); with the rune Shadow Ambush whenever 3 Shades are in hand (5 with
Premeditated Dark), Backstab otherwise.

Approximations: hits and procs are expected values; combo points and Energy deterministic. Clones mirror what is
dealt (after armor and crits) as Shadow: no armor, no crit, rune power's x2 on it. The pack: 5 enemies close
together (a clone's 5 yards find 2 others). Options' spells (Shadowstep, Premeditation, Shadow Dance, Vanish,
Rupture) only when picked, their own damage counted; Vanish is used on cooldown for its stealth Ambush when its
option is picked. """

import dataclasses

import data as D
from profiles import MELEE

RUNE, NAME, ROLE, PROFILE = 68, 'Nightmantle', 'damage', 'striker'
SLOTS = [
    ['Deep Shadows', 'Quick Shades', 'Bleeding Shades', 'Stepping Shades', 'Premeditated Dark'],
    ['Twin Shadows', 'Lasting Clones', 'Mirror Edge', 'Umbral Sweep', 'Dance of Shadows'],
    ["Shadow's Fuel", "Night's Edge", 'Fading Strike', "Clone's Gift", "Executioner's Shade"],
]

_BARE = [(v - MELEE.attack_power / 14.0 * 3.3) * 1.8 / 3.3 + MELEE.attack_power / 14.0 * 1.8 for v in MELEE.weapon[:2]]
ROGUE = dataclasses.replace(MELEE, name=MELEE.name + ' (daggers)', weapon=(_BARE[0], _BARE[1], 1.8),
                            offhand=(_BARE[0], _BARE[1], 1.8))
DAGGER_NORMALIZED = 1.7
ROGUE_SHARE = 1.3

# ---- the rune's numbers (the doc) ----------------------------------------------------------------------------------
SHADES = 5
BACKSTAB_SHADES, HEMORRHAGE_SHADES = 2, 1
AMBUSH_SHADES = 3               # Shadow Ambush out of stealth: Shades spent
SHADOW_AMBUSH_ENERGY = 40       # its Energy (Ambush's own is 60)
CLONE_AMBUSH = 2.40             # a clone's mirror of its Ambush
CLONE_SHARE = 0.85              # its mirror of Backstab and Hemorrhage (and Eviscerate: the interaction)
SWING_SHARE = 0.85              # and of the Hero's swings
CLONE_S, CLONES = 8.0, 3
SWEEP_SHARE, SWEEP_TARGETS = 0.25, 2
STEALTH_CLONES = 2              # interaction: an Ambush from Stealth or Vanish
SHADOWSTEP_SHADES = 2           # interaction
# Slot 1
DEEP_SHADES = 8                 # Deep Shadows: Shades held at most (60 sec)
QUICK_BACKSTAB_SHADES = 3
BLEEDING_SHADE = 1              # a Rupture tick (2 sec)
STEP_EVERY = 30.0               # Stepping Shades: Shadowstep makes the next Shadow Ambush free (its cooldown 30 sec)
PREMEDITATED_CLONES = 2         # Premeditated Dark: a Shadow Ambush at 5 Shades spends them all for two clones
# Slot 2
TWIN_CLONES, TWIN_S = 2, 6.0    # Twin Shadows: two clones an Ambush, each 6 sec
LASTING_S = 11.0
MIRROR_EDGE = 1.30              # Mirror Edge: the clones' mirrors (swings, Backstab, Hemorrhage)
UMBRAL_SHARE, UMBRAL_TARGETS = 0.35, 4
DANCE_MORE_S = 2.0              # Dance of Shadows: Shadow Dance 2 sec longer, its Shadow Ambushes two clones
# Slot 3
FUEL_ENERGY = 7                # Shadow's Fuel: a clone called
EDGE_MORE = 0.40                # Night's Edge: Ambush 40% more (its mirror with it)
FADING_SOONER = 30.0            # a clone fading, off Vanish's cooldown
GIFT_SHADES = 1
EXECUTIONER_SHARE = 2.00

# ---- the kit -------------------------------------------------------------------------------------------------------
BS, HEMO, AMBUSH, EVIS, SND = (D.rank_at(53), D.rank_at(16511), D.rank_at(8676), D.rank_at(2098), D.rank_at(5171))
RUPTURE = D.rank_at(1943)
ENERGY = {'Backstab': D.row(BS)[D.F['ManaCost']], 'Hemorrhage': D.row(HEMO)[D.F['ManaCost']],
          'Ambush': D.row(AMBUSH)[D.F['ManaCost']], 'Eviscerate': D.row(EVIS)[D.F['ManaCost']],
          'Slice and Dice': D.row(SND)[D.F['ManaCost']], 'Rupture': D.row(RUPTURE)[D.F['ManaCost']],
          'Shadowstep': 10}
SND_HASTE = D.effect(SND, 1) / 100.0
EVIS_PER_POINT = D._float(D.row(EVIS)[D.E['ComboPoints']])
EVIS_AP = 0.07
SHADOWSTEP_CD, PREMEDITATION_CD, SHADOW_DANCE_CD, VANISH_CD = 30.0, 20.0, 60.0, D.cooldown(1856)
SHADOW_DANCE_S = 6.0
RUPTURE_PER_POINT = D._float(D.row(RUPTURE)[D.E['ComboPoints']])


def simulate(sim, picks):
    sim.p = ROGUE
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    n = sim.target.count
    others = n - 1
    ap = p.attack_power
    st.update(cp=0, snd_until=-1.0, shades=0, dance_until=-1.0, stealth=True, clones=[], rupture_until=-1.0,
              step_free=False)
    sim.resource('energy', 100, 100, 10)
    shade_cap = DEEP_SHADES if pick(0, 'Deep Shadows') else SHADES
    ambush_at = SHADES if pick(0, 'Premeditated Dark') else AMBUSH_SHADES
    clone_s = LASTING_S if pick(1, 'Lasting Clones') else CLONE_S
    share = MIRROR_EDGE if pick(1, 'Mirror Edge') else CLONE_SHARE
    sweep_share, sweep_targets = ((UMBRAL_SHARE, UMBRAL_TARGETS) if pick(1, 'Umbral Sweep')
                                  else (SWEEP_SHARE, SWEEP_TARGETS))

    # ---- autos -------------------------------------------------------------------------------------------------
    def swing(sim, hand):
        w = p.weapon if hand == 'main' else p.offhand
        dealt = sim.hit('Auto attack', sim.weapon(hand) * (0.5 if hand == 'off' else 1.0), 'physical', 'auto')
        if rune:
            mirrored(dealt, MIRROR_EDGE if pick(1, 'Mirror Edge') else SWING_SHARE)
        speed = 1.0 + (SND_HASTE if st['snd_until'] > sim.t else 0.0)
        sim.at(sim.hasted(w[2]) / speed, swing, hand)
    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- the clones ----------------------------------------------------------------------------------------------
    def live():
        kept = [c for c in st['clones'] if c > sim.t + 1e-9]
        for _ in range(len(st['clones']) - len(kept)):
            fade(sim)
        st['clones'] = kept
        return kept

    def fade(sim):
        if pick(2, 'Fading Strike'):
            sim.reduce_cooldown('Vanish', FADING_SOONER)
        if pick(2, "Clone's Gift"):
            gather(GIFT_SHADES)

    def mirror(amount):
        """A clone's strike: amount as dealt, Shadow (no armor, no crit, rune power), and its sweep."""
        sim.hit('Shadow Clone', amount, 'shadow', 'spell', rune=True, landed=1.0, crit=0.0)
        if others:
            sim.hit('Shadow Clone', amount * sweep_share, 'shadow', 'spell', targets=min(others, sweep_targets),
                    rune=True, landed=1.0, crit=0.0)

    def call_clones(count, dealt, lasts):
        for _ in range(count):
            live()
            if len(st['clones']) >= CLONES:
                st['clones'].sort()
                st['clones'].pop(0)
                fade(sim)
            st['clones'].append(sim.t + lasts)
            if dealt:
                mirror(dealt * CLONE_AMBUSH)            # the first one called mirrors the Ambush
                dealt = 0.0
            if pick(2, "Shadow's Fuel"):
                sim.gain('energy', FUEL_ENERGY)

    def mirrored(dealt, part=None):
        for _ in live():
            mirror(dealt * (share if part is None else part))

    # ---- Shades and Shadow Ambush ---------------------------------------------------------------------------------
    def gather(count):
        if rune:
            st['shades'] = min(shade_cap, st['shades'] + count)

    def in_dance():
        return sim.t < st['dance_until']

    def ambush_free():
        return st['stealth'] or in_dance() or st['step_free']

    # ---- the kit -----------------------------------------------------------------------------------------------
    def dagger():
        return sim.normalized('main', DAGGER_NORMALIZED)

    def builder(name):
        cost = ENERGY[name]
        if name == 'Ambush' and rune:
            cost = SHADOW_AMBUSH_ENERGY
            if not ambush_free() and st['shades'] < AMBUSH_SHADES:
                return None
        if not sim.has('energy', cost):
            return None

        def go():
            sim.spend('energy', cost)
            if name == 'Backstab':
                dealt = sim.hit('Backstab', (dagger() * D.effect(BS, 1) / 100.0 + D.effect(BS, 0)) * ROGUE_SHARE,
                                'physical', 'melee')
                st['cp'] = min(5, st['cp'] + 1)
                mirrored(dealt)
                gather(QUICK_BACKSTAB_SHADES if pick(0, 'Quick Shades') else BACKSTAB_SHADES)
            elif name == 'Hemorrhage':
                dealt = sim.hit('Hemorrhage', dagger() * D.effect(HEMO, 1) / 100.0 * 1.5 * ROGUE_SHARE, 'physical',
                                'melee')
                st['cp'] = min(5, st['cp'] + 1)
                mirrored(dealt)
                gather(HEMORRHAGE_SHADES)
            else:
                stealthed = st['stealth']
                premeditated = False
                if rune and not ambush_free():
                    premeditated = pick(0, 'Premeditated Dark') and st['shades'] >= SHADES
                    st['shades'] = 0 if premeditated else st['shades'] - AMBUSH_SHADES
                elif rune and not stealthed and not in_dance():
                    st['step_free'] = False
                st['stealth'] = False
                edge = 1.0 + (EDGE_MORE if pick(2, "Night's Edge") else 0.0)
                dealt = sim.hit('Ambush', (dagger() * D.effect(AMBUSH, 1) / 100.0 + D.effect(AMBUSH, 0))
                                * ROGUE_SHARE * edge, 'physical', 'melee')
                st['cp'] = min(5, st['cp'] + 2)
                if rune:
                    count, lasts = 1, clone_s
                    if pick(1, 'Twin Shadows'):
                        count, lasts = TWIN_CLONES, TWIN_S
                    if stealthed or (pick(1, 'Dance of Shadows') and in_dance()):
                        count = max(count, STEALTH_CLONES)
                    if premeditated:
                        count = max(count, PREMEDITATED_CLONES)
                    call_clones(count, dealt, lasts)
            sim.use(name, gcd=1.0)
        return go

    def eviscerate():
        if not sim.has('energy', ENERGY['Eviscerate']):
            return None

        def go():
            sim.spend('energy', ENERGY['Eviscerate'])
            cp, st['cp'] = st['cp'], 0
            dealt = sim.hit('Eviscerate', (D.effect(EVIS, 0) + EVIS_PER_POINT * cp + EVIS_AP * ap * cp)
                            * ROGUE_SHARE, 'physical', 'melee')
            if rune:
                mirrored(dealt, EXECUTIONER_SHARE if pick(2, "Executioner's Shade") else CLONE_SHARE)
            sim.use('Eviscerate', gcd=1.0)
        return go

    def slice_and_dice():
        if not sim.has('energy', ENERGY['Slice and Dice']):
            return None

        def go():
            sim.spend('energy', ENERGY['Slice and Dice'])
            cp, st['cp'] = st['cp'], 0
            st['snd_until'] = sim.t + 6.0 + (21.0 - 6.0) * cp / 5.0
            sim.use('Slice and Dice', gcd=1.0)
        return go

    def rupture():
        if not sim.has('energy', ENERGY['Rupture']):
            return None

        def go():
            sim.spend('energy', ENERGY['Rupture'])
            cp, st['cp'] = st['cp'], 0
            ticks = 3 + cp
            st['rupture_until'] = sim.t + 2.0 * ticks
            tick = (D.effect(RUPTURE, 0) + RUPTURE_PER_POINT * cp) + ap * [0, 0.015, 0.024, 0.03, 0.03428571,
                                                                         0.0375][cp]
            until = st['rupture_until']
            for i in range(1, ticks + 1):
                def land(sim, until=until):
                    if abs(st['rupture_until'] - until) < 1e-6:
                        sim.hit('Rupture', tick * ROGUE_SHARE, 'bleed', 'dot')
                        gather(BLEEDING_SHADE)
                sim.at(2.0 * i, land)
            st['last'] = 'Rupture'
            sim.use('Rupture', gcd=1.0)
        return go

    def shadowstep():
        def go():
            sim.spend('energy', ENERGY['Shadowstep'])
            sim.start_cooldown('Shadowstep', SHADOWSTEP_CD)
            if pick(0, 'Stepping Shades'):
                st['step_free'] = True
            gather(SHADOWSTEP_SHADES)
            sim.use('Shadowstep', gcd=0.0)
            sim.busy_until = sim.t
        return go

    def rotation(sim):
        t = sim.t
        if st['stealth']:
            return builder('Ambush')
        if pick(2, 'Fading Strike') and sim.ready('Vanish') and sim.has('energy', ENERGY['Ambush']):
            def vanish():
                sim.start_cooldown('Vanish', VANISH_CD)
                st['stealth'] = True
                sim.use('Vanish', gcd=0.0)
                sim.busy_until = sim.t
            return vanish
        if pick(1, 'Dance of Shadows') and sim.ready('Shadow Dance') and sim.has('energy', 80):
            def dance():
                sim.start_cooldown('Shadow Dance', SHADOW_DANCE_CD)
                st['dance_until'] = sim.t + SHADOW_DANCE_S + DANCE_MORE_S
                sim.use('Shadow Dance', gcd=0.0)
                sim.busy_until = sim.t
            return dance
        if pick(0, 'Stepping Shades') and sim.ready('Shadowstep') and not st['step_free'] \
                and sim.has('energy', ENERGY['Shadowstep'] + SHADOW_AMBUSH_ENERGY):
            return shadowstep()
        if rune and st['cp'] < 4 and (ambush_free() or st['shades'] >= ambush_at):
            return builder('Ambush')
        if in_dance() and not rune:
            if st['cp'] >= 5:
                return eviscerate()
            return builder('Ambush')
        if pick(0, 'Bleeding Shades') and st['cp'] >= 5 and st['rupture_until'] <= t and st.get('last') != 'Rupture':
            return rupture()
        if st['cp'] >= 5:
            if not rune and st['snd_until'] <= t + 2.0:
                return slice_and_dice()
            st['last'] = 'Eviscerate'
            return eviscerate()
        return builder('Backstab')

    sim.run(rotation)
