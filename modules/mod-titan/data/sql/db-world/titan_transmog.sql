-- Transmogrification (modules/mod-transmog): its Transmogrifier (npc_transmogrifier, 190010, the module's own
-- template) beside the Keeper of the Ember and Silas Darkmoon in Stormwind's Trade District and Orgrimmar's Valley of
-- Strength. Players can also call one anywhere with .transmog portable.
SET @NPC := 190010;
SET @GUID := 9101030;

DELETE FROM `creature` WHERE `guid` IN (@GUID, @GUID + 1) AND `id` = @NPC;
INSERT INTO `creature` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`,
    `orientation`, `spawntimesecs`, `Comment`) VALUES
(@GUID, @NPC, 0, 1, 1, -8829.4, 646.6, 94.5, 4.0, 300, 'Transmogrifier, Stormwind'),
(@GUID + 1, @NPC, 1, 1, 1, 1624.4, -4414.0, 16.0, 0.44, 300, 'Transmogrifier, Orgrimmar');
