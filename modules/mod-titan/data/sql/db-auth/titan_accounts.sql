-- Emberforge accounts: the launcher sign-in, game auto-login and invite-only sign-up (modules/mod-titan/accounts).

-- A one-time game password the launcher asks for when Play is pressed. The authserver checks it instead of the
-- account's password while it waits (two minutes), and deletes it as soon as the login is tried.
CREATE TABLE IF NOT EXISTS `titan_launch_ticket` (
    `account_id` INT UNSIGNED NOT NULL,
    `salt` BINARY(32) NOT NULL,
    `verifier` BINARY(32) NOT NULL,
    `expires_at` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Launcher sign-ins. Only a SHA-256 of each token is kept.
CREATE TABLE IF NOT EXISTS `titan_session` (
    `token_hash` BINARY(32) NOT NULL,
    `account_id` INT UNSIGNED NOT NULL,
    `created_at` INT UNSIGNED NOT NULL,
    `expires_at` INT UNSIGNED NOT NULL,
    `last_ip` VARCHAR(45) NOT NULL DEFAULT '',
    PRIMARY KEY (`token_hash`),
    KEY `idx_account` (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Invite links (modules/mod-titan/invite.sh). Each makes one account.
CREATE TABLE IF NOT EXISTS `titan_invite` (
    `code` VARCHAR(32) NOT NULL,
    `note` VARCHAR(64) NOT NULL DEFAULT '',
    `created_at` INT UNSIGNED NOT NULL,
    `expires_at` INT UNSIGNED NOT NULL,
    `used_by` INT UNSIGNED NULL,
    `used_at` INT UNSIGNED NULL,
    PRIMARY KEY (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- The name shown on the forums and the website. Free to change; the account name (what the game's login takes)
-- never changes.
CREATE TABLE IF NOT EXISTS `titan_profile` (
    `account_id` INT UNSIGNED NOT NULL,
    `display_name` VARCHAR(24) NOT NULL,
    `changed_at` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`account_id`),
    UNIQUE KEY `idx_display_name` (`display_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Emailed password-reset links. Only a SHA-256 of each token is kept; a link works once, for an hour.
CREATE TABLE IF NOT EXISTS `titan_password_reset` (
    `token_hash` BINARY(32) NOT NULL,
    `account_id` INT UNSIGNED NOT NULL,
    `expires_at` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`token_hash`),
    KEY `idx_account` (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Profile pictures: a small square image (the launcher and website crop it to 256 x 256 before sending it).
CREATE TABLE IF NOT EXISTS `titan_avatar` (
    `account_id` INT UNSIGNED NOT NULL,
    `image` MEDIUMBLOB NOT NULL,
    `mime` VARCHAR(16) NOT NULL,
    `updated_at` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`account_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
