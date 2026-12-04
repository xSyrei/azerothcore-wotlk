#!/usr/bin/env python3
"""Spells every Hero has (whatever they roll): data for patch_spells.py, which builds and writes them with the rest.

Emberforged Hero: the buff that makes every stat count for a classless Hero. The Hero's base class (the Paladin)
already turns Strength into 2 attack power and Agility into 1 ranged attack power; these auras add the rest:

- Agility: 2 attack power (as Strength) and 2 more ranged attack power (3 in all);
- Intellect: 3 ranged attack power, 2 spell power (damage and healing);
- Spirit: 0.25 spell power (damage and healing).

The buff you see (90600) and two hidden ones (90601, 90602: an aura holds at most three effects); 90602 also
cuts the pushback of being hit while casting to 10% of the usual. The server puts
all three on every Hero at login (hero_resources.cpp).

Roles (90603-90606), chosen in the Classless window (wildcard.cpp): a buff each, changing the threat the Hero causes
(all schools): Melee and Ranged -50%, Tank +200%, Healer unchanged. Tank also takes 5% less damage (all schools) and
has 5% more armor. No role has spell haste. (The healers' 30% less healing is their abilities' and runes' now,
whatever the role: rune_power.cpp.)

Prestigious (90607): the buff of a prestige run, until level 60 (prestige.cpp).

Poisons (90610): a passive, Wildcard's ability letting a Hero use the rogues' poisons (hero_equipment.cpp).
"""

EFFECT_APPLY_AURA = 6
AURA_DUMMY, AURA_MOD_THREAT = 4, 10
AURA_MOD_DAMAGE_PERCENT_TAKEN, AURA_MOD_RESISTANCE_PCT = 87, 101
AURA_REDUCE_PUSHBACK = 149
# The casters' (Ranged, Healer) 60% spell haste is gone.
# Being hit while casting delays a cast or shortens a channel by 10% of the usual (Heroes are pulled from far off
# and hit often: the full pushback left casters unable to finish a spell).
PUSHBACK_REDUCED_PCT = 90
ALL_SCHOOLS = 0x7F
SCHOOL_MASK_NORMAL = 0x1        # resistance of the physical school: armor
AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT, AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT = 174, 175
AURA_MOD_RANGED_ATTACK_POWER_OF_STAT_PERCENT, AURA_MOD_ATTACK_POWER_OF_STAT_PERCENT = 212, 268
STAT_AGILITY, STAT_INTELLECT, STAT_SPIRIT = 1, 3, 4
MAGIC_SCHOOLS = 0x7E
TARGET_UNIT_CASTER = 1
DURATION_INFINITE = 21
SELF_TEMPLATE = 26669           # Evasion: an aura on the caster (the buff you see)
SPELL_ATTR0_NO_AURA_CANCEL = 0x80000000
SPELL_ATTR0_DO_NOT_DISPLAY = 0x80        # not on the buff bar
SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD = 0x100000
ICON = 'Spell_Fire_Fire'           # the client's own fire icon


def aura(aura_type, pct, misc, misc_b=0):
    """An aura on the caster: pct% of a stat (misc, or misc_b for spell damage by school)."""
    return {'Effect': EFFECT_APPLY_AURA, 'Aura': aura_type, 'BasePoints': pct - 1, 'DieSides': 1,
            'MiscValue': misc, 'MiscValueB': misc_b, 'TargetA': TARGET_UNIT_CASTER, 'TargetB': 0, 'Amplitude': 0,
            'TriggerSpell': 0, 'RadiusIndex': 0, 'RealPointsPerLevel': 0.0}


# No class's spell family; free, instant, level 1, lasting until removed.
OWN = {'SpellFamilyName': 0, 'SpellFamilyFlags0': 0, 'SpellFamilyFlags1': 0, 'SpellFamilyFlags2': 0,
       'Category': 0, 'CategoryRecoveryTime': 0, 'RecoveryTime': 0, 'StartRecoveryCategory': 0,
       'StartRecoveryTime': 0, 'PowerType': 0, 'ManaCost': 0, 'ManaCostPercentage': 0, 'CastingTimeIndex': 1,
       'SpellVisual': 0, 'RangeIndex': 1, 'BaseLevel': 1, 'SpellLevel': 1, 'MaxLevel': 0,
       'DurationIndex': DURATION_INFINITE, 'ProcFlags': 0, 'ProcChance': 101}

# The buff's hidden halves: as the buff, not on the buff bar.
HIDDEN = {**OWN, 'Attributes': SPELL_ATTR0_NO_AURA_CANCEL | SPELL_ATTR0_DO_NOT_DISPLAY, 'AttributesEx': 0,
          'AttributesEx3': SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD}

SPELLS = [
    {
        'id': 90600, 'copy': SELF_TEMPLATE, 'name': 'Emberforged Hero', 'icon': ICON,
        'description': 'Strength and Agility each grant 2 attack power. Agility and Intellect each grant 3 ranged '
                       'attack power. Intellect grants 2 spell power, and Spirit 0.25.',
        'tooltip': 'Strength and Agility grant 2 attack power each. Agility and Intellect grant 3 ranged attack power '
                   'each. Intellect grants 2 spell power, Spirit 0.25.',
        'set': {**OWN, 'Attributes': SPELL_ATTR0_NO_AURA_CANCEL, 'AttributesEx': 0,
                'AttributesEx3': SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD},
        'clear': [1, 2, 3],
        'effects': {1: aura(AURA_MOD_ATTACK_POWER_OF_STAT_PERCENT, 200, STAT_AGILITY),
                    2: aura(AURA_MOD_RANGED_ATTACK_POWER_OF_STAT_PERCENT, 200, STAT_AGILITY),
                    3: aura(AURA_MOD_RANGED_ATTACK_POWER_OF_STAT_PERCENT, 300, STAT_INTELLECT)},
    },
    {
        # Built as the buff you see (passive copies of a talent's spell never took on a Hero: no spell power came of
        # Intellect or Spirit), only hidden.
        'id': 90601, 'copy': SELF_TEMPLATE, 'name': 'Emberforged Hero', 'icon': ICON, 'description': '',
        'set': HIDDEN,
        'clear': [1, 2, 3],
        'effects': {1: aura(AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT, 200, MAGIC_SCHOOLS, STAT_INTELLECT),
                    2: aura(AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT, 25, MAGIC_SCHOOLS, STAT_SPIRIT),
                    3: aura(AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT, 200, STAT_INTELLECT)},
    },
    {
        'id': 90602, 'copy': SELF_TEMPLATE, 'name': 'Emberforged Hero', 'icon': ICON, 'description': '',
        'set': HIDDEN,
        'clear': [1, 2, 3],
        'effects': {1: aura(AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT, 25, STAT_SPIRIT),
                    2: aura(AURA_REDUCE_PUSHBACK, PUSHBACK_REDUCED_PCT, 0)},
    },
]


def role(spell_id, name, icon, threat, text, extra=()):
    """A role's buff: threat% more threat from all schools (0: a dummy, nothing changed), then the extra effects."""
    effect = aura(AURA_MOD_THREAT, threat, ALL_SCHOOLS) if threat else aura(AURA_DUMMY, 1, 0)
    return {'id': spell_id, 'copy': SELF_TEMPLATE, 'name': f'Role: {name}', 'icon': icon,
            'description': f'{text} Chosen in the Classless window.', 'tooltip': text,
            'set': {**OWN, 'Attributes': SPELL_ATTR0_NO_AURA_CANCEL, 'AttributesEx': 0,
                    'AttributesEx3': SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD},
            'clear': [1, 2, 3],
            'effects': {1: effect, **{index + 2: extra_effect for index, extra_effect in enumerate(extra)}}}


# (id, name, icon, threat %): the order of Wildcard::Role (wildcard.h), from 1.
ROLES = [
    (90603, 'Melee', 'Ability_DualWield', -50),
    (90604, 'Ranged', 'Spell_Fire_FlameBolt', -50),
    (90605, 'Healer', 'Spell_Holy_FlashHeal', 0),
    (90606, 'Tank', 'Ability_Warrior_DefensiveStance', 200),
]
# The Tank's more: 5% less damage taken, 5% more armor. The Healer's: 60% spell haste (cast times 1 / 1.6 of the usual;
# taken away with the healer nerfs, given back with their revert).
AURA_HASTE_SPELLS = 216
HEALER_HASTE_PCT = 60
TANK_EXTRA = (aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -5, ALL_SCHOOLS),
              aura(AURA_MOD_RESISTANCE_PCT, 5, SCHOOL_MASK_NORMAL))
HEALER_EXTRA = (aura(AURA_HASTE_SPELLS, HEALER_HASTE_PCT, 0),)
EXTRAS = {'Tank': (TANK_EXTRA, ' Damage taken reduced by 5%, armor increased by 5%.'),
          'Healer': (HEALER_EXTRA, f' Spell haste increased by {HEALER_HASTE_PCT}%.')}
SPELLS += [role(spell_id, name, icon, threat,
                (f'Threat caused {"reduced" if threat < 0 else "increased"} by {abs(threat)}%.' if threat
                 else 'Threat caused unchanged.') + EXTRAS.get(name, ((), ''))[1],
                EXTRAS.get(name, ((), ''))[0])
           for spell_id, name, icon, threat in ROLES]

# Prestigious (90607): during a prestige run, until level 60 (prestige.cpp, which grants the bonus itself: every
# experience source, OnPlayerGiveXP). The aura only shows it.
PRESTIGE_ICON = 'INV_Emberforge_Emberspark'
SPELLS.append({
    'id': 90607, 'copy': SELF_TEMPLATE, 'name': 'Prestigious', 'icon': PRESTIGE_ICON,
    'description': 'Experience gained increased by 10% until level 60. Granted by a prestige.',
    'tooltip': 'Experience gained increased by 10% until level 60.',
    'set': {**OWN, 'Attributes': SPELL_ATTR0_NO_AURA_CANCEL, 'AttributesEx': 0,
            'AttributesEx3': SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD},
    'clear': [1, 2, 3],
    'effects': {1: aura(AURA_DUMMY, 10, 0)},
})

# Item use (90608): the spell the Smoldering Adventurer's Cache and the Titan Tomes carry. Their scripts do the work
# (smoldering_cache.cpp, item_titan_tomes.cpp) and end the client's cast; the spell is instant, shows nothing and is
# used on the move. (The cast-time spell they carried before left the client casting until the Hero moved.)
EFFECT_DUMMY = 3
SPELLS.append({
    'id': 90608, 'copy': SELF_TEMPLATE, 'name': 'Use', 'icon': ICON, 'description': '', 'tooltip': '',
    'set': {**OWN, 'Attributes': 0, 'AttributesEx': 0, 'AttributesEx3': 0, 'CastingTimeIndex': 1, 'DurationIndex': 0,
            'SpellVisual': 0, 'InterruptFlags': 0, 'AuraInterruptFlags': 0, 'ChannelInterruptFlags': 0,
            'RecoveryTime': 0, 'CategoryRecoveryTime': 0, 'StartRecoveryTime': 0, 'StartRecoveryCategory': 0},
    'clear': [1, 2, 3],
    'effects': {1: {'Effect': EFFECT_DUMMY, 'BasePoints': 0, 'DieSides': 1, 'TargetA': TARGET_UNIT_CASTER}},
})

# Fel Armor's healing (90609): Fel Armor (every rank) adds spell damage only (30% of Spirit, and its flat bonus),
# though its tooltip says spell power; this hidden aura, kept on with it (hero_resources.cpp,
# spell_titan_fel_armor_healing), adds as much healing: the same share of Spirit and the same flat amount.
AURA_MOD_HEALING_DONE, AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT, STAT_SPIRIT = 135, 175, 4
SPELLS.append({
    'id': 90609, 'copy': SELF_TEMPLATE, 'name': 'Fel Armor', 'icon': ICON, 'description': '', 'tooltip': '',
    'set': HIDDEN,
    'clear': [1, 2, 3],
    'effects': {1: aura(AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT, 30, STAT_SPIRIT),
                2: aura(AURA_MOD_HEALING_DONE, 1, 0)},
})

# Poisons (90610): Wildcard's ability (wildcard.cpp), for a Hero knowing any Rogue ability: the rogues' poisons
# (their items name the Rogue alone) become the Hero's (hero_class.sql, hero_equipment.cpp). A passive (Dual Wield's
# row: shown in the spellbook as a passive) whose aura does nothing; the server checks for the spell.
DUAL_WIELD = 674
SPELL_ATTR0_IS_ABILITY, SPELL_ATTR0_PASSIVE = 0x10, 0x40
POISONS_ICON = 'Trade_BrewPoison'       # the game's own Poisons skill's
SPELLS.append({
    'id': 90610, 'copy': DUAL_WIELD, 'name': 'Poisons', 'rank': 'Passive', 'icon': POISONS_ICON,
    'description': 'Lets you coat your weapons with the rogues\' poisons: Instant, Deadly, Wound, Crippling, '
                   'Mind-numbing and Anesthetic Poison, sold by poison vendors.',
    'tooltip': '',
    'set': {**OWN, 'Attributes': SPELL_ATTR0_IS_ABILITY | SPELL_ATTR0_PASSIVE, 'AttributesEx': 0,
            'AttributesEx3': SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD, 'BaseLevel': 20, 'SpellLevel': 20},
    'clear': [1, 2, 3],
    'effects': {1: aura(AURA_DUMMY, 1, 0)},
})

# The Void Elf's racials (race 9, patch_void_elf.py; taught at login by void_elf.cpp): Spatial Rift (94600: the
# script opens the rift, sends it ahead and steps through on the second cast, then starts its 2 min cooldown),
# Entropic Embrace (94601, a proc: spell_proc's 1.5 a minute; 94602 its 12 sec of 5% more damage and healing), Chill
# of Night (94603: 1% less Shadow damage taken), Preternatural Calm (94604: no pushback; with the Hero's own 90% the
# total passes 100), Ethereal Connection (94605: transmogrification 50% cheaper; taught only once transmogrification
# exists, void_elf.cpp's ETHEREAL_CONNECTION).
AURA_PROC_TRIGGER_SPELL, AURA_MOD_DAMAGE_PERCENT_DONE, AURA_MOD_HEALING_DONE_PERCENT = 42, 79, 136
EFFECT_DUMMY = 3
SHADOW = 0x20
DURATION_12S = 29
# Spells and abilities dealing damage or healing (melee and ranged abilities, harmful and helpful spells).
PROC_DONE_ABILITIES_AND_SPELLS = 0x10 | 0x100 | 0x4000 | 0x10000
# Entropic Embrace's, Chill of Night's and Ethereal Connection's: retail's (icons/spells/); Spatial Rift and
# Preternatural Calm the client's own.
SPATIAL_RIFT_ICON, ENTROPIC_ICON, CHILL_ICON, CALM_ICON, ETHEREAL_ICON = (
    'Spell_Shadow_DemonicCircleTeleport', 'Ability_Racial_EntropicEmbrace', 'Ability_Racial_ChillofNight',
    'Spell_Nature_Sleep', 'Ability_Racial_EtherealConnection')
RACIAL = {**OWN, 'Attributes': SPELL_ATTR0_IS_ABILITY | SPELL_ATTR0_PASSIVE, 'AttributesEx': 0,
          'AttributesEx3': SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD}


def racial(spell_id, name, icon, text, effects):
    """A passive racial: shown in the spellbook as a passive, its aura always on."""
    return {'id': spell_id, 'copy': DUAL_WIELD, 'name': name, 'rank': 'Racial', 'icon': icon, 'description': text,
            'tooltip': '', 'set': RACIAL, 'clear': [1, 2, 3], 'effects': effects}


SPELLS += [
    {'id': 94600, 'copy': SELF_TEMPLATE, 'name': 'Spatial Rift', 'rank': 'Racial', 'icon': SPATIAL_RIFT_ICON,
     'description': 'Tear a rift in space that drifts ahead of you, up to 35 yards. Activate Spatial Rift again '
                    'within 8 sec to step through it. Moving too far from the rift makes it collapse.',
     'tooltip': '',
     'set': {**OWN, 'Attributes': SPELL_ATTR0_IS_ABILITY, 'AttributesEx': 0, 'AttributesEx3': 0,
             'DurationIndex': 0},
     'clear': [2, 3],
     'effects': {1: {'Effect': EFFECT_DUMMY, 'Aura': 0, 'BasePoints': 0, 'DieSides': 1, 'RealPointsPerLevel': 0.0,
                     'TargetA': TARGET_UNIT_CASTER, 'TargetB': 0}}},
    racial(94601, 'Entropic Embrace', ENTROPIC_ICON,
           'Your spells and abilities have a chance to wrap you in the Void, increasing your damage and healing '
           'by 5% for 12 sec.',
           {1: {**aura(AURA_PROC_TRIGGER_SPELL, 100, 0), 'TriggerSpell': 94602}}),
    {**racial(94602, 'Entropic Embrace', ENTROPIC_ICON, 'Damage and healing increased by 5%.',
              {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 5, ALL_SCHOOLS), 2: aura(AURA_MOD_HEALING_DONE_PERCENT, 5, 0)}),
     'rank': '', 'tooltip': 'Damage and healing increased by 5%.',
     'set': {**OWN, 'Attributes': 0, 'AttributesEx': 0, 'AttributesEx3': 0, 'DurationIndex': DURATION_12S}},
    racial(94603, 'Chill of Night', CHILL_ICON, 'Shadow damage taken reduced by 1%.',
           {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -1, SHADOW)}),
    racial(94604, 'Preternatural Calm', CALM_ICON, 'Your spellcasting is never delayed by taking damage.',
           {1: aura(AURA_REDUCE_PUSHBACK, 100, 0)}),
    racial(94605, 'Ethereal Connection', ETHEREAL_ICON, 'Transmogrification costs 50% less.',
           {1: aura(AURA_DUMMY, 50, 0)}),
]
SPELLS[[_s['id'] for _s in SPELLS].index(94601)]['set'] = {**RACIAL, 'ProcFlags': PROC_DONE_ABILITIES_AND_SPELLS,
                                                            'ProcChance': 100}

# The spellbook's class tab (interface/spell_classes.py, build_patch.py), and the spells of no class: the General tab
# (the Void Elf's racials, the Spellblade's Bind Spell School).
SPELL_CLASSES = {90610: 'ROGUE'}
GENERAL_SPELLS = set(range(94600, 94606)) | {94510}

ICONS = [ICON] + [icon for _, _, icon, _ in ROLES] + [PRESTIGE_ICON, POISONS_ICON, SPATIAL_RIFT_ICON, ENTROPIC_ICON,
                                                       CHILL_ICON, CALM_ICON, ETHEREAL_ICON]
