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

#include "DatabaseEnv.h"
#include "Log.h"
#include "ObjectAccessor.h"
#include "PathGenerator.h"
#include "ScriptMgr.h"
#include "ScriptedCreature.h"
#include <mutex>
#include <unordered_map>
#include <vector>

// Townsfolk (npc_titan_townsfolk): villagers who go about a town's day. Each walks to one of the town's spots
// (titan_townsfolk_spot, written by client-patch/build_goldshire_life.py), spends a while there, and walks on to
// another: a chair in the tavern (sits), the bar (talks, laughs, drinks), the smithy and the trader's cart (talks,
// asks, points), the fountain or a corner of the town (stands about). They walk with the server's pathfinding, so
// through the tavern's door, not its walls. No two take the same spot. Attacked, they fight back like any
// creature and go back to their rounds after.
namespace Townsfolk
{
    enum Kind : uint8
    {
        KIND_STROLL   = 0,
        KIND_SEAT     = 1,
        KIND_BAR      = 2,
        KIND_SMITHY   = 3,
        KIND_MARKET   = 4,
        KIND_FOUNTAIN = 5,
    };

    struct Spot
    {
        uint32 id;
        uint32 map;
        uint8 kind;
        Position pos;
        uint8 stand;                                    // a chair's stand state (UNIT_STAND_STATE_SIT_*_CHAIR)
        uint32 lingerMin;                               // seconds
        uint32 lingerMax;
    };

    constexpr float TOWN_RANGE = 250.0f;                // spots this close to a villager's spawn are its town's
    constexpr uint32 POINT_SPOT = 1;
    constexpr std::size_t TRIES = 6;                    // spots tried for a walkable path each time it moves on
    constexpr float ARRIVED = 1.5f;                     // a path ending this close to a spot reaches it

    std::vector<Spot> spots;
    std::mutex takenLock;
    std::unordered_map<uint32, ObjectGuid> taken;       // spot -> the villager on its way there or at it

    void Load()
    {
        spots.clear();
        QueryResult result = WorldDatabase.Query("SELECT `id`, `map`, `kind`, `x`, `y`, `z`, `o`, `stand`, "
            "`linger_min`, `linger_max` FROM `titan_townsfolk_spot`");
        if (!result)
            return;
        do
        {
            Field* f = result->Fetch();
            Spot spot;
            spot.id = f[0].Get<uint32>();
            spot.map = f[1].Get<uint32>();
            spot.kind = f[2].Get<uint8>();
            spot.pos.Relocate(f[3].Get<float>(), f[4].Get<float>(), f[5].Get<float>(), f[6].Get<float>());
            spot.stand = f[7].Get<uint8>();
            spot.lingerMin = f[8].Get<uint32>();
            spot.lingerMax = std::max(spot.lingerMin, f[9].Get<uint32>());
            spots.push_back(spot);
        } while (result->NextRow());
        LOG_INFO("server.loading", ">> Townsfolk: {} spots", spots.size());
    }

    // How likely a villager is to head for a kind of spot next: mostly the tavern and the streets.
    uint32 Weight(uint8 kind)
    {
        switch (kind)
        {
            case KIND_SEAT:     return 4;
            case KIND_BAR:      return 3;
            case KIND_SMITHY:   return 2;
            case KIND_MARKET:   return 2;
            case KIND_FOUNTAIN: return 2;
            default:            return 3;
        }
    }

    // The emotes a villager plays now and then at a spot (none while seated: they would stand up).
    std::vector<uint32> const& Emotes(uint8 kind)
    {
        static std::vector<uint32> const none;
        static std::vector<uint32> const bar = { EMOTE_ONESHOT_TALK, EMOTE_ONESHOT_LAUGH, EMOTE_ONESHOT_EAT,
            EMOTE_ONESHOT_CHEER, EMOTE_ONESHOT_TALK };
        static std::vector<uint32> const trade = { EMOTE_ONESHOT_TALK, EMOTE_ONESHOT_QUESTION, EMOTE_ONESHOT_POINT,
            EMOTE_ONESHOT_YES, EMOTE_ONESHOT_NO, EMOTE_ONESHOT_EXCLAMATION };
        static std::vector<uint32> const idle = { EMOTE_ONESHOT_TALK, EMOTE_ONESHOT_BOW, EMOTE_ONESHOT_WAVE };
        switch (kind)
        {
            case KIND_BAR:      return bar;
            case KIND_SMITHY:
            case KIND_MARKET:   return trade;
            case KIND_FOUNTAIN: return idle;
            default:            return none;
        }
    }
}

struct npc_titan_townsfolk : public ScriptedAI
{
    explicit npc_titan_townsfolk(Creature* creature) : ScriptedAI(creature) { }

    enum Events
    {
        EVENT_NEXT  = 1,                                // leave for the next spot
        EVENT_EMOTE = 2,
    };

    Townsfolk::Spot const* spot = nullptr;
    EventMap events;

    void Reset() override
    {
        Leave();
        events.Reset();
        me->SetWalk(true);
        events.ScheduleEvent(EVENT_NEXT, Seconds(urand(2, 15)));
    }

    void JustEngagedWith(Unit* /*who*/) override
    {
        Leave();
        events.Reset();
    }

    void JustDied(Unit* /*killer*/) override
    {
        Leave();
    }

    // Gives up the spot it holds (standing up first if seated).
    void Leave()
    {
        if (me->getStandState() != UNIT_STAND_STATE_STAND)
            me->SetStandState(UNIT_STAND_STATE_STAND);
        if (!spot)
            return;
        std::lock_guard<std::mutex> guard(Townsfolk::takenLock);
        auto it = Townsfolk::taken.find(spot->id);
        if (it != Townsfolk::taken.end() && it->second == me->GetGUID())
            Townsfolk::taken.erase(it);
        spot = nullptr;
    }

    // The free spots of the town in the order to try them: drawn by weight (seats most often), never the one just
    // left.
    std::vector<Townsfolk::Spot const*> Candidates(uint32 last)
    {
        std::lock_guard<std::mutex> guard(Townsfolk::takenLock);
        std::vector<std::pair<Townsfolk::Spot const*, uint32>> pool;
        Position const& home = me->GetHomePosition();
        for (Townsfolk::Spot const& candidate : Townsfolk::spots)
        {
            if (candidate.id == last || candidate.map != me->GetMapId()
                || home.GetExactDist2d(&candidate.pos) > Townsfolk::TOWN_RANGE)
                continue;
            auto it = Townsfolk::taken.find(candidate.id);
            if (it != Townsfolk::taken.end() && ObjectAccessor::GetCreature(*me, it->second))
                continue;                               // someone is there (a villager gone since frees it)
            pool.emplace_back(&candidate, Townsfolk::Weight(candidate.kind));
        }
        std::vector<Townsfolk::Spot const*> order;
        while (!pool.empty() && order.size() < Townsfolk::TRIES)
        {
            uint32 total = 0;
            for (auto const& entry : pool)
                total += entry.second;
            uint32 roll = urand(1, total);
            auto it = pool.begin();
            for (; roll > it->second; ++it)
                roll -= it->second;
            order.push_back(it->first);
            pool.erase(it);
        }
        return order;
    }

    // Whether the villager can walk there on the navigation mesh, all the way: no straight line through a wall,
    // the fountain or the ground (an incomplete or shortcut path, or a spot off the mesh, is not taken).
    bool Reachable(Townsfolk::Spot const& candidate)
    {
        PathGenerator path(me);
        path.CalculatePath(candidate.pos.GetPositionX(), candidate.pos.GetPositionY(),
            candidate.pos.GetPositionZ(), false);
        if (path.GetPathType() != PATHFIND_NORMAL)
            return false;
        G3D::Vector3 const& end = path.GetActualEndPosition();
        return candidate.pos.GetExactDist(end.x, end.y, end.z) <= Townsfolk::ARRIVED;
    }

    void GoOn()
    {
        uint32 last = spot ? spot->id : 0;
        Leave();
        for (Townsfolk::Spot const* candidate : Candidates(last))
        {
            if (!Reachable(*candidate))
                continue;
            {
                std::lock_guard<std::mutex> guard(Townsfolk::takenLock);
                auto it = Townsfolk::taken.find(candidate->id);
                if (it != Townsfolk::taken.end() && ObjectAccessor::GetCreature(*me, it->second))
                    continue;                           // taken while the path was worked out
                Townsfolk::taken[candidate->id] = me->GetGUID();
            }
            spot = candidate;
            me->SetWalk(true);
            // The path just found, not forced through: if it ends early, the villager stops there.
            me->GetMotionMaster()->MovePoint(Townsfolk::POINT_SPOT, spot->pos, FORCED_MOVEMENT_NONE, 0.0f, true,
                false);
            return;
        }
        events.ScheduleEvent(EVENT_NEXT, 20s);          // nowhere free it can walk to: try again in a while
    }

    void MovementInform(uint32 type, uint32 id) override
    {
        if (type != POINT_MOTION_TYPE || id != Townsfolk::POINT_SPOT || !spot)
            return;
        me->SetFacingTo(spot->pos.GetOrientation());
        if (spot->stand)
            me->SetStandState(spot->stand);
        events.ScheduleEvent(EVENT_NEXT, Seconds(urand(spot->lingerMin, spot->lingerMax)));
        if (!Townsfolk::Emotes(spot->kind).empty())
            events.ScheduleEvent(EVENT_EMOTE, Seconds(urand(3, 9)));
    }

    void UpdateAI(uint32 diff) override
    {
        if (UpdateVictim())
        {
            DoMeleeAttackIfReady();
            return;
        }

        events.Update(diff);
        while (uint32 event = events.ExecuteEvent())
        {
            switch (event)
            {
                case EVENT_NEXT:
                    events.CancelEvent(EVENT_EMOTE);
                    GoOn();
                    break;
                case EVENT_EMOTE:
                    if (spot)
                    {
                        std::vector<uint32> const& emotes = Townsfolk::Emotes(spot->kind);
                        if (!emotes.empty())
                            me->HandleEmoteCommand(emotes[urand(0, emotes.size() - 1)]);
                        events.ScheduleEvent(EVENT_EMOTE, Seconds(urand(6, 16)));
                    }
                    break;
            }
        }
    }
};

class titan_townsfolk_world : public WorldScript
{
public:
    titan_townsfolk_world() : WorldScript("titan_townsfolk_world", { WORLDHOOK_ON_STARTUP }) { }

    void OnStartup() override
    {
        Townsfolk::Load();
    }
};

void AddSC_titan_townsfolk()
{
    new titan_townsfolk_world();
    RegisterCreatureAI(npc_titan_townsfolk);
}
