-- Totem models for every race (player_totem_model: a model per totem slot, 1 fire to 4 air, and race). Blizzard's
-- only cover the shaman races (Orc, Dwarf, Tauren, Troll, Draenei); on Emberforge any Hero can drop totems, and a
-- race without rows got no model at all. The Alliance's others (Human, Night Elf, Gnome, Void Elf) take the Dwarf's
-- totems, the Horde's (Undead, Blood Elf) the Orc's.
DELETE FROM `player_totem_model` WHERE `RaceID` IN (1, 4, 5, 7, 9, 10);
INSERT INTO `player_totem_model` (`TotemID`, `RaceID`, `ModelID`) VALUES
-- Human, Night Elf, Gnome, Void Elf: the Dwarf's (30754, 30753, 30755, 30736)
(1, 1, 30754), (2, 1, 30753), (3, 1, 30755), (4, 1, 30736),
(1, 4, 30754), (2, 4, 30753), (3, 4, 30755), (4, 4, 30736),
(1, 7, 30754), (2, 7, 30753), (3, 7, 30755), (4, 7, 30736),
(1, 9, 30754), (2, 9, 30753), (3, 9, 30755), (4, 9, 30736),
-- Undead, Blood Elf: the Orc's (30758, 30757, 30759, 30756)
(1, 5, 30758), (2, 5, 30757), (3, 5, 30759), (4, 5, 30756),
(1, 10, 30758), (2, 10, 30757), (3, 10, 30759), (4, 10, 30756);
