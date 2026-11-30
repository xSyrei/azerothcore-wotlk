-- The second batch's new runes (runes.cpp): the Soul Harvest (79; Haunt and Shadow Bolt landing; the ticks are the
-- periodic damage hook's), the Fel Barrage (80; Throw Glaive, Eye Beam and its ticks, Fel Barrage, Vengeful Retreat,
-- Fel Rush) and the Spellblade (81; the Mage's spells that discharge the weapon, Blink, Arcane Power; its aura reads
-- the Hero's swings); every rank.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_soul_harvest', 'spell_titan_rune_fel_barrage',
    'spell_titan_rune_spellblade', 'spell_titan_rune_spellblade_swing');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-48181, 'spell_titan_rune_soul_harvest'),
(-686, 'spell_titan_rune_soul_harvest'),
(90111, 'spell_titan_rune_fel_barrage'),
(90105, 'spell_titan_rune_fel_barrage'),
(90106, 'spell_titan_rune_fel_barrage'),
(90121, 'spell_titan_rune_fel_barrage'),
(90109, 'spell_titan_rune_fel_barrage'),
(90103, 'spell_titan_rune_fel_barrage'),
(-2136, 'spell_titan_rune_spellblade'),
(-1449, 'spell_titan_rune_spellblade'),
(-122, 'spell_titan_rune_spellblade'),
(-120, 'spell_titan_rune_spellblade'),
(-11113, 'spell_titan_rune_spellblade'),
(-31661, 'spell_titan_rune_spellblade'),
(-30455, 'spell_titan_rune_spellblade'),
(1953, 'spell_titan_rune_spellblade'),
(12042, 'spell_titan_rune_spellblade'),
(94420, 'spell_titan_rune_spellblade_swing');

-- Their damage over time: Tormented Souls, Searing Bolts.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (94382, 94409) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94382, 'spell_titan_rune_dot'),
(94409, 'spell_titan_rune_dot');

-- The Spellblade's aura procs on the Hero's swings that land (hit or crit).
DELETE FROM `spell_proc` WHERE `SpellId` = 94420;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94420, 0, 0, 0, 0, 0, 4, 1, 2, 3, 0, 0, 0, 100, 0, 0);

-- Their strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94378, 94379, 94380, 94383, 94407, 94408, 94410, 94439, 94440, 94441,
    94442, 94443, 94444);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94378, 0, 0, 0, 0, 'Soul Harvest - Soul Reap'),
(94379, 0, 0, 0, 0, 'Soul Harvest - Soul Echo'),
(94380, 0, 0, 0, 0, 'Soul Harvest - Wailing Souls'),
(94383, 0, 0, 0, 0, 'Soul Harvest - Tormented Souls tick'),
(94407, 0, 0, 0, 0, 'Fel Barrage - Fel Bolt'),
(94408, 0, 0, 0, 0, 'Fel Barrage - Volatile Glaive'),
(94410, 0, 0, 0, 0, 'Fel Barrage - Searing Bolts tick'),
(94439, 0, 0, 0, 0, 'Spellblade - Fire Spellstrike'),
(94440, 0, 0, 0, 0, 'Spellblade - Frost Spellstrike'),
(94441, 0, 0, 0, 0, 'Spellblade - Arcane Spellstrike'),
(94442, 0, 0, 0, 0, 'Spellblade - Fire Discharge'),
(94443, 0, 0, 0, 0, 'Spellblade - Frost Discharge'),
(94444, 0, 0, 0, 0, 'Spellblade - Arcane Discharge');
