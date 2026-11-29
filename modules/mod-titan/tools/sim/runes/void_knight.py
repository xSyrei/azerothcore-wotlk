"""Rune of the Void Knight (83), new rune (.agents/plans/rune-rework/83_VoidKnight.md): a melee Priest, Shadow made
into a blade; single target. src/runes.cpp: the Void Knight's section (KnightSwing, KnightSpell, VoidRend; constants
by the KnightModifier enum).

Profile `equal` (Dixecups at the healer's budget: 1,534 attack power, 2,681 spell power, a 3.3 sec two-hander,
23.27% crit, 16% haste): the Void Knight is a hybrid, its spells read spell power and its swings attack power.

The kit (no rune): the same Hero playing Shadow from melee range: Shadow Word: Pain, Devouring Plague and Vampiric
Touch kept up, Mind Blast and Shadow Word: Death on cooldown, Mind Flay the filler (Mind Sear on a pack: rank 1,
level 75, reached at 55). Swings go on, but a cast or channel holds the next swing until it ends.
Data (data.py, the patched Spell.dbc at 60): Shadow Word: Pain 10894 (128 + 18.33% a tick, 6 of 3 sec), Vampiric
Touch 34916 (5 ticks of 3 sec, 1.5 sec cast), Devouring Plague 19280 (113 + 18% a tick, 8 of 3 sec), Mind Blast 10947
(522 + 42.86%, 1.5 sec cast, 8 sec), Shadow Word: Death 32379 (486 + 42.86%, 12 sec), Mind Flay 18807 (3 ticks of
121 + 25.7% over 3 sec), Mind Sear 48045 / 49821 (5 ticks of 190 + 28.57% over 5 sec, every enemy but its target).

The rune (the weave: swing, spell, swing, spell):
- Each swing gives Void Edge (one, renewed): the next Shadow spell (Mind Blast, Shadow Word: Pain, Devouring Plague,
  Vampiric Touch, Shadow Word: Death, Void Lash) is instant and strikes through the weapon: EDGE_SWING of a swing
  as Shadow (a rune strike). Each spell cast with Void Edge weaves a Weave (WEAVES at most).
- Each Shadow spell cast charges the next CHARGED swings: each also strikes for CHARGE_SP of spell power as Shadow
  (a rune strike).
- Mind Blast at 5 Weaves is Void Rend: the Weaves spent, the blade rends its target for REND_SP of spell power a
  Weave as Shadow (a melee rune strike: melee crit, doubled), and the Hero's Shadow Word: Pain spreads from it to
  every enemy within 8 yards.
- Mind Flay becomes Void Lash: instant, melee range, LASH_CD sec, Mind Flay's three ticks at once as one Shadow hit
  (the Hero's own spell: x1.3, its coefficient).
Rotation (rune): a spell only with Void Edge (one a swing): Void Rend at 5, then Shadow Word: Pain missing, Devouring
Plague missing, Vampiric Touch missing, Mind Blast, Shadow Word: Death, Void Lash. Shadow Word: Pain on a pack: by
hand where the kit does (the kit's best policy), the Rend's spread for the rune.

Approximations: expected values; every swing gives an Edge (the misses' share left out of the strikes instead);
the pack's 5 enemies within 8 yards of the target; mana not modelled; talents not modelled.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 83, 'Void Knight', 'damage', 'equal'
SLOTS = [
    ['Keen Edge', 'Twin Edge', 'Deep Charge', 'Vampiric Edge', 'Devouring Edge'],
    ['Greater Rend', 'Lingering Void', 'Void Cleave', "Death's Rend", 'Collapsing Void'],
    ['Unending Pain', 'Plague Spread', 'Unbroken Weave', 'Void Shroud', 'Tormented Wound'],
]

SWP, VT, DP = D.rank_at(589), D.rank_at(34914), D.rank_at(2944)
MIND_BLAST, SWD, MIND_FLAY = D.rank_at(8092), D.rank_at(32379), D.rank_at(15407)
SEAR_TICK = 49821
FLAY_BASE, FLAY_POWER = 121.0, 0.257

# ---- the core (tuned) ---------------------------------------------------------------------------------------
EDGE_SWING = 0.5                # of a swing, the Edge's strike through the weapon
WEAVES = 5
CHARGED, CHARGE_SP = 2, 0.30    # swings charged by a spell, each this share of spell power
REND_SP = 0.66                  # a Weave, the Rend (3.3 at 5)
REND_SPLASH = 0.15              # the Rend's tear: every other enemy within 8 yards
LASH_CD = 3.0
SPREAD = 8.0
# ---- slot 1: Edge -------------------------------------------------------------------------------------------
KEEN_SWING = 1.0
TWIN_EDGES = 2                  # Twin Edge: Void Edge holds 2, a critical swing gives both
DEEP_MORE = 1.5                 # Deep Charge: charged swings 50% more
VAMPIRIC_EVERY = 3              # Vampiric Edge: every third tick of Vampiric Touch gives a Void Edge
DEVOURING_EVERY = 2             # Devouring Edge: every second tick of Devouring Plague weaves a Weave
# ---- slot 2: Rend -------------------------------------------------------------------------------------------
GREATER_MORE = 1.3
LINGER_SHARE, LINGER_SEC = 0.4, 6.0
CLEAVE_SHARE = 0.30             # Void Cleave: the tear 30% more of the Rend (45%)
COLLAPSE_MORE, EXECUTE = 1.6, 0.35
DEATH_WEAVES = 3                # Death's Rend: Shadow Word: Death weaves 3
# ---- slot 3: Pain -------------------------------------------------------------------------------------------
UNENDING_MORE = 1.2             # Unending Pain: your Pain 20% more (the Rend renews it on all it reaches)
UNBROKEN_KEPT = 1               # Weaves the Rend leaves
SHROUD_SHARE = 0.15             # of the Rend as an absorb (survival only: not scored)
TORMENT_MORE, TORMENT_SEC = 1.6, 8.0


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(rune, count):
    if count == 1:
        return [{'pain_all': False, 'sear': False}]
    if rune:
        return [{'pain_all': False, 'sear': False}, {'pain_all': True, 'sear': False}]
    return [{'pain_all': p, 'sear': s} for p in (False, True) for s in (False, True)]


def simulate(sim, picks):
    from engine import Sim
    options = candidates(picks is not None, sim.target.count)
    best = options[0]
    if len(options) > 1:
        best = max(options, key=lambda pol: play(Sim(sim.p, sim.target, sim.duration), picks, pol).result()['dps'])
    play(sim, picks, best)


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    p = sim.p
    sp = p.spell_power
    n = sim.target.count
    enemies = list(range(n))
    dots = {}
    st = {'edge': 0, 'charged': 0, 'weaves': 0, 'cast_until': 0.0, 'torment': [-1.0] * n}
    edge_most = TWIN_EDGES if has('Twin Edge') else 1
    charged_most = CHARGED
    edge_share = KEEN_SWING if has('Keen Edge') else EDGE_SWING
    land = sim.melee_land(False)

    def rune_strike(source, amount, targets=1, melee=False):
        if amount > 0:
            sim.hit(source, amount, 'shadow', 'melee' if melee else 'spell', targets=targets, rune=True, landed=1.0)

    # ---- damage over time -------------------------------------------------------------------------------------
    def left(name, e):
        d = dots.get((name, e))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_on(name, e, tick, period, seconds, on_tick=None, rune_dot=False):
        old = dots.get((name, e))
        if old and old['until'] > sim.t + 1e-9:
            old['until'] = sim.t + seconds + (period - ((sim.t - old['start']) % period))
            old['tick'] = tick
            return
        d = {'until': sim.t + seconds, 'tick': tick, 'start': sim.t}
        dots[(name, e)] = d

        def tick_fn(s):
            if dots.get((name, e)) is not d or s.t > d['until'] + 1e-6:
                return
            if rune_dot:
                rune_strike(name, d['tick'])
            else:
                more = 1.0
                if name == 'Shadow Word: Pain':
                    if has('Unending Pain'):
                        more *= UNENDING_MORE
                    if st['torment'][e] > s.t + 1e-9:
                        more *= TORMENT_MORE
                sim.hit(name, d['tick'] * more, 'shadow', 'dot')
            if on_tick:
                on_tick(s)
            s.at(period, tick_fn)
        sim.at(period, tick_fn)

    def pain_on(e):
        dot_on('Shadow Word: Pain', e, D.effect(SWP, 0) + coef(SWP, 'dot') * sp, 3.0, D.duration(SWP))

    def vt_tick(s):
        if rune and has('Vampiric Edge'):
            st['vt_ticks'] = st.get('vt_ticks', 0) + 1
            if st['vt_ticks'] % VAMPIRIC_EVERY == 0:
                st['edge'] = min(edge_most, st['edge'] + 1)

    def vt_on(e):
        dot_on('Vampiric Touch', e, D.effect(VT, 1) + coef(VT, 'dot') * sp, 3.0, D.duration(VT), on_tick=vt_tick)

    def dp_tick(e):
        def fn(s):
            if rune and e == 0 and has('Devouring Edge'):
                st['dp_ticks'] = st.get('dp_ticks', 0) + 1
                if st['dp_ticks'] % DEVOURING_EVERY == 0:
                    st['weaves'] = min(WEAVES, st['weaves'] + 1)
        return fn

    def dp_on(e):
        dot_on('Devouring Plague', e, D.effect(DP, 0) + coef(DP, 'dot') * sp, 3.0, D.duration(DP), on_tick=dp_tick(e))

    # ---- swings -----------------------------------------------------------------------------------------------
    def swing(s):
        if st['cast_until'] > s.t + 1e-9:              # a cast or channel holds the swing
            s.at(st['cast_until'] - s.t, swing)
            return
        s.hit('Auto attack', s.weapon(), 'physical', 'auto')
        if rune:
            if st['charged']:
                st['charged'] -= 1
                more = DEEP_MORE if has('Deep Charge') else 1.0
                rune_strike('Void-charged swings', sp * CHARGE_SP * more * land)
            gained = 1
            if has('Twin Edge'):
                gained += p.melee_crit             # a crit's second Edge, expected
            st['edge'] = min(edge_most, st['edge'] + gained)
        s.at(s.hasted(p.weapon[2]), swing)
    sim.at(0.0, swing)

    # ---- the spells -------------------------------------------------------------------------------------------
    def spell(name, effect, cast=0.0, cooldown=0.0, channel=None):
        """A Shadow spell: with the rune and Void Edge, instant and through the weapon."""
        edged = rune and st['edge'] >= 1 - 1e-9
        if edged:
            st['edge'] -= 1
            cast = 0.0
            rune_strike('Void Edge', sim.weapon() * edge_share * land, melee=True)
            woven = DEATH_WEAVES if name == 'Shadow Word: Death' and has("Death's Rend") else 1
            st['weaves'] = min(WEAVES, st['weaves'] + woven)
        if rune:
            st['charged'] = max(st['charged'], charged_most)
        if channel:
            seconds, ticks, tick = channel
            st['cast_until'] = sim.t + sim.hasted(seconds)
            sim.channel(name, seconds, ticks, tick, cooldown=cooldown)
            return
        if cast:
            st['cast_until'] = sim.t + sim.hasted(cast)
        sim.use(name, effect, cast=cast, cooldown=cooldown)

    def rend(e):
        sim.counts['Void Rend'] += 1
        amount = sp * REND_SP * st['weaves']
        if has('Greater Rend'):
            amount *= GREATER_MORE
        if has('Collapsing Void') and sim.t >= sim.duration * (1 - EXECUTE):
            amount *= COLLAPSE_MORE
        st['weaves'] = UNBROKEN_KEPT if has('Unbroken Weave') else 0
        rune_strike('Void Rend', amount, melee=True)
        tear = REND_SPLASH + (CLEAVE_SHARE if has('Void Cleave') else 0.0)
        rune_strike('Void Rend (tear)', amount * tear, targets=n - 1, melee=True)
        if has('Lingering Void'):
            dot_on('Lingering Void', e, amount * LINGER_SHARE / LINGER_SEC, 1.0, LINGER_SEC, rune_dot=True)
        if has('Tormented Wound'):
            st['torment'][e] = sim.t + TORMENT_SEC
        for o in enemies:
            if o == e:
                if has('Unending Pain'):
                    pain_on(o)
                continue
            if left('Shadow Word: Pain', o) <= 0 or has('Unending Pain'):
                pain_on(o)
            if has('Plague Spread') and left('Devouring Plague', 0) > 0 and left('Devouring Plague', o) <= 0:
                dp_on(o)

    def mind_blast(s):
        sim.hit('Mind Blast', D.effect(MIND_BLAST, 0) + coef(MIND_BLAST) * sp, 'shadow', 'spell')

    def death(s):
        sim.hit('Shadow Word: Death', D.effect(SWD, 0) + coef(SWD) * sp, 'shadow', 'spell')

    flay_tick_amount = FLAY_BASE + FLAY_POWER * sp

    def lash(s):
        sim.hit('Void Lash', flay_tick_amount * 3, 'shadow', 'spell')

    def flay_tick(s):
        sim.hit('Mind Flay', flay_tick_amount, 'shadow', 'spell')

    def sear_tick(s):
        if n > 1:
            sim.hit('Mind Sear', D.effect(SEAR_TICK, 0) + coef(SEAR_TICK) * sp, 'shadow', 'spell', targets=n - 1)

    # ---- the rotation -----------------------------------------------------------------------------------------
    def kit_rotation(sim):
        if left('Vampiric Touch', 0) < sim.hasted(D.cast_time(VT)) + 0.1:
            return lambda: spell('Vampiric Touch', lambda s: vt_on(0), cast=D.cast_time(VT))
        if left('Shadow Word: Pain', 0) < 0.1:
            return lambda: spell('Shadow Word: Pain', lambda s: pain_on(0))
        if left('Devouring Plague', 0) < 0.1:
            return lambda: spell('Devouring Plague', lambda s: dp_on(0))
        if sim.ready('Mind Blast'):
            return lambda: spell('Mind Blast', mind_blast, cast=D.cast_time(MIND_BLAST),
                                 cooldown=D.cooldown(MIND_BLAST))
        if sim.ready('Shadow Word: Death'):
            return lambda: spell('Shadow Word: Death', death, cooldown=D.cooldown(SWD))
        if policy['pain_all']:
            for e in enemies[1:]:
                if left('Shadow Word: Pain', e) < 0.1:
                    return lambda e=e: spell('Shadow Word: Pain', lambda s: pain_on(e))
        if policy['sear']:
            return lambda: spell('Mind Sear', None, channel=(5.0, 5, sear_tick))
        return lambda: spell('Mind Flay', None, channel=(3.0, 3, flay_tick))

    def rune_rotation(sim):
        if st['edge'] < 1 - 1e-9:
            if left('Shadow Word: Pain', 0) < 0.1 and not policy['pain_all']:
                return lambda: spell('Shadow Word: Pain', lambda s: pain_on(0))
            return None
        if st['weaves'] >= WEAVES and sim.ready('Mind Blast'):
            def go():
                spell('Mind Blast', lambda s: (mind_blast(s), rend(0)), cooldown=D.cooldown(MIND_BLAST))
            return go
        if left('Shadow Word: Pain', 0) < 0.1:
            return lambda: spell('Shadow Word: Pain', lambda s: pain_on(0))
        if left('Devouring Plague', 0) < 0.1:
            return lambda: spell('Devouring Plague', lambda s: dp_on(0))
        if left('Vampiric Touch', 0) < 0.1:
            return lambda: spell('Vampiric Touch', lambda s: vt_on(0))
        if policy['pain_all']:
            for e in enemies[1:]:
                if left('Shadow Word: Pain', e) < 0.1:
                    return lambda e=e: spell('Shadow Word: Pain', lambda s: pain_on(e))
        if sim.ready('Mind Blast') and st['weaves'] < WEAVES - 1:
            return lambda: spell('Mind Blast', mind_blast, cooldown=D.cooldown(MIND_BLAST))
        if sim.ready('Shadow Word: Death'):
            return lambda: spell('Shadow Word: Death', death, cooldown=D.cooldown(SWD))
        if sim.ready('Void Lash'):
            return lambda: spell('Void Lash', lash, cooldown=LASH_CD)
        return None

    sim.run(rune_rotation if rune else kit_rotation)
    return sim
