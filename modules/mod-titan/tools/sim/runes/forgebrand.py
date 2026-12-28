"""Rune of the Forgebrand (93), damage, new on 2026-12-25 (shaman-runes, drafts/new-melee.md): the fire melee of the
Shaman pair (the Stormreaver the lightning one). Three choices a slot (1 the pack, 2 one enemy, 3 how it plays).
src/runes.cpp's Forgebrand section: ForgeBrand, ForgeBurst, MoltenWound, ForgeFireTick, ForgeHotHand and their scripts
(the numbers here are the server's, by the same names).

The melee sheet (a two-hander) plays the Stormreaver's Enhancement kit: Stormstrike on cooldown, Lava Lash, Flame
Shock kept up and Earth Shock otherwise (the shocks share 6 sec), auto attacks. Lava Lash (60103) takes any weapon
(hero_resources.cpp): with no off-hand weapon it strikes with the main hand, 100% of weapon damage as Fire.

The rune:
- Brands: each melee swing that lands brands its target (1 Brand, BRAND_MOST at most, BRAND_S sec, renewed by each);
  Flame Shock brands its target with FLAME_SHOCK_BRANDS.
- Forge Burst: Lava Lash on a branded enemy strikes every Brand: BURST_AP of attack power a Brand, as Fire. The sparks
  leap to every other enemy within 8 yards: each takes SPARK_SHARE of that, its own Brands burst with it (BURST_AP
  each, spent), then it gains SPARK_BRANDS Brand.
- Molten Wound: a burst of BRAND_MOST also burns the target for WOUND_AP of attack power over WOUND_S sec (what is left
  of the last one kept, up to twice a fresh one: runes.cpp AddDot).

The rotation lashes when Lava Lash is ready and the target holds at least T Brands; T is the best of 1 to the most a
target can hold for each build and scenario (a good player waits for 5 on one enemy, lashes sooner in a pack to throw
more sparks): simulate tries each and plays the best.

Tuned on the control sheets untuned (2026-12-25), from the draft: the sparks give 1 Brand (draft 2) and each spark
bursts that enemy's own Brands (added: else the Brands the sparks and Searing Shock give did nothing where the Hero hits
one enemy); Wildfire Sparks 12 yards and 2 Brands (draft: the full burst and 3, +15% over the slot); the wound 200%
(draft 100%: single target 3.2K); White-Hot 40% a Brand and 50% more at 5 (draft 20% and 50%; 25% until the plan's
re-solve); Tempered Steel's wound two and a half times as strong (twice until the re-solve); Quench 20% a Brand (draft
10%: Lava Lash itself is 5% of the damage; 60% until the re-solve, which amplifies Lava Lash; 50% until the balance
pass of 2026-12-28, Lava Lash 70% of its best build on one enemy); Hot Hand strikes a Brand
more (the draft's resets alone did nothing: Brands, not Lava Lash's cooldown, set the pace); Storm and Forge's Nature
spells only (with Stormstrike, +14% over the slot).

Approximations:
- Expected values: a swing that lands brands its share (0.95 of a Brand), so a stack is a fraction; Hot Hand's resets
  come when the chance the swings built reaches one.
- The pack stands clumped before the Hero: every spark, Searing Shock and Forge Fire reaches all 5. The Hero hits one
  enemy all fight; the four others share one stack count (they are branded alike).
- Lava Lash's miss (5%) scales its burst's damage, but the Brands are spent either way.
- Storm and Forge brands from Earth Shock (the kit casts no other Nature spell); its once a second never binds.
- Windfury and Flametongue weapons are not modelled (Windfury's extra swings would brand more); the players' 1.3x
  (rune_power.cpp) is in the engine; Forge Burst, the wound and the ground are rune power's (2x).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 93, 'Forgebrand', 'damage', 'dixecups'
SLOTS = [
    ['Wildfire Sparks', 'Forge Fire', 'Searing Shock'],
    ['White-Hot', 'Tempered Steel', 'Quench'],
    ['Hot Hand', 'Slow Forge', 'Storm and Forge'],
]

# The core (runes.cpp BRAND_MOST, BRAND_MS, FLAME_SHOCK_BRANDS, BURST_AP, SPARK_SHARE, SPARK_BRANDS, WOUND_AP,
# WOUND_MS).
BRAND_MOST, BRAND_S, FLAME_SHOCK_BRANDS = 5, 15.0, 2
BURST_AP, SPARK_SHARE, SPARK_BRANDS = 0.3, 0.5, 1
WOUND_AP, WOUND_S = 2.0, 6.0
# Slot 1, the pack: Wildfire Sparks (the sparks leap 12 yards, all in reach here, and give WILDFIRE_BRANDS); Forge Fire
# (a burst of 5 lays FORGE_FIRE_S sec of burning ground, FORGE_FIRE_AP of attack power a second to every enemy within 8
# yards); Searing Shock (Flame Shock brands every other enemy within 8 yards of its target with SEARING_BRANDS, its
# target SEARING_TARGET_BRANDS).
WILDFIRE_BRANDS = 2
FORGE_FIRE_S, FORGE_FIRE_AP = 6.0, 0.15
SEARING_BRANDS, SEARING_TARGET_BRANDS = 2, 3
# Slot 2, one enemy: White-Hot (every burst leaves a Molten Wound of WHITE_HOT_AP a Brand, a burst of the most
# WHITE_HOT_FULL as much); Tempered Steel (Brands up to TEMPERED_MOST, the wound needs that many and burns
# TEMPERED_WOUND as much); Quench (Lava Lash QUENCH_STEP more for each Brand it strikes).
# The plan's re-solve (2026-12-25) amplifies Lava Lash: Quench (0.6) ran 13% over White-Hot (1.25) and Tempered (2.0).
WHITE_HOT_AP, WHITE_HOT_FULL = 0.4, 1.5
TEMPERED_MOST, TEMPERED_WOUND = 7, 2.5
QUENCH_STEP = 0.2
# Slot 3, how it plays: Hot Hand (Lava Lash strikes HOT_HAND_EXTRA Brand more than its target wears; a swing at a
# branded enemy HOT_HAND_CHANCE to finish Lava Lash's cooldown, HOT_HAND_EVERY sec apart); Slow Forge (Brands
# SLOW_FORGE_S sec, a burst only at 5, SLOW_FORGE_MORE as strong); Storm and Forge (the Hero's Nature spells and the
# Stormreaver's Discharges brand their target, once a second an enemy).
HOT_HAND_CHANCE, HOT_HAND_EVERY, HOT_HAND_EXTRA = 0.10, 1.5, 1
SLOW_FORGE_S, SLOW_FORGE_MORE = 30.0, 1.5
STORMSTRIKE_DEBUFF = 0.2                                        # 17364 effect 0

STORMSTRIKE = D.rank_at(17364)
FLAME_SHOCK, EARTH_SHOCK = D.rank_at(8050), D.rank_at(8042)
LAVA_LASH = D.rank_at(60103)


def simulate(sim, picks):
    if picks is None:
        return play(sim, None, 0)
    chosen = {SLOTS[slot][choice] for slot, choice in enumerate(picks)}
    most = TEMPERED_MOST if 'Tempered Steel' in chosen else BRAND_MOST
    best, best_t = -1.0, most
    for threshold in range(1, most + 1):
        trial = Sim(sim.p, sim.target, sim.duration)
        trial.kit_sources, trial.rune_scale = sim.kit_sources, sim.rune_scale
        trial.amplify, trial.kit_bonus = sim.amplify, sim.kit_bonus
        play(trial, picks, threshold)
        total = sum(trial.damage.values())
        if total > best + 1e-6:
            best, best_t = total, threshold
    sim.state['threshold'] = best_t
    return play(sim, picks, best_t)


def play(sim, picks, threshold):
    rune = picks is not None
    chosen = {SLOTS[slot][choice] for slot, choice in enumerate(picks)} if rune else set()
    pick = (lambda name: name in chosen)
    p, n = sim.p, sim.target.count
    sp, ap = p.spell_power, p.attack_power
    st = sim.state
    most = TEMPERED_MOST if pick('Tempered Steel') else BRAND_MOST
    brand_s = SLOW_FORGE_S if pick('Slow Forge') else BRAND_S
    st.update(brands=0.0, brands_until=-1.0, others=0.0, others_until=-1.0, ss_debuff=-99.0, fs_until=-1.0,
              hot_acc=0.0, hot_at=-99.0, wound_gen=0, wound_pool=0.0, wound_ticks=0)

    def rune_hit(source, amount, targets=1, crit=True, kind='spell'):
        """A rune strike (always hits)."""
        return sim.hit(source, amount, 'fire', kind, targets=targets, landed=1.0, rune=True, can_crit=crit)

    # ---- Brands (ForgeBrand) ------------------------------------------------------------------------------------
    def brand(sim, count=1.0):
        if sim.t > st['brands_until']:
            st['brands'] = 0.0
        st['brands'] = min(float(most), st['brands'] + count)
        st['brands_until'] = sim.t + brand_s

    def brand_others(sim, count):
        if n < 2:
            return
        if sim.t > st['others_until']:
            st['others'] = 0.0
        st['others'] = min(float(most), st['others'] + count)
        st['others_until'] = sim.t + brand_s

    # ---- Molten Wound (MoltenWound: AddDot keeps what is left, up to twice a fresh one) --------------------------
    def wound(sim, fresh):
        left = st['wound_pool'] * st['wound_ticks'] if st['wound_ticks'] else 0.0
        total = min(left + fresh, 2.0 * fresh)
        ticks = int(WOUND_S)
        st['wound_gen'] += 1
        st['wound_pool'], st['wound_ticks'] = total / ticks, ticks
        gen = st['wound_gen']
        for i in range(1, ticks + 1):
            sim.at(float(i), lambda s, g=gen: wound_tick(s, g))

    def wound_tick(sim, gen):
        if gen != st['wound_gen'] or not st['wound_ticks']:
            return                                              # renewed: the new one ticks
        st['wound_ticks'] -= 1
        rune_hit('Molten Wound', st['wound_pool'], kind='dot')

    # ---- Forge Fire's ground (ForgeFireTick) ---------------------------------------------------------------------
    def forge_fire(sim):
        for i in range(1, int(FORGE_FIRE_S) + 1):
            sim.at(float(i), lambda s: rune_hit('Forge Fire', ap * FORGE_FIRE_AP, targets=n, kind='dot'))

    # ---- Forge Burst (ForgeBurst) --------------------------------------------------------------------------------
    def forge_burst(sim, landed):
        """Lava Lash on a branded target: the burst, the sparks, the wound; returns the Brands it struck (Quench)."""
        if sim.t > st['brands_until']:
            st['brands'] = 0.0
        struck = st['brands']
        if struck <= 0.0:
            return 0.0
        if pick('Hot Hand'):
            struck = min(float(most), struck + HOT_HAND_EXTRA)       # a Brand of heat struck with them
        full = struck >= most - 1e-6
        if pick('Slow Forge') and not full:
            return 0.0                                          # under 5: no burst, the Brands kept
        more = SLOW_FORGE_MORE if pick('Slow Forge') else 1.0
        st['brands'] = 0.0
        burst = ap * BURST_AP * struck * more
        rune_hit('Forge Burst', burst * landed)
        if n > 1:
            own = st['others'] if sim.t <= st['others_until'] else 0.0
            rune_hit('Forge Burst', (burst * SPARK_SHARE + ap * BURST_AP * own * more) * landed, targets=n - 1)
            st['others'] = 0.0
            brand_others(sim, WILDFIRE_BRANDS if pick('Wildfire Sparks') else SPARK_BRANDS)
        if pick('White-Hot'):
            wound(sim, ap * WHITE_HOT_AP * struck * (WHITE_HOT_FULL if full else 1.0) * landed)
        elif full:
            wound(sim, ap * WOUND_AP * (TEMPERED_WOUND if pick('Tempered Steel') else 1.0) * landed)
        if full and pick('Forge Fire'):
            forge_fire(sim)
        return struck

    # ---- autos --------------------------------------------------------------------------------------------------
    def swing(sim):
        landed = sim.melee_land(False)
        sim.hit('Auto attack', sim.weapon(), 'physical', 'auto')
        if rune:
            if pick('Hot Hand') and st['brands'] > 0.0 and sim.t <= st['brands_until'] \
                    and not sim.ready('Lava Lash'):
                st['hot_acc'] += HOT_HAND_CHANCE * landed
                if st['hot_acc'] >= 1.0 and sim.t - st['hot_at'] >= HOT_HAND_EVERY - 1e-9:
                    st['hot_acc'] -= 1.0
                    st['hot_at'] = sim.t
                    sim.cooldowns['Lava Lash'] = sim.t
            brand(sim, landed)
        sim.at(p.weapon[2] / (1.0 + p.haste), swing)

    # ---- the kit --------------------------------------------------------------------------------------------------
    def stormstrike(sim):
        st['ss_debuff'] = sim.t
        sim.hit('Stormstrike', sim.weapon() + D.effect(32175, 0), 'physical', 'melee')

    def lava_lash(sim):
        landed = sim.melee_land(True)
        struck = forge_burst(sim, landed) if rune else 0.0
        quench = 1.0 + QUENCH_STEP * struck if pick('Quench') else 1.0
        sim.hit('Lava Lash', sim.weapon() * D.effect(LAVA_LASH, 0) / 100.0 * quench, 'fire', 'melee')

    fs_ticks = int(D.duration(FLAME_SHOCK) * 1000 // D.amplitude(FLAME_SHOCK, 1))
    fs_tick = D.effect(FLAME_SHOCK, 1) + D.coefficient(FLAME_SHOCK, 'dot') * sp

    def flame_shock(sim):
        sim.hit('Flame Shock', D.effect(FLAME_SHOCK, 0) + D.coefficient(FLAME_SHOCK) * sp, 'fire', 'spell')
        st['fs_until'] = sim.t + D.duration(FLAME_SHOCK)
        until = st['fs_until']
        period = D.amplitude(FLAME_SHOCK, 1) / 1000.0
        for i in range(1, fs_ticks + 1):
            sim.at(period * i, lambda s: fs_tick_land(s, until))
        if rune:
            landed = sim.spell_land()
            brand(sim, (SEARING_TARGET_BRANDS if pick('Searing Shock') else FLAME_SHOCK_BRANDS) * landed)
            if pick('Searing Shock'):
                brand_others(sim, SEARING_BRANDS * landed)

    def fs_tick_land(sim, until):
        if abs(until - st['fs_until']) > 1e-6:
            return                                              # refreshed: the new one ticks
        sim.hit('Flame Shock', fs_tick, 'fire', 'dot')

    def earth_shock(sim):
        debuff = 1.0 + STORMSTRIKE_DEBUFF if sim.t - st['ss_debuff'] < D.duration(STORMSTRIKE) else 1.0
        sim.hit('Earth Shock', (D.effect(EARTH_SHOCK, 1) + D.coefficient(EARTH_SHOCK) * sp) * debuff, 'nature',
                'spell')
        if pick('Storm and Forge'):
            brand(sim, sim.spell_land())

    sim.at(0.0, swing)
    ss_cd, ll_cd, shock_cd = D.cooldown(STORMSTRIKE), D.cooldown(LAVA_LASH), D.cooldown(EARTH_SHOCK)

    def lash_now(sim):
        if not sim.ready('Lava Lash'):
            return False
        if not rune:
            return True
        held = st['brands'] if sim.t <= st['brands_until'] else 0.0
        return held >= min(threshold, most) - 1e-6

    def rotation(sim):
        if lash_now(sim):
            return lambda: sim.use('Lava Lash', lava_lash, cooldown=ll_cd)
        if sim.ready('Stormstrike'):
            return lambda: sim.use('Stormstrike', stormstrike, cooldown=ss_cd)
        if sim.ready('Shock'):
            if st['fs_until'] - sim.t < 1.5:
                return lambda: sim.use('Flame Shock', flame_shock, cooldown=0) or sim.start_cooldown('Shock', shock_cd)
            return lambda: sim.use('Earth Shock', earth_shock) or sim.start_cooldown('Shock', shock_cd)
        return None

    sim.run(rotation)
