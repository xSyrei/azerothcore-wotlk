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
#include "Map.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "WorldSession.h"
#include "ScriptMgr.h"
#include <limits>
#include <mutex>
#include <unordered_map>

// Releasing in a dungeon: a Hero who releases their spirit in a 5-player dungeon is brought back to life at its
// entrance (inside, where its door puts them: an entrance area trigger's target), at full health and mana, instead
// of a ghost at the graveyard outside with a run back. Their corpse turns to bones. Raids, battlegrounds and the
// Firepit's own maps (whose fallen stay where they fall) are left as they are; so is a dungeon with no entrance
// trigger.
// A dungeon of several wings on one map (Scarlet Monastery, Dire Maul, Maraudon's two ways in) has an entrance
// trigger for each, and the map's one entrance (GetMapEntranceTrigger) is only one of them: a Hero goes back to
// the entrance they came in by (the trigger target nearest where they arrived, within ARRIVAL_RANGE, remembered for
// that instance), else the one nearest where they fell.
namespace
{
    constexpr float ARRIVAL_RANGE = 60.0f;

    struct Arrival
    {
        uint32 instance = 0;
        uint32 trigger = 0;     // its area trigger's id (the store can be reloaded: no pointers into it)
    };

    std::mutex arrivalsLock;
    std::unordered_map<ObjectGuid, Arrival> arrivals;

    // The entrance trigger of this map whose target is nearest the spot, within range (0: any), else 0.
    uint32 NearestEntrance(uint32 mapId, Position const& at, float range)
    {
        uint32 nearest = 0;
        float best = range > 0.0f ? range * range : std::numeric_limits<float>::max();
        for (auto const& [id, trigger] : sObjectMgr->GetAllAreaTriggerTeleports())
        {
            if (trigger.target_mapId != mapId)
                continue;
            float dx = trigger.target_X - at.GetPositionX(), dy = trigger.target_Y - at.GetPositionY(),
                dz = trigger.target_Z - at.GetPositionZ();
            float distance = dx * dx + dy * dy + dz * dz;
            if (distance <= best)
            {
                best = distance;
                nearest = id;
            }
        }
        return nearest;
    }
}

class titan_dungeon_release : public PlayerScript
{
public:
    titan_dungeon_release() : PlayerScript("titan_dungeon_release",
        { PLAYERHOOK_CAN_REPOP_AT_GRAVEYARD, PLAYERHOOK_ON_MAP_CHANGED }) { }

    // Arriving in a dungeon: the entrance they came in by, if they arrived at one (a door, the dungeon finder);
    // anywhere else (logging in inside, a summon) keeps the one remembered for the instance.
    void OnPlayerMapChanged(Player* player) override
    {
        Map* map = player->GetMap();
        if (!map || !map->IsDungeon() || map->IsRaid() || map->IsBattlegroundOrArena())
            return;
        uint32 entrance = NearestEntrance(map->GetId(), player->GetPosition(), ARRIVAL_RANGE);
        std::lock_guard guard(arrivalsLock);
        Arrival& arrival = arrivals[player->GetGUID()];
        if (entrance)
            arrival = { map->GetInstanceId(), entrance };
        else if (arrival.instance != map->GetInstanceId())
            arrival = {};
    }

    bool OnPlayerCanRepopAtGraveyard(Player* player) override
    {
        // Player::RepopAtGraveyard is called for the living too (falling under the map), and for one logging out
        // dead (they log back in as a ghost where they were sent, as anyone does).
        if (player->IsAlive() || !player->HasPlayerFlag(PLAYER_FLAGS_GHOST) || player->GetSession()->PlayerLogout())
            return true;
        Map* map = player->GetMap();
        if (!map || !map->IsDungeon() || map->IsRaid() || map->IsBattlegroundOrArena()
            || Firepit::IsMap(map->GetId()) || FirepitRaid::IsRaid(map))
            return true;
        uint32 trigger = 0;
        {
            std::lock_guard guard(arrivalsLock);
            auto it = arrivals.find(player->GetGUID());
            if (it != arrivals.end() && it->second.instance == map->GetInstanceId())
                trigger = it->second.trigger;
        }
        AreaTriggerTeleport const* entrance = trigger ? sObjectMgr->GetAreaTriggerTeleport(trigger) : nullptr;
        if (!entrance || entrance->target_mapId != map->GetId())
            entrance = sObjectMgr->GetAreaTriggerTeleport(NearestEntrance(map->GetId(), player->GetPosition(), 0.0f));
        if (!entrance)
            return true;

        player->ResurrectPlayer(1.0f);
        player->SpawnCorpseBones();
        player->NearTeleportTo(entrance->target_X, entrance->target_Y, entrance->target_Z,
            entrance->target_Orientation);
        return false;
    }
};

void AddSC_dungeon_release()
{
    new titan_dungeon_release();
}
