-- The second batch's new runes (runes.cpp): the Soul Harvest (79; Haunt and Shadow Bolt landing; the ticks are the
-- periodic damage hook's), the Fel Barrage (80; Throw Glaive, Eye Beam and its ticks, Fel Barrage, Vengeful Retreat,
-- Fel Rush) and the Spellblade (81; Bind Spell School, the spells that mark Sigil-bound enemies: Sigil of Chains' pull,
-- Frost Nova, Death Grip; its aura reads the Hero's melee hits); every rank.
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
(90133, 'spell_titan_rune_spellblade'),
(-122, 'spell_titan_rune_spellblade'),
(49576, 'spell_titan_rune_spellblade'),
(94510, 'spell_titan_rune_spellblade'),
(94420, 'spell_titan_rune_spellblade_swing');

-- Their damage over time: Tormented Souls, Searing Bolts, the Spellblade's Attuned burn.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (94382, 94409, 94448) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94382, 'spell_titan_rune_dot'),
(94409, 'spell_titan_rune_dot'),
(94448, 'spell_titan_rune_dot');

-- Spell Sigil (the Spellblade's Sigil of Chains): the sigil's arming and pull, as Sigil of Chains'.
DELETE FROM `spell_script_names` WHERE `spell_id` = 94511;
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94511, 'spell_titan_dh_sigil_of_chains');

-- The Spellblade's aura procs on the Hero's melee hits that land, auto attacks and melee abilities (hit or crit).
DELETE FROM `spell_proc` WHERE `SpellId` = 94420;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94420, 0, 0, 0, 0, 0, 20, 1, 2, 3, 0, 0, 0, 100, 0, 0);

-- Their strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94378, 94379, 94380, 94383, 94407, 94408, 94410, 94439, 94440,
    94441, 94442, 94443, 94444, 94449, 94512, 94513, 94514, 94515, 94516, 94517, 94518, 94519, 94520, 94521, 94522,
    94523, 94524, 94525, 94526, 94527, 94528, 94529, 94530, 94531, 94532, 94558, 94559, 94560, 94561, 94562, 94563);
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
(94442, 0, 0, 0, 0, 'Spellblade - Fire Unleashed'),
(94443, 0, 0, 0, 0, 'Spellblade - Frost Unleashed'),
(94444, 0, 0, 0, 0, 'Spellblade - Arcane Unleashed'),
(94449, 0, 0, 0, 0, 'Spellblade - Attuned burn tick'),
(94512, 0, 0, 0, 0, 'Spellblade - Nature Spellstrike'),
(94513, 0, 0, 0, 0, 'Spellblade - Shadow Spellstrike'),
(94514, 0, 0, 0, 0, 'Spellblade - Holy Spellstrike'),
(94515, 0, 0, 0, 0, 'Spellblade - Nature Unleashed'),
(94516, 0, 0, 0, 0, 'Spellblade - Shadow Unleashed'),
(94517, 0, 0, 0, 0, 'Spellblade - Holy Unleashed'),
(94518, 0, 0, 0, 0, 'Spellblade - Frostfire Unleashed'),
(94519, 0, 0, 0, 0, 'Spellblade - Spellfire Unleashed'),
(94520, 0, 0, 0, 0, 'Spellblade - Firestorm Unleashed'),
(94521, 0, 0, 0, 0, 'Spellblade - Shadowflame Unleashed'),
(94522, 0, 0, 0, 0, 'Spellblade - Holyfire Unleashed'),
(94523, 0, 0, 0, 0, 'Spellblade - Spellfrost Unleashed'),
(94524, 0, 0, 0, 0, 'Spellblade - Froststorm Unleashed'),
(94525, 0, 0, 0, 0, 'Spellblade - Shadowfrost Unleashed'),
(94526, 0, 0, 0, 0, 'Spellblade - Holyfrost Unleashed'),
(94527, 0, 0, 0, 0, 'Spellblade - Astral Unleashed'),
(94528, 0, 0, 0, 0, 'Spellblade - Spellshadow Unleashed'),
(94529, 0, 0, 0, 0, 'Spellblade - Divine Unleashed'),
(94530, 0, 0, 0, 0, 'Spellblade - Plague Unleashed'),
(94531, 0, 0, 0, 0, 'Spellblade - Holystorm Unleashed'),
(94532, 0, 0, 0, 0, 'Spellblade - Twilight Unleashed'),
(94558, 0, 0, 0, 0, 'Spellblade - Fire Spell Sigil'),
(94559, 0, 0, 0, 0, 'Spellblade - Frost Spell Sigil'),
(94560, 0, 0, 0, 0, 'Spellblade - Arcane Spell Sigil'),
(94561, 0, 0, 0, 0, 'Spellblade - Nature Spell Sigil'),
(94562, 0, 0, 0, 0, 'Spellblade - Shadow Spell Sigil'),
(94563, 0, 0, 0, 0, 'Spellblade - Holy Spell Sigil');
