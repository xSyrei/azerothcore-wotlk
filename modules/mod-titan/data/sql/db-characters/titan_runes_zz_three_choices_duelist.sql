-- The Rune of the Duelist (42) reworked, three choices a slot (any rune's combo points may fire Pistol Shot, any
-- finisher loads Broadside's Rounds; new options): its picks are cleared, once, so its picker chooses again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 42;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 42;
