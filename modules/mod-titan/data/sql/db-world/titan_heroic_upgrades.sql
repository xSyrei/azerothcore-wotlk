-- The Upgrade Forgemaster (src/heroic_upgrades.cpp): talking to him opens the Item Upgrade window (the
-- Emberforge_Upgrade addon), where Emblems of Heroism upgrade Heroic Dungeon gear (0/8 to 8/8). No spawns here:
-- he is placed by hand in game (.npc add 911800), which saves him to the creature table.
SET @NPC := 911800;
SET @GUID := 9118000;

DELETE FROM `creature_template` WHERE `entry` = @NPC;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@NPC, 0, 0, 0, 0, 0, 'Upgrade Forgemaster', 'Heroic Item Upgrades', NULL, 0, 60, 60, 0, 35, 1, 1, 1.14286, 1, 1,
    20, 0, 0, 1, 2000, 2000, 1, 1, 1, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 10, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_upgrade_forgemaster', 0);

-- An Ethereal (Wind Trader Lathrai's look, Shattrath).
DELETE FROM `creature_template_model` WHERE `CreatureID` = @NPC;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@NPC, 0, 17689, 1, 1, 0);

-- Placed by hand in game (.npc add 911800): the old automatic spawns are taken out.
DELETE FROM `creature` WHERE `id` = @NPC AND `guid` BETWEEN @GUID AND @GUID + 9;
