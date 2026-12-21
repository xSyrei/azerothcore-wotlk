-- Heroic Classic dungeons (titan_heroic_dungeons.sql) are released: open in the Dungeon Finder (each, and Random
-- Heroic) and at the door (min level 60: zzz_titan_dungeon_finder.sql). This takes away the heroic difficulty's
-- disables that kept them closed before. To close them again, put back the INSERT of (2, map, 2) rows (git history).
DELETE FROM `disables` WHERE `sourceType` = 2 AND `entry` IN (33, 34, 36, 43, 47, 48, 70, 90, 109, 129, 189, 209,
    229, 230, 289, 329, 349, 389, 429) AND `comment` = 'Heroic Classic dungeons: not yet released';
