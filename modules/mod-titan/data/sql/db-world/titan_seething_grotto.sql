-- Seething Grotto (map 725): eastern Elwynn Forest as a map of its own, with a withered raid entrance east of
-- Ridgepoint Tower (client-patch/build_seething_grotto.py; its tiles are in the client's patch-6.MPQ). The client's
-- own rows: Map.dbc (client-patch/hd/make_atmosphere.py), AreaTable.dbc (client-patch/patch_areas.py). The server
-- also needs the map's terrain: maps, vmaps and mmaps extracted for map 725 from a client with the patch.

-- The map: Azeroth's row (an open world map, no instance) under its own Directory and name.
SET @MAP := 725;
DELETE FROM `map_dbc` WHERE `ID` = @MAP;
INSERT INTO `map_dbc` (`ID`, `Directory`, `InstanceType`, `Flags`, `PVP`, `MapName_Lang_enUS`, `MapName_Lang_Mask`,
    `AreaTableID`, `LoadingScreenID`, `MinimapIconScale`, `CorpseMapID`, `CorpseX`, `CorpseY`, `TimeOfDayOverride`,
    `ExpansionID`, `RaidOffset`, `MaxPlayers`) VALUES
(@MAP, 'SeethingGrotto', 0, 0, 0, 'Seething Grotto', 16712190, 4988, 4, 1, -1, 0, 0, -1, 0, 0, 0);

-- Its zone (Elwynn Forest's row, no faction's) and the subzone over the raid entrance (Ridgepoint Tower's, with
-- Deadwind Pass's ambience and music).
DELETE FROM `areatable_dbc` WHERE `ID` IN (4988, 4989);
INSERT INTO `areatable_dbc` (`ID`, `ContinentID`, `ParentAreaID`, `AreaBit`, `Flags`, `SoundProviderPref`,
    `SoundProviderPrefUnderwater`, `AmbienceID`, `ZoneMusic`, `IntroSound`, `ExplorationLevel`, `AreaName_Lang_enUS`,
    `AreaName_Lang_Mask`, `FactionGroupMask`, `LiquidTypeID_1`, `LiquidTypeID_2`, `LiquidTypeID_3`,
    `LiquidTypeID_4`, `MinElevation`, `Ambient_Multiplier`, `Lightid`) VALUES
(4988, @MAP, 0, 3618, 64, 0, 11, 35, 1, 0, 0, 'Seething Grotto', 16712190, 0, 0, 0, 0, 0, -500, 0, 0),
(4989, @MAP, 4988, 3619, 1073741888, 0, 11, 49, 2, 0, 0, 'The Withering', 16712190, 0, 0, 0, 0, 0, -500, 0, 0);

-- .tele SeethingGrotto: on the track before the gate, facing it (east).
DELETE FROM `game_tele` WHERE `name` = 'SeethingGrotto';
INSERT INTO `game_tele` (`id`, `position_x`, `position_y`, `position_z`, `orientation`, `map`, `name`) VALUES
(4725, -9740, -1596.67, 50.7, 4.712, @MAP, 'SeethingGrotto');
