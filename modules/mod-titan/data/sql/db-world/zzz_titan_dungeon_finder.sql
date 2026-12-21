-- The dungeon finder from level 10 (DungeonFinder.MinLevel = 10, docker-compose.yml; src/server/game/DungeonFinding/
-- LFGMgr.cpp): every normal 5-player dungeon queues from level 10 to the cap, scaled by mod-titan's
-- dungeon_scaling.cpp, every heroic at 60. Their entrances follow, with no level cap and no gear score. Raids keep
-- their own; the retired dungeons (titan_retired_dungeons.sql) stay closed by their disables.
UPDATE `dungeon_access_template` SET `min_level` = 10, `max_level` = 0, `min_avg_item_level` = 0
WHERE `difficulty` = 0 AND `map_id` IN (33, 34, 36, 43, 47, 48, 70, 90, 109, 129, 189, 209, 229, 230, 269, 289, 329,
    349, 389, 429, 540, 542, 543, 545, 546, 547, 552, 553, 554, 555, 556, 557, 558, 560, 574, 575, 576, 578, 585, 595,
    599, 600, 601, 602, 604, 608, 619, 632, 650, 658, 668);
-- The heroic Classic dungeons' own door rule (the core has none for them: no row, no level asked), so the
-- difficulty below sets them to 60 like every other heroic. Ids 200 on: mod-titan's.
DELETE FROM `dungeon_access_template` WHERE `id` BETWEEN 200 AND 218
    OR (`difficulty` = 1 AND `map_id` IN (33, 34, 36, 43, 47, 48, 70, 90, 109, 129, 189, 209, 229, 230, 289, 329, 349,
    389, 429));
INSERT INTO `dungeon_access_template` (`id`, `map_id`, `difficulty`, `min_level`, `max_level`, `min_avg_item_level`,
    `comment`) VALUES
(200, 33, 1, 60, 0, 0, 'Shadowfang Keep - Heroic'), (201, 34, 1, 60, 0, 0, 'Stormwind Stockades - Heroic'),
(202, 36, 1, 60, 0, 0, 'Deadmines - Heroic'), (203, 43, 1, 60, 0, 0, 'Wailing Caverns - Heroic'),
(204, 47, 1, 60, 0, 0, 'Razorfen Kraul - Heroic'), (205, 48, 1, 60, 0, 0, 'Blackfathom Deeps - Heroic'),
(206, 70, 1, 60, 0, 0, 'Uldaman - Heroic'), (207, 90, 1, 60, 0, 0, 'Gnomeregan - Heroic'),
(208, 109, 1, 60, 0, 0, 'Sunken Temple - Heroic'), (209, 129, 1, 60, 0, 0, 'Razorfen Downs - Heroic'),
(210, 189, 1, 60, 0, 0, 'Scarlet Monastery - Heroic'), (211, 209, 1, 60, 0, 0, 'Zul''Farrak - Heroic'),
(212, 229, 1, 60, 0, 0, 'Blackrock Spire - Heroic'), (213, 230, 1, 60, 0, 0, 'Blackrock Depths - Heroic'),
(214, 289, 1, 60, 0, 0, 'Scholomance - Heroic'), (215, 329, 1, 60, 0, 0, 'Stratholme - Heroic'),
(216, 349, 1, 60, 0, 0, 'Maraudon - Heroic'), (217, 389, 1, 60, 0, 0, 'Ragefire Chasm - Heroic'),
(218, 429, 1, 60, 0, 0, 'Dire Maul - Heroic');
UPDATE `dungeon_access_template` SET `min_level` = 60, `max_level` = 0, `min_avg_item_level` = 0
WHERE `difficulty` = 1 AND `map_id` IN (33, 34, 36, 43, 47, 48, 70, 90, 109, 129, 189, 209, 229, 230, 269, 289, 329,
    349, 389, 429, 540, 542, 543, 545, 546, 547, 552, 553, 554, 555, 556, 557, 558, 560, 574, 575, 576, 578, 585, 595,
    599, 600, 601, 602, 604, 608, 619, 632, 650, 658, 668);
