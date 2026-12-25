-- The Runes of the Stormbound Conduit (23) and the Stormreaver (43) reworked together (the Conduit: Stormstrike
-- charges it, Fulmination the centre, Grounded Current new; the Stormreaver: pure lightning, Stormstrike only, new
-- options in new places): their picks are cleared, once, so their pickers choose again.

UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` IN (23, 43);
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` IN (23, 43);
