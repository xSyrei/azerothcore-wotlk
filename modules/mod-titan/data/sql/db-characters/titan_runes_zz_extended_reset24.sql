-- The Fel Barrage (80) rebuilt on Chaos Strike and Blade Dance: its picks are cleared, once (a new file runs once), so
-- its picker chooses again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 80;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 80;
