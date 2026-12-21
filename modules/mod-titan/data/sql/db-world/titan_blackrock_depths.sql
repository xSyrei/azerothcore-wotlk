-- Blackrock Depths fixes.

-- Blackrock Depths, the Lyceum: both Shadowforge Flame Keepers, one for each brazier's torch.
-- They were a pool of two (1550), and only one came up; as plain spawns both always do.
DELETE FROM `pool_creature` WHERE `guid` IN (47302, 47303);
DELETE FROM `pool_template` WHERE `entry` = 1550;

