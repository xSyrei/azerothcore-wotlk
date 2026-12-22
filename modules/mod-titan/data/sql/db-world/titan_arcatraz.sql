-- The Arcatraz' opening: the Protean Horrors (and the Protean Spawn their Nightmares split into) pour out without end
-- while the Arcatraz Defenders hold them back. Normal creatures, yet made to hit like elites (DamageModifier 4 and
-- 3.3): with the dungeon's scaling on top, a stream of them was more than a group could stand. Halved.
-- (Their fight with the Defenders: dungeon_scaling.cpp, CreatureFightScale.)
UPDATE `creature_template` SET `DamageModifier` = 2 WHERE `entry` = 20865;     -- Protean Horror (4)
UPDATE `creature_template` SET `DamageModifier` = 1.65 WHERE `entry` = 21395;  -- Protean Spawn (3.3)
