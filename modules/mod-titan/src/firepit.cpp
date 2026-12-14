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

#include "firepit.h"
#include "onyxia_raid.h"
#include "combat_log.h"
#include "firepit_achievements.h"
#include "firepit_gear.h"
#include "fireforged.h"
#include "fireforged_effects.h"
#include "firepit_roster.h"
#include "wildcard.h"
#include "emberspark.h"
#include "Chat.h"
#include "CommandScript.h"
#include "Creature.h"
#include "DBCStores.h"
#include "ItemEnchantmentMgr.h"
#include "DatabaseEnv.h"
#include "GameObject.h"
#include "GameObjectScript.h"
#include "GameTime.h"
#include "Group.h"
#include "InstanceSaveMgr.h"
#include "InstanceScript.h"
#include "Item.h"
#include "Mail.h"
#include "Map.h"
#include "MapMgr.h"
#include "ObjectAccessor.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "Containers.h"
#include "Random.h"
#include "Tokenize.h"
#include "AllSpellScript.h"
#include "ScriptMgr.h"
#include "ScriptedGossip.h"
#include "SpellAuraEffects.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "SpellScript.h"
#include "SpellScriptLoader.h"
#include "TemporarySummon.h"
#include "WorldPacket.h"
#include <random>
#include "WorldSession.h"
#include <algorithm>
#include <functional>
#include <array>
#include <cmath>
#include <map>
#include <memory>
#include <mutex>
#include <unordered_map>
#include <unordered_set>
#include <vector>

// The Firepit: an endless wave arena in a private instance of its own map (760: Trial of the Champion's arena, its
// terrain copied, under a molten sky: titan_firepit.sql, the client patch), solo or for a group of up to 10
// (src/firepit.cpp, docs in README.md).
// - The Firepit Keeper (beside Silas Darkmoon in Stormwind and Orgrimmar) sends the Hero, or the leader's group, into
//   a fresh instance of map 760 (InstanceOverride: the core sends them there, and lets 10 in). Its instance script is
//   the Firepit's own: the map has no creatures of its own (any that load are sent away), and it runs the waves.
// - Waves every 75 sec, or 10 sec after the last enemy dies. Wave n has min(12, 3 + n/5) enemies, plus one for every
//   two Heroes past the first (20 at most), from the Depths' roster (a new kind every wave or two); every 5th wave is
//   one boss alone, the waves waiting while it lives (20 sec after it falls). Survivors stay. At the cap (8 alive, 4
//   more a Hero) the rest wait as reinforcements, and Pressure builds: 5% more enemy damage every 30 sec full, 20% at
//   most, cleared by 10 sec under it.
// - Creatures are at the group's level (dungeon_scaling.cpp); their health H(n) = 0.70 + 0.05 (n-1) + 0.0008 (n-1)^2
//   of a dungeon's, 55% more for each player past the first; the waves leave their damage as it is.
// - Alone in a run, damage on the Hero by their role (RoleDamageTaken: every hit and mechanic of the run, their pet's
//   too): a Healer takes all of it, a Tank 75%, Melee, Ranged or no role 25%. Their health is unchanged. A group
//   takes it all, whatever the role.
// - Nothing restores the Heroes between waves: what a wave took stays taken (a boss wave's clear raises the fallen).
// - Three Heroes or more: the enemies turn on the whole party (PartyTactics), not only whoever holds them: bleeds,
//   burns, Mortal Wounds, curses, Ground Slams and Flame Waves.
// - The dead stay down (no release: they stay where they fell); a battle resurrection brings them back. The last
//   death ends the run: everyone is brought back at full, each Hero who survived a spoils wave gets a chest of their
//   own (a piece of gear at their level every 15 waves, every 10 in the Depths; epic from wave 45), the results go
//   to the Emberforge_Firepit addon, and the best wave is recorded for its group size: solo, duo, trio, group
//   (titan_firepit_records).
namespace
{
    constexpr uint32 MAP_FIREPIT = 760;                 // Trial of the Champion's arena under its own sky
                                                        // (titan_firepit.sql, the client patch's Map.dbc)
    constexpr uint32 MAP_DEPTHS = 761;                  // the Firepit Depths: Trial of the Crusader's lower ring
                                                        // (the run past wave 105: Tier 2)
    constexpr uint32 DESCENT_WAVE = 105;                // its clear sends the run down into the Depths
    constexpr uint32 FINAL_WAVE = 210;                  // its clear ends the run: Tier 2 conquered
    constexpr uint32 SPELL_BLAZING_WINGS = 94703;   // the Blazing Champion's Wings: clearing wave 105 teaches them
    constexpr uint32 SPELL_FROZEN_WINGS = 94735;    // the Wings of the Frozen Monstrosity: Marrowgar's kill

    bool IsFirepitMap(uint32 mapId) { return mapId == MAP_FIREPIT || mapId == MAP_DEPTHS; }
    constexpr uint32 MOST_PLAYERS = 10;
    constexpr uint32 NPC_KEEPER = 910140;
    constexpr uint32 GO_SPOILS = 910140;
    constexpr uint32 ENEMY_FACTION = 14;                // hostile to everyone
    constexpr char const* PREFIX = "EFFP";

    Position const FIREPIT_CENTER = { 746.5f, 618.5f, 411.2f, 4.71f };
    // The Depths' ring (Trial of the Crusader's lower level, where Anub'arak is fought): its middle from the circle
    // through his four burrows (boss_anubarak_trial.cpp), the floor some 58 yards out to them.
    Position const DEPTHS_CENTER = { 738.0f, 140.0f, 142.2f, 3.14f };
    Position const GATES[] = {                          // dressed with lava pillars (no enemy comes through them:
        { 746.67f, 684.08f, 412.5f, 4.65f },           // the tunnels behind are not all walkable)
        { 805.23f, 618.04f, 412.39f, 3.146f },
    };
    // The enemies come in on the arena's floor, around its edge (the floor is 54 yards out all round; the stands above
    // it). An enemy off the floor (farther out, or up in the stands) is put back in.
    constexpr float FIREPIT_SPAWN_MIN = 38.0f, FIREPIT_SPAWN_MAX = 46.0f;
    constexpr float FIREPIT_RADIUS = 52.0f;
    constexpr float DEPTHS_SPAWN_MIN = 34.0f, DEPTHS_SPAWN_MAX = 42.0f;
    constexpr float DEPTHS_RADIUS = 48.0f;
    constexpr float ARENA_HEIGHT = 8.0f;                // above the centre's floor: off it
    constexpr float ARRIVAL_RADIUS = 9.0f;              // the Heroes come in around the pit, not in it

    // The arena dressed for the Firepit (titan_firepit.sql: game objects of the client's own fire): the pit in the
    // middle, braziers along the wall, embers rising, lava pillars at the gates. The Depths burn blue: a Vrykul
    // blue brazier for each one, a blue campfire for the pit (DepthsDecor).
    enum Decor : uint32
    {
        GO_DARK_IRON_BRAZIER = 910141,
        GO_BLUE_BRAZIER = 910142,
        GO_FIRE_PIT = 910143,
        GO_BLUE_FIRE_PIT = 910145,
        GO_LAVA_PILLAR = 910144,
        GO_EMBERS = 910146,
    };
    // The area decals (client-patch build_firepit_decals.py): each shape's outline (a faint fill, a bright rim)
    // and its timer (GO_TIMER_FIRST: the fill that grows to the edge as the blow comes), a yard of radius (a line's
    // piece: a yard either side of its axis, 2 yards long), scaled to the area; in six colours, 16 objects a colour
    // (its 8 outlines, then 8 old timers no longer laid). Danger (red): get out. Safe (light blue): stand here, or
    // frozen, slowing ground. Arcane (light blue): magic, something special. The roster's control, never cast at a
    // Hero but laid on the floor (ControlCast): Stun yellow, Interrupt purple, Silence blue.
    enum Decal : uint8
    {
        DECAL_CIRCLE, DECAL_RING, DECAL_CONE90, DECAL_CONE180, DECAL_CONE180_LARGE, DECAL_CONE120_LARGE,
        DECAL_LINE_MID, DECAL_LINE_CAP,
        DECAL_CONE60_LARGE,                             // toxic only: Heigan's sections (a sixth of the arena)
    };
    // Toxic (green): Heigan the Unclean's plague (wave 130), objects of its own (GO_TOXIC_FIRST).
    enum DecalColour : uint8
    {
        DECAL_DANGER, DECAL_SAFE, DECAL_STUN, DECAL_INTERRUPT, DECAL_ARCANE, DECAL_SILENCE, DECAL_TOXIC,
    };
    // The roster's stuns, silences and interrupts at Heroes (their own spells, any creature in a run): never cast,
    // a floor zone in their colour instead (ControlCast), landing CONTROL_MS later on every Hero still in it. Its
    // reach: the spell's own (CONTROL_LEAST to CONTROL_MOST), a single target's CONTROL_LEAST around them. One a
    // caster every CONTROL_EVERY_MS (the casts between are lost). A stun 1 to 3 sec (the spell's), a silence 2 to
    // 4, an interrupt the spell cast stopped and its school locked CONTROL_LOCK_MS.
    enum Control : uint8
    {
        CONTROL_NONE, CONTROL_STUN, CONTROL_SILENCE, CONTROL_INTERRUPT,
    };
    constexpr uint32 CONTROL_MS = 2000, CONTROL_EVERY_MS = 6000, CONTROL_LOCK_MS = 3000;
    constexpr float CONTROL_LEAST = 4.0f, CONTROL_MOST = 12.0f;
    constexpr uint32 SPELL_ZONE_STUN = 56, SPELL_ZONE_SILENCE = 15487;     // Stun, Silence: the zones' own
    bool landingControl = false;                        // a zone's control going on: not stripped (OnAuraApply)

    // The control a spell puts on its enemies, if any (a stun before a silence before an interrupt).
    uint8 ControlOf(SpellInfo const* spell)
    {
        uint8 found = CONTROL_NONE;
        for (SpellEffectInfo const& effect : spell->Effects)
        {
            if (!effect.IsEffect() || (effect.TargetA.GetTarget() == TARGET_UNIT_CASTER && !effect.HasRadius()))
                continue;
            if (effect.IsAura(SPELL_AURA_MOD_STUN))
                return CONTROL_STUN;
            if (effect.IsAura(SPELL_AURA_MOD_SILENCE) || effect.IsAura(SPELL_AURA_MOD_PACIFY_SILENCE))
                found = CONTROL_SILENCE;
            else if (effect.Effect == SPELL_EFFECT_INTERRUPT_CAST && found == CONTROL_NONE)
                found = CONTROL_INTERRUPT;
        }
        return found;
    }

    // The widest reach of a spell's control effects (0: a single target).
    float ControlReach(SpellInfo const* spell, Unit* caster)
    {
        float reach = 0.0f;
        for (SpellEffectInfo const& effect : spell->Effects)
            if (effect.IsEffect() && effect.HasRadius())
                reach = std::max(reach, effect.CalcRadius(caster));
        return reach;
    }
    constexpr uint32 GO_DECAL_FIRST = 910160, DECALS_A_COLOUR = 16;
    // Their textured overlays, laid over the fill in the colour's glow: runic (a sigil), cracked (molten cracks),
    // hazard (warning stripes), swirl (a smoky spiral); 48 objects a style (8 a colour) from GO_STYLE_FIRST.
    enum DecalStyle : int8
    {
        STYLE_AUTO = -1,                                // chosen from what the blast is (StyleOf)
        STYLE_PLAIN, STYLE_RUNIC, STYLE_CRACKED, STYLE_HAZARD, STYLE_SWIRL,
    };
    constexpr uint32 GO_STYLE_FIRST = 910256, STYLE_OBJECTS = 48, DECAL_SHAPES = 8;
    // The long lines (LayLine): each one model (client-patch patch_runes FIREPIT_LINES), red, 33 lengths from 6 to 70
    // yards of a 1 yard half-width by 2 (the nearest picked, scaled to the line's half-width): outlines from
    // GO_LINE_FIRST, their styles (33 a style) from GO_LINE_STYLE_FIRST, their timers (33 a wind-up) from
    // GO_LINE_TIMER_FIRST; each lies from its start along its facing.
    constexpr uint32 GO_LINE_FIRST = 911000, GO_LINE_STYLE_FIRST = 911050, GO_LINE_TIMER_FIRST = 911200;
    constexpr uint32 LINE_LENGTHS = 33;
    constexpr float LINE_SHORTEST = 6.0f, LINE_STEP = 2.0f;
    constexpr float DECAL_LARGE = 15.0f;                // beyond: the large cuts' thinner rims
    constexpr float DECAL_LIFT = 0.15f;                 // yards above the floor (the models lie at their origin)
    constexpr uint32 TIMER_EVERY_MS = 100;
    // The timers (the fill that grows to the edge as the blow comes): each grows smoothly in its own model, over one
    // of these wind-ups (48 objects each, 8 a colour, from GO_TIMER_FIRST); a blast's is the longest that fits its
    // warning, laid (once, at its full size) when that much of the warning is left.
    constexpr uint32 GO_TIMER_FIRST = 910450, TIMER_OBJECTS = 48;
    constexpr std::array<uint32, 11> TIMER_WIND_UPS_MS = { 1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000,
        10000, 12000 };
    // Toxic's objects (client-patch patch_runes FIREPIT_TOXIC, titan_firepit_heigan.sql), past the six colours' (their
    // ids run on without room for a seventh): 9 shapes (the 8, then DECAL_CONE60_LARGE), outlines from GO_TOXIC_FIRST,
    // each style's 9 from GO_TOXIC_STYLE_FIRST, each wind-up's 9 timers from GO_TOXIC_TIMER_FIRST. A toxic timer's
    // TimerSpot entry: its shape with TIMER_TOXIC.
    constexpr uint32 GO_TOXIC_FIRST = 911600, GO_TOXIC_STYLE_FIRST = 911609, GO_TOXIC_TIMER_FIRST = 911645;
    constexpr uint32 TOXIC_SHAPES = 9, TIMER_TOXIC = 0x100;

    // A decal's outline object.
    uint32 OutlineEntry(uint8 colour, uint8 decal)
    {
        return colour == DECAL_TOXIC ? GO_TOXIC_FIRST + decal : GO_DECAL_FIRST + colour * DECALS_A_COLOUR + decal;
    }

    // A decal's texture object (style past STYLE_PLAIN).
    uint32 StyleEntry(int8 style, uint8 colour, uint8 decal)
    {
        if (colour == DECAL_TOXIC)
            return GO_TOXIC_STYLE_FIRST + uint32(style - 1) * TOXIC_SHAPES + decal;
        return GO_STYLE_FIRST + uint32(style - 1) * STYLE_OBJECTS + colour * DECAL_SHAPES + decal;
    }

    // A decal's timer among its wind-up's objects (LayTimers).
    uint32 TimerEntry(uint32 spot, uint8 windUp)
    {
        if (spot & TIMER_TOXIC)
            return GO_TOXIC_TIMER_FIRST + uint32(windUp) * TOXIC_SHAPES + (spot & ~TIMER_TOXIC);
        return GO_TIMER_FIRST + uint32(windUp) * TIMER_OBJECTS + spot;
    }
    struct Ring
    {
        uint32 entry;
        float radius;
        uint32 count;
        float turn;                                     // the first one's angle (radians)
    };
    // Nothing tall or bright in the fighting space (the bonfires, the ring of flame and the rift walled the view off):
    // the pit low in the middle, the rest along the wall.
    Ring const DECOR_RINGS[] = {
        { GO_FIRE_PIT, 0.0f, 1, 0.0f },
        { GO_EMBERS, 50.0f, 4, 0.785f },
        { GO_DARK_IRON_BRAZIER, 51.0f, 16, 0.2f },
    };
    constexpr float GATE_PILLAR_SPREAD = 7.0f;          // a lava pillar each side of a gate, this far from it

    // The bosses' mechanics, from wave 15 (the third boss): more of them as the waves climb. Their damage is a share
    // of each Hero's own health (wave and level aside: it is about moving, not gear).
    // - Molten Eruption (15+): flame rings under up to 3 Heroes; 3 sec later each erupts, 30% to anyone within 6 yd.
    // - Searing Nova (30+): the boss roots itself and gathers flame; 4 sec later, 50% to anyone within 12 yd of it.
    // - Enrage (45+): under 30% health, the boss's damage x1.5.
    constexpr uint32 MECHANICS_FROM = 15, NOVA_FROM = 30, ENRAGE_FROM = 45;

    // World affixes (The Firepit Ignites; the Affix Compendium's sixteen): arena-wide rules, not buffs on enemies. A
    // new one enters at waves 10, 20, 30 and 40; from 50, every 10 waves the oldest gives way to the next; four at
    // most. The order is the week's own (a seed of the week: every group sees the same schedule; a checkpoint start
    // the set of its wave). Each one's timer starts fresh as it enters. Their damage is a share of the Hero's maximum
    // health; two major dangers may resolve together, a third within 3 sec of them waits (MAJOR_STACK).
    enum Affix : uint8
    {
        AFFIX_NONE, AFFIX_MOLTEN_GROUND, AFFIX_INFERNO, AFFIX_VENGEFUL, AFFIX_BURNING_TRAIL, AFFIX_NECROTIC,
        AFFIX_FORTIFIED, AFFIX_BLAZING_WINDS, AFFIX_ERUPTION, AFFIX_STAMPEDE, AFFIX_FALLING_DEBRIS, AFFIX_ASHEN_WINDS,
        AFFIX_RUPTURE, AFFIX_MARKED, AFFIX_SOUL_TETHERS, AFFIX_FLAME_JETS, AFFIX_SHATTERED_GROUND,
        AFFIX_END
    };
    char const* const AFFIX_NAMES[] = { "", "Molten Ground", "Inferno", "Vengeful", "Burning Trail", "Necrotic",
        "Fortified", "Blazing Winds", "Eruption", "Stampede", "Falling Debris", "Ashen Winds", "Rupture",
        "Marked for Destruction", "Soul Tethers", "Flame Jets", "Shattered Ground" };
    char const* const AFFIX_TEXTS[] = { "",
        "every 20 sec a Hero is marked and a lava pool forms where they stand 3 sec later: drop it at the edge",
        "every 30 sec a firestorm sweeps across the arena along a marked path: touching it burns and knocks aside",
        "every enemy you kill sends an untargetable ghost from the arena's edge after you: outrun it for 15 sec",
        "every 24 sec a Hero leaves scorched ground behind them for 8 sec; it burns until the wave ends",
        "enemies' melee attacks stack a poison cutting healing received by 2% a stack, 50% at most",
        "the wave's enemies, but its bosses, have 25% more health",
        "every 40 sec a burning wind takes 8% of every Hero's health each second for 8 sec",
        "every 30 sec a quarter of the ring erupts and burns for 15 sec: get out of it",
        "every 28 sec a gate rattles and a war beast charges down its lane 5 sec later",
        "every 26 sec burning wreckage crashes down in marked circles, leaving rubble for 15 sec",
        "every 35 sec three ember lanes cross the arena; 5 sec later a gust burns down them for 6 sec",
        "every 32 sec three sections of the floor crack and erupt in turn, 2 sec apart, throwing Heroes into the air",
        "every 30 sec a large circle under a Hero detonates 5 sec later, its damage shared among everyone in it",
        "every 25 sec two Heroes are tethered for 8 sec, both burning while more than 10 yards apart",
        "every 22 sec vents on the wall glow, then shoot streams of flame toward the middle for 6 sec",
        "every 26 sec a large area cracks, then collapses into a burning crater for 15 sec, slowing those caught" };
    constexpr uint32 AFFIX_FIRST = 10, AFFIX_EVERY = 10, AFFIXES_MOST = 4, MAJOR_SPACING_MS = 3000;
    // The Depths (past DESCENT_WAVE): every affix but Falling Debris strikes 50% harder (its blows, pools, burns) and
    // comes a quarter sooner; Fortified 50% more health; Necrotic stacks each second, 35 at most (70%); Vengeful has
    // no cap (VENGEFUL_MOST).
    constexpr float DEPTHS_AFFIX_DAMAGE = 1.5f, DEPTHS_AFFIX_EVERY = 0.75f, DEPTHS_FORTIFIED_HEALTH = 1.5f;
    constexpr uint32 DEPTHS_NECROTIC_GATE_MS = 1000;
    constexpr uint8 DEPTHS_NECROTIC_MOST = 35;
    // Every add a boss brings (deckhands, Slag Cores, Web Anchors, Onyxia's whelps, guards and commanders): this
    // share of the boss's own health, whatever its template or wave, so it is a threat (`ShareBossHealth`).
    constexpr float ADD_SHARE = 0.10f;
    constexpr std::size_t MAJOR_STACK = 2;              // dangers that may resolve within MAJOR_SPACING_MS together
    constexpr uint32 WEEK_SECONDS = 7 * 24 * 3600;
    // Each affix's mark, debuff, buff or combat log name (client-patch/patch_runes.py: its icon the Compendium's).
    constexpr uint32 SPELL_AFFIX_FIRST = 93981;         // + affix - 1: Molten Ground 93981 ... Shattered Ground 93996
    constexpr uint32 NPC_VENGEFUL_GHOST = 910129, NPC_WAR_BEAST = 910104;   // titan_firepit.sql
    constexpr uint32 GO_DEBRIS_RUBBLE = 910149;         // titan_firepit.sql: Burning Steppes boulders, solid
    constexpr uint32 SPELL_ASHEN_EMPOWERMENT = 93485;   // the bosses' empowerment (client-patch/patch_runes.py)
    constexpr uint32 SPELL_ECHO_CHANNEL = 689;          // a channel's beam only (Drain Life's): the Slag Cores'
    // The Forgewarden's Searing Brand (a world affix once): a Hero for 12 sec, 3% a second and 1% more each second
    // (8% at most); a Hero within 8 yd of a branded one is branded too; 8 yd from every other Hero (solo: from where
    // it struck) for 3 sec puts it out.
    constexpr uint32 SPELL_SEARING_BRAND = 93481;       // client-patch/patch_runes.py
    constexpr uint32 BRAND_MS = 12000, BRAND_CLEAR_MS = 3000;
    constexpr float BRAND_SHARE = 0.03f, BRAND_RAMP = 0.01f, BRAND_MOST = 0.08f, BRAND_APART = 8.0f;
    // Molten Ground: every 20 sec one Hero (two of 4 or more; never one standing in a pool) marked 3 sec, then a 6 yd
    // pool where they stand for 20 sec, 3% a second; two of its pools at most solo, six in a group (the oldest goes).
    constexpr uint32 MOLTEN_EVERY_MS = 20000, MOLTEN_MARK_MS = 3000, MOLTEN_POOL_MS = 20000;
    constexpr float MOLTEN_RADIUS = 6.0f, MOLTEN_SHARE = 0.03f, POOL_SHARE = 0.04f;
    constexpr std::size_t MOLTEN_POOLS_SOLO = 2, MOLTEN_POOLS_GROUP = 6, POOLS_MOST = 14;
    constexpr uint32 BLAST_POOL_MS = 40000;            // a blast's burning pool (Blast::pool), the bosses'
    // Inferno: every 30 sec a firestorm 5 yd across, its path marked 3 sec, crossing the arena at 9 yd a second from
    // near the wall: 25% and knocked aside, once a Hero.
    constexpr uint32 INFERNO_EVERY_MS = 30000, INFERNO_WARN_MS = 3000;
    constexpr float INFERNO_RADIUS = 5.0f, INFERNO_SPEED = 9.0f, INFERNO_SHARE = 0.25f, INFERNO_KNOCK = 12.0f;
    // Vengeful: every enemy a Hero kills sends an untargetable ghost from the arena's edge, fixed on that Hero for
    // 15 sec at half speed; reaching them, 20% as Shadow and gone. At most 5 out at once (a kill past that sends
    // none) until the Depths: after wave 105 (DESCENT_WAVE) there is no cap.
    constexpr uint32 VENGEFUL_MS = 15000, VENGEFUL_MOST = 5;
    constexpr float VENGEFUL_SHARE = 0.20f, VENGEFUL_REACH = 2.5f, VENGEFUL_SPEED = 0.5f, VENGEFUL_EDGE = 2.0f;
    // Burning Trail: every 24 sec a Hero (two of 4 or more) for 8 sec; each second a 3 yd patch under them, 3% a
    // second, until the wave ends (32 at most: the oldest goes).
    constexpr uint32 TRAIL_EVERY_MS = 24000, TRAIL_MS = 8000;
    constexpr float TRAIL_RADIUS = 3.0f, TRAIL_SHARE = 0.03f;
    constexpr std::size_t TRAIL_MOST = 32;
    // Necrotic: an enemy's melee hit (bosses' too) a stack, one every 1.5 sec a Hero; 2% less healing received a
    // stack, 25 at most; 7 sec, renewed with each.
    constexpr uint32 NECROTIC_GATE_MS = 1500, NECROTIC_MS = 7000;
    constexpr uint8 NECROTIC_MOST = 25;
    constexpr float NECROTIC_CUT = 0.02f;
    // Fortified: the wave's enemies (never its bosses) 25% more health.
    constexpr float FORTIFIED_HEALTH = 1.25f;
    // Blazing Winds: every 40 sec, 3 sec warned, 8 sec of 8% a second on every Hero.
    constexpr uint32 BLAZING_EVERY_MS = 40000, BLAZING_WARN_MS = 3000, BLAZING_MS = 8000;
    constexpr float BLAZING_SHARE = 0.08f;
    // Eruption: every 30 sec a quarter of the ring, 4 sec warned, 10% as it erupts, then 6% a second for 15 sec.
    constexpr uint32 SECTION_EVERY_MS = 30000, SECTION_WARN_MS = 4000, SECTION_MS = 15000;
    constexpr float SECTION_SHARE = 0.10f, SECTION_BURN = 0.06f;
    // Stampede: every 28 sec a lane 12 yd wide from a gate; 5 sec later its war beast charges down it at 28 yd a
    // second: 35% Physical and knocked aside.
    constexpr uint32 STAMPEDE_EVERY_MS = 28000, STAMPEDE_WARN_MS = 5000;
    constexpr float STAMPEDE_HALF_WIDTH = 6.0f, STAMPEDE_SHARE = 0.35f, STAMPEDE_KNOCK = 16.0f, STAMPEDE_SPEED = 28.0f;
    // Falling Debris: every 26 sec a circle under every Hero and one more, 4 sec, 25% within 4 yd; rubble where each
    // landed for 15 sec. The same in the Depths.
    constexpr uint32 DEBRIS_EVERY_MS = 26000, DEBRIS_WARN_MS = 4000, DEBRIS_RUBBLE_MS = 15000, DEBRIS_EXTRA = 1;
    constexpr float DEBRIS_RADIUS = 4.0f, DEBRIS_SHARE = 0.25f, DEBRIS_APART = 9.0f;
    // Ashen Winds: every 35 sec three ember lanes across the arena, 5 sec; then the gust burns down them for 6 sec,
    // 6%/sec on every Hero in one. No push: a knock-back stopped every caster's cast.
    constexpr uint32 ASHEN_EVERY_MS = 35000, ASHEN_WARN_MS = 5000, ASHEN_MS = 6000;
    constexpr float ASHEN_HALF_WIDTH = 4.0f, ASHEN_SHARE = 0.06f;
    // Rupture: every 32 sec three thirds of the ring cracked; the first erupts after 3 sec, the others 2 sec apart:
    // 25% and thrown into the air.
    constexpr uint32 SPLIT_EVERY_MS = 32000, SPLIT_FIRST_MS = 3000, SPLIT_STEP_MS = 3000;
    constexpr float SPLIT_SHARE = 0.25f, SPLIT_LIFT = 14.0f;
    // Marked for Destruction: every 30 sec an 8 yd circle under a Hero, 5 sec; 90% shared among those in it (45%
    // solo); no one in it, half of that on every Hero.
    constexpr uint32 MARKED_EVERY_MS = 30000, MARKED_WARN_MS = 5000;
    constexpr float MARKED_RADIUS = 8.0f, MARKED_SHARE = 0.90f, MARKED_SOLO = 0.45f;
    // Soul Tethers (two Heroes or more): every 25 sec two Heroes (two pairs of 4 or more) for 8 sec; more than 10 yd
    // apart, 5% a second each as Shadow.
    constexpr uint32 TETHER_EVERY_MS = 25000, TETHER_MS = 8000;
    constexpr float TETHER_APART = 10.0f, TETHER_SHARE = 0.05f;
    // Flame Jets: every 22 sec three of the eight vents on the wall (four among 4 or more, never the last ones) glow
    // 4 sec, then a stream 5 yd wide to the middle's ring: 10% as it ignites, then 10% a second for 6 sec.
    constexpr uint32 JETS_EVERY_MS = 22000, JETS_WARN_MS = 4000, JETS_MS = 6000, JETS_VENTS = 8;
    constexpr float JETS_HALF_WIDTH = 2.5f, JETS_SHARE = 0.10f;
    // Shattered Ground: every 26 sec a 10 yd circle cracks 5 sec, then 20% Physical and 40% slower for 3 sec; a crater
    // burning 4% a second for 15 sec.
    constexpr uint32 SHATTER_EVERY_MS = 26000, SHATTER_WARN_MS = 5000, SHATTER_CRATER_MS = 15000;
    constexpr float SHATTER_RADIUS = 10.0f, SHATTER_SHARE = 0.20f, SHATTER_BURN = 0.04f;
    // ---- The major bosses (The Firepit Ignites): Marked for Carnage at waves 45, 60, 75, 90, 105, then in the Depths
    // (Tier 2) every 10 from 120 (110 stays a ladder boss: a run started below opens on it): one boss, a 5 min limit
    // from its entry (Onyxia's 10; warned at 2:00, 1:00, 0:30 and the last 10 sec), at zero the arena kills everyone
    // standing. Waves 45-90 bring four majors, 105 Onyxia, 120 Lord Marrowgar, 130 Heigan the Unclean, 140 Ignis the
    // Furnace Master, 150 the Champion, then the nine come round again, each a scripted encounter (`MajorTick`;
    // Onyxia's `OnyxiaTick`, Marrowgar's `MarrowTick`, Heigan's `HeiganTick`, Ignis's `IgnisTick`).
    enum MajorKind : uint8 { MAJOR_NONE, MAJOR_CAPTAIN, MAJOR_COLOSSUS, MAJOR_MATRON, MAJOR_WARDEN, MAJOR_CHAMPION,
        MAJOR_ONYXIA, MAJOR_MARROWGAR, MAJOR_HEIGAN, MAJOR_IGNIS };
    // titan_firepit.sql (Heigan's titan_firepit_heigan.sql, Ignis's titan_firepit_ignis.sql)
    uint32 const MAJOR_ENTRIES[] = { 0, 910150, 910151, 910152, 910153, 910154, 910132, 910138, 910111, 910116 };
    // The cycle from wave 105 (105, then 120, 130, 140...: MajorAt).
    uint8 const MAJOR_CYCLE[] = { MAJOR_ONYXIA, MAJOR_MARROWGAR, MAJOR_HEIGAN, MAJOR_IGNIS, MAJOR_CHAMPION,
        MAJOR_CAPTAIN, MAJOR_COLOSSUS, MAJOR_MATRON, MAJOR_WARDEN };
    // Tier 2's pace (past wave 105): a major every 10 waves from 120, spoils every 10 from 110 (Tier 1's every 15).
    constexpr uint32 TIER2_FIRST_MAJOR = 120, TIER2_EVERY = 10, TIER1_LOOT_EVERY = 15, TIER1_LAST_WAVE = 105;

    // A wave whose boss pays out spoils: every 15th to 105, every 10th after.
    bool IsLootWave(uint32 wave)
    {
        return wave && wave % (wave <= TIER1_LAST_WAVE ? TIER1_LOOT_EVERY : TIER2_EVERY) == 0;
    }

    // How many spoils waves there are up to this one (itself included): 7 by 105, one more every 10 after.
    uint32 LootWavesTo(uint32 wave)
    {
        return wave <= TIER1_LAST_WAVE ? wave / TIER1_LOOT_EVERY
            : TIER1_LAST_WAVE / TIER1_LOOT_EVERY + (wave - TIER1_LAST_WAVE / TIER2_EVERY * TIER2_EVERY) / TIER2_EVERY;
    }
    constexpr uint32 NPC_WEB_ANCHOR = 910155;
    constexpr uint32 SPELL_CINDERWEB = 93491;           // its slow (client-patch/patch_runes.py)
    constexpr uint32 SPELL_PHYSICAL_LOG = 845;          // the combat log's name for a boss's blow (Cleave)

    // Party tactics (PartyTactics): with PARTY_FROM Heroes or more in the run, the enemies spread their harm over the
    // party, so a tank holding everything is no longer the whole fight. Each on its own timer, by an enemy of the
    // kind (melee: the tanks and fighters; casters: the ranged, casters and healers; a boss alone does all of them),
    // never a major boss (its own fight). Damage is a share of each Hero's maximum health, times PartyScale(wave).
    // - Rending Wound (1+): a melee enemy rends up to 1 + Heroes / 4 Heroes within 10 yd (else its target): a Bleed,
    //   1% a second a stack, 3 stacks, 10 sec, no dispel.
    // - Ground Slam (1+): a melee enemy near two Heroes or more marks 8 yd around itself; 2.5 sec later 15%
    //   (Physical) to anyone still in it.
    // - Searing Hex (5+): a caster hexes 1 + Heroes / 3 Heroes: 1.5% a second as Fire, 12 sec, Magic (dispel it).
    // - Mortal Wound (10+): a melee enemy wounds its target: healing taken -40%, 8 sec.
    // - Flame Wave (10+): a caster casts it (2.5 sec, interrupt or stun it): 10% as Fire to every Hero.
    // - Curse of Ash (15+): a caster curses 1 + Heroes / 4 Heroes: damage done -20%, 15 sec, a Curse.
    constexpr uint32 PARTY_FROM = 3;
    constexpr uint32 SPELL_RENDING_WOUND = 93493, SPELL_SEARING_HEX = 93494, SPELL_MORTAL_WOUND = 93495;
    constexpr uint32 SPELL_CURSE_OF_ASH = 93496, SPELL_FLAME_WAVE = 93497;      // client-patch/patch_runes.py
    constexpr uint32 SPELL_FIRE_LOG = 11307;            // the combat log's name for a fire burn (Fire Nova)
    constexpr uint32 REND_EVERY_MS = 10000, SLAM_EVERY_MS = 14000, HEX_EVERY_MS = 12000, WOUND_EVERY_MS = 15000;
    constexpr uint32 WAVE_EVERY_MS = 25000, CURSE_EVERY_MS = 20000, SLAM_DELAY_MS = 2500;
    constexpr uint32 HEX_FROM = 5, WOUND_FROM = 10, FLAME_WAVE_FROM = 10, CURSE_FROM = 15;
    constexpr float REND_SHARE = 0.01f, HEX_SHARE = 0.015f, SLAM_SHARE = 0.15f, FLAME_WAVE_SHARE = 0.10f;
    constexpr float REND_RANGE = 10.0f, SLAM_RADIUS = 8.0f;
    constexpr uint8 REND_STACKS = 3;
    // The party's damage climbs with the waves: 1 + wave / 40, 2.5 at most.
    inline float PartyScale(uint32 wave)
    {
        return std::min(2.5f, 1.0f + float(wave) / 40.0f);
    }
    constexpr uint32 CARNAGE_MS = 300000, PHASE_MS = 12000, WEBSTORM_MS = 8000, WEAPON_LEAST_MS = 10000;
    constexpr float FINAL_STAND_DAMAGE = 1.2f, EXPOSED_TAKEN = 1.2f, TRIAL_TAKEN = 0.5f;
    // The Ironbound Colossus (wave 60, and its turns in the cycle after 105): the Firepit's first wall, built for a
    // group of five who know their jobs. Every mechanic kills if ignored, the heat never stops, and its cores must
    // die in time. Its ground blows (Danger) are raised as every boss's are (BossGround: x3 from wave 50, 85% of a
    // Hero's health at most); the exact ones below are not.
    // - Forge Heat: every 2 sec each Hero burns for 1.5% of their health, 0.5% more for each 30 sec of the fight (4%
    //   at most); half again once the forge breaks open.
    // - Ironbreaker: every 18 sec a 10 yd cone before it (3.5 sec): 55% exact and Brittle for 25 sec; a Brittle Hero
    //   it strikes again takes twice that. Everyone steps out of it, its tank too.
    // - Molten Rupture: every 16 sec circles under 3 Heroes (4 sec), each leaving a burning pool.
    // - Forge Hammer: every 30 sec a 6 yd circle on a Hero other than its tank (5 sec): 160% of a Hero's health
    //   shared by everyone in it (three: 53% each; alone: death). Alone in the run: 50%.
    // - Magma Conduits: every 24 sec lines from it toward 2 Heroes (3.5 sec), 3 yd wide, across the arena.
    // - Core Shatter (70%, 35%): it roots and takes no damage; 3 Slag Cores (2 alone) rise about the arena, each 2.5%
    //   of the Colossus's own health (the three about as long to kill as 8% of it), channelling into it, while
    //   shockwaves roll out from it in 10 yd bands every 4 sec. Every core down: its core exposed (20% more damage
    //   taken, 12 sec). A core still up at 20 sec: Overpressure, 90% of every Hero's health and the Colossus 25%
    //   stronger for the rest of the fight.
    // - Its health is 2.5 times a major boss's. While its cores shield it, it is immune to all damage.
    // - Flame Vents: every 55 sec (the first at 25) it runs to the middle of the arena and roots there; three walls of
    //   flame rise from it to the edge, a third of the arena apart, splitting it in three. After 3 sec of warning they
    //   spin, smoothly, 5 degrees a second for 30 sec (each wall a row of burning markers circling the middle at its
    //   own distance's speed); 25% of a Hero's health a second inside one.
    // - The Forge Breaks Open (25%): the arena's edge burns inward, 4 yd every 8 sec down to 18 yd from the middle;
    //   beyond it 10% a second.
    constexpr uint32 NPC_SLAG_CORE = 910131;            // titan_firepit.sql
    constexpr uint32 HEAT_EVERY_MS = 2000, HEAT_RAMP_MS = 30000;
    constexpr float HEAT_SHARE = 0.015f, HEAT_RAMP = 0.005f, HEAT_MOST = 0.04f, HEAT_BROKEN = 1.5f;
    constexpr uint32 IRONBREAKER_EVERY_MS = 18000, IRONBREAKER_MS = 3500, BRITTLE_MS = 25000;
    constexpr float IRONBREAKER_SHARE = 0.55f, IRONBREAKER_REACH = 10.0f;
    constexpr uint32 RUPTURE_EVERY_MS = 16000, RUPTURE_MS = 4000, RUPTURE_TARGETS = 3;
    constexpr float RUPTURE_RADIUS = 5.0f, RUPTURE_SHARE = 0.25f;
    constexpr uint32 HAMMER_EVERY_MS = 30000, HAMMER_MS = 5000;
    constexpr float HAMMER_RADIUS = 6.0f, HAMMER_TOTAL = 1.6f, HAMMER_SOLO = 0.5f;
    constexpr uint32 CONDUIT_EVERY_MS = 24000, CONDUIT_MS = 3500, CONDUIT_TARGETS = 2;
    constexpr float CONDUIT_HALF_WIDTH = 1.5f, CONDUIT_SHARE = 0.3f;
    constexpr uint32 SHATTER_MS = 20000, SHOCK_EVERY_MS = 4000, SHOCK_MS = 3000, SHATTER_CORES = 3;
    constexpr float CORE_SHARE = ADD_SHARE, CORE_RADIUS = 30.0f, CORE_RADIUS_NEAR = 20.0f;
    constexpr float SHOCK_BAND = 10.0f, SHOCK_SHARE = 0.3f;
    constexpr uint8 SHOCK_BANDS = 4;
    // The Cinder Matron (wave 75): her health, and how often her three abilities come.
    constexpr float MATRON_HEALTH = 2.5f;
    constexpr uint32 MATRON_SPIT_EVERY_MS = 12000, MATRON_SPIT_TARGETS = 3, MATRON_MANDIBLES_EVERY_MS = 11000;
    constexpr uint32 MATRON_WEB_EVERY_MS = 22000;
    // The Forgewarden (wave 90): three times a major's health, six runeforges round the rim (GO_RUNEFORGE). Its Crush:
    // a wide cone before it. Rune Blast: a forge fires a beam across the arena at a Hero. Molten Bolts: forges lob
    // bolts at Heroes, each leaving burning ground for the rest of the fight (FORGE_POOLS_MOST at most: the arena
    // shrinks). A Searing Brand on a Hero. Overload (70% and 35%): it roots in the middle and two forges at a time
    // fire beams that cross on a Hero, three times. Meltdown (25%): all of it quicker.
    constexpr float WARDEN_HEALTH = 3.0f;
    constexpr uint32 SIXFOLD_MAJORS = 6;                // Sixfold Crown: major bosses down in one run
    constexpr uint32 MARROW_SWIFT_MS = 240000;          // BONEEEEESTO-: Lord Marrowgar down within 4 min
    constexpr uint32 GO_RUNEFORGE = 910978;             // titan_firepit.sql
    constexpr uint8 RUNEFORGES = 6;
    constexpr uint32 FORGE_CRUSH_EVERY_MS = 16000, FORGE_CRUSH_MS = 3500;
    constexpr float FORGE_CRUSH_REACH = 10.0f, FORGE_CRUSH_SHARE = 0.35f;
    constexpr uint32 RUNE_BLAST_EVERY_MS = 14000, RUNE_BLAST_MELTDOWN_MS = 9000, RUNE_BLAST_MS = 3500;
    constexpr float RUNE_BLAST_HALF_WIDTH = 3.0f, RUNE_BLAST_SHARE = 0.3f;
    constexpr uint32 BOLTS_EVERY_MS = 18000, BOLTS_MELTDOWN_MS = 12000, BOLTS_MS = 3500;
    constexpr float BOLT_RADIUS = 5.0f, BOLT_SHARE = 0.2f, FORGE_POOL_RADIUS = 6.0f, FORGE_POOL_SHARE = 0.06f;
    constexpr std::size_t FORGE_POOLS_MOST = 18;
    constexpr uint32 FORGE_BRAND_EVERY_MS = 30000;
    constexpr uint32 OVERLOAD_MS = 3000;                // each crossing's warning
    constexpr float OVERLOAD_SHARE = 0.35f;
    constexpr float OVERPRESSURE_SHARE = 0.9f, OVERPRESSURE_DAMAGE = 1.25f, COLOSSUS_HEALTH = 2.5f;
    constexpr uint32 VENTS_EVERY_MS = 55000, VENTS_FIRST_MS = 25000, VENTS_MS = 15000, VENTS_WARNING_MS = 3000;
    constexpr uint32 VENTS_RUN_MOST_MS = 6000, VENTS_CHECK_MS = 500;
    constexpr uint32 SPELL_LOW_POLY_FIRE = 51195;       // Cosmetic - Low Poly Fire: each marker's flames
    constexpr float VENTS_HALF_WIDTH = 2.5f, VENTS_SHARE = 0.25f, VENTS_SPACING = 3.5f, VENTS_INNER = 4.0f;
    constexpr uint32 EDGE_SHRINK_EVERY_MS = 8000;
    constexpr float EDGE_STEP = 4.0f, EDGE_LEAST = 18.0f, EDGE_SHARE = 0.10f;

    // Onyxia, Queen of the Firepit (wave 105, and her turns in the cycle after): one 10 min clock from her entry (the
    // Carnage clock's place), four phases on it, the fight scripted to the second. Her blows' shares are of each Hero's
    // maximum health, whole (no role's cut, no BossGround): her fight is meant to hurt, and her heavier blows leave
    // Charred Flesh (healing taken 12% less, 0.75% of maximum health burnt a second, a stack: four at most, 15 sec).
    // The arena: her breath sequences hold her at its middle, facing north; between them she follows her tank. The
    // West and East gates each a bait pad 40 yd in; lanes for her breath: the gates' (east-west), north-south and the
    // two diagonals.
    // - Ground rotation: Royal Bite on her tank every 18 sec (35%, Scorched Armor: her next two swings at them 50%
    //   harder, 14 sec); Tail Sweep behind her (2 sec, 30%, knocked back) then Wing Buffet on a flank (2 sec, 30%);
    //   Searing Spit every 9 sec at the Hero farthest from her (two from 5 Heroes; not her tank): a 6 yd circle,
    //   2.5 sec, 40%. Standing back is never safe.
    // - Eggs: all over the floor (14, and 2 a Hero, 34 at most), out of reach of every attack. A Hero who steps on
    //   one hatches it: a whelp (two in the Last Breath) at them. Her breath down a bait's lane (a Deep Breath, a
    //   missed bait's cone) hatches every egg in it. Every 30 sec up to 6 new ones are laid, clear of the Heroes.
    // - Brood Commanders (0:20, 2:40, 5:05, 7:40, through a gate, into the fight; none waits for the last): while
    //   one lives, Brood Command: she takes 25% less damage (a commander; 75% at most) and every enemy of hers deals
    //   5% more. They shrug off stuns, fear, knockback and taunts: kill them.
    // - Baits: a Hero marked (not the tank, unless alone) runs to a lit pad; at lock the lane is laid, and it fires
    //   2 sec later, 110%. A miss: her own pick, and worse.
    // - Her adds scale with her (shares of her health, her damage): Broodguards and commanders fight (Flame Cleave),
    //   whelps attack the Heroes.
    // 0:00 The Broodmother: gate baits at 0:42, 1:24, 2:06 (each through the other gate; a Broodguard from the far
    //   one; a miss: a cone at the marked Hero, and a Broodguard from each gate).
    // 2:25 The Pit Ignites: three flights (2:30, 3:20, 4:10) of Searing Dives, 3, 4 then 5 of them: a lane laid red,
    //   2 sec, and she races down it (90%), straight into the next; Landing Crush (60%) at the middle, then 8 sec of
    //   20% more damage taken. The second brings a Broodguard, the third Cinderfall.
    // 4:55 Her Burning Court: the floor's rim burns. The Safety Dance (5:05): she rises, the floor in four strips
    //   north to south, all but one erupting (70%), the safe one (blue) marching across and back, every 2.8 sec then
    //   every 2 sec; she lands exposed. Ring of Cinders (5:40, 6:22, 7:04): a burning ring about her, a gate bait,
    //   out through the breath's gaps in 3 sec before Queen's Roar (140% inside, 30% out).
    // 7:30 The Last Breath: Double Deep Breath (7:50, 8:35, 9:20): a gate bait, then a brazier bait whose diagonal
    //   leaves one pale pocket: 2.5 sec to reach it before Queen's Roar (50% in it, 140% anywhere else). A last
    //   Broodguard at 9:15.
    // 9:40 The Firepit Falls: a 20 sec cast; at 10:00 every Hero standing dies.
    constexpr uint32 NPC_ONYXIAN_WHELP = 910133, NPC_BROODGUARD = 910134, NPC_ONYXIAN_EGG = 910135;
    constexpr uint32 NPC_BROOD_COMMANDER = 910137;      // titan_firepit.sql (910136: the retired Royal Warder)
    constexpr uint32 SPELL_SCORCHED_ARMOR = 93960, SPELL_CHARRED_FLESH = 93961, SPELL_BROOD_COMMAND = 93962;
    constexpr uint32 SPELL_FLAME_CLEAVE = 93965;
    constexpr uint32 SPELL_FIREPIT_FALLS = 93966, SPELL_ROYAL_BITE = 93967, SPELL_QUEENS_ROAR = 93968;
    constexpr uint32 SPELL_LANDING_CRUSH = 93969, SPELL_CINDERFALL = 93970, SPELL_BURNING_FLOOR = 93971;
    constexpr uint32 SPELL_FIRE_ERUPTION = 93978, SPELL_SEARING_DIVE = 93979, SPELL_SEARING_SPIT = 93980;
    constexpr float ONYXIA_HEALTH = 3.5f;
    constexpr uint32 ONYXIA_SOLO_HEALTH = 10000000;    // a lone Hero's Onyxia: 10M outright
    constexpr uint32 ONYXIA_CARNAGE_MS = 600000;
    // Her adds' health, a share of hers (their damage her own multiplier).
    constexpr float WHELP_SHARE = ADD_SHARE, BROODGUARD_SHARE = ADD_SHARE;
    constexpr float EGG_SHARE = 0.0025f, COMMANDER_SHARE = ADD_SHARE;
    // Her eggs: how many on the floor, where, a touch's reach, the floor topped up.
    constexpr uint32 EGGS_BASE = 14, EGGS_A_HERO = 2, EGGS_MOST = 34, EGG_RELAY_MS = 30000, EGG_RELAY_MOST = 6;
    constexpr uint8 BREATH_WHELPS = 1;
    constexpr float EGG_INNER = 9.0f, EGG_RIM = 5.0f, EGG_SPACING = 5.0f, EGG_PAD_CLEAR = 6.0f;
    constexpr float EGG_HERO_CLEAR = 6.0f, EGG_TOUCH = 1.75f;
    // Brood Command, a Brood Commander alive.
    constexpr float COMMAND_TAKEN = 0.25f, COMMAND_TAKEN_MOST = 0.75f, COMMAND_DEALT = 0.05f;
    constexpr uint32 ONY_COMMANDER_AT[] = { 20000, 160000, 305000, 460000 };
    // The clock (ms from her entry).
    constexpr uint32 ONY_GATE_AT[] = { 42000, 84000, 126000 };
    constexpr uint32 ONY_FLIGHT_AT[] = { 150000, 200000, 250000 };
    constexpr uint32 ONY_RING_AT[] = { 340000, 382000, 424000 };
    constexpr uint32 ONY_DOUBLE_AT[] = { 470000, 515000, 560000 };
    constexpr uint32 ONY_P2_AT = 145000, ONY_P3_AT = 295000, ONY_DANCE_AT = 305000, ONY_P4_AT = 450000;
    constexpr uint32 ONY_LAST_GUARD_AT = 555000, ONY_FALLS_AT = 580000;
    constexpr uint32 RING_GUARD_LEAD_MS = 2500;         // a ring's Broodguard: in just before its bait
    constexpr uint32 BAIT_MS = 4000, LOCK_MS = 2000, DOUBLE_BAIT_MS = 5000;
    constexpr uint32 DOUBLE_BAIT_SOLO_MS = 7000, REMARK_LEAST_MS = 2500;
    constexpr uint32 ROAR_DELAY_MS = 3000, POCKET_MS = 2500;
    constexpr uint32 CINDER_MS = 2500, CRUSH_MS = 3000, EXPOSED_MS = 8000, SETTLE_MS = 5000;
    constexpr uint32 BITE_EVERY_MS = 18000, SWEEP_EVERY_MS = 24000, SWEEP_MS = 2000, BUFFET_MS = 2000;
    constexpr uint32 SPIT_FIRST_MS = 7000, SPIT_EVERY_MS = 9000, SPIT_MS = 2500;
    constexpr uint32 PASS_WARN_MS = 2000, ANCHOR_MOST_MS = 3000;
    constexpr uint32 DANCE_FIRST_MS = 4000, DANCE_STEP_MS = 2800, DANCE_FAST_MS = 2000;
    constexpr uint8 DANCE_STRIPS = 4, DANCE_STEPS = 10;
    constexpr uint32 CLEAVE_EVERY_MS = 10000, ADD_TICK_MS = 250;
    constexpr uint8 SCORCHED_SWINGS = 2, CHARRED_MOST = 4;
    constexpr float SCORCHED_MORE = 1.5f, CHARRED_BURN = 0.0075f;
    constexpr float BREATH_SHARE = 1.1f, RING_SAFE_SHARE = 0.3f, POCKET_SHARE = 0.5f, ROAR_SHARE = 1.4f;
    constexpr float FLOOR_SHARE = 0.12f, BITE_SHARE = 0.35f, SWEEP_SHARE = 0.30f, BUFFET_SHARE = 0.30f;
    constexpr float CRUSH_SHARE = 0.6f, CINDER_SHARE = 0.5f, CLEAVE_SHARE = 0.4f;
    constexpr float PASS_SHARE = 0.9f, DANCE_SHARE = 0.7f, SPIT_SHARE = 0.4f, SPIT_RADIUS = 6.0f;
    // The arena's marks (yards).
    constexpr float GATE_PAD_RADIUS = 40.0f, BRAZIER_PAD_RADIUS = 42.0f, POCKET_PAD_RADIUS = 40.0f, PAD_SIZE = 4.5f;
    constexpr float GATE_SPAWN_RADIUS = 49.0f;
    constexpr float LANE_GATE_HALF = 9.0f, LANE_DIAG_HALF = 7.0f, LANE_NS_HALF = 8.0f, PASS_END = 46.0f;
    constexpr float POCKET_OFFSET = 9.0f, POCKET_SIZE = 3.5f, RING_INNER = 13.0f, RING_OUTER = 17.0f;
    constexpr float RING_GAP = 4.5f, RIM_FIRE = 46.0f, CRUSH_RADIUS = 10.0f, CINDER_RADIUS = 6.0f;
    constexpr float SWEEP_REACH = 20.0f, BUFFET_REACH = 20.0f, CLEAVE_REACH = 10.0f, FLY_HEIGHT = 14.0f;
    constexpr float FLY_SPEED = 18.0f, KNOCK_SPEED = 22.0f, KNOCK_UP = 8.0f;
    constexpr float PASS_SPEED = 30.0f, SWEEP_SPEED = 60.0f, ANCHOR_SPEED = 20.0f;
    constexpr uint32 SPELL_LOG_FLAME_BREATH = 18435, SPELL_LOG_TAIL_SWEEP = 68867, SPELL_LOG_WING_BUFFET = 18500;
    constexpr uint32 SPELL_LOG_DEEP_BREATH = 17086;
    enum OnyAdd : uint8 { ADD_WHELP, ADD_GUARD, ADD_COMMANDER };
    enum OnySeq : uint8 { SEQ_NONE, SEQ_GATE, SEQ_FLIGHT, SEQ_DANCE, SEQ_RING, SEQ_DOUBLE };
    enum OnyLane : uint8 { LANE_GATES, LANE_D1, LANE_D2, LANE_D1_POCKET, LANE_D2_POCKET, LANE_NS };
    enum OnyFire : uint8 { FIRE_TIMED, FIRE_RING, FIRE_RIM };
    char const* const LANE_NAMES[] = { "the gates' lane", "the NW-SE diagonal", "the NE-SW diagonal",
        "the NW-SE diagonal (west pocket)", "the NE-SW diagonal (east pocket)", "the north-south lane" };

    // Lord Marrowgar, the Bone Tempest (wave 120, and his turns in the cycle after; the Depths): one 10 min clock from
    // his entry, five phases on it. Three mechanics feed each other: Bone Spike Graveyard leaves spikes on the floor,
    // Coldflame branches off them, and his storms pull them into orbit and charge through them. His blows' shares are
    // of each Hero's maximum health, whole (Bone Slice and his charges physical: armor takes its part).
    // The arena: he holds its middle; four impact points, North and South on the floor (34 yd out), East and West
    // just inside the gates (40 yd); the wall beyond each (45 yd) where a charge ends.
    // - Creeping Death (a world affix, 4 Heroes or more at the pull; never off once on): from 0:03, every 3 sec, 5% of
    //   each living Hero's maximum health, through every phase, till he dies or the clock runs out.
    // - Bone Slice: every 12 sec a 90 degree wedge before him, 12 yd, locked 1.75 sec: 90% to one alone in it, a
    //   second beside the tank splits 130% between them; he holds his facing 1 sec after.
    // - Bone Spike Graveyard: every 16 sec a Hero (two of 3 or more; not the tank, unless alone) marked, their spot
    //   locked and telegraphed 2.5 sec; a spike erupts there and stays (6 at most, the oldest crumbling). Caught:
    //   35% and Impaled (rooted; 4 sec alone, 6 with a group, then free to move, the spike still up; with a group,
    //   stunned too). Break the spike (1M health flat, alone or with a group; 1.5M for one that caught no one) or
    //   press Break Free (the boss mod's button: at once alone, after 2 sec with a group). Alone, nothing else can
    //   strike an Impaled Hero's spot till they are free.
    // - Risen Bones: every 30 sec each spike standing on the floor raises a Risen Skeleton (its health a share of
    //   his) that walks to him; one that reaches him heals him 2% and his blows grow 5% harder (for the fight).
    // - Coldflame: every 14 sec a blue seam from him toward a Hero (2.5 sec), then fire along it (40%), burning 7 sec
    //   (10% a second). A seam that strikes a standing spike stops there and two branches (one either side, 18 yd)
    //   are telegraphed 2 sec and ignite; a branch never branches. The first after a spike stands aims through it.
    //   From The Graveyard Rises on, a Coldflame Cross: four seams from him, a quarter turn apart.
    // - Calcification: as Bone Storm, The Graveyard Rises and The Last Bone Storm begin, him above 75%, 50% and 25%
    //   in turn: a stack of Calcified Bone for the fight (his blows 20% harder, 10% less damage taken, each).
    // 0:00 Bones of the Fallen: the ground rotation. 2:00 Bone Storm: six sequences (every 30 sec from 2:00) of
    //   six charges between impact points, each previewed 1.2 sec, 60% along its corridor (5 yd either side), a
    //   Coldflame trail behind it (6 sec); then back to the middle. 5:15 The Graveyard Rises: three sequences
    //   (5:15, 6:00, 6:45): his axe at the middle, the floor's spikes (2 alone, 3 for two or three, 4 for more; the
    //   rest break; none: one from the middle) into orbit about him, 4 sec harmless before their touch hurts (45%);
    //   Marked for the Storm: two opposite pads lit, the bait's pad picks the route (a miss: the first), 2 sec to
    //   step off the line; he charges to the wall (80%), shattering the spikes on his line (one is always on it as
    //   he passes), and
    //   recovers 6 sec there (20% more damage taken). 7:30 The Last Bone Storm: three sequences (7:30, 8:18, 9:05):
    //   a bait charge to the wall, the outer ring burning about it (70 degrees either side, past 33 yd; 15% a
    //   second) but for a crossing along his line; both routes on from there shown with it; a second bait (another
    //   Hero with a group) to a pad either side picks the next charge, wall to wall; 6 sec recovery. 9:40 Nothing
    //   Remains: back to the middle, a 20 sec cast; at 10:00 every Hero standing dies.
    constexpr uint32 NPC_BONE_SPIKE = 910139, NPC_RISEN_SKELETON = 910105;     // titan_firepit.sql
    constexpr uint32 SPELL_CREEPING_DEATH = 93972, SPELL_IMPALED = 93973, SPELL_BONE_STORM_LOOK = 93974;
    constexpr uint32 SPELL_MARKED_FOR_STORM = 93975, SPELL_NOTHING_REMAINS = 93976, SPELL_COLDFLAME_LOOK = 93977;
    constexpr uint32 SPELL_LOG_BONE_SLICE = 69055, SPELL_LOG_IMPALE = 69062, SPELL_LOG_BONE_STORM = 69075;
    constexpr uint32 SPELL_LOG_COLDFLAME = 69146;       // the citadel's own names in the log
    constexpr float MARROW_HEALTH = 3.5f;
    constexpr uint32 MARROW_SOLO_HEALTH = 15000000;     // a lone Hero's Marrowgar: 15M outright
    constexpr uint32 MARROW_CLOCK_MS = 600000;
    constexpr uint32 MG_STORM_AT = 120000, MG_RISES_AT = 315000, MG_LAST_AT = 450000, MG_FINAL_AT = 580000;
    constexpr uint32 MG_STORMS_AT[] = { 120000, 150000, 180000, 210000, 240000, 270000 };
    constexpr uint32 MG_RISINGS_AT[] = { 315000, 360000, 405000 };
    constexpr uint32 MG_LASTS_AT[] = { 450000, 498000, 545000 };
    constexpr uint8 CREEPING_FROM = 4;
    constexpr uint32 CREEPING_FIRST_MS = 3000, CREEPING_EVERY_MS = 3000;
    constexpr float CREEPING_SHARE = 0.05f;
    constexpr uint32 SLICE_FIRST_MS = 6000, SLICE_EVERY_MS = 12000, SLICE_MS = 1750, SLICE_PAUSE_MS = 1000;
    constexpr float SLICE_REACH = 12.0f, SLICE_ALONE = 0.9f, SLICE_SHARED = 1.3f;
    constexpr uint32 SPIKES_FIRST_MS = 9000, SPIKES_EVERY_MS = 16000, SPIKES_MS = 2500;
    constexpr uint32 IMPALE_SOLO_MS = 4000, IMPALE_GROUP_MS = 6000, FREE_GROUP_MS = 2000;
    constexpr float SPIKE_MARK_RADIUS = 2.5f, IMPALE_SHARE = 0.35f, SPIKE_SHARE = 0.10f;
    constexpr float SPIKE_HEALTH = 1000000.0f;   // flat, alone or with a group (a missed one 1.5x)
    constexpr std::size_t SPIKES_MOST = 6;
    constexpr float SPIKE_MISSED_HEALTH = 1.5f, SPIKE_MISSED_SCALE = 1.3f;   // a spike that caught no one
    constexpr float MG_COMBAT_REACH = 10.0f;    // his model's own (16 yd at his scale) let him strike from afar
    constexpr uint32 RISEN_FIRST_MS = 30000, RISEN_EVERY_MS = 30000, RISEN_STEP_MS = 1000;
    constexpr float RISEN_SHARE = 0.005f, RISEN_SOLO_SHARE = 0.0025f, RISEN_REACH = 5.0f, RISEN_SPEED = 1.0f;
    constexpr float RISEN_HEAL = 0.02f, RISEN_DEALT = 0.05f;
    constexpr std::size_t RISEN_MOST = 8;
    constexpr float CALCIFIED_DEALT = 0.2f, CALCIFIED_TAKEN = 0.1f;
    constexpr uint8 CALCIFIED_GATES[] = { 75, 50, 25 };     // his health % as phases 2, 3 and 4 begin
    constexpr uint32 COLD_FIRST_MS = 13000, COLD_EVERY_MS = 14000, COLD_MS = 2500, BRANCH_MS = 2000;
    constexpr uint32 COLD_BURN_MS = 7000, TRAIL_BURN_MS = 6000;
    constexpr float COLD_HALF = 2.0f, COLD_SHARE = 0.4f, COLD_BURN_SHARE = 0.10f, BRANCH_LENGTH = 18.0f;
    // Coldflame's fire models, one every this many yards (a charge's trail sparser): the floor's decals carry it, the
    // fire only a hint, so the pads and spikes stay readable through it.
    constexpr float COLD_SPIKE_REACH = 1.5f, COLD_FLAME_STEP = 10.0f, COLD_TRAIL_STEP = 15.0f;
    constexpr uint32 COLD_LOOK_EVERY_MS = 2500;         // SPELL_COLDFLAME_LOOK's fire lasts 3 sec: cast again
    constexpr float MG_PAD_FLOOR = 34.0f, MG_PAD_GATE = 40.0f, MG_WALL = 45.0f, MG_PAD_SIZE = 4.5f;
    constexpr float CHARGE_SPEED = 30.0f, STORM_SPEED = 40.0f, CHARGE_HALF = 3.5f, STORM_HALF = 5.0f;
    constexpr float STORM_SHARE = 0.6f, CHARGE_SHARE = 0.8f;
    constexpr uint32 STORM_CHARGES = 6, STORM_PREVIEW_MS = 1200, STORM_REST_MS = 400, MG_SETTLE_MS = 3000;
    constexpr uint32 MG_WALK_MOST_MS = 5000;            // to the middle; any longer and he is put there
    constexpr uint32 MG_BAIT_MS = 6000, MG_BAIT_SOLO_MS = 7000, MG_LOCK_MS = 2000, RECOVER_MS = 6000;
    constexpr uint32 RISE_MS = 1500, ORBIT_SHOW_MS = 4000, ORBIT_STEP_MS = 400, ORBIT_HIT_AGAIN_MS = 2000;
    constexpr float ORBIT_RADIUS = 13.0f, ORBIT_TURN = 0.5f, ORBIT_LIFT = 2.5f, ORBIT_REACH = 3.0f;
    constexpr float ORBIT_SHARE = 0.45f;
    constexpr uint32 FINAL_FIRE_LINGER_MS = 2000;
    constexpr float RING_FIRE_INNER = 33.0f, RING_FIRE_ARC = 70.0f * float(M_PI) / 180.0f, CROSSING_HALF = 4.0f;
    constexpr float RING_FIRE_SHARE = 0.15f;
    enum MgPad : uint8 { MG_NORTH, MG_WEST, MG_SOUTH, MG_EAST, MG_PADS };
    char const* const MG_PAD_NAMES[] = { "North", "West", "South", "East" };
    enum MgSeq : uint8 { MG_SEQ_NONE, MG_SEQ_STORM, MG_SEQ_RISES, MG_SEQ_LAST, MG_SEQ_FINAL };
    enum MgCold : uint8 { COLD_SEAM, COLD_BRANCH, COLD_TRAIL, COLD_RING };
    char const* const MG_PHASES[] = { "", "Bones of the Fallen", "Bone Storm", "The Graveyard Rises",
        "The Last Bone Storm", "Nothing Remains" };
    // Heigan the Unclean, The Plague Dancer (wave 130; .agents/plans/firepit-heigan), every sign of his toxic green.
    // His own 10 min clock (at zero the plague takes everyone standing); 3.5x a major's health (a flat 12M alone).
    // The floor: an outer ring of six sections (60 degrees each, clockwise from 1 at the entrance: 4 opposite, 6 back
    // beside 1) about his platform (12 yd) in the middle. He fights on the floor between dances:
    // - Plague Brand: every 18 sec a Hero (not the tank, unless alone) marked; 4 sec later a lingering puddle (5 yd,
    //   8% a second) where they stand. Puddles last into the dance and burn away as their section erupts.
    // - Rupture: every 15 sec he turns to his target and locks a line from his feet to the wall (2.5 sec, 2.5 yd
    //   either side): 45%. A dormant clutch on the line hatches at once.
    // - Rot Clutches: 2 near the rim (3 with a group), laid as each floor phase begins; kill them on the floor. One
    //   left hatches Rot Grubs the first time its section is the safe one.
    // - His adds (one priority add at a time alone; with a group, up to two of each): the Sludgeguard (every 35 sec;
    //   fixed on a Hero, slow; every 10 sec close by it plants for a frontal slam, 2.5 sec, 60%; planted in a dance,
    //   it stays put till the next eruption, which kills it), the Plague Attendant (every 30 sec; Spoil the Floor, a
    //   5 sec cast, a puddle under its target as it lands, then it stands 4 sec; interrupted: nothing), Rot Grubs
    //   (from the side grates every 25 sec, at the nearest Hero; any add an eruption catches dies).
    // The dances (each 45 sec on the floor, then The Sweep and Around the Ring in turn): he teleports to his platform
    // (rooted, still attackable; its plague 15% a second); a beat each 4 sec: the next safe section lit (a blue
    // ring, its five others' green wedges filling), then every other section erupts (70%), the platform's too.
    // At 40%: The Last Dance (3 sec beats), rotated to start where the most Heroes stand, both side grates open, a
    // Sludgeguard behind (slamming on the step before the hold), "Again!" on the hold (a Plague Attendant with three
    // or more; alone, after the hold), the wrap back across the seam; then a 40 sec burn window on the floor.
    constexpr uint32 NPC_SLUDGEGUARD = 910112, NPC_PLAGUE_ATTENDANT = 910113, NPC_ROT_GRUB = 910114;
    constexpr uint32 NPC_ROT_CLUTCH = 910115;           // titan_firepit_heigan.sql
    constexpr uint32 SPELL_PLAGUE_BRAND = 93997, SPELL_SPOIL_FLOOR = 93998;
    constexpr uint32 SPELL_LOG_HG_ERUPTION = 29371, SPELL_LOG_HG_CLOUD = 30122, SPELL_LOG_HG_RUPTURE = 28157;
    constexpr uint32 SPELL_LOG_HG_SLAM = 30109, SPELL_LOG_HG_PUDDLE = 28241;   // Naxxramas's own names in the log
    constexpr float HEIGAN_HEALTH = 3.5f;
    constexpr uint32 HEIGAN_SOLO_HEALTH = 12000000;     // a lone Hero's Heigan: 12M outright
    constexpr uint32 HEIGAN_CLOCK_MS = 600000;
    constexpr uint8 HG_SECTIONS = 6, HG_LAST_DANCE_AT = 40;
    constexpr float HG_PLATFORM = 12.0f, HG_SECTION_HALF = float(M_PI) / 6.0f;
    constexpr uint32 HG_FLOOR_MS = 45000, HG_BURN_MS = 40000, HG_LEAD_MS = 6000, HG_BEAT_MS = 4000;
    constexpr uint32 HG_LAST_BEAT_MS = 3000, HG_SETTLE_MS = 1500;
    constexpr float HG_ERUPT_SHARE = 0.70f, HG_CLOUD_SHARE = 0.15f;
    constexpr uint32 HG_BRAND_FIRST_MS = 12000, HG_BRAND_EVERY_MS = 18000, HG_BRAND_MS = 4000;
    constexpr float HG_PUDDLE_RADIUS = 5.0f, HG_PUDDLE_SHARE = 0.08f;
    constexpr std::size_t HG_PUDDLES_MOST = 8;
    constexpr uint32 HG_RUPTURE_FIRST_MS = 8000, HG_RUPTURE_EVERY_MS = 15000, HG_RUPTURE_MS = 2500;
    constexpr float HG_RUPTURE_HALF = 2.5f, HG_RUPTURE_SHARE = 0.45f, HG_CLUTCH_REACH = 2.5f;
    constexpr float HG_CLUTCH_RING = 40.0f, HG_CLUTCH_SHARE = 0.015f;
    constexpr uint8 HG_CLUTCHES_SOLO = 2, HG_CLUTCHES_GROUP = 3;
    constexpr uint32 HG_SLUDGE_FIRST_MS = 20000, HG_SLUDGE_EVERY_MS = 35000, HG_SLAM_EVERY_MS = 10000;
    constexpr uint32 HG_SLAM_MS = 2500, HG_PLANT_MS = 2500;
    constexpr float HG_SLUDGE_SHARE = 0.06f, HG_SLAM_REACH = 10.0f, HG_SLAM_SHARE = 0.60f, HG_SLAM_FROM = 7.0f;
    constexpr uint32 HG_ATTENDANT_FIRST_MS = 30000, HG_ATTENDANT_EVERY_MS = 30000, HG_SPOIL_EVERY_MS = 12000;
    constexpr uint32 HG_SPOIL_FIRST_MS = 2000, HG_STAND_MS = 4000;
    constexpr float HG_ATTENDANT_SHARE = 0.03f, HG_SPOIL_REACH = 20.0f;
    constexpr uint32 HG_GRUBS_FIRST_MS = 15000, HG_GRUBS_EVERY_MS = 25000;
    constexpr float HG_GRUB_SHARE = 0.004f, HG_GRUB_SOLO_SHARE = 0.0025f;
    constexpr uint32 HG_STEP_MS = 500;                  // his scripted adds' steps (the Sludgeguard's pursuit)
    enum HgDance : uint8 { HG_SWEEP, HG_AROUND, HG_LAST };
    char const* const HG_DANCES[] = { "The Sweep", "Around the Ring", "The Last Dance" };
    uint8 const HG_SWEEP_STEPS[] = { 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1 };
    uint8 const HG_AROUND_STEPS[] = { 1, 2, 3, 4, 5, 6, 1 };
    uint8 const HG_LAST_STEPS[] = { 1, 2, 3, 4, 4, 5, 6, 1, 6 };
    constexpr uint8 HG_HOLD_STEP = 4, HG_WRAP_STEP = 7;  // The Last Dance's: "Again!", "Across six. Back to one."
    enum HgAddKind : uint8 { HG_ADD_SLUDGE, HG_ADD_ATTENDANT, HG_ADD_GRUB };
    // Ignis the Furnace Master (wave 140; .agents/plans/firepit-depths-bosses), Ulduar's furnace in the Depths. His
    // own 10 min clock (at zero the furnace takes everyone standing); 3.5x a major's health (a flat 12M alone). Eight
    // Iron Constructs stand dormant about the rim; each one he wakes gives him a stack of Strength of the Creator
    // (20% more damage) while it lives. Two Coolant Pools (blue) lie by the rim, either side of the entrance.
    // - Activate Construct: every 40 sec (50 alone; the first at 20 sec) a construct wakes and goes for a Hero: tank
    //   it. Four awake at most (two alone).
    // - Heat: a construct in his Scorched Ground heats a stack a second, 3 for each Scorch or Flame Jet that catches
    //   it; at 10 it turns Molten for 20 sec, burning Heroes within 6 yd (3% a second). A Molten construct led into
    //   a Coolant Pool turns Brittle (15 sec, stunned, its health cut to 4%): kill it then and it Shatters (gone, his
    //   stack with it; 20% Fire to Heroes within 8 yd). Left Molten, it cools unheated; left Brittle, it wakes again,
    //   healed back.
    // - Scorch: every 25 sec (18 from 30%) a 12 yd cone before him (2.5 sec): 35%, and Scorched Ground where it
    //   burns (7 yd, 45 sec, 5% a second; four at most).
    // - Flame Jets: every 30 sec a circle under every Hero (5 yd, 3 sec): 40%.
    // - Slag Pot: every 30 sec he seizes a Hero (not the tank, unless alone), takes them to his side and holds them
    //   6 sec (alone: no hold), 6% a second; out alive, Slag Imbued (100% haste, 10 sec).
    // - At 30%, The Furnace Roars: two constructs wake at a time, Scorch every 18 sec.
    constexpr uint32 NPC_IRON_CONSTRUCT = 910117;       // titan_firepit_ignis.sql
    constexpr uint32 SPELL_IG_HEAT = 65667, SPELL_IG_BRITTLE = 62382, SPELL_IG_STRENGTH = 64473;
    constexpr uint32 SPELL_IG_SLAG_IMBUED = 63536;      // Ulduar's own auras: their looks and stacks
    constexpr uint32 SPELL_LOG_IG_SCORCH = 62546, SPELL_LOG_IG_GROUND = 62548, SPELL_LOG_IG_JETS = 62680;
    constexpr uint32 SPELL_LOG_IG_SLAG = 65722, SPELL_LOG_IG_SHATTER = 62383, SPELL_LOG_IG_MOLTEN = 62373;
    constexpr float IGNIS_HEALTH = 3.5f;
    constexpr uint32 IGNIS_SOLO_HEALTH = 12000000;      // a lone Hero's Ignis: 12M outright
    constexpr uint32 IGNIS_CLOCK_MS = 600000;
    constexpr uint8 IG_DORMANT = 8, IG_AWAKE_MOST = 4, IG_AWAKE_SOLO = 2, IG_ROAR_AT = 30, IG_MOLTEN_AT = 10;
    constexpr float IG_STRENGTH = 0.20f, IG_CONSTRUCT_SHARE = 0.06f, IG_CONSTRUCT_SOLO_SHARE = 0.04f;
    constexpr float IG_DORMANT_RING = 43.0f, IG_POOL_RING = 38.0f, IG_POOL_RADIUS = 6.0f;
    constexpr uint32 IG_WAKE_FIRST_MS = 20000, IG_WAKE_EVERY_MS = 40000, IG_WAKE_SOLO_MS = 50000;
    constexpr uint32 IG_MOLTEN_MS = 20000, IG_BRITTLE_MS = 15000, IG_SHATTERED_MS = 5000;
    constexpr float IG_MOLTEN_REACH = 6.0f, IG_MOLTEN_SHARE = 0.03f, IG_BRITTLE_LEFT = 0.04f;
    constexpr float IG_SHATTER_REACH = 8.0f, IG_SHATTER_SHARE = 0.20f;
    constexpr uint32 IG_SCORCH_FIRST_MS = 10000, IG_SCORCH_EVERY_MS = 25000, IG_SCORCH_ROAR_MS = 18000;
    constexpr uint32 IG_SCORCH_MS = 2500, IG_GROUND_MS = 45000;
    constexpr float IG_SCORCH_REACH = 12.0f, IG_SCORCH_SHARE = 0.35f, IG_GROUND_RADIUS = 7.0f;
    constexpr float IG_GROUND_SHARE = 0.05f;
    constexpr std::size_t IG_GROUNDS_MOST = 4;
    constexpr uint32 IG_JETS_FIRST_MS = 18000, IG_JETS_EVERY_MS = 30000, IG_JETS_MS = 3000;
    constexpr float IG_JET_RADIUS = 5.0f, IG_JETS_SHARE = 0.40f;
    constexpr uint8 IG_BLAST_HEAT = 3;                  // a Scorch's or Flame Jet's on a construct it catches
    constexpr uint32 IG_POT_FIRST_MS = 24000, IG_POT_EVERY_MS = 30000, IG_POT_MS = 6000;
    constexpr float IG_POT_SHARE = 0.06f;
    constexpr uint32 IG_SWIFT_MS = 240000;              // Stokin' the Furnace: down within 4 min

    // The bosses' words (each one yelled across the arena): the majors' as they enter, at each phase (the Champion's
    // weapons), at their enrage and as they fall.
    struct MajorLines
    {
        char const* Enter[2];
        char const* Phase[3];
        char const* Enrage;
        char const* Fall;
    };
    MajorLines const MAJOR_LINES[] = {
        {},
        { { "Run out the guns! The Ashfleet has come to collect its due!",
            "Ye picked the wrong ring to fight in, landlubbers. Powder's dry and so's my patience!" },
          { "Trial by Fire! Every cannon, on my mark... FIRE!", "Reload and fire again! Sink 'em where they stand!",
            "" },
          "I've sailed through worse storms than you! Stand and fight, if ye dare!",
          "The tide... turns... Remember the Ashfleet..." },
        { { "THE FORGE AWAKENS. THE COLOSSUS ENDURES.",
            "IRON DOES NOT YIELD. FLESH WILL." },
          { "CORE TEMPERATURE CRITICAL. SHATTERING.", "SECOND RUPTURE. THE CORE WILL NOT HOLD YOU BACK.", "" },
          "FORGE UNSTABLE. OVERPRESSURE IMMINENT.",
          "SYSTEMS... FAILING... THE FORGE... GROWS COLD..." },
        { { "Little flies... crawling into my web of cinders. How delicious.",
            "My children are hungry, and you smell of ash and fear." },
          { "Up, up into the dark! Let the webs burn around you!", "The storm of silk and fire returns!", "" },
          "",
          "My web... unravels..." },
        { { "The forges never sleep, and neither shall you. Feed the flames!",
            "I am the Forgewarden. Every rune here answers to me, and none leave unburned." },
          { "Overload! Every forge, every rune, FIRE!", "Again the forges roar! Burn, all of you!", "" },
          "Meltdown! Let every forge pour out!",
          "The forges... go cold..." },
        { { "Champions of the Firepit! I have bled on this sand for a hundred waves. Show me you are worthy!",
            "The crowd wants blood, and I always give the crowd what it wants!" },
          { "Let's see you stand against the Ironbreaker!", "The Ashen Glaive sings for you!",
            "Enough games. The Executioner's Blade ends this!" },
          "THE FIREPIT ANSWERS! The whole arena burns with me!",
          "You... are the champions now. The crowd... is yours..." },
        { { "So the Firepit throws me its little champions. Come closer, morsels. The brood is hungry.",
            "You stand in MY lair now. Every ember in this pit is a child of mine." },
          { "This dance bores me. The pit itself will burn for me!",
            "Kneel before your queen! My court is fire, and you stand in it!",
            "Enough games. Breathe your last, little champions!" },
          "The Firepit falls with me! ALL OF IT!",
          "The brood... will remember... this..." },
        { { "The Scourge will wash over this pit! Your bones will join my storm!",
            "Fresh bones for the tempest. Come, let me grind you to dust!" },
          { "BONE STORM!", "Rise, my spikes! Dance about me!", "The last storm comes for you all!" },
          "Nothing remains. NOTHING!",
          "The storm... falls still..." },
        { { "The floor is rotten through. Mind your feet, little things.",
            "Fresh dancers for my floor. Learn the steps, or learn the plague." },
          { "Dance!", "Dance, you filthy things.", "Across six. Back to one." },
          "The plague takes the whole floor now. Every step of it.",
          "The dance... is... over..." },
        { { "Insolent whelps! Your blood will temper the weapons used to reclaim this world!",
            "The furnace hungers. Step closer, and I will pour you into the mould." },
          { "Let the inferno consume you!", "", "" },
          "The furnace takes you all. Burn!",
          "I... have failed you, master..." },
    };
    // The ladder's bosses (BOSSES, below): each one's own words as it enters and as it falls.
    struct LadderLines
    {
        uint32 Entry;
        char const* Enter;
        char const* Fall;
    };
    LadderLines const LADDER_LINES[] = {
        { 9027, "Gorosh spins for the crowd! Step close and be cut to ribbons!",
          "The spinning... stops..." },
        { 9028, "Grizzle's hide is stone! Your blows are pebbles!",
          "Grizzle... crumbles..." },
        { 9029, "The Eviscerator has carved a hundred fools. You make a hundred and one!",
          "My blades... dulled... by you?" },
        { 9030, "Ok'thor break you! Break bones, break shields, break EVERYTHING!",
          "Ok'thor... is broken..." },
        { 9031, "The shadows hunger, and Anub'shiah feeds them your souls.",
          "The shadows... take me instead..." },
        { 9032, "Hedrum creeps... Hedrum bites... Hedrum feasts.",
          "Hedrum's web... is torn..." },
        { 9025, "The mountain rises against you! Roccor will grind you to dust!",
          "Return me... to the stone..." },
        { 9319, "Sic 'em, boys! Fresh meat for the hounds!",
          "Who's gonna feed... the dogs now...?" },
        { 9016, "BAEL'GAR... RISES... BAEL'GAR... BURNS!",
          "THE FIRE... RETURNS... TO THE DEEP..." },
        { 9033, "Soldiers of the Dark Iron, form up! These intruders die in the Firepit today!",
          "The Dark Iron legions... will avenge me..." },
        { 8983, "My creations are perfected. You will be their final test!",
          "My work... unfinished..." },
        { 9938, "None pass these flames while Magmus stands!",
          "The gate... is yours..." },
        { 9019, "Kneel before the Emperor of the Dark Iron! Your deaths will warm my throne!",
          "Ragnaros... has abandoned... me..." },
    };

    LadderLines const* LadderLinesOf(uint32 entry)
    {
        for (LadderLines const& lines : LADDER_LINES)
            if (lines.Entry == entry)
                return &lines;
        return nullptr;
    }

    bool IsCarnage(uint32 wave)
    {
        return wave == 45 || wave == 60 || wave == 75 || wave == 90 || wave == 105
            || (wave >= TIER2_FIRST_MAJOR && wave % TIER2_EVERY == 0);
    }

    uint8 MajorAt(uint32 wave)
    {
        switch (wave)
        {
            case 45: return MAJOR_CAPTAIN;
            case 60: return MAJOR_COLOSSUS;
            case 75: return MAJOR_MATRON;
            case 90: return MAJOR_WARDEN;
            case 105: return MAJOR_CYCLE[0];
            default: return wave >= TIER2_FIRST_MAJOR && IsCarnage(wave)
                ? MAJOR_CYCLE[(1 + (wave - TIER2_FIRST_MAJOR) / TIER2_EVERY) % std::size(MAJOR_CYCLE)] : MAJOR_NONE;
        }
    }

    // Two that never share the arena.
    bool Incompatible(uint8 a, uint8 b)
    {
        // Blazing Winds' burn on everyone with Necrotic's cut healing: no group heals through it.
        return (a == AFFIX_BLAZING_WINDS && b == AFFIX_NECROTIC) || (a == AFFIX_NECROTIC && b == AFFIX_BLAZING_WINDS);
    }

    // The week's order of every affix.
    std::vector<uint8> AffixRotation()
    {
        std::vector<uint8> rotation;
        for (uint8 affix = AFFIX_NONE + 1; affix < AFFIX_END; ++affix)
            rotation.push_back(affix);
        std::mt19937 week(uint32(GameTime::GetGameTime().count() / WEEK_SECONDS));
        std::shuffle(rotation.begin(), rotation.end(), week);
        return rotation;
    }

    // The affixes active at a wave: each entry the week's next that is neither active nor at odds with one, the
    // oldest leaving once four are.
    std::vector<uint8> AffixesAt(uint32 wave)
    {
        std::vector<uint8> rotation = AffixRotation();
        uint32 entered = wave >= AFFIX_FIRST ? wave / AFFIX_EVERY : 0;
        std::vector<uint8> active;
        std::size_t next = 0;
        for (uint32 e = 0; e < entered; ++e)
        {
            if (active.size() >= AFFIXES_MOST)
                active.erase(active.begin());
            for (std::size_t tries = 0; tries < rotation.size(); ++tries)
            {
                uint8 affix = rotation[next++ % rotation.size()];
                if (std::find(active.begin(), active.end(), affix) == active.end()
                    && std::none_of(active.begin(), active.end(), [affix](uint8 a) { return Incompatible(a, affix); }))
                {
                    active.push_back(affix);
                    break;
                }
            }
        }
        return active;
    }
    constexpr uint32 ERUPTION_EVERY_MS = 14000, ERUPTION_DELAY_MS = 3000, ERUPTION_TARGETS = 3;
    constexpr float ERUPTION_RADIUS = 6.0f, ERUPTION_DAMAGE = 0.3f;
    // A Hero stunned, feared or confused this short a time before a danger lands could not step out of it: spared.
    constexpr uint32 HELD_GRACE_MS = 1000;
    constexpr uint32 NOVA_EVERY_MS = 22000, NOVA_DELAY_MS = 4000;
    constexpr float NOVA_RADIUS = 12.0f, NOVA_DAMAGE = 0.5f;
    constexpr float ENRAGE_BELOW = 30.0f, ENRAGE_DAMAGE = 1.5f;
    constexpr uint32 NPC_ERUPTION = 910141;             // titan_firepit.sql: invisible, the eruptions' source
    constexpr uint32 SPELL_FIRE_NOVA = 16079;           // its look only: cast by a friendly source, it hits no one
    constexpr uint32 SPELL_ERUPTION_LOG = 11307;        // the combat log's name for an eruption's hit (Fire Nova)
    // The blows' looks (the client's own, every one a dummy: cast by a friendly source, they hit no one): explosions
    // great and small, a dust blast, a cannon's muzzle flash, and the camera's shake for the Heroes near; the
    // Ashfleet's cannonball (client-patch/patch_runes.py: the Icecrown gunship's cannonball, flying to a point).
    constexpr uint32 SPELL_EXPLOSION_HUGE = 46225, SPELL_EXPLOSION = 60081, SPELL_EXPLOSION_SMALL = 46419;
    constexpr uint32 SPELL_DUST_BLAST = 63360, SPELL_MUZZLE_FLASH = 42468;
    constexpr uint32 SPELL_SHAKE_SMALL = 47533, SPELL_SHAKE_MEDIUM = 44762;
    constexpr uint32 SPELL_CANNONBALL = 93492;
    constexpr float CANNONBALL_SPEED = 32.0f;           // yards a second (the spell's own)
    constexpr uint32 GO_ASHFLEET_CANNON = 910448, GO_POWDER_KEG = 910449;   // titan_firepit.sql
    constexpr uint8 ASHFLEET_CANNONS = 6;
    constexpr uint32 BROADSIDE_EVERY_MS = 9000;
    // His fight never lets up: lit Powder Kegs rolled in near the Heroes every 14 sec (10 in his Final Stand; two
    // among 3 or more Heroes), each blowing after a 12 sec fuse (35% within 10 yd) unless destroyed; one destroyed
    // within 8 yd of him blasts him (5% of his health) and stuns him 3 sec. Ashfleet Deckhands board from his cannons
    // every 25 sec (15 in his Final Stand), two and one more for every two more Heroes (4 at most). Stray cannon fire
    // lands about the arena every 7 sec.
    constexpr uint32 NPC_DECKHAND = 910158, NPC_POWDER_KEG = 910159;     // titan_firepit.sql
    constexpr uint32 KEG_EVERY_MS = 14000, KEG_STAND_EVERY_MS = 10000, KEG_FUSE_MS = 12000, KEG_STUN_MS = 3000;
    constexpr float KEG_RADIUS = 10.0f, KEG_SHARE = 0.35f, KEG_HEALTH = 0.5f, KEG_BOSS_RANGE = 8.0f;
    constexpr float KEG_BOSS_SHARE = 0.05f;
    constexpr uint32 DECKHANDS_EVERY_MS = 25000, DECKHANDS_STAND_EVERY_MS = 15000, STRAY_EVERY_MS = 7000;
    constexpr uint8 DECKHANDS_MOST = 4, STRAY_SHOTS = 2;

    // The Firepit Ignites (its design doc): a wave every 75 sec, or 10 sec after the last enemy dies; 20 sec after a
    // boss falls. A wave's enemies: min(24, 4 + wave / 3) + (Heroes - 1), 32 at most (the pressure is many enemies,
    // not big hits: wave 30 brings 14, wave 60 24); every 5th wave a boss (with whoever the wave before left alive),
    // the waves' timer stopped while it lives.
    constexpr uint32 COUNTDOWN_MS = 10000, WAVE_MS = 75000, BREATHER_MS = 10000, BOSS_BREATHER_MS = 20000;
    // Before a boss wave: the warning BOSS_PREP_MS ahead, the field cleared or not. A boss wave cleared with a Hero
    // standing: the fallen rise at the pit's edge with half their health and mana, protected for PROTECT_MS (ended
    // early by their own attack).
    constexpr uint32 BOSS_PREP_MS = 20000, PROTECT_MS = 5000;
    constexpr float REVIVE_SHARE = 0.5f;
    constexpr uint32 SPAWN_SPREAD_MS = 4000, TICK_MS = 1000, END_DELAY_MS = 4000, CORPSE_MS = 3000;
    constexpr uint32 WAVE_BASE = 4, WAVE_GROWTH = 3, WAVE_MOST = 24, WAVE_MOST_ALL = 32;
    // The waves' scaling, of a level-scaled dungeon enemy's (n the wave, g the Heroes in the run):
    // - health: (0.70 + S (0.05 (n - 1) + 0.0008 (n - 1)^2 + 0.003 max(0, n - 45)^2)) x 0.8 (DENSITY_HEALTH: each
    //   enemy a fifth less, for the waves are half again as many or more), times 1 + 0.8 (g - 1);
    // - damage: 1 + S (0.015 clamp(n - 30, 0, 15) + 0.02 max(0, n - 45)), times 1 + 0.1 (g - 1): the late waves'
    //   hits grow slower, their numbers carry the danger (sustained damage, not one-shots);
    // - S, the curve's steepness: 1 + 0.12 (g - 1) (a group's climbs faster: 1.48 for five).
    // Alone: gentle until wave 45 (health 3.56, damage 1.23), hard after (65: 6.7 and 1.63; 90: 14.0 and 2.13). Five
    // Heroes: wave 45 21.0 health and 1.87 damage, 65 40.5 and 2.7.
    constexpr float WAVE_HEALTH_BASE = 0.70f, WAVE_HEALTH_LINEAR = 0.05f, WAVE_HEALTH_SQUARE = 0.0008f;
    constexpr float WAVE_HEALTH_LATE = 0.003f, WAVE_DAMAGE_MID = 0.015f, WAVE_DAMAGE_LATE = 0.02f;
    constexpr float DENSITY_HEALTH = 0.8f;
    constexpr uint32 WAVE_DAMAGE_FROM = 30, WAVE_LATE_FROM = 45;
    constexpr float GROUP_HEALTH = 0.8f, GROUP_DAMAGE = 0.1f, GROUP_STEEPNESS = 0.12f;
    // Tier 2 (the Depths, past DESCENT_WAVE): the waves' enemies twice as hardy and twice as deadly as the curve
    // alone makes them.
    constexpr float TIER2_HEALTH = 2.0f, TIER2_DAMAGE = 2.0f;
    constexpr uint32 BOSS_EVERY = 5;
    // Kill Your Hundred (wave 100): a hundred of the roster's enemies (each at HUNDRED_HEALTH of the wave's health)
    // and three of the ladder's bosses (no major: the first as the wave opens, the next as a third and two thirds of
    // the Hundred fall). The field holds half again as many, the reinforcements enter every HUNDRED_REINFORCE_MS, no
    // Pressure builds, and the waves wait until all of it is down.
    constexpr uint32 HUNDRED_WAVE = 100, HUNDRED_ENEMIES = 100, HUNDRED_BOSSES = 3, HUNDRED_REINFORCE_MS = 600;
    constexpr uint32 HUNDRED_LADDER[HUNDRED_BOSSES] = { 100, 95, 85 };    // the ladder's bosses of these waves
    constexpr float HUNDRED_HEALTH = 0.5f;
    constexpr float TANK_THREAT = 500.0f, TANK_LEAD = 1.5f;        // tank priority (Prioritize)
    // The field's cap: 12 enemies alive and 5 more for each Hero (the run's own size). Those past it wait in the
    // reinforcements' queue, entering 2 sec after room opens. Pressure: the cap full 30 sec running, the enemies deal
    // 5% more, 5% more every 30 sec after, 20% at most; 10 sec under it clears it all. No one dies of it.
    constexpr uint32 MOST_ALIVE_BASE = 12, MOST_ALIVE_A_HERO = 5, REINFORCE_MS = 2000;
    constexpr uint32 PRESSURE_EVERY_MS = 30000, PRESSURE_RELIEF_MS = 10000, PRESSURE_MOST = 4;
    constexpr float PRESSURE_DAMAGE = 0.05f;
    // Roster enemies that hit far above their kind in the arena: their damage times this. The Hellfire Imp casts
    // Fireball without pause from range at random Heroes and its data carries 6 times a creature's damage (the
    // scaling's cap: 3), so a few of them shredded a Hero. The Mana Leech burns mana for damage and explodes as it
    // dies (Arcane Explosion around it): a pack killed together stacked its explosions on whoever stood there.
    struct DamageTuning
    {
        uint32 Entry;
        float Damage;
    };
    constexpr DamageTuning DAMAGE_TUNING[] = {
        { 17477, 0.5f },        // Hellfire Imp
        { 19306, 0.4f },        // Mana Leech
    };
    float TunedDamage(uint32 entry)
    {
        for (DamageTuning const& tuning : DAMAGE_TUNING)
            if (tuning.Entry == entry)
                return tuning.Damage;
        return 1.0f;
    }
    // A boss (unless the dungeon scaling already counts it one: a boss_ script or a boss's rank, with its own
    // health): waves 5-25 2.0 times the health and 1.1 times the damage of the wave's enemies, 30-40 2.2 and 1.15,
    // 45 on 2.5 and 1.2.
    float BossHealth(uint32 wave)
    {
        return wave >= 45 ? 2.5f : wave >= 30 ? 2.2f : 2.0f;
    }

    float BossDamage(uint32 wave)
    {
        return wave >= 45 ? 1.2f : wave >= 30 ? 1.15f : 1.1f;
    }

    // A boss's warned blows on the floor punish hard: their share of a Hero's health (as each is set) times 1.6 at
    // waves 5-15, 2.2 at 20-30, 2.6 at 35-45, 3.0 from 50, never more than 85% of it: from full health a Hero lives
    // through any one, but caught low (or twice) it is nearly a one-shot. A cleave of 25% is 40% at wave 10, 75% at
    // 50; a Searing Nova's 50% is 80%, then 85%.
    constexpr float BOSS_GROUND_MOST = 0.85f;

    float BossGround(uint32 wave)
    {
        return wave >= 50 ? 3.0f : wave >= 35 ? 2.6f : wave >= 20 ? 2.2f : 1.6f;
    }
    constexpr uint32 SPOILS_SECONDS = 900;
    constexpr float SPOILS_OFFSET = 6.0f;               // the run's chest, this far east of the pit
    constexpr uint8 FIREPIT_LEVEL = 10;                 // the group finder's tab opens there too
    constexpr uint32 PROPOSAL_MS = 40000;               // a group's members this long to accept
    constexpr uint32 LEADERBOARD_ROWS = 5;              // a bracket's, in .firepit leaderboard
    // The group finder's leaderboards (SendBoard): their rows, the runs read to fill them (each Hero once), and a run's
    // key: when it began (sec) times this, plus its instance's id below it.
    constexpr uint32 BOARD_ROWS = 25, BOARD_SCAN = 300;
    constexpr uint64 RUN_KEY_SPAN = 100000;
    constexpr uint32 CHECKPOINT_EVERY = 5;              // a run may start at any 5th wave its Heroes have all reached
    // The share of the run's damage a Hero takes by role (Firepit::RoleDamageTaken).
    constexpr float ROLE_DAMAGE_HEALER = 1.0f, ROLE_DAMAGE_TANK = 0.75f, ROLE_DAMAGE_DPS = 0.25f;
    constexpr uint8 BRACKETS = 4;                       // records: 1 solo, 2 duo, 3 trio, 4 a group of 4 to 10

    uint8 Bracket(uint32 groupSize)
    {
        return uint8(std::clamp<uint32>(groupSize, 1, BRACKETS));
    }

    // The roster (firepit_roster.h, tools/firepit/firepit_roster.py): a chapter of CHAPTER_WAVES waves per dungeon,
    // in leveling order, each bringing its own enemies.
    using FirepitRoster::CHAPTER_WAVES;
    constexpr std::size_t NEWEST_KINDS = 6;             // a wave's enemies come from the newest few kinds
    // The healers (they keep everything that piles up alive): one a wave at most; alive at once across the waves,
    // one to wave 15, two after. Casters (mages and paladins: those that cast at the Heroes) alive at once: 1 to
    // wave 30, 2 after (a pick past a cap becomes a fighter of the wave's).
    constexpr uint32 HEALERS_A_WAVE = 1;
    uint32 MostHealers(uint32 wave)
    {
        return wave <= 15 ? 1 : 2;
    }

    uint32 MostRanged(uint32 wave)
    {
        return wave <= 30 ? 1 : 2;
    }

    // The Enemy Forces tracker's roles: one an enemy, given at its spawn.
    enum ForceRole : uint8 { FORCE_MELEE, FORCE_RANGED, FORCE_HEALER, FORCE_BOSS, FORCE_OTHER, FORCE_ROLES };

    bool IsHealer(uint32 entry);
    uint8 RoleOf(uint32 entry, bool boss)
    {
        if (boss)
            return FORCE_BOSS;
        if (IsHealer(entry))
            return FORCE_HEALER;
        CreatureTemplate const* info = sObjectMgr->GetCreatureTemplate(entry);
        if (!info)
            return FORCE_OTHER;
        // FORCE_RANGED: the casters (the tracker's wand), held few by MostRanged.
        return info->unit_class == CLASS_MAGE || info->unit_class == CLASS_PALADIN ? FORCE_RANGED : FORCE_MELEE;
    }

    // How the Enemy Forces tracker shows an enemy (its icon: a skull, a shield, a sword, a bow, a wand, a cross): a
    // boss; a healer; a caster (a mana user: its class a paladin's or a mage's); a ranged fighter (a bow, gun,
    // crossbow or thrown weapon in its ranged slot); a tank (a shield in its off hand, or four times the health);
    // else a melee fighter.
    enum ForceLook : uint8 { LOOK_BOSS, LOOK_TANK, LOOK_MELEE, LOOK_RANGED, LOOK_CASTER, LOOK_HEALER, LOOKS };
    constexpr float TANK_HEALTH = 4.0f;

    uint8 LookOf(uint32 entry, bool boss)
    {
        if (boss)
            return LOOK_BOSS;
        if (IsHealer(entry))
            return LOOK_HEALER;
        CreatureTemplate const* info = sObjectMgr->GetCreatureTemplate(entry);
        if (!info)
            return LOOK_MELEE;
        if (info->unit_class == CLASS_MAGE || info->unit_class == CLASS_PALADIN)
            return LOOK_CASTER;
        int8 id = 1;
        EquipmentInfo const* gear = sObjectMgr->GetEquipmentInfo(entry, id);
        ItemEntry const* offHand = gear ? sItemStore.LookupEntry(gear->ItemEntry[1]) : nullptr;
        ItemEntry const* ranged = gear ? sItemStore.LookupEntry(gear->ItemEntry[2]) : nullptr;
        if (ranged && ranged->ClassID == ITEM_CLASS_WEAPON && (ranged->SubclassID == ITEM_SUBCLASS_WEAPON_BOW
            || ranged->SubclassID == ITEM_SUBCLASS_WEAPON_GUN || ranged->SubclassID == ITEM_SUBCLASS_WEAPON_CROSSBOW
            || ranged->SubclassID == ITEM_SUBCLASS_WEAPON_THROWN))
            return LOOK_RANGED;
        if ((offHand && offHand->InventoryType == INVTYPE_SHIELD) || info->ModHealth >= TANK_HEALTH)
            return LOOK_TANK;
        return LOOK_MELEE;
    }

    // The Spectators: the stands' seats (Trial of the Champion's own spectators'), a cosmetic crowd dressed as the
    // roster's enemies, cheering as the run goes; never fighting, never counted, never in the way.
    constexpr uint32 NPC_SPECTATOR = 910156;            // titan_firepit.sql
    Position const SEATS[] = {
        { 733.8f, 545.2f, 442.1f, 1.41f }, { 731.0f, 552.7f, 438.8f, 1.34f }, { 734.4f, 560.2f, 435.5f, 1.38f },
        { 726.4f, 557.2f, 437.0f, 1.26f }, { 709.6f, 570.1f, 435.5f, 0.94f }, { 712.9f, 563.2f, 437.0f, 1.03f },
        { 714.3f, 553.7f, 440.2f, 1.12f }, { 700.3f, 559.2f, 442.1f, 0.93f }, { 718.9f, 564.1f, 435.5f, 1.12f },
        { 722.0f, 548.2f, 442.1f, 1.24f }, { 718.4f, 555.9f, 438.8f, 1.15f }, { 725.7f, 560.8f, 435.5f, 1.24f },
        { 697.2f, 583.9f, 435.5f, 0.63f }, { 689.6f, 582.8f, 438.8f, 0.56f }, { 696.3f, 577.5f, 437.0f, 0.70f },
        { 682.9f, 586.2f, 440.2f, 0.47f }, { 688.0f, 573.9f, 442.1f, 0.66f }, { 699.0f, 654.9f, 435.5f, 5.53f },
        { 693.6f, 654.9f, 437.0f, 5.60f }, { 690.5f, 661.7f, 440.2f, 5.55f }, { 684.1f, 656.7f, 442.1f, 5.69f },
        { 686.9f, 650.8f, 438.8f, 5.76f }, { 677.2f, 640.7f, 442.1f, 6.00f }, { 689.4f, 639.3f, 435.5f, 5.95f },
        { 680.0f, 648.9f, 440.2f, 5.86f }, { 686.4f, 643.4f, 437.0f, 5.88f }, { 692.4f, 644.9f, 435.5f, 5.83f },
        { 770.0f, 547.9f, 442.1f, 1.80f }, { 761.2f, 549.1f, 440.2f, 1.59f }, { 764.1f, 553.4f, 438.8f, 1.87f },
        { 675.3f, 590.0f, 442.1f, 0.38f }, { 675.1f, 597.7f, 442.1f, 0.28f }, { 692.9f, 590.6f, 435.5f, 0.47f },
        { 689.6f, 598.0f, 435.5f, 0.33f }, { 685.0f, 591.0f, 438.8f, 0.42f }, { 780.0f, 550.7f, 442.1f, 2.06f },
        { 773.5f, 555.5f, 438.8f, 1.95f }, { 688.0f, 629.6f, 435.5f, 6.20f }, { 688.7f, 604.7f, 435.5f, 0.21f },
        { 678.0f, 634.1f, 440.2f, 5.78f }, { 680.6f, 604.0f, 438.8f, 0.19f }, { 685.1f, 600.4f, 437.0f, 0.28f },
        { 685.1f, 634.4f, 437.0f, 6.09f }, { 806.5f, 574.6f, 442.1f, 2.50f }, { 799.2f, 575.2f, 438.8f, 2.37f },
        { 790.6f, 559.3f, 442.1f, 2.41f }, { 813.5f, 644.9f, 440.3f, 3.49f }, { 818.5f, 640.6f, 442.1f, 3.39f },
        { 813.3f, 650.7f, 442.1f, 3.49f }, { 813.6f, 587.6f, 442.1f, 2.71f }, { 814.3f, 597.8f, 440.3f, 2.90f },
        { 808.9f, 586.0f, 440.3f, 2.64f }, { 818.2f, 607.1f, 440.2f, 2.95f }, { 818.1f, 627.0f, 440.2f, 3.28f },
        { 810.6f, 659.8f, 442.1f, 3.68f }, { 800.2f, 660.7f, 438.8f, 3.82f }, { 805.5f, 648.7f, 436.9f, 3.51f },
        { 696.4f, 653.6f, 435.5f, 5.53f }, { 697.1f, 583.1f, 435.5f, 0.63f }, { 689.2f, 597.0f, 435.5f, 0.35f },
        { 687.8f, 617.6f, 435.5f, 1.59f }, { 687.2f, 618.1f, 435.5f, 0.00f }, { 690.6f, 642.0f, 435.5f, 5.88f },
    };

    bool IsHealer(uint32 entry)
    {
        for (FirepitRoster::Kind const& kind : FirepitRoster::KINDS)
            if (kind.Entry == entry)
                return kind.Healer;
        return false;
    }

    // The bosses, one every 5th wave in turn: the Arena's six (Blackrock Depths' old ladder), then the Depths' own;
    // then around again.
    uint32 const BOSSES[] = {
        9027,   // Gorosh the Dervish
        9028,   // Grizzle
        9029,   // Eviscerator
        9030,   // Ok'thor the Breaker
        9031,   // Anub'shiah
        9032,   // Hedrum the Creeper
        9025,   // Lord Roccor
        9319,   // Houndmaster Grebmar
        9016,   // Bael'Gar
        9033,   // General Angerforge
        8983,   // Golem Lord Argelmach
        9938,   // Magmus
        9019,   // Emperor Dagran Thaurissan
    };

    // A Firepit enemy's own: its multipliers, its wave, whether it is a boss.
    struct Enemy : DataMap::Base
    {
        float health = 1.0f;
        float damage = 1.0f;
        float pressure = 1.0f;                      // Pressure's 5% a stack
        uint32 wave = 0;
        bool boss = false;
        uint8 role = 0;                             // the waves' mix (FORCE_*: healers and casters kept few)
        uint8 look = LOOK_MELEE;                    // the Enemy Forces tracker's icon (LOOK_*)
        bool scripted = false;                      // Onyxia's adds: moved by her script, not sent into the fight
        bool hundred = false;                       // one of Kill Your Hundred's hundred
    };

    struct Carry;

    // What the Keeper (or .firepit start) sets up for a run: who goes in, from which wave, and where each came from.
    // A run gone down into the Depths: what it carries from the Firepit above (its records, spoils earned, counts).
    struct Setup
    {
        std::vector<ObjectGuid> players;
        std::unordered_map<ObjectGuid, WorldLocation> homes;
        uint32 startWave = 1;
        std::shared_ptr<Carry> carry;
    };

    // Shared with the core's hooks (any thread): the runs being set up, who goes where, the Firepit's instances.
    std::mutex registryLock;
    std::unordered_map<uint32, Setup> setups;
    std::unordered_map<ObjectGuid, uint32> destinations;
    std::unordered_set<uint32> firepits;
    std::vector<std::pair<ObjectGuid, uint32>> unbinds;    // players who left a run: their bind to it to drop
    std::vector<Setup> descents;                        // runs going down into the Depths (opened on the world's)
    // The group finder tab's requests (from any map's thread), answered on the world's (titan_firepit_world).
    std::vector<std::pair<ObjectGuid, std::string>> requests;

    // The core's one hook, shared with the test raid (firepit_raid.cpp: its Icecrown Citadel) and Onyxia's Lair's.
    uint32 Destination(Player* player, uint32 mapId)
    {
        if (!IsFirepitMap(mapId))
        {
            if (uint32 instanceId = FirepitRaid::Destination(player, mapId))
                return instanceId;
            return OnyxiaRaid::Destination(player, mapId);
        }
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(player->GetGUID());
        return destination != destinations.end() ? destination->second : 0;
    }

    // No gear wear in the Firepit (deaths and hits alike): the core's hook (InstanceOverride::KeepsDurability).
    bool KeepsDurability(Player* player)
    {
        return IsFirepitMap(player->GetMapId());
    }

    uint32 MaxPlayers(uint32 instanceId)
    {
        {
            std::lock_guard guard(registryLock);
            if (firepits.count(instanceId))
                return MOST_PLAYERS;
        }
        if (uint32 most = FirepitRaid::MaxPlayers(instanceId))
            return most;
        return OnyxiaRaid::MaxPlayers(instanceId);
    }

    void SendAddon(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    // No commas or tabs in a name sent to the addon.
    std::string Clean(std::string text)
    {
        std::replace(text.begin(), text.end(), ',', ' ');
        std::replace(text.begin(), text.end(), '\t', ' ');
        return text;
    }

    float Steepness(uint32 group)
    {
        return 1.0f + GROUP_STEEPNESS * float(std::max<uint32>(group, 1) - 1);
    }

    // The wave's enemies' health, for a run of `group` Heroes.
    float WaveHealth(uint32 wave, uint32 group)
    {
        float n = float(std::max<uint32>(wave, 1) - 1);
        float late = float(wave > WAVE_LATE_FROM ? wave - WAVE_LATE_FROM : 0);
        float curve = WAVE_HEALTH_LINEAR * n + WAVE_HEALTH_SQUARE * n * n + WAVE_HEALTH_LATE * late * late;
        return (WAVE_HEALTH_BASE + Steepness(group) * curve) * DENSITY_HEALTH
            * (1.0f + GROUP_HEALTH * float(std::max<uint32>(group, 1) - 1))
            * (wave > DESCENT_WAVE ? TIER2_HEALTH : 1.0f);
    }

    // The wave's enemies' damage, for a run of `group` Heroes.
    float WaveDamage(uint32 wave, uint32 group)
    {
        float mid = float(std::min<uint32>(wave > WAVE_DAMAGE_FROM ? wave - WAVE_DAMAGE_FROM : 0,
            WAVE_LATE_FROM - WAVE_DAMAGE_FROM));
        float late = float(wave > WAVE_LATE_FROM ? wave - WAVE_LATE_FROM : 0);
        return (1.0f + Steepness(group) * (WAVE_DAMAGE_MID * mid + WAVE_DAMAGE_LATE * late))
            * (1.0f + GROUP_DAMAGE * float(std::max<uint32>(group, 1) - 1))
            * (wave > DESCENT_WAVE ? TIER2_DAMAGE : 1.0f);
    }

    // One Hero's run.
    struct Record
    {
        std::string name;
        uint8 level = 1;
        uint32 peakWave = 0, peakAlive = 0, mostAlive = 0;
        uint32 kills = 0, bossKills = 0, deaths = 0, deathWave = 0, resurrections = 0, loot = 0;
        std::vector<uint32> lootWaves;              // the waves each piece was earned at
        uint32 sparks = 0;                          // Ember Sparks earned and not yet paid (the chest, or mailed)
        uint64 damage = 0, healing = 0, taken = 0;
        uint32 biggestHit = 0, biggestTaken = 0;
        std::string killer;
        bool down = false;
        bool left = false;
    };

    // Ember Sparks (the account currency): each wave cleared, each boss killed, for every Hero in the run then; paid
    // from the run's chest, or by mail to one who leaves without taking them.
    constexpr uint32 SPARKS_PER_WAVE = 25, SPARKS_PER_BOSS = 200;

    // What a run takes down into the Depths.
    struct Carry
    {
        std::map<ObjectGuid, Record> records;
        uint32 runMs = 0, kills = 0, clearedWave = 0, bossesDown = 0, majorsDown = 0, whelpsDown = 0;
        uint32 startWave = 1;                       // the wave the run began at, above
        uint64 runKey = 0;                          // its leaderboard rows' (titan_firepit_runs)
    };

    // The Firepit's fall (after wave 105): the scene's length, when the Heroes are thrown up, how high they come in
    // over the Depths (falling slowly into it), and how long the old instance waits for them to have gone.
    constexpr uint32 DESCENT_CRACKS = 7, DESCENT_CRACK_MS = 1000, DESCENT_THROW_MS = 8000, DESCENT_GO_MS = 9500;
    constexpr uint32 DESCENT_WAIT_MS = 30000, DEPTHS_COUNTDOWN_MS = 15000;
    constexpr float DESCENT_CRACK_STEP = 7.0f, DESCENT_DROP = 14.0f;
    constexpr uint32 SPELL_SLOW_FALL = 130;

    struct Spawn
    {
        uint32 entry;
        bool boss;
        uint32 dueMs;
        uint32 wave = 0;                            // the wave it belongs to (0: the current one)
    };

    // A boss's mechanics' timers, and a blast on its way (a warning on the floor, then the hit).
    struct BossState
    {
        uint32 eruptMs;
        uint32 novaMs;
        bool enraged;
    };
    // A blast's timer waiting to be laid: its object (of its wind-up's 48) and where, at what size.
    struct TimerSpot
    {
        uint32 entry;
        Position at;
        float facing, scale;
        bool line = false;                              // a long line's (entry: its length's index)
    };
    struct Blast
    {
        ObjectGuid source;                              // the boss
        ObjectGuid marker;                              // the warning on the floor
        Position at;
        float radius = 0.0f;
        float share = 0.0f;                             // of each Hero's max health
        uint32 ms = 0;
        bool nova = false;                              // at the boss as it goes off
        bool pool = false;                              // Molten Ground: a burning pool where it went off
        uint8 shape = 0;                                // SHAPE_* (0: a circle of radius at `at`)
        float facing = 0.0f, inner = 0.0f, length = 0.0f, halfArc = 0.0f;
        bool physical = false;                          // a Physical blow, else Fire
        bool release = false;                           // its boss let go of its wind-up as it lands
        bool harmless = false;                          // a warning only (a route previewed): it strikes no one
        std::vector<ObjectGuid> markers;                // its decals (deleted as it lands)
        std::vector<TimerSpot> timers;                  // its timers (LayTimers), till they are laid
        uint8 timerWindUp = 0;                          // its timers' TIMER_WIND_UPS_MS index
        uint32 total = 0;                               // its warning's ms in all
        uint8 colour = 0;                               // its decals' DecalColour
        int8 style = -1;                                // its decals' DecalStyle (STYLE_AUTO: StyleOf)
        uint8 cannon = 0;                               // the Ashfleet's cannon that fires it (its index + 1)
        ObjectGuid keg;                                 // a Powder Keg's fuse (destroyed: no blast)
        float poolRadius = 0.0f;                        // with pool: the pool's reach (0: the blast's)
        bool launched = false;                          // its cannonball on its way
        uint8 affix = 0;                                // a world affix's (Affix): its own effect as it lands
        uint32 log = 0;                                 // the combat log's spell (0: the eruption's)
        bool exact = false;                             // its share as set (no BossGround)
        bool minor = false;                             // an enemy's (Ground Slam): not a major danger (Spaced)
        bool brittle = false;                           // the Colossus's Ironbreaker: Brittle, twice on the Brittle
        float soak = 0.0f;                              // a soak: this share split among everyone in it
        char const* soakName = "the Forge Hammer";      // a soak's name, its share told as it lands
        uint32 volley = 0;                              // Molten Eruption's rings of one call (one hit a Hero)
        bool knock = false;                             // knocks those it strikes away from where it lands
        bool full = false;                              // its share whole, no role's cut (Onyxia's)
        bool charred = false;                           // a stack of Charred Flesh on those it strikes (Onyxia's)
        bool forgePool = false;                         // a Molten Bolt's: burning ground for the rest of the fight
        uint8 control = CONTROL_NONE;                   // a roster spell's control (ControlCast): only that, landing
        uint32 controlMs = 0;                           // its stun's or silence's length
        uint8 chain = 0;                                // Rupture: the sections still to erupt after this one
        float chainTurn = 0.0f;                         // Rupture: the way round they go (1 or -1)
    };

    struct Tether                                       // Soul Tethers: two Heroes, till run ms `until`
    {
        ObjectGuid a, b;
        uint32 until = 0;
    };

    struct Web                                          // the Cinder Matron's web line
    {
        Position center;
        float angle = 0.0f;
        ObjectGuid anchor;
        std::vector<ObjectGuid> markers;
        uint32 activeAt = 0, until = 0;                 // run ms
    };

    struct Major                                        // a major boss's encounter
    {
        ObjectGuid guid;
        uint8 kind = 0;
        uint32 t1 = 0, t2 = 0, t3 = 0, t4 = 0;          // its abilities' timers
        std::vector<uint8> thresholds;                  // health % its phases (or weapons) come at
        std::vector<uint8> queued;                      // crossed, waiting for the running one to end
        uint8 phase = 0, step = 0, enrageAt = 0, weapon = 0, phaseCount = 0;
        uint32 phaseMs = 0, stepMs = 0, exposedUntil = 0, edgeAt = 0;
        bool enraged = false, enragePending = false, side = false;
        float taken = 1.0f;
        std::vector<ObjectGuid> edgeMarkers;
        std::vector<ObjectGuid> props;                  // its dressing (the Ashfleet's cannons and kegs)
        std::vector<Position> cannons;                  // the Ashfleet's muzzles
        std::vector<ObjectGuid> kegs;                   // the Ashfleet's lit Powder Kegs
        uint32 kegMs = 0, deckhandMs = 0, strayMs = 0, stunUntil = 0;
        // The Colossus's: its other timers, the fight's length, its shockwaves' next band, its burning edge, its Slag
        // Cores, its Brittle Heroes (run ms each one's ends).
        uint32 heatMs = 0, hammerMs = 0, conduitMs = 0, shockMs = 0, edgeMs = 0, fightMs = 0;
        uint8 shockBand = 0;
        float edgeRadius = 0.0f;
        uint32 ventsMs = 0, ventsUntil = 0, ventsActiveAt = 0, ventsRunUntil = 0;   // run ms (but ventsMs)
        uint32 ventsCheckMs = 0;
        bool ventsRunning = false;
        float ventsAngle = 0.0f;                        // the first wall's angle
        std::vector<ObjectGuid> ventMarkers;            // the walls' burning markers
        std::vector<ObjectGuid> cores;
        std::map<ObjectGuid, uint32> brittle;
        // Onyxia's: her clock (fightMs), her eggs, her adds' scripts, the floor's fires, the sequence running and its
        // bait, her rotation, the tracker's lines.
        struct Add
        {
            ObjectGuid guid;
            uint8 kind = 0, side = 0;                   // ADD_*; the gate it came in by
            uint32 cleaveMs = 0;
            bool cleaving = false;
            Blast cleave;
        };
        struct Fire
        {
            Blast shape;                                // where it burns (InShape)
            float gap = 0.0f;                           // a ring's gaps: their half-width across the gates' lane
            int8 gapSide = -1;                          // -1: both, 0: West, 1: East
            uint32 until = 0;                           // run ms (0: until cleared)
            uint8 tag = 0;                              // FIRE_*: what clears it
            std::vector<ObjectGuid> markers;
        };
        std::vector<ObjectGuid> eggs;
        std::vector<Add> adds;
        std::vector<Fire> fires;
        bool laid = false, airborne = false, falls = false, danceDone = false, lastGuard = false, anchored = false;
        uint8 size = 1, seq = 0, seqStep = 0, gatesDone = 0, flightsDone = 0, ringsDone = 0, doublesDone = 0;
        uint8 ringGuards = 0, gateNeed = 2, ringSide = 0, nextSide = 0, burnSide = 0, pocket = 0, lane = 0;
        uint32 seqStart = 0, seqAt = 0, baitLockAt = 0, biteMs = 0, sweepMs = 0, buffetMs = 0, fireTickMs = 0;
        uint32 addMs = 0, eggMs = 0, spitMs = 0, anchorBy = 0;
        uint8 commandersDone = 0, command = 0;          // Brood Command: commanders alive
        uint8 lastLane = 0xFF, danceSafe = 0;           // the last Searing Dive's lane; the dance's safe strip
        int8 danceDir = 1;
        Position passTo;                                // the end of the lane she dives down
        ObjectGuid mark, lastMark;
        std::vector<Position> pads;
        std::vector<uint8> padLanes, padSides;          // each pad's lane, its side
        std::vector<ObjectGuid> padMarkers, pocketMarkers, seqMarkers;
        std::map<ObjectGuid, uint8> scorched;           // Scorched Armor: her swings left at each Hero
        std::string markText;
        std::array<std::string, 4> status;              // the tracker's lines last sent
        uint32 touched = 0;                             // eggs stepped on (Walking on Eggshells: none)
        bool breathHit = false;                         // anyone caught in a Deep Breath (Holding Your Breath)
        bool forgeHit = false;                          // anyone struck by a Forgewarden's beam (Perfect Forge)
        // Lord Marrowgar's (fightMs his clock, and Onyxia's phase, sequence, bait, pads, marks, tracker and size):
        // his Bone Spikes (on the floor, or risen into orbit about him), the Heroes they hold, his Coldflame (seams,
        // branches, trails, the burning ring), his rotation, the charge in flight.
        struct Spike
        {
            ObjectGuid guid;
            Position at;
            bool orbit = false;
            float angle = 0.0f;                         // in orbit: its angle at orbitStart
        };
        struct Impale
        {
            ObjectGuid hero, spike;
            uint32 until = 0, offerAt = 0;              // fightMs: the root's end; Break Free offered from
            bool offered = false;
        };
        struct Cold
        {
            Blast shape;                                // where it burns (InShape)
            uint8 kind = 0;                             // COLD_*
            uint32 igniteAt = 0, until = 0, lookMs = 0;  // fightMs; the flames' next cast
            bool lit = false;
            float gapHalf = 0.0f, gapFacing = 0.0f;     // the burning ring's crossing: along its line from the middle
            std::vector<ObjectGuid> markers, flames;
        };
        std::vector<Spike> spikes;
        std::vector<Impale> impales;
        std::vector<Cold> colds;
        std::map<ObjectGuid, uint32> orbitHit;          // fightMs each Hero's orbit touch may come again
        Blast slice;
        uint32 sliceMs = 0, spikeMs = 0, coldMs = 0, creepMs = 0, sliceAt = 0, sliceUntil = 0, walkUntil = 0;
        uint32 orbitStart = 0, orbitLiveAt = 0, chargeUntil = 0, recoverUntil = 0, nextSeqAt = 0;
        bool creeping = false, demoDone = false, scripted = false, charging = false, chargeTrail = false;
        bool walking = false, orbiting = false;
        uint8 stormsDone = 0, risingsDone = 0, lastsDone = 0, charges = 0, padAt = 0, route = 0, route2 = 0;
        float chargeShare = 0.0f;
        Position chargeFrom, chargeTo, chargeLast;
        std::vector<ObjectGuid> chargeStruck, routeMarkers;
        ObjectGuid mark2;                               // the Last Bone Storm's second bait (with a group)
        std::vector<std::pair<Position, uint32>> erupting;     // Bone Spikes to come: where, fightMs
        uint32 holdUntil = 0, orbitMoveMs = 0;          // alone: an Impaled Hero's window kept through the rise
        float chargeHalf = 0.0f;                        // the charge in flight's reach either side of his line
        uint8 calcified = 0, risen = 0;                 // Calcified Bone's stacks; Risen Skeletons that reached him
        uint32 risenMs = 0, risenStepMs = 0;
        std::vector<ObjectGuid> skeletons;              // Risen Bones walking to him
        // Heigan the Unclean's: his puddles, clutches and adds, the dance in step.
        struct HgPuddle
        {
            Position at;
            std::vector<ObjectGuid> markers;
        };
        struct HgAdd
        {
            ObjectGuid guid, target;
            uint8 kind = 0;                             // HgAddKind
            uint32 actMs = 0, stepMs = 0;               // its next slam or cast; its next step
            uint32 standUntil = 0;                      // fightMs: planted (0 with untilErupt), or standing after
            bool planted = false, untilErupt = false;   // a Sludgeguard's slam, held till the next eruption
            bool casting = false, spoiled = false;      // a Plague Attendant's Spoil the Floor
            bool escort = false;                        // The Last Dance's Sludgeguard: the eruptions spare it
            uint32 slamAt = 0;                          // fightMs its slam lands
            Blast slam;
        };
        std::vector<HgPuddle> puddles;
        std::vector<ObjectGuid> clutches, platformMarkers, safeMarkers;
        std::vector<HgAdd> hgAdds;
        std::vector<uint8> steps;                       // the dance's safe sections in turn
        std::vector<std::pair<ObjectGuid, uint32>> brands;  // Plague Brand: the marked, fightMs its puddle forms
        uint8 dance = 0, beat = 0, dancesDone = 0;      // HgDance; the step its beat leads to
        uint32 beatAt = 0, beatMs = 0, floorUntil = 0, hgBrandMs = 0, hgRuptureMs = 0, ruptureAt = 0;
        uint32 sludgeMs = 0, attendantMs = 0, grubsMs = 0, hgStepMs = 0, cloudMs = 0;
        bool dancing = false, lastDanceDue = false, lastDone = false, caught = false, attendantDue = false;
        Blast rupture;
        // Ignis the Furnace Master's: his Iron Constructs (dormant and awake), his Scorched Ground, the Coolant Pools,
        // his Scorch and Flame Jets to land, the Hero in his Slag Pot.
        struct IgConstruct
        {
            ObjectGuid guid;
            bool awake = false;
            uint8 heat = 0;
            uint32 moltenUntil = 0, brittleUntil = 0;   // fightMs
            uint32 health = 0;                          // Brittle: its health before, given back if it lives
            Position at;                                // where it last stood (a Shatter's, if its corpse is gone)
        };
        struct IgGround
        {
            Position at;
            uint32 until = 0;                           // fightMs
            std::vector<ObjectGuid> markers;
        };
        std::vector<IgConstruct> constructs;
        std::vector<IgGround> grounds;
        std::vector<Position> coolant, jetSpots;
        std::vector<ObjectGuid> coolantMarkers;
        ObjectGuid potted;
        uint32 potUntil = 0, igWakeMs = 0, igScorchMs = 0, igJetsMs = 0, igPotMs = 0, scorchAt = 0, jetsAt = 0;
        uint32 igSecondMs = 0, lastShatter = 0;
        uint8 strength = 0;                             // Strength of the Creator's stacks: constructs awake
        bool roaring = false, shatteredTwo = false;     // The Furnace Roars; two Shattered within 5 sec (Shattered)
        Blast scorch;
    };

    struct Fx                                           // a look to come (run ms), and the shake of those near
    {
        Position at;
        uint32 spell = 0, due = 0, shake = 0;
        float shakeRange = 0.0f;
    };

    struct Ghost                                        // Vengeful: a ghost fixed on a Hero, till run ms `until`
    {
        ObjectGuid ghost, target;
        uint32 until = 0;
    };

    struct Mark                                         // a Hero an affix singles out (Molten Ground, Burning Trail)
    {
        ObjectGuid hero;
        uint8 affix = 0;
        uint32 until = 0;                               // run ms its mark ends (Molten Ground's pool forms)
    };

    struct Storm                                        // Inferno's firestorm, Stampede's war beast: along its
    {                                                   // marked path from run ms `startAt`
        Position from;
        float facing = 0.0f, length = 0.0f;
        uint32 startAt = 0, lookMs = 0;
        uint8 affix = 0;
        float halfWidth = 0.0f, depth = 0.0f;           // what it strikes: across its path, and along it
        float speed = 0.0f, share = 0.0f, knock = 0.0f, last = 0.0f;   // last: how far it had come
        bool physical = false, running = false;
        ObjectGuid beast;                               // Stampede's
        std::set<ObjectGuid> struck;                    // the Heroes it has hit (once each)
        std::vector<ObjectGuid> markers;                // its path
    };

    // A danger's shape: a circle, a cone before its source, a line, a ring, half the arena, or a third of it.
    enum : uint8 { SHAPE_CIRCLE, SHAPE_CONE, SHAPE_LINE, SHAPE_RING, SHAPE_HALF, SHAPE_SECTOR };

    enum : uint8 { POOL_PLAIN, POOL_MOLTEN, POOL_TRAIL, POOL_CRATER };
    struct Pool                                         // burning ground (Molten Ground, trails, craters, blasts')
    {
        Position at;
        std::vector<ObjectGuid> markers;                // its decal
        uint32 until = 0;                               // run ms
        float radius = 0.0f, share = 0.0f;              // its reach, its burn a second
        bool lasting = false;                           // the Forgewarden's (FORGE_POOLS_MOST of its own)
        uint8 kind = POOL_PLAIN;                        // POOL_*: each affix's capped on its own
    };

    struct Brand                                        // the Forgewarden's Searing Brand on a Hero
    {
        ObjectGuid hero;
        Position at;                                    // where it struck (solo: the place to leave)
        uint32 left = 0, apartMs = 0, burned = 0;       // burned: its seconds so far (it burns harder each)
    };

    struct Hazard                                       // ground burning a while in a blast's shape (Eruption's
    {                                                   // quarter, Flame Jets' streams)
        Blast shape;                                    // where (InShape at `at`), its decals in shape.markers
        Position at;
        uint32 until = 0;                               // run ms
        float share = 0.0f;                             // a second
        uint32 log = 0;
    };

    enum class Phase : uint8
    {
        WAITING,        // for the first Hero
        COUNTDOWN,      // the others coming in
        RUNNING,
        ENDING,         // the last one fell
        DONE,
        DESCENT,        // wave 105 cleared: the Firepit's floor gives way (the scene)
        DESCENDED,      // the run gone on in the Depths: this instance waits to be emptied
    };
}

// Fireforged gear (firepit_gear.h, tools/scaling/firepit_gear.py): each spoil made for the Hero who earned it. The
// slot: one of their weakest (the lowest item levels worn, an empty slot lowest), among the slots their role uses. The
// piece: the same kind as what is worn there (its armor type, its weapon kind), else their role's. Its item level: what
// is worn there (at least a dungeon piece of their level's; an heirloom counts as one) plus FIREFORGED_MARGIN, or
// FIREFORGED_SHARE of it if more, rounded up to a tier, but never past the cap their level and the run's depth set
// (FIREFORGED_CAP_*) and the tier's (Tier 1's at most 120; Tier 2's climbing to 180 by its last wave, 210): the
// spoils follow the Hero's level, not an endless climb on their own. Its stats: one of their role's stat mixes (a
// caster never strength, a fighter never intellect), the Firepit's own (Tier 2's a quarter more). An Epic one may
// have sockets (SOCKET_ONE_IN, SOCKETS_TWO_IN: one of the layouts for that many, red, yellow or blue; a head's first
// a meta socket), and one in TITANFORGED_IN is Titanforged: one of its stats x 1.35 (a suffix of its own, the client
// shows it in green), one in THIRD_SOCKET_IN of those with three sockets.
namespace
{
    constexpr uint32 FIREFORGED_MARGIN = 9;             // item levels (three tiers)
    constexpr float FIREFORGED_SHARE = 0.12f;
    constexpr uint32 DUNGEON_OVER_LEVEL = 20;           // a dungeon piece's item level over its level (dungeon_loot)
    // The most a spoil may be: the Hero's level + 30 (wave 15's), 3 more for each spoils wave past it to 105, 6 for
    // each in Tier 2 (IsLootWave); and never past the tier's (TierCap).
    constexpr uint32 FIREFORGED_CAP_OVER_LEVEL = 30, FIREFORGED_CAP_A_LOOT_WAVE = 3, FIREFORGED_CAP_A_TIER2_WAVE = 6;
    // Sockets on an Epic spoil: one in SOCKET_ONE_IN has one, one in SOCKETS_TWO_IN two (rolled first); a
    // Titanforged one has three one time in THIRD_SOCKET_IN.
    constexpr uint32 SOCKET_ONE_IN = 6, SOCKETS_TWO_IN = 25, THIRD_SOCKET_IN = 7;     // ~80% none, ~16% one, 4% two
    constexpr uint32 WEAKEST_SLOTS = 3;                 // the spoil's slot is one of the Hero's this many weakest
    constexpr uint32 TITANFORGED_IN = 200;
    constexpr uint32 TIER_SET_ONE_IN = 5;               // an Epic armor spoil: its tier set piece instead
    constexpr uint32 EPIC_FROM = 45;                    // Rare below (The Firepit Ignites)
    constexpr EnchantmentSlot MODIFIER_SLOTS[] = { EnchantmentSlot(PROP_ENCHANTMENT_SLOT_0 + 3),
        EnchantmentSlot(PROP_ENCHANTMENT_SLOT_0 + 4) };

    using namespace FirepitGear;

    struct Spoil
    {
        uint32 entry;
        int32 randomPropertyId;                         // the suffix (negative: a random suffix)
        bool titanforged;
        std::vector<uint32> modifiers;                  // enchantments, MODIFIER_SLOTS in order
    };

    enum Primary : uint8 { PRIMARY_STRENGTH, PRIMARY_AGILITY, PRIMARY_INTELLECT };

    Primary PrimaryOf(Player* player)
    {
        float strength = player->GetStat(STAT_STRENGTH), agility = player->GetStat(STAT_AGILITY);
        float intellect = player->GetStat(STAT_INTELLECT);
        if (intellect >= strength && intellect >= agility)
            return PRIMARY_INTELLECT;
        return agility > strength ? PRIMARY_AGILITY : PRIMARY_STRENGTH;
    }

    // The Hero's kind of fighter: their role (the Classless window's), and for the roles both sides play, its main
    // stat (an agility tank, a strength or agility fighter, a caster or a hunter at range): by the abilities they know
    // for the role (Wildcard::GearStatOf; a caster in a fighter's old gear is still a caster), else their strongest.
    struct Profile
    {
        Wildcard::Role role;
        Primary primary;
    };

    Profile ProfileOf(Player* player)
    {
        Profile profile{ Wildcard::GetRole(player), PrimaryOf(player) };
        switch (Wildcard::GearStatOf(player))
        {
            case Wildcard::GEAR_STAT_STRENGTH: profile.primary = PRIMARY_STRENGTH; break;
            case Wildcard::GEAR_STAT_AGILITY: profile.primary = PRIMARY_AGILITY; break;
            case Wildcard::GEAR_STAT_INTELLECT: profile.primary = PRIMARY_INTELLECT; break;
            default: break;
        }
        if (profile.role == Wildcard::ROLE_HEALER)
            profile.primary = PRIMARY_INTELLECT;
        else if ((profile.role == Wildcard::ROLE_MELEE || profile.role == Wildcard::ROLE_TANK)
            && profile.primary == PRIMARY_INTELLECT)
            profile.primary = PRIMARY_STRENGTH;
        return profile;
    }

    std::vector<Mix> MixesOf(Profile const& profile)
    {
        switch (profile.role)
        {
            case Wildcard::ROLE_TANK:
                return profile.primary == PRIMARY_AGILITY ? std::vector<Mix>{ MIX_MONKEY }
                    : std::vector<Mix>{ MIX_CHAMPION, MIX_BEAR };
            case Wildcard::ROLE_MELEE:
                return profile.primary == PRIMARY_AGILITY ? std::vector<Mix>{ MIX_MONKEY, MIX_TIGER }
                    : std::vector<Mix>{ MIX_BEAR, MIX_TIGER };
            case Wildcard::ROLE_RANGED:
                return profile.primary == PRIMARY_INTELLECT ? std::vector<Mix>{ MIX_SORCERER }
                    : std::vector<Mix>{ MIX_HUNT };
            case Wildcard::ROLE_HEALER:
                return { MIX_OWL, MIX_SORCERER, MIX_ELDER };     // Owl: Spirit
            default:
                break;
        }
        switch (profile.primary)
        {
            case PRIMARY_AGILITY: return { MIX_MONKEY };
            case PRIMARY_INTELLECT: return { MIX_SORCERER };
            default: return { MIX_BEAR };
        }
    }

    // A Precision mix (Hit Chance its third stat: tools/scaling/scaled_gear.py) for the damage dealers, offered beside
    // their others from item level PRECISION_FROM (below it the percent rounds to nothing).
    constexpr uint32 PRECISION_FROM = 40;

    Mix PrecisionOf(Profile const& profile)
    {
        switch (profile.role)
        {
            case Wildcard::ROLE_MELEE:
                return profile.primary == PRIMARY_AGILITY ? MIX_FALCON : MIX_WOLF;
            case Wildcard::ROLE_RANGED:
                return profile.primary == PRIMARY_INTELLECT ? MIX_SEER : MIX_HAWK;
            default:
                return MAX_MIXES;
        }
    }

    uint8 ArmorTypeOf(Profile const& profile)
    {
        switch (profile.role)
        {
            case Wildcard::ROLE_HEALER:
                return ITEM_SUBCLASS_ARMOR_CLOTH;
            case Wildcard::ROLE_RANGED:
                return profile.primary == PRIMARY_INTELLECT ? ITEM_SUBCLASS_ARMOR_CLOTH : ITEM_SUBCLASS_ARMOR_MAIL;
            default:
                break;
        }
        switch (profile.primary)
        {
            case PRIMARY_AGILITY: return ITEM_SUBCLASS_ARMOR_LEATHER;
            case PRIMARY_INTELLECT: return ITEM_SUBCLASS_ARMOR_CLOTH;
            default: return ITEM_SUBCLASS_ARMOR_PLATE;
        }
    }

    int32 FindPiece(uint8 itemClass, uint8 subClass, std::initializer_list<uint8> inventoryTypes, uint8 armorType = 0)
    {
        for (uint32 i = 0; i < std::size(PIECES); ++i)
        {
            Piece const& piece = PIECES[i];
            if (piece.Class != itemClass || (itemClass == ITEM_CLASS_ARMOR && piece.ArmorType != armorType)
                || (itemClass == ITEM_CLASS_WEAPON && piece.SubClass != subClass))
                continue;
            if (itemClass == ITEM_CLASS_ARMOR && !armorType && piece.SubClass != subClass)
                continue;
            for (uint8 type : inventoryTypes)
                if (piece.InventoryType == type)
                    return int32(i);
        }
        return -1;
    }

    // A weapon piece of the subclass (an off hand's: one-handed, or two-handed with Titan's Grip).
    int32 WeaponPiece(uint8 subClass, bool offHand, bool titanGrip = false)
    {
        if (subClass == ITEM_SUBCLASS_WEAPON_CROSSBOW)
            subClass = ITEM_SUBCLASS_WEAPON_BOW;
        if (offHand && titanGrip)
            return FindPiece(ITEM_CLASS_WEAPON, subClass, { INVTYPE_WEAPON, INVTYPE_WEAPONOFFHAND,
                INVTYPE_2HWEAPON });
        if (offHand)
            return FindPiece(ITEM_CLASS_WEAPON, subClass, { INVTYPE_WEAPON, INVTYPE_WEAPONOFFHAND });
        return FindPiece(ITEM_CLASS_WEAPON, subClass, { INVTYPE_WEAPON, INVTYPE_WEAPONMAINHAND, INVTYPE_2HWEAPON,
            INVTYPE_RANGED, INVTYPE_RANGEDRIGHT });
    }

    // A caster's weapons (their stats come from the spoil's suffix, so any of them is a caster's): two-handers
    // (a staff, a two-handed mace), one-handers for the main hand (a main-hand scepter or blade, a mace, a dagger),
    // and for the off hand a tome, or a second one-hander if the Hero can wield two.
    enum class CasterHand : uint8 { TWO_HANDED, MAIN_HAND, OFF_HAND, ANY_MAIN };

    int32 CasterWeapon(CasterHand hand, bool dualWield)
    {
        std::vector<int32> pieces;
        auto add = [&pieces](int32 piece) { if (piece >= 0) pieces.push_back(piece); };
        if (hand == CasterHand::TWO_HANDED || hand == CasterHand::ANY_MAIN)
        {
            add(FindPiece(ITEM_CLASS_WEAPON, ITEM_SUBCLASS_WEAPON_STAFF, { INVTYPE_2HWEAPON }));
            add(FindPiece(ITEM_CLASS_WEAPON, ITEM_SUBCLASS_WEAPON_MACE2, { INVTYPE_2HWEAPON }));
        }
        if (hand == CasterHand::MAIN_HAND || hand == CasterHand::ANY_MAIN)
        {
            add(FindPiece(ITEM_CLASS_WEAPON, ITEM_SUBCLASS_WEAPON_MACE, { INVTYPE_WEAPONMAINHAND }));
            add(FindPiece(ITEM_CLASS_WEAPON, ITEM_SUBCLASS_WEAPON_SWORD, { INVTYPE_WEAPONMAINHAND }));
        }
        if (hand != CasterHand::TWO_HANDED && (hand != CasterHand::OFF_HAND || dualWield))
        {
            add(FindPiece(ITEM_CLASS_WEAPON, ITEM_SUBCLASS_WEAPON_MACE, { INVTYPE_WEAPON }));
            add(FindPiece(ITEM_CLASS_WEAPON, ITEM_SUBCLASS_WEAPON_DAGGER, { INVTYPE_WEAPON }));
        }
        if (hand == CasterHand::OFF_HAND)
            add(FindPiece(ITEM_CLASS_ARMOR, ITEM_SUBCLASS_ARMOR_MISC, { INVTYPE_HOLDABLE }));
        return pieces.empty() ? -1 : pieces[urand(0, uint32(pieces.size()) - 1)];
    }

    // The piece for an equipment slot, matching what is worn there, else the Hero's kind's; -1 if the slot is not
    // theirs (an off hand behind a two-hander, a ranged slot a fighter leaves empty). A caster's weapon is any of
    // theirs for the hand: a two-hander after a two-hander, a one-hander after one (CasterWeapon).
    int32 PieceFor(Player* player, uint8 slot, Profile const& profile)
    {
        Item* worn = player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot);
        ItemTemplate const* proto = worn ? worn->GetTemplate() : nullptr;
        bool intellect = profile.primary == PRIMARY_INTELLECT;
        bool const caster = (intellect || profile.role == Wildcard::ROLE_HEALER) && profile.role != Wildcard::ROLE_TANK;
        switch (slot)
        {
            case EQUIPMENT_SLOT_NECK: return FindPiece(ITEM_CLASS_ARMOR, 0, { INVTYPE_NECK });
            case EQUIPMENT_SLOT_FINGER1:
            case EQUIPMENT_SLOT_FINGER2: return FindPiece(ITEM_CLASS_ARMOR, 0, { INVTYPE_FINGER });
            case EQUIPMENT_SLOT_TRINKET1:
            case EQUIPMENT_SLOT_TRINKET2: return FindPiece(ITEM_CLASS_ARMOR, 0, { INVTYPE_TRINKET });
            case EQUIPMENT_SLOT_BACK: return FindPiece(ITEM_CLASS_ARMOR, ITEM_SUBCLASS_ARMOR_CLOTH, { INVTYPE_CLOAK });
            case EQUIPMENT_SLOT_MAINHAND:
            {
                if (caster)
                {
                    if (!proto || proto->Class != ITEM_CLASS_WEAPON)
                        return CasterWeapon(CasterHand::ANY_MAIN, false);
                    return CasterWeapon(proto->InventoryType == INVTYPE_2HWEAPON ? CasterHand::TWO_HANDED
                        : CasterHand::MAIN_HAND, false);
                }
                if (proto && proto->Class == ITEM_CLASS_WEAPON)
                    if (int32 piece = WeaponPiece(uint8(proto->SubClass), false); piece >= 0)
                        return piece;
                switch (profile.role)
                {
                    case Wildcard::ROLE_TANK: return WeaponPiece(ITEM_SUBCLASS_WEAPON_SWORD, false);
                    case Wildcard::ROLE_HEALER: return WeaponPiece(ITEM_SUBCLASS_WEAPON_MACE, false);
                    case Wildcard::ROLE_RANGED:
                        return WeaponPiece(intellect ? ITEM_SUBCLASS_WEAPON_STAFF : ITEM_SUBCLASS_WEAPON_POLEARM,
                            false);
                    default:
                        break;
                }
                if (intellect)
                    return WeaponPiece(ITEM_SUBCLASS_WEAPON_STAFF, false);
                return WeaponPiece(profile.primary == PRIMARY_AGILITY ? ITEM_SUBCLASS_WEAPON_DAGGER
                    : ITEM_SUBCLASS_WEAPON_SWORD2, false);
            }
            case EQUIPMENT_SLOT_OFFHAND:
            {
                // Behind a two-hander nothing, unless the Hero has Titan's Grip (a second two-hander then).
                Item* main = player->GetItemByPos(INVENTORY_SLOT_BAG_0, EQUIPMENT_SLOT_MAINHAND);
                bool titanGrip = player->CanTitanGrip();
                if (main && main->GetTemplate()->InventoryType == INVTYPE_2HWEAPON && !titanGrip)
                    return -1;
                if (proto && proto->InventoryType == INVTYPE_SHIELD)
                    return FindPiece(ITEM_CLASS_ARMOR, ITEM_SUBCLASS_ARMOR_SHIELD, { INVTYPE_SHIELD });
                if (caster && (!proto || proto->InventoryType == INVTYPE_HOLDABLE || proto->Class == ITEM_CLASS_WEAPON))
                    return CasterWeapon(CasterHand::OFF_HAND, player->CanDualWield());
                if (proto && proto->InventoryType == INVTYPE_HOLDABLE)
                    return FindPiece(ITEM_CLASS_ARMOR, ITEM_SUBCLASS_ARMOR_MISC, { INVTYPE_HOLDABLE });
                if (proto && proto->Class == ITEM_CLASS_WEAPON)
                {
                    int32 piece = WeaponPiece(uint8(proto->SubClass), true, titanGrip);
                    return piece >= 0 ? piece : WeaponPiece(ITEM_SUBCLASS_WEAPON_DAGGER, true);
                }
                if (profile.role == Wildcard::ROLE_TANK)
                    return FindPiece(ITEM_CLASS_ARMOR, ITEM_SUBCLASS_ARMOR_SHIELD, { INVTYPE_SHIELD });
                if (intellect)
                    return FindPiece(ITEM_CLASS_ARMOR, ITEM_SUBCLASS_ARMOR_MISC, { INVTYPE_HOLDABLE });
                return -1;
            }
            case EQUIPMENT_SLOT_RANGED:
            {
                if (proto && proto->Class == ITEM_CLASS_WEAPON)
                    if (int32 piece = WeaponPiece(uint8(proto->SubClass), false); piece >= 0)
                        return piece;
                if (profile.role == Wildcard::ROLE_RANGED && !intellect)
                    return WeaponPiece(ITEM_SUBCLASS_WEAPON_BOW, false);
                if (intellect)
                    return WeaponPiece(ITEM_SUBCLASS_WEAPON_WAND, false);
                return -1;
            }
            default:
                break;
        }
        uint8 inventoryType = 0;
        switch (slot)
        {
            case EQUIPMENT_SLOT_HEAD: inventoryType = INVTYPE_HEAD; break;
            case EQUIPMENT_SLOT_SHOULDERS: inventoryType = INVTYPE_SHOULDERS; break;
            case EQUIPMENT_SLOT_CHEST: inventoryType = INVTYPE_CHEST; break;
            case EQUIPMENT_SLOT_WAIST: inventoryType = INVTYPE_WAIST; break;
            case EQUIPMENT_SLOT_LEGS: inventoryType = INVTYPE_LEGS; break;
            case EQUIPMENT_SLOT_FEET: inventoryType = INVTYPE_FEET; break;
            case EQUIPMENT_SLOT_WRISTS: inventoryType = INVTYPE_WRISTS; break;
            case EQUIPMENT_SLOT_HANDS: inventoryType = INVTYPE_HANDS; break;
            default: return -1;
        }
        uint8 armorType = proto && proto->Class == ITEM_CLASS_ARMOR && proto->SubClass >= ITEM_SUBCLASS_ARMOR_CLOTH
            && proto->SubClass <= ITEM_SUBCLASS_ARMOR_PLATE ? uint8(proto->SubClass) : ArmorTypeOf(profile);
        if (inventoryType == INVTYPE_CHEST)
            return FindPiece(ITEM_CLASS_ARMOR, armorType, { INVTYPE_CHEST, INVTYPE_ROBE }, armorType);
        return FindPiece(ITEM_CLASS_ARMOR, armorType, { inventoryType }, armorType);
    }

    // An Epic piece's one bonus effect (The Firepit Ignites): from the Hero's loot pool (their role's) and the
    // Hybrid pool, only those their build can use; its enchantment for the piece's tier (its words its numbers).
    // A bonus effect's enchantment for the Hero's piece (minor: a minor effect's; except: an effect it may not be).
    // skip: the steady stats the piece already has (Fireforged::STEADY_*: never spell or attack power twice).
    uint32 RollEffect(Player* player, Profile const& profile, uint32 tier, bool minor, int32 except = -1,
        uint8 skip = 0)
    {
        bool caster = profile.primary == PRIMARY_INTELLECT || profile.role == Wildcard::ROLE_HEALER;
        return Fireforged::RollEffect(player, uint8(profile.role), caster, tier, minor, except, skip);
    }

    // The Hit Chance percent a piece would carry with the mix's suffix (the core's sizing: the suffix's allocation of
    // the piece's stat budget), else 0 (no Hit Chance in the mix).
    uint32 HitPercentOf(uint32 entry, Mix mix, bool tier2)
    {
        constexpr uint32 HIT_CHANCE_STAT = 200;     // hit_chance.cpp's stat (tools/scaling/scaled_gear.py)
        ItemRandomSuffixEntry const* suffix = sItemRandomSuffixStore.LookupEntry(
            tier2 ? TIER2_SUFFIX[mix] : FIRE_SUFFIX[mix]);
        if (!suffix)
            return 0;
        for (uint32 i = 0; i < MAX_ITEM_ENCHANTMENT_EFFECTS; ++i)
            if (SpellItemEnchantmentEntry const* enchant =
                sSpellItemEnchantmentStore.LookupEntry(suffix->Enchantment[i]))
                if (enchant->type[0] == ITEM_ENCHANTMENT_TYPE_STAT && enchant->spellid[0] == HIT_CHANCE_STAT)
                    return GenerateEnchSuffixFactor(entry) * suffix->AllocationPct[i] / 10000;
        return 0;
    }

    // The steady stats a stat mix's white stats already give (spell power: Sorcerer; attack power: Hunt, Hawk): a
    // piece's bonus and minor effects never add the same stat again.
    uint8 SteadyStatsOf(Mix mix)
    {
        switch (mix)
        {
            case MIX_SORCERER: return Fireforged::STEADY_SPELL_POWER;
            case MIX_HUNT:
            case MIX_HAWK: return Fireforged::STEADY_ATTACK_POWER;
            default: return 0;
        }
    }

    // The most a spoil may be at the wave: the Hero's level and the run's depth (FIREFORGED_CAP_*), and the tier's:
    // Tier 1 at most TIER1_MAX_ITEM_LEVEL, Tier 2 climbing from it to MAX_ITEM_LEVEL by FINAL_WAVE.
    uint32 CapAt(Player* player, uint32 wave)
    {
        uint32 const all = LootWavesTo(wave), tier1 = std::min(all, LootWavesTo(DESCENT_WAVE));
        uint32 const byLevel = player->GetLevel() + FIREFORGED_CAP_OVER_LEVEL
            + FIREFORGED_CAP_A_LOOT_WAVE * (tier1 > 1 ? tier1 - 1 : 0) + FIREFORGED_CAP_A_TIER2_WAVE * (all - tier1);
        uint32 const byTier = wave <= DESCENT_WAVE ? TIER1_MAX_ITEM_LEVEL : TIER1_MAX_ITEM_LEVEL
            + (std::min(wave, FINAL_WAVE) - DESCENT_WAVE) * (MAX_ITEM_LEVEL - TIER1_MAX_ITEM_LEVEL)
            / (FINAL_WAVE - DESCENT_WAVE);
        return std::min(byLevel, byTier);
    }

    // An Epic spoil's socket roll: 0 to 2 sockets (a Titanforged one now and then 3).
    uint32 RollSockets(bool titan)
    {
        if (titan && urand(1, THIRD_SOCKET_IN) == 1)
            return 3;
        if (urand(1, SOCKETS_TWO_IN) == 1)
            return 2;
        return urand(1, SOCKET_ONE_IN) == 1 ? 1 : 0;
    }

    // A layout for a socket roll (one of those for that many, at random).
    uint32 LayoutFor(uint32 sockets)
    {
        std::vector<uint32> layouts;
        for (uint32 layout = 0; layout < LAYOUTS; ++layout)
            if (LAYOUT_ROLL[layout] == sockets)
                layouts.push_back(layout);
        return layouts.empty() ? 0 : layouts[urand(0, uint32(layouts.size()) - 1)];
    }

    // The suffix of a spoil: the Firepit's own stats or Tier 2's (deeper: tier2), Titanforged: one stat boosted.
    // A Precision mix's Hit Chance (its last stat) is never the boosted one: a small boost, not a stat to stack.
    int32 SuffixOf(Mix mix, bool tier2, bool titan)
    {
        if (titan)
        {
            bool const precision = mix == MIX_FALCON || mix == MIX_WOLF || mix == MIX_SEER || mix == MIX_HAWK;
            uint32 const last = STAT_COUNT[mix] - (precision ? 2 : 1);
            return -int32((tier2 ? TITAN_TIER2_FIRST : TITAN_FIRE_FIRST) + mix * 3 + urand(0, last));
        }
        return -int32(tier2 ? TIER2_SUFFIX[mix] : FIRE_SUFFIX[mix]);
    }

    // Firepit Tier II's tier sets: a Hero's by role (and, ranged, by primary stat).
    TierSet SetOf(Profile const& profile)
    {
        switch (profile.role)
        {
            case Wildcard::ROLE_TANK: return SET_UNBREAKING_GUARD;
            case Wildcard::ROLE_HEALER: return SET_UNYIELDING_MEDIC;
            case Wildcard::ROLE_RANGED:
                return profile.primary == PRIMARY_INTELLECT ? SET_BRILLIANT_SCHOLAR : SET_TRAINED_SNIPER;
            case Wildcard::ROLE_MELEE: return SET_BLOODIED_CONTENDER;
            default:
                return profile.primary == PRIMARY_INTELLECT ? SET_BRILLIANT_SCHOLAR : SET_BLOODIED_CONTENDER;
        }
    }

    // A set's slot (SET_INVENTORY order) for an inventory type, -1 for none (a chest: any chest or robe).
    int32 SetSlotOf(uint8 inventoryType)
    {
        if (inventoryType == INVTYPE_ROBE)
            inventoryType = INVTYPE_CHEST;
        for (uint32 slot = 0; slot < SET_PIECES; ++slot)
            if (SET_INVENTORY[slot] == inventoryType)
                return int32(slot);
        return -1;
    }


    // A Hero's spoils: a piece for each wave earned at, each in another of their weakest slots.
    std::vector<Spoil> Fireforged(Player* player, std::vector<uint32> const& waves)
    {
        std::size_t const count = waves.size();
        Profile const profile = ProfileOf(player);
        std::vector<Mix> const mixes = MixesOf(profile);
        struct Candidate
        {
            uint8 slot;
            int32 piece;
            uint32 worn;                                // the item level worn there (0: nothing)
        };
        std::vector<Candidate> candidates;
        for (uint8 slot = EQUIPMENT_SLOT_START; slot < EQUIPMENT_SLOT_TABARD; ++slot)
        {
            if (slot == EQUIPMENT_SLOT_BODY)
                continue;
            int32 piece = PieceFor(player, slot, profile);
            if (piece < 0)
                continue;
            // An heirloom (it grows with its wearer) counts as a dungeon piece of their level.
            Item* worn = player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot);
            uint32 level = !worn ? 0u : worn->GetTemplate()->Quality == ITEM_QUALITY_HEIRLOOM
                ? uint32(player->GetLevel() + DUNGEON_OVER_LEVEL) : worn->GetTemplate()->ItemLevel;
            candidates.push_back({ slot, piece, level });
        }
        std::vector<Spoil> spoils;
        uint32 const baseline = player->GetLevel() + DUNGEON_OVER_LEVEL;
        // More spoils than slots: the slots again (a second piece for one). Bounded, should no piece be found at all.
        std::vector<Candidate> const all = candidates;
        std::size_t tries = count * 4 + all.size();
        while (spoils.size() < count && !all.empty() && tries--)
        {
            if (candidates.empty())
                candidates = all;
            uint32 const wave = waves[spoils.size()];
            uint32 const cap = CapAt(player, wave);
            // The weakest slots first, and among them those still under the cap (the rest cannot get better).
            Acore::Containers::RandomShuffle(candidates);
            std::stable_sort(candidates.begin(), candidates.end(), [cap](Candidate const& a, Candidate const& b)
            {
                bool aRoom = a.worn < cap, bRoom = b.worn < cap;
                return aRoom != bRoom ? aRoom : a.worn < b.worn;
            });
            std::size_t pick = urand(0, uint32(std::min<std::size_t>(WEAKEST_SLOTS, candidates.size())) - 1);
            Candidate const chosen = candidates[pick];
            candidates.erase(candidates.begin() + pick);

            // Above what is worn there, by the Hero's level: at least a dungeon piece of theirs and the margin, at
            // most the cap (FIREFORGED_CAP_*: deeper runs raise it).
            uint32 from = std::max(chosen.worn, baseline);
            uint32 target = from + std::max<uint32>(FIREFORGED_MARGIN, uint32(std::lround(from * FIREFORGED_SHARE)));
            target = std::min(target, cap);
            bool titan = urand(1, TITANFORGED_IN) == 1;
            Mix mix = mixes[urand(0, uint32(mixes.size()) - 1)];
            if (Mix precision = PrecisionOf(profile); precision != MAX_MIXES && target >= PRECISION_FROM
                && urand(0, uint32(mixes.size())) == 0)
                mix = precision;                        // as likely as each of the role's others
            uint32 tier = TierAtLeast(target);
            if (tier && ItemLevelOf(tier) > cap)
                --tier;                                 // the tier at or under the cap
            // Rare at waves 15 and 30 (the first version's block: no sockets), Epic from 45 (one bonus effect, maybe
            // sockets; Titanforged: one stat boosted, maybe a third socket).
            bool epic = wave >= EPIC_FROM;
            titan = titan && epic;
            Piece const& piece = PIECES[chosen.piece];
            uint32 const layout = epic ? LayoutFor(RollSockets(titan)) : 0;
            uint32 entry = epic ? EntryOf(piece, tier, layout)
                : piece.OldFirst + RARE_OFFSET + std::min(tier, OLD_TIERS - 1);
            if (!sObjectMgr->GetItemTemplate(entry))
                continue;
            // An Epic armor piece: 1 in TIER_SET_ONE_IN is the Hero's tier set piece for it instead (never
            // Titanforged; its sockets the spoil's, and its effects below as any Epic's).
            int32 const setSlot = SetSlotOf(piece.InventoryType);
            if (epic && setSlot >= 0 && urand(1, TIER_SET_ONE_IN) == 1)
                if (uint32 setPiece = SetEntryOf(uint32(SetOf(profile)), uint32(setSlot), tier, layout);
                    sObjectMgr->GetItemTemplate(setPiece))
                {
                    entry = setPiece;
                    titan = false;
                }
            // A Precision mix only where its Hit Chance shows (at least +1% on this piece), else the role's own.
            if (HitPercentOf(entry, mix, wave > DESCENT_WAVE) < 1)
                mix = mixes[urand(0, uint32(mixes.size()) - 1)];
            // Every piece a minor effect (a small steady stat); an Epic one its bonus effect too.
            // Neither repeats a stat the piece already has (its mix's white stats, the bonus effect's steady stat).
            std::vector<uint32> effect;
            int32 major = -1;
            uint8 skip = SteadyStatsOf(mix);
            if (epic)
                if (uint32 enchant = RollEffect(player, profile, tier, false, -1, skip))
                {
                    effect.push_back(enchant);
                    major = Fireforged::EffectOfEnchant(enchant);
                    skip |= Fireforged::SteadyStatOf(major);
                }
            if (uint32 enchant = RollEffect(player, profile, tier, true, major, skip))
                effect.push_back(enchant);
            // Firepit Tier II (below the Descent): its stats a quarter higher, and so tagged.
            spoils.push_back({ entry, SuffixOf(mix, wave > DESCENT_WAVE, titan), titan, effect });
        }
        return spoils;
    }
}

namespace
{
class FirepitInstance : public InstanceScript
{
public:
    // The run's setup is taken as the script is made: the Firepit's instance has a save (StartRun makes it), so the
    // core loads it rather than calling Initialize (InstanceMap::CreateInstanceScript, for a module's script).
    explicit FirepitInstance(InstanceMap* map) : InstanceScript(map)
    {
        Arena();
        TakeSetup();
    }

    // The ring this instance fights in: the Firepit's own, or the Depths' below it.
    void Arena()
    {
        _depths = instance->GetId() == MAP_DEPTHS;
        CENTER = _depths ? DEPTHS_CENTER : FIREPIT_CENTER;
        ARENA_RADIUS = _depths ? DEPTHS_RADIUS : FIREPIT_RADIUS;
        SPAWN_RADIUS_MIN = _depths ? DEPTHS_SPAWN_MIN : FIREPIT_SPAWN_MIN;
        SPAWN_RADIUS_MAX = _depths ? DEPTHS_SPAWN_MAX : FIREPIT_SPAWN_MAX;
    }

    void Initialize() override { TakeSetup(); }

    void TakeSetup()
    {
        std::lock_guard guard(registryLock);
        auto setup = setups.find(instance->GetInstanceId());
        if (setup != setups.end())
        {
            _setup = setup->second;
            setups.erase(setup);
        }
        else
            return;                                 // taken already (the constructor's, then Initialize)
        _groupSize = std::max<uint32>(1, uint32(_setup.players.size()));
        if (Carry const* carry = _setup.carry.get())
        {
            _records = carry->records;
            for (auto& [guid, record] : _records)
                record.left = true;                 // until they come in
            _runMs = carry->runMs;
            _kills = carry->kills;
            _clearedWave = carry->clearedWave;
            _bossesDown = carry->bossesDown;
            _majorsDown = carry->majorsDown;
            _whelpsDown = carry->whelpsDown;
            _runKey = carry->runKey;
            _depthsFromMs = carry->runMs;
        }
        else    // a run's own key for its leaderboard rows: when it began, and its instance
            _runKey = uint64(GameTime::GetGameTime().count()) * RUN_KEY_SPAN
                + instance->GetInstanceId() % RUN_KEY_SPAN;
    }

    // The Depths' own creatures go as they load (they would come back in a week, after the instance is long gone).
    void OnCreatureCreate(Creature* creature) override
    {
        if (creature->GetSpawnId())
            _natives.push_back(creature->GetGUID());
    }

    void OnPlayerEnter(Player* player) override
    {
        Record& record = _records[player->GetGUID()];
        record.name = player->GetName();
        record.level = player->GetLevel();
        record.left = false;
        if (_phase == Phase::WAITING)
        {
            Decorate();
            _phase = Phase::COUNTDOWN;
            _timer = _setup.carry ? DEPTHS_COUNTDOWN_MS : COUNTDOWN_MS;
            if (_setup.carry)
                Announce("The Depths. Tier 2: every foe here is twice as hardy and twice as deadly. Wave "
                    + std::to_string(_setup.startWave) + " comes in 15 seconds.", true);
            else if (_depths)
                Announce("The Firepit Depths roar to life. Tier 2: every foe here is twice as hardy and twice as "
                    "deadly. The first wave comes in 10 seconds.", true);
            else
                Announce("The Firepit roars to life. The first wave comes in 10 seconds.");
        }
        SendAddon(player, "INTRO");
        // The Hero's best in this run's bracket, for the tracker's "Best" line.
        uint32 best = 0;
        if (QueryResult own = CharacterDatabase.Query("SELECT `best_wave` FROM `titan_firepit_records` WHERE "
            "`guid` = {} AND `bracket` = {}", player->GetGUID().GetCounter(), Bracket(_groupSize)))
            best = own->Fetch()[0].Get<uint32>();
        SendAddon(player, "PB," + std::to_string(best));
        SendHud(player);
        SendAffixes(player);
    }

    void OnPlayerLeave(Player* player) override
    {
        if (_phase == Phase::DESCENT || _phase == Phase::DESCENDED)
        {
            // Gone down with the run (its records and spoils with it): only this instance's bind dropped. Their
            // destination is the Depths' now.
            if (auto record = _records.find(player->GetGUID()); record != _records.end())
                record->second.left = true;
            std::lock_guard guard(registryLock);
            unbinds.emplace_back(player->GetGUID(), instance->GetInstanceId());
            return;
        }
        auto record = _records.find(player->GetGUID());
        if (record != _records.end())
        {
            record->second.left = true;
            if (_phase == Phase::RUNNING && !record->second.down)
                FellNow(record->second, "left the Firepit");
            // Leaving (by the eye, on foot, a disconnect, a restart) before the run's chest reaches them, or before
            // they take from it: what they earned mailed to them instead.
            {
                if (_phase != Phase::DONE && !record->second.lootWaves.empty())
                {
                    MailSpoils(player, Fireforged(player, record->second.lootWaves));
                    record->second.lootWaves.clear();
                }
                else if (auto unclaimed = _spoils.find(player->GetGUID()); unclaimed != _spoils.end())
                {
                    MailSpoils(player, unclaimed->second);
                    _spoils.erase(unclaimed);
                }
                PaySparks(player, record->second, true);
            }
        }
        std::lock_guard guard(registryLock);
        destinations.erase(player->GetGUID());
        unbinds.emplace_back(player->GetGUID(), instance->GetInstanceId());
    }

    void OnUnitDeath(Unit* unit) override
    {
        if (_phase != Phase::RUNNING)
            return;
        // A ladder boss's last words (a major's are EndMajor's).
        if (Creature* creature = unit->ToCreature())
            if (Enemy const* own = creature->CustomData.Get<Enemy>("titan_firepit"); own && own->boss
                && !MajorAt(own->wave))
                if (LadderLines const* lines = LadderLinesOf(creature->GetEntry()))
                    creature->Yell(lines->Fall, LANG_UNIVERSAL);
        if (Player* player = unit->ToPlayer())
        {
            auto record = _records.find(player->GetGUID());
            if (record != _records.end() && !record->second.down)
                FellNow(record->second, "");
        }
    }

    void Update(uint32 diff) override
    {
        for (ObjectGuid const& guid : _natives)
            if (Creature* native = instance->GetCreature(guid))
                native->DespawnOrUnsummon(0ms, 7 * 24h);
        _natives.clear();

        switch (_phase)
        {
            case Phase::COUNTDOWN:
                if (_timer <= diff)
                {
                    _phase = Phase::RUNNING;
                    StartWave(_setup.startWave);
                }
                else
                    _timer -= diff;
                break;
            case Phase::RUNNING:
                Run(diff);
                break;
            case Phase::ENDING:
                if (_timer <= diff)
                    Finish();
                else
                    _timer -= diff;
                break;
            case Phase::DESCENT:
                DescentTick(diff);
                break;
            case Phase::DESCENDED:
                // Anyone still here once the others have long gone (the Depths could not open, or they never left):
                // their run ends here, as if the last one fell.
                if (_timer > diff)
                    _timer -= diff;
                else if (!instance->GetPlayers().IsEmpty())
                {
                    _phase = Phase::ENDING;
                    _timer = 0;
                }
                break;
            default:
                break;
        }
    }

    // --- What the hooks report ----------------------------------------------------------------------------------

    bool Running() const { return _phase == Phase::RUNNING; }
    bool Over() const { return _phase == Phase::DONE; }

    Record* RecordOf(Player* player)
    {
        auto record = _records.find(player->GetGUID());
        return record != _records.end() ? &record->second : nullptr;
    }

    void Damage(Player* attacker, uint32 damage)
    {
        if (Record* record = Running() ? RecordOf(attacker) : nullptr)
        {
            record->damage += damage;
            record->biggestHit = std::max(record->biggestHit, damage);
        }
    }

    void Taken(Player* victim, uint32 damage)
    {
        if (Record* record = Running() ? RecordOf(victim) : nullptr)
        {
            record->taken += damage;
            record->biggestTaken = std::max(record->biggestTaken, damage);
        }
    }

    void Healed(Player* healer, uint32 gain)
    {
        if (Record* record = Running() ? RecordOf(healer) : nullptr)
            record->healing += gain;
    }

    void Killed(Player* killer, Creature* enemy)
    {
        if (!Running())
            return;
        ++_kills;
        if (Record* record = RecordOf(killer))
        {
            ++record->kills;
            Enemy const* own = enemy->CustomData.Get<Enemy>("titan_firepit");
            if (own && own->boss)
                ++record->bossKills;
        }
        if (Active(AFFIX_VENGEFUL) && enemy->GetEntry() != NPC_VENGEFUL_GHOST && killer->IsAlive())
            Vengeful(killer);
    }

    void KilledBy(Player* player, Creature* killer)
    {
        if (Record* record = Running() ? RecordOf(player) : nullptr)
            record->killer = Clean(killer->GetName());
    }

    // A Hero leaving by the eye (Teleport out): fallen if the run goes on, and brought back to walk out (their
    // stand-up not counted as a resurrection).
    void Leaving(Player* player)
    {
        if (Record* record = RecordOf(player))
        {
            if (Running() && !record->down)
                FellNow(*record, "left the Firepit");
            record->left = true;
        }
        if (!player->IsAlive())
        {
            player->ResurrectPlayer(1.0f);
            player->SpawnCorpseBones();
        }
        player->CombatStop(true);
    }

    void Resurrected(Player* player)
    {
        if (Record* record = Running() ? RecordOf(player) : nullptr)
            if (record->down && !record->left)
            {
                record->down = false;
                ++record->resurrections;
            }
    }

    // A Hero's spoils mailed to them (from the Keeper), not left in the run's chest.
    void MailSpoils(Player* player, std::vector<Spoil> const& items)
    {
        if (items.empty())
            return;
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        for (Spoil const& spoil : items)
            if (Item* item = Item::CreateItem(spoil.entry, 1, player, false, uint32(spoil.randomPropertyId)))
            {
                for (std::size_t i = 0; i < spoil.modifiers.size() && i < std::size(MODIFIER_SLOTS); ++i)
                    item->SetEnchantment(MODIFIER_SLOTS[i], spoil.modifiers[i], 0, 0);
                item->SaveToDB(trans);
                MailDraft("Spoils of the Firepit", "You left the Firepit before its end: here is what you earned.")
                    .AddItem(item)
                    .SendMailTo(trans, MailReceiver(player->GetGUID().GetCounter()),
                        MailSender(MAIL_CREATURE, NPC_KEEPER), MAIL_CHECK_MASK_COPIED);
            }
        CharacterDatabase.CommitTransaction(trans);
    }

    // Every Hero in the run now earns amount Ember Sparks (paid at its end).
    void EarnSparks(uint32 amount)
    {
        for (Player* hero : InRun())
            if (Record* record = RecordOf(hero))
                record->sparks += amount;
    }

    // A Hero's Ember Sparks paid to their account: from the chest, or (mailed) a letter from the Keeper saying so.
    void PaySparks(Player* player, Record& record, bool mailed)
    {
        if (!record.sparks)
            return;
        uint32 amount = record.sparks;
        record.sparks = 0;
        Emberspark::Add(player->GetSession()->GetAccountId(), amount, "firepit");
        if (!mailed)
        {
            Emberspark::Announce(player, amount, "from the Firepit");
            return;
        }
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        MailDraft("Ember Sparks of the Firepit", Acore::StringFormat("You left the Firepit without collecting your "
            "Ember Sparks: {} have been added to your account.", Emberspark::Format(amount)))
            .SendMailTo(trans, MailReceiver(player->GetGUID().GetCounter()), MailSender(MAIL_CREATURE, NPC_KEEPER),
                MAIL_CHECK_MASK_COPIED);
        CharacterDatabase.CommitTransaction(trans);
    }

    // Anything left in the run's chest: a Hero's spoils, or Ember Sparks of one still in the run.
    bool ChestHolds() const
    {
        if (!_spoils.empty())
            return true;
        for (auto const& [guid, record] : _records)
            if (record.sparks && !record.left)
                return true;
        return false;
    }

    // A roster creature's spell that would stun, silence or interrupt a Hero (any of them, whatever its target): not
    // cast, a zone in its colour on the floor instead, under its target (or where it is aimed, or around the caster
    // for one around itself). true: the cast is stopped (a zone laid, or the caster's last too recent).
    bool ControlCast(Creature* caster, Spell* spell)
    {
        SpellInfo const* info = spell->GetSpellInfo();
        // The roster's own knock-backs and pulls at Heroes (Knock Away, a War Stomp's): never cast in a run. Thrown
        // about every few seconds, a caster lost every cast. The bosses' and affixes' are laid on the floor first.
        for (SpellEffectInfo const& effect : info->Effects)
            if ((effect.Effect == SPELL_EFFECT_KNOCK_BACK || effect.Effect == SPELL_EFFECT_KNOCK_BACK_DEST
                    || effect.Effect == SPELL_EFFECT_PULL_TOWARDS || effect.Effect == SPELL_EFFECT_PULL_TOWARDS_DEST)
                && !(effect.TargetA.GetTarget() == TARGET_UNIT_CASTER && !effect.HasRadius()))
                return caster->IsAlive();
        uint8 control = ControlOf(info);
        if (!control || !caster->IsAlive())
            return false;
        float reach = ControlReach(info, caster);
        Unit* target = spell->m_targets.GetUnitTarget();
        bool atHero = target && target != caster && target->IsControlledByPlayer();
        if (!atHero && !reach)
            return false;                               // at itself or another creature: theirs to have
        uint32& until = _controlUntil[caster->GetGUID()];
        if (until > _runMs)
            return true;
        until = _runMs + CONTROL_EVERY_MS;
        Position at = atHero ? target->GetPosition()
            : spell->m_targets.HasDst() ? spell->m_targets.GetDstPos()->GetPosition() : caster->GetPosition();
        Blast blast = Circle(at, std::clamp(reach, CONTROL_LEAST, CONTROL_MOST), 0.0f);
        blast.control = control;
        blast.minor = blast.exact = true;
        blast.colour = control == CONTROL_STUN ? DECAL_STUN : control == CONTROL_SILENCE ? DECAL_SILENCE
            : DECAL_INTERRUPT;
        blast.style = control == CONTROL_STUN ? STYLE_HAZARD : STYLE_RUNIC;
        int32 lasts = info->GetMaxDuration();
        blast.controlMs = control == CONTROL_STUN ? uint32(std::clamp(lasts > 0 ? lasts : 2000, 1000, 3000))
            : uint32(std::clamp(lasts > 0 ? lasts : 3000, 2000, 4000));
        Danger(caster, blast, CONTROL_MS);
        return true;
    }

    // .titandiag: the run's state and its major boss's (finding why an encounter stands idle).
    std::vector<std::string> Diagnose()
    {
        std::vector<std::string> lines;
        lines.push_back(Acore::StringFormat("Firepit: wave {}, run {} s, phase {}, blasts {}", _wave, _runMs / 1000,
            uint32(_phase), _blasts.size()));
        if (!_major.guid)
            return lines;
        Creature* boss = instance->GetCreature(_major.guid);
        lines.push_back(Acore::StringFormat("Major {}: phase {}, fight {} s, seq {} (step {}), airborne {}, falls {}, "
            "stun until {}", uint32(_major.kind), uint32(_major.phase), _major.fightMs / 1000, uint32(_major.seq),
            uint32(_major.seqStep), _major.airborne, _major.falls, _major.stunUntil));
        if (!boss)
        {
            lines.push_back("Its boss is not on the map.");
            return lines;
        }
        Unit* victim = boss->GetVictim();
        lines.push_back(Acore::StringFormat("Boss {}: alive {}, in combat {}, AI {}, react {}, victim {}, threat list "
            "{}, rooted {}, stunned {}, casting {}", boss->GetName(), boss->IsAlive(), boss->IsInCombat(),
            boss->IsAIEnabled, uint32(boss->GetReactState()), victim ? victim->GetName() : std::string("none"),
            boss->GetThreatMgr().GetThreatListSize(), boss->HasUnitState(UNIT_STATE_ROOT),
            boss->HasUnitState(UNIT_STATE_STUNNED), boss->HasUnitState(UNIT_STATE_CASTING)));
        return lines;
    }

    // .firepit next: the timer out now.
    void SkipWave()
    {
        if (_phase == Phase::RUNNING)
            _waveMs = 0;
    }

    // .firepit stop: the run over now, as if the last one fell.
    void Stop()
    {
        if (_phase == Phase::RUNNING || _phase == Phase::COUNTDOWN)
        {
            _phase = Phase::ENDING;
            ClearMechanics();
            _timer = 0;
        }
    }


    // The run's chest: the Hero's own spoils from it (empty: none, or already taken); the chest goes once all
    // are taken (gone: true).
    std::vector<Spoil> TakeSpoils(GameObject* chest, Player* player, bool& gone)
    {
        gone = false;
        if (chest->GetGUID() != _chest)
            return {};
        auto spoils = _spoils.find(player->GetGUID());
        if (spoils == _spoils.end())
            return {};
        std::vector<Spoil> items = std::move(spoils->second);
        _spoils.erase(spoils);
        gone = !ChestHolds();
        return items;
    }

    // The run's chest: the Hero's Ember Sparks paid from it (false: none waiting); gone as TakeSpoils.
    bool TakeSparks(GameObject* chest, Player* player, bool& gone)
    {
        Record* record = chest->GetGUID() == _chest ? RecordOf(player) : nullptr;
        if (!record || !record->sparks)
            return false;
        PaySparks(player, *record, false);
        gone = !ChestHolds();
        return true;
    }

    // Where the Hero came from (the Keeper's side), else nowhere.
    bool Home(Player* player, WorldLocation& home) const
    {
        auto found = _setup.homes.find(player->GetGUID());
        if (found == _setup.homes.end())
            return false;
        home = found->second;
        return true;
    }

private:
    // The run's news, on each Hero's wave tracker (Emberforge_Firepit): urgent, in red with a raid warning's sound.
    // The ring dressed (once a run): each piece on the floor where it stands.
    // The arena's floor under (x, y), not the stands, walls or fences above it (the floor is flat: anything found
    // much above or below the centre's is not it).
    float FloorAt(float x, float y) const
    {
        float z = instance->GetHeight(x, y, CENTER.GetPositionZ() + 1.5f);
        if (z < CENTER.GetPositionZ() - 3.0f || z > CENTER.GetPositionZ() + 1.0f)
            z = CENTER.GetPositionZ();
        return z;
    }

    // The crowd in the stands: dressed as the roster's enemies (those of the run's dungeons so far and the next,
    // some of any), a little varied in size.
    void SeatCrowd()
    {
        if (!_crowd.empty())
            return;
        std::size_t known = 0;
        for (FirepitRoster::Kind const& kind : FirepitRoster::KINDS)
            if (kind.Wave <= std::max<uint32>(_setup.startWave, 1) + CHAPTER_WAVES * 2)
                ++known;
        known = std::max<std::size_t>(known, 4);
        for (Position const& seat : SEATS)
        {
            uint32 entry = FirepitRoster::KINDS[roll_chance_i(75) ? urand(0, uint32(std::min(known,
                std::size(FirepitRoster::KINDS))) - 1) : urand(0, uint32(std::size(FirepitRoster::KINDS)) - 1)].Entry;
            CreatureTemplate const* info = sObjectMgr->GetCreatureTemplate(entry);
            CreatureModel const* model = info ? ObjectMgr::ChooseDisplayId(info) : nullptr;
            TempSummon* fan = instance->SummonCreature(NPC_SPECTATOR, seat);
            if (!fan)
                continue;
            if (model)
                fan->SetDisplayId(model->CreatureDisplayID);
            fan->SetObjectScale(frand(0.9f, 1.15f));
            fan->SetReactState(REACT_PASSIVE);
            _crowd.push_back(fan->GetGUID());
        }
    }

    // The crowd reacts (share: how many, of 100): a cheer, a roar or applause; the losing side's mock.
    void Cheer(uint32 share, bool mock = false)
    {
        static Emote const CHEERS[] = { EMOTE_ONESHOT_CHEER, EMOTE_ONESHOT_ROAR, EMOTE_ONESHOT_APPLAUD };
        for (ObjectGuid const& guid : _crowd)
            if (Creature* fan = instance->GetCreature(guid); fan && roll_chance_i(int32(share)))
                fan->HandleEmoteCommand(mock ? EMOTE_ONESHOT_LAUGH : CHEERS[urand(0, 2)]);
    }

    void Decorate()
    {
        if (!_depths)
            SeatCrowd();                            // the Depths have no stands
        float const reach = ARENA_RADIUS / FIREPIT_RADIUS;
        auto place = [this](uint32 entry, float x, float y, float facing)
        {
            instance->SummonGameObject(entry, x, y, FloorAt(x, y), facing, 0.0f, 0.0f, std::sin(facing / 2.0f),
                std::cos(facing / 2.0f), 0);
        };
        for (Ring const& ring : DECOR_RINGS)
            for (uint32 i = 0; i < ring.count; ++i)
            {
                float angle = ring.turn + 2.0f * float(M_PI) * float(i) / float(ring.count);
                uint32 entry = _depths ? DepthsDecor(ring.entry) : ring.entry;
                place(entry, CENTER.GetPositionX() + ring.radius * reach * std::cos(angle),
                    CENTER.GetPositionY() + ring.radius * reach * std::sin(angle), angle + float(M_PI));
            }
        for (Position const& gate : GATES)
        {
            if (_depths)
                break;                              // the Firepit's gates only
            float toward = std::atan2(CENTER.GetPositionY() - gate.GetPositionY(),
                CENTER.GetPositionX() - gate.GetPositionX());
            for (float side : { -1.0f, 1.0f })
            {
                float across = toward + side * float(M_PI) / 2.0f;
                place(GO_LAVA_PILLAR, gate.GetPositionX() + GATE_PILLAR_SPREAD * std::cos(across),
                    gate.GetPositionY() + GATE_PILLAR_SPREAD * std::sin(across), toward);
            }
        }
    }

    // The Depths' fire is blue.
    static uint32 DepthsDecor(uint32 entry)
    {
        switch (entry)
        {
            case GO_DARK_IRON_BRAZIER: return GO_BLUE_BRAZIER;
            case GO_FIRE_PIT: return GO_BLUE_FIRE_PIT;
            default: return entry;
        }
    }

    void Announce(std::string const& text, bool urgent = false)
    {
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
                SendAddon(player, "A," + Clean(text) + ',' + (urgent ? "1" : "0"));
    }

    // A boss wave cleared with a Hero standing: every fallen Hero rises at the pit's edge, half their health and
    // mana, protected for 5 sec.
    void Recover()
    {
        if (Living().empty())
            return;
        uint32 n = 0;
        for (auto const& ref : instance->GetPlayers())
        {
            Player* player = ref.GetSource();
            if (!player || player->IsAlive() || player->IsGameMaster())
                continue;
            player->ResurrectPlayer(REVIVE_SHARE);
            player->SpawnCorpseBones();
            player->SetHealth(std::max<uint32>(1, uint32(player->GetMaxHealth() * REVIVE_SHARE)));
            if (player->getPowerType() == POWER_MANA)
                player->SetPower(POWER_MANA, uint32(player->GetMaxPower(POWER_MANA) * REVIVE_SHARE));
            float angle = float(n++) * 0.7f;
            player->NearTeleportTo(CENTER.GetPositionX() + ARRIVAL_RADIUS * std::cos(angle),
                CENTER.GetPositionY() + ARRIVAL_RADIUS * std::sin(angle), CENTER.GetPositionZ(), angle + float(M_PI));
            _protected[player->GetGUID()] = _runMs + PROTECT_MS;
            if (Record* record = RecordOf(player))
                record->down = false;
            ChatHandler(player->GetSession()).SendSysMessage("|cffff7f27The Firepit:|r you rise again, protected "
                "for 5 sec (attacking ends it).");
        }
        if (n)
            Announce("The boss wave is cleared: the fallen rise again!", true);
    }

    // ---- The Firepit's fall (wave 105 cleared) -------------------------------------------------------------------

    // The scene: the floor cracks out from the pit, eruptions and quakes, the crowd's roar; at its height the Heroes
    // are thrown up as it shatters, and they come in high over the Depths, falling slowly into its ring (Descend, on
    // the world's thread: a new instance of map 761 with everything the run carries).
    void BeginDescent()
    {
        Recover();                                  // the boss wave's clear: the fallen rise to go down with them
        ClearMechanics();
        Mod("E");
        _phase = Phase::DESCENT;
        _timer = 0;
        _descentStep = 0;
        CombatLog::EndSegment(instance, CombatLog::RESULT_CLEARED);
        CombatLog::EndReport(instance);
        Announce("Onyxia's fall cracks the Firepit to its roots. The floor is giving way!", true);
        ModWarn("THE FIREPIT FALLS");
        Shake(CENTER, 0.0f, SPELL_SHAKE_MEDIUM);
        Zone(_descentDecals, DECAL_CIRCLE, CENTER, 0.0f, 5.0f, DECAL_DANGER, STYLE_CRACKED);
        Cheer(100);
    }

    void DescentTick(uint32 diff)
    {
        _timer += diff;
        _runMs += diff;
        FxTick();
        // A ring of cracks a second, each farther out, with eruptions in it.
        while (_descentStep < DESCENT_CRACKS && _timer >= (_descentStep + 1) * DESCENT_CRACK_MS)
        {
            float radius = DESCENT_CRACK_STEP * float(++_descentStep);
            Zone(_descentDecals, DECAL_RING, CENTER, frand(0.0f, 2.0f * float(M_PI)), radius, DECAL_DANGER,
                STYLE_CRACKED);
            for (uint32 i = 0; i < 2 + _descentStep / 2; ++i)
            {
                float a = frand(0.0f, 2.0f * float(M_PI)), d = frand(radius - DESCENT_CRACK_STEP, radius);
                float x = CENTER.GetPositionX() + d * std::cos(a), y = CENTER.GetPositionY() + d * std::sin(a);
                Queue(Position(x, y, FloorAt(x, y)), _descentStep % 3 ? SPELL_EXPLOSION_SMALL : SPELL_EXPLOSION,
                    urand(0, 800), SPELL_SHAKE_SMALL);
            }
            Cheer(60);
            if (_descentStep == 4)
                Announce("The Ring is breaking apart beneath you!", true);
        }
        if (_descentStep == DESCENT_CRACKS && _timer >= DESCENT_THROW_MS)
        {
            ++_descentStep;
            Look(CENTER, SPELL_EXPLOSION_HUGE);
            Shake(CENTER, 0.0f, SPELL_SHAKE_MEDIUM);
            Announce("THE FIREPIT FALLS! Down into the Depths!", true);
            for (Player* hero : Living())
            {
                hero->CombatStop(true);
                if (Aura* fall = hero->AddAura(SPELL_SLOW_FALL, hero))
                {
                    fall->SetMaxDuration(12000);
                    fall->SetDuration(12000);
                }
                hero->KnockbackFrom(CENTER.GetPositionX(), CENTER.GetPositionY(), 4.0f, 16.0f);
            }
        }
        if (_timer < DESCENT_GO_MS)
            return;

        // Down they go: everyone here, with the run's records and counts (their spoils with them).
        auto carry = std::make_shared<Carry>();
        carry->records = _records;
        carry->runMs = _runMs;
        carry->kills = _kills;
        carry->clearedWave = _clearedWave;
        carry->bossesDown = _bossesDown;
        carry->majorsDown = _majorsDown;
        carry->whelpsDown = _whelpsDown;
        carry->startWave = _setup.carry ? _setup.carry->startWave : _setup.startWave;
        carry->runKey = _runKey;
        Setup below;
        below.startWave = DESCENT_WAVE + 1;
        below.carry = carry;
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource(); player && !player->IsGameMaster())
            {
                below.players.push_back(player->GetGUID());
                if (auto home = _setup.homes.find(player->GetGUID()); home != _setup.homes.end())
                    below.homes[player->GetGUID()] = home->second;
            }
        DeleteAll(_descentDecals);
        _descentDecals.clear();
        _phase = Phase::DESCENDED;
        _timer = DESCENT_WAIT_MS;
        std::lock_guard guard(registryLock);
        descents.push_back(std::move(below));
    }

public:
    // A revived Hero's protection: on (until its time, or their own attack).
    bool IsProtected(Player* player)
    {
        auto itr = _protected.find(player->GetGUID());
        if (itr == _protected.end())
            return false;
        if (_runMs < itr->second)
            return true;
        _protected.erase(itr);
        return false;
    }

    void Unprotect(Player* player)
    {
        _protected.erase(player->GetGUID());
    }

private:
    std::vector<Player*> Living() const
    {
        std::vector<Player*> living;
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
                if (player->IsAlive() && !player->IsGameMaster())
                    living.push_back(player);
        return living;
    }

    void FellNow(Record& record, std::string const& how)
    {
        record.down = true;
        ++record.deaths;
        record.deathWave = _wave;
        if (!how.empty())
            record.killer = how;
    }

    void StartWave(uint32 wave)
    {
        _wave = wave;
        // A new wave: every enemy already on the field turns to the tank (tank priority).
        if (Player* tank = Tank())
            for (ObjectGuid const& guid : _enemies)
                if (Creature* enemy = instance->GetCreature(guid); enemy && enemy->IsAlive() && enemy->AI())
                {
                    Prioritize(enemy, tank);
                    enemy->AI()->AttackStart(tank);
                }
        _waveMs = WAVE_MS;
        _waveStartMs = _runMs;
        _breather = false;
        UpdateAffixes();
        for (Player* player : Living())
            if (Record* record = RecordOf(player))
            {
                record->peakWave = _wave;
                record->peakAlive = uint32(_enemies.size());
            }

        bool bossWave = _wave % BOSS_EVERY == 0;
        _hundred = _wave == HUNDRED_WAVE;
        _hundredDown = 0;
        _hundredBosses = 0;
        uint32 count = _hundred ? HUNDRED_ENEMIES : bossWave ? 0 : std::min(WAVE_MOST_ALL,
            std::min(WAVE_MOST, WAVE_BASE + _wave / WAVE_GROWTH)
            + std::max<uint32>(_groupSize, 1) - 1);  // one more for each other Hero; a boss comes alone

        std::vector<uint32> kinds;
        for (FirepitRoster::Kind const& kind : FirepitRoster::KINDS)
            if (kind.Wave <= _wave)
                kinds.push_back(kind.Entry);
        if (kinds.size() > NEWEST_KINDS)
            kinds.erase(kinds.begin(), kinds.end() - NEWEST_KINDS);

        std::vector<uint32> fighters;
        for (uint32 entry : kinds)
            if (RoleOf(entry, false) == FORCE_MELEE)
                fighters.push_back(entry);
        uint32 healers = 0, ranged = 0;
        for (ObjectGuid const& guid : _enemies)
            if (Creature* enemy = instance->GetCreature(guid); enemy && enemy->IsAlive())
                if (Enemy* own = EnemyOf(enemy))
                {
                    healers += own->role == FORCE_HEALER ? 1 : 0;
                    ranged += own->role == FORCE_RANGED ? 1 : 0;
                }
        for (Spawn const& queued : _reinforcements)
        {
            uint8 role = RoleOf(queued.entry, queued.boss);
            healers += role == FORCE_HEALER ? 1 : 0;
            ranged += role == FORCE_RANGED ? 1 : 0;
        }
        uint32 healersNow = 0, rangedNow = 0;
        for (uint32 i = 0; i < count && !kinds.empty(); ++i)
        {
            uint32 entry = i == 0 ? kinds.back() : kinds[urand(0, uint32(kinds.size()) - 1)];
            uint8 role = RoleOf(entry, false);
            if ((role == FORCE_HEALER && (healersNow >= HEALERS_A_WAVE || healers + healersNow >= MostHealers(_wave)))
                || (role == FORCE_RANGED && ranged + rangedNow >= MostRanged(_wave)))
            {
                if (fighters.empty())
                    continue;
                entry = fighters[urand(0, uint32(fighters.size()) - 1)];
                role = FORCE_MELEE;
            }
            healersNow += role == FORCE_HEALER ? 1 : 0;
            rangedNow += role == FORCE_RANGED ? 1 : 0;
            _queue.push_back({ entry, false, SPAWN_SPREAD_MS * i / std::max<uint32>(1, count) });
        }

        std::string text = "Wave " + std::to_string(_wave);
        // A new chapter (its first wave, never a boss's): its dungeon's enemies pour in.
        uint32 chapter = (_wave - 1) / CHAPTER_WAVES;
        if ((_wave - 1) % CHAPTER_WAVES == 0 && chapter < std::size(FirepitRoster::CHAPTERS))
            text += ": the foes of " + std::string(FirepitRoster::CHAPTERS[chapter]) + " pour in!";
        std::string segment = "Wave " + std::to_string(_wave);
        if (_hundred)
        {
            text += ": KILL YOUR HUNDRED! A hundred foes pour in, and three of the Arena's champions with them!";
            segment += ": Kill Your Hundred";
            HundredBoss();
        }
        else if (bossWave)
        {
            uint32 entry = BossAt(_wave);
            _queue.push_back({ entry, true, 0 });
            if (CreatureTemplate const* info = sObjectMgr->GetCreatureTemplate(entry))
            {
                text += ": " + info->Name;
                segment += ": " + info->Name;
            }
            text += " enters the Arena!";
        }
        // The Emberforge Log: each wave its own encounter, with the affixes it is fought under.
        std::string affixes;
        for (uint8 affix : _affixes)
            affixes += (affixes.empty() ? "" : ", ") + std::string(AFFIX_NAMES[affix]);
        CombatLog::BeginSegment(instance, segment, !bossWave ? CombatLog::SEGMENT_WAVE
            : MajorAt(_wave) ? CombatLog::SEGMENT_MAJOR_BOSS : CombatLog::SEGMENT_BOSS_WAVE, affixes);
        Announce(text, bossWave);
        Cheer(bossWave ? 100 : 30);
    }

    void SpawnOne(Spawn const& spawn, Position const* place = nullptr)
    {
        // Too many alive: this one waits with the reinforcements, coming 3 sec after room opens.
        // Its own wave: one waiting with the reinforcements keeps it (a loot wave's boss earns its spoils, a major
        // starts its fight, as they would have).
        uint32 const wave = spawn.wave ? spawn.wave : _wave;
        if (_enemies.size() >= MostAlive() && !spawn.boss)    // a boss always enters, the field full or not
        {
            Spawn later = spawn;
            later.wave = wave;
            _reinforcements.push_back(later);
            return;
        }
        float angle = frand(0.0f, 2.0f * float(M_PI));
        float radius = frand(SPAWN_RADIUS_MIN, SPAWN_RADIUS_MAX);
        float x = CENTER.GetPositionX() + radius * std::cos(angle);
        float y = CENTER.GetPositionY() + radius * std::sin(angle);
        Position at = place ? *place : Position(x, y, FloorAt(x, y), angle + float(M_PI));
        TempSummon* enemy = instance->SummonCreature(spawn.entry, at);
        if (!enemy)
            return;
        Enemy* own = enemy->CustomData.GetDefault<Enemy>("titan_firepit");
        own->health = WaveHealth(wave, _groupSize);
        own->damage = WaveDamage(wave, _groupSize) * TunedDamage(spawn.entry);
        own->pressure = 1.0f + PRESSURE_DAMAGE * float(_pressure);
        own->wave = wave;
        own->boss = spawn.boss;
        own->role = RoleOf(spawn.entry, spawn.boss);
        own->look = LookOf(spawn.entry, spawn.boss);
        bool fortified = Active(AFFIX_FORTIFIED) && !spawn.boss;
        if (fortified)
            own->health *= wave > DESCENT_WAVE ? DEPTHS_FORTIFIED_HEALTH : FORTIFIED_HEALTH;
        if (_hundred && wave == HUNDRED_WAVE && !spawn.boss)
        {
            own->hundred = true;
            own->health *= HUNDRED_HEALTH;
        }
        if (spawn.boss && enemy->GetScriptName().rfind("boss_", 0) != 0
            && enemy->GetCreatureTemplate()->rank != CREATURE_ELITE_WORLDBOSS)
        {
            own->health *= BossHealth(wave);
            own->damage *= BossDamage(wave);
        }
        if (spawn.boss && MajorAt(wave))
        {
            StartMajor(enemy, MajorAt(wave));
            enemy->Yell(MAJOR_LINES[MajorAt(wave)].Enter[urand(0, 1)], LANG_UNIVERSAL);
        }
        else if (spawn.boss)
        {
            if (LadderLines const* lines = LadderLinesOf(spawn.entry))
                enemy->Yell(lines->Enter, LANG_UNIVERSAL);
            if (wave >= MECHANICS_FROM)
                _bosses[enemy->GetGUID()] = { urand(5000, ERUPTION_EVERY_MS),
                    urand(NOVA_EVERY_MS / 2, NOVA_EVERY_MS), false };
        }
        enemy->SetFaction(ENEMY_FACTION);
        enemy->SetReactState(REACT_AGGRESSIVE);
        enemy->SetHomePosition(CENTER);
        DungeonScaling::ApplyHealth(enemy);         // its health with its wave's multiplier, now it has one
        enemy->SetFullHealth();
        for (uint16 index : { UNIT_FIELD_HEALTH, UNIT_FIELD_MAXHEALTH })
            enemy->ForceValuesUpdateAtIndex(index);
        if (spawn.entry == NPC_DECKHAND)            // the Captain's crew: a share of his health
            if (Creature* boss = instance->GetCreature(_major.guid); boss && boss->IsAlive())
                ShareBossHealth(boss, enemy, ADD_SHARE);
        _enemies.push_back(enemy->GetGUID());
        // A spoils wave's boss (every 15th, every 10th in the Depths): its fall earns the run a piece of spoils (not
        // the wave the run started at).
        if (spawn.boss && IsLootWave(wave) && wave > _setup.startWave)
        {
            _lootBosses.push_back(enemy->GetGUID());
            _lootWave = wave;
        }
        if (fortified)
            enemy->AddAura(SpellOf(AFFIX_FORTIFIED), enemy);
        Engage(enemy);
    }

    // A loot wave's bosses all fallen: every Hero still in the run (standing or not) earns a piece of spoils.
    void CheckLoot()
    {
        if (_lootBosses.empty())
            return;
        for (ObjectGuid const& guid : _lootBosses)
            if (Creature* boss = instance->GetCreature(guid); boss && boss->IsAlive())
                return;
        _lootBosses.clear();
        for (auto& [guid, record] : _records)
            if (!record.left)
            {
                ++record.loot;
                record.lootWaves.push_back(_lootWave);
            }
        Announce("Wave " + std::to_string(_lootWave) + "'s boss falls: spoils for every Hero!", true);
    }

    // The bosses' mechanics (MECHANICS_FROM): each boss's timers, and the blasts on their way.
    static bool Due(uint32& ms, uint32 diff, uint32 every)
    {
        if (ms > diff)
        {
            ms -= diff;
            return false;
        }
        ms = every;
        return true;
    }

    void Mechanics(uint32 diff)
    {
        for (auto it = _bosses.begin(); it != _bosses.end();)
        {
            Creature* boss = instance->GetCreature(it->first);
            Enemy* own = boss ? boss->CustomData.Get<Enemy>("titan_firepit") : nullptr;
            if (!boss || !boss->IsAlive() || !own)
            {
                it = _bosses.erase(it);
                continue;
            }
            BossState& state = it->second;
            if (Due(state.eruptMs, diff, ERUPTION_EVERY_MS))
                Erupt(boss);
            if (own->wave >= NOVA_FROM && Due(state.novaMs, diff, NOVA_EVERY_MS))
                Nova(boss);
            if (own->wave >= ENRAGE_FROM && !state.enraged && boss->HealthBelowPct(int32(ENRAGE_BELOW)))
            {
                state.enraged = true;
                own->damage *= ENRAGE_DAMAGE;
                Announce(boss->GetName() + " is enraged!", true);
            }
            ++it;
        }
        if (!_blasts.empty())
            for (Player* hero : Living())
                if (hero->HasUnitState(UNIT_STATE_STUNNED | UNIT_STATE_FLEEING | UNIT_STATE_CONFUSED))
                    _heldUntil[hero->GetGUID()] = _runMs + HELD_GRACE_MS;
        for (std::size_t i = 0; i < _blasts.size();)
        {
            Blast& blast = _blasts[i];
            if (blast.keg)
                if (Creature* keg = instance->GetCreature(blast.keg); !keg || !keg->IsAlive())
                {
                    Defused(blast, keg);
                    _blasts.erase(_blasts.begin() + i);
                    continue;
                }
            if (blast.ms > diff)
            {
                blast.ms -= diff;
                ++i;
                continue;
            }
            Blast due = blast;
            _blasts.erase(_blasts.begin() + i);
            Detonate(due);
        }
        GrowTimers(diff);
        LaunchCannonballs();
        FxTick();
    }

    GameObject* Marker(uint32 entry, Position const& at)
    {
        return instance->SummonGameObject(entry, at.GetPositionX(), at.GetPositionY(), at.GetPositionZ(), 0.0f,
            0.0f, 0.0f, 0.0f, 1.0f, 0);
    }

    void Erupt(Creature* boss)
    {
        std::vector<Player*> heroes = Living();
        Acore::Containers::RandomShuffle(heroes);
        if (heroes.size() > ERUPTION_TARGETS)
            heroes.resize(ERUPTION_TARGETS);
        uint32 volley = ++_volleys;
        for (Player* hero : heroes)
        {
            Blast blast;
            blast.volley = volley;
            blast.source = boss->GetGUID();
            blast.at = hero->GetPosition();
            blast.radius = ERUPTION_RADIUS;
            blast.share = ERUPTION_DAMAGE;
            blast.ms = ERUPTION_DELAY_MS;
            Telegraph(blast);
            _blasts.push_back(blast);
        }
        if (!heroes.empty())
            Announce(boss->GetName() + " calls up the magma: move out of the flames!");
    }

    void Nova(Creature* boss)
    {
        Blast blast;
        blast.source = boss->GetGUID();
        blast.at = boss->GetPosition();
        blast.radius = NOVA_RADIUS;
        blast.share = NOVA_DAMAGE;
        blast.ms = NOVA_DELAY_MS;
        blast.nova = true;
        Telegraph(blast);
        boss->SetControlled(true, UNIT_STATE_ROOT);
        _blasts.push_back(blast);
        Announce(boss->GetName() + " gathers a Searing Nova: get away from it!", true);
    }

    // A control zone landing: every Hero still in it stunned, silenced, or their cast stopped and its school locked.
    void LandControl(Blast const& blast)
    {
        Creature* caster = instance->GetCreature(blast.source);
        Unit* source = caster && caster->IsAlive() ? caster : nullptr;
        for (Player* hero : Living())
        {
            if (!InShape(blast, blast.at, hero) || std::abs(hero->GetPositionZ() - blast.at.GetPositionZ()) > 6.0f
                || IsProtected(hero))
                continue;
            if (blast.control == CONTROL_INTERRUPT)
            {
                Spell* casting = hero->GetCurrentSpell(CURRENT_GENERIC_SPELL);
                if (!casting)
                    casting = hero->GetCurrentSpell(CURRENT_CHANNELED_SPELL);
                if (!casting)
                    continue;
                SpellSchoolMask school = casting->GetSpellInfo()->GetSchoolMask();
                hero->InterruptNonMeleeSpells(false);
                hero->ProhibitSpellSchool(school, CONTROL_LOCK_MS);
                ChatHandler(hero->GetSession()).SendNotification("Interrupted: you were casting in the purple!");
                continue;
            }
            landingControl = true;
            Aura* aura = (source ? source : static_cast<Unit*>(hero))->AddAura(
                blast.control == CONTROL_STUN ? SPELL_ZONE_STUN : SPELL_ZONE_SILENCE, hero);
            landingControl = false;
            if (aura)
            {
                aura->SetMaxDuration(int32(blast.controlMs));
                aura->SetDuration(int32(blast.controlMs));
            }
        }
    }

    void Detonate(Blast const& blast)
    {
        if (GameObject* marker = instance->GetGameObject(blast.marker))
            marker->Delete();
        for (ObjectGuid const& guid : blast.markers)
            if (GameObject* marker = instance->GetGameObject(guid))
                marker->Delete();
        if (blast.harmless)
            return;
        if (blast.control)
        {
            LandControl(blast);
            return;
        }
        Creature* boss = instance->GetCreature(blast.source);
        if (blast.release && boss)
            boss->SetControlled(false, UNIT_STATE_ROOT);
        if (blast.nova && boss)
            boss->SetControlled(false, UNIT_STATE_ROOT);
        if (blast.nova && (!boss || !boss->IsAlive()))
            return;                                     // a nova dies with its boss
        Position at = blast.nova ? boss->GetPosition() : blast.at;
        TempSummon* source = instance->SummonCreature(NPC_ERUPTION, at, nullptr, 2000);
        if (source)
            source->SetFaction(35);                     // friendly: its looks hit no one
        if (blast.keg)
            if (Creature* keg = instance->GetCreature(blast.keg))
                keg->DespawnOrUnsummon();
        LandLook(blast, at, source);
        Unit* attacker = blast.nova ? static_cast<Unit*>(boss) : static_cast<Unit*>(source);
        if (!attacker)
            return;
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(blast.nova ? SPELL_FIRE_NOVA
            : blast.log ? blast.log : SPELL_ERUPTION_LOG);
        if (blast.forgePool)
            LayPool(at, FORGE_POOL_RADIUS, FORGE_POOL_SHARE, 0, true);
        else if (blast.pool)
            LayPool(at, blast.poolRadius ? blast.poolRadius : blast.radius, POOL_SHARE, BLAST_POOL_MS);
        if (blast.physical && !blast.affix)
            spell = sSpellMgr->GetSpellInfo(SPELL_PHYSICAL_LOG);
        SpellSchoolMask school = blast.physical ? SPELL_SCHOOL_MASK_NORMAL : SPELL_SCHOOL_MASK_FIRE;
        float share = blast.share;
        if (Creature* boss = blast.source ? instance->GetCreature(blast.source) : nullptr)
            if (Enemy const* own = EnemyOf(boss); own && own->boss && !blast.exact)
                share = std::min(BOSS_GROUND_MOST, share * BossGround(_wave));
        if (_major.kind == MAJOR_ONYXIA && blast.source && blast.source == _major.guid)
        {
            if (blast.log == SPELL_LOG_DEEP_BREATH || blast.log == SPELL_LOG_FLAME_BREATH)
                if (Creature* her = instance->GetCreature(blast.source))
                    BreathEggs(her, blast, at);
        }
        std::vector<Player*> struck;
        for (Player* hero : Living())
            if (InShape(blast, at, hero) && std::abs(hero->GetPositionZ() - at.GetPositionZ()) <= 6.0f
                && !IsProtected(hero) && !Held(blast, hero) && !StruckByVolley(blast, hero))
                struck.push_back(hero);
        if (blast.volley && std::none_of(_blasts.begin(), _blasts.end(),
            [&blast](Blast const& other) { return other.volley == blast.volley; }))
            _volleyStruck.erase(blast.volley);
        // An affix's blow in the Depths (AffixHarm), its soak's too.
        float const harm = AffixHarm(blast.log);
        share *= harm;
        // A soak: its share split among everyone in it; left unsoaked, half of it on every Hero.
        if (blast.soak > 0.0f)
        {
            if (struck.empty())
            {
                for (Player* hero : Living())
                    if (!IsProtected(hero))
                        struck.push_back(hero);
                share = blast.soak * harm * 0.5f;
                Announce(std::string("No one caught ") + blast.soakName + ": it shakes the WHOLE arena!", true);
            }
            else
            {
                share = blast.soak * harm / float(struck.size());
                Announce(std::to_string(struck.size()) + (struck.size() == 1 ? " Hero takes" : " Heroes take")
                    + " " + blast.soakName + ": " + std::to_string(int32(std::lround(share * 100.0f))) + "% each.");
            }
        }
        if (blast.log == SPELL_LOG_DEEP_BREATH && !struck.empty())
            _major.breathHit = true;
        if (_major.kind == MAJOR_WARDEN && blast.shape == SHAPE_LINE && !struck.empty())
            _major.forgeHit = true;
        for (Player* hero : struck)
        {
            float own = share;
            // Ironbreaker: a Brittle Hero takes it twice over; every Hero it strikes is Brittle (again).
            if (blast.brittle)
            {
                uint32& until = _major.brittle[hero->GetGUID()];
                if (until > _runMs)
                    own *= 2.0f;
                until = _runMs + BRITTLE_MS;
                ChatHandler(hero->GetSession()).SendNotification("You are BRITTLE: the next Ironbreaker kills you.");
            }
            DamageInfo damage(attacker, hero,
                uint32(float(hero->GetMaxHealth()) * own * (blast.full ? 1.0f : Firepit::RoleDamageTaken(hero))), spell,
                school, SPELL_DIRECT_DAMAGE);
            Unit::CalcAbsorbResist(damage);
            attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
                damage.GetResist(), false, 0);
            Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
            if (blast.knock && hero->IsAlive())
                hero->KnockbackFrom(at.GetPositionX(), at.GetPositionY(), KNOCK_SPEED, KNOCK_UP);
            if (blast.charred && hero->IsAlive())
                Char(boss ? static_cast<Unit*>(boss) : attacker, hero);
        }
        if (blast.affix)
            AffixLanded(blast, at, struck);
    }

    // A Hero held (stunned, feared, confused) as a danger lands, or just before: it could not be dodged. A soak is
    // stood in on purpose: it still counts them.
    bool Held(Blast const& blast, Player* hero)
    {
        if (blast.soak > 0.0f)
            return false;
        auto itr = _heldUntil.find(hero->GetGUID());
        return itr != _heldUntil.end() && itr->second > _runMs;
    }

    // Overlapping rings of one Molten Eruption volley strike a Hero once (records the Hero as struck).
    bool StruckByVolley(Blast const& blast, Player* hero)
    {
        if (!blast.volley)
            return false;
        return !_volleyStruck[blast.volley].insert(hero->GetGUID()).second;
    }

    // Whether a Hero stands in a danger's shape (at: where it is centred as it goes off).
    static bool InShape(Blast const& blast, Position const& at, WorldObject const* hero)
    {
        float dx = hero->GetPositionX() - at.GetPositionX(), dy = hero->GetPositionY() - at.GetPositionY();
        float distance = std::hypot(dx, dy);
        float c = std::cos(blast.facing), s = std::sin(blast.facing);
        auto within = [&blast](float angle)
        {
            float diff = std::fabs(Position::NormalizeOrientation(angle - blast.facing));
            return std::min(diff, 2.0f * float(M_PI) - diff) <= blast.halfArc;
        };
        switch (blast.shape)
        {
            case SHAPE_CONE: return distance <= blast.radius && within(std::atan2(dy, dx));
            case SHAPE_LINE:
            {
                float along = dx * c + dy * s, side = -dx * s + dy * c;
                return along >= 0.0f && along <= blast.length && std::fabs(side) <= blast.radius;
            }
            case SHAPE_RING:                            // an arc of it, given one (Marrowgar's burning ring)
                return distance >= blast.inner && distance <= blast.radius
                    && (blast.halfArc <= 0.0f || within(std::atan2(dy, dx)));
            case SHAPE_HALF: return dx * c + dy * s >= 0.0f;
            case SHAPE_SECTOR: return within(std::atan2(dy, dx));
            default: return distance <= blast.radius;
        }
    }

    // A danger's warning on the floor: a small circle its ring; any other shape, embers along its outline (and,
    // for a half or a third of the arena, across it).
    // A decal (and its timer) of the blast's on the floor: at `at`, facing `facing`, `scale` yards of radius, in
    // `colour` (DECAL_DANGER unless said).
    // Untimed: no timer.
    void Decal(Blast& blast, uint8 decal, Position const& at, float facing, float scale,
        uint8 colour = DECAL_DANGER, int8 style = STYLE_PLAIN, bool timed = true)
    {
        float z = FloorAt(at.GetPositionX(), at.GetPositionY()) + DECAL_LIFT;
        std::vector<uint32> entries = { OutlineEntry(colour, decal) };
        if (style > STYLE_PLAIN)
            entries.push_back(StyleEntry(style, colour, decal));
        Position spot(at.GetPositionX(), at.GetPositionY(), z);
        for (uint32 entry : entries)
            if (GameObject* go = Lay(entry, spot, facing, scale))
                blast.markers.push_back(go->GetGUID());
        if (timed)
            blast.timers.push_back({ colour == DECAL_TOXIC ? TIMER_TOXIC | decal
                : colour * DECAL_SHAPES + uint32(decal), spot, facing, scale });
    }

    // A floor decal laid at its size: set before it joins the map, as the client draws it at the size first sent.
    GameObject* Lay(uint32 entry, Position const& at, float facing, float scale)
    {
        GameObject* go = new GameObject();
        if (!go->Create(instance->GenerateLowGuid<HighGuid::GameObject>(), entry, instance, PHASEMASK_NORMAL,
            at.GetPositionX(), at.GetPositionY(), at.GetPositionZ(), facing,
            G3D::Quat(0.0f, 0.0f, std::sin(facing / 2.0f), std::cos(facing / 2.0f)), 100, GO_STATE_READY))
        {
            delete go;
            return nullptr;
        }
        go->SetObjectScale(scale);
        go->SetRespawnTime(0);
        go->SetSpawnedByDefault(false);
        if (!instance->AddToMap(go))
        {
            delete go;
            return nullptr;
        }
        return go;
    }

    // A lasting zone on the floor (a pool, a wall of fire, frozen ground): its decal and texture, no timer, until
    // its owner deletes `into`'s objects.
    void Zone(std::vector<ObjectGuid>& into, uint8 decal, Position const& at, float facing, float scale, uint8 colour,
        int8 style = STYLE_PLAIN)
    {
        float z = FloorAt(at.GetPositionX(), at.GetPositionY()) + DECAL_LIFT;
        std::vector<uint32> entries = { OutlineEntry(colour, decal) };
        if (style > STYLE_PLAIN)
            entries.push_back(StyleEntry(style, colour, decal));
        for (uint32 entry : entries)
            if (GameObject* go = Lay(entry, Position(at.GetPositionX(), at.GetPositionY(), z), facing, scale))
                into.push_back(go->GetGUID());
    }

    // A lasting line zone: pieces `width` yards either side of its axis from `from` along `facing` for `length`
    // yards (as far as the arena reaches), capped at both ends.
    void ZoneLine(std::vector<ObjectGuid>& into, Position const& from, float facing, float length, float width,
        uint8 colour, int8 style = STYLE_PLAIN)
    {
        if (colour == DECAL_DANGER)
        {
            LayLine(into, nullptr, from, facing, length, width, style);
            return;
        }
        std::vector<Position> pieces;
        for (float along = width; along - width < length; along += width * 2.0f)
        {
            Position piece(from.GetPositionX() + along * std::cos(facing), from.GetPositionY() + along
                * std::sin(facing), from.GetPositionZ());
            if (piece.GetExactDist2d(&CENTER) > ARENA_RADIUS)
            {
                if (!pieces.empty())
                    break;
                continue;
            }
            pieces.push_back(piece);
        }
        for (std::size_t i = 0; i < pieces.size(); ++i)
        {
            bool first = i == 0, last = i + 1 == pieces.size();
            Zone(into, first || last ? DECAL_LINE_CAP : DECAL_LINE_MID, pieces[i],
                first && !last ? facing + float(M_PI) : facing, width, colour, style);
        }
    }

    // A red line as one decal: from `from` along `facing` for `length` yards, `width` either side of its axis, cut to
    // the arena (from where it comes in to where it leaves): its outline and style laid into `into`, and its timer
    // (blast: a warning's, laid with its others by LayTimers; none: a lasting zone, untimed). Its model's length the
    // nearest the cut line's in its half-widths.
    void LayLine(std::vector<ObjectGuid>& into, Blast* blast, Position const& from, float facing, float length,
        float width, int8 style)
    {
        float in = -1.0f, out = -1.0f;
        for (float along = 0.0f; along <= length; along += 0.5f)
        {
            Position point(from.GetPositionX() + along * std::cos(facing), from.GetPositionY() + along
                * std::sin(facing), from.GetPositionZ());
            if (point.GetExactDist2d(&CENTER) > ARENA_RADIUS)
            {
                if (in >= 0.0f)
                    break;
                continue;
            }
            if (in < 0.0f)
                in = along;
            out = along;
        }
        if (in < 0.0f || out <= in)
            return;
        float halves = (out - in) / width;
        uint32 index = uint32(std::clamp(std::lround((halves - LINE_SHORTEST) / LINE_STEP), 0L,
            long(LINE_LENGTHS - 1)));
        Position start(from.GetPositionX() + in * std::cos(facing), from.GetPositionY() + in * std::sin(facing), 0.0f);
        start.m_positionZ = FloorAt(start.GetPositionX(), start.GetPositionY()) + DECAL_LIFT;
        std::vector<uint32> entries = { GO_LINE_FIRST + index };
        if (style > STYLE_PLAIN)
            entries.push_back(GO_LINE_STYLE_FIRST + uint32(style - 1) * LINE_LENGTHS + index);
        for (uint32 entry : entries)
            if (GameObject* go = Lay(entry, start, facing, width))
                into.push_back(go->GetGUID());
        if (blast)
            blast->timers.push_back({ index, start, facing, width, true });
    }

    void DeleteAll(std::vector<ObjectGuid> const& objects)
    {
        for (ObjectGuid const& guid : objects)
            if (GameObject* go = instance->GetGameObject(guid))
                go->Delete();
    }

    // Burning ground: `share` a second within `radius` for `ms` (0: till the wave ends, a Burning Trail's), a cracked
    // red decal; never on the revival ring; each kind capped (the oldest goes): 14 blasts' pools, Molten Ground's two
    // solo (six in a group), Burning Trail's 32, Shattered Ground's craters 4. Lasting (the Forgewarden's): until its
    // fight ends, FORGE_POOLS_MOST of its own.
    void LayPool(Position const& at, float radius, float share, uint32 ms, bool lasting = false,
        uint8 kind = POOL_PLAIN)
    {
        if (at.GetExactDist2d(&CENTER) <= ARRIVAL_RADIUS + radius)
            return;
        std::size_t most = lasting ? FORGE_POOLS_MOST : kind == POOL_MOLTEN
            ? (_groupSize == 1 ? MOLTEN_POOLS_SOLO : MOLTEN_POOLS_GROUP) : kind == POOL_TRAIL ? TRAIL_MOST
            : kind == POOL_CRATER ? 4 : POOLS_MOST;
        auto ofKind = [lasting, kind](Pool const& p) { return p.lasting == lasting && p.kind == kind; };
        if (std::size_t(std::count_if(_pools.begin(), _pools.end(), ofKind)) >= most)
        {
            auto oldest = std::find_if(_pools.begin(), _pools.end(), ofKind);
            DeleteAll(oldest->markers);
            _pools.erase(oldest);
        }
        Pool pool;
        pool.at = at;
        pool.until = lasting || !ms ? std::numeric_limits<uint32>::max() : _runMs + ms;
        pool.radius = radius;
        pool.share = share;
        pool.lasting = lasting;
        pool.kind = kind;
        Zone(pool.markers, DECAL_CIRCLE, at, 0.0f, radius, DECAL_DANGER, STYLE_CRACKED);
        _pools.push_back(pool);
    }

    // A cone's or a sector's decal: the cut nearest its arc (a quarter, a third, a half), large past 15 yards.
    static uint8 ConeDecal(float halfArc, float radius)
    {
        if (halfArc < float(M_PI) * 0.29f)
            return DECAL_CONE90;
        if (halfArc < float(M_PI) * 0.42f)
            return DECAL_CONE120_LARGE;
        return radius > DECAL_LARGE ? DECAL_CONE180_LARGE : DECAL_CONE180;
    }

    // A blast's texture when it names none: the Searing Nova swirls, a burning pool's blast cracks (and the
    // arena's halves and thirds), a physical blow and a line are hazard-striped, a ring is a runic sigil.
    static int8 StyleOf(Blast const& blast)
    {
        if (blast.style != STYLE_AUTO)
            return blast.style;
        if (blast.nova)
            return STYLE_SWIRL;
        if (blast.pool || blast.shape == SHAPE_HALF || blast.shape == SHAPE_SECTOR)
            return STYLE_CRACKED;
        if (blast.physical || blast.shape == SHAPE_LINE)
            return STYLE_HAZARD;
        if (blast.shape == SHAPE_RING)
            return STYLE_RUNIC;
        return STYLE_PLAIN;
    }

    // The blast's warning on the floor: its shape's decal in its colour and texture, its timer growing to the edge as
    // it comes. A line is laid in pieces along its axis (as far as the arena reaches), capped at both ends.
    void Telegraph(Blast& blast)
    {
        blast.total = std::max<uint32>(1, blast.ms);
        blast.timerWindUp = 0;
        while (blast.timerWindUp + 1u < TIMER_WIND_UPS_MS.size()
            && TIMER_WIND_UPS_MS[blast.timerWindUp + 1] <= blast.ms)
            ++blast.timerWindUp;
        uint8 colour = blast.colour;
        int8 style = StyleOf(blast);
        switch (blast.shape)
        {
            case SHAPE_CIRCLE:
                Decal(blast, DECAL_CIRCLE, blast.at, 0.0f, blast.radius, colour, style);
                break;
            case SHAPE_RING:                            // its middle marked safe
                Decal(blast, DECAL_RING, blast.at, 0.0f, blast.radius, colour, style);
                if (blast.inner > 1.0f)
                    Decal(blast, DECAL_CIRCLE, blast.at, 0.0f, blast.inner * 0.9f, DECAL_SAFE, STYLE_PLAIN,
                        false);
                break;
            case SHAPE_CONE:
            case SHAPE_SECTOR:                          // toxic's sixth of a circle its own (Heigan's sections)
                Decal(blast, colour == DECAL_TOXIC && blast.halfArc < float(M_PI) / 5.0f ? uint8(DECAL_CONE60_LARGE)
                    : ConeDecal(blast.halfArc, blast.radius), blast.at, blast.facing, blast.radius, colour, style);
                break;
            case SHAPE_HALF:
                Decal(blast, DECAL_CONE180_LARGE, blast.at, blast.facing, blast.radius, colour, style);
                break;
            case SHAPE_LINE:
            {
                float width = std::max(0.5f, blast.radius), step = width * 2.0f;
                if (colour == DECAL_DANGER)
                {
                    LayLine(blast.markers, &blast, blast.at, blast.facing, blast.length, width, style);
                    break;
                }
                std::vector<Position> pieces;
                for (float along = width; along - width < blast.length; along += step)
                {
                    Position piece(blast.at.GetPositionX() + along * std::cos(blast.facing),
                        blast.at.GetPositionY() + along * std::sin(blast.facing), blast.at.GetPositionZ());
                    if (piece.GetExactDist2d(&CENTER) > ARENA_RADIUS)
                    {
                        if (!pieces.empty())
                            break;
                        continue;
                    }
                    pieces.push_back(piece);
                }
                for (std::size_t i = 0; i < pieces.size(); ++i)
                {
                    bool first = i == 0, last = i + 1 == pieces.size();
                    if (first || last)
                        Decal(blast, DECAL_LINE_CAP, pieces[i], first && !last ? blast.facing + float(M_PI)
                            : blast.facing, width, colour, style);
                    else
                        Decal(blast, DECAL_LINE_MID, pieces[i], blast.facing, width, colour, style);
                }
                break;
            }
            default:
                break;
        }
        LayTimers(blast);
    }

    // A blast's timers laid once its warning has no more left than their wind-up: each grows (in its model) from
    // the middle (a cone's apex; a line's axis, across only) to the edge just as the blow lands.
    void LayTimers(Blast& blast)
    {
        if (blast.timers.empty() || blast.ms > TIMER_WIND_UPS_MS[blast.timerWindUp] + TIMER_EVERY_MS / 2)
            return;
        uint32 lineFirst = GO_LINE_TIMER_FIRST + uint32(blast.timerWindUp) * LINE_LENGTHS;
        for (TimerSpot const& spot : blast.timers)
            if (GameObject* go = Lay(spot.line ? lineFirst + spot.entry : TimerEntry(spot.entry, blast.timerWindUp),
                spot.at, spot.facing, spot.scale))
                blast.markers.push_back(go->GetGUID());
        blast.timers.clear();
    }

    void GrowTimers(uint32 diff)
    {
        _timerMs += diff;
        if (_timerMs < TIMER_EVERY_MS)
            return;
        _timerMs = 0;
        for (Blast& blast : _blasts)
            LayTimers(blast);
    }

    // ---- The blows' looks ------------------------------------------------------------------------------------

    // A look at a point: a friendly, invisible source casting it on itself.
    void Look(Position const& at, uint32 spell)
    {
        if (TempSummon* source = instance->SummonCreature(NPC_ERUPTION, at, nullptr, 3000))
        {
            source->SetFaction(35);
            source->CastSpell(source, spell, true);
        }
    }

    // The camera shaken for every Hero within range of the point (any range: everyone).
    void Shake(Position const& at, float range, uint32 spell)
    {
        for (Player* hero : Living())
            if (!range || hero->GetExactDist2d(&at) <= range)
                hero->CastSpell(hero, spell, true);
    }

    void Queue(Position const& at, uint32 spell, uint32 delayMs, uint32 shake = 0, float shakeRange = 0.0f)
    {
        Fx fx;
        fx.at = at;
        fx.spell = spell;
        fx.due = _runMs + delayMs;
        fx.shake = shake;
        fx.shakeRange = shakeRange;
        _fx.push_back(fx);
    }

    void FxTick()
    {
        for (auto it = _fx.begin(); it != _fx.end();)
        {
            if (it->due > _runMs)
            {
                ++it;
                continue;
            }
            Fx fx = *it;
            it = _fx.erase(it);
            if (fx.spell)
                Look(fx.at, fx.spell);
            if (fx.shake)
                Shake(fx.at, fx.shakeRange, fx.shake);
        }
    }

    // A point of the blast's area, `along` (0 to 1) of its reach out and `side` (-1 to 1) of its width.
    Position PointIn(Blast const& blast, Position const& at, float along, float side) const
    {
        float angle = blast.facing, distance = blast.radius * along;
        if (blast.shape == SHAPE_CONE || blast.shape == SHAPE_SECTOR || blast.shape == SHAPE_HALF)
            angle += side * (blast.shape == SHAPE_HALF ? float(M_PI) / 2.0f : blast.halfArc) * 0.8f;
        float x = at.GetPositionX() + distance * std::cos(angle), y = at.GetPositionY() + distance * std::sin(angle);
        return Position(x, y, FloorAt(x, y));
    }

    // How a blast looks as it lands, by its shape: a circle's fire nova (a cannonball's explosion), a line's chain of
    // explosions racing out from its source, a cone's dust (a physical blow) or fire across its width, a ring's ring
    // of blasts, half or a third of the arena erupting all over; the ground shaking under those near.
    void LandLook(Blast const& blast, Position const& at, TempSummon* source)
    {
        switch (blast.shape)
        {
            case SHAPE_LINE:
            {
                float step = 10.0f;
                uint32 i = 0;
                for (float along = 2.0f; along <= blast.length; along += step, ++i)
                {
                    float x = at.GetPositionX() + along * std::cos(blast.facing);
                    float y = at.GetPositionY() + along * std::sin(blast.facing);
                    if (std::hypot(x - CENTER.GetPositionX(), y - CENTER.GetPositionY()) > ARENA_RADIUS)
                        break;
                    Queue(Position(x, y, FloorAt(x, y)), SPELL_EXPLOSION_SMALL, i * 60, SPELL_SHAKE_SMALL, step);
                }
                return;
            }
            case SHAPE_CONE:
            {
                uint32 look = blast.physical ? SPELL_DUST_BLAST : SPELL_EXPLOSION_SMALL;
                for (float side : { -0.8f, 0.0f, 0.8f })
                    Queue(PointIn(blast, at, 0.75f, side), look, side == 0.0f ? 0 : 80);
                Queue(PointIn(blast, at, 0.4f, 0.0f), look, 40, SPELL_SHAKE_SMALL, blast.radius + 4.0f);
                if (Creature* boss = instance->GetCreature(blast.source))
                    boss->HandleEmoteCommand(EMOTE_ONESHOT_ATTACK1H);
                return;
            }
            case SHAPE_RING:
                for (uint32 i = 0; i < 8; ++i)
                {
                    float a = float(i) * float(M_PI) / 4.0f, d = (blast.inner + blast.radius) / 2.0f;
                    float x = at.GetPositionX() + d * std::cos(a), y = at.GetPositionY() + d * std::sin(a);
                    Queue(Position(x, y, FloorAt(x, y)), SPELL_EXPLOSION_SMALL, i * 40);
                }
                Shake(at, blast.radius + 6.0f, SPELL_SHAKE_SMALL);
                return;
            case SHAPE_HALF:
            case SHAPE_SECTOR:
                for (uint32 i = 0; i < 14; ++i)
                    Queue(PointIn(blast, at, frand(0.15f, 0.95f), frand(-1.0f, 1.0f)),
                        i % 3 ? SPELL_EXPLOSION_SMALL : SPELL_EXPLOSION, urand(0, 700));
                Shake(at, 0.0f, SPELL_SHAKE_SMALL);
                return;
            default:
                break;
        }
        if (blast.keg)
        {
            Look(at, SPELL_EXPLOSION);
            Shake(at, blast.radius + 15.0f, SPELL_SHAKE_MEDIUM);
        }
        else if (blast.cannon)
        {
            Look(at, SPELL_EXPLOSION);
            Shake(at, blast.radius + 8.0f, SPELL_SHAKE_SMALL);
        }
        else if (source)
            source->CastSpell(source, SPELL_FIRE_NOVA, true);
        if (blast.nova)
            Shake(at, blast.radius + 6.0f, SPELL_SHAKE_MEDIUM);
    }

    // ---- The Ashfleet Captain's guns ---------------------------------------------------------------------------

    // Six cannons (and a powder keg by each) run out round the rim, facing the middle; a salute fired as he enters.
    void RunOutTheGuns()
    {
        for (uint8 i = 0; i < ASHFLEET_CANNONS; ++i)
        {
            float a = float(i) * 2.0f * float(M_PI) / ASHFLEET_CANNONS + float(M_PI) / ASHFLEET_CANNONS;
            float facing = Position::NormalizeOrientation(a + float(M_PI));
            float x = CENTER.GetPositionX() + (ARENA_RADIUS - 3.0f) * std::cos(a);
            float y = CENTER.GetPositionY() + (ARENA_RADIUS - 3.0f) * std::sin(a);
            float z = FloorAt(x, y);
            if (GameObject* cannon = instance->SummonGameObject(GO_ASHFLEET_CANNON, x, y, z, facing, 0.0f, 0.0f,
                std::sin(facing / 2.0f), std::cos(facing / 2.0f), 0))
                _major.props.push_back(cannon->GetGUID());
            float kx = x + 2.5f * std::cos(a + float(M_PI) / 2.0f), ky = y + 2.5f * std::sin(a + float(M_PI) / 2.0f);
            if (GameObject* keg = instance->SummonGameObject(GO_POWDER_KEG, kx, ky, FloorAt(kx, ky), facing, 0.0f,
                0.0f, std::sin(facing / 2.0f), std::cos(facing / 2.0f), 0))
                _major.props.push_back(keg->GetGUID());
            Position muzzle(x + 1.5f * std::cos(facing), y + 1.5f * std::sin(facing), z + 1.2f);
            _major.cannons.push_back(muzzle);
            Queue(muzzle, SPELL_MUZZLE_FLASH, 800 + i * 300);
            Queue(muzzle, SPELL_EXPLOSION_SMALL, 850 + i * 300, i + 1 == ASHFLEET_CANNONS ? SPELL_SHAKE_SMALL : 0);
        }
    }

    // A cannonball at a point: its warning now, the nearest cannon firing as it comes in, an explosion as it lands.
    void CannonShot(Creature* boss, Position const& at, float radius, uint32 ms)
    {
        if (_major.cannons.empty())
            return;
        Blast blast = Circle(at, radius, 0.2f);
        uint8 best = 0;
        for (uint8 i = 1; i < _major.cannons.size(); ++i)
            if (_major.cannons[i].GetExactDist2d(&at) < _major.cannons[best].GetExactDist2d(&at))
                best = i;
        blast.cannon = uint8(best + 1);
        Danger(boss, blast, ms);
    }

    // Each cannonball fired so it lands as its warning runs out: its flight timed from its cannon.
    void LaunchCannonballs()
    {
        for (Blast& blast : _blasts)
        {
            if (!blast.cannon || blast.launched || blast.cannon > _major.cannons.size())
                continue;
            Position const& muzzle = _major.cannons[blast.cannon - 1];
            uint32 flight = uint32(muzzle.GetExactDist(&blast.at) / CANNONBALL_SPEED * 1000.0f);
            if (blast.ms > flight)
                continue;
            blast.launched = true;
            if (TempSummon* gun = instance->SummonCreature(NPC_ERUPTION, muzzle, nullptr, flight + 2000))
            {
                gun->SetFaction(35);
                gun->CastSpell(gun, SPELL_MUZZLE_FLASH, true);
                gun->CastSpell(blast.at.GetPositionX(), blast.at.GetPositionY(), blast.at.GetPositionZ() + 0.5f,
                    SPELL_CANNONBALL, true);
            }
        }
    }

    // A volley: a cannonball under each Hero and `extra` more about the arena.
    void Volley(Creature* boss, uint8 extra, float radius, uint32 ms)
    {
        for (Player* hero : Living())
            CannonShot(boss, hero->GetPosition(), radius, ms);
        for (uint8 i = 0; i < extra; ++i)
        {
            float a = frand(0.0f, 2.0f * float(M_PI)), d = frand(ARRIVAL_RADIUS + 6.0f, ARENA_RADIUS - 8.0f);
            float x = CENTER.GetPositionX() + d * std::cos(a), y = CENTER.GetPositionY() + d * std::sin(a);
            CannonShot(boss, Position(x, y, FloorAt(x, y)), radius, ms);
        }
    }

    // A lit Powder Keg rolled in 9 to 13 yd from a Hero (on the floor, off the revival ring): rooted, passive, half a
    // Hero's health (more for more Heroes); its fuse a 12 sec warning on the floor.
    void RollKeg(Creature* boss)
    {
        std::vector<Player*> heroes = Living();
        if (heroes.empty())
            return;
        Player* near = heroes[urand(0, uint32(heroes.size()) - 1)];
        Position at;
        for (uint32 tries = 0; tries < 12; ++tries)
        {
            float a = frand(0.0f, 2.0f * float(M_PI)), d = frand(9.0f, 13.0f);
            float x = near->GetPositionX() + d * std::cos(a), y = near->GetPositionY() + d * std::sin(a);
            float out = std::hypot(x - CENTER.GetPositionX(), y - CENTER.GetPositionY());
            at = Position(x, y, FloorAt(x, y));
            if (out <= ARENA_RADIUS - 4.0f && out >= ARRIVAL_RADIUS + KEG_RADIUS)
                break;
        }
        TempSummon* keg = instance->SummonCreature(NPC_POWDER_KEG, at, nullptr, KEG_FUSE_MS + 5000);
        if (!keg)
            return;
        keg->SetFaction(ENEMY_FACTION);
        keg->SetReactState(REACT_PASSIVE);
        keg->SetControlled(true, UNIT_STATE_ROOT);
        uint32 health = 0;
        for (Player* hero : heroes)
            health += hero->GetMaxHealth();
        health = uint32(float(health) / float(heroes.size()) * KEG_HEALTH * (1.0f + 0.3f * float(heroes.size() - 1)));
        keg->SetMaxHealth(std::max<uint32>(1, health));
        keg->SetFullHealth();
        _major.kegs.push_back(keg->GetGUID());
        Look(at, SPELL_DUST_BLAST);
        Blast fuse = Circle(at, KEG_RADIUS, KEG_SHARE);
        fuse.keg = keg->GetGUID();
        fuse.source = boss->GetGUID();
        fuse.style = STYLE_PLAIN;
        Danger(boss, fuse, KEG_FUSE_MS);
        Announce("A lit Powder Keg rolls in: destroy it before it blows, or blow it next to the Captain!");
    }

    // A keg destroyed before its fuse ran out: a puff, no blast; next to the Captain, it blasts him and stuns him.
    void Defused(Blast const& blast, Creature* keg)
    {
        DeleteAll(blast.markers);
        Position at = keg ? keg->GetPosition() : blast.at;
        Look(at, SPELL_EXPLOSION_SMALL);
        Creature* boss = instance->GetCreature(_major.guid);
        if (!boss || !boss->IsAlive() || _major.kind != MAJOR_CAPTAIN || boss->GetExactDist2d(&at) > KEG_BOSS_RANGE)
            return;
        Look(boss->GetPosition(), SPELL_EXPLOSION);
        Shake(at, 20.0f, SPELL_SHAKE_SMALL);
        uint32 hurt = uint32(float(boss->GetMaxHealth()) * KEG_BOSS_SHARE);
        Unit::DealDamage(boss, boss, std::min(hurt, boss->GetHealth() > 1 ? boss->GetHealth() - 1 : 0u));
        boss->SetControlled(true, UNIT_STATE_STUNNED);
        _major.stunUntil = _runMs + KEG_STUN_MS;
        boss->Yell("ARGH! Me own powder!", LANG_UNIVERSAL);
        Announce("The keg blows up in the Captain's face: he's stunned!", true);
    }

    // Ashfleet Deckhands boarding from the cannons: two, one more for every two more Heroes (4 at most).
    void Boarders()
    {
        if (_major.cannons.empty())
            return;
        uint8 count = uint8(std::min<std::size_t>(DECKHANDS_MOST, 2 + (Living().size() - 1) / 2));
        std::vector<Position> from = _major.cannons;
        Acore::Containers::RandomShuffle(from);
        for (uint8 i = 0; i < count; ++i)
        {
            Position const& muzzle = from[i % from.size()];
            float a = std::atan2(CENTER.GetPositionY() - muzzle.GetPositionY(),
                CENTER.GetPositionX() - muzzle.GetPositionX());
            float x = muzzle.GetPositionX() + 4.0f * std::cos(a), y = muzzle.GetPositionY() + 4.0f * std::sin(a);
            Position at(x, y, FloorAt(x, y), a);
            Look(muzzle, SPELL_MUZZLE_FLASH);
            SpawnOne(Spawn{ NPC_DECKHAND, false, 0, 0 }, &at);
        }
        Announce("Deckhands board the Arena: the Ashfleet's crew joins the fight!");
    }

    // Stray cannon fire: two shots about the arena (never the revival ring).
    void StrayFire(Creature* boss)
    {
        for (uint8 i = 0; i < STRAY_SHOTS; ++i)
        {
            float a = frand(0.0f, 2.0f * float(M_PI)), d = frand(ARRIVAL_RADIUS + 6.0f, ARENA_RADIUS - 6.0f);
            float x = CENTER.GetPositionX() + d * std::cos(a), y = CENTER.GetPositionY() + d * std::sin(a);
            CannonShot(boss, Position(x, y, FloorAt(x, y)), 6.0f, 2500);
        }
    }

    // ---- The Forgewarden's runeforges --------------------------------------------------------------------------

    // Six runeforges round the rim, facing the middle, each flaring up as it enters (their mouths in _major.cannons).
    void RaiseRuneforges()
    {
        for (uint8 i = 0; i < RUNEFORGES; ++i)
        {
            float a = float(i) * 2.0f * float(M_PI) / RUNEFORGES;
            float facing = Position::NormalizeOrientation(a + float(M_PI));
            float x = CENTER.GetPositionX() + (ARENA_RADIUS - 3.0f) * std::cos(a);
            float y = CENTER.GetPositionY() + (ARENA_RADIUS - 3.0f) * std::sin(a);
            float z = FloorAt(x, y);
            if (GameObject* forge = instance->SummonGameObject(GO_RUNEFORGE, x, y, z, facing, 0.0f, 0.0f,
                std::sin(facing / 2.0f), std::cos(facing / 2.0f), 0))
                _major.props.push_back(forge->GetGUID());
            Position mouth(x + 1.5f * std::cos(facing), y + 1.5f * std::sin(facing), z + 1.5f);
            _major.cannons.push_back(mouth);
            Queue(mouth, SPELL_EXPLOSION_SMALL, 600 + i * 250, i + 1 == RUNEFORGES ? SPELL_SHAKE_SMALL : 0);
        }
    }

    // The runeforge nearest a point (its index), or the farthest.
    uint8 ForgeNear(Position const& at, bool farthest = false) const
    {
        uint8 best = 0;
        for (uint8 i = 1; i < _major.cannons.size(); ++i)
        {
            float d = _major.cannons[i].GetExactDist2d(&at), b = _major.cannons[best].GetExactDist2d(&at);
            if (farthest ? d > b : d < b)
                best = i;
        }
        return best;
    }

    // A Rune Blast: a beam from a runeforge across the arena through `at`, the forge flaring as it fires.
    void RuneBlast(Creature* boss, uint8 forge, Position const& at, float share, uint32 ms)
    {
        if (forge >= _major.cannons.size())
            return;
        Position const& mouth = _major.cannons[forge];
        Blast line = Circle(Position(mouth.GetPositionX(), mouth.GetPositionY(), FloorAt(mouth.GetPositionX(),
            mouth.GetPositionY())), RUNE_BLAST_HALF_WIDTH, share);
        line.shape = SHAPE_LINE;
        line.facing = mouth.GetAngle(&at);
        line.length = ARENA_RADIUS * 2.0f;
        Danger(boss, line, ms);
        Queue(mouth, SPELL_MUZZLE_FLASH, ms > 600 ? ms - 600 : 0);
        Queue(mouth, SPELL_EXPLOSION_SMALL, ms);
    }

    // Rune Blasts at Heroes (two in its Meltdown), each from the forge farthest from its Hero: the beam crosses the
    // whole arena.
    void RuneBlasts(Creature* boss)
    {
        std::vector<Player*> heroes = Living();
        if (heroes.empty() || _major.cannons.empty())
            return;
        Acore::Containers::RandomShuffle(heroes);
        std::size_t count = std::min<std::size_t>(heroes.size(), _major.enraged ? 2 : 1);
        for (std::size_t i = 0; i < count; ++i)
            RuneBlast(boss, ForgeNear(heroes[i]->GetPosition(), true), heroes[i]->GetPosition(), RUNE_BLAST_SHARE,
                RUNE_BLAST_MS);
        Announce("A runeforge charges a Rune Blast: step off the beam!");
    }

    // Molten Bolts: lobbed from the nearest forges at Heroes (one alone, two, three among 4 or more), each leaving
    // burning ground for the rest of the fight. Drop them at the edge!
    void MoltenBolts(Creature* boss, bool solo)
    {
        std::vector<Player*> heroes = Living();
        if (heroes.empty() || _major.cannons.empty())
            return;
        Acore::Containers::RandomShuffle(heroes);
        std::size_t count = std::min<std::size_t>(heroes.size(), solo ? 1 : heroes.size() >= 4 ? 3 : 2);
        for (std::size_t i = 0; i < count; ++i)
        {
            Blast bolt = Circle(heroes[i]->GetPosition(), BOLT_RADIUS, BOLT_SHARE);
            bolt.forgePool = true;
            bolt.style = STYLE_CRACKED;
            bolt.cannon = uint8(ForgeNear(bolt.at) + 1);
            Danger(boss, bolt, BOLTS_MS);
        }
        Announce("Molten Bolts arc from the runeforges: carry them to the edge, the ground they hit burns for good!",
            true);
    }

    // Overload: two forges fire beams that cross on a Hero.
    void Overload(Creature* boss)
    {
        Player* hero = RandomHero();
        if (!hero || _major.cannons.size() < 2)
            return;
        std::vector<uint8> forges;
        for (uint8 i = 0; i < _major.cannons.size(); ++i)
            if (_major.cannons[i].GetExactDist2d(hero) > 20.0f)
                forges.push_back(i);
        if (forges.size() < 2)
            return;
        Acore::Containers::RandomShuffle(forges);
        RuneBlast(boss, forges[0], hero->GetPosition(), OVERLOAD_SHARE, OVERLOAD_MS);
        RuneBlast(boss, forges[1], hero->GetPosition(), OVERLOAD_SHARE, OVERLOAD_MS);
        Announce("Two runeforges OVERLOAD on " + hero->GetName() + ": get out of the crossing beams!", true);
    }

    // ---- The major bosses and Marked for Carnage ------------------------------------------------------------

    // The boss a boss wave brings: a major at Carnage waves, else the ladder's.
    static uint32 BossAt(uint32 wave)
    {
        if (uint8 major = MajorAt(wave))
            return MAJOR_ENTRIES[major];
        return BOSSES[(std::max<uint32>(wave, BOSS_EVERY) / BOSS_EVERY - 1) % std::size(BOSSES)];
    }

    // A danger of a major boss's, warned on the floor and set off ms later (its shape's fields set by the caller).
    Blast& Danger(Creature* boss, Blast blast, uint32 ms)
    {
        blast.source = boss->GetGUID();
        blast.ms = ms;
        Telegraph(blast);
        _blasts.push_back(blast);
        return _blasts.back();
    }

    Blast Circle(Position const& at, float radius, float share)
    {
        Blast blast;
        blast.at = at;
        blast.radius = radius;
        blast.share = share;
        return blast;
    }

    // A frontal cone (the boss rooted, facing its victim, until it lands).
    void Cone(Creature* boss, float radius, float halfArc, float share, uint32 ms, bool physical, char const* name)
    {
        if (Unit* victim = boss->GetVictim())
            boss->SetFacingToObject(victim);
        boss->SetControlled(true, UNIT_STATE_ROOT);
        Blast blast = Circle(boss->GetPosition(), radius, share);
        blast.shape = SHAPE_CONE;
        blast.facing = boss->GetOrientation();
        blast.halfArc = halfArc;
        blast.physical = physical;
        blast.release = true;
        Danger(boss, blast, ms);
        Announce(boss->GetName() + " winds up " + name + ": get behind it or away!");
    }

    // Circles under up to `most` Heroes' feet.
    void UnderHeroes(Creature* boss, uint32 most, float radius, float share, uint32 ms, bool pool)
    {
        std::vector<Player*> heroes = Living();
        Acore::Containers::RandomShuffle(heroes);
        if (heroes.size() > most)
            heroes.resize(most);
        for (Player* hero : heroes)
        {
            Blast blast = Circle(hero->GetPosition(), radius, share);
            blast.pool = pool;
            Danger(boss, blast, ms);
        }
    }

    // A third of the arena (about its centre), facing `angle`.
    void Third(Creature* boss, float angle, float share, uint32 ms)
    {
        Blast blast = Circle(CENTER, ARENA_RADIUS, share);
        blast.shape = SHAPE_SECTOR;
        blast.facing = angle;
        blast.halfArc = float(M_PI) / 3.0f;
        Danger(boss, blast, ms);
    }

    // ---- The Ironbound Colossus --------------------------------------------------------------------------------

    // Its Ironbreaker: a cone before it, Brittle on everyone it strikes, twice on the Brittle (exact).
    void Ironbreaker(Creature* boss)
    {
        if (Unit* victim = boss->GetVictim())
            boss->SetFacingToObject(victim);
        boss->SetControlled(true, UNIT_STATE_ROOT);
        Blast blast = Circle(boss->GetPosition(), IRONBREAKER_REACH, IRONBREAKER_SHARE);
        blast.shape = SHAPE_CONE;
        blast.facing = boss->GetOrientation();
        blast.halfArc = float(M_PI) / 4.0f;
        blast.physical = true;
        blast.release = true;
        blast.exact = true;
        blast.brittle = true;
        Danger(boss, blast, IRONBREAKER_MS);
        Announce(boss->GetName() + " raises the Ironbreaker: EVERYONE out of the front, tank too!", true);
    }

    // Its Forge Hammer: a soak on a Hero other than its tank, its share split among everyone in it.
    void ForgeHammer(Creature* boss, bool solo)
    {
        std::vector<Player*> heroes = Living();
        if (heroes.empty())
            return;
        Unit* tank = boss->GetVictim();
        std::vector<Player*> marked;
        for (Player* hero : heroes)
            if (hero != tank || heroes.size() == 1)
                marked.push_back(hero);
        Player* hero = marked[urand(0, uint32(marked.size()) - 1)];
        Blast blast = Circle(hero->GetPosition(), HAMMER_RADIUS, 0.0f);
        blast.soak = solo ? HAMMER_SOLO : HAMMER_TOTAL;
        blast.exact = true;
        blast.physical = true;
        blast.colour = DECAL_SAFE;
        Danger(boss, blast, HAMMER_MS);
        Announce(solo ? "The Forge Hammer falls on you: brace!"
            : "The Forge Hammer falls on " + hero->GetName() + ": STACK IN THE CIRCLE, three or more!", true);
    }

    // Its Magma Conduits: lines from it toward Heroes, across the arena.
    void MagmaConduits(Creature* boss, bool solo)
    {
        std::vector<Player*> heroes = Living();
        Acore::Containers::RandomShuffle(heroes);
        if (heroes.size() > (solo ? 1u : CONDUIT_TARGETS))
            heroes.resize(solo ? 1u : CONDUIT_TARGETS);
        for (Player* hero : heroes)
        {
            Blast line = Circle(boss->GetPosition(), CONDUIT_HALF_WIDTH, CONDUIT_SHARE);
            line.shape = SHAPE_LINE;
            line.facing = boss->GetAngle(hero);
            line.length = ARENA_RADIUS * 2.0f;
            Danger(boss, line, CONDUIT_MS);
        }
        if (!heroes.empty())
            Announce(boss->GetName() + " opens its Magma Conduits: step off the lines!");
    }

    // Its Flame Vents: it runs to the middle of the arena (rooted already in its Core Shatter: it is there); the
    // walls rise as it arrives.
    void FlameVents(Creature* boss)
    {
        if (_major.ventsUntil || _major.ventsRunning)
            return;
        _major.ventsRunning = true;
        _major.ventsRunUntil = _runMs + VENTS_RUN_MOST_MS;
        if (!_major.phase)
        {
            boss->SetReactState(REACT_PASSIVE);
            boss->AttackStop();
            boss->GetMotionMaster()->Clear();
            boss->GetMotionMaster()->MovePoint(0, CENTER.GetPositionX(), CENTER.GetPositionY(),
                CENTER.GetPositionZ());
        }
        Announce(boss->GetName() + " charges to the middle of the arena: its FLAME VENTS are coming!", true);
    }

    // The walls: rows of burning markers from the middle to the edge, a third of the arena apart, still for the
    // warning.
    void RaiseVents(Creature* boss)
    {
        ClearVents();
        _major.ventsAngle = frand(0.0f, 2.0f * float(M_PI));
        _major.ventsActiveAt = _runMs + VENTS_WARNING_MS;
        _major.ventsUntil = _major.ventsActiveAt + VENTS_MS;
        uint32 lasts = VENTS_WARNING_MS + VENTS_MS + 1000;
        for (uint8 wall = 0; wall < 3; ++wall)
        {
            float angle = _major.ventsAngle + 2.0f * float(M_PI) * float(wall) / 3.0f;
            for (float r = VENTS_INNER; r < ARENA_RADIUS - 1.0f; r += VENTS_SPACING)
            {
                float x = CENTER.GetPositionX() + r * std::cos(angle), y = CENTER.GetPositionY() + r * std::sin(angle);
                TempSummon* marker = instance->SummonCreature(NPC_ERUPTION, Position(x, y, FloorAt(x, y), angle),
                    nullptr, lasts);
                if (!marker)
                    continue;
                marker->SetFaction(35);                 // friendly: its flames hit no one, the vents' burn does
                marker->SetReactState(REACT_PASSIVE);
                marker->AddAura(SPELL_LOW_POLY_FIRE, marker);
                _major.ventMarkers.push_back(marker->GetGUID());
            }
        }
        Announce(boss->GetName() + " splits the arena in three: the FLAME VENTS ignite in 3 sec, stay out of the "
            "walls!", true);
    }

    void ClearVents()
    {
        for (ObjectGuid const& guid : _major.ventMarkers)
            if (Creature* marker = instance->GetCreature(guid))
                marker->DespawnOrUnsummon();
        _major.ventMarkers.clear();
        _major.ventsUntil = 0;
    }

    // The run to the middle, the walls rising (still: what burns is exactly where the flames stand), their burn,
    // their end.
    void VentsTick(Creature* boss, uint32 diff)
    {
        if (_major.ventsRunning && (_major.phase || boss->GetExactDist2d(&CENTER) <= 3.0f
            || _runMs >= _major.ventsRunUntil))
        {
            _major.ventsRunning = false;
            boss->SetReactState(REACT_AGGRESSIVE);
            if (!_major.phase)
            {
                boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(), CENTER.GetPositionZ(),
                    boss->GetOrientation());
                boss->SetControlled(true, UNIT_STATE_ROOT);
                Engage(boss);
            }
            RaiseVents(boss);
        }
        if (!_major.ventsUntil)
            return;
        if (_runMs >= _major.ventsUntil)
        {
            ClearVents();
            if (!_major.phase)
                boss->SetControlled(false, UNIT_STATE_ROOT);
            Announce("The Flame Vents die down.");
            return;
        }
        if (_runMs < _major.ventsActiveAt || !Due(_major.ventsCheckMs, diff, VENTS_CHECK_MS))
            return;
        for (Player* hero : Living())
            if (InVent(hero))
                Burn(boss, hero, VENTS_SHARE * float(VENTS_CHECK_MS) / 1000.0f, SPELL_ERUPTION_LOG);
    }

    // A Hero standing in one of the walls (from the middle to the edge).
    bool InVent(Player* hero) const
    {
        float dx = hero->GetPositionX() - CENTER.GetPositionX();
        float dy = hero->GetPositionY() - CENTER.GetPositionY();
        float first = _major.ventsAngle;
        for (uint8 i = 0; i < 3; ++i)
        {
            float angle = first + 2.0f * float(M_PI) * float(i) / 3.0f;
            float along = dx * std::cos(angle) + dy * std::sin(angle);
            float side = -dx * std::sin(angle) + dy * std::cos(angle);
            if (along >= 0.0f && std::fabs(side) <= VENTS_HALF_WIDTH)
                return true;
        }
        return false;
    }

    // What runs through the whole fight, its phases too: the Forge Heat, and the burning edge closing in.
    void ColossusAlways(Creature* boss, uint32 diff)
    {
        _major.fightMs += diff;
        VentsTick(boss, diff);
        if (Due(_major.heatMs, diff, HEAT_EVERY_MS))
        {
            float share = std::min(HEAT_MOST, HEAT_SHARE + HEAT_RAMP * float(_major.fightMs / HEAT_RAMP_MS));
            if (_major.edgeRadius > 0.0f)
                share *= HEAT_BROKEN;
            for (Player* hero : Living())
                Burn(boss, hero, share, SPELL_ERUPTION_LOG);
        }
        if (_major.edgeRadius > EDGE_LEAST && Due(_major.edgeMs, diff, EDGE_SHRINK_EVERY_MS))
        {
            _major.edgeRadius = std::max(EDGE_LEAST, _major.edgeRadius - EDGE_STEP);
            LayForgeEdge();
            Announce("The forge closes in: " + std::to_string(int32(_major.edgeRadius)) + " yards left!");
        }
    }

    // The burning edge's embers, at its reach now.
    void LayForgeEdge()
    {
        DeleteAll(_major.edgeMarkers);
        _major.edgeMarkers.clear();
        float step = 4.0f / std::max(_major.edgeRadius, 1.0f);
        for (float a = 0.0f; a < 2.0f * float(M_PI); a += step)
        {
            float x = CENTER.GetPositionX() + _major.edgeRadius * std::cos(a);
            float y = CENTER.GetPositionY() + _major.edgeRadius * std::sin(a);
            if (GameObject* marker = Marker(GO_EMBERS, Position(x, y, FloorAt(x, y))))
                _major.edgeMarkers.push_back(marker->GetGUID());
        }
    }

    // Core Shatter's Slag Cores: about the arena (nearer if a spot will not take one), each channelling into the
    // Colossus, each CORE_SHARE of its maximum health (their own template's is a plain creature's: its wave factor
    // alone left them a sliver).
    void RaiseCores(Creature* boss)
    {
        uint32 count = Living().size() <= 1 ? SHATTER_CORES - 1 : SHATTER_CORES;
        float turn = frand(0.0f, 2.0f * float(M_PI));
        for (uint32 i = 0; i < count; ++i)
        {
            float angle = turn + 2.0f * float(M_PI) * float(i) / float(count);
            TempSummon* core = nullptr;
            for (float radius : { CORE_RADIUS, CORE_RADIUS_NEAR })
            {
                float x = CENTER.GetPositionX() + radius * std::cos(angle);
                float y = CENTER.GetPositionY() + radius * std::sin(angle);
                core = instance->SummonCreature(NPC_SLAG_CORE, Position(x, y, FloorAt(x, y), angle + float(M_PI)));
                if (core)
                    break;
            }
            if (!core)
                continue;
            core->SetFaction(ENEMY_FACTION);
            core->SetReactState(REACT_PASSIVE);
            core->SetControlled(true, UNIT_STATE_ROOT);
            Enemy* own = core->CustomData.GetDefault<Enemy>("titan_firepit");
            own->wave = _wave;
            ShareBossHealth(boss, core, CORE_SHARE);
            core->SetFacingToObject(boss);
            core->SetGuidValue(UNIT_FIELD_CHANNEL_OBJECT, boss->GetGUID());
            core->SetUInt32Value(UNIT_CHANNEL_SPELL, SPELL_ECHO_CHANNEL);
            _major.cores.push_back(core->GetGUID());
        }
    }

    void DespawnCores()
    {
        for (ObjectGuid const& guid : _major.cores)
            if (Creature* core = instance->GetCreature(guid))
                core->DespawnOrUnsummon(Milliseconds(core->IsAlive() ? 0 : CORPSE_MS));
        _major.cores.clear();
    }

    // Core Shatter's course: shockwaves rolling out band by band; it ends when every core is down (its core
    // exposed) or at 20 sec with one still up (Overpressure).
    void ShatterTick(Creature* boss, uint32 diff)
    {
        if (Due(_major.shockMs, diff, SHOCK_EVERY_MS))
        {
            uint8 band = _major.shockBand++ % SHOCK_BANDS;
            Blast wave = Circle(boss->GetPosition(), SHOCK_BAND * float(band + 1), SHOCK_SHARE);
            if (band)
            {
                wave.shape = SHAPE_RING;
                wave.inner = SHOCK_BAND * float(band);
            }
            Danger(boss, wave, SHOCK_MS);
        }
        bool standing = false;
        for (ObjectGuid const& guid : _major.cores)
            if (Creature* core = instance->GetCreature(guid); core && core->IsAlive())
                standing = true;
        _major.phaseMs = _major.phaseMs > diff ? _major.phaseMs - diff : 0;
        if (standing && _major.phaseMs)
            return;
        DespawnCores();
        _major.phase = 0;
        _major.taken = 1.0f;
        boss->ApplySpellImmune(0, IMMUNITY_DAMAGE, SPELL_SCHOOL_MASK_ALL, false);
        boss->SetControlled(false, UNIT_STATE_ROOT);
        if (standing)
        {
            for (Player* hero : Living())
                Burn(boss, hero, OVERPRESSURE_SHARE, SPELL_ERUPTION_LOG);
            if (Enemy* own = EnemyOf(boss))
                own->damage *= OVERPRESSURE_DAMAGE;
            Look(boss->GetPosition(), SPELL_EXPLOSION_HUGE);
            Shake(boss->GetPosition(), 0.0f, SPELL_SHAKE_MEDIUM);
            Announce("OVERPRESSURE! A Slag Core held: the blast all but kills everyone, and the Colossus grows "
                "stronger!", true);
        }
        else
        {
            _major.exposedUntil = _runMs + PHASE_MS;
            Announce("Every core is down: the Colossus is EXPOSED, 20% more damage for 12 sec!", true);
        }
        Engage(boss);
    }

    void StartMajor(Creature* boss, uint8 kind)
    {
        _major = Major();
        _major.guid = boss->GetGUID();
        _major.kind = kind;
        switch (kind)
        {
            case MAJOR_CAPTAIN: _major.thresholds = { 70, 35 }; _major.enrageAt = 30; break;
            case MAJOR_COLOSSUS: _major.thresholds = { 70, 35 }; _major.enrageAt = 25; break;
            case MAJOR_MATRON: _major.thresholds = { 65, 30 }; break;
            case MAJOR_WARDEN: _major.thresholds = { 70, 35 }; _major.enrageAt = 25; break;
            case MAJOR_CHAMPION: _major.thresholds = { 75, 50, 25 }; _major.enrageAt = 10; break;
            default: break;
        }
        _major.t1 = 8000;
        _major.t2 = 14000;
        _major.t3 = 20000;
        _major.t4 = 12000;
        if (kind == MAJOR_MATRON)
            if (Enemy* own = EnemyOf(boss))
                own->health *= MATRON_HEALTH;
        if (kind == MAJOR_WARDEN)
        {
            RaiseRuneforges();
            _major.t1 = 8000;                           // Crush
            _major.t2 = 6000;                           // Rune Blast
            _major.t3 = 11000;                          // Molten Bolts
            _major.t4 = 20000;                          // Searing Brand
            if (Enemy* own = EnemyOf(boss))
                own->health *= WARDEN_HEALTH;
        }
        if (kind == MAJOR_COLOSSUS)
        {
            _major.t1 = 9000;                           // Ironbreaker
            _major.t2 = 6000;                           // Molten Rupture
            _major.hammerMs = 15000;
            _major.conduitMs = 21000;
            _major.heatMs = HEAT_EVERY_MS;
            _major.ventsMs = VENTS_FIRST_MS;
            if (Enemy* own = EnemyOf(boss))
                own->health *= COLOSSUS_HEALTH;
        }
        if (kind == MAJOR_CAPTAIN)
        {
            RunOutTheGuns();
            _major.kegMs = 9000;
            _major.deckhandMs = 15000;
            _major.strayMs = 5000;
        }
        if (kind == MAJOR_ONYXIA)                       // her eggs laid on her first tick (her health set by then)
        {
            _major.phase = 1;
            _major.size = uint8(std::clamp<std::size_t>(Living().size(), 1, MOST_PLAYERS));
            _major.biteMs = 9000;
            _major.sweepMs = 15000;
            if (Enemy* own = EnemyOf(boss))
            {
                own->health *= ONYXIA_HEALTH;
                if (_groupSize <= 1)                    // alone: a flat 10M, a ten-minute fight's worth
                {
                    own->health = 1.0f;
                    DungeonScaling::ApplyHealth(boss);
                    if (boss->GetMaxHealth())
                        own->health = float(ONYXIA_SOLO_HEALTH) / float(boss->GetMaxHealth());
                }                                       // (the spawn applies it after)
            }
        }
        if (kind == MAJOR_MARROWGAR)                    // his floor set on his first tick (his health set by then)
        {
            _major.phase = 1;
            _major.size = uint8(std::clamp<std::size_t>(Living().size(), 1, MOST_PLAYERS));
            _major.creeping = _major.size >= CREEPING_FROM;
            if (Enemy* own = EnemyOf(boss))
            {
                own->health *= MARROW_HEALTH;
                if (_groupSize <= 1)                    // alone: a flat 11M, a ten-minute fight's worth
                {
                    own->health = 1.0f;
                    DungeonScaling::ApplyHealth(boss);
                    if (boss->GetMaxHealth())
                        own->health = float(MARROW_SOLO_HEALTH) / float(boss->GetMaxHealth());
                }
            }
        }
        if (kind == MAJOR_HEIGAN || kind == MAJOR_IGNIS)    // their floors set on their first ticks
        {
            _major.size = uint8(std::clamp<std::size_t>(Living().size(), 1, MOST_PLAYERS));
            if (Enemy* own = EnemyOf(boss))
            {
                own->health *= kind == MAJOR_IGNIS ? IGNIS_HEALTH : HEIGAN_HEALTH;
                if (_groupSize <= 1)                    // alone: a flat 12M, a ten-minute fight's worth
                {
                    own->health = 1.0f;
                    DungeonScaling::ApplyHealth(boss);
                    if (boss->GetMaxHealth())
                        own->health = float(kind == MAJOR_IGNIS ? IGNIS_SOLO_HEALTH : HEIGAN_SOLO_HEALTH)
                            / float(boss->GetMaxHealth());
                }
            }
        }
        // Onyxia's, Marrowgar's, Heigan's and Ignis's clocks are their own (10 min, every one of their turns); the
        // others' the Carnage clock's.
        _carnageMs = kind == MAJOR_ONYXIA ? ONYXIA_CARNAGE_MS : kind == MAJOR_MARROWGAR ? MARROW_CLOCK_MS
            : kind == MAJOR_HEIGAN ? HEIGAN_CLOCK_MS : kind == MAJOR_IGNIS ? IGNIS_CLOCK_MS
            : IsCarnage(_wave) ? CARNAGE_MS : 0;
        if (_carnageMs)
            Announce("MARKED FOR CARNAGE: defeat " + boss->GetName() + " within " + std::to_string(_carnageMs / 60000)
                + " minutes, or the arena detonates!", true);
    }

    // Each update with a major boss: its phases (queued, never two at once), its enrage, its abilities.
    void MajorTick(uint32 diff)
    {
        if (!_major.guid)
            return;
        Creature* boss = instance->GetCreature(_major.guid);
        if (!boss || !boss->IsAlive())
        {
            EndMajor(boss);
            return;
        }
        if (_major.stunUntil && _runMs >= _major.stunUntil)
        {
            _major.stunUntil = 0;
            boss->SetControlled(false, UNIT_STATE_STUNNED);
        }
        if (_major.kind == MAJOR_ONYXIA)
        {
            OnyxiaTick(boss, diff);
            return;
        }
        if (_major.kind == MAJOR_MARROWGAR)
        {
            MarrowTick(boss, diff);
            return;
        }
        if (_major.kind == MAJOR_HEIGAN)
        {
            HeiganTick(boss, diff);
            return;
        }
        if (_major.kind == MAJOR_IGNIS)
        {
            IgnisTick(boss, diff);
            return;
        }
        uint8 health = uint8(boss->GetHealthPct());
        while (!_major.thresholds.empty() && health <= _major.thresholds.front())
        {
            _major.queued.push_back(_major.thresholds.front());
            _major.thresholds.erase(_major.thresholds.begin());
        }
        if (_major.enrageAt && !_major.enraged && health <= _major.enrageAt)
        {
            _major.enraged = true;
            _major.enragePending = true;
        }
        if (_major.kind == MAJOR_COLOSSUS)
            ColossusAlways(boss, diff);
        if (_major.phase)
        {
            PhaseTick(boss, diff);
            return;
        }
        if (_major.enragePending)
        {
            _major.enragePending = false;
            Enrage(boss);
        }
        if (!_major.queued.empty())
        {
            _major.phase = _major.queued.front();
            _major.queued.erase(_major.queued.begin());
            StartPhase(boss);
            return;
        }
        auto due = [diff](uint32& ms, uint32 every)
        {
            if (ms > diff)
            {
                ms -= diff;
                return false;
            }
            ms = every;
            return true;
        };
        bool solo = Living().size() <= 1;
        switch (_major.kind)
        {
            case MAJOR_CAPTAIN:
                if (due(_major.t1, 18000))
                    if (Player* hero = RandomHero())
                    {
                        Blast line = Circle(boss->GetPosition(), 1.5f, 0.2f);
                        line.shape = SHAPE_LINE;
                        line.facing = boss->GetAngle(hero);
                        line.length = ARENA_RADIUS * 2.0f;
                        Danger(boss, line, 4000);
                        Announce(boss->GetName() + " lays a Powder Line: step off it!");
                    }
                if (due(_major.t2, 24000))
                    Cone(boss, 8.0f, float(M_PI) / 4.0f, 0.25f, 3000, true, "a Cutlass Sweep");
                if (due(_major.kegMs, _major.enraged ? KEG_STAND_EVERY_MS : KEG_EVERY_MS))
                    for (std::size_t k = 0; k < (Living().size() >= 3 ? 2u : 1u); ++k)
                        RollKeg(boss);
                if (due(_major.deckhandMs, _major.enraged ? DECKHANDS_STAND_EVERY_MS : DECKHANDS_EVERY_MS))
                    Boarders();
                if (due(_major.strayMs, STRAY_EVERY_MS))
                    StrayFire(boss);
                // Final Stand: the guns fire on every Hero, 9 sec apart.
                if (_major.enraged && due(_major.t3, BROADSIDE_EVERY_MS))
                {
                    Volley(boss, 2, 6.0f, 3000);
                    Announce("BROADSIDE! The Ashfleet's guns are on you, keep moving!");
                }
                break;
            case MAJOR_COLOSSUS:
                if (due(_major.t1, IRONBREAKER_EVERY_MS))
                    Ironbreaker(boss);
                // While the vents burn (and it runs to raise them), nothing else lands on the floor: one thing to read.
                if (_major.ventsUntil || _major.ventsRunning)
                    break;
                if (due(_major.t2, RUPTURE_EVERY_MS))
                {
                    UnderHeroes(boss, solo ? 1 : RUPTURE_TARGETS, RUPTURE_RADIUS, RUPTURE_SHARE, RUPTURE_MS, true);
                    Announce(boss->GetName() + "'s Molten Rupture: move out, and keep the floor clear!");
                }
                if (due(_major.hammerMs, HAMMER_EVERY_MS))
                    ForgeHammer(boss, solo);
                if (due(_major.conduitMs, CONDUIT_EVERY_MS))
                    MagmaConduits(boss, solo);
                if (due(_major.ventsMs, VENTS_EVERY_MS))
                    FlameVents(boss);
                break;
            // The Matron: her fire spit on up to 3 Heroes every 12 sec, the Mandibles every 11, the Cinderweb every 22
            // (twice as often as she began; her health MATRON_HEALTH times a major's).
            case MAJOR_MATRON:
                if (due(_major.t1, MATRON_SPIT_EVERY_MS))
                {
                    UnderHeroes(boss, solo ? 1 : MATRON_SPIT_TARGETS, 4.0f, 0.18f, 4000, true);
                    Announce(boss->GetName() + " spits fire: move away!");
                }
                if (due(_major.t2, MATRON_MANDIBLES_EVERY_MS))
                    Cone(boss, 7.0f, float(M_PI) / 4.0f, 0.23f, 3000, true, "its Rending Mandibles");
                if (due(_major.t3, MATRON_WEB_EVERY_MS))
                    Cinderweb(boss);
                break;
            case MAJOR_WARDEN:
                if (due(_major.t1, FORGE_CRUSH_EVERY_MS))
                    Cone(boss, FORGE_CRUSH_REACH, float(M_PI) / 3.0f, FORGE_CRUSH_SHARE, FORGE_CRUSH_MS, true,
                        "a Forge Crush");
                if (due(_major.t2, _major.enraged ? RUNE_BLAST_MELTDOWN_MS : RUNE_BLAST_EVERY_MS))
                    RuneBlasts(boss);
                if (due(_major.t3, _major.enraged ? BOLTS_MELTDOWN_MS : BOLTS_EVERY_MS))
                    MoltenBolts(boss, solo);
                if (due(_major.t4, FORGE_BRAND_EVERY_MS))
                    if (Player* hero = RandomHero())
                        BrandHero(hero, false);
                break;
            case MAJOR_CHAMPION:
                if (due(_major.t1, 20000))
                    Cone(boss, 8.0f, float(M_PI) / 4.0f, 0.25f, 3000, true, "a Champion Cleave");
                if (due(_major.t2, 25000))
                {
                    UnderHeroes(boss, 1, 4.0f, 0.18f, 4000, false);
                    Announce(boss->GetName() + " takes a Blazing Shot: move!");
                }
                if (due(_major.t3, 35000))
                {
                    Third(boss, frand(0.0f, 2.0f * float(M_PI)), 0.2f, 5000);
                    Announce(boss->GetName() + " Challenges the Crowd: leave the marked third!", true);
                }
                if (_major.weapon && due(_major.t4, _major.weapon == 3 ? 20000 : 24000))
                    WeaponStrike(boss);
                break;
            default:
                break;
        }
    }

    Player* RandomHero()
    {
        std::vector<Player*> heroes = Living();
        return heroes.empty() ? nullptr : heroes[urand(0, uint32(heroes.size()) - 1)];
    }

    // The Matron's Cinderweb: three web lines across the arena for 15 sec after a 5 sec warning, each held by a
    // Web Anchor (20% of an enemy's health) whose death takes its line; touching one slows by 30% for 3 sec.
    void Cinderweb(Creature* boss)
    {
        for (uint32 i = 0; i < 3; ++i)
        {
            Web web;
            web.angle = frand(0.0f, float(M_PI));
            float offset = frand(-25.0f, 25.0f), across = web.angle + float(M_PI) / 2.0f;
            web.center = Position(CENTER.GetPositionX() + offset * std::cos(across),
                CENTER.GetPositionY() + offset * std::sin(across), CENTER.GetPositionZ());
            web.activeAt = _runMs + 5000;
            web.until = web.activeAt + 15000;
            // Its line, 80 yd through its middle: an arcane band of runes (its 1.5 yd reach either side).
            Position from(web.center.GetPositionX() - 40.0f * std::cos(web.angle),
                web.center.GetPositionY() - 40.0f * std::sin(web.angle), web.center.GetPositionZ());
            ZoneLine(web.markers, from, web.angle, 80.0f, 1.5f, DECAL_ARCANE, STYLE_RUNIC);
            if (TempSummon* anchor = instance->SummonCreature(NPC_WEB_ANCHOR, Position(web.center.GetPositionX(),
                web.center.GetPositionY(), FloorAt(web.center.GetPositionX(), web.center.GetPositionY()))))
            {
                anchor->SetFaction(ENEMY_FACTION);
                anchor->SetReactState(REACT_PASSIVE);
                anchor->SetControlled(true, UNIT_STATE_ROOT);
                Enemy* own = anchor->CustomData.GetDefault<Enemy>("titan_firepit");
                own->wave = _wave;
                ShareBossHealth(boss, anchor, ADD_SHARE);
                web.anchor = anchor->GetGUID();
            }
            _webs.push_back(web);
        }
        Announce(boss->GetName() + " spins a Cinderweb: avoid the lines, or break their anchors!", true);
    }

    void WebsTick()
    {
        for (std::size_t i = 0; i < _webs.size();)
        {
            Web& web = _webs[i];
            Creature* anchor = instance->GetCreature(web.anchor);
            if (_runMs >= web.until || !anchor || !anchor->IsAlive())
            {
                for (ObjectGuid const& guid : web.markers)
                    if (GameObject* marker = instance->GetGameObject(guid))
                        marker->Delete();
                if (anchor)
                    anchor->DespawnOrUnsummon(Milliseconds(anchor->IsAlive() ? 0 : CORPSE_MS));
                _webs.erase(_webs.begin() + i);
                continue;
            }
            if (_runMs >= web.activeAt)
            {
                float c = std::cos(web.angle), s = std::sin(web.angle);
                for (Player* hero : Living())
                {
                    float dx = hero->GetPositionX() - web.center.GetPositionX();
                    float dy = hero->GetPositionY() - web.center.GetPositionY();
                    if (std::fabs(-dx * s + dy * c) <= 1.5f)
                        hero->AddAura(SPELL_CINDERWEB, hero);
                }
            }
            ++i;
        }
    }

    // The Champion's weapon signature.
    void WeaponStrike(Creature* boss)
    {
        switch (_major.weapon)
        {
            case 1:
                if (Player* hero = RandomHero())
                {
                    Blast line = Circle(boss->GetPosition(), 2.0f, 0.22f);
                    line.shape = SHAPE_LINE;
                    line.facing = boss->GetAngle(hero);
                    line.length = ARENA_RADIUS * 2.0f;
                    line.physical = true;
                    Danger(boss, line, 4000);
                    Announce(boss->GetName() + "'s Crushing Line: step off it!");
                }
                break;
            case 2:
            {
                Blast ring = Circle(boss->GetPosition(), 12.0f, 0.22f);
                ring.shape = SHAPE_RING;
                ring.inner = 6.0f;
                Danger(boss, ring, 5000);
                Announce(boss->GetName() + "'s Ring of Embers: get close or far!", true);
                break;
            }
            case 3:
                Cone(boss, 10.0f, float(M_PI) / 2.0f, 0.28f, 4000, true, "an Executioner's Arc");
                break;
            default:
                break;
        }
    }

    // ---- Onyxia, Queen of the Firepit -------------------------------------------------------------------------------

    // A point `radius` yards from the middle at `angle` (0 north, a quarter turn west), on the floor.
    Position OnyAt(float angle, float radius) const
    {
        float x = CENTER.GetPositionX() + radius * std::cos(angle);
        float y = CENTER.GetPositionY() + radius * std::sin(angle);
        return Position(x, y, FloorAt(x, y), angle);
    }

    static float GateAngle(uint8 side)
    {
        return side ? -float(M_PI) / 2.0f : float(M_PI) / 2.0f;
    }

    static char const* SideName(uint8 side)
    {
        return side ? "East" : "West";
    }

    // A Double Deep Breath's pale pocket: on her flank, where its diagonal crosses the gates' lane.
    Position Pocket(uint8 side) const
    {
        return OnyAt(GateAngle(side), POCKET_OFFSET);
    }

    // A lane's line: through its point, along its angle, its half-width.
    void LaneLine(uint8 lane, Position& through, float& angle, float& half) const
    {
        through = CENTER;
        half = LANE_DIAG_HALF;
        switch (lane)
        {
            case LANE_GATES: angle = -float(M_PI) / 2.0f; half = LANE_GATE_HALF; break;
            case LANE_D1: angle = -3.0f * float(M_PI) / 4.0f; break;
            case LANE_D2: angle = 3.0f * float(M_PI) / 4.0f; break;
            case LANE_D1_POCKET: angle = -3.0f * float(M_PI) / 4.0f; through = Pocket(0); break;
            case LANE_NS: angle = 0.0f; half = LANE_NS_HALF; break;
            default: angle = 3.0f * float(M_PI) / 4.0f; through = Pocket(1); break;
        }
    }

    // Where a lane meets the circle of `radius` (back: its other end).
    Position LaneEnd(uint8 lane, bool back, float radius) const
    {
        Position through;
        float angle, half;
        LaneLine(lane, through, angle, half);
        if (back)
            angle += float(M_PI);
        float ox = through.GetPositionX() - CENTER.GetPositionX(), oy = through.GetPositionY() - CENTER.GetPositionY();
        float c = std::cos(angle), s = std::sin(angle);
        float b = ox * c + oy * s, k = ox * ox + oy * oy - radius * radius;
        float t = -b + std::sqrt(std::max(0.0f, b * b - k));
        float x = through.GetPositionX() + t * c, y = through.GetPositionY() + t * s;
        return Position(x, y, FloorAt(x, y), angle);
    }

    // A lane as a danger: from beyond one edge to beyond the other (its decal cut to the arena).
    Blast LaneBlast(uint8 lane, float share)
    {
        Position through;
        float angle, half;
        LaneLine(lane, through, angle, half);
        float x = through.GetPositionX() - 60.0f * std::cos(angle);
        float y = through.GetPositionY() - 60.0f * std::sin(angle);
        Blast blast = Circle(Position(x, y, CENTER.GetPositionZ()), half, share);
        blast.shape = SHAPE_LINE;
        blast.facing = angle;
        blast.length = 120.0f;
        return blast;
    }

    // ---- Her harm and her tracker ----

    // A share of the Hero's maximum health, whole (no role's cut), in her name; Charred Flesh with it.
    void OnyHurt(Unit* attacker, Player* hero, float share, uint32 logSpell, bool physical = false,
        bool charred = false)
    {
        if (!attacker || !hero->IsAlive() || IsProtected(hero))
            return;
        if (_major.kind == MAJOR_ONYXIA)
            share *= CommandDealt();                    // Brood Command (the damage hook skips her script's blows)
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        if (!spell)
            spell = sSpellMgr->GetSpellInfo(SPELL_ERUPTION_LOG);
        SpellSchoolMask school = physical ? SPELL_SCHOOL_MASK_NORMAL : SPELL_SCHOOL_MASK_FIRE;
        DamageInfo damage(attacker, hero, uint32(float(hero->GetMaxHealth()) * share), spell, school,
            SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        _onyDealing = true;
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
            damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
        _onyDealing = false;
        if (charred && hero->IsAlive())
            Char(attacker, hero);
    }

    // Charred Flesh: a stack more (four at most), its time fresh.
    void Char(Unit* source, Player* hero)
    {
        if (Aura* aura = hero->GetAura(SPELL_CHARRED_FLESH))
        {
            aura->SetStackAmount(uint8(std::min<uint32>(CHARRED_MOST, aura->GetStackAmount() + 1u)));
            aura->RefreshDuration();
        }
        else if (source)
            source->AddAura(SPELL_CHARRED_FLESH, hero);
    }

    // The boss mods add-on (Emberforge_BossMods, EFBM): bars, warnings, the tracker's lines.
    void Mod(std::string const& payload)
    {
        std::string const message = std::string("EFBM\t") + payload;
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
            {
                WorldPacket data;
                ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
                player->SendDirectMessage(&data);
            }
    }

    void ModBar(std::string const& id, uint32 ms, std::string const& label, char const* icon)
    {
        Mod("B~" + id + "~" + std::to_string(ms) + "~" + label + "~" + icon);
    }

    void ModWarn(std::string const& text, char const* colour = "ff7020")
    {
        Mod("W~" + text + "~" + colour);
    }

    // The tracker (each second): the wave, her health and clock; the mark; her eggs; Brood Command.
    void OnyStatus(Creature* boss)
    {
        std::array<std::string, 4> now;
        uint32 left = _carnageMs / 1000;
        now[0] = "Wave " + std::to_string(_wave) + "  |  Onyxia " + std::to_string(int32(boss->GetHealthPct()))
            + "%  |  " + std::to_string(left / 60) + ":" + (left % 60 < 10 ? "0" : "") + std::to_string(left % 60)
            + " to the Firepit's fall";
        now[1] = _major.markText;
        now[2] = "Eggs on the floor: " + std::to_string(_major.eggs.size()) + " (don't step on them)";
        if (_major.command)
            now[3] = "Brood Command x" + std::to_string(_major.command) + ": she takes "
                + std::to_string(int32(std::lround((1.0f - CommandTaken()) * 100.0f))) + "% less, her brood deals "
                + std::to_string(int32(std::lround((CommandDealt() - 1.0f) * 100.0f))) + "% more";
        for (uint8 i = 0; i < now.size(); ++i)
            if (now[i] != _major.status[i])
            {
                _major.status[i] = now[i];
                Mod(now[i].empty() ? "Z~" + std::to_string(i + 1) : "S~" + std::to_string(i + 1) + "~" + now[i]);
            }
    }

    // ---- Her eggs ----

    // Eggs on the floor at once: more with more Heroes.
    uint32 EggsWanted() const
    {
        return std::min<uint32>(EGGS_MOST, EGGS_BASE + EGGS_A_HERO * _major.size);
    }

    // A boss's add (or egg): `share` of the boss's health, its own template's and its wave's set aside.
    void ShareBossHealth(Creature* boss, Creature* add, float share)
    {
        HealthTo(add, std::max<uint32>(1, uint32(float(boss->GetMaxHealth()) * share)));
    }

    // An add's health set to want outright (its scaling's multiplier fitted to it, so a rescale keeps it).
    void HealthTo(Creature* add, uint32 want)
    {
        Enemy* own = add->CustomData.GetDefault<Enemy>("titan_firepit");
        own->health = 1.0f;
        DungeonScaling::ApplyHealth(add);
        if (float now = float(add->GetMaxHealth()); now > 0.0f)
            own->health = float(want) / now;
        DungeonScaling::ApplyHealth(add);
        if (add->GetMaxHealth() < want * 9 / 10 || add->GetMaxHealth() > want * 11 / 10)
            add->SetMaxHealth(want);                    // not scaled here: set outright
        add->SetFullHealth();
        for (uint16 index : { UNIT_FIELD_HEALTH, UNIT_FIELD_MAXHEALTH })
            add->ForceValuesUpdateAtIndex(index);
    }

    // An add or egg of hers: her share of health (its own template's set aside), her damage.
    void OnyScale(Creature* boss, Creature* add, float share)
    {
        Enemy const* her = EnemyOf(boss);
        Enemy* own = add->CustomData.GetDefault<Enemy>("titan_firepit");
        own->health = 1.0f;
        own->damage = her ? her->damage : 1.0f;
        own->pressure = her ? her->pressure : 1.0f;
        own->wave = _wave;
        own->scripted = true;
        add->SetFaction(ENEMY_FACTION);
        add->SetHomePosition(CENTER);
        ShareBossHealth(boss, add, share);
    }

    // Where an egg may lie: on the floor between her reach and the rim, clear of the pads, the other eggs and (laid
    // during the fight) the Heroes.
    bool EggSpotFree(Position const& at, bool clearOfHeroes) const
    {
        float out = at.GetExactDist2d(&CENTER);
        if (out < EGG_INNER || out > ARENA_RADIUS - EGG_RIM)
            return false;
        for (uint8 side = 0; side < 2; ++side)
            if (at.GetExactDist2d(OnyAt(GateAngle(side), GATE_PAD_RADIUS)) < EGG_PAD_CLEAR
                || at.GetExactDist2d(Pocket(side)) < EGG_PAD_CLEAR)
                return false;
        for (uint8 lane : { LANE_D1, LANE_D2, LANE_D1_POCKET, LANE_D2_POCKET })
            for (bool back : { false, true })
            {
                Position pad = LaneEnd(lane, back, lane == LANE_D1 || lane == LANE_D2 ? BRAZIER_PAD_RADIUS
                    : POCKET_PAD_RADIUS);
                if (at.GetExactDist2d(&pad) < EGG_PAD_CLEAR)
                    return false;
            }
        for (ObjectGuid const& guid : _major.eggs)
            if (Creature* egg = instance->GetCreature(guid); egg && egg->GetExactDist2d(&at) < EGG_SPACING)
                return false;
        if (clearOfHeroes)
            for (Player* hero : Living())
                if (hero->GetExactDist2d(&at) < EGG_HERO_CLEAR)
                    return false;
        return true;
    }

    // An egg somewhere free on the floor: rooted, passive, out of reach of every attack (only a touch, or her
    // breath, hatches it).
    bool LayEgg(Creature* boss, bool clearOfHeroes)
    {
        for (uint8 tries = 0; tries < 30; ++tries)
        {
            float a = frand(0.0f, 2.0f * float(M_PI));
            float r = std::sqrt(frand(EGG_INNER * EGG_INNER, (ARENA_RADIUS - EGG_RIM) * (ARENA_RADIUS - EGG_RIM)));
            Position at = OnyAt(a, r);
            if (!EggSpotFree(at, clearOfHeroes))
                continue;
            at.SetOrientation(frand(0.0f, 2.0f * float(M_PI)));
            TempSummon* egg = instance->SummonCreature(NPC_ONYXIAN_EGG, at);
            if (!egg)
                return false;
            OnyScale(boss, egg, EGG_SHARE);
            egg->SetReactState(REACT_PASSIVE);
            egg->SetControlled(true, UNIT_STATE_ROOT);
            egg->SetUnitFlag(UNIT_FLAG_NOT_SELECTABLE | UNIT_FLAG_NON_ATTACKABLE);
            egg->ApplySpellImmune(0, IMMUNITY_DAMAGE, SPELL_SCHOOL_MASK_ALL, true);
            _major.eggs.push_back(egg->GetGUID());
            return true;
        }
        return false;
    }

    // The floor topped up to its count (at most `most` this time); how many were laid.
    uint32 LayEggs(Creature* boss, uint32 most, bool clearOfHeroes)
    {
        uint32 laid = 0;
        while (_major.eggs.size() < EggsWanted() && laid < most && LayEgg(boss, clearOfHeroes))
            ++laid;
        return laid;
    }

    // An egg cracked open: its whelps out, at `hero` if one touched it (else at the nearest Hero).
    void Hatch(Creature* boss, Creature* egg, uint8 whelps, Player* hero)
    {
        for (uint8 i = 0; i < whelps; ++i)
            if (Creature* whelp = SpawnWhelp(boss, egg->GetPosition()); whelp && hero && hero->IsAlive()
                && whelp->AI())
                whelp->AI()->AttackStart(hero);
        egg->DespawnOrUnsummon();
    }

    // Her breath over eggs: each hatches at once.
    void BreathEggs(Creature* boss, Blast const& blast, Position const& at)
    {
        uint32 hatched = 0;
        for (auto it = _major.eggs.begin(); it != _major.eggs.end();)
        {
            Creature* egg = instance->GetCreature(*it);
            if (!egg || !egg->IsAlive() || !InShape(blast, at, egg))
            {
                ++it;
                continue;
            }
            Hatch(boss, egg, BREATH_WHELPS, nullptr);
            it = _major.eggs.erase(it);
            ++hatched;
        }
        if (hatched)
            Announce(std::string("Her breath hatches ") + std::to_string(hatched) + (hatched == 1 ? " egg" : " eggs")
                + ": WHELPS!", true);
    }

    // Each add tick: an egg a Hero walks into hatches (a whelp for them); the floor topped up now and then.
    void EggsTick(Creature* boss, uint32 elapsed)
    {
        std::vector<Player*> const heroes = Living();
        for (auto it = _major.eggs.begin(); it != _major.eggs.end();)
        {
            Creature* egg = instance->GetCreature(*it);
            if (!egg || !egg->IsAlive())
            {
                it = _major.eggs.erase(it);
                continue;
            }
            Player* toucher = nullptr;
            for (Player* hero : heroes)
                if (!IsProtected(hero) && hero->GetExactDist2d(egg) <= EGG_TOUCH
                    && std::abs(hero->GetPositionZ() - egg->GetPositionZ()) <= 4.0f)
                    toucher = hero;
            if (!toucher)
            {
                ++it;
                continue;
            }
            ++_major.touched;
            Hatch(boss, egg, _major.phase >= 4 ? 2 : 1, toucher);
            ChatHandler(toucher->GetSession()).SendNotification("You stepped on an egg: a whelp hatches!");
            Announce(Clean(toucher->GetName()) + " steps on an egg: a whelp hatches!");
            it = _major.eggs.erase(it);
        }
        _major.eggMs += elapsed;
        if (_major.eggMs < EGG_RELAY_MS || _major.falls)
            return;
        _major.eggMs = 0;
        if (uint32 laid = LayEggs(boss, EGG_RELAY_MOST, true))
            Announce(std::string("Onyxia's brood lays ") + std::to_string(laid) + (laid == 1 ? " new egg" : " new eggs")
                + ": watch your step.");
    }

    // ---- Her adds ----

    Creature* OnySpawn(Creature* boss, uint32 entry, Position const& at, float share, uint8 kind, uint8 side)
    {
        TempSummon* add = instance->SummonCreature(entry, at);
        if (!add)
            return nullptr;
        OnyScale(boss, add, share);
        if (Enemy* own = EnemyOf(add))
        {
            own->role = RoleOf(entry, false);
            own->look = LookOf(entry, false);
        }
        add->SetReactState(REACT_PASSIVE);
        _enemies.push_back(add->GetGUID());
        Major::Add state;
        state.guid = add->GetGUID();
        state.kind = kind;
        state.side = side;
        _major.adds.push_back(state);
        return add;
    }

    Major::Add* AddOf(ObjectGuid const& guid)
    {
        for (Major::Add& add : _major.adds)
            if (add.guid == guid)
                return &add;
        return nullptr;
    }

    // A whelp, straight for the Heroes.
    Creature* SpawnWhelp(Creature* boss, Position const& at)
    {
        Creature* whelp = OnySpawn(boss, NPC_ONYXIAN_WHELP, at, WHELP_SHARE, ADD_WHELP, 0);
        if (whelp)
            Unleash(whelp);
        return whelp;
    }

    uint32 GuardsAlive() const
    {
        return uint32(std::count_if(_major.adds.begin(), _major.adds.end(),
            [](Major::Add const& add) { return add.kind == ADD_GUARD; }));
    }

    uint32 CommandersAlive() const
    {
        return uint32(std::count_if(_major.adds.begin(), _major.adds.end(),
            [](Major::Add const& add) { return add.kind == ADD_COMMANDER; }));
    }

    // A Broodguard through a gate, into the fight. A missed bait's own is skipped past two alive (1-3 Heroes) or
    // three (4-10); the scheduled ones never are.
    void SpawnGuard(Creature* boss, uint8 side, bool penalty)
    {
        if (penalty && GuardsAlive() >= (_major.size <= 3 ? 2u : 3u))
            return;
        Position at = OnyAt(GateAngle(side), GATE_SPAWN_RADIUS);
        at.SetOrientation(GateAngle(side) + float(M_PI));
        Creature* guard = OnySpawn(boss, NPC_BROODGUARD, at, BROODGUARD_SHARE, ADD_GUARD, side);
        if (!guard)
            return;
        GuardToCenter(_major.adds.back(), guard);
        Announce(std::string("An Onyxian Broodguard charges in from the ") + SideName(side) + " gate!", true);
    }

    // A Brood Commander through a gate, into the fight: while he lives, Brood Command (BroodCommand). Nothing takes
    // him out of it but his death: no stun, fear, knockback or taunt.
    void SpawnCommander(Creature* boss)
    {
        uint8 side = _major.nextSide;
        _major.nextSide ^= 1;
        Position at = OnyAt(GateAngle(side), GATE_SPAWN_RADIUS);
        at.SetOrientation(GateAngle(side) + float(M_PI));
        Creature* commander = OnySpawn(boss, NPC_BROOD_COMMANDER, at, COMMANDER_SHARE, ADD_COMMANDER, side);
        if (!commander)
            return;
        for (uint32 mechanic : { MECHANIC_STUN, MECHANIC_FEAR, MECHANIC_ROOT, MECHANIC_SILENCE, MECHANIC_INTERRUPT,
            MECHANIC_KNOCKOUT, MECHANIC_SAPPED, MECHANIC_POLYMORPH, MECHANIC_HORROR, MECHANIC_DISORIENTED,
            MECHANIC_FREEZE, MECHANIC_BANISH, MECHANIC_CHARM, MECHANIC_SLEEP, MECHANIC_TURN, MECHANIC_GRIP })
            commander->ApplySpellImmune(0, IMMUNITY_MECHANIC, mechanic, true);
        commander->ApplySpellImmune(0, IMMUNITY_STATE, SPELL_AURA_MOD_TAUNT, true);
        commander->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_ATTACK_ME, true);
        commander->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_KNOCK_BACK, true);
        GuardToCenter(_major.adds.back(), commander);
        std::string text = std::string("A Brood Commander enters from the ") + SideName(side)
            + " gate: while he lives Onyxia takes 25% less damage and her brood hits 5% harder. KILL HIM!";
        Announce(text, true);
        ModWarn(text, "ffb020");
    }

    // Brood Command: for each Brood Commander alive, Onyxia takes 25% less damage (75% at most) and every enemy of
    // hers deals 5% more; her aura's stacks show it.
    void BroodCommand(Creature* boss)
    {
        uint8 now = uint8(CommandersAlive());
        if (now == _major.command)
            return;
        bool fewer = now < _major.command;
        _major.command = now;
        if (now)
            boss->SetAuraStack(SPELL_BROOD_COMMAND, boss, now);
        else
            boss->RemoveAurasDueToSpell(SPELL_BROOD_COMMAND);
        if (fewer)
            Announce(now ? std::string("A Brood Commander falls: ") + std::to_string(now) + " still command her brood."
                : std::string("The last Brood Commander falls: Onyxia is open again!"), true);
    }

    float CommandTaken() const
    {
        return 1.0f - std::min(COMMAND_TAKEN_MOST, COMMAND_TAKEN * float(_major.command));
    }

    float CommandDealt() const
    {
        return 1.0f + COMMAND_DEALT * float(_major.command);
    }

    // Into the fight as any enemy (the tick's Engage keeps it there).
    void Unleash(Creature* add)
    {
        if (Enemy* own = EnemyOf(add))
            own->scripted = false;
        add->SetReactState(REACT_AGGRESSIVE);
        Engage(add);
    }

    void GuardToCenter(Major::Add& add, Creature* guard)
    {
        add.cleaveMs = CLEAVE_EVERY_MS / 2;
        Unleash(guard);
    }

    // A Broodguard (or a Brood Commander) in the fight: Flame Cleave every 10 sec at whoever it fights.
    void GuardTick(Major::Add& add, Creature* guard, uint32 elapsed)
    {
        if (add.cleaving)
        {
            if (!guard->HasUnitState(UNIT_STATE_CASTING))
            {
                DeleteAll(add.cleave.markers);
                add.cleave.markers.clear();
                add.cleaving = false;            // interrupted
            }
            return;
        }
        add.cleaveMs = add.cleaveMs > elapsed ? add.cleaveMs - elapsed : 0;
        if (add.cleaveMs || !guard->GetVictim())
            return;
        add.cleaveMs = CLEAVE_EVERY_MS;
        guard->SetFacingToObject(guard->GetVictim());
        if (guard->CastSpell(guard, SPELL_FLAME_CLEAVE, false) != SPELL_CAST_OK)
            return;
        add.cleave = Circle(guard->GetPosition(), CLEAVE_REACH, CLEAVE_SHARE);
        add.cleave.shape = SHAPE_CONE;
        add.cleave.facing = guard->GetAngle(guard->GetVictim());
        add.cleave.halfArc = float(M_PI) / 4.0f;
        add.cleave.exact = add.cleave.full = add.cleave.charred = true;
        add.cleave.source = guard->GetGUID();
        add.cleave.ms = 2500;
        add.cleave.log = SPELL_FLAME_CLEAVE;
        Telegraph(add.cleave);
        add.cleaving = true;
    }

    void AddsTick(Creature* boss, uint32 elapsed)
    {
        for (std::size_t i = 0; i < _major.adds.size();)
        {
            Major::Add& add = _major.adds[i];
            Creature* creature = instance->GetCreature(add.guid);
            if (!creature || !creature->IsAlive())
            {
                if (add.cleaving)
                    DeleteAll(add.cleave.markers);
                _major.adds.erase(_major.adds.begin() + i);
                continue;
            }
            if (add.kind != ADD_WHELP)                  // a whelp: a plain enemy, the fight's own Engage
                GuardTick(add, creature, elapsed);
            ++i;
        }
        BroodCommand(boss);
        EggsTick(boss, elapsed);
    }

    // ---- The floor's fires ----

    bool InFire(Major::Fire const& fire, Player* hero) const
    {
        if (!InShape(fire.shape, fire.shape.at, hero))
            return false;
        if (fire.gap > 0.0f)
        {
            float dx = hero->GetPositionX() - CENTER.GetPositionX(), dy = hero->GetPositionY() - CENTER.GetPositionY();
            if (std::fabs(dx) <= fire.gap && (fire.gapSide < 0 || (fire.gapSide == 0) == (dy > 0.0f)))
                return false;
        }
        return true;
    }

    void ClearFires(uint8 tag)
    {
        for (auto it = _major.fires.begin(); it != _major.fires.end();)
            if (it->tag == tag)
            {
                DeleteAll(it->markers);
                it = _major.fires.erase(it);
            }
            else
                ++it;
    }

    // Each second: the fires gone out, every Hero in one burnt (once, however many), Charred Flesh's burn.
    void FiresTick(Creature* boss)
    {
        for (auto it = _major.fires.begin(); it != _major.fires.end();)
            if (it->until && _runMs >= it->until)
            {
                DeleteAll(it->markers);
                it = _major.fires.erase(it);
            }
            else
                ++it;
        for (Player* hero : Living())
        {
            if (std::any_of(_major.fires.begin(), _major.fires.end(),
                [this, hero](Major::Fire const& fire) { return InFire(fire, hero); }))
                OnyHurt(boss, hero, FLOOR_SHARE, SPELL_BURNING_FLOOR);
            if (Aura* charred = hero->GetAura(SPELL_CHARRED_FLESH))
                OnyHurt(boss, hero, CHARRED_BURN * float(charred->GetStackAmount()), SPELL_CHARRED_FLESH);
        }
    }

    // The rim (Her Burning Court on): everything past 46 yd burns, embers along it.
    void LightRim()
    {
        Major::Fire fire;
        fire.shape = Circle(CENTER, ARENA_RADIUS + 20.0f, FLOOR_SHARE);
        fire.shape.shape = SHAPE_RING;
        fire.shape.inner = RIM_FIRE;
        fire.tag = FIRE_RIM;
        float radius = RIM_FIRE + 3.0f;
        for (float a = 0.0f; a < 2.0f * float(M_PI); a += 4.0f / radius)
            if (GameObject* marker = Marker(GO_EMBERS, OnyAt(a, radius)))
                fire.markers.push_back(marker->GetGUID());
        _major.fires.push_back(fire);
    }

    // ---- Her rotation ----

    // Her specials held back a while (a landing, a sequence's end): the tank back north first. Overdue ones dropped.
    void Settle(uint32 ms)
    {
        _major.biteMs = std::max(_major.biteMs, ms);
        _major.sweepMs = std::max(_major.sweepMs, ms);
        _major.buffetMs = 0;
    }

    void RoyalBite(Creature* boss)
    {
        Unit* victim = boss->GetVictim();
        Player* hero = victim ? victim->ToPlayer() : nullptr;
        if (!hero || !hero->IsAlive() || IsProtected(hero))
            return;
        OnyHurt(boss, hero, BITE_SHARE, SPELL_ROYAL_BITE, true, true);
        if (!hero->IsAlive())
            return;
        boss->AddAura(SPELL_SCORCHED_ARMOR, hero);
        _major.scorched[hero->GetGUID()] = SCORCHED_SWINGS;
        ChatHandler(hero->GetSession()).SendNotification("Scorched Armor: her next two swings hit you 50% harder!");
    }

    // A wedge of hers (behind her, or a flank), physical, knocking those it strikes away.
    void Wedge(Creature* boss, float facing, float reach, float share, uint32 ms, uint32 log)
    {
        Blast cone = Circle(boss->GetPosition(), reach, share);
        cone.shape = SHAPE_CONE;
        cone.facing = Position::NormalizeOrientation(facing);
        cone.halfArc = float(M_PI) / 4.0f;
        cone.physical = cone.knock = cone.exact = cone.full = cone.charred = true;
        cone.release = true;                            // she holds still for it
        cone.log = log;
        boss->SetControlled(true, UNIT_STATE_ROOT);
        Danger(boss, cone, ms);
    }

    void OnyRotation(Creature* boss, uint32 diff)
    {
        if (Due(_major.biteMs, diff, BITE_EVERY_MS))
            RoyalBite(boss);
        if (Due(_major.spitMs, diff, SPIT_EVERY_MS))
            SearingSpit(boss);
        if (_major.buffetMs && Due(_major.buffetMs, diff, 0))
        {
            bool left = urand(0, 1);
            Wedge(boss, boss->GetOrientation() + (left ? 1.0f : -1.0f) * float(M_PI) / 2.0f, BUFFET_REACH,
                BUFFET_SHARE, BUFFET_MS, SPELL_LOG_WING_BUFFET);
            Announce(std::string("Wing Buffet on her ") + (left ? "LEFT" : "RIGHT") + " flank!");
            _major.buffetMs = 0;
        }
        if (Due(_major.sweepMs, diff, SWEEP_EVERY_MS))
        {
            Wedge(boss, boss->GetOrientation() + float(M_PI), SWEEP_REACH, SWEEP_SHARE, SWEEP_MS,
                SPELL_LOG_TAIL_SWEEP);
            _major.buffetMs = SWEEP_MS;
        }
    }

    // ---- Baits ----

    Player* Marked() const
    {
        for (Player* hero : Living())
            if (hero->GetGUID() == _major.mark)
                return hero;
        return nullptr;
    }

    // A Hero marked to bait: not her tank (unless alone), and with a group, not the last one marked.
    void OnyMark(Creature* boss)
    {
        std::vector<Player*> heroes = Living();
        if (heroes.empty())
        {
            _major.mark.Clear();
            return;
        }
        Unit* tank = boss->GetVictim();
        std::vector<Player*> pick;
        for (Player* hero : heroes)
            if (hero != tank && hero->GetGUID() != _major.lastMark)
                pick.push_back(hero);
        if (pick.empty())
            for (Player* hero : heroes)
                if (hero != tank)
                    pick.push_back(hero);
        if (pick.empty())
            pick = heroes;
        Player* hero = pick[urand(0, uint32(pick.size()) - 1)];
        _major.mark = _major.lastMark = hero->GetGUID();
        std::string pads;
        for (std::size_t i = 0; i < _major.pads.size(); ++i)
            pads += (i ? " or " : "") + PadName(i);
        _major.markText = "Marked: " + Clean(hero->GetName()) + " to " + pads;
        ChatHandler(hero->GetSession()).SendNotification("You are MARKED: stand on a lit pad!");
        ModWarn(Clean(hero->GetName()) + " is marked: to the " + pads + " pad!", "ffaa33");
    }

    std::string PadName(std::size_t i) const
    {
        uint8 lane = _major.padLanes[i];
        if (lane == LANE_GATES)
            return SideName(_major.padSides[i]);
        Position const& pad = _major.pads[i];
        float dx = pad.GetPositionX() - CENTER.GetPositionX(), dy = pad.GetPositionY() - CENTER.GetPositionY();
        return std::string(dx > 0.0f ? "N" : "S") + (dy > 0.0f ? "W" : "E");
    }

    // The lit pads (each its lane, its side), the bait's lock `ms` from now, the mark.
    void OnyBait(Creature* boss, std::vector<std::pair<Position, uint8>> const& pads, uint32 ms)
    {
        DeleteAll(_major.padMarkers);
        _major.padMarkers.clear();
        _major.pads.clear();
        _major.padLanes.clear();
        _major.padSides.clear();
        for (auto const& [pad, lane] : pads)
        {
            _major.pads.push_back(pad);
            _major.padLanes.push_back(lane);
            _major.padSides.push_back(pad.GetPositionY() > CENTER.GetPositionY() ? 0 : 1);
            Zone(_major.padMarkers, DECAL_CIRCLE, pad, 0.0f, PAD_SIZE, DECAL_ARCANE, STYLE_RUNIC);
        }
        _major.baitLockAt = _major.fightMs + ms;
        OnyMark(boss);
        ModBar("bait", ms, "Bait locks", "Ability_Hunter_MarkedForDeath");
    }

    std::vector<std::pair<Position, uint8>> GatePads(uint8 need) const
    {
        std::vector<std::pair<Position, uint8>> pads;
        for (uint8 side = 0; side < 2; ++side)
            if (need == 2 || need == side)
                pads.push_back({ OnyAt(GateAngle(side), GATE_PAD_RADIUS), LANE_GATES });
        return pads;
    }

    // A dead or gone mark, time enough left: another.
    void BaitWatch(Creature* boss)
    {
        if (!_major.baitLockAt || _major.fightMs >= _major.baitLockAt)
            return;
        if (!Marked() && _major.baitLockAt - _major.fightMs >= REMARK_LEAST_MS)
            OnyMark(boss);
    }

    // The lock: the pad the mark stands on (-1: a miss). Its pads put out.
    int8 OnyLock()
    {
        int8 chosen = -1;
        if (Player* hero = Marked())
            for (std::size_t i = 0; i < _major.pads.size(); ++i)
                if (hero->GetExactDist2d(&_major.pads[i]) <= PAD_SIZE + 1.0f)
                    chosen = int8(i);
        DeleteAll(_major.padMarkers);
        _major.padMarkers.clear();
        _major.baitLockAt = 0;
        if (chosen < 0)
            Announce("The bait is MISSED: she picks for herself!", true);
        return chosen;
    }

    // A Deep Breath (Crossfire, on a diagonal) down a lane, 2 sec from its lock.
    void OnyBreath(Creature* boss, uint8 lane)
    {
        Blast blast = LaneBlast(lane, BREATH_SHARE);
        blast.exact = blast.full = blast.charred = true;
        blast.log = SPELL_LOG_DEEP_BREATH;
        blast.style = STYLE_HAZARD;
        Danger(boss, blast, LOCK_MS);
        _major.lane = lane;
        _major.mark.Clear();
        _major.markText = std::string("Locked: ") + LANE_NAMES[lane];
        boss->TextEmote(boss->GetName() + " takes in a DEEP BREATH...", nullptr, true);
        ModBar("breath", LOCK_MS, "Deep Breath", "Spell_Fire_SelfDestruct");
    }

    // A missed gate bait: a cone at the marked Hero (else anyone).
    void MissCone(Creature* boss)
    {
        Player* hero = Marked();
        if (!hero)
            hero = RandomHero();
        if (!hero)
            return;
        Blast cone = Circle(boss->GetPosition(), ARENA_RADIUS, BREATH_SHARE);
        cone.shape = SHAPE_CONE;
        cone.facing = boss->GetAngle(hero);
        cone.halfArc = float(M_PI) / 8.0f;
        cone.exact = cone.full = cone.charred = true;
        cone.log = SPELL_LOG_FLAME_BREATH;
        Danger(boss, cone, LOCK_MS);
        _major.mark.Clear();
        _major.markText = "Locked: a cone at " + Clean(hero->GetName());
        ModBar("breath", LOCK_MS, "Deep Breath", "Spell_Fire_SelfDestruct");
    }

    // ---- The sequences ----

    void OnySeq(Creature* boss, uint8 seq)
    {
        _major.seq = seq;
        _major.seqStep = 0;
        _major.seqStart = _major.seqAt = _major.fightMs;
        if (seq == SEQ_GATE || seq == SEQ_RING || seq == SEQ_DOUBLE)
            Anchor(boss);                               // its lanes run through the middle
    }

    void EndSeq(Creature* boss)
    {
        _major.seq = SEQ_NONE;
        _major.baitLockAt = 0;
        _major.mark.Clear();
        _major.markText.clear();
        DeleteAll(_major.padMarkers);
        _major.padMarkers.clear();
        DeleteAll(_major.seqMarkers);
        _major.seqMarkers.clear();
        Settle(SETTLE_MS);
        Release(boss);
    }

    void SeqTick(Creature* boss)
    {
        while (_major.seq && _major.fightMs >= _major.seqAt)
        {
            uint8 step = _major.seqStep++;
            switch (_major.seq)
            {
                case SEQ_GATE: GateStep(boss, step); break;
                case SEQ_FLIGHT: FlightStep(boss, step); break;
                case SEQ_DANCE: DanceStep(boss, step); break;
                case SEQ_RING: RingStep(boss, step); break;
                default: DoubleStep(boss, step); break;
            }
        }
    }

    // The Broodmother's gate baits: the gate a success used is sealed till the next lock (the other's pad lit);
    // a Broodguard from the gate opposite her aim (both, on a miss).
    void GateStep(Creature* boss, uint8 step)
    {
        uint8 need = _major.gateNeed;
        switch (step)
        {
            case 0:
                if (need < 2)
                    SpawnGuard(boss, uint8(1 - need), false);
                OnyBait(boss, GatePads(need), BAIT_MS);
                _major.seqAt = _major.seqStart + BAIT_MS;
                break;
            case 1:
            {
                int8 chosen = OnyLock();
                if (chosen >= 0)
                {
                    uint8 side = _major.padSides[chosen];
                    OnyBreath(boss, LANE_GATES);
                    if (need == 2)
                        SpawnGuard(boss, uint8(1 - side), false);
                    _major.gateNeed = uint8(1 - side);
                    ModWarn(std::string(SideName(side)) + " bait. Add " + (side ? "west" : "east") + ". Off the line.");
                }
                else
                {
                    MissCone(boss);
                    if (need == 2)
                    {
                        SpawnGuard(boss, 0, false);
                        SpawnGuard(boss, 1, true);
                    }
                    else
                        SpawnGuard(boss, need, true);
                    ModWarn("Missed! Out of her cone, adds from both gates!", "ff3020");
                }
                _major.seqAt = _major.seqStart + BAIT_MS + LOCK_MS + 500;
                break;
            }
            default:
                ++_major.gatesDone;
                EndSeq(boss);
                break;
        }
    }

    void TakeOff(Creature* boss)
    {
        _major.airborne = true;
        _major.anchored = false;
        boss->InterruptNonMeleeSpells(false);
        boss->AttackStop();
        boss->SetReactState(REACT_PASSIVE);
        boss->SetControlled(false, UNIT_STATE_ROOT);
        boss->SetCanFly(true);
        boss->SetDisableGravity(true);
        boss->GetMotionMaster()->Clear();
        boss->GetMotionMaster()->MoveTakeoff(0, Position(boss->GetPositionX(), boss->GetPositionY(),
            CENTER.GetPositionZ() + FLY_HEIGHT), FLY_SPEED);
    }

    // Her landing: at her middle, on the ground again; 8 sec exposed (EndSeq lets her move again).
    void Landed(Creature* boss)
    {
        _major.airborne = false;
        boss->SetCanFly(false);
        boss->SetDisableGravity(false);
        boss->GetMotionMaster()->Clear();
        boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(),
            FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY()), 0.0f);
        boss->SetReactState(REACT_AGGRESSIVE);
        Engage(boss);
        _major.exposedUntil = _runMs + EXPOSED_MS;
        ModBar("exposed", EXPOSED_MS, "Onyxia exposed (+20%)", "Ability_Warrior_Sunder");
        Announce("She lands: EXPOSED, 20% more damage for 8 sec!", true);
    }

    // Down to her landing at the middle from wherever her flight left her.
    void LandAtMiddle(Creature* boss)
    {
        boss->GetMotionMaster()->Clear();
        boss->GetMotionMaster()->MoveLand(0, Position(CENTER.GetPositionX(), CENTER.GetPositionY(),
            FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY())), PASS_SPEED);
    }

    void Cinderfall(Creature* boss)
    {
        std::vector<Player*> heroes = Living();
        Acore::Containers::RandomShuffle(heroes);
        if (heroes.size() > (_major.size == 1 ? 1u : 2u))
            heroes.resize(_major.size == 1 ? 1u : 2u);
        std::string names;
        for (Player* hero : heroes)
        {
            Blast circle = Circle(hero->GetPosition(), CINDER_RADIUS, CINDER_SHARE);
            circle.exact = circle.full = circle.charred = true;
            circle.log = SPELL_CINDERFALL;
            Danger(boss, circle, CINDER_MS);
            names += (names.empty() ? "" : " and ") + Clean(hero->GetName());
        }
        if (!names.empty())
            ModWarn("Cinderfall on " + names + ": move!", "ff5020");
    }

    // A Searing Dive: a lane (never the last one again) laid red; she flies to its end nearest her as it warns, and
    // races down it as it lands (LaneSweep).
    void LanePass(Creature* boss)
    {
        uint8 const lanes[] = { LANE_GATES, LANE_NS, LANE_D1, LANE_D2 };
        uint8 lane = lanes[urand(0, 3)];
        while (lane == _major.lastLane)
            lane = lanes[urand(0, 3)];
        _major.lastLane = lane;
        Position from = LaneEnd(lane, false, PASS_END), to = LaneEnd(lane, true, PASS_END);
        if (boss->GetExactDist2d(&to) < boss->GetExactDist2d(&from))
            std::swap(from, to);
        _major.passTo = to;
        boss->GetMotionMaster()->Clear();
        boss->GetMotionMaster()->MovePoint(0, from.GetPositionX(), from.GetPositionY(),
            CENTER.GetPositionZ() + FLY_HEIGHT, FORCED_MOVEMENT_NONE, PASS_SPEED, 0.0f, false);
        Blast blast = LaneBlast(lane, PASS_SHARE);
        blast.exact = blast.full = blast.charred = true;
        blast.log = SPELL_SEARING_DIVE;
        blast.style = STYLE_HAZARD;
        Danger(boss, blast, PASS_WARN_MS);
        ModBar("pass", PASS_WARN_MS, "Searing Dive", "Spell_Fire_SelfDestruct");
        ModWarn(std::string("She dives down ") + LANE_NAMES[lane] + ": OFF IT!");
    }

    // Down the lane laid last, end to end, as its fire lands.
    void LaneSweep(Creature* boss)
    {
        boss->GetMotionMaster()->Clear();
        boss->GetMotionMaster()->MovePoint(0, _major.passTo.GetPositionX(), _major.passTo.GetPositionY(),
            CENTER.GetPositionZ() + FLY_HEIGHT, FORCED_MOVEMENT_NONE, SWEEP_SPEED, 0.0f, false);
    }

    // The Pit Ignites: a flight of Searing Dives (3, 4, then 5 of them), one straight after another down the lanes;
    // then Landing Crush at the middle and 8 sec exposed. The second brings a Broodguard, the third Cinderfall.
    void FlightStep(Creature* boss, uint8 step)
    {
        uint8 const passes = uint8(3 + std::min<uint8>(_major.flightsDone, 2));
        if (step == 0)
        {
            TakeOff(boss);
            _major.lastLane = 0xFF;
            if (_major.flightsDone == 1)
            {
                SpawnGuard(boss, _major.nextSide, false);
                _major.nextSide ^= 1;
            }
            Announce(boss->GetName() + " takes to the air: she dives down the lanes, " + std::to_string(passes)
                + " times!", true);
            _major.seqAt = _major.fightMs + 1500;
            return;
        }
        if (step <= passes)
        {
            if (step > 1)
                LaneSweep(boss);
            LanePass(boss);
            if (step == 2 && _major.flightsDone == 2)
                Cinderfall(boss);
            _major.seqAt = _major.fightMs + PASS_WARN_MS;
            return;
        }
        if (step == passes + 1)
        {
            LaneSweep(boss);
            _major.seqAt = _major.fightMs + 1200;
            return;
        }
        if (step == passes + 2)
        {
            Blast crush = Circle(CENTER, CRUSH_RADIUS, CRUSH_SHARE);
            crush.exact = crush.full = crush.charred = true;
            crush.physical = true;
            crush.log = SPELL_LANDING_CRUSH;
            Danger(boss, crush, CRUSH_MS);
            LandAtMiddle(boss);
            ModWarn("Landing Crush: clear the middle!", "ff5020");
            _major.seqAt = _major.fightMs + CRUSH_MS;
            return;
        }
        Landed(boss);
        ++_major.flightsDone;
        EndSeq(boss);
        Settle(SETTLE_MS + 1000);
    }

    // The Safety Dance's floor: four strips across the arena (north to south), every one but the safe one erupting
    // `ms` from now; the safe one painted blue.
    void DanceStrips(Creature* boss, uint8 safe, uint32 ms)
    {
        DeleteAll(_major.seqMarkers);
        _major.seqMarkers.clear();
        float const width = 2.0f * ARENA_RADIUS / float(DANCE_STRIPS);
        for (uint8 i = 0; i < DANCE_STRIPS; ++i)
        {
            float off = (float(i) - float(DANCE_STRIPS - 1) / 2.0f) * width;
            Position from(CENTER.GetPositionX() + off, CENTER.GetPositionY() - 60.0f, CENTER.GetPositionZ());
            if (i == safe)
            {
                ZoneLine(_major.seqMarkers, from, float(M_PI) / 2.0f, 120.0f, width / 2.0f, DECAL_SAFE, STYLE_RUNIC);
                continue;
            }
            Blast blast = Circle(from, width / 2.0f, DANCE_SHARE);
            blast.shape = SHAPE_LINE;
            blast.facing = float(M_PI) / 2.0f;
            blast.length = 120.0f;
            blast.exact = blast.full = blast.charred = true;
            blast.log = SPELL_FIRE_ERUPTION;
            blast.style = STYLE_SWIRL;
            Danger(boss, blast, ms);
        }
    }

    static char const* StripName(uint8 strip)
    {
        char const* const names[] = { "the far south strip", "the south strip", "the north strip",
            "the far north strip" };
        return names[std::min<uint8>(strip, DANCE_STRIPS - 1)];
    }

    // The Safety Dance: she rises, and the floor erupts strip by strip; one strip safe at a time, the safe one
    // marching across the arena and back, faster as it goes. She lands at the middle after, exposed.
    void DanceStep(Creature* boss, uint8 step)
    {
        if (step == 0)
        {
            TakeOff(boss);
            _major.danceSafe = urand(0, 1) ? 0 : DANCE_STRIPS - 1;
            _major.danceDir = _major.danceSafe ? -1 : 1;
            boss->Yell("Dance for your queen, little champions! DANCE!", LANG_UNIVERSAL);
            Announce("THE SAFETY DANCE: the floor erupts in strips. Stand in the BLUE strip, and follow it!", true);
            ModWarn("Safety Dance: stay in the BLUE strip!", "40a0ff");
            _major.seqAt = _major.fightMs + 2000;
            return;
        }
        if (step <= DANCE_STEPS)
        {
            uint32 ms = step == 1 ? DANCE_FIRST_MS : step <= DANCE_STEPS / 2 ? DANCE_STEP_MS : DANCE_FAST_MS;
            DanceStrips(boss, _major.danceSafe, ms);
            if (step == 1)
                ModWarn(std::string("Safe: ") + StripName(_major.danceSafe) + "!", "40a0ff");
            if (step == DANCE_STEPS / 2 + 1)
                ModWarn("FASTER!", "ff3020");
            int8 next = int8(_major.danceSafe) + _major.danceDir;
            if (next < 0 || next >= int8(DANCE_STRIPS))
            {
                _major.danceDir = int8(-_major.danceDir);
                next = int8(_major.danceSafe) + _major.danceDir;
            }
            _major.danceSafe = uint8(next);
            _major.seqAt = _major.fightMs + ms;
            return;
        }
        if (step == DANCE_STEPS + 1)
        {
            DeleteAll(_major.seqMarkers);
            _major.seqMarkers.clear();
            LandAtMiddle(boss);
            _major.seqAt = _major.fightMs + 2000;
            return;
        }
        Landed(boss);
        _major.danceDone = true;
        EndSeq(boss);
    }

    // To the middle for a breath sequence (its lanes run through it): there she holds, facing north, till it ends.
    void Anchor(Creature* boss)
    {
        _major.anchored = true;
        _major.anchorBy = _major.fightMs + ANCHOR_MOST_MS;
        boss->SetControlled(false, UNIT_STATE_ROOT);
        boss->GetMotionMaster()->Clear();
        boss->GetMotionMaster()->MovePoint(0, Position(CENTER.GetPositionX(), CENTER.GetPositionY(),
            FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY())), FORCED_MOVEMENT_NONE, ANCHOR_SPEED);
    }

    // Each update while anchoring: at the middle (or out of time, put there), held.
    void AnchorTick(Creature* boss)
    {
        if (!_major.anchored || _major.airborne || boss->HasUnitState(UNIT_STATE_ROOT))
            return;
        bool there = boss->GetExactDist2d(&CENTER) <= 2.0f;
        if (!there && _major.fightMs < _major.anchorBy)
            return;
        if (!there)
            boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(),
                FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY()), 0.0f);
        boss->StopMoving();
        boss->GetMotionMaster()->Clear();
        boss->SetControlled(true, UNIT_STATE_ROOT);
        boss->SetFacingTo(0.0f);
    }

    // Free to move again: after her tank.
    void Release(Creature* boss)
    {
        _major.anchored = false;
        if (_major.airborne || !boss->IsAlive())
            return;
        boss->SetControlled(false, UNIT_STATE_ROOT);
        boss->SetReactState(REACT_AGGRESSIVE);
        if (Unit* victim = boss->GetVictim())
            boss->GetMotionMaster()->MoveChase(victim);
        else
            Engage(boss);
    }

    // Searing Spit: a ball of fire at the Heroes farthest from her (one, two from 5 Heroes; not her tank unless
    // alone), so that standing back is never safe.
    void SearingSpit(Creature* boss)
    {
        std::vector<Player*> heroes = Living();
        Unit* tank = boss->GetVictim();
        if (heroes.size() > 1)
            heroes.erase(std::remove(heroes.begin(), heroes.end(), tank), heroes.end());
        if (heroes.empty())
            return;
        std::sort(heroes.begin(), heroes.end(), [boss](Player* a, Player* b)
        {
            return boss->GetExactDist2d(a) > boss->GetExactDist2d(b);
        });
        heroes.resize(std::min<std::size_t>(heroes.size(), _major.size >= 5 ? 2 : 1));
        std::string names;
        for (Player* hero : heroes)
        {
            Blast spit = Circle(hero->GetPosition(), SPIT_RADIUS, SPIT_SHARE);
            spit.exact = spit.full = spit.charred = true;
            spit.log = SPELL_SEARING_SPIT;
            Danger(boss, spit, SPIT_MS);
            names += (names.empty() ? "" : " and ") + Clean(hero->GetName());
            ChatHandler(hero->GetSession()).SendNotification("Searing Spit on you: move!");
        }
        ModWarn("Searing Spit at " + names + ": move!", "ff7020");
    }

    // Ring of Cinders: a burning ring about her (a way out to the lit pad), a gate bait; the breath cuts its gaps,
    // 3 sec to get out before Queen's Roar.
    void RingStep(Creature* boss, uint8 step)
    {
        uint8 side = _major.ringSide;
        switch (step)
        {
            case 0:
            {
                Major::Fire ring;
                ring.shape = Circle(CENTER, RING_OUTER, FLOOR_SHARE);
                ring.shape.shape = SHAPE_RING;
                ring.shape.inner = RING_INNER;
                ring.gap = RING_GAP;
                ring.gapSide = int8(side);
                ring.tag = FIRE_RING;
                Zone(ring.markers, DECAL_RING, CENTER, 0.0f, RING_OUTER, DECAL_DANGER, STYLE_CRACKED);
                _major.fires.push_back(ring);
                ZoneLine(_major.seqMarkers, OnyAt(GateAngle(side), RING_INNER - 4.0f), GateAngle(side),
                    GATE_PAD_RADIUS - RING_INNER, RING_GAP, DECAL_SAFE);
                OnyBait(boss, GatePads(side), BAIT_MS);
                Announce(std::string("RING OF CINDERS: out by the ") + SideName(side) + " way, bait the "
                    + SideName(side) + " pad!", true);
                _major.seqAt = _major.seqStart + BAIT_MS;
                break;
            }
            case 1:
                if (OnyLock() < 0)
                    SpawnGuard(boss, uint8(1 - side), true);
                OnyBreath(boss, LANE_GATES);
                _major.seqAt = _major.seqStart + BAIT_MS + LOCK_MS;
                break;
            case 2:
            {
                for (Major::Fire& fire : _major.fires)
                    if (fire.tag == FIRE_RING)
                    {
                        fire.gap = LANE_GATE_HALF;
                        fire.gapSide = -1;
                    }
                DeleteAll(_major.seqMarkers);
                _major.seqMarkers.clear();
                for (uint8 s = 0; s < 2; ++s)
                    ZoneLine(_major.seqMarkers, OnyAt(GateAngle(s), RING_INNER - 4.0f), GateAngle(s),
                        RING_OUTER - RING_INNER + 8.0f, LANE_GATE_HALF, DECAL_SAFE);
                Blast roar = Circle(CENTER, RING_OUTER, ROAR_SHARE);
                roar.exact = roar.full = roar.charred = true;
                roar.log = SPELL_QUEENS_ROAR;
                roar.style = STYLE_SWIRL;
                Danger(boss, roar, ROAR_DELAY_MS);
                ModBar("roar", ROAR_DELAY_MS, "Queen's Roar", "Spell_Fire_Fire");
                ModWarn("Out through the gaps: QUEEN'S ROAR!", "ff3020");
                _major.seqAt = _major.seqStart + BAIT_MS + LOCK_MS + ROAR_DELAY_MS;
                break;
            }
            default:
                for (Player* hero : Living())
                    if (hero->GetExactDist2d(&CENTER) > RING_OUTER)
                        OnyHurt(boss, hero, RING_SAFE_SHARE, SPELL_QUEENS_ROAR, false, true);
                boss->HandleEmoteCommand(EMOTE_ONESHOT_ROAR);
                ClearFires(FIRE_RING);
                _major.ringSide ^= 1;
                ++_major.ringsDone;
                EndSeq(boss);
                break;
        }
    }

    // Double Deep Breath: the gates' lane, then a diagonal through one flank's pocket; the pocket the only safety
    // from Queen's Roar.
    void DoubleStep(Creature* boss, uint8 step)
    {
        switch (step)
        {
            case 0:
                OnyBait(boss, GatePads(2), BAIT_MS);
                Announce("DOUBLE DEEP BREATH: bait a gate pad!", true);
                _major.seqAt = _major.seqStart + BAIT_MS;
                break;
            case 1:
                OnyLock();
                OnyBreath(boss, LANE_GATES);
                _major.seqAt = _major.seqStart + BAIT_MS + LOCK_MS;
                break;
            case 2:
            {
                for (uint8 side = 0; side < 2; ++side)
                    Zone(_major.pocketMarkers, DECAL_CIRCLE, Pocket(side), 0.0f, POCKET_SIZE, DECAL_SAFE,
                        STYLE_RUNIC);
                uint32 window = _major.size == 1 ? DOUBLE_BAIT_SOLO_MS : DOUBLE_BAIT_MS;
                OnyBait(boss, { { LaneEnd(LANE_D1_POCKET, true, POCKET_PAD_RADIUS), LANE_D1_POCKET },
                    { LaneEnd(LANE_D1_POCKET, false, POCKET_PAD_RADIUS), LANE_D1_POCKET },
                    { LaneEnd(LANE_D2_POCKET, false, POCKET_PAD_RADIUS), LANE_D2_POCKET },
                    { LaneEnd(LANE_D2_POCKET, true, POCKET_PAD_RADIUS), LANE_D2_POCKET } }, window);
                _major.seqAt = _major.fightMs + window;
                break;
            }
            case 3:
            {
                int8 chosen = OnyLock();
                uint8 lane = chosen >= 0 ? _major.padLanes[chosen] : (urand(0, 1) ? LANE_D1_POCKET : LANE_D2_POCKET);
                OnyBreath(boss, lane);
                _major.pocket = lane == LANE_D1_POCKET ? 0 : 1;
                DeleteAll(_major.pocketMarkers);
                _major.pocketMarkers.clear();
                Zone(_major.pocketMarkers, DECAL_CIRCLE, Pocket(_major.pocket), 0.0f, POCKET_SIZE, DECAL_SAFE,
                    STYLE_RUNIC);
                Zone(_major.pocketMarkers, DECAL_RING, Pocket(_major.pocket), 0.0f, POCKET_SIZE + 1.0f, DECAL_SAFE,
                    STYLE_PLAIN);
                ModWarn(std::string("The ") + SideName(_major.pocket) + " pocket survives: dodge, then into it!");
                _major.seqAt = _major.fightMs + LOCK_MS;
                break;
            }
            case 4:
                ModBar("roar", POCKET_MS, "Queen's Roar", "Spell_Fire_Fire");
                ModWarn("Dodge two. Pale pocket. Heal.", "ff3020");
                _major.seqAt = _major.fightMs + POCKET_MS;
                break;
            default:
            {
                Position pocket = Pocket(_major.pocket);
                for (Player* hero : Living())
                {
                    bool safe = hero->GetExactDist2d(&pocket) <= POCKET_SIZE + 0.5f;
                    OnyHurt(boss, hero, safe ? POCKET_SHARE : ROAR_SHARE, SPELL_QUEENS_ROAR, false, true);
                }
                boss->HandleEmoteCommand(EMOTE_ONESHOT_ROAR);
                Look(pocket, SPELL_EXPLOSION_SMALL);
                DeleteAll(_major.pocketMarkers);
                _major.pocketMarkers.clear();
                ++_major.doublesDone;
                EndSeq(boss);
                break;
            }
        }
    }

    // ---- Her clock ----

    void OnySetup(Creature* boss)
    {
        _major.laid = true;
        boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(),
            FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY()), 0.0f);
        _major.spitMs = SPIT_FIRST_MS;
        LayEggs(boss, EggsWanted(), true);
        Mod("E");
        ModBar("clock", ONYXIA_CARNAGE_MS, "The Firepit Falls", "Spell_Fire_Volcano");
        Announce("Queen of the Firepit: kill her before the clock runs out. Her eggs cover the floor: don't step on "
            "them!", true);
    }

    void Timeline(Creature* boss)
    {
        uint32 now = _major.fightMs;
        MajorLines const& lines = MAJOR_LINES[MAJOR_ONYXIA];
        if (_major.phase == 1 && now >= ONY_P2_AT)
        {
            _major.phase = 2;
            boss->Yell(lines.Phase[0], LANG_UNIVERSAL);
            Announce("THE PIT IGNITES: she takes to the air for her passes!", true);
        }
        else if (_major.phase == 2 && now >= ONY_P3_AT)
        {
            _major.phase = 3;
            boss->Yell(lines.Phase[1], LANG_UNIVERSAL);
            LightRim();
            Announce("HER BURNING COURT: the arena's rim is on fire!", true);
        }
        else if (_major.phase == 3 && now >= ONY_P4_AT)
        {
            _major.phase = 4;
            boss->Yell(lines.Phase[2], LANG_UNIVERSAL);
            Announce("THE LAST BREATH: kill her!", true);
        }
        if (!_major.falls && now >= ONY_FALLS_AT)
        {
            _major.falls = true;
            boss->InterruptNonMeleeSpells(false);
            boss->CastSpell(boss, SPELL_FIREPIT_FALLS, false);
            boss->Yell(lines.Enrage, LANG_UNIVERSAL);
            ModWarn("THE FIREPIT FALLS: 20 sec to kill her!", "ff1010");
            Announce("THE FIREPIT FALLS: kill her in 20 sec or die with the arena!", true);
        }
        if (_major.falls)
            return;
        // A ring's Broodguard (the second and third): in just before its bait.
        for (uint8 i = 1; i < std::size(ONY_RING_AT); ++i)
            if (!(_major.ringGuards & (1 << i)) && now + RING_GUARD_LEAD_MS >= ONY_RING_AT[i])
            {
                _major.ringGuards |= uint8(1 << i);
                SpawnGuard(boss, _major.nextSide, false);
                _major.nextSide ^= 1;
            }
        if (!_major.lastGuard && now >= ONY_LAST_GUARD_AT)
        {
            _major.lastGuard = true;
            SpawnGuard(boss, _major.nextSide, false);
        }
        // Her Brood Commanders: each on time, whoever else still stands.
        if (_major.commandersDone < std::size(ONY_COMMANDER_AT) && now >= ONY_COMMANDER_AT[_major.commandersDone])
        {
            ++_major.commandersDone;
            SpawnCommander(boss);
        }
        if (_major.seq)
            return;
        if (_major.phase == 1 && _major.gatesDone < std::size(ONY_GATE_AT) && now >= ONY_GATE_AT[_major.gatesDone])
            OnySeq(boss, SEQ_GATE);
        else if (_major.phase == 2 && _major.flightsDone < std::size(ONY_FLIGHT_AT)
            && now >= ONY_FLIGHT_AT[_major.flightsDone])
            OnySeq(boss, SEQ_FLIGHT);
        else if (_major.phase == 3 && !_major.danceDone && now >= ONY_DANCE_AT)
            OnySeq(boss, SEQ_DANCE);
        else if (_major.phase == 3 && _major.ringsDone < std::size(ONY_RING_AT) && now >= ONY_RING_AT[_major.ringsDone])
            OnySeq(boss, SEQ_RING);
        else if (_major.phase == 4 && _major.doublesDone < std::size(ONY_DOUBLE_AT)
            && now >= ONY_DOUBLE_AT[_major.doublesDone])
            OnySeq(boss, SEQ_DOUBLE);
    }

    void OnyxiaTick(Creature* boss, uint32 diff)
    {
        if (!_major.laid)
            OnySetup(boss);
        _major.fightMs += diff;
        AnchorTick(boss);
        Timeline(boss);
        BaitWatch(boss);
        SeqTick(boss);
        if (!_major.seq && !_major.airborne && !_major.falls)
            OnyRotation(boss, diff);
        _major.addMs += diff;
        if (_major.addMs >= ADD_TICK_MS)
        {
            AddsTick(boss, _major.addMs);
            _major.addMs = 0;
        }
        if (Due(_major.fireTickMs, diff, 1000))
        {
            FiresTick(boss);
            OnyStatus(boss);
        }
    }

    // Her end (won, or the run gone): her eggs, adds, fires and marks cleared, the tracker emptied, her down to the
    // floor if she fell from the air.
    void EndOnyxia(Creature* boss)
    {
        for (ObjectGuid const& guid : _major.eggs)
            if (Creature* egg = instance->GetCreature(guid))
                egg->DespawnOrUnsummon();
        _major.eggs.clear();
        for (Major::Add const& add : _major.adds)
        {
            if (add.cleaving)
                DeleteAll(add.cleave.markers);
            if (Creature* creature = instance->GetCreature(add.guid))
                creature->DespawnOrUnsummon();
        }
        for (Major::Fire const& fire : _major.fires)
            DeleteAll(fire.markers);
        DeleteAll(_major.padMarkers);
        DeleteAll(_major.pocketMarkers);
        DeleteAll(_major.seqMarkers);
        Mod("E");
        if (boss && _major.airborne)
        {
            boss->SetCanFly(false);
            boss->SetDisableGravity(false);
            boss->NearTeleportTo(boss->GetPositionX(), boss->GetPositionY(),
                FloorAt(boss->GetPositionX(), boss->GetPositionY()), boss->GetOrientation());
        }
        if (boss && boss->IsAlive())
        {
            boss->SetControlled(false, UNIT_STATE_ROOT);
            boss->RemoveAurasDueToSpell(SPELL_BROOD_COMMAND);
            boss->SetReactState(REACT_AGGRESSIVE);
        }
    }

    // ---- Lord Marrowgar, the Bone Tempest ---------------------------------------------------------------------------

    // An impact point's angle (North 0, a quarter turn West), the point, and the wall beyond it.
    static float MgAngle(uint8 pad)
    {
        return float(pad) * float(M_PI) / 2.0f;
    }

    Position MgPad(uint8 pad) const
    {
        return OnyAt(MgAngle(pad), pad == MG_NORTH || pad == MG_SOUTH ? MG_PAD_FLOOR : MG_PAD_GATE);
    }

    Position MgWall(uint8 pad) const
    {
        return OnyAt(MgAngle(pad), MG_WALL);
    }

    // ---- His harm ----

    // A share of the Hero's maximum health, whole, in his name; a physical blow's armor takes its part.
    void MgHurt(Unit* attacker, Player* hero, float share, uint32 logSpell, SpellSchoolMask school)
    {
        if (!attacker || !hero->IsAlive() || IsProtected(hero))
            return;
        if (logSpell != SPELL_CREEPING_DEATH)
            share *= MgDealt();                         // Calcified Bone, Risen Bones (the hook skips these blows)
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        if (!spell)
            spell = sSpellMgr->GetSpellInfo(SPELL_ERUPTION_LOG);
        uint32 amount = uint32(float(hero->GetMaxHealth()) * share);
        if (school == SPELL_SCHOOL_MASK_NORMAL)
            amount = Unit::CalcArmorReducedDamage(attacker, hero, amount, nullptr);
        DamageInfo damage(attacker, hero, amount, spell, school, SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        _onyDealing = true;
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
            damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
        _onyDealing = false;
    }

    // His blows' factor: 20% more for each stack of Calcified Bone, 5% for each Risen Skeleton that reached him (and
    // Ignis's: 20% for each stack of Strength of the Creator; his swings get it from its aura).
    float MgDealt() const
    {
        return 1.0f + CALCIFIED_DEALT * float(_major.calcified) + RISEN_DEALT * float(_major.risen)
            + IG_STRENGTH * float(_major.strength);
    }

    // A Hero held now (alone and Impaled, in their escape window): nothing of his strikes their spot.
    bool HeldNow(Player* hero) const
    {
        auto itr = _heldUntil.find(hero->GetGUID());
        return itr != _heldUntil.end() && itr->second > _runMs;
    }

    // Alone, the end of an Impaled Hero's escape window (fightMs; 0: none): his next lethal move waits for it.
    uint32 MgHold() const
    {
        if (_major.size > 1)
            return 0;
        uint32 hold = _major.holdUntil;
        for (Major::Impale const& impale : _major.impales)
            hold = std::max(hold, impale.until);
        return hold > _major.fightMs ? hold : 0;
    }

    bool MgImpaled(Player* hero) const
    {
        return std::any_of(_major.impales.begin(), _major.impales.end(),
            [hero](Major::Impale const& impale) { return impale.hero == hero->GetGUID(); });
    }

    // The boss mod to one Hero (the Break Free button).
    void ModTo(Player* hero, std::string const& payload)
    {
        std::string const message = std::string("EFBM\t") + payload;
        WorldPacket data;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, hero, hero, message);
        hero->SendDirectMessage(&data);
    }

    static float SegmentDistance(Position const& p, Position const& a, Position const& b)
    {
        float dx = b.GetPositionX() - a.GetPositionX(), dy = b.GetPositionY() - a.GetPositionY();
        float length = dx * dx + dy * dy;
        float t = 0.0f;
        if (length > 0.0f)
            t = std::clamp(((p.GetPositionX() - a.GetPositionX()) * dx + (p.GetPositionY() - a.GetPositionY()) * dy)
                / length, 0.0f, 1.0f);
        return std::hypot(p.GetPositionX() - (a.GetPositionX() + t * dx),
            p.GetPositionY() - (a.GetPositionY() + t * dy));
    }

    // A line from `from` to `to`, `half` yards either side, as a danger's shape.
    Blast MgLine(Position const& from, Position const& to, float half, float share)
    {
        Blast blast = Circle(from, half, share);
        blast.shape = SHAPE_LINE;
        blast.facing = std::atan2(to.GetPositionY() - from.GetPositionY(), to.GetPositionX() - from.GetPositionX());
        blast.length = std::max(1.0f, from.GetExactDist2d(&to));
        return blast;
    }

    // A charge's route warned (it strikes no one itself: he does, as he passes).
    void MgPreview(Creature* boss, Position const& from, Position const& to, uint32 ms, float half = CHARGE_HALF)
    {
        Blast blast = MgLine(from, to, half, 0.0f);
        blast.harmless = true;
        blast.style = STYLE_HAZARD;
        Danger(boss, blast, ms);
    }

    // ---- His tracker ----

    static std::string MgClock(uint32 ms)
    {
        uint32 seconds = (ms + 999) / 1000;
        return std::to_string(seconds / 60) + ":" + (seconds % 60 < 10 ? "0" : "") + std::to_string(seconds % 60);
    }

    // Each second: the wave, his health and clock; his phase and Creeping Death's next tick; the Impaled and their
    // time; the bait, the charge, or the next sequence.
    void MgStatus(Creature* boss)
    {
        std::array<std::string, 4> now;
        now[0] = "Wave " + std::to_string(_wave) + "  |  Marrowgar " + std::to_string(int32(boss->GetHealthPct()))
            + "%  |  " + MgClock(_carnageMs) + " left";
        now[1] = MG_PHASES[std::min<uint8>(_major.phase, 5)];
        if (_major.calcified)
            now[1] += "  |  Calcified x" + std::to_string(_major.calcified);
        if (_major.risen)
            now[1] += "  |  Risen +" + std::to_string(int32(std::lround(RISEN_DEALT * 100.0f)) * _major.risen) + "%";
        if (_major.creeping && _major.fightMs < MARROW_CLOCK_MS)
            now[1] += "  |  Creeping Death in " + std::to_string((_major.creepMs + 999) / 1000) + "s";
        for (Major::Impale const& impale : _major.impales)
            if (Player* hero = ObjectAccessor::GetPlayer(*boss, impale.hero))
                now[2] += (now[2].empty() ? "Impaled: " : ", ") + Clean(hero->GetName()) + " "
                    + std::to_string((impale.until > _major.fightMs ? impale.until - _major.fightMs + 999 : 0) / 1000)
                    + "s";
        now[3] = _major.markText;
        if (now[3].empty() && !_major.seq && _major.nextSeqAt > _major.fightMs)
            now[3] = "Next charges in " + MgClock(_major.nextSeqAt - _major.fightMs);
        for (uint8 i = 0; i < now.size(); ++i)
            if (now[i] != _major.status[i])
            {
                _major.status[i] = now[i];
                Mod(now[i].empty() ? "Z~" + std::to_string(i + 1) : "S~" + std::to_string(i + 1) + "~" + now[i]);
            }
    }

    // ---- Creeping Death ----

    void Creep(Creature* boss, uint32 diff)
    {
        // The hard wipe first: no tick at (or past) the clock's end.
        if (!_major.creeping || !_carnageMs || _major.fightMs + 500 >= MARROW_CLOCK_MS)
            return;
        if (!Due(_major.creepMs, diff, CREEPING_EVERY_MS))
            return;
        for (Player* hero : Living())
        {
            if (!hero->HasAura(SPELL_CREEPING_DEATH))
                boss->AddAura(SPELL_CREEPING_DEATH, hero);
            MgHurt(boss, hero, CREEPING_SHARE, SPELL_CREEPING_DEATH, SPELL_SCHOOL_MASK_SHADOW);
        }
    }

    // ---- His Bone Spikes ----

    // A spike up from the floor: its share of his health, rooted, passive; the oldest on the floor crumbles past
    // SPIKES_MOST.
    Creature* RaiseSpike(Creature* boss, Position const& at, float health = 1.0f)
    {
        auto onFloor = [](Major::Spike const& spike) { return !spike.orbit; };
        if (std::size_t(std::count_if(_major.spikes.begin(), _major.spikes.end(), onFloor)) >= SPIKES_MOST)
            BreakSpike(std::find_if(_major.spikes.begin(), _major.spikes.end(), onFloor)->guid, false);
        Position spot(at.GetPositionX(), at.GetPositionY(), FloorAt(at.GetPositionX(), at.GetPositionY()),
            frand(0.0f, 2.0f * float(M_PI)));
        TempSummon* spike = instance->SummonCreature(NPC_BONE_SPIKE, spot);
        if (!spike)
            return nullptr;
        OnyScale(boss, spike, SPIKE_SHARE);
        HealthTo(spike, uint32(SPIKE_HEALTH * health));
        if (health > 1.0f)
            spike->SetObjectScale(SPIKE_MISSED_SCALE);
        spike->SetReactState(REACT_PASSIVE);
        spike->SetControlled(true, UNIT_STATE_ROOT);
        spike->ApplySpellImmune(0, IMMUNITY_STATE, SPELL_AURA_MOD_TAUNT, true);
        spike->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_ATTACK_ME, true);
        spike->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_KNOCK_BACK, true);
        Major::Spike state;
        state.guid = spike->GetGUID();
        state.at = spot;
        _major.spikes.push_back(state);
        Look(spot, SPELL_DUST_BLAST);
        return spike;
    }

    // A spike gone (shattered, or crumbled): its obstacle cleared at once; whoever it held is freed (ImpalesTick).
    void BreakSpike(ObjectGuid guid, bool shatter)
    {
        for (auto it = _major.spikes.begin(); it != _major.spikes.end(); ++it)
            if (it->guid == guid)
            {
                if (Creature* spike = instance->GetCreature(guid))
                {
                    Look(spike->GetPosition(), shatter ? SPELL_EXPLOSION_SMALL : SPELL_DUST_BLAST);
                    spike->DespawnOrUnsummon();
                }
                _major.spikes.erase(it);
                return;
            }
    }

    // Spikes broken by the Heroes: gone.
    void SpikesTick()
    {
        std::vector<ObjectGuid> broken;
        for (Major::Spike const& spike : _major.spikes)
        {
            Creature* creature = instance->GetCreature(spike.guid);
            if (!creature || !creature->IsAlive())
                broken.push_back(spike.guid);
        }
        for (ObjectGuid const& guid : broken)
            BreakSpike(guid, true);
    }

    // Bone Spike Graveyard: a Hero marked (two of 3 or more; not his tank, unless alone), their spot locked.
    void Graveyard(Creature* boss)
    {
        uint8 count = _major.size >= 3 ? 2 : 1;
        Unit* tank = boss->GetVictim();
        std::vector<Player*> heroes = Living(), pick;
        for (Player* hero : heroes)
            if (hero != tank && !MgImpaled(hero))
                pick.push_back(hero);
        if (pick.empty())
            for (Player* hero : heroes)
                if (!MgImpaled(hero))
                    pick.push_back(hero);
        Acore::Containers::RandomShuffle(pick);
        if (pick.size() > count)
            pick.resize(count);
        std::string names;
        for (Player* hero : pick)
        {
            Blast mark = Circle(hero->GetPosition(), SPIKE_MARK_RADIUS, 0.0f);
            mark.harmless = true;
            mark.style = STYLE_RUNIC;
            Danger(boss, mark, SPIKES_MS);
            _major.erupting.push_back({ hero->GetPosition(), _major.fightMs + SPIKES_MS });
            ChatHandler(hero->GetSession()).SendNotification("A Bone Spike erupts under you: MOVE!");
            names += (names.empty() ? "" : " and ") + Clean(hero->GetName());
        }
        if (names.empty())
            return;
        ModBar("spikes", SPIKES_MS, "Bone Spike Graveyard", "Ability_Warrior_Shockwave");
        ModWarn("Bone Spikes under " + names + ": step off!", "e8e8e8");
    }

    void EruptionsTick(Creature* boss)
    {
        for (auto it = _major.erupting.begin(); it != _major.erupting.end();)
        {
            if (_major.fightMs < it->second)
            {
                ++it;
                continue;
            }
            Position at = it->first;
            it = _major.erupting.erase(it);
            std::vector<Player*> caught;
            for (Player* hero : Living())
                if (hero->GetExactDist2d(&at) <= SPIKE_MARK_RADIUS && !MgImpaled(hero) && !HeldNow(hero))
                    caught.push_back(hero);
            // Pick your poison: a spike that catches no one stands with twice the health.
            Creature* spike = RaiseSpike(boss, at, caught.empty() ? SPIKE_MISSED_HEALTH : 1.0f);
            if (!spike)
                continue;
            for (Player* hero : caught)
                Impale(boss, hero, spike);
            if (caught.empty())
                ModWarn("The spike missed: it stands with 50% more health!", "e8e8e8");
        }
    }

    // Caught: 35%, rooted (4 sec alone, 6 with a group: then free to move, the spike still up; with a group, stunned),
    // Break Free offered (at once alone, after 2 sec with a group). Alone, nothing else strikes them meanwhile.
    void Impale(Creature* boss, Player* hero, Creature* spike)
    {
        MgHurt(boss, hero, IMPALE_SHARE, SPELL_LOG_IMPALE, SPELL_SCHOOL_MASK_NORMAL);
        if (!hero->IsAlive())
            return;
        bool solo = _major.size == 1;
        uint32 ms = solo ? IMPALE_SOLO_MS : IMPALE_GROUP_MS;
        if (Aura* aura = boss->AddAura(SPELL_IMPALED, hero))
        {
            aura->SetMaxDuration(int32(ms));
            aura->SetDuration(int32(ms));
        }
        Major::Impale impale;
        impale.hero = hero->GetGUID();
        impale.spike = spike->GetGUID();
        impale.until = _major.fightMs + ms;
        impale.offerAt = _major.fightMs + (solo ? 0 : FREE_GROUP_MS);
        _major.impales.push_back(impale);
        if (solo)
            _heldUntil[hero->GetGUID()] = _runMs + ms;
        else
            hero->SetControlled(true, UNIT_STATE_STUNNED);
        ChatHandler(hero->GetSession()).SendNotification(solo
            ? "IMPALED: break its Cracked Base, or press Break Free!"
            : "IMPALED and STUNNED: your allies can break the spike, Break Free in 2 sec!");
        ModWarn(Clean(hero->GetName()) + " is IMPALED: break the spike!", "f0f0f0");
    }

    void Unimpale(Player* hero)
    {
        hero->RemoveAurasDueToSpell(SPELL_IMPALED);
        hero->SetControlled(false, UNIT_STATE_STUNNED);
        ModTo(hero, "H");
    }

    // Each update: the freed (the spike broken, their time up, or gone), Break Free offered when due.
    void ImpalesTick(Creature* boss)
    {
        for (auto it = _major.impales.begin(); it != _major.impales.end();)
        {
            Player* hero = ObjectAccessor::GetPlayer(*boss, it->hero);
            ObjectGuid spike = it->spike;
            bool up = std::any_of(_major.spikes.begin(), _major.spikes.end(),
                [spike](Major::Spike const& s) { return s.guid == spike; });
            if (!hero || !hero->IsAlive() || !up || _major.fightMs >= it->until || hero->GetMap() != instance)
            {
                if (hero)
                {
                    Unimpale(hero);
                    if (hero->IsAlive() && up)
                        ChatHandler(hero->GetSession()).SendNotification("You tear free of the spike!");
                }
                it = _major.impales.erase(it);
                continue;
            }
            if (!it->offered && _major.fightMs >= it->offerAt)
            {
                it->offered = true;
                ModTo(hero, "A~" + std::to_string(it->until - _major.fightMs) + "~Break Free~Ability_Warrior_Revenge");
            }
            ++it;
        }
    }

    // Break Free pressed (the boss mod's button, through the world's thread): the spike shatters.
    void MgFreeRequests(Creature* boss)
    {
        std::vector<ObjectGuid> asked;
        {
            std::lock_guard guard(_freeLock);
            asked.swap(_freeAsked);
        }
        for (ObjectGuid const& guid : asked)
            for (Major::Impale const& impale : _major.impales)
                if (impale.hero == guid && impale.offered)
                {
                    if (Player* hero = ObjectAccessor::GetPlayer(*boss, guid))
                        Announce(Clean(hero->GetName()) + " breaks free!");
                    BreakSpike(impale.spike, true);
                    break;
                }
    }

    // ---- Coldflame ----

    // A seam: pending (blue, its timer) till it ignites.
    void Seam(Creature* boss, uint8 kind, Position const& from, float facing, float length, uint32 ms)
    {
        Major::Cold cold;
        cold.kind = kind;
        cold.shape = Circle(from, COLD_HALF, kind == COLD_TRAIL ? 0.0f : COLD_SHARE);
        cold.shape.shape = SHAPE_LINE;
        cold.shape.facing = facing;
        cold.shape.length = length;
        cold.igniteAt = _major.fightMs + ms;
        if (ms)
        {
            Blast pending = cold.shape;
            pending.harmless = true;
            pending.colour = DECAL_SAFE;
            pending.style = STYLE_PLAIN;
            Danger(boss, pending, ms);
        }
        _major.colds.push_back(cold);
    }

    // How far a line from `from` along `facing` runs inside the arena.
    float ReachInside(Position const& from, float facing) const
    {
        float last = 0.0f;
        for (float along = 0.0f; along <= 2.0f * ARENA_RADIUS; along += 1.0f)
        {
            float x = from.GetPositionX() + along * std::cos(facing);
            float y = from.GetPositionY() + along * std::sin(facing);
            if (std::hypot(x - CENTER.GetPositionX(), y - CENTER.GetPositionY()) > ARENA_RADIUS)
                break;
            last = along;
        }
        return last;
    }

    // From him toward a Hero (not his tank, unless alone); the first after a spike stands aims through it. From The
    // Graveyard Rises on, a cross: three more seams, a quarter turn apart.
    void Coldflame(Creature* boss)
    {
        Position from = boss->GetPosition();
        Position toward;
        bool aimed = false;
        if (!_major.demoDone)
            for (Major::Spike const& spike : _major.spikes)
                if (!spike.orbit && spike.at.GetExactDist2d(&from) > 6.0f)
                {
                    toward = spike.at;
                    aimed = _major.demoDone = true;
                    break;
                }
        if (!aimed)
        {
            Unit* tank = boss->GetVictim();
            std::vector<Player*> pick;
            for (Player* hero : Living())
                if (hero != tank && !HeldNow(hero))
                    pick.push_back(hero);
            if (pick.empty())
                for (Player* hero : Living())
                    if (!HeldNow(hero))
                        pick.push_back(hero);
            if (pick.empty())
                return;
            toward = pick[urand(0, uint32(pick.size()) - 1)]->GetPosition();
        }
        float facing = std::atan2(toward.GetPositionY() - from.GetPositionY(),
            toward.GetPositionX() - from.GetPositionX());
        uint8 seams = _major.phase >= 3 ? 4 : 1;       // from The Graveyard Rises on: the Coldflame Cross
        for (uint8 i = 0; i < seams; ++i)
        {
            float turn = Position::NormalizeOrientation(facing + float(i) * float(M_PI) / 2.0f);
            Position start(from.GetPositionX() + 2.0f * std::cos(turn), from.GetPositionY() + 2.0f * std::sin(turn),
                from.GetPositionZ());
            Seam(boss, COLD_SEAM, start, turn, ReachInside(start, turn), COLD_MS);
        }
        ModBar("coldflame", COLD_MS, seams > 1 ? "Coldflame Cross" : "Coldflame", "Spell_Frost_FrostShock");
        if (aimed)
            Announce(boss->GetName() + "'s Coldflame runs at a Bone Spike: it will branch either side of it!", true);
    }

    // Its fire laid (the flames' look and their floor), its strike; a seam that runs into a standing spike stops there
    // and two branches are warned off it.
    void Ignite(Creature* boss, Major::Cold& cold, std::vector<Major::Cold>& branches)
    {
        cold.lit = true;
        cold.until = _major.fightMs + (cold.kind == COLD_TRAIL ? TRAIL_BURN_MS : COLD_BURN_MS);
        Position from = cold.shape.at;
        float facing = cold.shape.facing, c = std::cos(facing), s = std::sin(facing);
        Major::Spike const* struck = nullptr;
        float nearest = cold.shape.length;
        if (cold.kind == COLD_SEAM)
            for (Major::Spike const& spike : _major.spikes)
            {
                if (spike.orbit)
                    continue;
                float dx = spike.at.GetPositionX() - from.GetPositionX();
                float dy = spike.at.GetPositionY() - from.GetPositionY();
                float along = dx * c + dy * s, side = -dx * s + dy * c;
                if (along >= 0.0f && along < nearest && std::fabs(side) <= COLD_HALF + COLD_SPIKE_REACH)
                {
                    nearest = along;
                    struck = &spike;
                }
            }
        if (struck)
        {
            cold.shape.length = std::max(1.0f, nearest);
            for (float turn : { float(M_PI) / 2.0f, -float(M_PI) / 2.0f })
            {
                float branch = Position::NormalizeOrientation(facing + turn);
                Position start(struck->at.GetPositionX() + 1.5f * std::cos(branch),
                    struck->at.GetPositionY() + 1.5f * std::sin(branch), struck->at.GetPositionZ());
                Major::Cold next;
                next.kind = COLD_BRANCH;
                next.shape = Circle(start, COLD_HALF, COLD_SHARE);
                next.shape.shape = SHAPE_LINE;
                next.shape.facing = branch;
                next.shape.length = std::min(BRANCH_LENGTH, ReachInside(start, branch));
                next.igniteAt = _major.fightMs + BRANCH_MS;
                Blast pending = next.shape;
                pending.harmless = true;
                pending.colour = DECAL_SAFE;
                pending.style = STYLE_PLAIN;
                Danger(boss, pending, BRANCH_MS);
                branches.push_back(next);
            }
            ModWarn("Coldflame hits a spike: it branches!", "60c8ff");
        }
        if (cold.shape.share > 0.0f)
            for (Player* hero : Living())
                if (InShape(cold.shape, cold.shape.at, hero) && !HeldNow(hero))
                    MgHurt(boss, hero, cold.shape.share, SPELL_LOG_COLDFLAME, SPELL_SCHOOL_MASK_FROST);
        ZoneLine(cold.markers, from, facing, cold.shape.length, COLD_HALF, DECAL_SAFE, STYLE_PLAIN);
        float step = cold.kind == COLD_TRAIL ? COLD_TRAIL_STEP : COLD_FLAME_STEP;
        for (float along = step / 2.0f; along <= cold.shape.length; along += step)
            Flame(cold, Position(from.GetPositionX() + along * c, from.GetPositionY() + along * s,
                from.GetPositionZ()));
    }

    // A flame's look on the floor (Coldflame's own fire, cast by a friendly, invisible source: it harms no one).
    void Flame(Major::Cold& cold, Position const& at)
    {
        if (at.GetExactDist2d(&CENTER) > ARENA_RADIUS)
            return;
        Position spot(at.GetPositionX(), at.GetPositionY(), FloorAt(at.GetPositionX(), at.GetPositionY()));
        uint32 life = cold.until > _major.fightMs ? cold.until - _major.fightMs + 500 : 1000;
        if (TempSummon* source = instance->SummonCreature(NPC_ERUPTION, spot, nullptr, life))
        {
            source->SetFaction(35);
            source->CastSpell(source, SPELL_COLDFLAME_LOOK, true);
            cold.flames.push_back(source->GetGUID());
        }
    }

    // The burning ring of the Last Bone Storm: past 33 yd, 70 degrees either side of the charge's wall; its
    // crossing along his line from the middle kept clear (and marked).
    void LightRing(uint8 pad)
    {
        Major::Cold cold;
        cold.kind = COLD_RING;
        cold.shape = Circle(CENTER, ARENA_RADIUS + 5.0f, 0.0f);
        cold.shape.shape = SHAPE_RING;
        cold.shape.inner = RING_FIRE_INNER;
        cold.shape.facing = MgAngle(pad);
        cold.shape.halfArc = RING_FIRE_ARC;
        cold.gapHalf = CROSSING_HALF;
        cold.gapFacing = MgAngle(pad);
        cold.lit = true;
        cold.igniteAt = _major.fightMs;
        cold.until = _major.fightMs + 60000;            // put out as his recovery ends
        for (float radius : { RING_FIRE_INNER + 4.0f, ARENA_RADIUS - 3.0f })
            for (float a = -RING_FIRE_ARC; a <= RING_FIRE_ARC + 0.01f; a += 6.0f / radius)
            {
                Position at = OnyAt(cold.gapFacing + a, radius);
                if (InCrossing(cold, at))
                    continue;
                Zone(cold.markers, DECAL_CIRCLE, at, 0.0f, 4.0f, DECAL_SAFE, STYLE_PLAIN);
                if (std::fmod(std::fabs(a) * radius, 24.0f) < 6.0f)
                    Flame(cold, at);
            }
        Position crossing = OnyAt(cold.gapFacing, RING_FIRE_INNER - 3.0f);
        ZoneLine(cold.markers, crossing, cold.gapFacing, ARENA_RADIUS - RING_FIRE_INNER + 3.0f, CROSSING_HALF,
            DECAL_SAFE, STYLE_PLAIN);
        _major.colds.push_back(cold);
    }

    bool InCrossing(Major::Cold const& cold, Position const& at) const
    {
        if (cold.gapHalf <= 0.0f)
            return false;
        float dx = at.GetPositionX() - CENTER.GetPositionX(), dy = at.GetPositionY() - CENTER.GetPositionY();
        float c = std::cos(cold.gapFacing), s = std::sin(cold.gapFacing);
        return dx * c + dy * s > 0.0f && std::fabs(-dx * s + dy * c) <= cold.gapHalf;
    }

    bool InCold(Major::Cold const& cold, Player* hero) const
    {
        return cold.lit && InShape(cold.shape, cold.shape.at, hero) && !InCrossing(cold, hero->GetPosition());
    }

    // His charge's trail: Coldflame along where he went, at once.
    void LayTrail(Creature* boss, Position const& from, Position const& to)
    {
        float length = from.GetExactDist2d(&to);
        if (length < 2.0f)
            return;
        float facing = std::atan2(to.GetPositionY() - from.GetPositionY(), to.GetPositionX() - from.GetPositionX());
        Seam(boss, COLD_TRAIL, from, facing, length, 0);
    }

    // Each update: the seams due lit (their branches added after).
    void ColdsIgnite(Creature* boss)
    {
        std::vector<Major::Cold> branches;
        for (Major::Cold& cold : _major.colds)
            if (!cold.lit && _major.fightMs >= cold.igniteAt)
                Ignite(boss, cold, branches);
        for (Major::Cold& branch : branches)
            _major.colds.push_back(std::move(branch));
    }

    void ClearCold(Major::Cold const& cold)
    {
        DeleteAll(cold.markers);
        for (ObjectGuid const& guid : cold.flames)
            if (Creature* flame = instance->GetCreature(guid))
                flame->DespawnOrUnsummon();
    }

    // Each second: the fires gone out, every Hero in one burnt (once), the flames' looks renewed.
    void ColdsBurn(Creature* boss)
    {
        for (auto it = _major.colds.begin(); it != _major.colds.end();)
            if (it->lit && _major.fightMs >= it->until)
            {
                ClearCold(*it);
                it = _major.colds.erase(it);
            }
            else
                ++it;
        for (Player* hero : Living())
        {
            if (HeldNow(hero))
                continue;
            float share = 0.0f;
            for (Major::Cold const& cold : _major.colds)
                if (InCold(cold, hero))
                    share = std::max(share, cold.kind == COLD_RING ? RING_FIRE_SHARE : COLD_BURN_SHARE);
            if (share > 0.0f)
                MgHurt(boss, hero, share, SPELL_LOG_COLDFLAME, SPELL_SCHOOL_MASK_FROST);
        }
        for (Major::Cold& cold : _major.colds)
        {
            if (!cold.lit)
                continue;
            cold.lookMs = cold.lookMs > 1000 ? cold.lookMs - 1000 : 0;
            if (cold.lookMs)
                continue;
            cold.lookMs = COLD_LOOK_EVERY_MS;
            for (ObjectGuid const& guid : cold.flames)
                if (Creature* flame = instance->GetCreature(guid))
                    flame->CastSpell(flame, SPELL_COLDFLAME_LOOK, true);
        }
    }

    // ---- Bone Slice ----

    // His facing locked on his tank, a wedge before him (1.75 sec); 1 sec held after the swing.
    void BoneSlice(Creature* boss)
    {
        Unit* victim = boss->GetVictim();
        if (!victim)
            return;
        float facing = boss->GetAngle(victim);
        boss->AttackStop();
        boss->SetReactState(REACT_PASSIVE);
        boss->SetControlled(true, UNIT_STATE_ROOT);
        boss->SetFacingTo(facing);
        Blast cone = Circle(boss->GetPosition(), SLICE_REACH, 0.0f);
        cone.shape = SHAPE_CONE;
        cone.facing = facing;
        cone.halfArc = float(M_PI) / 4.0f;
        cone.physical = cone.harmless = true;
        _major.slice = cone;
        Danger(boss, cone, SLICE_MS);
        _major.sliceAt = _major.fightMs + SLICE_MS;
        ModBar("slice", SLICE_MS, "Bone Slice", "Ability_Warrior_Cleave");
    }

    // The swing: 70% to one alone in the wedge, 100% split between two or more; then his pause, then his tank again.
    void SliceTick(Creature* boss)
    {
        if (_major.sliceAt && _major.fightMs >= _major.sliceAt)
        {
            _major.sliceAt = 0;
            _major.sliceUntil = _major.fightMs + SLICE_PAUSE_MS;
            boss->SetFacingTo(_major.slice.facing);
            boss->HandleEmoteCommand(EMOTE_ONESHOT_ATTACK2HTIGHT);
            std::vector<Player*> in;
            for (Player* hero : Living())
                if (InShape(_major.slice, _major.slice.at, hero) && !HeldNow(hero) && !IsProtected(hero))
                    in.push_back(hero);
            float share = in.size() >= 2 ? SLICE_SHARED / float(in.size()) : SLICE_ALONE;
            for (Player* hero : in)
                MgHurt(boss, hero, share, SPELL_LOG_BONE_SLICE, SPELL_SCHOOL_MASK_NORMAL);
            if (in.size() >= 2)
                Announce("Bone Slice shared by " + std::to_string(in.size()) + ": "
                    + std::to_string(int32(std::lround(share * 100.0f))) + "% each.");
        }
        if (_major.sliceUntil && _major.fightMs >= _major.sliceUntil)
        {
            _major.sliceUntil = 0;
            if (!_major.scripted)
                MgRelease(boss);
        }
    }

    // ---- His rotation ----

    void MgSettle(uint32 ms)
    {
        _major.sliceMs = std::max(_major.sliceMs, ms);
        _major.spikeMs = std::max(_major.spikeMs, ms / 2);
        _major.coldMs = std::max(_major.coldMs, ms + 2000);
    }

    // Bone Slice, Bone Spike Graveyard, Coldflame (alone and Impaled: nothing new till free).
    void MgRotation(Creature* boss, uint32 diff)
    {
        if (_major.sliceAt || _major.sliceUntil || MgHold())
            return;
        if (Due(_major.sliceMs, diff, SLICE_EVERY_MS))
        {
            BoneSlice(boss);
            return;
        }
        if (Due(_major.spikeMs, diff, SPIKES_EVERY_MS))
            Graveyard(boss);
        if (Due(_major.coldMs, diff, COLD_EVERY_MS))
            Coldflame(boss);
    }

    // ---- His moves ----

    // His own to move: passive, out of the fight (the run's tick leaves him be).
    void MgHoldBoss(Creature* boss)
    {
        _major.scripted = true;
        _major.walking = false;
        _major.sliceAt = _major.sliceUntil = 0;
        if (Unit* victim = boss->GetVictim())
            _major.lastMark = victim->GetGUID();        // his tank, spared the first bait
        boss->InterruptNonMeleeSpells(false);
        boss->AttackStop();
        boss->SetReactState(REACT_PASSIVE);
        boss->SetControlled(false, UNIT_STATE_ROOT);
        boss->GetMotionMaster()->Clear();
    }

    // Back into the fight.
    void MgRelease(Creature* boss)
    {
        _major.scripted = _major.walking = false;
        boss->RemoveAurasDueToSpell(SPELL_BONE_STORM_LOOK);
        boss->SetControlled(false, UNIT_STATE_STUNNED);
        boss->SetControlled(false, UNIT_STATE_ROOT);
        boss->SetReactState(REACT_AGGRESSIVE);
        Engage(boss);
    }

    // To the middle (true: there; any longer than MG_WALK_MOST_MS and he is put there).
    bool MgToCenter(Creature* boss)
    {
        float x = CENTER.GetPositionX(), y = CENTER.GetPositionY();
        if (boss->GetExactDist2d(x, y) <= 2.0f || (_major.walking && _major.fightMs >= _major.walkUntil))
        {
            if (boss->GetExactDist2d(x, y) > 2.0f)
                boss->NearTeleportTo(x, y, FloorAt(x, y), boss->GetOrientation());
            boss->StopMoving();
            boss->GetMotionMaster()->Clear();
            _major.walking = false;
            return true;
        }
        if (!_major.walking)
        {
            _major.walking = true;
            _major.walkUntil = _major.fightMs + MG_WALK_MOST_MS;
        }
        if (boss->GetMotionMaster()->GetCurrentMovementGeneratorType() != POINT_MOTION_TYPE)
            boss->GetMotionMaster()->MovePoint(1, x, y, FloorAt(x, y), FORCED_MOVEMENT_NONE, 0.0f, 0.0f, false);
        return false;
    }

    // A charge to `to`: those he passes struck once (`share`), a Coldflame trail behind it (`trail`).
    void MgCharge(Creature* boss, Position const& to, float speed, float share, bool trail, float half = CHARGE_HALF)
    {
        _major.charging = true;
        _major.chargeHalf = half;
        _major.chargeFrom = _major.chargeLast = boss->GetPosition();
        _major.chargeTo = to;
        _major.chargeShare = share;
        _major.chargeTrail = trail;
        _major.chargeStruck.clear();
        _major.chargeUntil = _major.fightMs + uint32(boss->GetExactDist2d(&to) / speed * 1000.0f) + 800;
        boss->SetFacingTo(boss->GetAngle(&to));
        boss->GetMotionMaster()->Clear();
        boss->GetMotionMaster()->MoveCharge(to.GetPositionX(), to.GetPositionY(),
            FloorAt(to.GetPositionX(), to.GetPositionY()), speed);
    }

    // Each update with a charge in flight: the Heroes he passed struck, the orbiting spikes on his line shattered;
    // landed (or out of time: put there), his trail laid.
    void ChargeTick(Creature* boss)
    {
        Position now = boss->GetPosition();
        bool there = now.GetExactDist2d(&_major.chargeTo) <= 1.5f || _major.fightMs >= _major.chargeUntil;
        if (there && now.GetExactDist2d(&_major.chargeTo) > 1.5f)
        {
            now = _major.chargeTo;
            now.m_positionZ = FloorAt(now.GetPositionX(), now.GetPositionY());
            boss->NearTeleportTo(now.GetPositionX(), now.GetPositionY(), now.GetPositionZ(), boss->GetOrientation());
        }
        Sweep(boss, _major.chargeLast, now);
        _major.chargeLast = now;
        if (!there)
            return;
        _major.charging = false;
        boss->GetMotionMaster()->Clear();
        Shake(now, 25.0f, SPELL_SHAKE_SMALL);
        Look(now, SPELL_DUST_BLAST);
        if (_major.chargeTrail)
            LayTrail(boss, _major.chargeFrom, now);
    }

    void Sweep(Creature* boss, Position const& a, Position const& b)
    {
        for (Player* hero : Living())
        {
            if (std::find(_major.chargeStruck.begin(), _major.chargeStruck.end(), hero->GetGUID())
                != _major.chargeStruck.end() || HeldNow(hero)
                || std::fabs(hero->GetPositionZ() - b.GetPositionZ()) > 6.0f
                || SegmentDistance(hero->GetPosition(), a, b) > _major.chargeHalf)
                continue;
            _major.chargeStruck.push_back(hero->GetGUID());
            MgHurt(boss, hero, _major.chargeShare, SPELL_LOG_BONE_STORM, SPELL_SCHOOL_MASK_NORMAL);
            if (hero->IsAlive())
                hero->KnockbackFrom(b.GetPositionX(), b.GetPositionY(), 12.0f, 6.0f);
        }
        std::vector<ObjectGuid> shattered;
        for (Major::Spike const& spike : _major.spikes)
            if (spike.orbit)
                if (Creature* creature = instance->GetCreature(spike.guid))
                    if (SegmentDistance(creature->GetPosition(), a, b) <= _major.chargeHalf + 1.5f)
                        shattered.push_back(spike.guid);
        for (ObjectGuid const& guid : shattered)
            BreakSpike(guid, true);
        if (!shattered.empty())
            ModWarn("He shatters " + std::to_string(shattered.size())
                + (shattered.size() == 1 ? " spike!" : " spikes!"), "e8e8e8");
    }

    // ---- The orbit ----

    // The Graveyard Rises: the floor's spikes lift where they stand (2 alone, 3 for two or three, 4 for more; the
    // rest break; none: one from the middle). Anyone Impaled is freed first (alone, their window still held).
    void RiseSpikes(Creature* boss)
    {
        uint8 most = _major.size == 1 ? 2 : _major.size <= 3 ? 3 : 4;
        for (Major::Impale const& impale : _major.impales)
        {
            if (_major.size == 1)
                _major.holdUntil = std::max(_major.holdUntil, impale.until);
            if (Player* hero = ObjectAccessor::GetPlayer(*boss, impale.hero))
                Unimpale(hero);
        }
        _major.impales.clear();
        if (std::none_of(_major.spikes.begin(), _major.spikes.end(), [](Major::Spike const& s) { return !s.orbit; }))
            RaiseSpike(boss, CENTER);
        std::vector<ObjectGuid> extra;
        uint8 risen = 0;
        for (Major::Spike& spike : _major.spikes)
        {
            Creature* creature = instance->GetCreature(spike.guid);
            if (!creature || spike.orbit)
                continue;
            if (risen >= most)
            {
                extra.push_back(spike.guid);
                continue;
            }
            ++risen;
            spike.orbit = true;
            creature->SetControlled(false, UNIT_STATE_ROOT);
            creature->SetCanFly(true);
            creature->SetDisableGravity(true);
            creature->GetMotionMaster()->Clear();
            creature->GetMotionMaster()->MovePoint(1, spike.at.GetPositionX(), spike.at.GetPositionY(),
                spike.at.GetPositionZ() + ORBIT_LIFT, FORCED_MOVEMENT_NONE, 3.0f, 0.0f, false);
        }
        for (ObjectGuid const& guid : extra)
            BreakSpike(guid, true);
        _major.orbiting = false;
        _major.orbitHit.clear();
    }

    // Their slots as the bait starts: the first on `pad`'s line as he crosses the orbit at `impactMs`, the rest
    // evenly about him; they fly there in RISE_MS and turn from then, harmless for ORBIT_SHOW_MS (alone, and longer
    // while an Impaled Hero's window holds).
    void OrbitFrom(uint8 pad, uint32 impactMs)
    {
        _major.orbitStart = _major.fightMs + RISE_MS;
        _major.orbitLiveAt = std::max(_major.orbitStart + ORBIT_SHOW_MS, MgHold());
        float base = MgAngle(pad) - ORBIT_TURN * float(impactMs - _major.orbitStart) / 1000.0f;
        std::vector<Major::Spike*> orbit;
        for (Major::Spike& spike : _major.spikes)
            if (spike.orbit)
                orbit.push_back(&spike);
        for (std::size_t i = 0; i < orbit.size(); ++i)
        {
            orbit[i]->angle = base + 2.0f * float(M_PI) * float(i) / float(orbit.size());
            if (Creature* creature = instance->GetCreature(orbit[i]->guid))
            {
                Position slot = OnyAt(orbit[i]->angle, ORBIT_RADIUS);
                float speed = std::max(2.0f, creature->GetExactDist2d(&slot) / (float(RISE_MS) / 1000.0f));
                creature->GetMotionMaster()->Clear();
                creature->GetMotionMaster()->MovePoint(1, slot.GetPositionX(), slot.GetPositionY(),
                    slot.GetPositionZ() + ORBIT_LIFT, FORCED_MOVEMENT_NONE, speed, 0.0f, false);
            }
        }
        _major.orbiting = true;
        _major.orbitMoveMs = RISE_MS;
        Zone(_major.seqMarkers, DECAL_RING, CENTER, 0.0f, ORBIT_RADIUS + ORBIT_REACH, DECAL_ARCANE, STYLE_RUNIC);
    }

    // Each update: the orbiting spikes on along their circle; their touch, once live (35%, knocked away).
    void OrbitTick(Creature* boss, uint32 diff)
    {
        if (!_major.orbiting)
            return;
        if (Due(_major.orbitMoveMs, diff, ORBIT_STEP_MS) && _major.fightMs >= _major.orbitStart)
        {
            float elapsed = float(_major.fightMs - _major.orbitStart + ORBIT_STEP_MS) / 1000.0f;
            for (Major::Spike const& spike : _major.spikes)
                if (spike.orbit)
                    if (Creature* creature = instance->GetCreature(spike.guid))
                    {
                        Position next = OnyAt(spike.angle + ORBIT_TURN * elapsed, ORBIT_RADIUS);
                        creature->GetMotionMaster()->MovePoint(1, next.GetPositionX(), next.GetPositionY(),
                            next.GetPositionZ() + ORBIT_LIFT, FORCED_MOVEMENT_NONE,
                            ORBIT_RADIUS * ORBIT_TURN * 1.1f, 0.0f, false);
                    }
        }
        if (_major.fightMs < _major.orbitLiveAt)
            return;
        for (Player* hero : Living())
        {
            uint32& again = _major.orbitHit[hero->GetGUID()];
            if (again > _major.fightMs || HeldNow(hero))
                continue;
            for (Major::Spike const& spike : _major.spikes)
            {
                Creature* creature = spike.orbit ? instance->GetCreature(spike.guid) : nullptr;
                if (!creature || hero->GetExactDist2d(creature) > ORBIT_REACH)
                    continue;
                again = _major.fightMs + ORBIT_HIT_AGAIN_MS;
                MgHurt(boss, hero, ORBIT_SHARE, SPELL_LOG_IMPALE, SPELL_SCHOOL_MASK_NORMAL);
                if (hero->IsAlive())
                    hero->KnockbackFrom(creature->GetPositionX(), creature->GetPositionY(), 14.0f, 7.0f);
                break;
            }
        }
    }

    // The orbit over: the spikes left in it crumble.
    void EndOrbit()
    {
        std::vector<ObjectGuid> left;
        for (Major::Spike const& spike : _major.spikes)
            if (spike.orbit)
                left.push_back(spike.guid);
        for (ObjectGuid const& guid : left)
            BreakSpike(guid, false);
        _major.orbiting = false;
    }

    // ---- Baits ----

    // A Hero marked: not his tank (unless alone), nor Impaled (with a group); the second bait not the first's.
    void MgMark(Creature* boss, bool second)
    {
        std::vector<Player*> heroes = Living(), pick;
        if (heroes.empty())
        {
            _major.mark.Clear();
            return;
        }
        for (Player* hero : heroes)
            if (hero->GetGUID() != _major.lastMark && !(second && hero->GetGUID() == _major.mark2)
                && (_major.size == 1 || !MgImpaled(hero)))
                pick.push_back(hero);
        if (pick.empty())
            pick = heroes;
        Player* hero = pick[urand(0, uint32(pick.size()) - 1)];
        _major.mark = hero->GetGUID();
        if (!second)
            _major.mark2 = hero->GetGUID();
        boss->AddAura(SPELL_MARKED_FOR_STORM, hero);
        std::string pads;
        for (std::size_t i = 0; i < _major.padLanes.size(); ++i)
            pads += std::string(i ? " or " : "") + MG_PAD_NAMES[_major.padLanes[i]];
        _major.markText = "Marked for the Storm: " + Clean(hero->GetName()) + " to " + pads;
        ChatHandler(hero->GetSession()).SendNotification("MARKED FOR THE STORM: stand on a GOLD pad!");
        Announce("SOAK: " + Clean(hero->GetName()) + " to the GOLD pad (" + pads + ")!", true);
        ModWarn(Clean(hero->GetName()) + " is marked: bait " + pads + ". Off the line after!", "ffaa33");
    }

    // Lit pads (MgPad), the lock `ms` from now, the mark.
    void MgBait(Creature* boss, std::vector<uint8> const& pads, uint32 ms, bool second)
    {
        DeleteAll(_major.padMarkers);
        _major.padMarkers.clear();
        _major.pads.clear();
        _major.padLanes.clear();
        for (uint8 pad : pads)
        {
            _major.pads.push_back(MgPad(pad));
            _major.padLanes.push_back(pad);
            // Gold, not the arena's light blue (Coldflame's): a runic circle filling as the lock comes, a halo
            // about it.
            Blast lit = Circle(MgPad(pad), MG_PAD_SIZE, 0.0f);
            lit.harmless = true;
            lit.colour = DECAL_STUN;
            lit.style = STYLE_RUNIC;
            Danger(boss, lit, ms);
            Zone(_major.padMarkers, DECAL_RING, MgPad(pad), 0.0f, MG_PAD_SIZE * 2.0f, DECAL_STUN, STYLE_PLAIN);
        }
        _major.baitLockAt = _major.fightMs + ms;
        MgMark(boss, second);
        ModBar("bait", ms, "Charge locks", "Ability_Hunter_MarkedForDeath");
    }

    // A dead or gone mark, time enough left: another.
    void MgBaitWatch(Creature* boss)
    {
        if (!_major.baitLockAt || _major.fightMs >= _major.baitLockAt)
            return;
        bool marked = false;
        for (Player* hero : Living())
            if (hero->GetGUID() == _major.mark)
                marked = true;
        if (!marked && _major.baitLockAt - _major.fightMs >= REMARK_LEAST_MS)
            MgMark(boss, _major.seq == MG_SEQ_LAST && _major.seqStep > 6);
    }

    // The lock: the pad the mark stands on (a miss: the first, his own). Pads out, the mark's aura gone.
    uint8 MgLock()
    {
        int8 chosen = -1;
        for (Player* hero : Living())
            if (hero->GetGUID() == _major.mark)
            {
                for (std::size_t i = 0; i < _major.pads.size(); ++i)
                    if (hero->GetExactDist2d(&_major.pads[i]) <= MG_PAD_SIZE + 1.0f)
                        chosen = int8(i);
                hero->RemoveAurasDueToSpell(SPELL_MARKED_FOR_STORM);
            }
        DeleteAll(_major.padMarkers);
        _major.padMarkers.clear();
        _major.baitLockAt = 0;
        _major.mark.Clear();
        uint8 pad = _major.padLanes.empty() ? MG_NORTH : _major.padLanes[chosen < 0 ? 0 : chosen];
        if (chosen < 0)
        {
            Announce(std::string("The bait is MISSED: he charges ") + MG_PAD_NAMES[pad] + "!", true);
            ModWarn(std::string("Missed! He charges ") + MG_PAD_NAMES[pad] + ": off the line!", "ff3020");
        }
        return pad;
    }

    // ---- The sequences ----

    void MgSeq(Creature* boss, uint8 seq)
    {
        MgHoldBoss(boss);
        _major.seq = seq;
        _major.seqStep = 0;
        _major.seqStart = _major.seqAt = _major.fightMs;
    }

    void MgEndSeq(Creature* boss)
    {
        _major.seq = MG_SEQ_NONE;
        _major.baitLockAt = 0;
        _major.mark.Clear();
        _major.markText.clear();
        for (std::vector<ObjectGuid>* markers : { &_major.padMarkers, &_major.seqMarkers, &_major.routeMarkers })
        {
            DeleteAll(*markers);
            markers->clear();
        }
        for (Player* hero : Living())
            hero->RemoveAurasDueToSpell(SPELL_MARKED_FOR_STORM);
        MgRelease(boss);
        MgSettle(MG_SETTLE_MS);
    }

    // Steps that would bring a lethal move wait while an Impaled Hero alone is in their window (true: wait).
    bool MgWait()
    {
        uint32 hold = MgHold();
        if (!hold)
            return false;
        --_major.seqStep;
        _major.seqAt = hold;
        return true;
    }

    // Steps waiting on him (his walk, his charge): this step again shortly.
    void MgAgain()
    {
        --_major.seqStep;
        _major.seqAt = _major.fightMs + 100;
    }

    void MgSeqTick(Creature* boss)
    {
        while (_major.seq && _major.fightMs >= _major.seqAt)
        {
            uint8 step = _major.seqStep++;
            switch (_major.seq)
            {
                case MG_SEQ_STORM: StormStep(boss, step); break;
                case MG_SEQ_RISES: RisesStep(boss, step); break;
                case MG_SEQ_LAST: LastStep(boss, step); break;
                default: FinalStep(boss, step); break;
            }
        }
    }

    // Bone Storm: three charges between impact points, each previewed, a trail behind; back to the middle.
    void StormStep(Creature* boss, uint8 step)
    {
        switch (step)
        {
            case 0:
                if (!MgToCenter(boss))
                    return MgAgain();
                boss->AddAura(SPELL_BONE_STORM_LOOK, boss);
                _major.charges = 0;
                _major.padAt = MG_PADS;
                ModWarn("BONE STORM: watch his routes!", "ff9020");
                break;
            case 1:
            {
                if (MgWait())
                    return;
                uint8 pad = uint8(urand(0, MG_PADS - 1));
                if (pad == _major.padAt)
                    pad = uint8((pad + urand(1, MG_PADS - 1)) % MG_PADS);
                _major.route = pad;
                MgPreview(boss, boss->GetPosition(), MgPad(pad), STORM_PREVIEW_MS, STORM_HALF);
                _major.markText = std::string("Bone Storm: charging to the ") + MG_PAD_NAMES[pad] + " ("
                    + std::to_string(_major.charges + 1) + "/" + std::to_string(STORM_CHARGES) + ")";
                ModBar("charge", STORM_PREVIEW_MS, "Bone Storm charge", "Ability_Whirlwind");
                _major.seqAt = _major.fightMs + STORM_PREVIEW_MS;
                break;
            }
            case 2:
                MgCharge(boss, MgPad(_major.route), STORM_SPEED, STORM_SHARE, true, STORM_HALF);
                break;
            case 3:
                if (_major.charging)
                    return MgAgain();
                _major.padAt = _major.route;
                if (++_major.charges < STORM_CHARGES)
                    _major.seqStep = 1;
                _major.seqAt = _major.fightMs + STORM_REST_MS;
                break;
            case 4:
                boss->RemoveAurasDueToSpell(SPELL_BONE_STORM_LOOK);
                _major.markText.clear();
                if (!MgToCenter(boss))
                    return MgAgain();
                break;
            default:
                ++_major.stormsDone;
                MgEndSeq(boss);
                break;
        }
    }

    // The Graveyard Rises: his axe at the middle, the spikes into orbit, a bait for the charge through them; his
    // recovery at the wall.
    void RisesStep(Creature* boss, uint8 step)
    {
        switch (step)
        {
            case 0:
                if (!MgToCenter(boss))
                    return MgAgain();
                boss->SetControlled(true, UNIT_STATE_ROOT);
                boss->HandleEmoteCommand(EMOTE_ONESHOT_ATTACK2HTIGHT);
                Shake(CENTER, 0.0f, SPELL_SHAKE_MEDIUM);
                Look(CENTER, SPELL_DUST_BLAST);
                RiseSpikes(boss);
                Announce("THE GRAVEYARD RISES: the spikes orbit him. Bait his charge through them!", true);
                _major.seqAt = _major.fightMs + RISE_MS;
                break;
            case 1:
            {
                if (MgWait())
                    return;
                uint32 ms = _major.size == 1 ? MG_BAIT_SOLO_MS : MG_BAIT_MS;
                uint8 first = uint8(urand(0, MG_PADS - 1)), second = uint8((first + 2) % MG_PADS);
                uint32 impact = _major.fightMs + ms + MG_LOCK_MS
                    + uint32(ORBIT_RADIUS / CHARGE_SPEED * 1000.0f);
                OrbitFrom(first, impact);
                MgBait(boss, { first, second }, ms, false);
                ModWarn(std::string("Spikes up. Bait ") + MG_PAD_NAMES[first] + " or " + MG_PAD_NAMES[second]
                    + ". Off the line. Hit him.", "ffaa33");
                _major.seqAt = _major.fightMs + ms;
                break;
            }
            case 2:
                _major.route = MgLock();
                boss->SetControlled(false, UNIT_STATE_ROOT);
                boss->AddAura(SPELL_BONE_STORM_LOOK, boss);
                MgPreview(boss, boss->GetPosition(), MgWall(_major.route), MG_LOCK_MS);
                _major.markText = std::string("Charge: to the ") + MG_PAD_NAMES[_major.route] + " wall";
                ModBar("charge", MG_LOCK_MS, "Bone Storm charge", "Ability_Whirlwind");
                _major.seqAt = _major.fightMs + MG_LOCK_MS;
                break;
            case 3:
                MgCharge(boss, MgWall(_major.route), CHARGE_SPEED, CHARGE_SHARE, true);
                break;
            case 4:
                if (_major.charging)
                    return MgAgain();
                Recover(boss);
                _major.seqAt = _major.fightMs + RECOVER_MS;
                break;
            default:
                EndOrbit();
                ++_major.risingsDone;
                MgEndSeq(boss);
                break;
        }
    }

    // At the wall: stunned 6 sec, 20% more damage taken.
    void Recover(Creature* boss)
    {
        boss->RemoveAurasDueToSpell(SPELL_BONE_STORM_LOOK);
        boss->SetControlled(true, UNIT_STATE_STUNNED);
        _major.exposedUntil = _runMs + RECOVER_MS;
        _major.recoverUntil = _major.fightMs + RECOVER_MS;
        _major.markText = "He recovers at the wall: HIT HIM (+20%)";
        ModBar("recover", RECOVER_MS, "Marrowgar recovers (+20%)", "Ability_Warrior_Sunder");
        ModWarn("He hits the wall: HIT HIM!", "40ff40");
    }

    // The Last Bone Storm: a bait charge to the wall, the outer ring burning about it but for a crossing; a second
    // bait to a pad either side picks the next, wall to wall; his recovery.
    void LastStep(Creature* boss, uint8 step)
    {
        uint32 ms = _major.size == 1 ? MG_BAIT_SOLO_MS : MG_BAIT_MS;
        switch (step)
        {
            case 0:
                if (!MgToCenter(boss))
                    return MgAgain();
                boss->AddAura(SPELL_BONE_STORM_LOOK, boss);
                break;
            case 1:
            {
                if (MgWait())
                    return;
                uint8 first = uint8(urand(0, MG_PADS - 1));
                MgBait(boss, { first, uint8((first + 2) % MG_PADS) }, ms, false);
                _major.seqAt = _major.fightMs + ms;
                break;
            }
            case 2:
                _major.route = MgLock();
                MgPreview(boss, boss->GetPosition(), MgWall(_major.route), MG_LOCK_MS);
                // Both routes on from his wall, shown with it.
                for (uint8 turn : { 1, 3 })
                {
                    Position from = MgWall(_major.route), to = MgWall(uint8((_major.route + turn) % MG_PADS));
                    Blast line = MgLine(from, to, CHARGE_HALF, 0.0f);
                    ZoneLine(_major.routeMarkers, from, line.facing, line.length, CHARGE_HALF, DECAL_ARCANE,
                        STYLE_RUNIC);
                }
                _major.markText = std::string("Charge: to the ") + MG_PAD_NAMES[_major.route]
                    + " wall, then " + MG_PAD_NAMES[(_major.route + 1) % MG_PADS] + " or "
                    + MG_PAD_NAMES[(_major.route + 3) % MG_PADS];
                ModBar("charge", MG_LOCK_MS, "Bone Storm charge", "Ability_Whirlwind");
                _major.seqAt = _major.fightMs + MG_LOCK_MS;
                break;
            case 3:
                MgCharge(boss, MgWall(_major.route), CHARGE_SPEED, CHARGE_SHARE, false);
                break;
            case 4:
                if (_major.charging)
                    return MgAgain();
                LightRing(_major.route);
                Announce("The outer ring burns about him: through the CROSSING!", true);
                break;
            case 5:
            {
                if (MgWait())
                    return;
                uint8 left = uint8((_major.route + 1) % MG_PADS), right = uint8((_major.route + 3) % MG_PADS);
                MgBait(boss, { left, right }, ms, true);
                ModWarn(std::string("Through the crossing! Bait ") + MG_PAD_NAMES[left] + " or "
                    + MG_PAD_NAMES[right] + "!", "ffaa33");
                _major.seqAt = _major.fightMs + ms;
                break;
            }
            case 6:
            {
                _major.route2 = MgLock();
                DeleteAll(_major.routeMarkers);
                _major.routeMarkers.clear();
                MgPreview(boss, boss->GetPosition(), MgWall(_major.route2), MG_LOCK_MS);
                _major.markText = std::string("Charge: to the ") + MG_PAD_NAMES[_major.route2] + " wall";
                ModBar("charge", MG_LOCK_MS, "Bone Storm charge", "Ability_Whirlwind");
                _major.seqAt = _major.fightMs + MG_LOCK_MS;
                break;
            }
            case 7:
                MgCharge(boss, MgWall(_major.route2), CHARGE_SPEED, CHARGE_SHARE, false);
                break;
            case 8:
                if (_major.charging)
                    return MgAgain();
                Recover(boss);
                for (Major::Cold& cold : _major.colds)
                    if (cold.kind == COLD_RING)
                        cold.until = _major.fightMs + RECOVER_MS;
                _major.seqAt = _major.fightMs + RECOVER_MS;
                break;
            default:
                ++_major.lastsDone;
                MgEndSeq(boss);
                break;
        }
    }

    // Nothing Remains: back to the middle, the 20 sec cast.
    void FinalStep(Creature* boss, uint8 step)
    {
        if (step == 0)
        {
            if (!MgToCenter(boss))
                return MgAgain();
            boss->SetControlled(true, UNIT_STATE_ROOT);
            boss->SetFacingTo(0.0f);
            boss->CastSpell(boss, SPELL_NOTHING_REMAINS, false);
            return;
        }
        _major.seqAt = std::numeric_limits<uint32>::max();     // nothing more: the clock ends it
    }

    // The final cast at 9:40: whatever sequence is running stops where it is (its hazards burn out on their own).
    void MgFinal(Creature* boss)
    {
        _major.falls = true;
        if (_major.seq)
        {
            _major.charging = false;
            EndOrbit();
            _major.baitLockAt = 0;
            _major.mark.Clear();
            for (std::vector<ObjectGuid>* markers : { &_major.padMarkers, &_major.seqMarkers, &_major.routeMarkers })
            {
                DeleteAll(*markers);
                markers->clear();
            }
            for (Player* hero : Living())
                hero->RemoveAurasDueToSpell(SPELL_MARKED_FOR_STORM);
        }
        boss->SetControlled(false, UNIT_STATE_STUNNED);
        boss->RemoveAurasDueToSpell(SPELL_BONE_STORM_LOOK);
        MgSeq(boss, MG_SEQ_FINAL);
        _major.markText = "NOTHING REMAINS: kill him before 10:00!";
        boss->Yell(MAJOR_LINES[MAJOR_MARROWGAR].Enrage, LANG_UNIVERSAL);
        ModBar("final", MARROW_CLOCK_MS - MG_FINAL_AT, "Nothing Remains", "Spell_Shadow_DeathScream");
        ModWarn("NOTHING REMAINS: 20 sec to kill him!", "ff1010");
        Announce("NOTHING REMAINS: kill Lord Marrowgar in 20 sec or the Depths take everyone!", true);
    }

    // ---- His clock ----

    // A phase's gate: him still above its health, a stack of Calcified Bone for the rest of the fight.
    void Calcify(Creature* boss, uint8 gate)
    {
        uint8 pct = CALCIFIED_GATES[gate];
        if (boss->GetHealthPct() <= float(pct))
            return;
        ++_major.calcified;
        int32 dealt = int32(std::lround(CALCIFIED_DEALT * 100.0f)) * _major.calcified;
        int32 taken = int32(std::lround(CALCIFIED_TAKEN * 100.0f)) * _major.calcified;
        Announce("CALCIFIED BONE: Marrowgar was above " + std::to_string(pct) + "%. His blows are now " +
            std::to_string(dealt) + "% harder, he takes " + std::to_string(taken) + "% less.", true);
        ModWarn("Calcified x" + std::to_string(_major.calcified) + ": he was above " + std::to_string(pct) + "%!",
            "e8e8e8");
        Look(boss->GetPosition(), SPELL_DUST_BLAST);
    }

    // ---- Risen Bones ----

    // Every 30 sec (not while the spikes orbit): each spike standing on the floor raises a Risen Skeleton.
    void RisenTick(Creature* boss, uint32 diff)
    {
        if (Due(_major.risenMs, diff, RISEN_EVERY_MS) && !_major.falls && !_major.orbiting)
        {
            uint32 raised = 0;
            for (Major::Spike const& spike : _major.spikes)
            {
                if (spike.orbit || _major.skeletons.size() >= RISEN_MOST)
                    continue;
                Position at(spike.at.GetPositionX() + frand(-2.0f, 2.0f), spike.at.GetPositionY() + frand(-2.0f, 2.0f),
                    spike.at.GetPositionZ(), spike.at.GetOrientation());
                at.m_positionZ = FloorAt(at.GetPositionX(), at.GetPositionY());
                TempSummon* skeleton = instance->SummonCreature(NPC_RISEN_SKELETON, at);
                if (!skeleton)
                    continue;
                OnyScale(boss, skeleton, _major.size == 1 ? RISEN_SOLO_SHARE : RISEN_SHARE);
                skeleton->SetReactState(REACT_PASSIVE);
                skeleton->SetWalk(true);                // 2.5 yd a second: some 12 sec from the floor's spikes
                skeleton->SetSpeedRate(MOVE_WALK, RISEN_SPEED);
                skeleton->ApplySpellImmune(0, IMMUNITY_STATE, SPELL_AURA_MOD_TAUNT, true);
                skeleton->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_ATTACK_ME, true);
                skeleton->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_KNOCK_BACK, true);
                Look(at, SPELL_DUST_BLAST);
                _major.skeletons.push_back(skeleton->GetGUID());
                ++raised;
            }
            if (raised)
            {
                ModWarn(std::to_string(raised) + (raised == 1 ? " Risen Skeleton walks" : " Risen Skeletons walk")
                    + " to him: kill them!", "e8e8e8");
                Announce(std::string("Risen Bones: ") + std::to_string(raised)
                    + (raised == 1 ? " skeleton climbs" : " skeletons climb")
                    + " out of the spikes. Each one that reaches Marrowgar heals him and empowers him!");
            }
        }
        if (!Due(_major.risenStepMs, diff, RISEN_STEP_MS))
            return;
        for (auto it = _major.skeletons.begin(); it != _major.skeletons.end();)
        {
            Creature* skeleton = instance->GetCreature(*it);
            if (!skeleton || !skeleton->IsAlive())
            {
                it = _major.skeletons.erase(it);
                continue;
            }
            if (skeleton->GetExactDist2d(boss) <= RISEN_REACH)
            {
                ++_major.risen;
                boss->ModifyHealth(int32(float(boss->GetMaxHealth()) * RISEN_HEAL));
                Look(skeleton->GetPosition(), SPELL_DUST_BLAST);
                skeleton->DespawnOrUnsummon();
                ModWarn("A Risen Skeleton reaches him: healed 2%, his blows +"
                    + std::to_string(int32(std::lround(RISEN_DEALT * 100.0f)) * _major.risen) + "%!", "ff3020");
                it = _major.skeletons.erase(it);
                continue;
            }
            float x = boss->GetPositionX(), y = boss->GetPositionY();
            skeleton->GetMotionMaster()->MovePoint(1, x, y, FloorAt(x, y), FORCED_MOVEMENT_NONE, 0.0f, 0.0f, false);
            ++it;
        }
    }

    void MgSetup(Creature* boss)
    {
        _major.laid = true;
        boss->SetFloatValue(UNIT_FIELD_COMBATREACH, MG_COMBAT_REACH);   // in to his tank: he walks the arena
        boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(),
            FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY()), 0.0f);
        _major.sliceMs = SLICE_FIRST_MS;
        _major.spikeMs = SPIKES_FIRST_MS;
        _major.coldMs = COLD_FIRST_MS;
        _major.creepMs = CREEPING_FIRST_MS;
        _major.risenMs = RISEN_FIRST_MS;
        Mod("E");
        ModBar("clock", MARROW_CLOCK_MS, "The Depths take everyone", "Spell_Shadow_DeathScream");
        if (_major.creeping)
        {
            for (Player* hero : Living())
                boss->AddAura(SPELL_CREEPING_DEATH, hero);
            Announce("CREEPING DEATH: every 3 sec, 5% of everyone's health, until he falls.", true);
        }
        Announce("The Bone Tempest: kill him before the clock runs out. Bone Storm at 2:00.", true);
    }

    void MgTimeline(Creature* boss)
    {
        uint32 now = _major.fightMs;
        MajorLines const& lines = MAJOR_LINES[MAJOR_MARROWGAR];
        if (_major.phase == 1 && now >= MG_STORM_AT)
        {
            _major.phase = 2;
            boss->Yell(lines.Phase[0], LANG_UNIVERSAL);
            Announce("BONE STORM: he charges between the impact points. Watch his routes!", true);
            Calcify(boss, 0);
        }
        else if (_major.phase == 2 && now >= MG_RISES_AT)
        {
            _major.phase = 3;
            boss->Yell(lines.Phase[1], LANG_UNIVERSAL);
            Announce("COLDFLAME CROSS: from now on his Coldflame runs four ways at once!", true);
            Calcify(boss, 1);
        }
        else if (_major.phase == 3 && now >= MG_LAST_AT)
        {
            _major.phase = 4;
            boss->Yell(lines.Phase[2], LANG_UNIVERSAL);
            Announce("THE LAST BONE STORM: two charges, the ring burns. Find the crossing!", true);
            Calcify(boss, 2);
        }
        else if (_major.phase == 4 && now >= MG_FINAL_AT)
        {
            _major.phase = 5;
            MgFinal(boss);
        }
        if (_major.falls)
            return;
        // The next sequence, and its bar.
        uint32 next = 0;
        uint8 seq = MG_SEQ_NONE;
        if (_major.stormsDone < std::size(MG_STORMS_AT))
            next = MG_STORMS_AT[_major.stormsDone], seq = MG_SEQ_STORM;
        else if (_major.risingsDone < std::size(MG_RISINGS_AT))
            next = MG_RISINGS_AT[_major.risingsDone], seq = MG_SEQ_RISES;
        else if (_major.lastsDone < std::size(MG_LASTS_AT))
            next = MG_LASTS_AT[_major.lastsDone], seq = MG_SEQ_LAST;
        else
            next = MG_FINAL_AT;
        // A sequence of a phase gone by (it ran long): skipped.
        if ((seq == MG_SEQ_STORM && now >= MG_RISES_AT) || (seq == MG_SEQ_RISES && now >= MG_LAST_AT))
        {
            if (seq == MG_SEQ_STORM)
                _major.stormsDone = uint8(std::size(MG_STORMS_AT));
            else
                _major.risingsDone = uint8(std::size(MG_RISINGS_AT));
            return;
        }
        if (next != _major.nextSeqAt && next > now)
        {
            _major.nextSeqAt = next;
            char const* label = seq == MG_SEQ_STORM ? "Bone Storm" : seq == MG_SEQ_RISES ? "The Graveyard Rises"
                : seq == MG_SEQ_LAST ? "The Last Bone Storm" : "Nothing Remains";
            ModBar("next", next - now, label, "Ability_Whirlwind");
        }
        if (_major.seq || seq == MG_SEQ_NONE || now < next || _major.sliceAt || _major.sliceUntil)
            return;
        MgSeq(boss, seq);
    }

    void MarrowTick(Creature* boss, uint32 diff)
    {
        if (!_major.laid)
            MgSetup(boss);
        _major.fightMs += diff;
        MgFreeRequests(boss);
        MgTimeline(boss);
        MgBaitWatch(boss);
        if (_major.charging)
            ChargeTick(boss);
        MgSeqTick(boss);
        if (!_major.seq && !_major.falls && !_major.scripted)
            MgRotation(boss, diff);
        SliceTick(boss);
        SpikesTick();
        EruptionsTick(boss);
        ImpalesTick(boss);
        ColdsIgnite(boss);
        OrbitTick(boss, diff);
        RisenTick(boss, diff);
        Creep(boss, diff);
        if (Due(_major.fireTickMs, diff, 1000))
        {
            ColdsBurn(boss);
            MgStatus(boss);
            if (boss->GetCombatReach() > MG_COMBAT_REACH)   // a scale or model change restores the model's own
                boss->SetFloatValue(UNIT_FIELD_COMBATREACH, MG_COMBAT_REACH);
        }
    }

    // His end (won, or the run gone): his spikes, the Impaled freed, his fires and marks, the debuffs, the button
    // and the tracker cleared.
    void EndMarrowgar(Creature* boss)
    {
        for (Major::Spike const& spike : _major.spikes)
            if (Creature* creature = instance->GetCreature(spike.guid))
                creature->DespawnOrUnsummon();
        for (ObjectGuid const& guid : _major.skeletons)
            if (Creature* creature = instance->GetCreature(guid))
                creature->DespawnOrUnsummon();
        for (Major::Impale const& impale : _major.impales)
            if (Player* hero = ObjectAccessor::GetPlayer(instance, impale.hero))
                Unimpale(hero);
        for (Major::Cold const& cold : _major.colds)
            ClearCold(cold);
        for (std::vector<ObjectGuid>* markers : { &_major.padMarkers, &_major.seqMarkers, &_major.routeMarkers })
            DeleteAll(*markers);
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
                for (uint32 spell : { SPELL_CREEPING_DEATH, SPELL_IMPALED, SPELL_MARKED_FOR_STORM })
                    player->RemoveAurasDueToSpell(spell);
        Mod("H");
        Mod("E");
        if (boss)
        {
            boss->RemoveAurasDueToSpell(SPELL_BONE_STORM_LOOK);
            boss->SetControlled(false, UNIT_STATE_STUNNED);
            if (boss->IsAlive())
            {
                boss->InterruptNonMeleeSpells(false);
                boss->SetReactState(REACT_AGGRESSIVE);
            }
        }
    }

    // ---- Heigan the Unclean, The Plague Dancer (wave 130) -------------------------------------------------------

    // Section k's (1 to 6) middle: clockwise (the angle falling) from 1 at the entrance.
    float HgAngle(uint8 section) const
    {
        return Position::NormalizeOrientation(CENTER.GetOrientation() - float(section - 1) * 2.0f * HG_SECTION_HALF);
    }

    // The section a point stands in (0: his platform).
    uint8 HgSection(Position const& at) const
    {
        if (at.GetExactDist2d(&CENTER) <= HG_PLATFORM)
            return 0;
        float angle = std::atan2(at.GetPositionY() - CENTER.GetPositionY(), at.GetPositionX() - CENTER.GetPositionX());
        float round = Position::NormalizeOrientation(CENTER.GetOrientation() - angle + HG_SECTION_HALF);
        return uint8(std::min<int32>(HG_SECTIONS - 1, int32(round / (2.0f * HG_SECTION_HALF)))) + 1;
    }

    // Where the most Heroes stand (The Last Dance starts there; 1 with none on the ring).
    uint8 HgGroupSection() const
    {
        std::array<uint32, HG_SECTIONS + 1> count{};
        for (Player* hero : Living())
            ++count[HgSection(hero->GetPosition())];
        uint8 best = 1;
        for (uint8 k = 2; k <= HG_SECTIONS; ++k)
            if (count[k] > count[best])
                best = k;
        return best;
    }

    // A side grate (0: between sections 2 and 3, 1: between 5 and 6), on the wall.
    Position HgGrate(uint8 side) const
    {
        return OnyAt(CENTER.GetOrientation() + (side ? 1.0f : -1.0f) * float(M_PI) / 2.0f, ARENA_RADIUS - 3.0f);
    }

    bool HgSolo() const
    {
        return _major.size <= 1;
    }

    // His Sludgeguards and Plague Attendants alive (alone, one at a time).
    uint32 HgPriority() const
    {
        uint32 alive = 0;
        for (Major::HgAdd const& add : _major.hgAdds)
            alive += add.kind != HG_ADD_GRUB ? 1 : 0;
        return alive;
    }

    uint32 HgCount(uint8 kind) const
    {
        uint32 alive = 0;
        for (Major::HgAdd const& add : _major.hgAdds)
            alive += add.kind == kind ? 1 : 0;
        return alive;
    }

    Major::HgAdd* HgAddOf(ObjectGuid const& guid)
    {
        for (Major::HgAdd& add : _major.hgAdds)
            if (add.guid == guid)
                return &add;
        return nullptr;
    }

    // A Hero for an add to fix on: any but the tank (alone: the Hero).
    Player* HgPrey(Creature* boss)
    {
        std::vector<Player*> heroes = Living();
        Unit* tank = boss->GetVictim();
        if (heroes.size() > 1)
            heroes.erase(std::remove(heroes.begin(), heroes.end(), tank), heroes.end());
        return heroes.empty() ? nullptr : heroes[urand(0, uint32(heroes.size()) - 1)];
    }

    void HgSetup(Creature* boss)
    {
        _major.laid = true;
        _major.phase = 1;
        _major.floorUntil = HG_FLOOR_MS;
        _major.hgBrandMs = HG_BRAND_FIRST_MS;
        _major.hgRuptureMs = HG_RUPTURE_FIRST_MS;
        _major.sludgeMs = HG_SLUDGE_FIRST_MS;
        _major.attendantMs = HG_ATTENDANT_FIRST_MS;
        _major.grubsMs = HG_GRUBS_FIRST_MS;
        Mod("E");
        ModBar("clock", HEIGAN_CLOCK_MS, "The plague takes everyone", "Spell_Shadow_PlagueCloud");
        ModBar("next", HG_FLOOR_MS, HG_DANCES[HG_SWEEP], "Spell_Shadow_CreepingPlague");
        HgClutches(boss);
        Announce("The Plague Dancer: six sections ring his platform, 1 at the entrance, counting clockwise. When he "
            "dances, stand in the section lit blue: every other one erupts!", true);
    }

    // ---- His floor phase ----

    void HgFloor(Creature* boss, uint32 diff)
    {
        if (_major.ruptureAt && _major.fightMs >= _major.ruptureAt)
            HgRuptureLands(boss);
        if (Due(_major.hgBrandMs, diff, HG_BRAND_EVERY_MS))
            HgBrand(boss);
        if (!_major.ruptureAt && Due(_major.hgRuptureMs, diff, HG_RUPTURE_EVERY_MS))
            HgRupture(boss);
        if (Due(_major.sludgeMs, diff, HG_SLUDGE_EVERY_MS)
            && (HgSolo() ? !HgPriority() : HgCount(HG_ADD_SLUDGE) < 2))
            if (Player* prey = HgPrey(boss))
                HgSludge(boss, HgGrate(urand(0, 1)), prey, false);
        if (Due(_major.attendantMs, diff, HG_ATTENDANT_EVERY_MS)
            && (HgSolo() ? !HgPriority() : HgCount(HG_ADD_ATTENDANT) < 2))
            HgAttendant(boss, OnyAt(HgAngle(uint8(urand(1, HG_SECTIONS))), ARENA_RADIUS - 4.0f), HG_SPOIL_FIRST_MS);
        if (Due(_major.grubsMs, diff, HG_GRUBS_EVERY_MS))
            HgGrubs(boss, uint8(urand(0, 1)));
        if (!_major.ruptureAt && _major.fightMs >= _major.floorUntil)   // a dance waits for his Rupture to land
            HgDanceStart(boss, _major.lastDanceDue ? HG_LAST : _major.dancesDone % 2 ? HG_AROUND : HG_SWEEP);
    }

    // Plague Brand: a Hero marked; their puddle in HG_BRAND_MS.
    void HgBrand(Creature* boss)
    {
        Player* hero = HgPrey(boss);
        if (!hero)
            return;
        boss->AddAura(SPELL_PLAGUE_BRAND, hero);
        _major.brands.push_back({ hero->GetGUID(), _major.fightMs + HG_BRAND_MS });
        _major.markText = "Plague Brand: " + Clean(hero->GetName()) + " (a puddle in 4s)";
        ModTo(hero, "W~PLAGUE BRAND on you: a puddle forms where you stand in 4 sec. Take it to an edge!~7cff2c");
        Announce("PLAGUE BRAND on " + hero->GetName() + ": a plague puddle forms under them in 4 sec. Leave it at "
            "the edge of a section!");
    }

    void HgBrandsTick()
    {
        for (auto it = _major.brands.begin(); it != _major.brands.end();)
        {
            if (_major.fightMs < it->second)
            {
                ++it;
                continue;
            }
            if (Player* hero = ObjectAccessor::GetPlayer(instance, it->first))
            {
                hero->RemoveAurasDueToSpell(SPELL_PLAGUE_BRAND);
                if (hero->IsAlive())
                    HgLayPuddle(hero->GetPosition());
            }
            it = _major.brands.erase(it);
            if (_major.brands.empty())
                _major.markText.clear();
        }
    }

    // A plague puddle: HG_PUDDLE_SHARE a second within it until its section erupts (the oldest past the most).
    void HgLayPuddle(Position const& where)
    {
        if (_major.puddles.size() >= HG_PUDDLES_MOST)
        {
            DeleteAll(_major.puddles.front().markers);
            _major.puddles.erase(_major.puddles.begin());
        }
        Major::HgPuddle puddle;
        puddle.at = Position(where.GetPositionX(), where.GetPositionY(),
            FloorAt(where.GetPositionX(), where.GetPositionY()));
        Zone(puddle.markers, DECAL_CIRCLE, puddle.at, 0.0f, HG_PUDDLE_RADIUS, DECAL_TOXIC, STYLE_CRACKED);
        Look(puddle.at, SPELL_DUST_BLAST);
        _major.puddles.push_back(puddle);
    }

    // Rupture: he turns to his target and locks a line from his feet to the wall.
    void HgRupture(Creature* boss)
    {
        Unit* victim = boss->GetVictim();
        if (!victim)
            return;
        boss->SetFacingToObject(victim);
        boss->SetControlled(true, UNIT_STATE_ROOT);
        Blast line = Circle(boss->GetPosition(), HG_RUPTURE_HALF, 0.0f);
        line.shape = SHAPE_LINE;
        line.facing = boss->GetAngle(victim);
        line.length = ARENA_RADIUS * 2.0f;
        line.colour = DECAL_TOXIC;
        line.style = STYLE_HAZARD;
        line.harmless = true;                           // its harm dealt here (HgRuptureLands)
        _major.rupture = line;
        _major.ruptureAt = _major.fightMs + HG_RUPTURE_MS;
        Danger(boss, line, HG_RUPTURE_MS);
        Announce("Heigan locks a RUPTURE toward " + victim->GetName() + ": sidestep the green line!");
    }

    void HgRuptureLands(Creature* boss)
    {
        _major.ruptureAt = 0;
        boss->SetControlled(false, UNIT_STATE_ROOT);
        Blast const& line = _major.rupture;
        for (Player* hero : Living())
            if (InShape(line, hero->GetPosition(), hero))
                MgHurt(boss, hero, HG_RUPTURE_SHARE, SPELL_LOG_HG_RUPTURE, SPELL_SCHOOL_MASK_NATURE);
        for (float along = 3.0f; along < line.length; along += 6.0f)
        {
            Position at(line.at.GetPositionX() + along * std::cos(line.facing),
                line.at.GetPositionY() + along * std::sin(line.facing), line.at.GetPositionZ());
            if (at.GetExactDist2d(&CENTER) > ARENA_RADIUS)
                break;
            Look(at, SPELL_DUST_BLAST);
        }
        Blast reach = line;                             // a clutch on the line (or its edge) hatches
        reach.radius += HG_CLUTCH_REACH;
        for (ObjectGuid const& guid : std::vector<ObjectGuid>(_major.clutches))
            if (Creature* clutch = instance->GetCreature(guid); clutch && clutch->IsAlive()
                && InShape(reach, clutch->GetPosition(), clutch))
                HgHatch(boss, guid, "The Rupture cracks a Rot Clutch open");
    }

    // ---- His Rot Clutches ----

    // The floor's clutches made up (2, 3 with a group), each near the rim of a section without one.
    void HgClutches(Creature* boss)
    {
        std::erase_if(_major.clutches, [this](ObjectGuid const& guid)
        {
            Creature* clutch = instance->GetCreature(guid);
            return !clutch || !clutch->IsAlive();
        });
        std::vector<uint8> free;
        for (uint8 k = 1; k <= HG_SECTIONS; ++k)
        {
            bool taken = false;
            for (ObjectGuid const& guid : _major.clutches)
                if (Creature* clutch = instance->GetCreature(guid); clutch && HgSection(clutch->GetPosition()) == k)
                    taken = true;
            if (!taken)
                free.push_back(k);
        }
        Acore::Containers::RandomShuffle(free);
        std::size_t want = HgSolo() ? HG_CLUTCHES_SOLO : HG_CLUTCHES_GROUP;
        uint32 laid = 0;
        for (uint8 k : free)
        {
            if (_major.clutches.size() >= want)
                break;
            Position at = OnyAt(HgAngle(k) + frand(-0.6f, 0.6f) * HG_SECTION_HALF, HG_CLUTCH_RING);
            TempSummon* clutch = instance->SummonCreature(NPC_ROT_CLUTCH, at);
            if (!clutch)
                continue;
            OnyScale(boss, clutch, HG_CLUTCH_SHARE);
            clutch->SetReactState(REACT_PASSIVE);
            clutch->SetControlled(true, UNIT_STATE_ROOT);
            clutch->ApplySpellImmune(0, IMMUNITY_STATE, SPELL_AURA_MOD_TAUNT, true);
            clutch->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_ATTACK_ME, true);
            clutch->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_KNOCK_BACK, true);
            Look(at, SPELL_DUST_BLAST);
            _major.clutches.push_back(clutch->GetGUID());
            ++laid;
        }
        if (laid)
            Announce(std::to_string(laid) + (laid == 1 ? " Rot Clutch" : " Rot Clutches") + " near the rim: destroy "
                "them on the floor, or they hatch when their section is safe in the dance!");
    }

    // A clutch hatched: Rot Grubs out of it (two, three with three or more Heroes).
    void HgHatch(Creature* boss, ObjectGuid guid, char const* how)
    {
        Creature* clutch = instance->GetCreature(guid);
        std::erase(_major.clutches, guid);
        if (!clutch || !clutch->IsAlive())
            return;
        Position at = clutch->GetPosition();
        Look(at, SPELL_DUST_BLAST);
        clutch->DespawnOrUnsummon();
        uint32 count = _major.size >= 3 ? 3 : 2;
        for (uint32 i = 0; i < count; ++i)
            HgGrub(boss, Position(at.GetPositionX() + frand(-2.0f, 2.0f), at.GetPositionY() + frand(-2.0f, 2.0f),
                at.GetPositionZ()));
        ModWarn(std::string(how) + ": Rot Grubs!", "7cff2c");
    }

    // ---- His adds ----

    void HgImmune(Creature* add)
    {
        add->ApplySpellImmune(0, IMMUNITY_STATE, SPELL_AURA_MOD_TAUNT, true);
        add->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_ATTACK_ME, true);
        add->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_KNOCK_BACK, true);
    }

    Major::HgAdd& HgTrack(Creature* add, uint8 kind)
    {
        Major::HgAdd state;
        state.guid = add->GetGUID();
        state.kind = kind;
        _major.hgAdds.push_back(state);
        return _major.hgAdds.back();
    }

    // A Sludgeguard, fixed on `prey` (an escort: The Last Dance's, faster, spared by the eruptions till it slams).
    void HgSludge(Creature* boss, Position const& at, Player* prey, bool escort)
    {
        TempSummon* add = instance->SummonCreature(NPC_SLUDGEGUARD, Position(at.GetPositionX(), at.GetPositionY(),
            FloorAt(at.GetPositionX(), at.GetPositionY())));
        if (!add)
            return;
        OnyScale(boss, add, HG_SLUDGE_SHARE);
        add->SetReactState(REACT_PASSIVE);
        HgImmune(add);
        if (escort)
            add->SetSpeedRate(MOVE_RUN, 1.0f);
        Look(add->GetPosition(), SPELL_DUST_BLAST);
        Major::HgAdd& state = HgTrack(add, HG_ADD_SLUDGE);
        state.target = prey->GetGUID();
        state.escort = escort;
        state.actMs = escort ? std::numeric_limits<uint32>::max() : HG_SLAM_EVERY_MS;
        ModTo(prey, "W~A SLUDGEGUARD is fixed on you: bait its slam in the section you are leaving!~7cff2c");
        Announce("A Sludgeguard lumbers in after " + prey->GetName() + ": bait its slam, leave it for the eruption!");
    }

    // A Plague Attendant at `at`, its first Spoil the Floor in `firstMs`.
    void HgAttendant(Creature* boss, Position const& at, uint32 firstMs)
    {
        TempSummon* add = instance->SummonCreature(NPC_PLAGUE_ATTENDANT, at);
        if (!add)
            return;
        OnyScale(boss, add, HG_ATTENDANT_SHARE);
        add->SetReactState(REACT_PASSIVE);
        add->ApplySpellImmune(0, IMMUNITY_STATE, SPELL_AURA_MOD_TAUNT, true);
        add->ApplySpellImmune(0, IMMUNITY_EFFECT, SPELL_EFFECT_ATTACK_ME, true);
        Look(at, SPELL_DUST_BLAST);
        HgTrack(add, HG_ADD_ATTENDANT).actMs = std::max<uint32>(1, firstMs);
        Announce(HgSolo() ? "A Plague Attendant: let its Spoil the Floor land at the rim, and leave it for the "
            "eruption!" : "A Plague Attendant: interrupt its Spoil the Floor and kill it!");
    }

    void HgGrub(Creature* boss, Position const& at)
    {
        TempSummon* grub = instance->SummonCreature(NPC_ROT_GRUB, Position(at.GetPositionX(), at.GetPositionY(),
            FloorAt(at.GetPositionX(), at.GetPositionY())));
        if (!grub)
            return;
        OnyScale(boss, grub, HgSolo() ? HG_GRUB_SOLO_SHARE : HG_GRUB_SHARE);
        HgTrack(grub, HG_ADD_GRUB);
        if (Enemy* own = EnemyOf(grub))
            own->scripted = false;
        grub->SetReactState(REACT_AGGRESSIVE);
        Player* nearest = nullptr;                      // the nearest Hero, not the tank
        for (Player* hero : Living())
            if (!nearest || grub->GetExactDist2d(hero) < grub->GetExactDist2d(nearest))
                nearest = hero;
        if (nearest && grub->AI())
        {
            grub->SetInCombatWithZone();
            grub->AI()->AttackStart(nearest);
        }
    }

    // Rot Grubs out of a side grate (both: The Last Dance's).
    void HgGrubs(Creature* boss, uint8 side)
    {
        uint32 count = _major.size >= 3 ? 3 : 2;
        Position grate = HgGrate(side);
        Look(grate, SPELL_DUST_BLAST);
        for (uint32 i = 0; i < count; ++i)
            HgGrub(boss, Position(grate.GetPositionX() + frand(-2.0f, 2.0f), grate.GetPositionY() + frand(-2.0f, 2.0f),
                grate.GetPositionZ()));
        ModWarn("Rot Grubs spill from the side grate: cleave them, or drag them across a boundary!", "7cff2c");
    }

    // A Sludgeguard plants for its slam (until the next eruption: in a dance).
    void HgPlant(Creature* add, Major::HgAdd& state)
    {
        Player* prey = ObjectAccessor::GetPlayer(*add, state.target);
        add->StopMoving();
        add->SetControlled(true, UNIT_STATE_ROOT);
        if (prey)
            add->SetFacingToObject(prey);
        Blast slam = Circle(add->GetPosition(), HG_SLAM_REACH, 0.0f);
        slam.shape = SHAPE_CONE;
        slam.facing = prey ? add->GetAngle(prey) : add->GetOrientation();
        slam.halfArc = float(M_PI) / 4.0f;
        slam.colour = DECAL_TOXIC;
        slam.style = STYLE_HAZARD;
        slam.harmless = true;                           // its harm dealt here (HgAddsTick)
        state.slam = slam;
        state.slamAt = _major.fightMs + HG_SLAM_MS;
        state.planted = true;
        state.untilErupt = _major.dancing;
        state.escort = false;
        Danger(add, slam, HG_SLAM_MS);
    }

    // A Plague Attendant begins Spoil the Floor at a Hero (Plague Brand on them till it lands).
    void HgSpoil(Creature* add, Major::HgAdd& state, Player* prey)
    {
        add->StopMoving();
        add->SetFacingToObject(prey);
        if (add->CastSpell(add, SPELL_SPOIL_FLOOR, false) != SPELL_CAST_OK)
        {
            state.actMs = HG_SPOIL_FIRST_MS;
            return;
        }
        state.casting = true;
        state.spoiled = false;
        state.target = prey->GetGUID();
        add->AddAura(SPELL_PLAGUE_BRAND, prey);
        ModTo(prey, "W~SPOIL THE FLOOR at you: a puddle forms under you as it lands!~7cff2c");
    }

    // Spoil the Floor's cast done (spell_titan_firepit_spoil): a puddle under its target; the Attendant stands a while.
    void HgSpoiled(Unit* caster)
    {
        Major::HgAdd* state = HgAddOf(caster->GetGUID());
        if (!state || state->kind != HG_ADD_ATTENDANT)
            return;
        state->spoiled = true;
        state->casting = false;
        state->standUntil = _major.fightMs + HG_STAND_MS;
        state->actMs = HG_SPOIL_EVERY_MS;
        if (Player* prey = ObjectAccessor::GetPlayer(*caster, state->target))
        {
            prey->RemoveAurasDueToSpell(SPELL_PLAGUE_BRAND, caster->GetGUID());
            if (prey->IsAlive())
                HgLayPuddle(prey->GetPosition());
        }
    }

    void HgAddsTick(Creature* boss, uint32 diff)
    {
        bool step = Due(_major.hgStepMs, diff, HG_STEP_MS);
        for (auto it = _major.hgAdds.begin(); it != _major.hgAdds.end();)
        {
            Creature* add = instance->GetCreature(it->guid);
            if (!add || !add->IsAlive())
            {
                if (it->casting)
                    if (Player* prey = ObjectAccessor::GetPlayer(instance, it->target))
                        prey->RemoveAurasDueToSpell(SPELL_PLAGUE_BRAND, it->guid);
                it = _major.hgAdds.erase(it);
                continue;
            }
            Major::HgAdd& state = *it;
            ++it;
            if (state.kind == HG_ADD_GRUB)
                continue;
            Player* prey = ObjectAccessor::GetPlayer(*add, state.target);
            if (!prey || !prey->IsAlive())
            {
                prey = state.kind == HG_ADD_SLUDGE ? HgPrey(boss) : RandomHero();
                state.target = prey ? prey->GetGUID() : ObjectGuid::Empty;
            }
            state.actMs = state.actMs > diff ? state.actMs - diff : 0;
            if (state.kind == HG_ADD_SLUDGE)
            {
                if (state.planted)
                {
                    if (state.slamAt && _major.fightMs >= state.slamAt)
                    {
                        state.slamAt = 0;
                        for (Player* hero : Living())
                            if (InShape(state.slam, hero->GetPosition(), hero))
                                MgHurt(add, hero, HG_SLAM_SHARE, SPELL_LOG_HG_SLAM, SPELL_SCHOOL_MASK_NATURE);
                        Look(state.slam.at, SPELL_DUST_BLAST);
                        Shake(state.slam.at, HG_SLAM_REACH * 2.0f, SPELL_SHAKE_SMALL);
                        state.standUntil = _major.fightMs + HG_PLANT_MS;
                        state.actMs = HG_SLAM_EVERY_MS;
                    }
                    if (!state.slamAt && !state.untilErupt && _major.fightMs >= state.standUntil)
                    {
                        state.planted = false;
                        add->SetControlled(false, UNIT_STATE_ROOT);
                    }
                    continue;
                }
                if (!prey)
                    continue;
                if (!state.actMs && add->GetExactDist2d(prey) <= HG_SLAM_FROM)
                {
                    HgPlant(add, state);
                    continue;
                }
                if (step && add->GetExactDist2d(prey) > 2.0f)
                {
                    add->SetWalk(false);
                    add->GetMotionMaster()->MovePoint(1, prey->GetPositionX(), prey->GetPositionY(),
                        prey->GetPositionZ(), FORCED_MOVEMENT_NONE, 0.0f, 0.0f, true);
                }
                continue;
            }
            // A Plague Attendant: its cast stopped short is an interrupt.
            if (state.casting)
            {
                if (add->HasUnitState(UNIT_STATE_CASTING))
                    continue;
                state.casting = false;
                state.actMs = HG_SPOIL_EVERY_MS;
                if (Player* marked = ObjectAccessor::GetPlayer(*add, state.target))
                    marked->RemoveAurasDueToSpell(SPELL_PLAGUE_BRAND, add->GetGUID());
                if (!state.spoiled)
                    ModWarn("Spoil the Floor interrupted!", "7cff2c");
                continue;
            }
            if (_major.fightMs < state.standUntil || !prey)
                continue;
            if (!state.actMs)
                HgSpoil(add, state, prey);
            else if (step && add->GetExactDist2d(prey) > HG_SPOIL_REACH)
                add->GetMotionMaster()->MovePoint(1, prey->GetPositionX(), prey->GetPositionY(),
                    prey->GetPositionZ(), FORCED_MOVEMENT_NONE, 0.0f, 0.0f, true);
        }
    }

    // ---- His dances ----

    void HgDanceStart(Creature* boss, uint8 dance)
    {
        MajorLines const& lines = MAJOR_LINES[MAJOR_HEIGAN];
        _major.dancing = true;
        _major.scripted = true;                         // on his platform: not to be engaged (the run's tick)
        _major.dance = dance;
        _major.phase = dance == HG_LAST ? 3 : 2;
        _major.steps.clear();
        uint8 offset = dance == HG_LAST ? HgGroupSection() - 1 : 0;   // The Last Dance from where they stand
        auto add = [this, offset](uint8 step) { _major.steps.push_back(uint8((step - 1 + offset) % HG_SECTIONS) + 1); };
        if (dance == HG_SWEEP)
            std::for_each(std::begin(HG_SWEEP_STEPS), std::end(HG_SWEEP_STEPS), add);
        else if (dance == HG_AROUND)
            std::for_each(std::begin(HG_AROUND_STEPS), std::end(HG_AROUND_STEPS), add);
        else
            std::for_each(std::begin(HG_LAST_STEPS), std::end(HG_LAST_STEPS), add);
        _major.beat = 0;
        _major.beatMs = dance == HG_LAST ? HG_LAST_BEAT_MS : HG_BEAT_MS;
        _major.beatAt = _major.fightMs + HG_LEAD_MS;
        if (_major.ruptureAt)
        {
            _major.ruptureAt = 0;
            boss->SetControlled(false, UNIT_STATE_ROOT);
        }
        boss->InterruptNonMeleeSpells(false);
        boss->AttackStop();
        boss->SetReactState(REACT_PASSIVE);
        boss->StopMoving();
        Look(boss->GetPosition(), SPELL_DUST_BLAST);
        boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(),
            FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY()), CENTER.GetOrientation());
        boss->SetControlled(true, UNIT_STATE_ROOT);
        Look(CENTER, SPELL_DUST_BLAST);
        Zone(_major.platformMarkers, DECAL_CIRCLE, CENTER, 0.0f, HG_PLATFORM, DECAL_TOXIC, STYLE_SWIRL);
        boss->Yell(lines.Phase[dance == HG_LAST ? 1 : 0], LANG_UNIVERSAL);
        uint32 length = HG_LEAD_MS + uint32(_major.steps.size() - 1) * _major.beatMs;
        ModBar("dance", length, HG_DANCES[dance], "Spell_Shadow_CreepingPlague");
        Mod("X~next");
        if (dance == HG_LAST)
        {
            _major.lastDanceDue = false;
            _major.attendantDue = false;
            Announce("THE LAST DANCE: start in section " + std::to_string(_major.steps[0]) + ", 3 sec beats! Both "
                "grates open and a Sludgeguard follows: bait its slam the step before the hold.", true);
            HgGrubs(boss, 0);
            HgGrubs(boss, 1);
            // The Sludgeguard comes in behind: the section before the first, by its edge with it.
            uint8 behind = uint8((_major.steps[0] + HG_SECTIONS - 2) % HG_SECTIONS) + 1;
            if (Player* prey = HgPrey(boss))
                HgSludge(boss, OnyAt(HgAngle(behind) - HG_SECTION_HALF * 0.6f, 30.0f), prey, true);
        }
        else
            Announce(std::string(HG_DANCES[dance]) + ": he dances on his platform. Start in section "
                + std::to_string(_major.steps[0]) + ", then follow the blue ring, a step every 4 sec!", true);
        HgBeatShow(boss);
    }

    // The coming eruption's warning: the safe section's blue ring, its five others' green wedges filling.
    void HgBeatShow(Creature* boss)
    {
        DeleteAll(_major.safeMarkers);
        _major.safeMarkers.clear();
        uint8 safe = _major.steps[_major.beat];
        uint32 ms = _major.beatAt > _major.fightMs ? _major.beatAt - _major.fightMs : 1;
        Zone(_major.safeMarkers, DECAL_CIRCLE, OnyAt(HgAngle(safe), 30.0f), 0.0f, 8.0f, DECAL_SAFE, STYLE_RUNIC);
        for (uint8 k = 1; k <= HG_SECTIONS; ++k)
        {
            if (k == safe)
                continue;
            Blast wedge = Circle(Position(CENTER.GetPositionX(), CENTER.GetPositionY(),
                FloorAt(CENTER.GetPositionX(), CENTER.GetPositionY())), ARENA_RADIUS + 2.0f, 0.0f);
            wedge.shape = SHAPE_CONE;
            wedge.facing = HgAngle(k);
            wedge.halfArc = HG_SECTION_HALF;
            wedge.colour = DECAL_TOXIC;
            wedge.style = STYLE_SWIRL;
            wedge.harmless = true;                      // its harm dealt here (HgErupt)
            Danger(boss, wedge, ms);
        }
        if (_major.dance != HG_LAST)
            return;
        MajorLines const& lines = MAJOR_LINES[MAJOR_HEIGAN];
        if (_major.beat == HG_HOLD_STEP - 1)            // the step before the hold: the Sludgeguard slams
            for (Major::HgAdd& state : _major.hgAdds)
                if (state.escort)
                    if (Creature* add = instance->GetCreature(state.guid); add && add->IsAlive())
                        HgPlant(add, state);
        if (_major.beat == HG_HOLD_STEP)
        {
            boss->Yell("Again!", LANG_UNIVERSAL);
            Announce("AGAIN! Hold section " + std::to_string(safe) + " an extra beat!", true);
            if (_major.size >= 3)
                HgAttendant(boss, OnyAt(HgAngle(safe), ARENA_RADIUS - 4.0f), 1);
            else
                _major.attendantDue = true;             // alone (or two): after the hold
        }
        if (_major.beat == HG_HOLD_STEP + 1 && _major.attendantDue)
        {
            _major.attendantDue = false;
            if (!HgPriority())
                HgAttendant(boss, OnyAt(HgAngle(safe), ARENA_RADIUS - 4.0f), 1);
        }
        if (_major.beat == HG_WRAP_STEP)
        {
            boss->Yell(lines.Phase[2], LANG_UNIVERSAL);
            Announce("ACROSS THE SEAM: into section " + std::to_string(safe) + ", then straight back to "
                + std::to_string(_major.steps[HG_WRAP_STEP + 1]) + "!", true);
        }
    }

    // Every section but the safe one erupts (and his platform): the Heroes and adds caught, the puddles burned away;
    // a dormant clutch in the safe one hatches.
    void HgErupt(Creature* boss, uint8 safe)
    {
        for (Player* hero : Living())
            if (HgSection(hero->GetPosition()) != safe && !IsProtected(hero))
            {
                _major.caught = true;
                MgHurt(boss, hero, HG_ERUPT_SHARE, SPELL_LOG_HG_ERUPTION, SPELL_SCHOOL_MASK_NATURE);
            }
        for (uint8 k = 1; k <= HG_SECTIONS; ++k)
            if (k != safe)
                for (float radius : { 22.0f, 38.0f })
                    Look(OnyAt(HgAngle(k), radius), SPELL_DUST_BLAST);
        for (auto it = _major.puddles.begin(); it != _major.puddles.end();)
            if (HgSection(it->at) != safe)
            {
                DeleteAll(it->markers);
                it = _major.puddles.erase(it);
            }
            else
                ++it;
        for (Major::HgAdd& state : _major.hgAdds)
        {
            Creature* add = instance->GetCreature(state.guid);
            if (!add || !add->IsAlive() || state.escort)
                continue;
            if (HgSection(add->GetPosition()) != safe)
            {
                Unit::Kill(add, add, false);
                continue;
            }
            if (state.untilErupt && !state.slamAt)      // planted in the safe section: free again
            {
                state.untilErupt = false;
                state.planted = false;
                add->SetControlled(false, UNIT_STATE_ROOT);
            }
        }
        for (ObjectGuid const& guid : std::vector<ObjectGuid>(_major.clutches))
            if (Creature* clutch = instance->GetCreature(guid); clutch && clutch->IsAlive()
                && HgSection(clutch->GetPosition()) == safe)
                HgHatch(boss, guid, "A Rot Clutch hatches in the safe section");
    }

    void HgDance(Creature* boss)
    {
        if (_major.fightMs < _major.beatAt)
            return;
        HgErupt(boss, _major.steps[_major.beat]);
        if (++_major.beat < _major.steps.size())
        {
            _major.beatAt += _major.beatMs;
            HgBeatShow(boss);
            return;
        }
        HgDanceEnd(boss);
    }

    // Back to the floor (a burn window after The Last Dance), his live adds with him.
    void HgDanceEnd(Creature* boss)
    {
        bool last = _major.dance == HG_LAST;
        _major.dancing = false;
        _major.scripted = false;
        _major.phase = 1;
        DeleteAll(_major.platformMarkers);
        _major.platformMarkers.clear();
        DeleteAll(_major.safeMarkers);
        _major.safeMarkers.clear();
        for (Major::HgAdd& state : _major.hgAdds)        // the dance over, a planted Sludgeguard's hold is too
            if (state.untilErupt)
                state.untilErupt = false;
        boss->SetControlled(false, UNIT_STATE_ROOT);
        boss->SetReactState(REACT_AGGRESSIVE);
        Engage(boss);
        Mod("X~dance");
        if (last)
        {
            _major.lastDone = true;
            _major.floorUntil = _major.fightMs + HG_BURN_MS;
            Announce("The Last Dance is done: BURN HIM on the floor!", true);
        }
        else
        {
            ++_major.dancesDone;
            _major.floorUntil = _major.fightMs + (_major.lastDanceDue ? HG_SETTLE_MS : HG_FLOOR_MS);
        }
        if (!_major.lastDanceDue)
            ModBar("next", _major.floorUntil - _major.fightMs, HG_DANCES[_major.dancesDone % 2 ? HG_AROUND : HG_SWEEP],
                "Spell_Shadow_CreepingPlague");
        _major.hgBrandMs = std::max<uint32>(_major.hgBrandMs, HG_BRAND_FIRST_MS / 2);
        _major.hgRuptureMs = std::max<uint32>(_major.hgRuptureMs, HG_RUPTURE_FIRST_MS);
        HgClutches(boss);
    }

    // Each second: the puddles' and the platform's plague, the tracker.
    void HgSecond(Creature* boss)
    {
        for (Player* hero : Living())
        {
            if (_major.dancing && hero->GetExactDist2d(&CENTER) <= HG_PLATFORM)
            {
                MgHurt(boss, hero, HG_CLOUD_SHARE, SPELL_LOG_HG_CLOUD, SPELL_SCHOOL_MASK_NATURE);
                continue;
            }
            for (Major::HgPuddle const& puddle : _major.puddles)
                if (hero->GetExactDist2d(&puddle.at) <= HG_PUDDLE_RADIUS)
                {
                    MgHurt(boss, hero, HG_PUDDLE_SHARE, SPELL_LOG_HG_PUDDLE, SPELL_SCHOOL_MASK_NATURE);
                    break;
                }
        }
        if (!_major.falls && _carnageMs && _carnageMs <= 20000)
        {
            _major.falls = true;
            boss->Yell(MAJOR_LINES[MAJOR_HEIGAN].Enrage, LANG_UNIVERSAL);
        }
        HgStatus(boss);
    }

    void HgStatus(Creature* boss)
    {
        std::array<std::string, 4> now;
        now[0] = "Wave " + std::to_string(_wave) + "  |  Heigan " + std::to_string(int32(boss->GetHealthPct()))
            + "%  |  " + MgClock(_carnageMs) + " left";
        if (_major.dancing)
            now[1] = std::string(HG_DANCES[_major.dance]) + ": step " + std::to_string(_major.beat + 1) + " of "
                + std::to_string(_major.steps.size()) + "  |  safe: section "
                + std::to_string(_major.steps[_major.beat]);
        else
        {
            now[1] = _major.lastDone && _major.fightMs < _major.floorUntil ? "Burn window" : "The floor";
            if (_major.lastDanceDue)
                now[1] += "  |  The Last Dance comes";
            else if (_major.floorUntil > _major.fightMs)
                now[1] += "  |  " + std::string(HG_DANCES[_major.dancesDone % 2 ? HG_AROUND : HG_SWEEP]) + " in "
                    + std::to_string((_major.floorUntil - _major.fightMs + 999) / 1000) + "s";
        }
        now[2] = "Rot Clutches: " + std::to_string(_major.clutches.size()) + "  |  Puddles: "
            + std::to_string(_major.puddles.size());
        if (uint32 adds = uint32(_major.hgAdds.size()))
            now[2] += "  |  Adds: " + std::to_string(adds);
        now[3] = _major.markText;
        for (uint8 i = 0; i < now.size(); ++i)
            if (now[i] != _major.status[i])
            {
                _major.status[i] = now[i];
                Mod(now[i].empty() ? "Z~" + std::to_string(i + 1) : "S~" + std::to_string(i + 1) + "~" + now[i]);
            }
    }

    void HeiganTick(Creature* boss, uint32 diff)
    {
        if (!_major.laid)
            HgSetup(boss);
        _major.fightMs += diff;
        if (!_major.lastDone && !_major.lastDanceDue && boss->GetHealthPct() <= float(HG_LAST_DANCE_AT))
        {
            _major.lastDanceDue = true;
            if (_major.dancing)
                Announce("Heigan staggers: THE LAST DANCE comes right after this one!", true);
            else
                _major.floorUntil = _major.fightMs;     // at once (his Rupture landed first)
        }
        HgBrandsTick();
        if (_major.dancing)
            HgDance(boss);
        else
            HgFloor(boss, diff);
        HgAddsTick(boss, diff);
        if (Due(_major.cloudMs, diff, 1000))
            HgSecond(boss);
    }

    // His end (won, or the run gone): his adds, clutches, puddles and marks gone, the brands lifted, the tracker
    // cleared.
    void EndHeigan(Creature* boss)
    {
        for (Major::HgAdd const& state : _major.hgAdds)
            if (Creature* add = instance->GetCreature(state.guid))
                add->DespawnOrUnsummon();
        for (ObjectGuid const& guid : _major.clutches)
            if (Creature* clutch = instance->GetCreature(guid))
                clutch->DespawnOrUnsummon();
        for (Major::HgPuddle const& puddle : _major.puddles)
            DeleteAll(puddle.markers);
        DeleteAll(_major.platformMarkers);
        DeleteAll(_major.safeMarkers);
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
                player->RemoveAurasDueToSpell(SPELL_PLAGUE_BRAND);
        Mod("E");
        if (boss && boss->IsAlive())
        {
            boss->InterruptNonMeleeSpells(false);
            boss->SetReactState(REACT_AGGRESSIVE);
        }
    }

    // ---- Ignis the Furnace Master ----

    void IgSetup(Creature* boss)
    {
        _major.laid = true;
        _major.phase = 1;
        _major.igWakeMs = IG_WAKE_FIRST_MS;
        _major.igScorchMs = IG_SCORCH_FIRST_MS;
        _major.igJetsMs = IG_JETS_FIRST_MS;
        _major.igPotMs = IG_POT_FIRST_MS;
        Mod("E");
        ModBar("clock", IGNIS_CLOCK_MS, "The furnace takes everyone", "Spell_Fire_Volcano");
        ModBar("wake", IG_WAKE_FIRST_MS, "Activate Construct", "INV_Misc_Gear_01");
        ModBar("scorch", IG_SCORCH_FIRST_MS, "Scorch", "Spell_Fire_Immolation");
        ModBar("jets", IG_JETS_FIRST_MS, "Flame Jets", "Spell_Fire_Incinerate");
        ModBar("pot", IG_POT_FIRST_MS, "Slag Pot", "Spell_Fire_Fire");
        // The Coolant Pools, either side of the entrance (Heigan's side grates' bearings).
        for (float side : { -1.0f, 1.0f })
        {
            Position at = OnyAt(CENTER.GetOrientation() + side * float(M_PI) / 2.0f, IG_POOL_RING);
            at.m_positionZ = FloorAt(at.GetPositionX(), at.GetPositionY());
            _major.coolant.push_back(at);
            Zone(_major.coolantMarkers, DECAL_CIRCLE, at, 0.0f, IG_POOL_RADIUS, DECAL_SAFE, STYLE_SWIRL);
        }
        // The dormant constructs about the rim, between the pools.
        for (uint8 i = 0; i < IG_DORMANT; ++i)
            IgDormant(boss, CENTER.GetOrientation() + (float(i) + 0.5f) * 2.0f * float(M_PI) / float(IG_DORMANT));
        Announce("The Furnace Master: every Iron Construct he wakes makes him stronger. Heat it in his Scorched "
            "Ground, lead it MOLTEN into a blue Coolant Pool, then SHATTER it while it is Brittle!", true);
    }

    // A dormant Iron Construct by the rim at `angle`, facing the middle: stunned, out of reach, till he wakes it.
    Creature* IgDormant(Creature* boss, float angle)
    {
        Position at = OnyAt(angle, IG_DORMANT_RING);
        at.m_positionZ = FloorAt(at.GetPositionX(), at.GetPositionY());
        at.SetOrientation(angle + float(M_PI));
        TempSummon* add = instance->SummonCreature(NPC_IRON_CONSTRUCT, at);
        if (!add)
            return nullptr;
        OnyScale(boss, add, HgSolo() ? IG_CONSTRUCT_SOLO_SHARE : IG_CONSTRUCT_SHARE);
        add->SetReactState(REACT_PASSIVE);
        add->SetControlled(true, UNIT_STATE_STUNNED);
        add->SetUnitFlag(UNIT_FLAG_NOT_SELECTABLE | UNIT_FLAG_NON_ATTACKABLE);
        Major::IgConstruct state;
        state.guid = add->GetGUID();
        _major.constructs.push_back(state);
        return add;
    }

    uint32 IgAwake() const
    {
        uint32 awake = 0;
        for (Major::IgConstruct const& state : _major.constructs)
            awake += state.awake ? 1 : 0;
        return awake;
    }

    // Activate Construct: a dormant one (none left: a new one by the rim) wakes and goes for a Hero.
    void IgWake(Creature* boss)
    {
        std::vector<std::size_t> dormant;
        for (std::size_t i = 0; i < _major.constructs.size(); ++i)
            if (!_major.constructs[i].awake)
                dormant.push_back(i);
        if (dormant.empty())
        {
            if (!IgDormant(boss, frand(0.0f, 2.0f * float(M_PI))))
                return;
            dormant.push_back(_major.constructs.size() - 1);
        }
        Major::IgConstruct& state = _major.constructs[dormant[urand(0, uint32(dormant.size()) - 1)]];
        Creature* add = instance->GetCreature(state.guid);
        if (!add || !add->IsAlive())
            return;
        state.awake = true;
        add->SetControlled(false, UNIT_STATE_STUNNED);
        add->RemoveUnitFlag(UNIT_FLAG_NOT_SELECTABLE | UNIT_FLAG_NON_ATTACKABLE);
        add->SetReactState(REACT_AGGRESSIVE);
        if (Enemy* own = EnemyOf(add))
            own->scripted = false;
        Look(add->GetPosition(), SPELL_DUST_BLAST);
        if (Player* prey = RandomHero(); prey && add->AI())
        {
            add->SetInCombatWithZone();
            add->AI()->AttackStart(prey);
        }
        IgStrength(boss);
        ModWarn("Activate Construct: an Iron Construct wakes! Pick it up.", "ff9020");
        Announce("Ignis wakes an IRON CONSTRUCT: pick it up, drag it through his Scorched Ground and into a Coolant "
            "Pool!");
    }

    // Strength of the Creator: his stacks, one for each construct awake.
    void IgStrength(Creature* boss)
    {
        _major.strength = uint8(IgAwake());
        if (!_major.strength)
        {
            boss->RemoveAurasDueToSpell(SPELL_IG_STRENGTH);
            return;
        }
        Aura* aura = boss->GetAura(SPELL_IG_STRENGTH);
        if (!aura)
            aura = boss->AddAura(SPELL_IG_STRENGTH, boss);
        if (aura)
            aura->SetStackAmount(_major.strength);
    }

    // Heat on a construct (none on a Molten or Brittle one): its stacks shown, Molten at IG_MOLTEN_AT.
    void IgHeat(Creature* add, Major::IgConstruct& state, uint8 amount)
    {
        if (!state.awake || state.moltenUntil || state.brittleUntil)
            return;
        state.heat = uint8(std::min<uint32>(IG_MOLTEN_AT, state.heat + amount));
        if (state.heat < IG_MOLTEN_AT)
        {
            Aura* aura = add->GetAura(SPELL_IG_HEAT);
            if (!aura)
                aura = add->AddAura(SPELL_IG_HEAT, add);
            if (aura)
            {
                aura->SetStackAmount(state.heat);
                aura->SetMaxDuration(-1);
                aura->SetDuration(-1);
            }
            return;
        }
        state.heat = 0;
        state.moltenUntil = _major.fightMs + IG_MOLTEN_MS;
        add->RemoveAurasDueToSpell(SPELL_IG_HEAT);
        add->AddAura(SPELL_ASHEN_EMPOWERMENT, add);
        Look(add->GetPosition(), SPELL_FIRE_NOVA);
        ModWarn("An Iron Construct is MOLTEN: lead it into a Coolant Pool within 20 sec!", "ff5010");
    }

    // A Molten construct in a Coolant Pool: Brittle, stunned, its health cut low.
    void IgBrittle(Creature* add, Major::IgConstruct& state)
    {
        state.moltenUntil = 0;
        state.health = add->GetHealth();
        state.brittleUntil = _major.fightMs + IG_BRITTLE_MS;
        add->RemoveAurasDueToSpell(SPELL_ASHEN_EMPOWERMENT);
        add->AttackStop();
        add->StopMoving();
        add->AddAura(SPELL_IG_BRITTLE, add);
        add->SetControlled(true, UNIT_STATE_STUNNED);
        add->SetHealth(std::max<uint32>(1, std::min(add->GetHealth(),
            uint32(float(add->GetMaxHealth()) * IG_BRITTLE_LEFT))));
        Look(add->GetPosition(), SPELL_DUST_BLAST);
        ModWarn("BRITTLE: shatter the Iron Construct within 15 sec!", "60c0ff");
    }

    // A Brittle construct killed: it Shatters, those near it caught in the blast.
    void IgShatter(Creature* boss, Position const& at)
    {
        Look(at, SPELL_EXPLOSION);
        Shake(at, IG_SHATTER_REACH * 2.0f, SPELL_SHAKE_SMALL);
        for (Player* hero : Living())
            if (hero->GetExactDist2d(&at) <= IG_SHATTER_REACH)
                MgHurt(boss, hero, IG_SHATTER_SHARE, SPELL_LOG_IG_SHATTER, SPELL_SCHOOL_MASK_FIRE);
        if (_major.lastShatter && _major.fightMs - _major.lastShatter <= IG_SHATTERED_MS)
            _major.shatteredTwo = true;
        _major.lastShatter = _major.fightMs;
        ModWarn("SHATTERED! Strength of the Creator loses a stack.", "60c0ff");
    }

    // Each update: the constructs' states (fallen, Shattered, Brittle's and Molten's ends, the pools).
    void IgConstructsTick(Creature* boss)
    {
        bool changed = false;
        for (auto it = _major.constructs.begin(); it != _major.constructs.end();)
        {
            Creature* add = instance->GetCreature(it->guid);
            if (!add || !add->IsAlive())
            {
                if (it->brittleUntil)
                    IgShatter(boss, add ? add->GetPosition() : it->at);
                changed |= it->awake;
                it = _major.constructs.erase(it);
                continue;
            }
            Major::IgConstruct& state = *it;
            ++it;
            state.at = add->GetPosition();
            if (!state.awake)
                continue;
            if (state.brittleUntil)
            {
                if (_major.fightMs < state.brittleUntil)
                    continue;
                state.brittleUntil = 0;             // it lives through it: awake again, healed back, unheated
                state.heat = 0;
                add->RemoveAurasDueToSpell(SPELL_IG_BRITTLE);
                add->SetControlled(false, UNIT_STATE_STUNNED);
                add->SetHealth(std::min(add->GetMaxHealth(), std::max(add->GetHealth(), state.health)));
                if (Player* prey = RandomHero(); prey && add->AI())
                    add->AI()->AttackStart(prey);
                ModWarn("The Brittle construct recovers, whole again!", "ff9020");
                continue;
            }
            if (!state.moltenUntil)
                continue;
            if (_major.fightMs >= state.moltenUntil)
            {
                state.moltenUntil = 0;
                add->RemoveAurasDueToSpell(SPELL_ASHEN_EMPOWERMENT);
                ModWarn("A Molten construct cools before it reached a pool: heat it again!", "ff9020");
                continue;
            }
            for (Position const& pool : _major.coolant)
                if (add->GetExactDist2d(&pool) <= IG_POOL_RADIUS)
                {
                    IgBrittle(add, state);
                    break;
                }
        }
        if (changed)
            IgStrength(boss);
    }

    // Scorch: he turns to his target and fires a cone before him.
    void IgScorch(Creature* boss)
    {
        Unit* victim = boss->GetVictim();
        if (!victim)
            return;
        boss->SetFacingToObject(victim);
        boss->SetControlled(true, UNIT_STATE_ROOT);
        Blast cone = Circle(boss->GetPosition(), IG_SCORCH_REACH, 0.0f);
        cone.shape = SHAPE_CONE;
        cone.facing = boss->GetAngle(victim);
        cone.halfArc = float(M_PI) / 4.0f;
        cone.colour = DECAL_DANGER;
        cone.style = STYLE_CRACKED;
        cone.harmless = true;                           // its harm dealt here (IgScorchLands)
        _major.scorch = cone;
        _major.scorchAt = _major.fightMs + IG_SCORCH_MS;
        Danger(boss, cone, IG_SCORCH_MS);
    }

    // Scorch lands: those in it burned, constructs in it heated, Scorched Ground where it burned.
    void IgScorchLands(Creature* boss)
    {
        _major.scorchAt = 0;
        boss->SetControlled(false, UNIT_STATE_ROOT);
        Blast const& cone = _major.scorch;
        for (Player* hero : Living())
            if (hero->GetGUID() != _major.potted && InShape(cone, hero->GetPosition(), hero))
                MgHurt(boss, hero, IG_SCORCH_SHARE, SPELL_LOG_IG_SCORCH, SPELL_SCHOOL_MASK_FIRE);
        for (Major::IgConstruct& state : _major.constructs)
            if (Creature* add = instance->GetCreature(state.guid); add && add->IsAlive()
                && InShape(cone, add->GetPosition(), add))
                IgHeat(add, state, IG_BLAST_HEAT);
        float along = IG_SCORCH_REACH - IG_GROUND_RADIUS * 0.6f;
        Position at(cone.at.GetPositionX() + along * std::cos(cone.facing),
            cone.at.GetPositionY() + along * std::sin(cone.facing), 0.0f);
        if (at.GetExactDist2d(&CENTER) > ARENA_RADIUS - IG_GROUND_RADIUS)   // kept on the floor
        {
            float angle = CENTER.GetAngle(&at);
            at = OnyAt(angle, ARENA_RADIUS - IG_GROUND_RADIUS);
        }
        IgLayGround(at);
        for (float reach : { 4.0f, 8.0f, 11.0f })
            Look(Position(cone.at.GetPositionX() + reach * std::cos(cone.facing),
                cone.at.GetPositionY() + reach * std::sin(cone.facing), cone.at.GetPositionZ()), SPELL_FIRE_NOVA);
    }

    // Scorched Ground: IG_GROUND_SHARE a second within it for IG_GROUND_MS; constructs in it heat (the oldest past
    // the most goes).
    void IgLayGround(Position const& where)
    {
        if (_major.grounds.size() >= IG_GROUNDS_MOST)
        {
            DeleteAll(_major.grounds.front().markers);
            _major.grounds.erase(_major.grounds.begin());
        }
        Major::IgGround ground;
        ground.at = Position(where.GetPositionX(), where.GetPositionY(),
            FloorAt(where.GetPositionX(), where.GetPositionY()));
        ground.until = _major.fightMs + IG_GROUND_MS;
        Zone(ground.markers, DECAL_CIRCLE, ground.at, 0.0f, IG_GROUND_RADIUS, DECAL_DANGER, STYLE_CRACKED);
        _major.grounds.push_back(ground);
    }

    // Flame Jets: a circle under every Hero (the one in his pot aside).
    void IgJets(Creature* boss)
    {
        _major.jetSpots.clear();
        for (Player* hero : Living())
        {
            if (hero->GetGUID() == _major.potted)
                continue;
            Position at(hero->GetPositionX(), hero->GetPositionY(),
                FloorAt(hero->GetPositionX(), hero->GetPositionY()));
            Blast jet = Circle(at, IG_JET_RADIUS, 0.0f);
            jet.colour = DECAL_DANGER;
            jet.style = STYLE_HAZARD;
            jet.harmless = true;                        // its harm dealt here (IgJetsLand)
            Danger(boss, jet, IG_JETS_MS);
            _major.jetSpots.push_back(at);
        }
        _major.jetsAt = _major.fightMs + IG_JETS_MS;
        Announce("FLAME JETS: get out of the circle under you! Leave one on a construct to heat it.");
    }

    void IgJetsLand(Creature* boss)
    {
        _major.jetsAt = 0;
        auto caught = [this](WorldObject const* who)
        {
            for (Position const& spot : _major.jetSpots)
                if (who->GetExactDist2d(&spot) <= IG_JET_RADIUS)
                    return true;
            return false;
        };
        for (Player* hero : Living())
            if (hero->GetGUID() != _major.potted && caught(hero))
                MgHurt(boss, hero, IG_JETS_SHARE, SPELL_LOG_IG_JETS, SPELL_SCHOOL_MASK_FIRE);
        for (Major::IgConstruct& state : _major.constructs)
            if (Creature* add = instance->GetCreature(state.guid); add && add->IsAlive() && caught(add))
                IgHeat(add, state, IG_BLAST_HEAT);
        for (Position const& spot : _major.jetSpots)
            Look(spot, SPELL_FIRE_NOVA);
        _major.jetSpots.clear();
    }

    // Slag Pot: a Hero seized to his side and held (alone: burned where they stand).
    void IgPot(Creature* boss)
    {
        Player* hero = HgPrey(boss);
        if (!hero)
            return;
        _major.potted = hero->GetGUID();
        _major.potUntil = _major.fightMs + IG_POT_MS;
        if (!HgSolo())
        {
            float angle = boss->GetOrientation() + float(M_PI) / 2.0f;
            float x = boss->GetPositionX() + 3.0f * std::cos(angle), y = boss->GetPositionY() + 3.0f * std::sin(angle);
            hero->NearTeleportTo(x, y, FloorAt(x, y), hero->GetOrientation());
            hero->SetControlled(true, UNIT_STATE_STUNNED);
        }
        Look(hero->GetPosition(), SPELL_FIRE_NOVA);
        _major.markText = "Slag Pot: " + Clean(hero->GetName()) + " (heal them through it)";
        ModTo(hero, "W~SLAG POT: you burn in Ignis's pot for 6 sec!~ff5010");
        Announce("Ignis seizes " + hero->GetName() + " in his SLAG POT: heal them through it!");
    }

    // Out of the pot: let go, and Slag Imbued if they lived.
    void IgPotEnd()
    {
        if (Player* hero = ObjectAccessor::GetPlayer(instance, _major.potted))
        {
            if (!HgSolo())
                hero->SetControlled(false, UNIT_STATE_STUNNED);
            if (hero->IsAlive())
                hero->AddAura(SPELL_IG_SLAG_IMBUED, hero);
        }
        _major.potted.Clear();
        _major.potUntil = 0;
        _major.markText.clear();
    }

    // Each second: Scorched Ground's burn and heat, Molten constructs' fire, the pot, the tracker.
    void IgSecond(Creature* boss)
    {
        for (auto it = _major.grounds.begin(); it != _major.grounds.end();)
            if (_major.fightMs >= it->until)
            {
                DeleteAll(it->markers);
                it = _major.grounds.erase(it);
            }
            else
                ++it;
        auto inGround = [this](WorldObject const* who)
        {
            for (Major::IgGround const& ground : _major.grounds)
                if (who->GetExactDist2d(&ground.at) <= IG_GROUND_RADIUS)
                    return true;
            return false;
        };
        for (Player* hero : Living())
            if (hero->GetGUID() != _major.potted && inGround(hero))
                MgHurt(boss, hero, IG_GROUND_SHARE, SPELL_LOG_IG_GROUND, SPELL_SCHOOL_MASK_FIRE);
        for (Major::IgConstruct& state : _major.constructs)
        {
            Creature* add = instance->GetCreature(state.guid);
            if (!add || !add->IsAlive() || !state.awake)
                continue;
            if (state.moltenUntil)
            {
                for (Player* hero : Living())
                    if (hero->GetGUID() != _major.potted && add->GetExactDist2d(hero) <= IG_MOLTEN_REACH)
                        MgHurt(add, hero, IG_MOLTEN_SHARE, SPELL_LOG_IG_MOLTEN, SPELL_SCHOOL_MASK_FIRE);
                continue;
            }
            if (inGround(add))
                IgHeat(add, state, 1);
        }
        if (Player* hero = ObjectAccessor::GetPlayer(instance, _major.potted))
            MgHurt(boss, hero, IG_POT_SHARE, SPELL_LOG_IG_SLAG, SPELL_SCHOOL_MASK_FIRE);
        if (!_major.falls && _carnageMs && _carnageMs <= 20000)
        {
            _major.falls = true;
            boss->Yell(MAJOR_LINES[MAJOR_IGNIS].Enrage, LANG_UNIVERSAL);
        }
        IgStatus(boss);
    }

    void IgStatus(Creature* boss)
    {
        std::array<std::string, 4> now;
        now[0] = "Wave " + std::to_string(_wave) + "  |  Ignis " + std::to_string(int32(boss->GetHealthPct()))
            + "%  |  " + MgClock(_carnageMs) + " left";
        uint32 molten = 0, brittle = 0;
        for (Major::IgConstruct const& state : _major.constructs)
        {
            molten += state.moltenUntil ? 1 : 0;
            brittle += state.brittleUntil ? 1 : 0;
        }
        now[1] = "Constructs awake: " + std::to_string(IgAwake()) + "  |  Strength +"
            + std::to_string(uint32(IG_STRENGTH * 100.0f) * _major.strength) + "%";
        if (_major.roaring)
            now[1] += "  |  The Furnace Roars";
        now[2] = "Molten: " + std::to_string(molten) + "  |  Brittle: " + std::to_string(brittle)
            + "  |  Scorched Ground: " + std::to_string(_major.grounds.size());
        now[3] = _major.markText;
        for (uint8 i = 0; i < now.size(); ++i)
            if (now[i] != _major.status[i])
            {
                _major.status[i] = now[i];
                Mod(now[i].empty() ? "Z~" + std::to_string(i + 1) : "S~" + std::to_string(i + 1) + "~" + now[i]);
            }
    }

    void IgnisTick(Creature* boss, uint32 diff)
    {
        if (!_major.laid)
            IgSetup(boss);
        _major.fightMs += diff;
        if (!_major.roaring && boss->GetHealthPct() <= float(IG_ROAR_AT))
        {
            _major.roaring = true;
            _major.phase = 2;
            _major.igScorchMs = std::min(_major.igScorchMs, IG_SCORCH_ROAR_MS);
            boss->Yell(MAJOR_LINES[MAJOR_IGNIS].Phase[0], LANG_UNIVERSAL);
            Announce("THE FURNACE ROARS: Ignis wakes two constructs at a time and Scorches faster!", true);
        }
        IgConstructsTick(boss);
        if (_major.potUntil && _major.fightMs >= _major.potUntil)
            IgPotEnd();
        if (_major.scorchAt && _major.fightMs >= _major.scorchAt)
            IgScorchLands(boss);
        if (_major.jetsAt && _major.fightMs >= _major.jetsAt)
            IgJetsLand(boss);
        uint32 wakeEvery = HgSolo() ? IG_WAKE_SOLO_MS : IG_WAKE_EVERY_MS;
        if (Due(_major.igWakeMs, diff, wakeEvery))
        {
            uint32 most = HgSolo() ? IG_AWAKE_SOLO : IG_AWAKE_MOST;
            for (uint8 i = 0; i < (_major.roaring ? 2 : 1) && IgAwake() < most; ++i)
                IgWake(boss);
            ModBar("wake", wakeEvery, "Activate Construct", "INV_Misc_Gear_01");
        }
        uint32 scorchEvery = _major.roaring ? IG_SCORCH_ROAR_MS : IG_SCORCH_EVERY_MS;
        if (!_major.scorchAt && !_major.jetsAt && Due(_major.igScorchMs, diff, scorchEvery))
        {
            IgScorch(boss);
            ModBar("scorch", scorchEvery, "Scorch", "Spell_Fire_Immolation");
        }
        if (!_major.jetsAt && !_major.scorchAt && Due(_major.igJetsMs, diff, IG_JETS_EVERY_MS))
        {
            IgJets(boss);
            ModBar("jets", IG_JETS_EVERY_MS, "Flame Jets", "Spell_Fire_Incinerate");
        }
        if (!_major.potted && Due(_major.igPotMs, diff, IG_POT_EVERY_MS))
        {
            IgPot(boss);
            ModBar("pot", IG_POT_EVERY_MS, "Slag Pot", "Spell_Fire_Fire");
        }
        if (Due(_major.igSecondMs, diff, 1000))
            IgSecond(boss);
    }

    // His end (won, or the run gone): his constructs, his ground and pools gone, the pot let go, the tracker
    // cleared.
    void EndIgnis(Creature* boss)
    {
        if (_major.potted)
            IgPotEnd();
        for (Major::IgConstruct const& state : _major.constructs)
            if (Creature* add = instance->GetCreature(state.guid))
                add->DespawnOrUnsummon();
        for (Major::IgGround const& ground : _major.grounds)
            DeleteAll(ground.markers);
        DeleteAll(_major.coolantMarkers);
        Mod("E");
        if (boss && boss->IsAlive())
        {
            boss->RemoveAurasDueToSpell(SPELL_IG_STRENGTH);
            boss->SetReactState(REACT_AGGRESSIVE);
        }
    }

    void StartPhase(Creature* boss)
    {
        uint8 index = _major.kind == MAJOR_CHAMPION ? _major.weapon : _major.phaseCount;
        if (index < 3 && *MAJOR_LINES[_major.kind].Phase[index])
            boss->Yell(MAJOR_LINES[_major.kind].Phase[index], LANG_UNIVERSAL);
        ++_major.phaseCount;
        _major.phaseMs = _major.kind == MAJOR_MATRON ? WEBSTORM_MS : PHASE_MS;
        _major.step = 0;
        _major.stepMs = 0;
        switch (_major.kind)
        {
            case MAJOR_CAPTAIN:
                boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(), CENTER.GetPositionZ(),
                    boss->GetOrientation());
                boss->SetControlled(true, UNIT_STATE_ROOT);
                _major.taken = TRIAL_TAKEN;
                Announce(boss->GetName() + ": TRIAL BY FIRE! Cannon volleys incoming, watch the floor!", true);
                break;
            case MAJOR_COLOSSUS:
                boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(), CENTER.GetPositionZ(),
                    boss->GetOrientation());
                boss->SetControlled(true, UNIT_STATE_ROOT);
                _major.taken = 0.0f;
                boss->ApplySpellImmune(0, IMMUNITY_DAMAGE, SPELL_SCHOOL_MASK_ALL, true);
                _major.phaseMs = SHATTER_MS;
                _major.shockMs = 1000;
                _major.shockBand = 0;
                RaiseCores(boss);
                Announce(boss->GetName() + " SHATTERS ITS CORE: kill every Slag Core within 20 sec, and ride out "
                    "the shockwaves!", true);
                break;
            case MAJOR_MATRON:
                boss->AttackStop();
                boss->SetControlled(true, UNIT_STATE_ROOT);
                boss->SetUnitFlag(UNIT_FLAG_NOT_SELECTABLE);
                Announce(boss->GetName() + " climbs out of reach: WEBSTORM!", true);
                break;
            case MAJOR_WARDEN:
                boss->NearTeleportTo(CENTER.GetPositionX(), CENTER.GetPositionY(), CENTER.GetPositionZ(),
                    boss->GetOrientation());
                boss->SetControlled(true, UNIT_STATE_ROOT);
                Announce(boss->GetName() + ": OVERLOAD! The runeforges fire in pairs, watch the beams!", true);
                break;
            case MAJOR_CHAMPION:
                // A weapon change: its signature, kept at least 10 sec.
                _major.weapon = uint8(_major.weapon + 1);
                _major.phaseMs = WEAPON_LEAST_MS;
                _major.t4 = 3000;
                if (_major.weapon == 3)
                    if (Aura* aura = boss->AddAura(SPELL_ASHEN_EMPOWERMENT, boss))
                    {
                        aura->SetMaxDuration(int32(CARNAGE_MS));
                        aura->SetDuration(int32(CARNAGE_MS));
                    }
                Announce(boss->GetName() + std::string(_major.weapon == 1 ? " takes up the Ironbreaker!"
                    : _major.weapon == 2 ? " takes up the Ashen Glaive!" : " takes up the Executioner's Blade!"),
                    true);
                break;
            default:
                break;
        }
    }

    void PhaseTick(Creature* boss, uint32 diff)
    {
        if (_major.kind == MAJOR_COLOSSUS)
        {
            ShatterTick(boss, diff);
            return;
        }
        if (_major.kind == MAJOR_CHAMPION)
        {
            // Its weapons' least time: the Champion fights on meanwhile.
            _major.phaseMs = _major.phaseMs > diff ? _major.phaseMs - diff : 0;
            if (!_major.phaseMs)
                _major.phase = 0;
            if (_major.t4 > diff)
                _major.t4 -= diff;
            else
            {
                _major.t4 = _major.weapon == 3 ? 20000 : 24000;
                WeaponStrike(boss);
            }
            return;
        }
        // Three dangers 4 sec apart (Webstorm: two), each with its own 4 sec warning.
        uint8 steps = _major.kind == MAJOR_MATRON ? 2 : 3;
        _major.stepMs = _major.stepMs > diff ? _major.stepMs - diff : 0;
        if (!_major.stepMs && _major.step < steps)
        {
            _major.stepMs = 4000;
            ++_major.step;
            float angle = frand(0.0f, 2.0f * float(M_PI));
            if (_major.kind == MAJOR_CAPTAIN)           // Trial by Fire: a volley under every Hero, and more
                Volley(boss, 3, 7.0f, 3500);
            else if (_major.kind == MAJOR_WARDEN)       // Overload: two forges' beams crossing on a Hero
                Overload(boss);
            else
                Third(boss, angle, 0.2f, 4000);
        }
        _major.phaseMs = _major.phaseMs > diff ? _major.phaseMs - diff : 0;
        if (_major.phaseMs)
            return;
        // The phase ends.
        _major.phase = 0;
        _major.taken = 1.0f;
        boss->SetControlled(false, UNIT_STATE_ROOT);
        if (_major.kind == MAJOR_MATRON)
            boss->RemoveUnitFlag(UNIT_FLAG_NOT_SELECTABLE);
        Engage(boss);
    }

    // Final Stand (the Captain), Unstable Forge (the Colossus: Molten Rupture sooner), Meltdown (the Forgewarden),
    // the Firepit Answers (the Champion: the arena's edge ignites).
    void Enrage(Creature* boss)
    {
        if (*MAJOR_LINES[_major.kind].Enrage)
            boss->Yell(MAJOR_LINES[_major.kind].Enrage, LANG_UNIVERSAL);
        Enemy* own = EnemyOf(boss);
        switch (_major.kind)
        {
            case MAJOR_CAPTAIN:
                if (own)
                    own->damage *= FINAL_STAND_DAMAGE;
                // Final Stand: a blast that shakes the whole arena, and the Captain grows; his guns keep firing
                // (Broadside).
                Look(boss->GetPosition(), SPELL_EXPLOSION_HUGE);
                Shake(boss->GetPosition(), 0.0f, SPELL_SHAKE_MEDIUM);
                boss->SetObjectScale(boss->GetObjectScale() * 1.25f);
                _major.t3 = 3000;
                [[fallthrough]];
            case MAJOR_WARDEN:
                if (Aura* aura = boss->AddAura(SPELL_ASHEN_EMPOWERMENT, boss))
                {
                    aura->SetMaxDuration(int32(CARNAGE_MS));
                    aura->SetDuration(int32(CARNAGE_MS));
                }
                Announce(boss->GetName() + (_major.kind == MAJOR_CAPTAIN ? " makes a FINAL STAND!"
                    : " melts down: its runeforges fire faster!"), true);
                break;
            case MAJOR_COLOSSUS:
                _major.edgeRadius = ARENA_RADIUS - 2.0f;
                _major.edgeMs = EDGE_SHRINK_EVERY_MS;
                LayForgeEdge();
                Announce(boss->GetName() + "'s FORGE BREAKS OPEN: the edge burns inward and the heat climbs, "
                    "close in!", true);
                break;
            case MAJOR_CHAMPION:
                _major.edgeAt = _runMs + 6000;
                for (float a = 0.0f; a < 2.0f * float(M_PI); a += 0.12f)
                {
                    float x = CENTER.GetPositionX() + (ARENA_RADIUS - 2.0f) * std::cos(a);
                    float y = CENTER.GetPositionY() + (ARENA_RADIUS - 2.0f) * std::sin(a);
                    if (GameObject* marker = Marker(GO_EMBERS, Position(x, y, FloorAt(x, y))))
                        _major.edgeMarkers.push_back(marker->GetGUID());
                }
                Announce("THE FIREPIT ANSWERS: the arena's edge ignites in 6 sec, get to the middle!", true);
                break;
            default:
                break;
        }
    }

    // Each second: the burning edge (the Champion's last stand), the Carnage clock.
    void MajorSecond()
    {
        WebsTick();
        if (_major.kind == MAJOR_COLOSSUS && _major.edgeRadius > 0.0f)
            if (Creature* boss = instance->GetCreature(_major.guid))
                for (Player* hero : Living())
                    if (hero->GetExactDist2d(CENTER.GetPositionX(), CENTER.GetPositionY()) >= _major.edgeRadius)
                        Burn(boss, hero, EDGE_SHARE, SPELL_ERUPTION_LOG);
        if (_major.edgeAt && _runMs >= _major.edgeAt)
        {
            Unit* source = AffixSource();
            for (Player* hero : Living())
                if (hero->GetExactDist2d(CENTER.GetPositionX(), CENTER.GetPositionY()) >= ARENA_RADIUS - 4.0f)
                    Burn(source, hero, 0.03f, SPELL_ERUPTION_LOG);
        }
        if (!_carnageMs)
            return;
        _carnageMs = _carnageMs > 1000 ? _carnageMs - 1000 : 0;
        uint32 left = _carnageMs / 1000;
        if (left == 120 || left == 60 || left == 30)
            Announce("Carnage: " + std::to_string(left) + " sec left!", true);
        if (left && left <= 30 && left % 3 == 0)
            Cheer(60);
        else if (left && left <= 10)
            Announce(std::to_string(left) + "...", true);
        if (_carnageMs)
            return;
        Announce("Time's up: the arena DETONATES!", true);
        for (Player* player : Living())
        {
            if (Record* record = RecordOf(player))
                record->killer = "Marked for Carnage";
            Unit::Kill(player, player, false);
        }
    }

    void EndMajor(Creature* boss)
    {
        if (boss && !boss->IsAlive() && _major.kind)
            boss->Yell(MAJOR_LINES[_major.kind].Fall, LANG_UNIVERSAL);
        if (boss)
        {
            boss->SetControlled(false, UNIT_STATE_ROOT);
            boss->RemoveUnitFlag(UNIT_FLAG_NOT_SELECTABLE);
        }
        if (boss && !boss->IsAlive())
            AchieveMajor();
        if (_major.kind == MAJOR_ONYXIA)
            EndOnyxia(boss);
        if (_major.kind == MAJOR_MARROWGAR)
        {
            if (boss && !boss->IsAlive())
                AwardFrozenWings();
            EndMarrowgar(boss);
        }
        if (_major.kind == MAJOR_HEIGAN)
            EndHeigan(boss);
        if (_major.kind == MAJOR_IGNIS)
            EndIgnis(boss);
        for (ObjectGuid const& guid : _major.edgeMarkers)
            if (GameObject* marker = instance->GetGameObject(guid))
                marker->Delete();
        // The Forgewarden's burning ground goes out with it.
        for (auto it = _pools.begin(); it != _pools.end();)
            if (it->lasting)
            {
                DeleteAll(it->markers);
                it = _pools.erase(it);
            }
            else
                ++it;
        // The Captain's last: a huge blast, and his guns blow with him.
        if (boss && !boss->IsAlive() && _major.kind == MAJOR_CAPTAIN)
        {
            Look(boss->GetPosition(), SPELL_EXPLOSION_HUGE);
            Shake(boss->GetPosition(), 0.0f, SPELL_SHAKE_MEDIUM);
            uint32 delay = 400;
            for (Position const& muzzle : _major.cannons)
            {
                Queue(muzzle, SPELL_EXPLOSION, delay);
                delay += 250;
            }
        }
        for (ObjectGuid const& guid : _major.props)
            if (GameObject* prop = instance->GetGameObject(guid))
                prop->Delete();
        // His kegs go out with him (their fuses with them).
        for (auto it = _blasts.begin(); it != _blasts.end();)
            if (it->keg)
            {
                DeleteAll(it->markers);
                it = _blasts.erase(it);
            }
            else
                ++it;
        for (ObjectGuid const& guid : _major.kegs)
            if (Creature* keg = instance->GetCreature(guid))
                keg->DespawnOrUnsummon();
        for (Web const& web : _webs)
        {
            for (ObjectGuid const& guid : web.markers)
                if (GameObject* marker = instance->GetGameObject(guid))
                    marker->Delete();
            if (Creature* anchor = instance->GetCreature(web.anchor))
                anchor->DespawnOrUnsummon();
        }
        _webs.clear();
        DespawnCores();
        ClearVents();
        if (boss)
            boss->ApplySpellImmune(0, IMMUNITY_DAMAGE, SPELL_SCHOOL_MASK_ALL, false);
        _major = Major();
        if (_carnageMs)
        {
            _carnageMs = 0;
            Announce("The Carnage is ended: the arena is spared.", true);
        }
        if (boss && !boss->IsAlive())
            Cheer(100);                             // the boss beaten: the crowd roars
    }

    // ---- Achievements (firepit_achievements.h) ----------------------------------------------------------------

    // The Heroes still in the run (standing or fallen; not those who left).
    std::vector<Player*> InRun() const
    {
        std::vector<Player*> heroes;
        for (auto const& [guid, record] : _records)
            if (!record.left)
                if (Player* player = ObjectAccessor::GetPlayer(instance, guid))
                    heroes.push_back(player);
        return heroes;
    }

    // A wave cleared: its waves' achievements for everyone in the run, and the run's feats of the moment: Blazing
    // Vanquisher (a Hero's 100,000 killing blows and 1,000,000,000 damage in the run), Flamewreath (a run of 5 Heroes
    // or more, begun at wave 1, wave 130 cleared with no Hero ever fallen, the Depths' half included: the records
    // come down).
    void AchieveWave(std::vector<Player*> const& living)
    {
        constexpr uint32 VANQUISHER_KILLS = 100000, FLAMEWREATH_WAVE = 130, FLAMEWREATH_GROUP = 5;
        constexpr uint64 VANQUISHER_DAMAGE = 1000000000;
        // The legends: wave 100 cleared within a minute of its start; waves 1 to 100 alone, never falling; wave 50
        // within 20 minutes of a run begun at wave 1 (the run's clock: the breathers count).
        constexpr uint32 BLINK_WAVE = 100, BLINK_MS = 60000, UNDYING_WAVE = 100, WILDFIRE_WAVE = 50;
        constexpr uint32 WILDFIRE_MS = 20 * MINUTE * IN_MILLISECONDS;
        bool fallen = std::any_of(_records.begin(), _records.end(),
            [](auto const& entry) { return entry.second.deaths > 0; });
        uint32 began = _setup.carry ? _setup.carry->startWave : _setup.startWave;
        for (Player* hero : InRun())
        {
            FirepitAchievements::WaveCleared(hero, _wave, _groupSize);
            if (_wave >= 25 && !fallen)
                FirepitAchievements::Award(hero, FirepitAchievements::UNTOUCHABLE);
            if (_wave >= FLAMEWREATH_WAVE && began == 1 && !fallen && _groupSize >= FLAMEWREATH_GROUP)
                FirepitAchievements::Award(hero, FirepitAchievements::FLAMEWREATH);
            if (Record const* record = RecordOf(hero);
                record && record->kills >= VANQUISHER_KILLS && record->damage >= VANQUISHER_DAMAGE)
                FirepitAchievements::Award(hero, FirepitAchievements::BLAZING_VANQUISHER);
            if (_pressure >= PRESSURE_MOST)
                FirepitAchievements::Award(hero, FirepitAchievements::PRESSURE_COOKER);
            if (_wave == BLINK_WAVE && _runMs - _waveStartMs <= BLINK_MS)
                FirepitAchievements::Award(hero, FirepitAchievements::BLINK_OF_AN_EMBER);
            if (_wave >= UNDYING_WAVE && began == 1 && !fallen && _groupSize == 1)
                FirepitAchievements::Award(hero, FirepitAchievements::THE_UNDYING);
            if (_wave >= WILDFIRE_WAVE && began == 1 && _runMs <= WILDFIRE_MS)
                FirepitAchievements::Award(hero, FirepitAchievements::WILDFIRE_RUN);
        }
        if (living.size() == 1 && _groupSize >= 3)
            FirepitAchievements::Award(living.front(), FirepitAchievements::LAST_ONE_STANDING);
    }

    // Wave 105 cleared: every Hero in the run learns the Blazing Champion's Wings (titan_cosmetics.sql, 94703).
    void AwardBlazingWings()
    {
        for (Player* hero : InRun())
        {
            if (hero->HasSpell(SPELL_BLAZING_WINGS))
                continue;
            hero->learnSpell(SPELL_BLAZING_WINGS);
            ChatHandler(hero->GetSession()).SendSysMessage(
                "|cffff7a1aYou have earned the Blazing Champion's Wings!|r Find them in your spellbook.");
        }
    }

    // Lord Marrowgar down: every Hero in the run learns the Wings of the Frozen Monstrosity (94735).
    void AwardFrozenWings()
    {
        for (Player* hero : InRun())
        {
            if (hero->HasSpell(SPELL_FROZEN_WINGS))
                continue;
            hero->learnSpell(SPELL_FROZEN_WINGS);
            ChatHandler(hero->GetSession()).SendSysMessage(
                "|cff9fd8ffYou have earned the Wings of the Frozen Monstrosity!|r Find them in your spellbook.");
        }
    }

    // An enemy down: the bosses (the ladder's each), the whelps.
    void AchieveFallen(Creature* enemy)
    {
        Enemy const* own = EnemyOf(enemy);
        if (!own)
            return;
        if (enemy->GetEntry() == NPC_ONYXIAN_WHELP && ++_whelpsDown == 10)
            for (Player* hero : InRun())
                FirepitAchievements::Award(hero, FirepitAchievements::WHELP_WRANGLER);
        if (!own->boss)
            return;
        ++_bossesDown;
        EarnSparks(SPARKS_PER_BOSS);
        for (uint8 i = 0; i < std::size(BOSSES); ++i)
            if (BOSSES[i] == enemy->GetEntry())
                for (Player* hero : InRun())
                    FirepitAchievements::LadderDown(hero, i, uint8(std::size(BOSSES)));
    }

    // A major boss down: its achievement, and how it went (the Carnage clock, Onyxia's own).
    void AchieveMajor()
    {
        ++_majorsDown;
        std::vector<Player*> heroes = InRun();
        for (Player* hero : heroes)
        {
            FirepitAchievements::MajorDown(hero, _major.kind);
            if (_carnageMs >= 180000)
                FirepitAchievements::Award(hero, FirepitAchievements::TIME_TO_SPARE);
            else if (_carnageMs && _carnageMs <= 10000)
                FirepitAchievements::Award(hero, FirepitAchievements::DOWN_TO_THE_WIRE);
            if (_majorsDown >= 3)
                FirepitAchievements::Award(hero, FirepitAchievements::CROWD_GOES_WILD);
            if (_majorsDown >= SIXFOLD_MAJORS)
                FirepitAchievements::Award(hero, FirepitAchievements::SIXFOLD_CROWN);
            if (_major.kind == MAJOR_WARDEN && !_major.forgeHit)
                FirepitAchievements::Award(hero, FirepitAchievements::PERFECT_FORGE);
            if (_major.kind == MAJOR_MARROWGAR && _major.fightMs < MARROW_SWIFT_MS)
                FirepitAchievements::Award(hero, FirepitAchievements::BONESTORM_AWKWARD);
            if (_major.kind == MAJOR_HEIGAN && !_major.caught)
                FirepitAchievements::Award(hero, FirepitAchievements::ACROSS_SIX);
            if (_major.kind == MAJOR_IGNIS && _major.shatteredTwo)
                FirepitAchievements::Award(hero, FirepitAchievements::SHATTERED);
            if (_major.kind == MAJOR_IGNIS && _major.fightMs < IG_SWIFT_MS)
                FirepitAchievements::Award(hero, FirepitAchievements::STOKIN_THE_FURNACE);
            if (_major.kind != MAJOR_ONYXIA)
                continue;
            FirepitAchievements::Award(hero, FirepitAchievements::REALM_FIRST_ONYXIA);
            if (!_major.touched)
                FirepitAchievements::Award(hero, FirepitAchievements::EGG_SMASHER);
            if (!_major.breathHit)
                FirepitAchievements::Award(hero, FirepitAchievements::HOLDING_YOUR_BREATH);
            if (_groupSize == 1)
                FirepitAchievements::Award(hero, FirepitAchievements::DRAGONSLAYER);
        }
    }

    // The run over: each Hero's own feats in it, and their lifetime tallies.
    void AchieveRun()
    {
        for (Player* hero : InRun())
        {
            Record const* record = RecordOf(hero);
            if (!record)
                continue;
            if (record->resurrections >= 3)
                FirepitAchievements::Award(hero, FirepitAchievements::NOT_TODAY);
            if (record->loot >= 5)
                FirepitAchievements::Award(hero, FirepitAchievements::SPOILS_OF_WAR);
            if (record->damage >= 10000000)
                FirepitAchievements::Award(hero, FirepitAchievements::DAMAGE_DEALER);
            if (record->healing >= 5000000)
                FirepitAchievements::Award(hero, FirepitAchievements::HEALING_HANDS);
            if (record->taken >= 5000000 && !record->deaths)
                FirepitAchievements::Award(hero, FirepitAchievements::UNBREAKABLE);
            FirepitAchievements::RunFinished(hero, record->kills, _bossesDown);
        }
    }

public:
    // Break Free pressed on the boss mod's button (Marrowgar's Bone Spikes): the world's thread asks, his tick answers.
    void BreakFree(ObjectGuid hero)
    {
        std::lock_guard guard(_freeLock);
        _freeAsked.push_back(hero);
    }

    // How many Heroes the run started with (1: a solo run).
    uint32 GroupSize() const
    {
        return _groupSize;
    }

    // A major boss's damage taken: half in Trial by Fire, 20% more with its core exposed (and Brood Command's,
    // Calcified Bone's part).
    void MajorTaken(Creature* victim, uint32& damage)
    {
        if (!_major.guid || victim->GetGUID() != _major.guid)
            return;
        float factor = _major.taken * (_runMs < _major.exposedUntil ? EXPOSED_TAKEN : 1.0f);
        if (_major.kind == MAJOR_ONYXIA)
            factor *= CommandTaken();                   // Brood Command
        else if (_major.kind == MAJOR_MARROWGAR)
            factor *= std::max(0.0f, 1.0f - CALCIFIED_TAKEN * float(_major.calcified));    // Calcified Bone
        damage = uint32(float(damage) * factor);
    }

    // Brood Command: every enemy's blow at a Hero harder for each Brood Commander alive (her script's own blows are
    // raised where they are dealt).
    void Commanded(uint32& damage)
    {
        if (_onyDealing || _major.kind != MAJOR_ONYXIA || !_major.command)
            return;
        damage = uint32(float(damage) * CommandDealt());
    }

    // Lord Marrowgar's own swings: Calcified Bone and Risen Bones (his script's blows raised where they are dealt).
    void Marrowed(Creature* attacker, uint32& damage)
    {
        if (_onyDealing || !attacker || _major.kind != MAJOR_MARROWGAR || attacker->GetGUID() != _major.guid)
            return;
        damage = uint32(float(damage) * MgDealt());
    }

    // Spoil the Floor's cast done (Heigan's Plague Attendants): its puddle under its target.
    void SpoilDone(Unit* caster)
    {
        if (_major.kind == MAJOR_HEIGAN)
            HgSpoiled(caster);
    }

    // Scorched Armor: Onyxia's next two swings at the bitten Hero 50% harder (her own blows, dealt by the script,
    // aside).
    void Scorch(Creature* attacker, Player* hero, uint32& damage)
    {
        if (_onyDealing || !attacker || _major.kind != MAJOR_ONYXIA || attacker->GetGUID() != _major.guid)
            return;
        auto it = _major.scorched.find(hero->GetGUID());
        if (it == _major.scorched.end())
            return;
        if (!it->second || !hero->HasAura(SPELL_SCORCHED_ARMOR))
        {
            _major.scorched.erase(it);
            return;
        }
        damage = uint32(float(damage) * SCORCHED_MORE);
        if (!--it->second)
        {
            hero->RemoveAurasDueToSpell(SPELL_SCORCHED_ARMOR);
            _major.scorched.erase(it);
        }
    }

    // A Broodguard's Flame Cleave done (spell_titan_firepit_flame_cleave): its wedge strikes.
    void CleaveDone(Unit* caster)
    {
        if (_major.kind != MAJOR_ONYXIA)
            return;
        Major::Add* add = AddOf(caster->GetGUID());
        if (!add || !add->cleaving)
            return;
        add->cleaving = false;
        Detonate(add->cleave);
        add->cleave.markers.clear();
    }

private:

    // ---- World affixes --------------------------------------------------------------------------------------

    // The set for the wave now: each new one announced (its timer fresh), each gone said so.
    void UpdateAffixes()
    {
        std::vector<uint8> now = AffixesAt(_wave);
        if (now == _affixes)
            return;
        for (uint8 affix : now)
            if (std::find(_affixes.begin(), _affixes.end(), affix) == _affixes.end())
            {
                _affixMs[affix] = Spaced(AffixEvery(affix));
                Announce(std::string("A new affix: ") + AFFIX_NAMES[affix] + ", " + AFFIX_TEXTS[affix] + ".", true);
            }
        for (uint8 affix : _affixes)
            if (std::find(now.begin(), now.end(), affix) == now.end())
            {
                _affixMs.erase(affix);
                Announce(std::string(AFFIX_NAMES[affix]) + " fades.");
            }
        _affixes = now;
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
                SendAffixes(player);
    }

    // X,<affix name>,... : the active affixes, for the tracker.
    void SendAffixes(Player* player)
    {
        std::string text = "X";
        for (uint8 affix : _affixes)
            text += std::string(",") + AFFIX_NAMES[affix];
        SendAddon(player, text);
    }

    // An affix's period, a quarter shorter in the Depths (Falling Debris's kept).
    uint32 AffixEvery(uint8 affix) const
    {
        uint32 every = AffixBaseEvery(affix);
        return Deep() && affix != AFFIX_FALLING_DEBRIS ? uint32(float(every) * DEPTHS_AFFIX_EVERY) : every;
    }

    bool Deep() const
    {
        return _wave > DESCENT_WAVE;
    }

    // An affix's harm in the Depths: 50% more for every affix's blows but Falling Debris's (by its log spell).
    float AffixHarm(uint32 logSpell) const
    {
        if (!Deep() || logSpell < SPELL_AFFIX_FIRST || logSpell >= SPELL_AFFIX_FIRST + AFFIX_END - 1
            || logSpell == SpellOf(AFFIX_FALLING_DEBRIS))
            return 1.0f;
        return DEPTHS_AFFIX_DAMAGE;
    }

    static uint32 AffixBaseEvery(uint8 affix)
    {
        switch (affix)
        {
            case AFFIX_MOLTEN_GROUND: return MOLTEN_EVERY_MS;
            case AFFIX_INFERNO: return INFERNO_EVERY_MS;
            case AFFIX_BURNING_TRAIL: return TRAIL_EVERY_MS;
            case AFFIX_BLAZING_WINDS: return BLAZING_EVERY_MS;
            case AFFIX_ERUPTION: return SECTION_EVERY_MS;
            case AFFIX_STAMPEDE: return STAMPEDE_EVERY_MS;
            case AFFIX_FALLING_DEBRIS: return DEBRIS_EVERY_MS;
            case AFFIX_ASHEN_WINDS: return ASHEN_EVERY_MS;
            case AFFIX_RUPTURE: return SPLIT_EVERY_MS;
            case AFFIX_MARKED: return MARKED_EVERY_MS;
            case AFFIX_SOUL_TETHERS: return TETHER_EVERY_MS;
            case AFFIX_FLAME_JETS: return JETS_EVERY_MS;
            case AFFIX_SHATTERED_GROUND: return SHATTER_EVERY_MS;
            default: return 0;                          // always on (Necrotic, Fortified), not a timer
        }
    }

    // An affix's own spell: its mark, debuff or buff, its blows' name in the combat log.
    static uint32 SpellOf(uint8 affix)
    {
        return SPELL_AFFIX_FIRST + affix - 1;
    }

    // A major danger's resolution, ms from now: it may share its moment with one other (MAJOR_STACK), moved later
    // past them while as many already resolve within 3 sec of it. A danger's blasts (one under each Hero) resolve
    // at one moment: they count once.
    uint32 Spaced(uint32 ms) const
    {
        for (bool moved = true; moved;)
        {
            moved = false;
            std::vector<uint32> near;
            for (Blast const& blast : _blasts)
                if (!blast.minor && (blast.ms > ms ? blast.ms - ms : ms - blast.ms) < MAJOR_SPACING_MS
                    && std::find(near.begin(), near.end(), blast.ms) == near.end())
                    near.push_back(blast.ms);
            if (near.size() >= MAJOR_STACK)
            {
                ms = *std::max_element(near.begin(), near.end()) + MAJOR_SPACING_MS;
                moved = true;
            }
        }
        return ms;
    }

    // The Firepit's own hand: an invisible source the affixes burn the Heroes with.
    Unit* AffixSource()
    {
        if (Creature* source = instance->GetCreature(_affixSource))
            return source;
        TempSummon* source = instance->SummonCreature(NPC_ERUPTION, CENTER);
        if (!source)
            return nullptr;
        source->SetFaction(35);
        _affixSource = source->GetGUID();
        return source;
    }

    // A share of the Hero's maximum health as Fire damage, under the spell's name in the combat log.
    void Burn(Unit* attacker, Player* hero, float share, uint32 logSpell)
    {
        if (!attacker || !hero->IsAlive() || IsProtected(hero))
            return;
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        share *= AffixHarm(logSpell);
        DamageInfo damage(attacker, hero, uint32(float(hero->GetMaxHealth()) * share * Firepit::RoleDamageTaken(hero)),
            spell, SPELL_SCHOOL_MASK_FIRE, SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), SPELL_SCHOOL_MASK_FIRE,
            damage.GetAbsorb(), damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, SPELL_SCHOOL_MASK_FIRE,
            spell, false);
    }

    // Party tactics' harm: a share of the Hero's maximum health in a school, its log's spell named.
    void PartyHurt(Unit* attacker, Player* hero, float share, SpellSchoolMask school, uint32 logSpell)
    {
        if (!attacker || !hero->IsAlive() || IsProtected(hero))
            return;
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        share *= AffixHarm(logSpell);
        DamageInfo damage(attacker, hero, uint32(float(hero->GetMaxHealth()) * share * Firepit::RoleDamageTaken(hero)),
            spell, school, SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
            damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
    }

    // An enemy for a party ability: a random living one of the kind (melee: tanks and fighters; else the ranged,
    // casters and healers) fighting now; a boss when it is the only one; never a major boss.
    Creature* PartyEnemy(bool melee) const
    {
        std::vector<Creature*> kind, any;
        for (ObjectGuid const& guid : _enemies)
        {
            Creature* enemy = instance->GetCreature(guid);
            Enemy const* own = EnemyOf(enemy);
            if (!enemy || !own || !enemy->IsAlive() || !enemy->IsInCombat() || enemy->HasUnitState(UNIT_STATE_CASTING)
                || enemy->HasUnitState(UNIT_STATE_STUNNED)
                || (own->boss && MajorAt(own->wave)))
                continue;
            any.push_back(enemy);
            bool isMelee = own->look == LOOK_TANK || own->look == LOOK_MELEE || own->look == LOOK_BOSS;
            if (isMelee == melee)
                kind.push_back(enemy);
        }
        std::vector<Creature*> const& from = kind.empty() ? any : kind;
        return from.empty() ? nullptr : from[urand(0, uint32(from.size()) - 1)];
    }

    // Up to `count` living Heroes in a random order, those within `range` of `near` first (range 0: any).
    std::vector<Player*> PartyTargets(uint32 count, Unit const* near = nullptr, float range = 0.0f) const
    {
        std::vector<Player*> heroes;
        for (Player* hero : Living())
            if (!range || !near || near->GetExactDist2d(hero) <= range)
                heroes.push_back(hero);
        Acore::Containers::RandomShuffle(heroes);
        if (heroes.size() > count)
            heroes.resize(count);
        return heroes;
    }

    // Party tactics (PARTY_FROM Heroes or more): each ability on its own timer, from its wave; the bleeds and hexes
    // burn once a second.
    void PartyTactics(uint32 diff)
    {
        if (_phase != Phase::RUNNING || _groupSize < PARTY_FROM)
            return;
        uint32 const heroes = uint32(Living().size());
        float const scale = PartyScale(_wave);

        if (Due(_rendMs, diff, REND_EVERY_MS))
            if (Creature* enemy = PartyEnemy(true))
            {
                std::vector<Player*> targets = PartyTargets(1 + heroes / 4, enemy, REND_RANGE);
                if (targets.empty())
                    if (Player* victim = enemy->GetVictim() ? enemy->GetVictim()->ToPlayer() : nullptr)
                        targets.push_back(victim);
                for (Player* hero : targets)
                    if (Aura* aura = enemy->AddAura(SPELL_RENDING_WOUND, hero))
                        if (aura->GetStackAmount() > REND_STACKS)
                            aura->SetStackAmount(REND_STACKS);
            }

        if (Due(_slamMs, diff, SLAM_EVERY_MS))
            if (Creature* enemy = PartyEnemy(true))
                if (PartyTargets(heroes, enemy, SLAM_RADIUS).size() >= 2)
                {
                    Blast blast;
                    blast.source = enemy->GetGUID();
                    blast.at = enemy->GetPosition();
                    blast.radius = SLAM_RADIUS;
                    blast.share = SLAM_SHARE * scale;
                    blast.ms = SLAM_DELAY_MS;
                    blast.physical = true;
                    blast.exact = true;
                    blast.minor = true;
                    Telegraph(blast);
                    _blasts.push_back(blast);
                    Announce(enemy->GetName() + " winds up a Ground Slam: get out of it!");
                }

        if (_wave >= HEX_FROM && Due(_hexMs, diff, HEX_EVERY_MS))
            if (Creature* enemy = PartyEnemy(false))
                for (Player* hero : PartyTargets(1 + heroes / 3))
                    enemy->AddAura(SPELL_SEARING_HEX, hero);

        if (_wave >= WOUND_FROM && Due(_woundMs, diff, WOUND_EVERY_MS))
            if (Creature* enemy = PartyEnemy(true))
                if (Unit* victim = enemy->GetVictim(); victim && victim->ToPlayer())
                    enemy->AddAura(SPELL_MORTAL_WOUND, victim);

        if (_wave >= FLAME_WAVE_FROM && Due(_flameWaveMs, diff, WAVE_EVERY_MS))
            if (Creature* enemy = PartyEnemy(false))
            {
                enemy->CastSpell(enemy, SPELL_FLAME_WAVE, false);
                if (enemy->HasUnitState(UNIT_STATE_CASTING))
                    Announce(enemy->GetName() + " gathers a Flame Wave: interrupt it, or brace!");
            }

        if (_wave >= CURSE_FROM && Due(_curseMs, diff, CURSE_EVERY_MS))
            if (Creature* enemy = PartyEnemy(false))
                for (Player* hero : PartyTargets(1 + heroes / 4))
                    enemy->AddAura(SPELL_CURSE_OF_ASH, hero);

        // The bleeds and hexes: a second's burn each, from whoever laid it (the Firepit, should it be gone).
        _partySecondMs += diff;
        if (_partySecondMs < 1000)
            return;
        _partySecondMs -= 1000;
        for (Player* hero : Living())
        {
            uint8 rend = 0;
            Unit* renderer = nullptr;
            Unit* hexer = nullptr;
            bool hexed = false;
            for (auto const& [id, application] : hero->GetAppliedAuras())
            {
                Aura const* aura = application->GetBase();
                if (id == SPELL_RENDING_WOUND)
                {
                    rend = uint8(std::min<uint32>(REND_STACKS * 2, rend + aura->GetStackAmount()));
                    renderer = renderer ? renderer : aura->GetCaster();
                }
                else if (id == SPELL_SEARING_HEX)
                {
                    hexed = true;
                    hexer = hexer ? hexer : aura->GetCaster();
                }
            }
            if (rend)
                PartyHurt(renderer ? renderer : AffixSource(), hero, REND_SHARE * scale * float(rend),
                    SPELL_SCHOOL_MASK_NORMAL, SPELL_RENDING_WOUND);
            if (hexed)
                PartyHurt(hexer ? hexer : AffixSource(), hero, HEX_SHARE * scale, SPELL_SCHOOL_MASK_FIRE,
                    SPELL_SEARING_HEX);
        }
    }

public:
    // A Flame Wave's cast done (spell_titan_firepit_flame_wave): every Hero burns.
    void FlameWave(Unit* caster)
    {
        for (Player* hero : Living())
            PartyHurt(caster, hero, FLAME_WAVE_SHARE * PartyScale(_wave), SPELL_SCHOOL_MASK_FIRE, SPELL_FLAME_WAVE);
    }

private:
    void Affixes(uint32 diff)
    {
        if (_phase != Phase::RUNNING)
            return;
        for (uint8 affix : _affixes)
        {
            if (!AffixEvery(affix))
                continue;
            uint32& ms = _affixMs[affix];
            if (ms > diff)
            {
                ms -= diff;
                continue;
            }
            ms = AffixEvery(affix);
            switch (affix)
            {
                case AFFIX_MOLTEN_GROUND: MoltenGround(); break;
                case AFFIX_INFERNO: Inferno(); break;
                case AFFIX_BURNING_TRAIL: BurningTrail(); break;
                case AFFIX_BLAZING_WINDS: BlazingWinds(); break;
                case AFFIX_ERUPTION: Eruption(); break;
                case AFFIX_STAMPEDE: Stampede(); break;
                case AFFIX_FALLING_DEBRIS: FallingDebris(); break;
                case AFFIX_ASHEN_WINDS: AshenWinds(); break;
                case AFFIX_RUPTURE: Rupture(); break;
                case AFFIX_MARKED: MarkedForDestruction(); break;
                case AFFIX_SOUL_TETHERS: SoulTethers(); break;
                case AFFIX_FLAME_JETS: FlameJets(); break;
                case AFFIX_SHATTERED_GROUND: ShatteredGround(); break;
                default: break;
            }
        }
        StormsTick(diff);
        GhostsTick();
        MarksTick();
        GustTick();
        _secondMs += diff;
        if (_secondMs < 1000)
            return;
        _secondMs -= 1000;
        PoolsTick();
        HazardsTick();
        MajorSecond();
        TrailsTick();
        BlazingTick();
        TethersTick();
        RubbleTick();
        BrandsTick();
    }

    bool Active(uint8 affix) const
    {
        return std::find(_affixes.begin(), _affixes.end(), affix) != _affixes.end();
    }

    Enemy* EnemyOf(Creature* creature) const
    {
        return creature ? creature->CustomData.Get<Enemy>("titan_firepit") : nullptr;
    }

    // The living non-boss enemies on the field.
    std::vector<Creature*> Fighters() const
    {
        std::vector<Creature*> fighters;
        for (ObjectGuid const& guid : _enemies)
            if (Creature* enemy = instance->GetCreature(guid); enemy && enemy->IsAlive())
                if (Enemy* own = EnemyOf(enemy); own && !own->boss)
                    fighters.push_back(enemy);
        return fighters;
    }

    // An affix's mark (or debuff) on a unit for `ms` (0: the spell's own length).
    Aura* Debuff(Unit* unit, uint8 affix, uint32 ms)
    {
        Aura* aura = unit->AddAura(SpellOf(affix), unit);
        if (aura && ms)
        {
            aura->SetMaxDuration(int32(ms));
            aura->SetDuration(int32(ms));
        }
        return aura;
    }

    // A random spot on the floor between the revival ring (and `clear` past it) and `edge` yards inside the wall,
    // `apart` yards from every one of `taken`, or none after 60 tries.
    std::optional<Position> FreeSpot(float clear, float edge, float apart, std::vector<Position> const& taken)
    {
        for (uint32 tries = 0; tries < 60; ++tries)
        {
            float angle = frand(0.0f, 2.0f * float(M_PI)), radius = frand(ARRIVAL_RADIUS + clear, ARENA_RADIUS - edge);
            float x = CENTER.GetPositionX() + radius * std::cos(angle);
            float y = CENTER.GetPositionY() + radius * std::sin(angle);
            Position at(x, y, FloorAt(x, y));
            if (std::all_of(taken.begin(), taken.end(), [&at, apart](Position const& p)
                { return p.GetExactDist2d(&at) >= apart; }))
                return at;
        }
        return std::nullopt;
    }

    bool InPool(WorldObject const* hero) const
    {
        return std::any_of(_pools.begin(), _pools.end(), [hero](Pool const& pool)
        {
            return hero->GetExactDist2d(pool.at.GetPositionX(), pool.at.GetPositionY()) <= pool.radius;
        });
    }

    bool Marked(Player const* hero, uint8 affix) const
    {
        return std::any_of(_marks.begin(), _marks.end(), [hero, affix](Mark const& mark)
        {
            return mark.hero == hero->GetGUID() && mark.affix == affix;
        });
    }

    // A world affix's blast as it lands (Detonate): the ground it leaves, the slow, the throw, the rubble.
    void AffixLanded(Blast const& blast, Position const& at, std::vector<Player*> const& struck)
    {
        switch (blast.affix)
        {
            case AFFIX_ERUPTION:
                LayHazard(blast, at, SECTION_MS, SECTION_BURN);
                break;
            case AFFIX_FLAME_JETS:
                LayHazard(blast, at, JETS_MS, JETS_SHARE);
                break;
            case AFFIX_RUPTURE:
                for (Player* hero : struck)
                    if (hero->IsAlive())
                        hero->KnockbackFrom(hero->GetPositionX(), hero->GetPositionY(), 0.0f, SPLIT_LIFT);
                if (blast.chain)
                    RuptureSection(blast.facing + blast.chainTurn * 2.0f * float(M_PI) / 3.0f, blast.chainTurn,
                        SPLIT_STEP_MS, blast.chain - 1);
                break;
            case AFFIX_SHATTERED_GROUND:
                for (Player* hero : struck)
                    if (hero->IsAlive())
                        Debuff(hero, AFFIX_SHATTERED_GROUND, 0);
                LayPool(at, blast.radius, SHATTER_BURN, SHATTER_CRATER_MS, false, POOL_CRATER);
                break;
            case AFFIX_FALLING_DEBRIS:
                if (at.GetExactDist2d(&CENTER) > ARRIVAL_RADIUS + 2.0f)
                    if (GameObject* rubble = Lay(GO_DEBRIS_RUBBLE, Position(at.GetPositionX(), at.GetPositionY(),
                        FloorAt(at.GetPositionX(), at.GetPositionY())), frand(0.0f, 2.0f * float(M_PI)), 1.0f))
                        _rubble.emplace_back(rubble->GetGUID(), _runMs + DEBRIS_RUBBLE_MS);
                break;
            default:
                break;
        }
    }

    // Ground burning a while in a blast's own shape (Eruption's quarter, Flame Jets' streams), its decals laid anew.
    void LayHazard(Blast const& blast, Position const& at, uint32 ms, float share)
    {
        Hazard hazard;
        hazard.shape = blast;
        hazard.shape.markers.clear();
        hazard.shape.timers.clear();
        hazard.shape.at = at;
        hazard.shape.ms = std::numeric_limits<uint32>::max() / 2;   // no timers: a lasting zone
        hazard.shape.style = STYLE_CRACKED;
        Telegraph(hazard.shape);
        hazard.shape.timers.clear();
        hazard.at = at;
        hazard.until = _runMs + ms;
        hazard.share = share;
        hazard.log = blast.log;
        _hazards.push_back(std::move(hazard));
    }

    void HazardsTick()
    {
        Unit* source = _hazards.empty() ? nullptr : AffixSource();
        for (std::size_t i = 0; i < _hazards.size();)
        {
            Hazard const& hazard = _hazards[i];
            if (_runMs >= hazard.until)
            {
                DeleteAll(hazard.shape.markers);
                _hazards.erase(_hazards.begin() + i);
                continue;
            }
            for (Player* hero : Living())
                if (InShape(hazard.shape, hazard.at, hero)
                    && std::abs(hero->GetPositionZ() - hazard.at.GetPositionZ()) <= 6.0f)
                    Burn(source, hero, hazard.share, hazard.log);
            ++i;
        }
    }

    // Molten Ground: one Hero (two of 4 or more), none already marked or standing in a pool: a pool where they
    // stand as the mark ends (MarksTick).
    void MoltenGround()
    {
        std::vector<Player*> heroes;
        for (Player* hero : Living())
            if (!InPool(hero) && !Marked(hero, AFFIX_MOLTEN_GROUND))
                heroes.push_back(hero);
        Acore::Containers::RandomShuffle(heroes);
        std::size_t count = Living().size() >= 4 ? 2 : 1;
        for (std::size_t i = 0; i < heroes.size() && i < count; ++i)
        {
            Debuff(heroes[i], AFFIX_MOLTEN_GROUND, MOLTEN_MARK_MS);
            _marks.push_back({ heroes[i]->GetGUID(), AFFIX_MOLTEN_GROUND, _runMs + MOLTEN_MARK_MS });
            Announce("Molten Ground marks " + heroes[i]->GetName() + ": take the lava pool to the edge!", true);
        }
    }

    // Burning Trail: one Hero (two of 4 or more) for 8 sec, scorching the ground under them each second (TrailsTick).
    void BurningTrail()
    {
        std::vector<Player*> heroes;
        for (Player* hero : Living())
            if (!Marked(hero, AFFIX_BURNING_TRAIL))
                heroes.push_back(hero);
        Acore::Containers::RandomShuffle(heroes);
        std::size_t count = Living().size() >= 4 ? 2 : 1;
        for (std::size_t i = 0; i < heroes.size() && i < count; ++i)
        {
            Debuff(heroes[i], AFFIX_BURNING_TRAIL, TRAIL_MS);
            _marks.push_back({ heroes[i]->GetGUID(), AFFIX_BURNING_TRAIL, _runMs + TRAIL_MS });
            Announce("Burning Trail on " + heroes[i]->GetName() + ": lead the fire where no one needs to stand!",
                true);
        }
    }

    // Each update: the marks run out (Molten Ground's pool forms where its Hero stands).
    void MarksTick()
    {
        for (std::size_t i = 0; i < _marks.size();)
        {
            Mark const& mark = _marks[i];
            if (_runMs < mark.until)
            {
                ++i;
                continue;
            }
            if (mark.affix == AFFIX_MOLTEN_GROUND)
                if (Player* hero = ObjectAccessor::GetPlayer(instance, mark.hero); hero && hero->IsAlive())
                    LayPool(hero->GetPosition(), MOLTEN_RADIUS, MOLTEN_SHARE, MOLTEN_POOL_MS, false, POOL_MOLTEN);
            _marks.erase(_marks.begin() + i);
        }
    }

    // Each second: scorched ground under each Hero leaving a Burning Trail (not on a patch already there).
    void TrailsTick()
    {
        for (Mark const& mark : _marks)
        {
            if (mark.affix != AFFIX_BURNING_TRAIL)
                continue;
            Player* hero = ObjectAccessor::GetPlayer(instance, mark.hero);
            if (!hero || !hero->IsAlive())
                continue;
            Position at = hero->GetPosition();
            if (std::none_of(_pools.begin(), _pools.end(), [&at](Pool const& pool)
                { return pool.kind == POOL_TRAIL && pool.at.GetExactDist2d(&at) < TRAIL_RADIUS; }))
                LayPool(at, TRAIL_RADIUS, TRAIL_SHARE, 0, false, POOL_TRAIL);
        }
    }

    void PoolsTick()
    {
        Unit* source = _pools.empty() ? nullptr : AffixSource();
        for (std::size_t i = 0; i < _pools.size();)
        {
            Pool const& pool = _pools[i];
            if (_runMs >= pool.until)
            {
                DeleteAll(pool.markers);
                _pools.erase(_pools.begin() + i);
                continue;
            }
            uint32 log = pool.kind == POOL_MOLTEN ? SpellOf(AFFIX_MOLTEN_GROUND)
                : pool.kind == POOL_TRAIL ? SpellOf(AFFIX_BURNING_TRAIL)
                : pool.kind == POOL_CRATER ? SpellOf(AFFIX_SHATTERED_GROUND) : SPELL_ERUPTION_LOG;
            for (Player* hero : Living())
                if (hero->GetExactDist2d(pool.at.GetPositionX(), pool.at.GetPositionY()) <= pool.radius
                    && std::abs(hero->GetPositionZ() - pool.at.GetPositionZ()) <= 6.0f)
                    Burn(source, hero, pool.share, log);
            ++i;
        }
    }

    // A path across the arena from near the wall (a third of it off the middle at most), `reach` yards each side of
    // the middle.
    Storm StormPath(float reach)
    {
        float angle = frand(0.0f, 2.0f * float(M_PI));
        float offset = frand(-ARENA_RADIUS / 3.0f, ARENA_RADIUS / 3.0f);
        float across = angle + float(M_PI) / 2.0f;
        float cx = CENTER.GetPositionX() + offset * std::cos(across);
        float cy = CENTER.GetPositionY() + offset * std::sin(across);
        Storm storm;
        storm.from = Position(cx - reach * std::cos(angle), cy - reach * std::sin(angle), CENTER.GetPositionZ());
        storm.facing = angle;
        storm.length = reach * 2.0f;
        return storm;
    }

    // Inferno: a firestorm crossing the arena along its marked path (StormsTick).
    void Inferno()
    {
        Storm storm = StormPath(ARENA_RADIUS - 4.0f);
        storm.startAt = _runMs + INFERNO_WARN_MS;
        storm.affix = AFFIX_INFERNO;
        storm.halfWidth = INFERNO_RADIUS;
        storm.depth = INFERNO_RADIUS;
        storm.speed = INFERNO_SPEED;
        storm.share = INFERNO_SHARE;
        storm.knock = INFERNO_KNOCK;
        ZoneLine(storm.markers, storm.from, storm.facing, storm.length, INFERNO_RADIUS, DECAL_DANGER, STYLE_SWIRL);
        _storms.push_back(storm);
        Announce("Inferno: a firestorm gathers at the wall, keep clear of its path!", true);
    }

    // Stampede: one of the four gates rattles; its war beast charges straight across 5 sec later.
    void Stampede()
    {
        float gate = float(urand(0, 3)) * float(M_PI) / 2.0f;
        float reach = ARENA_RADIUS - 2.0f;
        Storm storm;
        storm.from = Position(CENTER.GetPositionX() + reach * std::cos(gate),
            CENTER.GetPositionY() + reach * std::sin(gate), CENTER.GetPositionZ());
        storm.facing = Position::NormalizeOrientation(gate + float(M_PI));
        storm.length = reach * 2.0f;
        storm.startAt = _runMs + STAMPEDE_WARN_MS;
        storm.affix = AFFIX_STAMPEDE;
        storm.halfWidth = STAMPEDE_HALF_WIDTH;
        storm.depth = 3.0f;
        storm.speed = STAMPEDE_SPEED;
        storm.share = STAMPEDE_SHARE;
        storm.knock = STAMPEDE_KNOCK;
        storm.physical = true;
        ZoneLine(storm.markers, storm.from, storm.facing, storm.length, STAMPEDE_HALF_WIDTH, DECAL_DANGER,
            STYLE_HAZARD);
        Position at(storm.from.GetPositionX(), storm.from.GetPositionY(),
            FloorAt(storm.from.GetPositionX(), storm.from.GetPositionY()), storm.facing);
        if (TempSummon* beast = instance->SummonCreature(NPC_WAR_BEAST, at))
        {
            beast->SetFaction(35);
            beast->SetReactState(REACT_PASSIVE);
            beast->SetUnitFlag(UNIT_FLAG_NON_ATTACKABLE | UNIT_FLAG_NOT_SELECTABLE);
            beast->HandleEmoteCommand(EMOTE_ONESHOT_ROAR);
            storm.beast = beast->GetGUID();
        }
        _storms.push_back(storm);
        Announce("Stampede: a gate rattles, a war beast will charge down the marked lane!", true);
    }

    // Each update: the firestorms and war beasts on their way, each Hero in their path struck once (and knocked
    // aside, away from the path).
    void StormsTick(uint32 diff)
    {
        for (std::size_t i = 0; i < _storms.size();)
        {
            Storm& storm = _storms[i];
            if (_runMs < storm.startAt)
            {
                ++i;
                continue;
            }
            float c = std::cos(storm.facing), s = std::sin(storm.facing);
            float along = float(_runMs - storm.startAt) / 1000.0f * storm.speed;
            Creature* beast = storm.beast ? instance->GetCreature(storm.beast) : nullptr;
            if (beast && !storm.running)
            {
                storm.running = true;
                float ex = storm.from.GetPositionX() + storm.length * c;
                float ey = storm.from.GetPositionY() + storm.length * s;
                beast->SetSpeedRate(MOVE_RUN, storm.speed / 7.0f);
                beast->GetMotionMaster()->MovePoint(0, ex, ey, FloorAt(ex, ey));
            }
            if (along > storm.length)
            {
                DeleteAll(storm.markers);
                if (beast)
                    beast->DespawnOrUnsummon();
                _storms.erase(_storms.begin() + i);
                continue;
            }
            float x = storm.from.GetPositionX() + along * c, y = storm.from.GetPositionY() + along * s;
            Position at(x, y, FloorAt(x, y));
            storm.lookMs += diff;
            if (!beast && storm.lookMs >= 300 && at.GetExactDist2d(&CENTER) <= ARENA_RADIUS)
            {
                storm.lookMs = 0;
                Look(at, SPELL_EXPLOSION_SMALL);
            }
            float back = std::max(0.0f, storm.last) - storm.depth, ahead = along + storm.depth;
            storm.last = along;
            Unit* source = AffixSource();
            for (Player* hero : Living())
            {
                float dx = hero->GetPositionX() - storm.from.GetPositionX();
                float dy = hero->GetPositionY() - storm.from.GetPositionY();
                float onPath = dx * c + dy * s, side = -dx * s + dy * c;
                if (onPath < back || onPath > ahead || std::fabs(side) > storm.halfWidth
                    || std::abs(hero->GetPositionZ() - at.GetPositionZ()) > 6.0f
                    || !storm.struck.insert(hero->GetGUID()).second)
                    continue;
                PartyHurt(source, hero, storm.share, storm.physical ? SPELL_SCHOOL_MASK_NORMAL
                    : SPELL_SCHOOL_MASK_FIRE, SpellOf(storm.affix));
                if (hero->IsAlive() && !IsProtected(hero))
                {
                    float away = storm.facing + (side >= 0.0f ? float(M_PI) : -float(M_PI)) / 2.0f;
                    hero->KnockbackFrom(hero->GetPositionX() - 2.0f * std::cos(away),
                        hero->GetPositionY() - 2.0f * std::sin(away), storm.knock, KNOCK_UP);
                }
            }
            ++i;
        }
    }

    // Vengeful: a kill's ghost, rising at the arena's edge on the side away from its killer (somewhere along the
    // far half, at random) and hunting them; untargetable, it cannot be struck, slowed or stunned, only outrun. None
    // while 5 are out, up to wave 105.
    void Vengeful(Player* prey)
    {
        if (_wave <= DESCENT_WAVE && _ghosts.size() >= VENGEFUL_MOST)
            return;
        float away = CENTER.GetAbsoluteAngle(prey) + float(M_PI) + frand(-float(M_PI) / 2.0f, float(M_PI) / 2.0f);
        float reach = ARENA_RADIUS - VENGEFUL_EDGE;
        Position at(CENTER.GetPositionX() + reach * std::cos(away), CENTER.GetPositionY() + reach * std::sin(away),
            CENTER.GetPositionZ());
        at.m_positionZ = instance->GetHeight(prey->GetPhaseMask(), at.GetPositionX(), at.GetPositionY(),
            CENTER.GetPositionZ() + 10.0f);
        if (at.GetPositionZ() <= INVALID_HEIGHT)
            at.m_positionZ = CENTER.GetPositionZ();
        at.SetOrientation(at.GetAbsoluteAngle(prey));
        TempSummon* ghost = instance->SummonCreature(NPC_VENGEFUL_GHOST, at);
        if (!ghost)
            return;
        ghost->SetFaction(ENEMY_FACTION);
        ghost->SetReactState(REACT_PASSIVE);
        ghost->SetUnitFlag(UNIT_FLAG_NOT_SELECTABLE | UNIT_FLAG_NON_ATTACKABLE);
        ghost->SetImmuneToAll(true);
        ghost->SetWalk(false);
        ghost->SetSpeedRate(MOVE_RUN, VENGEFUL_SPEED);
        ghost->GetMotionMaster()->MoveFollow(prey, 0.0f, 0.0f);
        Debuff(prey, AFFIX_VENGEFUL, VENGEFUL_MS);
        _ghosts.push_back({ ghost->GetGUID(), prey->GetGUID(), _runMs + VENGEFUL_MS });
    }

    // Each update: a ghost reaching its Hero strikes and is gone; its 15 sec over, it fades. The Hero's mark stays
    // while another ghost still hunts them.
    void GhostsTick()
    {
        for (std::size_t i = 0; i < _ghosts.size();)
        {
            Ghost const& g = _ghosts[i];
            Creature* ghost = instance->GetCreature(g.ghost);
            Player* prey = ObjectAccessor::GetPlayer(instance, g.target);
            bool gone = !ghost || !ghost->IsAlive() || !prey || !prey->IsAlive() || _runMs >= g.until;
            if (!gone && ghost->GetExactDist2d(prey) <= VENGEFUL_REACH)
            {
                PartyHurt(ghost, prey, VENGEFUL_SHARE, SPELL_SCHOOL_MASK_SHADOW, SpellOf(AFFIX_VENGEFUL));
                gone = true;
            }
            else if (!gone && ghost->GetMotionMaster()->GetCurrentMovementGeneratorType() != FOLLOW_MOTION_TYPE)
                ghost->GetMotionMaster()->MoveFollow(prey, 0.0f, 0.0f);
            if (gone)
            {
                ObjectGuid const target = g.target;
                std::size_t const hunting = std::count_if(_ghosts.begin(), _ghosts.end(),
                    [target](Ghost const& other) { return other.target == target; });
                if (prey && hunting <= 1)
                    prey->RemoveAurasDueToSpell(SpellOf(AFFIX_VENGEFUL));
                if (ghost)
                    ghost->DespawnOrUnsummon(Milliseconds(ghost->IsAlive() ? 0 : CORPSE_MS));
                _ghosts.erase(_ghosts.begin() + i);
                continue;
            }
            ++i;
        }
    }

    void DismissGhosts()
    {
        for (Ghost const& g : _ghosts)
        {
            if (Creature* ghost = instance->GetCreature(g.ghost))
                ghost->DespawnOrUnsummon();
            if (Player* prey = ObjectAccessor::GetPlayer(instance, g.target))
                prey->RemoveAurasDueToSpell(SpellOf(AFFIX_VENGEFUL));
        }
        _ghosts.clear();
    }

    // The wave cleared: its ghosts go, its Burning Trails' ground goes out.
    void WaveAffixesEnd()
    {
        for (auto it = _pools.begin(); it != _pools.end();)
        {
            if (it->kind != POOL_TRAIL)
            {
                ++it;
                continue;
            }
            DeleteAll(it->markers);
            it = _pools.erase(it);
        }
        if (!_ghosts.empty())
            DismissGhosts();
    }

    // Blazing Winds: 3 sec warned, then 8 sec of burning on every Hero (BlazingTick).
    void BlazingWinds()
    {
        _blazingAt = _runMs + BLAZING_WARN_MS;
        _blazingTicks = BLAZING_MS / 1000;
        Announce("Blazing Winds rise: in 3 sec everyone burns for 8 sec, heal up!", true);
    }

    void BlazingTick()
    {
        if (!_blazingTicks || _runMs < _blazingAt)
            return;
        bool first = _blazingTicks == BLAZING_MS / 1000;
        Unit* source = AffixSource();
        for (Player* hero : Living())
        {
            if (first)
                Debuff(hero, AFFIX_BLAZING_WINDS, BLAZING_MS);
            Burn(source, hero, BLAZING_SHARE, SpellOf(AFFIX_BLAZING_WINDS));
        }
        --_blazingTicks;
    }

    // Eruption: a quarter of the ring (from any side), warned, then burning 15 sec (AffixLanded).
    void Eruption()
    {
        Blast blast;
        blast.at = CENTER;
        blast.radius = ARENA_RADIUS;
        blast.shape = SHAPE_SECTOR;
        blast.facing = frand(0.0f, 2.0f * float(M_PI));
        blast.halfArc = float(M_PI) / 4.0f;
        blast.share = SECTION_SHARE;
        blast.ms = Spaced(SECTION_WARN_MS);
        blast.affix = AFFIX_ERUPTION;
        blast.log = SpellOf(AFFIX_ERUPTION);
        blast.exact = true;
        Telegraph(blast);
        _blasts.push_back(blast);
        Announce("Eruption: a quarter of the ring is closing off, get out of it!", true);
    }

    // Falling Debris: a circle under every Hero and one more apart; rubble where each lands (AffixLanded).
    void FallingDebris()
    {
        std::vector<Position> spots;
        for (Player* hero : Living())
            spots.push_back(hero->GetPosition());
        std::size_t under = spots.size();
        while (spots.size() < under + DEBRIS_EXTRA)
        {
            std::optional<Position> at = FreeSpot(DEBRIS_RADIUS, 5.0f, DEBRIS_APART, spots);
            if (!at)
                break;
            spots.push_back(*at);
        }
        uint32 ms = Spaced(DEBRIS_WARN_MS);
        for (Position const& at : spots)
        {
            Blast blast = Circle(at, DEBRIS_RADIUS, DEBRIS_SHARE);
            blast.ms = ms;
            blast.affix = AFFIX_FALLING_DEBRIS;
            blast.log = SpellOf(AFFIX_FALLING_DEBRIS);
            blast.exact = true;
            Telegraph(blast);
            _blasts.push_back(blast);
        }
        Announce("Falling Debris: burning wreckage is coming down, get out of the circles!", true);
    }

    void RubbleTick()
    {
        for (auto it = _rubble.begin(); it != _rubble.end();)
        {
            if (_runMs < it->second)
            {
                ++it;
                continue;
            }
            if (GameObject* rubble = instance->GetGameObject(it->first))
                rubble->Delete();
            it = _rubble.erase(it);
        }
    }

    // Ashen Winds: three ember lanes across the arena for 5 sec, then the gust burns down them for 6 sec
    // (GustTick).
    void AshenWinds()
    {
        _gustFacing = frand(0.0f, 2.0f * float(M_PI));
        _gustAt = _runMs + ASHEN_WARN_MS;
        _gustUntil = _gustAt + ASHEN_MS;
        _gustNextMs = _gustAt;
        float c = std::cos(_gustFacing), s = std::sin(_gustFacing);
        for (float offset : { -ARENA_RADIUS / 2.5f, 0.0f, ARENA_RADIUS / 2.5f })
        {
            float x = CENTER.GetPositionX() - ARENA_RADIUS * c - offset * s;
            float y = CENTER.GetPositionY() - ARENA_RADIUS * s + offset * c;
            Blast embers = Circle(Position(x, y, CENTER.GetPositionZ()), ASHEN_HALF_WIDTH, 0.0f);
            embers.shape = SHAPE_LINE;
            embers.facing = _gustFacing;
            embers.length = ARENA_RADIUS * 2.0f;
            embers.harmless = true;
            embers.colour = DECAL_ARCANE;
            embers.style = STYLE_SWIRL;
            embers.ms = ASHEN_WARN_MS + ASHEN_MS;
            embers.minor = true;
            Telegraph(embers);
            _blasts.push_back(embers);
        }
        Announce("Ashen Winds: a gust burns down the ember lanes in 5 sec. Get out of them!", true);
    }

    // Each update while it blows: once a second, ASHEN_SHARE on every Hero in a lane (no push).
    void GustTick()
    {
        if (!_gustUntil || _runMs < _gustNextMs)
            return;
        if (_runMs >= _gustUntil)
        {
            _gustUntil = 0;
            return;
        }
        _gustNextMs += 1000;
        float c = std::cos(_gustFacing), s = std::sin(_gustFacing);
        Unit* source = AffixSource();
        for (Player* hero : Living())
        {
            float dx = hero->GetPositionX() - CENTER.GetPositionX(), dy = hero->GetPositionY() - CENTER.GetPositionY();
            float side = -dx * s + dy * c;              // across the gust: the lanes at 0 and +-ARENA_RADIUS / 2.5
            bool inLane = false;
            for (float offset : { -ARENA_RADIUS / 2.5f, 0.0f, ARENA_RADIUS / 2.5f })
                inLane = inLane || std::fabs(side - offset) <= ASHEN_HALF_WIDTH;
            if (!inLane || IsProtected(hero) || std::fabs(hero->GetPositionZ() - CENTER.GetPositionZ()) > 6.0f)
                continue;
            PartyHurt(source, hero, ASHEN_SHARE, SPELL_SCHOOL_MASK_FIRE, SpellOf(AFFIX_ASHEN_WINDS));
        }
    }

    // Rupture: the ring cut in thirds, each erupting in turn (one way round), 3 sec apart. Only the next section to
    // go off is marked, its warning laid as the one before it erupts (AffixLanded), so the rest of the floor stays
    // readable.
    void Rupture()
    {
        float turn = urand(0, 1) ? 1.0f : -1.0f;
        RuptureSection(frand(0.0f, 2.0f * float(M_PI)), turn, Spaced(SPLIT_FIRST_MS), 2);
        Announce("Rupture: the floor cracks in three and erupts in turn, step into the part that has gone off!", true);
    }

    void RuptureSection(float facing, float turn, uint32 ms, uint8 chain)
    {
        Blast blast;
        blast.at = CENTER;
        blast.radius = ARENA_RADIUS;
        blast.shape = SHAPE_SECTOR;
        blast.facing = Position::NormalizeOrientation(facing);
        blast.halfArc = float(M_PI) / 3.0f;
        blast.share = SPLIT_SHARE;
        blast.ms = ms;
        blast.affix = AFFIX_RUPTURE;
        blast.log = SpellOf(AFFIX_RUPTURE);
        blast.exact = true;
        blast.chain = chain;
        blast.chainTurn = turn;
        Telegraph(blast);
        _blasts.push_back(blast);
    }

    // Marked for Destruction: a large circle under one Hero; its blast shared among everyone in it (Detonate's soak).
    void MarkedForDestruction()
    {
        std::vector<Player*> heroes = Living();
        if (heroes.empty())
            return;
        Player* hero = heroes[urand(0, uint32(heroes.size()) - 1)];
        Blast blast = Circle(hero->GetPosition(), MARKED_RADIUS, 0.0f);
        blast.soak = heroes.size() == 1 ? MARKED_SOLO : MARKED_SHARE;
        blast.soakName = "Marked for Destruction";
        blast.colour = DECAL_SAFE;
        blast.ms = Spaced(MARKED_WARN_MS);
        blast.affix = AFFIX_MARKED;
        blast.log = SpellOf(AFFIX_MARKED);
        Telegraph(blast);
        _blasts.push_back(blast);
        Debuff(hero, AFFIX_MARKED, MARKED_WARN_MS);
        Announce(heroes.size() == 1 ? "Marked for Destruction: stand in the circle and take it, brace!"
            : "Marked for Destruction under " + hero->GetName() + ": stand in the circle together to share it!", true);
    }

    // Soul Tethers (two Heroes or more): one pair (two among 4 or more) for 8 sec (TethersTick).
    void SoulTethers()
    {
        std::vector<Player*> heroes = Living();
        if (heroes.size() < 2)
            return;
        Acore::Containers::RandomShuffle(heroes);
        std::size_t pairs = heroes.size() >= 4 ? 2 : 1;
        for (std::size_t i = 0; i < pairs; ++i)
        {
            Player* a = heroes[i * 2];
            Player* b = heroes[i * 2 + 1];
            Debuff(a, AFFIX_SOUL_TETHERS, TETHER_MS);
            Debuff(b, AFFIX_SOUL_TETHERS, TETHER_MS);
            _tethers.push_back({ a->GetGUID(), b->GetGUID(), _runMs + TETHER_MS });
            Announce("Soul Tethers bind " + a->GetName() + " and " + b->GetName() + ": stay within 10 yards!", true);
        }
    }

    void TethersTick()
    {
        Unit* source = _tethers.empty() ? nullptr : AffixSource();
        for (std::size_t i = 0; i < _tethers.size();)
        {
            Tether const& tether = _tethers[i];
            Player* a = ObjectAccessor::GetPlayer(instance, tether.a);
            Player* b = ObjectAccessor::GetPlayer(instance, tether.b);
            if (!a || !b || !a->IsAlive() || !b->IsAlive() || _runMs >= tether.until)
            {
                for (Player* hero : { a, b })
                    if (hero)
                        hero->RemoveAurasDueToSpell(SpellOf(AFFIX_SOUL_TETHERS));
                _tethers.erase(_tethers.begin() + i);
                continue;
            }
            if (a->GetExactDist2d(b) > TETHER_APART)
                for (Player* hero : { a, b })
                    PartyHurt(source, hero, TETHER_SHARE, SPELL_SCHOOL_MASK_SHADOW, SpellOf(AFFIX_SOUL_TETHERS));
            ++i;
        }
    }

    // Flame Jets: three of the eight vents (four among 4 or more), never the last ones again, a stream each to the
    // revival ring; it ignites, then burns 6 sec (AffixLanded).
    void FlameJets()
    {
        std::vector<uint8> vents;
        for (uint8 vent = 0; vent < JETS_VENTS; ++vent)
            if (std::find(_lastVents.begin(), _lastVents.end(), vent) == _lastVents.end())
                vents.push_back(vent);
        Acore::Containers::RandomShuffle(vents);
        vents.resize(std::min<std::size_t>(vents.size(), Living().size() >= 4 ? 4 : 3));
        _lastVents = vents;
        uint32 ms = Spaced(JETS_WARN_MS);
        float wall = ARENA_RADIUS - 1.0f;
        for (uint8 vent : vents)
        {
            float angle = (float(vent) + 0.5f) * 2.0f * float(M_PI) / float(JETS_VENTS);
            Position from(CENTER.GetPositionX() + wall * std::cos(angle),
                CENTER.GetPositionY() + wall * std::sin(angle), CENTER.GetPositionZ());
            Blast blast = Circle(from, JETS_HALF_WIDTH, JETS_SHARE);
            blast.shape = SHAPE_LINE;
            blast.facing = Position::NormalizeOrientation(angle + float(M_PI));
            blast.length = wall - ARRIVAL_RADIUS;
            blast.ms = ms;
            blast.affix = AFFIX_FLAME_JETS;
            blast.log = SpellOf(AFFIX_FLAME_JETS);
            blast.exact = true;
            Telegraph(blast);
            _blasts.push_back(blast);
        }
        Announce("Flame Jets: vents glow on the wall, stay out of their streams!");
    }

    // Shattered Ground: a large circle (under a Hero, when one stands where a crater may lie) cracks, then collapses
    // into a burning crater (AffixLanded).
    void ShatteredGround()
    {
        std::vector<Player*> heroes = Living();
        Acore::Containers::RandomShuffle(heroes);
        std::optional<Position> at;
        for (Player* hero : heroes)
        {
            float out = hero->GetExactDist2d(&CENTER);
            if (out > ARRIVAL_RADIUS + SHATTER_RADIUS && out < ARENA_RADIUS - SHATTER_RADIUS / 2.0f)
            {
                at = hero->GetPosition();
                break;
            }
        }
        if (!at)
            at = FreeSpot(SHATTER_RADIUS, SHATTER_RADIUS, 0.0f, {});
        if (!at)
            return;
        Blast blast = Circle(*at, SHATTER_RADIUS, SHATTER_SHARE);
        blast.physical = true;
        blast.ms = Spaced(SHATTER_WARN_MS);
        blast.affix = AFFIX_SHATTERED_GROUND;
        blast.log = SpellOf(AFFIX_SHATTERED_GROUND);
        blast.style = STYLE_CRACKED;
        blast.exact = true;
        Telegraph(blast);
        _blasts.push_back(blast);
        Announce("Shattered Ground: the floor cracks and is about to collapse, get off it!", true);
    }

    // ---- The Forgewarden's Searing Brand (a world affix once, his alone now) ---------------------------------

    // A Brand on the Hero (none already there): 12 sec, burning harder each second.
    void BrandHero(Player* hero, bool spread)
    {
        if (std::any_of(_brands.begin(), _brands.end(), [hero](Brand const& b) { return b.hero == hero->GetGUID(); }))
            return;
        Brand brand;
        brand.hero = hero->GetGUID();
        brand.at = hero->GetPosition();
        brand.left = BRAND_MS;
        _brands.push_back(brand);
        if (Aura* aura = hero->AddAura(SPELL_SEARING_BRAND, hero))
        {
            aura->SetMaxDuration(int32(BRAND_MS));
            aura->SetDuration(int32(BRAND_MS));
        }
        Announce("Searing Brand " + std::string(spread ? "spreads to " : "on ") + hero->GetName()
            + ": get 8 yards away from everyone for 3 sec!", true);
        ChatHandler(hero->GetSession()).SendSysMessage(Living().size() > 1
            ? "|cffff7f27Searing Brand:|r stay 8 yards from every other Hero for 3 sec to put it out. It spreads "
              "to anyone near you and burns harder every second."
            : "|cffff7f27Searing Brand:|r move 8 yards from where it struck and stay away 3 sec to put it out. It "
              "burns harder every second.");
    }

    // Each second: a Brand burns (3%, 1% more each second, 8% at most) and spreads to every Hero within 8 yd; 3 sec
    // 8 yd from every other Hero (solo: from where it struck) puts it out.
    void BrandsTick()
    {
        Unit* source = _brands.empty() ? nullptr : AffixSource();
        std::vector<Player*> living = Living();
        std::vector<Player*> spreads;
        for (std::size_t i = 0; i < _brands.size();)
        {
            Brand& brand = _brands[i];
            Player* hero = ObjectAccessor::GetPlayer(instance, brand.hero);
            bool done = !hero || !hero->IsAlive();
            if (!done)
            {
                bool apart = true;
                if (living.size() > 1)
                {
                    for (Player* other : living)
                        if (other != hero && hero->GetExactDist2d(other) < BRAND_APART)
                        {
                            apart = false;
                            spreads.push_back(other);
                        }
                }
                else
                    apart = hero->GetExactDist2d(brand.at.GetPositionX(), brand.at.GetPositionY()) >= BRAND_APART;
                brand.apartMs = apart ? brand.apartMs + 1000 : 0;
                if (brand.apartMs >= BRAND_CLEAR_MS)
                {
                    done = true;
                    ChatHandler(hero->GetSession()).SendSysMessage("|cffff7f27Searing Brand|r put out.");
                }
                else
                {
                    Burn(source, hero, std::min(BRAND_MOST, BRAND_SHARE + BRAND_RAMP * float(brand.burned)),
                        SPELL_SEARING_BRAND);
                    ++brand.burned;
                    brand.left = brand.left > 1000 ? brand.left - 1000 : 0;
                    done = !brand.left;
                }
            }
            if (done)
            {
                if (hero)
                    hero->RemoveAurasDueToSpell(SPELL_SEARING_BRAND);
                _brands.erase(_brands.begin() + i);
                continue;
            }
            ++i;
        }
        for (Player* hero : spreads)
            BrandHero(hero, true);
    }

public:
    // Necrotic: an enemy's melee hit on a Hero (a boss's too), a stack at most every 1.5 sec, 7 sec renewed.
    void Necrotic(Player* hero)
    {
        if (_phase != Phase::RUNNING || !Active(AFFIX_NECROTIC) || IsProtected(hero))
            return;
        uint32& next = _necroticAt[hero->GetGUID()];
        if (_runMs < next)
            return;
        next = _runMs + (Deep() ? DEPTHS_NECROTIC_GATE_MS : NECROTIC_GATE_MS);
        Aura* aura = hero->GetAura(SpellOf(AFFIX_NECROTIC));
        uint8 most = Deep() ? DEPTHS_NECROTIC_MOST : NECROTIC_MOST;
        uint8 stacks = aura ? uint8(std::min<uint32>(most, aura->GetStackAmount() + 1u)) : 1;
        if (!aura)
            aura = Debuff(hero, AFFIX_NECROTIC, NECROTIC_MS);
        if (!aura)
            return;
        aura->SetStackAmount(stacks);
        aura->SetMaxDuration(int32(NECROTIC_MS));
        aura->SetDuration(int32(NECROTIC_MS));
    }

    // Healing on a Hero with Necrotic: 2% less a stack.
    static void NecroticHeal(Unit* target, uint32& heal)
    {
        if (Aura* aura = target->GetAura(SpellOf(AFFIX_NECROTIC)))
            heal = uint32(float(heal) * std::max(0.0f, 1.0f - NECROTIC_CUT * float(aura->GetStackAmount())));
    }

private:
    void ClearAffixes()
    {
        for (Pool const& pool : _pools)
            DeleteAll(pool.markers);
        for (Hazard const& hazard : _hazards)
            DeleteAll(hazard.shape.markers);
        for (Storm const& storm : _storms)
        {
            DeleteAll(storm.markers);
            if (Creature* beast = storm.beast ? instance->GetCreature(storm.beast) : nullptr)
                beast->DespawnOrUnsummon();
        }
        for (auto const& [guid, until] : _rubble)
            if (GameObject* rubble = instance->GetGameObject(guid))
                rubble->Delete();
        for (Mark const& mark : _marks)
            if (Player* hero = ObjectAccessor::GetPlayer(instance, mark.hero))
                hero->RemoveAurasDueToSpell(SpellOf(mark.affix));
        for (Brand const& brand : _brands)
            if (Player* hero = ObjectAccessor::GetPlayer(instance, brand.hero))
                hero->RemoveAurasDueToSpell(SPELL_SEARING_BRAND);
        for (Tether const& tether : _tethers)
            for (ObjectGuid const& guid : { tether.a, tether.b })
                if (Player* hero = ObjectAccessor::GetPlayer(instance, guid))
                    hero->RemoveAurasDueToSpell(SpellOf(AFFIX_SOUL_TETHERS));
        DismissGhosts();
        _pools.clear();
        _hazards.clear();
        _storms.clear();
        _rubble.clear();
        _marks.clear();
        _tethers.clear();
        _brands.clear();
        _necroticAt.clear();
        _lastVents.clear();
        _blazingTicks = 0;
        _gustUntil = 0;
        _affixes.clear();
        _affixMs.clear();
        if (Creature* source = instance->GetCreature(_affixSource))
            source->DespawnOrUnsummon();
    }

    void ClearMechanics()
    {
        ClearAffixes();
        EndMajor(instance->GetCreature(_major.guid));
        _fx.clear();
        _carnageMs = 0;
        for (Blast const& blast : _blasts)
        {
            if (GameObject* marker = instance->GetGameObject(blast.marker))
                marker->Delete();
            for (ObjectGuid const& guid : blast.markers)
                if (GameObject* marker = instance->GetGameObject(guid))
                    marker->Delete();
            if (Creature* boss = instance->GetCreature(blast.source))
                boss->SetControlled(false, UNIT_STATE_ROOT);
        }
        _blasts.clear();
        _volleyStruck.clear();
        _bosses.clear();
        _controlUntil.clear();
    }

    // At the nearest living Hero.
    // The run's tank: its first living Hero in the tank role, else none.
    Player* Tank()
    {
        for (Player* player : Living())
            if (Wildcard::GetRole(player) == Wildcard::ROLE_TANK)
                return player;
        return nullptr;
    }

    // Tank priority: the tank's threat on the enemy raised to the greatest of its own, 500, or 150% of the highest
    // anyone else has (a 50% lead), as it engages, each wave and every second after (Run): while a tank lives, the
    // enemies stay on them; a taunt still pulls one away for its duration.
    void Prioritize(Creature* enemy, Player* tank)
    {
        float highest = 0.0f;
        for (ThreatReference const* ref : enemy->GetThreatMgr().GetUnsortedThreatList())
            if (ref->GetVictim() != tank)
                highest = std::max(highest, ref->GetThreat());
        float now = enemy->GetThreatMgr().GetThreat(tank);
        float wanted = std::max({ now, TANK_THREAT, highest * TANK_LEAD });
        if (wanted > now)
            enemy->GetThreatMgr().AddThreat(tank, wanted - now, nullptr, true, true);
    }

    // An enemy into the fight: at the tank (Prioritize), else the nearest Hero.
    void Engage(Creature* enemy)
    {
        if (!enemy->AI())
            return;
        Player* target = Tank();
        if (!target)
            for (Player* player : Living())
                if (!target || enemy->GetExactDist(player) < enemy->GetExactDist(target))
                    target = player;
        if (!target)
            return;
        enemy->SetInCombatWithZone();
        if (Wildcard::GetRole(target) == Wildcard::ROLE_TANK)
            Prioritize(enemy, target);
        enemy->AI()->AttackStart(target);
    }

    void Run(uint32 diff)
    {
        _runMs += diff;
        for (Spawn& spawn : _queue)
            spawn.dueMs = spawn.dueMs > diff ? spawn.dueMs - diff : 0;
        while (!_queue.empty() && !_queue.front().dueMs)
        {
            SpawnOne(_queue.front());
            _queue.erase(_queue.begin());
        }
        for (std::size_t i = 0; i < _queue.size();)
        {
            if (!_queue[i].dueMs)
            {
                SpawnOne(_queue[i]);
                _queue.erase(_queue.begin() + i);
            }
            else
                ++i;
        }

        Mechanics(diff);
        MajorTick(diff);
        Affixes(diff);
        PartyTactics(diff);
        CheckLoot();

        _waveMs = _waveMs > diff ? _waveMs - diff : 0;
        _tickMs += diff;
        if (_tickMs < TICK_MS && _waveMs)
            return;
        _tickMs = 0;

        // The fallen go (no loot, no corpses piling up); the rest keep at it, inside the ring.
        std::vector<ObjectGuid> alive;
        Player* tank = Tank();
        for (ObjectGuid const& guid : _enemies)
        {
            Creature* enemy = instance->GetCreature(guid);
            if (!enemy)
                continue;
            if (!enemy->IsAlive())
            {
                if (Enemy const* fallen = EnemyOf(enemy); fallen && fallen->hundred)
                    HundredFell();
                AchieveFallen(enemy);
                enemy->DespawnOrUnsummon(Milliseconds(CORPSE_MS));
                continue;
            }
            if ((_major.airborne || _major.scripted) && guid == _major.guid)
            {
                alive.push_back(guid);                  // Onyxia in the air, Marrowgar storming: theirs to move
                continue;
            }
            if (enemy->GetExactDist2d(CENTER.GetPositionX(), CENTER.GetPositionY()) > ARENA_RADIUS
                || enemy->GetPositionZ() > CENTER.GetPositionZ() + ARENA_HEIGHT)
            {
                float angle = enemy->GetAngle(CENTER.GetPositionX(), CENTER.GetPositionY()) + float(M_PI);
                float x = CENTER.GetPositionX() + SPAWN_RADIUS_MIN * std::cos(angle);
                float y = CENTER.GetPositionY() + SPAWN_RADIUS_MIN * std::sin(angle);
                enemy->NearTeleportTo(x, y, FloorAt(x, y), angle + float(M_PI));
            }
            Enemy const* own = EnemyOf(enemy);
            // Tank priority kept up every second, not only as an enemy engages: one hit of a damage dealer's outdid
            // the TANK_THREAT given then and pulled the enemy off. Not over another's taunt.
            if (tank && enemy->IsInCombat() && !enemy->HasAuraType(SPELL_AURA_MOD_TAUNT))
                Prioritize(enemy, tank);
            if ((!own || !own->scripted) && (!enemy->GetVictim() || !enemy->GetVictim()->IsAlive()))
                Engage(enemy);
            alive.push_back(guid);
        }
        _enemies = std::move(alive);

        // Reinforcements: one enters 2 sec after room opens.
        if (!_reinforcements.empty() && _enemies.size() < MostAlive())
        {
            _reinforceMs = _reinforceMs > TICK_MS ? _reinforceMs - TICK_MS : 0;
            if (!_reinforceMs)
            {
                Spawn next = _reinforcements.front();
                _reinforcements.erase(_reinforcements.begin());
                SpawnOne(next);
                _reinforceMs = _hundred ? HUNDRED_REINFORCE_MS : REINFORCE_MS;
            }
        }
        else
            _reinforceMs = _hundred ? HUNDRED_REINFORCE_MS : REINFORCE_MS;

        // Pressure: the cap full 30 sec running, 5% more damage a stack (4 at most); 10 sec under it clears it.
        uint8 pressure = _pressure;
        if (_enemies.size() >= MostAlive() && !_hundred)
        {
            _reliefMs = 0;
            _fullMs += TICK_MS;
            if (_fullMs >= PRESSURE_EVERY_MS)
            {
                _fullMs = 0;
                if (_pressure < PRESSURE_MOST)
                    ++_pressure;
            }
        }
        else
        {
            _fullMs = 0;
            _reliefMs += TICK_MS;
            if (_reliefMs >= PRESSURE_RELIEF_MS)
                _pressure = 0;
        }
        if (_pressure != pressure)
        {
            for (ObjectGuid const& guid : _enemies)
                if (Creature* enemy = instance->GetCreature(guid))
                    if (Enemy* own = enemy->CustomData.Get<Enemy>("titan_firepit"))
                        own->pressure = 1.0f + PRESSURE_DAMAGE * float(_pressure);
            Announce(_pressure > pressure ? "Pressure mounts: the enemies deal " + std::to_string(_pressure * 5)
                + "% more damage. Thin them out!" : std::string("The pressure eases."), _pressure > pressure);
        }

        std::vector<Player*> living = Living();
        for (Player* player : living)
            if (Record* record = RecordOf(player))
            {
                record->down = false;
                record->mostAlive = std::max(record->mostAlive, uint32(_enemies.size()));
                if (record->peakWave == _wave)
                    record->peakAlive = std::max(record->peakAlive, uint32(_enemies.size()));
            }
        for (auto& [guid, record] : _records)
            if (!record.down && !record.left)
                if (Player* player = ObjectAccessor::GetPlayer(instance, guid); player && !player->IsAlive())
                    FellNow(record, "");

        if (living.empty())
        {
            if (_hundred)
                Mod("Z~hundred");
            _hundred = false;
            Announce("The Firepit claims its last challenger.", true);
            Cheer(100, true);
            _phase = Phase::ENDING;
            ClearMechanics();
            _timer = END_DELAY_MS;
            return;
        }

        // A boss alive: the waves wait for it. A cleared wave: the next in 10 sec (a boss's, 20).
        bool bossAlive = false;
        for (ObjectGuid const& guid : _enemies)
            if (Creature* enemy = instance->GetCreature(guid))
                if (Enemy const* own = enemy->CustomData.Get<Enemy>("titan_firepit"); own && own->boss)
                    bossAlive = true;
        for (Spawn const& waiting : _reinforcements)
            bossAlive |= waiting.boss;              // a boss still to come (past the cap): the waves wait for it too
        if (bossAlive || (_wave % BOSS_EVERY == 0 && !_queue.empty()))
            _waveMs = std::max<uint32>(_waveMs, BOSS_BREATHER_MS);
        bool clear = _enemies.empty() && _queue.empty() && _reinforcements.empty();
        if (_hundred && !clear)
            _waveMs = std::max<uint32>(_waveMs, BOSS_BREATHER_MS);     // the Hundred: the waves wait for all of it
        else if (_hundred)
        {
            _hundred = false;
            Mod("Z~hundred");
            Announce("The Hundred is slain! The crowd has never seen the like.", true);
            Cheer(100);
        }
        if (clear && _wave > _clearedWave)
        {
            _clearedWave = _wave;
            EarnSparks(SPARKS_PER_WAVE);
            SaveRecords();                          // kept as it goes: a crash or a restart loses none of it
            AchieveWave(living);
            if (_wave == DESCENT_WAVE && !_depths)
            {
                AwardBlazingWings();                // the Firepit broken: its champions' wings
                BeginDescent();                     // the Firepit falls: the run goes on in the Depths
                return;
            }
            if (_wave >= FINAL_WAVE && _depths)
            {
                // Tier 2 conquered: the run ends here, its spoils and records as any run's end.
                _won = true;
                Announce("Wave " + std::to_string(FINAL_WAVE) + " falls. The Depths are conquered: the Firepit has "
                    "no challenger left to send!", true);
                Cheer(100);
                _phase = Phase::ENDING;
                ClearMechanics();
                _timer = END_DELAY_MS;
                return;
            }
        }
        if (clear)
            WaveAffixesEnd();                       // the ghosts go and the trails go out as the wave clears
        if (clear && !_breather)
        {
            _breather = true;
            bool bossWave = _wave % BOSS_EVERY == 0;
            if (bossWave)
                Recover();                          // a boss wave cleared: the fallen rise
            _waveMs = std::min(_waveMs, bossWave ? BOSS_BREATHER_MS : BREATHER_MS);
        }
        // Before a boss: the wave's own timer runs on (enemies left alive stay and fight beside the boss); its last
        // 20 sec (BOSS_PREP_MS) are the warning. Only a boss alive holds the timer.
        if ((_wave + 1) % BOSS_EVERY == 0 && !_preparing && _waveMs && _waveMs <= BOSS_PREP_MS)
        {
            _preparing = true;
            uint32 entry = BossAt(_wave + 1);
            CreatureTemplate const* info = sObjectMgr->GetCreatureTemplate(entry);
            if (_wave + 1 == HUNDRED_WAVE)
                Announce("Wave " + std::to_string(HUNDRED_WAVE) + ": KILL YOUR HUNDRED in "
                    + std::to_string((_waveMs + 999) / 1000) + " sec. A hundred foes and three champions. Prepare!",
                    true);
            else
                Announce("Wave " + std::to_string(_wave + 1) + ": " + (info ? info->Name : std::string("a boss"))
                    + " enters the Arena in " + std::to_string((_waveMs + 999) / 1000) + " sec. Prepare!", true);
        }
        if (!_waveMs)
        {
            _preparing = false;
            StartWave(_wave + 1);
        }

        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
                SendHud(player);
    }

    // The field's cap (MOST_ALIVE_*).
    uint32 MostAlive() const
    {
        uint32 most = MOST_ALIVE_BASE + MOST_ALIVE_A_HERO * _groupSize;
        return _hundred ? most * 3 / 2 : most;
    }

    // ---- Kill Your Hundred (wave 100) ------------------------------------------------------------------------

    // The next of its three bosses (the ladder's, never a major): straight into the Arena, the field full or not.
    void HundredBoss()
    {
        if (_hundredBosses >= HUNDRED_BOSSES)
            return;
        uint32 wave = HUNDRED_LADDER[_hundredBosses++];
        uint32 entry = BOSSES[(wave / BOSS_EVERY - 1) % std::size(BOSSES)];
        _queue.push_back({ entry, true, 0, HUNDRED_WAVE });
        if (_hundredBosses > 1)
            if (CreatureTemplate const* info = sObjectMgr->GetCreatureTemplate(entry))
            {
                Announce(info->Name + " joins the Hundred!", true);
                ModWarn(info->Name + " enters the Arena!");
            }
        HundredStatus();
    }

    void HundredFell()
    {
        ++_hundredDown;
        uint32 next = HUNDRED_ENEMIES * _hundredBosses / HUNDRED_BOSSES;      // a third, then two thirds
        if (_hundredBosses < HUNDRED_BOSSES && _hundredDown >= next)
            HundredBoss();
        else if (_hundredDown % 25 == 0 && _hundredDown < HUNDRED_ENEMIES)
            Announce(std::to_string(_hundredDown) + " of the Hundred have fallen. "
                + std::to_string(HUNDRED_ENEMIES - _hundredDown) + " to go!");
        HundredStatus();
    }

    void HundredStatus()
    {
        Mod("S~hundred~The Hundred: " + std::to_string(_hundredDown) + "/" + std::to_string(HUNDRED_ENEMIES)
            + "  |  Champions " + std::to_string(_hundredBosses) + "/" + std::to_string(HUNDRED_BOSSES));
    }

    // F,<bosses>,<tanks>,<melee>,<ranged>,<casters>,<healers>,<queued>,<badges>: the Enemy Forces tracker (LookOf).
    // Only the living, hostile enemies the wave's clear needs, each once in its look (Vengeful's ghosts, web anchors
    // and spectators never); the reinforcements apart; a badge while Fortified is.
    void SendForces(Player* player)
    {
        uint32 counts[LOOKS] = {};
        for (ObjectGuid const& guid : _enemies)
            if (Creature* enemy = instance->GetCreature(guid); enemy && enemy->IsAlive())
                if (Enemy* own = EnemyOf(enemy))
                    ++counts[std::min<uint8>(own->look, LOOKS - 1)];
        std::string badges;
        if (Active(AFFIX_FORTIFIED))
            badges += "Fortified";
        std::string text = "F";
        for (uint32 count : counts)
            text += ',' + std::to_string(count);
        SendAddon(player, text + ',' + std::to_string(_reinforcements.size() + _queue.size()) + ',' + badges);
    }

    void SendHud(Player* player)
    {
        uint32 living = uint32(Living().size());
        uint32 overwhelm = _pressure;               // the HUD's Pressure (stacks), and the queue's size below
        SendAddon(player, "H," + std::to_string(_wave) + ',' + std::to_string((_waveMs + 999) / 1000) + ','
            + std::to_string(_enemies.size()) + ',' + std::to_string(_wave && _wave % BOSS_EVERY == 0 ? 1 : 0) + ','
            + std::to_string(living) + ',' + std::to_string(_records.size()) + ','
            + std::to_string(_phase == Phase::COUNTDOWN ? (_timer + 999) / 1000 : 0) + ','
            + std::to_string(overwhelm) + ',' + std::to_string(MostAlive()) + ','
            + std::to_string(_reinforcements.size()) + ',' + std::to_string((_carnageMs + 999) / 1000));
        SendForces(player);
    }

    void Finish()
    {
        _phase = Phase::DONE;
        // The Emberforge Log: the wave it ended on (the last one cleared: a win), then the run's report.
        CombatLog::EndSegment(instance, _won ? CombatLog::RESULT_CLEARED : CombatLog::RESULT_WIPE);
        CombatLog::EndReport(instance);
        for (ObjectGuid const& guid : _enemies)
            if (Creature* enemy = instance->GetCreature(guid))
                enemy->DespawnOrUnsummon();
        _enemies.clear();
        _queue.clear();
        _reinforcements.clear();
        _pressure = 0;
        _fullMs = _reliefMs = 0;

        // Everyone back on their feet, the spoils out, the records kept, the results shown.
        std::vector<Player*> present;
        for (auto const& ref : instance->GetPlayers())
            if (Player* player = ref.GetSource())
                present.push_back(player);
        for (Player* player : present)
        {
            if (!player->IsAlive())
            {
                player->ResurrectPlayer(1.0f);
                player->SpawnCorpseBones();
            }
            player->CombatStop(true);
            player->SetFullHealth();
            player->SetPower(player->getPowerType(), player->GetMaxPower(player->getPowerType()));

            Record* record = RecordOf(player);
            if (!record || record->lootWaves.empty())
                continue;
            std::vector<Spoil> items = Fireforged(player, record->lootWaves);
            for (Spoil const& spoil : items)
                if (spoil.titanforged)
                    Announce(player->GetName() + " forged a Titanforged piece!", true);
            if (!items.empty())
                _spoils[player->GetGUID()] = items;
        }
        // One great chest for the run, before the Keeper: each Hero takes their own from it (spoils, Ember Sparks).
        if (ChestHolds())
            if (GameObject* chest = instance->SummonGameObject(GO_SPOILS, CENTER.GetPositionX() + SPOILS_OFFSET,
                CENTER.GetPositionY(), FloorAt(CENTER.GetPositionX() + SPOILS_OFFSET, CENTER.GetPositionY()),
                float(M_PI), 0.0f, 0.0f, 1.0f, 0.0f, SPOILS_SECONDS))
                _chest = chest->GetGUID();

        SaveRecords();
        AchieveRun();
        for (Player* player : present)
            SendResults(player);
        if (TempSummon* keeper = instance->SummonCreature(NPC_KEEPER, Position(CENTER.GetPositionX() - 14.0f,
            CENTER.GetPositionY(), CENTER.GetPositionZ(), 0.0f)))
            keeper->SetFaction(35);
        Announce("The fires die down. Claim your spoils, and speak to the Keeper to leave.");
    }

    void SaveRecords()
    {
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        for (auto const& [guid, record] : _records)
        {
            if (!_clearedWave)
                continue;
            trans->Append("INSERT INTO `titan_firepit_records` (`guid`, `bracket`, `best_wave`, `group_size`, "
                "`kills`, `run_date`) VALUES ({}, {}, {}, {}, {}, UNIX_TIMESTAMP()) ON DUPLICATE KEY UPDATE "
                "`group_size` = IF(VALUES(`best_wave`) > `best_wave`, VALUES(`group_size`), `group_size`), "
                "`kills` = IF(VALUES(`best_wave`) > `best_wave`, VALUES(`kills`), `kills`), "
                "`run_date` = IF(VALUES(`best_wave`) > `best_wave`, VALUES(`run_date`), `run_date`), "
                "`best_wave` = GREATEST(`best_wave`, VALUES(`best_wave`))",
                guid.GetCounter(), Bracket(_groupSize), _clearedWave, _groupSize, record.kills);
        }
        SaveRun(trans);
        CharacterDatabase.CommitTransaction(trans);
    }

    // The leaderboards' row for the run (titan_firepit_runs) and everyone in it (titan_firepit_run_members). Above
    // (Tier 1): the wave cleared, 105 at most, and the time it took; cleared (the clear timed) only for a run begun at
    // wave 1. Below (Tier 2): the deepest wave cleared and the time since the Depths began. A row's time is the one
    // its wave was reached in: kept while the wave stands.
    void SaveRun(CharacterDatabaseTransaction trans)
    {
        uint8 const tier = _depths ? 2 : 1;
        uint32 const wave = _depths ? _clearedWave : std::min(_clearedWave, DESCENT_WAVE);
        if (!_runKey || !wave || (_depths && wave <= DESCENT_WAVE))
            return;
        uint32 const began = _setup.carry ? _setup.carry->startWave : _setup.startWave;
        bool const cleared = !_depths && wave == DESCENT_WAVE && began == 1;
        uint32 const seconds = (_runMs - std::min(_runMs, _depthsFromMs)) / 1000;
        trans->Append("INSERT INTO `titan_firepit_runs` (`run_key`, `tier`, `bracket`, `wave`, `cleared`, `seconds`, "
            "`start_wave`, `group_size`, `legacy`, `run_date`) VALUES ({}, {}, {}, {}, {}, {}, {}, {}, 0, "
            "UNIX_TIMESTAMP()) ON DUPLICATE KEY UPDATE "
            "`seconds` = IF(VALUES(`wave`) > `wave`, VALUES(`seconds`), `seconds`), "
            "`cleared` = IF(VALUES(`wave`) > `wave`, VALUES(`cleared`), `cleared`), "
            "`group_size` = GREATEST(`group_size`, VALUES(`group_size`)), "
            "`wave` = GREATEST(`wave`, VALUES(`wave`))",
            _runKey, tier, Bracket(_groupSize), wave, cleared ? 1 : 0, seconds, began, _groupSize);
        for (auto const& [guid, record] : _records)
            trans->Append("INSERT IGNORE INTO `titan_firepit_run_members` (`run_key`, `tier`, `guid`, `name`) "
                "VALUES ({}, {}, {}, '{}')", _runKey, tier, guid.GetCounter(), Clean(record.name));
    }

    // The results screen's numbers: RUN, one P a Hero, then END.
    void SendResults(Player* player)
    {
        uint32 reached = 0;
        for (auto const& [guid, record] : _records)
            reached = std::max(reached, record.peakWave);
        SendAddon(player, "RUN," + std::to_string(reached) + ',' + std::to_string(_runMs / 1000) + ','
            + std::to_string(_groupSize) + ',' + std::to_string(_kills) + ','
            + std::to_string(uint32(std::lround((1.0f + GROUP_HEALTH * float(_groupSize - 1)) * 100.0f))) + ','
            + std::to_string(_setup.carry ? _setup.carry->startWave : _setup.startWave));
        for (auto const& [guid, record] : _records)
            SendAddon(player, "P," + Clean(record.name) + ',' + std::to_string(record.level) + ','
                + std::to_string(record.peakWave) + ',' + std::to_string(record.peakAlive) + ','
                + std::to_string(record.mostAlive) + ',' + std::to_string(record.damage) + ','
                + std::to_string(record.healing) + ',' + std::to_string(record.taken) + ','
                + std::to_string(record.kills) + ',' + std::to_string(record.bossKills) + ','
                + std::to_string(record.biggestHit) + ',' + std::to_string(record.biggestTaken) + ','
                + std::to_string(record.deaths) + ',' + std::to_string(record.deathWave) + ','
                + std::to_string(record.resurrections) + ',' + std::to_string(record.loot) + ','
                + Clean(record.killer.substr(0, 40)));
        SendAddon(player, "END");
    }

    Setup _setup;
    // The ring (Arena): named as the Firepit's constants were, so every piece of the fight works in either.
    Position CENTER = FIREPIT_CENTER;
    float ARENA_RADIUS = FIREPIT_RADIUS, SPAWN_RADIUS_MIN = FIREPIT_SPAWN_MIN, SPAWN_RADIUS_MAX = FIREPIT_SPAWN_MAX;
    bool _depths = false;                           // the Firepit Depths (Tier 2: waves past DESCENT_WAVE)
    uint32 _descentStep = 0;                        // the Firepit's fall: its cracks so far
    std::vector<ObjectGuid> _descentDecals;
    uint32 _groupSize = 1;
    Phase _phase = Phase::WAITING;
    uint32 _timer = 0, _wave = 0, _waveMs = 0, _tickMs = 0, _runMs = 0, _kills = 0;
    std::vector<Spawn> _reinforcements;             // past the cap: they enter as room opens
    uint32 _reinforceMs = REINFORCE_MS, _fullMs = 0, _reliefMs = 0;
    uint8 _pressure = 0;                            // Pressure's stacks
    bool _breather = false;
    bool _preparing = false;                        // before a boss: its warning given
    uint32 _clearedWave = 0;                        // the run's highest fully cleared wave (records, checkpoints)
    bool _won = false;                              // FINAL_WAVE cleared: the run ended in victory
    uint64 _runKey = 0;                             // its leaderboard rows' key (SaveRun)
    uint32 _depthsFromMs = 0;                       // run ms the Depths began at (a run come down: its time above)
    uint32 _bossesDown = 0, _majorsDown = 0, _whelpsDown = 0;   // the run's, for its achievements
    uint32 _waveStartMs = 0;                            // run ms the wave began (Blink of an Ember)
    std::map<ObjectGuid, uint32> _protected;        // revived Heroes: run ms their protection ends
    std::unordered_map<ObjectGuid, BossState> _bosses;
    std::vector<Blast> _blasts;
    std::map<ObjectGuid, uint32> _heldUntil;        // run ms a Hero counts as held (HELD_GRACE_MS after control)
    std::mutex _freeLock;                           // Break Free presses (the world's thread) for MarrowTick
    std::vector<ObjectGuid> _freeAsked;
    std::map<uint32, std::set<ObjectGuid>> _volleyStruck; // Heroes a Molten Eruption volley already struck
    uint32 _volleys = 0;
    // Party tactics' timers (PartyTactics), each ability's next, staggered from the start; and the once-a-second burn.
    uint32 _rendMs = 4000, _slamMs = 9000, _hexMs = 6000, _woundMs = 11000, _flameWaveMs = 16000, _curseMs = 13000;
    uint32 _partySecondMs = 0;
    std::vector<Fx> _fx;                            // looks to come (FxTick)
    uint32 _timerMs = 0;                            // GrowTimers'
    std::vector<uint8> _affixes;                    // the world affixes active now
    std::map<uint8, uint32> _affixMs;               // each one's next trigger (ms)
    std::vector<Pool> _pools;
    std::vector<Brand> _brands;                     // the Forgewarden's Searing Brands
    std::vector<Hazard> _hazards;                   // Eruption's quarters, Flame Jets' streams
    std::vector<Storm> _storms;                     // Inferno's firestorms, Stampede's beasts
    std::vector<Mark> _marks;                       // Molten Ground's and Burning Trail's Heroes
    std::vector<Ghost> _ghosts;                     // Vengeful's
    std::vector<Tether> _tethers;                   // Soul Tethers'
    std::vector<std::pair<ObjectGuid, uint32>> _rubble;   // Falling Debris': each one's end (run ms)
    std::unordered_map<ObjectGuid, uint32> _necroticAt;  // run ms each Hero may take a Necrotic stack again
    std::vector<uint8> _lastVents;                  // Flame Jets' last (never twice running)
    uint32 _blazingAt = 0, _blazingTicks = 0;       // Blazing Winds: its first burn (run ms), its burns to come
    uint32 _gustAt = 0, _gustUntil = 0, _gustNextMs = 0;    // Ashen Winds (run ms; _gustUntil 0: none)
    float _gustFacing = 0.0f;
    uint32 _secondMs = 0;                           // the affixes' once-a-second work
    ObjectGuid _affixSource;                        // the Firepit itself: what deals the affixes' burns
    std::unordered_map<ObjectGuid, uint32> _controlUntil;   // run ms each caster may lay a control zone again
    Major _major;
    std::vector<Web> _webs;
    uint32 _carnageMs = 0;                          // Marked for Carnage's time left (0: none)
    bool _hundred = false;                          // Kill Your Hundred under way (wave 100)
    uint32 _hundredDown = 0, _hundredBosses = 0;    // its hundred fallen, its bosses sent in
    bool _onyDealing = false;                       // Onyxia's script dealing her blow (not a swing of hers)
    std::vector<ObjectGuid> _crowd;                 // the Spectators
    std::vector<ObjectGuid> _natives, _enemies;
    std::vector<Spawn> _queue;
    std::map<ObjectGuid, Record> _records;
    std::unordered_map<ObjectGuid, std::vector<Spoil>> _spoils;     // each Hero's, in the one chest
    ObjectGuid _chest;
    std::vector<ObjectGuid> _lootBosses;            // the loot wave's bosses still to fall
    uint32 _lootWave = 0;
};

    FirepitInstance* RunOf(Map* map)
    {
        if (!map || !IsFirepitMap(map->GetId()) || !map->IsDungeon())
            return nullptr;
        InstanceMap* instanceMap = map->ToInstanceMap();
        return instanceMap ? dynamic_cast<FirepitInstance*>(instanceMap->GetInstanceScript()) : nullptr;
    }

    // Who goes in with the Hero: their group's members near them (all of them with a GM's start), or just them.
    bool Gather(Player* leader, bool anywhere, std::vector<Player*>& members, std::string& why)
    {
        members.clear();
        Group* group = leader->GetGroup();
        if (group && group->GetLeaderGUID() != leader->GetGUID())
        {
            why = "Only your group's leader can lead it into the Firepit.";
            return false;
        }
        if (!group)
            members.push_back(leader);
        else
            for (GroupReference* ref = group->GetFirstMember(); ref; ref = ref->next())
                if (Player* member = ref->GetSource(); member && member->IsInWorld() && member->GetSession())
                {
                    if (!anywhere && (member->GetMap() != leader->GetMap() || !member->IsWithinDist(leader, 40.0f)))
                    {
                        why = member->GetName() + " is too far away.";
                        return false;
                    }
                    members.push_back(member);
                }
        if (members.size() > MOST_PLAYERS)
        {
            why = "The Firepit takes at most 10.";
            return false;
        }
        for (Player* member : members)
        {
            if (member->GetLevel() < FIREPIT_LEVEL)
            {
                why = member->GetName() + " must be level " + std::to_string(FIREPIT_LEVEL) + ".";
                return false;
            }
            if (!member->IsAlive() || member->IsInCombat() || member->GetMap()->Instanceable())
            {
                why = member->GetName() + " must be alive, out of combat and out of any instance.";
                return false;
            }
        }
        return true;
    }

    // A run's instance made on the map (760 or the Depths' 761), its setup registered, and its Heroes sent in around
    // the ring's middle (`drop` yards above its floor). From the world's thread.
    bool OpenRun(uint32 mapId, Setup setup, std::vector<Player*> const& members, float drop)
    {
        uint32 instanceId = sMapMgr->GenerateInstanceId();
        if (!sInstanceSaveMgr->AddInstanceSave(mapId, instanceId, DUNGEON_DIFFICULTY_NORMAL))
            return false;
        {
            std::lock_guard guard(registryLock);
            for (ObjectGuid const& guid : setup.players)
                destinations[guid] = instanceId;
            setups[instanceId] = std::move(setup);
            firepits.insert(instanceId);
        }
        Position const& center = mapId == MAP_DEPTHS ? DEPTHS_CENTER : FIREPIT_CENTER;
        for (std::size_t i = 0; i < members.size(); ++i)
        {
            float angle = 2.0f * float(M_PI) * float(i) / float(members.size());
            members[i]->TeleportTo(mapId, center.GetPositionX() + ARRIVAL_RADIUS * std::cos(angle),
                center.GetPositionY() + ARRIVAL_RADIUS * std::sin(angle), center.GetPositionZ() + drop,
                angle + float(M_PI));
        }
        return true;
    }

    // A run gone down from the Firepit (DescentTick): the Depths opened for those still with it.
    void Descend(Setup setup)
    {
        std::vector<Player*> members;
        for (ObjectGuid const& guid : setup.players)
            if (Player* player = ObjectAccessor::FindConnectedPlayer(guid); player && player->IsInWorld())
                members.push_back(player);
        if (members.empty())
            return;
        if (!OpenRun(MAP_DEPTHS, std::move(setup), members, DESCENT_DROP))
            for (Player* member : members)
                ChatHandler(member->GetSession()).SendSysMessage("|cffff7f27The Firepit:|r the Depths could not "
                    "be opened. Your run ends here.");
    }

    // A new run: its instance made, everyone sent in.
    bool StartRun(Player* leader, uint32 startWave, bool anywhere, std::string& why)
    {
        std::vector<Player*> members;
        if (!Gather(leader, anywhere, members, why))
            return false;
        Setup setup;
        setup.startWave = std::max<uint32>(1, startWave);
        for (Player* member : members)
        {
            setup.players.push_back(member->GetGUID());
            setup.homes[member->GetGUID()] = member->GetWorldLocation();
        }
        // Past wave 105 the run starts below, in the Depths.
        if (!OpenRun(setup.startWave > DESCENT_WAVE ? MAP_DEPTHS : MAP_FIREPIT, std::move(setup), members, 0.0f))
        {
            why = "The Firepit could not be lit.";
            return false;
        }
        return true;
    }

    void SendHome(Player* player)
    {
        WorldLocation home;
        FirepitInstance* run = RunOf(player->GetMap());
        if (run && run->Home(player, home))
            player->TeleportTo(home);
        else
            player->TeleportTo(player->m_homebindMapId, player->m_homebindX, player->m_homebindY, player->m_homebindZ,
                player->GetOrientation());
    }

    void ShowLeaderboard(Player* player)
    {
        ChatHandler handler(player->GetSession());
        char const* const titles[] = { "Solo", "Duo", "Trio", "Group" };
        for (uint8 bracket = 1; bracket <= BRACKETS; ++bracket)
        {
            handler.PSendSysMessage("|cffff7f2aThe Firepit - {}:|r", titles[bracket - 1]);
            QueryResult result = CharacterDatabase.Query("SELECT c.`name`, b.`best_wave`, b.`group_size` FROM "
                "`titan_firepit_records` b JOIN `characters` c ON c.`guid` = b.`guid` WHERE b.`bracket` = {} "
                "ORDER BY b.`best_wave` DESC, b.`run_date` ASC LIMIT {}", bracket, LEADERBOARD_ROWS);
            if (!result)
            {
                handler.PSendSysMessage("  No one yet.");
                continue;
            }
            uint32 rank = 0;
            do
            {
                Field* fields = result->Fetch();
                handler.PSendSysMessage("  {}. {}: wave {}{}", ++rank, fields[0].Get<std::string>(),
                    fields[1].Get<uint32>(), bracket == BRACKETS
                        ? " (group of " + std::to_string(fields[2].Get<uint32>()) + ")" : std::string());
            } while (result->NextRow());
        }
    }

    // The Hero's best wave in any bracket (0 none), and the latest checkpoint they may start from.
    uint32 BestWave(ObjectGuid const& guid)
    {
        QueryResult result = CharacterDatabase.Query("SELECT MAX(`best_wave`) FROM `titan_firepit_records` "
            "WHERE `guid` = {}", guid.GetCounter());
        return result && !result->Fetch()[0].IsNull() ? result->Fetch()[0].Get<uint32>() : 0;
    }

    uint32 Checkpoint(uint32 best)
    {
        return best >= CHECKPOINT_EVERY ? best / CHECKPOINT_EVERY * CHECKPOINT_EVERY : 1;
    }
}

// The group finder's Firepit tab (Emberforge_Firepit): the state, the leaderboard, and the queue. A Hero alone goes in
// at once; a group's leader proposes, every member accepts (40 sec), then all go in together. On the world's thread
// only (members on other maps are teleported from there).
namespace
{
    struct Proposal
    {
        uint32 startWave = 1;
        std::vector<ObjectGuid> members;
        std::unordered_map<ObjectGuid, uint8> answers;      // 0 waiting, 1 accepted, 2 declined
        uint32 expiresAt = 0;
        std::function<bool(Player*, std::string&)> start;  // not a run: what all accepting starts (Firepit::Propose)
    };
    std::unordered_map<ObjectGuid, Proposal> proposals;      // by leader

    std::pair<ObjectGuid const, Proposal>* ProposalOf(ObjectGuid const& guid)
    {
        for (auto& entry : proposals)
            if (std::find(entry.second.members.begin(), entry.second.members.end(), guid) != entry.second.members.end())
                return &entry;
        return nullptr;
    }

    void ToMembers(Proposal const& proposal, std::string const& payload)
    {
        for (ObjectGuid const& guid : proposal.members)
            if (Player* member = ObjectAccessor::FindConnectedPlayer(guid))
                SendAddon(member, payload);
    }

    // S,<best solo>,<duo>,<trio>,<group>,<in a proposal 0|1>,<the level it opens at>,<latest checkpoint> (the add-on
    // splits each best between the tiers: up to 105 the Arena's, past it the Depths').
    void SendFinderState(Player* player)
    {
        uint32 best[BRACKETS + 1] = {};
        if (QueryResult own = CharacterDatabase.Query("SELECT `bracket`, `best_wave` FROM `titan_firepit_records` "
            "WHERE `guid` = {}", player->GetGUID().GetCounter()))
            do
            {
                uint8 bracket = own->Fetch()[0].Get<uint8>();
                if (bracket >= 1 && bracket <= BRACKETS)
                    best[bracket] = own->Fetch()[1].Get<uint32>();
            } while (own->NextRow());
        uint32 highest = *std::max_element(std::begin(best), std::end(best));
        SendAddon(player, "S," + std::to_string(best[1]) + ',' + std::to_string(best[2]) + ','
            + std::to_string(best[3]) + ',' + std::to_string(best[4]) + ','
            + std::to_string(ProposalOf(player->GetGUID()) ? 1 : 0) + ',' + std::to_string(FIREPIT_LEVEL) + ','
            + std::to_string(Checkpoint(highest)));
    }

    // A leaderboard of runs (titan_firepit_runs), a tier's and a bracket's, every Hero of each run named. Tier 1 (the
    // Arena): runs that cleared wave 105 from wave 1 first, the fastest on top; then by wave, then by time. Tier 2 (the
    // Depths): the deepest wave, then the shortest time below. Rows carried over from the old records (legacy: one
    // Hero, no time) after the timed at the same standing. Each Hero once, on their best run: a run is left out when
    // one of its Heroes is on the board already.
    //   BS,<tier>,<bracket>   then B,<rank>,<wave>,<cleared 0|1>,<seconds>,<legacy 0|1>,<run date>,<group size>,
    //   <names: a:b:c>  (BOARD_ROWS at most)   BM,<the same, rank 0: past the runs read>: the viewer's best   BE
    void SendBoard(Player* player, uint8 tier, uint8 bracket)
    {
        if (tier < 1 || tier > 2 || bracket < 1 || bracket > BRACKETS)
            return;
        char const* const order = tier == 1
            ? "r.`cleared` DESC, r.`wave` DESC, r.`legacy` ASC, r.`seconds` ASC, r.`run_date` ASC"
            : "r.`wave` DESC, r.`legacy` ASC, r.`seconds` ASC, r.`run_date` ASC";
        std::string const select = "SELECT r.`wave`, r.`cleared`, r.`seconds`, r.`legacy`, r.`run_date`, "
            "r.`group_size`, GROUP_CONCAT(m.`guid` ORDER BY m.`guid`), "
            "GROUP_CONCAT(COALESCE(c.`name`, m.`name`) ORDER BY m.`guid` SEPARATOR ':') "
            "FROM `titan_firepit_runs` r JOIN `titan_firepit_run_members` m ON m.`run_key` = r.`run_key` "
            "AND m.`tier` = r.`tier` LEFT JOIN `characters` c ON c.`guid` = m.`guid` ";
        // One row a run, every column selected grouped by (servers in ONLY_FULL_GROUP_BY), the board's order.
        std::string const group = std::string(" GROUP BY r.`run_key`, r.`tier`, r.`wave`, r.`cleared`, r.`seconds`, "
            "r.`legacy`, r.`run_date`, r.`group_size` ORDER BY ") + order;
        uint32 const me = player->GetGUID().GetCounter();
        // A row's fields as the add-on reads them, and its Heroes.
        auto row = [](Field* fields, std::vector<uint32>& guids) {
            guids.clear();
            std::string const list = fields[6].Get<std::string>();
            for (std::string_view part : Acore::Tokenize(list, ',', false))
                if (Optional<uint32> guid = Acore::StringTo<uint32>(part))
                    guids.push_back(*guid);
            return std::to_string(fields[0].Get<uint32>()) + ',' + std::to_string(fields[1].Get<uint8>()) + ','
                + std::to_string(fields[2].Get<uint32>()) + ',' + std::to_string(fields[3].Get<uint8>()) + ','
                + std::to_string(fields[4].Get<uint32>()) + ',' + std::to_string(fields[5].Get<uint8>()) + ','
                + Clean(fields[7].Get<std::string>());
        };
        SendAddon(player, "BS," + std::to_string(tier) + ',' + std::to_string(bracket));
        std::string mine;
        uint32 placed = 0, mineRank = 0;
        std::set<uint32> shown;
        std::vector<uint32> guids;
        if (QueryResult result = CharacterDatabase.Query(select + "WHERE r.`tier` = {} AND r.`bracket` = {}" + group
            + " LIMIT {}", tier, bracket, BOARD_SCAN))
            do
            {
                std::string const text = row(result->Fetch(), guids);
                bool const ours = std::find(guids.begin(), guids.end(), me) != guids.end();
                bool const free = std::none_of(guids.begin(), guids.end(),
                    [&](uint32 guid) { return shown.count(guid) != 0; });
                if (ours && mine.empty())
                {
                    mine = text;
                    mineRank = placed + 1;
                }
                if (free && placed < BOARD_ROWS)
                {
                    shown.insert(guids.begin(), guids.end());
                    SendAddon(player, "B," + std::to_string(++placed) + ',' + text);
                }
            } while ((placed < BOARD_ROWS || mine.empty()) && result->NextRow());
        if (mine.empty())   // past the runs read: the viewer's best all the same, unranked
            if (QueryResult own = CharacterDatabase.Query(select + "WHERE r.`tier` = {} AND r.`bracket` = {} AND "
                "EXISTS (SELECT 1 FROM `titan_firepit_run_members` o WHERE o.`run_key` = r.`run_key` AND "
                "o.`tier` = r.`tier` AND o.`guid` = {})" + group + " LIMIT 1", tier, bracket, me))
            {
                mine = row(own->Fetch(), guids);
                mineRank = 0;
            }
        if (!mine.empty())
            SendAddon(player, "BM," + std::to_string(mineRank) + ',' + mine);
        SendAddon(player, "BE");
    }

    void CancelProposal(ObjectGuid const& leader, std::string const& why)
    {
        auto found = proposals.find(leader);
        if (found == proposals.end())
            return;
        ToMembers(found->second, "QC," + Clean(why));
        proposals.erase(found);
    }

    // A run from wave 1, or from a checkpoint (every 5th) all its Heroes have reached.
    void Queue(Player* player, uint32 startWave)
    {
        std::vector<Player*> members;
        std::string why;
        if (ProposalOf(player->GetGUID()))
            return;
        if (!Gather(player, true, members, why))
        {
            SendAddon(player, "QC," + Clean(why));
            return;
        }
        if (startWave != 1)
        {
            if (!startWave || startWave % CHECKPOINT_EVERY)
                return;
            for (Player* member : members)
                if (Checkpoint(BestWave(member->GetGUID())) < startWave)
                {
                    SendAddon(player, "QC," + Clean(member->GetName() + " has not reached wave "
                        + std::to_string(startWave) + "."));
                    return;
                }
        }
        if (members.size() == 1)
        {
            if (!StartRun(player, startWave, true, why))
                SendAddon(player, "QC," + Clean(why));
            else
                SendAddon(player, "QG");
            return;
        }
        Proposal& proposal = proposals[player->GetGUID()];
        proposal.startWave = startWave;
        proposal.expiresAt = GameTime::GetGameTimeMS().count() + PROPOSAL_MS;
        for (Player* member : members)
        {
            proposal.members.push_back(member->GetGUID());
            proposal.answers[member->GetGUID()] = member == player ? 1 : 0;
        }
        ToMembers(proposal, "QP," + Clean(player->GetName()) + ',' + std::to_string(members.size()) + ','
            + std::to_string(PROPOSAL_MS / 1000) + ',' + std::to_string(startWave));
        for (Player* member : members)
            ToMembers(proposal, "QA," + Clean(member->GetName()) + ',' + std::to_string(proposal.answers[
                member->GetGUID()]));
    }

    void Answer(Player* player, bool accept)
    {
        auto* entry = ProposalOf(player->GetGUID());
        if (!entry)
            return;
        ObjectGuid leader = entry->first;
        Proposal& proposal = entry->second;
        if (!accept)
        {
            CancelProposal(leader, player->GetName() + " declined.");
            return;
        }
        proposal.answers[player->GetGUID()] = 1;
        ToMembers(proposal, "QA," + Clean(player->GetName()) + ",1");
        for (auto const& [guid, answer] : proposal.answers)
            if (answer != 1)
                return;
        // Everyone in: the group as it is now goes.
        Player* lead = ObjectAccessor::FindConnectedPlayer(leader);
        std::string why = "The group's leader is gone.";
        bool started = false;
        if (lead)
            started = proposal.start ? proposal.start(lead, why) : StartRun(lead, proposal.startWave, true, why);
        if (started)
        {
            ToMembers(proposal, "QG");
            proposals.erase(leader);
        }
        else
            CancelProposal(leader, why);
    }

    void HandleRequest(Player* player, std::string const& request)
    {
        if (request == "STATE")
            SendFinderState(player);
        else if (request.rfind("BOARD,", 0) == 0)
        {
            std::vector<std::string_view> parts = Acore::Tokenize(request, ',', false);
            Optional<uint8> tier = parts.size() == 3 ? Acore::StringTo<uint8>(parts[1]) : std::nullopt;
            Optional<uint8> bracket = parts.size() == 3 ? Acore::StringTo<uint8>(parts[2]) : std::nullopt;
            if (tier && bracket)
                SendBoard(player, *tier, *bracket);
        }
        else if (request == "QUEUE")
            Queue(player, 1);
        else if (request.rfind("QUEUE,", 0) == 0)
        {
            Optional<uint32> wave = Acore::StringTo<uint32>(std::string_view(request).substr(6));
            if (wave)
                Queue(player, *wave);
        }
        else if (request == "ACCEPT")
            Answer(player, true);
        else if (request == "DECLINE")
            Answer(player, false);
        else if (request == "FREE")
        {
            if (FirepitInstance* run = RunOf(player->GetMap()))
                run->BreakFree(player->GetGUID());
        }
        else if (request == "EXIT")
        {
            if (FirepitInstance* run = RunOf(player->GetMap()))
            {
                run->Leaving(player);   // the minimap eye's Teleport out (Emberforge_Firepit)
                SendHome(player);
            }
        }
        else if (request == "STRANDED")
        {
            // In the Firepit's arena with no run there (the server restarted, or the run ended while they were
            // away): back on their feet, unbound, and home.
            if (!IsFirepitMap(player->GetMapId()) || RunOf(player->GetMap()))
                return;
            if (!player->IsAlive())
            {
                player->ResurrectPlayer(1.0f);
                player->SpawnCorpseBones();
            }
            player->CombatStop(true);
            {
                std::lock_guard guard(registryLock);
                unbinds.emplace_back(player->GetGUID(), player->GetInstanceId());
            }
            ChatHandler(player->GetSession()).SendSysMessage("|cffff7f27The Firepit:|r your run ended while you "
                "were away. Your best wave is kept (and any spoils you had earned are in your mailbox).");
            SendHome(player);
        }
        else if (request == "LEAVE")
        {
            if (auto* entry = ProposalOf(player->GetGUID()))
                CancelProposal(entry->first, player->GetName() + " left the queue.");
        }
    }

    void ExpireProposals()
    {
        uint32 now = GameTime::GetGameTimeMS().count();
        std::vector<ObjectGuid> expired;
        for (auto const& [leader, proposal] : proposals)
            if (now >= proposal.expiresAt)
                expired.push_back(leader);
        for (ObjectGuid const& leader : expired)
            CancelProposal(leader, "Not everyone accepted in time.");
    }
}

bool Firepit::Propose(Player* leader, std::vector<Player*> const& members, std::string const& what,
    std::function<bool(Player* leader, std::string& why)> start, std::string& why)
{
    std::vector<Player*> asked = members;
    if (std::find(asked.begin(), asked.end(), leader) == asked.end())
        asked.insert(asked.begin(), leader);
    for (Player* member : asked)
        if (ProposalOf(member->GetGUID()))
        {
            why = member->GetName() + " is already being asked (a Firepit queue or a test raid).";
            return false;
        }
    Proposal& proposal = proposals[leader->GetGUID()];
    proposal.expiresAt = GameTime::GetGameTimeMS().count() + PROPOSAL_MS;
    proposal.start = std::move(start);
    for (Player* member : asked)
    {
        proposal.members.push_back(member->GetGUID());
        proposal.answers[member->GetGUID()] = member == leader ? 1 : 0;
    }
    ToMembers(proposal, "QP," + Clean(leader->GetName()) + ',' + std::to_string(asked.size()) + ','
        + std::to_string(PROPOSAL_MS / 1000) + ",1," + Clean(what));
    for (Player* member : asked)
        ToMembers(proposal, "QA," + Clean(member->GetName()) + ',' + std::to_string(proposal.answers[
            member->GetGUID()]));
    return true;
}

std::vector<std::string> Firepit::Diagnose(Player* player)
{
    FirepitInstance* run = RunOf(player->GetMap());
    return run ? run->Diagnose() : std::vector<std::string>();
}

bool Firepit::IsMap(uint32 mapId)
{
    return IsFirepitMap(mapId);
}

float Firepit::HealthMultiplier(Creature const* creature)
{
    Enemy const* own = creature ? creature->CustomData.Get<Enemy>("titan_firepit") : nullptr;
    return own ? own->health : 1.0f;
}

float Firepit::RoleDamageTaken(Player* hero)
{
    // Solo runs only: a group has its healer and tank, and takes the run's damage as it comes.
    FirepitInstance* run = hero ? RunOf(hero->GetMap()) : nullptr;
    if (!run || run->GroupSize() > 1)
        return 1.0f;
    switch (Wildcard::GetRole(hero))
    {
        case Wildcard::ROLE_HEALER: return ROLE_DAMAGE_HEALER;
        case Wildcard::ROLE_TANK: return ROLE_DAMAGE_TANK;
        default: return ROLE_DAMAGE_DPS;
    }
}

float Firepit::DamageMultiplier(Creature const* creature)
{
    Enemy const* own = creature ? creature->CustomData.Get<Enemy>("titan_firepit") : nullptr;
    return own ? own->damage * own->pressure : 1.0f;
}

bool Firepit::IsEnemy(Creature const* creature)
{
    return creature && creature->CustomData.Get<Enemy>("titan_firepit");
}

bool Firepit::IsBoss(Creature const* creature)
{
    Enemy const* own = creature ? creature->CustomData.Get<Enemy>("titan_firepit") : nullptr;
    return own && own->boss;
}

// A Firepit instance's script is its own (the Depths' never runs there).
class titan_firepit_map : public AllMapScript
{
public:
    titan_firepit_map() : AllMapScript("titan_firepit_map", { ALLMAPHOOK_ON_BEFORE_CREATE_INSTANCE_SCRIPT,
        ALLMAPHOOK_ON_DESTROY_INSTANCE, ALLMAPHOOK_ON_PLAYER_ENTER_ALL }) { }

    // A Hero in the arena with no run there (logged back in after a restart, or after their run ended): sent home
    // from the world's thread (HandleRequest's STRANDED).
    void OnPlayerEnterAll(Map* map, Player* player) override
    {
        if (!IsFirepitMap(map->GetId()) || player->IsGameMaster() || RunOf(map))
            return;
        std::lock_guard guard(registryLock);
        requests.emplace_back(player->GetGUID(), "STRANDED");
    }

    void OnBeforeCreateInstanceScript(InstanceMap* map, InstanceScript** script, bool /*load*/,
        std::string /*data*/, uint32 /*completedEncounterMask*/) override
    {
        if (!IsFirepitMap(map->GetId()))
            return;
        bool ours;
        {
            std::lock_guard guard(registryLock);
            ours = firepits.count(map->GetInstanceId()) != 0;
        }
        if (ours)
            *script = new FirepitInstance(map);         // outside the lock: it takes the lock for its setup
    }

    void OnDestroyInstance(MapInstanced* /*mapInstanced*/, Map* map) override
    {
        std::lock_guard guard(registryLock);
        firepits.erase(map->GetInstanceId());
        setups.erase(map->GetInstanceId());
        for (auto destination = destinations.begin(); destination != destinations.end();)
            destination = destination->second == map->GetInstanceId() ? destinations.erase(destination)
                : std::next(destination);
    }
};

// Firepit gear's socketed layouts (1 to LAYOUTS - 1), copies of each piece's layout 0 template made once the
// item templates are loaded: socket colors by layout (a head's begin with a meta socket) and the piece's bonus.
class titan_firepit_gear : public WorldScript
{
public:
    titan_firepit_gear() : WorldScript("titan_firepit_gear", { WORLDHOOK_ON_BEFORE_WORLD_INITIALIZED }) { }

    void OnBeforeWorldInitialized() override
    {
        using namespace FirepitGear;
        std::vector<ItemTemplate> copies;
        copies.reserve((std::size(PIECES) + MAX_TIER_SETS * SET_PIECES) * TIERS * (LAYOUTS - 1));
        uint32 missing = 0;
        auto copy = [&](uint32 base, uint32 tier, bool head, uint8 bonus)
        {
            ItemTemplate const* proto = sObjectMgr->GetItemTemplate(base);
            if (!proto)
            {
                ++missing;
                return;
            }
            for (uint32 layout = 1; layout < LAYOUTS; ++layout)
            {
                ItemTemplate item = *proto;
                item.ItemId = base + layout;
                uint32 sockets = 0;
                for (uint32 i = 0; i < MAX_ITEM_PROTO_SOCKETS; ++i)
                {
                    uint8 color = i < 3 ? LAYOUT_COLORS[head ? 1 : 0][layout][i] : 0;
                    item.Socket[i].Color = color;
                    item.Socket[i].Content = 0;
                    sockets += color ? 1 : 0;
                }
                item.socketBonus = SocketBonusOf(bonus, tier, sockets);
                copies.push_back(std::move(item));
            }
        };
        for (Piece const& piece : PIECES)
            for (uint32 tier = 0; tier < TIERS; ++tier)
                copy(EntryOf(piece, tier, 0), tier, piece.InventoryType == INVTYPE_HEAD, piece.Bonus);
        for (uint32 set = 0; set < MAX_TIER_SETS; ++set)
            for (uint32 slot = 0; slot < SET_PIECES; ++slot)
                for (uint32 tier = 0; tier < TIERS; ++tier)
                    copy(SetEntryOf(set, slot, tier, 0), tier, SET_INVENTORY[slot] == INVTYPE_HEAD, SET_BONUS[set]);
        sObjectMgr->AddItemTemplates(copies);
        LOG_INFO("module", ">> Firepit gear: {} socketed templates made ({} base templates missing)",
            copies.size(), missing);
    }
};

// Players who left a run lose its bind (the Depths' own instance theirs again); the core's hooks are ours.
class titan_firepit_world : public WorldScript
{
public:
    titan_firepit_world() : WorldScript("titan_firepit_world", { WORLDHOOK_ON_STARTUP, WORLDHOOK_ON_UPDATE }) { }

    void OnStartup() override
    {
        InstanceOverride::Destination = &Destination;
        InstanceOverride::MaxPlayers = &MaxPlayers;
        InstanceOverride::KeepsDurability = &KeepsDurability;
    }

    void OnUpdate(uint32 /*diff*/) override
    {
        std::vector<std::pair<ObjectGuid, std::string>> asked;
        std::vector<std::pair<ObjectGuid, uint32>> pending;
        std::vector<Setup> down;
        {
            std::lock_guard guard(registryLock);
            asked.swap(requests);
            pending.swap(unbinds);
            down.swap(descents);
        }
        for (Setup& setup : down)
            Descend(std::move(setup));
        for (auto const& [guid, request] : asked)
            if (Player* player = ObjectAccessor::FindConnectedPlayer(guid))
                HandleRequest(player, request);
        if (!proposals.empty())
            ExpireProposals();
        if (pending.empty())
            return;
        std::vector<std::pair<ObjectGuid, uint32>> later;
        for (auto const& [guid, instanceId] : pending)
        {
            Player* player = ObjectAccessor::FindConnectedPlayer(guid);
            if (player && IsFirepitMap(player->GetMapId()) && player->GetInstanceId() == instanceId)
                continue;                               // back in it
            if (player && player->IsBeingTeleported())
            {
                later.emplace_back(guid, instanceId);   // still on the way out
                continue;
            }
            for (uint32 mapId : { MAP_FIREPIT, MAP_DEPTHS })
            {
                InstancePlayerBind* bind = sInstanceSaveMgr->PlayerGetBoundInstance(guid, mapId,
                    DUNGEON_DIFFICULTY_NORMAL);
                if (bind && bind->save && bind->save->GetInstanceId() == instanceId)
                    sInstanceSaveMgr->PlayerUnbindInstance(guid, mapId, DUNGEON_DIFFICULTY_NORMAL, true, player);
            }
        }
        if (!later.empty())
        {
            std::lock_guard guard(registryLock);
            unbinds.insert(unbinds.end(), later.begin(), later.end());
        }
    }
};

// What a run counts: damage, healing, kills, deaths, resurrections.
class titan_firepit_unit : public UnitScript
{
public:
    titan_firepit_unit() : UnitScript("titan_firepit_unit", true, { UNITHOOK_ON_DAMAGE, UNITHOOK_ON_HEAL,
        UNITHOOK_ON_UNIT_DEATH, UNITHOOK_ON_AURA_APPLY, UNITHOOK_MODIFY_HEAL_RECEIVED }) { }

    // Necrotic: an enemy's melee hit (direct damage, never a spell's) on a Hero in a run.
    uint32 DealDamage(Unit* attacker, Unit* victim, uint32 damage, DamageEffectType type) override
    {
        if (type != DIRECT_DAMAGE || !damage || !attacker || !victim || !victim->IsPlayer() || !attacker->ToCreature()
            || attacker->IsControlledByPlayer())
            return damage;
        if (FirepitInstance* run = RunOf(victim->GetMap()))
            run->Necrotic(victim->ToPlayer());
        return damage;
    }

    void ModifyHealReceived(Unit* target, Unit* /*healer*/, uint32& heal, SpellInfo const* /*spell*/) override
    {
        if (target && heal && target->IsPlayer() && RunOf(target->GetMap()))
            FirepitInstance::NecroticHeal(target, heal);
    }

    // A stun or silence a creature put on a Hero some other way than its cast (a script's aura, a proc): gone at once
    // (its time run out: the next update takes it off). A control zone's own stays (landingControl).
    void OnAuraApply(Unit* unit, Aura* aura) override
    {
        if (landingControl || !unit || !aura || !unit->IsPlayer() || !RunOf(unit->GetMap()))
            return;
        Unit* caster = aura->GetCaster();
        if (!caster || !caster->ToCreature() || caster->IsControlledByPlayer())
            return;
        uint8 control = ControlOf(aura->GetSpellInfo());
        if (control == CONTROL_STUN || control == CONTROL_SILENCE)
            aura->SetDuration(0);
    }

    // Nothing in the Firepit drops anything (no items, no coin, no skinning): the end-of-run cache is its only loot.
    void OnUnitDeath(Unit* unit, Unit* /*killer*/) override
    {
        Creature* creature = unit ? unit->ToCreature() : nullptr;
        if (!creature || !RunOf(creature->GetMap()))
            return;
        creature->loot.clear();
        creature->RemoveDynamicFlag(UNIT_DYNFLAG_LOOTABLE);
        creature->RemoveUnitFlag(UNIT_FLAG_SKINNABLE);
    }

    void OnDamage(Unit* attacker, Unit* victim, uint32& damage) override
    {
        if (!attacker || !victim || !damage)
            return;
        FirepitInstance* run = RunOf(victim->GetMap());
        if (!run)
            return;
        if (Player* player = attacker->GetCharmerOrOwnerPlayerOrPlayerItself(); player && victim->ToCreature())
        {
            run->Unprotect(player);                 // a revived Hero's attack ends their protection
            run->MajorTaken(victim->ToCreature(), damage);
            run->Damage(player, damage);
        }
        if (Player* player = victim->ToPlayer(); player && attacker->ToCreature()
            && !attacker->GetCharmerOrOwnerPlayerOrPlayerItself())
        {
            if (run->IsProtected(player))
            {
                damage = 0;
                return;
            }
            run->Scorch(attacker->ToCreature(), player, damage);
            run->Commanded(damage);
            run->Marrowed(attacker->ToCreature(), damage);
            run->Taken(player, damage);
        }
    }

    void OnHeal(Unit* healer, Unit* receiver, uint32& gain) override
    {
        if (!healer || !receiver || !gain)
            return;
        if (FirepitInstance* run = RunOf(receiver->GetMap()))
            if (Player* player = healer->GetCharmerOrOwnerPlayerOrPlayerItself())
                run->Healed(player, gain);
    }
};

class titan_firepit_player : public PlayerScript
{
public:
    titan_firepit_player() : PlayerScript("titan_firepit_player", {
        PLAYERHOOK_ON_CREATURE_KILL,
        PLAYERHOOK_ON_CREATURE_KILLED_BY_PET,
        PLAYERHOOK_ON_PLAYER_KILLED_BY_CREATURE,
        PLAYERHOOK_ON_PLAYER_RESURRECT,
        PLAYERHOOK_CAN_REPOP_AT_GRAVEYARD,
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT
    }) { }

    // The group finder tab's requests (STATE, QUEUE, ACCEPT, DECLINE, LEAVE) and the eye's EXIT: to the world's
    // thread.
    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        std::lock_guard guard(registryLock);
        requests.emplace_back(player->GetGUID(), msg.substr(prefix.size()));
        return false;
    }

    void OnPlayerCreatureKill(Player* killer, Creature* killed) override
    {
        if (FirepitInstance* run = RunOf(killer->GetMap()))
            run->Killed(killer, killed);
    }

    void OnPlayerCreatureKilledByPet(Player* owner, Creature* killed) override
    {
        if (FirepitInstance* run = RunOf(owner->GetMap()))
            run->Killed(owner, killed);
    }

    void OnPlayerKilledByCreature(Creature* killer, Player* killed) override
    {
        if (FirepitInstance* run = RunOf(killed->GetMap()))
            run->KilledBy(killed, killer);
    }

    void OnPlayerResurrect(Player* player, float /*restorePercent*/, bool& /*applySickness*/) override
    {
        if (FirepitInstance* run = RunOf(player->GetMap()))
            run->Resurrected(player);
    }

    // The fallen stay where they fell (a ghost there): a battle resurrection can still reach them.
    bool OnPlayerCanRepopAtGraveyard(Player* player) override
    {
        FirepitInstance* run = RunOf(player->GetMap());
        return !run || run->Over();
    }
};

// The Firepit Keeper: outside, the way in, the leaderboard; inside, the way out.
class npc_titan_firepit_keeper : public CreatureScript
{
public:
    npc_titan_firepit_keeper() : CreatureScript("npc_titan_firepit_keeper") { }

    enum Actions : uint32
    {
        ACTION_ENTER = 1,
        ACTION_LEADERBOARD = 2,
        ACTION_LEAVE = 3,
    };

    bool OnGossipHello(Player* player, Creature* creature) override
    {
        ClearGossipMenuFor(player);
        if (RunOf(player->GetMap()))
            AddGossipItemFor(player, GOSSIP_ICON_TAXI, "Take me out of the Firepit.", GOSSIP_SENDER_MAIN, ACTION_LEAVE);
        else
        {
            AddGossipItemFor(player, GOSSIP_ICON_BATTLE, "Open the Firepit (the group finder).", GOSSIP_SENDER_MAIN,
                ACTION_ENTER);
            AddGossipItemFor(player, GOSSIP_ICON_CHAT, "Show me the leaderboard.", GOSSIP_SENDER_MAIN,
                ACTION_LEADERBOARD);
        }
        SendGossipMenuFor(player, DEFAULT_GOSSIP_MESSAGE, creature->GetGUID());
        return true;
    }

    bool OnGossipSelect(Player* player, Creature* /*creature*/, uint32 /*sender*/, uint32 action) override
    {
        CloseGossipMenuFor(player);
        switch (action)
        {
            case ACTION_ENTER:
                SendAddon(player, "OPEN");      // the group finder's Firepit tab: the queue
                break;
            case ACTION_LEADERBOARD:
                ShowLeaderboard(player);
                break;
            case ACTION_LEAVE:
                SendHome(player);
                break;
            default:
                break;
        }
        return true;
    }
};

// A Hero's spoils chest: theirs alone.
class go_titan_firepit_spoils : public GameObjectScript
{
public:
    go_titan_firepit_spoils() : GameObjectScript("go_titan_firepit_spoils") { }

    bool OnGossipHello(Player* player, GameObject* chest) override
    {
        FirepitInstance* run = RunOf(chest->GetMap());
        bool gone = false;
        std::vector<Spoil> items = run ? run->TakeSpoils(chest, player, gone) : std::vector<Spoil>();
        bool sparks = run && run->TakeSparks(chest, player, gone);
        if (items.empty())
        {
            if (!sparks)
                ChatHandler(player->GetSession()).SendSysMessage("Nothing in the chest is yours: no boss of a "
                    "spoils wave (every 15th, every 10th in the Depths) fell for you this run, or you took your spoils "
                    "already.");
            else if (gone)
            {
                chest->SetRespawnTime(0);
                chest->Delete();
            }
            return true;
        }
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        bool mailed = false;
        ChatHandler chat(player->GetSession());
        for (Spoil const& spoil : items)
        {
            if (ItemTemplate const* proto = sObjectMgr->GetItemTemplate(spoil.entry))
                chat.PSendSysMessage("|cffff7f2aThe Firepit:|r {}{} (item level {}).",
                    spoil.titanforged ? "|cffffcc33Titanforged|r " : "", proto->Name1, proto->ItemLevel);
            auto modify = [&spoil](Item* item)
            {
                for (std::size_t i = 0; i < spoil.modifiers.size() && i < std::size(MODIFIER_SLOTS); ++i)
                    item->SetEnchantment(MODIFIER_SLOTS[i], spoil.modifiers[i], 0, 0);
            };
            for (uint32 modifier : spoil.modifiers)
                if (SpellItemEnchantmentEntry const* enchant = sSpellItemEnchantmentStore.LookupEntry(modifier))
                    chat.PSendSysMessage("|cffff7f2a  +|r {}", enchant->description[0]);
            ItemPosCountVec dest;
            if (player->CanStoreNewItem(NULL_BAG, NULL_SLOT, dest, spoil.entry, 1) == EQUIP_ERR_OK)
                if (Item* item = player->StoreNewItem(dest, spoil.entry, true, spoil.randomPropertyId))
                {
                    modify(item);
                    player->SendNewItem(item, 1, true, false);
                    continue;
                }
            if (Item* item = Item::CreateItem(spoil.entry, 1, player, false, uint32(spoil.randomPropertyId)))
            {
                modify(item);
                item->SaveToDB(trans);
                MailDraft("Spoils of the Firepit", "Your bags were full; the Firepit's spoils came here.")
                    .AddItem(item)
                    .SendMailTo(trans, player, MailSender(MAIL_CREATURE, NPC_KEEPER), MAIL_CHECK_MASK_COPIED);
                mailed = true;
            }
        }
        CharacterDatabase.CommitTransaction(trans);
        if (mailed)
            ChatHandler(player->GetSession()).SendSysMessage("Your bags were full: the rest of your spoils are in "
                "your mailbox.");
        if (gone)
        {
            chest->SetRespawnTime(0);
            chest->Delete();
        }
        return true;
    }
};

using namespace Acore::ChatCommands;

// .firepit [wave] or .firepit start [wave] (the GM's group, wherever they are, into a fresh run from that wave),
// .firepit next, .firepit stop, .firepit rewards (every Firepit title and cosmetic, to the GM or the player they
// target, without the achievements: to test them), .firepit resetrewards (takes back those whose achievement they
// lack). Gear for a player is .gear (titan_gear_command below; it replaced .firepit gear and .firepit tierset).
class titan_firepit_commands : public CommandScript
{
public:
    titan_firepit_commands() : CommandScript("titan_firepit_commands") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable firepit =
        {
            { "start", HandleStart, SEC_GAMEMASTER, Console::No },
            { "next", HandleNext, SEC_GAMEMASTER, Console::No },
            { "stop", HandleStop, SEC_GAMEMASTER, Console::No },
            { "rewards", HandleRewards, SEC_GAMEMASTER, Console::No },
            { "resetrewards", HandleResetRewards, SEC_GAMEMASTER, Console::No },
            { "", HandleStart, SEC_GAMEMASTER, Console::No },      // .firepit 105: the same as .firepit start 105
        };
        static ChatCommandTable commandTable =
        {
            { "firepit", firepit },
        };
        return commandTable;
    }

    static bool HandleStart(ChatHandler* handler, Optional<uint32> wave)
    {
        std::string why;
        if (!StartRun(handler->GetSession()->GetPlayer(), wave.value_or(1), true, why))
            handler->SendSysMessage(why);
        return true;
    }

    static bool HandleRewards(ChatHandler* handler)
    {
        Player* player = handler->getSelectedPlayerOrSelf();
        if (!player)
        {
            handler->SendSysMessage("No player selected.");
            return true;
        }
        uint32 given = FirepitAchievements::GiveAllRewards(player);
        handler->SendSysMessage(player->GetName() + ": " + std::to_string(given) + " Firepit rewards given (9 titles, "
            "6 cosmetics in the General tab; already known ones skipped).");
        return true;
    }

    static bool HandleResetRewards(ChatHandler* handler)
    {
        Player* player = handler->getSelectedPlayerOrSelf();
        if (!player)
        {
            handler->SendSysMessage("No player selected.");
            return true;
        }
        uint32 taken = FirepitAchievements::TakeUnearnedRewards(player);
        handler->SendSysMessage(player->GetName() + ": " + std::to_string(taken)
            + " Firepit rewards taken back (those whose achievement they have not earned).");
        return true;
    }

    static bool HandleNext(ChatHandler* handler)
    {
        FirepitInstance* run = RunOf(handler->GetSession()->GetPlayer()->GetMap());
        if (!run)
        {
            handler->SendSysMessage("You are not in the Firepit.");
            return true;
        }
        run->SkipWave();
        return true;
    }

    // A set for the mix: its armor (cloth, leather, mail or plate), the cloak, neck, two rings, two trinkets and the
    // mix's weapons, at the tier of the item level (the highest, 180, without one), Tier 2's stats past 120, two
    // sockets each (a random layout), Titanforged if asked (a random stat boosted, three sockets).
    static bool HandleStop(ChatHandler* handler)
    {
        FirepitInstance* run = RunOf(handler->GetSession()->GetPlayer()->GetMap());
        if (!run)
        {
            handler->SendSysMessage("You are not in the Firepit.");
            return true;
        }
        run->Stop();
        return true;
    }
};

// Flame Wave (party tactics): its cast done, every Hero in the run burns (an interrupt or a stun stops it first).
class spell_titan_firepit_flame_wave : public SpellScript
{
    PrepareSpellScript(spell_titan_firepit_flame_wave);

    void HandleDummy(SpellEffIndex /*effIndex*/)
    {
        if (Unit* caster = GetCaster())
            if (FirepitInstance* run = RunOf(caster->GetMap()))
                run->FlameWave(caster);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_firepit_flame_wave::HandleDummy, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// Onyxia's Broodguards (wave 105): Flame Cleave's cast done strikes its wedge.
class spell_titan_firepit_flame_cleave : public SpellScript
{
    PrepareSpellScript(spell_titan_firepit_flame_cleave);

    void HandleDummy(SpellEffIndex /*effIndex*/)
    {
        if (Unit* caster = GetCaster())
            if (FirepitInstance* run = RunOf(caster->GetMap()))
                run->CleaveDone(caster);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_firepit_flame_cleave::HandleDummy, EFFECT_0,
            SPELL_EFFECT_DUMMY);
    }
};

// Heigan's Plague Attendants (wave 130): Spoil the Floor's cast done leaves a puddle under its target.
class spell_titan_firepit_spoil : public SpellScript
{
    PrepareSpellScript(spell_titan_firepit_spoil);

    void HandleDummy(SpellEffIndex /*effIndex*/)
    {
        if (Unit* caster = GetCaster())
            if (FirepitInstance* run = RunOf(caster->GetMap()))
                run->SpoilDone(caster);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(spell_titan_firepit_spoil::HandleDummy, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// The roster's stuns, silences and interrupts at Heroes: laid on the floor instead (FirepitInstance::ControlCast).
class titan_firepit_control : public AllSpellScript
{
public:
    titan_firepit_control() : AllSpellScript("titan_firepit_control", { ALLSPELLHOOK_CAN_PREPARE }) { }

    bool CanPrepare(Spell* spell, SpellCastTargets const* /*targets*/, AuraEffect const* /*triggeredByAura*/) override
    {
        Creature* caster = spell->GetCaster() ? spell->GetCaster()->ToCreature() : nullptr;
        if (!caster || caster->IsControlledByPlayer())
            return true;
        FirepitInstance* run = RunOf(caster->GetMap());
        return !run || !run->ControlCast(caster, spell);
    }
};

// .gear <role> [1h|2h|mh] [item level] [titan] [affixed] [tier] (any player, for themselves; the words after the role
// in any order; it replaced .firepit gear and .firepit tierset): a whole Fireforged set for the role: its armor
// (melee and tank plate, ranged mail, caster and healer cloth), cloak, neck, two rings, two trinkets and weapons, at
// item level 180 unless given (12-180; past 120 with Tier II stats), sockets as a drop's. The weapons by the style:
// 1h two one-handers, 2h two two-handers (for Titan's Grip), mh a main hand and an off hand (a shield, or for
// casters and healers a tome); without one, the role's usual (melee, ranged, caster 2h; tank, healer mh). Ranged
// also gets a longbow, casters and healers a wand. titan: Titanforged; affixed: every piece a bonus effect and a
// minor one (the role's pool); tier: the armor is the role's Firepit Tier II set instead (melee Bloodied Contender,
// tank Unbreaking Guard, caster Brilliant Scholar, healer Unyielding Medic, ranged Trained Sniper), its pieces with
// effects as a dropped one's. The stat mixes' own names (tiger, monkey, hunt, eagle, elder, owl, sorcerer, bear,
// champion) still work, each as its role with its own stats.
class titan_gear_command : public CommandScript
{
public:
    titan_gear_command() : CommandScript("titan_gear_command") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable commandTable =
        {
            { "gear", HandleGear, SEC_PLAYER, Console::No },
        };
        return commandTable;
    }

    enum Style : uint8 { STYLE_1H, STYLE_2H, STYLE_MH };
    enum Arms : uint8 { ARMS_BLADE, ARMS_DAGGER, ARMS_HUNT, ARMS_CASTER };

    // Gives the item; false once the bags are full. Affixed: a bonus effect then a minor one, the role's pool.
    static bool Give(ChatHandler* handler, Player* player, uint32 entry, int32 suffix, bool affixed, uint8 role,
        bool caster, uint32 tier, FirepitGear::Mix stats, uint32& given)
    {
        using namespace FirepitGear;
        ItemPosCountVec dest;
        if (player->CanStoreNewItem(NULL_BAG, NULL_SLOT, dest, entry, 1) != EQUIP_ERR_OK)
        {
            handler->SendSysMessage("Your bags are full.");
            return false;
        }
        Item* item = player->StoreNewItem(dest, entry, true, suffix);
        if (!item)
            return true;
        if (affixed)
        {
            std::size_t slot = 0;
            int32 major = -1;
            uint8 skip = SteadyStatsOf(stats);
            if (uint32 enchant = Fireforged::RollEffect(player, role, caster, tier, false, -1, skip))
            {
                item->SetEnchantment(MODIFIER_SLOTS[slot++], enchant, 0, 0);
                major = Fireforged::EffectOfEnchant(enchant);
                skip |= Fireforged::SteadyStatOf(major);
            }
            if (uint32 enchant = Fireforged::RollEffect(player, role, caster, tier, true, major, skip))
                item->SetEnchantment(MODIFIER_SLOTS[slot], enchant, 0, 0);
        }
        player->SendNewItem(item, 1, true, false);
        ++given;
        return true;
    }

    static bool HandleGear(ChatHandler* handler, std::string roleName, Optional<std::string> a,
        Optional<std::string> b, Optional<std::string> c, Optional<std::string> d, Optional<std::string> e)
    {
        using namespace FirepitGear;
        using W = Wildcard::Role;
        struct Kit
        {
            char const* Name;
            char const* Role;                           // as shown
            Mix Stats;
            uint8 Armor;
            Arms Weapons;
            Style Usual;
            W PoolRole;                                 // the effects' pool
            bool Caster;
            TierSet Set;
        };
        static std::array<Kit, 14> const KITS = { {
            { "melee", "melee", MIX_TIGER, 4, ARMS_BLADE, STYLE_2H, W::ROLE_MELEE, false, SET_BLOODIED_CONTENDER },
            { "tiger", "melee", MIX_TIGER, 4, ARMS_BLADE, STYLE_2H, W::ROLE_MELEE, false, SET_BLOODIED_CONTENDER },
            { "monkey", "melee", MIX_MONKEY, 2, ARMS_DAGGER, STYLE_1H, W::ROLE_MELEE, false,
              SET_BLOODIED_CONTENDER },
            { "tank", "tank", MIX_CHAMPION, 4, ARMS_BLADE, STYLE_MH, W::ROLE_TANK, false, SET_UNBREAKING_GUARD },
            { "champion", "tank", MIX_CHAMPION, 4, ARMS_BLADE, STYLE_MH, W::ROLE_TANK, false, SET_UNBREAKING_GUARD },
            { "bear", "tank", MIX_BEAR, 4, ARMS_BLADE, STYLE_MH, W::ROLE_TANK, false, SET_UNBREAKING_GUARD },
            { "ranged", "ranged", MIX_HUNT, 3, ARMS_HUNT, STYLE_2H, W::ROLE_RANGED, false, SET_TRAINED_SNIPER },
            { "hunt", "ranged", MIX_HUNT, 3, ARMS_HUNT, STYLE_2H, W::ROLE_RANGED, false, SET_TRAINED_SNIPER },
            { "caster", "caster", MIX_SORCERER, 1, ARMS_CASTER, STYLE_2H, W::ROLE_RANGED, true,
              SET_BRILLIANT_SCHOLAR },
            { "sorcerer", "caster", MIX_SORCERER, 1, ARMS_CASTER, STYLE_2H, W::ROLE_RANGED, true,
              SET_BRILLIANT_SCHOLAR },
            { "eagle", "caster", MIX_EAGLE, 3, ARMS_CASTER, STYLE_2H, W::ROLE_RANGED, true, SET_BRILLIANT_SCHOLAR },
            { "healer", "healer", MIX_OWL, 1, ARMS_CASTER, STYLE_MH, W::ROLE_HEALER, true, SET_UNYIELDING_MEDIC },
            { "owl", "healer", MIX_OWL, 1, ARMS_CASTER, STYLE_MH, W::ROLE_HEALER, true, SET_UNYIELDING_MEDIC },
            { "elder", "healer", MIX_ELDER, 3, ARMS_CASTER, STYLE_MH, W::ROLE_HEALER, true, SET_UNYIELDING_MEDIC },
        } };
        // The weapons and the jewelry, by their place in PIECES (tools/scaling/scaled_gear.py OTHERS).
        enum : uint8 { CLOAK = 32, NECK, RING, TRINKET, BULWARK, TOME, BLADE, MACE, AXE, DAGGER, CLAW, GREATSWORD,
            MAUL, GREATAXE, STAFF, HALBERD, LONGBOW, RIFLE, WAND };
        static_assert(PIECES[CLOAK].InventoryType == INVTYPE_CLOAK && PIECES[NECK].InventoryType == INVTYPE_NECK);
        static_assert(PIECES[BULWARK].InventoryType == INVTYPE_SHIELD);
        static_assert(PIECES[TOME].InventoryType == INVTYPE_HOLDABLE);
        static_assert(PIECES[LONGBOW].SubClass == ITEM_SUBCLASS_WEAPON_BOW);
        static_assert(PIECES[WAND].SubClass == ITEM_SUBCLASS_WEAPON_WAND);
        // Each family's weapons: one-hander, two-hander, off hand, ranged (none: 0xFF).
        struct Family { uint8 One, Two, Off, Ranged; };
        static std::array<Family, 4> const FAMILIES = { {
            { BLADE, GREATSWORD, BULWARK, 0xFF },       // ARMS_BLADE
            { DAGGER, GREATSWORD, BULWARK, 0xFF },      // ARMS_DAGGER
            { BLADE, HALBERD, BULWARK, LONGBOW },       // ARMS_HUNT
            { MACE, STAFF, TOME, WAND },                // ARMS_CASTER
        } };

        auto usage = [handler]()
        {
            handler->SendSysMessage("Usage: .gear <melee|ranged|caster|healer|tank> [1h|2h|mh] [item level 12-180] "
                "[titan] [affixed] [tier]. 1h: two one-handers; 2h: two two-handers (Titan's Grip); mh: a main hand "
                "and an off hand. tier: the role's Tier II set as the armor.");
        };
        std::transform(roleName.begin(), roleName.end(), roleName.begin(), ::tolower);
        Kit const* kit = nullptr;
        for (Kit const& each : KITS)
            if (roleName == each.Name)
                kit = &each;
        if (!kit)
        {
            usage();
            return true;
        }
        Style style = kit->Usual;
        uint32 level = MAX_ITEM_LEVEL;
        bool titan = false, affixed = false, tierSet = false;
        for (Optional<std::string> word : { a, b, c, d, e })
        {
            if (!word)
                continue;
            std::transform(word->begin(), word->end(), word->begin(), ::tolower);
            if (*word == "1h")
                style = STYLE_1H;
            else if (*word == "2h")
                style = STYLE_2H;
            else if (*word == "mh" || *word == "mhoh" || *word == "oh")
                style = STYLE_MH;
            else if (*word == "titan" || *word == "titanforged")
                titan = true;
            else if (*word == "affixed" || *word == "affix")
                affixed = true;
            else if (*word == "tier" || *word == "tierset" || *word == "set")
                tierSet = true;
            else if (!word->empty() && word->size() <= 3 && std::all_of(word->begin(), word->end(), ::isdigit))
                level = uint32(std::stoul(*word));
            else
            {
                handler->PSendSysMessage("Unknown word '{}'.", *word);
                usage();
                return true;
            }
        }
        level = std::clamp<uint32>(level, FIRST_ITEM_LEVEL, MAX_ITEM_LEVEL);
        uint32 const tier = (level - FIRST_ITEM_LEVEL) / ITEM_LEVEL_STEP;
        bool const tier2 = level > TIER1_MAX_ITEM_LEVEL;
        int32 const suffix = SuffixOf(kit->Stats, tier2, titan);
        Family const& family = FAMILIES[kit->Weapons];

        std::vector<uint8> pieces;
        if (!tierSet)
            for (uint8 i = 0; i < std::size(PIECES); ++i)
                if (PIECES[i].ArmorType == kit->Armor)
                    pieces.push_back(i);
        pieces.insert(pieces.end(), { CLOAK, NECK, RING, RING, TRINKET, TRINKET });
        switch (style)
        {
            case STYLE_1H: pieces.insert(pieces.end(), { family.One, family.One }); break;
            case STYLE_2H: pieces.insert(pieces.end(), { family.Two, family.Two }); break;
            case STYLE_MH: pieces.insert(pieces.end(), { family.One, family.Off }); break;
        }
        if (family.Ranged != 0xFF)
            pieces.push_back(family.Ranged);

        Player* player = handler->GetSession()->GetPlayer();
        uint32 given = 0;
        bool room = true;
        // The tier set's 8 pieces first (with effects, as dropped ones; its own Tier II stats).
        if (tierSet)
            for (uint32 slot = 0; slot < SET_PIECES && room; ++slot)
            {
                uint32 entry = SetEntryOf(uint32(kit->Set), slot, tier, LayoutFor(RollSockets(false)));
                if (!sObjectMgr->GetItemTemplate(entry))
                    continue;
                room = Give(handler, player, entry, -int32(TIER2_SUFFIX[kit->Stats]), true, uint8(kit->PoolRole),
                    kit->Caster, tier, kit->Stats, given);
            }
        for (uint8 index : pieces)
        {
            if (!room)
                break;
            uint32 const entry = EntryOf(PIECES[index], tier, LayoutFor(RollSockets(titan)));     // as a drop's
            room = Give(handler, player, entry, suffix, affixed, uint8(kit->PoolRole), kit->Caster, tier, kit->Stats,
                given);
        }
        static char const* const STYLES[] = { "two one-handers", "two two-handers", "main hand and off hand" };
        handler->PSendSysMessage("Gave {} {}{} pieces{}{} ({}), item level {}.", given, titan ? "Titanforged " : "",
            kit->Role, tierSet ? std::string(", the armor ") + SET_NAMES[kit->Set] : std::string(),
            affixed ? ", with effects" : "", STYLES[style], FIRST_ITEM_LEVEL + tier * ITEM_LEVEL_STEP);
        return true;
    }
};

void AddSC_firepit()
{
    RegisterSpellScript(spell_titan_firepit_flame_wave);
    RegisterSpellScript(spell_titan_firepit_flame_cleave);
    RegisterSpellScript(spell_titan_firepit_spoil);
    new titan_firepit_map();
    new titan_firepit_world();
    new titan_firepit_gear();
    new titan_firepit_unit();
    new titan_firepit_control();
    new titan_firepit_player();
    new npc_titan_firepit_keeper();
    new go_titan_firepit_spoils();
    new titan_firepit_commands();
    new titan_gear_command();
}
