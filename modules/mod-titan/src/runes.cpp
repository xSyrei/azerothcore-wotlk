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
    constexpr uint8 RUNE_SWORN_AEGIS = 60;          // the rune rework's new runes, each its own doc
    constexpr uint8 RUNE_ASHEN_PYRE = 61;
    constexpr uint8 RUNE_SILVER_AEGIS = 62;
    constexpr uint8 RUNE_SOUL_RELIQUARY = 64;
    constexpr uint8 RUNE_THOUSAND_WHISPERS = 65;
    constexpr uint8 RUNE_SERAPHIC_FORM = 66;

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
        SPELL_GALVANIZE                 = 93248,    // a stack a charge over 3: 2% more Nature damage each
        SPELL_THUNDERSTORM_SLOW         = 93249,
        SPELL_MAELSTROM_WEAPON          = 53817,

        SPELL_RUNE_ECHOING_THUNDER      = 90770,
        SPELL_THUNDERFIELD_MARCH        = 90772,    // the charge: a small storm about the Hero
        SPELL_THUNDER_ECHO              = 90774,
        SPELL_THUNDER_ECHO_BURST        = 90775,    // a burst about the Shield Slam target, its look
        SPELL_SHELTERING_REVERBERATION  = 90776,
        SPELL_DEAFENING_IMPACT          = 90777,
        SPELL_THUNDER_MODIFIER_FIRST    = 93200,    // + slot * 5 + choice (90780-90788 retired)
        SPELL_THUNDERFIELD              = 93215,    // the field laid on the ground (its look)
        SPELL_THUNDER_BURST             = 93216,    // Earth Shock in the field
        SPELL_STORMHEART                = 93217,
        SPELL_FLAME_ECHO                = 93218,    // its tick 93219
        SPELL_FLAME_ECHO_TICK           = 93219,
        SPELL_FROST_ECHO                = 93220,
        SPELL_FROST_ECHO_SLOW           = 93221,
        SPELL_TIDAL_SHIELD              = 93222,

        SPELL_RUNE_WELLSPRING           = 90790,
        SPELL_WELLSPRING_HEAL           = 90792,    // the additional jump
        SPELL_TIDAL_SHELTER             = 90793,
        SPELL_RENEWING_CURRENT          = 90794,
        SPELL_WELLSPRING_JUMP           = 90795,    // the jump's bolt, its look
        SPELL_WELLSPRING_MODIFIER_FIRST = 93175,    // + slot * 5 + choice (90800-90808 retired)
        SPELL_WELLSPRING_MARK           = 93190,    // the Wellspring on the Hero's Earth Shield bearer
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
        SPELL_FROSTFIRE_DAWN            = 93292,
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
        SPELL_SHATTERING_LANCE          = 93269,    // the next Fireball's cast 15% quicker
        SPELL_ICY_SHELTER               = 93270,
        SPELL_SOLAR_ANCHOR              = 93271,    // the anchored shards' ground
        SPELL_ICE_BARRIER               = 11426,    // first rank

        SPELL_RUNE_SPECTRAL_BLADE       = 90980,
        SPELL_PHANTOM_STRIKE            = 90981,    // cannot crit
        SPELL_OPEN_WOUND                = 90983,
        SPELL_OPEN_WOUND_TICK           = 90984,
        SPELL_VANISHING_ACT             = 90985,
        SPELL_MARKED_FOR_MURDER         = 90986,
        SPELL_PHANTOM_RUSH              = 90987,    // Energy regenerating twice as fast, 4 sec
        SPELL_PHANTOM_FORM              = 90988,    // on the phantom: Shadow Dance's wisps, a shadow at its feet
        SPELL_PHANTOM_VANISH            = 90989,    // the phantom arriving and leaving: Vanish's puff
        // 91120-91128: its first 9 markers, retired (the Extended Options' block, below)

        SPELL_RUNE_WILD_HUNT            = 91130,
        SPELL_SPECTRAL_BEAST            = 91131,    // on the beast: its look, no threat
        SPELL_SPECTRAL_BITE             = 91132,
        SPELL_GHOSTFANG                 = 91133,
        SPELL_GHOSTFANG_TICK            = 91134,
        SPELL_PARTING_HOWL              = 91135,    // on the Hero's pet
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
        SPELL_MIND_UNBOUND              = 91205,    // Insight 4 or more: its look
        SPELL_MENTAL_RESERVES           = 91206,
        SPELL_UNBOUND_MISSILE           = 91207,    // Unbound Mind: an Arcane Missile without its channel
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
        SPELL_STEADY_ORBIT              = 91327,    // the next Wrath or Starfire instant
        SPELL_LUNAR_DOMINANCE           = 91328,    // the next Starfire 20% faster and cheaper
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
        SPELL_FROZEN_ECLIPSE            = 91616,    // the next Lunar Collision 25% more
        SPELL_INSECT_RENEWAL            = 91617,    // the next Wrath 15% faster
        SPELL_ASTRAL_WARD               = 91618,    // the absorb
        SPELL_PHOENIX_MODIFIER_FIRST    = 91620,
        SPELL_PHOENIX_BURN              = 91635,    // its tick 91636
        SPELL_PHOENIX_BURN_TICK         = 91636,
        SPELL_PHOENIX_ERUPTION          = 91637,    // crossing the Hero's Flame Shock target
        SPELL_FLAMEKEEPER               = 91638,
        SPELL_BLAZING_PATH              = 91639,
        SPELL_HOT_PURSUIT               = 91640,    // the next phoenix's host hit 25% more
        SPELL_EMBERGUARD                = 91641,    // the absorb
        SPELL_HORIZON_MODIFIER_FIRST    = 91645,
        SPELL_ORB_LAUNCH                = 91660,    // the Orb's hit as it is set loose
        SPELL_ORB_PULSE                 = 91661,    // Arcane Explosion near it
        SPELL_ORBITAL_LIGHTNING         = 91662,
        SPELL_ASTRAL_SHELTER            = 91663,    // the absorb
        SPELL_MIND_MODIFIER_FIRST       = 91670,
        SPELL_MIND_FLOW                 = 91685,    // after an empowered channel: the next Arcane Blast instant
        SPELL_STORM_CONDUIT_CHARGE      = 91686,    // the next Insight volley 20% more
        SPELL_STARFALL_EQUATION         = 91687,    // the next Arcane Blast 10% more
        SPELL_ARCANE_CHARGE             = 91688,
        SPELL_SHOCKING_CLARITY          = 91689,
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
        SPELL_MOONFROST                 = 91763,
        SPELL_EXPOSED_PREY              = 91764,
        SPELL_HOLLOW_MODIFIER_FIRST     = 91770,
        SPELL_CROWN_MODIFIER_FIRST      = 91795,
        SPELL_CROWN_FROSTBITE           = 91810,
        SPELL_COLD_SNAP                 = 91811,    // the next Frostbolt 15% faster
        SPELL_GATHERING_BLIZZARD        = 91812,    // the next Ice Lance 5% more a stack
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
        SPELL_URSOCS_CHALLENGE          = 91918,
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
        SPELL_SIPHON_CONDUIT            = 93323,
        // Howling North (93325 on).
        SPELL_RUNE_HOWLING_NORTH        = 93325,
        SPELL_NORTH_MODIFIER_FIRST      = 93326,
        SPELL_NORTHWIND                 = 93341,    // the mark
        SPELL_FROST_BLADE               = 93342,
        SPELL_NORTH_FOLLOW_UP           = 93343,    // Frost Strike's added Frost
        SPELL_NORTH_FIELD               = 93344,    // the field's ground
        SPELL_NORTH_FIELD_TICK          = 93345,
        SPELL_FROZEN_GROUND             = 93346,    // its slow
        SPELL_SHATTERING_COLD           = 93347,
        SPELL_HORN_OF_THE_NORTH         = 93348,
        SPELL_DECAYING_ICE              = 93349,    // its tick 93350
        SPELL_DECAYING_ICE_TICK         = 93350,
        SPELL_ICY_WOUND                 = 93351,    // its tick 93352
        SPELL_ICY_WOUND_TICK            = 93352,
        SPELL_NORTHERN_ENDURANCE        = 93353,
        SPELL_WINTERS_MENDING           = 93354,    // unused: Death Strike's own heal grows
        // Trueshot (93360 on).
        SPELL_RUNE_TRUESHOT             = 93360,
        SPELL_TRUESHOT_MODIFIER_FIRST   = 93361,
        SPELL_TRUESHOT                  = 93376,    // in Aimed Shot's place, 2 sec
        SPELL_TRUESHOT_STEADY           = 93377,    // Steady Aim's, 2.5 sec
        SPELL_EXPOSED_TARGET            = 93378,
        SPELL_TRUESHOT_PIERCE           = 93379,
        SPELL_ARCANE_PAYLOAD            = 93380,
        SPELL_VENOM_ARROW               = 93381,
        SPELL_CONCUSSIVE_PIERCE         = 93382,
        SPELL_HUNTERS_MOBILITY          = 93383,
        SPELL_STEADY_RECOVERY           = 93384,
        SPELL_MENDING_AIM               = 93385,    // the pet's heal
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
        // The Sworn Aegis (93750 on: the rune, its 15 markers, its spells).
        SPELL_RUNE_SWORN_AEGIS          = 93750,
        SPELL_SWORN_MODIFIER_FIRST      = 93751,    // + slot * 5 + choice
        SPELL_BURDEN                    = 93766,    // the Hero's: a stack each 1% of maximum health held
        SPELL_AEGIS_WARD                = 93767,
        SPELL_AEGIS_STRIKE              = 93768,
        SPELL_OATH                      = 93769,    // on each party member: a share of their damage onto the Hero
        SPELL_UNBROKEN_VOW              = 93770,
        SPELL_INTERCESSION              = 93771,    // Righteous Intercession: the enemy deals the Hero less
        SPELL_DIVINE_GUARDIAN_WARD      = 93772,
        // The Ashen Pyre (93780 on).
        SPELL_RUNE_ASHEN_PYRE           = 93780,
        SPELL_PYRE_MODIFIER_FIRST       = 93781,
        SPELL_PYRE                      = 93796,    // on its enemy: a stack a Cinder
        SPELL_PYRE_BURN                 = 93797,
        SPELL_PYRE_COLLAPSE             = 93798,
        SPELL_SMOLDERING_ASH            = 93799,    // its tick 93800
        SPELL_SMOLDERING_ASH_TICK       = 93800,
        SPELL_RAIN_OF_ASH               = 93801,    // the ground; its strike 93802
        SPELL_RAIN_OF_ASH_STRIKE        = 93802,
        SPELL_KINDLED_SOUL              = 93803,
        SPELL_UPDRAFT                   = 93804,    // the next 3 Incinerates or Shadow Bolts 30% faster
        SPELL_SOUL_ASH                  = 93805,    // the next Soul Fire faster (its amount the server's)
        SPELL_PYRE_COLLAPSE_LOOK        = 93806,    // Hellfire's burst ring at the enemy's feet
        // The Silver Aegis (93810 on).
        SPELL_RUNE_SILVER_AEGIS         = 93810,
        SPELL_SILVER_MODIFIER_FIRST     = 93811,
        SPELL_SILVER_WARD               = 93826,
        SPELL_VIGIL                     = 93827,    // the Hero's stacks
        SPELL_SILVER_NOVA_LOOK          = 93828,
        SPELL_HALLOWED_WARD             = 93829,
        SPELL_MENDING_PENANCE           = 93830,
        // The Soul Reliquary (93870 on).
        SPELL_RUNE_SOUL_RELIQUARY       = 93870,
        SPELL_RELIQUARY_MODIFIER_FIRST  = 93871,
        SPELL_SOUL_FRAGMENTS            = 93886,    // the Hero's store: a stack a fragment
        SPELL_FRAGMENT_HEAL             = 93887,
        SPELL_SOUL_BURST                = 93888,
        SPELL_FRAGMENT_BARRIER          = 93889,
        SPELL_BLURRED_RELIQUARY         = 93890,
        SPELL_LINGERING_FEAST           = 93891,
        SPELL_SOUL_WARD                 = 93892,
        // The Thousand Whispers (93900 on).
        SPELL_RUNE_THOUSAND_WHISPERS    = 93900,
        SPELL_WHISPER_MODIFIER_FIRST    = 93901,
        SPELL_WHISPER                   = 93916,    // on each enemy: a stack a Whisper
        SPELL_PSYCHIC_TIDE              = 93917,
        SPELL_PSYCHIC_TIDE_LOOK         = 93918,    // Psychic Scream's nova, from the Tide's center
        SPELL_LINGERING_MADNESS         = 93919,    // its tick 93920
        SPELL_LINGERING_MADNESS_TICK    = 93920,
        SPELL_SHADOWY_APPARITION        = 93921,
        SPELL_ECHOING_TIDE              = 93922,
        SPELL_UNDERTOW                  = 93923,    // the enemy takes more of the Hero's Shadow damage
        SPELL_SEARING_MADNESS           = 93924,
        SPELL_SEARING_WHISPER           = 93925,    // Mind Sear's half tick on its own target
        // The Seraphic Form (93930 on).
        SPELL_RUNE_SERAPHIC_FORM        = 93930,    // also the form's 15% more healing
        SPELL_SERAPH_MODIFIER_FIRST     = 93931,
        SPELL_SERAPHIC_FLARE            = 93946,    // taught in Guardian Spirit's place
        SPELL_RADIANCE                  = 93947,
        SPELL_WINGS_OF_THE_LIGHT        = 93948,
        SPELL_GUARDIANS_BLESSING        = 93949,
        SPELL_DIVINE_PRESENCE           = 93950,
        SPELL_SERAPH_RECHARGING         = 93951,    // Guardian Seraph's cooldown, on the Hero
        SPELL_GUARDIAN_FLARE            = 93952,    // the ally takes more of the Hero's healing
        SPELL_SERAPHIC_LOOK             = 93953,    // taught in Tree of Life's place: the form's look
        SPELL_SERAPHIC_FLARE_LOOK       = 93954,
        SPELL_SERAPHIC_FLARE_HEAL       = 93955,
        SPELL_GUARDIAN_SERAPH           = 93956,    // the save's heal
        SPELL_SERAPH_WINGS              = 93957,    // the wings of light (a look)
        SPELL_SERAPH_TREE               = 93958,    // the Tree of Life's look
        SPELL_SEARING_HALO_DRUID        = 93959,    // Searing Halo's crit on the Druid's heals
        // The abilities they answer (first ranks).
        SPELL_CONFLAGRATE               = 17962,
        SPELL_CHAOS_BOLT                = 50796,
        SPELL_SOUL_FIRE                 = 6353,
        SPELL_SHADOWBURN                = 17877,
        SPELL_CURSE_OF_DOOM             = 603,
        SPELL_RAIN_OF_FIRE              = 5740,
        SPELL_VAMPIRIC_TOUCH            = 34914,
        SPELL_DEVOURING_PLAGUE          = 2944,
        SPELL_MIND_SEAR                 = 48045,
        SPELL_MIND_SEAR_DAMAGE          = 49821,
        SPELL_MIND_SEAR_DAMAGE_RANK_2   = 53022,
        SPELL_MIND_FLAY_DAMAGE          = 58381,
        SPELL_SHADOW_WORD_DEATH         = 32379,
        SPELL_PENANCE                   = 47540,
        SPELL_PENANCE_HEAL_CHANNEL      = 47757,
        SPELL_PAIN_SUPPRESSION          = 33206,
        SPELL_WEAKENED_SOUL             = 6788,
        SPELL_TREE_OF_LIFE              = 33891,
        SPELL_ANCESTRAL_AWAKENING       = 51556,    // the talent's ranks 51556-51558
        SPELL_HOLY_SHIELD               = 20925,
        SPELL_AVENGERS_SHIELD           = 31935,
        SPELL_HAMMER_OF_THE_RIGHTEOUS   = 53595,
        SPELL_HAND_OF_SACRIFICE         = 6940,
        SPELL_RIGHTEOUS_DEFENSE         = 31789,
        SPELL_DIVINE_PROTECTION         = 498,
        SPELL_BLESSING_OF_SANCTUARY     = 20911,
        SPELL_SHEAR                     = 90124,    // the Demon Hunter's (patch_spells.py)
        SPELL_SOUL_CLEAVE               = 90125,
        SPELL_DEMON_SPIKES              = 90127,
        SPELL_FIERY_BRAND               = 90128,
        SPELL_SIGIL_OF_CHAINS           = 90132,
        SPELL_SIGIL_OF_CHAINS_PULL      = 90133,
        SPELL_SPIRIT_BOMB               = 90135,
        SPELL_SOUL_BARRIER              = 90138,
        SPELL_BLUR                      = 90113,
        SPELL_IMMOLATION_AURA           = 90119,
        SPELL_IMMOLATION_PULSE          = 90120,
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
        SPELL_CONCUSSIVE_SHOT           = 5116,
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
        // Frost Shock's Frostbitten (Claw: Frostfang Strike; Swipe: Glacial Burst).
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
        MOD_STATIC_FIELD, MOD_REFLUX, MOD_SHARED_CURRENT, MOD_GALVANIZE, MOD_CHARGED_BLADES,
        MOD_STORM_LANCE, MOD_CHAIN_FULMINATION, MOD_THUNDERSTORM_RELEASE, MOD_OVERFLOW, MOD_STATIC_SURGE,
    };

    // The Stormbound Conduit's tuning: a caster's rune, a hybrid's through Maelstrom Weapon. Charging: Lightning Bolt
    // adds a Lightning Shield charge (one cast instantly, as 5 Maelstrom Weapon stacks make it, 2), Chain Lightning
    // one an enemy it hits; the shield holds up to 9. Fulmination: Earth Shock releases every charge above 3, each
    // 25% of the Hero's power (the higher of their Nature spell power and attack power) as Nature damage. Conduit:
    // Lightning Bolt arcs 30% of its hit to another enemy within 10 yards. Full charge: at 9, the next Earth Shock is
    // free.
    constexpr uint8 CONDUIT_KEPT = 3, CONDUIT_MOST = 9, OVERFLOW_MOST = 12;
    constexpr float FULMINATION_POWER = 0.25f, ARC_RANGE = 10.0f, CONDUIT_ARC = 0.3f;
    // Its options. The Bolt: Ball Lightning (Lightning Bolt's place: a slow orb, zapping the nearest enemy within 8
    // yards for 10% of power every 0.5 sec on its way, then bursting for 60% within 8 yards; 2 charges), Overload
    // (25%: the bolt again at half, a charge more), Forked Conduit (2 arcs, 40% each), Supercharge (Chain Lightning 2
    // charges an enemy), Maelstrom Conduit (a charge for each Maelstrom Weapon stack a bolt spends). The Shield:
    // Static Field (6 charges or more: a zap at an enemy within 10 yards every 2 sec in combat, 30% of power, nothing
    // spent), Reflux (struck at a full shield: a Fulmination at every enemy within 8 yards), Shared Current (the
    // Stormreaver's Static Strikes spend nothing), Galvanize (2% more Nature damage a charge over 3), Charged Blades
    // (a melee swing's 10% chance of a charge). The Release: Storm Lance (Earth Shock's place: a lance 30 yards
    // through up to 5 enemies in its line, 30% of power and 10% more a charge held, the Fulmination in it), Chain
    // Fulmination (half again to 2 more within 10 yards), Thunderstorm Release (a Fulmination knocks back and slows
    // the enemies within 10 yards by 40% for 4 sec), Overflow (12 charges), Static Surge (5 charges or more released:
    // the next Lightning Bolt instant).
    constexpr float BALL_ZAP = 0.1f, BALL_BURST = 0.6f, BALL_RADIUS = 8.0f, BALL_SPEED = 7.0f, BALL_HEIGHT = 1.5f;
    constexpr float BALL_REACHED = 2.0f, OVERLOAD_CHANCE = 25.0f, OVERLOAD_SHARE = 0.5f, FORKED_ARC = 0.4f;
    constexpr float STATIC_FIELD_POWER = 0.3f, STATIC_FIELD_RANGE = 10.0f, REFLUX_RADIUS = 8.0f;
    constexpr float GALVANIZE_PCT = 2.0f, CHARGED_BLADES_CHANCE = 10.0f, LANCE_POWER = 0.3f, LANCE_A_CHARGE = 0.1f;
    constexpr float LANCE_LENGTH = 30.0f, STORM_LANCE_HALF_WIDTH = 2.0f, CHAIN_FULMINATION_SHARE = 0.5f;
    constexpr float RELEASE_RADIUS = 10.0f, RELEASE_SPEED_XY = 12.0f, RELEASE_SPEED_Z = 6.0f;
    constexpr uint32 BALL_ZAP_MS = 500, BALL_MOST_MS = 5000, STATIC_FIELD_MS = 2000;
    constexpr uint8 BALL_CHARGES = 2, SUPERCHARGE_CHARGES = 2, STATIC_FIELD_CHARGES = 6, STATIC_SURGE_CHARGES = 5;
    constexpr std::size_t BALL_TARGETS = 8, STORM_LANCE_TARGETS = 5, REFLUX_TARGETS = 5, CHAIN_FULMINATION_ARCS = 2;
    constexpr std::size_t RELEASE_TARGETS = 10;
    constexpr uint32 NPC_BALL_LIGHTNING = 910128;
    constexpr uint32 SPELL_SPARK_VISUAL = 52667;               // the Spark of Ionar's crackle: the orb's look
    constexpr uint32 LIGHTNING_SHIELD_FAMILY_FLAG = 0x400;      // SpellFamilyFlags0

    // Echoing Thunder's modifiers (its Extended Options, a redesign): slot (0 Field, 1 Echo, 2 Resonance) x 5 +
    // choice.
    enum ThunderModifier : uint8
    {
        MOD_LINGERING_THUNDER, MOD_MARCH_OF_THE_STORM, MOD_ROLLING_FRONT, MOD_STORMHEART, MOD_CONSECRATED_STORM,
        MOD_REVERBERATING_IMPACT, MOD_FOCUSED_PEAL, MOD_DISTANT_RUMBLE, MOD_FLAME_ECHO, MOD_FROST_ECHO,
        MOD_COMMANDING_THUNDER, MOD_SHELTERING_REVERBERATION, MOD_DEAFENING_IMPACT, MOD_REVENGE_OF_THE_STORM,
        MOD_TIDAL_SHIELD,
    };

    // Echoing Thunder's tuning: Thunder Clap lays a Thunderfield where the Hero stands for 16 sec (8 yards about).
    // Standing in it, Shield Slam releases a Thunder Echo in a 90 degree cone 10 yards toward its target: 42% of the
    // slam's damage before mitigation, Nature, to up to 5 enemies; 2 sec apart. Revenge in the field: the next echo
    // 20% more (6 sec); Earth Shock on an enemy in it: 20% of attack power as Nature to up to 4 within 6 yards of
    // it, 8 sec apart.
    constexpr int32 THUNDERFIELD_MS = 16000, LINGERING_FIELD_MS = 19000, REVENGE_CHARGE_MS = 6000;
    constexpr float THUNDERFIELD_RADIUS = 8.0f, ECHO_SHARE = 0.42f, ECHO_CONE = 10.0f, ECHO_HALF_ARC = float(M_PI) / 4;
    constexpr std::size_t ECHO_TARGETS = 5, THUNDER_BURST_TARGETS = 4;
    constexpr uint32 ECHO_EVERY_MS = 2000, THUNDER_BURST_EVERY_MS = 8000;
    constexpr float REVENGE_ECHO = 1.2f, THUNDER_BURST_AP = 0.2f, THUNDER_BURST_RADIUS = 6.0f;
    // Its options: Lingering Thunder (9 sec, the field's first echo 15% more), March of the Storm (the field goes
    // with the Hero, 10% more), Rolling Front (laid under their enemy within 10 yards, 20% more), Stormheart (goes
    // with them; with Lightning Shield, 20% of spell power as Nature to the slam's target), Consecrated Storm (in
    // their Consecration too: 20% more, 30% more threat); Reverberating Impact (a 6 yard burst about the target),
    // Focused Peal (the target alone, 60% more), Distant Rumble (15 yards, 30% more beyond 10), Flame Echo (their
    // Flame Shock target: 30% of it over 6 sec), Frost Echo (their Frost Fever target: 20% of attack power as Frost,
    // 25% slower for 3 sec); Commanding Thunder (twice the threat, the target 10% more), Sheltering Reverberation (3%
    // of maximum health an enemy hit, 15% at most, 6 sec), Deafening Impact (30% slower for 3 sec; their Thunder
    // Clap's victims 20% more), Revenge of the Storm (Revenge's echo 40% more, and 10 Rage, 8 sec apart), Tidal
    // Shield (their Earth Shield on them: 30% of its last heal as a 4 sec absorb, 8 sec apart).
    constexpr float LINGERING_ECHO = 1.15f, MARCH_ECHO = 1.1f, ROLLING_FRONT_ECHO = 1.2f, ROLLING_FRONT_RANGE = 10.0f;
    constexpr float STORMHEART_POWER = 0.2f, CONSECRATED_ECHO = 1.2f, CONSECRATED_THREAT = 0.3f;
    constexpr float REVERBERATING_RADIUS = 6.0f, FOCUSED_ECHO = 1.6f, DISTANT_CONE = 15.0f, DISTANT_MORE = 1.3f;
    constexpr float FLAME_ECHO_SHARE = 0.3f, FROST_ECHO_AP = 0.2f, COMMANDING_THREAT = 1.0f, COMMANDING_MORE = 1.1f;
    constexpr float SHELTERING_PCT = 3.0f, SHELTERING_CAP_PCT = 15.0f, DEAFENED_MORE = 1.2f;
    constexpr float STORM_REVENGE_ECHO = 1.4f, TIDAL_SHIELD_SHARE = 0.3f;
    constexpr int32 SHELTERING_MS = 6000, DEAFENING_MS = 3000, FLAME_ECHO_MS = 6000, FROST_ECHO_MS = 3000;
    constexpr int32 STORM_REVENGE_RAGE = 100, TIDAL_SHIELD_MS = 4000;      // Rage in tenths
    constexpr uint32 STORM_REVENGE_EVERY_MS = 8000, TIDAL_SHIELD_EVERY_MS = 8000;

    // The Wellspring's modifiers (its Extended Options, a redesign): slot (0 Spring, 1 Current, 2 Undertow) x 5 +
    // choice.
    enum WellspringModifier : uint8
    {
        MOD_FLOWING_WATERS, MOD_LASTING_SPRING, MOD_WIDENING_WATERS, MOD_RIPTIDE_SPRING, MOD_RENEWING_SPRING,
        MOD_DEEP_CURRENT, MOD_SPLIT_TRIBUTARY, MOD_CONCENTRATED_CURRENT, MOD_TIDAL_SURGE, MOD_GUIDED_CURRENT,
        MOD_TIDAL_SHELTER, MOD_LONG_REACH, MOD_RENEWING_CURRENT, MOD_JADE_CURRENT, MOD_SHIELDED_SPRING,
    };

    // The Wellspring's tuning: Chain Heal (the Hero's own cast) healing their Earth Shield bearer lays a Wellspring
    // on them for 18 sec; a later Chain Heal reaching it releases one more heal, 40% of what the bearer was healed
    // (before overhealing), to the most injured other ally within 12.5 yards (none: 20% to the bearer); once a cast,
    // never the Wellspring it just laid. Chain Heal heals the bearer 20% more. Earth Shield's heal on the bearer
    // renews the Wellspring; a Riptide heal on them makes the next release 20% stronger (8 sec).
    constexpr float WELLSPRING_SHARE = 0.4f, BEARER_SHARE = 0.2f, WEARER_BONUS = 1.2f, WELL_RIPTIDE = 1.2f;
    constexpr float WELL_RANGE = 12.5f, WIDENING_RANGE = 18.0f, LONG_REACH = 20.0f;
    constexpr int32 WELL_MS = 18000, LASTING_WELL_MS = 22000, WELL_CHARGE_MS = 8000;
    // Its options: Flowing Waters (the shield's renewal: 20% of healing power to the most injured within 8 yards, 6
    // sec apart), Lasting Spring (22 sec, 10% more), Widening Waters (18 yards, and 10% of healing power over 6 sec),
    // Riptide Spring (Riptide on the bearer renews it and heals another within 10 yards for 25%, 8 sec apart),
    // Renewing Spring (Renew on the bearer renews it, the next release 20% more); Deep Current (40% more below half
    // health, else 10%), Split Tributary (2 allies, 65% each), Concentrated Current (one, 30% more), Tidal Surge (on
    // their Riptide: 30% more, Riptide 2 sec longer, 6 sec an application), Guided Current (Holy Shock's heal on the
    // bearer: the next release within 8 sec one more ally for 40%); Tidal Shelter (25% as a 4 sec absorb), Long Reach
    // (20 yards, 10% more), Renewing Current (25% over 4 sec), Jade Current (their Soothing Mist there: 25% of a
    // tick; Chain Heal is cast into the channel at once, keeping it), Shielded Spring (their Power Word: Shield
    // there: 15% as a 4 sec absorb).
    constexpr float FLOWING_POWER = 0.2f, FLOWING_RANGE_WELL = 8.0f, LASTING_SPRING = 1.1f, WIDENING_POWER = 0.1f;
    constexpr float RIPTIDE_SPRING_POWER = 0.25f, RIPTIDE_SPRING_RANGE = 10.0f, RENEWING_SPRING = 1.2f;
    constexpr float DEEP_CURRENT = 1.4f, DEEP_CURRENT_ABOVE = 1.1f, DEEP_CURRENT_BELOW_PCT = 50.0f;
    constexpr float SPLIT_SHARE = 0.65f, CONCENTRATED_CURRENT = 1.3f, TIDAL_SURGE = 1.3f, GUIDED_SHARE = 0.4f;
    constexpr float UNDERTOW_SHARE = 0.25f, LONG_REACH_MORE = 1.1f, JADE_CURRENT_SHARE = 0.25f, SHIELDED_SHARE = 0.15f;
    constexpr std::size_t SPLIT_ALLIES = 2;
    constexpr int32 UNDERTOW_TICKS = 4, WIDENING_TICKS = 6, TIDAL_SURGE_MS = 2000, TIDAL_SURGE_MOST_MS = 6000;
    constexpr uint32 FLOWING_EVERY_MS = 6000, RIPTIDE_SPRING_EVERY_MS = 8000, GUIDED_MS = 8000;

    // The Wandering Mist's modifiers: slot (0 Mistflow, 1 Technique, 2 Approach) x 5 + choice (its Extended Options:
    // Jade Shelter moved to the third slot, Lingering Mist and Deep Breath gone).
    enum MistModifier : uint8
    {
        MOD_FLOWING_CURRENTS, MOD_DRIFTING_MIST, MOD_GATHERING_MISTS, MOD_RENEWING_MIST, MOD_TIDAL_MIST,
        MOD_COMFORTING_VEIL, MOD_VIVACIOUS_FLOW, MOD_PEACEFUL_FOCUS, MOD_HOLY_THREAD, MOD_CHAIN_OF_JADE,
        MOD_EFFORTLESS_BREATHING, MOD_ROLLING_MIST, MOD_JADE_SHELTER, MOD_RENEWING_BREATH, MOD_EARTHEN_COCOON,
    };

    // The Wandering Mist's tuning: each Soothing Mist tick also heals the most injured ally within 20 yards of its
    // target for 25% of it.
    constexpr float WANDER_SHARE = 0.25f, DRIFTING_SHARE = 0.15f, WANDER_RANGE = 20.0f, FLOWING_RANGE = 30.0f;
    constexpr float JADE_SHELTER_SHARE = 0.3f, VEIL_SHARE = 0.3f, VIVACIOUS_SHARE = 0.3f, SECONDARY_RANGE = 20.0f;
    constexpr float PEACEFUL_PCT = 15.0f, EFFORTLESS_SHARE = 0.25f;
    constexpr int32 SOOTHING_MIST_TICKS = 8, ROLLING_TICKS = 2;
    // Its interaction and Extended Options: a Mist on the Hero's Renew target 15% more; Gathering Mists (below half
    // health: 25% more), Renewing Mist (their Renew 2 sec longer, 6 sec an application, 6 sec apart), Tidal Mist
    // (their Riptide target: 40% of its healing to another injured ally within 8 yards, 6 sec apart); Holy Thread
    // (Holy Shock's heal on the channel target: 25% to the Mist's ally, 8 sec apart), Chain of Jade (Chain Heal's
    // first: a Mist of 30% of it, 8 sec apart); Rolling Mist (a switch leaves two ticks over 4 sec on the last
    // target, 12 sec apart), Jade Shelter (30% of a Mist as a 4 sec absorb, 8 sec apart), Renewing Breath (the
    // channel's third tick: their Renew there 2 sec longer), Earthen Cocoon (their Earth Shield's bearer: 25% as an
    // absorb, 8 sec apart).
    constexpr float MIST_RENEW = 1.15f, GATHERING_MISTS = 1.25f, GATHERING_BELOW_PCT = 50.0f, TIDAL_MIST_SHARE = 0.4f;
    constexpr float TIDAL_MIST_RANGE = 8.0f, HOLY_THREAD_SHARE = 0.25f, CHAIN_OF_JADE_SHARE = 0.3f;
    constexpr float EARTHEN_COCOON_SHARE = 0.25f;
    constexpr int32 MIST_RENEW_MS = 2000, MIST_RENEW_MOST_MS = 6000, MIST_WATCH_MS = 4000, ROLLING_SWITCH_MS = 1000;
    constexpr uint32 RENEWING_MIST_EVERY_MS = 6000, TIDAL_MIST_EVERY_MS = 6000, HOLY_THREAD_EVERY_MS = 8000;
    constexpr uint32 CHAIN_OF_JADE_EVERY_MS = 8000, ROLLING_EVERY_MS = 12000, JADE_SHELTER_EVERY_MS = 8000;
    constexpr uint32 EARTHEN_COCOON_EVERY_MS = 8000, RENEWING_BREATH_TICK = 3;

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

    // The Dawnbound Crusader's modifiers: slot (0 Echo, 1 Light, 2 Grace) x 3 + choice.
    enum DawnModifier : uint8
    {
        MOD_MERCY, MOD_RETRIBUTION, MOD_COMMUNION, MOD_EARTHEN_OATH, MOD_CRUSADERS_FLAME,
        MOD_DAWNWAVE, MOD_SUNBURST, MOD_SACRED_GROUND, MOD_FROSTFIRE_DAWN, MOD_CHAIN_OF_GRACE,
        MOD_STEADFAST, MOD_PASSING_THE_TORCH, MOD_SHARED_PILGRIMAGE, MOD_RENEWED_OATH, MOD_SEARING_VOW,
    };

    // The Dawnbound Crusader's tuning (its Extended Options, a redesign): Dawn Vow (in Beacon of Light's place; 6
    // sec) vows the Hero or an ally within 40 yards (none: the Hero). Judgment marks its enemy for 10 sec. Crusader
    // Strike on the marked enemy, or Holy Shock, sends a Dawn Echo from the vowed ally (3 sec apart): it heals the
    // most injured ally within 10 yards of them for 35% of the Hero's power (the higher of their Holy spell power
    // and half their attack power), unless a Doctrine (the first slot) says otherwise. An echo never echoes.
    constexpr float DAWN_POWER = 0.35f, DAWN_REACH = 10.0f, DAWN_STRIKE_REACH = 20.0f;
    constexpr int32 DAWN_MARK_MS = 10000;
    constexpr uint32 DAWN_EVERY_MS = 3000;
    // Its options: Mercy (heals 50%), Retribution (strikes the marked enemy within 20 yards of the vow for 45%),
    // Communion (by turns a 35% heal and a 30% strike), Earthen Oath (their Earth Shield on the vow: heals 40% and
    // shields the vow for 10%, 4 sec), Crusader's Flame (strikes the marked enemy for 35%; their Flame Shock on it,
    // 15% as Fire too); Dawnwave (from the vow toward the marked enemy: up to 3 on the way, half each), Sunburst (2
    // more within 8 yards of the vow, 40%), Sacred Ground (4 yards at the vow, 4 sec: one injured ally healed for 10%
    // a second), Frostfire Dawn (Frostbolt on the marked enemy: the next strike 20% as Frost, 6 sec), Chain of Grace
    // (Chain Heal on the vow: the next heal one more ally for 40%, 6 sec); Steadfast (Holy Shock: the vow's
    // afterimage, 6 sec: their next echo again at 30%), Passing the Torch (a new vow healed for 30%), Shared
    // Pilgrimage (the Hero or the vow 8 yards on: the next echo one more for 40%), Renewed Oath (an echo with their
    // Renew on the vow: 2 sec longer, 6 sec an application, 6 sec apart), Searing Vow (Lava Lash on the marked enemy
    // sends an echo).
    constexpr float MERCY_POWER = 0.5f, RETRIBUTION_POWER = 0.45f, COMMUNION_HEAL = 0.35f, COMMUNION_STRIKE = 0.3f;
    constexpr float EARTHEN_OATH_POWER = 0.4f, EARTHEN_OATH_WARD = 0.1f, CRUSADERS_FLAME_POWER = 0.35f;
    constexpr float CRUSADERS_FIRE_POWER = 0.15f, DAWNWAVE_SHARE = 0.5f, DAWNWAVE_HALF_WIDTH = 3.0f;
    constexpr float SUNBURST_RADIUS = 8.0f, SUNBURST_SHARE = 0.4f, SACRED_RADIUS = 4.0f, SACRED_POWER = 0.1f;
    constexpr float FROSTFIRE_DAWN_POWER = 0.2f, DAWN_GRACE_SHARE = 0.4f, STEADFAST_SHARE = 0.3f, TORCH_POWER = 0.3f;
    constexpr float PILGRIMAGE_SHARE = 0.4f, PILGRIMAGE_DISTANCE = 8.0f;
    constexpr std::size_t DAWNWAVE_TARGETS = 3, SUNBURST_TARGETS = 2;
    constexpr int32 EARTHEN_OATH_MS = 4000, AFTERIMAGE_MS = 6000, OATH_MS = 2000, OATH_MOST_MS = 6000;
    constexpr uint32 SACRED_MS = 4000, DAWN_CHARGE_MS = 6000, OATH_EVERY_MS = 6000;

    // The Hungering Rift's modifiers: slot (0 Maw, 1 Anchor, 2 Appetite) x 5 + choice.
    enum RiftModifier : uint8
    {
        MOD_DEVOURING_MAW, MOD_MANY_TONGUES, MOD_BLACK_BREATH, MOD_HELLMAW, MOD_HAUNTED_MAW,
        MOD_HAUNTING_RIFT, MOD_RIFT_OPEN_WOUND, MOD_AT_YOUR_BACK, MOD_PAINFUL_ANCHORING, MOD_SIPHON_CONDUIT,
        MOD_LINGERING_TORMENT, MOD_LAST_GASP, MOD_ENDLESS_APPETITE, MOD_DOOM_ECHO, MOD_NECROTIC_APPETITE,
    };

    // The Hungering Rift's tuning: Shadow Bolt (the Hero's own) on their Corruption target opens a Rift on it for 6
    // sec: a lash every 2 sec (1.5 while they channel Drain Soul there) for 25% of their Shadow spell power, 5% more
    // for each of their damage over time effects on the host (5 at most). Shadow Bolt on the host renews it, its next
    // lash also striking another Corruption target within 8 yards for half. Death Coil on a Corruption target opens
    // or renews it.
    constexpr int32 RIFT_MS = 6000;
    constexpr uint32 LASH_MS = 2000, DRAIN_LASH_MS = 1500;
    constexpr float LASH_POWER = 0.25f, LASH_PER_DOT = 0.05f, RIFT_REACH = 8.0f, RIFT_PENDING_SHARE = 0.5f;
    constexpr uint32 LASH_MOST_DOTS = 5;
    // Its options: Devouring Maw (35% more), Many Tongues (2 more Corruption targets within 8 yards, 60%; Shadow
    // Bolt's pending lash 20% more instead), Black Breath (a 12 yard cone beyond the host, 4 more at half), Hellmaw
    // (their Immolate host: 15% of spell power as Fire), Haunted Maw (their Haunt host: 20% more, Haunt 1 sec
    // longer, 4 sec an application); Haunting Rift (the host 5 yards on: 25% more, 3 sec apart), Open Wound
    // (the Rift stays where it opened, reaching 20 yards; 10% more a lash in a row, 30% at most), At Your Back (it
    // follows the Hero onto their Corruption target within 30 yards; a new target, a 50% lash, 4 sec apart), Painful
    // Anchoring (their Shadow Word: Pain host: one more Pain target within 8 yards, half), Siphon Conduit (their
    // Drain Life on the host: 25% of a lash back, 1% of health a second at most); Lingering Torment (25% of a lash
    // over 6 sec), Last Gasp (every third lash 30% about the host; its death a pending one at half), Endless Appetite
    // (Corruption 1 sec longer a lash, 4 sec an application; the host's death moves the Rift to a corrupted enemy
    // within 15 yards), Doom Echo (every third lash on their Curse of Agony host: 25%), Necrotic Appetite (Death Coil
    // on the host: renewed and 2 sec longer, once a Rift).
    constexpr float DEVOURING_MAW = 1.35f, MANY_TONGUES_SHARE = 0.6f, MANY_TONGUES_PENDING = 1.2f;
    constexpr float BLACK_BREATH_RANGE = 12.0f, BLACK_BREATH_SHARE = 0.5f, BLACK_BREATH_HALF_ARC = float(M_PI) / 4;
    constexpr float HELLMAW_POWER = 0.15f, HAUNTED_MAW = 1.2f, HAUNTING_DISTANCE = 5.0f, HAUNTING_RIFT = 1.25f;
    constexpr float OPEN_WOUND_REACH = 20.0f, OPEN_WOUND_STEP = 0.1f, OPEN_WOUND_MOST = 0.3f;
    constexpr float AT_YOUR_BACK_RANGE = 30.0f, AT_YOUR_BACK_SHARE = 0.5f, PAINFUL_SHARE = 0.5f;
    constexpr float SIPHON_CONDUIT_SHARE = 0.25f, SIPHON_CONDUIT_CAP_PCT = 1.0f, TORMENT_SHARE = 0.25f;
    constexpr float LAST_GASP_POWER = 0.3f, LAST_GASP_DEATH = 0.5f, LAST_GASP_RADIUS = 8.0f, DOOM_ECHO_POWER = 0.25f;
    constexpr float APPETITE_REACH = 15.0f;
    constexpr std::size_t MANY_TONGUES_TARGETS = 2, BLACK_BREATH_TARGETS = 4, LAST_GASP_TARGETS = 5;
    constexpr int32 HAUNTED_MAW_MS = 1000, HAUNTED_MAW_MOST_MS = 4000, APPETITE_MS = 1000, APPETITE_MOST_MS = 4000;
    constexpr int32 TORMENT_MS = 6000, NECROTIC_MS = 2000;
    constexpr uint32 HAUNTING_EVERY_MS = 3000, AT_YOUR_BACK_EVERY_MS = 4000;

    // Howling North's modifiers: slot (0 Blade, 1 Wind, 2 Winter) x 5 + choice.
    enum NorthModifier : uint8
    {
        MOD_GLACIAL_EDGE, MOD_RIMEBLADE, MOD_WINTERS_REACH, MOD_SHATTERING_COLD, MOD_PLAGUEWIND,
        MOD_SHARPENED_WIND, MOD_FROZEN_GROUND, MOD_WINTERS_RETURN, MOD_HORN_OF_THE_NORTH, MOD_DECAYING_ICE,
        MOD_NORTHERN_ENDURANCE, MOD_ICY_WOUND, MOD_COLD_RECOVERY, MOD_WINTERS_MENDING, MOD_GLACIAL_FLOW,
    };

    // Howling North's tuning: Howling Blast marks up to 5 enemies it hits with Northwind for 18 sec and readies 2
    // blades. Obliterate on a marked enemy looses one (60% of attack power as Frost; it costs a Frost and an Unholy
    // rune), Frost Strike on one too (35%); 1.5 sec apart. Icy Touch on a marked enemy: the next blade 20% more,
    // piercing one more enemy for half. After a blade, Frost Strike on its target within 6 sec: 15% of attack power
    // as Frost too. Chains of Ice on a marked enemy: the next blade leaves a 4 sec field, 10% of spell power a second
    // to up to 3 enemies.
    constexpr int32 NORTHWIND_MS = 18000, NORTH_FIELD_MS = 4000, NORTH_FOLLOW_MS = 6000, NORTH_DOT_MS = 6000;
    constexpr uint32 BLADE_EVERY_MS = 1500, NORTHWIND_WINDOW_MS = 500, RIMEBLADE_SPACING_MS = 300;
    constexpr uint8 NORTH_BLADES = 2;
    constexpr float OBLITERATE_BLADE_AP = 0.6f, FROST_STRIKE_BLADE_AP = 0.35f, NORTH_ICY = 1.2f;
    constexpr float NORTH_PIERCE_SHARE = 0.5f, NORTH_LINE = 20.0f;
    constexpr float NORTH_HALF_WIDTH = 2.0f, NORTH_FOLLOW_AP = 0.15f, NORTH_FIELD_POWER = 0.1f;
    constexpr float NORTH_FIELD_RADIUS = 6.0f;
    constexpr std::size_t NORTHWIND_TARGETS = 5, NORTH_FIELD_TARGETS = 3;
    // Its options: Glacial Edge (40% more), Rimeblade (3 blades, 40% each; Frost Strike waits for the last),
    // Winter's Reach (pierces up to 4 for half), Shattering Cold (on an enemy frozen by their Hungering Cold: 50%
    // more), Plaguewind (their Blood Plague target: one more nearby for half); Sharpened Wind (Icy Touch's 35%),
    // Frozen Ground (the field 50% more, 25% slower), Winter's Return (Frost Strike's 25%), Horn of the North (Horn
    // of Winter: the next blade 25% of attack power as Frost too), Decaying Ice (an enemy in their Death and Decay:
    // 30% over 6 sec as Shadowfrost); Northern Endurance (10% faster for 5 sec, the next Frost Strike 10% more), Icy
    // Wound (30% over 6 sec as Frost), Cold Recovery (Howling Blast 1 sec sooner, 8 sec apart), Winter's Mending (the
    // next Death Strike within 6 sec heals 30% more), Glacial Flow (their Frost Fever on the target: the next Frost
    // Strike within 6 sec 20% more).
    constexpr float GLACIAL_EDGE = 1.4f, RIMEBLADE_SHARE = 0.4f, SHATTERING_COLD = 1.5f;
    constexpr float PLAGUEWIND_SHARE = 0.5f, PLAGUEWIND_RANGE = 8.0f;
    constexpr float SHARPENED_WIND = 1.35f, FROZEN_GROUND_MORE = 1.5f, WINTERS_RETURN_AP = 0.25f;
    constexpr float HORN_OF_THE_NORTH_AP = 0.25f, DECAYING_ICE_SHARE = 0.3f, ENDURANCE_STRIKE = 1.1f;
    constexpr float ICY_WOUND_SHARE = 0.3f, WINTERS_MENDING = 1.3f, GLACIAL_FLOW = 1.2f;
    constexpr std::size_t RIMEBLADES = 3, WINTERS_REACH_TARGETS = 4;
    constexpr int32 COLD_RECOVERY_MS = 1000, WINTERS_MENDING_MS = 6000;
    constexpr uint32 COLD_RECOVERY_EVERY_MS = 8000;

    // Trueshot's modifiers: slot (0 Shot, 1 Mark, 2 Recovery) x 5 + choice.
    enum TrueshotModifier : uint8
    {
        MOD_PERFECT_SHOT, MOD_PIERCING_SHOT, MOD_STEADY_AIM, MOD_VENOM_ARROW, MOD_CONCUSSIVE_PIERCE,
        MOD_MARKED_WEAKNESS, MOD_WIDE_TRAJECTORY, MOD_ARCANE_ARROW, MOD_ARCANE_CALIBRATION, MOD_MARKED_RICOCHET,
        MOD_QUICK_RECOVERY, MOD_HUNTERS_MOBILITY, MOD_FOLLOW_UP_SHOT, MOD_STEADY_RECOVERY, MOD_MENDING_AIM,
    };

    // Trueshot's tuning: Aimed Shot becomes Trueshot (a 2 sec stationary windup, its cooldown and cost): the Hero's
    // Aimed Shot for 45% more, piercing up to 4 enemies behind its target (15 yards) for 40% of its hit. Its hit on
    // their Hunter's Mark target leaves Exposed Target (6 sec): their next Arcane Shot or Chimera Shot 20% more.
    // Multi-Shot: the next Trueshot within 8 sec a wider line and 20% more to the others. Silencing Shot: the
    // next within 8 sec 30% of ranged attack power as Arcane to its target.
    constexpr float TRUESHOT_MORE = 1.45f, TRUESHOT_PIERCE_SHARE = 0.4f, TRUESHOT_LINE = 15.0f;
    constexpr float TRUESHOT_HALF_WIDTH = 1.5f, WIDE_HALF_WIDTH = 3.0f, MULTI_PIERCE_MORE = 1.2f, EXPOSED_MORE = 1.2f;
    constexpr float ARCANE_PAYLOAD_POWER = 0.3f;
    constexpr std::size_t TRUESHOT_PIERCES = 4;
    constexpr int32 TRUESHOT_EXPOSED_MS = 6000;
    constexpr uint32 TRUESHOT_CHARGE_MS = 8000, TRUESHOT_PENDING_MS = 3000;
    // Its options: Perfect Shot (30% more), Piercing Shot (the others 65%), Steady Aim (2.5 sec; 30% more, the others
    // 20% more), Venom Arrow (their Serpent Sting target: 25% of ranged attack power as Nature), Concussive Pierce
    // (their Concussive Shot's slow on it: 25% of ranged attack power); Marked Weakness (Exposed Target 35%), Wide
    // Trajectory (Multi-Shot's line 2 more), Arcane Arrow (the payload 50%), Arcane Calibration (the payload 40% on
    // up to 2 pierced), Marked Ricochet (their marked target: one more within 8 yards, 25%); Quick Recovery (Arcane
    // Shot 2 sec sooner), Hunter's Mobility (25% faster for 4 sec), Follow-Up Shot (the next Arcane Shot within 6 sec
    // 20% more), Steady Recovery (the next Steady Shot 20% quicker), Mending Aim (their Mend Pet on their pet: 5% of
    // its health, 10 sec apart).
    constexpr float PERFECT_SHOT = 1.3f, PIERCING_SHARE = 0.65f, STEADY_AIM_MORE = 1.3f, STEADY_AIM_PIERCE = 1.2f;
    constexpr float VENOM_ARROW_RAP = 0.25f, CONCUSSIVE_RAP = 0.25f, MARKED_WEAKNESS = 1.35f;
    constexpr float ARCANE_ARROW_POWER = 0.5f, CALIBRATION_SHARE = 0.4f, RICOCHET_SHARE = 0.25f, RICOCHET_RANGE = 8.0f;
    constexpr float FOLLOW_UP_MORE = 1.2f, MENDING_AIM_PCT = 5.0f;
    constexpr std::size_t WIDE_MORE_PIERCES = 2, CALIBRATION_TARGETS = 2;
    constexpr int32 QUICK_RECOVERY_MS = 2000, FOLLOW_UP_MS = 6000;
    constexpr uint32 MENDING_AIM_EVERY_MS = 10000;

    // Scarlet Benediction's modifiers: slot (0 Echo, 1 Bloom, 2 Benediction) x 5 + choice.
    enum ScarletModifier : uint8
    {
        MOD_VERDANT_EMBRACE, MOD_RESONANT_ECHO, MOD_SCARLET_BLOOM, MOD_HOLY_RESONANCE, MOD_PRAYERFUL_ECHO,
        MOD_REVERSION, MOD_ECHO_CHAMBER, MOD_LIFEBINDERS_VOW, MOD_LINGERING_LIGHT, MOD_CIRCLE_OF_PETALS,
        MOD_DREAM_BREATH, MOD_SPIRITBLOOM, MOD_TEMPORAL_ANOMALY, MOD_STASIS, MOD_CRIMSON_ABSOLUTION,
    };

    // Scarlet Benediction's tuning (its redesign: the Preservation Evoker's Echo). Holy Shock, Power Word: Shield and
    // Renew Echo their target for 15 sec (4 Echoes of the Hero's at most: a fifth takes the oldest's place). The
    // Hero's next Holy Light, Flash of Light, Flash Heal or Greater Heal there spends it and heals again for 50%,
    // gaining a Benediction (5 at most); at 5, their next of those releases a Crimson Burst on up to 5 injured allies
    // within 15 yards of its target, 60% of it. Judgement Echoes their Beacon of Light's ally.
    // Every share here is a third of what the game shows: the rune's healing and shields are raised 3 times
    // (rune_power.cpp).
    constexpr float RUNE_THIRD = 1.0f / 3.0f;
    constexpr float SCARLET_ECHO_SHARE = 0.5f * RUNE_THIRD, CRIMSON_BURST_SHARE = 0.6f * RUNE_THIRD;
    constexpr float CRIMSON_BURST_RANGE = 15.0f;
    constexpr int32 SCARLET_ECHO_MS = 15000, BENEDICTION_MS = 30000;
    constexpr uint8 SCARLET_ECHOES = 4, BENEDICTION_MOST = 5;
    constexpr std::size_t CRIMSON_BURST_ALLIES = 5;
    // Its options. The Echo: Verdant Embrace (leap to an ally, 120% of spell power, Echoing them; 12 sec), Resonant
    // Echo (70%), Echo Chamber (a spent Echo jumps to the most injured un-Echoed ally within 15 yards), Holy Resonance
    // (Holy Shock Echoes the Beacon's ally too), Prayerful Echo (Prayer of Mending Echoes where it lands). The Bloom:
    // Reversion (Renew's place: 15% of spell power every 2 sec for 12 sec, twice below half health), Scarlet Bloom
    // (Renew plants a Bloom; a direct heal there opens it on the most injured other ally within 10 yards, 60% of spell
    // power), Lifebinder's Vow (Echoes on the Beacon's ally whole), Lingering Light (a repeat 20% more over 4 sec),
    // Circle of Petals (Circle of Healing Echoes 2 it heals). The Benediction: Dream Breath (Prayer of Healing's
    // place: a 15 yard cone, up to 5 allies, 80% of spell power and 30% of that over 6 sec; with 5 Benediction, spent:
    // 50% more and all Echoed), Spiritbloom (Greater Heal's or Holy Light's place: 150% of spell power, half of it to
    // each of the 3 most injured allies within 15 yards; with 5, spent: whole), Temporal Anomaly (the 5th Benediction
    // sends a bubble 20 yards ahead over 6 sec: allies it touches shielded for 40% of spell power and Echoed), Stasis
    // (the 5th makes the next 3 direct heals within 10 sec instant), Crimson Absolution (the Burst cleanses a magic
    // effect or disease from each ally it heals).
    constexpr float VERDANT_POWER = 1.2f * RUNE_THIRD, RESONANT_ECHO_SHARE = 0.7f * RUNE_THIRD;
    constexpr float LIFEBINDER_SHARE = 1.0f * RUNE_THIRD, ECHO_CHAMBER_RANGE = 15.0f;
    constexpr float VERDANT_LEAP_SPEED = 30.0f, VERDANT_LEAP_HEIGHT = 6.0f, VERDANT_LEAP_STOP = 2.0f;
    constexpr float REVERSION_TICK = 0.15f * RUNE_THIRD, SCARLET_BLOOM_POWER = 0.6f * RUNE_THIRD;
    constexpr float SCARLET_BLOOM_RANGE = 10.0f, LINGERING_SHARE = 0.2f, REVERSION_LOW_PCT = 50.0f;
    constexpr float DREAM_BREATH_POWER = 0.8f * RUNE_THIRD, DREAM_BREATH_HOT = 0.3f, DREAM_BREATH_SPENT = 1.5f;
    constexpr float DREAM_BREATH_RANGE = 15.0f, DREAM_BREATH_ARC = float(M_PI) / 2.0f;
    constexpr float SPIRITBLOOM_POWER = 1.5f * RUNE_THIRD, SPIRITBLOOM_SPLIT = 0.5f, SPIRITBLOOM_RANGE = 15.0f;
    constexpr float ANOMALY_SHIELD_POWER = 0.4f * RUNE_THIRD, ANOMALY_DISTANCE = 20.0f, ANOMALY_REACH = 4.0f;
    constexpr float ANOMALY_HEIGHT = 1.0f;
    constexpr int32 REVERSION_MS = 12000, LINGERING_LIGHT_MS = 4000;
    constexpr int32 DREAM_BREATH_HOT_MS = 6000, STASIS_MS = 10000;
    constexpr uint32 ANOMALY_MS = 6000, ANOMALY_TOUCH_MS = 500;
    constexpr uint8 STASIS_CHARGES = 3;
    constexpr std::size_t CIRCLE_PETALS = 2, DREAM_BREATH_ALLIES = 5, SPIRITBLOOM_ALLIES = 3;
    constexpr uint32 NPC_TEMPORAL_ANOMALY = 910157;

    // The Evergrove's modifiers: slot (0 Grove, 1 Seeking, 2 Bloom) x 5 + choice.
    enum GroveModifier : uint8
    {
        MOD_GROVE_DEEP_ROOTS, MOD_GROVE_FOURFOLD, MOD_GROVE_REGROWTHS_ROOT, MOD_GROVE_NOURISHING, MOD_GROVE_THORNED,
        MOD_GROVE_WILD_SEEDING, MOD_GROVE_GENTLE_SEEKING, MOD_GROVE_LIFEBOUND, MOD_GROVE_TRANQUIL, MOD_GROVE_SWIFT,
        MOD_GROVE_VERDANT_SWIFTMEND, MOD_GROVE_OVERGROWTH, MOD_GROVE_SHELTER, MOD_GROVE_ROOTED_TOUCH,
        MOD_GROVE_INNERVATING,
    };

    // The Evergrove's tuning: Rejuvenation stacks. Cast on the Hero's own Rejuvenation it grows a Second, then a Third
    // Rejuvenation (each its own heal over time, as much as their Rejuvenation's every 3 sec for 15 sec); cast on a
    // full stack, it renews them all. Smart: on an ally at full health or a full stack, it seeks the most injured ally
    // within 30 yards without a full stack instead and grows there. Swiftmend 20% more for each extra Rejuvenation on
    // its target (they stay). Wild Growth grows a stack on up to 2 of the allies it heals with their Rejuvenation.
    constexpr uint8 GROVE_STACK = 3;
    constexpr float GROVE_SEEK_RANGE = 30.0f, GROVE_SWIFTMEND = 0.2f;
    constexpr int32 GROVE_ECHO_MS = 15000;
    constexpr std::size_t GROVE_WILD_GROWTHS = 2;
    // Its options: Deep Roots (the extra ones 20% more), Fourfold Grove (up to 4), Regrowth's Root (Regrowth on their
    // Rejuvenation grows it), Nourishing Grove (Nourish 8% more a Rejuvenation), Thorned Grove (their Thorns on the
    // ally: the extra ones 25% more); Wild Seeding (Wild Growth up to 4), Gentle Seeking (seeks from 90% health on),
    // Lifebound (Lifebloom's bloom grows it), Tranquil Grove (Tranquility grows it, once an ally every 8 sec), Swift
    // Grove (Nature's Swiftness: the full stack at once, spent); Verdant Swiftmend (40% a stack), Overgrowth
    // (Swiftmend on a full stack: 30% of it to up to 3 within 10 yards), Grove Shelter (a full stack shields the ally
    // for 40% of spell power, 6 sec), Rooted Touch (Healing Touch on it renews them), Innervating Grove (Innervate on
    // an ally grows their Rejuvenation there to the full stack).
    constexpr float DEEP_ROOTS = 1.2f, NOURISHING_GROVE = 0.08f, THORNED_GROVE = 1.25f, GENTLE_SEEKING_PCT = 90.0f;
    constexpr float VERDANT_SWIFTMEND = 0.4f, OVERGROWTH_SHARE = 0.3f, OVERGROWTH_RANGE = 10.0f, GROVE_SHELTER = 0.4f;
    constexpr int32 GROVE_SHELTER_MS = 6000;
    constexpr uint32 TRANQUIL_GROVE_MS = 8000;
    constexpr std::size_t WILD_SEEDING_GROWTHS = 4, OVERGROWTH_ALLIES = 3;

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

    // Iron Reckoning's tuning: Shield Block raises a 14 sec Iron Bulwark about the Hero, absorbing up to 15% of their
    // maximum health from every side (rune_power.cpp makes it 45%). Shield Slam takes 4 sec off Shield Block's
    // cooldown, Revenge 2, Devastate 1 (IRON_*_SOONER_MS), so it comes round. Each enemy the impact hits mends the Hero
    // for 2% of their maximum health, 10% at most (IRON_MEND_*: 6% and 30% with rune_power.cpp's healing). Shield Slam
    // in it releases an Iron impact once: 20% of Shield Slam's hit plus half of what the bulwark absorbed (that part at
    // most half their attack power), to every enemy within 8 yards (no limit); the bulwark stays. In the bulwark:
    // Revenge makes the impact 20% stronger, Thunder Clap reach 10 yards, Devastate 15% stronger (each once).
    constexpr float IRON_BULWARK_PCT = 15.0f, IRON_SLAM_SHARE = 0.2f, IRON_ABSORBED_SHARE = 0.5f, IRON_AP_CAP = 0.5f;
    constexpr float IRON_RANGE = 8.0f, IRON_CLAP_RANGE = 10.0f, IRON_REVENGE = 1.2f, IRON_DEVASTATE = 1.15f;
    constexpr uint32 IRON_BULWARK_MS = 14000;
    constexpr int32 IRON_SLAM_SOONER_MS = 4000, IRON_REVENGE_SOONER_MS = 2000, IRON_DEVASTATE_SOONER_MS = 1000;
    constexpr float IRON_MEND_PCT = 2.0f, IRON_MEND_MOST_PCT = 10.0f;
    // Its options: Crushing Reprisal (30% more), Wide Reckoning (30% more to every enemy past the first), Immovable
    // (released as the bulwark ends instead, 125%), Shockwave Reckoning (Shockwave in it releases it once more, 60%),
    // Concussive Reckoning (Concussion Blow in it: its first target 25% of attack power more); Retaliation (Revenge
    // 40%), Shaking Ground (after Thunder Clap, 12 yards), Sundering Force (Devastate 30%), Vengeful Devastation
    // (Devastate in it: the next Revenge 20% more), Rending Impact (their Rend target: 30% of it over 6 sec); Fortified
    // Bulwark (20% more), Shielded Advance (Shield Slam: 20% faster and 3% of maximum health absorbed, 4 sec),
    // Commanding Force (60% more threat), Last Bastion (Last Stand on them: 5% more of maximum health), Wall of Iron
    // (the impact heals them 2% of maximum health, 5% under Shield Wall, 10 sec apart).
    constexpr float CRUSHING_REPRISAL = 1.3f, IMMOVABLE_MORE = 1.25f, SHOCKWAVE_RECKONING = 0.6f, CONCUSSIVE_AP = 0.25f;
    constexpr float RETALIATION = 1.4f, SHAKING_GROUND_RANGE = 12.0f, SUNDERING_FORCE = 1.3f, VENGEFUL_REVENGE = 1.2f;
    constexpr float RENDING_IMPACT_SHARE = 0.3f, FORTIFIED_BULWARK = 1.2f, SHIELDED_ADVANCE_PCT = 3.0f;
    constexpr float IRON_COMMANDING_THREAT = 0.6f, LAST_BASTION_PCT = 5.0f;
    constexpr float WALL_OF_IRON_PCT = 2.0f, WALL_OF_IRON_WALL = 5.0f;
    constexpr int32 RENDING_IMPACT_MS = 6000, SHIELDED_ADVANCE_MS = 4000;
    constexpr uint32 WALL_OF_IRON_EVERY_MS = 10000;
    constexpr float WIDE_RECKONING = 1.3f;

    // The Sworn Aegis's modifiers: slot (0 Burden, 1 Aegis, 2 Vow) x 5 + choice.
    enum SwornModifier : uint8
    {
        MOD_HEAVY_OATH, MOD_MARTYRS_RESOLVE, MOD_SHIELD_OF_GRACE, MOD_CONSECRATED_BURDEN, MOD_JUDGED_BURDEN,
        MOD_LASTING_AEGIS, MOD_BULWARK_OF_FAITH, MOD_SHARED_AEGIS, MOD_RIGHTEOUS_ECHO, MOD_AVENGERS_RETURN,
        MOD_HAND_OF_THE_SWORN, MOD_DIVINE_GUARDIAN, MOD_RIGHTEOUS_INTERCESSION, MOD_SANCTIFIED_OATH, MOD_UNBROKEN_VOW,
    };

    // The Sworn Aegis's tuning (60_SwornAegis.md). While Holy Shield is on the Hero, the Oath takes 10% of the damage
    // each party member within 30 yards takes onto them. Burden builds from what the Hero takes: 25% of what their
    // target deals them, 3% of what other enemies deal, all they take for their party (the Oath, Hand of Sacrifice); up
    // to their maximum health. Avenger's Shield strikes each enemy it hits for 10% of the Burden as Holy damage, then
    // wards the Hero for 50% of it and each party member within 30 yards for 2.5%, 15 sec, added to what is left; the
    // Burden empties. Hammer of the Righteous and Shield of Righteousness: 3 sec off Avenger's Shield. Hand of
    // Sacrifice's ally is Sworn (their next ward twice as large); Righteous Defense adds 3% of maximum health, 1% for
    // each enemy attacking its ally; in Divine Protection the Burden gathers twice as fast. Every share of a ward or a
    // heal here is the one before rune power (rune_power.cpp makes it 3 times).
    constexpr float OATH_PCT = 10.0f, OATH_RANGE = 30.0f, BURDEN_TARGET = 0.25f, BURDEN_OTHERS = 0.03f;
    constexpr float AEGIS_STRIKE_SHARE = 0.10f, AEGIS_SELF_SHARE = 0.50f, AEGIS_PARTY_SHARE = 0.025f;
    constexpr float SWORN_MORE = 2.0f, DEFENSE_PCT = 3.0f, DEFENSE_PER_ENEMY_PCT = 1.0f, PROTECTION_GATHER = 2.0f;
    constexpr int32 AEGIS_MS = 15000, AEGIS_SOONER_MS = 3000;
    constexpr uint32 OATH_CHECK_MS = 1000;
    constexpr std::size_t DEFENSE_MOST_ENEMIES = 3;
    // Its options: Heavy Oath (15%, its Burden 125%), Martyr's Resolve (the target 33%), Shield of Grace (a block 0.5%
    // of maximum health), Consecrated Burden (a Consecration tick 0.25% an enemy, 1% at most), Judged Burden (a
    // Judgement 5%); Lasting Aegis (22 sec, 5% more), Bulwark of Faith (the Hero's 7% larger, the party's half),
    // Shared Aegis (the party's twice), Righteous Echo (Hammer of the Righteous adds 1.5% of maximum health to every
    // ward holding), Avenger's Return (2 more enemies, the strike 60% more); Hand of the Sworn (Hand of Sacrifice 1
    // min sooner, 50% more Burden in it), Divine Guardian (Divine Protection 1 min sooner, each party member a ward of
    // 5% of maximum health, three times as fast), Righteous Intercession (Righteous Defense 5%, its target 6% less for
    // 6 sec), Sanctified Oath (the Oath's damage 35% lower, its Burden whole), Unbroken Vow (the Hero's ward used up:
    // 3% of maximum health healed).
    constexpr float HEAVY_OATH_PCT = 15.0f, HEAVY_OATH_GATHER = 1.25f, MARTYRS_TARGET = 0.33f, GRACE_PCT = 0.5f;
    constexpr float CONSECRATED_PCT = 0.25f, CONSECRATED_MOST_PCT = 1.0f, JUDGED_PCT = 5.0f, LASTING_MORE = 1.05f;
    constexpr float BULWARK_SELF = 1.07f, BULWARK_PARTY = 0.5f, SHARED_PARTY = 2.0f, ECHO_PCT = 1.5f;
    constexpr float RETURN_STRIKE = 1.6f, SWORN_HAND_GATHER = 1.5f, GUARDIAN_WARD_PCT = 5.0f, GUARDIAN_GATHER = 3.0f;
    constexpr float INTERCESSION_PCT = 5.0f, INTERCESSION_LESS = 0.94f, SANCTIFIED_LESS = 0.65f, VOW_PCT = 3.0f;
    constexpr float AVENGERS_RETURN_RANGE = 10.0f;
    constexpr int32 LASTING_MS = 22000, INTERCESSION_MS = 6000, HAND_SOONER_MS = 60000, GUARDIAN_SOONER_MS = 60000;
    constexpr std::size_t RETURN_MORE = 2;

    // The Ashen Pyre's modifiers: slot (0 Kindling, 1 Collapse, 2 Ash) x 5 + choice.
    enum PyreModifier : uint8
    {
        MOD_DRY_TINDER, MOD_DEEP_PYRE, MOD_SEARING_KINDLING, MOD_SMOLDERING_BRAND, MOD_DOOM_KINDLING,
        MOD_CATACLYSM, MOD_WILDFIRE, MOD_UPDRAFT, MOD_CHAOS_COLLAPSE, MOD_REKINDLE,
        MOD_SMOLDERING_ASH, MOD_SOUL_ASH, MOD_RAIN_OF_ASH, MOD_KINDLED_SOUL, MOD_ASHEN_BRAND,
    };

    // The Ashen Pyre's tuning (61_AshenPyre.md). Immolate raises the Pyre on its enemy while it lasts (one: Immolate
    // elsewhere moves it, Cinders and all). Incinerate or Shadow Bolt on it adds a Cinder (5 at most). Every 2 sec it
    // burns its enemy for 5% of the Hero's spell power a Cinder. Conflagrate there collapses it: 50% of spell power and
    // 40% a Cinder to it, 30% of that to up to 4 other enemies within 8 yards; the Cinders spent, the Immolate kept.
    // Chaos Bolt there adds 2, Soul Fire 3; Shadowburn collapses it at 70%.
    constexpr uint8 CINDERS_MOST = 5, CHAOS_CINDERS = 2, SOUL_FIRE_CINDERS = 3;
    constexpr float PYRE_BURN_POWER = 0.05f, COLLAPSE_BASE = 0.5f, COLLAPSE_PER_CINDER = 0.4f, COLLAPSE_SPLASH = 0.3f;
    constexpr float COLLAPSE_RANGE = 8.0f, SHADOWBURN_COLLAPSE = 0.7f;
    constexpr uint32 PYRE_BURN_MS = 2000;
    constexpr std::size_t COLLAPSE_OTHERS = 4;
    // Its options: Dry Tinder (a critical Incinerate or Shadow Bolt 2), Deep Pyre (8), Searing Kindling (Searing Pain
    // 2), Smoldering Brand (an Immolate tick 1), Doom Kindling (their Curse of Doom there: the burn twice as hard);
    // Cataclysm (35% more to the Pyre's enemy), Wildfire (the others 60%), Updraft (the next 3 Incinerates or Shadow
    // Bolts 30% faster), Chaos Collapse (Chaos Bolt collapses it at 60%, the Cinders kept, and adds 1), Rekindle (2
    // kept); Smoldering Ash (45% of the collapse again over 6 sec on each enemy struck), Soul Ash (1.2 sec off the next
    // Soul Fire within 10 sec a Cinder spent), Rain of Ash (6 sec at the Pyre: 10% of spell power a second to up to 5
    // within 8 yards), Kindled Soul (5% more Fire damage a Cinder spent for 10 sec, 25% at most), Ashen Brand
    // (Conflagrate and their Immolate 40% more on the Pyre's enemy).
    constexpr uint8 DEEP_PYRE_MOST = 8, TINDER_CINDERS = 2, SEARING_CINDERS = 2, REKINDLE_KEPT = 2;
    constexpr float DOOM_KINDLING = 2.0f, CATACLYSM_MORE = 1.35f, WILDFIRE_SPLASH = 0.6f, CHAOS_COLLAPSE = 0.6f;
    constexpr float SMOLDERING_SHARE = 0.45f, SOUL_ASH_MS_PER_CINDER = 1200.0f, RAIN_OF_ASH_POWER = 0.1f;
    constexpr float RAIN_OF_ASH_RADIUS = 8.0f, KINDLED_PER_CINDER = 5.0f, KINDLED_MOST = 25.0f, ASHEN_BRAND = 1.4f;
    constexpr int32 SMOLDERING_MS = 6000, SOUL_ASH_MS = 10000, KINDLED_MS = 10000;
    constexpr uint32 RAIN_OF_ASH_MS = 6000, RAIN_OF_ASH_TICK_MS = 1000;
    constexpr std::size_t RAIN_OF_ASH_TARGETS = 5;

    // The Silver Aegis's modifiers: slot (0 Ward, 1 Vigil, 2 Penance) x 5 + choice.
    enum SilverModifier : uint8
    {
        MOD_TEMPERED_WARD, MOD_HALLOWED_WARD, MOD_RENEWED_WARD, MOD_BINDING_WARD, MOD_MENDING_WARD,
        MOD_STEADFAST_VIGIL, MOD_DEEP_VIGIL, MOD_ECHOING_VIGIL, MOD_MENDING_VIGIL, MOD_SUPPRESSING_VIGIL,
        MOD_RADIANT_PENANCE, MOD_SWIFT_PENANCE, MOD_MENDING_PENANCE, MOD_GREATER_AEGIS, MOD_PRAYER_OF_SHIELDING,
    };

    // The Silver Aegis's tuning (62_SilverAegis.md). Power Word: Shield also lays a Silver Ward of 120% of the Hero's
    // spell power (RuneHealing) for 15 sec, added to what is left of the last, 400% at most. Each of their shields
    // that breaks gives a Vigil (10 at most). Penance's channel ending spends every Vigil in a Silver Nova: its target
    // and the 4 allies nearest it each a Ward of 50% of spell power a Vigil (the Nova's Wards give none). Flash Heal
    // or Binding Heal on an ally under Weakened Soul: a 50% Ward; Pain Suppression fills the Vigils and lays 300%;
    // Renew on a Warded ally keeps the Ward 15 sec longer. Every share is a third (RUNE_THIRD): rune power triples it.
    constexpr float WARD_PWS = 1.2f * RUNE_THIRD, WARD_MOST = 4.0f * RUNE_THIRD, NOVA_PER_VIGIL = 0.5f * RUNE_THIRD;
    constexpr float WARD_FLASH = 0.5f * RUNE_THIRD, WARD_SUPPRESSION = 3.0f * RUNE_THIRD, NOVA_RANGE = 30.0f;
    constexpr int32 SILVER_WARD_MS = 15000, RENEW_KEEPS_MS = 15000;
    constexpr uint8 VIGIL_MOST = 10;
    constexpr std::size_t NOVA_ALLIES = 5;
    // Its options: Tempered Ward (40% more), Hallowed Ward (a Ward breaking heals its ally for 30% of its size),
    // Renewed Ward (Renew lays 100%), Binding Ward (Binding Heal 25% on its ally and the Hero), Mending Ward (each
    // Prayer of Mending jump 40%); Steadfast Vigil (a Vigil at half too), Deep Vigil (the Nova's Wards 4% stronger a
    // Vigil), Echoing Vigil (the Nova's Wards half a Vigil each), Mending Vigil (Prayer of Mending's first 3 jumps a
    // Vigil each), Suppressing Vigil (Pain Suppression's cooldown 45 sec); Radiant Penance (30% stronger), Swift
    // Penance (8 sec), Mending Penance (the Nova heals 25% of its Ward), Greater Aegis (Greater Heal spends them: 260%
    // a Vigil on its ally), Prayer of Shielding (Prayer of Healing spends them as a Nova 30% stronger).
    constexpr float TEMPERED_WARD = 1.4f, HALLOWED_SHARE = 0.3f, RENEWED_WARD = 1.0f * RUNE_THIRD;
    constexpr float BINDING_WARD = 0.25f * RUNE_THIRD, MENDING_WARD = 0.4f * RUNE_THIRD, DEEP_VIGIL_PER = 0.04f;
    constexpr float ECHOING_VIGIL = 0.5f, RADIANT_PENANCE = 1.3f, MENDING_PENANCE_SHARE = 0.25f;
    constexpr float GREATER_AEGIS_PER = 2.6f * RUNE_THIRD, PRAYER_OF_SHIELDING = 1.3f;
    constexpr int32 SUPPRESSING_SOONER_MS = 135000, SWIFT_PENANCE_SOONER_MS = 4000;
    constexpr uint8 MENDING_VIGILS = 3;

    // The Soul Reliquary's modifiers: slot (0 Harvest, 1 Reliquary, 2 Feast) x 5 + choice.
    enum ReliquaryModifier : uint8
    {
        MOD_RENDING_SHEAR, MOD_SEARING_HARVEST, MOD_CHAINED_SOULS, MOD_BRANDED_HARVEST, MOD_GLAIVE_HARVEST,
        MOD_DEEP_RELIQUARY, MOD_RIPENED_SOULS, MOD_SOUL_WARD, MOD_DEMONIC_RELIQUARY, MOD_BLURRED_RELIQUARY,
        MOD_GORGE, MOD_LINGERING_FEAST, MOD_VOLATILE_SOULS, MOD_BULWARK_OF_SOULS, MOD_SPIKED_FEAST,
    };

    // The Soul Reliquary's tuning (64_SoulReliquary.md). Shear shatters a Soul Fragment from its target; Immolation
    // Aura one from each enemy it burns at its first pulse and its last. Up to 10 circle the Hero, each 30 sec (past 10
    // the oldest is lost). Soul Cleave consumes every one: each heals 2% of maximum health. Demon Spikes consumes up to
    // 3 so; Spirit Bomb every one for 8% of attack power as Fire to each enemy it hits and half a fragment's heal; Soul
    // Barrier every one into a barrier of 2% of maximum health each. Shares before rune power (heals and shields 3
    // times, the Fire twice).
    constexpr uint8 FRAGMENTS_MOST = 10, SPIKES_FRAGMENTS = 3;
    constexpr float FRAGMENT_PCT = 2.0f, SOUL_BURST_AP = 0.08f, BOMB_HEAL_SHARE = 0.5f, BARRIER_PCT = 2.0f;
    constexpr float SPIRIT_BOMB_RANGE = 8.0f;
    constexpr uint32 FRAGMENT_MS = 30000;
    // Its options: Rending Shear (35% a second), Searing Harvest (the middle pulse: 2 from the target, 1 from each
    // other), Chained Souls (Sigil of Chains 30 sec sooner; its pull 3 from the target, 1 from each other), Branded
    // Harvest (Fiery Brand 30 sec sooner; a hit on the branded enemy 1, once a sec), Glaive Harvest (each enemy Throw
    // Glaive hits 1); Deep Reliquary (15), Ripened Souls (circled 4 sec or more: 30% more), Soul Ward (4 or more: 5%
    // less damage taken), Demonic Reliquary (in Fel Metamorphosis 35% more, Shear one more), Blurred Reliquary (Blur
    // consumes every one into an absorb of 3% each, 10 sec); Gorge (Soul Cleave's 20% more), Lingering Feast (each also
    // 0.6% over 6 sec), Volatile Souls (Spirit Bomb 14% of attack power each, 110% of a fragment's heal), Bulwark of
    // Souls (Soul Barrier 10 sec sooner, 2.5% each), Spiked Feast (Demon Spikes up to 5, 20% more).
    constexpr uint8 DEEP_RELIQUARY_MOST = 15, SEARING_FROM_TARGET = 2, CHAINED_FROM_TARGET = 3, SPIKED_FRAGMENTS = 5;
    constexpr uint8 SOUL_WARD_AT = 4;
    constexpr float RENDING_SHEAR_CHANCE = 35.0f, RIPENED_MORE = 1.3f, DEMONIC_RELIQUARY_MORE = 1.35f;
    constexpr float BLURRED_PCT = 3.0f, GORGE_MORE = 1.2f, LINGERING_FEAST_PCT = 0.6f, VOLATILE_AP = 0.14f;
    constexpr float VOLATILE_HEAL_SHARE = 1.1f, BULWARK_OF_SOULS_PCT = 2.5f, SPIKED_MORE = 1.2f;
    constexpr uint32 RIPENED_MS = 4000, BRANDED_EVERY_MS = 1000;
    constexpr int32 BLURRED_MS = 10000, LINGERING_FEAST_MS = 6000;
    constexpr int32 CHAINED_SOONER_MS = 30000, BRANDED_SOONER_MS = 30000, BULWARK_SOONER_MS = 10000;

    // The Thousand Whispers's modifiers: slot (0 Whispers, 1 Tide, 2 Madness) x 5 + choice.
    enum WhisperModifier : uint8
    {
        MOD_RESTLESS_WHISPERS, MOD_VAMPIRIC_WHISPERS, MOD_PLAGUE_WHISPERS, MOD_ECHOING_WHISPERS, MOD_SEARING_WHISPERS,
        MOD_CRASHING_TIDE, MOD_UNDERTOW, MOD_DEATHLY_TIDE, MOD_RISING_TIDE, MOD_TIDE_OF_PAIN,
        MOD_LINGERING_MADNESS, MOD_SHADOWY_APPARITIONS, MOD_DEVOURING_MADNESS, MOD_SEARING_MADNESS, MOD_ECHOING_TIDE,
    };

    // The Thousand Whispers's tuning (65_ThousandWhispers.md). Each tick of the Hero's Shadow Word: Pain adds a
    // Whisper to its enemy (5 at most); each Mind Sear tick one to every enemy it strikes, and their Shadow Word: Pain
    // to those without it; each Mind Flay tick one to its target. Mind Blast (and Shadow Word: Death) unleashes the
    // Psychic Tide at its target: every enemy within 10 yards with the Hero's Whispers takes 16% of their Shadow spell
    // power a Whisper, the target 60% more; the Whispers spent.
    constexpr uint8 WHISPERS_MOST = 5;
    constexpr float TIDE_PER_WHISPER = 0.16f, TIDE_CENTER = 1.6f, TIDE_RANGE = 10.0f;
    // Its options: Restless Whispers (8), Vampiric Whispers (a Vampiric Touch tick one to every enemy within 10 yards
    // of its enemy), Plague Whispers (a Devouring Plague tick 2, its ticks 25% more), Echoing Whispers (a Tide leaves
    // 2), Searing Whispers (Mind Sear also strikes its own target for half a tick, and a Whisper there); Crashing Tide
    // (30% more), Undertow (struck: 10% more of the Hero's Shadow damage for 8 sec), Deathly Tide (Shadow Word: Death
    // counts each Whisper twice), Rising Tide (0.5 sec off Mind Blast an enemy struck, 2.5 at most), Tide of Pain
    // (renews their Shadow Word: Pain on each struck, 15% more); Lingering Madness (40% of it again over 6 sec),
    // Shadowy Apparitions (an enemy struck with 3 or more: 30% of spell power at another enemy), Devouring Madness
    // (their Devouring Plague on those without it, 20% more on those with it), Searing Madness (Mind Sear 35% more for
    // 5 sec), Echoing Tide (2 sec on: 35% of it again on each).
    constexpr uint8 RESTLESS_MOST = 8, PLAGUE_WHISPERS = 2, ECHOING_KEPT = 2, APPARITION_AT = 3;
    constexpr float PLAGUE_MORE = 1.25f, SEARING_HALF = 0.5f, CRASHING_TIDE = 1.3f, UNDERTOW_MORE = 1.1f;
    constexpr float DEATHLY_TIDE = 2.0f, PAIN_TIDE = 1.15f, LINGERING_MADNESS_SHARE = 0.4f, APPARITION_POWER = 0.3f;
    constexpr float DEVOURING_MADNESS = 1.2f, SEARING_MADNESS = 1.35f, ECHOING_TIDE_SHARE = 0.35f;
    constexpr float APPARITION_RANGE = 20.0f;
    constexpr int32 UNDERTOW_MS = 8000, LINGERING_MADNESS_MS = 6000, SEARING_MADNESS_MS = 5000;
    constexpr int32 RISING_PER_ENEMY_MS = 500, RISING_MOST_MS = 2500;
    constexpr Milliseconds ECHOING_TIDE_DELAY = 2s;

    // The Seraphic Form's modifiers: slot (0 Radiance, 1 Wings, 2 Flare) x 5 + choice.
    enum SeraphModifier : uint8
    {
        MOD_SEARING_HALO, MOD_CIRCLE_OF_RADIANCE, MOD_VERDANT_RADIANCE, MOD_MENDING_FEATHERS, MOD_SWIFT_ASCENT,
        MOD_WIDE_WINGS, MOD_ANCESTRAL_SERAPH, MOD_RENEWING_BLESSING, MOD_VERDANT_WINGS, MOD_RADIANT_PRESENCE,
        MOD_BLINDING_FLARE, MOD_ASCENSION, MOD_GUARDIAN_FLARE, MOD_REJUVENATING_FLARE, MOD_PRAYER_OF_LIGHT,
    };

    // The Seraphic Form's tuning (66_SeraphicForm.md, the user's five effects as written, and the loop). The form: the
    // Hero's healing 15% more (the rune's aura, multiplied with the Healer role's). A critical heal: a 50% chance to
    // heal up to 3 other injured allies within 15 yards of its target for 10% of it (Wings of the Light); the
    // lowest-health party member within 40 yards healed for 30% of it (Guardian's Blessing); a Radiance (5 at most).
    // Every 5 sec each party member within 40 yards healed for 2% of their maximum health (Divine Presence). Seraphic
    // Flare (Guardian Spirit's place) spends the Radiance: its target and the 4 injured allies nearest it healed for
    // 30% of spell power (RuneHealing) a Radiance. A party member within 40 yards (not the Hero) who would die is
    // healed for 50% of their maximum health instead, once every 5 min for the whole party (Guardian Seraph). Every
    // share is a third (RUNE_THIRD): rune power triples it.
    constexpr float WINGS_CHANCE = 50.0f, WINGS_SHARE = 0.10f * RUNE_THIRD, WINGS_RANGE = 15.0f;
    constexpr float BLESSING_SHARE = 0.30f * RUNE_THIRD, BLESSING_RANGE = 40.0f, PRESENCE_PCT = 2.0f * RUNE_THIRD;
    constexpr float FLARE_PER_RADIANCE = 0.30f * RUNE_THIRD, FLARE_RANGE = 30.0f, SERAPH_SAVE_PCT = 50.0f * RUNE_THIRD;
    constexpr float SERAPH_RANGE = 40.0f, SERAPH_CRIT = 1.5f;
    constexpr uint8 RADIANCE_MOST = 5;
    constexpr std::size_t WINGS_ALLIES = 3, FLARE_ALLIES = 5;
    constexpr uint32 PRESENCE_EVERY_MS = 5000;
    constexpr int32 SERAPH_RECHARGE_MS = 300000;
    // Its options: Searing Halo (heals 5% more crit), Circle of Radiance (Circle of Healing 20% more, a crit 2),
    // Verdant Radiance (Rejuvenation's ticks can crit, half a Radiance each), Mending Feathers (Prayer of Mending's 2nd
    // and 4th jump a Radiance), Swift Ascent (Swiftmend always crits, and gives 2); Wide Wings (always, 4 allies),
    // Ancestral Seraph (the Blessing their Ancestral Awakening's share more), Renewing Blessing (40%: their Renew on
    // the Blessing's ally without it), Verdant Wings (35% on allies with their Rejuvenation), Radiant Presence (every 3
    // sec, can crit, half a Radiance a crit); Blinding Flare (40% more), Ascension (50% more crit), Guardian Flare (its
    // target takes 40% more of their healing for 10 sec, 10 sec off Guardian Seraph), Rejuvenating Flare (a 9 sec
    // Rejuvenation on each ally it heals without one), Prayer of Light (Prayer of Healing spends them as a Flare 25%
    // stronger).
    constexpr float CIRCLE_OF_RADIANCE = 1.2f, VERDANT_RADIANCE = 0.5f, VERDANT_WINGS_SHARE = 0.35f * RUNE_THIRD;
    constexpr float RENEWING_BLESSING_CHANCE = 40.0f, RADIANT_PRESENCE = 0.5f, BLINDING_FLARE = 1.4f;
    constexpr float ASCENSION_CRIT = 50.0f, GUARDIAN_FLARE_MORE = 1.4f, PRAYER_OF_LIGHT = 1.25f;
    constexpr std::size_t WIDE_WINGS_ALLIES = 4;
    constexpr uint32 RADIANT_PRESENCE_EVERY_MS = 3000;
    constexpr int32 GUARDIAN_FLARE_MS = 10000, GUARDIAN_FLARE_SOONER_MS = 10000, REJUVENATING_FLARE_MS = 9000;
    constexpr uint32 TREE_OF_LIFE_DISPLAY = 864;    // SpellShapeshiftForm.dbc: Tree of Life Form's model

    // The Hollow Congregation's modifiers (its Extended Options, a redesign): slot (0 Congregation, 1 Sermon, 2
    // Command) x 5 + choice. The Sermon's first three are the ones it had; the other two slots are new (their picks
    // reset: titan_runes_zz_extended_reset.sql).
    enum HollowModifier : uint8
    {
        MOD_FOLLOWING_SHADOWS, MOD_HAUNTED_GROUND, MOD_POSSESSION, MOD_PLAGUE_SERMON, MOD_MOONLIT_CONGREGATION,
        MOD_UNISON, MOD_DISSONANCE, MOD_ACCUSATION, MOD_DEVOURING_COMMAND, MOD_FROSTBOUND_SERMON,
        MOD_LAST_WORD, MOD_PROCESSION, MOD_SILENT_WITNESS, MOD_FEEDING_THE_VOID, MOD_RENEWED_WITNESS,
    };

    // The Hollow Congregation's tuning: an echo's channel ticks for 40% of the Hero's Mind Flay tick; a barrage is 3
    // bolts each, 0.4 sec apart, 60% of a tick each.
    constexpr uint32 HOLLOW_ECHO_MS = 10000, BARRAGE_SPACING_MS = 400;
    constexpr std::size_t MAX_HOLLOW_ECHOES = 3;
    constexpr uint32 BARRAGE_BOLTS = 3;
    constexpr float HOLLOW_SHARE = 0.4f, BARRAGE_SHARE = 0.6f, UNISON_BARRAGE = 1.2f, SCREAM_SHARE = 1.5f;
    constexpr float HOLLOW_RANGE = 40.0f, SCREAM_WIDTH = 2.0f;
    constexpr float LAST_WORD_TICKS = 3.0f;
    constexpr std::size_t SCREAM_TARGETS = 5;
    // The Extended Options: each distinct damage over time of the Hero's on an echo's target, 5% more (5 at most).
    // Its interactions: a barrage ending on their Shadow Word: Pain target leaves a patch, 10% of spell power a
    // second to up to 3 enemies for 3 sec (renewed); one barrage bolt of each echo also strikes another of their
    // Corruption targets within 8 yards for half. New options: Following Shadows 15% more (the echoes follow the
    // Hero), Haunted Ground 20% more and 10 yards farther (they stay), Possession 20% more (each keeps to and follows
    // its own target), Plague Sermon (barrage bolts on their Corruption target 20% more), Moonlit Congregation (a
    // channel on their Moonfire target: 10% of spell power as Arcane), Devouring Command (Shadow Bolt: an echo to its
    // target, a 30% hit, 8 sec apart), Frostbound Sermon (Frostbolt on an echo's target: its next barrage strikes one
    // more within 8 yards for half), Procession (Mind Blast: the echoes beside its target, the first bolt 30% more),
    // Silent Witness (the Hero moving: 25% more), Feeding the Void (their Drain Soul on the target: 20% more),
    // Renewed Witness (a barrage done in their Renew: 30% of spell power healed, 8 sec apart).
    constexpr uint32 PATCH_MS = 3000, PATCH_TICK_MS = 1000, DEVOURING_EVERY_MS = 8000, WITNESS_EVERY_MS = 8000;
    constexpr float DOT_STEP = 0.05f, PATCH_POWER = 0.1f, CORRUPTION_SHARE = 0.5f, SPLIT_RANGE_HOLLOW = 8.0f;
    constexpr float FOLLOWING = 1.15f, HAUNTED = 1.2f, HAUNTED_RANGE = 10.0f, POSSESSION = 1.2f, PLAGUE_SERMON = 1.2f;
    constexpr float MOONLIT_POWER = 0.1f, DEVOURING_POWER = 0.3f, FROSTBOUND_SHARE = 0.5f, PROCESSION = 1.3f;
    constexpr float SILENT_WITNESS = 1.25f, FEEDING = 1.2f, WITNESS_POWER = 0.3f, PATCH_RADIUS = 6.0f;
    constexpr std::size_t MAX_DOTS = 5, PATCH_TARGETS = 3;

    // The Shattered Sun's modifiers: slot (0 Formation, 1 Fracture, 2 Collapse) x 3 + choice.
    enum SunModifier : uint8
    {
        MOD_TWIN_SUNS, MOD_ORBITING_SUN, MOD_SOLAR_ANCHOR, MOD_LUNAR_SHARD, MOD_STORM_SHARD,
        MOD_SPLINTERSTORM, MOD_SOLAR_LANCE, MOD_SCALDING_GROUND, MOD_FROZEN_FLASH, MOD_FLAME_BURST,
        MOD_IMPLOSION, MOD_CHAIN_REACTION, MOD_SECOND_SUNRISE, MOD_SHATTERING_LANCE, MOD_ICY_SHELTER,
    };

    // The Shattered Sun's tuning (its Extended Options, a redesign): Fireball (the Hero's own) embeds a Sunshard in
    // its target for 10 sec, in 2 enemies at most (a new one replaces the oldest). Frostbolt on a shard fractures it:
    // 45% of the Hero's Fire and Frost spell power (SunPower) to the host, 25% to up to 4 enemies within 6 yards of
    // it, and the host's Broken Core (8 sec): their next Fireball there collapses it for 40%. Ice Lance on a Broken
    // Core: 20% as Frost, once a Core; a fracture on their Flame Shock target makes it 2 sec longer (6 sec an
    // application).
    constexpr std::size_t SHARD_HOSTS = 2, TWIN_HOSTS = 3, FRACTURE_TARGETS = 4, SUN_TARGETS = 5;
    constexpr int32 SUNSHARD_MS = 10000, BROKEN_CORE_MS = 8000, SUN_FLAME_MS = 2000, SUN_FLAME_MOST_MS = 6000;
    constexpr float FRACTURE_HOST = 0.45f, FRACTURE_SPLASH = 0.25f, FRACTURE_RADIUS = 6.0f, COLLAPSE_POWER = 0.4f;
    constexpr float CORE_LANCE_POWER = 0.2f;
    // Its options: Twin Suns (3 hosts, the host 15% more), Orbiting Sun (their enemy within 15 yards 40% of the
    // host's), Solar Anchor (the shard stays where its host stood, 10 sec: Frostbolt on any enemy within 6 yards of
    // it fractures it, the host 20% more), Lunar Shard (Fireball on their Moonfire target: 25% as Arcane to the
    // host), Storm Shard (Lightning Bolt embeds one too, 8 sec apart: 20% as Nature to the host); Splinterstorm (a
    // 12 yard cone away from the Hero as well, up to 4 others half the host's), Solar Lance (up to 3 behind the host
    // within 15 yards, 60% of the host's), Scalding Ground (6 yards, 4 sec, 10% a second to up to 5), Frozen Flash
    // (Ice Lance fractures too, 8 sec apart), Flame Burst (their Flame Shock spread to one enemy within 8 yards, 8 sec
    // apart); Implosion (the collapse 50% more), Chain Reaction (the collapse fractures one shard within 8 yards at
    // half), Second Sunrise (1 sec later half the collapse again on the host and 2 within 6 yards), Shattering Lance
    // (Ice Lance's Core hit 35%, the next Fireball 15% quicker for 6 sec), Icy Shelter (a collapse with Ice Barrier
    // up: 40% as a 6 sec absorb, 12 sec apart).
    constexpr float TWIN_SUNS = 1.15f, ORBITING_SHARE = 0.4f, ORBITING_RANGE = 15.0f, SOLAR_ANCHOR = 1.2f;
    constexpr float ANCHOR_REACH = 6.0f, LUNAR_POWER = 0.25f, STORM_SHARD_POWER = 0.2f, SPLINTER_RANGE = 12.0f;
    constexpr float SPLINTER_SHARE = 0.5f, SPLINTER_HALF_ARC = float(M_PI) / 4, SOLAR_LANCE_RANGE = 15.0f;
    constexpr float SOLAR_LANCE_SHARE = 0.6f, SOLAR_LANCE_HALF_WIDTH = 2.0f;
    constexpr float SCALDING_RADIUS = 6.0f, SCALDING_POWER = 0.1f;
    constexpr float FLAME_BURST_RANGE = 8.0f, IMPLOSION = 1.5f, CHAIN_RADIUS = 8.0f, CHAIN_SHARE = 0.5f;
    constexpr float SUNRISE_SHARE = 0.5f, SUNRISE_RADIUS = 6.0f, SHATTERING_LANCE_POWER = 0.35f;
    constexpr float ICY_SHELTER_POWER = 0.4f;
    constexpr std::size_t SOLAR_LANCE_TARGETS = 3, SUNRISE_TARGETS = 2;
    constexpr uint32 SCALDING_MS = 4000, SUNRISE_DELAY_MS = 1000, STORM_SHARD_EVERY_MS = 8000;
    constexpr uint32 FROZEN_FLASH_EVERY_MS = 8000, FLAME_BURST_EVERY_MS = 8000, ICY_SHELTER_EVERY_MS = 12000;
    constexpr int32 ICY_SHELTER_MS = 6000;

    // The Spectral Blade's modifiers (its Extended Options): slot (0 Execution Style, 1 Timing, 2 Aftermath) x 5 +
    // choice; each slot's first three are the ones it had (Quick Death is Fatal Opening now, Patient Killer Perfect
    // Ambush; Marked for Murder raises the Backstab mark).
    enum BladeModifier : uint8
    {
        MOD_EXECUTIONER, MOD_THOUSAND_CUTS, MOD_SHADOW_CLEAVE, MOD_FROST_PHANTOM, MOD_FLAME_PHANTOM,
        MOD_FATAL_OPENING, MOD_PERFECT_AMBUSH, MOD_OPEN_WOUND, MOD_MARKED_EXECUTION, MOD_CORRUPTED_BLADE,
        MOD_DEATH_FOLLOWS, MOD_VANISHING_ACT, MOD_MARKED_FOR_MURDER, MOD_RESTORING_PHANTOM, MOD_BLEEDING_FOLLOW,
    };

    // The Spectral Blade's tuning: Eviscerate's phantom strikes for twice its damage, 0.6 sec later; it cannot crit
    // and triggers nothing (a spell of its own). Each phantom's strike: Phantom Rush, Energy regenerating twice as
    // fast for 4 sec (its own spell data).
    constexpr uint32 PHANTOM_RUSH_MS = 4000;
    constexpr float PHANTOM_SHARE = 2.0f, EXECUTIONER = 1.4f, THOUSAND_CUTS = 1.15f, CLEAVE_SHARE = 0.5f;
    constexpr float PATIENT_KILLER = 1.4f, OPEN_WOUND = 1.2f;
    constexpr float CLEAVE_RADIUS = 8.0f, FOLLOW_RANGE = 10.0f;
    constexpr uint32 PHANTOM_DELAY_MS = 600, QUICK_DEATH_MS = 100, PATIENT_KILLER_MS = 2000, CUT_SPACING_MS = 200;
    constexpr uint32 CUTS = 3;
    constexpr int32 OPEN_WOUND_MS = 4000, OPEN_WOUND_TICKS = 4, VANISHING_ACT_MS = 3000;
    constexpr std::size_t CLEAVE_TARGETS = 3;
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

    // The Wild Hunt's modifiers: slot (0 Spectral Beast, 1 Hunting Behavior, 2 Final Attack) x 3 + choice.
    enum HuntModifier : uint8
    {
        MOD_ALPHA_PREDATOR, MOD_PACK_RAVAGER, MOD_GHOSTFANG, MOD_MARKED_ALPHA, MOD_FROSTFANG,
        MOD_FIXED_PREY, MOD_HUNTERS_COMMAND, MOD_BLOOD_SCENT, MOD_ARCANE_HUNT, MOD_STORM_HUNT,
        MOD_FINAL_POUNCE, MOD_FRENZIED_FAREWELL, MOD_PARTING_HOWL, MOD_MARKED_FINALE, MOD_HEALING_COMPANION,
    };

    // The Wild Hunt's tuning: a Spectral Beast bites every 1.5 sec for 60% of the Hero's pet's swing, for 10 sec (a
    // Kill Command's) or 4 sec (Bestial Wrath's: one a second for 10 sec); 8 out at most. In Bestial Wrath, Kill
    // Command comes back in 5 sec.
    constexpr uint32 BEAST_MS = 10000, WRATH_BEAST_MS = 4000, WRATH_CALL_MS = 1000, WRATH_KILL_COMMAND_MS = 5000;
    constexpr std::size_t MAX_BEASTS = 8;
    constexpr uint32 BITE_MS = 1500, FAREWELL_SPACING_MS = 150;
    constexpr uint32 FAREWELL_BITES = 4;
    constexpr float BITE_SHARE = 0.6f, ALPHA_PREDATOR = 1.3f, RAVAGER_SHARE = 0.5f, GHOSTFANG_SHARE = 0.25f;
    constexpr float POUNCE = 2.0f, FAREWELL_SHARE = 0.6f, BEAST_RANGE = 40.0f, RAVAGER_RADIUS = 5.0f;
    constexpr int32 GHOSTFANG_MS = 4000;
    constexpr std::size_t RAVAGER_TARGETS = 2;
    // Its interactions and Extended Options (Unending Wrath gone): the beasts 15% more on the Hero's marked target;
    // Arcane Shot on a beast's target, its next bite 20% more (Arcane Hunt 40%; one charge, 6 sec). Marked Alpha
    // (there, one more enemy nearby for 50%), Frostfang (their Frost Fever target: 10% of ranged attack power as
    // Frost); Fixed Prey (20% more), Storm Hunt (Lightning Bolt: the beasts on its target, the next bite 20% of spell
    // power as Nature, 6 sec apart); Marked Finale (the end: 35% of ranged attack power on the marked target, 40% of
    // it to 2 nearby), Healing Companion (the end, their Mend Pet on the pet: 5% of its health, 25% of ranged attack
    // power to the prey).
    constexpr float HUNT_MARK = 1.15f, ARCANE_CHARGE = 1.2f, ARCANE_HUNT = 1.4f, MARKED_ALPHA_SHARE = 0.5f;
    constexpr float FROSTFANG_RAP = 0.1f, FIXED_PREY = 1.2f, STORM_HUNT_SP = 0.2f, MARKED_FINALE_RAP = 0.35f;
    constexpr float MARKED_FINALE_SHARE = 0.4f, COMPANION_HEAL_PCT = 5.0f, COMPANION_RAP = 0.25f;
    constexpr uint32 HUNT_CHARGE_MS = 6000, STORM_HUNT_EVERY_MS = 6000;

    // Arcane Mind's modifiers (its Extended Options): slot (0 Invocation, 1 Manifestation, 2 Adaptation) x 5 +
    // choice; each slot's first three are the ones it had.
    enum MindModifier : uint8
    {
        MOD_ACCELERATED_THOUGHT, MOD_EXPANDING_INTELLECT, MOD_PATIENT_CALCULATION, MOD_STORM_CONDUIT,
        MOD_STARFALL_EQUATION,
        MOD_FOCUSED_INTENTION, MOD_FRACTURED_THOUGHT, MOD_LINGERING_EQUATION, MOD_MISSILE_SHARDS, MOD_ARCANE_CHARGE,
        MOD_UNBOUND_MIND, MOD_MENTAL_RESERVES, MOD_OVERCLOCKED_INTELLECT, MOD_EVOCATIVE_MIND, MOD_SHOCKING_CLARITY,
    };

    // Arcane Mind's tuning: Arcane Blast grants Insight (15 sec), up to 4; at 4 or more Arcane Missiles spends it:
    // free, and 5 Insight missiles fly with it, each 40% of one of its own (the dossier's 20% made worth having).
    constexpr uint8 INSIGHT_THRESHOLD = 4, MAX_INSIGHT = 4, PATIENT_INSIGHT = 6, ACCELERATED_EVERY = 3;
    constexpr uint32 INSIGHT_MISSILES = 5, UNBOUND_SPACING_MS = 500, OVERCLOCK_SPACING_MS = 150;
    constexpr float INSIGHT_SHARE = 0.4f, PATIENT_STEP = 0.15f, FOCUSED_INTENTION = 1.4f, OVERCLOCKED = 1.2f;
    constexpr float FRACTURED_SHARE = 0.35f, FRACTURED_RADIUS = 8.0f, ARCANE_ECHO_SHARE = 0.3f;
    constexpr float RESERVES_MANA_PCT = 3.0f;
    constexpr int32 ARCANE_ECHO_MS = 6000;
    constexpr std::size_t FRACTURED_TARGETS = 2, EXPANDING_ENEMIES = 3;
    // Its interactions: Arcane Barrage spends up to 2 Insight, 15% more each and an enemy within 8 yards each for
    // 30% of its hit; an empowered channel completed makes the next Arcane Blast instant (6 sec); a Lightning Bolt
    // hit grants Insight (8 sec apart). New options: Storm Conduit 20% more (a Lightning Bolt on an enemy the Hero's
    // Arcane Blast hit in the last 15 sec), Starfall Equation (Starfire: Insight 8 sec apart, the next Arcane Blast
    // 10% more), Missile Shards (a Frostbolt in the 15 sec before: the first missile hits 2 more within 8 yards for
    // half), Arcane Charge (Arcane Explosion within 6 sec of an empowered channel: 25% of spell power to 5 within 8
    // yards), Evocative Mind (Evocation within 30 sec of one: 2% of maximum mana, 30 sec apart), Shocking Clarity
    // (with Lightning Shield: a 25%-of-spell-power Nature bolt at its target).
    constexpr uint8 BARRAGE_INSIGHT = 2;
    constexpr uint32 BOLT_INSIGHT_EVERY_MS = 8000, STARFALL_EVERY_MS = 8000, BLASTED_MS = 15000;
    constexpr uint32 SHARDS_READY_MS = 15000, ARCANE_CHARGE_MS = 6000, EVOCATIVE_AFTER_MS = 30000;
    constexpr uint32 EVOCATIVE_EVERY_MS = 30000;
    constexpr float BARRAGE_STEP = 0.15f, BARRAGE_SPLASH = 0.3f, BARRAGE_RANGE = 8.0f, STORM_CONDUIT = 1.2f;
    constexpr float SHARDS_SHARE = 0.5f, SHARDS_RADIUS = 8.0f, ARCANE_CHARGE_POWER = 0.25f;
    constexpr float ARCANE_CHARGE_RADIUS = 8.0f, EVOCATIVE_MANA_PCT = 2.0f, CLARITY_POWER = 0.25f;
    constexpr std::size_t SHARDS_TARGETS = 2, ARCANE_CHARGE_TARGETS = 5;

    // The Splintered Crown's modifiers: slot (0 Formation, 1 Flight, 2 Aftermath) x 3 + choice.
    // (Its Extended Options, a redesign: slot x 5 + choice; its picks reset, titan_runes_zz_extended_reset2.sql.)
    enum CrownModifier : uint8
    {
        MOD_GLACIAL_SPEAR, MOD_TWIN_FANGS, MOD_FROZEN_VOLLEY, MOD_HAILSTORM_CROWN, MOD_SPLINTERING_ICE,
        MOD_COLD_SNAP, MOD_BRITTLE_IMPACT, MOD_GATHERING_BLIZZARD, MOD_FROSTFIRE_FRACTURE, MOD_RUNIC_RIME,
        MOD_DEEP_FREEZE, MOD_GLACIAL_WOUND, MOD_PERMAFROST, MOD_WHITEOUT, MOD_COLD_FRONT,
    };

    // The Splintered Crown's tuning: a direct Frostbolt hit forms an Icicle (5 waiting at most), loosed 1 sec later
    // at the same victim for 30% of the Frostbolt's damage. Its options keep the dossier's ratios to an Icicle.
    constexpr uint8 MAX_ICICLES = 5, AFTERMATH_EVERY = 3, GATHERING_STACKS = 4;
    constexpr uint32 ICICLE_DELAY_MS = 1000, TWIN_SPACING_MS = 200, RIME_MS = 6000, FRACTURE_EVERY_MS = 8000;
    constexpr uint32 HAILSTORM_MS = 2000, HAILSTORM_CROWN_MS = 1000;
    constexpr float ICICLE_SHARE = 0.3f, GLACIAL_SPEAR = 1.4f, ICICLE_RANGE = 45.0f;
    // The Extended Options: Ice Lance looses 2 Icicles (20% of spell power each), Cone of Cold one at each enemy it
    // hits (5, 15%), Blizzard one each 2 sec of its channel (20%); every Icicle leaves Frostbite (6 sec): the Hero's
    // Frostbolt and Ice Lance 8% more there. Its options as the dossier has them.
    constexpr int32 FROSTBITE_MS = 6000, TWIN_WOUND_MS = 4000, GLACIAL_WOUND_MS = 6000, PERMAFROST_MS = 3000;
    constexpr float TWIN_POWER = 0.2f, TWIN_FANGS_POWER = 0.25f, TWIN_WOUND_POWER = 0.1f, GLACIAL_WOUND_POWER = 0.2f;
    constexpr float FRONT_POWER = 0.15f, VOLLEY_POWER = 0.1f, BRITTLE_IMPACT = 1.3f, PERMAFROST = 1.25f;
    constexpr float HAILSTORM_POWER = 0.2f, HAILSTORM_CROWN_POWER = 0.15f, WHITEOUT_SHARE = 0.4f, WHITEOUT_ALONE = 1.2f;
    constexpr float FROSTBITE_BONUS = 1.08f, GATHERING_STEP = 0.05f, DEEP_FREEZE = 1.2f, RIME_SHARE = 0.5f;
    constexpr float FRACTURE_POWER = 0.25f, FROSTFIRE_RADIUS = 6.0f, SPLINTERING_SHARE = 0.5f;
    constexpr float WHITEOUT_RADIUS = 6.0f, SPLINTERING_RADIUS = 8.0f;
    constexpr std::size_t SPLINTERING_TARGETS = 2, FROSTFIRE_TARGETS = 2, WHITEOUT_TARGETS = 2, CONE_ICICLES = 5;

    // Phoenix Wake's modifiers (its Extended Options): slot (0 Phoenix, 1 Flight, 2 Wake) x 5 + choice; each
    // slot's first three are the ones it had.
    enum PhoenixModifier : uint8
    {
        MOD_SUN_TALON, MOD_BROADWING, MOD_ASHEN_FLOCK, MOD_FLAMEKEEPER, MOD_LAVA_FLOCK,
        MOD_HOMEWARD_FLAME, MOD_DEATH_SPIRAL, MOD_WILD_FLIGHT, MOD_BLAZING_PATH, MOD_HOT_PURSUIT,
        MOD_SCORCHED_EARTH, MOD_CLINGING_EMBERS, MOD_REBIRTH, MOD_WILDFIRE_RETURN, MOD_EMBERGUARD,
    };

    // Phoenix Wake's tuning: the Ember holds its Pyroblast's damage (8 sec); the phoenix dives from 8 yards above
    // the Hero onto the host at 20 yards a second, burning up to 4 enemies under its path (3 yards wide) for 25%,
    // and strikes the host for 55% (the Extended Options' 55% to the 25%).
    constexpr int32 EMBER_MS = 8000, CLINGING_MS = 6000;
    constexpr uint32 PHOENIX_MAX_MS = 8000, SPIRAL_MS = 2000, REPATH_MS = 300, HOMEWARD_MS = 2000;
    constexpr uint32 SCORCH_MS = 4000, SCORCH_TICK_MS = 1000, FLOCK_BIRDS = 3;
    constexpr float PHOENIX_HOST = 0.55f, PHOENIX_CROSS = 0.25f, SUN_TALON = 1.5f, BROADWING_CROSS = 0.3f;
    constexpr float SPIRAL_SHARE = 0.25f, CLINGING_SHARE = 0.25f, REBIRTH_SHARE = 0.35f, SCORCH_SHARE = 0.06f;
    constexpr float PHOENIX_HALF_WIDTH = 1.5f, BROADWING_HALF_WIDTH = 3.0f;
    constexpr float PHOENIX_SPEED = 20.0f, HOMEWARD_SPEED = 40.0f, PHOENIX_HEIGHT = 2.0f;
    constexpr float FLOCK_SPREAD = 2.0f, FLOCK_SCALE = 0.6f, SPIRAL_RADIUS = 3.0f;
    constexpr float WILD_FLIGHT_RANGE = 10.0f, VISIT_REACH = 2.0f, STRIKE_REACH = 3.0f, REBIRTH_RADIUS = 6.0f;
    constexpr float PHOENIX_DROP = 8.0f, PHOENIX_BEHIND = 2.0f;     // where it appears: above, behind the Hero
    constexpr float SCORCH_SPACING = 4.0f, SCORCH_HALF_WIDTH = 1.5f, SCORCH_REACH = 60.0f;
    constexpr std::size_t CROSS_TARGETS = 4, WILD_FLIGHT_VISITS = 2, REBIRTH_TARGETS = 5, SCORCH_TARGETS = 5;
    // Its interactions: the phoenix burns its host for 30% of spell power over 6 sec (Phoenix Burn); a direct
    // Pyroblast on a Phoenix Burn target 15% more; crossing the Hero's Flame Shock target erupts for 20% of spell
    // power to up to 3 within 6 yards (once a phoenix). New options: Flamekeeper 20% on a Flame Shock host, Lava
    // Flock a bird of 30% more (Lava Burst on the host, one an Ember), Blazing Path 20% to up to 4 in the Hero's
    // Flamestrike (once a phoenix), Hot Pursuit 25% more (Scorch on the host, 8 sec), Wildfire Return Flame Shock 2
    // sec longer (6 sec an application), Emberguard an absorb of 40% (in Fire Ward, 12 sec apart).
    constexpr int32 PHOENIX_BURN_MS = 6000, WILDFIRE_EXTEND_MS = 2000, WILDFIRE_MOST_MS = 6000;
    constexpr uint32 EMBERGUARD_EVERY_MS = 12000;
    constexpr float PHOENIX_BURN_POWER = 0.3f, BURNING_PYROBLAST = 1.15f, ERUPTION_POWER = 0.2f;
    constexpr float ERUPTION_RADIUS = 6.0f, FLAMEKEEPER_POWER = 0.2f, LAVA_FLOCK_SHARE = 0.3f;
    constexpr float BLAZING_PATH_POWER = 0.2f, HOT_PURSUIT = 1.25f, EMBERGUARD_POWER = 0.4f;
    constexpr std::size_t ERUPTION_TARGETS = 3, BLAZING_PATH_TARGETS = 4;

    // Astral Horizon's modifiers (its Extended Options): slot (0 Orbit, 1 Discharge, 2 Ending) x 5 + choice; each
    // slot's first three are the ones it had.
    enum HorizonModifier : uint8
    {
        MOD_WANDERING_STAR, MOD_EVENT_HORIZON, MOD_SATELLITE, MOD_ORBITAL_LIGHTNING, MOD_STARWARD_SATELLITE,
        MOD_ASTRAL_FOCUS, MOD_CONSTELLATION, MOD_PRISMATIC_LANCE, MOD_SHATTERING_ORBIT, MOD_DISTANT_SPARK,
        MOD_SUPERNOVA, MOD_DYING_LIGHT, MOD_ASTRAL_REMNANT, MOD_EVOKED_REMNANT, MOD_ASTRAL_SHELTER,
    };

    // Astral Horizon's tuning: Arcane Barrage sets the Orb loose at most once every 12 sec, for 6 sec (Satellite 8):
    // it flies at 20 yards a second until it first reaches an enemy, then drifts at 1.5; a bolt a second at its
    // victim within 10 yards for 20% of the Barrage's damage. Its options (the second pass: the weak ones raised):
    // Wandering Star 2 bolts an enemy passed, Event Horizon 50% more, Satellite 40 yards and 8 sec, Astral Focus 60%
    // more, Constellation 75%, Prismatic Lance 80%, Supernova 6 bolts, Dying Light 3 of 3 bolts' worth (60% of the
    // Barrage each), Astral Remnant a bolt a second.
    constexpr uint32 ORB_COOLDOWN_MS = 12000, ORB_MS = 6000, SATELLITE_MS = 8000, ORB_BOLT_MS = 1000;
    constexpr uint32 ORB_LINGER_MS = 1000;
    constexpr uint32 REMNANT_MS = 6000, REMNANT_TICK_MS = 1000, DYING_BOLTS = 3, DYING_SPACING_MS = 250;
    constexpr float ORB_BOLT_SHARE = 0.2f, ORB_FAST = 20.0f, ORB_SLOW = 1.5f, ORB_RANGE = 10.0f, ORB_START = 1.5f;
    constexpr float ORB_HEIGHT = 0.5f;                  // over the ground (its look floats a yard higher still)
    constexpr float ORB_CONTACT = 3.0f;                 // an enemy this close: it has reached them, it slows
    constexpr float EVENT_HORIZON = 1.5f, EVENT_RADIUS = 5.0f, ASTRAL_FOCUS = 1.6f, WANDERING_SHARE = 2.0f;
    constexpr float SATELLITE_RANGE = 40.0f;            // from the Hero: a casting range
    constexpr float CONSTELLATION_SHARE = 0.75f, LANCE_SHARE = 0.8f, LANCE_REACH = 10.0f, LANCE_HALF_WIDTH = 1.5f;
    constexpr float WANDERING_HALF_WIDTH = 2.0f, SUPERNOVA_BOLTS = 6.0f, SUPERNOVA_RADIUS = 8.0f, DYING_SHARE = 3.0f;
    constexpr float REMNANT_RADIUS = 6.0f;
    constexpr std::size_t CONSTELLATION_TARGETS = 2, LANCE_TARGETS = 3, WANDERING_TARGETS = 5;
    constexpr std::size_t SUPERNOVA_TARGETS = 5, REMNANT_TARGETS = 5;
    // The Extended Options: the Orb strikes its victim for two bolts as it is set loose (40% to a bolt's 20%). Its
    // interactions: Arcane Blast on its victim, the next bolt 35% more; Arcane Explosion within 8 yards of it, a
    // bolt's worth to up to 5 within 8 yards of it (4 sec apart); Starfire on its victim, the next bolt also at one
    // more within 8 yards for half. New options: Orbital Lightning (Lightning Bolt on its victim: a Nature bolt, 4
    // sec apart), Starward Satellite (on the Hero's Moonfire target 20% more, the Moonfire 1 sec longer, 4 sec an
    // application, 2 sec apart), Shattering Orbit (a bolt on their Frost Nova target: one more in it within 8 yards
    // for half), Distant Spark (Arcane Shot on its victim: the next bolt in 5 sec pierces one more for half),
    // Evoked Remnant (Evocation completed: 2 sec longer, once an Orb), Astral Shelter (set loose in their Power
    // Word: Shield: an absorb of 25% of spell power, 12 sec apart).
    constexpr uint32 ORB_PULSE_EVERY_MS = 4000, ORBITAL_LIGHTNING_EVERY_MS = 4000, STARWARD_EVERY_MS = 2000;
    constexpr uint32 DISTANT_SPARK_MS = 5000, EVOKED_MS = 2000, SHELTER_EVERY_MS = 12000;
    constexpr int32 STARWARD_EXTEND_MS = 1000, STARWARD_MOST_MS = 4000;
    constexpr float ORB_LAUNCH_SHARE = 2.0f, BLAST_EMPOWER = 1.35f, ORB_PULSE_RANGE = 8.0f, ORB_SPLIT = 0.5f;
    constexpr float SPLIT_RANGE = 8.0f, STARWARD = 1.2f, SHATTERING_SHARE = 0.5f, SHELTER_POWER = 0.25f;
    constexpr std::size_t ORB_PULSE_TARGETS = 5;

    // Guiding Light's modifiers (its Extended Options): slot (0 Radiance, 1 Guidance, 2 Farewell) x 5 + choice;
    // each slot's first three are the ones it had.
    enum GuidingModifier : uint8
    {
        MOD_STEADY_LIGHT, MOD_SHARED_LIGHT, MOD_SHELTERING_LIGHT, MOD_EARTHEN_STAR, MOD_MOONLIT_STAR,
        MOD_GENTLE_PASSAGE, MOD_GUARDIAN_STAR, MOD_SEEKING_LIGHT, MOD_CHAIN_GUIDANCE, MOD_HOLY_PASSAGE,
        MOD_FINAL_BENEDICTION, MOD_AFTERGLOW, MOD_PARTING_GRACE, MOD_TIDAL_FAREWELL, MOD_RENEWED_FAREWELL,
    };

    // Guiding Light's tuning: the star lasts 12 sec and heals its bearer every 2 sec for half a Prayer of Mending;
    // it arrives with a whole one, twice a pulse (the Extended Options' 80% to the 40%; moved at most once every 3
    // sec, 0.5 sec on the way). Its options keep the dossier's ratios to a pulse.
    constexpr uint32 STAR_MS = 12000, STAR_PULSE_MS = 2000, STAR_MOVE_MS = 3000, STAR_TRAVEL_MS = 500;
    constexpr int32 AFTERGLOW_MS = 8000;
    constexpr float STAR_PULSE_SHARE = 0.5f, ARRIVAL_SHARE = 2.0f, STEADY_LIGHT = 1.5f, SHARED_SHARE = 0.75f;
    constexpr float SHELTER_SHARE = 2.0f, PASSAGE_SHARE = 0.5f, GUARDIAN_STEP = 0.1f, BENEDICTION_SHARE = 2.5f;
    constexpr float AFTERGLOW_SHARE = 3.25f, GRACE_SHARE = 2.0f;
    constexpr float STAR_RANGE = 40.0f, SHARED_RANGE = 10.0f, SEEKING_STAR_RANGE = 15.0f, PASSAGE_HALF_WIDTH = 3.0f;
    constexpr uint8 GUARDIAN_STEPS = 3;
    constexpr uint32 SEEKING_EVERY = 3;
    constexpr std::size_t PASSAGE_ALLIES = 3;
    // Its interactions (a pulse is 40% of spell power): the star leaving the Hero's Renew target leaves a trail of
    // 15% every 2 sec for 6 sec; Greater Heal's redirect, an absorb of 30% on the new bearer (6 sec); arriving on
    // their Earth Shield bearer, 30% to one injured ally within 10 yards. New options: Earthen Star (each pulse on
    // the Earth Shield bearer, 25% to one injured ally within 10 yards), Moonlit Star (each pulse on their
    // Rejuvenation bearer: 1 sec longer, 4 sec an application), Chain Guidance (a Chain Heal on another ally moves
    // it), Holy Passage (Holy Shock on another ally moves it), Tidal Farewell (their Riptide on the bearer: 60%),
    // Renewed Farewell (their Renew on the bearer 4 sec longer, 6 sec an application, and 30%).
    constexpr int32 MOONLIT_EXTEND_MS = 1000, MOONLIT_MOST_MS = 4000, RENEWED_EXTEND_MS = 4000;
    constexpr int32 RENEWED_MOST_MS = 6000;
    constexpr float TRAIL_SHARE = 0.375f, GUIDING_WARD_SHARE = 0.75f, EARTH_ARRIVAL_SHARE = 0.75f;
    constexpr float EARTHEN_SHARE = 0.625f, TIDAL_FAREWELL_SHARE = 1.5f, RENEWED_FAREWELL_SHARE = 0.75f;
    constexpr float EARTH_RANGE = 10.0f;

    // Elune's Guardian's modifiers (its Extended Options): slot (0 Guardian, 1 Descent, 2 Blessing) x 5 + choice;
    // each slot's first three are the ones it had (Watchful Flight is Lunar Flock now; Moonlit Pursuit gave way to
    // Lunar Guidance, its picks reset; Twilight Hunt comes from the return strike).
    enum OwlModifier : uint8
    {
        MOD_MOONPIERCER, MOD_SILVER_WINGS, MOD_LUNAR_FLOCK, MOD_SENTINEL, MOD_FROSTFEATHER,
        MOD_SWIFT_JUDGMENT, MOD_PATIENT_VIGIL, MOD_LUNAR_GUIDANCE, MOD_COMMAND_THE_HUNT, MOD_SUN_AND_MOON,
        MOD_LUNAR_WOUND, MOD_GUIDING_WINGS, MOD_TWILIGHT_HUNT, MOD_HUNTERS_PURSUIT, MOD_WINTERS_BLESSING,
    };

    // Elune's Guardian's tuning: a direct Starfire hit calls a lunar owl (3 waiting at most) that dives 1 sec later
    // for 37.5% of that Starfire's damage (the Extended Options' 37.5% spell power, 25% over the first 30%).
    constexpr uint8 MAX_OWLS = 3, GUIDING_EVERY = 3;
    constexpr uint32 OWL_DELAY_MS = 1000, SWIFT_DELAY_MS = 100, VIGIL_DELAY_MS = 3000, WATCHFUL_SPACING_MS = 1000;
    constexpr uint32 WATCHFUL_ATTACKS = 3;
    constexpr float OWL_SHARE = 0.375f, MOONPIERCER = 1.4f, SILVER_WINGS_SHARE = 0.5f, WATCHFUL_SHARE = 0.4f;
    constexpr float PATIENT_VIGIL = 1.3f, LUNAR_WOUND_SHARE = 1.0f, TWILIGHT_HUNT = 1.25f;
    constexpr float SILVER_WINGS_RADIUS = 6.0f;
    constexpr int32 LUNAR_WOUND_MS = 6000, TWILIGHT_HUNT_MS = 5000;
    constexpr std::size_t SILVER_WINGS_TARGETS = 4;
    // Its interactions: the dive leaves Moonlit Prey (8 sec); a direct Wrath on it calls the owl back through it,
    // 20% of spell power as Nature (the return strike); a dive on the Hero's Moonfire target, the Moonfire 2 sec
    // longer (6 sec an application); on their Hunter's Mark target, 20% more, and the return strike also at one more
    // within 8 yards for half. New options: Sentinel of the Hunt (an owl on their Hunter's Mark target at once, at 3
    // and at 6 sec, 45% each; a Starfire while it hunts an owl as usual), Frostfeather (half the dive as Frost; a
    // Frostbolt on an owl's victim before it dives, a burst of 25% of spell power on it and 2 more within 6 yards),
    // Lunar Guidance (on their Moonfire target 15% more, 4 sec longer, 8 at most), Command the Hunt (Arcane Shot or
    // Aimed Shot on the marked target with an owl out: 25% of spell power, 6 sec apart), Sun and Moon (the return
    // strike also 15% to up to 4 within 6 yards), Hunter's Pursuit (an owl on the marked target lays Exposed Prey, 4
    // sec apart; Arcane, Aimed or Steady Shot spends it for 25% of spell power), Winter's Blessing (a dive on their
    // Frostbolt's slow lays Moonfrost: the next Frostbolt there 20% more, and their Moonfire 2 sec longer).
    constexpr int32 MOONLIT_PREY_MS = 8000, OWL_MOONFIRE_MS = 2000, OWL_MOONFIRE_MOST_MS = 6000, GUIDANCE_MS = 4000;
    constexpr int32 GUIDANCE_MOST_MS = 8000, EXPOSED_MS = 6000, MOONFROST_MS = 6000;
    constexpr uint32 SENTINEL_EVERY_MS = 3000, SENTINEL_ATTACKS = 3, COMMAND_EVERY_MS = 6000;
    constexpr uint32 EXPOSED_EVERY_MS = 4000;
    constexpr float RETURN_POWER = 0.2f, MARKED_OWL = 1.2f, RETURN_SPLIT = 0.5f, RETURN_RANGE = 8.0f;
    constexpr float SENTINEL_SHARE = 0.45f, FEATHER_POWER = 0.25f, FEATHER_RADIUS = 6.0f, GUIDANCE = 1.15f;
    constexpr float COMMAND_POWER = 0.25f, SUN_AND_MOON_POWER = 0.15f, SUN_AND_MOON_RADIUS = 6.0f;
    constexpr float EXPOSED_POWER = 0.25f, MOONFROST = 1.2f, MARK_SEARCH = 60.0f;
    constexpr std::size_t FEATHER_TARGETS = 2, SUN_AND_MOON_TARGETS = 4;

    // Astral Convergence's modifiers (its Extended Options): slot (0 Collision, 1 Alignment, 2 Flare) x 5 + choice;
    // each slot's first three are the ones it had, so earlier picks keep their meaning.
    enum ConvergenceModifier : uint8
    {
        MOD_PERFECT_ALIGNMENT, MOD_CONVERGING_SKIES, MOD_ASTRAL_RUPTURE, MOD_FLAME_ECLIPSE, MOD_FROZEN_ECLIPSE,
        MOD_LONG_TWILIGHT, MOD_CROSSED_HORIZONS, MOD_STEADY_ORBIT, MOD_TIDAL_FLARE, MOD_TWIN_MOONS,
        MOD_SOLAR_RETURN, MOD_LUNAR_DOMINANCE, MOD_EVENTIDE, MOD_INSECT_RENEWAL, MOD_ASTRAL_WARD,
    };

    // Astral Convergence's tuning: Wrath leaves Sunlight (18 sec); Starfire on it collides for 80% of the Hero's
    // Arcane spell power and leaves Moonlight (18 sec); Wrath on Moonlight flares for 40% of their Nature spell power
    // and leaves fresh Sunlight. 5 enemies marked at most. Its interactions: a collision on the Hero's Moonfire
    // target hits one more within 8 yards for 40% of it; a flare extends their Insect Swarm 2 sec (6 sec at most an
    // application); a Lightning Bolt spends Moonlight for a flare of 75%, no Sunlight after (6 sec a target).
    constexpr int32 MARK_MS = 18000, LONG_TWILIGHT_MS = 22000, RUPTURE_MS = 6000;
    constexpr int32 SWARM_EXTEND_MS = 2000, SWARM_EXTEND_MOST_MS = 6000;
    constexpr uint32 EVENTIDE_MS = 4000, EVENTIDE_TICK_MS = 1000, TWILIGHT_STEP_MS = 2000, BOLT_FLARE_EVERY_MS = 6000;
    constexpr uint32 TWIN_MOONS_EVERY_MS = 8000, ASTRAL_WARD_EVERY_MS = 12000;
    constexpr float COLLISION_POWER = 0.8f, FLARE_POWER = 0.4f, PERFECT_ALIGNMENT = 1.4f, CONVERGING_SHARE = 0.5f;
    constexpr float RUPTURE_SHARE = 1.5f, TWILIGHT_STEP = 0.05f, TWILIGHT_MOST = 0.2f, CROSSED_SHARE = 0.35f;
    constexpr float SOLAR_RETURN = 1.6f, EVENTIDE_POWER = 0.1f, MOONFIRE_SHARE = 0.4f, BOLT_FLARE = 0.75f;
    constexpr float FLAME_ECLIPSE_POWER = 0.25f, FROZEN_ECLIPSE = 1.25f, TIDAL_SHARE = 0.5f, ASTRAL_WARD_POWER = 0.4f;
    constexpr float CONVERGING_RADIUS = 6.0f, CROSSED_RANGE = 12.0f, EVENTIDE_RADIUS = 6.0f, ECHO_RANGE = 8.0f;
    constexpr std::size_t MAX_MARKED = 5, CONVERGING_TARGETS = 4, CROSSED_TARGETS = 3, EVENTIDE_TARGETS = 5;

    // Ursoc's Champion's modifiers: slot (0 Guard, 1 Answer, 2 Resolve) x 3 + choice.
    // Ursoc's Champion's modifiers (its Extended Options, a redesign): slot (0 Impact, 1 Guard, 2 Resolve) x 5 +
    // choice; its picks reset (titan_runes_zz_extended_reset3.sql).
    enum UrsocModifier : uint8
    {
        MOD_CRUSHING_CHAMPION, MOD_PACKBREAKER, MOD_UNBROKEN_CHAMPION, MOD_STONEGUARD, MOD_THUNDERBEAR,
        MOD_LONG_GUARD, MOD_EARTHEN_HIDE, MOD_URSOCS_CHALLENGE, MOD_RENDING_MAUL, MOD_EARTHSHOCK_ROAR,
        MOD_DEFIANT_ROAR, MOD_RESTORING_FORCE, MOD_BEARS_MOMENTUM, MOD_LIFEBLOOM_HIDE, MOD_SHIELDING_ROOTS,
    };

    // Ursoc's Champion's tuning: Barkskin in Bear Form adds Ursoc's Guard (16 sec, an absorb of 30% of maximum
    // health) and comes back 30 sec sooner; each Maul in Bear Form takes 3 sec more off it. Maul in the guard
    // releases the impact: 75% of attack power plus all the guard absorbed (that part at most 250% of attack power)
    // in a 10-yard cone in front (up to 5); ours kept over the Extended Options' 15% guard and 25% blow. Its
    // interactions: Mangle in the guard marks its target (the impact there: 20% of attack power to up to 4 near it,
    // and threat); Swipe in it, 1 sec longer (once); Earth Shock, the next impact 15% more, half of it Nature.
    constexpr int32 GUARD_MS = 16000, LONG_GUARD_MS = 2000, SWIPE_GUARD_MS = 1000, URSOCS_MARK_MS = 6000;
    constexpr int32 CHALLENGE_MS = 3000, RENDING_MS = 6000, GUARD_END_MS = 150;
    constexpr int32 BARKSKIN_SOONER_MS = 30000, MAUL_SOONER_MS = 3000;
    constexpr float GUARD_PCT = 30.0f, EARTHEN_HIDE = 1.2f, ROOTS_PCT = 3.0f, RESTORING_CAP_PCT = 3.0f;
    constexpr float URSOC_AP = 0.75f, ABSORBED_SHARE = 1.0f, ABSORBED_MOST_AP = 2.5f, CRUSHING_CHAMPION = 1.3f;
    constexpr float UNBROKEN_CHAMPION = 1.25f, STONEGUARD = 1.2f, EARTHEN_FURY = 1.15f, THUNDERBEAR_AP = 0.2f;
    constexpr float MARK_AP = 0.2f, MARK_RADIUS = 8.0f, DEFIANT_THREAT = 0.5f, RENDING_SHARE = 0.3f;
    constexpr float RESTORING_SHARE = 0.2f, LIFEBLOOM_POWER = 0.4f;
    constexpr float URSOC_REACH = 10.0f, URSOC_ARC = float(M_PI) / 3.0f;
    constexpr std::size_t URSOC_TARGETS = 5, PACKBREAKER_TARGETS = 8, MARK_TARGETS = 4;

    // The Duelist's modifiers (its Extended Options, a redesign): slot (0 Pistol, 1 Powder, 2 Footwork) x 5 + choice;
    // its picks reset (titan_runes_zz_extended_reset2.sql).
    enum DuelistModifier : uint8
    {
        MOD_HEAVY_CALIBER, MOD_GUNSLINGER, MOD_SCATTERSHOT, MOD_FLAME_PISTOL, MOD_STORM_PISTOL,
        MOD_POWDER_AND_STEEL, MOD_BETWEEN_THE_EYES, MOD_LOADED_POWDER, MOD_MARKED_SHOT, MOD_FROZEN_POWDER,
        MOD_QUICK_DRAW, MOD_CUT_AND_RUN, MOD_EFFICIENT_DUELIST, MOD_HEALING_POWDER, MOD_ARCANE_POWDER,
    };

    // The Duelist's tuning: every third direct Sabre Slash hit readies Opening Shot (8 sec, one held; Quick Draw:
    // every second); Pistol Shot spends it (10 Energy, 6 sec cooldown, 20 yards): 60% of attack power and a combo
    // point (the Extended Options' cadence and cost; our 60% kept over its 45%). Its interactions: after a Pistol
    // Shot, the next Sabre Slash within 6 sec 15% more and one more enemy within 5 yards for 40% (Loaded Steel);
    // Eviscerate with Opening Shot ready, the next Pistol Shot 10% more a combo point (50% at most); a Fire Blast
    // hit, the next Pistol Shot within 8 sec explodes for 20% of attack power plus 20% of spell power as Fire on up
    // to 3 enemies within 8 yards.
    constexpr uint8 OPENING_EVERY = 3, QUICK_DRAW_EVERY = 2;
    constexpr int32 OPENING_MS = 8000, PISTOL_COST = 10;
    constexpr uint32 FROZEN_POWDER_EVERY_MS = 8000, EFFICIENT_EVERY_MS = 6000, HEALING_POWDER_EVERY_MS = 10000;
    constexpr float PISTOL_AP = 0.6f, HEAVY_CALIBER = 1.4f, GUNSLINGER_SHARE = 0.65f, SCATTER_SHARE = 0.5f;
    constexpr float LOADED_STEEL = 1.15f, POWDER_AND_STEEL = 1.3f, LOADED_STEEL_SPLASH = 0.4f, MARKED_SHOT = 1.25f;
    constexpr float EVISCERATE_STEP = 0.1f, EVISCERATE_MOST = 0.5f, EYES_STEP = 0.15f, EYES_MOST = 0.75f;
    constexpr float POWDER_AP = 0.2f, POWDER_SP = 0.2f, FLAME_PISTOL = 1.35f, LOADED_POWDER = 1.25f;
    constexpr float STORM_PISTOL_POWER = 0.25f, FROZEN_POWDER_AP = 0.2f, HEALING_POWDER_POWER = 0.3f;
    constexpr float ARCANE_POWDER = 1.25f;
    constexpr float SWEEPING_RADIUS = 5.0f, SCATTER_REACH = 10.0f, SCATTER_ARC = float(M_PI) / 4.0f;
    constexpr float POWDER_RADIUS = 8.0f, FROZEN_POWDER_RADIUS = 6.0f;
    constexpr std::size_t SCATTER_TARGETS = 3, POWDER_TARGETS = 3, LOADED_POWDER_TARGETS = 5;
    constexpr std::size_t FROZEN_POWDER_TARGETS = 3;
    // Broadside (35 Energy, 20 sec, a finishing move): 3 pistol blasts 0.25 sec apart, each 30% of attack power
    // plus 5% a combo point to its target and up to 7 more within 8 yards (its tooltip shows each point's).
    constexpr uint32 BROADSIDE_BLASTS = 3, BROADSIDE_SPACING_MS = 250;
    constexpr float BROADSIDE_AP = 0.3f, BROADSIDE_AP_PER_POINT = 0.05f, BROADSIDE_RADIUS = 8.0f;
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
    // enemy Stormstruck in the last 8 sec deals 50% of attack power as Nature damage to every enemy within 8 yards
    // of it. Melee abilities discharge Lightning Shield at their target once a second (its rank's damage, a third of
    // spell power and 20% of attack power; the shield keeps its charges). A Lava Lash reset at most every 1.5 sec.
    constexpr float STORMBRINGER_CHANCE = 20.0f, MOLTEN_CHARGE = 1.4f, LAVA_RESET_CHANCE = 25.0f;
    constexpr float ERUPTION_AP = 0.5f, STORM_ERUPTION_RADIUS = 8.0f;
    constexpr float DISCHARGE_SP = 0.33f, DISCHARGE_AP = 0.2f;
    constexpr uint32 STORMSTRUCK_MS = 8000, DISCHARGE_EVERY_MS = 1000;
    // Its options. Stormstrike: Thunderbomb (Stormstrike's place: a bomb thrown up to 20 yards, bursting after 1 sec
    // for 140% of weapon damage as Nature to every enemy within 8 yards; Stormbringer resets it), Static Strikes
    // (Stormstrike spends up to 3 shield charges, never the last, each a discharge), Eye of the Tempest (60% more
    // with no other enemy within 8 yards), Echoing Strike (it strikes twice more over 2 sec, 30% each, as Nature),
    // Overcharge (Stormbringer's chance 35%). Lava Lash: Magma Breaker (Lava Lash's place: a 10 yard cone, 120% of
    // weapon damage as Fire to up to 8, spreading Flame Shock to all it hits), Molten Spread (Lava Lash spreads their
    // Flame Shock to up to 4 within 8 yards), White-Hot (a burn of 100% of attack power over 6 sec), Hot Hand (the
    // reset's chance 50%, a reset Lava Lash 25% more), Cinder Echo (50% of the last Stormstrike again as Fire). The
    // Storm: Stormfront (Stormstrike and Lava Lash raise it for 16 sec: every 2 sec, 15% of attack power as Nature
    // to up to 5 within 8 yards), Tempo (alternating the two: a stack, 5% more damage each, up to 5), Ride the
    // Lightning (a reset: 20% melee haste for 4 sec), Maelstrom (a reset: 2 Maelstrom Weapon stacks), Violent
    // Grounding (a discharge hits 3 more within 8 yards for half).
    constexpr float THUNDERBOMB_WEAPON = 1.4f, THUNDERBOMB_RADIUS = 8.0f, EYE_OF_THE_TEMPEST = 1.6f;
    constexpr float EYE_RADIUS = 8.0f, ECHOING_SHARE = 0.3f, OVERCHARGE_CHANCE = 35.0f;
    constexpr float MAGMA_WEAPON = 1.2f, MAGMA_RANGE = 10.0f, MAGMA_HALF_ARC = float(M_PI) / 4.0f;
    constexpr float SPREAD_RANGE = 8.0f, WHITE_HOT_AP = 1.0f, HOT_HAND_CHANCE = 50.0f, HOT_HAND = 1.25f;
    constexpr float CINDER_SHARE = 0.5f, STORM_PULSE_AP = 0.15f, STORM_RADIUS = 8.0f, GROUNDING_SHARE = 0.5f;
    constexpr float GROUNDING_RADIUS = 8.0f;
    constexpr int32 STORMFRONT_MS = 16000, WHITE_HOT_MS = 6000, RIDE_MS = 4000, MOLTEN_CHARGE_MS = 8000;
    constexpr uint32 THUNDERBOMB_FUSE_MS = 1000, ECHOING_EVERY_MS = 1000, ECHOING_STRIKES = 2, STORM_PULSE_MS = 2000;
    constexpr uint32 LAVA_RESET_EVERY_MS = 1500;
    constexpr uint32 FLAMETONGUE_FAMILY_FLAG = 0x200000;       // SpellFamilyFlags0: Flametongue Weapon's aura
    constexpr uint8 STATIC_STRIKES = 3, TEMPO_MOST = 5, MAELSTROM_STACKS = 2;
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
    // Rake or Rip victim: Cinder Wound, 150% of attack power plus 100% of spell power over 6 sec, a tick every 2 sec
    // (a new one keeps what is left of the last, up to twice a fresh one). The dossier's 30% and 30% (and its other
    // shares, five times or so over) made the rune 2-5% of a feral's damage.
    constexpr int32 CINDER_MS = 6000, EMBER_RUSH_MS = 4000, EMBER_RUSH_DISCOUNT_MS = 6000, BITE_EXTEND_MS = 1000;
    constexpr int32 BITE_EXTEND_MOST_MS = 5000, EMBER_REFUND = 10, ASHEN_ENERGY = 10, BURNING_RAKE_MS = 6000;
    constexpr uint32 SHRED_EMBER_EVERY_MS = 3000, FLAME_SPREAD_EVERY_MS = 8000, FROZEN_EMBERS_EVERY_MS = 6000;
    constexpr uint32 PHOENIX_CLAWS_EVERY_MS = 8000, WILDFIRE_SWIPE_EVERY_MS = 8000, ASHEN_EVERY_MS = 8000;
    constexpr uint32 HEALING_FLAME_EVERY_MS = 10000;
    constexpr float CINDER_AP = 1.5f, CINDER_SP = 1.0f, CINDERCLAW = 1.4f, LIVING_FLAME = 1.15f;
    // Its interactions: Shred on a Cinder Wound, 10% of attack power as Fire (3 sec a target); Ferocious Bite, the
    // wound 1 sec longer a combo point (5 sec an application); Fire Blast on the Hero's Flame Shock and Cinder Wound
    // target spreads the wound, what is left of it, to one more within 8 yards (8 sec apart). The options as the
    // dossier has them (our wound's 150% and 100% kept over its 40% and 40%).
    constexpr float SHRED_EMBER_AP = 0.1f, WILDFIRE_CLAWS_SHARE = 0.5f, WILDFIRE_ALONE = 0.25f, FS_CLAWS = 0.25f;
    constexpr float FROZEN_EMBERS_AP = 0.25f, PHOENIX_CLAWS_POWER = 0.4f, WILDFIRE_SWIPE_SHARE = 0.5f;
    constexpr float FLAME_TIPPED = 0.4f, PHOENIX_SCAR_AP = 0.25f, HEALING_FLAME_PCT = 2.0f, BURNING_RAKE = 0.3f;
    constexpr float EMBER_SPREAD_RANGE = 8.0f;
    constexpr std::size_t WILDFIRE_CLAWS_TARGETS = 2, FIRESTORM_TARGETS = 3;

    // Whitefang's modifiers (its Extended Options, a redesign): slot (0 Shatter, 1 Hunt, 2 Instinct) x 5 + choice;
    // its picks reset (titan_runes_zz_extended_reset3.sql).
    enum WhitefangModifier : uint8
    {
        MOD_PREDATORS_FANG, MOD_PACK_OF_WINTER, MOD_GLACIAL_CLAWS, MOD_STORMFANG, MOD_FLAMEFANG,
        MOD_FROZEN_WOUND, MOD_FANG_COLD_BLOOD, MOD_PREDATORS_CHILL, MOD_MARKED_PREY, MOD_MOONFROST_FANG,
        MOD_SWIFT_HUNT, MOD_WINTERS_RECOVERY, MOD_LINGERING_FROST, MOD_MENDING_FANG, MOD_CLAWING_COLD,
    };

    // Whitefang's tuning: the Hero's own Icy Touch (its Frost rune), in Cat Form or not, lays Frozen Prey for 16 sec;
    // the next Shred or Mangle on the victim shatters it for 150% of attack power as Frost damage (kept over the
    // Extended Options' 45%). Its interactions: with the Hero's Rake on it, the shatter leaves Frozen Wound (25% of
    // attack power over 6 sec); Ferocious Bite on Frozen Wound deals its next tick at once; a Frostbolt on Frozen
    // Prey, the shatter 25% more and the mark 2 sec longer (once a mark).
    constexpr int32 PREY_MS = 16000, WINTER_WOUND_MS = 6000, PACK_FROST_MS = 6000, FROSTBOLT_PREY_MS = 2000;
    constexpr int32 SWIFT_HUNT_MS = 4000, LINGERING_MS = 3000, FANG_REFUND = 10, FANG_MOONFIRE_MS = 2000;
    constexpr int32 FANG_MOONFIRE_MOST_MS = 6000;
    constexpr uint32 RECOVERY_EVERY_MS = 6000, MENDING_EVERY_MS = 10000;
    constexpr float SHATTER_AP = 1.5f, WHITEFANG_BONUS = 1.4f, ICEFANG_SHARE = 0.5f, PACK_FROST_SHARE = 0.5f;
    constexpr float FROSTBOLT_CHILL = 1.25f, PREDATORS_CHILL = 1.4f, FROZEN_WOUND_AP = 0.25f, FROZEN_WOUND_MORE = 1.5f;
    constexpr float FANG_COLD_BLOOD_AP = 0.1f, FANG_SPELL_POWER = 0.2f, MENDING_PCT = 2.0f, PACK_FROST_RADIUS = 8.0f;
    constexpr std::size_t GLACIAL_CLAWS_TARGETS = 3;

    // The shocks' empowered strikes (both runes): Flame Shock or Frost Shock (in Cat Form too) empowers the next Claw
    // or Swipe within 10 sec. Claw: a second enemy within 5 yards takes its hit again (Fire or Frost), and both
    // bleed (100% of attack power over 6 sec: a bleed Fire Blast ignites) or are frostbitten (100% over 6 sec, 30%
    // slower). Swipe: 75% of attack power to up to 8 enemies within 8 yards, each burning (half a Cinder Wound) or
    // slowed 50% for 4 sec, a Frozen Prey on any of them shattered.
    constexpr int32 EMPOWER_MS = 10000, CLAW_DOT_MS = 6000, FROSTBITE_SLOW_MS = 6000, GLACIAL_SLOW_MS = 4000;
    constexpr float CLAW_SECOND_SHARE = 1.0f, CLAW_DOT_AP = 1.0f, NOVA_AP = 0.75f, FIERY_WOUND_SHARE = 0.5f;
    constexpr float CLAW_SECOND_RADIUS = 5.0f, NOVA_RADIUS = 8.0f;
    constexpr std::size_t NOVA_TARGETS = 8;

    // The Sanctified Paragon's tuning (the revised balance draft's initial values).
    constexpr float PARAGON_SHARE = 0.4f;                       // of a Consecration tick, a second
    constexpr float PARAGON_POWER = 0.15f;                      // spell power in a tick: 6% of it a second
    constexpr float UPKEEP_PCT = 1.0f;                          // of base mana, a second
    constexpr float PARAGON_RADIUS = 8.0f, BOUNDLESS_RADIUS = 12.0f, BOUNDLESS_OUTPUT = 0.75f;
    constexpr float SUPPORT_COEFFICIENT = 0.08f;                // healing power, a heal's or shield's tick
    constexpr float FOOTSTEPS_RADIUS = 4.0f;                    // the aura's own with Hallowed Footsteps
    constexpr float TRAIL_RADIUS = 4.0f, TRAIL_SPACING = 3.0f;  // a footstep's patch; one at most every 3 yards
    constexpr uint32 TRAIL_MS = 2000;
    constexpr float MOVED = 0.3f;                               // yards between ticks that count as moving
    constexpr uint32 SEAT_MS = 3000;
    constexpr float SEAT_OUTPUT = 1.1f;
    constexpr uint32 CONDEMNATION_PCT = 2, CONDEMNATION_STACKS = 5;
    constexpr float MERCIFUL_SHARE = 1.0f;                      // of the aura's tick, healed (to tune)
    constexpr uint32 SHELTER_MS = 5000;
    constexpr float SHELTER_TICKS = 5.0f;                       // a shield of five ticks (to tune)
    constexpr float BASTION_THREAT = 0.5f;
    constexpr uint8 WEIGHT_TICKS = 3;
    constexpr float DEVOTION_UPKEEP = 0.75f, DEVOTION_OUTPUT = 0.9f;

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
            // Tanks: Thunder Clap places the storm, Shield Slam echoes it (and needs the shield the rune asks for).
            { RUNE_ECHOING_THUNDER, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_THUNDER_CLAP }, { SPELL_SHIELD_SLAM } }, SPELL_RUNE_ECHOING_THUNDER,
              SPELL_THUNDER_MODIFIER_FIRST, MAX_CHOICES },
            // Healers: Chain Heal through the Earth Shield bearer's Wellspring; Soothing Mist's channel.
            { RUNE_WELLSPRING, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_CHAIN_HEAL }, { SPELL_EARTH_SHIELD } }, SPELL_RUNE_WELLSPRING,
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
            // DPS: Kill Command or Bestial Wrath (a pet's) unleashes the beasts.
            { RUNE_WILD_HUNT,
              uint8(Wildcard::RoleMask(Wildcard::ROLE_MELEE) | Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_KILL_COMMAND, SPELL_BESTIAL_WRATH } }, SPELL_RUNE_WILD_HUNT, SPELL_HUNT_MODIFIER_FIRST,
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
            // Melee DPS: Howling Blast marks, Obliterate looses the blade.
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
            // Tank: Holy Shield's Oath builds the Burden, Avenger's Shield sets it loose as wards.
            { RUNE_SWORN_AEGIS, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_HOLY_SHIELD }, { SPELL_AVENGERS_SHIELD } }, SPELL_RUNE_SWORN_AEGIS,
              SPELL_SWORN_MODIFIER_FIRST, MAX_CHOICES },
            // Ranged DPS: Immolate raises the Pyre, Incinerate or Shadow Bolt stokes it, Conflagrate collapses it.
            { RUNE_ASHEN_PYRE, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_IMMOLATE }, { SPELL_CONFLAGRATE }, { SPELL_INCINERATE, SPELL_SHADOW_BOLT } },
              SPELL_RUNE_ASHEN_PYRE, SPELL_PYRE_MODIFIER_FIRST, MAX_CHOICES },
            // Healer: breaking shields give Vigils, Penance spends them as a Silver Nova.
            { RUNE_SILVER_AEGIS, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_POWER_WORD_SHIELD }, { SPELL_PENANCE } }, SPELL_RUNE_SILVER_AEGIS,
              SPELL_SILVER_MODIFIER_FIRST, MAX_CHOICES },
            // Tank: Shear and Immolation Aura tear Soul Fragments, Soul Cleave eats them.
            { RUNE_SOUL_RELIQUARY, uint8(Wildcard::RoleMask(Wildcard::ROLE_TANK)),
              { { SPELL_SHEAR }, { SPELL_SOUL_CLEAVE } }, SPELL_RUNE_SOUL_RELIQUARY, SPELL_RELIQUARY_MODIFIER_FIRST,
              MAX_CHOICES },
            // Ranged DPS: Shadow Word: Pain and Mind Sear gather Whispers, Mind Blast unleashes the Tide.
            { RUNE_THOUSAND_WHISPERS, uint8(Wildcard::RoleMask(Wildcard::ROLE_RANGED)),
              { { SPELL_SHADOW_WORD_PAIN }, { SPELL_MIND_BLAST } }, SPELL_RUNE_THOUSAND_WHISPERS,
              SPELL_WHISPER_MODIFIER_FIRST, MAX_CHOICES },
            // Healer: the seraph's form in Guardian Spirit's or Tree of Life's place; crits light the wings.
            { RUNE_SERAPHIC_FORM, uint8(Wildcard::RoleMask(Wildcard::ROLE_HEALER)),
              { { SPELL_GUARDIAN_SPIRIT, SPELL_TREE_OF_LIFE } }, SPELL_RUNE_SERAPHIC_FORM,
              SPELL_SERAPH_MODIFIER_FIRST, MAX_CHOICES },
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
                case MOD_SIPHON_CONDUIT: return { { TankRunes::SPELL_DRAIN_LIFE } };
                case MOD_DOOM_ECHO: return { { SPELL_CURSE_OF_AGONY } };
                case MOD_NECROTIC_APPETITE: return { { SPELL_DEATH_COIL_DK, SPELL_DEATH_COIL_WARLOCK } };
                default: break;
            }
        if (rune == RUNE_HOWLING_NORTH)
            switch (modifier)
            {
                case MOD_RIMEBLADE: case MOD_WINTERS_RETURN: case MOD_NORTHERN_ENDURANCE: case MOD_GLACIAL_FLOW:
                    return { { SPELL_FROST_STRIKE } };
                case MOD_SHATTERING_COLD: return { { SPELL_HUNGERING_COLD } };
                case MOD_PLAGUEWIND: return { { SPELL_PLAGUE_STRIKE } };
                case MOD_SHARPENED_WIND: return { { SPELL_ICY_TOUCH } };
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
                case MOD_GROVE_REGROWTHS_ROOT: return { { SPELL_REGROWTH } };
                case MOD_GROVE_NOURISHING: return { { SPELL_NOURISH } };
                case MOD_GROVE_THORNED: return { { SPELL_THORNS } };
                case MOD_GROVE_WILD_SEEDING: return { { SPELL_WILD_GROWTH } };
                case MOD_GROVE_LIFEBOUND: return { { SPELL_LIFEBLOOM } };
                case MOD_GROVE_TRANQUIL: return { { SPELL_TRANQUILITY } };
                case MOD_GROVE_SWIFT: return { { SPELL_NATURES_SWIFTNESS_DRUID } };
                case MOD_GROVE_VERDANT_SWIFTMEND: case MOD_GROVE_OVERGROWTH: return { { SPELL_SWIFTMEND } };
                case MOD_GROVE_ROOTED_TOUCH: return { { SPELL_HEALING_TOUCH } };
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
                case MOD_IRON_LAST_BASTION: return { { SPELL_LAST_STAND } };
                case MOD_IRON_WALL_OF_IRON: return { { SPELL_SHIELD_WALL } };
                default: break;
            }
        if (rune == RUNE_SWORN_AEGIS)
            switch (modifier)
            {
                case MOD_CONSECRATED_BURDEN: return { { SPELL_CONSECRATION } };
                case MOD_JUDGED_BURDEN:
                    return { { SPELL_JUDGEMENT_OF_LIGHT, SPELL_JUDGEMENT_OF_WISDOM, SPELL_JUDGEMENT_OF_JUSTICE } };
                case MOD_RIGHTEOUS_ECHO: return { { SPELL_HAMMER_OF_THE_RIGHTEOUS } };
                case MOD_HAND_OF_THE_SWORN: return { { SPELL_HAND_OF_SACRIFICE } };
                case MOD_DIVINE_GUARDIAN: return { { SPELL_DIVINE_PROTECTION } };
                case MOD_RIGHTEOUS_INTERCESSION: return { { SPELL_RIGHTEOUS_DEFENSE } };
                case MOD_SANCTIFIED_OATH: return { { SPELL_BLESSING_OF_SANCTUARY } };
                default: return {};
            }
        if (rune == RUNE_ASHEN_PYRE)
            switch (modifier)
            {
                case MOD_SEARING_KINDLING: return { { TankRunes::SPELL_SEARING_PAIN } };
                case MOD_DOOM_KINDLING: return { { SPELL_CURSE_OF_DOOM } };
                case MOD_CHAOS_COLLAPSE: return { { SPELL_CHAOS_BOLT } };
                case MOD_SOUL_ASH: return { { SPELL_SOUL_FIRE } };
                case MOD_RAIN_OF_ASH: return { { SPELL_RAIN_OF_FIRE } };
                default: return {};
            }
        if (rune == RUNE_SILVER_AEGIS)
            switch (modifier)
            {
                case MOD_RENEWED_WARD: return { { SPELL_RENEW } };
                case MOD_BINDING_WARD: return { { SPELL_BINDING_HEAL } };
                case MOD_MENDING_WARD: case MOD_MENDING_VIGIL: return { { SPELL_PRAYER_OF_MENDING } };
                case MOD_SUPPRESSING_VIGIL: return { { SPELL_PAIN_SUPPRESSION } };
                case MOD_GREATER_AEGIS: return { { SPELL_GREATER_HEAL } };
                case MOD_PRAYER_OF_SHIELDING: return { { SPELL_PRAYER_OF_HEALING } };
                default: return {};
            }
        if (rune == RUNE_SOUL_RELIQUARY)
            switch (modifier)
            {
                case MOD_SEARING_HARVEST: return { { SPELL_IMMOLATION_AURA } };
                case MOD_CHAINED_SOULS: return { { SPELL_SIGIL_OF_CHAINS } };
                case MOD_BRANDED_HARVEST: return { { SPELL_FIERY_BRAND } };
                case MOD_GLAIVE_HARVEST: return { { SPELL_THROW_GLAIVE } };
                case MOD_DEMONIC_RELIQUARY: return { { SPELL_METAMORPHOSIS_DH } };
                case MOD_BLURRED_RELIQUARY: return { { SPELL_BLUR } };
                case MOD_VOLATILE_SOULS: return { { SPELL_SPIRIT_BOMB } };
                case MOD_BULWARK_OF_SOULS: return { { SPELL_SOUL_BARRIER } };
                case MOD_SPIKED_FEAST: return { { SPELL_DEMON_SPIKES } };
                default: return {};
            }
        if (rune == RUNE_THOUSAND_WHISPERS)
            switch (modifier)
            {
                case MOD_VAMPIRIC_WHISPERS: return { { SPELL_VAMPIRIC_TOUCH } };
                case MOD_PLAGUE_WHISPERS: case MOD_DEVOURING_MADNESS: return { { SPELL_DEVOURING_PLAGUE } };
                case MOD_SEARING_WHISPERS: case MOD_SEARING_MADNESS: return { { SPELL_MIND_SEAR } };
                case MOD_DEATHLY_TIDE: return { { SPELL_SHADOW_WORD_DEATH } };
                default: return {};
            }
        if (rune == RUNE_SERAPHIC_FORM)
            switch (modifier)
            {
                case MOD_CIRCLE_OF_RADIANCE: return { { SPELL_CIRCLE_OF_HEALING } };
                case MOD_VERDANT_RADIANCE: case MOD_VERDANT_WINGS: case MOD_REJUVENATING_FLARE:
                    return { { SPELL_REJUVENATION } };
                case MOD_MENDING_FEATHERS: return { { SPELL_PRAYER_OF_MENDING } };
                case MOD_SWIFT_ASCENT: return { { SPELL_SWIFTMEND } };
                case MOD_ANCESTRAL_SERAPH: return { { SPELL_ANCESTRAL_AWAKENING } };
                case MOD_RENEWING_BLESSING: return { { SPELL_RENEW } };
                case MOD_PRAYER_OF_LIGHT: return { { SPELL_PRAYER_OF_HEALING } };
                default: return {};
            }
        if (rune == RUNE_TRUESHOT)
            switch (modifier)
            {
                case MOD_VENOM_ARROW: return { { SPELL_SERPENT_STING } };
                case MOD_CONCUSSIVE_PIERCE: return { { SPELL_CONCUSSIVE_SHOT } };
                case MOD_WIDE_TRAJECTORY: return { { SPELL_MULTI_SHOT } };
                case MOD_ARCANE_ARROW: case MOD_ARCANE_CALIBRATION: return { { SPELL_SILENCING_SHOT } };
                case MOD_MARKED_RICOCHET: return { { SPELL_HUNTERS_MARK } };
                case MOD_QUICK_RECOVERY: case MOD_FOLLOW_UP_SHOT: return { { SPELL_ARCANE_SHOT } };
                case MOD_STEADY_RECOVERY: return { { SPELL_STEADY_SHOT } };
                case MOD_MENDING_AIM: return { { SPELL_MEND_PET } };
                default: break;
            }
        if (rune == RUNE_SHATTERED_SUN)
            switch (modifier)
            {
                case MOD_LUNAR_SHARD: return { { SPELL_MOONFIRE } };
                case MOD_STORM_SHARD: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_FROZEN_FLASH: case MOD_SHATTERING_LANCE: return { { SPELL_ICE_LANCE } };
                case MOD_FLAME_BURST: return { { SPELL_FLAME_SHOCK } };
                case MOD_ICY_SHELTER: return { { SPELL_ICE_BARRIER } };
                default: break;
            }
        if (rune == RUNE_STORMBOUND_CONDUIT)
            switch (modifier)
            {
                case MOD_SUPERCHARGE: return { { SPELL_CHAIN_LIGHTNING } };
                case MOD_SHARED_CURRENT: return { { SPELL_STORMSTRIKE } };
                default: break;
            }
        if (rune == RUNE_ECHOING_THUNDER)
            switch (modifier)
            {
                case MOD_STORMHEART: return { { SPELL_LIGHTNING_SHIELD } };
                case MOD_CONSECRATED_STORM: return { { SPELL_CONSECRATION } };
                case MOD_FLAME_ECHO: return { { SPELL_FLAME_SHOCK } };
                case MOD_FROST_ECHO: return { { SPELL_ICY_TOUCH } };
                case MOD_REVENGE_OF_THE_STORM: return { { SPELL_REVENGE } };
                case MOD_TIDAL_SHIELD: return { { SPELL_EARTH_SHIELD } };
                default: break;
            }
        if (rune == RUNE_WELLSPRING)
            switch (modifier)
            {
                case MOD_RIPTIDE_SPRING: case MOD_TIDAL_SURGE: return { { SPELL_RIPTIDE } };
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
                case MOD_EARTHEN_COCOON: return { { SPELL_EARTH_SHIELD } };
                default: break;
            }
        if (rune == RUNE_DAWNBOUND_CRUSADER)
            switch (modifier)
            {
                case MOD_EARTHEN_OATH: return { { SPELL_EARTH_SHIELD } };
                case MOD_CRUSADERS_FLAME: return { { SPELL_FLAME_SHOCK } };
                case MOD_FROSTFIRE_DAWN: return { { SPELL_FROSTBOLT } };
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
                case MOD_ARCANE_HUNT: return { { SPELL_ARCANE_SHOT } };
                case MOD_STORM_HUNT: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_HEALING_COMPANION: return { { SPELL_MEND_PET } };
                default: break;
            }
        if (rune == RUNE_ARCANE_MIND && modifier == MOD_EXPANDING_INTELLECT)
            return { { SPELL_ARCANE_EXPLOSION } };
        if (rune == RUNE_GUIDING_LIGHT && modifier == MOD_GUARDIAN_STAR)
            return { { SPELL_GREATER_HEAL } };
        if (rune == RUNE_ELUNES_GUARDIAN && modifier == MOD_TWILIGHT_HUNT)
            return { { SPELL_WRATH } };
        if (rune == RUNE_ARCANE_MIND)
            switch (modifier)
            {
                case MOD_STORM_CONDUIT: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_STARFALL_EQUATION: return { { SPELL_STARFIRE } };
                case MOD_MISSILE_SHARDS: return { { SPELL_FROSTBOLT } };
                case MOD_ARCANE_CHARGE: return { { SPELL_ARCANE_EXPLOSION } };
                case MOD_EVOCATIVE_MIND: return { { SPELL_EVOCATION } };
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
                case MOD_EMBERGUARD: return { { SPELL_FIRE_WARD } };
                default: return {};
            }
        if (rune == RUNE_ASTRAL_HORIZON)
            switch (modifier)
            {
                case MOD_ORBITAL_LIGHTNING: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_STARWARD_SATELLITE: return { { SPELL_MOONFIRE } };
                case MOD_SHATTERING_ORBIT: return { { SPELL_FROST_NOVA } };
                case MOD_DISTANT_SPARK: return { { SPELL_ARCANE_SHOT } };
                case MOD_EVOKED_REMNANT: return { { SPELL_EVOCATION } };
                case MOD_ASTRAL_SHELTER: return { { SPELL_POWER_WORD_SHIELD } };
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
                case MOD_LONG_GUARD: return { { SPELL_SWIPE_BEAR } };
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
                case MOD_FROSTFEATHER: case MOD_WINTERS_BLESSING: return { { SPELL_FROSTBOLT } };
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
                case MOD_FROZEN_ECLIPSE: return { { SPELL_FROSTBOLT } };
                case MOD_TIDAL_FLARE: return { { SPELL_LIGHTNING_BOLT } };
                case MOD_TWIN_MOONS: return { { SPELL_MOONFIRE } };
                case MOD_INSECT_RENEWAL: return { { SPELL_INSECT_SWARM } };
                case MOD_ASTRAL_WARD: return { { SPELL_BARKSKIN } };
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
        float Share = 1.0f;                 // of the flight's hits (Ashen Flock: a third each)
        float Pyro = 0.0f;                  // the Pyroblast damage the Ember held
        float Cross = 0.0f;                 // a crossed or visited enemy's hit, before Share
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
        uint32 ParagonJudgmentAt = 0, ParagonShockAt = 0, DawnwardAt = 0, RighteousAt = 0, ChargeUntil = 0;
        uint32 ConsecratedChargeAt = 0, MarchAt = 0, LightFlashAt = 0;     // game ms
        uint32 LastShelter = 0;
        ObjectGuid Sheltered;                                       // the one ally holding its shield
        std::vector<std::pair<Position, uint32>> Trail;             // footsteps: where, when
        std::unordered_map<ObjectGuid, uint8> Weighed;              // enemy -> damaging ticks in a row

        // The Stormbound Conduit: Static Field's timer; the Maelstrom Weapon stacks a bolt began with; its orbs.
        uint32 StaticFieldTimer = 0;
        uint8 MaelstromBefore = 0;
        struct Ball
        {
            ObjectGuid Orb, Victim;
            uint32 Until = 0, Timer = 0;
            float Power = 0.0f;
        };
        std::vector<Ball> Balls;

        // Echoing Thunder: the field laid (where, until), its first echo, the echo and options' times (game ms).
        Position FieldAt;
        uint32 FieldMap = 0, FieldUntil = 0, EchoAt = 0, RevengeUntil = 0, ThunderBurstAt = 0, StormRageAt = 0;
        uint32 TidalShieldAt = 0;
        int32 EarthShieldHeal = 0;                  // the last of their Earth Shield's heals on them
        bool FieldFirst = false;


        // The Wandering Mist.
        int32 MistTickAmount = 0;                   // Soothing Mist's last tick (Rolling Mist)
        ObjectGuid LesserTarget;                    // the lesser Enveloping Mist's (Comforting Veil)
        // The Wellspring: Riptide's charge (until), Renewing Spring's, Guided Current's (until); game ms.
        uint32 WellRiptideUntil = 0, GuidedUntil = 0, FlowingAt = 0, RiptideSpringAt = 0;
        bool WellRenewCharge = false;
        bool WellWeaving = false;                   // Jade Current: their Chain Heal cast into Soothing Mist now
        ObjectGuid MistLast, MistWatched;           // the last channel's target; Holy Shock's or Chain Heal's
        uint32 MistGoneAt = 0, MistWatchedAt = 0;   // game ms
        uint32 RenewingMistAt = 0, TidalMistAt = 0, HolyThreadAt = 0, ChainOfJadeAt = 0, RollingAt = 0;
        uint32 JadeShelterAt = 0, EarthenCocoonAt = 0;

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
        // The Hungering Rift: its host and times (game ms), where it opened (Open Wound), its lashes.
        struct RiftState
        {
            ObjectGuid Host, Target;                // Target: At Your Back's last
            Position At, HostAt;                    // where it opened; the host at the last lash (Haunting Rift)
            uint32 Map = 0, Until = 0, LashAt = 0, Lashes = 0, HauntAt = 0, BackAt = 0;   // LashAt: the last's
            uint32 InRow = 0;                       // Open Wound's lashes in a row
            bool Pending = false, Extended = false;
        } Rift;
        // Howling North: the blade readied, its charges, the field (game ms).
        uint8 NorthBlades = 0;                      // blades Howling Blast readied
        bool NorthIcy = false, NorthField = false, NorthHorn = false;
        uint32 NorthwindAt = 0, BladeAt = 0, NorthMarks = 0, ColdRecoveryAt = 0, MendingUntil = 0;
        ObjectGuid FollowTarget;
        uint32 FollowUntil = 0, FollowStrikeUntil = 0;     // Frost Strike's Frost; its 10%/20% more (Endurance, Flow)
        float FollowStrikeMore = 1.0f;
        Position NorthFieldAt;
        uint32 NorthFieldMap = 0, NorthFieldUntil = 0, NorthFieldTimer = 0;
        // Trueshot: its pending Aimed Shot, the charges (game ms).
        ObjectGuid ExposedTarget;
        uint32 TrueshotPendingUntil = 0, MultiChargeUntil = 0, ArcaneChargeUntil = 0, FollowUpUntil = 0;
        uint32 RenewedAimAt = 0;
        // Scarlet Benediction: the allies the Hero's Echoes are on (oldest first); Temporal Anomaly's bubbles (each
        // its end, its touch's timer and the allies it touched; game ms).
        std::deque<ObjectGuid> Echoes;
        struct Anomaly
        {
            ObjectGuid Bubble;
            uint32 Until = 0, Timer = 0;
            std::set<ObjectGuid> Touched;
        };
        std::vector<Anomaly> Anomalies;
        // The Evergrove: Tranquil Grove's last growth on each ally (game ms).
        std::map<ObjectGuid, uint32> TranquilAt;
        // Iron Reckoning: the bulwark's window and what it holds (game ms).
        uint32 IronUntil = 0, IronMendAt = 0;
        float IronAbsorbed = 0.0f, IronSlamHit = 0.0f;
        ObjectGuid IronSlamTarget;
        bool IronReleased = false, IronShockwave = false, IronRevenge = false, IronCircle = false;
        bool IronDevastate = false, IronConcussive = false, IronVengeful = false;

        // The Sworn Aegis: the Burden held (health), the Sworn ally, the Oath's check, Consecrated Burden's tick.
        float Burden = 0.0f;
        ObjectGuid SwornAlly;
        uint32 OathTimer = 0, ConsecratedAt = 0;
        float ConsecratedGained = 0.0f;
        // The Ashen Pyre: its host, its Cinders, the burn and Rain of Ash (game ms).
        ObjectGuid PyreHost;
        uint8 Cinders = 0;
        uint32 PyreBurnTimer = 0, AshUntil = 0, AshTimer = 0, AshMap = 0;
        Position AshAt;
        // The Silver Aegis: the Vigils (a half kept), each Warded ally's Ward (its worth in Vigils, its size as laid,
        // half given), Prayer of Mending's jumps since its cast.
        float Vigils = 0.0f;
        struct SilverWard
        {
            float Worth = 1.0f, Size = 0.0f;
            bool HalfGiven = false;
        };
        std::map<ObjectGuid, SilverWard> Wards;
        uint8 MendingJumps = 0;
        // The Soul Reliquary: the fragments' times (oldest first), Branded Harvest's last on each enemy, Immolation
        // Aura's pulse that shatters (its kind, its moment: game ms).
        std::deque<uint32> Fragments;
        std::map<ObjectGuid, uint32> BrandedAt;
        uint8 PulseKind = 0;
        uint32 PulseAt = 0;
        // The Seraphic Form: the Radiance (fractions kept), Divine Presence's timer, the look (0 wings, 1 tree, 2
        // none), Prayer of Mending's jumps.
        float Radiance = 0.0f;
        uint32 PresenceTimer = 0;
        uint8 SeraphLook = 0, FeatherJumps = 0;

        // The Dawnbound Crusader: the vow, the mark, the echo's time and charges (game ms), Communion's turn,
        // Shared Pilgrimage's places.
        ObjectGuid Vow, DawnMark;
        uint32 DawnEchoAt = 0, FrostDawnUntil = 0, GraceUntil = 0, OathAt = 0;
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
            bool Lunar = false, Storm = false;
        };
        std::vector<Sunshard> Shards;               // oldest first
        std::set<ObjectGuid> CoreLanced;            // Broken Cores Ice Lance has struck
        uint32 StormShardAt = 0, FrozenFlashAt = 0, FlameBurstAt = 0, IcyShelterAt = 0;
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
        std::map<ObjectGuid, uint32> RimeOn, BlizzardHit;   // Runic Rime's Icy Touch; Blizzard's victims (game ms)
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
        bool MindChannel = false;                   // an empowered Arcane Missiles channelling (Mental Reserves)
        ObjectGuid MindTarget;                      // the empowered channel's target
        std::map<ObjectGuid, uint32> Blasted;       // Storm Conduit: enemies the Hero's Arcane Blast hit (game ms)
        uint32 BoltInsightAt = 0, StarfallAt = 0, ShardsAt = 0, EmpoweredAt = 0, EvocativeAt = 0;   // game ms

        // The Splintered Crown.
        uint8 Icicles = 0, IcicleAttacks = 0;

        // Phoenix Wake.
        ObjectGuid EmberHost;
        float EmberPyro = 0.0f;
        uint32 Releases = 0, ArrivedRelease = 0;
        std::vector<Flight> Flights;
        std::vector<std::pair<Position, uint32>> Scorch;    // Scorched Earth's patches: where, when
        uint32 ScorchMap = 0, ScorchTimer = 0;
        float ScorchTick = 0.0f;
        ObjectGuid LavaFlockOn;                     // Lava Flock: the Ember host a Lava Burst hit (one an Ember)
        uint32 BurnRelease = 0, EmberguardAt = 0;   // the release whose host burns; game ms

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
        bool OrbSplit = false, OrbEvoked = false;   // Starfire's split bolt waiting; Evoked Remnant spent
        uint32 SparkUntil = 0, OrbPulseAt = 0, OrbLightningAt = 0, StarwardAt = 0, ShelterAt = 0;  // game ms

        // Guiding Light.
        ObjectGuid StarBearer;
        uint32 StarUntil = 0, StarPulseTimer = 0, StarMovedAt = 0, StarArriveAt = 0, StarPulses = 0;
        uint8 StarFocus = 0;                        // Guardian Star: pulses in a row on its bearer
        bool StarTravelling = false;

        // Elune's Guardian.
        uint8 Owls = 0, OwlCount = 0;               // owls waiting to dive; owls since Guiding Wings' last
        uint32 SentinelGen = 0, SentinelUntil = 0;  // the Sentinel out (a new one's number ends the last); game ms
        std::map<ObjectGuid, std::pair<uint8, uint8>> Feathers;    // Frostfeather: an enemy's owls to dive, bursts
        uint32 CommandAt = 0, ExposedAt = 0;        // game ms

        // Astral Convergence.
        std::vector<ObjectGuid> Marked;             // enemies in the Hero's Sunlight or Moonlight, oldest first
        Position EventideAt;                        // Eventide's field (EventideUntil 0: none)
        uint32 EventideMap = 0, EventideUntil = 0, EventideTickAt = 0;   // EventideTickAt: its last tick
        float EventideTick = 0.0f;
        std::map<ObjectGuid, uint32> BoltFlares;    // a Lightning Bolt's last flare on each enemy (game ms)
        std::set<ObjectGuid> FrozenSunlight;        // Frozen Eclipse: Sunlight a Frostbolt has empowered from
        uint32 TwinMoonsAt = 0, AstralWardAt = 0;   // game ms

        // Ursoc's Champion.
        int32 GuardShield = 0;                      // the guard's absorb as raised (0: none up)
        uint8 GuardBlows = 0;                       // Unbroken's blows from this guard
        bool GuardSwiped = false, GuardStone = false, GuardThunder = false, GuardShocked = false;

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

    // Merciful Ground's heal and Shelter of the Paragon's shield: the tick (its talents and power), and the Hero's
    // healing power on top (SUPPORT_COEFFICIENT a tick). A shield takes their healing done bonuses here (an absorb
    // gets none from the core); the heal gets them as it lands.
    float ParagonSupport(Player* player, float output, bool shield)
    {
        float healing = float(player->SpellBaseHealingBonusDone(SPELL_SCHOOL_MASK_HOLY)) * SUPPORT_COEFFICIENT
            * PARAGON_SHARE;
        float done = shield ? player->GetTotalAuraMultiplier(SPELL_AURA_MOD_HEALING_DONE_PERCENT) : 1.0f;
        return (output + healing) * done;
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

    // Consecrated Charge (Charge), Sanctuary March (Divine Shield), Healing Light (Flash Heal on the ally it heals).
    void ParagonAbility(Player* player, Unit* target, uint32 firstRank, float heal)
    {
        State& state = StateOf(player);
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

    // A second of the aura (90731's tick), the revised balance draft's: its upkeep (1% of base mana, 0.75% with
    // Measured Devotion; the aura ends when it cannot be paid), then one pulse at 40% of a Consecration tick, through
    // the Manifestation picked: damage to each enemy within 8 yards (12 with Boundless Sanctity, 4 and the
    // footsteps' patches with Hallowed Footsteps; an enemy once a pulse however many it stands in), or a heal on the
    // single most injured party member (Merciful Ground), or a shield every 5 sec on one (Shelter of the Paragon).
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
        for (Unit* enemy : enemies)
        {
            float amount = output;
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
    bool Valid(Player* player, Unit* enemy);
    void PlaceDecals(Player* player, uint32 spellId, std::vector<Position> const& points);

    // The field goes with the Hero (March of the Storm, Stormheart: the small storm about them).
    bool FieldFollows(Player* player)
    {
        return HasThunderMarker(player, MOD_MARCH_OF_THE_STORM) || HasThunderMarker(player, MOD_STORMHEART);
    }

    // The unit stands in the Hero's Thunderfield.
    bool InThunderfield(Player* player, Unit* unit)
    {
        State& state = StateOf(player);
        if (FieldFollows(player))
            return player->HasAura(SPELL_THUNDERFIELD_MARCH) && unit->IsWithinDist2d(player, THUNDERFIELD_RADIUS);
        return state.FieldUntil && Now() < state.FieldUntil && state.FieldMap == player->GetMapId()
            && unit->GetExactDist2d(&state.FieldAt) <= THUNDERFIELD_RADIUS;
    }

    // Thunder Clap: the Thunderfield, where the Hero stands (Rolling Front: under their enemy within 10 yards), or
    // about them.
    void ChargeThunder(Player* player)
    {
        State& state = StateOf(player);
        int32 ms = HasThunderMarker(player, MOD_LINGERING_THUNDER) ? LINGERING_FIELD_MS : THUNDERFIELD_MS;
        uint32 until = Now() + ms;
        state.FieldUntil = until;
        state.FieldFirst = true;
        state.FieldMap = player->GetMapId();
        player->RemoveAurasDueToSpell(SPELL_THUNDERFIELD_MARCH);
        if (FieldFollows(player))
        {
            player->RemoveDynObject(SPELL_THUNDERFIELD);
            if (Aura* aura = player->AddAura(SPELL_THUNDERFIELD_MARCH, player))
            {
                aura->SetMaxDuration(ms);
                aura->SetDuration(ms);
            }
            return;
        }
        state.FieldAt = player->GetPosition();
        if (HasThunderMarker(player, MOD_ROLLING_FRONT))
            if (Unit* enemy = player->GetSelectedUnit(); Valid(player, enemy)
                && player->IsWithinDistInMap(enemy, ROLLING_FRONT_RANGE))
                state.FieldAt = enemy->GetPosition();
        PlaceDecals(player, SPELL_THUNDERFIELD, { state.FieldAt });
        if (DynamicObject* field = player->GetDynObject(SPELL_THUNDERFIELD))
            field->SetDuration(ms);                 // the field's look lasts as long as it does
        player->m_Events.AddEventAtOffset([player, until]()
        {
            if (player->IsInWorld() && StateOf(player).FieldUntil == until)
                player->RemoveDynObject(SPELL_THUNDERFIELD);
        }, Milliseconds(ms));
    }

    // Revenge in the field: the next echo 20% more (6 sec). Earth Shock on an enemy in it: 20% of attack power as
    // Nature to up to 4 within 6 yards of it (8 sec apart). Earth Shield's heal on the Hero: remembered (Tidal
    // Shield).
    void ThunderAbility(Player* player, Unit* target, uint32 firstRank, int32 heal)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_EARTH_SHIELD_HEAL)
        {
            if (target == player && heal > 0)
                state.EarthShieldHeal = heal;
            return;
        }
        if (firstRank == SPELL_REVENGE && InThunderfield(player, player))
            state.RevengeUntil = Now() + REVENGE_CHARGE_MS;
        if (firstRank == TankRunes::SPELL_EARTH_SHOCK && InThunderfield(player, target)
            && Ready(state.ThunderBurstAt, THUNDER_BURST_EVERY_MS))
        {
            state.ThunderBurstAt = Now();
            float burst = player->GetTotalAttackPowerValue(BASE_ATTACK) * THUNDER_BURST_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE);
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(player, target, THUNDER_BURST_RADIUS))
                if (count++ < THUNDER_BURST_TARGETS)
                    Strike(player, enemy, SPELL_THUNDER_BURST, burst);
        }
    }

    // Shield Slam standing in the field: the echo, 42% of the slam's damage before mitigation in a 90 degree cone 10
    // yards toward its target, up to 5 (2 sec apart); the options.
    void ThunderEcho(Player* player, Unit* target, int32 slamDamage)
    {
        State& state = StateOf(player);
        if (slamDamage <= 0 || !InThunderfield(player, player) || !Ready(state.EchoAt, ECHO_EVERY_MS))
            return;
        state.EchoAt = Now();
        ObjectGuid me = player->GetGUID();
        float damage = slamDamage * ECHO_SHARE;
        float threat = 0.0f;
        if (state.FieldFirst && HasThunderMarker(player, MOD_LINGERING_THUNDER))
            damage *= LINGERING_ECHO;
        state.FieldFirst = false;
        if (HasThunderMarker(player, MOD_MARCH_OF_THE_STORM))
            damage *= MARCH_ECHO;
        if (HasThunderMarker(player, MOD_ROLLING_FRONT))
            damage *= ROLLING_FRONT_ECHO;
        if (HasThunderMarker(player, MOD_CONSECRATED_STORM) && ConsecrationRank(player))
            for (uint32 id = SPELL_CONSECRATION; id; id = sSpellMgr->GetNextSpellInChain(id))
                if (DynamicObject* ground = player->GetDynObject(id);
                    ground && player->GetExactDist2d(ground) <= ground->GetRadius())
                {
                    damage *= CONSECRATED_ECHO;
                    threat += CONSECRATED_THREAT;
                    break;
                }
        if (state.RevengeUntil && Now() < state.RevengeUntil)
        {
            bool storm = HasThunderMarker(player, MOD_REVENGE_OF_THE_STORM);
            damage *= storm ? STORM_REVENGE_ECHO : REVENGE_ECHO;
            if (storm && Ready(state.StormRageAt, STORM_REVENGE_EVERY_MS))
            {
                state.StormRageAt = Now();
                player->ModifyPower(POWER_RAGE, STORM_REVENGE_RAGE);
            }
        }
        state.RevengeUntil = 0;
        if (HasThunderMarker(player, MOD_COMMANDING_THUNDER))
            threat += COMMANDING_THREAT;

        std::vector<Unit*> targets;
        if (target->IsAlive())
            targets.push_back(target);
        bool focused = HasThunderMarker(player, MOD_FOCUSED_PEAL);
        if (focused)
            damage *= FOCUSED_ECHO;
        else if (HasThunderMarker(player, MOD_REVERBERATING_IMPACT))
        {
            for (Unit* enemy : EnemiesAround(player, target, REVERBERATING_RADIUS))
                if (enemy != target && targets.size() < ECHO_TARGETS)
                    targets.push_back(enemy);
            target->CastSpell(target, SPELL_THUNDER_ECHO_BURST, true);
        }
        else
        {
            bool distant = HasThunderMarker(player, MOD_DISTANT_RUMBLE);
            float facing = player->GetAngle(target);
            for (Unit* enemy : EnemiesAround(player, player, distant ? DISTANT_CONE : ECHO_CONE))
                if (enemy != target && targets.size() < ECHO_TARGETS
                    && InArc(player->GetPosition(), facing, enemy->GetPosition(), ECHO_HALF_ARC))
                    targets.push_back(enemy);
            player->CastSpell(player, SPELL_THUNDER_ECHO_BURST, true);
        }

        for (Unit* enemy : targets)
        {
            float each = damage;
            if (enemy == target && HasThunderMarker(player, MOD_COMMANDING_THUNDER))
                each *= COMMANDING_MORE;
            if (HasThunderMarker(player, MOD_DISTANT_RUMBLE) && !player->IsWithinDist2d(enemy, ECHO_CONE))
                each *= DISTANT_MORE;
            if (HasThunderMarker(player, MOD_DEAFENING_IMPACT) && enemy->GetAuraOfRankedSpell(SPELL_THUNDER_CLAP, me))
                each *= DEAFENED_MORE;
            int32 points = std::max<int32>(1, int32(each));
            player->CastCustomSpell(enemy, SPELL_THUNDER_ECHO, &points, nullptr, nullptr, true);
            if (!enemy->IsAlive())
                continue;
            if (threat > 0.0f && enemy->CanHaveThreatList())
                enemy->AddThreat(player, float(points) * threat, SPELL_SCHOOL_MASK_NATURE);
            if (enemy == target)
            {
                if (HasThunderMarker(player, MOD_STORMHEART)
                    && player->GetAuraOfRankedSpell(SPELL_LIGHTNING_SHIELD, me))
                    Strike(player, enemy, SPELL_STORMHEART,
                        RunePower(player, SPELL_SCHOOL_MASK_NATURE, 0) * STORMHEART_POWER);
                if (HasThunderMarker(player, MOD_FLAME_ECHO) && enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
                    AddDot(player, enemy, SPELL_FLAME_ECHO, float(points) * FLAME_ECHO_SHARE, FLAME_ECHO_MS);
                if (HasThunderMarker(player, MOD_FROST_ECHO) && enemy->HasAura(SPELL_FROST_FEVER, me))
                {
                    Strike(player, enemy, SPELL_FROST_ECHO,
                        player->GetTotalAttackPowerValue(BASE_ATTACK) * FROST_ECHO_AP
                            * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST));
                    player->CastSpell(enemy, SPELL_FROST_ECHO_SLOW, true);
                    if (Aura* slow = enemy->GetAura(SPELL_FROST_ECHO_SLOW, me))
                    {
                        slow->SetMaxDuration(FROST_ECHO_MS);
                        slow->SetDuration(FROST_ECHO_MS);
                    }
                }
            }
            if (!HasThunderMarker(player, MOD_DEAFENING_IMPACT))
                continue;
            player->CastSpell(enemy, SPELL_DEAFENING_IMPACT, true);
            if (Aura* slow = enemy->GetAura(SPELL_DEAFENING_IMPACT, me))
            {
                slow->SetMaxDuration(DEAFENING_MS);
                slow->SetDuration(DEAFENING_MS);
            }
        }

        float hit = float(targets.size());
        if (HasThunderMarker(player, MOD_SHELTERING_REVERBERATION) && hit > 0)
        {
            player->RemoveAurasDueToSpell(SPELL_SHELTERING_REVERBERATION);
            int32 absorb = std::max<int32>(1, int32(player->GetMaxHealth()
                * std::min(SHELTERING_CAP_PCT, SHELTERING_PCT * hit) / 100.0f));
            player->CastCustomSpell(player, SPELL_SHELTERING_REVERBERATION, &absorb, nullptr, nullptr, true);
            Report(player, SPELL_SHELTERING_REVERBERATION, 'A', absorb);
            if (Aura* aura = player->GetAura(SPELL_SHELTERING_REVERBERATION))
            {
                aura->SetMaxDuration(SHELTERING_MS);
                aura->SetDuration(SHELTERING_MS);
            }
        }
        if (HasThunderMarker(player, MOD_TIDAL_SHIELD) && state.EarthShieldHeal > 0
            && player->GetAuraOfRankedSpell(SPELL_EARTH_SHIELD, me)
            && Ready(state.TidalShieldAt, TIDAL_SHIELD_EVERY_MS))
        {
            state.TidalShieldAt = Now();
            Ward(player, player, SPELL_TIDAL_SHIELD, float(state.EarthShieldHeal) * TIDAL_SHIELD_SHARE);
            if (Aura* aura = player->GetAura(SPELL_TIDAL_SHIELD, me))
            {
                aura->SetMaxDuration(TIDAL_SHIELD_MS);
                aura->SetDuration(TIDAL_SHIELD_MS);
            }
        }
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

    // A Wellspring laid on the bearer, or renewed (18 sec; Lasting Spring 22).
    void LayWell(Player* player, Unit* bearer)
    {
        int32 ms = HasWellMarker(player, MOD_LASTING_SPRING) ? LASTING_WELL_MS : WELL_MS;
        Aura* well = WellOn(player, bearer);
        if (!well)
            well = player->AddAura(SPELL_WELLSPRING_MARK, bearer);
        if (well)
        {
            well->SetMaxDuration(ms);
            well->SetDuration(ms);
        }
    }

    // A Riptide or Renew of the Hero's on the bearer with their Wellspring (direct): Riptide's charge (the
    // interaction), Riptide Spring, Renewing Spring.
    void WellTouch(Player* player, Unit* bearer, uint32 firstRank)
    {
        if (!WellOn(player, bearer))
            return;
        State& state = StateOf(player);
        if (firstRank == SPELL_RIPTIDE)
        {
            state.WellRiptideUntil = Now() + WELL_CHARGE_MS;
            if (HasWellMarker(player, MOD_RIPTIDE_SPRING))
            {
                LayWell(player, bearer);
                std::vector<Unit*> others = InjuredAllies(player, bearer, RIPTIDE_SPRING_RANGE, bearer);
                if (!others.empty() && Ready(state.RiptideSpringAt, RIPTIDE_SPRING_EVERY_MS))
                {
                    state.RiptideSpringAt = Now();
                    Mend(player, others.front(), SPELL_RIPTIDE_SPRING, WellPower(player) * RIPTIDE_SPRING_POWER);
                }
            }
        }
        else if (firstRank == SPELL_RENEW && HasWellMarker(player, MOD_RENEWING_SPRING))
        {
            LayWell(player, bearer);
            state.WellRenewCharge = true;
        }
        else if (firstRank == SPELL_HOLY_SHOCK_HEAL && HasWellMarker(player, MOD_GUIDED_CURRENT))
            state.GuidedUntil = Now() + GUIDED_MS;
    }

    // Earth Shield's heal on the bearer: their Wellspring renewed; Flowing Waters.
    void WellShield(Player* player, Unit* bearer)
    {
        if (!WellOn(player, bearer))
            return;
        LayWell(player, bearer);
        State& state = StateOf(player);
        if (!HasWellMarker(player, MOD_FLOWING_WATERS) || !Ready(state.FlowingAt, FLOWING_EVERY_MS))
            return;
        std::vector<Unit*> allies = InjuredAllies(player, bearer, FLOWING_RANGE_WELL, bearer);
        if (allies.empty())
            return;
        state.FlowingAt = Now();
        Mend(player, allies.front(), SPELL_FLOWING_WATERS, WellPower(player) * FLOWING_POWER);
    }

    // One release's heal on an ally and its Undertow (Tidal Shelter, Renewing Current, Jade Current, Shielded
    // Spring) and Widening Waters.
    void WellHeal(Player* player, Unit* from, Unit* ally, float amount)
    {
        ObjectGuid me = player->GetGUID();
        if (HasWellMarker(player, MOD_DEEP_CURRENT))
            amount *= ally->GetHealthPct() < DEEP_CURRENT_BELOW_PCT ? DEEP_CURRENT : DEEP_CURRENT_ABOVE;
        if (HasWellMarker(player, MOD_TIDAL_SURGE))
            if (Aura* riptide = ally->GetAuraOfRankedSpell(SPELL_RIPTIDE, me))
            {
                amount *= TIDAL_SURGE;
                ExtendAura(riptide, TIDAL_SURGE_MS, TIDAL_SURGE_MOST_MS);
            }
        int32 heal = std::max<int32>(1, int32(amount));
        int32 effective = Effective(ally, heal);
        if (from != ally)
            from->CastSpell(ally, SPELL_WELLSPRING_JUMP, true);
        player->CastCustomSpell(ally, SPELL_WELLSPRING_HEAL, &heal, nullptr, nullptr, true);
        if (HasWellMarker(player, MOD_WIDENING_WATERS))
            Refresh(player, ally, SPELL_WIDENING_WATERS,
                std::max<int32>(1, int32(WellPower(player) * WIDENING_POWER / WIDENING_TICKS)));
        // Jade Current: a share of the mist's tick, which gets the Hero's healing done bonuses only as it lands (its
        // amount is without them): the heal ignores their modifiers, so they go on here (paid once).
        if (HasWellMarker(player, MOD_JADE_CURRENT))
            if (AuraEffect const* mist = RankedEffect(ally, SPELL_SOOTHING_MIST, me))
                Mend(player, ally, SPELL_JADE_CURRENT, mist->GetAmount() * JADE_CURRENT_SHARE
                    * player->GetTotalAuraMultiplier(SPELL_AURA_MOD_HEALING_DONE_PERCENT));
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

    // The bearer's Wellspring released by a Chain Heal that healed them for received (before overhealing).
    void ReleaseWell(Player* player, Unit* bearer, float received)
    {
        State& state = StateOf(player);
        float range = HasWellMarker(player, MOD_LONG_REACH) ? LONG_REACH
            : HasWellMarker(player, MOD_WIDENING_WATERS) ? WIDENING_RANGE : WELL_RANGE;
        float amount = received * WELLSPRING_SHARE;
        if (HasWellMarker(player, MOD_LASTING_SPRING))
            amount *= LASTING_SPRING;
        if (HasWellMarker(player, MOD_LONG_REACH))
            amount *= LONG_REACH_MORE;
        if (HasWellMarker(player, MOD_CONCENTRATED_CURRENT))
            amount *= CONCENTRATED_CURRENT;
        if (state.WellRiptideUntil && Now() < state.WellRiptideUntil)
            amount *= WELL_RIPTIDE;
        state.WellRiptideUntil = 0;
        if (state.WellRenewCharge)
            amount *= RENEWING_SPRING;
        state.WellRenewCharge = false;
        std::vector<Unit*> allies = InjuredAllies(player, bearer, range, bearer);
        if (allies.empty())
        {
            WellHeal(player, bearer, bearer, received * BEARER_SHARE);
            return;
        }
        bool split = HasWellMarker(player, MOD_SPLIT_TRIBUTARY) && allies.size() >= SPLIT_ALLIES;
        bool guided = state.GuidedUntil && Now() < state.GuidedUntil;
        state.GuidedUntil = 0;
        std::size_t count = split ? SPLIT_ALLIES : 1;
        for (std::size_t i = 0; i < count; ++i)
            WellHeal(player, bearer, allies[i], amount * (split ? SPLIT_SHARE : 1.0f));
        if (guided && allies.size() > count)
            WellHeal(player, bearer, allies[count], amount * GUIDED_SHARE);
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

    // One Wandering Mist's heal on the ally, and what follows it: Renewing Mist, Tidal Mist, Jade Shelter, Earthen
    // Cocoon.
    void MistHeal(Player* player, Unit* ally, float raw)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        int32 amount = std::max<int32>(1, int32(raw));
        int32 effective = Effective(ally, amount);
        player->CastCustomSpell(ally, SPELL_WANDERING_MIST, &amount, nullptr, nullptr, true);
        if (HasMistMarker(player, MOD_RENEWING_MIST) && Ready(state.RenewingMistAt, RENEWING_MIST_EVERY_MS))
            if (Aura* renew = ally->GetAuraOfRankedSpell(SPELL_RENEW, me))
            {
                state.RenewingMistAt = Now();
                ExtendAura(renew, MIST_RENEW_MS, MIST_RENEW_MOST_MS);
            }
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
        if (HasMistMarker(player, MOD_JADE_SHELTER) && Ready(state.JadeShelterAt, JADE_SHELTER_EVERY_MS))
        {
            state.JadeShelterAt = Now();
            Refresh(player, ally, SPELL_JADE_SHELTER, std::max<int32>(1, int32(effective * JADE_SHELTER_SHARE)));
        }
        if (HasMistMarker(player, MOD_EARTHEN_COCOON) && HasEarthShield(player, ally)
            && Ready(state.EarthenCocoonAt, EARTHEN_COCOON_EVERY_MS))
        {
            state.EarthenCocoonAt = Now();
            Refresh(player, ally, SPELL_EARTHEN_COCOON, std::max<int32>(1, int32(effective * EARTHEN_COCOON_SHARE)));
        }
    }

    // A Wandering Mist: to the most injured ally within 20 yards of the channel target (30 with Flowing Currents), or
    // to two at 15% each (Drifting Mist); 15% more on the Hero's Renew target, 25% more below half health (Gathering
    // Mists).
    void Wander(Player* player, Unit* channelTarget, float tick)
    {
        float range = HasMistMarker(player, MOD_FLOWING_CURRENTS) ? FLOWING_RANGE : WANDER_RANGE;
        std::vector<Unit*> allies = InjuredAllies(player, channelTarget, range, channelTarget);
        bool drifting = HasMistMarker(player, MOD_DRIFTING_MIST);
        if (allies.size() > (drifting ? 2u : 1u))
            allies.resize(drifting ? 2 : 1);
        for (Unit* ally : allies)
        {
            float amount = tick * (drifting ? DRIFTING_SHARE : WANDER_SHARE);
            if (ally->GetAuraOfRankedSpell(SPELL_RENEW, player->GetGUID()))
                amount *= MIST_RENEW;
            if (HasMistMarker(player, MOD_GATHERING_MISTS) && ally->GetHealthPct() < GATHERING_BELOW_PCT)
                amount *= GATHERING_MISTS;
            MistHeal(player, ally, amount);
        }
    }

    // Holy Shock or Chain Heal begun on the Soothing Mist target (the channel then ends): their heal there still
    // counts as on the channel target (Holy Thread, Chain of Jade).
    void MistWatch(Player* player)
    {
        if (Unit* target = MistChannelTarget(player))
        {
            State& state = StateOf(player);
            state.MistWatched = target->GetGUID();
            state.MistWatchedAt = Now();
        }
    }

    // Holy Shock's heal or Chain Heal's first on the channel target: Holy Thread, Chain of Jade.
    void MistTechnique(Player* player, Unit* target, uint32 firstRank, float heal)
    {
        State& state = StateOf(player);
        bool watched = target == MistChannelTarget(player)
            || (target->GetGUID() == state.MistWatched && Now() - state.MistWatchedAt <= uint32(MIST_WATCH_MS));
        if (!watched || heal <= 0.0f)
            return;
        Unit* ally = SecondaryAlly(player, target);
        if (!ally)
            return;
        if (firstRank == SPELL_HOLY_SHOCK_HEAL && HasMistMarker(player, MOD_HOLY_THREAD)
            && Ready(state.HolyThreadAt, HOLY_THREAD_EVERY_MS))
        {
            state.HolyThreadAt = Now();
            int32 amount = std::max<int32>(1, int32(heal * HOLY_THREAD_SHARE));
            player->CastCustomSpell(ally, SPELL_HOLY_THREAD, &amount, nullptr, nullptr, true);
        }
        else if (firstRank == SPELL_CHAIN_HEAL && HasMistMarker(player, MOD_CHAIN_OF_JADE)
            && Ready(state.ChainOfJadeAt, CHAIN_OF_JADE_EVERY_MS))
        {
            state.ChainOfJadeAt = Now();
            MistHeal(player, ally, heal * CHAIN_OF_JADE_SHARE);
        }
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
            case SPELL_PHOENIX_BURN: return SPELL_PHOENIX_BURN_TICK;
            case SPELL_FLAME_ECHO: return SPELL_FLAME_ECHO_TICK;
            case SPELL_LINGERING_TORMENT: return SPELL_LINGERING_TORMENT_TICK;
            case SPELL_DECAYING_ICE: return SPELL_DECAYING_ICE_TICK;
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
            case SPELL_SMOLDERING_ASH: return SPELL_SMOLDERING_ASH_TICK;
            case SPELL_LINGERING_MADNESS: return SPELL_LINGERING_MADNESS_TICK;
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

    // One echo's effect on a unit from the vow: a heal (Chain of Grace) or a strike (Frostfire Dawn, Crusader's
    // Flame).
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

    // A Dawn Echo from the vow (scale: Steadfast's again); the Doctrine, its shape and what follows.
    void DawnEcho(Player* player, float scale)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        Unit* vow = VowOf(player);
        float power = DawnPower(player) * scale;
        // The Doctrine: a heal (and how much) or a strike.
        bool heal = true;
        float amount = power * DAWN_POWER;
        if (HasDawnMarker(player, MOD_MERCY))
            amount = power * MERCY_POWER;
        else if (HasDawnMarker(player, MOD_RETRIBUTION))
            heal = false, amount = power * RETRIBUTION_POWER;
        else if (HasDawnMarker(player, MOD_COMMUNION))
        {
            heal = !state.CommunionStrike;
            state.CommunionStrike = !state.CommunionStrike;
            amount = power * (heal ? COMMUNION_HEAL : COMMUNION_STRIKE);
        }
        else if (HasDawnMarker(player, MOD_EARTHEN_OATH) && vow->GetAuraOfRankedSpell(SPELL_EARTH_SHIELD, me))
        {
            amount = power * EARTHEN_OATH_POWER;
            Ward(player, vow, SPELL_RADIANT_WARD, power * EARTHEN_OATH_WARD);
            if (Aura* ward = vow->GetAura(SPELL_RADIANT_WARD, me))
            {
                ward->SetMaxDuration(EARTHEN_OATH_MS);
                ward->SetDuration(EARTHEN_OATH_MS);
            }
        }
        else if (HasDawnMarker(player, MOD_CRUSADERS_FLAME))
            heal = false, amount = power * CRUSADERS_FLAME_POWER;
        // The targets: the most injured allies within 10 yards of the vow, or the marked enemy within 20.
        std::vector<Unit*> targets;
        Unit* mark = DawnMarked(player);
        if (heal)
            targets = InjuredAllies(player, vow, DAWN_REACH, nullptr);
        else if (mark && mark->IsWithinDistInMap(vow, DAWN_STRIKE_REACH))
        {
            targets.push_back(mark);
            for (Unit* enemy : EnemiesAround(player, mark, SUNBURST_RADIUS))
                if (enemy != mark)
                    targets.push_back(enemy);
        }
        if (targets.empty())
            return;
        if (!heal && state.FrostDawnUntil && Now() < state.FrostDawnUntil)
        {
            state.FrostDawnUntil = 0;
            Strike(player, targets.front(), SPELL_FROSTFIRE_DAWN, power * FROSTFIRE_DAWN_POWER);
        }
        std::size_t count = 1;
        float share = 1.0f;
        if (HasDawnMarker(player, MOD_DAWNWAVE) && mark)
        {
            // From the vow toward the marked enemy: up to 3 on the way, half each.
            std::vector<Unit*> path;
            std::vector<Unit*> pool = heal ? InjuredAllies(player, vow, vow->GetExactDist2d(mark) + DAWN_REACH, nullptr)
                : EnemiesAround(player, vow, vow->GetExactDist2d(mark) + DAWN_REACH);
            for (Unit* unit : pool)
                if (path.size() < DAWNWAVE_TARGETS
                    && SegmentDist(unit->GetPosition(), vow->GetPosition(), mark->GetPosition()) <= DAWNWAVE_HALF_WIDTH)
                    path.push_back(unit);
            if (!path.empty())
            {
                targets = path;
                count = path.size();
                share = DAWNWAVE_SHARE;
            }
        }
        else if (HasDawnMarker(player, MOD_DAWNWAVE))
            count = std::min<std::size_t>(DAWNWAVE_TARGETS, targets.size()), share = DAWNWAVE_SHARE;
        count = std::min(count, targets.size());
        for (std::size_t i = 0; i < count; ++i)
            DawnTouch(player, vow, targets[i], amount * share, heal);
        std::size_t next = count;
        auto more = [&](float part)
        {
            if (next < targets.size())
                DawnTouch(player, vow, targets[next++], amount * part, heal);
        };
        if (HasDawnMarker(player, MOD_SUNBURST))
        {
            vow->CastSpell(vow, SPELL_SUNBURST, true);
            for (std::size_t i = 0; i < SUNBURST_TARGETS; ++i)
                if (next < targets.size() && targets[next]->IsWithinDist2d(vow, SUNBURST_RADIUS + DAWN_REACH))
                    more(SUNBURST_SHARE);
        }
        if (heal && state.GraceUntil && Now() < state.GraceUntil)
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

    // Crusader Strike on the marked enemy, Holy Shock, Searing Vow's Lava Lash: an echo (3 sec apart).
    void SendEcho(Player* player)
    {
        State& state = StateOf(player);
        if (!Ready(state.DawnEchoAt, DAWN_EVERY_MS))
            return;
        state.DawnEchoAt = Now();
        DawnEcho(player, 1.0f);
    }

    // The Dawnbound Crusader's other abilities (the Hero's own): Judgment marks; Crusader Strike on the mark, Holy
    // Shock (Steadfast's afterimage first) and Lava Lash on it (Searing Vow) echo; Frostbolt on it (Frostfire Dawn),
    // Chain Heal on the vow (Chain of Grace).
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
        else if (firstRank == SPELL_FROSTBOLT && target == mark && HasDawnMarker(player, MOD_FROSTFIRE_DAWN))
            state.FrostDawnUntil = Now() + DAWN_CHARGE_MS;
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

    // A barrage over on its victim: on the Hero's Shadow Word: Pain target, a patch (3 sec, renewed); Renewed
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

    // The Shadow Word: Pain patch: 10% of spell power a second to up to 3 enemies in it.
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

    // A Sunshard in the target for 10 sec (2 hosts at most, 3 with Twin Suns: a new one replaces the oldest).
    void Embed(Player* player, Unit* target, bool storm)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        auto old = std::find_if(state.Shards.begin(), state.Shards.end(),
            [target](State::Sunshard const& shard) { return shard.Host == target->GetGUID(); });
        if (old != state.Shards.end())
            state.Shards.erase(old);
        std::size_t most = HasSunMarker(player, MOD_TWIN_SUNS) ? TWIN_HOSTS : SHARD_HOSTS;
        while (state.Shards.size() >= most)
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
        shard.Lunar = HasSunMarker(player, MOD_LUNAR_SHARD) && target->GetAuraOfRankedSpell(SPELL_MOONFIRE, me);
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

    // A fracture on the host (scale: Chain Reaction's half): Frostfire to it and about it (the options' shapes), its
    // Broken Core, Flame Shock longer (Flame Burst), Scalding Ground.
    void Fracture(Player* player, Unit* host, State::Sunshard shard, float scale)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (Unit* old = ObjectAccessor::GetUnit(*player, shard.Host))
            old->RemoveAurasDueToSpell(SPELL_SUNSHARD, me);
        float power = SunPower(player);
        float main = power * FRACTURE_HOST * scale;
        if (HasSunMarker(player, MOD_TWIN_SUNS))
            main *= TWIN_SUNS;
        if (HasSunMarker(player, MOD_SOLAR_ANCHOR))
            main *= SOLAR_ANCHOR;
        float splash = power * FRACTURE_SPLASH * scale;
        Position at = host->GetPosition();
        host->CastSpell(host, SPELL_FRACTURE_LOOK, true);
        Strike(player, host, SPELL_FRACTURE, main);
        if (shard.Lunar)
            Strike(player, host, SPELL_LUNAR_SHARD, RunePower(player, SPELL_SCHOOL_MASK_ARCANE, 0) * LUNAR_POWER);
        if (shard.Storm)
            Strike(player, host, SPELL_STORM_SHARD,
                RunePower(player, SPELL_SCHOOL_MASK_NATURE, 0) * STORM_SHARD_POWER);
        std::size_t splashed = 0;
        for (Unit* enemy : EnemiesAround(player, host, FRACTURE_RADIUS))
            if (enemy != host && splashed++ < FRACTURE_TARGETS)
                Strike(player, enemy, SPELL_FRACTURE, splash);
        // Splinterstorm: a burst in a cone away from the Hero too, up to 4 more for half the host's.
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
        if (HasSunMarker(player, MOD_ORBITING_SUN))
            if (Unit* chosen = player->GetSelectedUnit(); chosen != host && Valid(player, chosen)
                && player->IsWithinDistInMap(chosen, ORBITING_RANGE))
                Strike(player, chosen, SPELL_FRACTURE, main * ORBITING_SHARE);
        if (Aura* flame = host->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
        {
            ExtendAura(flame, SUN_FLAME_MS, SUN_FLAME_MOST_MS);
            if (HasSunMarker(player, MOD_FLAME_BURST) && Ready(state.FlameBurstAt, FLAME_BURST_EVERY_MS))
                for (Unit* enemy : EnemiesAround(player, host, FLAME_BURST_RANGE))
                    if (enemy != host && !enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, me))
                    {
                        state.FlameBurstAt = Now();
                        if (Aura* copy = player->AddAura(flame->GetId(), enemy))
                        {
                            copy->SetMaxDuration(flame->GetDuration());
                            copy->SetDuration(flame->GetDuration());
                        }
                        break;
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

    // A frost spell (Frostbolt; Ice Lance with Frozen Flash) on the target: the shard it reaches fractures.
    void SunFrost(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        auto shard = ShardFor(player, target);
        if (shard == state.Shards.end())
            return;
        State::Sunshard taken = *shard;
        state.Shards.erase(shard);
        DrawAnchors(player);
        Fracture(player, target, taken, 1.0f);
    }

    // Fireball on a Broken Core: the collapse, 40% (Implosion 50% more); Chain Reaction, Second Sunrise, Icy Shelter.
    void Collapse(Player* player, Unit* host)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (!host->GetAura(SPELL_BROKEN_CORE, me))
            return;
        host->RemoveAurasDueToSpell(SPELL_BROKEN_CORE, me);
        state.CoreLanced.erase(host->GetGUID());
        float collapse = SunPower(player) * COLLAPSE_POWER * (HasSunMarker(player, MOD_IMPLOSION) ? IMPLOSION : 1.0f);
        host->CastSpell(host, SPELL_COLLAPSE_LOOK, true);
        Strike(player, host, SPELL_COLLAPSE, collapse);
        if (HasSunMarker(player, MOD_CHAIN_REACTION))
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
                break;
            }
        if (HasSunMarker(player, MOD_SECOND_SUNRISE))
        {
            ObjectGuid hostGuid = host->GetGUID();
            float again = collapse * SUNRISE_SHARE;
            player->m_Events.AddEventAtOffset([player, hostGuid, again]()
            {
                if (!player->IsInWorld() || !player->IsAlive())
                    return;
                Unit* target = ObjectAccessor::GetUnit(*player, hostGuid);
                if (!target || !target->IsAlive())
                    return;
                target->CastSpell(target, SPELL_COLLAPSE_LOOK, true);
                Strike(player, target, SPELL_COLLAPSE, again);
                std::size_t count = 0;
                for (Unit* enemy : EnemiesAround(player, target, SUNRISE_RADIUS))
                    if (enemy != target && count++ < SUNRISE_TARGETS)
                        Strike(player, enemy, SPELL_COLLAPSE, again);
            }, Milliseconds(SUNRISE_DELAY_MS));
        }
        if (HasSunMarker(player, MOD_ICY_SHELTER) && player->GetAuraOfRankedSpell(SPELL_ICE_BARRIER, me)
            && Ready(state.IcyShelterAt, ICY_SHELTER_EVERY_MS))
        {
            state.IcyShelterAt = Now();
            Ward(player, player, SPELL_ICY_SHELTER, SunPower(player) * ICY_SHELTER_POWER);
            if (Aura* aura = player->GetAura(SPELL_ICY_SHELTER, me))
            {
                aura->SetMaxDuration(ICY_SHELTER_MS);
                aura->SetDuration(ICY_SHELTER_MS);
            }
        }
    }

    // The Shattered Sun's spells (the Hero's own): Fireball (collapse, then a shard), Frostbolt (a fracture), Ice
    // Lance (its Core hit; Frozen Flash), Lightning Bolt (Storm Shard).
    void SunSpell(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        switch (firstRank)
        {
            case SPELL_FIREBALL:
                Collapse(player, target);
                if (target->IsAlive())
                    Embed(player, target, false);
                break;
            case SPELL_LIGHTNING_BOLT:
                if (HasSunMarker(player, MOD_STORM_SHARD) && target->IsAlive()
                    && Ready(state.StormShardAt, STORM_SHARD_EVERY_MS))
                {
                    state.StormShardAt = Now();
                    Embed(player, target, true);
                }
                break;
            case SPELL_FROSTBOLT:
                SunFrost(player, target);
                break;
            case SPELL_ICE_LANCE:
                if (target->GetAura(SPELL_BROKEN_CORE, me) && state.CoreLanced.insert(target->GetGUID()).second)
                {
                    bool shattering = HasSunMarker(player, MOD_SHATTERING_LANCE);
                    Strike(player, target, SPELL_CORE_LANCE, RunePower(player, SPELL_SCHOOL_MASK_FROST, 0)
                        * (shattering ? SHATTERING_LANCE_POWER : CORE_LANCE_POWER));
                    if (shattering)
                    {
                        player->RemoveAurasDueToSpell(SPELL_SHATTERING_LANCE);
                        player->CastSpell(player, SPELL_SHATTERING_LANCE, true);
                    }
                }
                if (HasSunMarker(player, MOD_FROZEN_FLASH) && Ready(state.FrozenFlashAt, FROZEN_FLASH_EVERY_MS)
                    && ShardFor(player, target) != state.Shards.end())
                {
                    state.FrozenFlashAt = Now();
                    SunFrost(player, target);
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

    // Another enemy within range of the center with the Hero's aura (the chain's first rank), but except, else
    // nullptr.
    Unit* OtherAfflicted(Player* player, Unit* center, float range, uint32 firstRank, Unit* except)
    {
        for (Unit* enemy : EnemiesAround(player, center, range))
            if (enemy != center && enemy != except && enemy->GetAuraOfRankedSpell(firstRank, player->GetGUID()))
                return enemy;
        return nullptr;
    }

    // A Rift opened (or renewed: its lashes keep their time) on the host.
    void OpenRift(Player* player, Unit* host)
    {
        State::RiftState& rift = StateOf(player).Rift;
        bool renew = rift.Until && Now() < rift.Until && rift.Host == host->GetGUID();
        if (!renew)
        {
            if (Unit* old = rift.Host ? ObjectAccessor::GetUnit(*player, rift.Host) : nullptr)
                old->RemoveAurasDueToSpell(SPELL_HUNGERING_RIFT, player->GetGUID());
            rift = State::RiftState();
            rift.Host = host->GetGUID();
            rift.Target = host->GetGUID();
            rift.At = host->GetPosition();
            rift.HostAt = host->GetPosition();
            rift.Map = player->GetMapId();
            rift.LashAt = Now();
        }
        rift.Until = Now() + RIFT_MS;
        Lasting(player, host, SPELL_HUNGERING_RIFT, RIFT_MS);
    }

    void CloseRift(Player* player)
    {
        State::RiftState& rift = StateOf(player).Rift;
        if (Unit* host = rift.Host ? ObjectAccessor::GetUnit(*player, rift.Host) : nullptr)
            host->RemoveAurasDueToSpell(SPELL_HUNGERING_RIFT, player->GetGUID());
        rift = State::RiftState();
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

    // One lash (share: At Your Back's extra one) on the host, and what follows it.
    void Lash(Player* player, Unit* host, float share)
    {
        State& state = StateOf(player);
        State::RiftState& rift = state.Rift;
        ObjectGuid me = player->GetGUID();
        float power = RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_SHADOW_BOLT);
        float lash = power * LASH_POWER * (1.0f + LASH_PER_DOT * OwnDots(player, host)) * share;
        if (HasRiftMarker(player, MOD_DEVOURING_MAW))
            lash *= DEVOURING_MAW;
        if (HasRiftMarker(player, MOD_RIFT_OPEN_WOUND))
            lash *= 1.0f + std::min(OPEN_WOUND_MOST, OPEN_WOUND_STEP * float(rift.InRow++));
        if (HasRiftMarker(player, MOD_HAUNTING_RIFT) && host->GetExactDist2d(&rift.HostAt) >= HAUNTING_DISTANCE
            && Ready(rift.HauntAt, HAUNTING_EVERY_MS))
        {
            rift.HauntAt = Now();
            lash *= HAUNTING_RIFT;
        }
        rift.HostAt = host->GetPosition();
        Aura* haunt = HasRiftMarker(player, MOD_HAUNTED_MAW) ? host->GetAuraOfRankedSpell(SPELL_HAUNT, me) : nullptr;
        if (haunt)
        {
            lash *= HAUNTED_MAW;
            ExtendAura(haunt, HAUNTED_MAW_MS, HAUNTED_MAW_MOST_MS);
        }
        bool pending = rift.Pending;
        rift.Pending = false;
        bool tongues = HasRiftMarker(player, MOD_MANY_TONGUES);
        if (pending && tongues)
            lash *= MANY_TONGUES_PENDING;
        Strike(player, host, SPELL_RIFT_LASH, lash);
        ++rift.Lashes;
        // Others: Shadow Bolt's pending one, Many Tongues, Black Breath, Painful Anchoring.
        std::set<Unit*> struck = { host };
        auto also = [&](Unit* enemy, float part)
        {
            if (enemy && struck.insert(enemy).second)
                Strike(player, enemy, SPELL_RIFT_LASH, lash * part);
        };
        if (pending && !tongues)
            also(OtherAfflicted(player, host, RIFT_REACH, SPELL_CORRUPTION, nullptr), RIFT_PENDING_SHARE);
        if (tongues)
        {
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(player, host, RIFT_REACH))
                if (enemy != host && count < MANY_TONGUES_TARGETS && OwnCorruption(player, enemy))
                {
                    ++count;
                    also(enemy, MANY_TONGUES_SHARE);
                }
        }
        if (HasRiftMarker(player, MOD_BLACK_BREATH))
        {
            float facing = player->GetAngle(host);
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(player, host, BLACK_BREATH_RANGE))
                if (enemy != host && count < BLACK_BREATH_TARGETS
                    && InArc(host->GetPosition(), facing, enemy->GetPosition(), BLACK_BREATH_HALF_ARC))
                {
                    ++count;
                    also(enemy, BLACK_BREATH_SHARE);
                }
        }
        if (HasRiftMarker(player, MOD_PAINFUL_ANCHORING) && host->GetAuraOfRankedSpell(SPELL_SHADOW_WORD_PAIN, me))
            also(OtherAfflicted(player, host, RIFT_REACH, SPELL_SHADOW_WORD_PAIN, nullptr), PAINFUL_SHARE);
        // The host's: Hellmaw, Siphon Conduit, Lingering Torment, Endless Appetite, every third lash.
        if (HasRiftMarker(player, MOD_HELLMAW) && host->GetAuraOfRankedSpell(SPELL_IMMOLATE, me))
            Strike(player, host, SPELL_HELLMAW, RunePower(player, SPELL_SCHOOL_MASK_FIRE, 0) * HELLMAW_POWER);
        if (HasRiftMarker(player, MOD_SIPHON_CONDUIT))
            if (Spell* channel = player->GetCurrentSpell(CURRENT_CHANNELED_SPELL); channel
                && channel->m_spellInfo->GetFirstRankSpell()->Id == TankRunes::SPELL_DRAIN_LIFE
                && player->GetGuidValue(UNIT_FIELD_CHANNEL_OBJECT) == host->GetGUID())
            {
                float cap = float(player->GetMaxHealth()) * SIPHON_CONDUIT_CAP_PCT / 100.0f * LASH_MS / 1000.0f;
                Mend(player, player, SPELL_SIPHON_CONDUIT, std::min(lash * SIPHON_CONDUIT_SHARE, cap));
            }
        if (HasRiftMarker(player, MOD_LINGERING_TORMENT))
            AddDot(player, host, SPELL_LINGERING_TORMENT, lash * TORMENT_SHARE, TORMENT_MS);
        if (HasRiftMarker(player, MOD_ENDLESS_APPETITE))
            if (Aura* corruption = host->GetAuraOfRankedSpell(SPELL_CORRUPTION, me))
                ExtendAura(corruption, APPETITE_MS, APPETITE_MOST_MS);
        if (rift.Lashes % 3 == 0)
        {
            if (HasRiftMarker(player, MOD_LAST_GASP))
                RiftEruption(player, host, 1.0f);
            if (HasRiftMarker(player, MOD_DOOM_ECHO) && host->GetAuraOfRankedSpell(SPELL_CURSE_OF_AGONY, me))
                Strike(player, host, SPELL_DOOM_ECHO, power * DOOM_ECHO_POWER);
        }
    }

    // The Rift's lashes, timed from its opening (2 sec apart, 1.5 in Drain Soul): a lash falling on its last moment
    // still lands, so a 6 sec Rift lashes 3 times. Its host's death (Last Gasp, Endless Appetite); At Your Back's
    // following.
    void RiftTick(Player* player, uint32 /*diff*/)
    {
        State::RiftState& rift = StateOf(player).Rift;
        if (!rift.Until)
            return;
        if (rift.Map != player->GetMapId())
        {
            CloseRift(player);
            return;
        }
        bool ending = Now() >= rift.Until;
        Unit* host = ObjectAccessor::GetUnit(*player, rift.Host);
        if (!ending && HasRiftMarker(player, MOD_AT_YOUR_BACK))
        {
            Unit* chosen = player->GetSelectedUnit();
            if (Valid(player, chosen) && OwnCorruption(player, chosen)
                && player->IsWithinDistInMap(chosen, AT_YOUR_BACK_RANGE) && chosen != host)
            {
                if (host)
                    host->RemoveAurasDueToSpell(SPELL_HUNGERING_RIFT, player->GetGUID());
                host = chosen;
                rift.Host = chosen->GetGUID();
                Lasting(player, chosen, SPELL_HUNGERING_RIFT, int32(rift.Until - Now()));
                if (Ready(rift.BackAt, AT_YOUR_BACK_EVERY_MS))
                {
                    rift.BackAt = Now();
                    Lash(player, chosen, AT_YOUR_BACK_SHARE);
                }
            }
        }
        if (!host || !host->IsAlive())
        {
            if (HasRiftMarker(player, MOD_LAST_GASP) && host && rift.Lashes % 3)
                RiftEruption(player, host, LAST_GASP_DEATH);
            Unit* next = HasRiftMarker(player, MOD_ENDLESS_APPETITE) && host
                ? OtherAfflicted(player, host, APPETITE_REACH, SPELL_CORRUPTION, host) : nullptr;
            if (!next || ending)
            {
                CloseRift(player);
                return;
            }
            rift.Host = next->GetGUID();
            rift.HostAt = next->GetPosition();
            Lasting(player, next, SPELL_HUNGERING_RIFT, int32(rift.Until - Now()));
            return;
        }
        bool reach = !HasRiftMarker(player, MOD_RIFT_OPEN_WOUND) || host->GetExactDist2d(&rift.At) <= OPEN_WOUND_REACH;
        Spell* channel = player->GetCurrentSpell(CURRENT_CHANNELED_SPELL);
        bool draining = channel && channel->m_spellInfo->GetFirstRankSpell()->Id == SPELL_DRAIN_SOUL
            && player->GetGuidValue(UNIT_FIELD_CHANNEL_OBJECT) == host->GetGUID();
        uint32 every = draining ? DRAIN_LASH_MS : LASH_MS, now = std::min(Now(), rift.Until);
        if (now - rift.LashAt >= every)
        {
            // On its time (a late update does not push the next one back), never more than one behind.
            rift.LashAt = now - rift.LashAt >= 2 * every ? now : rift.LashAt + every;
            if (reach)
                Lash(player, host, 1.0f);
            else
                rift.InRow = 0;
        }
        if (ending && rift.Until)
            CloseRift(player);
    }

    // Shadow Bolt and Death Coil (the Hero's own) with the Hungering Rift.
    void RiftHit(Player* player, Unit* target, uint32 firstRank)
    {
        State::RiftState& rift = StateOf(player).Rift;
        bool deathCoil = firstRank == SPELL_DEATH_COIL_DK || firstRank == SPELL_DEATH_COIL_WARLOCK;
        bool onHost = rift.Until && Now() < rift.Until && rift.Host == target->GetGUID();
        if (firstRank == SPELL_SHADOW_BOLT)
        {
            // On the host (a Corruption target too): renewed, and its next lash splits.
            if (onHost)
                rift.Pending = true;
            if (OwnCorruption(player, target))
                OpenRift(player, target);
            return;
        }
        if (!deathCoil || !OwnCorruption(player, target))
            return;
        OpenRift(player, target);
        // Necrotic Appetite: on the host, 2 sec more on top of the renewal (once a Rift).
        if (onHost && HasRiftMarker(player, MOD_NECROTIC_APPETITE) && !rift.Extended)
        {
            rift.Extended = true;
            rift.Until += NECROTIC_MS;
            if (Aura* aura = target->GetAura(SPELL_HUNGERING_RIFT, player->GetGUID()))
            {
                aura->SetMaxDuration(aura->GetMaxDuration() + NECROTIC_MS);
                aura->SetDuration(aura->GetDuration() + NECROTIC_MS);
            }
        }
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

    // One blade from the Hero through the target (power: its share of attack power, Rimeblade's part in it); its
    // pierce and what it leaves.
    void FrostBlade(Player* player, Unit* target, float power, bool last)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (!target->IsAlive())
            return;
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK) * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST);
        float blade = ap * power;
        if (HasNorthMarker(player, MOD_GLACIAL_EDGE))
            blade *= GLACIAL_EDGE;
        bool icy = state.NorthIcy;
        if (icy)
            blade *= HasNorthMarker(player, MOD_SHARPENED_WIND) ? SHARPENED_WIND : NORTH_ICY;
        if (HasNorthMarker(player, MOD_SHATTERING_COLD) && target->GetAura(SPELL_HUNGERING_COLD_FREEZE, me))
            blade *= SHATTERING_COLD;
        Strike(player, target, SPELL_FROST_BLADE, blade);
        // The pierce: Icy Touch's one, Winter's Reach's four, half each, on the line beyond the target.
        std::size_t pierces = HasNorthMarker(player, MOD_WINTERS_REACH) ? WINTERS_REACH_TARGETS : icy ? 1 : 0;
        if (pierces)
        {
            Position from = player->GetPosition();
            Position end = Toward(from, player->GetAngle(target), NORTH_LINE);
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(player, player, NORTH_LINE))
                if (enemy != target && count < pierces
                    && SegmentDist(enemy->GetPosition(), from, end) <= NORTH_HALF_WIDTH
                    && player->GetExactDist2d(enemy) > player->GetExactDist2d(target))
                {
                    ++count;
                    Strike(player, enemy, SPELL_FROST_BLADE, blade * NORTH_PIERCE_SHARE);
                }
        }
        if (HasNorthMarker(player, MOD_PLAGUEWIND) && target->GetAura(SPELL_BLOOD_PLAGUE, me))
            for (Unit* enemy : EnemiesAround(player, target, PLAGUEWIND_RANGE))
                if (enemy != target)
                {
                    Strike(player, enemy, SPELL_FROST_BLADE, blade * PLAGUEWIND_SHARE);
                    break;
                }
        if (state.NorthHorn)
            Strike(player, target, SPELL_HORN_OF_THE_NORTH, ap * HORN_OF_THE_NORTH_AP);
        if (HasNorthMarker(player, MOD_DECAYING_ICE))
            for (uint32 id = SPELL_DEATH_AND_DECAY; id; id = sSpellMgr->GetNextSpellInChain(id))
                if (DynamicObject* ground = player->GetDynObject(id);
                    ground && target->GetExactDist2d(ground) <= ground->GetRadius())
                {
                    AddDot(player, target, SPELL_DECAYING_ICE, blade * DECAYING_ICE_SHARE, NORTH_DOT_MS);
                    break;
                }
        if (HasNorthMarker(player, MOD_ICY_WOUND))
            AddDot(player, target, SPELL_ICY_WOUND, blade * ICY_WOUND_SHARE, NORTH_DOT_MS);
        if (!last)
            return;
        state.NorthIcy = false;
        state.NorthHorn = false;
        if (state.NorthField)
        {
            state.NorthField = false;
            state.NorthFieldAt = target->GetPosition();
            state.NorthFieldMap = player->GetMapId();
            state.NorthFieldUntil = Now() + NORTH_FIELD_MS;
            state.NorthFieldTimer = 0;
            PlaceDecals(player, SPELL_NORTH_FIELD, { state.NorthFieldAt });
        }
        // Frost Strike's follow-up on this target; the options' next Frost Strike.
        state.FollowTarget = target->GetGUID();
        state.FollowUntil = Now() + NORTH_FOLLOW_MS;
        state.FollowStrikeMore = 1.0f;
        if (HasNorthMarker(player, MOD_NORTHERN_ENDURANCE))
        {
            state.FollowStrikeMore *= ENDURANCE_STRIKE;
            Lasting(player, player, SPELL_NORTHERN_ENDURANCE, 5000);
        }
        if (HasNorthMarker(player, MOD_GLACIAL_FLOW) && target->HasAura(SPELL_FROST_FEVER, me))
            state.FollowStrikeMore *= GLACIAL_FLOW;
        state.FollowStrikeUntil = state.FollowStrikeMore > 1.0f ? Now() + NORTH_FOLLOW_MS : 0;
        if (HasNorthMarker(player, MOD_COLD_RECOVERY) && Ready(state.ColdRecoveryAt, COLD_RECOVERY_EVERY_MS))
        {
            state.ColdRecoveryAt = Now();
            for (uint32 id = SPELL_HOWLING_BLAST; id; id = sSpellMgr->GetNextSpellInChain(id))
                if (player->HasSpell(id))
                    player->ModifySpellCooldown(id, -COLD_RECOVERY_MS);
        }
        if (HasNorthMarker(player, MOD_WINTERS_MENDING))
            state.MendingUntil = Now() + WINTERS_MENDING_MS;
    }

    // A readied blade loosed at the target (Obliterate's 60%, Frost Strike's 35%; Rimeblade's three).
    void LooseBlade(Player* player, Unit* target, float power)
    {
        State& state = StateOf(player);
        if (!state.NorthBlades || !Northwind(player, target) || !Ready(state.BladeAt, BLADE_EVERY_MS))
            return;
        --state.NorthBlades;
        state.BladeAt = Now();
        if (!HasNorthMarker(player, MOD_RIMEBLADE))
        {
            FrostBlade(player, target, power, true);
            return;
        }
        ObjectGuid guid = target->GetGUID();
        for (std::size_t i = 0; i < RIMEBLADES; ++i)
            player->m_Events.AddEventAtOffset([player, guid, power, i]()
            {
                if (!player->IsInWorld() || !player->IsAlive())
                    return;
                if (Unit* unit = ObjectAccessor::GetUnit(*player, guid))
                    FrostBlade(player, unit, power * RIMEBLADE_SHARE, i + 1 == RIMEBLADES);
            }, Milliseconds(i * RIMEBLADE_SPACING_MS));
    }

    // Howling North's abilities (the Hero's own): Howling Blast marks and readies 2 blades; Obliterate and Frost
    // Strike loose them; Icy Touch and Chains of Ice on a mark charge the next; Frost Strike follows a blade up; Horn
    // of Winter (Horn of the North).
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
                state.NorthBlades = NORTH_BLADES;
            }
            ++state.NorthMarks;
            Lasting(player, target, SPELL_NORTHWIND, NORTHWIND_MS);
            return;
        }
        bool marked = Northwind(player, target);
        switch (firstRank)
        {
            case SPELL_OBLITERATE:
                LooseBlade(player, target, OBLITERATE_BLADE_AP);
                break;
            case SPELL_FROST_STRIKE:
                // The follow-up of an earlier blade first; then this one may loose its own.
                if (state.FollowUntil && Now() < state.FollowUntil && state.FollowTarget == target->GetGUID())
                {
                    state.FollowUntil = 0;
                    Strike(player, target, SPELL_NORTH_FOLLOW_UP, player->GetTotalAttackPowerValue(BASE_ATTACK)
                        * SchoolBonus(player, SPELL_SCHOOL_MASK_FROST)
                        * (HasNorthMarker(player, MOD_WINTERS_RETURN) ? WINTERS_RETURN_AP : NORTH_FOLLOW_AP));
                }
                LooseBlade(player, target, FROST_STRIKE_BLADE_AP);
                break;
            case SPELL_ICY_TOUCH:
                if (marked)
                    state.NorthIcy = true;
                break;
            case SPELL_CHAINS_OF_ICE:
                if (marked)
                    state.NorthField = true;
                break;
            default:
                break;
        }
    }

    // Horn of Winter with Horn of the North: the next blade adds Frost.
    void NorthHorn(Player* player)
    {
        if (HasNorthMarker(player, MOD_HORN_OF_THE_NORTH))
            StateOf(player).NorthHorn = true;
    }

    // Death Strike's heal after a blade (Winter's Mending: 30% more; spent).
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

    // Frost Strike's damage: Northern Endurance's and Glacial Flow's 10%/20% more (spent).
    float NorthStrikeDamage(Player* player, float damage)
    {
        State& state = StateOf(player);
        if (!state.FollowStrikeUntil)
            return damage;
        if (Now() < state.FollowStrikeUntil)
            damage *= state.FollowStrikeMore;
        state.FollowStrikeUntil = 0;
        return damage;
    }

    // The Frostbolt field's ticks (Frozen Ground: 50% more, and its slow).
    void NorthTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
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
        float tick = RunePower(player, SPELL_SCHOOL_MASK_FROST, 0) * NORTH_FIELD_POWER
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

    // Trueshot released: the Hero's Aimed Shot (its own known rank, free of cost and cooldown: Trueshot paid them),
    // made 45% stronger when it lands (TrueshotDamage).
    void ReleaseTrueshot(Player* player, Unit* target)
    {
        uint32 aimed = KnownRank(player, SPELL_AIMED_SHOT);
        if (!aimed || !target)
            return;
        StateOf(player).TrueshotPendingUntil = Now() + TRUESHOT_PENDING_MS;
        player->CastSpell(target, aimed, TRIGGERED_FULL_MASK);
    }

    // Aimed Shot's damage, Trueshot's (spent), and Arcane Shot's or Chimera Shot's (Exposed Target, Follow-Up Shot).
    float TrueshotDamage(Player* player, Unit* target, uint32 firstRank, float damage, bool triggered)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_AIMED_SHOT && triggered && state.TrueshotPendingUntil
            && Now() < state.TrueshotPendingUntil)
        {
            damage *= TRUESHOT_MORE;
            if (HasTrueshotMarker(player, MOD_PERFECT_SHOT))
                damage *= PERFECT_SHOT;
            if (HasTrueshotMarker(player, MOD_STEADY_AIM))
                damage *= STEADY_AIM_MORE;
            return damage;
        }
        if ((firstRank == SPELL_ARCANE_SHOT || firstRank == SPELL_CHIMERA_SHOT) && !triggered)
        {
            if (state.ExposedTarget == target->GetGUID() && target->GetAura(SPELL_EXPOSED_TARGET, player->GetGUID()))
            {
                damage *= HasTrueshotMarker(player, MOD_MARKED_WEAKNESS) ? MARKED_WEAKNESS : EXPOSED_MORE;
                target->RemoveAurasDueToSpell(SPELL_EXPOSED_TARGET, player->GetGUID());
                state.ExposedTarget.Clear();
            }
            if (firstRank == SPELL_ARCANE_SHOT && state.FollowUpUntil)
            {
                if (Now() < state.FollowUpUntil)
                    damage *= FOLLOW_UP_MORE;
                state.FollowUpUntil = 0;
            }
        }
        return damage;
    }

    bool TrueshotPending(Player* player)
    {
        State& state = StateOf(player);
        return state.TrueshotPendingUntil && Now() < state.TrueshotPendingUntil;
    }

    // Trueshot's Aimed Shot landing (its damage dealt, after its target's armor): the pierce, the mark, the charges,
    // the recovery. The pierce and Marked Ricochet are shares of it, armor not taken again (93379 ignores it,
    // hero_resources.cpp).
    void TrueshotLanded(Player* player, Unit* target, float hit)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        state.TrueshotPendingUntil = 0;
        bool multi = state.MultiChargeUntil && Now() < state.MultiChargeUntil;
        state.MultiChargeUntil = 0;
        bool arcane = state.ArcaneChargeUntil && Now() < state.ArcaneChargeUntil;
        state.ArcaneChargeUntil = 0;
        // The pierce behind the target.
        float share = HasTrueshotMarker(player, MOD_PIERCING_SHOT) ? PIERCING_SHARE : TRUESHOT_PIERCE_SHARE;
        if (HasTrueshotMarker(player, MOD_STEADY_AIM))
            share *= STEADY_AIM_PIERCE;
        if (multi)
            share *= MULTI_PIERCE_MORE;
        std::size_t most = TRUESHOT_PIERCES
            + (multi && HasTrueshotMarker(player, MOD_WIDE_TRAJECTORY) ? WIDE_MORE_PIERCES : 0);
        float width = multi ? WIDE_HALF_WIDTH : TRUESHOT_HALF_WIDTH;
        Position from = target->GetPosition();
        Position end = Toward(from, player->GetAngle(target), TRUESHOT_LINE);
        std::vector<Unit*> pierced;
        for (Unit* enemy : EnemiesAround(player, target, TRUESHOT_LINE))
            if (enemy != target && pierced.size() < most && SegmentDist(enemy->GetPosition(), from, end) <= width
                && player->GetExactDist2d(enemy) > player->GetExactDist2d(target))
                pierced.push_back(enemy);
        for (Unit* enemy : pierced)
            Strike(player, enemy, SPELL_TRUESHOT_PIERCE, hit * share);
        bool marked = target->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, me);
        if (marked)
        {
            state.ExposedTarget = target->GetGUID();
            Lasting(player, target, SPELL_EXPOSED_TARGET, TRUESHOT_EXPOSED_MS);
            if (HasTrueshotMarker(player, MOD_MARKED_RICOCHET))
                for (Unit* enemy : EnemiesAround(player, target, RICOCHET_RANGE))
                    if (enemy != target)
                    {
                        Strike(player, enemy, SPELL_TRUESHOT_PIERCE, hit * RICOCHET_SHARE);
                        break;
                    }
        }
        if (arcane)
        {
            float payload = player->GetTotalAttackPowerValue(RANGED_ATTACK)
                * SchoolBonus(player, SPELL_SCHOOL_MASK_ARCANE)
                * (HasTrueshotMarker(player, MOD_ARCANE_ARROW) ? ARCANE_ARROW_POWER : ARCANE_PAYLOAD_POWER);
            Strike(player, target, SPELL_ARCANE_PAYLOAD, payload);
            if (HasTrueshotMarker(player, MOD_ARCANE_CALIBRATION))
                for (std::size_t i = 0; i < pierced.size() && i < CALIBRATION_TARGETS; ++i)
                    Strike(player, pierced[i], SPELL_ARCANE_PAYLOAD, payload * CALIBRATION_SHARE);
        }
        float rap = player->GetTotalAttackPowerValue(RANGED_ATTACK);
        if (HasTrueshotMarker(player, MOD_VENOM_ARROW) && target->GetAuraOfRankedSpell(SPELL_SERPENT_STING, me))
            Strike(player, target, SPELL_VENOM_ARROW,
                rap * VENOM_ARROW_RAP * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE));
        if (HasTrueshotMarker(player, MOD_CONCUSSIVE_PIERCE) && target->GetAura(SPELL_CONCUSSIVE_SHOT, me))
            Strike(player, target, SPELL_CONCUSSIVE_PIERCE,
                rap * CONCUSSIVE_RAP * SchoolBonus(player, SPELL_SCHOOL_MASK_NORMAL));
        if (HasTrueshotMarker(player, MOD_QUICK_RECOVERY))
            for (uint32 id = SPELL_ARCANE_SHOT; id; id = sSpellMgr->GetNextSpellInChain(id))
                if (player->HasSpell(id))
                    player->ModifySpellCooldown(id, -QUICK_RECOVERY_MS);
        if (HasTrueshotMarker(player, MOD_HUNTERS_MOBILITY))
            Lasting(player, player, SPELL_HUNTERS_MOBILITY, 4000);
        if (HasTrueshotMarker(player, MOD_FOLLOW_UP_SHOT))
            state.FollowUpUntil = Now() + FOLLOW_UP_MS;
        if (HasTrueshotMarker(player, MOD_STEADY_RECOVERY))
        {
            player->RemoveAurasDueToSpell(SPELL_STEADY_RECOVERY);
            player->CastSpell(player, SPELL_STEADY_RECOVERY, true);
        }
        if (HasTrueshotMarker(player, MOD_MENDING_AIM) && Ready(state.RenewedAimAt, MENDING_AIM_EVERY_MS))
            if (Pet* pet = player->GetPet(); pet && pet->IsAlive() && pet->GetAuraOfRankedSpell(SPELL_MEND_PET, me))
            {
                state.RenewedAimAt = Now();
                Mend(player, pet, SPELL_MENDING_AIM, float(pet->GetMaxHealth()) * MENDING_AIM_PCT / 100.0f);
            }
    }

    // Trueshot's charges: Multi-Shot (a wider line), Silencing Shot (the payload).
    void TrueshotCharge(Player* player, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_MULTI_SHOT)
            state.MultiChargeUntil = Now() + TRUESHOT_CHARGE_MS;
        else if (firstRank == SPELL_SILENCING_SHOT)
            state.ArcaneChargeUntil = Now() + TRUESHOT_CHARGE_MS;
    }

    // Trueshot (2 sec; Steady Aim's 2.5) in Aimed Shot's place while the rune is bound.
    void TeachTrueshot(Player* player, bool bound)
    {
        bool steady = bound && HasTrueshotMarker(player, MOD_STEADY_AIM);
        LegendaryRunes::ReplaceAbility(player, steady ? SPELL_TRUESHOT : SPELL_TRUESHOT_STEADY, { SPELL_AIMED_SHOT },
            false);
        LegendaryRunes::ReplaceAbility(player, steady ? SPELL_TRUESHOT_STEADY : SPELL_TRUESHOT, { SPELL_AIMED_SHOT },
            bound);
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

    // Each bubble: every 0.5 sec, the allies within 4 yards of it it has not touched yet shielded and Echoed.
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
                        AddEcho(player, ally);
                    }
            }
            ++itr;
        }
    }

    // Stasis: Holy Light, Flash of Light, Flash Heal and Greater Heal instant, 3 casts in all (one aura for the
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

    // The Crimson Burst: up to 5 injured allies within 15 yards of the heal's target, 60% of it.
    void CrimsonBurst(Player* player, Unit* target, float heal)
    {
        std::vector<Unit*> allies = InjuredAllies(player, target, CRIMSON_BURST_RANGE, nullptr);
        if (allies.size() > CRIMSON_BURST_ALLIES)
            allies.resize(CRIMSON_BURST_ALLIES);
        bool absolve = HasScarletMarker(player, MOD_CRIMSON_ABSOLUTION);
        for (Unit* ally : allies)
        {
            Mend(player, ally, SPELL_CRIMSON_BURST, heal * CRIMSON_BURST_SHARE);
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
    // ally: at 5 Benediction, the Crimson Burst; their Echo there spent for the repeat and a Benediction; their Bloom
    // there opened.
    void ScarletDirectHeal(Player* player, Unit* target, uint32 firstRank, float heal)
    {
        if (player->HasAura(SPELL_STASIS_PRIEST) || player->HasAura(SPELL_STASIS_PALADIN))
            SpendStasis(player, firstRank);
        if (SpendBenediction(player))
            CrimsonBurst(player, target, heal);
        if (TakeEcho(player, target))
        {
            Unit* beacon = HasScarletMarker(player, MOD_LIFEBINDERS_VOW) ? BeaconOf(player) : nullptr;
            float share = beacon == target ? LIFEBINDER_SHARE
                : HasScarletMarker(player, MOD_RESONANT_ECHO) ? RESONANT_ECHO_SHARE : SCARLET_ECHO_SHARE;
            float repeat = heal * share;
            Mend(player, target, SPELL_SCARLET_ECHO_HEAL, repeat);
            if (HasScarletMarker(player, MOD_LINGERING_LIGHT))
            {
                int32 tick = std::max<int32>(1, int32(TickBeforeHealingDone(player,
                    repeat * LINGERING_SHARE / float(LINGERING_LIGHT_MS / IN_MILLISECONDS))));
                Lasting(player, target, SPELL_LINGERING_LIGHT, LINGERING_LIGHT_MS, &tick);
            }
            GainBenediction(player);
            if (HasScarletMarker(player, MOD_ECHO_CHAMBER))
                for (Unit* ally : InjuredAllies(player, target, ECHO_CHAMBER_RANGE, target))
                    if (!Echoed(player, ally))
                    {
                        AddEcho(player, ally);
                        break;
                    }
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

    // Verdant Embrace (Binding Heal's or Divine Favor's place): a leap to the ally, 120% of spell power, Echoed.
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

    // Reversion (Renew's place): 15% of spell power every 2 sec for 12 sec; counts as Renew for the rune.
    void Reversion(Player* player, Unit* ally)
    {
        int32 tick = std::max<int32>(1,
            int32(TickBeforeHealingDone(player, RuneHealing(player, SPELL_SCHOOL_MASK_HOLY) * REVERSION_TICK)));
        Lasting(player, ally, SPELL_REVERSION_HOT, REVERSION_MS, &tick);
        ScarletRenew(player, ally, REVERSION_MS);
    }

    // Dream Breath (Prayer of Healing's place): up to 5 allies in a 15 yard cone before the Hero, most injured first,
    // 80% of spell power and 30% of it over 6 sec; with 5 Benediction, spent: 50% more and every one Echoed.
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

    // Spiritbloom (Greater Heal's or Holy Light's place): 150% of spell power on the ally, counting as the heal it
    // replaces, and half of it on each of the 3 most injured other allies within 15 yards; with 5 Benediction,
    // spent: whole. Its heals are the Priest's Greater Heal or the Paladin's Holy Light (their talents raise them).
    void Spiritbloom(Player* player, Unit* ally)
    {
        bool spent = SpendBenediction(player);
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

    // An extra Rejuvenation (15 sec): each 3 sec as much as the Hero's own Rejuvenation on the ally heals.
    void GrowExtra(Player* player, Unit* ally, uint32 spellId)
    {
        Aura* own = ally->GetAuraOfRankedSpell(SPELL_REJUVENATION, player->GetGUID());
        AuraEffect const* effect = own ? own->GetEffect(EFFECT_0) : nullptr;
        if (!effect)
            return;
        float tick = float(effect->GetAmount());
        if (HasGroveMarker(player, MOD_GROVE_DEEP_ROOTS))
            tick *= DEEP_ROOTS;
        if (HasGroveMarker(player, MOD_GROVE_THORNED) && ally->GetAuraOfRankedSpell(SPELL_THORNS, player->GetGUID()))
            tick *= THORNED_GROVE;
        int32 points = std::max<int32>(1, int32(tick));
        Lasting(player, ally, spellId, GROVE_ECHO_MS, &points);
    }

    // One more Rejuvenation on the ally: their own if it had none (the Hero's known rank, free), else the next
    // extra one; at the full stack, every extra one renewed. Grove Shelter: reaching the full stack shields it.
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
            return;
        }
        for (uint32 extra = 0; extra + 1 < most; ++extra)
            if (!ally->HasAura(SPELL_SECOND_REJUVENATION + extra, me))
            {
                GrowExtra(player, ally, SPELL_SECOND_REJUVENATION + extra);
                break;
            }
        if (stacks + 1 >= most && HasGroveMarker(player, MOD_GROVE_SHELTER))
            Ward(player, ally, SPELL_GROVE_SHELTER, RuneHealing(player, SPELL_SCHOOL_MASK_NATURE) * GROVE_SHELTER);
    }

    // The ally grown to the full stack (Swift Grove, Innervating Grove).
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

    // The Hero's own Rejuvenation landed on the target (before: the stacks it had then; full: it was at full health
    // then). On their Rejuvenation it grows a stack; at full health or on a full stack it seeks the most injured ally
    // instead (taken back off the target if it had none). Nature's Swiftness (Swift Grove): the full stack, spent.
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
        bool swift = HasGroveMarker(player, MOD_GROVE_SWIFT) && player->HasAura(SPELL_NATURES_SWIFTNESS_DRUID);
        if (swift)
        {
            player->RemoveAurasDueToSpell(SPELL_NATURES_SWIFTNESS_DRUID);
            GrowFull(player, grows);
            return;
        }
        if (grows != target || before)
            GrowStack(player, grows);
    }

    // The Evergrove's other heals: Wild Growth (grown counts its allies a cast), Regrowth's Root, Lifebound's bloom,
    // Tranquil Grove, Rooted Touch, Innervating Grove.
    void GroveHeal(Player* player, Unit* target, uint32 firstRank, uint8& grown)
    {
        if (!player->IsFriendlyTo(target))
            return;
        bool has = GroveStacks(player, target) > 0;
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
            case SPELL_REGROWTH:
                if (has && HasGroveMarker(player, MOD_GROVE_REGROWTHS_ROOT))
                    GrowStack(player, target);
                break;
            case SPELL_LIFEBLOOM_BLOOM:
                if (HasGroveMarker(player, MOD_GROVE_LIFEBOUND))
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
            case SPELL_HEALING_TOUCH:
                if (has && HasGroveMarker(player, MOD_GROVE_ROOTED_TOUCH))
                    for (uint32 extra = 0; extra < GROVE_STACK; ++extra)
                        if (target->HasAura(SPELL_SECOND_REJUVENATION + extra, player->GetGUID()))
                            GrowExtra(player, target, SPELL_SECOND_REJUVENATION + extra);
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

    // Overgrowth: Swiftmend on a full stack, 30% of its heal to up to 3 injured allies within 10 yards.
    void GroveOvergrowth(Player* player, Unit* target, float heal)
    {
        if (!HasGroveMarker(player, MOD_GROVE_OVERGROWTH) || GroveExtras(player, target) + 1 < GroveMost(player))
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

    // Shield Block: the Iron Bulwark (14 sec, 15% of maximum health; Fortified 20% more, Last Bastion 5% more under
    // Last Stand), its window begun again.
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
        float pct = IRON_BULWARK_PCT;
        if (HasIronMarker(player, MOD_IRON_LAST_BASTION)
            && (player->HasAura(SPELL_LAST_STAND) || player->HasAura(SPELL_LAST_STAND_AURA)))
            pct += LAST_BASTION_PCT;
        float amount = float(player->GetMaxHealth()) * pct / 100.0f;
        if (HasIronMarker(player, MOD_IRON_FORTIFIED_BULWARK))
            amount *= FORTIFIED_BULWARK;
        Ward(player, player, SPELL_IRON_BULWARK, amount);
        if (Aura* bulwark = player->GetAura(SPELL_IRON_BULWARK, player->GetGUID()))
        {
            bulwark->SetMaxDuration(int32(IRON_BULWARK_MS));    // the spell's own is 4 sec
            bulwark->SetDuration(int32(IRON_BULWARK_MS));
        }
    }

    // The Iron impact: 20% of Shield Slam's hit (slamHit) plus half of what the bulwark absorbed (at most half their
    // attack power), to every enemy around the Hero (8 yards; 10 after Thunder Clap, 12 with Shaking Ground).
    void IronImpact(Player* player, Unit* primary, float slamHit, float more)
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
            if (HasIronMarker(player, MOD_IRON_COMMANDING_FORCE))
                enemy->AddThreat(player, hit * IRON_COMMANDING_THREAT, SPELL_SCHOOL_MASK_NORMAL);
        }
        if (!enemies.empty())                       // the impact mends the Hero: 2% of their health an enemy hit
            Mend(player, player, SPELL_IRON_MENDING, float(player->GetMaxHealth())
                * std::min(IRON_MEND_PCT * float(enemies.size()), IRON_MEND_MOST_PCT) / 100.0f);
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
        // Shield Block comes round sooner: Shield Slam 4 sec, Revenge 2, Devastate 1.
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
                    IronImpact(player, target, hit, 1.0f);
                }
                break;
            case SPELL_SHOCKWAVE:
                if (HasIronMarker(player, MOD_IRON_SHOCKWAVE) && !state.IronShockwave)
                {
                    state.IronShockwave = true;
                    IronImpact(player, target, state.IronSlamHit, SHOCKWAVE_RECKONING);
                }
                break;
            case SPELL_REVENGE:
                state.IronRevenge = true;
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
        IronImpact(player, primary, state.IronSlamHit, IMMOVABLE_MORE);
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
        CloseRift(player);
        state.NorthFieldUntil = 0;
        player->RemoveDynObject(SPELL_NORTH_FIELD);
        player->RemoveDynObject(SPELL_SOLAR_ANCHOR);
        state.ScaldUntil = 0;
        player->RemoveDynObject(SPELL_SCALDING_GROUND);
        DismissBeast(player);
        ClearNewest(player);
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
    // all of it at once (Executioner 40% more), in 3 quick cuts (Thousand Cuts, 15% more; one bleed with Open Wound)
    // or with up to 3 more enemies within 8 yards at half (Shadow Cleave). Then the aftermath.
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
            float cut = amount * THOUSAND_CUTS / CUTS;
            ObjectGuid target = victim->GetGUID();
            for (uint32 i = 0; i < CUTS; ++i)
                player->m_Events.AddEventAtOffset([player, target, cut]()
                {
                    Unit* unit = ObjectAccessor::GetUnit(*player, target);
                    if (player->IsInWorld() && Valid(player, unit))
                        PhantomBlow(player, unit, cut);
                }, Milliseconds(i * CUT_SPACING_MS));
        }
        else if (HasBladeMarker(player, MOD_THOUSAND_CUTS))
            PhantomBlow(player, victim, amount * THOUSAND_CUTS);
        else
            PhantomBlow(player, victim, amount);
        if (HasBladeMarker(player, MOD_SHADOW_CLEAVE))
        {
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(player, victim, CLEAVE_RADIUS))
                if (enemy != victim && count++ < CLEAVE_TARGETS)
                    PhantomBlow(player, enemy, amount * CLEAVE_SHARE);
        }
        Lasting(player, player, SPELL_PHANTOM_RUSH, PHANTOM_RUSH_MS);
        if (HasBladeMarker(player, MOD_VANISHING_ACT))
            Lasting(player, player, SPELL_VANISHING_ACT, VANISHING_ACT_MS);
        PhantomAftermath(player, victim, amount);
    }

    // Eviscerate's hit: the phantom, twice it, 0.6 sec later (0.1 with Quick Death; 2 sec and 40% more with
    // Patient Killer; 20% more as Open Wound's bleed).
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

    // A Spectral Beast for ms on the pet's enemy (else the Hero's target), at its side; 8 at most (the oldest simply
    // goes, no farewell). Needs a living pet and an enemy.
    void Unleash(Player* player, uint32 ms)
    {
        Pet* pet = player->GetPet();
        if (!pet || !pet->IsAlive())
            return;
        Unit* target = pet->GetVictim();
        if (!Valid(player, target))
            target = player->GetSelectedUnit();
        if (!Valid(player, target) || !player->IsWithinDistInMap(target, BEAST_RANGE))
            return;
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

    // Arcane Shot on a beast's target: its next bite there 20% more (Arcane Hunt 40%; one charge, 6 sec).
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

    // ---- The rune rework's new runes: shared ------------------------------------------------------------------

    constexpr float RUNE_SHIELD_TIMES = 3.0f, RUNE_HEALING_TIMES = 3.0f;    // rune_power.cpp's shield and healing power

    // A spell's cooldown (the Hero's known rank) ms shorter, once the cast has started it.
    void CutCooldownSoon(Player* player, uint32 firstRank, int32 ms)
    {
        uint32 rank = KnownRank(player, firstRank);
        if (!rank || ms <= 0)
            return;
        ObjectGuid guid = player->GetGUID();
        player->m_Events.AddEventAtOffset([player, guid, rank, ms]()
        {
            if (player->IsInWorld() && player->GetGUID() == guid && player->GetSpellCooldownDelay(rank))
                player->ModifySpellCooldown(rank, -ms);
        }, 1ms);
    }

    // An absorb of the Hero's on the unit added to what is left of their last one (fresh and most before rune power,
    // which raises the whole as it lands; most 0: no cap), lasting ms.
    void AddWard(Player* player, Unit* unit, uint32 spellId, float fresh, float most, int32 ms)
    {
        float left = 0.0f;
        if (AuraEffect* old = unit->GetAuraEffect(spellId, EFFECT_0, player->GetGUID()))
            left = float(old->GetAmount()) / RUNE_SHIELD_TIMES;
        float total = left + fresh;
        if (most > 0.0f)
            total = std::min(total, std::max(most, left));
        Ward(player, unit, spellId, total);
        if (Aura* aura = unit->GetAura(spellId, player->GetGUID()))
        {
            aura->SetMaxDuration(ms);
            aura->SetDuration(ms);
        }
    }

    // A stacking aura of the Hero's on the unit at stacks (none: gone), its duration renewed (ms; 0 its spell's).
    void SetStacks(Player* player, Unit* unit, uint32 spellId, uint32 stacks, int32 ms = 0)
    {
        Aura* aura = unit->GetAura(spellId, player->GetGUID());
        if (!stacks)
        {
            if (aura)
                aura->Remove();
            return;
        }
        if (!aura)
            aura = player->AddAura(spellId, unit);
        if (!aura)
            return;
        aura->SetStackAmount(uint8(std::min<uint32>(stacks, 255)));
        if (ms)
        {
            aura->SetMaxDuration(ms);
            aura->SetDuration(ms);
        }
        else
            aura->RefreshDuration();
    }

    // The Hero's party members (the Hero among them) within range of center, alive, nearest it first.
    std::vector<Unit*> PartyNear(Player* player, WorldObject* center, float range)
    {
        std::vector<Unit*> allies;
        for (Unit* ally : AlliesAround(player, range + player->GetExactDist(center)))
            if (ally->IsWithinDistInMap(center, range))
                allies.push_back(ally);
        std::sort(allies.begin(), allies.end(), [center](Unit* a, Unit* b)
        {
            return center->GetExactDist(a) < center->GetExactDist(b);
        });
        return allies;
    }

    // The Hero's spell critical strike chance of a school (percent).
    float SchoolCrit(Player* player, SpellSchools school)
    {
        return player->GetFloatValue(static_cast<uint16>(PLAYER_SPELL_CRIT_PERCENTAGE1) + school);
    }

    // ---- The Sworn Aegis ---------------------------------------------------------------------------------------

    bool HasSwornMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_SWORN_MODIFIER_FIRST, modifier);
    }

    float PctOfHealth(Unit* unit, float pct)
    {
        return float(unit->GetMaxHealth()) * pct / 100.0f;
    }

    // A share of an ally's damage moving onto the Hero through the Oath: its moment and how much of it reaches them
    // (Sanctified Oath), so the Burden does not count it twice and the blow is lowered as it lands.
    struct OathSplit
    {
        uint32 At = 0;
        float Cut = 1.0f;
    };
    std::unordered_map<ObjectGuid, OathSplit> oathSplits;

    bool Splitting(Player* player)
    {
        auto split = oathSplits.find(player->GetGUID());
        return split != oathSplits.end() && split->second.At == Now();
    }

    // The Burden's buff: a stack each 1% of the Hero's maximum health it holds.
    void ShowBurden(Player* player)
    {
        uint32 stacks = uint32(StateOf(player).Burden * 100.0f / std::max(1.0f, float(player->GetMaxHealth())));
        SetStacks(player, player, SPELL_BURDEN, std::min<uint32>(stacks, 100));
    }

    // The Hero's Hand of Sacrifice still on the Sworn ally.
    bool SacrificeHeld(Player* player)
    {
        State& state = StateOf(player);
        Unit* ally = state.SwornAlly ? ObjectAccessor::GetUnit(*player, state.SwornAlly) : nullptr;
        return ally && ally->GetAura(SPELL_HAND_OF_SACRIFICE, player->GetGUID());
    }

    // Burden gathered (health): twice as fast in Divine Protection (three times with Divine Guardian), 50% more while
    // Hand of the Sworn's Hand of Sacrifice lasts; never past the Hero's maximum health.
    void GatherBurden(Player* player, float amount)
    {
        if (amount <= 0.0f || !player->HasAura(SPELL_RUNE_SWORN_AEGIS))
            return;
        if (player->HasAura(SPELL_DIVINE_PROTECTION))
            amount *= HasSwornMarker(player, MOD_DIVINE_GUARDIAN) ? GUARDIAN_GATHER : PROTECTION_GATHER;
        if (HasSwornMarker(player, MOD_HAND_OF_THE_SWORN) && SacrificeHeld(player))
            amount *= SWORN_HAND_GATHER;
        State& state = StateOf(player);
        state.Burden = std::min(float(player->GetMaxHealth()), state.Burden + amount);
        ShowBurden(player);
    }

    // The Oath on each party member within 30 yards while the Hero's Holy Shield holds (10%, Heavy Oath 15%), off
    // everyone else; checked every second (the aura lasts 3).
    void OathTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        state.OathTimer += diff;
        if (state.OathTimer < OATH_CHECK_MS)
            return;
        state.OathTimer = 0;
        Group* group = player->GetGroup();
        if (!group)
            return;
        bool holding = player->IsAlive() && player->GetAuraOfRankedSpell(SPELL_HOLY_SHIELD);
        int32 pct = int32(HasSwornMarker(player, MOD_HEAVY_OATH) ? HEAVY_OATH_PCT : OATH_PCT);
        for (GroupReference* ref = group->GetFirstMember(); ref; ref = ref->next())
        {
            Player* member = ref->GetSource();
            if (!member || member == player || !member->IsInMap(player))
                continue;
            Aura* oath = member->GetAura(SPELL_OATH, player->GetGUID());
            if (!holding || !member->IsAlive() || !member->IsWithinDistInMap(player, OATH_RANGE))
            {
                if (oath)
                    oath->Remove();
                continue;
            }
            if (oath)
            {
                if (AuraEffect* effect = oath->GetEffect(EFFECT_0); effect && effect->GetAmount() != pct)
                    effect->ChangeAmount(pct);
                oath->RefreshDuration();
                continue;
            }
            player->CastCustomSpell(member, SPELL_OATH, &pct, nullptr, nullptr, true);
        }
    }

    // What the Hero takes from an enemy: 25% of it from their target (Martyr's Resolve 33%), 3% from the others;
    // Shield of Grace: a blow Holy Shield blocks, 0.5% of maximum health. The Oath's share is counted where it splits.
    void BurdenTaken(Player* player, Unit* attacker, float taken, bool blocked)
    {
        if (Splitting(player))
            return;
        if (blocked && HasSwornMarker(player, MOD_SHIELD_OF_GRACE) && player->GetAuraOfRankedSpell(SPELL_HOLY_SHIELD))
            GatherBurden(player, PctOfHealth(player, GRACE_PCT));
        bool target = player->GetTarget() == attacker->GetGUID();
        float share = target ? (HasSwornMarker(player, MOD_MARTYRS_RESOLVE) ? MARTYRS_TARGET : BURDEN_TARGET)
            : BURDEN_OTHERS;
        GatherBurden(player, taken * share);
    }

    // A share of a party member's damage moving onto the Hero (the Oath, or their Hand of Sacrifice): all of it
    // Burden (the Oath's 125% with Heavy Oath); the Oath's reaches them 35% lower with Sanctified Oath. An ally out of
    // the Hero's party or reach keeps their damage.
    void OathSplitting(Player* player, Unit* ally, uint32 spellId, uint32& split)
    {
        bool oath = spellId == SPELL_OATH;
        if (oath && (!ally->IsInMap(player) || !ally->IsWithinDistInMap(player, OATH_RANGE)
            || !ally->IsPlayer() || !player->IsInSameGroupWith(ally->ToPlayer())))
        {
            split = 0;
            return;
        }
        float gathered = float(split);
        if (oath && HasSwornMarker(player, MOD_HEAVY_OATH))
            gathered *= HEAVY_OATH_GATHER;
        GatherBurden(player, gathered);
        oathSplits[player->GetGUID()] = { Now(),
            oath && HasSwornMarker(player, MOD_SANCTIFIED_OATH) ? SANCTIFIED_LESS : 1.0f };
    }

    // Avenger's Shield's return: the Hero warded for 50% of the Burden thrown (Bulwark of Faith 7% more), each party
    // member within 30 yards for 2.5% (Shared Aegis twice, Bulwark of Faith half, the Sworn ally twice), 15 sec
    // (Lasting Aegis 22 and 5% more), each added to what is left of the last. The Burden is spent.
    void AegisReturn(Player* player, float burden)
    {
        State& state = StateOf(player);
        bool lasting = HasSwornMarker(player, MOD_LASTING_AEGIS);
        int32 ms = lasting ? LASTING_MS : AEGIS_MS;
        float more = lasting ? LASTING_MORE : 1.0f;
        float self = burden * AEGIS_SELF_SHARE * more
            * (HasSwornMarker(player, MOD_BULWARK_OF_FAITH) ? BULWARK_SELF : 1.0f);
        if (self >= 1.0f)
            AddWard(player, player, SPELL_AEGIS_WARD, self, 0.0f, ms);
        float party = burden * AEGIS_PARTY_SHARE * more;
        if (HasSwornMarker(player, MOD_SHARED_AEGIS))
            party *= SHARED_PARTY;
        if (HasSwornMarker(player, MOD_BULWARK_OF_FAITH))
            party *= BULWARK_PARTY;
        for (Unit* ally : PartyNear(player, player, OATH_RANGE))
            if (ally != player && party >= 1.0f)
                AddWard(player, ally, SPELL_AEGIS_WARD,
                    party * (ally->GetGUID() == state.SwornAlly ? SWORN_MORE : 1.0f), 0.0f, ms);
        state.SwornAlly.Clear();
        state.Burden = 0.0f;
        ShowBurden(player);
    }

    // Righteous Echo: Hammer of the Righteous adds 1.5% of the Hero's maximum health (before rune power) to every Aegis
    // Ward of theirs still holding.
    void RighteousEcho(Player* player)
    {
        int32 more = int32(PctOfHealth(player, ECHO_PCT) * RUNE_SHIELD_TIMES);
        for (Unit* ally : AlliesAround(player, 100.0f))
            if (AuraEffect* ward = ally->GetAuraEffect(SPELL_AEGIS_WARD, EFFECT_0, player->GetGUID()))
                ward->ChangeAmount(ward->GetAmount() + more);
    }

    // The Sworn Aegis's other abilities (cast): Hammer of the Righteous and Shield of Righteousness (3 sec off
    // Avenger's Shield; Righteous Echo), Hand of Sacrifice (its ally Sworn; Hand of the Sworn), Righteous Defense (3%
    // of maximum health and 1% an enemy at its ally; Righteous Intercession), Divine Protection (Divine Guardian), a
    // Judgement (Judged Burden).
    void SwornAbility(Player* player, Unit* target, uint32 firstRank)
    {
        switch (firstRank)
        {
            case SPELL_HAMMER_OF_THE_RIGHTEOUS:
            case SPELL_SHIELD_OF_RIGHTEOUSNESS:
                if (uint32 rank = KnownRank(player, SPELL_AVENGERS_SHIELD); rank && player->GetSpellCooldownDelay(rank))
                    player->ModifySpellCooldown(rank, -AEGIS_SOONER_MS);
                if (firstRank == SPELL_HAMMER_OF_THE_RIGHTEOUS && HasSwornMarker(player, MOD_RIGHTEOUS_ECHO))
                    RighteousEcho(player);
                break;
            case SPELL_HAND_OF_SACRIFICE:
                if (target && target != player)
                    StateOf(player).SwornAlly = target->GetGUID();
                if (HasSwornMarker(player, MOD_HAND_OF_THE_SWORN))
                    CutCooldownSoon(player, SPELL_HAND_OF_SACRIFICE, HAND_SOONER_MS);
                break;
            case SPELL_RIGHTEOUS_DEFENSE:
            {
                bool intercession = HasSwornMarker(player, MOD_RIGHTEOUS_INTERCESSION);
                std::size_t pulled = target ? std::min(target->getAttackers().size(), DEFENSE_MOST_ENEMIES) : 0;
                GatherBurden(player, PctOfHealth(player, (intercession ? INTERCESSION_PCT : DEFENSE_PCT)
                    + DEFENSE_PER_ENEMY_PCT * float(pulled)));
                if (intercession)
                    if (Unit* enemy = player->GetSelectedUnit(); Valid(player, enemy))
                        Lasting(player, enemy, SPELL_INTERCESSION, INTERCESSION_MS);
                break;
            }
            case SPELL_DIVINE_PROTECTION:
                if (!HasSwornMarker(player, MOD_DIVINE_GUARDIAN))
                    break;
                CutCooldownSoon(player, SPELL_DIVINE_PROTECTION, GUARDIAN_SOONER_MS);
                for (Unit* ally : PartyNear(player, player, OATH_RANGE))
                    if (ally != player)
                        Ward(player, ally, SPELL_DIVINE_GUARDIAN_WARD, PctOfHealth(player, GUARDIAN_WARD_PCT));
                break;
            case SPELL_JUDGEMENT_OF_LIGHT:
            case SPELL_JUDGEMENT_OF_WISDOM:
            case SPELL_JUDGEMENT_OF_JUSTICE:
                if (HasSwornMarker(player, MOD_JUDGED_BURDEN))
                    GatherBurden(player, PctOfHealth(player, JUDGED_PCT));
                break;
            default:
                break;
        }
    }

    // Consecrated Burden: each enemy a Consecration tick burns, 0.25% of maximum health, 1% at most a second.
    void ConsecratedBurden(Player* player)
    {
        State& state = StateOf(player);
        if (Ready(state.ConsecratedAt, 1000))
        {
            state.ConsecratedAt = Now();
            state.ConsecratedGained = 0.0f;
        }
        if (state.ConsecratedGained >= CONSECRATED_MOST_PCT)
            return;
        state.ConsecratedGained += CONSECRATED_PCT;
        GatherBurden(player, PctOfHealth(player, CONSECRATED_PCT));
    }

    // ---- The Ashen Pyre ----------------------------------------------------------------------------------------

    bool HasPyreMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_PYRE_MODIFIER_FIRST, modifier);
    }

    uint8 CindersMost(Player* player)
    {
        return HasPyreMarker(player, MOD_DEEP_PYRE) ? DEEP_PYRE_MOST : CINDERS_MOST;
    }

    // The Pyre's enemy while the Hero's Immolate burns it, else nullptr.
    Unit* PyreOf(Player* player)
    {
        State& state = StateOf(player);
        Unit* host = state.PyreHost ? ObjectAccessor::GetUnit(*player, state.PyreHost) : nullptr;
        return host && host->IsAlive() && host->IsInMap(player)
            && host->GetAuraOfRankedSpell(SPELL_IMMOLATE, player->GetGUID()) ? host : nullptr;
    }

    // The Pyre's debuff on its enemy: a stack a Cinder (one while empty), as long as the Immolate there.
    void ShowPyre(Player* player, Unit* host)
    {
        Aura* immolate = host->GetAuraOfRankedSpell(SPELL_IMMOLATE, player->GetGUID());
        if (!immolate)
            return;
        SetStacks(player, host, SPELL_PYRE, std::max<uint32>(1, StateOf(player).Cinders),
            std::max(1, immolate->GetDuration()));
    }

    void ClosePyre(Player* player)
    {
        State& state = StateOf(player);
        if (Unit* host = state.PyreHost ? ObjectAccessor::GetUnit(*player, state.PyreHost) : nullptr)
            host->RemoveAurasDueToSpell(SPELL_PYRE, player->GetGUID());
        state.PyreHost.Clear();
        state.Cinders = 0;
        state.PyreBurnTimer = 0;
    }

    // Immolate raises the Pyre on its enemy, or moves it there, its Cinders with it.
    void RaisePyre(Player* player, Unit* host)
    {
        State& state = StateOf(player);
        if (state.PyreHost != host->GetGUID())
        {
            if (Unit* old = state.PyreHost ? ObjectAccessor::GetUnit(*player, state.PyreHost) : nullptr)
                old->RemoveAurasDueToSpell(SPELL_PYRE, player->GetGUID());
            state.PyreHost = host->GetGUID();
        }
        ShowPyre(player, host);
    }

    void AddCinders(Player* player, Unit* host, uint8 count)
    {
        State& state = StateOf(player);
        if (!count || PyreOf(player) != host)
            return;
        state.Cinders = std::min<uint8>(CindersMost(player), state.Cinders + count);
        ShowPyre(player, host);
    }

    // The collapse: 50% of the Hero's Fire spell power and 40% a Cinder (share of it: Shadowburn's 70%, Chaos
    // Collapse's 60%) to the Pyre's enemy (Cataclysm 35% more), 30% of that (Wildfire 60%) to up to 4 others within
    // 8 yards, and what the Ash options leave; the Cinders spent unless kept (Chaos Collapse; Rekindle keeps 2).
    void CollapsePyre(Player* player, Unit* host, float share, bool keep)
    {
        State& state = StateOf(player);
        uint8 cinders = state.Cinders;
        float power = RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_IMMOLATE);
        float amount = power * (COLLAPSE_BASE + COLLAPSE_PER_CINDER * float(cinders)) * share;
        float main = amount * (HasPyreMarker(player, MOD_CATACLYSM) ? CATACLYSM_MORE : 1.0f);
        float splash = amount * (HasPyreMarker(player, MOD_WILDFIRE) ? WILDFIRE_SPLASH : COLLAPSE_SPLASH);
        bool smoldering = HasPyreMarker(player, MOD_SMOLDERING_ASH);
        host->CastSpell(host, SPELL_PYRE_COLLAPSE_LOOK, true);
        Strike(player, host, SPELL_PYRE_COLLAPSE, main);
        if (smoldering)
            AddDot(player, host, SPELL_SMOLDERING_ASH, main * SMOLDERING_SHARE, SMOLDERING_MS);
        std::size_t others = 0;
        for (Unit* enemy : EnemiesAround(player, host, COLLAPSE_RANGE))
            if (enemy != host && others++ < COLLAPSE_OTHERS)
            {
                Strike(player, enemy, SPELL_PYRE_COLLAPSE, splash);
                if (smoldering)
                    AddDot(player, enemy, SPELL_SMOLDERING_ASH, splash * SMOLDERING_SHARE, SMOLDERING_MS);
            }
        Trace(player, Acore::StringFormat("Pyre collapses, {} Cinders, {:.0f}", cinders, main));
        if (HasPyreMarker(player, MOD_RAIN_OF_ASH))
        {
            float z = host->GetPositionZ();
            state.AshAt = Position(host->GetPositionX(), host->GetPositionY(), z);
            state.AshMap = player->GetMapId();
            state.AshUntil = Now() + RAIN_OF_ASH_MS;
            state.AshTimer = 0;
            PlaceDecals(player, SPELL_RAIN_OF_ASH, { state.AshAt });
        }
        if (HasPyreMarker(player, MOD_KINDLED_SOUL) && cinders)
        {
            int32 pct = int32(std::min(KINDLED_MOST, KINDLED_PER_CINDER * float(cinders)));
            player->RemoveAurasDueToSpell(SPELL_KINDLED_SOUL);
            player->CastCustomSpell(player, SPELL_KINDLED_SOUL, &pct, nullptr, nullptr, true);
        }
        if (HasPyreMarker(player, MOD_SOUL_ASH) && cinders && !keep)
        {
            int32 cut = -int32(SOUL_ASH_MS_PER_CINDER * float(cinders));
            player->RemoveAurasDueToSpell(SPELL_SOUL_ASH);
            player->CastCustomSpell(player, SPELL_SOUL_ASH, &cut, nullptr, nullptr, true);
        }
        if (HasPyreMarker(player, MOD_UPDRAFT))
            Renew(player, SPELL_UPDRAFT);
        if (!keep)
            state.Cinders = HasPyreMarker(player, MOD_REKINDLE) ? std::min(cinders, REKINDLE_KEPT) : 0;
        ShowPyre(player, host);
    }

    // The Pyre's burn every 2 sec (5% of spell power a Cinder; Doom Kindling twice under their Curse of Doom) and
    // Rain of Ash's second strikes; the Pyre gone with its Immolate.
    void PyreTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        if (state.AshUntil)
        {
            if (Now() >= state.AshUntil || player->GetMapId() != state.AshMap)
            {
                state.AshUntil = 0;
                player->RemoveDynObject(SPELL_RAIN_OF_ASH);
            }
            else if ((state.AshTimer += diff) >= RAIN_OF_ASH_TICK_MS)
            {
                state.AshTimer -= RAIN_OF_ASH_TICK_MS;
                float strike = RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_IMMOLATE) * RAIN_OF_ASH_POWER;
                for (Unit* enemy : EnemiesIn(player, Circle(state.AshAt, RAIN_OF_ASH_RADIUS), RAIN_OF_ASH_TARGETS))
                    Strike(player, enemy, SPELL_RAIN_OF_ASH_STRIKE, strike);
            }
        }
        if (!state.PyreHost)
            return;
        Unit* host = PyreOf(player);
        if (!host || !player->HasAura(SPELL_RUNE_ASHEN_PYRE))
        {
            ClosePyre(player);
            return;
        }
        state.PyreBurnTimer += diff;
        if (state.PyreBurnTimer < PYRE_BURN_MS)
            return;
        state.PyreBurnTimer -= PYRE_BURN_MS;
        if (!state.Cinders)
            return;
        float burn = RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_IMMOLATE) * PYRE_BURN_POWER * float(state.Cinders);
        if (HasPyreMarker(player, MOD_DOOM_KINDLING)
            && host->GetAuraOfRankedSpell(SPELL_CURSE_OF_DOOM, player->GetGUID()))
            burn *= DOOM_KINDLING;
        Strike(player, host, SPELL_PYRE_BURN, burn);
    }

    // A spell of the Hero's landing with the Ashen Pyre (its first rank).
    void PyreHit(Player* player, Unit* target, uint32 firstRank)
    {
        if (firstRank == SPELL_IMMOLATE)
        {
            RaisePyre(player, target);
            return;
        }
        if (PyreOf(player) != target)
            return;
        switch (firstRank)
        {
            case SPELL_INCINERATE:
            case SPELL_SHADOW_BOLT:
                AddCinders(player, target, 1);
                break;
            case TankRunes::SPELL_SEARING_PAIN:
                if (HasPyreMarker(player, MOD_SEARING_KINDLING))
                    AddCinders(player, target, SEARING_CINDERS);
                break;
            case SPELL_CHAOS_BOLT:
                if (HasPyreMarker(player, MOD_CHAOS_COLLAPSE))
                {
                    CollapsePyre(player, target, CHAOS_COLLAPSE, true);
                    AddCinders(player, target, 1);
                }
                else
                    AddCinders(player, target, CHAOS_CINDERS);
                break;
            case SPELL_SOUL_FIRE:
                AddCinders(player, target, SOUL_FIRE_CINDERS);
                break;
            case SPELL_SHADOWBURN:
                CollapsePyre(player, target, SHADOWBURN_COLLAPSE, false);
                break;
            case SPELL_CONFLAGRATE:
                CollapsePyre(player, target, 1.0f, false);
                break;
            default:
                break;
        }
    }

    // ---- The Silver Aegis --------------------------------------------------------------------------------------

    bool HasSilverMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_SILVER_MODIFIER_FIRST, modifier);
    }

    float SilverPower(Player* player)
    {
        return RuneHealing(player, SPELL_SCHOOL_MASK_HOLY);
    }

    void GainVigils(Player* player, float count)
    {
        if (count <= 0.0f || !player->HasAura(SPELL_RUNE_SILVER_AEGIS))
            return;
        State& state = StateOf(player);
        state.Vigils = std::min(float(VIGIL_MOST), state.Vigils + count);
        SetStacks(player, player, SPELL_VIGIL, uint32(state.Vigils));
    }

    // Every Vigil spent (a half kept as well): how many.
    float SpendVigils(Player* player)
    {
        State& state = StateOf(player);
        float vigils = state.Vigils;
        state.Vigils = 0.0f;
        player->RemoveAurasDueToSpell(SPELL_VIGIL);
        return vigils;
    }

    // A Silver Ward of fresh (before rune power; Tempered Ward 40% more) on the ally, added to what is left of the
    // last, 400% of spell power at most, 15 sec; worth: the Vigils it gives as it breaks (the Nova's none, Echoing
    // Vigil half: the most of what it holds).
    void LaySilverWard(Player* player, Unit* ally, float fresh, float worth)
    {
        if (fresh <= 0.0f || !player->HasAura(SPELL_RUNE_SILVER_AEGIS))
            return;
        State& state = StateOf(player);
        if (HasSilverMarker(player, MOD_TEMPERED_WARD))
            fresh *= TEMPERED_WARD;
        bool held = ally->GetAuraEffect(SPELL_SILVER_WARD, EFFECT_0, player->GetGUID()) != nullptr;
        State::SilverWard& ward = state.Wards[ally->GetGUID()];
        ward.Worth = held ? std::max(ward.Worth, worth) : worth;
        AddWard(player, ally, SPELL_SILVER_WARD, fresh, SilverPower(player) * WARD_MOST, SILVER_WARD_MS);
        AuraEffect* laid = ally->GetAuraEffect(SPELL_SILVER_WARD, EFFECT_0, player->GetGUID());
        ward.Size = laid ? float(laid->GetAmount()) : 0.0f;
        ward.HalfGiven = false;
    }

    // A Silver Nova's Ward on each ally: 50% of spell power a Vigil spent (scale: Prayer of Shielding's 30% more;
    // Radiant Penance 30% more, Deep Vigil 4% more a Vigil).
    float NovaWard(Player* player, float vigils, float scale)
    {
        float each = SilverPower(player) * NOVA_PER_VIGIL * vigils * scale;
        if (HasSilverMarker(player, MOD_RADIANT_PENANCE))
            each *= RADIANT_PENANCE;
        if (HasSilverMarker(player, MOD_DEEP_VIGIL))
            each *= 1.0f + DEEP_VIGIL_PER * vigils;
        return each;
    }

    // A Nova's Ward on one ally (Mending Penance: healed for 25% of it too).
    void NovaOn(Player* player, Unit* ally, float each)
    {
        LaySilverWard(player, ally, each, HasSilverMarker(player, MOD_ECHOING_VIGIL) ? ECHOING_VIGIL : 0.0f);
        if (HasSilverMarker(player, MOD_MENDING_PENANCE))
            Mend(player, ally, SPELL_MENDING_PENANCE, each * MENDING_PENANCE_SHARE);
    }

    // Penance's last bolt landed: every Vigil spent in a Silver Nova on its target and the 4 allies nearest it.
    void SilverNova(Player* player, Unit* target)
    {
        float vigils = SpendVigils(player);
        if (vigils <= 0.0f)
            return;
        float each = NovaWard(player, vigils, 1.0f);
        target->CastSpell(target, SPELL_SILVER_NOVA_LOOK, true);
        std::size_t warded = 0;
        for (Unit* ally : PartyNear(player, target, NOVA_RANGE))
            if (warded++ < NOVA_ALLIES)
                NovaOn(player, ally, each);
        Trace(player, Acore::StringFormat("Silver Nova: {:.1f} Vigils, {:.0f} each", vigils, each));
    }

    // One of the Hero's shields on the ally absorbing (left: what it holds after): breaking, a Vigil (Hallowed Ward:
    // its ally healed for 30% of a Silver Ward's size); Steadfast Vigil, a Vigil at half too.
    void ShieldAbsorbed(Player* player, Unit* ally, uint32 spellId, int32 left, float size, bool& halfGiven)
    {
        float worth = 1.0f;
        State& state = StateOf(player);
        auto ward = state.Wards.find(ally->GetGUID());
        if (spellId == SPELL_SILVER_WARD && ward != state.Wards.end())
        {
            worth = ward->second.Worth;
            size = ward->second.Size;
        }
        bool& half = spellId == SPELL_SILVER_WARD && ward != state.Wards.end() ? ward->second.HalfGiven : halfGiven;
        if (HasSilverMarker(player, MOD_STEADFAST_VIGIL) && worth >= 1.0f && !half && float(left) <= size / 2.0f)
        {
            half = true;
            GainVigils(player, 1.0f);
        }
        if (left > 0)
            return;
        GainVigils(player, worth);
        if (spellId != SPELL_SILVER_WARD)
            return;
        if (HasSilverMarker(player, MOD_HALLOWED_WARD))
            Mend(player, ally, SPELL_HALLOWED_WARD, size * HALLOWED_SHARE / RUNE_HEALING_TIMES);
        if (ward != state.Wards.end())
            state.Wards.erase(ward);
    }

    // A heal or shield of the Hero's landing with the Silver Aegis (its first rank). jump: Prayer of Mending's.
    void SilverHit(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        float power = SilverPower(player);
        bool weakened = target->HasAura(SPELL_WEAKENED_SOUL, player->GetGUID());
        switch (firstRank)
        {
            case SPELL_POWER_WORD_SHIELD:
                LaySilverWard(player, target, power * WARD_PWS, 1.0f);
                break;
            case SPELL_FLASH_HEAL:
                if (weakened)
                    LaySilverWard(player, target, power * WARD_FLASH, 1.0f);
                break;
            case SPELL_BINDING_HEAL:
                if (weakened)
                    LaySilverWard(player, target, power * WARD_FLASH, 1.0f);
                if (HasSilverMarker(player, MOD_BINDING_WARD))
                    LaySilverWard(player, target, power * BINDING_WARD, 1.0f);
                break;
            case SPELL_PAIN_SUPPRESSION:
                GainVigils(player, float(VIGIL_MOST));
                LaySilverWard(player, target, power * WARD_SUPPRESSION, 1.0f);
                if (HasSilverMarker(player, MOD_SUPPRESSING_VIGIL))
                    CutCooldownSoon(player, SPELL_PAIN_SUPPRESSION, SUPPRESSING_SOONER_MS);
                break;
            case SPELL_RENEW:
                if (HasSilverMarker(player, MOD_RENEWED_WARD))
                    LaySilverWard(player, target, power * RENEWED_WARD, 1.0f);
                if (Aura* ward = target->GetAura(SPELL_SILVER_WARD, player->GetGUID()))
                    ExtendAura(ward, RENEW_KEEPS_MS, RENEW_KEEPS_MS, SILVER_WARD_MS);
                break;
            case SPELL_PRAYER_OF_MENDING_HEAL:
                ++state.MendingJumps;
                if (HasSilverMarker(player, MOD_MENDING_WARD))
                    LaySilverWard(player, target, power * MENDING_WARD, 1.0f);
                if (HasSilverMarker(player, MOD_MENDING_VIGIL) && state.MendingJumps <= MENDING_VIGILS)
                    GainVigils(player, 1.0f);
                break;
            case SPELL_GREATER_HEAL:
                if (HasSilverMarker(player, MOD_GREATER_AEGIS))
                    if (float vigils = SpendVigils(player); vigils > 0.0f)
                        LaySilverWard(player, target, power * GREATER_AEGIS_PER * vigils, 1.0f);
                break;
            default:
                break;
        }
    }

    // ---- The Soul Reliquary ------------------------------------------------------------------------------------

    bool HasReliquaryMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_RELIQUARY_MODIFIER_FIRST, modifier);
    }

    // The store's buff (a stack a fragment, 30 sec from the newest) and Soul Ward (4 or more).
    void ShowFragments(Player* player)
    {
        State& state = StateOf(player);
        int32 ms = state.Fragments.empty() ? 0
            : int32(FRAGMENT_MS - std::min(FRAGMENT_MS, Now() - state.Fragments.back()));
        SetStacks(player, player, SPELL_SOUL_FRAGMENTS, uint32(state.Fragments.size()), std::max(1, ms));
        bool ward = HasReliquaryMarker(player, MOD_SOUL_WARD) && state.Fragments.size() >= SOUL_WARD_AT;
        if (ward && !player->HasAura(SPELL_SOUL_WARD))
            player->AddAura(SPELL_SOUL_WARD, player);
        else if (!ward)
            player->RemoveAurasDueToSpell(SPELL_SOUL_WARD);
    }

    // Fragments past their 30 sec gone.
    void FragmentTick(Player* player)
    {
        State& state = StateOf(player);
        std::size_t before = state.Fragments.size();
        while (!state.Fragments.empty() && Now() - state.Fragments.front() >= FRAGMENT_MS)
            state.Fragments.pop_front();
        if (state.Fragments.size() != before)
            ShowFragments(player);
    }

    // count Soul Fragments torn, circling the Hero (10 at most, Deep Reliquary 15: past it the oldest is lost).
    void ShatterSouls(Player* player, uint8 count)
    {
        if (!count || !player->HasAura(SPELL_RUNE_SOUL_RELIQUARY))
            return;
        State& state = StateOf(player);
        std::size_t most = HasReliquaryMarker(player, MOD_DEEP_RELIQUARY) ? DEEP_RELIQUARY_MOST : FRAGMENTS_MOST;
        for (uint8 i = 0; i < count; ++i)
            state.Fragments.push_back(Now());
        while (state.Fragments.size() > most)
            state.Fragments.pop_front();
        ShowFragments(player);
    }

    // A fragment's heal (percent of maximum health, before rune power): Ripened Souls 30% more after 4 sec circling,
    // Demonic Reliquary 35% more in Fel Metamorphosis.
    float FragmentPct(Player* player, uint32 born)
    {
        float pct = FRAGMENT_PCT;
        if (HasReliquaryMarker(player, MOD_RIPENED_SOULS) && Now() - born >= RIPENED_MS)
            pct *= RIPENED_MORE;
        if (HasReliquaryMarker(player, MOD_DEMONIC_RELIQUARY) && player->HasAura(SPELL_METAMORPHOSIS_DH))
            pct *= DEMONIC_RELIQUARY_MORE;
        return pct;
    }

    // Up to most fragments consumed (the oldest first), their heals' percent summed: how many.
    uint8 ConsumeSouls(Player* player, uint8 most, float& pct)
    {
        State& state = StateOf(player);
        uint8 consumed = 0;
        pct = 0.0f;
        while (!state.Fragments.empty() && consumed < most)
        {
            pct += FragmentPct(player, state.Fragments.front());
            state.Fragments.pop_front();
            ++consumed;
        }
        if (consumed)
            ShowFragments(player);
        return consumed;
    }

    // An ability of the Hero's with the Soul Reliquary, as cast (its spell's id): the spenders and the cooldown cuts.
    void ReliquaryCast(Player* player, uint32 spellId)
    {
        float pct = 0.0f;
        switch (spellId)
        {
            case SPELL_SOUL_CLEAVE:
                if (uint8 eaten = ConsumeSouls(player, 255, pct))
                {
                    if (HasReliquaryMarker(player, MOD_GORGE))
                        pct *= GORGE_MORE;
                    Mend(player, player, SPELL_FRAGMENT_HEAL, PctOfHealth(player, pct));
                    if (HasReliquaryMarker(player, MOD_LINGERING_FEAST))
                    {
                        int32 tick = std::max<int32>(1, int32(PctOfHealth(player, LINGERING_FEAST_PCT * eaten)
                            / float(LINGERING_FEAST_MS / DotPeriod(SPELL_LINGERING_FEAST))));
                        Lasting(player, player, SPELL_LINGERING_FEAST, LINGERING_FEAST_MS, &tick);
                    }
                }
                break;
            case SPELL_DEMON_SPIKES:
            {
                bool spiked = HasReliquaryMarker(player, MOD_SPIKED_FEAST);
                if (ConsumeSouls(player, spiked ? SPIKED_FRAGMENTS : SPIKES_FRAGMENTS, pct))
                    Mend(player, player, SPELL_FRAGMENT_HEAL, PctOfHealth(player, pct * (spiked ? SPIKED_MORE : 1.0f)));
                break;
            }
            case SPELL_SPIRIT_BOMB:
                if (uint8 eaten = ConsumeSouls(player, 255, pct))
                {
                    bool explosive = HasReliquaryMarker(player, MOD_VOLATILE_SOULS);
                    float burst = player->GetTotalAttackPowerValue(BASE_ATTACK) * float(eaten)
                        * (explosive ? VOLATILE_AP : SOUL_BURST_AP);
                    for (Unit* enemy : EnemiesAround(player, player, SPIRIT_BOMB_RANGE))
                        Strike(player, enemy, SPELL_SOUL_BURST, burst);
                    Mend(player, player, SPELL_FRAGMENT_HEAL,
                        PctOfHealth(player, pct * (explosive ? VOLATILE_HEAL_SHARE : BOMB_HEAL_SHARE)));
                }
                break;
            case SPELL_SOUL_BARRIER:
            {
                bool bulwark = HasReliquaryMarker(player, MOD_BULWARK_OF_SOULS);
                if (bulwark)
                    CutCooldownSoon(player, SPELL_SOUL_BARRIER, BULWARK_SOONER_MS);
                if (uint8 eaten = ConsumeSouls(player, 255, pct))
                    Ward(player, player, SPELL_FRAGMENT_BARRIER,
                        PctOfHealth(player, (bulwark ? BULWARK_OF_SOULS_PCT : BARRIER_PCT) * eaten));
                break;
            }
            case SPELL_BLUR:
                if (HasReliquaryMarker(player, MOD_BLURRED_RELIQUARY))
                    if (uint8 eaten = ConsumeSouls(player, 255, pct))
                    {
                        Ward(player, player, SPELL_BLURRED_RELIQUARY, PctOfHealth(player, BLURRED_PCT * eaten));
                        if (Aura* ward = player->GetAura(SPELL_BLURRED_RELIQUARY, player->GetGUID()))
                        {
                            ward->SetMaxDuration(BLURRED_MS);
                            ward->SetDuration(BLURRED_MS);
                        }
                    }
                break;
            case SPELL_SIGIL_OF_CHAINS:
                if (HasReliquaryMarker(player, MOD_CHAINED_SOULS))
                    CutCooldownSoon(player, SPELL_SIGIL_OF_CHAINS, CHAINED_SOONER_MS);
                break;
            case SPELL_FIERY_BRAND:
                if (HasReliquaryMarker(player, MOD_BRANDED_HARVEST))
                    CutCooldownSoon(player, SPELL_FIERY_BRAND, BRANDED_SOONER_MS);
                break;
            default:
                break;
        }
    }

    // An ability of the Hero's with the Soul Reliquary hitting an enemy (its spell's id): Shear, Immolation Aura's
    // pulses, Sigil of Chains' pull, Throw Glaive.
    void ReliquaryHit(Player* player, Unit* target, uint32 spellId)
    {
        if (!player->IsValidAttackTarget(target))
            return;
        State& state = StateOf(player);
        bool aimed = player->GetTarget() == target->GetGUID();
        switch (spellId)
        {
            case SPELL_SHEAR:
            {
                uint8 count = 1;
                if (HasReliquaryMarker(player, MOD_RENDING_SHEAR) && roll_chance_f(RENDING_SHEAR_CHANCE))
                    ++count;
                if (HasReliquaryMarker(player, MOD_DEMONIC_RELIQUARY) && player->HasAura(SPELL_METAMORPHOSIS_DH))
                    ++count;
                ShatterSouls(player, count);
                break;
            }
            case SPELL_IMMOLATION_PULSE:
                // The first pulse and the last (kind 1), Searing Harvest's middle one (kind 2): set as they go out.
                if (state.PulseAt == Now() && state.PulseKind == 1)
                    ShatterSouls(player, 1);
                else if (state.PulseAt == Now() && state.PulseKind == 2)
                    ShatterSouls(player, aimed ? SEARING_FROM_TARGET : 1);
                break;
            case SPELL_SIGIL_OF_CHAINS_PULL:
                if (HasReliquaryMarker(player, MOD_CHAINED_SOULS))
                    ShatterSouls(player, aimed ? CHAINED_FROM_TARGET : 1);
                break;
            case SPELL_THROW_GLAIVE:
                if (HasReliquaryMarker(player, MOD_GLAIVE_HARVEST))
                    ShatterSouls(player, 1);
                break;
            default:
                break;
        }
    }

    // Branded Harvest: a hit of the Hero's on their Fiery Brand's enemy, a fragment, once a second an enemy.
    void BrandedHit(Player* player, Unit* target)
    {
        if (!HasReliquaryMarker(player, MOD_BRANDED_HARVEST) || !target->HasAura(SPELL_FIERY_BRAND, player->GetGUID()))
            return;
        uint32& at = StateOf(player).BrandedAt[target->GetGUID()];
        if (!Ready(at, BRANDED_EVERY_MS))
            return;
        at = Now();
        ShatterSouls(player, 1);
    }

    // ---- The Thousand Whispers ---------------------------------------------------------------------------------

    bool HasWhisperMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_WHISPER_MODIFIER_FIRST, modifier);
    }

    uint8 WhispersOn(Player* player, Unit* enemy)
    {
        Aura* aura = enemy->GetAura(SPELL_WHISPER, player->GetGUID());
        return aura ? aura->GetStackAmount() : 0;
    }

    // count Whispers on the enemy (5 at most, Restless Whispers 8).
    void AddWhispers(Player* player, Unit* enemy, uint8 count)
    {
        if (!count || !Valid(player, enemy) || !player->HasAura(SPELL_RUNE_THOUSAND_WHISPERS))
            return;
        uint8 most = HasWhisperMarker(player, MOD_RESTLESS_WHISPERS) ? RESTLESS_MOST : WHISPERS_MOST;
        SetStacks(player, enemy, SPELL_WHISPER, std::min<uint32>(most, WhispersOn(player, enemy) + count));
    }

    // The Hero's spell of the chain on the enemy (renewed if there).
    void RenewOwn(Player* player, Unit* enemy, uint32 firstRank)
    {
        if (Aura* aura = enemy->GetAuraOfRankedSpell(firstRank, player->GetGUID()))
            aura->RefreshDuration();
        else if (uint32 rank = KnownRank(player, firstRank))
            player->AddAura(rank, enemy);
    }

    // The Psychic Tide at the center (Mind Blast's or Shadow Word: Death's target): every enemy within 10 yards with
    // the Hero's Whispers struck for 16% of their Shadow spell power a Whisper (the center 60% more), the Whispers
    // spent, and the Madness the options leave.
    void PsychicTide(Player* player, Unit* center, bool death)
    {
        float power = RunePower(player, SPELL_SCHOOL_MASK_SHADOW, SPELL_MIND_BLAST);
        ObjectGuid me = player->GetGUID();
        std::size_t struck = 0;
        for (Unit* enemy : EnemiesAround(player, center, TIDE_RANGE))
        {
            uint8 whispers = WhispersOn(player, enemy);
            if (!whispers)
                continue;
            float amount = power * TIDE_PER_WHISPER * float(whispers)
                * (death && HasWhisperMarker(player, MOD_DEATHLY_TIDE) ? DEATHLY_TIDE : 1.0f)
                * (enemy == center ? TIDE_CENTER : 1.0f);
            if (HasWhisperMarker(player, MOD_CRASHING_TIDE))
                amount *= CRASHING_TIDE;
            if (HasWhisperMarker(player, MOD_TIDE_OF_PAIN))
                amount *= PAIN_TIDE;
            bool plagued = enemy->GetAuraOfRankedSpell(SPELL_DEVOURING_PLAGUE, me);
            if (HasWhisperMarker(player, MOD_DEVOURING_MADNESS) && plagued)
                amount *= DEVOURING_MADNESS;
            Strike(player, enemy, SPELL_PSYCHIC_TIDE, amount);
            ++struck;
            if (HasWhisperMarker(player, MOD_LINGERING_MADNESS))
                AddDot(player, enemy, SPELL_LINGERING_MADNESS, amount * LINGERING_MADNESS_SHARE, LINGERING_MADNESS_MS);
            if (HasWhisperMarker(player, MOD_SHADOWY_APPARITIONS) && whispers >= APPARITION_AT)
                for (Unit* other : EnemiesAround(player, enemy, APPARITION_RANGE))
                    if (other != enemy)
                    {
                        Strike(player, other, SPELL_SHADOWY_APPARITION, power * APPARITION_POWER);
                        break;
                    }
            if (HasWhisperMarker(player, MOD_ECHOING_TIDE))
            {
                ObjectGuid victim = enemy->GetGUID();
                float echo = amount * ECHOING_TIDE_SHARE;
                player->m_Events.AddEventAtOffset([player, me, victim, echo]()
                {
                    if (!player->IsInWorld() || player->GetGUID() != me)
                        return;
                    if (Unit* again = ObjectAccessor::GetUnit(*player, victim); Valid(player, again))
                        Strike(player, again, SPELL_ECHOING_TIDE, echo);
                }, ECHOING_TIDE_DELAY);
            }
            if (HasWhisperMarker(player, MOD_UNDERTOW))
                Lasting(player, enemy, SPELL_UNDERTOW, UNDERTOW_MS);
            if (HasWhisperMarker(player, MOD_TIDE_OF_PAIN))
                RenewOwn(player, enemy, SPELL_SHADOW_WORD_PAIN);
            if (HasWhisperMarker(player, MOD_DEVOURING_MADNESS) && !plagued)
                RenewOwn(player, enemy, SPELL_DEVOURING_PLAGUE);
            SetStacks(player, enemy, SPELL_WHISPER, HasWhisperMarker(player, MOD_ECHOING_WHISPERS)
                ? std::min<uint32>(whispers, ECHOING_KEPT) : 0);
        }
        if (!struck)
            return;
        center->CastSpell(center, SPELL_PSYCHIC_TIDE_LOOK, true);
        Trace(player, Acore::StringFormat("Psychic Tide strikes {}", struck));
        if (HasWhisperMarker(player, MOD_RISING_TIDE))
            CutCooldownSoon(player, SPELL_MIND_BLAST, std::min<int32>(RISING_MOST_MS,
                RISING_PER_ENEMY_MS * int32(struck)));
        if (HasWhisperMarker(player, MOD_SEARING_MADNESS))
            Renew(player, SPELL_SEARING_MADNESS);
    }

    // A tick of the Hero's damage over time with the Thousand Whispers: Shadow Word: Pain a Whisper on its enemy,
    // Vampiric Touch (Vampiric Whispers) one on every enemy within 10 yards of it, Devouring Plague (Plague Whispers) 2
    // and 25% more.
    void WhisperTick(Player* player, Unit* target, uint32 firstRank, uint32& damage)
    {
        if (firstRank == SPELL_SHADOW_WORD_PAIN)
            AddWhispers(player, target, 1);
        else if (firstRank == SPELL_VAMPIRIC_TOUCH && HasWhisperMarker(player, MOD_VAMPIRIC_WHISPERS))
            for (Unit* enemy : EnemiesAround(player, target, TIDE_RANGE))
                AddWhispers(player, enemy, 1);
        else if (firstRank == SPELL_DEVOURING_PLAGUE && HasWhisperMarker(player, MOD_PLAGUE_WHISPERS))
        {
            AddWhispers(player, target, PLAGUE_WHISPERS);
            damage = uint32(float(damage) * PLAGUE_MORE);
        }
    }

    // ---- The Seraphic Form -------------------------------------------------------------------------------------

    bool HasSeraphMarker(Unit* unit, uint8 modifier)
    {
        return Marked(unit, SPELL_SERAPH_MODIFIER_FIRST, modifier);
    }

    void GainRadiance(Player* player, float count)
    {
        if (count <= 0.0f || !player->HasAura(SPELL_RUNE_SERAPHIC_FORM))
            return;
        State& state = StateOf(player);
        state.Radiance = std::min(float(RADIANCE_MOST), state.Radiance + count);
        SetStacks(player, player, SPELL_RADIANCE, uint32(state.Radiance));
    }

    // Ancestral Seraph: the Blessing's share their Ancestral Awakening adds (its rank's: 10%, 20%, 30%).
    float AncestralShare(Player* player)
    {
        for (uint32 rank = 3; rank; --rank)
            if (player->HasSpell(SPELL_ANCESTRAL_AWAKENING + rank - 1))
                return 0.1f * float(rank);
        return 0.0f;
    }

    // A critical heal of the Hero's (heal: what it healed as cast) on the ally: Wings of the Light, Guardian's Blessing
    // and the Radiance it gives.
    void SeraphCrit(Player* player, Unit* ally, float heal, float radiance)
    {
        ObjectGuid me = player->GetGUID();
        bool wide = HasSeraphMarker(player, MOD_WIDE_WINGS);
        if (wide || roll_chance_f(WINGS_CHANCE))
        {
            std::size_t most = wide ? WIDE_WINGS_ALLIES : WINGS_ALLIES, count = 0;
            bool verdant = HasSeraphMarker(player, MOD_VERDANT_WINGS);
            for (Unit* other : InjuredAllies(player, ally, WINGS_RANGE, ally))
                if (count++ < most)
                    Mend(player, other, SPELL_WINGS_OF_THE_LIGHT, heal * (verdant
                        && other->GetAuraOfRankedSpell(SPELL_REJUVENATION, me) ? VERDANT_WINGS_SHARE : WINGS_SHARE));
        }
        std::vector<Unit*> lowest = MostInjured(player, BLESSING_RANGE);
        if (!lowest.empty())
        {
            Unit* blessed = lowest.front();
            float share = BLESSING_SHARE;
            if (HasSeraphMarker(player, MOD_ANCESTRAL_SERAPH))
                share += AncestralShare(player) * RUNE_THIRD;
            Mend(player, blessed, SPELL_GUARDIANS_BLESSING, heal * share);
            if (HasSeraphMarker(player, MOD_RENEWING_BLESSING) && roll_chance_f(RENEWING_BLESSING_CHANCE)
                && !blessed->GetAuraOfRankedSpell(SPELL_RENEW, me))
                if (uint32 renew = KnownRank(player, SPELL_RENEW))
                    player->CastSpell(blessed, renew, true);
        }
        GainRadiance(player, radiance);
    }

    // Seraphic Flare (Prayer of Light's: scale 1.25): its target and the 4 injured allies nearest it healed for 30%
    // of spell power a Radiance (Blinding Flare 40% more); a crit (Ascension: 50% more chance) brings the Wings and the
    // Blessing, never a Radiance. Guardian Flare, Rejuvenating Flare.
    void SeraphFlare(Player* player, Unit* target, float radiance, float scale)
    {
        ObjectGuid me = player->GetGUID();
        float each = RuneHealing(player, SPELL_SCHOOL_MASK_HOLY) * FLARE_PER_RADIANCE * radiance * scale;
        if (HasSeraphMarker(player, MOD_BLINDING_FLARE))
            each *= BLINDING_FLARE;
        float crit = SchoolCrit(player, SPELL_SCHOOL_HOLY)
            + (HasSeraphMarker(player, MOD_ASCENSION) ? ASCENSION_CRIT : 0.0f);
        std::vector<Unit*> allies = { target };
        for (Unit* ally : PartyNear(player, target, FLARE_RANGE))
            if (ally != target && !ally->IsFullHealth() && allies.size() < FLARE_ALLIES)
                allies.push_back(ally);
        uint32 rejuvenation = HasSeraphMarker(player, MOD_REJUVENATING_FLARE)
            ? KnownRank(player, SPELL_REJUVENATION) : 0;
        target->CastSpell(target, SPELL_SERAPHIC_FLARE_LOOK, true);
        for (Unit* ally : allies)
        {
            bool critical = roll_chance_f(crit);
            float heal = each * (critical ? SERAPH_CRIT : 1.0f);
            Mend(player, ally, SPELL_SERAPHIC_FLARE_HEAL, heal);
            if (critical)
                SeraphCrit(player, ally, heal * RUNE_HEALING_TIMES, 0.0f);
            if (rejuvenation && !ally->GetAuraOfRankedSpell(SPELL_REJUVENATION, me))
            {
                player->CastSpell(ally, rejuvenation, true);
                if (Aura* rejuv = ally->GetAura(rejuvenation, me))
                {
                    rejuv->SetMaxDuration(REJUVENATING_FLARE_MS);
                    rejuv->SetDuration(REJUVENATING_FLARE_MS);
                }
            }
        }
        if (HasSeraphMarker(player, MOD_GUARDIAN_FLARE))
        {
            Lasting(player, target, SPELL_GUARDIAN_FLARE, GUARDIAN_FLARE_MS);
            if (Aura* recharging = player->GetAura(SPELL_SERAPH_RECHARGING))
            {
                if (recharging->GetDuration() <= GUARDIAN_FLARE_SOONER_MS)
                    recharging->Remove();
                else
                    recharging->SetDuration(recharging->GetDuration() - GUARDIAN_FLARE_SOONER_MS);
            }
        }
        Trace(player, Acore::StringFormat("Seraphic Flare: {:.1f} Radiance, {} allies", radiance, allies.size()));
    }

    // Every Radiance spent in a Flare at the target: none, false.
    bool SpendRadiance(Player* player, Unit* target, float scale)
    {
        State& state = StateOf(player);
        if (state.Radiance < 1.0f)
            return false;
        float radiance = state.Radiance;
        state.Radiance = 0.0f;
        player->RemoveAurasDueToSpell(SPELL_RADIANCE);
        SeraphFlare(player, target, radiance, scale);
        return true;
    }

    // Divine Presence: every 5 sec (Radiant Presence 3, its pulses critical at the Hero's Holy crit chance, half a
    // Radiance each) each party member within 40 yards healed for 2% of their maximum health.
    void SeraphTick(Player* player, uint32 diff)
    {
        State& state = StateOf(player);
        bool radiant = HasSeraphMarker(player, MOD_RADIANT_PRESENCE);
        state.PresenceTimer += diff;
        if (state.PresenceTimer < (radiant ? RADIANT_PRESENCE_EVERY_MS : PRESENCE_EVERY_MS) || !player->IsAlive())
            return;
        state.PresenceTimer = 0;
        float crit = SchoolCrit(player, SPELL_SCHOOL_HOLY);
        for (Unit* ally : AlliesAround(player, BLESSING_RANGE))
        {
            float heal = PctOfHealth(ally, PRESENCE_PCT);
            if (radiant && roll_chance_f(crit))
            {
                heal *= SERAPH_CRIT;
                GainRadiance(player, RADIANT_PRESENCE);
            }
            Mend(player, ally, SPELL_DIVINE_PRESENCE, heal);
        }
    }

    // A critical heal of the Hero's landing (the rune aura's proc; spellId its spell, periodic a tick): its Radiance
    // (Circle of Radiance's Circle of Healing and Swift Ascent's Swiftmend 2; Verdant Radiance's Rejuvenation tick a
    // half), the Wings and the Blessing. The rune's own heals are left out (nothing chains).
    void SeraphHealCrit(Player* player, Unit* ally, SpellInfo const* spell, float heal, bool periodic)
    {
        if (spell->Id >= SPELL_RUNE_SERAPHIC_FORM && spell->Id <= SPELL_SEARING_HALO_DRUID)
            return;
        uint32 first = spell->GetFirstRankSpell()->Id;
        float radiance = 1.0f;
        if (first == SPELL_CIRCLE_OF_HEALING && HasSeraphMarker(player, MOD_CIRCLE_OF_RADIANCE))
            radiance = 2.0f;
        else if (first == SPELL_SWIFTMEND && HasSeraphMarker(player, MOD_SWIFT_ASCENT))
            radiance = 2.0f;
        else if (periodic && first == SPELL_REJUVENATION)
            radiance = VERDANT_RADIANCE;
        SeraphCrit(player, ally, heal, radiance);
    }

    // Guardian Seraph: a party member of a Seraphic Hero (not the Hero), within 40 yards, about to die, is healed for
    // 50% of their maximum health instead, once every 5 min for the whole party (the recharging aura on the Hero).
    void GuardianSeraph(Unit* victim, uint32& damage)
    {
        Player* saved = victim->ToPlayer();
        Group* group = saved ? saved->GetGroup() : nullptr;
        if (!group || damage < victim->GetHealth())
            return;
        for (GroupReference* ref = group->GetFirstMember(); ref; ref = ref->next())
        {
            Player* seraph = ref->GetSource();
            if (!seraph || seraph == saved || !seraph->IsAlive() || !seraph->IsInMap(saved)
                || !seraph->HasAura(SPELL_RUNE_SERAPHIC_FORM) || seraph->HasAura(SPELL_SERAPH_RECHARGING)
                || !seraph->IsWithinDistInMap(saved, SERAPH_RANGE))
                continue;
            damage = victim->GetHealth() > 1 ? victim->GetHealth() - 1 : 0;
            Mend(seraph, victim, SPELL_GUARDIAN_SERAPH, PctOfHealth(victim, SERAPH_SAVE_PCT));
            seraph->AddAura(SPELL_SERAPH_RECHARGING, seraph);
            return;
        }
    }

    // The form's buttons (Seraphic Flare in Guardian Spirit's place, its look in Tree of Life's; a Hero with neither
    // still gets the Flare), its look on the Hero (the wings, the Tree of Life's, none) and Searing Halo's half on the
    // Druid's heals, while it is bound.
    void TeachSeraph(Player* player, bool bound)
    {
        bool neither = !KnownRank(player, SPELL_GUARDIAN_SPIRIT) && !KnownRank(player, SPELL_TREE_OF_LIFE);
        if (bound && neither)
        {
            if (!player->HasSpell(SPELL_SERAPHIC_FLARE))
                player->learnSpell(SPELL_SERAPHIC_FLARE);
        }
        else
            LegendaryRunes::ReplaceAbility(player, SPELL_SERAPHIC_FLARE, { SPELL_GUARDIAN_SPIRIT }, bound);
        LegendaryRunes::ReplaceAbility(player, SPELL_SERAPHIC_LOOK, { SPELL_TREE_OF_LIFE }, bound);
        uint8 look = StateOf(player).SeraphLook;
        auto wear = [player](uint32 spellId, bool on)
        {
            if (on && !player->HasAura(spellId))
                player->AddAura(spellId, player);
            else if (!on && player->HasAura(spellId))
                player->RemoveAurasDueToSpell(spellId);
        };
        wear(SPELL_SERAPH_WINGS, bound && look == 0);
        wear(SPELL_SERAPH_TREE, bound && look == 1);
        wear(SPELL_SEARING_HALO_DRUID, bound && HasSeraphMarker(player, MOD_SEARING_HALO));
    }

    // ---- The rework's new runes: their state cleared (death, a rune or spec change, logout) -------------------

    void ClearReworked(Player* player)
    {
        State& state = StateOf(player);
        state.Burden = 0.0f;
        state.SwornAlly.Clear();
        ClosePyre(player);
        state.AshUntil = 0;
        player->RemoveDynObject(SPELL_RAIN_OF_ASH);
        state.Vigils = 0.0f;
        state.Wards.clear();
        state.Fragments.clear();
        state.BrandedAt.clear();
        state.Radiance = 0.0f;
        for (uint32 spell : { SPELL_BURDEN, SPELL_KINDLED_SOUL, SPELL_UPDRAFT, SPELL_SOUL_ASH, SPELL_VIGIL,
                              SPELL_SOUL_FRAGMENTS, SPELL_SOUL_WARD, SPELL_SEARING_MADNESS, SPELL_RADIANCE })
            player->RemoveAurasDueToSpell(spell);
        oathSplits.erase(player->GetGUID());
    }

    // The rework's runes in the Hero's hooks (UnitScript, below): a tick of their damage over time (Smoldering Brand,
    // Ashen Brand, the Whispers' ticks, Undertow, Consecrated Burden).
    void ReworkedTick(Unit* target, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
    {
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (!player || !target || !damage || !spellInfo || !player->IsValidAttackTarget(target))
            return;
        uint32 first = spellInfo->GetFirstRankSpell()->Id;
        if (player->HasAura(SPELL_RUNE_ASHEN_PYRE) && PyreOf(player) == target)
        {
            if (first == SPELL_IMMOLATE && HasPyreMarker(player, MOD_SMOLDERING_BRAND))
                AddCinders(player, target, 1);
            if ((first == SPELL_IMMOLATE || first == SPELL_CONFLAGRATE) && HasPyreMarker(player, MOD_ASHEN_BRAND))
                damage = uint32(float(damage) * ASHEN_BRAND);
        }
        if (player->HasAura(SPELL_RUNE_THOUSAND_WHISPERS))
        {
            WhisperTick(player, target, first, damage);
            if ((spellInfo->GetSchoolMask() & SPELL_SCHOOL_MASK_SHADOW)
                && target->HasAura(SPELL_UNDERTOW, player->GetGUID()))
                damage = uint32(float(damage) * UNDERTOW_MORE);
        }
        if (first == SPELL_CONSECRATION && player->HasAura(SPELL_RUNE_SWORN_AEGIS)
            && HasSwornMarker(player, MOD_CONSECRATED_BURDEN))
            ConsecratedBurden(player);
    }

    // A direct hit (spell, or a swing: spellInfo null) of a player's: Undertow's 10% more Shadow, Ashen Brand's 40%
    // more Immolate and Conflagrate on the Pyre, Branded Harvest; on a Hero, Righteous Intercession's 6% less.
    void ReworkedHit(Unit* target, Unit* attacker, float& damage, SpellInfo const* spellInfo)
    {
        if (!target || !attacker || damage <= 0.0f)
            return;
        if (target->IsPlayer() && attacker->HasAura(SPELL_INTERCESSION, target->GetGUID()))
            damage *= INTERCESSION_LESS;
        Player* player = attacker->ToPlayer();
        if (!player || !player->IsValidAttackTarget(target))
            return;
        if (spellInfo && (spellInfo->GetSchoolMask() & SPELL_SCHOOL_MASK_SHADOW)
            && target->HasAura(SPELL_UNDERTOW, player->GetGUID()))
            damage *= UNDERTOW_MORE;
        if (player->HasAura(SPELL_RUNE_SOUL_RELIQUARY))
            BrandedHit(player, target);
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

    // Insight gained: up to 4 (6 with Patient Calculation), 15 sec, renewed; at 4 or more Mind Unbound shows it.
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

    // A direct Arcane Blast hit: 1 Insight (Accelerated Thought: every third, 2).
    void BlastInsight(Player* player)
    {
        uint8 count = 1;
        State& state = StateOf(player);
        if (HasMindMarker(player, MOD_ACCELERATED_THOUGHT) && ++state.BlastCount >= ACCELERATED_EVERY)
        {
            state.BlastCount = 0;
            ++count;
        }
        GainInsight(player, count);
    }

    // Arcane Missiles' own missile and how many it fires (a rank's).
    uint32 MissileOf(SpellInfo const* missiles)
    {
        for (uint8 i = 0; i < MAX_SPELL_EFFECTS; ++i)
            if (missiles->Effects[i].ApplyAuraName == SPELL_AURA_PERIODIC_TRIGGER_SPELL)
                return missiles->Effects[i].TriggerSpell;
        return 0;
    }

    uint32 MissileCount(SpellInfo const* missiles)
    {
        for (uint8 i = 0; i < MAX_SPELL_EFFECTS; ++i)
            if (missiles->Effects[i].ApplyAuraName == SPELL_AURA_PERIODIC_TRIGGER_SPELL
                && missiles->Effects[i].Amplitude > 0)
                return uint32(std::max<int32>(1, missiles->GetDuration() / int32(missiles->Effects[i].Amplitude)));
        return INSIGHT_MISSILES;
    }

    struct InsightVolley
    {
        ObjectGuid Primary;
        uint32 Missile = 0;
        float Bonus = 1.0f;                 // Patient Calculation, Overclocked Intellect
        bool Channelled = true;             // the missiles fly while Arcane Missiles channels
        float Echo = 0.0f;                  // Lingering Equation: the volley's damage so far
        bool Shards = false;                // Missile Shards: the first missile still to split
    };

    // One Insight missile: 40% of one of Arcane Missiles' own (Focused Intention: 40% more); Fractured Thought: 2
    // more enemies within 8 yards for 35% of it; Lingering Equation: 30% of the missile added to what the Arcane
    // Echo still holds (an Echo already there kept up to twice the volley's 30% so far), over 6 sec from now: the
    // volley's Echo pays 30% of it in all, however its ticks fall between the missiles.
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
        if (HasMindMarker(player, MOD_FRACTURED_THOUGHT))
        {
            std::size_t count = FRACTURED_TARGETS;
            for (Unit* enemy : EnemiesAround(player, target, FRACTURED_RADIUS))
                if (enemy != target && count)
                {
                    Strike(player, enemy, SPELL_INSIGHT_MISSILE, missile * FRACTURED_SHARE);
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

    // Mental Reserves: 3% of maximum mana back, Arcane Blast 20% cheaper for 4 sec.
    void MindReserves(Player* player)
    {
        player->EnergizeBySpell(player, SPELL_MENTAL_RESERVES,
            uint32(player->GetMaxPower(POWER_MANA) * RESERVES_MANA_PCT / 100.0f), POWER_MANA);
        player->RemoveAurasDueToSpell(SPELL_MENTAL_RESERVES);
        player->AddAura(SPELL_MENTAL_RESERVES, player);
    }

    // An empowered Arcane Missiles completed: the next Arcane Blast instant (6 sec); Mental Reserves; Shocking
    // Clarity (in Lightning Shield) a Nature bolt at its target.
    void MindComplete(Player* player)
    {
        State& state = StateOf(player);
        state.EmpoweredAt = Now();
        Renew(player, SPELL_MIND_FLOW);
        if (HasMindMarker(player, MOD_MENTAL_RESERVES))
            MindReserves(player);
        Unit* target = ObjectAccessor::GetUnit(*player, state.MindTarget);
        if (HasMindMarker(player, MOD_SHOCKING_CLARITY) && Valid(player, target)
            && player->GetAuraOfRankedSpell(SPELL_LIGHTNING_SHIELD, player->GetGUID()))
            Strike(player, target, SPELL_SHOCKING_CLARITY,
                RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_ARCANE_BLAST) * CLARITY_POWER);
    }

    // Insight spent, count of it (its look gone below 4).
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

    // A direct Arcane Blast hit on an enemy: Storm Conduit's mark (15 sec).
    void MindBlasted(Player* player, Unit* enemy)
    {
        std::map<ObjectGuid, uint32>& blasted = StateOf(player).Blasted;
        for (auto it = blasted.begin(); it != blasted.end();)
            it = Now() - it->second >= BLASTED_MS ? blasted.erase(it) : std::next(it);
        blasted[enemy->GetGUID()] = Now();
    }

    // A direct Lightning Bolt hit: Insight (8 sec apart); Storm Conduit, on an enemy the Hero's Arcane Blast hit,
    // the next Insight volley 20% more.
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

    // Starfall Equation: a direct Starfire hit, Insight and the next Arcane Blast 10% more (8 sec apart).
    void MindStarfire(Player* player)
    {
        State& state = StateOf(player);
        if (!HasMindMarker(player, MOD_STARFALL_EQUATION) || !Ready(state.StarfallAt, STARFALL_EVERY_MS))
            return;
        state.StarfallAt = Now();
        GainInsight(player, 1);
        Renew(player, SPELL_STARFALL_EQUATION);
    }

    // Missile Shards: a direct Frostbolt hit readies the next empowered channel's split (15 sec).
    void MindFrostbolt(Player* player)
    {
        if (HasMindMarker(player, MOD_MISSILE_SHARDS))
            StateOf(player).ShardsAt = Now();
    }

    // Arcane Charge: Arcane Explosion within 6 sec of an empowered channel bursts for 25% of spell power on up to
    // 5 enemies within 8 yards (once a channel).
    void MindExplosion(Player* player)
    {
        State& state = StateOf(player);
        if (!HasMindMarker(player, MOD_ARCANE_CHARGE) || !state.EmpoweredAt
            || Now() - state.EmpoweredAt > ARCANE_CHARGE_MS)
            return;
        state.EmpoweredAt = 0;
        float burst = RunePower(player, SPELL_SCHOOL_MASK_ARCANE, SPELL_ARCANE_BLAST) * ARCANE_CHARGE_POWER;
        for (Unit* enemy : EnemiesIn(player, Circle(player->GetPosition(), ARCANE_CHARGE_RADIUS),
            ARCANE_CHARGE_TARGETS))
            Strike(player, enemy, SPELL_ARCANE_CHARGE, burst);
    }

    // Evocative Mind: Evocation begun within 30 sec of an empowered channel, 2% of maximum mana (30 sec apart).
    void MindEvocation(Player* player)
    {
        State& state = StateOf(player);
        if (!HasMindMarker(player, MOD_EVOCATIVE_MIND) || !state.EmpoweredAt
            || Now() - state.EmpoweredAt > EVOCATIVE_AFTER_MS || !Ready(state.EvocativeAt, EVOCATIVE_EVERY_MS))
            return;
        state.EvocativeAt = Now();
        player->EnergizeBySpell(player, SPELL_EVOCATION,
            uint32(player->GetMaxPower(POWER_MANA) * EVOCATIVE_MANA_PCT / 100.0f), POWER_MANA);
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

    // Arcane Missiles at 4 Insight or more spends it all: its Insight volley, 5 missiles, flies with the (hasted)
    // channel (Overclocked Intellect: all as it starts; Unbound Mind: no channel, every missile on its own, 0.5 sec
    // apart, its own missiles too, as the Hero's Arcane Missiles). The mana comes back after the cast
    // (spell_titan_rune_arcane_missiles).
    void Empower(Player* player, Unit* target, SpellInfo const* missiles)
    {
        uint8 spent = Insight(player);
        player->RemoveAurasDueToSpell(SPELL_ARCANE_INSIGHT);
        player->RemoveAurasDueToSpell(SPELL_MIND_UNBOUND);
        auto volley = std::make_shared<InsightVolley>();
        volley->Primary = target->GetGUID();
        volley->Missile = MissileOf(missiles);
        if (HasMindMarker(player, MOD_PATIENT_CALCULATION) && spent > INSIGHT_THRESHOLD)
            volley->Bonus += PATIENT_STEP * float(spent - INSIGHT_THRESHOLD);
        if (player->HasAura(SPELL_STORM_CONDUIT_CHARGE))
        {
            player->RemoveAurasDueToSpell(SPELL_STORM_CONDUIT_CHARGE);
            volley->Bonus *= STORM_CONDUIT;
        }
        State& state = StateOf(player);
        state.MindTarget = target->GetGUID();
        if (HasMindMarker(player, MOD_MISSILE_SHARDS) && state.ShardsAt && Now() - state.ShardsAt <= SHARDS_READY_MS)
        {
            state.ShardsAt = 0;
            volley->Shards = true;
        }
        bool unbound = HasMindMarker(player, MOD_UNBOUND_MIND);
        bool overclocked = HasMindMarker(player, MOD_OVERCLOCKED_INTELLECT);
        if (overclocked)
            volley->Bonus *= OVERCLOCKED;
        volley->Channelled = !unbound && !overclocked;
        StateOf(player).MindChannel = !unbound;
        uint32 duration = uint32(std::max(1000, ChannelMs(player, missiles)));
        for (uint32 i = 0; i < INSIGHT_MISSILES; ++i)
        {
            uint32 at = unbound ? i * UNBOUND_SPACING_MS : overclocked ? i * OVERCLOCK_SPACING_MS
                : duration * (2 * i + 1) / (2 * INSIGHT_MISSILES);
            player->m_Events.AddEventAtOffset([player, volley]() { FireInsight(player, volley); }, Milliseconds(at));
        }
        if (!unbound)
            return;
        // Its own missiles (the rank's only fly at a channel's target): as much as they would deal, still the
        // Hero's Arcane Missiles (91207 is not one of the runes' own for rune power: tools/runes/rune_power.py).
        uint32 missile = volley->Missile, count = MissileCount(missiles);
        ObjectGuid victim = volley->Primary;
        for (uint32 i = 0; i < count && missile; ++i)
            player->m_Events.AddEventAtOffset([player, victim, missile]()
            {
                Unit* at = ObjectAccessor::GetUnit(*player, victim);
                if (player->IsInWorld() && player->IsAlive() && Valid(player, at))
                    Strike(player, at, SPELL_UNBOUND_MISSILE, DirectDamage(player, at, missile));
            }, Milliseconds(i * UNBOUND_SPACING_MS));
        player->m_Events.AddEventAtOffset([player]()
        {
            if (player->IsInWorld() && player->IsAlive() && player->HasAura(SPELL_RUNE_ARCANE_MIND))
                MindComplete(player);
        }, Milliseconds(std::max(count, INSIGHT_MISSILES) * UNBOUND_SPACING_MS));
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

    // An Icicle strikes (any of the crown's): Deep Freeze 20% more on the Hero's Frostbite (checked first); a
    // Frostbolt's on their Permafrost, 25% more (spent). Then Frostbite (6 sec); every third strike, Cold Front's
    // instant Frostbolt.
    void IcicleStrike(Player* player, Unit* victim, float amount, bool frostbolt)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        if (HasCrownMarker(player, MOD_DEEP_FREEZE) && Frostbitten(player, victim))
            amount *= DEEP_FREEZE;
        if (frostbolt && victim->HasAura(SPELL_PERMAFROST, me))
        {
            victim->RemoveAurasDueToSpell(SPELL_PERMAFROST, me);
            amount *= PERMAFROST;
        }
        Strike(player, victim, SPELL_ICICLE, amount);
        if (victim->IsAlive())
            Lasting(player, victim, SPELL_CROWN_FROSTBITE, FROSTBITE_MS);
        if (HasCrownMarker(player, MOD_COLD_FRONT) && ++state.IcicleAttacks >= AFTERMATH_EVERY)
        {
            state.IcicleAttacks = 0;
            Renew(player, SPELL_COLD_FRONT);
        }
    }

    // A Frostbolt's Icicle loosed at its victim (gone or out of reach: it melts). Splintering Ice: half of it to up
    // to 2 others within 8 yards. crowned: it waited in the crown (Runic Rime's extra one did not).
    void LoosenIcicle(Player* player, ObjectGuid victimGuid, float icicle, bool crowned = true)
    {
        State& state = StateOf(player);
        if (crowned && state.Icicles)
            --state.Icicles;
        ShowCrown(player);
        Unit* victim = ObjectAccessor::GetUnit(*player, victimGuid);
        if (!player->IsAlive() || !Valid(player, victim) || !player->IsWithinDistInMap(victim, ICICLE_RANGE))
        {
            Trace(player, "Icicle melted: its target is gone or out of reach");
            return;
        }
        Trace(player, Acore::StringFormat("Icicle loosed at {} for {}", victim->GetName(), icicle));
        if (HasCrownMarker(player, MOD_SPLINTERING_ICE))
        {
            std::size_t count = SPLINTERING_TARGETS;
            for (Unit* enemy : EnemiesAround(player, victim, SPLINTERING_RADIUS))
                if (enemy != victim && count)
                {
                    Strike(player, enemy, SPELL_ICE_SPLINTER, icicle * SPLINTERING_SHARE);
                    --count;
                }
        }
        IcicleStrike(player, victim, icicle, true);
    }

    // A direct Frostbolt hit forms an Icicle (5 waiting at most): 30% of the Frostbolt's damage (Glacial Spear 40%
    // more), loosed 1 sec later at the same victim. Runic Rime: after the Hero's Icy Touch on it (6 sec), one more
    // at half, beside the crown.
    void FormIcicle(Player* player, Unit* victim, float frostbolt)
    {
        State& state = StateOf(player);
        if (frostbolt <= 0.0f)
            return;
        float icicle = frostbolt * ICICLE_SHARE * (HasCrownMarker(player, MOD_GLACIAL_SPEAR) ? GLACIAL_SPEAR : 1.0f);
        ObjectGuid guid = victim->GetGUID();
        auto rime = state.RimeOn.find(guid);
        if (rime != state.RimeOn.end())
        {
            if (Now() - rime->second <= RIME_MS)
                player->m_Events.AddEventAtOffset([player, guid, icicle]()
                {
                    if (player->IsInWorld())
                        LoosenIcicle(player, guid, icicle * RIME_SHARE, false);
                }, Milliseconds(ICICLE_DELAY_MS + 200));
            state.RimeOn.erase(rime);
        }
        if (state.Icicles >= MAX_ICICLES)
        {
            Trace(player, Acore::StringFormat("Frostbolt hit for {}: no Icicle ({} waiting)", frostbolt,
                state.Icicles));
            return;
        }
        ++state.Icicles;
        ShowCrown(player);
        player->m_Events.AddEventAtOffset([player, guid, icicle]()
        {
            if (player->IsInWorld())
                LoosenIcicle(player, guid, icicle);
        }, Milliseconds(ICICLE_DELAY_MS));
    }

    // Twin Icicles: a direct Ice Lance hit looses 2 at its target, 20% of spell power each (Twin Fangs 25%). The
    // second: Twin Fangs' wound (10% over 4 sec), Glacial Wound (20% over 6 sec), Cold Snap (the next Frostbolt 15%
    // faster).
    void CrownIceLance(Player* player, Unit* victim)
    {
        float icicle = CrownPower(player) * (HasCrownMarker(player, MOD_TWIN_FANGS) ? TWIN_FANGS_POWER : TWIN_POWER);
        IcicleStrike(player, victim, icicle, false);
        ObjectGuid guid = victim->GetGUID();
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

    // Shattered Front: Cone of Cold's Icicle at an enemy it hit (5 a cast), 15% of spell power (Frozen Volley: 2 of
    // 10%); Brittle Impact 30% more on the Hero's Frostbite; Permafrost: 20% slower for 3 sec, and their next
    // Frostbolt Icicle there 25% more.
    void CrownCone(Player* player, Unit* victim)
    {
        bool volley = HasCrownMarker(player, MOD_FROZEN_VOLLEY);
        float icicle = CrownPower(player) * (volley ? VOLLEY_POWER : FRONT_POWER)
            * (HasCrownMarker(player, MOD_BRITTLE_IMPACT) && Frostbitten(player, victim) ? BRITTLE_IMPACT : 1.0f);
        IcicleStrike(player, victim, icicle, false);
        if (volley && victim->IsAlive())
            IcicleStrike(player, victim, icicle, false);
        if (HasCrownMarker(player, MOD_PERMAFROST) && victim->IsAlive())
            Lasting(player, victim, SPELL_PERMAFROST, PERMAFROST_MS);
    }

    // Frostfire Fracture: a direct Fire Blast on the Hero's Frostbite erupts in an Icicle, 25% of spell power to it
    // and up to 2 others within 6 yards (8 sec apart). Runic Rime: Icy Touch readies the extra Icicle (6 sec).
    void CrownStrike(Player* player, Unit* victim, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (firstRank == SPELL_ICY_TOUCH && HasCrownMarker(player, MOD_RUNIC_RIME))
            state.RimeOn[victim->GetGUID()] = Now();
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
    // within 6 yards for 40%, else 20% more. Gathering Blizzard: each, the next Ice Lance 5% more (20% at most).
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
            if (count == WHITEOUT_TARGETS)
                icicle *= WHITEOUT_ALONE;
        }
        IcicleStrike(player, best, icicle, false);
        if (HasCrownMarker(player, MOD_GATHERING_BLIZZARD))
        {
            Aura* gathering = player->GetAura(SPELL_GATHERING_BLIZZARD);
            if (!gathering)
                gathering = player->AddAura(SPELL_GATHERING_BLIZZARD, player);
            else if (gathering->GetStackAmount() < GATHERING_STACKS)
                gathering->ModStackAmount(1);
            if (gathering)
                gathering->RefreshDuration();
        }
    }

    // A direct Frostbolt or Ice Lance hit's damage: 8% more on the Hero's Frostbite; an Ice Lance spends Gathering
    // Blizzard (5% more a stack).
    float CrownBoltDamage(Player* player, Unit* victim, uint32 firstRank, float damage)
    {
        if (Frostbitten(player, victim))
            damage *= FROSTBITE_BONUS;
        if (firstRank == SPELL_ICE_LANCE)
            if (Aura* gathering = player->GetAura(SPELL_GATHERING_BLIZZARD))
            {
                damage *= 1.0f + GATHERING_STEP * float(gathering->GetStackAmount());
                player->RemoveAurasDueToSpell(SPELL_GATHERING_BLIZZARD);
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

    // A flight hit (Clinging Embers: 25% more of it over 6 sec).
    void FlightHit(Player* player, Unit* enemy, float amount)
    {
        Strike(player, enemy, SPELL_PHOENIX_FLIGHT, amount);
        if (HasPhoenixMarker(player, MOD_CLINGING_EMBERS) && enemy->IsAlive())
            AddDot(player, enemy, SPELL_CLINGING_EMBERS, amount * CLINGING_SHARE, CLINGING_MS);
    }

    // Fire Blast on the Ember's host calls the phoenix: it dives from high above the Hero onto the host at 20 yards
    // a second (Homeward Flame: 40), burning up to 4 enemies under its path for 25% of the Pyroblast's damage
    // (Broadwing: 30%, a wider path), and strikes the host for 50% (Sun Talon: 75%). Ashen Flock: 3 birds, a third
    // each. Then Death Spiral circles the host 2 sec and strikes it again; Wild Flight swoops through up to 2 enemies
    // within 10 yards of it (FlightTick).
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
        // Flamekeeper: on the Hero's Flame Shock host, 20% of their spell power as it is released.
        if (HasPhoenixMarker(player, MOD_FLAMEKEEPER)
            && host->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID()))
            Strike(player, host, SPELL_FLAMEKEEPER,
                RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_PYROBLAST) * FLAMEKEEPER_POWER);
        // Lava Flock: a Lava Burst hit this Ember's host, one bird more for 30%.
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
            flight.Share = extra ? LAVA_FLOCK_SHARE : 1.0f / float(birds);
            flight.Pyro = pyroblast;
            flight.Cross = pyroblast * (broad ? BROADWING_CROSS : PHOENIX_CROSS);
            flight.HalfWidth = broad ? BROADWING_HALF_WIDTH : PHOENIX_HALF_WIDTH;
            flight.Speed = HasPhoenixMarker(player, MOD_HOMEWARD_FLAME) ? HOMEWARD_SPEED : PHOENIX_SPEED;
            flight.Born = now;
            flight.Last = at;
            flight.LastTrail = at;
            state.Flights.push_back(flight);
        }
    }

    // A phoenix's flight over. Ashen Flock: each bird, the next Pyroblast 5% faster (up to 15%, 6 sec). Once a
    // release (a flock's birds share it): Homeward Flame, Fire Blast 2 sec closer; Rebirth, a burst of 35% of the
    // Pyroblast's damage to up to 5 enemies within 6 yards of where it ends.
    void PhoenixLands(Player* player, Flight const& flight, Position const& at)
    {
        State& state = StateOf(player);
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
        // Wildfire Return: Flame Shock on its host 2 sec longer (6 sec an application); Emberguard: in Fire Ward,
        // an absorb of 40% of spell power (12 sec apart).
        Unit* host = ObjectAccessor::GetUnit(*player, flight.Host);
        if (HasPhoenixMarker(player, MOD_WILDFIRE_RETURN) && host)
            if (Aura* shock = host->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID()))
                ExtendAura(shock, WILDFIRE_EXTEND_MS, WILDFIRE_MOST_MS);
        if (HasPhoenixMarker(player, MOD_EMBERGUARD) && Ready(state.EmberguardAt, EMBERGUARD_EVERY_MS)
            && player->GetAuraOfRankedSpell(SPELL_FIRE_WARD, player->GetGUID()))
        {
            state.EmberguardAt = Now();
            Ward(player, player, SPELL_EMBERGUARD,
                RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_PYROBLAST, false) * EMBERGUARD_POWER);
        }
        if (HasPhoenixMarker(player, MOD_HOMEWARD_FLAME))
            if (uint32 rank = KnownRank(player, SPELL_FIRE_BLAST); rank && player->GetSpellCooldownDelay(rank))
                player->ModifySpellCooldown(rank, -int32(std::min<uint32>(HOMEWARD_MS,
                    player->GetSpellCooldownDelay(rank))));
        if (!HasPhoenixMarker(player, MOD_REBIRTH))
            return;
        std::vector<Unit*> enemies = EnemiesIn(player, Circle(at, REBIRTH_RADIUS), REBIRTH_TARGETS);
        if (!enemies.empty())
            enemies.front()->CastSpell(enemies.front(), SPELL_REBIRTH_LOOK, true);
        for (Unit* enemy : enemies)
            Strike(player, enemy, SPELL_REBIRTH, flight.Pyro * REBIRTH_SHARE);
    }

    // Scorched Earth's trail: a tick a second (6% of the Pyroblast's damage) to up to 5 enemies on it, once however
    // many patches they stand on.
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
                    FlightHit(player, enemy, flight.Cross * flight.Share);
                    PhoenixErupt(player, flight, enemy);
                    ++flight.Crossed;
                }
            if (!flight.Blazed && HasPhoenixMarker(player, MOD_BLAZING_PATH))
                if (DynamicObject* area = FlamestrikeArea(player);
                    area && area->GetExactDist2d(&here) <= area->GetRadius())
                {
                    flight.Blazed = true;
                    float blaze = RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_PYROBLAST) * BLAZING_PATH_POWER;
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
                    float bonus = HasPhoenixMarker(player, MOD_SUN_TALON) ? SUN_TALON : 1.0f;
                    if (player->HasAura(SPELL_HOT_PURSUIT))
                    {
                        player->RemoveAurasDueToSpell(SPELL_HOT_PURSUIT);
                        bonus *= HOT_PURSUIT;
                    }
                    FlightHit(player, host, flight.Pyro * PHOENIX_HOST * flight.Share * bonus);
                    // Phoenix Burn: 30% of spell power over 6 sec on its host (once a release).
                    if (state.BurnRelease != flight.Release && host->IsAlive())
                    {
                        state.BurnRelease = flight.Release;
                        AddDot(player, host, SPELL_PHOENIX_BURN,
                            RunePower(player, SPELL_SCHOOL_MASK_FIRE, SPELL_PYROBLAST) * PHOENIX_BURN_POWER,
                            PHOENIX_BURN_MS);
                    }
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
                    Strike(player, host, SPELL_PHOENIX_FLIGHT, flight.Pyro * SPIRAL_SHARE * flight.Share);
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
                        FlightHit(player, next, flight.Cross * flight.Share);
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
    }

    void DismissPhoenixes(Player* player)
    {
        State& state = StateOf(player);
        for (Flight const& flight : state.Flights)
            Dismiss(player, flight.Bird);
        state.Flights.clear();
        state.Scorch.clear();
        player->RemoveDynObject(SPELL_SCORCHED_EARTH);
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

    // The Orb's bolt (or lance) at an enemy, from the Orb, the Hero's: Event Horizon 50% more within 5 yards of it,
    // Astral Focus 60% more on its victim.
    void OrbStrike(Player* player, Unit* orb, Unit* enemy, float share, uint32 spellId)
    {
        State& state = StateOf(player);
        float amount = state.OrbBolt * share;
        if (HasHorizonMarker(player, MOD_EVENT_HORIZON) && orb->GetExactDist2d(enemy) <= EVENT_RADIUS)
            amount *= EVENT_HORIZON;
        if (HasHorizonMarker(player, MOD_ASTRAL_FOCUS) && enemy->GetGUID() == state.OrbVictim)
            amount *= ASTRAL_FOCUS;
        // Starward Satellite: on the Hero's Moonfire target 20% more, and the Moonfire 1 sec longer (4 sec an
        // application, 2 sec apart).
        if (HasHorizonMarker(player, MOD_STARWARD_SATELLITE))
            if (Aura* moonfire = enemy->GetAuraOfRankedSpell(SPELL_MOONFIRE, player->GetGUID()))
            {
                amount *= STARWARD;
                if (Ready(state.StarwardAt, STARWARD_EVERY_MS))
                {
                    state.StarwardAt = Now();
                    ExtendAura(moonfire, STARWARD_EXTEND_MS, STARWARD_MOST_MS);
                }
            }
        int32 points = std::max<int32>(1, int32(amount));
        orb->CastCustomSpell(enemy, spellId, &points, nullptr, nullptr, true, nullptr, nullptr, player->GetGUID());
    }

    // The Orb set loose: two bolts at its victim; Astral Shelter, in the Hero's Power Word: Shield, an absorb of
    // 25% of their spell power (12 sec apart).
    void OrbLaunched(Player* player, Unit* from, Unit* victim)
    {
        State& state = StateOf(player);
        OrbStrike(player, from, victim, ORB_LAUNCH_SHARE, SPELL_ORB_LAUNCH);
        if (HasHorizonMarker(player, MOD_ASTRAL_SHELTER) && Ready(state.ShelterAt, SHELTER_EVERY_MS)
            && player->GetAuraOfRankedSpell(SPELL_POWER_WORD_SHIELD, player->GetGUID()))
        {
            state.ShelterAt = Now();
            Ward(player, player, SPELL_ASTRAL_SHELTER,
                RunePower(player, SPELL_SCHOOL_MASK_ARCANE, SPELL_ARCANE_BARRAGE, false) * SHELTER_POWER);
        }
    }

    // The Orb's victim, while it is out (nullptr: none, or another enemy).
    Unit* OrbVictimHit(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        return OrbSource(player) && enemy->GetGUID() == state.OrbVictim ? OrbSource(player) : nullptr;
    }

    // Arcane Blast on the Orb's victim: its next bolt 35% more.
    void HorizonBlast(Player* player, Unit* enemy)
    {
        if (OrbVictimHit(player, enemy))
            StateOf(player).OrbEmpower = BLAST_EMPOWER;
    }

    // Starfire on the Orb's victim: its next bolt also at one more enemy within 8 yards for half.
    void HorizonStarfire(Player* player, Unit* enemy)
    {
        if (OrbVictimHit(player, enemy))
            StateOf(player).OrbSplit = true;
    }

    // Orbital Lightning (Lightning Bolt) and Distant Spark (Arcane Shot) on the Orb's victim.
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
            OrbStrike(player, orb, enemy, 1.0f, SPELL_ORBITAL_LIGHTNING);
        }
        if (firstRank == SPELL_ARCANE_SHOT && HasHorizonMarker(player, MOD_DISTANT_SPARK))
            state.SparkUntil = Now() + DISTANT_SPARK_MS;
    }

    // Arcane Explosion within 8 yards of the Orb: a bolt's worth to up to 5 enemies within 8 yards of it (4 sec
    // apart).
    void HorizonExplosion(Player* player)
    {
        State& state = StateOf(player);
        Unit* orb = OrbSource(player);
        if (!orb || !Ready(state.OrbPulseAt, ORB_PULSE_EVERY_MS)
            || (orb != player && !player->IsWithinDist(orb, ORB_PULSE_RANGE)))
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

    // Evoked Remnant: Evocation completed while the Orb is out, 2 sec longer (once an Orb).
    void HorizonEvocation(Player* player)
    {
        State& state = StateOf(player);
        if (!HasHorizonMarker(player, MOD_EVOKED_REMNANT) || !OrbSource(player) || state.OrbEvoked)
            return;
        state.OrbEvoked = true;
        state.OrbUntil += EVOKED_MS;
        if (Aura* satellite = player->GetAura(SPELL_ORB_SATELLITE))
        {
            satellite->SetMaxDuration(satellite->GetMaxDuration() + int32(EVOKED_MS));
            satellite->SetDuration(satellite->GetDuration() + int32(EVOKED_MS));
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
    // a second for 20% of the Barrage's damage. Its course: on through its victim, 20 yards a second until it first
    // reaches an enemy, then 1.5; Event Horizon, to the victim's place and there it stays. Satellite: no creature;
    // the Hero wears it, circling them (its aura's look, drawn by the client), and its bolts fly from them.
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
        state.OrbSplit = state.OrbEvoked = false;
        state.SparkUntil = 0;
        if (HasHorizonMarker(player, MOD_SATELLITE))
        {
            state.OrbSatellite = true;
            state.OrbUntil = now + SATELLITE_MS;
            if (Aura* aura = player->AddAura(SPELL_ORB_SATELLITE, player))
            {
                aura->SetMaxDuration(int32(SATELLITE_MS));
                aura->SetDuration(int32(SATELLITE_MS));
            }
            OrbLaunched(player, player, victim);
            return;
        }
        float angle = player->GetAngle(victim);
        Position at = Toward(player->GetPosition(), angle, ORB_START);
        at.m_positionZ = player->GetPositionZ() + ORB_HEIGHT;
        at.SetOrientation(angle);
        TempSummon* orb = SummonFlier(player, NPC_RUNE_ARCANE_ORB, at, ORB_MS + EVOKED_MS + ORB_LINGER_MS,
            SPELL_ORB_FORM);
        if (!orb)
            return;
        state.Orb = orb->GetGUID();
        OrbLaunched(player, orb, victim);
        state.OrbLast = at;
        state.OrbHeading = angle;
        state.OrbSlowed = false;
        Position to = HasHorizonMarker(player, MOD_EVENT_HORIZON) ? victim->GetPosition()
            : Toward(at, angle, ORB_FAST * float(ORB_MS) / 1000.0f);
        OrbFly(player, orb, to, ORB_FAST);
    }

    // A bolt a second at its victim within 10 yards of the Orb (Satellite: 40 of the Hero), else the nearest enemy
    // there. Constellation: 2 more enemies in range for 75%. Prismatic Lance: a lance through up to 3 enemies behind
    // its target, 80% each.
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
        if (HasHorizonMarker(player, MOD_PRISMATIC_LANCE))
        {
            OrbStrike(player, orb, target, first, SPELL_PRISMATIC_LANCE);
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
            OrbStrike(player, orb, target, first, SPELL_ORB_BOLT);
        // Starfire's split and Distant Spark's pierce (5 sec): one more enemy within 8 yards for half, each.
        uint32 extra = (state.OrbSplit ? 1 : 0) + (state.SparkUntil && Now() < state.SparkUntil ? 1 : 0);
        state.OrbSplit = false;
        state.SparkUntil = 0;
        for (Unit* enemy : EnemiesAround(player, target, SPLIT_RANGE))
            if (enemy != target && extra)
            {
                OrbStrike(player, orb, enemy, ORB_SPLIT, SPELL_ORB_BOLT);
                --extra;
            }
        // Shattering Orbit: on the Hero's Frost Nova target, one more in their Frost Nova within 8 yards for half.
        if (HasHorizonMarker(player, MOD_SHATTERING_ORBIT)
            && target->GetAuraOfRankedSpell(SPELL_FROST_NOVA, player->GetGUID()))
            for (Unit* enemy : EnemiesAround(player, target, SPLIT_RANGE))
                if (enemy != target && enemy->GetAuraOfRankedSpell(SPELL_FROST_NOVA, player->GetGUID()))
                {
                    OrbStrike(player, orb, enemy, SHATTERING_SHARE, SPELL_ORB_BOLT);
                    break;
                }
        if (!HasHorizonMarker(player, MOD_CONSTELLATION))
            return;
        std::size_t count = CONSTELLATION_TARGETS;
        for (Unit* enemy : near)
            if (enemy != target && count)
            {
                OrbStrike(player, orb, enemy, CONSTELLATION_SHARE, SPELL_ORB_BOLT);
                --count;
            }
    }

    // The Orb's natural end. Supernova: 6 bolts' damage to up to 5 enemies within 8 yards; Dying Light: 3 bolts at
    // the Hero's target (else its victim), three times a bolt each; Astral Remnant: a field of 6 yards for 6 sec, a
    // bolt's damage every second to up to 5 enemies.
    void OrbEnding(Player* player, Unit* orb)
    {
        State& state = StateOf(player);
        Position at = orb->GetPosition();
        if (HasHorizonMarker(player, MOD_SUPERNOVA))
        {
            orb->CastSpell(orb, SPELL_SUPERNOVA_LOOK, true);
            for (Unit* enemy : EnemiesIn(player, Circle(at, SUPERNOVA_RADIUS), SUPERNOVA_TARGETS))
                OrbStrike(player, orb, enemy, SUPERNOVA_BOLTS, SPELL_SUPERNOVA);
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
                            OrbStrike(player, from, to, DYING_SHARE, SPELL_ORB_BOLT);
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
            state.RemnantTick = state.OrbBolt;
            PlaceDecals(player, SPELL_ASTRAL_REMNANT, { at });
        }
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

    // The Orb out: Wandering Star burns each enemy it passes through once (a bolt's damage, up to 5); a bolt a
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
        if (Now() < state.OrbUntil)
            return;
        OrbEnding(player, orb);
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

    // A pulse's heal on the bearer: half a Prayer of Mending (Steady Light: 75%).
    float StarPulse(Player* player, Unit* bearer)
    {
        return PrayerHeal(player, bearer) * STAR_PULSE_SHARE
            * (HasGuidingMarker(player, MOD_STEADY_LIGHT) ? STEADY_LIGHT : 1.0f);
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

    // The star leaves its bearer for another (0.5 sec on the way; its lifetime runs on). Gentle Passage: up to 3
    // injured allies along the way healed for half a pulse, once.
    void MoveStar(Player* player, Unit* from, Unit* to)
    {
        State& state = StateOf(player);
        if (from)
        {
            from->RemoveAurasDueToSpell(SPELL_GUIDING_STAR, player->GetGUID());
            from->CastSpell(to, SPELL_STAR_FLIGHT, true);
            // Leaving the Hero's Renew target: a trail, 15% of spell power every 2 sec for 6 sec (renewed).
            if (from->IsAlive() && from->GetAuraOfRankedSpell(SPELL_RENEW, player->GetGUID()))
            {
                int32 tick = std::max<int32>(1,
                    int32(TickBeforeHealingDone(player, StarPulse(player, from) * TRAIL_SHARE)));
                from->RemoveAurasDueToSpell(SPELL_GUIDING_TRAIL, player->GetGUID());
                Report(player, SPELL_GUIDING_TRAIL, 'H', tick);
                player->CastCustomSpell(from, SPELL_GUIDING_TRAIL, &tick, nullptr, nullptr, true);
            }
        }
        if (from && HasGuidingMarker(player, MOD_GENTLE_PASSAGE))
        {
            float half = StarPulse(player, to) * PASSAGE_SHARE;
            std::size_t count = PASSAGE_ALLIES;
            for (Unit* ally : MostInjured(player, STAR_RANGE))
                if (count && ally != from && ally != to && !ally->IsFullHealth()
                    && SegmentDist(ally->GetPosition(), from->GetPosition(), to->GetPosition()) <= PASSAGE_HALF_WIDTH)
                {
                    Mend(player, ally, SPELL_GENTLE_PASSAGE, half);
                    --count;
                }
        }
        state.StarBearer = to->GetGUID();
        state.StarTravelling = true;
        state.StarArriveAt = Now() + STAR_TRAVEL_MS;
        state.StarMovedAt = Now();
        state.StarFocus = 0;
    }

    // Its arrival: 75% of a Prayer of Mending (Sheltering Light: an absorb of a pulse twice over, 6 sec, renewed).
    void StarArrive(Player* player, Unit* bearer)
    {
        State& state = StateOf(player);
        state.StarTravelling = false;
        state.StarPulseTimer = 0;
        WearStar(player, bearer);
        float pulse = StarPulse(player, bearer);
        if (HasGuidingMarker(player, MOD_SHELTERING_LIGHT))
        {
            int32 shield = std::max<int32>(1, int32(pulse * SHELTER_SHARE));
            bearer->RemoveAurasDueToSpell(SPELL_SHELTERING_LIGHT, player->GetGUID());
            Report(player, SPELL_SHELTERING_LIGHT, 'A', shield);
            player->CastCustomSpell(bearer, SPELL_SHELTERING_LIGHT, &shield, nullptr, nullptr, true);
        }
        else
            Mend(player, bearer, SPELL_STAR_ARRIVAL, pulse * ARRIVAL_SHARE);
        // On the Hero's Earth Shield bearer: 30% of spell power to one injured ally within 10 yards (no charge).
        if (bearer->GetAuraOfRankedSpell(SPELL_EARTH_SHIELD, player->GetGUID()))
            for (Unit* ally : InjuredNear(player, bearer, EARTH_RANGE))
                if (ally != bearer && !ally->IsFullHealth())
                {
                    Mend(player, ally, SPELL_STAR_PULSE, pulse * EARTH_ARRIVAL_SHARE);
                    break;
                }
    }

    // Prayer of Mending: the star on its target, 12 sec (a new one replaces it, no farewell), arriving there at once
    // (its arrival's heal, Sheltering Light, the Earth Shield bearer's).
    void PlaceStar(Player* player, Unit* ally)
    {
        ClearStar(player);
        State& state = StateOf(player);
        state.StarBearer = ally->GetGUID();
        state.StarUntil = Now() + STAR_MS;
        state.StarFocus = 0;
        state.StarPulses = 0;
        state.StarMovedAt = 0;
        if (ally != player)
            player->CastSpell(ally, SPELL_STAR_FLIGHT, true);
        StarArrive(player, ally);
    }

    // Flash Heal or Greater Heal on another ally (Guardian Star: Greater Heal only) moves the star there, at most
    // once every 3 sec.
    void RedirectStar(Player* player, Unit* ally, bool greater)
    {
        State& state = StateOf(player);
        if (!state.StarBearer || state.StarTravelling || ally->GetGUID() == state.StarBearer || !CanBear(player, ally))
            return;
        if (HasGuidingMarker(player, MOD_GUARDIAN_STAR) && !greater)
            return;
        if (state.StarMovedAt && Now() - state.StarMovedAt < STAR_MOVE_MS)
            return;
        MoveStar(player, ObjectAccessor::GetUnit(*player, state.StarBearer), ally);
        // Greater Heal's redirect: an absorb of 30% of spell power on the new bearer (6 sec).
        if (greater)
            Ward(player, ally, SPELL_GUIDING_WARD, StarPulse(player, ally) * GUIDING_WARD_SHARE);
    }

    // Chain Guidance (Chain Heal) and Holy Passage (Holy Shock): their heal on another ally moves the star.
    void GuidingHeal(Player* player, Unit* ally, uint32 firstRank)
    {
        if ((firstRank == SPELL_CHAIN_HEAL && HasGuidingMarker(player, MOD_CHAIN_GUIDANCE))
            || (firstRank == SPELL_HOLY_SHOCK && HasGuidingMarker(player, MOD_HOLY_PASSAGE)))
            RedirectStar(player, ally, false);
    }

    // Its natural end on its bearer. Final Benediction: a heal of 2.5 pulses; Afterglow: 3.25 pulses over 8 sec;
    // Parting Grace: an absorb of 2 pulses (6 sec) and 30% speed (3 sec).
    void StarFarewell(Player* player, Unit* bearer)
    {
        float pulse = StarPulse(player, bearer);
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
        // Tidal Farewell: the Hero's Riptide on the bearer, 60% of spell power. Renewed Farewell: their Renew 4 sec
        // longer (6 sec an application), and 30%.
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

    // A pulse every 2 sec on its bearer while within reach (out of reach: paused). Guardian Star: 10% more a pulse
    // in a row on one bearer, up to 30%. Shared Light: the most injured other ally within 10 yards of the bearer
    // healed for 75% of it. Seeking Light: every third, the lowest ally within 15 yards for a pulse; a fallen
    // bearer's star moves on to them (else it fades).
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
        if (!CanBear(player, bearer))
            return;
        float pulse = StarPulse(player, bearer);
        float heal = pulse;
        if (HasGuidingMarker(player, MOD_GUARDIAN_STAR))
        {
            heal *= 1.0f + GUARDIAN_STEP * float(state.StarFocus);
            state.StarFocus = std::min<uint8>(GUARDIAN_STEPS, state.StarFocus + 1);
        }
        Mend(player, bearer, SPELL_STAR_PULSE, heal);
        // Earthen Star: on the Hero's Earth Shield bearer, 25% of spell power to one injured ally within 10 yards.
        if (HasGuidingMarker(player, MOD_EARTHEN_STAR)
            && bearer->GetAuraOfRankedSpell(SPELL_EARTH_SHIELD, player->GetGUID()))
            for (Unit* ally : InjuredNear(player, bearer, EARTH_RANGE))
                if (ally != bearer && !ally->IsFullHealth())
                {
                    Mend(player, ally, SPELL_STAR_PULSE, pulse * EARTHEN_SHARE);
                    break;
                }
        // Moonlit Star: their Rejuvenation on the bearer 1 sec longer (4 sec an application).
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
                Mend(player, allies.front(), SPELL_STAR_PULSE, pulse);
        }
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
    // Moonfire target (Lunar Guidance) 15% more; Frostfeather, half of it as Frost; then Moonlit Prey, their Moonfire
    // longer, Winter's Blessing's Moonfrost. Silver Wings: half of it (unpierced) to up to 4 others within 6 yards;
    // Lunar Wound: as much again as the victim took over 6 sec, an old wound kept up to twice the owl's whole;
    // Hunter's Pursuit: Exposed Prey on the marked target.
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
        }
        else
            Strike(player, victim, SPELL_OWL_DIVE, own);
        if (HasOwlMarker(player, MOD_SILVER_WINGS) && first)
        {
            std::size_t count = SILVER_WINGS_TARGETS;
            for (Unit* enemy : EnemiesAround(player, victim, SILVER_WINGS_RADIUS))
                if (enemy != victim && count)
                {
                    Strike(player, enemy, SPELL_OWL_DIVE, amount * SILVER_WINGS_SHARE);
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
            if (HasOwlMarker(player, MOD_WINTERS_BLESSING) && victim->GetAuraOfRankedSpell(SPELL_FROSTBOLT, me))
                Lasting(player, victim, SPELL_MOONFROST, MOONFROST_MS);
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
    // the next Starfire 20% cheaper; Moonpiercer 40% more on its own victim (not Silver Wings' others).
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

    // A direct Starfire hit calls an owl (3 waiting at most): 37.5% of the Starfire's damage, diving 1 sec later
    // (Swift Judgment 0.1; Patient Vigil 3, 30% more). Sentinel of the Hunt, with a Hunter's Mark of the Hero's out:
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

    // A direct Wrath on the Hero's Moonlit Prey: the owl's return strike, 20% of their spell power as Nature (on
    // their Hunter's Mark target, also one more within 8 yards for half; Sun and Moon, 15% to up to 4 within 6
    // yards); Twilight Hunt, the next Wrath there 25% more.
    void OwlReturn(Player* player, Unit* enemy)
    {
        ObjectGuid me = player->GetGUID();
        if (!enemy->HasAura(SPELL_MOONLIT_PREY, me))
            return;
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
    // an owl or the Sentinel out: 25% of spell power, 6 sec apart); Hunter's Pursuit's Exposed Prey spent.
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

    // A direct Frostbolt hit: Frostfeather's burst on an owl's victim before it dives (one a summon); Winter's
    // Blessing's Moonfrost spent: the Moonfire there 2 sec longer (its Frostbolt 20% more: OwlFrostboltDamage).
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

    // Winter's Blessing: a Frostbolt on the Hero's Moonfrost spends it, 20% more, their Moonfire there 2 sec
    // longer. The bolt's damage, as it hits.
    float OwlFrostboltDamage(Player* player, Unit* enemy, float damage)
    {
        ObjectGuid me = player->GetGUID();
        if (!enemy->HasAura(SPELL_MOONFROST, me))
            return damage;
        enemy->RemoveAurasDueToSpell(SPELL_MOONFROST, me);
        bool guidance = HasOwlMarker(player, MOD_LUNAR_GUIDANCE);
        OwlMoonfire(player, enemy, OWL_MOONFIRE_MS, guidance ? GUIDANCE_MOST_MS : OWL_MOONFIRE_MOST_MS);
        return damage * MOONFROST;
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

    // A mark of the Hero's on an enemy (5 enemies marked at most: the longest marked loses theirs). Fresh Sunlight
    // may be empowered by a Frostbolt again.
    void Mark(Player* player, Unit* enemy, uint32 spellId)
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
        if (spellId == SPELL_SUNLIGHT)
            state.FrozenSunlight.erase(enemy->GetGUID());
        Lasting(player, enemy, spellId, MarkMs(player));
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

    // The flare on an enemy in the Hero's Moonlight (the mark spent): 40% of their Nature spell power (Solar Return
    // 60% more; scale: a Lightning Bolt's 75%), ending the sequence. Their Insect Swarm there 2 sec longer (6 sec an
    // application at most); Astral Rupture's next tick now; Tidal Flare (a bolt's): half to one more within 8 yards.
    void SolarFlare(Player* player, Unit* enemy, float scale, bool bolt)
    {
        enemy->RemoveAurasDueToSpell(SPELL_MOONLIGHT, player->GetGUID());
        float flare = ConvergencePower(player, SPELL_SCHOOL_MASK_NATURE) * FLARE_POWER * scale
            * (HasConvergenceMarker(player, MOD_SOLAR_RETURN) ? SOLAR_RETURN : 1.0f);
        Strike(player, enemy, SPELL_SOLAR_FLARE, flare);
        Trace(player, Acore::StringFormat("Solar Flare for {}", int32(flare)));
        if (bolt && HasConvergenceMarker(player, MOD_TIDAL_FLARE))
            if (Unit* other = OtherEnemy(player, enemy, ECHO_RANGE))
                Strike(player, other, SPELL_SOLAR_FLARE, flare * TIDAL_SHARE);
        if (Aura* swarm = enemy->GetAuraOfRankedSpell(SPELL_INSECT_SWARM, player->GetGUID()))
        {
            ExtendAura(swarm, SWARM_EXTEND_MS, SWARM_EXTEND_MOST_MS);
            if (HasConvergenceMarker(player, MOD_INSECT_RENEWAL))
                Renew(player, SPELL_INSECT_RENEWAL);
        }
        AdvanceRupture(player, enemy);
        if (HasConvergenceMarker(player, MOD_LUNAR_DOMINANCE))
            Renew(player, SPELL_LUNAR_DOMINANCE);
        if (HasConvergenceMarker(player, MOD_STEADY_ORBIT))
            Renew(player, SPELL_STEADY_ORBIT);
        State& state = StateOf(player);
        if (HasConvergenceMarker(player, MOD_EVENTIDE))
        {
            Position at = enemy->GetPosition();
            state.EventideAt = at;
            state.EventideMap = player->GetMapId();
            state.EventideUntil = Now() + EVENTIDE_MS;
            state.EventideTickAt = Now();
            state.EventideTick = ConvergencePower(player, SPELL_SCHOOL_MASK_ARCANE) * EVENTIDE_POWER;
            PlaceDecals(player, SPELL_EVENTIDE, { at });
        }
        // Astral Ward: in Barkskin, an absorb of 40% of their spell power (12 sec apart).
        if (HasConvergenceMarker(player, MOD_ASTRAL_WARD) && player->HasAura(SPELL_BARKSKIN)
            && (!state.AstralWardAt || Now() - state.AstralWardAt >= ASTRAL_WARD_EVERY_MS))
        {
            state.AstralWardAt = Now();
            Ward(player, player, SPELL_ASTRAL_WARD,
                ConvergencePower(player, SPELL_SCHOOL_MASK_NATURE, false) * ASTRAL_WARD_POWER);
        }
    }

    // Wrath: on Moonlight, the flare; then (or else) it leaves Sunlight.
    void ConvergenceWrath(Player* player, Unit* enemy)
    {
        if (enemy->HasAura(SPELL_MOONLIGHT, player->GetGUID()))
            SolarFlare(player, enemy, 1.0f, false);
        if (enemy->IsAlive())
            Mark(player, enemy, SPELL_SUNLIGHT);
    }

    // A Lightning Bolt's direct hit on Moonlight: a flare of 75%, no Sunlight after (6 sec apart on each enemy).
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
        SolarFlare(player, enemy, BOLT_FLARE, true);
    }

    // Frozen Eclipse: a Frostbolt's direct hit on the Hero's Sunlight empowers the next collision (once a Sunlight).
    void ConvergenceFrostbolt(Player* player, Unit* enemy)
    {
        State& state = StateOf(player);
        if (!HasConvergenceMarker(player, MOD_FROZEN_ECLIPSE) || !enemy->HasAura(SPELL_SUNLIGHT, player->GetGUID())
            || !state.FrozenSunlight.insert(enemy->GetGUID()).second)
            return;
        Renew(player, SPELL_FROZEN_ECLIPSE);
    }

    // Starfire on Sunlight: the collision (80% of the Hero's Arcane spell power; Perfect Alignment 40% more; Long
    // Twilight 5% more for each 2 sec the Sunlight was on, up to 20%; Frozen Eclipse 25% more, spent), then
    // Moonlight. Converging Skies: half to up to 4 more within 6 yards; Astral Rupture: 150% of it over 6 sec
    // instead; Crossed Horizons: 35% to up to 3 enemies within 12 yards in the Hero's Moonlight. On their Moonfire
    // target: 40% to one more within 8 yards, and Twin Moons spreads the Moonfire there (8 sec apart); on their
    // Flame Shock target, Flame Eclipse adds 25% of their Fire spell power.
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
        if (player->HasAura(SPELL_FROZEN_ECLIPSE))
        {
            player->RemoveAurasDueToSpell(SPELL_FROZEN_ECLIPSE);
            bonus *= FROZEN_ECLIPSE;
        }
        float collision = ConvergencePower(player, SPELL_SCHOOL_MASK_ARCANE) * COLLISION_POWER * bonus
            * (HasConvergenceMarker(player, MOD_PERFECT_ALIGNMENT) ? PERFECT_ALIGNMENT : 1.0f);
        Trace(player, Acore::StringFormat("Lunar Collision for {}", int32(collision)));
        std::vector<Unit*> crossed;
        if (HasConvergenceMarker(player, MOD_CROSSED_HORIZONS))
            for (Unit* other : EnemiesAround(player, enemy, CROSSED_RANGE))
                if (other != enemy && crossed.size() < CROSSED_TARGETS
                    && other->HasAura(SPELL_MOONLIGHT, player->GetGUID()))
                    crossed.push_back(other);
        if (HasConvergenceMarker(player, MOD_ASTRAL_RUPTURE))
        {
            enemy->CastSpell(enemy, SPELL_COLLISION_LOOK, true);
            AddDot(player, enemy, SPELL_ASTRAL_RUPTURE, collision * RUPTURE_SHARE, RUPTURE_MS);
        }
        else
            Strike(player, enemy, SPELL_LUNAR_COLLISION, collision);
        if (HasConvergenceMarker(player, MOD_CONVERGING_SKIES))
        {
            std::size_t count = CONVERGING_TARGETS;
            for (Unit* other : EnemiesAround(player, enemy, CONVERGING_RADIUS))
                if (other != enemy && count)
                {
                    Strike(player, other, SPELL_LUNAR_COLLISION, collision * CONVERGING_SHARE);
                    --count;
                }
        }
        for (Unit* other : crossed)
            Strike(player, other, SPELL_LUNAR_COLLISION, collision * CROSSED_SHARE);
        if (Aura* moonfire = enemy->GetAuraOfRankedSpell(SPELL_MOONFIRE, player->GetGUID()))
        {
            if (Unit* other = OtherEnemy(player, enemy, ECHO_RANGE))
                Strike(player, other, SPELL_LUNAR_COLLISION, collision * MOONFIRE_SHARE);
            State& state = StateOf(player);
            if (HasConvergenceMarker(player, MOD_TWIN_MOONS)
                && (!state.TwinMoonsAt || Now() - state.TwinMoonsAt >= TWIN_MOONS_EVERY_MS))
                if (Unit* other = OtherEnemy(player, enemy, ECHO_RANGE, SPELL_MOONFIRE))
                    if (Aura* spread = player->AddAura(moonfire->GetId(), other))
                    {
                        state.TwinMoonsAt = Now();
                        spread->SetMaxDuration(moonfire->GetDuration());
                        spread->SetDuration(moonfire->GetDuration());
                    }
        }
        if (HasConvergenceMarker(player, MOD_FLAME_ECLIPSE)
            && enemy->GetAuraOfRankedSpell(SPELL_FLAME_SHOCK, player->GetGUID()))
            Strike(player, enemy, SPELL_FLAME_ECLIPSE,
                ConvergencePower(player, SPELL_SCHOOL_MASK_FIRE) * FLAME_ECLIPSE_POWER);
        if (enemy->IsAlive())
            Mark(player, enemy, SPELL_MOONLIGHT);
    }

    // Eventide's field: 10% of the Hero's Arcane spell power every second to up to 5 enemies within 6 yards, 4 sec:
    // its ticks timed from when it was laid, the one on its last moment still landing (4 in all).
    void EventideTick(Player* player, uint32 /*diff*/)
    {
        State& state = StateOf(player);
        if (!state.EventideUntil)
            return;
        bool ending = Now() >= state.EventideUntil;
        uint32 now = std::min(Now(), state.EventideUntil);
        if (player->GetMapId() == state.EventideMap && now - state.EventideTickAt >= EVENTIDE_TICK_MS)
        {
            state.EventideTickAt = now - state.EventideTickAt >= 2 * EVENTIDE_TICK_MS ? now
                : state.EventideTickAt + EVENTIDE_TICK_MS;
            for (Unit* enemy : EnemiesIn(player, Circle(state.EventideAt, EVENTIDE_RADIUS), EVENTIDE_TARGETS))
                Strike(player, enemy, SPELL_EVENTIDE_TICK, state.EventideTick);
        }
        if (ending || player->GetMapId() != state.EventideMap)
        {
            state.EventideUntil = 0;
            player->RemoveDynObject(SPELL_EVENTIDE);
        }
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
        state.GuardSwiped = state.GuardStone = state.GuardThunder = state.GuardShocked = false;
        player->RemoveAurasDueToSpell(SPELL_URSOCS_GUARD);
    }

    // The guard ms longer (Swipe's second, Earthshock Roar's).
    void LengthenGuard(Player* player, int32 ms)
    {
        if (Aura* guard = player->GetAura(SPELL_URSOCS_GUARD, player->GetGUID()))
        {
            guard->SetMaxDuration(guard->GetMaxDuration() + ms);
            guard->SetDuration(guard->GetDuration() + ms);
        }
    }

    // Barkskin in Bear Form: Ursoc's Guard, an absorb of 30% of maximum health (Earthen Hide 20% more) for 16 sec
    // (Long Guard 18); Barkskin back 30 sec sooner. Shielding Roots, in the Hero's Rejuvenation: 3% more for 4 sec.
    // What the guard absorbed is measured from its amount as raised (rune power's x3 in it, rune_power.cpp).
    void RaiseGuard(Player* player)
    {
        State& state = StateOf(player);
        EndGuard(player);
        int32 shield = std::max<int32>(1, int32(player->GetMaxHealth() * GUARD_PCT / 100.0f
            * (HasUrsocMarker(player, MOD_EARTHEN_HIDE) ? EARTHEN_HIDE : 1.0f)));
        int32 ms = GUARD_MS + (HasUrsocMarker(player, MOD_LONG_GUARD) ? LONG_GUARD_MS : 0);
        Report(player, SPELL_URSOCS_GUARD, 'A', shield);
        player->CastCustomSpell(player, SPELL_URSOCS_GUARD, &shield, nullptr, nullptr, true);
        if (Aura* guard = player->GetAura(SPELL_URSOCS_GUARD, player->GetGUID()))
        {
            guard->SetMaxDuration(ms);
            guard->SetDuration(ms);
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

    // The impact (Maul in the guard; Unbroken Champion: the guard running out, 125%): 75% of attack power and all
    // the guard absorbed (that part at most 250% of attack power; Crushing Champion 30% more, Stoneguard 20% more)
    // in a 10-yard cone in front (up to 5; Packbreaker 8). Earth Shock's empowering: 15% more, half of it Nature.
    // On the Hero's Mangle mark: 20% of attack power to up to 4 near it, and threat. Thunderbear's burst; Rending
    // Maul's bleed on their Mangle target; Defiant Roar's threat; Restoring Force, Lifebloom Hide (their own
    // Regrowth on them); Bear's Momentum.
    void Release(Player* player, int32 left, float scale)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK);
        float absorbed = float(std::max(0, state.GuardShield - std::max(0, left)));
        float blow = (ap * URSOC_AP + std::min(absorbed * ABSORBED_SHARE, ap * ABSORBED_MOST_AP)) * scale;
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
                enemy->RemoveAurasDueToSpell(SPELL_URSOCS_MARK, me);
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
        float cap = float(player->CountPctFromMaxHealth(int32(RESTORING_CAP_PCT)));
        float heal = 0.0f;
        if (HasUrsocMarker(player, MOD_RESTORING_FORCE))
            heal += std::min(dealt * RESTORING_SHARE, cap);
        if (HasUrsocMarker(player, MOD_LIFEBLOOM_HIDE) && player->GetAuraOfRankedSpell(SPELL_REGROWTH, me))
            heal += std::min(RunePower(player, SPELL_SCHOOL_MASK_NATURE, SPELL_MAUL, false) * LIFEBLOOM_POWER, cap);
        if (heal >= 1.0f)
        {
            int32 points = int32(heal);
            Report(player, SPELL_URSOC_MEND, 'H', points);
            player->CastCustomSpell(player, SPELL_URSOC_MEND, &points, nullptr, nullptr, true);
        }
        if (HasUrsocMarker(player, MOD_BEARS_MOMENTUM))
            Renew(player, SPELL_BEARS_MOMENTUM);
        EndGuard(player);
    }

    // Maul in the guard: the impact (Unbroken Champion: no, it waits for the guard's end).
    void MaulRelease(Player* player)
    {
        AuraEffect* guard = GuardEffect(player);
        if (!guard || HasUrsocMarker(player, MOD_UNBROKEN_CHAMPION))
            return;
        Release(player, guard->GetAmount(), 1.0f);
    }

    // Abilities in the guard: Mangle marks its target (6 sec; Ursoc's Challenge: it deals 15% less for 3 sec);
    // Swipe lengthens the guard 1 sec (once; not with Long Guard); Earth Shock empowers the impact (Earthshock Roar:
    // the guard 1 sec longer, once); Thunder Clap, Thunderbear's burst. Earth Shield healing the Hero: Stoneguard.
    void UrsocAbility(Player* player, Unit* target, uint32 firstRank)
    {
        State& state = StateOf(player);
        if (!GuardEffect(player))
            return;
        if (firstRank == SPELL_MANGLE_BEAR && target)
        {
            Lasting(player, target, SPELL_URSOCS_MARK, URSOCS_MARK_MS);
            if (HasUrsocMarker(player, MOD_URSOCS_CHALLENGE))
                Lasting(player, target, SPELL_URSOCS_CHALLENGE, CHALLENGE_MS);
        }
        if (firstRank == SPELL_SWIPE_BEAR && !state.GuardSwiped && !HasUrsocMarker(player, MOD_LONG_GUARD))
        {
            state.GuardSwiped = true;
            LengthenGuard(player, SWIPE_GUARD_MS);
        }
        if (firstRank == TankRunes::SPELL_EARTH_SHOCK)
        {
            Renew(player, SPELL_EARTHEN_FURY);
            if (HasUrsocMarker(player, MOD_EARTHSHOCK_ROAR) && !state.GuardShocked)
            {
                state.GuardShocked = true;
                LengthenGuard(player, SWIPE_GUARD_MS);
            }
        }
        if (firstRank == SPELL_THUNDER_CLAP && HasUrsocMarker(player, MOD_THUNDERBEAR))
            state.GuardThunder = true;
        if (firstRank == SPELL_EARTH_SHIELD_HEAL && HasUrsocMarker(player, MOD_STONEGUARD))
            state.GuardStone = true;
    }

    // The guard out: it ends with Bear Form. Unbroken Champion: its end releases the impact, 125%.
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
        if (HasUrsocMarker(player, MOD_UNBROKEN_CHAMPION))
            Release(player, guard ? guard->GetAmount() : 0, UNBROKEN_CHAMPION);
        else if (!guard)
            EndGuard(player);
    }

    void ClearDruids(Player* player)
    {
        State& state = StateOf(player);
        state.Owls = 0;
        state.OwlCount = 0;
        ++state.SentinelGen;                        // ends a Sentinel's attacks
        state.SentinelUntil = 0;
        state.Feathers.clear();
        for (uint32 spell : { SPELL_SWIFT_JUDGMENT, SPELL_WATCHFUL_FLIGHT, SPELL_GUIDING_WINGS,
                              SPELL_GUIDING_WINGS_SPEED, SPELL_STEADY_ORBIT, SPELL_LUNAR_DOMINANCE,
                              SPELL_EARTHEN_FURY, SPELL_BEARS_MOMENTUM, SPELL_SHIELDING_ROOTS,
                              SPELL_FROZEN_ECLIPSE, SPELL_INSECT_RENEWAL,
                              SPELL_ASTRAL_WARD })
            player->RemoveAurasDueToSpell(spell);
        for (ObjectGuid guid : state.Marked)
            if (Unit* unit = ObjectAccessor::GetUnit(*player, guid))
            {
                unit->RemoveAurasDueToSpell(SPELL_SUNLIGHT, player->GetGUID());
                unit->RemoveAurasDueToSpell(SPELL_MOONLIGHT, player->GetGUID());
            }
        state.Marked.clear();
        state.BoltFlares.clear();
        state.FrozenSunlight.clear();
        state.EventideUntil = 0;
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

    // Pistol Shot on its target: 60% of attack power (Heavy Caliber 40% more; Dead Aim, Arcane Powder) and a combo
    // point; Gunslinger, twice at 65%; Scattershot, a 10-yard cone, up to 3 more for half. Then Loaded Steel, the
    // powder's explosion, Storm Pistol, Marked Shot, Frozen Powder, Cut and Run, Efficient Duelist, Healing Powder,
    // Arcane Powder (the next Pistol Shot within 8 sec 25% more).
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

    // Broadside: 3 blasts at its target (30% of attack power plus 5% a combo point, to it and up to 7 within 8 yards
    // each),
    // the last a great explosion.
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

    // Charges onto the Hero's Lightning Shield, up to 9 (Overflow 12); full, the next Earth Shock is free.
    void AddCharges(Player* player, uint8 count)
    {
        AuraEffect* shield = Shield(player);
        if (!shield || !count)
            return;
        Aura* aura = shield->GetBase();
        uint8 most = ConduitMost(player);
        uint8 charges = uint8(std::min<uint32>(most, uint32(aura->GetCharges()) + count));
        if (charges > aura->GetCharges())
        {
            aura->SetCharges(charges);
            if (charges >= most)
                Renew(player, SPELL_FULL_CHARGE);
        }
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

    // Lightning Bolt cast (or Ball Lightning): its charges, twice as many cast instantly; Maelstrom Conduit, one for
    // each Maelstrom Weapon stack it spent.
    void ConduitCast(Player* player, Spell const* spell, uint8 charges)
    {
        State& state = StateOf(player);
        if (!spell->GetCastTime())
            charges *= 2;
        if (HasStormMarker(player, MOD_MAELSTROM_CONDUIT))
        {
            Aura* maelstrom = player->GetAura(SPELL_MAELSTROM_WEAPON);
            uint8 left = maelstrom ? maelstrom->GetStackAmount() : 0;
            if (left < state.MaelstromBefore)
                charges += state.MaelstromBefore - left;
        }
        state.MaelstromBefore = 0;
        AddCharges(player, charges);
    }

    // Lightning Bolt's hit: the Conduit's arc to another enemy within 10 yards (Forked Conduit: 2), Overload.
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

    // Fulmination: Earth Shock (target) releases every charge over 3 at it; Storm Lance (lance) is a lance through
    // every enemy in its line, stronger for every charge held, the release in it; Reflux (no target) at every enemy
    // around the Hero. A release: Chain Fulmination, Thunderstorm Release, Static Surge.
    void Fulminate(Player* player, Unit* target, bool lance)
    {
        AuraEffect* shield = Shield(player);
        uint8 held = shield ? shield->GetBase()->GetCharges() : 0;
        uint8 released = held > CONDUIT_KEPT ? held - CONDUIT_KEPT : 0;
        float power = ConduitPower(player, false);
        float hit = power * FULMINATION_POWER * released;
        std::vector<Unit*> struck;
        if (lance && target)
        {
            hit = power * LANCE_POWER * (1.0f + LANCE_A_CHARGE * held);
            Shape line;
            line.From = player->GetPosition();
            line.To = Toward(line.From, player->GetAngle(target), LANCE_LENGTH);
            line.HalfWidth = STORM_LANCE_HALF_WIDTH;
            struck = EnemiesIn(player, line, STORM_LANCE_TARGETS);
            struck.erase(std::remove(struck.begin(), struck.end(), target), struck.end());
            struck.insert(struck.begin(), target);
            for (Unit* enemy : struck)
                if (enemy == target)
                    StrikeAs(player, enemy, SPELL_STORM_LANCE_HIT, hit, TankRunes::SPELL_EARTH_SHOCK);
                else
                    Strike(player, enemy, SPELL_STORM_LANCE_HIT, hit);
        }
        if (!released)
            return;
        if (!lance)
        {
            if (target)
                struck = { target };
            else
                struck = EnemiesIn(player, Circle(player->GetPosition(), REFLUX_RADIUS), REFLUX_TARGETS);
            for (Unit* enemy : struck)
                Strike(player, enemy, SPELL_FULMINATION, hit);
        }
        shield->GetBase()->SetCharges(CONDUIT_KEPT);
        Galvanize(player);
        Trace(player, Acore::StringFormat("Fulmination releases {} charges for {}", released, int32(hit)));
        if (HasStormMarker(player, MOD_CHAIN_FULMINATION) && !struck.empty())
        {
            Unit* host = struck.front();
            std::size_t count = CHAIN_FULMINATION_ARCS;
            for (Unit* enemy : EnemiesAround(player, host, ARC_RANGE))
                if (count && std::find(struck.begin(), struck.end(), enemy) == struck.end())
                {
                    ArcTo(player, host, enemy, SPELL_FULMINATION, hit * CHAIN_FULMINATION_SHARE);
                    --count;
                }
        }
        if (HasStormMarker(player, MOD_THUNDERSTORM_RELEASE))
            for (Unit* enemy : EnemiesIn(player, Circle(player->GetPosition(), RELEASE_RADIUS), RELEASE_TARGETS))
            {
                player->CastSpell(enemy, SPELL_THUNDERSTORM_SLOW, true);
                Creature* creature = enemy->ToCreature();
                if (!creature || (!creature->isWorldBoss() && !creature->IsDungeonBoss()))
                    enemy->KnockbackFrom(player->GetPositionX(), player->GetPositionY(), RELEASE_SPEED_XY,
                        RELEASE_SPEED_Z);
            }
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
    // or the victim gone), it bursts on every enemy within 8 yards.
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
                        Strike(player, enemy, SPELL_BALL_LIGHTNING_BURST, itr->Power * BALL_BURST);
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

    // Every update with the rune: Galvanize kept to the charges; Static Field's zap.
    void ConduitTick(Player* player, uint32 diff)
    {
        Galvanize(player);
        if (!HasStormMarker(player, MOD_STATIC_FIELD))
            return;
        State& state = StateOf(player);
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

    // The Hero's own hits with the rune: Lightning Bolt (the Conduit's arc), Chain Lightning (its charges), Earth
    // Shock (Fulmination).
    void ConduitHit(Player* player, Unit* target, uint32 firstRank, float damage)
    {
        if (!player->IsValidAttackTarget(target))
            return;
        if (firstRank == SPELL_LIGHTNING_BOLT && damage > 0.0f)
            ConduitBolt(player, target, damage);
        else if (firstRank == SPELL_CHAIN_LIGHTNING)
            AddCharges(player, HasStormMarker(player, MOD_SUPERCHARGE) ? SUPERCHARGE_CHARGES : 1);
        else if (firstRank == TankRunes::SPELL_EARTH_SHOCK)
            Fulminate(player, target, false);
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

    // A discharge of Lightning Shield at the target: the shield's rank's damage, a third of spell power and 20% of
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

    // Static Strikes: up to 3 of the shield's charges, never its last, each a discharge (the Conduit's Shared
    // Current: none spent).
    void StaticStrikes(Player* player, Unit* target)
    {
        AuraEffect* shield = Shield(player);
        if (!shield)
            return;
        bool shared = HasStormMarker(player, MOD_SHARED_CURRENT) && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT);
        uint8 charges = shield->GetBase()->GetCharges();
        uint8 count = shared ? STATIC_STRIKES : std::min<uint8>(STATIC_STRIKES, charges > 1 ? charges - 1 : 0);
        for (uint8 i = 0; i < count && target->IsAlive(); ++i)
            Discharge(player, target, shield);
        if (!shared && count)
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

    // Thunderbomb landed on the target: after its fuse, a burst of 140% of weapon damage as Nature on every enemy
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
    // Stormstruck of them; at Lava Lash's target, Molten Spread, White-Hot, Cinder Echo.
    void LavaLashed(Player* player, std::vector<Unit*> const& struck, Unit* target)
    {
        State& state = StateOf(player);
        Tempo(player, 2);
        if (HasStormreaverMarker(player, MOD_STORMFRONT))
            RaiseStormfront(player);
        for (Unit* enemy : struck)
        {
            auto itr = state.Stormstruck.find(enemy->GetGUID());
            if (itr == state.Stormstruck.end() || Now() - itr->second >= STORMSTRUCK_MS)
                continue;
            float eruption = player->GetTotalAttackPowerValue(BASE_ATTACK) * ERUPTION_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_NATURE);
            Shape around = Circle(enemy->GetPosition(), STORM_ERUPTION_RADIUS);
            for (Unit* other : EnemiesIn(player, around, STORM_ERUPTION_TARGETS))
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
        if (HasStormreaverMarker(player, MOD_WHITE_HOT))
            AddDot(player, target, SPELL_WHITE_HOT_BURN, player->GetTotalAttackPowerValue(BASE_ATTACK) * WHITE_HOT_AP
                * SchoolBonus(player, SPELL_SCHOOL_MASK_FIRE), WHITE_HOT_MS);
        if (HasStormreaverMarker(player, MOD_CINDER_ECHO) && state.LastStormstrike > 0.0f)
            Strike(player, target, SPELL_CINDER_ECHO, state.LastStormstrike * CINDER_SHARE);
    }

    // Magma Breaker: a 10 yard cone before the Hero, 120% of weapon damage as Fire to up to 8 (their target first;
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

    // A fresh Cinder Wound's whole damage: 150% of attack power plus 100% of spell power (Cinderclaw 40% more;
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

    // A direct Shred or Mangle on a marked victim shatters the mark: 150% of attack power as Frost damage (Predator's
    // Fang 40% more; the Frostbolt's 25% or 40%; a Pack of Winter mark half); Glacial Claws, half to up to 3 within 8
    // yards; Marked Prey, half to one more. With the Hero's Rake on it, Frozen Wound: 25% of attack power over 6 sec
    // (Frozen Wound 50% more). Stormfang, Flamefang, Moonfrost; Pack of Winter's mark; Swift Hunt, Winter's
    // Recovery, Lingering Frost, Mending Fang, Clawing Cold.
    void Shatter(Player* player, Unit* target)
    {
        State& state = StateOf(player);
        ObjectGuid me = player->GetGUID();
        bool primary = target->HasAura(SPELL_FROZEN_PREY, me);
        bool pack = !primary && target->HasAura(SPELL_FROZEN_PREY_PACK, me);
        if (!primary && !pack)
            return;
        target->RemoveAurasDueToSpell(primary ? SPELL_FROZEN_PREY : SPELL_FROZEN_PREY_PACK, me);
        float ap = player->GetTotalAttackPowerValue(BASE_ATTACK);
        float damage = ap * SHATTER_AP;
        if (HasWhitefangMarker(player, MOD_PREDATORS_FANG))
            damage *= WHITEFANG_BONUS;
        bool chilled = primary && state.PreyChilled;
        if (chilled)
            damage *= HasWhitefangMarker(player, MOD_PREDATORS_CHILL) ? PREDATORS_CHILL : FROSTBOLT_CHILL;
        if (pack)
            damage *= PACK_FROST_SHARE;
        if (primary)
        {
            state.PreyOn.Clear();
            state.PreyChilled = false;
        }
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
                    Strike(player, enemy, SPELL_FANG_SHATTER, damage * ICEFANG_SHARE);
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
        if (primary && HasWhitefangMarker(player, MOD_PACK_OF_WINTER))
            for (Unit* enemy : EnemiesAround(player, target, PACK_FROST_RADIUS))
                if (enemy != target)
                {
                    Lasting(player, enemy, SPELL_FROZEN_PREY_PACK, PACK_FROST_MS);
                    break;
                }
        if (HasWhitefangMarker(player, MOD_SWIFT_HUNT))
            RenewFor(player, SPELL_PURSUING_CHILL, SWIFT_HUNT_MS);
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
        float dot = player->GetTotalAttackPowerValue(BASE_ATTACK) * CLAW_DOT_AP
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

    // Kindled or Frostbitten Swipe: 75% of attack power to up to 8 enemies within 8 yards; Fiery Explosion leaves half
    // a Cinder Wound on each, Glacial Burst slows them 50% and shatters every Frozen Prey among them.
    void EmpoweredSwipe(Player* player, bool fire)
    {
        player->RemoveAurasDueToSpell(fire ? SPELL_KINDLED : SPELL_FROSTBITTEN);
        player->CastSpell(player, fire ? SPELL_FIERY_EXPLOSION_LOOK : SPELL_GLACIAL_BURST_LOOK, true);
        float blast = player->GetTotalAttackPowerValue(BASE_ATTACK) * NOVA_AP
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
            {
                Lasting(player, enemy, SPELL_GLACIAL_SLOW, GLACIAL_SLOW_MS);
                if (player->HasAura(SPELL_RUNE_WHITEFANG))
                    Shatter(player, enemy);
            }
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
                              SPELL_GATHERING_BLIZZARD,
                              SPELL_STORM_CONDUIT_CHARGE, SPELL_STARFALL_EQUATION, SPELL_HOT_PURSUIT })
            player->RemoveAurasDueToSpell(spell);
        state.Icicles = 0;
        state.IcicleAttacks = 0;
        state.RimeOn.clear();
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
        ClearReworked(player);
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
        TeachSeraph(player, player->HasAura(SPELL_RUNE_SERAPHIC_FORM));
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
            || firstRank == SPELL_GREATER_HEAL || firstRank == SPELL_HOLY_LIGHT || firstRank == SPELL_GUARDIAN_SPIRIT
            || firstRank == SPELL_TREE_OF_LIFE || TankRunes::IsReplacedBase(firstRank);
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

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_throw_glaive::CheckTarget);
        AfterCast += SpellCastFn(spell_titan_rune_throw_glaive::Volley);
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

// Lightning Shield (every rank): the first draft's script (it gave way to Storm Within); nothing now.
class spell_titan_rune_lightning_shield : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_lightning_shield);

    // The Stormreaver: the shield keeps the charge its proc took.
    void Keep(ProcEventInfo& /*eventInfo*/)
    {
        Unit* caster = GetCaster();
        if (caster && caster == GetTarget() && caster->HasAura(SPELL_RUNE_STORMREAVER))
            GetAura()->ModCharges(1);
    }

    void Register() override
    {
        OnProc += AuraProcFn(spell_titan_rune_lightning_shield::Keep);
    }
};

// A Lightning Shield retaliation (its damage, every rank) with the Stormbound Conduit: Reflux, struck at a full
// shield (the charge this one took counted), a Fulmination at every enemy around the Hero.
class spell_titan_rune_lightning_shield_damage : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_lightning_shield_damage);

    void Strike()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && GetHitUnit() && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT)
            && HasStormMarker(player, MOD_REFLUX) && Charges(player) + 1 >= ConduitMost(player))
            Fulminate(player, nullptr, false);
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_lightning_shield_damage::Strike);
    }
};

// Thunder Clap (every rank) with Echoing Thunder: the charge (ChargeThunder).
class spell_titan_rune_thunder_clap : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_thunder_clap);

    void Storm()
    {
        if (Player* player = GetCaster()->ToPlayer())
            if (player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
                ChargeThunder(player);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_thunder_clap::Storm);
    }
};

// Shield Slam (every rank) with Echoing Thunder: while charged, a Thunder Echo (its damage before the target's
// mitigation).
class spell_titan_rune_shield_slam : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_shield_slam);

    void Echo()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
            ThunderEcho(player, target, GetHitDamage());
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_shield_slam::Echo);
    }
};

// Chain Heal (every rank) with the Wellspring, the Hero's own cast: 20% more on their Earth Shield bearer; there it
// releases the bearer's Wellspring (once a cast, not one it laid) and then lays or renews it. Jade Current: cast
// while the Hero channels Soothing Mist, it is cast at once (its mana as ever) without breaking the channel, so the
// mist can still be on the release's ally.
class spell_titan_rune_chain_heal : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_chain_heal);

    SpellCastResult Weave()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetExplTargetUnit();
        if (!player || !target || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_WELLSPRING)
            || !HasWellMarker(player, MOD_JADE_CURRENT) || !MistChannelTarget(player))
            return SPELL_CAST_OK;
        State& state = StateOf(player);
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
            || !player->HasAura(SPELL_RUNE_WELLSPRING) || !HasEarthShield(player, target))
            return;
        SetHitHeal(int32(GetHitHeal() * WEARER_BONUS));
        if (!_released && WellOn(player, target))
        {
            _released = true;
            ReleaseWell(player, target, float(GetHitHeal()));
        }
        LayWell(player, target);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_chain_heal::Weave);
        OnHit += SpellHitFn(spell_titan_rune_chain_heal::Flow);
    }

    bool _released = false;
};

// Earth Shield's heal (every rank) with the Wellspring: on its bearer, their Wellspring renewed (Flowing Waters).
class spell_titan_rune_earth_shield_heal : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_earth_shield_heal);

    void Flow()
    {
        Unit* origin = GetOriginalCaster() ? GetOriginalCaster() : GetCaster();
        Player* player = origin ? origin->ToPlayer() : nullptr;
        Unit* target = GetHitUnit();
        if (player && target && player->HasAura(SPELL_RUNE_WELLSPRING))
            WellShield(player, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_earth_shield_heal::Flow);
    }
};

// Soothing Mist's cast with the Wandering Mist: nothing more now (the first draft's Rolling Mist was here).
class spell_titan_rune_soothing_mist_cast : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_soothing_mist_cast);

    void Register() override { }
};

// Soothing Mist's ticks with the Wandering Mist: a Wandering Mist each tick, 25% of it; Effortless Breathing: 25%
// of a tick's mana back; Renewing Breath: the third tick, the Hero's Renew on the target 2 sec longer. Rolling Mist:
// a channel begun on another ally within a second of the last one's end leaves two ticks over 4 sec on the last
// target (12 sec apart).
class spell_titan_rune_soothing_mist : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_soothing_mist);

    void Tick(AuraEffect const* aurEff)
    {
        Unit* caster = GetCaster();
        Player* player = caster ? caster->ToPlayer() : nullptr;
        Unit* target = GetTarget();
        if (!player || !player->HasAura(SPELL_RUNE_WANDERING_MIST))
            return;
        StateOf(player).MistTickAmount = aurEff->GetAmount();
        if (HasMistMarker(player, MOD_EFFORTLESS_BREATHING))
        {
            int32 cost = int32(GetSpellInfo()->ManaCostPercentage * player->GetCreateMana() / 100);
            if (int32 back = int32(cost * EFFORTLESS_SHARE / SOOTHING_MIST_TICKS); back > 0)
                player->ModifyPower(POWER_MANA, back);
        }
        if (HasMistMarker(player, MOD_RENEWING_BREATH) && aurEff->GetTickNumber() == RENEWING_BREATH_TICK)
            if (Aura* renew = target->GetAuraOfRankedSpell(SPELL_RENEW, player->GetGUID()))
                ExtendAura(renew, MIST_RENEW_MS, MIST_RENEW_MOST_MS);
        Wander(player, target, float(aurEff->GetAmount()));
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
// cooldowns as ever) without breaking the channel; then Comforting Veil (Enveloping Mist: a lesser one on the most
// injured ally near the target, 30% of it) or Vivacious Flow (Vivify: 30% of its healing to that ally).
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
        else if (first == SPELL_VIVIFY && HasMistMarker(player, MOD_VIVACIOUS_FLOW))
        {
            int32 heal = std::max<int32>(1, int32(_castHeal * VIVACIOUS_SHARE));
            player->CastCustomSpell(ally, SPELL_WANDERING_MIST, &heal, nullptr, nullptr, true);
        }
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_mist_technique::Weave);
        OnHit += SpellHitFn(spell_titan_rune_mist_technique::Cast);
        AfterHit += SpellHitFn(spell_titan_rune_mist_technique::Share);
    }

    // The heal as cast (by AfterHit the core keeps only what it healed: nothing on a full ally).
    void Cast()
    {
        _castHeal = float(std::max(0, GetHitHeal()));
    }

    float _castHeal = 0.0f;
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
// Ice Lance (SunSpell); the others it was once registered on do nothing now.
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
        if (first == SPELL_FIREBALL || first == SPELL_FROSTBOLT || first == SPELL_ICE_LANCE)
            SunSpell(player, target, first);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_shattered_sun::Strike);
    }
};

// Trueshot (both windups): released, the Hero's Aimed Shot at its target (ReleaseTrueshot).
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
        TeachSeraph(player, player->HasAura(SPELL_RUNE_SERAPHIC_FORM));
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
        if (player->HasAura(SPELL_RUNE_HUNGERING_RIFT) || StateOf(player).Rift.Until)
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
        if (player->HasAura(SPELL_RUNE_ASTRAL_CONVERGENCE) || StateOf(player).EventideUntil)
            EventideTick(player, diff);
        if (StateOf(player).PatchUntil)
            HollowPatchTick(player, diff);
        if (player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
            HailTick(player, diff);
        if (StateOf(player).GuardShield)
            GuardTick(player);
        if (player->HasAura(SPELL_RUNE_STORMREAVER) || StateOf(player).StormfrontTimer)
            StormfrontTick(player, diff);
        if (player->HasAura(SPELL_RUNE_SWORN_AEGIS))
            OathTick(player, diff);
        if (StateOf(player).PyreHost || StateOf(player).AshUntil)
            PyreTick(player, diff);
        if (player->HasAura(SPELL_RUNE_SERAPHIC_FORM))
            SeraphTick(player, diff);
        if (!StateOf(player).Fragments.empty())
            FragmentTick(player);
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
        UNITHOOK_MODIFY_HEAL_RECEIVED, UNITHOOK_MODIFY_MELEE_DAMAGE, UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK,
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN }) { }

    // A spell's direct hit: the rework's new runes (Undertow, Righteous Intercession, Branded Harvest).
    void ModifySpellDamageTaken(Unit* target, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        if (damage <= 0)
            return;
        float amount = float(damage);
        ReworkedHit(target, attacker, amount, spellInfo);
        damage = int32(amount);
    }

    // A melee swing (Windfury's too): the Stormreaver's Stormbringer; the Conduit's Charged Blades; the rework's new
    // runes (Righteous Intercession, Branded Harvest).
    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        if (damage)
        {
            float amount = float(damage);
            ReworkedHit(target, attacker, amount, nullptr);
            damage = uint32(amount);
        }
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (!player || !target || !damage || !player->IsValidAttackTarget(target))
            return;
        if (player->HasAura(SPELL_RUNE_STORMREAVER))
            Stormbringer(player);
        if (player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT) && HasStormMarker(player, MOD_CHARGED_BLADES)
            && roll_chance_f(CHARGED_BLADES_CHANCE))
            AddCharges(player, 1);
    }

    // A tick of the Hero's Flame Shock with the Stormreaver: Lava Lash's reset.
    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        ReworkedTick(target, attacker, damage, spellInfo);
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (player && target && damage && spellInfo && spellInfo->GetFirstRankSpell()->Id == SPELL_FLAME_SHOCK
            && player->HasAura(SPELL_RUNE_STORMREAVER))
            LavaReset(player);
    }

    // Peaceful Focus (the Wandering Mist): Soothing Mist 15% stronger on a target wearing the Hero's Enveloping Mist.
    void ModifyHealReceived(Unit* target, Unit* healer, uint32& heal, SpellInfo const* spellInfo) override
    {
        // Guardian Flare: its target takes 40% more of the Seraphic Hero's healing.
        if (target && healer && heal && target->HasAura(SPELL_GUARDIAN_FLARE, healer->GetGUID()))
            heal = uint32(float(heal) * GUARDIAN_FLARE_MORE);
        if (target && healer && spellInfo && spellInfo->GetFirstRankSpell()->Id == SPELL_SOOTHING_MIST
            && healer->IsPlayer()
            && HasMistMarker(healer, MOD_PEACEFUL_FOCUS) && healer->HasAura(SPELL_RUNE_WANDERING_MIST)
            && target->GetAuraOfRankedSpell(SPELL_ENVELOPING_MIST, healer->GetGUID()))
            heal = uint32(heal * (1.0f + PEACEFUL_PCT / 100.0f));
    }

    void OnDamage(Unit* attacker, Unit* victim, uint32& damage) override
    {
        // The Sworn Aegis: the Oath's share reaching its Hero (Sanctified Oath: 35% lower).
        if (Player* sworn = victim && damage ? victim->ToPlayer() : nullptr; sworn && Splitting(sworn))
        {
            damage = uint32(float(damage) * oathSplits[sworn->GetGUID()].Cut);
            oathSplits.erase(sworn->GetGUID());
        }
        // The Seraphic Form's Guardian Seraph.
        if (victim && damage && victim->IsPlayer())
            GuardianSeraph(victim, damage);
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

// Arcane Blast (every rank): Arcane Mind's Insight (and Storm Conduit's mark); Astral Horizon, the Orb's victim
// empowers its next bolt.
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
            BlastInsight(player);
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

// Arcane Explosion (every rank): Arcane Mind's Expanding Intellect (2 Insight on 3 enemies or more, else 1, once a
// cast) and Arcane Charge; Astral Horizon, the Orb's pulse.
class spell_titan_rune_arcane_explosion : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_arcane_explosion);

    void Hit()
    {
        if (GetHitUnit())
            ++_hits;
    }

    void Done()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player)
            return;
        if (player->HasAura(SPELL_RUNE_ASTRAL_HORIZON))
            HorizonExplosion(player);
        if (!player->HasAura(SPELL_RUNE_ARCANE_MIND))
            return;
        MindExplosion(player);
        if (_hits && HasMindMarker(player, MOD_EXPANDING_INTELLECT))
            GainInsight(player, _hits >= EXPANDING_ENEMIES ? 2 : 1);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_arcane_explosion::Hit);
        AfterCast += SpellCastFn(spell_titan_rune_arcane_explosion::Done);
    }

    uint32 _hits = 0;
};

// Arcane Missiles (every rank) with Arcane Mind at 4 Insight or more: empowered (free, its Insight volley). Unbound
// Mind: no channel (its auras prevented; the missiles fly on their own).
class spell_titan_rune_arcane_missiles : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_arcane_missiles);

    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetExplTargetUnit();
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

// Flash Heal and Greater Heal (every rank) with Guiding Light: the star moves to their target.
class spell_titan_rune_guiding_heal : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_guiding_heal);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* ally = GetHitUnit();
        if (player && ally && player->HasAura(SPELL_RUNE_GUIDING_LIGHT))
            RedirectStar(player, ally, GetSpellInfo()->GetFirstRankSpell()->Id == SPELL_GREATER_HEAL);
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

// Starfire (every rank, direct hits): Elune's Guardian's owl, Astral Convergence's collision, Arcane Mind's
// Starfall Equation, Astral Horizon's split bolt.
class spell_titan_rune_starfire : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_starfire);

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
        if (player->HasAura(SPELL_RUNE_ASTRAL_HORIZON))
            HorizonStarfire(player, target);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_starfire::Hit);
    }
};

// Wrath (every rank): Twilight Hunt's 25% more on its marked target (the mark spent); Elune's Guardian's return
// strike on Moonlit Prey; Astral Convergence's Sunlight or flare.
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
            OwlReturn(player, target);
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
// Orbital Lightning), Frostbolt (Frozen Eclipse, Missile Shards, Frostfeather, Winter's Blessing, Frostbound Sermon),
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
            if (first == SPELL_CHARGE || first == SPELL_DIVINE_SHIELD || first == SPELL_FLASH_HEAL)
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
        if ((first == SPELL_REVENGE || first == TankRunes::SPELL_EARTH_SHOCK || first == SPELL_EARTH_SHIELD_HEAL)
            && (first == SPELL_EARTH_SHIELD_HEAL || LegendaryRunes::IsOriginal(GetSpell()))
            && player->HasAura(SPELL_RUNE_ECHOING_THUNDER))
            ThunderAbility(player, target, first, int32(_castHeal));
        if ((first == SPELL_RIPTIDE || first == SPELL_RENEW || first == SPELL_HOLY_SHOCK_HEAL)
            && (first == SPELL_HOLY_SHOCK_HEAL || !GetSpell()->IsTriggered()) && player->HasAura(SPELL_RUNE_WELLSPRING))
            WellTouch(player, target, first);
        if ((first == SPELL_HOLY_SHOCK_HEAL || (first == SPELL_CHAIN_HEAL && target == GetExplTargetUnit()))
            && player->HasAura(SPELL_RUNE_WANDERING_MIST))
            MistTechnique(player, target, first, _castHeal);
        // Ball Lightning's burst on its victim is Lightning Bolt's hit (its arcs and Overload); Storm Lance's
        // Fulmination is in its own hit.
        if (player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT)
            && (!GetSpell()->IsTriggered() || GetSpellInfo()->Id == SPELL_BALL_LIGHTNING_BURST))
            ConduitHit(player, target, first, float(GetHitDamage()));
        if ((first == SPELL_FROSTBOLT || first == SPELL_CHAIN_HEAL || first == SPELL_LAVA_LASH)
            && LegendaryRunes::IsOriginal(GetSpell()) && player->HasAura(SPELL_RUNE_DAWNBOUND_CRUSADER))
            DawnAbility(player, target, first);
        bool hostile = player->IsValidAttackTarget(target);
        if (first == SPELL_HORN_OF_WINTER && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HOWLING_NORTH))
            NorthHorn(player);
        if (hostile && GetHitDamage() > 0 && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HUNGERING_RIFT))
            RiftHit(player, target, first);
        if (hostile && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HOWLING_NORTH))
            NorthHit(player, target, first);
        if (hostile && player->HasAura(SPELL_RUNE_TRUESHOT))
        {
            if (first == SPELL_AIMED_SHOT && GetSpell()->IsTriggered() && TrueshotPending(player))
                TrueshotLanded(player, target, float(GetHitDamage()));
            else if ((first == SPELL_MULTI_SHOT || first == SPELL_SILENCING_SHOT) && !GetSpell()->IsTriggered())
                TrueshotCharge(player, first);
        }
        if (player->HasAura(SPELL_RUNE_SCARLET_BENEDICTION))
            ScarletHit(player, target, first, GetSpell(), _castHeal, _opened);
        if (player->HasAura(SPELL_RUNE_EVERGROVE) && player->IsFriendlyTo(target))
        {
            if (first == SPELL_REJUVENATION)
            {
                if (!GetSpell()->IsTriggered())
                    GroveRejuvenation(player, target, _groveBefore, _groveFull);
            }
            else if (first == SPELL_SWIFTMEND)
                GroveOvergrowth(player, target, _castHeal);
            else
                GroveHeal(player, target, first, _opened);
        }
        if (!GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_IRON_RECKONING))
            IronAbility(player, target, first, float(GetHitDamage()));
        if (first == SPELL_CHAIN_HEAL || first == SPELL_HOLY_SHOCK)
        {
            if (target != player && player->IsFriendlyTo(target) && player->HasAura(SPELL_RUNE_GUIDING_LIGHT))
                GuidingHeal(player, target, first);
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
                if (player->HasAura(SPELL_RUNE_SHATTERED_SUN) && LegendaryRunes::IsOriginal(GetSpell()))
                    SunSpell(player, target, first);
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
                break;
            case SPELL_FROSTBOLT:
                if (convergence)
                    ConvergenceFrostbolt(player, target);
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
                if (horizon)
                    HorizonStrike(player, target, first);
                if (player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN))
                    OwlShot(player, target, first);
                break;
            default:
                break;
        }
    }

    // Winter's Blessing: a Frostbolt on Moonfrost, 20% more. The Splintered Crown's Frostbite: a Frostbolt or Ice
    // Lance 8% more (and Gathering Blizzard's Ice Lance). Lava Lash's Flametongue bonus without an off-hand item.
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
        float damage = float(GetHitDamage());
        if (first == SPELL_FROSTBOLT && player->HasAura(SPELL_RUNE_ELUNES_GUARDIAN))
            damage = OwlFrostboltDamage(player, target, damage);
        if ((first == SPELL_FROSTBOLT || first == SPELL_ICE_LANCE) && player->HasAura(SPELL_RUNE_SPLINTERED_CROWN))
            damage = CrownBoltDamage(player, target, first, damage);
        if (GetSpellInfo()->Id == SPELL_LAVA_LASH)
            damage *= LavaLashFlametongue(player, false);
        if (first == SPELL_LAVA_LASH && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_STORMREAVER))
            damage *= LavaLashMultiplier(player);
        if (first == SPELL_FROST_STRIKE && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_HOWLING_NORTH))
            damage = NorthStrikeDamage(player, damage);
        if ((first == SPELL_AIMED_SHOT || first == SPELL_ARCANE_SHOT || first == SPELL_CHIMERA_SHOT)
            && player->HasAura(SPELL_RUNE_TRUESHOT))
            damage = TrueshotDamage(player, target, first, damage, GetSpell()->IsTriggered());
        SetHitDamage(int32(damage));
    }

    // Holy Shock or Chain Heal begun on the Wandering Mist's channel target (it ends the channel).
    SpellCastResult Watch()
    {
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (Player* player = GetCaster()->ToPlayer(); player && (first == SPELL_HOLY_SHOCK || first == SPELL_CHAIN_HEAL)
            && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_WANDERING_MIST))
            MistWatch(player);
        if (Player* player = GetCaster()->ToPlayer(); player && first == SPELL_LIGHTNING_BOLT
            && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            ConduitWatch(player);
        return SPELL_CAST_OK;
    }

    // Lightning Bolt cast with the Stormbound Conduit: its charge (ConduitCast).
    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && !GetSpell()->IsTriggered() && GetSpellInfo()->GetFirstRankSpell()->Id == SPELL_LIGHTNING_BOLT
            && player->HasAura(SPELL_RUNE_STORMBOUND_CONDUIT))
            ConduitCast(player, GetSpell(), 1);
    }

    // The Evergrove: the Hero's own Rejuvenation about to land (its stacks there before, and whether the ally was
    // at full health: 90% with Gentle Seeking).
    void Before(SpellMissInfo /*missInfo*/)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || GetSpell()->IsTriggered() || !player->HasAura(SPELL_RUNE_EVERGROVE)
            || GetSpellInfo()->GetFirstRankSpell()->Id != SPELL_REJUVENATION)
            return;
        _groveBefore = GroveStacks(player, target);
        _groveFull = HasGroveMarker(player, MOD_GROVE_GENTLE_SEEKING)
            ? target->GetHealthPct() >= GENTLE_SEEKING_PCT : target->IsFullHealth();
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_extended_hit::Watch);
        AfterCast += SpellCastFn(spell_titan_rune_extended_hit::Cast);
        BeforeHit += BeforeSpellHitFn(spell_titan_rune_extended_hit::Before);
        OnHit += SpellHitFn(spell_titan_rune_extended_hit::Damage);
        AfterHit += SpellHitFn(spell_titan_rune_extended_hit::Hit);
    }

    uint8 _cones = 0;
    uint8 _opened = 0;                              // Blooms opened, allies grown, by this cast
    float _castHeal = 0.0f;                         // the hit's heal as cast (OnHit), overhealing included
    uint8 _groveBefore = 0;
    bool _groveFull = false;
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

// The rework's new runes: the Hero's own spells they answer, by the spell (every rank). The Hero is the original
// caster where the spell is cast for them (Prayer of Mending's heal by its ally, Mind Sear's ticks).
bool IsMindSearTick(uint32 spellId)
{
    return spellId == SPELL_MIND_SEAR_DAMAGE || spellId == SPELL_MIND_SEAR_DAMAGE_RANK_2;
}

Player* ReworkedHero(SpellScript* script)
{
    Unit* caster = script->GetOriginalCaster() ? script->GetOriginalCaster() : script->GetCaster();
    return caster ? caster->ToPlayer() : nullptr;
}

// The Ashen Pyre: Immolate, Incinerate, Shadow Bolt, Searing Pain, Chaos Bolt, Soul Fire, Shadowburn and Conflagrate
// on the Pyre. Conflagrate keeps the Pyre's Immolate (put back with its time left after the hit consumed it); Ashen
// Brand's 40% more on Immolate's and Conflagrate's hits there.
class spell_titan_rune_ashen_pyre : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_ashen_pyre);

    void Before(SpellMissInfo missInfo)
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (missInfo != SPELL_MISS_NONE || !player || !target || !player->HasAura(SPELL_RUNE_ASHEN_PYRE)
            || GetSpellInfo()->GetFirstRankSpell()->Id != SPELL_CONFLAGRATE || PyreOf(player) != target)
            return;
        if (Aura* immolate = target->GetAuraOfRankedSpell(SPELL_IMMOLATE, player->GetGUID()))
        {
            _immolate = immolate->GetId();
            _left = immolate->GetDuration();
        }
    }

    void Damage()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (!player || !target || GetHitDamage() <= 0 || !player->HasAura(SPELL_RUNE_ASHEN_PYRE)
            || !HasPyreMarker(player, MOD_ASHEN_BRAND) || (first != SPELL_IMMOLATE && first != SPELL_CONFLAGRATE))
            return;
        if (first == SPELL_IMMOLATE || PyreOf(player) == target || _immolate)
            SetHitDamage(int32(float(GetHitDamage()) * ASHEN_BRAND));
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || !player->HasAura(SPELL_RUNE_ASHEN_PYRE) || !player->IsValidAttackTarget(target))
            return;
        if (_immolate && _left > 0 && !target->HasAura(_immolate, player->GetGUID()))
            if (Aura* immolate = player->AddAura(_immolate, target))
                immolate->SetDuration(_left);
        PyreHit(player, target, GetSpellInfo()->GetFirstRankSpell()->Id);
    }

    void Register() override
    {
        BeforeHit += BeforeSpellHitFn(spell_titan_rune_ashen_pyre::Before);
        OnHit += SpellHitFn(spell_titan_rune_ashen_pyre::Damage);
        AfterHit += SpellHitFn(spell_titan_rune_ashen_pyre::Hit);
    }

    uint32 _immolate = 0;
    int32 _left = 0;
};

// The Ashen Pyre's aura (93780): a critical Incinerate or Shadow Bolt on the Pyre adds a second Cinder (Dry Tinder).
class spell_titan_rune_ashen_pyre_crit : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_ashen_pyre_crit);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        SpellInfo const* spell = eventInfo.GetSpellInfo();
        Unit* target = eventInfo.GetActionTarget();
        if (!player || !spell || !target || !(eventInfo.GetHitMask() & PROC_HIT_CRITICAL)
            || !HasPyreMarker(player, MOD_DRY_TINDER))
            return false;
        uint32 first = spell->GetFirstRankSpell()->Id;
        if (first == SPELL_INCINERATE || first == SPELL_SHADOW_BOLT)
            AddCinders(player, target, TINDER_CINDERS - 1);
        return false;
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_ashen_pyre_crit::CheckProc);
    }
};

// The Thousand Whispers: Mind Blast and Shadow Word: Death unleash the Tide; Mind Sear's ticks (Whispers, Shadow Word:
// Pain on those without it; Searing Madness, Searing Whispers' half tick on its own target); Mind Flay's ticks.
class spell_titan_rune_thousand_whispers : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_thousand_whispers);

    void Damage()
    {
        Player* player = ReworkedHero(this);
        if (player && GetHitDamage() > 0 && IsMindSearTick(GetSpellInfo()->Id)
            && player->HasAura(SPELL_SEARING_MADNESS))
            SetHitDamage(int32(float(GetHitDamage()) * SEARING_MADNESS));
    }

    void Hit()
    {
        Player* player = ReworkedHero(this);
        Unit* target = GetHitUnit();
        if (!player || !target || target == player || !player->HasAura(SPELL_RUNE_THOUSAND_WHISPERS)
            || !player->IsValidAttackTarget(target))
            return;
        uint32 first = IsMindSearTick(GetSpellInfo()->Id) ? uint32(SPELL_MIND_SEAR_DAMAGE)
            : GetSpellInfo()->GetFirstRankSpell()->Id;
        switch (first)
        {
            case SPELL_MIND_BLAST:
                if (!GetSpell()->IsTriggered())
                    PsychicTide(player, target, false);
                break;
            case SPELL_SHADOW_WORD_DEATH:
                if (!GetSpell()->IsTriggered())
                    PsychicTide(player, target, true);
                break;
            case SPELL_MIND_SEAR_DAMAGE:
                AddWhispers(player, target, 1);
                if (!target->GetAuraOfRankedSpell(SPELL_SHADOW_WORD_PAIN, player->GetGUID()))
                    RenewOwn(player, target, SPELL_SHADOW_WORD_PAIN);
                if (!_tick)
                    _tick = float(GetHitDamage());
                break;
            case SPELL_MIND_FLAY_DAMAGE:
                AddWhispers(player, target, 1);
                break;
            default:
                break;
        }
    }

    // Searing Whispers: each Mind Sear tick, half of it on the channel's own target (it strikes only those about it),
    // and a Whisper there.
    void Cast()
    {
        Player* player = ReworkedHero(this);
        if (!player || !IsMindSearTick(GetSpellInfo()->Id)
            || !player->HasAura(SPELL_RUNE_THOUSAND_WHISPERS) || !HasWhisperMarker(player, MOD_SEARING_WHISPERS))
            return;
        Unit* center = ObjectAccessor::GetUnit(*player, player->GetGuidValue(UNIT_FIELD_CHANNEL_OBJECT));
        if (!Valid(player, center))
            return;
        float tick = _tick > 0.0f ? _tick : DirectDamage(player, center, GetSpellInfo()->Id);
        Strike(player, center, SPELL_SEARING_WHISPER, tick * SEARING_HALF);
        AddWhispers(player, center, 1);
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_thousand_whispers::Damage);
        AfterHit += SpellHitFn(spell_titan_rune_thousand_whispers::Hit);
        AfterCast += SpellCastFn(spell_titan_rune_thousand_whispers::Cast);
    }

    float _tick = 0.0f;
};

// The Silver Aegis: Power Word: Shield, Flash Heal, Binding Heal, Pain Suppression, Renew, Prayer of Mending's cast
// and heal, Greater Heal, Prayer of Healing (Prayer of Shielding: one Nova a cast, on everyone it heals) and Penance
// (Swift Penance). The Seraphic Form: Circle of Healing (Circle of Radiance's 20% more), Prayer of Mending's jumps
// (Mending Feathers) and Prayer of Healing (Prayer of Light).
class spell_titan_rune_holy_hit : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_holy_hit);

    void Heal()
    {
        Player* player = ReworkedHero(this);
        if (player && GetHitHeal() > 0 && GetSpellInfo()->GetFirstRankSpell()->Id == SPELL_CIRCLE_OF_HEALING
            && player->HasAura(SPELL_RUNE_SERAPHIC_FORM) && HasSeraphMarker(player, MOD_CIRCLE_OF_RADIANCE))
            SetHitHeal(int32(float(GetHitHeal()) * CIRCLE_OF_RADIANCE));
    }

    void Hit()
    {
        Player* player = ReworkedHero(this);
        Unit* target = GetHitUnit();
        if (!player || !target || !player->IsFriendlyTo(target))
            return;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (player->HasAura(SPELL_RUNE_SILVER_AEGIS))
        {
            if (first == SPELL_PRAYER_OF_HEALING && HasSilverMarker(player, MOD_PRAYER_OF_SHIELDING))
            {
                if (!_spent)
                {
                    _spent = true;
                    _nova = NovaWard(player, SpendVigils(player), PRAYER_OF_SHIELDING);
                }
                if (_nova > 0.0f)
                    NovaOn(player, target, _nova);
            }
            else if (!GetSpell()->IsTriggered() || first == SPELL_PRAYER_OF_MENDING_HEAL)
                SilverHit(player, target, first);
        }
        if (player->HasAura(SPELL_RUNE_SERAPHIC_FORM))
        {
            State& state = StateOf(player);
            if (first == SPELL_PRAYER_OF_MENDING_HEAL && HasSeraphMarker(player, MOD_MENDING_FEATHERS)
                && (++state.FeatherJumps == 2 || state.FeatherJumps == 4))
                GainRadiance(player, 1.0f);
            if (first == SPELL_PRAYER_OF_HEALING && HasSeraphMarker(player, MOD_PRAYER_OF_LIGHT) && !_spent)
            {
                _spent = true;
                SpendRadiance(player, target, PRAYER_OF_LIGHT);
            }
        }
    }

    // As cast: Prayer of Mending's jumps counted afresh; Penance's cooldown (Swift Penance).
    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || GetSpell()->IsTriggered())
            return;
        uint32 first = GetSpellInfo()->GetFirstRankSpell()->Id;
        if (first == SPELL_PRAYER_OF_MENDING)
        {
            StateOf(player).MendingJumps = 0;
            StateOf(player).FeatherJumps = 0;
        }
        if (first == SPELL_PENANCE && player->HasAura(SPELL_RUNE_SILVER_AEGIS)
            && HasSilverMarker(player, MOD_SWIFT_PENANCE))
            CutCooldownSoon(player, SPELL_PENANCE, SWIFT_PENANCE_SOONER_MS);
    }

    void Register() override
    {
        OnHit += SpellHitFn(spell_titan_rune_holy_hit::Heal);
        AfterHit += SpellHitFn(spell_titan_rune_holy_hit::Hit);
        AfterCast += SpellCastFn(spell_titan_rune_holy_hit::Cast);
    }

    bool _spent = false;
    float _nova = 0.0f;
};

// The Hero's Power Word: Shields and Silver Wards (93826) absorbing: a Vigil as each breaks (Steadfast Vigil: at half
// too).
class spell_titan_rune_shield_break : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_shield_break);

    void Absorbed(AuraEffect* aurEff, DamageInfo& /*dmgInfo*/, uint32& absorbAmount)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (!player || !player->HasAura(SPELL_RUNE_SILVER_AEGIS))
            return;
        _size = std::max(_size, float(aurEff->GetAmount()));
        ShieldAbsorbed(player, GetTarget(), GetId(), aurEff->GetAmount() - int32(absorbAmount), _size, _half);
    }

    void Register() override
    {
        AfterEffectAbsorb += AuraEffectAbsorbFn(spell_titan_rune_shield_break::Absorbed, EFFECT_0);
    }

    float _size = 0.0f;
    bool _half = false;
};

// Penance's heal channel ending, a bolt landed: the Silver Nova on its ally (Twin Penance's extra bolts no more).
class spell_titan_rune_penance_channel : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_penance_channel);

    void Done(AuraEffect const* aurEff, AuraEffectHandleModes /*mode*/)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (player && aurEff->GetTickNumber() > 0 && player->HasAura(SPELL_RUNE_SILVER_AEGIS))
            SilverNova(player, GetTarget());
    }

    void Register() override
    {
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_penance_channel::Done, EFFECT_1,
            SPELL_AURA_PERIODIC_TRIGGER_SPELL, AURA_EFFECT_HANDLE_REAL);
    }
};

// The Seraphic Form's aura (93930): each critical heal of the Hero's (a tick too) lights the wings (SeraphHealCrit).
class spell_titan_rune_seraphic_form : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_seraphic_form);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        HealInfo* heal = eventInfo.GetHealInfo();
        SpellInfo const* spell = eventInfo.GetSpellInfo();
        Unit* ally = eventInfo.GetActionTarget();
        if (!player || !heal || !spell || !ally || !heal->GetHeal() || !(eventInfo.GetHitMask() & PROC_HIT_CRITICAL))
            return false;
        SeraphHealCrit(player, ally, spell, float(heal->GetHeal()),
            (eventInfo.GetTypeMask() & PROC_FLAG_DONE_PERIODIC) != 0);
        return false;
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_seraphic_form::CheckProc);
    }
};

// Seraphic Flare (Guardian Spirit's place: a Radiance at least) and the form's look (Tree of Life's place: the wings,
// the Tree of Life's, none, in turn).
class spell_titan_rune_seraphic_ability : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_seraphic_ability);

    SpellCastResult Check()
    {
        Player* player = GetCaster()->ToPlayer();
        if (GetSpellInfo()->Id == SPELL_SERAPHIC_FLARE && (!player || StateOf(player).Radiance < 1.0f))
            return SPELL_FAILED_CASTER_AURASTATE;
        return SPELL_CAST_OK;
    }

    void Cast(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !player->HasAura(SPELL_RUNE_SERAPHIC_FORM))
            return;
        if (GetSpellInfo()->Id == SPELL_SERAPHIC_LOOK)
        {
            uint8& look = StateOf(player).SeraphLook;
            look = (look + 1) % 3;
            TeachSeraph(player, true);
            return;
        }
        Unit* target = GetHitUnit() ? GetHitUnit() : player;
        if (player->IsFriendlyTo(target))
            SpendRadiance(player, target, 1.0f);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_rune_seraphic_ability::Check);
        OnEffectHitTarget += SpellEffectFn(spell_titan_rune_seraphic_ability::Cast, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// The Tree of Life's look (93958): the form's model while it is worn, no shapeshift.
class spell_titan_rune_seraph_tree : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_seraph_tree);

    void On(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        GetTarget()->SetDisplayId(TREE_OF_LIFE_DISPLAY);
    }

    void Off(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        GetTarget()->RestoreDisplayId();
    }

    void Register() override
    {
        AfterEffectApply += AuraEffectApplyFn(spell_titan_rune_seraph_tree::On, EFFECT_0, SPELL_AURA_DUMMY,
            AURA_EFFECT_HANDLE_REAL);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_seraph_tree::Off, EFFECT_0, SPELL_AURA_DUMMY,
            AURA_EFFECT_HANDLE_REAL);
    }
};

// Ancestral Awakening (the Shaman talent, every rank): while the Seraphic Form is worn, Guardian's Blessing takes its
// place (one proc a crit, never two).
class spell_titan_rune_ancestral_awakening : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_ancestral_awakening);

    bool CheckProc(ProcEventInfo& /*eventInfo*/)
    {
        return !GetTarget()->HasAura(SPELL_RUNE_SERAPHIC_FORM);
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_ancestral_awakening::CheckProc);
    }
};

// The Sworn Aegis's aura (93750): what the Hero takes from enemies builds the Burden (BurdenTaken), absorbed or not.
class spell_titan_rune_sworn_aegis : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_sworn_aegis);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        Player* player = GetTarget()->ToPlayer();
        DamageInfo* damage = eventInfo.GetDamageInfo();
        Unit* attacker = eventInfo.GetActor();
        if (!player || !damage || !attacker || attacker == player || player->IsFriendlyTo(attacker))
            return false;
        float taken = float(damage->GetDamage() + damage->GetAbsorb());
        if (taken > 0.0f)
            BurdenTaken(player, attacker, taken, (eventInfo.GetHitMask() & PROC_HIT_BLOCK) != 0);
        return false;
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_rune_sworn_aegis::CheckProc);
    }
};

// The Oath (93769) and Hand of Sacrifice (every rank): what moves onto the Sworn Aegis's Hero becomes Burden.
class spell_titan_rune_sworn_oath : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_sworn_oath);

    void Split(AuraEffect* /*aurEff*/, DamageInfo& /*dmgInfo*/, uint32& splitAmount)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (!player || !player->HasAura(SPELL_RUNE_SWORN_AEGIS))
        {
            if (GetId() == SPELL_OATH)
                splitAmount = 0;
            return;
        }
        OathSplitting(player, GetTarget(), GetId(), splitAmount);
    }

    void Register() override
    {
        OnEffectSplit += AuraEffectSplitFn(spell_titan_rune_sworn_oath::Split, EFFECT_0);
    }
};

// The Aegis Ward (93767): the Hero's own used up, Unbroken Vow's heal.
class spell_titan_rune_aegis_ward : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_aegis_ward);

    void Absorbed(AuraEffect* aurEff, DamageInfo& /*dmgInfo*/, uint32& absorbAmount)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (player && GetTarget() == player && aurEff->GetAmount() <= int32(absorbAmount)
            && HasSwornMarker(player, MOD_UNBROKEN_VOW))
            Mend(player, player, SPELL_UNBROKEN_VOW, PctOfHealth(player, VOW_PCT));
    }

    void Register() override
    {
        AfterEffectAbsorb += AuraEffectAbsorbFn(spell_titan_rune_aegis_ward::Absorbed, EFFECT_0);
    }
};

// Avenger's Shield with the Sworn Aegis: the Burden as it leaves the hand (thrown), 10% of it as Holy damage to each
// enemy it hits (Avenger's Return: 60% more, and 2 more enemies about its target struck so), the wards as it returns.
class spell_titan_rune_avengers_shield : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_avengers_shield);

    void Thrown()
    {
        if (Player* player = GetCaster()->ToPlayer(); player && player->HasAura(SPELL_RUNE_SWORN_AEGIS))
            _burden = StateOf(player).Burden;
    }

    float StrikeShare(Player* player)
    {
        return _burden * AEGIS_STRIKE_SHARE * (HasSwornMarker(player, MOD_AVENGERS_RETURN) ? RETURN_STRIKE : 1.0f);
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        Unit* target = GetHitUnit();
        if (!player || !target || _burden < 1.0f || !player->IsValidAttackTarget(target))
            return;
        Strike(player, target, SPELL_AEGIS_STRIKE, StrikeShare(player));
    }

    void Returned()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !player->HasAura(SPELL_RUNE_SWORN_AEGIS))
            return;
        if (HasSwornMarker(player, MOD_AVENGERS_RETURN) && _burden >= 1.0f)
            if (Unit* primary = GetExplTargetUnit(); Valid(player, primary))
            {
                std::vector<Unit*> about = EnemiesAround(player, primary, AVENGERS_RETURN_RANGE);
                std::size_t chained = std::min<std::size_t>(about.size(),
                    GetSpellInfo()->Effects[EFFECT_0].ChainTarget);
                for (std::size_t i = chained; i < about.size() && i < chained + RETURN_MORE; ++i)
                    Strike(player, about[i], SPELL_AEGIS_STRIKE, StrikeShare(player)
                        + DirectDamage(player, about[i], GetSpellInfo()->Id));
            }
        AegisReturn(player, _burden);
    }

    void Register() override
    {
        BeforeCast += SpellCastFn(spell_titan_rune_avengers_shield::Thrown);
        AfterHit += SpellHitFn(spell_titan_rune_avengers_shield::Hit);
        AfterCast += SpellCastFn(spell_titan_rune_avengers_shield::Returned);
    }

    float _burden = 0.0f;
};

// The Sworn Aegis's other abilities, as cast (SwornAbility).
class spell_titan_rune_sworn_ability : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_sworn_ability);

    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && !GetSpell()->IsTriggered() && player->HasAura(SPELL_RUNE_SWORN_AEGIS))
            SwornAbility(player, GetExplTargetUnit(), GetSpellInfo()->GetFirstRankSpell()->Id);
    }

    void Register() override
    {
        AfterCast += SpellCastFn(spell_titan_rune_sworn_ability::Cast);
    }
};

// The Soul Reliquary: the Demon Hunter's spells, as cast (the spenders, the cooldowns) and on each enemy they hit
// (the shatters).
class spell_titan_rune_soul_reliquary : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_soul_reliquary);

    // Immolation Aura's first pulse goes out with its cast.
    void Before()
    {
        if (Player* player = GetCaster()->ToPlayer(); player && GetSpellInfo()->Id == SPELL_IMMOLATION_AURA)
        {
            StateOf(player).PulseKind = 1;
            StateOf(player).PulseAt = Now();
        }
    }

    void Cast()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && player->HasAura(SPELL_RUNE_SOUL_RELIQUARY))
            ReliquaryCast(player, GetSpellInfo()->Id);
    }

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        if (player && GetHitUnit() && player->HasAura(SPELL_RUNE_SOUL_RELIQUARY))
            ReliquaryHit(player, GetHitUnit(), GetSpellInfo()->Id);
    }

    void Register() override
    {
        BeforeCast += SpellCastFn(spell_titan_rune_soul_reliquary::Before);
        AfterCast += SpellCastFn(spell_titan_rune_soul_reliquary::Cast);
        AfterHit += SpellHitFn(spell_titan_rune_soul_reliquary::Hit);
    }
};

// Immolation Aura's pulses (90119): its last shatters (with the first, at its cast), Searing Harvest's middle one.
class spell_titan_rune_immolation_pulses : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_immolation_pulses);

    void Pulse(AuraEffect const* aurEff)
    {
        Player* player = GetTarget()->ToPlayer();
        if (!player || !player->HasAura(SPELL_RUNE_SOUL_RELIQUARY))
            return;
        State& state = StateOf(player);
        uint32 tick = aurEff->GetTickNumber(), total = std::max<uint32>(1, aurEff->GetTotalTicks());
        state.PulseKind = tick >= total ? 1
            : HasReliquaryMarker(player, MOD_SEARING_HARVEST) && tick == (total + 1) / 2 ? 2 : 0;
        state.PulseAt = Now();
    }

    void Register() override
    {
        OnEffectPeriodic += AuraEffectPeriodicFn(spell_titan_rune_immolation_pulses::Pulse, EFFECT_0,
            SPELL_AURA_PERIODIC_TRIGGER_SPELL);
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

// Evocation (Arcane Mind's Evocative Mind as it begins; Astral Horizon's Evoked Remnant as it completes).
class spell_titan_rune_evocation : public AuraScript
{
    PrepareAuraScript(spell_titan_rune_evocation);

    void Begun(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        if (Player* player = GetTarget()->ToPlayer(); player && player->HasAura(SPELL_RUNE_ARCANE_MIND))
            MindEvocation(player);
    }

    void Done(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Player* player = GetTarget()->ToPlayer();
        if (player && GetTargetApplication()->GetRemoveMode() == AURA_REMOVE_BY_EXPIRE
            && player->HasAura(SPELL_RUNE_ASTRAL_HORIZON))
            HorizonEvocation(player);
    }

    void Register() override
    {
        AfterEffectApply += AuraEffectApplyFn(spell_titan_rune_evocation::Begun, EFFECT_0, SPELL_AURA_ANY,
            AURA_EFFECT_HANDLE_REAL);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_rune_evocation::Done, EFFECT_0, SPELL_AURA_ANY,
            AURA_EFFECT_HANDLE_REAL);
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

// Maul (every rank) with Ursoc's Champion: the blow in Ursoc's Guard; in Bear Form, Barkskin 3 sec sooner.
class spell_titan_rune_maul : public SpellScript
{
    PrepareSpellScript(spell_titan_rune_maul);

    void Hit()
    {
        Player* player = GetCaster()->ToPlayer();
        if (!player || !player->HasAura(SPELL_RUNE_URSOCS_CHAMPION))
            return;
        MaulRelease(player);
        if (InBearForm(player))
            player->ModifySpellCooldown(SPELL_BARKSKIN, -MAUL_SOONER_MS);
    }

    void Register() override
    {
        AfterHit += SpellHitFn(spell_titan_rune_maul::Hit);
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

// Swipe (Cat): the shocks' empowered Swipe; Ember's Wrath's Cinder Swipe (the wound spreads).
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
        else if (player->HasAura(SPELL_FROSTBITTEN))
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

// The Wild Hunt's Spectral Beast (910123): the Hero's pet's look, ghostly, no threat; for 10 sec (Kill Command's)
// or 4 (Bestial Wrath's) it chases its prey and bites every 1.5 sec for 60% of the pet's swing (Alpha Predator 30%
// more; Pack Ravager: 2 more enemies within 5 yards at half; Ghostfang: a refreshing bleed of a quarter of a bite a
// second).
// Its prey dead, it goes (Blood Scent: on to the Hero's target, else the nearest enemy); Hunter's Command: it turns
// to the Hero's target. Its natural end: Final Pounce (a bite at 200%), Frenzied Farewell (4 quick bites at 60%)
// or Parting Howl (the Hero's pet 30% stronger for 6 sec).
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
        float swing = (pet->GetFloatValue(UNIT_FIELD_MINDAMAGE) + pet->GetFloatValue(UNIT_FIELD_MAXDAMAGE)) / 2.0f
            * pet->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, SPELL_SCHOOL_MASK_NORMAL);
        _bite = std::max(swing, 2.0f * owner->GetLevel()) * BITE_SHARE;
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

    void SetGUID(ObjectGuid const& guid, int32 /*id*/) override
    {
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

    Unit* Prey(Player* hero)
    {
        auto fits = [&](Unit* unit) { return Valid(hero, unit) && me->IsWithinDistInMap(unit, BEAST_RANGE); };
        if (HasHuntMarker(hero, MOD_HUNTERS_COMMAND))
            if (Unit* chosen = hero->GetSelectedUnit(); fits(chosen))
            {
                _prey = chosen->GetGUID();
                return chosen;
            }
        if (Unit* prey = _prey ? ObjectAccessor::GetUnit(*me, _prey) : nullptr; fits(prey))
            return prey;
        if (!HasHuntMarker(hero, MOD_BLOOD_SCENT))
            return nullptr;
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

    void Bite(Player* hero, Unit* prey, float share, uint32 spellId = SPELL_SPECTRAL_BITE)
    {
        bool marked = prey->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, hero->GetGUID()) != nullptr;
        float amount = _bite * share * (HasHuntMarker(hero, MOD_ALPHA_PREDATOR) ? ALPHA_PREDATOR : 1.0f)
            * (HasHuntMarker(hero, MOD_FIXED_PREY) ? FIXED_PREY : 1.0f) * (marked ? HUNT_MARK : 1.0f)
            * HuntCharge(hero, prey);
        me->SetFacingToObject(prey);
        me->HandleEmoteCommand(EMOTE_ONESHOT_ATTACK1H);
        Smite(prey, spellId, amount);
        if (float nature = HuntStormCharge(hero); nature > 0.0f)
            Smite(prey, SPELL_STORM_HUNT, nature);
        if (HasHuntMarker(hero, MOD_FROSTFANG) && prey->HasAura(SPELL_FROST_FEVER, hero->GetGUID()))
            Smite(prey, SPELL_FROSTFANG, hero->GetTotalAttackPowerValue(RANGED_ATTACK) * FROSTFANG_RAP
                * SchoolBonus(hero, SPELL_SCHOOL_MASK_FROST));
        if (marked && HasHuntMarker(hero, MOD_MARKED_ALPHA))
            for (Unit* enemy : EnemiesAround(hero, prey, RAVAGER_RADIUS))
                if (enemy != prey)
                {
                    Smite(enemy, SPELL_SPECTRAL_BITE, amount * MARKED_ALPHA_SHARE);
                    break;
                }
        if (HasHuntMarker(hero, MOD_PACK_RAVAGER))
        {
            int32 cleave = std::max<int32>(1, int32(amount * RAVAGER_SHARE));
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(hero, prey, RAVAGER_RADIUS))
                if (enemy != prey && count++ < RAVAGER_TARGETS)
                    me->CastCustomSpell(enemy, SPELL_SPECTRAL_BITE, &cleave, nullptr, nullptr, true);
        }
        if (HasHuntMarker(hero, MOD_GHOSTFANG))
        {
            int32 tick = std::max<int32>(1, int32(amount * GHOSTFANG_SHARE));
            Lasting(hero, prey, SPELL_GHOSTFANG, GHOSTFANG_MS, &tick);
        }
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
            if (Pet* pet = hero->GetPet(); pet && pet->IsAlive())
            {
                pet->RemoveAurasDueToSpell(SPELL_PARTING_HOWL);
                pet->CastSpell(pet, SPELL_PARTING_HOWL, true);
            }
            return;
        }
        Unit* prey = Prey(hero);
        if (HasHuntMarker(hero, MOD_MARKED_FINALE))
        {
            Unit* marked = prey && prey->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, hero->GetGUID()) ? prey
                : hero->GetSelectedUnit();
            if (!Valid(hero, marked) || !marked->GetAuraOfRankedSpell(SPELL_HUNTERS_MARK, hero->GetGUID())
                || !me->IsWithinDistInMap(marked, BEAST_RANGE))
                return;
            float pounce = hero->GetTotalAttackPowerValue(RANGED_ATTACK) * MARKED_FINALE_RAP
                * SchoolBonus(hero, SPELL_SCHOOL_MASK_NORMAL);
            me->SetFacingToObject(marked);
            Smite(marked, SPELL_FINAL_POUNCE, pounce);
            std::size_t count = 0;
            for (Unit* enemy : EnemiesAround(hero, marked, RAVAGER_RADIUS))
                if (enemy != marked && count++ < RAVAGER_TARGETS)
                    Smite(enemy, SPELL_SPECTRAL_BITE, pounce * MARKED_FINALE_SHARE);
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
                Smite(prey, SPELL_SPECTRAL_BITE, hero->GetTotalAttackPowerValue(RANGED_ATTACK) * COMPANION_RAP
                    * SchoolBonus(hero, SPELL_SCHOOL_MASK_NORMAL));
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

    ObjectGuid _owner, _prey, _chasing;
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
    RegisterSpellScript(spell_titan_rune_lightning_shield_damage);
    RegisterSpellScript(spell_titan_rune_thunder_clap);
    RegisterSpellScript(spell_titan_rune_shield_slam);
    RegisterSpellScript(spell_titan_rune_chain_heal);
    RegisterSpellScript(spell_titan_rune_earth_shield_heal);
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
    RegisterSpellScript(spell_titan_rune_stormstrike_hit);
    RegisterSpellScript(spell_titan_rune_thunderbomb);
    RegisterSpellScript(spell_titan_rune_scarlet_ability);
    RegisterSpellScript(spell_titan_rune_reversion_hot);
    RegisterSpellScript(spell_titan_rune_magma_breaker);
    RegisterSpellScript(spell_titan_rune_ball_lightning);
    RegisterSpellScript(spell_titan_rune_storm_lance);
    RegisterSpellScript(spell_titan_rune_lifebloom_bloom);
    RegisterSpellScript(spell_titan_rune_iron_bulwark);
    RegisterSpellScript(spell_titan_rune_ashen_pyre);
    RegisterSpellScript(spell_titan_rune_ashen_pyre_crit);
    RegisterSpellScript(spell_titan_rune_thousand_whispers);
    RegisterSpellScript(spell_titan_rune_holy_hit);
    RegisterSpellScript(spell_titan_rune_shield_break);
    RegisterSpellScript(spell_titan_rune_penance_channel);
    RegisterSpellScript(spell_titan_rune_seraphic_form);
    RegisterSpellScript(spell_titan_rune_seraphic_ability);
    RegisterSpellScript(spell_titan_rune_seraph_tree);
    RegisterSpellScript(spell_titan_rune_ancestral_awakening);
    RegisterSpellScript(spell_titan_rune_sworn_aegis);
    RegisterSpellScript(spell_titan_rune_sworn_oath);
    RegisterSpellScript(spell_titan_rune_aegis_ward);
    RegisterSpellScript(spell_titan_rune_avengers_shield);
    RegisterSpellScript(spell_titan_rune_sworn_ability);
    RegisterSpellScript(spell_titan_rune_soul_reliquary);
    RegisterSpellScript(spell_titan_rune_immolation_pulses);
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
    RegisterSpellScript(spell_titan_rune_evocation);
    RegisterSpellScript(spell_titan_rune_barkskin);
    RegisterSpellScript(spell_titan_rune_maul);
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
