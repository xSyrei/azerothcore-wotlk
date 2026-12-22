-- The Rune of the Veilblade (92; runes.cpp's Veilblade section): the rogue's generators and spenders (every rank)
-- run it through spell_titan_rune_veilblade; Crimson Tempest (Slice and Dice's place) and Shadow Stalker (Vanish's)
-- through their own; its bleeds tick as rune damage over time.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_veilblade',
    'spell_titan_rune_crimson_tempest', 'spell_titan_rune_shadow_stalker');
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_dot'
    AND `spell_id` IN (95530, 95532, 95534, 95537);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
-- Generators: Sinister Strike, Sabre Slash, Backstab, Hemorrhage, Ghostly Strike, Gouge, Ambush, Garrote, Shiv,
-- Mutilate and its two hits.
(-1752, 'spell_titan_rune_veilblade'),
(91370, 'spell_titan_rune_veilblade'),
(-53, 'spell_titan_rune_veilblade'),
(-16511, 'spell_titan_rune_veilblade'),
(14278, 'spell_titan_rune_veilblade'),
(1776, 'spell_titan_rune_veilblade'),
(-8676, 'spell_titan_rune_veilblade'),
(-703, 'spell_titan_rune_veilblade'),
(5938, 'spell_titan_rune_veilblade'),
(-1329, 'spell_titan_rune_veilblade'),
(-5374, 'spell_titan_rune_veilblade'),
(-27576, 'spell_titan_rune_veilblade'),
-- Spenders: Eviscerate, Envenom, Rupture, Deadly Throw, Slice and Dice, Kidney Shot, Expose Armor, Crimson Tempest.
(-2098, 'spell_titan_rune_veilblade'),
(-32645, 'spell_titan_rune_veilblade'),
(-1943, 'spell_titan_rune_veilblade'),
(-26679, 'spell_titan_rune_veilblade'),
(-5171, 'spell_titan_rune_veilblade'),
(-408, 'spell_titan_rune_veilblade'),
(8647, 'spell_titan_rune_veilblade'),
(95536, 'spell_titan_rune_veilblade'),
(95536, 'spell_titan_rune_crimson_tempest'),
(95527, 'spell_titan_rune_shadow_stalker'),
(95530, 'spell_titan_rune_dot'),
(95532, 'spell_titan_rune_dot'),
(95534, 'spell_titan_rune_dot'),
(95537, 'spell_titan_rune_dot');

-- Its strikes and bleeds carry the Hero's damage already (shares of their hits, runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (95528, 95529, 95531, 95533, 95535, 95538, 95541, 95542);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(95528, 0, 0, 0, 0, 'Veilblade - Secret Technique cleave'),
(95529, 0, 0, 0, 0, 'Veilblade - Sweeping strike'),
(95531, 0, 0, 0, 0, 'Veilblade - Veiled Rupture'),
(95533, 0, 0, 0, 0, 'Veilblade - Crimson Opening'),
(95535, 0, 0, 0, 0, 'Veilblade - Crimson Crescendo'),
(95538, 0, 0, 0, 0, 'Veilblade - Crimson Tempest'),
(95541, 0, 0, 0, 0, 'Veilblade - Veil of Blood'),
(95542, 0, 0, 0, 0, 'Veilblade - Final Performance');
