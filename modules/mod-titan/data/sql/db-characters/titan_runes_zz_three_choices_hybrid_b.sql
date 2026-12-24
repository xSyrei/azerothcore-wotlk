-- Back to three choices a slot (2026-12-24), the hybrid damage runes' second batch: Stormreaver (43), Whitefang (45),
-- the Ashen Pyre (61), Venomweaver (67), Tempest of Steel (69), Wildfire Trapper (70), the Infernal Legion (74), the
-- Penitent Flame (75), the Exorcist (76), Void Knight (83) and Veilblade (92) lay their options out three a slot:
-- their picks are cleared, once, so their pickers choose again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0
WHERE `rune` IN (43, 45, 61, 67, 69, 70, 74, 75, 76, 83, 92);
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0
WHERE `rune` IN (43, 45, 61, 67, 69, 70, 74, 75, 76, 83, 92);
