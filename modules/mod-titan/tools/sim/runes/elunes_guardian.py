"""Rune of Elune's Guardian (39), spell damage: src/runes.cpp CallOwl, OwlDive, OwlStrike, OwlSummoned,
SentinelAttack, OwlReturn, OwlShot, OwlFrostbolt, OwlFrostboltDamage (runes.cpp:8943-9210; constants at
runes.cpp:1682-1721); hooked from spell_titan_rune_starfire (runes.cpp:13336), spell_titan_rune_wrath
(runes.cpp:13364) and spell_titan_rune_extended_hit (Frostbolt, Arcane Shot: runes.cpp:13514-13553, 13580).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster; Dixecups'
spell power is too low for a spell damage rune.

The Hero plays a Balance kit at 60: Moonfire and Insect Swarm kept up (on all 5 in the pack), Starfire the filler
(the baseline: the same, no rune). With the rune, Hunter's Mark (a level-1 ability) is put on the main target first:
the owl's first strike there is 20% more and the return strike splits (runes.cpp:8977, 9131). A direct Starfire hit
calls an owl that dives 1 sec later for 37.5% of the Starfire's hit damage (GetHitDamage: before its crit and before
rune power's 1.3 for players' own spells, which ModifySpellDamageTaken applies later). Options that need another
kit's spell (Arcane Shot, Frostbolt, Wrath weaving) are played only when they gain: each combination is run with
every candidate rotation and the best kept. In the pack, the dots go on all 5, Insect Swarm only, or the main target
only (the same choice for the baseline).

Approximations:
- Rune power: the owl's spells (91301, 91303, 91761, 91762) are on rune_power.h's damage list: doubled; they
  cannot crit (patch_runes.py:1479, 2874) and always hit. The Hero's own spells take rune_power.cpp's
  PLAYER_DAMAGE_POWER (1.3, rune_power.cpp:34): engine.hit applies both.
- A Starfire that misses calls no owl: the owl, the return strike and Command the Hunt are scaled by the chance to
  land (expected value), their state changes are not.
- Distance 25 yards: Wrath 1.25 sec in flight, Frostbolt 0.89, Arcane Shot 0.63 (Spell.dbc speeds); Starfire hits
  as it is cast.
- Pack: the 4 others within 6 yards of the main target (Silver Wings, Sun and Moon, the marked return strike).
- Arcane Shot: the healer has no ranged attack power (its base only, ranged miss and crit); it needs a ranged weapon,
  assumed equipped. Steady and Aimed Shot are not used (Steady Shot does not trigger Command the Hunt).
- Starfall and Hurricane (capstone / AoE channel) are not played, neither in the baseline nor with the rune.
- Mana not modelled: Lunar Flock's 20% cheaper Starfire (Watchful Flight) does nothing here.
- Moonpiercer (OwlDive, OwlStrike's pierce): 40% more on the owl's own victim, its Lunar Wound following what the
  victim took; Silver Wings' others take half the unpierced strike.
- Lunar Flock with Lunar Wound: each of the 3 strikes adds its wound, an old one kept up to twice the whole flock's
  (AddDot's most), so a flock's wound comes to all 3 strikes' (120% of the owl).
- Sentinel of the Hunt (CallOwl): a Starfire while a Sentinel still hunts (its 3 attacks, 6 sec) calls an owl as
  usual; the Sentinel is not replaced.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 39, "Elune's Guardian", 'damage', 'healer'
SLOTS = [
    ['Moonpiercer', 'Silver Wings', 'Lunar Flock', 'Sentinel of the Hunt', 'Frostfeather'],
    ['Swift Judgment', 'Patient Vigil', 'Lunar Guidance', 'Command the Hunt', 'Sun and Moon'],
    ['Lunar Wound', 'Guiding Wings', 'Twilight Hunt', "Hunter's Pursuit", "Elune's Chosen"],
]

OPENER_OWL_SPACING = 0.3                                # the caster's opener's owls, 0.3 sec apart
MAX_OWLS = 3                                            # runes.cpp:1694
OWL_DELAY, SWIFT_DELAY, VIGIL_DELAY, FLOCK_SPACING = 1.0, 0.1, 3.0, 1.0   # runes.cpp:1695
FLOCK_ATTACKS = 3                                       # runes.cpp:1696 WATCHFUL_ATTACKS
OWL_SHARE, MOONPIERCER, SILVER_SHARE, FLOCK_SHARE = 0.375, 1.4, 0.5, 0.4  # runes.cpp:1697
PATIENT_VIGIL, LUNAR_WOUND_SHARE, TWILIGHT_HUNT = 1.3, 1.0, 1.25          # runes.cpp:1698
SILVER_TARGETS = 1000                                      # runes.cpp:1701
LUNAR_WOUND_SEC, TWILIGHT_HUNT_SEC = 6.0, 5.0           # runes.cpp:1700
GUIDING_EVERY = 3                                       # runes.cpp:1694
MOONLIT_PREY_SEC, OWL_MOONFIRE, OWL_MOONFIRE_MOST = 8.0, 2.0, 6.0         # runes.cpp:1714
GUIDANCE_SEC, GUIDANCE_MOST, EXPOSED_SEC, MOONFROST_SEC = 4.0, 8.0, 6.0, 6.0  # runes.cpp:1714-1715
SENTINEL_EVERY, SENTINEL_ATTACKS, COMMAND_EVERY, EXPOSED_EVERY = 3.0, 3, 6.0, 4.0  # runes.cpp:1716-1717
RETURN_POWER, MARKED_OWL, RETURN_SPLIT = 0.2, 1.2, 0.5  # runes.cpp:1718
SENTINEL_SHARE, FEATHER_POWER, GUIDANCE = 0.45, 0.25, 1.15                 # runes.cpp:1719
COMMAND_POWER, SUN_AND_MOON_POWER = 0.21, 0.15          # runes.cpp:1720
EXPOSED_POWER, MOONFROST = 0.25, 1.2                    # runes.cpp:1720
FEATHER_TARGETS, SUN_AND_MOON_TARGETS = 1000, 1000            # runes.cpp:1721
SWIFT_SPEED, BUFF_SEC = 0.10, 5.0                       # patch_runes.py:1427-1431 (91304, 91306: 5 sec, 1 charge)
# ---- the rework (rune-rework/39_ElunesGuardian.md): NEW / CHANGED ----
OWL_SHARE = 0.74                                        # CHANGED (37.5%, 75%, 56%, 65%; now of the uncrit hit)
CLEAVE_SHARE, CLEAVE_TARGETS = 0.3, 1000                   # NEW core: a dive also strikes 2 others within 6 yards
RETURN_POWER = 0.3                                      # CHANGED (20% today)
PATIENT_VIGIL = 1.2                                     # CHANGED (30% today)
MOONPIERCER = 1.2                                       # CHANGED (40% today)
FROST_ECHO = 0.2                                        # CHANGED Frostfeather: a second, Frost strike 1 sec later
TWILIGHT_OWL = 0.65                                     # CHANGED Twilight Hunt: Wrath on Moonlit Prey calls an owl
EXPOSED_POWER = 0.43                                    # CHANGED Hunter's Pursuit (25% today)
CHOSEN_EVERY = 2                                        # NEW Elune's Chosen: every second owl dives twice
LUNAR_WOUND_SHARE = 0.6                                 # CHANGED (as much again today)
SILVER_SHARE = 0.35                                     # CHANGED (half today)
EXPOSED_STARFIRE = 1.25                                 # CHANGED Hunter's Pursuit: Exposed Prey, next Starfire 25% more

DISTANCE = 25.0
STARFIRE, WRATH, MOONFIRE, SWARM = D.rank_at(2912), D.rank_at(5176), D.rank_at(8921), D.rank_at(5570)
HUNTERS_MARK, ARCANE_SHOT, FROSTBOLT = D.rank_at(1130), D.rank_at(3044), D.rank_at(116)


def speed(spell_id):
    return D._float(D.row(spell_id)[D.F['Speed']])


def travel(spell_id):
    s = speed(spell_id)
    return DISTANCE / s if s > 0 else 0.0


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    """The rotations a good player would weigh for these options (each run; the best kept). In the pack: Moonfire
    and Insect Swarm on all 5, Insect Swarm only, or neither (the main target only)."""
    spread = ((True, True), (False, True), (False, False)) if count > 1 else ((True, True),)
    if picks is None:
        return [{'moonfire_all': m, 'swarm_all': w} for m, w in spread]
    names = {SLOTS[s][picks[s]] for s in range(3)}
    out = []
    for wrath in (False, True, 'twilight'):
        if wrath == 'twilight' and 'Twilight Hunt' not in names:
            continue
        for shots in ((False, True) if names & {'Command the Hunt', "Hunter's Pursuit"} else (False,)):
            for frost in ((False, True) if names & {'Frostfeather', "Winter's Blessing"} else (False,)):
                for m in spread:
                    out.append({'wrath': wrath, 'shots': shots, 'frost': frost, 'moonfire_all': m[0],
                                'swarm_all': m[1]})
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
    sp = sim.p.spell_power
    land = sim.spell_land()
    enemies = list(range(sim.target.count))
    others = enemies[1:]
    st = sim.state
    st.update(opener=True, owls=0, owl_count=0, sentinel_gen=0, sentinel_until=-1.0, feathers={}, command_at=-99.0,
              exposed_at=-99.0, marked=False)
    dots = {}               # (name, enemy) -> {'until', 'tick', 'alive', 'ext'}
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
            d.update(until=sim.t + seconds, tick=tick, ext=0.0)
            return d
        d = {'until': sim.t + seconds, 'tick': tick, 'alive': True, 'ext': 0.0}
        dots[(name, enemy)] = d

        def tick_fn(s):
            if s.t > d['until'] + 1e-6 or dots.get((name, enemy)) is not d:
                d['alive'] = False
                return
            s.hit(name, d['tick'], school, 'dot', rune=rune_dot)
            s.at(period, tick_fn)
        sim.at(period, tick_fn)
        return d

    def extend(name, enemy, seconds, most):
        """ExtendAura (runes.cpp:7240): ms longer, at most `most` over its application."""
        d = dots.get((name, enemy))
        if not d or d['until'] <= sim.t + 1e-9:
            return
        more = min(seconds, most - d['ext'])
        if more > 0:
            d['ext'] += more
            d['until'] += more

    def rune_dot(name, enemy, fresh, seconds, most=None):
        """AddDot (runes.cpp:7290): what is left kept, up to twice a fresh one (or most); a tick a second."""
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
        marked = st['marked'] and victim == 0
        moon = dot_active('Moonfire (over time)', victim)
        guidance = has('Lunar Guidance')
        if first and marked:
            amount *= MARKED_OWL
        if first and moon and guidance:
            amount *= GUIDANCE
        own = amount * pierce
        if first and has('Frostfeather'):
            rune_strike('Lunar Owl', own / 2.0)
            rune_strike('Frostfeather', own / 2.0, 'frost')
            sim.at(1.0, lambda s2, a=own: rune_strike('Frostfeather', a * FROST_ECHO, 'frost'))
        else:
            rune_strike('Lunar Owl', own)
        if has('Silver Wings') and first:
            rune_strike('Silver Wings', amount * SILVER_SHARE, targets=min(SILVER_TARGETS, len(others)))
        elif not has('Silver Wings'):                    # every strike (a flock's 3, a Sentinel's 3)
            rune_strike('Lunar Owl (cleave)', amount * CLEAVE_SHARE, targets=min(CLEAVE_TARGETS, len(others)))
        if first:
            lay('Moonlit Prey', victim, MOONLIT_PREY_SEC)
            if moon:
                extend('Moonfire (over time)', victim, GUIDANCE_SEC if guidance else OWL_MOONFIRE,
                       GUIDANCE_MOST if guidance else OWL_MOONFIRE_MOST)
            if has("Winter's Blessing") and debuff('Frostbolt', victim):
                lay('Moonfrost', victim, MOONFROST_SEC)
        if has('Lunar Wound'):
            rune_dot('Lunar Wound', victim, own * LUNAR_WOUND_SHARE, LUNAR_WOUND_SEC,
                     2.0 * own * LUNAR_WOUND_SHARE * strikes)
        if has("Hunter's Pursuit") and marked and sim.t - st['exposed_at'] >= EXPOSED_EVERY - 1e-9:
            st['exposed_at'] = sim.t
            lay('Exposed Prey', victim, EXPOSED_SEC)

    def owl_dive(s, victim, owl):
        st['owls'] = max(0, st['owls'] - 1)
        f = st['feathers'].get(victim)
        if f:
            f[0] = max(0, f[0] - 1)
            f[1] = min(f[1], f[0])
            if not f[0]:
                del st['feathers'][victim]
        pierce = MOONPIERCER if has('Moonpiercer') else 1.0
        if has('Lunar Flock'):
            for i in range(FLOCK_ATTACKS):
                sim.at(i * FLOCK_SPACING, lambda s2, i=i: owl_strike(victim, owl * FLOCK_SHARE, i == 0, pierce,
                                                                     FLOCK_ATTACKS))
        else:
            owl_strike(victim, owl, True, pierce)
        if has("Elune's Chosen"):
            st['chosen'] = st.get('chosen', 0) + 1
            if st['chosen'] % CHOSEN_EVERY == 0:
                sim.at(0.5, lambda s2: owl_strike(victim, owl, True, pierce))
        owl_summoned()

    def sentinel_attack(s, gen, owl, attack):
        if st['sentinel_gen'] != gen:
            return
        if st['marked']:
            owl_strike(0, owl * SENTINEL_SHARE, attack == 0)
        if attack + 1 >= SENTINEL_ATTACKS:
            st['sentinel_until'] = -1.0
            return
        sim.at(SENTINEL_EVERY, sentinel_attack, gen, owl, attack + 1)

    def call_owl(victim, starfire):
        owl = starfire * OWL_SHARE * (PATIENT_VIGIL if has('Patient Vigil') else 1.0) * land
        hunting = sim.t < st['sentinel_until'] - 1e-9
        if has('Sentinel of the Hunt') and st['marked'] and not hunting:
            st['sentinel_gen'] += 1
            st['sentinel_until'] = sim.t + SENTINEL_EVERY * SENTINEL_ATTACKS
            owl_summoned()
            sentinel_attack(sim, st['sentinel_gen'], owl, 0)
            return
        if st['owls'] >= MAX_OWLS:
            return
        calls = MAX_OWLS if st['opener'] else 1             # the caster's opener: the first Starfire, 3 owls
        st['opener'] = False
        delay = SWIFT_DELAY if has('Swift Judgment') else VIGIL_DELAY if has('Patient Vigil') else OWL_DELAY
        for i in range(calls):
            if st['owls'] >= MAX_OWLS:
                break
            st['owls'] += 1
            st['feathers'].setdefault(victim, [0, 0])[0] += 1
            sim.at(delay + i * OPENER_OWL_SPACING, owl_dive, victim, owl)

    def owl_return(enemy):
        if not debuff('Moonlit Prey', enemy):
            return
        strip('Moonlit Prey', enemy)
        strike = sp * RETURN_POWER * land
        rune_strike("Owl's Return", strike, 'nature')
        if st['marked'] and enemy == 0 and others:
            rune_strike("Owl's Return", strike * RETURN_SPLIT, 'nature')
        if has('Sun and Moon'):
            rune_strike('Sun and Moon', sp * SUN_AND_MOON_POWER * land, 'nature',
                        targets=min(SUN_AND_MOON_TARGETS, len(others)))
        if has('Twilight Hunt'):
            lay('Twilight Hunt', enemy, TWILIGHT_HUNT_SEC)

    # ---- the casts -------------------------------------------------------------------------------------------------
    def starfire(s):
        raw = starfire_raw()
        if rune and has("Hunter's Pursuit") and debuff('Exposed Prey', 0):
            strip('Exposed Prey', 0)
            raw *= EXPOSED_STARFIRE
        core('Starfire', raw)
        if rune:
            call_owl(0, raw)

    def wrath_lands(s):
        mult = 1.0
        if debuff('Twilight Hunt', 0):
            strip('Twilight Hunt', 0)
            mult = TWILIGHT_HUNT
        raw = (D.effect(WRATH, 0) + coef(WRATH) * sp) * mult
        core('Wrath', raw, 'nature')
        if rune:
            prey = debuff('Moonlit Prey', 0)
            owl_return(0)
            if prey and has('Twilight Hunt'):
                call_owl(0, raw * TWILIGHT_OWL / OWL_SHARE)

    def arcane_shot_lands(s):
        ranged = sim.melee_land(True)
        core('Arcane Shot', D.effect(ARCANE_SHOT, 0) + coef(ARCANE_SHOT, 'ap') * sim.p.ranged_attack_power,
             'arcane', 'ranged')
        if (has('Command the Hunt') and st['marked'] and (st['owls'] or sim.t < st['sentinel_until'])
                and sim.t - st['command_at'] >= COMMAND_EVERY - 1e-9):
            st['command_at'] = sim.t
            rune_strike('Command the Hunt', sp * COMMAND_POWER * ranged)
        if debuff('Exposed Prey', 0):
            strip('Exposed Prey', 0)
            rune_strike("Hunter's Pursuit", sp * EXPOSED_POWER * ranged)

    def frostbolt_lands(s):
        mult = 1.0
        if debuff('Moonfrost', 0):                              # OwlFrostboltDamage (runes.cpp:9198)
            strip('Moonfrost', 0)
            extend('Moonfire (over time)', 0, OWL_MOONFIRE,
                   GUIDANCE_MOST if has('Lunar Guidance') else OWL_MOONFIRE_MOST)
            mult = MOONFROST
        core('Frostbolt', (D.effect(FROSTBOLT, 1) + coef(FROSTBOLT) * sp) * mult, 'frost')
        lay('Frostbolt', 0, D.duration(FROSTBOLT))
        f = st['feathers'].get(0)
        if has('Frostfeather') and f and f[1] < f[0]:           # OwlFrostbolt (runes.cpp:9176)
            f[1] += 1
            rune_strike('Frostfeather', sp * FEATHER_POWER * land, 'frost',
                        targets=1 + min(FEATHER_TARGETS, len(others)))

    def rotation(sim):
        if rune and not st['marked']:
            def mark(s):
                st['marked'] = True
            return lambda: sim.use("Hunter's Mark", mark)
        if rune and st['opener']:                       # the caster's opener: Starfire first, 3 owls
            return lambda: sim.use('Starfire', starfire, cast=D.cast_time(STARFIRE))
        for enemy in (enemies if policy.get('moonfire_all', True) else enemies[:1]):
            if dot_left('Moonfire (over time)', enemy) < 1.0:
                return lambda e=enemy: sim.use('Moonfire', moonfire(e))
        for enemy in (enemies if policy.get('swarm_all', True) else enemies[:1]):
            if dot_left('Insect Swarm', enemy) < 1.0:
                return lambda e=enemy: sim.use('Insect Swarm', swarm(e))
        if policy.get('shots') and sim.ready('Arcane Shot'):
            ready = (has('Command the Hunt') and (st['owls'] or sim.t < st['sentinel_until'])) \
                or debuff('Exposed Prey', 0)
            if ready:
                return lambda: sim.use('Arcane Shot', lambda s: s.at(travel(ARCANE_SHOT), arcane_shot_lands),
                                       cooldown=D.cooldown(ARCANE_SHOT))
        if policy.get('frost'):
            if has('Frostfeather') and sim.aura('Guiding Wings'):
                # Frostbolt, then the instant Starfire while it flies: it lands on the owl that Starfire calls
                st['frost_then_starfire'] = True
                return lambda: sim.use('Frostbolt', lambda s: s.at(travel(FROSTBOLT), frostbolt_lands),
                                       cast=D.cast_time(FROSTBOLT))
            if has("Winter's Blessing") and (debuff('Moonfrost', 0) or not debuff('Frostbolt', 0)):
                return lambda: sim.use('Frostbolt', lambda s: s.at(travel(FROSTBOLT), frostbolt_lands),
                                       cast=D.cast_time(FROSTBOLT))
        if policy.get('wrath') and not st.get('frost_then_starfire'):
            prey = debuff('Moonlit Prey', 0) and not st.get('wrath_flying')
            if prey or (policy['wrath'] == 'twilight' and debuff('Twilight Hunt', 0) and not st.get('wrath_flying')):
                def wrath_cast(s):
                    st['wrath_flying'] = True

                    def lands(s2):
                        st['wrath_flying'] = False
                        wrath_lands(s2)
                    s.at(travel(WRATH), lands)
                return lambda: sim.use('Wrath', wrath_cast, cast=D.cast_time(WRATH))
        st['frost_then_starfire'] = False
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
