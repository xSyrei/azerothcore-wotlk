"""Rune of the Deathcaller (77), damage (rune-rework/77_Deathcaller.md): the Death Knight's ranged single-target
rune. src/runes.cpp: the Deathcaller's section (RaiseWraith, HurlWraith, WraithMore, WraithStruck, DeathcallerHit,
WaitingWraithsStrike, WraithTick; constants at "The Deathcaller's tuning"; spell_titan_rune_deathcaller).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60); the docs' bands are read on
TITAN_SIM_PROFILE=equal (the same spell power, crit and haste; 1534 attack power, which the Death Knight's own
spells scale on).

The design:
- Each tick of the Hero's diseases raises a Wraith at their side: Frost Fever a Frost Wraith, Blood Plague a Shadow
  Wraith (WRAITHS_MOST, WRAITH_SEC each; the oldest fades for a new one). Icy Touch raises a Frost Wraith.
- Death Coil infects its target with Blood Plague (when it has none: a refresh would hold its ticks back). While the
  Hero has a Wraith, Death Coil costs no runic power (Rage) and hurls the oldest Wraith with it: the Wraith strikes
  the coil's target for WRAITH_POWER of spell power (Frost or Shadow, a rune strike), then ricochets to another enemy
  within 15 yards for RICOCHET of that, leaving its disease there (Frost Fever, Blood Plague) if it has none.
- Howling Blast (a capstone of tanks and melee) raises a Frost Wraith for each enemy it strikes with Frost Fever, 3
  at most: played only with Howling Legion. Death and Decay (B+F+U, the runes a Hero at range leaves idle) is the
  kit's own, played on the pack; no option of the rune plays on it.

The kit (no rune; the same Hero at range): six runes (two each of Blood, Frost and Unholy, each back 10 sec after it
is spent), Runic Power as Rage (hero_resources.cpp: Icy Touch gives 10, Horn of Winter 10, Death and Decay 15).
Icy Touch (45477: 132 + 10% of attack power, a Frost rune) keeps Frost Fever up and is the only rune filler at range;
Death Coil (47541 / 47632: 167 + 15% of attack power, 40 Rage) spends the Rage; Horn of Winter (57330, 20 sec) on
cooldown; Death and Decay (43265: 26 + 4.805% of attack power a second to each enemy, 85% (titan_hero_damage_tuning),
B+F+U, 30 sec) on the pack. Frost Fever 55095 and Blood Plague 55078: a tick every 3 sec for 15 sec (19.2 / 23.6 +
6.325% of attack power). Without the rune Blood Plague needs Plague Strike (melee): not played.

Approximations:
- Expected values; Death Coil and its Wraith land as cast (no travel).
- Pack: 5 enemies within 15 yards of each other; the Hero's target is enemy 0; the ricochet picks an enemy without
  the Wraith's disease first.
- The enemy's health falls evenly: under 35% for the last 35% of the fight (Reaper's Coil).
- Rune power: the Wraiths' strikes, Bitter Frost, the bursts and the Wraith Bomb are rune strikes (x2, crit, always
  land); the Hero's own spells x1.3 (engine).
- Rotting Plague needs Plague Strike or Scourge Strike (melee): not played at range, so Rotting Ricochet adds
  nothing here.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 77, 'The Deathcaller', 'damage', 'healer'
SLOTS = [
    ['Hungering Dead', 'Plague Wraiths', 'Restless Dead', "Death's Chorus", 'Frozen Wraiths'],
    ['Long Ricochet', 'Rebound', "Reaper's Coil", 'Festering Coil', 'Rotting Ricochet'],
    ['Bitter Frost', 'Soul Harvest', 'Wraith Bomb', 'Necrotic Mark', 'Howling Legion'],
]

# ---- the core -------------------------------------------------------------------------------------------------
WRAITHS_MOST, WRAITH_SEC = 5, 30.0
WRAITH_POWER = 0.69            # of spell power, the coil's target (before the rework: the options' scale below)
# The rework (Deathcaller 2): spell power drives the Death Knight kit while the rune is bound (AP_PER_SP attack power a
# point of spell power, where it is more than the Hero's own attack power); each disease tick gives DISEASE_RAGE; a
# Death Coil readies a spent rune as a Death rune DEATH_RUNE_CHANCE of the time; a hurled Wraith strikes for
# WRAITH_COIL_SHARE of the Death Coil hurling it (the options' spell power shares scale with it: WRAITH_POWER of
# spell power was the Wraith's strike).
AP_PER_SP = 3.5
DISEASE_RAGE = 5.0
DEATH_RUNE_CHANCE = 0.30
WRAITH_COIL_SHARE = 0.5
RICOCHET = 0.25                # of that, one other enemy within 15 yards
ICY_WRAITHS = 1
# ---- slot 1: Wraiths ------------------------------------------------------------------------------------------
HUNGERING_TWICE = 1.0          # a critical Death Coil's Wraith strikes twice
PLAGUE_MORE, PLAGUE_SPLASH = 1.15, 0.12   # Shadow Wraiths 15% more, and 12% of it to every other enemy within 8 yd
RESTLESS_EVERY, RESTLESS_POWER = 4.0, 0.15
CHORUS_EVERY, CHORUS_SHARE = 20.0, 0.72   # Death's Chorus: the other Wraiths, 72% of a hurled one, not spent
FROZEN_MORE = 1.40             # Frost Wraiths' strikes
# ---- slot 2: Ricochet -----------------------------------------------------------------------------------------
LONG_RICOCHETS, LONG_SHARE = 1000, 0.40
REBOUND = 0.25                 # after its ricochet it rebounds onto the coil's target: 30% of its strike
REAPER_BELOW, REAPER_MORE = 0.35, 1.6
FESTERING_PER = 0.12           # 12% more for each of the Hero's diseases on its enemy
ROTTING_MORE = 1.50            # Rotting Ricochet: an enemy with the Hero's Rotting Plague (not played at range)
# ---- slot 3: Deathcall ----------------------------------------------------------------------------------------
BITTER_SHARE, BITTER_SEC = 0.30, 6.0
HARVEST_PER, HARVEST_MOST, HARVEST_SEC = 0.02, 0.10, 10.0
BOMB_EVERY, BOMB_POWER = 5, 0.35
MARK_MORE, MARK_SEC = 1.10, 8.0
LEGION_EVERY, LEGION_SHARE = 10.0, 0.51   # Howling Legion: each Wraith, 51% of a hurled one, every enemy hit

ICY_TOUCH, DEATH_COIL, DND = D.rank_at(45477), D.rank_at(47541), D.rank_at(43265)
HORN, HOWLING_BLAST = D.rank_at(57330), D.rank_at(49184)
HOWLING_WRAITHS, HOWLING_REACH, HOWLING_AP = 3, 1000, 0.2
FROST_FEVER, BLOOD_PLAGUE = 55095, 55078
DND_TICK, DND_TUNING = 52212, 0.85
RUNE_CD = 10.0
DEATH_COIL_RAGE = 40.0
GAIN = {'Icy Touch': 10, 'Horn of Winter': 10, 'Death and Decay': 15, 'Howling Blast': 15}
COST = {'Icy Touch': 'F', 'Death and Decay': 'BFU', 'Horn of Winter': '', 'Howling Blast': 'FU'}


def candidates(picks, count):
    out = [{'dnd': False}]
    if count > 1:
        out.append({'dnd': True})
    return out


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp, ap = sim.p.spell_power, sim.p.attack_power
    if rune:
        ap = max(ap, AP_PER_SP * sp)          # the kit's attack power: spell power drives it
        # the options' "spell power": a Wraith's strike is WRAITH_COIL_SHARE of the Death Coil, WRAITH_POWER of this
        sp = (D.effect(DEATH_COIL, 0) + 0.15 * ap) * WRAITH_COIL_SHARE / WRAITH_POWER
    n = sim.target.count
    crit = sim.p.spell_crit
    st = {'opener': True, 'runes': {'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, 'wraiths': [], 'hurled': 0,
          'mark': [-1.0] * n, 'harvest': 0.0, 'harvest_until': -1.0, 'dnd': -1.0, 'chorus': 0.0, 'legion': 0.0}
    sim.resource('rage', 0, 100, 0)
    disease = {(k, e): -1.0 for k in ('ff', 'bp') for e in range(n)}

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

    def more(e, school):
        m = 1.0
        if school in ('frost', 'shadow'):
            if has('Necrotic Mark') and st['mark'][e] > sim.t + 1e-9:
                m *= MARK_MORE
            if has('Soul Harvest') and st['harvest_until'] > sim.t + 1e-9:
                m *= 1.0 + st['harvest']
        return m

    def strike(source, amount, school, e, targets=1):
        if amount > 0 and targets:
            sim.hit(source, amount * more(e, school), school, 'spell', targets=targets, rune=True, landed=1.0)

    # ---- Wraiths ------------------------------------------------------------------------------------------------
    def alive():
        st['wraiths'] = [w for w in st['wraiths'] if w[1] > sim.t + 1e-9]
        return st['wraiths']

    def raise_wraith(kind, count=1.0):
        if not rune or count <= 0:
            return
        if st['opener']:                                # the caster's opener: the first raise, 5 Wraiths
            st['opener'] = False
            count = max(count, WRAITHS_MOST)
        alive()
        st['wraiths'].append([kind, sim.t + WRAITH_SEC, count])
        while sum(w[2] for w in st['wraiths']) > WRAITHS_MOST + 1e-9:
            extra = sum(w[2] for w in st['wraiths']) - WRAITHS_MOST
            take = min(extra, st['wraiths'][0][2])
            st['wraiths'][0][2] -= take
            if st['wraiths'][0][2] <= 1e-9:
                st['wraiths'].pop(0)

    def wraith_count():
        return sum(w[2] for w in alive())

    def take_wraith():
        """The oldest Wraith (whole, made of fractions): its kinds' shares."""
        need, kinds = 1.0, {'frost': 0.0, 'shadow': 0.0}
        while need > 1e-9 and st['wraiths']:
            w = st['wraiths'][0]
            got = min(need, w[2])
            kinds[w[0]] += got
            w[2] -= got
            need -= got
            if w[2] <= 1e-9:
                st['wraiths'].pop(0)
        return kinds

    def infect(key, e):
        spell_id = FROST_FEVER if key == 'ff' else BLOOD_PLAGUE
        until = sim.t + D.duration(spell_id)
        disease[(key, e)] = until
        tick = D.effect(spell_id, 0) + D.coefficient(spell_id, 'ap_dot') * ap
        school = 'frost' if key == 'ff' else 'shadow'
        name = 'Frost Fever' if key == 'ff' else 'Blood Plague'

        def land(s):
            if abs(disease[(key, e)] - until) < 1e-6 and s.t <= until + 1e-6:
                s.hit(name, tick * more(e, school), school, 'dot')
                raise_wraith(school)
                if rune:
                    s.gain('rage', DISEASE_RAGE)
        period = D.amplitude(spell_id, 0) / 1000.0
        for i in range(1, int(D.duration(spell_id) / period + 1e-6) + 1):
            sim.at(period * i, land)

    def sick(key, e):
        return disease[(key, e)] > sim.t + 1e-9

    def diseases_on(e):
        return sick('ff', e) + sick('bp', e)

    def wraith_more(kind, e):
        m = 1.0
        if has('Frozen Wraiths') and kind == 'frost':
            m *= FROZEN_MORE
        if has('Plague Wraiths') and kind == 'shadow':
            m *= PLAGUE_MORE
        if has("Reaper's Coil") and sim.t >= sim.duration * (1.0 - REAPER_BELOW):
            m *= REAPER_MORE
        if has('Festering Coil'):
            m *= 1.0 + FESTERING_PER * diseases_on(e)
        return m

    def after_strike(kind, e, amount):
        if has('Bitter Frost') and kind == 'frost':
            for i in range(1, int(BITTER_SEC) + 1):
                sim.at(float(i), lambda s2, x=amount * BITTER_SHARE / BITTER_SEC: strike('Bitter Frost', x,
                                                                                                'frost', e))
        if has('Plague Wraiths') and kind == 'shadow':
            strike('Plague Wraith (burst)', amount * PLAGUE_SPLASH, 'shadow', e, targets=n - 1)
        if has('Necrotic Mark'):
            st['mark'][e] = sim.t + MARK_SEC
        if has('Soul Harvest'):
            st['harvest'] = min(HARVEST_MOST, (st['harvest'] if st['harvest_until'] > sim.t else 0.0) + HARVEST_PER)
            st['harvest_until'] = sim.t + HARVEST_SEC

    def hurl(kinds):
        for kind, share in kinds.items():
            if share <= 1e-9:
                continue
            name = 'Frost Wraith' if kind == 'frost' else 'Shadow Wraith'
            base = sp * WRAITH_POWER * share
            main = base * wraith_more(kind, 0)
            times = 1.0 + (HUNGERING_TWICE * crit if has('Hungering Dead') else 0.0)
            strike(name, main * times, kind, 0)
            after_strike(kind, 0, main * times)
            key = 'ff' if kind == 'frost' else 'bp'
            others = sorted(range(1, n), key=lambda e: sick(key, e))
            count, part = (LONG_RICOCHETS, LONG_SHARE) if has('Long Ricochet') else (1, RICOCHET)
            for e in others[:count]:
                a = base * part * wraith_more(kind, e)
                strike(name + ' (ricochet)', a, kind, e)
                after_strike(kind, e, a)
                if not sick(key, e):
                    infect(key, e)
            if has('Rebound'):
                strike(name + ' (rebound)', main * REBOUND, kind, 0)
                after_strike(kind, 0, main * REBOUND)
        st['hurled'] += 1
        if has('Wraith Bomb') and st['hurled'] % BOMB_EVERY == 0:
            strike('Wraith Bomb', sp * BOMB_POWER, 'shadow', 0, targets=n)

    # ---- the Hero's spells --------------------------------------------------------------------------------------
    def icy_touch(s):
        s.hit('Icy Touch', (D.effect(ICY_TOUCH, 0) + 0.1 * ap) * more(0, 'frost'), 'frost', 'spell')
        infect('ff', 0)
        raise_wraith('frost', ICY_WRAITHS)

    def death_coil(free):
        def fn(s):
            s.hit('Death Coil', (D.effect(DEATH_COIL, 0) + 0.15 * ap) * more(0, 'shadow'), 'shadow', 'spell')
            if not rune:
                return
            # DEATH_RUNE_CHANCE of the time the spent rune nearest ready is a Death rune, ready (expected: that much
            # of its wait taken off)
            spent = [(k, j) for k in 'BFU' for j in range(2) if st['runes'][k][j] > s.t + 1e-9]
            if spent:
                k, j = min(spent, key=lambda kj: st['runes'][kj[0]][kj[1]])
                wait = st['runes'][k][j] - s.t
                st['runes'][k][j] -= wait * DEATH_RUNE_CHANCE
            if not sick('bp', 0):
                infect('bp', 0)
            if free and wraith_count() >= 1.0 - 1e-6:
                hurl(take_wraith())
                if has("Death's Chorus") and s.t >= st['chorus'] and wraith_count() > 0:
                    st['chorus'] = s.t + CHORUS_EVERY
                    strike("Death's Chorus", sp * WRAITH_POWER * CHORUS_SHARE * wraith_count(), 'shadow', 0)
        return fn

    def waiting(s):
        if has('Restless Dead'):
            count = wraith_count()
            if count > 0:
                strike('Restless Dead', sp * RESTLESS_POWER * count, 'shadow', 0)
        s.at(RESTLESS_EVERY, waiting)

    if rune and has('Restless Dead'):
        sim.at(RESTLESS_EVERY, waiting)

    def horn(s):
        pass

    def howling_blast(s):
        hit = min(n, HOWLING_REACH)
        s.hit('Howling Blast', (D.effect(HOWLING_BLAST, 0) + HOWLING_AP * ap) * more(0, 'frost'), 'frost', 'spell',
              targets=hit)
        if s.t >= st['legion'] and wraith_count() > 0:
            st['legion'] = s.t + LEGION_EVERY
            strike('Howling Legion', sp * WRAITH_POWER * LEGION_SHARE * wraith_count(), 'shadow', 0, targets=hit)
        raise_wraith('frost', min(HOWLING_WRAITHS, sum(sick('ff', e) for e in range(hit))))

    def dnd(s):
        st['dnd'] = s.t + D.duration(DND)
        tick = (D.effect(DND, 0) + D.coefficient(DND_TICK, 'ap') * ap) * DND_TUNING
        for i in range(1, int(D.duration(DND)) + 1):
            s.at(float(i), lambda s2: s2.hit('Death and Decay', tick, 'shadow', 'dot', targets=n))

    def rotation(sim):
        if not sick('ff', 0) and can('Icy Touch') and (rune or disease[('ff', 0)] - sim.t < 1.5):
            return lambda: (pay('Icy Touch'), sim.use('Icy Touch', icy_touch))
        if sim.ready('Horn of Winter'):
            return lambda: (pay('Horn of Winter'), sim.use('Horn of Winter', horn, cooldown=D.cooldown(HORN)))
        if has('Howling Legion') and sim.ready('Howling Blast') and can('Howling Blast') \
                and wraith_count() >= WRAITHS_MOST - 1 - 1e-6:
            return lambda: (pay('Howling Blast'), sim.use('Howling Blast', howling_blast,
                                                          cooldown=D.cooldown(HOWLING_BLAST)))
        if policy['dnd'] and sim.ready('Death and Decay') and can('Death and Decay'):
            return lambda: (pay('Death and Decay'), sim.use('Death and Decay', dnd, cooldown=D.cooldown(DND)))
        if rune and can('Icy Touch'):           # the runes (and Death Coil's Death runes) on Icy Touch
            return lambda: (pay('Icy Touch'), sim.use('Icy Touch', icy_touch))
        if rune and wraith_count() >= 1.0 - 1e-6:
            return lambda: sim.use('Death Coil', death_coil(True))
        if sim.has('rage', DEATH_COIL_RAGE):
            return lambda: (sim.spend('rage', DEATH_COIL_RAGE), sim.use('Death Coil', death_coil(False)))
        if can('Icy Touch'):
            return lambda: (pay('Icy Touch'), sim.use('Icy Touch', icy_touch))
        return None

    sim.run(rotation)
    return sim
