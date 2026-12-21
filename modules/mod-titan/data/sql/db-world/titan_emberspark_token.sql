-- Emberspark as an item (src/emberspark.cpp): the account's balance (auth titan_emberspark) shown in the currency
-- slots, so the client's own windows can show it: the Currency tab (CurrencyTypes) and prices in the Keeper of the
-- Ember's merchant window (ItemExtendedCost naming it). The item follows the balance (set on login and before the
-- Keeper's goods, moved by every gain and spending); the balance is what is spent, never the item: the Keeper's
-- purchases are taken over by the script (src/prestige.cpp). Bound, worthless to vendors, a currency token
-- (BagFamily 8192, as Emblem of Frost). Client side: client-patch/patch_items.py (Item, ItemDisplayInfo,
-- ItemExtendedCost, CurrencyTypes rows to match).
SET @TOKEN := 910050;

DELETE FROM `item_template` WHERE `entry` = @TOKEN;
INSERT INTO `item_template` (`entry`, `class`, `subclass`, `SoundOverrideSubclass`, `name`, `displayid`, `Quality`,
    `Flags`, `BuyCount`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `AllowableRace`, `ItemLevel`,
    `RequiredLevel`, `maxcount`, `stackable`, `bonding`, `description`, `Material`, `BagFamily`) VALUES
(@TOKEN, 10, 0, -1, 'Emberspark', 90003, 5, 0, 1, 0, 0, 0, -1, -1, 1, 0, 0, 2147483647, 1,
    'Project Emberforge''s currency, shared by every character on your account.', -1, 8192);

-- The Keeper's prices (npc_vendor, titan_prestige.sql): 500, 5,000 and 7,500 Emberspark.
DELETE FROM `itemextendedcost_dbc` WHERE `ID` IN (3901, 3902, 3903);
INSERT INTO `itemextendedcost_dbc` (`ID`, `HonorPoints`, `ArenaPoints`, `ArenaBracket`, `ItemID_1`, `ItemID_2`,
    `ItemID_3`, `ItemID_4`, `ItemID_5`, `ItemCount_1`, `ItemCount_2`, `ItemCount_3`, `ItemCount_4`, `ItemCount_5`,
    `RequiredArenaRating`, `ItemPurchaseGroup`) VALUES
(3901, 0, 0, 0, @TOKEN, 0, 0, 0, 0, 500, 0, 0, 0, 0, 0, 0),
(3902, 0, 0, 0, @TOKEN, 0, 0, 0, 0, 5000, 0, 0, 0, 0, 0, 0),
(3903, 0, 0, 0, @TOKEN, 0, 0, 0, 0, 7500, 0, 0, 0, 0, 0, 0);

-- In the Currency tab, under Miscellaneous (category 1); bit 40 of the known currencies (Blizzard's use 1-29).
DELETE FROM `currencytypes_dbc` WHERE `ID` = 901;
INSERT INTO `currencytypes_dbc` (`ID`, `ItemID`, `CategoryID`, `BitIndex`) VALUES
(901, @TOKEN, 1, 40);
