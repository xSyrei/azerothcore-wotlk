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

#include "onyxia_raid.h"
#include "firepit.h"
#include "AllCreatureScript.h"
#include "Chat.h"
#include "Containers.h"
#include "Creature.h"
#include "CreatureScript.h"
#include "DatabaseEnv.h"
#include "DBCStores.h"
#include "GameObject.h"
#include "Group.h"
#include "InstanceSaveMgr.h"
#include "InstanceScript.h"
#include "Map.h"
#include "MapMgr.h"
#include "ObjectAccessor.h"
#include "Player.h"
#include "Random.h"
#include "ScriptedCreature.h"
#include "ScriptMgr.h"
#include "Spell.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "TemporarySummon.h"
#include "WorldPacket.h"
#include "WorldScript.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <mutex>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>

// Onyxia's Lair, Emberforge's first raid: flex 10-40 Heroes at level 60, Normal (the map's "10 Player" difficulty)
// and Heroic (its "25 Player" one), each its own weekly lockout. Either lets in up to 40 (MaxPlayers, through the
// Firepit's InstanceOverride dispatcher); the raid is scaled as a dungeon is (dungeon_scaling.cpp: the Onyxian
// Warders, whelps and guards at level 60), and Onyxia's health set outright: NORMAL_HEALTH or HEROIC_HEALTH for 10,
// by the raid's size at the pull (GroupShare: 40 Heroes 3.5 times as much). Her swing and her brood's are set
// outright (MELEE_*, WHELP_SWING, GUARD_SWING), and so is every mechanic's damage (set amounts, not shares of a
// Hero's health, so gear counts: sized for a damage dealer's 10-15K health at item level 150, the deadly ones past
// it; Heroic's HEROIC_SCALE more). Her loot is her own: the stock tables (10184's on Normal, 36538's on Heroic),
// rolled for by the group, their gear raised to item level 150 and 162 at start-up (titan_onyxia_raid_loot).
// The only way in, for now, is a GM's .fpraid onyxia (StartRaid): the lair stays closed (titan_locked_raids.sql) to
// all but those it sent (OnyxiaRaid::Destination).
//
// The lair: six clutches of eggs (the stock eggs, gathered: CLUTCHES) in a horseshoe on its south side. Each clutch
// has a bait pad at its mouth and a Deep Breath lane: from a hover point across the room, through the pad, into the
// clutch, passing about 10 yards beside the middle (where she lands) so the landing spot stays clear.
// A clutch is cold, warmed (Heroic: a Hero standing in it LINGER_MS, or a Lair Guard's Stoke the Clutch), cracking
// (Heroic's 15%), or burned (its eggs gone for good). Warmed clutches hatch a whelp pack when she takes off and when
// she lands, and go cold.
//
// 100-70% Ground: Cleave and Flame Breath before her (her tank's to take), Tail Sweep behind (knocked back), Wing
//   Buffet before her (Normal) or Wing Gust on a marked flank (Heroic: 3 sec to leave it). A Lair Guard at the pull;
//   on Heroic one every GUARD_EVERY_MS that walks to a clutch and casts Stoke the Clutch (5 sec): interrupt it or taunt
//   it away, or the clutch warms.
// 70-40% Air: she rises. Fireballs at random Heroes (spread: a splash), whelp packs, Lair Guards (Blast Nova: out of
//   the circle). Deep Breath every BREATH_EVERY_MS: one alcove lit (Heroic two), a Hero marked: they stand on a lit
//   alcove's pad, and at the lock her breath runs down that lane and burns the clutch (a miss: it hatches instead).
//   Normal's lane cools; Heroic's stays scorched (burning) and the marked Hero chose which, each pass meets a guard
//   or a whelp pack, and she dips into melee reach after each breath. Heroic lands only after two breaths.
// 40-0% Ground: she lands in the middle. Bellowing Roar every ROAR_EVERY_MS fears the raid; Normal: fissures laid
//   as it roars erupt FISSURE_AFTER_FEAR_MS after the fear ends. Heroic: the scorched lanes light up and erupt in the
//   order they were burned.
// 15% The Last Clutch (Heroic): Lair Guards pour in, every surviving clutch cracks, she rises for one last breath.
//   The marked Hero picks: an occupied clutch's pad (burn it: its lane erupts once, after the next roar) or a
//   scorched lane's (keep the floor open). She lands, the surviving clutches hatch, she roars, the lanes erupt, and the
//   guards' Blast Novas follow the fear.
// Berserk at ENRAGE_MS: everything she and hers deal BERSERK times.
namespace
{
    constexpr uint32 MAP_LAIR = 249;
    constexpr uint32 NPC_ONYXIA = 10184, NPC_ONYXIA_25 = 36538;
    constexpr uint32 NPC_WHELP = 11262, NPC_WHELP_25 = 36566;
    constexpr uint32 NPC_GUARD = 36561, NPC_GUARD_25 = 36571;
    constexpr uint32 NPC_LOOK = 910141;                 // titan_firepit.sql: invisible, a look's source
    constexpr uint32 GO_EGG = 176511;
    constexpr uint32 DATA_ONYXIA = 0;                   // onyxias_lair.h
    constexpr uint32 DATA_STOKED = 1;                   // a guard's Stoke the Clutch done (its clutch)

    // Client spells (patch_runes.py: Onyxia's Lair): the casts Heroes see, and her blows' names in the log.
    constexpr uint32 SPELL_STOKE = 92000, SPELL_DEEP_BREATH = 92001, SPELL_FLAME_BREATH = 92002;
    constexpr uint32 SPELL_TAIL_SWEEP = 92003, SPELL_WING_GUST = 92004, SPELL_FIREBALL = 92005;
    constexpr uint32 SPELL_BLAST_NOVA = 92006, SPELL_ERUPTION = 92007, SPELL_SCORCHED = 92008;
    constexpr uint32 SPELL_CLEAVE = 92009, SPELL_WING_BUFFET = 92010;
    constexpr uint32 SPELL_BELLOWING_ROAR = 18431;      // the stock roar: its fear (3 sec)
    constexpr uint32 SPELL_BERSERK = 26662;             // its look (the damage ours)
    constexpr uint32 LOOK_BURST = 16079;          // Fire Nova's look
    constexpr uint32 LOOK_WHELP_SPAWN_IN = 15750;

    // titan_firepit.sql's decals: GO_DECAL_FIRST + colour x 16 + shape, their textures from GO_STYLE_FIRST, the long
    // red lines from GO_LINE_FIRST (33 lengths, 6 to 70 yards at a yard's half-width) and their textures.
    constexpr uint32 GO_DECAL_FIRST = 910160, DECALS_A_COLOUR = 16;
    constexpr uint32 GO_STYLE_FIRST = 910256, STYLE_OBJECTS = 48, DECAL_SHAPES = 8;
    constexpr uint32 GO_LINE_FIRST = 911000, GO_LINE_STYLE_FIRST = 911050, LINE_LENGTHS = 33;
    // The bait pad's marker (titan_onyxia_raid.sql; client-patch patch_runes OnyxiaBaitBeacon): a violet and cyan
    // vortex on the floor, a beam of light standing on it; a yard of radius, laid at the pad's.
    constexpr uint32 GO_BAIT_BEACON = 911744;
    enum Shape : uint8 { SHAPE_CIRCLE = 0, SHAPE_RING = 1, SHAPE_CONE90 = 2, SHAPE_HALF = 4 };
    enum Colour : uint8 { COLOUR_DANGER = 0, COLOUR_SAFE = 1, COLOUR_INTERRUPT = 3, COLOUR_ARCANE = 4 };
    enum Style : uint8 { STYLE_PLAIN = 0, STYLE_RUNIC = 1, STYLE_CRACKED = 2, STYLE_HAZARD = 3, STYLE_SWIRL = 4 };
    constexpr float DECAL_LIFT = 0.15f;
    constexpr float LANE_PIECE = 27.0f;                 // a lane laid in pieces this long (each on its own floor)

    // The raid's size and health.
    constexpr uint32 FLEX_LEAST = 10, FLEX_MOST = 40;
    constexpr float NORMAL_HEALTH = 95000000.0f, HEROIC_HEALTH = 150000000.0f;    // a raid of 10's
    // Of her health (Normal for 10: a whelp 47,500, a guard 427,500).
    constexpr float WHELP_SHARE = 0.0025f, GUARD_SHARE = 0.015f;
    constexpr float MELEE_NORMAL = 5500.0f, MELEE_HEROIC = 7400.0f, MELEE_SPREAD = 0.1f;
    // Her brood's swings, set outright as hers (Heroic's HEROIC_ADDS more): a dungeon's whelp hit for a few hundred.
    constexpr float WHELP_SWING = 1300.0f, GUARD_SWING = 3000.0f;
    constexpr float HEROIC_SCALE = 1.2f, HEROIC_ADDS = 1.25f, BERSERK = 5.0f;
    constexpr uint32 ENRAGE_MS = 600000;

    // The lair (the stock script's): its middle, the west tunnel the guards come from.
    Position const CENTER(-10.6f, -219.4f, -87.0f);
    // .fpraid onyxia: the lair's entrance (areatrigger_teleport 2848's), Heroes set down in rows of five from it.
    Position const ENTRANCE(29.1607f, -71.3372f, -8.18032f, 4.58f);
    constexpr uint32 ARRIVAL_ROW = 5;
    constexpr float ARRIVAL_SPREAD = 2.5f;
    constexpr uint8 ENTRY_LEVEL = 60;
    Position const TUNNEL(-134.4f, -213.7f, -70.2f);
    Position const TUNNEL_INNER(-120.0f, -213.0f, -76.0f);
    // The clutches (the stock eggs gathered into six) and the side each lane passes the middle on.
    struct ClutchSpot
    {
        float x, y, z;
        float radius;
        float side;                                     // the lane's hover point turned this far (radians)
    };
    constexpr std::array<ClutchSpot, 6> CLUTCHES = { {
        { -47.2f, -158.7f, -92.4f, 17.0f, 0.4f },
        { -81.0f, -166.8f, -93.7f, 15.0f, -0.4f },
        { -104.1f, -187.5f, -93.4f, 18.0f, 0.4f },
        { -107.6f, -228.4f, -94.1f, 18.0f, -0.4f },
        { -92.3f, -256.9f, -93.3f, 17.0f, 0.4f },
        { -50.0f, -269.1f, -92.8f, 18.0f, -0.4f },
    } };
    char const* const CLUTCH_NAMES[] = { "the north-east clutch", "the north clutch", "the north-west clutch",
        "the west clutch", "the south-west clutch", "the south clutch" };
    constexpr float HOVER_RADIUS = 34.0f, HOVER_HEIGHT = 18.0f, PAD_IN = 22.0f, PAD_RADIUS = 4.5f;
    constexpr float LANE_HALF = 4.5f, LANE_PAST = 10.0f, CLUTCH_LINGER_RADIUS = 12.0f;

    // Her ground rotation (ms; damage dealt, before Heroic's and resistances).
    constexpr uint32 CLEAVE_EVERY_MS = 7000, FLAME_FIRST_MS = 10000, FLAME_EVERY_MS = 14000, FLAME_MS = 1500;
    constexpr uint32 SWEEP_FIRST_MS = 14000, SWEEP_EVERY_MS = 17000, SWEEP_MS = 1500;
    constexpr uint32 WING_FIRST_MS = 18000, WING_EVERY_MS = 22000, BUFFET_MS = 1500, GUST_MS = 3000;
    constexpr float CLEAVE_REACH = 10.0f, CLEAVE_TANK = 6000.0f, CLEAVE_OTHERS = 9000.0f;
    constexpr float FLAME_REACH = 30.0f, FLAME_TANK = 9000.0f, FLAME_OTHERS = 20000.0f;
    constexpr float SWEEP_REACH = 22.0f, SWEEP_DAMAGE = 7000.0f, SWEEP_KNOCK = 25.0f, SWEEP_KNOCK_HEROIC = 32.0f;
    constexpr float BUFFET_REACH = 20.0f, BUFFET_DAMAGE = 3500.0f, BUFFET_KNOCK = 10.0f;
    constexpr float GUST_REACH = 26.0f, GUST_DAMAGE = 7000.0f, GUST_KNOCK = 20.0f;
    // The guards (Heroic: they stoke clutches).
    constexpr uint32 GUARD_FIRST_MS = 20000, GUARD_EVERY_MS = 40000, AIR_GUARD_FIRST_MS = 25000;
    constexpr uint32 AIR_GUARD_EVERY_MS = 45000, PULLED_MS = 15000, STOKE_AGAIN_MS = 4000, LINGER_MS = 3000;
    constexpr uint32 NOVA_FIRST_MS = 12000, NOVA_EVERY_MS = 18000;
    constexpr float NOVA_RADIUS = 12.0f, NOVA_DAMAGE = 8000.0f, STOKE_REACH = 6.0f;
    // The air.
    constexpr uint32 FIREBALL_EVERY_MS = 4000, FIREBALL_EVERY_HEROIC_MS = 3300;
    constexpr uint32 BREATH_FIRST_MS = 18000, BREATH_EVERY_MS = 35000, BAIT_MS = 7000, BAIT_HEROIC_MS = 8000;
    constexpr uint32 LOCK_MS = 3000, COOL_MS = 6000, DIP_MS = 6000, PACK_FIRST_MS = 6000, PACK_EVERY_MS = 30000;
    constexpr uint32 PACK_EVERY_HEROIC_MS = 25000, OVERLAP_LEAD_MS = 2000, HEROIC_BREATHS = 2;
    constexpr float FIREBALL_TARGET = 5500.0f, FIREBALL_SPLASH = 4000.0f, FIREBALL_RADIUS = 8.0f;
    constexpr float BREATH_DAMAGE = 40000.0f, SCORCHED_DAMAGE = 1000.0f;    // scorched: a second
    constexpr float FLY_SPEED = 14.0f, DASH_SPEED = 26.0f, DIP_HEIGHT = 4.0f;
    // The landing.
    constexpr uint32 ROAR_FIRST_MS = 4000, ROAR_EVERY_MS = 25000, FEAR_MS = 3000, FISSURE_AFTER_FEAR_MS = 3000;
    constexpr uint32 LANE_GAP_MS = 2500, NOVA_AFTER_FEAR_MS = 5000;
    constexpr float FISSURE_RADIUS = 5.0f, FISSURE_SPREAD = 32.0f;
    constexpr float FISSURE_DAMAGE = 11000.0f, LANE_ERUPT_DAMAGE = 14000.0f;
    // The Last Clutch (Heroic, 15%).
    constexpr uint32 LAST_BAIT_MS = 9000;
    constexpr uint8 LAST_PCT = 15;
    constexpr uint32 TICK_MS = 250;
    constexpr float LANDED_WITHIN = 3.0f;               // a landing this near its spot is down
    constexpr uint32 GROUP_OVERLAP = 1;                 // the scheduler's: a Heroic pass's guard or pack

    enum Phase : uint8 { PHASE_GROUND, PHASE_AIR, PHASE_LANDED };
    enum ClutchState : uint8 { CLUTCH_COLD, CLUTCH_WARM, CLUTCH_CRACKING, CLUTCH_BURNED };
    enum Points : uint32 { POINT_TAKEOFF = 1, POINT_HOVER, POINT_LANE, POINT_DIP, POINT_LAND };
    enum Actions : int32 { ACTION_NOVA = 1, ACTION_STOKE = 2, ACTION_FIGHT = 3 };

    float Dist2d(Position const& a, float x, float y)
    {
        return std::hypot(a.GetPositionX() - x, a.GetPositionY() - y);
    }

    // ---- The raid's registry: its instances, the size its Onyxia was pulled at, her berserk --------------------

    struct RaidState
    {
        uint32 players = 0;                             // locked at the pull (0: the instance's own count)
        bool berserk = false;
    };
    std::mutex registryLock;
    std::unordered_map<uint32, RaidState> raids;
    std::unordered_map<ObjectGuid, uint32> destinations;   // who .fpraid onyxia sent where (the lair's instance)

    bool IsLair(Map const* map)
    {
        return map && map->GetId() == MAP_LAIR && map->GetInstanceId();
    }

    bool IsHeroicLair(Map const* map)
    {
        return map && map->GetDifficulty() == RAID_DIFFICULTY_25MAN_NORMAL;
    }

    uint32 RaidSize(Map const* map)
    {
        uint32 locked = 0;
        {
            std::lock_guard guard(registryLock);
            auto raid = raids.find(map->GetInstanceId());
            if (raid != raids.end())
                locked = raid->second.players;
        }
        uint32 count = locked ? locked : map->GetPlayersCountExceptGMs();
        return std::clamp(count, FLEX_LEAST, FLEX_MOST);
    }

    bool Berserk(Map const* map)
    {
        std::lock_guard guard(registryLock);
        auto raid = raids.find(map->GetInstanceId());
        return raid != raids.end() && raid->second.berserk;
    }

    void SetLocked(Map const* map, uint32 players, bool berserk)
    {
        std::lock_guard guard(registryLock);
        RaidState& raid = raids[map->GetInstanceId()];
        raid.players = players;
        raid.berserk = berserk;
    }

    float GroupShare(uint32 players)
    {
        return float(2 + players) / 12.0f;
    }

    float BossHealth(Map const* map)
    {
        return (IsHeroicLair(map) ? HEROIC_HEALTH : NORMAL_HEALTH) * GroupShare(RaidSize(map));
    }

    bool IsOnyxia(Creature const* creature)
    {
        return creature->GetEntry() == NPC_ONYXIA || creature->GetEntry() == NPC_ONYXIA_25;
    }

    bool IsWhelp(Creature const* creature)
    {
        return creature->GetEntry() == NPC_WHELP || creature->GetEntry() == NPC_WHELP_25;
    }

    bool IsGuard(Creature const* creature)
    {
        return creature->GetEntry() == NPC_GUARD || creature->GetEntry() == NPC_GUARD_25;
    }

    // A blow's damage: Heroic's more, her berserk's.
    float Scaled(Map const* map, float damage)
    {
        return damage * (IsHeroicLair(map) ? HEROIC_SCALE : 1.0f) * (Berserk(map) ? BERSERK : 1.0f);
    }

    // ---- Harm, decals, looks, the boss mods ------------------------------------------------------------------------

    std::vector<Player*> Heroes(Map* map)
    {
        std::vector<Player*> heroes;
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (player->IsAlive() && !player->IsGameMaster())
                    heroes.push_back(player);
        return heroes;
    }

    // A blow's set damage (resisted and absorbed as a spell's) under the spell's name in the combat log.
    void Hurt(Unit* attacker, Player* hero, float amount, uint32 logSpell,
        SpellSchoolMask school = SPELL_SCHOOL_MASK_FIRE)
    {
        if (!attacker || !hero->IsAlive())
            return;
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        // DealDamage asks nothing of immunities: Ice Block, Divine Shield, Deterrence and the like are honoured here.
        if (hero->IsImmunedToDamageOrSchool(school))
        {
            attacker->SendSpellDamageImmune(hero, logSpell);
            return;
        }
        float taken = hero->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN, school);
        DamageInfo damage(attacker, hero, uint32(Scaled(hero->GetMap(), amount) * taken),
            spell, school, SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
            damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
    }

    float FloorAt(Map* map, float x, float y, float z)
    {
        float floor = map->GetHeight(x, y, z + 8.0f);
        return floor > INVALID_HEIGHT ? floor : z;
    }

    ObjectGuid Lay(Map* map, uint32 entry, float x, float y, float z, float facing, float scale)
    {
        GameObject* go = new GameObject();
        if (!go->Create(map->GenerateLowGuid<HighGuid::GameObject>(), entry, map, PHASEMASK_NORMAL, x, y,
            FloorAt(map, x, y, z) + DECAL_LIFT, facing, G3D::Quat(0.0f, 0.0f, std::sin(facing / 2.0f),
            std::cos(facing / 2.0f)), 100, GO_STATE_READY))
        {
            delete go;
            return ObjectGuid::Empty;
        }
        go->SetObjectScale(scale);
        go->SetRespawnTime(0);
        go->SetSpawnedByDefault(false);
        if (!map->AddToMap(go))
        {
            delete go;
            return ObjectGuid::Empty;
        }
        return go->GetGUID();
    }

    // A shape's outline in its colour (and texture, past plain), `radius` yards.
    void Decal(Map* map, std::vector<ObjectGuid>& into, uint8 shape, uint8 colour, uint8 style, Position const& at,
        float facing, float radius)
    {
        float x = at.GetPositionX(), y = at.GetPositionY(), z = at.GetPositionZ();
        if (ObjectGuid guid = Lay(map, GO_DECAL_FIRST + colour * DECALS_A_COLOUR + shape, x, y, z, facing, radius))
            into.push_back(guid);
        if (style != STYLE_PLAIN)
            if (ObjectGuid guid = Lay(map, GO_STYLE_FIRST + uint32(style - 1) * STYLE_OBJECTS + colour * DECAL_SHAPES
                + shape, x, y, z, facing, radius))
                into.push_back(guid);
    }

    // A red line from `from` along `facing`, `length` yards, `half` yards either side: in pieces, each on its floor.
    void LayLine(Map* map, std::vector<ObjectGuid>& into, Position const& from, float facing, float length,
        float half, uint8 style)
    {
        float c = std::cos(facing), s = std::sin(facing);
        for (float along = 0.0f; along < length; along += LANE_PIECE)
        {
            float piece = std::min(LANE_PIECE, length - along);
            float halves = piece / half;
            uint32 index = uint32(std::clamp(std::lround((halves - 6.0f) / 2.0f), 0L, long(LINE_LENGTHS - 1)));
            float x = from.GetPositionX() + along * c, y = from.GetPositionY() + along * s;
            float mid = FloorAt(map, x + piece / 2.0f * c, y + piece / 2.0f * s, from.GetPositionZ());
            if (ObjectGuid guid = Lay(map, GO_LINE_FIRST + index, x, y, mid, facing, half))
                into.push_back(guid);
            if (style != STYLE_PLAIN)
                if (ObjectGuid guid = Lay(map, GO_LINE_STYLE_FIRST + uint32(style - 1) * LINE_LENGTHS + index, x, y,
                    mid, facing, half))
                    into.push_back(guid);
        }
    }

    void Unlay(Map* map, std::vector<ObjectGuid>& decals)
    {
        for (ObjectGuid const& guid : decals)
            if (GameObject* go = map->GetGameObject(guid))
                go->Delete();
        decals.clear();
    }

    void Look(Map* map, Position const& at, uint32 spell = LOOK_BURST)
    {
        if (TempSummon* source = map->SummonCreature(NPC_LOOK, at, nullptr, 3000))
        {
            source->SetFaction(35);
            source->CastSpell(source, spell, true);
        }
    }

    // The boss mods add-on (Emberforge_BossMods, EFBM): bars, warnings, status lines.
    void Mod(Map* map, std::string const& payload)
    {
        std::string const message = std::string("EFBM\t") + payload;
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
            {
                WorldPacket data;
                ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
                player->SendDirectMessage(&data);
            }
    }

    void ModBar(Map* map, std::string const& id, uint32 ms, std::string const& label, char const* icon)
    {
        Mod(map, "B~" + id + "~" + std::to_string(ms) + "~" + label + "~" + icon);
    }

    void ModWarn(Map* map, std::string const& text, char const* colour = "ff7020")
    {
        Mod(map, "W~" + text + "~" + colour);
    }

    // In a cone before `from` (facing, half arc, reach).
    bool InCone(Unit const* from, float facing, float halfArc, float reach, Unit const* hero)
    {
        if (from->GetExactDist2d(hero) > reach + hero->GetCombatReach())
            return false;
        float angle = Position::NormalizeOrientation(from->GetAngle(hero) - facing);
        if (angle > float(M_PI))
            angle -= 2.0f * float(M_PI);
        return std::fabs(angle) <= halfArc;
    }

    // Within `half` yards of the segment from `a` along `facing`, `length` yards.
    bool InLine(Position const& a, float facing, float length, float half, Unit const* hero)
    {
        float dx = hero->GetPositionX() - a.GetPositionX(), dy = hero->GetPositionY() - a.GetPositionY();
        float along = dx * std::cos(facing) + dy * std::sin(facing);
        float across = -dx * std::sin(facing) + dy * std::cos(facing);
        return along >= -half && along <= length + half && std::fabs(across) <= half + hero->GetCombatReach() * 0.5f;
    }

    // ---- A clutch's lane ---------------------------------------------------------------------------------------

    Position ClutchAt(uint8 clutch)
    {
        ClutchSpot const& spot = CLUTCHES[clutch];
        return Position(spot.x, spot.y, spot.z);
    }

    // Where she hovers to breathe down a clutch's lane (on the floor; her height added as she flies).
    Position HoverAt(uint8 clutch)
    {
        ClutchSpot const& spot = CLUTCHES[clutch];
        float toward = std::atan2(spot.y - CENTER.GetPositionY(), spot.x - CENTER.GetPositionX());
        float angle = toward + float(M_PI) + spot.side;
        return Position(CENTER.GetPositionX() + HOVER_RADIUS * std::cos(angle),
            CENTER.GetPositionY() + HOVER_RADIUS * std::sin(angle), CENTER.GetPositionZ());
    }

    float LaneFacing(uint8 clutch)
    {
        Position hover = HoverAt(clutch);
        return std::atan2(CLUTCHES[clutch].y - hover.GetPositionY(), CLUTCHES[clutch].x - hover.GetPositionX());
    }

    float LaneLength(uint8 clutch)
    {
        return Dist2d(HoverAt(clutch), CLUTCHES[clutch].x, CLUTCHES[clutch].y) + LANE_PAST;
    }

    // The clutch's bait pad: on its lane, at its mouth.
    Position PadAt(uint8 clutch)
    {
        float facing = LaneFacing(clutch);
        float x = CLUTCHES[clutch].x - PAD_IN * std::cos(facing), y = CLUTCHES[clutch].y - PAD_IN * std::sin(facing);
        return Position(x, y, CENTER.GetPositionZ());
    }
}

namespace OnyxiaRaid
{
    bool IsRaid(Map const* map)
    {
        return IsLair(map);
    }

    float FixedHealth(Creature const* creature)
    {
        Map const* map = creature ? creature->FindMap() : nullptr;
        if (!IsLair(map))
            return 0.0f;
        if (IsOnyxia(creature))
            return BossHealth(map);
        if (IsWhelp(creature))
            return BossHealth(map) * WHELP_SHARE;
        if (IsGuard(creature))
            return BossHealth(map) * GUARD_SHARE;
        return 0.0f;
    }

    float DamageMultiplier(Creature const* creature)
    {
        Map const* map = creature ? creature->FindMap() : nullptr;
        if (!IsLair(map))
            return 1.0f;
        return (IsHeroicLair(map) ? HEROIC_ADDS : 1.0f) * (Berserk(map) ? BERSERK : 1.0f);
    }

    uint32 MeleeSwing(Unit const* target, Unit const* attacker)
    {
        Creature const* enemy = attacker ? attacker->ToCreature() : nullptr;
        if (!enemy || !IsLair(enemy->FindMap()) || !target || !target->GetCharmerOrOwnerPlayerOrPlayerItself())
            return 0;
        Map const* map = enemy->FindMap();
        bool heroic = IsHeroicLair(map);
        float swing;
        if (IsOnyxia(enemy))
            swing = heroic ? MELEE_HEROIC : MELEE_NORMAL;
        else if (IsWhelp(enemy))
            swing = WHELP_SWING * (heroic ? HEROIC_ADDS : 1.0f);
        else if (IsGuard(enemy))
            swing = GUARD_SWING * (heroic ? HEROIC_ADDS : 1.0f);
        else
            return 0;
        swing *= (Berserk(map) ? BERSERK : 1.0f) * frand(1.0f - MELEE_SPREAD, 1.0f + MELEE_SPREAD);
        return uint32(std::max(1.0f, swing));
    }

    uint32 MaxPlayers(uint32 instanceId)
    {
        std::lock_guard guard(registryLock);
        return raids.count(instanceId) ? FLEX_MOST : 0;
    }

    uint32 Destination(Player* player, uint32 mapId)
    {
        if (mapId != MAP_LAIR || !player)
            return 0;
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(player->GetGUID());
        if (destination == destinations.end())
            return 0;
        // Its save gone (the weekly reset): the door is shut to them again.
        if (!sInstanceSaveMgr->GetInstanceSave(destination->second))
        {
            destinations.erase(destination);
            return 0;
        }
        return destination->second;
    }
}

// ---- The way in: .fpraid onyxia ------------------------------------------------------------------------------------

namespace
{
    // A GM account: tests the lair as often as it likes (its weekly lock dropped at the door).
    bool Tester(Player* member)
    {
        return member->GetSession() && member->GetSession()->GetSecurity() >= SEC_GAMEMASTER;
    }

    // The GM's whole group (or the GM alone), as they are; those offline, in a battleground, already teleporting,
    // under level 60 or locked to this difficulty's lair this week are left (named in `left`).
    void Gather(Player* leader, Difficulty difficulty, std::vector<Player*>& members, std::string& left)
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
            char const* why = nullptr;
            InstancePlayerBind* bind = sInstanceSaveMgr->PlayerGetBoundInstance(member->GetGUID(), MAP_LAIR,
                difficulty);
            if (!member->IsInWorld() || !member->GetSession() || member->IsBeingTeleported()
                || member->InBattleground())
                why = "offline, in a battleground or teleporting";
            else if (member->GetLevel() < ENTRY_LEVEL && !member->IsGameMaster())
                why = "under level 60";
            else if (bind && bind->perm && !Tester(member))
                why = "locked out this week";
            else if (members.size() >= FLEX_MOST)
                why = "the raid is full";
            if (why)
            {
                left += (left.empty() ? "" : ", ") + member->GetName() + " (" + why + ")";
                continue;
            }
            members.push_back(member);
        }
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

    bool StartLair(Player* leader, bool heroic, std::string& why)
    {
        Difficulty const difficulty = heroic ? RAID_DIFFICULTY_25MAN_NORMAL : RAID_DIFFICULTY_10MAN_NORMAL;
        std::vector<Player*> members;
        std::string left;
        Gather(leader, difficulty, members, left);
        if (members.empty())
        {
            why = "No one in the group can go" + (left.empty() ? std::string(".") : ": " + left + ".");
            return false;
        }
        uint32 instanceId = sMapMgr->GenerateInstanceId();
        if (!sInstanceSaveMgr->AddInstanceSave(MAP_LAIR, instanceId, difficulty))
        {
            why = "Onyxia's Lair could not be opened.";
            return false;
        }
        {
            std::lock_guard guard(registryLock);
            raids[instanceId] = RaidState();            // its 40 player cap from the first to arrive
            for (Player* member : members)
                destinations[member->GetGUID()] = instanceId;
        }
        if (!left.empty())
            ChatHandler(leader->GetSession()).PSendSysMessage("|cffff7f27Onyxia's Lair:|r left behind: {}.", left);
        // The instance's difficulty is the entering player's: everyone's set to it.
        if (Group* group = leader->GetGroup())
            group->SetRaidDifficulty(difficulty);
        for (Player* member : members)
        {
            // A lair they were only passing through (not locked) would turn them away at the door
            // (InstanceMap::AddPlayerToMap); a lock (perm) kept them out above, a GM account's is dropped.
            member->SetPendingBind(0, 0);
            for (Difficulty each : { RAID_DIFFICULTY_10MAN_NORMAL, RAID_DIFFICULTY_25MAN_NORMAL })
                if (InstancePlayerBind* bind = sInstanceSaveMgr->PlayerGetBoundInstance(member->GetGUID(),
                    MAP_LAIR, each); bind && (!bind->perm || Tester(member)) && bind->save
                    && bind->save->GetInstanceId() != instanceId)
                    sInstanceSaveMgr->PlayerUnbindInstance(member->GetGUID(), MAP_LAIR, each, true, member);
            member->SetRaidDifficulty(difficulty);
            if (!member->GetGroup())
                member->SendRaidDifficulty(false);
        }
        LOG_INFO("module", "Onyxia's Lair: {} opens instance {} ({}) for {} players.", leader->GetName(), instanceId,
            heroic ? "Heroic" : "Normal", members.size());
        // GM mode's teleport (the door's own rules not asked; the instance lets in up to 40): rows of five inside the
        // entrance, facing in. One the core refuses is told, and named to the leader (the worldserver log says why).
        std::string refused;
        std::size_t sent = 0;
        for (std::size_t i = 0; i < members.size(); ++i)
        {
            Ready(members[i]);
            float across = (float(i % ARRIVAL_ROW) - float(ARRIVAL_ROW - 1) / 2.0f) * ARRIVAL_SPREAD;
            float back = float(i / ARRIVAL_ROW) * ARRIVAL_SPREAD;
            float facing = ENTRANCE.GetOrientation();
            ChatHandler chat(members[i]->GetSession());
            if (!members[i]->TeleportTo(MAP_LAIR,
                ENTRANCE.GetPositionX() - back * std::cos(facing) - across * std::sin(facing),
                ENTRANCE.GetPositionY() - back * std::sin(facing) + across * std::cos(facing),
                ENTRANCE.GetPositionZ(), facing, TELE_TO_GM_MODE))
            {
                LOG_WARN("module", "Onyxia's Lair: the teleport of {} into instance {} was refused.",
                    members[i]->GetName(), instanceId);
                refused += (refused.empty() ? "" : ", ") + members[i]->GetName();
                chat.SendSysMessage("|cffff7f27Onyxia's Lair:|r the teleport was refused.");
                std::lock_guard guard(registryLock);
                destinations.erase(members[i]->GetGUID());
                continue;
            }
            ++sent;
            chat.PSendSysMessage("|cffff7f27Onyxia's Lair ({}):|r {} Heroes. Her loot is rolled for. A lock is saved "
                "for the week once she dies.", heroic ? "Heroic" : "Normal", members.size());
        }
        if (!refused.empty())
            ChatHandler(leader->GetSession()).PSendSysMessage("|cffff7f27Onyxia's Lair:|r could not be sent in: {}.",
                refused);
        if (!sent)
        {
            why = "Every teleport into the lair was refused (the worldserver log names why).";
            return false;
        }
        return true;
    }
}

namespace OnyxiaRaid
{
    bool Command(ChatHandler* handler, bool heroic)
    {
        Player* gm = handler->GetSession() ? handler->GetSession()->GetPlayer() : nullptr;
        if (!gm)
            return false;
        Difficulty const difficulty = heroic ? RAID_DIFFICULTY_25MAN_NORMAL : RAID_DIFFICULTY_10MAN_NORMAL;
        std::vector<Player*> members;
        std::string left, why;
        Gather(gm, difficulty, members, left);
        // Alone: straight in. A group: the Firepit's ready check first; all accepting, the group as it is then goes
        // (StartLair gathers it again).
        if (members.size() <= 1)
        {
            if (!StartLair(gm, heroic, why))
                handler->SendSysMessage("|cffff7f27Onyxia's Lair:|r " + why);
            return true;
        }
        auto start = [heroic](Player* leader, std::string& reason) { return StartLair(leader, heroic, reason); };
        if (!Firepit::Propose(gm, members, heroic ? "Onyxia's Lair (Heroic)" : "Onyxia's Lair", start, why))
        {
            handler->SendSysMessage("|cffff7f27Onyxia's Lair:|r " + why);
            return true;
        }
        handler->PSendSysMessage("|cffff7f27Onyxia's Lair:|r ready check sent to {} players (40 seconds). Everyone "
            "goes in once all have accepted.", members.size());
        if (!left.empty())
            handler->PSendSysMessage("|cffff7f27Onyxia's Lair:|r not asked: {}.", left);
        return true;
    }
}

namespace
{
// ---- The Lair Guard ------------------------------------------------------------------------------------------------

// Normal: it fights, Blast Nova every NOVA_EVERY_MS (a circle about it, NOVA_RADIUS, out of it in the cast's 2.5 sec).
// Heroic (a clutch given: SetData(clutch + 1)): it walks to the clutch and casts Stoke the Clutch; interrupted or
// taunted it fights for PULLED_MS, then goes back to it.
struct npc_titan_onyxian_lair_guard : public ScriptedAI
{
    explicit npc_titan_onyxian_lair_guard(Creature* creature) : ScriptedAI(creature) { }

    void Reset() override
    {
        _clutch = -1;
        _pulledMs = 0;
        _novaMs = NOVA_FIRST_MS;
        _stokeMs = 0;
        _forcedNovaMs = 0;
        _moving = false;
        me->SetReactState(REACT_AGGRESSIVE);
    }

    void SetData(uint32 type, uint32 value) override
    {
        if (type == ACTION_STOKE)
        {
            _clutch = int8(value);
            me->SetReactState(REACT_PASSIVE);
            GoStoke();
        }
    }

    void DoAction(int32 action) override
    {
        if (action == ACTION_FIGHT)
            Fight();
        else if (action >= ACTION_NOVA * 1000)
            _forcedNovaMs = uint32(action - ACTION_NOVA * 1000);
    }

    void OnSpellStart(SpellInfo const* spell) override
    {
        if (spell->Id == SPELL_BLAST_NOVA)
            Decal(me->GetMap(), _novaDecals, SHAPE_CIRCLE, COLOUR_DANGER, STYLE_SWIRL, me->GetPosition(), 0.0f,
                NOVA_RADIUS);
    }

    void OnSpellCast(SpellInfo const* spell) override
    {
        if (spell->Id == SPELL_BLAST_NOVA)
        {
            Unlay(me->GetMap(), _novaDecals);
            for (Player* hero : Heroes(me->GetMap()))
                if (me->GetExactDist2d(hero) <= NOVA_RADIUS + hero->GetCombatReach())
                    Hurt(me, hero, NOVA_DAMAGE, SPELL_BLAST_NOVA);
            Look(me->GetMap(), me->GetPosition());
        }
        else if (spell->Id == SPELL_STOKE && _clutch >= 0)
        {
            if (TempSummon* summon = me->ToTempSummon())
                if (Unit* summoner = summon->GetSummonerUnit())
                    if (Creature* boss = summoner->ToCreature(); boss && boss->AI())
                        boss->AI()->SetData(DATA_STOKED, uint32(_clutch));
            _stokeMs = STOKE_AGAIN_MS;
        }
    }

    void OnSpellFailed(SpellInfo const* spell) override
    {
        if (spell->Id == SPELL_BLAST_NOVA)
            Unlay(me->GetMap(), _novaDecals);
        else if (spell->Id == SPELL_STOKE && !_pulledMs)
            Fight();                                    // interrupted: it turns on them (Fight's own aside)
    }

    void JustDied(Unit* /*killer*/) override
    {
        Unlay(me->GetMap(), _novaDecals);
    }

    // A walk to its clutch ended short of the spot (an off-mesh floor): it may set out again.
    void MovementInform(uint32 type, uint32 id) override
    {
        if (type == POINT_MOTION_TYPE && id == 1)
            _moving = false;
    }

    void UpdateAI(uint32 diff) override
    {
        if (_forcedNovaMs)
        {
            if (_forcedNovaMs <= diff)
            {
                _forcedNovaMs = 0;
                if (!me->HasUnitState(UNIT_STATE_CASTING))
                    DoCastSelf(SPELL_BLAST_NOVA);
            }
            else
                _forcedNovaMs -= diff;
        }

        bool stoking = _clutch >= 0 && !_pulledMs;
        if (_pulledMs)
        {
            _pulledMs = _pulledMs > diff ? _pulledMs - diff : 0;
            if (!_pulledMs && _clutch >= 0)
            {
                me->SetReactState(REACT_PASSIVE);
                me->AttackStop();
                GoStoke();
                stoking = true;
            }
        }
        if (stoking && me->HasAuraType(SPELL_AURA_MOD_TAUNT))
        {
            Fight();                                    // taunted away from the eggs
            stoking = false;
        }

        if (stoking)
        {
            if (me->HasUnitState(UNIT_STATE_CASTING))
                return;
            Position stand = StokeSpot();
            if (me->GetExactDist2d(&stand) > STOKE_REACH)
            {
                if (!_moving)
                    GoStoke();
                return;
            }
            _moving = false;
            if (_stokeMs > diff)
            {
                _stokeMs -= diff;
                return;
            }
            me->StopMoving();
            DoCastSelf(SPELL_STOKE);
            return;
        }

        if (!UpdateVictim())
            return;
        if (_novaMs <= diff)
        {
            if (!me->HasUnitState(UNIT_STATE_CASTING))
            {
                DoCastSelf(SPELL_BLAST_NOVA);
                _novaMs = NOVA_EVERY_MS;
            }
        }
        else
            _novaMs -= diff;
        if (me->HasUnitState(UNIT_STATE_CASTING))
            return;
        DoMeleeAttackIfReady();
    }

private:
    Position StokeSpot() const
    {
        Position clutch = ClutchAt(uint8(_clutch));
        Position pad = PadAt(uint8(_clutch));
        float t = 0.5f;                                 // halfway between the eggs and the pad
        return Position(clutch.GetPositionX() + (pad.GetPositionX() - clutch.GetPositionX()) * t,
            clutch.GetPositionY() + (pad.GetPositionY() - clutch.GetPositionY()) * t, clutch.GetPositionZ());
    }

    void GoStoke()
    {
        Position stand = StokeSpot();
        me->GetMotionMaster()->Clear();
        me->GetMotionMaster()->MovePoint(1, stand.GetPositionX(), stand.GetPositionY(), stand.GetPositionZ());
        _moving = true;
    }

    void Fight()
    {
        _pulledMs = PULLED_MS;
        _moving = false;
        // Taunted mid-Stoke: the cast is broken too (its OnSpellFailed sees _pulledMs set and leaves it).
        if (Spell* cast = me->GetCurrentSpell(CURRENT_GENERIC_SPELL); cast && cast->GetSpellInfo()->Id == SPELL_STOKE)
            me->InterruptNonMeleeSpells(false);
        me->SetReactState(REACT_AGGRESSIVE);
        me->GetMotionMaster()->Clear();
        if (Unit* target = me->GetThreatMgr().GetCurrentVictim())
            AttackStart(target);
        else if (Unit* nearest = me->SelectNearestTarget(80.0f))
            AttackStart(nearest);
    }

    int8 _clutch;
    uint32 _pulledMs, _novaMs, _stokeMs, _forcedNovaMs;
    bool _moving;
    std::vector<ObjectGuid> _novaDecals;
};

// ---- Onyxia --------------------------------------------------------------------------------------------------------

// A warned blow: its decals, when it lands, what it does.
struct Blow
{
    enum Kind : uint8 { FLAME, SWEEP, BUFFET, GUST, FISSURE, LANE, BREATH } kind;
    uint32 at = 0;                                      // the fight's clock
    Position where;
    float facing = 0.0f;
    float radius = 0.0f;
    int8 lane = -1;                                     // a breath's or an eruption's clutch
    bool burns = false;                                 // a breath that burns its clutch (a bait taken)
    std::vector<ObjectGuid> decals;
};

struct Clutch
{
    ClutchState state = CLUTCH_COLD;
    uint32 lingerMs = 0;
    std::vector<ObjectGuid> decals;                     // its look (warm, cracking, lit)
    std::vector<ObjectGuid> eggs;                       // the eggs burned away (back on a reset)
};

struct boss_titan_onyxia : public BossAI
{
    explicit boss_titan_onyxia(Creature* creature) : BossAI(creature, DATA_ONYXIA)
    {
        scheduler.ClearValidator();
    }

    void Reset() override
    {
        Cleanup();
        BossAI::Reset();
        me->SetReactState(REACT_AGGRESSIVE);
        me->SetCanFly(false);
        me->SetDisableGravity(false);
        SetLocked(me->GetMap(), 0, false);
        _phase = PHASE_GROUND;
        _clock = _tickMs = 0;
        _heroic = IsHeroicLair(me->GetMap());
        _cleaveMs = CLEAVE_EVERY_MS;
        _flameMs = FLAME_FIRST_MS;
        _sweepMs = SWEEP_FIRST_MS;
        _wingMs = WING_FIRST_MS;
        _guardMs = GUARD_FIRST_MS;
        _fireballMs = FIREBALL_EVERY_MS;
        _breathMs = BREATH_FIRST_MS;
        _packMs = PACK_FIRST_MS;
        _roarMs = ROAR_FIRST_MS;
        _breaths = 0;
        _baitUntil = _dipUntil = 0;
        _baiting = _lastClutch = _lastClutchDone = _landing = _flying = _berserk = false;
        _overlapGuard = true;
        _mark.Clear();
        _lit.clear();
        _scorched.clear();
        _status = {};
        DungeonScaling::ApplyHealth(me);
    }

    void JustEngagedWith(Unit* who) override
    {
        BossAI::JustEngagedWith(who);
        Map* map = me->GetMap();
        _heroic = IsHeroicLair(map);
        SetLocked(map, std::clamp(map->GetPlayersCountExceptGMs(), FLEX_LEAST, FLEX_MOST), false);
        DungeonScaling::ApplyHealth(me);           // her health for the raid as pulled
        uint32 size = RaidSize(map);
        me->TextEmote(std::string("Onyxia wakes, furious, to ") + std::to_string(size) + " intruders. ("
            + (_heroic ? "Heroic" : "Normal") + ")", nullptr, true);
        Mod(map, "E");
        ModBar(map, "flame", FLAME_FIRST_MS, "Flame Breath", "Spell_Fire_Fire");
        ModBar(map, "sweep", SWEEP_FIRST_MS, "Tail Sweep", "INV_Misc_MonsterScales_05");
        ModBar(map, "wing", WING_FIRST_MS, _heroic ? "Wing Gust" : "Wing Buffet", "Spell_Nature_Cyclone");
        ModBar(map, "enrage", ENRAGE_MS, "Berserk", "Spell_Shadow_UnholyFrenzy");
        SummonGuard(false);                             // the pull's guard: just a fight
        if (_heroic)
            ModBar(map, "guard", GUARD_FIRST_MS, "Lair Guard", "INV_Misc_Head_Dragon_Black");
    }

    void EnterEvadeMode(EvadeReason why) override
    {
        Mod(me->GetMap(), "E");
        BossAI::EnterEvadeMode(why);
    }

    void JustDied(Unit* killer) override
    {
        Map* map = me->GetMap();
        Mod(map, "E");
        me->TextEmote("Onyxia falls. Her brood will not hatch again.", nullptr, true);
        Cleanup();
        BossAI::JustDied(killer);
    }

    void JustSummoned(Creature* summon) override
    {
        summons.Summon(summon);
    }

    void SetData(uint32 type, uint32 value) override
    {
        if (type == DATA_STOKED && value < CLUTCHES.size())
            Warm(uint8(value), "A Lair Guard has stoked");
    }

    void MovementInform(uint32 type, uint32 id) override
    {
        if (type != POINT_MOTION_TYPE && type != EFFECT_MOTION_TYPE)
            return;
        switch (id)
        {
            case POINT_TAKEOFF:
                _flying = true;
                break;
            case POINT_LANE:
                if (_breathLane >= 0)
                    me->SetFacingTo(LaneFacing(uint8(_breathLane)));
                break;
            case POINT_LAND:
                // A landing replaced also reports its id (EffectMovementGenerator::Finalize): only one that got down.
                if (!_landing || me->GetExactDist(&_landAt) > LANDED_WITHIN)
                    break;
                me->SetCanFly(false);
                me->SetDisableGravity(false);
                _flying = false;
                OnLanded();
                break;
            default:
                break;
        }
    }

    void SpellHitTarget(Unit* target, SpellInfo const* spell) override
    {
        // The spell's own area (the stock Fireball's second target, everyone within 8 yards) reaches this once a
        // Hero hit: only the aimed Hero's hit counts, once, and splashes the rest itself.
        if (spell->Id != SPELL_FIREBALL || !target->IsPlayer() || target->GetGUID() != _fireballAt)
            return;
        _fireballAt.Clear();
        Player* hit = target->ToPlayer();
        Hurt(me, hit, FIREBALL_TARGET, SPELL_FIREBALL);
        for (Player* hero : Heroes(me->GetMap()))
            if (hero != hit && hero->GetExactDist2d(hit) <= FIREBALL_RADIUS)
                Hurt(me, hero, FIREBALL_SPLASH, SPELL_FIREBALL);
    }

    void UpdateAI(uint32 diff) override
    {
        if (!UpdateVictim() || !CheckInRoom())
            return;
        _clock += diff;
        scheduler.Update(diff);

        if (!_berserk && _clock >= ENRAGE_MS)
        {
            _berserk = true;
            SetLocked(me->GetMap(), RaidSize(me->GetMap()), true);
            DoCastSelf(SPELL_BERSERK, true);
            me->TextEmote("Onyxia goes BERSERK!", nullptr, true);
            ModWarn(me->GetMap(), "Onyxia is berserk!", "ff2020");
        }

        _tickMs += diff;
        if (_tickMs >= TICK_MS)
        {
            uint32 elapsed = _tickMs;
            _tickMs = 0;
            Tick(elapsed);
        }

        if (_phase == PHASE_GROUND && me->HealthBelowPct(70))
        {
            TakeOff();
            return;
        }
        if (_phase == PHASE_AIR && !_landing && !_baiting && _breathLane < 0 && me->HealthBelowPct(40)
            && (!_heroic || _breaths >= HEROIC_BREATHS) && _clock >= _dipUntil)
        {
            Land();
            return;
        }
        if (_heroic && _phase == PHASE_LANDED && !_lastClutch && !_landing && me->HealthBelowPct(LAST_PCT))
        {
            BeginLastClutch();
            return;
        }

        if (_landing)
        {
            KeepLanding();
            return;
        }
        if (_phase == PHASE_AIR)
        {
            AirUpdate(diff);
            return;
        }
        if (_landing || _flying || me->HasUnitState(UNIT_STATE_CASTING))
            return;
        GroundUpdate(diff);
        DoMeleeAttackIfReady();
    }

private:
    // ---- The clock's helpers ----

    static bool Due(uint32& ms, uint32 diff)
    {
        if (ms > diff)
        {
            ms -= diff;
            return false;
        }
        ms = 0;
        return true;
    }

    Player* Tank() const
    {
        Unit* victim = me->GetVictim();
        return victim ? victim->ToPlayer() : nullptr;
    }

    // A random Hero, not her tank (unless alone).
    Player* RandomHero(bool notTank = true) const
    {
        std::vector<Player*> heroes = Heroes(me->GetMap());
        Player* tank = Tank();
        if (notTank && heroes.size() > 1)
            heroes.erase(std::remove(heroes.begin(), heroes.end(), tank), heroes.end());
        return heroes.empty() ? nullptr : heroes[urand(0, uint32(heroes.size()) - 1)];
    }

    // ---- Ground ----

    void GroundUpdate(uint32 diff)
    {
        Map* map = me->GetMap();
        if (Due(_cleaveMs, diff))
        {
            _cleaveMs = CLEAVE_EVERY_MS;
            Player* tank = Tank();
            for (Player* hero : Heroes(map))
                if (InCone(me, me->GetOrientation(), float(M_PI) / 3.0f, CLEAVE_REACH, hero))
                    Hurt(me, hero, hero == tank ? CLEAVE_TANK : CLEAVE_OTHERS, SPELL_CLEAVE,
                        SPELL_SCHOOL_MASK_NORMAL);
        }
        if (Due(_flameMs, diff))
        {
            _flameMs = FLAME_EVERY_MS;
            Blow blow;
            blow.kind = Blow::FLAME;
            blow.at = _clock + FLAME_MS;
            blow.where = me->GetPosition();
            blow.facing = me->GetOrientation();
            blow.radius = FLAME_REACH;
            Decal(map, blow.decals, SHAPE_CONE90, COLOUR_DANGER, STYLE_PLAIN, blow.where, blow.facing, FLAME_REACH);
            _blows.push_back(blow);
            ModBar(map, "flame", FLAME_EVERY_MS + FLAME_MS, "Flame Breath", "Spell_Fire_Fire");
        }
        if (Due(_sweepMs, diff))
        {
            _sweepMs = SWEEP_EVERY_MS;
            Blow blow;
            blow.kind = Blow::SWEEP;
            blow.at = _clock + SWEEP_MS;
            blow.where = me->GetPosition();
            blow.facing = Position::NormalizeOrientation(me->GetOrientation() + float(M_PI));
            blow.radius = SWEEP_REACH;
            Decal(map, blow.decals, SHAPE_CONE90, COLOUR_DANGER, STYLE_HAZARD, blow.where, blow.facing, SWEEP_REACH);
            _blows.push_back(blow);
            ModBar(map, "sweep", SWEEP_EVERY_MS + SWEEP_MS, "Tail Sweep", "INV_Misc_MonsterScales_05");
        }
        if (Due(_wingMs, diff))
        {
            _wingMs = WING_EVERY_MS;
            Blow blow;
            blow.where = me->GetPosition();
            if (_heroic)
            {
                // Wing Gust: one flank marked, 3 sec to leave it.
                bool left = urand(0, 1);
                blow.kind = Blow::GUST;
                blow.at = _clock + GUST_MS;
                blow.facing = Position::NormalizeOrientation(me->GetOrientation()
                    + (left ? 1.0f : -1.0f) * float(M_PI) / 2.0f);
                blow.radius = GUST_REACH;
                Decal(map, blow.decals, SHAPE_HALF, COLOUR_DANGER, STYLE_HAZARD, blow.where, blow.facing, GUST_REACH);
                me->TextEmote(std::string("Onyxia raises her ") + (left ? "left" : "right") + " wing!", nullptr, true);
                ModWarn(map, std::string("Wing Gust: leave her ") + (left ? "LEFT" : "RIGHT") + " flank!");
            }
            else
            {
                blow.kind = Blow::BUFFET;
                blow.at = _clock + BUFFET_MS;
                blow.facing = me->GetOrientation();
                blow.radius = BUFFET_REACH;
                Decal(map, blow.decals, SHAPE_HALF, COLOUR_DANGER, STYLE_PLAIN, blow.where, blow.facing,
                    BUFFET_REACH);
            }
            _blows.push_back(blow);
            ModBar(map, "wing", WING_EVERY_MS + blow.at - _clock, _heroic ? "Wing Gust" : "Wing Buffet",
                "Spell_Nature_Cyclone");
        }
        if (_heroic && _phase == PHASE_GROUND && Due(_guardMs, diff))
        {
            _guardMs = GUARD_EVERY_MS;
            SummonGuard(true);
            ModBar(map, "guard", GUARD_EVERY_MS, "Lair Guard", "INV_Misc_Head_Dragon_Black");
        }
        if (_phase == PHASE_LANDED && Due(_roarMs, diff))
        {
            _roarMs = ROAR_EVERY_MS;
            Roar();
        }
    }

    // ---- The blows land ----

    void Land(Blow& blow)
    {
        Map* map = me->GetMap();
        Player* tank = Tank();
        std::vector<Player*> heroes = Heroes(map);
        switch (blow.kind)
        {
            case Blow::FLAME:
                for (Player* hero : heroes)
                    if (InConeAt(blow, float(M_PI) / 4.0f, hero))
                        Hurt(me, hero, hero == tank ? FLAME_TANK : FLAME_OTHERS, SPELL_FLAME_BREATH);
                break;
            case Blow::SWEEP:
                for (Player* hero : heroes)
                    if (InConeAt(blow, float(M_PI) / 4.0f, hero))
                    {
                        Hurt(me, hero, SWEEP_DAMAGE, SPELL_TAIL_SWEEP, SPELL_SCHOOL_MASK_NORMAL);
                        hero->KnockbackFrom(blow.where.GetPositionX(), blow.where.GetPositionY(),
                            _heroic ? SWEEP_KNOCK_HEROIC : SWEEP_KNOCK, 8.0f);
                    }
                break;
            case Blow::BUFFET:
            case Blow::GUST:
                for (Player* hero : heroes)
                    if (InConeAt(blow, float(M_PI) / 2.0f, hero))
                    {
                        bool gust = blow.kind == Blow::GUST;
                        Hurt(me, hero, gust ? GUST_DAMAGE : BUFFET_DAMAGE, gust ? SPELL_WING_GUST : SPELL_WING_BUFFET,
                            SPELL_SCHOOL_MASK_NORMAL);
                        hero->KnockbackFrom(blow.where.GetPositionX(), blow.where.GetPositionY(),
                            gust ? GUST_KNOCK : BUFFET_KNOCK, 6.0f);
                    }
                break;
            case Blow::FISSURE:
                for (Player* hero : heroes)
                    if (hero->GetExactDist2d(&blow.where) <= blow.radius + hero->GetCombatReach())
                        Hurt(me, hero, FISSURE_DAMAGE, SPELL_ERUPTION);
                Look(map, blow.where);
                break;
            case Blow::LANE:
            case Blow::BREATH:
            {
                uint8 lane = uint8(blow.lane);
                Position from = HoverAt(lane);
                float facing = LaneFacing(lane), length = LaneLength(lane);
                bool breath = blow.kind == Blow::BREATH;
                for (Player* hero : heroes)
                    if (InLine(from, facing, length, LANE_HALF, hero))
                        Hurt(me, hero, breath ? BREATH_DAMAGE : LANE_ERUPT_DAMAGE,
                            breath ? SPELL_DEEP_BREATH : SPELL_ERUPTION);
                for (float along = 4.0f; along < length; along += 8.0f)
                    Look(map, Position(from.GetPositionX() + along * std::cos(facing),
                        from.GetPositionY() + along * std::sin(facing),
                        FloorAt(map, from.GetPositionX() + along * std::cos(facing),
                            from.GetPositionY() + along * std::sin(facing), CENTER.GetPositionZ())));
                if (breath)
                    Breathed(blow);
                break;
            }
        }
    }

    bool InConeAt(Blow const& blow, float halfArc, Player* hero) const
    {
        if (hero->GetExactDist2d(&blow.where) > blow.radius + hero->GetCombatReach())
            return false;
        float angle = Position::NormalizeOrientation(blow.where.GetAbsoluteAngle(hero) - blow.facing);
        if (angle > float(M_PI))
            angle -= 2.0f * float(M_PI);
        return std::fabs(angle) <= halfArc;
    }

    // ---- The steady tick: blows due, clutches, scorched lanes, the bait, the status ----

    void Tick(uint32 elapsed)
    {
        Map* map = me->GetMap();
        for (auto blow = _blows.begin(); blow != _blows.end();)
            if (_clock >= blow->at)
            {
                Blow landing = *blow;
                Unlay(map, blow->decals);
                blow = _blows.erase(blow);
                Land(landing);
            }
            else
                ++blow;

        std::vector<Player*> heroes = Heroes(map);
        // Heroic: a Hero lingering in a cold clutch warms it.
        if (_heroic && _phase != PHASE_AIR)
            for (uint8 i = 0; i < CLUTCHES.size(); ++i)
            {
                Clutch& clutch = _clutches[i];
                if (clutch.state != CLUTCH_COLD)
                    continue;
                Player* inside = nullptr;
                for (Player* hero : heroes)
                    if (Dist2d(hero->GetPosition(), CLUTCHES[i].x, CLUTCHES[i].y) <= CLUTCH_LINGER_RADIUS)
                        inside = hero;
                clutch.lingerMs = inside ? clutch.lingerMs + elapsed : 0;
                if (inside && clutch.lingerMs >= LINGER_MS)
                    Warm(i, inside->GetName() + " has disturbed");
            }

        // Heroic: the scorched lanes burn.
        if (_heroic && !_scorched.empty())
            for (Player* hero : heroes)
                for (uint8 lane : _scorched)
                    if (InLine(HoverAt(lane), LaneFacing(lane), LaneLength(lane), LANE_HALF, hero))
                    {
                        Hurt(me, hero, SCORCHED_DAMAGE * float(elapsed) / 1000.0f, SPELL_SCORCHED);
                        break;
                    }

        if (_baiting && _clock >= _baitUntil)
            LockBait();

        // Normal's lanes, cooled.
        for (auto cooled = _cooling.begin(); cooled != _cooling.end();)
            if (_clock >= cooled->first)
            {
                Unlay(map, cooled->second);
                cooled = _cooling.erase(cooled);
            }
            else
                ++cooled;

        Status();
    }

    void Status()
    {
        std::array<std::string, 3> now;
        uint32 warm = 0, burned = 0, cold = 0, cracking = 0;
        for (Clutch const& clutch : _clutches)
            switch (clutch.state)
            {
                case CLUTCH_WARM: ++warm; break;
                case CLUTCH_BURNED: ++burned; break;
                case CLUTCH_CRACKING: ++cracking; break;
                default: ++cold; break;
            }
        now[0] = std::string(_heroic ? "Heroic" : "Normal") + "  |  Onyxia " + std::to_string(int32(me->GetHealthPct()))
            + "%  |  " + (_phase == PHASE_GROUND ? "Ground" : _phase == PHASE_AIR ? "Air" : "Landed");
        now[1] = "Clutches: " + std::to_string(cold) + " cold, " + std::to_string(warm) + " warm, "
            + std::to_string(burned) + " burned" + (cracking ? ", " + std::to_string(cracking) + " cracking" : "");
        if (_heroic)
            now[2] = "Scorched lanes: " + std::to_string(_scorched.size());
        for (uint8 i = 0; i < now.size(); ++i)
            if (now[i] != _status[i])
            {
                _status[i] = now[i];
                Mod(me->GetMap(), now[i].empty() ? "Z~" + std::to_string(i + 1)
                    : "S~" + std::to_string(i + 1) + "~" + now[i]);
            }
    }

    // ---- Clutches ----

    void ClutchLook(uint8 i)
    {
        Map* map = me->GetMap();
        Clutch& clutch = _clutches[i];
        Unlay(map, clutch.decals);
        Position at = ClutchAt(i);
        float radius = CLUTCHES[i].radius;
        switch (clutch.state)
        {
            case CLUTCH_WARM:
                Decal(map, clutch.decals, SHAPE_RING, COLOUR_DANGER, STYLE_CRACKED, at, 0.0f, radius);
                break;
            case CLUTCH_CRACKING:
                Decal(map, clutch.decals, SHAPE_CIRCLE, COLOUR_DANGER, STYLE_SWIRL, at, 0.0f, radius);
                break;
            default:
                break;
        }
        if (std::find(_lit.begin(), _lit.end(), i) != _lit.end())
        {
            Decal(map, clutch.decals, SHAPE_RING, COLOUR_ARCANE, STYLE_RUNIC, at, 0.0f, radius);
            Position pad = PadAt(i);
            if (ObjectGuid guid = Lay(map, GO_BAIT_BEACON, pad.GetPositionX(), pad.GetPositionY(), pad.GetPositionZ(),
                0.0f, PAD_RADIUS))
                clutch.decals.push_back(guid);
        }
    }

    void Warm(uint8 i, std::string const& who)
    {
        Clutch& clutch = _clutches[i];
        if (clutch.state != CLUTCH_COLD)
            return;
        clutch.state = CLUTCH_WARM;
        clutch.lingerMs = 0;
        ClutchLook(i);
        me->TextEmote(who + " " + CLUTCH_NAMES[i] + ": it warms, ready to hatch!", nullptr, true);
    }

    // A clutch's eggs burned away (back on a reset).
    void Burn(uint8 i)
    {
        Map* map = me->GetMap();
        Clutch& clutch = _clutches[i];
        clutch.state = CLUTCH_BURNED;
        for (auto const& [spawnId, go] : map->GetGameObjectBySpawnIdStore())
            if (go->GetEntry() == GO_EGG && go->isSpawned()
                && Dist2d(go->GetPosition(), CLUTCHES[i].x, CLUTCHES[i].y) <= CLUTCHES[i].radius + 4.0f)
            {
                clutch.eggs.push_back(go->GetGUID());
                go->DespawnOrUnsummon(0ms, 3600s);
            }
        ClutchLook(i);
    }

    // A whelp pack out of a clutch (the raid's size: more for more).
    void Hatch(uint8 i, std::string const& why)
    {
        Map* map = me->GetMap();
        uint32 count = 3 + RaidSize(map) / 5;
        Position at = ClutchAt(i);
        for (uint32 n = 0; n < count; ++n)
        {
            float angle = frand(0.0f, 2.0f * float(M_PI)), reach = frand(0.0f, CLUTCHES[i].radius * 0.7f);
            float x = at.GetPositionX() + reach * std::cos(angle), y = at.GetPositionY() + reach * std::sin(angle);
            if (Creature* whelp = me->SummonCreature(NPC_WHELP, x, y, FloorAt(map, x, y, at.GetPositionZ()), angle,
                TEMPSUMMON_CORPSE_TIMED_DESPAWN, 5000))
            {
                whelp->RemoveUnitFlag(UNIT_FLAG_NON_ATTACKABLE | UNIT_FLAG_NOT_SELECTABLE);
                whelp->SetReactState(REACT_AGGRESSIVE);
                whelp->CastSpell(whelp, LOOK_WHELP_SPAWN_IN, true);
                DungeonScaling::ApplyHealth(whelp);
                if (Player* prey = RandomHero(false))
                {
                    whelp->AI()->AttackStart(prey);
                    whelp->SetInCombatWithZone();
                }
            }
        }
        me->TextEmote(why + " " + CLUTCH_NAMES[i] + " hatches: " + std::to_string(count) + " whelps!", nullptr, true);
    }

    // Every warmed clutch hatches and cools (as she takes off and as she lands).
    void HatchWarm()
    {
        for (uint8 i = 0; i < CLUTCHES.size(); ++i)
            if (_clutches[i].state == CLUTCH_WARM)
            {
                Hatch(i, "Warmed,");
                _clutches[i].state = CLUTCH_COLD;
                ClutchLook(i);
            }
    }

    std::vector<uint8> Unburned() const
    {
        std::vector<uint8> left;
        for (uint8 i = 0; i < CLUTCHES.size(); ++i)
            if (_clutches[i].state != CLUTCH_BURNED)
                left.push_back(i);
        return left;
    }

    // A pack from a clutch still whole (a warm one first).
    void Pack()
    {
        std::vector<uint8> left = Unburned();
        if (left.empty())
            return;
        for (uint8 i : left)
            if (_clutches[i].state == CLUTCH_WARM)
            {
                Hatch(i, "The warm");
                _clutches[i].state = CLUTCH_COLD;
                ClutchLook(i);
                return;
            }
        Hatch(left[urand(0, uint32(left.size()) - 1)], "Disturbed by the fight,");
    }

    // ---- Guards ----

    void SummonGuard(bool stoke)
    {
        Map* map = me->GetMap();
        Position from = TUNNEL;
        if (Creature* guard = me->SummonCreature(NPC_GUARD, from, TEMPSUMMON_CORPSE_TIMED_DESPAWN, 10000))
        {
            DungeonScaling::ApplyHealth(guard);
            std::vector<uint8> left = Unburned();
            if (stoke && !left.empty())
            {
                uint8 clutch = left[urand(0, uint32(left.size()) - 1)];
                guard->AI()->SetData(ACTION_STOKE, clutch);
                me->TextEmote(std::string("A Lair Guard runs for ") + CLUTCH_NAMES[clutch]
                    + ": stop it stoking the eggs!", nullptr, true);
                ModWarn(map, std::string("Lair Guard heading for ") + CLUTCH_NAMES[clutch] + ": interrupt or taunt!");
            }
            else
            {
                guard->GetMotionMaster()->MovePoint(0, TUNNEL_INNER);
                if (Player* prey = RandomHero(false))
                {
                    guard->AI()->AttackStart(prey);
                    guard->SetInCombatWithZone();
                }
            }
        }
    }

    // ---- Air ----

    void TakeOff()
    {
        Map* map = me->GetMap();
        _phase = PHASE_AIR;
        me->AttackStop();
        me->SetReactState(REACT_PASSIVE);
        me->StopMoving();
        me->InterruptNonMeleeSpells(false);
        me->SetCanFly(true);
        me->SetDisableGravity(true);
        me->GetMotionMaster()->MoveTakeoff(POINT_TAKEOFF, me->GetPositionX(), me->GetPositionY(),
            me->GetPositionZ() + HOVER_HEIGHT, 10.0f);
        for (Blow& blow : _blows)
            Unlay(map, blow.decals);
        _blows.clear();
        me->TextEmote("Onyxia takes to the air!", nullptr, true);
        ModWarn(map, "Onyxia takes flight: spread for Fireballs!");
        Mod(map, "X~flame");
        Mod(map, "X~sweep");
        Mod(map, "X~wing");
        Mod(map, "X~guard");
        _breathMs = BREATH_FIRST_MS;
        _packMs = PACK_FIRST_MS;
        _guardMs = AIR_GUARD_FIRST_MS;
        ModBar(map, "breath", BREATH_FIRST_MS, "Deep Breath", "Spell_Fire_SelfDestruct");
        HatchWarm();
    }

    void FlyTo(Position const& floor, uint32 point, float speed, float height = HOVER_HEIGHT)
    {
        float z = FloorAt(me->GetMap(), floor.GetPositionX(), floor.GetPositionY(), CENTER.GetPositionZ()) + height;
        me->GetMotionMaster()->MovePoint(point, floor.GetPositionX(), floor.GetPositionY(), z, FORCED_MOVEMENT_NONE,
            speed);
    }

    void AirUpdate(uint32 diff)
    {
        Map* map = me->GetMap();
        // The dip after a Heroic breath, then back up.
        if (_dipUntil && _clock >= _dipUntil)
        {
            _dipUntil = 0;
            FlyTo(CENTER, POINT_HOVER, FLY_SPEED);
        }
        if (Due(_breathMs, diff) && !_baiting && _breathLane < 0)
        {
            _breathMs = BREATH_EVERY_MS;
            StartBait(false);
        }
        uint32 packEvery = _heroic ? PACK_EVERY_HEROIC_MS : PACK_EVERY_MS;
        if (Due(_packMs, diff))
        {
            _packMs = packEvery;
            Pack();
        }
        if (Due(_guardMs, diff))
        {
            _guardMs = AIR_GUARD_EVERY_MS;
            SummonGuard(_heroic);
        }
        if (me->HasUnitState(UNIT_STATE_CASTING) || _breathLane >= 0 || me->isMoving())
            return;
        if (Due(_fireballMs, diff))
        {
            _fireballMs = _heroic ? FIREBALL_EVERY_HEROIC_MS : FIREBALL_EVERY_MS;
            if (Player* target = RandomHero(false))
            {
                me->SetFacingToObject(target);
                _fireballAt = target->GetGUID();
                DoCast(target, SPELL_FIREBALL);
            }
        }
    }

    // A Deep Breath's bait: alcoves lit (Normal one, Heroic two; the Last Clutch every clutch and scorched lane), a
    // Hero marked to stand on a lit pad.
    void StartBait(bool last)
    {
        Map* map = me->GetMap();
        std::vector<uint8> left = Unburned();
        _lit.clear();
        if (last)
        {
            _lit = left;
            for (uint8 lane : _scorched)
                if (std::find(_lit.begin(), _lit.end(), lane) == _lit.end())
                    _lit.push_back(lane);
        }
        else
        {
            Acore::Containers::RandomShuffle(left);
            uint32 want = _heroic ? 2 : 1;
            for (uint8 i : left)
                if (_lit.size() < want)
                    _lit.push_back(i);
            // Every clutch burned: the scorched lanes again.
            for (uint8 i = 0; _lit.size() < want && i < CLUTCHES.size(); ++i)
                if (std::find(_lit.begin(), _lit.end(), i) == _lit.end())
                    _lit.push_back(i);
        }
        Player* marked = RandomHero(true);
        if (!marked || _lit.empty())
            return;
        _mark = marked->GetGUID();
        _baiting = true;
        _lastBait = last;
        uint32 ms = last ? LAST_BAIT_MS : _heroic ? BAIT_HEROIC_MS : BAIT_MS;
        _baitUntil = _clock + ms;
        for (uint8 i = 0; i < CLUTCHES.size(); ++i)
            ClutchLook(i);
        std::string what = last ? "burn a clutch, or reuse a scorched lane" : _heroic
            ? "choose which lit clutch she burns" : "bait her breath to the lit clutch";
        me->TextEmote(std::string("Onyxia takes a deep breath... ") + marked->GetName() + ": " + what + "!", nullptr,
            true);
        ModWarn(map, marked->GetName() + ": stand on a lit pad (" + what + ")", "ffd040");
        ModBar(map, "breath", ms + LOCK_MS, "Deep Breath", "Spell_Fire_SelfDestruct");
        // Heroic: each pass meets a guard or a whelp pack.
        if (_heroic && !last)
        {
            scheduler.Schedule(Milliseconds(OVERLAP_LEAD_MS), GROUP_OVERLAP, [this](TaskContext)
            {
                if (_overlapGuard)
                    SummonGuard(true);
                else
                    Pack();
                _overlapGuard = !_overlapGuard;
            });
        }
    }

    // The bait locks: the lane the marked Hero stands on (a miss: a lit one, and its clutch hatches instead).
    void LockBait()
    {
        Map* map = me->GetMap();
        _baiting = false;
        Player* marked = ObjectAccessor::GetPlayer(*me, _mark);
        int8 chosen = -1;
        float best = PAD_RADIUS + 1.5f;
        if (marked && marked->IsAlive())
            for (uint8 i : _lit)
            {
                Position pad = PadAt(i);
                float dist = marked->GetExactDist2d(&pad);
                if (dist <= best)
                {
                    best = dist;
                    chosen = int8(i);
                }
            }
        bool taken = chosen >= 0;
        if (!taken)
        {
            // Missed: the warm one if lit, else any lit; it hatches instead of burning.
            chosen = int8(_lit[urand(0, uint32(_lit.size()) - 1)]);
            for (uint8 i : _lit)
                if (_clutches[i].state == CLUTCH_WARM)
                    chosen = int8(i);
        }
        _lit.clear();
        _mark.Clear();
        for (uint8 i = 0; i < CLUTCHES.size(); ++i)
            ClutchLook(i);
        uint8 lane = uint8(chosen);
        _breathLane = chosen;
        // To the lane's hover point, fast; the lane laid.
        if (_lastBait && _phase == PHASE_LANDED)
        {
            me->SetCanFly(true);
            me->SetDisableGravity(true);
        }
        FlyTo(HoverAt(lane), POINT_LANE, DASH_SPEED);
        Blow blow;
        blow.kind = Blow::BREATH;
        blow.at = _clock + LOCK_MS;
        blow.lane = chosen;
        blow.burns = taken && _clutches[lane].state != CLUTCH_BURNED;
        LayLine(map, blow.decals, HoverAt(lane), LaneFacing(lane), LaneLength(lane), LANE_HALF, STYLE_HAZARD);
        _blows.push_back(blow);
        if (taken)
            me->TextEmote(std::string("Onyxia turns toward ") + CLUTCH_NAMES[lane] + "!", nullptr, true);
        else
            me->TextEmote(std::string("Unbaited, Onyxia breathes on ") + CLUTCH_NAMES[lane]
                + " - and the heat hatches it!", nullptr, true);
        ModWarn(map, std::string("DEEP BREATH down the lane to ") + CLUTCH_NAMES[lane] + ": get off it!", "ff2020");
    }

    // The breath has run: the clutch burned (or hatched), the lane cooling or scorched.
    void Breathed(Blow const& blow)
    {
        Map* map = me->GetMap();
        uint8 lane = uint8(blow.lane);
        bool wasBurned = _clutches[lane].state == CLUTCH_BURNED;
        bool newLane = std::find(_scorched.begin(), _scorched.end(), lane) == _scorched.end();
        if (blow.burns)
            Burn(lane);
        else if (!wasBurned)
        {
            Hatch(lane, "Scorched but unburned,");
            if (_clutches[lane].state == CLUTCH_WARM || _clutches[lane].state == CLUTCH_CRACKING)
                _clutches[lane].state = CLUTCH_COLD;
            ClutchLook(lane);
        }
        _breathLane = -1;
        ++_breaths;
        if (_heroic)
        {
            if (newLane)
            {
                if (_lastBait)
                    _onceLane = int8(lane);             // the Last Clutch's burned lane: it erupts once
                _scorched.push_back(lane);
                _scorchedDecals.emplace_back();
                LayLine(map, _scorchedDecals.back(), HoverAt(lane), LaneFacing(lane), LaneLength(lane), LANE_HALF,
                    STYLE_CRACKED);
            }
        }
        else
        {
            // Normal: the lane cools (its floor shown burning a moment).
            _cooling.emplace_back(_clock + COOL_MS, std::vector<ObjectGuid>());
            LayLine(map, _cooling.back().second, HoverAt(lane), LaneFacing(lane), LaneLength(lane), LANE_HALF,
                STYLE_CRACKED);
        }
        if (_lastBait)
        {
            _lastBait = false;
            Land();
            return;
        }
        if (_heroic)
        {
            // She dips into melee reach a moment.
            _dipUntil = _clock + DIP_MS;
            FlyTo(CENTER, POINT_DIP, DASH_SPEED, DIP_HEIGHT);
            ModWarn(map, "Onyxia dips low: melee, now!", "40ff40");
        }
        else
            FlyTo(CENTER, POINT_HOVER, FLY_SPEED);
    }

    // ---- The landing ----

    void Land()
    {
        Map* map = me->GetMap();
        _landing = true;
        // Nothing of the air left to run: no dip, no bait, no pass's overlap.
        _dipUntil = 0;
        scheduler.CancelGroup(GROUP_OVERLAP);
        if (_baiting)
        {
            _baiting = false;
            _lit.clear();
            _mark.Clear();
            for (uint8 i = 0; i < CLUTCHES.size(); ++i)
                ClutchLook(i);
        }
        me->InterruptNonMeleeSpells(false);
        me->GetMotionMaster()->Clear();
        _landAt.Relocate(CENTER.GetPositionX(), CENTER.GetPositionY(),
            FloorAt(map, CENTER.GetPositionX(), CENTER.GetPositionY(), CENTER.GetPositionZ()));
        me->GetMotionMaster()->MoveLand(POINT_LAND, _landAt, 10.0f);
        Mod(map, "X~breath");
        if (_phase == PHASE_AIR)
            me->TextEmote("Onyxia lands in the middle of the lair!", nullptr, true);
    }

    // Landing: should anything have replaced it (and it is not down yet), it goes on.
    void KeepLanding()
    {
        if (!me->isMoving() && me->GetExactDist(&_landAt) > LANDED_WITHIN)
            me->GetMotionMaster()->MoveLand(POINT_LAND, _landAt, 10.0f);
    }

    void OnLanded()
    {
        Map* map = me->GetMap();
        _landing = false;
        bool fromLast = _phase == PHASE_LANDED;          // the Last Clutch's breath, landing again
        _phase = PHASE_LANDED;
        me->SetReactState(REACT_AGGRESSIVE);
        DoResetThreatList();
        if (Unit* target = SelectTarget(SelectTargetMethod::MaxThreat, 0, 0, false))
            AttackStart(target);
        else if (Player* hero = RandomHero(false))
            AttackStart(hero);
        _flameMs = FLAME_FIRST_MS;
        _sweepMs = SWEEP_FIRST_MS;
        _wingMs = WING_FIRST_MS;
        _cleaveMs = CLEAVE_EVERY_MS;
        if (fromLast)
        {
            // The Last Clutch: every surviving clutch hatches, then she roars at once.
            for (uint8 i = 0; i < CLUTCHES.size(); ++i)
                if (_clutches[i].state == CLUTCH_CRACKING || _clutches[i].state == CLUTCH_WARM)
                {
                    Hatch(i, "Cracked open,");
                    _clutches[i].state = CLUTCH_COLD;
                    ClutchLook(i);
                }
            _lastClutchDone = true;
            _roarMs = ROAR_FIRST_MS;
        }
        else
        {
            HatchWarm();
            _roarMs = ROAR_FIRST_MS;
        }
        ModBar(map, "roar", _roarMs, "Bellowing Roar", "Spell_Shadow_PsychicScream");
    }

    // Bellowing Roar: the raid feared; Normal's fissures, Heroic's scorched lanes erupting in their order.
    void Roar()
    {
        Map* map = me->GetMap();
        // The fear alone: casting the stock roar would also set off the lair's stock lava fissures
        // (spell_onyxia_disturb_lava_fissure), unwarned, on top of ours.
        me->HandleEmoteCommand(EMOTE_ONESHOT_ROAR);
        for (Player* hero : Heroes(map))
            me->AddAura(SPELL_BELLOWING_ROAR, hero);
        me->TextEmote("Onyxia lets out a bellowing roar - the floor begins to crack!", nullptr, true);
        ModBar(map, "roar", ROAR_EVERY_MS, "Bellowing Roar", "Spell_Shadow_PsychicScream");
        uint32 erupt = _clock + FEAR_MS + FISSURE_AFTER_FEAR_MS;
        uint8 lanes = 0;
        if (_heroic)
            for (uint8 lane : _scorched)
            {
                Blow blow;
                blow.kind = Blow::LANE;
                blow.lane = int8(lane);
                blow.at = erupt + lanes * LANE_GAP_MS;
                LayLine(map, blow.decals, HoverAt(lane), LaneFacing(lane), LaneLength(lane), LANE_HALF, STYLE_HAZARD);
                _blows.push_back(blow);
                ++lanes;
            }
        // Normal (and a Heroic raid short of scorched lanes): fissures about the floor.
        uint32 fissures = _heroic ? (lanes >= HEROIC_BREATHS ? 0 : 3 * (HEROIC_BREATHS - lanes))
            : 4 + RaidSize(map) / 5;
        for (uint32 n = 0; n < fissures; ++n)
        {
            float angle = frand(0.0f, 2.0f * float(M_PI)), reach = frand(6.0f, FISSURE_SPREAD);
            Blow blow;
            blow.kind = Blow::FISSURE;
            blow.at = erupt;
            blow.radius = FISSURE_RADIUS;
            blow.where = Position(CENTER.GetPositionX() + reach * std::cos(angle),
                CENTER.GetPositionY() + reach * std::sin(angle), CENTER.GetPositionZ());
            Decal(map, blow.decals, SHAPE_CIRCLE, COLOUR_DANGER, STYLE_CRACKED, blow.where, 0.0f, FISSURE_RADIUS);
            _blows.push_back(blow);
        }
        ModBar(map, "erupt", erupt - _clock, lanes ? "Scorched lanes erupt" : "Fissures erupt", "Spell_Fire_Volcano");
        // The Last Clutch's newly burned lane: its one eruption laid, it cools.
        if (_onceLane >= 0)
        {
            auto once = std::find(_scorched.begin(), _scorched.end(), uint8(_onceLane));
            if (once != _scorched.end())
            {
                std::size_t index = std::size_t(once - _scorched.begin());
                Unlay(map, _scorchedDecals[index]);
                _scorchedDecals.erase(_scorchedDecals.begin() + index);
                _scorched.erase(once);
            }
            _onceLane = -1;
        }
        // After the Last Clutch's first roar, the guards' Blast Novas follow the fear.
        if (_lastClutchDone && !_novasDone)
        {
            _novasDone = true;
            for (ObjectGuid const& guid : summons)
                if (Creature* guard = ObjectAccessor::GetCreature(*me, guid); guard && IsGuard(guard)
                    && guard->IsAlive())
                    guard->AI()->DoAction(ACTION_NOVA * 1000 + int32(FEAR_MS + NOVA_AFTER_FEAR_MS));
        }
    }

    // ---- The Last Clutch (Heroic, 15%) ----

    void BeginLastClutch()
    {
        Map* map = me->GetMap();
        _lastClutch = true;
        _novasDone = false;
        me->TextEmote("Onyxia shrieks for her brood! Every clutch begins to crack!", nullptr, true);
        ModWarn(map, "THE LAST CLUTCH: Lair Guards incoming, one final Deep Breath!", "ff2020");
        uint32 guards = 2 + RaidSize(map) / 10;
        for (uint32 n = 0; n < guards; ++n)
            SummonGuard(false);
        for (uint8 i = 0; i < CLUTCHES.size(); ++i)
            if (_clutches[i].state != CLUTCH_BURNED)
            {
                _clutches[i].state = CLUTCH_CRACKING;
                ClutchLook(i);
            }
        // She rises where she stands; the bait.
        me->AttackStop();
        me->SetReactState(REACT_PASSIVE);
        me->InterruptNonMeleeSpells(false);
        me->SetCanFly(true);
        me->SetDisableGravity(true);
        me->GetMotionMaster()->MoveTakeoff(POINT_TAKEOFF, me->GetPositionX(), me->GetPositionY(),
            me->GetPositionZ() + HOVER_HEIGHT * 0.6f, 10.0f);
        for (Blow& blow : _blows)
            Unlay(map, blow.decals);
        _blows.clear();
        _flying = true;
        StartBait(true);
        if (!_baiting)
            Land();                                     // no one to mark: straight back down
    }

    // ---- Cleanup ----

    void Cleanup()
    {
        Map* map = me->GetMap();
        for (Blow& blow : _blows)
            Unlay(map, blow.decals);
        _blows.clear();
        for (std::vector<ObjectGuid>& decals : _scorchedDecals)
            Unlay(map, decals);
        _scorchedDecals.clear();
        for (auto& [until, decals] : _cooling)
            Unlay(map, decals);
        _cooling.clear();
        for (Clutch& clutch : _clutches)
        {
            Unlay(map, clutch.decals);
            for (ObjectGuid const& guid : clutch.eggs)
                if (GameObject* egg = map->GetGameObject(guid))
                    egg->Respawn();
            clutch = Clutch();
        }
        _breathLane = _onceLane = -1;
        _lastBait = false;
        _novasDone = false;
        scheduler.CancelAll();
    }

    Phase _phase = PHASE_GROUND;
    bool _heroic = false;
    uint32 _clock = 0, _tickMs = 0;
    uint32 _cleaveMs = 0, _flameMs = 0, _sweepMs = 0, _wingMs = 0, _guardMs = 0;
    uint32 _fireballMs = 0, _breathMs = 0, _packMs = 0, _roarMs = 0;
    uint32 _breaths = 0, _baitUntil = 0, _dipUntil = 0;
    bool _baiting = false, _lastBait = false, _lastClutch = false, _lastClutchDone = false, _novasDone = false;
    bool _landing = false, _flying = false, _berserk = false, _overlapGuard = true;
    int8 _breathLane = -1, _onceLane = -1;
    ObjectGuid _mark, _fireballAt;
    std::vector<uint8> _lit, _scorched;
    std::vector<std::vector<ObjectGuid>> _scorchedDecals;
    std::vector<std::pair<uint32, std::vector<ObjectGuid>>> _cooling;     // Normal's lanes: until when, their pieces
    Position _landAt;
    std::array<Clutch, CLUTCHES.size()> _clutches;
    std::vector<Blow> _blows;
    std::array<std::string, 3> _status;
};

// The raid's instances: registered as they are made (their 40 player cap), gone as they go.
class titan_onyxia_raid_map : public AllMapScript
{
public:
    titan_onyxia_raid_map() : AllMapScript("titan_onyxia_raid_map") { }

    void OnCreateMap(Map* map) override
    {
        if (!IsLair(map))
            return;
        std::lock_guard guard(registryLock);
        raids[map->GetInstanceId()] = RaidState();
    }

    void OnDestroyMap(Map* map) override
    {
        if (!IsLair(map))
            return;
        std::lock_guard guard(registryLock);
        raids.erase(map->GetInstanceId());
    }
};

// Her gear at the raid's item level: the pieces of her loot tables (Normal's 10184, Heroic's 36538, references
// followed) raised in place at start-up, once the item templates and loot are loaded (the stock Wrath pieces,
// squished by zz_titan_squish.sql to about item level 70, under a heroic dungeon's 120). Item level NORMAL_LOOT_LEVEL
// or HEROIC_LOOT_LEVEL (a piece on both tables Normal's), Epic, level 60; stats and block by the Epic stat budget's
// ratio (RandPropPoints.dbc) and LOOT_STAT_BONUS more (Fireforged stats carry about as much over a stock budget:
// Heroic's pieces sit just under an item level 180 Fireforged one's), armor and weapon damage by the item level's,
// as dungeon_loot.cpp's copies are. In place: the journal lists them as they drop, and pieces already in bags rise
// with them.
constexpr uint32 NORMAL_LOOT_TABLE = 10184, HEROIC_LOOT_TABLE = 36538;
constexpr uint32 NORMAL_LOOT_LEVEL = 150, HEROIC_LOOT_LEVEL = 162, LOOT_REQUIRED_LEVEL = 60;
constexpr float LOOT_STAT_BONUS = 1.3f;

void CollectLootItems(char const* table, uint32 entry, std::set<uint32>& items, std::set<uint32>& seen, uint32 depth)
{
    if (depth > 4 || !seen.insert((depth ? 0x80000000u : 0u) | entry).second)
        return;
    QueryResult rows = WorldDatabase.Query("SELECT `Item`, `Reference` FROM `{}` WHERE `Entry` = {}", table, entry);
    if (!rows)
        return;
    do
    {
        Field* fields = rows->Fetch();
        uint32 item = fields[0].Get<uint32>(), reference = fields[1].Get<uint32>();
        if (reference)
            CollectLootItems("reference_loot_template", reference, items, seen, depth + 1);
        else
            items.insert(item);
    } while (rows->NextRow());
}

float EpicBudget(uint32 itemLevel)
{
    RandomPropertiesPointsEntry const* points = sRandomPropertiesPointsStore.LookupEntry(itemLevel);
    return points ? float(points->EpicPropertiesPoints[0]) : 0.0f;
}

int32 ScaledValue(int32 value, float ratio)
{
    if (!value)
        return 0;
    int32 scaled = int32(std::lround(value * ratio));
    return value > 0 ? std::max(1, scaled) : std::min(-1, scaled);
}

void RaiseLoot(ItemTemplate& item, uint32 itemLevel)
{
    if (item.ItemLevel >= itemLevel)
        return;
    float levelRatio = item.ItemLevel ? float(itemLevel) / float(item.ItemLevel) : 1.0f;
    float own = item.Quality == ITEM_QUALITY_EPIC ? EpicBudget(item.ItemLevel) : 0.0f;
    if (item.Quality != ITEM_QUALITY_EPIC)
        if (RandomPropertiesPointsEntry const* points = sRandomPropertiesPointsStore.LookupEntry(item.ItemLevel))
            own = float(item.Quality == ITEM_QUALITY_RARE ? points->RarePropertiesPoints[0]
                : points->UncommonPropertiesPoints[0]);
    float statRatio = own > 0.0f ? EpicBudget(itemLevel) / own : levelRatio;
    if (statRatio <= 0.0f)
        statRatio = levelRatio;
    for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
        item.ItemStat[i].ItemStatValue = ScaledValue(item.ItemStat[i].ItemStatValue, statRatio * LOOT_STAT_BONUS);
    for (uint32 i = 0; i < MAX_ITEM_PROTO_DAMAGES; ++i)
    {
        item.Damage[i].DamageMin *= levelRatio;
        item.Damage[i].DamageMax *= levelRatio;
    }
    item.Armor = uint32(std::max<int32>(0, ScaledValue(int32(item.Armor), levelRatio)));
    item.Block = uint32(std::max<int32>(0, ScaledValue(int32(item.Block), statRatio)));
    item.SellPrice = uint32(std::lround(item.SellPrice * statRatio));
    item.ItemLevel = itemLevel;
    item.RequiredLevel = LOOT_REQUIRED_LEVEL;
    item.Quality = ITEM_QUALITY_EPIC;
}

class titan_onyxia_raid_loot : public WorldScript
{
public:
    titan_onyxia_raid_loot() : WorldScript("titan_onyxia_raid_loot", { WORLDHOOK_ON_BEFORE_WORLD_INITIALIZED }) { }

    void OnBeforeWorldInitialized() override
    {
        std::vector<ItemTemplate*> const& store = *sObjectMgr->GetItemTemplateStoreFast();
        std::set<uint32> normal, heroic, seen;
        CollectLootItems("creature_loot_template", NORMAL_LOOT_TABLE, normal, seen, 0);
        seen.clear();
        CollectLootItems("creature_loot_template", HEROIC_LOOT_TABLE, heroic, seen, 0);
        uint32 raised = 0;
        for (auto [items, level] : { std::make_pair(&normal, NORMAL_LOOT_LEVEL),
            std::make_pair(&heroic, HEROIC_LOOT_LEVEL) })
            for (uint32 id : *items)
            {
                if (level == HEROIC_LOOT_LEVEL && normal.count(id))
                    continue;
                ItemTemplate* item = id < store.size() ? store[id] : nullptr;
                if (!item || (item->Class != ITEM_CLASS_WEAPON && item->Class != ITEM_CLASS_ARMOR)
                    || item->InventoryType == INVTYPE_NON_EQUIP || item->Quality < ITEM_QUALITY_UNCOMMON
                    || item->Quality > ITEM_QUALITY_EPIC || item->ItemLevel >= level)
                    continue;
                RaiseLoot(*item, level);
                ++raised;
            }
        LOG_INFO("module", "mod-titan: Onyxia's Lair: {} pieces of her gear raised to item level {} (Normal) and {} "
            "(Heroic)", raised, NORMAL_LOOT_LEVEL, HEROIC_LOOT_LEVEL);
    }
};
}

// The lair's stock eggs are traps: a Hero brushing one hatches a stock whelp (its whelp spawner, answered by the
// stock instance script), dozens with Heroic's lingering and Tail Sweep's knockbacks. Onyxia's brood here is hers
// alone (Hatch: summoned by her), so a whelp in the lair that she did not summon is sent away as it appears.
class titan_onyxia_raid_stray_whelps : public AllCreatureScript
{
public:
    titan_onyxia_raid_stray_whelps() : AllCreatureScript("titan_onyxia_raid_stray_whelps") { }

    void OnCreatureAddWorld(Creature* creature) override
    {
        if (!IsWhelp(creature) || !IsLair(creature->FindMap()))
            return;
        TempSummon* summon = creature->ToTempSummon();
        if (summon && summon->GetSummonerGUID().IsCreature())
            return;
        creature->SetVisible(false);
        creature->DespawnOrUnsummon(1ms);
    }
};

void AddSC_titan_onyxia_raid()
{
    new titan_onyxia_raid_stray_whelps();
    RegisterCreatureAI(boss_titan_onyxia);
    RegisterCreatureAI(npc_titan_onyxian_lair_guard);
    new titan_onyxia_raid_map();
    new titan_onyxia_raid_loot();
}
