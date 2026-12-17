-- Howling North (50) reworked (v2: Frost Strike builds, Obliterate spends every stack), its third slot now the
-- Sentence (Shattering Sentence, Relentless North, Winter's Herald in three options' places). Once (a new file runs
-- once): its third-slot picks are cleared, to choose again.
UPDATE `titan_runes` SET `adaptation` = 0 WHERE `rune` IN (50);
UPDATE `titan_runes_second` SET `adaptation` = 0 WHERE `rune` IN (50);
