-- Astral Horizon (37) reworked (the Orb gone: Arcane Barrage becomes Place Star, whose Stars fire on their own,
-- link with beams and close into the Astral Field; Arcane Explosion collapses them; its slots now Stars, Lines and
-- Collapse, with 15 new options). Once (a new file runs once): its picks are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 37;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 37;
