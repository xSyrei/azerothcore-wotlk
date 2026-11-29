-- The rune rework: nearly every rune's Extended Options changed (the Sanctified Paragon, the Stormbound Conduit, Echoing
-- Thunder, the Wellspring, the Wandering Mist, 22-26; the Dawnbound Crusader through the Iron Reckoning, 29-54,
-- reworked; the new runes 55-66). Once (a new file runs once): the picks of every one of them are cleared, to choose
-- again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0
    WHERE `rune` BETWEEN 22 AND 26 OR `rune` BETWEEN 29 AND 66;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0
    WHERE `rune` BETWEEN 22 AND 26 OR `rune` BETWEEN 29 AND 66;
