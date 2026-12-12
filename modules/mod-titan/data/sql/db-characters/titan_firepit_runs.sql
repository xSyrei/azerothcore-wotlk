-- The Firepit (src/firepit.cpp SaveRun, SendBoard): the group finder's leaderboards, a row a run and tier, and
-- everyone who was in it. Tier 1, the Arena: the wave cleared (105 at most), `cleared` when 105 fell in a run begun
-- at wave 1, `seconds` the time that wave took. Tier 2, the Depths: the deepest wave cleared past 105, `seconds` the
-- time since the Depths began. A run's key: when it began (sec) x 100000 + its instance's id.
CREATE TABLE IF NOT EXISTS `titan_firepit_runs` (
    `run_key` BIGINT UNSIGNED NOT NULL,
    `tier` TINYINT UNSIGNED NOT NULL,
    `bracket` TINYINT UNSIGNED NOT NULL,
    `wave` INT UNSIGNED NOT NULL DEFAULT 0,
    `cleared` TINYINT UNSIGNED NOT NULL DEFAULT 0,
    `seconds` INT UNSIGNED NOT NULL DEFAULT 0,
    `start_wave` INT UNSIGNED NOT NULL DEFAULT 1,
    `group_size` TINYINT UNSIGNED NOT NULL DEFAULT 1,
    `legacy` TINYINT UNSIGNED NOT NULL DEFAULT 0,
    `run_date` INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (`run_key`, `tier`),
    KEY `idx_board` (`tier`, `bracket`, `wave`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `titan_firepit_run_members` (
    `run_key` BIGINT UNSIGNED NOT NULL,
    `tier` TINYINT UNSIGNED NOT NULL,
    `guid` INT UNSIGNED NOT NULL,
    `name` VARCHAR(12) NOT NULL DEFAULT '',
    PRIMARY KEY (`run_key`, `tier`, `guid`),
    KEY `idx_guid` (`guid`, `tier`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- The records kept before the boards (titan_firepit_records: each Hero's best a bracket) come over as legacy rows: one
-- Hero, no time, ranked after the timed at the same standing. Their keys (guid x 8 + bracket) are far below a run's.
INSERT IGNORE INTO `titan_firepit_runs` (`run_key`, `tier`, `bracket`, `wave`, `cleared`, `seconds`, `start_wave`,
    `group_size`, `legacy`, `run_date`)
SELECT `guid` * 8 + `bracket`, 1, `bracket`, LEAST(`best_wave`, 105), 0, 0, 1, `group_size`, 1, `run_date`
FROM `titan_firepit_records` WHERE `best_wave` > 0;

INSERT IGNORE INTO `titan_firepit_runs` (`run_key`, `tier`, `bracket`, `wave`, `cleared`, `seconds`, `start_wave`,
    `group_size`, `legacy`, `run_date`)
SELECT `guid` * 8 + `bracket`, 2, `bracket`, `best_wave`, 0, 0, 1, `group_size`, 1, `run_date`
FROM `titan_firepit_records` WHERE `best_wave` > 105;

INSERT IGNORE INTO `titan_firepit_run_members` (`run_key`, `tier`, `guid`, `name`)
SELECT r.`guid` * 8 + r.`bracket`, 1, r.`guid`, COALESCE(c.`name`, '')
FROM `titan_firepit_records` r LEFT JOIN `characters` c ON c.`guid` = r.`guid` WHERE r.`best_wave` > 0;

INSERT IGNORE INTO `titan_firepit_run_members` (`run_key`, `tier`, `guid`, `name`)
SELECT r.`guid` * 8 + r.`bracket`, 2, r.`guid`, COALESCE(c.`name`, '')
FROM `titan_firepit_records` r LEFT JOIN `characters` c ON c.`guid` = r.`guid` WHERE r.`best_wave` > 105;
