"""Rune of Arcane Mind (34), ranged spell damage, single target (its rework: .agents/plans/rune-rework/
34_ArcaneMind.md): src/runes.cpp GainInsight (:7488), BlastInsight (:7510), FireInsight (:7547), MindComplete
(:7605), MindExplosion (:7695), MindFireBlast (:7710), Empower (:7746); constants at runes.cpp:1525-1566; spell
scripts spell_titan_rune_arcane_blast, _arcane_explosion, _arcane_missiles, _arcane_missiles_channel and
_arcane_missile (an empowered channel's own missiles as the rune's 91208).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Arcane Blast (30451, a Hero's first rank from 44), Arcane Missiles (25345),
Arcane Barrage (44425) and, in a pack, Arcane Explosion (10202). Arcane Blast's buff (36032: 15% Arcane damage a
stack, 4, 6 sec) goes as Missiles or Barrage is cast. Without the rune: 4 Arcane Blasts, then Barrage or Missiles
(the better, by trial); in a pack Arcane Explosion spam. Mana is not modelled.

The rune (its rework's numbers):
- Arcane Blast grants 1 Insight (15 sec, up to 4). At 3 or more, Arcane Missiles spends it all: free, and its
  Insight volley flies with the channel: 2 Insight missiles for each Insight spent (3: 6, 4: 8), each 75% of an
  Arcane Missile (was: at 4, 5 missiles at 40%). Arcane Missiles' own missiles of an empowered channel are the
  rune's too (rune power's 2.0, not the 1.3).
- Finishing an empowered channel: the next Arcane Blast instant (6 sec) (kept).
- Arcane Explosion that hits 3 or more enemies grants 1 Insight, once a cast (new: Expanding Intellect's half).
- Arcane Barrage spends up to 2 Insight (kept); Lightning Bolt grants Insight 8 sec apart (kept).
Options: SLOTS below; each modelled, other classes' spells woven into the rotation where an option needs them.

Approximations:
- Insight missiles at 0.1, 0.3 .. 0.9 of the hasted channel (as today); Overclocked's all at the start, Unbound's
  on their own 0.3 sec apart (no channel: a global cooldown).
- Fractional procs (Expanding Intellect's crits) by an accumulator: every 1/crit Arcane Blasts one more Insight.
- Pack: 5 enemies clumped within 8 yards; Fractured Thought / Missile Shards / Barrage find the others.
- Lightning Shield is assumed up (Shocking Clarity); Lightning Bolt, Starfire, Frostbolt, Fire Blast are cast when
  their option asks for them (the Hero has learned them), at their level 60 ranks.
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 34, 'Arcane Mind', 'damage', 'healer'
SLOTS = [
    ['Accelerated Thought', 'Expanding Intellect', 'Patient Calculation', 'Storm Conduit', 'Starfall Equation'],
    ['Focused Intention', 'Fractured Thought', 'Lingering Equation', 'Missile Shards', 'Arcane Charge'],
    ['Unbound Mind', 'Mental Reserves', 'Overclocked Intellect', 'Kindled Thought', 'Shocking Clarity'],
]

# ---- the core (rework) ---------------------------------------------------------------------------------------
INSIGHT_THRESHOLD, MAX_INSIGHT, INSIGHT_S, MIND_FLOW_S = 3, 4, 15.0, 6.0
MISSILES_PER_INSIGHT, INSIGHT_SHARE = 2, 0.75
OWN_MISSILES_RUNE = True                     # the empowered channel's own missiles are the rune's (2.0)
AE_INSIGHT_ENEMIES = 3                       # Arcane Explosion on 3+: 1 Insight
BARRAGE_INSIGHT, BARRAGE_STEP, BARRAGE_SPLASH = 2, 0.15, 0.3
BOLT_INSIGHT_EVERY_S = 8.0
# ---- the options ---------------------------------------------------------------------------------------------
ACCELERATED_EVERY = 3
EXPANDING_CRIT = 2                           # a critical Arcane Blast 2 more Insight; a critical Explosion 1
PATIENT_INSIGHT, PATIENT_STEP = 6, 0.3       # max 6; 8 missiles at most, each 30% more an Insight above 4
STORM_CONDUIT = 1.5                          # Lightning Bolt on an Arcane Blasted enemy: next volley 50% more
STARFALL_EVERY_S, STARFALL_BLAST, STARFALL_INSIGHT = 6.0, 1.5, 2   # Starfire: 2 Insight, next Blast 50%
FOCUSED_INTENTION = 1.25
FRACTURED_SHARE, FRACTURED_TARGETS, FRACTURED_ALONE = 0.35, 2, 1.25   # alone: 25% more
ARCANE_ECHO_SHARE, ARCANE_ECHO_S = 0.4, 6.0
# Missile Shards: Frostbolt grants 1 Insight (8 sec apart) and readies the next volley: 4 more missiles, the first
# also at 2 others for half
SHARDS_EXTRA, SHARDS_SPLIT, SHARDS_TARGETS, SHARDS_READY_S, SHARDS_INSIGHT_EVERY_S = 4, 0.5, 2, 15.0, 8.0
CHARGE_S, CHARGE_BLAST_POWER, CHARGE_AE_POWER, CHARGE_TARGETS = 6.0, 0.6, 0.3, 5   # next Blast / Explosion
UNBOUND_SPACING_S, UNBOUND_OWN = 0.3, False  # Unbound: only the Insight missiles fly, on their own
UNBOUND_BONUS = 1.1
RESERVES_S, RESERVES_BLAST = 6.0, 1.3        # after a volley: 3% mana, Arcane Blast 30% more 6 sec
OVERCLOCK_SPACING_S, OVERCLOCKED = 0.15, 1.2
KINDLED_S, KINDLED_MISSILES = 6.0, 4          # Fire Blast within 6 sec of a volley: 4 Insight missiles
CLARITY_POWER = 0.2                          # a Nature bolt for each Insight spent

BLAST_STEP, BLAST_STACKS, BLAST_S = 0.15, 4, 6.0
RESET_STACKS = 4

ARCANE_BLAST, ARCANE_MISSILES, ARCANE_BARRAGE = D.rank_at(30451), D.rank_at(5143), D.rank_at(44425)
ARCANE_EXPLOSION = D.rank_at(1449)
LIGHTNING_BOLT, STARFIRE, FROSTBOLT, FIRE_BLAST = D.rank_at(403), D.rank_at(2912), D.rank_at(116), D.rank_at(2136)
MISSILE = D.row(ARCANE_MISSILES)[D.E['Trigger'] + 1]                     # 25346
MISSILE_BASE_S = D.duration(ARCANE_MISSILES)
MISSILE_COUNT = int(round(MISSILE_BASE_S / (D.amplitude(ARCANE_MISSILES, 1) / 1000.0)))


def simulate(sim, picks):
    strategies = ['barrage', 'missiles'] + (['explosion', 'explosion only'] if sim.target.count > 1 else [])
    if picks is not None:
        strategies = ['loop'] + (['explosion', 'explosion only'] if sim.target.count > 1 else [])
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    st = sim.state
    st.update(insight=0, insight_until=0.0, blasts=0, crit_acc=0.0, empowered_at=-99.0, bolt_at=-99.0,
              star_at=-99.0, storm=False, star=False, shards_at=-99.0, charge_until=0.0, reserves_until=0.0,
              kindled_until=0.0, frost_at=-99.0)
    echo = RuneDot(sim, 'Arcane Echo', 'arcane', can_crit=False)
    missile = power(sim, D.effect(MISSILE, 0), D.coefficient(MISSILE))
    sp = sim.p.spell_power
    patient = pick(0, 'Patient Calculation')
    most = PATIENT_INSIGHT if patient else MAX_INSIGHT
    wait_for = PATIENT_INSIGHT if patient else INSIGHT_THRESHOLD

    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def insight():
        return st['insight'] if st['insight_until'] > sim.t + 1e-9 else 0

    def gain(count):
        st['insight'] = min(most, insight() + count)
        st['insight_until'] = sim.t + INSIGHT_S

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def arcane_blast(sim):
        amount = power(sim, D.effect(ARCANE_BLAST, 0), D.coefficient(ARCANE_BLAST)) * blast_mult()
        if rune_on:
            if st['star']:
                st['star'] = False
                amount *= STARFALL_BLAST
            if st['reserves_until'] > sim.t:
                amount *= RESERVES_BLAST
        core(sim, 'Arcane Blast', amount)
        sim.apply('Arcane Blast', BLAST_S, 1, most=BLAST_STACKS)
        if not rune_on:
            return
        count = 1
        if pick(0, 'Accelerated Thought'):
            st['blasts'] += 1
            if st['blasts'] >= ACCELERATED_EVERY:
                st['blasts'] = 0
                count += 1
        if pick(0, 'Expanding Intellect'):
            st['crit_acc'] += sim.p.spell_crit * sim.spell_land()
            if st['crit_acc'] >= 1.0:
                st['crit_acc'] -= 1.0
                count += EXPANDING_CRIT
        gain(count)
        if pick(1, 'Arcane Charge') and st['charge_until'] > sim.t:
            st['charge_until'] = 0.0
            rune(sim, 'Arcane Charge', sp * CHARGE_BLAST_POWER)

    def arcane_explosion(sim):
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult(), targets=n)
        if not rune_on:
            return
        if pick(1, 'Arcane Charge') and st['charge_until'] > sim.t:
            st['charge_until'] = 0.0
            rune(sim, 'Arcane Charge', sp * CHARGE_AE_POWER, targets=min(CHARGE_TARGETS, n))
        if n >= AE_INSIGHT_ENEMIES:
            count = 1
            if pick(0, 'Expanding Intellect'):
                st['crit_acc'] += sim.p.spell_crit
                if st['crit_acc'] >= 1.0:
                    st['crit_acc'] -= 1.0
                    count += 1
            gain(count)

    def lightning_bolt(sim):
        core(sim, 'Lightning Bolt', power(sim, D.effect(LIGHTNING_BOLT, 0), D.coefficient(LIGHTNING_BOLT)), 'nature')
        if sim.t - st['bolt_at'] >= BOLT_INSIGHT_EVERY_S:
            st['bolt_at'] = sim.t
            gain(1)
        st['storm'] = True

    def starfire(sim):
        core(sim, 'Starfire', power(sim, D.effect(STARFIRE, 0), D.coefficient(STARFIRE)))
        if sim.t - st['star_at'] >= STARFALL_EVERY_S:
            st['star_at'] = sim.t
            gain(STARFALL_INSIGHT)
            st['star'] = True

    def frostbolt(sim):
        core(sim, 'Frostbolt', power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT)), 'frost')
        st['shards_at'] = sim.t
        if sim.t - st['frost_at'] >= SHARDS_INSIGHT_EVERY_S:
            st['frost_at'] = sim.t
            gain(1)

    def fire_blast(sim):
        core(sim, 'Fire Blast', power(sim, D.effect(FIRE_BLAST, 0), D.coefficient(FIRE_BLAST)), 'fire')
        if st['kindled_until'] > sim.t:
            st['kindled_until'] = 0.0
            for i in range(KINDLED_MISSILES):
                sim.at(0.2 * i, lambda s: fire_insight(s, {'bonus': 1.0, 'channelled': False, 'ends': 0, 'echo': 0.0,
                                                           'split': False}))

    def arcane_barrage(sim):
        sim.remove('Arcane Blast')
        spent = min(BARRAGE_INSIGHT, insight()) if rune_on else 0
        if spent:
            st['insight'] -= spent
        dealt = core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE))
                     * (1.0 + BARRAGE_STEP * spent))
        if spent and pack:
            rune(sim, 'Insight Missile (barrage)', dealt * BARRAGE_SPLASH, targets=min(spent, n - 1))

    def complete(sim, spent):
        st['empowered_at'] = sim.t
        sim.apply('Mind Flow', MIND_FLOW_S)
        if pick(1, 'Arcane Charge'):
            st['charge_until'] = sim.t + CHARGE_S
        if pick(2, 'Mental Reserves'):
            st['reserves_until'] = sim.t + RESERVES_S
        if pick(2, 'Kindled Thought'):
            st['kindled_until'] = sim.t + KINDLED_S
        if pick(2, 'Shocking Clarity'):
            rune(sim, 'Shocking Clarity', sp * CLARITY_POWER * spent, 'nature')

    def fire_insight(sim, volley):
        if volley['channelled'] and sim.t > volley['ends'] + 1e-9:
            return
        base = missile * INSIGHT_SHARE * volley['bonus']
        hit = base * (FOCUSED_INTENTION if pick(1, 'Focused Intention') else 1.0)
        if pick(1, 'Fractured Thought'):
            if pack:
                rune(sim, 'Insight Missile (fractured)', base * FRACTURED_SHARE,
                     targets=min(FRACTURED_TARGETS, n - 1))
            else:
                hit *= FRACTURED_ALONE
        rune(sim, 'Insight Missile', hit)
        if volley.get('split'):
            volley['split'] = False
            if pack:
                rune(sim, 'Insight Missile (shards)', hit * SHARDS_SPLIT, targets=min(SHARDS_TARGETS, n - 1))
        if pick(1, 'Lingering Equation'):
            echo.add('A', hit * ARCANE_ECHO_SHARE, ARCANE_ECHO_S, most=10 * hit)

    def missiles(sim):
        sim.remove('Arcane Blast')
        own_hit = lambda s: core(s, 'Arcane Missiles', missile)
        if not (rune_on and insight() >= INSIGHT_THRESHOLD):
            sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own_hit)
            return
        spent = insight()
        st['insight'] = 0
        count = MISSILES_PER_INSIGHT * min(spent, MAX_INSIGHT)
        bonus = 1.0
        if patient and spent > MAX_INSIGHT:
            bonus += PATIENT_STEP * (spent - MAX_INSIGHT)
        if st['storm'] and pick(0, 'Storm Conduit'):
            bonus *= STORM_CONDUIT
        st['storm'] = False
        split = False
        if pick(1, 'Missile Shards') and sim.t - st['shards_at'] <= SHARDS_READY_S:
            st['shards_at'] = -99.0
            count += SHARDS_EXTRA
            split = True
        unbound, overclocked = pick(2, 'Unbound Mind'), pick(2, 'Overclocked Intellect')
        if overclocked:
            bonus *= OVERCLOCKED
        if unbound:
            bonus *= UNBOUND_BONUS
        length = sim.hasted(MISSILE_BASE_S)
        volley = {'bonus': bonus, 'channelled': not unbound and not overclocked, 'ends': sim.t + length,
                  'split': split}
        for i in range(count):
            at = (i * UNBOUND_SPACING_S if unbound else i * OVERCLOCK_SPACING_S if overclocked
                  else length * (2 * i + 1) / (2 * count))
            sim.at(at, fire_insight, volley)
        own = (lambda s: rune(s, 'Arcane Missiles (empowered)', missile * s.spell_land())) if OWN_MISSILES_RUNE \
            else own_hit
        if unbound:
            sim.use('Arcane Missiles')
            if UNBOUND_OWN:
                for i in range(MISSILE_COUNT):
                    sim.at(i * UNBOUND_SPACING_S, own)
            sim.at(count * UNBOUND_SPACING_S, complete, spent)
            return
        sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own)
        sim.at(length, complete, spent)

    def rotation(sim):
        explode = strategy in ('explosion', 'explosion only')
        if rune_on and insight() >= wait_for and strategy != 'explosion only':
            return lambda: missiles(sim)
        if rune_on and pick(2, 'Kindled Thought') and st['kindled_until'] > sim.t and sim.ready('Fire Blast'):
            return lambda: sim.use('Fire Blast', fire_blast, cooldown=D.cooldown(FIRE_BLAST))
        if explode:
            return lambda: sim.use('Arcane Explosion', arcane_explosion)
        if not rune_on and sim.stacks('Arcane Blast') >= RESET_STACKS:
            if strategy == 'barrage' and sim.ready('Arcane Barrage'):
                return lambda: sim.use('Arcane Barrage', arcane_barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
            if strategy == 'missiles':
                return lambda: missiles(sim)
        if sim.aura('Mind Flow'):
            sim.remove('Mind Flow')
            return lambda: sim.use('Arcane Blast', arcane_blast)
        if rune_on and pick(1, 'Missile Shards') and sim.t - st['frost_at'] >= SHARDS_INSIGHT_EVERY_S:
            return lambda: sim.use('Frostbolt', frostbolt, cast=D.cast_time(FROSTBOLT))
        if rune_on and pick(0, 'Storm Conduit') and not st['storm']:
            return lambda: sim.use('Lightning Bolt', lightning_bolt, cast=D.cast_time(LIGHTNING_BOLT))
        if rune_on and pick(0, 'Starfall Equation') and sim.t - st['star_at'] >= STARFALL_EVERY_S:
            return lambda: sim.use('Starfire', starfire, cast=D.cast_time(STARFIRE))
        return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))

    sim.run(rotation)
