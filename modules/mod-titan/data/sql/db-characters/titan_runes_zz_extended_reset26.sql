-- The Rune of the Scarlet Craving (68) reworked again (each bleed on an enemy strengthens the others; Bloody Dosage
-- in Shadow Dance's place turns poisons into bleeds; new options): its picks are cleared, once, so its picker
-- chooses again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 68;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 68;
