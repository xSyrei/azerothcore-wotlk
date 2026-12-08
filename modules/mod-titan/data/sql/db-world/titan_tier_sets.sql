-- Firepit Tier II's tier sets (tools/scaling/firepit_gear.py, client-patch/patch_tier_sets.py, src/tier_sets.cpp).
-- The procs: Contender, Scholar and Sniper's 6 piece on a critical strike; Guard's on a dodge, parry or block (once
-- every 6 sec); Medic's on a critical heal.
DELETE FROM `spell_proc` WHERE `SpellId` IN (94717, 94721, 94725, 94729, 94733);
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94717, 0, 0, 0, 0, 0, 0, 1, 2, 2, 2, 0, 0, 100, 0, 0),
(94721, 0, 0, 0, 0, 0, 0, 0, 2, 112, 0, 0, 0, 100, 6000, 0),
(94725, 0, 0, 0, 0, 0, 0, 1, 2, 2, 0, 0, 0, 100, 0, 0),
(94729, 0, 0, 0, 0, 0, 0, 2, 2, 2, 0, 0, 0, 100, 0, 0),
(94733, 0, 0, 0, 0, 0, 0, 1, 2, 2, 2, 0, 0, 100, 0, 0);

DELETE FROM `spell_script_names` WHERE `spell_id` IN (94721, 94729);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94721, 'spell_titan_set_unbreaking_guard'),
(94729, 'spell_titan_set_unyielding_medic');

-- The ward and the mend: amounts the scripts set, no power of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94722, 94730);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94722, 0, 0, 0, 0, 'Unbreaking Ward'),
(94730, 0, 0, 0, 0, 'Unyielding Mending');
