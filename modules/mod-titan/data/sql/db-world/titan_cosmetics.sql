-- Emberforge cosmetics. Seraph Wings: a consumable (Spell_Holy_DivineIntervention's icon) that teaches spell 94700 for
-- good, in the spellbook's General tab: cast, it puts wings of flowing light on the back (a buff that lasts until
-- cancelled, through death too); cast again, it folds them away (spell_titan_cosmetic_toggle, src/cosmetics.cpp).
-- The wings: client-patch/models/angel_wings.py; spell, visual and effect in patch_spells.py, its spell_dbc row in
-- titan_demon_hunter_spells.sql, the Item.dbc row in patch_items.py. Given out with .additem 910040. The same in
-- violet (910041, spell 94701) and crimson (910042, spell 94702); wearing one pair takes off the others. The
-- Blazing Champion's Wings (910043, spell 94703): the wings ablaze, taught to every Hero who clears the Firepit's
-- wave 105 (src/firepit.cpp), the item for a GM's hand. The Wings of the Elysian (910044, spell 94736): six
-- wings of radiant white and gold light (client-patch/models/angel_wings.py's 'elysian').
SET @WINGS := 910040;
SET @WINGS_SPELL := 94700;
SET @LEARNING := 483;

DELETE FROM `item_template` WHERE `entry` IN (@WINGS, @WINGS + 1, @WINGS + 2, @WINGS + 3, @WINGS + 4);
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
    @WINGS_SPELL + 3, 6, 1, 'Teaches you to unfurl blazing wings of flame from your back.', 4, 0),
(@WINGS + 4, 0, 8, -1, 'Wings of the Elysian', 12931, 5, 1, 0, 0, 0, -1, -1, 1, 1, 0, 1, @LEARNING, 0, -1,
    @WINGS_SPELL + 36, 6, 1, 'Teaches you to unfurl great wings of ivory and gold from your back.', 4, 0);

-- Casting a cosmetic again takes it off; one pair of wings at a time, one weapon glow at a time
-- (spell_titan_cosmetic_toggle). The Firepit's cosmetics (its achievements' rewards, src/firepit_achievements.cpp):
-- the weapon glows Emberglow (94704), Frostfire Glow (94705) and Searing Glow (94706), their weapons shown in a stock
-- enchantment's glow (spell_titan_weapon_glow); Ember Footprints (94707); Flamewreath (94708), a halo of fire; the
-- legends' rewards: Phoenix Wings (94709), Molten Wings (94710), Ashen Wings (94711), Wings of the Inferno (94712),
-- Cinderstorm (94713), Runeforged Glow (94714, a weapon glow), Lord Marrowgar's Wings of the Frozen Monstrosity
-- (94735) and the Wings of the Elysian (94736).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_seraph_wings', 'spell_titan_cosmetic_toggle',
    'spell_titan_weapon_glow');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(@WINGS_SPELL, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 1, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 2, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 3, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 4, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 5, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 6, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 7, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 8, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 9, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 10, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 11, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 12, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 13, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 14, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 35, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 36, 'spell_titan_cosmetic_toggle'),
(@WINGS_SPELL + 4, 'spell_titan_weapon_glow'),
(@WINGS_SPELL + 5, 'spell_titan_weapon_glow'),
(@WINGS_SPELL + 6, 'spell_titan_weapon_glow'),
(@WINGS_SPELL + 14, 'spell_titan_weapon_glow');
