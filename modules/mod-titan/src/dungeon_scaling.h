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

#ifndef MOD_TITAN_DUNGEON_SCALING_H
#define MOD_TITAN_DUNGEON_SCALING_H

class Unit;

// Dungeon scaling (dungeon_scaling.cpp): a dungeon's creatures at its group's lowest level, a higher level player's
// damage on them matched to it.
namespace DungeonScaling
{
    // The factor the scaling put on a player's (or their pet's) damage to the target; 1 outside a scaled dungeon.
    float HeroDamageScale(Unit* target, Unit* attacker);

    // A player's hit on the target as dealt before the scaling: what a rune takes a share of. The share's own strike
    // is scaled again when it lands; from the scaled hit it would be scaled twice (a level 60's in a group with a
    // level 10, 1/15 of its size).
    float Unscaled(Unit* target, Unit* attacker, float damage);
}

#endif
