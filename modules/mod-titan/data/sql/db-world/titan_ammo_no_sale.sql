-- Arrows and bullets (item class 6, Projectile) sell for nothing: the Hero's ammo is topped up for free
-- (hero_equipment.cpp's EnsureAmmo, back to AMMO_STACK whenever it runs low), so selling it to a vendor and
-- having it refilled was money without end.
UPDATE `item_template` SET `SellPrice` = 0 WHERE `class` = 6;
