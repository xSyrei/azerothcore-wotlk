-- Spells the Splintered Crown's rework no longer uses (Gathering Blizzard and Deep Freeze). patch_spells.py no longer
-- writes them, so its DELETE no longer clears them: this does, once.
DELETE FROM `spell_dbc` WHERE `ID` IN (91812, 91813);
