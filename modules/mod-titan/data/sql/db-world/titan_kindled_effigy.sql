-- The Rune of the Kindled Effigy (94; runes.cpp's Kindled Effigy section): the Effigy (a fire totem summoned into the
-- Hero's fire slot by its button 95650, in Searing Totem's place: the race's fire totem model, larger; out of reach,
-- as the Tidewell), the button's script, and its strikes, which carry the Hero's spell power already.
SET @EFFIGY := 913940;
DELETE FROM `creature_template` WHERE `entry` = @EFFIGY;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@EFFIGY, 0, 0, 0, 0, 0, 'Kindled Effigy', 'Kindled Effigy', NULL, 0, 1, 80, 0, 35, 0, 1, 1.6, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 11, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    0, '', 0);

-- Searing Totem's model (the summon wears the Hero's race's fire totem as it stands).
DELETE FROM `creature_template_model` WHERE `CreatureID` = @EFFIGY;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@EFFIGY, 0, 4589, 1.5, 1, 0);

DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_kindled_effigy';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(95650, 'spell_titan_rune_kindled_effigy');

-- Its strikes carry the Hero's spell power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (95652, 95654, 95656);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(95652, 0, 0, 0, 0, 'Kindled Effigy - Effigy Bolt'),
(95654, 0, 0, 0, 0, 'Kindled Effigy - Lava Bolt'),
(95656, 0, 0, 0, 0, 'Kindled Effigy - Effigy Nova');
