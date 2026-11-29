"""Rune of the Spirit Triad (82), new rune (.agents/plans/rune-rework/82_SpiritTriad.md): Monk, Windwalker, AoE.
The Rising Dragon's (63) AoE counterpart. src/runes.cpp: the Spirit Triad's section (TriadCall, TriadEcho,
TriadBurst; constants by the TriadModifier enum).

The Hero (level 60) plays Windwalker on the profile's two-hander. Energy 100, 10 a second. The kit is the Rising
Dragon's (rising_dragon.py; client-patch/patch_monk.py 90320-90333, ranks at 60 from patch_ranks.py,
spell_bonus_data titan_monk_scripts.sql, Rising Sun Kick 20% less for Heroes: hero_resources.cpp):
- Tiger Palm (91084): normalized weapon damage + 64, 50 Energy, 2 combo points.
- Blackout Kick (91094): 176 + 40% of attack power, 4 sec, free; Rising Sun Kick and Fists of Fury 1 sec sooner.
- Rising Sun Kick (91104): 470 + 140% of attack power, 10 sec.
- Fists of Fury (90323): a 4 sec channel, a strike a second (90324: 87.5 + 37.5% of attack power) on every enemy in
  front; 24 sec.
- Spinning Crane Kick (90325): the finisher, 1.5 sec, 3 strikes (90326: 60.6 + 22.5% of attack power at 5 points)
  on every enemy within 8 yards; at 5 points.
- Whirling Dragon Punch (90327): 24 sec, 3 strikes of 90% weapon damage within 8 yards over 1 sec.
- Storm, Earth, and Fire (90329, the Windwalker capstone): 90 sec; 15 sec of two spirits echoing every Windwalker
  strike for 35% each.

The rune: Fists of Fury calls the Fire spirit, Spinning Crane Kick the Storm spirit, Whirling Dragon Punch the Earth
spirit, each for SPIRIT_SECONDS (a call renews it). Each spirit out echoes every hit of the three AoE strikes for
ECHO of it as its element (a rune strike of the hit as dealt, the Hero's x1.3 in it: rune power's x2 on top, no
armor again, no crit again). When a call brings the third spirit (it was not out, the other two are), the Triad: a
burst on every enemy within 8 yards of the Monk for TRIAD_AP of attack power as Nature (a melee rune strike: crits
double, no armor, x2). Storm, Earth, and Fire: while it is up, the Earth and Fire spirits count as out.

Rotation: Storm, Earth, and Fire on cooldown; Fists of Fury, Whirling Dragon Punch, Rising Sun Kick on cooldown;
Spinning Crane Kick at 5 points; Blackout Kick on cooldown; Tiger Palm with 50 Energy (the same with and without the
rune: the rune asks for nothing new). The pack stands in front and within 8 yards. Talents not modelled; the SEF
spirits' own swings not modelled.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 82, 'Spirit Triad', 'damage', 'striker'
SLOTS = [
    ['Lasting Spirits', 'Rising Earth', 'Kindled Palm', 'Spirits Embodied', "Crane's Call"],
    ['Fierce Spirits', 'Burning Spirit', 'Spirit Fists', 'Raging Storm', 'Earthen Resonance'],
    ['Greater Triad', 'Triad Harmony', 'Triad Flow', 'Crane Triad', 'Triad Echo'],
]

TIGER_PALM, BLACKOUT_KICK, RSK = D.rank_at(90320), D.rank_at(90321), D.rank_at(90322)
FOF, FOF_STRIKE, SCK, SCK_STRIKE, WDP, WDP_STRIKE, SEF = 90323, 90324, 90325, 90326, 90327, 90328, 90329
RSK_SHARE = 0.8
TP_ENERGY = D.row(TIGER_PALM)[D.F['ManaCost']]
SEF_ECHO, SEF_SECONDS = 0.35 * 2, D.duration(SEF)
BOK_CUT = 1.0

# The rune (tuned).
SPIRIT_SECONDS = 15.0
ECHO = 0.11                     # of each AoE strike hit as dealt, a spirit (rune power doubles it)
TRIAD_AP = 0.30
# Slot 1: Call.
LASTING_SECONDS = 20.0
# Slot 2: Echo.
FIERCE_MORE = 1.3
BURNING_SHARE = 0.5             # of the Fire spirit's echo again over 6 sec
RAGING_MORE = 2.0               # the Storm spirit's echoes twice as much
FISTS_SHARE = 0.5               # Spirit Fists: the single-target strikes echoed at half the share
RESONANCE_PCT = 0.04            # the AoE strikes 4% more a spirit out
# Slot 3: Triad.
GREATER_MORE = 1.6
HARMONY_SECONDS, HARMONY_MORE = 8.0, 1.5
FLOW_CUT = 10.0                 # sec off Fists of Fury
CRANE_POINTS = 5
TRIAD_ECHO_SHARE, TRIAD_ECHO_DELAY = 0.5, 3.0


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(cp=0, sef_until=-1.0, until={'fire': -1.0, 'storm': -1.0, 'earth': -1.0}, harmony=-1.0, triads=0)
    sim.resource('energy', 100, 100, 10)
    seconds = LASTING_SECONDS if pick(0, 'Lasting Spirits') else SPIRIT_SECONDS
    echo = ECHO * (FIERCE_MORE if pick(1, 'Fierce Spirits') else 1.0)

    def sef_up():
        return st['sef_until'] > sim.t + 1e-9

    def out(spirit):
        if spirit in ('fire', 'earth') and sef_up():
            return True
        return st['until'][spirit] > sim.t + 1e-9

    def spirits():
        return [s for s in ('fire', 'storm', 'earth') if out(s)]

    def triad_strike(source, share):
        amount = ap * TRIAD_AP * share * (GREATER_MORE if pick(2, 'Greater Triad') else 1.0)
        sim.hit(source, amount, 'nature', 'melee', targets=n, rune=True, landed=1.0)

    def triad():
        st['triads'] += 1
        sim.counts['Triad'] += 1
        triad_strike('Triad', 1.0)
        if pick(2, 'Triad Harmony'):
            st['harmony'] = sim.t + HARMONY_SECONDS
        if pick(2, 'Triad Flow'):
            sim.reduce_cooldown('Fists of Fury', FLOW_CUT)
        if pick(2, 'Crane Triad'):
            st['cp'] = min(5, st['cp'] + CRANE_POINTS)
        if pick(2, 'Triad Echo'):
            sim.at(TRIAD_ECHO_DELAY, lambda s: triad_strike('Triad Echo', TRIAD_ECHO_SHARE))

    def call(*names):
        """Spirits called: the third arriving (it was not out, the other two are) sets off the Triad."""
        if not rune:
            return
        arrived = False
        for spirit in names:
            if not out(spirit):
                arrived = True
            st['until'][spirit] = max(st['until'][spirit], sim.t + seconds)
        if arrived and len(spirits()) == 3:
            triad()

    def strike(source, amount, targets=1, aoe=False):
        more = 1.0
        if rune and aoe and pick(1, 'Earthen Resonance'):
            more += RESONANCE_PCT * len(spirits())
        dealt = sim.hit(source, amount * more, 'physical', 'melee', targets=targets)
        if sef_up():
            sim.damage['Storm, Earth, and Fire'] += dealt * targets * SEF_ECHO
        if rune and (aoe or pick(1, 'Spirit Fists')):
            share = echo * (HARMONY_MORE if st['harmony'] > sim.t + 1e-9 else 1.0) * (1.0 if aoe else FISTS_SHARE)
            for spirit in spirits():
                more_echo = RAGING_MORE if spirit == 'storm' and pick(1, 'Raging Storm') else 1.0
                # A rune strike of the hit as dealt (the Hero's 1.3 in it), rune power's x2 on top.
                value = dealt * share * more_echo * targets * 2.0
                sim.damage['Spirit echoes'] += value
                if spirit == 'fire' and pick(1, 'Burning Spirit'):
                    sim.damage['Burning Spirit'] += value * BURNING_SHARE
        return dealt

    sim.start_autos()

    def tiger_palm(sim):
        strike('Tiger Palm', sim.normalized() + D.effect(TIGER_PALM, 0))
        st['cp'] = min(5, st['cp'] + 2)
        if pick(0, 'Kindled Palm'):
            call('fire')

    def blackout_kick(sim):
        strike('Blackout Kick', D.effect(BLACKOUT_KICK, 0) + ap * D.coefficient(BLACKOUT_KICK, 'ap'))
        for name in ('Rising Sun Kick', 'Fists of Fury'):
            sim.reduce_cooldown(name, BOK_CUT)

    def rising_sun_kick(sim):
        strike('Rising Sun Kick', (D.effect(RSK, 1) + ap * D.coefficient(RSK, 'ap')) * RSK_SHARE)
        if pick(0, 'Rising Earth'):
            call('earth')

    def fists(sim):
        call('fire')
        sim.channel('Fists of Fury', D.duration(FOF), 4, lambda s: strike(
            'Fists of Fury', D.effect(FOF_STRIKE, 0) + ap * D.coefficient(FOF_STRIKE, 'ap'), targets=n, aoe=True),
            cooldown=D.cooldown(FOF))

    def crane(sim):
        points = st['cp']
        st['cp'] = 0
        if pick(0, "Crane's Call") and points >= 5:
            missing = [s for s in ('fire', 'earth') if not out(s)]
            call('storm', *missing[:1])
        else:
            call('storm')
        amount = (D.effect(SCK_STRIKE, 0) + ap * D.coefficient(SCK_STRIKE, 'ap')) * points / 5.0
        sim.channel('Spinning Crane Kick', D.duration(SCK), 3,
                    lambda s: strike('Spinning Crane Kick', amount, targets=n, aoe=True))

    def whirling(sim):
        call('earth')
        sim.channel('Whirling Dragon Punch', D.duration(WDP), 3,
                    lambda s: strike('Whirling Dragon Punch', sim.weapon() * D.effect(WDP_STRIKE, 0) / 100.0,
                                     targets=n, aoe=True), cooldown=D.cooldown(WDP))

    def sef(sim):
        st['sef_until'] = sim.t + SEF_SECONDS
        if pick(0, 'Spirits Embodied'):
            # All three called at once: the Triad.
            for s in ('fire', 'storm', 'earth'):
                st['until'][s] = max(st['until'][s], sim.t + seconds)
            triad()

    def rotation(sim):
        if sim.ready('Storm, Earth, and Fire'):
            return lambda: sim.use('Storm, Earth, and Fire', sef, cooldown=D.cooldown(SEF))
        if sim.ready('Fists of Fury'):
            return lambda: fists(sim)
        if sim.ready('Whirling Dragon Punch'):
            return lambda: whirling(sim)
        if sim.ready('Rising Sun Kick'):
            return lambda: sim.use('Rising Sun Kick', rising_sun_kick, cooldown=D.cooldown(RSK))
        if st['cp'] >= 5:
            return lambda: crane(sim)
        if sim.ready('Blackout Kick'):
            return lambda: sim.use('Blackout Kick', blackout_kick, cooldown=D.cooldown(BLACKOUT_KICK))
        if sim.has('energy', TP_ENERGY):
            def palm():
                sim.spend('energy', TP_ENERGY)
                sim.use('Tiger Palm', tiger_palm)
            return palm
        return None

    sim.run(rotation)
