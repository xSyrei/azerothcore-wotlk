-- Account-wide mounts and the founders' gift (src/account_mounts.cpp). titan_account_mounts: every mount spell a
-- character of the account learned, taught to all its characters at login. titan_founder_gifts: the accounts the
-- founders' gift (Reins of the Swift Phantom Stalker, item 910030) is done for, the character it went to and whether
-- it was mailed (0: the account already knew the mount). titan_settings: 'release', the unix time a GM ran
-- .founders close; accounts created before it are founders, every account while it is unset.
CREATE TABLE IF NOT EXISTS `titan_account_mounts` (
    `account_id` INT UNSIGNED NOT NULL,
    `spell` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`account_id`, `spell`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `titan_founder_gifts` (
    `account_id` INT UNSIGNED NOT NULL,
    `character_guid` INT UNSIGNED NOT NULL,
    `mailed` TINYINT UNSIGNED NOT NULL DEFAULT 1,
    `given_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `titan_settings` (
    `name` VARCHAR(32) NOT NULL,
    `value` BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
