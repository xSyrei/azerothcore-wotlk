-- The starting areas' portals (src/starter_zones.cpp, go_titan_start_portal). Every Alliance Hero starts in
-- Northshire Valley and every Horde Hero in the Valley of Trials (hero_class.sql); a row of three portals there, in
-- the Hero's first view, leads to the faction's other starting areas, and one portal in each of those leads back.
-- A click takes the Hero to that race's own start point (the script's table): only their own faction's portals,
-- alive and out of combat. Each wears the mage portal of the capital it leads toward (Ironforge for Coldridge,
-- Darnassus for Shadowglen, the Exodar for Ammen Vale, Undercity for Deathknell, Thunder Bluff for Camp Narache,
-- Silvermoon for Sunstrider Isle); the way back wears Stormwind's or Orgrimmar's.
-- Northshire's row stands on the lawn north-west of the start, behind Silas Darkmoon and the Keeper of the Ember: north
-- of the drill yard (whose fences and props reach no further north than those two) and left of the path to
-- the abbey's steps. The Valley's stands beyond the training dummies and the campfire. Each is an arc around the
-- start point (22 yd in Northshire, 28 in the Valley), each portal facing it. The way back stands 7-12 yd beside or
-- behind each start point, facing it, clear of the NPCs and dummies there. Heights are the ground's (Noggit's tiles
-- in Northshire and the Valley; Blizzard's ground and floors elsewhere). Moved in game (.gobject move,
-- .gobject turn), a portal's new spot is saved, but this file puts it back the next time it runs: copy the new
-- position into the rows below.
SET @PORTAL := 911820;
SET @GUID := 9118200;

-- Goobers (type 10), usable mounted (Data17); the script answers the click (no spell, no client data).
DELETE FROM `gameobject_template` WHERE `entry` BETWEEN @PORTAL AND @PORTAL + 7;
INSERT INTO `gameobject_template` (`entry`, `type`, `displayId`, `name`, `IconName`, `castBarCaption`, `unk1`,
    `size`, `Data17`, `ScriptName`, `VerifiedBuild`) VALUES
(@PORTAL + 0, 10, 4394, 'Portal to Coldridge Valley', '', '', '', 1, 1, 'go_titan_start_portal', 0),
(@PORTAL + 1, 10, 4393, 'Portal to Shadowglen', '', '', '', 1, 1, 'go_titan_start_portal', 0),
(@PORTAL + 2, 10, 6955, 'Portal to Ammen Vale', '', '', '', 1, 1, 'go_titan_start_portal', 0),
(@PORTAL + 3, 10, 4396, 'Portal to Northshire Valley', '', '', '', 1, 1, 'go_titan_start_portal', 0),
(@PORTAL + 4, 10, 4398, 'Portal to Deathknell', '', '', '', 1, 1, 'go_titan_start_portal', 0),
(@PORTAL + 5, 10, 4397, 'Portal to Camp Narache', '', '', '', 1, 1, 'go_titan_start_portal', 0),
(@PORTAL + 6, 10, 6956, 'Portal to Sunstrider Isle', '', '', '', 1, 1, 'go_titan_start_portal', 0),
(@PORTAL + 7, 10, 4395, 'Portal to the Valley of Trials', '', '', '', 1, 1, 'go_titan_start_portal', 0);

DELETE FROM `gameobject` WHERE `id` BETWEEN @PORTAL AND @PORTAL + 7 AND `guid` BETWEEN @GUID AND @GUID + 11;
INSERT INTO `gameobject` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`,
    `orientation`, `rotation0`, `rotation1`, `rotation2`, `rotation3`, `spawntimesecs`, `animprogress`, `state`,
    `Comment`) VALUES
(@GUID + 0, @PORTAL + 1, 0, 1, 1, -8937.07, -114.69, 82.47, 4.0861, 0, 0, -0.890545, 0.454894, 300, 100, 1,
    'Portal to Shadowglen, Northshire Valley'),
(@GUID + 1, @PORTAL + 0, 0, 1, 1, -8932.20, -119.56, 82.02, 3.7713, 0, 0, -0.950842, 0.309677, 300, 100, 1,
    'Portal to Coldridge Valley, Northshire Valley'),
(@GUID + 2, @PORTAL + 2, 0, 1, 1, -8929.08, -125.69, 81.85, 3.4567, 0, 0, -0.987614, 0.156903, 300, 100, 1,
    'Portal to Ammen Vale, Northshire Valley'),
(@GUID + 3, @PORTAL + 3, 0, 1, 1, -6246.00, 338.00, 382.75, 5.3964, 0, 0, -0.429007, 0.903301, 300, 100, 1,
    'Portal to Northshire Valley, Coldridge Valley'),
(@GUID + 4, @PORTAL + 3, 1, 1, 1, 10318.50, 840.50, 1326.63, 3.9819, 0, 0, -0.913026, 0.407901, 300, 100, 1,
    'Portal to Northshire Valley, Shadowglen'),
(@GUID + 5, @PORTAL + 3, 530, 1, 1, -3957.50, -13938.00, 101.15, 2.1177, 0, 0, 0.871793, 0.489875, 300, 100, 1,
    'Portal to Northshire Valley, Ammen Vale'),
(@GUID + 6, @PORTAL + 4, 1, 1, 1, -592.20, -4242.10, 38.96, 3.4904, 0, 0, -0.984830, 0.173521, 300, 100, 1,
    'Portal to Deathknell, Valley of Trials'),
(@GUID + 7, @PORTAL + 5, 1, 1, 1, -590.50, -4251.70, 38.96, 3.1405, 0, 0, 1.000000, 0.000546, 300, 100, 1,
    'Portal to Camp Narache, Valley of Trials'),
(@GUID + 8, @PORTAL + 6, 1, 1, 1, -592.20, -4261.20, 38.96, 2.7942, 0, 0, 0.984953, 0.172824, 300, 100, 1,
    'Portal to Sunstrider Isle, Valley of Trials'),
(@GUID + 9, @PORTAL + 7, 0, 1, 1, 1670.00, 1668.00, 120.72, 0.9938, 0, 0, 0.476703, 0.879065, 300, 100, 1,
    'Portal to the Valley of Trials, Deathknell'),
(@GUID + 10, @PORTAL + 7, 1, 1, 1, -2919.50, -248.50, 53.30, 4.9122, 0, 0, -0.633054, 0.774107, 300, 100, 1,
    'Portal to the Valley of Trials, Camp Narache'),
(@GUID + 11, @PORTAL + 7, 530, 1, 1, 10344.00, -6362.00, 33.87, 0.6993, 0, 0, 0.342569, 0.939493, 300, 100, 1,
    'Portal to the Valley of Trials, Sunstrider Isle');
