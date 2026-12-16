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

// Releasing in a dungeon: a Hero who releases their spirit in a 5-player dungeon is brought back to life at its
// entrance (inside, where its door puts them: its entrance area trigger's target), at full health and mana, instead
// of a ghost at the graveyard outside with a run back. Their corpse turns to bones. Raids, battlegrounds and the
// Firepit's own maps (whose fallen stay where they fall) are left as they are; so is a dungeon with no entrance
// trigger.
class titan_dungeon_release : public PlayerScript
{
public:
    titan_dungeon_release() : PlayerScript("titan_dungeon_release", { PLAYERHOOK_CAN_REPOP_AT_GRAVEYARD }) { }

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
        AreaTriggerTeleport const* entrance = sObjectMgr->GetMapEntranceTrigger(map->GetId());
        if (!entrance || entrance->target_mapId != map->GetId())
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
