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

#include "runes.h"
#include "cards.h"
#include "tank_runes.h"
#include "specs.h"
#include "wildcard.h"
#include "CellImpl.h"
#include "Chat.h"
#include "Containers.h"
#include "DatabaseEnv.h"
#include "DynamicObject.h"
#include "GameTime.h"
#include "GridNotifiers.h"
#include "GridNotifiersImpl.h"
#include "Group.h"
#include "ObjectAccessor.h"
#include "ObjectMgr.h"
#include "Pet.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "ScriptedCreature.h"
#include "SpellAuraEffects.h"
#include "SpellMgr.h"
#include "SpellScript.h"
#include "StringFormat.h"
#include "TemporarySummon.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <algorithm>
#include <array>
#include <deque>
#include <map>
#include <tuple>
#include <memory>
#include <set>
#include <unordered_map>
#include <vector>

// Legendary Runes (the design: the "Emberforge Legendary Runes" doc). Twenty-one runes, each a loop (a builder
// makes a resource, a spender cashes it in) and three modifier slots (Invocation, Manifestation, Adaptation), one
// pick each, a 22nd, the Rune of the Sanctified Paragon (its own concept doc; slots Presence, Manifestation,
// Covenant), a 23rd, the Rune of the Stormbound Conduit (its own doc; slots Conductivity, Arc Pattern, Lightning
// Shield), and a 24th, the Rune of Echoing Thunder (its own doc; slots Thunderfield, Echo Pattern, Shield
// Resonance), a 25th, the Rune of the Wellspring (slots Wellspring, Current, Undertow) and a 26th, the Rune of the
// Wandering Mist (slots Mistflow, Technique, Mistweaver's Approach), each its own doc, then five more, each its own
// doc too: 27 the Threefold Grave, 28 the Unbroken Onslaught, 29 the Dawnbound Crusader, 30 the Hollow Congregation,
// 31 the Shattered Sun; then 32 the Spectral Blade (its doc: Phantom Edge) and 33 the Wild Hunt; then five from their
// own dossiers: 34 Arcane Mind, 35 the Splintered Crown, 36 Phoenix Wake, 37 Astral Horizon, 38 Guiding Light; and
// three druid runes: 39 Elune's Guardian, 40 Astral Convergence, 41 Ursoc's Champion.
//
// - Unlocked from level 1 (UNLOCK_LEVEL): /runes and the rune button open the panel (the Emberforge_Runes addon,
//   addon whispers with prefix EFRN) and a rune can be bound; from level 5 (PROMPT_LEVEL) it opens by itself while
//   the active specialization has no rune, suggesting up to 3 the Hero's abilities can use, with every rune
//   under Browse all (one missing a required ability says so; it can still be bound after a warning naming what it
//   lacks), each with a Preview of its build that binds nothing.
// - Two runes per specialization, each with its own three modifiers: the first from level 1 (titan_runes,
//   db-characters), the second from level 30 at full power (titan_runes_second). Each is chosen once: a prestige
//   clears both, or .unbindrune (titan_commands.cpp) lets go of the active spec's (one or both) to bind again.
//   Modifiers change freely out of combat.
// - The rune works through auras: its own while it is the active spec's (90700 Fel Commandment, 90730 the
//   Sanctified Paragon, 90750 the Stormbound Conduit, 90770 Echoing Thunder, 90790 the Wellspring, 90810 the
//   Wandering Mist, 90830 / 90860 / 90890 / 90920 / 90950 the five after, 90980 the Spectral Blade, 91130 the
//   Wild Hunt), and one marker per picked modifier
//   (90710 / 90740 / 90760 / 90780 / 90800 / 90820, and 20 on from each of the five's first, + slot * 3 + choice);
//   scripts look for them.
//
// - Before Wildcard::LOCK_LEVEL (8) a bound rune can be unlearned in the panel (UNBIND), out of combat, and the
//   panel's suggestions count the abilities the Hero's slotted Skill Cards (specs.cpp) will bring. While none of the
//   runes is usable, Learn Available gets a rune's abilities: each one learnable now with a kit pick (or in place of
//   a kit ability the rune does not need), else its Skill Card slotted (in an empty slot, or in place of a card the
//   rune does not need); PLAN asks what it would do (L), APPLY does it.
//
// Protocol (fields by ','; the client sends STATE, PICK,<rune>,<anyway 0/1>,<rune slot 1-2>, MOD,<slot 1-3>,
// <choice 1-3>,<rune slot 1-2>, UNBIND,<rune slot 1-2>, PLAN,<rune>, APPLY,<rune>; anyway 1: warned of the
// abilities the rune needs and lacks, the Hero binds it anyway; no rune slot: the first):
//   S,<level>,<unlock level>,<spec>,<rune>,<m1>,<m2>,<m3>,<offers a.b.c or ->,<prompt 0/1>,<second rune>,<m1>,<m2>,
//     <m3>,<second unlock level>      (offers: up to 4, the panel leaving out the other slot's rune)
//   R,<rune>,<missing>,<missing with cards>,<learn available 0/1>      an implemented rune, the abilities it lacks
//     (groups by '/', one of by '+'; '-' none), those the slotted Skill Cards will not bring either, and whether
//     Learn Available can get them
//   L,<rune>,<learn>,<replaced>,<slot>,<card replaced>      Learn Available's plan: abilities (first ranks, by '.';
//     '-' none) learned now and the kit abilities each replaces (0: a pick), cards slotted and the slot each takes
//     (<slot>:<kind>.<id> replaced, or <slot>:- an empty one)
//   N,<rune>,<slot>,<choice>,<missing>      a modifier with needs of its own
//   E,<text>   O (open the panel)
namespace
{
    constexpr char const* PREFIX = "EFRN";
    constexpr uint8 UNLOCK_LEVEL = 1;               // a rune can be seen and bound from the start
    constexpr uint8 PROMPT_LEVEL = 5;               // the panel opens by itself from here while Rune I is unbound
    constexpr uint8 RUNE_SLOTS = 2;                 // two Legendary Runes a specialization, each with its modifiers
    constexpr uint8 SECOND_UNLOCK_LEVEL = 30;       // the second, at full power
    constexpr uint8 MAX_SPECS = 4;
    constexpr uint8 SLOTS = 3;
    constexpr uint8 CHOICES = 3;                    // a slot's choices, unless its rune says more (RuneDef::Choices)
    constexpr uint8 MAX_CHOICES = 5;                // the Extended Options' (5 a slot, as each rune is extended)
    constexpr uint8 MAX_OFFERS = 3;

    constexpr uint8 RUNE_FEL_COMMANDMENT = 21;      // the doc's order: the 20 class runes, then the hybrid
    constexpr uint8 RUNE_SANCTIFIED_PARAGON = 22;   // its own doc
    constexpr uint8 RUNE_STORMBOUND_CONDUIT = 23;   // its own doc
    constexpr uint8 RUNE_ECHOING_THUNDER = 24;      // its own doc
    constexpr uint8 RUNE_WELLSPRING = 25;           // its own doc
    constexpr uint8 RUNE_WANDERING_MIST = 26;       // its own doc
    constexpr uint8 RUNE_THREEFOLD_GRAVE = 27;      // its own doc, and the four after it
    constexpr uint8 RUNE_UNBROKEN_ONSLAUGHT = 28;
    constexpr uint8 RUNE_DAWNBOUND_CRUSADER = 29;
    constexpr uint8 RUNE_HOLLOW_CONGREGATION = 30;
    constexpr uint8 RUNE_SHATTERED_SUN = 31;
    constexpr uint8 RUNE_SPECTRAL_BLADE = 32;      // its doc: Phantom Edge
    constexpr uint8 RUNE_WILD_HUNT = 33;
    constexpr uint8 RUNE_ARCANE_MIND = 34;          // its own dossier, and the four after it
    constexpr uint8 RUNE_SPLINTERED_CROWN = 35;
    constexpr uint8 RUNE_PHOENIX_WAKE = 36;
    constexpr uint8 RUNE_ASTRAL_HORIZON = 37;
    constexpr uint8 RUNE_GUIDING_LIGHT = 38;
    constexpr uint8 RUNE_ELUNES_GUARDIAN = 39;      // its own dossier, and the two after it
    constexpr uint8 RUNE_ASTRAL_CONVERGENCE = 40;
    constexpr uint8 RUNE_URSOCS_CHAMPION = 41;
    constexpr uint8 RUNE_DUELIST = 42;              // its own dossier, and the Stormreaver's
    constexpr uint8 RUNE_STORMREAVER = 43;
    constexpr uint8 RUNE_EMBERS_WRATH = 44;         // its own dossier, and Whitefang's
    constexpr uint8 RUNE_WHITEFANG = 45;
    constexpr uint8 RUNE_RED_COMMUNION = 46;        // the Tank Collection's (src/tank_runes.cpp)
    constexpr uint8 RUNE_PRIMAL_WORLDWARDEN = 47;
    constexpr uint8 RUNE_BLACK_COVENANT = 48;
    constexpr uint8 RUNE_HUNGERING_RIFT = 49;       // the updated compendium's (no earlier draft)
    constexpr uint8 RUNE_HOWLING_NORTH = 50;
    constexpr uint8 RUNE_TRUESHOT = 51;
    constexpr uint8 RUNE_SCARLET_BENEDICTION = 52;  // the updated compendium's
    constexpr uint8 RUNE_EVERGROVE = 53;            // Emberforge's own (Restoration)
    constexpr uint8 RUNE_IRON_RECKONING = 54;       // the updated compendium's
    constexpr uint8 RUNE_CRIMSON_TEMPO = 55;        // the 55-57 dossiers' (in the retired 28's, 27's and 21's places)
    constexpr uint8 RUNE_FESTERING_HOST = 56;
    constexpr uint8 RUNE_RETURNING_GLAIVE = 57;
    constexpr uint8 RUNE_CONDEMNED = 58;            // new: a family's first rune
    constexpr uint8 RUNE_FINAL_VERDICT = 59;
    constexpr uint8 RUNE_RISING_DRAGON = 63;

    enum Spells : uint32
    {
        SPELL_RUNE_FEL_COMMANDMENT  = 90700,
        SPELL_FEL_COMMAND           = 90701,
        SPELL_VOLLEY_BOLT           = 90702,
        SPELL_FELGUARD_GUARDIAN     = 90703,
        SPELL_FEL_IMP_GUARDIAN      = 90704,
        SPELL_COMMANDERS_FURY       = 90705,
        SPELL_METAMORPHIC_BOND      = 90706,
        SPELL_FEL_RIFT              = 90707,
        SPELL_FELSTORM              = 90708,
        SPELL_METAMORPHIC_CLEAVE    = 90709,
        SPELL_MODIFIER_FIRST        = 90710,        // + slot * 3 + choice

        SPELL_RUNE_SANCTIFIED_PARAGON   = 90730,
        SPELL_SANCTIFIED_PARAGON        = 90731,    // the aura (Consecration turned on)
        SPELL_PARAGON_TICK              = 90732,
        SPELL_CONDEMNATION              = 90733,
        SPELL_MERCIFUL_GROUND           = 90734,
        SPELL_BASTION_OF_FAITH          = 90735,
        SPELL_WEIGHT_OF_THE_UNWORTHY    = 90736,
        SPELL_SHELTER_OF_THE_PARAGON    = 90737,
        SPELL_SEAT_OF_THE_PARAGON       = 90738,
        SPELL_HALLOWED_FOOTSTEPS        = 90739,
        // 90740-90748: its first 9 markers, retired (the Extended Options' block, 93050)
        SPELL_PARAGON_AWAKEN            = 90749,    // its look as it turns on (a shockwave and a flash)

        SPELL_RUNE_STORMBOUND_CONDUIT   = 90750,
        SPELL_STATIC_WARD               = 90751,    // Static Ward's absorb
        SPELL_STORMBOUND_ARC            = 90752,    // a secondary arc's damage
        SPELL_STORMBOUND_ARC_VISUAL     = 90753,    // its bolt, cast by the enemy it leaves
        SPELL_STORMBOUND_RETALIATION    = 90754,    // a Lightning Shield retaliation the rune makes
        SPELL_STORM_MODIFIER_FIRST      = 93225,    // + slot * 5 + choice (90760-90768 retired)
        // Its second redesign (93240 on; Conductive, Starbound Circuit and Shocking Surge, retired, had 93240-93242).
        SPELL_FULMINATION               = 93240,    // Earth Shock releasing the shield's charges
        SPELL_BALL_LIGHTNING            = 93241,    // Lightning Bolt's place with Ball Lightning
        SPELL_BALL_LIGHTNING_ZAP        = 93242,
        SPELL_BALL_LIGHTNING_BURST      = 93243,
        SPELL_STORM_LANCE               = 93244,    // Earth Shock's place with Storm Lance
        SPELL_STORM_LANCE_HIT           = 93245,
        SPELL_FULL_CHARGE               = 93246,    // the next Earth Shock free
        SPELL_STATIC_SURGE              = 93247,    // the next Lightning Bolt instant
        SPELL_GALVANIZE                 = 93248,    // a stack a charge over 3: 3% more Nature damage each
        // 93249: Thunderstorm Release's slow, retired (Aftershock in its place). Its rework's own (95460 on: the
        // Conduit's block was full):
        SPELL_LIGHTNING_ROD             = 95460,    // Earth Shock's or Storm Lance's mark: bolts at it charge more
        SPELL_CONDUIT_AFTERSHOCK        = 95461,    // Fulmination's damage over time
        SPELL_CONDUIT_AFTERSHOCK_TICK   = 95462,
        SPELL_MAELSTROM_WEAPON          = 53817,

        SPELL_RUNE_ECHOING_THUNDER      = 90770,    // its procs: the Hero's dodges, parries and blocks
        SPELL_THUNDER                   = 90771,    // Thunder held: a stack for each 1% of maximum health
        SPELL_STORMSTEP                 = 90773,    // while Thunder holds any (the dodge and parry: the roll's hook)
        SPELL_THUNDER_STRIKE            = 90774,    // the releases' strike (it was the echo)
        SPELL_THUNDER_STRIKE_BURST      = 90775,    // Thunder Clap's release about the Hero (its look)
        SPELL_THUNDER_WARD              = 90776,    // the released Thunder (it was Sheltering Reverberation)
        SPELL_DEAFENING_PEAL            = 90777,    // attack speed 4% slower
        SPELL_COMMANDING_THUNDER        = 90778,    // Revenge's target deals the Hero 3% less
        SPELL_THUNDER_MODIFIER_FIRST    = 93200,    // + slot * 5 + choice (90780-90788 retired)
        SPELL_THUNDERFIELD              = 93215,    // the field laid on the ground (its look)
        // 90772 (the field about the Hero), 93216 (Thunder Burst), 93217 (Stormheart's strike) and 93222 (Tidal
        // Shield's absorb) went with the echo.
        SPELL_FLAME_ECHO                = 93218,    // its tick 93219
        SPELL_FLAME_ECHO_TICK           = 93219,
        SPELL_FROST_ECHO                = 93220,
        SPELL_FROST_ECHO_SLOW           = 93221,

        SPELL_RUNE_WELLSPRING           = 90790,
        SPELL_WELLSPRING_HEAL           = 90792,    // the additional jump
        SPELL_TIDAL_SHELTER             = 90793,
        SPELL_RENEWING_CURRENT          = 90794,
        SPELL_WELLSPRING_JUMP           = 90795,    // the jump's bolt, its look
        SPELL_WELLSPRING_MODIFIER_FIRST = 93175,    // + slot * 5 + choice (90800-90808 retired)
        SPELL_WELLSPRING_MARK           = 93190,    // the Wellspring on the Hero's Riptide target
        SPELL_FLOWING_WATERS            = 93191,
        SPELL_WIDENING_WATERS           = 93192,
        SPELL_RIPTIDE_SPRING            = 93193,
        SPELL_JADE_CURRENT              = 93194,
        SPELL_SHIELDED_SPRING           = 93195,
        SPELL_RUNE_WANDERING_MIST       = 90810,
        SPELL_WANDERING_MIST            = 90811,
        SPELL_LESSER_ENVELOPING_MIST    = 90812,
        SPELL_ROLLING_MIST              = 90813,
        SPELL_JADE_SHELTER              = 90814,
        SPELL_MIST_MODIFIER_FIRST       = 93125,    // + slot * 5 + choice (90820-90828 retired)
        SPELL_TIDAL_MIST                = 93140,
        SPELL_HOLY_THREAD               = 93141,
        SPELL_EARTHEN_COCOON            = 93142,
        SPELL_LINGERING_MIST            = 93143,    // the rework's: 15% of a Wandering Mist again over 4 sec

        SPELL_RUNE_THREEFOLD_GRAVE      = 90830,
        SPELL_SHARED_BURIAL             = 90831,    // on an enemy in two Graves or more
        SPELL_GRAVE_PESTILENCE_TICK     = 90832,    // the damage over time's ticks (spell_titan_rune_dot)
        SPELL_WAKE_BLEED_TICK           = 90833,
        SPELL_HOLLOW_FLAY_TICK          = 90834,
        SPELL_FROZEN_GRAVE              = 90838,    // the Graves' damage
        SPELL_GRAVE_CHILL               = 90839,
        SPELL_PLAGUED_GRAVE             = 90840,
        SPELL_GRAVE_PESTILENCE          = 90841,
        SPELL_CRIMSON_GRAVE             = 90842,
        SPELL_CRIMSON_WARD              = 90843,
        SPELL_GRAVE_WARD                = 90844,    // Grave Ward's heal
        SPELL_GRAVE_GROUND_FIRST        = 90845,    // the Graves on the ground: + Grave
        SPELL_CRIMSON_MARCH             = 90848,    // the first draft's March of the Dead (on the Hero): removed
        SPELL_GRAVE_MODIFIER_FIRST      = 90850,    // + slot * 3 + choice

        SPELL_RUNE_UNBROKEN_ONSLAUGHT   = 90860,
        SPELL_WEAPON_WAKE               = 90861,    // the wake's attack
        SPELL_WAKE_BLEED                = 90862,
        SPELL_WAKE_GROUND               = 90863,    // the wake on the ground
        SPELL_WAKE_AFTERSHOCK           = 90864,
        SPELL_SECOND_WIND               = 90865,
        SPELL_BATTLEFIELD_CLAIM         = 90866,    // Battlefield Claim's mark: slowed, more damage from the Hero
        SPELL_ONSLAUGHT_MODIFIER_FIRST  = 90880,    // + slot * 3 + choice

        SPELL_RUNE_DAWNBOUND_CRUSADER   = 90890,
        SPELL_DAWN_VOW                  = 90891,    // the vow (taught in Beacon of Light's place)
        SPELL_DAWN_VOWED                = 90892,    // on the vowed ally
        SPELL_DAWN_ECHO_HEAL            = 90894,
        SPELL_DAWN_ECHO_DAMAGE          = 90895,
        SPELL_DAWN_BOLT                 = 90896,    // its look: Holy Shock's, harmful
        SPELL_DAWN_BOLT_HEAL            = 90897,    // and helpful
        SPELL_SUNBURST                  = 90898,    // Sunburst's look
        SPELL_SACRED_GROUND             = 90899,
        SPELL_RADIANT_WARD              = 90900,
        SPELL_DAWN_MODIFIER_FIRST       = 93275,    // + slot * 5 + choice (90910-90918 retired)
        SPELL_DAWN_MARK                 = 93290,    // Judgment's mark
        SPELL_CRUSADERS_FLAME           = 93291,
        SPELL_DAWNFIRE                  = 93292,    // Frostfire Dawn's id, its strike Holy now
        SPELL_DAWN_AFTERIMAGE           = 93293,    // Steadfast, on the vowed ally
        SPELL_BEACON_OF_LIGHT           = 53563,

        SPELL_RUNE_HOLLOW_CONGREGATION  = 90920,
        SPELL_HOLLOW_ECHO               = 90921,    // on the echo: its look, no threat
        SPELL_HOLLOW_FLAY               = 90922,
        SPELL_HOLLOW_BOLT               = 90923,
        SPELL_HOLLOW_SCREAM             = 90924,
        SPELL_HOLLOW_LAST_WORD          = 90925,
        SPELL_HOLLOW_MEND               = 90926,    // Renewed Witness's heal (Shadow Mend's, retired)
        // 90940-90948: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_SHATTERED_SUN        = 90950,
        SPELL_SUNSHARD                  = 90951,
        SPELL_FROZEN_CORE               = 90952,    // Frozen Core's slow
        SPELL_FRACTURE                  = 90953,
        SPELL_FRACTURE_LOOK             = 90954,    // a ring of ice about where it breaks
        SPELL_COLLAPSE                  = 90955,
        SPELL_COLLAPSE_LOOK             = 90956,
        SPELL_SCALDING_GROUND           = 90957,
        SPELL_SUN_MODIFIER_FIRST        = 93250,    // + slot * 5 + choice (90970-90978 retired)
        SPELL_BROKEN_CORE               = 93265,
        SPELL_LUNAR_SHARD               = 93266,
        SPELL_STORM_SHARD               = 93267,
        SPELL_CORE_LANCE                = 93268,    // Ice Lance on a Broken Core
        SPELL_SHATTERING_LANCE          = 93269,    // the next Fireball's cast 20% quicker
        // 93270: Icy Shelter's absorb, retired (Frostfire Collapse took its place)
        SPELL_SOLAR_ANCHOR              = 93271,    // the anchored shards' ground
        SPELL_FROSTFIRE_BOLT            = 44614,    // first rank (a Hero's from 55)

        SPELL_RUNE_SPECTRAL_BLADE       = 90980,
        SPELL_PHANTOM_STRIKE            = 90981,    // cannot crit
        SPELL_OPEN_WOUND                = 90983,
        SPELL_OPEN_WOUND_TICK           = 90984,
        SPELL_VANISHING_ACT             = 90985,
        SPELL_MARKED_FOR_MURDER         = 90986,
        SPELL_PHANTOM_RUSH              = 90987,    // Energy regenerating twice as fast, 8 sec
        SPELL_PHANTOM_FORM              = 90988,    // on the phantom: Shadow Dance's wisps, a shadow at its feet
        SPELL_PHANTOM_VANISH            = 90989,    // the phantom arriving and leaving: Vanish's puff
        // 91120-91128: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_WILD_HUNT            = 91130,
        SPELL_SPECTRAL_BEAST            = 91131,    // on the beast: its look, no threat
        SPELL_SPECTRAL_BITE             = 91132,
        SPELL_GHOSTFANG                 = 91133,
        SPELL_GHOSTFANG_TICK            = 91134,
        SPELL_FINAL_POUNCE              = 91136,
        SPELL_HUNT_MODIFIER_FIRST       = 93150,    // + slot * 5 + choice (91150-91158 retired)
        SPELL_FROSTFANG                 = 93165,
        SPELL_STORM_HUNT                = 93166,
        SPELL_HEALING_COMPANION         = 93167,
        SPELL_MEND_PET                  = 136,      // first rank

        SPELL_RUNE_ARCANE_MIND          = 91200,
        SPELL_ARCANE_INSIGHT            = 91201,
        SPELL_INSIGHT_MISSILE           = 91202,
        SPELL_ARCANE_ECHO               = 91203,
        SPELL_ARCANE_ECHO_TICK          = 91204,
        SPELL_MIND_UNBOUND              = 91205,    // Insight 3 or more: its look
        SPELL_MENTAL_RESERVES           = 91206,    // Arcane Blast 30% more
        // 91207: Unbound Mind's own Arcane Missiles, retired (it fires only its Insight missiles now)
        SPELL_CHANNEL_INSIGHT           = 91208,    // an empowered channel's own missile: the rune's
        // 91210-91218: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_SPLINTERED_CROWN     = 91220,
        SPELL_ICICLE                    = 91221,
        SPELL_FROST_CROWN               = 91222,    // on the Hero: a stack an Icicle waiting
        // 91223: Splinter Volley's quickening, retired
        SPELL_FROST_WOUND               = 91224,
        SPELL_FROST_WOUND_TICK          = 91225,
        SPELL_PERMAFROST                = 91226,    // Permafrost's slow (Winter's Grasp's, retired)
        SPELL_COLD_FRONT                = 91227,
        SPELL_ICE_SPLINTER              = 91228,    // a fragment, a pierce, a seeking shard
        // 91230-91238: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_PHOENIX_WAKE         = 91240,
        SPELL_PHOENIX_EMBER             = 91241,
        SPELL_PHOENIX_FLIGHT            = 91242,
        SPELL_PHOENIX_FORM              = 91243,    // on the phoenix: no threat
        SPELL_SCORCHED_EARTH            = 91244,
        SPELL_SCORCHED_EARTH_TICK       = 91245,
        SPELL_CLINGING_EMBERS           = 91246,
        SPELL_CLINGING_EMBERS_TICK      = 91247,
        SPELL_REBIRTH                   = 91248,
        SPELL_ASHEN_FLOCK               = 91249,
        // 91250-91258: its first 9 markers, retired (the Extended Options' block, below)
        SPELL_REBIRTH_LOOK              = 91259,

        SPELL_RUNE_ASTRAL_HORIZON       = 91260,
        SPELL_ORB_FORM                  = 91261,    // on the Orb: no threat
        SPELL_ORB_BOLT                  = 91262,
        SPELL_WANDERING_STAR            = 91263,
        SPELL_PRISMATIC_LANCE           = 91264,
        SPELL_SUPERNOVA                 = 91265,
        SPELL_ASTRAL_REMNANT            = 91266,
        SPELL_ASTRAL_REMNANT_TICK       = 91267,
        SPELL_ORB_SATELLITE             = 91268,    // Satellite: the Orb circling the Hero (its look)
        SPELL_SUPERNOVA_LOOK            = 91269,
        // 91270-91278: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_GUIDING_LIGHT        = 91280,
        SPELL_GUIDING_STAR              = 91281,
        SPELL_STAR_PULSE                = 91282,
        SPELL_STAR_ARRIVAL              = 91283,
        SPELL_STAR_FLIGHT               = 91284,    // its look on the way, from one bearer to the next
        SPELL_SHELTERING_LIGHT          = 91285,
        SPELL_GENTLE_PASSAGE            = 91286,
        SPELL_AFTERGLOW                 = 91287,
        SPELL_PARTING_GRACE             = 91288,
        SPELL_PARTING_GRACE_SPEED       = 91289,
        // 91290-91298: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_ELUNES_GUARDIAN      = 91300,
        SPELL_OWL_DIVE                  = 91301,
        SPELL_LUNAR_WOUND               = 91302,
        SPELL_LUNAR_WOUND_TICK          = 91303,
        SPELL_SWIFT_JUDGMENT            = 91304,    // the next Starfire 10% faster
        SPELL_WATCHFUL_FLIGHT           = 91305,    // the next Starfire 20% cheaper
        SPELL_GUIDING_WINGS             = 91306,    // the next Starfire instant
        SPELL_GUIDING_WINGS_SPEED       = 91307,
        SPELL_TWILIGHT_HUNT             = 91308,    // on the owl's victim: the next Wrath 25% more
        // 91310-91318: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_ASTRAL_CONVERGENCE   = 91320,
        SPELL_SUNLIGHT                  = 91321,
        SPELL_MOONLIGHT                 = 91322,
        SPELL_LUNAR_COLLISION           = 91323,
        SPELL_SOLAR_FLARE               = 91324,
        SPELL_ASTRAL_RUPTURE            = 91325,
        SPELL_ASTRAL_RUPTURE_TICK       = 91326,
        SPELL_STEADY_ORBIT              = 91327,    // the next Wrath or Starfire 40% faster
        SPELL_LUNAR_DOMINANCE           = 91328,    // the next Starfire 50% faster and cheaper
        SPELL_EVENTIDE                  = 91329,
        SPELL_EVENTIDE_TICK             = 91339,    // (91330-91338: its first 9 markers, retired)

        SPELL_RUNE_URSOCS_CHAMPION      = 91340,
        SPELL_URSOCS_GUARD              = 91341,
        SPELL_URSOC_BLOW                = 91342,
        SPELL_URSOC_BLOW_LOOK           = 91343,
        SPELL_LASTING_STAND             = 91344,
        SPELL_MOVING_MOUNTAIN           = 91345,
        SPELL_ENDURING_CHAMPION         = 91346,
        SPELL_CHALLENGERS_ROAR          = 91347,
        // 91350-91358: its first 9 markers, retired (the Extended Options' block, below)
        SPELL_URSOC_ROAR_LOOK           = 91359,
        SPELL_COLLISION_LOOK            = 91360,    // Astral Rupture: the collision's look, its damage over time

        // The Extended Options (91600 on: 15 markers a rune, + slot * 5 + choice; then its new spells; Astral
        // Convergence 20 ids, the others 25).
        SPELL_CONVERGENCE_MODIFIER_FIRST = 91600,
        SPELL_FLAME_ECLIPSE             = 91615,    // Flame Eclipse's Fire damage
        // 91616-91618: Frozen Eclipse's buff, Insect Renewal's haste and Astral Ward's absorb, retired
        SPELL_LUNAR_AFTERSHOCK          = 91619,    // its strike
        SPELL_PHOENIX_MODIFIER_FIRST    = 91620,
        SPELL_PHOENIX_BURN              = 91635,    // its tick 91636
        SPELL_PHOENIX_BURN_TICK         = 91636,
        SPELL_PHOENIX_ERUPTION          = 91637,    // crossing the Hero's Flame Shock target
        // 91638: Flamekeeper's strike, retired (it raises the phoenix's strike now)
        SPELL_BLAZING_PATH              = 91639,
        SPELL_HOT_PURSUIT               = 91640,    // the next phoenix's host hit 25% more
        // 91641: Emberguard's absorb, retired (Phoenix Nest took its place)
        SPELL_PHOENIX_NEST              = 91642,    // the nest's ground
        SPELL_PHOENIX_NEST_TICK         = 91643,
        SPELL_HORIZON_MODIFIER_FIRST    = 91645,
        SPELL_ORB_LAUNCH                = 91660,    // the Orb's hit as it is set loose
        SPELL_ORB_PULSE                 = 91661,    // Arcane Explosion near it
        SPELL_ORBITAL_LIGHTNING         = 91662,
        // 91663: Astral Shelter's absorb, retired (Binary Star took its place)
        SPELL_DISTANT_SPARK             = 91664,    // the Orb's flare
        SPELL_ORB_BURST                 = 91665,    // a bolt bursting about its target
        SPELL_UNSTABLE_ORB              = 91666,
        SPELL_MIND_MODIFIER_FIRST       = 91670,
        SPELL_MIND_FLOW                 = 91685,    // after an empowered channel: the next Arcane Blast instant
        SPELL_STORM_CONDUIT_CHARGE      = 91686,    // the next Insight volley 50% more
        SPELL_STARFALL_EQUATION         = 91687,    // the next Arcane Blast 50% more
        SPELL_ARCANE_CHARGE             = 91688,
        SPELL_SHOCKING_CLARITY          = 91689,
        SPELL_ARCANE_CHARGED            = 91690,    // Arcane Charge: the next Arcane Blast or Explosion strikes too
        SPELL_GUIDING_MODIFIER_FIRST    = 91695,
        SPELL_GUIDING_TRAIL             = 91710,    // the heal over time the star leaves on a Renew target
        SPELL_GUIDING_WARD              = 91711,    // Greater Heal's redirect: the absorb
        SPELL_BLADE_MODIFIER_FIRST      = 91720,
        SPELL_PHANTOM_WOUND             = 91735,    // its tick 91736
        SPELL_PHANTOM_WOUND_TICK        = 91736,
        SPELL_FROST_PHANTOM             = 91737,
        SPELL_FLAME_PHANTOM             = 91738,
        SPELL_CORRUPTED_BLADE           = 91739,    // its tick 91740
        SPELL_CORRUPTED_BLADE_TICK      = 91740,
        SPELL_RESTORING_PHANTOM         = 91741,
        SPELL_PHANTOM_OPENING           = 91742,    // the next Sinister Strike 10 Energy cheaper
        SPELL_FATAL_OPENING             = 91743,    // the next builder 10 Energy cheaper
        SPELL_BLEEDING_FOLLOW           = 91744,    // the next Sinister Strike 20% more
        SPELL_OWL_MODIFIER_FIRST        = 91745,
        SPELL_MOONLIT_PREY              = 91760,
        SPELL_OWL_RETURN                = 91761,
        SPELL_FROSTFEATHER              = 91762,    // the dive's Frost half, and the burst
        // 91763: Winter's Blessing's Moonfrost, retired (Elune's Chosen in its place)
        SPELL_EXPOSED_PREY              = 91764,
        SPELL_HOLLOW_MODIFIER_FIRST     = 91770,
        SPELL_CROWN_MODIFIER_FIRST      = 91795,
        SPELL_CROWN_FROSTBITE           = 91810,
        SPELL_COLD_SNAP                 = 91811,    // the next Frostbolt 25% faster
        SPELL_GATHERING_BLIZZARD        = 91812,    // the next Ice Lance an Icicle more a stack
        SPELL_DEEP_FREEZE               = 91813,    // the next Frostbolt 40% more
        SPELL_DUELIST_MODIFIER_FIRST    = 91820,
        SPELL_LOADED_STEEL              = 91835,    // the next Sabre Slash 15% more and a second enemy
        SPELL_LOADED_POWDER             = 91836,    // the next Pistol Shot explodes
        SPELL_POWDER_BLAST              = 91837,
        SPELL_STORM_PISTOL              = 91838,
        SPELL_MARKED_SHOT               = 91839,    // the next Sabre Slash 25% more
        SPELL_FROZEN_POWDER             = 91840,
        SPELL_CUT_AND_RUN               = 91841,
        SPELL_HEALING_POWDER            = 91842,
        SPELL_ARCANE_POWDER             = 91843,    // the next Pistol Shot 25% more
        SPELL_DEAD_AIM                  = 91844,    // Eviscerate's: the next Pistol Shot more (a stack a 5%)
        SPELL_EMBERS_MODIFIER_FIRST     = 91845,
        SPELL_SEARING_SHRED             = 91860,
        SPELL_FROZEN_EMBERS             = 91861,
        SPELL_PHOENIX_CLAWS             = 91862,
        SPELL_PHOENIX_SCAR              = 91863,
        SPELL_HEALING_FLAME             = 91864,
        SPELL_WHITEFANG_MODIFIER_FIRST  = 91870,
        SPELL_STORMFANG                 = 91885,
        SPELL_FLAMEFANG                 = 91886,
        SPELL_LINGERING_FROST           = 91887,    // the next Shred 15% more
        SPELL_CLAWING_COLD              = 91888,    // the next Shred 10 Energy cheaper
        SPELL_MENDING_FANG              = 91889,
        SPELL_URSOC_MODIFIER_FIRST      = 91895,
        SPELL_URSOCS_MARK               = 91910,
        SPELL_RENDING_MAUL              = 91911,    // its tick 91912
        SPELL_RENDING_MAUL_TICK         = 91912,
        SPELL_EARTHEN_FURY              = 91913,    // Earth Shock's: the next impact
        SPELL_THUNDERBEAR               = 91914,
        SPELL_BEARS_MOMENTUM            = 91915,    // the next Maul 20% more
        SPELL_URSOC_MEND                = 91916,
        SPELL_SHIELDING_ROOTS           = 91917,
        // 91918 was Ursoc's Challenge's debuff (the mark's cut, UrsocTakenShare, took its place).
        SPELL_URSOC_NATURE              = 91919,    // the impact's Nature half
        // The Extended Options continue at 93000 (91920 on is full): 25 ids a rune, Red Communion 93000 and the
        // Primal Worldwarden 93025 (tank_runes.cpp), the Sanctified Paragon 93050, the Stormreaver 93075.
        SPELL_PARAGON_MODIFIER_FIRST    = 93050,
        SPELL_PARAGON_JUDGMENT          = 93065,    // Judgment in the aura: a share of its tick
        SPELL_PARAGON_MEND              = 93066,    // Holy Shock's second heal, Healing Light's Flash Heal
        SPELL_DAWNWARD                  = 93067,
        SPELL_RIGHTEOUS_WARD            = 93068,    // Shield of Righteousness in the aura: the absorb
        SPELL_STORMREAVER_MODIFIER_FIRST = 93075,
        // Its redesign (93090 on; Storm Surge, Frozen Front, Stormhammer, Warstorm and Static Strike, retired, had
        // 93090-93095).
        SPELL_MOLTEN_CHARGE             = 93090,    // the next Lava Lash 40% more
        SPELL_THUNDERBOMB               = 93091,    // Stormstrike's place with Thunderbomb
        SPELL_THUNDERBOMB_BLAST         = 93092,
        SPELL_MAGMA_BREAKER             = 93093,    // Lava Lash's place with Magma Breaker
        SPELL_MAGMA_BREAKER_HIT         = 93094,
        SPELL_STORMBRINGER              = 93095,    // Stormstrike reset: the next one free
        SPELL_TEMPO                     = 93096,
        SPELL_CINDER_ECHO               = 93097,
        SPELL_THUNDERBOMB_BURST_LOOK    = 93098,    // its burst's look (retail's bomb impact, Thunderstorm's ring)
        SPELL_BURNING_RAKE              = 91865,    // the next Burning Claws 30% more
        SPELL_HOLLOW_PATCH              = 91785,    // its tick 91786
        SPELL_HOLLOW_PATCH_TICK         = 91786,
        SPELL_MOONLIT_CONGREGATION      = 91787,
        SPELL_DEVOURING_COMMAND         = 91788,

        // The Duelist (91370 on: its taught abilities first) and the Stormreaver (91400 on); their markers 10 on
        // from each rune.
        SPELL_SABRE_SLASH               = 91370,    // Sinister Strike while the Duelist is bound
        SPELL_BROADSIDE                 = 91371,    // the finisher it teaches
        SPELL_BROADSIDE_BLAST           = 91372,
        SPELL_BROADSIDE_LOOK            = 91373,    // the last blast's great explosion, on its target
        SPELL_RUNE_DUELIST              = 91380,
        SPELL_OPENING_SHOT              = 91381,    // Pistol Shot ready (8 sec)
        SPELL_PISTOL_SHOT            = 91382,    // the action the rune teaches
        SPELL_PISTOL_DAMAGE          = 91383,
        SPELL_SERRATED_EDGE             = 91384,    // its bleed; 91385 the tick
        SPELL_SERRATED_EDGE_TICK        = 91385,
        // 91386: Rapid Shots, retired (91387-91389 too)
        // 91390-91398: its first 9 markers, retired (the Extended Options' block, below)
        SPELL_SABRE_STRIKE              = 91399,    // Sweeping Steel's and Press the Advantage's hits
        SPELL_RUNE_STORMREAVER          = 91400,
        SPELL_STORMFRONT                = 91401,
        SPELL_STORMFRONT_PULSE          = 91402,
        SPELL_ERUPTION                  = 91403,    // 91403 and 91404 were Thunderlash's
        SPELL_ECHOING_STRIKE            = 91404,
        SPELL_WHITE_HOT_BURN            = 91405,    // its tick 91406
        SPELL_WHITE_HOT_TICK            = 91406,
        SPELL_STORM_DISCHARGE           = 91407,
        SPELL_RIDE_THE_LIGHTNING        = 91408,    // 20% melee haste
        // 91410-91418: its first 9 markers, retired (the Extended Options' block, 93075)
        SPELL_STORMSTRIKE               = 17364,
        SPELL_STORMSTRIKE_MAIN_HAND     = 32175,    // its hits
        SPELL_STORMSTRIKE_OFF_HAND      = 32176,
        SPELL_LAVA_LASH                 = 60103,

        // Ember's Wrath (91420 on) and Whitefang (91440 on); their markers 11 on from each first. 91420 and 91440,
        // the Cat Form copies of Fire Blast and Icy Touch they first taught, are retired: the Hero's own spells work
        // in Cat Form now, at their own costs.
        SPELL_CAT_FIRE_BLAST            = 91420,
        SPELL_CINDER_WOUND              = 91421,    // its tick 91422, every 2 sec
        SPELL_CINDER_WOUND_TICK         = 91422,
        SPELL_CINDER_WOUND_SPREAD       = 91423,    // Cinder Swipe's: half a wound, never spread again
        SPELL_WILD_EMBERS               = 91424,
        SPELL_BLAZING_RAKE              = 91425,
        SPELL_MOLTEN_BITE               = 91426,
        SPELL_FLAMEBOUND                = 91427,    // speed
        SPELL_FLAMEBOUND_DISCOUNT       = 91428,    // the next Rake or Mangle 10 Energy back
        SPELL_RUNE_EMBERS_WRATH         = 91430,
        // 91431-91439: its first 9 markers, retired (the Extended Options' block, below)
        SPELL_CAT_ICY_TOUCH             = 91440,
        SPELL_FROZEN_PREY               = 91441,    // the primary mark
        SPELL_FROZEN_PREY_PACK          = 91442,    // Pack Frost's: 60% and never spread again
        SPELL_FANG_SHATTER              = 91443,
        SPELL_WINTER_WOUND              = 91444,    // its tick 91445
        SPELL_WINTER_WOUND_TICK         = 91445,
        SPELL_PURSUING_CHILL            = 91446,    // speed
        SPELL_SNOWBLIND_SLOW            = 91447,
        SPELL_SNOWBLIND                 = 91448,    // dodge
        SPELL_FROZEN_TRAIL              = 91449,    // the patch's look
        SPELL_RUNE_WHITEFANG            = 91450,

        // The Hungering Rift (93300 on: the rune, its 15 markers, its spells).
        SPELL_RUNE_HUNGERING_RIFT       = 93300,
        SPELL_RIFT_MODIFIER_FIRST       = 93301,    // + slot * 5 + choice
        SPELL_HUNGERING_RIFT            = 93316,    // on its host
        SPELL_RIFT_LASH                 = 93317,
        SPELL_LINGERING_TORMENT         = 93318,    // its tick 93319
        SPELL_LINGERING_TORMENT_TICK    = 93319,
        SPELL_LAST_GASP                 = 93320,
        SPELL_HELLMAW                   = 93321,
        SPELL_DOOM_ECHO                 = 93322,
        // 93323: Siphon Conduit's heal, retired by the rework (Seeded Ground in its place)
        SPELL_COLLAPSING_RIFT           = 93324,
        SPELL_SEED_OF_CORRUPTION        = 27243,
        // Howling North (93325 on).
        SPELL_RUNE_HOWLING_NORTH        = 93325,
        SPELL_NORTH_MODIFIER_FIRST      = 93326,
        SPELL_NORTHWIND                 = 93341,    // the mark (the gale about it)
        SPELL_RIMEBLADE                 = 93342,
        SPELL_NORTH_WIND                = 93343,    // Frost Strike's added Frost
        SPELL_NORTH_FIELD               = 93344,    // the frozen ground
        SPELL_NORTH_FIELD_TICK          = 93345,
        SPELL_FROZEN_GROUND             = 93346,    // its slow
        SPELL_RIME_SHARDS               = 93347,
        SPELL_HORN_OF_THE_NORTH         = 93348,
        SPELL_HOWLING_STORM             = 93349,
        SPELL_NORTHWIND_GALE            = 93350,    // the gale's tick
        SPELL_ICY_WOUND                 = 93351,    // its tick 93352
        SPELL_ICY_WOUND_TICK            = 93352,
        SPELL_NORTHERN_ENDURANCE        = 93353,
        SPELL_GALE_FORCE                = 93354,    // on the Hero: its stacks
        // Trueshot (93360 on).
        SPELL_RUNE_TRUESHOT             = 93360,
        SPELL_TRUESHOT_MODIFIER_FIRST   = 93361,
        SPELL_TRUESHOT                  = 93376,    // in Aimed Shot's place, 1.5 sec
        SPELL_TRUESHOT_STEADY           = 93377,    // Steady Aim's, 2.5 sec
        SPELL_EXPOSED_TARGET            = 93378,
        SPELL_TRUESHOT_PIERCE           = 93379,    // the pierce and Marked Ricochet's bounces
        SPELL_ARCANE_PAYLOAD            = 93380,
        SPELL_VENOM_ARROW               = 93381,
        SPELL_TRUESHOT_SHOT             = 93382,    // the shot itself (ranged: the Hero's crit, armor); once Concussive
        SPELL_AIM                       = 93383,    // stacks; once Hunter's Mobility
        SPELL_STEADY_RECOVERY           = 93384,
        SPELL_DEADEYE                   = 93385,    // the shot's crit, for its cast; once Mending Aim's heal
        // Scarlet Benediction (93400 on; its redesign's 93386-93399 and 93420-93423).
        SPELL_RUNE_SCARLET_BENEDICTION  = 93400,
        SPELL_SCARLET_MODIFIER_FIRST    = 93401,
        SPELL_SCARLET_BLOOM             = 93416,    // Scarlet Bloom's, on Renew's (or Reversion's) target
        SPELL_SCARLET_ECHO_HEAL         = 93417,    // an Echo's repeat
        SPELL_ANOMALY_SHIELD            = 93418,    // Temporal Anomaly's absorb
        SPELL_LINGERING_LIGHT           = 93419,    // heal over time
        SPELL_SCARLET_ECHO              = 93386,    // on the ally
        SPELL_BENEDICTION               = 93387,    // the Hero's stacks
        SPELL_CRIMSON_BURST             = 93388,
        SPELL_VERDANT_EMBRACE           = 93389,    // Binding Heal's or Divine Favor's place
        SPELL_VERDANT_EMBRACE_HEAL      = 93390,
        SPELL_REVERSION                 = 93391,    // Renew's place
        SPELL_REVERSION_HOT             = 93392,
        SPELL_DREAM_BREATH              = 93393,    // Prayer of Healing's place
        SPELL_DREAM_BREATH_HEAL         = 93394,
        SPELL_DREAM_BREATH_HOT          = 93395,
        SPELL_SPIRITBLOOM               = 93396,    // Greater Heal's or Holy Light's place
        SPELL_SPIRITBLOOM_PRIEST        = 93397,    // its heal as Greater Heal (the Priest's talents)
        SPELL_STASIS_PRIEST             = 93398,    // Flash Heal and Greater Heal instant
        SPELL_SCARLET_BLOOM_HEAL        = 93399,
        SPELL_ANOMALY_LOOK              = 93420,    // the bubble's
        SPELL_STASIS_PALADIN            = 93421,    // Holy Light and Flash of Light instant
        SPELL_SPIRITBLOOM_PALADIN       = 93422,    // its heal as Holy Light (the Paladin's talents)
        SPELL_REVERSION_SURGE           = 93423,    // Reversion's second tick below half health
        SPELL_HOLY_LIGHT                = 635,
        SPELL_FLASH_OF_LIGHT            = 19750,
        SPELL_DIVINE_FAVOR              = 20216,
        // The Evergrove (93425 on).
        SPELL_RUNE_EVERGROVE            = 93425,
        SPELL_GROVE_MODIFIER_FIRST      = 93426,
        SPELL_SECOND_REJUVENATION       = 93441,    // then Third, Fourth
        SPELL_GROVE_SHELTER             = 93444,
        SPELL_OVERGROWTH                = 93445,
        // Iron Reckoning (93450 on).
        SPELL_RUNE_IRON_RECKONING       = 93450,
        SPELL_IRON_MODIFIER_FIRST       = 93451,
        SPELL_IRON_BULWARK              = 93466,
        SPELL_IRON_IMPACT               = 93467,
        SPELL_RENDING_IMPACT            = 93468,    // its tick 93469
        SPELL_RENDING_IMPACT_TICK       = 93469,
        SPELL_SHIELDED_ADVANCE          = 93470,
        SPELL_SHIELDED_ADVANCE_WARD     = 93471,
        SPELL_IRON_MENDING              = 93472,
        SPELL_COMMANDING_FORCE          = 93473,    // the impact's enemies deal the Hero 4% less
        // The new runes (93600 on, 30 ids a rune by its number: its aura, its 15 markers, its spells).
        // The Crimson Tempo.
        SPELL_RUNE_CRIMSON_TEMPO        = 93600,
        SPELL_TEMPO_MODIFIER_FIRST      = 93601,
        SPELL_TEMPO_BEAT                = 93616,    // the Hero's Beats: 5% Physical damage a stack
        SPELL_TEMPO_REPEAT              = 93617,    // a repeat's red flash
        SPELL_CRESCENDO_WAVE            = 93618,
        SPELL_BLOODIED_CRESCENDO        = 93619,    // its tick 93620
        SPELL_BLOODIED_CRESCENDO_TICK   = 93620,
        SPELL_SWEEPING_RHYTHM           = 93621,
        SPELL_TEMPO_SECOND_WIND         = 93622,
        SPELL_CRESCENDO_RING            = 93623,    // Thunder Clap's ring as the Crescendo lands
        SPELL_EXECUTIONERS_CRESCENDO    = 93624,    // the next Execute at any health, free, 80% more
        // The Festering Host.
        SPELL_RUNE_FESTERING_HOST       = 93630,
        SPELL_HOST_MODIFIER_FIRST       = 93631,
        SPELL_HUSK_SWING                = 93646,
        SPELL_HUSK_BURST                = 93647,
        SPELL_HUSK_FORM                 = 93648,    // on the Husk: its plague tint
        SPELL_HUSK_CLOUD                = 93649,    // the burst's cloud
        SPELL_BLIGHTED_BURST            = 93650,    // its tick 93651
        SPELL_BLIGHTED_BURST_TICK       = 93651,
        SPELL_EBON_PLAGUE               = 93652,
        SPELL_HUSK_COUNT                = 93653,    // on the Hero: a stack a Husk
        SPELL_ANTI_MAGIC_FEAST          = 93654,
        // The Returning Glaive.
        SPELL_RUNE_RETURNING_GLAIVE     = 93660,
        SPELL_GLAIVE_MODIFIER_FIRST     = 93661,
        SPELL_RECALL_GLAIVE             = 93676,    // in Throw Glaive's place while a glaive is buried
        SPELL_ANCHORED                  = 93677,    // on the enemy: a stack a Charge
        SPELL_GLAIVE_RECALL             = 93678,
        SPELL_SEARING_ANCHOR            = 93679,
        SPELL_RENDING_RECALL            = 93680,    // its tick 93681
        SPELL_RENDING_RECALL_TICK       = 93681,
        SPELL_NOVA_RECALL               = 93682,    // the recall's stun
        // The Condemned.
        SPELL_RUNE_CONDEMNED            = 93690,
        SPELL_CONDEMNED_MODIFIER_FIRST  = 93691,
        SPELL_CONDEMNED                 = 93706,    // the mark
        SPELL_CONDEMNED_WOUND           = 93707,    // on the Condemned: a stack a Wound
        SPELL_CONDEMNED_AXE             = 93708,
        SPELL_BLEEDING_SENTENCE         = 93709,    // its tick 93710
        SPELL_BLEEDING_SENTENCE_TICK    = 93710,
        SPELL_GRIM_RESOLVE              = 93711,
        SPELL_SENTENCE_LOOK             = 93712,
        // The Final Verdict.
        SPELL_RUNE_FINAL_VERDICT        = 93720,
        SPELL_VERDICT_MODIFIER_FIRST    = 93721,
        SPELL_ZEAL                      = 93736,
        SPELL_VERDICT                   = 93737,
        SPELL_CRUSADER_VERDICT_HIT      = 93738,
        SPELL_CRUSADER_VERDICT          = 93739,    // the next Crusader Strike's rider
        SPELL_VERDICT_SENTENCE          = 93740,
        SPELL_BURNING_SENTENCE          = 93741,    // its tick 93744
        SPELL_ZEALOUS_MOMENTUM          = 93742,
        SPELL_EXORCIST_VERDICT          = 93743,    // the next Exorcism instant
        SPELL_BURNING_SENTENCE_TICK     = 93744,
        // The Rising Dragon.
        SPELL_RUNE_RISING_DRAGON        = 93840,
        SPELL_DRAGON_MODIFIER_FIRST     = 93841,
        SPELL_DRAGON_COIL               = 93856,    // the Windwalker strikes 2% more a stack
        SPELL_RISING_DRAGON             = 93857,
        SPELL_COILING_DRAGON            = 93858,    // its tick 93862
        SPELL_DRAGONS_BREATH            = 93859,
        SPELL_BLACKOUT_STRIKE           = 93860,    // the next 2 Blackout Kicks 100% more
        SPELL_SERPENTS_WAKE             = 93861,    // the next Whirling Dragon Punch 50% more
        SPELL_COILING_DRAGON_TICK       = 93862,
        // Their classes' own abilities (first ranks).
        SPELL_OVERPOWER                 = 7384,
        SPELL_SLAM                      = 1464,
        SPELL_WHIRLWIND                 = 1680,
        SPELL_EXECUTE                   = 5308,
        SPELL_EXECUTE_DAMAGE            = 20647,
        SPELL_HEROIC_STRIKE             = 78,
        SPELL_CLEAVE                    = 845,
        SPELL_HAMSTRING                 = 1715,
        SPELL_VICTORY_RUSH              = 34428,
        SPELL_VICTORIOUS                = 32216,
        SPELL_SWEEPING_STRIKES          = 12328,
        SPELL_BLADESTORM                = 46924,
        SPELL_BLADESTORM_SPIN           = 50622,
        SPELL_DEATH_WISH                = 12292,
        SPELL_BERSERKER_RAGE            = 18499,
        SPELL_SCOURGE_STRIKE            = 55090,
        SPELL_PESTILENCE                = 50842,
        SPELL_CORPSE_EXPLOSION          = 49158,
        SPELL_RAISE_DEAD                = 46584,
        SPELL_BONE_SHIELD               = 49222,
        SPELL_UNHOLY_BLIGHT             = 49194,
        SPELL_DEATH_PACT                = 48743,
        SPELL_SUMMON_GARGOYLE           = 49206,
        SPELL_GARGOYLE_STRIKE           = 51963,
        SPELL_GHOUL_CLAW                = 47468,
        SPELL_ANTI_MAGIC_SHELL          = 48707,
        SPELL_FEL_RUSH                  = 90103,
        SPELL_EYE_BEAM_TICK             = 90106,
        SPELL_BLADE_DANCE_STRIKE        = 90107,
        SPELL_BLADE_DANCE_FINAL         = 90108,
        SPELL_VENGEFUL_RETREAT          = 90109,
        SPELL_CHAOS_NOVA                = 90112,
        SPELL_BLUR                      = 90113,
        SPELL_FELBLADE                  = 90117,
        SPELL_FEL_BARRAGE               = 90121,
        SPELL_FEL_BARRAGE_PULSE         = 90122,
        SPELL_EYE_BEAM                  = 90105,
        SPELL_DIVINE_STORM              = 53385,
        SPELL_EXORCISM                  = 879,
        SPELL_HAMMER_OF_WRATH           = 24275,
        SPELL_SEAL_OF_RIGHTEOUSNESS     = 21084,
        SPELL_SEAL_OF_RIGHTEOUSNESS_HIT = 25742,
        SPELL_AVENGING_WRATH            = 31884,
        SPELL_TIGER_PALM                = 90320,
        SPELL_BLACKOUT_KICK             = 90321,
        SPELL_RISING_SUN_KICK           = 90322,
        SPELL_FISTS_OF_FURY             = 90323,
        SPELL_FISTS_OF_FURY_STRIKE      = 90324,
        SPELL_SPINNING_CRANE_KICK       = 90325,
        SPELL_WHIRLING_DRAGON_PUNCH     = 90327,
        SPELL_WHIRLING_DRAGON_STRIKE    = 90328,
        SPELL_STORM_EARTH_AND_FIRE      = 90329,
        SPELL_PRAYER_OF_HEALING         = 596,
        SPELL_BINDING_HEAL              = 32546,
        SPELL_PRAYER_OF_MENDING_BUFF    = 41635,    // its ranks 48110, 48111
        SPELL_HEALING_TOUCH             = 5185,
        SPELL_NOURISH                   = 50464,
        SPELL_TRANQUILITY               = 740,
        SPELL_TRANQUILITY_HEAL          = 44203,
        SPELL_NATURES_SWIFTNESS_DRUID   = 17116,
        SPELL_THORNS                    = 467,
        SPELL_INNERVATE                 = 29166,
        SPELL_LIFEBLOOM_BLOOM           = 33778,
        SPELL_SHIELD_BLOCK              = 2565,
        SPELL_DEVASTATE                 = 20243,
        SPELL_CONCUSSION_BLOW           = 12809,
        SPELL_LAST_STAND                = 12975,
        SPELL_LAST_STAND_AURA           = 12976,
        SPELL_SHIELD_WALL               = 871,
        SPELL_SHOCKWAVE                 = 46968,
        SPELL_CIRCLE_OF_HEALING         = 34861,
        SPELL_GUARDIAN_SPIRIT           = 47788,
        SPELL_REGROWTH                  = 8936,
        SPELL_SWIFTMEND                 = 18562,
        SPELL_WILD_GROWTH               = 48438,
        SPELL_IMMOLATE                  = 348,
        SPELL_HAUNT                     = 48181,
        SPELL_CHAINS_OF_ICE             = 45524,
        SPELL_HUNGERING_COLD            = 49203,
        SPELL_HUNGERING_COLD_FREEZE     = 51209,
        SPELL_BLOOD_PLAGUE              = 55078,
        SPELL_HORN_OF_WINTER            = 57330,
        SPELL_DEATH_AND_DECAY           = 43265,
        SPELL_DEATH_STRIKE              = 49998,
        SPELL_DEATH_STRIKE_HEAL         = 45470,
        SPELL_SERPENT_STING             = 1978,
        SPELL_SILENCING_SHOT            = 34490,
        SPELL_CURSE_OF_AGONY            = 980,
        SPELL_HOWLING_BLAST             = 49184,
        SPELL_OBLITERATE                = 49020,
        SPELL_FROST_STRIKE              = 49143,
        SPELL_MULTI_SHOT                = 2643,
        SPELL_CHIMERA_SHOT              = 53209,
        // 91451-91459: its first 9 markers, retired (the Extended Options' block, below)
        SPELL_FROZEN_TRAIL_TICK         = 91460,
        SPELL_FROZEN_TRAIL_SLOW         = 91461,
        SPELL_FANG_COLD_BLOOD           = 91462,    // the next Ferocious Bite on the victim 20% more
        // The shocks' empowered next strike: Flame Shock's Kindled (Claw: Blazing Strike; Swipe: Fiery Explosion),
        // Frost Shock's Frostbitten (Claw: Frostfang Strike; Swipe, with Glacial Burst: Glacial Burst).
        SPELL_KINDLED                   = 91463,
        SPELL_BLAZING_STRIKE            = 91464,
        SPELL_BLAZING_BLEED             = 91465,    // its tick 91466
        SPELL_BLAZING_BLEED_TICK        = 91466,
        SPELL_FIERY_EXPLOSION           = 91467,
        SPELL_FROSTBITTEN               = 91468,
        SPELL_FROSTFANG_STRIKE          = 91469,
        SPELL_FROSTBITE                 = 91470,    // its tick 91471
        SPELL_FROSTBITE_TICK            = 91471,
        SPELL_FROSTBITE_SLOW            = 91472,
        SPELL_GLACIAL_BURST             = 91473,
        SPELL_GLACIAL_SLOW              = 91474,
        SPELL_FIERY_EXPLOSION_LOOK      = 91475,
        SPELL_GLACIAL_BURST_LOOK        = 91476,
        SPELL_FLAME_SHOCK               = 8050,     // first ranks
        SPELL_FROST_SHOCK               = 8056,
        SPELL_CLAW                      = 1082,
        SPELL_CAT_FORM                  = 768,
        SPELL_RAKE                      = 1822,     // first ranks
        SPELL_RIP                       = 1079,
        SPELL_FEROCIOUS_BITE            = 22568,
        SPELL_MANGLE_CAT                = 33876,
        SPELL_SHRED                     = 5221,
        SPELL_SWIPE_CAT                 = 62078,

        SPELL_EVISCERATE            = 2098,         // first ranks
        SPELL_SINISTER_STRIKE       = 1752,
        SPELL_BACKSTAB              = 53,
        SPELL_HEMORRHAGE            = 16511,
        SPELL_KILL_COMMAND          = 34026,
        SPELL_BESTIAL_WRATH         = 19574,
        SPELL_ARCANE_BLAST          = 30451,        // first ranks
        SPELL_ARCANE_MISSILES       = 5143,
        SPELL_ARCANE_EXPLOSION      = 1449,
        SPELL_ARCANE_BARRAGE        = 44425,
        SPELL_PRAYER_OF_MENDING     = 33076,
        SPELL_PRAYER_OF_MENDING_HEAL = 33110,
        SPELL_FLASH_HEAL            = 2061,
        SPELL_GREATER_HEAL          = 2060,
        SPELL_STARFIRE              = 2912,         // first ranks
        SPELL_WRATH                 = 5176,
        SPELL_BARKSKIN              = 22812,
        SPELL_MOONFIRE              = 8921,
        SPELL_INSECT_SWARM          = 5570,
        SPELL_REJUVENATION          = 774,
        SPELL_EVOCATION             = 12051,
        SPELL_FIRE_WARD             = 543,
        SPELL_FLAMESTRIKE           = 2120,
        SPELL_LAVA_BURST            = 51505,
        SPELL_ARCANE_SHOT           = 3044,
        SPELL_RAPID_FIRE            = 3045,
        SPELL_POWER_WORD_SHIELD     = 17,
        SPELL_RENEW                 = 139,
        SPELL_RIPTIDE               = 61295,
        SPELL_HUNTERS_MARK          = 1130,
        SPELL_CORRUPTION            = 172,
        SPELL_REND                  = 772,
        SPELL_FROST_FEVER           = 55095,
        SPELL_AIMED_SHOT            = 19434,
        SPELL_STEADY_SHOT           = 56641,
        SPELL_DRAIN_SOUL            = 1120,
        SPELL_MANGLE_BEAR           = 33878,
        SPELL_SWIPE_BEAR            = 779,
        SPELL_LIFEBLOOM             = 33763,
        SPELL_CHARGE                = 100,
        SPELL_DEATH_COIL_DK         = 47541,
        SPELL_DEATH_COIL_WARLOCK    = 6789,
        SPELL_DIVINE_SHIELD         = 642,
        SPELL_SHIELD_OF_RIGHTEOUSNESS = 53600,
        SPELL_HOLY_SHOCK_HEAL       = 25914,
        SPELL_BLIZZARD              = 10,
        SPELL_MAUL                  = 6807,
        SPELL_BEAR_FORM             = 5487,
        SPELL_DIRE_BEAR_FORM        = 9634,

        SPELL_ICY_TOUCH             = 45477,        // first ranks
        SPELL_PLAGUE_STRIKE         = 45462,
        SPELL_BLOOD_STRIKE          = 45902,
        SPELL_MORTAL_STRIKE         = 12294,
        SPELL_BLOODTHIRST           = 23881,
        SPELL_CRUSADER_STRIKE       = 35395,
        SPELL_HOLY_SHOCK            = 20473,
        SPELL_JUDGEMENT_OF_LIGHT    = 20271,
        SPELL_JUDGEMENT_OF_WISDOM   = 53408,
        SPELL_JUDGEMENT_OF_JUSTICE  = 53407,
        SPELL_MIND_FLAY             = 15407,
        SPELL_MIND_BLAST            = 8092,
        SPELL_SHADOW_WORD_PAIN      = 589,
        SPELL_CLONE_ME              = 45204,        // a copy of the caster's look (Mirror Image's)
        SPELL_FIREBALL              = 133,
        SPELL_FROSTBOLT             = 116,
        SPELL_PYROBLAST             = 11366,
        SPELL_FIRE_BLAST            = 2136,
        SPELL_SCORCH                = 2948,
        SPELL_ICE_LANCE             = 30455,
        SPELL_FROST_NOVA            = 122,
        SPELL_CONE_OF_COLD          = 120,

        SPELL_CONSECRATION          = 26573,        // first rank
        SPELL_CHAIN_HEAL            = 1064,         // first ranks
        SPELL_EARTH_SHIELD          = 974,
        SPELL_EARTH_SHIELD_HEAL     = 379,
        SPELL_SOOTHING_MIST         = 90300,        // the Monk's (patch_monk.py)
        SPELL_VIVIFY                = 90301,
        SPELL_ENVELOPING_MIST       = 90303,
        SPELL_VIVIFY_SPLASH         = 90310,        // Vivify's on Renewing Mist's allies (monk.cpp)
        SPELL_THUNDER_CLAP          = 6343,         // first ranks
        SPELL_SHIELD_SLAM           = 23922,
        SPELL_REVENGE               = 6572,
        SPELL_LIGHTNING_BOLT        = 403,          // first ranks
        SPELL_CHAIN_LIGHTNING       = 421,
        SPELL_LIGHTNING_SHIELD      = 324,
        SPELL_LIGHTNING_SHIELD_DAMAGE = 26364,

        SPELL_DEMONS_BITE           = 90100,
        SPELL_CHAOS_STRIKE          = 90101,
        SPELL_THROW_GLAIVE          = 90111,
        SPELL_METAMORPHOSIS_DH      = 90116,
        SPELL_METAMORPHOSIS_WARLOCK = 47241,
        SPELL_SHADOW_BOLT           = 686,
        SPELL_INCINERATE            = 29722,
        SPELL_SUMMON_IMP            = 688,
        SPELL_SUMMON_VOIDWALKER     = 697,
        SPELL_SUMMON_SUCCUBUS       = 712,
        SPELL_SUMMON_FELHUNTER      = 691,
        SPELL_SUMMON_FELGUARD       = 30146,
        SPELL_FIREBOLT              = 3110,
        SPELL_FELGUARD_CLEAVE       = 30213,
    };

    // Fel Commandment's modifiers: slot (0 Invocation, 1 Manifestation, 2 Adaptation) x 3 + choice.
    enum Modifier : uint8
    {
        MOD_INFERNAL_PACT, MOD_DEMONIC_ASCENSION, MOD_DREADFIRE_DISCIPLINE,
        MOD_BARRAGE, MOD_SHATTERED_GLAIVE, MOD_FELGUARDS_CALL,
        MOD_METAMORPHIC_BOND, MOD_IMP_LEGION, MOD_PACT_OF_RUIN,
    };

    // The Sanctified Paragon's modifiers: slot (0 Presence, 1 Manifestation, 2 Covenant) x 3 + choice.
    // (Its Extended Options: slot x 5 + choice, the first three of each the ones it had.)
    enum ParagonModifier : uint8
    {
        MOD_BOUNDLESS_SANCTITY, MOD_HALLOWED_FOOTSTEPS, MOD_SEAT_OF_THE_PARAGON, MOD_CONSECRATED_CHARGE,
        MOD_SANCTUARY_MARCH,
        MOD_SANCTIFIED_CONDEMNATION, MOD_MERCIFUL_GROUND, MOD_SHELTER_OF_THE_PARAGON, MOD_RADIANT_JUDGMENT,
        MOD_HEALING_LIGHT,
        MOD_BASTION_OF_FAITH, MOD_WEIGHT_OF_THE_UNWORTHY, MOD_MEASURED_DEVOTION, MOD_DAWNWARD, MOD_PARAGONS_AEGIS,
    };

    // The Sanctified Paragon's Extended Options. Its interactions: Judgment on an enemy in the aura, 50% of a tick
    // more (6 sec apart; Radiant Judgment 100%); a Holy Shock heal on an injured ally in it, 15% of it to another
    // within 8 yards (8 sec apart); Shield of Righteousness on an enemy in it, an absorb of 3% of maximum health for
    // 4 sec (8 sec apart; Paragon's Aegis 4%). Consecrated Charge: after Charge, 4 yards more for 4 sec and the next
    // tick 15% more (12 sec apart); Sanctuary March: Divine Shield, 3 ticks free (60 sec apart); Healing Light: the
    // lowest ally healed for 45% of a tick a second, a Flash Heal on them 30% more (8 sec apart); Dawnward: Holy
    // Shock's second heal also shields for 20% of it (4 sec).
    constexpr uint32 PARAGON_JUDGMENT_EVERY_MS = 6000, PARAGON_SHOCK_EVERY_MS = 8000, RIGHTEOUS_EVERY_MS = 8000;
    constexpr uint32 CHARGE_EVERY_MS = 12000, PARAGON_CHARGE_MS = 4000, MARCH_EVERY_MS = 60000, LIGHT_EVERY_MS = 8000;
    constexpr uint32 DAWNWARD_EVERY_MS = 8000;
    constexpr uint8 MARCH_TICKS = 3;
    constexpr float PARAGON_JUDGMENT = 0.5f, RADIANT_JUDGMENT = 1.0f, PARAGON_SHOCK_SHARE = 0.15f;
    constexpr float PARAGON_SHOCK_RANGE = 8.0f, RIGHTEOUS_PCT = 3.0f, AEGIS_PCT = 4.0f, CHARGE_RADIUS = 4.0f;
    constexpr float CHARGE_TICK = 1.15f, HEALING_LIGHT_SHARE = 0.75f, LIGHT_FLASH = 0.3f, DAWNWARD_SHARE = 0.2f;

    // The Stormbound Conduit's modifiers (its second redesign): slot (0 the Bolt, 1 the Shield, 2 the Release) x 5 +
    // choice; its picks reset (titan_runes_zz_extended_reset7.sql).
    enum StormModifier : uint8
    {
        MOD_BALL_LIGHTNING, MOD_OVERLOAD, MOD_FORKED_CONDUIT, MOD_SUPERCHARGE, MOD_MAELSTROM_CONDUIT,
        MOD_STATIC_FIELD, MOD_REFLUX, MOD_LIGHTNING_ROD, MOD_GALVANIZE, MOD_STORM_BATTERY,
        MOD_STORM_LANCE, MOD_CHAIN_FULMINATION, MOD_CONDUIT_AFTERSHOCK, MOD_OVERFLOW, MOD_STATIC_SURGE,
    };

    // The Stormbound Conduit's tuning (its rework: charge, then dump): a caster's rune, a hybrid's through
    // Maelstrom Weapon. Charging: Lightning Bolt adds a Lightning Shield charge (2 cast instantly, as 5 Maelstrom
    // Weapon stacks make it), Chain Lightning 2 a cast; the shield holds up to 9. Fulmination: Earth Shock releases
    // every charge above 3 at its target, each 25% of the Hero's power (the higher of their Nature spell power and
    // attack power) as Nature damage, the strike 8% stronger for each charge released. Full Charge: at 9, the next
    // Earth Shock is free and its Fulmination 50% stronger. Conduit: Lightning Bolt arcs 20% of its hit to another
    // enemy within 10 yards.
    constexpr uint8 CONDUIT_KEPT = 3, CONDUIT_MOST = 9, OVERFLOW_MOST = 12, CHAIN_CHARGES = 2;
    constexpr float FULMINATION_POWER = 0.25f, FULMINATION_STEP = 0.08f, FULL_CHARGE = 1.5f, OVERFLOW_FULL = 1.75f;
    constexpr float ARC_RANGE = 10.0f, CONDUIT_ARC = 0.2f;
    // Its options. The Bolt: Ball Lightning (Lightning Bolt's place: a slow orb, zapping the nearest enemy within 8
    // yards for 10% of power every 0.5 sec on its way, then bursting for 38% on its target and half that on the
    // others within 8 yards; 2 charges), Overload (25%: the bolt again at half, a charge more), Forked Conduit
    // (Lightning Bolt 20% more; 2 arcs, 40% each), Supercharge (Chain Lightning 1 more charge an enemy it hits),
    // Maelstrom Conduit (Lightning Bolt 2 charges, and one for each Maelstrom Weapon stack it spends). The Shield:
    // Static Field (6 charges or more: a zap at an enemy within 10 yards every 2 sec in combat, 30% of power,
    // nothing spent), Reflux (each charge gained past full released at once at the Hero's target, 40% of power),
    // Lightning Rod (Earth Shock or Storm Lance marks its target 6 sec: Lightning Bolts at it 1 charge more),
    // Galvanize (3% more Nature damage a charge over 3), Storm Battery (a charge every 3 sec in combat). The
    // Release: Storm Lance (Earth Shock's place: a lance 30 yards long, 20% of power and 10% more of power a charge
    // held on its target, a quarter of that to up to 4 others in its line; no charges spent), Chain Fulmination (20%
    // more, and 30% of it to 2 more within 10 yards), Aftershock (40% of the Fulmination again over 6 sec), Overflow
    // (12 charges; Full Charge 75% more), Static Surge (5 charges or more released: the next Lightning Bolt instant).
    constexpr float BALL_ZAP = 0.1f, BALL_BURST = 0.38f, BALL_OTHERS = 0.5f, BALL_RADIUS = 8.0f, BALL_SPEED = 7.0f;
    constexpr float BALL_HEIGHT = 1.5f, BALL_REACHED = 2.0f, OVERLOAD_CHANCE = 25.0f, OVERLOAD_SHARE = 0.5f;
    constexpr float FORKED_ARC = 0.4f, FORKED_BOLT = 1.2f, STATIC_FIELD_POWER = 0.3f, STATIC_FIELD_RANGE = 10.0f;
    constexpr float REFLUX_POWER = 0.4f, REFLUX_RANGE = 40.0f, GALVANIZE_PCT = 3.0f, LANCE_POWER = 0.2f;
    constexpr float LANCE_A_CHARGE = 0.1f;
    constexpr float LANCE_OTHERS = 0.25f, LANCE_LENGTH = 30.0f, STORM_LANCE_HALF_WIDTH = 2.0f;
    constexpr float CHAIN_FULMINATION = 1.2f, CHAIN_FULMINATION_SHARE = 0.3f, CONDUIT_AFTERSHOCK_SHARE = 0.4f;
    constexpr uint32 BALL_ZAP_MS = 500, BALL_MOST_MS = 5000, STATIC_FIELD_MS = 2000, STORM_BATTERY_MS = 3000;
    constexpr int32 LIGHTNING_ROD_MS = 6000, CONDUIT_AFTERSHOCK_MS = 6000;
    constexpr uint8 BALL_CHARGES = 2, SUPERCHARGE_CHARGES = 1, MAELSTROM_CONDUIT_CHARGES = 2, LIGHTNING_ROD_CHARGES = 1;
    constexpr uint8 STATIC_FIELD_CHARGES = 6, STATIC_SURGE_CHARGES = 5;
    constexpr std::size_t BALL_TARGETS = 8, STORM_LANCE_TARGETS = 5, CHAIN_FULMINATION_ARCS = 2;
    constexpr uint32 NPC_BALL_LIGHTNING = 910128;
    constexpr uint32 SPELL_SPARK_VISUAL = 52667;               // the Spark of Ionar's crackle: the orb's look
    constexpr uint32 LIGHTNING_SHIELD_FAMILY_FLAG = 0x400;      // SpellFamilyFlags0

    // Echoing Thunder's modifiers (its redesign, the avoidance tank): slot (0 Charge, 1 Release, 2 Resonance) x 5 +
    // choice.
    enum ThunderModifier : uint8
    {
        MOD_STORM_REFLEXES, MOD_BULWARK_THUNDER, MOD_ROLLING_FRONT, MOD_STORMHEART, MOD_CONSECRATED_STORM,
        MOD_REVERBERATING_IMPACT, MOD_FOCUSED_PEAL, MOD_DEAFENING_PEAL, MOD_FLAME_ECHO, MOD_FROST_ECHO,
        MOD_COMMANDING_THUNDER, MOD_SHELTERING_REVERBERATION, MOD_DEAFENING_IMPACT, MOD_REVENGE_OF_THE_STORM,
        MOD_TIDAL_SHIELD,
    };

    // Echoing Thunder's tuning: each attack the Hero dodges or parries charges Thunder with 27% of the blow, each one
    // they block 13% (an enemy other than their target's, 40% as much); Thunder holds up to 20% of maximum health
    // (30% standing in their Thunderfield). While it holds any, Stormstep: they dodge and parry their target's
    // attacks 3% more often each. Revenge releases it all as Thunder Ward (an absorb of that much, tripled by rune
    // power, 10 sec, added to what is left), and the release strikes its target for 50% of attack power plus 50% of
    // the Thunder released, Nature. Thunder Clap releases it the same way, its strike on every enemy within 8 yards
    // (up to 5) for 25% and 25%, and lays the Thunderfield where they stand for 16 sec (8 yards).
    constexpr float CHARGE_AVOIDED = 0.27f, CHARGE_BLOCKED = 0.13f, OTHERS_CHARGE = 0.4f;
    constexpr float THUNDER_HOLD_PCT = 20.0f, FIELD_HOLD_PCT = 30.0f, THUNDERFIELD_RADIUS = 8.0f;
    constexpr int32 THUNDERFIELD_MS = 16000, THUNDER_WARD_MS = 10000, STORMSTEP_CHANCE = 300;     // hundredths of %
    constexpr float STRIKE_AP = 0.5f, STRIKE_SHARE = 0.5f, CLAP_AP = 0.25f, CLAP_SHARE = 0.25f, CLAP_RADIUS = 8.0f;
    constexpr std::size_t CLAP_TARGETS = 5;
    constexpr float THUNDER_SHIELD_POWER = 3.0f;    // rune_power.cpp's RUNE_SHIELD_POWER (90776 is a rune shield)
    // Its options: Storm Reflexes (Stormstep 5% each), Bulwark Thunder (a block 22%), Rolling Front (Thunder Clap
    // charges 2% of maximum health before it releases), Stormheart (each Lightning Shield orb an enemy's hit takes:
    // 1% of maximum health, 3 sec apart), Consecrated Storm (in their Consecration: 30% more); Reverberating Impact
    // (Thunder Clap's strike 50% of the Thunder, up to 8), Focused Peal (Revenge's ward 15% larger), Deafening Peal
    // (those a strike hits attack 4% slower for 6 sec), Flame Echo (their Flame Shock target: 40% of the strike over
    // 6 sec), Frost Echo (their Frost Fever target: 25% of attack power as Frost, 25% slower for 3 sec); Commanding
    // Thunder (Revenge's strike: twice the threat, 10% more, its target 3% less to the Hero for 6 sec), Sheltering
    // Reverberation (the ward 15% more), Deafening Impact (their Thunder Clap's victims deal them 4% less physical
    // damage), Revenge of the Storm (Revenge's ward 35% larger and 10 Rage, 8 sec apart), Tidal Shield (their Earth
    // Shield healing them charges 8% of the heal, 6 sec apart).
    constexpr int32 REFLEXES_CHANCE = 500;
    constexpr float BULWARK_BLOCKED = 0.22f, ROLLING_FRONT_PCT = 2.0f, STORMHEART_PCT = 1.0f, CONSECRATED_MORE = 1.3f;
    constexpr float REVERBERATING_SHARE = 0.5f, FOCUSED_WARD = 1.15f;
    constexpr float FLAME_ECHO_SHARE = 0.4f, FROST_ECHO_AP = 0.25f, COMMANDING_THREAT = 1.0f, COMMANDING_MORE = 1.1f;
    constexpr float COMMANDING_LESS_PCT = 3.0f, SHELTERING_WARD = 1.15f, DEAFENING_IMPACT_LESS_PCT = 4.0f;
    constexpr float STORM_REVENGE_WARD = 1.35f, TIDAL_SHIELD_SHARE = 0.08f;
    constexpr std::size_t REVERBERATING_TARGETS = 8;
    constexpr int32 DEAFENING_PEAL_MS = 6000, FLAME_ECHO_MS = 6000, FROST_ECHO_MS = 3000, COMMANDING_MS = 6000;
    constexpr int32 STORM_REVENGE_RAGE = 100;       // Rage in tenths
    constexpr uint32 STORMHEART_EVERY_MS = 3000, STORM_REVENGE_EVERY_MS = 8000, TIDAL_SHIELD_EVERY_MS = 6000;

    // The Wellspring's modifiers (its Extended Options, a redesign): slot (0 Spring, 1 Current, 2 Undertow) x 5 +
    // choice (the rework: Overflow took Tidal Surge's place).
    enum WellspringModifier : uint8
    {
        MOD_FLOWING_WATERS, MOD_LASTING_SPRING, MOD_WIDENING_WATERS, MOD_RIPTIDE_SPRING, MOD_RENEWING_SPRING,
        MOD_DEEP_CURRENT, MOD_SPLIT_TRIBUTARY, MOD_CONCENTRATED_CURRENT, MOD_WELL_OVERFLOW, MOD_GUIDED_CURRENT,
        MOD_TIDAL_SHELTER, MOD_LONG_REACH, MOD_RENEWING_CURRENT, MOD_JADE_CURRENT, MOD_SHIELDED_SPRING,
    };

    // The Wellspring's tuning (the rework: a reservoir). The Hero's Riptide places their Wellspring on its target
    // for 20 sec (renewed by their next Riptide there; Riptide on another ally moves it, what it holds with it).
    // Every heal of theirs on the bearer fills it with 60% of what it healed (no overhealing), up to 300% of their
    // spell power. Chain Heal on the bearer heals them 20% more and releases it: it flows to the most injured other
    // ally within 12.5 yards, at most 150% of spell power each, then on to the next, up to 3 allies; what is left
    // stays (no one injured: nothing spent). Riptide on the bearer makes the next release 20% stronger (8 sec). Out
    // of combat it drains. The shares are the tooltip's: rune power triples the release.
    constexpr float WELL_FILL = 0.6f, WELL_MOST_POWER = 3.0f, WELL_FLOW_EACH = 1.5f, WEARER_BONUS = 1.2f;
    constexpr float WELL_RIPTIDE = 1.2f, WELL_RANGE = 12.5f, WIDENING_RANGE = 18.0f, LONG_REACH = 20.0f;
    constexpr int32 WELL_MS = 20000, WELL_CHARGE_MS = 8000;
    constexpr std::size_t WELL_FLOW_ALLIES = 3;
    // Its options: Flowing Waters (every 6 sec, 20% of healing power to the most injured within 8 yards of the
    // bearer), Lasting Spring (it holds 30% more), Widening Waters (18 yards, and 10% of healing power over 6 sec),
    // Riptide Spring (Riptide on the bearer heals another within 10 yards for 25%, 8 sec apart), Renewing Spring
    // (Renew on the bearer fills it three times as much); Deep Current (40% more below half health, else 10%), Split
    // Tributary (30% more, no ally more than half), Concentrated Current (the first ally 30% more), Overflow (what it
    // cannot hold: 70% of it to the most injured other ally at once), Guided Current (Holy Shock's heal on the
    // bearer: the next release within 8 sec one more ally for 25%); Tidal Shelter (25% as a 4 sec absorb), Long
    // Reach (20 yards, 20% more), Renewing Current (25% over 4 sec), Jade Current (their Soothing Mist fills it; the
    // first two Chain Heals cast on the mist's own target while channelling it are cast at once into the channel),
    // Shielded Spring (their Power Word: Shield there: 30% as a 4 sec absorb).
    constexpr float FLOWING_POWER = 0.2f, FLOWING_RANGE_WELL = 8.0f, LASTING_MOST = 1.3f, WIDENING_POWER = 0.1f;
    constexpr float RIPTIDE_SPRING_POWER = 0.25f, RIPTIDE_SPRING_RANGE = 10.0f, RENEWING_FILL = 3.0f;
    constexpr float DEEP_CURRENT = 1.4f, DEEP_CURRENT_ABOVE = 1.1f, DEEP_CURRENT_BELOW_PCT = 50.0f;
    constexpr float SPLIT_MORE = 1.3f, CONCENTRATED_CURRENT = 1.3f, OVERFLOW_SHARE = 0.7f, GUIDED_SHARE = 0.25f;
    constexpr float UNDERTOW_SHARE = 0.25f, LONG_REACH_MORE = 1.2f, SHIELDED_SHARE = 0.3f;
    constexpr int32 UNDERTOW_TICKS = 4, WIDENING_TICKS = 6;
    constexpr uint32 FLOWING_EVERY_MS = 6000, RIPTIDE_SPRING_EVERY_MS = 8000, GUIDED_MS = 8000;
    constexpr uint8 JADE_WEAVES = 2;

    // The Wandering Mist's modifiers: slot (0 Mistflow, 1 Technique, 2 Approach) x 5 + choice (its Extended Options:
    // Jade Shelter moved to the third slot, Lingering Mist and Deep Breath gone; the rework: Lingering Mist back in
    // Effortless Breathing's place).
    enum MistModifier : uint8
    {
        MOD_FLOWING_CURRENTS, MOD_DRIFTING_MIST, MOD_GATHERING_MISTS, MOD_RENEWING_MIST, MOD_TIDAL_MIST,
        MOD_COMFORTING_VEIL, MOD_VIVACIOUS_FLOW, MOD_PEACEFUL_FOCUS, MOD_HOLY_THREAD, MOD_CHAIN_OF_JADE,
        MOD_LINGERING_MIST, MOD_ROLLING_MIST, MOD_JADE_SHELTER, MOD_RENEWING_BREATH, MOD_EARTHEN_COCOON,
    };

    // The Wandering Mist's tuning (the rework): every heal of the Hero's on their Soothing Mist target while they
    // channel it (the mist's ticks, Vivify and Enveloping Mist woven into it, anything) spills over: a Wandering Mist
    // heals the most injured other ally within 20 yards of the target for 60% of it (rune power triples it).
    constexpr float WANDER_SHARE = 0.6f, DRIFTING_SHARE = 0.6f, WANDER_RANGE = 20.0f, FLOWING_RANGE = 30.0f;
    constexpr float FLOWING_JUMP = 0.2f, JADE_SHELTER_SHARE = 0.15f, VEIL_SHARE = 0.3f, VIVACIOUS_MORE = 1.15f;
    constexpr float SECONDARY_RANGE = 20.0f, PEACEFUL_PCT = 60.0f, MIST_LINGERING_SHARE = 0.15f;
    constexpr int32 SOOTHING_MIST_TICKS = 8, ROLLING_TICKS = 4, MIST_LINGERING_TICKS = 4;
    // Its interaction and Extended Options: a Mist on the Hero's Renew target 15% more; Flowing Currents (30 yards,
    // and each Mist jumps on to one more injured ally for 20% of it), Drifting Mist (2 allies, 60% each), Gathering
    // Mists (below half health: 60% more), Renewing Mist (their Renew 2 sec longer, 6 sec an application, 3 sec
    // apart), Tidal Mist (their Riptide target: 150% of it to another injured ally within 8 yards, 6 sec apart);
    // Comforting Veil (woven Enveloping Mist: a lesser one on the most injured ally nearby, 30%), Vivacious Flow
    // (woven Vivify 15% more), Peaceful Focus (Soothing Mist 60% more on their Enveloping Mist's target), Holy Thread
    // (Holy Shock on the channel target woven, its Mist twice as much), Chain of Jade (Chain Heal on it woven, 8 sec
    // apart); Lingering Mist (15% of each Mist again over 4 sec), Rolling Mist (a switch leaves four ticks over 4 sec
    // on the last target, 12 sec apart), Jade Shelter (15% of every Mist as a 4 sec absorb), Renewing Breath (a Mist
    // on their Renew target 60% more instead), Earthen Cocoon (a Mist on an ally below half health: 60% as an
    // absorb, 4 sec).
    constexpr float MIST_RENEW = 1.15f, BREATH_RENEW = 1.6f, GATHERING_MISTS = 1.6f, GATHERING_BELOW_PCT = 50.0f;
    constexpr float TIDAL_MIST_SHARE = 1.5f, TIDAL_MIST_RANGE = 8.0f, HOLY_THREAD_MORE = 2.0f;
    constexpr float EARTHEN_COCOON_SHARE = 0.6f, COCOON_BELOW_PCT = 50.0f;
    constexpr int32 MIST_RENEW_MS = 2000, MIST_RENEW_MOST_MS = 6000, ROLLING_SWITCH_MS = 1000;
    constexpr uint32 RENEWING_MIST_EVERY_MS = 3000, TIDAL_MIST_EVERY_MS = 6000, CHAIN_OF_JADE_EVERY_MS = 8000;
    constexpr uint32 ROLLING_EVERY_MS = 12000;

    // The Threefold Grave's modifiers: slot (0 Burial Grounds, 1 Gravekeeper, 2 Shared Burial) x 3 + choice.
    enum GraveModifier : uint8
    {
        MOD_FAR_REACHING_GRAVES, MOD_LONG_REST, MOD_MARCH_OF_THE_DEAD,
        MOD_CRUEL_WINTER, MOD_GRAVE_PESTILENCE, MOD_CRIMSON_BASTION,
        MOD_DEEP_BURIAL, MOD_GRAVE_HUNGER, MOD_GRAVE_WARD,
    };

    // The Graves: Icy Touch's Frozen Grave, Plague Strike's Plagued Grave and Blood Strike's Crimson Grave, each
    // beneath its target (a Frost, an Unholy and a Blood rune's strike).
    enum Grave : uint8 { GRAVE_FROZEN, GRAVE_PLAGUED, GRAVE_CRIMSON, GRAVES };

    // The Threefold Grave's tuning. A Grave's tick: the Hero's level x 2 and 6% of their attack power, with their
    // damage bonuses for its school; each Grave its own tick on every enemy in it (up to 10), 20% more on one in two
    // or three (Shared Burial; 35% with Deep Burial).
    constexpr uint32 GRAVE_MS = 8000, LONG_REST_MS = 12000, GRAVE_TICK_MS = 1000;
    constexpr float GRAVE_RADIUS = 5.0f, FAR_REACHING = 1.5f;
    constexpr float GRAVE_LEVEL = 2.0f, GRAVE_AP = 0.06f;
    constexpr float FROZEN_SHARE = 0.8f, PLAGUED_SHARE = 1.0f, CRIMSON_SHARE = 0.9f;
    constexpr int32 GRAVE_SLOW = -30, CRUEL_WINTER_SLOW = -50;
    constexpr int32 CHILL_MS = 1200, CRUEL_WINTER_MS = 3000;    // the slow outlasts a tick; Cruel Winter's lingers
    constexpr float PESTILENCE_SHARE = 0.4f;                    // Grave Pestilence's disease tick, of a Grave tick
    constexpr int32 PESTILENCE_MS = 4000;
    constexpr float SHARED_BURIAL = 1.2f, DEEP_BURIAL = 1.35f, GRAVE_HUNGER = 1.25f, HUNGER_BELOW_PCT = 35.0f;
    constexpr float CRIMSON_WARD_PCT = 5.0f, CRIMSON_WARD_CAP_PCT = 15.0f, BASTION_WARD_CAP_PCT = 25.0f;
    constexpr int32 CRIMSON_WARD_MS = 8000;
    constexpr float GRAVE_WARD_PCT = 1.0f;                      // of maximum health, an enemy in a Grave, a tick
    constexpr std::size_t GRAVE_TARGETS = 10, GRAVE_WARD_ENEMIES = 3;

    // Unbroken Onslaught's modifiers: slot (0 Wake, 1 Follow-Through, 2 Pursuit) x 3 + choice.
    enum OnslaughtModifier : uint8
    {
        MOD_EXECUTIONERS_CUT, MOD_WHIRLING_STEEL, MOD_RAKING_PASSAGE,
        MOD_OVERPOWERING_ECHO, MOD_BLOODLETTING, MOD_AFTERSHOCK,
        MOD_RELENTLESS, MOD_BATTLEFIELD_CLAIM, MOD_SECOND_WIND,
    };

    // Unbroken Onslaught's tuning: the wake's attack is 96% of a normalized main-hand swing to each enemy along it
    // (up to 6), its primary target 25% more (50% with Executioner's Cut). Overpowering Echo: the wake rips open
    // twice (the next two melee abilities). Battlefield Claim: enemies it hits are marked 8 sec (slowed 30%, 10% more
    // damage from the Hero: the mark's own spell data).
    constexpr uint32 WAKE_MS = 6000, WAKE_DELAY_MS = 600, AFTERSHOCK_MS = 1500, RIP_GAP_MS = 300;
    constexpr uint8 ECHO_RIPS = 2;
    constexpr float WAKE_SHARE = 0.96f, WAKE_PRIMARY = 1.25f, EXECUTIONER_PRIMARY = 1.5f, AFTERSHOCK_SHARE = 0.5f;
    constexpr float WAKE_HALF_LENGTH = 4.0f, WAKE_HALF_WIDTH = 1.5f, CUT_HALF_WIDTH = 1.0f;
    constexpr float CRESCENT_RADIUS = 8.0f, CRESCENT_ARC = float(M_PI) / 2.0f;     // each side of the facing
    constexpr float RAKE_BEHIND = 2.0f, RAKE_BEYOND = 14.0f;
    constexpr float BLEED_SHARE = 0.3f;                         // of the wake's hit, every second
    constexpr int32 BLEED_TICKS = 4;
    constexpr std::size_t WAKE_TARGETS = 6;
    constexpr float SECOND_WIND_PCT = 1.0f;                     // of maximum health, an enemy the wake hits

    // The Dawnbound Crusader's modifiers: slot (0 Echo, 1 Light, 2 Grace) x 5 + choice (the rework: Dawnfire took
    // Frostfire Dawn's place, its picks reset).
    enum DawnModifier : uint8
    {
        MOD_MERCY, MOD_RETRIBUTION, MOD_COMMUNION, MOD_EARTHEN_OATH, MOD_CRUSADERS_FLAME,
        MOD_DAWNWAVE, MOD_SUNBURST, MOD_SACRED_GROUND, MOD_DAWNFIRE, MOD_CHAIN_OF_GRACE,
        MOD_STEADFAST, MOD_PASSING_THE_TORCH, MOD_SHARED_PILGRIMAGE, MOD_RENEWED_OATH, MOD_SEARING_VOW,
    };

    // The Dawnbound Crusader's tuning (its Extended Options, a redesign; the rework: every echo heals and strikes):
    // Dawn Vow (in Beacon of Light's place; 6 sec) vows the Hero or an ally within 40 yards (none: the Hero).
    // Judgment marks its enemy for 10 sec and sends a Dawn Echo; Crusader Strike on the marked enemy, or Holy Shock,
    // sends one from the vowed ally (3 sec apart): it heals the most injured ally within 10 yards of them for 140% of
    // the Hero's power (the higher of their Holy spell power and half their attack power) and strikes the marked
    // enemy within 20 yards of them for 15% as Holy damage, in the Doctrine's (the first slot's) mix. An echo never
    // echoes. The shares are the tooltip's: rune power triples the heals and doubles the strikes.
    constexpr float DAWN_POWER = 1.4f, DAWN_STRIKE = 0.15f, DAWN_REACH = 10.0f, DAWN_STRIKE_REACH = 20.0f;
    constexpr int32 DAWN_MARK_MS = 10000;
    constexpr uint32 DAWN_EVERY_MS = 3000;
    // Its options: Mercy (heals 155%), Retribution (strikes 100%, heals 105%), Communion (by turns a 155% heal with
    // the 15% strike, then a 90% heal with a 100% strike), Earthen Oath (their Earth Shield on the vow: heals 140%
    // and shields the vow for 25%, 4 sec), Crusader's Flame (strikes 80%, their Flame Shock on it 50% as Fire too;
    // heals 105%); Dawnwave (from the vow toward the marked enemy: up to 3 on the way, 70% each, allies healed and
    // enemies struck), Sunburst (2 more allies near the vow, 25% each), Sacred Ground (4 yards at the vow, 4 sec: one
    // injured ally healed for 10% a second), Dawnfire (the strike 50% more, and the most injured ally near the vow
    // healed for what that dealt), Chain of Grace (Chain Heal on the vow: the next echo one more ally for 40%, 6
    // sec); Steadfast (Holy Shock: the vow's afterimage, 6 sec: their next echo again at 30%), Passing the Torch (a
    // new vow healed for 30%), Shared Pilgrimage (the Hero or the vow 8 yards on: the next echo one more for 40%),
    // Renewed Oath (an echo with their Renew on the vow: 2 sec longer, 6 sec an application, 6 sec apart), Searing
    // Vow (Lava Lash on the marked enemy sends an echo).
    constexpr float MERCY_POWER = 1.55f, RETRIBUTION_POWER = 1.0f, RETRIBUTION_HEAL = 1.05f, COMMUNION_HEAL = 1.55f;
    constexpr float COMMUNION_LOW = 0.9f, COMMUNION_STRIKE = 1.0f, EARTHEN_OATH_POWER = 1.4f;
    constexpr float EARTHEN_OATH_WARD = 0.25f;
    constexpr float CRUSADERS_FLAME_POWER = 0.8f, CRUSADERS_FIRE_POWER = 0.5f, FLAME_HEAL = 1.05f;
    constexpr float DAWNWAVE_SHARE = 0.7f, DAWNWAVE_HALF_WIDTH = 3.0f, SUNBURST_RADIUS = 8.0f, SUNBURST_SHARE = 0.25f;
    constexpr float SACRED_RADIUS = 4.0f, SACRED_POWER = 0.1f, DAWNFIRE_MORE = 0.5f, DAWNFIRE_SHARE = 1.0f;
    constexpr float DAWN_GRACE_SHARE = 0.4f, STEADFAST_SHARE = 0.3f, TORCH_POWER = 0.3f;
    constexpr float PILGRIMAGE_SHARE = 0.4f, PILGRIMAGE_DISTANCE = 8.0f;
    // Dawnfire's strike as it lands (rune power doubles it); the heal of what it dealt is in rune power's healing
    // list (tripled), so it is stored as a third.
    constexpr float DAWNFIRE_DEALT = 2.0f;
    constexpr std::size_t DAWNWAVE_TARGETS = 3, SUNBURST_TARGETS = 2;
    constexpr int32 EARTHEN_OATH_MS = 4000, AFTERIMAGE_MS = 6000, OATH_MS = 2000, OATH_MOST_MS = 6000;
    constexpr uint32 SACRED_MS = 4000, DAWN_CHARGE_MS = 6000, OATH_EVERY_MS = 6000;

    // The Hungering Rift's modifiers: slot (0 Maw, 1 Anchor, 2 Appetite) x 5 + choice.
    enum RiftModifier : uint8
    {
        MOD_DEVOURING_MAW, MOD_GAPING_MAW, MOD_BROOD_MAW, MOD_HELLMAW, MOD_HAUNTED_MAW,
        MOD_LINGERING_RIFT, MOD_RIFT_OPEN_WOUND, MOD_FOURTH_MOUTH, MOD_PAINFUL_ANCHORING, MOD_SEEDED_GROUND,
        MOD_LINGERING_TORMENT, MOD_LAST_GASP, MOD_ENDLESS_APPETITE, MOD_DOOM_ECHO, MOD_COLLAPSING_RIFT,
    };

    // The Hungering Rift's tuning (its rework, the warlock family's AoE rune): Shadow Bolt (the Hero's own) on
    // their Corruption target opens a Rift on it for 6 sec, 3 open at most, each on its own enemy (a fourth closes
    // the oldest): a lash every 2 sec (1.5 while they channel Drain Soul there) for 25% of their Shadow spell power on
    // the host and 30% of that on every other enemy with their Corruption within 8 yards of it, 5% more for each of
    // their damage over time effects on the enemy struck (5 at most). Shadow Bolt on the host renews it, its next
    // lash 20% stronger. Death Coil on a Corruption target opens or renews one; Seed of Corruption's detonation
    // opens one on the seeded enemy and leaves their Corruption on every enemy it strikes that lacks it.
    constexpr int32 RIFT_MS = 6000, LINGERING_RIFT_MS = 8000;
    constexpr uint32 LASH_MS = 2000, DRAIN_LASH_MS = 1500;
    constexpr float LASH_POWER = 0.25f, LASH_PER_DOT = 0.05f, RIFT_REACH = 8.0f, RIFT_PENDING = 1.2f;
    constexpr float OTHERS_SHARE = 0.3f;
    constexpr uint32 LASH_MOST_DOTS = 5;
    constexpr std::size_t MAX_RIFTS = 3, FOURTH_MOUTH = 4;
    // Its options: Devouring Maw (60% more on the host), Gaping Maw (the others at 50%, within 12 yards), Brood Maw
    // (a Seed detonation on a Rift's host: that Rift lashes at once, keeping its rhythm), Hellmaw (each enemy struck
    // carrying their Immolate: 20% of spell power as Fire), Haunted Maw (their Haunt host: 60% more, Haunt 1 sec
    // longer, 4 sec an application); Lingering Rift (8 sec), Open Wound (the Rift stays where it opened, reaching 20
    // yards; 15% more a lash in a row, 45% at most), Fourth Mouth (4 Rifts), Painful Anchoring (30% more on their
    // Shadow Word: Pain), Seeded Ground (a Rift a Seed opens lashes at once); Lingering Torment (half a lash again
    // over 6 sec on each enemy struck), Last Gasp (every third lash 27% to up to 5 about the host; its death first,
    // half), Endless Appetite (the Rift 1 sec longer a lash, 4 sec a Rift; the host's death moves it to a Corruption
    // target within 15 yards), Doom Echo (every third lash, 60% of spell power on each enemy struck with their Curse
    // of Agony), Collapsing Rift (run out or replaced, 27% on the host and every Corruption target within 8 yards).
    constexpr float DEVOURING_MAW = 1.6f, GAPING_SHARE = 0.5f, GAPING_REACH = 12.0f, HELLMAW_POWER = 0.2f;
    constexpr float HAUNTED_MAW = 1.6f, OPEN_WOUND_REACH = 20.0f, OPEN_WOUND_STEP = 0.15f, OPEN_WOUND_MOST = 0.45f;
    constexpr float PAINFUL = 1.3f, TORMENT_SHARE = 0.5f, RIFT_COLLAPSE_POWER = 0.27f;
    constexpr float LAST_GASP_POWER = 0.27f, LAST_GASP_DEATH = 0.5f, LAST_GASP_RADIUS = 8.0f, DOOM_ECHO_POWER = 0.6f;
    constexpr float APPETITE_REACH = 15.0f;
    constexpr std::size_t LAST_GASP_TARGETS = 5;
    constexpr int32 HAUNTED_MAW_MS = 1000, HAUNTED_MAW_MOST_MS = 4000, APPETITE_MS = 1000, APPETITE_MOST_MS = 4000;
    constexpr int32 TORMENT_MS = 6000;

    // Howling North's modifiers: slot (0 Gale, 1 Wind, 2 Winter) x 5 + choice.
    enum NorthModifier : uint8
    {
        MOD_GLACIAL_EDGE, MOD_RIMEBLADE, MOD_WINTERS_REACH, MOD_EYE_OF_THE_STORM, MOD_RIME_SHARDS,
        MOD_SHARPENED_WIND, MOD_FROZEN_GROUND, MOD_WINTERS_RETURN, MOD_HORN_OF_THE_NORTH, MOD_DECAYING_ICE,
        MOD_NORTHERN_ENDURANCE, MOD_ICY_WOUND, MOD_COLD_RECOVERY, MOD_WINTERS_MENDING, MOD_GLACIAL_FLOW,
    };

    // Howling North's tuning: Howling Blast marks up to 5 enemies it hits with Northwind for 18 sec, and the
    // Northwind gale shreds each marked enemy every second for 7% of attack power as Frost, 8% more for each stack of
    // Gale Force (the Hero's, 20 sec, up to 5). Obliterate and Frost Strike on a marked enemy whip the gale up a
    // stack, Icy Touch 2; Frost Strike there also deals 12% of attack power as Frost (the wind behind it). Obliterate
    // on a marked enemy at 5 stacks unleashes the Howling Storm: 100% of attack power as Frost on every marked enemy,
    // and the gale calms to no stacks. Chains of Ice on a marked enemy freezes the ground under it for 4 sec: 10% of
    // the higher of spell power and attack power a second to up to 3 enemies.
    constexpr int32 NORTHWIND_MS = 18000, NORTH_FIELD_MS = 4000, NORTH_DOT_MS = 6000, GALE_FORCE_MS = 20000;
    constexpr uint32 NORTHWIND_WINDOW_MS = 500, GALE_EVERY_MS = 1000;
    constexpr uint8 GALE_MOST = 5, NORTH_STRIKE_WHIP = 1, NORTH_ICY_WHIP = 2;
    constexpr float GALE_AP = 0.07f, GALE_STACK = 0.08f, STORM_AP = 1.0f, NORTH_WIND_AP = 0.12f;
    constexpr float NORTH_FIELD_POWER = 0.1f, NORTH_FIELD_RADIUS = 6.0f, NORTHWIND_RANGE = 40.0f;
    constexpr std::size_t NORTHWIND_TARGETS = 5, NORTH_FIELD_TARGETS = 3;
    // Its options: Glacial Edge (the gale 25% more), Rimeblade (Obliterate on a mark: a blade for 40% of attack
    // power, piercing up to 2 behind for half), Winter's Reach (Obliterate and Frost Strike whip 2), Eye of the Storm
    // (the storm 60% more), Rime Shards (each gale tick: 30% of it to one other enemy within 5 yards); Sharpened Wind
    // (Icy Touch whips 4), Frozen Ground (the field 50% more, 25% slower), Winter's Return (Frost Strike's wind 24%),
    // Horn of the North (Horn of Winter: 30% of attack power to every marked enemy, and 2 stacks), Decaying Ice (the
    // gale 40% more in their Death and Decay); Northern Endurance (the storm: 10% faster for 5 sec, the next Frost
    // Strike within 6 sec 50% more), Icy Wound (the storm's 30% again over 6 sec), Cold Recovery (the storm leaves a
    // stack), Winter's Mending (after the storm, the next Death Strike within 6 sec heals 30% more), Glacial Flow (the
    // gale 50% more on their Frost Fever targets).
    constexpr float GLACIAL_EDGE = 1.25f, RIMEBLADE_AP = 0.4f, RIMEBLADE_PIERCE = 0.5f, EYE_OF_THE_STORM = 1.6f;
    constexpr float RIME_SHARD_SHARE = 0.3f, RIME_SHARD_RANGE = 5.0f, NORTH_LINE = 20.0f, NORTH_HALF_WIDTH = 2.0f;
    constexpr float FROZEN_GROUND_MORE = 1.5f, WINTERS_RETURN_AP = 0.24f, HORN_OF_THE_NORTH_AP = 0.3f;
    constexpr float DECAYING_ICE = 1.4f, ENDURANCE_STRIKE = 1.5f, ICY_WOUND_SHARE = 0.3f, WINTERS_MENDING = 1.3f;
    constexpr float GLACIAL_FLOW = 1.5f;
    constexpr uint8 WINTERS_REACH_WHIP = 2, SHARPENED_WHIP = 4, HORN_WHIP = 2, COLD_RECOVERY_KEEP = 1;
    constexpr std::size_t RIMEBLADE_PIERCES = 2;
    constexpr int32 WINTERS_MENDING_MS = 6000, ENDURANCE_MS = 6000, ENDURANCE_SPEED_MS = 5000;

    // Trueshot's modifiers (its redesign): slot (0 Shot, 1 Mark, 2 Recovery) x 5 + choice.
    enum TrueshotModifier : uint8
    {
        MOD_PIERCING_SHOT, MOD_WIDE_TRAJECTORY, MOD_MARKED_RICOCHET, MOD_SCATTERED_AIM, MOD_ARCANE_CALIBRATION,
        MOD_PERFECT_SHOT, MOD_MARKED_WEAKNESS, MOD_ARCANE_ARROW, MOD_VENOM_ARROW, MOD_STEADY_AIM,
        MOD_DEADEYE, MOD_TRUESHOT_EXECUTIONER, MOD_FOLLOW_UP_SHOT, MOD_STEADY_RECOVERY, MOD_QUICK_RECOVERY,
    };

    // Trueshot's tuning: Aimed Shot becomes Trueshot (a 1.5 sec stationary windup, hasted; its cooldown and cost).
    // Each Steady Shot and Arcane Shot that hits gives 1 Aim (5 at most, 20 sec, renewed by each); each Steady Shot
    // also takes 1 sec off Trueshot's cooldown. Trueshot spends all the Aim: the rune's own shot (ranged: the Hero's
    // crit, armor applies) for 100% of the ranged weapon's damage plus 70% of ranged attack power plus 25% of it an
    // Aim, piercing up to 4 enemies behind its target (15 yards) for 20% of its hit. Its hit on their Hunter's Mark
    // target leaves Exposed Target (6 sec): their next Arcane Shot or Chimera Shot 20% more. Multi-Shot: the next
    // Trueshot within 8 sec a wider line and 20% more to the pierced. Silencing Shot: the next within 8 sec 30% of
    // ranged attack power as Arcane to its target.
    constexpr float TRUESHOT_WEAPON = 1.0f, TRUESHOT_RAP = 0.7f, AIM_RAP = 0.25f;
    constexpr float TRUESHOT_PIERCE_SHARE = 0.2f, TRUESHOT_LINE = 15.0f, TRUESHOT_CRIT = 2.0f;
    constexpr float TRUESHOT_HALF_WIDTH = 1.5f, WIDE_HALF_WIDTH = 3.0f, MULTI_PIERCE_MORE = 1.2f, EXPOSED_MORE = 1.2f;
    constexpr float ARCANE_PAYLOAD_POWER = 0.3f;
    constexpr std::size_t TRUESHOT_PIERCES = 4;
    constexpr uint8 AIM_MOST = 5;
    constexpr int32 TRUESHOT_EXPOSED_MS = 6000, AIM_MS = 20000, STEADY_CUT_MS = 1000;
    constexpr uint32 TRUESHOT_CHARGE_MS = 8000;
    // Its options: Piercing Shot (the pierce 40%), Wide Trajectory (always the wide line, up to 6, the pierced 50%
    // more), Marked Ricochet (their marked target: 2 more within 8 yards, 30% of the hit), Scattered Aim (Multi-Shot
    // 2 Aim an enemy past the first, 4 at most; 7 held), Arcane Calibration (the payload also on every pierced enemy,
    // 75% of ranged attack power); Perfect Shot (25% more to its target), Marked Weakness (Exposed Target: the next 2
    // shots there 60% more), Arcane Arrow (the payload 110%), Venom Arrow (their Serpent Sting target: 40% of ranged
    // attack power as Nature), Steady Aim (2.5 sec; an Aim 45%); Deadeye (6% more crit chance an Aim spent),
    // Executioner (50% more below 35% health), Follow-Up Shot (the next Arcane Shot within 6 sec 35% more and 2 more
    // Aim), Steady Recovery (the next 2 Steady Shots 50% faster, 2 sec off each), Quick Recovery (Arcane Shot ready,
    // and 2 Aim from it).
    constexpr float PIERCING_SHARE = 0.4f, WIDE_MORE = 1.5f, RICOCHET_SHARE = 0.3f, RICOCHET_RANGE = 8.0f;
    constexpr float CALIBRATION_RAP = 0.75f, PERFECT_SHOT = 1.25f, MARKED_WEAKNESS = 1.6f, ARCANE_ARROW_POWER = 1.1f;
    constexpr float VENOM_ARROW_RAP = 0.4f, STEADY_AIM_RAP = 0.45f, DEADEYE_PER_AIM = 6.0f, EXECUTIONER_MORE = 1.5f;
    constexpr float FOLLOW_UP_MORE = 1.35f;
    constexpr std::size_t WIDE_PIERCES = 6, RICOCHETS = 2;
    constexpr uint8 SCATTERED_AIM_EACH = 2, SCATTERED_AIM_MOST = 7, WEAKNESS_SHOTS = 2, FOLLOW_UP_AIM = 2;
    constexpr uint8 QUICK_RECOVERY_AIM = 2, STEADY_RECOVERY_SHOTS = 2;
    constexpr int32 FOLLOW_UP_MS = 6000, STEADY_RECOVERY_CUT_MS = 2000, STEADY_RECOVERY_MS = 15000;
    constexpr int32 EXECUTIONER_BELOW_PCT = 35;

    // Scarlet Benediction's modifiers: slot (0 Echo, 1 Bloom, 2 Benediction) x 5 + choice.
    enum ScarletModifier : uint8
    {
        MOD_VERDANT_EMBRACE, MOD_RESONANT_ECHO, MOD_SCARLET_BLOOM, MOD_HOLY_RESONANCE, MOD_PRAYERFUL_ECHO,
        MOD_REVERSION, MOD_ECHO_CHAMBER, MOD_LIFEBINDERS_VOW, MOD_LINGERING_LIGHT, MOD_CIRCLE_OF_PETALS,
        MOD_DREAM_BREATH, MOD_SPIRITBLOOM, MOD_TEMPORAL_ANOMALY, MOD_STASIS, MOD_CRIMSON_ABSOLUTION,
    };

    // Scarlet Benediction's tuning (its redesign: the Preservation Evoker's Echo; the rework: a direct heal releases
    // every Echo). Holy Shock, Power Word: Shield and Renew Echo their target for 15 sec (4 Echoes of the Hero's at
    // most: a fifth takes the oldest's place). The Hero's next Holy Light, Flash of Light, Flash Heal or Greater Heal
    // releases every Echo they placed (within 40 yards): each Echoed ally healed for 45% of it, a Benediction each (5
    // at most); at 5, their next of those releases a Crimson Burst on up to 5 injured allies within 15 yards of its
    // target, 120% of it. Judgement Echoes their Beacon of Light's ally.
    // Every share here is a third of what the game shows: the rune's healing and shields are raised 3 times
    // (rune_power.cpp).
    constexpr float RUNE_THIRD = 1.0f / 3.0f;
    constexpr float SCARLET_ECHO_SHARE = 0.45f * RUNE_THIRD, CRIMSON_BURST_SHARE = 1.2f * RUNE_THIRD;
    constexpr float CRIMSON_BURST_RANGE = 15.0f, SCARLET_RELEASE_RANGE = 40.0f;
    constexpr int32 SCARLET_ECHO_MS = 15000, BENEDICTION_MS = 30000;
    constexpr uint8 SCARLET_ECHOES = 4, BENEDICTION_MOST = 5;
    constexpr std::size_t CRIMSON_BURST_ALLIES = 5;
    // Its options. The Echo: Verdant Embrace (leap to an ally, 350% of spell power, Echoing them; 12 sec), Resonant
    // Echo (60%), Scarlet Bloom (Renew plants a Bloom; a direct heal there opens it on the most injured other ally
    // within 10 yards, 100% of spell power), Holy Resonance (Holy Shock Echoes the Beacon's ally too), Prayerful Echo
    // (Prayer of Mending Echoes where it lands). The Bloom: Reversion (Renew's place: 25% of spell power every 2 sec
    // for 12 sec, twice below half health), Echo Chamber (a release leaves its last Echo in place, once every 8 sec),
    // Lifebinder's Vow (an Echo on the Beacon's ally 90%), Lingering Light (a repeat 20% more over 4 sec), Circle of
    // Petals (Circle of Healing Echoes 2 it heals). The Benediction: Dream Breath (Prayer of Healing's place: a 15
    // yard cone, up to 5 allies, 80% of spell power and 30% of that over 6 sec; with 5 Benediction, spent: 4.5 times
    // as much and all Echoed), Spiritbloom (Greater Heal's or Holy Light's place: 200% of spell power, half of it to
    // each of the 3 most injured allies within 15 yards; with 5, the others whole and the Crimson Burst still goes
    // off), Temporal Anomaly (the 5th Benediction sends a bubble 20 yards ahead over 6 sec: allies it touches
    // shielded for 20% of spell power, the first Echoed), Stasis (the 5th makes the next 2 direct heals within 10 sec
    // instant), Crimson Absolution (the Burst 25% more, and it cleanses a magic effect or disease from each ally it
    // heals).
    constexpr float VERDANT_POWER = 3.5f * RUNE_THIRD, RESONANT_ECHO_SHARE = 0.6f * RUNE_THIRD;
    constexpr float LIFEBINDER_SHARE = 0.9f * RUNE_THIRD, ABSOLUTION_MORE = 1.25f;
    constexpr float VERDANT_LEAP_SPEED = 30.0f, VERDANT_LEAP_HEIGHT = 6.0f, VERDANT_LEAP_STOP = 2.0f;
    constexpr float REVERSION_TICK = 0.25f * RUNE_THIRD, SCARLET_BLOOM_POWER = 1.0f * RUNE_THIRD;
    constexpr float SCARLET_BLOOM_RANGE = 10.0f, LINGERING_SHARE = 0.2f, REVERSION_LOW_PCT = 50.0f;
    constexpr float DREAM_BREATH_POWER = 0.8f * RUNE_THIRD, DREAM_BREATH_HOT = 0.3f, DREAM_BREATH_SPENT = 4.5f;
    constexpr float DREAM_BREATH_RANGE = 15.0f, DREAM_BREATH_ARC = float(M_PI) / 2.0f;
    constexpr float SPIRITBLOOM_POWER = 2.0f * RUNE_THIRD, SPIRITBLOOM_SPLIT = 0.5f, SPIRITBLOOM_RANGE = 15.0f;
    constexpr float ANOMALY_SHIELD_POWER = 0.2f * RUNE_THIRD, ANOMALY_DISTANCE = 20.0f, ANOMALY_REACH = 4.0f;
    constexpr float ANOMALY_HEIGHT = 1.0f;
    constexpr int32 REVERSION_MS = 12000, LINGERING_LIGHT_MS = 4000;
    constexpr int32 DREAM_BREATH_HOT_MS = 6000, STASIS_MS = 10000;
    constexpr uint32 ANOMALY_MS = 6000, ANOMALY_TOUCH_MS = 500, ECHO_CHAMBER_EVERY_MS = 8000;
    constexpr uint8 STASIS_CHARGES = 2;
    constexpr std::size_t CIRCLE_PETALS = 2, DREAM_BREATH_ALLIES = 5, SPIRITBLOOM_ALLIES = 3;
    constexpr uint32 NPC_TEMPORAL_ANOMALY = 910157;

    // The Evergrove's modifiers: slot (0 Grove, 1 Seeking, 2 Bloom) x 5 + choice (the rework: Heartwood, Evergreen,
    // Quickening Grove and Wild Bloom took Regrowth's Root's, Gentle Seeking's, Swift Grove's and Rooted Touch's
    // places, their picks reset).
    enum GroveModifier : uint8
    {
        MOD_GROVE_DEEP_ROOTS, MOD_GROVE_FOURFOLD, MOD_GROVE_HEARTWOOD, MOD_GROVE_NOURISHING, MOD_GROVE_THORNED,
        MOD_GROVE_WILD_SEEDING, MOD_GROVE_EVERGREEN, MOD_GROVE_LIFEBOUND, MOD_GROVE_TRANQUIL, MOD_GROVE_QUICKENING,
        MOD_GROVE_VERDANT_SWIFTMEND, MOD_GROVE_OVERGROWTH, MOD_GROVE_SHELTER, MOD_GROVE_WILD_BLOOM,
        MOD_GROVE_INNERVATING,
    };

    // The Evergrove's tuning: Rejuvenation stacks. Cast on the Hero's own Rejuvenation it grows a Second, then a Third
    // Rejuvenation (each its own heal over time, half again as much as their Rejuvenation every 3 sec for 15 sec: the
    // share stored as a third, rune power triples it); cast on a full stack, it renews them all. It seeks: on an ally
    // at 90% health or more, or on a full stack, it grows on the most injured ally within 30 yards without a full
    // stack instead. Swiftmend 20% more for each extra Rejuvenation on its target (they stay). Wild Growth grows a
    // stack on up to 2 of the allies it heals with their Rejuvenation.
    constexpr uint8 GROVE_STACK = 3;
    constexpr float GROVE_ECHO_SHARE = 1.5f * RUNE_THIRD, GROVE_SEEK_RANGE = 30.0f, GROVE_SWIFTMEND = 0.2f;
    constexpr float GROVE_SEEK_PCT = 90.0f;
    constexpr int32 GROVE_ECHO_MS = 15000;
    constexpr std::size_t GROVE_WILD_GROWTHS = 2;
    // Its options: Deep Roots (the extra ones 20% more), Fourfold Grove (up to 4), Heartwood (their own Rejuvenation
    // 25% more for each extra one on its ally), Nourishing Grove (Nourish 8% more a Rejuvenation; on a full stack it
    // renews them all), Thorned Grove (their Thorns on the ally: the extra ones 25% more); Wild Seeding (Wild Growth
    // up to 4), Evergreen (their own and the extra ones 18 sec), Lifebound (Lifebloom's bloom renews the full stack,
    // their own too, or grows it), Tranquil Grove (Tranquility grows it, once an ally every 8 sec), Quickening Grove
    // (Swiftmend on a full stack keeps their own Rejuvenation); Verdant Swiftmend (40% a stack), Overgrowth
    // (Swiftmend on a full stack: 50% of it to up to 4 within 10 yards), Grove Shelter (a stack grown full or renewed
    // in full shields the ally for 60% of spell power, 6 sec, once an ally every 12 sec), Wild Bloom (Wild Growth 15%
    // more a Rejuvenation on its ally), Innervating Grove (Innervate on an ally grows their Rejuvenation there to the
    // full stack). Overgrowth's and Grove Shelter's shares are stored as thirds too.
    constexpr float DEEP_ROOTS = 1.2f, NOURISHING_GROVE = 0.08f, THORNED_GROVE = 1.25f, HEARTWOOD = 0.25f;
    constexpr float VERDANT_SWIFTMEND = 0.4f, OVERGROWTH_SHARE = 0.5f * RUNE_THIRD, OVERGROWTH_RANGE = 10.0f;
    constexpr float GROVE_SHELTER = 0.6f * RUNE_THIRD, WILD_BLOOM = 0.15f;
    constexpr int32 GROVE_SHELTER_MS = 6000, EVERGREEN_MS = 18000;
    constexpr uint32 TRANQUIL_GROVE_MS = 8000, GROVE_SHELTER_EVERY_MS = 12000;
    constexpr std::size_t WILD_SEEDING_GROWTHS = 4, OVERGROWTH_ALLIES = 4;

    // Iron Reckoning's modifiers: slot (0 Impact, 1 Empowerment, 2 Hold) x 5 + choice.
    enum IronModifier : uint8
    {
        MOD_IRON_CRUSHING_REPRISAL, MOD_IRON_WIDE_RECKONING, MOD_IRON_IMMOVABLE, MOD_IRON_SHOCKWAVE,
        MOD_IRON_CONCUSSIVE,
        MOD_IRON_RETALIATION, MOD_IRON_SHAKING_GROUND, MOD_IRON_SUNDERING_FORCE, MOD_IRON_VENGEFUL_DEVASTATION,
        MOD_IRON_RENDING_IMPACT,
        MOD_IRON_FORTIFIED_BULWARK, MOD_IRON_SHIELDED_ADVANCE, MOD_IRON_COMMANDING_FORCE, MOD_IRON_LAST_BASTION,
        MOD_IRON_WALL_OF_IRON,
    };

    // Iron Reckoning's tuning (its rework: healing for each enemy that hits the shield): Shield Block raises a 14 sec
    // Iron Bulwark about the Hero, absorbing up to 20% of their maximum health from every side (rune_power.cpp makes
    // it 60%). Shield Slam takes 5 sec off Shield Block's cooldown, Revenge 3, Devastate 2 (IRON_*_SOONER_MS), so it
    // comes round. Each attack they block while the bulwark holds mends them for 0.4% of their maximum health (1.2%
    // with rune power), no limit. Shield Slam in it releases an Iron impact once: 20% of Shield Slam's hit plus all
    // the bulwark absorbed (that part at most 150% of their attack power), to every enemy within 8 yards (no limit);
    // the bulwark stays. Each enemy it hits mends them for 3.5% of their maximum health, at least 2 enemies' worth, 8
    // at most (7% to 28%; 21% to 84% with rune power's healing). In the bulwark: Revenge makes the impact 20%
    // stronger, Thunder Clap reach 10 yards, Devastate 15% stronger (each once).
    constexpr float IRON_BULWARK_PCT = 20.0f, IRON_SLAM_SHARE = 0.2f, IRON_ABSORBED_SHARE = 1.0f, IRON_AP_CAP = 1.5f;
    constexpr float IRON_RANGE = 8.0f, IRON_CLAP_RANGE = 10.0f, IRON_REVENGE = 1.2f, IRON_DEVASTATE = 1.15f;
    constexpr uint32 IRON_BULWARK_MS = 14000;
    constexpr int32 IRON_SLAM_SOONER_MS = 5000, IRON_REVENGE_SOONER_MS = 3000, IRON_DEVASTATE_SOONER_MS = 2000;
    constexpr float IRON_MEND_PCT = 3.5f, IRON_MEND_MOST_PCT = 28.0f, IRON_BLOCK_MEND_PCT = 0.4f;
    constexpr std::size_t IRON_MEND_FLOOR = 2;      // enemies counted at least
    // Its options: Crushing Reprisal (30% more), Wide Reckoning (30% more to every enemy past the first), Immovable
    // (released as the bulwark ends instead, 125%), Shockwave Reckoning (Shockwave in it releases it once more, 60%,
    // and a quarter of its mending), Concussive Reckoning (Concussion Blow in it: its first target 25% of attack power
    // more); Retaliation (Revenge 40%), Shaking Ground (after Thunder Clap, 12 yards), Sundering Force (Devastate
    // 30%), Vengeful Devastation (Devastate in it: the next Revenge 20% more), Rending Impact (their Rend target: 30%
    // of it over 6 sec); Fortified Bulwark (20% more), Shielded Advance (Shield Slam: 20% faster and 1.2% of maximum
    // health absorbed, 4 sec), Commanding Force (60% more threat; its enemies deal them 4% less for 6 sec), Last
    // Bastion (Revenge in the bulwark mends 0.5% of maximum health for each enemy within 8 yards, 4% at most), Wall
    // of Iron (the impact heals them 2% of maximum health, 5% under Shield Wall, 10 sec apart).
    constexpr float CRUSHING_REPRISAL = 1.3f, IMMOVABLE_MORE = 1.25f, SHOCKWAVE_RECKONING = 0.6f, CONCUSSIVE_AP = 0.25f;
    constexpr float SHOCKWAVE_MEND = 0.25f;
    constexpr float RETALIATION = 1.4f, SHAKING_GROUND_RANGE = 12.0f, SUNDERING_FORCE = 1.3f, VENGEFUL_REVENGE = 1.2f;
    constexpr float RENDING_IMPACT_SHARE = 0.3f, FORTIFIED_BULWARK = 1.2f, SHIELDED_ADVANCE_PCT = 1.2f;
    constexpr float IRON_COMMANDING_THREAT = 0.6f, COMMANDING_FORCE_LESS_PCT = 4.0f;
    constexpr float BASTION_PCT = 0.5f, BASTION_MOST_PCT = 4.0f;
    constexpr float WALL_OF_IRON_PCT = 2.0f, WALL_OF_IRON_WALL = 5.0f;
    constexpr int32 RENDING_IMPACT_MS = 6000, SHIELDED_ADVANCE_MS = 4000, COMMANDING_FORCE_MS = 6000;
    constexpr uint32 WALL_OF_IRON_EVERY_MS = 10000;
    constexpr float WIDE_RECKONING = 1.3f;

    // The Crimson Tempo's modifiers: slot (0 Rhythm, 1 Crescendo, 2 Cadence) x 5 + choice.
    enum TempoModifier : uint8
    {
        MOD_TEMPO_QUICKENED, MOD_TEMPO_FORGIVING, MOD_TEMPO_FIFTH_BEAT, MOD_TEMPO_RENDING, MOD_TEMPO_SWEEPING,
        MOD_TEMPO_THUNDERING, MOD_TEMPO_BLOODIED, MOD_TEMPO_EXECUTIONERS, MOD_TEMPO_BLADESTORM, MOD_TEMPO_OVERPOWERING,
        MOD_TEMPO_BATTLE_TRANCE, MOD_TEMPO_SECOND_WIND, MOD_TEMPO_LINGERING, MOD_TEMPO_ENRAGED, MOD_TEMPO_VICTORIOUS,
    };

    // The Crimson Tempo's tuning: Mortal Strike or Bloodthirst opens a Tempo for 8 sec (renewed by each). In it, each
    // of the Hero's melee abilities unlike the one before it adds a Beat (4 at most; 5% Physical damage each), a repeat
    // loses one. At 4 Beats Mortal Strike or Bloodthirst is a Crescendo: 150% more, and a Crescendo Wave of 57% of
    // attack power for each Beat spent, to its target and up to 4 other enemies within 8 yards. Overpower's first in a
    // Tempo adds 2 Beats; Whirlwind's first makes it 2 sec longer; Execute at 4 Beats releases the Wave at 50%.
    constexpr uint32 TEMPO_MS = 8000, QUICK_TEMPO_MS = 10000, TEMPO_WHIRL_MS = 2000, TEMPO_CHECK_MS = 500;
    constexpr uint8 TEMPO_BEATS = 4, FIFTH_BEATS = 5, OVERPOWER_BEATS = 2;
    constexpr int32 BEAT_PCT = 5, ENRAGED_BEAT_PCT = 6;
    constexpr float CRESCENDO = 2.5f, FIFTH_CRESCENDO = 2.9f, WAVE_AP = 0.57f, WAVE_RANGE = 8.0f;
    constexpr float EXECUTE_WAVE = 0.5f;
    constexpr std::size_t WAVE_OTHERS = 4, THUNDERING_OTHERS = 8;
    // Its options: Quickened Tempo (10 sec), Forgiving Rhythm (a repeat adds a Beat), Fifth Beat (5 Beats, 190%
    // more), Rending Beat (Rend 2 Beats, its ticks 20% harder in Tempo), Sweeping Rhythm (in Sweeping Strikes, each
    // Beat strikes another enemy for 40% of a weapon swing); Thundering Crescendo (8 others, 20% more to them),
    // Bloodied Crescendo (60% of the hit over 6 sec), Executioner's Crescendo (the next Execute within 5 sec at any
    // health, free, 80% more), Bladestorm Finale (Bladestorm at full Beats spends them: each spin 25% more and a Wave
    // at 40%), Overpowering Crescendo (Overpower ready, as after a dodge); Battle Trance (20 Rage), Second Wind (3% of
    // maximum health), Lingering Tempo (1 Beat left, 15 sec apart), Enraged Cadence (6% a Beat in Death Wish, 15 sec
    // off its cooldown a Crescendo), Victorious Cadence (Victory Rush for 10 sec).
    constexpr float RENDING_BEAT = 1.2f, SWEEPING_SHARE = 0.4f, SWEEPING_RANGE = 8.0f, THUNDERING_MORE = 1.2f;
    constexpr float BLOODIED_SHARE = 0.6f, EXECUTIONERS_MORE = 1.8f, BLADESTORM_MORE = 1.25f, BLADESTORM_WAVE = 0.4f;
    constexpr float TEMPO_SECOND_WIND_PCT = 3.0f * RUNE_THIRD;    // rune power triples it
    constexpr int32 BLOODIED_MS = 6000, EXECUTIONERS_MS = 5000, BATTLE_TRANCE_RAGE = 200, VICTORIOUS_MS = 10000;
    constexpr int32 ENRAGED_SOONER_MS = 15000;
    constexpr uint32 LINGERING_EVERY_MS = 15000, BLADESTORM_FINALE_MS = 6500;

    // The Condemned's modifiers: slot (0 Cut, 1 Sentence, 2 Oath) x 5 + choice.
    enum CondemnedModifier : uint8
    {
        MOD_CONDEMNED_DEEP_CUTS, MOD_CONDEMNED_PATIENT, MOD_CONDEMNED_RENDING, MOD_CONDEMNED_MEASURED,
        MOD_CONDEMNED_CRUEL,
        MOD_CONDEMNED_HEAVY, MOD_CONDEMNED_PUBLIC, MOD_CONDEMNED_BLEEDING, MOD_CONDEMNED_STEEL, MOD_CONDEMNED_FINAL,
        MOD_CONDEMNED_BLOOD_PRICE, MOD_CONDEMNED_GRIM, MOD_CONDEMNED_OPEN_WOUNDS, MOD_CONDEMNED_BERSERKER,
        MOD_CONDEMNED_WRATHFUL,
    };

    // The Condemned's tuning: Rend condemns its target for 30 sec (one at a time). Mortal Strike (2 Wounds), Slam,
    // Overpower (2) and Whirlwind striking it carve Wounds, 5 at most, each 3% more Physical damage from the Hero to
    // it. At 5 (3 below 20% health) Execute there at any health is the Sentence: the axe falls with it, 70% of attack
    // power a Wound spent, as Physical.
    constexpr int32 CONDEMNED_MS = 30000;
    constexpr uint8 CONDEMNED_WOUNDS = 5, PATIENT_WOUNDS = 7, EXECUTE_RANGE_LESS = 2;
    constexpr float WOUND_PCT = 3.0f, DEEP_CUTS_PCT = 5.0f, AXE_AP = 0.7f, CONDEMNED_EXECUTE_PCT = 20.0f;
    // Its options: Deep Cuts (5% a Wound), Patient Blade (7, 5 below 20%), Rending Cuts (Rend 15% harder a Wound),
    // Measured Slam (Slam 2), Cruel Strikes (Heroic Strike and Cleave a Wound and 5 Rage back); Heavy Sentence (30%
    // more), Public Execution (10% more, 25% of it to up to 4 others within 8 yards), Bleeding Sentence (15% over 6
    // sec), Sentence of Steel (Bladestorm's spins carve, a Sentence 30 sec off its cooldown), Final Sentence (60% more
    // below 35% health); Blood Price (20 Rage), Grim Resolve (4% of maximum health), Open Wounds (1 Wound left),
    // Berserker's Oath (Berserker Rage 2 Wounds and 10 Rage), Wrathful Oath (Mortal Strike 3 in Death Wish, a Sentence
    // 10 sec off its cooldown).
    constexpr float RENDING_CUTS = 0.15f, HEAVY_SENTENCE = 1.3f, PUBLIC_EXECUTION = 1.1f, PUBLIC_SHARE = 0.25f;
    constexpr float PUBLIC_RANGE = 8.0f, BLEEDING_SENTENCE_SHARE = 0.15f, FINAL_SENTENCE = 1.6f;
    constexpr float FINAL_BELOW_PCT = 35.0f;
    constexpr float GRIM_RESOLVE_PCT = 4.0f * RUNE_THIRD;
    constexpr int32 BLEEDING_SENTENCE_MS = 6000, CRUEL_RAGE = 50, BLOOD_PRICE_RAGE = 200, BERSERKER_RAGE_GAIN = 100;
    constexpr int32 STEEL_SOONER_MS = 30000, WRATHFUL_OATH_SOONER_MS = 10000;
    constexpr uint8 BERSERKER_WOUNDS = 2, WRATHFUL_WOUNDS = 3;
    constexpr std::size_t PUBLIC_TARGETS = 4;

    // The Festering Host's modifiers: slot (0 Rot, 1 Burst, 2 Plague) x 5 + choice.
    enum HostModifier : uint8
    {
        MOD_HOST_SWOLLEN, MOD_HOST_HORDE, MOD_HOST_ENDURING, MOD_HOST_GNAWING, MOD_HOST_BONE,
        MOD_HOST_CORPSE_ECHO, MOD_HOST_DEFILING, MOD_HOST_PLAGUE_BURST, MOD_HOST_CORPSE_EXPLOSION, MOD_HOST_BLIGHTED,
        MOD_HOST_VIRULENCE, MOD_HOST_EBON_PLAGUE, MOD_HOST_DEATH_PACT, MOD_HOST_GARGOYLE, MOD_HOST_FEAST,
    };

    // The Festering Host's tuning: Scourge Strike on an enemy with both the Hero's diseases raises a Festering Husk
    // by it for 15 sec (3 at most, a 4th replacing the oldest), swinging every 2 sec for 16% of attack power as Shadow.
    // Death Coil bursts every Husk within 10 yards of its target: each 31% of attack power for every Husk bursting, to
    // the enemy it attacked, a tenth of that to the other enemies within 6 yards of it, giving them the diseases. The
    // ghoul's Claw on a Husk's enemy: the Husks 20% faster for 6 sec; a Husk in the Hero's Death and Decay bursts 50%
    // more; Pestilence bursts them at 70%.
    constexpr uint32 HUSK_MS = 15000, ENDURING_HUSK_MS = 20000, HUSK_SWING_MS = 2000, HUSK_HASTE_MS = 6000;
    constexpr std::size_t HUSKS = 3, HORDE_HUSKS = 5;
    constexpr float HUSK_SWING_AP = 0.16f, HUSK_BURST_AP = 0.31f, HUSK_SPLASH = 0.1f, HUSK_SPLASH_RANGE = 6.0f;
    constexpr float HUSK_BURST_RANGE = 10.0f, HUSK_HASTE = 1.2f, HUSK_DND = 1.5f, HUSK_PESTILENCE = 0.7f;
    constexpr uint32 NPC_FESTERING_HUSK = 913560, NPC_DK_GHOUL = 26125;
    // Its options: Swollen Husks (40% more), Shambling Horde (5, and Blood Strike raises one, 30 sec apart), Enduring
    // Husks (20 sec, 15% harder swings), Gnawing Husks (25% more to the ghoul's target, 10 sec off Raise Dead a Husk),
    // Bone Husks (a Bone Shield charge back a Husk, 3 every 20 sec; 35% more while it holds); Corpse Echo (20% a
    // Husk: another where it burst), Defiling Burst (250% more in Death and Decay), Plague Burst (Pestilence 130%),
    // Corpse Explosion (bursts every Husk for 130%, no corpse needed), Blighted Burst (15% over 10 sec); Virulence
    // (the diseases 2 sec longer), Ebon Plague (15% more Shadow damage for 8 sec), Death Pact (on a Husk: 20% of
    // maximum health), Gargoyle's Host (Gargoyle Strike raises one, 8 sec apart), Anti-Magic Feast (2% of maximum
    // health absorbed a Husk in Anti-Magic Shell).
    constexpr float SWOLLEN_HUSKS = 1.4f, ENDURING_SWING = 1.15f, GNAWING_HUSKS = 1.25f, BONE_HUSKS = 1.35f;
    constexpr float CORPSE_ECHO_CHANCE = 20.0f, DEFILING_BURST = 3.5f, PLAGUE_BURST = 1.3f, CORPSE_BURST = 1.3f;
    constexpr float BLIGHTED_SHARE = 0.15f, EBON_PLAGUE_PCT = 15.0f, HOST_PACT_PCT = 20.0f;
    constexpr float FEAST_PCT = 2.0f * RUNE_THIRD, CORPSE_EXPLOSION_REACH = 30.0f;
    constexpr int32 GNAWING_SOONER_MS = 10000, BLIGHTED_MS = 10000, EBON_PLAGUE_MS = 8000, VIRULENCE_MS = 2000;
    constexpr int32 FEAST_MS = 10000;
    constexpr uint32 HORDE_EVERY_MS = 30000, BONE_HUSK_EVERY_MS = 20000, GARGOYLE_HUSK_EVERY_MS = 8000;
    constexpr uint8 BONE_HUSK_CHARGES = 3;

    // The Returning Glaive's modifiers: slot (0 Anchor, 1 Recall, 2 Fury) x 5 + choice.
    enum GlaiveModifier : uint8
    {
        MOD_GLAIVE_DEEP_ANCHOR, MOD_GLAIVE_TWIN, MOD_GLAIVE_SEARING, MOD_GLAIVE_DEMONIC, MOD_GLAIVE_FELBLADE,
        MOD_GLAIVE_WIDE, MOD_GLAIVE_RENDING, MOD_GLAIVE_FEL_RUSH, MOD_GLAIVE_NOVA, MOD_GLAIVE_EYE,
        MOD_GLAIVE_HUNGERING, MOD_GLAIVE_MOMENTUM, MOD_GLAIVE_BLURRED, MOD_GLAIVE_VENGEFUL, MOD_GLAIVE_BARRAGE,
    };

    // The Returning Glaive's tuning: Throw Glaive buries the glaive in its first target for 10 sec (Anchored), Recall
    // Glaive in its place. Chaos Strike there deals 5% more a Charge, then adds one (5 at most); Blade Dance adds one
    // (once a dance), Eye Beam one every 0.5 sec. The recall (Recall Glaive, or the glaive running out) cuts every
    // enemy on the line between them and the Hero (1.5 yards either side) for 10% of attack power plus 7% a Charge as
    // Shadow, the Anchored double. Fel Rush through it recalls it at 60%, the dash its line.
    constexpr int32 ANCHOR_MS = 10000, DEEP_ANCHOR_MS = 15000;
    constexpr uint8 GLAIVE_CHARGES = 5, DEEP_CHARGES = 7, FULL_CATCH = 5;
    constexpr float GLAIVE_STRIKE_MORE = 0.05f, RECALL_AP = 0.10f, RECALL_CHARGE_AP = 0.07f, RECALL_ANCHORED = 2.0f;
    constexpr float RECALL_HALF_WIDTH = 1.5f, FEL_RUSH_RECALL = 0.6f;
    constexpr uint32 EYE_CHARGE_MS = 500, DANCE_CHARGE_MS = 1500, FEL_RUSH_DASH_MS = 200;
    // Its options: Deep Anchor (15 sec, 7 Charges), Twin Glaives (a second in the ricochet target: its Charges the
    // first's, 30% of its recall), Searing Anchor (4% of attack power as Shadow a second), Demonic Anchor (Chaos
    // Strike 2 in Metamorphosis), Felblade Anchor (Felblade 3); Wide Recall (3 yards), Rending Recall (20% of the hit
    // over 6 sec), Fel Rush Recall (100%), Nova Recall (Chaos Nova within 8 yards: 3 Charges, then the recall, its cut
    // stunning 1 sec), Eye of the Glaive (a Charge every 0.2 sec); Hungering Glaive (5 Rage a Charge), Glaive Momentum
    // (5 or more: 4 sec off Throw Glaive), Blurred Catch (5 or more: Blur for 4 sec, Chaos Strike 25% more while it
    // lasts), Vengeful Catch (Vengeful Retreat recalls it in full), Barrage Glaive (Fel Barrage within 8 yards a Charge
    // every 0.25 sec).
    constexpr float TWIN_SHARE = 0.3f, SEARING_AP = 0.04f, GLAIVE_WIDE_HALF_WIDTH = 3.0f, RENDING_RECALL_SHARE = 0.2f;
    constexpr float GLAIVE_NEAR = 8.0f, BLURRED_MORE = 1.25f;
    constexpr int32 RENDING_RECALL_MS = 6000, NOVA_STUN_MS = 1000, HUNGERING_RAGE = 50, MOMENTUM_SOONER_MS = 4000;
    constexpr int32 BLURRED_MS = 4000;
    constexpr uint32 EYE_OF_THE_GLAIVE_MS = 200, BARRAGE_CHARGE_MS = 250, SEARING_EVERY_MS = 1000;
    constexpr uint8 DEMONIC_CHARGES = 2, FELBLADE_CHARGES = 3, NOVA_CHARGES = 3;

    // The Final Verdict's modifiers: slot (0 Zeal, 1 Verdict, 2 Sentence) x 5 + choice.
    enum VerdictModifier : uint8
    {
        MOD_VERDICT_FERVENT, MOD_VERDICT_EXORCIST_ZEAL, MOD_VERDICT_CADENCE, MOD_VERDICT_STORM, MOD_VERDICT_SWIFT,
        MOD_VERDICT_HEAVY, MOD_VERDICT_ECHOING, MOD_VERDICT_CONSECRATED, MOD_VERDICT_EXORCIST, MOD_VERDICT_CRUSADER,
        MOD_VERDICT_SENTENCE, MOD_VERDICT_FINAL, MOD_VERDICT_BURNING, MOD_VERDICT_MOMENTUM, MOD_VERDICT_WRATHFUL,
    };

    // The Final Verdict's tuning: Crusader Strike, Divine Storm, Exorcism and Hammer of Wrath each grant a Zeal (5 at
    // most, 20 sec, renewed). Judgement spends it all on the Verdict: 40% of the Hero's power plus 45% a Zeal, Holy, a
    // melee strike (it crits); power: the higher of Holy spell power and half the attack power. In Avenging Wrath,
    // Crusader Strike grants one more; with Seal of Righteousness the Verdict strikes with the seal once a Zeal; on an
    // enemy below 20% it readies Hammer of Wrath.
    constexpr uint8 ZEAL_MOST = 5, CADENCE_SEALS = 4, STORM_ZEAL_MOST = 3, STORM_ZEAL_LONE = 2, MOMENTUM_ZEAL = 4;
    constexpr int32 ZEAL_MS = 20000;
    constexpr float VERDICT_POWER = 0.4f, VERDICT_ZEAL = 0.45f, VERDICT_HAMMER_PCT = 20.0f;
    constexpr float SEAL_AP = 0.022f, SEAL_SP = 0.044f;      // Seal of Righteousness' own (spell_paladin.cpp)
    // Its options: Fervent Strikes (Crusader Strike 2), Exorcist Zeal (Exorcism 2, cast 50% faster: its marker's spell
    // modifier), Righteous Cadence (every 4th seal hit one), Storm of Zeal (Divine Storm one an enemy, 3 at most, 2 on
    // a lone one), Swift Judgement (8 sec: its marker's); Heavy Hammer (25% more), Echoing Verdict (30% again 1.5 sec
    // later), Consecrated Verdict (in their Consecration 30% more, 20% of it to the others there), Exorcist Verdict
    // (Exorcism ready and instant; Exorcism a lesser Verdict at 50%, spending none), Crusader Verdict (Crusader Strike
    // ready, and its next hit 80% of power more as Holy); Sentence (15% more Holy damage from them for 10 sec), Final
    // Judgement (60% more below 35%), Burning Sentence (25% over 6 sec), Zealous Momentum (4 or more: 25% faster for 6
    // sec), Wrathful Verdict (4 sec off Avenging Wrath a Zeal).
    constexpr float HEAVY_HAMMER = 1.25f, ECHOING_VERDICT_SHARE = 0.3f, CONSECRATED_VERDICT = 1.3f;
    constexpr float CONSECRATED_SHARE = 0.2f;
    constexpr float EXORCIST_SHARE = 0.5f, CRUSADER_VERDICT_POWER = 0.8f, VERDICT_SENTENCE_PCT = 15.0f;
    constexpr float FINAL_JUDGEMENT = 1.6f, FINAL_JUDGEMENT_BELOW_PCT = 35.0f, BURNING_SENTENCE_SHARE = 0.25f;
    constexpr int32 VERDICT_SENTENCE_MS = 10000, BURNING_SENTENCE_MS = 6000, ZEALOUS_MOMENTUM_MS = 6000;
    constexpr int32 CRUSADER_VERDICT_MS = 10000, WRATHFUL_VERDICT_SOONER_MS = 4000;
    constexpr uint32 ECHOING_VERDICT_MS = 1500;
    constexpr float VERDICT_GROUND_REACH = 30.0f;    // Consecrated Verdict: the enemies looked for in the ground

    // The Rising Dragon's modifiers: slot (0 Flow, 1 Dragon, 2 Spirit) x 5 + choice.
    enum DragonModifier : uint8
    {
        MOD_DRAGON_TIGER_FLOW, MOD_DRAGON_BLACKOUT_COMBO, MOD_DRAGON_FISTS, MOD_DRAGON_CRANE_FLOW, MOD_DRAGON_UNBROKEN,
        MOD_DRAGON_GREATER, MOD_DRAGON_TWIN, MOD_DRAGON_COILING, MOD_DRAGON_BREATH, MOD_DRAGON_SERPENTS_WAKE,
        MOD_DRAGON_STORM, MOD_DRAGON_INNER_PEACE, MOD_DRAGON_BLACKOUT_STRIKE, MOD_DRAGON_COMBO, MOD_DRAGON_ANCIENT,
    };

    // The Rising Dragon's tuning: each Windwalker strike unlike the last adds a Dragon Coil (5 at most, 15 sec,
    // renewed), 2% more Windwalker damage each (Coil's spell modifier). Rising Sun Kick at 5 is Rising Dragon: the
    // Coils spent, a jade dragon bursts from its target for 75% of attack power as Nature, a melee strike (it crits).
    constexpr uint8 DRAGON_COILS = 5;
    constexpr int32 DRAGON_COIL_MS = 15000, COIL_PCT = 2, UNBROKEN_COIL_PCT = 3;
    constexpr float DRAGON_AP = 0.75f;
    // Its options: Tiger Flow (Tiger Palm 2), Blackout Combo (Blackout Kick after Tiger Palm 2), Fists of the Dragon (a
    // Coil a Fists of Fury strike), Crane Flow (Spinning Crane Kick a Coil a point past 2), Unbroken Flow (repeats too,
    // 3% a Coil); Greater Dragon (35% more), Twin Dragons (35% again 1 sec later), Coiling Dragon (40% over 6 sec),
    // Dragon's Breath (25% to every enemy within 8 yards of the target, itself too), Serpent's Wake (Whirling Dragon
    // Punch ready, its next 50% more); Storm Dragon (10 sec off Storm, Earth, and Fire), Inner Peace (40 Energy),
    // Blackout Strike (Blackout Kick ready, its next 2 100% more), Dragon Combo (3 combo points), Ancient Dragon (60%
    // more below 35%).
    constexpr uint8 TIGER_FLOW_COILS = 2, BLACKOUT_COMBO_COILS = 2, CRANE_FLOW_PAST = 2, BLACKOUT_STRIKES = 2;
    constexpr int8 DRAGON_COMBO_POINTS = 3;
    constexpr float GREATER_DRAGON = 1.35f, TWIN_DRAGON_SHARE = 0.35f, COILING_SHARE = 0.4f, BREATH_SHARE = 0.25f;
    constexpr float BREATH_RANGE = 8.0f, SERPENTS_WAKE = 1.5f, BLACKOUT_STRIKE_MORE = 2.0f, ANCIENT_DRAGON = 1.6f;
    constexpr float ANCIENT_BELOW_PCT = 35.0f;
    constexpr int32 COILING_MS = 6000, STORM_DRAGON_SOONER_MS = 10000, INNER_PEACE_ENERGY = 40, SERPENT_MS = 10000;
    constexpr uint32 TWIN_DRAGON_MS = 1000, SERPENT_SPIN_MS = 1500;

    // The Hollow Congregation's modifiers (its Extended Options, a redesign): slot (0 Congregation, 1 Sermon, 2
    // Command) x 5 + choice. The Sermon's first three are the ones it had; the other two slots are new (their picks
    // reset: titan_runes_zz_extended_reset.sql).
    enum HollowModifier : uint8
    {
        MOD_FOLLOWING_SHADOWS, MOD_HAUNTED_GROUND, MOD_POSSESSION, MOD_PLAGUE_SERMON, MOD_MOONLIT_CONGREGATION,
        MOD_UNISON, MOD_DISSONANCE, MOD_ACCUSATION, MOD_DEVOURING_COMMAND, MOD_FROSTBOUND_SERMON,
        MOD_LAST_WORD, MOD_PROCESSION, MOD_SILENT_WITNESS, MOD_FEEDING_THE_VOID, MOD_RENEWED_WITNESS,
    };

    // The Hollow Congregation's tuning: an echo's channel ticks for 45% of the Hero's Mind Flay tick; a barrage is 3
    // bolts each, 0.4 sec apart, 60% of a tick each.
    constexpr uint32 HOLLOW_ECHO_MS = 10000, BARRAGE_SPACING_MS = 400;
    constexpr std::size_t MAX_HOLLOW_ECHOES = 3;
    constexpr uint32 BARRAGE_BOLTS = 3;
    constexpr float HOLLOW_SHARE = 0.45f, BARRAGE_SHARE = 0.6f, UNISON_BARRAGE = 1.2f, SCREAM_SHARE = 1.5f;
    constexpr float HOLLOW_RANGE = 40.0f, SCREAM_WIDTH = 2.0f;
    constexpr float LAST_WORD_TICKS = 3.0f;
    constexpr std::size_t SCREAM_TARGETS = 5;
    // The Extended Options: each distinct damage over time of the Hero's on an echo's target, 5% more (5 at most).
    // Its interactions: a barrage ending on their Shadow Word: Pain target leaves a patch, 18% of spell power a
    // second to up to 5 enemies for 4 sec (renewed); one barrage bolt of each echo also strikes another of their
    // Corruption targets within 8 yards for half. New options: Following Shadows 15% more (the echoes follow the
    // Hero), Haunted Ground 20% more and 10 yards farther (they stay), Possession 20% more (each keeps to and follows
    // its own target), Plague Sermon (barrage bolts on their Corruption target 20% more), Moonlit Congregation (a
    // channel on their Moonfire target: 10% of spell power as Arcane), Devouring Command (Shadow Bolt: an echo to its
    // target, a 30% hit, 8 sec apart), Frostbound Sermon (Frostbolt on an echo's target: its next barrage strikes one
    // more within 8 yards for half), Procession (Mind Blast: the echoes beside its target, the first bolt 30% more),
    // Silent Witness (the Hero moving: 25% more), Feeding the Void (their Drain Soul on the target: 20% more),
    // Renewed Witness (a barrage done in their Renew: 30% of spell power healed, 8 sec apart).
    constexpr uint32 PATCH_MS = 4000, PATCH_TICK_MS = 1000, DEVOURING_EVERY_MS = 8000, WITNESS_EVERY_MS = 8000;
    constexpr float DOT_STEP = 0.05f, PATCH_POWER = 0.18f, CORRUPTION_SHARE = 0.5f, SPLIT_RANGE_HOLLOW = 8.0f;
    constexpr float FOLLOWING = 1.15f, HAUNTED = 1.2f, HAUNTED_RANGE = 10.0f, POSSESSION = 1.2f, PLAGUE_SERMON = 1.2f;
    constexpr float MOONLIT_POWER = 0.1f, DEVOURING_POWER = 0.3f, FROSTBOUND_SHARE = 0.5f, PROCESSION = 1.3f;
    constexpr float SILENT_WITNESS = 1.25f, FEEDING = 1.2f, WITNESS_POWER = 0.3f, PATCH_RADIUS = 6.0f;
    constexpr std::size_t MAX_DOTS = 5, PATCH_TARGETS = 5;

    // The Shattered Sun's modifiers: slot (0 Sunshard, 1 Fracture, 2 Collapse) x 5 + choice.
    enum SunModifier : uint8
    {
        MOD_TWIN_SUNS, MOD_ORBITING_SUN, MOD_SOLAR_ANCHOR, MOD_LUNAR_SHARD, MOD_STORM_SHARD,
        MOD_SPLINTERSTORM, MOD_SOLAR_LANCE, MOD_SCALDING_GROUND, MOD_FROZEN_FLASH, MOD_FLAME_BURST,
        MOD_IMPLOSION, MOD_CHAIN_REACTION, MOD_SECOND_SUNRISE, MOD_SHATTERING_LANCE, MOD_FROSTFIRE_COLLAPSE,
    };

    // The Shattered Sun's tuning (its rework): Fireball (the Hero's own) embeds a Sunshard in its target for 10 sec,
    // in 5 enemies at most (a new one replaces the oldest). Frostbolt on a shard fractures it: 90% of the Hero's
    // Fire and Frost spell power (SunPower) to the host, 55% to every other enemy within 8 yards of it (up to 4),
    // and the host's Broken Core (8 sec): their next Fireball there collapses it for 60% to it and up to 4 within 6
    // yards, each taking a new Sunshard. Ice Lance on a Broken Core: 35% as Frost, once a Core; a fracture on their
    // Flame Shock target makes it 2 sec longer (6 sec an application). "Alone": no other enemy within 8 yards of
    // the host (the cleaving options' single-target half).
    constexpr std::size_t SHARD_HOSTS = 5, FRACTURE_TARGETS = 4, COLLAPSE_TARGETS = 4, SUN_TARGETS = 5;
    constexpr int32 SUNSHARD_MS = 10000, BROKEN_CORE_MS = 8000, SUN_FLAME_MS = 2000, SUN_FLAME_MOST_MS = 6000;
    constexpr float FRACTURE_HOST = 0.9f, FRACTURE_SPLASH = 0.55f, FRACTURE_RADIUS = 8.0f, COLLAPSE_POWER = 0.6f;
    constexpr float COLLAPSE_RADIUS = 6.0f, CORE_LANCE_POWER = 0.35f;
    // Its options: Twin Suns (a fracture embeds a shard in every enemy it splashes that holds none; alone the host
    // 25% more), Orbiting Sun (2 sec later the host again for 35% of its hit), Solar Anchor (the shard stays where
    // its host stood, 10 sec: Frostbolt on any enemy within 6 yards of it fractures it, the host 30% more), Lunar
    // Shard (a fracture on their Moonfire target: 45% as Arcane to it and every enemy splashed), Storm Shard (Chain
    // Lightning embeds in every enemy it strikes: their fractures 65% as Nature to the host); Splinterstorm (a 12
    // yard cone away from the Hero as well, up to 4 others 60% of the host's; alone the host 25% more), Solar Lance
    // (up to 3 behind the host within 15 yards, 110% of the host's; alone 25% more), Scalding Ground (6 yards, 4
    // sec, 11% a second to up to 5), Frozen Flash (Ice Lance fractures too, 6 sec apart), Flame Burst (their Flame
    // Shock spread to every enemy splashed, 6 sec apart; a host in it 25% more); Implosion (the collapse 50% more),
    // Chain Reaction (the collapse fractures one shard within 8 yards at half; none, the host for half a
    // fracture), Second Sunrise (1 sec later 60% of the collapse again on all it hit), Shattering Lance (Ice Lance's
    // Core hit 70%, to it and 2 within 6 yards, the next Fireball 20% quicker for 6 sec), Frostfire Collapse
    // (Frostfire Bolt fractures a shard and collapses a Core, each 15% stronger; on neither it embeds).
    constexpr float TWIN_ALONE = 1.25f, ORBIT_SHARE = 0.35f, SOLAR_ANCHOR = 1.3f, ANCHOR_REACH = 6.0f;
    constexpr float LUNAR_POWER = 0.45f, STORM_SHARD_POWER = 0.65f, SPLINTER_RANGE = 12.0f, SPLINTER_SHARE = 0.6f;
    constexpr float SPLINTER_HALF_ARC = float(M_PI) / 4, SPLINTER_ALONE = 1.25f, SOLAR_LANCE_RANGE = 15.0f;
    constexpr float SOLAR_LANCE_SHARE = 1.1f, SOLAR_LANCE_HALF_WIDTH = 2.0f, SOLAR_LANCE_ALONE = 1.25f;
    constexpr float SCALDING_RADIUS = 6.0f, SCALDING_POWER = 0.11f, FLAME_BURST_HOST = 1.25f;
    constexpr float IMPLOSION = 1.5f, CHAIN_RADIUS = 8.0f, CHAIN_SHARE = 0.5f, SUNRISE_SHARE = 0.6f;
    constexpr float SHATTERING_LANCE_POWER = 0.7f, SHATTERING_RADIUS = 6.0f, FROSTFIRE_SHARE = 1.15f;
    constexpr std::size_t SOLAR_LANCE_TARGETS = 3, SHATTERING_TARGETS = 2;
    constexpr uint32 SCALDING_MS = 4000, SUNRISE_DELAY_MS = 1000, ORBIT_DELAY_MS = 2000;
    constexpr uint32 FROZEN_FLASH_EVERY_MS = 6000, FLAME_BURST_EVERY_MS = 6000;

    // The Spectral Blade's modifiers (its Extended Options): slot (0 Execution Style, 1 Timing, 2 Aftermath) x 5 +
    // choice; each slot's first three are the ones it had (Quick Death is Fatal Opening now, Patient Killer Perfect
    // Ambush; Marked for Murder raises the Backstab mark).
    enum BladeModifier : uint8
    {
        MOD_EXECUTIONER, MOD_THOUSAND_CUTS, MOD_SHADOW_CLEAVE, MOD_FROST_PHANTOM, MOD_FLAME_PHANTOM,
        MOD_FATAL_OPENING, MOD_PERFECT_AMBUSH, MOD_OPEN_WOUND, MOD_MARKED_EXECUTION, MOD_CORRUPTED_BLADE,
        MOD_DEATH_FOLLOWS, MOD_VANISHING_ACT, MOD_MARKED_FOR_MURDER, MOD_RESTORING_PHANTOM, MOD_BLEEDING_FOLLOW,
    };

    // The Spectral Blade's tuning: Eviscerate's phantom strikes for 290% of its damage, 0.6 sec later; it cannot
    // crit and triggers nothing (a spell of its own). Its strike sweeps up to 2 other enemies within 8 yards for 30%
    // of it (Shadow Cleave: 3 for 40%). Each phantom's strike: Phantom Rush, Energy regenerating twice as fast for
    // 8 sec.
    constexpr uint32 PHANTOM_RUSH_MS = 8000;
    constexpr float PHANTOM_SHARE = 2.9f, EXECUTIONER = 1.3f, THOUSAND_CUTS = 1.15f, CLEAVE_SHARE = 0.4f;
    constexpr float PATIENT_KILLER = 1.3f, OPEN_WOUND = 1.2f, SWEEP_SHARE = 0.3f;
    constexpr float CLEAVE_RADIUS = 8.0f, FOLLOW_RANGE = 10.0f;
    constexpr uint32 PHANTOM_DELAY_MS = 600, QUICK_DEATH_MS = 100, PATIENT_KILLER_MS = 2000, CUT_SPACING_MS = 200;
    constexpr uint32 CUTS = 3;
    constexpr int32 OPEN_WOUND_MS = 4000, OPEN_WOUND_TICKS = 4, VANISHING_ACT_MS = 3000;
    constexpr std::size_t CLEAVE_TARGETS = 3, SWEEP_TARGETS = 2;
    // Its interactions: a Backstab hit marks its target for 6 sec, the phantom spending it for 25% more (Marked for
    // Murder 40%); the phantom's hit makes the next Sinister Strike 10 Energy cheaper (6 sec); on the Hero's Shadow
    // Word: Pain target, Phantom Wound: 20% of it over 6 sec. New options: Frost Phantom (their Frost Fever target:
    // 20% of attack power as Frost), Flame Phantom (their Flame Shock target: 20% of spell power as Fire), Fatal
    // Opening also the next builder 10 Energy cheaper, Marked Execution (their Hunter's Mark target: one more within
    // 8 yards for half), Corrupted Blade (their Corruption target: 25% of it as Shadow over 6 sec), Restoring Phantom
    // (in their Renew: 30% of spell power healed, 10 sec apart), Bleeding Follow-Through (their Rend target: the
    // next Sinister Strike 20% more, 6 sec).
    constexpr int32 BACKSTAB_MARK_MS = 6000, PHANTOM_DOT_MS = 6000;
    constexpr uint32 RESTORING_EVERY_MS = 10000;
    constexpr float BACKSTAB_MARK = 1.25f, MARKED_FOR_MURDER = 1.4f, PHANTOM_WOUND_SHARE = 0.2f, FROST_PHANTOM = 0.2f;
    constexpr float FLAME_PHANTOM = 0.2f, MARKED_EXECUTION = 0.5f, MARKED_EXECUTION_RANGE = 8.0f;
    constexpr float CORRUPTED_SHARE = 0.25f, RESTORING_POWER = 0.3f;

    // The Wild Hunt's modifiers: slot (0 Spectral Beast, 1 Hunting Behavior, 2 Final Attack) x 5 + choice.
    enum HuntModifier : uint8
    {
        MOD_ALPHA_PREDATOR, MOD_PACK_RAVAGER, MOD_GHOSTFANG, MOD_MARKED_ALPHA, MOD_FROSTFANG,
        MOD_FIXED_PREY, MOD_LONG_HUNT, MOD_SCATTERING_VOLLEY, MOD_ARCANE_HUNT, MOD_STORM_HUNT,
        MOD_FINAL_POUNCE, MOD_FRENZIED_FAREWELL, MOD_PARTING_HOWL, MOD_MARKED_FINALE, MOD_HEALING_COMPANION,
    };

    // The Wild Hunt's tuning: a Spectral Beast bites its prey every 1.5 sec for 11% of the Hero's ranged attack
    // power and tears up to 2 other enemies within 5 yards of it for 90% as much, for 10 sec (a Kill Command's or
    // a Multi-Shot's, one at each enemy it hits) or 4 sec (Bestial Wrath's: one a second while it lasts); 8 out at
    // most. Its prey dead, it hunts on: the Hero's target, else the nearest enemy. In Bestial Wrath, Kill Command
    // comes back in 5 sec.
    constexpr uint32 BEAST_MS = 10000, WRATH_BEAST_MS = 4000, WRATH_CALL_MS = 1000, WRATH_KILL_COMMAND_MS = 5000;
    constexpr std::size_t MAX_BEASTS = 8;
    constexpr uint32 BITE_MS = 1500, FAREWELL_SPACING_MS = 150;
    constexpr uint32 FAREWELL_BITES = 4;
    constexpr float BITE_RAP = 0.11f, RAVAGER_SHARE = 0.9f, BEAST_RANGE = 40.0f, RAVAGER_RADIUS = 5.0f;
    constexpr std::size_t RAVAGER_TARGETS = 2;
    // Its options: Alpha Predator (bites and tears 25% harder), Pack Ravager (the tear up to 3 for 80%), Ghostfang
    // (each bite and tear a refreshing bleed of 10% of it a second, 4 sec), Marked Alpha (the marked target 50% more
    // instead of 15%), Frostfang (their Frost Fever target: 2.5% of ranged attack power as Frost a bite); Fixed Prey
    // (the first prey 20% more), Long Hunt (14 sec; Bestial Wrath's 6), Scattering Volley (Multi-Shot up to 4: its
    // marker's spell modifier), Arcane Hunt, Storm Hunt; and as a beast fades, Final Pounce (a bite at 150%, its tear
    // too), Frenzied Farewell (4 quick bites at 40%), Parting Howl (Multi-Shot 1 sec sooner), Marked Finale, Healing
    // Companion.
    constexpr float ALPHA_PREDATOR = 1.25f, PACK_RAVAGER_SHARE = 0.8f, GHOSTFANG_SHARE = 0.1f, MARKED_ALPHA = 1.5f;
    constexpr float POUNCE = 1.5f, FAREWELL_SHARE = 0.4f;
    constexpr std::size_t PACK_RAVAGER_TARGETS = 3;
    constexpr int32 GHOSTFANG_MS = 4000, PARTING_MULTI_MS = 1000;
    constexpr uint32 LONG_HUNT_MS = 14000, LONG_WRATH_MS = 6000;
    // Its interactions: the beasts 15% more on the Hero's marked target; Arcane Shot on a beast's target, its next
    // bite there 20% more (Arcane Hunt 80%; one charge, 6 sec). Frostfang; Fixed Prey; Storm Hunt (Lightning Bolt:
    // the beasts on its target, the next bite 20% of spell power as Nature, 6 sec apart); Marked Finale (the end: 45%
    // of ranged attack power on the marked target, half of it to 2 nearby), Healing Companion (the end, their Mend
    // Pet on the pet: 5% of its health, 40% of ranged attack power to the prey, torn as a bite).
    constexpr float HUNT_MARK = 1.15f, ARCANE_CHARGE = 1.2f, ARCANE_HUNT = 1.8f;
    constexpr float FROSTFANG_RAP = 0.025f, FIXED_PREY = 1.2f, STORM_HUNT_SP = 0.2f, MARKED_FINALE_RAP = 0.45f;
    constexpr float MARKED_FINALE_SHARE = 0.5f, COMPANION_HEAL_PCT = 5.0f, COMPANION_RAP = 0.4f;
    constexpr uint32 HUNT_CHARGE_MS = 6000, STORM_HUNT_EVERY_MS = 6000;

    // Arcane Mind's modifiers (its Extended Options): slot (0 Invocation, 1 Manifestation, 2 Adaptation) x 5 +
    // choice; each slot's first three are the ones it had.
    enum MindModifier : uint8
    {
        MOD_ACCELERATED_THOUGHT, MOD_EXPANDING_INTELLECT, MOD_PATIENT_CALCULATION, MOD_STORM_CONDUIT,
        MOD_STARFALL_EQUATION,
        MOD_FOCUSED_INTENTION, MOD_FRACTURED_THOUGHT, MOD_LINGERING_EQUATION, MOD_MISSILE_SHARDS, MOD_ARCANE_CHARGE,
        MOD_UNBOUND_MIND, MOD_MENTAL_RESERVES, MOD_OVERCLOCKED_INTELLECT, MOD_KINDLED_THOUGHT, MOD_SHOCKING_CLARITY,
    };

    // Arcane Mind's tuning (its rework): Arcane Blast grants Insight (15 sec), up to 4; at 3 or more Arcane
    // Missiles spends it: free, and its Insight volley flies with it, 2 Insight missiles an Insight spent (8 at
    // most), each 75% of one of its own; the channel's own missiles are the rune's too (SPELL_CHANNEL_INSIGHT).
    constexpr uint8 INSIGHT_THRESHOLD = 3, MAX_INSIGHT = 4, PATIENT_INSIGHT = 6, ACCELERATED_EVERY = 3;
    constexpr uint32 MISSILES_PER_INSIGHT = 2, UNBOUND_SPACING_MS = 300, OVERCLOCK_SPACING_MS = 150;
    constexpr uint32 KINDLED_SPACING_MS = 200;
    constexpr float INSIGHT_SHARE = 0.75f, PATIENT_STEP = 0.3f, FOCUSED_INTENTION = 1.25f, OVERCLOCKED = 1.2f;
    constexpr float UNBOUND_BONUS = 1.1f, FRACTURED_SHARE = 0.35f, FRACTURED_ALONE = 1.25f, FRACTURED_RADIUS = 8.0f;
    constexpr float ARCANE_ECHO_SHARE = 0.4f, RESERVES_MANA_PCT = 3.0f;
    constexpr int32 ARCANE_ECHO_MS = 6000, ARCANE_CHARGE_MS = 6000;
    constexpr std::size_t FRACTURED_TARGETS = 2;
    // Its interactions: Arcane Barrage spends up to 2 Insight, 15% more each and an enemy within 8 yards each for
    // 30% of its hit; an empowered channel completed makes the next Arcane Blast instant (6 sec); a Lightning Bolt
    // hit grants Insight (8 sec apart); Arcane Explosion hitting 3 or more grants 1 (once a cast). Its options:
    // Expanding Intellect (a critical Arcane Blast 2 more Insight, a critical Explosion 1 more), Patient
    // Calculation (6 at most: 5 or 6 spent, still 8 missiles, 30% more each above 4), Storm Conduit 50% more (a
    // Lightning Bolt on an enemy the Hero's Arcane Blast hit in the last 15 sec), Starfall Equation (Starfire: 2
    // Insight 6 sec apart, the next Arcane Blast 50% more); Focused Intention 25% more, Fractured Thought (2 more
    // within 8 yards for 35%; alone 25% more), Lingering Equation 40% over 6 sec, Missile Shards (Frostbolt: an
    // Insight 8 sec apart, and the next volley 4 more missiles, its first splitting to 2 within 8 yards for half),
    // Arcane Charge (the channel completed: the next Arcane Blast strikes for 60% of spell power too, or the next
    // Explosion 30% on 5 within 8 yards); Unbound Mind (no channel: the Insight missiles alone, 0.3 sec apart, 10%
    // more), Mental Reserves (3% of maximum mana, Arcane Blast 30% more for 6 sec), Kindled Thought (Fire Blast
    // within 6 sec of the channel's end: 4 Insight missiles at its target), Shocking Clarity (in Lightning Shield:
    // 20% of spell power as Nature at its target for each Insight spent).
    constexpr uint8 BARRAGE_INSIGHT = 2, EXPANDING_BLAST = 2, EXPANDING_EXPLOSION = 1, STARFALL_INSIGHT = 2;
    constexpr uint32 BOLT_INSIGHT_EVERY_MS = 8000, STARFALL_EVERY_MS = 6000, BLASTED_MS = 15000;
    constexpr uint32 SHARDS_READY_MS = 15000, SHARDS_INSIGHT_EVERY_MS = 8000, KINDLED_AFTER_MS = 6000;
    constexpr uint32 SHARDS_EXTRA = 4, KINDLED_MISSILES = 4;
    constexpr float BARRAGE_STEP = 0.15f, BARRAGE_SPLASH = 0.3f, BARRAGE_RANGE = 8.0f, STORM_CONDUIT = 1.5f;
    constexpr float SHARDS_SHARE = 0.5f, SHARDS_RADIUS = 8.0f, CHARGE_BLAST_POWER = 0.6f, ARCANE_CHARGE_POWER = 0.3f;
    constexpr float ARCANE_CHARGE_RADIUS = 8.0f, CLARITY_POWER = 0.2f;
    constexpr std::size_t SHARDS_TARGETS = 2, ARCANE_CHARGE_TARGETS = 5, EXPLOSION_INSIGHT_ENEMIES = 3;

    // The Splintered Crown's modifiers: slot (0 Formation, 1 Flight, 2 Aftermath) x 3 + choice.
    // (Its Extended Options, a redesign: slot x 5 + choice; its picks reset, titan_runes_zz_extended_reset2.sql.)
    enum CrownModifier : uint8
    {
        MOD_GLACIAL_SPEAR, MOD_TWIN_FANGS, MOD_FROZEN_VOLLEY, MOD_HAILSTORM_CROWN, MOD_SPLINTERING_ICE,
        MOD_COLD_SNAP, MOD_BRITTLE_IMPACT, MOD_GATHERING_BLIZZARD, MOD_FROSTFIRE_FRACTURE, MOD_RUNIC_RIME,
        MOD_DEEP_FREEZE, MOD_GLACIAL_WOUND, MOD_PERMAFROST, MOD_WHITEOUT, MOD_COLD_FRONT,
    };

    // The Splintered Crown's tuning (its rework): a direct Frostbolt hit forms an Icicle (5 waiting at most), loosed
    // 1 sec later at the same victim for 40% of the Frostbolt's damage. Ice Lance looses 2 Icicles (25% of spell
    // power each), Cone of Cold one at each enemy it hits (5, 15%), Blizzard one each 2 sec of its channel (20%);
    // every Icicle leaves Frostbite (6 sec): the Hero's Frostbolt and Ice Lance 20% more there. "Alone": no other
    // enemy within 8 yards of the Icicle's target (the cleaving options' single-target half).
    constexpr uint8 MAX_ICICLES = 5, COLD_FRONT_EVERY = 6, DEEP_FREEZE_EVERY = 5, GATHERING_STACKS = 3;
    constexpr uint8 VOLLEY_ALONE_EVERY = 3, RIME_CHARGES = 2;
    constexpr uint32 ICICLE_DELAY_MS = 1000, TWIN_SPACING_MS = 200, RIME_MS = 10000, FRACTURE_EVERY_MS = 8000;
    constexpr uint32 HAILSTORM_MS = 2000, HAILSTORM_CROWN_MS = 1000;
    constexpr float ICICLE_SHARE = 0.4f, GLACIAL_SPEAR = 1.35f, ICICLE_RANGE = 45.0f, CROWN_ALONE_RADIUS = 8.0f;
    // Its options: Glacial Spear 35% more, Twin Fangs (35% of spell power, the second a wound of 20% over 4 sec),
    // Frozen Volley (Cone of Cold 2 at each, 15%; alone every third Frostbolt one more Icicle), Hailstorm Crown
    // (Blizzard's each second, 15%; alone Frostbolt's 25% more), Splintering Ice (2 more within 8 yards for half;
    // alone 30% more); Cold Snap (the next Frostbolt 25% faster), Brittle Impact (Frostbolt 25% more on the Hero's
    // Frostbite, Cone of Cold's Icicles 30%), Gathering Blizzard (each Frostbolt or Blizzard Icicle an Icicle more
    // on the next Ice Lance, 3 at most, 8 sec), Frostfire Fracture (Fire Blast on Frostbite: 60% to it and 2 within
    // 6 yards, 8 sec apart), Runic Rime (Icy Touch: the next 2 Frostbolts within 10 sec one more Icicle at 70%);
    // Deep Freeze (every fifth Icicle strike: the next Frostbolt 40% more), Glacial Wound (55% over 6 sec),
    // Permafrost (every Icicle slows 20% for 3 sec; a Frostbolt Icicle on a slowed enemy 40% more), Whiteout
    // (Blizzard's and Cone of Cold's 2 more within 6 yards for 40%; alone Frostbolt's 30% more), Cold Front (every
    // sixth Icicle strike: the next Frostbolt within 5 sec instant).
    constexpr int32 FROSTBITE_MS = 6000, TWIN_WOUND_MS = 4000, GLACIAL_WOUND_MS = 6000, PERMAFROST_MS = 3000;
    constexpr float TWIN_POWER = 0.25f, TWIN_FANGS_POWER = 0.35f, TWIN_WOUND_POWER = 0.2f, GLACIAL_WOUND_POWER = 0.55f;
    constexpr float FRONT_POWER = 0.15f, VOLLEY_POWER = 0.15f, BRITTLE_IMPACT = 1.3f, BRITTLE_BOLT = 1.25f;
    constexpr float PERMAFROST = 1.4f, HAILSTORM_POWER = 0.2f, HAILSTORM_CROWN_POWER = 0.15f, HAILSTORM_ALONE = 1.25f;
    constexpr float WHITEOUT_SHARE = 0.4f, WHITEOUT_ALONE = 1.3f, FROSTBITE_BONUS = 1.2f, DEEP_FREEZE_BOLT = 1.4f;
    constexpr float RIME_SHARE = 0.7f, FRACTURE_POWER = 0.6f, FROSTFIRE_RADIUS = 6.0f, SPLINTERING_SHARE = 0.5f;
    constexpr float SPLINTERING_ALONE = 1.3f, WHITEOUT_RADIUS = 6.0f, SPLINTERING_RADIUS = 8.0f;
    constexpr std::size_t SPLINTERING_TARGETS = 2, FROSTFIRE_TARGETS = 2, WHITEOUT_TARGETS = 2, CONE_ICICLES = 5;

    // Phoenix Wake's modifiers (its Extended Options): slot (0 Phoenix, 1 Flight, 2 Wake) x 5 + choice; each
    // slot's first three are the ones it had.
    enum PhoenixModifier : uint8
    {
        MOD_SUN_TALON, MOD_BROADWING, MOD_ASHEN_FLOCK, MOD_FLAMEKEEPER, MOD_LAVA_FLOCK,
        MOD_HOMEWARD_FLAME, MOD_DEATH_SPIRAL, MOD_WILD_FLIGHT, MOD_BLAZING_PATH, MOD_HOT_PURSUIT,
        MOD_SCORCHED_EARTH, MOD_CLINGING_EMBERS, MOD_REBIRTH, MOD_WILDFIRE_RETURN, MOD_PHOENIX_NEST,
    };

    // Phoenix Wake's tuning (its rework): the Ember holds its Pyroblast's damage (8 sec); the phoenix dives from 8
    // yards above the Hero onto the host at 20 yards a second, burning up to 4 enemies under its path (3 yards
    // wide) for 25%, strikes the host for 50% and its impact every other enemy within 8 yards of it (up to 4) for
    // 40%. "Alone": no other enemy within 8 yards of the host.
    constexpr int32 EMBER_MS = 8000, CLINGING_MS = 6000;
    constexpr uint32 PHOENIX_MAX_MS = 8000, SPIRAL_MS = 2000, REPATH_MS = 300, HOMEWARD_MS = 2000;
    constexpr uint32 SCORCH_MS = 4000, SCORCH_TICK_MS = 1000, FLOCK_BIRDS = 3, NEST_MS = 6000, NEST_TICK_MS = 1000;
    constexpr float PHOENIX_HOST = 0.5f, PHOENIX_CROSS = 0.25f, IMPACT_SHARE = 0.4f, IMPACT_RADIUS = 8.0f;
    constexpr float SUN_TALON = 1.35f, BROADWING_CROSS = 0.35f, BROADWING_IMPACT = 0.5f, FLOCK_SHARE = 0.4f;
    constexpr float SPIRAL_SHARE = 0.35f, CLINGING_SHARE = 0.4f, REBIRTH_SHARE = 0.3f, SCORCH_SHARE = 0.12f;
    constexpr float WILD_FLIGHT_SHARE = 0.4f, WILD_FLIGHT_ALONE = 1.3f, BLAZING_ALONE = 1.25f;
    constexpr float NEST_SHARE = 0.06f, NEST_RADIUS = 6.0f, PHOENIX_ALONE_RADIUS = 8.0f;
    constexpr float PHOENIX_HALF_WIDTH = 1.5f, BROADWING_HALF_WIDTH = 3.0f;
    constexpr float PHOENIX_SPEED = 20.0f, HOMEWARD_SPEED = 40.0f, PHOENIX_HEIGHT = 2.0f;
    constexpr float FLOCK_SPREAD = 2.0f, FLOCK_SCALE = 0.6f, SPIRAL_RADIUS = 3.0f;
    constexpr float WILD_FLIGHT_RANGE = 10.0f, VISIT_REACH = 2.0f, STRIKE_REACH = 3.0f, REBIRTH_RADIUS = 6.0f;
    constexpr float PHOENIX_DROP = 8.0f, PHOENIX_BEHIND = 2.0f;     // where it appears: above, behind the Hero
    constexpr float SCORCH_SPACING = 4.0f, SCORCH_HALF_WIDTH = 1.5f, SCORCH_REACH = 60.0f;
    constexpr std::size_t CROSS_TARGETS = 4, IMPACT_TARGETS = 4, WILD_FLIGHT_VISITS = 2, REBIRTH_TARGETS = 5;
    constexpr std::size_t SCORCH_TARGETS = 5, NEST_TARGETS = 5;
    // Its interactions: every enemy the strike or the impact hits burns for 30% of spell power over 6 sec (Phoenix
    // Burn, once a release); a direct Pyroblast on a Phoenix Burn target 15% more; crossing the Hero's Flame Shock
    // target erupts for 20% of spell power to up to 3 within 6 yards (once a phoenix). Its options: Sun Talon 35%
    // more, Broadwing (6 yards, 35%, the impact 50%), Ashen Flock (3 birds of 40%), Flamekeeper (on the Hero's
    // Flame Shock host 35% more), Lava Flock (Lava Burst on the host: a bird of 60%, one an Ember); Death Spiral
    // 35%, Wild Flight (2 visits of 40%; alone the strike 30% more), Blazing Path (each bird in the Hero's
    // Flamestrike once: 40% of spell power to up to 4 in it; alone the strike 25% more), Hot Pursuit (Scorch on the
    // host: the next phoenix's hits 30% more, 8 sec); Scorched Earth 12% a second, Clinging Embers 40% over 6 sec,
    // Rebirth 30%, Wildfire Return (Flame Shock spread to up to 4 within 8 yards of the host, the impact 30% more on
    // the Hero's Flame Shock; alone the strike 35% more there), Phoenix Nest (6 yards, 6 sec, 6% a second to 5).
    constexpr int32 PHOENIX_BURN_MS = 6000;
    constexpr float PHOENIX_BURN_POWER = 0.3f, BURNING_PYROBLAST = 1.15f, ERUPTION_POWER = 0.2f;
    constexpr float ERUPTION_RADIUS = 6.0f, FLAMEKEEPER = 1.35f, LAVA_FLOCK_SHARE = 0.6f, WILDFIRE_RADIUS = 8.0f;
    constexpr float BLAZING_PATH_POWER = 0.4f, HOT_PURSUIT = 1.3f, WILDFIRE_RETURN_ALONE = 1.35f;
    constexpr float WILDFIRE_IMPACT = 1.3f;
    constexpr std::size_t ERUPTION_TARGETS = 3, BLAZING_PATH_TARGETS = 4, WILDFIRE_TARGETS = 4;

    // Astral Horizon's modifiers (its Extended Options): slot (0 Orbit, 1 Discharge, 2 Ending) x 5 + choice; each
    // slot's first three are the ones it had.
    enum HorizonModifier : uint8
    {
        MOD_WANDERING_STAR, MOD_EVENT_HORIZON, MOD_SATELLITE, MOD_ORBITAL_LIGHTNING, MOD_STARWARD_SATELLITE,
        MOD_ASTRAL_FOCUS, MOD_CONSTELLATION, MOD_PRISMATIC_LANCE, MOD_ARCANE_RESONANCE, MOD_DISTANT_SPARK,
        MOD_SUPERNOVA, MOD_DYING_LIGHT, MOD_ASTRAL_REMNANT, MOD_UNSTABLE_ORB, MOD_BINARY_STAR,
    };

    // Astral Horizon's tuning (its rework): Arcane Barrage sets the Orb loose at most once every 12 sec, for 6 sec
    // (Satellite 8): it flies at 20 yards a second until it first reaches an enemy, then drifts at 1.5; a bolt a
    // second at its victim within 10 yards for 20% of the Barrage's damage, each bursting on every other enemy
    // within 6 yards of its target (up to 4) for 60% of it. Set loose, it strikes its victim for one bolt. Its
    // options: Wandering Star 2 bolts an enemy passed, Event Horizon 20% more, Satellite 40 yards and 8 sec, Orbital
    // Lightning (a Lightning Bolt on its victim: 3 bolts' worth as Nature, 4 sec apart), Starward Satellite (30%
    // more on the Hero's Moonfire target, its bursts spreading it); Astral Focus 20% more, Constellation 50% (alone
    // its target again for 35%), Prismatic Lance 80% (alone 15% more), Arcane Resonance (each Arcane Missile on its
    // victim a bolt, 5 a channel), Distant Spark (Fire Blast on its victim: 2 bolts' worth to every enemy within 8
    // yards of it, 8 sec apart); Supernova 4.5 bolts, Dying Light 3 of 1.3 bolts (bursting), Astral Remnant 80% of
    // a bolt a second, Unstable Orb (Arcane Blast on its victim, or Arcane Explosion near it 2 sec apart, a charge,
    // 5 at most: 1.5 bolts a charge as it ends), Binary Star (4 more bolts at 85%, a smaller Orb).
    constexpr uint32 ORB_COOLDOWN_MS = 12000, ORB_MS = 6000, SATELLITE_MS = 8000, ORB_BOLT_MS = 1000;
    constexpr uint32 ORB_LINGER_MS = 1000, BINARY_MS = 4000;
    constexpr uint32 REMNANT_MS = 6000, REMNANT_TICK_MS = 1000, DYING_BOLTS = 3, DYING_SPACING_MS = 250;
    constexpr float ORB_BOLT_SHARE = 0.2f, ORB_FAST = 20.0f, ORB_SLOW = 1.5f, ORB_RANGE = 10.0f, ORB_START = 1.5f;
    constexpr float ORB_HEIGHT = 0.5f;                  // over the ground (its look floats a yard higher still)
    constexpr float ORB_CONTACT = 3.0f;                 // an enemy this close: it has reached them, it slows
    constexpr float EVENT_HORIZON = 1.2f, EVENT_RADIUS = 5.0f, ASTRAL_FOCUS = 1.2f, WANDERING_SHARE = 2.0f;
    constexpr float SATELLITE_RANGE = 40.0f;            // from the Hero: a casting range
    constexpr float CONSTELLATION_SHARE = 0.5f, CONSTELLATION_ALONE = 0.35f, LANCE_SHARE = 0.8f, LANCE_ALONE = 1.15f;
    constexpr float LANCE_REACH = 10.0f, LANCE_HALF_WIDTH = 1.5f, HORIZON_ALONE_RADIUS = 8.0f;
    constexpr float WANDERING_HALF_WIDTH = 2.0f, SUPERNOVA_BOLTS = 4.5f, SUPERNOVA_RADIUS = 8.0f, DYING_SHARE = 1.3f;
    constexpr float REMNANT_RADIUS = 6.0f, REMNANT_SHARE = 0.8f, BINARY_SHARE = 0.85f, BINARY_SCALE = 0.6f;
    constexpr float BURST_SHARE = 0.6f, BURST_RADIUS = 6.0f, UNSTABLE_SHARE = 1.5f, UNSTABLE_RADIUS = 8.0f;
    constexpr std::size_t CONSTELLATION_TARGETS = 2, LANCE_TARGETS = 3, WANDERING_TARGETS = 5, BURST_TARGETS = 4;
    constexpr std::size_t SUPERNOVA_TARGETS = 5, REMNANT_TARGETS = 5, UNSTABLE_TARGETS = 5;
    // Its interactions: Arcane Blast on its victim, the next bolt 35% more; Arcane Explosion within 8 yards of it, a
    // bolt's worth to up to 5 within 8 yards of it (4 sec apart).
    constexpr uint32 ORB_PULSE_EVERY_MS = 4000, ORBITAL_LIGHTNING_EVERY_MS = 4000, SPARK_EVERY_MS = 8000;
    constexpr uint32 UNSTABLE_EVERY_MS = 2000;
    constexpr uint8 RESONANCE_MOST = 5, UNSTABLE_MOST = 5;
    constexpr float ORB_LAUNCH_SHARE = 1.0f, BLAST_EMPOWER = 1.35f, ORB_PULSE_RANGE = 8.0f, STARWARD = 1.3f;
    constexpr float ORBITAL_BOLTS = 3.0f, SPARK_BOLTS = 2.0f, SPARK_RADIUS = 8.0f;
    constexpr std::size_t ORB_PULSE_TARGETS = 5;

    // Guiding Light's modifiers (its Extended Options): slot (0 Radiance, 1 Guidance, 2 Farewell) x 5 + choice;
    // each slot's first three are the ones it had (the rework: Rising Star and Quickened Light took Gentle
    // Passage's and Guardian Star's places, now the core; Chain Guidance and Holy Passage are about the bearer).
    enum GuidingModifier : uint8
    {
        MOD_STEADY_LIGHT, MOD_SHARED_LIGHT, MOD_SHELTERING_LIGHT, MOD_EARTHEN_STAR, MOD_MOONLIT_STAR,
        MOD_RISING_STAR, MOD_QUICKENED_LIGHT, MOD_SEEKING_LIGHT, MOD_CHAIN_GUIDANCE, MOD_HOLY_PASSAGE,
        MOD_FINAL_BENEDICTION, MOD_AFTERGLOW, MOD_PARTING_GRACE, MOD_TIDAL_FAREWELL, MOD_RENEWED_FAREWELL,
    };

    // Guiding Light's tuning (the rework: a tank healer's). The star lasts 12 sec and heals its bearer every 2 sec
    // for 45% of a Prayer of Mending; each pulse on the same bearer heals 10% more than the last, up to 30% more,
    // and a new star placed on that ally keeps what it has grown. It arrives with two pulses. Only Greater Heal on
    // another party member moves it (at most once every 3 sec, 0.5 sec on the way), and moving it starts the growth
    // over. The shares are the tooltip's: rune power triples them.
    constexpr uint32 STAR_MS = 12000, STAR_PULSE_MS = 2000, STAR_MOVE_MS = 3000, STAR_TRAVEL_MS = 500;
    constexpr int32 AFTERGLOW_MS = 8000;
    constexpr float STAR_PULSE_SHARE = 0.45f, ARRIVAL_SHARE = 2.0f, GUARDIAN_STEP = 0.1f, RENEW_PULSE = 1.15f;
    constexpr float STAR_RANGE = 40.0f, SHARED_RANGE = 10.0f, SEEKING_STAR_RANGE = 15.0f;
    constexpr uint8 GUARDIAN_STEPS = 3, RISING_STEPS = 6;
    constexpr uint32 SEEKING_EVERY = 3;
    // Its options: Steady Light (the pulses 30% more), Shared Light (each pulse 50% of it to the most injured other
    // ally within 10 yards), Sheltering Light (grown in full: each pulse and arrival also shields the bearer for 50%
    // of its healing, 6 sec), Earthen Star (each pulse on the Earth Shield bearer, 25% of spell power to one injured
    // ally within 10 yards), Moonlit Star (pulses on the Rejuvenation bearer 35% more, and the Rejuvenation 1 sec
    // longer, 4 sec an application); Rising Star (growth up to 60%), Quickened Light (Flash Heal on the bearer: a
    // pulse at once, its timer kept, once every 4 sec), Seeking Light (every third pulse also a pulse to the most
    // injured within 15 yards; a fallen bearer's star moves on to them), Chain Guidance (Chain Heal on the bearer:
    // each ally it jumps to 75% of a pulse), Holy Passage (Holy Shock on the bearer: a pulse at once, 90%); the
    // farewells at its natural end, of the grown pulse: Final Benediction (2.5 pulses), Afterglow (3.25 over 8 sec),
    // Parting Grace (an absorb of 2.5, 6 sec; 30% speed 3 sec), Tidal Farewell (their Riptide on the bearer: 2.5),
    // Renewed Farewell (their Renew on the bearer 4 sec longer, 6 sec an application, and 2).
    constexpr float STEADY_LIGHT = 1.3f, SHARED_SHARE = 0.5f, SHELTER_SHARE = 0.5f, MOONLIT_PULSE = 1.35f;
    constexpr float CHAIN_GUIDANCE_SHARE = 0.75f, HOLY_PASSAGE_SHARE = 0.9f, BENEDICTION_SHARE = 2.5f;
    constexpr float AFTERGLOW_SHARE = 3.25f, GRACE_SHARE = 2.5f;
    constexpr uint32 QUICKENED_EVERY_MS = 4000;
    // Its interactions (a pulse is 40% of spell power): Greater Heal's move, an absorb of 30% on the new bearer (6
    // sec); arriving on their Earth Shield bearer, 30% to one injured ally within 10 yards.
    constexpr int32 MOONLIT_EXTEND_MS = 1000, MOONLIT_MOST_MS = 4000, RENEWED_EXTEND_MS = 4000;
    constexpr int32 RENEWED_MOST_MS = 6000;
    constexpr float GUIDING_WARD_SHARE = 0.75f, EARTH_ARRIVAL_SHARE = 0.75f;
    constexpr float EARTHEN_SHARE = 0.625f, TIDAL_FAREWELL_SHARE = 2.5f, RENEWED_FAREWELL_SHARE = 2.0f;
    constexpr float EARTH_RANGE = 10.0f;

    // Elune's Guardian's modifiers (its Extended Options): slot (0 Guardian, 1 Descent, 2 Blessing) x 5 + choice;
    // each slot's first three are the ones it had (Watchful Flight is Lunar Flock now; Moonlit Pursuit gave way to
    // Lunar Guidance, its picks reset; Twilight Hunt comes from the return strike; the rework's Elune's Chosen took
    // Winter's Blessing's place).
    enum OwlModifier : uint8
    {
        MOD_MOONPIERCER, MOD_SILVER_WINGS, MOD_LUNAR_FLOCK, MOD_SENTINEL, MOD_FROSTFEATHER,
        MOD_SWIFT_JUDGMENT, MOD_PATIENT_VIGIL, MOD_LUNAR_GUIDANCE, MOD_COMMAND_THE_HUNT, MOD_SUN_AND_MOON,
        MOD_LUNAR_WOUND, MOD_GUIDING_WINGS, MOD_TWILIGHT_HUNT, MOD_HUNTERS_PURSUIT, MOD_ELUNES_CHOSEN,
    };

    // Elune's Guardian's tuning: a direct Starfire hit calls a lunar owl (3 waiting at most) that dives 1 sec later
    // for 75% of that Starfire's damage (the rework's, twice the Extended Options' 37.5%), each strike also at up to
    // 2 others within 6 yards for 30% of it (the core's cleave; Silver Wings' 4 at 35% instead, the first strike).
    constexpr uint8 MAX_OWLS = 3, GUIDING_EVERY = 3, CHOSEN_EVERY = 2;
    constexpr uint32 OWL_DELAY_MS = 1000, SWIFT_DELAY_MS = 100, VIGIL_DELAY_MS = 3000, WATCHFUL_SPACING_MS = 1000;
    constexpr uint32 WATCHFUL_ATTACKS = 3, FEATHER_ECHO_MS = 1000, CHOSEN_DELAY_MS = 500;
    constexpr float OWL_SHARE = 0.75f, MOONPIERCER = 1.2f, SILVER_WINGS_SHARE = 0.35f, WATCHFUL_SHARE = 0.4f;
    constexpr float PATIENT_VIGIL = 1.2f, LUNAR_WOUND_SHARE = 0.6f, TWILIGHT_HUNT = 1.25f, TWILIGHT_OWL = 0.65f;
    constexpr float SILVER_WINGS_RADIUS = 6.0f, OWL_CLEAVE_SHARE = 0.3f, FEATHER_ECHO = 0.2f, EXPOSED_STARFIRE = 1.25f;
    constexpr int32 LUNAR_WOUND_MS = 6000, TWILIGHT_HUNT_MS = 5000;
    constexpr std::size_t SILVER_WINGS_TARGETS = 4, OWL_CLEAVE_TARGETS = 2;
    // Its interactions: the dive leaves Moonlit Prey (8 sec); a direct Wrath on it calls the owl back through it,
    // 30% of spell power as Nature (the return strike); a dive on the Hero's Moonfire target, the Moonfire 2 sec
    // longer (6 sec an application); on their Hunter's Mark target, 20% more, and the return strike also at one more
    // within 8 yards for half. New options: Sentinel of the Hunt (an owl on their Hunter's Mark target at once, at 3
    // and at 6 sec, 45% each; a Starfire while it hunts an owl as usual), Frostfeather (half the dive as Frost; a
    // Frostbolt on an owl's victim before it dives, a burst of 25% of spell power on it and 2 more within 6 yards),
    // Lunar Guidance (on their Moonfire target 15% more, 4 sec longer, 8 at most), Command the Hunt (Arcane Shot or
    // Aimed Shot on the marked target with an owl out: 25% of spell power, 6 sec apart), Sun and Moon (the return
    // strike also 15% to up to 4 within 6 yards), Hunter's Pursuit (an owl on the marked target lays Exposed Prey, 4
    // sec apart; their next Starfire there spends it for 25% more, or Arcane, Aimed or Steady Shot for 50% of spell
    // power), Elune's Chosen (every second owl dives twice, 0.5 sec apart). The rework's Frostfeather strikes again
    // 1 sec later for 20% as Frost; Twilight Hunt's Wrath on Moonlit Prey also calls an owl, 65% of the Wrath.
    constexpr int32 MOONLIT_PREY_MS = 8000, OWL_MOONFIRE_MS = 2000, OWL_MOONFIRE_MOST_MS = 6000, GUIDANCE_MS = 4000;
    constexpr int32 GUIDANCE_MOST_MS = 8000, EXPOSED_MS = 6000;
    constexpr uint32 SENTINEL_EVERY_MS = 3000, SENTINEL_ATTACKS = 3, COMMAND_EVERY_MS = 6000;
    constexpr uint32 EXPOSED_EVERY_MS = 4000;
    constexpr float RETURN_POWER = 0.3f, MARKED_OWL = 1.2f, RETURN_SPLIT = 0.5f, RETURN_RANGE = 8.0f;
    constexpr float SENTINEL_SHARE = 0.45f, FEATHER_POWER = 0.25f, FEATHER_RADIUS = 6.0f, GUIDANCE = 1.15f;
    constexpr float COMMAND_POWER = 0.25f, SUN_AND_MOON_POWER = 0.15f, SUN_AND_MOON_RADIUS = 6.0f;
    constexpr float EXPOSED_POWER = 0.5f, MARK_SEARCH = 60.0f;
    constexpr std::size_t FEATHER_TARGETS = 2, SUN_AND_MOON_TARGETS = 4;

    // Astral Convergence's modifiers (its Extended Options): slot (0 Collision, 1 Alignment, 2 Flare) x 5 + choice;
    // each slot's first three are the ones it had, so earlier picks keep their meaning (the rework's Lunar
    // Aftershock and Total Eclipse took Frozen Eclipse's and Astral Ward's places).
    enum ConvergenceModifier : uint8
    {
        MOD_PERFECT_ALIGNMENT, MOD_CONVERGING_SKIES, MOD_ASTRAL_RUPTURE, MOD_FLAME_ECLIPSE, MOD_LUNAR_AFTERSHOCK,
        MOD_LONG_TWILIGHT, MOD_CROSSED_HORIZONS, MOD_STEADY_ORBIT, MOD_TIDAL_FLARE, MOD_TWIN_MOONS,
        MOD_SOLAR_RETURN, MOD_LUNAR_DOMINANCE, MOD_EVENTIDE, MOD_INSECT_RENEWAL, MOD_TOTAL_ECLIPSE,
    };

    // Astral Convergence's tuning (its rework, the druid family's AoE rune): Wrath leaves Sunlight (18 sec);
    // Starfire on it collides for 100% of the Hero's Arcane spell power, and 90% of that on up to 4 others within 8
    // yards, and leaves Moonlight (18 sec); Wrath on Moonlight flares for 40% of their Nature spell power, and 75% of
    // that on up to 4 others within 8 yards, and leaves fresh Sunlight. 5 enemies marked at most. Its interactions:
    // a collision on the Hero's Moonfire target hits one more within 8 yards for 40% of it; a flare extends their
    // Insect Swarm 2 sec (6 sec at most an application); a Lightning Bolt spends Moonlight for a flare of 75%, no
    // Sunlight after (6 sec a target).
    constexpr int32 MARK_MS = 18000, LONG_TWILIGHT_MS = 22000, RUPTURE_MS = 6000, CROSSED_MOON_MS = 6000;
    constexpr int32 SWARM_EXTEND_MS = 2000, SWARM_EXTEND_MOST_MS = 6000;
    constexpr uint32 EVENTIDE_MS = 4000, EVENTIDE_TICK_MS = 1000, TWILIGHT_STEP_MS = 1000, BOLT_FLARE_EVERY_MS = 6000;
    constexpr uint32 LUNAR_SHOCK_MS = 2000, TOTAL_ECLIPSE_EVERY = 3;
    constexpr float COLLISION_POWER = 1.0f, FLARE_POWER = 0.4f, PERFECT_ALIGNMENT = 1.4f, SPLASH_SHARE = 0.9f;
    constexpr float FLARE_SPLASH = 0.75f, CONVERGING_SKIES = 1.3f, RUPTURE_SHARE = 1.5f, TWILIGHT_STEP = 0.05f;
    constexpr float TWILIGHT_MOST = 0.25f, CROSSED_HORIZONS = 1.8f, SOLAR_RETURN = 1.8f, EVENTIDE_POWER = 0.12f;
    constexpr float MOONFIRE_SHARE = 0.4f, BOLT_FLARE = 0.75f, TIDAL_FLARE = 1.0f, FLAME_ECLIPSE_POWER = 0.45f;
    constexpr float INSECT_RENEWAL = 1.4f, LUNAR_SHOCK_SHARE = 0.3f;
    constexpr float SPLASH_RADIUS = 8.0f, CONVERGING_RADIUS = 12.0f, EVENTIDE_RADIUS = 6.0f, ECHO_RANGE = 8.0f;
    constexpr float LUNAR_SHOCK_RADIUS = 8.0f;
    constexpr std::size_t MAX_MARKED = 5, SPLASH_TARGETS = 4, EVENTIDE_TARGETS = 5, LUNAR_SHOCK_TARGETS = 5;
    constexpr std::size_t RENEWAL_TARGETS = 4, MAX_EVENTIDES = 4;

    // Ursoc's Champion's modifiers (its Extended Options, a redesign): slot (0 Impact, 1 Guard, 2 Resolve) x 5 +
    // choice; its picks reset (titan_runes_zz_extended_reset3.sql). Rolling Guard took Long Guard's place.
    enum UrsocModifier : uint8
    {
        MOD_CRUSHING_CHAMPION, MOD_PACKBREAKER, MOD_UNBROKEN_CHAMPION, MOD_STONEGUARD, MOD_THUNDERBEAR,
        MOD_ROLLING_GUARD, MOD_EARTHEN_HIDE, MOD_URSOCS_CHALLENGE, MOD_RENDING_MAUL, MOD_EARTHSHOCK_ROAR,
        MOD_DEFIANT_ROAR, MOD_RESTORING_FORCE, MOD_BEARS_MOMENTUM, MOD_LIFEBLOOM_HIDE, MOD_SHIELDING_ROOTS,
    };

    // Ursoc's Champion's tuning (its rework, sized by maximum health): Barkskin in Bear Form adds Ursoc's Guard (16
    // sec, an absorb of 16% of maximum health) and comes back 30 sec sooner; each main-hand swing in Bear Form, Maul
    // or not, takes 3 sec more off it. Maul in the guard releases the impact, once a guard: 75% of attack power plus
    // all the guard absorbed (that part at most 40% of maximum health) in a 10-yard cone in front (up to 3); the guard
    // stays up after it. Its interactions: Mangle marks its target for 6 sec, in or out of the guard (it deals the
    // Hero 5% less; the impact there: 20% of attack power to up to 4 near it, and threat); Swipe in the guard adds 3%
    // of maximum health to it (once); Earth Shock, the next impact 15% more, half of it Nature.
    constexpr int32 GUARD_MS = 16000, URSOCS_MARK_MS = 6000;
    constexpr int32 RENDING_MS = 6000, GUARD_END_MS = 150;
    constexpr int32 BARKSKIN_SOONER_MS = 30000, SWING_SOONER_MS = 3000;
    constexpr float GUARD_PCT = 16.0f, EARTHEN_HIDE = 1.2f, ROOTS_PCT = 6.0f, RESTORING_CAP_PCT = 3.0f;
    constexpr float URSOC_AP = 0.75f, ABSORBED_SHARE = 1.0f, ABSORBED_MOST_PCT = 40.0f, CRUSHING_CHAMPION = 1.3f;
    constexpr float UNBROKEN_CHAMPION = 1.25f, STONEGUARD = 1.2f, EARTHEN_FURY = 1.15f, THUNDERBEAR_AP = 0.2f;
    constexpr float MARK_AP = 0.2f, MARK_RADIUS = 8.0f, DEFIANT_THREAT = 0.5f, RENDING_SHARE = 0.3f;
    constexpr float RESTORING_SHARE = 0.2f, LIFEBLOOM_POWER = 0.6f, LIFEBLOOM_CAP_PCT = 6.0f;
    // The guard's top-ups (Swipe's, 3 times with Rolling Guard; Earthshock Roar's 4%, once), shares of maximum
    // health before rune power; the mark's cut (Ursoc's Challenge: 11%).
    constexpr float SWIPE_ADD_PCT = 3.0f, ROAR_ADD_PCT = 4.0f, MARK_LESS_PCT = 5.0f, CHALLENGE_PCT = 11.0f;
    constexpr float GUARD_SHIELD_POWER = 3.0f;      // rune_power.cpp's RUNE_SHIELD_POWER (91341 is a rune shield)
    constexpr uint8 SWIPE_TIMES = 1, ROLLING_TIMES = 3;
    constexpr float URSOC_REACH = 10.0f, URSOC_ARC = float(M_PI) / 3.0f;
    constexpr std::size_t URSOC_TARGETS = 3, PACKBREAKER_TARGETS = 6, MARK_TARGETS = 4;

    // The Duelist's modifiers (its Extended Options, a redesign): slot (0 Pistol, 1 Powder, 2 Footwork) x 5 + choice;
    // its picks reset (titan_runes_zz_extended_reset2.sql).
    enum DuelistModifier : uint8
    {
        MOD_HEAVY_CALIBER, MOD_GUNSLINGER, MOD_SCATTERSHOT, MOD_FLAME_PISTOL, MOD_STORM_PISTOL,
        MOD_POWDER_AND_STEEL, MOD_BETWEEN_THE_EYES, MOD_LOADED_POWDER, MOD_MARKED_SHOT, MOD_FROZEN_POWDER,
        MOD_QUICK_DRAW, MOD_CUT_AND_RUN, MOD_EFFICIENT_DUELIST, MOD_HEALING_POWDER, MOD_ARCANE_POWDER,
    };

    // The Duelist's tuning: every third direct Sabre Slash hit readies Opening Shot (8 sec, one held; Quick Draw:
    // every second); Pistol Shot spends it (10 Energy, 6 sec cooldown, 20 yards): 110% of attack power and a combo
    // point (the Extended Options' cadence and cost; our 110% over its 45%). Its interactions: after a Pistol
    // Shot, the next Sabre Slash within 6 sec 15% more and one more enemy within 5 yards for 40% (Loaded Steel);
    // Eviscerate with Opening Shot ready, the next Pistol Shot 10% more a combo point (50% at most); a Fire Blast
    // hit, the next Pistol Shot within 8 sec explodes for 20% of attack power plus 20% of spell power as Fire on up
    // to 3 enemies within 8 yards.
    constexpr uint8 OPENING_EVERY = 3, QUICK_DRAW_EVERY = 2;
    constexpr int32 OPENING_MS = 8000, PISTOL_COST = 10;
    constexpr uint32 FROZEN_POWDER_EVERY_MS = 8000, EFFICIENT_EVERY_MS = 6000, HEALING_POWDER_EVERY_MS = 10000;
    constexpr float PISTOL_AP = 1.1f, HEAVY_CALIBER = 1.4f, GUNSLINGER_SHARE = 0.65f, SCATTER_SHARE = 0.5f;
    constexpr float LOADED_STEEL = 1.15f, POWDER_AND_STEEL = 1.3f, LOADED_STEEL_SPLASH = 0.4f, MARKED_SHOT = 1.25f;
    constexpr float EVISCERATE_STEP = 0.1f, EVISCERATE_MOST = 0.5f, EYES_STEP = 0.15f, EYES_MOST = 0.75f;
    constexpr float POWDER_AP = 0.2f, POWDER_SP = 0.2f, FLAME_PISTOL = 1.35f, LOADED_POWDER = 1.25f;
    constexpr float STORM_PISTOL_POWER = 0.25f, FROZEN_POWDER_AP = 0.2f, HEALING_POWDER_POWER = 0.3f;
    constexpr float ARCANE_POWDER = 1.25f;
    constexpr float SWEEPING_RADIUS = 5.0f, SCATTER_REACH = 10.0f, SCATTER_ARC = float(M_PI) / 4.0f;
    constexpr float POWDER_RADIUS = 8.0f, FROZEN_POWDER_RADIUS = 6.0f;
    constexpr std::size_t SCATTER_TARGETS = 3, POWDER_TARGETS = 3, LOADED_POWDER_TARGETS = 5;
    constexpr std::size_t FROZEN_POWDER_TARGETS = 3;
    // Broadside (35 Energy, 12 sec, a finishing move): 3 pistol blasts 0.25 sec apart, each 45% of attack power
    // plus 7% a combo point to its target and up to 7 more within 8 yards (its tooltip shows each point's).
    constexpr uint32 BROADSIDE_BLASTS = 3, BROADSIDE_SPACING_MS = 250;
    constexpr float BROADSIDE_AP = 0.45f, BROADSIDE_AP_PER_POINT = 0.07f, BROADSIDE_RADIUS = 8.0f;
    constexpr std::size_t BROADSIDE_TARGETS = 8;

    // The Stormreaver's modifiers (its redesign): slot (0 Stormstrike, 1 Lava Lash, 2 the Storm) x 5 + choice; its
    // picks reset (titan_runes_zz_extended_reset7.sql).
    enum StormreaverModifier : uint8
    {
        MOD_THUNDERBOMB, MOD_STATIC_STRIKES, MOD_EYE_OF_THE_TEMPEST, MOD_ECHOING_STRIKE, MOD_OVERCHARGE,
        MOD_MAGMA_BREAKER, MOD_MOLTEN_SPREAD, MOD_WHITE_HOT, MOD_HOT_HAND, MOD_CINDER_ECHO,
        MOD_STORMFRONT, MOD_TEMPO, MOD_RIDE_THE_LIGHTNING, MOD_MAELSTROM, MOD_VIOLENT_GROUNDING,
    };

    // The Stormreaver's tuning, its kit always turning over. Stormbringer: a melee swing (Windfury's too) has a 20%
    // chance to reset Stormstrike and make the next one free. Molten Charge: Stormstrike makes the next Lava Lash
    // within 8 sec deal 40% more; a Flame Shock tick has a 25% chance to reset Lava Lash. Eruption: Lava Lash on an
    // enemy Stormstruck in the last 8 sec deals 55% of attack power as Nature damage to every enemy within 8 yards
    // of it. Melee abilities discharge Lightning Shield at their target once a second (its rank's damage, a third of
    // spell power and 10% of attack power; the shield keeps its charges). A Lava Lash reset at most every 1.5 sec.
    constexpr float STORMBRINGER_CHANCE = 20.0f, MOLTEN_CHARGE = 1.4f, LAVA_RESET_CHANCE = 25.0f;
    constexpr float ERUPTION_AP = 0.55f, STORM_ERUPTION_RADIUS = 8.0f;
    constexpr float DISCHARGE_SP = 0.33f, DISCHARGE_AP = 0.1f;
    constexpr uint32 STORMSTRUCK_MS = 8000, DISCHARGE_EVERY_MS = 1000;
    // Its options. Stormstrike: Thunderbomb (Stormstrike's place: a bomb thrown up to 20 yards, bursting after 1 sec
    // for 65% of weapon damage as Nature to every enemy within 8 yards; Stormbringer resets it), Static Strikes
    // (Stormstrike spends up to 3 shield charges, never the last, each a discharge), Eye of the Tempest (100% more
    // with no other enemy within 8 yards), Echoing Strike (it strikes twice more over 2 sec, 40% each, as Nature),
    // Overcharge (Stormbringer's chance 45%). Lava Lash: Magma Breaker (Lava Lash's place: a 10 yard cone, 35% of
    // weapon damage as Fire to up to 8, spreading Flame Shock to all it hits), Molten Spread (Lava Lash spreads their
    // Flame Shock to up to 4 within 8 yards), White-Hot (a burn of 40% of attack power over 6 sec, a quarter of it on
    // each other enemy its Eruption hits), Hot Hand (the reset's chance 60%, a reset Lava Lash 60% more), Cinder Echo
    // (the last Stormstrike again as Fire, 40% of it on each other enemy its Eruption hits). The Storm: Stormfront
    // (Stormstrike and Lava Lash raise it for 16 sec: every 2 sec, 8% of attack power as Nature to up to 5 within 8
    // yards), Tempo (alternating the two: a stack, 4% more damage each, up to 5), Ride the Lightning (a reset: 40%
    // melee haste for 6 sec), Maelstrom (a reset: 3 Maelstrom Weapon stacks), Violent Grounding (a discharge hits 3
    // more within 8 yards for half).
    constexpr float THUNDERBOMB_WEAPON = 0.65f, THUNDERBOMB_RADIUS = 8.0f, EYE_OF_THE_TEMPEST = 2.0f;
    constexpr float EYE_RADIUS = 8.0f, ECHOING_SHARE = 0.4f, OVERCHARGE_CHANCE = 45.0f;
    constexpr float MAGMA_WEAPON = 0.35f, MAGMA_RANGE = 10.0f, MAGMA_HALF_ARC = float(M_PI) / 4.0f;
    constexpr float SPREAD_RANGE = 8.0f, WHITE_HOT_AP = 0.4f, HOT_HAND_CHANCE = 60.0f, HOT_HAND = 1.6f;
    constexpr float CINDER_SHARE = 1.0f, STORM_PULSE_AP = 0.08f, STORM_RADIUS = 8.0f, GROUNDING_SHARE = 0.5f;
    constexpr float GROUNDING_RADIUS = 8.0f, WHITE_HOT_SPLASH = 0.25f, CINDER_SPLASH = 0.4f;
    constexpr int32 STORMFRONT_MS = 16000, WHITE_HOT_MS = 6000, RIDE_MS = 6000, MOLTEN_CHARGE_MS = 8000;
    constexpr uint32 THUNDERBOMB_FUSE_MS = 1000, ECHOING_EVERY_MS = 1000, ECHOING_STRIKES = 2, STORM_PULSE_MS = 2000;
    constexpr uint32 LAVA_RESET_EVERY_MS = 1500;
    constexpr uint32 FLAMETONGUE_FAMILY_FLAG = 0x200000;       // SpellFamilyFlags0: Flametongue Weapon's aura
    constexpr uint8 STATIC_STRIKES = 3, TEMPO_MOST = 5, MAELSTROM_STACKS = 3;
    constexpr std::size_t THUNDERBOMB_TARGETS = 10, MAGMA_TARGETS = 8, SPREAD_TARGETS = 4, STORM_TARGETS = 5;
    constexpr std::size_t GROUNDING_TARGETS = 3, STORM_ERUPTION_TARGETS = 10;

    // Ember's Wrath's modifiers (its Extended Options, a redesign): slot (0 Ignition, 1 Claws, 2 Instinct) x 5 +
    // choice; its picks reset (titan_runes_zz_extended_reset2.sql). Burning Claws: the Kindled Claw, Blazing Strike.
    enum EmbersModifier : uint8
    {
        MOD_CINDERCLAW, MOD_WILDFIRE_CLAWS, MOD_LIVING_FLAME, MOD_FLAME_SHOCK_CLAWS, MOD_FROZEN_EMBERS,
        MOD_EMBER_RUSH, MOD_SMOLDERING_BITE, MOD_FIRESTORM_POUNCE, MOD_PHOENIX_CLAWS, MOD_WILDFIRE_SWIPE,
        MOD_ASHEN_RENEWAL, MOD_FLAME_TIPPED_CLAWS, MOD_PHOENIX_SCAR, MOD_HEALING_FLAME, MOD_BURNING_RAKE,
    };

    // Ember's Wrath's tuning: the Hero's own Fire Blast (its mana and cooldown), usable in Cat Form, ignites their
    // Rake or Rip victim: Cinder Wound, 70% of attack power plus 100% of spell power over 6 sec, a tick every 2 sec
    // (a new one keeps what is left of the last, up to twice a fresh one). The rework's trim: 150% of attack power
    // made it an AoE rune over its band on one target and in a pack alike (the spell power share stays).
    constexpr int32 CINDER_MS = 6000, EMBER_RUSH_MS = 4000, EMBER_RUSH_DISCOUNT_MS = 6000, BITE_EXTEND_MS = 1000;
    constexpr int32 BITE_EXTEND_MOST_MS = 5000, EMBER_REFUND = 10, ASHEN_ENERGY = 10, BURNING_RAKE_MS = 6000;
    constexpr uint32 SHRED_EMBER_EVERY_MS = 3000, FLAME_SPREAD_EVERY_MS = 8000, FROZEN_EMBERS_EVERY_MS = 6000;
    constexpr uint32 PHOENIX_CLAWS_EVERY_MS = 8000, WILDFIRE_SWIPE_EVERY_MS = 8000, ASHEN_EVERY_MS = 8000;
    constexpr uint32 HEALING_FLAME_EVERY_MS = 10000;
    constexpr float CINDER_AP = 0.7f, CINDER_SP = 1.0f, CINDERCLAW = 1.3f, LIVING_FLAME = 1.15f;
    // Its interactions: Shred on a Cinder Wound, 10% of attack power as Fire (3 sec a target); Ferocious Bite, the
    // wound 1 sec longer a combo point (5 sec an application); Fire Blast on the Hero's Flame Shock and Cinder Wound
    // target spreads the wound, what is left of it, to one more within 8 yards (8 sec apart). The options as the
    // dossier has them, the rework's trim on Cinderclaw (30%), Frozen Embers and Phoenix Scar (20%).
    constexpr float SHRED_EMBER_AP = 0.1f, WILDFIRE_CLAWS_SHARE = 0.5f, WILDFIRE_ALONE = 0.25f, FS_CLAWS = 0.25f;
    constexpr float FROZEN_EMBERS_AP = 0.2f, PHOENIX_CLAWS_POWER = 0.4f, WILDFIRE_SWIPE_SHARE = 0.5f;
    constexpr float FLAME_TIPPED = 0.4f, PHOENIX_SCAR_AP = 0.2f, HEALING_FLAME_PCT = 2.0f, BURNING_RAKE = 0.3f;
    constexpr float EMBER_SPREAD_RANGE = 8.0f;
    constexpr std::size_t WILDFIRE_CLAWS_TARGETS = 2, FIRESTORM_TARGETS = 3;

    // Whitefang's modifiers (its Extended Options, a redesign): slot (0 Shatter, 1 Hunt, 2 Instinct) x 5 + choice;
    // its picks reset (titan_runes_zz_extended_reset3.sql).
    enum WhitefangModifier : uint8
    {
        MOD_PREDATORS_FANG, MOD_KILLING_FROST, MOD_GLACIAL_CLAWS, MOD_STORMFANG, MOD_FLAMEFANG,
        MOD_FROZEN_WOUND, MOD_FANG_COLD_BLOOD, MOD_PREDATORS_CHILL, MOD_MARKED_PREY, MOD_MOONFROST_FANG,
        MOD_GLACIAL_BURST, MOD_WINTERS_RECOVERY, MOD_LINGERING_FROST, MOD_MENDING_FANG, MOD_CLAWING_COLD,
    };

    // Whitefang's tuning: the Hero's own Icy Touch (its Frost rune), in Cat Form or not, lays Frozen Prey for 16 sec;
    // the next Shred or Mangle on the victim shatters it for 200% of attack power as Frost damage (the rework's: a
    // single-target rune's one big hit). Its interactions: with the Hero's Rake on it, the shatter leaves Frozen Wound
    // (25% of attack power over 6 sec); Ferocious Bite on Frozen Wound deals its next tick at once; a Frostbolt on
    // Frozen Prey, the shatter 15% more and the mark 2 sec longer (once a mark). Options: Predator's Fang 15% more,
    // Killing Frost 45% more under 35% health, Glacial Claws 40% to up to 3 more, Marked Prey half to one more.
    constexpr int32 PREY_MS = 16000, WINTER_WOUND_MS = 6000, FROSTBOLT_PREY_MS = 2000;
    constexpr int32 LINGERING_MS = 3000, FANG_REFUND = 8, FANG_MOONFIRE_MS = 2000;
    constexpr int32 FANG_MOONFIRE_MOST_MS = 6000;
    constexpr uint32 RECOVERY_EVERY_MS = 9000, MENDING_EVERY_MS = 10000;
    constexpr float SHATTER_AP = 2.0f, WHITEFANG_BONUS = 1.15f, ICEFANG_SHARE = 0.4f, MARKED_PREY_SHARE = 0.5f;
    constexpr float KILLING_FROST = 1.45f, KILLING_FROST_BELOW_PCT = 35.0f;
    constexpr float FROSTBOLT_CHILL = 1.15f, PREDATORS_CHILL = 1.2f, FROZEN_WOUND_AP = 0.25f, FROZEN_WOUND_MORE = 2.0f;
    constexpr float FANG_COLD_BLOOD_AP = 0.2f, FANG_SPELL_POWER = 0.2f, MENDING_PCT = 2.0f, PACK_FROST_RADIUS = 8.0f;
    constexpr std::size_t GLACIAL_CLAWS_TARGETS = 3;

    // The shocks' empowered strikes (both runes): Flame Shock or Frost Shock (in Cat Form too) empowers the next Claw
    // or Swipe within 10 sec (Frost Shock's Swipe only with Glacial Burst). Claw: a second enemy within 5 yards takes
    // its hit again (Fire or Frost), and both bleed (60% of attack power over 6 sec: a bleed Fire Blast ignites) or
    // are frostbitten (100% over 6 sec, 30% slower). Swipe: Fiery Explosion, 55% of attack power to up to 8 enemies
    // within 8 yards, each left with a whole Cinder Wound; Glacial Burst, 100% of attack power, each slowed 50% for 4
    // sec (no shatter).
    constexpr int32 EMPOWER_MS = 10000, CLAW_DOT_MS = 6000, FROSTBITE_SLOW_MS = 6000, GLACIAL_SLOW_MS = 4000;
    constexpr float CLAW_SECOND_SHARE = 1.0f, BLAZING_BLEED_AP = 0.6f, FROSTBITE_AP = 1.0f;
    constexpr float FIERY_EXPLOSION_AP = 0.55f, GLACIAL_BURST_AP = 1.0f, FIERY_WOUND_SHARE = 1.0f;
    constexpr float CLAW_SECOND_RADIUS = 5.0f, NOVA_RADIUS = 8.0f;
    constexpr std::size_t NOVA_TARGETS = 8;

    // The Sanctified Paragon's tuning (the rework's: the damage pulse a whole Consecration tick, 5% more for each
    // other enemy in it, up to 4; the healing and protection Manifestations' pulse kept at 40% of a tick).
    constexpr float PARAGON_SHARE = 1.0f;                       // of a Consecration tick, a second (damage)
    constexpr float SUPPORT_SHARE = 0.4f;                       // of a Consecration tick, a second (heals, shields)
    constexpr float DENSITY = 0.05f, BOUNDLESS_DENSITY = 0.08f; // more for each other enemy in the aura
    constexpr std::size_t DENSITY_MOST = 4;
    constexpr float CRUSADER_TICK = 2.0f;                       // the tick after Crusader Strike on its enemy
    constexpr float PARAGON_POWER = 0.15f;                      // spell power in a tick: 6% of it a second
    constexpr float UPKEEP_PCT = 1.0f;                          // of base mana, a second
    constexpr float PARAGON_RADIUS = 8.0f, BOUNDLESS_RADIUS = 12.0f, BOUNDLESS_OUTPUT = 1.0f;
    constexpr float SUPPORT_COEFFICIENT = 0.08f;                // healing power, a heal's or shield's tick
    constexpr float FOOTSTEPS_RADIUS = 4.0f;                    // the aura's own with Hallowed Footsteps
    constexpr float TRAIL_RADIUS = 4.0f, TRAIL_SPACING = 3.0f;  // a footstep's patch; one at most every 3 yards
    constexpr uint32 TRAIL_MS = 2000;
    constexpr float MOVED = 0.3f;                               // yards between ticks that count as moving
    constexpr uint32 SEAT_MS = 3000;
    constexpr float SEAT_OUTPUT = 1.1f;
    constexpr uint32 CONDEMNATION_PCT = 3, CONDEMNATION_STACKS = 5;
    constexpr float MERCIFUL_SHARE = 1.0f;                      // of the aura's tick, healed (to tune)
    constexpr uint32 SHELTER_MS = 5000;
    constexpr float SHELTER_TICKS = 5.0f;                       // a shield of five ticks (to tune)
    constexpr float BASTION_THREAT = 0.5f;
    constexpr uint8 WEIGHT_TICKS = 3;
    constexpr float DEVOTION_UPKEEP = 0.75f, DEVOTION_OUTPUT = 1.0f;

    constexpr uint32 RUNE_WATCH_MS = 5000;

    constexpr uint32 NPC_RUNE_FELGUARD = 910120;
    constexpr uint32 NPC_RUNE_FEL_IMP = 910121;
    constexpr uint32 NPC_HOLLOW_ECHO = 910122;
    constexpr uint32 NPC_PHANTOM_ASSASSIN = 910124;
    constexpr uint32 PHANTOM_LINGER_MS = 900;                   // after its blow, then it vanishes
    constexpr float PHANTOM_BEHIND = 1.5f;                      // yards past the victim, away from the Hero
    constexpr uint32 NPC_SPECTRAL_BEAST = 910123;
    constexpr uint32 NPC_RUNE_PHOENIX = 910125;
    constexpr uint32 NPC_RUNE_ARCANE_ORB = 910126;
    // SummonProperties 61: category ally, type guardian. A pet-category row (67) would make a controllable guardian
    // that takes the pet slot from the Hero's own demon.
    constexpr uint32 SUMMON_PROPERTIES_GUARDIAN = 61;
    // The warlock's demons (creature entries of their summons), whose hits feed the rune.
    constexpr std::array<uint32, 5> DEMONS = { 416, 1860, 1863, 417, 17252 };

    // Tuning (the doc's table).
    constexpr uint8 MAX_STACKS = 5;
    constexpr uint32 DEMON_STACK_INTERVAL_MS = 4000;
    constexpr uint32 INFERNAL_PACT_INTERVAL_MS = 2000;
    constexpr uint32 BOLTS = 3, BARRAGE_BOLTS_MORE = 2, PACT_OF_RUIN_BOLTS = 2;
    constexpr Milliseconds BOLT_SPACING = 150ms;
    constexpr float BOLT_RANGE = 10.0f;             // the volley's other targets, around the glaive's
    constexpr float BOLT_SHARE = 0.6f;              // of a Chaos Bolt
    constexpr float CHAOS_BOLT_COEFFICIENT = 0.7143f;
    constexpr float CHAOS_BOLT_RANK1_AVERAGE = 949.0f;      // 50796: 837 to 1061, level 60
    constexpr uint8 CHAOS_BOLT_RANK1_LEVEL = 60;
    constexpr uint32 FELGUARD_DURATION_MS = 8000;
    constexpr uint32 FEL_IMP_DURATION_MS = 10000;
    // Imp Legion and Fel Host: every Throw Glaive spends the Fel Command, a demon (10 sec) for each stack, no limit
    // to how many are out; each bolt of a volley deals 10% more for every one of the Hero's demons out.
    constexpr uint32 LEGION_DURATION_MS = 10000;
    constexpr int32 SHATTER_CUT_MS = 3000, SHATTER_BUDGET_MS = 9000;
    constexpr uint32 PACT_OF_RUIN_PCT = 3;
    constexpr float BOND_CLEAVE_RANGE = 5.0f;
    constexpr uint32 BOND_CLEAVE_TARGETS = 2;
    constexpr uint32 BOND_CHECK_MS = 500;

    // A rune: what it needs to be offered (each group: one of its spells, by first rank) and the roles it is
    // suggested to.
    struct RuneDef
    {
        uint8 Id;
        uint8 Roles;
        std::vector<std::vector<uint32>> Requires;
        uint32 Aura;                // worn while it is the active spec's rune
        uint32 MarkerFirst;         // its modifiers' markers: + slot * Choices + choice
        uint8 Choices = CHOICES;    // a slot's choices: 3, or 5 once the rune has its Extended Options
    };

    std::vector<RuneDef> const& Catalog()
    {
        static std::vector<RuneDef> const runes = {
            { RUNE_FEL_COMMANDMENT,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE) | Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              // Throw Glaive (it spends the stacks) and any one generator.
              { { SPELL_THROW_GLAIVE },
                { SPELL_DEMONS_BITE, SPELL_CHAOS_STRIKE, SPELL_SHADOW_BOLT, SPELL_INCINERATE } },
              SPELL_RUNE_FEL_COMMANDMENT, SPELL_MODIFIER_FIRST },
            // Every role: a damage aura, a defensive zone or a source of healing, as its modifiers make it.
            { RUNE_SANCTIFIED_PARAGON,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE) | Wildcard::RoleMask(Wildcard::ROLE_RANGED)
                  | Wildcard::RoleMask(Wildcard::ROLE_HEALER) | Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_CONSECRATION } }, SPELL_RUNE_SANCTIFIED_PARAGON, SPELL_PARAGON_MODIFIER_FIRST, MAX_CHOICES },
            // DPS only: Lightning Bolt charges Lightning Shield, Earth Shock releases it.
            { RUNE_STORMBOUND_CONDUIT,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE) | Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_LIGHTNING_BOLT }, { SPELL_LIGHTNING_SHIELD }, { TankRunes::SPELL_EARTH_SHOCK } },
              SPELL_RUNE_STORMBOUND_CONDUIT,
              SPELL_STORM_MODIFIER_FIRST, MAX_CHOICES },
            // Tanks: avoidance charges Thunder, Revenge and Thunder Clap release it (Thunder Clap also lays the field
            // it holds more in).
            { RUNE_ECHOING_THUNDER, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_THUNDER_CLAP }, { SPELL_REVENGE } }, SPELL_RUNE_ECHOING_THUNDER,
              SPELL_THUNDER_MODIFIER_FIRST, MAX_CHOICES },
            // Healers: Chain Heal releases the Wellspring Riptide places; Soothing Mist's channel.
            { RUNE_WELLSPRING, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_CHAIN_HEAL }, { SPELL_RIPTIDE } }, SPELL_RUNE_WELLSPRING,
              SPELL_WELLSPRING_MODIFIER_FIRST, MAX_CHOICES },
            { RUNE_WANDERING_MIST, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_SOOTHING_MIST } }, SPELL_RUNE_WANDERING_MIST, SPELL_MIST_MODIFIER_FIRST,
              MAX_CHOICES },
            // DPS or Tank: Blood Strike's blood circle and one of the other two scars.
            { RUNE_THREEFOLD_GRAVE,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE) | Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_BLOOD_STRIKE, SPELL_ICY_TOUCH, SPELL_PLAGUE_STRIKE } }, SPELL_RUNE_THREEFOLD_GRAVE,
              SPELL_GRAVE_MODIFIER_FIRST },
            // Melee DPS: Mortal Strike or Bloodthirst cuts the wake.
            { RUNE_UNBROKEN_ONSLAUGHT, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_MORTAL_STRIKE, SPELL_BLOODTHIRST } }, SPELL_RUNE_UNBROKEN_ONSLAUGHT,
              SPELL_ONSLAUGHT_MODIFIER_FIRST },
            // Healer or melee DPS: Crusader Strike (on the Judgment target) or Holy Shock makes the echoes.
            { RUNE_DAWNBOUND_CRUSADER,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER) | Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_CRUSADER_STRIKE, SPELL_HOLY_SHOCK },
                { SPELL_JUDGEMENT_OF_LIGHT, SPELL_JUDGEMENT_OF_WISDOM, SPELL_JUDGEMENT_OF_JUSTICE } },
              SPELL_RUNE_DAWNBOUND_CRUSADER, SPELL_DAWN_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Mind Flay leaves the echoes, Mind Blast commands them.
            { RUNE_HOLLOW_CONGREGATION, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_MIND_FLAY }, { SPELL_MIND_BLAST } }, SPELL_RUNE_HOLLOW_CONGREGATION,
              SPELL_HOLLOW_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: a fire spell embeds and collapses, a frost spell fractures.
            { RUNE_SHATTERED_SUN, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_FIREBALL }, { SPELL_FROSTBOLT } }, SPELL_RUNE_SHATTERED_SUN,
              SPELL_SUN_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: Eviscerate's phantom.
            { RUNE_SPECTRAL_BLADE, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_EVISCERATE } }, SPELL_RUNE_SPECTRAL_BLADE, SPELL_BLADE_MODIFIER_FIRST, MAX_CHOICES },
            // DPS: Kill Command, Bestial Wrath or Multi-Shot (with a pet) unleashes the beasts.
            { RUNE_WILD_HUNT,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE) | Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_KILL_COMMAND, SPELL_BESTIAL_WRATH, SPELL_MULTI_SHOT } }, SPELL_RUNE_WILD_HUNT, SPELL_HUNT_MODIFIER_FIRST,
              MAX_CHOICES },
            // Ranged DPS: Arcane Blast builds the Insight, Arcane Missiles spends it.
            { RUNE_ARCANE_MIND, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_ARCANE_BLAST }, { SPELL_ARCANE_MISSILES } }, SPELL_RUNE_ARCANE_MIND,
              SPELL_MIND_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Frostbolt's Icicles.
            { RUNE_SPLINTERED_CROWN, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_FROSTBOLT } }, SPELL_RUNE_SPLINTERED_CROWN, SPELL_CROWN_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Pyroblast leaves the Ember, Fire Blast wakes the phoenix.
            { RUNE_PHOENIX_WAKE, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_PYROBLAST }, { SPELL_FIRE_BLAST } }, SPELL_RUNE_PHOENIX_WAKE,
              SPELL_PHOENIX_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Arcane Barrage sets the Orb loose.
            { RUNE_ASTRAL_HORIZON, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_ARCANE_BARRAGE } }, SPELL_RUNE_ASTRAL_HORIZON,
              SPELL_HORIZON_MODIFIER_FIRST, MAX_CHOICES },
            // Healers: Prayer of Mending places the star, Flash Heal or Greater Heal moves it.
            { RUNE_GUIDING_LIGHT, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_PRAYER_OF_MENDING }, { SPELL_FLASH_HEAL, SPELL_GREATER_HEAL } }, SPELL_RUNE_GUIDING_LIGHT,
              SPELL_GUIDING_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Starfire calls the owls.
            { RUNE_ELUNES_GUARDIAN, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_STARFIRE } }, SPELL_RUNE_ELUNES_GUARDIAN, SPELL_OWL_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Wrath and Starfire in turn.
            { RUNE_ASTRAL_CONVERGENCE, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_WRATH }, { SPELL_STARFIRE } }, SPELL_RUNE_ASTRAL_CONVERGENCE,
              SPELL_CONVERGENCE_MODIFIER_FIRST, MAX_CHOICES },
            // Tanks: Barkskin in Bear Form raises the guard, Maul releases it.
            { RUNE_URSOCS_CHAMPION, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_BEAR_FORM, SPELL_DIRE_BEAR_FORM }, { SPELL_BARKSKIN }, { SPELL_MAUL } },
              SPELL_RUNE_URSOCS_CHAMPION, SPELL_URSOC_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: Sinister Strike readies the pistol (the rune teaches Pistol Shot).
            { RUNE_DUELIST, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_SINISTER_STRIKE } }, SPELL_RUNE_DUELIST, SPELL_DUELIST_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: Stormstrike raises the storm, Lava Lash and Lightning Shield strike through it.
            { RUNE_STORMREAVER, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_STORMSTRIKE }, { SPELL_LAVA_LASH }, { SPELL_LIGHTNING_SHIELD } }, SPELL_RUNE_STORMREAVER,
              SPELL_STORMREAVER_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: Fire Blast in Cat Form ignites the Hero's Rake or Rip (the rune teaches it).
            { RUNE_EMBERS_WRATH, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_CAT_FORM }, { SPELL_FIRE_BLAST }, { SPELL_RAKE, SPELL_RIP } }, SPELL_RUNE_EMBERS_WRATH,
              SPELL_EMBERS_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: Icy Touch in Cat Form marks the prey, Shred or Mangle shatters it (the rune teaches it).
            { RUNE_WHITEFANG, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_CAT_FORM }, { SPELL_ICY_TOUCH }, { SPELL_SHRED, SPELL_MANGLE_CAT } }, SPELL_RUNE_WHITEFANG,
              SPELL_WHITEFANG_MODIFIER_FIRST, MAX_CHOICES },
            // The Tank Collection (src/tank_runes.cpp): Blood Boil links the pack; a Shock commands the totem; the
            // Voidwalker and Searing Pain make the covenant.
            { RUNE_RED_COMMUNION, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { TankRunes::SPELL_BLOOD_BOIL } }, TankRunes::SPELL_RUNE_RED_COMMUNION,
              TankRunes::SPELL_COMMUNION_MODIFIER_FIRST, MAX_CHOICES },
            { RUNE_PRIMAL_WORLDWARDEN, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { TankRunes::SPELL_EARTH_SHOCK, SPELL_FLAME_SHOCK, SPELL_FROST_SHOCK },
                { TankRunes::SPELL_STONESKIN_TOTEM } },
              TankRunes::SPELL_RUNE_PRIMAL_WORLDWARDEN, TankRunes::SPELL_WORLDWARDEN_MODIFIER_FIRST, MAX_CHOICES },
            { RUNE_BLACK_COVENANT, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_SUMMON_VOIDWALKER }, { TankRunes::SPELL_SEARING_PAIN } },
              TankRunes::SPELL_RUNE_BLACK_COVENANT, TankRunes::SPELL_COVENANT_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Shadow Bolt on the Hero's Corruption opens the Rift.
            { RUNE_HUNGERING_RIFT, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_SHADOW_BOLT }, { SPELL_CORRUPTION } }, SPELL_RUNE_HUNGERING_RIFT, SPELL_RIFT_MODIFIER_FIRST,
              MAX_CHOICES },
            // Melee DPS: Howling Blast marks, Obliterate unleashes the storm.
            { RUNE_HOWLING_NORTH, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_HOWLING_BLAST }, { SPELL_OBLITERATE } }, SPELL_RUNE_HOWLING_NORTH, SPELL_NORTH_MODIFIER_FIRST,
              MAX_CHOICES },
            // Ranged DPS: Aimed Shot becomes Trueshot.
            { RUNE_TRUESHOT, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_AIMED_SHOT } }, SPELL_RUNE_TRUESHOT, SPELL_TRUESHOT_MODIFIER_FIRST, MAX_CHOICES },
            // Healer: Holy Shock, Power Word: Shield or Renew Echoes; a direct heal there heals again.
            { RUNE_SCARLET_BENEDICTION, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_HOLY_SHOCK, SPELL_POWER_WORD_SHIELD, SPELL_RENEW },
                { SPELL_HOLY_LIGHT, SPELL_FLASH_OF_LIGHT, SPELL_FLASH_HEAL, SPELL_GREATER_HEAL } },
              SPELL_RUNE_SCARLET_BENEDICTION, SPELL_SCARLET_MODIFIER_FIRST, MAX_CHOICES },
            // Healer: Rejuvenation stacks, and seeks the injured.
            { RUNE_EVERGROVE, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_REJUVENATION } }, SPELL_RUNE_EVERGROVE, SPELL_GROVE_MODIFIER_FIRST, MAX_CHOICES },
            // Tank: Shield Block raises the bulwark, Shield Slam releases it.
            { RUNE_IRON_RECKONING, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_SHIELD_BLOCK }, { SPELL_SHIELD_SLAM } }, SPELL_RUNE_IRON_RECKONING, SPELL_IRON_MODIFIER_FIRST,
              MAX_CHOICES },
            // Melee DPS: Mortal Strike or Bloodthirst opens the Tempo, and is its Crescendo.
            { RUNE_CRIMSON_TEMPO, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_MORTAL_STRIKE, SPELL_BLOODTHIRST } }, SPELL_RUNE_CRIMSON_TEMPO, SPELL_TEMPO_MODIFIER_FIRST,
              MAX_CHOICES },
            // Melee DPS: Scourge Strike raises the Husks, Death Coil bursts them.
            { RUNE_FESTERING_HOST, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_SCOURGE_STRIKE }, { SPELL_DEATH_COIL_DK } }, SPELL_RUNE_FESTERING_HOST,
              SPELL_HOST_MODIFIER_FIRST, MAX_CHOICES },
            // DPS: Throw Glaive buries the glaive, Chaos Strike charges it (the recall needs no melee).
            { RUNE_RETURNING_GLAIVE,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE) | Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_THROW_GLAIVE }, { SPELL_CHAOS_STRIKE } }, SPELL_RUNE_RETURNING_GLAIVE,
              SPELL_GLAIVE_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: Rend condemns, Mortal Strike or Slam carves, Execute passes the Sentence.
            { RUNE_CONDEMNED, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_REND }, { SPELL_EXECUTE }, { SPELL_MORTAL_STRIKE, SPELL_SLAM } }, SPELL_RUNE_CONDEMNED,
              SPELL_CONDEMNED_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: the Paladin's strikes build Zeal, Judgement calls the Verdict.
            { RUNE_FINAL_VERDICT, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_JUDGEMENT_OF_LIGHT, SPELL_JUDGEMENT_OF_WISDOM, SPELL_JUDGEMENT_OF_JUSTICE },
                { SPELL_CRUSADER_STRIKE, SPELL_DIVINE_STORM, SPELL_EXORCISM, SPELL_HAMMER_OF_WRATH } },
              SPELL_RUNE_FINAL_VERDICT, SPELL_VERDICT_MODIFIER_FIRST, MAX_CHOICES },
            // Melee DPS: every new Windwalker strike coils the dragon, Rising Sun Kick sets it loose.
            { RUNE_RISING_DRAGON, uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE)),
              { { SPELL_RISING_SUN_KICK }, { SPELL_TIGER_PALM, SPELL_BLACKOUT_KICK } }, SPELL_RUNE_RISING_DRAGON,
              SPELL_DRAGON_MODIFIER_FIRST, MAX_CHOICES },
        };
        return runes;
    }

    // Runes taken out while their design is looked at again (too strong once online): never offered nor bound, and a
    // Hero who had one bound has it released at login, free to choose another. Their auras stay in the catalog, so
    // Apply still takes them off.
    constexpr uint8 RETIRED_RUNES[] = { RUNE_FEL_COMMANDMENT, RUNE_THREEFOLD_GRAVE, RUNE_UNBROKEN_ONSLAUGHT };

    bool IsRetired(uint8 id)
    {
        return std::find(std::begin(RETIRED_RUNES), std::end(RETIRED_RUNES), id) != std::end(RETIRED_RUNES);
    }

    RuneDef const* FindRune(uint8 id)
    {
        for (RuneDef const& rune : Catalog())
            if (rune.Id == id)
                return &rune;
        return nullptr;
    }

    // A modifier's own needs (Dreadfire Discipline: Shadow Bolt or Incinerate; Infernal Pact and Metamorphic Bond:
    // a demon to summon; Closed Circuit: Chain Lightning).
    std::vector<std::vector<uint32>> ModifierNeeds(uint8 rune, uint8 slot, uint8 choice)
    {
        RuneDef const* def = FindRune(rune);
        uint8 modifier = slot * (def ? def->Choices : CHOICES) + choice;
        if (rune == RUNE_HUNGERING_RIFT)
            switch (modifier)
            {
                case MOD_HELLMAW: return { { SPELL_IMMOLATE } };
                case MOD_HAUNTED_MAW: return { { SPELL_HAUNT } };
                case MOD_PAINFUL_ANCHORING: return { { SPELL_SHADOW_WORD_PAIN } };
                case MOD_BROOD_MAW: case MOD_SEEDED_GROUND: return { { SPELL_SEED_OF_CORRUPTION } };
                case MOD_DOOM_ECHO: return { { SPELL_CURSE_OF_AGONY } };
                default: break;
            }
        if (rune == RUNE_HOWLING_NORTH)
            switch (modifier)
            {
                case MOD_WINTERS_RETURN: case MOD_NORTHERN_ENDURANCE: return { { SPELL_FROST_STRIKE } };
                case MOD_SHARPENED_WIND: case MOD_GLACIAL_FLOW: return { { SPELL_ICY_TOUCH } };
                case MOD_FROZEN_GROUND: return { { SPELL_CHAINS_OF_ICE } };
                case MOD_HORN_OF_THE_NORTH: return { { SPELL_HORN_OF_WINTER } };
                case MOD_DECAYING_ICE: return { { SPELL_DEATH_AND_DECAY } };
                case MOD_WINTERS_MENDING: return { { SPELL_DEATH_STRIKE } };
                default: break;
            }
        if (rune == RUNE_SCARLET_BENEDICTION)
            switch (modifier)
            {
                case MOD_VERDANT_EMBRACE: return { { SPELL_BINDING_HEAL, SPELL_DIVINE_FAVOR } };
                case MOD_HOLY_RESONANCE: return { { SPELL_HOLY_SHOCK }, { SPELL_BEACON_OF_LIGHT } };
                case MOD_PRAYERFUL_ECHO: return { { SPELL_PRAYER_OF_MENDING } };
                case MOD_REVERSION: return { { SPELL_RENEW } };
                case MOD_SCARLET_BLOOM: return { { SPELL_RENEW } };
                case MOD_LIFEBINDERS_VOW: return { { SPELL_BEACON_OF_LIGHT } };
                case MOD_CIRCLE_OF_PETALS: return { { SPELL_CIRCLE_OF_HEALING } };
                case MOD_DREAM_BREATH: return { { SPELL_PRAYER_OF_HEALING } };
                case MOD_SPIRITBLOOM: return { { SPELL_GREATER_HEAL, SPELL_HOLY_LIGHT } };
                default: break;
            }
        if (rune == RUNE_EVERGROVE)
            switch (modifier)
            {
                case MOD_GROVE_NOURISHING: return { { SPELL_NOURISH } };
                case MOD_GROVE_THORNED: return { { SPELL_THORNS } };
                case MOD_GROVE_WILD_SEEDING: case MOD_GROVE_WILD_BLOOM: return { { SPELL_WILD_GROWTH } };
                case MOD_GROVE_LIFEBOUND: return { { SPELL_LIFEBLOOM } };
                case MOD_GROVE_TRANQUIL: return { { SPELL_TRANQUILITY } };
                case MOD_GROVE_QUICKENING: case MOD_GROVE_VERDANT_SWIFTMEND: case MOD_GROVE_OVERGROWTH:
                    return { { SPELL_SWIFTMEND } };
                case MOD_GROVE_INNERVATING: return { { SPELL_INNERVATE } };
                default: break;
            }
        if (rune == RUNE_IRON_RECKONING)
            switch (modifier)
            {
                case MOD_IRON_SHOCKWAVE: return { { SPELL_SHOCKWAVE } };
                case MOD_IRON_CONCUSSIVE: return { { SPELL_CONCUSSION_BLOW } };
                case MOD_IRON_RETALIATION: return { { SPELL_REVENGE } };
                case MOD_IRON_SHAKING_GROUND: return { { SPELL_THUNDER_CLAP } };
                case MOD_IRON_SUNDERING_FORCE: return { { SPELL_DEVASTATE } };
                case MOD_IRON_VENGEFUL_DEVASTATION: return { { SPELL_DEVASTATE }, { SPELL_REVENGE } };
                case MOD_IRON_RENDING_IMPACT: return { { SPELL_REND } };
                case MOD_IRON_LAST_BASTION: return { { SPELL_REVENGE } };
                case MOD_IRON_WALL_OF_IRON: return { { SPELL_SHIELD_WALL } };
                default: break;
            }
        if (rune == RUNE_CRIMSON_TEMPO)
            switch (modifier)
            {
                case MOD_TEMPO_RENDING: return { { SPELL_REND } };
                case MOD_TEMPO_SWEEPING: return { { SPELL_SWEEPING_STRIKES } };
                case MOD_TEMPO_EXECUTIONERS: return { { SPELL_EXECUTE } };
                case MOD_TEMPO_BLADESTORM: return { { SPELL_BLADESTORM } };
                case MOD_TEMPO_OVERPOWERING: return { { SPELL_OVERPOWER } };
                case MOD_TEMPO_ENRAGED: return { { SPELL_DEATH_WISH } };
                case MOD_TEMPO_VICTORIOUS: return { { SPELL_VICTORY_RUSH } };
                default: return {};
            }
        if (rune == RUNE_FESTERING_HOST)
            switch (modifier)
            {
                case MOD_HOST_GNAWING: return { { SPELL_RAISE_DEAD } };
                case MOD_HOST_BONE: return { { SPELL_BONE_SHIELD } };
                case MOD_HOST_DEFILING: return { { SPELL_DEATH_AND_DECAY } };
                case MOD_HOST_PLAGUE_BURST: return { { SPELL_PESTILENCE } };
                case MOD_HOST_CORPSE_EXPLOSION: return { { SPELL_CORPSE_EXPLOSION } };
                case MOD_HOST_BLIGHTED: return { { SPELL_UNHOLY_BLIGHT } };
                case MOD_HOST_DEATH_PACT: return { { SPELL_DEATH_PACT } };
                case MOD_HOST_GARGOYLE: return { { SPELL_SUMMON_GARGOYLE } };
                case MOD_HOST_FEAST: return { { SPELL_ANTI_MAGIC_SHELL } };
                default: return {};
            }
        if (rune == RUNE_RETURNING_GLAIVE)
            switch (modifier)
            {
                case MOD_GLAIVE_DEMONIC: return { { SPELL_METAMORPHOSIS_DH } };
                case MOD_GLAIVE_FELBLADE: return { { SPELL_FELBLADE } };
                case MOD_GLAIVE_FEL_RUSH: return { { SPELL_FEL_RUSH } };
                case MOD_GLAIVE_NOVA: return { { SPELL_CHAOS_NOVA } };
                case MOD_GLAIVE_EYE: return { { SPELL_EYE_BEAM } };
                case MOD_GLAIVE_BLURRED: return { { SPELL_BLUR } };
                case MOD_GLAIVE_VENGEFUL: return { { SPELL_VENGEFUL_RETREAT } };
                case MOD_GLAIVE_BARRAGE: return { { SPELL_FEL_BARRAGE } };
                default: return {};
            }
        if (rune == RUNE_CONDEMNED)
            switch (modifier)
            {
                case MOD_CONDEMNED_MEASURED: return { { SPELL_SLAM } };
                case MOD_CONDEMNED_CRUEL: return { { SPELL_HEROIC_STRIKE, SPELL_CLEAVE } };
                case MOD_CONDEMNED_STEEL: return { { SPELL_BLADESTORM } };
                case MOD_CONDEMNED_BERSERKER: return { { SPELL_BERSERKER_RAGE } };
                case MOD_CONDEMNED_WRATHFUL: return { { SPELL_DEATH_WISH } };
                default: return {};
            }
        if (rune == RUNE_FINAL_VERDICT)
            switch (modifier)
            {
                case MOD_VERDICT_FERVENT: case MOD_VERDICT_CRUSADER: return { { SPELL_CRUSADER_STRIKE } };
                case MOD_VERDICT_EXORCIST_ZEAL: case MOD_VERDICT_EXORCIST: return { { SPELL_EXORCISM } };
                case MOD_VERDICT_CADENCE: return { { SPELL_SEAL_OF_RIGHTEOUSNESS } };
                case MOD_VERDICT_STORM: return { { SPELL_DIVINE_STORM } };
                case MOD_VERDICT_CONSECRATED: return { { SPELL_CONSECRATION } };
                case MOD_VERDICT_WRATHFUL: return { { SPELL_AVENGING_WRATH } };
                default: return {};
            }
        if (rune == RUNE_RISING_DRAGON)
            switch (modifier)
            {
                case MOD_DRAGON_TIGER_FLOW: case MOD_DRAGON_INNER_PEACE: return { { SPELL_TIGER_PALM } };
                case MOD_DRAGON_BLACKOUT_COMBO: case MOD_DRAGON_BLACKOUT_STRIKE: return { { SPELL_BLACKOUT_KICK } };
                case MOD_DRAGON_FISTS: return { { SPELL_FISTS_OF_FURY } };
                case MOD_DRAGON_CRANE_FLOW: case MOD_DRAGON_COMBO: return { { SPELL_SPINNING_CRANE_KICK } };
                case MOD_DRAGON_SERPENTS_WAKE: return { { SPELL_WHIRLING_DRAGON_PUNCH } };
                case MOD_DRAGON_STORM: return { { SPELL_STORM_EARTH_AND_FIRE } };
                default: return {};
            }
        if (rune == RUNE_TRUESHOT)
            switch (modifier)
            {
                case MOD_SCATTERED_AIM: return { { SPELL_MULTI_SHOT } };
                case MOD_ARCANE_ARROW: case MOD_ARCANE_CALIBRATION: return { { SPELL_SILENCING_SHOT } };
                case MOD_MARKED_WEAKNESS: return { { SPELL_HUNTERS_MARK } };
                case MOD_VENOM_ARROW: return { { SPELL_SERPENT_STING } };
                case MOD_QUICK_RECOVERY: case MOD_FOLLOW_UP_SHOT: return { { SPELL_ARCANE_SHOT } };
                case MOD_STEADY_RECOVERY: return { { SPELL_STEADY_SHOT } };
                default: break;
            }
        if (rune == RUNE_SHATTERED_SUN)
            switch (modifier)
            {
                case MOD_LUNAR_SHARD: return { { SPELL_MOONFIRE } };
                case MOD_STORM_SHARD: return { { SPELL_CHAIN_LIGHTNING } };
                case MOD_FROZEN_FLASH: case MOD_SHATTERING_LANCE: return { { SPELL_ICE_LANCE } };
                case MOD_FLAME_BURST: return { { SPELL_FLAME_SHOCK } };
                case MOD_FROSTFIRE_COLLAPSE: return { { SPELL_FROSTFIRE_BOLT } };
                default: break;
            }
        if (rune == RUNE_STORMBOUND_CONDUIT)
            switch (modifier)
            {
                case MOD_SUPERCHARGE: return { { SPELL_CHAIN_LIGHTNING } };
                default: break;
            }
        if (rune == RUNE_ECHOING_THUNDER)
            switch (modifier)
            {
                case MOD_STORMHEART: return { { SPELL_LIGHTNING_SHIELD } };
                case MOD_CONSECRATED_STORM: return { { SPELL_CONSECRATION } };
                case MOD_FLAME_ECHO: return { { SPELL_FLAME_SHOCK } };
                case MOD_FROST_ECHO: return { { SPELL_ICY_TOUCH } };
                case MOD_TIDAL_SHIELD: return { { SPELL_EARTH_SHIELD } };
                default: break;
            }
        if (rune == RUNE_WELLSPRING)
            switch (modifier)
            {
                case MOD_RENEWING_SPRING: return { { SPELL_RENEW } };
                case MOD_GUIDED_CURRENT: return { { SPELL_HOLY_SHOCK } };
                case MOD_JADE_CURRENT: return { { SPELL_SOOTHING_MIST } };
                case MOD_SHIELDED_SPRING: return { { SPELL_POWER_WORD_SHIELD } };
                default: break;
            }
        if (rune == RUNE_WANDERING_MIST)
            switch (modifier)
            {
                case MOD_COMFORTING_VEIL: case MOD_PEACEFUL_FOCUS: return { { SPELL_ENVELOPING_MIST } };
                case MOD_VIVACIOUS_FLOW: return { { SPELL_VIVIFY } };
                case MOD_RENEWING_MIST: case MOD_RENEWING_BREATH: return { { SPELL_RENEW } };
                case MOD_TIDAL_MIST: return { { SPELL_RIPTIDE } };
                case MOD_HOLY_THREAD: return { { SPELL_HOLY_SHOCK } };
                case MOD_CHAIN_OF_JADE: return { { SPELL_CHAIN_HEAL } };
                default: break;
            }
        if (rune == RUNE_DAWNBOUND_CRUSADER)
            switch (modifier)
            {
                case MOD_EARTHEN_OATH: return { { SPELL_EARTH_SHIELD } };
                case MOD_CRUSADERS_FLAME: return { { SPELL_FLAME_SHOCK } };
                case MOD_CHAIN_OF_GRACE: return { { SPELL_CHAIN_HEAL } };
                case MOD_STEADFAST: return { { SPELL_HOLY_SHOCK } };
                case MOD_RENEWED_OATH: return { { SPELL_RENEW } };
                case MOD_SEARING_VOW: return { { SPELL_LAVA_LASH } };
                default: break;
            }
        if (rune == RUNE_HOLLOW_CONGREGATION && modifier == MOD_DISSONANCE)
            return { { SPELL_SHADOW_WORD_PAIN } };
        if (rune == RUNE_WILD_HUNT)
            switch (modifier)
            {
                case MOD_MARKED_ALPHA: case MOD_MARKED_FINALE: return { { SPELL_HUNTERS_MARK } };
                case MOD_FROSTFANG: return { { SPELL_ICY_TOUCH } };
                case MOD_SCATTERING_VOLLEY: return { { SPELL_MULTI_SHOT } };
                case MOD_ARCANE_HUNT: return { { SPELL_ARCANE_SHOT } };
                case MOD_STORM_HUNT: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_HEALING_COMPANION: return { { SPELL_MEND_PET } };
                default: break;
            }
        if (rune == RUNE_GUIDING_LIGHT && modifier == MOD_QUICKENED_LIGHT)
            return { { SPELL_FLASH_HEAL } };
        if (rune == RUNE_ELUNES_GUARDIAN && modifier == MOD_TWILIGHT_HUNT)
            return { { SPELL_WRATH } };
        if (rune == RUNE_ARCANE_MIND)
            switch (modifier)
            {
                case MOD_STORM_CONDUIT: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_STARFALL_EQUATION: return { { SPELL_STARFIRE } };
                case MOD_MISSILE_SHARDS: return { { SPELL_FROSTBOLT } };
                case MOD_KINDLED_THOUGHT: return { { SPELL_FIRE_BLAST } };
                case MOD_SHOCKING_CLARITY: return { { SPELL_LIGHTNING_SHIELD } };
                default: break;
            }
        if (rune == RUNE_PHOENIX_WAKE)
            switch (modifier)
            {
                case MOD_FLAMEKEEPER: case MOD_WILDFIRE_RETURN: return { { SPELL_FLAME_SHOCK } };
                case MOD_LAVA_FLOCK: return { { SPELL_LAVA_BURST } };
                case MOD_BLAZING_PATH: return { { SPELL_FLAMESTRIKE } };
                case MOD_HOT_PURSUIT: return { { SPELL_SCORCH } };
                default: return {};
            }
        if (rune == RUNE_ASTRAL_HORIZON)
            switch (modifier)
            {
                case MOD_ORBITAL_LIGHTNING: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_STARWARD_SATELLITE: return { { SPELL_MOONFIRE } };
                case MOD_ARCANE_RESONANCE: return { { SPELL_ARCANE_MISSILES } };
                case MOD_DISTANT_SPARK: return { { SPELL_FIRE_BLAST } };
                default: return {};
            }
        // The Tank Collection's (tank_runes.cpp's enums, by number: slot x 5 + choice).
        if (rune == RUNE_RED_COMMUNION)
            switch (modifier)
            {
                case 3: return { { SPELL_CORRUPTION } };                   // Corrupt Communion
                case 4: return { { SPELL_MANGLE_BEAR } };                  // Thorned Communion
                case 8: return { { SPELL_REND } };                         // Rending Communion
                case 9: return { { SPELL_EARTH_SHIELD } };                 // Earthbound Blood
                case 13: return { { SPELL_DEATH_COIL_DK, SPELL_DEATH_COIL_WARLOCK } };    // Death's Recall
                case 14: return { { SPELL_HOLY_SHOCK } };                  // Holy Communion
                default: return {};
            }
        if (rune == RUNE_BLACK_COVENANT)
            switch (modifier)
            {
                case 3: return { { SPELL_BLOOD_STRIKE } };                 // Blood Pact
                case 4: return { { SPELL_EARTH_SHIELD } };                 // Earthen Pact
                case 5: case 6: case 7: return { { TankRunes::SPELL_DRAIN_LIFE } };     // the Siphon's
                case 8: return { { TankRunes::SPELL_DRAIN_LIFE }, { SPELL_CORRUPTION } };     // Corrupted Drain
                case 9: return { { TankRunes::SPELL_DRAIN_LIFE }, { SPELL_ICY_TOUCH } };      // Frostbound Siphon
                case 13: return { { SPELL_JUDGEMENT_OF_LIGHT, SPELL_JUDGEMENT_OF_WISDOM, SPELL_JUDGEMENT_OF_JUSTICE } };
                case 14: return { { TankRunes::SPELL_BLOOD_BOIL } };       // Blood Intercession
                default: return {};
            }
        if (rune == RUNE_PRIMAL_WORLDWARDEN)
            switch (modifier)
            {
                case 0: return { { TankRunes::SPELL_EARTH_SHOCK } };       // Earthen Command
                case 3: return { { TankRunes::SPELL_EARTH_SHOCK }, { SPELL_BLOOD_STRIKE } };     // Bloodstone
                case 1: return { { SPELL_FLAME_SHOCK } };                  // Flame Dominion
                case 2: return { { SPELL_FROST_SHOCK } };                  // Winter Command
                case 4: return { { SPELL_JUDGEMENT_OF_LIGHT, SPELL_JUDGEMENT_OF_WISDOM, SPELL_JUDGEMENT_OF_JUSTICE } };
                case 8: return { { SPELL_CONSECRATION } };                 // Consecrated Heart
                case 9: return { { SPELL_EARTH_SHIELD } };                 // Earthen Communion
                case 10: return { { SPELL_STORMSTRIKE } };                 // Resonant Strikes
                case 11: case 12: return { { SPELL_LAVA_LASH } };          // Molten Causeway, Stoneblood Lash
                case 13: return { { SPELL_THUNDER_CLAP } };                // Thunderheart
                case 14: return { { SPELL_DEATH_COIL_DK, SPELL_DEATH_COIL_WARLOCK } };    // Runic Renewal
                default: return {};
            }
        if (rune == RUNE_SANCTIFIED_PARAGON)
            switch (modifier)
            {
                case MOD_CONSECRATED_CHARGE: return { { SPELL_CHARGE } };
                case MOD_SANCTUARY_MARCH: return { { SPELL_DIVINE_SHIELD } };
                case MOD_RADIANT_JUDGMENT:
                    return { { SPELL_JUDGEMENT_OF_LIGHT, SPELL_JUDGEMENT_OF_WISDOM, SPELL_JUDGEMENT_OF_JUSTICE } };
                case MOD_HEALING_LIGHT: return { { SPELL_FLASH_HEAL } };
                case MOD_DAWNWARD: return { { SPELL_HOLY_SHOCK } };
                case MOD_PARAGONS_AEGIS: return { { SPELL_SHIELD_OF_RIGHTEOUSNESS } };
                default: return {};
            }
        if (rune == RUNE_STORMREAVER)
            switch (modifier)
            {
                case MOD_MOLTEN_SPREAD: case MOD_HOT_HAND: return { { SPELL_FLAME_SHOCK } };
                case MOD_STATIC_STRIKES: case MOD_VIOLENT_GROUNDING: return { { SPELL_LIGHTNING_SHIELD } };
                default: return {};
            }
        if (rune == RUNE_URSOCS_CHAMPION)
            switch (modifier)
            {
                case MOD_UNBROKEN_CHAMPION: case MOD_BEARS_MOMENTUM: return { { SPELL_MAUL } };
                case MOD_STONEGUARD: return { { SPELL_EARTH_SHIELD } };
                case MOD_THUNDERBEAR: return { { SPELL_THUNDER_CLAP } };
                case MOD_ROLLING_GUARD: return { { SPELL_SWIPE_BEAR } };
                case MOD_URSOCS_CHALLENGE: return { { SPELL_MANGLE_BEAR } };
                case MOD_RENDING_MAUL: return { { SPELL_MANGLE_BEAR } };
                case MOD_EARTHSHOCK_ROAR: return { { TankRunes::SPELL_EARTH_SHOCK } };
                case MOD_LIFEBLOOM_HIDE: return { { SPELL_REGROWTH } };
                case MOD_SHIELDING_ROOTS: return { { SPELL_REJUVENATION } };
                default: return {};
            }
        if (rune == RUNE_WHITEFANG)
            switch (modifier)
            {
                case MOD_STORMFANG: return { { SPELL_LIGHTNING_SHIELD } };
                case MOD_FLAMEFANG: return { { SPELL_FLAME_SHOCK } };
                case MOD_GLACIAL_BURST: return { { SPELL_FROST_SHOCK } };
                case MOD_FROZEN_WOUND: return { { SPELL_RAKE } };
                case MOD_FANG_COLD_BLOOD: return { { SPELL_RAKE }, { SPELL_FEROCIOUS_BITE } };
                case MOD_PREDATORS_CHILL: case MOD_CLAWING_COLD: return { { SPELL_FROSTBOLT } };
                case MOD_MARKED_PREY: return { { SPELL_HUNTERS_MARK } };
                case MOD_MOONFROST_FANG: return { { SPELL_MOONFIRE } };
                case MOD_LINGERING_FROST: return { { SPELL_SHRED } };
                case MOD_MENDING_FANG: return { { SPELL_REJUVENATION } };
                default: return {};
            }
        if (rune == RUNE_EMBERS_WRATH)
            switch (modifier)
            {
                case MOD_FLAME_SHOCK_CLAWS: case MOD_FIRESTORM_POUNCE: return { { SPELL_FLAME_SHOCK } };
                case MOD_FROZEN_EMBERS: return { { SPELL_ICY_TOUCH } };
                case MOD_EMBER_RUSH: return { { SPELL_SHRED } };
                case MOD_SMOLDERING_BITE: return { { SPELL_FEROCIOUS_BITE } };
                case MOD_PHOENIX_CLAWS: return { { SPELL_PYROBLAST } };
                case MOD_WILDFIRE_SWIPE: return { { SPELL_SWIPE_CAT } };
                case MOD_HEALING_FLAME: return { { SPELL_REJUVENATION } };
                case MOD_BURNING_RAKE: return { { SPELL_RAKE } };
                default: return {};
            }
        if (rune == RUNE_DUELIST)
            switch (modifier)
            {
                case MOD_FLAME_PISTOL: case MOD_LOADED_POWDER: return { { SPELL_FIRE_BLAST } };
                case MOD_STORM_PISTOL: return { { SPELL_LIGHTNING_SHIELD } };
                case MOD_BETWEEN_THE_EYES: return { { SPELL_EVISCERATE } };
                case MOD_MARKED_SHOT: return { { SPELL_HUNTERS_MARK } };
                case MOD_FROZEN_POWDER: return { { SPELL_ICY_TOUCH } };
                case MOD_HEALING_POWDER: return { { SPELL_RENEW } };
                case MOD_ARCANE_POWDER: return { { SPELL_ARCANE_SHOT } };
                default: return {};
            }
        if (rune == RUNE_SPLINTERED_CROWN)
            switch (modifier)
            {
                case MOD_TWIN_FANGS: case MOD_COLD_SNAP: case MOD_GLACIAL_WOUND: return { { SPELL_ICE_LANCE } };
                case MOD_FROZEN_VOLLEY: case MOD_BRITTLE_IMPACT: case MOD_PERMAFROST:
                    return { { SPELL_CONE_OF_COLD } };
                case MOD_HAILSTORM_CROWN: case MOD_WHITEOUT: return { { SPELL_BLIZZARD } };
                case MOD_GATHERING_BLIZZARD: return { { SPELL_BLIZZARD }, { SPELL_ICE_LANCE } };
                case MOD_FROSTFIRE_FRACTURE: return { { SPELL_FIRE_BLAST } };
                case MOD_RUNIC_RIME: return { { SPELL_ICY_TOUCH } };
                default: return {};
            }
        if (rune == RUNE_SPECTRAL_BLADE)
            switch (modifier)
            {
                case MOD_FROST_PHANTOM: return { { SPELL_ICY_TOUCH } };
                case MOD_FLAME_PHANTOM: return { { SPELL_FLAME_SHOCK } };
                case MOD_MARKED_EXECUTION: return { { SPELL_HUNTERS_MARK } };
                case MOD_CORRUPTED_BLADE: return { { SPELL_CORRUPTION } };
                case MOD_RESTORING_PHANTOM: return { { SPELL_RENEW } };
                case MOD_BLEEDING_FOLLOW: return { { SPELL_REND }, { SPELL_SINISTER_STRIKE } };
                case MOD_MARKED_FOR_MURDER: return { { SPELL_BACKSTAB } };
                default: return {};
            }
        if (rune == RUNE_ELUNES_GUARDIAN)
            switch (modifier)
            {
                case MOD_SENTINEL: return { { SPELL_HUNTERS_MARK } };
                case MOD_LUNAR_GUIDANCE: return { { SPELL_MOONFIRE } };
                case MOD_COMMAND_THE_HUNT: return { { SPELL_HUNTERS_MARK }, { SPELL_ARCANE_SHOT, SPELL_AIMED_SHOT } };
                case MOD_SUN_AND_MOON: case MOD_TWILIGHT_HUNT: return { { SPELL_WRATH } };
                case MOD_HUNTERS_PURSUIT:
                    return { { SPELL_HUNTERS_MARK }, { SPELL_ARCANE_SHOT, SPELL_AIMED_SHOT, SPELL_STEADY_SHOT } };
                default: return {};
            }
        if (rune == RUNE_HOLLOW_CONGREGATION)
            switch (modifier)
            {
                case MOD_PLAGUE_SERMON: return { { SPELL_CORRUPTION } };
                case MOD_MOONLIT_CONGREGATION: return { { SPELL_MOONFIRE } };
                case MOD_DISSONANCE: return { { SPELL_SHADOW_WORD_PAIN } };
                case MOD_DEVOURING_COMMAND: return { { SPELL_SHADOW_BOLT } };
                case MOD_FROSTBOUND_SERMON: return { { SPELL_FROSTBOLT } };
                case MOD_FEEDING_THE_VOID: return { { SPELL_DRAIN_SOUL } };
                case MOD_RENEWED_WITNESS: return { { SPELL_RENEW } };
                default: return {};
            }
        if (rune == RUNE_GUIDING_LIGHT)
            switch (modifier)
            {
                case MOD_EARTHEN_STAR: return { { SPELL_EARTH_SHIELD } };
                case MOD_MOONLIT_STAR: return { { SPELL_REJUVENATION } };
                case MOD_CHAIN_GUIDANCE: return { { SPELL_CHAIN_HEAL } };
                case MOD_HOLY_PASSAGE: return { { SPELL_HOLY_SHOCK } };
                case MOD_TIDAL_FAREWELL: return { { SPELL_RIPTIDE } };
                case MOD_RENEWED_FAREWELL: return { { SPELL_RENEW } };
                default: break;
            }
        if (rune == RUNE_ASTRAL_CONVERGENCE)
            switch (modifier)
            {
                case MOD_FLAME_ECLIPSE: return { { SPELL_FLAME_SHOCK } };
                case MOD_TIDAL_FLARE: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_TWIN_MOONS: return { { SPELL_MOONFIRE } };
                case MOD_INSECT_RENEWAL: return { { SPELL_INSECT_SWARM } };
                default: return {};
            }
        if (rune != RUNE_FEL_COMMANDMENT)
            return {};
        if (modifier == MOD_DREADFIRE_DISCIPLINE)
            return { { SPELL_SHADOW_BOLT, SPELL_INCINERATE } };
        if (modifier == MOD_INFERNAL_PACT || modifier == MOD_METAMORPHIC_BOND)
            return { { SPELL_SUMMON_IMP, SPELL_SUMMON_VOIDWALKER, SPELL_SUMMON_SUCCUBUS, SPELL_SUMMON_FELHUNTER,
                       SPELL_SUMMON_FELGUARD } };
        return {};
    }

    struct Choice
    {
        uint8 Rune = 0;
        std::array<uint8, SLOTS> Mods = {};         // 1 to 3; 0 none yet
    };

    // A phoenix of Phoenix Wake, diving from above the Hero onto the Ember's host.
    struct Flight
    {
        ObjectGuid Bird, Host;
        uint32 Release = 0;                 // the release it belongs to (a flock's birds share one)
        float Share = 1.0f;                 // of the flight's hits (Ashen Flock: 40% each)
        float Pyro = 0.0f;                  // the Pyroblast damage the Ember held
        float Cross = 0.0f;                 // a crossed enemy's hit, before Share
        float Impact = 0.0f;                // an enemy's hit by its impact, before Share
        float Bonus = 1.0f;                 // Hot Pursuit: all its hits
        float HalfWidth = 0.0f, Speed = 0.0f;
        std::set<ObjectGuid> Hit;           // each enemy once
        std::size_t Crossed = 0;
        std::vector<ObjectGuid> Visits;     // Wild Flight: the enemies still to visit
        bool Struck = false;                // it has dived onto its host and struck it
        bool Erupted = false, Blazed = false;   // its Flame Shock eruption, its Blazing Path: spent
        uint32 SpiralUntil = 0;             // Death Spiral: circling its host until (game ms)
        uint32 Born = 0, Repath = 0;
        Position Last, LastTrail;
    };

    // One of Astral Convergence's Eventide fields: where, on which map, until when, its last tick (game ms) and
    // each tick's damage.
    struct EventideField
    {
        Position At;
        uint32 Map = 0, Until = 0, TickAt = 0;
        float Tick = 0.0f;
    };

    struct State
    {
        std::array<std::array<Choice, RUNE_SLOTS>, MAX_SPECS> Choices;     // [spec][rune slot]
        uint32 LastDemonStack = 0;                  // game ms
        uint32 BondTimer = 0;
        int32 ShatterBudget = 0;
        ObjectGuid Felguard;
        std::vector<ObjectGuid> Imps;
        ObjectGuid RiftTarget;

        // The Sanctified Paragon.
        Position LastPosition;
        bool HasLastPosition = false;
        uint32 StillSince = 0;                      // game ms
        float ParagonOutput = 0.0f;                 // the aura's last tick (before its target's mitigation)
        uint8 FreeTicks = 0;                        // Sanctuary March: ticks without upkeep
        bool ChargeTick = false;                    // Consecrated Charge: the next tick 15% more
        ObjectGuid LightAlly;                       // Healing Light's last ally
        ObjectGuid CrusadedEnemy;                   // Crusader Strike's: the aura's next tick on it doubled
        uint32 ParagonJudgmentAt = 0, ParagonShockAt = 0, DawnwardAt = 0, RighteousAt = 0, ChargeUntil = 0;
        uint32 ConsecratedChargeAt = 0, MarchAt = 0, LightFlashAt = 0;     // game ms
        uint32 LastShelter = 0;
        ObjectGuid Sheltered;                                       // the one ally holding its shield
        std::vector<std::pair<Position, uint32>> Trail;             // footsteps: where, when
        std::unordered_map<ObjectGuid, uint8> Weighed;              // enemy -> damaging ticks in a row

        // The Stormbound Conduit: Static Field's timer; the Maelstrom Weapon stacks a bolt began with; its orbs.
        uint32 StaticFieldTimer = 0, BatteryTimer = 0;  // Static Field's zap, Storm Battery's charge
        uint8 MaelstromBefore = 0;
        struct Ball
        {
            ObjectGuid Orb, Victim;
            uint32 Until = 0, Timer = 0;
            float Power = 0.0f;
        };
        std::vector<Ball> Balls;

        // Echoing Thunder: the Thunder held, the field laid (where, until), the options' times (game ms).
        float Thunder = 0.0f;
        Position FieldAt;
        uint32 FieldMap = 0, FieldUntil = 0, StormheartAt = 0, StormRageAt = 0, TidalShieldAt = 0;


        // The Wandering Mist.
        int32 MistTickAmount = 0;                   // Soothing Mist's last tick (Rolling Mist)
        ObjectGuid LesserTarget;                    // the lesser Enveloping Mist's (Comforting Veil)
        // The Wellspring: its bearer and what it holds; Riptide's charge (until), Guided Current's (until), Flowing
        // Waters' and Riptide Spring's last (game ms); Jade Current's Chain Heals woven into this channel.
        ObjectGuid WellBearer;
        float WellStored = 0.0f;
        uint32 WellRiptideUntil = 0, GuidedUntil = 0, FlowingAt = 0, RiptideSpringAt = 0;
        uint8 WellWoven = 0;
        bool WellWeaving = false;                   // Jade Current: their Chain Heal cast into Soothing Mist now
        ObjectGuid MistLast;                        // the last channel's target
        uint32 MistGoneAt = 0;                      // game ms
        uint32 RenewingMistAt = 0, TidalMistAt = 0, ChainOfJadeAt = 0, RollingAt = 0;

        // The Threefold Grave: each Grave a circle at From (Until 0: none).
        struct GraveAt
        {
            uint32 Map = 0;
            Position From;
            ObjectGuid Host;                        // the enemy it was laid beneath (March of the Dead)
            uint32 Until = 0;                       // game ms
        };
        std::array<GraveAt, GRAVES> Graves;
        uint32 GraveTimer = 0;

        // Unbroken Onslaught: the wake, a line From..To or a crescent at From facing Facing.
        bool Wake = false, WakeCrescent = false;
        uint32 WakeMap = 0;
        Position WakeFrom, WakeTo;
        float WakeFacing = 0.0f, WakeHalfWidth = 0.0f;
        uint32 WakeUntil = 0, WakeCreator = 0, WakeTimer = 0;
        uint8 WakeRips = 0;                 // rips the wake has left (2 with Overpowering Echo)
        uint32 WakeRippedAt = 0;            // the last rip: one ability hitting several enemies rips once
        ObjectGuid WakePrimary;
        Position WakeOffset;                        // Relentless: from its target, as cut

        // The Dawnbound Crusader.
        // The Hungering Rift's Rifts (3 at most, Fourth Mouth 4): each its host and times (game ms), where it
        // opened (Open Wound), its lashes.
        struct RiftState
        {
            ObjectGuid Host;
            Position At;                            // where it opened
            uint32 Map = 0, Born = 0, Until = 0, LashAt = 0, Lashes = 0;  // LashAt: the last's
            uint32 InRow = 0, Grown = 0;            // Open Wound's lashes in a row; Endless Appetite's ms
            bool Pending = false;                   // Shadow Bolt on its host: the next lash 20% more
        };
        std::vector<RiftState> Rifts;
        // Howling North: Howling Blast's marking (its cast, the enemies it marked), the gale's timer, the storm's
        // windows (Winter's Mending, Northern Endurance), the frozen field (game ms).
        uint32 NorthwindAt = 0, NorthMarks = 0, GaleTimer = 0, MendingUntil = 0, EnduranceUntil = 0;
        Position NorthFieldAt;
        uint32 NorthFieldMap = 0, NorthFieldUntil = 0, NorthFieldTimer = 0;
        // Trueshot: its shot in flight (before armor), the charges (game ms), Exposed Target's and Steady
        // Recovery's shots left, Follow-Up Shot's Aim to give.
        ObjectGuid ExposedTarget;
        float TrueshotShot = 0.0f;
        uint32 MultiChargeUntil = 0, ArcaneChargeUntil = 0, FollowUpUntil = 0, SteadyRecoveryUntil = 0;
        uint8 ExposedShots = 0, SteadyRecoveryShots = 0;
        bool FollowUpAim = false;
        // Scarlet Benediction: the allies the Hero's Echoes are on (oldest first); Temporal Anomaly's bubbles (each
        // its end, its touch's timer, the allies it touched and whether it Echoed one yet; game ms); Echo Chamber's
        // last kept Echo (game ms).
        std::deque<ObjectGuid> Echoes;
        struct Anomaly
        {
            ObjectGuid Bubble;
            uint32 Until = 0, Timer = 0;
            std::set<ObjectGuid> Touched;
            bool Echoed = false;
        };
        std::vector<Anomaly> Anomalies;
        uint32 EchoChamberAt = 0;
        // The Evergrove: Tranquil Grove's last growth and Grove Shelter's last shield on each ally (game ms).
        std::map<ObjectGuid, uint32> TranquilAt, GroveShelterAt;
        // Iron Reckoning: the bulwark's window and what it holds (game ms).
        uint32 IronUntil = 0, IronMendAt = 0;
        float IronAbsorbed = 0.0f, IronSlamHit = 0.0f;
        ObjectGuid IronSlamTarget;
        bool IronReleased = false, IronShockwave = false, IronRevenge = false, IronCircle = false;
        bool IronDevastate = false, IronConcussive = false, IronVengeful = false;

        // The Crimson Tempo: the Tempo's end and its last ability (a first rank), what it has had (game ms).
        uint32 TempoUntil = 0, TempoAbility = 0, TempoLingerAt = 0, TempoCheck = 0, BladeFinaleUntil = 0;
        uint8 BladeFinaleBeats = 0;
        bool TempoOverpowered = false, TempoWhirled = false;
        // The Condemned: its enemy; the Wounds the Execute being cast took (its Sentence).
        ObjectGuid CondemnedTarget;
        uint8 SentenceWounds = 0;
        // The Festering Host: its Husks (oldest first), each with the enemy it attacks; the options' times (game ms).
        struct Husk
        {
            ObjectGuid Body, Enemy;
            uint32 Until = 0, SwingAt = 0;
        };
        std::vector<Husk> Husks;
        uint32 HostHordeAt = 0, HostBoneAt = 0, HostGargoyleAt = 0, HostHasteUntil = 0;
        uint8 HostBoneCharges = 0;
        bool HostPactHusk = false;                  // Death Pact is taking a Husk
        // The Returning Glaive: the enemy holding it (and Twin Glaives' second), its Charges, where it lies.
        ObjectGuid GlaiveTarget, GlaiveTwin;
        Position GlaiveAt;
        uint8 GlaiveCharges = 0;
        bool GlaiveRecalling = false;
        uint32 GlaiveEyeAt = 0, GlaiveDanceAt = 0, GlaiveBarrageAt = 0, GlaiveSearAt = 0, GlaiveBlurUntil = 0;
        // The Final Verdict: Righteous Cadence's seal hits; the Verdict's own seal strikes (not counted).
        uint8 VerdictSeals = 0;
        bool VerdictSealing = false;
        // The Rising Dragon: the last Windwalker strike (a first rank); Serpent's Wake's spin (game ms).
        uint32 DragonLast = 0, SerpentUntil = 0;

        // The Dawnbound Crusader: the vow, the mark, the echo's time and charges (game ms), Communion's turn,
        // Shared Pilgrimage's places.
        ObjectGuid Vow, DawnMark;
        uint32 DawnEchoAt = 0, GraceUntil = 0, OathAt = 0;
        bool CommunionStrike = false, PilgrimCharge = false;
        Position PilgrimHero, PilgrimVow;
        Position SacredAt;                          // Sacred Ground's patch (SacredUntil 0: none)
        uint32 SacredMap = 0, SacredUntil = 0, SacredTimer = 0;
        float SacredTick = 0.0f;
        bool SacredHeal = false;

        // The Hollow Congregation.
        std::vector<ObjectGuid> HollowEchoes;       // oldest first

        std::unordered_map<uint32, int32> Reported;  // the rune auras' amounts last told to the addon (Report)
        uint32 WatchTimer = 0;                      // the bound rune's aura checked (OnPlayerUpdate)

        // The Shattered Sun: the enemies holding shards.
        struct Sunshard
        {
            ObjectGuid Host;
            Position At;                            // where its host stood (Solar Anchor)
            uint32 Map = 0, Until = 0;              // game ms
            bool Storm = false;                     // Storm Shard: Chain Lightning's
        };
        std::vector<Sunshard> Shards;               // oldest first
        std::set<ObjectGuid> CoreLanced;            // Broken Cores Ice Lance has struck
        uint32 FrozenFlashAt = 0, FlameBurstAt = 0;
        Position ScaldAt;                           // Scalding Ground (ScaldUntil 0: none)
        uint32 ScaldMap = 0, ScaldUntil = 0, ScaldTimer = 0;
        float ScaldTick = 0.0f;

        // The Wild Hunt: its Spectral Beasts (oldest first), and Bestial Wrath's calling.
        std::vector<ObjectGuid> SpectralBeasts;
        uint32 WrathTimer = 0;
        ObjectGuid HuntChargePrey;                  // Arcane Shot's charge: its target, until (game ms)
        uint32 HuntChargeUntil = 0, StormHuntAt = 0, StormChargeUntil = 0;

        bool Debug = false;                         // .runedebug: the newest runes' steps told in chat

        // The Spectral Blade, the Hollow Congregation's Extended Options.
        uint32 RestoringAt = 0, DevouringAt = 0, WitnessAt = 0;     // game ms
        std::set<ObjectGuid> Frostbound;            // Frostbound Sermon: echoes whose next barrage splits
        std::map<ObjectGuid, uint32> BlizzardHit;   // Blizzard's victims (game ms)
        bool SabreSteel = false;                    // the Sabre Slash landing spent Loaded Steel
        uint32 FrozenPowderAt = 0, EfficientAt = 0, HealingPowderAt = 0;    // game ms
        std::map<ObjectGuid, uint32> ShredEmberAt;  // Ember's Wrath (game ms)
        uint32 FrozenEmbersAt = 0, FlameSpreadAt = 0, PhoenixClawsAt = 0, WildfireSwipeAt = 0, AshenRenewalAt = 0;
        uint32 HealingFlameAt = 0;
        uint32 FractureAt = 0, HailTimer = 0;
        Position PatchAt;                           // the Shadow Word: Pain patch (PatchUntil 0: none)
        uint32 PatchMap = 0, PatchUntil = 0, PatchTimer = 0;
        float PatchTick = 0.0f;

        // Arcane Mind.
        uint8 BlastCount = 0;                       // Accelerated Thought: Arcane Blasts since the last extra
        bool MindChannel = false;                   // an empowered Arcane Missiles channelling (its own missiles)
        ObjectGuid MindTarget;                      // the empowered channel's target
        uint8 MindSpent = 0;                        // the Insight it spent (Shocking Clarity)
        std::map<ObjectGuid, uint32> Blasted;       // Storm Conduit: enemies the Hero's Arcane Blast hit (game ms)
        uint32 BoltInsightAt = 0, StarfallAt = 0, ShardsAt = 0, ShardsInsightAt = 0, EmpoweredAt = 0;   // game ms

        // The Splintered Crown.
        uint8 Icicles = 0, IcicleAttacks = 0, FreezeStrikes = 0, CrownBolts = 0, RimeCharges = 0;
        uint32 RimeUntil = 0;                       // game ms

        // Phoenix Wake.
        ObjectGuid EmberHost;
        float EmberPyro = 0.0f;
        uint32 Releases = 0, ArrivedRelease = 0;
        std::vector<Flight> Flights;
        std::vector<std::pair<Position, uint32>> Scorch;    // Scorched Earth's patches: where, when
        uint32 ScorchMap = 0, ScorchTimer = 0;
        float ScorchTick = 0.0f;
        ObjectGuid LavaFlockOn;                     // Lava Flock: the Ember host a Lava Burst hit (one an Ember)
        uint32 BurnRelease = 0;                     // the release whose enemies burn
        std::set<ObjectGuid> Burned;                // the enemies that release has burnt (once each)
        Position NestAt;                            // Phoenix Nest (NestUntil 0: none)
        uint32 NestMap = 0, NestUntil = 0, NestTimer = 0;
        float NestTick = 0.0f;

        // Astral Horizon.
        ObjectGuid Orb, OrbVictim;
        uint32 OrbReadyAt = 0, OrbUntil = 0, OrbTimer = 0;
        float OrbBolt = 0.0f;
        bool OrbSatellite = false;                  // Satellite: the Hero wears it (SPELL_ORB_SATELLITE)
        bool OrbSlowed = false;                     // it has reached its first enemy: a drift from then on
        float OrbHeading = 0.0f;
        Position OrbLast;
        std::set<ObjectGuid> OrbCrossed;            // Wandering Star: each enemy once
        Position RemnantAt;                         // Astral Remnant (RemnantUntil 0: none)
        uint32 RemnantMap = 0, RemnantUntil = 0, RemnantTimer = 0;
        float RemnantTick = 0.0f;
        float OrbEmpower = 1.0f;                    // Arcane Blast on its victim: the next bolt 35% more
        bool OrbBinary = false;                     // Binary Star: its smaller Orb's 4 sec under way
        uint8 OrbCharges = 0, ResonanceBolts = 0;   // Unstable Orb's charges; Arcane Resonance's this channel
        uint32 SparkAt = 0, OrbPulseAt = 0, OrbLightningAt = 0, UnstableAt = 0;    // game ms

        // Guiding Light.
        ObjectGuid StarBearer;
        uint32 StarUntil = 0, StarPulseTimer = 0, StarMovedAt = 0, StarArriveAt = 0, StarPulses = 0;
        uint8 StarFocus = 0;                        // the growth: pulses in a row on StarGrownOn
        ObjectGuid StarGrownOn;
        uint32 StarQuickAt = 0;                     // Quickened Light's last pulse (game ms)
        bool StarTravelling = false;

        // Elune's Guardian.
        uint8 Owls = 0, OwlCount = 0;               // owls waiting to dive; owls since Guiding Wings' last
        uint8 ChosenCount = 0;                      // Elune's Chosen: owls since its last double dive
        uint32 SentinelGen = 0, SentinelUntil = 0;  // the Sentinel out (a new one's number ends the last); game ms
        std::map<ObjectGuid, std::pair<uint8, uint8>> Feathers;    // Frostfeather: an enemy's owls to dive, bursts
        uint32 CommandAt = 0, ExposedAt = 0;        // game ms

        // Astral Convergence.
        std::vector<ObjectGuid> Marked;             // enemies in the Hero's Sunlight or Moonlight, oldest first
        std::vector<EventideField> Eventides;       // Eventide's fields (they overlap), oldest first
        std::map<ObjectGuid, uint32> BoltFlares;    // a Lightning Bolt's last flare on each enemy (game ms)
        uint32 ConvergenceFlares = 0;               // Total Eclipse: flares since its last collision

        // Ursoc's Champion.
        int32 GuardShield = 0;                      // the guard's absorb as raised (0: none up)
        uint8 GuardBlows = 0;                       // Unbroken's blows from this guard
        uint8 GuardSwipes = 0;                      // Swipe's top-ups of this guard
        uint32 GuardSwipeAt = 0;                    // the last one (a Swipe's hits all land at once)
        bool GuardStone = false, GuardThunder = false, GuardShocked = false;
        bool GuardReleased = false;                 // this guard's impact came (Maul's: the guard stays)

        // The Duelist: direct Sinister Strike hits toward Opening Shot.
        uint8 SabreHits = 0;

        // The Stormreaver: the Stormfront's pulse timer; the last discharge; each enemy's last Stormstrike (game ms);
        // the last Stormstrike's damage; Tempo's last ability (1 Stormstrike, 2 Lava Lash); Hot Hand's reset.
        uint32 StormfrontTimer = 0, LastDischarge = 0;
        std::map<ObjectGuid, uint32> Stormstruck;
        float LastStormstrike = 0.0f;
        uint8 TempoLast = 0;
        bool HotHandReset = false;
        uint32 LavaResetAt = 0;                     // game ms

        // Ember's Wrath: Blazing Rake's next extra hit; Ashen Pursuit's next bonus, its last victim and every one.
        uint32 BlazingRakeAt = 0, AshenReadyAt = 0;
        ObjectGuid AshenLast;
        std::vector<ObjectGuid> AshenSeen;

        // Whitefang: the primary mark (on whom, since when); Pursuing Chill's discount waiting; Cold Blood's victim.
        ObjectGuid PreyOn, ColdBloodOn;
        uint32 PreyAt = 0, RecoveryAt = 0, MendingAt = 0;
        bool PursuitDiscount = false;
        bool PreyChilled = false, PreyChillUsed = false;    // a Frostbolt's empowering of the mark (once a mark)

    };

    std::unordered_map<ObjectGuid::LowType, State> states;

    State& StateOf(Player* player)
    {
        return states[player->GetGUID().GetCounter()];
    }

    // The active specialization's rune in a slot (0 the first, 1 the second).
    Choice& ActiveChoice(Player* player, uint8 slot = 0)
    {
        return StateOf(player).Choices[Specs::ActiveSpec(player)][slot];
    }

    // The spell or any of its ranks.
    bool Knows(Player* player, uint32 firstRank)
    {
        for (uint32 id = firstRank; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (player->HasSpell(id))
                return true;
        return false;
    }

    // Every rank of the abilities the active specialization's slotted Skill Cards will bring.
    std::set<uint32> SlottedSpells(Player* player)
    {
        std::set<uint32> spells;
        for (auto const& [kind, id] : Specs::SlottedCards(player))
            if (Wildcard::Ability const* ability = kind == 0 ? Wildcard::FindAbility(id) : nullptr)
                for (Wildcard::Rank const& rank : ability->Ranks)
                    spells.insert(rank.SpellId);
        return spells;
    }

    bool InChain(std::set<uint32> const& spells, uint32 firstRank)
    {
        for (uint32 id = firstRank; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (spells.contains(id))
                return true;
        return false;
    }

    // The groups the player meets none of, as the protocol writes them ('-' when none); with slotted, the abilities
    // the slotted cards will bring count as met.
    std::string Missing(Player* player, std::vector<std::vector<uint32>> const& groups,
        std::set<uint32> const* slotted = nullptr)
    {
        std::string out;
        for (std::vector<uint32> const& group : groups)
        {
            if (std::any_of(group.begin(), group.end(), [player, slotted](uint32 id)
                { return Knows(player, id) || (slotted && InChain(*slotted, id)); }))
                continue;
            std::string ids;
            for (uint32 id : group)
                ids += (ids.empty() ? "" : "+") + std::to_string(id);
            out += (out.empty() ? "" : "/") + ids;
        }
        return out.empty() ? "-" : out;
    }

    bool HasMarker(Unit* unit, uint8 modifier)
    {
        return unit && unit->HasAura(SPELL_MODIFIER_FIRST + modifier);
    }

    bool HasParagonMarker(Unit* unit, uint8 modifier)
    {
        return unit && unit->HasAura(SPELL_PARAGON_MODIFIER_FIRST + modifier);
    }

    bool InMetamorphosis(Unit* unit)
    {
        return unit->HasAura(SPELL_METAMORPHOSIS_DH) || unit->HasAura(SPELL_METAMORPHOSIS_WARLOCK);
    }

    void Send(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    // A rune aura's amount, told to the Hero's panel addon (V,<spell>,<kind>,<amount>): the 3.3.5 client never learns
    // an aura's amount from the server and would show its Spell.dbc base (1) in the tooltip. Kinds: A absorb, H
    // healing a second, D damage a second, S slow (percent).
    void Report(Player* player, uint32 spellId, char kind, int32 amount)
    {
        if (!player || !amount)
            return;
        int32& last = StateOf(player).Reported[spellId];
        if (last == std::abs(amount))
            return;                                 // told once a change: Graves tick every second
        last = std::abs(amount);
        Send(player, Acore::StringFormat("V,{},{},{}", spellId, kind, last));
    }

    // ---- Fel Commandment ------------------------------------------------------------------------------------

    uint8 Stacks(Player* player)
    {
        Aura* aura = player->GetAura(SPELL_FEL_COMMAND);
        return aura ? aura->GetStackAmount() : 0;
    }

    // Fel Command gained: up to 5; every new stack restarts the 20 sec, stacks past 5 are wasted.
    void Gain(Player* player, uint8 count)
    {
        if (!count || !player->HasAura(SPELL_RUNE_FEL_COMMANDMENT))
            return;
        uint8 have = Stacks(player);
        if (have >= MAX_STACKS)
            return;
        Aura* aura = player->GetAura(SPELL_FEL_COMMAND);
        if (!aura)
            aura = player->AddAura(SPELL_FEL_COMMAND, player);
        if (!aura)
            return;
        aura->SetStackAmount(std::min<uint8>(MAX_STACKS, have + count));
        aura->RefreshDuration();
    }

    // A Chaos Bolt of the Hero's level (rank 1's, scaled by a creature's damage at that level below 60) x 0.6, plus
    // the higher of spell power and half the attack power x Chaos Bolt's coefficient x 0.6, with the Hero's Fire
    // damage bonuses (the bolt ignores their modifiers).
    int32 BoltDamage(Player* player)
    {
        uint8 level = std::min<uint8>(player->GetLevel(), CHAOS_BOLT_RANK1_LEVEL);
        float scale = 1.0f;
        CreatureBaseStats const* there = sObjectMgr->GetCreatureBaseStats(level, CLASS_WARRIOR);
        CreatureBaseStats const* top = sObjectMgr->GetCreatureBaseStats(CHAOS_BOLT_RANK1_LEVEL, CLASS_WARRIOR);
        if (there && top && top->BaseDamage[0] > 0.0f)
            scale = there->BaseDamage[0] / top->BaseDamage[0];
        float power = std::max(float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_FIRE)),
            player->GetTotalAttackPowerValue(BASE_ATTACK) / 2.0f);
        float damage = (CHAOS_BOLT_RANK1_AVERAGE * scale + power * CHAOS_BOLT_COEFFICIENT) * BOLT_SHARE
            * player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, SPELL_SCHOOL_MASK_FIRE);
        return std::max<int32>(1, int32(damage));
    }

    // Enemies within range of a point the player may hit: in sight, attackable, not crowd-controlled, nearest first.
    std::vector<Unit*> EnemiesAround(Player* player, WorldObject* center, float range)
    {
        std::list<Unit*> found;
        Acore::AnyUnfriendlyUnitInObjectRangeCheck check(center, player, range);
        Acore::UnitListSearcher<Acore::AnyUnfriendlyUnitInObjectRangeCheck> searcher(center, found, check);
        Cell::VisitObjects(center, searcher, range);
        std::vector<Unit*> enemies;
        for (Unit* unit : found)
            if (unit->IsAlive() && player->IsValidAttackTarget(unit) && !unit->HasBreakableByDamageCrowdControlAura()
                && player->IsWithinLOSInMap(unit))
                enemies.push_back(unit);
        std::sort(enemies.begin(), enemies.end(), [center](Unit* a, Unit* b)
        {
            return center->GetExactDist(a) < center->GetExactDist(b);
        });
        return enemies;
    }

    Creature* Felguard(Player* player)
    {
        State& state = StateOf(player);
        Creature* felguard = state.Felguard ? ObjectAccessor::GetCreature(*player, state.Felguard) : nullptr;
        return felguard && felguard->IsAlive() ? felguard : nullptr;
    }

    // The player's warlock demon (its hits feed the rune), if out.
    Pet* Demon(Player* player)
    {
        Pet* pet = player->GetPet();
        return pet && pet->IsAlive() && std::find(DEMONS.begin(), DEMONS.end(), pet->GetEntry()) != DEMONS.end()
            ? pet : nullptr;
    }

    void SummonFelguard(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        if (Creature* felguard = Felguard(player))
        {
            if (TempSummon* summon = felguard->ToTempSummon())
                summon->SetTimer(FELGUARD_DURATION_MS);         // one at a time: the next resets its 8 sec
            return;
        }
        Position pos = player->GetNearPosition(2.0f, float(M_PI));
        TempSummon* felguard = player->GetMap()->SummonCreature(NPC_RUNE_FELGUARD, pos,
            sSummonPropertiesStore.LookupEntry(SUMMON_PROPERTIES_GUARDIAN), FELGUARD_DURATION_MS, player);
        if (!felguard)
            return;
        state.Felguard = felguard->GetGUID();
        if (felguard->IsAIEnabled && target)
            felguard->AI()->AttackStart(target);
    }

    // One of Imp Legion's imps by the target, for LEGION_DURATION_MS.
    void SummonDemon(Player* player, Unit* target, bool felguard)
    {
        State& state = StateOf(player);
        Position pos = target->GetNearPosition(frand(3.0f, 6.0f), target->GetAngle(player) + frand(-1.2f, 1.2f));
        TempSummon* demon = player->GetMap()->SummonCreature(felguard ? NPC_RUNE_FELGUARD : NPC_RUNE_FEL_IMP, pos,
            sSummonPropertiesStore.LookupEntry(SUMMON_PROPERTIES_GUARDIAN), LEGION_DURATION_MS, player);
        if (!demon)
            return;
        state.Imps.push_back(demon->GetGUID());
        if (demon->IsAIEnabled)
            demon->AI()->AttackStart(target);
    }

    void ClearLegends(Player* player);
    void DismissBeast(Player* player);
    void ClearNewest(Player* player);
    void ClearStrikers(Player* player);

    // Stacks, the Felguard and the imps gone (death, prestige, a spec or modifier change).
    void ClearCombat(Player* player)
    {
        ClearLegends(player);
        player->RemoveAurasDueToSpell(SPELL_FEL_COMMAND);
        player->RemoveAurasDueToSpell(SPELL_FEL_RIFT);
        State& state = StateOf(player);
        std::vector<ObjectGuid> summons = state.Imps;
        summons.push_back(state.Felguard);
        for (ObjectGuid guid : summons)
            if (Creature* creature = guid ? ObjectAccessor::GetCreature(*player, guid) : nullptr)
                if (TempSummon* summon = creature->ToTempSummon())
                    summon->UnSummon();
        state.Imps.clear();
        state.Felguard.Clear();
        state.RiftTarget.Clear();
        for (uint32 spell : { SPELL_SANCTIFIED_PARAGON, SPELL_SEAT_OF_THE_PARAGON, SPELL_BASTION_OF_FAITH })
            player->RemoveAurasDueToSpell(spell);
        state.Trail.clear();
        state.Weighed.clear();
        state.HasLastPosition = false;
        if (Pet* demon = player->GetPet())
        {
            demon->RemoveAurasDueToSpell(SPELL_METAMORPHIC_BOND);
            demon->RemoveAurasDueToSpell(SPELL_COMMANDERS_FURY);
        }
    }

    struct Volley
    {
        ObjectGuid Primary;
        std::vector<ObjectGuid> Targets;            // one per bolt, in order
        std::vector<Position> LastSeen;
        std::set<ObjectGuid> Hit;
        bool Stopped = false;
    };

    void FireBolt(Player* player, std::shared_ptr<Volley> volley, std::size_t index)
    {
        if (volley->Stopped || !player->IsInWorld() || !player->IsAlive())
            return;
        Unit* target = ObjectAccessor::GetUnit(*player, volley->Targets[index]);
        if (!target || !target->IsAlive() || !player->IsValidAttackTarget(target))
        {
            // Its target died: the nearest other enemy within 10 yards of where it was, else the bolt fizzles.
            Position const& where = volley->LastSeen[index];
            target = nullptr;
            float best = BOLT_RANGE;
            for (Unit* enemy : EnemiesAround(player, player, player->GetExactDist(&where) + BOLT_RANGE))
                if (float dist = enemy->GetExactDist(&where); dist <= best)
                {
                    best = dist;
                    target = enemy;
                }
            if (!target)
                return;
        }

        if (HasMarker(player, MOD_PACT_OF_RUIN))
        {
            uint32 cost = player->CountPctFromMaxHealth(PACT_OF_RUIN_PCT);
            if (player->GetHealth() <= cost)
            {
                volley->Stopped = true;             // never kills: this bolt and the rest are not fired
                return;
            }
            player->ModifyHealth(-int32(cost));
        }

        int32 damage = BoltDamage(player);
        player->CastCustomSpell(target, SPELL_VOLLEY_BOLT, &damage, nullptr, nullptr, true);
    }

    // Chaos Bolt Volley: at 5 Fel Command, Throw Glaive also fires 3 bolts (Barrage and Pact of Ruin 2 more each),
    // 0.15 sec apart: the first at the glaive's target, each next at another enemy within 10 yards of it, nearest
    // first; extra bolts go to the target. Felguard's Call: a Felguard; Imp Legion: an imp for each bolt.
    void FireVolley(Player* player, Unit* primary)
    {
        player->RemoveAurasDueToSpell(SPELL_FEL_COMMAND);
        uint32 bolts = BOLTS + (HasMarker(player, MOD_BARRAGE) ? BARRAGE_BOLTS_MORE : 0)
            + (HasMarker(player, MOD_PACT_OF_RUIN) ? PACT_OF_RUIN_BOLTS : 0);

        auto volley = std::make_shared<Volley>();
        volley->Primary = primary->GetGUID();
        std::vector<Unit*> others = EnemiesAround(player, primary, BOLT_RANGE);
        others.erase(std::remove(others.begin(), others.end(), primary), others.end());
        for (uint32 i = 0; i < bolts; ++i)
        {
            Unit* target = (i > 0 && i - 1 < others.size()) ? others[i - 1] : primary;
            volley->Targets.push_back(target->GetGUID());
            volley->LastSeen.push_back(target->GetPosition());
        }

        State& state = StateOf(player);
        state.ShatterBudget = SHATTER_BUDGET_MS;
        for (std::size_t i = 0; i < volley->Targets.size(); ++i)
            player->m_Events.AddEventAtOffset([player, volley, i]() { FireBolt(player, volley, i); },
                Milliseconds(BOLT_SPACING.count() * i));

        if (HasMarker(player, MOD_FELGUARDS_CALL))
            SummonFelguard(player, primary);
        if (HasMarker(player, MOD_IMP_LEGION))
            for (uint32 i = 0; i < bolts; ++i)
                SummonDemon(player, primary, false);
    }

    // Defined further on (the runes' shared helpers).
    uint32 Now();
    float RunePower(Player* player, SpellSchoolMask school, uint32 floorSpell, bool withBonuses = true);
    bool Ready(uint32 at, uint32 ms);
    void Renew(Player* player, uint32 spellId);
    void Strike(Player* player, Unit* target, uint32 spellId, float amount);
    void AddDot(Player* player, Unit* target, uint32 spellId, float fresh, int32 ms, float most = 0.0f);
    void Mend(Player* player, Unit* ally, uint32 spellId, float amount);
    AuraEffect* RankedEffect(Unit* unit, uint32 firstRank, ObjectGuid caster);
    void Ward(Player* player, Unit* unit, uint32 spellId, float amount);
    void ExtendAura(Aura* aura, int32 ms, int32 most, int32 given = 0);
    float SchoolBonus(Player* player, SpellSchoolMask school);

    // A heal over time's tick made from healing the Hero's healing done bonuses are already in (a share of a heal
    // they did, or RuneHealing): the core gives each of their ticks those bonuses again as it lands (the Healer's
    // 30% less among them), so they come out of it here and it pays them once.
    float TickBeforeHealingDone(Player* player, float tick)
    {
        float done = player->GetTotalAuraMultiplier(SPELL_AURA_MOD_HEALING_DONE_PERCENT);
        return done > 0.0f ? tick / done : tick;
    }

    // ---- The Sanctified Paragon -------------------------------------------------------------------------------

    // The Hero's best Consecration rank they know, else 0.
    uint32 ConsecrationRank(Player* player)
    {
        uint32 best = 0;
        for (uint32 id = SPELL_CONSECRATION; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (player->HasSpell(id))
                best = id;
        return best;
    }

    // A tick of the Hero's Consecration before the target's mitigation, as the core makes one: their rank's tick
    // with Consecration's share of spell power and attack power (spell_bonus_data, 4% each) and every talent, glyph
    // and bonus that raises Consecration or Holy damage; and the aura's own power on top, PARAGON_POWER of the
    // higher of the Hero's Holy spell power and half their attack power, with their Holy damage bonuses. The damage,
    // heal and shield spells add nothing of their own (spell_bonus_data 0, caster modifiers ignored): this is all.
    float ParagonTick(Player* player)
    {
        SpellInfo const* rank = sSpellMgr->GetSpellInfo(ConsecrationRank(player));
        if (!rank)
            return 1.0f;
        int32 points = std::max(1, rank->Effects[EFFECT_0].CalcValue(player));
        float tick = float(player->SpellDamageBonusDone(player, rank, uint32(points), DOT, EFFECT_0));
        float power = std::max(float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_HOLY)),
            player->GetTotalAttackPowerValue(BASE_ATTACK) / 2.0f);
        return tick + power * PARAGON_POWER
            * player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, SPELL_SCHOOL_MASK_HOLY);
    }

    // Merciful Ground's heal and Shelter of the Paragon's shield: the support pulse, 40% of the tick (its talents
    // and power; output is the damage pulse's), and the Hero's healing power on top (SUPPORT_COEFFICIENT a tick).
    // A shield takes their healing done bonuses here (an absorb gets none from the core); the heal gets them as it
    // lands.
    float ParagonSupport(Player* player, float output, bool shield)
    {
        float healing = float(player->SpellBaseHealingBonusDone(SPELL_SCHOOL_MASK_HOLY)) * SUPPORT_COEFFICIENT
            * SUPPORT_SHARE;
        float done = shield ? player->GetTotalAuraMultiplier(SPELL_AURA_MOD_HEALING_DONE_PERCENT) : 1.0f;
        return (output / PARAGON_SHARE * SUPPORT_SHARE + healing) * done;
    }

    // Allies of the Hero's within range (themselves first, then their group's, nearest first), alive.
    std::vector<Unit*> AlliesAround(Player* player, float range)
    {
        std::vector<Unit*> allies = { player };
        if (Group* group = player->GetGroup())
            for (GroupReference* ref = group->GetFirstMember(); ref; ref = ref->next())
                if (Player* member = ref->GetSource())
                    if (member != player && member->IsInMap(player) && member->IsAlive()
                        && member->IsWithinDistInMap(player, range))
                        allies.push_back(member);
        std::sort(allies.begin() + 1, allies.end(), [player](Unit* a, Unit* b)
        {
            return player->GetExactDist(a) < player->GetExactDist(b);
        });
        return allies;
    }

    // The party members within range (the Hero first), alive, most injured first (by share of health).
    std::vector<Unit*> MostInjured(Player* player, float range)
    {
        std::vector<Unit*> allies = AlliesAround(player, range);
        std::stable_sort(allies.begin(), allies.end(), [](Unit* a, Unit* b)
        {
            return a->GetHealthPct() < b->GetHealthPct();
        });
        return allies;
    }

    // The aura's reach: 8 yards (Boundless Sanctity 12, Hallowed Footsteps 4); Consecrated Charge 4 more a while.
    float ParagonRadius(Player* player)
    {
        float radius = HasParagonMarker(player, MOD_BOUNDLESS_SANCTITY) ? BOUNDLESS_RADIUS
            : HasParagonMarker(player, MOD_HALLOWED_FOOTSTEPS) ? FOOTSTEPS_RADIUS : PARAGON_RADIUS;
        return radius + (Now() < StateOf(player).ChargeUntil ? CHARGE_RADIUS : 0.0f);
    }

    // The aura on, and the unit within it.
    bool InParagon(Player* player, Unit* unit)
    {
        return player->HasAura(SPELL_SANCTIFIED_PARAGON) && unit
            && player->IsWithinDistInMap(unit, ParagonRadius(player));
    }

    // Judgment on an enemy in the aura: a Holy hit of half a tick (Radiant Judgment a whole one; Bastion of Faith 50%
    // more threat), 6 sec apart. None while a healing or shielding Manifestation keeps the aura from dealing damage.
    void ParagonJudgment(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        if (HasParagonMarker(player, MOD_MERCIFUL_GROUND) || HasParagonMarker(player, MOD_SHELTER_OF_THE_PARAGON)
            || HasParagonMarker(player, MOD_HEALING_LIGHT))
            return;
        if (!InParagon(player, enemy) || !Ready(state.ParagonJudgmentAt, PARAGON_JUDGMENT_EVERY_MS))
            return;
        state.ParagonJudgmentAt = Now();
        float hit = state.ParagonOutput
            * (HasParagonMarker(player, MOD_RADIANT_JUDGMENT) ? RADIANT_JUDGMENT : PARAGON_JUDGMENT);
        Strike(player, enemy, SPELL_PARAGON_JUDGMENT, hit);
        if (HasParagonMarker(player, MOD_BASTION_OF_FAITH) && enemy->IsAlive() && enemy->CanHaveThreatList())
            enemy->AddThreat(player, hit * BASTION_THREAT, SPELL_SCHOOL_MASK_HOLY);
    }

    // A Holy Shock heal on an injured ally in the aura: 15% of it to another injured ally within 8 yards (8 sec
    // apart); Dawnward, that one also shielded for 20% of it (4 sec, 8 sec apart).
    void ParagonHolyShock(Player* player, Unit* ally, float heal)
    {
        State& state = StateOf(player);
        if (!InParagon(player, ally) || heal <= 0.0f || !Ready(state.ParagonShockAt, PARAGON_SHOCK_EVERY_MS))
            return;
        for (Unit* other : MostInjured(player, STAR_RANGE))
            if (other != ally && !other->IsFullHealth() && other->IsWithinDistInMap(ally, PARAGON_SHOCK_RANGE))
            {
                state.ParagonShockAt = Now();
                float second = heal * PARAGON_SHOCK_SHARE;
                Mend(player, other, SPELL_PARAGON_MEND, second);
                if (HasParagonMarker(player, MOD_DAWNWARD) && Ready(state.DawnwardAt, DAWNWARD_EVERY_MS))
                {
                    state.DawnwardAt = Now();
                    Ward(player, other, SPELL_DAWNWARD, second * DAWNWARD_SHARE);
                }
                return;
            }
    }

    // Shield of Righteousness on an enemy in the aura: an absorb of 3% of maximum health (Paragon's Aegis 4%), 4 sec,
    // 8 sec apart.
    void ParagonRighteous(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        if (!InParagon(player, enemy) || !Ready(state.RighteousAt, RIGHTEOUS_EVERY_MS))
            return;
        state.RighteousAt = Now();
        Ward(player, player, SPELL_RIGHTEOUS_WARD, float(player->CountPctFromMaxHealth(
            int32(HasParagonMarker(player, MOD_PARAGONS_AEGIS) ? AEGIS_PCT : RIGHTEOUS_PCT))));
    }

    // Consecrated Charge (Charge), Sanctuary March (Divine Shield), Healing Light (Flash Heal on the ally it heals);
    // Crusader Strike on an enemy in the aura: its next tick on that enemy doubled.
    void ParagonAbility(Player* player, Unit* target, uint32 firstRank, float heal)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_CRUSADER_STRIKE && target && InParagon(player, target))
            state.CrusadedEnemy = target->GetGUID();
        if (firstRank == SPELL_CHARGE && HasParagonMarker(player, MOD_CONSECRATED_CHARGE)
            && Ready(state.ConsecratedChargeAt, CHARGE_EVERY_MS))
        {
            state.ConsecratedChargeAt = Now();
            state.ChargeUntil = Now() + PARAGON_CHARGE_MS;
            state.ChargeTick = true;
        }
        if (firstRank == SPELL_DIVINE_SHIELD && HasParagonMarker(player, MOD_SANCTUARY_MARCH)
            && player->HasAura(SPELL_SANCTIFIED_PARAGON) && Ready(state.MarchAt, MARCH_EVERY_MS))
        {
            state.MarchAt = Now();
            state.FreeTicks = MARCH_TICKS;
        }
        if (firstRank == SPELL_FLASH_HEAL && HasParagonMarker(player, MOD_HEALING_LIGHT) && target && heal > 0.0f
            && target->GetGUID() == state.LightAlly && Ready(state.LightFlashAt, LIGHT_EVERY_MS))
        {
            state.LightFlashAt = Now();
            Mend(player, target, SPELL_PARAGON_MEND, heal * LIGHT_FLASH);
        }
    }

    // A second of the aura (90731's tick): its upkeep (1% of base mana, 0.75% with
    // Measured Devotion; the aura ends when it cannot be paid), then one pulse, through the Manifestation picked:
    // damage, a whole Consecration tick, 5% more for each other enemy in it (8% with Boundless Sanctity; up to 4), to
    // each enemy within 8 yards (12 with Boundless Sanctity, 4 and the footsteps' patches with Hallowed Footsteps;
    // an enemy once a pulse however many it stands in; Crusader Strike's enemy twice); or, at 40% of a tick, a heal
    // on the single most injured party member (Merciful Ground), or a shield every 5 sec on one (Shelter of the
    // Paragon).
    // Nothing a modifier makes sets off another; toggling neither pulses at once nor resets their timers.
    // false: the upkeep could not be paid (the aura's script ends it).
    bool SanctifiedGround(Player* player)
    {
        if (!player->IsAlive() || !ConsecrationRank(player))
            return true;
        State& state = StateOf(player);
        uint32 now = GameTime::GetGameTimeMS().count();

        bool devotion = HasParagonMarker(player, MOD_MEASURED_DEVOTION);
        int32 upkeep = std::max<int32>(1, int32(player->GetCreateMana() * UPKEEP_PCT / 100.0f
            * (devotion ? DEVOTION_UPKEEP : 1.0f)));
        if (state.FreeTicks)
            --state.FreeTicks;                      // Sanctuary March
        else
        {
            if (player->GetPower(POWER_MANA) < upkeep)
            {
                ChatHandler(player->GetSession()).SendSysMessage("|cffa335eeSanctified Paragon:|r out of mana.");
                return false;
            }
            player->ModifyPower(POWER_MANA, -upkeep);
        }

        bool boundless = HasParagonMarker(player, MOD_BOUNDLESS_SANCTITY);
        bool footsteps = HasParagonMarker(player, MOD_HALLOWED_FOOTSTEPS);
        float radius = ParagonRadius(player);

        // Moving or still (Seat of the Paragon, Hallowed Footsteps).
        Position here = player->GetPosition();
        bool moved = state.HasLastPosition && state.LastPosition.GetExactDist(&here) > MOVED;
        if (!state.HasLastPosition || moved)
            state.StillSince = now;
        if (moved && footsteps
            && (state.Trail.empty() || state.Trail.back().first.GetExactDist(&state.LastPosition) >= TRAIL_SPACING))
        {
            state.Trail.emplace_back(state.LastPosition, now);
            player->CastSpell(state.LastPosition.GetPositionX(), state.LastPosition.GetPositionY(),
                state.LastPosition.GetPositionZ(), SPELL_HALLOWED_FOOTSTEPS, true);
        }
        state.LastPosition = here;
        state.HasLastPosition = true;
        state.Trail.erase(std::remove_if(state.Trail.begin(), state.Trail.end(),
            [now](auto const& step) { return now - step.second >= TRAIL_MS; }), state.Trail.end());

        bool seated = HasParagonMarker(player, MOD_SEAT_OF_THE_PARAGON) && now - state.StillSince >= SEAT_MS;
        if (seated && !player->HasAura(SPELL_SEAT_OF_THE_PARAGON))
            player->AddAura(SPELL_SEAT_OF_THE_PARAGON, player);
        else if (!seated)
            player->RemoveAurasDueToSpell(SPELL_SEAT_OF_THE_PARAGON);

        float output = ParagonTick(player) * PARAGON_SHARE * (boundless ? BOUNDLESS_OUTPUT : 1.0f)
            * (seated ? SEAT_OUTPUT : 1.0f) * (devotion ? DEVOTION_OUTPUT : 1.0f);
        state.ParagonOutput = output;
        if (state.ChargeTick)
        {
            state.ChargeTick = false;
            output *= CHARGE_TICK;
        }

        // Merciful Ground (Healing Light: 75% of it): no damage; the single most injured party member within range
        // healed.
        bool light = HasParagonMarker(player, MOD_HEALING_LIGHT);
        if (HasParagonMarker(player, MOD_MERCIFUL_GROUND) || light)
        {
            for (Unit* ally : MostInjured(player, radius))
                if (!ally->IsFullHealth())
                {
                    int32 heal = std::max<int32>(1, int32(ParagonSupport(player, output, false)
                        * (light ? HEALING_LIGHT_SHARE : MERCIFUL_SHARE)));
                    player->CastCustomSpell(ally, SPELL_MERCIFUL_GROUND, &heal, nullptr, nullptr, true);
                    state.LightAlly = ally->GetGUID();
                    break;
                }
            return true;
        }

        // Shelter of the Paragon: no damage; every 5 sec one party member within range (the most injured) shielded,
        // one shield of the aura's at a time (the last one's goes), none on an ally another Paragon shields.
        if (HasParagonMarker(player, MOD_SHELTER_OF_THE_PARAGON))
        {
            if (now - state.LastShelter < SHELTER_MS)
                return true;
            for (Unit* ally : MostInjured(player, radius))
            {
                if (ally->HasAura(SPELL_SHELTER_OF_THE_PARAGON) && ally->GetGUID() != state.Sheltered)
                    continue;
                if (Unit* last = state.Sheltered ? ObjectAccessor::GetUnit(*player, state.Sheltered) : nullptr)
                    last->RemoveAurasDueToSpell(SPELL_SHELTER_OF_THE_PARAGON, player->GetGUID());
                int32 shield = std::max<int32>(1, int32(ParagonSupport(player, output, true) * SHELTER_TICKS));
                player->CastCustomSpell(ally, SPELL_SHELTER_OF_THE_PARAGON, &shield, nullptr, nullptr, true);
                Report(player, SPELL_SHELTER_OF_THE_PARAGON, 'A', shield);
                state.Sheltered = ally->GetGUID();
                state.LastShelter = now;
                break;
            }
            return true;
        }

        // Damage (Sanctified Condemnation, or no Manifestation yet): the enemies sanctified this second, the aura's
        // then the footsteps' (each once).
        std::vector<Unit*> enemies = EnemiesAround(player, player, radius);
        if (footsteps)
            for (auto const& step : state.Trail)
                for (Unit* enemy : EnemiesAround(player, player, player->GetExactDist(&step.first) + TRAIL_RADIUS))
                    if (enemy->GetExactDist(&step.first) <= TRAIL_RADIUS
                        && std::find(enemies.begin(), enemies.end(), enemy) == enemies.end())
                        enemies.push_back(enemy);

        bool condemnation = HasParagonMarker(player, MOD_SANCTIFIED_CONDEMNATION);
        bool weight = HasParagonMarker(player, MOD_WEIGHT_OF_THE_UNWORTHY);
        bool bastion = HasParagonMarker(player, MOD_BASTION_OF_FAITH);
        std::unordered_map<ObjectGuid, uint8> weighed;
        if (!enemies.empty())
            output *= 1.0f + (boundless ? BOUNDLESS_DENSITY : DENSITY)
                * float(std::min(DENSITY_MOST, enemies.size() - 1));
        for (Unit* enemy : enemies)
        {
            float amount = output;
            if (enemy->GetGUID() == state.CrusadedEnemy)
            {
                state.CrusadedEnemy.Clear();
                amount *= CRUSADER_TICK;
            }
            if (condemnation)
                if (Aura* condemned = enemy->GetAura(SPELL_CONDEMNATION, player->GetGUID()))
                    amount *= 1.0f + CONDEMNATION_PCT * condemned->GetStackAmount() / 100.0f;
            int32 damage = std::max<int32>(1, int32(amount));
            player->CastCustomSpell(enemy, SPELL_PARAGON_TICK, &damage, nullptr, nullptr, true);
            if (!enemy->IsAlive())
                continue;
            if (condemnation)
            {
                Aura* condemned = enemy->GetAura(SPELL_CONDEMNATION, player->GetGUID());
                if (!condemned)
                    condemned = player->AddAura(SPELL_CONDEMNATION, enemy);
                else if (condemned->GetStackAmount() < CONDEMNATION_STACKS)
                    condemned->ModStackAmount(1);
                if (condemned)
                    condemned->RefreshDuration();
            }
            // Weight of the Unworthy: slowed from the third damaging tick in a row, while it stays in the aura.
            if (weight)
            {
                auto itr = state.Weighed.find(enemy->GetGUID());
                uint8 ticks = uint8(std::min<uint32>((itr != state.Weighed.end() ? itr->second : 0) + 1, 255));
                weighed[enemy->GetGUID()] = ticks;
                if (ticks >= WEIGHT_TICKS)
                    player->CastSpell(enemy, SPELL_WEIGHT_OF_THE_UNWORTHY, true);
            }
            if (bastion && enemy->CanHaveThreatList())
                enemy->AddThreat(player, float(damage) * BASTION_THREAT, SPELL_SCHOOL_MASK_HOLY);
        }
        // Those not struck this second lose the count and the slow.
        for (auto const& [guid, ticks] : state.Weighed)
            if (!weighed.count(guid))
                if (Unit* enemy = ObjectAccessor::GetUnit(*player, guid))
                    enemy->RemoveAurasDueToSpell(SPELL_WEIGHT_OF_THE_UNWORTHY, player->GetGUID());
        state.Weighed = std::move(weighed);
        return true;
    }

    // ---- The Stormbound Conduit -------------------------------------------------------------------------------

    bool HasStormMarker(Unit* unit, uint8 modifier)
    {
        return unit && unit->HasAura(SPELL_STORM_MODIFIER_FIRST + modifier);
    }

    // The player's Lightning Shield (any rank): its proc effect.
    AuraEffect* Shield(Player* player)
    {
        return player->GetAuraEffect(SPELL_AURA_PROC_TRIGGER_SPELL, SPELLFAMILY_SHAMAN, LIGHTNING_SHIELD_FAMILY_FLAG, 0,
            0, player->GetGUID());
    }

    void Lasting(Player* player, Unit* unit, uint32 spellId, int32 ms, int32 const* amount);

    // (The rest of the Conduit, its charge and release, follows the Duelist's section: it needs the shapes and
    // summons defined on the way there.)

    // ---- Echoing Thunder ---------------------------------------------------------------------------------------

    bool HasThunderMarker(Unit* unit, uint8 modifier)
    {
        return unit && unit->HasAura(SPELL_THUNDER_MODIFIER_FIRST + modifier);
    }

    bool InArc(Position const& center, float facing, Position const& p, float halfArc);
    void PlaceDecals(Player* player, uint32 spellId, std::vector<Position> const& points);

    // The unit stands in the Hero's Thunderfield.
    bool InThunderfield(Player* player, Unit* unit)
    {
        State& state = StateOf(player);
        return state.FieldUntil && Now() < state.FieldUntil && state.FieldMap == player->GetMapId()
            && unit->GetExactDist2d(&state.FieldAt) <= THUNDERFIELD_RADIUS;
    }

    // The Hero stands in their own Consecration (any rank).
    bool InOwnConsecration(Player* player)
    {
        for (uint32 id = SPELL_CONSECRATION; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (DynamicObject* ground = player->GetDynObject(id);
                ground && player->GetExactDist2d(ground) <= ground->GetRadius())
                return true;
        return false;
    }

    // Thunder shown as it is: a stack of Thunder for each 1% of maximum health it holds, and Stormstep while it
    // holds any.
    void ShowThunder(Player* player)
    {
        State& state = StateOf(player);
        uint8 stacks = uint8(std::min(FIELD_HOLD_PCT, state.Thunder * 100.0f / float(player->GetMaxHealth())));
        if (state.Thunder <= 0.0f)
        {
            player->RemoveAurasDueToSpell(SPELL_THUNDER);
            player->RemoveAurasDueToSpell(SPELL_STORMSTEP);
            return;
        }
        if (!player->HasAura(SPELL_STORMSTEP))
            player->AddAura(SPELL_STORMSTEP, player);
        Aura* shown = player->GetAura(SPELL_THUNDER);
        if (!shown)
            shown = player->AddAura(SPELL_THUNDER, player);
        if (shown)
            shown->SetStackAmount(std::max<uint8>(1, stacks));
    }

    // Thunder charged by amount, up to 20% of maximum health (30% in the Thunderfield).
    void ChargeThunder(Player* player, float amount)
    {
        if (amount <= 0.0f)
            return;
        State& state = StateOf(player);
        float hold = float(player->GetMaxHealth())
            * (InThunderfield(player, player) ? FIELD_HOLD_PCT : THUNDER_HOLD_PCT) / 100.0f;
        state.Thunder = std::min(hold, state.Thunder + amount);
        ShowThunder(player);
    }

    void ClearThunder(Player* player)
    {
        StateOf(player).Thunder = 0.0f;
        ShowThunder(player);
    }

    // The blow of an attack the Hero dodged, parried or blocked: what it dealt with what was blocked or absorbed of
    // it, or (dodged, parried: nothing dealt) the attacker's swing as their armor would let it through.
    float ThunderBlow(Player* player, Unit* attacker, DamageInfo* damage)
    {
        if (damage)
            if (uint32 dealt = damage->GetDamage() + damage->GetAbsorb() + damage->GetResist() + damage->GetBlock())
                return float(dealt);
        uint32 swing = attacker->CalculateDamage(BASE_ATTACK, false, true);
        return float(Unit::CalcArmorReducedDamage(attacker, player, swing, nullptr, 0, BASE_ATTACK));
    }

    // An attack the Hero dodged or parried charges 27% of its blow, one they blocked 13% (Bulwark Thunder 22%); an
    // enemy other than their target's 40% as much; in their Consecration (Consecrated Storm) 30% more.
    void ThunderAvoided(Player* player, Unit* attacker, uint32 hitMask, DamageInfo* damage)
    {
        float share = 0.0f;
        if (hitMask & (PROC_HIT_DODGE | PROC_HIT_PARRY))
            share = CHARGE_AVOIDED;
        else if (hitMask & (PROC_HIT_BLOCK | PROC_HIT_FULL_BLOCK))
            share = HasThunderMarker(player, MOD_BULWARK_THUNDER) ? BULWARK_BLOCKED : CHARGE_BLOCKED;
        if (share <= 0.0f || !attacker || attacker == player)
            return;
        if (attacker->GetGUID() != player->GetTarget())
            share *= OTHERS_CHARGE;
        if (HasThunderMarker(player, MOD_CONSECRATED_STORM) && InOwnConsecration(player))
            share *= CONSECRATED_MORE;
        ChargeThunder(player, ThunderBlow(player, attacker, damage) * share);
    }

    // Stormstep: the Hero's dodge and parry chance against their target's attacks while Thunder holds any (hundredths
    // of a percent; Storm Reflexes 5% each).
    int32 StormstepChance(Player* player, Unit const* attacker)
    {
        if (StateOf(player).Thunder <= 0.0f || attacker->GetGUID() != player->GetTarget())
            return 0;
        return HasThunderMarker(player, MOD_STORM_REFLEXES) ? REFLEXES_CHANCE : STORMSTEP_CHANCE;
    }

    // The Thunderfield where the Hero stands (16 sec).
    void LayThunderfield(Player* player)
    {
        State& state = StateOf(player);
        uint32 until = Now() + THUNDERFIELD_MS;
        state.FieldUntil = until;
        state.FieldMap = player->GetMapId();
        state.FieldAt = player->GetPosition();
        PlaceDecals(player, SPELL_THUNDERFIELD, { state.FieldAt });
        if (DynamicObject* field = player->GetDynObject(SPELL_THUNDERFIELD))
            field->SetDuration(THUNDERFIELD_MS);    // the field's look lasts as long as it does
        player->m_Events.AddEventAtOffset([player, until]()
        {
            if (player->IsInWorld() && StateOf(player).FieldUntil == until)
                player->RemoveDynObject(SPELL_THUNDERFIELD);
        }, Milliseconds(THUNDERFIELD_MS));
    }

    // All the Thunder released as Thunder Ward (more: Revenge's options; Sheltering Reverberation 15% more), added to
    // what is left of the last (already tripled by rune power, as the new one is as it lands), 10 sec. Returns the
    // Thunder released.
    float ReleaseThunder(Player* player, float more)
    {
        State& state = StateOf(player);
        float thunder = state.Thunder;
        if (thunder <= 0.0f)
            return 0.0f;
        ClearThunder(player);
        float ward = thunder * more * (HasThunderMarker(player, MOD_SHELTERING_REVERBERATION) ? SHELTERING_WARD : 1.0f);
        if (AuraEffect* left = player->GetAuraEffect(SPELL_THUNDER_WARD, EFFECT_0, player->GetGUID()))
            ward += float(left->GetAmount()) / THUNDER_SHIELD_POWER;
        Ward(player, player, SPELL_THUNDER_WARD, ward);
        if (Aura* aura = player->GetAura(SPELL_THUNDER_WARD, player->GetGUID()))
        {
            aura->SetMaxDuration(THUNDER_WARD_MS);
            aura->SetDuration(THUNDER_WARD_MS);
        }
        return thunder;
    }

    void ThunderStrike(Player* player, Unit* target, float thunder, bool clap);

    // Revenge releases the Thunder with the strike on its target (Focused Peal: the ward 15% larger; Revenge of the
    // Storm 35% larger and 10 Rage, 8 sec apart). Earth Shield healing the Hero: Tidal Shield's 8% of it as Thunder
    // (6 sec apart).
    void ThunderAbility(Player* player, Unit* target, uint32 firstRank, int32 heal)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_EARTH_SHIELD_HEAL)
        {
            if (target == player && heal > 0 && HasThunderMarker(player, MOD_TIDAL_SHIELD)
                && Ready(state.TidalShieldAt, TIDAL_SHIELD_EVERY_MS))
            {
                state.TidalShieldAt = Now();
                ChargeThunder(player, float(heal) * TIDAL_SHIELD_SHARE);
            }
            return;
        }
        if (firstRank != SPELL_REVENGE)
            return;
        float more = HasThunderMarker(player, MOD_FOCUSED_PEAL) ? FOCUSED_WARD : 1.0f;
        if (HasThunderMarker(player, MOD_REVENGE_OF_THE_STORM))
        {
            more *= STORM_REVENGE_WARD;
            if (Ready(state.StormRageAt, STORM_REVENGE_EVERY_MS))
            {
                state.StormRageAt = Now();
                player->ModifyPower(POWER_RAGE, STORM_REVENGE_RAGE);
            }
        }
        ThunderStrike(player, target, ReleaseThunder(player, more), false);
    }

    // Each Lightning Shield orb an enemy's hit takes (Stormheart): 1% of maximum health of Thunder, 3 sec apart.
    void ThunderOrb(Player* player)
    {
        State& state = StateOf(player);
        if (!HasThunderMarker(player, MOD_STORMHEART) || !Ready(state.StormheartAt, STORMHEART_EVERY_MS))
            return;
        state.StormheartAt = Now();
        ChargeThunder(player, float(player->GetMaxHealth()) * STORMHEART_PCT / 100.0f);
    }

    // The release's Thunder Strike, Nature damage: Revenge's on its target, 50% of attack power plus 50% of the
    // Thunder released (Commanding Thunder: twice the threat, 10% more, and the target deals the Hero 3% less for 6
    // sec); Thunder Clap's on every enemy within its reach, the Hero's target first, up to 5, 25% plus 25%
    // (Reverberating Impact: 50% of the Thunder, up to 8). Deafening Peal, Flame Echo and Frost Echo on those struck.
    void ThunderStrike(Player* player, Unit* target, float thunder, bool clap)
    {
        ObjectGuid me = player->GetGUID();
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK) * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE);
        bool reverberating = clap && HasThunderMarker(player, MOD_REVERBERATING_IMPACT);
        bool commanding = !clap && HasThunderMarker(player, MOD_COMMANDING_THUNDER);
        float damage = clap ? ap * CLAP_AP + thunder * (reverberating ? REVERBERATING_SHARE : CLAP_SHARE)
            : (ap * STRIKE_AP + thunder * STRIKE_SHARE) * (commanding ? COMMANDING_MORE : 1.0f);

        std::vector<Unit*> targets;
        if (!clap)
        {
            if (target && target->IsAlive() && player->IsValidAttackTarget(target))
                targets.push_back(target);
        }
        else
        {
            std::size_t most = reverberating ? REVERBERATING_TARGETS : CLAP_TARGETS;
            std::vector<Unit*> around = EnemiesAround(player, player, CLAP_RADIUS);
            Unit* selected = player->GetSelectedUnit();
            if (selected && std::find(around.begin(), around.end(), selected) != around.end())
                targets.push_back(selected);
            for (Unit* enemy : around)
                if (enemy != selected && targets.size() < most)
                    targets.push_back(enemy);
            if (thunder > 0.0f)
                player->CastSpell(player, SPELL_THUNDER_STRIKE_BURST, true);
        }

        for (Unit* enemy : targets)
        {
            int32 points = std::max<int32>(1, int32(damage));
            player->CastCustomSpell(enemy, SPELL_THUNDER_STRIKE, &points, nullptr, nullptr, true);
            if (!enemy->IsAlive())
                continue;
            if (commanding)
            {
                if (enemy->CanHaveThreatList())
                    enemy->AddThreat(player, float(points) * COMMANDING_THREAT, SPELL_SCHOOL_MASK_NATURE);
                Lasting(player, enemy, SPELL_COMMANDING_THUNDER, COMMANDING_MS, nullptr);
            }
            if (HasThunderMarker(player, MOD_DEAFENING_PEAL))
                Lasting(player, enemy, SPELL_DEAFENING_PEAL, DEAFENING_PEAL_MS, nullptr);
            if (HasThunderMarker(player, MOD_FLAME_ECHO) && enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
                AddDot(player, enemy, SPELL_FLAME_ECHO, float(points) * FLAME_ECHO_SHARE, FLAME_ECHO_MS);
            if (HasThunderMarker(player, MOD_FROST_ECHO) && enemy->HasAura(SPELL_FROST_FEVER, me))
            {
                Strike(player, enemy, SPELL_FROST_ECHO, player->GetTotalAttackPowerValue(BASE_ATTACK)
                    * FROST_ECHO_AP * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST));
                Lasting(player, enemy, SPELL_FROST_ECHO_SLOW, FROST_ECHO_MS, nullptr);
            }
        }
    }

    // Thunder Clap: Rolling Front's charge, the Thunder released with the strike on those about the Hero, then the
    // Thunderfield laid.
    void ThunderClap(Player* player)
    {
        if (HasThunderMarker(player, MOD_ROLLING_FRONT))
            ChargeThunder(player, float(player->GetMaxHealth()) * ROLLING_FRONT_PCT / 100.0f);
        ThunderStrike(player, nullptr, ReleaseThunder(player, 1.0f), true);
        LayThunderfield(player);
    }

    // The share of an enemy's damage the Hero takes: Commanding Thunder's 3% less from Revenge's target, Deafening
    // Impact's 4% less physical from their Thunder Clap's victims.
    float ThunderTakenShare(Player* player, Unit* attacker, SpellSchoolMask school)
    {
        float share = 1.0f;
        if (attacker->HasAura(SPELL_COMMANDING_THUNDER, player->GetGUID()))
            share *= 1.0f - COMMANDING_LESS_PCT / 100.0f;
        if ((school & SPELL_SCHOOL_MASK_NORMAL) && HasThunderMarker(player, MOD_DEAFENING_IMPACT)
            && attacker->GetAuraOfRankedSpell(SPELL_THUNDER_CLAP, player->GetGUID()))
            share *= 1.0f - DEAFENING_IMPACT_LESS_PCT / 100.0f;
        return share;
    }

    // ---- Healing runes: the Wellspring, the Wandering Mist ------------------------------------------------------

    bool HasWellMarker(Unit* unit, uint8 modifier)
    {
        return unit && unit->HasAura(SPELL_WELLSPRING_MODIFIER_FIRST + modifier);
    }

    bool HasMistMarker(Unit* unit, uint8 modifier)
    {
        return unit && unit->HasAura(SPELL_MIST_MODIFIER_FIRST + modifier);
    }

    // The Hero and their party or raid members alive and injured within range of center, but except, most injured
    // first.
    std::vector<Unit*> InjuredAllies(Player* player, WorldObject* center, float range, Unit* except)
    {
        std::vector<Unit*> allies;
        auto consider = [&](Player* ally)
        {
            if (ally != except && ally->IsAlive() && !ally->IsFullHealth() && ally->IsInMap(player)
                && ally->IsWithinDistInMap(center, range))
                allies.push_back(ally);
        };
        consider(player);
        if (Group* group = player->GetGroup())
            for (GroupReference* ref = group->GetFirstMember(); ref; ref = ref->next())
                if (Player* member = ref->GetSource(); member && member != player)
                    consider(member);
        std::sort(allies.begin(), allies.end(), [](Unit* a, Unit* b) { return a->GetHealthPct() < b->GetHealthPct(); });
        return allies;
    }

    // A heal's effective share on the ally now (no overhealing).
    int32 Effective(Unit* ally, int32 amount)
    {
        return std::max<int32>(0, std::min<int32>(amount, int32(ally->GetMaxHealth() - ally->GetHealth())));
    }

    // An absorb or heal over time of the Hero's on the ally, refreshed rather than stacked.
    void Refresh(Player* player, Unit* ally, uint32 spellId, int32 amount)
    {
        if (amount <= 0)
            return;
        ally->RemoveAurasDueToSpell(spellId, player->GetGUID());
        player->CastCustomSpell(ally, spellId, &amount, nullptr, nullptr, true);
        bool shield = spellId == SPELL_TIDAL_SHELTER || spellId == SPELL_JADE_SHELTER
            || spellId == SPELL_EARTHEN_COCOON;
        Report(player, spellId, shield ? 'A' : 'H', amount);
    }

    bool HasEarthShield(Player* player, Unit* unit)
    {
        for (uint32 id = SPELL_EARTH_SHIELD; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (unit->HasAura(id, player->GetGUID()))
                return true;
        return false;
    }

    float WellPower(Player* player)
    {
        return float(player->SpellBaseHealingBonusDone(SPELL_SCHOOL_MASK_NATURE));
    }

    // The Wellspring on the ally (the Hero's), else nullptr.
    Aura* WellOn(Player* player, Unit* ally)
    {
        return ally ? ally->GetAura(SPELL_WELLSPRING_MARK, player->GetGUID()) : nullptr;
    }

    // The Wellspring's bearer while it lasts, else nullptr.
    Unit* WellBearer(Player* player)
    {
        State& state = StateOf(player);
        Unit* bearer = state.WellBearer ? ObjectAccessor::GetUnit(*player, state.WellBearer) : nullptr;
        return bearer && bearer->IsInMap(player) && WellOn(player, bearer) ? bearer : nullptr;
    }

    // The most the Wellspring holds: 300% of spell power (Lasting Spring: 30% more).
    float WellMost(Player* player)
    {
        return WellPower(player) * WELL_MOST_POWER
            * (HasWellMarker(player, MOD_LASTING_SPRING) ? LASTING_MOST : 1.0f);
    }

    // What the Wellspring holds, shown on its mark (the dummy's amount).
    void ShowWell(Player* player)
    {
        if (Aura* well = WellOn(player, WellBearer(player)))
            if (AuraEffect* effect = well->GetEffect(EFFECT_0))
                effect->ChangeAmount(int32(StateOf(player).WellStored));
    }

    // Riptide on an ally: the Wellspring there for 20 sec (renewed), moved off its last bearer with what it holds.
    void PlaceWell(Player* player, Unit* ally)
    {
        State& state = StateOf(player);
        if (Unit* old = state.WellBearer ? ObjectAccessor::GetUnit(*player, state.WellBearer) : nullptr; old != ally)
            if (old)
                old->RemoveAurasDueToSpell(SPELL_WELLSPRING_MARK, player->GetGUID());
        Aura* well = WellOn(player, ally);
        if (!well)
            well = player->AddAura(SPELL_WELLSPRING_MARK, ally);
        if (!well)
            return;
        well->SetMaxDuration(WELL_MS);
        well->SetDuration(WELL_MS);
        state.WellBearer = ally->GetGUID();
        ShowWell(player);
    }

    // One release's heal on an ally and its Undertow (Tidal Shelter, Renewing Current, Shielded Spring), Deep
    // Current and Widening Waters.
    void WellHeal(Player* player, Unit* from, Unit* ally, float amount)
    {
        ObjectGuid me = player->GetGUID();
        if (HasWellMarker(player, MOD_DEEP_CURRENT))
            amount *= ally->GetHealthPct() < DEEP_CURRENT_BELOW_PCT ? DEEP_CURRENT : DEEP_CURRENT_ABOVE;
        int32 heal = std::max<int32>(1, int32(amount));
        int32 effective = Effective(ally, heal);
        if (from != ally)
            from->CastSpell(ally, SPELL_WELLSPRING_JUMP, true);
        player->CastCustomSpell(ally, SPELL_WELLSPRING_HEAL, &heal, nullptr, nullptr, true);
        if (HasWellMarker(player, MOD_WIDENING_WATERS))
            Refresh(player, ally, SPELL_WIDENING_WATERS,
                std::max<int32>(1, int32(WellPower(player) * WIDENING_POWER / WIDENING_TICKS)));
        if (effective <= 0)
            return;
        if (HasWellMarker(player, MOD_TIDAL_SHELTER))
            Refresh(player, ally, SPELL_TIDAL_SHELTER, int32(effective * UNDERTOW_SHARE));
        if (HasWellMarker(player, MOD_RENEWING_CURRENT))
            Refresh(player, ally, SPELL_RENEWING_CURRENT,
                int32(TickBeforeHealingDone(player, effective * UNDERTOW_SHARE / UNDERTOW_TICKS)));
        if (HasWellMarker(player, MOD_SHIELDED_SPRING) && ally->GetAuraOfRankedSpell(SPELL_POWER_WORD_SHIELD, me))
            Refresh(player, ally, SPELL_SHIELDED_SPRING, int32(effective * SHIELDED_SHARE));
    }

    // The Wellspring's own heals (they never fill it).
    bool WellOwnHeal(uint32 spellId)
    {
        return spellId == SPELL_WELLSPRING_HEAL || spellId == SPELL_RENEWING_CURRENT
            || spellId == SPELL_FLOWING_WATERS || spellId == SPELL_WIDENING_WATERS || spellId == SPELL_RIPTIDE_SPRING;
    }

    // A heal of the Hero's on the bearer (healed: what it healed, no overhealing) fills the Wellspring with 60% of
    // it (Renewing Spring: their Renew three times as much). Overflow: what it cannot hold, 70% of it to the most
    // injured other ally at once.
    void WellFill(Player* player, Unit* bearer, uint32 firstRank, float healed)
    {
        if (healed <= 0.0f)
            return;
        float more = healed * WELL_FILL;
        if (firstRank == SPELL_RENEW && HasWellMarker(player, MOD_RENEWING_SPRING))
            more *= RENEWING_FILL;
        State& state = StateOf(player);
        float room = std::max(0.0f, WellMost(player) - state.WellStored);
        state.WellStored += std::min(more, room);
        ShowWell(player);
        if (more > room && HasWellMarker(player, MOD_WELL_OVERFLOW))
        {
            std::vector<Unit*> others = InjuredAllies(player, bearer, WELL_RANGE, bearer);
            if (!others.empty())
                WellHeal(player, bearer, others.front(), (more - room) * OVERFLOW_SHARE);
        }
    }

    // A Riptide or Holy Shock of the Hero's (direct): Riptide places the Wellspring there, charges the next release
    // and Riptide Spring; Holy Shock's heal on the bearer, Guided Current.
    void WellTouch(Player* player, Unit* ally, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_RIPTIDE)
        {
            PlaceWell(player, ally);
            if (!WellOn(player, ally))
                return;
            state.WellRiptideUntil = Now() + WELL_CHARGE_MS;
            if (HasWellMarker(player, MOD_RIPTIDE_SPRING) && Ready(state.RiptideSpringAt, RIPTIDE_SPRING_EVERY_MS))
            {
                std::vector<Unit*> others = InjuredAllies(player, ally, RIPTIDE_SPRING_RANGE, ally);
                if (!others.empty())
                {
                    state.RiptideSpringAt = Now();
                    Mend(player, others.front(), SPELL_RIPTIDE_SPRING, WellPower(player) * RIPTIDE_SPRING_POWER);
                }
            }
        }
        else if (firstRank == SPELL_HOLY_SHOCK_HEAL && ally == WellBearer(player)
            && HasWellMarker(player, MOD_GUIDED_CURRENT))
            state.GuidedUntil = Now() + GUIDED_MS;
    }

    // Each tick of the Hero with the Wellspring: Flowing Waters every 6 sec; out of combat the store drains.
    void WellTick(Player* player)
    {
        State& state = StateOf(player);
        if (!player->IsInCombat() && state.WellStored > 0.0f)
        {
            state.WellStored = 0.0f;
            ShowWell(player);
        }
        Unit* bearer = WellBearer(player);
        if (!bearer || !HasWellMarker(player, MOD_FLOWING_WATERS) || !player->IsInCombat()
            || !Ready(state.FlowingAt, FLOWING_EVERY_MS))
            return;
        std::vector<Unit*> allies = InjuredAllies(player, bearer, FLOWING_RANGE_WELL, bearer);
        if (allies.empty())
            return;
        state.FlowingAt = Now();
        Mend(player, allies.front(), SPELL_FLOWING_WATERS, WellPower(player) * FLOWING_POWER);
    }

    // Chain Heal on the bearer releases the Wellspring: to the most injured other ally within 12.5 yards (Widening
    // Waters 18, Long Reach 20), at most 150% of spell power each, then on to the next, up to 3; what is left stays
    // (no one injured: nothing spent). Riptide's charge 20% more; Long Reach 20% more; Split Tributary 30% more, no
    // ally more than half; Concentrated Current the first 30% more; Guided Current one more ally for 25%.
    void ReleaseWell(Player* player, Unit* bearer)
    {
        State& state = StateOf(player);
        float range = HasWellMarker(player, MOD_LONG_REACH) ? LONG_REACH
            : HasWellMarker(player, MOD_WIDENING_WATERS) ? WIDENING_RANGE : WELL_RANGE;
        std::vector<Unit*> allies = InjuredAllies(player, bearer, range, bearer);
        if (allies.empty() || state.WellStored <= 0.0f)
            return;
        float amount = state.WellStored;
        state.WellStored = 0.0f;
        if (HasWellMarker(player, MOD_LONG_REACH))
            amount *= LONG_REACH_MORE;
        if (state.WellRiptideUntil && Now() < state.WellRiptideUntil)
            amount *= WELL_RIPTIDE;
        state.WellRiptideUntil = 0;
        bool split = HasWellMarker(player, MOD_SPLIT_TRIBUTARY);
        if (split)
            amount *= SPLIT_MORE;
        bool guided = state.GuidedUntil && Now() < state.GuidedUntil;
        state.GuidedUntil = 0;
        float each = WellPower(player) * WELL_FLOW_EACH;
        float left = amount;
        std::size_t reached = 0;
        for (Unit* ally : allies)
        {
            if (reached >= WELL_FLOW_ALLIES || left <= 0.0f)
                break;
            float give = std::min(left, each);
            if (split)
                give = std::min(give, amount / 2.0f);
            bool first = reached == 0 && HasWellMarker(player, MOD_CONCENTRATED_CURRENT);
            WellHeal(player, bearer, ally, give * (first ? CONCENTRATED_CURRENT : 1.0f));
            left -= give;
            ++reached;
        }
        state.WellStored = std::min(WellMost(player), std::max(0.0f, left));
        if (guided && allies.size() > reached)
            WellHeal(player, bearer, allies[reached], amount * GUIDED_SHARE);
        ShowWell(player);
    }

    // The first effect of any rank of a spell's aura of the caster's on the unit (the Monk's spells have ranks).
    AuraEffect* RankedEffect(Unit* unit, uint32 firstRank, ObjectGuid caster)
    {
        Aura* aura = unit->GetAuraOfRankedSpell(firstRank, caster);
        return aura ? aura->GetEffect(EFFECT_0) : nullptr;
    }

    // Soothing Mist's channel target, while the Hero channels it.
    Unit* MistChannelTarget(Player* player)
    {
        Spell* channel = player->GetCurrentSpell(CURRENT_CHANNELED_SPELL);
        if (!channel || channel->m_spellInfo->GetFirstRankSpell()->Id != SPELL_SOOTHING_MIST)
            return nullptr;
        return ObjectAccessor::GetUnit(*player, player->GetGuidValue(UNIT_FIELD_CHANNEL_OBJECT));
    }

    // The most injured ally within 20 yards of the channel target, not the target.
    Unit* SecondaryAlly(Player* player, Unit* channelTarget)
    {
        std::vector<Unit*> allies = InjuredAllies(player, channelTarget, SECONDARY_RANGE, channelTarget);
        return allies.empty() ? nullptr : allies.front();
    }

    // One Wandering Mist's heal on the ally, and what follows it: Renewing Mist, Tidal Mist, Lingering Mist, Jade
    // Shelter, Earthen Cocoon.
    void MistHeal(Player* player, Unit* ally, float raw)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        int32 amount = std::max<int32>(1, int32(raw));
        int32 effective = Effective(ally, amount);
        bool low = ally->GetHealthPct() < COCOON_BELOW_PCT;
        player->CastCustomSpell(ally, SPELL_WANDERING_MIST, &amount, nullptr, nullptr, true);
        if (HasMistMarker(player, MOD_RENEWING_MIST) && Ready(state.RenewingMistAt, RENEWING_MIST_EVERY_MS))
            if (Aura* renew = ally->GetAuraOfRankedSpell(SPELL_RENEW, me))
            {
                state.RenewingMistAt = Now();
                ExtendAura(renew, MIST_RENEW_MS, MIST_RENEW_MOST_MS);
            }
        if (HasMistMarker(player, MOD_LINGERING_MIST))
            Refresh(player, ally, SPELL_LINGERING_MIST, std::max<int32>(1,
                int32(TickBeforeHealingDone(player, raw * MIST_LINGERING_SHARE / MIST_LINGERING_TICKS))));
        if (effective <= 0)
            return;
        if (HasMistMarker(player, MOD_TIDAL_MIST) && ally->GetAuraOfRankedSpell(SPELL_RIPTIDE, me)
            && Ready(state.TidalMistAt, TIDAL_MIST_EVERY_MS))
        {
            std::vector<Unit*> others = InjuredAllies(player, ally, TIDAL_MIST_RANGE, ally);
            if (!others.empty())
            {
                state.TidalMistAt = Now();
                int32 heal = std::max<int32>(1, int32(effective * TIDAL_MIST_SHARE));
                player->CastCustomSpell(others.front(), SPELL_TIDAL_MIST, &heal, nullptr, nullptr, true);
            }
        }
        if (HasMistMarker(player, MOD_JADE_SHELTER))
            Refresh(player, ally, SPELL_JADE_SHELTER, std::max<int32>(1, int32(effective * JADE_SHELTER_SHARE)));
        if (HasMistMarker(player, MOD_EARTHEN_COCOON) && low)
            Refresh(player, ally, SPELL_EARTHEN_COCOON, std::max<int32>(1, int32(effective * EARTHEN_COCOON_SHARE)));
    }

    // The Wandering Mist's own heals, and Vivify's splash (they never spill).
    bool MistOwnHeal(uint32 spellId)
    {
        return spellId == SPELL_WANDERING_MIST || spellId == SPELL_LESSER_ENVELOPING_MIST
            || spellId == SPELL_ROLLING_MIST || spellId == SPELL_TIDAL_MIST || spellId == SPELL_LINGERING_MIST
            || spellId == SPELL_VIVIFY_SPLASH;
    }

    // A heal of the Hero's on their Soothing Mist target while they channel it (heal: as it landed, before
    // overhealing) spills over: a Wandering Mist of 60% of it to the most injured other ally within 20 yards of the
    // target (Flowing Currents: 30, and on to one more for 20%; Drifting Mist: 2 allies, 60% each); 15% more on the
    // Hero's Renew target (Renewing Breath: 60%), 60% more below half health (Gathering Mists); Holy Thread's Holy
    // Shock twice as much.
    void Wander(Player* player, Unit* channelTarget, uint32 firstRank, float heal)
    {
        if (firstRank == SPELL_HOLY_SHOCK_HEAL && HasMistMarker(player, MOD_HOLY_THREAD))
            heal *= HOLY_THREAD_MORE;
        bool flowing = HasMistMarker(player, MOD_FLOWING_CURRENTS);
        std::vector<Unit*> allies = InjuredAllies(player, channelTarget, flowing ? FLOWING_RANGE : WANDER_RANGE,
            channelTarget);
        bool drifting = HasMistMarker(player, MOD_DRIFTING_MIST);
        std::size_t reach = drifting ? 2 : 1;
        for (std::size_t i = 0; i < allies.size() && i < reach; ++i)
        {
            Unit* ally = allies[i];
            float amount = heal * WANDER_SHARE * (drifting ? DRIFTING_SHARE : 1.0f);
            if (ally->GetAuraOfRankedSpell(SPELL_RENEW, player->GetGUID()))
                amount *= HasMistMarker(player, MOD_RENEWING_BREATH) ? BREATH_RENEW : MIST_RENEW;
            if (HasMistMarker(player, MOD_GATHERING_MISTS) && ally->GetHealthPct() < GATHERING_BELOW_PCT)
                amount *= GATHERING_MISTS;
            MistHeal(player, ally, amount);
            if (flowing && allies.size() > reach + i)
                MistHeal(player, allies[reach + i], amount * FLOWING_JUMP);
        }
    }

    // Holy Shock (Holy Thread) or Chain Heal (Chain of Jade, once every 8 sec) begun on the Soothing Mist target:
    // woven into the channel (true: cast at once, the channel kept).
    bool MistWeave(Player* player, Unit* target, uint32 firstRank)
    {
        if (!target || target != MistChannelTarget(player))
            return false;
        if (firstRank == SPELL_HOLY_SHOCK)
            return HasMistMarker(player, MOD_HOLY_THREAD);
        State& state = StateOf(player);
        if (firstRank != SPELL_CHAIN_HEAL || !HasMistMarker(player, MOD_CHAIN_OF_JADE)
            || !Ready(state.ChainOfJadeAt, CHAIN_OF_JADE_EVERY_MS))
            return false;
        state.ChainOfJadeAt = Now();
        return true;
    }

    // ---- Shared by the runes below ----------------------------------------------------------------------------

    uint32 Now()
    {
        return GameTime::GetGameTimeMS().count();
    }

    bool Marked(Unit* unit, uint32 first, uint8 modifier)
    {
        return unit && unit->HasAura(first + modifier);
    }

    Position Toward(Position const& from, float angle, float distance)
    {
        return Position(from.GetPositionX() + distance * std::cos(angle),
            from.GetPositionY() + distance * std::sin(angle), from.GetPositionZ(), angle);
    }

    // In the plane: from p to the segment a..b.
    float SegmentDist(Position const& p, Position const& a, Position const& b)
    {
        float dx = b.GetPositionX() - a.GetPositionX(), dy = b.GetPositionY() - a.GetPositionY();
        float length = dx * dx + dy * dy;
        float t = length > 0.0f ? ((p.GetPositionX() - a.GetPositionX()) * dx
            + (p.GetPositionY() - a.GetPositionY()) * dy) / length : 0.0f;
        t = std::clamp(t, 0.0f, 1.0f);
        float x = a.GetPositionX() + t * dx - p.GetPositionX(), y = a.GetPositionY() + t * dy - p.GetPositionY();
        return std::sqrt(x * x + y * y);
    }

    bool InArc(Position const& center, float facing, Position const& p, float halfArc)
    {
        float diff = std::fabs(Position::NormalizeOrientation(center.GetAngle(&p) - facing));
        return std::min(diff, float(2 * M_PI) - diff) <= halfArc;
    }

    // A stretch of ground: a line From..To HalfWidth either side, or a cone at From, Radius long, Arc either side of
    // Facing (a circle at Arc pi).
    struct Shape
    {
        bool Cone = false;
        Position From, To;
        float Facing = 0.0f, HalfWidth = 0.0f, Radius = 0.0f, Arc = float(M_PI);

        bool Holds(Unit* unit) const
        {
            float reach = unit->GetCombatReach() * 0.5f;
            Position at = unit->GetPosition();
            if (Cone)
                return From.GetExactDist2d(&at) <= Radius + reach && InArc(From, Facing, at, Arc);
            return SegmentDist(at, From, To) <= HalfWidth + reach;
        }

        float Extent() const
        {
            return Cone ? Radius : From.GetExactDist2d(&To) + HalfWidth;
        }

        // Where its look lies: patches along the line, or across the cone.
        std::vector<Position> Points(float spacing) const
        {
            std::vector<Position> points;
            if (Cone)
            {
                if (Arc >= float(M_PI) - 0.01f)
                    return { From };
                for (int32 i = -2; i <= 2; ++i)
                    points.push_back(Toward(From, Facing + Arc * i / 2.5f, Radius * 0.6f));
                return points;
            }
            float length = From.GetExactDist2d(&To);
            uint32 count = std::max<uint32>(1, uint32(length / spacing) + 1);
            float angle = From.GetAngle(&To);
            for (uint32 i = 0; i < count; ++i)
                points.push_back(Toward(From, angle, count > 1 ? length * i / (count - 1) : 0.0f));
            return points;
        }
    };

    Shape Circle(Position const& at, float radius)
    {
        Shape shape;
        shape.Cone = true;
        shape.From = at;
        shape.Radius = radius;
        return shape;
    }

    // The enemies the Hero may hit within the shape, nearest the Hero first, up to cap.
    std::vector<Unit*> EnemiesIn(Player* player, Shape const& shape, std::size_t cap)
    {
        float reach = player->GetExactDist2d(&shape.From) + shape.Extent() + 5.0f;
        std::vector<Unit*> found;
        for (Unit* enemy : EnemiesAround(player, player, reach))
        {
            if (found.size() >= cap)
                break;
            if (shape.Holds(enemy))
                found.push_back(enemy);
        }
        return found;
    }

    // A look on the ground: spellId's patches at each point (its earlier ones gone), each on the ground there.
    void PlaceDecals(Player* player, uint32 spellId, std::vector<Position> const& points)
    {
        player->RemoveDynObject(spellId);
        for (Position const& point : points)
        {
            float z = point.GetPositionZ();
            player->UpdateGroundPositionZ(point.GetPositionX(), point.GetPositionY(), z);
            player->CastSpell(point.GetPositionX(), point.GetPositionY(), z, spellId, true);
        }
    }

    // The runes' damage over time: a periodic dummy whose tick (keyed by target, spell and caster) the script keeps
    // and deals each second as its own spell's damage (spell_titan_rune_dot), not the aura's amount.
    using DotKey = std::tuple<ObjectGuid, uint32, ObjectGuid>;
    std::map<DotKey, int32> dotTicks;

    uint32 DotDamageSpell(uint32 spellId)
    {
        switch (spellId)
        {
            case SPELL_GRAVE_PESTILENCE: return SPELL_GRAVE_PESTILENCE_TICK;
            case SPELL_WAKE_BLEED: return SPELL_WAKE_BLEED_TICK;
            case SPELL_HOLLOW_FLAY: return SPELL_HOLLOW_FLAY_TICK;
            case SPELL_OPEN_WOUND: return SPELL_OPEN_WOUND_TICK;
            case SPELL_GHOSTFANG: return SPELL_GHOSTFANG_TICK;
            case SPELL_ARCANE_ECHO: return SPELL_ARCANE_ECHO_TICK;
            case SPELL_FROST_WOUND: return SPELL_FROST_WOUND_TICK;
            case SPELL_CLINGING_EMBERS: return SPELL_CLINGING_EMBERS_TICK;
            case SPELL_LUNAR_WOUND: return SPELL_LUNAR_WOUND_TICK;
            case SPELL_ASTRAL_RUPTURE: return SPELL_ASTRAL_RUPTURE_TICK;
            case SPELL_CONDUIT_AFTERSHOCK: return SPELL_CONDUIT_AFTERSHOCK_TICK;
            case SPELL_PHOENIX_BURN: return SPELL_PHOENIX_BURN_TICK;
            case SPELL_FLAME_ECHO: return SPELL_FLAME_ECHO_TICK;
            case SPELL_LINGERING_TORMENT: return SPELL_LINGERING_TORMENT_TICK;
            case SPELL_ICY_WOUND: return SPELL_ICY_WOUND_TICK;
            case SPELL_RENDING_IMPACT: return SPELL_RENDING_IMPACT_TICK;
            case SPELL_PHANTOM_WOUND: return SPELL_PHANTOM_WOUND_TICK;
            case SPELL_RENDING_MAUL: return SPELL_RENDING_MAUL_TICK;
            case SPELL_CORRUPTED_BLADE: return SPELL_CORRUPTED_BLADE_TICK;
            case SPELL_CINDER_WOUND: return SPELL_CINDER_WOUND_TICK;
            case SPELL_CINDER_WOUND_SPREAD: return SPELL_CINDER_WOUND_TICK;
            case SPELL_WINTER_WOUND: return SPELL_WINTER_WOUND_TICK;
            case SPELL_BLAZING_BLEED: return SPELL_BLAZING_BLEED_TICK;
            case SPELL_FROSTBITE: return SPELL_FROSTBITE_TICK;
            case SPELL_BLOODIED_CRESCENDO: return SPELL_BLOODIED_CRESCENDO_TICK;
            case SPELL_BLIGHTED_BURST: return SPELL_BLIGHTED_BURST_TICK;
            case SPELL_RENDING_RECALL: return SPELL_RENDING_RECALL_TICK;
            case SPELL_BLEEDING_SENTENCE: return SPELL_BLEEDING_SENTENCE_TICK;
            case SPELL_BURNING_SENTENCE: return SPELL_BURNING_SENTENCE_TICK;
            case SPELL_COILING_DRAGON: return SPELL_COILING_DRAGON_TICK;
            default: return 0;
        }
    }

    void SetDotTick(Unit* caster, Unit* target, uint32 spellId, int32 tick)
    {
        dotTicks[{ target->GetGUID(), spellId, caster->GetGUID() }] = std::max(1, tick);
    }

    // A spell of the Hero's on the unit for ms (its own duration the longest it can last). A damage over time
    // already there keeps ticking on its own time: its tick and duration are renewed.
    void Lasting(Player* player, Unit* unit, uint32 spellId, int32 ms, int32 const* amount = nullptr)
    {
        if (amount)
            Report(player, spellId, DotDamageSpell(spellId) ? 'D' : spellId == SPELL_CRIMSON_WARD ? 'A'
                : spellId == SPELL_GRAVE_CHILL ? 'S' : 'H', *amount);
        if (DotDamageSpell(spellId) && amount)
        {
            SetDotTick(player, unit, spellId, *amount);
            if (Aura* aura = unit->GetAura(spellId, player->GetGUID()))
            {
                aura->SetMaxDuration(std::max(aura->GetMaxDuration(), ms));
                aura->SetDuration(ms);
                return;
            }
        }
        unit->RemoveAurasDueToSpell(spellId, player->GetGUID());
        if (amount)
            player->CastCustomSpell(unit, spellId, amount, nullptr, nullptr, true);
        else
            player->CastSpell(unit, spellId, true);
        if (Aura* aura = unit->GetAura(spellId, player->GetGUID()))
        {
            aura->SetMaxDuration(ms);
            aura->SetDuration(ms);
        }
    }

    bool Valid(Player* player, Unit* enemy)
    {
        return enemy && enemy->IsAlive() && enemy->IsInMap(player) && player->IsValidAttackTarget(enemy);
    }

    // ---- The Threefold Grave -----------------------------------------------------------------------------------

    bool HasGraveMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_GRAVE_MODIFIER_FIRST, modifier);
    }

    // A Grave's tick: the Hero's level and their attack power; their damage bonuses and talents raise it as the core
    // applies them to the Graves' damage spells.
    float GravePower(Player* player)
    {
        return GRAVE_LEVEL * player->GetLevel() + player->GetTotalAttackPowerValue(BASE_ATTACK) * GRAVE_AP;
    }

    bool GraveActive(Player* player, uint8 grave)
    {
        State::GraveAt const& at = StateOf(player).Graves[grave];
        return at.Until > Now() && at.Map == player->GetMapId();
    }

    // Its ground: 5 yards (7.5 with Far-Reaching Graves) about where it lies.
    Shape GraveShape(Player* player, uint8 grave)
    {
        return Circle(StateOf(player).Graves[grave].From,
            GRAVE_RADIUS * (HasGraveMarker(player, MOD_FAR_REACHING_GRAVES) ? FAR_REACHING : 1.0f));
    }

    bool InGrave(Player* player, uint8 grave, Unit* unit)
    {
        return GraveActive(player, grave) && GraveShape(player, grave).Holds(unit);
    }

    uint8 GravesHolding(Player* player, Unit* unit)
    {
        uint8 count = 0;
        for (uint8 grave = 0; grave < GRAVES; ++grave)
            count += InGrave(player, grave, unit) ? 1 : 0;
        return count;
    }

    void ClearGrave(Player* player, uint8 grave)
    {
        StateOf(player).Graves[grave].Until = 0;
        player->RemoveDynObject(SPELL_GRAVE_GROUND_FIRST + grave);
    }

    // A Grave beneath the target (the last of its kind gone), 8 sec (12 with Long Rest).
    void LayGrave(Player* player, uint8 grave, Unit* target)
    {
        State::GraveAt& at = StateOf(player).Graves[grave];
        at.Map = player->GetMapId();
        at.From = target->GetPosition();
        at.Host = target->GetGUID();
        at.Until = Now() + (HasGraveMarker(player, MOD_LONG_REST) ? LONG_REST_MS : GRAVE_MS);
        PlaceDecals(player, SPELL_GRAVE_GROUND_FIRST + grave, { at.From });
    }

    // Blood Strike's shield: 5% of the Hero's health added, up to 15% (25% with Crimson Bastion), 8 sec.
    void CrimsonWard(Player* player)
    {
        float cap = HasGraveMarker(player, MOD_CRIMSON_BASTION) ? BASTION_WARD_CAP_PCT : CRIMSON_WARD_CAP_PCT;
        int32 have = 0;
        if (AuraEffect* ward = player->GetAuraEffect(SPELL_CRIMSON_WARD, EFFECT_0))
            have = ward->GetAmount();
        int32 amount = std::min(int32(player->CountPctFromMaxHealth(int32(cap))),
            have + int32(player->CountPctFromMaxHealth(int32(CRIMSON_WARD_PCT))));
        if (amount > 0)
            Lasting(player, player, SPELL_CRIMSON_WARD, CRIMSON_WARD_MS, &amount);
    }

    // Every second: March of the Dead moves each Grave to its enemy; each Grave's tick on each enemy in it (up to
    // 10), Shared Burial's 20% (35%) on one in two or more, Grave Hunger's 25% below 35% health, the Frozen Grave's
    // slow, Grave Pestilence's disease; Grave Ward's healing.
    void GraveTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        state.GraveTimer += diff;
        if (state.GraveTimer < GRAVE_TICK_MS)
            return;
        state.GraveTimer = 0;
        uint32 now = Now();
        bool any = false;
        bool marching = HasGraveMarker(player, MOD_MARCH_OF_THE_DEAD);
        for (uint8 grave = 0; grave < GRAVES; ++grave)
        {
            State::GraveAt& at = state.Graves[grave];
            if (at.Until && (at.Until <= now || at.Map != player->GetMapId()))
                ClearGrave(player, grave);
            if (!at.Until)
                continue;
            any = true;
            if (!marching)
                continue;
            Unit* host = ObjectAccessor::GetUnit(*player, at.Host);
            if (host && host->IsAlive() && host->GetExactDist2d(&at.From) > 1.0f)
            {
                at.From = host->GetPosition();
                PlaceDecals(player, SPELL_GRAVE_GROUND_FIRST + grave, { at.From });
            }
        }
        if (!any || !player->IsAlive())
            return;

        float burial = HasGraveMarker(player, MOD_DEEP_BURIAL) ? DEEP_BURIAL : SHARED_BURIAL;
        std::size_t hit = 0;
        for (Unit* enemy : EnemiesAround(player, player, 50.0f))
        {
            uint8 count = GravesHolding(player, enemy);
            if (!count)
                continue;
            if (++hit > GRAVE_TARGETS)
                break;
            float scale = count >= 2 ? burial : 1.0f;
            if (count >= 2)
                Lasting(player, enemy, SPELL_SHARED_BURIAL, 1500);
            if (HasGraveMarker(player, MOD_GRAVE_HUNGER) && enemy->GetHealthPct() < HUNGER_BELOW_PCT)
                scale *= GRAVE_HUNGER;
            float power = GravePower(player);
            for (uint8 grave = 0; grave < GRAVES && enemy->IsAlive(); ++grave)
            {
                if (!InGrave(player, grave, enemy))
                    continue;
                if (grave == GRAVE_FROZEN)
                {
                    int32 damage = std::max<int32>(1, int32(power * FROZEN_SHARE * scale));
                    player->CastCustomSpell(enemy, SPELL_FROZEN_GRAVE, &damage, nullptr, nullptr, true);
                    bool cruel = HasGraveMarker(player, MOD_CRUEL_WINTER);
                    int32 slow = cruel ? CRUEL_WINTER_SLOW : GRAVE_SLOW;
                    if (enemy->IsAlive())
                        Lasting(player, enemy, SPELL_GRAVE_CHILL, cruel ? CRUEL_WINTER_MS : CHILL_MS, &slow);
                }
                else if (grave == GRAVE_PLAGUED)
                {
                    int32 damage = std::max<int32>(1, int32(power * PLAGUED_SHARE * scale));
                    player->CastCustomSpell(enemy, SPELL_PLAGUED_GRAVE, &damage, nullptr, nullptr, true);
                    if (HasGraveMarker(player, MOD_GRAVE_PESTILENCE) && enemy->IsAlive())
                    {
                        int32 tick = std::max<int32>(1, int32(power * PESTILENCE_SHARE));
                        Lasting(player, enemy, SPELL_GRAVE_PESTILENCE, PESTILENCE_MS, &tick);
                    }
                }
                else
                {
                    int32 damage = std::max<int32>(1, int32(power * CRIMSON_SHARE * scale));
                    player->CastCustomSpell(enemy, SPELL_CRIMSON_GRAVE, &damage, nullptr, nullptr, true);
                }
            }
        }
        if (HasGraveMarker(player, MOD_GRAVE_WARD) && hit && !player->IsFullHealth())
        {
            int32 heal = std::max<int32>(1, int32(player->GetMaxHealth() * GRAVE_WARD_PCT / 100.0f
                * float(std::min(hit, GRAVE_WARD_ENEMIES))));
            player->CastCustomSpell(player, SPELL_GRAVE_WARD, &heal, nullptr, nullptr, true);
        }
    }

    // ---- Unbroken Onslaught ------------------------------------------------------------------------------------

    bool HasOnslaughtMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_ONSLAUGHT_MODIFIER_FIRST, modifier);
    }

    // The wake through the target, as the Wake slot cuts it, from the Hero's angle to the target.
    Shape WakeShape(Player* player, Unit* target)
    {
        Shape shape;
        float facing = player->GetAngle(target);
        Position at = target->GetPosition();
        if (HasOnslaughtMarker(player, MOD_WHIRLING_STEEL))
        {
            shape.Cone = true;
            shape.From = player->GetPosition();
            shape.Facing = facing;
            shape.Radius = CRESCENT_RADIUS;
            shape.Arc = CRESCENT_ARC;
            return shape;
        }
        bool raking = HasOnslaughtMarker(player, MOD_RAKING_PASSAGE);
        shape.From = Toward(at, facing + float(M_PI), raking ? RAKE_BEHIND : WAKE_HALF_LENGTH);
        shape.To = Toward(at, facing, raking ? RAKE_BEYOND : WAKE_HALF_LENGTH);
        shape.HalfWidth = HasOnslaughtMarker(player, MOD_EXECUTIONERS_CUT) ? CUT_HALF_WIDTH : WAKE_HALF_WIDTH;
        return shape;
    }

    void EndWake(Player* player)
    {
        StateOf(player).Wake = false;
        player->RemoveDynObject(SPELL_WAKE_GROUND);
    }

    // The wake's attack: 96% of a normalized swing to each enemy along it (up to 6), its primary target more;
    // Bloodletting: a bleed of 30% of the hit every second for 4 sec, refreshed; Second Wind: 1% of
    // the Hero's health back for each enemy hit; Battlefield Claim: each enemy hit marked.
    void WakeStrike(Player* player, Shape const& shape, ObjectGuid primary, float share)
    {
        if (!player->IsInWorld() || !player->IsAlive())
            return;
        float swing = float(player->CalculateDamage(BASE_ATTACK, true, true));
        float bonus = HasOnslaughtMarker(player, MOD_EXECUTIONERS_CUT) ? EXECUTIONER_PRIMARY : WAKE_PRIMARY;
        bool bleed = HasOnslaughtMarker(player, MOD_BLOODLETTING);
        bool claim = HasOnslaughtMarker(player, MOD_BATTLEFIELD_CLAIM);
        std::vector<Unit*> enemies = EnemiesIn(player, shape, WAKE_TARGETS);
        if (HasOnslaughtMarker(player, MOD_SECOND_WIND) && !enemies.empty())
        {
            int32 heal = std::max<int32>(1, int32(player->GetMaxHealth() * SECOND_WIND_PCT / 100.0f
                * float(enemies.size())));
            player->CastCustomSpell(player, SPELL_SECOND_WIND, &heal, nullptr, nullptr, true);
        }
        for (Unit* enemy : enemies)
        {
            float amount = swing * WAKE_SHARE * share * (enemy->GetGUID() == primary ? bonus : 1.0f);
            int32 damage = std::max<int32>(1, int32(amount));
            player->CastCustomSpell(enemy, share < 1.0f ? SPELL_WAKE_AFTERSHOCK : SPELL_WEAPON_WAKE, &damage,
                nullptr, nullptr, true);
            if (claim && enemy->IsAlive())
                player->CastSpell(enemy, SPELL_BATTLEFIELD_CLAIM, true);
            if (!bleed || !enemy->IsAlive())
                continue;
            int32 tick = std::max<int32>(1, int32(damage * BLEED_SHARE));
            Lasting(player, enemy, SPELL_WAKE_BLEED, BLEED_TICKS * 1000, &tick);
        }
    }

    // The next different melee ability (on any enemy) reopens the wake: its attack along the wake a moment later,
    // Aftershock a second impact there 1.5 sec on at half. Once (twice with Overpowering Echo: the wake stays for the
    // next ability); an ability striking several enemies rips it once.
    void ReopenWake(Player* player)
    {
        State& state = StateOf(player);
        if (state.WakeRippedAt && Now() - state.WakeRippedAt < RIP_GAP_MS)
            return;
        state.WakeRippedAt = Now();
        Shape shape;
        shape.Cone = state.WakeCrescent;
        shape.From = state.WakeFrom;
        shape.To = state.WakeTo;
        shape.Facing = state.WakeFacing;
        shape.HalfWidth = state.WakeHalfWidth;
        shape.Radius = CRESCENT_RADIUS;
        shape.Arc = CRESCENT_ARC;
        ObjectGuid primary = state.WakePrimary;
        if (state.WakeRips > 1)
            --state.WakeRips;
        else
            EndWake(player);
        uint32 delay = WAKE_DELAY_MS;
        if (!delay)
            WakeStrike(player, shape, primary, 1.0f);
        else
            player->m_Events.AddEventAtOffset([player, shape, primary]() { WakeStrike(player, shape, primary, 1.0f); },
                Milliseconds(delay));
        if (HasOnslaughtMarker(player, MOD_AFTERSHOCK))
            player->m_Events.AddEventAtOffset([player, shape, primary]()
            {
                WakeStrike(player, shape, primary, AFTERSHOCK_SHARE);
            }, Milliseconds(delay + AFTERSHOCK_MS));
    }

    // Mortal Strike or Bloodthirst: a new wake through the target (the last one gone), 6 sec, fixed where it was cut
    // (following the target with Relentless).
    void CutWake(Player* player, Unit* target, uint32 creator)
    {
        State& state = StateOf(player);
        Shape shape = WakeShape(player, target);
        state.Wake = true;
        state.WakeCrescent = shape.Cone;
        state.WakeFrom = shape.From;
        state.WakeTo = shape.To;
        state.WakeFacing = shape.Facing;
        state.WakeHalfWidth = shape.HalfWidth;
        state.WakeMap = player->GetMapId();
        state.WakeCreator = creator;
        state.WakePrimary = target->GetGUID();
        state.WakeOffset = target->GetPosition();
        state.WakeUntil = Now() + WAKE_MS;
        state.WakeRips = HasOnslaughtMarker(player, MOD_OVERPOWERING_ECHO) ? ECHO_RIPS : 1;
        state.WakeRippedAt = 0;
        PlaceDecals(player, SPELL_WAKE_GROUND, shape.Points(2.5f));
    }

    bool WakeOpen(Player* player)
    {
        State& state = StateOf(player);
        return state.Wake && state.WakeMap == player->GetMapId() && Now() < state.WakeUntil;
    }

    // The wake's end; Relentless: it follows its target (moved with it, twice a second).
    void WakeTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (!state.Wake)
            return;
        if (Now() >= state.WakeUntil || state.WakeMap != player->GetMapId())
            return EndWake(player);
        state.WakeTimer += diff;
        if (state.WakeTimer < 500 || !HasOnslaughtMarker(player, MOD_RELENTLESS))
            return;
        state.WakeTimer = 0;
        Unit* target = ObjectAccessor::GetUnit(*player, state.WakePrimary);
        if (!target || !target->IsAlive() || target->GetExactDist2d(&state.WakeOffset) < 1.0f)
            return;
        float dx = target->GetPositionX() - state.WakeOffset.GetPositionX();
        float dy = target->GetPositionY() - state.WakeOffset.GetPositionY();
        for (Position* point : { &state.WakeFrom, &state.WakeTo })
            point->Relocate(point->GetPositionX() + dx, point->GetPositionY() + dy, target->GetPositionZ());
        state.WakeOffset = target->GetPosition();
        Shape shape;
        shape.Cone = state.WakeCrescent;
        shape.From = state.WakeFrom;
        shape.To = state.WakeTo;
        shape.Facing = state.WakeFacing;
        shape.Radius = CRESCENT_RADIUS;
        shape.Arc = CRESCENT_ARC;
        PlaceDecals(player, SPELL_WAKE_GROUND, shape.Points(2.5f));
    }

    // ---- The Dawnbound Crusader --------------------------------------------------------------------------------

    bool HasDawnMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_DAWN_MODIFIER_FIRST, modifier);
    }

    float DawnPower(Player* player)
    {
        return std::max(float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_HOLY)),
            player->GetTotalAttackPowerValue(BASE_ATTACK) / 2.0f);
    }

    // The vowed ally (in reach of the Hero's world), else the Hero.
    Unit* VowOf(Player* player)
    {
        State& state = StateOf(player);
        Unit* vow = state.Vow ? ObjectAccessor::GetUnit(*player, state.Vow) : nullptr;
        if (!vow || !vow->IsAlive() || !vow->IsInMap(player) || !vow->GetAura(SPELL_DAWN_VOWED, player->GetGUID()))
            return player;
        return vow;
    }

    // Dawn Vow on the ally (or the Hero): the last vow let go; Passing the Torch.
    void SwearVow(Player* player, Unit* ally)
    {
        State& state = StateOf(player);
        if (Unit* old = state.Vow ? ObjectAccessor::GetUnit(*player, state.Vow) : nullptr)
            old->RemoveAurasDueToSpell(SPELL_DAWN_VOWED, player->GetGUID());
        bool moved = state.Vow != ally->GetGUID();
        state.Vow = ally->GetGUID();
        player->AddAura(SPELL_DAWN_VOWED, ally);
        if (moved && HasDawnMarker(player, MOD_PASSING_THE_TORCH))
            Mend(player, ally, SPELL_DAWN_ECHO_HEAL, DawnPower(player) * TORCH_POWER);
        state.PilgrimVow = ally->GetPosition();
    }

    void ClearVow(Player* player)
    {
        State& state = StateOf(player);
        if (Unit* old = state.Vow ? ObjectAccessor::GetUnit(*player, state.Vow) : nullptr)
            old->RemoveAurasDueToSpell(SPELL_DAWN_VOWED, player->GetGUID());
        state.Vow.Clear();
    }

    // The marked enemy (alive, the Hero's), else nullptr.
    Unit* DawnMarked(Player* player)
    {
        State& state = StateOf(player);
        Unit* mark = state.DawnMark ? ObjectAccessor::GetUnit(*player, state.DawnMark) : nullptr;
        return Valid(player, mark) && mark->GetAura(SPELL_DAWN_MARK, player->GetGUID()) ? mark : nullptr;
    }

    // One echo's touch on a unit from the vow: a heal, or a strike (Crusader's Flame: Fire too on their Flame Shock).
    void DawnTouch(Player* player, Unit* from, Unit* unit, float amount, bool heal)
    {
        ObjectGuid me = player->GetGUID();
        from->CastSpell(unit, heal ? SPELL_DAWN_BOLT_HEAL : SPELL_DAWN_BOLT, true);
        if (heal)
        {
            Mend(player, unit, SPELL_DAWN_ECHO_HEAL, amount);
            return;
        }
        Strike(player, unit, SPELL_DAWN_ECHO_DAMAGE, amount * SchoolBonus(player, SPELL_SCHOOL_MASK_HOLY));
        if (HasDawnMarker(player, MOD_CRUSADERS_FLAME) && unit->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
            Strike(player, unit, SPELL_CRUSADERS_FLAME, DawnPower(player) * CRUSADERS_FIRE_POWER
                * SchoolBonus(player, SPELL_SCHOOL_MASK_FIRE));
    }

    // A Dawn Echo from the vow (scale: Steadfast's again): it heals the most injured ally within 10 yards of the vow
    // and strikes the marked enemy within 20 yards of them, in the Doctrine's mix; its shape and what follows.
    void DawnEcho(Player* player, float scale)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        Unit* vow = VowOf(player);
        float power = DawnPower(player) * scale;
        // The Doctrine: the heal's share and the strike's.
        float healPart = DAWN_POWER, strikePart = DAWN_STRIKE;
        if (HasDawnMarker(player, MOD_MERCY))
            healPart = MERCY_POWER;
        else if (HasDawnMarker(player, MOD_RETRIBUTION))
            healPart = RETRIBUTION_HEAL, strikePart = RETRIBUTION_POWER;
        else if (HasDawnMarker(player, MOD_COMMUNION))
        {
            bool striking = state.CommunionStrike;
            state.CommunionStrike = !striking;
            healPart = striking ? COMMUNION_LOW : COMMUNION_HEAL;
            strikePart = striking ? COMMUNION_STRIKE : DAWN_STRIKE;
        }
        else if (HasDawnMarker(player, MOD_EARTHEN_OATH) && vow->GetAuraOfRankedSpell(SPELL_EARTH_SHIELD, me))
        {
            healPart = EARTHEN_OATH_POWER;
            Ward(player, vow, SPELL_RADIANT_WARD, power * EARTHEN_OATH_WARD);
            if (Aura* ward = vow->GetAura(SPELL_RADIANT_WARD, me))
            {
                ward->SetMaxDuration(EARTHEN_OATH_MS);
                ward->SetDuration(EARTHEN_OATH_MS);
            }
        }
        else if (HasDawnMarker(player, MOD_CRUSADERS_FLAME))
            healPart = FLAME_HEAL, strikePart = CRUSADERS_FLAME_POWER;
        float heal = power * healPart, strike = power * strikePart;
        Unit* mark = DawnMarked(player);
        if (mark && !mark->IsWithinDistInMap(vow, DAWN_STRIKE_REACH))
            mark = nullptr;
        // The allies healed: the most injured within 10 yards of the vow; Dawnwave, up to 3 on the way from the vow
        // toward the mark (no mark: near the vow), 70% each. The enemies struck: the mark; Dawnwave, up to 3 on the
        // way, 70% each (the mark alone: in full).
        std::vector<Unit*> allies = InjuredAllies(player, vow, DAWN_REACH, nullptr);
        std::vector<Unit*> enemies;
        if (mark)
            enemies.push_back(mark);
        std::size_t healed = std::min<std::size_t>(1, allies.size());
        float healShare = 1.0f, strikeShare = 1.0f;
        if (HasDawnMarker(player, MOD_DAWNWAVE))
        {
            healShare = DAWNWAVE_SHARE;
            if (mark)
            {
                float reach = vow->GetExactDist2d(mark) + DAWN_REACH;
                auto onPath = [&](Unit* unit)
                {
                    return SegmentDist(unit->GetPosition(), vow->GetPosition(), mark->GetPosition())
                        <= DAWNWAVE_HALF_WIDTH;
                };
                std::vector<Unit*> path;
                for (Unit* ally : InjuredAllies(player, vow, reach, nullptr))
                    if (path.size() < DAWNWAVE_TARGETS && onPath(ally))
                        path.push_back(ally);
                if (!path.empty())
                    allies = path;
                for (Unit* enemy : EnemiesAround(player, vow, reach))
                    if (enemy != mark && enemies.size() < DAWNWAVE_TARGETS && onPath(enemy))
                        enemies.push_back(enemy);
                if (enemies.size() > 1)
                    strikeShare = DAWNWAVE_SHARE;
            }
            healed = std::min(DAWNWAVE_TARGETS, allies.size());
        }
        for (std::size_t i = 0; i < healed; ++i)
            DawnTouch(player, vow, allies[i], heal * healShare, true);
        float dealt = 0.0f;
        for (Unit* enemy : enemies)
        {
            DawnTouch(player, vow, enemy, strike * strikeShare, false);
            // Dawnfire: the strike 50% more, and what that dealt heals the most injured ally near the vow.
            if (HasDawnMarker(player, MOD_DAWNFIRE))
            {
                float more = strike * strikeShare * DAWNFIRE_MORE * SchoolBonus(player, SPELL_SCHOOL_MASK_HOLY);
                Strike(player, enemy, SPELL_DAWNFIRE, more);
                dealt += more * DAWNFIRE_DEALT;
            }
        }
        if (dealt > 0.0f && !allies.empty())
            Mend(player, allies.front(), SPELL_DAWN_ECHO_HEAL, dealt * DAWNFIRE_SHARE * RUNE_THIRD);
        std::size_t next = healed;
        auto more = [&](float part)
        {
            if (next < allies.size())
                DawnTouch(player, vow, allies[next++], heal * part, true);
        };
        if (HasDawnMarker(player, MOD_SUNBURST))
        {
            vow->CastSpell(vow, SPELL_SUNBURST, true);
            for (std::size_t i = 0; i < SUNBURST_TARGETS; ++i)
                more(SUNBURST_SHARE);
        }
        if (state.GraceUntil && Now() < state.GraceUntil)
        {
            state.GraceUntil = 0;
            more(DAWN_GRACE_SHARE);
        }
        if (state.PilgrimCharge)
        {
            state.PilgrimCharge = false;
            more(PILGRIMAGE_SHARE);
        }
        state.PilgrimHero = player->GetPosition();
        state.PilgrimVow = vow->GetPosition();
        if (HasDawnMarker(player, MOD_SACRED_GROUND))
        {
            state.SacredAt = vow->GetPosition();
            state.SacredMap = player->GetMapId();
            state.SacredUntil = Now() + SACRED_MS;
            state.SacredTick = DawnPower(player) * SACRED_POWER;
            state.SacredHeal = true;
            state.SacredTimer = 0;
            PlaceDecals(player, SPELL_SACRED_GROUND, { state.SacredAt });
        }
        if (HasDawnMarker(player, MOD_RENEWED_OATH) && Ready(state.OathAt, OATH_EVERY_MS))
            if (Aura* renew = vow->GetAuraOfRankedSpell(SPELL_RENEW, me))
            {
                state.OathAt = Now();
                ExtendAura(renew, OATH_MS, OATH_MOST_MS);
            }
        if (scale >= 1.0f && vow->GetAura(SPELL_DAWN_AFTERIMAGE, me))
        {
            vow->RemoveAurasDueToSpell(SPELL_DAWN_AFTERIMAGE, me);
            DawnEcho(player, STEADFAST_SHARE);
        }
    }

    // Judgment, Crusader Strike on the marked enemy, Holy Shock, Searing Vow's Lava Lash: an echo (3 sec apart).
    void SendEcho(Player* player)
    {
        State& state = StateOf(player);
        if (!Ready(state.DawnEchoAt, DAWN_EVERY_MS))
            return;
        state.DawnEchoAt = Now();
        DawnEcho(player, 1.0f);
    }

    // The Dawnbound Crusader's other abilities (the Hero's own): Judgment marks and echoes; Crusader Strike on the
    // mark, Holy Shock (Steadfast's afterimage first) and Lava Lash on it (Searing Vow) echo; Chain Heal on the vow
    // (Chain of Grace).
    void DawnAbility(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        bool judgment = firstRank == SPELL_JUDGEMENT_OF_LIGHT || firstRank == SPELL_JUDGEMENT_OF_WISDOM
            || firstRank == SPELL_JUDGEMENT_OF_JUSTICE;
        if (judgment && Valid(player, target))
        {
            if (Unit* old = DawnMarked(player); old && old != target)
                old->RemoveAurasDueToSpell(SPELL_DAWN_MARK, me);
            state.DawnMark = target->GetGUID();
            Lasting(player, target, SPELL_DAWN_MARK, DAWN_MARK_MS);
            SendEcho(player);
            return;
        }
        Unit* mark = DawnMarked(player);
        if (firstRank == SPELL_CRUSADER_STRIKE && target == mark)
            SendEcho(player);
        else if (firstRank == SPELL_HOLY_SHOCK)
        {
            if (HasDawnMarker(player, MOD_STEADFAST))
                Lasting(player, VowOf(player), SPELL_DAWN_AFTERIMAGE, AFTERIMAGE_MS);
            SendEcho(player);
        }
        else if (firstRank == SPELL_LAVA_LASH && target == mark && HasDawnMarker(player, MOD_SEARING_VOW))
            SendEcho(player);
        else if (firstRank == SPELL_CHAIN_HEAL && target == VowOf(player) && HasDawnMarker(player, MOD_CHAIN_OF_GRACE))
            state.GraceUntil = Now() + DAWN_CHARGE_MS;
    }

    // Sacred Ground's ticks (one injured ally in it a second); Shared Pilgrimage's 8 yards.
    void DawnTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (HasDawnMarker(player, MOD_SHARED_PILGRIMAGE) && !state.PilgrimCharge)
        {
            Unit* vow = VowOf(player);
            if (player->GetExactDist2d(&state.PilgrimHero) >= PILGRIMAGE_DISTANCE
                || vow->GetExactDist2d(&state.PilgrimVow) >= PILGRIMAGE_DISTANCE)
                state.PilgrimCharge = true;
        }
        if (!state.SacredUntil)
            return;
        if (Now() >= state.SacredUntil || state.SacredMap != player->GetMapId())
        {
            state.SacredUntil = 0;
            player->RemoveDynObject(SPELL_SACRED_GROUND);
            return;
        }
        state.SacredTimer += diff;
        if (state.SacredTimer < 1000)
            return;
        state.SacredTimer = 0;
        Shape patch = Circle(state.SacredAt, SACRED_RADIUS);
        for (Unit* ally : InjuredAllies(player, player, 60.0f, nullptr))
            if (patch.Holds(ally))
            {
                Mend(player, ally, SPELL_DAWN_ECHO_HEAL, state.SacredTick);
                return;
            }
    }

    // ---- The Hollow Congregation -------------------------------------------------------------------------------

    bool HasHollowMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_HOLLOW_MODIFIER_FIRST, modifier);
    }

    // A tick of the Hero's best Mind Flay: its rank's, a quarter of spell power, and their Shadow damage bonuses.
    float FlayTick(Player* player)
    {
        uint32 best = 0;
        for (uint32 id = SPELL_MIND_FLAY; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (player->HasSpell(id))
                best = id;
        SpellInfo const* rank = sSpellMgr->GetSpellInfo(best ? best : uint32(SPELL_MIND_FLAY));
        float points = rank ? float(std::max(1, rank->Effects[EFFECT_2].CalcValue(player))) : 1.0f;
        float power = float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_SHADOW)) * 0.257f;
        return (points + power)
            * player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, SPELL_SCHOOL_MASK_SHADOW);
    }

    std::vector<Creature*> LiveEchoes(Player* player)
    {
        State& state = StateOf(player);
        std::vector<Creature*> echoes;
        std::vector<ObjectGuid> kept;
        for (ObjectGuid guid : state.HollowEchoes)
            if (Creature* echo = ObjectAccessor::GetCreature(*player, guid); echo && echo->IsAlive())
            {
                echoes.push_back(echo);
                kept.push_back(guid);
            }
        state.HollowEchoes = kept;
        return echoes;
    }

    void DismissEchoes(Player* player)
    {
        for (Creature* echo : LiveEchoes(player))
            if (TempSummon* summon = echo->ToTempSummon())
                summon->UnSummon();
        StateOf(player).HollowEchoes.clear();
    }

    // Mind Flay: a Hollow Echo beside the Hero, 10 sec; a fourth replaces the oldest (Possession: each keeps to
    // the enemy it was called for, so they gather on one enemy or spread over several).
    void CallEcho(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        std::vector<Creature*> echoes = LiveEchoes(player);
        if (echoes.size() >= MAX_HOLLOW_ECHOES)
            if (TempSummon* oldest = echoes.front()->ToTempSummon())
            {
                oldest->UnSummon();
                state.HollowEchoes.erase(state.HollowEchoes.begin());
            }
        uint32 ms = HOLLOW_ECHO_MS;
        Position pos = player->GetNearPosition(1.5f, frand(0.0f, 2.0f * float(M_PI)));
        TempSummon* echo = player->GetMap()->SummonCreature(NPC_HOLLOW_ECHO, pos,
            sSummonPropertiesStore.LookupEntry(SUMMON_PROPERTIES_GUARDIAN), ms, player);
        if (!echo)
            return;
        state.HollowEchoes.push_back(echo->GetGUID());
        if (echo->IsAIEnabled)
            echo->AI()->SetGUID(target ? target->GetGUID() : ObjectGuid::Empty, 0);
    }

    // An echo's strike, struck as the Hero's own (their spell crit chance; the echo only where it comes from).
    void EchoStrike(Creature* echo, ObjectGuid hero, Unit* at, uint32 spellId, int32 amount)
    {
        echo->CastCustomSpell(at, spellId, &amount, nullptr, nullptr, true, nullptr, nullptr, hero);
    }

    // A barrage bolt of an echo's: Plague Sermon 20% more on the Hero's Corruption target; its first (with
    // Procession 30% more) also strikes another of their Corruption targets within 8 yards for half; Frostbound
    // Sermon, each also one more enemy within 8 yards for half.
    void HollowBolt(Creature* echo, Player* hero, Unit* at, int32 bolt, bool first, bool frostbound)
    {
        ObjectGuid me = hero->GetGUID();
        float amount = float(bolt);
        if (first && HasHollowMarker(hero, MOD_PROCESSION))
            amount *= PROCESSION;
        auto corrupted = [me](Unit* unit) { return unit->GetAuraOfRankedSpell(SPELL_CORRUPTION, me) != nullptr; };
        int32 points = std::max<int32>(1, int32(amount
            * (HasHollowMarker(hero, MOD_PLAGUE_SERMON) && corrupted(at) ? PLAGUE_SERMON : 1.0f)));
        EchoStrike(echo, me, at, SPELL_HOLLOW_BOLT, points);
        int32 half = std::max<int32>(1, int32(amount * CORRUPTION_SHARE));
        if (first)
            for (Unit* other : EnemiesAround(hero, at, SPLIT_RANGE_HOLLOW))
                if (other != at && corrupted(other))
                {
                    EchoStrike(echo, me, other, SPELL_HOLLOW_BOLT, half);
                    break;
                }
        if (frostbound)
            for (Unit* other : EnemiesAround(hero, at, SPLIT_RANGE_HOLLOW))
                if (other != at)
                {
                    int32 split = std::max<int32>(1, int32(amount * FROSTBOUND_SHARE));
                    EchoStrike(echo, me, other, SPELL_HOLLOW_BOLT, split);
                    break;
                }
    }

    // A barrage over on its victim: on the Hero's Shadow Word: Pain target, a patch (4 sec, renewed); Renewed
    // Witness, in their Renew, 30% of spell power healed (8 sec apart).
    void BarrageDone(Player* player, Unit* victim)
    {
        State& state = StateOf(player);
        if (victim && victim->GetAuraOfRankedSpell(SPELL_SHADOW_WORD_PAIN, player->GetGUID()))
        {
            float z = victim->GetPositionZ();
            player->UpdateGroundPositionZ(victim->GetPositionX(), victim->GetPositionY(), z);
            state.PatchAt = Position(victim->GetPositionX(), victim->GetPositionY(), z);
            state.PatchMap = player->GetMapId();
            state.PatchUntil = Now() + PATCH_MS;
            state.PatchTimer = 0;
            state.PatchTick = RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_MIND_BLAST) * PATCH_POWER;
            player->RemoveDynObject(SPELL_HOLLOW_PATCH);
            PlaceDecals(player, SPELL_HOLLOW_PATCH, { state.PatchAt });
        }
        if (HasHollowMarker(player, MOD_RENEWED_WITNESS) && Ready(state.WitnessAt, WITNESS_EVERY_MS)
            && player->GetAuraOfRankedSpell(SPELL_RENEW, player->GetGUID()))
        {
            state.WitnessAt = Now();
            int32 heal = std::max<int32>(1, int32(RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_MIND_BLAST, false)
                * WITNESS_POWER));
            Report(player, SPELL_HOLLOW_MEND, 'H', heal);
            player->CastCustomSpell(player, SPELL_HOLLOW_MEND, &heal, nullptr, nullptr, true);
        }
    }

    // The Shadow Word: Pain patch: 18% of spell power a second to up to 5 enemies in it.
    void HollowPatchTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (Now() >= state.PatchUntil || player->GetMapId() != state.PatchMap)
        {
            state.PatchUntil = 0;
            player->RemoveDynObject(SPELL_HOLLOW_PATCH);
            return;
        }
        state.PatchTimer += diff;
        if (state.PatchTimer < PATCH_TICK_MS)
            return;
        state.PatchTimer = 0;
        for (Unit* enemy : EnemiesIn(player, Circle(state.PatchAt, PATCH_RADIUS), PATCH_TARGETS))
            Strike(player, enemy, SPELL_HOLLOW_PATCH_TICK, state.PatchTick);
    }

    // Devouring Command: a direct Shadow Bolt turns an echo on its target, a hit of 30% of spell power (8 sec
    // apart; no barrage). Frostbound Sermon: a direct Frostbolt on an echo's target, its next barrage splits.
    void HollowStrike(Player* player, Unit* enemy, uint32 firstRank)
    {
        State& state = StateOf(player);
        std::vector<Creature*> echoes = LiveEchoes(player);
        if (echoes.empty())
            return;
        if (firstRank == SPELL_SHADOW_BOLT && HasHollowMarker(player, MOD_DEVOURING_COMMAND)
            && Ready(state.DevouringAt, DEVOURING_EVERY_MS))
        {
            state.DevouringAt = Now();
            Creature* echo = echoes.front();
            if (echo->IsAIEnabled)
                echo->AI()->SetGUID(enemy->GetGUID(), 0);
            int32 hit = std::max<int32>(1, int32(RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_MIND_BLAST)
                * DEVOURING_POWER));
            EchoStrike(echo, player->GetGUID(), enemy, SPELL_DEVOURING_COMMAND, hit);
        }
        if (firstRank == SPELL_FROSTBOLT && HasHollowMarker(player, MOD_FROSTBOUND_SERMON))
            for (Creature* echo : echoes)
                if (echo->IsAIEnabled && echo->AI()->GetGUID(0) == enemy->GetGUID())
                    state.Frostbound.insert(echo->GetGUID());
    }

    // Mind Blast's command: every echo turns on its target (Dissonance: each on another enemy with the Hero's
    // Shadow Word: Pain, the target first), in a barrage of 3 bolts (Unison: together, 20% more) or a piercing
    // scream along the way (Accusation); then their channels resume on it. Procession: the echoes beside its target
    // first.
    void CommandEchoes(Player* player, Unit* target)
    {
        std::vector<Creature*> echoes = LiveEchoes(player);
        if (echoes.empty())
            return;
        std::vector<Unit*> victims;
        if (HasHollowMarker(player, MOD_DISSONANCE))
        {
            auto pained = [player](Unit* enemy)
            {
                for (uint32 id = SPELL_SHADOW_WORD_PAIN; id; id = sSpellMgr->GetNextSpellInChain(id))
                    if (enemy->HasAura(id, player->GetGUID()))
                        return true;
                return false;
            };
            if (pained(target))
                victims.push_back(target);
            for (Unit* enemy : EnemiesAround(player, player, HOLLOW_RANGE))
                if (enemy != target && pained(enemy))
                    victims.push_back(enemy);
        }
        bool unison = HasHollowMarker(player, MOD_UNISON), accusation = HasHollowMarker(player, MOD_ACCUSATION);
        float tick = FlayTick(player);
        int32 bolt = std::max<int32>(1, int32(tick * BARRAGE_SHARE * (unison ? UNISON_BARRAGE : 1.0f)));
        ObjectGuid owner = player->GetGUID();
        for (std::size_t i = 0; i < echoes.size(); ++i)
        {
            Creature* echo = echoes[i];
            Unit* victim = i < victims.size() ? victims[i] : target;
            ObjectGuid victimGuid = victim->GetGUID();
            echo->InterruptNonMeleeSpells(false);
            if (HasHollowMarker(player, MOD_PROCESSION))
            {
                Position beside = victim->GetNearPosition(2.0f, frand(0.0f, 2.0f * float(M_PI)));
                echo->NearTeleportTo(beside.GetPositionX(), beside.GetPositionY(), beside.GetPositionZ(),
                    echo->GetAngle(victim));
            }
            if (echo->IsAIEnabled)
            {
                echo->AI()->SetGUID(victimGuid, 0);
                echo->AI()->SetData(0, BARRAGE_BOLTS * BARRAGE_SPACING_MS + 300);
            }
            if (accusation)
            {
                int32 scream = std::max<int32>(1, int32(tick * BARRAGE_SHARE * SCREAM_SHARE));
                echo->m_Events.AddEventAtOffset([echo, owner, victimGuid, scream]()
                {
                    Player* hero = ObjectAccessor::GetPlayer(*echo, owner);
                    Unit* at = ObjectAccessor::GetUnit(*echo, victimGuid);
                    if (!hero || !at || !at->IsAlive())
                        return;
                    Shape line;
                    line.From = echo->GetPosition();
                    line.To = Toward(line.From, echo->GetAngle(at), echo->GetExactDist2d(at) + 3.0f);
                    line.HalfWidth = SCREAM_WIDTH;
                    for (Unit* enemy : EnemiesIn(hero, line, SCREAM_TARGETS))
                        EchoStrike(echo, owner, enemy, SPELL_HOLLOW_SCREAM, scream);
                    BarrageDone(hero, at);
                }, Milliseconds(unison ? 0 : 150 * i));
                continue;
            }
            bool frostbound = player->IsInWorld() && StateOf(player).Frostbound.erase(echo->GetGUID()) > 0;
            for (uint32 b = 0; b < BARRAGE_BOLTS; ++b)
                echo->m_Events.AddEventAtOffset([echo, owner, victimGuid, bolt, b, frostbound]()
                {
                    Player* hero = ObjectAccessor::GetPlayer(*echo, owner);
                    Unit* at = ObjectAccessor::GetUnit(*echo, victimGuid);
                    if (!hero || !at || !at->IsAlive())
                        return;
                    HollowBolt(echo, hero, at, bolt, b == 0, frostbound);
                    if (b + 1 == BARRAGE_BOLTS)
                        BarrageDone(hero, at);
                }, Milliseconds(b * BARRAGE_SPACING_MS + (unison ? 0 : 150 * i)));
        }
    }

    // ---- The Shattered Sun ---------------------------------------------------------------------------------------

    bool HasSunMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_SUN_MODIFIER_FIRST, modifier);
    }

    float SunPower(Player* player)
    {
        return RunePower(player, SpellSchoolMask(SPELL_SCHOOL_MASK_FIRE | SPELL_SCHOOL_MASK_FROST), SPELL_FIREBALL);
    }

    // Solar Anchor's shards on the ground (their look).
    void DrawAnchors(Player* player)
    {
        if (!HasSunMarker(player, MOD_SOLAR_ANCHOR))
            return;
        std::vector<Position> points;
        for (State::Sunshard const& shard : StateOf(player).Shards)
            if (shard.Map == player->GetMapId())
                points.push_back(shard.At);
        PlaceDecals(player, SPELL_SOLAR_ANCHOR, points);
    }

    // A Sunshard in the target for 10 sec (5 hosts at most: a new one replaces the oldest). storm: Chain
    // Lightning's (Storm Shard).
    void Embed(Player* player, Unit* target, bool storm)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        auto old = std::find_if(state.Shards.begin(), state.Shards.end(),
            [target](State::Sunshard const& shard) { return shard.Host == target->GetGUID(); });
        if (old != state.Shards.end())
            state.Shards.erase(old);
        while (state.Shards.size() >= SHARD_HOSTS)
        {
            if (Unit* host = ObjectAccessor::GetUnit(*player, state.Shards.front().Host))
                host->RemoveAurasDueToSpell(SPELL_SUNSHARD, me);
            state.Shards.erase(state.Shards.begin());
        }
        State::Sunshard shard;
        shard.Host = target->GetGUID();
        shard.At = target->GetPosition();
        shard.Map = player->GetMapId();
        shard.Until = Now() + SUNSHARD_MS;
        shard.Storm = storm;
        state.Shards.push_back(shard);
        Lasting(player, target, SPELL_SUNSHARD, SUNSHARD_MS);
        DrawAnchors(player);
    }

    // The shard a frost spell on the target fractures: its own, or (Solar Anchor) one lying within 6 yards of it.
    std::vector<State::Sunshard>::iterator ShardFor(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        bool anchor = HasSunMarker(player, MOD_SOLAR_ANCHOR);
        return std::find_if(state.Shards.begin(), state.Shards.end(), [&](State::Sunshard const& shard)
        {
            if (shard.Host == target->GetGUID())
                return true;
            return anchor && shard.Map == player->GetMapId() && target->GetExactDist2d(&shard.At) <= ANCHOR_REACH;
        });
    }

    bool HoldsShard(Player* player, Unit* enemy)
    {
        std::vector<State::Sunshard> const& shards = StateOf(player).Shards;
        return std::any_of(shards.begin(), shards.end(),
            [enemy](State::Sunshard const& shard) { return shard.Host == enemy->GetGUID(); });
    }

    // A fracture on the host (scale: Chain Reaction's half, Frostfire Collapse's 15% more): Frostfire to it and its
    // splash about it (the options' shapes), its Broken Core, their Flame Shock longer, Scalding Ground.
    void Fracture(Player* player, Unit* host, State::Sunshard shard, float scale)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (Unit* old = ObjectAccessor::GetUnit(*player, shard.Host))
            old->RemoveAurasDueToSpell(SPELL_SUNSHARD, me);
        std::vector<Unit*> others;
        for (Unit* enemy : EnemiesAround(player, host, FRACTURE_RADIUS))
            if (enemy != host && others.size() < FRACTURE_TARGETS)
                others.push_back(enemy);
        bool alone = others.empty();
        Aura* flame = host->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me);
        float power = SunPower(player);
        float main = power * FRACTURE_HOST * scale;
        if (alone && HasSunMarker(player, MOD_TWIN_SUNS))
            main *= TWIN_ALONE;
        if (HasSunMarker(player, MOD_SOLAR_ANCHOR))
            main *= SOLAR_ANCHOR;
        if (alone && HasSunMarker(player, MOD_SPLINTERSTORM))
            main *= SPLINTER_ALONE;
        if (alone && HasSunMarker(player, MOD_SOLAR_LANCE))
            main *= SOLAR_LANCE_ALONE;
        if (flame && HasSunMarker(player, MOD_FLAME_BURST))
            main *= FLAME_BURST_HOST;
        Position at = host->GetPosition();
        host->CastSpell(host, SPELL_FRACTURE_LOOK, true);
        Strike(player, host, SPELL_FRACTURE, main);
        if (shard.Storm)
            Strike(player, host, SPELL_STORM_SHARD,
                RunePower(player, SPELL_SCHOOL_MASK_NATURE, 0) * STORM_SHARD_POWER);
        for (Unit* enemy : others)
            Strike(player, enemy, SPELL_FRACTURE, power * FRACTURE_SPLASH * scale);
        // Lunar Shard: on the Hero's Moonfire target, Arcane to it and to every enemy splashed.
        if (HasSunMarker(player, MOD_LUNAR_SHARD) && host->GetAuraOfRankedSpell(SPELL_MOONFIRE, me))
        {
            float lunar = RunePower(player, SPELL_SCHOOL_MASK_ARCANE, 0) * LUNAR_POWER;
            Strike(player, host, SPELL_LUNAR_SHARD, lunar);
            for (Unit* enemy : others)
                Strike(player, enemy, SPELL_LUNAR_SHARD, lunar);
        }
        // Twin Suns: a shard in every enemy splashed that holds none (nor a Broken Core).
        if (HasSunMarker(player, MOD_TWIN_SUNS))
            for (Unit* enemy : others)
                if (enemy->IsAlive() && !HoldsShard(player, enemy) && !enemy->GetAura(SPELL_BROKEN_CORE, me))
                    Embed(player, enemy, false);
        // Splinterstorm: a burst in a cone away from the Hero too, up to 4 more for 60% of the host's.
        if (HasSunMarker(player, MOD_SPLINTERSTORM))
        {
            float facing = player->GetAngle(host);
            std::size_t count = 1;
            for (Unit* enemy : EnemiesAround(player, host, SPLINTER_RANGE))
                if (enemy != host && count < SUN_TARGETS
                    && InArc(at, facing, enemy->GetPosition(), SPLINTER_HALF_ARC))
                {
                    ++count;
                    Strike(player, enemy, SPELL_FRACTURE, main * SPLINTER_SHARE);
                }
        }
        if (HasSunMarker(player, MOD_SOLAR_LANCE))
        {
            Position end = Toward(at, player->GetAngle(host), SOLAR_LANCE_RANGE);
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(player, host, SOLAR_LANCE_RANGE))
                if (enemy != host && count < SOLAR_LANCE_TARGETS
                    && SegmentDist(enemy->GetPosition(), at, end) <= SOLAR_LANCE_HALF_WIDTH
                    && player->GetExactDist2d(enemy) > player->GetExactDist2d(host))
                {
                    ++count;
                    Strike(player, enemy, SPELL_FRACTURE, main * SOLAR_LANCE_SHARE);
                }
        }
        // Orbiting Sun: 2 sec later the shard swings back, the host again for 35% of its hit.
        if (HasSunMarker(player, MOD_ORBITING_SUN))
        {
            ObjectGuid hostGuid = host->GetGUID();
            float orbit = main * ORBIT_SHARE;
            player->m_Events.AddEventAtOffset([player, hostGuid, orbit]()
            {
                Unit* target = ObjectAccessor::GetUnit(*player, hostGuid);
                if (!player->IsInWorld() || !player->IsAlive() || !Valid(player, target))
                    return;
                target->CastSpell(target, SPELL_FRACTURE_LOOK, true);
                Strike(player, target, SPELL_FRACTURE, orbit);
            }, Milliseconds(ORBIT_DELAY_MS));
        }
        if (flame)
        {
            ExtendAura(flame, SUN_FLAME_MS, SUN_FLAME_MOST_MS);
            if (HasSunMarker(player, MOD_FLAME_BURST) && Ready(state.FlameBurstAt, FLAME_BURST_EVERY_MS)
                && flame->GetDuration() > 0)
            {
                state.FlameBurstAt = Now();
                for (Unit* enemy : others)
                    if (enemy->IsAlive() && !enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
                        if (Aura* copy = player->AddAura(flame->GetId(), enemy))
                        {
                            copy->SetMaxDuration(flame->GetDuration());
                            copy->SetDuration(flame->GetDuration());
                        }
            }
        }
        if (host->IsAlive())
        {
            Lasting(player, host, SPELL_BROKEN_CORE, BROKEN_CORE_MS);
            state.CoreLanced.erase(host->GetGUID());
        }
        if (HasSunMarker(player, MOD_SCALDING_GROUND))
        {
            state.ScaldAt = at;
            state.ScaldMap = player->GetMapId();
            state.ScaldUntil = Now() + SCALDING_MS;
            state.ScaldTick = power * SCALDING_POWER;
            state.ScaldTimer = 0;
            PlaceDecals(player, SPELL_SCALDING_GROUND, { at });
        }
    }

    // A frost spell (Frostbolt; Ice Lance with Frozen Flash; Frostfire Bolt) on the target: the shard it reaches
    // fractures.
    void SunFrost(Player* player, Unit* target, float scale)
    {
        State& state = StateOf(player);
        auto shard = ShardFor(player, target);
        if (shard == state.Shards.end())
            return;
        State::Sunshard taken = *shard;
        state.Shards.erase(shard);
        DrawAnchors(player);
        Fracture(player, target, taken, scale);
    }

    // Fireball (or Frostfire Bolt: scale) on a Broken Core: the collapse, 60% (Implosion 50% more) to the host and
    // up to 4 within 6 yards of it, each taking a new Sunshard; Chain Reaction, Second Sunrise. False: no Core.
    bool Collapse(Player* player, Unit* host, float scale)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (!host->GetAura(SPELL_BROKEN_CORE, me))
            return false;
        host->RemoveAurasDueToSpell(SPELL_BROKEN_CORE, me);
        state.CoreLanced.erase(host->GetGUID());
        float power = SunPower(player);
        float collapse = power * COLLAPSE_POWER * scale * (HasSunMarker(player, MOD_IMPLOSION) ? IMPLOSION : 1.0f);
        std::vector<Unit*> hit = { host };
        for (Unit* enemy : EnemiesAround(player, host, COLLAPSE_RADIUS))
            if (enemy != host && hit.size() <= COLLAPSE_TARGETS)
                hit.push_back(enemy);
        host->CastSpell(host, SPELL_COLLAPSE_LOOK, true);
        for (Unit* enemy : hit)
            Strike(player, enemy, SPELL_COLLAPSE, collapse);
        if (HasSunMarker(player, MOD_CHAIN_REACTION))
        {
            bool chained = false;
            for (Unit* other : EnemiesAround(player, host, CHAIN_RADIUS))
            {
                auto shard = std::find_if(state.Shards.begin(), state.Shards.end(),
                    [other](State::Sunshard const& each) { return each.Host == other->GetGUID(); });
                if (other == host || shard == state.Shards.end())
                    continue;
                State::Sunshard taken = *shard;
                state.Shards.erase(shard);
                DrawAnchors(player);
                Fracture(player, other, taken, CHAIN_SHARE);
                chained = true;
                break;
            }
            if (!chained && host->IsAlive())
                Strike(player, host, SPELL_FRACTURE, power * FRACTURE_HOST * CHAIN_SHARE);
        }
        if (HasSunMarker(player, MOD_SECOND_SUNRISE))
        {
            std::vector<ObjectGuid> struck;
            for (Unit* enemy : hit)
                struck.push_back(enemy->GetGUID());
            float again = collapse * SUNRISE_SHARE;
            player->m_Events.AddEventAtOffset([player, struck, again]()
            {
                if (!player->IsInWorld() || !player->IsAlive())
                    return;
                for (ObjectGuid const& guid : struck)
                    if (Unit* target = ObjectAccessor::GetUnit(*player, guid); Valid(player, target))
                    {
                        if (guid == struck.front())
                            target->CastSpell(target, SPELL_COLLAPSE_LOOK, true);
                        Strike(player, target, SPELL_COLLAPSE, again);
                    }
            }, Milliseconds(SUNRISE_DELAY_MS));
        }
        for (Unit* enemy : hit)
            if (enemy->IsAlive())
                Embed(player, enemy, false);
        return true;
    }

    // The Shattered Sun's spells (the Hero's own): Fireball (collapse, else a shard), Frostbolt (a fracture), Ice
    // Lance (its Core hit; Frozen Flash), Chain Lightning (Storm Shard), Frostfire Bolt (Frostfire Collapse).
    void SunSpell(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        switch (firstRank)
        {
            case SPELL_FIREBALL:
                if (!Collapse(player, target, 1.0f) && target->IsAlive())
                    Embed(player, target, false);
                break;
            case SPELL_FROSTFIRE_BOLT:
                if (!HasSunMarker(player, MOD_FROSTFIRE_COLLAPSE) || Collapse(player, target, FROSTFIRE_SHARE))
                    break;
                if (ShardFor(player, target) != state.Shards.end())
                    SunFrost(player, target, FROSTFIRE_SHARE);
                else if (target->IsAlive())
                    Embed(player, target, false);
                break;
            case SPELL_CHAIN_LIGHTNING:
                if (HasSunMarker(player, MOD_STORM_SHARD) && target->IsAlive()
                    && !target->GetAura(SPELL_BROKEN_CORE, me))
                    Embed(player, target, true);
                break;
            case SPELL_FROSTBOLT:
                SunFrost(player, target, 1.0f);
                break;
            case SPELL_ICE_LANCE:
                if (target->GetAura(SPELL_BROKEN_CORE, me) && state.CoreLanced.insert(target->GetGUID()).second)
                {
                    bool shattering = HasSunMarker(player, MOD_SHATTERING_LANCE);
                    float lance = RunePower(player, SPELL_SCHOOL_MASK_FROST, 0)
                        * (shattering ? SHATTERING_LANCE_POWER : CORE_LANCE_POWER);
                    Strike(player, target, SPELL_CORE_LANCE, lance);
                    if (shattering)
                    {
                        std::size_t count = SHATTERING_TARGETS;
                        for (Unit* enemy : EnemiesAround(player, target, SHATTERING_RADIUS))
                            if (enemy != target && count)
                            {
                                Strike(player, enemy, SPELL_CORE_LANCE, lance);
                                --count;
                            }
                        player->RemoveAurasDueToSpell(SPELL_SHATTERING_LANCE);
                        player->CastSpell(player, SPELL_SHATTERING_LANCE, true);
                    }
                }
                if (HasSunMarker(player, MOD_FROZEN_FLASH) && Ready(state.FrozenFlashAt, FROZEN_FLASH_EVERY_MS)
                    && ShardFor(player, target) != state.Shards.end())
                {
                    state.FrozenFlashAt = Now();
                    SunFrost(player, target, 1.0f);
                }
                break;
            default:
                break;
        }
    }

    // Scalding Ground's ticks; the shards' times.
    void SunTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        std::size_t before = state.Shards.size();
        auto gone = [player](State::Sunshard const& shard)
        {
            Unit* host = ObjectAccessor::GetUnit(*player, shard.Host);
            bool anchored = HasSunMarker(player, MOD_SOLAR_ANCHOR);
            return Now() >= shard.Until || (!anchored && (!host || !host->IsAlive()));
        };
        state.Shards.erase(std::remove_if(state.Shards.begin(), state.Shards.end(), gone), state.Shards.end());
        if (state.Shards.size() != before)
        {
            if (state.Shards.empty())
                player->RemoveDynObject(SPELL_SOLAR_ANCHOR);
            else
                DrawAnchors(player);
        }
        if (!state.ScaldUntil)
            return;
        if (Now() >= state.ScaldUntil || state.ScaldMap != player->GetMapId())
        {
            state.ScaldUntil = 0;
            player->RemoveDynObject(SPELL_SCALDING_GROUND);
            return;
        }
        state.ScaldTimer += diff;
        if (state.ScaldTimer < 1000)
            return;
        state.ScaldTimer = 0;
        int32 damage = std::max<int32>(1, int32(state.ScaldTick));
        for (Unit* enemy : EnemiesIn(player, Circle(state.ScaldAt, SCALDING_RADIUS), SUN_TARGETS))
            player->CastCustomSpell(enemy, SPELL_FRACTURE, &damage, nullptr, nullptr, true);
    }

    // ---- The Hungering Rift ------------------------------------------------------------------------------------

    uint32 KnownRank(Player* player, uint32 firstRank);
    TempSummon* SummonFlier(Player* player, uint32 entry, Position const& at, uint32 ms, uint32 form);
    void Dismiss(Player* player, ObjectGuid guid);

    bool HasRiftMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_RIFT_MODIFIER_FIRST, modifier);
    }

    // The Hero's distinct damage over time effects on the unit (5 at most).
    uint32 OwnDots(Player* player, Unit* unit)
    {
        std::set<uint32> dots;
        for (auto const& [id, application] : unit->GetAppliedAuras())
        {
            Aura const* aura = application->GetBase();
            if (aura->GetCasterGUID() != player->GetGUID())
                continue;
            for (uint8 i = 0; i < MAX_SPELL_EFFECTS; ++i)
                if (AuraEffect const* effect = aura->GetEffect(i); effect
                    && (effect->GetAuraType() == SPELL_AURA_PERIODIC_DAMAGE
                        || effect->GetAuraType() == SPELL_AURA_PERIODIC_LEECH
                        || effect->GetAuraType() == SPELL_AURA_PERIODIC_DAMAGE_PERCENT
                        || (effect->GetAuraType() == SPELL_AURA_PERIODIC_DUMMY && DotDamageSpell(aura->GetId()))))
                    dots.insert(aura->GetSpellInfo()->GetFirstRankSpell()->Id);
        }
        return std::min<uint32>(LASH_MOST_DOTS, uint32(dots.size()));
    }

    bool OwnCorruption(Player* player, Unit* unit)
    {
        return unit && unit->GetAuraOfRankedSpell(SPELL_CORRUPTION, player->GetGUID());
    }

    // How many Rifts the Hero may hold open (Fourth Mouth: 4), and for how long each opens (Lingering Rift: 8 sec).
    std::size_t MostRifts(Player* player)
    {
        return HasRiftMarker(player, MOD_FOURTH_MOUTH) ? FOURTH_MOUTH : MAX_RIFTS;
    }

    int32 RiftMs(Player* player)
    {
        return HasRiftMarker(player, MOD_LINGERING_RIFT) ? LINGERING_RIFT_MS : RIFT_MS;
    }

    // The open Rift on the host (nullptr: none).
    State::RiftState* RiftOn(Player* player, Unit* host)
    {
        for (State::RiftState& rift : StateOf(player).Rifts)
            if (rift.Host == host->GetGUID() && Now() < rift.Until)
                return &rift;
        return nullptr;
    }

    // Collapsing Rift: a closing Rift's collapse, 27% of spell power on its host and every Corruption target of the
    // Hero's within 8 yards of it.
    void CollapseRift(Player* player, Unit* host)
    {
        float collapse = RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_SHADOW_BOLT) * RIFT_COLLAPSE_POWER;
        std::vector<Unit*> struck = { host };
        for (Unit* enemy : EnemiesAround(player, host, RIFT_REACH))
            if (enemy != host && OwnCorruption(player, enemy))
                struck.push_back(enemy);
        for (Unit* enemy : struck)
            if (enemy->IsAlive())
                Strike(player, enemy, SPELL_COLLAPSING_RIFT, collapse);
    }

    // The Rift at index closes (collapse: it ran out or a new one took its place, Collapsing Rift's collapse).
    void CloseRift(Player* player, std::size_t index, bool collapse)
    {
        State& state = StateOf(player);
        if (index >= state.Rifts.size())
            return;
        ObjectGuid guid = state.Rifts[index].Host;
        state.Rifts.erase(state.Rifts.begin() + index);
        Unit* host = guid ? ObjectAccessor::GetUnit(*player, guid) : nullptr;
        if (!host)
            return;
        host->RemoveAurasDueToSpell(SPELL_HUNGERING_RIFT, player->GetGUID());
        if (collapse && HasRiftMarker(player, MOD_COLLAPSING_RIFT) && host->IsInWorld())
            CollapseRift(player, host);
    }

    // Every Rift of the Hero's closes, nothing collapsing (a map change, a logout, the rune let go).
    void CloseRifts(Player* player)
    {
        State& state = StateOf(player);
        while (!state.Rifts.empty())
            CloseRift(player, state.Rifts.size() - 1, false);
    }

    // A Rift opened on the host, or the one there renewed (its lashes keep their time); a new one past the most
    // closes the oldest first. Fresh: whether it is a new one.
    State::RiftState* OpenRift(Player* player, Unit* host, bool* fresh = nullptr)
    {
        State& state = StateOf(player);
        int32 ms = RiftMs(player);
        Lasting(player, host, SPELL_HUNGERING_RIFT, ms);
        if (State::RiftState* rift = RiftOn(player, host))
        {
            rift->Until = Now() + ms;
            rift->Grown = 0;
            if (fresh)
                *fresh = false;
            return rift;
        }
        state.Rifts.erase(std::remove_if(state.Rifts.begin(), state.Rifts.end(), [](State::RiftState const& rift)
        {
            return Now() >= rift.Until;
        }), state.Rifts.end());
        if (state.Rifts.size() >= MostRifts(player))
        {
            auto oldest = std::min_element(state.Rifts.begin(), state.Rifts.end(),
                [](State::RiftState const& a, State::RiftState const& b) { return a.Born < b.Born; });
            CloseRift(player, std::size_t(oldest - state.Rifts.begin()), true);
        }
        State::RiftState rift;
        rift.Host = host->GetGUID();
        rift.At = host->GetPosition();
        rift.Map = player->GetMapId();
        rift.Born = Now();
        rift.LashAt = Now();
        rift.Until = Now() + ms;
        state.Rifts.push_back(rift);
        if (fresh)
            *fresh = true;
        return &state.Rifts.back();
    }

    // Last Gasp's eruption about the unit.
    void RiftEruption(Player* player, Unit* at, float share)
    {
        float burst = RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_SHADOW_BOLT) * LAST_GASP_POWER * share;
        std::size_t count = 0;
        for (Unit* enemy : EnemiesAround(player, at, LAST_GASP_RADIUS))
            if (count++ < LAST_GASP_TARGETS)
                Strike(player, enemy, SPELL_LAST_GASP, burst);
    }

    // One lash of the Rift: its host, and every other enemy with the Hero's Corruption within 8 yards of it for 30%
    // (Gaping Maw: 50%, 12 yards), each 5% more for each of the Hero's damage over time effects on it; Shadow Bolt's
    // pending 20% more. On the host: Devouring Maw, Haunted Maw (60% more each, Haunt there 1 sec longer); on each
    // enemy struck: Painful Anchoring (30% more on their Shadow Word: Pain), Hellmaw (20% of spell power as Fire on
    // their Immolate), Lingering Torment (half of it again over 6 sec), and every third lash Doom Echo (60% of spell
    // power on their Curse of Agony). Open Wound: 15% more a lash in a row (45% at most); Endless Appetite: the Rift
    // 1 sec longer (4 sec a Rift); Last Gasp: every third lash erupts about the host.
    void Lash(Player* player, State::RiftState& rift, Unit* host)
    {
        ObjectGuid me = player->GetGUID();
        float power = RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_SHADOW_BOLT);
        float base = power * LASH_POWER;
        if (rift.Pending)
        {
            base *= RIFT_PENDING;
            rift.Pending = false;
        }
        if (HasRiftMarker(player, MOD_RIFT_OPEN_WOUND))
            base *= 1.0f + std::min(OPEN_WOUND_MOST, OPEN_WOUND_STEP * float(rift.InRow++));
        bool third = ++rift.Lashes % 3 == 0;
        bool haunted = false;
        if (HasRiftMarker(player, MOD_HAUNTED_MAW))
            if (Aura* haunt = host->GetAuraOfRankedSpell(SPELL_HAUNT, me))
            {
                haunted = true;
                ExtendAura(haunt, HAUNTED_MAW_MS, HAUNTED_MAW_MOST_MS);
            }
        if (HasRiftMarker(player, MOD_ENDLESS_APPETITE) && rift.Grown < uint32(APPETITE_MOST_MS))
        {
            uint32 more = std::min<uint32>(APPETITE_MS, APPETITE_MOST_MS - rift.Grown);
            rift.Grown += more;
            rift.Until += more;
            if (Aura* aura = host->GetAura(SPELL_HUNGERING_RIFT, me))
            {
                aura->SetMaxDuration(aura->GetMaxDuration() + int32(more));
                aura->SetDuration(aura->GetDuration() + int32(more));
            }
        }
        bool gaping = HasRiftMarker(player, MOD_GAPING_MAW);
        float share = gaping ? GAPING_SHARE : OTHERS_SHARE;
        std::vector<Unit*> struck = { host };
        for (Unit* enemy : EnemiesAround(player, host, gaping ? GAPING_REACH : RIFT_REACH))
            if (enemy != host && OwnCorruption(player, enemy))
                struck.push_back(enemy);
        float fire = RunePower(player, SPELL_SCHOOL_MASK_FIRE, 0) * HELLMAW_POWER;
        for (Unit* enemy : struck)
        {
            if (!enemy->IsAlive())
                continue;
            bool onHost = enemy == host;
            float lash = base * (1.0f + LASH_PER_DOT * float(OwnDots(player, enemy))) * (onHost ? 1.0f : share);
            if (onHost && HasRiftMarker(player, MOD_DEVOURING_MAW))
                lash *= DEVOURING_MAW;
            if (onHost && haunted)
                lash *= HAUNTED_MAW;
            if (HasRiftMarker(player, MOD_PAINFUL_ANCHORING) && enemy->GetAuraOfRankedSpell(SPELL_SHADOW_WORD_PAIN, me))
                lash *= PAINFUL;
            bool immolated = HasRiftMarker(player, MOD_HELLMAW) && enemy->GetAuraOfRankedSpell(SPELL_IMMOLATE, me);
            bool agony = third && HasRiftMarker(player, MOD_DOOM_ECHO)
                && enemy->GetAuraOfRankedSpell(SPELL_CURSE_OF_AGONY, me);
            Strike(player, enemy, SPELL_RIFT_LASH, lash);
            if (immolated && enemy->IsAlive())
                Strike(player, enemy, SPELL_HELLMAW, fire);
            if (HasRiftMarker(player, MOD_LINGERING_TORMENT) && enemy->IsAlive())
                AddDot(player, enemy, SPELL_LINGERING_TORMENT, lash * TORMENT_SHARE, TORMENT_MS);
            if (agony && enemy->IsAlive())
                Strike(player, enemy, SPELL_DOOM_ECHO, power * DOOM_ECHO_POWER);
        }
        if (third && HasRiftMarker(player, MOD_LAST_GASP))
            RiftEruption(player, host, 1.0f);
    }

    // Each Rift's lashes, timed from its opening (2 sec apart, 1.5 in Drain Soul on its host): a lash falling on
    // its last moment still lands, so a 6 sec Rift lashes 3 times; run out, it collapses (Collapsing Rift). Its
    // host's death: Last Gasp's half eruption, Endless Appetite's move to a Corruption target within 15 yards.
    void RiftTick(Player* player, uint32 /*diff*/)
    {
        State& state = StateOf(player);
        for (std::size_t i = 0; i < state.Rifts.size();)
        {
            if (state.Rifts[i].Map != player->GetMapId())
            {
                CloseRift(player, i, false);
                continue;
            }
            bool ending = Now() >= state.Rifts[i].Until;
            Unit* host = ObjectAccessor::GetUnit(*player, state.Rifts[i].Host);
            if (!host || !host->IsAlive())
            {
                if (HasRiftMarker(player, MOD_LAST_GASP) && host && state.Rifts[i].Lashes % 3)
                    RiftEruption(player, host, LAST_GASP_DEATH);
                Unit* next = nullptr;
                if (HasRiftMarker(player, MOD_ENDLESS_APPETITE) && host && !ending)
                    for (Unit* enemy : EnemiesAround(player, host, APPETITE_REACH))
                        if (enemy != host && OwnCorruption(player, enemy) && !RiftOn(player, enemy))
                        {
                            next = enemy;
                            break;
                        }
                if (!next)
                {
                    CloseRift(player, i, false);
                    continue;
                }
                state.Rifts[i].Host = next->GetGUID();
                Lasting(player, next, SPELL_HUNGERING_RIFT, int32(state.Rifts[i].Until - Now()));
                ++i;
                continue;
            }
            State::RiftState& rift = state.Rifts[i];
            bool reach = !HasRiftMarker(player, MOD_RIFT_OPEN_WOUND)
                || host->GetExactDist2d(&rift.At) <= OPEN_WOUND_REACH;
            Spell* channel = player->GetCurrentSpell(CURRENT_CHANNELED_SPELL);
            bool draining = channel && channel->m_spellInfo->GetFirstRankSpell()->Id == SPELL_DRAIN_SOUL
                && player->GetGuidValue(UNIT_FIELD_CHANNEL_OBJECT) == host->GetGUID();
            uint32 every = draining ? DRAIN_LASH_MS : LASH_MS, now = std::min(Now(), rift.Until);
            if (now - rift.LashAt >= every)
            {
                // On its time (a late update does not push the next one back), never more than one behind.
                rift.LashAt = now - rift.LashAt >= 2 * every ? now : rift.LashAt + every;
                if (reach)
                    Lash(player, rift, host);
                else
                    rift.InRow = 0;
            }
            if (Now() >= state.Rifts[i].Until)
            {
                CloseRift(player, i, true);
                continue;
            }
            ++i;
        }
    }

    // Shadow Bolt and Death Coil (the Hero's own) with the Hungering Rift: on their Corruption target, a Rift opened
    // or renewed; Shadow Bolt on a Rift's host makes its next lash 20% stronger.
    void RiftHit(Player* player, Unit* target, uint32 firstRank)
    {
        bool deathCoil = firstRank == SPELL_DEATH_COIL_DK || firstRank == SPELL_DEATH_COIL_WARLOCK;
        if (firstRank != SPELL_SHADOW_BOLT && !deathCoil)
            return;
        if (firstRank == SPELL_SHADOW_BOLT)
            if (State::RiftState* rift = RiftOn(player, target))
                rift->Pending = true;
        if (OwnCorruption(player, target))
            OpenRift(player, target);
    }

    // Seed of Corruption's detonation (the Hero's own) about its seeded enemy: a Rift opened there (renewed); Seeded
    // Ground, a new one lashes at once; Brood Maw, the one already there lashes at once (keeping its rhythm).
    void RiftSeed(Player* player, ObjectGuid seeded)
    {
        Unit* host = ObjectAccessor::GetUnit(*player, seeded);
        if (!player->IsInWorld() || !player->HasAura(SPELL_RUNE_HUNGERING_RIFT) || !Valid(player, host))
            return;
        bool fresh = false;
        State::RiftState* rift = OpenRift(player, host, &fresh);
        if ((fresh && HasRiftMarker(player, MOD_SEEDED_GROUND)) || (!fresh && HasRiftMarker(player, MOD_BROOD_MAW)))
            Lash(player, *rift, host);
    }

    // Seed of Corruption's detonation striking an enemy without the Hero's Corruption: it leaves their Corruption
    // there (their best rank).
    void SeedCorruption(Player* player, Unit* enemy)
    {
        if (!enemy->IsAlive() || OwnCorruption(player, enemy))
            return;
        if (uint32 rank = KnownRank(player, SPELL_CORRUPTION))
            player->AddAura(rank, enemy);
    }

    // ---- Howling North -----------------------------------------------------------------------------------------

    bool HasNorthMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_NORTH_MODIFIER_FIRST, modifier);
    }

    bool Northwind(Player* player, Unit* unit)
    {
        return unit && unit->GetAura(SPELL_NORTHWIND, player->GetGUID());
    }

    // The Hero's attack power with their Frost damage bonuses: what the gale, the storm and the wind grow from.
    float NorthPower(Player* player)
    {
        return player->GetTotalAttackPowerValue(BASE_ATTACK) * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST);
    }

    // The enemies the Hero's Northwind marks (the nearest 5): none once their last Howling Blast's marks have run out.
    std::vector<Unit*> NorthMarked(Player* player)
    {
        std::vector<Unit*> marked;
        uint32 at = StateOf(player).NorthwindAt;
        if (!at || Now() - at > uint32(NORTHWIND_MS))
            return marked;
        for (Unit* enemy : EnemiesAround(player, player, NORTHWIND_RANGE))
            if (marked.size() < NORTHWIND_TARGETS && Northwind(player, enemy))
                marked.push_back(enemy);
        return marked;
    }

    uint8 GaleForce(Player* player)
    {
        Aura* aura = player->GetAura(SPELL_GALE_FORCE);
        return aura ? aura->GetStackAmount() : 0;
    }

    // The gale whipped up: Gale Force up by stacks (5 at most), 20 sec again.
    void NorthWhip(Player* player, uint8 stacks)
    {
        uint8 have = GaleForce(player);
        Aura* aura = player->GetAura(SPELL_GALE_FORCE);
        if (!aura)
            aura = player->AddAura(SPELL_GALE_FORCE, player);
        if (!aura)
            return;
        aura->SetStackAmount(std::min<uint8>(GALE_MOST, have + stacks));
        aura->RefreshDuration();
    }

    // The Hero's own Death and Decay on the ground, if any (Decaying Ice).
    DynamicObject* NorthDecay(Player* player)
    {
        for (uint32 id = SPELL_DEATH_AND_DECAY; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (DynamicObject* ground = player->GetDynObject(id))
                return ground;
        return nullptr;
    }

    // The gale's second: ice and wind on every marked enemy (Gale Force's 8% a stack; Glacial Edge, Decaying Ice,
    // Glacial Flow), Rime Shards chipped off into a neighbour.
    void NorthGale(Player* player)
    {
        std::vector<Unit*> marked = NorthMarked(player);
        if (marked.empty())
            return;
        ObjectGuid me = player->GetGUID();
        float tick = NorthPower(player) * GALE_AP * (1.0f + GALE_STACK * GaleForce(player));
        if (HasNorthMarker(player, MOD_GLACIAL_EDGE))
            tick *= GLACIAL_EDGE;
        DynamicObject* decay = HasNorthMarker(player, MOD_DECAYING_ICE) ? NorthDecay(player) : nullptr;
        bool flow = HasNorthMarker(player, MOD_GLACIAL_FLOW), shards = HasNorthMarker(player, MOD_RIME_SHARDS);
        for (Unit* enemy : marked)
        {
            float amount = tick;
            if (decay && enemy->GetExactDist2d(decay) <= decay->GetRadius())
                amount *= DECAYING_ICE;
            if (flow && enemy->HasAura(SPELL_FROST_FEVER, me))
                amount *= GLACIAL_FLOW;
            Unit* neighbour = nullptr;
            if (shards)
                for (Unit* other : EnemiesAround(player, enemy, RIME_SHARD_RANGE))
                    if (other != enemy)
                    {
                        neighbour = other;
                        break;
                    }
            Strike(player, enemy, SPELL_NORTHWIND_GALE, amount);
            if (neighbour && neighbour->IsAlive())
                Strike(player, neighbour, SPELL_RIME_SHARDS, amount * RIME_SHARD_SHARE);
        }
    }

    // The Howling Storm: the gale at its peak breaks over every marked enemy (Eye of the Storm, Icy Wound) and calms
    // (Cold Recovery keeps a stack); Northern Endurance and Winter's Mending follow it.
    void NorthStorm(Player* player)
    {
        State& state = StateOf(player);
        float storm = NorthPower(player) * STORM_AP
            * (HasNorthMarker(player, MOD_EYE_OF_THE_STORM) ? EYE_OF_THE_STORM : 1.0f);
        bool wound = HasNorthMarker(player, MOD_ICY_WOUND);
        for (Unit* enemy : NorthMarked(player))
        {
            Strike(player, enemy, SPELL_HOWLING_STORM, storm);
            if (wound && enemy->IsAlive())
                AddDot(player, enemy, SPELL_ICY_WOUND, storm * ICY_WOUND_SHARE, NORTH_DOT_MS);
        }
        if (Aura* aura = player->GetAura(SPELL_GALE_FORCE))
        {
            if (HasNorthMarker(player, MOD_COLD_RECOVERY))
                aura->SetStackAmount(COLD_RECOVERY_KEEP);
            else
                aura->Remove();
        }
        if (HasNorthMarker(player, MOD_NORTHERN_ENDURANCE))
        {
            Lasting(player, player, SPELL_NORTHERN_ENDURANCE, ENDURANCE_SPEED_MS);
            state.EnduranceUntil = Now() + ENDURANCE_MS;
        }
        if (HasNorthMarker(player, MOD_WINTERS_MENDING))
            state.MendingUntil = Now() + WINTERS_MENDING_MS;
    }

    // Rimeblade: a blade torn out of the gale through the target, piercing the line behind it for half.
    void NorthRimeblade(Player* player, Unit* target)
    {
        float blade = NorthPower(player) * RIMEBLADE_AP;
        Position from = player->GetPosition();
        Position end = Toward(from, player->GetAngle(target), NORTH_LINE);
        float behind = player->GetExactDist2d(target);
        std::vector<Unit*> pierced;
        for (Unit* enemy : EnemiesAround(player, player, NORTH_LINE))
            if (enemy != target && pierced.size() < RIMEBLADE_PIERCES && player->GetExactDist2d(enemy) > behind
                && SegmentDist(enemy->GetPosition(), from, end) <= NORTH_HALF_WIDTH)
                pierced.push_back(enemy);
        Strike(player, target, SPELL_RIMEBLADE, blade);
        for (Unit* enemy : pierced)
            if (enemy->IsAlive())
                Strike(player, enemy, SPELL_RIMEBLADE, blade * RIMEBLADE_PIERCE);
    }

    // Chains of Ice on a mark: the ground under it frozen (one field at a time).
    void NorthFreeze(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        if (state.NorthFieldUntil && Now() < state.NorthFieldUntil)
            return;
        state.NorthFieldAt = target->GetPosition();
        state.NorthFieldMap = player->GetMapId();
        state.NorthFieldUntil = Now() + NORTH_FIELD_MS;
        state.NorthFieldTimer = 0;
        PlaceDecals(player, SPELL_NORTH_FIELD, { state.NorthFieldAt });
    }

    // Howling North's abilities (the Hero's own): Howling Blast marks; on a marked enemy Obliterate whips the gale
    // up or, at its peak, unleashes the storm, Frost Strike whips it with the wind behind it, Icy Touch whips it
    // twice and Chains of Ice freezes the ground.
    void NorthHit(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_HOWLING_BLAST)
        {
            if (!Ready(state.NorthwindAt, NORTHWIND_WINDOW_MS) && state.NorthMarks >= NORTHWIND_TARGETS)
                return;
            if (Ready(state.NorthwindAt, NORTHWIND_WINDOW_MS))
            {
                state.NorthwindAt = Now();
                state.NorthMarks = 0;
            }
            ++state.NorthMarks;
            Lasting(player, target, SPELL_NORTHWIND, NORTHWIND_MS);
            return;
        }
        if (!Northwind(player, target))
            return;
        uint8 whip = HasNorthMarker(player, MOD_WINTERS_REACH) ? WINTERS_REACH_WHIP : NORTH_STRIKE_WHIP;
        switch (firstRank)
        {
            case SPELL_OBLITERATE:
                if (HasNorthMarker(player, MOD_RIMEBLADE) && target->IsAlive())
                    NorthRimeblade(player, target);
                if (GaleForce(player) >= GALE_MOST)
                    NorthStorm(player);
                else
                    NorthWhip(player, whip);
                break;
            case SPELL_FROST_STRIKE:
                if (target->IsAlive())
                    Strike(player, target, SPELL_NORTH_WIND, NorthPower(player)
                        * (HasNorthMarker(player, MOD_WINTERS_RETURN) ? WINTERS_RETURN_AP : NORTH_WIND_AP));
                NorthWhip(player, whip);
                break;
            case SPELL_ICY_TOUCH:
                NorthWhip(player, HasNorthMarker(player, MOD_SHARPENED_WIND) ? SHARPENED_WHIP : NORTH_ICY_WHIP);
                break;
            case SPELL_CHAINS_OF_ICE:
                NorthFreeze(player, target);
                break;
            default:
                break;
        }
    }

    // Horn of Winter with Horn of the North: a gust through the gale on every marked enemy, and 2 stacks.
    void NorthHorn(Player* player)
    {
        if (!HasNorthMarker(player, MOD_HORN_OF_THE_NORTH))
            return;
        std::vector<Unit*> marked = NorthMarked(player);
        if (marked.empty())
            return;
        float gust = NorthPower(player) * HORN_OF_THE_NORTH_AP;
        for (Unit* enemy : marked)
            Strike(player, enemy, SPELL_HORN_OF_THE_NORTH, gust);
        NorthWhip(player, HORN_WHIP);
    }

    // Death Strike's heal after the storm (Winter's Mending: 30% more; spent).
    float NorthMending(Player* player, float heal)
    {
        State& state = StateOf(player);
        if (!state.MendingUntil)
            return heal;
        if (Now() < state.MendingUntil)
            heal *= WINTERS_MENDING;
        state.MendingUntil = 0;
        return heal;
    }

    // Frost Strike's damage after the storm: Northern Endurance's 50% more (spent).
    float NorthStrikeDamage(Player* player, float damage)
    {
        State& state = StateOf(player);
        if (!state.EnduranceUntil)
            return damage;
        if (Now() < state.EnduranceUntil)
            damage *= ENDURANCE_STRIKE;
        state.EnduranceUntil = 0;
        return damage;
    }

    // The gale's seconds; the frozen ground's ticks (Frozen Ground: 50% more, and its slow).
    void NorthTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        state.GaleTimer += diff;
        if (state.GaleTimer >= GALE_EVERY_MS)
        {
            state.GaleTimer = 0;
            if (player->HasAura(SPELL_RUNE_HOWLING_NORTH))
                NorthGale(player);
        }
        if (!state.NorthFieldUntil)
            return;
        if (Now() >= state.NorthFieldUntil || state.NorthFieldMap != player->GetMapId())
        {
            state.NorthFieldUntil = 0;
            player->RemoveDynObject(SPELL_NORTH_FIELD);
            return;
        }
        state.NorthFieldTimer += diff;
        if (state.NorthFieldTimer < 1000)
            return;
        state.NorthFieldTimer = 0;
        bool frozen = HasNorthMarker(player, MOD_FROZEN_GROUND);
        float tick = std::max(RunePower(player, SPELL_SCHOOL_MASK_FROST, 0), NorthPower(player)) * NORTH_FIELD_POWER
            * (frozen ? FROZEN_GROUND_MORE : 1.0f);
        for (Unit* enemy : EnemiesIn(player, Circle(state.NorthFieldAt, NORTH_FIELD_RADIUS), NORTH_FIELD_TARGETS))
        {
            Strike(player, enemy, SPELL_NORTH_FIELD_TICK, tick);
            if (frozen && enemy->IsAlive())
                Lasting(player, enemy, SPELL_FROZEN_GROUND, 2000);
        }
    }

    // ---- Trueshot ----------------------------------------------------------------------------------------------

    bool HasTrueshotMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_TRUESHOT_MODIFIER_FIRST, modifier);
    }

    // The Hero's Aim (0 none).
    uint8 AimOf(Player* player)
    {
        Aura* aim = player->GetAura(SPELL_AIM);
        return aim ? aim->GetStackAmount() : 0;
    }

    // n more Aim (5 at most; Scattered Aim 7), 20 sec from now.
    void GiveAim(Player* player, uint8 n)
    {
        uint8 most = HasTrueshotMarker(player, MOD_SCATTERED_AIM) ? SCATTERED_AIM_MOST : AIM_MOST;
        uint8 held = AimOf(player);
        Aura* aim = player->GetAura(SPELL_AIM);
        if (!aim && !(aim = player->AddAura(SPELL_AIM, player)))
            return;
        aim->SetStackAmount(std::min<uint8>(most, held + n));
        aim->SetMaxDuration(AIM_MS);
        aim->SetDuration(AIM_MS);
    }

    // Trueshot released: the rune's shot at its target, all the Aim spent in it. 100% of the ranged weapon's damage
    // (ranged attack power in it) plus 70% of ranged attack power, plus 25% of it an Aim (Steady Aim 45%); Perfect
    // Shot, Executioner; Deadeye's crit, worn for the shot's cast only (the crit is rolled as it is loosed). Its
    // landing: TrueshotLanded.
    void ReleaseTrueshot(Player* player, Unit* target)
    {
        if (!target)
            return;
        uint8 aim = AimOf(player);
        player->RemoveAurasDueToSpell(SPELL_AIM);
        float rap = player->GetTotalAttackPowerValue(RANGED_ATTACK);
        float weapon = (player->GetFloatValue(UNIT_FIELD_MINRANGEDDAMAGE)
            + player->GetFloatValue(UNIT_FIELD_MAXRANGEDDAMAGE)) / 2.0f;
        float shot = (weapon * TRUESHOT_WEAPON + rap * (TRUESHOT_RAP
            + (HasTrueshotMarker(player, MOD_STEADY_AIM) ? STEADY_AIM_RAP : AIM_RAP) * float(aim)))
            * SchoolBonus(player, SPELL_SCHOOL_MASK_NORMAL);
        if (HasTrueshotMarker(player, MOD_PERFECT_SHOT))
            shot *= PERFECT_SHOT;
        if (HasTrueshotMarker(player, MOD_TRUESHOT_EXECUTIONER) && target->HealthBelowPct(EXECUTIONER_BELOW_PCT))
            shot *= EXECUTIONER_MORE;
        StateOf(player).TrueshotShot = shot;
        bool deadeye = aim && HasTrueshotMarker(player, MOD_DEADEYE);
        if (deadeye)
        {
            int32 crit = int32(DEADEYE_PER_AIM * float(aim));
            player->CastCustomSpell(player, SPELL_DEADEYE, &crit, nullptr, nullptr, true);
        }
        Strike(player, target, SPELL_TRUESHOT_SHOT, shot);
        if (deadeye)
            player->RemoveAurasDueToSpell(SPELL_DEADEYE);
    }

    // Arcane Shot's or Chimera Shot's damage: Exposed Target (one shot 20% more; Marked Weakness two 60%), Follow-Up
    // Shot (the next Arcane Shot within 6 sec 35% more, and 2 more Aim from it).
    float TrueshotDamage(Player* player, Unit* target, uint32 firstRank, float damage, bool triggered)
    {
        State& state = StateOf(player);
        if ((firstRank != SPELL_ARCANE_SHOT && firstRank != SPELL_CHIMERA_SHOT) || triggered)
            return damage;
        if (state.ExposedTarget == target->GetGUID() && state.ExposedShots
            && target->GetAura(SPELL_EXPOSED_TARGET, player->GetGUID()))
        {
            damage *= HasTrueshotMarker(player, MOD_MARKED_WEAKNESS) ? MARKED_WEAKNESS : EXPOSED_MORE;
            if (!--state.ExposedShots)
            {
                target->RemoveAurasDueToSpell(SPELL_EXPOSED_TARGET, player->GetGUID());
                state.ExposedTarget.Clear();
            }
        }
        if (firstRank == SPELL_ARCANE_SHOT && state.FollowUpUntil)
        {
            if (Now() < state.FollowUpUntil)
            {
                damage *= FOLLOW_UP_MORE;
                state.FollowUpAim = true;
            }
            state.FollowUpUntil = 0;
        }
        return damage;
    }

    // Trueshot's shot landing (crit: it critically struck): the pierce, the mark, the charges, the recovery. The
    // pierce and Marked Ricochet's bounces are shares of the shot before armor (each enemy's armor reduces its own).
    void TrueshotLanded(Player* player, Unit* target, bool crit)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        float hit = state.TrueshotShot * (crit ? TRUESHOT_CRIT : 1.0f);
        state.TrueshotShot = 0.0f;
        bool multi = state.MultiChargeUntil && Now() < state.MultiChargeUntil;
        state.MultiChargeUntil = 0;
        bool arcane = state.ArcaneChargeUntil && Now() < state.ArcaneChargeUntil;
        state.ArcaneChargeUntil = 0;
        // The pierce behind the target (Wide Trajectory: always the wide line).
        bool wide = HasTrueshotMarker(player, MOD_WIDE_TRAJECTORY);
        float share = HasTrueshotMarker(player, MOD_PIERCING_SHOT) ? PIERCING_SHARE : TRUESHOT_PIERCE_SHARE;
        if (multi)
            share *= MULTI_PIERCE_MORE;
        if (wide)
            share *= WIDE_MORE;
        std::size_t most = wide ? WIDE_PIERCES : TRUESHOT_PIERCES;
        float width = multi || wide ? WIDE_HALF_WIDTH : TRUESHOT_HALF_WIDTH;
        Position from = target->GetPosition();
        Position end = Toward(from, player->GetAngle(target), TRUESHOT_LINE);
        std::vector<Unit*> pierced;
        for (Unit* enemy : EnemiesAround(player, target, TRUESHOT_LINE))
            if (enemy != target && pierced.size() < most && SegmentDist(enemy->GetPosition(), from, end) <= width
                && player->GetExactDist2d(enemy) > player->GetExactDist2d(target))
                pierced.push_back(enemy);
        if (hit > 0.0f)
            for (Unit* enemy : pierced)
                Strike(player, enemy, SPELL_TRUESHOT_PIERCE, hit * share);
        if (target->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me))
        {
            state.ExposedTarget = target->GetGUID();
            state.ExposedShots = HasTrueshotMarker(player, MOD_MARKED_WEAKNESS) ? WEAKNESS_SHOTS : 1;
            Lasting(player, target, SPELL_EXPOSED_TARGET, TRUESHOT_EXPOSED_MS);
            if (HasTrueshotMarker(player, MOD_MARKED_RICOCHET) && hit > 0.0f)
            {
                std::size_t count = 0;
                for (Unit* enemy : EnemiesAround(player, target, RICOCHET_RANGE))
                    if (enemy != target && count++ < RICOCHETS)
                        Strike(player, enemy, SPELL_TRUESHOT_PIERCE, hit * RICOCHET_SHARE);
            }
        }
        float rap = player->GetTotalAttackPowerValue(RANGED_ATTACK);
        if (arcane)
        {
            float bonus = SchoolBonus(player, SPELL_SCHOOL_MASK_ARCANE);
            Strike(player, target, SPELL_ARCANE_PAYLOAD, rap * bonus
                * (HasTrueshotMarker(player, MOD_ARCANE_ARROW) ? ARCANE_ARROW_POWER : ARCANE_PAYLOAD_POWER));
            if (HasTrueshotMarker(player, MOD_ARCANE_CALIBRATION))
                for (Unit* enemy : pierced)
                    Strike(player, enemy, SPELL_ARCANE_PAYLOAD, rap * bonus * CALIBRATION_RAP);
        }
        if (HasTrueshotMarker(player, MOD_VENOM_ARROW) && target->GetAuraOfRankedSpell(SPELL_SERPENT_STING, me))
            Strike(player, target, SPELL_VENOM_ARROW,
                rap * VENOM_ARROW_RAP * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE));
        if (HasTrueshotMarker(player, MOD_QUICK_RECOVERY))
            for (uint32 id = SPELL_ARCANE_SHOT; id; id = sSpellMgr->GetNextSpellInChain(id))
                if (player->HasSpell(id))
                    player->RemoveSpellCooldown(id, true);
        if (HasTrueshotMarker(player, MOD_FOLLOW_UP_SHOT))
            state.FollowUpUntil = Now() + FOLLOW_UP_MS;
        if (HasTrueshotMarker(player, MOD_STEADY_RECOVERY))
        {
            state.SteadyRecoveryShots = STEADY_RECOVERY_SHOTS;
            state.SteadyRecoveryUntil = Now() + STEADY_RECOVERY_MS;
            player->RemoveAurasDueToSpell(SPELL_STEADY_RECOVERY);
            player->CastSpell(player, SPELL_STEADY_RECOVERY, true);
        }
    }

    // Trueshot's charges: Multi-Shot (a wider line; Scattered Aim: 2 Aim for each enemy it hits past its target),
    // Silencing Shot (the payload).
    void TrueshotCharge(Player* player, uint32 firstRank, Unit* target, Unit* aimed)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_MULTI_SHOT)
        {
            state.MultiChargeUntil = Now() + TRUESHOT_CHARGE_MS;
            if (target != aimed && HasTrueshotMarker(player, MOD_SCATTERED_AIM))
                GiveAim(player, SCATTERED_AIM_EACH);
        }
        else if (firstRank == SPELL_SILENCING_SHOT)
            state.ArcaneChargeUntil = Now() + TRUESHOT_CHARGE_MS;
    }

    // Steady Shot's or Arcane Shot's hit: its Aim (Quick Recovery: Arcane Shot's 2; Follow-Up Shot's 2 more). Steady
    // Shot's also 1 sec off Trueshot's cooldown (Steady Recovery's two: 2 sec), the bound windup's.
    void TrueshotAimShot(Player* player, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_ARCANE_SHOT)
        {
            uint8 aim = HasTrueshotMarker(player, MOD_QUICK_RECOVERY) ? QUICK_RECOVERY_AIM : 1;
            if (state.FollowUpAim)
                aim += FOLLOW_UP_AIM;
            state.FollowUpAim = false;
            GiveAim(player, aim);
            return;
        }
        GiveAim(player, 1);
        int32 cut = STEADY_CUT_MS;
        if (state.SteadyRecoveryShots && Now() < state.SteadyRecoveryUntil)
        {
            --state.SteadyRecoveryShots;
            cut = STEADY_RECOVERY_CUT_MS;
        }
        for (uint32 id : { SPELL_TRUESHOT, SPELL_TRUESHOT_STEADY })
            if (player->HasSpell(id))
                player->ModifySpellCooldown(id, -cut);
    }

    // Trueshot (1.5 sec; Steady Aim's 2.5) in Aimed Shot's place while the rune is bound.
    void TeachTrueshot(Player* player, bool bound)
    {
        bool steady = bound && HasTrueshotMarker(player, MOD_STEADY_AIM);
        LegendaryRunes::ReplaceAbility(player, steady ? SPELL_TRUESHOT : SPELL_TRUESHOT_STEADY, { SPELL_AIMED_SHOT },
            false);
        LegendaryRunes::ReplaceAbility(player, steady ? SPELL_TRUESHOT_STEADY : SPELL_TRUESHOT, { SPELL_AIMED_SHOT },
            bound);
        if (!bound)
            player->RemoveAurasDueToSpell(SPELL_AIM);
    }

    // ---- Scarlet Benediction -----------------------------------------------------------------------------------

    bool HasScarletMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_SCARLET_MODIFIER_FIRST, modifier);
    }

    // The Hero's healing power of a school with their healing done bonuses (the rune's heals ignore their modifiers).
    float RuneHealing(Player* player, SpellSchoolMask school)
    {
        return float(player->SpellBaseHealingBonusDone(school))
            * player->GetTotalAuraMultiplier(SPELL_AURA_MOD_HEALING_DONE_PERCENT);
    }

    // The Hero's Beacon of Light's ally, if any is near.
    Unit* BeaconOf(Player* player)
    {
        for (Unit* ally : AlliesAround(player, 100.0f))
            if (ally->HasAura(SPELL_BEACON_OF_LIGHT, player->GetGUID()))
                return ally;
        return nullptr;
    }

    bool DirectHeal(uint32 firstRank)
    {
        return firstRank == SPELL_HOLY_LIGHT || firstRank == SPELL_FLASH_OF_LIGHT || firstRank == SPELL_FLASH_HEAL
            || firstRank == SPELL_GREATER_HEAL;
    }

    bool Echoed(Player* player, Unit* ally)
    {
        return ally->HasAura(SPELL_SCARLET_ECHO, player->GetGUID());
    }

    // An Echo of the Hero's on the ally for 15 sec (one already there: renewed). A fifth takes the oldest's place.
    void AddEcho(Player* player, Unit* ally)
    {
        if (!ally->IsAlive())
            return;
        State& state = StateOf(player);
        ObjectGuid guid = ally->GetGUID();
        state.Echoes.erase(std::remove(state.Echoes.begin(), state.Echoes.end(), guid), state.Echoes.end());
        if (Aura* echo = ally->GetAura(SPELL_SCARLET_ECHO, player->GetGUID()))
            echo->RefreshDuration();
        else if (!player->AddAura(SPELL_SCARLET_ECHO, ally))
            return;
        state.Echoes.push_back(guid);
        while (state.Echoes.size() > SCARLET_ECHOES)
        {
            if (Unit* oldest = ObjectAccessor::GetUnit(*player, state.Echoes.front()))
                oldest->RemoveAurasDueToSpell(SPELL_SCARLET_ECHO, player->GetGUID());
            state.Echoes.pop_front();
        }
    }

    // The Hero's Echo on the ally spent: true if there was one.
    bool TakeEcho(Player* player, Unit* ally)
    {
        State& state = StateOf(player);
        ObjectGuid guid = ally->GetGUID();
        state.Echoes.erase(std::remove(state.Echoes.begin(), state.Echoes.end(), guid), state.Echoes.end());
        if (!Echoed(player, ally))
            return false;
        ally->RemoveAurasDueToSpell(SPELL_SCARLET_ECHO, player->GetGUID());
        return true;
    }

    uint8 Benediction(Player* player)
    {
        Aura* aura = player->GetAura(SPELL_BENEDICTION);
        return aura ? aura->GetStackAmount() : 0;
    }

    // At 5: the Benediction spent (true), else nothing.
    bool SpendBenediction(Player* player)
    {
        if (Benediction(player) < BENEDICTION_MOST)
            return false;
        player->RemoveAurasDueToSpell(SPELL_BENEDICTION);
        return true;
    }

    // Temporal Anomaly: a bubble drifting 20 yards ahead of the Hero over 6 sec.
    void LaunchAnomaly(Player* player)
    {
        Position at = player->GetPosition();
        at.m_positionZ += ANOMALY_HEIGHT;
        Position to = Toward(player->GetPosition(), player->GetOrientation(), ANOMALY_DISTANCE);
        float z = to.GetPositionZ();
        player->UpdateGroundPositionZ(to.GetPositionX(), to.GetPositionY(), z);
        to.m_positionZ = z + ANOMALY_HEIGHT;
        TempSummon* bubble = SummonFlier(player, NPC_TEMPORAL_ANOMALY, at, ANOMALY_MS + 1000, SPELL_ANOMALY_LOOK);
        if (!bubble)
            return;
        bubble->GetMotionMaster()->MovePoint(0, to, FORCED_MOVEMENT_NONE,
            ANOMALY_DISTANCE / (float(ANOMALY_MS) / IN_MILLISECONDS), false);
        State::Anomaly anomaly;
        anomaly.Bubble = bubble->GetGUID();
        anomaly.Until = Now() + ANOMALY_MS;
        StateOf(player).Anomalies.push_back(anomaly);
    }

    // Each bubble: every 0.5 sec, the allies within 4 yards of it it has not touched yet shielded; the first Echoed.
    void AnomalyTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        for (auto itr = state.Anomalies.begin(); itr != state.Anomalies.end();)
        {
            Creature* bubble = ObjectAccessor::GetCreature(*player, itr->Bubble);
            if (!bubble || !player->IsAlive() || !player->IsInWorld() || bubble->GetMap() != player->GetMap()
                || Now() >= itr->Until)
            {
                Dismiss(player, itr->Bubble);
                itr = state.Anomalies.erase(itr);
                continue;
            }
            itr->Timer += diff;
            if (itr->Timer >= ANOMALY_TOUCH_MS)
            {
                itr->Timer -= ANOMALY_TOUCH_MS;
                for (Unit* ally : AlliesAround(player, 100.0f))
                    if (ally->IsAlive() && bubble->IsWithinDist(ally, ANOMALY_REACH)
                        && itr->Touched.insert(ally->GetGUID()).second)
                    {
                        Ward(player, ally, SPELL_ANOMALY_SHIELD,
                            RuneHealing(player, SPELL_SCHOOL_MASK_HOLY) * ANOMALY_SHIELD_POWER);
                        if (!itr->Echoed)
                        {
                            itr->Echoed = true;
                            AddEcho(player, ally);
                        }
                    }
            }
            ++itr;
        }
    }

    // Stasis: Holy Light, Flash of Light, Flash Heal and Greater Heal instant, 2 casts in all (one aura for the
    // Paladin's heals, one for the Priest's; each cast spends a charge of both).
    void EnterStasis(Player* player)
    {
        for (uint32 spell : { SPELL_STASIS_PRIEST, SPELL_STASIS_PALADIN })
        {
            player->RemoveAurasDueToSpell(spell);
            if (Aura* aura = player->AddAura(spell, player))
            {
                aura->SetCharges(STASIS_CHARGES);
                aura->SetMaxDuration(STASIS_MS);
                aura->SetDuration(STASIS_MS);
            }
        }
    }

    // A direct heal cast during Stasis: the other family's aura spends a charge too (the core spent its own).
    void SpendStasis(Player* player, uint32 firstRank)
    {
        bool priest = firstRank == SPELL_FLASH_HEAL || firstRank == SPELL_GREATER_HEAL;
        if (Aura* other = player->GetAura(priest ? SPELL_STASIS_PALADIN : SPELL_STASIS_PRIEST))
            other->DropCharge();
    }

    // A Benediction more (5 at most); the 5th sends Temporal Anomaly's bubble or puts the Hero in Stasis.
    void GainBenediction(Player* player)
    {
        Aura* aura = player->GetAura(SPELL_BENEDICTION);
        uint8 before = aura ? aura->GetStackAmount() : 0;
        if (before >= BENEDICTION_MOST)
        {
            aura->RefreshDuration();
            return;
        }
        if (aura)
        {
            aura->ModStackAmount(1);
            aura->RefreshDuration();
        }
        else if (!(aura = player->AddAura(SPELL_BENEDICTION, player)))
            return;
        if (aura->GetStackAmount() < BENEDICTION_MOST)
            return;
        if (HasScarletMarker(player, MOD_TEMPORAL_ANOMALY))
            LaunchAnomaly(player);
        if (HasScarletMarker(player, MOD_STASIS))
            EnterStasis(player);
    }

    // One harmful magic effect or disease off the unit (Crimson Absolution).
    void CleanseOne(Unit* unit)
    {
        for (auto const& [id, application] : unit->GetAppliedAuras())
        {
            SpellInfo const* info = application->GetBase()->GetSpellInfo();
            if (!application->IsPositive() && (info->Dispel == DISPEL_MAGIC || info->Dispel == DISPEL_DISEASE))
            {
                unit->RemoveAura(application);
                return;
            }
        }
    }

    // The Crimson Burst: up to 5 injured allies within 15 yards of the heal's target, 120% of it (Crimson
    // Absolution: 25% more, and a cleanse).
    void CrimsonBurst(Player* player, Unit* target, float heal)
    {
        std::vector<Unit*> allies = InjuredAllies(player, target, CRIMSON_BURST_RANGE, nullptr);
        if (allies.size() > CRIMSON_BURST_ALLIES)
            allies.resize(CRIMSON_BURST_ALLIES);
        bool absolve = HasScarletMarker(player, MOD_CRIMSON_ABSOLUTION);
        float burst = heal * CRIMSON_BURST_SHARE * (absolve ? ABSOLUTION_MORE : 1.0f);
        for (Unit* ally : allies)
        {
            Mend(player, ally, SPELL_CRIMSON_BURST, burst);
            if (absolve)
                CleanseOne(ally);
        }
    }

    // Renew (or Reversion) on an ally: Echoed; with Scarlet Bloom, a Bloom planted there for as long.
    void ScarletRenew(Player* player, Unit* ally, int32 ms)
    {
        AddEcho(player, ally);
        if (!HasScarletMarker(player, MOD_SCARLET_BLOOM))
            return;
        ally->RemoveAurasDueToSpell(SPELL_SCARLET_BLOOM, player->GetGUID());
        if (Aura* bloom = player->AddAura(SPELL_SCARLET_BLOOM, ally))
        {
            bloom->SetMaxDuration(ms);
            bloom->SetDuration(ms);
        }
    }

    // A direct heal of the Hero's (Holy Light, Flash of Light, Flash Heal, Greater Heal, or what counts as one) on an
    // ally: at 5 Benediction, the Crimson Burst; then every Echo of theirs within 40 yards released (each Echoed ally
    // healed for 45% of the heal, a Benediction each; Echo Chamber keeps the last in place, once every 8 sec); their
    // Bloom there opened.
    void ScarletDirectHeal(Player* player, Unit* target, uint32 firstRank, float heal)
    {
        if (player->HasAura(SPELL_STASIS_PRIEST) || player->HasAura(SPELL_STASIS_PALADIN))
            SpendStasis(player, firstRank);
        if (SpendBenediction(player))
            CrimsonBurst(player, target, heal);
        State& state = StateOf(player);
        Unit* beacon = HasScarletMarker(player, MOD_LIFEBINDERS_VOW) ? BeaconOf(player) : nullptr;
        float share = HasScarletMarker(player, MOD_RESONANT_ECHO) ? RESONANT_ECHO_SHARE : SCARLET_ECHO_SHARE;
        std::vector<Unit*> released;
        for (ObjectGuid const& guid : std::vector<ObjectGuid>(state.Echoes.begin(), state.Echoes.end()))
        {
            Unit* ally = ObjectAccessor::GetUnit(*player, guid);
            if (!ally || !ally->IsAlive() || !ally->IsInMap(player)
                || !player->IsWithinDistInMap(ally, SCARLET_RELEASE_RANGE))
                continue;                                   // out of reach: kept for the next heal
            if (!Echoed(player, ally))
            {
                TakeEcho(player, ally);
                continue;
            }
            released.push_back(ally);
        }
        bool chamber = !released.empty() && HasScarletMarker(player, MOD_ECHO_CHAMBER)
            && Ready(state.EchoChamberAt, ECHO_CHAMBER_EVERY_MS);
        if (chamber)
            state.EchoChamberAt = Now();
        for (Unit* ally : released)
        {
            if (!(chamber && ally == released.back()))
                TakeEcho(player, ally);
            float repeat = heal * (ally == beacon ? LIFEBINDER_SHARE : share);
            Mend(player, ally, SPELL_SCARLET_ECHO_HEAL, repeat);
            if (HasScarletMarker(player, MOD_LINGERING_LIGHT))
            {
                int32 tick = std::max<int32>(1, int32(TickBeforeHealingDone(player,
                    repeat * LINGERING_SHARE / float(LINGERING_LIGHT_MS / IN_MILLISECONDS))));
                Lasting(player, ally, SPELL_LINGERING_LIGHT, LINGERING_LIGHT_MS, &tick);
            }
            GainBenediction(player);
        }
        if (target->HasAura(SPELL_SCARLET_BLOOM, player->GetGUID()))
        {
            target->RemoveAurasDueToSpell(SPELL_SCARLET_BLOOM, player->GetGUID());
            std::vector<Unit*> allies = InjuredAllies(player, target, SCARLET_BLOOM_RANGE, target);
            if (!allies.empty())
                Mend(player, allies.front(), SPELL_SCARLET_BLOOM_HEAL,
                    RuneHealing(player, SPELL_SCHOOL_MASK_HOLY) * SCARLET_BLOOM_POWER);
        }
    }

    // The Hero's hits with Scarlet Benediction: Holy Shock's heal, Power Word: Shield and Renew Echo; a direct heal
    // spends; Judgement Echoes the Beacon's ally; the options' Prayer of Mending and Circle of Healing (2 a cast;
    // opened counts them) Echo.
    void ScarletHit(Player* player, Unit* target, uint32 firstRank, Spell const* spell, float heal, uint8& opened)
    {
        bool original = LegendaryRunes::IsOriginal(spell);
        uint32 id = spell->GetSpellInfo()->Id;
        if (player->IsValidAttackTarget(target))
        {
            if (original && (firstRank == SPELL_JUDGEMENT_OF_LIGHT || firstRank == SPELL_JUDGEMENT_OF_WISDOM
                || firstRank == SPELL_JUDGEMENT_OF_JUSTICE))
                if (Unit* beacon = BeaconOf(player))
                    AddEcho(player, beacon);
            return;
        }
        if (!player->IsFriendlyTo(target))
            return;
        if (id == SPELL_PRAYER_OF_MENDING_BUFF || id == 48110 || id == 48111)
        {
            if (HasScarletMarker(player, MOD_PRAYERFUL_ECHO))
                AddEcho(player, target);
            return;
        }
        switch (firstRank)
        {
            case SPELL_HOLY_SHOCK_HEAL:
                AddEcho(player, target);
                if (HasScarletMarker(player, MOD_HOLY_RESONANCE))
                    if (Unit* beacon = BeaconOf(player); beacon && beacon != target)
                        AddEcho(player, beacon);
                break;
            case SPELL_POWER_WORD_SHIELD:
                if (original)
                    AddEcho(player, target);
                break;
            case SPELL_RENEW:
                if (original)
                {
                    Aura* renew = target->GetAuraOfRankedSpell(SPELL_RENEW, player->GetGUID());
                    ScarletRenew(player, target, renew ? renew->GetDuration() : SCARLET_ECHO_MS);
                }
                break;
            case SPELL_CIRCLE_OF_HEALING:
                if (HasScarletMarker(player, MOD_CIRCLE_OF_PETALS) && opened < CIRCLE_PETALS)
                {
                    AddEcho(player, target);
                    ++opened;
                }
                break;
            default:
                // Spiritbloom's heal (it counts as the heal it replaces) is a rune heal: its Echoes and burst repeat
                // what it heals, rune power in.
                if (id == SPELL_SPIRITBLOOM_PRIEST || id == SPELL_SPIRITBLOOM_PALADIN)
                    heal /= RUNE_THIRD;
                if (original && heal > 0.0f && DirectHeal(firstRank))
                    ScarletDirectHeal(player, target, firstRank, heal);
                break;
        }
    }

    // A replacement's heal on its main target, counting as the heal it replaces while it lands.
    void MendAs(Player* player, Unit* ally, uint32 spellId, float amount, uint32 base)
    {
        LegendaryRunes::CountHitAs(spellId, base);
        Mend(player, ally, spellId, amount);
        LegendaryRunes::CountHitAs(0, 0);
    }

    // Verdant Embrace (Binding Heal's or Divine Favor's place): a leap to the ally, 350% of spell power, Echoed.
    void VerdantEmbrace(Player* player, Unit* ally)
    {
        if (ally != player)
        {
            float angle = ally->GetAngle(player);
            Position to = Toward(ally->GetPosition(), angle, VERDANT_LEAP_STOP);
            player->GetMotionMaster()->MoveJump(to, VERDANT_LEAP_SPEED, VERDANT_LEAP_HEIGHT);
        }
        Mend(player, ally, SPELL_VERDANT_EMBRACE_HEAL, RuneHealing(player, SPELL_SCHOOL_MASK_HOLY) * VERDANT_POWER);
        AddEcho(player, ally);
    }

    // Reversion (Renew's place): 25% of spell power every 2 sec for 12 sec; counts as Renew for the rune.
    void Reversion(Player* player, Unit* ally)
    {
        int32 tick = std::max<int32>(1,
            int32(TickBeforeHealingDone(player, RuneHealing(player, SPELL_SCHOOL_MASK_HOLY) * REVERSION_TICK)));
        Lasting(player, ally, SPELL_REVERSION_HOT, REVERSION_MS, &tick);
        ScarletRenew(player, ally, REVERSION_MS);
    }

    // Dream Breath (Prayer of Healing's place): up to 5 allies in a 15 yard cone before the Hero, most injured first,
    // 80% of spell power and 30% of it over 6 sec; with 5 Benediction, spent: 4.5 times as much and every one
    // Echoed.
    void DreamBreath(Player* player)
    {
        bool spent = SpendBenediction(player);
        float heal = RuneHealing(player, SPELL_SCHOOL_MASK_HOLY) * DREAM_BREATH_POWER
            * (spent ? DREAM_BREATH_SPENT : 1.0f);
        int32 tick = std::max<int32>(1, int32(TickBeforeHealingDone(player,
            heal * DREAM_BREATH_HOT / float(DREAM_BREATH_HOT_MS / IN_MILLISECONDS))));
        std::size_t healed = 0;
        for (Unit* ally : MostInjured(player, DREAM_BREATH_RANGE))
        {
            if (ally == player || !player->isInFront(ally, DREAM_BREATH_ARC))
                continue;
            Mend(player, ally, SPELL_DREAM_BREATH_HEAL, heal);
            Lasting(player, ally, SPELL_DREAM_BREATH_HOT, DREAM_BREATH_HOT_MS, &tick);
            if (spent)
                AddEcho(player, ally);
            if (++healed >= DREAM_BREATH_ALLIES)
                break;
        }
    }

    // Spiritbloom (Greater Heal's or Holy Light's place): 200% of spell power on the ally, counting as the heal it
    // replaces, and half of it on each of the 3 most injured other allies within 15 yards; with 5 Benediction, the
    // others whole (the direct heal spends them for the Crimson Burst). Its heals are the Priest's Greater Heal or the
    // Paladin's Holy Light (their talents raise them).
    void Spiritbloom(Player* player, Unit* ally)
    {
        bool spent = Benediction(player) >= BENEDICTION_MOST;
        bool priest = KnownRank(player, SPELL_GREATER_HEAL) != 0;
        uint32 healSpell = priest ? SPELL_SPIRITBLOOM_PRIEST : SPELL_SPIRITBLOOM_PALADIN;
        float heal = float(player->SpellBaseHealingBonusDone(SPELL_SCHOOL_MASK_HOLY)) * SPIRITBLOOM_POWER;
        MendAs(player, ally, healSpell, heal, priest ? SPELL_GREATER_HEAL : SPELL_HOLY_LIGHT);
        std::vector<Unit*> allies = InjuredAllies(player, ally, SPIRITBLOOM_RANGE, ally);
        if (allies.size() > SPIRITBLOOM_ALLIES)
            allies.resize(SPIRITBLOOM_ALLIES);
        for (Unit* other : allies)
            Mend(player, other, healSpell, heal * (spent ? 1.0f : SPIRITBLOOM_SPLIT));
    }

    // Verdant Embrace, Reversion, Dream Breath and Spiritbloom in their bases' places while the rune is bound with
    // them.
    void TeachScarlet(Player* player, bool bound)
    {
        LegendaryRunes::ReplaceAbility(player, SPELL_VERDANT_EMBRACE, { SPELL_BINDING_HEAL, SPELL_DIVINE_FAVOR },
            bound && HasScarletMarker(player, MOD_VERDANT_EMBRACE));
        LegendaryRunes::ReplaceAbility(player, SPELL_REVERSION, { SPELL_RENEW },
            bound && HasScarletMarker(player, MOD_REVERSION));
        LegendaryRunes::ReplaceAbility(player, SPELL_DREAM_BREATH, { SPELL_PRAYER_OF_HEALING },
            bound && HasScarletMarker(player, MOD_DREAM_BREATH));
        LegendaryRunes::ReplaceAbility(player, SPELL_SPIRITBLOOM, { SPELL_GREATER_HEAL, SPELL_HOLY_LIGHT },
            bound && HasScarletMarker(player, MOD_SPIRITBLOOM));
    }

    // ---- The Evergrove -----------------------------------------------------------------------------------------

    bool HasGroveMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_GROVE_MODIFIER_FIRST, modifier);
    }

    uint8 GroveMost(Player* player)
    {
        return HasGroveMarker(player, MOD_GROVE_FOURFOLD) ? GROVE_STACK + 1 : GROVE_STACK;
    }

    // The Hero's Rejuvenations on the ally: their own and the extra ones (0 without their own).
    uint8 GroveStacks(Player* player, Unit* ally)
    {
        ObjectGuid me = player->GetGUID();
        if (!ally->GetAuraOfRankedSpell(SPELL_REJUVENATION, me))
            return 0;
        uint8 stacks = 1;
        for (uint32 extra = 0; extra < GROVE_STACK; ++extra)
            if (ally->HasAura(SPELL_SECOND_REJUVENATION + extra, me))
                ++stacks;
        return stacks;
    }

    // The extra Rejuvenations on the ally (Swiftmend's bonus counts them).
    uint8 GroveExtras(Player* player, Unit* ally)
    {
        uint8 extras = 0;
        for (uint32 extra = 0; extra < GROVE_STACK; ++extra)
            if (ally->HasAura(SPELL_SECOND_REJUVENATION + extra, player->GetGUID()))
                ++extras;
        return extras;
    }

    // How long the Hero's Rejuvenations last: 15 sec, 18 with Evergreen.
    int32 GroveLasts(Player* player)
    {
        return HasGroveMarker(player, MOD_GROVE_EVERGREEN) ? EVERGREEN_MS : GROVE_ECHO_MS;
    }

    // The Hero's own Rejuvenation on the ally renewed to its full length (Evergreen: 18 sec), its tick kept.
    void GroveRenewOwn(Player* player, Unit* ally)
    {
        if (Aura* own = ally->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID()))
        {
            if (HasGroveMarker(player, MOD_GROVE_EVERGREEN))
                own->SetMaxDuration(EVERGREEN_MS);
            own->SetDuration(own->GetMaxDuration());
        }
    }

    // An extra Rejuvenation (15 sec; Evergreen 18): each 3 sec half again as much as the Hero's own Rejuvenation on
    // the ally heals (its aura's amount: Heartwood's bonus is added on its ticks, not in it).
    void GrowExtra(Player* player, Unit* ally, uint32 spellId)
    {
        Aura* own = ally->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID());
        AuraEffect const* effect = own ? own->GetEffect(EFFECT_0) : nullptr;
        if (!effect)
            return;
        float tick = float(effect->GetAmount()) * GROVE_ECHO_SHARE;
        if (HasGroveMarker(player, MOD_GROVE_DEEP_ROOTS))
            tick *= DEEP_ROOTS;
        if (HasGroveMarker(player, MOD_GROVE_THORNED) && ally->GetAuraOfRankedSpell(SPELL_THORNS, player->GetGUID()))
            tick *= THORNED_GROVE;
        int32 points = std::max<int32>(1, int32(tick));
        Lasting(player, ally, spellId, GroveLasts(player), &points);
    }

    // Grove Shelter: an ally whose stack is grown full or renewed in full is shielded for 60% of spell power (6
    // sec), once every 12 sec for each ally.
    void GroveShelter(Player* player, Unit* ally)
    {
        if (!HasGroveMarker(player, MOD_GROVE_SHELTER))
            return;
        uint32& at = StateOf(player).GroveShelterAt[ally->GetGUID()];
        if (!Ready(at, GROVE_SHELTER_EVERY_MS))
            return;
        at = Now();
        Ward(player, ally, SPELL_GROVE_SHELTER, RuneHealing(player, SPELL_SCHOOL_MASK_NATURE) * GROVE_SHELTER);
    }

    // One more Rejuvenation on the ally: their own if it had none (the Hero's known rank, free), else the next
    // extra one; at the full stack, every extra one renewed. Grove Shelter: reaching or renewing the full stack.
    void GrowStack(Player* player, Unit* ally)
    {
        ObjectGuid me = player->GetGUID();
        uint8 stacks = GroveStacks(player, ally);
        if (!stacks)
        {
            if (uint32 rank = KnownRank(player, SPELL_REJUVENATION))
                player->CastSpell(ally, rank, true);
            return;
        }
        uint8 most = GroveMost(player);
        if (stacks >= most)
        {
            for (uint32 extra = 0; extra + 1 < most; ++extra)
                GrowExtra(player, ally, SPELL_SECOND_REJUVENATION + extra);
            GroveShelter(player, ally);
            return;
        }
        for (uint32 extra = 0; extra + 1 < most; ++extra)
            if (!ally->HasAura(SPELL_SECOND_REJUVENATION + extra, me))
            {
                GrowExtra(player, ally, SPELL_SECOND_REJUVENATION + extra);
                break;
            }
        if (stacks + 1 >= most)
            GroveShelter(player, ally);
    }

    // A full stack renewed in full, their own Rejuvenation too (Nourishing Grove, Lifebound).
    void GroveRenewAll(Player* player, Unit* ally)
    {
        GroveRenewOwn(player, ally);
        GrowStack(player, ally);
    }

    // The ally grown to the full stack (Innervating Grove).
    void GrowFull(Player* player, Unit* ally)
    {
        for (uint8 grown = 0; grown < GROVE_STACK + 1 && GroveStacks(player, ally) < GroveMost(player); ++grown)
            GrowStack(player, ally);
    }

    // The most injured ally within 30 yards of the target without a full stack (not the target), else nullptr.
    Unit* GroveSeek(Player* player, Unit* target)
    {
        for (Unit* ally : InjuredAllies(player, target, GROVE_SEEK_RANGE, target))
            if (GroveStacks(player, ally) < GroveMost(player))
                return ally;
        return nullptr;
    }

    // The Hero's own Rejuvenation landed on the target (before: the stacks it had then; full: it was at 90% health
    // or more then). On their Rejuvenation it grows a stack; above 90% health or on a full stack it seeks the most
    // injured ally instead (taken back off the target if it had none).
    void GroveRejuvenation(Player* player, Unit* target, uint8 before, bool full)
    {
        uint8 most = GroveMost(player);
        Unit* grows = target;
        if (full || before >= most)
            if (Unit* seeker = GroveSeek(player, target))
            {
                if (!before)
                {
                    if (Aura* own = target->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID()))
                        own->Remove();
                }
                else if (before >= most)
                    GrowStack(player, target);              // a full stack there: renewed all the same
                grows = seeker;
            }
        if (grows != target || before)
            GrowStack(player, grows);
    }

    // The Evergrove's other heals: Wild Growth (grown counts its allies a cast), Nourishing Grove, Lifebound's
    // bloom, Tranquil Grove, Innervating Grove.
    void GroveHeal(Player* player, Unit* target, uint32 firstRank, uint8& grown)
    {
        if (!player->IsFriendlyTo(target))
            return;
        uint8 stacks = GroveStacks(player, target);
        bool has = stacks > 0;
        switch (firstRank)
        {
            case SPELL_WILD_GROWTH:
                if (has && grown < (HasGroveMarker(player, MOD_GROVE_WILD_SEEDING) ? WILD_SEEDING_GROWTHS
                    : GROVE_WILD_GROWTHS))
                {
                    ++grown;
                    GrowStack(player, target);
                }
                break;
            case SPELL_NOURISH:
                if (stacks >= GroveMost(player) && HasGroveMarker(player, MOD_GROVE_NOURISHING))
                    GroveRenewAll(player, target);
                break;
            case SPELL_LIFEBLOOM_BLOOM:
                if (!HasGroveMarker(player, MOD_GROVE_LIFEBOUND))
                    break;
                if (stacks >= GroveMost(player))
                    GroveRenewAll(player, target);
                else
                    GrowStack(player, target);
                break;
            case SPELL_TRANQUILITY_HEAL:
                if (has && HasGroveMarker(player, MOD_GROVE_TRANQUIL))
                    if (uint32& at = StateOf(player).TranquilAt[target->GetGUID()]; Ready(at, TRANQUIL_GROVE_MS))
                    {
                        at = Now();
                        GrowStack(player, target);
                    }
                break;
            case SPELL_INNERVATE:
                if (has && HasGroveMarker(player, MOD_GROVE_INNERVATING))
                    GrowFull(player, target);
                break;
            default:
                break;
        }
    }

    // Swiftmend (20% more an extra Rejuvenation on its target; 40% Verdant Swiftmend) and Nourish (Nourishing
    // Grove: 8% more a Rejuvenation).
    float GroveHealing(Player* player, Unit* target, uint32 firstRank, float heal)
    {
        if (firstRank == SPELL_SWIFTMEND)
            return heal * (1.0f + float(GroveExtras(player, target))
                * (HasGroveMarker(player, MOD_GROVE_VERDANT_SWIFTMEND) ? VERDANT_SWIFTMEND : GROVE_SWIFTMEND));
        if (firstRank == SPELL_NOURISH && HasGroveMarker(player, MOD_GROVE_NOURISHING))
            return heal * (1.0f + float(GroveStacks(player, target)) * NOURISHING_GROVE);
        return heal;
    }

    // A tick of the Hero's heals over time on the ally: Heartwood (their own Rejuvenation 25% more for each extra
    // one there), Wild Bloom (Wild Growth 15% more for each of their Rejuvenations there).
    float GroveTick(Player* player, Unit* ally, uint32 firstRank, float heal)
    {
        if (firstRank == SPELL_REJUVENATION && HasGroveMarker(player, MOD_GROVE_HEARTWOOD))
            return heal * (1.0f + HEARTWOOD * float(GroveExtras(player, ally)));
        if (firstRank == SPELL_WILD_GROWTH && HasGroveMarker(player, MOD_GROVE_WILD_BLOOM))
            return heal * (1.0f + WILD_BLOOM * float(GroveStacks(player, ally)));
        return heal;
    }

    // Swiftmend landed on what was a full stack (before: the stacks then; ownMs: their own Rejuvenation's time left
    // then). Quickening Grove: the core ate their own Rejuvenation; it comes back with the time it had. Overgrowth:
    // 50% of its heal to up to 4 injured allies within 10 yards.
    void GroveSwiftmend(Player* player, Unit* target, float heal, uint8 before, int32 ownMs)
    {
        if (before < GroveMost(player))
            return;
        if (HasGroveMarker(player, MOD_GROVE_QUICKENING) && ownMs > 0
            && !target->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID()))
            if (uint32 rank = KnownRank(player, SPELL_REJUVENATION))
            {
                player->CastSpell(target, rank, true);
                if (Aura* own = target->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID()))
                    own->SetDuration(std::min(ownMs, own->GetMaxDuration()));
            }
        if (!HasGroveMarker(player, MOD_GROVE_OVERGROWTH))
            return;
        std::vector<Unit*> allies = InjuredAllies(player, target, OVERGROWTH_RANGE, target);
        if (allies.size() > OVERGROWTH_ALLIES)
            allies.resize(OVERGROWTH_ALLIES);
        for (Unit* ally : allies)
            Mend(player, ally, SPELL_OVERGROWTH, heal * OVERGROWTH_SHARE);
    }

    // ---- Iron Reckoning ----------------------------------------------------------------------------------------

    bool HasIronMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_IRON_MODIFIER_FIRST, modifier);
    }

    bool InBulwark(Player* player)
    {
        uint32 until = StateOf(player).IronUntil;
        return until && Now() < until;
    }

    // Shield Block: the Iron Bulwark (14 sec, 20% of maximum health; Fortified 20% more), its window begun again.
    void RaiseBulwark(Player* player)
    {
        player->RemoveAurasDueToSpell(SPELL_IRON_BULWARK, player->GetGUID());   // the last one ends first
        State& state = StateOf(player);
        state.IronUntil = Now() + IRON_BULWARK_MS;
        state.IronAbsorbed = 0.0f;
        state.IronSlamHit = 0.0f;
        state.IronSlamTarget.Clear();
        state.IronReleased = state.IronShockwave = state.IronRevenge = state.IronCircle = false;
        state.IronDevastate = state.IronConcussive = false;
        float amount = float(player->GetMaxHealth()) * IRON_BULWARK_PCT / 100.0f;
        if (HasIronMarker(player, MOD_IRON_FORTIFIED_BULWARK))
            amount *= FORTIFIED_BULWARK;
        Ward(player, player, SPELL_IRON_BULWARK, amount);
        if (Aura* bulwark = player->GetAura(SPELL_IRON_BULWARK, player->GetGUID()))
        {
            bulwark->SetMaxDuration(int32(IRON_BULWARK_MS));    // the spell's own is 4 sec
            bulwark->SetDuration(int32(IRON_BULWARK_MS));
        }
    }

    // The Iron impact: 20% of Shield Slam's hit (slamHit) plus all the bulwark absorbed (at most 150% of their attack
    // power), to every enemy around the Hero (8 yards; 10 after Thunder Clap, 12 with Shaking Ground). Its mending a
    // share (mend) of 3.5% of maximum health an enemy hit (2 at least, 8 at most).
    void IronImpact(Player* player, Unit* primary, float slamHit, float more, float mend)
    {
        State& state = StateOf(player);
        float absorbed = std::min(state.IronAbsorbed * IRON_ABSORBED_SHARE,
            player->GetTotalAttackPowerValue(BASE_ATTACK) * IRON_AP_CAP)
            * SchoolBonus(player, SPELL_SCHOOL_MASK_NORMAL);
        float damage = (slamHit * IRON_SLAM_SHARE + absorbed) * more;
        if (HasIronMarker(player, MOD_IRON_CRUSHING_REPRISAL))
            damage *= CRUSHING_REPRISAL;
        if (state.IronRevenge)
            damage *= HasIronMarker(player, MOD_IRON_RETALIATION) ? RETALIATION : IRON_REVENGE;
        if (state.IronDevastate)
            damage *= HasIronMarker(player, MOD_IRON_SUNDERING_FORCE) ? SUNDERING_FORCE : IRON_DEVASTATE;
        if (damage < 1.0f)
            return;
        float range = !state.IronCircle ? IRON_RANGE
            : HasIronMarker(player, MOD_IRON_SHAKING_GROUND) ? SHAKING_GROUND_RANGE : IRON_CLAP_RANGE;
        bool wide = HasIronMarker(player, MOD_IRON_WIDE_RECKONING);
        std::vector<Unit*> enemies;
        if (primary && primary->IsAlive() && player->IsValidAttackTarget(primary))
            enemies.push_back(primary);
        for (Unit* enemy : EnemiesAround(player, player, range))
            if (enemy != primary)
                enemies.push_back(enemy);
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK);
        for (Unit* enemy : enemies)
        {
            float hit = damage;
            if (wide && enemy != enemies.front())
                hit *= WIDE_RECKONING;
            if (enemy == enemies.front() && state.IronConcussive)
                hit += ap * CONCUSSIVE_AP * SchoolBonus(player, SPELL_SCHOOL_MASK_NORMAL);
            Strike(player, enemy, SPELL_IRON_IMPACT, hit);
            if (HasIronMarker(player, MOD_IRON_RENDING_IMPACT) && enemy->GetAuraOfRankedSpell(SPELL_REND,
                player->GetGUID()))
                AddDot(player, enemy, SPELL_RENDING_IMPACT, hit * RENDING_IMPACT_SHARE, RENDING_IMPACT_MS);
            if (HasIronMarker(player, MOD_IRON_COMMANDING_FORCE) && enemy->IsAlive())
            {
                enemy->AddThreat(player, hit * IRON_COMMANDING_THREAT, SPELL_SCHOOL_MASK_NORMAL);
                Lasting(player, enemy, SPELL_COMMANDING_FORCE, COMMANDING_FORCE_MS);
            }
        }
        if (!enemies.empty())                       // the impact mends the Hero: 3.5% of their health an enemy hit
            Mend(player, player, SPELL_IRON_MENDING, float(player->GetMaxHealth()) * mend
                * std::min(IRON_MEND_PCT * float(std::max(enemies.size(), IRON_MEND_FLOOR)), IRON_MEND_MOST_PCT)
                / 100.0f);
        if (!enemies.empty() && HasIronMarker(player, MOD_IRON_WALL_OF_IRON) && Ready(state.IronMendAt,
            WALL_OF_IRON_EVERY_MS))
        {
            state.IronMendAt = Now();
            float pct = player->HasAura(SPELL_SHIELD_WALL) ? WALL_OF_IRON_WALL : WALL_OF_IRON_PCT;
            Mend(player, player, SPELL_IRON_MENDING, float(player->GetMaxHealth()) * pct / 100.0f);
        }
    }

    // The Hero's warrior abilities with Iron Reckoning (direct, not triggered).
    void IronAbility(Player* player, Unit* target, uint32 firstRank, float hit)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_SHIELD_BLOCK)
        {
            RaiseBulwark(player);
            return;
        }
        // A slam that kills its target still releases (the target is dead by now: not a valid attack target).
        if (target == player || (!player->IsValidAttackTarget(target) && (target->IsAlive()
            || !player->IsHostileTo(target))))
            return;
        // Shield Block comes round sooner: Shield Slam 5 sec, Revenge 3, Devastate 2.
        if (int32 sooner = firstRank == SPELL_SHIELD_SLAM ? IRON_SLAM_SOONER_MS : firstRank == SPELL_REVENGE
            ? IRON_REVENGE_SOONER_MS : firstRank == SPELL_DEVASTATE ? IRON_DEVASTATE_SOONER_MS : 0)
            player->ModifySpellCooldown(SPELL_SHIELD_BLOCK, -sooner);
        if (firstRank == SPELL_SHIELD_SLAM && HasIronMarker(player, MOD_IRON_SHIELDED_ADVANCE))
        {
            player->CastSpell(player, SPELL_SHIELDED_ADVANCE, true);
            Ward(player, player, SPELL_SHIELDED_ADVANCE_WARD,
                float(player->GetMaxHealth()) * SHIELDED_ADVANCE_PCT / 100.0f);
        }
        if (!InBulwark(player))
            return;
        switch (firstRank)
        {
            case SPELL_SHIELD_SLAM:
                // Its hit kept for Shockwave Reckoning's second impact and Immovable's.
                state.IronSlamHit = hit;
                state.IronSlamTarget = target->GetGUID();
                if (!HasIronMarker(player, MOD_IRON_IMMOVABLE) && !state.IronReleased)
                {
                    state.IronReleased = true;
                    IronImpact(player, target, hit, 1.0f, 1.0f);
                }
                break;
            case SPELL_SHOCKWAVE:
                if (HasIronMarker(player, MOD_IRON_SHOCKWAVE) && !state.IronShockwave)
                {
                    state.IronShockwave = true;
                    IronImpact(player, target, state.IronSlamHit, SHOCKWAVE_RECKONING, SHOCKWAVE_MEND);
                }
                break;
            case SPELL_REVENGE:
                state.IronRevenge = true;
                if (HasIronMarker(player, MOD_IRON_LAST_BASTION))
                {
                    std::size_t near = EnemiesAround(player, player, IRON_RANGE).size();
                    float pct = std::min(BASTION_PCT * float(near), BASTION_MOST_PCT);
                    if (near)
                        Mend(player, player, SPELL_IRON_MENDING, float(player->GetMaxHealth()) * pct / 100.0f);
                }
                break;
            case SPELL_THUNDER_CLAP:
                state.IronCircle = true;
                break;
            case SPELL_DEVASTATE:
                state.IronDevastate = true;
                if (HasIronMarker(player, MOD_IRON_VENGEFUL_DEVASTATION))
                    state.IronVengeful = true;
                break;
            case SPELL_CONCUSSION_BLOW:
                if (HasIronMarker(player, MOD_IRON_CONCUSSIVE))
                    state.IronConcussive = true;
                break;
            default:
                break;
        }
    }

    // Vengeful Devastation: the Revenge after Devastate in the bulwark, 20% more.
    float IronDamage(Player* player, uint32 firstRank, float damage)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_REVENGE && state.IronVengeful)
        {
            state.IronVengeful = false;
            return damage * VENGEFUL_REVENGE;
        }
        return damage;
    }

    // The bulwark gone: Immovable's impact (125%) at the Shield Slam target held, else the nearest before them.
    void BulwarkEnded(Player* player)
    {
        State& state = StateOf(player);
        if (!HasIronMarker(player, MOD_IRON_IMMOVABLE) || state.IronReleased || !state.IronUntil)
            return;
        state.IronReleased = true;
        Unit* primary = state.IronSlamTarget ? ObjectAccessor::GetUnit(*player, state.IronSlamTarget) : nullptr;
        IronImpact(player, primary, state.IronSlamHit, IMMOVABLE_MORE, 1.0f);
    }

    // An attack the Hero blocks while the bulwark holds: 0.4% of their maximum health mended, no limit.
    void IronBlocked(Player* player)
    {
        if (player->HasAura(SPELL_IRON_BULWARK, player->GetGUID()))
            Mend(player, player, SPELL_IRON_MENDING, float(player->GetMaxHealth()) * IRON_BLOCK_MEND_PCT / 100.0f);
    }

    // The share of an enemy's damage the Hero takes: Commanding Force's 4% less from the impact's enemies.
    float IronTakenShare(Player* player, Unit* attacker)
    {
        return attacker->HasAura(SPELL_COMMANDING_FORCE, player->GetGUID())
            ? 1.0f - COMMANDING_FORCE_LESS_PCT / 100.0f : 1.0f;
    }

    // What the five leave behind (death, logout, a spec or modifier change): the Graves and their shield, the wake,
    // Sacred Ground, the echoes, the shards.
    void ClearLegends(Player* player)
    {
        State& state = StateOf(player);
        for (uint8 grave = 0; grave < GRAVES; ++grave)
            ClearGrave(player, grave);
        player->RemoveAurasDueToSpell(SPELL_CRIMSON_WARD);
        EndWake(player);
        state.SacredUntil = 0;
        player->RemoveDynObject(SPELL_SACRED_GROUND);
        DismissEchoes(player);
        state.Frostbound.clear();
        state.PatchUntil = 0;
        player->RemoveDynObject(SPELL_HOLLOW_PATCH);
        for (uint32 spell : { SPELL_PHANTOM_OPENING, SPELL_FATAL_OPENING, SPELL_BLEEDING_FOLLOW })
            player->RemoveAurasDueToSpell(spell);
        for (State::Sunshard const& shard : state.Shards)
            if (Unit* host = ObjectAccessor::GetUnit(*player, shard.Host))
                host->RemoveAurasDueToSpell(SPELL_SUNSHARD, player->GetGUID());
        state.Shards.clear();
        state.CoreLanced.clear();
        CloseRifts(player);
        state.NorthFieldUntil = 0;
        state.NorthwindAt = state.EnduranceUntil = state.MendingUntil = 0;
        player->RemoveDynObject(SPELL_NORTH_FIELD);
        player->RemoveAurasDueToSpell(SPELL_GALE_FORCE);
        player->RemoveDynObject(SPELL_SOLAR_ANCHOR);
        state.ScaldUntil = 0;
        player->RemoveDynObject(SPELL_SCALDING_GROUND);
        DismissBeast(player);
        ClearNewest(player);
        ClearStrikers(player);
    }

    // At each login and rune change: what earlier drafts taught or left on the Hero, gone.
    void ApplyLegend(Player* player, uint8 /*rune*/)
    {
        auto unlearn = [player](uint32 spellId)
        {
            if (player->HasSpell(spellId))
                player->removeSpell(spellId, SPEC_MASK_ALL, true);
        };
        // The Threefold Grave's first draft taught Requiem (90831) and three more (90832-90834), and wore a
        // Dominion (90835-90837): gone with it.
        for (uint32 old = 90831; old <= 90834; ++old)
            unlearn(old);
        for (uint32 old = 90835; old <= 90837; ++old)
            player->RemoveAurasDueToSpell(old);
        player->RemoveAurasDueToSpell(SPELL_CRIMSON_MARCH);
    }

    // ---- The Spectral Blade ------------------------------------------------------------------------------------

    bool HasBladeMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_BLADE_MODIFIER_FIRST, modifier);
    }

    // The phantom's blow on one enemy: a strike, or (Open Wound) a bleed of it over 4 sec, refreshed.
    void PhantomBlow(Player* player, Unit* enemy, float amount)
    {
        int32 points = std::max<int32>(1, int32(amount));
        if (HasBladeMarker(player, MOD_OPEN_WOUND))
        {
            int32 tick = std::max<int32>(1, points / OPEN_WOUND_TICKS);
            Lasting(player, enemy, SPELL_OPEN_WOUND, OPEN_WOUND_MS, &tick);
        }
        else
            player->CastCustomSpell(enemy, SPELL_PHANTOM_STRIKE, &points, nullptr, nullptr, true);
    }

    // The phantom's sweep: up to 2 other enemies within 8 yards of its victim for 30% of its strike (Shadow Cleave:
    // 3 for 40%), struck or (Open Wound) bleeding as the victim does.
    void PhantomSweep(Player* player, Unit* victim, float amount)
    {
        bool cleave = HasBladeMarker(player, MOD_SHADOW_CLEAVE);
        std::size_t most = cleave ? CLEAVE_TARGETS : SWEEP_TARGETS, count = 0;
        float sweep = amount * (cleave ? CLEAVE_SHARE : SWEEP_SHARE);
        for (Unit* enemy : EnemiesAround(player, victim, CLEAVE_RADIUS))
            if (enemy != victim && count++ < most)
                PhantomBlow(player, enemy, sweep);
    }

    // After the phantom's hit: the next Sinister Strike 10 Energy cheaper (Fatal Opening: the next builder too);
    // on the Hero's Shadow Word: Pain target, Phantom Wound; Frost Phantom, Flame Phantom, Marked Execution,
    // Corrupted Blade, Restoring Phantom, Bleeding Follow-Through on theirs.
    void PhantomAftermath(Player* player, Unit* victim, float amount)
    {
        ObjectGuid me = player->GetGUID();
        if (Knows(player, SPELL_SINISTER_STRIKE))
            Renew(player, SPELL_PHANTOM_OPENING);
        if (HasBladeMarker(player, MOD_FATAL_OPENING))
            Renew(player, SPELL_FATAL_OPENING);
        if (victim->IsAlive() && victim->GetAuraOfRankedSpell(SPELL_SHADOW_WORD_PAIN, me))
            AddDot(player, victim, SPELL_PHANTOM_WOUND, amount * PHANTOM_WOUND_SHARE, PHANTOM_DOT_MS);
        if (HasBladeMarker(player, MOD_FROST_PHANTOM) && victim->HasAura(SPELL_FROST_FEVER, me))
            Strike(player, victim, SPELL_FROST_PHANTOM, player->GetTotalAttackPowerValue(BASE_ATTACK) * FROST_PHANTOM
                * player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE,
                    SPELL_SCHOOL_MASK_FROST));
        if (HasBladeMarker(player, MOD_FLAME_PHANTOM) && victim->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
            Strike(player, victim, SPELL_FLAME_PHANTOM,
                RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_EVISCERATE) * FLAME_PHANTOM);
        if (HasBladeMarker(player, MOD_MARKED_EXECUTION) && victim->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me))
            for (Unit* enemy : EnemiesAround(player, victim, MARKED_EXECUTION_RANGE))
                if (enemy != victim)
                {
                    PhantomBlow(player, enemy, amount * MARKED_EXECUTION);
                    break;
                }
        if (HasBladeMarker(player, MOD_CORRUPTED_BLADE) && victim->IsAlive()
            && victim->GetAuraOfRankedSpell(SPELL_CORRUPTION, me))
            AddDot(player, victim, SPELL_CORRUPTED_BLADE, amount * CORRUPTED_SHARE, PHANTOM_DOT_MS);
        State& state = StateOf(player);
        if (HasBladeMarker(player, MOD_RESTORING_PHANTOM) && Ready(state.RestoringAt, RESTORING_EVERY_MS)
            && player->GetAuraOfRankedSpell(SPELL_RENEW, me))
        {
            state.RestoringAt = Now();
            int32 heal = std::max<int32>(1, int32(RunePower(player, SPELL_SCHOOL_MASK_HOLY, SPELL_EVISCERATE, false)
                * RESTORING_POWER));
            Report(player, SPELL_RESTORING_PHANTOM, 'H', heal);
            player->CastCustomSpell(player, SPELL_RESTORING_PHANTOM, &heal, nullptr, nullptr, true);
        }
        if (HasBladeMarker(player, MOD_BLEEDING_FOLLOW) && victim->GetAuraOfRankedSpell(SPELL_REND, me))
            Renew(player, SPELL_BLEEDING_FOLLOW);
    }

    // The phantom arriving: on its victim (Death Follows: the nearest enemy within 10 yards if it died first, once),
    // all of it at once (Executioner 30% more) or in 3 quick cuts (Thousand Cuts, 15% more, each sweeping a third;
    // one bleed with Open Wound), with its sweep (of the strike before the option). Then the aftermath.
    void Phantom(Player* player, ObjectGuid victimGuid, Position at, float amount)
    {
        Unit* victim = ObjectAccessor::GetUnit(*player, victimGuid);
        if (!Valid(player, victim))
        {
            victim = nullptr;
            if (HasBladeMarker(player, MOD_DEATH_FOLLOWS))
            {
                float best = FOLLOW_RANGE;
                for (Unit* enemy : EnemiesAround(player, player, FOLLOW_RANGE * 3.0f))
                    if (float dist = enemy->GetExactDist(at); dist <= best)
                    {
                        best = dist;
                        victim = enemy;
                    }
            }
            if (!victim)
                return;
        }
        // The Backstab mark, spent: 25% more (Marked for Murder: 40%).
        if (victim->HasAura(SPELL_MARKED_FOR_MURDER, player->GetGUID()))
        {
            victim->RemoveAurasDueToSpell(SPELL_MARKED_FOR_MURDER, player->GetGUID());
            amount *= HasBladeMarker(player, MOD_MARKED_FOR_MURDER) ? MARKED_FOR_MURDER : BACKSTAB_MARK;
        }
        if (HasBladeMarker(player, MOD_EXECUTIONER))
            PhantomBlow(player, victim, amount * EXECUTIONER);
        else if (HasBladeMarker(player, MOD_THOUSAND_CUTS) && !HasBladeMarker(player, MOD_OPEN_WOUND))
        {
            float cut = amount * THOUSAND_CUTS / CUTS, swept = amount / CUTS;
            ObjectGuid target = victim->GetGUID();
            for (uint32 i = 0; i < CUTS; ++i)
                player->m_Events.AddEventAtOffset([player, target, cut, swept]()
                {
                    Unit* unit = ObjectAccessor::GetUnit(*player, target);
                    if (!player->IsInWorld() || !Valid(player, unit))
                        return;
                    PhantomBlow(player, unit, cut);
                    PhantomSweep(player, unit, swept);
                }, Milliseconds(i * CUT_SPACING_MS));
        }
        else if (HasBladeMarker(player, MOD_THOUSAND_CUTS))
            PhantomBlow(player, victim, amount * THOUSAND_CUTS);
        else
            PhantomBlow(player, victim, amount);
        if (!HasBladeMarker(player, MOD_THOUSAND_CUTS) || HasBladeMarker(player, MOD_OPEN_WOUND))
            PhantomSweep(player, victim, amount);
        Lasting(player, player, SPELL_PHANTOM_RUSH, PHANTOM_RUSH_MS);
        if (HasBladeMarker(player, MOD_VANISHING_ACT))
            Lasting(player, player, SPELL_VANISHING_ACT, VANISHING_ACT_MS);
        PhantomAftermath(player, victim, amount);
    }

    // Eviscerate's hit: the phantom, 290% of it, 0.6 sec later (0.1 with Fatal Opening; 2 sec and 30% more with
    // Perfect Ambush; 20% more as Open Wound's bleed).
    void QueuePhantom(Player* player, Unit* victim, float damage)
    {
        if (damage <= 0.0f)
            return;
        float amount = damage * PHANTOM_SHARE;
        uint32 delay = PHANTOM_DELAY_MS;
        if (HasBladeMarker(player, MOD_FATAL_OPENING))
            delay = QUICK_DEATH_MS;
        else if (HasBladeMarker(player, MOD_PERFECT_AMBUSH))
        {
            delay = PATIENT_KILLER_MS;
            amount *= PATIENT_KILLER;
        }
        else if (HasBladeMarker(player, MOD_OPEN_WOUND))
            amount *= OPEN_WOUND;
        ObjectGuid target = victim->GetGUID();
        Position at = victim->GetPosition();
        // The phantom itself: the Hero's shadowy double, out of a puff behind the victim (away from the Hero), its
        // blow when the strike lands, gone again a moment after (npc_titan_rune_phantom_assassin).
        ObjectGuid ghostGuid;
        float angle = player->GetAngle(victim);
        Position behind(victim->GetPositionX() + PHANTOM_BEHIND * std::cos(angle),
            victim->GetPositionY() + PHANTOM_BEHIND * std::sin(angle), victim->GetPositionZ(), angle + float(M_PI));
        if (TempSummon* ghost = player->GetMap()->SummonCreature(NPC_PHANTOM_ASSASSIN, behind,
            sSummonPropertiesStore.LookupEntry(SUMMON_PROPERTIES_GUARDIAN), delay + PHANTOM_LINGER_MS, player))
        {
            ghost->SetFacingToObject(victim);
            ghostGuid = ghost->GetGUID();
        }
        player->m_Events.AddEventAtOffset([player, target, at, amount, ghostGuid]()
        {
            if (!player->IsInWorld() || !player->IsAlive() || !player->HasAura(SPELL_RUNE_SPECTRAL_BLADE))
                return;
            if (Creature* ghost = ghostGuid ? ObjectAccessor::GetCreature(*player, ghostGuid) : nullptr)
            {
                if (Unit* victim = ObjectAccessor::GetUnit(*player, target))
                    ghost->SetFacingToObject(victim);
                ghost->HandleEmoteCommand(EMOTE_ONESHOT_ATTACK1H);
                ghost->m_Events.AddEventAtOffset([ghost]() { ghost->CastSpell(ghost, SPELL_PHANTOM_VANISH, true); },
                    Milliseconds(PHANTOM_LINGER_MS - 200));
            }
            Phantom(player, target, at, amount);
        }, Milliseconds(delay));
    }

    // ---- The Wild Hunt -----------------------------------------------------------------------------------------

    bool HasHuntMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_HUNT_MODIFIER_FIRST, modifier);
    }

    std::vector<Creature*> LiveBeasts(Player* player)
    {
        State& state = StateOf(player);
        std::vector<Creature*> live;
        std::vector<ObjectGuid> kept;
        for (ObjectGuid guid : state.SpectralBeasts)
            if (Creature* beast = ObjectAccessor::GetCreature(*player, guid); beast && beast->IsAlive())
            {
                live.push_back(beast);
                kept.push_back(guid);
            }
        state.SpectralBeasts = kept;
        return live;
    }

    void DismissBeast(Player* player)
    {
        for (Creature* beast : LiveBeasts(player))
            if (TempSummon* summon = beast->ToTempSummon())
                summon->UnSummon();
        StateOf(player).SpectralBeasts.clear();
    }

    // The Hero's pet in Bestial Wrath (theirs).
    bool InWrath(Player* player)
    {
        Pet* pet = player->GetPet();
        return pet && pet->IsAlive() && pet->HasAura(SPELL_BESTIAL_WRATH, player->GetGUID());
    }

    // A Spectral Beast for ms (Long Hunt: 14 sec, Bestial Wrath's 6) on the enemy given, else the pet's enemy, else
    // the Hero's target, at its side; 8 at most (the oldest simply goes, no farewell). Needs a living pet and an
    // enemy.
    void Unleash(Player* player, uint32 ms, Unit* target = nullptr)
    {
        Pet* pet = player->GetPet();
        if (!pet || !pet->IsAlive())
            return;
        if (!Valid(player, target))
            target = pet->GetVictim();
        if (!Valid(player, target))
            target = player->GetSelectedUnit();
        if (!Valid(player, target) || !player->IsWithinDistInMap(target, BEAST_RANGE))
            return;
        if (HasHuntMarker(player, MOD_LONG_HUNT))
            ms = ms >= BEAST_MS ? LONG_HUNT_MS : LONG_WRATH_MS;
        std::vector<Creature*> beasts = LiveBeasts(player);
        State& state = StateOf(player);
        if (beasts.size() >= MAX_BEASTS)
            if (TempSummon* oldest = beasts.front()->ToTempSummon())
            {
                oldest->UnSummon();
                state.SpectralBeasts.erase(state.SpectralBeasts.begin());
            }
        Position pos = target->GetNearPosition(1.5f, frand(0.0f, 2.0f * float(M_PI)));
        TempSummon* beast = player->GetMap()->SummonCreature(NPC_SPECTRAL_BEAST, pos,
            sSummonPropertiesStore.LookupEntry(SUMMON_PROPERTIES_GUARDIAN), ms, player);
        if (!beast)
            return;
        state.SpectralBeasts.push_back(beast->GetGUID());
        if (beast->IsAIEnabled)
        {
            beast->AI()->SetGUID(target->GetGUID(), 0);
            beast->AI()->SetData(0, ms);
        }
    }

    // Kill Command: a beast for 10 sec. In Bestial Wrath it comes back in 5 sec.
    void KillCommand(Player* player)
    {
        Unleash(player, BEAST_MS);
        if (!InWrath(player))
            return;
        if (player->GetSpellCooldownDelay(SPELL_KILL_COMMAND) > WRATH_KILL_COMMAND_MS)
            player->ModifySpellCooldown(SPELL_KILL_COMMAND,
                int32(WRATH_KILL_COMMAND_MS) - int32(player->GetSpellCooldownDelay(SPELL_KILL_COMMAND)));
    }

    // Multi-Shot: a beast at each enemy it hits (3; Scattering Volley 4), for 10 sec.
    void HuntMultiShot(Player* player, Unit* target)
    {
        Unleash(player, BEAST_MS, target);
    }

    // Arcane Shot on a beast's target: its next bite there 20% more (Arcane Hunt 80%; one charge, 6 sec).
    void HuntArcane(Player* player, Unit* target)
    {
        for (Creature* beast : LiveBeasts(player))
            if (beast->GetTarget() == target->GetGUID())
            {
                State& state = StateOf(player);
                state.HuntChargePrey = target->GetGUID();
                state.HuntChargeUntil = Now() + HUNT_CHARGE_MS;
                return;
            }
    }

    // Storm Hunt: Lightning Bolt sends the beasts to its target, their next bite 20% of spell power as Nature (6 sec
    // apart).
    void HuntStorm(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        if (!HasHuntMarker(player, MOD_STORM_HUNT) || !Ready(state.StormHuntAt, STORM_HUNT_EVERY_MS))
            return;
        std::vector<Creature*> beasts = LiveBeasts(player);
        if (beasts.empty())
            return;
        state.StormHuntAt = Now();
        state.StormChargeUntil = Now() + STORM_HUNT_EVERY_MS;
        for (Creature* beast : beasts)
            if (beast->IsAIEnabled)
                beast->AI()->SetGUID(target->GetGUID(), 0);
    }

    // The bite's share more for Arcane Shot's charge on the prey (spent).
    float HuntCharge(Player* player, Unit* prey)
    {
        State& state = StateOf(player);
        if (state.HuntChargePrey != prey->GetGUID() || Now() >= state.HuntChargeUntil)
            return 1.0f;
        state.HuntChargePrey.Clear();
        return HasHuntMarker(player, MOD_ARCANE_HUNT) ? ARCANE_HUNT : ARCANE_CHARGE;
    }

    // Storm Hunt's Nature for the next bite (spent), else 0.
    float HuntStormCharge(Player* player)
    {
        State& state = StateOf(player);
        if (!state.StormChargeUntil || Now() >= state.StormChargeUntil)
            return 0.0f;
        state.StormChargeUntil = 0;
        return RunePower(player, SPELL_SCHOOL_MASK_NATURE, 0) * STORM_HUNT_SP;
    }

    // Bestial Wrath: Kill Command at most 5 sec away; then a beast a second while it lasts (WrathTick).
    void BestialWrath(Player* player)
    {
        State& state = StateOf(player);
        state.WrathTimer = WRATH_CALL_MS;
        if (player->GetSpellCooldownDelay(SPELL_KILL_COMMAND) > WRATH_KILL_COMMAND_MS)
            player->ModifySpellCooldown(SPELL_KILL_COMMAND,
                int32(WRATH_KILL_COMMAND_MS) - int32(player->GetSpellCooldownDelay(SPELL_KILL_COMMAND)));
    }

    void WrathTick(Player* player, uint32 diff)
    {
        if (!InWrath(player))
            return;
        State& state = StateOf(player);
        state.WrathTimer += diff;
        if (state.WrathTimer < WRATH_CALL_MS)
            return;
        state.WrathTimer = 0;
        Unleash(player, WRATH_BEAST_MS);
    }

    // ---- Shared by the five newest ----------------------------------------------------------------------------

    // .runedebug: a step of the newest runes, told to the Hero in chat.
    void Trace(Player* player, std::string const& text)
    {
        if (StateOf(player).Debug)
            ChatHandler(player->GetSession()).SendSysMessage("|cff88ccff[rune]|r " + text);
    }

    // The highest rank of the spell the Hero knows (0 none).
    uint32 KnownRank(Player* player, uint32 firstRank)
    {
        uint32 known = 0;
        for (uint32 id = firstRank; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (player->HasSpell(id))
                known = id;
        return known;
    }

    // A spell's direct damage on the target as the Hero would deal it (their power and bonuses; no crit).
    float DirectDamage(Player* player, Unit* target, uint32 spellId)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        if (!info)
            return 0.0f;
        int32 base = std::max(0, info->Effects[EFFECT_0].CalcValue(player));
        return float(player->SpellDamageBonusDone(target, info, uint32(base), SPELL_DIRECT_DAMAGE, EFFECT_0));
    }

    // The Hero's spell power of a school for a rune's own hits, never less than the average damage of their known
    // rank of floorSpell (so a Hero with little gear still deals something); withBonuses, their damage done bonuses
    // of the school too (the rune's strikes ignore their modifiers).
    float RunePower(Player* player, SpellSchoolMask school, uint32 floorSpell, bool withBonuses)
    {
        float floor = 0.0f;
        if (SpellInfo const* rank = sSpellMgr->GetSpellInfo(KnownRank(player, floorSpell)))
            floor = float(rank->Effects[EFFECT_0].BasePoints) + float(rank->Effects[EFFECT_0].DieSides + 1) / 2.0f;
        float power = std::max(float(player->SpellBaseDamageBonusDone(school)), floor);
        return withBonuses
            ? power * player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, school) : power;
    }

    // The Hero's damage done bonuses of a school (the rune's strikes ignore their modifiers).
    float SchoolBonus(Player* player, SpellSchoolMask school)
    {
        return player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, school);
    }

    // An aura ms longer, at most `most` over its application's own duration (a new cast starts again): its spell's
    // duration, or `given` for an aura the script gave its own (a rune's wound, 6 sec where its spell says 10).
    void ExtendAura(Aura* aura, int32 ms, int32 most, int32 given)
    {
        int32 extended = aura->GetMaxDuration() - (given ? given : aura->CalcMaxDuration());
        if (given)
            extended = std::max(0, extended);       // given less (a spread wound, its source's time left): none yet
        int32 more = std::min(ms, most - extended);
        if (more <= 0)
            return;
        aura->SetMaxDuration(aura->GetMaxDuration() + more);
        aura->SetDuration(aura->GetDuration() + more);
    }

    // An absorb of the Hero's on the unit (an earlier one replaced).
    void Ward(Player* player, Unit* unit, uint32 spellId, float amount)
    {
        int32 points = std::max<int32>(1, int32(amount));
        unit->RemoveAurasDueToSpell(spellId, player->GetGUID());
        Report(player, spellId, 'A', points);
        player->CastCustomSpell(unit, spellId, &points, nullptr, nullptr, true);
    }

    // A fresh buff on the Hero (an earlier one replaced).
    void Renew(Player* player, uint32 spellId)
    {
        player->RemoveAurasDueToSpell(spellId);
        player->AddAura(spellId, player);
    }

    // Since a moment (game ms; 0 never): at least ms ago.
    bool Ready(uint32 at, uint32 ms)
    {
        return !at || Now() - at >= ms;
    }

    // How often a rune damage over time ticks (its aura's period: a second unless it says otherwise).
    int32 DotPeriod(uint32 spellId)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        int32 period = info ? info->Effects[EFFECT_0].Amplitude : 0;
        return period > 0 ? period : 1000;
    }

    // What a rune damage over time of the Hero's still holds on the target.
    float DotLeft(Player* player, Unit* target, uint32 spellId)
    {
        Aura* aura = target->GetAura(spellId, player->GetGUID());
        auto tick = dotTicks.find({ target->GetGUID(), spellId, player->GetGUID() });
        return aura && tick != dotTicks.end()
            ? float(tick->second) * float(aura->GetDuration() / DotPeriod(spellId)) : 0.0f;
    }

    // A damage over time of fresh over ms (a tick each period): what is left of one already there is kept, up to
    // twice a fresh one (most: another cap, a whole series' twice); its tick timer runs on.
    void AddDot(Player* player, Unit* target, uint32 spellId, float fresh, int32 ms, float most)
    {
        float total = std::min(DotLeft(player, target, spellId) + fresh, most > 0.0f ? most : 2.0f * fresh);
        int32 tick = std::max<int32>(1, int32(total / float(std::max(1, ms / DotPeriod(spellId)))));
        Lasting(player, target, spellId, ms, &tick);
    }

    void Strike(Player* player, Unit* target, uint32 spellId, float amount)
    {
        int32 points = std::max<int32>(1, int32(amount));
        player->CastCustomSpell(target, spellId, &points, nullptr, nullptr, true);
    }

    // A replacement ability's hit on its main target, counting as the base it replaces while it lands
    // (LegendaryRunes::CountHitAs).
    void StrikeAs(Player* player, Unit* target, uint32 spellId, float amount, uint32 base)
    {
        LegendaryRunes::CountHitAs(spellId, base);
        Strike(player, target, spellId, amount);
        LegendaryRunes::CountHitAs(0, 0);
    }

    // A summon of the rune's that only flies where it is told: the Hero's side, passive, out of reach.
    TempSummon* SummonFlier(Player* player, uint32 entry, Position const& at, uint32 ms, uint32 form)
    {
        TempSummon* flier = player->GetMap()->SummonCreature(entry, at, nullptr, ms, player);
        if (!flier)
            return nullptr;
        flier->SetFaction(player->GetFaction());
        flier->SetReactState(REACT_PASSIVE);
        flier->SetCanFly(true);
        flier->SetDisableGravity(true);
        flier->AddAura(form, flier);
        return flier;
    }

    void Dismiss(Player* player, ObjectGuid guid)
    {
        if (Creature* creature = guid ? ObjectAccessor::GetCreature(*player, guid) : nullptr)
            if (TempSummon* summon = creature->ToTempSummon())
                summon->UnSummon();
    }

    // ---- Arcane Mind -------------------------------------------------------------------------------------------

    bool HasMindMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_MIND_MODIFIER_FIRST, modifier);
    }

    uint8 Insight(Player* player)
    {
        Aura* aura = player->GetAura(SPELL_ARCANE_INSIGHT);
        return aura ? aura->GetStackAmount() : 0;
    }

    // Whether the spell's hit on the target was critical.
    bool HitCrit(Spell* spell, Unit* target)
    {
        for (TargetInfo const& info : *spell->GetUniqueTargetInfo())
            if (info.targetGUID == target->GetGUID())
                return info.crit;
        return false;
    }

    // Insight gained: up to 4 (6 with Patient Calculation), 15 sec, renewed; at 3 or more Mind Unbound shows it.
    void GainInsight(Player* player, uint8 count)
    {
        uint8 most = HasMindMarker(player, MOD_PATIENT_CALCULATION) ? PATIENT_INSIGHT : MAX_INSIGHT;
        uint8 have = Insight(player);
        Aura* aura = player->GetAura(SPELL_ARCANE_INSIGHT);
        if (!aura)
            aura = player->AddAura(SPELL_ARCANE_INSIGHT, player);
        if (!aura)
            return;
        aura->SetStackAmount(std::min<uint8>(most, have + count));
        aura->RefreshDuration();
        if (aura->GetStackAmount() < INSIGHT_THRESHOLD)
            return;
        Aura* unbound = player->GetAura(SPELL_MIND_UNBOUND);
        if (!unbound)
            unbound = player->AddAura(SPELL_MIND_UNBOUND, player);
        if (unbound)
            unbound->RefreshDuration();
    }

    // A direct Arcane Blast hit: 1 Insight (Accelerated Thought: every third, 2; Expanding Intellect: a critical
    // one, 2 more).
    void BlastInsight(Player* player, bool crit)
    {
        uint8 count = 1;
        State& state = StateOf(player);
        if (HasMindMarker(player, MOD_ACCELERATED_THOUGHT) && ++state.BlastCount >= ACCELERATED_EVERY)
        {
            state.BlastCount = 0;
            ++count;
        }
        if (crit && HasMindMarker(player, MOD_EXPANDING_INTELLECT))
            count += EXPANDING_BLAST;
        GainInsight(player, count);
    }

    // Arcane Missiles' own missile (a rank's).
    uint32 MissileOf(SpellInfo const* missiles)
    {
        for (uint8 i = 0; i < MAX_SPELL_EFFECTS; ++i)
            if (missiles->Effects[i].ApplyAuraName == SPELL_AURA_PERIODIC_TRIGGER_SPELL)
                return missiles->Effects[i].TriggerSpell;
        return 0;
    }

    struct InsightVolley
    {
        ObjectGuid Primary;
        uint32 Missile = 0;
        float Bonus = 1.0f;                 // Patient Calculation, Storm Conduit, Overclocked Intellect, Unbound Mind
        bool Channelled = true;             // the missiles fly while Arcane Missiles channels
        float Echo = 0.0f;                  // Lingering Equation: the volley's damage so far
        bool Shards = false;                // Missile Shards: the first missile still to split
    };

    // One Insight missile: 75% of one of Arcane Missiles' own (Focused Intention: 25% more); Fractured Thought: 2
    // more enemies within 8 yards for 35% of it, with none near 25% more; Lingering Equation: 40% of the missile
    // added to what the Arcane Echo still holds (an Echo already there kept up to twice the volley's 40% so far),
    // over 6 sec from now: the volley's Echo pays 40% of it in all, however its ticks fall between the missiles.
    void FireInsight(Player* player, std::shared_ptr<InsightVolley> volley)
    {
        if (!player->IsInWorld() || !player->IsAlive())
            return;
        if (volley->Channelled)
        {
            Spell* channel = player->GetCurrentSpell(CURRENT_CHANNELED_SPELL);
            if (!channel || channel->GetSpellInfo()->GetFirstRankSpell()->Id != SPELL_ARCANE_MISSILES)
                return;                     // interrupted: the rest of the volley is lost
        }
        Unit* target = ObjectAccessor::GetUnit(*player, volley->Primary);
        if (!Valid(player, target))
            return;
        float missile = DirectDamage(player, target, volley->Missile) * INSIGHT_SHARE * volley->Bonus;
        float hit = missile * (HasMindMarker(player, MOD_FOCUSED_INTENTION) ? FOCUSED_INTENTION : 1.0f);
        if (HasMindMarker(player, MOD_FRACTURED_THOUGHT))
        {
            std::size_t count = FRACTURED_TARGETS;
            for (Unit* enemy : EnemiesAround(player, target, FRACTURED_RADIUS))
                if (enemy != target && count)
                {
                    Strike(player, enemy, SPELL_INSIGHT_MISSILE, missile * FRACTURED_SHARE);
                    --count;
                }
            if (count == FRACTURED_TARGETS)
                hit *= FRACTURED_ALONE;
        }
        Strike(player, target, SPELL_INSIGHT_MISSILE, hit);
        if (volley->Shards)
        {
            volley->Shards = false;
            std::size_t count = SHARDS_TARGETS;
            for (Unit* enemy : EnemiesAround(player, target, SHARDS_RADIUS))
                if (enemy != target && count)
                {
                    Strike(player, enemy, SPELL_INSIGHT_MISSILE, hit * SHARDS_SHARE);
                    --count;
                }
        }
        if (!HasMindMarker(player, MOD_LINGERING_EQUATION))
            return;
        volley->Echo += hit;
        float total = std::min(DotLeft(player, target, SPELL_ARCANE_ECHO) + hit * ARCANE_ECHO_SHARE,
            2.0f * volley->Echo * ARCANE_ECHO_SHARE);
        int32 tick = std::max<int32>(1, int32(total / float(ARCANE_ECHO_MS / 1000)));
        Lasting(player, target, SPELL_ARCANE_ECHO, ARCANE_ECHO_MS, &tick);
    }

    // Mental Reserves: 3% of maximum mana back, Arcane Blast 30% more for 6 sec (its spell's).
    void MindReserves(Player* player)
    {
        player->EnergizeBySpell(player, SPELL_MENTAL_RESERVES,
            uint32(player->GetMaxPower(POWER_MANA) * RESERVES_MANA_PCT / 100.0f), POWER_MANA);
        Renew(player, SPELL_MENTAL_RESERVES);
    }

    // An empowered Arcane Missiles completed: the next Arcane Blast instant (6 sec); Mental Reserves; Arcane Charge
    // (6 sec); Shocking Clarity (in Lightning Shield) a Nature bolt at its target for each Insight it spent.
    void MindComplete(Player* player)
    {
        State& state = StateOf(player);
        state.EmpoweredAt = Now();
        Renew(player, SPELL_MIND_FLOW);
        if (HasMindMarker(player, MOD_MENTAL_RESERVES))
            MindReserves(player);
        if (HasMindMarker(player, MOD_ARCANE_CHARGE))
            Lasting(player, player, SPELL_ARCANE_CHARGED, ARCANE_CHARGE_MS);
        Unit* target = ObjectAccessor::GetUnit(*player, state.MindTarget);
        if (HasMindMarker(player, MOD_SHOCKING_CLARITY) && state.MindSpent && Valid(player, target)
            && player->GetAuraOfRankedSpell(SPELL_LIGHTNING_SHIELD, player->GetGUID()))
        {
            float bolt = RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_ARCANE_BLAST) * CLARITY_POWER;
            Strike(player, target, SPELL_SHOCKING_CLARITY, bolt * float(state.MindSpent));
        }
    }

    // Insight spent, count of it (its look gone below 3).
    void SpendInsight(Player* player, uint8 count)
    {
        Aura* aura = player->GetAura(SPELL_ARCANE_INSIGHT);
        if (!aura)
            return;
        if (aura->GetStackAmount() <= count)
            player->RemoveAurasDueToSpell(SPELL_ARCANE_INSIGHT);
        else
            aura->SetStackAmount(aura->GetStackAmount() - count);
        if (Insight(player) < INSIGHT_THRESHOLD)
            player->RemoveAurasDueToSpell(SPELL_MIND_UNBOUND);
    }

    // A direct Arcane Blast hit on an enemy: Storm Conduit's mark (15 sec); Arcane Charge spent, 60% of spell
    // power at it.
    void MindBlasted(Player* player, Unit* enemy)
    {
        std::map<ObjectGuid, uint32>& blasted = StateOf(player).Blasted;
        for (auto it = blasted.begin(); it != blasted.end();)
            it = Now() - it->second >= BLASTED_MS ? blasted.erase(it) : std::next(it);
        blasted[enemy->GetGUID()] = Now();
        if (!player->HasAura(SPELL_ARCANE_CHARGED))
            return;
        player->RemoveAurasDueToSpell(SPELL_ARCANE_CHARGED);
        Strike(player, enemy, SPELL_ARCANE_CHARGE,
            RunePower(player, SPELL_SCHOOL_MASK_ARCANE, SPELL_ARCANE_BLAST) * CHARGE_BLAST_POWER);
    }

    // A direct Lightning Bolt hit: Insight (8 sec apart); Storm Conduit, on an enemy the Hero's Arcane Blast hit,
    // the next Insight volley 50% more.
    void MindBolt(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        if (Ready(state.BoltInsightAt, BOLT_INSIGHT_EVERY_MS))
        {
            state.BoltInsightAt = Now();
            GainInsight(player, 1);
        }
        auto blasted = state.Blasted.find(enemy->GetGUID());
        if (HasMindMarker(player, MOD_STORM_CONDUIT) && blasted != state.Blasted.end()
            && Now() - blasted->second < BLASTED_MS)
            Renew(player, SPELL_STORM_CONDUIT_CHARGE);
    }

    // Starfall Equation: a direct Starfire hit, 2 Insight and the next Arcane Blast 50% more (6 sec apart).
    void MindStarfire(Player* player)
    {
        State& state = StateOf(player);
        if (!HasMindMarker(player, MOD_STARFALL_EQUATION) || !Ready(state.StarfallAt, STARFALL_EVERY_MS))
            return;
        state.StarfallAt = Now();
        GainInsight(player, STARFALL_INSIGHT);
        Renew(player, SPELL_STARFALL_EQUATION);
    }

    // Missile Shards: a direct Frostbolt hit, an Insight (8 sec apart), and the next volley readied (15 sec).
    void MindFrostbolt(Player* player)
    {
        if (!HasMindMarker(player, MOD_MISSILE_SHARDS))
            return;
        State& state = StateOf(player);
        state.ShardsAt = Now();
        if (Ready(state.ShardsInsightAt, SHARDS_INSIGHT_EVERY_MS))
        {
            state.ShardsInsightAt = Now();
            GainInsight(player, 1);
        }
    }

    // Arcane Explosion cast: on 3 or more enemies 1 Insight (Expanding Intellect: a critical one, 1 more); Arcane
    // Charge spent, 30% of spell power on up to 5 enemies within 8 yards.
    void MindExplosion(Player* player, uint32 hits, bool crit)
    {
        if (hits >= EXPLOSION_INSIGHT_ENEMIES)
            GainInsight(player, 1 + (crit && HasMindMarker(player, MOD_EXPANDING_INTELLECT) ? EXPANDING_EXPLOSION : 0));
        if (!player->HasAura(SPELL_ARCANE_CHARGED))
            return;
        player->RemoveAurasDueToSpell(SPELL_ARCANE_CHARGED);
        float burst = RunePower(player, SPELL_SCHOOL_MASK_ARCANE, SPELL_ARCANE_BLAST) * ARCANE_CHARGE_POWER;
        for (Unit* enemy : EnemiesIn(player, Circle(player->GetPosition(), ARCANE_CHARGE_RADIUS),
            ARCANE_CHARGE_TARGETS))
            Strike(player, enemy, SPELL_ARCANE_CHARGE, burst);
    }

    // Kindled Thought: a direct Fire Blast hit within 6 sec of an empowered channel's end fires 4 Insight missiles
    // at its target, 0.2 sec apart (once a channel).
    void MindFireBlast(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        if (!HasMindMarker(player, MOD_KINDLED_THOUGHT) || !state.EmpoweredAt
            || Now() - state.EmpoweredAt > KINDLED_AFTER_MS)
            return;
        SpellInfo const* missiles = sSpellMgr->GetSpellInfo(KnownRank(player, SPELL_ARCANE_MISSILES));
        if (!missiles)
            return;
        state.EmpoweredAt = 0;
        auto volley = std::make_shared<InsightVolley>();
        volley->Primary = target->GetGUID();
        volley->Missile = MissileOf(missiles);
        volley->Channelled = false;
        for (uint32 i = 0; i < KINDLED_MISSILES; ++i)
            player->m_Events.AddEventAtOffset([player, volley]() { FireInsight(player, volley); },
                Milliseconds(i * KINDLED_SPACING_MS));
    }

    // How long the Hero's Arcane Missiles channels, as the core times it (Spell::handle_immediate): its duration
    // mods, then their haste when it speeds its missiles.
    int32 ChannelMs(Player* player, SpellInfo const* missiles)
    {
        int32 duration = missiles->GetDuration();
        player->ApplySpellMod(missiles->Id, SPELLMOD_DURATION, duration);
        if (player->HasAuraTypeWithAffectMask(SPELL_AURA_PERIODIC_HASTE, missiles)
            || missiles->HasAttribute(SPELL_ATTR5_SPELL_HASTE_AFFECTS_PERIODIC))
            duration = int32(duration * player->GetFloatValue(UNIT_MOD_CAST_SPEED));
        return duration;
    }

    // Arcane Missiles at 3 Insight or more spends it all: its Insight volley, 2 missiles an Insight (8 at most;
    // Patient Calculation's 5 or 6, 30% more each above 4; Missile Shards 4 more), flies with the (hasted) channel,
    // whose own missiles are the rune's while it lasts (spell_titan_rune_arcane_missile). Overclocked Intellect:
    // all as it starts; Unbound Mind: no channel, the Insight missiles alone, 0.3 sec apart. The mana comes back
    // after the cast (spell_titan_rune_arcane_missiles).
    void Empower(Player* player, Unit* target, SpellInfo const* missiles)
    {
        uint8 spent = Insight(player);
        player->RemoveAurasDueToSpell(SPELL_ARCANE_INSIGHT);
        player->RemoveAurasDueToSpell(SPELL_MIND_UNBOUND);
        auto volley = std::make_shared<InsightVolley>();
        volley->Primary = target->GetGUID();
        volley->Missile = MissileOf(missiles);
        uint32 count = MISSILES_PER_INSIGHT * std::min(spent, MAX_INSIGHT);
        if (HasMindMarker(player, MOD_PATIENT_CALCULATION) && spent > MAX_INSIGHT)
            volley->Bonus += PATIENT_STEP * float(spent - MAX_INSIGHT);
        if (player->HasAura(SPELL_STORM_CONDUIT_CHARGE))
        {
            player->RemoveAurasDueToSpell(SPELL_STORM_CONDUIT_CHARGE);
            volley->Bonus *= STORM_CONDUIT;
        }
        State& state = StateOf(player);
        state.MindTarget = target->GetGUID();
        state.MindSpent = spent;
        if (HasMindMarker(player, MOD_MISSILE_SHARDS) && state.ShardsAt && Now() - state.ShardsAt <= SHARDS_READY_MS)
        {
            state.ShardsAt = 0;
            volley->Shards = true;
            count += SHARDS_EXTRA;
        }
        bool unbound = HasMindMarker(player, MOD_UNBOUND_MIND);
        bool overclocked = HasMindMarker(player, MOD_OVERCLOCKED_INTELLECT);
        if (overclocked)
            volley->Bonus *= OVERCLOCKED;
        if (unbound)
            volley->Bonus *= UNBOUND_BONUS;
        volley->Channelled = !unbound && !overclocked;
        state.MindChannel = !unbound;
        uint32 duration = uint32(std::max(1000, ChannelMs(player, missiles)));
        for (uint32 i = 0; i < count; ++i)
        {
            uint32 at = unbound ? i * UNBOUND_SPACING_MS : overclocked ? i * OVERCLOCK_SPACING_MS
                : duration * (2 * i + 1) / (2 * count);
            player->m_Events.AddEventAtOffset([player, volley]() { FireInsight(player, volley); }, Milliseconds(at));
        }
        if (!unbound)
            return;
        player->m_Events.AddEventAtOffset([player]()
        {
            if (player->IsInWorld() && player->IsAlive() && player->HasAura(SPELL_RUNE_ARCANE_MIND))
                MindComplete(player);
        }, Milliseconds(count * UNBOUND_SPACING_MS));
    }

    // ---- The Splintered Crown ----------------------------------------------------------------------------------

    bool HasCrownMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_CROWN_MODIFIER_FIRST, modifier);
    }

    // The crown over the Hero: one stack an Icicle waiting.
    void ShowCrown(Player* player)
    {
        uint8 waiting = StateOf(player).Icicles;
        if (!waiting)
        {
            player->RemoveAurasDueToSpell(SPELL_FROST_CROWN);
            return;
        }
        Aura* aura = player->GetAura(SPELL_FROST_CROWN);
        if (!aura)
            aura = player->AddAura(SPELL_FROST_CROWN, player);
        if (aura)
            aura->SetStackAmount(waiting);
    }

    // The Hero's Frost spell power for the crown's other Icicles (never less than their Frostbolt's own damage).
    float CrownPower(Player* player)
    {
        return RunePower(player, SPELL_SCHOOL_MASK_FROST, SPELL_FROSTBOLT);
    }

    bool Frostbitten(Player* player, Unit* enemy)
    {
        return enemy->HasAura(SPELL_CROWN_FROSTBITE, player->GetGUID());
    }

    // No other enemy within 8 yards of the target: the cleaving options' single-target half.
    bool CrownAlone(Player* player, Unit* target)
    {
        for (Unit* enemy : EnemiesAround(player, target, CROWN_ALONE_RADIUS))
            if (enemy != target)
                return false;
        return true;
    }

    // An Icicle strikes (any of the crown's): a Frostbolt's on their Permafrost slow, 40% more. Then Frostbite (6
    // sec) and Permafrost's slow (3 sec); Gathering Blizzard's stack (a Frostbolt's or Blizzard's: gather); every
    // fifth strike, Deep Freeze's 40% on the next Frostbolt; every sixth, Cold Front's instant Frostbolt.
    void IcicleStrike(Player* player, Unit* victim, float amount, bool frostbolt, bool gather = false)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        bool permafrost = HasCrownMarker(player, MOD_PERMAFROST);
        if (frostbolt && permafrost && victim->HasAura(SPELL_PERMAFROST, me))
            amount *= PERMAFROST;
        Strike(player, victim, SPELL_ICICLE, amount);
        if (victim->IsAlive())
        {
            Lasting(player, victim, SPELL_CROWN_FROSTBITE, FROSTBITE_MS);
            if (permafrost)
                Lasting(player, victim, SPELL_PERMAFROST, PERMAFROST_MS);
        }
        if (gather && HasCrownMarker(player, MOD_GATHERING_BLIZZARD))
        {
            Aura* gathering = player->GetAura(SPELL_GATHERING_BLIZZARD);
            if (!gathering)
                gathering = player->AddAura(SPELL_GATHERING_BLIZZARD, player);
            else if (gathering->GetStackAmount() < GATHERING_STACKS)
                gathering->ModStackAmount(1);
            if (gathering)
                gathering->RefreshDuration();
        }
        if (HasCrownMarker(player, MOD_DEEP_FREEZE) && ++state.FreezeStrikes >= DEEP_FREEZE_EVERY)
        {
            state.FreezeStrikes = 0;
            Renew(player, SPELL_DEEP_FREEZE);
        }
        if (HasCrownMarker(player, MOD_COLD_FRONT) && ++state.IcicleAttacks >= COLD_FRONT_EVERY)
        {
            state.IcicleAttacks = 0;
            Renew(player, SPELL_COLD_FRONT);
        }
    }

    // A Frostbolt's Icicle loosed at its victim (gone or out of reach: it melts). Splintering Ice: half of it to up
    // to 2 others within 8 yards, alone 30% more; alone, Hailstorm Crown 25% more and Whiteout 30% more.
    void LoosenIcicle(Player* player, ObjectGuid victimGuid, float icicle)
    {
        State& state = StateOf(player);
        if (state.Icicles)
            --state.Icicles;
        ShowCrown(player);
        Unit* victim = ObjectAccessor::GetUnit(*player, victimGuid);
        if (!player->IsAlive() || !Valid(player, victim) || !player->IsWithinDistInMap(victim, ICICLE_RANGE))
        {
            Trace(player, "Icicle melted: its target is gone or out of reach");
            return;
        }
        Trace(player, Acore::StringFormat("Icicle loosed at {} for {}", victim->GetName(), icicle));
        bool alone = CrownAlone(player, victim);
        if (HasCrownMarker(player, MOD_SPLINTERING_ICE))
        {
            std::size_t count = SPLINTERING_TARGETS;
            for (Unit* enemy : EnemiesAround(player, victim, SPLINTERING_RADIUS))
                if (enemy != victim && count)
                {
                    Strike(player, enemy, SPELL_ICE_SPLINTER, icicle * SPLINTERING_SHARE);
                    --count;
                }
            if (alone)
                icicle *= SPLINTERING_ALONE;
        }
        if (alone && HasCrownMarker(player, MOD_HAILSTORM_CROWN))
            icicle *= HAILSTORM_ALONE;
        if (alone && HasCrownMarker(player, MOD_WHITEOUT))
            icicle *= WHITEOUT_ALONE;
        IcicleStrike(player, victim, icicle, true, true);
    }

    // A direct Frostbolt hit forms an Icicle (5 waiting at most): 40% of the Frostbolt's damage (Glacial Spear 35%
    // more), loosed 1 sec later at the same victim. Frozen Volley alone: every third Frostbolt one more. Runic Rime:
    // after the Hero's Icy Touch, the next 2 Frostbolts within 10 sec one more at 70%.
    void FormIcicle(Player* player, Unit* victim, float frostbolt)
    {
        State& state = StateOf(player);
        if (frostbolt <= 0.0f)
            return;
        float icicle = frostbolt * ICICLE_SHARE * (HasCrownMarker(player, MOD_GLACIAL_SPEAR) ? GLACIAL_SPEAR : 1.0f);
        std::vector<float> icicles = { icicle };
        if (++state.CrownBolts >= VOLLEY_ALONE_EVERY)
        {
            state.CrownBolts = 0;
            if (HasCrownMarker(player, MOD_FROZEN_VOLLEY) && CrownAlone(player, victim))
                icicles.push_back(icicle);
        }
        if (state.RimeCharges && Now() < state.RimeUntil)
        {
            --state.RimeCharges;
            icicles.push_back(icicle * RIME_SHARE);
        }
        ObjectGuid guid = victim->GetGUID();
        for (std::size_t i = 0; i < icicles.size(); ++i)
        {
            if (state.Icicles >= MAX_ICICLES)
            {
                Trace(player, Acore::StringFormat("Frostbolt hit for {}: no Icicle ({} waiting)", frostbolt,
                    state.Icicles));
                return;
            }
            ++state.Icicles;
            float each = icicles[i];
            player->m_Events.AddEventAtOffset([player, guid, each]()
            {
                if (player->IsInWorld())
                    LoosenIcicle(player, guid, each);
            }, Milliseconds(ICICLE_DELAY_MS + TWIN_SPACING_MS * i));
        }
        ShowCrown(player);
    }

    // Twin Icicles: a direct Ice Lance hit looses 2 at its target, 25% of spell power each (Twin Fangs 35%), and
    // one more for each stack of Gathering Blizzard (spent). The second: Twin Fangs' wound (20% over 4 sec),
    // Glacial Wound (55% over 6 sec), Cold Snap (the next Frostbolt 25% faster).
    void CrownIceLance(Player* player, Unit* victim)
    {
        float icicle = CrownPower(player) * (HasCrownMarker(player, MOD_TWIN_FANGS) ? TWIN_FANGS_POWER : TWIN_POWER);
        uint8 gathered = 0;
        if (Aura* gathering = player->GetAura(SPELL_GATHERING_BLIZZARD))
        {
            gathered = gathering->GetStackAmount();
            player->RemoveAurasDueToSpell(SPELL_GATHERING_BLIZZARD);
        }
        IcicleStrike(player, victim, icicle, false);
        ObjectGuid guid = victim->GetGUID();
        for (uint8 i = 0; i < gathered; ++i)
            player->m_Events.AddEventAtOffset([player, guid, icicle]()
            {
                Unit* target = ObjectAccessor::GetUnit(*player, guid);
                if (player->IsInWorld() && player->IsAlive() && Valid(player, target))
                    IcicleStrike(player, target, icicle, false);
            }, Milliseconds(TWIN_SPACING_MS * (i + 2)));
        player->m_Events.AddEventAtOffset([player, guid, icicle]()
        {
            Unit* target = ObjectAccessor::GetUnit(*player, guid);
            if (!player->IsInWorld() || !player->IsAlive() || !Valid(player, target))
                return;
            IcicleStrike(player, target, icicle, false);
            float power = CrownPower(player);
            if (HasCrownMarker(player, MOD_TWIN_FANGS) && target->IsAlive())
                AddDot(player, target, SPELL_FROST_WOUND, power * TWIN_WOUND_POWER, TWIN_WOUND_MS);
            if (HasCrownMarker(player, MOD_GLACIAL_WOUND) && target->IsAlive())
                AddDot(player, target, SPELL_FROST_WOUND, power * GLACIAL_WOUND_POWER, GLACIAL_WOUND_MS);
            if (HasCrownMarker(player, MOD_COLD_SNAP))
                Renew(player, SPELL_COLD_SNAP);
        }, Milliseconds(TWIN_SPACING_MS));
    }

    // Cone of Cold's Icicle at an enemy it hit (5 a cast), 15% of spell power (Frozen Volley: 2 of 15%); Brittle
    // Impact 30% more on the Hero's Frostbite; Whiteout: each also at up to 2 within 6 yards for 40%.
    void CrownCone(Player* player, Unit* victim)
    {
        bool volley = HasCrownMarker(player, MOD_FROZEN_VOLLEY);
        float icicle = CrownPower(player) * (volley ? VOLLEY_POWER : FRONT_POWER)
            * (HasCrownMarker(player, MOD_BRITTLE_IMPACT) && Frostbitten(player, victim) ? BRITTLE_IMPACT : 1.0f);
        for (uint8 i = 0; i < (volley ? 2 : 1) && victim->IsAlive(); ++i)
        {
            if (HasCrownMarker(player, MOD_WHITEOUT))
            {
                std::size_t count = WHITEOUT_TARGETS;
                for (Unit* enemy : EnemiesAround(player, victim, WHITEOUT_RADIUS))
                    if (enemy != victim && count)
                    {
                        Strike(player, enemy, SPELL_ICE_SPLINTER, icicle * WHITEOUT_SHARE);
                        --count;
                    }
            }
            IcicleStrike(player, victim, icicle, false);
        }
    }

    // Frostfire Fracture: a direct Fire Blast on the Hero's Frostbite erupts in an Icicle, 60% of spell power to it
    // and up to 2 others within 6 yards (8 sec apart). Runic Rime: Icy Touch readies 2 extra Icicles (10 sec).
    void CrownStrike(Player* player, Unit* victim, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_ICY_TOUCH && HasCrownMarker(player, MOD_RUNIC_RIME))
        {
            state.RimeCharges = RIME_CHARGES;
            state.RimeUntil = Now() + RIME_MS;
        }
        if (firstRank == SPELL_FIRE_BLAST && HasCrownMarker(player, MOD_FROSTFIRE_FRACTURE)
            && Frostbitten(player, victim) && Ready(state.FractureAt, FRACTURE_EVERY_MS))
        {
            state.FractureAt = Now();
            float icicle = CrownPower(player) * FRACTURE_POWER;
            IcicleStrike(player, victim, icicle, false);
            std::size_t count = FROSTFIRE_TARGETS;
            for (Unit* enemy : EnemiesAround(player, victim, FROSTFIRE_RADIUS))
                if (enemy != victim && count)
                {
                    IcicleStrike(player, enemy, icicle, false);
                    --count;
                }
        }
    }

    // Hailstorm: each 2 sec of Blizzard's channel (Hailstorm Crown: each second), an Icicle at the enemy it damaged
    // in that time with the most health (by share), 20% of spell power (Hailstorm Crown 15%). Whiteout: also up to 2
    // within 6 yards for 40%. Gathering Blizzard: each, an Icicle more on the next Ice Lance (3 at most).
    void HailTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        Spell* channel = player->GetCurrentSpell(CURRENT_CHANNELED_SPELL);
        if (!channel || channel->m_spellInfo->GetFirstRankSpell()->Id != SPELL_BLIZZARD)
        {
            state.HailTimer = 0;
            state.BlizzardHit.clear();
            return;
        }
        bool crown = HasCrownMarker(player, MOD_HAILSTORM_CROWN);
        uint32 every = crown ? HAILSTORM_CROWN_MS : HAILSTORM_MS;
        state.HailTimer += diff;
        if (state.HailTimer < every)
            return;
        state.HailTimer -= every;
        Unit* best = nullptr;
        for (auto const& [guid, at] : state.BlizzardHit)
            if (Now() - at <= every)
                if (Unit* enemy = ObjectAccessor::GetUnit(*player, guid);
                    Valid(player, enemy) && (!best || enemy->GetHealthPct() > best->GetHealthPct()))
                    best = enemy;
        state.BlizzardHit.clear();
        if (!best)
            return;
        float icicle = CrownPower(player) * (crown ? HAILSTORM_CROWN_POWER : HAILSTORM_POWER);
        if (HasCrownMarker(player, MOD_WHITEOUT))
        {
            std::size_t count = WHITEOUT_TARGETS;
            for (Unit* enemy : EnemiesAround(player, best, WHITEOUT_RADIUS))
                if (enemy != best && count)
                {
                    Strike(player, enemy, SPELL_ICE_SPLINTER, icicle * WHITEOUT_SHARE);
                    --count;
                }
        }
        IcicleStrike(player, best, icicle, false, true);
    }

    // A direct Frostbolt or Ice Lance hit's damage: 20% more on the Hero's Frostbite; a Frostbolt there 25% more
    // with Brittle Impact, and 40% more spending Deep Freeze.
    float CrownBoltDamage(Player* player, Unit* victim, uint32 firstRank, float damage)
    {
        bool bitten = Frostbitten(player, victim);
        if (bitten)
            damage *= FROSTBITE_BONUS;
        if (firstRank != SPELL_FROSTBOLT)
            return damage;
        if (bitten && HasCrownMarker(player, MOD_BRITTLE_IMPACT))
            damage *= BRITTLE_BOLT;
        if (player->HasAura(SPELL_DEEP_FREEZE))
        {
            player->RemoveAurasDueToSpell(SPELL_DEEP_FREEZE);
            damage *= DEEP_FREEZE_BOLT;
        }
        return damage;
    }

    // ---- Phoenix Wake ------------------------------------------------------------------------------------------

    bool HasPhoenixMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_PHOENIX_MODIFIER_FIRST, modifier);
    }

    // A direct Pyroblast hit leaves the Ember (one: a new Pyroblast moves it), holding the hit's damage.
    void PlaceEmber(Player* player, Unit* target, float pyroblast)
    {
        State& state = StateOf(player);
        if (state.EmberHost && state.EmberHost != target->GetGUID())
            if (Unit* old = ObjectAccessor::GetUnit(*player, state.EmberHost))
                old->RemoveAurasDueToSpell(SPELL_PHOENIX_EMBER, player->GetGUID());
        state.EmberHost = target->GetGUID();
        state.EmberPyro = pyroblast;
        state.LavaFlockOn.Clear();
        Lasting(player, target, SPELL_PHOENIX_EMBER, EMBER_MS);
        Trace(player, Acore::StringFormat("Pyroblast hit {} for {}: Ember placed (on it: {})", target->GetName(),
            pyroblast, target->HasAura(SPELL_PHOENIX_EMBER, player->GetGUID()) ? "yes" : "NO"));
    }

    // Lava Flock (Lava Burst) and Hot Pursuit (Scorch): a direct hit on the Ember's host.
    void PhoenixStrike(Player* player, Unit* enemy, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (enemy->GetGUID() != state.EmberHost || !enemy->HasAura(SPELL_PHOENIX_EMBER, player->GetGUID()))
            return;
        if (firstRank == SPELL_LAVA_BURST && HasPhoenixMarker(player, MOD_LAVA_FLOCK))
            state.LavaFlockOn = enemy->GetGUID();
        if (firstRank == SPELL_SCORCH && HasPhoenixMarker(player, MOD_HOT_PURSUIT))
            Renew(player, SPELL_HOT_PURSUIT);
    }

    // Crossing the Hero's Flame Shock target: an eruption of 20% of their spell power on up to 3 enemies within 6
    // yards of it (once a phoenix).
    void PhoenixErupt(Player* player, Flight& flight, Unit* enemy)
    {
        if (flight.Erupted || !enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID()))
            return;
        flight.Erupted = true;
        float burst = RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_PYROBLAST) * ERUPTION_POWER;
        for (Unit* other : EnemiesIn(player, Circle(enemy->GetPosition(), ERUPTION_RADIUS), ERUPTION_TARGETS))
            Strike(player, other, SPELL_PHOENIX_ERUPTION, burst);
    }

    // The Hero's Flamestrike out (any rank; nullptr none).
    DynamicObject* FlamestrikeArea(Player* player)
    {
        for (uint32 id = SPELL_FLAMESTRIKE; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (DynamicObject* area = player->GetDynObject(id))
                return area;
        return nullptr;
    }

    // A flight hit (Clinging Embers: 40% more of it over 6 sec).
    void FlightHit(Player* player, Unit* enemy, float amount)
    {
        Strike(player, enemy, SPELL_PHOENIX_FLIGHT, amount);
        if (HasPhoenixMarker(player, MOD_CLINGING_EMBERS) && enemy->IsAlive())
            AddDot(player, enemy, SPELL_CLINGING_EMBERS, amount * CLINGING_SHARE, CLINGING_MS);
    }

    // Phoenix Burn on an enemy the release's strike or impact hit: 30% of spell power over 6 sec, once an enemy a
    // release (a flock's birds share it).
    void PhoenixBurn(Player* player, Unit* enemy, uint32 release)
    {
        State& state = StateOf(player);
        if (state.BurnRelease != release)
        {
            state.BurnRelease = release;
            state.Burned.clear();
        }
        if (enemy->IsAlive() && state.Burned.insert(enemy->GetGUID()).second)
            AddDot(player, enemy, SPELL_PHOENIX_BURN,
                RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_PYROBLAST) * PHOENIX_BURN_POWER, PHOENIX_BURN_MS);
    }

    // No other enemy within 8 yards of the phoenix's host: the cleaving options' single-target half.
    bool PhoenixAlone(Player* player, Unit* host)
    {
        for (Unit* enemy : EnemiesAround(player, host, PHOENIX_ALONE_RADIUS))
            if (enemy != host)
                return false;
        return true;
    }

    // A phoenix reaches its host: its strike, 50% of the Pyroblast's damage (Sun Talon 35% more; on the Hero's
    // Flame Shock, Flamekeeper 35% more; alone, Wild Flight 30%, Blazing Path 25% and Wildfire Return 35% there),
    // and its impact on every other enemy within 8 yards (up to 4: 40%, Broadwing 50%; Wildfire Return 30% more
    // on the Hero's Flame Shock); each burns (Phoenix Burn).
    void PhoenixImpact(Player* player, Flight const& flight, Unit* host)
    {
        ObjectGuid me = player->GetGUID();
        bool shocked = host->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me);
        float bonus = HasPhoenixMarker(player, MOD_SUN_TALON) ? SUN_TALON : 1.0f;
        if (shocked && HasPhoenixMarker(player, MOD_FLAMEKEEPER))
            bonus *= FLAMEKEEPER;
        std::vector<Unit*> others;
        for (Unit* enemy : EnemiesAround(player, host, IMPACT_RADIUS))
            if (enemy != host && others.size() < IMPACT_TARGETS)
                others.push_back(enemy);
        if (others.empty())
        {
            if (HasPhoenixMarker(player, MOD_WILD_FLIGHT))
                bonus *= WILD_FLIGHT_ALONE;
            if (HasPhoenixMarker(player, MOD_BLAZING_PATH))
                bonus *= BLAZING_ALONE;
            if (shocked && HasPhoenixMarker(player, MOD_WILDFIRE_RETURN))
                bonus *= WILDFIRE_RETURN_ALONE;
        }
        FlightHit(player, host, flight.Pyro * PHOENIX_HOST * flight.Share * flight.Bonus * bonus);
        PhoenixBurn(player, host, flight.Release);
        bool wildfire = HasPhoenixMarker(player, MOD_WILDFIRE_RETURN);
        for (Unit* enemy : others)
        {
            float impact = flight.Impact * flight.Share * flight.Bonus;
            if (wildfire && enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
                impact *= WILDFIRE_IMPACT;
            FlightHit(player, enemy, impact);
            PhoenixBurn(player, enemy, flight.Release);
        }
    }

    // Fire Blast on the Ember's host calls the phoenix: it dives from high above the Hero onto the host at 20 yards
    // a second (Homeward Flame: 40), burning up to 4 enemies under its path for 25% of the Pyroblast's damage
    // (Broadwing: 35%, a wider path), then strikes the host (PhoenixImpact). Ashen Flock: 3 birds of 40% each; Lava
    // Flock one more of 60%; Hot Pursuit all their hits 30% more. Then Death Spiral circles the host 2 sec and
    // strikes it again; Wild Flight swoops through up to 2 enemies within 10 yards of it (FlightTick).
    void ReleasePhoenix(Player* player, Unit* host, float pyroblast)
    {
        State& state = StateOf(player);
        uint32 release = ++state.Releases;
        bool flock = HasPhoenixMarker(player, MOD_ASHEN_FLOCK);
        bool broad = HasPhoenixMarker(player, MOD_BROADWING);
        if (HasPhoenixMarker(player, MOD_SCORCHED_EARTH))
        {
            state.ScorchTick = pyroblast * SCORCH_SHARE;
            state.ScorchMap = player->GetMapId();
        }
        float pursuit = 1.0f;
        if (player->HasAura(SPELL_HOT_PURSUIT))
        {
            player->RemoveAurasDueToSpell(SPELL_HOT_PURSUIT);
            pursuit = HOT_PURSUIT;
        }
        // Lava Flock: a Lava Burst hit this Ember's host, one bird more for 60%.
        bool lava = HasPhoenixMarker(player, MOD_LAVA_FLOCK) && state.LavaFlockOn == host->GetGUID();
        state.LavaFlockOn.Clear();
        uint32 birds = flock ? FLOCK_BIRDS : 1;
        uint32 total = birds + (lava ? 1 : 0);
        float facing = player->GetAngle(host);
        uint32 now = Now();
        for (uint32 i = 0; i < total; ++i)
        {
            bool extra = i >= birds;
            float side = extra ? FLOCK_SPREAD * float(birds > 1 ? 2 : 1)
                : birds > 1 ? (float(i) - 1.0f) * FLOCK_SPREAD : 0.0f;
            Position at = Toward(player->GetPosition(), facing + float(M_PI) / 2.0f, side);
            at = Toward(at, facing + float(M_PI), PHOENIX_BEHIND);
            at.m_positionZ = player->GetPositionZ() + PHOENIX_DROP;
            at.SetOrientation(facing);
            TempSummon* bird = SummonFlier(player, NPC_RUNE_PHOENIX, at, PHOENIX_MAX_MS, SPELL_PHOENIX_FORM);
            Trace(player, bird ? Acore::StringFormat("phoenix summoned {:.1f} yards from you, its look {}",
                player->GetExactDist(bird), bird->HasAura(SPELL_PHOENIX_FORM) ? "on" : "MISSING")
                : std::string("phoenix: the summon FAILED"));
            if (!bird)
                continue;
            if (flock || extra)
                bird->SetObjectScale(bird->GetObjectScale() * FLOCK_SCALE);
            Flight flight;
            flight.Bird = bird->GetGUID();
            flight.Host = host->GetGUID();
            flight.Release = release;
            flight.Share = extra ? LAVA_FLOCK_SHARE : flock ? FLOCK_SHARE : 1.0f;
            flight.Pyro = pyroblast;
            flight.Cross = pyroblast * (broad ? BROADWING_CROSS : PHOENIX_CROSS);
            flight.Impact = pyroblast * (broad ? BROADWING_IMPACT : IMPACT_SHARE);
            flight.Bonus = pursuit;
            flight.HalfWidth = broad ? BROADWING_HALF_WIDTH : PHOENIX_HALF_WIDTH;
            flight.Speed = HasPhoenixMarker(player, MOD_HOMEWARD_FLAME) ? HOMEWARD_SPEED : PHOENIX_SPEED;
            flight.Born = now;
            flight.Last = at;
            flight.LastTrail = at;
            state.Flights.push_back(flight);
        }
    }

    // A phoenix's flight over. Ashen Flock: each bird, the next Pyroblast 5% faster (up to 15%, 6 sec). Once a
    // release (a flock's birds share it): Homeward Flame, Fire Blast 2 sec closer; Rebirth, a burst of 30% of the
    // Pyroblast's damage to up to 5 enemies within 6 yards of where it ends; Wildfire Return, the Hero's Flame
    // Shock on its host spread to up to 4 enemies within 8 yards of it; Phoenix Nest, a nest of fire there.
    void PhoenixLands(Player* player, Flight const& flight, Position const& at)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (HasPhoenixMarker(player, MOD_ASHEN_FLOCK))
        {
            if (Aura* flock = player->GetAura(SPELL_ASHEN_FLOCK))
            {
                flock->ModStackAmount(1);
                flock->RefreshDuration();
            }
            else
                player->AddAura(SPELL_ASHEN_FLOCK, player);
        }
        if (state.ArrivedRelease == flight.Release)
            return;
        state.ArrivedRelease = flight.Release;
        Unit* host = ObjectAccessor::GetUnit(*player, flight.Host);
        if (HasPhoenixMarker(player, MOD_WILDFIRE_RETURN) && host)
            if (Aura* shock = host->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me); shock && shock->GetDuration() > 0)
            {
                std::size_t spread = 0;
                for (Unit* enemy : EnemiesAround(player, host, WILDFIRE_RADIUS))
                {
                    if (spread >= WILDFIRE_TARGETS)
                        break;
                    if (enemy == host || enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
                        continue;
                    if (Aura* copy = player->AddAura(shock->GetId(), enemy))
                    {
                        copy->SetMaxDuration(shock->GetDuration());
                        copy->SetDuration(shock->GetDuration());
                    }
                    ++spread;
                }
            }
        if (HasPhoenixMarker(player, MOD_HOMEWARD_FLAME))
            if (uint32 rank = KnownRank(player, SPELL_FIRE_BLAST); rank && player->GetSpellCooldownDelay(rank))
                player->ModifySpellCooldown(rank, -int32(std::min<uint32>(HOMEWARD_MS,
                    player->GetSpellCooldownDelay(rank))));
        if (HasPhoenixMarker(player, MOD_PHOENIX_NEST))
        {
            float z = at.GetPositionZ();
            player->UpdateGroundPositionZ(at.GetPositionX(), at.GetPositionY(), z);
            state.NestAt.Relocate(at.GetPositionX(), at.GetPositionY(), z);
            state.NestMap = player->GetMapId();
            state.NestUntil = Now() + NEST_MS;
            state.NestTimer = 0;
            state.NestTick = flight.Pyro * NEST_SHARE;
            PlaceDecals(player, SPELL_PHOENIX_NEST, { state.NestAt });
        }
        if (!HasPhoenixMarker(player, MOD_REBIRTH))
            return;
        std::vector<Unit*> enemies = EnemiesIn(player, Circle(at, REBIRTH_RADIUS), REBIRTH_TARGETS);
        if (!enemies.empty())
            enemies.front()->CastSpell(enemies.front(), SPELL_REBIRTH_LOOK, true);
        for (Unit* enemy : enemies)
            Strike(player, enemy, SPELL_REBIRTH, flight.Pyro * REBIRTH_SHARE);
    }

    // Phoenix Nest's ticks: 6% of the Pyroblast's damage each second to up to 5 enemies in it, for 6 sec.
    void NestTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (!state.NestUntil)
            return;
        if (Now() >= state.NestUntil || state.NestMap != player->GetMapId())
        {
            state.NestUntil = 0;
            player->RemoveDynObject(SPELL_PHOENIX_NEST);
            return;
        }
        state.NestTimer += diff;
        if (state.NestTimer < NEST_TICK_MS)
            return;
        state.NestTimer -= NEST_TICK_MS;
        for (Unit* enemy : EnemiesIn(player, Circle(state.NestAt, NEST_RADIUS), NEST_TARGETS))
            Strike(player, enemy, SPELL_PHOENIX_NEST_TICK, state.NestTick);
    }

    // Scorched Earth's trail: a tick a second (12% of the Pyroblast's damage) to up to 5 enemies on it, once
    // however many patches they stand on.
    void ScorchTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        uint32 now = Now();
        state.Scorch.erase(std::remove_if(state.Scorch.begin(), state.Scorch.end(),
            [now](std::pair<Position, uint32> const& patch) { return now - patch.second >= SCORCH_MS; }),
            state.Scorch.end());
        if (state.Scorch.empty() || player->GetMapId() != state.ScorchMap)
        {
            state.Scorch.clear();
            state.ScorchTimer = 0;
            return;
        }
        state.ScorchTimer += diff;
        if (state.ScorchTimer < SCORCH_TICK_MS)
            return;
        state.ScorchTimer = 0;
        std::size_t burnt = 0;
        for (Unit* enemy : EnemiesAround(player, player, SCORCH_REACH))
        {
            if (burnt >= SCORCH_TARGETS)
                break;
            float reach = SCORCH_HALF_WIDTH + enemy->GetCombatReach() * 0.5f;
            if (std::any_of(state.Scorch.begin(), state.Scorch.end(), [enemy, reach](auto const& patch)
                {
                    return enemy->GetExactDist2d(&patch.first) <= reach;
                }))
            {
                Strike(player, enemy, SPELL_SCORCHED_EARTH_TICK, state.ScorchTick);
                ++burnt;
            }
        }
    }

    // The phoenixes in flight: each burns what it passes over since the last update; dives onto its host (its
    // course renewed every 0.3 sec: the host moves) and strikes it; then circles it, then visits; then its flight
    // ends where it is.
    void FlightTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        uint32 now = Now();
        bool scorch = HasPhoenixMarker(player, MOD_SCORCHED_EARTH);
        for (auto itr = state.Flights.begin(); itr != state.Flights.end();)
        {
            Flight& flight = *itr;
            Creature* bird = ObjectAccessor::GetCreature(*player, flight.Bird);
            if (!bird || !bird->IsAlive() || !player->IsAlive() || !bird->IsInMap(player)
                || now - flight.Born >= PHOENIX_MAX_MS)
            {
                Trace(player, !bird ? "phoenix gone (not found)" : now - flight.Born >= PHOENIX_MAX_MS
                    ? "phoenix gone (its 8 sec are up)" : "phoenix gone (dead, or another map)");
                Dismiss(player, flight.Bird);
                itr = state.Flights.erase(itr);
                continue;
            }
            Position here = bird->GetPosition();
            Shape path;
            path.From = flight.Last;
            path.To = here;
            path.HalfWidth = flight.HalfWidth;
            for (Unit* enemy : EnemiesIn(player, path, CROSS_TARGETS + 2))
                if (enemy->GetGUID() != flight.Host && flight.Crossed < CROSS_TARGETS
                    && flight.Hit.insert(enemy->GetGUID()).second)
                {
                    FlightHit(player, enemy, flight.Cross * flight.Share * flight.Bonus);
                    PhoenixErupt(player, flight, enemy);
                    ++flight.Crossed;
                }
            if (!flight.Blazed && HasPhoenixMarker(player, MOD_BLAZING_PATH))
                if (DynamicObject* area = FlamestrikeArea(player);
                    area && area->GetExactDist2d(&here) <= area->GetRadius())
                {
                    flight.Blazed = true;
                    float blaze = RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_PYROBLAST) * BLAZING_PATH_POWER
                        * flight.Share;
                    for (Unit* enemy : EnemiesIn(player, Circle(area->GetPosition(), area->GetRadius()),
                        BLAZING_PATH_TARGETS))
                        Strike(player, enemy, SPELL_BLAZING_PATH, blaze);
                }
            if (scorch && here.GetExactDist2d(&flight.LastTrail) >= SCORCH_SPACING)
            {
                float z = here.GetPositionZ();
                player->UpdateGroundPositionZ(here.GetPositionX(), here.GetPositionY(), z);
                Position ground(here.GetPositionX(), here.GetPositionY(), z);
                state.Scorch.emplace_back(ground, now);
                player->CastSpell(ground.GetPositionX(), ground.GetPositionY(), z, SPELL_SCORCHED_EARTH, true);
                flight.LastTrail = here;
            }
            flight.Last = here;
            Unit* host = ObjectAccessor::GetUnit(*player, flight.Host);
            Unit* to = nullptr;
            if (!flight.Struck)
            {
                if (!Valid(player, host))
                {
                    PhoenixLands(player, flight, here);
                    Dismiss(player, flight.Bird);
                    itr = state.Flights.erase(itr);
                    continue;
                }
                if (bird->GetExactDist(host) <= STRIKE_REACH)
                {
                    Trace(player, Acore::StringFormat("phoenix struck {}", host->GetName()));
                    flight.Struck = true;
                    flight.Repath = 0;
                    flight.Hit.insert(host->GetGUID());
                    PhoenixImpact(player, flight, host);
                    if (HasPhoenixMarker(player, MOD_DEATH_SPIRAL))
                    {
                        flight.SpiralUntil = now + SPIRAL_MS;
                        bird->GetMotionMaster()->MoveCirclePath(host->GetPositionX(), host->GetPositionY(),
                            host->GetPositionZ() + PHOENIX_HEIGHT, SPIRAL_RADIUS, true, 8, FORCED_MOVEMENT_NONE,
                            flight.Speed);
                    }
                    else if (HasPhoenixMarker(player, MOD_WILD_FLIGHT))
                        for (Unit* enemy : EnemiesAround(player, host, WILD_FLIGHT_RANGE))
                            if (enemy != host && flight.Visits.size() < WILD_FLIGHT_VISITS)
                                flight.Visits.push_back(enemy->GetGUID());
                    ++itr;
                    continue;
                }
                to = host;
            }
            else if (flight.SpiralUntil)
            {
                if (now < flight.SpiralUntil)
                {
                    ++itr;
                    continue;
                }
                flight.SpiralUntil = 0;
                if (Valid(player, host))
                    FlightHit(player, host, flight.Pyro * SPIRAL_SHARE * flight.Share * flight.Bonus);
            }
            else if (!flight.Visits.empty())
            {
                Unit* next = ObjectAccessor::GetUnit(*player, flight.Visits.front());
                if (!Valid(player, next))
                {
                    flight.Visits.erase(flight.Visits.begin());
                    flight.Repath = 0;
                    ++itr;
                    continue;
                }
                if (bird->GetExactDist2d(next) <= VISIT_REACH)
                {
                    if (flight.Hit.insert(next->GetGUID()).second)
                    {
                        FlightHit(player, next, flight.Pyro * WILD_FLIGHT_SHARE * flight.Share * flight.Bonus);
                        PhoenixErupt(player, flight, next);
                    }
                    flight.Visits.erase(flight.Visits.begin());
                    flight.Repath = 0;
                    ++itr;
                    continue;
                }
                to = next;
            }
            if (!to)
            {
                PhoenixLands(player, flight, here);
                Dismiss(player, flight.Bird);
                itr = state.Flights.erase(itr);
                continue;
            }
            if (flight.Repath <= diff)
            {
                Position goal = to->GetPosition();
                goal.m_positionZ += PHOENIX_HEIGHT;
                bird->GetMotionMaster()->MovePoint(0, goal, FORCED_MOVEMENT_NONE, flight.Speed, false);
                flight.Repath = REPATH_MS;
            }
            else
                flight.Repath -= diff;
            ++itr;
        }
        ScorchTick(player, diff);
        NestTick(player, diff);
    }

    void DismissPhoenixes(Player* player)
    {
        State& state = StateOf(player);
        for (Flight const& flight : state.Flights)
            Dismiss(player, flight.Bird);
        state.Flights.clear();
        state.Scorch.clear();
        player->RemoveDynObject(SPELL_SCORCHED_EARTH);
        state.NestUntil = 0;
        player->RemoveDynObject(SPELL_PHOENIX_NEST);
        if (state.EmberHost)
            if (Unit* host = ObjectAccessor::GetUnit(*player, state.EmberHost))
                host->RemoveAurasDueToSpell(SPELL_PHOENIX_EMBER, player->GetGUID());
        state.EmberHost.Clear();
    }

    // ---- Astral Horizon ----------------------------------------------------------------------------------------

    bool HasHorizonMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_HORIZON_MODIFIER_FIRST, modifier);
    }

    // Where the Orb's bolts fly from: the Orb, or (Satellite) the Hero it circles; nullptr: none out.
    Unit* OrbSource(Player* player)
    {
        State& state = StateOf(player);
        if (state.OrbSatellite)
            return player;
        Creature* orb = state.Orb ? ObjectAccessor::GetCreature(*player, state.Orb) : nullptr;
        return orb && orb->IsAlive() && orb->IsInMap(player) ? orb : nullptr;
    }

    void DismissOrb(Player* player)
    {
        State& state = StateOf(player);
        Dismiss(player, state.Orb);
        state.Orb.Clear();
        state.OrbSatellite = false;
        player->RemoveAurasDueToSpell(SPELL_ORB_SATELLITE);
    }

    // A hit of the Orb's (cast by the Orb, the Hero's) at an enemy.
    void OrbCast(Player* player, Unit* orb, Unit* enemy, uint32 spellId, float amount)
    {
        int32 points = std::max<int32>(1, int32(amount));
        orb->CastCustomSpell(enemy, spellId, &points, nullptr, nullptr, true, nullptr, nullptr, player->GetGUID());
    }

    // The Orb's bolt (or lance, or a share of bolts) at an enemy: Event Horizon 20% more within 5 yards of it,
    // Starward Satellite 30% more on the Hero's Moonfire target, Astral Focus 20% more on its victim. Returns the
    // hit before Astral Focus (what its burst takes its share of).
    float OrbStrike(Player* player, Unit* orb, Unit* enemy, float share, uint32 spellId)
    {
        State& state = StateOf(player);
        float amount = state.OrbBolt * share;
        if (HasHorizonMarker(player, MOD_EVENT_HORIZON) && orb->GetExactDist2d(enemy) <= EVENT_RADIUS)
            amount *= EVENT_HORIZON;
        if (HasHorizonMarker(player, MOD_STARWARD_SATELLITE)
            && enemy->GetAuraOfRankedSpell(SPELL_MOONFIRE, player->GetGUID()))
            amount *= STARWARD;
        float before = amount;
        if (HasHorizonMarker(player, MOD_ASTRAL_FOCUS) && enemy->GetGUID() == state.OrbVictim)
            amount *= ASTRAL_FOCUS;
        OrbCast(player, orb, enemy, spellId, amount);
        return before;
    }

    // A bolt's burst as it hits: every other enemy within 6 yards of its target (up to 4) takes 60% of it (its own
    // spell: none of the bolt's bonuses twice). Starward Satellite: the Hero's Moonfire on the target spread to
    // them (as long as it has left; a shorter one there renewed).
    void OrbBurst(Player* player, Unit* orb, Unit* target, float bolt)
    {
        ObjectGuid me = player->GetGUID();
        Aura* moonfire = HasHorizonMarker(player, MOD_STARWARD_SATELLITE)
            ? target->GetAuraOfRankedSpell(SPELL_MOONFIRE, me) : nullptr;
        std::size_t count = BURST_TARGETS;
        for (Unit* enemy : EnemiesAround(player, target, BURST_RADIUS))
        {
            if (enemy == target)
                continue;
            if (!count)
                break;
            --count;
            OrbCast(player, orb, enemy, SPELL_ORB_BURST, bolt * BURST_SHARE);
            if (!moonfire || !enemy->IsAlive() || moonfire->GetDuration() <= 0)
                continue;
            Aura* copy = enemy->GetAura(moonfire->GetId(), me);
            if (!copy)
                copy = player->AddAura(moonfire->GetId(), enemy);
            if (copy && copy->GetDuration() < moonfire->GetDuration())
            {
                copy->SetMaxDuration(moonfire->GetDuration());
                copy->SetDuration(moonfire->GetDuration());
            }
        }
    }

    // A bolt at the target that bursts about it.
    void OrbFire(Player* player, Unit* orb, Unit* target, float share, uint32 spellId)
    {
        OrbBurst(player, orb, target, OrbStrike(player, orb, target, share, spellId));
    }

    // The Orb's victim, while it is out (nullptr: none, or another enemy).
    Unit* OrbVictimHit(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        return OrbSource(player) && enemy->GetGUID() == state.OrbVictim ? OrbSource(player) : nullptr;
    }

    // Arcane Blast on the Orb's victim: its next bolt 35% more; Unstable Orb a charge (5 at most).
    void HorizonBlast(Player* player, Unit* enemy)
    {
        if (!OrbVictimHit(player, enemy))
            return;
        State& state = StateOf(player);
        state.OrbEmpower = BLAST_EMPOWER;
        if (HasHorizonMarker(player, MOD_UNSTABLE_ORB) && state.OrbCharges < UNSTABLE_MOST)
            ++state.OrbCharges;
    }

    // Orbital Lightning (Lightning Bolt: 3 bolts' worth, bursting, 4 sec apart) and Distant Spark (Fire Blast: the
    // Orb flares, 2 bolts' worth to every enemy within 8 yards of it, 8 sec apart) on the Orb's victim.
    void HorizonStrike(Player* player, Unit* enemy, uint32 firstRank)
    {
        Unit* orb = OrbVictimHit(player, enemy);
        if (!orb)
            return;
        State& state = StateOf(player);
        if (firstRank == SPELL_LIGHTNING_BOLT && HasHorizonMarker(player, MOD_ORBITAL_LIGHTNING)
            && Ready(state.OrbLightningAt, ORBITAL_LIGHTNING_EVERY_MS))
        {
            state.OrbLightningAt = Now();
            OrbFire(player, orb, enemy, ORBITAL_BOLTS, SPELL_ORBITAL_LIGHTNING);
        }
        if (firstRank == SPELL_FIRE_BLAST && HasHorizonMarker(player, MOD_DISTANT_SPARK)
            && Ready(state.SparkAt, SPARK_EVERY_MS))
        {
            state.SparkAt = Now();
            for (Unit* each : EnemiesAround(player, orb, SPARK_RADIUS))
                OrbStrike(player, orb, each, SPARK_BOLTS, SPELL_DISTANT_SPARK);
        }
    }

    // Arcane Resonance: an Arcane Missile of the Hero's on the Orb's victim, a bolt from the Orb (5 a channel).
    void HorizonMissile(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        if (!HasHorizonMarker(player, MOD_ARCANE_RESONANCE) || state.ResonanceBolts >= RESONANCE_MOST)
            return;
        if (Unit* orb = OrbVictimHit(player, enemy))
        {
            ++state.ResonanceBolts;
            OrbFire(player, orb, enemy, 1.0f, SPELL_ORB_BOLT);
        }
    }

    // Arcane Explosion within 8 yards of the Orb: Unstable Orb a charge (2 sec apart); a bolt's worth to up to 5
    // enemies within 8 yards of it (4 sec apart).
    void HorizonExplosion(Player* player)
    {
        State& state = StateOf(player);
        Unit* orb = OrbSource(player);
        if (!orb || (orb != player && !player->IsWithinDist(orb, ORB_PULSE_RANGE)))
            return;
        if (HasHorizonMarker(player, MOD_UNSTABLE_ORB) && state.OrbCharges < UNSTABLE_MOST
            && Ready(state.UnstableAt, UNSTABLE_EVERY_MS))
        {
            state.UnstableAt = Now();
            ++state.OrbCharges;
        }
        if (!Ready(state.OrbPulseAt, ORB_PULSE_EVERY_MS))
            return;
        state.OrbPulseAt = Now();
        std::size_t count = ORB_PULSE_TARGETS;
        for (Unit* enemy : EnemiesAround(player, orb, ORB_PULSE_RANGE))
            if (count)
            {
                OrbStrike(player, orb, enemy, 1.0f, SPELL_ORB_PULSE);
                --count;
            }
    }

    // The Orb's course to a point, its height kept over the ground there.
    void OrbFly(Player* player, Creature* orb, Position to, float speed)
    {
        float z = to.GetPositionZ();
        player->UpdateGroundPositionZ(to.GetPositionX(), to.GetPositionY(), z);
        to.m_positionZ = z + ORB_HEIGHT;
        orb->GetMotionMaster()->MovePoint(0, to, FORCED_MOVEMENT_NONE, speed, false);
    }

    // Arcane Barrage sets the Orb loose (at most once every 12 sec; a new one replaces it, no ending): 6 sec, a bolt
    // a second for 20% of the Barrage's damage; one at its victim as it goes. Its course: on through its victim, 20
    // yards a second until it first reaches an enemy, then 1.5; Event Horizon, to the victim's place and there it
    // stays. Satellite: no creature; the Hero wears it, circling them (its aura's look, drawn by the client), and
    // its bolts fly from them.
    void LaunchOrb(Player* player, Unit* victim, float barrage)
    {
        State& state = StateOf(player);
        uint32 now = Now();
        if (now < state.OrbReadyAt || barrage <= 0.0f)
            return;
        state.OrbReadyAt = now + ORB_COOLDOWN_MS;
        DismissOrb(player);
        state.OrbVictim = victim->GetGUID();
        state.OrbUntil = now + ORB_MS;
        state.OrbTimer = 0;
        state.OrbBolt = barrage * ORB_BOLT_SHARE;
        state.OrbCrossed.clear();
        state.OrbEmpower = 1.0f;
        state.OrbBinary = false;
        state.OrbCharges = 0;
        if (HasHorizonMarker(player, MOD_SATELLITE))
        {
            state.OrbSatellite = true;
            state.OrbUntil = now + SATELLITE_MS;
            if (Aura* aura = player->AddAura(SPELL_ORB_SATELLITE, player))
            {
                aura->SetMaxDuration(int32(SATELLITE_MS));
                aura->SetDuration(int32(SATELLITE_MS));
            }
            OrbStrike(player, player, victim, ORB_LAUNCH_SHARE, SPELL_ORB_LAUNCH);
            return;
        }
        float angle = player->GetAngle(victim);
        Position at = Toward(player->GetPosition(), angle, ORB_START);
        at.m_positionZ = player->GetPositionZ() + ORB_HEIGHT;
        at.SetOrientation(angle);
        TempSummon* orb = SummonFlier(player, NPC_RUNE_ARCANE_ORB, at, ORB_MS + BINARY_MS + ORB_LINGER_MS,
            SPELL_ORB_FORM);
        if (!orb)
            return;
        state.Orb = orb->GetGUID();
        OrbStrike(player, orb, victim, ORB_LAUNCH_SHARE, SPELL_ORB_LAUNCH);
        state.OrbLast = at;
        state.OrbHeading = angle;
        state.OrbSlowed = false;
        Position to = HasHorizonMarker(player, MOD_EVENT_HORIZON) ? victim->GetPosition()
            : Toward(at, angle, ORB_FAST * float(ORB_MS) / 1000.0f);
        OrbFly(player, orb, to, ORB_FAST);
    }

    // No other enemy within 8 yards of the target: the cleaving options' single-target half.
    bool HorizonAlone(Player* player, Unit* target)
    {
        for (Unit* enemy : EnemiesAround(player, target, HORIZON_ALONE_RADIUS))
            if (enemy != target)
                return false;
        return true;
    }

    // A bolt a second at its victim within 10 yards of the Orb (Satellite: 40 of the Hero), else the nearest enemy
    // there, bursting. Prismatic Lance: a lance through up to 3 enemies behind its target, 80% each (alone 15%
    // more). Constellation: 2 more enemies in range for 50% (alone its target again for 35%). Binary Star's
    // smaller Orb: its bolt alone.
    void OrbVolley(Player* player, Unit* orb)
    {
        State& state = StateOf(player);
        float range = HasHorizonMarker(player, MOD_SATELLITE) ? SATELLITE_RANGE : ORB_RANGE;
        std::vector<Unit*> near = EnemiesAround(player, orb, range);
        Unit* victim = ObjectAccessor::GetUnit(*player, state.OrbVictim);
        Unit* target = std::find(near.begin(), near.end(), victim) != near.end() ? victim
            : near.empty() ? nullptr : near.front();
        if (!target)
            return;
        // Arcane Blast's empowering (35% more), spent on this bolt.
        float first = state.OrbEmpower;
        state.OrbEmpower = 1.0f;
        if (state.OrbBinary)
        {
            OrbFire(player, orb, target, first, SPELL_ORB_BOLT);
            return;
        }
        if (HasHorizonMarker(player, MOD_PRISMATIC_LANCE))
        {
            OrbFire(player, orb, target, first * (HorizonAlone(player, target) ? LANCE_ALONE : 1.0f),
                SPELL_PRISMATIC_LANCE);
            Shape line;
            line.From = target->GetPosition();
            line.To = Toward(line.From, orb->GetAngle(target), LANCE_REACH);
            line.HalfWidth = LANCE_HALF_WIDTH;
            std::size_t count = LANCE_TARGETS;
            for (Unit* enemy : EnemiesIn(player, line, LANCE_TARGETS + 1))
                if (enemy != target && count)
                {
                    OrbStrike(player, orb, enemy, LANCE_SHARE, SPELL_PRISMATIC_LANCE);
                    --count;
                }
        }
        else
            OrbFire(player, orb, target, first, SPELL_ORB_BOLT);
        if (!HasHorizonMarker(player, MOD_CONSTELLATION) || !target->IsAlive())
            return;
        std::size_t count = CONSTELLATION_TARGETS;
        for (Unit* enemy : near)
            if (enemy != target && count)
            {
                OrbStrike(player, orb, enemy, CONSTELLATION_SHARE, SPELL_ORB_BOLT);
                --count;
            }
        if (count == CONSTELLATION_TARGETS)
            OrbStrike(player, orb, target, CONSTELLATION_ALONE, SPELL_ORB_BOLT);
    }

    // The Orb's natural end; false: it lives on (Binary Star's smaller Orb, 4 more bolts at 85%). Supernova: 4.5
    // bolts' damage to up to 5 enemies within 8 yards; Dying Light: 3 bolts at the Hero's target (else its victim),
    // 1.3 bolts each, bursting; Astral Remnant: a field of 6 yards for 6 sec, 80% of a bolt every second to up to 5
    // enemies; Unstable Orb: 1.5 bolts a charge to up to 5 enemies within 8 yards.
    bool OrbEnding(Player* player, Unit* orb)
    {
        State& state = StateOf(player);
        Position at = orb->GetPosition();
        if (HasHorizonMarker(player, MOD_BINARY_STAR) && !state.OrbBinary)
        {
            state.OrbBinary = true;
            state.OrbUntil = Now() + BINARY_MS;
            state.OrbBolt *= BINARY_SHARE;
            if (Creature* creature = orb->ToCreature())
                creature->SetObjectScale(creature->GetObjectScale() * BINARY_SCALE);
            else if (Aura* satellite = player->GetAura(SPELL_ORB_SATELLITE))
            {
                satellite->SetMaxDuration(satellite->GetMaxDuration() + int32(BINARY_MS));
                satellite->SetDuration(satellite->GetDuration() + int32(BINARY_MS));
            }
            return false;
        }
        if (HasHorizonMarker(player, MOD_SUPERNOVA))
        {
            orb->CastSpell(orb, SPELL_SUPERNOVA_LOOK, true);
            for (Unit* enemy : EnemiesIn(player, Circle(at, SUPERNOVA_RADIUS), SUPERNOVA_TARGETS))
                OrbStrike(player, orb, enemy, SUPERNOVA_BOLTS, SPELL_SUPERNOVA);
        }
        if (HasHorizonMarker(player, MOD_UNSTABLE_ORB) && state.OrbCharges)
        {
            orb->CastSpell(orb, SPELL_SUPERNOVA_LOOK, true);
            for (Unit* enemy : EnemiesIn(player, Circle(at, UNSTABLE_RADIUS), UNSTABLE_TARGETS))
                OrbStrike(player, orb, enemy, UNSTABLE_SHARE * float(state.OrbCharges), SPELL_UNSTABLE_ORB);
            state.OrbCharges = 0;
        }
        if (HasHorizonMarker(player, MOD_DYING_LIGHT))
        {
            Unit* target = player->GetSelectedUnit();
            if (!Valid(player, target))
                target = ObjectAccessor::GetUnit(*player, state.OrbVictim);
            if (Valid(player, target))
            {
                ObjectGuid orbGuid = orb->GetGUID(), targetGuid = target->GetGUID();
                for (uint32 i = 0; i < DYING_BOLTS; ++i)
                    player->m_Events.AddEventAtOffset([player, orbGuid, targetGuid]()
                    {
                        Unit* from = ObjectAccessor::GetUnit(*player, orbGuid);
                        Unit* to = ObjectAccessor::GetUnit(*player, targetGuid);
                        if (player->IsInWorld() && from && Valid(player, to))
                            OrbFire(player, from, to, DYING_SHARE, SPELL_ORB_BOLT);
                    }, Milliseconds(i * DYING_SPACING_MS));
            }
        }
        if (HasHorizonMarker(player, MOD_ASTRAL_REMNANT))
        {
            float z = at.GetPositionZ();
            player->UpdateGroundPositionZ(at.GetPositionX(), at.GetPositionY(), z);
            at.m_positionZ = z;
            state.RemnantAt = at;
            state.RemnantMap = player->GetMapId();
            state.RemnantUntil = Now() + REMNANT_MS;
            state.RemnantTimer = 0;
            state.RemnantTick = state.OrbBolt * REMNANT_SHARE;
            PlaceDecals(player, SPELL_ASTRAL_REMNANT, { at });
        }
        return true;
    }

    void RemnantTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (!state.RemnantUntil)
            return;
        if (Now() >= state.RemnantUntil || player->GetMapId() != state.RemnantMap)
        {
            state.RemnantUntil = 0;
            player->RemoveDynObject(SPELL_ASTRAL_REMNANT);
            return;
        }
        state.RemnantTimer += diff;
        if (state.RemnantTimer < REMNANT_TICK_MS)
            return;
        state.RemnantTimer = 0;
        for (Unit* enemy : EnemiesIn(player, Circle(state.RemnantAt, REMNANT_RADIUS), REMNANT_TARGETS))
            Strike(player, enemy, SPELL_ASTRAL_REMNANT_TICK, state.RemnantTick);
    }

    // The Orb out: Wandering Star burns each enemy it passes through once (2 bolts' damage, up to 5); a bolt a
    // second; its natural end after 6 sec (it lingers a moment for Dying Light's bolts).
    void OrbTick(Player* player, uint32 diff)
    {
        RemnantTick(player, diff);
        State& state = StateOf(player);
        if (!state.Orb && !state.OrbSatellite)
            return;
        Unit* orb = OrbSource(player);
        if (!orb || !player->IsAlive())
        {
            DismissOrb(player);
            return;
        }
        Position here = orb->GetPosition();
        // Reaching its first enemy (Event Horizon: its place), it slows to a drift (Event Horizon: it stays).
        if (Creature* creature = orb->ToCreature(); creature && !state.OrbSlowed)
        {
            bool horizon = HasHorizonMarker(player, MOD_EVENT_HORIZON);
            Unit* victim = ObjectAccessor::GetUnit(*player, state.OrbVictim);
            bool reached = !EnemiesAround(player, creature, ORB_CONTACT).empty()
                || (horizon && victim && creature->GetExactDist2d(victim) <= ORB_CONTACT);
            if (reached)
            {
                state.OrbSlowed = true;
                if (horizon)
                    creature->GetMotionMaster()->Clear();
                else
                {
                    float left = float(state.OrbUntil - std::min(state.OrbUntil, Now())) / 1000.0f;
                    OrbFly(player, creature, Toward(here, state.OrbHeading, std::max(1.0f, ORB_SLOW * left)),
                        ORB_SLOW);
                }
            }
        }
        if (!state.OrbSatellite && HasHorizonMarker(player, MOD_WANDERING_STAR))
        {
            Shape path;
            path.From = state.OrbLast;
            path.To = here;
            path.HalfWidth = WANDERING_HALF_WIDTH;
            for (Unit* enemy : EnemiesIn(player, path, WANDERING_TARGETS))
                if (state.OrbCrossed.size() < WANDERING_TARGETS && state.OrbCrossed.insert(enemy->GetGUID()).second)
                    OrbStrike(player, orb, enemy, WANDERING_SHARE, SPELL_WANDERING_STAR);
        }
        state.OrbLast = here;
        state.OrbTimer += diff;
        if (state.OrbTimer >= ORB_BOLT_MS)
        {
            state.OrbTimer -= ORB_BOLT_MS;
            OrbVolley(player, orb);
        }
        if (Now() < state.OrbUntil || !OrbEnding(player, orb))
            return;
        if (Creature* creature = orb->ToCreature())
        {
            creature->GetMotionMaster()->Clear();
            creature->DespawnOrUnsummon(Milliseconds(ORB_LINGER_MS));
            state.Orb.Clear();
        }
        else
            DismissOrb(player);
    }

    // ---- Guiding Light -----------------------------------------------------------------------------------------

    bool HasGuidingMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_GUIDING_MODIFIER_FIRST, modifier);
    }

    // A Prayer of Mending heal of the Hero's on the ally (their rank's, their healing power and bonuses).
    float PrayerHeal(Player* player, Unit* ally)
    {
        uint32 rank = KnownRank(player, SPELL_PRAYER_OF_MENDING);
        SpellInfo const* prayer = sSpellMgr->GetSpellInfo(rank ? rank : SPELL_PRAYER_OF_MENDING);
        SpellInfo const* heal = sSpellMgr->GetSpellInfo(SPELL_PRAYER_OF_MENDING_HEAL);
        if (!prayer || !heal)
            return 0.0f;
        int32 base = std::max(0, prayer->Effects[EFFECT_0].CalcValue(player));
        return float(player->SpellHealingBonusDone(ally, heal, uint32(base), HEAL, EFFECT_0));
    }

    // A pulse's base on the bearer: 45% of a Prayer of Mending (Steady Light: 30% more).
    float StarPulse(Player* player, Unit* bearer)
    {
        return PrayerHeal(player, bearer) * STAR_PULSE_SHARE
            * (HasGuidingMarker(player, MOD_STEADY_LIGHT) ? STEADY_LIGHT : 1.0f);
    }

    // How far the growth goes: 3 steps of 10% (Rising Star: 6).
    uint8 StarSteps(Player* player)
    {
        return HasGuidingMarker(player, MOD_RISING_STAR) ? RISING_STEPS : GUARDIAN_STEPS;
    }

    // The bearer's pulse as it has grown: 10% more a pulse in a row on them; on the Hero's Renew target 15% more;
    // Moonlit Star, on their Rejuvenation target 35% more.
    float GrownPulse(Player* player, Unit* bearer)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        float heal = StarPulse(player, bearer);
        if (state.StarGrownOn == bearer->GetGUID())
            heal *= 1.0f + GUARDIAN_STEP * float(state.StarFocus);
        if (bearer->GetAuraOfRankedSpell(SPELL_RENEW, me))
            heal *= RENEW_PULSE;
        if (HasGuidingMarker(player, MOD_MOONLIT_STAR) && bearer->GetAuraOfRankedSpell(SPELL_REJUVENATION, me))
            heal *= MOONLIT_PULSE;
        return heal;
    }

    // Grown in full: the growth at its ceiling on this bearer.
    bool StarGrownFull(Player* player, Unit* bearer)
    {
        State& state = StateOf(player);
        return state.StarGrownOn == bearer->GetGUID() && state.StarFocus >= StarSteps(player);
    }

    // Sheltering Light: grown in full, an absorb of half the heal on the bearer (6 sec, renewed).
    void StarShelter(Player* player, Unit* bearer, float heal)
    {
        if (!HasGuidingMarker(player, MOD_SHELTERING_LIGHT) || !StarGrownFull(player, bearer))
            return;
        int32 shield = std::max<int32>(1, int32(heal * SHELTER_SHARE));
        bearer->RemoveAurasDueToSpell(SPELL_SHELTERING_LIGHT, player->GetGUID());
        Report(player, SPELL_SHELTERING_LIGHT, 'A', shield);
        player->CastCustomSpell(bearer, SPELL_SHELTERING_LIGHT, &shield, nullptr, nullptr, true);
    }

    // A bearer: the Hero or one of their party or raid, alive, within 40 yards.
    bool CanBear(Player* player, Unit* ally)
    {
        if (!ally || !ally->IsAlive() || !ally->IsInMap(player) || !player->IsWithinDistInMap(ally, STAR_RANGE))
            return false;
        Player* other = ally->ToPlayer();
        return ally == player || (other && player->IsInSameRaidWith(other));
    }

    // The Hero's allies within range of a unit, most injured first (by share of health).
    std::vector<Unit*> InjuredNear(Player* player, Unit* center, float range)
    {
        std::vector<Unit*> allies;
        for (Unit* ally : MostInjured(player, STAR_RANGE + range))
            if (ally->IsWithinDistInMap(center, range))
                allies.push_back(ally);
        return allies;
    }

    void Mend(Player* player, Unit* ally, uint32 spellId, float amount)
    {
        int32 points = std::max<int32>(1, int32(amount));
        player->CastCustomSpell(ally, spellId, &points, nullptr, nullptr, true);
    }

    void ClearStar(Player* player)
    {
        State& state = StateOf(player);
        if (Unit* bearer = state.StarBearer ? ObjectAccessor::GetUnit(*player, state.StarBearer) : nullptr)
            bearer->RemoveAurasDueToSpell(SPELL_GUIDING_STAR, player->GetGUID());
        state.StarBearer.Clear();
        state.StarUntil = 0;
        state.StarTravelling = false;
    }

    // The star's aura on its bearer for what is left of its 12 sec.
    void WearStar(Player* player, Unit* bearer)
    {
        State& state = StateOf(player);
        int32 left = int32(state.StarUntil - std::min(state.StarUntil, Now()));
        bearer->RemoveAurasDueToSpell(SPELL_GUIDING_STAR, player->GetGUID());
        if (Aura* aura = player->AddAura(SPELL_GUIDING_STAR, bearer))
        {
            aura->SetMaxDuration(STAR_MS);
            aura->SetDuration(std::max(1, left));
        }
    }

    // The star leaves its bearer for another (0.5 sec on the way; its lifetime runs on): the growth starts over.
    void MoveStar(Player* player, Unit* from, Unit* to)
    {
        State& state = StateOf(player);
        if (from)
        {
            from->RemoveAurasDueToSpell(SPELL_GUIDING_STAR, player->GetGUID());
            from->CastSpell(to, SPELL_STAR_FLIGHT, true);
        }
        state.StarBearer = to->GetGUID();
        state.StarTravelling = true;
        state.StarArriveAt = Now() + STAR_TRAVEL_MS;
        state.StarMovedAt = Now();
        state.StarFocus = 0;
        state.StarGrownOn = to->GetGUID();
    }

    // Its arrival: two pulses as grown (Sheltering Light: grown in full, a shield of half of it too).
    void StarArrive(Player* player, Unit* bearer)
    {
        State& state = StateOf(player);
        state.StarTravelling = false;
        state.StarPulseTimer = 0;
        WearStar(player, bearer);
        float arrival = GrownPulse(player, bearer) * ARRIVAL_SHARE;
        Mend(player, bearer, SPELL_STAR_ARRIVAL, arrival);
        StarShelter(player, bearer, arrival);
        // On the Hero's Earth Shield bearer: 30% of spell power to one injured ally within 10 yards (no charge).
        if (bearer->GetAuraOfRankedSpell(SPELL_EARTH_SHIELD, player->GetGUID()))
            for (Unit* ally : InjuredNear(player, bearer, EARTH_RANGE))
                if (ally != bearer && !ally->IsFullHealth())
                {
                    Mend(player, ally, SPELL_STAR_PULSE, StarPulse(player, bearer) * EARTH_ARRIVAL_SHARE);
                    break;
                }
    }

    // Prayer of Mending: the star on its target, 12 sec (a new one replaces it, no farewell), arriving there at once
    // (its arrival's heal, Sheltering Light, the Earth Shield bearer's). On the ally it last grew on, it keeps what
    // it has grown; on another, the growth starts over.
    void PlaceStar(Player* player, Unit* ally)
    {
        ClearStar(player);
        State& state = StateOf(player);
        state.StarBearer = ally->GetGUID();
        state.StarUntil = Now() + STAR_MS;
        if (state.StarGrownOn != ally->GetGUID())
        {
            state.StarGrownOn = ally->GetGUID();
            state.StarFocus = 0;
        }
        state.StarPulses = 0;
        state.StarMovedAt = 0;
        if (ally != player)
            player->CastSpell(ally, SPELL_STAR_FLIGHT, true);
        StarArrive(player, ally);
    }

    // Greater Heal on another party member moves the star there, at most once every 3 sec; the new bearer is
    // shielded for 30% of spell power (6 sec).
    void RedirectStar(Player* player, Unit* ally)
    {
        State& state = StateOf(player);
        if (!state.StarBearer || state.StarTravelling || ally->GetGUID() == state.StarBearer || !CanBear(player, ally))
            return;
        if (state.StarMovedAt && Now() - state.StarMovedAt < STAR_MOVE_MS)
            return;
        MoveStar(player, ObjectAccessor::GetUnit(*player, state.StarBearer), ally);
        Ward(player, ally, SPELL_GUIDING_WARD, StarPulse(player, ally) * GUIDING_WARD_SHARE);
    }

    // The star's bearer now (arrived, within reach), else nullptr.
    Unit* StarBearerOf(Player* player)
    {
        State& state = StateOf(player);
        if (!state.StarBearer || state.StarTravelling || Now() >= state.StarUntil)
            return nullptr;
        Unit* bearer = ObjectAccessor::GetUnit(*player, state.StarBearer);
        return CanBear(player, bearer) ? bearer : nullptr;
    }

    void StarPulseNow(Player* player, Unit* bearer, float scale);

    // The Hero's heals answering the star: Flash Heal on the bearer (Quickened Light: a pulse at once, every 4
    // sec), Holy Shock on the bearer (Holy Passage: a pulse at once for 90%), Chain Heal begun on the bearer (Chain
    // Guidance: each ally it jumps to healed for 75% of a pulse); Greater Heal on another ally moves the star.
    void GuidingHeal(Player* player, Unit* ally, uint32 firstRank, Unit* primary)
    {
        Unit* bearer = StarBearerOf(player);
        if (firstRank == SPELL_GREATER_HEAL)
        {
            if (ally != bearer)
                RedirectStar(player, ally);
            return;
        }
        if (!bearer)
            return;
        State& state = StateOf(player);
        if (firstRank == SPELL_FLASH_HEAL && ally == bearer && HasGuidingMarker(player, MOD_QUICKENED_LIGHT)
            && Ready(state.StarQuickAt, QUICKENED_EVERY_MS))
        {
            state.StarQuickAt = Now();
            StarPulseNow(player, bearer, 1.0f);
        }
        else if (firstRank == SPELL_HOLY_SHOCK && ally == bearer && HasGuidingMarker(player, MOD_HOLY_PASSAGE))
            StarPulseNow(player, bearer, HOLY_PASSAGE_SHARE);
        else if (firstRank == SPELL_CHAIN_HEAL && primary == bearer && ally != bearer
            && HasGuidingMarker(player, MOD_CHAIN_GUIDANCE))
            Mend(player, ally, SPELL_STAR_PULSE, GrownPulse(player, bearer) * CHAIN_GUIDANCE_SHARE);
    }

    // Its natural end on its bearer, of the pulse as grown. Final Benediction: a heal of 2.5 pulses; Afterglow: 3.25
    // pulses over 8 sec; Parting Grace: an absorb of 2.5 pulses (6 sec) and 30% speed (3 sec).
    void StarFarewell(Player* player, Unit* bearer)
    {
        float pulse = GrownPulse(player, bearer);
        if (HasGuidingMarker(player, MOD_FINAL_BENEDICTION))
            Mend(player, bearer, SPELL_STAR_PULSE, pulse * BENEDICTION_SHARE);
        if (HasGuidingMarker(player, MOD_AFTERGLOW))
        {
            int32 tick = std::max<int32>(1,
                int32(TickBeforeHealingDone(player, pulse * AFTERGLOW_SHARE / float(AFTERGLOW_MS / 1000))));
            bearer->RemoveAurasDueToSpell(SPELL_AFTERGLOW, player->GetGUID());
            Report(player, SPELL_AFTERGLOW, 'H', tick);
            player->CastCustomSpell(bearer, SPELL_AFTERGLOW, &tick, nullptr, nullptr, true);
        }
        if (HasGuidingMarker(player, MOD_PARTING_GRACE))
        {
            int32 shield = std::max<int32>(1, int32(pulse * GRACE_SHARE));
            bearer->RemoveAurasDueToSpell(SPELL_PARTING_GRACE, player->GetGUID());
            Report(player, SPELL_PARTING_GRACE, 'A', shield);
            player->CastCustomSpell(bearer, SPELL_PARTING_GRACE, &shield, nullptr, nullptr, true);
            player->AddAura(SPELL_PARTING_GRACE_SPEED, bearer);
        }
        // Tidal Farewell: the Hero's Riptide on the bearer, 2.5 pulses. Renewed Farewell: their Renew 4 sec longer
        // (6 sec an application), and 2 pulses.
        if (HasGuidingMarker(player, MOD_TIDAL_FAREWELL)
            && bearer->GetAuraOfRankedSpell(SPELL_RIPTIDE, player->GetGUID()))
            Mend(player, bearer, SPELL_STAR_PULSE, pulse * TIDAL_FAREWELL_SHARE);
        if (HasGuidingMarker(player, MOD_RENEWED_FAREWELL))
            if (Aura* renew = bearer->GetAuraOfRankedSpell(SPELL_RENEW, player->GetGUID()))
            {
                ExtendAura(renew, RENEWED_EXTEND_MS, RENEWED_MOST_MS);
                Mend(player, bearer, SPELL_STAR_PULSE, pulse * RENEWED_FAREWELL_SHARE);
            }
    }

    // One pulse on the bearer (scale: Holy Passage's 90%), and the next one grows (10% a pulse, 30% at most; Rising
    // Star 60%). Sheltering Light: grown in full, a shield of half of it. Earthen Star: on the Hero's Earth Shield
    // bearer, 25% of spell power to one injured ally within 10 yards. Moonlit Star: their Rejuvenation 1 sec
    // longer. Shared Light: the most injured other ally within 10 yards healed for 50% of it. Seeking Light: every
    // third, the lowest ally within 15 yards for a pulse.
    void StarPulseNow(Player* player, Unit* bearer, float scale)
    {
        State& state = StateOf(player);
        float base = StarPulse(player, bearer);
        float heal = GrownPulse(player, bearer) * scale;
        Mend(player, bearer, SPELL_STAR_PULSE, heal);
        StarShelter(player, bearer, heal);
        if (HasGuidingMarker(player, MOD_EARTHEN_STAR)
            && bearer->GetAuraOfRankedSpell(SPELL_EARTH_SHIELD, player->GetGUID()))
            for (Unit* ally : InjuredNear(player, bearer, EARTH_RANGE))
                if (ally != bearer && !ally->IsFullHealth())
                {
                    Mend(player, ally, SPELL_STAR_PULSE, base * EARTHEN_SHARE);
                    break;
                }
        if (HasGuidingMarker(player, MOD_MOONLIT_STAR))
            if (Aura* rejuvenation = bearer->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID()))
                ExtendAura(rejuvenation, MOONLIT_EXTEND_MS, MOONLIT_MOST_MS);
        if (HasGuidingMarker(player, MOD_SHARED_LIGHT))
            for (Unit* ally : InjuredNear(player, bearer, SHARED_RANGE))
                if (ally != bearer && !ally->IsFullHealth())
                {
                    Mend(player, ally, SPELL_STAR_PULSE, heal * SHARED_SHARE);
                    break;
                }
        if (HasGuidingMarker(player, MOD_SEEKING_LIGHT) && ++state.StarPulses % SEEKING_EVERY == 0)
        {
            std::vector<Unit*> allies = InjuredNear(player, bearer, SEEKING_STAR_RANGE);
            if (!allies.empty())
                Mend(player, allies.front(), SPELL_STAR_PULSE, heal);
        }
        if (state.StarGrownOn != bearer->GetGUID())
        {
            state.StarGrownOn = bearer->GetGUID();
            state.StarFocus = 0;
        }
        state.StarFocus = std::min<uint8>(StarSteps(player), state.StarFocus + 1);
    }

    // A pulse every 2 sec on its bearer while within reach (out of reach: paused); a fallen bearer's star moves on
    // with Seeking Light to the lowest ally within 15 yards (else it fades).
    void StarTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (!state.StarBearer)
            return;
        uint32 now = Now();
        Unit* bearer = ObjectAccessor::GetUnit(*player, state.StarBearer);
        if (state.StarTravelling)
        {
            if (now < state.StarArriveAt)
                return;
            if (!bearer || !bearer->IsAlive() || !bearer->IsInMap(player))
            {
                ClearStar(player);
                return;
            }
            StarArrive(player, bearer);
        }
        if (now >= state.StarUntil)
        {
            if (CanBear(player, bearer))
                StarFarewell(player, bearer);
            ClearStar(player);
            return;
        }
        if (!bearer || !bearer->IsAlive() || !bearer->IsInMap(player))
        {
            if (bearer && bearer->IsInMap(player) && HasGuidingMarker(player, MOD_SEEKING_LIGHT))
                for (Unit* ally : InjuredNear(player, bearer, SEEKING_STAR_RANGE))
                    if (ally != bearer && CanBear(player, ally))
                    {
                        MoveStar(player, nullptr, ally);
                        player->CastSpell(ally, SPELL_STAR_FLIGHT, true);
                        return;
                    }
            ClearStar(player);
            return;
        }
        state.StarPulseTimer += diff;
        if (state.StarPulseTimer < STAR_PULSE_MS)
            return;
        state.StarPulseTimer -= STAR_PULSE_MS;
        if (CanBear(player, bearer))
            StarPulseNow(player, bearer, 1.0f);
    }

    // ---- Elune's Guardian --------------------------------------------------------------------------------------

    bool HasOwlMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_OWL_MODIFIER_FIRST, modifier);
    }

    // The enemy with the Hero's Hunter's Mark (nullptr: none near).
    Unit* MarkedEnemy(Player* player)
    {
        for (Unit* enemy : EnemiesAround(player, player, MARK_SEARCH))
            if (enemy->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, player->GetGUID()))
                return enemy;
        return nullptr;
    }

    // The Hero's Moonfire on the unit, ms longer (at most `most` an application).
    void OwlMoonfire(Player* player, Unit* unit, int32 ms, int32 most)
    {
        if (Aura* moonfire = unit->GetAuraOfRankedSpell(SPELL_MOONFIRE, player->GetGUID()))
            ExtendAura(moonfire, ms, most);
    }

    // One owl strike from the sky on its victim (pierce: Moonpiercer's, on the victim alone; strikes: how many its
    // owl makes, Lunar Flock's 3). Its first (a summon's): on the Hero's Hunter's Mark target 20% more, on their
    // Moonfire target (Lunar Guidance) 15% more; Frostfeather, half of it as Frost and 20% again as Frost 1 sec
    // later; then Moonlit Prey, their Moonfire longer. Every strike cleaves (unpierced): 30% to up to 2 others
    // within 6 yards, or Silver Wings' 35% to up to 4 on the first; Lunar Wound: 60% of what the victim took again
    // over 6 sec, an old wound kept up to twice the owl's whole; Hunter's Pursuit: Exposed Prey on the marked
    // target.
    void OwlStrike(Player* player, Unit* victim, float amount, bool first, float pierce = 1.0f, uint32 strikes = 1)
    {
        ObjectGuid me = player->GetGUID();
        bool marked = victim->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me) != nullptr;
        bool moonfire = victim->GetAuraOfRankedSpell(SPELL_MOONFIRE, me) != nullptr;
        bool guidance = HasOwlMarker(player, MOD_LUNAR_GUIDANCE);
        if (first && marked)
            amount *= MARKED_OWL;
        if (first && moonfire && guidance)
            amount *= GUIDANCE;
        float own = amount * pierce;
        if (first && HasOwlMarker(player, MOD_FROSTFEATHER))
        {
            Strike(player, victim, SPELL_OWL_DIVE, own / 2.0f);
            Strike(player, victim, SPELL_FROSTFEATHER, own / 2.0f);
            ObjectGuid guid = victim->GetGUID();
            float echo = own * FEATHER_ECHO;
            player->m_Events.AddEventAtOffset([player, guid, echo]()
            {
                Unit* target = ObjectAccessor::GetUnit(*player, guid);
                if (player->IsInWorld() && player->IsAlive() && Valid(player, target))
                    Strike(player, target, SPELL_FROSTFEATHER, echo);
            }, Milliseconds(FEATHER_ECHO_MS));
        }
        else
            Strike(player, victim, SPELL_OWL_DIVE, own);
        bool wings = HasOwlMarker(player, MOD_SILVER_WINGS);
        if (!wings || first)
        {
            std::size_t count = wings ? SILVER_WINGS_TARGETS : OWL_CLEAVE_TARGETS;
            float cleave = amount * (wings ? SILVER_WINGS_SHARE : OWL_CLEAVE_SHARE);
            for (Unit* enemy : EnemiesAround(player, victim, SILVER_WINGS_RADIUS))
                if (enemy != victim && count)
                {
                    Strike(player, enemy, SPELL_OWL_DIVE, cleave);
                    --count;
                }
        }
        if (!victim->IsAlive())
            return;
        State& state = StateOf(player);
        if (first)
        {
            Lasting(player, victim, SPELL_MOONLIT_PREY, MOONLIT_PREY_MS);
            if (moonfire)
                OwlMoonfire(player, victim, guidance ? GUIDANCE_MS : OWL_MOONFIRE_MS,
                    guidance ? GUIDANCE_MOST_MS : OWL_MOONFIRE_MOST_MS);
        }
        if (HasOwlMarker(player, MOD_LUNAR_WOUND))
            AddDot(player, victim, SPELL_LUNAR_WOUND, own * LUNAR_WOUND_SHARE, LUNAR_WOUND_MS,
                2.0f * own * LUNAR_WOUND_SHARE * float(strikes));
        if (HasOwlMarker(player, MOD_HUNTERS_PURSUIT) && marked && Ready(state.ExposedAt, EXPOSED_EVERY_MS))
        {
            state.ExposedAt = Now();
            Lasting(player, victim, SPELL_EXPOSED_PREY, EXPOSED_MS);
        }
    }

    // A summon's own effects as it strikes: Swift Judgment, the next Starfire 10% faster; Guiding Wings, every
    // third owl, the next Starfire instant and 20% speed.
    void OwlSummoned(Player* player)
    {
        State& state = StateOf(player);
        if (HasOwlMarker(player, MOD_SWIFT_JUDGMENT))
            Renew(player, SPELL_SWIFT_JUDGMENT);
        if (HasOwlMarker(player, MOD_GUIDING_WINGS) && ++state.OwlCount >= GUIDING_EVERY)
        {
            state.OwlCount = 0;
            Renew(player, SPELL_GUIDING_WINGS);
            Renew(player, SPELL_GUIDING_WINGS_SPEED);
        }
    }

    // An owl's dive on its victim (gone: it fades). Lunar Flock: 3 strikes 1 sec apart, 40% each, the last making
    // the next Starfire 20% cheaper; Moonpiercer 20% more on its own victim (not the cleave's others); Elune's
    // Chosen: every second owl dives again, whole, 0.5 sec later.
    void OwlDive(Player* player, ObjectGuid victimGuid, float owl)
    {
        State& state = StateOf(player);
        if (state.Owls)
            --state.Owls;
        auto feathers = state.Feathers.find(victimGuid);
        if (feathers != state.Feathers.end())
        {
            if (feathers->second.first)
                --feathers->second.first;
            feathers->second.second = std::min(feathers->second.second, feathers->second.first);
            if (!feathers->second.first)
                state.Feathers.erase(feathers);
        }
        Unit* victim = ObjectAccessor::GetUnit(*player, victimGuid);
        if (!player->IsAlive() || !Valid(player, victim))
            return;
        float pierce = HasOwlMarker(player, MOD_MOONPIERCER) ? MOONPIERCER : 1.0f;
        if (HasOwlMarker(player, MOD_LUNAR_FLOCK))
            for (uint32 i = 0; i < WATCHFUL_ATTACKS; ++i)
                player->m_Events.AddEventAtOffset([player, victimGuid, owl, pierce, i]()
                {
                    Unit* target = ObjectAccessor::GetUnit(*player, victimGuid);
                    if (!player->IsInWorld() || !player->IsAlive() || !Valid(player, target))
                        return;
                    OwlStrike(player, target, owl * WATCHFUL_SHARE, i == 0, pierce, WATCHFUL_ATTACKS);
                    if (i + 1 == WATCHFUL_ATTACKS)
                        Renew(player, SPELL_WATCHFUL_FLIGHT);
                }, Milliseconds(i * WATCHFUL_SPACING_MS));
        else
            OwlStrike(player, victim, owl, true, pierce);
        if (HasOwlMarker(player, MOD_ELUNES_CHOSEN) && ++state.ChosenCount >= CHOSEN_EVERY)
        {
            state.ChosenCount = 0;
            player->m_Events.AddEventAtOffset([player, victimGuid, owl, pierce]()
            {
                Unit* target = ObjectAccessor::GetUnit(*player, victimGuid);
                if (player->IsInWorld() && player->IsAlive() && Valid(player, target))
                    OwlStrike(player, target, owl, true, pierce);
            }, Milliseconds(CHOSEN_DELAY_MS));
        }
        OwlSummoned(player);
    }

    // Sentinel of the Hunt: its attack (of 3) on whoever wears the Hero's Hunter's Mark now.
    void SentinelAttack(Player* player, uint32 gen, float owl, uint32 attack)
    {
        State& state = StateOf(player);
        if (!player->IsInWorld() || !player->IsAlive() || state.SentinelGen != gen)
            return;
        if (Unit* marked = MarkedEnemy(player))
            OwlStrike(player, marked, owl * SENTINEL_SHARE, attack == 0);
        if (attack + 1 >= SENTINEL_ATTACKS)
        {
            state.SentinelUntil = 0;
            return;
        }
        player->m_Events.AddEventAtOffset([player, gen, owl, attack]()
        {
            SentinelAttack(player, gen, owl, attack + 1);
        }, Milliseconds(SENTINEL_EVERY_MS));
    }

    // A direct Starfire hit calls an owl (3 waiting at most): 75% of the Starfire's damage, diving 1 sec later
    // (Swift Judgment 0.1; Patient Vigil 3, 20% more). Sentinel of the Hunt, with a Hunter's Mark of the Hero's out:
    // the Sentinel instead, at once, unless one still hunts (its 3 attacks land; this Starfire's owl as usual).
    void CallOwl(Player* player, Unit* victim, float starfire)
    {
        State& state = StateOf(player);
        if (starfire <= 0.0f)
            return;
        float owl = starfire * OWL_SHARE * (HasOwlMarker(player, MOD_PATIENT_VIGIL) ? PATIENT_VIGIL : 1.0f);
        bool hunting = state.SentinelUntil && Now() < state.SentinelUntil;
        if (HasOwlMarker(player, MOD_SENTINEL) && !hunting && MarkedEnemy(player))
        {
            uint32 gen = ++state.SentinelGen;
            state.SentinelUntil = Now() + SENTINEL_EVERY_MS * SENTINEL_ATTACKS;
            OwlSummoned(player);
            SentinelAttack(player, gen, owl, 0);
            return;
        }
        if (state.Owls >= MAX_OWLS)
            return;
        ++state.Owls;
        ++state.Feathers[victim->GetGUID()].first;
        uint32 delay = HasOwlMarker(player, MOD_SWIFT_JUDGMENT) ? SWIFT_DELAY_MS
            : HasOwlMarker(player, MOD_PATIENT_VIGIL) ? VIGIL_DELAY_MS : OWL_DELAY_MS;
        ObjectGuid guid = victim->GetGUID();
        player->m_Events.AddEventAtOffset([player, guid, owl]()
        {
            if (player->IsInWorld())
                OwlDive(player, guid, owl);
        }, Milliseconds(delay));
    }

    // A direct Wrath on the Hero's Moonlit Prey: the owl's return strike, 30% of their spell power as Nature (on
    // their Hunter's Mark target, also one more within 8 yards for half; Sun and Moon, 15% to up to 4 within 6
    // yards); Twilight Hunt, an owl called for 65% of the Wrath's damage, and the next Wrath there 25% more.
    void OwlReturn(Player* player, Unit* enemy, float wrath)
    {
        ObjectGuid me = player->GetGUID();
        if (!enemy->HasAura(SPELL_MOONLIT_PREY, me))
            return;
        if (HasOwlMarker(player, MOD_TWILIGHT_HUNT))
            CallOwl(player, enemy, wrath * TWILIGHT_OWL / OWL_SHARE);
        enemy->RemoveAurasDueToSpell(SPELL_MOONLIT_PREY, me);
        float strike = RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_STARFIRE) * RETURN_POWER;
        Strike(player, enemy, SPELL_OWL_RETURN, strike);
        if (enemy->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me))
            for (Unit* other : EnemiesAround(player, enemy, RETURN_RANGE))
                if (other != enemy)
                {
                    Strike(player, other, SPELL_OWL_RETURN, strike * RETURN_SPLIT);
                    break;
                }
        if (HasOwlMarker(player, MOD_SUN_AND_MOON))
        {
            float sun = RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_STARFIRE) * SUN_AND_MOON_POWER;
            std::size_t count = SUN_AND_MOON_TARGETS;
            for (Unit* other : EnemiesAround(player, enemy, SUN_AND_MOON_RADIUS))
                if (other != enemy && count)
                {
                    Strike(player, other, SPELL_OWL_RETURN, sun);
                    --count;
                }
        }
        if (HasOwlMarker(player, MOD_TWILIGHT_HUNT) && enemy->IsAlive())
            Lasting(player, enemy, SPELL_TWILIGHT_HUNT, TWILIGHT_HUNT_MS);
    }

    // Arcane Shot, Aimed Shot or Steady Shot hitting: Command the Hunt (Arcane or Aimed Shot on the marked target,
    // an owl or the Sentinel out: 25% of spell power, 6 sec apart); Hunter's Pursuit's Exposed Prey spent (50% of
    // spell power).
    void OwlShot(Player* player, Unit* enemy, uint32 firstRank)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        float power = RunePower(player, SPELL_SCHOOL_MASK_ARCANE, SPELL_STARFIRE);
        if (firstRank != SPELL_STEADY_SHOT && HasOwlMarker(player, MOD_COMMAND_THE_HUNT)
            && enemy->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me) && (state.Owls || Now() < state.SentinelUntil)
            && Ready(state.CommandAt, COMMAND_EVERY_MS))
        {
            state.CommandAt = Now();
            Strike(player, enemy, SPELL_OWL_DIVE, power * COMMAND_POWER);
        }
        if (enemy->HasAura(SPELL_EXPOSED_PREY, me))
        {
            enemy->RemoveAurasDueToSpell(SPELL_EXPOSED_PREY, me);
            Strike(player, enemy, SPELL_OWL_DIVE, power * EXPOSED_POWER);
        }
    }

    // A direct Frostbolt hit: Frostfeather's burst on an owl's victim before it dives (one a summon).
    void OwlFrostbolt(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        auto feathers = state.Feathers.find(enemy->GetGUID());
        if (HasOwlMarker(player, MOD_FROSTFEATHER) && feathers != state.Feathers.end()
            && feathers->second.second < feathers->second.first)
        {
            ++feathers->second.second;
            float burst = RunePower(player, SPELL_SCHOOL_MASK_FROST, SPELL_STARFIRE) * FEATHER_POWER;
            Strike(player, enemy, SPELL_FROSTFEATHER, burst);
            std::size_t count = FEATHER_TARGETS;
            for (Unit* other : EnemiesAround(player, enemy, FEATHER_RADIUS))
                if (other != enemy && count)
                {
                    Strike(player, other, SPELL_FROSTFEATHER, burst);
                    --count;
                }
        }
    }

    // ---- Astral Convergence ------------------------------------------------------------------------------------

    bool HasConvergenceMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_CONVERGENCE_MODIFIER_FIRST, modifier);
    }

    // The Hero's spell power of a school, never less than their Starfire's own average damage.
    float ConvergencePower(Player* player, SpellSchoolMask school, bool withBonuses = true)
    {
        return RunePower(player, school, SPELL_STARFIRE, withBonuses);
    }

    // The nearest other enemy within range of the target (but, with fresh, not one already in the spell of the
    // Hero's; nullptr none).
    Unit* OtherEnemy(Player* player, Unit* target, float range, uint32 fresh = 0)
    {
        for (Unit* other : EnemiesAround(player, target, range))
            if (other != target && (!fresh || !other->GetAuraOfRankedSpell(fresh, player->GetGUID())))
                return other;
        return nullptr;
    }

    int32 MarkMs(Player* player)
    {
        return HasConvergenceMarker(player, MOD_LONG_TWILIGHT) ? LONG_TWILIGHT_MS : MARK_MS;
    }

    // A mark of the Hero's on an enemy (5 enemies marked at most: the longest marked loses theirs), for its usual
    // time unless ms says (Crossed Horizons' Moonlight, 6 sec).
    void Mark(Player* player, Unit* enemy, uint32 spellId, int32 ms = 0)
    {
        State& state = StateOf(player);
        std::vector<ObjectGuid>& marked = state.Marked;
        marked.erase(std::remove_if(marked.begin(), marked.end(), [player](ObjectGuid guid)
        {
            Unit* unit = ObjectAccessor::GetUnit(*player, guid);
            return !unit || (!unit->HasAura(SPELL_SUNLIGHT, player->GetGUID())
                && !unit->HasAura(SPELL_MOONLIGHT, player->GetGUID()));
        }), marked.end());
        marked.erase(std::remove(marked.begin(), marked.end(), enemy->GetGUID()), marked.end());
        if (marked.size() >= MAX_MARKED)
        {
            if (Unit* oldest = ObjectAccessor::GetUnit(*player, marked.front()))
            {
                oldest->RemoveAurasDueToSpell(SPELL_SUNLIGHT, player->GetGUID());
                oldest->RemoveAurasDueToSpell(SPELL_MOONLIGHT, player->GetGUID());
            }
            marked.erase(marked.begin());
        }
        marked.push_back(enemy->GetGUID());
        Lasting(player, enemy, spellId, ms ? ms : MarkMs(player));
    }

    // Astral Rupture's next tick on the enemy, now: its damage dealt and its time a tick shorter (no tick added).
    void AdvanceRupture(Player* player, Unit* enemy)
    {
        Aura* rupture = enemy->GetAura(SPELL_ASTRAL_RUPTURE, player->GetGUID());
        auto tick = dotTicks.find({ enemy->GetGUID(), SPELL_ASTRAL_RUPTURE, player->GetGUID() });
        if (!rupture || tick == dotTicks.end())
            return;
        int32 damage = std::max(1, tick->second);
        int32 period = DotPeriod(SPELL_ASTRAL_RUPTURE);
        player->CastCustomSpell(enemy, SPELL_ASTRAL_RUPTURE_TICK, &damage, nullptr, nullptr, true);
        if (rupture->GetDuration() <= period)
            enemy->RemoveAurasDueToSpell(SPELL_ASTRAL_RUPTURE, player->GetGUID());
        else
            rupture->SetDuration(rupture->GetDuration() - period);
    }

    // The collision's and the flare's splash: up to 4 other enemies within 8 yards of the target (Converging Skies:
    // 12), and what it multiplies their share by (Converging Skies: 30% more).
    std::vector<Unit*> ConvergenceSplash(Player* player, Unit* target)
    {
        float radius = HasConvergenceMarker(player, MOD_CONVERGING_SKIES) ? CONVERGING_RADIUS : SPLASH_RADIUS;
        std::vector<Unit*> splashed;
        for (Unit* other : EnemiesAround(player, target, radius))
            if (other != target && splashed.size() < SPLASH_TARGETS)
                splashed.push_back(other);
        return splashed;
    }

    float SplashScale(Player* player)
    {
        return HasConvergenceMarker(player, MOD_CONVERGING_SKIES) ? CONVERGING_SKIES : 1.0f;
    }

    // An aura of the Hero's (their Moonfire or Insect Swarm) spread to another enemy for what is left of it.
    void SpreadAura(Player* player, Unit* other, uint32 spellId, int32 left)
    {
        if (left <= 0 || !other->IsAlive())
            return;
        if (Aura* spread = player->AddAura(spellId, other))
        {
            spread->SetMaxDuration(left);
            spread->SetDuration(left);
        }
    }

    // The collision's damage: on its target, and 90% of it on the splash (Astral Rupture: 150% of each over 6 sec
    // instead); Crossed Horizons leaves 6 sec of Moonlight on the splashed (unmarked ones). On the Hero's Moonfire
    // target, 40% to one more within 8 yards, and Twin Moons spreads that Moonfire to every splashed enemy lacking
    // it; on their Flame Shock target, Flame Eclipse's 45% of their Fire spell power on every enemy struck; Lunar
    // Aftershock, 30% of it to up to 5 enemies about the target 2 sec later.
    void Collide(Player* player, Unit* enemy, float collision)
    {
        ObjectGuid me = player->GetGUID();
        std::vector<Unit*> splashed = ConvergenceSplash(player, enemy);
        float splash = collision * SPLASH_SHARE * SplashScale(player);
        Aura* moonfire = enemy->GetAuraOfRankedSpell(SPELL_MOONFIRE, me);
        uint32 moonfireId = moonfire ? moonfire->GetId() : 0;
        int32 moonfireLeft = moonfire ? moonfire->GetDuration() : 0;
        bool flame = HasConvergenceMarker(player, MOD_FLAME_ECLIPSE)
            && enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me);
        Position at = enemy->GetPosition();
        if (HasConvergenceMarker(player, MOD_ASTRAL_RUPTURE))
        {
            enemy->CastSpell(enemy, SPELL_COLLISION_LOOK, true);
            AddDot(player, enemy, SPELL_ASTRAL_RUPTURE, collision * RUPTURE_SHARE, RUPTURE_MS);
            for (Unit* other : splashed)
                AddDot(player, other, SPELL_ASTRAL_RUPTURE, splash * RUPTURE_SHARE, RUPTURE_MS);
        }
        else
        {
            Strike(player, enemy, SPELL_LUNAR_COLLISION, collision);
            for (Unit* other : splashed)
                Strike(player, other, SPELL_LUNAR_COLLISION, splash);
        }
        if (HasConvergenceMarker(player, MOD_CROSSED_HORIZONS))
            for (Unit* other : splashed)
                if (other->IsAlive() && !other->HasAura(SPELL_SUNLIGHT, me) && !other->HasAura(SPELL_MOONLIGHT, me))
                    Mark(player, other, SPELL_MOONLIGHT, CROSSED_MOON_MS);
        if (moonfireId)
        {
            if (Unit* other = OtherEnemy(player, enemy, ECHO_RANGE))
                Strike(player, other, SPELL_LUNAR_COLLISION, collision * MOONFIRE_SHARE);
            if (HasConvergenceMarker(player, MOD_TWIN_MOONS))
                for (Unit* other : splashed)
                    if (!other->GetAuraOfRankedSpell(SPELL_MOONFIRE, me))
                        SpreadAura(player, other, moonfireId, moonfireLeft);
        }
        if (flame)
        {
            float fire = ConvergencePower(player, SPELL_SCHOOL_MASK_FIRE) * FLAME_ECLIPSE_POWER;
            if (enemy->IsAlive())
                Strike(player, enemy, SPELL_FLAME_ECLIPSE, fire);
            for (Unit* other : splashed)
                if (other->IsAlive())
                    Strike(player, other, SPELL_FLAME_ECLIPSE, fire);
        }
        if (HasConvergenceMarker(player, MOD_LUNAR_AFTERSHOCK))
        {
            ObjectGuid guid = enemy->GetGUID();
            uint32 map = player->GetMapId();
            float shock = collision * LUNAR_SHOCK_SHARE;
            player->m_Events.AddEventAtOffset([player, guid, at, map, shock]()
            {
                if (!player->IsInWorld() || !player->IsAlive() || player->GetMapId() != map)
                    return;
                Unit* target = ObjectAccessor::GetUnit(*player, guid);
                Position center = target && target->IsAlive() ? target->GetPosition() : at;
                for (Unit* other : EnemiesIn(player, Circle(center, LUNAR_SHOCK_RADIUS), LUNAR_SHOCK_TARGETS))
                    Strike(player, other, SPELL_LUNAR_AFTERSHOCK, shock);
            }, Milliseconds(LUNAR_SHOCK_MS));
        }
    }

    // The collision's whole, without the marks: 100% of the Hero's Arcane spell power (Perfect Alignment 40% more),
    // times bonus.
    float CollisionDamage(Player* player, float bonus)
    {
        return ConvergencePower(player, SPELL_SCHOOL_MASK_ARCANE) * COLLISION_POWER * bonus
            * (HasConvergenceMarker(player, MOD_PERFECT_ALIGNMENT) ? PERFECT_ALIGNMENT : 1.0f);
    }

    // The flare on an enemy in the Hero's Moonlight (the mark spent): 40% of their Nature spell power (Solar Return
    // 80% more; Insect Renewal 40% more on their Insect Swarm target; scale: a Lightning Bolt's 75%, Tidal Flare's
    // 100%), and 75% of it on the splash (Crossed Horizons: 80% more on a Moonlit one, its Moonlight spent), ending
    // the sequence. Total Eclipse: every third collides there too, marks untouched. Insect Renewal spreads their
    // Insect Swarm there to up to 4 within 8 yards lacking it; then it is 2 sec longer (6 sec an application at
    // most). Astral Rupture's next tick now; Lunar Dominance, Steady Orbit; Eventide's field (they overlap).
    void SolarFlare(Player* player, Unit* enemy, float scale)
    {
        ObjectGuid me = player->GetGUID();
        State& state = StateOf(player);
        enemy->RemoveAurasDueToSpell(SPELL_MOONLIGHT, me);
        bool swarmed = enemy->GetAuraOfRankedSpell(SPELL_INSECT_SWARM, me) != nullptr;
        bool renewal = swarmed && HasConvergenceMarker(player, MOD_INSECT_RENEWAL);
        float flare = ConvergencePower(player, SPELL_SCHOOL_MASK_NATURE) * FLARE_POWER * scale
            * (HasConvergenceMarker(player, MOD_SOLAR_RETURN) ? SOLAR_RETURN : 1.0f)
            * (renewal ? INSECT_RENEWAL : 1.0f);
        std::vector<Unit*> splashed = ConvergenceSplash(player, enemy);
        Strike(player, enemy, SPELL_SOLAR_FLARE, flare);
        Trace(player, Acore::StringFormat("Solar Flare for {}", int32(flare)));
        bool crossed = HasConvergenceMarker(player, MOD_CROSSED_HORIZONS);
        for (Unit* other : splashed)
        {
            float hit = flare * FLARE_SPLASH * SplashScale(player);
            if (crossed && other->HasAura(SPELL_MOONLIGHT, me))
            {
                other->RemoveAurasDueToSpell(SPELL_MOONLIGHT, me);
                hit *= CROSSED_HORIZONS;
            }
            Strike(player, other, SPELL_SOLAR_FLARE, hit);
        }
        if (HasConvergenceMarker(player, MOD_TOTAL_ECLIPSE) && ++state.ConvergenceFlares >= TOTAL_ECLIPSE_EVERY)
        {
            state.ConvergenceFlares = 0;
            if (enemy->IsAlive())
                Collide(player, enemy, CollisionDamage(player, 1.0f));
        }
        if (Aura* swarm = enemy->GetAuraOfRankedSpell(SPELL_INSECT_SWARM, me))
        {
            if (renewal)
            {
                std::size_t count = RENEWAL_TARGETS;
                for (Unit* other : EnemiesAround(player, enemy, ECHO_RANGE))
                    if (other != enemy && count && !other->GetAuraOfRankedSpell(SPELL_INSECT_SWARM, me))
                    {
                        SpreadAura(player, other, swarm->GetId(), swarm->GetDuration());
                        --count;
                    }
            }
            ExtendAura(swarm, SWARM_EXTEND_MS, SWARM_EXTEND_MOST_MS);
        }
        AdvanceRupture(player, enemy);
        if (HasConvergenceMarker(player, MOD_LUNAR_DOMINANCE))
            Renew(player, SPELL_LUNAR_DOMINANCE);
        if (HasConvergenceMarker(player, MOD_STEADY_ORBIT))
            Renew(player, SPELL_STEADY_ORBIT);
        if (HasConvergenceMarker(player, MOD_EVENTIDE))
        {
            if (state.Eventides.size() >= MAX_EVENTIDES)
                state.Eventides.erase(state.Eventides.begin());
            Position at = enemy->GetPosition();
            state.Eventides.push_back({ at, player->GetMapId(), Now() + EVENTIDE_MS, Now(),
                ConvergencePower(player, SPELL_SCHOOL_MASK_ARCANE) * EVENTIDE_POWER });
            float z = at.GetPositionZ();
            player->UpdateGroundPositionZ(at.GetPositionX(), at.GetPositionY(), z);
            player->CastSpell(at.GetPositionX(), at.GetPositionY(), z, SPELL_EVENTIDE, true);
        }
    }

    // Wrath: on Moonlight, the flare; then (or else) it leaves Sunlight.
    void ConvergenceWrath(Player* player, Unit* enemy)
    {
        if (enemy->HasAura(SPELL_MOONLIGHT, player->GetGUID()))
            SolarFlare(player, enemy, 1.0f);
        if (enemy->IsAlive())
            Mark(player, enemy, SPELL_SUNLIGHT);
    }

    // A Lightning Bolt's direct hit on Moonlight: a flare of 75%, no Sunlight after (6 sec apart on each enemy);
    // Tidal Flare: 100%, and fresh Sunlight.
    void ConvergenceBolt(Player* player, Unit* enemy)
    {
        if (!enemy->HasAura(SPELL_MOONLIGHT, player->GetGUID()))
            return;
        std::map<ObjectGuid, uint32>& flares = StateOf(player).BoltFlares;
        for (auto it = flares.begin(); it != flares.end();)
            it = Now() - it->second >= BOLT_FLARE_EVERY_MS ? flares.erase(it) : std::next(it);
        if (flares.contains(enemy->GetGUID()))
            return;
        flares[enemy->GetGUID()] = Now();
        bool tidal = HasConvergenceMarker(player, MOD_TIDAL_FLARE);
        SolarFlare(player, enemy, tidal ? TIDAL_FLARE : BOLT_FLARE);
        if (tidal && enemy->IsAlive())
            Mark(player, enemy, SPELL_SUNLIGHT);
    }

    // Starfire on Sunlight: the collision (Long Twilight 5% more for each second the Sunlight was on, up to 25%),
    // then Moonlight.
    void ConvergenceStarfire(Player* player, Unit* enemy)
    {
        Aura* sunlight = enemy->GetAura(SPELL_SUNLIGHT, player->GetGUID());
        if (!sunlight)
            return;
        float bonus = 1.0f;
        if (HasConvergenceMarker(player, MOD_LONG_TWILIGHT))
        {
            int32 held = sunlight->GetMaxDuration() - sunlight->GetDuration();
            bonus += std::min(TWILIGHT_MOST, TWILIGHT_STEP * float(held / int32(TWILIGHT_STEP_MS)));
        }
        enemy->RemoveAurasDueToSpell(SPELL_SUNLIGHT, player->GetGUID());
        float collision = CollisionDamage(player, bonus);
        Trace(player, Acore::StringFormat("Lunar Collision for {}", int32(collision)));
        Collide(player, enemy, collision);
        if (enemy->IsAlive())
            Mark(player, enemy, SPELL_MOONLIGHT);
    }

    // Eventide's fields (they overlap): 12% of the Hero's Arcane spell power every second to up to 5 enemies within
    // 6 yards, 4 sec each: its ticks timed from when it was laid, the one on its last moment still landing (4 in
    // all).
    void EventideTick(Player* player, uint32 /*diff*/)
    {
        State& state = StateOf(player);
        if (state.Eventides.empty())
            return;
        for (std::size_t i = 0; i < state.Eventides.size(); ++i)
        {
            EventideField& field = state.Eventides[i];
            uint32 now = std::min(Now(), field.Until);
            if (player->GetMapId() != field.Map || now - field.TickAt < EVENTIDE_TICK_MS)
                continue;
            field.TickAt = now - field.TickAt >= 2 * EVENTIDE_TICK_MS ? now : field.TickAt + EVENTIDE_TICK_MS;
            Position at = field.At;
            float tick = field.Tick;
            for (Unit* enemy : EnemiesIn(player, Circle(at, EVENTIDE_RADIUS), EVENTIDE_TARGETS))
                Strike(player, enemy, SPELL_EVENTIDE_TICK, tick);
        }
        uint32 map = player->GetMapId();
        std::erase_if(state.Eventides, [map](EventideField const& field)
        {
            return Now() >= field.Until || field.Map != map;
        });
        if (state.Eventides.empty())
            player->RemoveDynObject(SPELL_EVENTIDE);
    }

    // ---- Ursoc's Champion --------------------------------------------------------------------------------------

    bool HasUrsocMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_URSOC_MODIFIER_FIRST, modifier);
    }

    bool InBearForm(Player* player)
    {
        ShapeshiftForm form = player->GetShapeshiftForm();
        return form == FORM_BEAR || form == FORM_DIREBEAR;
    }

    AuraEffect* GuardEffect(Player* player)
    {
        Aura* guard = player->GetAura(SPELL_URSOCS_GUARD, player->GetGUID());
        return guard ? guard->GetEffect(EFFECT_0) : nullptr;
    }

    void EndGuard(Player* player)
    {
        State& state = StateOf(player);
        state.GuardShield = 0;
        state.GuardBlows = 0;
        state.GuardSwipes = 0;
        state.GuardStone = state.GuardThunder = state.GuardShocked = state.GuardReleased = false;
        player->RemoveAurasDueToSpell(SPELL_URSOCS_GUARD);
    }

    // The guard grows by pct of maximum health (Swipe's top-up, Earthshock Roar's), tripled by rune power as its
    // raise is; what it has absorbed stays counted (GuardShield grows with it). Its time is left as it is.
    void GrowGuard(Player* player, float pct)
    {
        AuraEffect* guard = GuardEffect(player);
        if (!guard)
            return;
        int32 more = std::max<int32>(1, int32(float(player->GetMaxHealth()) * pct / 100.0f * GUARD_SHIELD_POWER));
        guard->ChangeAmount(guard->GetAmount() + more);
        StateOf(player).GuardShield += more;
        Report(player, SPELL_URSOCS_GUARD, 'A', more);
    }

    // Barkskin in Bear Form: Ursoc's Guard, an absorb of 16% of maximum health (Earthen Hide 20% more) for 16 sec;
    // Barkskin back 30 sec sooner. Shielding Roots, in the Hero's Rejuvenation: 6% more for 4 sec. What the guard
    // absorbed is measured from its amount as raised (rune power's x3 in it, rune_power.cpp).
    void RaiseGuard(Player* player)
    {
        State& state = StateOf(player);
        EndGuard(player);
        int32 shield = std::max<int32>(1, int32(player->GetMaxHealth() * GUARD_PCT / 100.0f
            * (HasUrsocMarker(player, MOD_EARTHEN_HIDE) ? EARTHEN_HIDE : 1.0f)));
        Report(player, SPELL_URSOCS_GUARD, 'A', shield);
        player->CastCustomSpell(player, SPELL_URSOCS_GUARD, &shield, nullptr, nullptr, true);
        if (Aura* guard = player->GetAura(SPELL_URSOCS_GUARD, player->GetGUID()))
        {
            guard->SetMaxDuration(GUARD_MS);
            guard->SetDuration(GUARD_MS);
        }
        if (AuraEffect* guard = GuardEffect(player))
            shield = std::max(shield, guard->GetAmount());
        state.GuardShield = shield;
        state.GuardBlows = 0;
        if (HasUrsocMarker(player, MOD_SHIELDING_ROOTS)
            && player->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID()))
        {
            int32 roots = std::max<int32>(1, int32(player->CountPctFromMaxHealth(int32(ROOTS_PCT))));
            player->RemoveAurasDueToSpell(SPELL_SHIELDING_ROOTS);
            Report(player, SPELL_SHIELDING_ROOTS, 'A', roots);
            player->CastCustomSpell(player, SPELL_SHIELDING_ROOTS, &roots, nullptr, nullptr, true);
        }
    }

    // The impact (Maul in the guard; Unbroken Champion: the guard used up or running out, 125%), once a guard: 75%
    // of attack power and all the guard absorbed (that part at most 40% of maximum health; Crushing Champion 30%
    // more, Stoneguard 20% more) in a 10-yard cone in front (up to 3; Packbreaker 6). Earth Shock's empowering: 15%
    // more, half of it Nature. On the Hero's Mangle mark: 20% of attack power to up to 4 near it, and threat.
    // Thunderbear's burst; Rending Maul's bleed on their Mangle target; Defiant Roar's threat; Restoring Force,
    // Lifebloom Hide (their own Regrowth on them); Bear's Momentum. Maul's impact leaves the guard up to absorb on;
    // Unbroken Champion's ends it.
    void Release(Player* player, int32 left, float scale, bool ending)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK);
        float absorbed = float(std::max(0, state.GuardShield - std::max(0, left)));
        float most = float(player->GetMaxHealth()) * ABSORBED_MOST_PCT / 100.0f;
        float blow = (ap * URSOC_AP + std::min(absorbed * ABSORBED_SHARE, most)) * scale;
        if (HasUrsocMarker(player, MOD_CRUSHING_CHAMPION))
            blow *= CRUSHING_CHAMPION;
        if (state.GuardStone)
            blow *= STONEGUARD;
        bool shocked = player->HasAura(SPELL_EARTHEN_FURY);
        if (shocked)
        {
            player->RemoveAurasDueToSpell(SPELL_EARTHEN_FURY);
            blow *= EARTHEN_FURY;
        }
        Shape cone;
        cone.Cone = true;
        cone.From = player->GetPosition();
        cone.Facing = player->GetOrientation();
        cone.Radius = URSOC_REACH;
        cone.Arc = URSOC_ARC;
        std::vector<Unit*> struck = EnemiesIn(player, cone,
            HasUrsocMarker(player, MOD_PACKBREAKER) ? PACKBREAKER_TARGETS : URSOC_TARGETS);
        player->CastSpell(player, SPELL_URSOC_BLOW_LOOK, true);
        float dealt = 0.0f;
        for (Unit* enemy : struck)
        {
            if (shocked)
            {
                Strike(player, enemy, SPELL_URSOC_BLOW, blow / 2.0f);
                Strike(player, enemy, SPELL_URSOC_NATURE, blow / 2.0f);
            }
            else
                Strike(player, enemy, SPELL_URSOC_BLOW, blow);
            dealt += blow;
            if (state.GuardThunder)
                Strike(player, enemy, SPELL_THUNDERBEAR,
                    ap * THUNDERBEAR_AP * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE));
            if (!enemy->IsAlive())
                continue;
            if (HasUrsocMarker(player, MOD_DEFIANT_ROAR))
                enemy->GetThreatMgr().AddThreat(player, blow * DEFIANT_THREAT);
            if (HasUrsocMarker(player, MOD_RENDING_MAUL) && enemy->GetAuraOfRankedSpell(SPELL_MANGLE_BEAR, me))
                AddDot(player, enemy, SPELL_RENDING_MAUL, blow * RENDING_SHARE, RENDING_MS);
            if (enemy->HasAura(SPELL_URSOCS_MARK, me))
            {
                std::size_t count = MARK_TARGETS;
                for (Unit* other : EnemiesAround(player, enemy, MARK_RADIUS))
                    if (other != enemy && count)
                    {
                        Strike(player, other, SPELL_URSOC_BLOW, ap * MARK_AP);
                        other->GetThreatMgr().AddThreat(player, ap * MARK_AP);
                        --count;
                    }
            }
        }
        float heal = 0.0f;
        if (HasUrsocMarker(player, MOD_RESTORING_FORCE))
            heal += std::min(dealt * RESTORING_SHARE, float(player->CountPctFromMaxHealth(int32(RESTORING_CAP_PCT))));
        if (HasUrsocMarker(player, MOD_LIFEBLOOM_HIDE) && player->GetAuraOfRankedSpell(SPELL_REGROWTH, me))
            heal += std::min(RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_MAUL, false) * LIFEBLOOM_POWER,
                float(player->CountPctFromMaxHealth(int32(LIFEBLOOM_CAP_PCT))));
        if (heal >= 1.0f)
        {
            int32 points = int32(heal);
            Report(player, SPELL_URSOC_MEND, 'H', points);
            player->CastCustomSpell(player, SPELL_URSOC_MEND, &points, nullptr, nullptr, true);
        }
        if (HasUrsocMarker(player, MOD_BEARS_MOMENTUM))
            Renew(player, SPELL_BEARS_MOMENTUM);
        if (ending)
            EndGuard(player);
        else
            state.GuardReleased = true;
    }

    // Maul in the guard: the impact, once a guard (Unbroken Champion: no, it waits for the guard's end).
    void MaulRelease(Player* player)
    {
        AuraEffect* guard = GuardEffect(player);
        if (!guard || StateOf(player).GuardReleased || HasUrsocMarker(player, MOD_UNBROKEN_CHAMPION))
            return;
        Release(player, guard->GetAmount(), 1.0f, false);
    }

    // A main-hand swing in Bear Form, Maul's or not: Barkskin back 3 sec sooner.
    void UrsocSwing(Player* player)
    {
        if (InBearForm(player))
            player->ModifySpellCooldown(SPELL_BARKSKIN, -SWING_SOONER_MS);
    }

    // Mangle marks its target for 6 sec, in or out of the guard (it deals the Hero 5% less, Ursoc's Challenge 11%:
    // UrsocTakenShare). In the guard: Swipe adds 3% of maximum health to it (once; Rolling Guard 3 times, each
    // Swipe once however many it strikes); Earth Shock empowers the impact (Earthshock Roar: 4% of maximum health
    // more, once); Thunder Clap, Thunderbear's burst. Earth Shield healing the Hero: Stoneguard.
    void UrsocAbility(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_MANGLE_BEAR && target && target != player)
            Lasting(player, target, SPELL_URSOCS_MARK, URSOCS_MARK_MS);
        if (!GuardEffect(player))
            return;
        uint8 swipes = HasUrsocMarker(player, MOD_ROLLING_GUARD) ? ROLLING_TIMES : SWIPE_TIMES;
        if (firstRank == SPELL_SWIPE_BEAR && state.GuardSwipes < swipes && state.GuardSwipeAt != Now())
        {
            ++state.GuardSwipes;
            state.GuardSwipeAt = Now();
            GrowGuard(player, SWIPE_ADD_PCT);
        }
        if (firstRank == TankRunes::SPELL_EARTH_SHOCK)
        {
            Renew(player, SPELL_EARTHEN_FURY);
            if (HasUrsocMarker(player, MOD_EARTHSHOCK_ROAR) && !state.GuardShocked)
            {
                state.GuardShocked = true;
                GrowGuard(player, ROAR_ADD_PCT);
            }
        }
        if (firstRank == SPELL_THUNDER_CLAP && HasUrsocMarker(player, MOD_THUNDERBEAR))
            state.GuardThunder = true;
        if (firstRank == SPELL_EARTH_SHIELD_HEAL && HasUrsocMarker(player, MOD_STONEGUARD))
            state.GuardStone = true;
    }

    // The share of an enemy's damage the Hero takes: their Mangle mark's 5% less (Ursoc's Challenge 11%).
    float UrsocTakenShare(Player* player, Unit* attacker)
    {
        if (!attacker->HasAura(SPELL_URSOCS_MARK, player->GetGUID()))
            return 1.0f;
        return 1.0f - (HasUrsocMarker(player, MOD_URSOCS_CHALLENGE) ? CHALLENGE_PCT : MARK_LESS_PCT) / 100.0f;
    }

    // The guard out: it ends with Bear Form. Unbroken Champion: its end (used up or run out) releases the impact,
    // 125%.
    void GuardTick(Player* player)
    {
        State& state = StateOf(player);
        if (!state.GuardShield)
            return;
        AuraEffect* guard = GuardEffect(player);
        if (!InBearForm(player))
        {
            EndGuard(player);
            return;
        }
        bool ending = !guard || guard->GetBase()->GetDuration() <= GUARD_END_MS;
        if (!ending)
            return;
        if (HasUrsocMarker(player, MOD_UNBROKEN_CHAMPION) && !state.GuardReleased)
            Release(player, guard ? guard->GetAmount() : 0, UNBROKEN_CHAMPION, true);
        else if (!guard)
            EndGuard(player);
    }

    void ClearDruids(Player* player)
    {
        State& state = StateOf(player);
        state.Owls = 0;
        state.OwlCount = 0;
        state.ChosenCount = 0;
        ++state.SentinelGen;                        // ends a Sentinel's attacks
        state.SentinelUntil = 0;
        state.Feathers.clear();
        for (uint32 spell : { SPELL_SWIFT_JUDGMENT, SPELL_WATCHFUL_FLIGHT, SPELL_GUIDING_WINGS,
                              SPELL_GUIDING_WINGS_SPEED, SPELL_STEADY_ORBIT, SPELL_LUNAR_DOMINANCE,
                              SPELL_EARTHEN_FURY, SPELL_BEARS_MOMENTUM, SPELL_SHIELDING_ROOTS })
            player->RemoveAurasDueToSpell(spell);
        for (ObjectGuid guid : state.Marked)
            if (Unit* unit = ObjectAccessor::GetUnit(*player, guid))
            {
                unit->RemoveAurasDueToSpell(SPELL_SUNLIGHT, player->GetGUID());
                unit->RemoveAurasDueToSpell(SPELL_MOONLIGHT, player->GetGUID());
            }
        state.Marked.clear();
        state.BoltFlares.clear();
        state.ConvergenceFlares = 0;
        state.Eventides.clear();
        player->RemoveDynObject(SPELL_EVENTIDE);
        EndGuard(player);
    }


    // ---- The Duelist ------------------------------------------------------------------------------------------

    bool HasDuelistMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_DUELIST_MODIFIER_FIRST, modifier);
    }

    // A timed buff on the Hero (an earlier one replaced).
    void RenewFor(Player* player, uint32 spellId, int32 ms)
    {
        player->RemoveAurasDueToSpell(spellId);
        if (Aura* aura = player->AddAura(spellId, player))
        {
            aura->SetMaxDuration(ms);
            aura->SetDuration(ms);
        }
    }

    // A Sabre Slash's hit on its target, before it lands: Loaded Steel's 15% more (Powder and Steel 30%), Marked
    // Shot's 25% (both spent; Loaded Steel's second enemy after it lands).
    float SabreBonus(Player* player, Unit* /*target*/)
    {
        float bonus = 1.0f;
        State& state = StateOf(player);
        state.SabreSteel = player->HasAura(SPELL_LOADED_STEEL);
        if (state.SabreSteel)
        {
            player->RemoveAurasDueToSpell(SPELL_LOADED_STEEL);
            bonus *= HasDuelistMarker(player, MOD_POWDER_AND_STEEL) ? POWDER_AND_STEEL : LOADED_STEEL;
        }
        if (player->HasAura(SPELL_MARKED_SHOT))
        {
            player->RemoveAurasDueToSpell(SPELL_MARKED_SHOT);
            bonus *= MARKED_SHOT;
        }
        return bonus;
    }

    // A Sabre Slash that hit (damage, its target's, after its armor): every third (Quick Draw: second) readies
    // Opening Shot; Loaded Steel's, one more enemy within 5 yards for 40% (armor not taken again: 91399 ignores it,
    // hero_resources.cpp).
    void SabreSlash(Player* player, Unit* target, float damage)
    {
        State& state = StateOf(player);
        if (++state.SabreHits >= (HasDuelistMarker(player, MOD_QUICK_DRAW) ? QUICK_DRAW_EVERY : OPENING_EVERY))
        {
            state.SabreHits = 0;
            RenewFor(player, SPELL_OPENING_SHOT, OPENING_MS);
            Trace(player, "Opening Shot ready");
        }
        if (state.SabreSteel)
        {
            state.SabreSteel = false;
            for (Unit* enemy : EnemiesAround(player, target, SWEEPING_RADIUS))
                if (enemy != target)
                {
                    Strike(player, enemy, SPELL_SABRE_STRIKE, damage * LOADED_STEEL_SPLASH);
                    break;
                }
        }
    }

    // A Fire Blast hit: Loaded Powder, the next Pistol Shot within 8 sec explodes. (Arcane Powder answers Pistol
    // Shot itself, Arcane Shot's button while the rune is bound: FirePistol.)
    void DuelistStrike(Player* player, uint32 firstRank)
    {
        if (firstRank == SPELL_FIRE_BLAST)
            Renew(player, SPELL_LOADED_POWDER);
    }

    // Pistol Shot on its target: 110% of attack power (Heavy Caliber 40% more; Dead Aim, Arcane Powder) and a combo
    // point; Gunslinger, twice at 65%; Scattershot, a 10-yard cone, up to 3 more for half. Then Loaded Steel, the
    // powder's explosion, Storm Pistol, Marked Shot, Frozen Powder, Cut and Run, Efficient Duelist, Healing Powder,
    // Arcane Powder (the next Pistol Shot within 12 sec 25% more).
    void FirePistol(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        player->RemoveAurasDueToSpell(SPELL_OPENING_SHOT);
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK);
        float shot = ap * PISTOL_AP * (HasDuelistMarker(player, MOD_HEAVY_CALIBER) ? HEAVY_CALIBER : 1.0f);
        if (Aura* aim = player->GetAura(SPELL_DEAD_AIM))
        {
            shot *= 1.0f + 0.05f * float(aim->GetStackAmount());
            player->RemoveAurasDueToSpell(SPELL_DEAD_AIM);
        }
        if (player->HasAura(SPELL_ARCANE_POWDER))
        {
            player->RemoveAurasDueToSpell(SPELL_ARCANE_POWDER);
            shot *= ARCANE_POWDER;
        }
        if (HasDuelistMarker(player, MOD_GUNSLINGER))
        {
            Strike(player, target, SPELL_PISTOL_DAMAGE, shot * GUNSLINGER_SHARE);
            ObjectGuid guid = target->GetGUID();
            float second = shot * GUNSLINGER_SHARE;
            player->m_Events.AddEventAtOffset([player, guid, second]()
            {
                Unit* at = ObjectAccessor::GetUnit(*player, guid);
                if (player->IsInWorld() && Valid(player, at))
                    Strike(player, at, SPELL_PISTOL_DAMAGE, second);
            }, 250ms);
        }
        else
            Strike(player, target, SPELL_PISTOL_DAMAGE, shot);
        Trace(player, Acore::StringFormat("Pistol Shot for {}", int32(shot)));
        if (HasDuelistMarker(player, MOD_SCATTERSHOT))
        {
            Shape cone;
            cone.Cone = true;
            cone.From = player->GetPosition();
            cone.Facing = player->GetAbsoluteAngle(target);
            cone.Radius = SCATTER_REACH + player->GetExactDist2d(target);
            cone.Arc = SCATTER_ARC;
            std::size_t count = SCATTER_TARGETS;
            for (Unit* enemy : EnemiesIn(player, cone, SCATTER_TARGETS + 1))
                if (enemy != target && count)
                {
                    Strike(player, enemy, SPELL_PISTOL_DAMAGE, shot * SCATTER_SHARE);
                    --count;
                }
        }
        if (Knows(player, SPELL_SINISTER_STRIKE) || player->HasSpell(SPELL_SABRE_SLASH))
            Renew(player, SPELL_LOADED_STEEL);
        if (player->HasAura(SPELL_LOADED_POWDER))
        {
            player->RemoveAurasDueToSpell(SPELL_LOADED_POWDER);
            bool flame = HasDuelistMarker(player, MOD_FLAME_PISTOL);
            bool loaded = HasDuelistMarker(player, MOD_LOADED_POWDER);
            float blast = (ap * POWDER_AP + float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_FIRE)) * POWDER_SP)
                * player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, SPELL_SCHOOL_MASK_FIRE)
                * (flame ? FLAME_PISTOL : loaded ? LOADED_POWDER : 1.0f);
            for (Unit* enemy : EnemiesIn(player, Circle(target->GetPosition(), POWDER_RADIUS),
                flame || loaded ? LOADED_POWDER_TARGETS : POWDER_TARGETS))
                Strike(player, enemy, SPELL_POWDER_BLAST, blast);
        }
        if (HasDuelistMarker(player, MOD_STORM_PISTOL) && player->GetAuraOfRankedSpell(SPELL_LIGHTNING_SHIELD, me))
            Strike(player, target, SPELL_STORM_PISTOL,
                RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_SINISTER_STRIKE) * STORM_PISTOL_POWER);
        if (HasDuelistMarker(player, MOD_MARKED_SHOT) && target->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me))
            Renew(player, SPELL_MARKED_SHOT);
        if (HasDuelistMarker(player, MOD_FROZEN_POWDER) && target->HasAura(SPELL_FROST_FEVER, me)
            && Ready(state.FrozenPowderAt, FROZEN_POWDER_EVERY_MS))
        {
            state.FrozenPowderAt = Now();
            float frost = ap * FROZEN_POWDER_AP
                * player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, SPELL_SCHOOL_MASK_FROST);
            for (Unit* enemy : EnemiesIn(player, Circle(target->GetPosition(), FROZEN_POWDER_RADIUS),
                FROZEN_POWDER_TARGETS))
                Strike(player, enemy, SPELL_FROZEN_POWDER, frost);
        }
        if (HasDuelistMarker(player, MOD_CUT_AND_RUN))
            Renew(player, SPELL_CUT_AND_RUN);
        if (HasDuelistMarker(player, MOD_EFFICIENT_DUELIST) && Ready(state.EfficientAt, EFFICIENT_EVERY_MS))
        {
            state.EfficientAt = Now();
            player->ModifyPower(POWER_ENERGY, PISTOL_COST);
        }
        if (HasDuelistMarker(player, MOD_HEALING_POWDER) && Ready(state.HealingPowderAt, HEALING_POWDER_EVERY_MS)
            && player->GetAuraOfRankedSpell(SPELL_RENEW, me))
        {
            state.HealingPowderAt = Now();
            int32 heal = std::max<int32>(1, int32(RunePower(player, SPELL_SCHOOL_MASK_HOLY, SPELL_SINISTER_STRIKE,
                false) * HEALING_POWDER_POWER));
            Report(player, SPELL_HEALING_POWDER, 'H', heal);
            player->CastCustomSpell(player, SPELL_HEALING_POWDER, &heal, nullptr, nullptr, true);
        }
        if (HasDuelistMarker(player, MOD_ARCANE_POWDER))
            Renew(player, SPELL_ARCANE_POWDER);
        if (target->IsAlive())
            player->AddComboPoints(target, 1);
    }

    // Eviscerate with Opening Shot ready (as it is cast): the next Pistol Shot 10% more a combo point spent, 50% at
    // most (Between the Eyes 15%, 75%); Opening Shot stays.
    void DuelistEviscerate(Player* player, uint8 points)
    {
        bool eyes = HasDuelistMarker(player, MOD_BETWEEN_THE_EYES);
        float bonus = std::min(eyes ? EYES_MOST : EVISCERATE_MOST,
            (eyes ? EYES_STEP : EVISCERATE_STEP) * float(points));
        RenewFor(player, SPELL_DEAD_AIM, OPENING_MS);
        if (Aura* aim = player->GetAura(SPELL_DEAD_AIM))
            aim->SetStackAmount(uint8(std::max(1, int32(bonus * 20.0f + 0.5f))));
    }

    // The highest rank of Sinister Strike the Hero knows: Sabre Slash's (rank 1's copy) bonus on top of its own.
    int32 SabreRankBonus(Player* player)
    {
        SpellInfo const* first = sSpellMgr->GetSpellInfo(SPELL_SINISTER_STRIKE);
        if (!first)
            return 0;
        int32 base = first->Effects[EFFECT_0].CalcValue(player);
        for (SpellInfo const* rank = first->GetLastRankSpell(); rank; rank = rank->GetPrevRankSpell())
            if (player->HasSpell(rank->Id))
                return std::max(0, rank->Effects[EFFECT_0].CalcValue(player) - base);
        return 0;
    }

    // Broadside: 3 blasts at its target (45% of attack power plus 7% a combo point, to it and up to 7 within 8 yards
    // each), the last a great explosion.
    void FireBroadside(Player* player, Unit* target, uint8 points)
    {
        float blast = player->GetTotalAttackPowerValue(BASE_ATTACK) * (BROADSIDE_AP + BROADSIDE_AP_PER_POINT * points)
            * SchoolBonus(player, SPELL_SCHOOL_MASK_FIRE);
        uint32 blasts = BROADSIDE_BLASTS;
        Trace(player, Acore::StringFormat("Broadside: {} combo points, {} a blast", points, int32(blast)));
        ObjectGuid guid = target->GetGUID();
        for (uint32 i = 0; i < blasts; ++i)
            player->m_Events.AddEventAtOffset([player, guid, blast, i, blasts]()
            {
                Unit* at = ObjectAccessor::GetUnit(*player, guid);
                if (!player->IsInWorld() || !player->IsAlive() || !at || !at->IsInMap(player))
                    return;
                std::vector<Unit*> struck;
                if (Valid(player, at))
                    struck.push_back(at);
                for (Unit* enemy : EnemiesAround(player, at, BROADSIDE_RADIUS))
                    if (enemy != at && struck.size() < BROADSIDE_TARGETS)
                        struck.push_back(enemy);
                for (Unit* enemy : struck)
                    Strike(player, enemy, SPELL_BROADSIDE_BLAST, blast);
                if (i + 1 == blasts)
                    at->CastSpell(at, SPELL_BROADSIDE_LOOK, true);
            }, Milliseconds(i * BROADSIDE_SPACING_MS));
    }

    // The Duelist teaches Sabre Slash, Pistol Shot and Broadside while it is bound, each in place of an ability the
    // Hero knows (Sinister Strike, Arcane Shot, Rapid Fire: their buttons become the rune's); unbound, they go and
    // the buttons are the Hero's own again.
    // The Dawnbound Crusader teaches Dawn Vow in Beacon of Light's place; unbound, the vow is let go.
    void TeachDawn(Player* player, bool bound)
    {
        LegendaryRunes::ReplaceAbility(player, SPELL_DAWN_VOW, { SPELL_BEACON_OF_LIGHT }, bound);
        if (!bound)
            ClearVow(player);
    }

    void TeachDuelist(Player* player, bool bound)
    {
        LegendaryRunes::ReplaceAbility(player, SPELL_SABRE_SLASH, { SPELL_SINISTER_STRIKE }, bound);
        LegendaryRunes::ReplaceAbility(player, SPELL_PISTOL_SHOT, { SPELL_ARCANE_SHOT }, bound);
        LegendaryRunes::ReplaceAbility(player, SPELL_BROADSIDE, { SPELL_RAPID_FIRE }, bound);
    }

    // ---- The Stormbound Conduit: its charge and release --------------------------------------------------------

    // The Hero's power for the Conduit: the higher of their Nature spell power and attack power (a hybrid's attack
    // power counts), with their Nature damage bonuses (bonuses false: without, for the hits the core raises itself:
    // Lightning Bolt's and Earth Shock's own, their talents and glyphs on them too).
    float ConduitPower(Player* player, bool bonuses = true)
    {
        return std::max(float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_NATURE)),
            player->GetTotalAttackPowerValue(BASE_ATTACK)) * (bonuses ? SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE)
            : 1.0f);
    }

    uint8 ConduitMost(Player* player)
    {
        return HasStormMarker(player, MOD_OVERFLOW) ? OVERFLOW_MOST : CONDUIT_MOST;
    }

    uint8 Charges(Player* player)
    {
        AuraEffect* shield = Shield(player);
        return shield ? shield->GetBase()->GetCharges() : 0;
    }

    // Galvanize: a stack for each charge over 3 (none, or the option not chosen: gone).
    void Galvanize(Player* player)
    {
        uint8 charges = Charges(player);
        uint8 over = charges > CONDUIT_KEPT && HasStormMarker(player, MOD_GALVANIZE)
            && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT) ? charges - CONDUIT_KEPT : 0;
        Aura* aura = player->GetAura(SPELL_GALVANIZE);
        if (!over)
        {
            if (aura)
                player->RemoveAurasDueToSpell(SPELL_GALVANIZE);
            return;
        }
        if (!aura)
            aura = player->AddAura(SPELL_GALVANIZE, player);
        if (aura && aura->GetStackAmount() != over)
            aura->SetStackAmount(over);
    }

    // The enemy the Hero has selected (else the one they fight), if it can be struck: Reflux's mark.
    Unit* ConduitTarget(Player* player)
    {
        for (Unit* target : { player->GetSelectedUnit(), player->GetVictim() })
            if (target && target->IsAlive() && player->IsValidAttackTarget(target)
                && player->IsWithinDistInMap(target, REFLUX_RANGE))
                return target;
        return nullptr;
    }

    // Charges onto the Hero's Lightning Shield, up to 9 (Overflow 12); full, the next Earth Shock is free. Reflux:
    // each charge gained past full, 40% of their power at their target at once.
    void AddCharges(Player* player, uint8 count)
    {
        AuraEffect* shield = Shield(player);
        if (!shield || !count)
            return;
        Aura* aura = shield->GetBase();
        uint8 most = ConduitMost(player);
        uint32 before = aura->GetCharges(), total = before + count;
        uint8 charges = uint8(std::min<uint32>(most, total));
        if (charges > before)
        {
            aura->SetCharges(charges);
            if (charges >= most)
                Renew(player, SPELL_FULL_CHARGE);
        }
        uint32 past = total > most ? total - std::max<uint32>(before, most) : 0;
        if (past && HasStormMarker(player, MOD_REFLUX))
            if (Unit* target = ConduitTarget(player))
                Strike(player, target, SPELL_FULMINATION, ConduitPower(player, false) * REFLUX_POWER * float(past));
        Galvanize(player);
    }

    // One arc from the host to the enemy (back into the host: no bolt).
    void ArcTo(Player* player, Unit* host, Unit* enemy, uint32 spellId, float damage)
    {
        if (damage < 1.0f || !enemy->IsAlive())
            return;
        if (enemy != host)
            host->CastSpell(enemy, SPELL_STORMBOUND_ARC_VISUAL, true);
        Strike(player, enemy, spellId, damage);
    }

    // Lightning Bolt's (or Ball Lightning's) start: the Maelstrom Weapon stacks it begins with.
    void ConduitWatch(Player* player)
    {
        Aura* maelstrom = player->GetAura(SPELL_MAELSTROM_WEAPON);
        StateOf(player).MaelstromBefore = maelstrom ? maelstrom->GetStackAmount() : 0;
    }

    // Lightning Bolt cast (or Ball Lightning): its charges (Maelstrom Conduit: a Lightning Bolt's 2; Lightning Rod:
    // one more at a rodded target), twice as many cast instantly; Maelstrom Conduit, one more for each Maelstrom
    // Weapon stack it spent.
    void ConduitCast(Player* player, Spell const* spell, uint8 charges)
    {
        State& state = StateOf(player);
        bool maelstrom = HasStormMarker(player, MOD_MAELSTROM_CONDUIT);
        if (maelstrom && spell->GetSpellInfo()->GetFirstRankSpell()->Id == SPELL_LIGHTNING_BOLT)
            charges = MAELSTROM_CONDUIT_CHARGES;
        Unit* target = spell->m_targets.GetUnitTarget();
        if (target && HasStormMarker(player, MOD_LIGHTNING_ROD)
            && target->HasAura(SPELL_LIGHTNING_ROD, player->GetGUID()))
            charges += LIGHTNING_ROD_CHARGES;
        if (!spell->GetCastTime())
            charges *= 2;
        if (maelstrom)
        {
            Aura* stacks = player->GetAura(SPELL_MAELSTROM_WEAPON);
            uint8 left = stacks ? stacks->GetStackAmount() : 0;
            if (left < state.MaelstromBefore)
                charges += state.MaelstromBefore - left;
        }
        state.MaelstromBefore = 0;
        AddCharges(player, charges);
    }

    // Lightning Bolt's hit: the Conduit's arc, 20% to another enemy within 10 yards (Forked Conduit: 2 at 40%),
    // Overload.
    void ConduitBolt(Player* player, Unit* target, float hit)
    {
        bool forked = HasStormMarker(player, MOD_FORKED_CONDUIT);
        std::size_t count = forked ? 2 : 1;
        for (Unit* enemy : EnemiesAround(player, target, ARC_RANGE))
            if (enemy != target && count)
            {
                ArcTo(player, target, enemy, SPELL_STORMBOUND_ARC, hit * (forked ? FORKED_ARC : CONDUIT_ARC));
                --count;
            }
        if (HasStormMarker(player, MOD_OVERLOAD) && target->IsAlive() && roll_chance_f(OVERLOAD_CHANCE))
        {
            ArcTo(player, player, target, SPELL_STORMBOUND_ARC, hit * OVERLOAD_SHARE);
            AddCharges(player, 1);
        }
    }

    // Lightning Rod: Earth Shock's or Storm Lance's target marked for 6 sec.
    void LightningRod(Player* player, Unit* target)
    {
        if (HasStormMarker(player, MOD_LIGHTNING_ROD) && target->IsAlive())
            Lasting(player, target, SPELL_LIGHTNING_ROD, LIGHTNING_ROD_MS);
    }

    // Fulmination: Earth Shock releases every charge over 3 at its target, 25% of the Hero's power each, the strike
    // 8% stronger for each charge released; from a full shield (Full Charge) 50% more (Overflow 75%). Chain
    // Fulmination: 20% more, and 30% of it to 2 more within 10 yards; Aftershock: 40% of it again over 6 sec on its
    // target; Static Surge. Storm Lance (lance) holds the charges: 20% of power and 10% of power a charge held on
    // its target, a quarter of that to the others in its line (up to 4), nothing released.
    void Fulminate(Player* player, Unit* target, bool lance)
    {
        if (!target)
            return;
        AuraEffect* shield = Shield(player);
        uint8 held = shield ? shield->GetBase()->GetCharges() : 0;
        float power = ConduitPower(player, false);
        if (lance)
        {
            float hit = power * (LANCE_POWER + LANCE_A_CHARGE * float(held));
            Shape line;
            line.From = player->GetPosition();
            line.To = Toward(line.From, player->GetAngle(target), LANCE_LENGTH);
            line.HalfWidth = STORM_LANCE_HALF_WIDTH;
            std::vector<Unit*> struck = EnemiesIn(player, line, STORM_LANCE_TARGETS);
            struck.erase(std::remove(struck.begin(), struck.end(), target), struck.end());
            if (struck.size() >= STORM_LANCE_TARGETS)
                struck.pop_back();
            StrikeAs(player, target, SPELL_STORM_LANCE_HIT, hit, TankRunes::SPELL_EARTH_SHOCK);
            for (Unit* enemy : struck)
                Strike(player, enemy, SPELL_STORM_LANCE_HIT, hit * LANCE_OTHERS);
            LightningRod(player, target);
            return;
        }
        uint8 released = held > CONDUIT_KEPT ? held - CONDUIT_KEPT : 0;
        if (!released)
            return;
        float full = held >= ConduitMost(player) ? (HasStormMarker(player, MOD_OVERFLOW) ? OVERFLOW_FULL : FULL_CHARGE)
            : 1.0f;
        bool chain = HasStormMarker(player, MOD_CHAIN_FULMINATION);
        float hit = power * FULMINATION_POWER * float(released) * (1.0f + FULMINATION_STEP * float(released)) * full
            * (chain ? CHAIN_FULMINATION : 1.0f);
        Strike(player, target, SPELL_FULMINATION, hit);
        if (AuraEffect* kept = Shield(player))
            kept->GetBase()->SetCharges(CONDUIT_KEPT);
        Galvanize(player);
        Trace(player, Acore::StringFormat("Fulmination releases {} charges for {}", released, int32(hit)));
        if (chain)
        {
            std::size_t count = CHAIN_FULMINATION_ARCS;
            for (Unit* enemy : EnemiesAround(player, target, ARC_RANGE))
                if (count && enemy != target)
                {
                    ArcTo(player, target, enemy, SPELL_FULMINATION, hit * CHAIN_FULMINATION_SHARE);
                    --count;
                }
        }
        if (HasStormMarker(player, MOD_CONDUIT_AFTERSHOCK) && target->IsAlive())
            AddDot(player, target, SPELL_CONDUIT_AFTERSHOCK, hit * CONDUIT_AFTERSHOCK_SHARE, CONDUIT_AFTERSHOCK_MS);
        if (HasStormMarker(player, MOD_STATIC_SURGE) && released >= STATIC_SURGE_CHARGES)
            Renew(player, SPELL_STATIC_SURGE);
    }

    // Ball Lightning: a slow orb toward the bolt's target, re-aimed as it zaps.
    void BallFly(Player* player, Creature* orb, Position to)
    {
        float z = to.GetPositionZ();
        player->UpdateGroundPositionZ(to.GetPositionX(), to.GetPositionY(), z);
        to.m_positionZ = z + BALL_HEIGHT;
        orb->GetMotionMaster()->MovePoint(0, to, FORCED_MOVEMENT_NONE, BALL_SPEED, false);
    }

    void LoosenBall(Player* player, Unit* victim)
    {
        float angle = player->GetAngle(victim);
        Position at = Toward(player->GetPosition(), angle, 1.5f);
        at.m_positionZ = player->GetPositionZ() + BALL_HEIGHT;
        TempSummon* orb = SummonFlier(player, NPC_BALL_LIGHTNING, at, BALL_MOST_MS + 1000, SPELL_SPARK_VISUAL);
        if (!orb)
            return;
        State::Ball ball;
        ball.Orb = orb->GetGUID();
        ball.Victim = victim->GetGUID();
        ball.Until = Now() + BALL_MOST_MS;
        ball.Power = std::max(ConduitPower(player, false),
            RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_LIGHTNING_BOLT, false));
        StateOf(player).Balls.push_back(ball);
        BallFly(player, orb, victim->GetPosition());
    }

    // Each orb: a zap every 0.5 sec at the nearest enemy within 8 yards of it; reaching its victim (or its time up,
    // or the victim gone), it bursts on it and, for half, on every other enemy within 8 yards.
    void BallTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        for (auto itr = state.Balls.begin(); itr != state.Balls.end();)
        {
            Creature* orb = ObjectAccessor::GetCreature(*player, itr->Orb);
            if (!orb || !player->IsAlive() || !player->IsInWorld() || orb->GetMap() != player->GetMap())
            {
                Dismiss(player, itr->Orb);
                itr = state.Balls.erase(itr);
                continue;
            }
            Unit* victim = ObjectAccessor::GetUnit(*player, itr->Victim);
            bool lost = !victim || !victim->IsAlive() || !player->IsValidAttackTarget(victim);
            if (lost || Now() >= itr->Until
                || orb->GetExactDist2d(victim) <= BALL_REACHED + victim->GetCombatReach())
            {
                // Its main hit (on its victim, else the first it bursts on) counts as Lightning Bolt.
                std::vector<Unit*> struck = EnemiesIn(player, Circle(orb->GetPosition(), BALL_RADIUS), BALL_TARGETS);
                Unit* main = std::find(struck.begin(), struck.end(), victim) != struck.end() ? victim
                    : struck.empty() ? nullptr : struck.front();
                for (Unit* enemy : struck)
                    if (enemy == main)
                        StrikeAs(player, enemy, SPELL_BALL_LIGHTNING_BURST, itr->Power * BALL_BURST,
                            SPELL_LIGHTNING_BOLT);
                    else
                        Strike(player, enemy, SPELL_BALL_LIGHTNING_BURST, itr->Power * BALL_BURST * BALL_OTHERS);
                Dismiss(player, itr->Orb);
                itr = state.Balls.erase(itr);
                continue;
            }
            itr->Timer += diff;
            if (itr->Timer >= BALL_ZAP_MS)
            {
                itr->Timer -= BALL_ZAP_MS;
                std::vector<Unit*> near = EnemiesAround(player, orb, BALL_RADIUS);
                if (!near.empty())
                    ArcTo(player, orb, near.front(), SPELL_BALL_LIGHTNING_ZAP, itr->Power * BALL_ZAP);
                BallFly(player, orb, victim->GetPosition());
            }
            ++itr;
        }
    }

    // Every update with the rune: Galvanize kept to the charges; Storm Battery's charge every 3 sec in combat;
    // Static Field's zap.
    void ConduitTick(Player* player, uint32 diff)
    {
        Galvanize(player);
        State& state = StateOf(player);
        if (HasStormMarker(player, MOD_STORM_BATTERY))
        {
            state.BatteryTimer = player->IsInCombat() ? state.BatteryTimer + diff : 0;
            if (state.BatteryTimer >= STORM_BATTERY_MS)
            {
                state.BatteryTimer -= STORM_BATTERY_MS;
                AddCharges(player, 1);
            }
        }
        if (!HasStormMarker(player, MOD_STATIC_FIELD))
            return;
        state.StaticFieldTimer += diff;
        if (state.StaticFieldTimer < STATIC_FIELD_MS || Charges(player) < STATIC_FIELD_CHARGES
            || !player->IsInCombat())
            return;
        for (Unit* enemy : EnemiesAround(player, player, STATIC_FIELD_RANGE))
        {
            state.StaticFieldTimer = 0;
            ArcTo(player, player, enemy, SPELL_STORMBOUND_ARC, ConduitPower(player) * STATIC_FIELD_POWER);
            return;
        }
    }

    // The Hero's own hits with the rune: Lightning Bolt (the Conduit's arc), Chain Lightning (Supercharge, a charge
    // an enemy it hits; its own 2 come as it is cast), Earth Shock (Lightning Rod, Fulmination).
    void ConduitHit(Player* player, Unit* target, uint32 firstRank, float damage)
    {
        if (!player->IsValidAttackTarget(target))
            return;
        if (firstRank == SPELL_LIGHTNING_BOLT && damage > 0.0f)
            ConduitBolt(player, target, damage);
        else if (firstRank == SPELL_CHAIN_LIGHTNING && HasStormMarker(player, MOD_SUPERCHARGE))
            AddCharges(player, SUPERCHARGE_CHARGES);
        else if (firstRank == TankRunes::SPELL_EARTH_SHOCK)
        {
            LightningRod(player, target);
            Fulminate(player, target, false);
        }
    }

    // Ball Lightning and Storm Lance in Lightning Bolt's and Earth Shock's places while the rune is bound with them.
    void TeachConduit(Player* player, bool bound)
    {
        LegendaryRunes::ReplaceAbility(player, SPELL_BALL_LIGHTNING, { SPELL_LIGHTNING_BOLT },
            bound && HasStormMarker(player, MOD_BALL_LIGHTNING));
        LegendaryRunes::ReplaceAbility(player, SPELL_STORM_LANCE, { TankRunes::SPELL_EARTH_SHOCK },
            bound && HasStormMarker(player, MOD_STORM_LANCE));
    }

    // ---- The Stormreaver --------------------------------------------------------------------------------------

    bool HasStormreaverMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_STORMREAVER_MODIFIER_FIRST, modifier);
    }

    // Thunderbomb and Magma Breaker in Stormstrike's and Lava Lash's places while the rune is bound with them.
    void TeachStormreaver(Player* player, bool bound)
    {
        LegendaryRunes::ReplaceAbility(player, SPELL_THUNDERBOMB, { SPELL_STORMSTRIKE },
            bound && HasStormreaverMarker(player, MOD_THUNDERBOMB));
        LegendaryRunes::ReplaceAbility(player, SPELL_MAGMA_BREAKER, { SPELL_LAVA_LASH },
            bound && HasStormreaverMarker(player, MOD_MAGMA_BREAKER));
    }

    // The Stormfront option: Stormstrike or Lava Lash raises it for 16 sec (a refresh keeps its pulse timer).
    void RaiseStormfront(Player* player)
    {
        if (Aura* storm = player->GetAura(SPELL_STORMFRONT, player->GetGUID()))
        {
            storm->SetMaxDuration(STORMFRONT_MS);
            storm->SetDuration(STORMFRONT_MS);
            return;
        }
        StateOf(player).StormfrontTimer = 0;
        RenewFor(player, SPELL_STORMFRONT, STORMFRONT_MS);
    }

    // A pulse every 2 sec: 15% of attack power as Nature damage to up to 5 enemies within 8 yards.
    void StormfrontTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (!player->HasAura(SPELL_STORMFRONT, player->GetGUID()))
        {
            state.StormfrontTimer = 0;
            return;
        }
        state.StormfrontTimer += diff;
        if (state.StormfrontTimer < STORM_PULSE_MS)
            return;
        state.StormfrontTimer -= STORM_PULSE_MS;
        float pulse = player->GetTotalAttackPowerValue(BASE_ATTACK) * STORM_PULSE_AP
            * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE);
        for (Unit* enemy : EnemiesIn(player, Circle(player->GetPosition(), STORM_RADIUS), STORM_TARGETS))
            Strike(player, enemy, SPELL_STORMFRONT_PULSE, pulse);
    }

    // An arc of the rune's lightning from one enemy to another (Chain Lightning's bolt between them).
    void StormArc(Player* player, Unit* from, Unit* to, uint32 spellId, float amount)
    {
        from->CastSpell(to, SPELL_STORMBOUND_ARC_VISUAL, true);
        Strike(player, to, spellId, amount);
    }

    // A discharge of Lightning Shield at the target: the shield's rank's damage, a third of spell power and 10% of
    // attack power (Violent Grounding: half again to up to 3 more within 8 yards).
    void Discharge(Player* player, Unit* target, AuraEffect* shield)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(sSpellMgr->GetSpellWithRank(SPELL_LIGHTNING_SHIELD_DAMAGE,
            shield->GetSpellInfo()->GetRank()));
        float discharge = float(info ? info->Effects[EFFECT_0].CalcValue(player) : 0)
            + float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_NATURE)) * DISCHARGE_SP
            + player->GetTotalAttackPowerValue(BASE_ATTACK) * DISCHARGE_AP;
        discharge *= SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE);
        Strike(player, target, SPELL_STORM_DISCHARGE, discharge);
        Trace(player, Acore::StringFormat("Lightning Shield discharges for {}", int32(discharge)));
        if (!HasStormreaverMarker(player, MOD_VIOLENT_GROUNDING))
            return;
        std::size_t count = GROUNDING_TARGETS;
        for (Unit* enemy : EnemiesAround(player, target, GROUNDING_RADIUS))
            if (enemy != target && count)
            {
                StormArc(player, target, enemy, SPELL_STORM_DISCHARGE, discharge * GROUNDING_SHARE);
                --count;
            }
    }

    // A melee ability's hit, with Lightning Shield up: a discharge at its target, once a second (no charge spent).
    void StormDischarge(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        AuraEffect* shield = Shield(player);
        if (!shield || !Ready(state.LastDischarge, DISCHARGE_EVERY_MS))
            return;
        state.LastDischarge = Now();
        Discharge(player, target, shield);
    }

    // Static Strikes: up to 3 of the shield's charges, never its last, each a discharge.
    void StaticStrikes(Player* player, Unit* target)
    {
        AuraEffect* shield = Shield(player);
        if (!shield)
            return;
        uint8 charges = shield->GetBase()->GetCharges();
        uint8 count = std::min<uint8>(STATIC_STRIKES, charges > 1 ? charges - 1 : 0);
        for (uint8 i = 0; i < count && target->IsAlive(); ++i)
            Discharge(player, target, shield);
        if (count)
        {
            shield->GetBase()->SetCharges(charges - count);
            Galvanize(player);
        }
    }

    // A reset (Stormbringer's, or a Flame Shock tick's): Ride the Lightning, Maelstrom.
    void StormReset(Player* player)
    {
        if (HasStormreaverMarker(player, MOD_RIDE_THE_LIGHTNING))
            RenewFor(player, SPELL_RIDE_THE_LIGHTNING, RIDE_MS);
        if (!HasStormreaverMarker(player, MOD_MAELSTROM))
            return;
        if (Aura* maelstrom = player->GetAura(SPELL_MAELSTROM_WEAPON))
            maelstrom->ModStackAmount(MAELSTROM_STACKS);
        else if (Aura* fresh = player->AddAura(SPELL_MAELSTROM_WEAPON, player))
            fresh->ModStackAmount(MAELSTROM_STACKS - 1);
    }

    // The cooldown of the Hero's rank of a spell and of the rune's replacement for it, gone: whether one was cooling.
    bool ResetCooldown(Player* player, uint32 firstRank, uint32 replacement)
    {
        bool cooling = false;
        for (uint32 id : { KnownRank(player, firstRank), replacement })
            if (id && player->HasSpellCooldown(id))
            {
                player->RemoveSpellCooldown(id, true);
                cooling = true;
            }
        return cooling;
    }

    // Stormbringer: a melee swing's 20% chance (Overcharge 35%) to reset Stormstrike, the next one free.
    void Stormbringer(Player* player)
    {
        float chance = HasStormreaverMarker(player, MOD_OVERCHARGE) ? OVERCHARGE_CHANCE : STORMBRINGER_CHANCE;
        if (!roll_chance_f(chance) || !ResetCooldown(player, SPELL_STORMSTRIKE, SPELL_THUNDERBOMB))
            return;
        Renew(player, SPELL_STORMBRINGER);
        StormReset(player);
    }

    // A tick of the Hero's Flame Shock: a 25% chance (Hot Hand 50%) to reset Lava Lash, 1.5 sec apart.
    void LavaReset(Player* player)
    {
        State& state = StateOf(player);
        bool hot = HasStormreaverMarker(player, MOD_HOT_HAND);
        if (!Ready(state.LavaResetAt, LAVA_RESET_EVERY_MS) || !roll_chance_f(hot ? HOT_HAND_CHANCE : LAVA_RESET_CHANCE)
            || !ResetCooldown(player, SPELL_LAVA_LASH, SPELL_MAGMA_BREAKER))
            return;
        state.LavaResetAt = Now();
        state.HotHandReset = hot;
        StormReset(player);
    }

    // Tempo: alternating Stormstrike (1) and Lava Lash (2), a stack each time (up to 5).
    void Tempo(Player* player, uint8 which)
    {
        if (!HasStormreaverMarker(player, MOD_TEMPO))
            return;
        State& state = StateOf(player);
        bool alternated = state.TempoLast && state.TempoLast != which;
        state.TempoLast = which;
        if (!alternated)
            return;
        if (Aura* tempo = player->GetAura(SPELL_TEMPO))
            tempo->ModStackAmount(1);
        else
            player->AddAura(SPELL_TEMPO, player);
    }

    // No other enemy within 8 yards of the target (Eye of the Tempest).
    bool Lone(Player* player, Unit* target)
    {
        for (Unit* enemy : EnemiesAround(player, target, EYE_RADIUS))
            if (enemy != target)
                return false;
        return true;
    }

    // Stormstrike (or Thunderbomb's burst) has struck these, its target first: each Stormstruck, Molten Charge,
    // Tempo, the Stormfront; Static Strikes and Echoing Strike at its target.
    void Stormstruck(Player* player, std::vector<Unit*> const& struck)
    {
        State& state = StateOf(player);
        uint32 now = Now();
        for (auto itr = state.Stormstruck.begin(); itr != state.Stormstruck.end();)
            itr = now - itr->second >= STORMSTRUCK_MS ? state.Stormstruck.erase(itr) : std::next(itr);
        for (Unit* enemy : struck)
            state.Stormstruck[enemy->GetGUID()] = now;
        RenewFor(player, SPELL_MOLTEN_CHARGE, MOLTEN_CHARGE_MS);
        Tempo(player, 1);
        if (HasStormreaverMarker(player, MOD_STORMFRONT))
            RaiseStormfront(player);
        if (struck.empty())
            return;
        Unit* target = struck.front();
        if (HasStormreaverMarker(player, MOD_STATIC_STRIKES))
            StaticStrikes(player, target);
        if (!HasStormreaverMarker(player, MOD_ECHOING_STRIKE) || state.LastStormstrike <= 0.0f)
            return;
        float echo = state.LastStormstrike * ECHOING_SHARE;
        ObjectGuid guid = target->GetGUID();
        for (uint32 i = 1; i <= ECHOING_STRIKES; ++i)
            player->m_Events.AddEventAtOffset([player, guid, echo]()
            {
                Unit* enemy = player->IsInWorld() && player->IsAlive() ? ObjectAccessor::GetUnit(*player, guid)
                    : nullptr;
                if (enemy && enemy->IsAlive() && player->IsValidAttackTarget(enemy))
                    Strike(player, enemy, SPELL_ECHOING_STRIKE, echo);
            }, Milliseconds(i * ECHOING_EVERY_MS));
    }

    // Thunderbomb landed on the target: after its fuse, a burst of 65% of weapon damage as Nature on every enemy
    // within 8 yards of where it landed (the core raising it as it does Stormstrike's hits: their talents and glyphs
    // too), each wearing Stormstrike's mark if the Hero knows it; the hit on its target counts as Stormstrike's.
    void ThrowThunderbomb(Player* player, Unit* target)
    {
        Position at = target->GetPosition();
        ObjectGuid primary = target->GetGUID();
        float blast = float(player->CalculateDamage(BASE_ATTACK, true, true)) * THUNDERBOMB_WEAPON;
        player->m_Events.AddEventAtOffset([player, at, primary, blast]()
        {
            if (!player->IsInWorld() || !player->IsAlive())
                return;
            std::vector<Unit*> struck = EnemiesIn(player, Circle(at, THUNDERBOMB_RADIUS), THUNDERBOMB_TARGETS);
            Unit* first = ObjectAccessor::GetUnit(*player, primary);
            auto itr = std::find(struck.begin(), struck.end(), first);
            if (itr != struck.end())
                std::rotate(struck.begin(), itr, itr + 1);
            if (!struck.empty())
                player->CastSpell(struck.front(), SPELL_THUNDERBOMB_BURST_LOOK, true);
            uint32 mark = KnownRank(player, SPELL_STORMSTRIKE);
            for (Unit* enemy : struck)
            {
                if (mark)
                    player->AddAura(mark, enemy);
                if (enemy == struck.front())
                    StrikeAs(player, enemy, SPELL_THUNDERBOMB_BLAST, blast, SPELL_STORMSTRIKE_MAIN_HAND);
                else
                    Strike(player, enemy, SPELL_THUNDERBOMB_BLAST, blast);
            }
            StateOf(player).LastStormstrike = blast;
            Stormstruck(player, struck);
        }, Milliseconds(THUNDERBOMB_FUSE_MS));
    }

    // Lava Lash's Flametongue bonus (25%, its glyph's more) with Flametongue on the Hero's weapon. Lava Lash strikes
    // with any weapon (the main hand's: hero_resources.cpp), but the core raises it only with something in the
    // off-hand (spell_sha_lava_lash): without one (a two-hander) the bonus is added here. whole: the bonus whatever
    // the off-hand holds (Magma Breaker, which the core never raises).
    float LavaLashFlametongue(Player* player, bool whole)
    {
        if (!whole && player->GetItemByPos(INVENTORY_SLOT_BAG_0, EQUIPMENT_SLOT_OFFHAND))
            return 1.0f;                            // the core's own
        SpellInfo const* lash = sSpellMgr->GetSpellInfo(SPELL_LAVA_LASH);
        if (!lash || !player->GetAuraEffect(SPELL_AURA_DUMMY, SPELLFAMILY_SHAMAN, FLAMETONGUE_FAMILY_FLAG, 0, 0))
            return 1.0f;
        int32 more = lash->Effects[EFFECT_1].CalcValue(player);
        player->ApplySpellMod(SPELL_LAVA_LASH, SPELLMOD_EFFECT2, more);
        return 1.0f + more / 100.0f;
    }

    // Lava Lash's (or Magma Breaker's) damage: Molten Charge's 40% more, Hot Hand's 25% (each spent).
    float LavaLashMultiplier(Player* player)
    {
        State& state = StateOf(player);
        float more = 1.0f;
        if (player->HasAura(SPELL_MOLTEN_CHARGE))
        {
            player->RemoveAurasDueToSpell(SPELL_MOLTEN_CHARGE);
            more *= MOLTEN_CHARGE;
        }
        if (state.HotHandReset)
        {
            state.HotHandReset = false;
            more *= HOT_HAND;
        }
        return more;
    }

    // The Hero's Flame Shock onto each of these that has none of theirs, for the time it has left.
    void SpreadFlameShock(Player* player, Aura* shock, std::vector<Unit*> const& onto)
    {
        int32 left = shock->GetDuration();
        for (Unit* other : onto)
            if (!other->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID()))
                if (Aura* spread = player->AddAura(shock->GetId(), other))
                {
                    spread->SetMaxDuration(left);
                    spread->SetDuration(left);
                }
    }

    // Lava Lash (target) or Magma Breaker (no target) has struck these: Tempo, the Stormfront, Eruption at the first
    // Stormstruck of them; at Lava Lash's target, Molten Spread, White-Hot, Cinder Echo (those two a share of
    // theirs on each other enemy the Eruption hit).
    void LavaLashed(Player* player, std::vector<Unit*> const& struck, Unit* target)
    {
        State& state = StateOf(player);
        Tempo(player, 2);
        if (HasStormreaverMarker(player, MOD_STORMFRONT))
            RaiseStormfront(player);
        std::vector<Unit*> erupted;
        for (Unit* enemy : struck)
        {
            auto itr = state.Stormstruck.find(enemy->GetGUID());
            if (itr == state.Stormstruck.end() || Now() - itr->second >= STORMSTRUCK_MS)
                continue;
            float eruption = player->GetTotalAttackPowerValue(BASE_ATTACK) * ERUPTION_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE);
            Shape around = Circle(enemy->GetPosition(), STORM_ERUPTION_RADIUS);
            erupted = EnemiesIn(player, around, STORM_ERUPTION_TARGETS);
            for (Unit* other : erupted)
                Strike(player, other, SPELL_ERUPTION, eruption);
            break;
        }
        if (!target || !target->IsAlive())
            return;
        if (HasStormreaverMarker(player, MOD_MOLTEN_SPREAD))
            if (Aura* shock = target->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID()))
            {
                std::vector<Unit*> near = EnemiesAround(player, target, SPREAD_RANGE);
                near.erase(std::remove(near.begin(), near.end(), target), near.end());
                if (near.size() > SPREAD_TARGETS)
                    near.resize(SPREAD_TARGETS);
                SpreadFlameShock(player, shock, near);
            }
        erupted.erase(std::remove(erupted.begin(), erupted.end(), target), erupted.end());
        if (HasStormreaverMarker(player, MOD_WHITE_HOT))
        {
            float burn = player->GetTotalAttackPowerValue(BASE_ATTACK) * WHITE_HOT_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_FIRE);
            AddDot(player, target, SPELL_WHITE_HOT_BURN, burn, WHITE_HOT_MS);
            for (Unit* other : erupted)
                if (other->IsAlive())
                    AddDot(player, other, SPELL_WHITE_HOT_BURN, burn * WHITE_HOT_SPLASH, WHITE_HOT_MS);
        }
        if (HasStormreaverMarker(player, MOD_CINDER_ECHO) && state.LastStormstrike > 0.0f)
        {
            float echo = state.LastStormstrike * CINDER_SHARE;
            Strike(player, target, SPELL_CINDER_ECHO, echo);
            for (Unit* other : erupted)
                if (other->IsAlive())
                    Strike(player, other, SPELL_CINDER_ECHO, echo * CINDER_SPLASH);
        }
    }

    // Magma Breaker: a 10 yard cone before the Hero, 35% of weapon damage as Fire to up to 8 (their target first;
    // the core raising it as it does Lava Lash: its talents and glyphs too; the hit on it counts as Lava Lash's), the
    // Hero's Flame Shock on any of them spread to all.
    void MagmaBreaker(Player* player)
    {
        Shape cone;
        cone.Cone = true;
        cone.From = player->GetPosition();
        cone.Facing = player->GetOrientation();
        cone.Radius = MAGMA_RANGE;
        cone.Arc = MAGMA_HALF_ARC;
        std::vector<Unit*> struck = EnemiesIn(player, cone, MAGMA_TARGETS);
        auto itr = std::find(struck.begin(), struck.end(), player->GetSelectedUnit());
        if (itr != struck.end())
            std::rotate(struck.begin(), itr, itr + 1);
        float hit = float(player->CalculateDamage(BASE_ATTACK, true, true)) * MAGMA_WEAPON * LavaLashMultiplier(player)
            * LavaLashFlametongue(player, true);
        Aura* shock = nullptr;
        for (Unit* enemy : struck)
        {
            if (enemy == struck.front())
                StrikeAs(player, enemy, SPELL_MAGMA_BREAKER_HIT, hit, SPELL_LAVA_LASH);
            else
                Strike(player, enemy, SPELL_MAGMA_BREAKER_HIT, hit);
            if (!shock)
                shock = enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID());
        }
        if (shock)
            SpreadFlameShock(player, shock, struck);
        LavaLashed(player, struck, nullptr);
    }

    // ---- Ember's Wrath and Whitefang ---------------------------------------------------------------------

    bool HasEmbersMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_EMBERS_MODIFIER_FIRST, modifier);
    }

    bool HasWhitefangMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_WHITEFANG_MODIFIER_FIRST, modifier);
    }

    // The first rank of a spell (itself when it has no ranks).
    uint32 FirstRank(SpellInfo const* info)
    {
        return info ? info->GetFirstRankSpell()->Id : 0;
    }

    // The target bleeds from the Hero's own Rake or Rip.
    bool HasOwnRakeOrRip(Player* player, Unit* target)
    {
        for (auto const& [id, application] : target->GetAppliedAuras())
        {
            Aura const* aura = application->GetBase();
            uint32 first = FirstRank(aura->GetSpellInfo());
            if (aura->GetCasterGUID() == player->GetGUID()
                && (first == SPELL_RAKE || first == SPELL_RIP || first == SPELL_BLAZING_BLEED))
                return true;
        }
        return false;
    }

    bool HasCinderWound(Player* player, Unit* target)
    {
        return target->HasAura(SPELL_CINDER_WOUND, player->GetGUID())
            || target->HasAura(SPELL_CINDER_WOUND_SPREAD, player->GetGUID());
    }

    // A fresh Cinder Wound's whole damage: 70% of attack power plus 100% of spell power (Cinderclaw 30% more;
    // Living Flame 15% more).
    float CinderFresh(Player* player)
    {
        float fresh = player->GetTotalAttackPowerValue(BASE_ATTACK) * CINDER_AP
            + float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_FIRE)) * CINDER_SP;
        fresh *= SchoolBonus(player, SPELL_SCHOOL_MASK_FIRE);
        if (HasEmbersMarker(player, MOD_CINDERCLAW))
            fresh *= CINDERCLAW;
        else if (HasEmbersMarker(player, MOD_LIVING_FLAME))
            fresh *= LIVING_FLAME;
        return fresh;
    }

    int32 CinderMs(Player* /*player*/)
    {
        return CINDER_MS;
    }

    // The Hero's Cinder Wound on the unit (the first's, else a spread one; nullptr none).
    Aura* CinderAura(Player* player, Unit* target)
    {
        if (Aura* wound = target->GetAura(SPELL_CINDER_WOUND, player->GetGUID()))
            return wound;
        return target->GetAura(SPELL_CINDER_WOUND_SPREAD, player->GetGUID());
    }

    // What is left of the Hero's Cinder Wound there spreads to up to count enemies within 8 yards without one, for
    // its remaining time (share of it).
    void SpreadCinder(Player* player, Unit* from, std::size_t count, float share)
    {
        Aura* wound = CinderAura(player, from);
        if (!wound)
            return;
        float left = DotLeft(player, from, wound->GetId()) * share;
        int32 ms = wound->GetDuration();
        if (left <= 0.0f || ms <= 0)
            return;
        for (Unit* enemy : EnemiesAround(player, from, EMBER_SPREAD_RANGE))
            if (enemy != from && count && !HasCinderWound(player, enemy))
            {
                AddDot(player, enemy, SPELL_CINDER_WOUND_SPREAD, left, ms);
                --count;
            }
    }

    // Fire Blast landed: it ignites the Hero's Rake or Rip victim (Ashen Renewal: 10 Energy, 8 sec apart); on their
    // Flame Shock target with the wound, it spreads (Firestorm Pounce: to 3). Ember Rush: speed, and the next Shred
    // 10 Energy back; Frozen Embers on their Frost Fever target; Healing Flame on a bleeding one in their
    // Rejuvenation.
    void CatFireBlast(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (HasEmbersMarker(player, MOD_EMBER_RUSH))
        {
            RenewFor(player, SPELL_FLAMEBOUND, EMBER_RUSH_MS);
            RenewFor(player, SPELL_FLAMEBOUND_DISCOUNT, EMBER_RUSH_DISCOUNT_MS);
        }
        if (HasEmbersMarker(player, MOD_FROZEN_EMBERS) && target->HasAura(SPELL_FROST_FEVER, me)
            && Ready(state.FrozenEmbersAt, FROZEN_EMBERS_EVERY_MS))
        {
            state.FrozenEmbersAt = Now();
            Strike(player, target, SPELL_FROZEN_EMBERS, player->GetTotalAttackPowerValue(BASE_ATTACK)
                * FROZEN_EMBERS_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST));
        }
        bool bleeding = target->HasAuraWithMechanic(1ULL << MECHANIC_BLEED);
        if (HasEmbersMarker(player, MOD_HEALING_FLAME) && bleeding
            && Ready(state.HealingFlameAt, HEALING_FLAME_EVERY_MS)
            && player->GetAuraOfRankedSpell(SPELL_REJUVENATION, me))
        {
            state.HealingFlameAt = Now();
            int32 heal = std::max<int32>(1, int32(player->CountPctFromMaxHealth(int32(HEALING_FLAME_PCT))));
            Report(player, SPELL_HEALING_FLAME, 'H', heal);
            player->CastCustomSpell(player, SPELL_HEALING_FLAME, &heal, nullptr, nullptr, true);
        }
        if (target->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me) && HasCinderWound(player, target)
            && Ready(state.FlameSpreadAt, FLAME_SPREAD_EVERY_MS))
        {
            state.FlameSpreadAt = Now();
            SpreadCinder(player, target, HasEmbersMarker(player, MOD_FIRESTORM_POUNCE) ? FIRESTORM_TARGETS : 1, 1.0f);
        }
        if (!target->IsAlive() || !HasOwnRakeOrRip(player, target))
            return;
        float fresh = CinderFresh(player);
        AddDot(player, target, SPELL_CINDER_WOUND, fresh, CinderMs(player));
        // A new wound, Ferocious Bite's 5 sec its own again (a refreshed aura keeps its longer maximum: Lasting).
        if (Aura* wound = target->GetAura(SPELL_CINDER_WOUND, me))
            wound->SetMaxDuration(CinderMs(player));
        Trace(player, Acore::StringFormat("Cinder Wound: {} over {} sec", int32(fresh), CinderMs(player) / 1000));
        if (HasEmbersMarker(player, MOD_ASHEN_RENEWAL) && Ready(state.AshenRenewalAt, ASHEN_EVERY_MS))
        {
            state.AshenRenewalAt = Now();
            player->ModifyPower(POWER_ENERGY, ASHEN_ENERGY);
        }
    }

    // Wildfire Swipe: Swipe with a Cinder Wound in its reach spreads half of what is left of it to one more enemy
    // within 8 yards (8 sec apart).
    void CinderSwipe(Player* player)
    {
        State& state = StateOf(player);
        if (!Ready(state.WildfireSwipeAt, WILDFIRE_SWIPE_EVERY_MS))
            return;
        for (Unit* enemy : EnemiesAround(player, player, EMBER_SPREAD_RANGE))
            if (HasCinderWound(player, enemy))
            {
                state.WildfireSwipeAt = Now();
                SpreadCinder(player, enemy, 1, WILDFIRE_SWIPE_SHARE);
                return;
            }
    }

    // A direct Shred on the Hero's Cinder Wound: 10% of attack power as Fire (3 sec a target). A Rake on it: Burning
    // Rake, the next Burning Claws 30% more.
    void EmberClawHit(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (!HasCinderWound(player, target))
            return;
        if (firstRank == SPELL_SHRED)
        {
            auto& at = state.ShredEmberAt[target->GetGUID()];
            if (Ready(at, SHRED_EMBER_EVERY_MS))
            {
                at = Now();
                Strike(player, target, SPELL_SEARING_SHRED, player->GetTotalAttackPowerValue(BASE_ATTACK)
                    * SHRED_EMBER_AP
                    * SchoolBonus(player, SPELL_SCHOOL_MASK_FIRE));
            }
        }
        if (firstRank == SPELL_RAKE && HasEmbersMarker(player, MOD_BURNING_RAKE))
            Renew(player, SPELL_BURNING_RAKE);
    }

    // Ferocious Bite on the Hero's Cinder Wound: 1 sec longer a combo point (5 sec an application); Smoldering Bite,
    // its next tick at once.
    void EmberBite(Player* player, Unit* target, uint8 points)
    {
        Aura* wound = CinderAura(player, target);
        if (!wound)
            return;
        ExtendAura(wound, BITE_EXTEND_MS * int32(points), BITE_EXTEND_MOST_MS, CinderMs(player));
        if (!HasEmbersMarker(player, MOD_SMOLDERING_BITE))
            return;
        auto tick = dotTicks.find({ target->GetGUID(), wound->GetId(), player->GetGUID() });
        if (tick == dotTicks.end())
            return;
        int32 damage = std::max(1, tick->second);
        int32 period = DotPeriod(wound->GetId());
        player->CastCustomSpell(target, DotDamageSpell(wound->GetId()), &damage, nullptr, nullptr, true);
        if (wound->GetDuration() <= period)
            target->RemoveAurasDueToSpell(wound->GetId(), player->GetGUID());
        else
            wound->SetDuration(wound->GetDuration() - period);
    }

    // Phoenix Claws: a direct Pyroblast on the Hero's Cinder Wound, a burst of 40% of spell power (8 sec apart).
    void EmberPyroblast(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        if (!HasEmbersMarker(player, MOD_PHOENIX_CLAWS) || !HasCinderWound(player, target)
            || !Ready(state.PhoenixClawsAt, PHOENIX_CLAWS_EVERY_MS))
            return;
        state.PhoenixClawsAt = Now();
        Strike(player, target, SPELL_PHOENIX_CLAWS,
            RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_FIRE_BLAST) * PHOENIX_CLAWS_POWER);
    }

    // Icy Touch landed: Frozen Prey on its victim (one primary mark: an earlier one goes; a fresh mark can be
    // empowered by a Frostbolt again).
    void CatIcyTouch(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        if (state.PreyOn && state.PreyOn != target->GetGUID())
            if (Unit* earlier = ObjectAccessor::GetUnit(*player, state.PreyOn))
                earlier->RemoveAurasDueToSpell(SPELL_FROZEN_PREY, player->GetGUID());
        Lasting(player, target, SPELL_FROZEN_PREY, PREY_MS);
        state.PreyOn = target->GetGUID();
        state.PreyAt = Now();
        state.PreyChilled = false;
        state.PreyChillUsed = false;
        Trace(player, "Frozen Prey laid");
    }

    // A direct Frostbolt hit on the Hero's Frozen Prey: the next shatter 25% more (Predator's Chill 40%), the mark 2
    // sec longer (once a mark).
    void FangFrostbolt(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        Aura* prey = target->GetAura(SPELL_FROZEN_PREY, player->GetGUID());
        if (!prey || state.PreyChillUsed)
            return;
        state.PreyChillUsed = true;
        state.PreyChilled = true;
        prey->SetMaxDuration(prey->GetMaxDuration() + FROSTBOLT_PREY_MS);
        prey->SetDuration(prey->GetDuration() + FROSTBOLT_PREY_MS);
    }

    // A direct Shred or Mangle on a marked victim shatters the mark: 200% of attack power as Frost damage (Predator's
    // Fang 15% more; Killing Frost 45% more under 35% health; the Frostbolt's 15% or 20%); Glacial Claws, 40% to up
    // to 3 within 8 yards; Marked Prey, half to one more. With the Hero's Rake on it, Frozen Wound: 25% of attack
    // power over 6 sec (Frozen Wound twice that). Stormfang, Flamefang, Moonfrost; Winter's Recovery, Lingering
    // Frost, Mending Fang, Clawing Cold.
    void Shatter(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (!target->HasAura(SPELL_FROZEN_PREY, me))
            return;
        target->RemoveAurasDueToSpell(SPELL_FROZEN_PREY, me);
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK);
        float damage = ap * SHATTER_AP;
        if (HasWhitefangMarker(player, MOD_PREDATORS_FANG))
            damage *= WHITEFANG_BONUS;
        if (HasWhitefangMarker(player, MOD_KILLING_FROST) && target->HealthBelowPct(int32(KILLING_FROST_BELOW_PCT)))
            damage *= KILLING_FROST;
        bool chilled = state.PreyChilled;
        if (chilled)
            damage *= HasWhitefangMarker(player, MOD_PREDATORS_CHILL) ? PREDATORS_CHILL : FROSTBOLT_CHILL;
        state.PreyOn.Clear();
        state.PreyChilled = false;
        Trace(player, Acore::StringFormat("Shatter for {}", int32(damage)));
        Strike(player, target, SPELL_FANG_SHATTER, damage);
        if (HasWhitefangMarker(player, MOD_GLACIAL_CLAWS))
        {
            std::size_t count = GLACIAL_CLAWS_TARGETS;
            for (Unit* enemy : EnemiesAround(player, target, PACK_FROST_RADIUS))
                if (enemy != target && count)
                {
                    Strike(player, enemy, SPELL_FANG_SHATTER, damage * ICEFANG_SHARE);
                    --count;
                }
        }
        if (HasWhitefangMarker(player, MOD_MARKED_PREY) && target->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me))
            for (Unit* enemy : EnemiesAround(player, target, PACK_FROST_RADIUS))
                if (enemy != target)
                {
                    Strike(player, enemy, SPELL_FANG_SHATTER, damage * MARKED_PREY_SHARE);
                    break;
                }
        if (HasWhitefangMarker(player, MOD_STORMFANG) && player->GetAuraOfRankedSpell(SPELL_LIGHTNING_SHIELD, me))
            Strike(player, target, SPELL_STORMFANG, RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_ICY_TOUCH)
                * FANG_SPELL_POWER);
        if (HasWhitefangMarker(player, MOD_FLAMEFANG) && target->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
            Strike(player, target, SPELL_FLAMEFANG, RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_ICY_TOUCH)
                * FANG_SPELL_POWER);
        if (HasWhitefangMarker(player, MOD_MOONFROST_FANG))
            if (Aura* moonfire = target->GetAuraOfRankedSpell(SPELL_MOONFIRE, me))
                ExtendAura(moonfire, FANG_MOONFIRE_MS, FANG_MOONFIRE_MOST_MS);
        if (target->IsAlive() && target->GetAuraOfRankedSpell(SPELL_RAKE, me))
            AddDot(player, target, SPELL_WINTER_WOUND, ap * FROZEN_WOUND_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST)
                * (HasWhitefangMarker(player, MOD_FROZEN_WOUND) ? FROZEN_WOUND_MORE : 1.0f), WINTER_WOUND_MS);
        if (HasWhitefangMarker(player, MOD_WINTERS_RECOVERY) && Ready(state.RecoveryAt, RECOVERY_EVERY_MS))
        {
            state.RecoveryAt = Now();
            player->ModifyPower(POWER_ENERGY, FANG_REFUND);
        }
        if (HasWhitefangMarker(player, MOD_LINGERING_FROST))
        {
            if (target->IsAlive())
                Lasting(player, target, SPELL_SNOWBLIND_SLOW, LINGERING_MS);
            Renew(player, SPELL_LINGERING_FROST);
        }
        if (HasWhitefangMarker(player, MOD_MENDING_FANG) && Ready(state.MendingAt, MENDING_EVERY_MS)
            && player->GetAuraOfRankedSpell(SPELL_REJUVENATION, me))
        {
            state.MendingAt = Now();
            int32 heal = std::max<int32>(1, int32(player->CountPctFromMaxHealth(int32(MENDING_PCT))));
            Report(player, SPELL_MENDING_FANG, 'H', heal);
            player->CastCustomSpell(player, SPELL_MENDING_FANG, &heal, nullptr, nullptr, true);
        }
        if (chilled && HasWhitefangMarker(player, MOD_CLAWING_COLD))
            Renew(player, SPELL_CLAWING_COLD);
    }

    // Ferocious Bite on the Hero's Frozen Wound: its next tick at once (no tick added); Cold Blood, 10% of attack
    // power a combo point as Frost.
    void FangBite(Player* player, Unit* target, uint8 points)
    {
        Aura* wound = target->GetAura(SPELL_WINTER_WOUND, player->GetGUID());
        if (!wound)
            return;
        if (HasWhitefangMarker(player, MOD_FANG_COLD_BLOOD) && points)
            Strike(player, target, SPELL_FANG_SHATTER, player->GetTotalAttackPowerValue(BASE_ATTACK)
                * FANG_COLD_BLOOD_AP * float(points) * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST));
        auto tick = dotTicks.find({ target->GetGUID(), SPELL_WINTER_WOUND, player->GetGUID() });
        if (tick == dotTicks.end())
            return;
        int32 damage = std::max(1, tick->second);
        int32 period = DotPeriod(SPELL_WINTER_WOUND);
        player->CastCustomSpell(target, SPELL_WINTER_WOUND_TICK, &damage, nullptr, nullptr, true);
        if (wound->GetDuration() <= period)
            target->RemoveAurasDueToSpell(SPELL_WINTER_WOUND, player->GetGUID());
        else
            wound->SetDuration(wound->GetDuration() - period);
    }

    // Kindled or Frostbitten Claw (its hit, damage): a second enemy within 5 yards takes it again as Fire or Frost,
    // and both bleed (Blazing Strike) or are frostbitten and slowed (Frostfang Strike).
    void EmpoweredClaw(Player* player, Unit* target, float damage, bool fire)
    {
        player->RemoveAurasDueToSpell(fire ? SPELL_KINDLED : SPELL_FROSTBITTEN);
        std::vector<Unit*> struck { target };
        bool wildfire = fire && HasEmbersMarker(player, MOD_WILDFIRE_CLAWS);
        if (fire)
        {
            // Burning Claws: Burning Rake 30% more (spent), Flame-Tipped 40% more, Flame Shock Claws 25% more on the
            // Hero's Flame Shock target: as Fire on its target, after its own hit.
            float more = HasEmbersMarker(player, MOD_FLAME_TIPPED_CLAWS) ? FLAME_TIPPED : 0.0f;
            if (player->HasAura(SPELL_BURNING_RAKE))
            {
                player->RemoveAurasDueToSpell(SPELL_BURNING_RAKE);
                more += BURNING_RAKE;
            }
            if (HasEmbersMarker(player, MOD_FLAME_SHOCK_CLAWS)
                && target->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID()))
                more += FS_CLAWS;
            if (more > 0.0f)
                Strike(player, target, SPELL_BLAZING_STRIKE, damage * more);
        }
        std::size_t seconds = wildfire ? WILDFIRE_CLAWS_TARGETS : 1;
        for (Unit* enemy : EnemiesAround(player, target, CLAW_SECOND_RADIUS))
            if (enemy != target && seconds)
            {
                Strike(player, enemy, fire ? SPELL_BLAZING_STRIKE : SPELL_FROSTFANG_STRIKE,
                    damage * (wildfire ? WILDFIRE_CLAWS_SHARE : CLAW_SECOND_SHARE));
                struck.push_back(enemy);
                --seconds;
            }
        if (wildfire && struck.size() == 1)
            Strike(player, target, SPELL_BLAZING_STRIKE, damage * WILDFIRE_ALONE);
        float dot = player->GetTotalAttackPowerValue(BASE_ATTACK) * (fire ? BLAZING_BLEED_AP : FROSTBITE_AP)
            * SchoolBonus(player, fire ? SPELL_SCHOOL_MASK_FIRE : SPELL_SCHOOL_MASK_FROST);
        for (Unit* enemy : struck)
        {
            if (!enemy->IsAlive())
                continue;
            AddDot(player, enemy, fire ? SPELL_BLAZING_BLEED : SPELL_FROSTBITE, dot, CLAW_DOT_MS);
            if (!fire)
                Lasting(player, enemy, SPELL_FROSTBITE_SLOW, FROSTBITE_SLOW_MS);
        }
        Trace(player, fire ? "Blazing Strike" : "Frostfang Strike");
    }

    // Kindled or Frostbitten Swipe to up to 8 enemies within 8 yards: Fiery Explosion (55% of attack power) leaves a
    // whole Cinder Wound on each, Glacial Burst (100%) slows them 50%.
    void EmpoweredSwipe(Player* player, bool fire)
    {
        player->RemoveAurasDueToSpell(fire ? SPELL_KINDLED : SPELL_FROSTBITTEN);
        player->CastSpell(player, fire ? SPELL_FIERY_EXPLOSION_LOOK : SPELL_GLACIAL_BURST_LOOK, true);
        float blast = player->GetTotalAttackPowerValue(BASE_ATTACK) * (fire ? FIERY_EXPLOSION_AP : GLACIAL_BURST_AP)
            * SchoolBonus(player, fire ? SPELL_SCHOOL_MASK_FIRE : SPELL_SCHOOL_MASK_FROST);
        float wound = CinderFresh(player) * FIERY_WOUND_SHARE;
        for (Unit* enemy : EnemiesIn(player, Circle(player->GetPosition(), NOVA_RADIUS), NOVA_TARGETS))
        {
            Strike(player, enemy, fire ? SPELL_FIERY_EXPLOSION : SPELL_GLACIAL_BURST, blast);
            if (!enemy->IsAlive())
                continue;
            if (fire)
                AddDot(player, enemy, SPELL_CINDER_WOUND_SPREAD, wound, CinderMs(player));
            else
                Lasting(player, enemy, SPELL_GLACIAL_SLOW, GLACIAL_SLOW_MS);
        }
        Trace(player, fire ? "Fiery Explosion" : "Glacial Burst");
    }

    // The Cat with a cat rune bound: the Flame Cat (Ember's Wrath) or the Ice Cat (Whitefang), displays 90207 and 90208
    // (client-patch/patch_creatures.py); none for the usual cat.
    constexpr uint32 DISPLAY_FLAME_CAT = 90207;
    constexpr uint32 DISPLAY_ICE_CAT = 90208;

    uint32 CatLook(Unit* unit)
    {
        if (unit->HasAura(SPELL_RUNE_EMBERS_WRATH))
            return DISPLAY_FLAME_CAT;
        return unit->HasAura(SPELL_RUNE_WHITEFANG) ? DISPLAY_ICE_CAT : 0;
    }

    // A Hero in Cat Form takes the look of the rune now bound, or the usual cat's back. A transform (a costume, a
    // polymorph) on top stays. Set again a moment later too: nothing else in the same update overrides it.
    void SetCatLook(Unit* unit)
    {
        if (unit->GetShapeshiftForm() != FORM_CAT || unit->HasAuraType(SPELL_AURA_TRANSFORM))
            return;
        uint32 look = CatLook(unit);
        if (!look)
            look = unit->GetModelForForm(FORM_CAT, SPELL_CAT_FORM);
        if (look && look != unit->GetDisplayId())
            unit->SetDisplayId(look, unit->GetObjectScale());
        if (Player* player = unit->ToPlayer())
            Trace(player, "Cat look " + std::to_string(look) + ", showing " + std::to_string(unit->GetDisplayId()));
    }

    void RefreshCatLook(Unit* unit)
    {
        SetCatLook(unit);
        unit->m_Events.AddEventAtOffset([unit]() { SetCatLook(unit); }, 100ms);
    }

    // A spell a Cat may cast with its rune (Fire Blast, Flame Shock: Ember's Wrath; Frost Shock: Whitefang) or its
    // rune's option (Pyroblast: Phoenix Claws; Frostbolt: Predator's Chill, Clawing Cold; Flame Shock: Flamefang):
    // its "not while shapeshifted" rule is gone from both copies so the client lets it be tried; here it holds for
    // anyone in a form but a Cat that may (catMay; a stance never had it).
    SpellCastResult CatFormGate(Unit* caster, bool catMay)
    {
        ShapeshiftForm form = caster->GetShapeshiftForm();
        if (form == FORM_NONE)
            return SPELL_CAST_OK;
        SpellShapeshiftFormEntry const* shape = sSpellShapeshiftFormStore.LookupEntry(form);
        if (shape && (shape->flags1 & SHAPESHIFT_FLAG_STANCE))
            return SPELL_CAST_OK;
        return form == FORM_CAT && catMay ? SPELL_CAST_OK : SPELL_FAILED_NOT_SHAPESHIFT;
    }

    // The rune is bound and its option chosen (a Cat may cast the spell the option answers).
    bool CatOption(Unit* caster, uint32 runeAura, uint32 firstMarker, uint8 modifier)
    {
        return caster->HasAura(runeAura) && Marked(caster, firstMarker, modifier);
    }

    // Earth Shock the same way, for a Bear (or Dire Bear) with Ursoc's Champion: its guard ends with the form, and
    // Earth Shock in it empowers the impact (Earthshock Roar: lengthens it).
    SpellCastResult BearShockGate(Unit* caster)
    {
        ShapeshiftForm form = caster->GetShapeshiftForm();
        if ((form == FORM_BEAR || form == FORM_DIREBEAR) && caster->HasAura(SPELL_RUNE_URSOCS_CHAMPION))
            return SPELL_CAST_OK;
        return CatFormGate(caster, 0);
    }

    // The Cat Form copies the runes first taught (Fire Blast 91420, Icy Touch 91440) are gone: a Hero who learned one
    // forgets it, its buttons the real spell's (its highest known rank) or empty.
    void RetireCatCopy(Player* player, uint32 copy, uint32 firstRank)
    {
        if (!player->HasSpell(copy))
            return;
        uint32 real = KnownRank(player, firstRank);
        for (uint8 button = 0; button < MAX_ACTION_BUTTONS; ++button)
            if (ActionButton const* action = player->GetActionButton(button);
                action && action->GetType() == ACTION_BUTTON_SPELL && action->GetAction() == copy)
            {
                if (real)
                    player->addActionButton(button, real, ACTION_BUTTON_SPELL);
                else
                    player->removeActionButton(button);
            }
        player->removeSpell(copy, SPEC_MASK_ALL, false);
        player->SendActionButtons(1);
    }

    void ClearDuelists(Player* player)
    {
        State& state = StateOf(player);
        state.SabreHits = 0;
        state.StormfrontTimer = 0;
        state.Stormstruck.clear();
        state.LastStormstrike = 0.0f;
        state.TempoLast = 0;
        state.HotHandReset = false;
        state.BlazingRakeAt = state.AshenReadyAt = state.PreyAt = 0;
        state.AshenLast.Clear();
        state.AshenSeen.clear();
        state.PreyOn.Clear();
        state.ColdBloodOn.Clear();
        state.PursuitDiscount = false;
        player->RemoveAurasDueToSpell(SPELL_KINDLED);
        player->RemoveAurasDueToSpell(SPELL_FROSTBITTEN);
        for (uint32 spell : { SPELL_OPENING_SHOT, SPELL_LOADED_STEEL, SPELL_LOADED_POWDER, SPELL_MARKED_SHOT,
                              SPELL_ARCANE_POWDER, SPELL_DEAD_AIM, SPELL_CUT_AND_RUN, SPELL_STORMFRONT,
                              SPELL_MOLTEN_CHARGE, SPELL_STORMBRINGER, SPELL_TEMPO,
                              SPELL_RIDE_THE_LIGHTNING,
                              SPELL_FLAMEBOUND, SPELL_FLAMEBOUND_DISCOUNT, SPELL_BURNING_RAKE,
                              SPELL_PURSUING_CHILL, SPELL_SNOWBLIND,
                              SPELL_LINGERING_FROST, SPELL_CLAWING_COLD })
            player->RemoveAurasDueToSpell(spell);
        player->RemoveDynObject(SPELL_FROZEN_TRAIL);
    }

    // Everything the five newest left out (death, a rune or spec change, logout).
    void ClearNewest(Player* player)
    {
        State& state = StateOf(player);
        for (uint32 spell : { SPELL_ARCANE_INSIGHT, SPELL_MIND_UNBOUND, SPELL_MENTAL_RESERVES, SPELL_FROST_CROWN,
                              SPELL_COLD_SNAP, SPELL_COLD_FRONT, SPELL_ASHEN_FLOCK, SPELL_MIND_FLOW,
                              SPELL_GATHERING_BLIZZARD, SPELL_DEEP_FREEZE, SPELL_ARCANE_CHARGED,
                              SPELL_STORM_CONDUIT_CHARGE, SPELL_STARFALL_EQUATION, SPELL_HOT_PURSUIT })
            player->RemoveAurasDueToSpell(spell);
        state.Icicles = 0;
        state.IcicleAttacks = state.FreezeStrikes = state.CrownBolts = state.RimeCharges = 0;
        state.RimeUntil = 0;
        state.BlizzardHit.clear();
        state.BlastCount = 0;
        state.MindChannel = false;
        DismissPhoenixes(player);
        DismissOrb(player);
        state.RemnantUntil = 0;
        player->RemoveDynObject(SPELL_ASTRAL_REMNANT);
        ClearStar(player);
        ClearDruids(player);
        ClearDuelists(player);
    }

    // ---- Shared by the striker runes (the Crimson Tempo, the Festering Host, the Returning Glaive, the Condemned,
    // the Final Verdict, the Rising Dragon) --------------------------------------------------------------------------

    // A stacking aura of the Hero's on the unit at count stacks (0: gone), for ms (0: its time left); per: its amount
    // a stack where the script sets it (0: the spell's own).
    Aura* SetStacks(Player* player, Unit* unit, uint32 spellId, uint8 count, int32 ms = 0, int32 per = 0)
    {
        if (!unit)
            return nullptr;
        if (!count)
        {
            unit->RemoveAurasDueToSpell(spellId, player->GetGUID());
            return nullptr;
        }
        Aura* aura = unit->GetAura(spellId, player->GetGUID());
        if (!aura)
            aura = player->AddAura(spellId, unit);
        if (!aura)
            return nullptr;
        if (aura->GetStackAmount() != count)
            aura->SetStackAmount(count);
        if (ms > 0)
        {
            aura->SetMaxDuration(ms);
            aura->SetDuration(ms);
        }
        if (per)
            if (AuraEffect* effect = aura->GetEffect(EFFECT_0))
                effect->ChangeAmount(per * count);
        return aura;
    }

    uint8 StacksOf(Player* player, Unit* unit, uint32 spellId)
    {
        Aura* aura = unit ? unit->GetAura(spellId, player->GetGUID()) : nullptr;
        return aura ? aura->GetStackAmount() : 0;
    }

    float AttackPower(Player* player)
    {
        return player->GetTotalAttackPowerValue(BASE_ATTACK);
    }

    // A main-hand swing's average (its bonuses in it).
    float WeaponSwing(Player* player)
    {
        return (player->GetFloatValue(UNIT_FIELD_MINDAMAGE) + player->GetFloatValue(UNIT_FIELD_MAXDAMAGE)) / 2.0f;
    }

    // The Hero's ground of a spell (any rank) with the object in its radius.
    bool InOwnGround(Player* player, uint32 firstRank, WorldObject* object)
    {
        for (uint32 id = firstRank; id; id = sSpellMgr->GetNextSpellInChain(id))
            if (DynamicObject* ground = player->GetDynObject(id))
                return ground->GetMapId() == object->GetMapId()
                    && ground->GetExactDist(object) <= ground->GetRadius();
        return false;
    }

    // A cooldown of the Hero's (the rank they know) shortened by ms, or finished (ms 0).
    void Sooner(Player* player, uint32 firstRank, int32 ms)
    {
        uint32 known = KnownRank(player, firstRank);
        if (!known)
            return;
        if (ms)
            player->ModifySpellCooldown(known, -ms);
        else
            player->RemoveSpellCooldown(known, true);
    }

    // ---- The Crimson Tempo -------------------------------------------------------------------------------------

    bool HasTempoMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_TEMPO_MODIFIER_FIRST, modifier);
    }

    bool InTempo(Player* player)
    {
        uint32 until = StateOf(player).TempoUntil;
        return until && Now() < until;
    }

    uint8 TempoBeats(Player* player)
    {
        return InTempo(player) ? StacksOf(player, player, SPELL_TEMPO_BEAT) : 0;
    }

    uint8 TempoMost(Player* player)
    {
        return HasTempoMarker(player, MOD_TEMPO_FIFTH_BEAT) ? FIFTH_BEATS : TEMPO_BEATS;
    }

    // The Beats at count for what is left of the Tempo (5% each; 6% in Death Wish with Enraged Cadence).
    void SetBeats(Player* player, uint8 count)
    {
        State& state = StateOf(player);
        int32 left = InTempo(player) ? int32(state.TempoUntil - Now()) : 0;
        int32 per = HasTempoMarker(player, MOD_TEMPO_ENRAGED) && player->HasAura(SPELL_DEATH_WISH) ? ENRAGED_BEAT_PCT
            : BEAT_PCT;
        SetStacks(player, player, SPELL_TEMPO_BEAT, left ? count : 0, left, per);
    }

    int32 TempoLength(Player* player)
    {
        return int32(HasTempoMarker(player, MOD_TEMPO_QUICKENED) ? QUICK_TEMPO_MS : TEMPO_MS);
    }

    // A Tempo opened (none running, or one a Crescendo just spent): its 8 sec, its Overpower and Whirlwind unused.
    void OpenTempo(Player* player, uint32 first, uint8 beats)
    {
        State& state = StateOf(player);
        state.TempoUntil = Now() + uint32(TempoLength(player));
        state.TempoAbility = first;
        state.TempoOverpowered = state.TempoWhirled = false;
        SetBeats(player, beats);
    }

    // Mortal Strike or Bloodthirst without a Crescendo: the Tempo opened, or renewed (its Beats kept).
    void RenewTempo(Player* player, uint32 first)
    {
        if (!InTempo(player))
        {
            OpenTempo(player, first, 0);
            return;
        }
        State& state = StateOf(player);
        uint8 beats = TempoBeats(player);
        state.TempoUntil = Now() + uint32(TempoLength(player));
        state.TempoAbility = first;
        SetBeats(player, beats);
    }

    // The Crescendo Wave: 57% of attack power a Beat, to the primary and up to 4 other enemies within 8 yards of it
    // (Thundering Crescendo: 8, 20% more to them); the Physical bonuses and the Beats raise it.
    void CrescendoWave(Player* player, Unit* primary, uint8 beats, float share)
    {
        float amount = AttackPower(player) * WAVE_AP * float(beats) * share;
        if (amount < 1.0f)
            return;
        bool thundering = HasTempoMarker(player, MOD_TEMPO_THUNDERING);
        std::size_t others = thundering ? THUNDERING_OTHERS : WAVE_OTHERS;
        WorldObject* center = primary ? static_cast<WorldObject*>(primary) : static_cast<WorldObject*>(player);
        if (Valid(player, primary))
            Strike(player, primary, SPELL_CRESCENDO_WAVE, amount);
        std::size_t struck = 0;
        for (Unit* enemy : EnemiesAround(player, center, WAVE_RANGE))
        {
            if (enemy == primary)
                continue;
            if (struck++ >= others)
                break;
            Strike(player, enemy, SPELL_CRESCENDO_WAVE, amount * (thundering ? THUNDERING_MORE : 1.0f));
        }
    }

    // One of the Beats' abilities cast in the Tempo: a Beat if unlike the last (Overpower's first 2, Rend 2 with
    // Rending Beat), one lost on a repeat (Forgiving Rhythm: gained instead).
    void TempoBeat(Player* player, uint32 first, Unit* target)
    {
        if (!InTempo(player))
            return;
        State& state = StateOf(player);
        uint8 beats = TempoBeats(player);
        int32 gain = 1;
        if (first == state.TempoAbility && !HasTempoMarker(player, MOD_TEMPO_FORGIVING))
            gain = -1;
        else if (first == SPELL_OVERPOWER && !state.TempoOverpowered)
        {
            state.TempoOverpowered = true;
            gain = OVERPOWER_BEATS;
        }
        else if (first == SPELL_REND && HasTempoMarker(player, MOD_TEMPO_RENDING))
            gain = 2;
        state.TempoAbility = first;
        if (first == SPELL_WHIRLWIND && !state.TempoWhirled)
        {
            state.TempoWhirled = true;
            state.TempoUntil += TEMPO_WHIRL_MS;
        }
        uint8 after = uint8(std::clamp<int32>(int32(beats) + gain, 0, TempoMost(player)));
        if (gain < 0)
            player->CastSpell(player, SPELL_TEMPO_REPEAT, true);
        // Sweeping Rhythm: each Beat strikes a second enemy beside the target for 40% of a swing.
        else if (HasTempoMarker(player, MOD_TEMPO_SWEEPING) && player->HasAura(SPELL_SWEEPING_STRIKES) && target)
            for (Unit* enemy : EnemiesAround(player, target, SWEEPING_RANGE))
                if (enemy != target)
                {
                    for (int32 beat = 0; beat < gain; ++beat)
                        Strike(player, enemy, SPELL_SWEEPING_RHYTHM, WeaponSwing(player) * SWEEPING_SHARE);
                    break;
                }
        SetBeats(player, after);
        Trace(player, Acore::StringFormat("Tempo: {} Beats", after));
    }

    // Mortal Strike's or Bloodthirst's damage at full Beats: the Crescendo, 150% more (Fifth Beat: 190%).
    float TempoDamage(Player* player)
    {
        if (TempoBeats(player) < TempoMost(player))
            return 1.0f;
        return HasTempoMarker(player, MOD_TEMPO_FIFTH_BEAT) ? FIFTH_CRESCENDO : CRESCENDO;
    }

    // The Crescendo landed: the Wave (before the Beats go: they raise it), the ring, its options, a new Tempo.
    void TempoCrescendo(Player* player, Unit* target, uint32 first, float hit)
    {
        State& state = StateOf(player);
        uint8 beats = TempoBeats(player);
        CrescendoWave(player, target, beats, 1.0f);
        player->CastSpell(target, SPELL_CRESCENDO_RING, true);
        if (HasTempoMarker(player, MOD_TEMPO_BLOODIED) && target->IsAlive())
            AddDot(player, target, SPELL_BLOODIED_CRESCENDO, hit * BLOODIED_SHARE, BLOODIED_MS);
        if (HasTempoMarker(player, MOD_TEMPO_EXECUTIONERS))
            Lasting(player, player, SPELL_EXECUTIONERS_CRESCENDO, EXECUTIONERS_MS);
        if (HasTempoMarker(player, MOD_TEMPO_OVERPOWERING))
        {
            player->ModifyAuraState(AuraStateType(6), true);       // Overpower's, as after a dodge (rune_effects.cpp)
            player->StartReactiveTimer(REACTIVE_OVERPOWER);
        }
        if (HasTempoMarker(player, MOD_TEMPO_BATTLE_TRANCE))
            player->ModifyPower(POWER_RAGE, BATTLE_TRANCE_RAGE);
        if (HasTempoMarker(player, MOD_TEMPO_SECOND_WIND))
            Mend(player, player, SPELL_TEMPO_SECOND_WIND,
                float(player->GetMaxHealth()) * TEMPO_SECOND_WIND_PCT / 100.0f);
        if (HasTempoMarker(player, MOD_TEMPO_ENRAGED))
            Sooner(player, SPELL_DEATH_WISH, ENRAGED_SOONER_MS);
        if (HasTempoMarker(player, MOD_TEMPO_VICTORIOUS))
            Lasting(player, player, SPELL_VICTORIOUS, VICTORIOUS_MS);
        uint8 left = 0;
        if (HasTempoMarker(player, MOD_TEMPO_LINGERING) && Ready(state.TempoLingerAt, LINGERING_EVERY_MS))
        {
            state.TempoLingerAt = Now();
            left = 1;
        }
        OpenTempo(player, first, left);
        Trace(player, Acore::StringFormat("Crescendo: {} Beats", beats));
    }

    // Execute at full Beats: the Wave at 50%, the Beats kept.
    void TempoExecute(Player* player, Unit* target)
    {
        uint8 beats = TempoBeats(player);
        if (beats >= TempoMost(player))
            CrescendoWave(player, target, beats, EXECUTE_WAVE);
    }

    // Bladestorm Finale: Bladestorm at full Beats spends them on its spins.
    void TempoBladestorm(Player* player)
    {
        uint8 beats = TempoBeats(player);
        if (!HasTempoMarker(player, MOD_TEMPO_BLADESTORM) || beats < TempoMost(player))
            return;
        State& state = StateOf(player);
        state.BladeFinaleUntil = Now() + BLADESTORM_FINALE_MS;
        state.BladeFinaleBeats = beats;
        SetBeats(player, 0);
    }

    bool InBladeFinale(Player* player)
    {
        uint32 until = StateOf(player).BladeFinaleUntil;
        return until && Now() < until;
    }

    // The Tempo run out: its Beats gone. Enraged Cadence's 6% follows Death Wish on and off.
    void TempoTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (!state.TempoUntil || Now() >= state.TempoUntil)
        {
            state.TempoUntil = 0;
            player->RemoveAurasDueToSpell(SPELL_TEMPO_BEAT);
            return;
        }
        state.TempoCheck += diff;
        if (state.TempoCheck < TEMPO_CHECK_MS || !HasTempoMarker(player, MOD_TEMPO_ENRAGED))
            return;
        state.TempoCheck = 0;
        if (uint8 beats = TempoBeats(player))
            SetBeats(player, beats);
    }

    // ---- The Condemned -----------------------------------------------------------------------------------------

    bool HasCondemnedMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_CONDEMNED_MODIFIER_FIRST, modifier);
    }

    // This is the Hero's Condemned.
    bool IsCondemned(Player* player, Unit* unit)
    {
        return unit && StateOf(player).CondemnedTarget == unit->GetGUID()
            && unit->HasAura(SPELL_CONDEMNED, player->GetGUID());
    }

    uint8 CondemnedWounds(Player* player, Unit* unit)
    {
        return IsCondemned(player, unit) ? StacksOf(player, unit, SPELL_CONDEMNED_WOUND) : 0;
    }

    uint8 WoundsMost(Player* player)
    {
        return HasCondemnedMarker(player, MOD_CONDEMNED_PATIENT) ? PATIENT_WOUNDS : CONDEMNED_WOUNDS;
    }

    // The Wounds a Sentence needs: 5 (Patient Blade 7), 2 fewer below 20% health.
    uint8 WoundsNeeded(Player* player, Unit* unit)
    {
        uint8 need = WoundsMost(player);
        return unit->GetHealthPct() < CONDEMNED_EXECUTE_PCT ? need - EXECUTE_RANGE_LESS : need;
    }

    // Rend: its target Condemned for 30 sec, the last one's mark and Wounds gone.
    void CondemnedMark(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        uint8 wounds = 0;
        if (state.CondemnedTarget != target->GetGUID())
        {
            if (Unit* old = state.CondemnedTarget ? ObjectAccessor::GetUnit(*player, state.CondemnedTarget) : nullptr)
            {
                old->RemoveAurasDueToSpell(SPELL_CONDEMNED, player->GetGUID());
                old->RemoveAurasDueToSpell(SPELL_CONDEMNED_WOUND, player->GetGUID());
            }
        }
        else
            wounds = CondemnedWounds(player, target);
        state.CondemnedTarget = target->GetGUID();
        Lasting(player, target, SPELL_CONDEMNED, CONDEMNED_MS);
        if (wounds)
            SetStacks(player, target, SPELL_CONDEMNED_WOUND, wounds, CONDEMNED_MS);
    }

    // Wounds carved into the Condemned, for as long as its mark lasts.
    void CondemnedCarve(Player* player, Unit* target, uint8 count)
    {
        if (!count || !IsCondemned(player, target))
            return;
        Aura* mark = target->GetAura(SPELL_CONDEMNED, player->GetGUID());
        uint8 wounds = std::min<uint8>(WoundsMost(player), CondemnedWounds(player, target) + count);
        SetStacks(player, target, SPELL_CONDEMNED_WOUND, wounds, mark ? mark->GetDuration() : CONDEMNED_MS);
        Trace(player, Acore::StringFormat("Condemned: {} Wounds", wounds));
    }

    // Execute begun on the Condemned with the Wounds it needs: the Sentence, its Wounds taken as it is cast.
    void CondemnedExecute(Player* player, Unit* target)
    {
        uint8 wounds = CondemnedWounds(player, target);
        if (!wounds || wounds < WoundsNeeded(player, target))
            return;
        StateOf(player).SentenceWounds = wounds;
        target->RemoveAurasDueToSpell(SPELL_CONDEMNED_WOUND, player->GetGUID());
    }

    // Execute is free of its health rule on the Condemned at the Wounds the Sentence needs.
    bool CondemnedFrees(Player* player, Unit* target)
    {
        return player->HasAura(SPELL_RUNE_CONDEMNED) && CondemnedWounds(player, target)
            && CondemnedWounds(player, target) >= WoundsNeeded(player, target);
    }

    // The Sentence's axe as Execute lands: 70% of attack power a Wound, and its options.
    void CondemnedSentence(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        uint8 wounds = state.SentenceWounds;
        state.SentenceWounds = 0;
        if (!wounds)
            return;
        float amount = AttackPower(player) * AXE_AP * float(wounds);
        if (HasCondemnedMarker(player, MOD_CONDEMNED_HEAVY))
            amount *= HEAVY_SENTENCE;
        if (HasCondemnedMarker(player, MOD_CONDEMNED_PUBLIC))
            amount *= PUBLIC_EXECUTION;
        if (HasCondemnedMarker(player, MOD_CONDEMNED_FINAL) && target->GetHealthPct() < FINAL_BELOW_PCT)
            amount *= FINAL_SENTENCE;
        player->CastSpell(target, SPELL_SENTENCE_LOOK, true);
        Strike(player, target, SPELL_CONDEMNED_AXE, amount);
        if (HasCondemnedMarker(player, MOD_CONDEMNED_PUBLIC))
        {
            std::size_t struck = 0;
            for (Unit* enemy : EnemiesAround(player, target, PUBLIC_RANGE))
                if (enemy != target && struck++ < PUBLIC_TARGETS)
                    Strike(player, enemy, SPELL_CONDEMNED_AXE, amount * PUBLIC_SHARE);
        }
        if (HasCondemnedMarker(player, MOD_CONDEMNED_BLEEDING) && target->IsAlive())
            AddDot(player, target, SPELL_BLEEDING_SENTENCE, amount * BLEEDING_SENTENCE_SHARE, BLEEDING_SENTENCE_MS);
        if (HasCondemnedMarker(player, MOD_CONDEMNED_STEEL))
            Sooner(player, SPELL_BLADESTORM, STEEL_SOONER_MS);
        if (HasCondemnedMarker(player, MOD_CONDEMNED_BLOOD_PRICE))
            player->ModifyPower(POWER_RAGE, BLOOD_PRICE_RAGE);
        if (HasCondemnedMarker(player, MOD_CONDEMNED_GRIM))
            Mend(player, player, SPELL_GRIM_RESOLVE, float(player->GetMaxHealth()) * GRIM_RESOLVE_PCT / 100.0f);
        if (HasCondemnedMarker(player, MOD_CONDEMNED_WRATHFUL))
            Sooner(player, SPELL_DEATH_WISH, WRATHFUL_OATH_SOONER_MS);
        if (HasCondemnedMarker(player, MOD_CONDEMNED_OPEN_WOUNDS) && target->IsAlive())
            CondemnedCarve(player, target, 1);
        Trace(player, Acore::StringFormat("Sentence: {} Wounds", wounds));
    }

    // The Wounds on the Hero's Physical damage to the Condemned: 3% each (Deep Cuts 5%).
    float WoundsMore(Player* player, Unit* target)
    {
        uint8 wounds = CondemnedWounds(player, target);
        float pct = HasCondemnedMarker(player, MOD_CONDEMNED_DEEP_CUTS) ? DEEP_CUTS_PCT : WOUND_PCT;
        return 1.0f + pct * float(wounds) / 100.0f;
    }

    // ---- The Festering Host ------------------------------------------------------------------------------------

    bool HasHostMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_HOST_MODIFIER_FIRST, modifier);
    }

    bool Diseased(Player* player, Unit* enemy)
    {
        return enemy->HasAura(SPELL_FROST_FEVER, player->GetGUID())
            && enemy->HasAura(SPELL_BLOOD_PLAGUE, player->GetGUID());
    }

    // The Hero's ghoul (Raise Dead's, a pet or a guardian), if out.
    Unit* HostGhoul(Player* player)
    {
        for (Unit* controlled : player->m_Controlled)
            if (controlled->IsAlive() && controlled->GetEntry() == NPC_DK_GHOUL)
                return controlled;
        return nullptr;
    }

    bool IsHusk(Unit* unit)
    {
        return unit && unit->GetEntry() == NPC_FESTERING_HUSK;
    }

    void ShowHusks(Player* player)
    {
        SetStacks(player, player, SPELL_HUSK_COUNT, uint8(StateOf(player).Husks.size()));
    }

    void DespawnHusk(Player* player, State::Husk const& husk)
    {
        if (Creature* body = ObjectAccessor::GetCreature(*player, husk.Body))
            if (TempSummon* summon = body->ToTempSummon())
                summon->UnSummon();
    }

    void DismissHusks(Player* player)
    {
        State& state = StateOf(player);
        for (State::Husk const& husk : state.Husks)
            DespawnHusk(player, husk);
        state.Husks.clear();
        player->RemoveAurasDueToSpell(SPELL_HUSK_COUNT);
    }

    // The Husks deal more: on the ghoul's enemy (Gnawing Husks), under Bone Shield (Bone Husks).
    float HuskMore(Player* player, Unit* enemy)
    {
        float more = 1.0f;
        if (HasHostMarker(player, MOD_HOST_GNAWING))
            if (Unit* ghoul = HostGhoul(player); ghoul && ghoul->GetVictim() == enemy)
                more *= GNAWING_HUSKS;
        if (HasHostMarker(player, MOD_HOST_BONE) && player->HasAura(SPELL_BONE_SHIELD))
            more *= BONE_HUSKS;
        return more;
    }

    // A Festering Husk by the enemy: 15 sec (Enduring Husks 20), 3 at most (Shambling Horde 5), the oldest going.
    void RaiseHusk(Player* player, Unit* enemy)
    {
        if (!Valid(player, enemy))
            return;
        State& state = StateOf(player);
        std::size_t most = HasHostMarker(player, MOD_HOST_HORDE) ? HORDE_HUSKS : HUSKS;
        while (state.Husks.size() >= most)
        {
            DespawnHusk(player, state.Husks.front());
            state.Husks.erase(state.Husks.begin());
        }
        uint32 life = HasHostMarker(player, MOD_HOST_ENDURING) ? ENDURING_HUSK_MS : HUSK_MS;
        float angle = enemy->GetRelativeAngle(player) + frand(-1.5f, 1.5f);
        Position pos = enemy->GetNearPosition(enemy->GetCombatReach() + 0.5f, angle);
        TempSummon* body = player->GetMap()->SummonCreature(NPC_FESTERING_HUSK, pos,
            sSummonPropertiesStore.LookupEntry(SUMMON_PROPERTIES_GUARDIAN), life, player);
        if (!body)
            return;
        body->SetFaction(player->GetFaction());
        body->SetReactState(REACT_PASSIVE);
        body->AddAura(SPELL_HUSK_FORM, body);
        body->GetMotionMaster()->MoveFollow(enemy, enemy->GetCombatReach() + 0.5f, angle);
        state.Husks.push_back({ body->GetGUID(), enemy->GetGUID(), Now() + life, Now() + HUSK_SWING_MS });
        ShowHusks(player);
        if (HasHostMarker(player, MOD_HOST_GNAWING))
            Sooner(player, SPELL_RAISE_DEAD, GNAWING_SOONER_MS);
        if (HasHostMarker(player, MOD_HOST_BONE))
            if (Aura* bone = player->GetAura(SPELL_BONE_SHIELD))
            {
                if (Ready(state.HostBoneAt, BONE_HUSK_EVERY_MS))
                {
                    state.HostBoneAt = Now();
                    state.HostBoneCharges = 0;
                }
                if (state.HostBoneCharges < BONE_HUSK_CHARGES && bone->GetCharges() < bone->CalcMaxCharges())
                {
                    ++state.HostBoneCharges;
                    bone->SetCharges(bone->GetCharges() + 1);
                }
            }
        Trace(player, Acore::StringFormat("Husk raised: {}", state.Husks.size()));
    }

    // The Husks' swings (16% of attack power every 2 sec; 20% faster after the ghoul's Claw), and their ends.
    void HostTick(Player* player)
    {
        State& state = StateOf(player);
        std::size_t before = state.Husks.size();
        uint32 now = Now();
        for (auto itr = state.Husks.begin(); itr != state.Husks.end();)
        {
            Creature* body = ObjectAccessor::GetCreature(*player, itr->Body);
            Unit* enemy = ObjectAccessor::GetUnit(*player, itr->Enemy);
            if (!body || !body->IsAlive() || now >= itr->Until || !Valid(player, enemy))
            {
                DespawnHusk(player, *itr);
                itr = state.Husks.erase(itr);
                continue;
            }
            if (now >= itr->SwingAt)
            {
                float swing = AttackPower(player) * HUSK_SWING_AP * HuskMore(player, enemy);
                if (HasHostMarker(player, MOD_HOST_ENDURING))
                    swing *= ENDURING_SWING;
                body->SetFacingToObject(enemy);
                body->HandleEmoteCommand(EMOTE_ONESHOT_ATTACK1H);
                Strike(player, enemy, SPELL_HUSK_SWING, swing);
                bool hasted = state.HostHasteUntil && now < state.HostHasteUntil;
                itr->SwingAt = now + uint32(float(HUSK_SWING_MS) / (hasted ? HUSK_HASTE : 1.0f));
            }
            ++itr;
        }
        if (state.Husks.size() != before)
            ShowHusks(player);
    }

    // The Husks within 10 yards of center burst (center nullptr: every one): each 31% of attack power for every Husk
    // bursting with it, to its enemy, a tenth of that to the others within 6 yards of it (the diseases given them),
    // and the options.
    void HostBurst(Player* player, Unit* center, float share)
    {
        State& state = StateOf(player);
        std::vector<State::Husk> bursting;
        std::vector<Creature*> bodies;
        for (auto itr = state.Husks.begin(); itr != state.Husks.end();)
        {
            Creature* body = ObjectAccessor::GetCreature(*player, itr->Body);
            if (body && body->IsAlive() && (!center || (body->GetMapId() == center->GetMapId()
                && body->GetExactDist(center) <= HUSK_BURST_RANGE)))
            {
                bursting.push_back(*itr);
                bodies.push_back(body);
                itr = state.Husks.erase(itr);
            }
            else
                ++itr;
        }
        if (bursting.empty())
            return;
        float count = float(bursting.size());
        float feast = 0.0f;
        std::vector<ObjectGuid> echoes;
        for (std::size_t i = 0; i < bursting.size(); ++i)
        {
            Creature* body = bodies[i];
            Unit* enemy = ObjectAccessor::GetUnit(*player, bursting[i].Enemy);
            if (Valid(player, enemy))
            {
                float each = AttackPower(player) * HUSK_BURST_AP * count * share * HuskMore(player, enemy);
                if (HasHostMarker(player, MOD_HOST_SWOLLEN))
                    each *= SWOLLEN_HUSKS;
                if (InOwnGround(player, SPELL_DEATH_AND_DECAY, body))
                    each *= HasHostMarker(player, MOD_HOST_DEFILING) ? DEFILING_BURST : HUSK_DND;
                std::vector<std::pair<Unit*, float>> struck = { { enemy, each } };
                for (Unit* other : EnemiesAround(player, body, HUSK_SPLASH_RANGE))
                    if (other != enemy)
                        struck.emplace_back(other, each * HUSK_SPLASH);
                player->CastSpell(enemy, SPELL_HUSK_CLOUD, true);
                for (auto const& [victim, amount] : struck)
                {
                    Strike(player, victim, SPELL_HUSK_BURST, amount);
                    if (victim != enemy && victim->IsAlive())
                    {
                        player->CastSpell(victim, SPELL_FROST_FEVER, true);
                        player->CastSpell(victim, SPELL_BLOOD_PLAGUE, true);
                    }
                    if (HasHostMarker(player, MOD_HOST_VIRULENCE))
                        for (uint32 disease : { uint32(SPELL_FROST_FEVER), uint32(SPELL_BLOOD_PLAGUE) })
                            if (Aura* aura = victim->GetAura(disease, player->GetGUID()))
                            {
                                aura->SetMaxDuration(std::max(aura->GetMaxDuration(),
                                    aura->GetDuration() + VIRULENCE_MS));
                                aura->SetDuration(aura->GetDuration() + VIRULENCE_MS);
                            }
                    if (HasHostMarker(player, MOD_HOST_EBON_PLAGUE) && victim->IsAlive())
                        Lasting(player, victim, SPELL_EBON_PLAGUE, EBON_PLAGUE_MS);
                    if (HasHostMarker(player, MOD_HOST_BLIGHTED) && victim->IsAlive())
                        AddDot(player, victim, SPELL_BLIGHTED_BURST, amount * BLIGHTED_SHARE, BLIGHTED_MS);
                }
                if (HasHostMarker(player, MOD_HOST_CORPSE_ECHO) && roll_chance_f(CORPSE_ECHO_CHANCE))
                    echoes.push_back(enemy->GetGUID());
            }
            if (HasHostMarker(player, MOD_HOST_FEAST) && player->HasAura(SPELL_ANTI_MAGIC_SHELL))
                feast += float(player->GetMaxHealth()) * FEAST_PCT / 100.0f;
            DespawnHusk(player, bursting[i]);
        }
        ShowHusks(player);
        if (feast > 0.0f)
        {
            if (AuraEffect const* shield = player->GetAuraEffect(SPELL_ANTI_MAGIC_FEAST, EFFECT_0))
                feast += float(shield->GetAmount());
            Ward(player, player, SPELL_ANTI_MAGIC_FEAST, feast);
        }
        for (ObjectGuid guid : echoes)
            RaiseHusk(player, ObjectAccessor::GetUnit(*player, guid));
        Trace(player, Acore::StringFormat("Husks burst: {}", bursting.size()));
    }

    // Scourge Strike on an enemy with both diseases raises a Husk; Shambling Horde's Blood Strike too (30 sec apart).
    void HostStrike(Player* player, Unit* target, uint32 first)
    {
        State& state = StateOf(player);
        if (first == SPELL_SCOURGE_STRIKE && Diseased(player, target))
            RaiseHusk(player, target);
        else if (first == SPELL_BLOOD_STRIKE && HasHostMarker(player, MOD_HOST_HORDE) && Diseased(player, target)
            && Ready(state.HostHordeAt, HORDE_EVERY_MS))
        {
            state.HostHordeAt = Now();
            RaiseHusk(player, target);
        }
    }

    // A minion of the Hero's struck: the ghoul's Claw on a Husk's enemy, the Gargoyle's strike (Gargoyle's Host).
    void HostMinion(Player* player, Unit* target, uint32 spellId)
    {
        State& state = StateOf(player);
        if (spellId == SPELL_GHOUL_CLAW)
        {
            for (State::Husk const& husk : state.Husks)
                if (husk.Enemy == target->GetGUID())
                {
                    state.HostHasteUntil = Now() + HUSK_HASTE_MS;
                    return;
                }
        }
        else if (spellId == SPELL_GARGOYLE_STRIKE && HasHostMarker(player, MOD_HOST_GARGOYLE)
            && Ready(state.HostGargoyleAt, GARGOYLE_HUSK_EVERY_MS))
        {
            state.HostGargoyleAt = Now();
            RaiseHusk(player, target);
        }
    }

    // Corpse Explosion (the option) with a Husk of the Hero's within 30 yards: every Husk bursts at 130%, no corpse
    // needed; the cast paid for and done here (true: it ends).
    bool HostCorpseExplosion(Player* player, SpellInfo const* spellInfo)
    {
        if (!HasHostMarker(player, MOD_HOST_CORPSE_EXPLOSION))
            return false;
        bool near = false;
        for (State::Husk const& husk : StateOf(player).Husks)
            if (Creature* body = ObjectAccessor::GetCreature(*player, husk.Body);
                body && body->IsWithinDistInMap(player, CORPSE_EXPLOSION_REACH))
                near = true;
        if (!near)
            return false;
        int32 cost = spellInfo->CalcPowerCost(player, spellInfo->GetSchoolMask());
        if (spellInfo->PowerType < MAX_POWERS)
        {
            if (int32(player->GetPower(Powers(spellInfo->PowerType))) < cost)
                return false;
            if (cost > 0)
                player->ModifyPower(Powers(spellInfo->PowerType), -cost);
        }
        player->AddSpellAndCategoryCooldowns(spellInfo, 0);
        player->GetGlobalCooldownMgr().AddGlobalCooldown(spellInfo, 1500);
        HostBurst(player, nullptr, CORPSE_BURST);
        return true;
    }

    // ---- The Returning Glaive ----------------------------------------------------------------------------------

    bool HasGlaiveMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_GLAIVE_MODIFIER_FIRST, modifier);
    }

    Unit* GlaiveHost(Player* player)
    {
        State& state = StateOf(player);
        return state.GlaiveTarget ? ObjectAccessor::GetUnit(*player, state.GlaiveTarget) : nullptr;
    }

    // Recall Glaive in Throw Glaive's place while a glaive is buried.
    void TeachGlaive(Player* player)
    {
        bool on = player->HasAura(SPELL_RUNE_RETURNING_GLAIVE) && !StateOf(player).GlaiveTarget.IsEmpty();
        if (on != player->HasSpell(SPELL_RECALL_GLAIVE))
            LegendaryRunes::ReplaceAbility(player, SPELL_RECALL_GLAIVE, { SPELL_THROW_GLAIVE }, on);
    }

    // The Charges shown on the glaives' enemies (the Anchored stacks; the stack 1 at none).
    void ShowCharges(Player* player)
    {
        State& state = StateOf(player);
        for (ObjectGuid guid : { state.GlaiveTarget, state.GlaiveTwin })
            if (Unit* host = guid ? ObjectAccessor::GetUnit(*player, guid) : nullptr)
                SetStacks(player, host, SPELL_ANCHORED, std::max<uint8>(1, state.GlaiveCharges));
    }

    // The glaives gone from their enemies (their auras taken off quietly), Throw Glaive back.
    void ClearGlaive(Player* player)
    {
        State& state = StateOf(player);
        state.GlaiveRecalling = true;
        for (ObjectGuid guid : { state.GlaiveTarget, state.GlaiveTwin })
            if (Unit* host = guid ? ObjectAccessor::GetUnit(*player, guid) : nullptr)
                host->RemoveAurasDueToSpell(SPELL_ANCHORED, player->GetGUID());
        state.GlaiveRecalling = false;
        state.GlaiveTarget.Clear();
        state.GlaiveTwin.Clear();
        state.GlaiveCharges = 0;
        TeachGlaive(player);
    }

    int32 AnchorLength(Player* player)
    {
        return HasGlaiveMarker(player, MOD_GLAIVE_DEEP_ANCHOR) ? DEEP_ANCHOR_MS : ANCHOR_MS;
    }

    // Throw Glaive's first target: the glaive buried there for 10 sec (Deep Anchor 15), Recall Glaive in its place.
    void GlaiveAnchor(Player* player, Unit* target)
    {
        ClearGlaive(player);
        State& state = StateOf(player);
        state.GlaiveTarget = target->GetGUID();
        state.GlaiveAt = target->GetPosition();
        Lasting(player, target, SPELL_ANCHORED, AnchorLength(player));
        TeachGlaive(player);
        Trace(player, "Glaive anchored");
    }

    // Twin Glaives: the second glaive in the ricochet target (none: the first's), its Charges the first's.
    void GlaiveTwin(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        if (!HasGlaiveMarker(player, MOD_GLAIVE_TWIN) || !state.GlaiveTarget || state.GlaiveTwin)
            return;
        state.GlaiveTwin = target->GetGUID();
        if (target->GetGUID() != state.GlaiveTarget)
            Lasting(player, target, SPELL_ANCHORED, AnchorLength(player));
    }

    // Charges added on the Anchored enemy (5 at most; Deep Anchor 7).
    void GlaiveCharge(Player* player, Unit* target, uint8 count)
    {
        State& state = StateOf(player);
        if (!target || target->GetGUID() != state.GlaiveTarget)
            return;
        uint8 most = HasGlaiveMarker(player, MOD_GLAIVE_DEEP_ANCHOR) ? DEEP_CHARGES : GLAIVE_CHARGES;
        state.GlaiveCharges = std::min<uint8>(most, state.GlaiveCharges + count);
        ShowCharges(player);
    }

    // One glaive's cut from `from` to `to`: every enemy within 1.5 yards of the line (Wide Recall 3), its own enemy
    // double.
    void GlaiveCut(Player* player, Position const& from, Position const& to, Unit* host, float hit,
        std::vector<Unit*>* cut = nullptr)
    {
        float halfWidth = HasGlaiveMarker(player, MOD_GLAIVE_WIDE) ? GLAIVE_WIDE_HALF_WIDTH : RECALL_HALF_WIDTH;
        std::vector<std::pair<Unit*, float>> struck;
        if (Valid(player, host))
            struck.emplace_back(host, hit * RECALL_ANCHORED);
        for (Unit* enemy : EnemiesAround(player, player, from.GetExactDist2d(&to) + halfWidth + 5.0f))
            if (enemy != host && SegmentDist(enemy->GetPosition(), from, to) <= halfWidth + enemy->GetCombatReach())
                struck.emplace_back(enemy, hit);
        for (auto const& [enemy, amount] : struck)
        {
            Strike(player, enemy, SPELL_GLAIVE_RECALL, amount);
            if (HasGlaiveMarker(player, MOD_GLAIVE_RENDING) && enemy->IsAlive())
                AddDot(player, enemy, SPELL_RENDING_RECALL, amount * RENDING_RECALL_SHARE, RENDING_RECALL_MS);
            if (cut)
                cut->push_back(enemy);
        }
    }

    // The recall (share of it: Fel Rush's 60%), along the line from `from` (the Hero; Fel Rush: the dash's start) to
    // `to` (none given: where the glaive lies): 10% of attack power plus 7% a Charge, the Hero's Shadow bonuses in it;
    // the catch's options; Throw Glaive back.
    void GlaiveRecall(Player* player, float share, Position const& from, Position const* to = nullptr,
        bool stun = false)
    {
        State& state = StateOf(player);
        if (!state.GlaiveTarget || state.GlaiveRecalling)
            return;
        state.GlaiveRecalling = true;
        Unit* host = GlaiveHost(player);
        if (host && host->IsInMap(player))
            state.GlaiveAt = host->GetPosition();
        uint8 charges = state.GlaiveCharges;
        float hit = AttackPower(player) * (RECALL_AP + RECALL_CHARGE_AP * float(charges))
            * SchoolBonus(player, SPELL_SCHOOL_MASK_SHADOW) * share;
        Position end = to ? *to : state.GlaiveAt;
        std::vector<Unit*> cut;
        GlaiveCut(player, from, end, host, hit, &cut);
        if (Unit* twin = state.GlaiveTwin ? ObjectAccessor::GetUnit(*player, state.GlaiveTwin) : nullptr)
        {
            if (twin == host)
                Strike(player, twin, SPELL_GLAIVE_RECALL, hit * RECALL_ANCHORED * TWIN_SHARE);
            else if (twin->IsInMap(player))
                GlaiveCut(player, from, twin->GetPosition(), twin, hit * TWIN_SHARE, &cut);
        }
        if (stun)
            for (Unit* enemy : cut)
                if (enemy->IsAlive())
                    Lasting(player, enemy, SPELL_NOVA_RECALL, NOVA_STUN_MS);
        if (HasGlaiveMarker(player, MOD_GLAIVE_HUNGERING))
            player->ModifyPower(POWER_RAGE, HUNGERING_RAGE * int32(charges));
        if (charges >= FULL_CATCH && HasGlaiveMarker(player, MOD_GLAIVE_MOMENTUM))
            player->ModifySpellCooldown(SPELL_THROW_GLAIVE, -MOMENTUM_SOONER_MS);
        if (charges >= FULL_CATCH && HasGlaiveMarker(player, MOD_GLAIVE_BLURRED))
        {
            Lasting(player, player, SPELL_BLUR, BLURRED_MS);
            state.GlaiveBlurUntil = Now() + BLURRED_MS;
        }
        state.GlaiveRecalling = false;
        ClearGlaive(player);
        Trace(player, Acore::StringFormat("Glaive recalled: {} Charges", charges));
    }

    // Chaos Strike: 5% more a Charge on the Anchored enemy (Blurred Catch: 25% more on any while it lasts).
    float GlaiveStrikeDamage(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        float more = 1.0f;
        if (state.GlaiveTarget && target->GetGUID() == state.GlaiveTarget)
            more += GLAIVE_STRIKE_MORE * float(state.GlaiveCharges);
        if (state.GlaiveBlurUntil && Now() < state.GlaiveBlurUntil)
            more *= BLURRED_MORE;
        return more;
    }

    // The Demon Hunter's hits on the Anchored enemy: Chaos Strike (1; Demonic Anchor 2 in Metamorphosis), Blade
    // Dance (1 a dance), Eye Beam (1 every 0.5 sec; Eye of the Glaive 0.2), Felblade (Felblade Anchor 3).
    void GlaiveHit(Player* player, Unit* target, uint32 first, bool original)
    {
        State& state = StateOf(player);
        if (!state.GlaiveTarget || target->GetGUID() != state.GlaiveTarget)
            return;
        switch (first)
        {
            case SPELL_CHAOS_STRIKE:
                if (original)
                    GlaiveCharge(player, target, HasGlaiveMarker(player, MOD_GLAIVE_DEMONIC)
                        && player->HasAura(SPELL_METAMORPHOSIS_DH) ? DEMONIC_CHARGES : 1);
                break;
            case SPELL_BLADE_DANCE_STRIKE:
            case SPELL_BLADE_DANCE_FINAL:
                if (Ready(state.GlaiveDanceAt, DANCE_CHARGE_MS))
                {
                    state.GlaiveDanceAt = Now();
                    GlaiveCharge(player, target, 1);
                }
                break;
            case SPELL_EYE_BEAM_TICK:
                if (Ready(state.GlaiveEyeAt, HasGlaiveMarker(player, MOD_GLAIVE_EYE) ? EYE_OF_THE_GLAIVE_MS
                    : EYE_CHARGE_MS))
                {
                    state.GlaiveEyeAt = Now();
                    GlaiveCharge(player, target, 1);
                }
                break;
            case SPELL_FELBLADE:
                if (original && HasGlaiveMarker(player, MOD_GLAIVE_FELBLADE))
                    GlaiveCharge(player, target, FELBLADE_CHARGES);
                break;
            default:
                break;
        }
    }

    // Fel Rush begun: once the dash is done (a snap), through the Anchored enemy it recalls the glaive at 60% (Fel
    // Rush Recall 100%), the dash the recall's line.
    void GlaiveRush(Player* player)
    {
        ObjectGuid guid = player->GetGUID();
        Position from = player->GetPosition();
        player->m_Events.AddEventAtOffset([player, guid, from]()
        {
            if (!player->IsInWorld() || player->GetGUID() != guid)
                return;
            Unit* host = GlaiveHost(player);
            Position to = player->GetPosition();
            float halfWidth = HasGlaiveMarker(player, MOD_GLAIVE_WIDE) ? GLAIVE_WIDE_HALF_WIDTH : RECALL_HALF_WIDTH;
            if (!host || !host->IsInMap(player)
                || SegmentDist(host->GetPosition(), from, to) > halfWidth + host->GetCombatReach())
                return;
            GlaiveRecall(player, HasGlaiveMarker(player, MOD_GLAIVE_FEL_RUSH) ? 1.0f : FEL_RUSH_RECALL, from, &to);
        }, Milliseconds(FEL_RUSH_DASH_MS));
    }

    // The Demon Hunter's casts with the glaive buried: Chaos Nova (Nova Recall: 3 Charges within 8 yards, then the
    // recall, stunning), Fel Barrage's pulses (Barrage Glaive), Vengeful Retreat (Vengeful Catch), Fel Rush.
    void GlaiveCast(Player* player, uint32 first)
    {
        State& state = StateOf(player);
        if (!state.GlaiveTarget)
            return;
        Unit* host = GlaiveHost(player);
        bool near = host && host->IsWithinDistInMap(player, GLAIVE_NEAR);
        switch (first)
        {
            case SPELL_CHAOS_NOVA:
                if (HasGlaiveMarker(player, MOD_GLAIVE_NOVA) && near)
                {
                    GlaiveCharge(player, host, NOVA_CHARGES);
                    GlaiveRecall(player, 1.0f, player->GetPosition(), nullptr, true);
                }
                break;
            case SPELL_FEL_BARRAGE_PULSE:
                if (HasGlaiveMarker(player, MOD_GLAIVE_BARRAGE) && near
                    && Ready(state.GlaiveBarrageAt, BARRAGE_CHARGE_MS))
                {
                    state.GlaiveBarrageAt = Now();
                    GlaiveCharge(player, host, 1);
                }
                break;
            case SPELL_VENGEFUL_RETREAT:
                if (HasGlaiveMarker(player, MOD_GLAIVE_VENGEFUL))
                    GlaiveRecall(player, 1.0f, player->GetPosition());
                break;
            case SPELL_FEL_RUSH:
                GlaiveRush(player);
                break;
            default:
                break;
        }
    }

    // Searing Anchor's burn (4% of attack power as Shadow a second); a glaive whose enemy is gone comes back.
    void GlaiveTick(Player* player)
    {
        State& state = StateOf(player);
        Unit* host = GlaiveHost(player);
        if (!host || !host->IsInMap(player))
        {
            GlaiveRecall(player, 1.0f, player->GetPosition());
            return;
        }
        state.GlaiveAt = host->GetPosition();
        if (HasGlaiveMarker(player, MOD_GLAIVE_SEARING) && Valid(player, host)
            && Ready(state.GlaiveSearAt, SEARING_EVERY_MS))
        {
            state.GlaiveSearAt = Now();
            Strike(player, host, SPELL_SEARING_ANCHOR, AttackPower(player) * SEARING_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_SHADOW));
        }
    }

    // ---- The Final Verdict -------------------------------------------------------------------------------------

    bool HasVerdictMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_VERDICT_MODIFIER_FIRST, modifier);
    }

    // The Verdict's power: the higher of Holy spell power and half the attack power.
    float VerdictPower(Player* player)
    {
        return std::max(float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_HOLY)), AttackPower(player) / 2.0f);
    }

    uint8 HeroZeal(Player* player)
    {
        return StacksOf(player, player, SPELL_ZEAL);
    }

    void GainZeal(Player* player, uint8 count)
    {
        if (count)
            SetStacks(player, player, SPELL_ZEAL, std::min<uint8>(ZEAL_MOST, HeroZeal(player) + count), ZEAL_MS);
    }

    // A Verdict of zeal on the enemy: 40% of power plus 45% a Zeal, the Holy bonuses, and the options raising it
    // (Heavy Hammer, Consecrated Verdict, Final Judgement).
    float VerdictAmount(Player* player, Unit* target, uint8 zeal)
    {
        float amount = VerdictPower(player) * (VERDICT_POWER + VERDICT_ZEAL * float(zeal))
            * SchoolBonus(player, SPELL_SCHOOL_MASK_HOLY);
        if (HasVerdictMarker(player, MOD_VERDICT_HEAVY))
            amount *= HEAVY_HAMMER;
        if (HasVerdictMarker(player, MOD_VERDICT_CONSECRATED) && InOwnGround(player, SPELL_CONSECRATION, target))
            amount *= CONSECRATED_VERDICT;
        if (HasVerdictMarker(player, MOD_VERDICT_FINAL) && target->GetHealthPct() < FINAL_JUDGEMENT_BELOW_PCT)
            amount *= FINAL_JUDGEMENT;
        return amount;
    }

    // Seal of Righteousness' strike as the seal deals it (2.2% of attack power plus 4.4% of Holy spell power, times
    // the weapon's speed): the Verdict's own (Righteous Cadence leaves them out).
    void VerdictSeal(Player* player, Unit* target)
    {
        float holy = float(player->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_HOLY)
            + target->SpellBaseDamageBonusTaken(SPELL_SCHOOL_MASK_HOLY));
        int32 bp = std::max<int32>(0, int32((AttackPower(player) * SEAL_AP + SEAL_SP * holy)
            * float(player->GetAttackTime(BASE_ATTACK)) / 1000.0f));
        State& state = StateOf(player);
        state.VerdictSealing = true;
        player->CastCustomSpell(SPELL_SEAL_OF_RIGHTEOUSNESS_HIT, SPELLVALUE_BASE_POINT0, bp, target, true);
        state.VerdictSealing = false;
    }

    // Judgement landing on an enemy: all the Zeal spent on the Verdict, its seal strikes, its options.
    void VerdictJudged(Player* player, Unit* target)
    {
        uint8 zeal = HeroZeal(player);
        player->RemoveAurasDueToSpell(SPELL_ZEAL);
        float amount = VerdictAmount(player, target, zeal);
        bool consecrated = HasVerdictMarker(player, MOD_VERDICT_CONSECRATED)
            && InOwnGround(player, SPELL_CONSECRATION, target);
        if (HasVerdictMarker(player, MOD_VERDICT_SENTENCE))
            Lasting(player, target, SPELL_VERDICT_SENTENCE, VERDICT_SENTENCE_MS);    // the Verdict in its 15% too
        Strike(player, target, SPELL_VERDICT, amount);
        if (consecrated)
            for (Unit* enemy : EnemiesAround(player, player, VERDICT_GROUND_REACH))
                if (enemy != target && InOwnGround(player, SPELL_CONSECRATION, enemy))
                    Strike(player, enemy, SPELL_VERDICT, amount * CONSECRATED_SHARE);
        if (player->HasAura(SPELL_SEAL_OF_RIGHTEOUSNESS))
            for (uint8 i = 0; i < zeal && target->IsAlive(); ++i)
                VerdictSeal(player, target);
        if (target->IsAlive() && target->GetHealthPct() < VERDICT_HAMMER_PCT)
            Sooner(player, SPELL_HAMMER_OF_WRATH, 0);
        if (HasVerdictMarker(player, MOD_VERDICT_ECHOING))
        {
            ObjectGuid guid = player->GetGUID(), victim = target->GetGUID();
            float echo = amount * ECHOING_VERDICT_SHARE;
            player->m_Events.AddEventAtOffset([player, guid, victim, echo]()
            {
                if (!player->IsInWorld() || player->GetGUID() != guid)
                    return;
                if (Unit* enemy = ObjectAccessor::GetUnit(*player, victim); Valid(player, enemy))
                    Strike(player, enemy, SPELL_VERDICT, echo);
            }, Milliseconds(ECHOING_VERDICT_MS));
        }
        if (HasVerdictMarker(player, MOD_VERDICT_EXORCIST))
        {
            Sooner(player, SPELL_EXORCISM, 0);
            Renew(player, SPELL_EXORCIST_VERDICT);
        }
        if (HasVerdictMarker(player, MOD_VERDICT_CRUSADER))
        {
            Sooner(player, SPELL_CRUSADER_STRIKE, 0);
            Lasting(player, player, SPELL_CRUSADER_VERDICT, CRUSADER_VERDICT_MS);
        }
        if (HasVerdictMarker(player, MOD_VERDICT_BURNING) && target->IsAlive())
            AddDot(player, target, SPELL_BURNING_SENTENCE, amount * BURNING_SENTENCE_SHARE, BURNING_SENTENCE_MS);
        if (HasVerdictMarker(player, MOD_VERDICT_MOMENTUM) && zeal >= MOMENTUM_ZEAL)
            Lasting(player, player, SPELL_ZEALOUS_MOMENTUM, ZEALOUS_MOMENTUM_MS);
        if (HasVerdictMarker(player, MOD_VERDICT_WRATHFUL) && zeal)
            Sooner(player, SPELL_AVENGING_WRATH, WRATHFUL_VERDICT_SOONER_MS * int32(zeal));
        Trace(player, Acore::StringFormat("Verdict: {} Zeal", zeal));
    }

    // The Zeal sources cast (struck: the enemies a Divine Storm struck): Crusader Strike (Fervent Strikes 2, 1 more
    // in Avenging Wrath), Divine Storm (Storm of Zeal: one an enemy, 3 at most, 2 on a lone one), Exorcism (Exorcist
    // Zeal 2; Exorcist Verdict's lesser Verdict), Hammer of Wrath.
    void VerdictZeal(Player* player, uint32 first, Unit* target, uint8 struck)
    {
        switch (first)
        {
            case SPELL_CRUSADER_STRIKE:
                GainZeal(player, (HasVerdictMarker(player, MOD_VERDICT_FERVENT) ? 2 : 1)
                    + (player->HasAura(SPELL_AVENGING_WRATH) ? 1 : 0));
                break;
            case SPELL_DIVINE_STORM:
                GainZeal(player, !HasVerdictMarker(player, MOD_VERDICT_STORM) ? 1 : struck <= 1 ? STORM_ZEAL_LONE
                    : std::min(struck, STORM_ZEAL_MOST));
                break;
            case SPELL_EXORCISM:
                GainZeal(player, HasVerdictMarker(player, MOD_VERDICT_EXORCIST_ZEAL) ? 2 : 1);
                if (HasVerdictMarker(player, MOD_VERDICT_EXORCIST) && Valid(player, target))
                    Strike(player, target, SPELL_VERDICT, VerdictAmount(player, target, HeroZeal(player))
                        * EXORCIST_SHARE);
                break;
            case SPELL_HAMMER_OF_WRATH:
                GainZeal(player, 1);
                break;
            default:
                break;
        }
    }

    // The Verdict's riders on the Paladin's hits: Crusader Verdict's (the next Crusader Strike 80% of power more as
    // Holy), Righteous Cadence (every 4th seal strike a Zeal).
    void VerdictHit(Player* player, Unit* target, uint32 first, bool original)
    {
        State& state = StateOf(player);
        if (first == SPELL_CRUSADER_STRIKE && original && player->HasAura(SPELL_CRUSADER_VERDICT))
        {
            player->RemoveAurasDueToSpell(SPELL_CRUSADER_VERDICT);
            Strike(player, target, SPELL_CRUSADER_VERDICT_HIT, VerdictPower(player) * CRUSADER_VERDICT_POWER
                * SchoolBonus(player, SPELL_SCHOOL_MASK_HOLY));
        }
        if (first == SPELL_SEAL_OF_RIGHTEOUSNESS_HIT && !state.VerdictSealing
            && HasVerdictMarker(player, MOD_VERDICT_CADENCE) && ++state.VerdictSeals >= CADENCE_SEALS)
        {
            state.VerdictSeals = 0;
            GainZeal(player, 1);
        }
    }

    // ---- The Rising Dragon -------------------------------------------------------------------------------------

    bool HasDragonMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_DRAGON_MODIFIER_FIRST, modifier);
    }

    uint8 DragonCoils(Player* player)
    {
        return StacksOf(player, player, SPELL_DRAGON_COIL);
    }

    void AddCoils(Player* player, uint8 count)
    {
        if (!count)
            return;
        uint8 coils = std::min<uint8>(DRAGON_COILS, DragonCoils(player) + count);
        SetStacks(player, player, SPELL_DRAGON_COIL, coils, DRAGON_COIL_MS,
            HasDragonMarker(player, MOD_DRAGON_UNBROKEN) ? UNBROKEN_COIL_PCT : COIL_PCT);
        Trace(player, Acore::StringFormat("Dragon Coils: {}", coils));
    }

    // A Windwalker strike cast (points: Spinning Crane Kick's combo points): a Coil if unlike the last (Unbroken
    // Flow: always), Tiger Flow's, Blackout Combo's and Crane Flow's more.
    void DragonStrike(Player* player, uint32 first, uint8 points)
    {
        State& state = StateOf(player);
        uint32 last = state.DragonLast;
        state.DragonLast = first;
        if (first == last && !HasDragonMarker(player, MOD_DRAGON_UNBROKEN))
            return;
        uint8 coils = 1;
        if (first == SPELL_TIGER_PALM && HasDragonMarker(player, MOD_DRAGON_TIGER_FLOW))
            coils = TIGER_FLOW_COILS;
        else if (first == SPELL_BLACKOUT_KICK && last == SPELL_TIGER_PALM
            && HasDragonMarker(player, MOD_DRAGON_BLACKOUT_COMBO))
            coils = BLACKOUT_COMBO_COILS;
        else if (first == SPELL_SPINNING_CRANE_KICK && HasDragonMarker(player, MOD_DRAGON_CRANE_FLOW)
            && points > CRANE_FLOW_PAST)
            coils += points - CRANE_FLOW_PAST;
        AddCoils(player, coils);
    }

    // Rising Sun Kick at 5 Coils landed: Rising Dragon. The Coils spent; the dragon (75% of attack power as Nature, a
    // melee strike); its options.
    void DragonRise(Player* player, Unit* target)
    {
        player->RemoveAurasDueToSpell(SPELL_DRAGON_COIL);
        StateOf(player).DragonLast = SPELL_RISING_SUN_KICK;
        float amount = AttackPower(player) * DRAGON_AP * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE);
        if (HasDragonMarker(player, MOD_DRAGON_GREATER))
            amount *= GREATER_DRAGON;
        if (HasDragonMarker(player, MOD_DRAGON_ANCIENT) && target->GetHealthPct() < ANCIENT_BELOW_PCT)
            amount *= ANCIENT_DRAGON;
        Strike(player, target, SPELL_RISING_DRAGON, amount);
        if (HasDragonMarker(player, MOD_DRAGON_BREATH))
            for (Unit* enemy : EnemiesAround(player, target, BREATH_RANGE))
                Strike(player, enemy, SPELL_DRAGONS_BREATH, amount * BREATH_SHARE);
        if (HasDragonMarker(player, MOD_DRAGON_TWIN))
        {
            ObjectGuid guid = player->GetGUID(), victim = target->GetGUID();
            float twin = amount * TWIN_DRAGON_SHARE;
            player->m_Events.AddEventAtOffset([player, guid, victim, twin]()
            {
                if (!player->IsInWorld() || player->GetGUID() != guid)
                    return;
                if (Unit* enemy = ObjectAccessor::GetUnit(*player, victim); Valid(player, enemy))
                    Strike(player, enemy, SPELL_RISING_DRAGON, twin);
            }, Milliseconds(TWIN_DRAGON_MS));
        }
        if (HasDragonMarker(player, MOD_DRAGON_COILING) && target->IsAlive())
            AddDot(player, target, SPELL_COILING_DRAGON, amount * COILING_SHARE, COILING_MS);
        if (HasDragonMarker(player, MOD_DRAGON_SERPENTS_WAKE))
        {
            Sooner(player, SPELL_WHIRLING_DRAGON_PUNCH, 0);
            Lasting(player, player, SPELL_SERPENTS_WAKE, SERPENT_MS);
        }
        if (HasDragonMarker(player, MOD_DRAGON_STORM))
            Sooner(player, SPELL_STORM_EARTH_AND_FIRE, STORM_DRAGON_SOONER_MS);
        if (HasDragonMarker(player, MOD_DRAGON_INNER_PEACE))
            player->EnergizeBySpell(player, SPELL_RISING_DRAGON, INNER_PEACE_ENERGY, POWER_ENERGY);
        if (HasDragonMarker(player, MOD_DRAGON_BLACKOUT_STRIKE))
        {
            Sooner(player, SPELL_BLACKOUT_KICK, 0);
            SetStacks(player, player, SPELL_BLACKOUT_STRIKE, BLACKOUT_STRIKES, SERPENT_MS);
        }
        if (HasDragonMarker(player, MOD_DRAGON_COMBO))
            player->AddComboPoints(target, DRAGON_COMBO_POINTS);
        Trace(player, "Rising Dragon");
    }

    // Blackout Strike (the next 2 Blackout Kicks 100% more) and Serpent's Wake (the next Whirling Dragon Punch 50%
    // more) on those strikes' damage.
    float DragonDamage(Player* player, uint32 spellId, uint32 first, bool original)
    {
        if (first == SPELL_BLACKOUT_KICK && original)
            if (uint8 strikes = StacksOf(player, player, SPELL_BLACKOUT_STRIKE))
            {
                SetStacks(player, player, SPELL_BLACKOUT_STRIKE, strikes - 1);
                return BLACKOUT_STRIKE_MORE;
            }
        uint32 until = StateOf(player).SerpentUntil;
        if (spellId == SPELL_WHIRLING_DRAGON_STRIKE && until && Now() < until)
            return SERPENTS_WAKE;
        return 1.0f;
    }

    // ---- Their abilities, to the rune bound (spell_titan_rune_extended_hit) ----------------------------------------

    // What one cast of the Hero's has done for these runes (each SpellScript its own).
    struct StrikerSpell
    {
        bool Crescendo = false, Dragon = false, Spent = false, Carved = false;
        uint8 Struck = 0;                           // the enemies a Divine Storm struck
        int32 Rage = -1;                            // Executioner's Crescendo: the Rage before its free Execute
    };

    // A hit about to land (OnHit): what these runes make of its damage.
    float StrikerDamage(Player* player, Unit* target, Spell const* spell, StrikerSpell& cast)
    {
        SpellInfo const* info = spell->GetSpellInfo();
        uint32 first = LegendaryRunes::CountsAs(info);
        bool original = LegendaryRunes::IsOriginal(spell);
        float more = 1.0f;
        if (player->HasAura(SPELL_RUNE_CRIMSON_TEMPO))
        {
            if ((first == SPELL_MORTAL_STRIKE || first == SPELL_BLOODTHIRST) && original && !cast.Spent)
            {
                float crescendo = TempoDamage(player);
                cast.Crescendo = crescendo > 1.0f;
                more *= crescendo;
            }
            if (info->Id == SPELL_EXECUTE_DAMAGE && player->HasAura(SPELL_EXECUTIONERS_CRESCENDO))
                more *= EXECUTIONERS_MORE;
            if (info->Id == SPELL_BLADESTORM_SPIN && InBladeFinale(player))
                more *= BLADESTORM_MORE;
        }
        if (player->HasAura(SPELL_RUNE_RETURNING_GLAIVE) && first == SPELL_CHAOS_STRIKE && original)
            more *= GlaiveStrikeDamage(player, target);
        if (player->HasAura(SPELL_RUNE_RISING_DRAGON))
        {
            if (first == SPELL_RISING_SUN_KICK && original && !cast.Spent && DragonCoils(player) >= DRAGON_COILS)
                cast.Dragon = true;
            more *= DragonDamage(player, info->Id, first, original);
        }
        return more;
    }

    // A hit landed (AfterHit).
    void StrikerHit(Player* player, Unit* target, Spell const* spell, float damage, StrikerSpell& cast)
    {
        SpellInfo const* info = spell->GetSpellInfo();
        uint32 first = LegendaryRunes::CountsAs(info);
        bool original = LegendaryRunes::IsOriginal(spell);
        if (target == player || !player->IsHostileTo(target))
            return;
        if (player->HasAura(SPELL_RUNE_CRIMSON_TEMPO))
        {
            if (cast.Crescendo)
            {
                cast.Crescendo = false;
                cast.Spent = true;                  // the Crescendo opened the next Tempo: the cast renews nothing
                TempoCrescendo(player, target, first, damage);
            }
            if (info->Id == SPELL_EXECUTE_DAMAGE)
                TempoExecute(player, target);
        }
        if (player->HasAura(SPELL_RUNE_CONDEMNED))
        {
            if (first == SPELL_REND && original)
                CondemnedMark(player, target);
            else if (info->Id == SPELL_EXECUTE_DAMAGE && IsCondemned(player, target))
                CondemnedSentence(player, target);
            else if (info->Id == SPELL_BLADESTORM_SPIN && HasCondemnedMarker(player, MOD_CONDEMNED_STEEL))
                CondemnedCarve(player, target, 1);
            else if (original && !cast.Carved && IsCondemned(player, target))
            {
                uint8 wounds = 0;
                switch (first)
                {
                    case SPELL_MORTAL_STRIKE:
                        wounds = HasCondemnedMarker(player, MOD_CONDEMNED_WRATHFUL)
                            && player->HasAura(SPELL_DEATH_WISH) ? WRATHFUL_WOUNDS : 2;
                        break;
                    case SPELL_SLAM:
                        wounds = HasCondemnedMarker(player, MOD_CONDEMNED_MEASURED) ? 2 : 1;
                        break;
                    case SPELL_OVERPOWER:
                        wounds = 2;
                        break;
                    case SPELL_WHIRLWIND:
                        wounds = 1;
                        break;
                    case SPELL_HEROIC_STRIKE:
                    case SPELL_CLEAVE:
                        if (HasCondemnedMarker(player, MOD_CONDEMNED_CRUEL))
                        {
                            wounds = 1;
                            player->ModifyPower(POWER_RAGE, CRUEL_RAGE);
                        }
                        break;
                    default:
                        break;
                }
                if (wounds)
                {
                    cast.Carved = true;             // one ability, once (Whirlwind and Cleave strike several)
                    CondemnedCarve(player, target, wounds);
                }
            }
        }
        if (player->HasAura(SPELL_RUNE_FESTERING_HOST) && original)
        {
            if (first == SPELL_SCOURGE_STRIKE || first == SPELL_BLOOD_STRIKE)
                HostStrike(player, target, first);
            else if (first == SPELL_DEATH_COIL_DK)
                HostBurst(player, target, 1.0f);
        }
        if (player->HasAura(SPELL_RUNE_RETURNING_GLAIVE))
            GlaiveHit(player, target, first, original);
        if (player->HasAura(SPELL_RUNE_FINAL_VERDICT))
        {
            if ((first == SPELL_JUDGEMENT_OF_LIGHT || first == SPELL_JUDGEMENT_OF_WISDOM
                || first == SPELL_JUDGEMENT_OF_JUSTICE) && original && player->IsValidAttackTarget(target))
                VerdictJudged(player, target);
            if (first == SPELL_DIVINE_STORM && original)
                ++cast.Struck;
            VerdictHit(player, target, first, original);
        }
        if (player->HasAura(SPELL_RUNE_RISING_DRAGON) && cast.Dragon)
        {
            cast.Dragon = false;
            cast.Spent = true;                      // the kick spent the Coils: it adds none
            DragonRise(player, target);
        }
    }

    // A cast done (AfterCast; target: its explicit one).
    void StrikerCast(Player* player, Spell const* spell, Unit* target, StrikerSpell& cast)
    {
        SpellInfo const* info = spell->GetSpellInfo();
        uint32 first = info->GetFirstRankSpell()->Id;
        bool original = !spell->IsTriggered();
        if (player->HasAura(SPELL_RUNE_CRIMSON_TEMPO))
        {
            if (info->Id == SPELL_BLADESTORM_SPIN && InBladeFinale(player))
                CrescendoWave(player, player->GetVictim(), StateOf(player).BladeFinaleBeats, BLADESTORM_WAVE);
            if (original)
                switch (first)
                {
                    case SPELL_MORTAL_STRIKE:
                    case SPELL_BLOODTHIRST:
                        if (!cast.Spent)
                            RenewTempo(player, first);
                        break;
                    case SPELL_BLADESTORM:
                        TempoBladestorm(player);
                        break;
                    case SPELL_EXECUTE:
                        if (cast.Rage >= 0)
                        {
                            player->RemoveAurasDueToSpell(SPELL_EXECUTIONERS_CRESCENDO);
                            player->SetPower(POWER_RAGE, std::max<uint32>(player->GetPower(POWER_RAGE),
                                uint32(cast.Rage)));
                        }
                        TempoBeat(player, first, target);
                        break;
                    case SPELL_OVERPOWER: case SPELL_SLAM: case SPELL_WHIRLWIND: case SPELL_HEROIC_STRIKE:
                    case SPELL_CLEAVE: case SPELL_REND: case SPELL_HAMSTRING: case SPELL_VICTORY_RUSH:
                        TempoBeat(player, first, target);
                        break;
                    default:
                        break;
                }
        }
        if (player->HasAura(SPELL_RUNE_CONDEMNED) && original)
        {
            if (first == SPELL_EXECUTE)
                StateOf(player).SentenceWounds = 0;     // a Sentence whose Execute never landed
            if (first == SPELL_BERSERKER_RAGE && HasCondemnedMarker(player, MOD_CONDEMNED_BERSERKER))
            {
                State& state = StateOf(player);
                CondemnedCarve(player, state.CondemnedTarget ? ObjectAccessor::GetUnit(*player, state.CondemnedTarget)
                    : nullptr, BERSERKER_WOUNDS);
                player->ModifyPower(POWER_RAGE, BERSERKER_RAGE_GAIN);
            }
        }
        if (player->HasAura(SPELL_RUNE_FESTERING_HOST) && original && first == SPELL_PESTILENCE && target)
            HostBurst(player, target, HasHostMarker(player, MOD_HOST_PLAGUE_BURST) ? PLAGUE_BURST : HUSK_PESTILENCE);
        if (player->HasAura(SPELL_RUNE_RETURNING_GLAIVE) && (original || first == SPELL_FEL_BARRAGE_PULSE))
            GlaiveCast(player, first);
        if (player->HasAura(SPELL_RUNE_FINAL_VERDICT) && original)
            VerdictZeal(player, first, target, cast.Struck);
        if (player->HasAura(SPELL_RUNE_RISING_DRAGON))
        {
            if (first == SPELL_FISTS_OF_FURY_STRIKE && HasDragonMarker(player, MOD_DRAGON_FISTS))
                AddCoils(player, 1);
            if (original && first == SPELL_WHIRLING_DRAGON_PUNCH && player->HasAura(SPELL_SERPENTS_WAKE))
            {
                player->RemoveAurasDueToSpell(SPELL_SERPENTS_WAKE);
                StateOf(player).SerpentUntil = Now() + SERPENT_SPIN_MS;
            }
            if (original && !cast.Spent)
                switch (first)
                {
                    case SPELL_SPINNING_CRANE_KICK:
                    {
                        AuraEffect const* points = player->GetAuraEffect(SPELL_SPINNING_CRANE_KICK, EFFECT_0);
                        DragonStrike(player, first, points ? uint8(std::clamp<int32>(points->GetAmount(), 1, 5)) : 1);
                        break;
                    }
                    case SPELL_TIGER_PALM: case SPELL_BLACKOUT_KICK: case SPELL_RISING_SUN_KICK:
                    case SPELL_FISTS_OF_FURY: case SPELL_WHIRLING_DRAGON_PUNCH:
                        DragonStrike(player, first, 0);
                        break;
                    default:
                        break;
                }
        }
    }

    // A cast being checked (OnCheckCast): Executioner's Crescendo's free Execute (its Rage kept); the Festering
    // Host's Corpse Explosion (done here: true ends the cast).
    bool StrikerCheck(Player* player, Spell const* spell, StrikerSpell& cast)
    {
        if (spell->IsTriggered())
            return false;
        uint32 first = spell->GetSpellInfo()->GetFirstRankSpell()->Id;
        if (first == SPELL_EXECUTE && player->HasAura(SPELL_RUNE_CRIMSON_TEMPO)
            && player->HasAura(SPELL_EXECUTIONERS_CRESCENDO))
            cast.Rage = int32(player->GetPower(POWER_RAGE));
        if (first == SPELL_CORPSE_EXPLOSION && player->HasAura(SPELL_RUNE_FESTERING_HOST))
            return HostCorpseExplosion(player, spell->GetSpellInfo());
        return false;
    }

    // A cast beginning (BeforeCast): the Condemned's Sentence takes its Wounds.
    void StrikerBefore(Player* player, Spell const* spell, Unit* target)
    {
        if (target && !spell->IsTriggered() && spell->GetSpellInfo()->GetFirstRankSpell()->Id == SPELL_EXECUTE
            && player->HasAura(SPELL_RUNE_CONDEMNED))
            CondemnedExecute(player, target);
    }

    // Their timers (OnPlayerUpdate).
    void StrikerTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (state.TempoUntil || player->HasAura(SPELL_TEMPO_BEAT))
            TempoTick(player, diff);
        if (!state.Husks.empty())
            HostTick(player);
        if (state.GlaiveTarget)
            GlaiveTick(player);
    }

    // What they leave (death, logout, a rune or spec change).
    void ClearStrikers(Player* player)
    {
        State& state = StateOf(player);
        state.TempoUntil = state.BladeFinaleUntil = 0;
        for (uint32 spell : { SPELL_TEMPO_BEAT, SPELL_EXECUTIONERS_CRESCENDO, SPELL_ZEAL, SPELL_CRUSADER_VERDICT,
                              SPELL_EXORCIST_VERDICT, SPELL_DRAGON_COIL, SPELL_BLACKOUT_STRIKE, SPELL_SERPENTS_WAKE })
            player->RemoveAurasDueToSpell(spell);
        if (Unit* condemned = state.CondemnedTarget ? ObjectAccessor::GetUnit(*player, state.CondemnedTarget) : nullptr)
        {
            condemned->RemoveAurasDueToSpell(SPELL_CONDEMNED, player->GetGUID());
            condemned->RemoveAurasDueToSpell(SPELL_CONDEMNED_WOUND, player->GetGUID());
        }
        state.CondemnedTarget.Clear();
        state.SentenceWounds = 0;
        DismissHusks(player);
        ClearGlaive(player);
        state.DragonLast = state.SerpentUntil = 0;
        state.VerdictSeals = 0;
    }

    // ---- The rune's auras ------------------------------------------------------------------------------------

    std::vector<uint32> RuneAuras()
    {
        std::vector<uint32> auras;
        for (RuneDef const& rune : Catalog())
        {
            auras.push_back(rune.Aura);
            for (uint32 i = 0; i < uint32(SLOTS * rune.Choices); ++i)
                auras.push_back(rune.MarkerFirst + i);
        }
        return auras;
    }

    // The level a rune slot opens at.
    uint8 SlotUnlock(uint8 runeSlot)
    {
        return runeSlot ? SECOND_UNLOCK_LEVEL : UNLOCK_LEVEL;
    }

    // The active spec's runes and their modifiers as auras (the first from UNLOCK_LEVEL, the second from
    // SECOND_UNLOCK_LEVEL). Each rune's markers are its own spells: both runes' sit side by side.
    void Apply(Player* player)
    {
        for (uint32 spell : RuneAuras())
            player->RemoveAurasDueToSpell(spell);
        bool any = false, paragon = false, duelist = false, dawn = false, trueshot = false;
        for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
        {
            Choice const& choice = ActiveChoice(player, runeSlot);
            RuneDef const* rune = FindRune(choice.Rune);
            if (!rune || player->GetLevel() < SlotUnlock(runeSlot))
                continue;
            any = true;
            paragon |= rune->Id == RUNE_SANCTIFIED_PARAGON;
            duelist |= rune->Id == RUNE_DUELIST;
            dawn |= rune->Id == RUNE_DAWNBOUND_CRUSADER;
            trueshot |= rune->Id == RUNE_TRUESHOT;
            player->AddAura(rune->Aura, player);
            for (uint8 slot = 0; slot < SLOTS; ++slot)
                if (uint8 pick = choice.Mods[slot]; pick && pick <= rune->Choices)
                    player->AddAura(rune->MarkerFirst + slot * rune->Choices + pick - 1, player);
        }
        if (!any)
            ClearCombat(player);
        if (!paragon)
            player->RemoveAurasDueToSpell(SPELL_SANCTIFIED_PARAGON);
        TeachDuelist(player, duelist);
        TeachDawn(player, dawn);
        TeachTrueshot(player, trueshot);
        TeachStormreaver(player, player->HasAura(SPELL_RUNE_STORMREAVER));
        TeachConduit(player, player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT));
        TeachScarlet(player, player->HasAura(SPELL_RUNE_SCARLET_BENEDICTION));
        TeachGlaive(player);
        TankRunes::Apply(player);
        RetireCatCopy(player, SPELL_CAT_FIRE_BLAST, SPELL_FIRE_BLAST);
        RetireCatCopy(player, SPELL_CAT_ICY_TOUCH, SPELL_ICY_TOUCH);
        RefreshCatLook(player);
        ApplyLegend(player, 0);
    }

    // titan_runes holds each specialization's first rune, titan_runes_second its second (db-characters).
    char const* RuneTable(uint8 runeSlot)
    {
        return runeSlot ? "titan_runes_second" : "titan_runes";
    }

    void Save(Player* player, uint8 spec, uint8 runeSlot = 0)
    {
        Choice const& choice = StateOf(player).Choices[spec][runeSlot];
        CharacterDatabase.Execute(Acore::StringFormat("REPLACE INTO `{}` (`guid`, `spec`, `rune`, "
            "`invocation`, `manifestation`, `adaptation`) VALUES ({}, {}, {}, {}, {}, {})", RuneTable(runeSlot),
            player->GetGUID().GetCounter(), spec, choice.Rune, choice.Mods[0], choice.Mods[1], choice.Mods[2]));
    }

    void Load(Player* player)
    {
        State& state = StateOf(player);
        state = State();
        for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
        {
            QueryResult result = CharacterDatabase.Query("SELECT `spec`, `rune`, `invocation`, `manifestation`, "
                "`adaptation` FROM `{}` WHERE `guid` = {}", RuneTable(runeSlot), player->GetGUID().GetCounter());
            if (!result)
                continue;
            do
            {
                Field* fields = result->Fetch();
                uint8 spec = fields[0].Get<uint8>();
                if (spec >= MAX_SPECS)
                    continue;
                Choice& choice = state.Choices[spec][runeSlot];
                choice.Rune = fields[1].Get<uint8>();
                for (uint8 slot = 0; slot < SLOTS; ++slot)
                    choice.Mods[slot] = std::min<uint8>(fields[2 + slot].Get<uint8>(), MAX_CHOICES);
            } while (result->NextRow());
        }
    }

    // A retired rune bound in any specialization is let go (its modifiers with it), and the Hero told; so is a second
    // rune that is the same as the first.
    void ReleaseRetired(Player* player)
    {
        State& state = StateOf(player);
        for (uint8 spec = 0; spec < MAX_SPECS; ++spec)
            for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
            {
                Choice& choice = state.Choices[spec][runeSlot];
                if (!choice.Rune || !IsRetired(choice.Rune))
                    continue;
                choice = Choice();
                Save(player, spec, runeSlot);
                ChatHandler(player->GetSession()).PSendSysMessage("|cffa335eeLegendary Rune:|r your rune is "
                    "temporarily unavailable while its design is reworked, and has been released: choose another in "
                    "the rune panel.");
            }
        // The same rune in both slots (never allowed): the second is let go.
        for (uint8 spec = 0; spec < MAX_SPECS; ++spec)
        {
            Choice& second = state.Choices[spec][1];
            if (!second.Rune || second.Rune != state.Choices[spec][0].Rune)
                continue;
            second = Choice();
            Save(player, spec, 1);
            ChatHandler(player->GetSession()).SendSysMessage("|cffa335eeLegendary Rune:|r your two runes were the "
                "same rune; your second has been released: choose another in the rune panel.");
        }
    }

    // ---- Learn Available ---------------------------------------------------------------------------------------

    // What Learn Available would do for a rune: each ability learned now and the kit ability it replaces (none: a
    // pick), each card slotted and the slot it takes (the card it replaces: id 0 an empty slot); or why it can't.
    struct Plan
    {
        struct Learned
        {
            Wildcard::Ability const* Ability;
            Wildcard::Ability const* Replaces;
        };
        struct Slotted
        {
            Wildcard::Ability const* Ability;
            uint8 Slot;
            std::pair<uint8, uint32> Replaces;
        };
        std::vector<Learned> Learn;
        std::vector<Slotted> Slot;
        std::string Refusal;
    };

    std::string AbilityName(Wildcard::Ability const& ability)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(ability.Ranks.front().SpellId);
        return spellInfo && spellInfo->SpellName[LOCALE_enUS] ? spellInfo->SpellName[LOCALE_enUS] : "an ability";
    }

    // Learnable now as a kit ability: offered, its level reached, allowed for the Hero, and what it needs known (or
    // in the plan already).
    bool LearnableNow(Player* player, Wildcard::Ability const& ability, std::set<uint32> const& planned)
    {
        if (!ability.Offered || ability.Banned || ability.Capstone || ability.Companion || ability.Ranks.empty()
            || ability.Ranks.front().Level > player->GetLevel() || Wildcard::KnownRank(player, ability) >= 0
            || !Wildcard::FitsPlayer(player, ability) || Wildcard::PetConflict(player, ability))
            return false;
        return std::all_of(ability.Requires.begin(), ability.Requires.end(), [&](std::vector<uint32> const& givers)
        {
            return std::any_of(givers.begin(), givers.end(), [&](uint32 id)
                { return Knows(player, id) || planned.contains(id); });
        });
    }

    Plan MakePlan(Player* player, RuneDef const& rune)
    {
        Plan plan;
        if (!Wildcard::IsHero(player) || Specs::IsDormant(player))
        {
            plan.Refusal = "This specialization is empty until you prestige in it.";
            return plan;
        }
        if (!Wildcard::IsKitLocked(player) && Specs::CardPlaces(player).empty())
        {
            plan.Refusal = "Your specializations are still loading. Try again in a moment.";
            return plan;
        }
        if (Wildcard::IsKitLocked(player) || !Specs::CanSlotCards(player))
        {
            plan.Refusal = Acore::StringFormat("Learn Available works until level {}: your abilities and cards lock "
                "then.", Wildcard::LOCK_LEVEL);
            return plan;
        }
        std::set<uint32> slotted = SlottedSpells(player);
        // Kept: every ability the rune names, and what the planned ones need.
        std::set<uint32> keep, planned;
        for (std::vector<uint32> const& group : rune.Requires)
            keep.insert(group.begin(), group.end());
        uint32 kit = Wildcard::KitAbilities(player);
        uint32 picks = kit < Wildcard::KIT_SIZE ? std::min(Wildcard::GetPicks(player), Wildcard::KIT_SIZE - kit) : 0;
        std::vector<std::pair<uint8, uint32>> places = Specs::CardPlaces(player);
        std::set<uint32> replacedKit;
        auto kept = [&](Wildcard::Ability const& ability)
        {
            return keep.contains(ability.Ranks.front().SpellId) || planned.contains(ability.Ranks.front().SpellId);
        };
        for (std::vector<uint32> const& group : rune.Requires)
        {
            if (std::any_of(group.begin(), group.end(), [&](uint32 id)
                { return Knows(player, id) || InChain(slotted, id) || planned.contains(id); }))
                continue;
            // Learned now: a pick, else in place of a kit ability the rune does not need.
            Wildcard::Ability const* learn = nullptr;
            for (uint32 id : group)
                if (Wildcard::Ability const* ability = Wildcard::FindAbility(id))
                    if (LearnableNow(player, *ability, planned))
                    {
                        learn = ability;
                        break;
                    }
            if (learn)
            {
                Wildcard::Ability const* replaces = nullptr;
                if (picks)
                    --picks;
                else
                {
                    for (Wildcard::Ability const& ability : Wildcard::Abilities())
                        if (ability.Offered && !ability.Capstone && !ability.Companion
                            && Wildcard::KnownRank(player, ability) >= 0 && !kept(ability)
                            && !replacedKit.contains(ability.Ranks.front().SpellId))
                            replaces = &ability;
                    if (!replaces)
                    {
                        plan.Refusal = "Your kit has no room: every ability in it is one this rune needs.";
                        return plan;
                    }
                    replacedKit.insert(replaces->Ranks.front().SpellId);
                }
                planned.insert(learn->Ranks.front().SpellId);
                plan.Learn.push_back({ learn, replaces });
                continue;
            }
            // Its Skill Card slotted: in an empty slot, else in place of a card the rune does not need.
            Wildcard::Ability const* card = nullptr;
            for (uint32 id : group)
                if (Wildcard::Ability const* ability = Wildcard::FindAbility(id))
                    if (ability->Offered && Cards::Owns(player, 0, ability->Ranks.front().SpellId, false))
                    {
                        card = ability;
                        break;
                    }
            if (!card)
            {
                Wildcard::Ability const* first = Wildcard::FindAbility(group.front());
                plan.Refusal = Acore::StringFormat("You can't learn {} yet and don't have its Skill Card.",
                    first ? AbilityName(*first) : "an ability it needs");
                return plan;
            }
            int32 place = -1;
            for (uint8 slot = 0; slot < places.size() && place < 0; ++slot)
                if (!places[slot].second)
                    place = slot;
            for (int32 slot = int32(places.size()) - 1; slot >= 0 && place < 0; --slot)
            {
                auto [kind, id] = places[slot];
                Wildcard::Ability const* ability = kind == 0 ? Wildcard::FindAbility(id) : nullptr;
                if (id && id != uint32(-1) && (!ability || !kept(*ability)))
                    place = slot;
            }
            if (place < 0)
            {
                plan.Refusal = "Your card slots have no room: every card in them is one this rune needs.";
                return plan;
            }
            planned.insert(card->Ranks.front().SpellId);
            plan.Slot.push_back({ card, uint8(place), places[place] });
            places[place] = { 0, uint32(-1) };      // taken
        }
        if (plan.Learn.empty() && plan.Slot.empty())
            plan.Refusal = "There is nothing to learn: your abilities and cards already bring what it needs.";
        return plan;
    }

    std::string Ids(std::vector<uint32> const& ids)
    {
        std::string out;
        for (uint32 id : ids)
            out += (out.empty() ? "" : ".") + std::to_string(id);
        return out.empty() ? "-" : out;
    }

    void SendPlan(Player* player, RuneDef const& rune, Plan const& plan)
    {
        std::vector<uint32> learn, replaced;
        for (Plan::Learned const& entry : plan.Learn)
        {
            learn.push_back(entry.Ability->Ranks.front().SpellId);
            replaced.push_back(entry.Replaces ? entry.Replaces->Ranks.front().SpellId : 0);
        }
        std::string slots, cards;
        for (Plan::Slotted const& entry : plan.Slot)
        {
            slots += (slots.empty() ? "" : ".") + std::to_string(entry.Ability->Ranks.front().SpellId);
            cards += (cards.empty() ? "" : ".") + (entry.Replaces.second ? Acore::StringFormat("{}:{}:{}",
                entry.Slot + 1, entry.Replaces.first, entry.Replaces.second) : Acore::StringFormat("{}:-",
                entry.Slot + 1));
        }
        Send(player, Acore::StringFormat("L,{},{},{},{},{}", rune.Id, Ids(learn), Ids(replaced),
            slots.empty() ? "-" : slots, cards.empty() ? "-" : cards));
    }

    void ApplyPlan(Player* player, Plan const& plan)
    {
        ChatHandler handler(player->GetSession());
        for (Plan::Learned const& entry : plan.Learn)
        {
            if (entry.Replaces)
            {
                Wildcard::Unlearn(player, *entry.Replaces);
                handler.PSendSysMessage("|cffa335eeLearn Available:|r {} replaces {} in your kit.",
                    AbilityName(*entry.Ability), AbilityName(*entry.Replaces));
            }
            else
            {
                Wildcard::SetPicks(player, Wildcard::GetPicks(player) ? Wildcard::GetPicks(player) - 1 : 0);
                handler.PSendSysMessage("|cffa335eeLearn Available:|r {} learned.", AbilityName(*entry.Ability));
            }
            Wildcard::Learn(player, *entry.Ability, "picked");
        }
        for (Plan::Slotted const& entry : plan.Slot)
        {
            Specs::PutCard(player, entry.Slot, 0, entry.Ability->Ranks.front().SpellId);
            handler.PSendSysMessage("|cffa335eeLearn Available:|r {}'s Skill Card slotted: it comes at level {}.",
                AbilityName(*entry.Ability), Wildcard::AbilityUnlockLevel(*entry.Ability));
        }
        Classless::SendKnown(player);
        Classless::SendState(player);
    }

    // ---- The panel ---------------------------------------------------------------------------------------------

    // The level a rune slot's panel opens by itself at, while it is empty: Rune I's from PROMPT_LEVEL (bound earlier
    // from the panel itself), Rune II's when it unlocks.
    uint8 PromptLevel(uint8 runeSlot)
    {
        return runeSlot ? SECOND_UNLOCK_LEVEL : PROMPT_LEVEL;
    }

    // A slot open and empty: the panel opens by itself.
    bool Prompt(Player* player)
    {
        if (!Wildcard::IsHero(player) || Specs::IsDormant(player))
            return false;
        for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
            if (player->GetLevel() >= PromptLevel(runeSlot) && !ActiveChoice(player, runeSlot).Rune)
                return true;
        return false;
    }

    void SendState(Player* player)
    {
        Choice const& choice = ActiveChoice(player);
        Choice const& second = ActiveChoice(player, 1);
        uint8 role = Wildcard::GetRole(player);
        // Suggested: runes the Hero meets, their role's first (a Tank or Healer sees a hybrid only in Browse all);
        // then those the slotted Skill Cards will complete.
        std::set<uint32> slotted = SlottedSpells(player);
        std::vector<RuneDef const*> offers, withCards;
        for (RuneDef const& rune : Catalog())
            if (!IsRetired(rune.Id)
                && (role == Wildcard::ROLE_NONE || rune.Roles & Wildcard::RoleMask(Wildcard::Role(role))))
            {
                if (Missing(player, rune.Requires) == "-")
                    offers.push_back(&rune);
                else if (Missing(player, rune.Requires, &slotted) == "-")
                    withCards.push_back(&rune);
            }
        offers.insert(offers.end(), withCards.begin(), withCards.end());
        if (offers.size() > MAX_OFFERS + 1)
            offers.resize(MAX_OFFERS + 1);              // one more: the panel leaves out the other slot's rune
        std::string offerList;
        for (RuneDef const* rune : offers)
            offerList += (offerList.empty() ? "" : ".") + std::to_string(rune->Id);

        for (RuneDef const& rune : Catalog())
        {
            std::string missing = Missing(player, rune.Requires);
            bool learnable = missing != "-" && MakePlan(player, rune).Refusal.empty();
            Send(player, Acore::StringFormat("R,{},{},{},{}", rune.Id, missing, Missing(player, rune.Requires,
                &slotted), learnable ? 1 : 0));
            for (uint8 slot = 0; slot < SLOTS; ++slot)
                for (uint8 pick = 0; pick < rune.Choices; ++pick)
                {
                    std::vector<std::vector<uint32>> needs = ModifierNeeds(rune.Id, slot, pick);
                    if (!needs.empty())
                        Send(player, Acore::StringFormat("N,{},{},{},{}", rune.Id, slot + 1, pick + 1,
                            Missing(player, needs)));
                }
        }
        Send(player, Acore::StringFormat("S,{},{},{},{},{},{},{},{},{},{},{},{},{},{}", player->GetLevel(),
            UNLOCK_LEVEL, Specs::ActiveSpec(player) + 1, choice.Rune, choice.Mods[0], choice.Mods[1], choice.Mods[2],
            offerList.empty() ? "-" : offerList, Prompt(player) ? 1 : 0, second.Rune, second.Mods[0], second.Mods[1],
            second.Mods[2], SECOND_UNLOCK_LEVEL));
    }

    void Refuse(Player* player, std::string const& why)
    {
        Send(player, "E," + why);
        ChatHandler(player->GetSession()).PSendSysMessage("|cffa335eeLegendary Rune:|r {}", why);
    }

    void OnPick(Player* player, uint8 runeId, bool anyway, uint8 runeSlot)
    {
        if (runeSlot >= RUNE_SLOTS)
            return;
        Choice& choice = ActiveChoice(player, runeSlot);
        RuneDef const* rune = FindRune(runeId);
        if (player->GetLevel() < SlotUnlock(runeSlot))
            return Refuse(player, runeSlot ? Acore::StringFormat("The second Legendary Rune unlocks at level {}.",
                SECOND_UNLOCK_LEVEL) : Acore::StringFormat("Legendary Runes unlock at level {}.", UNLOCK_LEVEL));
        if (choice.Rune)
            return Refuse(player, "This rune slot is already bound: .unbindrune lets go of it.");
        if (ActiveChoice(player, runeSlot ? 0 : 1).Rune == runeId)
            return Refuse(player, "That rune is already your other Legendary Rune.");
        if (Specs::IsDormant(player))
            return Refuse(player, "This specialization is empty until you prestige in it.");
        if (!rune)
            return Refuse(player, "That rune is not available yet.");
        if (IsRetired(runeId))
            return Refuse(player, "That rune is temporarily unavailable while its design is reworked.");
        if (Missing(player, rune->Requires) != "-" && !anyway)
            return Refuse(player, "You lack an ability this rune needs.");
        choice = Choice();
        choice.Rune = runeId;
        Save(player, Specs::ActiveSpec(player), runeSlot);
        Apply(player);
        ChatHandler(player->GetSession()).PSendSysMessage(player->GetLevel() < Wildcard::LOCK_LEVEL
            ? Acore::StringFormat("|cffa335eeLegendary Rune:|r bound to this specialization. Until level {} you can "
                "unlearn it in the rune panel; then it stays until your next prestige.", Wildcard::LOCK_LEVEL)
            : std::string("|cffa335eeLegendary Rune:|r bound to this specialization until your next prestige. Choose "
                "its modifiers in the rune panel."));
        SendState(player);
    }

    void OnModifier(Player* player, uint8 slot, uint8 pick, uint8 runeSlot)
    {
        if (runeSlot >= RUNE_SLOTS)
            return;
        Choice& choice = ActiveChoice(player, runeSlot);
        RuneDef const* bound = FindRune(choice.Rune);
        if (!bound || slot < 1 || slot > SLOTS || pick < 1 || pick > bound->Choices)
            return;
        if (player->IsInCombat())
            return Refuse(player, "Modifiers can't be changed in combat.");
        if (Missing(player, ModifierNeeds(choice.Rune, slot - 1, pick - 1)) != "-")
            return Refuse(player, "You lack an ability this modifier needs.");
        // The Sanctified Paragon: Bastion of Faith and Weight of the Unworthy work on its damage only (a damaging
        // Manifestation: Sanctified Condemnation or Radiant Judgment); another Manifestation lets go of either.
        if (choice.Rune == RUNE_SANCTIFIED_PARAGON)
        {
            auto damaging = [](uint8 manifestation)
            {
                return manifestation == MOD_SANCTIFIED_CONDEMNATION % MAX_CHOICES + 1
                    || manifestation == MOD_RADIANT_JUDGMENT % MAX_CHOICES + 1;
            };
            auto damageOnly = [](uint8 covenant) { return covenant == MOD_BASTION_OF_FAITH % MAX_CHOICES + 1
                || covenant == MOD_WEIGHT_OF_THE_UNWORTHY % MAX_CHOICES + 1; };
            if (slot == 3 && damageOnly(pick) && !damaging(choice.Mods[1]))
                return Refuse(player, "That modifier needs a damaging Manifestation (Sanctified Condemnation or "
                    "Radiant Judgment).");
            if (slot == 2 && !damaging(pick) && damageOnly(choice.Mods[2]))
            {
                choice.Mods[2] = 0;
                ChatHandler(player->GetSession()).SendSysMessage("|cffa335eeLegendary Rune:|r your Covenant needs "
                    "a damaging Manifestation: choose it again.");
            }
        }
        if (choice.Mods[slot - 1] == pick)
            return SendState(player);
        choice.Mods[slot - 1] = pick;
        Save(player, Specs::ActiveSpec(player), runeSlot);
        ClearCombat(player);
        Apply(player);
        SendState(player);
    }

    // Unlearned in the panel: only before the kit locks (Wildcard::LOCK_LEVEL), out of combat.
    void OnUnbind(Player* player, uint8 which)
    {
        if (player->GetLevel() >= Wildcard::LOCK_LEVEL)
            return Refuse(player, Acore::StringFormat("Runes can be unlearned until level {}; now only a prestige "
                "frees them.", Wildcard::LOCK_LEVEL));
        if (player->IsInCombat())
            return Refuse(player, "Not in combat.");
        if (which < 1 || which > RUNE_SLOTS || !ActiveChoice(player, which - 1).Rune)
            return;
        LegendaryRunes::Unbind(player, which);
    }

    void OnMessage(Player* player, std::string_view message)
    {
        std::vector<std::string_view> parts;
        for (std::size_t start = 0; start <= message.size();)
        {
            std::size_t end = message.find(',', start);
            if (end == std::string_view::npos)
                end = message.size();
            parts.push_back(message.substr(start, end - start));
            start = end + 1;
        }
        auto number = [&parts](std::size_t i) -> uint32
        {
            return i < parts.size() ? Acore::StringTo<uint32>(parts[i]).value_or(0) : 0;
        };
        if (!Wildcard::IsHero(player) || parts.empty())
            return;
        if (parts[0] == "STATE")
            SendState(player);
        else if (parts[0] == "PICK")
            OnPick(player, uint8(number(1)), number(2) == 1, uint8(std::max<uint32>(number(3), 1) - 1));
        else if (parts[0] == "MOD")
            OnModifier(player, uint8(number(1)), uint8(number(2)), uint8(std::max<uint32>(number(3), 1) - 1));
        else if (parts[0] == "UNBIND")
            OnUnbind(player, uint8(std::max<uint32>(number(1), 1)));
        else if (parts[0] == "PLAN" || parts[0] == "APPLY")
        {
            RuneDef const* rune = FindRune(uint8(number(1)));
            if (!rune || IsRetired(rune->Id))
                return;
            if (player->IsInCombat())
                return Refuse(player, "Not in combat.");
            Plan plan = MakePlan(player, *rune);
            if (!plan.Refusal.empty())
                return Refuse(player, plan.Refusal);
            if (parts[0] == "PLAN")
                return SendPlan(player, *rune, plan);
            ApplyPlan(player, plan);
            SendState(player);
        }
    }
}

namespace LegendaryRunes
{
    namespace
    {
        uint32 countingSpell = 0, countingAs = 0;
    }

    void CountHitAs(uint32 spellId, uint32 base)
    {
        countingSpell = spellId;
        countingAs = base;
    }

    uint32 CountsAs(SpellInfo const* spellInfo)
    {
        if (!spellInfo)
            return 0;
        return countingSpell && spellInfo->Id == countingSpell ? countingAs : spellInfo->GetFirstRankSpell()->Id;
    }

    bool FreesExecute(Player* player, Unit* target)
    {
        return player && target && ((player->HasAura(SPELL_RUNE_CRIMSON_TEMPO)
            && player->HasAura(SPELL_EXECUTIONERS_CRESCENDO)) || CondemnedFrees(player, target));
    }

    bool IsOriginal(Spell const* spell)
    {
        return spell && (!spell->IsTriggered() || (countingSpell && spell->GetSpellInfo()->Id == countingSpell));
    }

    void ReplaceAbility(Player* player, uint32 taught, std::vector<uint32> const& bases, bool on)
    {
        uint32 known = 0;
        for (uint32 base : bases)
            if (!known)
                known = KnownRank(player, base);
        on = on && known;
        if (on && !player->HasSpell(taught))
            player->learnSpell(taught);
        bool swapped = false;
        for (uint8 button = 0; button < MAX_ACTION_BUTTONS; ++button)
        {
            ActionButton const* action = player->GetActionButton(button);
            if (!action || action->GetType() != ACTION_BUTTON_SPELL)
                continue;
            uint32 spellId = action->GetAction();
            SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
            if (on && info && std::find(bases.begin(), bases.end(), info->GetFirstRankSpell()->Id) != bases.end())
                player->addActionButton(button, taught, ACTION_BUTTON_SPELL);
            else if (!on && spellId == taught && known)
                player->addActionButton(button, known, ACTION_BUTTON_SPELL);
            else
                continue;
            swapped = true;
        }
        if (!on && player->HasSpell(taught))
            player->removeSpell(taught, SPEC_MASK_ALL, false);
        if (swapped)
            player->SendActionButtons(1);
    }

    bool IsReplacedBase(uint32 firstRank)
    {
        return firstRank == SPELL_SINISTER_STRIKE || firstRank == SPELL_ARCANE_SHOT || firstRank == SPELL_RAPID_FIRE
            || firstRank == SPELL_BEACON_OF_LIGHT || firstRank == SPELL_AIMED_SHOT
            || firstRank == SPELL_STORMSTRIKE || firstRank == SPELL_LAVA_LASH || firstRank == SPELL_LIGHTNING_BOLT
            || firstRank == TankRunes::SPELL_EARTH_SHOCK || firstRank == SPELL_BINDING_HEAL
            || firstRank == SPELL_DIVINE_FAVOR || firstRank == SPELL_RENEW || firstRank == SPELL_PRAYER_OF_HEALING
            || firstRank == SPELL_GREATER_HEAL || firstRank == SPELL_HOLY_LIGHT || firstRank == SPELL_THROW_GLAIVE
            || TankRunes::IsReplacedBase(firstRank);
    }

    void OnSpecChanged(Player* player)
    {
        ClearCombat(player);
        Apply(player);
        SendState(player);
        if (Prompt(player))
            Send(player, "O");
    }

    bool Unbind(Player* player, uint8 which)
    {
        bool any = false;
        for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
        {
            Choice& choice = ActiveChoice(player, runeSlot);
            if (!choice.Rune || (which && which != runeSlot + 1))
                continue;
            choice = Choice();
            Save(player, Specs::ActiveSpec(player), runeSlot);
            any = true;
        }
        if (!any)
            return false;
        ClearCombat(player);
        Apply(player);
        ChatHandler(player->GetSession()).SendSysMessage("|cffa335eeLegendary Rune:|r unbound. Choose another in the "
            "rune panel.");
        SendState(player);
        Send(player, "O");
        return true;
    }

    // A prestige is the active specialization's: its runes go, the other specializations keep theirs.
    void OnPrestige(Player* player)
    {
        uint8 spec = Specs::ActiveSpec(player);
        for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
            CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `{}` WHERE `guid` = {} AND `spec` = {}",
                RuneTable(runeSlot), player->GetGUID().GetCounter(), spec));
        State& state = StateOf(player);
        state.Choices[spec] = {};
        ClearCombat(player);
        Apply(player);
    }

    bool ToggleDebug(Player* player)
    {
        bool& debug = StateOf(player).Debug;
        debug = !debug;
        return debug;
    }

    Unit* FelRiftTarget(Player* player)
    {
        if (!player->HasAura(SPELL_FEL_RIFT))
            return nullptr;
        State& state = StateOf(player);
        Unit* target = state.RiftTarget ? ObjectAccessor::GetUnit(*player, state.RiftTarget) : nullptr;
        return target && target->IsAlive() && player->IsValidAttackTarget(target) ? target : nullptr;
    }
}

// The rune's aura (90700): Demon's Bite, Chaos Strike, Shadow Bolt and Incinerate hits grant Fel Command (a
// Chaos Strike crit 2); with Dreadfire Discipline, Shadow Bolt and Incinerate 2. A volley
// bolt's crit takes 3 sec off Throw Glaive with Shattered Glaive (9 sec a volley at most).
class spell_titan_rune_fel_commandment : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_fel_commandment);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        SpellInfo const* spell = eventInfo.GetSpellInfo();
        Player* player = GetTarget()->ToPlayer();
        if (!spell || !player || !(eventInfo.GetHitMask() & (PROC_HIT_NORMAL | PROC_HIT_CRITICAL | PROC_HIT_ABSORB)))
            return false;
        bool crit = eventInfo.GetHitMask() & PROC_HIT_CRITICAL;
        uint32 first = spell->GetFirstRankSpell()->Id;

        if (first == SPELL_VOLLEY_BOLT)
        {
            State& state = StateOf(player);
            if (crit && HasMarker(player, MOD_SHATTERED_GLAIVE) && state.ShatterBudget > 0)
            {
                player->ModifySpellCooldown(SPELL_THROW_GLAIVE, -SHATTER_CUT_MS);
                state.ShatterBudget -= SHATTER_CUT_MS;
            }
            return false;
        }

        bool dreadfire = HasMarker(player, MOD_DREADFIRE_DISCIPLINE);
        if (first == SPELL_CHAOS_STRIKE)
            Gain(player, crit ? 2 : 1);
        else if (first == SPELL_DEMONS_BITE)
            Gain(player, 1);
        else if (first == SPELL_SHADOW_BOLT || first == SPELL_INCINERATE)
            Gain(player, dreadfire ? 2 : 1);
        return false;                               // the stacks are granted here; nothing else to proc
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_fel_commandment::CheckProc);
    }
};

// Throw Glaive (90111) with the rune at 5 Fel Command: Chaos Bolt Volley. Not when the only enemy about is
// crowd-controlled (the volley would break it). A triggered throw never fires one.
class spell_titan_rune_throw_glaive : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_throw_glaive);

    bool Armed()
    {
        Player* player = GetCaster()->ToPlayer();
        return player && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_FEL_COMMANDMENT)
            && Stacks(player) >= MAX_STACKS;
    }

    SpellCastResult CheckTarget()
    {
        Unit* target = GetExplTargetUnit();
        if (!Armed() || !target || !target->HasBreakableByDamageCrowdControlAura())
            return SPELL_CAST_OK;
        Player* player = GetCaster()->ToPlayer();
        return EnemiesAround(player, target, BOLT_RANGE).empty() ? SPELL_FAILED_BAD_TARGETS : SPELL_CAST_OK;
    }

    void Volley()
    {
        Unit* target = GetExplTargetUnit();
        Player* player = GetCaster()->ToPlayer();
        if (!target || !player || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_FEL_COMMANDMENT))
            return;
        if (Armed())
            FireVolley(player, target);
    }

    // The Returning Glaive: buried in its first target; Twin Glaives' second in the ricochet's (or the first's).
    void Bury()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_RETURNING_GLAIVE)
            || !player->IsValidAttackTarget(target))
            return;
        if (target == GetExplTargetUnit())
            GlaiveAnchor(player, target);
        else
            GlaiveTwin(player, target);
    }

    void Thrown()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_RETURNING_GLAIVE))
            if (Unit* host = GlaiveHost(player))
                GlaiveTwin(player, host);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_throw_glaive::CheckTarget);
        AfterCast += SpellCastFn(spell_titan_rune_throw_glaive::Volley);
        AfterHit += SpellHitFn(spell_titan_rune_throw_glaive::Bury);
        AfterCast += SpellCastFn(spell_titan_rune_throw_glaive::Thrown);
    }
};

// Consecration (every rank) with the Sanctified Paragon: no ground left behind; the cast turns the aura on (paying
// Consecration's cost and starting its cooldown), and a cast while it is on turns it off (free, no cooldown).
class spell_titan_rune_consecration : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_consecration);

    SpellCastResult Toggle()
    {
        Unit* caster = GetCaster();
        if (!caster->HasAura(SPELL_RUNE_SANCTIFIED_PARAGON) || !caster->HasAura(SPELL_SANCTIFIED_PARAGON))
            return SPELL_CAST_OK;
        caster->RemoveAurasDueToSpell(SPELL_SANCTIFIED_PARAGON);
        return SPELL_FAILED_DONT_REPORT;
    }

    void Sanctify(SpellEffIndex effIndex)
    {
        Unit* caster = GetCaster();
        if (!caster->HasAura(SPELL_RUNE_SANCTIFIED_PARAGON))
            return;
        PreventHitDefaultEffect(effIndex);
        caster->AddAura(SPELL_SANCTIFIED_PARAGON, caster);
        caster->CastSpell(caster, SPELL_PARAGON_AWAKEN, true);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_consecration::Toggle);
        OnEffectHit += SpellEffectFn(spell_titan_rune_consecration::Sanctify, EFFECT_0,
            SPELL_EFFECT_PERSISTENT_AREA_AURA);
    }
};

// Sanctified Paragon (90731): a second of sanctified ground each tick (SanctifiedGround); its bonuses go with it.
class spell_titan_rune_sanctified_paragon : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_sanctified_paragon);

    void Tick(AuraEffect const* /*aurEff*/)
    {
        if (Player* player = GetTarget()->ToPlayer())
        {
            if (!player->HasAura(SPELL_RUNE_SANCTIFIED_PARAGON) || !SanctifiedGround(player))
                return Remove();
        }
    }

    void Gone(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Unit* target = GetTarget();
        target->RemoveAurasDueToSpell(SPELL_SEAT_OF_THE_PARAGON);
        target->RemoveAurasDueToSpell(SPELL_BASTION_OF_FAITH);
        if (Player* player = target->ToPlayer())
        {
            State& state = StateOf(player);
            state.Trail.clear();
            state.HasLastPosition = false;
        }
    }

    void Register() override
    {
        OnEffectPeriodic += AuraEffectPeriodicFn(spell_titan_rune_sanctified_paragon::Tick, EFFECT_0,
            SPELL_AURA_PERIODIC_DUMMY);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_sanctified_paragon::Gone, EFFECT_0,
            SPELL_AURA_PERIODIC_DUMMY, AURA_EFFECT_HANDLE_REAL);
    }
};

// The Stormbound Conduit's aura (90750): nothing to proc now (its redesign works through ConduitHit).
class spell_titan_rune_stormbound_conduit : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_stormbound_conduit);

    bool CheckProc(ProcEventInfo& /*eventInfo*/)
    {
        return false;                               // the rune's work is in the extended hit script (ConduitHit)
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_stormbound_conduit::CheckProc);
    }
};

// Lightning Shield (every rank): an orb taken (the Stormreaver keeps it; Echoing Thunder's Stormheart).
class spell_titan_rune_lightning_shield : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_lightning_shield);

    // The Stormreaver: the shield keeps the charge its proc took. Echoing Thunder's Stormheart: an orb an enemy's
    // hit took charges Thunder.
    void Keep(ProcEventInfo& /*eventInfo*/)
    {
        Unit* caster = GetCaster();
        if (!caster || caster != GetTarget())
            return;
        if (caster->HasAura(SPELL_RUNE_STORMREAVER))
            GetAura()->ModCharges(1);
        if (Player* player = caster->ToPlayer(); player && player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
            ThunderOrb(player);
    }

    void Register() override
    {
        OnProc += AuraProcFn(spell_titan_rune_lightning_shield::Keep);
    }
};

// Thunder Clap (every rank) with Echoing Thunder: the release and the Thunderfield (ThunderClap).
class spell_titan_rune_thunder_clap : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_thunder_clap);

    void Storm()
    {
        if (Player* player = GetCaster()->ToPlayer())
            if (player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
                ThunderClap(player);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_thunder_clap::Storm);
    }
};

// Chain Heal (every rank) with the Wellspring, the Hero's own cast: 20% more on their Wellspring's bearer; there it
// releases the Wellspring first (once a cast; its own heal fills it again as it lands). Jade Current: the first two
// cast on the Hero's Soothing Mist target while they channel it are cast at once (their mana as ever) without
// breaking the channel.
class spell_titan_rune_chain_heal : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_chain_heal);

    SpellCastResult Weave()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetExplTargetUnit();
        if (!player || !target || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_WELLSPRING)
            || !HasWellMarker(player, MOD_JADE_CURRENT) || target != MistChannelTarget(player))
            return SPELL_CAST_OK;
        State& state = StateOf(player);
        if (state.WellWoven >= JADE_WEAVES)
            return SPELL_CAST_OK;
        ++state.WellWoven;
        state.WellWeaving = true;
        player->CastSpell(target, GetSpellInfo()->Id, TriggerCastFlags(TRIGGERED_IGNORE_CAST_IN_PROGRESS
            | TRIGGERED_CAST_DIRECTLY));
        state.WellWeaving = false;
        return SPELL_FAILED_DONT_REPORT;
    }

    void Flow()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || (GetSpell()->IsTriggered() && !StateOf(player).WellWeaving)
            || !player->HasAura(SPELL_RUNE_WELLSPRING) || target != WellBearer(player))
            return;
        SetHitHeal(int32(GetHitHeal() * WEARER_BONUS));
        if (!_released)
        {
            _released = true;
            ReleaseWell(player, target);
        }
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_chain_heal::Weave);
        OnHit += SpellHitFn(spell_titan_rune_chain_heal::Flow);
    }

    bool _released = false;
};

// Soothing Mist's cast: a new channel for the Wellspring's Jade Current (two Chain Heals woven into it).
class spell_titan_rune_soothing_mist_cast : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_soothing_mist_cast);

    void Cast()
    {
        if (Player* player = GetCaster()->ToPlayer(); player && player->HasAura(SPELL_RUNE_WELLSPRING))
            StateOf(player).WellWoven = 0;
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_soothing_mist_cast::Cast);
    }
};

// Soothing Mist's ticks with the Wandering Mist (their spill is the heal hook's: titan_runes_unit). Rolling Mist: a
// channel begun on another ally within a second of the last one's end leaves four ticks over 4 sec on the last
// target (12 sec apart).
class spell_titan_rune_soothing_mist : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_soothing_mist);

    void Tick(AuraEffect const* aurEff)
    {
        Unit* caster = GetCaster();
        Player* player = caster ? caster->ToPlayer() : nullptr;
        if (!player || !player->HasAura(SPELL_RUNE_WANDERING_MIST))
            return;
        StateOf(player).MistTickAmount = aurEff->GetAmount();
    }

    void Begun(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Unit* caster = GetCaster();
        Player* player = caster ? caster->ToPlayer() : nullptr;
        if (!player || !player->HasAura(SPELL_RUNE_WANDERING_MIST) || !HasMistMarker(player, MOD_ROLLING_MIST))
            return;
        State& state = StateOf(player);
        if (!state.MistLast || state.MistLast == GetTarget()->GetGUID()
            || Now() - state.MistGoneAt > uint32(ROLLING_SWITCH_MS) || !Ready(state.RollingAt, ROLLING_EVERY_MS)
            || state.MistTickAmount <= 0)
            return;
        Unit* last = ObjectAccessor::GetUnit(*player, state.MistLast);
        if (!last || !last->IsAlive() || !last->IsInMap(player))
            return;
        state.RollingAt = Now();
        Refresh(player, last, SPELL_ROLLING_MIST, std::max<int32>(1, state.MistTickAmount * ROLLING_TICKS / 4));
    }

    void Gone(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Unit* caster = GetCaster();
        Player* player = caster ? caster->ToPlayer() : nullptr;
        if (!player || !player->HasAura(SPELL_RUNE_WANDERING_MIST))
            return;
        State& state = StateOf(player);
        state.MistLast = GetTarget()->GetGUID();
        state.MistGoneAt = Now();
    }

    void Register() override
    {
        OnEffectPeriodic += AuraEffectPeriodicFn(spell_titan_rune_soothing_mist::Tick, EFFECT_0,
            SPELL_AURA_PERIODIC_HEAL);
        AfterEffectApply += AuraEffectApplyFn(spell_titan_rune_soothing_mist::Begun, EFFECT_0,
            SPELL_AURA_PERIODIC_HEAL, AURA_EFFECT_HANDLE_REAL);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_soothing_mist::Gone, EFFECT_0,
            SPELL_AURA_PERIODIC_HEAL, AURA_EFFECT_HANDLE_REAL);
    }
};

// Enveloping Mist and Vivify with the Wandering Mist: on the Soothing Mist target, cast at once (their mana and
// cooldowns as ever) without breaking the channel (their heals spill: the heal hook); then Comforting Veil
// (Enveloping Mist: a lesser one on the most injured ally near the target, 30% of it). Vivacious Flow: Vivify woven
// so heals 15% more.
class spell_titan_rune_mist_technique : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_mist_technique);

    SpellCastResult Weave()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetExplTargetUnit();
        if (!player || !target || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_WANDERING_MIST)
            || MistChannelTarget(player) != target)
            return SPELL_CAST_OK;
        player->CastSpell(target, GetSpellInfo()->Id, TriggerCastFlags(TRIGGERED_IGNORE_CAST_IN_PROGRESS
            | TRIGGERED_CAST_DIRECTLY));
        return SPELL_FAILED_DONT_REPORT;
    }

    void Share()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_WANDERING_MIST) || MistChannelTarget(player) != target)
            return;
        Unit* ally = SecondaryAlly(player, target);
        if (!ally)
            return;
        State& state = StateOf(player);
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (first == SPELL_ENVELOPING_MIST && HasMistMarker(player, MOD_COMFORTING_VEIL))
        {
            AuraEffect const* mist = RankedEffect(target, SPELL_ENVELOPING_MIST, player->GetGUID());
            if (!mist)
                return;
            if (state.LesserTarget && state.LesserTarget != ally->GetGUID())
                if (Unit* last = ObjectAccessor::GetUnit(*player, state.LesserTarget))
                    last->RemoveAurasDueToSpell(SPELL_LESSER_ENVELOPING_MIST, player->GetGUID());
            state.LesserTarget = ally->GetGUID();
            Refresh(player, ally, SPELL_LESSER_ENVELOPING_MIST,
                std::max<int32>(1, int32(mist->GetAmount() * VEIL_SHARE)));
        }
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_mist_technique::Weave);
        OnHit += SpellHitFn(spell_titan_rune_mist_technique::Cast);
        AfterHit += SpellHitFn(spell_titan_rune_mist_technique::Share);
    }

    // Vivacious Flow: Vivify woven into the channel heals 15% more.
    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && GetHitHeal() > 0 && GetSpellInfo()->GetFirstRankSpell()->Id == SPELL_VIVIFY
            && player->HasAura(SPELL_RUNE_WANDERING_MIST) && HasMistMarker(player, MOD_VIVACIOUS_FLOW)
            && MistChannelTarget(player) == target)
            SetHitHeal(int32(GetHitHeal() * VIVACIOUS_MORE));
    }
};

// Icy Touch, Plague Strike and Blood Strike (every rank) with the Threefold Grave: their Grave.
class spell_titan_rune_grave_strike : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_grave_strike);

    void Lay()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_THREEFOLD_GRAVE) || _done)
            return;
        _done = true;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (first == SPELL_BLOOD_STRIKE)
            CrimsonWard(player);
        if (target->IsAlive())
            LayGrave(player, first == SPELL_ICY_TOUCH ? GRAVE_FROZEN : first == SPELL_PLAGUE_STRIKE ? GRAVE_PLAGUED
                : GRAVE_CRIMSON, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_grave_strike::Lay);
    }

    bool _done = false;
};

// Mortal Strike and Bloodthirst (every rank) with Unbroken Onslaught: the other one reopens the wake, then either
// cuts a new wake through its target.
class spell_titan_rune_wake_cut : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_wake_cut);

    void Cut()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_UNBROKEN_ONSLAUGHT))
            return;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (StateOf(player).WakeCreator != first && WakeOpen(player))
            ReopenWake(player);
        if (target->IsAlive())
            CutWake(player, target, first);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_wake_cut::Cut);
    }
};

// Unbroken Onslaught's aura: any other melee ability that strikes an enemy reopens the wake.
class spell_titan_rune_unbroken_onslaught : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_unbroken_onslaught);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        SpellInfo const* spell = eventInfo.GetSpellInfo();
        Unit* struck = eventInfo.GetActionTarget();
        if (!player || !spell || !struck || struck == player || spell->DmgClass != SPELL_DAMAGE_CLASS_MELEE)
            return false;
        uint32 first = spell->GetFirstRankSpell()->Id;
        if (first == SPELL_MORTAL_STRIKE || first == SPELL_BLOODTHIRST
            || (spell->Id >= SPELL_RUNE_UNBROKEN_ONSLAUGHT && spell->Id < SPELL_RUNE_DAWNBOUND_CRUSADER))
            return false;
        if (WakeOpen(player))
            ReopenWake(player);
        return false;
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_unbroken_onslaught::CheckProc);
    }
};

// Dawn Vow (the Dawnbound Crusader's, in Beacon of Light's place): the vow on its target.
class spell_titan_rune_dawn_vow : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_dawn_vow);

    void Swear(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_DAWNBOUND_CRUSADER))
            SwearVow(player, target);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_dawn_vow::Swear, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// A Judgement with the Dawnbound Crusader: the mark.
class spell_titan_rune_judgement : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_judgement);

    void Echo()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_DAWNBOUND_CRUSADER))
            DawnAbility(player, target, GetSpellInfo()->GetFirstRankSpell()->Id);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_judgement::Echo);
    }
};

// Crusader Strike and Holy Shock's damage or heal (every rank) with the Dawnbound Crusader: an echo (DawnAbility).
class spell_titan_rune_dawn_echo : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_dawn_echo);

    void Echo()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_DAWNBOUND_CRUSADER))
            return;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        DawnAbility(player, target, first == SPELL_CRUSADER_STRIKE ? first : uint32(SPELL_HOLY_SHOCK));
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_dawn_echo::Echo);
    }
};

// Mind Flay (every rank) with the Hollow Congregation: a Hollow Echo called.
class spell_titan_rune_mind_flay : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_mind_flay);

    void Start()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && player->HasAura(SPELL_RUNE_HOLLOW_CONGREGATION))
            CallEcho(player, GetExplTargetUnit());
    }

    void Register() override
    {
        OnCast += SpellCastFn(spell_titan_rune_mind_flay::Start);
    }
};

// Mind Blast (every rank) with the Hollow Congregation: the echoes' command.
class spell_titan_rune_mind_blast : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_mind_blast);

    void Command()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && target->IsAlive() && player->HasAura(SPELL_RUNE_HOLLOW_CONGREGATION))
            CommandEchoes(player, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_mind_blast::Command);
    }
};

// The Shattered Sun's spells (the Hero's own, every rank): Fireball (a collapse, a shard), Frostbolt (a fracture),
// Ice Lance, Chain Lightning (each enemy it strikes) and Frostfire Bolt (SunSpell); the others it was once
// registered on do nothing now.
class spell_titan_rune_shattered_sun : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_shattered_sun);

    void Strike()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_SHATTERED_SUN))
            return;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (first == SPELL_FIREBALL || first == SPELL_FROSTBOLT || first == SPELL_ICE_LANCE
            || first == SPELL_CHAIN_LIGHTNING || first == SPELL_FROSTFIRE_BOLT)
            SunSpell(player, target, first);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_shattered_sun::Strike);
    }
};

// Trueshot (both windups): released, the rune's shot at its target (ReleaseTrueshot).
class spell_titan_rune_trueshot : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_trueshot);

    void Release(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && player->HasAura(SPELL_RUNE_TRUESHOT))
            ReleaseTrueshot(player, GetHitUnit());
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_trueshot::Release, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Trueshot's shot landing: its pierce, the mark, the charges and the recovery (TrueshotLanded); nothing if it missed.
class spell_titan_rune_trueshot_shot : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_trueshot_shot);

    void Landed()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_TRUESHOT))
            return;
        bool crit = false;
        for (TargetInfo const& info : *GetSpell()->GetUniqueTargetInfo())
            if (info.targetGUID == target->GetGUID())
                crit = info.crit;
        if (GetHitDamage() <= 0)
            StateOf(player).TrueshotShot = 0.0f;
        TrueshotLanded(player, target, crit);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_trueshot_shot::Landed);
    }
};

// The runes' damage over time (Grave Pestilence, Bloodletting, Hollow Flay): each second its kept tick, dealt as
// its own damage spell by whoever put it there (a summon's as its Hero's).
class spell_titan_rune_dot : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_dot);

    void Tick(AuraEffect const* aurEff)
    {
        Unit* caster = GetCaster();
        Unit* target = GetTarget();
        if (!caster || !target || !target->IsAlive())
            return;
        // The tick the script keeps; else the one the aura was cast with (never nothing).
        auto tick = dotTicks.find({ target->GetGUID(), GetId(), caster->GetGUID() });
        int32 damage = std::max(1, tick != dotTicks.end() ? tick->second : aurEff->GetAmount());
        if (Player* player = caster->ToPlayer())
            Trace(player, Acore::StringFormat("{} ticks for {}", GetSpellInfo()->SpellName[0], damage));
        // A summon's (a Hollow Echo's Hollow Flay): struck as its Hero's own, their spell crit chance.
        Player* hero = caster->GetCharmerOrOwnerPlayerOrPlayerItself();
        caster->CastCustomSpell(target, DotDamageSpell(GetId()), &damage, nullptr, nullptr, true, nullptr, nullptr,
            hero ? hero->GetGUID() : caster->GetGUID());
    }

    void Gone(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        // Phoenix Scar: a Cinder Wound running out, 25% of attack power as Fire on its target.
        if ((GetId() == SPELL_CINDER_WOUND || GetId() == SPELL_CINDER_WOUND_SPREAD)
            && GetTargetApplication()->GetRemoveMode() == AURA_REMOVE_BY_EXPIRE)
            if (Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
                player && HasEmbersMarker(player, MOD_PHOENIX_SCAR) && GetTarget()->IsAlive())
                Strike(player, GetTarget(), SPELL_PHOENIX_SCAR, player->GetTotalAttackPowerValue(BASE_ATTACK)
                    * PHOENIX_SCAR_AP
                    * SchoolBonus(player, SPELL_SCHOOL_MASK_FIRE));
        if (GetCasterGUID() && !GetTarget()->HasAura(GetId(), GetCasterGUID()))
            dotTicks.erase({ GetTarget()->GetGUID(), GetId(), GetCasterGUID() });
    }

    void Register() override
    {
        OnEffectPeriodic += AuraEffectPeriodicFn(spell_titan_rune_dot::Tick, EFFECT_0, SPELL_AURA_PERIODIC_DUMMY);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_dot::Gone, EFFECT_0, SPELL_AURA_PERIODIC_DUMMY,
            AURA_EFFECT_HANDLE_REAL);
    }
};

// The Spectral Blade's phantom (910124): the Hero's double, in Shadow Dance's purple wisps and a shadow, out of a
// Vanish puff behind the victim; QueuePhantom makes it strike and leave. It holds the Hero's weapons.
struct npc_titan_rune_phantom_assassin : public ScriptedAI
{
    npc_titan_rune_phantom_assassin(Creature* creature) : ScriptedAI(creature) { }

    void IsSummonedBy(WorldObject* summoner) override
    {
        Player* owner = summoner ? summoner->ToPlayer() : nullptr;
        if (!owner)
            return;
        owner->CastSpell(me, SPELL_CLONE_ME, true);
        for (uint8 i = 0; i < 3; ++i)
        {
            uint8 slot = i == 0 ? EQUIPMENT_SLOT_MAINHAND : i == 1 ? EQUIPMENT_SLOT_OFFHAND : EQUIPMENT_SLOT_RANGED;
            Item* item = owner->GetItemByPos(INVENTORY_SLOT_BAG_0, slot);
            me->SetUInt32Value(UNIT_VIRTUAL_ITEM_SLOT_ID + i, item ? item->GetEntry() : 0);
        }
        me->AddAura(SPELL_PHANTOM_FORM, me);
        me->CastSpell(me, SPELL_PHANTOM_VANISH, true);
        me->SetReactState(REACT_PASSIVE);
    }

    void AttackStart(Unit* /*who*/) override { }
    void UpdateAI(uint32 /*diff*/) override { }
};

// A Hollow Echo (910122): the Hero's look, hollowed, following them (Haunted Ground: where it was called; Possession:
// its target); for 10 sec a weaker Mind Flay on the Hero's target (else the one it was called for, else the
// nearest; Possession: the one it was called for first), 40 yards (Haunted Ground 50); quiet during a barrage. 5%
// more for each damage over time of the Hero's on its target (5 at most); Following Shadows, Haunted Ground,
// Possession, Silent Witness, Feeding the Void more; Moonlit Congregation an Arcane strike on their Moonfire target.
// Last Word: a last, stronger attack as it fades. Its strikes are the Hero's (their spell crit chance).
struct npc_titan_rune_hollow_echo : public ScriptedAI
{
    npc_titan_rune_hollow_echo(Creature* creature) : ScriptedAI(creature) { }

    void IsSummonedBy(WorldObject* summoner) override
    {
        Player* owner = summoner ? summoner->ToPlayer() : nullptr;
        if (!owner)
            return;
        _owner = owner->GetGUID();
        owner->CastSpell(me, SPELL_CLONE_ME, true);
        me->AddAura(SPELL_HOLLOW_ECHO, me);
        me->SetReactState(REACT_PASSIVE);
        if (!HasHollowMarker(owner, MOD_HAUNTED_GROUND) && !HasHollowMarker(owner, MOD_POSSESSION))
            me->GetMotionMaster()->MoveFollow(owner, 2.5f, frand(1.5f, 4.8f));
        scheduler.Schedule(200ms, [this](TaskContext channel)
        {
            Channel();
            channel.Repeat(500ms);
        });
        scheduler.Schedule(Milliseconds(HOLLOW_ECHO_MS - 400), [this](TaskContext)
        {
            Player* hero = Owner();
            Unit* target = Target(hero);
            if (!hero || !target || !HasHollowMarker(hero, MOD_LAST_WORD))
                return;
            int32 damage = std::max<int32>(1, int32(FlayTick(hero) * HOLLOW_SHARE * LAST_WORD_TICKS));
            EchoStrike(me, _owner, target, SPELL_HOLLOW_LAST_WORD, damage);
        });
    }

    void SetGUID(ObjectGuid const& guid, int32 /*id*/) override
    {
        _target = guid;
    }

    ObjectGuid GetGUID(int32 /*id*/) const override
    {
        return _target;
    }

    void SetData(uint32 /*id*/, uint32 value) override
    {
        _quietUntil = Now() + value;
    }

    void AttackStart(Unit* /*who*/) override { }

    void UpdateAI(uint32 diff) override
    {
        scheduler.Update(diff);
    }

private:
    Player* Owner() const
    {
        return ObjectAccessor::GetPlayer(*me, _owner);
    }

    // Its enemy: the one Mind Blast gave it during a barrage, else the Hero's target, else the one it was called
    // for, else the nearest to it. Possession: the one it was called for (or Mind Blast gave it) while it lives.
    Unit* Target(Player* hero)
    {
        if (!hero)
            return nullptr;
        float range = HOLLOW_RANGE + (HasHollowMarker(hero, MOD_HAUNTED_GROUND) ? HAUNTED_RANGE : 0.0f);
        auto fits = [&](Unit* unit)
        {
            return Valid(hero, unit) && me->IsWithinDistInMap(unit, range) && me->IsWithinLOSInMap(unit);
        };
        Unit* own = _target ? ObjectAccessor::GetUnit(*me, _target) : nullptr;
        if (HasHollowMarker(hero, MOD_POSSESSION) && fits(own))
            return own;
        if (Unit* chosen = hero->GetSelectedUnit(); Now() >= _quietUntil && fits(chosen))
        {
            _target = chosen->GetGUID();
            return chosen;
        }
        if (fits(own))
            return own;
        for (Unit* enemy : EnemiesAround(hero, me, range))
            if (fits(enemy))
            {
                _target = enemy->GetGUID();
                return enemy;
            }
        return nullptr;
    }

    void Channel()
    {
        if (Now() < _quietUntil || me->GetCurrentSpell(CURRENT_CHANNELED_SPELL))
            return;
        Player* hero = Owner();
        Unit* target = Target(hero);
        if (!target)
            return;
        // Possession: it follows its target.
        if (HasHollowMarker(hero, MOD_POSSESSION) && _following != target->GetGUID())
        {
            _following = target->GetGUID();
            me->GetMotionMaster()->MoveFollow(target, 2.5f, frand(0.0f, 2.0f * float(M_PI)));
        }
        float tick = FlayTick(hero) * HOLLOW_SHARE * (1.0f + DOT_STEP * float(DotsOn(hero, target)));
        if (HasHollowMarker(hero, MOD_FOLLOWING_SHADOWS))
            tick *= FOLLOWING;
        if (HasHollowMarker(hero, MOD_HAUNTED_GROUND))
            tick *= HAUNTED;
        if (HasHollowMarker(hero, MOD_POSSESSION))
            tick *= POSSESSION;
        if (HasHollowMarker(hero, MOD_SILENT_WITNESS) && hero->isMoving())
            tick *= SILENT_WITNESS;
        if (HasHollowMarker(hero, MOD_FEEDING_THE_VOID))
            if (Spell* drain = hero->GetCurrentSpell(CURRENT_CHANNELED_SPELL); drain
                && drain->m_spellInfo->GetFirstRankSpell()->Id == SPELL_DRAIN_SOUL
                && drain->m_targets.GetUnitTargetGUID() == target->GetGUID())
                tick *= FEEDING;
        int32 damage = std::max<int32>(1, int32(tick));
        me->SetFacingToObject(target);
        SetDotTick(me, target, SPELL_HOLLOW_FLAY, damage);
        Report(hero, SPELL_HOLLOW_FLAY, 'D', damage);
        me->CastCustomSpell(target, SPELL_HOLLOW_FLAY, &damage, nullptr, nullptr, true);
        if (HasHollowMarker(hero, MOD_MOONLIT_CONGREGATION) && Ready(_moonlitAt, 2000)
            && target->GetAuraOfRankedSpell(SPELL_MOONFIRE, hero->GetGUID()))
        {
            _moonlitAt = Now();
            int32 arcane = std::max<int32>(1, int32(RunePower(hero, SPELL_SCHOOL_MASK_ARCANE, SPELL_MIND_BLAST)
                * MOONLIT_POWER));
            EchoStrike(me, _owner, target, SPELL_MOONLIT_CONGREGATION, arcane);
        }
    }

    // The distinct damage over time spells of the Hero's on the unit (5 at most).
    static std::size_t DotsOn(Player* hero, Unit* unit)
    {
        std::set<uint32> dots;
        for (AuraType type : { SPELL_AURA_PERIODIC_DAMAGE, SPELL_AURA_PERIODIC_LEECH })
            for (AuraEffect const* effect : unit->GetAuraEffectsByType(type))
                if (effect->GetCasterGUID() == hero->GetGUID())
                    dots.insert(effect->GetId());
        return std::min(dots.size(), MAX_DOTS);
    }

    ObjectGuid _owner, _target, _following;
    uint32 _quietUntil = 0, _moonlitAt = 0;
};

// The rune's Felguard (910120): 8 sec at the Hero's side, on the Hero's target (the next when it dies). Felstorm as
// it arrives (a 2 sec spin: 4 ticks), then Cleave and melee. 50% of the Hero's power (spell power or attack power,
// the higher) in its weapon, 30% of their health; no threat.
struct npc_titan_rune_felguard : public ScriptedAI
{
    npc_titan_rune_felguard(Creature* creature) : ScriptedAI(creature) { }

    void IsSummonedBy(WorldObject* summoner) override
    {
        Player* owner = summoner ? summoner->ToPlayer() : nullptr;
        if (!owner)
            return;
        me->AddAura(SPELL_FELGUARD_GUARDIAN, me);
        uint32 health = std::max<uint32>(1, owner->CountPctFromMaxHealth(30));
        me->SetMaxHealth(health);
        me->SetHealth(health);
        float power = std::max(float(owner->SpellBaseDamageBonusDone(SPELL_SCHOOL_MASK_ALL)),
            owner->GetTotalAttackPowerValue(BASE_ATTACK)) * 0.5f;
        float swing = (BoltDamage(owner) * 0.25f) + power / 14.0f * (me->GetAttackTime(BASE_ATTACK) / 1000.0f);
        me->SetBaseWeaponDamage(BASE_ATTACK, MINDAMAGE, swing * 0.9f);
        me->SetBaseWeaponDamage(BASE_ATTACK, MAXDAMAGE, swing * 1.1f);
        me->UpdateDamagePhysical(BASE_ATTACK);
        me->SetReactState(REACT_AGGRESSIVE);
        for (uint32 tick = 0; tick < 4; ++tick)
            scheduler.Schedule(Milliseconds(500 * tick), [this](TaskContext) { DoCastSelf(SPELL_FELSTORM, true); });
        scheduler.Schedule(3s, [this](TaskContext cleave)
        {
            if (me->GetVictim())
                DoCastVictim(SPELL_FELGUARD_CLEAVE, true);
            cleave.Repeat(6s);
        });
    }

    void UpdateAI(uint32 diff) override
    {
        scheduler.Update(diff);
        Unit* victim = me->GetVictim();
        if (!victim || !victim->IsAlive())
            if (Unit* owner = me->GetOwner())
                if (Unit* next = owner->GetVictim())
                    AttackStart(next);
        DoMeleeAttackIfReady();
    }
};

// Imp Legion's imp (910121): 10 sec, Firebolt at its enemy every 2 sec from where it stands (a quarter of a volley
// bolt), then the Hero's target; no threat.
struct npc_titan_rune_fel_imp : public ScriptedAI
{
    npc_titan_rune_fel_imp(Creature* creature) : ScriptedAI(creature) { }

    void IsSummonedBy(WorldObject* /*summoner*/) override
    {
        me->AddAura(SPELL_FEL_IMP_GUARDIAN, me);
        me->SetReactState(REACT_AGGRESSIVE);
        scheduler.Schedule(500ms, [this](TaskContext bolt)
        {
            Unit* victim = me->GetVictim();
            if (!victim || !victim->IsAlive())
                if (Unit* owner = me->GetOwner())
                    victim = owner->GetVictim();
            Player* owner = me->GetOwner() ? me->GetOwner()->ToPlayer() : nullptr;
            if (victim && owner)
            {
                int32 damage = std::max<int32>(1, BoltDamage(owner) / 4);
                me->CastCustomSpell(victim, SPELL_FIREBOLT, &damage, nullptr, nullptr, true);
            }
            bolt.Repeat(2s);
        });
    }

    void AttackStart(Unit* who) override
    {
        AttackStartCaster(who, 25.0f);
    }

    void UpdateAI(uint32 diff) override
    {
        scheduler.Update(diff);
    }
};

class titan_runes_player : public PlayerScript
{
public:
    titan_runes_player() : PlayerScript("titan_runes_player", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LOGOUT,
        PLAYERHOOK_ON_LEVEL_CHANGED,
        PLAYERHOOK_ON_PLAYER_JUST_DIED,
        PLAYERHOOK_ON_UPDATE,
        PLAYERHOOK_ON_DELETE,
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT,
        PLAYERHOOK_ON_LEARN_SPELL,
        PLAYERHOOK_ON_FORGOT_SPELL
    }) { }

    // An ability a rune's taught one stands in for, learned or forgotten: taught again (or not).
    void OnPlayerLearnSpell(Player* player, uint32 spellId) override
    {
        Retaught(player, spellId);
    }

    void OnPlayerForgotSpell(Player* player, uint32 spellId) override
    {
        Retaught(player, spellId);
    }

    static void Retaught(Player* player, uint32 spellId)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        if (!info || !LegendaryRunes::IsReplacedBase(info->GetFirstRankSpell()->Id) || !player->IsInWorld())
            return;
        TeachDuelist(player, player->HasAura(SPELL_RUNE_DUELIST));
        TeachDawn(player, player->HasAura(SPELL_RUNE_DAWNBOUND_CRUSADER));
        TeachTrueshot(player, player->HasAura(SPELL_RUNE_TRUESHOT));
        TeachStormreaver(player, player->HasAura(SPELL_RUNE_STORMREAVER));
        TeachConduit(player, player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT));
        TeachScarlet(player, player->HasAura(SPELL_RUNE_SCARLET_BENEDICTION));
        TeachGlaive(player);
        TankRunes::Apply(player);
    }

    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        OnMessage(player, std::string_view(msg).substr(prefix.size()));
        return false;
    }

    // The panel's state goes out a few seconds in as well, without waiting to be asked: a request sent while the
    // client was still loading, or its answer, can be lost.
    void OnPlayerLogin(Player* player) override
    {
        Load(player);
        if (!Wildcard::IsHero(player))
            return;
        ReleaseRetired(player);
        Apply(player);
        ObjectGuid guid = player->GetGUID();
        player->m_Events.AddEventAtOffset([player, guid]()
        {
            if (player->IsInWorld() && player->GetGUID() == guid)
                SendState(player);
        }, 5s);
    }

    void OnPlayerLogout(Player* player) override
    {
        ClearCombat(player);
        states.erase(player->GetGUID().GetCounter());
    }

    void OnPlayerDelete(ObjectGuid guid, uint32 /*accountId*/) override
    {
        for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
            CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `{}` WHERE `guid` = {}", RuneTable(runeSlot),
                guid.GetCounter()));
    }

    // Every level: the panel's state (its level); at PROMPT_LEVEL the panel opens while the active spec has no rune.
    void OnPlayerLevelChanged(Player* player, uint8 oldLevel) override
    {
        if (!Wildcard::IsHero(player))
            return;
        Apply(player);
        SendState(player);
        // A slot opening: the panel opens (the second at level 30, with a word of it).
        bool opened = false;
        for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
            opened |= oldLevel < PromptLevel(runeSlot) && player->GetLevel() >= PromptLevel(runeSlot);
        if (oldLevel < SECOND_UNLOCK_LEVEL && player->GetLevel() >= SECOND_UNLOCK_LEVEL)
            ChatHandler(player->GetSession()).SendSysMessage("|cffa335eeLegendary Rune:|r your second Legendary "
                "Rune is unlocked. Choose it in the rune panel (Rune II).");
        if (opened && Prompt(player))
            Send(player, "O");
        // Again once the level's other work (Wildcard's rolls, the spec's rebuild) has run.
        ObjectGuid guid = player->GetGUID();
        player->m_Events.AddEventAtOffset([player, guid]()
        {
            if (!player->IsInWorld() || player->GetGUID() != guid)
                return;
            Apply(player);
            SendState(player);
        }, 2s);
    }

    void OnPlayerJustDied(Player* player) override
    {
        ClearCombat(player);
    }

    // Metamorphic Bond on the Hero's demon while they are in Metamorphosis; Storm Within's pulses; the five
    // newest runes' timers.
    void OnPlayerUpdate(Player* player, uint32 diff) override
    {
        // A bound rune whose aura went missing (something removed it) is put back, every 5 sec at most.
        State& watch = StateOf(player);
        watch.WatchTimer += diff;
        if (watch.WatchTimer >= RUNE_WATCH_MS)
        {
            watch.WatchTimer = 0;
            if (player->IsAlive() && Wildcard::IsHero(player) && player->GetLevel() >= UNLOCK_LEVEL)
                for (uint8 runeSlot = 0; runeSlot < RUNE_SLOTS; ++runeSlot)
                    if (RuneDef const* bound = FindRune(ActiveChoice(player, runeSlot).Rune); bound
                        && player->GetLevel() >= SlotUnlock(runeSlot) && !player->HasAura(bound->Aura))
                    {
                        Apply(player);
                        SendState(player);
                        break;
                    }
        }
        if (player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            ConduitTick(player, diff);
        else if (player->HasAura(SPELL_GALVANIZE))
            player->RemoveAurasDueToSpell(SPELL_GALVANIZE);
        if (StateOf(player).Thunder > 0.0f && (!player->IsAlive() || !player->HasAura(SPELL_RUNE_ECHOING_THUNDER)))
            ClearThunder(player);               // Echoing Thunder's Thunder goes with the rune (and with death)
        if (!StateOf(player).Balls.empty())
            BallTick(player, diff);
        if (!StateOf(player).Anomalies.empty())
            AnomalyTick(player, diff);
        if (player->HasAura(SPELL_RUNE_THREEFOLD_GRAVE))
            GraveTick(player, diff);
        if (player->HasAura(SPELL_RUNE_UNBROKEN_ONSLAUGHT))
            WakeTick(player, diff);
        if (player->HasAura(SPELL_RUNE_DAWNBOUND_CRUSADER))
            DawnTick(player, diff);
        if (player->HasAura(SPELL_RUNE_SHATTERED_SUN))
            SunTick(player, diff);
        if (player->HasAura(SPELL_RUNE_HUNGERING_RIFT) || !StateOf(player).Rifts.empty())
            RiftTick(player, diff);
        if (player->HasAura(SPELL_RUNE_HOWLING_NORTH) || StateOf(player).NorthFieldUntil)
            NorthTick(player, diff);
        if (player->HasAura(SPELL_RUNE_WILD_HUNT))
            WrathTick(player, diff);
        if (player->HasAura(SPELL_RUNE_PHOENIX_WAKE) || !StateOf(player).Flights.empty())
            FlightTick(player, diff);
        if (player->HasAura(SPELL_RUNE_ASTRAL_HORIZON) || StateOf(player).Orb || StateOf(player).OrbSatellite)
            OrbTick(player, diff);
        if (player->HasAura(SPELL_RUNE_GUIDING_LIGHT))
            StarTick(player, diff);
        if (player->HasAura(SPELL_RUNE_WELLSPRING))
            WellTick(player);
        if (player->HasAura(SPELL_RUNE_ASTRAL_CONVERGENCE) || !StateOf(player).Eventides.empty())
            EventideTick(player, diff);
        if (StateOf(player).PatchUntil)
            HollowPatchTick(player, diff);
        if (player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
            HailTick(player, diff);
        if (StateOf(player).GuardShield)
            GuardTick(player);
        if (player->HasAura(SPELL_RUNE_STORMREAVER) || StateOf(player).StormfrontTimer)
            StormfrontTick(player, diff);
        StrikerTick(player, diff);
        if (!player->HasAura(SPELL_RUNE_FEL_COMMANDMENT))
            return;
        State& state = StateOf(player);
        state.BondTimer += diff;
        if (state.BondTimer < BOND_CHECK_MS)
            return;
        state.BondTimer = 0;
        Pet* demon = Demon(player);
        if (!demon)
            return;
        bool bond = HasMarker(player, MOD_METAMORPHIC_BOND) && InMetamorphosis(player);
        if (bond && !demon->HasAura(SPELL_METAMORPHIC_BOND))
            demon->AddAura(SPELL_METAMORPHIC_BOND, demon);
        else if (!bond && demon->HasAura(SPELL_METAMORPHIC_BOND))
            demon->RemoveAurasDueToSpell(SPELL_METAMORPHIC_BOND);
    }
};

// The Hero's demon: a hit grants Fel Command, once every 4 sec (2 with Infernal Pact); with Metamorphic Bond, in
// Metamorphosis, it strikes 2 more enemies within 5 yards for half. Entering Metamorphosis with Demonic Ascension:
// 5 Fel Command.
class titan_runes_unit : public UnitScript
{
public:
    titan_runes_unit() : UnitScript("titan_runes_unit", true, { UNITHOOK_ON_DAMAGE, UNITHOOK_ON_AURA_APPLY,
        UNITHOOK_MODIFY_HEAL_RECEIVED, UNITHOOK_MODIFY_MELEE_DAMAGE, UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK }) { }

    // A melee swing (Windfury's too): the Stormreaver's Stormbringer.
    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (!player || !target || !damage || !player->IsValidAttackTarget(target))
            return;
        if (player->HasAura(SPELL_RUNE_STORMREAVER))
            Stormbringer(player);
    }

    // A tick of the Hero's Flame Shock with the Stormreaver: Lava Lash's reset.
    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (player && target && damage && spellInfo && spellInfo->GetFirstRankSpell()->Id == SPELL_FLAME_SHOCK
            && player->HasAura(SPELL_RUNE_STORMREAVER))
            LavaReset(player);
    }

    // Peaceful Focus (the Wandering Mist): Soothing Mist 60% stronger on a target wearing the Hero's Enveloping Mist.
    // The Evergrove's Heartwood and Wild Bloom on the ticks of their Rejuvenation and Wild Growth. Every heal of the
    // Hero's on their Wellspring's bearer fills it (what it heals, no overhealing).
    void ModifyHealReceived(Unit* target, Unit* healer, uint32& heal, SpellInfo const* spellInfo) override
    {
        if (Player* player = healer ? healer->ToPlayer() : nullptr; player && target && spellInfo && heal
            && player->HasAura(SPELL_RUNE_EVERGROVE))
            heal = uint32(GroveTick(player, target, spellInfo->GetFirstRankSpell()->Id, float(heal)));
        if (Player* player = healer ? healer->ToPlayer() : nullptr; player && target && spellInfo && heal
            && !WellOwnHeal(spellInfo->Id) && player->HasAura(SPELL_RUNE_WELLSPRING) && target == WellBearer(player))
            WellFill(player, target, spellInfo->GetFirstRankSpell()->Id, float(Effective(target, int32(heal))));
        if (target && healer && spellInfo && spellInfo->GetFirstRankSpell()->Id == SPELL_SOOTHING_MIST
            && healer->IsPlayer()
            && HasMistMarker(healer, MOD_PEACEFUL_FOCUS) && healer->HasAura(SPELL_RUNE_WANDERING_MIST)
            && target->GetAuraOfRankedSpell(SPELL_ENVELOPING_MIST, healer->GetGUID()))
            heal = uint32(heal * (1.0f + PEACEFUL_PCT / 100.0f));
        // The Wandering Mist: a heal of the Hero's on their channel target spills over.
        if (Player* player = healer ? healer->ToPlayer() : nullptr; player && target && spellInfo && heal
            && !MistOwnHeal(spellInfo->Id) && player->HasAura(SPELL_RUNE_WANDERING_MIST)
            && target == MistChannelTarget(player))
            Wander(player, target, spellInfo->GetFirstRankSpell()->Id, float(heal));
    }

    void OnDamage(Unit* attacker, Unit* victim, uint32& damage) override
    {
        static bool cleaving = false;
        if (!attacker || !victim || !damage || cleaving || !attacker->IsPet())
            return;
        Player* owner = attacker->GetCharmerOrOwnerPlayerOrPlayerItself();
        if (!owner || owner == attacker || !owner->HasAura(SPELL_RUNE_FEL_COMMANDMENT) || Demon(owner) != attacker)
            return;

        State& state = StateOf(owner);
        uint32 now = GameTime::GetGameTimeMS().count();
        uint32 interval = HasMarker(owner, MOD_INFERNAL_PACT) ? INFERNAL_PACT_INTERVAL_MS : DEMON_STACK_INTERVAL_MS;
        if (now - state.LastDemonStack >= interval)
        {
            state.LastDemonStack = now;
            Gain(owner, 1);
        }

        if (HasMarker(owner, MOD_METAMORPHIC_BOND) && InMetamorphosis(owner))
        {
            std::vector<Unit*> enemies = EnemiesAround(owner, victim, BOND_CLEAVE_RANGE);
            enemies.erase(std::remove(enemies.begin(), enemies.end(), victim), enemies.end());
            if (enemies.size() > BOND_CLEAVE_TARGETS)
                enemies.resize(BOND_CLEAVE_TARGETS);
            int32 share = std::max<int32>(1, int32(damage / 2));
            cleaving = true;
            for (Unit* enemy : enemies)
                attacker->CastCustomSpell(enemy, SPELL_METAMORPHIC_CLEAVE, &share, nullptr, nullptr, true);
            cleaving = false;
        }
    }

    void OnAuraApply(Unit* unit, Aura* aura) override
    {
        uint32 id = aura->GetId();
        if (id != SPELL_METAMORPHOSIS_DH && id != SPELL_METAMORPHOSIS_WARLOCK)
            return;
        if (Player* player = unit->ToPlayer())
            if (HasMarker(player, MOD_DEMONIC_ASCENSION))
                Gain(player, MAX_STACKS);
    }
};

// The damage enemies deal a Hero with these runes: Ursoc's Champion's mark, Echoing Thunder's Commanding Thunder
// and Deafening Impact, Iron Reckoning's Commanding Force. Echoing Thunder's Stormstep: the Hero's dodge and parry
// against their target.
class titan_runes_taken : public UnitScript
{
public:
    titan_runes_taken() : UnitScript("titan_runes_taken", true, { UNITHOOK_MODIFY_MELEE_DAMAGE,
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN, UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK,
        UNITHOOK_ON_BEFORE_ROLL_MELEE_OUTCOME_AGAINST }) { }

    static float Share(Unit* target, Unit* attacker, SpellSchoolMask school)
    {
        Player* player = target ? target->ToPlayer() : nullptr;
        if (!player || !attacker || attacker == target)
            return 1.0f;
        float share = 1.0f;
        if (player->HasAura(SPELL_RUNE_URSOCS_CHAMPION))
            share *= UrsocTakenShare(player, attacker);
        if (player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
            share *= ThunderTakenShare(player, attacker, school);
        if (player->HasAura(SPELL_RUNE_IRON_RECKONING))
            share *= IronTakenShare(player, attacker);
        return share;
    }

    void OnBeforeRollMeleeOutcomeAgainst(Unit const* attacker, Unit const* victim, WeaponAttackType /*attType*/,
        int32& /*attackerMaxSkillValueForLevel*/, int32& /*victimMaxSkillValueForLevel*/,
        int32& /*attackerWeaponSkill*/, int32& /*victimDefenseSkill*/, int32& /*crit_chance*/,
        int32& /*miss_chance*/, int32& dodge_chance, int32& parry_chance, int32& /*block_chance*/) override
    {
        Player* player = victim ? const_cast<Unit*>(victim)->ToPlayer() : nullptr;
        if (!player || !attacker || !player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
            return;
        if (int32 more = StormstepChance(player, attacker))
        {
            if (dodge_chance > 0)
                dodge_chance += more;
            if (parry_chance > 0)
                parry_chance += more;
        }
    }

    template <typename T>
    static void Scale(T& amount, float share)
    {
        if (share < 1.0f && amount > 0)
            amount = std::max<T>(1, T(float(amount) * share + 0.5f));
    }

    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        if (target && target->IsPlayer() && attacker)
            Scale(damage, Share(target, attacker, attacker->GetMeleeDamageSchoolMask()));
    }

    void ModifySpellDamageTaken(Unit* target, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        if (target && target->IsPlayer() && spellInfo)
            Scale(damage, Share(target, attacker, spellInfo->GetSchoolMask()));
    }

    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        if (!target || !target->IsPlayer() || !spellInfo || spellInfo->HasAura(SPELL_AURA_PERIODIC_HEAL)
            || spellInfo->HasAura(SPELL_AURA_OBS_MOD_HEALTH))
            return;
        Scale(damage, Share(target, attacker, spellInfo->GetSchoolMask()));
    }
};

// Arcane Blast (every rank): Arcane Mind's Insight (Expanding Intellect's on a crit, Storm Conduit's mark, Arcane
// Charge); Astral Horizon, the Orb's victim empowers its next bolt (and charges Unstable Orb).
class spell_titan_rune_arcane_blast : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_arcane_blast);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target)
            return;
        if (player->HasAura(SPELL_RUNE_ARCANE_MIND))
        {
            BlastInsight(player, HitCrit(GetSpell(), target));
            MindBlasted(player, target);
        }
        if (player->HasAura(SPELL_RUNE_ASTRAL_HORIZON) && GetHitDamage() > 0)
            HorizonBlast(player, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_arcane_blast::Hit);
    }
};

// Arcane Explosion (every rank): Arcane Mind's Insight on 3 enemies or more (Expanding Intellect's on a crit) and
// Arcane Charge, once a cast; Astral Horizon, the Orb's pulse (and Unstable Orb's charge).
class spell_titan_rune_arcane_explosion : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_arcane_explosion);

    void Hit()
    {
        Unit* target = GetHitUnit();
        if (!target)
            return;
        ++_hits;
        if (HitCrit(GetSpell(), target))
            _crit = true;
    }

    void Done()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player)
            return;
        if (player->HasAura(SPELL_RUNE_ASTRAL_HORIZON))
            HorizonExplosion(player);
        if (player->HasAura(SPELL_RUNE_ARCANE_MIND))
            MindExplosion(player, _hits, _crit);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_arcane_explosion::Hit);
        AfterCast += SpellCastFn(spell_titan_rune_arcane_explosion::Done);
    }

    uint32 _hits = 0;
    bool _crit = false;
};

// Arcane Missiles (every rank) with Arcane Mind at 3 Insight or more: empowered (free, its Insight volley). Unbound
// Mind: no channel (its auras prevented; the Insight missiles fly on their own). Astral Horizon: a new channel's
// Arcane Resonance.
class spell_titan_rune_arcane_missiles : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_arcane_missiles);

    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetExplTargetUnit();
        if (player)
            StateOf(player).ResonanceBolts = 0;
        if (!player || !target || !player->HasAura(SPELL_RUNE_ARCANE_MIND) || Insight(player) < INSIGHT_THRESHOLD)
            return;
        _empowered = true;
        _unbound = HasMindMarker(player, MOD_UNBOUND_MIND);
        Empower(player, target, GetSpellInfo());
    }

    // Both its auras (the dummy on the target, the missiles' on the Hero): without them the channel ends at once.
    void NoChannel(SpellMissInfo /*missInfo*/)
    {
        if (_unbound)
            PreventHitAura();
    }

    void Refund()
    {
        if (!_empowered)
            return;
        if (Player* player = GetCaster()->ToPlayer())
            if (int32 cost = GetSpell()->GetPowerCost(); cost > 0)
                player->ModifyPower(POWER_MANA, cost);
    }

    void Register() override
    {
        OnCast += SpellCastFn(spell_titan_rune_arcane_missiles::Cast);
        BeforeHit += BeforeSpellHitFn(spell_titan_rune_arcane_missiles::NoChannel);
        AfterCast += SpellCastFn(spell_titan_rune_arcane_missiles::Refund);
    }

    bool _empowered = false;
    bool _unbound = false;
};

// Arcane Missiles' channel (every rank) with Arcane Mind: an empowered one completed.
class spell_titan_rune_arcane_missiles_channel : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_arcane_missiles_channel);

    void Gone(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Player* player = GetTarget()->ToPlayer();
        if (!player || !StateOf(player).MindChannel)
            return;
        StateOf(player).MindChannel = false;
        if (GetTargetApplication()->GetRemoveMode() == AURA_REMOVE_BY_EXPIRE && player->HasAura(SPELL_RUNE_ARCANE_MIND))
            MindComplete(player);
    }

    void Register() override
    {
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_arcane_missiles_channel::Gone, EFFECT_1,
            SPELL_AURA_PERIODIC_TRIGGER_SPELL, AURA_EFFECT_HANDLE_REAL);
    }
};

// Arcane Missiles' own missile (every rank): an empowered channel's are Arcane Mind's (the rune's own strike for as
// much as the missile, so rune power raises it as the volley's); Astral Horizon's Arcane Resonance, a bolt from the
// Orb.
class spell_titan_rune_arcane_missile : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_arcane_missile);

    void Damage(SpellEffIndex effIndex)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        Unit* target = GetHitUnit();
        if (!player || !target)
            return;
        if (player->HasAura(SPELL_RUNE_ASTRAL_HORIZON))
            HorizonMissile(player, target);
        if (!StateOf(player).MindChannel || !player->HasAura(SPELL_RUNE_ARCANE_MIND))
            return;
        PreventHitDefaultEffect(effIndex);
        Strike(player, target, SPELL_CHANNEL_INSIGHT, DirectDamage(player, target, GetSpellInfo()->Id));
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_arcane_missile::Damage, EFFECT_0,
            SPELL_EFFECT_SCHOOL_DAMAGE);
    }
};

// Frostbolt (every rank) with the Splintered Crown: a direct hit forms an Icicle.
class spell_titan_rune_frostbolt_icicle : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_frostbolt_icicle);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && GetHitDamage() > 0 && player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
            FormIcicle(player, target, float(GetHitDamage()));
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_frostbolt_icicle::Hit);
    }
};

// Pyroblast (every rank) with Phoenix Wake: a direct hit leaves the Ember; the cast spends Ashen Flock's haste.
class spell_titan_rune_pyroblast_ember : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_pyroblast_ember);

    // Its direct hit on the Hero's Phoenix Burn target: 15% more.
    void Burning()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && GetHitDamage() > 0 && player->HasAura(SPELL_RUNE_PHOENIX_WAKE)
            && target->HasAura(SPELL_PHOENIX_BURN, player->GetGUID()))
            SetHitDamage(int32(float(GetHitDamage()) * BURNING_PYROBLAST));
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && target->IsAlive() && GetHitDamage() > 0 && player->HasAura(SPELL_RUNE_PHOENIX_WAKE))
            PlaceEmber(player, target, float(GetHitDamage()));
        if (player && target && GetHitDamage() > 0 && player->HasAura(SPELL_RUNE_EMBERS_WRATH))
            EmberPyroblast(player, target);
    }

    void Spent()
    {
        if (Player* player = GetCaster()->ToPlayer())
            player->RemoveAurasDueToSpell(SPELL_ASHEN_FLOCK);
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_pyroblast_ember::Burning);
        AfterHit += SpellHitFn(spell_titan_rune_pyroblast_ember::Hit);
        AfterCast += SpellCastFn(spell_titan_rune_pyroblast_ember::Spent);
    }
};

// Fire Blast (every rank) with Phoenix Wake, on the Ember's host: the phoenix.
class spell_titan_rune_fire_blast_phoenix : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_fire_blast_phoenix);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_PHOENIX_WAKE))
            return;
        State& state = StateOf(player);
        Trace(player, Acore::StringFormat("Fire Blast on {}: the Ember's host {}, its Ember {}", target->GetName(),
            target->GetGUID() == state.EmberHost ? "yes" : "no",
            target->HasAura(SPELL_PHOENIX_EMBER, player->GetGUID()) ? "on it" : "not on it"));
        if (target->GetGUID() != state.EmberHost || !target->HasAura(SPELL_PHOENIX_EMBER, player->GetGUID()))
            return;
        target->RemoveAurasDueToSpell(SPELL_PHOENIX_EMBER, player->GetGUID());
        state.EmberHost.Clear();
        ReleasePhoenix(player, target, state.EmberPyro);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_fire_blast_phoenix::Hit);
    }
};

// Arcane Barrage (every rank): Astral Horizon's Orb; Arcane Mind spends up to 2 Insight, 15% more each and an
// enemy within 8 yards each for 30% of the hit.
class spell_titan_rune_arcane_barrage : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_arcane_barrage);

    void Spend()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !GetHitUnit() || GetHitDamage() <= 0 || !player->HasAura(SPELL_RUNE_ARCANE_MIND))
            return;
        _spent = std::min<uint8>(BARRAGE_INSIGHT, Insight(player));
        if (!_spent)
            return;
        SpendInsight(player, _spent);
        SetHitDamage(int32(float(GetHitDamage()) * (1.0f + BARRAGE_STEP * float(_spent))));
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target)
            return;
        if (player->HasAura(SPELL_RUNE_ASTRAL_HORIZON))
            LaunchOrb(player, target, float(std::max(0, GetHitDamage())));
        uint8 count = _spent;
        for (Unit* enemy : EnemiesAround(player, target, BARRAGE_RANGE))
            if (enemy != target && count)
            {
                Strike(player, enemy, SPELL_INSIGHT_MISSILE, float(GetHitDamage()) * BARRAGE_SPLASH);
                --count;
            }
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_arcane_barrage::Spend);
        AfterHit += SpellHitFn(spell_titan_rune_arcane_barrage::Hit);
    }

    uint8 _spent = 0;
};

// Prayer of Mending (every rank) with Guiding Light: the Guiding Star in place of its prayer (its effects trigger
// the prayer's aura and its jump: neither happens).
class spell_titan_rune_prayer_of_mending : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_prayer_of_mending);

    void Star(SpellEffIndex effIndex)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* ally = GetHitUnit();
        if (!player || !ally || !player->HasAura(SPELL_RUNE_GUIDING_LIGHT))
            return;
        PreventHitDefaultEffect(effIndex);
        if (effIndex == EFFECT_0 && CanBear(player, ally))
            PlaceStar(player, ally);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_prayer_of_mending::Star, EFFECT_0,
            SPELL_EFFECT_TRIGGER_SPELL_WITH_VALUE);
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_prayer_of_mending::Star, EFFECT_1,
            SPELL_EFFECT_TRIGGER_SPELL);
    }
};

// Flash Heal and Greater Heal (every rank) with Guiding Light: Greater Heal moves the star to its target; Flash Heal
// on the bearer, Quickened Light.
class spell_titan_rune_guiding_heal : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_guiding_heal);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* ally = GetHitUnit();
        if (player && ally && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_GUIDING_LIGHT))
            GuidingHeal(player, ally, GetSpellInfo()->GetFirstRankSpell()->Id, nullptr);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_guiding_heal::Hit);
    }
};

// The phoenix (910125) and the Arcane Orb (910126), retail's looks on invisible bodies: they fly where the Hero's
// rune sends them (FlightTick, OrbTick), nothing else.
struct npc_titan_rune_flier : public ScriptedAI
{
    npc_titan_rune_flier(Creature* creature) : ScriptedAI(creature) { }

    void Reset() override { }
    void AttackStart(Unit* /*who*/) override { }
    void MoveInLineOfSight(Unit* /*who*/) override { }
    void UpdateAI(uint32 /*diff*/) override { }
};

// Starfire (every rank, direct hits): Elune's Guardian's owl (Hunter's Pursuit's Exposed Prey spent for 25% more
// first, the owl taking the bigger hit), Astral Convergence's collision, Arcane Mind's Starfall Equation.
class spell_titan_rune_starfire : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_starfire);

    void Exposed()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetHitDamage() <= 0 || !player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN)
            || !target->HasAura(SPELL_EXPOSED_PREY, player->GetGUID()))
            return;
        target->RemoveAurasDueToSpell(SPELL_EXPOSED_PREY, player->GetGUID());
        SetHitDamage(int32(GetHitDamage() * EXPOSED_STARFIRE));
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetHitDamage() <= 0)
            return;
        if (player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN))
            CallOwl(player, target, float(GetHitDamage()));
        if (player->HasAura(SPELL_RUNE_ASTRAL_CONVERGENCE))
            ConvergenceStarfire(player, target);
        if (player->HasAura(SPELL_RUNE_ARCANE_MIND))
            MindStarfire(player);
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_starfire::Exposed);
        AfterHit += SpellHitFn(spell_titan_rune_starfire::Hit);
    }
};

// Wrath (every rank): Twilight Hunt's 25% more on its marked target (the mark spent); Elune's Guardian's return
// strike on Moonlit Prey (and Twilight Hunt's owl); Astral Convergence's Sunlight or flare.
class spell_titan_rune_wrath : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_wrath);

    void Hunted()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !target->HasAura(SPELL_TWILIGHT_HUNT, player->GetGUID()))
            return;
        target->RemoveAurasDueToSpell(SPELL_TWILIGHT_HUNT, player->GetGUID());
        SetHitDamage(int32(GetHitDamage() * TWILIGHT_HUNT));
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetHitDamage() <= 0)
            return;
        if (player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN))
            OwlReturn(player, target, float(GetHitDamage()));
        if (player->HasAura(SPELL_RUNE_ASTRAL_CONVERGENCE))
            ConvergenceWrath(player, target);
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_wrath::Hunted);
        AfterHit += SpellHitFn(spell_titan_rune_wrath::Hit);
    }
};

// The Extended Options' other abilities (every rank): their direct hits and heals, to the runes that answer them.
// Lightning Bolt (Astral Convergence's lesser flare; Arcane Mind's Insight, Storm Conduit; Astral Horizon's
// Orbital Lightning), Frostbolt (Missile Shards, Frostfeather, Frostbound Sermon),
// Shadow Bolt (Devouring Command), Lava Burst and Scorch (Phoenix Wake's Lava Flock, Hot Pursuit), Arcane Shot,
// Aimed Shot and Steady Shot (Distant Spark, Command the Hunt, Hunter's Pursuit), Chain Heal and Holy Shock on an
// ally (Guiding Light's Chain Guidance, Holy Passage).
class spell_titan_rune_extended_hit : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_extended_hit);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target)
            return;
        uint32 first = LegendaryRunes::CountsAs(GetSpellInfo());     // a replacement's main hit: its base
        if (player->HasAura(SPELL_RUNE_URSOCS_CHAMPION)
            && (first == SPELL_MANGLE_BEAR || first == SPELL_SWIPE_BEAR || first == TankRunes::SPELL_EARTH_SHOCK
                || first == SPELL_THUNDER_CLAP || (first == SPELL_EARTH_SHIELD_HEAL && target == player)))
            UrsocAbility(player, target, first);
        if (player->HasAura(SPELL_RUNE_SANCTIFIED_PARAGON))
        {
            if (first == SPELL_CHARGE || first == SPELL_DIVINE_SHIELD || first == SPELL_FLASH_HEAL
                || (first == SPELL_CRUSADER_STRIKE && GetHitDamage() > 0 && player->IsValidAttackTarget(target)))
                ParagonAbility(player, target, first, _castHeal);
            if (first == SPELL_HOLY_SHOCK_HEAL)
                ParagonHolyShock(player, target, _castHeal);
            // Judgement itself deals nothing (its seal's damage is another spell): the bonus goes with it landing on
            // an enemy.
            if ((first == SPELL_JUDGEMENT_OF_LIGHT || first == SPELL_JUDGEMENT_OF_WISDOM
                || first == SPELL_JUDGEMENT_OF_JUSTICE) && LegendaryRunes::IsOriginal(GetSpell())
                && player->IsValidAttackTarget(target))
                ParagonJudgment(player, target);
            if (GetHitDamage() > 0 && first == SPELL_SHIELD_OF_RIGHTEOUSNESS)
                ParagonRighteous(player, target);
        }
        if ((first == SPELL_REVENGE || first == SPELL_EARTH_SHIELD_HEAL)
            && (first == SPELL_EARTH_SHIELD_HEAL || LegendaryRunes::IsOriginal(GetSpell()))
            && player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
            ThunderAbility(player, target, first, int32(_castHeal));
        if ((first == SPELL_RIPTIDE || first == SPELL_HOLY_SHOCK_HEAL)
            && (first == SPELL_HOLY_SHOCK_HEAL || !GetSpell()->IsTriggered()) && player->HasAura(SPELL_RUNE_WELLSPRING))
            WellTouch(player, target, first);
        // Ball Lightning's burst on its victim is Lightning Bolt's hit (its arcs and Overload); Storm Lance's
        // Fulmination is in its own hit.
        if (player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT)
            && (!GetSpell()->IsTriggered() || GetSpellInfo()->Id == SPELL_BALL_LIGHTNING_BURST))
            ConduitHit(player, target, first, float(GetHitDamage()));
        if ((first == SPELL_CHAIN_HEAL || first == SPELL_LAVA_LASH)
            && LegendaryRunes::IsOriginal(GetSpell()) && player->HasAura(SPELL_RUNE_DAWNBOUND_CRUSADER))
            DawnAbility(player, target, first);
        bool hostile = player->IsValidAttackTarget(target);
        if (first == SPELL_HORN_OF_WINTER && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HOWLING_NORTH))
            NorthHorn(player);
        if (hostile && GetHitDamage() > 0 && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HUNGERING_RIFT))
            RiftHit(player, target, first);
        if (hostile && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HOWLING_NORTH))
            NorthHit(player, target, first);
        if (hostile && first == SPELL_MULTI_SHOT && !GetSpell()->IsTriggered()
            && player->HasAura(SPELL_RUNE_WILD_HUNT))
            HuntMultiShot(player, target);
        if (hostile && player->HasAura(SPELL_RUNE_TRUESHOT))
        {
            if ((first == SPELL_MULTI_SHOT || first == SPELL_SILENCING_SHOT) && !GetSpell()->IsTriggered())
                TrueshotCharge(player, first, target, GetExplTargetUnit());
            else if ((first == SPELL_STEADY_SHOT || first == SPELL_ARCANE_SHOT) && !GetSpell()->IsTriggered()
                && GetHitDamage() > 0)
                TrueshotAimShot(player, first);
        }
        if (player->HasAura(SPELL_RUNE_SCARLET_BENEDICTION))
            ScarletHit(player, target, first, GetSpell(), _castHeal, _opened);
        if (player->HasAura(SPELL_RUNE_EVERGROVE) && player->IsFriendlyTo(target))
        {
            if (first == SPELL_REJUVENATION)
            {
                if (HasGroveMarker(player, MOD_GROVE_EVERGREEN))
                    GroveRenewOwn(player, target);          // Evergreen: 18 sec
                if (!GetSpell()->IsTriggered())
                    GroveRejuvenation(player, target, _groveBefore, _groveFull);
            }
            else if (first == SPELL_SWIFTMEND)
                GroveSwiftmend(player, target, _castHeal, _groveBefore, _groveOwnMs);
            else
                GroveHeal(player, target, first, _opened);
        }
        if (!GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_IRON_RECKONING))
            IronAbility(player, target, first, float(GetHitDamage()));
        StrikerHit(player, target, GetSpell(), float(GetHitDamage()), _striker);
        if (first == SPELL_CHAIN_HEAL || first == SPELL_HOLY_SHOCK)
        {
            if (player->IsFriendlyTo(target) && player->HasAura(SPELL_RUNE_GUIDING_LIGHT))
                GuidingHeal(player, target, first, GetExplTargetUnit());
            return;
        }
        if (GetHitDamage() <= 0)
            return;
        bool convergence = player->HasAura(SPELL_RUNE_ASTRAL_CONVERGENCE);
        bool mind = player->HasAura(SPELL_RUNE_ARCANE_MIND);
        bool horizon = player->HasAura(SPELL_RUNE_ASTRAL_HORIZON);
        switch (first)
        {
            case SPELL_LIGHTNING_BOLT:
                if (player->HasAura(SPELL_RUNE_WILD_HUNT))
                    HuntStorm(player, target);
                if (convergence)
                    ConvergenceBolt(player, target);
                if (mind)
                    MindBolt(player, target);
                if (horizon)
                    HorizonStrike(player, target, first);
                break;
            case SPELL_ICE_LANCE:
                if (player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
                    CrownIceLance(player, target);
                break;
            case SPELL_CONE_OF_COLD:
                if (player->HasAura(SPELL_RUNE_SPLINTERED_CROWN) && _cones < CONE_ICICLES)
                {
                    ++_cones;
                    CrownCone(player, target);
                }
                break;
            case SPELL_ICY_TOUCH:
            case SPELL_FIRE_BLAST:
                if (player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
                    CrownStrike(player, target, first);
                if (first == SPELL_FIRE_BLAST && player->HasAura(SPELL_RUNE_DUELIST))
                    DuelistStrike(player, first);
                if (first == SPELL_FIRE_BLAST && mind)
                    MindFireBlast(player, target);
                if (first == SPELL_FIRE_BLAST && horizon)
                    HorizonStrike(player, target, first);
                break;
            case SPELL_FROSTBOLT:
                if (mind)
                    MindFrostbolt(player);
                if (player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN))
                    OwlFrostbolt(player, target);
                if (player->HasAura(SPELL_RUNE_HOLLOW_CONGREGATION))
                    HollowStrike(player, target, first);
                if (player->HasAura(SPELL_RUNE_WHITEFANG))
                    FangFrostbolt(player, target);
                break;
            case SPELL_SHADOW_BOLT:
                if (player->HasAura(SPELL_RUNE_HOLLOW_CONGREGATION))
                    HollowStrike(player, target, first);
                break;
            case SPELL_AIMED_SHOT:
            case SPELL_STEADY_SHOT:
                if (player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN))
                    OwlShot(player, target, first);
                break;
            case SPELL_LAVA_BURST:
            case SPELL_SCORCH:
                if (player->HasAura(SPELL_RUNE_PHOENIX_WAKE))
                    PhoenixStrike(player, target, first);
                break;
            case SPELL_ARCANE_SHOT:
                if (player->HasAura(SPELL_RUNE_WILD_HUNT))
                    HuntArcane(player, target);
                if (player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN))
                    OwlShot(player, target, first);
                break;
            default:
                break;
        }
    }

    // The Splintered Crown's Frostbite: a Frostbolt or Ice Lance 20% more (and Brittle Impact's, Deep Freeze's
    // Frostbolt). Lava Lash's Flametongue bonus without an off-hand item.
    void Damage()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target == player && GetHitHeal() > 0 && GetSpellInfo()->Id == SPELL_DEATH_STRIKE_HEAL
            && player->HasAura(SPELL_RUNE_HOWLING_NORTH))
            SetHitHeal(int32(NorthMending(player, float(GetHitHeal()))));
        if (player && target && GetHitHeal() > 0 && player->HasAura(SPELL_RUNE_EVERGROVE))
            SetHitHeal(int32(GroveHealing(player, target, GetSpellInfo()->GetFirstRankSpell()->Id,
                float(GetHitHeal()))));
        // The heal as cast, before a crit (by AfterHit the core keeps only what it healed: nothing on a full ally).
        _castHeal = float(std::max(0, GetHitHeal()));
        if (!player || !target || GetHitDamage() <= 0)
            return;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (first == SPELL_REVENGE && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_IRON_RECKONING))
            SetHitDamage(int32(IronDamage(player, first, float(GetHitDamage()))));
        float damage = float(GetHitDamage()) * StrikerDamage(player, target, GetSpell(), _striker);
        if ((first == SPELL_FROSTBOLT || first == SPELL_ICE_LANCE) && player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
            damage = CrownBoltDamage(player, target, first, damage);
        if (GetSpellInfo()->Id == SPELL_LAVA_LASH)
            damage *= LavaLashFlametongue(player, false);
        if (first == SPELL_LAVA_LASH && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_STORMREAVER))
            damage *= LavaLashMultiplier(player);
        if (first == SPELL_FROST_STRIKE && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HOWLING_NORTH))
            damage = NorthStrikeDamage(player, damage);
        if (first == SPELL_LIGHTNING_BOLT && !GetSpell()->IsTriggered()
            && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT) && HasStormMarker(player, MOD_FORKED_CONDUIT))
            damage *= FORKED_BOLT;
        if ((first == SPELL_ARCANE_SHOT || first == SPELL_CHIMERA_SHOT) && player->HasAura(SPELL_RUNE_TRUESHOT))
            damage = TrueshotDamage(player, target, first, damage, GetSpell()->IsTriggered());
        SetHitDamage(int32(damage));
    }

    // Holy Shock or Chain Heal begun on the Wandering Mist's channel target (it ends the channel).
    SpellCastResult Watch()
    {
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        // The Wandering Mist: Holy Shock (Holy Thread) or Chain Heal (Chain of Jade) on the channel target, cast at
        // once (its mana and cooldown as ever) without breaking the channel.
        if (Player* player = GetCaster()->ToPlayer(); player && (first == SPELL_HOLY_SHOCK || first == SPELL_CHAIN_HEAL)
            && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_WANDERING_MIST)
            && MistWeave(player, GetExplTargetUnit(), first))
        {
            player->CastSpell(GetExplTargetUnit(), GetSpellInfo()->Id,
                TriggerCastFlags(TRIGGERED_IGNORE_CAST_IN_PROGRESS | TRIGGERED_CAST_DIRECTLY));
            return SPELL_FAILED_DONT_REPORT;
        }
        if (Player* player = GetCaster()->ToPlayer(); player && first == SPELL_LIGHTNING_BOLT
            && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            ConduitWatch(player);
        if (Player* player = GetCaster()->ToPlayer(); player && StrikerCheck(player, GetSpell(), _striker))
            return SPELL_FAILED_DONT_REPORT;
        return SPELL_CAST_OK;
    }

    // Lightning Bolt cast with the Stormbound Conduit: its charge (ConduitCast); Chain Lightning: its 2, once a
    // cast however many it hits. The striker runes' casts (StrikerCast).
    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player)
            return;
        StrikerCast(player, GetSpell(), GetExplTargetUnit(), _striker);
        if (GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            return;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (first == SPELL_LIGHTNING_BOLT)
            ConduitCast(player, GetSpell(), 1);
        else if (first == SPELL_CHAIN_LIGHTNING)
            AddCharges(player, CHAIN_CHARGES);
    }

    // The Condemned's Sentence: Execute takes the Wounds as it is cast.
    void Begin()
    {
        if (Player* player = GetCaster()->ToPlayer())
            StrikerBefore(player, GetSpell(), GetExplTargetUnit());
    }

    // The Evergrove: the Hero's own Rejuvenation about to land (its stacks there before, and whether the ally was
    // at 90% health or more); Swiftmend about to land (the stacks before, and their own Rejuvenation's time left:
    // the core eats it).
    void Before(SpellMissInfo /*missInfo*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (!player || !target || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_EVERGROVE)
            || (first != SPELL_REJUVENATION && first != SPELL_SWIFTMEND))
            return;
        _groveBefore = GroveStacks(player, target);
        _groveFull = target->GetHealthPct() >= GROVE_SEEK_PCT;
        Aura* own = target->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID());
        _groveOwnMs = own ? own->GetDuration() : 0;
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_extended_hit::Watch);
        AfterCast += SpellCastFn(spell_titan_rune_extended_hit::Cast);
        BeforeCast += SpellCastFn(spell_titan_rune_extended_hit::Begin);
        BeforeHit += BeforeSpellHitFn(spell_titan_rune_extended_hit::Before);
        OnHit += SpellHitFn(spell_titan_rune_extended_hit::Damage);
        AfterHit += SpellHitFn(spell_titan_rune_extended_hit::Hit);
    }

    uint8 _cones = 0;
    uint8 _opened = 0;                              // Blooms opened, allies grown, by this cast
    float _castHeal = 0.0f;                         // the hit's heal as cast (OnHit), overhealing included
    uint8 _groveBefore = 0;
    bool _groveFull = false;
    int32 _groveOwnMs = 0;
    StrikerSpell _striker;
};

// Recall Glaive (the Returning Glaive's, in Throw Glaive's place while a glaive is buried): the glaive back along the
// line from the Hero.
class spell_titan_rune_recall_glaive : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_recall_glaive);

    SpellCastResult Buried()
    {
        Player* player = GetCaster()->ToPlayer();
        return player && StateOf(player).GlaiveTarget ? SPELL_CAST_OK : SPELL_FAILED_DONT_REPORT;
    }

    void Recall()
    {
        if (Player* player = GetCaster()->ToPlayer())
            GlaiveRecall(player, 1.0f, player->GetPosition());
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_recall_glaive::Buried);
        AfterCast += SpellCastFn(spell_titan_rune_recall_glaive::Recall);
    }
};

// Anchored (the buried glaive, on its enemy): the glaive running out (or its enemy dying) tears it back.
class spell_titan_rune_anchored : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_anchored);

    void Gone(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (!player)
            return;
        State& state = StateOf(player);
        if (!state.GlaiveRecalling && state.GlaiveTarget == GetTarget()->GetGUID())
            GlaiveRecall(player, 1.0f, player->GetPosition());
    }

    void Register() override
    {
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_anchored::Gone, EFFECT_0, SPELL_AURA_DUMMY,
            AURA_EFFECT_HANDLE_REAL);
    }
};

// The Festering Host's minions' strikes (the ghoul's Claw, the Gargoyle's strike), to their Hero's rune.
class spell_titan_rune_host_minion : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_host_minion);

    void Hit()
    {
        Unit* minion = GetCaster();
        Player* player = minion ? minion->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        if (player && player != minion && GetHitUnit() && player->HasAura(SPELL_RUNE_FESTERING_HOST))
            HostMinion(player, GetHitUnit(), GetSpellInfo()->Id);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_host_minion::Hit);
    }
};

// Death Pact with the Festering Host: never a Husk (the ghoul is taken), unless with Death Pact (the option) a Husk
// stands: it is taken instead, healing 20% of maximum health.
class spell_titan_rune_death_pact : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_death_pact);

    // The minion the Pact takes: a Husk with the option, else the ghoul (an undead minion not a Husk).
    Unit* Chosen()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player)
            return nullptr;
        Unit* ghoul = nullptr;
        Unit* husk = nullptr;
        for (Unit* controlled : player->m_Controlled)
        {
            if (!controlled->IsAlive() || controlled->GetCreatureType() != CREATURE_TYPE_UNDEAD
                || !controlled->IsWithinDist(player, 100.0f, false))
                continue;
            if (IsHusk(controlled))
                husk = husk ? husk : controlled;
            else
                ghoul = ghoul ? ghoul : controlled;
        }
        if (husk && player->HasAura(SPELL_RUNE_FESTERING_HOST) && HasHostMarker(player, MOD_HOST_DEATH_PACT))
            return husk;
        return ghoul;
    }

    SpellCastResult CheckMinion()
    {
        return !GetCaster()->ToPlayer() || Chosen() ? SPELL_CAST_OK : SPELL_FAILED_NO_PET;
    }

    void Choose(std::list<WorldObject*>& targets)
    {
        Unit* chosen = Chosen();
        targets.clear();
        if (!chosen)
            return;
        targets.push_back(chosen);
        if (Player* player = GetCaster()->ToPlayer(); player && IsHusk(chosen))
            StateOf(player).HostPactHusk = true;
    }

    void Heal(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !StateOf(player).HostPactHusk)
            return;
        StateOf(player).HostPactHusk = false;
        SetEffectValue(int32(HOST_PACT_PCT));
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_death_pact::CheckMinion);
        OnObjectAreaTargetSelect += SpellObjectAreaTargetSelectFn(spell_titan_rune_death_pact::Choose, EFFECT_1,
            TARGET_UNIT_DEST_AREA_ALLY);
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_death_pact::Heal, EFFECT_2, SPELL_EFFECT_HEAL);
    }
};

// The striker runes on the Hero's damage: the Condemned's Wounds (their Physical damage to it; Rending Cuts on Rend),
// Ebon Plague (their Shadow), the Final Verdict's Sentence (their Holy), Rending Beat (Rend in the Tempo).
class titan_runes_striker_unit : public UnitScript
{
public:
    titan_runes_striker_unit() : UnitScript("titan_runes_striker_unit", true, { UNITHOOK_MODIFY_MELEE_DAMAGE,
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN, UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK }) { }

    static float More(Unit* target, Unit* attacker, SpellSchoolMask school, SpellInfo const* spellInfo)
    {
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (!player || !target || target == player)
            return 1.0f;
        float more = 1.0f;
        ObjectGuid me = player->GetGUID();
        if ((school & SPELL_SCHOOL_MASK_NORMAL) && player->HasAura(SPELL_RUNE_CONDEMNED))
            more *= WoundsMore(player, target);
        if ((school & SPELL_SCHOOL_MASK_SHADOW) && target->HasAura(SPELL_EBON_PLAGUE, me))
            more *= 1.0f + EBON_PLAGUE_PCT / 100.0f;
        if ((school & SPELL_SCHOOL_MASK_HOLY) && target->HasAura(SPELL_VERDICT_SENTENCE, me))
            more *= 1.0f + VERDICT_SENTENCE_PCT / 100.0f;
        if (spellInfo && spellInfo->GetFirstRankSpell()->Id == SPELL_REND)
        {
            if (HasTempoMarker(player, MOD_TEMPO_RENDING) && player->HasAura(SPELL_RUNE_CRIMSON_TEMPO)
                && InTempo(player))
                more *= RENDING_BEAT;
            if (HasCondemnedMarker(player, MOD_CONDEMNED_RENDING) && player->HasAura(SPELL_RUNE_CONDEMNED))
                more *= 1.0f + RENDING_CUTS * float(CondemnedWounds(player, target));
        }
        return more;
    }

    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        if (damage)
            damage = uint32(float(damage) * More(target, attacker, SPELL_SCHOOL_MASK_NORMAL, nullptr));
    }

    void ModifySpellDamageTaken(Unit* target, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        if (damage > 0 && spellInfo)
            damage = int32(float(damage) * More(target, attacker, spellInfo->GetSchoolMask(), nullptr));
    }

    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        if (damage && spellInfo)
            damage = uint32(float(damage) * More(target, attacker, spellInfo->GetSchoolMask(), spellInfo));
    }
};

// Lifebloom's bloom (cast by its ally on itself, the druid its original caster): Lifebound grows a Rejuvenation.
class spell_titan_rune_lifebloom_bloom : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_lifebloom_bloom);

    void Hit()
    {
        Player* player = GetOriginalCaster() ? GetOriginalCaster()->ToPlayer() : nullptr;
        uint8 grown = 0;
        if (player && GetHitUnit() && player->HasAura(SPELL_RUNE_EVERGROVE))
            GroveHeal(player, GetHitUnit(), SPELL_LIFEBLOOM_BLOOM, grown);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_lifebloom_bloom::Hit);
    }
};

// Iron Reckoning's bulwark: what it absorbs (from every side) feeds the impact; Immovable's impact as it ends.
class spell_titan_rune_iron_bulwark : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_iron_bulwark);

    void Absorbed(AuraEffect* /*aurEff*/, DamageInfo& /*dmgInfo*/, uint32& absorbAmount)
    {
        if (Player* player = GetTarget()->ToPlayer())
            StateOf(player).IronAbsorbed += float(absorbAmount);
    }

    void Gone(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        if (Player* player = GetTarget()->ToPlayer(); player && player->HasAura(SPELL_RUNE_IRON_RECKONING))
            BulwarkEnded(player);
    }

    void Register() override
    {
        AfterEffectAbsorb += AuraEffectAbsorbFn(spell_titan_rune_iron_bulwark::Absorbed, EFFECT_0);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_iron_bulwark::Gone, EFFECT_0,
            SPELL_AURA_SCHOOL_ABSORB, AURA_EFFECT_HANDLE_REAL);
    }
};

// Blizzard's damage (every rank's) with the Splintered Crown: the enemies it hit, for Hailstorm's Icicles.
class spell_titan_rune_blizzard_hit : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_blizzard_hit);

    void Hit()
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (player && GetHitUnit() && player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
            StateOf(player).BlizzardHit[GetHitUnit()->GetGUID()] = Now();
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_blizzard_hit::Hit);
    }
};

// Barkskin in Bear Form with Ursoc's Champion: Ursoc's Guard, and Barkskin back 30 sec sooner.
class spell_titan_rune_barkskin : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_barkskin);

    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !player->HasAura(SPELL_RUNE_URSOCS_CHAMPION) || !InBearForm(player))
            return;
        RaiseGuard(player);
        player->ModifySpellCooldown(SPELL_BARKSKIN, -BARKSKIN_SOONER_MS);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_barkskin::Cast);
    }
};

// Maul (every rank) with Ursoc's Champion: the impact in Ursoc's Guard; in Bear Form, Barkskin 3 sec sooner (its
// swing's share).
class spell_titan_rune_maul : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_maul);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !player->HasAura(SPELL_RUNE_URSOCS_CHAMPION))
            return;
        MaulRelease(player);
        UrsocSwing(player);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_maul::Hit);
    }
};

// The Rune of Ursoc's Champion's aura (91340): each main-hand swing of the Hero's (landed or not; Maul's is the
// Maul script's) brings Barkskin back sooner in Bear Form.
class spell_titan_rune_ursocs_champion : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_ursocs_champion);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        DamageInfo* damage = eventInfo.GetDamageInfo();
        if (player && eventInfo.GetActor() == player && (!damage || damage->GetAttackType() == BASE_ATTACK))
            UrsocSwing(player);
        return false;                               // done here; nothing else to proc
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_ursocs_champion::CheckProc);
    }
};

// The Rune of Echoing Thunder's aura (90770): an attack the Hero dodges, parries or blocks charges Thunder.
class spell_titan_rune_echoing_thunder : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_echoing_thunder);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        if (player && eventInfo.GetActionTarget() == player)
            ThunderAvoided(player, eventInfo.GetActor(), eventInfo.GetHitMask(), eventInfo.GetDamageInfo());
        return false;                               // charged here; nothing else to proc
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_echoing_thunder::CheckProc);
    }
};

// The Rune of Iron Reckoning's aura (93450): an attack the Hero blocks in the bulwark mends them.
class spell_titan_rune_iron_reckoning : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_iron_reckoning);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        if (player && eventInfo.GetActionTarget() == player
            && (eventInfo.GetHitMask() & (PROC_HIT_BLOCK | PROC_HIT_FULL_BLOCK)))
            IronBlocked(player);
        return false;                               // mended here; nothing else to proc
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_iron_reckoning::CheckProc);
    }
};

// Sabre Slash (the Duelist's Sinister Strike: its known rank's bonus) and Sinister Strike (every rank) with the
// Duelist: the rune's bonuses as it lands, then the rune's part.
class spell_titan_rune_sinister_strike : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_sinister_strike);

    void Bonus()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetHitDamage() <= 0)
            return;
        int32 damage = GetHitDamage();
        if (GetSpellInfo()->Id == SPELL_SABRE_SLASH)
            damage += SabreRankBonus(player);
        if (player->HasAura(SPELL_RUNE_DUELIST))
            damage = int32(damage * SabreBonus(player, target));
        SetHitDamage(damage);
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && GetHitDamage() > 0 && player->HasAura(SPELL_RUNE_DUELIST))
            SabreSlash(player, target, float(GetHitDamage()));
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_sinister_strike::Bonus);
        AfterHit += SpellHitFn(spell_titan_rune_sinister_strike::Hit);
    }
};

// Pistol Shot (the Duelist's action): the shot.
class spell_titan_rune_pistol_shot : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_pistol_shot);

    SpellCastResult Ready()
    {
        Player* player = GetCaster()->ToPlayer();
        return player && player->HasAura(SPELL_RUNE_DUELIST) && player->HasAura(SPELL_OPENING_SHOT)
            ? SPELL_CAST_OK : SPELL_FAILED_CASTER_AURASTATE;
    }

    void Fire(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        if (Unit* target = GetHitUnit(); player && target)
            FirePistol(player, target);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_pistol_shot::Ready);
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_pistol_shot::Fire, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Broadside (the Duelist's finishing move): the blasts, by the combo points it spends.
class spell_titan_rune_broadside : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_broadside);

    SpellCastResult Bound()
    {
        Player* player = GetCaster()->ToPlayer();
        return player && player->HasAura(SPELL_RUNE_DUELIST) ? SPELL_CAST_OK : SPELL_FAILED_DONT_REPORT;
    }

    void Fire(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target)
            return;
        if (uint8 points = player->GetComboPoints(target))
            FireBroadside(player, target, points);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_broadside::Bound);
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_broadside::Fire, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Fire Blast (every rank) and Ember's Wrath: in Cat Form with the rune (its own mana and cooldown; anyone else, in a
// form, refused as the client used to: the rule is gone from both copies of the spell so the client lets it be
// tried), then the ignition.
class spell_titan_rune_embers_fire_blast : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_embers_fire_blast);

    SpellCastResult Check()
    {
        return CatFormGate(GetCaster(), GetCaster()->HasAura(SPELL_RUNE_EMBERS_WRATH));
    }

    void Ignite()
    {
        Player* player = GetCaster()->ToPlayer();
        if (Unit* target = GetHitUnit(); player && target && player->HasAura(SPELL_RUNE_EMBERS_WRATH))
            CatFireBlast(player, target);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_embers_fire_blast::Check);
        AfterHit += SpellHitFn(spell_titan_rune_embers_fire_blast::Ignite);
    }
};

// Cat Form with Ember's Wrath or Whitefang bound: the Flame Cat or the Ice Cat, once the form has set its own look.
class spell_titan_rune_cat_form : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_cat_form);

    void Look(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        RefreshCatLook(GetTarget());
    }

    void Register() override
    {
        AfterEffectApply += AuraEffectApplyFn(spell_titan_rune_cat_form::Look, EFFECT_0, SPELL_AURA_MOD_SHAPESHIFT,
            AURA_EFFECT_HANDLE_REAL);
    }
};

// Flame Shock and Frost Shock (every rank): in Cat Form with their rune (Ember's Wrath, Whitefang; Flame Shock with
// Whitefang's Flamefang too, for its shatter), and the next Claw or Swipe empowered: Kindled, Frostbitten.
class spell_titan_rune_cat_shock : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_cat_shock);

    bool Fire() { return FirstRank(GetSpellInfo()) == SPELL_FLAME_SHOCK; }

    SpellCastResult Check()
    {
        Unit* caster = GetCaster();
        if (!Fire())
            return CatFormGate(caster, caster->HasAura(SPELL_RUNE_WHITEFANG));
        return CatFormGate(caster, caster->HasAura(SPELL_RUNE_EMBERS_WRATH)
            || CatOption(caster, SPELL_RUNE_WHITEFANG, SPELL_WHITEFANG_MODIFIER_FIRST, MOD_FLAMEFANG));
    }

    void Empower()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !GetHitUnit())
            return;
        if (Fire() && player->HasAura(SPELL_RUNE_EMBERS_WRATH))
            RenewFor(player, SPELL_KINDLED, EMPOWER_MS);
        else if (!Fire() && player->HasAura(SPELL_RUNE_WHITEFANG))
            RenewFor(player, SPELL_FROSTBITTEN, EMPOWER_MS);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_cat_shock::Check);
        AfterHit += SpellHitFn(spell_titan_rune_cat_shock::Empower);
    }
};

// Pyroblast, Frostbolt and Moonfire (every rank): in Cat Form only with the rune option that uses them there (Ember's
// Wrath's Phoenix Claws; Whitefang's Predator's Chill or Clawing Cold; Whitefang's Moonfrost). Pyroblast and
// Frostbolt lose their "not while shapeshifted" rule at load, Moonfire gains Cat Form among its forms (Moonkin's);
// out of Cat Form each is as ever.
class spell_titan_rune_cat_cast : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_cat_cast);

    SpellCastResult Check()
    {
        Unit* caster = GetCaster();
        switch (FirstRank(GetSpellInfo()))
        {
            case SPELL_PYROBLAST:
                return CatFormGate(caster,
                    CatOption(caster, SPELL_RUNE_EMBERS_WRATH, SPELL_EMBERS_MODIFIER_FIRST, MOD_PHOENIX_CLAWS));
            case SPELL_FROSTBOLT:
                return CatFormGate(caster,
                    CatOption(caster, SPELL_RUNE_WHITEFANG, SPELL_WHITEFANG_MODIFIER_FIRST, MOD_PREDATORS_CHILL)
                    || CatOption(caster, SPELL_RUNE_WHITEFANG, SPELL_WHITEFANG_MODIFIER_FIRST, MOD_CLAWING_COLD));
            case SPELL_MOONFIRE:
                // Its other forms are the core's to judge (Moonkin Form yes, the rest no).
                if (caster->GetShapeshiftForm() != FORM_CAT
                    || CatOption(caster, SPELL_RUNE_WHITEFANG, SPELL_WHITEFANG_MODIFIER_FIRST, MOD_MOONFROST_FANG))
                    return SPELL_CAST_OK;
                return SPELL_FAILED_NOT_SHAPESHIFT;
            default:
                return SPELL_CAST_OK;
        }
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_cat_cast::Check);
    }
};

// Earth Shock (every rank): in Bear or Dire Bear Form with Ursoc's Champion (anyone else, in a form, refused).
class spell_titan_rune_bear_shock : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_bear_shock);

    SpellCastResult Check()
    {
        return BearShockGate(GetCaster());
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_bear_shock::Check);
    }
};

// Icy Touch (every rank) and Whitefang: Frozen Prey on its victim (its Frost rune and Frost Fever as ever).
class spell_titan_rune_whitefang_icy_touch : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_whitefang_icy_touch);

    void Mark()
    {
        Player* player = GetCaster()->ToPlayer();
        if (Unit* target = GetHitUnit(); player && target && target->IsAlive() && player->HasAura(SPELL_RUNE_WHITEFANG))
            CatIcyTouch(player, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_whitefang_icy_touch::Mark);
    }
};

// Fire Blast's, Flame Shock's, Frost Shock's, Earth Shock's, Pyroblast's and Frostbolt's ranks (the player's): no
// "not while shapeshifted" rule at load; Moonfire's may be cast in Cat Form (the runes' scripts keep them for
// everyone but a Cat with the rune or its option, CatFormGate and spell_titan_rune_cat_cast, or a Bear with
// Ursoc's Champion, BearShockGate), as the client patch does (patch_spells.py, RUNE_FREED).
// The Duelist's Eviscerate with Opening Shot ready: its combo points counted as the cast starts, for the next
// Pistol Shot (DuelistEviscerate).
class titan_runes_duelist_finisher : public PlayerScript
{
public:
    titan_runes_duelist_finisher() : PlayerScript("titan_runes_duelist_finisher", { PLAYERHOOK_ON_SPELL_CAST }) { }

    void OnPlayerSpellCast(Player* player, Spell* spell, bool /*skipCheck*/) override
    {
        if (spell->IsTriggered() || spell->GetSpellInfo()->GetFirstRankSpell()->Id != SPELL_EVISCERATE
            || !player->HasAura(SPELL_RUNE_DUELIST) || !player->HasAura(SPELL_OPENING_SHOT))
            return;
        if (uint8 points = player->GetComboPoints())
            DuelistEviscerate(player, points);
    }
};

class titan_runes_load : public GlobalScript
{
public:
    titan_runes_load() : GlobalScript("titan_runes_load", { GLOBALHOOK_ON_LOAD_SPELL_CUSTOM_ATTR }) { }

    void OnLoadSpellCustomAttr(SpellInfo* spellInfo) override
    {
        static constexpr std::array<uint32, 65> FREED = { 2136, 2137, 2138, 8412, 8413, 10197, 10199, 27078, 27079,
            42872, 42873,                                                               // Fire Blast
            8050, 8052, 8053, 10447, 10448, 29228, 25457, 49232, 49233,                 // Flame Shock
            8056, 8058, 10472, 10473, 25464, 49235, 49236,                              // Frost Shock
            8042, 8044, 8045, 8046, 10412, 10413, 10414, 25454, 49230, 49231,               // Earth Shock
            11366, 12505, 12522, 12523, 12524, 12525, 12526, 18809, 27132, 33938, 42890, 42891,     // Pyroblast
            116, 205, 837, 7322, 8406, 8407, 8408, 10179, 10180, 10181, 25304, 27071, 27072, 38697, 42841,
            42842 };                                                                    // Frostbolt
        static constexpr std::array<uint32, 14> MOONFIRE = { 8921, 8924, 8925, 8926, 8927, 8928, 8929, 9833, 9834,
            9835, 26987, 26988, 48462, 48463 };
        if (std::find(FREED.begin(), FREED.end(), spellInfo->Id) != FREED.end())
            spellInfo->Attributes &= ~SPELL_ATTR0_NOT_SHAPESHIFTED;
        // Moonfire keeps its rule for the other forms: Cat Form joins Moonkin Form among those it may be cast in.
        if (std::find(MOONFIRE.begin(), MOONFIRE.end(), spellInfo->Id) != MOONFIRE.end())
            spellInfo->Stances |= 1 << (FORM_CAT - 1);
    }
};

// Rake, Mangle (Cat), Shred and Claw (every rank): Whitefang's shatter (Shred, Mangle), Ember's Wrath's Blazing Rake
// (Rake), Flamebound's Energy back (Rake, Mangle) and the shocks' empowered Claw.
class spell_titan_rune_cat_strike : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_cat_strike);

    void Refund()
    {
        Player* player = GetCaster()->ToPlayer();
        uint32 first = FirstRank(GetSpellInfo());
        if (player && first == SPELL_SHRED && player->HasAura(SPELL_FLAMEBOUND_DISCOUNT))
        {
            player->RemoveAurasDueToSpell(SPELL_FLAMEBOUND_DISCOUNT);
            player->ModifyPower(POWER_ENERGY, EMBER_REFUND);
        }
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetHitDamage() <= 0)
            return;
        uint32 first = FirstRank(GetSpellInfo());
        if (first == SPELL_CLAW)
        {
            if (player->HasAura(SPELL_KINDLED))
                EmpoweredClaw(player, target, float(GetHitDamage()), true);
            else if (player->HasAura(SPELL_FROSTBITTEN))
                EmpoweredClaw(player, target, float(GetHitDamage()), false);
        }
        if ((first == SPELL_SHRED || first == SPELL_MANGLE_CAT) && player->HasAura(SPELL_RUNE_WHITEFANG))
            Shatter(player, target);
        if ((first == SPELL_SHRED || first == SPELL_RAKE) && player->HasAura(SPELL_RUNE_EMBERS_WRATH))
            EmberClawHit(player, target, first);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_cat_strike::Refund);
        AfterHit += SpellHitFn(spell_titan_rune_cat_strike::Hit);
    }
};

// Ferocious Bite (every rank): Whitefang's Cold Blood, Ember's Wrath's Molten Bite.
class spell_titan_rune_ferocious_bite : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_ferocious_bite);

    void Bonus()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetHitDamage() <= 0)
            return;
        if (player->HasAura(SPELL_RUNE_WHITEFANG))
            if (uint8 points = player->GetComboPoints(target))
                FangBite(player, target, points);
        if (player->HasAura(SPELL_RUNE_EMBERS_WRATH))
            if (uint8 points = player->GetComboPoints(target))
                EmberBite(player, target, points);
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_ferocious_bite::Bonus);
    }
};

// Swipe (Cat): the shocks' empowered Swipe (Frost Shock's only with Whitefang's Glacial Burst); Ember's Wrath's
// Cinder Swipe (the wound spreads).
class spell_titan_rune_cat_swipe : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_cat_swipe);

    void Spread()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player)
            return;
        if (player->HasAura(SPELL_KINDLED))
            EmpoweredSwipe(player, true);
        else if (player->HasAura(SPELL_FROSTBITTEN) && player->HasAura(SPELL_RUNE_WHITEFANG)
            && HasWhitefangMarker(player, MOD_GLACIAL_BURST))
            EmpoweredSwipe(player, false);
        if (player->HasAura(SPELL_RUNE_EMBERS_WRATH) && HasEmbersMarker(player, MOD_WILDFIRE_SWIPE))
            CinderSwipe(player);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_cat_swipe::Spread);
    }
};

// Stormstrike with the Stormreaver: its target Stormstruck (Stormstruck), its hits counted from nothing.
class spell_titan_rune_stormstrike : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_stormstrike);

    void Begin()
    {
        if (Player* player = GetCaster()->ToPlayer(); player && player->HasAura(SPELL_RUNE_STORMREAVER))
            StateOf(player).LastStormstrike = 0.0f;
    }

    void Storm()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetExplTargetUnit();
        if (player && player->HasAura(SPELL_RUNE_STORMREAVER))
            Stormstruck(player, target && player->IsValidAttackTarget(target) ? std::vector<Unit*>{ target }
                : std::vector<Unit*>{});
    }

    void Register() override
    {
        BeforeCast += SpellCastFn(spell_titan_rune_stormstrike::Begin);
        AfterCast += SpellCastFn(spell_titan_rune_stormstrike::Storm);
    }
};

// Stormstrike's hits (main hand and off hand) with the Stormreaver: Eye of the Tempest's 60% more on a lone enemy;
// the Stormstrike's damage, for Echoing Strike and Cinder Echo.
class spell_titan_rune_stormstrike_hit : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_stormstrike_hit);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetHitDamage() <= 0 || !player->HasAura(SPELL_RUNE_STORMREAVER))
            return;
        float damage = float(GetHitDamage());
        if (HasStormreaverMarker(player, MOD_EYE_OF_THE_TEMPEST) && Lone(player, target))
        {
            damage *= EYE_OF_THE_TEMPEST;
            SetHitDamage(int32(damage));
        }
        StateOf(player).LastStormstrike += damage;
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_stormstrike_hit::Hit);
    }
};

// Lava Lash with the Stormreaver: Eruption, its options (LavaLashed).
class spell_titan_rune_lava_lash : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_lava_lash);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_STORMREAVER) && player->IsValidAttackTarget(target))
            LavaLashed(player, { target }, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_lava_lash::Hit);
    }
};

// Thunderbomb (Stormstrike's place): thrown at its target (ThrowThunderbomb).
class spell_titan_rune_thunderbomb : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_thunderbomb);

    void Throw(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_STORMREAVER))
            ThrowThunderbomb(player, target);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_thunderbomb::Throw, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Scarlet Benediction's replacements: Verdant Embrace (Binding Heal's or Divine Favor's place), Reversion (Renew's),
// Dream Breath (Prayer of Healing's) and Spiritbloom (Greater Heal's or Holy Light's): their dummy effect, what the
// rune does with them.
class spell_titan_rune_scarlet_ability : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_scarlet_ability);

    void Cast(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_SCARLET_BENEDICTION) || !player->IsFriendlyTo(target))
            return;
        switch (GetSpellInfo()->Id)
        {
            case SPELL_VERDANT_EMBRACE: VerdantEmbrace(player, target); break;
            case SPELL_REVERSION: Reversion(player, target); break;
            case SPELL_DREAM_BREATH: DreamBreath(player); break;
            case SPELL_SPIRITBLOOM: Spiritbloom(player, target); break;
            default: break;
        }
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_scarlet_ability::Cast, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Reversion's heal over time: each tick on an ally below half health heals once more.
class spell_titan_rune_reversion_hot : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_reversion_hot);

    void Tick(AuraEffect const* aurEff)
    {
        Unit* caster = GetCaster();
        Unit* target = GetTarget();
        if (!caster || !target || !target->HealthBelowPct(int32(REVERSION_LOW_PCT)))
            return;
        int32 amount = std::max<int32>(1, aurEff->GetAmount());
        caster->CastCustomSpell(target, SPELL_REVERSION_SURGE, &amount, nullptr, nullptr, true);
    }

    void Register() override
    {
        OnEffectPeriodic += AuraEffectPeriodicFn(spell_titan_rune_reversion_hot::Tick, EFFECT_0,
            SPELL_AURA_PERIODIC_HEAL);
    }
};

// Magma Breaker (Lava Lash's place): the cone before the Hero (MagmaBreaker).
class spell_titan_rune_magma_breaker : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_magma_breaker);

    void Break(SpellEffIndex /*effIndex*/)
    {
        if (Player* player = GetCaster()->ToPlayer(); player && player->HasAura(SPELL_RUNE_STORMREAVER))
            MagmaBreaker(player);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_magma_breaker::Break, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Ball Lightning (Lightning Bolt's place): its charges as it is cast, its orb loosed (LoosenBall).
class spell_titan_rune_ball_lightning : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_ball_lightning);

    SpellCastResult Watch()
    {
        if (Player* player = GetCaster()->ToPlayer(); player && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            ConduitWatch(player);
        return SPELL_CAST_OK;
    }

    void Loose(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            LoosenBall(player, target);
    }

    void Charge()
    {
        if (Player* player = GetCaster()->ToPlayer(); player && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            ConduitCast(player, GetSpell(), BALL_CHARGES);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_ball_lightning::Watch);
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_ball_lightning::Loose, EFFECT_0, SPELL_EFFECT_DUMMY);
        AfterCast += SpellCastFn(spell_titan_rune_ball_lightning::Charge);
    }
};

// Storm Lance (Earth Shock's place): the lance and the release in it (Fulminate).
class spell_titan_rune_storm_lance : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_storm_lance);

    void Lance(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            Fulminate(player, target, true);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_storm_lance::Lance, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Seed of Corruption's detonation (every rank) with the Hungering Rift, the Hero's own: their Corruption on every
// enemy it strikes that lacks it, and, once every hit is in, a Rift on the seeded enemy (RiftSeed).
class spell_titan_rune_seed_detonation : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_seed_detonation);

    void Hit()
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_HUNGERING_RIFT) || !player->IsValidAttackTarget(target))
            return;
        SeedCorruption(player, target);
        if (target != GetExplTargetUnit())
            return;
        ObjectGuid seeded = target->GetGUID();
        player->m_Events.AddEventAtOffset([player, seeded]()
        {
            RiftSeed(player, seeded);
        }, Milliseconds(1));
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_seed_detonation::Hit);
    }
};

// The Stormreaver's aura: a melee ability's hit (not the rune's own) discharges Lightning Shield at its target.
class spell_titan_rune_stormreaver : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_stormreaver);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        SpellInfo const* spell = eventInfo.GetSpellInfo();
        Unit* struck = eventInfo.GetActionTarget();
        if (!player || !spell || !struck || struck == player || spell->DmgClass != SPELL_DAMAGE_CLASS_MELEE
            || (spell->Id >= SPELL_BROADSIDE && spell->Id <= SPELL_STORMREAVER_MODIFIER_FIRST + 9))
            return false;
        StormDischarge(player, struck);
        return false;
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_stormreaver::CheckProc);
    }
};

// Eviscerate (every rank) with the Spectral Blade: its phantom.
class spell_titan_rune_eviscerate : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_eviscerate);

    void Phantom()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_SPECTRAL_BLADE))
            QueuePhantom(player, target, float(GetHitDamage()));
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_eviscerate::Phantom);
    }
};

// Backstab (every rank; the script still on Sinister Strike and Hemorrhage, which no longer mark) with the
// Spectral Blade: its hit marks the target for 6 sec, for the phantom.
class spell_titan_rune_marked_strike : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_marked_strike);

    void Mark()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && target->IsAlive() && GetHitDamage() > 0
            && GetSpellInfo()->GetFirstRankSpell()->Id == SPELL_BACKSTAB && player->HasAura(SPELL_RUNE_SPECTRAL_BLADE))
            Lasting(player, target, SPELL_MARKED_FOR_MURDER, BACKSTAB_MARK_MS);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_marked_strike::Mark);
    }
};

// Bestial Wrath with the Wild Hunt: Kill Command at most 5 sec away, and a beast a second while it lasts.
class spell_titan_rune_bestial_wrath : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_bestial_wrath);

    void Hunt()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && player->HasAura(SPELL_RUNE_WILD_HUNT))
            BestialWrath(player);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_bestial_wrath::Hunt);
    }
};

// Kill Command with the Wild Hunt: a Spectral Beast.
class spell_titan_rune_kill_command : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_kill_command);

    void Hunt()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && player->HasAura(SPELL_RUNE_WILD_HUNT))
            KillCommand(player);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_kill_command::Hunt);
    }
};

// The Wild Hunt's Spectral Beast (910123): the Hero's pet's look, ghostly, no threat; for 10 sec (Kill Command's,
// Multi-Shot's) or 4 (Bestial Wrath's) it chases its prey and bites every 1.5 sec for 11% of the Hero's ranged
// attack power, tearing up to 2 other enemies within 5 yards for 90% as much (Alpha Predator 25% more; Pack
// Ravager: 3 for 80%; Ghostfang: a refreshing bleed of a tenth of each a second). Its prey dead, it hunts on: the
// Hero's target, else the nearest enemy. As it fades: Final Pounce (a bite at 150%), Frenzied Farewell (4 quick
// bites at 40%), Parting Howl (Multi-Shot 1 sec sooner), Marked Finale or Healing Companion.
struct npc_titan_rune_spectral_beast : public ScriptedAI
{
    npc_titan_rune_spectral_beast(Creature* creature) : ScriptedAI(creature) { }

    void IsSummonedBy(WorldObject* summoner) override
    {
        Player* owner = summoner ? summoner->ToPlayer() : nullptr;
        Pet* pet = owner ? owner->GetPet() : nullptr;
        if (!owner || !pet)
            return;
        _owner = owner->GetGUID();
        me->SetDisplayId(pet->GetDisplayId());
        me->SetNativeDisplayId(pet->GetDisplayId());
        me->SetObjectScale(pet->GetObjectScale());
        me->AddAura(SPELL_SPECTRAL_BEAST, me);
        me->SetReactState(REACT_PASSIVE);
        _bite = std::max(1.0f, owner->GetTotalAttackPowerValue(RANGED_ATTACK) * BITE_RAP
            * SchoolBonus(owner, SPELL_SCHOOL_MASK_NORMAL));
        scheduler.Schedule(300ms, [this](TaskContext bite)
        {
            Hunt();
            bite.Repeat(Milliseconds(BITE_MS));
        });
    }

    // Its lifetime (Unleash): the farewell just before it ends.
    void SetData(uint32 /*id*/, uint32 ms) override
    {
        scheduler.Schedule(Milliseconds(ms - FAREWELL_BITES * FAREWELL_SPACING_MS - 200), [this](TaskContext)
        {
            Farewell();
        });
    }

    // Its prey (Unleash, Storm Hunt): the first is the one Fixed Prey bites harder.
    void SetGUID(ObjectGuid const& guid, int32 /*id*/) override
    {
        if (!_first)
            _first = guid;
        _prey = guid;
    }

    void AttackStart(Unit* /*who*/) override { }

    void UpdateAI(uint32 diff) override
    {
        scheduler.Update(diff);
    }

private:
    Player* Owner() const
    {
        return ObjectAccessor::GetPlayer(*me, _owner);
    }

    // Its prey, else (dead or gone) the Hero's target, else the nearest enemy.
    Unit* Prey(Player* hero)
    {
        auto fits = [&](Unit* unit) { return Valid(hero, unit) && me->IsWithinDistInMap(unit, BEAST_RANGE); };
        if (Unit* prey = _prey ? ObjectAccessor::GetUnit(*me, _prey) : nullptr; fits(prey))
            return prey;
        Unit* next = hero->GetSelectedUnit();
        if (!fits(next))
        {
            std::vector<Unit*> enemies = EnemiesAround(hero, me, BEAST_RANGE / 2.0f);
            next = enemies.empty() ? nullptr : enemies.front();
        }
        if (next)
            _prey = next->GetGUID();
        return next;
    }

    // A strike of the beast's own (its amount set).
    void Smite(Unit* prey, uint32 spellId, float amount)
    {
        int32 damage = std::max<int32>(1, int32(amount));
        me->CastCustomSpell(prey, spellId, &damage, nullptr, nullptr, true);
    }

    // The tear: up to 2 other enemies within 5 yards of the prey for 90% (Pack Ravager: 3 for 80%), each bleeding
    // with Ghostfang.
    void Tear(Player* hero, Unit* prey, float amount, uint32 spellId)
    {
        bool ravager = HasHuntMarker(hero, MOD_PACK_RAVAGER);
        std::size_t most = ravager ? PACK_RAVAGER_TARGETS : RAVAGER_TARGETS, count = 0;
        float torn = amount * (ravager ? PACK_RAVAGER_SHARE : RAVAGER_SHARE);
        bool ghostfang = HasHuntMarker(hero, MOD_GHOSTFANG);
        for (Unit* enemy : EnemiesAround(hero, prey, RAVAGER_RADIUS))
            if (enemy != prey && count++ < most)
            {
                Smite(enemy, spellId, torn);
                if (ghostfang)
                {
                    int32 tick = std::max<int32>(1, int32(torn * GHOSTFANG_SHARE));
                    Lasting(hero, enemy, SPELL_GHOSTFANG, GHOSTFANG_MS, &tick);
                }
            }
    }

    // A bite of share (a farewell's), and its tear. The marked target 15% more (Marked Alpha 50%), Arcane Shot's
    // charge, Storm Hunt's Nature and Frostfang on the prey only.
    void Bite(Player* hero, Unit* prey, float share, uint32 spellId = SPELL_SPECTRAL_BITE)
    {
        float amount = _bite * share * (HasHuntMarker(hero, MOD_ALPHA_PREDATOR) ? ALPHA_PREDATOR : 1.0f)
            * (HasHuntMarker(hero, MOD_FIXED_PREY) && prey->GetGUID() == _first ? FIXED_PREY : 1.0f);
        float bitten = amount * HuntCharge(hero, prey);
        if (prey->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, hero->GetGUID()))
            bitten *= HasHuntMarker(hero, MOD_MARKED_ALPHA) ? MARKED_ALPHA : HUNT_MARK;
        me->SetFacingToObject(prey);
        me->HandleEmoteCommand(EMOTE_ONESHOT_ATTACK1H);
        Smite(prey, spellId, bitten);
        if (float nature = HuntStormCharge(hero); nature > 0.0f)
            Smite(prey, SPELL_STORM_HUNT, nature);
        if (HasHuntMarker(hero, MOD_FROSTFANG) && prey->HasAura(SPELL_FROST_FEVER, hero->GetGUID()))
            Smite(prey, SPELL_FROSTFANG, hero->GetTotalAttackPowerValue(RANGED_ATTACK) * FROSTFANG_RAP
                * SchoolBonus(hero, SPELL_SCHOOL_MASK_FROST));
        if (HasHuntMarker(hero, MOD_GHOSTFANG))
        {
            int32 tick = std::max<int32>(1, int32(bitten * GHOSTFANG_SHARE));
            Lasting(hero, prey, SPELL_GHOSTFANG, GHOSTFANG_MS, &tick);
        }
        Tear(hero, prey, amount, spellId);
    }

    void Hunt()
    {
        Player* hero = Owner();
        Unit* prey = hero ? Prey(hero) : nullptr;
        if (!prey)
        {
            me->DespawnOrUnsummon();
            return;
        }
        if (_chasing != prey->GetGUID())
        {
            _chasing = prey->GetGUID();
            me->SetTarget(_chasing);
            me->GetMotionMaster()->MoveChase(prey);
        }
        if (me->IsWithinMeleeRange(prey))
            Bite(hero, prey, 1.0f);
    }

    void Farewell()
    {
        Player* hero = Owner();
        if (!hero)
            return;
        if (HasHuntMarker(hero, MOD_PARTING_HOWL))
        {
            for (uint32 id = SPELL_MULTI_SHOT; id; id = sSpellMgr->GetNextSpellInChain(id))
                if (hero->HasSpell(id))
                    hero->ModifySpellCooldown(id, -PARTING_MULTI_MS);
            return;
        }
        Unit* prey = Prey(hero);
        float rap = hero->GetTotalAttackPowerValue(RANGED_ATTACK) * SchoolBonus(hero, SPELL_SCHOOL_MASK_NORMAL);
        if (HasHuntMarker(hero, MOD_MARKED_FINALE))
        {
            Unit* marked = prey && prey->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, hero->GetGUID()) ? prey
                : hero->GetSelectedUnit();
            if (!Valid(hero, marked) || !marked->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, hero->GetGUID())
                || !me->IsWithinDistInMap(marked, BEAST_RANGE))
                return;
            float pounce = rap * MARKED_FINALE_RAP;
            me->SetFacingToObject(marked);
            Smite(marked, SPELL_FINAL_POUNCE, pounce);
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(hero, marked, RAVAGER_RADIUS))
                if (enemy != marked && count++ < RAVAGER_TARGETS)
                    Smite(enemy, SPELL_FINAL_POUNCE, pounce * MARKED_FINALE_SHARE);
            return;
        }
        if (HasHuntMarker(hero, MOD_HEALING_COMPANION))
        {
            Pet* pet = hero->GetPet();
            if (!pet || !pet->IsAlive() || !pet->GetAuraOfRankedSpell(SPELL_MEND_PET, hero->GetGUID()))
                return;
            int32 heal = std::max<int32>(1, int32(pet->CountPctFromMaxHealth(int32(COMPANION_HEAL_PCT))));
            hero->CastCustomSpell(pet, SPELL_HEALING_COMPANION, &heal, nullptr, nullptr, true);
            if (prey)
            {
                Smite(prey, SPELL_SPECTRAL_BITE, rap * COMPANION_RAP);
                Tear(hero, prey, rap * COMPANION_RAP, SPELL_SPECTRAL_BITE);
            }
            return;
        }
        if (!prey)
            return;
        if (HasHuntMarker(hero, MOD_FINAL_POUNCE))
            Bite(hero, prey, POUNCE, SPELL_FINAL_POUNCE);
        else if (HasHuntMarker(hero, MOD_FRENZIED_FAREWELL))
            for (uint32 i = 0; i < FAREWELL_BITES; ++i)
                scheduler.Schedule(Milliseconds(i * FAREWELL_SPACING_MS), [this](TaskContext)
                {
                    Player* owner = Owner();
                    if (Unit* at = owner ? Prey(owner) : nullptr)
                        Bite(owner, at, FAREWELL_SHARE);
                });
    }

    ObjectGuid _owner, _prey, _first, _chasing;
    float _bite = 1.0f;
};

void AddSC_runes()
{
    RegisterSpellScript(spell_titan_rune_fel_commandment);
    RegisterSpellScript(spell_titan_rune_throw_glaive);
    RegisterSpellScript(spell_titan_rune_consecration);
    RegisterSpellScript(spell_titan_rune_sanctified_paragon);
    RegisterSpellScript(spell_titan_rune_stormbound_conduit);
    RegisterSpellScript(spell_titan_rune_lightning_shield);
    RegisterSpellScript(spell_titan_rune_thunder_clap);
    RegisterSpellScript(spell_titan_rune_chain_heal);
    RegisterSpellScript(spell_titan_rune_soothing_mist_cast);
    RegisterSpellScript(spell_titan_rune_soothing_mist);
    RegisterSpellScript(spell_titan_rune_mist_technique);
    RegisterSpellScript(spell_titan_rune_grave_strike);
    RegisterSpellScript(spell_titan_rune_dot);
    RegisterSpellScript(spell_titan_rune_wake_cut);
    RegisterSpellScript(spell_titan_rune_unbroken_onslaught);
    RegisterSpellScript(spell_titan_rune_dawn_vow);
    RegisterSpellScript(spell_titan_rune_judgement);
    RegisterSpellScript(spell_titan_rune_dawn_echo);
    RegisterSpellScript(spell_titan_rune_mind_flay);
    RegisterSpellScript(spell_titan_rune_mind_blast);
    RegisterSpellScript(spell_titan_rune_shattered_sun);
    RegisterSpellScript(spell_titan_rune_trueshot);
    RegisterSpellScript(spell_titan_rune_trueshot_shot);
    RegisterSpellScript(spell_titan_rune_stormstrike_hit);
    RegisterSpellScript(spell_titan_rune_thunderbomb);
    RegisterSpellScript(spell_titan_rune_scarlet_ability);
    RegisterSpellScript(spell_titan_rune_reversion_hot);
    RegisterSpellScript(spell_titan_rune_magma_breaker);
    RegisterSpellScript(spell_titan_rune_ball_lightning);
    RegisterSpellScript(spell_titan_rune_storm_lance);
    RegisterSpellScript(spell_titan_rune_seed_detonation);
    RegisterSpellScript(spell_titan_rune_lifebloom_bloom);
    RegisterSpellScript(spell_titan_rune_iron_bulwark);
    RegisterSpellScript(spell_titan_rune_recall_glaive);
    RegisterSpellScript(spell_titan_rune_anchored);
    RegisterSpellScript(spell_titan_rune_host_minion);
    RegisterSpellScript(spell_titan_rune_death_pact);
    new titan_runes_striker_unit();
    RegisterCreatureAI(npc_titan_rune_hollow_echo);
    RegisterCreatureAI(npc_titan_rune_phantom_assassin);
    RegisterCreatureAI(npc_titan_rune_felguard);
    RegisterCreatureAI(npc_titan_rune_fel_imp);
    RegisterSpellScript(spell_titan_rune_eviscerate);
    RegisterSpellScript(spell_titan_rune_marked_strike);
    RegisterSpellScript(spell_titan_rune_kill_command);
    RegisterSpellScript(spell_titan_rune_bestial_wrath);
    RegisterSpellScript(spell_titan_rune_arcane_blast);
    RegisterSpellScript(spell_titan_rune_arcane_explosion);
    RegisterSpellScript(spell_titan_rune_arcane_missiles);
    RegisterSpellScript(spell_titan_rune_arcane_missiles_channel);
    RegisterSpellScript(spell_titan_rune_arcane_missile);
    RegisterSpellScript(spell_titan_rune_frostbolt_icicle);
    RegisterSpellScript(spell_titan_rune_pyroblast_ember);
    RegisterSpellScript(spell_titan_rune_fire_blast_phoenix);
    RegisterSpellScript(spell_titan_rune_arcane_barrage);
    RegisterSpellScript(spell_titan_rune_prayer_of_mending);
    RegisterSpellScript(spell_titan_rune_guiding_heal);
    RegisterSpellScript(spell_titan_rune_starfire);
    RegisterSpellScript(spell_titan_rune_wrath);
    RegisterSpellScript(spell_titan_rune_extended_hit);
    RegisterSpellScript(spell_titan_rune_blizzard_hit);
    RegisterSpellScript(spell_titan_rune_barkskin);
    RegisterSpellScript(spell_titan_rune_maul);
    RegisterSpellScript(spell_titan_rune_ursocs_champion);
    RegisterSpellScript(spell_titan_rune_echoing_thunder);
    RegisterSpellScript(spell_titan_rune_iron_reckoning);
    new titan_runes_taken();
    RegisterSpellScript(spell_titan_rune_sinister_strike);
    RegisterSpellScript(spell_titan_rune_pistol_shot);
    RegisterSpellScript(spell_titan_rune_broadside);
    RegisterSpellScript(spell_titan_rune_stormstrike);
    RegisterSpellScript(spell_titan_rune_lava_lash);
    RegisterSpellScript(spell_titan_rune_stormreaver);
    RegisterSpellScript(spell_titan_rune_embers_fire_blast);
    RegisterSpellScript(spell_titan_rune_whitefang_icy_touch);
    RegisterSpellScript(spell_titan_rune_cat_shock);
    RegisterSpellScript(spell_titan_rune_cat_cast);
    RegisterSpellScript(spell_titan_rune_bear_shock);
    new titan_runes_load();
    new titan_runes_duelist_finisher();
    RegisterSpellScript(spell_titan_rune_cat_strike);
    RegisterSpellScript(spell_titan_rune_ferocious_bite);
    RegisterSpellScript(spell_titan_rune_cat_swipe);
    RegisterSpellScript(spell_titan_rune_cat_form);
    RegisterCreatureAI(npc_titan_rune_spectral_beast);
    RegisterCreatureAI(npc_titan_rune_flier);
    new titan_runes_player();
    new titan_runes_unit();
}
