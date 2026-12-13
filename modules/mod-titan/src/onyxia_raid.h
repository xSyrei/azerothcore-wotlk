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

#ifndef MOD_TITAN_ONYXIA_RAID_H
#define MOD_TITAN_ONYXIA_RAID_H

#include "Define.h"

class Creature;
class Map;
class Unit;

// Onyxia's Lair, Emberforge's first raid (onyxia_raid.cpp): flex 10-40 at level 60, Normal (the map's 10 player
// difficulty) and Heroic (its 25 player one). Scaled as a dungeon is (dungeon_scaling.cpp), then by these.
namespace OnyxiaRaid
{
    // An Onyxia's Lair instance.
    bool IsRaid(Map const* map);
    // A creature's health there set outright (Onyxia's by the raid's size, her whelps' and guards' a share of hers;
    // 0 for any other, and anywhere else).
    float FixedHealth(Creature const* creature);
    // The multiplier on a creature's damage there (Heroic's, her berserk's; 1 anywhere else).
    float DamageMultiplier(Creature const* creature);
    // Onyxia's swing at a player, set outright before armor; 0 for any other blow.
    uint32 MeleeSwing(Unit const* target, Unit const* attacker);
    // The players an Onyxia's Lair instance lets in (the core's InstanceOverride::MaxPlayers, through the
    // Firepit's): 40; 0 for any other instance.
    uint32 MaxPlayers(uint32 instanceId);
}

#endif
