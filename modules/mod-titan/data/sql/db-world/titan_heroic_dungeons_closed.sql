-- Heroic Classic dungeons (titan_heroic_dungeons.sql) closed until they are released: their heroic difficulty
-- disabled (`disables`, DUNGEON_STATUSFLAG_HEROIC): locked in the Dungeon Finder and at the door. To open them,
-- empty this file to a comment (the updater runs it again when it changes) and run once:
--   DELETE FROM `disables` WHERE `sourceType` = 2 AND `comment` = 'Heroic Classic dungeons: not yet released';
DELETE FROM `disables` WHERE `sourceType` = 2 AND `entry` IN (33, 34, 36, 43, 47, 48, 70, 90, 109, 129, 189, 209, 229, 230,
    289, 329, 349, 389, 429);
INSERT INTO `disables` (`sourceType`, `entry`, `flags`, `params_0`, `params_1`, `comment`) VALUES
(2, 33, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 34, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 36, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 43, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 47, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 48, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 70, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 90, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 109, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 129, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 189, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 209, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 229, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 230, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 289, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 329, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 349, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 389, 2, '', '', 'Heroic Classic dungeons: not yet released'),
(2, 429, 2, '', '', 'Heroic Classic dungeons: not yet released');
