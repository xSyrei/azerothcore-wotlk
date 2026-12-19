/*
 * This file is part of the AzerothCore Project. See AUTHORS file for Copyright information
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful, but WITHOUT
 * ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
 * FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for
 * more details.
 *
 * You should have received a copy of the GNU General Public License along
 * with this program. If not, see <http://www.gnu.org/licenses/>.
 */

#include "tank_runes.h"
#include "runes.h"
#include "wildcard.h"
#include "CellImpl.h"
#include "Chat.h"
#include "GameTime.h"
#include "GridNotifiers.h"
#include "GridNotifiersImpl.h"
#include "Item.h"
#include "Pet.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "SpellScript.h"
#include "TemporarySummon.h"
#include <algorithm>
#include <cmath>
#include <unordered_map>
#include <vector>

// The Tank Collection (the compendium's dossiers 02, 06 and 07), Rank I values throughout (the server has no rune
// ranks). Each works through its rune's aura and modifier markers (runes.cpp binds them):
//
// - Red Communion (46): Blood Boil links every enemy it hits to the Hero for 10 sec (the Hero's selected enemy
//   first, then the nearest; a full set replaces its oldest other link). Blood Reclamation, the leech: 7.5% of all
//   the damage the Hero deals to linked enemies heals them, gathered and healed once a second, at most 3% of maximum
//   health a second before rune power. An original Blood Strike hit on a linked enemy deals 55% of attack power to
//   it as Shadow (Crimson Strike) and pulses 30% of attack power as Shadow damage to each other link within 20
//   yards, once every 2 sec. Sanguine Recall (taught; 18 sec, free, off the global cooldown): 30% of attack power to
//   each link in range and an absorb of 3% of maximum health plus 0.5% for each further link, 5% at most, for 5 sec.
//   Modifiers: Sovereign Bond (the selected linked enemy in range deals 5% less damage to the Hero), Bloodbound
//   Court (the rune's strikes on links 25% more), Long Veins (15 sec, 30 yards, Crimson Strike 80%);
//   Crimson Feast (the leech 9%), Arterial Echo (Blood Strike also leaves 35% of attack power over 4 sec on its
//   linked victim, a refresh keeping the unpaid damage up to 200% of a fresh one), Shared Weakness (pulsed enemies
//   deal 8% less magic damage to the Hero for 4 sec); Coagulated Throne (5%, 7% at most), Rapid Recall (14 sec),
//   Blood for Blood (Recall heals 2% and deals 45%). An original Blood Strike on a link renews it (2 sec apart).
//   Its Extended Options: Crimson Tithe, Blood Chain, Overflowing Veins, Pulse Ward, Bloodburst, Crimson Bulwark
//   (their numbers below).
// - Primal Worldwarden (47): the Worldheart Totem (taught; 30 min, follows 4 yards behind; 6 sec) gives Worldguard
//   while a shield is on (8% less damage taken, 200% more threat). An original Earth, Flame or Frost Shock commands
//   it: Earth an absorb of 3% of maximum health for 4 sec (the larger of the old and new kept), Flame 40% of attack
//   power as Fire damage to every enemy within 8 yards of the totem, Frost a hold on all within 10 yards for
//   12 sec: slowed by 35%, dealing the Hero 6% less plus 1% for each enemy held (6% more at most). An original
//   Stormstrike repeats the last command (10 sec remembered) at 60% once every 6 sec. Lava Lash while the totem is
//   out draws a magma line from the Hero to it (20 yards at most) for 4 sec: every second 20% of attack power as Fire
//   damage to every enemy within 1.5 yards of it. Place Worldheart (taught; 8 sec, off the global cooldown)
//   anchors the totem at the Hero's target (or the Hero) within 20 yards for 6 sec. Modifiers: Earthen Command (5%,
//   the echo 3%), Flame Dominion (60%, and a heal of 2% plus 0.5% an enemy burned), Winter Command (the hold from
//   9%, 45% slow); Deepstone Heart (11%), Wide Communion (12 yards, the hold 1.6% an enemy),
//   Striding Heart (5 sec, 25% speed for 3 sec after, the held 10% less meanwhile); Resonant Strikes (Lava Lash
//   echoes too, an echo every 4 sec), Molten Causeway (30%, 2.5 yards each side), Stoneblood Lash (Lava Lash heals
//   1.5%, once every 4 sec); Rippling Commands, Echoing Totem, Heartstone Ward, Worldguard Surge, Totemic Surge,
//   Emberline Ward (their numbers below).
// - Black Covenant (48): Summon Voidwalker's buttons become Bind: Voidwalker's (taught; 2 sec cast, 10 sec), which
//   binds a Voidwalker to the Hero as Covenant Armor until cast again (a Voidwalker out is dismissed into it; any pet
//   summoned meanwhile ends it): 50% more armor (see ARMOR_SHARE) and 2,500 armor at level 60, 15% more maximum
//   health (its share kept), 200% more threat, Shadowform's look in purple; armor past the 75% cap takes 0.8% more
//   off physical damage a 1,000 (10% at most). While bound, Searing Pain's buttons are Covenant Lash (instant, 10
//   yards, 8% of base mana: 80% of spell power as Shadowflame, 100% more threat) and, for a Hero who knows Drain
//   Life, Drain Life's are Soul Siphon (a 3 sec channel at 70% speed, 6% of base mana, 15 sec: each second 45% of
//   spell power as Shadow damage and 1.25% of maximum health back; its victim Hollowed for 15 sec, dealing the Hero
//   16% less). Dark Intercession (taught; 30 sec, free, off the global cooldown): 15% less damage taken for 6 sec,
//   Covenant Lash meanwhile hitting every other enemy within 6 yards of its victim for 50%. Covenant Lash scars its
//   victim for 8 sec: it deals the Hero 6% less.
//   Modifiers: Abyssal Plate (armor past the cap 1.6% a 1,000, 18% at most), Nether Insulation (18% less magic
//   damage taken), Hungry Covenant (Lash: 1% of base mana back and 0.5% of maximum health healed, once every 2 sec),
//   Void Shell, Ablative Void; Deep Extraction (Siphon heals 2.25%), Siphoning Ward, Unfettered Drain (no slow, 30
//   yards, Hollowed 20%), Deepening Drain, Hollow Hunger; Guardian Manifest (22%), Legion's Rebuke (all, 75%),
//   Frequent Petition (24 sec, and a 2% heal), Void Rebuke, Petitioner's Lash (their numbers below).
// - The foundation, while any of them is bound: NPC attacks never critically strike the Hero; Red Communion and the
//   Primal Worldwarden also teach Challenge (a free 30-yard taunt off the global cooldown, 8 sec). The Black
//   Covenant's Hero gets their taunt from Wildcard.
namespace
{
    using namespace TankRunes;

    enum TankSpells : uint32
    {
        SPELL_BLOOD_STRIKE          = 45902,
        SPELL_FLAME_SHOCK           = 8050,
        SPELL_FROST_SHOCK           = 8056,
        SPELL_STORMSTRIKE           = 17364,
        SPELL_LAVA_LASH             = 60103,
        SPELL_SUMMON_VOIDWALKER     = 697,

        SPELL_CRIMSON_LINK          = 91480,
        SPELL_COMMUNION_PULSE       = 91481,
        SPELL_SANGUINE_RECALL       = 91482,
        SPELL_RECALL_STRIKE         = 91483,
        SPELL_SANGUINE_WARD         = 91484,
        SPELL_BLOOD_RECLAMATION     = 91485,
        SPELL_SHARED_WEAKNESS       = 91486,
        SPELL_ARTERIAL_ECHO         = 91487,
        SPELL_CRIMSON_STRIKE        = 91488,
        SPELL_WORLDHEART_TOTEM      = 91500,
        SPELL_PLACE_WORLDHEART      = 91501,
        SPELL_WORLDGUARD            = 91502,
        SPELL_EARTHEN_COMMAND       = 91503,
        SPELL_FLAME_COMMAND         = 91504,
        SPELL_FROST_COMMAND         = 91505,
        SPELL_MAGMA_STRIKE          = 91506,
        SPELL_MAGMA_GROUND          = 91507,
        SPELL_STRIDING_HEART        = 91508,
        SPELL_BIND_GUARDIAN         = 91520,
        SPELL_COVENANT_ARMOR        = 91521,
        SPELL_COVENANT_PACT         = 91522,
        SPELL_COVENANT_LASH         = 91523,
        SPELL_LASH_STRIKE           = 91524,
        SPELL_SOUL_SIPHON           = 91525,
        SPELL_SIPHON_STRIKE         = 91526,
        SPELL_SIPHON_HEAL           = 91527,
        SPELL_DARK_INTERCESSION     = 91529,
        SPELL_INTERCESSION          = 91540,
        SPELL_SIPHON_SLOW           = 91541,
        SPELL_CHALLENGE             = 91542,
        SPELL_TANK_FOUNDATION       = 91543,
        SPELL_COMMUNION_BOIL        = 91544,

        NPC_WORLDHEART_TOTEM        = 910127,

        // The Extended Options (runes.cpp: the markers' blocks, 25 ids a rune).
        // The abilities the collection's taught ones stand in for (first ranks): Challenge for a taunt, Sanguine
        // Recall for Death Strike, Place Worldheart for Totemic Recall, Dark Intercession for Shadow Ward.
        SPELL_TAUNT                 = 355,
        SPELL_GROWL                 = 6795,
        SPELL_DARK_COMMAND          = 56222,
        SPELL_RIGHTEOUS_DEFENSE     = 31789,
        SPELL_DEATH_STRIKE          = 49998,
        SPELL_TOTEMIC_RECALL        = 36936,
        SPELL_SHADOW_WARD           = 6229,

        SPELL_CRIMSON_TITHE         = 93015,    // Crimson Communion's hit on those it links
        SPELL_OVERFLOWING_VEINS     = 93016,    // absorbs
        SPELL_PULSE_WARD            = 93017,
        SPELL_EMBERLINE_WARD        = 93040,
        SPELL_HEARTSTONE_WARD       = 93041,
        // 93042 (Runic Renewal), 93116 (Earthen Pact) and 93117 (Frostbound Siphon): retired
        SPELL_SIPHONING_WARD        = 91528,
        SPELL_VOID_SHELL            = 93115,
        SPELL_PETITIONERS_LASH      = 93118,
        SPELL_HOLLOWED              = 93119,    // Soul Siphon's victim deals the Hero less
        SPELL_BLOODBURST            = 96207,    // Sanguine Recall's absorb used up
        SPELL_CRIMSON_BULWARK       = 96208,    // Sanguine Recall's victims deal the Hero less
        SPELL_COVENANT_SCAR         = 96209,    // Covenant Lash's victim deals the Hero less
        SPELL_ABLATIVE_VOID         = 96210,    // armor a stack
    };

    // The modifiers: slot x 3 + choice (Red Communion's and the Primal Worldwarden's Extended Options: x 5, their
    // first three of each slot the ones they had; runes.cpp's ModifierNeeds names their abilities).
    enum CommunionModifier : uint8
    {
        MOD_SOVEREIGN_BOND, MOD_BLOODBOUND_COURT, MOD_LONG_VEINS, MOD_CRIMSON_TITHE, MOD_BLOOD_CHAIN,
        MOD_CRIMSON_FEAST, MOD_ARTERIAL_ECHO, MOD_SHARED_WEAKNESS, MOD_OVERFLOWING_VEINS, MOD_PULSE_WARD,
        MOD_COAGULATED_THRONE, MOD_RAPID_RECALL, MOD_BLOOD_FOR_BLOOD, MOD_BLOODBURST, MOD_CRIMSON_BULWARK,
    };

    enum WorldwardenModifier : uint8
    {
        MOD_EARTHEN_COMMAND, MOD_FLAME_DOMINION, MOD_WINTER_COMMAND, MOD_RIPPLING_COMMANDS, MOD_ECHOING_TOTEM,
        MOD_DEEPSTONE_HEART, MOD_WIDE_COMMUNION, MOD_STRIDING_HEART, MOD_HEARTSTONE_WARD, MOD_WORLDGUARD_SURGE,
        MOD_RESONANT_STRIKES, MOD_MOLTEN_CAUSEWAY, MOD_STONEBLOOD_LASH, MOD_TOTEMIC_SURGE, MOD_EMBERLINE_WARD,
    };

    enum CovenantModifier : uint8
    {
        MOD_ABYSSAL_PLATE, MOD_NETHER_INSULATION, MOD_HUNGRY_COVENANT, MOD_VOID_SHELL, MOD_ABLATIVE_VOID,
        MOD_DEEP_EXTRACTION, MOD_SIPHONING_WARD, MOD_UNFETTERED_DRAIN, MOD_DEEPENING_DRAIN, MOD_HOLLOW_HUNGER,
        MOD_GUARDIAN_MANIFEST, MOD_LEGIONS_REBUKE, MOD_FREQUENT_PETITION, MOD_VOID_REBUKE, MOD_PETITIONERS_LASH,
    };

    // Red Communion's numbers. Blood Boil: Rage and a cooldown instead of its rune.
    constexpr int32 BLOOD_BOIL_RAGE = 20;
    constexpr uint32 BLOOD_BOIL_COOLDOWN_MS = 6000;
    constexpr uint32 LINKS = 1000, COURT_LINKS = 1000, LINKS_SHOWN = 8;   // no cap (LINKS_SHOWN: the bar)
    constexpr int32 LINK_MS = 10000, LONG_LINK_MS = 15000;
    constexpr float LINK_RANGE = 20.0f, LONG_LINK_RANGE = 30.0f;
    constexpr uint32 RECLAIM_EVERY_MS = 2000;       // the pulse's
    // Blood Reclamation, the leech (its rework): 7.5% of all the damage the Hero deals to linked enemies (Crimson
    // Feast 9%) heals them, gathered and healed once a second through 91485 (rune power triples it); at most 3% of
    // maximum health a second before rune power, what the cap holds back waiting for the next second (one second's
    // worth at most).
    constexpr float LEECH_PCT = 7.5f, FEAST_LEECH_PCT = 9.0f, LEECH_MOST_PCT = 3.0f;
    constexpr uint32 LEECH_EVERY_MS = 1000;
    // Blood Strike on a link: Crimson Strike, 55% of attack power as Shadow (Long Veins 80%); the pulse 30%. Bloodbound
    // Court: the rune's own strikes on links 12% more.
    constexpr float CRIMSON_STRIKE_AP = 0.55f, LONG_VEINS_STRIKE_AP = 0.8f, COURT_MORE = 1.25f;
    constexpr float PULSE_AP = 0.3f, RECALL_AP = 0.3f, BLOOD_FOR_BLOOD_AP = 0.45f;
    constexpr float RECALL_ABSORB = 3.0f, THRONE_ABSORB = 5.0f, RECALL_PER_LINK = 0.5f;
    constexpr float RECALL_CAP = 5.0f, THRONE_CAP = 7.0f, BLOOD_FOR_BLOOD_HEAL = 2.0f;
    constexpr int32 RECALL_MS = 5000, RAPID_RECALL_MS = 4000;  // the cut: 18 to 14 sec
    constexpr float SOVEREIGN_SHARE = 0.95f, SHARED_WEAKNESS_SHARE = 0.92f;
    constexpr int32 WEAKNESS_MS = 4000, ARTERIAL_MS = 4000;
    constexpr float ARTERIAL_AP = 0.35f, ARTERIAL_CARRY_CAP = 2.0f;
    constexpr int32 ARTERIAL_TICKS = 4;
    // Blood Strike on a linked enemy renews its link to the full duration, 2 sec apart. Its Extended Options (the
    // absorbs' percentages a third of the tooltips': rune power triples them): Crimson Tithe (Blood Boil: 25% of
    // attack power as Shadow to each it links, 3 Rage for each past the first, 12 at most), Blood Chain (a link's
    // death: its time left to every unlinked enemy within 8 yards), Overflowing Veins (the leech's overhealing an
    // absorb for 6 sec, 6% at most), Pulse Ward (a pulse: 1% absorb an enemy hit, 4% at most, 4 sec, 6 sec apart),
    // Bloodburst (Recall's absorb used up: 25% of attack power to each link in range), Crimson Bulwark (Recall's
    // victims deal the Hero 8% less for 6 sec).
    constexpr uint32 LINK_RENEW_EVERY_MS = 2000, PULSE_WARD_EVERY_MS = 6000;
    constexpr int32 TITHE_RAGE = 3, TITHE_RAGE_MOST = 12, OVERFLOW_MS = 6000, PULSE_WARD_MS = 4000;
    constexpr int32 BULWARK_MS = 6000;
    constexpr float TITHE_AP = 0.25f, BLOOD_CHAIN_RANGE = 8.0f, OVERFLOW_CAP_PCT = 2.0f;
    constexpr float PULSE_WARD_PCT = 1.0f / 3.0f, PULSE_WARD_CAP_PCT = 4.0f / 3.0f, BLOODBURST_AP = 0.25f;
    constexpr float BULWARK_SHARE = 0.92f, HEAL_POWER = 3.0f;    // rune_power.cpp's rune heals

    // Primal Worldwarden's numbers.
    constexpr uint32 TOTEM_MS = 30 * MINUTE * IN_MILLISECONDS;
    constexpr float TOTEM_FOLLOW = 4.0f, TOTEM_LEASH = 30.0f, PLACE_RANGE = 20.0f;
    constexpr int32 ANCHOR_MS = 6000, STRIDING_PLACE_MS = 3000;     // Striding Heart: 8 to 5 sec
    constexpr float WORLDGUARD_PCT = 8.0f, DEEPSTONE_PCT = 11.0f, WORLDGUARD_THREAT = 200.0f;
    constexpr float EARTH_ABSORB = 3.0f, EARTHEN_ABSORB = 5.0f;
    constexpr float FLAME_AP = 0.4f, DOMINION_AP = 0.6f, DOMINION_HEAL_PCT = 2.0f, DOMINION_PER_ENEMY = 0.5f;
    constexpr float FROST_SLOW = 35.0f, WINTER_SLOW = 45.0f, FROST_REDUCTION = 6.0f, WINTER_REDUCTION = 9.0f;
    // The Frost hold (its rework): every enemy within 10 yards of the totem for 12 sec, each dealing the Hero 6%
    // less (Winter Command 9%) plus 1% for each enemy held (6% more at most; Wide Communion 1.6%, 9.6% at most),
    // kept for the hold's time as it was set.
    constexpr float FROST_PER_ENEMY = 1.0f, FROST_MOST = 6.0f, WIDE_PER_ENEMY = 1.6f, WIDE_MOST = 9.6f;
    constexpr float FROST_RADIUS = 10.0f, COMMAND_RADIUS = 8.0f, WIDE_RADIUS = 12.0f;
    // The tank runes' area hits: no cap, every enemy in reach (FROST_SHOWN: the tracker's full bar).
    constexpr uint32 UNCAPPED = 1000;
    constexpr uint32 COMMAND_TARGETS = UNCAPPED, WIDE_TARGETS = UNCAPPED, FROST_TARGETS = UNCAPPED, FROST_SHOWN = 8;
    constexpr int32 COMMAND_MS = 4000, FROST_HOLD_MS = 12000, COMMAND_MEMORY_MS = 10000;
    // Striding Heart's kite: while its speed is on the Hero, those in their Frost hold deal them 10% less.
    constexpr float STRIDING_LESS_PCT = 10.0f;
    constexpr float ECHO_SHARE = 0.6f;
    constexpr uint32 ECHO_EVERY_MS = 6000, RESONANT_EVERY_MS = 4000;
    constexpr float MAGMA_AP = 0.2f, MOLTEN_AP = 0.3f, MAGMA_HALF_WIDTH = 1.5f, MOLTEN_HALF_WIDTH = 2.5f;
    constexpr float MAGMA_RANGE = 20.0f, MAGMA_DECAL_STEP = 4.0f;
    constexpr uint32 MAGMA_TARGETS = UNCAPPED, MAGMA_TICKS = 4;
    constexpr float STONEBLOOD_PCT = 1.5f;
    constexpr uint32 STONEBLOOD_EVERY_MS = 4000;
    // Its Extended Options (the absorbs a third of the tooltips'): Rippling Commands (a command of another Shock
    // within 6 sec of the last: 25% stronger), Echoing Totem (Place Worldheart: the last command again at half where
    // it lands, 8 sec apart), Heartstone Ward (within 8 yards of the placed totem with Worldguard: 2% absorb, 4 sec,
    // 8 sec apart), Worldguard Surge (a hit of more than 10% of maximum health with Worldguard: the next command
    // within 6 sec 20% stronger, 8 sec apart), Totemic Surge (Stormstrike with the totem within 8 yards: the echo at
    // 80%), Emberline Ward (a magma tick that hits: 0.5% absorb for 4 sec, what is left added, 2% at most).
    constexpr uint32 RIPPLING_WINDOW_MS = 6000, ECHOING_TOTEM_EVERY_MS = 8000, HEARTSTONE_EVERY_MS = 8000;
    constexpr uint32 SURGE_EVERY_MS = 8000, SURGE_WINDOW_MS = 6000;
    constexpr int32 PRIMAL_WARD_MS = 4000;
    constexpr float RIPPLING_MORE = 1.25f, ECHOING_TOTEM_SHARE = 0.5f, HEARTSTONE_PCT = 2.0f, SURGE_MORE = 1.2f;
    constexpr float SURGE_HIT_PCT = 10.0f, HEARTSTONE_REACH = 8.0f, TOTEMIC_SURGE_SHARE = 0.8f;
    constexpr float TOTEMIC_SURGE_REACH = 8.0f, EMBERLINE_PCT = 0.5f, EMBERLINE_CAP_PCT = 2.0f;

    // Black Covenant's numbers.
    constexpr int32 PACT_THREAT = 200, INSULATION_PCT = 18;
    // Covenant Armor: 50% more armor, of the Hero's armor before any percentage (items, Agility, flat bonuses; not
    // Voidforged Plate's): a flat amount added after every percentage, so it adds to them rather than multiplying.
    constexpr float ARMOR_SHARE = 0.5f;
    constexpr uint32 ARMOR_EVERY_MS = 500;          // kept up to date as the Hero's armor changes
    // The pact's own armor (Voidforged Plate's, the core's since the rework): this much on top at the level cap, a
    // share of it below (level / 60).
    constexpr int32 VOIDFORGED_ARMOR = 2500;
    // Armor past the cap: each 1,000 armor beyond what reaches the 75% cap against the attacker's level takes 0.8%
    // more off the physical damage the bound Hero takes, 10% at most (Abyssal Plate: 1.6%, 18% at most).
    constexpr float OVERCAP_PER_1000 = 0.8f, OVERCAP_MOST = 10.0f, ABYSSAL_PER_1000 = 1.6f, ABYSSAL_MOST = 18.0f;
    // Soul Siphon's victim is Hollowed for 15 sec (each tick renews it): it deals the Hero 16% less (Unfettered
    // Drain 20%).
    constexpr float HOLLOW_PCT = 16.0f, UNFETTERED_HOLLOW_PCT = 20.0f;
    constexpr int32 HOLLOW_MS = 15000;
    constexpr float LASH_SP = 0.8f, LASH_CLEAVE_RANGE = 6.0f, LASH_CLEAVE = 0.5f, REBUKE_CLEAVE = 0.75f;
    constexpr uint32 LASH_CLEAVE_TARGETS = UNCAPPED, REBUKE_TARGETS = UNCAPPED;
    constexpr float HUNGRY_MANA_PCT = 1.0f, HUNGRY_HEAL_PCT = 0.5f;
    constexpr uint32 HUNGRY_EVERY_MS = 2000;
    constexpr float SIPHON_SP = 0.45f, SIPHON_HEAL = 1.25f, DEEP_HEAL = 2.25f;
    constexpr uint32 VOIDFORGED_LEVEL = 60;     // the pact's full armor at this level
    constexpr int32 INTERCESSION_PCT = 15, MANIFEST_PCT = 22, INTERCESSION_MS = 6000;
    constexpr int32 PETITION_CUT_MS = 6000;     // 30 to 24 sec
    constexpr float PETITION_HEAL = 2.0f;
    // Covenant Lash scars its victim for 8 sec: it deals the Hero 6% less.
    constexpr float SCAR_SHARE = 0.94f;
    constexpr int32 SCAR_MS = 8000;
    // Its Extended Options (heals and absorbs a third of the tooltips': rune power triples them): Void Shell (bound,
    // below 50% health: 5% absorb for 6 sec, 45 sec apart), Ablative Void (bound, a melee hit taken: 50 armor for
    // 10 sec, up to 10 stacks); Siphoning Ward (a Siphon tick: 1% absorb for 3 sec, what is left added, at most 3%),
    // Unfettered Drain (full speed, 30 yards, 30% a tick), Deepening Drain (each Siphon second 15% more than the
    // last, 0.25% more healed), Hollow Hunger (Lash on a Hollowed enemy: the Siphon 3 sec sooner, 0.5% healed, 3 sec
    // apart); Void Rebuke (in Intercession, a melee hit taken: 15% of spell power lashed back, 2 sec apart an enemy),
    // Petitioner's Lash (Lash: Intercession 1 sec sooner, 4 sec apart; in Intercession a 2/3% absorb for 4 sec).
    constexpr float VOID_SHELL_BELOW_PCT = 50.0f, VOID_SHELL_PCT = 5.0f, SIPHON_WARD_PCT = 1.0f;
    constexpr float SIPHON_WARD_CAP = 3.0f;
    constexpr int32 VOID_SHELL_MS = 6000, ABLATIVE_MS = 10000, SIPHON_WARD_MS = 3000;
    constexpr uint32 VOID_SHELL_EVERY_MS = 45000, ABLATIVE_STACKS = 10, HOLLOW_HUNGER_EVERY_MS = 3000;
    constexpr uint32 VOID_REBUKE_EVERY_MS = 2000, PETITIONERS_EVERY_MS = 4000;
    constexpr float SIPHON_RANGE = 20.0f, SIPHON_LEEWAY = 5.0f;
    constexpr float DEEPENING_MORE = 1.15f, DEEPENING_HEAL = 0.25f, HOLLOW_HUNGER_HEAL = 0.5f;
    constexpr int32 HOLLOW_HUNGER_MS = 3000, PETITIONERS_MS = 1000, PETITIONERS_WARD_MS = 4000;
    constexpr float VOID_REBUKE_SP = 0.15f, PETITIONERS_PCT = 2.0f / 3.0f;

    struct Link
    {
        ObjectGuid Guid;
        uint32 At;                      // when linked (the oldest is replaced)
    };

    struct FrostHold
    {
        float Pct;
        uint32 Until;
    };

    struct TankState
    {
        std::vector<Link> Links;
        uint32 LastReclaim = 0;
        float Leech = 0.0f;             // damage dealt to links since the last heal (Blood Reclamation)
        uint32 LeechTimer = 0;
        ObjectGuid Totem;
        uint32 AnchorUntil = 0;         // 0: following
        uint8 Command = 0;              // 1 Earth, 2 Flame, 3 Frost (the last original Shock's)
        uint32 CommandAt = 0;
        uint32 LastEcho = 0;
        uint32 LastStoneblood = 0;
        Position MagmaFrom, MagmaTo;
        uint32 MagmaTicks = 0;          // ticks left
        uint32 MagmaTimer = 0;
        float MagmaShare = 0.0f;
        float MagmaHalfWidth = 0.0f;
        uint32 FollowTimer = 0;
        std::unordered_map<ObjectGuid, FrostHold> Frost;     // the enemies' reduced damage to the Hero
        uint32 LastHungry = 0;
        uint32 LinkRenewAt = 0, PulseWardAt = 0;                    // game ms
        uint32 EchoingTotemAt = 0, HeartstoneAt = 0, SurgeAt = 0, SurgeUntil = 0;
        uint32 VoidShellAt = 0, HollowHungerAt = 0, PetitionersAt = 0;
        std::unordered_map<ObjectGuid, uint32> RebukeAt;           // Void Rebuke, each enemy's last
        uint32 ArmorTimer = 0;
        bool Bound = false;             // Covenant Armor on (its own aura is the truth; this ends it once)
    };

    std::unordered_map<uint32, TankState> states;

    TankState& StateOf(Player* player)
    {
        return states[player->GetGUID().GetCounter()];
    }

    uint32 Now()
    {
        return GameTime::GetGameTimeMS().count();
    }

    bool Marked(Unit* unit, uint32 first, uint8 modifier)
    {
        return unit && unit->HasAura(first + modifier);
    }

    bool Communion(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_COMMUNION_MODIFIER_FIRST, modifier);
    }

    bool Worldwarden(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_WORLDWARDEN_MODIFIER_FIRST, modifier);
    }

    bool Covenant(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_COVENANT_MODIFIER_FIRST, modifier);
    }

    uint32 FirstRank(uint32 spellId)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        return info ? info->GetFirstRankSpell()->Id : spellId;
    }

    // The aura of the chain's (any rank's) the caster put on the unit.
    bool HasRankAura(Unit* unit, uint32 firstRank, ObjectGuid caster)
    {
        for (SpellInfo const* rank = sSpellMgr->GetSpellInfo(firstRank); rank; rank = rank->GetNextRankSpell())
            if (unit->HasAura(rank->Id, caster))
                return true;
        return false;
    }

    // Enemies near a point the Hero may hit: alive, attackable, in sight, nearest first.
    std::vector<Unit*> EnemiesNear(Player* player, WorldObject* center, float range)
    {
        std::list<Unit*> found;
        Acore::AnyUnfriendlyUnitInObjectRangeCheck check(center, player, range);
        Acore::UnitListSearcher<Acore::AnyUnfriendlyUnitInObjectRangeCheck> searcher(center, found, check);
        Cell::VisitObjects(center, searcher, range);
        std::vector<Unit*> enemies;
        for (Unit* unit : found)
            if (unit->IsAlive() && player->IsValidAttackTarget(unit) && !unit->HasBreakableByDamageCrowdControlAura()
                && center->IsWithinLOSInMap(unit))
                enemies.push_back(unit);
        std::sort(enemies.begin(), enemies.end(), [center](Unit* a, Unit* b)
        {
            return center->GetExactDist(a) < center->GetExactDist(b);
        });
        return enemies;
    }

    void Strike(Player* player, Unit* target, uint32 spellId, float amount)
    {
        int32 points = std::max<int32>(1, int32(amount));
        player->CastCustomSpell(target, spellId, &points, nullptr, nullptr, true);
    }

    void HealPct(Player* player, float pct)
    {
        int32 amount = std::max<int32>(1, int32(player->CountPctFromMaxHealth(int32(pct * 100.0f)) / 100));
        player->CastCustomSpell(player, SPELL_BLOOD_RECLAMATION, &amount, nullptr, nullptr, true);
    }

    int32 PctOfHealth(Player* player, float pct)
    {
        return std::max<int32>(1, int32(float(player->GetMaxHealth()) * pct / 100.0f));
    }

    constexpr float SHIELD_POWER = 3.0f;        // rune_power.cpp's RUNE_SHIELD_POWER

    // An absorb of the Hero's for ms: amount, or (keepLarger) the larger of it and what is left of the last. What is
    // left is already raised by rune power (rune_power.cpp, RUNE_SHIELD_POWER), which the new one gets as it lands:
    // compared, and carried over, before it (else each refresh tripled what was left, and it grew without end).
    void Shield(Player* player, uint32 spellId, int32 amount, int32 ms, bool keepLarger)
    {
        if (keepLarger)
            if (AuraEffect* left = player->GetAuraEffect(spellId, EFFECT_0, player->GetGUID()))
                amount = std::max(amount, int32(float(left->GetAmount()) / SHIELD_POWER));
        player->RemoveAurasDueToSpell(spellId, player->GetGUID());
        player->CastCustomSpell(player, spellId, &amount, nullptr, nullptr, true);
        if (Aura* aura = player->GetAura(spellId, player->GetGUID()))
        {
            aura->SetMaxDuration(ms);
            aura->SetDuration(ms);
        }
    }

    // A timed aura of the Hero's on the unit (bp: its first effect's amount, 0 the spell's own).
    void Timed(Player* player, Unit* unit, uint32 spellId, int32 ms, int32 bp = 0)
    {
        unit->RemoveAurasDueToSpell(spellId, player->GetGUID());
        if (bp)
            player->CastCustomSpell(unit, spellId, &bp, nullptr, nullptr, true);
        else
            player->CastSpell(unit, spellId, true);
        if (Aura* aura = unit->GetAura(spellId, player->GetGUID()))
        {
            aura->SetMaxDuration(ms);
            aura->SetDuration(ms);
        }
    }

    // The Hero's damage done bonuses of the school (their strikes ignore their modifiers: these carry them).
    float SchoolMore(Player* player, SpellSchoolMask school)
    {
        return player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, school);
    }

    // Attack power for a strike of the school, with the school's damage done bonuses.
    float AttackPower(Player* player, SpellSchoolMask school)
    {
        return player->GetTotalAttackPowerValue(BASE_ATTACK) * SchoolMore(player, school);
    }

    // Spell power of the school, with its damage done bonuses.
    float SpellPower(Player* player, SpellSchoolMask school)
    {
        return float(player->SpellBaseDamageBonusDone(school)) * SchoolMore(player, school);
    }

    // Since a moment (game ms; 0 never): at least ms ago.
    bool Ready(uint32 at, uint32 ms)
    {
        return !at || Now() - at >= ms;
    }

    // The chain's aura (any rank) the caster put on the unit (nullptr none).
    Aura* RankAura(Unit* unit, uint32 firstRank, ObjectGuid caster)
    {
        for (SpellInfo const* rank = sSpellMgr->GetSpellInfo(firstRank); rank; rank = rank->GetNextRankSpell())
            if (Aura* aura = unit->GetAura(rank->Id, caster))
                return aura;
        return nullptr;
    }

    // The highest rank of the chain the Hero knows (0 none).
    uint32 KnownRank(Player* player, uint32 firstRank)
    {
        uint32 known = 0;
        for (SpellInfo const* rank = sSpellMgr->GetSpellInfo(firstRank); rank; rank = rank->GetNextRankSpell())
            if (player->HasSpell(rank->Id) || player->HasTalent(rank->Id, player->GetActiveSpec()))
                known = rank->Id;
        return known;
    }

    // ---- Red Communion ------------------------------------------------------------------------------------------

    float LinkRange(Player* player)
    {
        return Communion(player, MOD_LONG_VEINS) ? LONG_LINK_RANGE : LINK_RANGE;
    }

    // The Hero's live links (the dead, gone or expired dropped).
    std::vector<Unit*> LiveLinks(Player* player)
    {
        TankState& state = StateOf(player);
        std::vector<Unit*> links;
        state.Links.erase(std::remove_if(state.Links.begin(), state.Links.end(), [&](Link const& link)
        {
            Unit* unit = ObjectAccessor::GetUnit(*player, link.Guid);
            if (!unit || !unit->IsAlive() || !unit->IsInMap(player)
                || !unit->HasAura(SPELL_CRIMSON_LINK, player->GetGUID()))
                return true;
            links.push_back(unit);
            return false;
        }), state.Links.end());
        return links;
    }

    // The links within operating range, the one given left out.
    std::vector<Unit*> LinksInRange(Player* player, Unit* except)
    {
        std::vector<Unit*> near;
        float range = LinkRange(player);
        for (Unit* unit : LiveLinks(player))
            if (unit != except && player->IsWithinDistInMap(unit, range))
                near.push_back(unit);
        return near;
    }

    bool IsLinked(Player* player, Unit* unit)
    {
        return unit && unit->HasAura(SPELL_CRIMSON_LINK, player->GetGUID());
    }

    void LinkStrike(Player* player, Unit* link, uint32 spellId, float amount);

    // Blood Boil's targets: the selected one first, then the nearest; each linked (or refreshed) up to the cap, a
    // full set replacing its oldest link other than the selected enemy.
    void LinkTargets(Player* player, std::list<WorldObject*> const& targets)
    {
        TankState& state = StateOf(player);
        uint32 cap = Communion(player, MOD_BLOODBOUND_COURT) ? COURT_LINKS : LINKS;
        int32 ms = Communion(player, MOD_LONG_VEINS) ? LONG_LINK_MS : LINK_MS;
        ObjectGuid selected = player->GetTarget();
        std::vector<Unit*> order;
        for (WorldObject* object : targets)
            if (Unit* unit = object->ToUnit(); unit && unit->IsAlive())
                order.push_back(unit);
        std::stable_sort(order.begin(), order.end(), [&](Unit* a, Unit* b)
        {
            if ((a->GetGUID() == selected) != (b->GetGUID() == selected))
                return a->GetGUID() == selected;
            return player->GetExactDist(a) < player->GetExactDist(b);
        });
        LiveLinks(player);
        for (Unit* unit : order)
        {
            bool known = std::any_of(state.Links.begin(), state.Links.end(),
                [unit](Link const& link) { return link.Guid == unit->GetGUID(); });
            if (!known && state.Links.size() >= cap)
            {
                auto oldest = state.Links.end();
                for (auto itr = state.Links.begin(); itr != state.Links.end(); ++itr)
                    if (itr->Guid != selected && (oldest == state.Links.end() || itr->At < oldest->At))
                        oldest = itr;
                if (oldest == state.Links.end())
                    continue;
                if (Unit* old = ObjectAccessor::GetUnit(*player, oldest->Guid))
                    old->RemoveAurasDueToSpell(SPELL_CRIMSON_LINK, player->GetGUID());
                state.Links.erase(oldest);
            }
            Timed(player, unit, SPELL_CRIMSON_LINK, ms);
            if (!known)
                state.Links.push_back({ unit->GetGUID(), Now() });
        }
        // Crimson Tithe: 25% of attack power as Shadow to each it links, 3 Rage for each past the first (12 at most).
        if (Communion(player, MOD_CRIMSON_TITHE) && !order.empty())
        {
            float tithe = AttackPower(player, SPELL_SCHOOL_MASK_SHADOW) * TITHE_AP;
            for (Unit* unit : order)
                if (IsLinked(player, unit))
                    LinkStrike(player, unit, SPELL_CRIMSON_TITHE, tithe);
            int32 rage = std::min(TITHE_RAGE_MOST, TITHE_RAGE * int32(order.size() - 1));
            if (rage > 0)
                player->ModifyPower(POWER_RAGE, rage * 10);
        }
    }

    // Blood Chain: a link fallen, its time left (ms) to every unlinked enemy within 8 yards of the body.
    void BloodChain(Player* player, Unit* fallen, int32 ms)
    {
        if (!player->HasAura(SPELL_RUNE_RED_COMMUNION) || !Communion(player, MOD_BLOOD_CHAIN) || ms <= 0)
            return;
        TankState& state = StateOf(player);
        for (Unit* enemy : EnemiesNear(player, fallen, BLOOD_CHAIN_RANGE))
            if (enemy != fallen && !IsLinked(player, enemy))
            {
                Timed(player, enemy, SPELL_CRIMSON_LINK, ms);
                if (IsLinked(player, enemy))
                    state.Links.push_back({ enemy->GetGUID(), Now() });
            }
    }

    // Bloodburst: Sanguine Recall's absorb used up, 25% of attack power as Shadow to each link in range.
    void Bloodburst(Player* player)
    {
        if (!player->HasAura(SPELL_RUNE_RED_COMMUNION) || !Communion(player, MOD_BLOODBURST))
            return;
        float burst = AttackPower(player, SPELL_SCHOOL_MASK_SHADOW) * BLOODBURST_AP;
        for (Unit* link : LinksInRange(player, nullptr))
            LinkStrike(player, link, SPELL_BLOODBURST, burst);
    }

    // A rune strike on a link (Bloodbound Court: 12% more).
    void LinkStrike(Player* player, Unit* link, uint32 spellId, float amount)
    {
        Strike(player, link, spellId, amount * (Communion(player, MOD_BLOODBOUND_COURT) ? COURT_MORE : 1.0f));
    }

    // Arterial Echo on the victim: 35% of attack power over 4 sec, a refresh keeping what is unpaid (up to 200% of a
    // fresh one in all).
    void ArterialEcho(Player* player, Unit* victim)
    {
        float fresh = AttackPower(player, SPELL_SCHOOL_MASK_SHADOW) * ARTERIAL_AP
            * (Communion(player, MOD_BLOODBOUND_COURT) ? COURT_MORE : 1.0f);
        float unpaid = 0.0f;
        if (AuraEffect* dot = victim->GetAuraEffect(SPELL_ARTERIAL_ECHO, EFFECT_0, player->GetGUID()))
        {
            int32 left = dot->GetTotalTicks() - int32(dot->GetTickNumber());
            unpaid = float(std::max(0, left)) * float(dot->GetAmount());
        }
        float total = std::min(fresh + unpaid, fresh * ARTERIAL_CARRY_CAP);
        Timed(player, victim, SPELL_ARTERIAL_ECHO, ARTERIAL_MS, std::max(1, int32(total / ARTERIAL_TICKS)));
    }

    // Blood Strike's Crimson Strike on its linked victim, then the pulse (once every 2 sec): 30% of attack power to
    // each other link in range (Pulse Ward: an absorb for those it hit). The healing is the leech's (Leech).
    void Reclaim(Player* player, Unit* victim)
    {
        TankState& state = StateOf(player);
        LinkStrike(player, victim, SPELL_CRIMSON_STRIKE, AttackPower(player, SPELL_SCHOOL_MASK_SHADOW)
            * (Communion(player, MOD_LONG_VEINS) ? LONG_VEINS_STRIKE_AP : CRIMSON_STRIKE_AP));
        if (Now() - state.LastReclaim < RECLAIM_EVERY_MS)
            return;
        state.LastReclaim = Now();
        std::vector<Unit*> others = LinksInRange(player, victim);
        float pulse = AttackPower(player, SPELL_SCHOOL_MASK_SHADOW) * PULSE_AP;
        for (Unit* other : others)
        {
            LinkStrike(player, other, SPELL_COMMUNION_PULSE, pulse);
            if (Communion(player, MOD_SHARED_WEAKNESS))
                Timed(player, other, SPELL_SHARED_WEAKNESS, WEAKNESS_MS);
        }
        if (Communion(player, MOD_PULSE_WARD) && !others.empty() && Ready(state.PulseWardAt, PULSE_WARD_EVERY_MS))
        {
            state.PulseWardAt = Now();
            float pct = std::min(PULSE_WARD_CAP_PCT, PULSE_WARD_PCT * float(others.size()));
            Shield(player, SPELL_PULSE_WARD, PctOfHealth(player, pct), PULSE_WARD_MS, false);
        }
    }

    // An original Blood Strike hit on a linked enemy: Arterial Echo; the link renewed to its full time (2 sec apart);
    // the reclamation.
    void BloodStrike(Player* player, Unit* victim)
    {
        if (!player->HasAura(SPELL_RUNE_RED_COMMUNION) || !IsLinked(player, victim))
            return;
        if (Communion(player, MOD_ARTERIAL_ECHO))
            ArterialEcho(player, victim);
        TankState& state = StateOf(player);
        if (Ready(state.LinkRenewAt, LINK_RENEW_EVERY_MS))
        {
            state.LinkRenewAt = Now();
            Timed(player, victim, SPELL_CRIMSON_LINK, Communion(player, MOD_LONG_VEINS) ? LONG_LINK_MS : LINK_MS);
        }
        Reclaim(player, victim);
    }

    // Sanguine Recall: each link in range struck (Crimson Bulwark: each weakened), the absorb; Blood for Blood's
    // heal.
    void SanguineRecall(Player* player)
    {
        std::vector<Unit*> links = LinksInRange(player, nullptr);
        if (links.empty())
            return;
        bool blood = Communion(player, MOD_BLOOD_FOR_BLOOD);
        float damage = AttackPower(player, SPELL_SCHOOL_MASK_SHADOW) * (blood ? BLOOD_FOR_BLOOD_AP : RECALL_AP);
        bool bulwark = Communion(player, MOD_CRIMSON_BULWARK);
        for (Unit* link : links)
        {
            LinkStrike(player, link, SPELL_RECALL_STRIKE, damage);
            if (bulwark && link->IsAlive())
                Timed(player, link, SPELL_CRIMSON_BULWARK, BULWARK_MS);
        }
        bool throne = Communion(player, MOD_COAGULATED_THRONE);
        float pct = std::min((throne ? THRONE_ABSORB : RECALL_ABSORB) + RECALL_PER_LINK * float(links.size() - 1),
            throne ? THRONE_CAP : RECALL_CAP);
        Shield(player, SPELL_SANGUINE_WARD, PctOfHealth(player, pct), RECALL_MS, false);
        if (blood)
            HealPct(player, BLOOD_FOR_BLOOD_HEAL);
        if (Communion(player, MOD_RAPID_RECALL))
            player->ModifySpellCooldown(SPELL_SANGUINE_RECALL, -RAPID_RECALL_MS);
    }

    // Damage the Hero dealt to one of their links: gathered for Blood Reclamation.
    void LeechDamage(Player* player, Unit* victim, uint32 damage)
    {
        if (damage && IsLinked(player, victim))
            StateOf(player).Leech += float(damage);
    }

    // Blood Reclamation, once a second: 7.5% of what was gathered (Crimson Feast 9%), at most 3% of maximum health
    // (before rune power); what the cap held back waits, one second's worth at most. Overflowing Veins: what it heals
    // past maximum health (rune power's healing counted) an absorb for 6 sec, what is left added, 6% at most.
    void LeechTick(Player* player, uint32 diff)
    {
        TankState& state = StateOf(player);
        if ((state.LeechTimer += diff) < LEECH_EVERY_MS)
            return;
        state.LeechTimer = 0;
        if (state.Leech <= 0.0f)
            return;
        if (!player->HasAura(SPELL_RUNE_RED_COMMUNION) || !player->IsAlive())
        {
            state.Leech = 0.0f;
            return;
        }
        float share = (Communion(player, MOD_CRIMSON_FEAST) ? FEAST_LEECH_PCT : LEECH_PCT) / 100.0f;
        float most = float(player->GetMaxHealth()) * LEECH_MOST_PCT / 100.0f;
        float heal = std::min(state.Leech * share, most);
        state.Leech = std::min(state.Leech - heal / share, most / share);
        if (heal >= 1.0f && player->IsInCombat())
        {
            float missing = float(player->GetMaxHealth() - player->GetHealth());
            int32 amount = int32(heal);
            player->CastCustomSpell(player, SPELL_BLOOD_RECLAMATION, &amount, nullptr, nullptr, true);
            float over = heal * HEAL_POWER - missing;
            if (Communion(player, MOD_OVERFLOWING_VEINS) && over >= 1.0f)
            {
                // Before rune power (it triples the absorb as it lands), what is left carried over (as Shield's).
                int32 ward = int32(over / SHIELD_POWER);
                if (AuraEffect* left = player->GetAuraEffect(SPELL_OVERFLOWING_VEINS, EFFECT_0, player->GetGUID()))
                    ward += int32(float(left->GetAmount()) / SHIELD_POWER);
                Shield(player, SPELL_OVERFLOWING_VEINS, std::min(ward, PctOfHealth(player, OVERFLOW_CAP_PCT)),
                    OVERFLOW_MS, false);
            }
        }
    }

    // ---- Primal Worldwarden -------------------------------------------------------------------------------------

    Creature* Totem(Player* player)
    {
        TankState& state = StateOf(player);
        if (!state.Totem)
            return nullptr;
        Creature* totem = ObjectAccessor::GetCreature(*player, state.Totem);
        if (!totem || !totem->IsAlive() || !totem->IsInMap(player))
        {
            state.Totem.Clear();
            return nullptr;
        }
        return totem;
    }

    void DismissTotem(Player* player)
    {
        if (Creature* totem = Totem(player))
            if (TempSummon* summon = totem->ToTempSummon())
                summon->UnSummon();
        TankState& state = StateOf(player);
        state.Totem.Clear();
        state.MagmaTicks = 0;
        player->RemoveAurasDueToSpell(SPELL_WORLDGUARD);
    }

    Position BehindHero(Player* player)
    {
        Position at = player->GetPosition();
        float angle = player->GetOrientation() + float(M_PI);
        at.m_positionX += std::cos(angle) * TOTEM_FOLLOW;
        at.m_positionY += std::sin(angle) * TOTEM_FOLLOW;
        player->UpdateGroundPositionZ(at.m_positionX, at.m_positionY, at.m_positionZ);
        return at;
    }

    void Follow(Player* player, Creature* totem)
    {
        totem->GetMotionMaster()->Clear();
        totem->GetMotionMaster()->MoveFollow(player, TOTEM_FOLLOW, float(M_PI));
    }

    void SummonTotem(Player* player)
    {
        DismissTotem(player);
        TempSummon* totem = player->GetMap()->SummonCreature(NPC_WORLDHEART_TOTEM, BehindHero(player), nullptr,
            TOTEM_MS, player);
        if (!totem)
            return;
        totem->SetFaction(player->GetFaction());
        totem->SetReactState(REACT_PASSIVE);
        totem->SetUnitFlag(UNIT_FLAG_NOT_SELECTABLE | UNIT_FLAG_NON_ATTACKABLE);
        totem->SetSpeed(MOVE_RUN, player->GetSpeedRate(MOVE_RUN) * 1.2f);
        Follow(player, totem);
        TankState& state = StateOf(player);
        state.Totem = totem->GetGUID();
        state.AnchorUntil = 0;
    }

    void Command(Player* player, uint8 command, float share, bool echo);

    // Echoing Totem: Place Worldheart, the last command (10 sec remembered) again at half where the totem lands
    // (8 sec apart).
    void EchoingTotem(Player* player)
    {
        TankState& state = StateOf(player);
        if (!Worldwarden(player, MOD_ECHOING_TOTEM) || !state.Command || Now() - state.CommandAt > COMMAND_MEMORY_MS
            || !Ready(state.EchoingTotemAt, ECHOING_TOTEM_EVERY_MS))
            return;
        state.EchoingTotemAt = Now();
        Command(player, state.Command, ECHOING_TOTEM_SHARE, true);
    }

    void PlaceTotem(Player* player)
    {
        Creature* totem = Totem(player);
        if (!totem)
        {
            ChatHandler(player->GetSession()).SendSysMessage("Your Worldheart Totem is not out.");
            return;
        }
        Unit* target = player->GetSelectedUnit();
        Position at = target && target != player && player->IsWithinDistInMap(target, PLACE_RANGE)
            && player->IsWithinLOSInMap(target) ? target->GetPosition() : player->GetPosition();
        totem->GetMotionMaster()->Clear();
        totem->NearTeleportTo(at.GetPositionX(), at.GetPositionY(), at.GetPositionZ(), totem->GetOrientation());
        totem->GetMotionMaster()->MoveIdle();
        StateOf(player).AnchorUntil = Now() + ANCHOR_MS;
        if (Worldwarden(player, MOD_STRIDING_HEART))
        {
            player->ModifySpellCooldown(SPELL_PLACE_WORLDHEART, -STRIDING_PLACE_MS);
            Timed(player, player, SPELL_STRIDING_HEART, 3000);
        }
        EchoingTotem(player);
    }

    // A command at the totem: Earth (1), Flame (2) or Frost (3), at share (1 the Shock's own, 0.6 an echo's). A
    // Shock's own: Worldguard Surge's 20% more, Rippling Commands' 25% (another Shock within 6 sec of the last).
    void Command(Player* player, uint8 command, float share, bool echo)
    {
        Creature* totem = Totem(player);
        if (!totem)
            return;
        TankState& surge = StateOf(player);
        if (!echo && surge.SurgeUntil && Now() < surge.SurgeUntil)
        {
            surge.SurgeUntil = 0;
            share *= SURGE_MORE;                        // Worldguard Surge
        }
        if (!echo && Worldwarden(player, MOD_RIPPLING_COMMANDS) && surge.Command && surge.Command != command
            && Now() - surge.CommandAt <= RIPPLING_WINDOW_MS)
            share *= RIPPLING_MORE;
        bool wide = Worldwarden(player, MOD_WIDE_COMMUNION);
        float radius = wide ? WIDE_RADIUS : COMMAND_RADIUS;
        uint32 cap = wide ? WIDE_TARGETS : COMMAND_TARGETS;
        switch (command)
        {
            case 1:
            {
                bool earthen = Worldwarden(player, MOD_EARTHEN_COMMAND);
                float pct = (earthen ? EARTHEN_ABSORB : EARTH_ABSORB) * share;
                Shield(player, SPELL_EARTHEN_COMMAND, PctOfHealth(player, pct), COMMAND_MS, true);
                break;
            }
            case 2:
            {
                bool dominion = Worldwarden(player, MOD_FLAME_DOMINION);
                float damage = AttackPower(player, SPELL_SCHOOL_MASK_FIRE) * (dominion ? DOMINION_AP : FLAME_AP)
                    * share;
                std::vector<Unit*> enemies = EnemiesNear(player, totem, radius);
                if (enemies.size() > cap)
                    enemies.resize(cap);
                for (Unit* enemy : enemies)
                    Strike(player, enemy, SPELL_FLAME_COMMAND, damage);
                // Flame Dominion: 2% of maximum health and 0.5% for each enemy burned (its echo 60% of it).
                if (dominion && !enemies.empty())
                    HealPct(player, (DOMINION_HEAL_PCT + DOMINION_PER_ENEMY * float(enemies.size())) * share);
                break;
            }
            case 3:
            {
                bool winter = Worldwarden(player, MOD_WINTER_COMMAND);
                float slow = (winter ? WINTER_SLOW : FROST_SLOW) * share;
                std::vector<Unit*> enemies = EnemiesNear(player, totem, wide ? WIDE_RADIUS : FROST_RADIUS);
                if (enemies.size() > FROST_TARGETS)
                    enemies.resize(FROST_TARGETS);
                float more = std::min(wide ? WIDE_MOST : FROST_MOST,
                    (wide ? WIDE_PER_ENEMY : FROST_PER_ENEMY) * float(enemies.size()));
                float reduction = ((winter ? WINTER_REDUCTION : FROST_REDUCTION) + more) * share;
                TankState& state = StateOf(player);
                for (Unit* enemy : enemies)
                {
                    // The stronger slow and reduction of the original and the echo, never both.
                    int32 bp = -int32(slow);
                    if (AuraEffect* have = enemy->GetAuraEffect(SPELL_FROST_COMMAND, EFFECT_0, player->GetGUID()))
                        bp = std::min(bp, have->GetAmount());
                    Timed(player, enemy, SPELL_FROST_COMMAND, FROST_HOLD_MS, bp);
                    FrostHold& hold = state.Frost[enemy->GetGUID()];
                    if (hold.Until < Now() || hold.Pct < reduction)
                        hold.Pct = reduction;
                    hold.Until = Now() + FROST_HOLD_MS;
                }
                break;
            }
            default:
                return;
        }
        if (!echo)
        {
            TankState& state = StateOf(player);
            state.Command = command;
            state.CommandAt = Now();
        }
    }

    // The last command again at 60% (stormstrike: Totemic Surge's 80% with the totem within 8 yards).
    void Echo(Player* player, bool stormstrike)
    {
        TankState& state = StateOf(player);
        uint32 every = Worldwarden(player, MOD_RESONANT_STRIKES) ? RESONANT_EVERY_MS : ECHO_EVERY_MS;
        if (!state.Command || Now() - state.CommandAt > COMMAND_MEMORY_MS || Now() - state.LastEcho < every)
            return;
        state.LastEcho = Now();
        Creature* totem = Totem(player);
        bool surge = stormstrike && totem && Worldwarden(player, MOD_TOTEMIC_SURGE)
            && player->GetExactDist(totem) <= TOTEMIC_SURGE_REACH;
        Command(player, state.Command, surge ? TOTEMIC_SURGE_SHARE : ECHO_SHARE, true);
    }

    // Lava Lash with the totem out: the magma line (replacing the last) and Stoneblood Lash's heal; Resonant
    // Strikes, the last command's echo too (Stormstrike's alone, 8 sec apart, never needed its 4 sec).
    void LavaLash(Player* player)
    {
        TankState& state = StateOf(player);
        if (Worldwarden(player, MOD_RESONANT_STRIKES))
            Echo(player, false);
        if (Worldwarden(player, MOD_STONEBLOOD_LASH) && Now() - state.LastStoneblood >= STONEBLOOD_EVERY_MS)
        {
            state.LastStoneblood = Now();
            HealPct(player, STONEBLOOD_PCT);
        }
        Creature* totem = Totem(player);
        if (!totem || player->GetExactDist(totem) > MAGMA_RANGE)
            return;
        bool molten = Worldwarden(player, MOD_MOLTEN_CAUSEWAY);
        state.MagmaFrom = player->GetPosition();
        state.MagmaTo = totem->GetPosition();
        state.MagmaTicks = MAGMA_TICKS;
        state.MagmaTimer = 0;
        state.MagmaShare = molten ? MOLTEN_AP : MAGMA_AP;
        state.MagmaHalfWidth = molten ? MOLTEN_HALF_WIDTH : MAGMA_HALF_WIDTH;
        float length = state.MagmaFrom.GetExactDist2d(state.MagmaTo);
        uint32 steps = std::max<uint32>(1, uint32(length / MAGMA_DECAL_STEP));
        for (uint32 i = 0; i <= steps; ++i)
        {
            float t = float(i) / float(steps);
            Position const& from = state.MagmaFrom;
            Position const& to = state.MagmaTo;
            float x = from.GetPositionX() + (to.GetPositionX() - from.GetPositionX()) * t;
            float y = from.GetPositionY() + (to.GetPositionY() - from.GetPositionY()) * t;
            float z = state.MagmaFrom.GetPositionZ();
            player->UpdateGroundPositionZ(x, y, z);
            player->CastSpell(x, y, z, SPELL_MAGMA_GROUND, true);
        }
    }

    float SegmentDistance(Position const& p, Position const& a, Position const& b)
    {
        float dx = b.GetPositionX() - a.GetPositionX(), dy = b.GetPositionY() - a.GetPositionY();
        float length = dx * dx + dy * dy;
        float t = length > 0.0f ? std::clamp(((p.GetPositionX() - a.GetPositionX()) * dx
            + (p.GetPositionY() - a.GetPositionY()) * dy) / length, 0.0f, 1.0f) : 0.0f;
        float x = a.GetPositionX() + dx * t, y = a.GetPositionY() + dy * t;
        return std::hypot(p.GetPositionX() - x, p.GetPositionY() - y);
    }

    void MagmaTick(Player* player)
    {
        TankState& state = StateOf(player);
        --state.MagmaTicks;
        float reach = state.MagmaFrom.GetExactDist2d(state.MagmaTo) / 2.0f + state.MagmaHalfWidth;
        float damage = AttackPower(player, SPELL_SCHOOL_MASK_FIRE) * state.MagmaShare;
        uint32 hit = 0;
        for (Unit* enemy : EnemiesNear(player, player, reach + player->GetExactDist2d(state.MagmaFrom)
            + state.MagmaFrom.GetExactDist2d(state.MagmaTo)))
        {
            if (hit >= MAGMA_TARGETS)
                break;
            if (SegmentDistance(enemy->GetPosition(), state.MagmaFrom, state.MagmaTo) > state.MagmaHalfWidth)
                continue;
            Strike(player, enemy, SPELL_MAGMA_STRIKE, damage);
            ++hit;
        }
        // Emberline Ward: a tick that hit, an absorb for 4 sec, what is left added (before rune power), 2% at most.
        if (hit && Worldwarden(player, MOD_EMBERLINE_WARD) && player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN))
        {
            int32 ward = PctOfHealth(player, EMBERLINE_PCT);
            if (AuraEffect* left = player->GetAuraEffect(SPELL_EMBERLINE_WARD, EFFECT_0, player->GetGUID()))
                ward += int32(float(left->GetAmount()) / SHIELD_POWER);
            Shield(player, SPELL_EMBERLINE_WARD, std::min(ward, PctOfHealth(player, EMBERLINE_CAP_PCT)),
                PRIMAL_WARD_MS, false);
        }
    }

    // Every update: the totem's leash and anchor, Worldguard by the shield, the magma line's ticks.
    void HeartstoneWard(Player* player, Creature* totem);
    bool Bound(Player* player);

    void WorldwardenTick(Player* player, uint32 diff)
    {
        TankState& state = StateOf(player);
        Creature* totem = Totem(player);
        bool guard = totem && player->GetShield(true) && player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN);
        if (guard)
        {
            int32 pct = -int32(Worldwarden(player, MOD_DEEPSTONE_HEART) ? DEEPSTONE_PCT : WORLDGUARD_PCT);
            AuraEffect* have = player->GetAuraEffect(SPELL_WORLDGUARD, EFFECT_1);
            if (!have || have->GetAmount() != pct)
            {
                player->RemoveAurasDueToSpell(SPELL_WORLDGUARD);
                int32 threat = int32(WORLDGUARD_THREAT);
                player->CastCustomSpell(player, SPELL_WORLDGUARD, &threat, &pct, nullptr, true);
            }
        }
        else if (player->HasAura(SPELL_WORLDGUARD))
            player->RemoveAurasDueToSpell(SPELL_WORLDGUARD);
        if (totem)
        {
            state.FollowTimer += diff;
            if (state.FollowTimer >= 1000)
            {
                state.FollowTimer = 0;
                if (state.AnchorUntil && Now() >= state.AnchorUntil)
                {
                    state.AnchorUntil = 0;
                    Follow(player, totem);
                }
                else if (!state.AnchorUntil && player->GetExactDist(totem) > TOTEM_LEASH)
                {
                    Position at = BehindHero(player);
                    totem->NearTeleportTo(at.GetPositionX(), at.GetPositionY(), at.GetPositionZ(),
                        player->GetOrientation());
                    Follow(player, totem);
                }
            }
        }
        if (totem && player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN))
            HeartstoneWard(player, totem);
        if (state.MagmaTicks)
        {
            state.MagmaTimer += diff;
            if (state.MagmaTimer >= 1000)
            {
                state.MagmaTimer = 0;
                MagmaTick(player);
            }
        }
    }

    // Heartstone Ward: within 8 yards of the placed totem with Worldguard, a 2% absorb for 4 sec (8 sec apart).
    void HeartstoneWard(Player* player, Creature* totem)
    {
        TankState& state = StateOf(player);
        if (!Worldwarden(player, MOD_HEARTSTONE_WARD) || !state.AnchorUntil || !player->HasAura(SPELL_WORLDGUARD)
            || player->GetExactDist(totem) > HEARTSTONE_REACH || !Ready(state.HeartstoneAt, HEARTSTONE_EVERY_MS))
            return;
        state.HeartstoneAt = Now();
        Shield(player, SPELL_HEARTSTONE_WARD, PctOfHealth(player, HEARTSTONE_PCT), PRIMAL_WARD_MS, false);
    }

    // Worldguard Surge: a hit of more than 10% of maximum health with Worldguard, the next command within 6 sec 20%
    // stronger (8 sec apart).
    void WorldguardSurge(Player* player, uint32 damage)
    {
        TankState& state = StateOf(player);
        if (!player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN) || !Worldwarden(player, MOD_WORLDGUARD_SURGE)
            || !player->HasAura(SPELL_WORLDGUARD) || float(damage) <= float(player->GetMaxHealth()) * SURGE_HIT_PCT
            / 100.0f || !Ready(state.SurgeAt, SURGE_EVERY_MS))
            return;
        state.SurgeAt = Now();
        state.SurgeUntil = Now() + SURGE_WINDOW_MS;
    }

    // ---- Black Covenant -----------------------------------------------------------------------------------------

    bool Bound(Player* player)
    {
        return player->HasAura(SPELL_COVENANT_ARMOR);
    }

    // Blood Boil's buttons become Red Communion's Blood Boil (Rage, not a rune: the client checks the rune itself),
    // or back to the rank the Hero knows.
    void SwapBoil(Player* player, bool communion)
    {
        uint32 known = KnownRank(player, SPELL_BLOOD_BOIL);
        bool swapped = false;
        for (uint8 button = 0; button < MAX_ACTION_BUTTONS; ++button)
        {
            ActionButton const* action = player->GetActionButton(button);
            if (!action || action->GetType() != ACTION_BUTTON_SPELL)
                continue;
            uint32 spellId = action->GetAction();
            if (communion && FirstRank(spellId) == SPELL_BLOOD_BOIL)
                player->addActionButton(button, SPELL_COMMUNION_BOIL, ACTION_BUTTON_SPELL);
            else if (!communion && spellId == SPELL_COMMUNION_BOIL && known)
                player->addActionButton(button, known, ACTION_BUTTON_SPELL);
            else
                continue;
            swapped = true;
        }
        if (swapped)
            player->SendActionButtons(1);
    }

    // Searing Pain's and Drain Life's buttons become Covenant Lash's and Soul Siphon's (bound; Soul Siphon only for
    // a Hero who knows Drain Life), or back.
    void SwapButtons(Player* player, bool bound)
    {
        uint32 searing = KnownRank(player, SPELL_SEARING_PAIN), drain = KnownRank(player, SPELL_DRAIN_LIFE);
        bool swapped = false;
        for (uint8 button = 0; button < MAX_ACTION_BUTTONS; ++button)
        {
            ActionButton const* action = player->GetActionButton(button);
            if (!action || action->GetType() != ACTION_BUTTON_SPELL)
                continue;
            uint32 spellId = action->GetAction();
            uint32 to = 0;
            if (bound && FirstRank(spellId) == SPELL_SEARING_PAIN)
                to = SPELL_COVENANT_LASH;
            else if (bound && FirstRank(spellId) == SPELL_DRAIN_LIFE && player->HasSpell(SPELL_SOUL_SIPHON))
                to = SPELL_SOUL_SIPHON;
            else if (!bound && spellId == SPELL_COVENANT_LASH)
                to = searing;
            else if (!bound && spellId == SPELL_SOUL_SIPHON)
                to = drain;
            if (to)
            {
                player->addActionButton(button, to, ACTION_BUTTON_SPELL);
                swapped = true;
            }
        }
        if (swapped)
            player->SendActionButtons(1);
    }

    // Health kept at the same share across a change of maximum health.
    template <typename F>
    void KeepHealthShare(Player* player, F change)
    {
        float share = player->GetHealthPct();
        change();
        player->SetHealth(std::max<uint32>(1, player->CountPctFromMaxHealth(int32(share))));
    }

    // The pact: its threat, Nether Insulation's magic reduction and its own armor (by the Hero's level).
    void Pact(Player* player)
    {
        player->RemoveAurasDueToSpell(SPELL_COVENANT_PACT);
        int32 threat = PACT_THREAT;
        int32 magic = Covenant(player, MOD_NETHER_INSULATION) ? -INSULATION_PCT : 0;
        int32 level = int32(std::min<uint32>(player->GetLevel(), VOIDFORGED_LEVEL));
        int32 armor = VOIDFORGED_ARMOR * level / int32(VOIDFORGED_LEVEL);
        player->CastCustomSpell(player, SPELL_COVENANT_PACT, &threat, &magic, &armor, true);
    }

    // Covenant Armor's flat armor: 50% of the Hero's armor before percentages (without its own and the pact's),
    // divided by the percentage the core multiplies flat armor by, so it lands as exactly that much.
    void CovenantArmor(Player* player)
    {
        AuraEffect* effect = player->GetAuraEffect(SPELL_COVENANT_ARMOR, EFFECT_0, player->GetGUID());
        float total = player->GetPctModifierValue(UNIT_MOD_ARMOR, TOTAL_PCT);
        if (!effect || total <= 0.0f)
            return;
        float ours = float(effect->GetAmount());
        if (AuraEffect const* plate = player->GetAuraEffect(SPELL_COVENANT_PACT, EFFECT_2, player->GetGUID()))
            ours += float(plate->GetAmount());
        if (AuraEffect const* ablative = player->GetAuraEffect(SPELL_ABLATIVE_VOID, EFFECT_0, player->GetGUID()))
            ours += float(ablative->GetAmount());       // Ablative Void's stacks: no share of the 50%
        float base = player->GetFlatModifierValue(UNIT_MOD_ARMOR, BASE_VALUE) + player->GetStat(STAT_AGILITY) * 2.0f
            + player->GetFlatModifierValue(UNIT_MOD_ARMOR, TOTAL_VALUE) - ours;
        int32 amount = std::max<int32>(0, int32(base * ARMOR_SHARE / total));
        if (std::abs(amount - effect->GetAmount()) > 1)
            effect->ChangeAmount(amount);
    }

    void Unbind(Player* player)
    {
        KeepHealthShare(player, [player]()
        {
            player->RemoveAurasDueToSpell(SPELL_COVENANT_ARMOR);
            player->RemoveAurasDueToSpell(SPELL_COVENANT_PACT);
        });
        SwapButtons(player, false);
        for (uint32 spellId : { SPELL_COVENANT_LASH, SPELL_SOUL_SIPHON })
            if (player->HasSpell(spellId))
                player->removeSpell(spellId, SPEC_MASK_ALL, false);
        StateOf(player).Bound = false;
    }

    void Bind(Player* player)
    {
        if (Bound(player))
        {
            Unbind(player);
            return;
        }
        // A major tank form (Bear, Dire Bear, Metamorphosis) and the armor never go together; a stance is no form.
        ShapeshiftForm form = player->GetShapeshiftForm();
        if (form == FORM_BEAR || form == FORM_DIREBEAR || form == FORM_METAMORPHOSIS)
        {
            ChatHandler(player->GetSession()).SendSysMessage("Covenant Armor cannot be worn with another form.");
            return;
        }
        // The Voidwalker comes from the void into the armor; a pet already out (the Hero's Voidwalker or another)
        // is dismissed.
        if (Pet* pet = player->GetPet())
            player->RemovePet(pet, PET_SAVE_NOT_IN_SLOT);
        KeepHealthShare(player, [player]()
        {
            int32 armor = 0;
            player->CastCustomSpell(player, SPELL_COVENANT_ARMOR, &armor, nullptr, nullptr, true);
            Pact(player);
            CovenantArmor(player);
        });
        if (!player->HasSpell(SPELL_COVENANT_LASH))
            player->learnSpell(SPELL_COVENANT_LASH);
        if (KnownRank(player, SPELL_DRAIN_LIFE) && !player->HasSpell(SPELL_SOUL_SIPHON))
            player->learnSpell(SPELL_SOUL_SIPHON);
        SwapButtons(player, true);
        StateOf(player).Bound = true;
    }

    // Covenant Lash's hit: 80% of spell power as Shadowflame with 100% more threat (on top of the pact's), its victim
    // scarred (6% less damage to the Hero for 8 sec); during Intercession its cleave; Hungry Covenant's mana and heal;
    // Hollow Hunger on a Hollowed victim; Petitioner's Lash.
    void Lash(Player* player, Unit* victim)
    {
        if (!Bound(player))
            return;
        bool hollowed = victim->HasAura(SPELL_HOLLOWED, player->GetGUID());
        float damage = SpellPower(player, SpellSchoolMask(SPELL_SCHOOL_MASK_SHADOW | SPELL_SCHOOL_MASK_FIRE))
            * LASH_SP;
        auto hit = [&](Unit* enemy, float amount)
        {
            Strike(player, enemy, SPELL_LASH_STRIKE, amount);
            if (enemy->IsAlive() && enemy->CanHaveThreatList())
                enemy->GetThreatMgr().AddThreat(player, amount);
        };
        hit(victim, damage);
        if (victim->IsAlive())
            Timed(player, victim, SPELL_COVENANT_SCAR, SCAR_MS);
        if (player->HasAura(SPELL_INTERCESSION))
        {
            bool rebuke = Covenant(player, MOD_LEGIONS_REBUKE);
            uint32 cap = rebuke ? REBUKE_TARGETS : LASH_CLEAVE_TARGETS;
            std::vector<Unit*> enemies = EnemiesNear(player, victim, LASH_CLEAVE_RANGE);
            enemies.erase(std::remove(enemies.begin(), enemies.end(), victim), enemies.end());
            if (enemies.size() > cap)
                enemies.resize(cap);
            for (Unit* enemy : enemies)
                hit(enemy, damage * (rebuke ? REBUKE_CLEAVE : LASH_CLEAVE));
        }
        TankState& state = StateOf(player);
        if (Covenant(player, MOD_HUNGRY_COVENANT) && Now() - state.LastHungry >= HUNGRY_EVERY_MS)
        {
            state.LastHungry = Now();
            player->ModifyPower(POWER_MANA, int32(float(player->GetCreateMana()) * HUNGRY_MANA_PCT / 100.0f));
            int32 heal = PctOfHealth(player, HUNGRY_HEAL_PCT);
            player->CastCustomSpell(player, SPELL_SIPHON_HEAL, &heal, nullptr, nullptr, true);
        }
        if (hollowed && Covenant(player, MOD_HOLLOW_HUNGER) && Ready(state.HollowHungerAt, HOLLOW_HUNGER_EVERY_MS))
        {
            state.HollowHungerAt = Now();
            player->ModifySpellCooldown(SPELL_SOUL_SIPHON, -HOLLOW_HUNGER_MS);
            int32 heal = PctOfHealth(player, HOLLOW_HUNGER_HEAL);
            player->CastCustomSpell(player, SPELL_SIPHON_HEAL, &heal, nullptr, nullptr, true);
        }
        if (Covenant(player, MOD_PETITIONERS_LASH))
        {
            if (player->HasAura(SPELL_INTERCESSION))
                Shield(player, SPELL_PETITIONERS_LASH, PctOfHealth(player, PETITIONERS_PCT), PETITIONERS_WARD_MS,
                    false);
            else if (Ready(state.PetitionersAt, PETITIONERS_EVERY_MS))
            {
                state.PetitionersAt = Now();
                player->ModifySpellCooldown(SPELL_DARK_INTERCESSION, -PETITIONERS_MS);
            }
        }
    }

    // A Soul Siphon tick (its number, from 1) on its victim: damage, and (it dealt damage) the heal; its Extended
    // Options. Beyond 20 yards (and some leeway) without Unfettered Drain, the channel ends (the spell's own range is
    // 30 for it).
    void SiphonTick(Player* player, Unit* victim, uint32 tick)
    {
        if (!Covenant(player, MOD_UNFETTERED_DRAIN) && !player->IsWithinDistInMap(victim, SIPHON_RANGE + SIPHON_LEEWAY))
        {
            player->InterruptNonMeleeSpells(false);
            return;
        }
        if (!victim->IsAlive() || victim->IsImmunedToDamage(SPELL_SCHOOL_MASK_SHADOW))
            return;
        float damage = SpellPower(player, SPELL_SCHOOL_MASK_SHADOW) * SIPHON_SP;
        float healPct = Covenant(player, MOD_DEEP_EXTRACTION) ? DEEP_HEAL : SIPHON_HEAL;
        // Deepening Drain: each second 15% more than the last, and 0.25% more healed than the last.
        if (Covenant(player, MOD_DEEPENING_DRAIN) && tick > 1)
        {
            damage *= std::pow(DEEPENING_MORE, float(tick - 1));
            healPct += DEEPENING_HEAL * float(tick - 1);
        }
        Strike(player, victim, SPELL_SIPHON_STRIKE, damage);
        if (victim->IsAlive())
            Timed(player, victim, SPELL_HOLLOWED, HOLLOW_MS);
        int32 heal = PctOfHealth(player, healPct);
        player->CastCustomSpell(player, SPELL_SIPHON_HEAL, &heal, nullptr, nullptr, true);
        if (Covenant(player, MOD_SIPHONING_WARD))
        {
            // What is left, carried over before rune power (as Shield's keepLarger), the cap on the fresh amount.
            int32 ward = PctOfHealth(player, SIPHON_WARD_PCT);
            if (AuraEffect* left = player->GetAuraEffect(SPELL_SIPHONING_WARD, EFFECT_0, player->GetGUID()))
                ward += int32(float(left->GetAmount()) / SHIELD_POWER);
            Shield(player, SPELL_SIPHONING_WARD, std::min(ward, PctOfHealth(player, SIPHON_WARD_CAP)), SIPHON_WARD_MS,
                false);
        }
    }

    void Intercession(Player* player)
    {
        int32 pct = -(Covenant(player, MOD_GUARDIAN_MANIFEST) ? MANIFEST_PCT : INTERCESSION_PCT);
        Timed(player, player, SPELL_INTERCESSION, INTERCESSION_MS, pct);
        if (Covenant(player, MOD_FREQUENT_PETITION))
        {
            player->ModifySpellCooldown(SPELL_DARK_INTERCESSION, -PETITION_CUT_MS);
            HealPct(player, PETITION_HEAL);
        }
    }

    // Void Shell: bound, a hit that leaves the Hero below 50% health, a 5% absorb for 6 sec (45 sec apart).
    void VoidShell(Player* player, uint32 damage)
    {
        TankState& state = StateOf(player);
        if (!player->HasAura(SPELL_RUNE_BLACK_COVENANT) || !Bound(player) || !Covenant(player, MOD_VOID_SHELL)
            || !player->IsAlive() || damage >= player->GetHealth()
            || float(player->GetHealth() - damage) >= float(player->GetMaxHealth()) * VOID_SHELL_BELOW_PCT / 100.0f
            || !Ready(state.VoidShellAt, VOID_SHELL_EVERY_MS))
            return;
        state.VoidShellAt = Now();
        Shield(player, SPELL_VOID_SHELL, PctOfHealth(player, VOID_SHELL_PCT), VOID_SHELL_MS, false);
    }

    // A melee hit the bound Hero takes: Ablative Void (50 armor for 10 sec, up to 10 stacks); in Intercession, Void
    // Rebuke (15% of spell power lashed back, with its threat, 2 sec apart an enemy).
    void CovenantStruck(Player* player, Unit* attacker)
    {
        if (!player->HasAura(SPELL_RUNE_BLACK_COVENANT) || !Bound(player))
            return;
        if (Covenant(player, MOD_ABLATIVE_VOID))
        {
            Aura* ablative = player->GetAura(SPELL_ABLATIVE_VOID, player->GetGUID());
            if (!ablative)
                ablative = player->AddAura(SPELL_ABLATIVE_VOID, player);
            else if (ablative->GetStackAmount() < ABLATIVE_STACKS)
                ablative->ModStackAmount(1);
            if (ablative)
            {
                ablative->SetMaxDuration(ABLATIVE_MS);
                ablative->SetDuration(ABLATIVE_MS);
            }
        }
        if (!Covenant(player, MOD_VOID_REBUKE) || !player->HasAura(SPELL_INTERCESSION))
            return;
        uint32& at = StateOf(player).RebukeAt[attacker->GetGUID()];
        if (!Ready(at, VOID_REBUKE_EVERY_MS))
            return;
        at = Now();
        ObjectGuid guid = attacker->GetGUID();
        player->m_Events.AddEventAtOffset([player, guid]()
        {
            Unit* enemy = player->IsInWorld() && player->IsAlive() ? ObjectAccessor::GetUnit(*player, guid) : nullptr;
            if (!enemy || !enemy->IsAlive() || !player->IsValidAttackTarget(enemy))
                return;
            float damage = SpellPower(player, SpellSchoolMask(SPELL_SCHOOL_MASK_SHADOW | SPELL_SCHOOL_MASK_FIRE))
                * VOID_REBUKE_SP;
            Strike(player, enemy, SPELL_LASH_STRIKE, damage);
            if (enemy->IsAlive() && enemy->CanHaveThreatList())
                enemy->GetThreatMgr().AddThreat(player, damage);
        }, 0ms);
    }

    // ---- Damage the Hero takes ----------------------------------------------------------------------------------

    // Armor past the cap (a bound Hero, physical damage): each 1,000 armor beyond what reaches the 75% cap against
    // this attacker (its level as Unit::CalcArmorReducedDamage counts it) 0.8% less, 10% at most (Abyssal Plate 1.6%,
    // 18%). The core's own armor reduction comes after (these hooks run before it), so it stacks on the cap.
    float OvercapShare(Player* player, Unit* attacker)
    {
        float level = float(attacker->GetLevel());
        if (level > 59.0f)
            level += 4.5f * (level - 59.0f);
        float over = float(player->GetArmor()) - 3.0f * (85.0f * level + 400.0f);
        if (over <= 0.0f)
            return 1.0f;
        bool abyssal = Covenant(player, MOD_ABYSSAL_PLATE);
        float pct = std::min(abyssal ? ABYSSAL_MOST : OVERCAP_MOST, over / 1000.0f
            * (abyssal ? ABYSSAL_PER_1000 : OVERCAP_PER_1000));
        return 1.0f - pct / 100.0f;
    }

    // The share of an enemy's damage a Hero with these runes takes: Sovereign Bond, Shared Weakness, Crimson Bulwark,
    // the Frost command (Striding Heart's kite), Hollowed, armor past the cap, Covenant Lash's scar.
    float TakenShare(Unit* target, Unit* attacker, SpellSchoolMask school)
    {
        Player* player = target ? target->ToPlayer() : nullptr;
        if (!player || !attacker || attacker == target)
            return 1.0f;
        float share = 1.0f;
        bool magic = (school & SPELL_SCHOOL_MASK_MAGIC) != 0;
        if (player->HasAura(SPELL_RUNE_RED_COMMUNION))
        {
            if (Communion(player, MOD_SOVEREIGN_BOND) && attacker->GetGUID() == player->GetTarget()
                && IsLinked(player, attacker) && player->IsWithinDistInMap(attacker, LinkRange(player)))
                share *= SOVEREIGN_SHARE;
            if (magic && attacker->HasAura(SPELL_SHARED_WEAKNESS, player->GetGUID()))
                share *= SHARED_WEAKNESS_SHARE;
            if (attacker->HasAura(SPELL_CRIMSON_BULWARK, player->GetGUID()))
                share *= BULWARK_SHARE;
        }
        if (player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN))
        {
            TankState& state = StateOf(player);
            auto hold = state.Frost.find(attacker->GetGUID());
            if (hold != state.Frost.end())
            {
                if (hold->second.Until >= Now())
                {
                    share *= 1.0f - hold->second.Pct / 100.0f;
                    if (Worldwarden(player, MOD_STRIDING_HEART) && player->HasAura(SPELL_STRIDING_HEART))
                        share *= 1.0f - STRIDING_LESS_PCT / 100.0f;     // they cannot keep up
                }
                else
                    state.Frost.erase(hold);
            }
        }
        if (player->HasAura(SPELL_RUNE_BLACK_COVENANT))
        {
            if (attacker->HasAura(SPELL_HOLLOWED, player->GetGUID()))
                share *= 1.0f - (Covenant(player, MOD_UNFETTERED_DRAIN) ? UNFETTERED_HOLLOW_PCT : HOLLOW_PCT) / 100.0f;
            if ((school & SPELL_SCHOOL_MASK_NORMAL) && Bound(player))
                share *= OvercapShare(player, attacker);
            if (attacker->HasAura(SPELL_COVENANT_SCAR, player->GetGUID()))
                share *= SCAR_SHARE;
        }
        return share;
    }

    template <typename T>
    void Scale(T& amount, float share)
    {
        if (share < 1.0f && amount > 0)
            amount = std::max<T>(1, T(float(amount) * share + 0.5f));
    }

    // ---- Binding ------------------------------------------------------------------------------------------------

    // The taunts Challenge stands in for.
    std::vector<uint32> const TAUNTS = { SPELL_TAUNT, SPELL_GROWL, SPELL_DARK_COMMAND, SPELL_RIGHTEOUS_DEFENSE };

    void Teach(Player* player, uint32 spellId, bool on)
    {
        if (on && !player->HasSpell(spellId))
            player->learnSpell(spellId);
        else if (!on && player->HasSpell(spellId))
            player->removeSpell(spellId, SPEC_MASK_ALL, false);
    }
}

namespace TankRunes
{
    void Track(Player* player, uint8 rune, std::vector<Tracker>& out)
    {
        constexpr uint8 RED_COMMUNION = 46, PRIMAL_WORLDWARDEN = 47, BLACK_COVENANT = 48;
        constexpr float RECALL_COOLDOWN = 18.0f, INTERCESSION_COOLDOWN = 30.0f;
        TankState& state = StateOf(player);
        uint32 now = Now();
        // An ability's return: fills as its cooldown runs out, full when ready.
        auto back = [player](uint8 key, uint32 spellId, float most) -> Tracker
        {
            float left = std::min(most, player->GetSpellCooldownDelay(spellId) / 1000.0f);
            return { key, most - left, most };
        };
        auto window = [](uint8 key, float left, float most) -> Tracker
        {
            left = std::clamp(left, 0.0f, most);
            return { key, left, most, left, true };
        };
        switch (rune)
        {
            case RED_COMMUNION:
            {
                std::size_t links = std::min<std::size_t>(LiveLinks(player).size(), LINKS_SHOWN);
                out.push_back({ 1, float(links), float(LINKS_SHOWN) });
                bool rapid = Communion(player, MOD_RAPID_RECALL);
                out.push_back(back(2, SPELL_SANGUINE_RECALL, RECALL_COOLDOWN - (rapid ? RAPID_RECALL_MS / 1000.0f
                    : 0.0f)));
                break;
            }
            case PRIMAL_WORLDWARDEN:
            {
                uint32 since = now - state.CommandAt;
                bool remembered = state.Command && since <= uint32(COMMAND_MEMORY_MS);
                out.push_back(window(1, remembered ? (COMMAND_MEMORY_MS - since) / 1000.0f : 0.0f,
                    COMMAND_MEMORY_MS / 1000.0f));
                uint32 held = 0;
                for (auto const& [guid, hold] : state.Frost)
                    held += hold.Until > now ? 1 : 0;
                out.push_back({ 2, float(std::min(held, FROST_SHOWN)), float(FROST_SHOWN) });
                out.push_back(window(3, state.AnchorUntil > now ? (state.AnchorUntil - now) / 1000.0f : 0.0f,
                    ANCHOR_MS / 1000.0f));
                break;
            }
            case BLACK_COVENANT:
            {
                bool petition = Covenant(player, MOD_FREQUENT_PETITION);
                out.push_back(back(1, SPELL_DARK_INTERCESSION, INTERCESSION_COOLDOWN - (petition ? PETITION_CUT_MS
                    / 1000.0f : 0.0f)));
                Unit* target = player->GetSelectedUnit();
                Aura* hollowed = target && target != player ? target->GetAura(SPELL_HOLLOWED, player->GetGUID())
                    : nullptr;
                float left = hollowed && hollowed->GetDuration() > 0 ? hollowed->GetDuration() / 1000.0f : 0.0f;
                float most = hollowed && hollowed->GetMaxDuration() > 0 ? hollowed->GetMaxDuration() / 1000.0f
                    : HOLLOW_MS / 1000.0f;
                out.push_back(window(2, left, most));
                break;
            }
            default:
                break;
        }
    }

    bool IsReplacedBase(uint32 firstRank)
    {
        return std::find(TAUNTS.begin(), TAUNTS.end(), firstRank) != TAUNTS.end()
            || firstRank == SPELL_DEATH_STRIKE || firstRank == SPELL_STONESKIN_TOTEM
            || firstRank == SPELL_TOTEMIC_RECALL || firstRank == SPELL_SHADOW_WARD
            || firstRank == SPELL_SUMMON_VOIDWALKER;
    }

    void Apply(Player* player)
    {
        bool communion = player->HasAura(SPELL_RUNE_RED_COMMUNION);
        bool worldwarden = player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN);
        bool covenant = player->HasAura(SPELL_RUNE_BLACK_COVENANT);
        bool any = communion || worldwarden || covenant;
        LegendaryRunes::ReplaceAbility(player, SPELL_CHALLENGE, TAUNTS, communion || worldwarden);
        if (any && !player->HasAura(SPELL_TANK_FOUNDATION))
            player->AddAura(SPELL_TANK_FOUNDATION, player);
        else if (!any)
            player->RemoveAurasDueToSpell(SPELL_TANK_FOUNDATION);
        LegendaryRunes::ReplaceAbility(player, SPELL_SANGUINE_RECALL, { SPELL_DEATH_STRIKE }, communion);
        bool boil = communion && KnownRank(player, SPELL_BLOOD_BOIL);
        if (!boil)
            SwapBoil(player, false);
        Teach(player, SPELL_COMMUNION_BOIL, boil);
        if (boil)
            SwapBoil(player, true);
        // Red Communion's Blood Boil overwrites the Hero's own while bound (one in the spellbook, its cooldown kept).
        LegendaryRunes::Conceal(player, { SPELL_BLOOD_BOIL }, boil);
        if (!communion)
            for (Unit* link : LiveLinks(player))
                link->RemoveAurasDueToSpell(SPELL_CRIMSON_LINK, player->GetGUID());
        LegendaryRunes::ReplaceAbility(player, SPELL_WORLDHEART_TOTEM, { SPELL_STONESKIN_TOTEM }, worldwarden);
        LegendaryRunes::ReplaceAbility(player, SPELL_PLACE_WORLDHEART, { SPELL_TOTEMIC_RECALL }, worldwarden);
        if (!worldwarden || !player->HasSpell(SPELL_WORLDHEART_TOTEM))
            DismissTotem(player);
        // Bind: Voidwalker only for a Hero who knows Summon Voidwalker (its buttons become it); without it, unbound.
        LegendaryRunes::ReplaceAbility(player, SPELL_BIND_GUARDIAN, { SPELL_SUMMON_VOIDWALKER }, covenant);
        LegendaryRunes::ReplaceAbility(player, SPELL_DARK_INTERCESSION, { SPELL_SHADOW_WARD }, covenant);
        bool binding = covenant && player->HasSpell(SPELL_BIND_GUARDIAN);
        if (!binding && (Bound(player) || player->HasSpell(SPELL_COVENANT_LASH)))
            Unbind(player);
        else if (covenant && Bound(player))
            Pact(player);                   // a level or a modifier changed: the pact's numbers again
    }
}

// Blood Boil (every rank) with Red Communion: the enemies it hits are linked. Cast through Red Communion's own
// Blood Boil (SPELL_COMMUNION_BOIL, which pays its Rage and cooldown); cast directly (a macro), it costs
// BLOOD_BOIL_RAGE Rage and has a BLOOD_BOIL_COOLDOWN_MS cooldown instead of its Blood rune (the core waives the
// rune: Spell::RunesWaived).
class spell_titan_tank_blood_boil : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_blood_boil);

    SpellCastResult Check()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_RED_COMMUNION)
            && player->GetPower(POWER_RAGE) < BLOOD_BOIL_RAGE * 10)
            return SPELL_FAILED_NO_POWER;
        return SPELL_CAST_OK;
    }

    void Paid()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || GetSpell()->IsTriggered())
            return;
        if (!player->HasAura(SPELL_RUNE_RED_COMMUNION))
            return;
        player->ModifyPower(POWER_RAGE, -BLOOD_BOIL_RAGE * 10);
        player->AddSpellCooldown(GetSpellInfo()->Id, 0, BLOOD_BOIL_COOLDOWN_MS, true);
    }

    void Link(std::list<WorldObject*>& targets)
    {
        if (Player* player = GetCaster()->ToPlayer(); player && player->HasAura(SPELL_RUNE_RED_COMMUNION))
            LinkTargets(player, targets);
    }

    void Register() override
    {
        // Blood Boil's damage picks enemies about a point at the caster (TARGET_UNIT_DEST_AREA_ENEMY, 16), not
        // about the caster itself: a handler on the source's area never ran.
        OnObjectAreaTargetSelect += SpellObjectAreaTargetSelectFn(spell_titan_tank_blood_boil::Link, EFFECT_0,
            TARGET_UNIT_DEST_AREA_ENEMY);
        OnCheckCast += SpellCheckCastFn(spell_titan_tank_blood_boil::Check);
        AfterCast += SpellCastFn(spell_titan_tank_blood_boil::Paid);
    }
};

// Blood Strike (every rank) with Red Communion: an original hit on a linked enemy reclaims blood.
class spell_titan_tank_blood_strike : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_blood_strike);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && !GetSpell()->IsTriggered() && target->IsAlive())
            BloodStrike(player, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_tank_blood_strike::Hit);
    }
};

// The tank runes' other abilities (Mangle (Bear), Death Coil, Holy Shock's heal, Earth Shield's heal, the
// Judgements, Thunder Clap): no rune answers them now (their Extended Options play with their own kits); kept, with
// nothing to do, for its spell_script_names rows (titan_runes.sql) until they go.
class spell_titan_tank_extended : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_extended);

    void Register() override { }
};

// Earth, Flame and Frost Shock (every rank) with Primal Worldwarden: an original Shock commands the totem.
class spell_titan_tank_shock : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_shock);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !LegendaryRunes::IsOriginal(GetSpell()) || !player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN))
            return;
        uint32 first = LegendaryRunes::CountsAs(GetSpellInfo());    // Storm Lance's main hit: Earth Shock
        uint8 command = first == SPELL_EARTH_SHOCK ? 1 : first == SPELL_FLAME_SHOCK ? 2 : 3;
        Command(player, command, 1.0f, false);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_tank_shock::Hit);
    }
};

// Stormstrike with Primal Worldwarden: an original hit echoes the last command.
class spell_titan_tank_stormstrike : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_stormstrike);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && LegendaryRunes::IsOriginal(GetSpell()) && player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN))
            Echo(player, true);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_tank_stormstrike::Hit);
    }
};

// Lava Lash (every rank) with Primal Worldwarden: Magma Lash's line, Stoneblood Lash's heal.
class spell_titan_tank_lava_lash : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_lava_lash);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && LegendaryRunes::IsOriginal(GetSpell()) && player->HasAura(SPELL_RUNE_PRIMAL_WORLDWARDEN))
            LavaLash(player);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_tank_lava_lash::Hit);
    }
};

// The collection's taught actions: Sanguine Recall, Worldheart Totem, Place Worldheart, Bind: Voidwalker, Covenant
// Lash and Dark Intercession.
class spell_titan_tank_action : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_action);

    SpellCastResult Check()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player)
            return SPELL_FAILED_DONT_REPORT;
        if (GetSpellInfo()->Id == SPELL_SANGUINE_RECALL && LinksInRange(player, nullptr).empty())
            return SPELL_FAILED_NO_VALID_TARGETS;
        if (GetSpellInfo()->Id == SPELL_COVENANT_LASH && !Bound(player))
            return SPELL_FAILED_NOT_READY;
        if (GetSpellInfo()->Id == SPELL_BIND_GUARDIAN && !player->HasSpell(SPELL_SUMMON_VOIDWALKER))
            return SPELL_FAILED_NOT_READY;
        if (GetSpellInfo()->Id == SPELL_COMMUNION_BOIL && !KnownRank(player, SPELL_BLOOD_BOIL))
            return SPELL_FAILED_NOT_READY;
        return SPELL_CAST_OK;
    }

    void Act(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player)
            return;
        switch (GetSpellInfo()->Id)
        {
            case SPELL_SANGUINE_RECALL: SanguineRecall(player); break;
            case SPELL_WORLDHEART_TOTEM: SummonTotem(player); break;
            case SPELL_PLACE_WORLDHEART: PlaceTotem(player); break;
            case SPELL_BIND_GUARDIAN: Bind(player); break;
            case SPELL_DARK_INTERCESSION: Intercession(player); break;
            case SPELL_COMMUNION_BOIL:      // the Hero's Blood Boil, already paid for
                if (uint32 rank = KnownRank(player, SPELL_BLOOD_BOIL))
                    player->CastSpell(player, rank, TriggerCastFlags(TRIGGERED_IGNORE_GCD
                        | TRIGGERED_IGNORE_CAST_IN_PROGRESS | TRIGGERED_IGNORE_POWER_AND_REAGENT_COST));
                break;
            case SPELL_COVENANT_LASH:
                if (Unit* target = GetHitUnit())
                    Lash(player, target);
                break;
            default: break;
        }
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_tank_action::Check);
        OnEffectHitTarget += SpellEffectFn(spell_titan_tank_action::Act, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Soul Siphon's channel: its ticks, and the Hero slowed to 70% while it lasts (not with Unfettered Drain).
class spell_titan_tank_siphon : public AuraScript
{
    PrepareAuraScript(spell_titan_tank_siphon);

    void Tick(AuraEffect const* effect)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (player && GetTarget())
            SiphonTick(player, GetTarget(), effect->GetTickNumber());
    }

    void Apply(AuraEffect const* /*effect*/, AuraEffectHandleModes /*mode*/)
    {
        if (Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
            player && !Covenant(player, MOD_UNFETTERED_DRAIN))
            player->CastSpell(player, SPELL_SIPHON_SLOW, true);
    }

    void Remove(AuraEffect const* /*effect*/, AuraEffectHandleModes /*mode*/)
    {
        if (Unit* caster = GetCaster())
            caster->RemoveAurasDueToSpell(SPELL_SIPHON_SLOW);
    }

    void Register() override
    {
        OnEffectPeriodic += AuraEffectPeriodicFn(spell_titan_tank_siphon::Tick, EFFECT_0, SPELL_AURA_PERIODIC_DUMMY);
        AfterEffectApply += AuraEffectApplyFn(spell_titan_tank_siphon::Apply, EFFECT_0, SPELL_AURA_PERIODIC_DUMMY,
            AURA_EFFECT_HANDLE_REAL);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_tank_siphon::Remove, EFFECT_0, SPELL_AURA_PERIODIC_DUMMY,
            AURA_EFFECT_HANDLE_REAL);
    }
};

// Soul Siphon only while bound; 20 yards (its spell's 30 is Unfettered Drain's).
class spell_titan_tank_siphon_cast : public SpellScript
{
    PrepareSpellScript(spell_titan_tank_siphon_cast);

    SpellCastResult Check()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !Bound(player))
            return SPELL_FAILED_NOT_READY;
        if (Unit* target = GetExplTargetUnit(); target && !Covenant(player, MOD_UNFETTERED_DRAIN)
            && !player->IsWithinDistInMap(target, SIPHON_RANGE))
            return SPELL_FAILED_OUT_OF_RANGE;
        return SPELL_CAST_OK;
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_tank_siphon_cast::Check);
    }
};

// The runes' timers (the totem, Worldguard, the magma line); a pet summoned while bound ends Covenant Armor; the
// state dropped at logout.
class titan_tank_runes_player : public PlayerScript
{
public:
    titan_tank_runes_player() : PlayerScript("titan_tank_runes_player", {
        PLAYERHOOK_ON_UPDATE,
        PLAYERHOOK_ON_LOGOUT,
        PLAYERHOOK_ON_PLAYER_JUST_DIED
    }) { }

    void OnPlayerUpdate(Player* player, uint32 diff) override
    {
        auto itr = states.find(player->GetGUID().GetCounter());
        if (itr == states.end())
            return;
        WorldwardenTick(player, diff);
        LeechTick(player, diff);
        if (itr->second.Bound && (!Bound(player) || player->GetPet()))
            Unbind(player);
        else if (itr->second.Bound && (itr->second.ArmorTimer += diff) >= ARMOR_EVERY_MS)
        {
            itr->second.ArmorTimer = 0;
            CovenantArmor(player);
        }
    }

    void OnPlayerLogout(Player* player) override
    {
        DismissTotem(player);
        states.erase(player->GetGUID().GetCounter());
    }

    // Death removes the runes' temporary effects.
    void OnPlayerJustDied(Player* player) override
    {
        if (states.find(player->GetGUID().GetCounter()) == states.end())
            return;
        TankState& state = StateOf(player);
        state.MagmaTicks = 0;
        state.Frost.clear();
        state.Command = 0;
    }
};

// The damage enemies deal a Hero with these runes (TakenShare; Worldguard Surge, Void Shell, Ablative Void, Void
// Rebuke); the damage a Red Communion Hero deals (the leech); a link's death (Blood Chain) and Sanguine Recall's
// absorb used up (Bloodburst).
class titan_tank_runes_unit : public UnitScript
{
public:
    titan_tank_runes_unit() : UnitScript("titan_tank_runes_unit", true, {
        UNITHOOK_MODIFY_MELEE_DAMAGE,
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN,
        UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK,
        UNITHOOK_ON_DAMAGE,
        UNITHOOK_ON_AURA_REMOVE
    }) { }

    // What a Red Communion Hero deals their links (after absorbs: what the enemy really lost) feeds the leech. What
    // a Hero takes: Worldguard Surge, Void Shell.
    void OnDamage(Unit* attacker, Unit* victim, uint32& damage) override
    {
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (player && victim && victim != attacker && damage && player->HasAura(SPELL_RUNE_RED_COMMUNION))
            LeechDamage(player, victim, damage);
        Player* hero = victim ? victim->ToPlayer() : nullptr;
        if (hero && attacker && attacker != victim && damage && states.count(hero->GetGUID().GetCounter()))
        {
            WorldguardSurge(hero, damage);
            VoidShell(hero, damage);
        }
    }

    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        if (target && target->IsPlayer() && attacker)
        {
            Scale(damage, TakenShare(target, attacker, attacker->GetMeleeDamageSchoolMask()));
            if (damage && attacker != target)
                CovenantStruck(target->ToPlayer(), attacker);
        }
    }

    void OnAuraRemove(Unit* unit, AuraApplication* aurApp, AuraRemoveMode mode) override
    {
        if (!unit || !aurApp)
            return;
        Aura const* aura = aurApp->GetBase();
        uint32 id = aura->GetId();
        if (id == SPELL_SANGUINE_WARD && mode == AURA_REMOVE_BY_ENEMY_SPELL)
        {
            if (Player* player = unit->ToPlayer(); player && aura->GetCasterGUID() == player->GetGUID())
                player->m_Events.AddEventAtOffset([player]() { Bloodburst(player); }, 0ms);
            return;
        }
        if (id != SPELL_CRIMSON_LINK || mode != AURA_REMOVE_BY_DEATH)
            return;
        Player* player = ObjectAccessor::FindPlayer(aura->GetCasterGUID());
        if (!player || !player->IsInWorld() || player->GetMap() != unit->GetMap())
            return;
        // Once the enemy's death is done with its auras.
        ObjectGuid fallen = unit->GetGUID(), me = player->GetGUID();
        int32 left = aura->GetDuration();
        player->m_Events.AddEventAtOffset([player, me, fallen, left]()
        {
            if (!player->IsInWorld() || player->GetGUID() != me)
                return;
            if (Unit* corpse = ObjectAccessor::GetUnit(*player, fallen))
                BloodChain(player, corpse, left);
        }, 0ms);
    }

    void ModifySpellDamageTaken(Unit* target, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        if (target && target->IsPlayer() && spellInfo)
            Scale(damage, TakenShare(target, attacker, spellInfo->GetSchoolMask()));
    }

    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        if (!target || !target->IsPlayer() || !spellInfo || spellInfo->HasAura(SPELL_AURA_PERIODIC_HEAL)
            || spellInfo->HasAura(SPELL_AURA_OBS_MOD_HEALTH))
            return;
        Scale(damage, TakenShare(target, attacker, spellInfo->GetSchoolMask()));
    }
};

void AddSC_tank_runes()
{
    RegisterSpellScript(spell_titan_tank_blood_boil);
    RegisterSpellScript(spell_titan_tank_blood_strike);
    RegisterSpellScript(spell_titan_tank_extended);
    RegisterSpellScript(spell_titan_tank_shock);
    RegisterSpellScript(spell_titan_tank_stormstrike);
    RegisterSpellScript(spell_titan_tank_lava_lash);
    RegisterSpellScript(spell_titan_tank_action);
    RegisterSpellScript(spell_titan_tank_siphon);
    RegisterSpellScript(spell_titan_tank_siphon_cast);
    new titan_tank_runes_player();
    new titan_tank_runes_unit();
}
