"""Rune of the Returning Glaive (57), new rune prototype (.agents/plans/rune-rework/57_ReturningGlaive.md), from the
55-57 dossier (.agents/plans/new-runes-55-57/Rune_57_Returning_Glaive.pdf), tuned. BEFORE = True plays the dossier's
own numbers ("before"); False the tuned ones.

The Hero (level 60) plays Havoc on two one-handed weapons (Demon Hunter abilities need one in each hand,
demon_hunter.cpp:30): the profile's two-hander's bare damage a second on each 2.6 sec weapon, attack power at 2.6;
dual wield's 24% miss on swings. Rage from auto attacks (Unit::RewardRage, as runes/howling_north.py), 100 most.

The kit (client-patch/patch_spells.py 90100-90123; titan_demon_hunter_scripts.sql spell_bonus_data; the hero tuning,
hero_resources.cpp:572-578: Demon's Bite and Chaos Strike 25% less, Blade Dance's strikes 15% less):
- Demon's Bite (rank 91004 at 60): normalized weapon damage + 64, 25 Rage.
- Chaos Strike (90101): 200% weapon damage as Shadow, 40 Rage.
- Blade Dance (90102): 35 Rage, 10 sec: 3 x 24.75% and 1 x 74.2% of attack power, every enemy within 8 yards.
- Throw Glaive (90111): 45% of attack power, 9 sec, ricochets to 1 more enemy.
- Immolation Aura (90119): 15 sec, 20 Rage; 20% of attack power as Fire at once and every sec for 6 sec (7 pulses).
- Felblade (90117): 50% of attack power as Fire, 40 Rage, its cooldown from Spell.dbc (30 sec).
- Fel Barrage (90121, the Havoc capstone, a level 60 roll): 90 sec, 10 Rage, a pulse every 0.25 sec for 3 sec of 15%
  of attack power as Shadow, each draining 5 Rage (it ends when Rage runs out).
- Metamorphosis (90116): 180 sec, 30 sec of 25% attack speed and 20% damage done: at the pull.
- Chaos Nova (90112): 30 Rage, 60 sec, 40% of attack power as Shadow within 8 yards: on cooldown on packs only.
- Not in the kit's rotation: Eye Beam (its ticks, 90106, are 130 flat with no attack power share: 10 a cast, ~1,300,
  less than one Chaos Strike for 30 Rage and a 2 sec channel), Fel Rush (157 flat), Vengeful Retreat (it leaps out
  of melee). The options that need them use them.

The rune: Throw Glaive buries the glaive in its first target (Anchored, 10 sec; 15 with Deep Anchor); Recall Glaive
takes Throw Glaive's place (no cooldown of its own, on the global cooldown; Throw Glaive's 9 sec run from the
throw). Chaos Strike on the Anchored enemy: 10% more for each Charge already there, then a Charge (5 most). Blade
Dance on it: a Charge. The recall (a melee-class Shadow strike of the rune: melee crit, no armor, rune power x2): every
enemy on the line takes RECALL_AP + RECALL_PER_CHARGE x Charges of attack power; the Anchored one double.
Metamorphosis' 20% applies to everything (the glaive grows with the Hero's Shadow damage bonuses).

Rotation: Metamorphosis and Fel Barrage at the pull, Throw Glaive when ready and no glaive is buried, recall at
the Charge cap (or as the glaive is about to run out, or with 3+ Charges when Throw Glaive is ready again), Blade
Dance on cooldown, Immolation Aura and Felblade on cooldown, Chaos Strike with 40 Rage, Demon's Bite otherwise.

Approximations: hits are expected values; Rage is deterministic. Pack: 5 enemies close together around the
Anchored one; the recall's line (1.5 yards each side) crosses LINE_OTHERS of the 4 others, Wide Recall's 3 yards
LINE_WIDE; Fel Rush's dash line (17 yards, through the pack) RUSH_OTHERS. Fel Rush and Vengeful Retreat cost the
time to walk back into melee (WALK_BACK sec of no actions). Execute and stuns do no damage here. Talents not modelled.
"""

import dataclasses

import data as D
from profiles import MELEE as STRIKER

BEFORE = False

RUNE, NAME, ROLE, PROFILE = 57, 'Returning Glaive', 'damage', 'striker'
SLOTS = [
    ['Deep Anchor', 'Twin Glaives', 'Searing Anchor', 'Demonic Anchor', 'Felblade Anchor'],
    ['Wide Recall', 'Rending Recall', 'Fel Rush Recall', 'Nova Recall', 'Eye of the Glaive'],
    ['Hungering Glaive', 'Glaive Momentum', 'Blurred Catch', 'Vengeful Catch', 'Barrage Glaive'],
]

SPEED = 2.6
_BARE = [(v - STRIKER.attack_power / 14.0 * STRIKER.weapon[2]) * SPEED / STRIKER.weapon[2]
         + STRIKER.attack_power / 14.0 * SPEED for v in STRIKER.weapon[:2]]
HAVOC = dataclasses.replace(STRIKER, name=STRIKER.name + ' (two 2.6 sec weapons)', weapon=(_BARE[0], _BARE[1], SPEED),
                            offhand=(_BARE[0], _BARE[1], SPEED))
NORMALIZED_1H = 2.4

# The kit.
BITE, CHAOS, DANCE, GLAIVE = D.rank_at(90100), 90101, 90102, 90111
IMMOLATION, IMMOLATION_PULSE, FELBLADE, BARRAGE, BARRAGE_PULSE = 90119, 90120, 90117, 90121, 90122
META, NOVA, EYE_BEAM, EYE_TICK, FEL_RUSH, RUSH_HIT, RETREAT, RETREAT_HIT, BLUR = (90116, 90112, 90105, 90106, 90103,
                                                                                90104, 90109, 90110, 90113)
DH_STRIKE_SHARE, DANCE_SHARE = 0.75, 0.85                  # hero_resources.cpp:577-578
BITE_RAGE = D.effect(BITE, 1) / 10.0                       # 250 tenths
CHAOS_RAGE = D.row(CHAOS)[D.F['ManaCost']] / 10.0          # 400
DANCE_RAGE = D.row(DANCE)[D.F['ManaCost']] / 10.0          # 350
NOVA_RAGE = D.row(NOVA)[D.F['ManaCost']] / 10.0            # 300
EYE_RAGE = D.row(EYE_BEAM)[D.F['ManaCost']] / 10.0         # 300
BARRAGE_RAGE, BARRAGE_DRAIN, BARRAGE_PULSES = D.row(BARRAGE)[D.F['ManaCost']] / 10.0, 5.0, 12
IMMOLATION_RAGE = D.effect(IMMOLATION, 1) / 10.0           # 200
FELBLADE_RAGE = D.effect(FELBLADE, 2) / 10.0               # 400
META_HASTE, META_MORE, META_SECONDS = 0.25, 1.2, D.duration(META)
WALK_BACK = 1.0                                            # sec back into melee after Fel Rush / Vengeful Retreat

# The rune (tuned; the dossier's in comments).
if BEFORE:
    RECALL_AP, RECALL_PER_CHARGE, CHAOS_PER_CHARGE = 0.30, 0.15, 0.10
    CHARGES, ANCHOR_SECONDS = 5, 10.0
    DEEP_CHARGES, DEEP_SECONDS = 7, 15.0
    SEARING_AP = 0.08
    DEMONIC_CHARGES, FELBLADE_CHARGES = 2, 2
    RUSH_SHARE, RUSH_RECALL_SHARE = 0.6, 1.0
    WIDE = True
    REND_SHARE = 0.3
    EYE_EVERY, EYE_FAST = 0.5, 0.25
    HUNGER_RAGE, MOMENTUM_CUT, MOMENTUM_AT, BLUR_AT = 5.0, 3.0, 5, 5
    BLUR_SECONDS, BLUR_MORE = 3.0, 1.0
    RETREAT_SHARE = 0.8
    BARRAGE_EVERY = 0.5
    NOVA_SHARE, NOVA_CHARGES = 1.0, 0
    TWIN_SHARE = 1.0
    ANCHORED_MULT = 2.0
else:
    RECALL_AP, RECALL_PER_CHARGE, CHAOS_PER_CHARGE = 0.80, 0.40, 0.15     # was 0.10, 0.07, 0.05 (1.3x)
    CHARGES, ANCHOR_SECONDS = 5, 10.0
    DEEP_CHARGES, DEEP_SECONDS = 7, 15.0
    SEARING_AP = 0.04                                                       # dossier 0.08
    DEMONIC_CHARGES, FELBLADE_CHARGES = 2, 3                                # dossier 2, 2
    RUSH_SHARE, RUSH_RECALL_SHARE = 0.6, 1.0
    WIDE = True
    REND_SHARE = 0.2                                                        # dossier 0.3
    EYE_EVERY, EYE_FAST = 0.5, 0.2                                          # dossier 0.25
    HUNGER_RAGE, MOMENTUM_CUT, MOMENTUM_AT, BLUR_AT = 5.0, 4.0, 5, 5        # dossier cut 3
    BLUR_SECONDS, BLUR_MORE = 4.0, 1.25         # tuned: Blurred Catch's Blur also makes Chaos Strike 25% stronger
    RETREAT_SHARE = 1.0                                                     # dossier 0.8
    BARRAGE_EVERY = 0.25
    NOVA_SHARE, NOVA_CHARGES = 1.0, 3           # tuned: Chaos Nova on the Anchored enemy adds 3 Charges first
    TWIN_SHARE = 0.3            # tuned: the second glaive mirrors the first's Charges, its recall 30%
    ANCHORED_MULT = 2.0
LINE_OTHERS, LINE_WIDE, RUSH_OTHERS = 1, 3, 3     # of the 4 others in a pack (approximation)


def simulate(sim, picks):
    sim.p = HAVOC
    p = sim.p
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    st = sim.state
    n = sim.target.count
    ap = p.attack_power
    st.update(charges=0, anchored_until=-1.0, twin=0, meta_until=-1.0, blur_until=-1.0, glaive=False)
    sim.resource('rage', 0, 100, 0)
    most = DEEP_CHARGES if pick(0, 'Deep Anchor') else CHARGES
    hold = DEEP_SECONDS if pick(0, 'Deep Anchor') else ANCHOR_SECONDS

    def mult():
        return META_MORE if st['meta_until'] > sim.t + 1e-9 else 1.0

    def hit(source, amount, school, kind, targets=1, rune_hit=False):
        return sim.hit(source, amount * mult(), school, kind, targets=targets, rune=rune_hit)

    def weapon_avg():
        return sim.weapon()

    # ---- autos and their Rage --------------------------------------------------------------------------------
    conversion = 0.0091107836 * p.level * p.level + 3.225598133 * p.level + 4.2652911

    def swing(sim, hand):
        share = 0.5 if hand == 'off' else 1.0
        dealt = hit('Auto attack', sim.weapon(hand) * share, 'physical', 'auto')
        landed = sim.melee_land(False)
        factor = SPEED * (1.75 if hand == 'off' else 3.5) * (1 + p.melee_crit)
        if landed:
            per = dealt / landed
            sim.gain('rage', landed * min((per / conversion * 7.5 + factor) / 2.0, per / conversion * 15.0))
        haste = 1.0 + (META_HASTE if st['meta_until'] > sim.t else 0.0)
        sim.at(sim.hasted(SPEED) / haste, swing, hand)

    sim.at(0.0, swing, 'main')
    sim.at(0.2, swing, 'off')

    # ---- the glaive --------------------------------------------------------------------------------------------
    def buried():
        return rune and st['glaive'] and st['anchored_until'] > sim.t + 1e-9

    def add_charges(k):
        if buried():
            st['charges'] = min(most, st['charges'] + k)

    def recall(sim, share=1.0, others=None):
        """The glaive tears back: the line, the Anchored enemy double; the twin (Twin Glaives) with its own."""
        if not st['glaive']:
            return
        charges = st['charges']
        amount = ap * (RECALL_AP + RECALL_PER_CHARGE * charges) * share
        line = LINE_WIDE if pick(1, 'Wide Recall') else LINE_OTHERS
        line = min(n - 1, line if others is None else others)
        dealt = hit('Recall Glaive', amount * ANCHORED_MULT, 'shadow', 'melee', rune_hit=True)
        if line:
            hit('Recall Glaive (line)', amount, 'shadow', 'melee', targets=line, rune_hit=True)
        if pick(0, 'Twin Glaives') and BEFORE and n > 1:
            # The dossier's: the ricochet target's own glaive, its own Charges (Blade Dance's only: Chaos Strike is
            # on the first).
            twin = ap * (RECALL_AP + RECALL_PER_CHARGE * st['twin'])
            hit('Recall Glaive (twin)', twin * share * ANCHORED_MULT, 'shadow', 'melee', rune_hit=True)
        elif pick(0, 'Twin Glaives') and not BEFORE:
            # The second glaive mirrors the first's Charges, in the ricochet target (the first target if alone).
            hit('Recall Glaive (twin)', amount * ANCHORED_MULT * TWIN_SHARE, 'shadow', 'melee', rune_hit=True)
            if n > 1 and line:
                hit('Recall Glaive (twin line)', amount * TWIN_SHARE, 'shadow', 'melee', targets=line, rune_hit=True)
        if pick(1, 'Rending Recall'):
            # 90104-style bleed of REND_SHARE of the recall's hits as dealt, over 6 sec (3 ticks): its own amount,
            # nothing added (no rune power on top, no crits).
            per = (dealt + dealt / ANCHORED_MULT * line) * REND_SHARE / 3.0
            for i in range(1, 4):
                sim.at(2.0 * i, lambda s, a=per: s.damage.__setitem__('Rending Recall', s.damage['Rending Recall'] + a))
        if pick(2, 'Hungering Glaive'):
            sim.gain('rage', HUNGER_RAGE * charges)
        if pick(2, 'Glaive Momentum') and charges >= MOMENTUM_AT:
            sim.reduce_cooldown('Throw Glaive', MOMENTUM_CUT)
        if pick(2, 'Blurred Catch') and charges >= BLUR_AT:
            st['blur_until'] = sim.t + BLUR_SECONDS
        st.update(glaive=False, charges=0, twin=0, anchored_until=-1.0)

    def expire(sim, token):
        if st['glaive'] and st.get('token') == token and st['anchored_until'] <= sim.t + 1e-6:
            recall(sim)

    def throw_glaive(sim):
        hit('Throw Glaive', ap * D.coefficient(GLAIVE, 'ap'), 'physical', 'ranged', targets=min(n, 2))
        if rune:
            st['token'] = st.get('token', 0) + 1
            st.update(glaive=True, charges=0, twin=0, anchored_until=sim.t + hold)
            sim.at(hold, expire, st['token'])

    # ---- the kit ------------------------------------------------------------------------------------------------
    def demons_bite(sim):
        hit("Demon's Bite", (sim.normalized(speed=NORMALIZED_1H) + D.effect(BITE, 0)) * DH_STRIKE_SHARE, 'physical',
            'melee')
        sim.gain('rage', BITE_RAGE)

    def chaos_strike(sim):
        more = 1.0
        if buried():
            more += CHAOS_PER_CHARGE * st['charges']
        if st['blur_until'] > sim.t + 1e-9:
            more *= BLUR_MORE
        hit('Chaos Strike', weapon_avg() * D.effect(CHAOS, 0) / 100.0 * DH_STRIKE_SHARE * more, 'shadow', 'melee')
        k = 1
        if pick(0, 'Demonic Anchor') and st['meta_until'] > sim.t + 1e-9:
            k = DEMONIC_CHARGES
        add_charges(k)

    def blade_dance(sim):
        for i, share in enumerate((0.2475, 0.2475, 0.2475, 0.742)):
            sim.at(0.25 * (i + 1), lambda s, a=share: hit('Blade Dance', ap * a * DANCE_SHARE, 'physical', 'melee',
                                                           targets=n))
        add_charges(1)
        if buried():
            st['twin'] = min(most, st['twin'] + 1)       # the dossier's twin: the dance strikes it too

    def immolation(sim):
        sim.gain('rage', IMMOLATION_RAGE)
        pulse = ap * D.coefficient(IMMOLATION_PULSE, 'ap')
        for i in range(7):
            sim.at(float(i), lambda s: hit('Immolation Aura', pulse, 'fire', 'spell', targets=n))

    def felblade(sim):
        hit('Felblade', ap * D.coefficient(FELBLADE, 'ap'), 'fire', 'melee')
        sim.gain('rage', FELBLADE_RAGE)
        if pick(0, 'Felblade Anchor'):
            add_charges(FELBLADE_CHARGES)

    def barrage(sim):
        sim.spend('rage', BARRAGE_RAGE)
        pulse = ap * D.coefficient(BARRAGE_PULSE, 'ap')

        def tick(s):
            if not s.has('rage', BARRAGE_DRAIN):
                return
            s.spend('rage', BARRAGE_DRAIN)
            hit('Fel Barrage', pulse, 'shadow', 'spell', targets=n)
        for i in range(1, BARRAGE_PULSES + 1):
            sim.at(0.25 * i, tick)
        if pick(2, 'Barrage Glaive'):
            for i in range(1, int(3.0 / BARRAGE_EVERY) + 1):
                sim.at(BARRAGE_EVERY * i, lambda s: add_charges(1))

    def nova(sim):
        sim.spend('rage', NOVA_RAGE)
        if pick(1, 'Nova Recall') and buried():
            add_charges(NOVA_CHARGES)
        hit('Chaos Nova', ap * D.coefficient(NOVA, 'ap'), 'shadow', 'melee', targets=n)
        if pick(1, 'Nova Recall') and buried():
            recall(sim, NOVA_SHARE)

    def eye_beam(sim):
        sim.spend('rage', EYE_RAGE)
        every = EYE_FAST if pick(1, 'Eye of the Glaive') else EYE_EVERY
        sim.channel('Eye Beam', D.duration(EYE_BEAM), 10,
                    lambda s: hit('Eye Beam', D.effect(EYE_TICK, 0), 'shadow', 'spell', targets=n),
                    cooldown=D.cooldown(EYE_BEAM))
        for i in range(1, int(D.duration(EYE_BEAM) / every + 1e-6) + 1):
            sim.at(sim.hasted(every * i), lambda s: add_charges(1))

    def fel_rush(sim):
        hit('Fel Rush', D.effect(RUSH_HIT, 0), 'shadow', 'spell', targets=n)
        if buried():
            share = RUSH_RECALL_SHARE if pick(1, 'Fel Rush Recall') else RUSH_SHARE
            recall(sim, share, others=RUSH_OTHERS)
        sim.busy_until = sim.t + max(sim.gcd(), WALK_BACK + 0.5)

    def retreat(sim):
        hit('Vengeful Retreat', ap * D.coefficient(RETREAT_HIT, 'ap'), 'physical', 'melee', targets=n)
        if buried():
            recall(sim, RETREAT_SHARE)
        sim.busy_until = sim.t + WALK_BACK

    if pick(0, 'Searing Anchor'):
        sim.every(1.0, lambda s: buried() and hit('Searing Anchor', ap * SEARING_AP, 'shadow', 'dot', rune_hit=True))

    def meta(sim):
        st['meta_until'] = sim.t + META_SECONDS

    # ---- the rotation ------------------------------------------------------------------------------------------
    eye = pick(1, 'Eye of the Glaive')
    rush = pick(1, 'Fel Rush Recall')
    use_nova = n > 1 or pick(1, 'Nova Recall')
    vengeful = pick(2, 'Vengeful Catch')

    def rotation(sim):
        if sim.ready('Metamorphosis'):
            return lambda: sim.use('Metamorphosis', meta, cooldown=D.cooldown(META), gcd=0)
        if rune and st['glaive']:
            full = st['charges'] >= most
            ending = st['anchored_until'] - sim.t < 1.5
            ready = sim.ready('Throw Glaive') and st['charges'] >= 3
            if full and rush and sim.ready('Fel Rush'):
                return lambda: sim.use('Fel Rush', fel_rush, cooldown=D.cooldown(FEL_RUSH))
            if full and vengeful and sim.ready('Vengeful Retreat'):
                return lambda: sim.use('Vengeful Retreat', retreat, cooldown=D.cooldown(RETREAT))
            if full and pick(1, 'Nova Recall') and sim.ready('Chaos Nova') and sim.has('rage', NOVA_RAGE):
                return lambda: sim.use('Chaos Nova', nova, cooldown=D.cooldown(NOVA))
            if full or ending or ready:
                return lambda: sim.use('Recall Glaive', recall)
        if sim.ready('Fel Barrage') and sim.has('rage', 60):
            return lambda: sim.use('Fel Barrage', barrage, cooldown=D.cooldown(BARRAGE))
        if sim.ready('Throw Glaive') and not st['glaive']:
            return lambda: sim.use('Throw Glaive', throw_glaive, cooldown=D.cooldown(GLAIVE))
        if eye and buried() and sim.ready('Eye Beam') and sim.has('rage', EYE_RAGE):
            return lambda: eye_beam(sim)
        if sim.ready('Blade Dance') and sim.has('rage', DANCE_RAGE):
            def dance():
                sim.spend('rage', DANCE_RAGE)
                sim.use('Blade Dance', blade_dance, cooldown=D.cooldown(DANCE))
            return dance
        if use_nova and not pick(1, 'Nova Recall') and sim.ready('Chaos Nova') and sim.has('rage', NOVA_RAGE):
            return lambda: sim.use('Chaos Nova', nova, cooldown=D.cooldown(NOVA))
        if sim.ready('Immolation Aura'):
            return lambda: sim.use('Immolation Aura', immolation, cooldown=D.cooldown(IMMOLATION))
        if sim.ready('Felblade') and (not pick(0, 'Felblade Anchor') or buried()):
            return lambda: sim.use('Felblade', felblade, cooldown=D.cooldown(FELBLADE))
        if sim.has('rage', CHAOS_RAGE):
            def chaos():
                sim.spend('rage', CHAOS_RAGE)
                sim.use('Chaos Strike', chaos_strike)
            return chaos
        return lambda: sim.use("Demon's Bite", demons_bite)

    sim.run(rotation)
