-- The Rune of the Magma Heart (73) reworked lightly (its eruption slot three different bursts: Seismic Eruption in
-- Violent Eruption's place; Conductive Pool and Smoldering Core raised): its picks are cleared, once, so its pickers
-- choose again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 73;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 73;
