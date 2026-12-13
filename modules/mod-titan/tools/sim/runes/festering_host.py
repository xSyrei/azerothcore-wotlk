"""Rune of the Festering Host (56), melee damage (its rework: a horde of Ghouls fed to Death Coil and Blood Boil):
src/runes.cpp RaiseHusk, HostTick, HostDiseaseTick, HostFeast, HostCoil, HostHit, HostFrenzy, HostArmy, ServantsTick;
constants at the HostModifier enum; spell scripts spell_titan_rune_extended_hit and spell_titan_rune_ghoul_frenzy.

The rune: every 2nd tick of the Hero's Frost Fever or Blood Plague, and Scourge Strike on a diseased enemy, raises a
Festering Ghoul (no cap): 15 sec, a swing every 2 sec for 16% of attack power as Shadow (a rune strike). Death Coil
and Blood Boil each consume up to 5 Ghouls for 25% more damage a Ghoul. Ghoul Frenzy: the Ghouls swing 150% faster
for 5 sec. Army of the Dead (instant with the rune): 10 Ghouls, 5 Liches (30% of attack power every 2.5 sec) and 5
Gargoyles (20% every 2 sec) for 30 sec; meanwhile Death Coil is a volley of 3 coils (each a disease).

The Hero (level 60, Unholy): six runes (two of each, 10 sec each), Runic Power as Rage (hero_resources.cpp). The kit:
Icy Touch (F, Frost Fever), Plague Strike (U, Blood Plague), Scourge Strike (F+U), Blood Strike (B), Blood Boil (B),
Death Coil (40 Rage), Ghoul Frenzy (U, 10 sec), Army of the Dead (BFU, 10 min: once in a 180 sec fight). Bone Shield
only with Bone Feast. The global cooldown 1.5 sec, not hasted.

Approximations: expected values; the pack's 5 enemies close together (the diseases spread to them once Blood Boil or
a burst hits them, ticking on all). Corpse Echo's 20% as an expected count. Restless Legion is the Army's cooldown
(4 min; 2 min with Night of the Dead).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 56, 'Festering Host', 'damage', 'striker'
SLOTS = [
    ['Swollen Ghouls', 'Shambling Horde', 'Enduring Ghouls', 'Gnawing Ghouls', 'Plagueborn'],
    ['Gluttonous Feast', 'Corpse Echo', 'Bursting Feast', 'Runic Feast', 'Bone Feast'],
    ['Endless Frenzy', 'Frenzied Feast', 'Grand Army', 'Ebon Plague', 'Restless Legion'],
]

# ---- the rune's numbers (src/runes.cpp) ------------------------------------------------------------------------
HUSK_S, ENDURING_S, HUSK_SWING_S, HUSK_SWING_AP, TICKS_PER_HUSK = 15.0, 25.0, 2.0, 0.16, 2
FEAST, GLUTTONY, FEAST_PER, FRENZIED_PER = 5, 8, 0.25, 0.40
FRENZY_S, ENDLESS_S, FRENZY_RATE, ENDLESS_HUSKS = 5.0, 10.0, 2.5, 3
ARMY_S, GRAND_S, GRAND_MORE, ARMY_GHOULS = 30.0, 40.0, 1.3, 10
LICHES, LICH_AP, LICH_S, GARGOYLES, GARGOYLE_AP, GARGOYLE_S = 5, 0.30, 2.5, 5, 0.20, 2.0
SWOLLEN, HORDE, ECHO_CHANCE, BURST_AP, BURST_SPLASH, RUNIC_AT = 0.40, 2, 0.20, 0.25, 0.40, 3
EBON_MORE, EBON_S, GNAWING_S = 0.15, 8.0, 1.0
GUARD = 40  # the server's guard on standing Ghouls (HUSKS_GUARD), not a design cap

# ---- the kit -----------------------------------------------------------------------------------------------------
SCOURGE, PLAGUE_STRIKE, BLOOD_STRIKE = D.rank_at(55090), D.rank_at(45462), D.rank_at(45902)
ICY_TOUCH, DEATH_COIL, DND = D.rank_at(45477), D.rank_at(47541), D.rank_at(43265)
CORPSE_EXPLOSION, CE_DAMAGE, GARGOYLE, GARGOYLE_STRIKE = D.rank_at(49158), 50444, D.rank_at(49206), 51963
RAISE_DEAD, BONE_SHIELD, AMS = D.rank_at(46584), D.rank_at(49222), D.rank_at(48707)
FROST_FEVER, BLOOD_PLAGUE, DND_TICK = 55095, 55078, 52212
RUNE_CD, GCD = 10.0, 1.5
BLOOD_BOIL, GHOUL_FRENZY, ARMY = D.rank_at(48721), D.rank_at(63560), D.rank_at(42650)
GAIN = {'Death and Decay': 15, 'Blood Boil': 10, 'Ghoul Frenzy': 10, 'Army of the Dead': 15, 'Scourge Strike': 15,
        'Icy Touch': 10, 'Plague Strike': 10, 'Blood Strike': 10, 'Pestilence': 10, 'Bone Shield': 10}
COST = {'Death and Decay': 'BFU', 'Blood Boil': 'B', 'Ghoul Frenzy': 'U', 'Army of the Dead': 'BFU',
        'Scourge Strike': 'FU', 'Icy Touch': 'F', 'Plague Strike': 'U', 'Blood Strike': 'B', 'Pestilence': 'B',
        'Bone Shield': 'U'}
RAGE = {'Death Coil': D.row(DEATH_COIL)[42] / 10.0, 'Corpse Explosion': D.row(CORPSE_EXPLOSION)[42] / 10.0,
        'Summon Gargoyle': D.row(GARGOYLE)[42] / 10.0, 'Anti-Magic Shell': D.row(AMS)[42] / 10.0}
SCOURGE_SHADOW = D.effect(SCOURGE, 2) / 100.0                           # a disease
DEATH_COIL_AP = 0.15
DND_HERO = 0.85                                                         # hero_resources.cpp:578
UNHOLY_BLIGHT = 0.10
GARGOYLE_POWER = 0.4                                                    # its spell power: the Hero's attack power
BONE_SHIELD_MORE = D.effect(BONE_SHIELD, 1) / 100.0
GHOUL_DPS, CLAW_EVERY = 220.0, 4.0


def _play(sim, picks, feast_at):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(runes={'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, ff=-1.0, bp=-1.0, husks=[], ebon=-1.0,
              bone=-1.0, frenzy=-1.0, army=-1.0, ticks=0, husk_id=0, echo=0.0, spread_ff=1, spread_bp=1)
    sim.resource('rage', 0, 100, 0)
    life = ENDURING_S if pick(0, 'Enduring Ghouls') else HUSK_S
    most = GLUTTONY if pick(1, 'Gluttonous Feast') else FEAST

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

    # ---- Ghouls --------------------------------------------------------------------------------------------------
    def raise_husk(until=None):
        if len(live_husks()) >= GUARD:
            return
        st['husk_id'] += 1
        hid = st['husk_id']
        st['husks'].append({'id': hid, 'until': until or sim.t + life})

        def swing(sim):
            husk = next((h for h in st['husks'] if h['id'] == hid), None)
            if not husk or sim.t > husk['until'] + 1e-6:
                if husk:
                    st['husks'].remove(husk)
                return
            m = 1.0 + (SWOLLEN if pick(0, 'Swollen Ghouls') else 0.0)
            deal('Festering Ghoul', HUSK_SWING_AP * ap * m, 'shadow', 'spell', rune_spell=True)
            if pick(0, 'Gnawing Ghouls'):
                for key in ('ff', 'bp'):
                    if sim.t < st[key]:
                        st[key] = min(sim.t + 15.0, st[key] + GNAWING_S)
            sim.at(HUSK_SWING_S / (FRENZY_RATE if sim.t < st['frenzy'] else 1.0), swing)
        sim.at(HUSK_SWING_S / (FRENZY_RATE if sim.t < st['frenzy'] else 1.0), swing)

    def live_husks():
        st['husks'] = [h for h in st['husks'] if h['until'] > sim.t + 1e-9]
        return st['husks']

    def disease_tick():
        if not rune:
            return
        st['ticks'] += 1
        if st['ticks'] >= (1 if pick(0, 'Plagueborn') else TICKS_PER_HUSK):
            st['ticks'] = 0
            raise_husk()

    def disease(key, spell_id):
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
            for _ in range(st['spread_' + key]):
                disease_tick()
            sim.at(period, land)
        sim.at(period, land)

    def spread():
        st['spread_ff'] = st['spread_bp'] = n

    def feast():
        """Up to 5 (8) Ghouls consumed: 25% (40% frenzied) more a Ghoul, and the options."""
        husks = sorted(live_husks(), key=lambda h: h['until'])
        eaten = husks[:most]
        for h in eaten:
            st['husks'].remove(h)
        k = len(eaten)
        if not k:
            return 1.0
        if pick(1, 'Bursting Feast'):
            deal('Bursting Feast', BURST_AP * ap * k, 'shadow', 'spell', rune_spell=True)
            if n > 1:
                deal('Bursting Feast', BURST_AP * ap * BURST_SPLASH * k, 'shadow', 'spell', targets=n - 1,
                     rune_spell=True)
                spread()
        if pick(1, 'Corpse Echo'):
            st['echo'] += ECHO_CHANCE * k
            while st['echo'] >= 1.0 - 1e-9:
                st['echo'] -= 1.0
                raise_husk()
        if pick(1, 'Runic Feast') and k >= RUNIC_AT:
            spent = [(t, kind, i) for kind, times in st['runes'].items() for i, t in enumerate(times) if t > sim.t]
            if spent:
                _, kind, i = min(spent)
                st['runes'][kind][i] = sim.t
        if pick(1, 'Bone Feast'):
            st['bone'] = max(st['bone'], sim.t + 20.0)
        if pick(2, 'Ebon Plague'):
            st['ebon'] = sim.t + EBON_S
        per = FRENZIED_PER if pick(2, 'Frenzied Feast') and sim.t < st['frenzy'] else FEAST_PER
        return 1.0 + per * k

    # ---- the kit's abilities --------------------------------------------------------------------------------------
    def icy_touch(sim):
        deal('Icy Touch', D.effect(ICY_TOUCH, 0) + D.coefficient(ICY_TOUCH, 'ap') * ap, 'frost', 'spell')
        disease('ff', FROST_FEVER)

    def plague_strike(sim):
        deal('Plague Strike', weapon_strike(PLAGUE_STRIKE), 'physical', 'melee')
        disease('bp', BLOOD_PLAGUE)

    def scourge_strike(sim):
        dealt = deal('Scourge Strike', weapon_strike(SCOURGE), 'physical', 'melee')
        if diseases():
            sim.hit('Scourge Strike (Shadow)', dealt / 1.3 * SCOURGE_SHADOW * diseases() * more('shadow'), 'shadow',
                    'dot')
            if rune:
                for _ in range(HORDE if pick(0, 'Shambling Horde') else 1):
                    raise_husk()

    def blood_strike(sim):
        deal('Blood Strike', weapon_strike(BLOOD_STRIKE) * (1 + D.effect(BLOOD_STRIKE, 2) / 200.0 * diseases()),
             'physical', 'melee')
        if pick(0, 'Shambling Horde') and diseases():
            for _ in range(HORDE):
                raise_husk()

    def coil_damage():
        return D.effect(DEATH_COIL, 0) + DEATH_COIL_AP * ap

    def death_coil(sim):
        m = feast() if rune else 1.0
        deal('Death Coil', coil_damage() * m, 'shadow', 'spell')
        if rune and sim.t < st['army']:
            deal('Death Coil (volley)', coil_damage() * m, 'shadow', 'spell', targets=2)
            if n > 1:
                spread()

    def blood_boil(sim):
        m = feast() if rune else 1.0
        deal('Blood Boil', (D.effect(BLOOD_BOIL, 0) + D.coefficient(BLOOD_BOIL, 'ap') * ap) * m, 'shadow', 'spell',
             targets=n)

    def ghoul_frenzy(sim):
        endless = pick(2, 'Endless Frenzy')
        st['frenzy'] = sim.t + (ENDLESS_S if endless else FRENZY_S)
        if endless:
            for _ in range(ENDLESS_HUSKS):
                raise_husk()

    def army(sim):
        grand = pick(2, 'Grand Army')
        span = GRAND_S if grand else ARMY_S
        st['army'] = sim.t + span
        for _ in range(ARMY_GHOULS):
            raise_husk(sim.t + span)
        m = GRAND_MORE if grand else 1.0
        sim.every(LICH_S, lambda s: s.t < st['army'] and deal('Risen Lich', LICH_AP * ap * m * LICHES, 'shadow',
                                                                    'spell', rune_spell=True))
        sim.every(GARGOYLE_S, lambda s: s.t < st['army'] and deal('Host Gargoyle', GARGOYLE_AP * ap * m * GARGOYLES,
                                                                        'nature', 'spell', rune_spell=True))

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
        husks = len(live_husks()) if rune else 0
        if rune and sim.ready('Army of the Dead') and can('Army of the Dead'):
            return lambda: act('Army of the Dead', army, cooldown=D.cooldown(ARMY))
        if pick(1, 'Bone Feast') and sim.ready('Bone Shield') and can('Bone Shield'):
            def bone(sim):
                st['bone'] = sim.t + D.duration(BONE_SHIELD)
            return lambda: act('Bone Shield', bone, cooldown=D.cooldown(BONE_SHIELD))
        if sim.t >= st['ff'] - 0.5 and can('Icy Touch'):
            return lambda: act('Icy Touch', icy_touch)
        if sim.t >= st['bp'] - 0.5 and can('Plague Strike'):
            return lambda: act('Plague Strike', plague_strike)
        if rune and husks >= 3 and sim.ready('Ghoul Frenzy') and can('Ghoul Frenzy'):
            return lambda: act('Ghoul Frenzy', ghoul_frenzy, cooldown=D.cooldown(GHOUL_FRENZY))
        if can('Scourge Strike'):
            return lambda: act('Scourge Strike', scourge_strike)
        coil = sim.has('rage', RAGE['Death Coil'])
        if coil and (not rune or husks >= feast_at or sim.has('rage', 90)):
            return lambda: act('Death Coil', death_coil)
        if can('Blood Boil') and (n > 1 or (rune and husks >= feast_at)):
            def boil(sim):
                blood_boil(sim)
                spread()
            return lambda: act('Blood Boil', boil)
        if can('Blood Strike'):
            return lambda: act('Blood Strike', blood_strike)
        return None

    sim.run(rotation)


def simulate(sim, picks):
    """With the rune, each run tried feasting at 1 to the feast's most Ghouls, the best kept."""
    if picks is None:
        return _play(sim, None, 1)
    most = GLUTTONY if SLOTS[1][picks[1]] == 'Gluttonous Feast' else FEAST
    best, value = 1, -1.0
    for feast_at in range(1, most + 1):
        trial = Sim(sim.p, sim.target, sim.duration)
        _play(trial, picks, feast_at)
        if sum(trial.damage.values()) > value + 1e-6:
            best, value = feast_at, sum(trial.damage.values())
    _play(sim, picks, best)
