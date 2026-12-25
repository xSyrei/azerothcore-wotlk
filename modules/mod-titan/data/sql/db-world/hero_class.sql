-- Classless "Hero": every character is created as the hidden base class (Paladin, ID 2),
-- renamed "Hero" on the client by the client patch (see modules/mod-titan/client-patch).
-- Paladin was already allowed for Human, Dwarf, Blood Elf and Draenei; this opens it to the
-- other six races.
SET @HERO := 2;

-- Every Alliance Hero starts in Northshire Valley at the Human's start, every Horde Hero in the Valley of Trials at
-- the Orc's (the hearthstone's first home and a prestige's trip home follow: both read this table). Portals there
-- lead to the other starting areas (titan_start_portals.sql). The Human's row is the stock Paladin row (base data),
-- the Void Elf's in titan_void_elf.sql; the Dwarf's, Blood Elf's and Draenei's stock Paladin rows are replaced here.
DELETE FROM `playercreateinfo` WHERE `class` = @HERO AND `race` IN (2, 3, 4, 5, 6, 7, 8, 10, 11);
INSERT INTO `playercreateinfo` (`race`, `class`, `map`, `zone`, `position_x`, `position_y`, `position_z`, `orientation`) VALUES
(2, @HERO, 1, 14, -618.518, -4251.67, 38.718, 0),
(3, @HERO, 0, 12, -8949.95, -132.493, 83.5312, 0),
(4, @HERO, 0, 12, -8949.95, -132.493, 83.5312, 0),
(5, @HERO, 1, 14, -618.518, -4251.67, 38.718, 0),
(6, @HERO, 1, 14, -618.518, -4251.67, 38.718, 0),
(7, @HERO, 0, 12, -8949.95, -132.493, 83.5312, 0),
(8, @HERO, 1, 14, -618.518, -4251.67, 38.718, 0),
(10, @HERO, 1, 14, -618.518, -4251.67, 38.718, 0),
(11, @HERO, 0, 12, -8949.95, -132.493, 83.5312, 0);

-- The client's starting outfits only cover the original Paladin races, so the new
-- combinations get a basic kit: shirt, pants, boots, a mace and a Hearthstone.
DELETE FROM `playercreateinfo_item` WHERE `class` = @HERO AND `race` IN (2, 4, 5, 6, 7, 8);
INSERT INTO `playercreateinfo_item` (`race`, `class`, `itemid`, `amount`, `Note`) VALUES
(2, @HERO, 38, 1, 'Hero starter kit: Recruit''s Shirt'),
(2, @HERO, 39, 1, 'Hero starter kit: Recruit''s Pants'),
(2, @HERO, 40, 1, 'Hero starter kit: Recruit''s Boots'),
(2, @HERO, 36, 1, 'Hero starter kit: Worn Mace'),
(2, @HERO, 6948, 1, 'Hero starter kit: Hearthstone'),
(4, @HERO, 38, 1, 'Hero starter kit: Recruit''s Shirt'),
(4, @HERO, 39, 1, 'Hero starter kit: Recruit''s Pants'),
(4, @HERO, 40, 1, 'Hero starter kit: Recruit''s Boots'),
(4, @HERO, 36, 1, 'Hero starter kit: Worn Mace'),
(4, @HERO, 6948, 1, 'Hero starter kit: Hearthstone'),
(5, @HERO, 38, 1, 'Hero starter kit: Recruit''s Shirt'),
(5, @HERO, 39, 1, 'Hero starter kit: Recruit''s Pants'),
(5, @HERO, 40, 1, 'Hero starter kit: Recruit''s Boots'),
(5, @HERO, 36, 1, 'Hero starter kit: Worn Mace'),
(5, @HERO, 6948, 1, 'Hero starter kit: Hearthstone'),
(6, @HERO, 38, 1, 'Hero starter kit: Recruit''s Shirt'),
(6, @HERO, 39, 1, 'Hero starter kit: Recruit''s Pants'),
(6, @HERO, 40, 1, 'Hero starter kit: Recruit''s Boots'),
(6, @HERO, 36, 1, 'Hero starter kit: Worn Mace'),
(6, @HERO, 6948, 1, 'Hero starter kit: Hearthstone'),
(7, @HERO, 38, 1, 'Hero starter kit: Recruit''s Shirt'),
(7, @HERO, 39, 1, 'Hero starter kit: Recruit''s Pants'),
(7, @HERO, 40, 1, 'Hero starter kit: Recruit''s Boots'),
(7, @HERO, 36, 1, 'Hero starter kit: Worn Mace'),
(7, @HERO, 6948, 1, 'Hero starter kit: Hearthstone'),
(8, @HERO, 38, 1, 'Hero starter kit: Recruit''s Shirt'),
(8, @HERO, 39, 1, 'Hero starter kit: Recruit''s Pants'),
(8, @HERO, 40, 1, 'Hero starter kit: Recruit''s Boots'),
(8, @HERO, 36, 1, 'Hero starter kit: Worn Mace'),
(8, @HERO, 6948, 1, 'Hero starter kit: Hearthstone');

-- Fel Armor (every rank) adds spell damage only, though its tooltip says spell power: its script keeps a hidden aura
-- (90609) on with it that adds as much healing (src/hero_resources.cpp, spell_titan_fel_armor_healing).
DELETE FROM `spell_script_names` WHERE `spell_id` = -28176 AND `ScriptName` = 'spell_titan_fel_armor_healing';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-28176, 'spell_titan_fel_armor_healing');

-- Envenom (every rank) on a target with any poison of the caster's, the Venomweaver's Toxin too, not only Deadly
-- Poison (src/hero_equipment.cpp, spell_titan_envenom).
DELETE FROM `spell_script_names` WHERE `spell_id` = -32645 AND `ScriptName` = 'spell_titan_envenom';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-32645, 'spell_titan_envenom');

-- The rogues' poisons and the Shaman's weapon imbues (every coating spell; Rockbiter casts its own): with the
-- Venomweaver, a weapon holds a poison (its temporary enchantment) and an imbue (a spare enchantment slot) at once
-- (src/hero_equipment.cpp, spell_titan_venomweaver_poison and spell_titan_venomweaver_imbue).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_venomweaver_poison',
    'spell_titan_venomweaver_imbue');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(2823, 'spell_titan_venomweaver_poison'),
(2824, 'spell_titan_venomweaver_poison'),
(3408, 'spell_titan_venomweaver_poison'),
(5761, 'spell_titan_venomweaver_poison'),
(8679, 'spell_titan_venomweaver_poison'),
(8686, 'spell_titan_venomweaver_poison'),
(8688, 'spell_titan_venomweaver_poison'),
(11338, 'spell_titan_venomweaver_poison'),
(11339, 'spell_titan_venomweaver_poison'),
(11340, 'spell_titan_venomweaver_poison'),
(11355, 'spell_titan_venomweaver_poison'),
(11356, 'spell_titan_venomweaver_poison'),
(13219, 'spell_titan_venomweaver_poison'),
(13225, 'spell_titan_venomweaver_poison'),
(13226, 'spell_titan_venomweaver_poison'),
(13227, 'spell_titan_venomweaver_poison'),
(25351, 'spell_titan_venomweaver_poison'),
(26785, 'spell_titan_venomweaver_poison'),
(26891, 'spell_titan_venomweaver_poison'),
(26967, 'spell_titan_venomweaver_poison'),
(27186, 'spell_titan_venomweaver_poison'),
(27188, 'spell_titan_venomweaver_poison'),
(57967, 'spell_titan_venomweaver_poison'),
(57968, 'spell_titan_venomweaver_poison'),
(57972, 'spell_titan_venomweaver_poison'),
(57973, 'spell_titan_venomweaver_poison'),
(57977, 'spell_titan_venomweaver_poison'),
(57978, 'spell_titan_venomweaver_poison'),
(57982, 'spell_titan_venomweaver_poison'),
(8024, 'spell_titan_venomweaver_imbue'),
(8027, 'spell_titan_venomweaver_imbue'),
(8030, 'spell_titan_venomweaver_imbue'),
(8033, 'spell_titan_venomweaver_imbue'),
(8038, 'spell_titan_venomweaver_imbue'),
(8232, 'spell_titan_venomweaver_imbue'),
(8235, 'spell_titan_venomweaver_imbue'),
(10456, 'spell_titan_venomweaver_imbue'),
(10486, 'spell_titan_venomweaver_imbue'),
(16339, 'spell_titan_venomweaver_imbue'),
(16341, 'spell_titan_venomweaver_imbue'),
(16342, 'spell_titan_venomweaver_imbue'),
(16355, 'spell_titan_venomweaver_imbue'),
(16356, 'spell_titan_venomweaver_imbue'),
(16362, 'spell_titan_venomweaver_imbue'),
(25489, 'spell_titan_venomweaver_imbue'),
(25500, 'spell_titan_venomweaver_imbue'),
(25505, 'spell_titan_venomweaver_imbue'),
(35886, 'spell_titan_venomweaver_imbue'),
(51730, 'spell_titan_venomweaver_imbue'),
(51988, 'spell_titan_venomweaver_imbue'),
(51991, 'spell_titan_venomweaver_imbue'),
(51992, 'spell_titan_venomweaver_imbue'),
(51993, 'spell_titan_venomweaver_imbue'),
(51994, 'spell_titan_venomweaver_imbue'),
(58785, 'spell_titan_venomweaver_imbue'),
(58789, 'spell_titan_venomweaver_imbue'),
(58790, 'spell_titan_venomweaver_imbue'),
(58794, 'spell_titan_venomweaver_imbue'),
(58795, 'spell_titan_venomweaver_imbue'),
(58796, 'spell_titan_venomweaver_imbue'),
(58801, 'spell_titan_venomweaver_imbue'),
(58803, 'spell_titan_venomweaver_imbue'),
(58804, 'spell_titan_venomweaver_imbue');

-- Nature's Grace (every rank): a critical strike with any of the Hero's Nature or Arcane spells graces them, not
-- only the Druid's own (Wrath, Starfire, Moonfire, Healing Touch...): a Hero's spells are every class's. The stock
-- row's school, phases and critical hit stay; its Druid family and flags are gone. Its proc flags stay the spell's.
DELETE FROM `spell_proc` WHERE `SpellId` = -16880;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(-16880, 72, 0, 0, 0, 0, 0, 0, 3, 2, 0, 0, 0, 0, 0, 0);

-- Ancestral Healing (every rank): a critical heal of any of the Hero's healing spells (any class's) wards its target,
-- not only the Shaman's (Healing Wave, Lesser Healing Wave, Chain Heal, Riptide). The stock row without the family.
DELETE FROM `spell_proc` WHERE `SpellId` = -16176;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(-16176, 0, 0, 0, 0, 0, 0, 2, 2, 2, 0, 0, 0, 0, 0, 0);

-- Talents whose words say "your Fire spells", "any damage spell", "your Frost damage spells" or "your abilities", but
-- whose proc rows held them to their own class's (Mage, Warrior): a Hero's spells are every class's. The rows as they
-- stand (2026_02_18_01.sql) without the family: Ignite, Arcane Concentration, Winter's Chill, Sudden Death.
DELETE FROM `spell_proc` WHERE `SpellId` IN (-11119, -11213, -11180, -29723);
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(-11119, 4, 0, 0, 0, 0, 0, 1, 2, 2, 0, 0, 0, 0, 0, 0),
(-11213, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0),
(-11180, 16, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0),
(-29723, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0);

-- The talents' party buffs stack: a Hero holds several classes' talents, and each was worth only the strongest of its
-- kind (Abomination's Might, Trueshot Aura and Unleashed Rage were one 10% attack power). Their exclusive groups go,
-- or the talents leave them where a class ability shares the group (Windfury Totem, Flametongue Totem stay one each):
-- 1029 attack power % (Abomination's Might, Trueshot Aura, Unleashed Rage), 1025 physical crit (Leader of the Pack,
-- Rampage), 1036 spell crit (Moonkin Aura, Elemental Oath), 1056 damage done (Sanctified Retribution, Arcane
-- Empowerment, Ferocious Inspiration), 1054 haste (Swift Retribution, Improved Moonkin Form), 1094 healing taken
-- (Tree of Life, Improved Devotion Aura), 1095 armor from criticals (Inspiration, Ancestral Fortitude); 1022 melee
-- haste loses Improved Icy Talons, 1048 spell power loses Demonic Pact and Totem of Wrath.
DELETE FROM `spell_group` WHERE `id` IN (1029, 1025, 1036, 1056, 1054, 1094, 1095);
DELETE FROM `spell_group_stack_rules` WHERE `group_id` IN (1029, 1025, 1036, 1056, 1054, 1094, 1095);
DELETE FROM `spell_group` WHERE (`id` = 1022 AND `spell_id` = -1020) OR (`id` = 1048 AND `spell_id` IN (-1047, -1046));

-- Focused Rage (every rank) cuts a Hero's other classes' offensive Rage abilities too (src/hero_resources.cpp,
-- spell_titan_focused_rage). Demonic Aegis's own script is gone: every talent changing spells' numbers now reaches
-- the buffs already up (titan_effect_modifier_refresh); it keeps the core's spell_warl_demonic_aegis.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (-30143, -29787)
    AND `ScriptName` IN ('spell_titan_demonic_aegis', 'spell_titan_focused_rage');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-29787, 'spell_titan_focused_rage');

-- The rogues' poisons (Instant, Deadly, Wound, Crippling, Mind-numbing, Anesthetic: every rank) are the Hero's too,
-- with Wildcard's Poisons ability (90610): the Rogue alone could use them (their item's class), on the server and in
-- the client, which reads it from the item. src/hero_equipment.cpp refuses them to a Hero without Poisons.
UPDATE `item_template` SET `AllowableClass` = 10 WHERE `class` = 0 AND `subclass` = 8 AND `AllowableClass` = 8;
