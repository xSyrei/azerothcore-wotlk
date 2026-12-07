-- Emberforge cosmetics. Seraph Wings: a cloak (Drape of the Skyborn's look) that wears spell 94700 while equipped,
-- a hidden aura whose visual puts wings of flowing light on the back (client-patch/models/angel_wings.py; spell,
-- visual and effect in patch_spells.py, its spell_dbc row in titan_demon_hunter_spells.sql, the Item.dbc row in
-- patch_items.py). No stats: it is worn for its look. Given out with .additem 910040. The same in violet (910041, spell
-- 94701) and crimson (910042, spell 94702).
SET @WINGS := 910040;
SET @WINGS_SPELL := 94700;

DELETE FROM `item_template` WHERE `entry` IN (@WINGS, @WINGS + 1, @WINGS + 2);
INSERT INTO `item_template` (`entry`, `class`, `subclass`, `SoundOverrideSubclass`, `name`, `displayid`, `Quality`,
    `BuyCount`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `AllowableRace`, `ItemLevel`,
    `RequiredLevel`, `maxcount`, `stackable`, `spellid_1`, `spelltrigger_1`, `bonding`, `description`, `Material`,
    `sheath`) VALUES
(@WINGS, 4, 1, -1, 'Seraph Wings', 59001, 5, 1, 0, 0, 16, -1, -1, 1, 1, 1, 1, @WINGS_SPELL, 1, 1,
    'Wings of flowing light unfurl from your back.', 7, 0),
(@WINGS + 1, 4, 1, -1, 'Violet Seraph Wings', 59001, 5, 1, 0, 0, 16, -1, -1, 1, 1, 1, 1, @WINGS_SPELL + 1, 1, 1,
    'Wings of violet light unfurl from your back.', 7, 0),
(@WINGS + 2, 4, 1, -1, 'Crimson Seraph Wings', 59001, 5, 1, 0, 0, 16, -1, -1, 1, 1, 1, 1, @WINGS_SPELL + 2, 1, 1,
    'Wings of crimson light unfurl from your back.', 7, 0);
