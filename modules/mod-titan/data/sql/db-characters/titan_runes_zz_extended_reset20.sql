-- The Hollow Congregation (30) and the Thousand Whispers (65) reworked (v2: Hollow Acolytes, their Sermon and Last
-- Rites; Whispers that Break minds, the Tide and the Final Whisper), each with 15 new options. Once (a new file runs
-- once): their picks are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` IN (30, 65);
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` IN (30, 65);
