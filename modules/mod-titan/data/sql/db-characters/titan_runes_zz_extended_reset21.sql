-- Trueshot (51) reworked (v2: Aimed Shot loads arrows, Trueshot in Rapid Fire's place looses them), with 15 new
-- options. Once (a new file runs once): its picks are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` IN (51);
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` IN (51);
