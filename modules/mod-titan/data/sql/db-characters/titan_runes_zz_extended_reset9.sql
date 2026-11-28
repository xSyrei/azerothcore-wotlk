-- Scarlet Benediction (52): Scarlet Bloom and Echo Chamber trade places (Scarlet Bloom to the Echo slot, Echo Chamber
-- to the Bloom slot), so Scarlet Bloom can be taken with Reversion. Once (a new file runs once): the picks that were
-- either are cleared, to choose again (the others are kept).
UPDATE `titan_runes` SET `invocation` = 0 WHERE `rune` = 52 AND `invocation` = 3;
UPDATE `titan_runes` SET `manifestation` = 0 WHERE `rune` = 52 AND `manifestation` = 2;
UPDATE `titan_runes_second` SET `invocation` = 0 WHERE `rune` = 52 AND `invocation` = 3;
UPDATE `titan_runes_second` SET `manifestation` = 0 WHERE `rune` = 52 AND `manifestation` = 2;
