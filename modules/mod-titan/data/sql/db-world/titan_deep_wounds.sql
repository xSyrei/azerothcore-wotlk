-- Deep Wounds' bleed only from a single target's critical hit, never an area ability's (hero_resources.cpp,
-- spell_titan_deep_wounds_single_target), beside the core's own script.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_deep_wounds_single_target';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES (-12834, 'spell_titan_deep_wounds_single_target');
