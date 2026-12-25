-- The Rune of the Forgebrand (93; runes.cpp's Forgebrand section): its aura answers the Hero's swings and harmful
-- spells that land (Brands from swings, Flame Shock and, with Storm and Forge, Nature spells); Lava Lash bursts the
-- Brands through spell_titan_rune_extended_hit (titan_runes.sql); Molten Wound ticks as rune damage over time.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_forgebrand';
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_dot' AND `spell_id` = 95612;
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(95600, 'spell_titan_rune_forgebrand'),
(95612, 'spell_titan_rune_dot');

-- Its procs: the Hero's swings and harmful spells that land (normal, crit or absorbed hits).
DELETE FROM `spell_proc` WHERE `SpellId` = 95600;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(95600, 0, 0, 0, 0, 0, 65540, 1, 2, 1027, 0, 0, 0, 100, 0, 0);

-- Its strikes carry the Hero's attack power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (95611, 95613, 95615);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(95611, 0, 0, 0, 0, 'Forgebrand - Forge Burst'),
(95613, 0, 0, 0, 0, 'Forgebrand - Molten Wound'),
(95615, 0, 0, 0, 0, 'Forgebrand - Forge Fire');
