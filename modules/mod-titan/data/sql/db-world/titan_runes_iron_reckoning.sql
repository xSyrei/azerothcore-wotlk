-- Iron Reckoning's redesign (2026-12-30, runes.cpp's Iron Reckoning section): the Iron impact (93467) lands as a
-- share of the warrior's maximum health, its number on the card: Physical, through no armor
-- (SPELL_ATTR0_CU_IGNORE_ARMOR).
DELETE FROM `spell_custom_attr` WHERE `spell_id` = 93467;
INSERT INTO `spell_custom_attr` (`spell_id`, `attributes`) VALUES
(93467, 0x00008000);
