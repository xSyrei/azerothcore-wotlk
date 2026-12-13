-- Flying in Dalaran (src/dalaran_flight.cpp): no Restricted Flight Area (58600) over the city to dismount a flyer.
-- The stock rows are kept in `titan_spell_area_dalaran_original` the first time, to put back if ever wanted.
CREATE TABLE IF NOT EXISTS `titan_spell_area_dalaran_original` LIKE `spell_area`;
INSERT IGNORE INTO `titan_spell_area_dalaran_original` SELECT * FROM `spell_area` WHERE `spell` = 58600;
DELETE FROM `spell_area` WHERE `spell` = 58600;
