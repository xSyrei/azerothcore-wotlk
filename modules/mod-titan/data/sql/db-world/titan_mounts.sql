-- Emberforge mounts. The Swift Phantom Stalker: the Swift Spectral Tiger (creature 24004, its reins 33225) on our
-- textures (display 90213, client-patch/patch_creatures.py RETEXTURES), summoned by spell 90620 (patch_spells.py,
-- spell_dbc in titan_demon_hunter_spells.sql). A 100% ground mount, Expert Riding (150) like the tiger.
SET @STALKER := 910031;
SET @REINS := 910030;
SET @STALKER_SPELL := 90620;
SET @STALKER_DISPLAY := 90213;

DELETE FROM `creature_template` WHERE `entry` = @STALKER;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@STALKER, 0, 0, 0, 0, 0, 'Swift Phantom Stalker', '', NULL, 0, 1, 2, 0, 35, 0, 1.36, 1.14286, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 1, 0, 140, 1, 0, 2,
    '', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @STALKER;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@STALKER, 0, @STALKER_DISPLAY, 1, 1, 0);

DELETE FROM `item_template` WHERE `entry` = @REINS;
INSERT INTO `item_template` (`entry`, `class`, `subclass`, `SoundOverrideSubclass`, `name`, `displayid`, `Quality`,
    `BuyCount`, `BuyPrice`, `SellPrice`, `AllowableClass`, `AllowableRace`, `ItemLevel`, `RequiredLevel`,
    `RequiredSkill`, `RequiredSkillRank`, `maxcount`, `stackable`, `spellid_1`, `spelltrigger_1`,
    `spellcategory_1`, `spellcategorycooldown_1`, `spellid_2`, `spelltrigger_2`, `bonding`, `description`,
    `Material`, `sheath`) VALUES
(@REINS, 15, 5, -1, 'Reins of the Swift Phantom Stalker', 59462, 4, 1, 100000, 0, -1, -1, 40, 40, 762, 150, 1, 1,
    55884, 0, 330, 3000, @STALKER_SPELL, 6, 1, 'Teaches you how to summon this mount.  This is a very fast mount.',
    4, 0);
