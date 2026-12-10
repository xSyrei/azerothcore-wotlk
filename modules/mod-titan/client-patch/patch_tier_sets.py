"""Firepit Tier II's tier sets' bonuses (WoW 3.3.5a Spell.dbc rows, through patch_spells.py).

The sets (tools/scaling/firepit_gear.py TIER_SETS: their pieces and ItemSet rows) each give three bonuses, at 2, 4 and
6 pieces worn: passive spells the game puts on the wearer (ItemSet SetSpellID). Four spells a set, from
SET_SPELL_FIRST: the 2, 4 and 6 piece bonuses, then the 6 piece bonus's helper (its buff, ward or heal over time).
Most are the game's own auras; the 6 piece procs are spell_proc rows (data/sql/db-world/titan_tier_sets.sql), and the
Unbreaking Guard's ward and the Unyielding Medic's heal over time are sized by src/tier_sets.cpp.
"""

from patch_runes import DURATION_6S, DURATION_8S, HIDDEN, aura, buff, absorb, periodic_heal

SET_SPELL_FIRST = 94715         # tools/scaling/firepit_gear.py's
AURA_DUMMY, AURA_PROC_TRIGGER_SPELL, AURA_MOD_DAMAGE_PERCENT_TAKEN = 4, 42, 87
AURA_MOD_SPELL_CRIT_CHANCE, AURA_MOD_DAMAGE_PERCENT_DONE, AURA_MOD_HEALING_DONE_PERCENT = 57, 79, 136
AURA_MOD_TOTAL_STAT_PERCENTAGE, AURA_MOD_MELEE_HASTE, AURA_MOD_RANGED_HASTE = 137, 138, 140
AURA_MOD_RANGED_ATTACK_POWER_PCT, AURA_HASTE_SPELLS, AURA_MOD_CRIT_PCT = 167, 216, 290
AURA_ADD_PCT_MODIFIER, SPELLMOD_GLOBAL_COOLDOWN = 108, 21
ALL_FLAGS = (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF)   # family 0's modifiers reach every family's spells
PHYSICAL, MAGIC, ALL_SCHOOLS = 0x1, 0x7E, 0x7F
STAT_STAMINA = 2
DURATION_INFINITE = 21
# What the 6 piece bonuses proc on (spell_proc narrows it to critical strikes, or to avoided attacks).
PROC_DONE_MELEE = 0x4 | 0x10                # auto attacks and melee abilities
PROC_TAKEN_MELEE = 0x8 | 0x20               # struck in melee (dodged, parried or blocked: spell_proc)
PROC_DONE_SPELLS = 0x10000                  # harmful spells
PROC_DONE_HEALS = 0x400 | 0x4000            # helpful spells (heals)
PROC_DONE_RANGED = 0x40 | 0x100             # ranged auto attacks and shots

ICONS = ['Ability_Warrior_BloodFrenzy', 'Ability_Warrior_ShieldWall', 'Spell_Arcane_ArcanePotency',
         'Spell_Holy_Renew', 'Ability_Hunter_SteadyShot']
CONTENDER_ICON, GUARD_ICON, SCHOLAR_ICON, MEDIC_ICON, SNIPER_ICON = ICONS


def bonus(spell_id, icon, text, effects, proc_flags=0):
    """A set bonus: a passive aura the set puts on its wearer (the tooltip's "Set:" line is its description)."""
    spell = buff(spell_id, 'Set Bonus', icon, text, DURATION_INFINITE, effects)
    spell['set'] = {**HIDDEN, 'Attributes': HIDDEN['Attributes'] | 0x40, 'DurationIndex': DURATION_INFINITE,
                    'ProcFlags': proc_flags, 'ProcChance': 100 if proc_flags else 101}
    spell['tooltip'] = ''
    return spell


def proc(spell_id, icon, text, trigger, proc_flags):
    return bonus(spell_id, icon, text, {1: {**aura(AURA_PROC_TRIGGER_SPELL, 1, 0), 'TriggerSpell': trigger}},
                 proc_flags)


def scripted(spell_id, icon, text, value, proc_flags):
    return bonus(spell_id, icon, text, {1: aura(AURA_DUMMY, value, 0)}, proc_flags)


S = SET_SPELL_FIRST
SPELLS = [
    # Bloodied Contender (Melee)
    bonus(S + 0, CONTENDER_ICON, 'Increases your physical damage by 4%.',
          {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 4, PHYSICAL)}),
    bonus(S + 1, CONTENDER_ICON, 'Increases your critical strike chance by 3%.', {1: aura(AURA_MOD_CRIT_PCT, 3, 0)}),
    proc(S + 2, CONTENDER_ICON, 'Your melee critical strikes send you into a Blood Frenzy, increasing your attack '
         'speed by 15% for 8 sec.', S + 3, PROC_DONE_MELEE),
    buff(S + 3, 'Blood Frenzy', CONTENDER_ICON, 'Attack speed increased by 15%.', DURATION_8S,
         {1: aura(AURA_MOD_MELEE_HASTE, 15, 0)}),
    # Unbreaking Guard (Tank)
    bonus(S + 4, GUARD_ICON, 'Increases your Stamina by 6%.', {1: aura(AURA_MOD_TOTAL_STAT_PERCENTAGE, 6,
                                                                       STAT_STAMINA)}),
    bonus(S + 5, GUARD_ICON, 'Reduces all damage you take by 4%.',
          {1: aura(AURA_MOD_DAMAGE_PERCENT_TAKEN, -4, ALL_SCHOOLS)}),
    scripted(S + 6, GUARD_ICON, 'When you dodge, parry or block an attack, a ward absorbs damage equal to 4% of '
             'your maximum health for 8 sec. Can occur once every 6 sec.', 4, PROC_TAKEN_MELEE),
    {**absorb(S + 7, 'Unbreaking Ward', GUARD_ICON, DURATION_8S), 'description': 'Absorbs damage.'},
    # Brilliant Scholar (Caster)
    bonus(S + 8, SCHOLAR_ICON, 'Increases your spell damage by 4%.', {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 4, MAGIC)}),
    # The server halves the global cooldown itself (src/tier_sets.cpp: past the game's 1 sec floor); the modifier is
    # the client's prediction of it.
    bonus(S + 9, SCHOLAR_ICON, 'Your spells\' global cooldowns are reduced by 50%, to as low as 0.5 sec.',
          {1: {**aura(AURA_ADD_PCT_MODIFIER, -50, SPELLMOD_GLOBAL_COOLDOWN), 'Mask': ALL_FLAGS}}),
    proc(S + 10, SCHOLAR_ICON, 'Your spell critical strikes grant Brilliance, increasing your spell damage by 10% '
         'for 8 sec.', S + 11, PROC_DONE_SPELLS),
    buff(S + 11, 'Brilliance', SCHOLAR_ICON, 'Spell damage increased by 10%.', DURATION_8S,
         {1: aura(AURA_MOD_DAMAGE_PERCENT_DONE, 10, MAGIC)}),
    # Unyielding Medic (Healer)
    bonus(S + 12, MEDIC_ICON, 'Increases your healing done by 4%.', {1: aura(AURA_MOD_HEALING_DONE_PERCENT, 4, 0)}),
    bonus(S + 13, MEDIC_ICON, 'Increases your spell critical strike chance by 4%.',
          {1: aura(AURA_MOD_SPELL_CRIT_CHANCE, 4, 0)}),
    scripted(S + 14, MEDIC_ICON, 'Your critical heals also restore 20% of the amount healed over 6 sec.', 20,
             PROC_DONE_HEALS),
    periodic_heal(S + 15, 'Unyielding Mending', MEDIC_ICON, 'Healing every second.', DURATION_6S),
    # Trained Sniper (Ranged)
    bonus(S + 16, SNIPER_ICON, 'Increases your ranged attack power by 6%.',
          {1: aura(AURA_MOD_RANGED_ATTACK_POWER_PCT, 6, 0)}),
    bonus(S + 17, SNIPER_ICON, 'Increases your critical strike chance by 3%.', {1: aura(AURA_MOD_CRIT_PCT, 3, 0)}),
    proc(S + 18, SNIPER_ICON, 'Your ranged critical strikes grant Steady Aim, increasing your ranged attack speed '
         'by 15% for 8 sec.', S + 19, PROC_DONE_RANGED),
    buff(S + 19, 'Steady Aim', SNIPER_ICON, 'Ranged attack speed increased by 15%.', DURATION_8S,
         {1: aura(AURA_MOD_RANGED_HASTE, 15, 0)}),
]

# The Brilliant Scholar's 4 piece reaches every class's spells: its own family is none (family 0's modifiers apply to
# every family's spells, the server's and the engine's alike).
for _spell in SPELLS:
    if _spell['id'] == S + 9:
        _spell['set'] = {**_spell['set'], 'SpellFamilyName': 0}

# Hit Chance, the gear's white stat (tools/scaling/scaled_gear.py HIT): the wearer's total in one hidden passive aura,
# melee and ranged (54) and spells (55); src/hit_chance.cpp sets both amounts from what they wear.
HIT_CHANCE_SPELL = 94740
AURA_MOD_HIT_CHANCE, AURA_MOD_SPELL_HIT_CHANCE = 54, 55
SPELLS.append({**bonus(HIT_CHANCE_SPELL, SCHOLAR_ICON, 'Hit Chance from your gear.',
                       {1: aura(AURA_MOD_HIT_CHANCE, 0, 0), 2: aura(AURA_MOD_SPELL_HIT_CHANCE, 0, ALL_SCHOOLS)}),
               'name': 'Hit Chance'})
SPELLS[-1]['set'] = {**SPELLS[-1]['set'], 'SpellFamilyName': 0}
