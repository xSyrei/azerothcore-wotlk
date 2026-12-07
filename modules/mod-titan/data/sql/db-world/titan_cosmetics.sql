-- Emberforge cosmetics. Seraph Wings: a cloak (Drape of the Skyborn's look) that wears spell 94700 while equipped,
-- a hidden aura whose visual puts wings of flowing light on the back (client-patch/models/angel_wings.py; spell,
-- visual and effect in patch_spells.py, its spell_dbc row in titan_demon_hunter_spells.sql, the Item.dbc row in
-- patch_items.py). No stats: it is worn for its look. Given out with .additem 910040.
SET @WINGS := 910040;
SET @WINGS_SPELL := 94700;

DELETE FROM `item_template` WHERE `entry` = @WINGS;
INSERT INTO `item_template` (`entry`, `class`, `subclass`, `SoundOverrideSubclass`, `name`, `displayid`, `Quality`,
    `BuyCount`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `AllowableRace`, `ItemLevel`,
    `RequiredLevel`, `maxcount`, `stackable`, `spellid_1`, `spelltrigger_1`, `bonding`, `description`, `Material`,
    `sheath`) VALUES
(@WINGS, 4, 1, -1, 'Seraph Wings', 59001, 5, 1, 0, 0, 16, -1, -1, 1, 1, 1, 1, @WINGS_SPELL, 1, 1,
    'Wings of flowing light unfurl from your back.', 7, 0);
