-- Phoenix Wake (36) reworked for single target (v4: Phoenix Strike, Phoenix Flames and Ascension gone: Fireball and
-- Fire Blast build Kindling, Pyroblast spends it and calls the Phoenix, Combustion becomes Rise of the Phoenix; its
-- slots now Kindling, Pyroblast and Rise, with 15 new options). Once (a new file runs once): its picks are cleared,
-- to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 36;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 36;
