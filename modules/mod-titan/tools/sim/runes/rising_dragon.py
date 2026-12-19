"""Rune of the Rising Dragon (63), new rune prototype (.agents/plans/rune-rework/63_RisingDragon.md): Monk,
Windwalker, single target.

The Hero (level 60) plays Windwalker on the profile's two-hander (the Windwalker strikes take any weapon or none,
patch_monk.py windwalker()). Energy 100, 10 a second (the Rogue's: hero_resources.cpp runs Energy for Heroes).
The kit (client-patch/patch_monk.py 90320-90333, ranks at 60 from patch_ranks.py's chains; spell_bonus_data:
titan_monk_scripts.sql:45-48; the hero tuning: Rising Sun Kick 20% less, hero_resources.cpp:574):
- Tiger Palm (91084 at 60): normalized weapon damage + 64, 50 Energy, 2 combo points (5 most).
- Blackout Kick (91094): 176 + 40% of attack power, 4 sec, free; Rising Sun Kick's and Fists of Fury's cooldowns
  1 sec shorter (monk.cpp spell_titan_monk_blackout_kick).
- Rising Sun Kick (91104): 470 + 140% of attack power, 10 sec, free.
- Fists of Fury (90323): a 4 sec channel (standing), a strike a second (90324: 87.5 + 37.5% of attack power) on
  every enemy in front; 24 sec.
- Spinning Crane Kick (90325): the finisher, 1.5 sec spin, 3 strikes (90326: 60.6 + 22.5% of attack power at 5 combo
  points, scaled by points / 5) on every enemy within 8 yards; cast at 5 points.
- Whirling Dragon Punch (90327): 24 sec, 3 strikes of 90% weapon damage within 8 yards over 1 sec.
- Storm, Earth, and Fire (90329, the Windwalker capstone, a level 60 roll): 90 sec; for 15 sec each of two spirits
  echoes every Windwalker strike the Monk lands for 35% of its damage (monk.cpp spell_titan_monk_sef_echo). The
  spirits' own swings are not modelled.
All strikes are melee Physical (armor applies).

The rune: each Windwalker strike that is not the same ability as the strike before it adds a Dragon Coil (5 most,
15 sec); each Coil makes your Windwalker strikes deal COIL_MORE more. Rising Sun Kick with 5 Coils becomes Rising
Dragon: it spends them, kicks as Rising Sun Kick, and a jade dragon bursts from its target for DRAGON_AP of attack
power as Nature (a rune strike: melee crit, crits double, no armor, rune power x2). Storm, Earth, and Fire's spirits
do not echo the dragon (nor any rune strike). Fists of Fury: its strikes count as one ability (a Coil for the
channel).

Rotation: Storm, Earth, and Fire on cooldown; Rising Sun Kick when ready (held up to HOLD sec for the 5th Coil with
the rune), Fists of Fury, Whirling Dragon Punch, Blackout Kick on cooldown; Spinning Crane Kick at 5 points; Tiger
Palm with 50 Energy; with the rune, a strike that would repeat the last one waits for another when one comes within
a global cooldown. Approximations: the pack stands in front (Fists of Fury reaches all 5) and within 8 yards;
execute: below 35% for the last 35% of the fight. Talents not modelled.
"""

import data as D

RUNE, NAME, ROLE, PROFILE = 63, 'Rising Dragon', 'damage', 'striker'
SLOTS = [
    ['Tiger Flow', 'Blackout Combo', 'Fists of the Dragon', 'Crane Flow', 'Unbroken Flow'],
    ['Greater Dragon', 'Twin Dragons', 'Coiling Dragon', "Dragon's Breath", "Serpent's Wake"],
    ["Dragon's Spirit", 'Inner Peace', 'Blackout Strike', 'Dragon Combo', 'Ancient Dragon'],
]

TIGER_PALM, BLACKOUT_KICK, RSK = D.rank_at(90320), D.rank_at(90321), D.rank_at(90322)
FOF, FOF_STRIKE, SCK, SCK_STRIKE, WDP, WDP_STRIKE, SEF = 90323, 90324, 90325, 90326, 90327, 90328, 90329
RSK_SHARE = 0.8                               # hero_resources.cpp:574
TP_ENERGY = D.row(TIGER_PALM)[D.F['ManaCost']]
SEF_ECHO, SEF_SECONDS = 0.35 * 2, D.duration(SEF)
BOK_CUT = 1.0
EXECUTE = 0.35

# The rune (tuned).
COILS, COIL_SECONDS, COIL_MORE = 5, 15.0, 0.02
DRAGON_AP = 0.75
HOLD = 1.5
# Slot 1: Flow.
TIGER_COILS = 2                               # Tiger Palm's Coils
BLACKOUT_COILS = 2                            # Blackout Kick right after Tiger Palm
FISTS_COILS = 1                               # each Fists of Fury strike adds one (4 a channel)
CRANE_PER_POINT_PAST = 2                      # Spinning Crane Kick: a Coil a combo point past 2 (3 at 5)
UNBROKEN_MORE = 0.03                          # Unbroken Flow: repeats add Coils too, each Coil 3% instead of 2%
UNBROKEN_REPEATS = True
# Slot 2: Dragon.
GREATER_MORE = 1.35
TWIN_SHARE, TWIN_DELAY = 0.35, 1.0
COILING_SHARE, COILING_TICKS = 0.40, 6        # of the dragon as dealt, over 6 sec
BREATH_SHARE = 0.25                           # every enemy within 8 yards of the target, the target too
WAKE_MORE = 0.5                               # Serpent's Wake: Whirling Dragon Punch ready, its next one 50% more
# Slot 3: Spirit.
SPIRIT_SECONDS, SPIRIT_MORE = 8.0, 1.10       # Dragon's Spirit: the Windwalker strikes 10% more for 8 sec
SERPENT_AP = 0.15                             # and a jade serpent (Nature, a rune strike) for each one that lands
PEACE_ENERGY = 40
BLACKOUT_STRIKE_MORE, BLACKOUT_STRIKES = 1.0, 2
DRAGON_COMBO_POINTS = 3
ANCIENT_MORE = 1.6


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    p, n = sim.p, sim.target.count
    ap = p.attack_power
    st = sim.state
    st.update(coils=0, coils_until=-1.0, last=None, cp=0, sef_until=-1.0, bok_more=0, wake=False, spirit_until=-1.0)
    sim.resource('energy', 100, 100, 10)
    coil_more = UNBROKEN_MORE if pick(0, 'Unbroken Flow') else COIL_MORE

    def coils():
        return st['coils'] if st['coils_until'] > sim.t + 1e-9 else 0

    def add_coils(k):
        if rune and k:
            st['coils'] = min(COILS, coils() + k)
            st['coils_until'] = sim.t + COIL_SECONDS

    def struck(name, k=1):
        """A Windwalker strike used: a Coil if it is not the one before it (Unbroken Flow: always)."""
        if not rune:
            return
        if name != st['last'] or (pick(0, 'Unbroken Flow') and UNBROKEN_REPEATS):
            add_coils(k)
        st['last'] = name

    def strike(source, amount, targets=1, school='physical', kind='melee', rune_hit=False):
        more = 1.0 + coil_more * coils() if rune and not rune_hit else 1.0
        spirit = not rune_hit and st['spirit_until'] > sim.t + 1e-9
        if spirit:
            more *= SPIRIT_MORE
        dealt = sim.hit(source, amount * more, school, kind, targets=targets, rune=rune_hit)
        if spirit:
            sim.hit('Jade Serpent', ap * SERPENT_AP * sim.melee_land(True), 'nature', 'spell', targets=targets,
                    rune=True)
        if not rune_hit and st['sef_until'] > sim.t + 1e-9:
            # The spirits' echoes (90330 / 90331): 35% of the hit as dealt each, Nature and Fire (no armor again,
            # no crit: CastCustomSpell's amount); the engine's 1.3 is already in the hit.
            sim.damage['Storm, Earth, and Fire'] += dealt * targets * SEF_ECHO
        return dealt

    # ---- autos ----------------------------------------------------------------------------------------------------
    sim.start_autos()

    # ---- the dragon -------------------------------------------------------------------------------------------
    def dragon(sim):
        amount = ap * DRAGON_AP
        if pick(1, 'Greater Dragon'):
            amount *= GREATER_MORE
        if pick(2, 'Ancient Dragon') and sim.t >= sim.duration * (1 - EXECUTE):
            amount *= ANCIENT_MORE
        dealt = strike('Rising Dragon', amount, school='nature', rune_hit=True)
        if pick(1, "Dragon's Breath"):
            strike("Dragon's Breath", amount * BREATH_SHARE, targets=n, school='nature', rune_hit=True)
        if pick(1, 'Twin Dragons'):
            sim.at(TWIN_DELAY, lambda s: strike('Rising Dragon (twin)', amount * TWIN_SHARE, school='nature',
                                                rune_hit=True))
        if pick(1, 'Coiling Dragon'):
            per = dealt * COILING_SHARE / COILING_TICKS
            for i in range(1, COILING_TICKS + 1):
                sim.at(float(i), lambda s, a=per: s.damage.__setitem__('Coiling Dragon',
                                                                       s.damage['Coiling Dragon'] + a))
        if pick(1, "Serpent's Wake"):
            sim.cooldowns['Whirling Dragon Punch'] = sim.t
            st['wake'] = True
        if pick(2, "Dragon's Spirit"):
            st['spirit_until'] = sim.t + SPIRIT_SECONDS
        if pick(2, 'Inner Peace'):
            sim.gain('energy', PEACE_ENERGY)
        if pick(2, 'Blackout Strike'):
            st['bok_more'] = BLACKOUT_STRIKES
            sim.cooldowns['Blackout Kick'] = sim.t
        if pick(2, 'Dragon Combo'):
            st['cp'] = min(5, st['cp'] + DRAGON_COMBO_POINTS)

    # ---- the kit ------------------------------------------------------------------------------------------------
    def tiger_palm(sim):
        strike('Tiger Palm', sim.normalized() + D.effect(TIGER_PALM, 0))
        st['cp'] = min(5, st['cp'] + 2)
        struck('Tiger Palm', TIGER_COILS if pick(0, 'Tiger Flow') else 1)

    def blackout_kick(sim):
        more = 1.0
        if st['bok_more']:
            st['bok_more'] -= 1
            more += BLACKOUT_STRIKE_MORE
        strike('Blackout Kick', (D.effect(BLACKOUT_KICK, 0) + ap * D.coefficient(BLACKOUT_KICK, 'ap')) * more)
        for name in ('Rising Sun Kick', 'Fists of Fury'):
            sim.reduce_cooldown(name, BOK_CUT)
        k = BLACKOUT_COILS if pick(0, 'Blackout Combo') and st['last'] == 'Tiger Palm' else 1
        struck('Blackout Kick', k)

    def rising_sun_kick(sim):
        full = rune and coils() >= COILS
        strike('Rising Sun Kick', (D.effect(RSK, 1) + ap * D.coefficient(RSK, 'ap')) * RSK_SHARE)
        if full:
            st['coils'] = 0
            st['last'] = 'Rising Sun Kick'
            dragon(sim)
        else:
            struck('Rising Sun Kick')

    def fists(sim):
        def tick(s):
            strike('Fists of Fury', D.effect(FOF_STRIKE, 0) + ap * D.coefficient(FOF_STRIKE, 'ap'), targets=n)
            if pick(0, 'Fists of the Dragon'):
                add_coils(FISTS_COILS)
        sim.channel('Fists of Fury', D.duration(FOF), 4, tick, cooldown=D.cooldown(FOF))
        struck('Fists of Fury')

    def crane(sim):
        points = st['cp']
        st['cp'] = 0
        amount = (D.effect(SCK_STRIKE, 0) + ap * D.coefficient(SCK_STRIKE, 'ap')) * points / 5.0
        sim.channel('Spinning Crane Kick', D.duration(SCK), 3, lambda s: strike('Spinning Crane Kick', amount,
                                                                               targets=n))
        k = 1 + (max(0, points - CRANE_PER_POINT_PAST) if pick(0, 'Crane Flow') else 0)
        struck('Spinning Crane Kick', k)

    def whirling(sim):
        more = 1.0
        if st['wake']:
            st['wake'] = False
            more += WAKE_MORE
        sim.channel('Whirling Dragon Punch', D.duration(WDP), 3,
                    lambda s: strike('Whirling Dragon Punch', sim.weapon() * D.effect(WDP_STRIKE, 0) / 100.0 * more,
                                     targets=n), cooldown=D.cooldown(WDP))
        struck('Whirling Dragon Punch')

    def sef(sim):
        st['sef_until'] = sim.t + SEF_SECONDS

    # ---- the rotation ------------------------------------------------------------------------------------------
    def ok(name):
        """With the rune: not the last strike again (unless Unbroken Flow)."""
        return not rune or pick(0, 'Unbroken Flow') or st['last'] != name

    def rotation(sim):
        if sim.ready('Storm, Earth, and Fire'):
            return lambda: sim.use('Storm, Earth, and Fire', sef, cooldown=D.cooldown(SEF))
        if sim.ready('Rising Sun Kick'):
            if not rune or coils() >= COILS or coils() < 3 or sim.t - st.get('rsk_ready', sim.t) >= HOLD:
                st.pop('rsk_ready', None)
                return lambda: sim.use('Rising Sun Kick', rising_sun_kick, cooldown=D.cooldown(RSK))
            st.setdefault('rsk_ready', sim.t)
        options = []
        if sim.ready('Fists of Fury'):
            options.append(('Fists of Fury', lambda: fists(sim)))
        if sim.ready('Whirling Dragon Punch'):
            options.append(('Whirling Dragon Punch', lambda: whirling(sim)))
        if sim.ready('Blackout Kick'):
            options.append(('Blackout Kick', lambda: sim.use('Blackout Kick', blackout_kick,
                                                             cooldown=D.cooldown(BLACKOUT_KICK))))
        if st['cp'] >= 5:
            options.append(('Spinning Crane Kick', lambda: crane(sim)))
        if sim.has('energy', TP_ENERGY):
            def palm():
                sim.spend('energy', TP_ENERGY)
                sim.use('Tiger Palm', tiger_palm)
            options.append(('Tiger Palm', palm))
        for name, act in options:
            if ok(name):
                return act
        if options and not rune:
            return options[0][1]
        if options and rune:
            # Only a repeat is ready: take it unless another strike comes within a global cooldown.
            soon = min([sim.cooldown_left(k) for k in ('Blackout Kick', 'Rising Sun Kick', 'Fists of Fury')
                        if k != st['last']] + [99.0])
            if soon > sim.gcd():
                return options[0][1]
        return None

    sim.run(rotation)
