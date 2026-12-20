-- Account-wide heirlooms for the Collections window (src/collections.cpp): every heirloom (Quality 7) a character of
-- the account has owned. Any character of the account can create a copy of one from the window, as many as wanted.
CREATE TABLE IF NOT EXISTS `titan_account_heirlooms` (
    `account_id` INT UNSIGNED NOT NULL,
    `item` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`account_id`, `item`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
