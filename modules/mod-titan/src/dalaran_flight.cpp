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

#include "DBCEnums.h"
#include "DBCStores.h"
#include "Log.h"
#include "ScriptMgr.h"
#include "WorldScript.h"

// Flying in Dalaran: Wrath made the city a no-fly zone (AreaTable.dbc's AREA_FLAG_NO_FLY_ZONE on Dalaran and most of
// its subzones, Krasus' Landing aside), so a flying mount could not be summoned there and one flown in was dismounted
// by Restricted Flight Area (58600, spell_area: titan_dalaran_flight.sql drops its rows). Here the flag goes from
// Dalaran (4395) and every area in it at startup; the client's own AreaTable.dbc the same
// (client-patch/patch_areas.py), as the client refuses a flying mount by it too. Northrend still asks for Cold Weather
// Flying (Player::canFlyInZone).
namespace
{
    constexpr uint32 ZONE_DALARAN = 4395;
}

class titan_dalaran_flight_world : public WorldScript
{
public:
    titan_dalaran_flight_world() : WorldScript("titan_dalaran_flight_world", { WORLDHOOK_ON_BEFORE_WORLD_INITIALIZED })
    {
    }

    void OnBeforeWorldInitialized() override
    {
        uint32 opened = 0;
        for (uint32 i = 0; i < sAreaTableStore.GetNumRows(); ++i)
        {
            AreaTableEntry const* area = sAreaTableStore.LookupEntry(i);
            if (!area || (area->ID != ZONE_DALARAN && area->zone != ZONE_DALARAN)
                || !(area->flags & AREA_FLAG_NO_FLY_ZONE))
                continue;
            const_cast<AreaTableEntry*>(area)->flags &= ~AREA_FLAG_NO_FLY_ZONE;
            ++opened;
        }
        LOG_INFO("server.loading", ">> Titan: flying allowed in Dalaran ({} areas opened)", opened);
    }
};

void AddSC_titan_dalaran_flight()
{
    new titan_dalaran_flight_world();
}
