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

#ifndef MOD_TITAN_COMBAT_LOG_H
#define MOD_TITAN_COMBAT_LOG_H

#include "Define.h"
#include <string>

class Map;

// The Emberforge Log (combat_log.cpp): /emberforge_log records the fights of a Hero and their group into reports the
// website shows. A report is split into encounters; content that knows its own (the Firepit's waves, a dungeon's
// bosses) marks them here, anything else is split by combat.
namespace CombatLog
{
    enum SegmentKind : uint8
    {
        SEGMENT_COMBAT,         // a fight anywhere, named after its toughest enemy
        SEGMENT_WAVE,           // a Firepit wave
        SEGMENT_BOSS_WAVE,      // a Firepit boss wave (every 5th)
        SEGMENT_MAJOR_BOSS,     // a Firepit major boss (Marked for Carnage)
        SEGMENT_BOSS,           // a dungeon or raid boss pull
    };

    enum SegmentResult : uint8
    {
        RESULT_NONE,
        RESULT_KILL,            // a boss died
        RESULT_WIPE,            // a boss reset, or the run ended on it
        RESULT_CLEARED,         // a wave's time ran out or its field was cleared
    };

    // Opens an encounter for the report recording on the map (ending the one open); nothing if none is recording.
    void BeginSegment(Map* map, std::string const& name, SegmentKind kind, std::string const& note = "");
    // Ends the open encounter on the map; later fights there are split by combat again.
    void EndSegment(Map* map, SegmentResult result);
    // The run on the map is over (the Firepit's end): its report is saved now. Its loggers start a new one if they
    // fight on.
    void EndReport(Map* map);
}

#endif
