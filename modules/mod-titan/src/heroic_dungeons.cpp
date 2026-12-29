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

#include "heroic_dungeons.h"
#include "firepit.h"
#include "Creature.h"
#include "Log.h"
#include "Map.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "World.h"
#include <algorithm>
#include <unordered_map>

// Heroic dungeons' bosses (any 5-player dungeon on heroic, the Classic ones' from patch_heroic_dungeons.py; not the
// Firepit's), once every Hero there is at the level cap. Their health and damage are dungeon_scaling.cpp's (HEROIC_*);
// on top of that each boss:
// - has a fury: from ENRAGE_MS of fighting, FURY_EVERY_MS a stack, each FURY_DAMAGE more damage (at most FURY_MOST),
//   Ashen Empowerment's look on it (a group that cannot kill it in time is ground down, not wiped at once).
// Announced as the boss is pulled (its enrage) and as its fury begins. (Until 2026-12-29 each boss also brought one
// of four warned floor circles, Molten Ground, Shadow Eruption, Shockwave and Searing Brand: removed.)
namespace
{
    constexpr uint32 TICK_MS = 250;
    constexpr uint32 ENRAGE_MS = 180000;
    constexpr uint32 FURY_EVERY_MS = 20000;
    constexpr float FURY_DAMAGE = 0.2f;
    constexpr uint8 FURY_MOST = 10;
    constexpr uint32 SPELL_FURY_LOOK = 93485;           // Ashen Empowerment (patch_runes.py)

    struct Boss
    {
        uint32 combatMs = 0;
        uint8 fury = 0;
        bool pulled = false;
    };

    struct HeroicInfo : public DataMap::Base
    {
        std::unordered_map<ObjectGuid, Boss> bosses;
        uint32 tickMs = 0;
    };

    // The fury's damage multiplier, on the boss itself (dungeon_scaling.cpp reads it).
    struct Fury : public DataMap::Base
    {
        float damage = 1.0f;
    };

    bool IsHeroicDungeon(Map const* map)
    {
        return map && map->IsDungeon() && !map->IsRaid() && map->IsHeroic() && map->GetInstanceId()
            && !Firepit::IsMap(map->GetId());
    }

    bool IsBoss(Creature const* creature)
    {
        if (!creature || creature->IsSummon() || creature->IsControlledByPlayer())
            return false;
        if (creature->IsDungeonBoss() || creature->GetCreatureTemplate()->rank == CREATURE_ELITE_WORLDBOSS)
            return true;
        return creature->GetScriptName().rfind("boss_", 0) == 0;
    }

    HeroicInfo* InfoOf(Map* map)
    {
        return map->CustomData.GetDefault<HeroicInfo>("titan_heroic_dungeon");
    }

    // Every Hero there at the level cap (a lower one: the dungeon is not at its heroic difficulty for them).
    bool AllCapped(Map* map)
    {
        uint8 cap = uint8(sWorld->getIntConfig(CONFIG_MAX_PLAYER_LEVEL));
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (!player->IsGameMaster() && player->GetLevel() < cap)
                    return false;
        return true;
    }

    void SetFury(Creature* boss, uint8 fury)
    {
        boss->CustomData.GetDefault<Fury>("titan_heroic_fury")->damage = 1.0f + FURY_DAMAGE * float(fury);
        if (!fury)
            boss->RemoveAurasDueToSpell(SPELL_FURY_LOOK);
        else if (!boss->HasAura(SPELL_FURY_LOOK))
            boss->AddAura(SPELL_FURY_LOOK, boss);
    }

    void Reset(Creature* boss, Boss& state)
    {
        state = Boss();
        if (boss)
            SetFury(boss, 0);
    }

    void Tick(Map* map, HeroicInfo* info, uint32 diff)
    {
        bool allCapped = AllCapped(map);
        for (auto& [guid, state] : info->bosses)
        {
            Creature* boss = map->GetCreature(guid);
            if (!boss || !boss->IsAlive() || !boss->IsInCombat() || !allCapped)
            {
                if (state.pulled)
                    Reset(boss, state);
                continue;
            }
            if (!state.pulled)
            {
                state.pulled = true;
                boss->TextEmote("Heroic: " + std::string(boss->GetName()) + " grows furious after "
                    + std::to_string(ENRAGE_MS / 60000) + " minutes.", nullptr, true);
            }
            state.combatMs += diff;
            if (state.combatMs >= ENRAGE_MS)
            {
                uint8 fury = uint8(std::min<uint32>(FURY_MOST, 1 + (state.combatMs - ENRAGE_MS) / FURY_EVERY_MS));
                if (fury != state.fury)
                {
                    if (!state.fury)
                        boss->TextEmote(std::string(boss->GetName()) + " grows furious!", nullptr, true);
                    state.fury = fury;
                    SetFury(boss, fury);
                }
            }
        }
    }
}

float HeroicDungeons::DamageMultiplier(Creature const* creature)
{
    if (!creature)
        return 1.0f;
    Fury const* fury = creature->CustomData.Get<Fury>("titan_heroic_fury");
    return fury ? fury->damage : 1.0f;
}

class titan_heroic_dungeon_map : public AllMapScript
{
public:
    titan_heroic_dungeon_map() : AllMapScript("titan_heroic_dungeon_map", { ALLMAPHOOK_ON_MAP_UPDATE }) { }

    void OnMapUpdate(Map* map, uint32 diff) override
    {
        if (!IsHeroicDungeon(map))
            return;
        HeroicInfo* info = InfoOf(map);
        if (info->bosses.empty())
            return;
        info->tickMs += diff;
        if (info->tickMs < TICK_MS)
            return;
        Tick(map, info, info->tickMs);
        info->tickMs = 0;
    }
};

// A heroic dungeon's bosses noted as they join the map.
class titan_heroic_dungeon_creature : public AllCreatureScript
{
public:
    titan_heroic_dungeon_creature() : AllCreatureScript("titan_heroic_dungeon_creature") { }

    void OnCreatureAddWorld(Creature* creature) override
    {
        if (IsHeroicDungeon(creature->GetMap()) && IsBoss(creature))
            InfoOf(creature->GetMap())->bosses.emplace(creature->GetGUID(), Boss());
    }
};

void AddSC_heroic_dungeons()
{
    new titan_heroic_dungeon_map();
    new titan_heroic_dungeon_creature();
}
