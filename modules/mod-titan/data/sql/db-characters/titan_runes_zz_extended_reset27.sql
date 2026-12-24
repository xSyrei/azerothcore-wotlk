-- Back to three choices a slot (every rune: its 9 options in new places, the rest gone): every rune's picks are
-- cleared, once, so each Hero chooses again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0;
