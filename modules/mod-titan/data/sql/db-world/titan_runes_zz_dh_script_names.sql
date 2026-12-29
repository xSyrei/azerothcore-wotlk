-- The rune scripts on the Demon Hunter's first spells. titan_demon_hunter_scripts.sql cleared every script of
-- 90100-90105 whenever it ran again (each time it changed), not only its own, so these went with it: the Fel
-- Tempest's storms (Blade Dance, Eye Beam, Chaos Strike), the Fel Barrage's, the rune tiers' and the Extended
-- Options' hits. Its DELETE now keeps to its own script; this puts the lost ones back.
DELETE FROM `spell_script_names` WHERE (`spell_id`, `ScriptName`) IN (
    (90100, 'spell_titan_rune_tier_hit'),
    (90101, 'spell_titan_rune_extended_hit'),
    (90101, 'spell_titan_rune_fel_tempest'),
    (90102, 'spell_titan_rune_fel_tempest'),
    (90105, 'spell_titan_rune_fel_tempest'),
    (90101, 'spell_titan_rune_fel_barrage'),
    (90105, 'spell_titan_rune_fel_barrage'));
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(90100, 'spell_titan_rune_tier_hit'),
(90101, 'spell_titan_rune_extended_hit'),
(90101, 'spell_titan_rune_fel_tempest'),
(90102, 'spell_titan_rune_fel_tempest'),
(90105, 'spell_titan_rune_fel_tempest'),
(90101, 'spell_titan_rune_fel_barrage'),
(90105, 'spell_titan_rune_fel_barrage');
