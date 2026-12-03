-- The Emberforge Log (src/combat_log.cpp): the reports /emberforge_log records, shown on the website (the accounts
-- API, GET /v1/logs). `data` is the report's JSON, compressed (COMPRESS; read with UNCOMPRESS). A report is owned by
-- every account that was logging it; each account keeps its newest 25 and none is kept past 60 days.
-- `share_code` is set when an owner shares the report: anyone with its link can see it.
CREATE TABLE IF NOT EXISTS `titan_combat_logs` (
    `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `map_id` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    `kind` TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '0 world, 1 dungeon, 2 Firepit, 3 raid',
    `title` VARCHAR(100) NOT NULL DEFAULT '',
    `started` INT UNSIGNED NOT NULL DEFAULT 0,
    `duration` INT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'seconds, first encounter start to last encounter end',
    `segments` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    `actors` VARCHAR(255) NOT NULL DEFAULT '',
    `bytes` INT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'the JSON before compression',
    `share_code` VARCHAR(16) NULL DEFAULT NULL,
    `data` MEDIUMBLOB NOT NULL,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_share_code` (`share_code`),
    KEY `idx_started` (`started`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `titan_combat_log_owners` (
    `log_id` INT UNSIGNED NOT NULL,
    `account_id` INT UNSIGNED NOT NULL,
    `guid` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`log_id`, `account_id`, `guid`),
    KEY `idx_account` (`account_id`, `log_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
