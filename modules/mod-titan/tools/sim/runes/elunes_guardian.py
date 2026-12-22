"""Rune of Elune's Guardian (39), spell damage: src/runes.cpp CallOwl, OwlDive, OwlStrike, OwlSummoned,
ReleaseGathering, SentinelAttack, OwlReturn; hooked from spell_titan_rune_starfire (Hunted, Hit).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster; Dixecups'
spell power is too low for a spell damage rune.

The Hero plays a Balance kit at 60: Moonfire and Insect Swarm kept up (on all 5 in the pack), Starfire the filler
(the baseline: the same, no rune). A direct Starfire hit calls an owl that dives 1 sec later for 75% of the
Starfire's hit damage (GetHitDamage: before its crit and before rune power's 1.3 for players' own spells, which
ModifySpellDamageTaken applies later); a Starfire on the owl's Moonlit Prey also calls it back (the return strike,
30% of Arcane spell power, the Prey spent). In the pack, the dots go on all 5, Insect Swarm only, or the main target
only (the same choice for the baseline).

Approximations:
- Rune power: the owl's spells (91301, 91303, 91761) are on rune_power.h's damage list: doubled; they cannot crit
  (patch_runes.py) and always hit. The Hero's own spells take rune_power.cpp's PLAYER_DAMAGE_POWER (1.3):
  engine.hit applies both.
- A Starfire that misses calls no owl: the owl and the return strike are scaled by the chance to land (expected
  value), their state changes are not.
- Pack: the 4 others within 6 yards of the main target (Silver Wings, Sun and Moon).
- Nothing dies: Watchful Owl does nothing here. Talons of Night: the main target's health falls evenly over the
  fight, so it is below 35% for the last 35%.
- Starfall and Hurricane (capstone / AoE channel) are not played, neither in the baseline nor with the rune.
- Mana not modelled: Lunar Flock's 20% cheaper Starfire (Watchful Flight) does nothing here.
- Lunar Flock with Lunar Wound: each of the 3 strikes adds its wound, an old one kept up to twice the whole flock's
  (AddDot's most), so a flock's wound comes to all 3 strikes' (120% of the owl).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 39, "Elune's Guardian", 'damage', 'healer'
SLOTS = [
    ['Moonpiercer', 'Silver Wings', 'Lunar Flock', 'Elder Sentinel', 'Watchful Owl'],
    ['Swift Judgment', 'Patient Vigil', 'Gathering Flight', 'Talons of Night', 'Sun and Moon'],
    ['Lunar Wound', 'Guiding Wings', 'Twin Moons', 'Hunted by Moonlight', "Elune's Chosen"],
]

OPENER_OWL_SPACING = 0.3                                # the caster's opener's owls, 0.3 sec apart
MAX_OWLS, GUIDING_EVERY, CHOSEN_EVERY, SENTINEL_EVERY = 3, 3, 2, 4
OWL_DELAY, SWIFT_DELAY, VIGIL_DELAY, FLOCK_SPACING = 1.0, 0.1, 3.0, 1.0
FLOCK_ATTACKS, CHOSEN_DELAY, GATHERING_SEC = 3, 0.5, 4.0
OWL_SHARE, MOONPIERCER, SILVER_SHARE, FLOCK_SHARE = 0.5, 1.2, 0.16, 0.4
PATIENT_VIGIL, LUNAR_WOUND_SHARE, LUNAR_WOUND_SEC = 1.2, 0.6, 6.0
CLEAVE_SHARE, CLEAVE_TARGETS, SILVER_TARGETS = 0.12, 1000, 1000
MOONLIT_PREY_SEC, TWIN_MOONS_SEC, TALONS_BELOW = 8.0, 5.0, 0.35
SENTINEL_SPACING, SENTINEL_ATTACKS, SENTINEL_SHARE = 3.0, 3, 0.45
RETURN_POWER, SUN_AND_MOON_POWER, SUN_AND_MOON_TARGETS = 0.3, 0.15, 1000
GATHERING_FLIGHT, TALONS_OF_NIGHT, TWIN_MOONS_OWL, TWIN_MOONS = 1.2, 1.4, 0.35, 1.15
HUNTED_BY_MOONLIGHT = 1.1
SWIFT_SPEED, BUFF_SEC = 0.10, 5.0                       # patch_runes.py (91304, 91306: 5 sec, 1 charge)

STARFIRE, MOONFIRE, SWARM = D.rank_at(2912), D.rank_at(8921), D.rank_at(5570)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(count):
    """In the pack: Moonfire and Insect Swarm on all 5, Insect Swarm only, or neither (the main target only)."""
    spread = ((True, True), (False, True), (False, False)) if count > 1 else ((True, True),)
    return [{'moonfire_all': m, 'swarm_all': w} for m, w in spread]


def simulate(sim, picks):
    options = candidates(sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp = sim.p.spell_power
    land = sim.spell_land()
    enemies = list(range(sim.target.count))
    others = enemies[1:]
    st = sim.state
    st.update(opener=True, owls=0, owl_count=0, chosen=0, starfires=0, sentinel_gen=0, gathering=[], gather_gen=0)
    dots = {}               # (name, enemy) -> {'until', 'tick', 'alive'}
    debuffs = {}            # (name, enemy) -> until

    def debuff(name, enemy):
        return debuffs.get((name, enemy), -1.0) > sim.t + 1e-9

    def lay(name, enemy, seconds):
        debuffs[(name, enemy)] = sim.t + seconds

    def strip(name, enemy):
        debuffs.pop((name, enemy), None)

    # ---- damage over time ---------------------------------------------------------------------------------------
    def dot_active(name, enemy):
        d = dots.get((name, enemy))
        return d is not None and d['until'] > sim.t + 1e-9

    def dot_left(name, enemy):
        d = dots.get((name, enemy))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_apply(name, enemy, tick, period, seconds, school, rune_dot=False):
        d = dots.get((name, enemy))
        if d and d['alive'] and d['until'] > sim.t + 1e-9:
            d.update(until=sim.t + seconds, tick=tick)
            return d
        d = {'until': sim.t + seconds, 'tick': tick, 'alive': True}
        dots[(name, enemy)] = d

        def tick_fn(s):
            if s.t > d['until'] + 1e-6 or dots.get((name, enemy)) is not d:
                d['alive'] = False
                return
            s.hit(name, d['tick'], school, 'dot', rune=rune_dot)
            s.at(period, tick_fn)
        sim.at(period, tick_fn)
        return d

    def rune_dot(name, enemy, fresh, seconds, most=None):
        """AddDot: what is left kept, up to twice a fresh one (or most); a tick a second."""
        d = dots.get((name, enemy))
        left = d['tick'] * int(dot_left(name, enemy) + 1e-6) if d and dot_active(name, enemy) else 0.0
        total = min(left + fresh, 2.0 * fresh if most is None else most)
        dot_apply(name, enemy, total / seconds, 1.0, seconds, 'arcane', rune_dot=True)

    # ---- the Hero's own spells ------------------------------------------------------------------------------------
    def core(source, amount, school='arcane', kind='spell', targets=1):
        return sim.hit(source, amount, school, kind, targets=targets)

    def rune_strike(source, amount, school='arcane', targets=1):
        if amount > 0 and targets > 0:
            sim.hit(source, amount, school, 'spell', targets=targets, rune=True, can_crit=False, landed=1.0)

    def starfire_raw():
        return D.effect(STARFIRE, 0) + coef(STARFIRE) * sp

    def moonfire(enemy):
        def effect(s):
            core('Moonfire', D.effect(MOONFIRE, 1) + coef(MOONFIRE) * sp)
            tick = (D.effect(MOONFIRE, 0) + coef(MOONFIRE, 'dot') * sp)
            dot_apply('Moonfire (over time)', enemy, tick, D.amplitude(MOONFIRE, 0) / 1000.0, D.duration(MOONFIRE),
                      'arcane')
        return effect

    def swarm(enemy):
        def effect(s):
            tick = (D.effect(SWARM, 0) + coef(SWARM, 'dot') * sp)
            dot_apply('Insect Swarm', enemy, tick, D.amplitude(SWARM, 0) / 1000.0, D.duration(SWARM), 'nature')
        return effect

    # ---- the owl ---------------------------------------------------------------------------------------------------
    def owl_summoned():
        if has('Swift Judgment'):
            sim.apply('Swift Judgment', BUFF_SEC)
        if has('Guiding Wings'):
            st['owl_count'] += 1
            if st['owl_count'] >= GUIDING_EVERY:
                st['owl_count'] = 0
                sim.apply('Guiding Wings', BUFF_SEC)

    def owl_strike(victim, amount, first, pierce=1.0, strikes=1):
        hunted = has('Hunted by Moonlight') and debuff('Moonlit Prey', victim)
        if hunted:
            amount *= HUNTED_BY_MOONLIGHT
        own = amount * pierce
        if has('Talons of Night') and victim == 0 and sim.t >= sim.duration * (1.0 - TALONS_BELOW):
            own *= TALONS_OF_NIGHT
        rune_strike('Lunar Owl', own)
        if has('Silver Wings') and first:
            rune_strike('Silver Wings', amount * SILVER_SHARE, targets=min(SILVER_TARGETS, len(others)))
        elif not has('Silver Wings'):                    # every strike (a flock's 3, a Sentinel's 3)
            rune_strike('Lunar Owl (cleave)', amount * CLEAVE_SHARE, targets=min(CLEAVE_TARGETS, len(others)))
        if first:
            lay('Moonlit Prey', victim, MOONLIT_PREY_SEC)
        if has('Lunar Wound'):
            rune_dot('Lunar Wound', victim, own * LUNAR_WOUND_SHARE, LUNAR_WOUND_SEC,
                     2.0 * own * LUNAR_WOUND_SHARE * strikes)

    def owl_dive(s, victim, owl):
        st['owls'] = max(0, st['owls'] - 1)
        pierce = MOONPIERCER if has('Moonpiercer') else 1.0
        if has('Lunar Flock'):
            for i in range(FLOCK_ATTACKS):
                sim.at(i * FLOCK_SPACING, lambda s2, i=i: owl_strike(victim, owl * FLOCK_SHARE, i == 0, pierce,
                                                                     FLOCK_ATTACKS))
        else:
            owl_strike(victim, owl, True, pierce)
        if has("Elune's Chosen"):
            st['chosen'] += 1
            if st['chosen'] >= CHOSEN_EVERY:
                st['chosen'] = 0
                sim.at(CHOSEN_DELAY, lambda s2: owl_strike(victim, owl, True, pierce))
        owl_summoned()

    def release(s, gen):
        if gen != st['gather_gen'] or not st['gathering']:
            return
        st['gather_gen'] += 1
        owls, st['gathering'] = st['gathering'], []
        for victim, owl in owls:
            owl_dive(s, victim, owl * GATHERING_FLIGHT)

    def sentinel_attack(s, gen, owl, attack):
        if st['sentinel_gen'] != gen:
            return
        owl_strike(0, owl * SENTINEL_SHARE, attack == 0)
        if attack + 1 < SENTINEL_ATTACKS:
            sim.at(SENTINEL_SPACING, sentinel_attack, gen, owl, attack + 1)

    def call_owl(victim, starfire, by_starfire=True):
        owl = starfire * OWL_SHARE * (PATIENT_VIGIL if has('Patient Vigil') else 1.0) * land
        if by_starfire and has('Elder Sentinel'):
            st['starfires'] += 1
            if st['starfires'] >= SENTINEL_EVERY:
                st['starfires'] = 0
                st['sentinel_gen'] += 1
                owl_summoned()
                sentinel_attack(sim, st['sentinel_gen'], owl, 0)
                return
        if st['owls'] >= MAX_OWLS:
            return
        calls = MAX_OWLS if by_starfire and st['opener'] else 1   # the caster's opener: the first Starfire, 3 owls
        if by_starfire:
            st['opener'] = False
        if has('Gathering Flight'):
            first = not st['gathering']
            for _ in range(calls):
                if st['owls'] >= MAX_OWLS:
                    break
                st['owls'] += 1
                st['gathering'].append((victim, owl))
            gen = st['gather_gen']
            if len(st['gathering']) >= MAX_OWLS:
                release(sim, gen)
            elif first:
                sim.at(GATHERING_SEC, release, gen)
            return
        delay = SWIFT_DELAY if has('Swift Judgment') else VIGIL_DELAY if has('Patient Vigil') else OWL_DELAY
        for i in range(calls):
            if st['owls'] >= MAX_OWLS:
                break
            st['owls'] += 1
            sim.at(delay + i * OPENER_OWL_SPACING, owl_dive, victim, owl)

    def owl_return(enemy, starfire, prey):
        if not prey:
            return
        strip('Moonlit Prey', enemy)
        rune_strike("Owl's Return", sp * RETURN_POWER * land)
        if has('Sun and Moon'):
            rune_strike('Sun and Moon', sp * SUN_AND_MOON_POWER * land, 'nature',
                        targets=min(SUN_AND_MOON_TARGETS, len(others)))
        if has('Twin Moons'):
            call_owl(enemy, starfire * TWIN_MOONS_OWL / OWL_SHARE, False)
            lay('Twin Moons', enemy, TWIN_MOONS_SEC)

    # ---- the casts -------------------------------------------------------------------------------------------------
    def starfire(s):
        raw = starfire_raw()
        prey = rune and debuff('Moonlit Prey', 0)
        if prey and has('Hunted by Moonlight'):
            raw *= HUNTED_BY_MOONLIGHT
        if rune and debuff('Twin Moons', 0):
            strip('Twin Moons', 0)
            raw *= TWIN_MOONS
        core('Starfire', raw)
        if rune:
            owl_return(0, raw, prey)
            call_owl(0, raw)

    def rotation(sim):
        if rune and st['opener']:                       # the caster's opener: Starfire first, 3 owls
            return lambda: sim.use('Starfire', starfire, cast=D.cast_time(STARFIRE))
        for enemy in (enemies if policy.get('moonfire_all', True) else enemies[:1]):
            if dot_left('Moonfire (over time)', enemy) < 1.0:
                return lambda e=enemy: sim.use('Moonfire', moonfire(e))
        for enemy in (enemies if policy.get('swarm_all', True) else enemies[:1]):
            if dot_left('Insect Swarm', enemy) < 1.0:
                return lambda e=enemy: sim.use('Insect Swarm', swarm(e))
        cast = D.cast_time(STARFIRE)
        if sim.aura('Guiding Wings'):
            sim.remove('Guiding Wings')
            cast = 0.0
        elif sim.aura('Swift Judgment'):
            sim.remove('Swift Judgment')
            cast *= 1.0 - SWIFT_SPEED
        return lambda: sim.use('Starfire', starfire, cast=cast)

    sim.run(rotation)
    return sim
