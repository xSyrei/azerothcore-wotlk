"""Rune of the Festering Host (56), new rune from its dossier (.agents/plans/new-runes-55-57/
Rune_56_Festering_Host.pdf): prototype for .agents/plans/rune-rework/56_FesteringHost.md (this file is
56_FesteringHost.sim.py there). Nothing of it is built yet: every constant here is the doc's (DOSSIER: the dossier's
number, kept; TUNED: changed in the balance pass, the dossier's in the comment). TITAN_SIM_DOSSIER=1 plays the
dossier as written (the doc's "before").

The rune (tuned): Scourge Strike on an enemy with both the Hero's diseases raises a Festering Husk on it (one a
Strike; 3 at once, a 4th replacing the oldest): 15 sec, a swing every 2 sec for 16% of attack power as Shadow (a rune
strike). Death Coil on the enemy bursts every Husk on it: each deals 31% of attack power as Shadow for each Husk
bursting with it (93% each, 2.8 times attack power in all, at 3) to that enemy, a tenth of that to the other enemies
within 6 yards, and gives them the diseases (the dossier's: 35% each, to everything within 6 yards in full).

The Hero (level 60, Unholy): six runes (two of each, 10 sec each), Runic Power as Rage (the swings' Rage, and each
rune ability's Runic Power as Rage: hero_resources.cpp). The kit: Icy Touch (F, Frost Fever), Plague Strike (U,
Blood Plague), Scourge Strike (F+U), Blood Strike (B), Death Coil (40 Rage). Raise Dead, Death and Decay,
Pestilence, Corpse Explosion, Unholy Blight, Bone Shield (U), Death Pact, Summon Gargoyle and Anti-Magic Shell only
when their option is picked (their own damage counted). The global cooldown 1.5 sec (no presence), not hasted.

Kit numbers (Spell.dbc at 60; AC's spell_dk scripts): Scourge Strike 55090 70% of (normalized weapon + 340) Physical,
then 12% of it as Shadow a disease; Plague Strike 49917 50% of (normalized + 151); Blood Strike 49926 40% of
(normalized + 295), 12.5% more a disease; Icy Touch 45477 132 + 10% of attack power Frost; Frost Fever and Blood
Plague 55095 / 55078 a tick every 3 sec for 15 sec (19.2 / 23.6 + 6.325% of attack power); Death Coil 47541 167 + 15%
of attack power Shadow; Death and Decay 43265 26 + 4.8% of attack power a second for 10 sec, 15% less for a Hero
(hero_resources.cpp), 30 sec, B+F+U; Corpse Explosion 51325 192 + 10.5% of attack power, 40 Rage, 5 sec; Unholy
Blight 49194 10% of Death Coil over 10 sec; Summon Gargoyle 49206 60 Rage, 30 sec, 3 min: Gargoyle Strike 51963 60 +
45.3% of its spell power (40% of the Hero's attack power), a 2 sec cast; Raise Dead 46584 a ghoul for 60 sec, 3 min.

Approximations: hits and procs are expected values; runes and Rage deterministic. The ghoul (Gnawing Husks only):
GHOUL_DPS a second of its swings and Claw (AC's ghoul: 589 + its Strength and Agility in attack power, a level 60
creature's weapon), its Claw every 4 sec. Bone Shield's charges last (the Hero is not the one hit). Corpse Echo's
30% (20% tuned) as an expected count. The pack: 5 enemies close together (the bursts' 6 yards and Pestilence's 10
find all); a burst gives the pack the diseases, ticking on all 5 from then on. Death Pact and Anti-Magic Feast (tuned:
an absorb) are survival. Rotation: diseases kept, Scourge Strike on every Frost and Unholy pair, Blood Strike on the
Blood runes; the bursts (Death Coil, Pestilence or Corpse Explosion) at 1 to 5 Husks, each run tried each way and the
best kept, or on a Husk about to end; Death Coil as a Rage spender only with no Husk up. Defiling Burst: Death and
Decay laid once the set is one Husk short (its runes kept for it), the bursts held for it and made in it.
"""

import os

import data as D
from engine import Sim

DOSSIER = bool(os.environ.get('TITAN_SIM_DOSSIER'))

RUNE, NAME, ROLE, PROFILE = 56, 'Festering Host', 'damage', 'striker'
SLOTS = [
    ['Swollen Husks', 'Shambling Horde', 'Enduring Husks', 'Gnawing Husks', 'Bone Husks'],
    ['Corpse Echo', 'Defiling Burst', 'Plague Burst', 'Corpse Explosion', 'Blighted Burst'],
    ['Virulence', 'Ebon Plague', 'Death Pact', "Gargoyle's Host", 'Anti-Magic Feast'],
]

# ---- the rune's numbers (the doc) ----------------------------------------------------------------------------------
HUSK_S, HUSK_SWING_S, HUSKS = 15.0, 2.0, 3          # TUNED (the dossier: 10 sec)
HUSK_SWING_AP = 0.16            # TUNED (the dossier: 10%)
BURST_AP = 0.31                 # TUNED: for each Husk bursting with it (the dossier: 35%, alone)
BURST_TOGETHER = True           # TUNED (the dossier: no)
BURST_SPLASH = 0.10             # TUNED: to other enemies within 6 yards of the Husk (the dossier: all, in full)
GHOUL_HASTE, GHOUL_HASTE_S = 0.20, 6.0              # DOSSIER (Raise Dead interaction)
DND_BURST = 0.50                # DOSSIER (Death and Decay interaction)
PESTILENCE_BURST = 0.70         # DOSSIER (Pestilence interaction)
# Slot 1
SWOLLEN = 0.40                  # TUNED (the dossier: 50%)
HORDE_HUSKS = 5                 # DOSSIER
HORDE_BLOOD_STRIKE, HORDE_EVERY = True, 30.0    # TUNED: Blood Strike raises a Husk too, once every 30 sec (the
                                                # dossier: 5 Husks only)
ENDURING_S, ENDURING_MORE = 20.0, 0.15              # TUNED (the dossier: 16 sec, 25%)
GNAWING_MORE = 0.25             # DOSSIER
GNAWING_SOONER = 10.0           # TUNED: a Husk raised takes it off Raise Dead's cooldown (the dossier: none)
BONE_CHARGES, BONE_EVERY = 3, 20.0                  # DOSSIER
BONE_HUSKS_MORE = 0.35          # TUNED: Husks deal more while Bone Shield holds (the dossier: none)
# Slot 2
ECHO_CHANCE = 0.20              # TUNED (the dossier: 30%)
DEFILING_BURST = 2.50           # TUNED (the dossier: 100%)
PLAGUE_BURST = 1.30             # TUNED (the dossier: 100%)
CORPSE_BURST = 1.30             # TUNED (the dossier: 150%)
BLIGHTED_SHARE, BLIGHTED_S = 0.15, 10.0             # DOSSIER
# Slot 3
EBON_MORE, EBON_S = 0.15, 8.0                       # TUNED (the dossier: 8%)
VIRULENCE_S = 2.0               # TUNED: a burst extends the diseases (the dossier: renews them)
GARGOYLE_HUSK_EVERY = 8.0       # DOSSIER
FEAST_RAGE = 5                  # DOSSIER only (tuned: a burst in Anti-Magic Shell absorbs 2% of maximum health a
                                # Husk, survival, not modelled)
if DOSSIER:
    HUSK_SWING_AP, BURST_AP, BURST_SPLASH, GNAWING_SOONER = 0.10, 0.35, 1.0, 0.0
    BURST_TOGETHER, HUSK_S, ENDURING_S, ENDURING_MORE = False, 10.0, 16.0, 0.25
    SWOLLEN, EBON_MORE, DEFILING_BURST, HORDE_BLOOD_STRIKE = 0.50, 0.08, 1.00, False
    ECHO_CHANCE, PLAGUE_BURST, BONE_HUSKS_MORE, CORPSE_BURST = 0.30, 1.00, 0.0, 1.50

# ---- the kit -----------------------------------------------------------------------------------------------------
SCOURGE, PLAGUE_STRIKE, BLOOD_STRIKE = D.rank_at(55090), D.rank_at(45462), D.rank_at(45902)
ICY_TOUCH, DEATH_COIL, DND = D.rank_at(45477), D.rank_at(47541), D.rank_at(43265)
CORPSE_EXPLOSION, CE_DAMAGE, GARGOYLE, GARGOYLE_STRIKE = D.rank_at(49158), 50444, D.rank_at(49206), 51963
RAISE_DEAD, BONE_SHIELD, AMS = D.rank_at(46584), D.rank_at(49222), D.rank_at(48707)
FROST_FEVER, BLOOD_PLAGUE, DND_TICK = 55095, 55078, 52212
RUNE_CD, GCD = 10.0, 1.5
GAIN = {'Death and Decay': 15, 'Scourge Strike': 15, 'Icy Touch': 10, 'Plague Strike': 10, 'Blood Strike': 10,
        'Pestilence': 10, 'Bone Shield': 10}
COST = {'Death and Decay': 'BFU', 'Scourge Strike': 'FU', 'Icy Touch': 'F', 'Plague Strike': 'U', 'Blood Strike': 'B',
        'Pestilence': 'B', 'Bone Shield': 'U'}
RAGE = {'Death Coil': D.row(DEATH_COIL)[42] / 10.0, 'Corpse Explosion': D.row(CORPSE_EXPLOSION)[42] / 10.0,
        'Summon Gargoyle': D.row(GARGOYLE)[42] / 10.0, 'Anti-Magic Shell': D.row(AMS)[42] / 10.0}
SCOURGE_SHADOW = D.effect(SCOURGE, 2) / 100.0                           # a disease
DEATH_COIL_AP = 0.15
DND_HERO = 0.85                                                         # hero_resources.cpp:578
UNHOLY_BLIGHT = 0.10
GARGOYLE_POWER = 0.4                                                    # its spell power: the Hero's attack power
BONE_SHIELD_MORE = D.effect(BONE_SHIELD, 1) / 100.0
GHOUL_DPS, CLAW_EVERY = 220.0, 4.0


def _play(sim, picks, burst_at):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(runes={'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, ff=-1.0, bp=-1.0, husks=[], dnd=-1.0,
              ebon=-1.0, ghoul=-1.0, ghoul_haste=-1.0, bone=-1.0, bone_at=-99.0, ams=-1.0, gargoyle=-1.0,
              gargoyle_husk_at=-99.0, horde_at=-99.0, blight_tick=0.0, blight_until=-1.0, husk_id=0)
    sim.resource('rage', 0, 100, 0)
    most = HORDE_HUSKS if pick(0, 'Shambling Horde') else HUSKS
    life = ENDURING_S if pick(0, 'Enduring Husks') else HUSK_S

    # ---- runes ---------------------------------------------------------------------------------------------
    def rune_ready(kind):
        return any(t <= sim.t + 1e-9 for t in st['runes'][kind])

    def can(name):
        return all(rune_ready(k) for k in COST[name])

    def pay(name):
        for k in COST[name]:
            times = st['runes'][k]
            i = min(range(2), key=lambda j: times[j])
            times[i] = sim.t + RUNE_CD
        sim.gain('rage', GAIN.get(name, 0))

    def act(name, fn, cooldown=0.0):
        if name in COST:
            pay(name)
        if name in RAGE:
            sim.spend('rage', RAGE[name])
        sim.counts[name] += 1
        if cooldown:
            sim.start_cooldown(name, cooldown)
        sim.busy_until = sim.t + GCD
        fn(sim)

    # ---- damage ---------------------------------------------------------------------------------------------------
    def more(school):
        m = 1.0
        if sim.t < st['bone']:
            m *= 1.0 + BONE_SHIELD_MORE
        if school == 'shadow' and sim.t < st['ebon']:
            m *= 1.0 + EBON_MORE
        return m

    def deal(source, amount, school, kind, targets=1, rune_spell=False):
        landed = 1.0 if rune_spell else None
        return sim.hit(source, amount * more(school), school, kind, targets=targets, rune=rune_spell, landed=landed)

    def diseases():
        return (sim.t < st['ff']) + (sim.t < st['bp'])

    def weapon_strike(spell_id, bonus_index=0, share_index=1):
        return (sim.normalized() + D.effect(spell_id, bonus_index)) * D.effect(spell_id, share_index) / 100.0

    def disease(key, spell_id, extend=0.0):
        """Frost Fever or Blood Plague on the target (and the pack's others once spread): put up for its 15 sec, or
        extend sec more; a tick every 3 sec while it lasts (its timer runs on)."""
        if extend:
            if sim.t < st[key]:
                st[key] += extend
            return
        st[key] = sim.t + D.duration(spell_id)
        if st.get('ticking_' + key):
            return
        st['ticking_' + key] = True
        period = D.amplitude(spell_id, 0) / 1000.0
        tick = D.effect(spell_id, 0) + D.coefficient(spell_id, 'ap_dot') * ap
        school = 'frost' if spell_id == FROST_FEVER else 'shadow'
        name = 'Frost Fever' if spell_id == FROST_FEVER else 'Blood Plague'

        def land(sim):
            if sim.t > st[key] + 1e-6:
                st['ticking_' + key] = False
                return
            deal(name, tick, school, 'dot', targets=st['spread_' + key])
            sim.at(period, land)
        sim.at(period, land)
    st['spread_ff'] = st['spread_bp'] = 1

    def spread(targets):
        """The bursts give the diseases to every enemy they hit (the target's own timers: an approximation)."""
        st['spread_ff'] = st['spread_bp'] = max(st['spread_ff'], targets)

    # ---- Husks ---------------------------------------------------------------------------------------------------
    def husk_more():
        m = 1.0
        if pick(0, 'Enduring Husks'):
            m *= 1.0 + ENDURING_MORE
        if pick(0, 'Gnawing Husks') and sim.t < st['ghoul']:
            m *= 1.0 + GNAWING_MORE
        if pick(0, 'Bone Husks') and sim.t < st['bone']:
            m *= 1.0 + BONE_HUSKS_MORE
        return m

    def raise_husk():
        if len(st['husks']) >= most:
            st['husks'].pop(0)                                              # a 4th replaces the oldest
        st['husk_id'] += 1
        hid = st['husk_id']
        st['husks'].append({'id': hid, 'until': sim.t + life})
        if pick(0, 'Bone Husks') and sim.t - st['bone_at'] >= BONE_EVERY - 1e-9:
            st['bone_at'] = sim.t
            st['bone'] = sim.t + BONE_EVERY                                 # a charge back, up to 3 every 20 sec
        if pick(0, 'Gnawing Husks'):
            sim.reduce_cooldown('Raise Dead', GNAWING_SOONER)

        def swing(sim):
            husk = next((h for h in st['husks'] if h['id'] == hid), None)
            if not husk or sim.t > husk['until'] + 1e-6:
                if husk:
                    st['husks'].remove(husk)
                return
            deal('Festering Husk', HUSK_SWING_AP * ap * husk_more(), 'shadow', 'spell', rune_spell=True)
            speed = HUSK_SWING_S / (1.0 + (GHOUL_HASTE if sim.t < st['ghoul_haste'] else 0.0))
            sim.at(speed, swing)
        sim.at(HUSK_SWING_S, swing)

    def live_husks():
        st['husks'] = [h for h in st['husks'] if h['until'] > sim.t + 1e-9]
        return st['husks']

    def burst(share):
        """Every Husk on the enemy bursts: BURST_AP of attack power to it, BURST_SPLASH of that to the others."""
        husks = live_husks()
        if not husks:
            return
        count = len(husks)
        st['husks'] = []
        m = share * husk_more()
        if pick(0, 'Swollen Husks'):
            m *= 1.0 + SWOLLEN
        if sim.t < st['dnd']:
            m *= 1.0 + (DEFILING_BURST if pick(1, 'Defiling Burst') else DND_BURST)
        each = BURST_AP * ap * m * (count if BURST_TOGETHER else 1)    # each Husk bursting feeds the others
        deal('Husk burst', each * count, 'shadow', 'spell', rune_spell=True)
        if n > 1:
            deal('Husk burst', each * count * BURST_SPLASH, 'shadow', 'spell', targets=n - 1, rune_spell=True)
            spread(n)
        if pick(2, 'Virulence'):
            if DOSSIER:
                disease('ff', FROST_FEVER)
                disease('bp', BLOOD_PLAGUE)
            else:
                disease('ff', FROST_FEVER, VIRULENCE_S)
                disease('bp', BLOOD_PLAGUE, VIRULENCE_S)
        if pick(2, 'Ebon Plague'):
            st['ebon'] = sim.t + EBON_S
        if pick(1, 'Blighted Burst'):
            blight(each * count * BLIGHTED_SHARE)
            if n > 1:
                blight(each * count * BURST_SPLASH * BLIGHTED_SHARE * (n - 1))
        if pick(1, 'Corpse Echo'):
            for _ in range(count):
                st['echo'] = st.get('echo', 0.0) + ECHO_CHANCE
            while st['echo'] >= 1.0 - 1e-9:                                 # expected: 30% of the bursts
                st['echo'] -= 1.0
                raise_husk()
        if pick(2, 'Anti-Magic Feast'):
            sim.gain('rage', FEAST_RAGE * count if sim.t < st['ams'] else 0)

    def blight(total):
        left = st['blight_tick'] * max(0, round(st['blight_until'] - sim.t)) if sim.t < st['blight_until'] else 0.0
        st['blight_tick'] = (left + total) / BLIGHTED_S
        st['blight_until'] = sim.t + BLIGHTED_S

    def blight_tick(sim):
        if sim.t <= st['blight_until'] + 1e-6 and st['blight_tick']:
            deal('Blighted Burst', st['blight_tick'], 'shadow', 'dot', rune_spell=True)
    if pick(1, 'Blighted Burst'):
        sim.every(1.0, blight_tick)

    # ---- the kit's abilities --------------------------------------------------------------------------------------
    def icy_touch(sim):
        deal('Icy Touch', D.effect(ICY_TOUCH, 0) + D.coefficient(ICY_TOUCH, 'ap') * ap, 'frost', 'spell')
        disease('ff', FROST_FEVER)

    def plague_strike(sim):
        deal('Plague Strike', weapon_strike(PLAGUE_STRIKE), 'physical', 'melee')
        disease('bp', BLOOD_PLAGUE)

    def scourge_strike(sim):
        both = diseases() == 2
        dealt = deal('Scourge Strike', weapon_strike(SCOURGE), 'physical', 'melee')
        if diseases():
            sim.hit('Scourge Strike (Shadow)', dealt / 1.3 * SCOURGE_SHADOW * diseases() * more('shadow'), 'shadow',
                    'dot')
        if rune and both:
            raise_husk()

    def blood_strike(sim):
        both = diseases() == 2
        deal('Blood Strike', weapon_strike(BLOOD_STRIKE) * (1 + D.effect(BLOOD_STRIKE, 2) / 200.0 * diseases()),
             'physical', 'melee')
        if pick(0, 'Shambling Horde') and HORDE_BLOOD_STRIKE and both and sim.t - st['horde_at'] >= HORDE_EVERY - 1e-9:
            st['horde_at'] = sim.t
            raise_husk()

    def death_coil(sim):
        dealt = deal('Death Coil', D.effect(DEATH_COIL, 0) + DEATH_COIL_AP * ap, 'shadow', 'spell')
        if pick(1, 'Blighted Burst'):                                         # Unholy Blight's own share
            deal('Unholy Blight (enabler)', dealt / 1.3 * UNHOLY_BLIGHT, 'shadow', 'dot')
        if rune:
            burst(1.0)

    def pestilence(sim):
        spread(n)
        if rune:
            burst(PLAGUE_BURST if pick(1, 'Plague Burst') else PESTILENCE_BURST)

    def corpse_explosion(sim):
        deal('Corpse Explosion (enabler)', D.effect(CORPSE_EXPLOSION, 0) + D.coefficient(CE_DAMAGE, 'ap') * ap,
             'shadow', 'spell', targets=n)
        burst(CORPSE_BURST)

    def death_and_decay(sim):
        st['dnd'] = sim.t + D.duration(DND)
        tick = (D.effect(DND, 0) + D.coefficient(DND_TICK, 'ap') * ap) * DND_HERO
        for i in range(1, int(D.duration(DND)) + 1):
            sim.at(float(i), lambda s: deal('Death and Decay (enabler)', tick, 'shadow', 'dot', targets=n))

    def raise_dead(sim):
        st['ghoul'] = sim.t + D.duration(46585)

    def ghoul_tick(sim):
        if sim.t < st['ghoul']:
            sim.hit('Ghoul (enabler)', GHOUL_DPS, 'physical', 'auto', landed=1.0, crit=0.0)
            if int(sim.t) % int(CLAW_EVERY) == 0 and live_husks():
                st['ghoul_haste'] = sim.t + GHOUL_HASTE_S                    # Claw on an enemy with a Husk
    if pick(0, 'Gnawing Husks'):
        sim.every(1.0, ghoul_tick)

    def gargoyle(sim):
        st['gargoyle'] = sim.t + 30.0
        strike = D.effect(GARGOYLE_STRIKE, 0) + D.coefficient(GARGOYLE_STRIKE) * GARGOYLE_POWER * ap
        cast = D.cast_time(GARGOYLE_STRIKE) / (1.0 + p.haste)

        def bolt(sim):
            if sim.t > st['gargoyle'] + 1e-6:
                return
            deal("Gargoyle (enabler)", strike, 'nature', 'spell')
            if sim.t - st['gargoyle_husk_at'] >= GARGOYLE_HUSK_EVERY - 1e-9:
                st['gargoyle_husk_at'] = sim.t
                raise_husk()
            sim.at(cast, bolt)
        sim.at(cast, bolt)

    # ---- swings and Rage ----------------------------------------------------------------------------------------
    level = p.level
    conversion = 0.0091107836 * level * level + 3.225598133 * level + 4.2652911

    def swing(sim):
        dealt = deal('Auto attack', sim.weapon(), 'physical', 'auto')
        landed = sim.melee_land(False)
        hit_factor = p.weapon[2] * 3.5 * (1 + p.melee_crit)
        if landed:
            per = dealt / landed
            rage = min((per / conversion * 7.5 + hit_factor) / 2.0, per / conversion * 15.0)
            sim.gain('rage', rage * landed)
        sim.at(p.weapon[2] / (1.0 + p.haste), swing)
    sim.at(0.0, swing)

    # ---- the rotation -----------------------------------------------------------------------------------------
    def rotation(sim):
        if pick(0, 'Bone Husks') and sim.ready('Bone Shield') and can('Bone Shield'):
            def bone(sim):
                st['bone'] = sim.t + D.duration(BONE_SHIELD)
            return lambda: act('Bone Shield', bone, cooldown=D.cooldown(BONE_SHIELD))
        if pick(0, 'Gnawing Husks') and sim.ready('Raise Dead'):
            return lambda: act('Raise Dead', raise_dead, cooldown=D.cooldown(RAISE_DEAD))
        if pick(2, "Gargoyle's Host") and sim.ready('Summon Gargoyle') and sim.has('rage', RAGE['Summon Gargoyle']):
            return lambda: act('Summon Gargoyle', gargoyle, cooldown=D.cooldown(GARGOYLE))
        if pick(2, 'Anti-Magic Feast') and DOSSIER and sim.ready('Anti-Magic Shell') and len(live_husks()) >= 2 \
                and sim.has('rage', RAGE['Anti-Magic Shell'] + RAGE['Death Coil']):
            def shell(sim):
                st['ams'] = sim.t + D.duration(AMS)
            return lambda: act('Anti-Magic Shell', shell, cooldown=D.cooldown(AMS))
        if pick(1, 'Defiling Burst') and sim.ready('Death and Decay') and can('Death and Decay') \
                and len(live_husks()) >= burst_at - 1:
            return lambda: act('Death and Decay', death_and_decay, cooldown=D.cooldown(DND))
        husks = len(live_husks()) if rune else 0
        soon = rune and any(h['until'] - sim.t < GCD + 0.1 for h in st['husks'])
        # Defiling Burst: Death and Decay's runes kept once it is ready; the bursts held for it when it is near, and
        # any Husk burst while it lies.
        defile = pick(1, 'Defiling Burst')
        keep = defile and sim.ready('Death and Decay') and husks >= burst_at - 1
        need = burst_at
        if defile and sim.t < st['dnd']:
            need = 1 if st['dnd'] - sim.t < GCD + 0.5 else burst_at
        elif defile and sim.cooldown_left('Death and Decay') < 4.0:
            need = 99

        def spare(name):
            return can(name) and (not keep or all(sum(t <= sim.t + 1e-9 for t in st['runes'][k]) >= 2
                                                  for k in COST[name]))
        if sim.t >= st['ff'] - 0.5 and can('Icy Touch'):
            return lambda: act('Icy Touch', icy_touch)
        if sim.t >= st['bp'] - 0.5 and can('Plague Strike'):
            return lambda: act('Plague Strike', plague_strike)
        if spare('Scourge Strike'):
            return lambda: act('Scourge Strike', scourge_strike)
        if pick(1, 'Corpse Explosion') and husks and (husks >= need or soon) and sim.ready('Corpse Explosion') \
                and sim.has('rage', RAGE['Corpse Explosion']):
            return lambda: act('Corpse Explosion', corpse_explosion, cooldown=D.cooldown(CORPSE_EXPLOSION))
        if pick(1, 'Plague Burst') and husks and (husks >= need or soon) and can('Pestilence'):
            return lambda: act('Pestilence', pestilence)
        coil = sim.has('rage', RAGE['Death Coil'])
        if coil and (not rune or (husks and (husks >= need or soon)) or (sim.has('rage', 90) and not husks)):
            return lambda: act('Death Coil', death_coil)
        if spare('Blood Strike'):
            return lambda: act('Blood Strike', blood_strike)
        return None

    sim.run(rotation)


def simulate(sim, picks):
    """With the rune, each run tried bursting at 1, 2 and 3 Husks (or 5 with Shambling Horde), the best kept."""
    if picks is None:
        return _play(sim, None, 1)
    best, value = 1, -1.0
    for burst_at in (1, 2, 3, 4, 5):
        trial = Sim(sim.p, sim.target, sim.duration)
        _play(trial, picks, burst_at)
        if sum(trial.damage.values()) > value + 1e-6:
            best, value = burst_at, sum(trial.damage.values())
    _play(sim, picks, best)
