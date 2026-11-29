"""Rune of the Crimson Tempo (55), new rune from its dossier (.agents/plans/new-runes-55-57/Rune_55_Crimson_Tempo.pdf):
prototype for .agents/plans/rune-rework/55_CrimsonTempo.md (this file is 55_CrimsonTempo.sim.py there). Nothing of it
is built yet: every constant here is the doc's (DOSSIER: the dossier's number, kept; TUNED: changed in the balance
pass, the dossier's in the comment). TITAN_SIM_DOSSIER=1 plays the dossier as written (the doc's "before").

The rune (tuned): Mortal Strike opens Tempo (8 sec; a cast renews it). In Tempo each melee ability that differs from
the one before adds a Beat (up to 4; the same twice loses one), each 5% more Physical damage. At 4 Beats the next
Mortal Strike is a Crescendo: 150% more, and a Crescendo Wave of 57% of attack power for each Beat spent (228% at 4)
breaks over its target and up to 4 other enemies within 8 yards (the dossier's: 60% of the Crescendo's hit, the
others only).

The Hero (level 60, Arms): Mortal Strike, Whirlwind, Slam, Overpower, Execute, Heroic Strike, Cleave, Rend, Hamstring;
Victory Rush, Sweeping Strikes, Bladestorm and Death Wish only when their option is picked (their own damage
counted). Rage from the Hero's swings (Unit::RewardRage: the level 60 conversion, 3.5 a hit and 7 a crit at weapon
speed); a Heroic Strike or Cleave swing gives none (its damage is a spell's). Abilities on the 1.5 sec global
cooldown, not hasted (SPELL_ATTR0_IS_ABILITY); Slam's 1.5 sec cast is (cast speed) and resets the swing.

Kit numbers (Spell.dbc at 60, AC's scripts): Mortal Strike 21553 normalized weapon + 160, 30 Rage, 6 sec;
Whirlwind 1680 normalized weapon on up to 4, 25 Rage, 10 sec; Slam 11605 weapon + 87, 15 Rage; Overpower 7384
normalized weapon, 5 Rage, after a dodge (5 sec, AURA_STATE_OVERPOWER); Execute 20662 (spell_warr_execute) 554 + 15 a
Rage past its 15 (15 more at most) + 20% of attack power, below 20% health; Heroic Strike 25286 weapon + 201, 15 Rage,
Cleave 20569 weapon + 95 on 2, 20 Rage, both on the next swing; Rend 11574 (spell_warr_rend) 5 ticks of 37 + 20% of
the weapon's hit, 15 sec, 10 Rage, a bleed (no armor); Hamstring 10 Rage, no damage; Victory Rush 34428 45% of attack
power, free; Sweeping Strikes 12328 the next 5 melee attacks also strike a second enemy, 30 sec, free (its glyph,
talent_glyphs.cpp); Bladestorm 46924 a Whirlwind a second for 6 sec, 25 Rage, 90 sec; Death Wish 12292 20% more
Physical damage for 30 sec, 10 Rage, 3 min.

Approximations: hits and procs are expected values; Rage deterministic. The pack: 5 enemies close together (the
Crescendo Wave's 8 yards and Whirlwind's reach find all). Overpower: the Hero strikes from behind (no dodge): the
target turning to face them gives one dodge every OVERPOWER_EVERY sec (6.5% of about 1.1 attacks a second while
facing). Execute: health falls evenly over the fight (below 20% for its last 20%). Victory Rush is usable only
through Victorious Cadence (no kills in a boss fight; the pack's deaths are not modelled). Rotation: each run tried
two ways (Mortal Strike on cooldown; or held for the Crescendo while Tempo has more than a global cooldown left), the
better kept. Second Wind is a heal (no damage).
"""

import os

import data as D
from engine import Sim

# TITAN_SIM_DOSSIER=1: the dossier as written (the doc's "before"), every TUNED number and rule back to it.
DOSSIER = bool(os.environ.get('TITAN_SIM_DOSSIER'))

RUNE, NAME, ROLE, PROFILE = 55, 'Crimson Tempo', 'damage', 'striker'
SLOTS = [
    ['Quickened Tempo', 'Forgiving Rhythm', 'Fifth Beat', 'Rending Beat', 'Sweeping Rhythm'],
    ['Thundering Crescendo', 'Bloodied Crescendo', "Executioner's Crescendo", 'Bladestorm Finale',
     'Overpowering Crescendo'],
    ['Battle Trance', 'Second Wind', 'Lingering Tempo', 'Enraged Cadence', 'Victorious Cadence'],
]

# ---- the rune's numbers (the doc) ----------------------------------------------------------------------------------
TEMPO_S = 8.0                   # DOSSIER
BEATS, BEAT_PHYSICAL = 4, 0.05  # TUNED (the dossier: 4%)
CRESCENDO_MORE = 1.50           # TUNED (the dossier: 40%)
WAVE_TARGETS = 4                # DOSSIER: up to 4 other enemies within 8 yards
WAVE_AP = 0.57                  # TUNED: a Beat spent, of attack power, to its target too (the dossier: 60% of the
                                # Crescendo's hit, on the others only)
OVERPOWER_BEATS = 2             # DOSSIER: the first Overpower in each Tempo
WHIRLWIND_EXTEND = 2.0          # DOSSIER: once per Tempo
EXECUTE_WAVE = 0.50             # DOSSIER: at full Beats, the Beats stay
# Slot 1
QUICKENED_TEMPO_S = 10.0        # DOSSIER
FIFTH_BEAT_MORE = 1.90          # TUNED (the dossier: 55%)
REND_TICK_MORE = 0.20           # DOSSIER (Rending Beat: Rend counts as two Beats)
SWEEP_BEAT_WEAPON = 0.4         # TUNED (Sweeping Rhythm; the dossier: 15%)
# Slot 2
THUNDER_TARGETS = 8             # DOSSIER
THUNDER_MORE = 1.20             # TUNED (the dossier: none; 8 targets alone does nothing on a pack of 5)
BLOODIED_SHARE, BLOODIED_S = 0.60, 6.0  # TUNED (the dossier: 30%)
EXECUTIONER_MORE, EXECUTIONER_S = 0.80, 5.0     # TUNED (the dossier: 20%, in Execute range only)
FINALE_MORE = 0.25              # DOSSIER
OVERPOWERING_S = 5.0            # DOSSIER
# Slot 3
TRANCE_RAGE = 20                # TUNED (the dossier: 15)
SECOND_WIND_PCT = 3.0           # DOSSIER
ENRAGED_BEAT = 0.06             # DOSSIER
VICTORIOUS_S, VICTORIOUS_BEATS = 10.0, 1        # TUNED (the dossier: two Beats)
FORGIVING_BEATS = 1             # TUNED: a repeat adds a Beat (the dossier: only no longer loses one)
LINGERING_BEATS, LINGERING_EVERY = 1, 15.0      # TUNED: a Crescendo leaves one Beat, once every 15 sec (the
                                                # dossier: half an unspent Tempo's)
ENRAGED_SOONER = 15.0           # TUNED: a Crescendo takes it off Death Wish's cooldown (the dossier: none)
FINALE_WAVE = 0.4               # TUNED: each spin carries a Wave at this share (the dossier: none)
DOSSIER_WAVE_SHARE = 0.60       # the dossier's Wave: 60% of the Crescendo's hit, on up to 4 others only
if DOSSIER:
    BEAT_PHYSICAL, CRESCENDO_MORE, FIFTH_BEAT_MORE, SWEEP_BEAT_WEAPON = 0.04, 0.40, 0.55, 0.15
    THUNDER_MORE, BLOODIED_SHARE, EXECUTIONER_MORE, TRANCE_RAGE = 1.0, 0.30, 0.20, 15
    VICTORIOUS_BEATS, FORGIVING_BEATS, ENRAGED_SOONER, FINALE_WAVE = 2, 0, 0.0, 0.0

# ---- the kit -----------------------------------------------------------------------------------------------------
MS, WW, SLAM, OP, EXECUTE = D.rank_at(12294), D.rank_at(1680), D.rank_at(1464), D.rank_at(7384), D.rank_at(5308)
HS, CLEAVE, REND, HAMSTRING, VR = D.rank_at(78), D.rank_at(845), D.rank_at(772), D.rank_at(1715), D.rank_at(34428)
SWEEPING, BLADESTORM, DEATH_WISH = D.rank_at(12328), D.rank_at(46924), D.rank_at(12292)
GCD = 1.5
COST = {name: D.row(s)[D.F['ManaCost']] / 10.0 for name, s in
        (('Mortal Strike', MS), ('Whirlwind', WW), ('Slam', SLAM), ('Overpower', OP), ('Execute', EXECUTE),
         ('Heroic Strike', HS), ('Cleave', CLEAVE), ('Rend', REND), ('Hamstring', HAMSTRING),
         ('Victory Rush', VR), ('Bladestorm', BLADESTORM), ('Death Wish', DEATH_WISH))}
COST['Sweeping Strikes'] = 0.0                                          # its glyph (talent_glyphs.cpp)
EXECUTE_EXTRA_MOST, EXECUTE_PER_RAGE = 15.0, D._float(D.row(EXECUTE)[D.E['DamageMultiplier']]) * 10.0
EXECUTE_AP = 0.2                                                        # spell_warr_execute
REND_WEAPON = 0.2                                                       # spell_warr_rend
REND_TICKS, REND_PERIOD = 5, D.amplitude(REND, 0) / 1000.0
VR_AP = D.effect(VR, 0) / 100.0
DEATH_WISH_MORE = D.effect(DEATH_WISH, 0) / 100.0
SWEEPING_CHARGES = 5
OVERPOWER_EVERY, OVERPOWER_WINDOW = 14.0, 5.0
EXECUTE_FROM = 0.8                                                      # the fight's last 20%
BEAT_ABILITIES = ('Overpower', 'Slam', 'Whirlwind', 'Execute', 'Heroic Strike', 'Cleave', 'Rend', 'Hamstring',
                  'Victory Rush')


def _play(sim, picks, hold):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(tempo=-1.0, beats=0, last=None, op_used=False, ww_ext=False, carry=0, op_until=-1.0,
              queued=None, swing_at=0.0, rend_until=-1.0, sweep=0, dw_until=-1.0, exec_until=-1.0,
              vr_until=-1.0, linger_at=-99.0, bleed_tick=0.0, bleed_until=-1.0, gen=0)
    sim.resource('rage', 0, 100, 0)
    most = (5 if pick(0, 'Fifth Beat') else BEATS)
    tempo_s = QUICKENED_TEMPO_S if pick(0, 'Quickened Tempo') else TEMPO_S

    def in_tempo():
        return rune and sim.t < st['tempo']

    def physical_mult():
        m = 1.0
        if sim.t < st['dw_until']:
            m *= 1.0 + DEATH_WISH_MORE
        if in_tempo() and st['beats']:
            step = ENRAGED_BEAT if pick(2, 'Enraged Cadence') and sim.t < st['dw_until'] else BEAT_PHYSICAL
            m *= 1.0 + step * st['beats']
        return m

    def deal(source, amount, kind='melee', targets=1, school='physical', rune_spell=False, sweep=True):
        """A Physical hit: Beats and Death Wish in it; Sweeping Strikes copies a melee one to a second enemy."""
        mult = physical_mult() if school in ('physical', 'bleed') else 1.0
        landed = 1.0 if rune_spell else None
        crit = 0.0 if rune_spell and school == 'physical' else None          # physical spells cannot crit
        each = sim.hit(source, amount * mult, school, 'spell' if rune_spell else kind, targets=targets,
                       rune=rune_spell, landed=landed, crit=crit)
        if sweep and st['sweep'] and kind in ('melee', 'auto') and not rune_spell and n > 1:
            st['sweep'] -= 1
            sim.hit('Sweeping Strikes', amount * mult, school, kind)
        return each

    # ---- Tempo -------------------------------------------------------------------------------------------------
    def open_tempo():
        if sim.t >= st['tempo']:
            st['beats'] = st['carry'] if DOSSIER and pick(2, 'Lingering Tempo') else 0
            st['carry'] = 0
            st['op_used'] = st['ww_ext'] = False
        st['tempo'] = sim.t + tempo_s

    def tempo_watch(sim):
        # Lingering Tempo: a Tempo ending unspent keeps half its Beats for the next.
        if rune and st['tempo'] > 0 and sim.t >= st['tempo'] - 1e-9 and st['beats']:
            st['carry'] = st['beats'] // 2
            st['beats'] = 0
    sim.every(0.1, tempo_watch)

    def beat(name):
        if not in_tempo():
            return
        if name == st['last'] and not pick(0, 'Forgiving Rhythm'):
            st['beats'] = max(0, st['beats'] - 1)
        elif name == st['last']:
            st['beats'] = min(most, st['beats'] + FORGIVING_BEATS)
        else:
            gain = 1
            if name == 'Overpower' and not st['op_used']:
                st['op_used'] = True
                gain = OVERPOWER_BEATS
            if name == 'Rend' and pick(0, 'Rending Beat'):
                gain = 2
            if name == 'Victory Rush' and pick(2, 'Victorious Cadence'):
                gain = VICTORIOUS_BEATS
            st['beats'] = min(most, st['beats'] + gain)
            if pick(0, 'Sweeping Rhythm') and st['sweep_on'] and n > 1:
                deal('Sweeping Rhythm', sim.weapon() * SWEEP_BEAT_WEAPON, rune_spell=True, sweep=False)
        st['last'] = name
        if name == 'Whirlwind' and not st['ww_ext']:
            st['ww_ext'] = True
            st['tempo'] += WHIRLWIND_EXTEND

    def full():
        return in_tempo() and st['beats'] >= most

    def wave(beats, share, mult=None, hit=0.0):
        """The Crescendo Wave: WAVE_AP of attack power a Beat spent, on its target and up to 4 others within 8 yards
        (a rune strike with the Hero's Physical bonuses, Beats among them: no miss, no crit, through armor). The
        dossier's: 60% of the hit (before armor) on up to 4 others only."""
        amount = beats * WAVE_AP * ap * (physical_mult() if mult is None else mult) * share
        if DOSSIER:
            amount = hit * DOSSIER_WAVE_SHARE * share
        others = min(n - 1, THUNDER_TARGETS if pick(1, 'Thundering Crescendo') else WAVE_TARGETS)
        if not DOSSIER:
            sim.hit('Crescendo Wave', amount, 'physical', 'spell', rune=True, landed=1.0, crit=0.0)
        if others > 0:
            more = THUNDER_MORE if pick(1, 'Thundering Crescendo') else 1.0
            sim.hit('Crescendo Wave', amount * more, 'physical', 'spell', targets=others, rune=True, landed=1.0,
                    crit=0.0)

    def crescendo_paid(hit):
        """The Crescendo has struck (hit: its amount before armor, Beats and its 40% in it)."""
        wave(st['beats'], 1.0, hit=hit)
        if pick(1, 'Bloodied Crescendo'):
            bleed(hit * BLOODIED_SHARE)
        if pick(1, "Executioner's Crescendo"):
            st['exec_until'] = sim.t + EXECUTIONER_S
        if pick(1, 'Overpowering Crescendo'):
            st['op_until'] = max(st['op_until'], sim.t + OVERPOWERING_S)
        if pick(2, 'Battle Trance'):
            sim.gain('rage', TRANCE_RAGE)
        if pick(2, 'Victorious Cadence'):
            st['vr_until'] = sim.t + VICTORIOUS_S
        st['beats'] = 0
        if pick(2, 'Lingering Tempo') and not DOSSIER and sim.t - st['linger_at'] >= LINGERING_EVERY - 1e-9:
            st['linger_at'] = sim.t
            st['beats'] = LINGERING_BEATS
        st['last'] = None
        st['op_used'] = st['ww_ext'] = False
        st['tempo'] = sim.t + tempo_s
        if pick(2, 'Enraged Cadence'):
            sim.reduce_cooldown('Death Wish', ENRAGED_SOONER)

    def bleed(total):
        """Bloodied Crescendo: a rune bleed (AddDot: what is left kept, at most twice a fresh one)."""
        left = st['bleed_tick'] * max(0, round(st['bleed_until'] - sim.t)) if sim.t < st['bleed_until'] else 0.0
        st['bleed_tick'] = min(left + total, 2 * total) / BLOODIED_S
        st['bleed_until'] = sim.t + BLOODIED_S

    def bleed_tick(sim):
        if sim.t <= st['bleed_until'] + 1e-6 and st['bleed_tick']:
            sim.hit('Bloodied Crescendo', st['bleed_tick'], 'bleed', 'dot', rune=True)
    if pick(1, 'Bloodied Crescendo'):
        sim.every(1.0, bleed_tick)

    # ---- the kit's abilities --------------------------------------------------------------------------------------
    def mortal_strike(sim):
        amount = sim.normalized() + D.effect(MS, 1)
        cresc = full()
        if cresc:
            more = FIFTH_BEAT_MORE if pick(0, 'Fifth Beat') else CRESCENDO_MORE
            amount *= 1.0 + more
            amount_with_beats = amount * physical_mult()
        deal('Mortal Strike (Crescendo)' if cresc else 'Mortal Strike', amount)
        if cresc:
            crescendo_paid(amount_with_beats)
        elif rune:
            open_tempo()

    def whirlwind(sim):
        deal('Whirlwind', sim.normalized(), targets=min(n, 4))
        beat('Whirlwind')

    def slam(sim):
        deal('Slam', sim.weapon() + D.effect(SLAM, 0))
        st['swing_at'] = sim.t + sim.hasted(p.weapon[2])                # the swing starts again
        beat('Slam')

    def overpower(sim):
        deal('Overpower', sim.normalized())
        st['op_until'] = -1.0
        beat('Overpower')

    def execute(sim, extra):
        free = sim.t < st['exec_until']
        amount = D.effect(EXECUTE, 0) + EXECUTE_PER_RAGE * extra + EXECUTE_AP * ap
        if free:
            amount *= 1.0 + EXECUTIONER_MORE
            st['exec_until'] = -1.0
        was_full = full()
        deal('Execute', amount)
        if was_full:
            wave(st['beats'], EXECUTE_WAVE, hit=amount * physical_mult())
        beat('Execute')

    def rend(sim):
        st['rend_until'] = sim.t + REND_TICKS * REND_PERIOD
        until = st['rend_until']
        tick = D.effect(REND, 0) + REND_WEAPON * sim.weapon()

        def land(sim):
            if abs(st['rend_until'] - until) < 1e-6:
                more = 1.0 + (REND_TICK_MORE if pick(0, 'Rending Beat') and in_tempo() else 0.0)
                deal('Rend', tick * more, 'dot', school='bleed', sweep=False)
        for i in range(1, REND_TICKS + 1):
            sim.at(REND_PERIOD * i, land)
        beat('Rend')

    def hamstring(sim):
        beat('Hamstring')

    def victory_rush(sim):
        st['vr_until'] = -1.0
        deal('Victory Rush', VR_AP * ap)
        beat('Victory Rush')

    def bladestorm_spin(sim, more, beats, mult):
        deal('Bladestorm', sim.normalized() * more, targets=min(n, 4), sweep=False)
        if beats:
            wave(beats, FINALE_WAVE, mult)

    def bladestorm():
        more, beats, mult = 1.0, 0, 1.0
        if pick(1, 'Bladestorm Finale') and full():
            more, beats, mult = 1.0 + FINALE_MORE, st['beats'], physical_mult()
            st['beats'] = 0
            st['last'] = None
        sim.spend('rage', COST['Bladestorm'])
        sim.counts['Bladestorm'] += 1
        sim.start_cooldown('Bladestorm', D.cooldown(BLADESTORM))
        sim.busy_until = sim.t + D.duration(BLADESTORM)
        for i in range(1, 7):
            sim.at(float(i), bladestorm_spin, more, beats, mult)

    # ---- swings and Rage ----------------------------------------------------------------------------------------
    level = p.level
    conversion = 0.0091107836 * level * level + 3.225598133 * level + 4.2652911

    def swing(sim, gen):
        if gen != st['gen']:
            return
        if sim.t + 1e-9 < st['swing_at']:
            sim.at(st['swing_at'] - sim.t, swing, gen)
            return
        if sim.t + 1e-9 < sim.busy_until and st['casting']:
            sim.at(sim.busy_until - sim.t, swing, gen)                     # Slam's cast holds the swing
            return
        queued = st['queued']
        st['queued'] = None
        if queued == 'Heroic Strike':
            deal('Heroic Strike', sim.weapon() + D.effect(HS, 0))
            beat('Heroic Strike')
        elif queued == 'Cleave':
            deal('Cleave', sim.weapon() + D.effect(CLEAVE, 0), targets=min(n, 2))
            beat('Cleave')
        else:
            dealt = deal('Auto attack', sim.weapon(), 'auto')
            landed = sim.melee_land(False)
            if landed:
                per = dealt / landed
                hit_factor = p.weapon[2] * 3.5 * (1 + p.melee_crit)
                rage = min((per / conversion * 7.5 + hit_factor) / 2.0, per / conversion * 15.0)
                sim.gain('rage', rage * landed)
        st['swing_at'] = sim.t + sim.hasted(p.weapon[2])
        sim.at(st['swing_at'] - sim.t, swing, gen)

    st['casting'] = False
    sim.at(0.0, swing, 0)

    def dodge(sim):
        st['op_until'] = max(st['op_until'], sim.t + OVERPOWER_WINDOW)
    sim.every(OVERPOWER_EVERY, dodge)

    # ---- the rotation -----------------------------------------------------------------------------------------
    def act(name, fn, cooldown=0.0, cast=0.0):
        sim.spend('rage', COST.get(name, 0.0))
        sim.counts[name] += 1
        if cooldown:
            sim.start_cooldown(name, cooldown)
        if cast:
            length = sim.hasted(cast)
            st['casting'] = True
            sim.busy_until = sim.t + max(length, GCD)

            def done(sim):
                st['casting'] = False
                fn(sim)
            sim.at(length, done)
        else:
            sim.busy_until = sim.t + GCD
            fn(sim)

    def can(name):
        """Rage for it, Mortal Strike's 30 kept back when it is due within 2 sec."""
        need = COST.get(name, 0.0)
        if name != 'Mortal Strike' and sim.cooldown_left('Mortal Strike') < 2.0:
            need += COST['Mortal Strike']
        return sim.has('rage', need)

    def ready(name):
        return sim.ready(name) and can(name)

    execute_phase = (lambda: sim.t >= EXECUTE_FROM * sim.duration)
    want_sweep = pick(0, 'Sweeping Rhythm')
    st['sweep_on'] = False

    def sweep_off(sim):
        st['sweep_on'] = False

    def queue_swing():
        """Heroic Strike (Cleave in a pack) on the next swing, from Rage the global abilities can spare."""
        if st['queued']:
            return
        name = 'Cleave' if n > 1 else 'Heroic Strike'
        spare = 45.0 if not rune else 55.0
        if sim.has('rage', COST[name] + spare) or (rune and in_tempo() and st['last'] != name
                                                   and sim.has('rage', COST[name] + 30.0)):
            sim.spend('rage', COST[name])
            sim.counts[name] += 1
            st['queued'] = name

    def rotation(sim):
        queue_swing()
        if (want_sweep or (rune and n > 1 and pick(0, 'Sweeping Rhythm'))) and sim.ready('Sweeping Strikes') \
                and n > 1:
            def sweeping():
                sim.start_cooldown('Sweeping Strikes', D.cooldown(SWEEPING))
                sim.counts['Sweeping Strikes'] += 1
                st['sweep'] = SWEEPING_CHARGES
                st['sweep_on'] = True
                sim.at(D.duration(SWEEPING), sweep_off)
            return sweeping
        if pick(2, 'Enraged Cadence') and ready('Death Wish'):
            def wish(sim):
                st['dw_until'] = sim.t + D.duration(DEATH_WISH)
            return lambda: act('Death Wish', wish, cooldown=D.cooldown(DEATH_WISH))
        if pick(1, 'Bladestorm Finale') and ready('Bladestorm') and full():
            return bladestorm
        if pick(2, 'Victorious Cadence') and sim.t < st['vr_until']:
            return lambda: act('Victory Rush', victory_rush)
        ms_ready = ready('Mortal Strike')
        if ms_ready and (not hold or not rune or full() or st['tempo'] - sim.t < GCD + 0.1):
            return lambda: act('Mortal Strike', mortal_strike, cooldown=D.cooldown(MS))
        if rune and full() and sim.cooldown_left('Mortal Strike') < 0.6:
            return None                                                        # the Crescendo is next
        if sim.t < st['exec_until'] and (not DOSSIER or execute_phase()):
            def free_execute():
                sim.gain('rage', COST['Execute'])                              # it costs no Rage
                act('Execute', lambda s: execute(s, 0.0))
            return free_execute
        if sim.t < st['op_until'] and ready('Overpower') and (not rune or st['last'] != 'Overpower'):
            return lambda: act('Overpower', overpower, cooldown=D.cooldown(OP))
        if ready('Whirlwind') and (not rune or st['last'] != 'Whirlwind'):
            return lambda: act('Whirlwind', whirlwind, cooldown=D.cooldown(WW))
        if sim.t >= st['rend_until'] - 0.5 and can('Rend') and (not rune or st['last'] != 'Rend') \
                and not execute_phase():
            return lambda: act('Rend', rend)
        if execute_phase() and can('Execute') and (not rune or st['last'] != 'Execute' or pick(0, 'Forgiving Rhythm')):
            def ex():
                extra = min(EXECUTE_EXTRA_MOST, sim.resources['rage'][0] - COST['Execute'])
                act('Execute', lambda s: execute(s, max(0.0, extra)))
                sim.spend('rage', max(0.0, extra))
            return ex
        if can('Slam') and (not rune or st['last'] != 'Slam' or pick(0, 'Forgiving Rhythm')) \
                and sim.has('rage', COST['Slam'] + (0 if not rune else 10)):
            return lambda: act('Slam', slam, cast=D.cast_time(SLAM))
        if rune and in_tempo() and not full() and (st['last'] != 'Hamstring' or pick(0, 'Forgiving Rhythm')) \
                and can('Hamstring'):
            return lambda: act('Hamstring', hamstring)
        return None

    sim.run(rotation)



def simulate(sim, picks):
    if picks is None:
        return _play(sim, None, False)
    best, value = False, -1.0
    for hold in (False, True):
        trial = Sim(sim.p, sim.target, sim.duration)
        _play(trial, picks, hold)
        if sum(trial.damage.values()) > value + 1e-6:
            best, value = hold, sum(trial.damage.values())
    _play(sim, picks, best)
