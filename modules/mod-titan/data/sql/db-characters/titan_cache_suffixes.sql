-- The Smoldering Adventurer's Cache's pieces made before its nerf: from the base Leveling Scaled suffixes
-- (2000-2012, the Firepit's spoils and the dungeons' BoEs keep them) onto the cache's own at 70% of the stats
-- (2100-2112, tools/scaling/scaled_gear.py). Runs once; a piece already moved is past the range.
UPDATE `item_instance` SET `randomPropertyId` = `randomPropertyId` - 100
    WHERE `itemEntry` BETWEEN 912000 AND 915179 AND `randomPropertyId` BETWEEN -2012 AND -2000;
