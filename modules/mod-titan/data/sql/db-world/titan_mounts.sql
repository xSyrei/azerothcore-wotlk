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

-- The Scorched Frostblood Vanquisher: the user's melted Frostbrood Vanquisher (display 90216, client-patch's
-- models/frostblood_vanquisher, patch_creatures.py), summoned by spell 90621 (the Icebound Frostbrood Vanquisher's,
-- 72807: a 310% flying mount; patch_spells.py). No reins: BONEEEEESTO- Well that was awkward (achievement 5163,
-- Lord Marrowgar within 4 min) teaches it (src/firepit_achievements.cpp), and the account keeps it.
SET @VANQUISHER := 910032;
SET @VANQUISHER_DISPLAY := 90216;

DELETE FROM `creature_template` WHERE `entry` = @VANQUISHER;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@VANQUISHER, 0, 0, 0, 0, 0, 'Scorched Frostblood Vanquisher', '', NULL, 0, 1, 2, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 1, 0, 0, 1, 0, 2,
    '', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @VANQUISHER;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@VANQUISHER, 0, @VANQUISHER_DISPLAY, 1, 1, 0);

-- The Zereth Overseer: retail's golden Progenitor bot (display 90218, client-patch's models/zereth_overseer,
-- patch_creatures.py), summoned by spell 90622 (the Icebound Frostbrood Vanquisher's too, 72807: a 310% flying mount;
-- patch_spells.py, spell_dbc in titan_demon_hunter_spells.sql), taught by its reins (910034, Item.dbc row in
-- patch_items.py). A GM's gift for now: no drop, vendor or store; `.additem 910034` (or `.learn 90622`), and the
-- account keeps it. The Collections window lists it, uncollected, until learned.
SET @OVERSEER := 910033;
SET @OVERSEER_REINS := 910034;
SET @OVERSEER_SPELL := 90622;
SET @OVERSEER_DISPLAY := 90218;

DELETE FROM `creature_template` WHERE `entry` = @OVERSEER;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@OVERSEER, 0, 0, 0, 0, 0, 'Zereth Overseer', '', NULL, 0, 1, 2, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 1, 0, 0, 1, 0, 2,
    '', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @OVERSEER;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@OVERSEER, 0, @OVERSEER_DISPLAY, 1, 1, 0);

DELETE FROM `item_template` WHERE `entry` = @OVERSEER_REINS;
INSERT INTO `item_template` (`entry`, `class`, `subclass`, `SoundOverrideSubclass`, `name`, `displayid`, `Quality`,
    `BuyCount`, `BuyPrice`, `SellPrice`, `AllowableClass`, `AllowableRace`, `ItemLevel`, `RequiredLevel`,
    `RequiredSkill`, `RequiredSkillRank`, `maxcount`, `stackable`, `spellid_1`, `spelltrigger_1`,
    `spellcategory_1`, `spellcategorycooldown_1`, `spellid_2`, `spelltrigger_2`, `bonding`, `description`,
    `Material`, `sheath`) VALUES
(@OVERSEER_REINS, 15, 5, -1, 'Reins of the Zereth Overseer', 90005, 4, 1, 0, 0, -1, -1, 60, 0, 0, 0, 1, 1,
    55884, 0, 330, 3000, @OVERSEER_SPELL, 6, 1,
    'Teaches you how to summon this mount.  This is a very fast flying mount.', 4, 0);
