-- Re-run 2026-12-23: its spell_titan_rune_dot bindings were cleared by titan_runes.sql's (now its own only).
-- The Rune of the Veilblade (92; runes.cpp's Veilblade section): the rogue's generators and spenders (every rank)
-- run it through spell_titan_rune_veilblade (the Scarlet Craving's run there too); Crimson Tempest (Slice and Dice's
-- place) and Predator's Fury (Vanish's; Shadow Stalker once) through their own; its bleeds tick as rune damage over
-- time (Crimson Crescendo's 95534 retired with its option, three choices a slot: its DELETE kept).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_veilblade',
    'spell_titan_rune_crimson_tempest', 'spell_titan_rune_predators_fury', 'spell_titan_rune_shadow_stalker');
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_dot'
    AND `spell_id` IN (95530, 95532, 95534, 95537);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
-- Generators: Sinister Strike, Sabre Slash, Backstab, Hemorrhage, Ghostly Strike, Gouge, Ambush, Garrote, Shiv,
-- Mutilate and its two hits; in Cat Form, Claw, Rake, Shred, Mangle (Cat), Ravage and Pounce.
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
(-1082, 'spell_titan_rune_veilblade'),
(-1822, 'spell_titan_rune_veilblade'),
(-5221, 'spell_titan_rune_veilblade'),
(-33876, 'spell_titan_rune_veilblade'),
(-6785, 'spell_titan_rune_veilblade'),
(-9005, 'spell_titan_rune_veilblade'),
-- Spenders: Eviscerate, Envenom, Rupture, Deadly Throw, Slice and Dice, Kidney Shot, Expose Armor, Crimson Tempest;
-- in Cat Form, Rip, Ferocious Bite, Maim and Savage Roar.
(-2098, 'spell_titan_rune_veilblade'),
(-32645, 'spell_titan_rune_veilblade'),
(-1943, 'spell_titan_rune_veilblade'),
(-26679, 'spell_titan_rune_veilblade'),
(-5171, 'spell_titan_rune_veilblade'),
(-408, 'spell_titan_rune_veilblade'),
(8647, 'spell_titan_rune_veilblade'),
(95536, 'spell_titan_rune_veilblade'),
(-1079, 'spell_titan_rune_veilblade'),
(-22568, 'spell_titan_rune_veilblade'),
(-22570, 'spell_titan_rune_veilblade'),
(52610, 'spell_titan_rune_veilblade'),
(95536, 'spell_titan_rune_crimson_tempest'),
(95527, 'spell_titan_rune_predators_fury'),
(95530, 'spell_titan_rune_dot'),
(95532, 'spell_titan_rune_dot'),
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
