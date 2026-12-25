-- Sunstrider Isle's quests for every Horde race (the Valley of Trials' portal takes any Horde Hero there,
-- titan_start_portals.sql): the chain stock gives the Blood Elf alone (AllowableRaces 512) opened to the Horde's
-- mask (690: Orc, Undead, Tauren, Troll, Blood Elf). Thirst Unending (8346) stays the Blood Elf's: it needs Arcane
-- Torrent, their racial, and no quest after it needs it.
UPDATE `quest_template` SET `AllowableRaces` = 690 WHERE `ID` IN (8325, 8326, 8327, 8330, 8334, 8335, 8336, 8338,
    8345, 8347, 10068, 10069, 10070, 10071, 10072, 10073);
