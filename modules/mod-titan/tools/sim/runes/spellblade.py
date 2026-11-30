"""Rune of the Spellblade (81), NEW RUNE PROTOTYPE (rune-rework/81_Spellblade.md): a melee Mage's single-target rune,
the classless battlemage: a two-hander's swings and the Mage's instant spells.

Profile 'equal' (Dixecups at the healer's budget: 1,534 attack power, 2,681 spell power, 23.27% crit, 16% haste;
a 3.30 sec two-hander).

The design (src/runes.cpp's Spellblade section has the same constants):
- The weapon wears the school of the Hero's last Mage spell: Fire Blast Fire, Frost Nova Frost, Arcane Explosion
  Arcane (Arcane before any). Every swing that lands deals a Spellstrike of that school, STRIKE_POWER of the Hero's
  power (spell power, or half their attack power if that is higher), and adds a Charge (up to MOST).
- Fire Blast, Frost Nova and Arcane Explosion discharge the Charges into the Hero's target: a Discharge of
  DISCHARGE_POWER of that power a Charge, of the weapon's school; then the weapon takes the spell's school.
- Cone of Cold, Blast Wave, Dragon's Breath and Ice Lance (the interactions) discharge too, by their school.
Both are rune strikes (rune power x2), spell crits (x1.5).

The kit (no rune): auto attacks, Fire Blast on cooldown, Frost Nova on cooldown, Arcane Explosion the filler (the
Mage's strongest instant in melee). With the rune the Hero may instead keep Arcane Explosion for packs (Fire Blast
and swings alone), or hold the Charges to 5 (Overload): the best policy is played.

Data: Fire Blast 10199 (485 + 42.86%, 8 sec), Arcane Explosion 10202 (259.5 + 21.4%, every enemy within 10 yards),
Frost Nova 10230 (77.5 + 4.3%, 25 sec, roots 8 sec), Blink 1953 (15 sec), Arcane Power 12042 (talent: 20% more spell
damage, 15 sec of 120).

Approximations:
- Expected values; swings land 95% (5% miss; from behind), glancing blows as the engine.
- Pack: 5 enemies within 8 yards (Arcane Explosion's 10 reaches all).
- Mana is not modelled (Arcane Explosion spam would run a real Hero dry).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 81, 'Spellblade', 'damage', 'equal'
SLOTS = [
    ['Critical Charge', 'Battle Tempo', 'Blink Strike', 'Searing Edge', 'Frost Tempo'],
    ['Overload', 'Spellfury', 'Kindled Discharge', 'Echoing Discharge', 'Arcane Rupture'],
    ['Spellsurge', 'Blade Momentum', 'Elemental Rhythm', 'Residual Charge', 'Arcane Attunement'],
]

# ---- the core -------------------------------------------------------------------------------------------------
MOST, STRIKE_POWER, DISCHARGE_POWER = 5, 0.45, 0.76
# ---- slot 1: Edge ---------------------------------------------------------------------------------------------
CRIT_CHARGES = 2                                   # a critical swing adds 2
TEMPO_FASTER, TEMPO_SEC = 0.15, 5.0                # each discharge: swings 15% faster for 5 sec
BLINK_CHARGES = 2                                  # Blink adds 2
SEARING_MORE = 1.3                                 # Fire Spellstrikes and Discharges 30% more
FROST_TEMPO_FASTER, FROST_TEMPO_SEC = 0.3, 8.0     # after Frost Nova: swings 30% faster for 8 sec
# ---- slot 2: Discharge ----------------------------------------------------------------------------------------
OVERLOAD_AT, OVERLOAD_MORE = 5, 1.8
FURY_SHARE, FURY_TARGETS = 0.2, 4                  # up to 4 others within 8 yards
KINDLED_MORE = 1.6                                 # Fire Blast's discharge 60% more
ECHO_SHARE, ECHO_SEC = 0.25, 2.0
RUPTURE_MORE = 1.25                                # an Arcane Discharge 25% more
# ---- slot 3: Attunement ---------------------------------------------------------------------------------------
SURGE_PER, SURGE_MOST, SURGE_SEC = 0.05, 0.20, 8.0       # spell damage (the Hero's spells) a Charge discharged
MOMENTUM_PER, MOMENTUM_MOST, MOMENTUM_SEC = 0.06, 0.30, 8.0   # Spellstrikes a Charge discharged
RHYTHM_MORE = 1.3                                  # a discharge of another school than the last discharge's
RESIDUAL_AT, RESIDUAL_SWINGS, RESIDUAL_MORE = 3, 2, 2.0   # a discharge of 3+: the next 2 Spellstrikes double
ATTUNE_CHARGES = 2                                 # during Arcane Power: swings add 2

FIRE_BLAST, ARCANE_EXPLOSION, FROST_NOVA = D.rank_at(2136), D.rank_at(1449), D.rank_at(122)
BLINK, ARCANE_POWER = 1953, 12042


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    out = []
    for ae in (('spam', 'none') if picks is not None and count == 1 else ('spam',)):
        for hold in ((False, True) if picks is not None else (False,)):
            out.append({'ae': ae, 'hold': hold})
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
    p = sim.p
    sp = p.spell_power
    power = max(sp, p.attack_power / 2.0)
    n = sim.target.count
    st = {'school': 'arcane', 'charges': 0.0, 'last': None, 'tempo': -1.0, 'frost_tempo': -1.0, 'surge': 0.0,
          'surge_until': -1.0, 'momentum': 0.0, 'momentum_until': -1.0, 'residual': 0, 'ap_until': -1.0}

    def spell_more():
        return 1.0 + (st['surge'] if st['surge_until'] > sim.t + 1e-9 else 0.0) \
            + (0.2 if st['ap_until'] > sim.t + 1e-9 else 0.0)

    def strike(source, amount, targets=1):
        if has('Searing Edge') and st['school'] == 'fire':
            amount *= SEARING_MORE
        if amount > 0:
            sim.hit(source, amount, st['school'], 'spell', targets=min(targets, n), rune=True, landed=1.0)

    # ---- the swings ------------------------------------------------------------------------------------------------
    land = sim.melee_land(False)

    def swing_speed():
        faster = 1.0
        if st['tempo'] > sim.t + 1e-9:
            faster += TEMPO_FASTER
        if st['frost_tempo'] > sim.t + 1e-9:
            faster += FROST_TEMPO_FASTER
        return sim.hasted(p.weapon[2]) / faster

    def swing(s):
        s.hit('Auto attack', s.weapon(), 'physical', 'auto')
        if rune:
            amount = power * STRIKE_POWER
            if st['momentum_until'] > s.t + 1e-9:
                amount *= 1.0 + st['momentum']
            if st['residual'] > 0:
                amount *= RESIDUAL_MORE
                st['residual'] -= 1
            strike('Spellstrike', amount * land)
            k = 1.0
            if has('Critical Charge'):
                k += p.melee_crit * (CRIT_CHARGES - 1)
            if has('Arcane Attunement') and st['ap_until'] > s.t + 1e-9:
                k = max(k, float(ATTUNE_CHARGES))
            st['charges'] = min(float(MOST), st['charges'] + k * land)
        s.at(swing_speed(), swing)

    sim.at(0.0, swing)

    # ---- the discharge -------------------------------------------------------------------------------------------
    def discharge(new_school, more=1.0):
        c = st['charges']
        if rune and c > 0:
            amount = power * DISCHARGE_POWER * c * more
            if has('Overload') and c >= OVERLOAD_AT - 1e-6:
                amount *= OVERLOAD_MORE
            if has('Elemental Rhythm') and st['last'] is not None and st['last'] != st['school']:
                amount *= RHYTHM_MORE
            if has('Arcane Rupture') and st['school'] == 'arcane':
                amount *= RUPTURE_MORE
            strike('Discharge', amount)
            if has('Spellfury'):
                strike('Spellfury', amount * FURY_SHARE, min(FURY_TARGETS, n - 1))
            if has('Echoing Discharge'):
                school = st['school']

                def echo(s, a=amount * ECHO_SHARE, school=school):
                    s.hit('Echoing Discharge', a, school, 'spell', rune=True, landed=1.0)
                sim.at(ECHO_SEC, echo)
            if has('Battle Tempo'):
                st['tempo'] = sim.t + TEMPO_SEC
            if has('Spellsurge'):
                st['surge'] = min(SURGE_MOST, (st['surge'] if st['surge_until'] > sim.t else 0.0) + SURGE_PER * c)
                st['surge_until'] = sim.t + SURGE_SEC
            if has('Blade Momentum'):
                st['momentum'] = min(MOMENTUM_MOST, (st['momentum'] if st['momentum_until'] > sim.t else 0.0)
                                     + MOMENTUM_PER * c)
                st['momentum_until'] = sim.t + MOMENTUM_SEC
            if has('Residual Charge') and c >= RESIDUAL_AT - 1e-6:
                st['residual'] = RESIDUAL_SWINGS
            st['last'] = st['school']
            st['charges'] = 0.0
        st['school'] = new_school

    # ---- the Hero's spells -------------------------------------------------------------------------------------------
    def fire_blast(s):
        s.hit('Fire Blast', (D.effect(FIRE_BLAST, 0) + coef(FIRE_BLAST) * sp) * spell_more(), 'fire', 'spell')
        discharge('fire', KINDLED_MORE if has('Kindled Discharge') else 1.0)

    def arcane_explosion(s):
        s.hit('Arcane Explosion', (D.effect(ARCANE_EXPLOSION, 0) + coef(ARCANE_EXPLOSION) * sp) * spell_more(),
              'arcane', 'spell', targets=n)
        discharge('arcane')

    def frost_nova(s):
        s.hit('Frost Nova', (D.effect(FROST_NOVA, 0) + coef(FROST_NOVA) * sp) * spell_more(), 'frost', 'spell',
              targets=n)
        if has('Frost Tempo'):
            st['frost_tempo'] = s.t + FROST_TEMPO_SEC
        discharge('frost')

    def blink(s):
        st['charges'] = min(float(MOST), st['charges'] + BLINK_CHARGES)

    def arcane_power(s):
        st['ap_until'] = s.t + D.duration(ARCANE_POWER)

    hold = policy['hold']

    def full():
        return st['charges'] >= MOST - 0.05

    def rotation(sim):
        if has('Arcane Attunement') and sim.ready('Arcane Power'):
            return lambda: sim.use('Arcane Power', arcane_power, cooldown=D.cooldown(ARCANE_POWER), gcd=0)
        if has('Blink Strike') and sim.ready('Blink') and st['charges'] <= MOST - BLINK_CHARGES:
            return lambda: sim.use('Blink', blink, cooldown=D.cooldown(BLINK))
        if sim.ready('Fire Blast') and (not hold or full()):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if sim.ready('Frost Nova') and (not hold or full()):
            return lambda: sim.use('Frost Nova', frost_nova, cooldown=D.cooldown(FROST_NOVA))
        if policy['ae'] == 'spam' and (not hold or full() or not rune):
            return lambda: sim.use('Arcane Explosion', arcane_explosion)
        return None

    sim.run(rotation)
    return sim
