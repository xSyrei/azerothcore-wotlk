-- Arcane Mind (34) reworked (Insight gone: Pressure raises its Arcane damage as the mana falls, Arcane Missiles is
-- free and brings mana back, Arcane Barrage spends it, and Mind Unbound takes Evocation's place; its slots now
-- Pressure, Steering and Unbound, with 15 new options). Once (a new file runs once): its picks are cleared, to
-- choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 34;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 34;
