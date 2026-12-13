-- Onyxia's Lair, Emberforge's first raid (src/onyxia_raid.cpp). For now the only way in is a GM's .fpraid onyxia
-- [heroic]: the lair stays closed (titan_locked_raids.sql) to everyone it did not send. Level 60 at either difficulty
-- (Normal: the map's 10 player one, Heroic: its 25 player one; both let in 10-40, the server's InstanceOverride),
-- no gear score.
UPDATE `dungeon_access_template` SET `min_level` = 60, `max_level` = 0, `min_avg_item_level` = 0 WHERE `map_id` = 249;

-- Onyxia and her Lair Guards run the module's scripts (whelps keep the core's).
UPDATE `creature_template` SET `ScriptName` = 'boss_titan_onyxia' WHERE `entry` = 10184;
UPDATE `creature_template` SET `ScriptName` = 'npc_titan_onyxian_lair_guard' WHERE `entry` = 36561;

-- Her loot is her own, rolled for: the stock tables (squished to level 60, zz_titan_squish.sql), Normal's on 10184,
-- Heroic's on 36538, and the stock gold; her Warders' too. (An earlier version of this file emptied them.)
UPDATE `creature_template` SET `lootid` = 10184, `mingold` = 93755, `maxgold` = 122438 WHERE `entry` = 10184;
UPDATE `creature_template` SET `lootid` = 36538, `mingold` = 93755, `maxgold` = 122438 WHERE `entry` = 36538;
UPDATE `creature_template` SET `lootid` = 12129, `mingold` = 1185, `maxgold` = 4741 WHERE `entry` = 12129;
UPDATE `creature_template` SET `lootid` = 36572, `mingold` = 3627, `maxgold` = 4741 WHERE `entry` = 36572;
