-- Runic Enhancement Unlearning Scroll: unbinds both of the active specialization's Legendary Runes
-- (src/item_titan_rune_unlearning_scroll.cpp). Sold by the Keeper of the Ember for 7,500 Emberspark (ItemExtendedCost
-- 3903, titan_emberspark_token.sql; npc_vendor, titan_prestige.sql). Spell 90608 (instant, empty) only makes the item
-- usable in the 3.3.5 client and is never cast. Display 90004: its icon (client-patch/patch_items.py).
SET @ENTRY := 910060;
SET @CARRIER_SPELL := 90608;

DELETE FROM `item_template` WHERE `entry` = @ENTRY;
INSERT INTO `item_template` (`entry`, `class`, `subclass`, `SoundOverrideSubclass`, `name`, `displayid`, `Quality`,
    `Flags`, `BuyPrice`, `SellPrice`, `ItemLevel`, `RequiredLevel`, `stackable`, `bonding`, `spellid_1`,
    `spelltrigger_1`, `spellcharges_1`, `description`, `ScriptName`) VALUES
(@ENTRY, 0, 8, -1, 'Runic Enhancement Unlearning Scroll', 90004, 4, 0, 0, 0, 1, 1, 20, 1, @CARRIER_SPELL, 0, -1,
    'Unbinds both of your current specialization''s Legendary Runes, so you can choose them again.',
    'item_titan_rune_unlearning_scroll');
