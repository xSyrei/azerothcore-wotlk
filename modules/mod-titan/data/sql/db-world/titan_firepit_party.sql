-- The Firepit's party tactics (src/firepit.cpp PartyTactics): the Flame Wave's cast done, every Hero burns.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_firepit_flame_wave';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(93497, 'spell_titan_firepit_flame_wave');
