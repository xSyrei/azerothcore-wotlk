"""Rune of Arcane Mind (34), ranged spell damage: src/runes.cpp GainInsight (:7347), BlastInsight (:7368),
FireInsight (:7410), MindComplete (:7466), Empower (:7557); constants at runes.cpp:1504-1538; spell scripts
spell_titan_rune_arcane_blast (:13022), _arcane_explosion (:13049), _arcane_missiles (:13084, OnCast at 4 Insight
or more), _arcane_missiles_channel (:13127, an empowered channel completed), _arcane_barrage (:13236).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster. Level 60.

The kit (the same with and without the rune): the rune's abilities (Arcane Blast, Arcane Missiles: runes.cpp:2052),
Arcane Barrage (the rune answers it) and, in a pack, Arcane Explosion (its options name it, :2313-2325). Arcane Blast
is a Burning Crusade spell (64): a Hero learns its first rank (30451) at 44 (wildcard.cpp:840-848 Reachable), Arcane
Barrage (44425) a talent ability from 59; Arcane Missiles 25345 and Arcane Explosion 10202 are their level 60 ranks.
Arcane Blast's own buff (36032: 15% Arcane damage done a stack, 4 at most, 6 sec; spell_proc removes it as Arcane
Missiles or Barrage is cast) raises every Arcane spell while it lasts.

Without the rune: 4 Arcane Blasts, then a reset (Arcane Barrage or Arcane Missiles, the better: picked by trial);
mana is not modelled, so the reset after 4 stacks stands in for the mana that forces it. With the rune: Arcane Blast
grants Insight (1, 15 sec, 4 at most); at 4 Arcane Missiles spends it all: 5 Insight missiles fly with the channel,
each 40% of one of its own (DirectDamage of 25346: 230 and 0.2857 of spell power), and the channel completed makes
the next Arcane Blast instant (Mind Flow 91685, 6 sec). Pack: that loop, or Arcane Explosion spam (5 enemies about
the Hero), with or without Arcane Missiles whenever Insight allows (the best of the four picked by trial).

Approximations and findings:
- Rune power doubles the Insight missiles (91202), Arcane Echo's ticks (91204), Unbound Mind's missiles (91207) and
  Arcane Charge (91688); the core spells take rune_power.cpp's 1.3, the rune's DirectDamage shares do not.
- Bug (runes.cpp:7589-7590 with :7412-7417): the volley's missiles are timed on Arcane Missiles' base duration
  (GetDuration(): 5 sec, at 0.5, 1.5, ... 4.5 sec) and each is lost if the channel is over; the channel is hasted,
  so above 11.1% haste the 5th missile never flies (the 'healer' sheet's 16%: 4.31 sec, 4 missiles). Overclocked
  Intellect and Unbound Mind are not channelled and lose none.
- Unbound Mind (:7593-7616): Arcane Missiles without its channel (a global cooldown), and its own 5 missiles fly as
  rune strikes (91207, in rune power's list): the Hero's own spell's damage doubled, and freed from its 4.3 sec
  channel. Probably not meant (a rune strike standing in for a core spell would usually not be doubled).
- Lingering Equation (:7445-7452): each missile re-sets the echo to 30% of the volley so far over 6 sec, and the echo
  ticks on its own timer in between: about 2.0 the volley's 30% is paid, not 1.0 (one tick of each earlier total
  before the last one's 6). Its ticks can crit (91204 is not in patch_runes.py's CANT_CRIT list).
- Patient Calculation: the Hero waits for 6 Insight (two more Arcane Blasts at 4 stacks; mana not modelled).
- Pack: Fractured Thought and Missile Shards' splits find the others (clumped within 8 yards); Arcane Barrage's
  splash with spent Insight 2 of them.
- Not modelled (no such spell in the kit, or mana only): Storm Conduit (Lightning Bolt), Starfall Equation
  (Starfire), Missile Shards (Frostbolt), Shocking Clarity (Lightning Shield), Mental Reserves and Evocative Mind
  (mana).
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 34, 'Arcane Mind', 'damage', 'healer'
SLOTS = [
    ['Accelerated Thought', 'Expanding Intellect', 'Patient Calculation', 'Storm Conduit', 'Starfall Equation'],
    ['Focused Intention', 'Fractured Thought', 'Lingering Equation', 'Missile Shards', 'Arcane Charge'],
    ['Unbound Mind', 'Mental Reserves', 'Overclocked Intellect', 'Evocative Mind', 'Shocking Clarity'],
]

# runes.cpp:1514-1538
INSIGHT_THRESHOLD, MAX_INSIGHT, PATIENT_INSIGHT, ACCELERATED_EVERY = 4, 4, 6, 3
INSIGHT_MISSILES, UNBOUND_SPACING_S, OVERCLOCK_SPACING_S = 5, 0.5, 0.15
INSIGHT_SHARE, PATIENT_STEP, FOCUSED_INTENTION, OVERCLOCKED = 0.4, 0.15, 1.4, 1.2
FRACTURED_SHARE, FRACTURED_TARGETS, ARCANE_ECHO_SHARE, ARCANE_ECHO_S = 0.35, 2, 0.3, 6.0
EXPANDING_ENEMIES, BARRAGE_INSIGHT, BARRAGE_STEP, BARRAGE_SPLASH = 3, 2, 0.15, 0.3
ARCANE_CHARGE_S, ARCANE_CHARGE_POWER, ARCANE_CHARGE_TARGETS = 6.0, 0.25, 5
INSIGHT_S, MIND_FLOW_S = 15.0, 6.0                          # 91201 / 91685 (Spell.dbc: 15 and 6 sec)
# Arcane Blast's buff (36032, Spell.dbc): 15% Arcane damage done a stack (aura 79), 4 stacks, 6 sec.
BLAST_STEP, BLAST_STACKS, BLAST_S = 0.15, 4, 6.0
RESET_STACKS = 4                                            # the baseline's reset (mana; docstring)

ARCANE_BLAST, ARCANE_MISSILES, ARCANE_BARRAGE = D.rank_at(30451), D.rank_at(5143), D.rank_at(44425)
ARCANE_EXPLOSION = D.rank_at(1449)
MISSILE = D.row(ARCANE_MISSILES)[D.E['Trigger'] + 1]                     # 25346, Arcane Missiles' own missile
MISSILE_BASE_S = D.duration(ARCANE_MISSILES)                             # 5 sec (GetDuration: unhasted)
MISSILE_COUNT = int(round(MISSILE_BASE_S / (D.amplitude(ARCANE_MISSILES, 1) / 1000.0)))


def simulate(sim, picks):
    strategies = ['barrage', 'missiles'] + (['explosion', 'explosion only'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    st = sim.state
    st.update(insight=0, insight_until=0.0, blasts=0, empowered_at=-99.0)
    echo = RuneDot(sim, 'Arcane Echo', 'arcane')
    missile = power(sim, D.effect(MISSILE, 0), D.coefficient(MISSILE))       # DirectDamage (:7211)
    most = PATIENT_INSIGHT if pick(0, 'Patient Calculation') else MAX_INSIGHT
    wait_for = PATIENT_INSIGHT if pick(0, 'Patient Calculation') else INSIGHT_THRESHOLD

    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def insight():
        return st['insight'] if st['insight_until'] > sim.t + 1e-9 else 0

    def gain(count):
        st['insight'] = min(most, insight() + count)
        st['insight_until'] = sim.t + INSIGHT_S

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def arcane_blast(sim):
        core(sim, 'Arcane Blast', power(sim, D.effect(ARCANE_BLAST, 0), D.coefficient(ARCANE_BLAST)) * blast_mult())
        sim.apply('Arcane Blast', BLAST_S, 1, most=BLAST_STACKS)
        if rune_on:
            count = 1
            if pick(0, 'Accelerated Thought'):
                st['blasts'] += 1
                if st['blasts'] >= ACCELERATED_EVERY:
                    st['blasts'] = 0
                    count += 1
            gain(count)

    def arcane_explosion(sim):
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult(), targets=n)
        if not rune_on:
            return
        if pick(1, 'Arcane Charge') and sim.t - st['empowered_at'] <= ARCANE_CHARGE_S:
            st['empowered_at'] = -99.0
            rune(sim, 'Arcane Charge', sim.p.spell_power * ARCANE_CHARGE_POWER, targets=min(ARCANE_CHARGE_TARGETS, n),
                 can_crit=False)
        if pick(0, 'Expanding Intellect'):
            gain(2 if n >= EXPANDING_ENEMIES else 1)

    def arcane_barrage(sim):
        sim.remove('Arcane Blast')                          # spell_proc 36032: gone as it is cast
        spent = min(BARRAGE_INSIGHT, insight()) if rune_on else 0
        if spent:
            st['insight'] -= spent
        dealt = core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE))
                     * (1.0 + BARRAGE_STEP * spent))
        if spent and pack:
            rune(sim, 'Insight Missile (barrage)', dealt * BARRAGE_SPLASH, targets=min(spent, n - 1))

    def complete(sim):
        st['empowered_at'] = sim.t
        sim.apply('Mind Flow', MIND_FLOW_S)

    def fire_insight(sim, volley, i):
        if volley['channelled'] and sim.t > volley['ends'] + 1e-9:
            return                                          # :7414-7417: the channel is over, the missile lost
        base = missile * INSIGHT_SHARE * volley['bonus']
        hit = base * (FOCUSED_INTENTION if pick(1, 'Focused Intention') else 1.0)
        rune(sim, 'Insight Missile', hit)
        if pick(1, 'Fractured Thought') and pack:
            rune(sim, 'Insight Missile (fractured)', base * FRACTURED_SHARE, targets=min(FRACTURED_TARGETS, n - 1))
        if pick(1, 'Lingering Equation'):
            if volley['carry'] is None:
                volley['carry'] = echo.left('A')
            volley['echo'] += hit
            fresh = volley['echo'] * ARCANE_ECHO_SHARE
            total = min(volley['carry'] + fresh, 2.0 * fresh)
            echo.set('A', total / ARCANE_ECHO_S, ARCANE_ECHO_S)

    def missiles(sim):
        sim.remove('Arcane Blast')                          # spell_proc 36032: gone as it is cast
        own = lambda s: core(s, 'Arcane Missiles', missile)
        if not (rune_on and insight() >= INSIGHT_THRESHOLD):
            sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own)
            return
        spent = insight()
        st['insight'] = 0
        bonus = 1.0
        if pick(0, 'Patient Calculation') and spent > INSIGHT_THRESHOLD:
            bonus += PATIENT_STEP * (spent - INSIGHT_THRESHOLD)
        unbound, overclocked = pick(2, 'Unbound Mind'), pick(2, 'Overclocked Intellect')
        if overclocked:
            bonus *= OVERCLOCKED
        length = sim.hasted(MISSILE_BASE_S)
        volley = {'bonus': bonus, 'channelled': not unbound and not overclocked, 'ends': sim.t + length,
                  'echo': 0.0, 'carry': None}
        for i in range(INSIGHT_MISSILES):
            at = (i * UNBOUND_SPACING_S if unbound else i * OVERCLOCK_SPACING_S if overclocked
                  else MISSILE_BASE_S * (2 * i + 1) / (2 * INSIGHT_MISSILES))
            sim.at(at, fire_insight, volley, i)
        if unbound:
            sim.use('Arcane Missiles')                      # no channel: a global cooldown
            for i in range(MISSILE_COUNT):
                sim.at(i * UNBOUND_SPACING_S, lambda s: rune(s, 'Unbound Missile', missile))
            sim.at(max(MISSILE_COUNT, INSIGHT_MISSILES) * UNBOUND_SPACING_S, complete)
            return
        sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own)
        sim.at(length, complete)

    def rotation(sim):
        if rune_on and insight() >= wait_for and strategy != 'explosion only':
            return lambda: missiles(sim)
        if strategy in ('explosion', 'explosion only'):
            return lambda: sim.use('Arcane Explosion', arcane_explosion)
        if not rune_on and sim.stacks('Arcane Blast') >= RESET_STACKS:
            if strategy == 'barrage' and sim.ready('Arcane Barrage'):
                return lambda: sim.use('Arcane Barrage', arcane_barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
            if strategy == 'missiles':
                return lambda: missiles(sim)
        if sim.aura('Mind Flow'):
            sim.remove('Mind Flow')
            return lambda: sim.use('Arcane Blast', arcane_blast)
        return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))

    sim.run(rotation)
