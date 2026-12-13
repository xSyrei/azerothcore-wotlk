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

#ifndef MOD_TITAN_FIREPIT_H
#define MOD_TITAN_FIREPIT_H

#include "Define.h"
#include <functional>
#include <string>
#include <vector>

class Creature;
class Map;
class Player;
class Unit;

// The Firepit (firepit.cpp): an endless wave arena on a map of its own. Its creatures are scaled by
// dungeon_scaling.cpp like any dungeon's, then by their wave's multipliers.
namespace Firepit
{
    // A Firepit creature's multiplier on its health (as players' damage and view see it), and on its damage; 1 for
    // any other creature.
    float HealthMultiplier(Creature const* creature);
    float DamageMultiplier(Creature const* creature);
    // A Firepit boss (its spells are mechanics: dungeon_scaling.cpp leaves them uncapped).
    bool IsBoss(Creature const* creature);
    // A Firepit run's enemy (boss or not).
    bool IsEnemy(Creature const* creature);
    // The share of the Firepit's damage a Hero (or their pet) takes by their role: a Healer all of it, a Tank 75%,
    // Melee, Ranged or no role 25%. 1 outside the Firepit. Their health is left as it is.
    float RoleDamageTaken(Player* hero);
    // The Firepit's own maps (the Arena and the Depths).
    bool IsMap(uint32 mapId);
    // A ready check on the Firepit's queue popup (Emberforge_Firepit: QP with `what`, 40 sec), from the world's
    // thread: once every member has accepted, `start` runs for the leader (the group as it is then); a decline or
    // the time running out cancels it. False (and `why`) if any of them is already being asked.
    bool Propose(Player* leader, std::vector<Player*> const& members, std::string const& what,
        std::function<bool(Player* leader, std::string& why)> start, std::string& why);
    // .titandiag: the Hero's run's state and its major boss's (none outside the Firepit).
    std::vector<std::string> Diagnose(Player* player);
    // A raid boss's spoils for a Hero (Onyxia's Lair): count Fireforged Epics of the item level in their weakest
    // slots, into their bags (mailed if full), each announced to them under `from`.
    void RaidSpoils(Player* player, uint32 itemLevel, uint32 count, std::string const& from);
}

// The Firepit's test raid (firepit_raid.cpp, .fpraid): Lord Marrowgar in an Icecrown Citadel of the group's own,
// scaled by dungeon_scaling.cpp as a dungeon is, then by the test's multipliers.
namespace FirepitRaid
{
    // An instance .fpraid made.
    bool IsRaid(Map const* map);
    // A creature's health there set outright (Marrowgar's; 0 for any other, and anywhere else), and the multiplier on
    // its damage (every creature's there, his fury counted; 1 anywhere else).
    float FixedHealth(Creature const* creature);
    float DamageMultiplier(Creature const* creature);
    // Marrowgar's swing at a player there, set outright before armor (MELEE_HIT at .fpraid's default damage, times
    // its multiplier and his fury); 0 for any other blow (dungeon_scaling.cpp's ModifyMeleeDamage scales those).
    uint32 MeleeSwing(Unit const* target, Unit const* attacker);
    // The instance a player entering Icecrown Citadel goes to (the core's InstanceOverride::Destination, through
    // the Firepit's): 0 for the usual.
    uint32 Destination(Player* player, uint32 mapId);
    // The players a .fpraid instance lets in (the core's InstanceOverride::MaxPlayers, through the Firepit's): a whole
    // raid group; 0 for any other instance.
    uint32 MaxPlayers(uint32 instanceId);
}

namespace DungeonScaling
{
    // A scaled dungeon creature's health: its level's times the dungeon's factors (dungeon_scaling.cpp). The Firepit
    // calls it again once a creature's wave multiplier is set.
    void ApplyHealth(Creature* creature);
}

namespace DungeonLoot
{
    // A random dungeon piece of the quality (a rare's if none) as its copy at the level: its item entry, 0 if none.
    uint32 RandomPiece(uint8 level, uint32 quality);
}

#endif
