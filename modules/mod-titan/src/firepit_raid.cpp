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
#include "Chat.h"
#include "CommandScript.h"
#include "Creature.h"
#include "GameObject.h"
#include "Group.h"
#include "InstanceSaveMgr.h"
#include "Log.h"
#include "Map.h"
#include "MapMgr.h"
#include "ObjectAccessor.h"
#include "Player.h"
#include "Random.h"
#include "ScriptMgr.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringFormat.h"
#include "TemporarySummon.h"
#include "WorldPacket.h"
#include "Containers.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <mutex>
#include <unordered_map>
#include <vector>

// The Firepit's test raid (.fpraid, GM): the GM's whole party or raid (up to 40; the fallen brought back, everyone out
// of combat, out of any instance or flight; only those offline, in a battleground or already teleporting left behind)
// taken into a fresh Icecrown Citadel 10 (normal) of its own, straight into Lord Marrowgar's room, whatever their
// level (the map's own entry rules aside: the core's InstanceOverride::Destination sends them to it and its
// MaxPlayers lets them all in, through firepit.cpp's). Only Marrowgar is there: the hallway's
// trash is gone, his room's ice walls stay shut, and the run ends with him (60 sec after he dies or the group wipes,
// everyone is sent back where they stood, alive; a Hero who releases their spirit at once). Nothing drops, no
// experience; each .fpraid is a new instance.
//
// The raid is scaled as a dungeon is (dungeon_scaling.cpp: the group's lowest level, its damage passes), then by
// the test's: his health set outright, BOSS_HEALTH (150 million) for a full 10, times .fpraid's health (1 unless
// given), by the group's size (GroupShare: more than 10, more); all of the raid's damage DAMAGE_DEFAULT times (or .fpraid's). His spells
// are not capped (dungeon_scaling's SpellCap), and his own (Bone Storm, Coldflame) not cut by his damage modifier
// (only Saber Lash, a weapon's).
//
// Over the core's fight (boss_lord_marrowgar.cpp, untouched), supercharged:
// - Bone Spike Barrage: another Bone Spike Graveyard every 12 sec, Bone Storm or not;
// - Coldflame Nova: every 25 sec (not in Bone Storm), 2 sec after his warning, eight lines of Coldflame from him;
// - Storm Surge: in Bone Storm, every 5 sec four more lines from where he is, turned from his own;
// - Bone Shrapnel: every 16 sec three Heroes (never his target) under a 6 yard circle, 3 sec: 45% of the health of
//   everyone in it;
// - Splintering Spikes: a Bone Spike broken bursts 3 sec later, 8 yards about it: 35%;
// - Splintered Fury: at 75%, 50% and 25% health his damage 15% more (each time), and a Bone Quake: 4 sec to get
//   within 16 yards of where he stands (the safe circle) or take 75%, then a Coldflame Nova from him;
// - Death Throes: under 20%, Bone Shrapnel every 8 sec on five.
// The lockdowns (none within 8 sec of another; one due then waits 5 sec):
// - Bone Prison: every 40 sec two Heroes (never his target) entombed in ice (stunned), the tomb 0.4% of his health:
//   broken within 10 sec, or it shatters: 40% to everyone, 80% to the one inside;
// - Marrow Shackles: every 35 sec a 12 yard circle about him; 1.5 sec later everyone is rooted (3 sec), and 1.5 sec
//   after that it blasts: 70% to everyone in it but his target;
// - Grip of the Ossuary: every 60 sec (40 in Bonelord Ascendant) everyone pulled to him, and 1.5 sec later an 8 sec
//   Bone Storm where he stands: run.
// The rest:
// - Bone Chains: every 60 sec Heroes chained in pairs for 15 sec: 8% a second to both while over 12 yards apart;
// - Ossuary Collapse: every 30 sec 35% to everyone and a stack of Brittle Bones (10% more damage taken from all of
//   this, the core's own spells too; 8 stacks at most, never gone: the fight's soft enrage);
// - Closing Grave: every 75 sec a safe circle about the room's middle, shrinking from 55 to 25 yards over 15 sec, held
//   for 15 more: 10% a second outside it;
// - Femur Sweep: every 50 sec, for 10 sec, two lines of Coldflame from him every 1.25 sec, turning;
// - Soul Splinter: every 45 sec a 5 yard soak circle under two Heroes, 4 sec: three or more in one share it (25%
//   each), fewer and it bursts (25% to those in it, 40% to everyone else);
// - Bonelord Ascendant (50%): two Ancient Skeletal Soldiers (3% of his health each) join, the grave never fully
//   opens again (45 yards at most, for the rest of the fight), and Grip comes every 40 sec.
// The shares grow with the damage multiplier (over its default) and his fury, never past 95% (Brittle Bones on top).
//
// The raid's boss mods (Emberforge_BossMods, client-patch/AddOns): timer bars for what is coming and a warning on
// screen as it comes, sent to each Hero as addon messages (EFBM, fields split by "~"): "B~id~ms~label~icon" (a
// bar), "X~id" (a bar cancelled), "W~text~colour" (a warning), "E" (all bars cleared).
namespace
{
    constexpr uint32 MAP_ICC = 631;
    constexpr uint32 NPC_MARROWGAR = 36612;
    constexpr uint32 NPC_BONE_SPIKES[] = { 36619, 38711, 38712 };
    constexpr uint32 GO_ICEWALLS[] = { 201910, 201911 };     // his room's way on (opened as he dies)
    constexpr uint8 FULL_GROUP = 10;                // his health is BOSS_HEALTH for this many
    constexpr uint8 MOST_PLAYERS = 40;              // a whole raid group (the instance lets them all in)
    constexpr float BOSS_HEALTH = 150000000.0f;     // his, a full 10's (whatever their level)
    constexpr float HEALTH_DEFAULT = 1.0f, DAMAGE_DEFAULT = 1.5f;
    constexpr float MELEE_HIT = 5000.0f;            // his swing before armor, at DAMAGE_DEFAULT (whatever their level)
    constexpr float MELEE_SPREAD = 0.05f;           // each swing within this much of it
    constexpr float MULTIPLIER_LEAST = 0.01f, MULTIPLIER_MOST = 20.0f;
    constexpr char const* DATA_KEY = "titan_fpraid";
    constexpr char const* ADDON_PREFIX = "EFBM";

    // His room: west of its gate (his own script's line), the group set down inside it facing him.
    constexpr float GATE_X = -337.0f;
    Position const ARRIVAL(-352.0f, 2211.0f, 42.6f, float(M_PI));
    constexpr float ARRIVAL_SPREAD = 2.5f;
    constexpr uint8 ARRIVAL_ROW = 5;
    Position const ROOM_MIDDLE(-405.0f, 2211.0f, 42.1f, 0.0f);
    constexpr float ROOM_FLOOR_Z = 42.08f, ROOM_FLOOR_SLACK = 1.5f;     // his spawn's height

    constexpr uint32 RETURN_MS = 60000;         // after the kill or the wipe
    constexpr uint32 IDLE_MS = 20 * 60000;      // no pull this long: everyone home

    // The core's spells he casts for us.
    constexpr uint32 SPELL_BONE_SPIKE_GRAVEYARD = 69057;
    constexpr uint32 SPELL_BONE_STORM = 69076;
    constexpr uint32 SPELL_COLDFLAME_LINE = 72701;      // 72701-72704: a Coldflame summoned at a point, off his facing
    constexpr uint32 SPELL_LOG_SHRAPNEL = 69062;        // the combat log's names: Impale
    constexpr uint32 SPELL_LOG_QUAKE = 69075;           // Bone Storm
    constexpr uint32 SPELL_EXPLOSION = 60081, SPELL_DUST_BLAST = 63360;
    constexpr uint32 SPELL_SHAKE_SMALL = 47533, SPELL_SHAKE_MEDIUM = 44762;
    constexpr uint32 NPC_ERUPTION = 910141;             // titan_firepit.sql: invisible, a look's source

    // Ours (client-patch/patch_runes.py; titan_demon_hunter_spells.sql's spell_dbc for the server).
    constexpr uint32 SPELL_BONE_CHAINS = 93474;         // the debuff (and its damage's name)
    constexpr uint32 SPELL_BRITTLE_BONES = 93475;       // 10% more damage taken a stack, 8 at most
    constexpr uint32 SPELL_MARROW_SHACKLES = 93476;     // rooted, 3 sec
    constexpr uint32 SPELL_BONE_PRISON = 93477;         // stunned, until freed
    constexpr uint32 SPELL_LOG_COLLAPSE = 93478, SPELL_LOG_GRAVE = 93479;
    constexpr uint32 SPELL_LOG_SOUL_SPLINTER = 93446, SPELL_LOG_SHATTER = 93447, SPELL_LOG_MARROW = 93448;

    // The core's creatures and objects we borrow: Sindragosa's Ice Tomb (its AI idle unless told whom it holds) and
    // its ice; the Ancient Skeletal Soldier of the citadel's halls.
    constexpr uint32 NPC_ICE_TOMB = 36980, GO_ICE_BLOCK = 201722;
    constexpr uint32 NPC_SKELETAL_SOLDIER = 37012;

    // The Firepit's floor indicators (titan_firepit.sql; firepit.cpp's Telegraph, the same objects): each shape's
    // outline in a colour, a texture over it, and its timer growing to the edge over one of TIMER_WIND_UPS_MS (the
    // longest that fits the warning, laid when that much is left). Danger: get out. Safe: stand here. Soak: share it.
    // Arcane: something special. Frost: ice. The long red lines are one model each, 33 lengths (6 to 70 half-widths).
    enum Decal : uint8
    {
        DECAL_CIRCLE, DECAL_RING, DECAL_CONE90, DECAL_CONE180, DECAL_CONE180_LARGE, DECAL_CONE120_LARGE,
        DECAL_LINE_MID, DECAL_LINE_CAP,
    };
    enum Colour : uint8
    {
        COLOUR_DANGER, COLOUR_SAFE, COLOUR_STUN, COLOUR_INTERRUPT, COLOUR_ARCANE, COLOUR_SILENCE,     // firepit.cpp's
    };
    enum Style : int8
    {
        STYLE_PLAIN, STYLE_RUNIC, STYLE_CRACKED, STYLE_HAZARD, STYLE_SWIRL,
    };
    constexpr uint32 GO_DECAL_FIRST = 910160, DECALS_A_COLOUR = 16, DECAL_SHAPES = 8;
    constexpr uint32 GO_STYLE_FIRST = 910256, STYLE_OBJECTS = 48;
    constexpr uint32 GO_TIMER_FIRST = 910450, TIMER_OBJECTS = 48;
    constexpr uint32 GO_LINE_FIRST = 911000, GO_LINE_STYLE_FIRST = 911050, GO_LINE_TIMER_FIRST = 911200;
    constexpr uint32 LINE_LENGTHS = 33;
    constexpr float LINE_SHORTEST = 6.0f, LINE_STEP = 2.0f;
    constexpr std::array<uint32, 11> TIMER_WIND_UPS_MS = { 1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000,
        10000, 12000 };
    constexpr uint32 TIMER_SLACK_MS = 50;
    constexpr float DECAL_LIFT = 0.15f;

    // His room as the lines are cut to it: west of the gate, within the round hall or its square middle.
    Position const ROOM_ROUND(-428.0f, 2211.0f, 42.1f, 0.0f);
    constexpr float ROOM_RADIUS = 95.0f;
    constexpr float ROOM_WEST = -430.0f, ROOM_SOUTH = 2110.0f, ROOM_NORTH = 2310.0f;

    // Coldflame warned: a line 2.5 yards either side from where it starts, as far as the room goes.
    constexpr float COLDFLAME_WIDTH = 2.5f, COLDFLAME_LENGTH = 90.0f, COLDFLAME_START = 2.5f;
    constexpr uint32 SURGE_WARNING_MS = 1500, QUAKE_NOVA_MS = 1500;
    constexpr float GRIP_STORM_RADIUS = 10.0f, PRISON_MARK_RADIUS = 3.0f, CHAINS_MARK_RADIUS = 1.5f;

    constexpr uint32 SPIKE_EVERY_MS = 12000;
    constexpr uint32 NOVA_EVERY_MS = 25000, NOVA_WARNING_MS = 2000;
    constexpr uint32 SURGE_EVERY_MS = 5000;
    constexpr uint32 SHRAPNEL_EVERY_MS = 16000, SHRAPNEL_THROES_MS = 8000;
    constexpr uint8 SHRAPNEL_TARGETS = 3, SHRAPNEL_THROES_TARGETS = 5;
    constexpr float SHRAPNEL_RADIUS = 6.0f, SHRAPNEL_SHARE = 0.45f;
    constexpr uint32 SHRAPNEL_MS = 3000;
    constexpr float SPLINTER_RADIUS = 8.0f, SPLINTER_SHARE = 0.35f;
    constexpr uint32 SPLINTER_MS = 3000;
    constexpr float QUAKE_SAFE_RADIUS = 16.0f, QUAKE_SHARE = 0.75f;
    constexpr uint32 QUAKE_MS = 4000;
    constexpr uint8 FURY_THRESHOLDS[] = { 75, 50, 25 };
    constexpr float FURY_DAMAGE = 0.15f;
    constexpr uint8 THROES_BELOW = 20;
    constexpr float SHARE_MOST = 0.95f;

    constexpr uint32 LOCKDOWN_GAP_MS = 8000, LOCKDOWN_DELAY_MS = 5000;
    constexpr uint32 PRISON_FIRST_MS = 20000, PRISON_EVERY_MS = 40000, PRISON_MS = 10000;
    constexpr uint8 PRISON_TARGETS = 2;
    constexpr float PRISON_TOMB_HEALTH = 0.004f, PRISON_SHATTER_SHARE = 0.40f, PRISON_INSIDE_SHARE = 0.80f;
    constexpr uint32 SHACKLES_FIRST_MS = 28000, SHACKLES_EVERY_MS = 35000, SHACKLES_ROOT_MS = 1500;
    constexpr uint32 SHACKLES_MS = 3000;
    constexpr float SHACKLES_RADIUS = 12.0f, SHACKLES_SHARE = 0.70f;
    constexpr uint32 GRIP_FIRST_MS = 55000, GRIP_EVERY_MS = 60000, GRIP_ASCENDANT_MS = 40000;
    constexpr uint32 GRIP_STORM_AFTER_MS = 1500, GRIP_STORM_MS = 8000;
    constexpr uint32 CHAINS_FIRST_MS = 10000, CHAINS_EVERY_MS = 60000, CHAINS_MS = 15000;
    constexpr float CHAINS_RANGE = 12.0f, CHAINS_SHARE = 0.08f;
    constexpr uint32 COLLAPSE_FIRST_MS = 15000, COLLAPSE_EVERY_MS = 30000;
    constexpr float COLLAPSE_SHARE = 0.35f;
    constexpr uint8 BRITTLE_MOST = 8;
    constexpr uint32 GRAVE_FIRST_MS = 65000, GRAVE_EVERY_MS = 75000, GRAVE_SHRINK_MS = 15000, GRAVE_MS = 30000;
    constexpr float GRAVE_WIDEST = 55.0f, GRAVE_NARROWEST = 25.0f, GRAVE_ASCENDANT = 45.0f, GRAVE_SHARE = 0.10f;
    constexpr uint32 SWEEP_FIRST_MS = 38000, SWEEP_EVERY_MS = 50000, SWEEP_MS = 10000, SWEEP_STEP_MS = 1250;
    constexpr float SWEEP_TURN = 0.45f;
    constexpr uint32 SOAK_FIRST_MS = 33000, SOAK_EVERY_MS = 45000, SOAK_MS = 4000;
    constexpr uint8 SOAK_CIRCLES = 2, SOAK_ENOUGH = 3;
    constexpr float SOAK_RADIUS = 5.0f, SOAK_SHARE = 0.25f, SOAK_BURST_SHARE = 0.40f;
    constexpr uint8 ASCENDANT_BELOW = 50;
    constexpr float SOLDIER_HEALTH = 0.10f;          // a tenth of his: a threat, as every boss's add
    constexpr uint32 TICK_MS = 1000;
    constexpr uint32 STORM_FIRST_MS = 50000, STORM_EVERY_MS = 92500;   // the core's: its warning, then 3 sec on
    constexpr uint32 BERSERK_MS = 10 * 60000;

    // The boss mods' bars: id, label, icon.
    struct BarKind
    {
        char const* id;
        char const* label;
        char const* icon;
    };

    BarKind const BAR_STORM { "storm", "Bone Storm", "Ability_Whirlwind" };
    BarKind const BAR_PRISON { "prison", "Bone Prison", "Spell_Frost_Glacier" };
    BarKind const BAR_SHACKLES { "shackles", "Marrow Shackles", "Spell_Frost_FrostNova" };
    BarKind const BAR_GRIP { "grip", "Grip of the Ossuary", "Spell_DeathKnight_Strangulate" };
    BarKind const BAR_CHAINS { "chains", "Bone Chains", "Spell_Shadow_ShadowWordDominate" };
    BarKind const BAR_COLLAPSE { "collapse", "Ossuary Collapse", "Ability_Warrior_Shockwave" };
    BarKind const BAR_GRAVE { "grave", "Closing Grave", "Spell_Frost_ArcticWinds" };
    BarKind const BAR_SWEEP { "sweep", "Femur Sweep", "Spell_Fire_BlueFlameRing" };
    BarKind const BAR_SOAK { "soak", "Soul Splinter", "Spell_Shadow_SoulLeech_3" };
    BarKind const BAR_SHRAPNEL { "shrapnel", "Bone Shrapnel", "INV_Misc_Bone_ElfSkull_01" };
    BarKind const BAR_NOVA { "nova", "Coldflame Nova", "Spell_Fire_BlueFire" };
    BarKind const BAR_BERSERK { "berserk", "Berserk", "Spell_Shadow_UnholyFrenzy" };

    // Warning colours.
    constexpr char const* RED = "ff3030";
    constexpr char const* ORANGE = "ff9020";
    constexpr char const* FROST = "60c8ff";
    constexpr char const* PURPLE = "c070ff";

    // What .fpraid set up for an instance (until its map is made), and who goes where (the core's hook asks, from
    // any thread).
    struct Setup
    {
        float health = HEALTH_DEFAULT;
        float damage = DAMAGE_DEFAULT;
        uint8 players = 1;
    };

    std::mutex registryLock;
    std::unordered_map<uint32, Setup> setups;
    std::unordered_map<ObjectGuid, uint32> destinations;
    std::unordered_map<ObjectGuid, WorldLocation> homes;
    std::vector<ObjectGuid> released;                       // ghosts to bring back (the world's thread)
    std::vector<std::pair<ObjectGuid, uint32>> unbinds;     // their binds to the test's instance to drop

    enum class Stage : uint8
    {
        Waiting,
        Fighting,
        Over,
    };

    enum class Area : uint8
    {
        Danger,                                 // everyone in it is hit
        Safe,                                   // everyone outside it is hit
        Soak,                                   // shared by those in it, enough of them
        Look,                                   // nothing of its own (Coldflame's lines, Grip's storm: a warning)
    };

    // A timer to lay once its blast has its wind-up left: its object (from the wind-up's first), where, how big.
    struct TimerSpot
    {
        uint32 entry = 0;
        Position at;
        float facing = 0.0f;
        float scale = 1.0f;
        bool line = false;
    };

    struct Blast
    {
        Position at;
        float radius = 0.0f;
        float share = 0.0f;
        uint32 ms = 0;
        Area area = Area::Danger;
        uint8 lines = 0;                        // Coldflame lines from `at` as it lands, evenly from `facing`
        float facing = 0.0f;
        bool novaAfter = false;                 // a Coldflame Nova warned where it was, as it lands
        uint8 windUp = 0;                       // its timers' TIMER_WIND_UPS_MS index
        std::vector<TimerSpot> timers;          // laid once that little is left
        uint32 log = SPELL_LOG_SHRAPNEL;
        SpellSchoolMask school = SPELL_SCHOOL_MASK_NORMAL;
        ObjectGuid spared;                      // never hit (Marrow Shackles: his target)
        std::vector<ObjectGuid> markers;
    };

    struct Prison
    {
        ObjectGuid hero;
        ObjectGuid tomb;
        uint32 ms = PRISON_MS;
        std::vector<ObjectGuid> markers;        // the frost circle under it, its timer the shatter's
    };

    // The test raid's own state, on its map (its thread's).
    struct Raid : public DataMap::Base
    {
        float health = BOSS_HEALTH;             // his, the group's share counted
        float damage = DAMAGE_DEFAULT;
        float fury = 0.0f;                      // Splintered Fury's damage on top
        Stage stage = Stage::Waiting;
        ObjectGuid boss;
        std::vector<ObjectGuid> hallway;        // trash to take away (seen as each was added)
        std::unordered_map<ObjectGuid, float> fixedHealth;  // his helpers' (the tombs, the soldiers)
        uint32 idleMs = 0, overMs = 0;
        uint32 spikeMs = 0, novaMs = 0, surgeMs = 0, shrapnelMs = 0;
        uint32 prisonMs = 0, shacklesMs = 0, shacklesRootMs = 0, gripMs = 0, gripStormMs = 0;
        uint32 chainsMs = 0, chainsLeftMs = 0, chainsTickMs = 0;
        uint32 collapseMs = 0;
        uint32 graveMs = 0, graveLeftMs = 0, graveTickMs = 0;
        uint32 sweepMs = 0, sweepLeftMs = 0, sweepStepMs = 0;
        uint32 soakMs = 0;
        uint32 sinceLockdownMs = LOCKDOWN_GAP_MS;
        float sweepAngle = 0.0f;
        float graveRadius = 0.0f;               // the safe circle laid now (0: none)
        std::vector<ObjectGuid> graveMarkers;   // the safe circle now, and where it closes to
        std::vector<ObjectGuid> chainMarkers;   // an arcane mark under each chained Hero (laid again each second)
        std::vector<std::pair<ObjectGuid, ObjectGuid>> chains;
        std::vector<Prison> prisons;
        uint8 furyPassed = 0;
        bool ascendant = false;
        bool storming = false;                  // Bone Storm seen on him
        bool gripStorm = false;                 // ...ours (Grip's), not the core's
        bool killed = false;
        std::vector<Blast> blasts;
    };

    // A full 10 takes all of his health, fewer less, more more: (2 + players) / 12 (5: 58%; one: 25%; 25: 225%).
    float GroupShare(uint8 players)
    {
        return float(2 + std::clamp<uint8>(players, 1, MOST_PLAYERS)) / float(2 + FULL_GROUP);
    }

    Raid* RaidOf(Map const* map)
    {
        return map && map->GetId() == MAP_ICC ? map->CustomData.Get<Raid>(DATA_KEY) : nullptr;
    }

    bool IsBoneSpike(uint32 entry)
    {
        return std::find(std::begin(NPC_BONE_SPIKES), std::end(NPC_BONE_SPIKES), entry) != std::end(NPC_BONE_SPIKES);
    }

    void Announce(Map* map, std::string const& text)
    {
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                ChatHandler(player->GetSession()).SendSysMessage("|cffff7f27Firepit Raid:|r " + text);
    }

    // The boss mods' messages (Emberforge_BossMods): to one Hero, or everyone in the raid.
    void SendMod(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(ADDON_PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    void SendMod(Map* map, std::string const& payload)
    {
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                SendMod(player, payload);
    }

    void Bar(Map* map, BarKind const& bar, uint32 ms)
    {
        SendMod(map, Acore::StringFormat("B~{}~{}~{}~{}", bar.id, ms, bar.label, bar.icon));
    }

    void CancelBar(Map* map, BarKind const& bar)
    {
        SendMod(map, std::string("X~") + bar.id);
    }

    void Alert(Map* map, std::string const& text, char const* colour)
    {
        SendMod(map, "W~" + text + '~' + colour);
    }

    void Alert(Player* player, std::string const& text, char const* colour)
    {
        SendMod(player, "W~" + text + '~' + colour);
    }

    std::vector<Player*> Living(Map* map)
    {
        std::vector<Player*> heroes;
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (player->IsAlive() && !player->IsGameMaster())
                    heroes.push_back(player);
        return heroes;
    }

    // Up to `count` living Heroes at random, his target never among them (unless no one else is there).
    std::vector<Player*> Pick(Map* map, Creature* boss, uint8 count, bool spareTarget = true)
    {
        std::vector<Player*> picked;
        for (Player* hero : Living(map))
            if ((!spareTarget || hero != boss->GetVictim()) && hero->GetExactDist2d(boss) < 150.0f
                && !hero->HasAura(SPELL_BONE_PRISON))
                picked.push_back(hero);
        Acore::Containers::RandomShuffle(picked);
        if (picked.size() > count)
            picked.resize(count);
        return picked;
    }

    // The floor under a point: the map's height there if it is near his room's floor (flat, as the core's Coldflame
    // takes it), else that floor (a height found under the room's floor or over it would hide the decal).
    float FloorAt(Map* map, Position const& at)
    {
        float z = map->GetHeight(at.GetPositionX(), at.GetPositionY(), ROOM_FLOOR_Z + 2.0f);
        return std::fabs(z - ROOM_FLOOR_Z) > ROOM_FLOOR_SLACK ? ROOM_FLOOR_Z : z;
    }

    // A floor decal at its size (set before it joins the map: the client draws it at the size first sent).
    GameObject* Lay(Map* map, uint32 entry, Position const& at, float scale, float facing = 0.0f)
    {
        GameObject* go = new GameObject();
        if (!go->Create(map->GenerateLowGuid<HighGuid::GameObject>(), entry, map, PHASEMASK_NORMAL,
            at.GetPositionX(), at.GetPositionY(), FloorAt(map, at) + DECAL_LIFT, facing,
            G3D::Quat(0.0f, 0.0f, std::sin(facing / 2.0f), std::cos(facing / 2.0f)), 100, GO_STATE_READY))
        {
            LOG_ERROR("module", "Firepit Raid: decal {} not created at ({}, {}) on map {}", entry, at.GetPositionX(),
                at.GetPositionY(), map->GetId());
            delete go;
            return nullptr;
        }
        go->SetObjectScale(scale);
        go->SetRespawnTime(0);
        go->SetSpawnedByDefault(false);
        if (!map->AddToMap(go))
        {
            LOG_ERROR("module", "Firepit Raid: decal {} not added to map {} at ({}, {})", entry, map->GetId(),
                at.GetPositionX(), at.GetPositionY());
            delete go;
            return nullptr;
        }
        return go;
    }

    void Unlay(Map* map, ObjectGuid& guid)
    {
        if (GameObject* go = guid ? map->GetGameObject(guid) : nullptr)
            go->Delete();
        guid.Clear();
    }

    void Unlay(Map* map, std::vector<ObjectGuid>& guids)
    {
        for (ObjectGuid& guid : guids)
            Unlay(map, guid);
        guids.clear();
    }

    bool InRoom(float x, float y)
    {
        if (x > GATE_X)
            return false;
        return ROOM_ROUND.GetExactDist2d(x, y) <= ROOM_RADIUS || (x >= ROOM_WEST && y >= ROOM_SOUTH && y <= ROOM_NORTH);
    }

    uint8 WindUpOf(uint32 ms)
    {
        uint8 index = 0;
        while (index + 1u < TIMER_WIND_UPS_MS.size() && TIMER_WIND_UPS_MS[index + 1] <= ms)
            ++index;
        return index;
    }

    // A shape on the floor in a colour and texture: into `into`, its timer (`timers`, if given) to come.
    void Decal(Map* map, std::vector<ObjectGuid>& into, std::vector<TimerSpot>* timers, uint8 shape,
        Position const& at, float facing, float scale, uint8 colour, int8 style)
    {
        std::vector<uint32> entries = { GO_DECAL_FIRST + colour * DECALS_A_COLOUR + shape };
        if (style > STYLE_PLAIN)
            entries.push_back(GO_STYLE_FIRST + uint32(style - 1) * STYLE_OBJECTS + colour * DECAL_SHAPES + shape);
        for (uint32 entry : entries)
            if (GameObject* go = Lay(map, entry, at, scale, facing))
                into.push_back(go->GetGUID());
        if (timers)
            timers->push_back({ uint32(colour * DECAL_SHAPES + shape), at, facing, scale, false });
    }

    // A red line as one decal: from `from` along `facing` for `length` yards, `width` either side, cut to the room
    // (from where it comes in to where it leaves); its model the nearest length in half-widths.
    void DecalLine(Map* map, std::vector<ObjectGuid>& into, std::vector<TimerSpot>* timers, Position const& from,
        float facing, float length, float width, int8 style)
    {
        float in = -1.0f, out = -1.0f;
        for (float along = 0.0f; along <= length; along += 0.5f)
        {
            if (!InRoom(from.GetPositionX() + along * std::cos(facing), from.GetPositionY() + along * std::sin(facing)))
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
        uint32 index = uint32(std::clamp(std::lround(((out - in) / width - LINE_SHORTEST) / LINE_STEP), 0L,
            long(LINE_LENGTHS - 1)));
        Position start(from.GetPositionX() + in * std::cos(facing), from.GetPositionY() + in * std::sin(facing),
            from.GetPositionZ());
        std::vector<uint32> entries = { GO_LINE_FIRST + index };
        if (style > STYLE_PLAIN)
            entries.push_back(GO_LINE_STYLE_FIRST + uint32(style - 1) * LINE_LENGTHS + index);
        for (uint32 entry : entries)
            if (GameObject* go = Lay(map, entry, start, width, facing))
                into.push_back(go->GetGUID());
        if (timers)
            timers->push_back({ index, start, facing, width, true });
    }

    // A timer laid, all at once, as it has no more than its own wind-up left: it fills to the edge as the blow lands.
    void LayTimers(Map* map, uint32 ms, uint8 windUp, std::vector<TimerSpot>& timers, std::vector<ObjectGuid>& into)
    {
        if (timers.empty() || ms > TIMER_WIND_UPS_MS[windUp] + TIMER_SLACK_MS)
            return;
        uint32 first = GO_TIMER_FIRST + uint32(windUp) * TIMER_OBJECTS;
        uint32 lineFirst = GO_LINE_TIMER_FIRST + uint32(windUp) * LINE_LENGTHS;
        for (TimerSpot const& spot : timers)
            if (GameObject* go = Lay(map, (spot.line ? lineFirst : first) + spot.entry, spot.at, spot.scale,
                spot.facing))
                into.push_back(go->GetGUID());
        timers.clear();
    }

    void LayTimers(Map* map, Blast& blast)
    {
        LayTimers(map, blast.ms, blast.windUp, blast.timers, blast.markers);
    }

    void Look(Map* map, Position const& at, uint32 spell)
    {
        if (TempSummon* source = map->SummonCreature(NPC_ERUPTION, at, nullptr, 3000))
        {
            source->SetFaction(35);
            source->CastSpell(source, spell, true);
        }
    }

    Blast& NewBlast(Raid* raid, Position const& at, uint32 ms, Area area)
    {
        Blast blast;
        blast.at = at;
        blast.ms = ms;
        blast.area = area;
        blast.windUp = WindUpOf(ms);
        raid->blasts.push_back(blast);
        return raid->blasts.back();
    }

    // A warned circle on the floor: danger (red: get out), safe (green: get in) or soak (purple: share it), in its
    // texture, its timer filling to the edge as it lands.
    Blast& Warn(Map* map, Raid* raid, Position const& at, float radius, uint32 ms, float share, Area area, uint32 log,
        SpellSchoolMask school, int8 style = STYLE_PLAIN)
    {
        Blast& blast = NewBlast(raid, at, ms, area);
        blast.radius = radius;
        blast.share = share;
        blast.log = log;
        blast.school = school;
        uint8 colour = area == Area::Safe ? COLOUR_SAFE : area == Area::Soak ? COLOUR_SAFE : COLOUR_DANGER;
        Decal(map, blast.markers, &blast.timers, DECAL_CIRCLE, at, 0.0f, radius, colour, style);
        LayTimers(map, blast);
        return blast;
    }

    // Coldflame warned on the floor: `count` red lines evenly about `at` from `offset`, swirling; they run from there
    // as it lands.
    void WarnColdflame(Map* map, Raid* raid, Position const& at, uint8 count, float offset, uint32 ms)
    {
        Blast& blast = NewBlast(raid, at, ms, Area::Look);
        blast.lines = count;
        blast.facing = offset;
        for (uint8 i = 0; i < count; ++i)
        {
            float angle = Position::NormalizeOrientation(offset + 2.0f * float(M_PI) * float(i) / float(count));
            Position from(at.GetPositionX() + COLDFLAME_START * std::cos(angle),
                at.GetPositionY() + COLDFLAME_START * std::sin(angle), at.GetPositionZ());
            DecalLine(map, blast.markers, &blast.timers, from, angle, COLDFLAME_LENGTH, COLDFLAME_WIDTH, STYLE_SWIRL);
        }
        LayTimers(map, blast);
    }

    // A share of the Hero's maximum health, under the spell's name in the combat log (Brittle Bones and the like
    // counted).
    void Hurt(Unit* attacker, Player* hero, float share, uint32 logSpell, SpellSchoolMask school)
    {
        if (!attacker || !hero->IsAlive())
            return;
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        float taken = hero->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN, school);
        DamageInfo damage(attacker, hero, uint32(float(hero->GetMaxHealth()) * share * taken), spell, school,
            SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
            damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
    }

    // A mechanic's share: grown by the damage multiplier over its default and his fury.
    float Share(Raid const* raid, float share)
    {
        return std::min(SHARE_MOST, share * raid->damage / DAMAGE_DEFAULT * (1.0f + raid->fury));
    }

    // Lines of Coldflame (the core's own: each runs off his facing as it is summoned), `count` evenly about `at` from
    // `offset`.
    void ColdflameLines(Creature* boss, Position const& at, uint8 count, float offset)
    {
        float x = at.GetPositionX(), y = at.GetPositionY(), z = boss->GetPositionZ() + 2.5f;
        float facing = boss->GetOrientation();
        for (uint8 i = 0; i < count; ++i)
        {
            float angle = Position::NormalizeOrientation(offset + 2.0f * float(M_PI) * float(i) / float(count));
            float nx = x + COLDFLAME_START * std::cos(angle), ny = y + COLDFLAME_START * std::sin(angle);
            if (!InRoom(nx, ny) || !boss->GetMap()->isInLineOfSight(x, y, z, nx, ny, z, boss->GetPhaseMask(),
                LINEOFSIGHT_ALL_CHECKS, VMAP::ModelIgnoreFlags::Nothing))
                continue;
            boss->SetOrientation(angle);
            boss->CastSpell(nx, ny, z, SPELL_COLDFLAME_LINE + (i % 4), true);
        }
        boss->SetOrientation(facing);
    }

    void Detonate(Map* map, Raid* raid, Blast const& blast)
    {
        for (ObjectGuid const& guid : blast.markers)
            if (GameObject* go = map->GetGameObject(guid))
                go->Delete();
        Creature* boss = map->GetCreature(raid->boss);
        if (!boss || !boss->IsAlive() || raid->stage != Stage::Fighting)
            return;
        if (blast.lines)
            ColdflameLines(boss, blast.at, blast.lines, blast.facing);
        if (blast.novaAfter)
            WarnColdflame(map, raid, blast.at, 8, frand(0.0f, float(M_PI) / 4.0f), QUAKE_NOVA_MS);
        if (blast.area == Area::Look)
            return;
        bool safe = blast.area == Area::Safe;
        Look(map, blast.at, safe ? SPELL_DUST_BLAST : SPELL_EXPLOSION);
        std::vector<Player*> heroes = Living(map);
        std::size_t inside = std::count_if(heroes.begin(), heroes.end(), [&blast](Player* hero) {
            return hero->GetExactDist2d(&blast.at) <= blast.radius;
        });
        bool burst = blast.area == Area::Soak && inside < SOAK_ENOUGH;
        if (blast.area == Area::Soak)
            Alert(map, burst ? "Soul Splinter |cffff3030BURSTS|r - not enough in it!" : "Soul Splinter shared.",
                burst ? RED : PURPLE);
        for (Player* hero : heroes)
        {
            if (hero->GetGUID() == blast.spared)
                continue;
            bool in = hero->GetExactDist2d(&blast.at) <= blast.radius;
            switch (blast.area)
            {
                case Area::Danger:
                    if (in)
                        Hurt(boss, hero, Share(raid, blast.share), blast.log, blast.school);
                    break;
                case Area::Safe:
                    if (!in)
                        Hurt(boss, hero, Share(raid, blast.share), blast.log, blast.school);
                    break;
                case Area::Soak:
                    if (in)
                        Hurt(boss, hero, Share(raid, blast.share), blast.log, blast.school);
                    else if (burst)
                        Hurt(boss, hero, Share(raid, SOAK_BURST_SHARE), blast.log, blast.school);
                    break;
                case Area::Look:
                    break;
            }
            if (in || safe)
                hero->CastSpell(hero, safe ? SPELL_SHAKE_MEDIUM : SPELL_SHAKE_SMALL, true);
        }
    }

    void ClearBlasts(Map* map, Raid* raid)
    {
        for (Blast const& blast : raid->blasts)
            for (ObjectGuid const& guid : blast.markers)
                if (GameObject* go = map->GetGameObject(guid))
                    go->Delete();
        raid->blasts.clear();
    }

    void Shrapnel(Map* map, Raid* raid, Creature* boss, uint8 count)
    {
        std::vector<Player*> targets = Pick(map, boss, count);
        for (Player* hero : targets)
            Warn(map, raid, hero->GetPosition(), SHRAPNEL_RADIUS, SHRAPNEL_MS, SHRAPNEL_SHARE, Area::Danger,
                SPELL_LOG_SHRAPNEL, SPELL_SCHOOL_MASK_NORMAL, STYLE_HAZARD);
        for (Player* hero : targets)
            Alert(hero, "Bone Shrapnel on |cffff3030YOU|r - move!", RED);
    }

    void Fury(Map* map, Raid* raid, Creature* boss)
    {
        raid->fury += FURY_DAMAGE;
        boss->Yell("The bones splinter... and so will you!", LANG_UNIVERSAL);
        Alert(map, "Splintered Fury - get |cff40ff40CLOSE|r to him!", ORANGE);
        Blast& quake = Warn(map, raid, boss->GetPosition(), QUAKE_SAFE_RADIUS, QUAKE_MS, QUAKE_SHARE, Area::Safe,
            SPELL_LOG_QUAKE, SPELL_SCHOOL_MASK_NORMAL, STYLE_RUNIC);
        quake.novaAfter = true;
    }

    // A creature of his at a share of his health (the dungeon's scaling keeps it: FirepitRaid::FixedHealth).
    void SetHealthShare(Raid* raid, Creature* creature, float share)
    {
        float health = std::max(1.0f, raid->health * share);
        raid->fixedHealth[creature->GetGUID()] = health;
        creature->SetStatFlatModifier(UNIT_MOD_HEALTH, BASE_VALUE, health);
        creature->UpdateMaxHealth();
        creature->SetFullHealth();
    }

    // Bone Prison: each picked Hero stunned in an Ice Tomb of his; broken in time, or it shatters.
    void Imprison(Map* map, Raid* raid, Creature* boss)
    {
        std::vector<Player*> targets = Pick(map, boss, PRISON_TARGETS);
        std::string names;
        for (Player* hero : targets)
        {
            TempSummon* tomb = boss->SummonCreature(NPC_ICE_TOMB, hero->GetPosition(), TEMPSUMMON_TIMED_DESPAWN,
                PRISON_MS + 5000);
            if (!tomb)
                continue;
            SetHealthShare(raid, tomb, PRISON_TOMB_HEALTH);
            if (GameObject* ice = tomb->SummonGameObject(GO_ICE_BLOCK, hero->GetPositionX(), hero->GetPositionY(),
                hero->GetPositionZ(), hero->GetOrientation(), 0.0f, 0.0f, 0.0f, 0.0f, 0))
                tomb->AddGameObject(ice);
            hero->AttackStop();
            hero->InterruptNonMeleeSpells(true);
            boss->AddAura(SPELL_BONE_PRISON, hero);
            // A frost circle under the tomb, its timer filling to the edge as the shatter comes (10 sec's own).
            Prison prison;
            prison.hero = hero->GetGUID();
            prison.tomb = tomb->GetGUID();
            std::vector<TimerSpot> timers;
            Decal(map, prison.markers, &timers, DECAL_CIRCLE, hero->GetPosition(), 0.0f, PRISON_MARK_RADIUS,
                COLOUR_SAFE,
                STYLE_RUNIC);
            LayTimers(map, PRISON_MS, WindUpOf(PRISON_MS), timers, prison.markers);
            raid->prisons.push_back(prison);
            names += (names.empty() ? "" : " and ") + hero->GetName();
        }
        if (!names.empty())
            Alert(map, "Bone Prison on " + names + " - |cff60c8ffBREAK THEM OUT|r!", FROST);
    }

    void Free(Map* map, Prison& prison, bool despawn)
    {
        Unlay(map, prison.markers);
        if (Player* hero = ObjectAccessor::GetPlayer(map, prison.hero))
            hero->RemoveAurasDueToSpell(SPELL_BONE_PRISON);
        if (Creature* tomb = map->GetCreature(prison.tomb))
        {
            tomb->RemoveAllGameObjects();
            tomb->DespawnOrUnsummon(despawn ? 0ms : 2000ms);
        }
    }

    void UpdatePrisons(Map* map, Raid* raid, Creature* boss, uint32 diff)
    {
        for (std::size_t i = 0; i < raid->prisons.size();)
        {
            Prison& prison = raid->prisons[i];
            Player* hero = ObjectAccessor::GetPlayer(map, prison.hero);
            Creature* tomb = map->GetCreature(prison.tomb);
            if (!hero || !hero->IsAlive() || !tomb || !tomb->IsAlive())
            {
                Free(map, prison, tomb && tomb->IsAlive());
                raid->prisons.erase(raid->prisons.begin() + i);
                continue;
            }
            if (prison.ms > diff)
            {
                prison.ms -= diff;
                ++i;
                continue;
            }
            // Too late: the prison shatters.
            Look(map, hero->GetPosition(), SPELL_EXPLOSION);
            Alert(map, "A Bone Prison |cffff3030SHATTERS|r!", RED);
            for (Player* other : Living(map))
                Hurt(boss, other, Share(raid, other == hero ? PRISON_INSIDE_SHARE : PRISON_SHATTER_SHARE),
                    SPELL_LOG_SHATTER, SPELL_SCHOOL_MASK_FROST);
            Free(map, prison, true);
            raid->prisons.erase(raid->prisons.begin() + i);
        }
    }

    void FreeAll(Map* map, Raid* raid)
    {
        for (Prison& prison : raid->prisons)
            Free(map, prison, true);
        raid->prisons.clear();
    }

    // Marrow Shackles: a circle about him; everyone rooted 1.5 sec in, and it blasts 1.5 sec after.
    void Shackle(Map* map, Raid* raid, Creature* boss)
    {
        Blast& blast = Warn(map, raid, boss->GetPosition(), SHACKLES_RADIUS, SHACKLES_MS, SHACKLES_SHARE,
            Area::Danger, SPELL_LOG_MARROW, SPELL_SCHOOL_MASK_FROST, STYLE_HAZARD);
        if (Unit* victim = boss->GetVictim())
            blast.spared = victim->GetGUID();
        raid->shacklesRootMs = SHACKLES_ROOT_MS;
        Alert(map, "Marrow Shackles - get |cffff3030AWAY|r from him NOW!", RED);
    }

    void Grip(Map* map, Raid* raid, Creature* boss)
    {
        for (Player* hero : Living(map))
            if (!hero->HasAura(SPELL_BONE_PRISON))
                hero->JumpTo(boss, 8.0f);
        raid->gripStormMs = GRIP_STORM_AFTER_MS;
        Blast& storm = NewBlast(raid, boss->GetPosition(), GRIP_STORM_AFTER_MS, Area::Look);
        Decal(map, storm.markers, &storm.timers, DECAL_CIRCLE, boss->GetPosition(), 0.0f, GRIP_STORM_RADIUS,
            COLOUR_DANGER,
            STYLE_SWIRL);
        LayTimers(map, storm);
        boss->Yell("Come to me... and be ground to dust!", LANG_UNIVERSAL);
        Alert(map, "Grip of the Ossuary - |cffff3030RUN|r from the storm!", RED);
    }

    // Bone Chains: Heroes in pairs (one left over goes free).
    void Chain(Map* map, Raid* raid, Creature* boss)
    {
        std::vector<Player*> heroes = Living(map);
        Acore::Containers::RandomShuffle(heroes);
        raid->chains.clear();
        for (std::size_t i = 0; i + 1 < heroes.size(); i += 2)
        {
            Player* a = heroes[i];
            Player* b = heroes[i + 1];
            raid->chains.emplace_back(a->GetGUID(), b->GetGUID());
            for (Player* hero : { a, b })
                if (Aura* aura = boss->AddAura(SPELL_BONE_CHAINS, hero))
                    aura->SetDuration(int32(CHAINS_MS));
            Alert(a, "Bone Chains: stay within 12 yards of |cffc070ff" + b->GetName() + "|r!", PURPLE);
            Alert(b, "Bone Chains: stay within 12 yards of |cffc070ff" + a->GetName() + "|r!", PURPLE);
        }
        if (raid->chains.empty())
            return;
        raid->chainsLeftMs = CHAINS_MS;
        raid->chainsTickMs = TICK_MS;
    }

    void UpdateChains(Map* map, Raid* raid, Creature* boss, uint32 diff)
    {
        if (!raid->chainsLeftMs)
            return;
        raid->chainsLeftMs = raid->chainsLeftMs > diff ? raid->chainsLeftMs - diff : 0;
        if (!raid->chainsLeftMs)
        {
            raid->chains.clear();
            Unlay(map, raid->chainMarkers);
            return;
        }
        if (raid->chainsTickMs > diff)
        {
            raid->chainsTickMs -= diff;
            return;
        }
        raid->chainsTickMs = TICK_MS;
        // An arcane mark under each chained Hero (where they are now): red if too far from the other.
        Unlay(map, raid->chainMarkers);
        for (auto const& [first, second] : raid->chains)
        {
            Player* a = ObjectAccessor::GetPlayer(map, first);
            Player* b = ObjectAccessor::GetPlayer(map, second);
            if (!a || !b || !a->IsAlive() || !b->IsAlive())
                continue;
            bool apart = a->GetExactDist2d(b) > CHAINS_RANGE;
            for (Player* hero : { a, b })
            {
                Decal(map, raid->chainMarkers, nullptr, DECAL_CIRCLE, hero->GetPosition(), 0.0f, CHAINS_MARK_RADIUS,
                    apart ? COLOUR_DANGER : COLOUR_ARCANE, STYLE_RUNIC);
                if (apart)
                    Hurt(boss, hero, Share(raid, CHAINS_SHARE), SPELL_BONE_CHAINS, SPELL_SCHOOL_MASK_SHADOW);
            }
        }
    }

    // Ossuary Collapse: everyone hit, and their bones the more brittle for it.
    void Collapse(Map* map, Raid* raid, Creature* boss)
    {
        Alert(map, "Ossuary Collapse - brace!", ORANGE);
        for (Player* hero : Living(map))
        {
            hero->CastSpell(hero, SPELL_SHAKE_MEDIUM, true);
            Hurt(boss, hero, Share(raid, COLLAPSE_SHARE), SPELL_LOG_COLLAPSE, SPELL_SCHOOL_MASK_NORMAL);
            if (!hero->IsAlive())
                continue;
            if (Aura* brittle = hero->GetAura(SPELL_BRITTLE_BONES))
            {
                if (brittle->GetStackAmount() < BRITTLE_MOST)
                    brittle->ModStackAmount(1);
            }
            else
                boss->AddAura(SPELL_BRITTLE_BONES, hero);
        }
    }

    // Closing Grave's safe circle now: shrinking over its first 15 sec, then held; Bonelord Ascendant's never wider
    // than 45 yards.
    float GraveRadius(Raid const* raid)
    {
        float radius = 0.0f;
        if (raid->graveLeftMs)
        {
            uint32 elapsed = GRAVE_MS - raid->graveLeftMs;
            float shrunk = std::min(1.0f, float(elapsed) / float(GRAVE_SHRINK_MS));
            radius = GRAVE_WIDEST - (GRAVE_WIDEST - GRAVE_NARROWEST) * shrunk;
        }
        if (raid->ascendant)
            radius = radius > 0.0f ? std::min(radius, GRAVE_ASCENDANT) : GRAVE_ASCENDANT;
        return std::round(radius);
    }

    void UpdateGrave(Map* map, Raid* raid, Creature* boss, uint32 diff)
    {
        if (raid->graveLeftMs)
        {
            raid->graveLeftMs = raid->graveLeftMs > diff ? raid->graveLeftMs - diff : 0;
            if (!raid->graveLeftMs)
                Alert(map, "The grave opens.", FROST);
        }
        float radius = GraveRadius(raid);
        if (radius != raid->graveRadius)
        {
            // The safe circle as it is now (runic), and, while it closes, the plain one it closes to.
            Unlay(map, raid->graveMarkers);
            raid->graveRadius = radius;
            if (radius > 0.0f)
                Decal(map, raid->graveMarkers, nullptr, DECAL_CIRCLE, ROOM_MIDDLE, 0.0f, radius, COLOUR_SAFE,
                    STYLE_RUNIC);
            float closesTo = raid->ascendant ? std::min(GRAVE_NARROWEST, GRAVE_ASCENDANT) : GRAVE_NARROWEST;
            if (raid->graveLeftMs && radius > closesTo)
                Decal(map, raid->graveMarkers, nullptr, DECAL_CIRCLE, ROOM_MIDDLE, 0.0f, closesTo, COLOUR_SAFE,
                    STYLE_PLAIN);
        }
        if (radius <= 0.0f)
            return;
        if (raid->graveTickMs > diff)
        {
            raid->graveTickMs -= diff;
            return;
        }
        raid->graveTickMs = TICK_MS;
        for (Player* hero : Living(map))
            if (hero->GetExactDist2d(&ROOM_MIDDLE) > radius)
                Hurt(boss, hero, Share(raid, GRAVE_SHARE), SPELL_LOG_GRAVE, SPELL_SCHOOL_MASK_FROST);
    }

    // Femur Sweep: each step's two lines warned a step ahead (red, swirling), turning.
    void UpdateSweep(Map* map, Raid* raid, Creature* boss, uint32 diff)
    {
        if (!raid->sweepLeftMs)
            return;
        raid->sweepLeftMs = raid->sweepLeftMs > diff ? raid->sweepLeftMs - diff : 0;
        if (raid->sweepStepMs > diff)
        {
            raid->sweepStepMs -= diff;
            return;
        }
        raid->sweepStepMs = SWEEP_STEP_MS;
        raid->sweepAngle = Position::NormalizeOrientation(raid->sweepAngle + SWEEP_TURN);
        WarnColdflame(map, raid, boss->GetPosition(), 2, raid->sweepAngle, SWEEP_STEP_MS);
    }

    // Soul Splinter: a soak circle under each picked Hero.
    void Splinter(Map* map, Raid* raid, Creature* boss)
    {
        std::vector<Player*> targets = Pick(map, boss, SOAK_CIRCLES, false);
        for (Player* hero : targets)
            Warn(map, raid, hero->GetPosition(), SOAK_RADIUS, SOAK_MS, SOAK_SHARE, Area::Soak,
                SPELL_LOG_SOUL_SPLINTER, SPELL_SCHOOL_MASK_SHADOW, STYLE_RUNIC);
        if (!targets.empty())
            Alert(map, "Soul Splinter - |cffc070ffSTACK|r in the circles (3+ each)!", PURPLE);
    }

    // Bonelord Ascendant: his soldiers join, the grave stays half shut, Grip comes sooner.
    void Ascend(Map* map, Raid* raid, Creature* boss)
    {
        raid->ascendant = true;
        boss->Yell("Rise, my soldiers! The Scourge does not end!", LANG_UNIVERSAL);
        Alert(map, "BONELORD ASCENDANT - kill the soldiers!", ORANGE);
        for (float side : { -1.0f, 1.0f })
        {
            Position at = boss->GetPosition();
            at.RelocateOffset({ 0.0f, 8.0f * side, 0.0f, 0.0f });
            if (TempSummon* soldier = boss->SummonCreature(NPC_SKELETAL_SOLDIER, at,
                TEMPSUMMON_CORPSE_TIMED_DESPAWN, 10000))
            {
                SetHealthShare(raid, soldier, SOLDIER_HEALTH);
                soldier->SetInCombatWithZone();
            }
        }
        if (raid->gripMs > GRIP_ASCENDANT_MS)
        {
            raid->gripMs = GRIP_ASCENDANT_MS;
            Bar(map, BAR_GRIP, raid->gripMs);
        }
    }

    // Everyone back where they stood when it began (alive), their bind to it dropped once they are out.
    void SendHome(Player* player, uint32 instanceId)
    {
        if (!player->IsAlive())
        {
            player->ResurrectPlayer(1.0f);
            player->SpawnCorpseBones();
        }
        player->CombatStop(true);
        player->RemoveAurasDueToSpell(SPELL_BRITTLE_BONES);
        player->RemoveAurasDueToSpell(SPELL_BONE_PRISON);
        player->RemoveAurasDueToSpell(SPELL_BONE_CHAINS);
        SendMod(player, "E");
        WorldLocation home;
        bool known = false;
        {
            std::lock_guard guard(registryLock);
            if (auto found = homes.find(player->GetGUID()); found != homes.end())
            {
                home = found->second;
                known = true;
                homes.erase(found);
            }
            destinations.erase(player->GetGUID());
            unbinds.emplace_back(player->GetGUID(), instanceId);
        }
        if (known)
            player->TeleportTo(home);
        else
            player->TeleportTo(player->m_homebindMapId, player->m_homebindX, player->m_homebindY,
                player->m_homebindZ, player->GetOrientation());
    }

    // His room's ice walls shut again (the instance opens them as he dies): no way on.
    void ShutWalls(Map* map)
    {
        for (auto const& [spawnId, go] : map->GetGameObjectBySpawnIdStore())
            if (std::find(std::begin(GO_ICEWALLS), std::end(GO_ICEWALLS), go->GetEntry()) != std::end(GO_ICEWALLS))
                go->SetGoState(GO_STATE_READY);
    }

    void End(Map* map, Raid* raid, bool killed)
    {
        if (killed)
            ShutWalls(map);
        raid->stage = Stage::Over;
        raid->killed = killed;
        raid->overMs = RETURN_MS;
        ClearBlasts(map, raid);
        FreeAll(map, raid);
        Unlay(map, raid->graveMarkers);
        Unlay(map, raid->chainMarkers);
        raid->graveRadius = 0.0f;
        raid->graveLeftMs = raid->chainsLeftMs = raid->sweepLeftMs = 0;
        raid->chains.clear();
        SendMod(map, "E");
        Alert(map, killed ? "Lord Marrowgar is defeated!" : "The raid has fallen.", killed ? "40ff40" : RED);
        Announce(map, killed ? "|cff00ff00Lord Marrowgar is defeated!|r You will be returned in 60 seconds."
            : "|cffff0000The raid has fallen.|r You will be returned in 60 seconds.");
    }

    // A timer run down: true (and left at 0) once it is due.
    bool Due(uint32& ms, uint32 diff)
    {
        if (ms > diff)
        {
            ms -= diff;
            return false;
        }
        ms = 0;
        return true;
    }

    // A lockdown due: false (and put off LOCKDOWN_DELAY_MS, its bar sent again) if another began too lately.
    bool LockdownFree(Map* map, Raid* raid, uint32& ms, BarKind const& bar)
    {
        if (raid->sinceLockdownMs >= LOCKDOWN_GAP_MS)
        {
            raid->sinceLockdownMs = 0;
            return true;
        }
        ms = LOCKDOWN_DELAY_MS;
        Bar(map, bar, ms);
        return false;
    }

    void Next(Map* map, uint32& ms, uint32 every, BarKind const& bar)
    {
        ms = every;
        Bar(map, bar, every);
    }

    void Fight(Map* map, Raid* raid, Creature* boss, uint32 diff)
    {
        bool storm = boss->HasAura(SPELL_BONE_STORM);
        bool throes = boss->GetHealthPct() < float(THROES_BELOW);
        raid->sinceLockdownMs = std::min(raid->sinceLockdownMs + diff, LOCKDOWN_GAP_MS);

        // The core's Bone Storm (or Grip's): its bar from the one seen.
        if (storm && !raid->storming)
        {
            raid->storming = true;
            if (!raid->gripStorm)
            {
                Alert(map, "BONE STORM - spread out, dodge the Coldflame!", FROST);
                Bar(map, BAR_STORM, STORM_EVERY_MS);
            }
        }
        else if (!storm && raid->storming)
        {
            raid->storming = false;
            raid->gripStorm = false;
        }

        if (raid->furyPassed < std::size(FURY_THRESHOLDS)
            && boss->GetHealthPct() <= float(FURY_THRESHOLDS[raid->furyPassed]))
        {
            ++raid->furyPassed;
            Fury(map, raid, boss);
        }
        if (!raid->ascendant && boss->GetHealthPct() <= float(ASCENDANT_BELOW))
            Ascend(map, raid, boss);

        if (Due(raid->spikeMs, diff))
        {
            raid->spikeMs = SPIKE_EVERY_MS;
            boss->CastSpell(boss, SPELL_BONE_SPIKE_GRAVEYARD, true);
        }
        if (!storm && Due(raid->novaMs, diff))
        {
            WarnColdflame(map, raid, boss->GetPosition(), 8, frand(0.0f, float(M_PI) / 4.0f), NOVA_WARNING_MS);
            Alert(map, "Coldflame Nova!", FROST);
            Next(map, raid->novaMs, NOVA_EVERY_MS, BAR_NOVA);
        }
        if (storm && Due(raid->surgeMs, diff))
        {
            raid->surgeMs = SURGE_EVERY_MS;
            WarnColdflame(map, raid, boss->GetPosition(), 4, float(M_PI) / 8.0f + frand(0.0f, float(M_PI) / 4.0f),
                SURGE_WARNING_MS);
        }
        if (Due(raid->shrapnelMs, diff))
        {
            Shrapnel(map, raid, boss, throes ? SHRAPNEL_THROES_TARGETS : SHRAPNEL_TARGETS);
            Next(map, raid->shrapnelMs, throes ? SHRAPNEL_THROES_MS : SHRAPNEL_EVERY_MS, BAR_SHRAPNEL);
        }
        else if (throes && raid->shrapnelMs > SHRAPNEL_THROES_MS)
        {
            raid->shrapnelMs = SHRAPNEL_THROES_MS;
            Bar(map, BAR_SHRAPNEL, raid->shrapnelMs);
        }

        // The lockdowns.
        if (Due(raid->prisonMs, diff) && LockdownFree(map, raid, raid->prisonMs, BAR_PRISON))
        {
            Imprison(map, raid, boss);
            Next(map, raid->prisonMs, PRISON_EVERY_MS, BAR_PRISON);
        }
        if (Due(raid->shacklesMs, diff) && LockdownFree(map, raid, raid->shacklesMs, BAR_SHACKLES))
        {
            Shackle(map, raid, boss);
            Next(map, raid->shacklesMs, SHACKLES_EVERY_MS, BAR_SHACKLES);
        }
        if (raid->shacklesRootMs && Due(raid->shacklesRootMs, diff))
            for (Player* hero : Living(map))
                boss->AddAura(SPELL_MARROW_SHACKLES, hero);
        if (!storm && Due(raid->gripMs, diff) && LockdownFree(map, raid, raid->gripMs, BAR_GRIP))
        {
            Grip(map, raid, boss);
            Next(map, raid->gripMs, raid->ascendant ? GRIP_ASCENDANT_MS : GRIP_EVERY_MS, BAR_GRIP);
        }
        if (raid->gripStormMs && Due(raid->gripStormMs, diff) && !storm)
        {
            boss->CastSpell(boss, SPELL_BONE_STORM, true);
            if (Aura* aura = boss->GetAura(SPELL_BONE_STORM))
            {
                raid->gripStorm = true;
                aura->SetDuration(int32(GRIP_STORM_MS));
            }
        }
        UpdatePrisons(map, raid, boss, diff);

        // The rest.
        if (Due(raid->chainsMs, diff))
        {
            Chain(map, raid, boss);
            Next(map, raid->chainsMs, CHAINS_EVERY_MS, BAR_CHAINS);
        }
        UpdateChains(map, raid, boss, diff);
        if (Due(raid->collapseMs, diff))
        {
            Collapse(map, raid, boss);
            Next(map, raid->collapseMs, COLLAPSE_EVERY_MS, BAR_COLLAPSE);
        }
        if (Due(raid->graveMs, diff))
        {
            raid->graveLeftMs = GRAVE_MS;
            raid->graveTickMs = TICK_MS;
            Alert(map, "Closing Grave - get to the |cff40ff40MIDDLE|r!", FROST);
            Next(map, raid->graveMs, GRAVE_EVERY_MS, BAR_GRAVE);
        }
        UpdateGrave(map, raid, boss, diff);
        if (Due(raid->sweepMs, diff))
        {
            raid->sweepLeftMs = SWEEP_MS;
            raid->sweepStepMs = 0;
            raid->sweepAngle = frand(0.0f, 2.0f * float(M_PI));
            Alert(map, "Femur Sweep - watch the Coldflame!", FROST);
            Next(map, raid->sweepMs, SWEEP_EVERY_MS, BAR_SWEEP);
        }
        UpdateSweep(map, raid, boss, diff);
        if (Due(raid->soakMs, diff))
        {
            Splinter(map, raid, boss);
            Next(map, raid->soakMs, SOAK_EVERY_MS, BAR_SOAK);
        }

        for (std::size_t i = 0; i < raid->blasts.size();)
        {
            if (raid->blasts[i].ms > diff)
            {
                raid->blasts[i].ms -= diff;
                LayTimers(map, raid->blasts[i]);
                ++i;
                continue;
            }
            Blast landing = raid->blasts[i];
            raid->blasts.erase(raid->blasts.begin() + i);
            Detonate(map, raid, landing);
        }
    }

    void Begin(Map* map, Raid* raid)
    {
        raid->stage = Stage::Fighting;
        raid->fury = 0.0f;
        raid->furyPassed = 0;
        raid->ascendant = false;
        raid->storming = raid->gripStorm = false;
        raid->sinceLockdownMs = LOCKDOWN_GAP_MS;
        raid->spikeMs = SPIKE_EVERY_MS / 2;
        raid->surgeMs = SURGE_EVERY_MS;
        raid->shacklesRootMs = raid->gripStormMs = 0;
        raid->chainsLeftMs = raid->graveLeftMs = raid->sweepLeftMs = 0;
        SendMod(map, "E");
        Next(map, raid->novaMs, NOVA_EVERY_MS, BAR_NOVA);
        Next(map, raid->shrapnelMs, SHRAPNEL_EVERY_MS / 2, BAR_SHRAPNEL);
        Next(map, raid->prisonMs, PRISON_FIRST_MS, BAR_PRISON);
        Next(map, raid->shacklesMs, SHACKLES_FIRST_MS, BAR_SHACKLES);
        Next(map, raid->gripMs, GRIP_FIRST_MS, BAR_GRIP);
        Next(map, raid->chainsMs, CHAINS_FIRST_MS, BAR_CHAINS);
        Next(map, raid->collapseMs, COLLAPSE_FIRST_MS, BAR_COLLAPSE);
        Next(map, raid->graveMs, GRAVE_FIRST_MS, BAR_GRAVE);
        Next(map, raid->sweepMs, SWEEP_FIRST_MS, BAR_SWEEP);
        Next(map, raid->soakMs, SOAK_FIRST_MS, BAR_SOAK);
        Bar(map, BAR_STORM, STORM_FIRST_MS);
        Bar(map, BAR_BERSERK, BERSERK_MS);
        Alert(map, "Lord Marrowgar - SUPERCHARGED", ORANGE);
        Announce(map, "Lord Marrowgar is |cffff0000supercharged|r. Good luck.");
    }

    void Update(Map* map, Raid* raid, uint32 diff)
    {
        for (ObjectGuid const& guid : raid->hallway)
            if (Creature* creature = map->GetCreature(guid); creature && creature->IsAlive()
                && !creature->IsInCombat())
                creature->DespawnOrUnsummon(0ms, 7 * 24h);
        raid->hallway.clear();

        Creature* boss = map->GetCreature(raid->boss);
        switch (raid->stage)
        {
            case Stage::Waiting:
                if (boss && boss->IsAlive() && boss->IsInCombat())
                {
                    Begin(map, raid);
                    break;
                }
                if (map->GetPlayers().IsEmpty())
                    break;
                raid->idleMs += diff;
                if (raid->idleMs >= IDLE_MS)
                {
                    raid->stage = Stage::Over;
                    raid->overMs = 0;
                }
                break;
            case Stage::Fighting:
                if (!boss || !boss->IsAlive())
                    End(map, raid, true);
                else if (!boss->IsInCombat() || boss->IsInEvadeMode())
                    End(map, raid, false);
                else
                    Fight(map, raid, boss, diff);
                break;
            case Stage::Over:
                if (raid->overMs > diff)
                {
                    uint32 left = raid->overMs - diff;
                    if (raid->overMs > 10000 && left <= 10000)
                        Announce(map, "Returning in 10 seconds.");
                    raid->overMs = left;
                    break;
                }
                raid->overMs = 0;
                {
                    std::vector<Player*> leaving;
                    for (auto const& ref : map->GetPlayers())
                        if (Player* player = ref.GetSource(); player && !player->IsBeingTeleported())
                            leaving.push_back(player);
                    for (Player* player : leaving)
                        SendHome(player, map->GetInstanceId());
                }
                break;
        }
    }
}


namespace FirepitRaid
{
    bool IsRaid(Map const* map)
    {
        return RaidOf(map) != nullptr;
    }

    float FixedHealth(Creature const* creature)
    {
        Raid const* raid = creature ? RaidOf(creature->FindMap()) : nullptr;
        if (!raid)
            return 0.0f;
        if (creature->GetEntry() == NPC_MARROWGAR)
            return raid->health;
        auto fixed = raid->fixedHealth.find(creature->GetGUID());
        return fixed != raid->fixedHealth.end() ? fixed->second : 0.0f;
    }

    float DamageMultiplier(Creature const* creature)
    {
        Raid const* raid = creature ? RaidOf(creature->FindMap()) : nullptr;
        return raid ? raid->damage * (1.0f + raid->fury) : 1.0f;
    }

    uint32 MeleeSwing(Unit const* target, Unit const* attacker)
    {
        Creature const* boss = attacker ? attacker->ToCreature() : nullptr;
        if (!boss || boss->GetEntry() != NPC_MARROWGAR || !target || !target->GetCharmerOrOwnerPlayerOrPlayerItself())
            return 0;
        Raid const* raid = RaidOf(boss->FindMap());
        if (!raid)
            return 0;
        float swing = MELEE_HIT * raid->damage / DAMAGE_DEFAULT * (1.0f + raid->fury)
            * frand(1.0f - MELEE_SPREAD, 1.0f + MELEE_SPREAD);
        return uint32(std::max(1.0f, swing));
    }

    uint32 MaxPlayers(uint32 instanceId)
    {
        std::lock_guard guard(registryLock);
        return setups.count(instanceId) ? MOST_PLAYERS : 0;
    }

    uint32 Destination(Player* player, uint32 mapId)
    {
        if (mapId != MAP_ICC)
            return 0;
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(player->GetGUID());
        return destination != destinations.end() ? destination->second : 0;
    }
}

namespace
{
    // A creature of the raid's map seen: Marrowgar found, the hallway's trash marked to go (once each).
    void Note(Raid* raid, Creature* creature)
    {
        if (!creature || !creature->IsInWorld())
            return;
        if (creature->GetEntry() == NPC_MARROWGAR)
        {
            raid->boss = creature->GetGUID();
            return;
        }
        if (creature->GetPositionX() > GATE_X && !creature->IsSummon() && !creature->IsTrigger()
            && creature->IsHostileToPlayers()
            && std::find(raid->hallway.begin(), raid->hallway.end(), creature->GetGUID()) == raid->hallway.end())
            raid->hallway.push_back(creature->GetGUID());
    }

    // The GM's whole group (or the GM alone), as they are: the fallen brought back, everyone out of combat and off any
    // flight; only those offline, in a battleground or already on their way somewhere are left (named in `left`).
    void Gather(Player* leader, std::vector<Player*>& members, std::string& left)
    {
        members.clear();
        std::vector<Player*> group;
        if (Group* raidGroup = leader->GetGroup())
        {
            for (GroupReference* ref = raidGroup->GetFirstMember(); ref; ref = ref->next())
                if (Player* member = ref->GetSource())
                    group.push_back(member);
        }
        else
            group.push_back(leader);
        for (Player* member : group)
        {
            if (!member->IsInWorld() || !member->GetSession() || member->IsBeingTeleported()
                || member->InBattleground() || members.size() >= MOST_PLAYERS)
            {
                left += (left.empty() ? "" : ", ") + member->GetName();
                continue;
            }
            members.push_back(member);
        }
    }

    // Where a Hero goes back to: where they stood, unless that was inside an instance (then where the GM stood, if
    // not in one either; else their hearth).
    bool HomeOf(Player* member, Player* leader, WorldLocation& home)
    {
        if (!member->GetMap()->Instanceable())
            home = member->GetWorldLocation();
        else if (!leader->GetMap()->Instanceable())
            home = leader->GetWorldLocation();
        else
            return false;
        return true;
    }

    // Ready to go: alive, out of combat, off any flight.
    void Ready(Player* member)
    {
        if (!member->IsAlive())
        {
            member->ResurrectPlayer(1.0f);
            member->SpawnCorpseBones();
        }
        member->CombatStop(true);
        if (member->IsInFlight())
        {
            member->GetMotionMaster()->MovementExpired();
            member->CleanupAfterTaxiFlight();
        }
    }

    bool StartRaid(Player* leader, float health, float damage, std::string& why)
    {
        std::vector<Player*> members;
        std::string left;
        Gather(leader, members, left);
        if (members.empty())
        {
            why = "No one in the group can go.";
            return false;
        }
        uint32 instanceId = sMapMgr->GenerateInstanceId();
        if (!sInstanceSaveMgr->AddInstanceSave(MAP_ICC, instanceId, RAID_DIFFICULTY_10MAN_NORMAL))
        {
            why = "Icecrown Citadel could not be opened.";
            return false;
        }
        {
            std::lock_guard guard(registryLock);
            Setup& setup = setups[instanceId];
            setup.health = health;
            setup.damage = damage;
            setup.players = uint8(members.size());
            for (Player* member : members)
            {
                WorldLocation home;
                if (HomeOf(member, leader, home))
                    homes[member->GetGUID()] = home;
                else
                    homes.erase(member->GetGUID());
                destinations[member->GetGUID()] = instanceId;
            }
        }
        if (!left.empty())
            ChatHandler(leader->GetSession()).PSendSysMessage("|cffff7f27Firepit Raid:|r left behind (offline, in a "
                "battleground or already teleporting): {}.", left);
        // The map's difficulty is the entering player's (ICC's four share the map): 10 normal for everyone.
        if (Group* group = leader->GetGroup())
            group->SetRaidDifficulty(RAID_DIFFICULTY_10MAN_NORMAL);
        for (Player* member : members)
        {
            // Any other Icecrown Citadel lock (an earlier test's, a real one) would turn them away at the door
            // (InstanceMap::AddPlayerToMap: sent to their hearth); the test's never counts, so none is kept.
            member->SetPendingBind(0, 0);
            for (Difficulty difficulty : { RAID_DIFFICULTY_10MAN_NORMAL, RAID_DIFFICULTY_25MAN_NORMAL,
                RAID_DIFFICULTY_10MAN_HEROIC, RAID_DIFFICULTY_25MAN_HEROIC })
                if (InstancePlayerBind* bind = sInstanceSaveMgr->PlayerGetBoundInstance(member->GetGUID(), MAP_ICC,
                    difficulty); bind && bind->save && bind->save->GetInstanceId() != instanceId)
                    sInstanceSaveMgr->PlayerUnbindInstance(member->GetGUID(), MAP_ICC, difficulty, true, member);
            member->SetRaidDifficulty(RAID_DIFFICULTY_10MAN_NORMAL);
            if (!member->GetGroup())
                member->SendRaidDifficulty(false);
        }
        // GM mode's teleport: the map's own rules (level 80, a raid group) not asked; the instance lets in up to 40
        // (FirepitRaid::MaxPlayers). Rows of five, facing him.
        for (std::size_t i = 0; i < members.size(); ++i)
        {
            Ready(members[i]);
            float across = (float(i % ARRIVAL_ROW) - float(ARRIVAL_ROW - 1) / 2.0f) * ARRIVAL_SPREAD;
            float back = float(i / ARRIVAL_ROW) * ARRIVAL_SPREAD;
            members[i]->TeleportTo(MAP_ICC, ARRIVAL.GetPositionX() + back, ARRIVAL.GetPositionY() + across,
                ARRIVAL.GetPositionZ(), ARRIVAL.GetOrientation(), TELE_TO_GM_MODE);
            ChatHandler(members[i]->GetSession()).PSendSysMessage("|cffff7f27Firepit Raid:|r Lord Marrowgar, "
                "supercharged: {:.0f} million health, {:.2f}x damage. Nothing drops; you return 60 seconds after the "
                "fight.", BOSS_HEALTH * health * GroupShare(uint8(members.size())) / 1000000.0f, damage);
        }
        return true;
    }
}

// The test raid's map: its state made as it is created, its fight run every update, its trash taken away.
class titan_firepit_raid_map : public AllMapScript
{
public:
    titan_firepit_raid_map() : AllMapScript("titan_firepit_raid_map", { ALLMAPHOOK_ON_CREATE_MAP,
        ALLMAPHOOK_ON_DESTROY_INSTANCE, ALLMAPHOOK_ON_MAP_UPDATE, ALLMAPHOOK_ON_PLAYER_ENTER_ALL }) { }

    void OnCreateMap(Map* map) override
    {
        if (map->GetId() != MAP_ICC || !map->GetInstanceId())
            return;
        Setup setup;
        {
            std::lock_guard guard(registryLock);
            auto found = setups.find(map->GetInstanceId());
            if (found == setups.end())
                return;
            setup = found->second;
        }
        Raid* raid = new Raid();
        raid->health = BOSS_HEALTH * setup.health * GroupShare(setup.players);
        raid->damage = setup.damage;
        map->CustomData.Set(DATA_KEY, raid);
        // An instance loads all its grids before this hook: Marrowgar and the hallway are already there.
        for (auto const& [spawnId, creature] : map->GetCreatureBySpawnIdStore())
            Note(raid, creature);
    }

    void OnDestroyInstance(MapInstanced* /*mapInstanced*/, Map* map) override
    {
        if (map->GetId() != MAP_ICC)
            return;
        std::lock_guard guard(registryLock);
        setups.erase(map->GetInstanceId());
        for (auto destination = destinations.begin(); destination != destinations.end();)
            destination = destination->second == map->GetInstanceId() ? destinations.erase(destination)
                : std::next(destination);
    }

    void OnMapUpdate(Map* map, uint32 diff) override
    {
        if (Raid* raid = RaidOf(map))
            Update(map, raid, diff);
    }

    // Anyone in it who did not come with .fpraid (a GM aside): sent home.
    void OnPlayerEnterAll(Map* map, Player* player) override
    {
        if (!RaidOf(map) || player->IsGameMaster())
            return;
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(player->GetGUID());
        if (destination == destinations.end() || destination->second != map->GetInstanceId())
            released.push_back(player->GetGUID());
    }
};

// Marrowgar found, the hallway's trash marked to go (both as they join the map).
class titan_firepit_raid_creature : public AllCreatureScript
{
public:
    titan_firepit_raid_creature() : AllCreatureScript("titan_firepit_raid_creature") { }

    void OnCreatureAddWorld(Creature* creature) override
    {
        if (Raid* raid = RaidOf(creature->GetMap()))
            Note(raid, creature);
    }
};

// Nothing drops; a Bone Spike broken bursts.
class titan_firepit_raid_unit : public UnitScript
{
public:
    titan_firepit_raid_unit() : UnitScript("titan_firepit_raid_unit", true, { UNITHOOK_ON_UNIT_DEATH }) { }

    void OnUnitDeath(Unit* unit, Unit* /*killer*/) override
    {
        Creature* creature = unit ? unit->ToCreature() : nullptr;
        Raid* raid = creature ? RaidOf(creature->GetMap()) : nullptr;
        if (!raid)
            return;
        creature->loot.clear();
        creature->RemoveDynamicFlag(UNIT_DYNFLAG_LOOTABLE);
        creature->RemoveUnitFlag(UNIT_FLAG_SKINNABLE);
        if (IsBoneSpike(creature->GetEntry()) && raid->stage == Stage::Fighting)
        {
            Warn(creature->GetMap(), raid, creature->GetPosition(), SPLINTER_RADIUS, SPLINTER_MS, SPLINTER_SHARE,
                Area::Danger, SPELL_LOG_SHRAPNEL, SPELL_SCHOOL_MASK_NORMAL, STYLE_CRACKED);
            Alert(creature->GetMap(), "A Bone Spike splinters - get clear!", RED);
        }
    }
};

// A Hero who releases their spirit in it is out: brought back alive (on the world's thread).
class titan_firepit_raid_player : public PlayerScript
{
public:
    titan_firepit_raid_player() : PlayerScript("titan_firepit_raid_player", {
        PLAYERHOOK_ON_PLAYER_RELEASED_GHOST }) { }

    void OnPlayerReleasedGhost(Player* player) override
    {
        if (!RaidOf(player->GetMap()))
            return;
        std::lock_guard guard(registryLock);
        released.push_back(player->GetGUID());
    }
};

class titan_firepit_raid_world : public WorldScript
{
public:
    titan_firepit_raid_world() : WorldScript("titan_firepit_raid_world", { WORLDHOOK_ON_UPDATE }) { }

    void OnUpdate(uint32 /*diff*/) override
    {
        std::vector<ObjectGuid> ghosts;
        std::vector<std::pair<ObjectGuid, uint32>> pending;
        {
            std::lock_guard guard(registryLock);
            if (released.empty() && unbinds.empty())
                return;
            ghosts.swap(released);
            pending.swap(unbinds);
        }
        std::vector<ObjectGuid> ghostsLater;
        for (ObjectGuid const& guid : ghosts)
        {
            Player* player = ObjectAccessor::FindConnectedPlayer(guid);
            if (!player)
                continue;
            if (player->IsBeingTeleported() || !player->IsInWorld())
            {
                ghostsLater.push_back(guid);
                continue;
            }
            SendHome(player, player->GetMapId() == MAP_ICC ? player->GetInstanceId() : Destination(guid));
        }
        std::vector<std::pair<ObjectGuid, uint32>> later;
        for (auto const& [guid, instanceId] : pending)
        {
            if (!instanceId)
                continue;
            Player* player = ObjectAccessor::FindConnectedPlayer(guid);
            if (player && player->GetMapId() == MAP_ICC && player->GetInstanceId() == instanceId)
                continue;
            if (player && player->IsBeingTeleported())
            {
                later.emplace_back(guid, instanceId);
                continue;
            }
            for (Difficulty difficulty : { RAID_DIFFICULTY_10MAN_NORMAL, RAID_DIFFICULTY_25MAN_NORMAL,
                RAID_DIFFICULTY_10MAN_HEROIC, RAID_DIFFICULTY_25MAN_HEROIC })
            {
                InstancePlayerBind* bind = sInstanceSaveMgr->PlayerGetBoundInstance(guid, MAP_ICC, difficulty);
                if (bind && bind->save && bind->save->GetInstanceId() == instanceId)
                    sInstanceSaveMgr->PlayerUnbindInstance(guid, MAP_ICC, difficulty, true, player);
            }
        }
        if (ghostsLater.empty() && later.empty())
            return;
        std::lock_guard guard(registryLock);
        released.insert(released.end(), ghostsLater.begin(), ghostsLater.end());
        unbinds.insert(unbinds.end(), later.begin(), later.end());
    }

private:
    static uint32 Destination(ObjectGuid guid)
    {
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(guid);
        return destination != destinations.end() ? destination->second : 0;
    }
};

using namespace Acore::ChatCommands;

// .fpraid [health] [damage] (GM): the test raid, for the GM's group. .fpraid onyxia [heroic]: Onyxia's Lair, the only
// way in for now (onyxia_raid.cpp).
class titan_firepit_raid_commands : public CommandScript
{
public:
    titan_firepit_raid_commands() : CommandScript("titan_firepit_raid_commands") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable raidTable =
        {
            { "onyxia", HandleOnyxia, SEC_GAMEMASTER, Console::No },
            { "",       HandleRaid,   SEC_GAMEMASTER, Console::No },
        };
        static ChatCommandTable rootTable =
        {
            { "fpraid", raidTable },
        };
        return rootTable;
    }

    // .fpraid onyxia [normal|heroic]: Normal is the lair's 10 player difficulty, Heroic its 25 player one.
    static bool HandleOnyxia(ChatHandler* handler, Optional<std::string_view> mode)
    {
        std::string which = mode ? std::string(*mode) : "normal";
        std::transform(which.begin(), which.end(), which.begin(), ::tolower);
        bool heroic = which == "heroic" || which == "hc" || which == "h";
        if (!heroic && which != "normal" && which != "n")
        {
            handler->SendSysMessage("Usage: .fpraid onyxia [normal|heroic]");
            return true;
        }
        return OnyxiaRaid::Command(handler, heroic);
    }

    static bool HandleRaid(ChatHandler* handler, Optional<float> health, Optional<float> damage)
    {
        float h = std::clamp(health.value_or(HEALTH_DEFAULT), MULTIPLIER_LEAST, MULTIPLIER_MOST);
        float d = std::clamp(damage.value_or(DAMAGE_DEFAULT), MULTIPLIER_LEAST, MULTIPLIER_MOST);
        Player* gm = handler->GetSession()->GetPlayer();
        std::vector<Player*> members;
        std::string left, why;
        Gather(gm, members, left);
        // Alone: straight in. A group: the Firepit's ready check first; all accepting, the group as it is then goes
        // (StartRaid gathers it again).
        if (members.size() <= 1)
        {
            if (!StartRaid(gm, h, d, why))
                handler->SendSysMessage(why);
            return true;
        }
        auto start = [h, d](Player* leader, std::string& reason) { return StartRaid(leader, h, d, reason); };
        if (!Firepit::Propose(gm, members, "Lord Marrowgar's test raid", start, why))
        {
            handler->SendSysMessage("|cffff7f27Firepit Raid:|r " + why);
            return true;
        }
        handler->PSendSysMessage("|cffff7f27Firepit Raid:|r ready check sent to {} players (40 seconds). Everyone "
            "goes in once all have accepted.", members.size());
        if (!left.empty())
            handler->PSendSysMessage("|cffff7f27Firepit Raid:|r not asked (offline, in a battleground or already "
                "teleporting): {}.", left);
        return true;
    }
};

void AddSC_firepit_raid()
{
    new titan_firepit_raid_map();
    new titan_firepit_raid_creature();
    new titan_firepit_raid_unit();
    new titan_firepit_raid_player();
    new titan_firepit_raid_world();
    new titan_firepit_raid_commands();
}
