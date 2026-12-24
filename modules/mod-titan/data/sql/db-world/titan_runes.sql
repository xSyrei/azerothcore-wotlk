-- Legendary Runes (src/runes.cpp; the spells 90730-91543: client-patch/patch_runes.py, in
-- titan_demon_hunter_spells.sql). The runes' creatures. 910120-910121 were the removed Rune of Fel Commandment's
-- Felguard and imp: deleted here, never reused.
-- The removed runes' spells (Fel Commandment 90700-90729; the Threefold Grave 90830-90859 but for Bloodletting 90833
-- and Hollow Flay 90834, the Unbroken Onslaught's and the Hollow Congregation's): gone from the spell data.
DELETE FROM `spell_dbc` WHERE `ID` BETWEEN 90700 AND 90729
    OR (`ID` BETWEEN 90830 AND 90859 AND `ID` NOT IN (90833, 90834));

SET @FELGUARD := 910120;
SET @IMP := 910121;
SET @HOLLOW_ECHO := 910122;
SET @SPECTRAL_BEAST := 910123;
SET @PHANTOM_ASSASSIN := 910124;
DELETE FROM `creature_template` WHERE `entry` IN (@FELGUARD, @IMP, @HOLLOW_ECHO, @SPECTRAL_BEAST,
    @PHANTOM_ASSASSIN);
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@HOLLOW_ECHO, 0, 0, 0, 0, 0, 'Hollow Acolyte', 'Hollow Congregation', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 8, 33554434, 0, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    0, 'npc_titan_rune_hollow_echo', 0),
(@SPECTRAL_BEAST, 0, 0, 0, 0, 0, 'Spectral Beast', 'Wild Hunt', NULL, 0, 1, 80, 0, 35, 0, 1.2, 1.6, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    0, 'npc_titan_rune_spectral_beast', 0),
(@PHANTOM_ASSASSIN, 0, 0, 0, 0, 0, 'Phantom Assassin', 'Spectral Blade', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1,
    20, 0, 0, 1, 2000, 2000, 1, 1, 4, 33554434, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1,
    0, 0, 'npc_titan_rune_phantom_assassin', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (@FELGUARD, @IMP, @HOLLOW_ECHO, @SPECTRAL_BEAST,
    @PHANTOM_ASSASSIN);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@HOLLOW_ECHO, 0, 11686, 1, 1, 0),
(@SPECTRAL_BEAST, 0, 903, 1, 1, 0),
(@PHANTOM_ASSASSIN, 0, 11686, 1, 1, 0);

-- Throw Glaive: the Returning Glaive buries it. (The removed Fel Commandment's script and proc are deleted.)
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_fel_commandment',
    'spell_titan_rune_throw_glaive');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(90111, 'spell_titan_rune_throw_glaive');
DELETE FROM `spell_proc` WHERE `SpellId` = 90700;

-- The Rune of the Sanctified Paragon: Consecration (every rank) toggles its aura; the aura's tick deals the ground's
-- damage and runs the modifiers.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_consecration',
    'spell_titan_rune_sanctified_paragon');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-26573, 'spell_titan_rune_consecration'),
(90731, 'spell_titan_rune_sanctified_paragon');

-- Its damage, heal and shield carry the Hero's power already (runes.cpp ParagonTick: Consecration's 4% of spell
-- power and attack power): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (90732, 90734, 90737);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(90732, 0, 0, 0, 0, 'Sanctified Paragon - Consecration tick'),
(90734, 0, 0, 0, 0, 'Sanctified Paragon - Merciful Ground'),
(90737, 0, 0, 0, 0, 'Sanctified Paragon - Shelter of the Paragon');

-- The Rune of the Stormbound Conduit: its aura reads Lightning Bolt and Chain Lightning hits; Lightning Shield's
-- script (every rank) keeps the Stormreaver's charges. Its retaliations answer nothing since the rework (Reflux
-- strikes as the charges come).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_stormbound_conduit',
    'spell_titan_rune_lightning_shield', 'spell_titan_rune_lightning_shield_damage');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(90750, 'spell_titan_rune_stormbound_conduit'),
(-324, 'spell_titan_rune_lightning_shield');

-- Its procs: harmful spells that hit (normal, crit or absorbed); the script picks Lightning Bolt and Chain Lightning.
DELETE FROM `spell_proc` WHERE `SpellId` = 90750;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(90750, 0, 0, 0, 0, 0, 65536, 1, 2, 1027, 0, 0, 0, 100, 0, 0);

-- An arc's damage is the script's (a share of what it comes from, power already in it); 90754 retired.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (90751, 90752, 90754);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(90751, 0, 0, 0, 0, 'Stormbound Conduit - Static Ward'),
(90752, 0, 0, 0, 0, 'Stormbound Conduit - secondary arc');

-- The Rune of Echoing Thunder: Thunder Clap (every rank) releases the Thunder and lays its Thunderfield (Revenge's
-- release: spell_titan_rune_extended_hit); the rune's aura hears the Hero's dodges, parries and blocks. Shield Slam
-- is no longer the rune's (spell_titan_rune_shield_slam is gone).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_thunder_clap',
    'spell_titan_rune_shield_slam', 'spell_titan_rune_echoing_thunder');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-6343, 'spell_titan_rune_thunder_clap'),
(90770, 'spell_titan_rune_echoing_thunder');

-- Its procs: melee attacks on the Hero (swings and melee abilities) they dodge, parry or block.
DELETE FROM `spell_proc` WHERE `SpellId` = 90770;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(90770, 0, 0, 0, 0, 0, 40, 7, 0, 8304, 0, 0, 0, 100, 0, 0);

-- The strike's damage is the script's (attack power and the Thunder released, power already in it); the ward's too.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (90774, 90776);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(90774, 0, 0, 0, 0, 'Echoing Thunder - Thunder Strike'),
(90776, 0, 0, 0, 0, 'Echoing Thunder - Thunder Ward');

-- The Rune of the Wellspring: Chain Heal (every rank) on the Wellspring's bearer releases it (Earth Shield's heal
-- script is gone: the rune no longer answers it).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_chain_heal',
    'spell_titan_rune_earth_shield_heal');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-1064, 'spell_titan_rune_chain_heal');

-- The Rune of the Rising Tide (runes.cpp's Rising Tide section): the Tidewell Totem (a Healing Stream Totem, its
-- Hero's, larger, out of reach: it wears its Hero's rank of the stream), its button (94806) and Totemic Recall, which
-- takes it back with its surge. The surge, Breaking Wave and Undertow are the script's amounts.
SET @TIDEWELL := 913870;
DELETE FROM `creature_template` WHERE `entry` = @TIDEWELL;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@TIDEWELL, 0, 0, 0, 0, 0, 'Tidewell Totem', 'Rising Tide', NULL, 0, 1, 80, 0, 35, 0, 1, 1.6, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 11, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    0, '', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @TIDEWELL;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@TIDEWELL, 0, 4587, 1.4, 1, 0);

DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_tidewell_totem',
    'spell_titan_rune_totemic_recall');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94806, 'spell_titan_rune_tidewell_totem'),
(36936, 'spell_titan_rune_totemic_recall');

DELETE FROM `spell_bonus_data` WHERE `entry` IN (94808, 94811, 94812);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94808, 0, 0, 0, 0, 'Rising Tide - Tidal Surge'),
(94811, 0, 0, 0, 0, 'Rising Tide - Breaking Wave'),
(94812, 0, 0, 0, 0, 'Rising Tide - Undertow');

-- The Rune of the Wandering Mist: Soothing Mist's cast and ticks; Enveloping Mist and Vivify woven into the channel.
-- Every rank (negative ids: the Monk's spells have ranks, client-patch/patch_ranks.py; the first rank's alone left the
-- rune doing nothing past level 10).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_soothing_mist_cast',
    'spell_titan_rune_soothing_mist', 'spell_titan_rune_mist_technique');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-90300, 'spell_titan_rune_soothing_mist'),
(-90301, 'spell_titan_rune_mist_technique'),
(-90303, 'spell_titan_rune_mist_technique');

-- Their heals, heals over time and absorbs are the scripts' (shares of healing done, power already in it).
DELETE FROM `spell_bonus_data` WHERE `entry` IN (90792, 90793, 90794, 90811, 90812, 90813, 90814);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(90792, 0, 0, 0, 0, 'Wellspring - extra jump'),
(90793, 0, 0, 0, 0, 'Wellspring - Tidal Shelter'),
(90794, 0, 0, 0, 0, 'Wellspring - Renewing Current'),
(90811, 0, 0, 0, 0, 'Wandering Mist'),
(90812, 0, 0, 0, 0, 'Wandering Mist - lesser Enveloping Mist'),
(90813, 0, 0, 0, 0, 'Wandering Mist - Lingering Mist'),
(90814, 0, 0, 0, 0, 'Wandering Mist - Jade Shelter');

-- The Rune of the Crane's Teachings (94750 on; runes.cpp's Crane's Teachings section). Tiger Palm, Blackout Kick,
-- Rising Sun Kick and Spinning Crane Kick already have the extended hit; it also takes Thunder Focus Tea (its lesson),
-- Revival (every rank: Echo of Revival) and Essence Font's bolts (Font Gust).
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_extended_hit' AND `spell_id` IN (90308, -90307,
    90305);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(90308, 'spell_titan_rune_extended_hit'),
(-90307, 'spell_titan_rune_extended_hit'),
(90305, 'spell_titan_rune_extended_hit');

-- Its kicks, heals and shield are the script's amounts (power already in them).
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94767, 94768, 94770, 94771, 94772);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94767, 0, 0, 0, 0, 'Crane''s Teachings - Teaching Kick'),
(94768, 0, 0, 0, 0, 'Crane''s Teachings - Gust of Mist'),
(94770, 0, 0, 0, 0, 'Crane''s Teachings - Rising Mist'),
(94771, 0, 0, 0, 0, 'Crane''s Teachings - Palm of the Crane'),
(94772, 0, 0, 0, 0, 'Crane''s Teachings - Sheltering Gust');

-- The runes after them. (The removed Threefold Grave's Icy Touch, Plague Strike and Blood Strike scripts are
-- deleted.)
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_requiem', 'spell_titan_rune_scar_strike',
    'spell_titan_rune_grave_strike',
    'spell_titan_rune_wake_cut', 'spell_titan_rune_unbroken_onslaught', 'spell_titan_rune_dawn_vow',
    'spell_titan_rune_judgement', 'spell_titan_rune_dawn_echo', 'spell_titan_rune_mind_flay',
    'spell_titan_rune_mind_blast', 'spell_titan_rune_shattered_sun');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
-- Unbroken Onslaught (retired): its aura read every other melee ability (Mortal Strike and Bloodthirst cut its wake:
-- the Crimson Tempo's now, below).
(90860, 'spell_titan_rune_unbroken_onslaught'),
-- The Dawnbound Crusader: Crusader Strike's, Holy Shock's and (Judgment's Echo) the Judgements' echoes; Dawn
-- Vow's script does nothing (the first draft's action, unlearned).
(90891, 'spell_titan_rune_dawn_vow'),
(20271, 'spell_titan_rune_judgement'),
(53407, 'spell_titan_rune_judgement'),
(53408, 'spell_titan_rune_judgement'),
(35395, 'spell_titan_rune_dawn_echo'),
(-25912, 'spell_titan_rune_dawn_echo'),
(-25914, 'spell_titan_rune_dawn_echo'),
-- The Hollow Congregation: Mind Flay raises the acolytes, Mind Blast leads their Sermon (every rank).
(-15407, 'spell_titan_rune_mind_flay'),
(-8092, 'spell_titan_rune_mind_blast'),
-- The Shattered Sun: the hits that Sear at Dawn and call Moonfrost at Dusk (Fireball, Fire Blast, Frostbolt, Ice
-- Lance, Frostfire Bolt), every rank; the sun's turning reads every Fire or Frost cast (its PlayerScript).
(-133, 'spell_titan_rune_shattered_sun'),
(-2136, 'spell_titan_rune_shattered_sun'),
(-116, 'spell_titan_rune_shattered_sun'),
(-30455, 'spell_titan_rune_shattered_sun'),
(-44614, 'spell_titan_rune_shattered_sun');

-- Unbroken Onslaught's procs: melee abilities that hit (normal, crit or absorbed); the script picks the ones that
-- reopen the wake.
DELETE FROM `spell_proc` WHERE `SpellId` = 90860;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(90860, 0, 0, 0, 0, 0, 16, 1, 2, 1027, 0, 0, 0, 100, 0, 0);

-- Their damage, heals and absorbs are the scripts' (shares of the Hero's own hits and power, already in them).
DELETE FROM `spell_bonus_data` WHERE `entry` IN (90838, 90840, 90841, 90842, 90843, 90844, 90861, 90862, 90864, 90865,
    90894, 90895, 90900, 90922, 90923, 90924, 90925, 90926, 90953, 90955);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(90861, 0, 0, 0, 0, 'Unbroken Onslaught - Weapon Wake'),
(90862, 0, 0, 0, 0, 'Unbroken Onslaught - Bloodletting'),
(90864, 0, 0, 0, 0, 'Unbroken Onslaught - Aftershock'),
(90865, 0, 0, 0, 0, 'Unbroken Onslaught - Second Wind'),
(90894, 0, 0, 0, 0, 'Dawnbound Crusader - Dawn Echo heal'),
(90900, 0, 0, 0, 0, 'Dawnbound Crusader - Radiant Ward'),
(90895, 0, 0, 0, 0, 'Dawnbound Crusader - Dawn Echo damage'),
(90923, 0, 0, 0, 0, 'Hollow Congregation - Acolyte Bolt'),
(90924, 0, 0, 0, 0, 'Hollow Congregation - Sermon'),
(90925, 0, 0, 0, 0, 'Hollow Congregation - Last Rites'),
(90926, 0, 0, 0, 0, 'Hollow Congregation - Martyrdom'),
(90953, 0, 0, 0, 0, 'Shattered Sun - Shatter'),
(90955, 0, 0, 0, 0, 'Shattered Sun - Sear');

-- The runes' damage over time (Bloodletting, Hollow Flay, ...): periodic dummies whose ticks the script deals as their
-- own damage spells (90833-90834, ...), the amount kept by the script. Every one this file binds is cleared here,
-- before the blocks below bind them again (they relied on it); the other files' (titan_veilblade.sql,
-- titan_runes_batch2_79_81.sql) are left alone: cleared by this file and not re-run, theirs dealt nothing.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_dot' AND `spell_id` IN (
    90862, 90983, 91133, 91224, 91302, 91325, 91384, 91405, 91421, 91423, 91444, 91465, 91470, 91635, 91735, 91739,
    91911, 93218, 93318, 93349, 93351, 93468, 93619, 93650, 93680, 93709, 93741, 93799, 93858, 93919, 94050, 94079,
    94108, 94138, 94169, 94232, 94260, 94291, 94322, 94349, 94474, 94503, 94675, 94927, 95461, 95586, 96200);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(90862, 'spell_titan_rune_dot'),
(90983, 'spell_titan_rune_dot'),
(91133, 'spell_titan_rune_dot');

DELETE FROM `spell_bonus_data` WHERE `entry` IN (90832, 90833, 90834, 90984, 91134);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(90833, 0, 0, 0, 0, 'Unbroken Onslaught - Bloodletting tick'),
(90834, 0, 0, 0, 0, 'Hollow Congregation - Hollow Flay tick'),
(90984, 0, 0, 0, 0, 'Spectral Blade - Open Wound tick'),
(91134, 0, 0, 0, 0, 'Wild Hunt - Ghostfang tick');

-- The Spectral Blade: Eviscerate calls the phantom; Sinister Strike, Backstab and Hemorrhage spend Marked for Murder
-- (every rank). The Wild Hunt: Kill Command and Bestial Wrath unleash Spectral Beasts (910123, the Hero's pet's look).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_eviscerate',
    'spell_titan_rune_marked_strike', 'spell_titan_rune_kill_command', 'spell_titan_rune_bestial_wrath');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-2098, 'spell_titan_rune_eviscerate'),
(34026, 'spell_titan_rune_kill_command'),
(19574, 'spell_titan_rune_bestial_wrath');

-- Their strikes are shares of the Hero's (or their pet's) own hits: no bonuses of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (90981, 91132, 91136);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(90981, 0, 0, 0, 0, 'Spectral Blade - Phantom Strike'),
(91132, 0, 0, 0, 0, 'Wild Hunt - Spectral Bite'),
(91136, 0, 0, 0, 0, 'Wild Hunt - Final Pounce');

-- Five more (their own dossiers): Arcane Mind, the Splintered Crown, Phoenix Wake, Astral Horizon, Guiding Light.
-- Phoenix Wake's phoenix and Astral Horizon's Stars: invisible creatures wearing retail's Phoenix Flames bird and
-- Arcane Orb (their auras' looks, client-patch/patch_runes.py); they fly where the rune sends them, out of reach.
SET @RUNE_PHOENIX := 910125;
SET @RUNE_ARCANE_ORB := 910126;
SET @RUNE_BALL_LIGHTNING := 910128;     -- the Stormbound Conduit's: wearing the Spark of Ionar's crackle (52667)
SET @RUNE_TEMPORAL_ANOMALY := 910157;   -- Scarlet Benediction's bubble: wearing its look (93420)
DELETE FROM `creature_template` WHERE `entry` IN (@RUNE_PHOENIX, @RUNE_ARCANE_ORB, @RUNE_BALL_LIGHTNING,
    @RUNE_TEMPORAL_ANOMALY);
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@RUNE_PHOENIX, 0, 0, 0, 0, 0, 'Phoenix', 'Phoenix Wake', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 3, 20, 0, 2, 1,
    2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0),
(@RUNE_ARCANE_ORB, 0, 0, 0, 0, 0, 'Star', 'Astral Horizon', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 6, 1, 2000, 2000, 1, 1, 8, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    0, 'npc_titan_rune_flier', 0),
(@RUNE_BALL_LIGHTNING, 0, 0, 0, 0, 0, 'Ball Lightning', 'Stormbound Conduit', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286,
    1, 1, 20, 0, 3, 1, 2000, 2000, 1, 1, 8, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0,
    0, 1, 0, 0, 'npc_titan_rune_flier', 0),
(@RUNE_TEMPORAL_ANOMALY, 0, 0, 0, 0, 0, 'Temporal Anomaly', 'Scarlet Benediction', NULL, 0, 1, 80, 0, 35, 0, 1,
    1.14286, 1, 1, 20, 0, 1, 1, 2000, 2000, 1, 1, 8, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1,
    1, 0, 0, 0, 1, 0, 0, 'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (@RUNE_PHOENIX, @RUNE_ARCANE_ORB, @RUNE_BALL_LIGHTNING,
    @RUNE_TEMPORAL_ANOMALY);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@RUNE_PHOENIX, 0, 11686, 1, 1, 0),
(@RUNE_ARCANE_ORB, 0, 11686, 1, 1, 0),
(@RUNE_BALL_LIGHTNING, 0, 11686, 1, 1, 0),
(@RUNE_TEMPORAL_ANOMALY, 0, 11686, 1, 1, 0);

-- Arcane Mind hears Arcane Blast, Arcane Explosion, Arcane Missiles' own missile, Arcane Barrage and Mind Unbound
-- (Astral Horizon too: Arcane Blast's and a finished Arcane Missiles channel's charges, Arcane Barrage spending
-- them; Place Star retired); Frostbolt forms
-- the Icicles; Phoenix Wake hears Pyroblast, Fireball, Fire Blast and Rise of the Phoenix (v4; Phoenix Strike,
-- Phoenix Flight and Flamestrike's Phoenix Nest retired);
-- Prayer of Mending places the Guiding Star, Flash Heal and Greater Heal move it (every rank).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_arcane_blast',
    'spell_titan_rune_arcane_explosion', 'spell_titan_rune_arcane_missiles', 'spell_titan_rune_arcane_missiles_channel',
    'spell_titan_rune_arcane_missile', 'spell_titan_rune_frostbolt_icicle', 'spell_titan_rune_pyroblast_ember',
    'spell_titan_rune_fire_blast_phoenix', 'spell_titan_rune_flamestrike_nest', 'spell_titan_rune_fireball_phoenix',
    'spell_titan_rune_phoenix_strike', 'spell_titan_rune_phoenix_flight', 'spell_titan_rune_arcane_barrage',
    'spell_titan_rune_prayer_of_mending', 'spell_titan_rune_guiding_heal', 'spell_titan_rune_mind_unbound',
    'spell_titan_rune_place_star', 'spell_titan_rune_rise_of_the_phoenix');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-30451, 'spell_titan_rune_arcane_blast'),
(-7268, 'spell_titan_rune_arcane_missile'),
(-5143, 'spell_titan_rune_arcane_missiles_channel'),
(-116, 'spell_titan_rune_frostbolt_icicle'),
(-11366, 'spell_titan_rune_pyroblast_ember'),
(-133, 'spell_titan_rune_fireball_phoenix'),
(-2136, 'spell_titan_rune_fire_blast_phoenix'),
(91255, 'spell_titan_rune_rise_of_the_phoenix'),
(-44425, 'spell_titan_rune_arcane_barrage'),
(91207, 'spell_titan_rune_mind_unbound'),
(-33076, 'spell_titan_rune_prayer_of_mending'),
(-2061, 'spell_titan_rune_guiding_heal'),
(-2060, 'spell_titan_rune_guiding_heal');

-- Their damage over time: Frost Wound.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (91203, 91224, 91246) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(91224, 'spell_titan_rune_dot');

-- Their strikes, heals and absorbs are shares of the Hero's own hits and heals: no bonuses of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (91202, 91204, 91207, 91208, 91209, 91221, 91225, 91228, 91242, 91245, 91247,
    91248, 91257, 91258, 91262, 91263, 91264, 91265, 91267, 91282, 91283, 91285, 91286, 91287, 91288);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(91202, 0, 0, 0, 0, 'Arcane Mind - Mind Echo'),
(91204, 0, 0, 0, 0, 'Arcane Mind - Collapse'),
(91208, 0, 0, 0, 0, 'Arcane Mind - Splitting Missiles'),
(91209, 0, 0, 0, 0, 'Arcane Mind - Echoing Barrage'),
(91221, 0, 0, 0, 0, 'Splintered Crown - Icicle'),
(91225, 0, 0, 0, 0, 'Splintered Crown - Frost Wound tick'),
(91228, 0, 0, 0, 0, 'Splintered Crown - Ice Splinter'),
(91242, 0, 0, 0, 0, 'Phoenix Wake - the Phoenix'),
(91245, 0, 0, 0, 0, 'Phoenix Wake - Scorched Earth tick'),
(91247, 0, 0, 0, 0, 'Phoenix Wake - Clinging Embers tick'),
(91248, 0, 0, 0, 0, 'Phoenix Wake - Phoenix Wake'),
(91257, 0, 0, 0, 0, 'Phoenix Wake - Nest Call'),
(91258, 0, 0, 0, 0, 'Phoenix Wake - Cinder Storm'),
(91262, 0, 0, 0, 0, 'Astral Horizon - Star Bolt'),
(91263, 0, 0, 0, 0, 'Astral Horizon - Starlight Beam'),
(91264, 0, 0, 0, 0, 'Astral Horizon - Astral Field'),
(91265, 0, 0, 0, 0, 'Astral Horizon - Collapse'),
(91267, 0, 0, 0, 0, 'Astral Horizon - Lingering Collapse tick'),
(91282, 0, 0, 0, 0, 'Guiding Light - Guiding Star'),
(91283, 0, 0, 0, 0, 'Guiding Light - arrival'),
(91285, 0, 0, 0, 0, 'Guiding Light - Sheltering Light'),
(91286, 0, 0, 0, 0, 'Guiding Light - Gentle Passage'),
(91287, 0, 0, 0, 0, 'Guiding Light - Afterglow'),
(91288, 0, 0, 0, 0, 'Guiding Light - Parting Grace');

-- Three druid runes (their own dossiers): Elune's Guardian (Starfire calls the owls), Astral Convergence (Wrath and
-- Starfire in turn; Wrath also spends Twilight Hunt's mark), Ursoc's Champion (Barkskin raises the guard, Maul
-- releases it; the rune's aura hears every swing), every rank.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_starfire', 'spell_titan_rune_wrath',
    'spell_titan_rune_barkskin', 'spell_titan_rune_maul', 'spell_titan_rune_ursocs_champion');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-2912, 'spell_titan_rune_starfire'),
(-5176, 'spell_titan_rune_wrath'),
(22812, 'spell_titan_rune_barkskin'),
(-6807, 'spell_titan_rune_maul'),
(91340, 'spell_titan_rune_ursocs_champion');

-- Ursoc's Champion's procs: the Hero's own auto attacks, landed or not (each main-hand swing brings Barkskin
-- back sooner in Bear Form).
DELETE FROM `spell_proc` WHERE `SpellId` = 91340;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(91340, 0, 0, 0, 0, 0, 4, 0, 0, 12287, 0, 0, 0, 100, 0, 0);

-- The Extended Options' other abilities, every rank: Lightning Bolt, Frostbolt, Lava Burst, Scorch, Arcane Shot,
-- Chain Heal and Holy Shock (their hits and heals, to the runes that answer them). Evocation's (Arcane Mind's
-- and Astral Horizon's options, retired) is gone. The first, Astral Convergence's, was
-- spell_titan_rune_convergence_hit.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_convergence_hit',
    'spell_titan_rune_extended_hit', 'spell_titan_rune_evocation');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-403, 'spell_titan_rune_extended_hit'),
(-116, 'spell_titan_rune_extended_hit'),
(-51505, 'spell_titan_rune_extended_hit'),
(-2948, 'spell_titan_rune_extended_hit'),
(-3044, 'spell_titan_rune_extended_hit'),
(-1064, 'spell_titan_rune_extended_hit'),
(-20473, 'spell_titan_rune_extended_hit'),
(-686, 'spell_titan_rune_extended_hit'),
(-19434, 'spell_titan_rune_extended_hit'),
(-56641, 'spell_titan_rune_extended_hit'),
(-30455, 'spell_titan_rune_extended_hit'),
(-120, 'spell_titan_rune_extended_hit'),
(-45477, 'spell_titan_rune_extended_hit'),
(-2136, 'spell_titan_rune_extended_hit'),
(-33878, 'spell_titan_rune_extended_hit'),
(-779, 'spell_titan_rune_extended_hit'),
(-8042, 'spell_titan_rune_extended_hit'),
(-6343, 'spell_titan_rune_extended_hit'),
(379, 'spell_titan_rune_extended_hit'),
(-100, 'spell_titan_rune_extended_hit'),
(642, 'spell_titan_rune_extended_hit'),
(-2061, 'spell_titan_rune_extended_hit'),
(-25914, 'spell_titan_rune_extended_hit'),
(20271, 'spell_titan_rune_extended_hit'),
(53408, 'spell_titan_rune_extended_hit'),
(53407, 'spell_titan_rune_extended_hit'),
(-53600, 'spell_titan_rune_extended_hit'),
(-8056, 'spell_titan_rune_extended_hit'),
(-23922, 'spell_titan_rune_extended_hit'),
(-61295, 'spell_titan_rune_extended_hit'),
(-139, 'spell_titan_rune_extended_hit'),
(-6572, 'spell_titan_rune_extended_hit'),
(-6789, 'spell_titan_rune_extended_hit'),
(-47541, 'spell_titan_rune_extended_hit'),
(-49184, 'spell_titan_rune_extended_hit'),
(-49020, 'spell_titan_rune_extended_hit'),
(-49143, 'spell_titan_rune_extended_hit'),
(-2643, 'spell_titan_rune_extended_hit'),
(-53209, 'spell_titan_rune_extended_hit'),
(-57330, 'spell_titan_rune_extended_hit'),
(45524, 'spell_titan_rune_extended_hit'),
(45470, 'spell_titan_rune_extended_hit'),
(34490, 'spell_titan_rune_extended_hit'),
(-421, 'spell_titan_rune_extended_hit'),
(-60103, 'spell_titan_rune_extended_hit'),
(-2912, 'spell_titan_rune_extended_hit'),
(-2060, 'spell_titan_rune_extended_hit'),
(-596, 'spell_titan_rune_extended_hit'),
(-32546, 'spell_titan_rune_extended_hit'),
(-34861, 'spell_titan_rune_extended_hit'),
(-17, 'spell_titan_rune_extended_hit'),
(-774, 'spell_titan_rune_extended_hit'),
(-8936, 'spell_titan_rune_extended_hit'),
(18562, 'spell_titan_rune_extended_hit'),
(-48438, 'spell_titan_rune_extended_hit'),
(50464, 'spell_titan_rune_extended_hit'),
(-5185, 'spell_titan_rune_extended_hit'),
(-44203, 'spell_titan_rune_extended_hit'),
(29166, 'spell_titan_rune_extended_hit'),
(2565, 'spell_titan_rune_extended_hit'),
(-20243, 'spell_titan_rune_extended_hit'),
(46968, 'spell_titan_rune_extended_hit'),
(12809, 'spell_titan_rune_extended_hit'),
(-331, 'spell_titan_rune_extended_hit');

-- Blizzard's damage (every rank's): once the Splintered Crown's Hailstorm, now no rune's (its own-kit rework).
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_blizzard_hit';

-- The Extended Options' damage over time: Phoenix Burn, Phantom Wound, Corrupted Blade.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (91635, 91735, 91739, 91911)
    AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(91635, 'spell_titan_rune_dot'),
(91911, 'spell_titan_rune_dot'),
(91735, 'spell_titan_rune_dot'),
(91739, 'spell_titan_rune_dot'),
(93218, 'spell_titan_rune_dot'),
(93318, 'spell_titan_rune_dot'),
(93349, 'spell_titan_rune_dot'),
(93351, 'spell_titan_rune_dot'),
(93468, 'spell_titan_rune_dot');

-- Trueshot (v2, in Rapid Fire's place): the volley of loaded arrows. v1's windups (93376, 93377) and its shot's
-- landing script are retired.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_trueshot', 'spell_titan_rune_trueshot_shot');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(95463, 'spell_titan_rune_trueshot');

-- The Evergrove's Lifebound (Lifebloom's bloom, its druid the original caster); Iron Reckoning's bulwark, and its
-- aura hearing the Hero's blocks.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_lifebloom_bloom',
    'spell_titan_rune_iron_bulwark', 'spell_titan_rune_iron_reckoning');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(33778, 'spell_titan_rune_lifebloom_bloom'),
(93466, 'spell_titan_rune_iron_bulwark'),
(93450, 'spell_titan_rune_iron_reckoning');

-- Iron Reckoning's procs: melee attacks on the Hero (swings and melee abilities) they block, in part or in full.
DELETE FROM `spell_proc` WHERE `SpellId` = 93450;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(93450, 0, 0, 0, 0, 0, 40, 7, 0, 8256, 0, 0, 0, 100, 0, 0);

-- The Extended Options' strikes, heals and shields: shares of the Hero's power and hits, no bonuses of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (91636, 91637, 91638, 91639, 91641, 91660, 91661, 91662, 91663, 91688,
    91689, 91710, 91711, 91736, 91737, 91738, 91740, 91741, 91761, 91762, 91786, 91787, 91788, 91837, 91838, 91840,
    91842, 91860, 91861, 91862, 91863, 91864, 91885, 91886, 91889, 91912, 91914, 91916, 91917, 91919, 93015, 93016,
    93017, 93040, 93041, 93042, 93065, 93066, 93067, 93068, 93092, 93093, 93094, 93115, 93116, 93117, 93118, 93140,
    93141, 93142, 93143, 93165, 93166, 93167, 93191, 93192, 93193, 93194, 93195, 93216, 93217, 93219, 93220, 93222,
    93241, 93242, 93266, 93267, 93268, 93270, 93291, 93292, 93317, 93319, 93320, 93321, 93322, 93323, 93324, 93342,
    93343, 93345, 93347, 93348, 93350, 93352, 93354, 93379, 93380, 93381, 93382, 93388, 93390, 93392, 93394, 93395,
    93397, 93399, 93417, 93418, 93419, 93422, 93423, 93441, 93442, 93443, 93444, 93445, 93466, 93467, 93469, 93471,
    93472, 93272);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(91636, 0, 0, 0, 0, 'Phoenix Wake - Phoenix Burn tick'),
(91637, 0, 0, 0, 0, 'Phoenix Wake - Phoenix Eruption'),
(91638, 0, 0, 0, 0, 'Phoenix Wake - Flamekeeper'),
(91639, 0, 0, 0, 0, 'Phoenix Wake - Blazing Path'),
(91641, 0, 0, 0, 0, 'Phoenix Wake - Emberguard'),
(91660, 0, 0, 0, 0, 'Astral Horizon - Place Star'),
(91688, 0, 0, 0, 0, 'Arcane Mind - Arcane Charge'),
(91689, 0, 0, 0, 0, 'Arcane Mind - Shocking Clarity'),
(91710, 0, 0, 0, 0, 'Guiding Light - Guiding Trail'),
(91711, 0, 0, 0, 0, 'Guiding Light - Guiding Ward'),
(91736, 0, 0, 0, 0, 'Spectral Blade - Phantom Wound tick'),
(91737, 0, 0, 0, 0, 'Spectral Blade - Frost Phantom'),
(91738, 0, 0, 0, 0, 'Spectral Blade - Flame Phantom'),
(91740, 0, 0, 0, 0, 'Spectral Blade - Corrupted Blade tick'),
(91741, 0, 0, 0, 0, 'Spectral Blade - Restoring Phantom'),
(91761, 0, 0, 0, 0, 'Elune''s Guardian - Owl''s Return'),
(91762, 0, 0, 0, 0, 'Elune''s Guardian - Frostfeather'),
(91786, 0, 0, 0, 0, 'Hollow Congregation - Hollow Patch tick'),
(91787, 0, 0, 0, 0, 'Hollow Congregation - Moonlit Congregation'),
(91788, 0, 0, 0, 0, 'Hollow Congregation - Devouring Command'),
(91837, 0, 0, 0, 0, 'Duelist - Powder Blast'),
(91838, 0, 0, 0, 0, 'Duelist - Storm Pistol'),
(91840, 0, 0, 0, 0, 'Duelist - Frozen Powder'),
(91842, 0, 0, 0, 0, 'Duelist - Healing Powder'),
(91860, 0, 0, 0, 0, 'Ember''s Wrath - Searing Shred'),
(91861, 0, 0, 0, 0, 'Ember''s Wrath - Frozen Embers'),
(91862, 0, 0, 0, 0, 'Ember''s Wrath - Phoenix Claws'),
(91863, 0, 0, 0, 0, 'Ember''s Wrath - Phoenix Scar'),
(91864, 0, 0, 0, 0, 'Ember''s Wrath - Healing Flame'),
(91885, 0, 0, 0, 0, 'Whitefang - Stormfang'),
(91886, 0, 0, 0, 0, 'Whitefang - Flamefang'),
(91889, 0, 0, 0, 0, 'Whitefang - Mending Fang'),
(91912, 0, 0, 0, 0, 'Ursoc''s Champion - Rending Maul tick'),
(91914, 0, 0, 0, 0, 'Ursoc''s Champion - Thunderbear'),
(91916, 0, 0, 0, 0, 'Ursoc''s Champion - Ursoc''s Mend'),
(91917, 0, 0, 0, 0, 'Ursoc''s Champion - Shielding Roots'),
(91919, 0, 0, 0, 0, 'Ursoc''s Champion - Ursoc''s Impact (Nature)'),
(93015, 0, 0, 0, 0, 'Red Communion - Rending Communion'),
(93016, 0, 0, 0, 0, 'Red Communion - Earthbound Blood'),
(93017, 0, 0, 0, 0, 'Red Communion - Holy Communion'),
(93040, 0, 0, 0, 0, 'Primal Worldwarden - Bloodstone Command'),
(93041, 0, 0, 0, 0, 'Primal Worldwarden - Consecrated Heart'),
(93042, 0, 0, 0, 0, 'Primal Worldwarden - Runic Renewal'),
(93065, 0, 0, 0, 0, 'Sanctified Paragon - Judgment in the aura'),
(93066, 0, 0, 0, 0, 'Sanctified Paragon - Paragon''s Mend'),
(93067, 0, 0, 0, 0, 'Sanctified Paragon - Dawnward'),
(93068, 0, 0, 0, 0, 'Sanctified Paragon - Righteous Ward'),
(93092, 0, 0, 0, 0, 'Stormreaver - Frozen Front tick'),
(93093, 0, 0, 0, 0, 'Stormreaver - Stormhammer'),
(93094, 0, 0, 0, 0, 'Stormreaver - Warstorm'),
(93115, 0, 0, 0, 0, 'Black Covenant - Blood Pact'),
(93116, 0, 0, 0, 0, 'Black Covenant - Earthen Pact'),
(93117, 0, 0, 0, 0, 'Black Covenant - Frostbound Siphon'),
(93118, 0, 0, 0, 0, 'Black Covenant - Blood Intercession'),
(93140, 0, 0, 0, 0, 'Wandering Mist - Tidal Mist'),
(93141, 0, 0, 0, 0, 'Wandering Mist - Holy Thread'),
(93142, 0, 0, 0, 0, 'Wandering Mist - Earthen Cocoon'),
(93143, 0, 0, 0, 0, 'Wandering Mist - Lingering Mist'),
(93165, 0, 0, 0, 0, 'Wild Hunt - Frostfang'),
(93166, 0, 0, 0, 0, 'Wild Hunt - Storm Hunt'),
(93167, 0, 0, 0, 0, 'Wild Hunt - Healing Companion'),
(93191, 0, 0, 0, 0, 'Wellspring - Flowing Waters'),
(93192, 0, 0, 0, 0, 'Wellspring - Widening Waters'),
(93193, 0, 0, 0, 0, 'Wellspring - Riptide Spring'),
(93194, 0, 0, 0, 0, 'Wellspring - Jade Current'),
(93195, 0, 0, 0, 0, 'Wellspring - Shielded Spring'),
(93219, 0, 0, 0, 0, 'Echoing Thunder - Flame Echo tick'),
(93220, 0, 0, 0, 0, 'Echoing Thunder - Frost Echo'),
(93241, 0, 0, 0, 0, 'Stormbound Conduit - Starbound Circuit'),
(93242, 0, 0, 0, 0, 'Stormbound Conduit - Shocking Surge'),
(93266, 0, 0, 0, 0, 'Shattered Sun - Moonfrost'),
(93267, 0, 0, 0, 0, 'Shattered Sun - Burning Ice'),
(93268, 0, 0, 0, 0, 'Shattered Sun - Orbiting Shard'),
(93270, 0, 0, 0, 0, 'Shattered Sun - Twilight Ward'),
(93272, 0, 0, 0, 0, 'Shattered Sun - Warm Dawn'),
(93291, 0, 0, 0, 0, 'Dawnbound Crusader - Crusader''s Flame'),
(93292, 0, 0, 0, 0, 'Dawnbound Crusader - Frostfire Dawn'),
(93317, 0, 0, 0, 0, 'Hungering Rift - Rift Lash'),
(93319, 0, 0, 0, 0, 'Hungering Rift - Lingering Torment tick'),
(93320, 0, 0, 0, 0, 'Hungering Rift - Last Gasp'),
(93321, 0, 0, 0, 0, 'Hungering Rift - Plague Maw'),
(93322, 0, 0, 0, 0, 'Hungering Rift - Doom Echo'),
(93324, 0, 0, 0, 0, 'Hungering Rift - Collapsing Rift'),
(93342, 0, 0, 0, 0, 'Howling North - Frost Blade'),
(93343, 0, 0, 0, 0, 'Howling North - Frost Strike follow-up'),
(93345, 0, 0, 0, 0, 'Howling North - the field'),
(93347, 0, 0, 0, 0, 'Howling North - Flame of Winter'),
(93348, 0, 0, 0, 0, 'Howling North - Stormblade'),
(93350, 0, 0, 0, 0, 'Howling North - Rending Ice tick'),
(93352, 0, 0, 0, 0, 'Howling North - Icy Wound tick'),
(93354, 0, 0, 0, 0, 'Howling North - Winter''s Renewal'),
(93379, 0, 0, 0, 0, 'Trueshot - pierce'),
(93380, 0, 0, 0, 0, 'Trueshot - Arcane payload'),
(93381, 0, 0, 0, 0, 'Trueshot - Venom Arrow'),
(93382, 0, 0, 0, 0, 'Trueshot - an arrow'),
(93388, 0, 0, 0, 0, 'Scarlet Benediction - Crimson Burst'),
(93390, 0, 0, 0, 0, 'Scarlet Benediction - Verdant Embrace'),
(93392, 0, 0, 0, 0, 'Scarlet Benediction - Reversion'),
(93394, 0, 0, 0, 0, 'Scarlet Benediction - Dream Breath'),
(93395, 0, 0, 0, 0, 'Scarlet Benediction - Dream Breath over time'),
(93397, 0, 0, 0, 0, 'Scarlet Benediction - Spiritbloom (as Greater Heal)'),
(93399, 0, 0, 0, 0, 'Scarlet Benediction - Scarlet Bloom'),
(93417, 0, 0, 0, 0, 'Scarlet Benediction - Echo'),
(93418, 0, 0, 0, 0, 'Scarlet Benediction - Temporal Anomaly'),
(93419, 0, 0, 0, 0, 'Scarlet Benediction - Lingering Light'),
(93422, 0, 0, 0, 0, 'Scarlet Benediction - Spiritbloom (as Holy Light)'),
(93423, 0, 0, 0, 0, 'Scarlet Benediction - Reversion surge'),
(93441, 0, 0, 0, 0, 'Evergrove - Second Rejuvenation'),
(93442, 0, 0, 0, 0, 'Evergrove - Third Rejuvenation'),
(93443, 0, 0, 0, 0, 'Evergrove - Fourth Rejuvenation'),
(93444, 0, 0, 0, 0, 'Evergrove - Grove Shelter'),
(93445, 0, 0, 0, 0, 'Evergrove - Overgrowth'),
(93466, 0, 0, 0, 0, 'Iron Reckoning - Iron Bulwark'),
(93467, 0, 0, 0, 0, 'Iron Reckoning - impact'),
(93469, 0, 0, 0, 0, 'Iron Reckoning - Rending Impact tick'),
(93471, 0, 0, 0, 0, 'Iron Reckoning - Shielded Advance'),
(93472, 0, 0, 0, 0, 'Iron Reckoning - Wall of Iron');

-- Their damage over time: Lunar Wound, Astral Rupture.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (91302, 91325) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(91302, 'spell_titan_rune_dot'),
(91325, 'spell_titan_rune_dot');

-- Their strikes and shields are shares of the Hero's own hits, health, attack and spell power: no bonuses of their
-- own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (91301, 91303, 91323, 91324, 91326, 91339, 91341, 91342, 91346, 91615,
    91618, 91619);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(91301, 0, 0, 0, 0, 'Elune''s Guardian - Lunar Owl'),
(91303, 0, 0, 0, 0, 'Elune''s Guardian - Lunar Wound tick'),
(91323, 0, 0, 0, 0, 'Astral Convergence - Lunar Collision'),
(91324, 0, 0, 0, 0, 'Astral Convergence - Solar Flare'),
(91326, 0, 0, 0, 0, 'Astral Convergence - Astral Rupture tick'),
(91339, 0, 0, 0, 0, 'Astral Convergence - Eventide'),
(91615, 0, 0, 0, 0, 'Astral Convergence - Flame Eclipse'),
(91619, 0, 0, 0, 0, 'Astral Convergence - Lunar Aftershock'),
(91341, 0, 0, 0, 0, 'Ursoc''s Champion - Ursoc''s Guard'),
(91342, 0, 0, 0, 0, 'Ursoc''s Champion - Ursoc''s Blow'),
(91346, 0, 0, 0, 0, 'Ursoc''s Champion - Enduring Champion');

-- The Duelist (the rune teaches Pistol Shot; Sinister Strike's script went with its rework) and the Stormreaver
-- (Stormstrike Stormstrikes its target, its hits counted; Lava Lash erupts; its aura's procs discharge Lightning
-- Shield; Thunderbomb and Magma Breaker, the abilities it teaches). The Stormbound Conduit's: Ball Lightning and
-- Storm Lance.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_sinister_strike',
    'spell_titan_rune_flintlock_shot', 'spell_titan_rune_pistol_shot', 'spell_titan_rune_stormstrike',
    'spell_titan_rune_lava_lash', 'spell_titan_rune_stormreaver', 'spell_titan_rune_stormstrike_hit',
    'spell_titan_rune_thunderbomb', 'spell_titan_rune_magma_breaker', 'spell_titan_rune_ball_lightning',
    'spell_titan_rune_storm_lance');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(91382, 'spell_titan_rune_pistol_shot'),
(17364, 'spell_titan_rune_stormstrike'),
(32175, 'spell_titan_rune_stormstrike_hit'),
(32176, 'spell_titan_rune_stormstrike_hit'),
(60103, 'spell_titan_rune_lava_lash'),
(91400, 'spell_titan_rune_stormreaver'),
(93091, 'spell_titan_rune_thunderbomb'),
(93093, 'spell_titan_rune_magma_breaker'),
(93241, 'spell_titan_rune_ball_lightning'),
(93244, 'spell_titan_rune_storm_lance');

-- Their damage over time: Serrated Edge, White-Hot Conductor.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (91384, 91405) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(91384, 'spell_titan_rune_dot'),
(91405, 'spell_titan_rune_dot');

-- The Stormreaver's procs: every melee ability that hits.
DELETE FROM `spell_proc` WHERE `SpellId` = 91400;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(91400, 0, 0, 0, 0, 0, 16, 1, 2, 1027, 0, 0, 0, 100, 0, 0);

-- Their strikes are shares of the Hero's attack power and hits: no bonuses of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (91383, 91385, 91399, 91402, 91403, 91404, 91406, 91407);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(91383, 0, 0, 0, 0, 'Duelist - Pistol Shot'),
(91385, 0, 0, 0, 0, 'Duelist - Serrated Edge tick'),
(91402, 0, 0, 0, 0, 'Stormreaver - Stormfront pulse'),
(91403, 0, 0, 0, 0, 'Stormreaver - Thunderlash'),
(91404, 0, 0, 0, 0, 'Stormreaver - Thunderlash arc'),
(91406, 0, 0, 0, 0, 'Stormreaver - White-Hot Conductor tick'),
(91407, 0, 0, 0, 0, 'Stormreaver - Lightning Shield discharge');

-- The Duelist's Broadside (its Rounds fired; Sabre Slash's script, 91370, went with the rework) and its
-- cannonballs, Grapeshot's hits and Powder Keg's burst: shares of the Hero's attack power, no bonuses of their own.
DELETE FROM `spell_script_names` WHERE `spell_id` = 91370 AND `ScriptName` = 'spell_titan_rune_sinister_strike';
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_broadside';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(91371, 'spell_titan_rune_broadside');
DELETE FROM `spell_bonus_data` WHERE `entry` IN (91372, 91837, 91838);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(91372, 0, 0, 0, 0, 'Duelist - Broadside cannonball'),
(91837, 0, 0, 0, 0, 'Duelist - Powder Keg'),
(91838, 0, 0, 0, 0, 'Duelist - Grapeshot');

-- The Duelist's Footwork modifiers (Advance, Disengaging Shot, Press the Advantage) gave way to Cannon-Fire;
-- 91386 is Rapid Shots now, 91387-91389 retired.
DELETE FROM `spell_dbc` WHERE `ID` IN (91387, 91388, 91389);

-- Ember's Wrath (the Hero's Fire Blast, in Cat Form too, ignites their Rake or Rip: Cinder Wound) and Whitefang
-- (their Icy Touch lays Frozen Prey; Shred or Mangle shatters it): the spells they reach into; Pyroblast, Frostbolt
-- and Moonfire in Cat Form for the options that use them (spell_titan_rune_cat_cast). The Cat Form copies they first
-- taught (91420, 91440) are gone.
DELETE FROM `spell_dbc` WHERE `ID` IN (91420, 91440);
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_cat_fire_blast',
    'spell_titan_rune_cat_icy_touch', 'spell_titan_rune_embers_fire_blast', 'spell_titan_rune_whitefang_icy_touch',
    'spell_titan_rune_cat_strike', 'spell_titan_rune_ferocious_bite', 'spell_titan_rune_cat_swipe',
    'spell_titan_rune_cat_shock', 'spell_titan_rune_cat_form', 'spell_titan_rune_cat_cast');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-2136, 'spell_titan_rune_embers_fire_blast'),
(-45477, 'spell_titan_rune_whitefang_icy_touch'),
(-8050, 'spell_titan_rune_cat_shock'),
(-8056, 'spell_titan_rune_cat_shock'),
(-1822, 'spell_titan_rune_cat_strike'),
(-1082, 'spell_titan_rune_cat_strike'),
(-33876, 'spell_titan_rune_cat_strike'),
(-5221, 'spell_titan_rune_cat_strike'),
(-22568, 'spell_titan_rune_ferocious_bite'),
(62078, 'spell_titan_rune_cat_swipe'),
(768, 'spell_titan_rune_cat_form'),
(-11366, 'spell_titan_rune_cat_cast'),
(-116, 'spell_titan_rune_cat_cast'),
(-8921, 'spell_titan_rune_cat_cast');

-- Ursoc's Champion: the Hero's Earth Shock in Bear or Dire Bear Form too (its guard ends with the form).
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_bear_shock';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-8042, 'spell_titan_rune_bear_shock');

-- Their damage over time: Cinder Wound (and its spread), Winter Wound, Blazing Bleed, Frostbite.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (91421, 91423, 91444, 91465, 91470)
    AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(91421, 'spell_titan_rune_dot'),
(91423, 'spell_titan_rune_dot'),
(91444, 'spell_titan_rune_dot'),
(91465, 'spell_titan_rune_dot'),
(91470, 'spell_titan_rune_dot');

-- Their strikes are shares of the Hero's power: no bonuses of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (91420, 91422, 91424, 91425, 91426, 91440, 91443, 91445, 91460, 91464,
    91466, 91467, 91469, 91471, 91473);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(91422, 0, 0, 0, 0, 'Ember''s Wrath - Cinder Wound tick'),
(91424, 0, 0, 0, 0, 'Ember''s Wrath - Wild Embers'),
(91425, 0, 0, 0, 0, 'Ember''s Wrath - Blazing Rake'),
(91426, 0, 0, 0, 0, 'Ember''s Wrath - Molten Bite'),
(91443, 0, 0, 0, 0, 'Whitefang - Shatter'),
(91445, 0, 0, 0, 0, 'Whitefang - Winter Wound tick'),
(91460, 0, 0, 0, 0, 'Whitefang - Frozen Trail'),
(91464, 0, 0, 0, 0, 'Ember''s Wrath - Blazing Strike'),
(91466, 0, 0, 0, 0, 'Ember''s Wrath - Blazing Bleed tick'),
(91467, 0, 0, 0, 0, 'Ember''s Wrath - Fiery Explosion'),
(91469, 0, 0, 0, 0, 'Whitefang - Frostfang Strike'),
(91471, 0, 0, 0, 0, 'Whitefang - Frostbite tick'),
(91473, 0, 0, 0, 0, 'Whitefang - Glacial Burst');

-- The Tank Collection (src/tank_runes.cpp): the Worldheart Totem (Primal Worldwarden's: an earth totem, larger,
-- following its Hero, out of reach), and the scripts on Blood Boil, Blood Strike, the Shocks, Stormstrike, Lava Lash,
-- the taught actions and Soul Siphon.
SET @WORLDHEART := 910127;
DELETE FROM `creature_template` WHERE `entry` = @WORLDHEART;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@WORLDHEART, 0, 0, 0, 0, 0, 'Worldheart Totem', 'Primal Worldwarden', NULL, 0, 1, 80, 0, 35, 0, 1, 1.6, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 11, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0,
    0, '', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @WORLDHEART;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@WORLDHEART, 0, 4588, 1.6, 1, 0);

DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_tank_blood_boil',
    'spell_titan_tank_blood_strike', 'spell_titan_tank_shock', 'spell_titan_tank_stormstrike',
    'spell_titan_tank_lava_lash', 'spell_titan_tank_action', 'spell_titan_tank_siphon',
    'spell_titan_tank_siphon_cast');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-48721, 'spell_titan_tank_blood_boil'),
(-45902, 'spell_titan_tank_blood_strike'),
(-8042, 'spell_titan_tank_shock'),
(-8050, 'spell_titan_tank_shock'),
(-8056, 'spell_titan_tank_shock'),
(17364, 'spell_titan_tank_stormstrike'),
(60103, 'spell_titan_tank_lava_lash'),
(91482, 'spell_titan_tank_action'),
(91500, 'spell_titan_tank_action'),
(91501, 'spell_titan_tank_action'),
(91520, 'spell_titan_tank_action'),
(91523, 'spell_titan_tank_action'),
(91529, 'spell_titan_tank_action'),
(91544, 'spell_titan_tank_action'),
(91525, 'spell_titan_tank_siphon'),
(91525, 'spell_titan_tank_siphon_cast');

-- The tank runes' Extended Options: their other abilities (Mangle (Bear), Death Coil, Holy Shock's heal, Earth
-- Shield's heal, the Judgements, Thunder Clap), every rank.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_tank_extended';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-33878, 'spell_titan_tank_extended'),
(-47541, 'spell_titan_tank_extended'),
(-6789, 'spell_titan_tank_extended'),
(-25914, 'spell_titan_tank_extended'),
(379, 'spell_titan_tank_extended'),
(20271, 'spell_titan_tank_extended'),
(53408, 'spell_titan_tank_extended'),
(53407, 'spell_titan_tank_extended'),
(-6343, 'spell_titan_tank_extended');

-- The Stormreaver's and the Stormbound Conduit's replacements (Thunderbomb, Magma Breaker, Ball Lightning, Storm
-- Lance): their hits run the scripts the abilities they replace run (their main target's hit counting as that
-- ability: runes.cpp CountHitAs; their tier_hit rows in titan_rune_effects.sql). Their hits and Fulmination take the
-- Hero's modifiers (as their bases' Shaman family: talents and glyphs raise them), no spell power of their own.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (93092, 93094, 93243, 93245) AND `ScriptName` IN
    ('spell_titan_rune_extended_hit', 'spell_titan_tank_stormstrike', 'spell_titan_tank_lava_lash',
    'spell_titan_tank_shock');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(93092, 'spell_titan_tank_stormstrike'),
(93094, 'spell_titan_rune_extended_hit'),
(93094, 'spell_titan_tank_lava_lash'),
(93243, 'spell_titan_rune_extended_hit'),
(93245, 'spell_titan_rune_extended_hit'),
(93245, 'spell_titan_tank_shock');
DELETE FROM `spell_bonus_data` WHERE `entry` IN (93092, 93094, 93240, 93242, 93243, 93245);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(93092, 0, 0, 0, 0, 'Thunderbomb - burst'),
(93094, 0, 0, 0, 0, 'Magma Breaker - hit'),
(93240, 0, 0, 0, 0, 'Fulmination'),
(93242, 0, 0, 0, 0, 'Ball Lightning - zap'),
(93243, 0, 0, 0, 0, 'Ball Lightning - burst'),
(93245, 0, 0, 0, 0, 'Storm Lance - hit');

-- The Hungering Rift's rework: Seed of Corruption's detonation (every rank) leaves the Hero's Corruption and opens a
-- Rift on the seeded enemy.
DELETE FROM `spell_script_names` WHERE `spell_id` = -27285 AND `ScriptName` = 'spell_titan_rune_seed_detonation';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-27285, 'spell_titan_rune_seed_detonation');

-- The Stormbound Conduit's rework: Aftershock, Fulmination's damage over time (95461; its tick 95462, a share of
-- the Fulmination, no bonuses of its own).
DELETE FROM `spell_script_names` WHERE `spell_id` = 95461 AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(95461, 'spell_titan_rune_dot');
DELETE FROM `spell_bonus_data` WHERE `entry` = 95462;
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(95462, 0, 0, 0, 0, 'Stormbound Conduit - Aftershock tick');

-- Scarlet Benediction's redesign: Verdant Embrace, Reversion, Dream Breath and Spiritbloom (the abilities it teaches in
-- Binding Heal's or Divine Favor's, Renew's, Prayer of Healing's and Greater Heal's or Holy Light's places) and
-- Reversion's heal over time (its second tick below half health). Holy Light, Flash of Light and Prayer of Mending's
-- landing answer the rune too, as does Spiritbloom's heal (as Greater Heal or Holy Light: runes.cpp CountHitAs).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_scarlet_ability',
    'spell_titan_rune_reversion_hot');
DELETE FROM `spell_script_names` WHERE `spell_id` IN (-635, -19750, 41635, 48110, 48111, 93397, 93422)
    AND `ScriptName` = 'spell_titan_rune_extended_hit';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(93389, 'spell_titan_rune_scarlet_ability'),
(93391, 'spell_titan_rune_scarlet_ability'),
(93393, 'spell_titan_rune_scarlet_ability'),
(93396, 'spell_titan_rune_scarlet_ability'),
(93392, 'spell_titan_rune_reversion_hot'),
(-635, 'spell_titan_rune_extended_hit'),
(-19750, 'spell_titan_rune_extended_hit'),
(41635, 'spell_titan_rune_extended_hit'),
(48110, 'spell_titan_rune_extended_hit'),
(48111, 'spell_titan_rune_extended_hit'),
(93397, 'spell_titan_rune_extended_hit'),
(93422, 'spell_titan_rune_extended_hit');

-- The Sanctified Paragon's rework: Crusader Strike on an enemy in the aura doubles the aura's next tick on it.
DELETE FROM `spell_script_names` WHERE `spell_id` = 35395 AND `ScriptName` = 'spell_titan_rune_extended_hit';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(35395, 'spell_titan_rune_extended_hit');

-- The striker runes (the Crimson Tempo, the Festering Host, the Returning Glaive, the Condemned, the Final Verdict,
-- the Rising Dragon; src/runes.cpp): the Festering Ghoul (913560, Raise Dead's ghoul at 0.8 scale, undead so Death Pact
-- can take it; out of reach, passive: its swings are the rune's strikes), and their classes' abilities to the runes
-- (every rank).
SET @FESTERING_HUSK := 913560;
DELETE FROM `creature_template` WHERE `entry` = @FESTERING_HUSK;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@FESTERING_HUSK, 0, 0, 0, 0, 0, 'Festering Ghoul', '', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 5, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @FESTERING_HUSK;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@FESTERING_HUSK, 0, 24994, 0.8, 1, 0);

-- The Festering Host's Army of the Dead: the Risen Lich (913561, a lich at 0.35 scale, at the back of the pack) and the Host
-- Gargoyle (913562, a gargoyle at 0.8 scale, flying above them), passive and out of reach like the Ghoul: their bolts
-- and strikes are the rune's (src/runes.cpp, ServantsTick).
DELETE FROM `creature_template` WHERE `entry` IN (913561, 913562);
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(913561, 0, 0, 0, 0, 0, 'Risen Lich', '', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 5, 1, 2000, 2000, 1, 1, 8, 33554434, 0, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0),
(913562, 0, 0, 0, 0, 0, 'Host Gargoyle', '', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 2.5, 20,
    0, 3, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (913561, 913562);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(913561, 0, 17444, 0.35, 1, 0),
(913562, 0, 7534, 0.8, 1, 0);

-- Ghoul Frenzy (no pet target needed: spell_titan_rune_ghoul_frenzy puts it on the ghoul) and Army of the Dead (the
-- Festering Host's Army, at once: spell_titan_rune_extended_hit; Restless Legion's cooldown:
-- spell_titan_rune_restless_legion).
DELETE FROM `spell_script_names` WHERE `spell_id` = 63560 AND `ScriptName` = 'spell_titan_rune_ghoul_frenzy';
DELETE FROM `spell_script_names` WHERE `spell_id` = 42650 AND `ScriptName` IN ('spell_titan_rune_extended_hit',
    'spell_titan_rune_restless_legion');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(63560, 'spell_titan_rune_ghoul_frenzy'),
(42650, 'spell_titan_rune_extended_hit'),
(42650, 'spell_titan_rune_restless_legion');

-- Their abilities' hits and casts: the Warrior's (the Tempo's Beats, the Condemned's Wounds and Sentence), the Death
-- Knight's (the Husks), the Demon Hunter's (the glaive's Charges and recalls), the Paladin's (Zeal, the Verdict) and
-- the Monk's Windwalker strikes (the Coils, the dragon).
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_extended_hit' AND `spell_id` IN (-12294,
    -23881, -1464, 1680, -5308, 20647, -772, 1715, -78, -845, 34428, 46924, 50622, 18499, 7384, -55090, -45902, 50842,
    -49158, 90101, 90103, 90106, 90107, 90108, 90109, 90112, 90117, 90122, 35395, 53385, -879, -24275, 25742, -90320,
    -90321, -90322, 90323, 90324, 90325, 90327, 90328);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-12294, 'spell_titan_rune_extended_hit'),
(-23881, 'spell_titan_rune_extended_hit'),
(-1464, 'spell_titan_rune_extended_hit'),
(1680, 'spell_titan_rune_extended_hit'),
(-5308, 'spell_titan_rune_extended_hit'),
(20647, 'spell_titan_rune_extended_hit'),
(-772, 'spell_titan_rune_extended_hit'),
(1715, 'spell_titan_rune_extended_hit'),
(-78, 'spell_titan_rune_extended_hit'),
(-845, 'spell_titan_rune_extended_hit'),
(34428, 'spell_titan_rune_extended_hit'),
(46924, 'spell_titan_rune_extended_hit'),
(50622, 'spell_titan_rune_extended_hit'),
(18499, 'spell_titan_rune_extended_hit'),
(7384, 'spell_titan_rune_extended_hit'),
(-55090, 'spell_titan_rune_extended_hit'),
(-45902, 'spell_titan_rune_extended_hit'),
(50842, 'spell_titan_rune_extended_hit'),
(-49158, 'spell_titan_rune_extended_hit'),
(90101, 'spell_titan_rune_extended_hit'),
(90103, 'spell_titan_rune_extended_hit'),
(90106, 'spell_titan_rune_extended_hit'),
(90107, 'spell_titan_rune_extended_hit'),
(90108, 'spell_titan_rune_extended_hit'),
(90109, 'spell_titan_rune_extended_hit'),
(90112, 'spell_titan_rune_extended_hit'),
(90117, 'spell_titan_rune_extended_hit'),
(90122, 'spell_titan_rune_extended_hit'),
(35395, 'spell_titan_rune_extended_hit'),
(53385, 'spell_titan_rune_extended_hit'),
(-879, 'spell_titan_rune_extended_hit'),
(-24275, 'spell_titan_rune_extended_hit'),
(25742, 'spell_titan_rune_extended_hit'),
(-90320, 'spell_titan_rune_extended_hit'),
(-90321, 'spell_titan_rune_extended_hit'),
(-90322, 'spell_titan_rune_extended_hit'),
(90323, 'spell_titan_rune_extended_hit'),
(90324, 'spell_titan_rune_extended_hit'),
(90325, 'spell_titan_rune_extended_hit'),
(90327, 'spell_titan_rune_extended_hit'),
(90328, 'spell_titan_rune_extended_hit');

-- Recall Glaive, the Anchored glaive (its end recalls it), the Host's minions' strikes (the ghoul's Claw, Gargoyle
-- Strike), Death Pact (a Husk with its option, never without), the damage over time of theirs, and the Earth and Fire
-- spirits echoing the Rising Dragon.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_recall_glaive', 'spell_titan_rune_anchored',
    'spell_titan_rune_host_minion', 'spell_titan_rune_death_pact');
DELETE FROM `spell_script_names` WHERE `spell_id` IN (93619, 93650, 93680, 93709, 93741, 93858)
    AND `ScriptName` = 'spell_titan_rune_dot';
DELETE FROM `spell_script_names` WHERE `spell_id` = 93857 AND `ScriptName` = 'spell_titan_monk_sef_echo';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(93676, 'spell_titan_rune_recall_glaive'),
(93677, 'spell_titan_rune_anchored'),
(47468, 'spell_titan_rune_host_minion'),
(51963, 'spell_titan_rune_host_minion'),
(48743, 'spell_titan_rune_death_pact'),
(93619, 'spell_titan_rune_dot'),
(93650, 'spell_titan_rune_dot'),
(93680, 'spell_titan_rune_dot'),
(93709, 'spell_titan_rune_dot'),
(93741, 'spell_titan_rune_dot'),
(93858, 'spell_titan_rune_dot');

-- Their strikes, heals and shields: the script's amounts (shares of the Hero's power and hits), no bonuses of their
-- own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (93618, 93620, 93621, 93622, 93646, 93647, 93651, 93654, 93678,
    93679, 93681, 93708, 93710, 93711, 93737, 93738, 93744, 93857, 93859, 93862);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(93618, 0, 0, 0, 0, 'Crimson Tempo - Crescendo Wave'),
(93620, 0, 0, 0, 0, 'Crimson Tempo - Bloodied Crescendo tick'),
(93621, 0, 0, 0, 0, 'Crimson Tempo - Sweeping Rhythm'),
(93622, 0, 0, 0, 0, 'Crimson Tempo - Second Wind'),
(93646, 0, 0, 0, 0, 'Festering Host - Husk swing'),
(93647, 0, 0, 0, 0, 'Festering Host - Husk burst'),
(93651, 0, 0, 0, 0, 'Festering Host - Blighted Burst tick'),
(93654, 0, 0, 0, 0, 'Festering Host - Anti-Magic Feast'),
(93678, 0, 0, 0, 0, 'Returning Glaive - recall'),
(93679, 0, 0, 0, 0, 'Returning Glaive - Searing Anchor'),
(93681, 0, 0, 0, 0, 'Returning Glaive - Rending Recall tick'),
(93708, 0, 0, 0, 0, 'Condemned - the Sentence''s axe'),
(93710, 0, 0, 0, 0, 'Condemned - Bleeding Sentence tick'),
(93711, 0, 0, 0, 0, 'Condemned - Grim Resolve'),
(93737, 0, 0, 0, 0, 'Final Verdict - the Verdict'),
(93738, 0, 0, 0, 0, 'Final Verdict - Crusader Verdict'),
(93744, 0, 0, 0, 0, 'Final Verdict - Burning Sentence tick'),
(93857, 0, 0, 0, 0, 'Rising Dragon - the dragon'),
(93859, 0, 0, 0, 0, 'Rising Dragon - Dragon''s Breath'),
(93862, 0, 0, 0, 0, 'Rising Dragon - Coiling Dragon tick');

-- The rune rework's new runes (runes.cpp): the Sworn Aegis (its aura reads what the Hero takes; the Oath and Hand of
-- Sacrifice split onto them; Avenger's Shield and the Paladin's other abilities; the Aegis Ward's Unbroken Vow), the
-- Ashen Pyre (the Warlock's Fire spells; its aura Dry Tinder's crits), the Silver Aegis and the Seraphic Form (the
-- Priest's and Druid's heals and shields; Power Word: Shield and the Silver Ward breaking; Penance's channel; the
-- form's crits, Seraphic Flare, its look, Ancestral Awakening giving way), the Soul Reliquary (the Demon Hunter's
-- spells, Immolation Aura's pulses) and the Thousand Whispers (Mind Blast, Shadow Word: Death, Mind Sear's and
-- Mind Flay's ticks); every rank.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_ashen_pyre',
    'spell_titan_rune_ashen_pyre_crit', 'spell_titan_rune_thousand_whispers',
    'spell_titan_rune_holy_hit', 'spell_titan_rune_shield_break', 'spell_titan_rune_penance_channel',
    'spell_titan_rune_seraphic_form', 'spell_titan_rune_seraphic_ability', 'spell_titan_rune_seraph_tree',
    'spell_titan_rune_ancestral_awakening', 'spell_titan_rune_sworn_aegis', 'spell_titan_rune_sworn_oath',
    'spell_titan_rune_aegis_ward', 'spell_titan_rune_avengers_shield', 'spell_titan_rune_sworn_ability',
    'spell_titan_rune_soul_reliquary', 'spell_titan_rune_immolation_pulses');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-348, 'spell_titan_rune_ashen_pyre'),
(-29722, 'spell_titan_rune_ashen_pyre'),
(-686, 'spell_titan_rune_ashen_pyre'),
(-5676, 'spell_titan_rune_ashen_pyre'),
(-50796, 'spell_titan_rune_ashen_pyre'),
(-6353, 'spell_titan_rune_ashen_pyre'),
(-17877, 'spell_titan_rune_ashen_pyre'),
(-17962, 'spell_titan_rune_ashen_pyre'),
(93780, 'spell_titan_rune_ashen_pyre_crit'),
(-8092, 'spell_titan_rune_thousand_whispers'),
(-32379, 'spell_titan_rune_thousand_whispers'),
(49821, 'spell_titan_rune_thousand_whispers'),
(53022, 'spell_titan_rune_thousand_whispers'),
(58381, 'spell_titan_rune_thousand_whispers'),
(-17, 'spell_titan_rune_holy_hit'),
(-2061, 'spell_titan_rune_holy_hit'),
(-32546, 'spell_titan_rune_holy_hit'),
(33206, 'spell_titan_rune_holy_hit'),
(-139, 'spell_titan_rune_holy_hit'),
(33110, 'spell_titan_rune_holy_hit'),
(-33076, 'spell_titan_rune_holy_hit'),
(-2060, 'spell_titan_rune_holy_hit'),
(-596, 'spell_titan_rune_holy_hit'),
(-47540, 'spell_titan_rune_holy_hit'),
(-34861, 'spell_titan_rune_holy_hit'),
(-17, 'spell_titan_rune_shield_break'),
(93826, 'spell_titan_rune_shield_break'),
(-47757, 'spell_titan_rune_penance_channel'),
(93930, 'spell_titan_rune_seraphic_form'),
(93946, 'spell_titan_rune_seraphic_ability'),
(93953, 'spell_titan_rune_seraphic_ability'),
(93958, 'spell_titan_rune_seraph_tree'),
(-51556, 'spell_titan_rune_ancestral_awakening'),
(93750, 'spell_titan_rune_sworn_aegis'),
(93769, 'spell_titan_rune_sworn_oath'),
(6940, 'spell_titan_rune_sworn_oath'),
(93767, 'spell_titan_rune_aegis_ward'),
(-31935, 'spell_titan_rune_avengers_shield'),
(90124, 'spell_titan_rune_soul_reliquary'),
(90125, 'spell_titan_rune_soul_reliquary'),
(90127, 'spell_titan_rune_soul_reliquary'),
(90128, 'spell_titan_rune_soul_reliquary'),
(90132, 'spell_titan_rune_soul_reliquary'),
(90133, 'spell_titan_rune_soul_reliquary'),
(90135, 'spell_titan_rune_soul_reliquary'),
(90138, 'spell_titan_rune_soul_reliquary'),
(90113, 'spell_titan_rune_soul_reliquary'),
(90119, 'spell_titan_rune_soul_reliquary'),
(90120, 'spell_titan_rune_soul_reliquary'),
(90111, 'spell_titan_rune_soul_reliquary'),
(90119, 'spell_titan_rune_immolation_pulses');

-- Their damage over time: Smoldering Ash, Lingering Madness.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (93799, 93919, 93926) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(93799, 'spell_titan_rune_dot'),
(93919, 'spell_titan_rune_dot');

-- Their auras' procs: the Sworn Aegis's what its Hero takes (swings, melee, ranged and harmful spells, ticks; hit,
-- crit, blocked or absorbed), the Ashen Pyre's harmful spells that crit, the Seraphic Form's heals and ticks that
-- crit.
DELETE FROM `spell_proc` WHERE `SpellId` IN (93750, 93780, 93930);
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(93750, 0, 0, 0, 0, 0, 656040, 1, 2, 1091, 0, 0, 0, 100, 0, 0),
(93780, 0, 0, 0, 0, 0, 65536, 1, 2, 2, 0, 0, 0, 100, 0, 0),
(93930, 0, 0, 0, 0, 0, 278528, 2, 2, 2, 0, 0, 0, 100, 0, 0);

-- Their strikes, heals and shields carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (93767, 93768, 93770, 93772, 93797, 93798, 93800, 93802, 93826, 93829,
    93830, 93887, 93888, 93889, 93890, 93891, 93917, 93920, 93921, 93922, 93924, 93925, 93926, 93948, 93949, 93950, 93955, 93956);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(93767, 0, 0, 0, 0, 'Sworn Aegis - Aegis Ward'),
(93768, 0, 0, 0, 0, 'Sworn Aegis - Aegis Strike'),
(93770, 0, 0, 0, 0, 'Sworn Aegis - Unbroken Vow'),
(93772, 0, 0, 0, 0, 'Sworn Aegis - Divine Guardian'),
(93797, 0, 0, 0, 0, 'Ashen Pyre - burn'),
(93798, 0, 0, 0, 0, 'Ashen Pyre - collapse'),
(93800, 0, 0, 0, 0, 'Ashen Pyre - Smoldering Ash tick'),
(93802, 0, 0, 0, 0, 'Ashen Pyre - Rain of Ash'),
(93826, 0, 0, 0, 0, 'Silver Aegis - Silver Ward'),
(93829, 0, 0, 0, 0, 'Silver Aegis - Hallowed Ward'),
(93830, 0, 0, 0, 0, 'Silver Aegis - Mending Penance'),
(93887, 0, 0, 0, 0, 'Soul Reliquary - Soul Fragment'),
(93888, 0, 0, 0, 0, 'Soul Reliquary - Soul Burst'),
(93889, 0, 0, 0, 0, 'Soul Reliquary - Soul Barrier'),
(93890, 0, 0, 0, 0, 'Soul Reliquary - Blurred Reliquary'),
(93891, 0, 0, 0, 0, 'Soul Reliquary - Lingering Feast'),
(93917, 0, 0, 0, 0, 'Thousand Whispers - Psychic Tide'),
(93920, 0, 0, 0, 0, 'Thousand Whispers - Lingering Madness tick'),
(93921, 0, 0, 0, 0, 'Thousand Whispers - Shadowy Apparition'),
(93922, 0, 0, 0, 0, 'Thousand Whispers - Echoing Madness'),
(93924, 0, 0, 0, 0, 'Thousand Whispers - Psychic Shatter'),
(93925, 0, 0, 0, 0, 'Thousand Whispers - Searing Whispers'),
(93926, 0, 0, 0, 0, 'Thousand Whispers - Final Whisper'),
(93948, 0, 0, 0, 0, 'Seraphic Form - Wings of the Light'),
(93949, 0, 0, 0, 0, 'Seraphic Form - Guardian''s Blessing'),
(93950, 0, 0, 0, 0, 'Seraphic Form - Divine Presence'),
(93955, 0, 0, 0, 0, 'Seraphic Form - Seraphic Flare'),
(93956, 0, 0, 0, 0, 'Seraphic Form - Guardian Seraph');

-- The Rune of the Infernal Bastion (88): its aura hears the melee attacks on the Hero (the Embers); the Demon
-- Hunter's spells as cast and on what they hit (Immolation Aura, Demon Spikes, Torment, Felblade, Soul Barrier; Shear's
-- every rank, Fiery Brand, Sigil of Chains' pull, Throw Glaive, Chaos Nova); each brand's burn (94847).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_infernal_bastion',
    'spell_titan_rune_bastion_ability', 'spell_titan_rune_infernal_brand');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94830, 'spell_titan_rune_infernal_bastion'),
(90119, 'spell_titan_rune_bastion_ability'),
(90127, 'spell_titan_rune_bastion_ability'),
(90129, 'spell_titan_rune_bastion_ability'),
(90117, 'spell_titan_rune_bastion_ability'),
(90138, 'spell_titan_rune_bastion_ability'),
(-90124, 'spell_titan_rune_bastion_ability'),
(90128, 'spell_titan_rune_bastion_ability'),
(90133, 'spell_titan_rune_bastion_ability'),
(90111, 'spell_titan_rune_bastion_ability'),
(90112, 'spell_titan_rune_bastion_ability'),
(94847, 'spell_titan_rune_infernal_brand');

-- Its aura's procs: swings and melee abilities on the Hero that land (hit, crit, blocked or absorbed), dodged or
-- parried.
DELETE FROM `spell_proc` WHERE `SpellId` = 94830;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94830, 0, 0, 0, 0, 0, 40, 7, 0, 9331, 0, 0, 0, 100, 0, 0);

-- Its strikes, shield and heal carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94848, 94849, 94850, 94851);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94848, 0, 0, 0, 0, 'Infernal Bastion - Infernal Brand'),
(94849, 0, 0, 0, 0, 'Infernal Bastion - Searing Skin'),
(94850, 0, 0, 0, 0, 'Infernal Bastion - Molten Bulwark'),
(94851, 0, 0, 0, 0, 'Infernal Bastion - Cauterize');

-- The second batch's new runes (runes.cpp). The Spirit Triad: the Monk's Spinning Crane Kick strikes (its echoes) and
-- Storm, Earth, and Fire (Spirits Embodied) to the striker runes' script, the other Windwalker strikes bound already;
-- Burning Spirit's damage over time. The Void Knight: its aura hears the Hero's swings that land (normal or
-- critical); the shadow spells (every rank: the Priest's, the Warlock's Shadow Bolt, Corruption, Curse of Agony,
-- Death Coil, Shadowburn, Haunt, Unstable Affliction and Seed of Corruption, the Death Knight's Death Coil) and Void
-- Lash; Lingering Void's damage over time.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (90326, 90329) AND `ScriptName` = 'spell_titan_rune_extended_hit';
DELETE FROM `spell_script_names` WHERE `spell_id` IN (94474, 94503) AND `ScriptName` = 'spell_titan_rune_dot';
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_void_knight',
    'spell_titan_rune_void_knight_spell');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(90326, 'spell_titan_rune_extended_hit'),
(90329, 'spell_titan_rune_extended_hit'),
(94474, 'spell_titan_rune_dot'),
(94503, 'spell_titan_rune_dot'),
(94480, 'spell_titan_rune_void_knight'),
(-8092, 'spell_titan_rune_void_knight_spell'),
(-589, 'spell_titan_rune_void_knight_spell'),
(-2944, 'spell_titan_rune_void_knight_spell'),
(-34914, 'spell_titan_rune_void_knight_spell'),
(-32379, 'spell_titan_rune_void_knight_spell'),
(-686, 'spell_titan_rune_void_knight_spell'),
(-172, 'spell_titan_rune_void_knight_spell'),
(-980, 'spell_titan_rune_void_knight_spell'),
(-6789, 'spell_titan_rune_void_knight_spell'),
(-17877, 'spell_titan_rune_void_knight_spell'),
(-48181, 'spell_titan_rune_void_knight_spell'),
(-30108, 'spell_titan_rune_void_knight_spell'),
(-27243, 'spell_titan_rune_void_knight_spell'),
(-47541, 'spell_titan_rune_void_knight_spell'),
(94507, 'spell_titan_rune_void_knight_spell');

DELETE FROM `spell_proc` WHERE `SpellId` = 94480;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94480, 0, 0, 0, 0, 0, 4, 0, 0, 3, 0, 0, 0, 100, 0, 0);

-- Their strikes carry the Hero's power already (runes.cpp): none of their own. Void Lash's blow is the Hero's Mind
-- Flay (three ticks' share of spell power, its bonuses and talents the core's).
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94469, 94470, 94471, 94472, 94475, 94497, 94499, 94501, 94502,
    94504, 94505, 94508);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94469, 0, 0, 0, 0, 'Spirit Triad - Fire spirit echo'),
(94470, 0, 0, 0, 0, 'Spirit Triad - Storm spirit echo'),
(94471, 0, 0, 0, 0, 'Spirit Triad - Earth spirit echo'),
(94472, 0, 0, 0, 0, 'Spirit Triad - the Triad'),
(94475, 0, 0, 0, 0, 'Spirit Triad - Burning Spirit tick'),
(94497, 0, 0, 0, 0, 'Void Knight - Void Edge'),
(94499, 0, 0, 0, 0, 'Void Knight - void-charged swing'),
(94501, 0, 0, 0, 0, 'Void Knight - Void Rend'),
(94502, 0, 0, 0, 0, 'Void Knight - Void Rend''s tear'),
(94504, 0, 0, 0, 0, 'Void Knight - Lingering Void tick'),
(94505, 0, 0, 0, 0, 'Void Knight - Void Shroud'),
(94508, 0.771, 0, 0, 0, 'Void Knight - Void Lash (three Mind Flay ticks)');
-- The second batch's new runes (runes.cpp): the Magma Heart (73: the Shaman's Lava Burst, Chain Lightning, Lightning
-- Bolt and Earth Shock landing; Thunderstorm's and Elemental Mastery's casts), the Infernal
-- Legion (74: the Warlock's Shadow Bolt, Incinerate, Chaos Bolt, Searing Pain, Immolate and Soul Fire; Demonic
-- Empowerment's cast) and the Penitent Flame (75: the Priest's Holy Fire, Smite, Mind Blast and Penance's bolts;
-- Penance's harmful channel ending); every rank. The Infernal Legion's Wild Imp (913740, the Imp's look at 0.8) and
-- Felguard (913741): out of reach, passive, their blows the rune's strikes.
SET @WILD_IMP := 913740;
SET @LEGION_FELGUARD := 913741;
DELETE FROM `creature_template` WHERE `entry` IN (@WILD_IMP, @LEGION_FELGUARD);
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@WILD_IMP, 0, 0, 0, 0, 0, 'Wild Imp', '', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 2, 1, 2000, 2000, 1, 1, 8, 33554434, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0),
(@LEGION_FELGUARD, 0, 0, 0, 0, 0, 'Felguard', '', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 2, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (@WILD_IMP, @LEGION_FELGUARD);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@WILD_IMP, 0, 4449, 0.8, 1, 0),
(@LEGION_FELGUARD, 0, 14255, 1, 1, 0);

DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_magma_heart',
    'spell_titan_rune_infernal_legion', 'spell_titan_rune_penitent_flame', 'spell_titan_rune_penitent_penance');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-51505, 'spell_titan_rune_magma_heart'),
(-421, 'spell_titan_rune_magma_heart'),
(-403, 'spell_titan_rune_magma_heart'),
(-8042, 'spell_titan_rune_magma_heart'),
(-51490, 'spell_titan_rune_magma_heart'),
(16166, 'spell_titan_rune_magma_heart'),
(93243, 'spell_titan_rune_magma_heart'),
(93245, 'spell_titan_rune_magma_heart'),
(-686, 'spell_titan_rune_infernal_legion'),
(-29722, 'spell_titan_rune_infernal_legion'),
(-50796, 'spell_titan_rune_infernal_legion'),
(-5676, 'spell_titan_rune_infernal_legion'),
(-348, 'spell_titan_rune_infernal_legion'),
(-6353, 'spell_titan_rune_infernal_legion'),
(47193, 'spell_titan_rune_infernal_legion'),
(-14914, 'spell_titan_rune_penitent_flame'),
(-585, 'spell_titan_rune_penitent_flame'),
(-8092, 'spell_titan_rune_penitent_flame'),
(-47666, 'spell_titan_rune_penitent_flame'),
(-47758, 'spell_titan_rune_penitent_penance');

-- Their damage over time: Burning Legion, Smoldering Penance.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (94232, 94260) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94232, 'spell_titan_rune_dot'),
(94260, 'spell_titan_rune_dot');

-- Their strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94197, 94200, 94201, 94227, 94229, 94230, 94233, 94257, 94258,
    94261);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94197, 0, 0, 0, 0, 'Magma Heart - Eruption'),
(94200, 0, 0, 0, 0, 'Magma Heart - Lava Pool'),
(94201, 0, 0, 0, 0, 'Magma Heart - Aftershock'),
(94227, 0, 0, 0, 0, 'Infernal Legion - Fel Firebolt'),
(94229, 0, 0, 0, 0, 'Infernal Legion - Implosion'),
(94230, 0, 0, 0, 0, 'Infernal Legion - Felguard'),
(94233, 0, 0, 0, 0, 'Infernal Legion - Burning Legion tick'),
(94257, 0, 0, 0, 0, 'Penitent Flame - burn'),
(94258, 0, 0, 0, 0, 'Penitent Flame - Absolution'),
(94261, 0, 0, 0, 0, 'Penitent Flame - Smoldering Penance tick');

-- Batch 2's runes (runes.cpp's striker runes): the Tempest of Steel's Steel Cyclone (913690: invisible, wearing
-- Cyclone's tornado, 94077; it drifts where the rune sends it). The Scarlet Craving's Scarlet Clone (913680) is gone
-- with its clones.
SET @SHADOW_CLONE := 913680;
SET @STEEL_CYCLONE := 913690;
DELETE FROM `creature_template` WHERE `entry` IN (@SHADOW_CLONE, @STEEL_CYCLONE);
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@STEEL_CYCLONE, 0, 0, 0, 0, 0, 'Steel Cyclone', 'Tempest of Steel', NULL, 0, 1, 80, 0, 35, 0, 1, 1, 1, 1, 20, 0,
    0, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (@SHADOW_CLONE, @STEEL_CYCLONE);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@STEEL_CYCLONE, 0, 11686, 1, 1, 0);

-- Their abilities' hits and casts: the Venomweaver's (Mutilate, Envenom, the poisons' procs, Shiv; Fan of Knives no
-- more: Venom Burst takes its place), the Nightmantle's once (Backstab, Hemorrhage, Ambush, Eviscerate, Shadowstep,
-- Shadow Dance: the Scarlet Craving's are the Veilblade's script's); every rank. The Tempest of Steel's (Whirlwind, Heroic Strike, Cleave, Mortal Strike, Bloodthirst, Thunder
-- Clap) are bound already.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_extended_hit' AND `spell_id` IN (-1329,
    -32645, -8680, -2818, -13218, 5938, 51723, -53, -16511, -8676, -2098, 36554, 51713);
-- The Scarlet Craving's Bloody poisons (95561-95585, no rank chain: each its own), so they add Venomweaver Toxin as
-- their poisons do.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_extended_hit' AND `spell_id` BETWEEN 95561
    AND 95585;
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(95561, 'spell_titan_rune_extended_hit'),
(95562, 'spell_titan_rune_extended_hit'),
(95563, 'spell_titan_rune_extended_hit'),
(95564, 'spell_titan_rune_extended_hit'),
(95565, 'spell_titan_rune_extended_hit'),
(95566, 'spell_titan_rune_extended_hit'),
(95567, 'spell_titan_rune_extended_hit'),
(95568, 'spell_titan_rune_extended_hit'),
(95569, 'spell_titan_rune_extended_hit'),
(95570, 'spell_titan_rune_extended_hit'),
(95571, 'spell_titan_rune_extended_hit'),
(95572, 'spell_titan_rune_extended_hit'),
(95573, 'spell_titan_rune_extended_hit'),
(95574, 'spell_titan_rune_extended_hit'),
(95575, 'spell_titan_rune_extended_hit'),
(95576, 'spell_titan_rune_extended_hit'),
(95577, 'spell_titan_rune_extended_hit'),
(95578, 'spell_titan_rune_extended_hit'),
(95579, 'spell_titan_rune_extended_hit'),
(95580, 'spell_titan_rune_extended_hit'),
(95581, 'spell_titan_rune_extended_hit'),
(95582, 'spell_titan_rune_extended_hit'),
(95583, 'spell_titan_rune_extended_hit'),
(95584, 'spell_titan_rune_extended_hit'),
(95585, 'spell_titan_rune_extended_hit');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-1329, 'spell_titan_rune_extended_hit'),
(-32645, 'spell_titan_rune_extended_hit'),
(-8680, 'spell_titan_rune_extended_hit'),
(-2818, 'spell_titan_rune_extended_hit'),
(-13218, 'spell_titan_rune_extended_hit'),
(5938, 'spell_titan_rune_extended_hit'),
(-53, 'spell_titan_rune_extended_hit'),
(-16511, 'spell_titan_rune_extended_hit'),
(-8676, 'spell_titan_rune_extended_hit'),
(-2098, 'spell_titan_rune_extended_hit'),
(36554, 'spell_titan_rune_extended_hit'),
(51713, 'spell_titan_rune_extended_hit');

-- The Venomweaver's abilities (Venom Burst, Poison Bomb, Lethal Dosage) and Assassin's Edge's proc.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (94021, 94023, 94026)
    AND `ScriptName` = 'spell_titan_rune_venomweaver';
DELETE FROM `spell_script_names` WHERE `spell_id` = 94027 AND `ScriptName` = 'spell_titan_rune_assassins_edge';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94021, 'spell_titan_rune_venomweaver'),
(94023, 'spell_titan_rune_venomweaver'),
(94026, 'spell_titan_rune_venomweaver'),
(94027, 'spell_titan_rune_assassins_edge');

-- The Nightmantle's Shadow Ambush retired (the Scarlet Craving took its place): its script gone.
DELETE FROM `spell_script_names` WHERE `spell_id` = 94049 AND `ScriptName` = 'spell_titan_rune_shadow_ambush';

-- Assassin's Edge's proc: the Hero's Rogue abilities (melee and ranged) landing on an enemy, damaging or not (hit or
-- crit); the script takes those the Hero cast themselves.
DELETE FROM `spell_proc` WHERE `SpellId` = 94027;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94027, 0, 8, 0, 0, 0, 272, 5, 2, 3, 0, 0, 0, 100, 0, 0);

-- Bleeding Steel's, and Serrated Edge's and Lacerate's (the Scarlet Craving's), damage over time. The Nightmantle's
-- swing aura and its proc are gone.
DELETE FROM `spell_script_names` WHERE `spell_id` = 94030 AND `ScriptName` = 'spell_titan_rune_nightmantle';
DELETE FROM `spell_script_names` WHERE `spell_id` IN (94050, 94079, 95586) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94050, 'spell_titan_rune_dot'),
(94079, 'spell_titan_rune_dot'),
(95586, 'spell_titan_rune_dot');

-- The Scarlet Craving's Bloody Dosage (in Shadow Dance's place: its time, cooldown and Red Harvest), and the poisons
-- it turns into bleeds (Instant, Deadly and Wound Poison, every rank: their Bloody copies cast in their place).
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_bloody_dosage',
    'spell_titan_rune_bloody_poison');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(95560, 'spell_titan_rune_bloody_dosage'),
(-8680, 'spell_titan_rune_bloody_poison'),
(-2818, 'spell_titan_rune_bloody_poison'),
(-13218, 'spell_titan_rune_bloody_poison');

-- The Bloody poisons (95561-95585: Instant Poison's 9 ranks, Deadly Poison's 9, Wound Poison's 7) take their
-- poison's attack power: Deadly Poison's a tick as its own (3%), Instant and Wound Poison's hit (10%, 4%) over its 4
-- ticks.
DELETE FROM `spell_bonus_data` WHERE `entry` BETWEEN 95561 AND 95585;
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(95561, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 1'),
(95562, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 2'),
(95563, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 3'),
(95564, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 4'),
(95565, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 5'),
(95566, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 6'),
(95567, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 7'),
(95568, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 8'),
(95569, 0, 0, 0, 0.025, 'Scarlet Craving - Bloody Instant Poison rank 9'),
(95570, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 1'),
(95571, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 2'),
(95572, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 3'),
(95573, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 4'),
(95574, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 5'),
(95575, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 6'),
(95576, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 7'),
(95577, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 8'),
(95578, 0, 0, 0, 0.03, 'Scarlet Craving - Bloody Deadly Poison rank 9'),
(95579, 0, 0, 0, 0.01, 'Scarlet Craving - Bloody Wound Poison rank 1'),
(95580, 0, 0, 0, 0.01, 'Scarlet Craving - Bloody Wound Poison rank 2'),
(95581, 0, 0, 0, 0.01, 'Scarlet Craving - Bloody Wound Poison rank 3'),
(95582, 0, 0, 0, 0.01, 'Scarlet Craving - Bloody Wound Poison rank 4'),
(95583, 0, 0, 0, 0.01, 'Scarlet Craving - Bloody Wound Poison rank 5'),
(95584, 0, 0, 0, 0.01, 'Scarlet Craving - Bloody Wound Poison rank 6'),
(95585, 0, 0, 0, 0.01, 'Scarlet Craving - Bloody Wound Poison rank 7');
DELETE FROM `spell_proc` WHERE `SpellId` = 94030;

-- Their strikes and heals carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94017, 94019, 94022, 94025, 94048, 94051, 94052, 94076, 94080,
    94081, 95587);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94017, 0, 0, 0, 0, 'Venomweaver - Toxin Burst'),
(94019, 0, 0, 0, 0, 'Venomweaver - Leeching Venom'),
(94022, 0, 0, 0, 0, 'Venomweaver - Venom Burst'),
(94025, 0, 0, 0, 0, 'Venomweaver - Poison Bomb'),
(94051, 0, 0, 0, 0, 'Scarlet Craving - Serrated Edge tick'),
(94052, 0, 0, 0, 0, 'Scarlet Craving - Red Harvest'),
(95587, 0, 0, 0, 0, 'Scarlet Craving - Lacerate tick'),
(94076, 0, 0, 0, 0, 'Tempest of Steel - Steel Cyclone'),
(94080, 0, 0, 0, 0, 'Tempest of Steel - Bleeding Steel tick'),
(94081, 0, 0, 0, 0, 'Tempest of Steel - Steel Wind');

-- Serrated Edge's and Lacerate's ticks are shares of what a hit dealt, armor already taken: Physical, through no
-- armor again (SPELL_ATTR0_CU_IGNORE_ARMOR). The Scarlet Clone's repeat (94048) is gone.
DELETE FROM `spell_custom_attr` WHERE `spell_id` IN (94048, 94051, 95587);
INSERT INTO `spell_custom_attr` (`spell_id`, `attributes`) VALUES
(94051, 0x00008000),
(95587, 0x00008000);

-- The second batch's new runes (runes.cpp): the Exorcist (Exorcism, the Judgements, Holy Shock's and Hammer of
-- Wrath's hits; Holy Wrath's and Consecration's casts), the Deathcaller (Death Coil's damage, Icy Touch, Howling
-- Blast, Blood Strike, Scourge Strike; Plague Strike's Rotting Plague; Horn of Winter's and Death and Decay's
-- casts) and the Thornstorm (Hurricane's cast and its ticks, Insect
-- Swarm, Typhoon's hits); every rank.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_exorcist', 'spell_titan_rune_deathcaller',
    'spell_titan_rune_deathcaller_plague', 'spell_titan_rune_thornstorm');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-879, 'spell_titan_rune_exorcist'),
(20271, 'spell_titan_rune_exorcist'),
(53408, 'spell_titan_rune_exorcist'),
(53407, 'spell_titan_rune_exorcist'),
(-25912, 'spell_titan_rune_exorcist'),
(-24275, 'spell_titan_rune_exorcist'),
(-2812, 'spell_titan_rune_exorcist'),
(-26573, 'spell_titan_rune_exorcist'),
(47632, 'spell_titan_rune_deathcaller'),
(-45477, 'spell_titan_rune_deathcaller'),
(-49184, 'spell_titan_rune_deathcaller'),
(-57330, 'spell_titan_rune_deathcaller'),
(-43265, 'spell_titan_rune_deathcaller'),
(-45902, 'spell_titan_rune_deathcaller'),
(-55090, 'spell_titan_rune_deathcaller'),
(-45462, 'spell_titan_rune_deathcaller_plague'),
(-16914, 'spell_titan_rune_thornstorm'),
(42231, 'spell_titan_rune_thornstorm'),
(42232, 'spell_titan_rune_thornstorm'),
(42233, 'spell_titan_rune_thornstorm'),
(-5570, 'spell_titan_rune_thornstorm'),
(61391, 'spell_titan_rune_thornstorm'),
(61390, 'spell_titan_rune_thornstorm'),
(61388, 'spell_titan_rune_thornstorm'),
(61387, 'spell_titan_rune_thornstorm'),
(53227, 'spell_titan_rune_thornstorm');

-- Their damage over time: Purging Flames, Bitter Frost, Lingering Barbs.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (94291, 94322, 94349) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94291, 'spell_titan_rune_dot'),
(94322, 'spell_titan_rune_dot'),
(94349, 'spell_titan_rune_dot');

-- Their strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94288, 94290, 94292, 94293, 94297, 94298, 94318, 94319, 94320, 94321,
    94323, 94324, 94325, 94326, 94347, 94348, 94350, 94351);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94288, 0, 0, 0, 0, 'Exorcist - Hallowed Detonation'),
(94290, 0, 0, 0, 0, 'Exorcist - Consecrated Ground'),
(94292, 0, 0, 0, 0, 'Exorcist - Purging Flames tick'),
(94293, 0, 0, 0, 0, 'Exorcist - Hallowed Echo'),
(94297, 0, 0, 0, 0, 'Exorcist - Searing Exorcism'),
(94298, 0, 0, 0, 0, 'Exorcist - Shocking Hallow'),
(94318, 0, 0, 0, 0, 'Deathcaller - Frost Wraith'),
(94319, 0, 0, 0, 0, 'Deathcaller - Shadow Wraith'),
(94320, 0, 0, 0, 0, 'Deathcaller - Frost Wraith ricochet'),
(94321, 0, 0, 0, 0, 'Deathcaller - Shadow Wraith ricochet'),
(94323, 0, 0, 0, 0, 'Deathcaller - Bitter Frost tick'),
(94324, 0, 0, 0, 0, 'Deathcaller - Plague Wraith'),
(94325, 0, 0, 0, 0, 'Deathcaller - Wraith Strike'),
(94326, 0, 0, 0, 0, 'Deathcaller - Wraith Bomb'),
(94347, 0, 0, 0, 0, 'Thornstorm - the torn Thorns'),
(94348, 0, 0, 0, 0, 'Thornstorm - Cyclone of Thorns'),
(94350, 0, 0, 0, 0, 'Thornstorm - Lingering Barbs tick'),
(94351, 0, 0, 0, 0, 'Thornstorm - Bursting Bramble');

-- The second batch of new runes (src/runes.cpp; their docs .agents/plans/rune-rework/70-72): the Wildfire Trapper
-- (the Hunter's traps, Black Arrow, Explosive Shot, Arcane Shot, Wing Clip and Serpent Sting load the Bombs, Raptor
-- Strike and Mongoose Bite throw them; the traps' own spells, cast by the trap as an enemy springs it, for Trapper's
-- Ambush), the Fel Tempest (Blade Dance, Eye Beam, Immolation Aura, Fel Rush, Metamorphosis, Fel Barrage's pulse,
-- Chaos Strike) and the Plaguefield (Death and Decay, Blood Boil, Pestilence, Horn of Winter, Heart Strike, Scourge
-- Strike, Death Coil); every rank. Their damage over time (Shrapnel, Searing Winds, Seething Eruption) ticks as the
-- runes' own.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_wildfire_trapper',
    'spell_titan_rune_wildfire_spring', 'spell_titan_rune_fel_tempest', 'spell_titan_rune_plaguefield');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-2973, 'spell_titan_rune_wildfire_trapper'),
(-1495, 'spell_titan_rune_wildfire_trapper'),
(2974, 'spell_titan_rune_wildfire_trapper'),
(-3044, 'spell_titan_rune_wildfire_trapper'),
(-53301, 'spell_titan_rune_wildfire_trapper'),
(-1978, 'spell_titan_rune_wildfire_trapper'),
(-3674, 'spell_titan_rune_wildfire_trapper'),
(-13795, 'spell_titan_rune_wildfire_trapper'),
(-13813, 'spell_titan_rune_wildfire_trapper'),
(-1499, 'spell_titan_rune_wildfire_trapper'),
(13809, 'spell_titan_rune_wildfire_trapper'),
(34600, 'spell_titan_rune_wildfire_trapper'),
(-13797, 'spell_titan_rune_wildfire_spring'),
(-13812, 'spell_titan_rune_wildfire_spring'),
(63487, 'spell_titan_rune_wildfire_spring'),
(45145, 'spell_titan_rune_wildfire_spring'),
(90102, 'spell_titan_rune_fel_tempest'),
(90105, 'spell_titan_rune_fel_tempest'),
(90119, 'spell_titan_rune_fel_tempest'),
(90103, 'spell_titan_rune_fel_tempest'),
(90116, 'spell_titan_rune_fel_tempest'),
(90122, 'spell_titan_rune_fel_tempest'),
(90101, 'spell_titan_rune_fel_tempest'),
(-43265, 'spell_titan_rune_plaguefield'),
(-48721, 'spell_titan_rune_plaguefield'),
(50842, 'spell_titan_rune_plaguefield'),
(-57330, 'spell_titan_rune_plaguefield'),
(-55050, 'spell_titan_rune_plaguefield'),
(-55090, 'spell_titan_rune_plaguefield'),
(-47541, 'spell_titan_rune_plaguefield');

DELETE FROM `spell_script_names` WHERE `spell_id` IN (94108, 94138, 94169) AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94108, 'spell_titan_rune_dot'),
(94138, 'spell_titan_rune_dot'),
(94169, 'spell_titan_rune_dot');

-- Their strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94107, 94109, 94111, 94136, 94139, 94141, 94167, 94168, 94170);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94107, 0, 0, 0, 0, 'Wildfire Trapper - Wildfire Bomb'),
(94109, 0, 0, 0, 0, 'Wildfire Trapper - Shrapnel tick'),
(94111, 0, 0, 0, 0, 'Wildfire Trapper - Napalm'),
(94136, 0, 0, 0, 0, 'Fel Tempest - Fel Storm'),
(94139, 0, 0, 0, 0, 'Fel Tempest - Searing Winds tick'),
(94141, 0, 0, 0, 0, 'Fel Tempest - Fel Scar'),
(94167, 0, 0, 0, 0, 'Plaguefield - Rot'),
(94168, 0, 0, 0, 0, 'Plaguefield - Eruption'),
(94170, 0, 0, 0, 0, 'Plaguefield - Seething Eruption tick');

-- The Fel Tempest's storm (913710: 913000 + 71 x 10): an invisible body (11686) wearing its look (94137: our own fel
-- green tornado, client-patch build_fel_storm.py, with Fel Fire's flames; the server sizes it); passive and out of
-- reach, moved from enemy to enemy by the rune.
SET @FEL_STORM := 913710;
DELETE FROM `creature_template` WHERE `entry` = @FEL_STORM;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@FEL_STORM, 0, 0, 0, 0, 0, 'Fel Storm', 'Fel Tempest', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1, 1, 20,
    0, 2, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @FEL_STORM;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@FEL_STORM, 0, 11686, 1, 1, 0);

-- The Rune of the Raptor Pack (90): Raptor Strike, Mongoose Bite and Wing Clip run it through the Wildfire Trapper's
-- script (above); Explosive Trap's blast through its spring's, Kill Command through its own. Counterattack and
-- Disengage call Raptors (every rank); the rune's aura answers the attacks the Hero avoids.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_raptor_pack',
    'spell_titan_rune_raptor_pack_aura');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-19306, 'spell_titan_rune_raptor_pack'),
(781, 'spell_titan_rune_raptor_pack'),
(94910, 'spell_titan_rune_raptor_pack_aura');

-- Raptor Rend: a rune damage over time.
DELETE FROM `spell_script_names` WHERE `spell_id` = 94927 AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94927, 'spell_titan_rune_dot');

-- Its procs: melee and ranged attacks on the Hero (swings and abilities) they dodge, parry or deflect.
DELETE FROM `spell_proc` WHERE `SpellId` = 94910;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94910, 0, 0, 0, 0, 0, 680, 7, 0, 560, 0, 0, 0, 100, 0, 0);

-- Its strikes and heal carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94928, 94929, 94930, 94933);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94928, 0, 0, 0, 0, 'Raptor Pack - Raptor Rend tick'),
(94929, 0, 0, 0, 0, 'Raptor Pack - Raptor Strike rake'),
(94930, 0, 0, 0, 0, 'Raptor Pack - Raptor Rake'),
(94933, 0, 0, 0, 0, 'Raptor Pack - Feeding Frenzy');

-- Its Raptor (913900: 913000 + 90 x 10): a Ravasaur (display 5242), the Hero's guardian (not their pet), passive and
-- out of reach, leapt from enemy to enemy by the rune; its Matriarch the same at 1.6 scale. Display 5242 is drawn
-- at 2x by the client (CreatureDisplayInfo), so 0.5 brings it to a plain raptor's size.
SET @RAPTOR_PACK := 913900;
DELETE FROM `creature_template` WHERE `entry` = @RAPTOR_PACK;
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@RAPTOR_PACK, 0, 0, 0, 0, 0, 'Raptor', 'Raptor Pack', NULL, 0, 1, 80, 0, 35, 0, 1, 1.42857, 1, 1, 20,
    0, 0, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` = @RAPTOR_PACK;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@RAPTOR_PACK, 0, 5242, 0.5, 1, 0);

-- The Rune of Arctic Ascension (84): its three buttons (Glacial Storm, Glacial Guardian, Arctic Ascension) run it.
DELETE FROM `spell_script_names` WHERE `ScriptName` = 'spell_titan_rune_arctic';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94626, 'spell_titan_rune_arctic'),
(94627, 'spell_titan_rune_arctic'),
(94628, 'spell_titan_rune_arctic');

-- Its strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94630, 94633, 94634, 94635, 94638);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94630, 0, 0, 0, 0, 'Arctic Ascension - Glacial Storm'),
(94633, 0, 0, 0, 0, 'Arctic Ascension - Glacial Guardian impact'),
(94634, 0, 0, 0, 0, 'Arctic Ascension - Glacial Guardian slam'),
(94635, 0, 0, 0, 0, 'Arctic Ascension - Glacial Guardian shatter'),
(94638, 0, 0, 0, 0, 'Arctic Ascension - Final Whiteout');

-- Its Glacial Storm (913840: 913000 + 84 x 10): an invisible body (11686) wearing the tempest of ice (94631: Jaina's
-- blistering tornado, client-patch EFFECTS); passive and out of reach, raged from enemy to enemy by the rune. Its
-- Glacial Guardian (913841): the primal ice elemental (display 90217, patch_creatures.py), passive and out of reach,
-- dropped on a group by the rune.
SET @GLACIAL_STORM := 913840;
SET @GLACIAL_GUARDIAN := 913841;
DELETE FROM `creature_template` WHERE `entry` IN (@GLACIAL_STORM, @GLACIAL_GUARDIAN);
INSERT INTO `creature_template` (`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`) VALUES
(@GLACIAL_STORM, 0, 0, 0, 0, 0, 'Glacial Storm', 'Arctic Ascension', NULL, 0, 1, 80, 0, 35, 0, 1, 1.42857, 1, 1, 20,
    0, 4, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0,
    'npc_titan_rune_flier', 0),
(@GLACIAL_GUARDIAN, 0, 0, 0, 0, 0, 'Glacial Guardian', 'Arctic Ascension', NULL, 0, 1, 80, 0, 35, 0, 1, 1.14286, 1,
    1, 20, 0, 4, 1, 2000, 2000, 1, 1, 1, 33554434, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 0, 0, 0, 1,
    0, 0, 'npc_titan_rune_flier', 0);

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (@GLACIAL_STORM, @GLACIAL_GUARDIAN);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`,
    `VerifiedBuild`) VALUES
(@GLACIAL_STORM, 0, 11686, 1, 1, 0),
(@GLACIAL_GUARDIAN, 0, 90217, 1, 1, 0);

-- The Rune of the Flame Speaker (85): Flamestrike lays its Words and Blast Wave speaks them (every rank of each),
-- Living Bomb's explosions (each rank's) spread the bombs, the Inferno Sermon (94666) preaches.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_speaker_word',
    'spell_titan_rune_speaker_bomb', 'spell_titan_rune_inferno_sermon');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-2120, 'spell_titan_rune_speaker_word'),
(-11113, 'spell_titan_rune_speaker_word'),
(94666, 'spell_titan_rune_inferno_sermon');

-- Dragon Tongue's burn: a rune damage over time.
DELETE FROM `spell_script_names` WHERE `spell_id` = 94675 AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(94675, 'spell_titan_rune_dot');

-- Its strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94669, 94670, 94671, 94673, 94676);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94669, 0, 0, 0, 0, 'Flame Speaker - Word of Flame'),
(94670, 0, 0, 0, 0, 'Flame Speaker - Eruption'),
(94671, 0, 0, 0, 0, 'Flame Speaker - Inferno Sermon'),
(94673, 0, 0, 0, 0, 'Flame Speaker - Pillar of Flame'),
(94676, 0, 0, 0, 0, 'Flame Speaker - Dragon Tongue');

-- The Rune of the Coiled Serpent (89): Kill Shot (every rank), Readiness, Viper Sting and Scorpid Sting
-- (spell_titan_rune_coiled_serpent); the rune's aura, its ticks that crit (Twin Fangs); Venom, Shed Skin as an enemy
-- with it falls.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_coiled_serpent',
    'spell_titan_rune_coiled_aura', 'spell_titan_rune_coiled_venom');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(-53351, 'spell_titan_rune_coiled_serpent'),
(23989, 'spell_titan_rune_coiled_serpent'),
(3034, 'spell_titan_rune_coiled_serpent'),
(3043, 'spell_titan_rune_coiled_serpent'),
(94870, 'spell_titan_rune_coiled_aura'),
(94886, 'spell_titan_rune_coiled_venom');

-- The rune's aura: the Hero's Serpent Sting ticks that crit (Hunter family, Serpent Sting's mask).
DELETE FROM `spell_proc` WHERE `SpellId` = 94870;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(94870, 0, 9, 16384, 0, 0, 262144, 1, 2, 2, 0, 0, 0, 100, 0, 0);

-- Its strikes carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (94887, 94890);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(94887, 0, 0, 0, 0, 'Coiled Serpent - Venom Bite'),
(94890, 0, 0, 0, 0, 'Coiled Serpent - Spitting Cobra');

-- The Rune of the Radiant Blade (91): Crusader Strike, Divine Storm and the Judgements run it through
-- spell_titan_rune_extended_hit (above); the rune's aura answers every other melee ability the Hero lands (a Divine
-- Guidance) and, for Guided Fervor, their swings; Light Sear (in Holy Shock's place) through its own.
DELETE FROM `spell_script_names` WHERE `ScriptName` IN ('spell_titan_rune_radiant_blade_aura',
    'spell_titan_rune_light_sear');
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(95470, 'spell_titan_rune_radiant_blade_aura'),
(95490, 'spell_titan_rune_light_sear');

-- Its procs: the Hero's melee abilities and swings that land (normal, crit or absorbed hits).
DELETE FROM `spell_proc` WHERE `SpellId` = 95470;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`,
    `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`,
    `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
(95470, 0, 0, 0, 0, 0, 20, 1, 2, 1027, 0, 0, 0, 100, 0, 0);

-- Its strikes and heal carry the Hero's power already (runes.cpp): none of their own.
DELETE FROM `spell_bonus_data` WHERE `entry` IN (95488, 95491, 95492, 95494, 95497, 95500, 95501);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(95488, 0, 0, 0, 0, 'Radiant Blade - Radiant Echo'),
(95491, 0, 0, 0, 0, 'Radiant Blade - Searing Lance'),
(95492, 0, 0, 0, 0, 'Radiant Blade - Sunburst'),
(95494, 0, 0, 0, 0, 'Radiant Blade - Radiant Blade'),
(95497, 0, 0, 0, 0, 'Radiant Blade - Mending Echo'),
(95500, 0, 0, 0, 0, 'Radiant Blade - Scorched Ground'),
(95501, 0, 0, 0, 0, 'Radiant Blade - Radiant Blade splash');

-- The own-kit rework: the Astral Convergence's Solar Scorch burn (96200) ticks as a rune damage over time.
DELETE FROM `spell_script_names` WHERE `spell_id` = 96200 AND `ScriptName` = 'spell_titan_rune_dot';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(96200, 'spell_titan_rune_dot');

-- The own-kit rework: its new rune damage, heals and shields take no spell power of their own (the server sizes them).
DELETE FROM `spell_bonus_data` WHERE `entry` IN (96000, 96001, 96002, 96003, 96004, 96201, 96203, 96206, 96207, 96301,
    96302, 96303, 96305, 96307, 96401, 96403, 96404, 96405, 96406);
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
(96000, 0, 0, 0, 0, 'Rising Tide - Lingering Swell'),
(96001, 0, 0, 0, 0, 'Crane''s Teachings - Crane Spin'),
(96002, 0, 0, 0, 0, 'Crane''s Teachings - Rising Echo'),
(96003, 0, 0, 0, 0, 'Crane''s Teachings - Cocooning Rise'),
(96004, 0, 0, 0, 0, 'Dawnbound Crusader - Sunfire'),
(96201, 0, 0, 0, 0, 'Astral Convergence - Solar Scorch'),
(96203, 0, 0, 0, 0, 'Ursoc''s Champion - Hibernating Heart'),
(96206, 0, 0, 0, 0, 'Stormreaver - Thunderhead'),
(96207, 0, 0, 0, 0, 'Red Communion - Bloodburst'),
(96301, 0, 0, 0, 0, 'Scarlet Benediction - Echoing Shock'),
(96302, 0, 0, 0, 0, 'Scarlet Benediction - Shielded Echo'),
(96303, 0, 0, 0, 0, 'Evergrove - Blooming Ground'),
(96305, 0, 0, 0, 0, 'Iron Reckoning - Aftershock'),
(96307, 0, 0, 0, 0, 'Festering Host - Grave Feast'),
(96401, 0, 0, 0, 0, 'Rising Dragon - Jade Serpent'),
(96403, 0, 0, 0, 0, 'Seraphic Form - Afterglow'),
(96404, 0, 0, 0, 0, 'Seraphic Form - Blessed Echo'),
(96405, 0, 0, 0, 0, 'Seraphic Form - Lingering Flare'),
(96406, 0, 0, 0, 0, 'Seraphic Form - Guardian''s Grace');
