-- The Splintered Crown (35) reworked once more (Splinters and the Crown Volley; its slots now Formation, Winter and
-- Arctic Force, with 15 new options). Once (a new file runs once): its picks are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 35;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 35;
