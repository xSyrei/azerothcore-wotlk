-- The Rune of the Magma Heart (73) reworked lightly (its eruption slot three different bursts: Seismic Eruption in
-- Violent Eruption's place; Conductive Pool and Smoldering Core raised), the Wellspring (25) reworked (placed by
-- Healing Wave too; Spring Burst and the pour; Wide Spring in Brimming Current's place), the Rising Tide (87) (the
-- surge by itself; Full Tide and High Water in Spring Tide's and Deep Well's places, Rooted Spring moved to slot 3)
-- and the Primal Worldwarden (47) (the totem in front; Rippling Commands' window): their picks are cleared, once, so
-- their pickers choose again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` IN (73, 25, 87, 47);
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0
WHERE `rune` IN (73, 25, 87, 47);
