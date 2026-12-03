-- Sign-up applications (modules/mod-titan/accounts). Players apply on the website; staff (GM level 2 and up)
-- approve or deny them on the website's Staff page. Approving makes a one-use invite that only works with the
-- applicant's email and emails them the link; denying emails them the reason.
CREATE TABLE IF NOT EXISTS `titan_application` (
    `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `email` VARCHAR(255) NOT NULL,
    `discord` VARCHAR(40) NOT NULL DEFAULT '',
    `friends` VARCHAR(500) NOT NULL DEFAULT '',
    `heard_from` VARCHAR(500) NOT NULL DEFAULT '',
    `about` VARCHAR(1000) NOT NULL DEFAULT '',
    `status` ENUM('pending', 'approved', 'denied') NOT NULL DEFAULT 'pending',
    `reason` VARCHAR(500) NOT NULL DEFAULT '',
    `invite_code` VARCHAR(32) NULL,
    `ip` VARCHAR(45) NOT NULL DEFAULT '',
    `created_at` INT UNSIGNED NOT NULL,
    `decided_at` INT UNSIGNED NULL,
    `decided_by` INT UNSIGNED NULL,
    PRIMARY KEY (`id`),
    KEY `idx_status` (`status`, `created_at`),
    KEY `idx_email` (`email`),
    UNIQUE KEY `idx_invite` (`invite_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
