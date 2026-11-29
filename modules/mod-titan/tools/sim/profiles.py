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


# Dixecups (melee damage): a two-hander (443-605, 3.30), 1028 attack power, no hit or expertise. The sheet shows 0.00%
# melee crit (being checked); modelled at what the core should give: 3.27% and Agility's (89 / 19.65 = 4.53%). Spell
# power (not on the sheet's Melee page): the Emberforged Hero's 2 an Intellect point and 0.25 a Spirit point.
DIXECUPS = Profile(
    name='Dixecups (melee)', level=LEVEL, strength=229, agility=89, stamina=548, intellect=525, spirit=193,
    armor=15924, attack_power=1028, weapon=(443, 605, 3.30), spell_power=525 * 2 + 193 * 0.25,
    healing_power=525 * 2 + 193 * 0.25, melee_crit=0.0327 + 89 / AGILITY_PER_CRIT / 100, spell_crit=0.05, haste=0.0,
    max_health=health(548), max_mana=mana(525),
    notes=['Level 60.', 'Melee crit modelled at 7.8%: the sheet shows 0.00% (being checked).',
           'Spell power not on the sheet: 2 an Intellect point and 0.25 a Spirit point (the Emberforged Hero).'])

# The healer: 2681 spell damage, 2658 healing, 23.27% spell crit, 160 haste rating (16% at 60), 381 mana per 5 sec.
# The Healer role heals 30% less (its aura): core heals take it, a rune's own heals (ignoring caster modifiers) don't.
HEALER = Profile(
    name='Healer', level=LEVEL, strength=117, agility=77, stamina=444, intellect=788, spirit=215, armor=3857,
    attack_power=117 * 2 + 77 * 2, spell_power=2681, healing_power=2658, spell_crit=0.2327, melee_crit=0.05,
    haste=160 / HASTE_RATING / 100, max_health=health(444), max_mana=mana(788), healing_done=0.7,
    weapon=(150, 250, 2.6), notes=['Level 60.'])

PROFILES = {'dixecups': DIXECUPS, 'healer': HEALER}
