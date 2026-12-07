-- The Firepit's lifetime tallies, for its achievements (src/firepit_achievements.cpp): runs finished (1), killing
-- blows (2), bosses fallen in the Hero's runs (3), the ladder's bosses down, a bit each (4).
CREATE TABLE IF NOT EXISTS `titan_firepit_tally` (
    `guid` INT UNSIGNED NOT NULL,
    `tally` TINYINT UNSIGNED NOT NULL,
    `value` BIGINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (`guid`, `tally`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
