-- The Upgrade Forgemaster (src/heroic_upgrades.cpp): talking to him opens the Item Upgrade window (the
-- Emberforge_Upgrade addon), where Emblems of Heroism upgrade Heroic Dungeon gear (0/8 to 8/8). Every capital,
-- Shattrath and Dalaran: in Stormwind and Orgrimmar beside the Keeper of the Ember and the Transmogrifier, elsewhere
-- in front of the bank.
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

DELETE FROM `creature` WHERE `id` = @NPC;
INSERT INTO `creature` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`,
    `orientation`, `spawntimesecs`, `Comment`) VALUES
(@GUID + 0, @NPC, 0, 1, 1, -8826.2, 649.6, 94.4, 4.0, 300, 'Upgrade Forgemaster, Stormwind'),
(@GUID + 1, @NPC, 1, 1, 1, 1621.3, -4415.6, 15.8, 0.44, 300, 'Upgrade Forgemaster, Orgrimmar'),
(@GUID + 2, @NPC, 0, 1, 1, -4891.6, -995.2, 504.0, 2.23, 300, 'Upgrade Forgemaster, Ironforge'),
(@GUID + 3, @NPC, 1, 1, 1, 9942.5, 2513.7, 1317.7, 4.33, 300, 'Upgrade Forgemaster, Darnassus'),
(@GUID + 4, @NPC, 530, 1, 1, -3917.1, -11550.0, -150.0, 4.59, 300, 'Upgrade Forgemaster, The Exodar'),
(@GUID + 5, @NPC, 0, 1, 1, 1601.1, 245.6, -52.1, 0.79, 300, 'Upgrade Forgemaster, Undercity'),
(@GUID + 6, @NPC, 1, 1, 1, -1260.9, 24.1, 128.3, 1.73, 300, 'Upgrade Forgemaster, Thunder Bluff'),
(@GUID + 7, @NPC, 530, 1, 1, 9803.6, -7490.8, 13.6, 3.16, 300, 'Upgrade Forgemaster, Silvermoon City'),
(@GUID + 8, @NPC, 530, 1, 1, -1717.1, 5494.0, -9.7, 0.37, 300, 'Upgrade Forgemaster, Shattrath City'),
(@GUID + 9, @NPC, 571, 1, 1, 5979.0, 606.5, 651.3, 2.79, 300, 'Upgrade Forgemaster, Dalaran');
