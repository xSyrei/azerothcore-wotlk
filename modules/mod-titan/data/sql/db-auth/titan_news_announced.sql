-- The website's news posts already announced in Discord (modules/mod-titan/accounts: DISCORD_NEWS_WEBHOOK), so each
-- post is announced once.
CREATE TABLE IF NOT EXISTS `titan_news_announced` (
    `slug` VARCHAR(120) NOT NULL,
    `announced_at` INT UNSIGNED NOT NULL,
    PRIMARY KEY (`slug`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
