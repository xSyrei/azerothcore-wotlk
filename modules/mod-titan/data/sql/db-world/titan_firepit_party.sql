-- The Firepit's party tactics (src/firepit.cpp PartyTactics): the Flame Wave's cast done, every Hero burns.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_firepit_flame_wave';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(93497, 'spell_titan_firepit_flame_wave');

-- Onyxia's Broodguards (src/firepit.cpp, wave 105): Stoke the Clutch's cast done heats their nest; Flame Cleave's
-- strikes its wedge.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_firepit_stoke',
    'spell_titan_firepit_flame_cleave');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(93964, 'spell_titan_firepit_stoke'),
(93965, 'spell_titan_firepit_flame_cleave');
