-- Phoenix Wake (36) reworked (Fire Blast becomes Phoenix Strike, its Phoenix Flames make Pyroblast and Flamestrike
-- instant, and every 6th instant one is Ascension; its slots now Strike, Flames and Ascension, with 15 new options).
-- Once (a new file runs once): its picks are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 36;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 36;
