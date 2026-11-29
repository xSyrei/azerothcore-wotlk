"""Rune of the Shattered Sun (31), ranged spell damage: src/runes.cpp Embed (:5097), Fracture (:5139), SunFrost
(:5229), Collapse (:5242), SunSpell (:5300), SunTick (:5347, Scalding Ground); constants at runes.cpp:1397-1436;
spell_titan_rune_shattered_sun (:12409, AfterHit of the Hero's own Fireball, Frostbolt and Ice Lance, never a
triggered one).

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60): the right shape for a caster. Level 60.

The kit (the same with and without the rune): the rune's abilities (Fireball 25306, Frostbolt 25304: runes.cpp:2040)
and Ice Lance (30455), which its options name (:2244); no other spell (Living Bomb or Flamestrike would be another
Hero's build, and would bury the rune in a pack). Without the rune: Fireball, the stronger of the two fillers. With
it the loop on the target: Fireball embeds a Sunshard (10 sec, 2 hosts), Frostbolt fractures it (45% of spell power
to the host, 25% to up to 4 within 6 yards, and the host's Broken Core, 8 sec), Ice Lance on the Core strikes for
20% (once a Core), the next Fireball collapses it for 40% and embeds a new shard. SunPower (:5079) is the Hero's
Fire/Frost spell power with their damage bonuses (none on the sheet).

Ice Lance is a Burning Crusade spell (66): a Hero learns its first rank at 46 (wildcard.cpp:840-848 Reachable:
61-80 to 41-59), the rank used here. Rune power doubles Fracture (90953), Collapse (90955) and the Core hit (93268);
the core spells take rune_power.cpp's 1.3.
The Core hit, Lunar and Storm Shard cannot crit (patch_runes.py:2869-2872); Fracture and Collapse can.

Approximations and findings:
- Pack: 5 enemies clumped within 6 yards of the host: the default splash finds all 4 others; Splinterstorm's
  12 yard cone (90 degrees) away from the Hero 2 of them (and it replaces the splash: worse in a pack, :5160-5182);
  Solar Lance's line behind the host 1; Scalding Ground (3 ticks: its timer resets at each tick, :5376) and Second
  Sunrise reach all they may.
- Chain Reaction (pack only): the player keeps a second shard on a neighbour (a Fireball there) for the collapse to
  fracture at half; Orbiting Sun (:5192-5195) strikes the Hero's target only when the fractured host is another
  enemy, which happens only with that chained fracture.
- Frozen Flash: Ice Lance fractures (8 sec apart), so with it the loop casts Ice Lance in place of Frostbolt then.
- Not modelled (no such spell in the kit, or nothing for damage): Lunar Shard (Moonfire), Storm Shard (Lightning
  Bolt), Flame Burst (Flame Shock), Icy Shelter (an absorb, in Ice Barrier). Solar Anchor's reach (a Frostbolt on a
  neighbour) is not used: only its 20%.
- A stale comment, not a bug in play: runes.cpp:1406-1407 calls the shares "of the Hero's Frostfire power"; SunPower
  (:5079-5082) is Fire/Frost spell power with Fireball's rank as its floor (Frostfire Bolt plays no part).
"""

import data as D
from runes._batch_d_caster import core, power, rune

RUNE, NAME, ROLE, PROFILE = 31, 'Shattered Sun', 'damage', 'healer'
SLOTS = [
    ['Twin Suns', 'Orbiting Sun', 'Solar Anchor', 'Lunar Shard', 'Storm Shard'],
    ['Splinterstorm', 'Solar Lance', 'Scalding Ground', 'Frozen Flash', 'Flame Burst'],
    ['Implosion', 'Chain Reaction', 'Second Sunrise', 'Shattering Lance', 'Icy Shelter'],
]

# runes.cpp:1405-1436
SHARD_HOSTS, TWIN_HOSTS, FRACTURE_TARGETS = 2, 3, 4
SUNSHARD_S, BROKEN_CORE_S = 10.0, 8.0
FRACTURE_HOST, FRACTURE_SPLASH, COLLAPSE_POWER, CORE_LANCE_POWER = 0.45, 0.25, 0.4, 0.2
TWIN_SUNS, ORBITING_SHARE, SOLAR_ANCHOR = 1.15, 0.4, 1.2
SPLINTER_SHARE, SOLAR_LANCE_SHARE, SCALDING_POWER = 0.5, 0.6, 0.1
IMPLOSION, CHAIN_SHARE, SUNRISE_SHARE, SHATTERING_LANCE_POWER = 1.5, 0.5, 0.5, 0.35
SUNRISE_TARGETS, SUN_TARGETS, SCALDING_TICKS = 2, 5, 3
SUNRISE_DELAY_S, FROZEN_FLASH_EVERY_S = 1.0, 8.0
SHATTERING_HASTE, SHATTERING_S = 0.85, 6.0                 # 93269: cast time -15%, 6 sec (Spell.dbc)
# Pack geometry (docstring).
PACK_CONE, PACK_LANCE = 2, 1

FIREBALL, FROSTBOLT, ICE_LANCE = D.rank_at(133), D.rank_at(116), D.rank_at(30455)


def simulate(sim, picks):
    rune_on = picks is not None
    pick = (lambda slot, name: rune_on and SLOTS[slot][picks[slot]] == name)
    n = sim.target.count
    pack = n > 1
    # SunPower (no damage bonuses on the sheet), times the land chance of the spell whose AfterHit it comes from (a
    # miss runs no script): the shards and Cores are placed as if it landed, their damage takes its chance.
    sp = sim.p.spell_power * sim.spell_land()
    st = sim.state
    st.update(shards={}, cores={}, lanced=set(), ff_at=-99.0, scald=0)

    # ---- the rune ---------------------------------------------------------------------------------------------
    def most_hosts():
        return TWIN_HOSTS if pick(0, 'Twin Suns') else SHARD_HOSTS

    def has_shard(key):
        return st['shards'].get(key, -1) > sim.t + 1e-9

    def has_core(key):
        return st['cores'].get(key, -1) > sim.t + 1e-9

    def embed(key):
        st['shards'].pop(key, None)
        live = sorted((k for k in st['shards'] if has_shard(k)), key=lambda k: st['shards'][k])
        st['shards'] = {k: st['shards'][k] for k in live}
        while len(st['shards']) >= most_hosts():
            st['shards'].pop(next(iter(st['shards'])))
        st['shards'][key] = sim.t + SUNSHARD_S

    def scald_tick(sim, serial, tick):
        if st['scald'] == serial:
            rune(sim, 'Scalding Ground', tick, 'fire', targets=min(SUN_TARGETS, n))

    def fracture(key, scale, selected='A'):
        st['shards'].pop(key, None)
        main = sp * FRACTURE_HOST * scale
        if pick(0, 'Twin Suns'):
            main *= TWIN_SUNS
        if pick(0, 'Solar Anchor'):
            main *= SOLAR_ANCHOR
        rune(sim, 'Fracture', main, 'frost')
        if pick(1, 'Splinterstorm'):
            if pack:
                rune(sim, 'Fracture (splinters)', main * SPLINTER_SHARE, 'frost', targets=min(PACK_CONE, n - 1))
        elif pack:
            rune(sim, 'Fracture (splash)', sp * FRACTURE_SPLASH * scale, 'frost',
                 targets=min(FRACTURE_TARGETS, n - 1))
        if pick(1, 'Solar Lance') and pack:
            rune(sim, 'Fracture (lance)', main * SOLAR_LANCE_SHARE, 'frost', targets=min(PACK_LANCE, n - 1))
        if pick(0, 'Orbiting Sun') and key != selected:
            rune(sim, 'Fracture (orbiting)', main * ORBITING_SHARE, 'frost')
        st['cores'][key] = sim.t + BROKEN_CORE_S
        st['lanced'].discard(key)
        if pick(1, 'Scalding Ground'):
            st['scald'] += 1
            for i in range(1, SCALDING_TICKS + 1):
                sim.at(float(i), scald_tick, st['scald'], sp * SCALDING_POWER)

    def collapse(key):
        if not has_core(key):
            return
        st['cores'].pop(key)
        st['lanced'].discard(key)
        amount = sp * COLLAPSE_POWER * (IMPLOSION if pick(2, 'Implosion') else 1.0)
        rune(sim, 'Collapse', amount, 'fire')
        if pick(2, 'Chain Reaction') and pack:
            other = next((k for k in st['shards'] if k != key and has_shard(k)), None)
            if other:
                fracture(other, CHAIN_SHARE)
        if pick(2, 'Second Sunrise'):
            again = amount * SUNRISE_SHARE
            sim.at(SUNRISE_DELAY_S, lambda s: rune(s, 'Collapse (Second Sunrise)', again, 'fire',
                                                   targets=1 + min(SUNRISE_TARGETS, n - 1)))

    # ---- the Hero's spells -------------------------------------------------------------------------------------
    def fireball(key):
        def land(sim):
            core(sim, 'Fireball', power(sim, D.effect(FIREBALL, 0), D.coefficient(FIREBALL)), 'fire')
            tick = D.effect(FIREBALL, 1) * sim.spell_land()
            for i in range(1, 5):
                sim.at(2.0 * i, lambda s: core(s, 'Fireball', tick, 'fire', kind='dot'))
            if rune_on:
                collapse(key)
                embed(key)
        return land

    def frostbolt(key):
        def land(sim):
            core(sim, 'Frostbolt', power(sim, D.effect(FROSTBOLT, 1), D.coefficient(FROSTBOLT)), 'frost')
            if rune_on and has_shard(key):
                fracture(key, 1.0)
        return land

    def ice_lance(key):
        def land(sim):
            core(sim, 'Ice Lance', power(sim, D.effect(ICE_LANCE, 0), D.coefficient(ICE_LANCE)), 'frost')
            if not rune_on:
                return
            if has_core(key) and key not in st['lanced']:
                st['lanced'].add(key)
                shattering = pick(2, 'Shattering Lance')
                rune(sim, 'Core Lance', sp * (SHATTERING_LANCE_POWER if shattering else CORE_LANCE_POWER), 'frost',
                     can_crit=False)
                if shattering:
                    sim.apply('Shattering Lance', SHATTERING_S)
            if pick(1, 'Frozen Flash') and sim.t - st['ff_at'] >= FROZEN_FLASH_EVERY_S and has_shard(key):
                st['ff_at'] = sim.t
                fracture(key, 1.0)
        return land

    def fireball_cast():
        cast = D.cast_time(FIREBALL)
        if sim.aura('Shattering Lance'):
            cast *= SHATTERING_HASTE
            sim.remove('Shattering Lance')
        return cast

    def rotation(sim):
        if rune_on:
            if has_core('A') and 'A' not in st['lanced']:
                return lambda: sim.use('Ice Lance', ice_lance('A'))
            if pick(1, 'Frozen Flash') and sim.t - st['ff_at'] >= FROZEN_FLASH_EVERY_S and has_shard('A'):
                return lambda: sim.use('Ice Lance', ice_lance('A'))
            # Chain Reaction: a shard kept on a neighbour, placed while A's Core waits for its collapse.
            if pick(2, 'Chain Reaction') and pack and has_core('A') and not has_shard('B'):
                return lambda: sim.use('Fireball', fireball('B'), cast=fireball_cast())
            if has_core('A'):
                return lambda: sim.use('Fireball', fireball('A'), cast=fireball_cast())
            if has_shard('A'):
                return lambda: sim.use('Frostbolt', frostbolt('A'), cast=D.cast_time(FROSTBOLT))
        return lambda: sim.use('Fireball', fireball('A'), cast=fireball_cast())

    sim.run(rotation)
