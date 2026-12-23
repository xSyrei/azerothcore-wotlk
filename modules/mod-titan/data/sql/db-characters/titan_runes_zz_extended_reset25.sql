-- The Nightmantle (68) rebuilt as the Rune of the Scarlet Craving (generators gather Cravings, Rupture calls Scarlet
-- Clones; new options): its picks are cleared, once (a new file runs once), so its picker chooses again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 68;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 68;
