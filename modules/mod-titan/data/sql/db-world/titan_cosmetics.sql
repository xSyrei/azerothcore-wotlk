-- Emberforge cosmetics. Seraph Wings: a consumable (Spell_Holy_DivineIntervention's icon) that teaches spell 94700 for
-- good, in the spellbook's General tab: cast, it puts wings of flowing light on the back (a buff that lasts until
-- cancelled, through death too); cast again, it folds them away (spell_titan_seraph_wings, src/cosmetics.cpp).
-- The wings: client-patch/models/angel_wings.py; spell, visual and effect in patch_spells.py, its spell_dbc row in
-- titan_demon_hunter_spells.sql, the Item.dbc row in patch_items.py. Given out with .additem 910040. The same in
-- violet (910041, spell 94701) and crimson (910042, spell 94702); wearing one pair takes off the others. The
-- Blazing Champion's Wings (910043, spell 94703): the wings ablaze, taught to every Hero who clears the Firepit's
-- wave 105 (src/firepit.cpp), the item for a GM's hand.
SET @WINGS := 910040;
SET @WINGS_SPELL := 94700;
SET @LEARNING := 483;

DELETE FROM `item_template` WHERE `entry` IN (@WINGS, @WINGS + 1, @WINGS + 2, @WINGS + 3);
INSERT INTO `item_template` (`entry`, `class`, `subclass`, `SoundOverrideSubclass`, `name`, `displayid`, `Quality`,
    `BuyCount`, `BuyPrice`, `SellPrice`, `InventoryType`, `AllowableClass`, `AllowableRace`, `ItemLevel`,
    `RequiredLevel`, `maxcount`, `stackable`, `spellid_1`, `spelltrigger_1`, `spellcharges_1`, `spellid_2`,
    `spelltrigger_2`, `bonding`, `description`, `Material`, `sheath`) VALUES
(@WINGS, 0, 8, -1, 'Seraph Wings', 12931, 5, 1, 0, 0, 0, -1, -1, 1, 1, 0, 1, @LEARNING, 0, -1, @WINGS_SPELL, 6, 1,
    'Teaches you to unfurl wings of flowing light from your back.', 4, 0),
(@WINGS + 1, 0, 8, -1, 'Violet Seraph Wings', 12931, 5, 1, 0, 0, 0, -1, -1, 1, 1, 0, 1, @LEARNING, 0, -1,
    @WINGS_SPELL + 1, 6, 1, 'Teaches you to unfurl wings of violet light from your back.', 4, 0),
(@WINGS + 2, 0, 8, -1, 'Crimson Seraph Wings', 12931, 5, 1, 0, 0, 0, -1, -1, 1, 1, 0, 1, @LEARNING, 0, -1,
    @WINGS_SPELL + 2, 6, 1, 'Teaches you to unfurl wings of crimson light from your back.', 4, 0),
(@WINGS + 3, 0, 8, -1, 'Blazing Champion''s Wings', 12931, 5, 1, 0, 0, 0, -1, -1, 1, 1, 0, 1, @LEARNING, 0, -1,
    @WINGS_SPELL + 3, 6, 1, 'Teaches you to unfurl blazing wings of flame from your back.', 4, 0);

-- Casting the wings again folds them away; one pair at a time.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_seraph_wings';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(@WINGS_SPELL, 'spell_titan_seraph_wings'),
(@WINGS_SPELL + 1, 'spell_titan_seraph_wings'),
(@WINGS_SPELL + 2, 'spell_titan_seraph_wings'),
(@WINGS_SPELL + 3, 'spell_titan_seraph_wings');
