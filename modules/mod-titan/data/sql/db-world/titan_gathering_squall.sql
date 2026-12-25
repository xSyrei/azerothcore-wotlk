-- The Rune of the Gathering Squall (95; runes.cpp's Gathering Squall section): the Squall's cloud (the game's own
-- lightning storm cloud, 23310, as Sholazar's Mistwhisper Lightning Cloud wears it; it flies where the rune sends it,
-- over the Squall's enemy, out of reach, as the Ball Lightning), and its strike, which carries the Hero's spell power
-- already.
SET @SQUALL_CLOUD := 913941;
DELETE FROM `creature_template` WHERE `entry` = @SQUALL_CLOUD;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@SQUALL_CLOUD, 0, 0, 0, 0, 0, 'Squall', 'Gathering Squall', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20, 0, 3,
    1, 2000, 2000, 1, 1, 8, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @SQUALL_CLOUD;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@SQUALL_CLOUD, 0, 23310, 1, 1, 0);

-- Its strike carries the Hero's spell power already (runes.cpp): none of its own.
DELETE FROM `spell_bonus_data` WHERE `entry` = 95691;
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(95691, 0, 0, 0, 0, 'Gathering Squall - Squall');
