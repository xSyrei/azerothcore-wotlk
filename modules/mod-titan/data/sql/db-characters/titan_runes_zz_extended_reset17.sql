-- The Shattered Sun (31) reworked (Sunshards gone: a sun turns between Dawn and Dusk over the Hero, its Eclipse
-- shattered by the first Fire or Frost spell cast in it; its slots now Dawn, Dusk and Eclipse, with 15 new options).
-- Once (a new file runs once): its picks are cleared, to choose again.
UPDATE `titan_runes` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 31;
UPDATE `titan_runes_second` SET `invocation` = 0, `manifestation` = 0, `adaptation` = 0 WHERE `rune` = 31;
