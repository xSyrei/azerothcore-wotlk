-- Blackrock Depths fixes.

-- Blackrock Depths, the Lyceum: both Shadowforge Flame Keepers, one for each brazier's torch.
-- They were a pool of two (1550), and only one came up; as plain spawns both always do.
DELETE FROM `pool_creature` WHERE `guid` IN (47302, 47303);
DELETE FROM `pool_template` WHERE `entry` = 1550;

-- The prison's Cell Doors open for anyone, no Prison Cell Key (lock 699: the key, or lockpicking) needed.
UPDATE `gameobject_template` SET `Data0` = 0 WHERE `entry` BETWEEN 170562 AND 170569 AND `type` = 0;
