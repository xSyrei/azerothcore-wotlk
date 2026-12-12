-- Ignis the Furnace Master (src/firepit.cpp: wave 140, and his turns in the cycle after; the Depths): a major boss
-- (elite, the majors' strength, Ulduar's look); his Iron Constructs, their health and damage his (the script's
-- shares): dormant about the rim till he wakes them, then tanked, heated, cooled and shattered. No ScriptName: the
-- Firepit's script runs them both (Strength of the Creator, Heat, Brittle and Slag Imbued are Ulduar's own auras).
SET @IGNIS := 910116;
SET @IRON_CONSTRUCT := 910117;
DELETE FROM `creature_template` WHERE `entry` IN (@IGNIS, @IRON_CONSTRUCT);
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@IGNIS, 0, 0, 0, 0, 0, 'Ignis the Furnace Master', 'Master of the Forge', NULL, 0, 60, 60, 0, 14, 0, 1.6,
    1.42857, 1, 1, 20, 1, 0, 7.5, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 6, 1, 1,
    1, 0, 0, 1, 0, 0, '', 0),
(@IRON_CONSTRUCT, 0, 0, 0, 0, 0, 'Iron Construct', 'Heat it, cool it, shatter it!', NULL, 0, 60, 60, 0, 14, 0, 1,
    1.14286, 1, 1, 20, 1, 0, 2.5, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1.5, 1,
    1, 1, 0, 0, 0, 0, 0, '', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (@IGNIS, @IRON_CONSTRUCT);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@IGNIS, 0, 29185, 1, 1, 0),
(@IRON_CONSTRUCT, 0, 26154, 1, 1, 0);
