-- The Void Elf: a playable Alliance race in the Goblin's place (race 9; client-patch/patch_void_elf.py makes it
-- playable in ChrRaces and writes the server's DBC rows, titan_void_elf_dbc.sql). A Hero like every race,
-- starting in Northshire with the Humans.
SET @HERO := 2;
SET @VOID_ELF := 9;
SET @VOID_BIT := 256;               -- 1 << (9 - 1)

-- Creation: Northshire Abbey, the Hero's outfit (hero_outfit.sql's: the server's CharStartOutfit has no Void Elf),
-- the Human Hero's action bar, the Blood Elf's base stats.
DELETE FROM `playercreateinfo` WHERE `race` = @VOID_ELF;
INSERT INTO `playercreateinfo` (`race`, `class`, `map`, `zone`, `position_x`, `position_y`, `position_z`, `orientation`) VALUES
(@VOID_ELF, @HERO, 0, 12, -8949.95, -132.493, 83.5312, 0);

DELETE FROM `playercreateinfo_item` WHERE `race` = @VOID_ELF;
INSERT INTO `playercreateinfo_item` (`race`, `class`, `itemid`, `amount`, `Note`) VALUES
(@VOID_ELF, @HERO, 45, 1, 'Hero starter kit: Squire''s Shirt'),
(@VOID_ELF, @HERO, 44, 1, 'Hero starter kit: Squire''s Pants'),
(@VOID_ELF, @HERO, 43, 1, 'Hero starter kit: Squire''s Boots'),
(@VOID_ELF, @HERO, 2361, 1, 'Hero starter kit: Battleworn Hammer'),
(@VOID_ELF, @HERO, 6948, 1, 'Hero starter kit: Hearthstone');

DELETE FROM `playercreateinfo_action` WHERE `race` = @VOID_ELF;
INSERT INTO `playercreateinfo_action` (`race`, `class`, `button`, `action`, `type`)
SELECT @VOID_ELF, `class`, `button`, `action`, `type` FROM `playercreateinfo_action` WHERE `race` = 1 AND `class` = @HERO;

DELETE FROM `player_race_stats` WHERE `Race` = @VOID_ELF;
INSERT INTO `player_race_stats` (`Race`, `Strength`, `Agility`, `Stamina`, `Intellect`, `Spirit`)
SELECT @VOID_ELF, `Strength`, `Agility`, `Stamina`, `Intellect`, `Spirit` FROM `player_race_stats` WHERE `Race` = 10;

-- Languages: Common (the Alliance's, by the mask below) and Thalassian.
DELETE FROM `playercreateinfo_skills` WHERE `raceMask` = @VOID_BIT AND `skill` = 137;
INSERT INTO `playercreateinfo_skills` (`raceMask`, `classMask`, `skill`, `rank`, `comment`) VALUES
(@VOID_BIT, 0, 137, 0, 'Language: Thalassian (Void Elf)');

-- Race masks: wherever the Human's bit is, the Void Elf's is too (an Alliance mask, 1101, and an all-race mask,
-- 1791, both hold it): Alliance quests, items, spells by area, conditions, level mail, creation skills. Never the
-- Human's racials (skill line 754).
UPDATE `quest_template` SET `AllowableRaces` = `AllowableRaces` | @VOID_BIT
WHERE `AllowableRaces` & 1 AND NOT `AllowableRaces` & @VOID_BIT;
UPDATE `item_template` SET `AllowableRace` = `AllowableRace` | @VOID_BIT
WHERE `AllowableRace` > 0 AND `AllowableRace` & 1 AND NOT `AllowableRace` & @VOID_BIT;
UPDATE `spell_area` SET `racemask` = `racemask` | @VOID_BIT
WHERE `racemask` & 1 AND NOT `racemask` & @VOID_BIT;
UPDATE `conditions` SET `ConditionValue1` = `ConditionValue1` | @VOID_BIT
WHERE `ConditionTypeOrReference` = 16 AND `ConditionValue1` & 1 AND NOT `ConditionValue1` & @VOID_BIT;
UPDATE `mail_level_reward` SET `raceMask` = `raceMask` | @VOID_BIT
WHERE `raceMask` & 1 AND NOT `raceMask` & @VOID_BIT;
UPDATE `playercreateinfo_skills` SET `raceMask` = `raceMask` | @VOID_BIT
WHERE `raceMask` & 1 AND NOT `raceMask` & @VOID_BIT AND `skill` <> 754;

-- The racials (client-patch/patch_player.py, void_elf.cpp): Spatial Rift's rift (913700: a small shadow portal, out
-- of reach; the script moves it), its script, and Entropic Embrace's proc (1.5 a minute, on a hit or heal).
SET @SPATIAL_RIFT := 913700;
DELETE FROM `creature_template` WHERE `entry` = @SPATIAL_RIFT;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@SPATIAL_RIFT, 0, 0, 0, 0, 0, 'Spatial Rift', 'Void Elf', NULL, 0, 1, 80, 0, 35, 0, 1, 2, 1, 1, 20, 0,
    0, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_spatial_rift', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @SPATIAL_RIFT;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@SPATIAL_RIFT, 0, 27735, 0.4, 1, 0);

DELETE FROM `spell_script_names` WHERE `spell_id` = 94600;
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94600, 'spell_titan_spatial_rift');

DELETE FROM `spell_proc` WHERE `SpellId` = 94601;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94601, 0, 0, 0, 0, 0, 0, 3, 2, 0, 0, 0, 1.5, 0, 0, 0);
