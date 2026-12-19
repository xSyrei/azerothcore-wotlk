"""Rune of the Plaguefield (72), a new rune prototype (.agents/plans/rune-rework/72_Plaguefield.md): the Death
Knight's AoE rune. src/runes.cpp: the Plaguefield's section (FieldLay, FieldTick, FieldErupt, FieldHit, FieldCast;
its constants by the FieldModifier enum).

Profile 'striker' (5,362 attack power, 23.27% crit, 16% haste), its two-hander (3.3 sec).

The design:
- Death and Decay rots the ground under it into a Plaguefield for FIELD_SEC (its own 10 sec of Death and Decay, then
  the rot stays; 10 yards; one at a time: a new Death and Decay moves it).
- Enemies in the Plaguefield catch the Hero's Frost Fever and Blood Plague (every second, if they lack them).
- The rot: every second each enemy in the field takes ROT_AP of attack power as Shadow for each of the Hero's
  diseases on it (a rune strike: spell crit, always lands, rune power).
- Blood Boil erupts from the field: every enemy in it takes ERUPT_AP + ERUPT_PER_DISEASE a disease of attack power as
  Shadow, wherever the Hero stands.
- Heart Strike on an enemy in the field erupts the rot under the enemies it strikes (its target and the one beside
  it): the eruption on those two only. Blood Boil is the pack's spender, Heart Strike the single enemy's.

The kit (no rune): six runes (two each of Blood, Frost and Unholy, each back 10 sec after it is spent), Runic Power as
Rage (hero_resources.cpp; SpellRuneCost.dbc's gains as Rage: 15 a two-rune strike, 10 a one-rune one), Rage from auto
attacks. Icy Touch and Plague Strike keep the diseases up; Heart Strike on the Blood runes (Blood Boil and Pestilence
on packs), Scourge Strike on the Frost and Unholy pairs, Death Coil with 40 Rage, Horn of Winter on cooldown; Death
and Decay on cooldown is tried with and without (the better is played). With the rune the field gives the diseases,
so Icy Touch and Plague Strike are only cast outside it (before the first Death and Decay).

Data (data.py, the patched Spell.dbc at 60): Heart Strike 55258 (50% of (normalized weapon + 284), 10% more a
disease, the nearest other enemy half: SpellEffects.cpp:3765), Blood Boil 48721 (98 + 6% of attack power to every
enemy within 10 yards; on a diseased one 193 + 9.5%: Unit.cpp:8627), Death and Decay 43265 (26 + 4.8% a second for
10 sec, 15% less for a Hero: hero_resources.cpp:611), Scourge Strike 55090 (70% of (normalized + 340), 12% of it as
Shadow a disease), Icy Touch 45477, Plague Strike 49917, Frost Fever 55095 / Blood Plague 55078 (19.2 / 23.6 +
6.325% every 3 sec, 15 sec), Death Coil 47541 (167 + 15%), Pestilence 50842.

Approximations: expected values; runes and Rage deterministic. The pack: 5 enemies close together, all in the field,
Blood Boil's 10 yards and Death and Decay's ground. The field is laid under the enemies (where the Hero fights).
The model has no Rot stacks (the rot and eruptions at their grown rate), so Lingering Rot's head start gives nothing
here. Chain Eruption: an eruption on fewer than the whole pack (Heart Strike's) finds the rest within 5 yards of a
ripe enemy (at 50%). Plague Burst: the enemies an eruption spent ripen again RIPE_SEC later (Virulent Ground
RIPE_VIRULENT_SEC; the first time after the field is laid) and burst at 50% unless erupted again before.
Shifting Grave: a Death and Decay with the field still up erupts it first.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 72, 'Plaguefield', 'damage', 'striker'
SLOTS = [
    ['Virulent Ground', 'Desecration', 'Festering Ground', 'Unending Decay', 'Mass Grave'],
    ['Boiling Ground', 'Chain Eruption', 'Heartrot', 'Seething Eruption', 'Bursting Rot'],
    ['Lingering Rot', 'Rotting Blades', 'Plague Burst', 'Grave Hunger', 'Shifting Grave'],
]

# ---- the core -------------------------------------------------------------------------------------------------
FIELD_SEC = 30.0
ROT_AP = 0.036                                   # a disease, a second
ERUPT_AP, ERUPT_PER_DISEASE = 0.12, 0.08
# ---- slot 1: Ground -------------------------------------------------------------------------------------------
VIRULENT_DISEASES = 3                            # the rot counts a third disease
DESECRATION_MORE = 1.08
FESTERING_PER, FESTERING_EVERY, FESTERING_MOST = 0.10, 5.0, 0.40   # the rot grows as the field stands
MASS_GRAVE_PER, MASS_GRAVE_MOST = 0.08, 0.32     # the rot 5% more an enemy in the field past the first
# ---- slot 2: Eruption -----------------------------------------------------------------------------------------
BOILING_MORE = 1.40
CHAIN_SHARE = 0.50                               # CHAIN_ERUPTION_SHARE
HEARTROT_MORE = 1.60                             # Heart Strike's eruption
SEETHING_SHARE, SEETHING_SEC = 0.40, 6.0
BURSTING_SECONDS = 1.5                             # an eruption rots at once: 3 seconds of rot
# ---- slot 3: Harvest ------------------------------------------------------------------------------------------
ROTTING_MORE = 1.30                              # Rotting Blades: Heart Strike's eruption, every enemy in the field
PLAGUE_BURST = 0.50                              # PLAGUE_BURST_SHARE
RIPE_SEC, RIPE_VIRULENT_SEC = 5.0, 4.0           # 10 Rot at 2 a second (Virulent Ground 3)
GRAVE_HUNGER_MORE = 0.30                         # an enemy below 35% health: the rot 30% more
GRAVE_HUNGER_BELOW = 0.35

HEART, BOIL, DND, SCOURGE = D.rank_at(55050), D.rank_at(48721), D.rank_at(43265), D.rank_at(55090)
ICY_TOUCH, PLAGUE_STRIKE, DEATH_COIL, PESTILENCE = (D.rank_at(45477), D.rank_at(45462), D.rank_at(47541),
                                                    D.rank_at(50842))
HORN_OF_WINTER = D.rank_at(57330)
FROST_FEVER, BLOOD_PLAGUE, DND_TICK = 55095, 55078, 52212
RUNE_CD = 10.0
DND_HOLD = 4.0                                   # sec before Death and Decay is ready: its runes kept
GAIN = {'Death and Decay': 15, 'Scourge Strike': 15, 'Icy Touch': 10, 'Plague Strike': 10, 'Heart Strike': 10,
        'Blood Boil': 10, 'Pestilence': 10, 'Horn of Winter': 10}
COST = {'Death and Decay': 'BFU', 'Scourge Strike': 'FU', 'Icy Touch': 'F', 'Plague Strike': 'U', 'Heart Strike': 'B',
        'Blood Boil': 'B', 'Pestilence': 'B', 'Horn of Winter': ''}
DEATH_COIL_RAGE = D.row(DEATH_COIL)[42] / 10.0
DEATH_COIL_AP = 0.15
DND_HERO = 0.85
HEART_PER_DISEASE = D.effect(HEART, 2) / 100.0
SCOURGE_SHADOW = D.effect(SCOURGE, 2) / 100.0


def candidates(picks, count):
    """The rotations tried (the best kept): the kit with and without Death and Decay; the rune's Blood runes on
    Heart Strike or Blood Boil."""
    if picks is None:
        return [{'dnd': True, 'boil': 'Heart Strike'}, {'dnd': False, 'boil': 'Heart Strike'}]
    return [{'dnd': True, 'boil': b} for b in ('Heart Strike', 'Blood Boil')]


def simulate(sim, picks):
    options = candidates(picks, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(runes={'B': [0.0, 0.0], 'F': [0.0, 0.0], 'U': [0.0, 0.0]}, ff=-1.0, bp=-1.0, field=-1.0, laid=-1.0,
              pack_diseased=-1.0, decay=-1.0, ripen=0)
    sim.resource('rage', 0, 100, 0)
    use_dnd = policy['dnd']

    # ---- runes ---------------------------------------------------------------------------------------------
    def rune_ready(kind):
        return any(t <= sim.t + 1e-9 for t in st['runes'][kind])

    def can(name):
        if name != 'Death and Decay' and use_dnd and sim.cooldown_left('Death and Decay') < DND_HOLD:
            # Death and Decay's runes kept as it comes ready: a kind is spent only with both of it ready.
            return all(sum(t <= sim.t + 1e-9 for t in st['runes'][k]) >= 1 + COST[name].count(k)
                       for k in COST[name])
        return all(rune_ready(k) for k in COST[name])

    def pay(name):
        for k in COST[name]:
            times = st['runes'][k]
            i = min(range(2), key=lambda j: times[j])
            times[i] = sim.t + RUNE_CD
        sim.gain('rage', GAIN.get(name, 0))

    def cast(name, fn, cooldown=0.0):
        pay(name)
        return sim.use(name, fn, cooldown=cooldown)

    # ---- the field --------------------------------------------------------------------------------------------
    def in_field():
        return rune and sim.t < st['field']

    def more():
        return DESECRATION_MORE if has('Desecration') and in_field() else 1.0

    def deal(source, amount, school, kind, targets=1, rune_hit=False, landed=None):
        return sim.hit(source, amount * more(), school, kind, targets=targets, rune=rune_hit, landed=landed)

    def diseases():
        """The Hero's diseases on the enemy (the main one; the pack carries them once spread or in the field)."""
        if in_field():
            return 2
        return (sim.t < st['ff']) + (sim.t < st['bp'])

    def pack_diseases():
        return 2 if in_field() or sim.t < st['pack_diseased'] else 0

    def counted(d, rotting=False):
        return VIRULENT_DISEASES if rotting and has('Virulent Ground') and d == 2 else d

    def rot_amount(d):
        amount = ap * ROT_AP * counted(d, True)
        if has('Mass Grave'):
            amount *= 1.0 + min(MASS_GRAVE_MOST, MASS_GRAVE_PER * (n - 1))
        if has('Festering Ground'):
            amount *= 1.0 + min(FESTERING_MOST, FESTERING_PER * int((sim.t - st['laid']) / FESTERING_EVERY + 1e-9))
        if has('Grave Hunger') and sim.t >= sim.duration * (1 - GRAVE_HUNGER_BELOW):
            amount *= 1.0 + GRAVE_HUNGER_MORE
        return amount

    def rot(sim, seconds=1):
        if not in_field():
            return
        deal('Rot', rot_amount(2) * seconds, 'shadow', 'spell', targets=n, rune_hit=True, landed=1.0)

    sim.every(1.0, rot)

    def ripen(sim, targets, seconds):
        """Plague Burst: `targets` enemies' Rot turns ripe `seconds` on (none erupted again by then): 50%."""
        if not has('Plague Burst'):
            return
        st['ripen'] += 1
        gen = st['ripen']
        sim.at(seconds, lambda s: st['ripen'] == gen and erupt(s, PLAGUE_BURST, targets, spend=False))

    def erupt(sim, share=1.0, targets=None, spend=True, chained=False):
        """The rot erupts under `targets` enemies in the field (every one: Blood Boil)."""
        if not in_field():
            return
        targets = n if targets is None else min(n, targets)
        if spend:
            ripen(sim, targets, RIPE_VIRULENT_SEC if has('Virulent Ground') else RIPE_SEC)
        if has('Chain Eruption') and not chained and targets < n:
            erupt(sim, CHAIN_SHARE, n - targets, spend=False, chained=True)
        amount = ap * (ERUPT_AP + ERUPT_PER_DISEASE * counted(2)) * share
        if has('Boiling Ground'):
            amount *= BOILING_MORE
        deal('Eruption', amount, 'shadow', 'spell', targets=targets, rune_hit=True, landed=1.0)
        if has('Seething Eruption'):
            per = amount * SEETHING_SHARE / SEETHING_SEC
            for i in range(1, int(SEETHING_SEC) + 1):
                sim.at(float(i), lambda s, a=per: s.hit('Seething Eruption', a * more(), 'shadow', 'dot',
                                                        targets=targets, rune=True))
        if has('Bursting Rot'):
            deal('Rot', rot_amount(2) * BURSTING_SECONDS, 'shadow', 'spell', targets=targets, rune_hit=True,
                 landed=1.0)

    # ---- the kit -----------------------------------------------------------------------------------------------
    def normalized_strike(spell_id):
        return (sim.normalized() + D.effect(spell_id, 0)) * D.effect(spell_id, 1) / 100.0

    def disease_ticks(spell_id, key, until):
        period = D.amplitude(spell_id, 0) / 1000.0
        tick = D.effect(spell_id, 0) + D.coefficient(spell_id, 'ap_dot') * ap
        school = 'frost' if spell_id == FROST_FEVER else 'shadow'
        name = 'Frost Fever' if spell_id == FROST_FEVER else 'Blood Plague'

        def land(sim):
            if abs(st[key] - until) < 1e-6 and sim.t <= until + 1e-6:
                deal(name, tick, school, 'dot', targets=n if pack_diseases() else 1)
        for i in range(1, int(D.duration(spell_id) / period + 1e-6) + 1):
            sim.at(period * i, land)

    def give_diseases(sim):
        """Frost Fever and Blood Plague on the enemy (renewed: a new run of ticks)."""
        for spell_id, key in ((FROST_FEVER, 'ff'), (BLOOD_PLAGUE, 'bp')):
            st[key] = sim.t + D.duration(spell_id)
            disease_ticks(spell_id, key, st[key])

    def field_diseases(sim):
        """The field: enemies in it catch the diseases they lack (the model renews both as they run out)."""
        if in_field() and (sim.t >= st['ff'] - 1e-6 or sim.t >= st['bp'] - 1e-6):
            give_diseases(sim)

    sim.every(1.0, field_diseases)

    def icy_touch(sim):
        deal('Icy Touch', D.effect(ICY_TOUCH, 0) + D.coefficient(ICY_TOUCH, 'ap') * ap, 'frost', 'spell')
        st['ff'] = sim.t + D.duration(FROST_FEVER)
        disease_ticks(FROST_FEVER, 'ff', st['ff'])

    def plague_strike(sim):
        deal('Plague Strike', normalized_strike(PLAGUE_STRIKE), 'physical', 'melee')
        st['bp'] = sim.t + D.duration(BLOOD_PLAGUE)
        disease_ticks(BLOOD_PLAGUE, 'bp', st['bp'])

    def heart_strike(sim):
        hit = normalized_strike(HEART)
        deal('Heart Strike', hit * (1.0 + HEART_PER_DISEASE * diseases()), 'physical', 'melee')
        others = min(n - 1, 1)
        if others:
            deal('Heart Strike', hit * 0.5 * (1.0 + HEART_PER_DISEASE * pack_diseases()), 'physical', 'melee',
                 targets=others)
        share = (HEARTROT_MORE if has('Heartrot') else 1.0) * (ROTTING_MORE if has('Rotting Blades') else 1.0)
        erupt(sim, share, targets=n if has('Rotting Blades') else 1 + others)

    def blood_boil(sim):
        d = pack_diseases() if n > 1 else diseases()
        base = (D.effect(BOIL, 0) + 95.0 + D.coefficient(BOIL, 'ap') * 1.5835 * ap) if d \
            else D.effect(BOIL, 0) + D.coefficient(BOIL, 'ap') * ap
        deal('Blood Boil', base, 'shadow', 'spell', targets=n)
        erupt(sim)

    def pestilence(sim):
        if diseases() == 2:
            st['pack_diseased'] = min(st['ff'], st['bp'])

    def scourge(sim):
        hit = normalized_strike(SCOURGE)
        deal('Scourge Strike', hit, 'physical', 'melee')
        deal('Scourge Strike (shadow)', hit * sim.armor_factor() * SCOURGE_SHADOW * diseases(), 'shadow', 'spell',
             landed=1.0, rune_hit=False)

    def death_coil(sim):
        deal('Death Coil', D.effect(DEATH_COIL, 0) + DEATH_COIL_AP * ap, 'shadow', 'spell')

    def death_and_decay(sim):
        if has('Shifting Grave'):
            erupt(sim)
        if rune:
            st['field'] = sim.t + FIELD_SEC
            st['laid'] = sim.t
            ripen(sim, n, RIPE_VIRULENT_SEC if has('Virulent Ground') else RIPE_SEC)
        decay = FIELD_SEC if has('Unending Decay') else D.duration(DND)
        st['decay'] = sim.t + decay
        tick = (D.effect(DND, 0) + D.coefficient(DND_TICK, 'ap') * ap) * DND_HERO
        until = st['decay']
        for i in range(1, int(decay) + 1):
            sim.at(float(i), lambda s: abs(st['decay'] - until) < 1e-6 and deal(
                'Death and Decay', tick, 'shadow', 'dot', targets=n))
        field_diseases(sim)

    def horn(sim):
        pass

    # ---- autos and their Rage --------------------------------------------------------------------------------
    level = p.level
    conversion = 0.0091107836 * level * level + 3.225598133 * level + 4.2652911

    def swing(sim):
        dealt = deal('Auto attack', sim.weapon(), 'physical', 'auto')
        landed = sim.melee_land(False)
        hit_factor = p.weapon[2] * 3.5 * (1 + p.melee_crit)
        if landed:
            per = dealt / landed
            sim.gain('rage', min((per / conversion * 7.5 + hit_factor) / 2.0, per / conversion * 15.0) * landed)
        sim.at(p.weapon[2] / (1.0 + p.haste), swing)

    sim.at(0.0, swing)

    def rotation(sim):
        if sim.ready('Horn of Winter'):
            return lambda: cast('Horn of Winter', horn, cooldown=D.cooldown(HORN_OF_WINTER))
        if use_dnd and sim.ready('Death and Decay') and can('Death and Decay'):
            return lambda: cast('Death and Decay', death_and_decay, cooldown=D.cooldown(DND))
        if not in_field():
            if sim.t >= st['ff'] and can('Icy Touch'):
                return lambda: cast('Icy Touch', icy_touch)
            if sim.t >= st['bp'] and can('Plague Strike'):
                return lambda: cast('Plague Strike', plague_strike)
            if n > 1 and diseases() == 2 and sim.t >= st['pack_diseased'] and can('Pestilence'):
                return lambda: cast('Pestilence', pestilence)
        if can('Heart Strike'):
            if rune and in_field():
                spender = policy['boil']
                return lambda: cast(spender, {'Heart Strike': heart_strike, 'Blood Boil': blood_boil,
                                              'Pestilence': pestilence}[spender])
            if n > 2:
                return lambda: cast('Blood Boil', blood_boil)
            return lambda: cast('Heart Strike', heart_strike)
        if can('Scourge Strike'):
            return lambda: cast('Scourge Strike', scourge)
        if sim.has('rage', DEATH_COIL_RAGE):
            def coil():
                sim.spend('rage', DEATH_COIL_RAGE)
                sim.use('Death Coil', death_coil)
            return coil
        return None

    return sim.run(rotation)
