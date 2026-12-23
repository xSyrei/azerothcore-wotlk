-- The Mage's Conjure Refreshment makes food that needs the level Wildcard asks for its spell's rank (wildcard.cpp,
-- Reachable): 40 + the levels past 60, at most 59. Rank 1 (42955, trainer level 75) is the Hero's from level 55, but
-- its Conjured Mana Pie (43518) said 74, so a Hero who rolled it could conjure food no one can eat at the cap of 60.
-- Rank 2 (42956, level 80: 59) and its Conjured Mana Strudel (43523, said 80) likewise, should a Hero ever hold one
-- (Ritual of Refreshment's rank 2 table also hands it out). The other conjured food, water and healthstones past 60
-- (the Croissant, Glacier Water, Mana Biscuit, Demonic and Fel Healthstones) come only from ranks past 60 (never
-- learned) or banned abilities (Ritual of Refreshment): they keep their levels. Only the item's required level stood
-- in the way: its food and drink auras ask no level. Named zzzz_ to run after zz_titan_squish.sql. Safe to run again.

UPDATE `item_template` SET `RequiredLevel` = 55 WHERE `entry` = 43518;
UPDATE `item_template` SET `RequiredLevel` = 59 WHERE `entry` = 43523;
