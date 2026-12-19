"""Rune of the Infernal Legion (74; rune-rework/74_InfernalLegion.md): the Demonology Warlock's single-target rune.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60; TITAN_SIM_PROFILE=equal plays the same
caster numbers).

The rune (src/runes.cpp, the Infernal Legion's section; LEGION_* there):
- Each Shadow Bolt or Incinerate that hits calls a Wild Imp by its enemy for IMP_SEC (IMPS_MOST out at most: a new
  one sends the oldest home). Every IMP_EVERY sec each imp hurls a Fel Firebolt at the Hero's enemy: IMP_POWER of
  spell power as Fire damage (a rune strike).
- Soul Fire casts SOUL_FIRE_CUT sec faster for each imp out (SOUL_FIRE_CUT_MOST at most: 6 sec down to 1), and as it
  lands every imp out implodes on its enemy: IMPLODE_POWER of spell power each, IMPLODE_SPLASH of that to up to 4
  other enemies within 8 yards. The imps are gone.
- The opener: the pull's first call brings OPENER_IMPS more.

The kit (no rune): Corruption and Immolate kept up, Shadow Bolt the filler (Soul Fire's 6 sec cast is worth less a
second); in the pack it may also channel Rain of Fire. Incinerate is the filler in Shadow Bolt's place when Seared
Mark asks for it (rune or not: the same Hero).

Data (data.py, the patched Spell.dbc at 60): Shadow Bolt 25307 (510 + 85.7%, 3 sec), Soul Fire 17924 (804 + 115%,
6 sec; no Soul Shard: Emberforge's casters need no reagents), Immolate 25309 (279 + 20%; 102 + 20% a tick, 5 of 3
sec), Corruption 25311 (137 + 20% a tick, 6 of 3 sec), Incinerate (its rank at 60), Rain of Fire 11678 / 42226 (4
ticks over 8 sec, every enemy within 8 yards).

Approximations:
- Expected values; bolts land as their cast ends (no travel); the imps' bolts and the implosion land at once.
- Pack: 5 enemies within 8 yards of each other; the Hero's target is enemy 0.
- Rune power: the imps' bolts, the implosion, the Felguard's swings and Burning Legion are rune strikes (x2, crit,
  always land); the Hero's spells x1.3.
- Demonic Pact's few percent reach the Hero's own spells too (a damage done aura).
- Soul Fire is cast at 5 imps (Legion's Reach 7), or at 3 once the oldest is about to go.
- The enemy is below 35% health for the last 35% of the fight (Culling Brood).
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 74, 'The Infernal Legion', 'damage', 'healer'
SLOTS = [
    ['Twin Summons', 'Brood Call', "Legion's Reach", 'Felguard Vanguard', 'Culling Brood'],
    ['Violent Implosion', 'Wide Implosion', 'Soul Harvest', 'Rising Legion', "Felguard's Arrival"],
    ['Demonic Pact', 'Burning Legion', 'Seared Mark', 'Frenzied Imps', 'Fel Frenzy'],
]

# ---- the core -------------------------------------------------------------------------------------------------
IMP_SEC, IMPS_MOST, IMP_EVERY, IMP_POWER = 15.0, 6, 2.0, 0.11
SOUL_FIRE_CUT, SOUL_FIRE_CUT_MOST = 1.0, 5.0
IMPLODE_POWER, IMPLODE_SPLASH, IMPLODE_OTHERS = 0.55, 0.35, 4
SOUL_FIRE_AT = 5                       # the rotation's Soul Fire: 5 imps out (Legion's Reach 7), or 3 and the oldest
                                       # going within the cast
# ---- slot 1: Summoning ----------------------------------------------------------------------------------------
OPENER_IMPS = 4                        # the caster's opener: the pull's first call, 4 imps more
TWIN_CRIT = 2                          # a critical Shadow Bolt or Incinerate: 2 imps
BROOD_EVERY = 3                        # every 3rd Shadow Bolt or Incinerate: 1 more
REACH_MOST, REACH_SEC = 8, 20.0        # Legion's Reach: 8 imps, each 20 sec
VANGUARD_EVERY, FELGUARD_SEC, FELGUARD_EVERY, FELGUARD_POWER, FELGUARD_CLEAVE = 4, 12.0, 2.0, 0.22, 2
CULLING_IMPS, CULLING_BELOW = 2, 0.35  # below 35% health: 2 a bolt
# ---- slot 2: Command ------------------------------------------------------------------------------------------
VIOLENT_MORE = 1.35
WIDE_SPLASH = 0.80
HARVEST_PER = 0.12                     # Soul Fire 12% more for each imp sacrificed
RISING_IMPS = 1                        # Soul Fire calls a fresh imp after the implosion
ARRIVAL_AT, ARRIVAL_SEC = 5, 10.0
# ---- slot 3: Pact ---------------------------------------------------------------------------------------------
PACT_PER = 0.02                        # Fire and Shadow damage 2% for each imp out
BURNING_SHARE, BURNING_SEC = 0.40, 6.0
SEARED_MORE, SEARED_SEC = 1.25, 8.0    # Incinerate's mark: the bolts 25% more on it
FRENZIED_EVERY = 1.5
FRENZY_AT, FRENZY_SEC, FRENZY_EVERY, FRENZY_FASTER = 6, 6.0, 30.0, 2.0

SHADOW_BOLT, SOUL_FIRE, IMMOLATE = D.rank_at(686), D.rank_at(6353), D.rank_at(348)
CORRUPTION, INCINERATE, RAIN = D.rank_at(172), D.rank_at(29722), D.rank_at(5740)
RAIN_TICK = 42226


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    names = {SLOTS[s][picks[s]] for s in range(3)} if picks is not None else set()
    out = []
    for filler in ('bolt',):
        for rain in ((False, True) if count > 1 else (False,)):
            out.append({'filler': filler, 'rain': rain})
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
    crit = sim.p.spell_crit
    enemies = list(range(sim.target.count))
    dots = {}
    st = {'opener': True, 'imps': [], 'called': 0, 'felguards': [], 'empowered': -1.0, 'frenzy_at': -FRENZY_EVERY,
          'bolts': 0, 'mark': -1.0}
    most = REACH_MOST if has("Legion's Reach") else IMPS_MOST

    def imps_out():
        st['imps'] = [i for i in st['imps'] if i['until'] > sim.t + 1e-9]
        return len(st['imps'])

    def pact():
        return 1.0 + (PACT_PER * imps_out() if has('Demonic Pact') else 0.0)

    def strike(source, amount, victims=1):
        if amount > 0 and victims > 0:
            sim.hit(source, amount * pact(), 'fire', 'spell', targets=victims, rune=True, landed=1.0)

    def spell_hit(source, amount, school):
        return sim.hit(source, amount * pact(), school, 'spell')

    def dot_active(name, e):
        d = dots.get((name, e))
        return d is not None and d['until'] > sim.t + 1e-9

    def dot_left(name, e):
        d = dots.get((name, e))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    def dot_apply(name, e, tick, period, seconds, school, rune_dot=False):
        d = {'until': sim.t + seconds, 'tick': tick}
        dots[(name, e)] = d

        def fn(s):
            if dots.get((name, e)) is not d or s.t > d['until'] + 1e-6:
                return
            if rune_dot:
                strike(name, d['tick'])
            else:
                s.hit(name, d['tick'] * pact(), school, 'dot')
            s.at(period, fn)
        sim.at(period, fn)

    # ---- the legion ----------------------------------------------------------------------------------------------
    def bolt_every():
        every = FRENZIED_EVERY if has('Frenzied Imps') else IMP_EVERY
        return every / (FRENZY_FASTER if st['empowered'] > sim.t + 1e-9 else 1.0)

    def imp_bolt(imp):
        def fn(s):
            if imp not in st['imps'] or imp['until'] < s.t - 1e-6:
                return
            amount = sp * IMP_POWER
            if has('Seared Mark') and st['mark'] > s.t + 1e-9:
                amount *= SEARED_MORE
            strike('Fel Firebolt', amount)
            if has('Burning Legion'):
                left = dot_left('Burning Legion', 0)
                d = dots.get(('Burning Legion', 0))
                held = d['tick'] * left if d else 0.0
                total = min(held + amount * BURNING_SHARE, 2.0 * amount * BURNING_SHARE)
                dot_apply('Burning Legion', 0, total / BURNING_SEC, 1.0, BURNING_SEC, 'fire', rune_dot=True)
            s.at(bolt_every(), fn)
        return fn

    def call_imps(n):
        if not rune:
            return
        if st['opener']:                                # the caster's opener: 4 more imps with the first call
            st['opener'] = False
            n += OPENER_IMPS
        for _ in range(int(n)):
            imps_out()
            if len(st['imps']) >= most:
                st['imps'].pop(0)
            imp = {'until': sim.t + (REACH_SEC if has("Legion's Reach") else IMP_SEC)}
            st['imps'].append(imp)
            sim.at(0.5, imp_bolt(imp))
            st['called'] += 1
            if has('Felguard Vanguard') and st['called'] % VANGUARD_EVERY == 0:
                call_felguard(FELGUARD_SEC)
            if has('Fel Frenzy') and len(st['imps']) == FRENZY_AT and sim.t - st['frenzy_at'] >= FRENZY_EVERY:
                st['frenzy_at'] = sim.t
                st['empowered'] = sim.t + FRENZY_SEC

    def call_felguard(seconds):
        guard = {'until': sim.t + seconds}
        st['felguards'].append(guard)

        def swing(s):
            if guard['until'] < s.t - 1e-6:
                return
            strike('Felguard', sp * FELGUARD_POWER, 1 + min(FELGUARD_CLEAVE, len(enemies) - 1))
            s.at(FELGUARD_EVERY / (FRENZY_FASTER if st['empowered'] > s.t + 1e-9 else 1.0), swing)
        sim.at(1.0, swing)

    def implode(s):
        imps_out()
        count = len(st['imps'])
        kept = []
        spent = count
        amount = sp * IMPLODE_POWER * (VIOLENT_MORE if has('Violent Implosion') else 1.0)
        splash = WIDE_SPLASH if has('Wide Implosion') else IMPLODE_SPLASH
        others = min(IMPLODE_OTHERS, len(enemies) - 1)
        for _ in range(spent):
            strike('Implosion', amount)
            strike('Implosion', amount * splash, others)
        st['imps'] = list(kept)
        if has("Felguard's Arrival") and spent >= ARRIVAL_AT:
            call_felguard(ARRIVAL_SEC)
        if has('Rising Legion'):
            call_imps(RISING_IMPS)
        return spent

    # ---- the Hero's spells ---------------------------------------------------------------------------------------
    def shadow_bolt(s):
        if has('Seared Mark'):
            spell_hit('Incinerate', D.effect(INCINERATE, 0) + coef(INCINERATE) * sp, 'fire')
            st['mark'] = s.t + SEARED_SEC
        else:
            spell_hit('Shadow Bolt', D.effect(SHADOW_BOLT, 0) + coef(SHADOW_BOLT) * sp, 'shadow')
        low = s.t >= s.duration * (1.0 - CULLING_BELOW)
        n = CULLING_IMPS if has('Culling Brood') and low else 1
        st['bolts'] += 1
        if has('Brood Call') and st['bolts'] % BROOD_EVERY == 0:
            n += 1
        call_imps(n)
        if has('Twin Summons'):
            st['twin'] = st.get('twin', 0.0) + crit            # expected: a second imp a crit
            if st['twin'] >= 1.0:
                st['twin'] -= 1.0
                call_imps(1)

    def soul_fire(s):
        spent = implode(s) if rune else 0
        more = 1.0 + (HARVEST_PER * spent if has('Soul Harvest') else 0.0)
        spell_hit('Soul Fire', (D.effect(SOUL_FIRE, 0) + coef(SOUL_FIRE) * sp) * more, 'fire')

    def immolate(s):
        spell_hit('Immolate', D.effect(IMMOLATE, 1) + coef(IMMOLATE) * sp, 'fire')
        dot_apply('Immolate', 0, D.effect(IMMOLATE, 0) + coef(IMMOLATE, 'dot') * sp, 3.0, D.duration(IMMOLATE),
                  'fire')

    def corruption(s):
        dot_apply('Corruption', 0, D.effect(CORRUPTION, 0) + coef(CORRUPTION, 'dot') * sp, 3.0,
                  D.duration(CORRUPTION), 'shadow')

    def rain_tick(s):
        s.hit('Rain of Fire', (D.effect(RAIN_TICK, 0) + coef(RAIN_TICK) * sp) * pact(), 'fire', 'spell',
              targets=len(enemies))

    def rotation(sim):
        if dot_left('Corruption', 0) < 1.0:
            return lambda: sim.use('Corruption', corruption)
        if dot_left('Immolate', 0) < sim.hasted(D.cast_time(IMMOLATE)):
            return lambda: sim.use('Immolate', immolate, cast=D.cast_time(IMMOLATE))
        if rune:
            at = SOUL_FIRE_AT + (2 if has("Legion's Reach") else 0)
            cast = D.cast_time(SOUL_FIRE) - min(SOUL_FIRE_CUT_MOST, SOUL_FIRE_CUT * imps_out())
            ending = imps_out() >= 3 and st['imps'][0]['until'] - sim.t < sim.hasted(cast) + 0.2
            if imps_out() >= at or ending:
                cut = min(SOUL_FIRE_CUT_MOST, SOUL_FIRE_CUT * imps_out())
                return lambda: sim.use('Soul Fire', soul_fire, cast=D.cast_time(SOUL_FIRE) - cut)
        if policy['rain']:
            return lambda: sim.channel('Rain of Fire', 8.0, 4, rain_tick)
        filler = INCINERATE if has('Seared Mark') else SHADOW_BOLT
        return lambda: sim.use('Shadow Bolt', shadow_bolt, cast=D.cast_time(filler))

    sim.run(rotation)
    return sim
