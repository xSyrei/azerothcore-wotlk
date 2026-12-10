-- Astral Horizon (37) reworked again (Stars, beams and the Astral Field gone: Arcane Blast and Arcane Missiles build
-- Astral Charge, Arcane Barrage spends it; its slots now Charging, Barrage and Arcane Power, with 15 new options).
-- Once (a new file runs once): its picks are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 37;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 37;
