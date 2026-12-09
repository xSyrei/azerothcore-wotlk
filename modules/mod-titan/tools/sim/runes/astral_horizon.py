"""Rune of Astral Horizon (37), ranged spell damage (its third rework: .agents/plans/mage-runes-v3/
mage-runes-v3.HORIZON.md): src/runes.cpp PlaceStar, StarCorner, StarsTick (bolts, beams, the Field), StarVolley,
CollapseStar, HorizonExplosion; spell scripts spell_titan_rune_place_star, _arcane_blast, _arcane_explosion.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit: Arcane Blast (30451), Arcane Missiles (25345), Arcane Barrage (44425) and, in a pack, Arcane Explosion
(10202). Arcane Blast's buff (36032: 15% Arcane damage a stack, 4, 6 sec) goes as Missiles or Barrage (Place Star
with the rune) is cast. Without the rune: 4 Arcane Blasts then Barrage; in a pack Arcane Explosion spam.

The rune (all its hits rune strikes, a share of spell power):
- Arcane Barrage becomes Place Star: 3 charges, 8 sec each. It strikes its target and sets a Star at the next
  corner of a triangle around it (6 yards out) for 24 sec; up to 3 Stars (a new one replaces the oldest).
- Each Star fires a Star Bolt every 2 sec at the nearest enemy.
- Two Stars link with a beam (within 25 yards): an enemy touching it burns twice a second. Three close the Astral
  Field: every enemy inside burns every second (and is slowed).
- Arcane Blast on an enemy in the Field or on a beam: every Star fires a Star Bolt at it (Starlight Volley).
- Arcane Explosion within 8 yards of a Star collapses the nearest: a burst on every enemy within 10 yards of it,
  and a charge of Place Star back.
Options: SLOTS below.

Approximations: one boss (a triangle around it: inside the Field, on no beam), or 5 enemies within about 5 yards of
the target (3 of them inside the Field, 2 on each beam; all of them within a collapse's 10 yards); in a pack the
Hero stands in it to cast Arcane Explosion, so every Explosion collapses a Star while one is up. Orbiting Stars
circle the Hero: the Hero stands by the boss (or in the pack) and it is inside them.
"""

import data as D
from runes._batch_d_caster import best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 37, 'Astral Horizon', 'damage', 'healer'
SLOTS = [
    ['Wandering Stars', 'Fourth Star', 'Orbiting Stars', 'Gravity Stars', 'Bright Stars'],
    ['Binding Beams', 'Sharp Angles', 'Tethered Beams', 'Focusing Lens', 'Wide Field'],
    ['Grand Collapse', 'Lingering Collapse', 'Supernova', 'Reforming Stars', 'Stellar Fuel'],
]

# ---- the core (v3) --------------------------------------------------------------------------------------------
STAR_CHARGES, STAR_RECHARGE_S, STAR_S, STARS_MOST = 3, 8.0, 24.0, 3
PLACE_POWER, BOLT_POWER, BOLT_EVERY_S = 0.5, 0.16, 2.0
BEAM_POWER, BEAM_EVERY_S, FIELD_POWER, FIELD_EVERY_S = 0.04, 0.5, 0.13, 1.0
COLLAPSE_POWER = 0.38
# ---- the options ---------------------------------------------------------------------------------------------
WANDERING_EVERY_S = 1.6                     # Wandering Stars: a bolt every 1.6 sec
BRIGHT_MORE = 1.35                          # Bright Stars: bolts 35% more
BINDING_MORE, SHARP_MORE, LENS_MORE = 1.3, 1.4, 1.4
GRAND_MORE = 1.25                           # Grand Collapse: every Star at once, 25% more each
LINGER_S, LINGER_POWER = 6, 0.04             # Lingering Collapse: a field, a tick a second
SUPERNOVA_MORE = 1.5                        # a Star fading at its end bursts as a collapse, 50% more
REFORM_S = 4.0                              # Reforming Stars: a collapsed Star back where it was 4 sec later, once
FUEL_MORE = 1.5                             # Stellar Fuel: a collapse, the next Arcane Blast instant, 50% more
# Who is touched, by kind: (Field, each beam, tethers) in a pack of 5; one boss: the Field only.
PACK = {'base': (3, 2, 1), 'wide': (5, 2, 1), 'gravity': (5, 3, 2), 'orbit': (4, 2, 1), 'square': (3, 2, 1)}

BLAST_STEP, BLAST_STACKS, BLAST_S, RESET_STACKS = 0.15, 4, 6.0, 4

ARCANE_BLAST, ARCANE_MISSILES, ARCANE_BARRAGE = D.rank_at(30451), D.rank_at(5143), D.rank_at(44425)
ARCANE_EXPLOSION = D.rank_at(1449)
MISSILE = D.row(ARCANE_MISSILES)[D.E['Trigger'] + 1]
MISSILE_BASE_S = D.duration(ARCANE_MISSILES)
MISSILE_COUNT = int(round(MISSILE_BASE_S / (D.amplitude(ARCANE_MISSILES, 1) / 1000.0)))


def simulate(sim, picks):
    pack = sim.target.count > 1
    if picks is None:
        strategies = ['blast'] + (['explosion'] if pack else [])
    else:
        strategies = [('blast', greedy) for greedy in (False, True)] + [('collapse', greedy) for greedy in (False,
                                                                                                         True)]
        if pack:
            strategies += [('explosion', greedy) for greedy in (False, True)]
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    st = sim.state
    sp = sim.p.spell_power
    most_stars = 4 if pick(0, 'Fourth Star') else STARS_MOST
    most_charges = STAR_CHARGES
    st.update(charges=most_charges, progress=0.0, last=0.0, stars=[], fuel=False, seq=0, linger_until=0.0)
    mode, greedy = strategy if rune_on else (strategy, False)
    shape = ('wide' if pick(1, 'Wide Field') else 'gravity' if pick(0, 'Gravity Stars')
             else 'orbit' if pick(0, 'Orbiting Stars') else 'square' if pick(0, 'Fourth Star') else 'base')
    in_field, on_beam, on_tether = PACK[shape] if pack else (1, 0, 1)
    missile = power(sim, D.effect(MISSILE, 0), D.coefficient(MISSILE))

    # ---- Place Star's charges, one at a time ----------------------------------------------------------------------
    def recharge():
        dt = sim.t - st['last']
        st['last'] = sim.t
        if st['charges'] >= most_charges:
            st['progress'] = 0.0
            return
        st['progress'] += dt
        while st['progress'] >= STAR_RECHARGE_S and st['charges'] < most_charges:
            st['progress'] -= STAR_RECHARGE_S
            st['charges'] += 1
        if st['charges'] >= most_charges:
            st['progress'] = 0.0

    def gain_charge():
        recharge()
        st['charges'] = min(most_charges, st['charges'] + 1)

    # ---- the Stars ------------------------------------------------------------------------------------------------
    def live():
        st['stars'] = [s for s in st['stars'] if s['until'] > sim.t + 1e-9 or s['forever']]
        return st['stars']

    def field_up():
        return len(live()) >= 3

    def beams():
        count = len(live())
        return 0 if count < 2 else 1 if count == 2 else count

    def bolt_share():
        return BOLT_POWER * (BRIGHT_MORE if pick(0, 'Bright Stars') else 1.0)

    def star_bolt(sim, star):
        if star not in st['stars'] or (star['until'] <= sim.t + 1e-9 and not star['forever']):
            return
        rune(sim, 'Star Bolt', sp * bolt_share())
        sim.at(WANDERING_EVERY_S if pick(0, 'Wandering Stars') else BOLT_EVERY_S, star_bolt, star)

    def fade(sim, star):
        """A Star's natural end: Supernova bursts it as a collapse."""
        if star not in st['stars'] or star['forever']:
            return
        st['stars'].remove(star)
        if pick(2, 'Supernova'):
            burst(sim, SUPERNOVA_MORE)

    def add_star(reformed=False):
        if len(live()) >= most_stars:
            oldest = min(st['stars'], key=lambda s: s['born'])
            st['stars'].remove(oldest)
        st['seq'] += 1
        star = {'born': sim.t, 'until': sim.t + STAR_S, 'forever': pick(0, 'Orbiting Stars'), 'seq': st['seq'],
                'reformed': reformed}
        st['stars'].append(star)
        sim.at(BOLT_EVERY_S, star_bolt, star)
        if not star['forever']:
            sim.at(STAR_S, fade, star)

    def place_star(sim):
        recharge()
        st['charges'] -= 1
        sim.remove('Arcane Blast')
        rune(sim, 'Place Star', sp * PLACE_POWER)
        add_star()

    def burst(sim, more=1.0):
        rune(sim, 'Collapse', sp * COLLAPSE_POWER * more, targets=n)
        if pick(2, 'Lingering Collapse'):
            st['linger_until'] = sim.t + LINGER_S     # one field at a time: a new one replaces it

    def collapse_one(sim, star, more=1.0):
        st['stars'].remove(star)
        burst(sim, more)
        gain_charge()
        if pick(2, 'Stellar Fuel'):
            st['fuel'] = True
        if pick(2, 'Reforming Stars') and not star['reformed']:
            def back(s):
                add_star(reformed=True)
            sim.at(REFORM_S, back)

    def collapse(sim):
        stars = live()
        if not stars:
            return
        grand = pick(2, 'Grand Collapse')
        for star in (list(stars) if grand else [min(stars, key=lambda s: s['born'])]):
            collapse_one(sim, star, GRAND_MORE if grand else 1.0)

    # ---- the Stars' ticks: beams twice a second, the Field every second ---------------------------------------
    def beams_tick(sim):
        if not rune_on:
            return
        more = (BINDING_MORE if pick(1, 'Binding Beams') else 1.0)
        touched = beams() * on_beam
        if pick(1, 'Tethered Beams') and live():
            touched += on_tether
        if touched:
            rune(sim, 'Starlight Beam', sp * BEAM_POWER * more * touched)

    def field_tick(sim):
        if not rune_on or not field_up():
            return
        rune(sim, 'Astral Field', sp * FIELD_POWER * (SHARP_MORE if pick(1, 'Sharp Angles') else 1.0),
             targets=in_field)

    def linger_tick(sim):
        if st['linger_until'] > sim.t + 1e-9:
            rune(sim, 'Lingering Collapse', sp * LINGER_POWER, targets=n)

    sim.every(BEAM_EVERY_S, beams_tick)
    sim.every(1.0, linger_tick)
    sim.every(FIELD_EVERY_S, field_tick)

    # ---- the Hero's spells -----------------------------------------------------------------------------------------
    def blast_mult():
        return 1.0 + BLAST_STEP * sim.stacks('Arcane Blast')

    def arcane_blast(sim, fueled=False):
        core(sim, 'Arcane Blast', power(sim, D.effect(ARCANE_BLAST, 0), D.coefficient(ARCANE_BLAST))
             * blast_mult() * (FUEL_MORE if fueled else 1.0))
        sim.apply('Arcane Blast', BLAST_S, 1, most=BLAST_STACKS)
        if rune_on and (field_up() or beams() or pick(1, 'Tethered Beams')):
            for _ in live():
                rune(sim, 'Starlight Volley', sp * bolt_share() * (LENS_MORE if pick(1, 'Focusing Lens') else 1.0))

    def arcane_explosion(sim):
        core(sim, 'Arcane Explosion', power(sim, D.effect(ARCANE_EXPLOSION, 0), D.coefficient(ARCANE_EXPLOSION))
             * blast_mult(), targets=n)
        if rune_on and mode in ('explosion', 'collapse'):
            collapse(sim)

    def own_missile(sim):
        core(sim, 'Arcane Missiles', missile * blast_mult())

    def missiles(sim):
        sim.channel('Arcane Missiles', MISSILE_BASE_S, MISSILE_COUNT, own_missile)
        sim.remove('Arcane Blast')

    def barrage(sim):
        sim.remove('Arcane Blast')
        core(sim, 'Arcane Barrage', power(sim, D.effect(ARCANE_BARRAGE, 0), D.coefficient(ARCANE_BARRAGE)))

    def rotation(sim):
        if not rune_on:
            if strategy == 'explosion':
                return lambda: sim.use('Arcane Explosion', arcane_explosion)
            if sim.stacks('Arcane Blast') >= RESET_STACKS and sim.ready('Arcane Barrage'):
                return lambda: sim.use('Arcane Barrage', barrage, cooldown=D.cooldown(ARCANE_BARRAGE))
            return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))
        recharge()
        stars = live()
        soon = [s for s in stars if not s['forever'] and s['until'] - sim.t < 1.5]
        want = len(stars) - len(soon) < min(3, most_stars) or (most_stars == 4 and len(stars) < 4)
        if st['charges'] > 0 and (want or (greedy and st['charges'] >= most_charges - 0)
                                  or (st['charges'] >= most_charges and sim.stacks('Arcane Blast') >= 3)):
            return lambda: sim.use('Place Star', place_star)
        if mode == 'explosion' or (mode == 'collapse' and stars and (st['charges'] < 1 or greedy)):
            return lambda: sim.use('Arcane Explosion', arcane_explosion)
        if sim.stacks('Arcane Blast') >= RESET_STACKS and st['charges'] > 0:
            return lambda: sim.use('Place Star', place_star)
        if st['fuel']:
            def fueled(s):
                arcane_blast(s, fueled=True)
            st['fuel'] = False
            return lambda: sim.use('Arcane Blast', fueled)
        return lambda: sim.use('Arcane Blast', arcane_blast, cast=D.cast_time(ARCANE_BLAST))

    sim.run(rotation)
