-- Spells the runes no longer use (Twin Bind's fused Unleashed, and auras and strikes replaced in the rune redesigns).
-- patch_spells.py no longer writes them, so its DELETE no longer clears them: this does, once.
DELETE FROM `spell_dbc` WHERE `ID` IN (90754, 90952, 91344, 91345, 91347, 91359, 91442, 91461, 91462,
    94518, 94519, 94520, 94521, 94522, 94523, 94524, 94525, 94526, 94527, 94528, 94529, 94530, 94531, 94532);
DELETE FROM `spell_bonus_data` WHERE `entry` = 90754 OR `entry` BETWEEN 94518 AND 94532;
