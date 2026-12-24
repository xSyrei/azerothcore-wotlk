-- Every starting area (where a new Hero appears: playercreateinfo, hero_class.sql) has Silas Darkmoon (cards,
-- titan_darkmoon.sql), the Keeper of the Ember (prestige, titan_prestige.sql) and two training dummies a few yards
-- ahead of the Hero's first step; Northshire none (GUID + 2 and + 3 retired): its drill yard's dummies are placed by
-- hand (the training grounds' dummies below). The positions follow the start points (their height theirs): move one in game
-- (.npc move) if it stands in the ground.
-- The dummy (910130, src/starter_zones.cpp): the Expert's Training Dummy's look and flags, never damaged, its
-- level matching whoever engages it (a level 1 Hero does not miss a level 60 dummy), never knocked back
-- (flags_extra: 0x40000 and IMMUNITY_KNOCKBACK, 0x40000000).
SET @SILAS := 910110;
SET @KEEPER := 910100;
SET @DUMMY := 910130;
SET @GUID := 9101100;

DELETE FROM `creature_template` WHERE `entry` = @DUMMY;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@DUMMY, 0, 0, 0, 0, 0, 'Training Dummy', 'Emberforge', '', 0, 1, 1, 0, 7, 0, 1, 1, 1, 1, 20, 0, 0, 1, 2000,
    2000, 1, 1, 1, 131072, 2048, 0, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 1074003968,
    'npc_titan_training_dummy', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @DUMMY;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@DUMMY, 0, 28047, 1, 1, 0);

DELETE FROM `creature` WHERE `guid` BETWEEN @GUID AND @GUID + 99;
INSERT INTO `creature` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`,
    `orientation`, `spawntimesecs`, `Comment`) VALUES
(@GUID + 0, @SILAS, 0, 1, 1, -8943.95, -129.99, 83.17, 3.14, 300, 'Silas Darkmoon, Northshire Valley'),
(@GUID + 1, @KEEPER, 0, 1, 1, -8943.95, -134.99, 82.90, 3.14, 300, 'Keeper of the Ember, Northshire Valley'),
(@GUID + 4, @SILAS, 1, 1, 1, -612.52, -4249.17, 38.72, 3.14, 300, 'Silas Darkmoon, Valley of Trials'),
(@GUID + 5, @KEEPER, 1, 1, 1, -612.52, -4254.17, 38.72, 3.14, 300, 'Keeper of the Ember, Valley of Trials'),
(@GUID + 6, @DUMMY, 1, 1, 1, -608.52, -4247.17, 38.72, 3.14, 300, 'Training Dummy, Valley of Trials'),
(@GUID + 7, @DUMMY, 1, 1, 1, -608.52, -4256.17, 38.72, 3.14, 300, 'Training Dummy, Valley of Trials'),
(@GUID + 8, @SILAS, 0, 1, 1, -6234.09, 332.88, 382.76, 3.04, 300, 'Silas Darkmoon, Coldridge Valley'),
(@GUID + 9, @KEEPER, 0, 1, 1, -6234.62, 327.91, 382.76, 3.04, 300, 'Keeper of the Ember, Coldridge Valley'),
(@GUID + 10, @DUMMY, 0, 1, 1, -6229.90, 334.45, 382.76, 3.04, 300, 'Training Dummy, Coldridge Valley'),
(@GUID + 11, @DUMMY, 0, 1, 1, -6230.85, 325.50, 382.76, 3.04, 300, 'Training Dummy, Coldridge Valley'),
(@GUID + 12, @SILAS, 1, 1, 1, 10317.68, 831.22, 1326.41, 2.55, 300, 'Silas Darkmoon, Shadowglen'),
(@GUID + 13, @KEEPER, 1, 1, 1, 10314.91, 827.06, 1326.41, 2.55, 300, 'Keeper of the Ember, Shadowglen'),
(@GUID + 14, @DUMMY, 1, 1, 1, 10322.12, 830.67, 1326.41, 2.55, 300, 'Training Dummy, Shadowglen'),
(@GUID + 15, @DUMMY, 1, 1, 1, 10317.13, 823.18, 1326.41, 2.55, 300, 'Training Dummy, Shadowglen'),
(@GUID + 16, @SILAS, 0, 1, 1, 1670.22, 1678.58, 121.67, 5.85, 300, 'Silas Darkmoon, Deathknell'),
(@GUID + 17, @KEEPER, 0, 1, 1, 1672.33, 1683.11, 121.67, 5.85, 300, 'Keeper of the Ember, Deathknell'),
(@GUID + 18, @DUMMY, 0, 1, 1, 1665.75, 1678.46, 121.67, 5.85, 300, 'Training Dummy, Deathknell'),
(@GUID + 19, @DUMMY, 0, 1, 1, 1669.55, 1686.61, 121.67, 5.85, 300, 'Training Dummy, Deathknell'),
(@GUID + 20, @SILAS, 1, 1, 1, -2911.58, -255.48, 53.00, 3.14, 300, 'Silas Darkmoon, Camp Narache'),
(@GUID + 21, @KEEPER, 1, 1, 1, -2911.58, -260.48, 53.00, 3.14, 300, 'Keeper of the Ember, Camp Narache'),
(@GUID + 22, @DUMMY, 1, 1, 1, -2907.58, -253.48, 53.00, 3.14, 300, 'Training Dummy, Camp Narache'),
(@GUID + 23, @DUMMY, 1, 1, 1, -2907.58, -262.48, 53.00, 3.14, 300, 'Training Dummy, Camp Narache'),
(@GUID + 24, @SILAS, 530, 1, 1, 10355.06, -6360.81, 33.40, 2.17, 300, 'Silas Darkmoon, Sunstrider Isle'),
(@GUID + 25, @KEEPER, 530, 1, 1, 10350.95, -6363.65, 33.40, 2.17, 300, 'Keeper of the Ember, Sunstrider Isle'),
(@GUID + 26, @DUMMY, 530, 1, 1, 10358.98, -6362.97, 33.40, 2.17, 300, 'Training Dummy, Sunstrider Isle'),
(@GUID + 27, @DUMMY, 530, 1, 1, 10351.57, -6368.08, 33.40, 2.17, 300, 'Training Dummy, Sunstrider Isle'),
(@GUID + 28, @SILAS, 530, 1, 1, -3966.76, -13927.20, 100.61, 5.23, 300, 'Silas Darkmoon, Ammen Vale'),
(@GUID + 29, @KEEPER, 530, 1, 1, -3962.41, -13924.75, 100.61, 5.23, 300, 'Keeper of the Ember, Ammen Vale'),
(@GUID + 30, @DUMMY, 530, 1, 1, -3970.47, -13924.69, 100.61, 5.23, 300, 'Training Dummy, Ammen Vale'),
(@GUID + 31, @DUMMY, 530, 1, 1, -3962.63, -13920.28, 100.61, 5.23, 300, 'Training Dummy, Ammen Vale');

-- The training grounds' dummies (src/starter_zones.cpp), for placing by hand (.npc add) or by .trainingground:
--   910994 Training Dummy                  one target
--   910995 Cleave Training Dummy           place several close together for a pack
--   910996 Healing Training Dummy          one patient, a tank's health, a heavy hit every 12 sec
--   910997 Cleave Healing Training Dummy   place several for group healing: uneven bursts
--   910998 Heroic Training Dummy           a raid boss: 3 levels above its attacker (skull), 1.5x as large
--   910999 Heroic Healing Training Dummy   three times its healer's health, bleeding harder, 1.5x as large
-- The damage dummies are the dummy above (its script); the healing ones npc_titan_healing_dummy: friendly to everyone
-- (faction 35), no regeneration, always missing health, and healable: type_flags CAN_ASSIST (0x1000; without it a
-- player may not assist a creature that is not PvP flagged, and their heal landed on themselves) and
-- TREAT_AS_RAID_UNIT (0x4000000: party and raid heals take them too).
-- They are Humanoid (type 7), not Mechanical like the damage dummies: the core makes a Mechanical creature
-- immune to every heal (Creature::IsImmunedToSpellEffect), so heals on them read Immune.
-- They replace 910990-910993 (.trainingground's first dummies): those and every spawn of them go, and so do the
-- first layout's decoration spawns (911850-911869) in Northshire Valley, where the yard is now built by hand.
DELETE FROM `creature` WHERE `id` BETWEEN 910990 AND 910993;
DELETE FROM `creature_template` WHERE `entry` BETWEEN 910990 AND 910993;
DELETE FROM `creature_template_model` WHERE `CreatureID` BETWEEN 910990 AND 910993;
DELETE FROM `gameobject` WHERE `id` BETWEEN 911850 AND 911869 AND `map` = 0
    AND `position_x` BETWEEN -9100 AND -8800 AND `position_y` BETWEEN -300 AND 0;

SET @TRAINING := 910994;
SET @CLEAVE := 910995;
SET @HEALING := 910996;
SET @CLEAVE_HEALING := 910997;
SET @HEROIC := 910998;
SET @HEROIC_HEALING := 910999;

DELETE FROM `creature_template` WHERE `entry` BETWEEN @TRAINING AND @HEROIC_HEALING;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@TRAINING, 0, 0, 0, 0, 0, 'Training Dummy', 'Emberforge', '', 0, 1, 1, 0, 7, 0, 1, 1, 1, 1, 20, 0, 0, 1,
    2000, 2000, 1, 1, 1, 131072, 2048, 0, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    1074003968, 'npc_titan_training_dummy', 0),
(@CLEAVE, 0, 0, 0, 0, 0, 'Cleave Training Dummy', 'Emberforge', '', 0, 1, 1, 0, 7, 0, 1, 1, 1, 1, 20, 0, 0, 1,
    2000, 2000, 1, 1, 1, 131072, 2048, 0, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    1074003968, 'npc_titan_training_dummy', 0),
(@HEALING, 0, 0, 0, 0, 0, 'Healing Training Dummy', 'Emberforge', '', 0, 60, 60, 0, 35, 0, 1, 1, 1, 1, 20, 0,
    0, 1, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 7, 67112960, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 10, 1, 1, 0, 0, 0, 0, 0,
    1074003968, 'npc_titan_healing_dummy', 0),
(@CLEAVE_HEALING, 0, 0, 0, 0, 0, 'Cleave Healing Training Dummy', 'Emberforge', '', 0, 60, 60, 0, 35, 0, 1, 1,
    1, 1, 20, 0, 0, 1, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 7, 67112960, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 5, 1, 1, 0, 0,
    0, 0, 0, 1074003968, 'npc_titan_healing_dummy', 0),
(@HEROIC, 0, 0, 0, 0, 0, 'Heroic Training Dummy', 'Emberforge', '', 0, 1, 1, 0, 7, 0, 1, 1, 1, 1, 20, 3, 0, 1,
    2000, 2000, 1, 1, 1, 131072, 2048, 0, 0, 9, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    1074003968, 'npc_titan_training_dummy', 0),
(@HEROIC_HEALING, 0, 0, 0, 0, 0, 'Heroic Healing Training Dummy', 'Emberforge', '', 0, 60, 60, 0, 35, 0, 1, 1,
    1, 1, 20, 3, 0, 1, 2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 7, 67112960, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 15, 1, 1, 0, 0,
    0, 0, 0, 1074003968, 'npc_titan_healing_dummy', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` BETWEEN @TRAINING AND @HEROIC_HEALING;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@TRAINING, 0, 28047, 1, 1, 0),
(@CLEAVE, 0, 28047, 1, 1, 0),
(@HEALING, 0, 28047, 1, 1, 0),
(@CLEAVE_HEALING, 0, 28047, 1, 1, 0),
(@HEROIC, 0, 28047, 1.5, 1, 0),
(@HEROIC_HEALING, 0, 28047, 1.5, 1, 0);

-- The training grounds' decoration (src/starter_zones.cpp Dress/DressYard): plain objects (type 5), unselectable
-- (flags 16). The station circles are the client patch's Firepit decals (patch_creatures GAMEOBJECTS: a runic circle
-- and its rim, a yard of radius, so `size` is the radius): gold (soak, 9813/9734), red (danger, 9797/9702), green
-- (toxic, 11172/11164). The rest are the game's own Stormwind doodads. 911850-911869 are the layout's own;
-- 911870-911899 are props for placing by hand (.gobject add): fences, dummies, hay, targets, tents, wagons, camp gear.
-- .trainingground remove takes away all of them within 100 yd; .trainingground (again) only its own layout.
DELETE FROM `gameobject_template` WHERE `entry` BETWEEN 911850 AND 911899;
INSERT INTO `gameobject_template` (`entry`, `type`, `displayId`, `name`, `IconName`, `castBarCaption`, `unk1`,
    `size`, `ScriptName`, `VerifiedBuild`) VALUES
(911850, 5, 9813, 'Training Grounds: gold runic circle', '', '', '', 4.0, '', 0),
(911851, 5, 9734, 'Training Grounds: gold rim', '', '', '', 4.3, '', 0),
(911852, 5, 9797, 'Training Grounds: red runic circle', '', '', '', 6.0, '', 0),
(911853, 5, 9702, 'Training Grounds: red rim', '', '', '', 6.3, '', 0),
(911854, 5, 11172, 'Training Grounds: green runic circle (small)', '', '', '', 4.0, '', 0),
(911855, 5, 11164, 'Training Grounds: green rim (small)', '', '', '', 4.3, '', 0),
(911856, 5, 11172, 'Training Grounds: green runic circle', '', '', '', 6.0, '', 0),
(911857, 5, 11164, 'Training Grounds: green rim', '', '', '', 6.3, '', 0),
(911858, 5, 602, 'Stormwind Brazier', '', '', '', 1.0, '', 0),
(911859, 5, 7722, 'Warrior Banner', '', '', '', 1.0, '', 0),
(911860, 5, 4171, 'Holy Banner', '', '', '', 1.0, '', 0),
(911861, 5, 130, 'Weapon Rack', '', '', '', 1.0, '', 0),
(911862, 5, 232, 'Archery Target', '', '', '', 1.0, '', 0),
(911863, 5, 6448, 'First Aid Supplies', '', '', '', 1.0, '', 0),
(911864, 5, 5671, 'Lamppost', '', '', '', 1.0, '', 0),
(911865, 5, 624, 'Stormwind Griffon Banner', '', '', '', 1.0, '', 0),
(911866, 5, 159, 'Stormwind Rug', '', '', '', 1.5, '', 0),
(911867, 5, 251, 'Haystack', '', '', '', 1.0, '', 0),
(911868, 5, 31, 'Stormwind Crate', '', '', '', 1.0, '', 0),
(911869, 5, 622, 'Stormwind Bench', '', '', '', 1.0, '', 0),
(911870, 5, 6151, 'Elwynn Wood Fence', '', '', '', 1.0, '', 0),
(911871, 5, 6150, 'Elwynn Simple Fence', '', '', '', 1.0, '', 0),
(911872, 5, 8024, 'Westfall Fence Post', '', '', '', 1.0, '', 0),
(911873, 5, 8699, 'Wooden Fence Post', '', '', '', 1.0, '', 0),
(911874, 5, 134, 'Rock Wall Rubble', '', '', '', 1.0, '', 0),
(911875, 5, 518, 'Stormwind Wooden Dummy', '', '', '', 1.0, '', 0),
(911876, 5, 5171, 'Wooden Training Dummy', '', '', '', 1.0, '', 0),
(911877, 5, 6133, 'Westfall Haystack', '', '', '', 1.0, '', 0),
(911878, 5, 9420, 'Dark Hay Pile', '', '', '', 1.0, '', 0),
(911879, 5, 9422, 'Hay Pile', '', '', '', 1.0, '', 0),
(911880, 5, 7046, 'Shooting Target', '', '', '', 1.0, '', 0),
(911881, 5, 395, 'Straw Archery Target', '', '', '', 1.0, '', 0),
(911882, 5, 8038, 'Westfall Scarecrow', '', '', '', 1.0, '', 0),
(911883, 5, 7194, 'Stormwind Tent', '', '', '', 1.0, '', 0),
(911884, 5, 7195, 'Large Stormwind Tent', '', '', '', 1.0, '', 0),
(911885, 5, 8698, 'Alliance Field Tent', '', '', '', 1.0, '', 0),
(911886, 5, 8029, 'Hay Wagon', '', '', '', 1.0, '', 0),
(911887, 5, 3678, 'Westfall Wagon', '', '', '', 1.0, '', 0),
(911888, 5, 192, 'Campfire', '', '', '', 1.0, '', 0),
(911889, 5, 32, 'Barrel', '', '', '', 1.0, '', 0),
(911890, 5, 1727, 'Beer Keg', '', '', '', 1.0, '', 0),
(911891, 5, 199, 'Firewood Pile', '', '', '', 1.0, '', 0),
(911892, 5, 166, 'Anvil', '', '', '', 1.0, '', 0),
(911893, 5, 7209, 'Round Table', '', '', '', 1.0, '', 0),
(911894, 5, 603, 'Inn Bench', '', '', '', 1.0, '', 0),
(911895, 5, 625, 'Flagpole', '', '', '', 1.0, '', 0),
(911896, 5, 2430, 'Tall Torch', '', '', '', 1.0, '', 0),
(911897, 5, 194, 'Magic Brazier', '', '', '', 1.0, '', 0),
(911898, 5, 58, 'Battle Shield', '', '', '', 1.0, '', 0),
(911899, 5, 2350, 'Supply Crate', '', '', '', 1.0, '', 0);
DELETE FROM `gameobject_template_addon` WHERE `entry` BETWEEN 911850 AND 911899;
INSERT INTO `gameobject_template_addon` (`entry`, `faction`, `flags`, `mingold`, `maxgold`) VALUES
(911850, 0, 16, 0, 0),
(911851, 0, 16, 0, 0),
(911852, 0, 16, 0, 0),
(911853, 0, 16, 0, 0),
(911854, 0, 16, 0, 0),
(911855, 0, 16, 0, 0),
(911856, 0, 16, 0, 0),
(911857, 0, 16, 0, 0),
(911858, 0, 16, 0, 0),
(911859, 0, 16, 0, 0),
(911860, 0, 16, 0, 0),
(911861, 0, 16, 0, 0),
(911862, 0, 16, 0, 0),
(911863, 0, 16, 0, 0),
(911864, 0, 16, 0, 0),
(911865, 0, 16, 0, 0),
(911866, 0, 16, 0, 0),
(911867, 0, 16, 0, 0),
(911868, 0, 16, 0, 0),
(911869, 0, 16, 0, 0),
(911870, 0, 16, 0, 0),
(911871, 0, 16, 0, 0),
(911872, 0, 16, 0, 0),
(911873, 0, 16, 0, 0),
(911874, 0, 16, 0, 0),
(911875, 0, 16, 0, 0),
(911876, 0, 16, 0, 0),
(911877, 0, 16, 0, 0),
(911878, 0, 16, 0, 0),
(911879, 0, 16, 0, 0),
(911880, 0, 16, 0, 0),
(911881, 0, 16, 0, 0),
(911882, 0, 16, 0, 0),
(911883, 0, 16, 0, 0),
(911884, 0, 16, 0, 0),
(911885, 0, 16, 0, 0),
(911886, 0, 16, 0, 0),
(911887, 0, 16, 0, 0),
(911888, 0, 16, 0, 0),
(911889, 0, 16, 0, 0),
(911890, 0, 16, 0, 0),
(911891, 0, 16, 0, 0),
(911892, 0, 16, 0, 0),
(911893, 0, 16, 0, 0),
(911894, 0, 16, 0, 0),
(911895, 0, 16, 0, 0),
(911896, 0, 16, 0, 0),
(911897, 0, 16, 0, 0),
(911898, 0, 16, 0, 0),
(911899, 0, 16, 0, 0);
