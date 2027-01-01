"""Rune of the Festering Host (56), melee damage (its rework: a horde of Ghouls fed to Death Coil and Blood Boil):
src/runes.cpp RaiseHusk, HostTick, HostDiseaseTick, HostFeast, HostCoil, HostVolleyHit, HostHit, HostFrenzy;
constants at the HostModifier enum; spell script spell_titan_rune_extended_hit.

The rune: every 2nd tick of the Hero's Frost Fever or Blood Plague, and Scourge Strike on a diseased enemy, raises a
Festering Ghoul (25 at most, HUSKS_GUARD): 15 sec, a swing every 2 sec for 9% of attack power as Shadow (a rune
strike). Death Coil and Blood Boil each consume up to 5 Ghouls for 25% more damage a Ghoul. A full feast (5 Ghouls)
turns Death Coil into a volley of 3 coils, each giving a disease only to an enemy that has none of the Hero's
(2026-12-24: the volley no longer feeds the pack's ticks). With 8 or more Ghouls standing they frenzy (once every 30
sec): they swing 150% faster for 5 sec.

The Hero (level 60, Unholy): six runes (two of each, 10 sec each), Runic Power as Rage (hero_resources.cpp). The kit:
Icy Touch (F, Frost Fever), Plague Strike (U, Blood Plague), Scourge Strike (F+U), Blood Strike (B), Blood Boil (B),
Death Coil (40 Rage). The global cooldown 1.5 sec, not hasted.

Approximations: expected values; the pack's 5 enemies close together (the diseases spread to them once Blood Boil or
a burst hits them, ticking on all). Corpse Echo's 10% as an expected count. Scourge Strike leaves the runes for a
disease due within REFRESH_HOLD sec, and each run tries its feasts (Death Coil at 1-5 Ghouls; in a pack Blood Boil at
0-5 or only with Death Coil's): a run's Ghouls swung 3-8 times over on its rune timing and Blood Boil's appetite.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 56, 'Festering Host', 'damage', 'striker'
# Three a slot (2026-12-24): 1 burst, 2 sustained, 3 how the build plays.
SLOTS = [
    ['Plague Volley', 'Bursting Feast', 'Endless Frenzy'],
    ['Plagueborn', 'Gnawing Ghouls', 'Swollen Ghouls'],
    ['Shambling Horde', 'Runic Feast', 'Corpse Echo'],
]

# ---- the rune's numbers (src/runes.cpp) ------------------------------------------------------------------------
HUSK_S, HUSK_SWING_S, HUSK_SWING_AP, TICKS_PER_HUSK = 15.0, 2.0, 0.09, 2     # 10.8% to 2027-01-01
FEAST, FEAST_PER = 5, 0.25
FRENZY_S, FRENZY_RATE, FRENZY_AT, FRENZY_EVERY = 5.0, 2.5, 8, 30.0
GUARD = 25                                              # HUSKS_GUARD: a new Ghoul takes the oldest's place
# Its options.
VOLLEY_MORE, VOLLEY_HUSKS = 1.2, 1                      # Plague Volley: a Ghoul a coil
BURST_AP, BURST_SPLASH = 0.20, 0.40                     # Bursting Feast
ENDLESS_S, ENDLESS_HUSKS = 12.0, 8                      # Endless Frenzy
PLAGUEBORN_S = 5.0                                      # Plagueborn: every tick, its Ghouls 5 sec
GNAWING_S, GNAWING_FRENZY = 1.0, 0.1                 # Gnawing Ghouls: an attack, 0.1 sec off the frenzy's wait
SWOLLEN = 0.50
HORDE, RUNIC_AT, ECHO_CHANCE = 3, 3, 0.10

# ---- the kit -----------------------------------------------------------------------------------------------------
SCOURGE, PLAGUE_STRIKE, BLOOD_STRIKE = D.rank_at(55090), D.rank_at(45462), D.rank_at(45902)
ICY_TOUCH, DEATH_COIL, DND = D.rank_at(45477), D.rank_at(47541), D.rank_at(43265)
CORPSE_EXPLOSION, CE_DAMAGE, GARGOYLE, GARGOYLE_STRIKE = D.rank_at(49158), 50444, D.rank_at(49206), 51963
RAISE_DEAD, AMS = D.rank_at(46584), D.rank_at(48707)
FROST_FEVER, BLOOD_PLAGUE, DND_TICK = 55095, 55078, 52212
RUNE_CD, GCD = 10.0, 1.5
REFRESH_HOLD = 4.0
BLOOD_BOIL = D.rank_at(48721)
GAIN = {'Death and Decay': 15, 'Blood Boil': 10, 'Scourge Strike': 15, 'Icy Touch': 10, 'Plague Strike': 10,
        'Blood Strike': 10, 'Pestilence': 10}
COST = {'Death and Decay': 'BFU', 'Blood Boil': 'B', 'Scourge Strike': 'FU', 'Icy Touch': 'F', 'Plague Strike': 'U',
        'Blood Strike': 'B', 'Pestilence': 'B'}
RAGE = {'Death Coil': D.row(DEATH_COIL)[42] / 10.0, 'Corpse Explosion': D.row(CORPSE_EXPLOSION)[42] / 10.0,
        'Summon Gargoyle': D.row(GARGOYLE)[42] / 10.0, 'Anti-Magic Shell': D.row(AMS)[42] / 10.0}
SCOURGE_SHADOW = D.effect(SCOURGE, 2) / 100.0                           # a disease
DEATH_COIL_AP = 0.15
DND_HERO = 0.85                                                         # hero_resources.cpp:578
UNHOLY_BLIGHT = 0.10
GARGOYLE_POWER = 0.4                                                    # its spell power: the Hero's attack power
GHOUL_DPS, CLAW_EVERY = 220.0, 4.0


def _play(sim, picks, feast_at, boil_at=1):
    rune = picks is not None
    chosen = {SLOTS[i][j] for i, j in enumerate(picks)} if rune else set()
    pick = (lambda slot, name: name in chosen)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(runes={'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, ff=-1.0, bp=-1.0, husks=[],
              frenzy=-1.0, frenzy_at=-FRENZY_EVERY, volley=False, raised=0, ticks=0, husk_id=0, echo=0.0,
              spread_ff=1, spread_bp=1)
    sim.resource('rage', 0, 100, 0)
    life = PLAGUEBORN_S if pick(1, 'Plagueborn') else HUSK_S
    most = FEAST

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

    def deal(source, amount, school, kind, targets=1, rune_spell=False):
        landed = 1.0 if rune_spell else None
        return sim.hit(source, amount, school, kind, targets=targets, rune=rune_spell, landed=landed)

    def diseases():
        return (sim.t < st['ff']) + (sim.t < st['bp'])

    def weapon_strike(spell_id, bonus_index=0, share_index=1):
        return (sim.normalized() + D.effect(spell_id, bonus_index)) * D.effect(spell_id, share_index) / 100.0

    # ---- Ghouls --------------------------------------------------------------------------------------------------
    def raise_husk():
        if len(live_husks()) >= GUARD:                                  # the oldest gives its place
            st['husks'].remove(min(st['husks'], key=lambda h: h['until']))
        st['husk_id'] += 1
        hid = st['husk_id']
        st['raised'] += 1
        st['husks'].append({'id': hid, 'until': sim.t + life})
        if len(st['husks']) >= FRENZY_AT and sim.t >= st['frenzy_at'] + FRENZY_EVERY - 1e-9 \
                and sim.t >= st['frenzy'] - 1e-9:
            frenzy()

        def swing(sim):
            husk = next((h for h in st['husks'] if h['id'] == hid), None)
            if not husk or sim.t > husk['until'] + 1e-6:
                if husk:
                    st['husks'].remove(husk)
                return
            m = 1.0 + (SWOLLEN if pick(1, 'Swollen Ghouls') else 0.0)
            deal('Festering Ghoul', HUSK_SWING_AP * ap * m, 'shadow', 'spell', rune_spell=True)
            if pick(1, 'Gnawing Ghouls'):
                for key in ('ff', 'bp'):
                    if sim.t < st[key]:
                        st[key] = min(sim.t + 15.0, st[key] + GNAWING_S)
                st['frenzy_at'] -= GNAWING_FRENZY
            sim.at(HUSK_SWING_S / (FRENZY_RATE if sim.t < st['frenzy'] else 1.0), swing)
        sim.at(HUSK_SWING_S / (FRENZY_RATE if sim.t < st['frenzy'] else 1.0), swing)

    def live_husks():
        st['husks'] = [h for h in st['husks'] if h['until'] > sim.t + 1e-9]
        return st['husks']

    def disease_tick():
        if not rune:
            return
        st['ticks'] += 1
        if st['ticks'] >= (1 if pick(1, 'Plagueborn') else TICKS_PER_HUSK):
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
        """Up to 5 Ghouls consumed: 25% more a Ghoul, and the options."""
        k = 0
        st['volley'] = False
        for h in sorted(live_husks(), key=lambda h: h['until']):
            if k >= most:
                break
            st['husks'].remove(h)
            k += 1
        if not k:
            return 1.0
        st['volley'] = k >= FEAST
        if pick(0, 'Bursting Feast'):
            deal('Bursting Feast', BURST_AP * ap * k, 'shadow', 'spell', rune_spell=True)
            if n > 1:
                deal('Bursting Feast', BURST_AP * ap * BURST_SPLASH * k, 'shadow', 'spell', targets=n - 1,
                     rune_spell=True)
                spread()
        if pick(2, 'Corpse Echo'):
            st['echo'] += ECHO_CHANCE * k
            while st['echo'] >= 1.0 - 1e-9:
                st['echo'] -= 1.0
                raise_husk()
        if pick(2, 'Runic Feast') and k >= RUNIC_AT:
            spent = [(t, kind, i) for kind, times in st['runes'].items() for i, t in enumerate(times) if t > sim.t]
            if spent:
                _, kind, i = min(spent)
                st['runes'][kind][i] = sim.t
        return 1.0 + FEAST_PER * k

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
            sim.hit('Scourge Strike (Shadow)', dealt / 1.3 * SCOURGE_SHADOW * diseases(), 'shadow', 'dot')
            if rune:
                for _ in range(HORDE if pick(2, 'Shambling Horde') else 1):
                    raise_husk()

    def blood_strike(sim):
        deal('Blood Strike', weapon_strike(BLOOD_STRIKE) * (1 + D.effect(BLOOD_STRIKE, 2) / 200.0 * diseases()),
             'physical', 'melee')

    def coil_damage():
        return D.effect(DEATH_COIL, 0) + DEATH_COIL_AP * ap

    def death_coil(sim):
        m = feast() if rune else 1.0
        if rune and st['volley'] and pick(0, 'Plague Volley'):
            m *= VOLLEY_MORE                                            # every coil of the full feast
        deal('Death Coil', coil_damage() * m, 'shadow', 'spell')
        if rune and st['volley']:
            deal('Death Coil (volley)', coil_damage() * m, 'shadow', 'spell', targets=2)
            if pick(0, 'Plague Volley'):
                for _ in range(2 * VOLLEY_HUSKS):
                    raise_husk()
            # Its coils disease only enemies with none of the Hero's (Frost Fever on its target, Blood Plague on the
            # next): the pack shares the Hero's disease timers here, so only when both have run out.
            if not diseases():
                disease('ff', FROST_FEVER)
                disease('bp', BLOOD_PLAGUE)
                if n > 1:
                    spread()
            st['volley'] = False

    def blood_boil(sim):
        m = feast() if rune else 1.0
        deal('Blood Boil', (D.effect(BLOOD_BOIL, 0) + D.coefficient(BLOOD_BOIL, 'ap') * ap) * m, 'shadow', 'spell',
             targets=n)

    def frenzy():
        """8+ Ghouls standing: they frenzy (once every 30 sec); Endless Frenzy 15 sec and 8 more Ghouls."""
        endless = pick(0, 'Endless Frenzy')
        st['frenzy_at'] = sim.t
        st['frenzy'] = sim.t + (ENDLESS_S if endless else FRENZY_S)
        if endless:
            for _ in range(ENDLESS_HUSKS):
                raise_husk()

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
        if sim.t >= st['ff'] - 0.5 and can('Icy Touch'):
            return lambda: act('Icy Touch', icy_touch)
        if sim.t >= st['bp'] - 0.5 and can('Plague Strike'):
            return lambda: act('Plague Strike', plague_strike)
        # Scourge Strike leaves a Frost and an Unholy rune for the diseases due within REFRESH_HOLD sec (they lapsing
        # starved the Ghouls, and a run's Ghouls swung on its rune timing alone).
        due_ff, due_bp = st['ff'] - sim.t < REFRESH_HOLD, st['bp'] - sim.t < REFRESH_HOLD
        spare = all(sum(t <= sim.t + 1e-9 for t in st['runes'][k]) >= 1 + due for k, due in (('F', due_ff),
                                                                                             ('U', due_bp)))
        if can('Scourge Strike') and spare:
            return lambda: act('Scourge Strike', scourge_strike)
        coil = sim.has('rage', RAGE['Death Coil'])
        if coil and (not rune or husks >= feast_at or sim.has('rage', 90)):
            return lambda: act('Death Coil', death_coil)
        if can('Blood Boil') and ((n > 1 and (not rune or husks >= boil_at)) or (rune and husks >= feast_at)):
            def boil(sim):
                blood_boil(sim)
                spread()
            return lambda: act('Blood Boil', boil)
        if can('Blood Strike'):
            return lambda: act('Blood Strike', blood_strike)
        return None

    sim.run(rotation)


def trial(sim):
    """A fresh Sim as the one given, with its balancing plan."""
    fresh = Sim(sim.p, sim.target, sim.duration)
    for name in ('kit_sources', 'rune_scale', 'kit_bonus', 'amplify'):
        if hasattr(sim, name):
            setattr(fresh, name, getattr(sim, name))
    return fresh


def simulate(sim, picks):
    """With the rune, each run tried Death Coil feasting at 1 to 5 Ghouls, and (a pack) Blood Boil at 0 to 5 or only
    as Death Coil does, the best kept: Blood Boil eating every Ghoul as it stands can starve the swings."""
    if picks is None:
        return _play(sim, None, 1)
    best, value = (1, 1), -1.0
    boils = (0, 1, 2, 3, 4, 5, 99) if sim.target.count > 1 else (1,)
    for feast_at in range(1, FEAST + 1):
        for boil_at in boils:
            run = trial(sim)
            _play(run, picks, feast_at, boil_at)
            if sum(run.damage.values()) > value + 1e-6:
                best, value = (feast_at, boil_at), sum(run.damage.values())
    _play(sim, picks, *best)
