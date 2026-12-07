-- The Festering Host (56) reworked (uncapped Ghouls from the diseases, fed to Death Coil and Blood Boil; Ghoul Frenzy
-- and the Army; its slots now Horde, Feast and Legion, with 15 new options). Once (a new file runs once): its picks
-- are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 56;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 56;
