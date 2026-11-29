"""Rune of the Shattered Sun (31), ranged spell damage, AoE (its rework: .agents/plans/rune-rework/
31_ShatteredSun.md): src/runes.cpp Embed (:5164), Fracture (:5211), Collapse (:5344), SunSpell (:5407); constants
at runes.cpp:1414-1452; spell_titan_rune_shattered_sun (Fireball, Frostbolt, Ice Lance, Chain Lightning, Frostfire
Bolt). Frostfire Collapse's collapse is 15% stronger too; Chain Reaction's lone strike also in a pack when no shard
is near.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60). Level 60.

The kit (with and without the rune): Fireball (25306), Frostbolt (25304), Ice Lance (30455). Without the rune:
Fireball (the stronger filler); there is no area spell in this kit, as today.

The rune (its rework's numbers):
- Fireball embeds a Sunshard in its target (10 sec); up to 5 enemies hold one (was 2).
- Frostbolt on a shard fractures it: 90% of spell power Frostfire to the host (was 45%) and 55% to every other
  enemy within 8 yards, up to 5 (was 25% to 4 within 6); the host's core breaks (8 sec).
- Fireball on a Broken Core collapses it: 60% of spell power to the host and to up to 4 enemies within 6 yards of
  it (was 40% to the host alone), and every enemy it hits takes a Sunshard (the host's own a new one).
- Ice Lance on a Broken Core: 35% of spell power (was 20%), once a core.
The loop in a pack: Fireball (shards on all), then Frostbolts at shard hosts (each a fracture), Fireball on a
Broken Core (collapse: shards on all again); the number of Frostbolts between Fireballs picked by trial (1-5). Alone:
Fireball, Ice Lance, Frostbolt (or without the Ice Lance), by trial.

Approximations: 5 enemies clumped within 6 yards (every splash reaches all); a cone 2, a lance line 1; Moonfire /
Flame Shock / Chain Lightning / Frostfire Bolt cast when their option needs them, at their level 60 ranks.
"""

import data as D
from runes._batch_d_caster import RuneDot, best_of, core, power, rune

RUNE, NAME, ROLE, PROFILE = 31, 'Shattered Sun', 'damage', 'healer'
SLOTS = [
    ['Twin Suns', 'Orbiting Sun', 'Solar Anchor', 'Lunar Shard', 'Storm Shard'],
    ['Splinterstorm', 'Solar Lance', 'Scalding Ground', 'Frozen Flash', 'Flame Burst'],
    ['Implosion', 'Chain Reaction', 'Second Sunrise', 'Shattering Lance', 'Frostfire Collapse'],
]

# ---- the core (rework) ---------------------------------------------------------------------------------------
MAX_HOSTS, SUNSHARD_S, BROKEN_CORE_S = 5, 10.0, 8.0
FRACTURE_HOST, FRACTURE_SPLASH, SPLASH_TARGETS = 0.9, 0.55, 4
COLLAPSE_POWER, COLLAPSE_TARGETS, CORE_LANCE_POWER = 0.6, 4, 0.35
# ---- the options ---------------------------------------------------------------------------------------------
TWIN_ALONE = 1.25                              # Twin Suns: a fracture shards the splashed; alone the host 25% more
ORBIT_DELAY_S, ORBIT_SHARE = 2.0, 0.35         # Orbiting Sun: 2 sec later the shard strikes the host again, 35%
SOLAR_ANCHOR = 1.3
LUNAR_POWER = 0.45                             # Lunar Shard: fracture on Moonfire target, 35% SP Arcane to all hit
STORM_POWER = 0.65                           # Storm Shard: Chain Lightning embeds in all it hits; 65% SP Nature to host
SPLINTER_SHARE, PACK_CONE, SPLINTER_ALONE = 0.6, 2, 1.25
LANCE_SHARE, PACK_LANCE, LANCE_ALONE = 1.1, 1, 1.25
SCALDING_POWER, SCALDING_TICKS, SUN_TARGETS = 0.11, 4, 5
FROZEN_FLASH_EVERY_S = 6.0
FLAME_BURST_EVERY_S, FLAME_BURST_HOST = 6.0, 1.25
IMPLOSION = 1.5
CHAIN_SHARE = 0.5
SUNRISE_SHARE, SUNRISE_DELAY_S = 0.6, 1.0
SHATTERING_LANCE_POWER, SHATTERING_HASTE, SHATTERING_S, SHATTERING_TARGETS = 0.7, 0.8, 6.0, 2
FROSTFIRE_SHARE = 1.15                          # Frostfire Collapse: Frostfire Bolt fractures and collapses

FIREBALL, FROSTBOLT, ICE_LANCE = D.rank_at(133), D.rank_at(116), D.rank_at(30455)
MOONFIRE, FLAME_SHOCK, CHAIN_LIGHTNING, FROSTFIRE = D.rank_at(8921), D.rank_at(8050), D.rank_at(421), D.rank_at(44614)


def simulate(sim, picks):
    if picks is None:
        best_of(sim, ['fireball'], lambda s, strategy: play(s, picks, strategy))
        return
    if sim.target.count > 1:
        strategies = [('pack', k) for k in range(1, 6)]
    else:
        strategies = [('alone', True), ('alone', False)]
    best_of(sim, strategies, lambda s, strategy: play(s, picks, strategy))


def play(sim, picks, strategy):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    keys = ['A'] + ['T%d' % i for i in range(1, n)]
    sp = sim.p.spell_power * sim.spell_land()
    st = sim.state
    st.update(shards={}, cores={}, lanced=set(), ff_at=-99.0, fb_at=-99.0, scald=0, frosts=0, moon_until=0.0,
              shock_until={})
    shock = RuneDot(sim, 'Flame Shock', 'fire', can_crit=False)

    def has_shard(key):
        return st['shards'].get(key, -1) > sim.t + 1e-9

    def has_core(key):
        return st['cores'].get(key, -1) > sim.t + 1e-9

    def embed(key):
        live = [k for k in st['shards'] if has_shard(k) and k != key]
        st['shards'] = {k: st['shards'][k] for k in sorted(live, key=lambda k: st['shards'][k])}
        while len(st['shards']) >= MAX_HOSTS:
            st['shards'].pop(next(iter(st['shards'])))
        st['shards'][key] = sim.t + SUNSHARD_S

    def scald_tick(sim, serial, tick):
        if st['scald'] == serial:
            rune(sim, 'Scalding Ground', tick, 'fire', targets=min(SUN_TARGETS, n))

    def fracture(key, scale=1.0):
        st['shards'].pop(key, None)
        main = sp * FRACTURE_HOST * scale
        if pick(0, 'Twin Suns') and not pack:
            main *= TWIN_ALONE
        if pick(0, 'Solar Anchor'):
            main *= SOLAR_ANCHOR
        if pick(1, 'Splinterstorm') and not pack:
            main *= SPLINTER_ALONE
        if pick(1, 'Solar Lance') and not pack:
            main *= LANCE_ALONE
        if pick(1, 'Flame Burst') and st['shock_until'].get(key, -1) > sim.t:
            main *= FLAME_BURST_HOST
        rune(sim, 'Fracture', main, 'frost')
        others = [k for k in keys if k != key][:SPLASH_TARGETS]
        if others:
            rune(sim, 'Fracture (splash)', sp * FRACTURE_SPLASH * scale, 'frost', targets=len(others))
        if pick(0, 'Twin Suns'):
            for k in others:
                if not has_shard(k) and not has_core(k):
                    embed(k)
        if pick(0, 'Orbiting Sun'):
            sim.at(ORBIT_DELAY_S, lambda s: rune(s, 'Fracture (orbiting)', main * ORBIT_SHARE, 'frost'))
        if pick(0, 'Lunar Shard') and st['moon_until'] > sim.t and key == 'A':
            rune(sim, 'Lunar Shard', sp * LUNAR_POWER, 'arcane', targets=1 + len(others), can_crit=False)
        if pick(0, 'Storm Shard') and st.get('storm_host', {}).get(key, -1) > sim.t:
            rune(sim, 'Storm Shard', sp * STORM_POWER, 'nature', can_crit=False)
        if pick(1, 'Splinterstorm') and pack:
            rune(sim, 'Fracture (splinters)', main * SPLINTER_SHARE, 'frost', targets=min(PACK_CONE, n - 1))
        if pick(1, 'Solar Lance') and pack:
            rune(sim, 'Fracture (lance)', main * LANCE_SHARE, 'frost', targets=min(PACK_LANCE, n - 1))
        if pick(1, 'Flame Burst') and sim.t - st['fb_at'] >= FLAME_BURST_EVERY_S \
                and st['shock_until'].get(key, -1) > sim.t:
            st['fb_at'] = sim.t
            for k in others:
                flame_shock_dot(k)
        st['cores'][key] = sim.t + BROKEN_CORE_S
        st['lanced'].discard(key)
        if pick(1, 'Scalding Ground'):
            st['scald'] += 1
            for i in range(1, SCALDING_TICKS + 1):
                sim.at(float(i), scald_tick, st['scald'], sp * SCALDING_POWER)

    def collapse(key, scale=1.0):
        if not has_core(key):
            return False
        st['cores'].pop(key)
        st['lanced'].discard(key)
        amount = sp * COLLAPSE_POWER * scale * (IMPLOSION if pick(2, 'Implosion') else 1.0)
        hit = [key] + [k for k in keys if k != key][:COLLAPSE_TARGETS]
        rune(sim, 'Collapse', amount, 'fire', targets=len(hit))
        if pick(2, 'Chain Reaction'):
            other = next((k for k in keys if k != key and has_shard(k)), None)
            if other:
                fracture(other, CHAIN_SHARE)
            else:
                rune(sim, 'Collapse (chain)', sp * FRACTURE_HOST * CHAIN_SHARE, 'frost')
        if pick(2, 'Second Sunrise'):
            again = amount * SUNRISE_SHARE
            sim.at(SUNRISE_DELAY_S, lambda s: rune(s, 'Collapse (Second Sunrise)', again, 'fire', targets=len(hit)))
        for k in hit:
            embed(k)
        return True

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def fireball(key):
        def land(sim):
            core(sim, 'Fireball', power(sim, D.effect(FIREBALL, 0), D.coefficient(FIREBALL)), 'fire')
            tick = D.effect(FIREBALL, 1) * sim.spell_land()
            for i in range(1, 5):
                sim.at(2.0 * i, lambda s: core(s, 'Fireball', tick, 'fire', kind='dot'))
            if rune_on and not collapse(key):
                embed(key)
        return land

    def frostfire(key):
        def land(sim):
            core(sim, 'Frostfire Bolt', power(sim, D.effect(FROSTFIRE, 1), D.coefficient(FROSTFIRE)), 'frost')
            if has_core(key):
                collapse(key, FROSTFIRE_SHARE)
            elif has_shard(key):
                fracture(key, FROSTFIRE_SHARE)
            else:
                embed(key)
        return land

    def frostbolt(key):
        def land(sim):
            core(sim, 'Frostbolt', power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT)), 'frost')
            if rune_on and has_shard(key):
                fracture(key)
        return land

    def ice_lance(key):
        def land(sim):
            core(sim, 'Ice Lance', power(sim, D.effect(ICE_LANCE, 0), D.coefficient(ICE_LANCE)), 'frost')
            if has_core(key) and key not in st['lanced']:
                st['lanced'].add(key)
                shattering = pick(2, 'Shattering Lance')
                rune(sim, 'Core Lance', sp * (SHATTERING_LANCE_POWER if shattering else CORE_LANCE_POWER), 'frost',
                     can_crit=False)
                if shattering and pack:
                    rune(sim, 'Core Lance (shards)', sp * SHATTERING_LANCE_POWER, 'frost', can_crit=False,
                         targets=min(SHATTERING_TARGETS, n - 1))
                if shattering:
                    sim.apply('Shattering Lance', SHATTERING_S)
            if pick(1, 'Frozen Flash') and sim.t - st['ff_at'] >= FROZEN_FLASH_EVERY_S and has_shard(key):
                st['ff_at'] = sim.t
                fracture(key)
        return land

    def moonfire(sim):
        core(sim, 'Moonfire', power(sim, D.effect(MOONFIRE, 1), D.coefficient(MOONFIRE)), 'arcane')
        tick = power(sim, D.effect(MOONFIRE, 0), D.coefficient(MOONFIRE, 'dot')) * sim.spell_land()
        for i in range(1, 5):
            sim.at(3.0 * i, lambda s: core(s, 'Moonfire', tick, 'arcane', kind='dot'))
        st['moon_until'] = sim.t + D.duration(MOONFIRE)

    def flame_shock_dot(key):
        tick = power(sim, D.effect(FLAME_SHOCK, 1), D.coefficient(FLAME_SHOCK, 'dot')) * sim.spell_land()
        st['shock_until'][key] = sim.t + D.duration(FLAME_SHOCK)
        for i in range(1, 7):
            sim.at(3.0 * i, lambda s: core(s, 'Flame Shock', tick, 'fire', kind='dot'))

    def flame_shock(sim):
        core(sim, 'Flame Shock', power(sim, D.effect(FLAME_SHOCK, 0), D.coefficient(FLAME_SHOCK)), 'fire')
        flame_shock_dot('A')

    def chain_lightning(sim):
        base = power(sim, D.effect(CHAIN_LIGHTNING, 0), D.coefficient(CHAIN_LIGHTNING))
        hosts = keys[:3]
        for i, k in enumerate(hosts):
            core(sim, 'Chain Lightning', base * 0.7 ** i, 'nature')
            if not has_core(k):
                embed(k)
            st.setdefault('storm_host', {})[k] = sim.t + SUNSHARD_S

    def fireball_cast():
        cast = D.cast_time(FIREBALL)
        if sim.aura('Shattering Lance'):
            cast *= SHATTERING_HASTE
            sim.remove('Shattering Lance')
        return cast

    def cast_fireball(key):
        if pick(2, 'Frostfire Collapse'):
            return lambda: sim.use('Frostfire Bolt', frostfire(key), cast=D.cast_time(FROSTFIRE))
        return lambda: sim.use('Fireball', fireball(key), cast=fireball_cast())

    def cast_frostbolt(key):
        if pick(2, 'Frostfire Collapse'):
            return lambda: sim.use('Frostfire Bolt', frostfire(key), cast=D.cast_time(FROSTFIRE))
        return lambda: sim.use('Frostbolt', frostbolt(key), cast=D.cast_time(FROSTBOLT))

    def rotation(sim):
        if not rune_on:
            return lambda: sim.use('Fireball', fireball('A'), cast=fireball_cast())
        # option upkeep
        if pick(0, 'Lunar Shard') and st['moon_until'] <= sim.t + 1.0:
            return lambda: sim.use('Moonfire', moonfire)
        if pick(1, 'Flame Burst') and st['shock_until'].get('A', -1) <= sim.t and sim.ready('Flame Shock'):
            return lambda: sim.use('Flame Shock', flame_shock, cooldown=D.cooldown(FLAME_SHOCK))
        if pick(0, 'Storm Shard') and sim.ready('Chain Lightning') and not any(has_shard(k) for k in keys):
            return lambda: sim.use('Chain Lightning', chain_lightning, cast=D.cast_time(CHAIN_LIGHTNING),
                                   cooldown=D.cooldown(CHAIN_LIGHTNING))
        kind, arg = strategy
        if kind == 'alone':
            if arg and has_core('A') and 'A' not in st['lanced']:
                return lambda: sim.use('Ice Lance', ice_lance('A'))
            if pick(1, 'Frozen Flash') and sim.t - st['ff_at'] >= FROZEN_FLASH_EVERY_S and has_shard('A'):
                return lambda: sim.use('Ice Lance', ice_lance('A'))
            if has_core('A'):
                return cast_fireball('A')
            if has_shard('A'):
                return cast_frostbolt('A')
            return cast_fireball('A')
        # pack: Frostbolts at shard hosts (up to arg between collapses), then a collapse
        if pick(1, 'Frozen Flash') and sim.t - st['ff_at'] >= FROZEN_FLASH_EVERY_S:
            host = next((k for k in keys if has_shard(k)), None)
            if host:
                return lambda: sim.use('Ice Lance', ice_lance(host))
        if pick(2, 'Shattering Lance'):
            core_host = next((k for k in keys if has_core(k) and k not in st['lanced']), None)
            if core_host and not sim.aura('Shattering Lance'):
                return lambda: sim.use('Ice Lance', ice_lance(core_host))
        host = next((k for k in keys if has_shard(k) and not has_core(k)), None)
        cored = next((k for k in keys if has_core(k)), None)
        if host and (st['frosts'] < arg or not cored):
            st['frosts'] += 1
            return cast_frostbolt(host)
        st['frosts'] = 0
        return cast_fireball(cored or 'A')

    sim.run(rotation)
