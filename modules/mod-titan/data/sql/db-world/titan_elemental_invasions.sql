-- Elemental Invasions (game_event 13): the four invasion bosses, Baron Charr (Un'Goro Crater), Princess Tempestria
-- (Winterspring), The Windreaver (Silithus) and Avalanchion (Azshara), and their invaders are spawned only while the
-- event is active. Stock ships it with end_time = start_time (2000-01-01), so the event can never start and none of
-- them ever spawn. Kept active for good here: the bosses' own respawn timers (2.3 to 3 days) pace the invasions,
-- and their SmartAI opens the rifts and wakes the invaders on each respawn, closing the rifts on death.
UPDATE `game_event` SET `start_time` = '2000-01-01 14:00:00', `end_time` = '2037-12-31 00:00:00',
    `occurence` = 525600, `length` = 525600 WHERE `eventEntry` = 13;
