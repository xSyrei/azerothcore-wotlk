"""Rune of the Gathering Squall (95), damage, new on 2026-12-25 (shaman-runes, drafts/new-lightning.md): the AoE
lightning caster of the Shaman pair (the Stormbound Conduit the single-target one). Three choices a slot (1 the pack,
2 one enemy, 3 how it plays). src/runes.cpp's Gathering Squall section (the numbers here are the server's, by the same
names).

Profile 'healer' (TITAN_SIM_CONTROL=1: the ranged sheet, 3000 spell power). The kit (no rune) is the Magma Heart's
Elemental kit: Flame Shock kept up, Lava Burst on cooldown, Chain Lightning on cooldown, Lightning Bolt the filler (in
the pack it may also keep Flame Shock on every enemy). With the rune it may also drop Flame Shock and Lava Burst and
cast only lightning (the rune uses no Shock: the best of each is played).

The rune:
- Static (the Hero's, SQUALL_STATIC_MOST at most): Lightning Bolt adds SQUALL_BOLT_STATIC, each enemy Chain Lightning
  hits SQUALL_CHAIN_STATIC. With none added for SQUALL_FADE_AFTER sec, it fades 1 every SQUALL_FADE sec.
- The Squall: a storm cloud over the enemy the Hero's last Lightning Bolt or Chain Lightning struck (one; it moves to
  the next and keeps the Static). Once every SQUALL_STRIKE_EVERY sec for every 2 Static (5 at 10; a fraction runs on),
  it strikes every enemy within 10 yards of its enemy for SQUALL_STRIKE_POWER of the Hero's Nature spell power.

Tuned on the control sheet untuned (2026-12-25), from the draft (changes from it marked in runes.cpp):
- The draft's strikes (10% each, once a second for every 2 Static, at one enemy at a time with a 3 yard splash) made
  the one-enemy Squall worth the whole kit and a pack's only twice that. Here a strike is 5%, every 2 sec, and it
  falls on every enemy under the cloud: a pack's Squall is about 5 times one enemy's.
- Slot 1 (the pack): Wide Squall (15 yards and 10% more for every other enemy it strikes: the draft's radius alone did
  nothing on a clumped pack), Forking Strikes (each strike forks to the nearest other enemy within 8 yards for 40%),
  Downpour (Chain Lightning jumps to 2 more; the enemies it jumps to are Drenched for 6 sec, the Squall's strikes on
  them 50% more: the draft's 2 Static each did nothing on a full Squall).
- Slot 2: Eye of the Squall 40% (draft 50%).
- Slot 3: Racing Squall strikes twice as often but holds half the Static (draft: Static fading every second, which
  emptied it on one enemy and doubled it in a pack). Quickening Squall every 20th time (draft 15th).

Approximations:
- Expected values: a cast's Static scaled by its chance to land; Static is a fraction, strikes a rate.
- The pack stands clumped about the target: the Squall's 10 yards hold all 5; a fork always finds another enemy.
- Rune power: the strikes are rune strikes (x2, crit, always land); the Hero's spells x1.3.
- Nobody moves: Lingering Squall's worth (the storm kept while moving or healing) shows only in the gaps Flame Shock
  and Lava Burst leave.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 95, 'Gathering Squall', 'damage', 'healer'
SLOTS = [
    ['Wide Squall', 'Forking Strikes', 'Downpour'],
    ['Eye of the Squall', 'Heavy Static', 'Thunderous Bolt'],
    ['Lingering Squall', 'Racing Squall', 'Quickening Squall'],
]

# ---- the core (runes.cpp SQUALL_STATIC_MOST, SQUALL_BOLT_STATIC, SQUALL_CHAIN_STATIC, SQUALL_FADE_AFTER_MS,
# SQUALL_FADE_MS, SQUALL_STRIKE_MS, SQUALL_STRIKE_POWER) --------------------------------------------------------------
SQUALL_STATIC_MOST, SQUALL_BOLT_STATIC, SQUALL_CHAIN_STATIC = 10, 2, 1
SQUALL_FADE_AFTER, SQUALL_FADE = 3.0, 2.0
SQUALL_STRIKE_EVERY, SQUALL_STRIKE_POWER = 2.0, 0.05
# ---- slot 1, the pack: Wide Squall (15 yards; WIDE_SQUALL_STEP more for every other enemy it strikes); Forking
# Strikes (each strike forks to the nearest other enemy within 8 yards for FORKING_SHARE); Downpour (Chain Lightning
# jumps DOWNPOUR_JUMPS more: its marker's; the enemies it jumps to Drenched for DRENCHED_SEC (DRENCHED_MS), the strikes
# on them DRENCHED_MORE) ----------------------------------------------------------------------------------------------
WIDE_SQUALL_STEP = 0.10
FORKING_SHARE = 0.4
DOWNPOUR_JUMPS, DRENCHED_SEC, DRENCHED_MORE = 2, 6.0, 1.5
# ---- slot 2, one enemy: Eye of the Squall (strikes on its own enemy SQUALL_EYE_MORE); Heavy Static
# (HEAVY_STATIC_MOST); Thunderous Bolt (Lightning Bolt adds THUNDEROUS_STATIC and calls a strike of THUNDEROUS_SHARE on
# its target) --------------------------------------------------------------------------------------------------------
SQUALL_EYE_MORE = 1.4
HEAVY_STATIC_MOST = 14
THUNDEROUS_STATIC, THUNDEROUS_SHARE = 3, 3.0
# ---- slot 3, how it plays: Lingering Squall (fades 1 every LINGERING_FADE sec: LINGERING_FADE_MS); Racing Squall
# (strikes twice as often, holds half the Static); Quickening Squall (every QUICKENING_EVERY-th time it strikes, the
# next Lightning Bolt or Chain Lightning instant) --------------------------------------------------------------------
LINGERING_FADE = 5.0
QUICKENING_EVERY = 20

FLAME_SHOCK, LAVA_BURST, CHAIN = D.rank_at(8050), D.rank_at(51505), D.rank_at(421)
BOLT = D.rank_at(403)
CHAIN_TARGETS = D.row(CHAIN)[D.E['ChainTarget']] or 3
CHAIN_JUMP = 0.7
SHOCK_SEC = D.cooldown(FLAME_SHOCK)
STEP = 0.1                                      # the Squall's clock (the server's tick, near enough)


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def simulate(sim, picks):
    options = [{'fire': fire, 'spread': spread} for fire in ((True, False) if picks is not None else (True,))
               for spread in ((False, True) if sim.target.count > 1 and fire else (False,))]
    best = options[0]
    if len(options) > 1:
        def trial(pol):
            s = Sim(sim.p, sim.target, sim.duration)
            s.kit_sources, s.rune_scale, s.amplify, s.kit_bonus = (sim.kit_sources, sim.rune_scale, sim.amplify,
                                                                   sim.kit_bonus)
            return sum(play(s, picks, pol).damage.values())
        best = max(options, key=trial)
    play(sim, picks, best)
    sim.state['policy'] = best


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp, n = sim.p.spell_power, sim.target.count
    enemies = list(range(n))
    most = HEAVY_STATIC_MOST if has('Heavy Static') else SQUALL_STATIC_MOST
    racing = has('Racing Squall')
    if racing:
        most //= 2                              # half the Static, twice as often
    every = SQUALL_STRIKE_EVERY / (2.0 if racing else 1.0)
    fade = LINGERING_FADE if has('Lingering Squall') else SQUALL_FADE
    shock = {}                                  # enemy -> its Flame Shock {'until'}
    st = sim.state
    st.update(static=0.0, added=-99.0, faded=0.0, credit=0.0, rounds=0, quick=0.0, drenched=-1.0)

    def shocked(e):
        d = shock.get(e)
        return d is not None and d['until'] > sim.t + 1e-9

    def apply_shock(e):
        sim.hit('Flame Shock', D.effect(FLAME_SHOCK, 0) + coef(FLAME_SHOCK) * sp, 'fire', 'spell')
        d = {'until': sim.t + D.duration(FLAME_SHOCK)}
        shock[e] = d
        tick_amount = D.effect(FLAME_SHOCK, 1) + coef(FLAME_SHOCK, 'dot') * sp

        def tick(s):
            if shock.get(e) is not d or s.t > d['until'] + 1e-6:
                return
            s.hit('Flame Shock', tick_amount, 'fire', 'dot')
            s.at(3.0, tick)
        sim.at(3.0, tick)

    def cast_shock(e):
        def act():
            sim.use('Flame Shock', lambda s: apply_shock(e))
            sim.start_cooldown('Shock', SHOCK_SEC)
        return act

    # ---- the Squall ------------------------------------------------------------------------------------------------
    def add_static(amount):
        if rune and amount > 0:
            st['static'] = min(float(most), st['static'] + amount)
            st['added'] = sim.t
            st['faded'] = sim.t

    def strike_round(s):
        """Every enemy under the cloud struck once (Eye: its own enemy more; Wide: more for each; Forking: a fork
        each, at another; Downpour: the Drenched ones more)."""
        power = sp * SQUALL_STRIKE_POWER * (1.0 + WIDE_SQUALL_STEP * (n - 1) if has('Wide Squall') else 1.0)
        own = power * (SQUALL_EYE_MORE if has('Eye of the Squall') else 1.0)
        sim.hit('Squall', own, 'nature', 'spell', rune=True, landed=1.0)
        if n > 1:
            others = n - 1
            drenched = min(others, DOWNPOUR_JUMPS + CHAIN_TARGETS - 1) if (
                has('Downpour') and st['drenched'] > s.t + 1e-9) else 0
            sim.hit('Squall', power * DRENCHED_MORE, 'nature', 'spell', targets=drenched, rune=True, landed=1.0)
            sim.hit('Squall', power, 'nature', 'spell', targets=others - drenched, rune=True, landed=1.0)
            if has('Forking Strikes'):      # a fork from each strike to another enemy within 8 yards
                sim.hit('Squall', power * FORKING_SHARE, 'nature', 'spell', targets=n, rune=True, landed=1.0)
        st['rounds'] += 1
        if has('Quickening Squall') and st['rounds'] % QUICKENING_EVERY == 0:
            st['quick'] = 1.0

    def squall_tick(s):
        if s.t - st['added'] >= SQUALL_FADE_AFTER - 1e-9 and st['static'] > 0.0:
            if s.t - max(st['faded'], st['added'] + SQUALL_FADE_AFTER - fade) >= fade - 1e-9:
                st['static'] = max(0.0, st['static'] - 1.0)
                st['faded'] = s.t
        st['credit'] += STEP * (st['static'] / 2.0) / every
        while st['credit'] >= 1.0:
            st['credit'] -= 1.0
            strike_round(s)

    if rune:
        sim.every(STEP, squall_tick)

    # ---- the Hero's spells -----------------------------------------------------------------------------------------
    def lava_burst(s):
        s.hit('Lava Burst', D.effect(LAVA_BURST, 0) + coef(LAVA_BURST) * sp, 'fire', 'spell',
              crit=1.0 if shocked(0) else None)

    def chain(s):
        base = D.effect(CHAIN, 0) + coef(CHAIN) * sp
        jumps = CHAIN_TARGETS + (DOWNPOUR_JUMPS if has('Downpour') else 0)
        struck = enemies[:jumps]
        landed = s.spell_land()
        for k, _ in enumerate(struck):
            s.hit('Chain Lightning', base * CHAIN_JUMP ** k, 'nature', 'spell')
        add_static(SQUALL_CHAIN_STATIC * len(struck) * landed)
        if has('Downpour') and len(struck) > 1:
            st['drenched'] = s.t + DRENCHED_SEC

    def bolt(s):
        landed = s.spell_land()
        s.hit('Lightning Bolt', D.effect(BOLT, 0) + coef(BOLT) * sp, 'nature', 'spell')
        add_static((THUNDEROUS_STATIC if has('Thunderous Bolt') else SQUALL_BOLT_STATIC) * landed)
        if has('Thunderous Bolt'):
            eye = SQUALL_EYE_MORE if has('Eye of the Squall') else 1.0
            sim.hit('Squall', sp * SQUALL_STRIKE_POWER * THUNDEROUS_SHARE * eye * landed, 'nature', 'spell', rune=True,
                    landed=1.0)

    def cast_time(spell):
        if st['quick'] > 0.0:
            st['quick'] = 0.0
            return 0.0
        return D.cast_time(spell)

    def rotation(sim):
        fire = policy['fire']
        if fire and sim.ready('Shock') and (not shocked(0) or shock[0]['until'] - sim.t < 2.0):
            return cast_shock(0)
        if fire and sim.ready('Lava Burst') and shocked(0):
            return lambda: sim.use('Lava Burst', lava_burst, cast=D.cast_time(LAVA_BURST),
                                   cooldown=D.cooldown(LAVA_BURST))
        if sim.ready('Chain Lightning'):
            return lambda: sim.use('Chain Lightning', chain, cast=cast_time(CHAIN), cooldown=D.cooldown(CHAIN))
        if policy['spread'] and sim.ready('Shock'):
            for e in enemies[1:]:
                if not shocked(e):
                    return cast_shock(e)
        return lambda: sim.use('Lightning Bolt', bolt, cast=cast_time(BOLT))

    sim.run(rotation)
    return sim
