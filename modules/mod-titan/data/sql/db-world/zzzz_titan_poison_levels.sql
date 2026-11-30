-- The rogues' poisons past level 60 (Instant VII-IX, Deadly VI-IX, Wound V-VII, Anesthetic I-II) need the level
-- Wildcard asks for their spells' ranks (wildcard.cpp, Reachable): 40 + the levels past 60, at most 59. Their item
-- said 62-80, so a Hero at the cap could neither use them nor coat a weapon with them. Their coating spells skip the
-- weapon's level (SPELL_ATTR2_ALLOW_LOW_LEVEL_BUFF): only the item's required level stood in the way.
-- The originals are kept once (titan_poison_level_original), so it is safe to run again.

CREATE TABLE IF NOT EXISTS `titan_poison_level_original` (`entry` INT UNSIGNED NOT NULL,
    `RequiredLevel` TINYINT UNSIGNED NOT NULL, PRIMARY KEY (`entry`));
INSERT IGNORE INTO `titan_poison_level_original` (`entry`, `RequiredLevel`)
SELECT `entry`, `RequiredLevel` FROM `item_template`
WHERE `class` = 0 AND `subclass` = 8 AND `AllowableClass` IN (8, 10) AND `RequiredLevel` > 60;

UPDATE `item_template` t
    JOIN `titan_poison_level_original` o ON o.`entry` = t.`entry`
    SET t.`RequiredLevel` = LEAST(59, 40 + (o.`RequiredLevel` - 60));
