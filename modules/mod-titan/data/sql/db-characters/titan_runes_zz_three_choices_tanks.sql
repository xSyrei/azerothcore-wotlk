-- Back to three choices a slot (2026-12-24), the tank runes: Echoing Thunder (24), Ursoc's Champion (41), Red
-- Communion (46), the Primal Worldwarden (47), the Black Covenant (48), Iron Reckoning (54), the Sworn Aegis (60), the
-- Soul Reliquary (64) and the Infernal Bastion (88) lay their options out three a slot: their picks are cleared, once,
-- so their pickers choose again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0
WHERE `rune` IN (24, 41, 46, 47, 48, 54, 60, 64, 88);
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0
WHERE `rune` IN (24, 41, 46, 47, 48, 54, 60, 64, 88);
