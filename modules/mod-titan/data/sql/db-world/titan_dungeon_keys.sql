-- Dungeon keys: the doors into and inside 5-player dungeons that asked for a key (Skeleton Key, Key to the City,
-- Shadowforge Key, Crescent Key, The Scarlet Key, Workshop Key, the Burning Crusade's dungeon keys...) need none.
-- Plain doors start open (`gameobject`.`state` 0) and take no key; doors whose opening runs an event keep closed but
-- open with a click, key or not, so the event still runs. Their lock is gone (a door's Data1) and so is their
-- Locked flag (GO_FLAG_LOCKED, 0x2). Players' game caches (Cache/WDB) keep the old lock: a closed door still asks
-- for its key there until the cache is cleared.

-- Plain doors: open, no key.
--   90566, 90858     Gnomeregan: Workshop Door (outside, inside)               Workshop Key
--   101850, 101851   Scarlet Monastery: Cathedral and Armory doors (outside)   The Scarlet Key
--   101854           Scarlet Monastery: Herod's Door                           The Scarlet Key
--   170558           Blackrock Depths: The Lyceum                              Shadowforge Key
--   170559, 170560   Blackrock Depths: Shadowforge Gates                       Shadowforge Key
--   170570           Blackrock Depths: East Garrison Door                      Shadowforge Key
--   170571           Blackrock Depths: Bar Door                                Grim Guzzler Key
--   174626           Scholomance Door (Caer Darrow)                            Skeleton Key
--   175167           Scholomance: Viewing Room Door                            Viewing Room Key
--   175352, 175353   Stratholme: King's Square Gates                           Key to the City
--   175356           Stratholme: Gauntlet Gate                                 Key to the City
--   175369           Stratholme: Elders' Square Service Entrance               Key to the City
--   177188, 177189,  Dire Maul: doors (Feralas)                                Crescent Key
--   177192, 177198
--   177221, 179549,  Dire Maul: doors                                          Crescent Key
--   179550
--   183294           The Shadow Labyrinth                                      Shadow Labyrinth Key
--   184320           The Arcatraz                                              Key to the Arcatraz
--   184912           The Shattered Halls                                       Shattered Halls Key
UPDATE `gameobject_template` SET `Data1` = 0 WHERE `type` = 0 AND `entry` IN (90566, 90858, 101850, 101851, 101854,
    170558, 170559, 170560, 170570, 170571, 174626, 175167, 175352, 175353, 175356, 175369, 177188, 177189, 177192,
    177198, 177221, 179549, 179550, 183294, 184320, 184912);
UPDATE `gameobject_template_addon` SET `flags` = `flags` & ~2 WHERE `entry` IN (90566, 90858, 101850, 101851, 101854,
    170558, 170559, 170560, 170570, 170571, 174626, 175167, 175352, 175353, 175356, 175369, 177188, 177189, 177192,
    177198, 177221, 179549, 179550, 183294, 184320, 184912);
UPDATE `gameobject` SET `state` = 0 WHERE `id` IN (90566, 90858, 101850, 101851, 101854, 170558, 170559, 170560,
    170570, 170571, 174626, 175167, 175352, 175353, 175356, 175369, 177188, 177189, 177192, 177198, 177221, 179549,
    179550, 183294, 184320, 184912);

-- Doors that run an event when opened: closed, but no key.
--   104591           Scarlet Monastery: Chapel Door (the instance opens it for its Ashbringer scene)   The Scarlet Key
--   124371           Uldaman: Keystone (wakes Ironaya)                                     Staff of Prehistoria
--   161460           Blackrock Depths: The Shadowforge Lock (works the gate's mechanism)   Shadowforge Key
--   175357           Stratholme: Gauntlet Gate (tells the instance it was opened)          Key to the City
--   175368           Stratholme: Service Entrance Gate (Magistrate Barthilas runs)         Key to the City
--   177217, 177219   Dire Maul: Gordok Inner and Courtyard doors (the tribute run)         their keys
--   170562-170569    Blackrock Depths: the prison's Cell Doors (prisoners behind them)     Prison Cell Key
UPDATE `gameobject_template` SET `Data1` = 0 WHERE `type` = 0 AND `entry` IN (104591, 124371, 161460, 175357, 175368,
    177217, 177219, 170562, 170563, 170564, 170565, 170566, 170567, 170568, 170569);
UPDATE `gameobject_template_addon` SET `flags` = `flags` & ~2 WHERE `entry` IN (104591, 124371, 161460, 175357,
    175368, 177217, 177219, 170562, 170563, 170564, 170565, 170566, 170567, 170568, 170569);
