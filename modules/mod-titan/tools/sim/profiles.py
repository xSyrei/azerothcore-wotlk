"""The Heroes the simulator plays: from character sheets (their numbers include gear, buffs and talents).

Level 60, Emberforge's level cap. At 60 (gtCombatRatings): 14 crit rating a percent, 10 haste rating, 10 melee and 8
spell hit rating. The Hero is a Paladin underneath (gtChanceToMeleeCrit: 3.27% base and 19.65 Agility a percent).
Health: the level's base (player_class_stats: 1381) and the core's 20 + 10 a Stamina point past 20; mana: base 1512
and 15 an Intellect point past 20.
"""

from engine import Profile

LEVEL = 60
HASTE_RATING, CRIT_RATING = 10.0, 14.0
AGILITY_PER_CRIT = 19.65


def health(stamina, base=1381):
    return base + 20 + max(0.0, stamina - 20) * 10


def mana(intellect, base=1512):
    return base + 20 + max(0.0, intellect - 20) * 15


# Dixecups (a hybrid: melee and caster): a two-hander (443-605, 3.30), 1028 attack power, 1797 spell damage, 1724
# healing, 22.19% spell crit, no hit, expertise or haste. The sheet shows 0.00% melee crit (being checked: .critinfo);
# modelled at what the core should give: 3.27% and Agility's (89 / 19.65 = 4.53%).
DIXECUPS = Profile(
    name='Dixecups (hybrid)', level=LEVEL, strength=229, agility=89, stamina=548, intellect=525, spirit=193,
    armor=15924, attack_power=1028, weapon=(443, 605, 3.30), spell_power=1797, healing_power=1724,
    melee_crit=0.0327 + 89 / AGILITY_PER_CRIT / 100, spell_crit=0.2219, haste=0.0,
    max_health=health(548), max_mana=mana(525),
    notes=['Level 60.', 'Melee crit modelled at 7.8%: the sheet shows 0.00% (being checked).'])

# The healer: 2681 spell damage, 2658 healing, 23.27% spell crit, 160 haste rating (16% at 60), 381 mana per 5 sec.
# The Healer role heals 30% less (its aura): core heals take it, a rune's own heals (ignoring caster modifiers) don't.
HEALER = Profile(
    name='Healer', level=LEVEL, strength=117, agility=77, stamina=444, intellect=788, spirit=215, armor=3857,
    attack_power=117 * 2 + 77 * 2, spell_power=2681, healing_power=2658, spell_crit=0.2327, melee_crit=0.05,
    haste=160 / HASTE_RATING / 100, max_health=health(444), max_mana=mana(788), healing_done=0.7,
    weapon=(150, 250, 2.6), notes=['Level 60.'])

# Dixecups geared like the healer, to compare every damage rune on one Hero (TITAN_SIM_PROFILE=equal): the healer's
# 2681 spell damage is 1.49 times Dixecups' 1797, so his attack power, spell damage, healing and weapon's attack power
# share scale by that; his melee crit matches the healer's spell crit, and he has the healer's 16% haste.
EQUAL_SCALE = 2681 / 1797
_bare = [w - DIXECUPS.attack_power / 14.0 * DIXECUPS.weapon[2] for w in DIXECUPS.weapon[:2]]
EQUAL = Profile(
    name='Equal gear', level=LEVEL, strength=229, agility=89, stamina=548, intellect=525, spirit=193,
    armor=15924, attack_power=DIXECUPS.attack_power * EQUAL_SCALE,
    weapon=tuple(b + DIXECUPS.attack_power * EQUAL_SCALE / 14.0 * DIXECUPS.weapon[2] for b in _bare)
    + (DIXECUPS.weapon[2],),
    spell_power=2681, healing_power=1724 * EQUAL_SCALE, melee_crit=0.2327, spell_crit=0.2327,
    haste=HEALER.haste, max_health=health(548), max_mana=mana(525),
    notes=['Level 60.', "Dixecups at the healer's gear budget: every damage rune on one Hero."])

# A pure physical Hero at the same budget (TITAN_SIM_PROFILE=striker): the healer's spell damage as attack power at
# gear's rate (scaled_gear.py: Hunt's 14532 attack power to Sorcerer's 6153 spell power, about 2.36 a point; 2 here,
# Wrath's own), no spell damage.
STRIKER = Profile(
    name='Striker', level=LEVEL, strength=229, agility=300, stamina=548, intellect=100, spirit=100,
    armor=15924, attack_power=2681 * 2,
    weapon=tuple(b + 2681 * 2 / 14.0 * DIXECUPS.weapon[2] for b in _bare) + (DIXECUPS.weapon[2],),
    spell_power=0, healing_power=0, melee_crit=0.2327, spell_crit=0.10,
    haste=HEALER.haste, max_health=health(548), max_mana=mana(100),
    notes=['Level 60.', "The healer's budget as attack power: a pure physical Hero."])

# The controlled test (TITAN_SIM_CONTROL=1): every rune of a role on one sheet. Melee 3500 attack power (a two-hander,
# its damage from it), ranged 3000 spell power, healer 3000 spell power (the healer nerfs reverted: no -30%), tank
# 30,000 armor with 25% dodge, parry and block. Crit 23.27% and 16% haste for all (the healer's sheet). The hybrid
# runes (their damage from both: CONTROL_HYBRID_RUNES) get the melee sheet with 3000 spell power too.
CONTROL = __import__('os').environ.get('TITAN_SIM_CONTROL') == '1'
CONTROL_MELEE = Profile(
    name='Control: melee (3500 AP)', level=LEVEL, strength=229, agility=300, stamina=548, intellect=100, spirit=100,
    armor=15924, attack_power=3500,
    weapon=tuple(b + 3500 / 14.0 * DIXECUPS.weapon[2] for b in _bare) + (DIXECUPS.weapon[2],),
    spell_power=0, healing_power=0, melee_crit=0.2327, spell_crit=0.10, haste=HEALER.haste,
    max_health=health(548), max_mana=mana(100), notes=['Level 60.', 'Controlled test: 3500 attack power.'])
CONTROL_HYBRID = Profile(
    name='Control: hybrid (3500 AP, 3000 SP)', level=LEVEL, strength=229, agility=300, stamina=548, intellect=400,
    spirit=100, armor=15924, attack_power=3500, weapon=CONTROL_MELEE.weapon, spell_power=3000, healing_power=3000,
    melee_crit=0.2327, spell_crit=0.2327, haste=HEALER.haste, max_health=health(548), max_mana=mana(400),
    notes=['Level 60.', 'Controlled test: a hybrid rune, 3500 attack power and 3000 spell power.'])
CONTROL_RANGED = Profile(
    name='Control: ranged (3000 SP)', level=LEVEL, strength=117, agility=77, stamina=444, intellect=788, spirit=215,
    armor=3857, attack_power=117 * 2 + 77 * 2, spell_power=3000, healing_power=3000, spell_crit=0.2327,
    melee_crit=0.05, haste=HEALER.haste, max_health=health(444), max_mana=mana(788), weapon=(150, 250, 2.6),
    notes=['Level 60.', 'Controlled test: 3000 spell power.'])
CONTROL_HEALER = Profile(
    name='Control: healer (3000 SP)', level=LEVEL, strength=117, agility=77, stamina=444, intellect=788, spirit=215,
    armor=3857, attack_power=117 * 2 + 77 * 2, spell_power=3000, healing_power=3000, spell_crit=0.2327,
    melee_crit=0.05, haste=HEALER.haste, max_health=health(444), max_mana=mana(788), healing_done=1.0,
    weapon=(150, 250, 2.6), notes=['Level 60.', 'Controlled test: 3000 spell power, no healer cut.'])
CONTROL_TANK = Profile(
    name='Control: tank (30,000 armor, 25% dodge/parry/block)', level=LEVEL, strength=229, agility=89, stamina=548,
    intellect=525, spirit=193, armor=30000, attack_power=DIXECUPS.attack_power, weapon=DIXECUPS.weapon,
    spell_power=DIXECUPS.spell_power, healing_power=DIXECUPS.healing_power, melee_crit=DIXECUPS.melee_crit,
    spell_crit=DIXECUPS.spell_crit, max_health=health(548), max_mana=mana(525), dodge=0.25, parry=0.25, block=0.25,
    notes=['Level 60.', 'Controlled test: 30,000 armor, 25% dodge, parry and block.'])
CONTROL_HYBRID_RUNES = {"Ember's Wrath", 'Sanctified Paragon', 'Stormbound Conduit', 'Stormreaver', 'Spellblade',
                        'Void Knight', 'Howling North', 'Whitefang', 'Duelist', 'Spectral Blade', 'Wild Hunt'}

PROFILES = {'dixecups': DIXECUPS, 'healer': HEALER, 'equal': EQUAL, 'striker': STRIKER,
            'control_melee': CONTROL_MELEE, 'control_hybrid': CONTROL_HYBRID, 'control_ranged': CONTROL_RANGED,
            'control_healer': CONTROL_HEALER, 'control_tank': CONTROL_TANK}


def control_profile(module):
    """The controlled test's sheet for a rune module: by role, damage by what its damage scales on."""
    if module.ROLE == 'heal':
        return CONTROL_HEALER
    if module.ROLE == 'tank':
        return CONTROL_TANK
    if module.NAME in CONTROL_HYBRID_RUNES:
        return CONTROL_HYBRID
    return CONTROL_MELEE if module.PROFILE == 'striker' or module.NAME == 'Trueshot' else CONTROL_RANGED


# The melee Hero the physical runes copy (a Cat, a bow, daggers): Dixecups, or the forced profile's (the controlled
# test's melee sheet).
MELEE = CONTROL_MELEE if CONTROL else PROFILES.get(__import__('os').environ.get('TITAN_SIM_PROFILE', ''), DIXECUPS)
# The hybrid runes' melee Hero (both attack power and spell power): the controlled test's hybrid sheet.
MELEE_HYBRID = CONTROL_HYBRID if CONTROL else MELEE
