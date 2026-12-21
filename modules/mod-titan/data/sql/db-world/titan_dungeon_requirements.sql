-- No requirements to enter a 5-player dungeon: the Burning Crusade heroics' keys (Flamewrought Key, Reservoir Key,
-- Warpforged Key, Auchenai Key, Key of Time), the Caverns of Time's attunement quests and Pit of Saron's and Halls of
-- Reflection's quests (walking in and the dungeon finder alike). The raids' heroic achievements (Icecrown Citadel,
-- Trial of the Crusader: 104, 105, 110, 111) stay.
DELETE FROM `dungeon_access_requirements` WHERE `dungeon_access_id` IN (17, 18, 34, 36, 38, 41, 43, 45, 49, 51, 53, 55,
    57, 59, 61, 62, 63, 114, 115, 116, 117);
