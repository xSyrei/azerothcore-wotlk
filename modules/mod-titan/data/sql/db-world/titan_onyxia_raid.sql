-- Onyxia's Lair, Emberforge's first raid (src/onyxia_raid.cpp): open (titan_locked_raids.sql no longer closes it),
-- entered from level 60 at either difficulty (Normal: the map's 10 player one, Heroic: its 25 player one; both let in
-- 10-40, the server's InstanceOverride), no gear score.
UPDATE `dungeon_access_template` SET `min_level` = 60, `max_level` = 0, `min_avg_item_level` = 0 WHERE `map_id` = 249;

-- Onyxia and her Lair Guards run the module's scripts (whelps keep the core's).
UPDATE `creature_template` SET `ScriptName` = 'boss_titan_onyxia' WHERE `entry` = 10184;
UPDATE `creature_template` SET `ScriptName` = 'npc_titan_onyxian_lair_guard' WHERE `entry` = 36561;

-- Her loot is the script's (a Fireforged Epic for every Hero: item level 150, Heroic 162); the stock level 80 drops
-- and gold of Onyxia and her Warders go (both difficulties' entries).
UPDATE `creature_template` SET `lootid` = 0, `mingold` = 0, `maxgold` = 0
WHERE `entry` IN (10184, 36538, 12129, 36572);
