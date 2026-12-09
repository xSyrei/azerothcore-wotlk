"""Rune of the Penitent Flame (75; rune-rework/75_PenitentFlame.md): the Holy Priest's single-target damage rune.

Profile 'healer' (2681 spell power, 23.27% spell crit, 16% haste at 60; TITAN_SIM_PROFILE=equal plays the same
caster numbers).

The rune (src/runes.cpp, the Penitent Flame's section; PENITENT_* there):
- Holy Fire lights the Penitent Flame on its enemy for FLAME_SEC (one Flame: Holy Fire elsewhere moves it). Each
  Smite that hits it adds a Fervor (FERVOR_MOST at most) and renews it. Every second the Flame burns its enemy for
  FLAME_POWER of spell power and FLAME_PER more for each Fervor, as Holy damage (a rune strike).
- Holy Fire on the Penitent enemy absolves it before lighting it again: ABSOLVE_BASE + ABSOLVE_PER a Fervor of spell
  power as Holy damage to it, ABSOLVE_SPLASH of that to up to 4 other enemies within 8 yards; the new Flame starts at
  no Fervor.
- Penance (a healer's capstone) on the Penitent enemy: each bolt adds a Fervor.

The kit (no rune): Holy Fire on cooldown, Smite the filler; Shadow Word: Pain, Mind Blast and Penance when an option
needs them (rune or not: the same Hero).

Data (data.py, the patched Spell.dbc at 60): Smite 10934 (406 + 71.4%, 2.5 sec), Holy Fire 15261 (725 + 57.1%, 2 sec,
10 sec; 18 + 5.3% a second for 7 sec), Mind Blast 10947 (522 + 42.9%, 1.5 sec, 8 sec), Shadow Word: Pain 10894
(128 + 18.3% a tick, 6 of 3 sec), Penance 47540 / 47666 (3 bolts over 2 sec: 240 + 19.05% each, 12 sec).

Approximations:
- Expected values; spells land as their cast ends; the Flame's burn and the absolution land at once.
- Pack: 5 enemies within 8 yards of each other; the Flame stays on enemy 0.
- Rune power: the Flame's burn, the absolution and its splash, Smoldering Penance are rune strikes (x2, crit, always
  land); the Hero's spells x1.3.
"""

import data as D
from engine import Sim

RUNE, NAME, ROLE, PROFILE = 75, 'The Penitent Flame', 'damage', 'healer'
SLOTS = [
    ['Zealous Fire', 'Deep Penitence', "Mind's Fervor", 'Painful Penitence', 'Sacred Kindling'],
    ['Wrath of the Light', 'Spreading Penance', 'Lingering Zeal', 'Kindled Censer', 'Lashing Penance'],
    ['Searing Brand', 'Smoldering Penance', 'Sacred Fire', 'Surging Flame', "Martyr's Mark"],
]

# ---- the core -------------------------------------------------------------------------------------------------
FERVOR_MOST, FLAME_SEC = 5, 12.0
FLAME_POWER, FLAME_PER = 0.04, 0.04            # a second: 4% of spell power and 4% more a Fervor
ABSOLVE_BASE, ABSOLVE_PER, ABSOLVE_SPLASH, ABSOLVE_OTHERS = 0.50, 0.40, 0.25, 4
PENANCE_FERVOR = 1                             # each Penance bolt on the Penitent enemy
# ---- slot 1: Fervor -------------------------------------------------------------------------------------------
ZEALOUS_CRIT = 2                               # a critical Smite adds 2
DEEP_MOST = 8
MIND_FERVOR = 2                                # Mind Blast on the Penitent enemy
PAIN_FERVOR = 1                                # each Shadow Word: Pain tick there
KINDLING_EVERY = 2                             # Holy Fire's own burn there: a Fervor every 2nd tick
# ---- slot 2: Absolution ---------------------------------------------------------------------------------------
WRATH_MORE = 1.35
SPREADING_SPLASH = 0.60
LINGERING_KEPT = 2
CENSER_CUT = 4.0                               # Holy Fire's cooldown 4 sec shorter
LASHING_SHARE = 0.50                           # Penance's last bolt absolves at 50%, the Fervor kept
# ---- slot 3: Radiance -----------------------------------------------------------------------------------------
SEARING_MORE = 1.50
SMOLDER_SHARE, SMOLDER_SEC = 0.35, 6.0
SACRED_MORE = 1.20
MARTYR_MORE, MARTYR_SEC = 1.10, 10.0

SMITE, HOLY_FIRE, MIND_BLAST = D.rank_at(585), D.rank_at(14914), D.rank_at(8092)
PAIN, PENANCE, PENANCE_BOLT = D.rank_at(589), D.rank_at(47540), 47666


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def candidates(picks, count):
    return [{}]


def simulate(sim, picks):
    play(sim, picks, candidates(picks, sim.target.count)[0])


def play(sim, picks, policy):
    rune = picks is not None
    names = {SLOTS[s][picks[s]] for s in range(3)} if rune else set()
    has = names.__contains__
    sp = sim.p.spell_power
    crit = sim.p.spell_crit
    enemies = list(range(sim.target.count))
    dots = {}
    st = {'fervor': 0.0, 'until': -1.0, 'martyr': -1.0, 'surge': 0.0, 'opener': True}
    most = DEEP_MOST if has('Deep Penitence') else FERVOR_MOST

    def holy_more():
        return MARTYR_MORE if st['martyr'] > sim.t + 1e-9 else 1.0

    def strike(source, amount, victims=1):
        if amount > 0 and victims > 0:
            sim.hit(source, amount * holy_more(), 'holy', 'spell', targets=victims, rune=True, landed=1.0)

    def lit():
        return rune and st['until'] > sim.t + 1e-9

    def add_fervor(n):
        if lit():
            st['fervor'] = min(most, st['fervor'] + n)

    def dot_apply(name, e, tick, period, seconds, school, on_tick=None, rune_dot=False):
        d = {'until': sim.t + seconds, 'tick': tick, 'n': 0}
        dots[(name, e)] = d

        def fn(s):
            if dots.get((name, e)) is not d or s.t > d['until'] + 1e-6:
                return
            d['n'] += 1
            if rune_dot:
                strike(name, d['tick'])
            else:
                s.hit(name, d['tick'] * (holy_more() if school == 'holy' else 1.0), school, 'dot')
            if on_tick:
                on_tick(s, d)
            s.at(period, fn)
        sim.at(period, fn)

    def dot_left(name, e):
        d = dots.get((name, e))
        return max(0.0, d['until'] - sim.t) if d else 0.0

    # ---- the Flame -------------------------------------------------------------------------------------------------
    def burn(s):
        if lit():
            power = FLAME_POWER + FLAME_PER * st['fervor']
            strike('Penitent Flame', sp * power * (SEARING_MORE if has('Searing Brand') else 1.0))
        s.at(1.0, burn)

    def absolve(share=1.0, keep=False):
        if not lit():
            return
        f = st['fervor']
        amount = sp * (ABSOLVE_BASE + ABSOLVE_PER * f) * share
        main = amount * (WRATH_MORE if has('Wrath of the Light') else 1.0)
        split = amount * (SPREADING_SPLASH if has('Spreading Penance') else ABSOLVE_SPLASH)
        others = min(ABSOLVE_OTHERS, len(enemies) - 1)
        strike('Absolution', main)
        strike('Absolution', split, others)
        if has('Smoldering Penance'):
            dot_apply('Smoldering Penance', 0, main * SMOLDER_SHARE / SMOLDER_SEC, 1.0, SMOLDER_SEC, 'holy',
                      rune_dot=True)
            if others:
                dot_apply('Smoldering Penance', 1, split * SMOLDER_SHARE / SMOLDER_SEC * others, 1.0, SMOLDER_SEC,
                          'holy', rune_dot=True)
        if has("Martyr's Mark"):
            st['martyr'] = sim.t + MARTYR_SEC
        if not keep:
            st['fervor'] = min(f, LINGERING_KEPT) if has('Lingering Zeal') else 0.0

    def light():
        st['until'] = sim.t + FLAME_SEC

    # ---- the Hero's spells -----------------------------------------------------------------------------------------
    def smite(s):
        more = SACRED_MORE if has('Sacred Fire') and lit() else 1.0
        s.hit('Smite', (D.effect(SMITE, 0) + coef(SMITE) * sp) * more * holy_more(), 'holy', 'spell')
        if lit():
            add_fervor(1 + (ZEALOUS_CRIT - 1) * crit if has('Zealous Fire') else 1)
            st['until'] = s.t + FLAME_SEC
            if has('Surging Flame'):
                st['surge'] += crit                     # expected: the next Smite instant a crit

    def holy_fire(s):
        if rune:
            absolve()
            light()
            if st['opener']:                            # the caster's opener: full Fervor, absolved at once
                st['opener'] = False
                st['fervor'] = most
                absolve(keep=True)
        more = SACRED_MORE if has('Sacred Fire') and lit() else 1.0
        s.hit('Holy Fire', (D.effect(HOLY_FIRE, 0) + coef(HOLY_FIRE) * sp) * more * holy_more(), 'holy', 'spell')

        def kindle(s2, d):
            if has('Sacred Kindling') and d['n'] % KINDLING_EVERY == 0:
                add_fervor(1)
        dot_apply('Holy Fire', 0, (D.effect(HOLY_FIRE, 1) + coef(HOLY_FIRE, 'dot') * sp) * more, 1.0,
                  D.duration(HOLY_FIRE), 'holy', on_tick=kindle)

    def mind_blast(s):
        s.hit('Mind Blast', D.effect(MIND_BLAST, 0) + coef(MIND_BLAST) * sp, 'shadow', 'spell')
        add_fervor(MIND_FERVOR)

    def pain(s):
        def tick(s2, d):
            add_fervor(PAIN_FERVOR)
        dot_apply('Shadow Word: Pain', 0, D.effect(PAIN, 0) + coef(PAIN, 'dot') * sp, 3.0, D.duration(PAIN),
                  'shadow', on_tick=tick)

    def penance_bolt(s):
        s.hit('Penance', (D.effect(PENANCE_BOLT, 0) + coef(PENANCE_BOLT) * sp) * holy_more(), 'holy', 'spell')
        add_fervor(PENANCE_FERVOR)

    def penance_end(s):
        if has('Lashing Penance'):
            absolve(LASHING_SHARE, keep=True)

    if rune:
        sim.at(1.0, burn)
    censer = CENSER_CUT if has('Kindled Censer') else 0.0

    def rotation(sim):
        if sim.ready('Holy Fire'):
            return lambda: sim.use('Holy Fire', holy_fire, cast=D.cast_time(HOLY_FIRE),
                                   cooldown=D.cooldown(HOLY_FIRE) - censer)
        if has('Lashing Penance') and sim.ready('Penance') and st['fervor'] >= 3 - 1e-6:
            def act():
                sim.channel('Penance', 2.0, 3, penance_bolt, cooldown=D.cooldown(PENANCE))
                sim.at(sim.hasted(2.0), penance_end)
            return act
        if has("Mind's Fervor") and sim.ready('Mind Blast'):
            return lambda: sim.use('Mind Blast', mind_blast, cast=D.cast_time(MIND_BLAST),
                                   cooldown=D.cooldown(MIND_BLAST))
        if has('Painful Penitence') and dot_left('Shadow Word: Pain', 0) < 1.0:
            return lambda: sim.use('Shadow Word: Pain', pain)
        cast = D.cast_time(SMITE)
        if has('Surging Flame') and st['surge'] >= 1.0:
            st['surge'] -= 1.0
            cast = 0.0
        return lambda: sim.use('Smite', smite, cast=cast)

    sim.run(rotation)
    return sim
