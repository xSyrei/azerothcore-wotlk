-- The Spellblade's rework (81): its options are all new (Steel, Spell, Bond). Once (a new file runs once): its picks
-- are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 81;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 81;
