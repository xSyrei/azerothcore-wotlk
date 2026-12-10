"""Rune of the Dawnbound Crusader (29), after the rework (.agents/plans/rune-rework/29_DawnboundCrusader.md): a
battle healer's. Code: src/runes.cpp DawnTouch, DawnEcho (every Doctrine heals and strikes), SendEcho, DawnAbility
(Judgment echoes), DawnTick; constants after the DawnModifier enum. The echo is bigger (DAWN_POWER) and also strikes
the mark (DAWN_STRIKE); Judgment sends an echo too; Dawn Vow is off the global cooldown as its tooltip says, so
Passing the Torch re-vows every 6 sec; Frostfire Dawn gives way to Dawnfire (the strike 50% more, healing for what
that dealt); Crusader's Flame keeps Flame Shock on the mark. The stored shares are the tooltip's; rune power triples
the heals and doubles the strikes. Its damage is reported beside its healing (dps in the results). Heals name their
ally for the effective-healing cap.

Before the rework (the model it grew from; its approximations hold where the above does not change them):

Rune of the Dawnbound Crusader (29), its healing side: src/runes.cpp DawnPower, SwearVow, DawnEcho, SendEcho,
DawnAbility, DawnTick (runes.cpp:4545-4812), spell_titan_rune_dawn_vow / _judgement / _dawn_echo
(runes.cpp:12311-12367); constants at runes.cpp:1083-1118. The echo's share is the tooltip's (35% of power); rune
power triples its heal (rune_power.h HEALING: 90894) and shield (SHIELDS: 90900), doubles its strikes (DAMAGE: 90895,
93291, 93292).

The Hero heals a 5-ally group (0 the tank, 1-2 melee near them, 3 a ranged ally, 4 the Hero). Without the rune:
Beacon of Light on the tank (its copies of Holy Light and Holy Shock), Holy Shock on cooldown, Earth Shield on the
tank, Renew on three allies (one every 5 sec), Holy Light the rest. With it, Dawn Vow takes Beacon's place (on the
tank): Judgement keeps its mark on the enemy, Holy Shock and Crusader Strike on the mark send a Dawn Echo (3 sec
apart; Crusader Strike only when the echo is ready, its damage the only other thing it brings a healer), the most
injured ally within 10 yards of the vow healed for 35% of the Hero's power (the higher of Holy spell damage and half
the attack power). Without Beacon, Chain Heal on the vow out-heals Holy Light, so it is the filler.

Approximations:
- Beacon: 60% of Holy Light's and Holy Shock's heals land on others (BEACON_OTHERS) and are copied whole (their crit
  in it, no crit of its own: 53652-53654 can't crit, ignore caster modifiers).
- Allies within 10 yards of the vow, injured: 3 (NEAR_VOW: the tank and the melee). Dawnwave's line from the vow to
  the mark holds 2 of them (DAWNWAVE_PATH), so it heals 2 at half. Its strikes: the mark and the enemies within 8
  yards of it (the whole pack).
- Shared Pilgrimage: the Hero or the vow moves 8 yards every 10 sec (PILGRIM_EVERY).
- Sacred Ground: the tank (the vow) stands in it; it ticks 1 sec after it is laid, ends 4 sec after.
- Passing the Torch: re-vowing an ally every 6 sec only for its 30% costs a global cooldown worth less than Chain
  Heal's, so the vow is sworn once: one heal.
- Searing Vow: Lava Lash (any weapon: hero_resources.cpp drops its off-hand requirement) on the mark sends an
  echo too; cast as Crusader Strike is, only when the echo is ready and Crusader Strike is cooling (its 100% weapon
  damage as Fire the only other thing it brings). Frostfire Dawn (Frostbolt: strikes only) does nothing for a
  healer; Retribution and Crusader's Flame turn the echo into a strike (damage, not healing).
- Earth Shield's heal: once every 3 sec on the tank, 6 charges. Absorbs count whole; raw healing.

On Dixecups (1797 Holy spell damage, 1028 attack power: the power is 1797) the echoes are 67% of the Healer's
(TITAN_SIM_DAWN_PROFILE=dixecups runs it so): best 3388 hps (x1.05 over its 3241 baseline, Mercy /
Sunburst / Steadfast), worst 1579 (x0.49).
"""

import os

import data as D

RUNE, NAME, ROLE = 29, 'Dawnbound Crusader', 'heal'
PROFILE = os.environ.get('TITAN_SIM_DAWN_PROFILE', 'healer')
SLOTS = [
    ['Mercy', 'Retribution', 'Communion', 'Earthen Oath', "Crusader's Flame"],
    ['Dawnwave', 'Sunburst', 'Sacred Ground', 'Dawnfire', 'Chain of Grace'],
    ['Steadfast', 'Passing the Torch', 'Shared Pilgrimage', 'Renewed Oath', 'Searing Vow'],
]

_e = lambda k, v: float(os.environ.get(k, v))
# runes.cpp:1096-1118, then the rework's (DC_* to tune)
DAWN_POWER, DAWN_MARK, DAWN_EVERY = _e('DC_POWER', '1.4'), 10.0, 3.0
DAWN_STRIKE = _e('DC_STRIKE', '0.15')              # the rework: every echo also strikes the mark for this much
JUDGMENT_ECHO = os.environ.get('DC_JUDGE', '1') == '1'   # the rework: Judgment sends an echo too
MERCY_POWER = _e('DC_MERCY', '1.55')
RETRIBUTION_POWER, RETRIBUTION_HEAL = _e('DC_RETRI', '1.0'), _e('DC_RETRI_HEAL', '1.05')
COMMUNION_HEAL, COMMUNION_STRIKE = _e('DC_COMM_HEAL', '1.55'), _e('DC_COMM_STRIKE', '1.0')
COMMUNION_LOW = _e('DC_COMM_LOW', '0.9')
FLAME_HEAL = _e('DC_FLAME_HEAL', '1.05')
EARTHEN_OATH_POWER, EARTHEN_OATH_WARD = _e('DC_OATH', '1.4'), _e('DC_WARD', '0.25')
CRUSADERS_FLAME_POWER, CRUSADERS_FIRE_POWER = _e('DC_FLAME', '0.8'), _e('DC_FIRE', '0.5')
DAWNWAVE_SHARE, SUNBURST_SHARE = _e('DC_WAVE', '0.7'), _e('DC_SUN', '0.25')
SACRED_POWER, SACRED_S = _e('DC_SACRED', '0.1'), 4.0
DAWN_GRACE_SHARE, PILGRIMAGE_SHARE = 0.4, 0.4
STEADFAST_SHARE, TORCH_POWER = _e('DC_STEAD', '0.3'), _e('DC_TORCH', '0.3')
DAWNFIRE_MORE = _e('DC_DAWNFIRE_MORE', '0.5')      # Dawnfire: the strike this much more (on top of it)
DAWNFIRE_SHARE = _e('DC_DAWNFIRE', '1.0')          # and heals the most injured near the vow for this much of it
TORCH_EVERY = 6.0                                  # Passing the Torch: Dawn Vow's cooldown, off the global cooldown
DAWNWAVE_TARGETS, SUNBURST_TARGETS = 1000, 2
AFTERIMAGE_S, OATH_S, OATH_MOST_S, DAWN_CHARGE_S, OATH_EVERY = 6.0, 2.0, 6.0, 6.0, 6.0

ALLIES, TANK = 5, 0
NEAR_VOW, DAWNWAVE_PATH = 3, 2
BEACON_OTHERS, PILGRIM_EVERY, ES_EVERY, RENEW_EVERY = 0.6, 10.0, 3.0, 5.0

HOLY_SHOCK, HOLY_SHOCK_HEAL = D.rank_at(20473), D.rank_at(25914)
HOLY_LIGHT, CHAIN_HEAL, EARTH_SHIELD, RENEW = D.rank_at(635), D.rank_at(1064), D.rank_at(974), D.rank_at(139)
JUDGEMENT, CRUSADER_STRIKE, LAVA_LASH = 20271, 35395, 60103
FLAME_SHOCK = D.rank_at(8050)
ES_CHARGES = D.row(EARTH_SHIELD)[36] or 6
CHAIN_JUMP = D._float(D.row(CHAIN_HEAL)[D.E['DamageMultiplier']])
CHAIN_TARGETS = D.row(CHAIN_HEAL)[D.E['ChainTarget']] or 3


def coef(spell_id, kind='direct'):
    c = D.coefficient(spell_id, kind)
    return D.default_coefficient(spell_id) if c is None else c


def direct(sim, spell_id):
    return D.effect(spell_id, 0) + coef(spell_id) * sim.p.healing_power


def simulate(sim, picks):
    rune = picks is not None
    pick = (lambda slot, name: rune and SLOTS[slot][picks[slot]] == name)
    # DawnPower (runes.cpp:4552): Holy spell damage power or half the attack power, the higher.
    power = max(sim.p.spell_power, sim.p.attack_power / 2.0)
    st = sim.state
    st.update(vowed=False, mark_until=-1.0, echo_at=-99.0, communion_strike=False, afterimage=-1.0, grace=-1.0,
              pilgrim=False, oath_at=-99.0, sacred_gen=0, es_charges=0, renew_turn=0,
              renew={a: [-1.0, 0.0] for a in range(ALLIES)}, flame_until=-1.0)
    strike_targets = sim.target.count

    def heal_beaconed(source, amount):
        landed = sim.heal(source, amount)
        if not rune:
            sim.heal('Beacon of Light', landed * BEACON_OTHERS, modifiers=False, can_crit=False)

    def touch(amount, heal, n=1):
        if heal:
            sim.heal('Dawn Echo', amount, targets=n, rune=True, modifiers=False)
        else:
            sim.hit('Dawn Echo', amount, 'holy', 'spell', targets=strike_targets, rune=True)

    def lay_sacred():
        st['sacred_gen'] += 1
        gen = st['sacred_gen']
        for i in range(1, int(SACRED_S)):                  # ticks at 1, 2, 3 sec; the 4th second ends it
            sim.at(float(i), lambda s, g=gen: g == st['sacred_gen'] and s.heal(
                'Sacred Ground', power * SACRED_POWER, rune=True, modifiers=False))

    def echo(scale):
        """DawnEcho (runes.cpp:4616), the rework: every Doctrine heals and strikes, in its own mix (the heal on
        the most injured near the vow, the strike on the mark within 20 yards of the vow)."""
        p = power * scale
        heal_part, strike_part = DAWN_POWER, DAWN_STRIKE
        if pick(0, 'Mercy'):
            heal_part = MERCY_POWER
        elif pick(0, 'Retribution'):
            heal_part, strike_part = RETRIBUTION_HEAL, RETRIBUTION_POWER
        elif pick(0, 'Communion'):
            striking = st['communion_strike']
            st['communion_strike'] = not striking
            heal_part, strike_part = (COMMUNION_LOW, COMMUNION_STRIKE) if striking else (COMMUNION_HEAL, DAWN_STRIKE)
        elif pick(0, 'Earthen Oath') and st['es_charges'] > 0:
            heal_part = EARTHEN_OATH_POWER
            sim.shield('Radiant Ward', p * EARTHEN_OATH_WARD, rune=True)
        elif pick(0, "Crusader's Flame"):
            heal_part, strike_part = FLAME_HEAL, CRUSADERS_FLAME_POWER
        amount = p * heal_part
        heal = True
        size = NEAR_VOW
        count, share = 1, 1.0
        if pick(1, 'Dawnwave'):
            count, share = DAWNWAVE_PATH, DAWNWAVE_SHARE
            size = count                                    # the path's units are the targets now
        touch(amount * share, True, count)
        if sim.t < st['mark_until']:
            strike = p * strike_part
            n = min(DAWNWAVE_TARGETS, strike_targets) if pick(1, 'Dawnwave') else 1
            for _ in range(n):
                sim.hit('Dawn Echo (strike)', strike * (DAWNWAVE_SHARE if n > 1 else 1.0), 'holy', 'spell',
                        targets=1, rune=True)
            if pick(0, "Crusader's Flame") and sim.t < st['flame_until']:
                sim.hit('Dawn Echo (fire)', p * CRUSADERS_FIRE_POWER, 'fire', 'spell', targets=1, rune=True)
            if pick(1, 'Dawnfire'):
                # the rework's Dawnfire: the strike deals DAWNFIRE_MORE more and heals for what it dealt
                dealt = 0.0
                for _ in range(n):
                    dealt += sim.hit('Dawnfire', strike * (DAWNWAVE_SHARE if n > 1 else 1.0) * DAWNFIRE_MORE, 'holy',
                                     'spell', targets=1, rune=True)
                touch(dealt * DAWNFIRE_SHARE / 3.0, True)        # its heal: what it dealt (rune power x3 on it)
        nxt = count

        def more(part):
            nonlocal nxt
            if nxt < size:
                nxt += 1
                if heal:
                    touch(amount * part, True)
                else:
                    sim.hit('Dawn Echo', amount * part, 'holy', 'spell', targets=1, rune=True)

        if pick(1, 'Sunburst'):
            for _ in range(SUNBURST_TARGETS):
                more(SUNBURST_SHARE)
        if heal and st['grace'] > 0 and sim.t < st['grace']:
            st['grace'] = -1.0
            more(DAWN_GRACE_SHARE)
        if st['pilgrim']:
            st['pilgrim'] = False
            more(PILGRIMAGE_SHARE)
        if pick(1, 'Sacred Ground'):
            lay_sacred()
        if pick(2, 'Renewed Oath') and sim.t - st['oath_at'] >= OATH_EVERY - 1e-9:
            r = st['renew'][TANK]
            if sim.t < r[0]:
                st['oath_at'] = sim.t
                more_s = min(OATH_S, OATH_MOST_S - r[1])
                if more_s > 0:
                    r[0] += more_s
                    r[1] += more_s
                    sim.heal('Renew (Renewed Oath)', st['renew_tick'] * more_s / 3.0, can_crit=False)
        if scale >= 1.0 and sim.t < st['afterimage']:
            st['afterimage'] = -1.0
            echo(STEADFAST_SHARE)

    def send_echo():
        if sim.t - st['echo_at'] >= DAWN_EVERY - 1e-9:
            st['echo_at'] = sim.t
            echo(1.0)

    def holy_shock(sim):
        heal_beaconed('Holy Shock', direct(sim, HOLY_SHOCK_HEAL))
        if rune:
            if pick(2, 'Steadfast'):
                st['afterimage'] = sim.t + AFTERIMAGE_S
            send_echo()

    def crusader_strike(sim):
        sim.hit('Crusader Strike', sim.normalized() * 0.75, 'physical', 'melee')
        if sim.t < st['mark_until']:
            send_echo()

    def lava_lash(sim):
        sim.hit('Lava Lash', sim.weapon() * D.effect(LAVA_LASH, 0) / 100.0, 'fire', 'melee')
        if sim.t < st['mark_until']:                        # Searing Vow (DawnAbility)
            send_echo()

    def judgement(sim):
        st['mark_until'] = sim.t + DAWN_MARK
        if rune and JUDGMENT_ECHO:
            send_echo()

    def flame_shock(sim):
        r = FLAME_SHOCK
        c = D.coefficient(r)
        sim.hit('Flame Shock', D.effect(r, 0) + (c if c is not None else 0.0) * sim.p.spell_power, 'fire', 'spell')
        cd = D.coefficient(r, 'dot') or 0.0
        tick = D.effect(r, 1) + cd * sim.p.spell_power
        for i in range(1, int(D.duration(r) / 3) + 1):
            sim.at(3.0 * i, lambda s: s.hit('Flame Shock', tick, 'fire', 'dot'))
        st['flame_until'] = sim.t + D.duration(r)

    def vow(sim):
        st['vowed'] = True
        if pick(2, 'Passing the Torch'):
            sim.heal('Dawn Echo (Passing the Torch)', power * TORCH_POWER, rune=True, modifiers=False)

    def es_tick(sim):
        if st['es_charges'] > 0:
            st['es_charges'] -= 1
            sim.heal('Earth Shield', D.effect(EARTH_SHIELD, 0) + coef(EARTH_SHIELD) * sim.p.healing_power)

    def earth_shield(sim):
        st['es_charges'] = ES_CHARGES

    def renew(sim):
        ally = [TANK, 1, 2][st['renew_turn'] % 3]
        st['renew_turn'] += 1
        tick = D.effect(RENEW, 0) + coef(RENEW, 'dot') * sim.p.healing_power
        st['renew_tick'] = tick
        st['renew'][ally] = [sim.t + D.duration(RENEW), 0.0]
        for i in range(1, 6):
            sim.at(3.0 * i, lambda s: s.heal('Renew', tick, can_crit=False))

    def holy_light(sim):
        heal_beaconed('Holy Light', direct(sim, HOLY_LIGHT))

    def chain_heal(sim):
        primary = direct(sim, CHAIN_HEAL)
        for n in range(CHAIN_TARGETS):
            sim.heal('Chain Heal', primary * CHAIN_JUMP ** n)
        if pick(1, 'Chain of Grace'):                       # on the vow (runes.cpp:4779)
            st['grace'] = sim.t + DAWN_CHARGE_S

    def pilgrimage(sim):
        st['pilgrim'] = True

    st['renew_tick'] = 0.0
    sim.every(ES_EVERY, es_tick)
    if pick(2, 'Shared Pilgrimage'):
        sim.every(PILGRIM_EVERY, pilgrimage)

    def rotation(sim):
        if not rune and not st['vowed']:
            st['vowed'] = True
            return lambda: sim.use('Beacon of Light', None)
        if rune and (not st['vowed'] or (pick(2, 'Passing the Torch') and sim.ready('Dawn Vow'))):
            vow(sim)                                        # off the global cooldown (90891: no GCD)
            sim.counts['Dawn Vow'] += 1
            sim.start_cooldown('Dawn Vow', TORCH_EVERY)
        if sim.ready('Holy Shock'):
            return lambda: sim.use('Holy Shock', holy_shock, cooldown=D.cooldown(HOLY_SHOCK))
        if rune:
            if sim.t + sim.gcd() >= st['mark_until'] and sim.ready('Judgement'):
                return lambda: sim.use('Judgement', judgement, cooldown=D.cooldown(JUDGEMENT))
            if pick(0, "Crusader's Flame") and sim.ready('Flame Shock') and sim.t >= st['flame_until'] - 1.0 \
                    and sim.t < st['mark_until']:
                return lambda: sim.use('Flame Shock', flame_shock, cooldown=D.cooldown(FLAME_SHOCK))
            if sim.ready('Crusader Strike') and sim.t < st['mark_until'] \
                    and sim.t - st['echo_at'] >= DAWN_EVERY - 1e-9:
                return lambda: sim.use('Crusader Strike', crusader_strike, cooldown=D.cooldown(CRUSADER_STRIKE))
            if pick(2, 'Searing Vow') and sim.ready('Lava Lash') and sim.t < st['mark_until'] \
                    and sim.t - st['echo_at'] >= DAWN_EVERY - 1e-9:
                return lambda: sim.use('Lava Lash', lava_lash, cooldown=D.cooldown(LAVA_LASH))
        if st['es_charges'] <= 0 and sim.ready('Earth Shield'):
            return lambda: sim.use('Earth Shield', earth_shield, cooldown=ES_EVERY)
        if sim.ready('Renew'):
            return lambda: sim.use('Renew', renew, cooldown=RENEW_EVERY)
        if rune:
            return lambda: sim.use('Chain Heal', chain_heal, cast=D.cast_time(CHAIN_HEAL))
        return lambda: sim.use('Holy Light', holy_light, cast=D.cast_time(HOLY_LIGHT))

    sim.run(rotation)
