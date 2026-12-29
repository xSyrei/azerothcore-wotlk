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

#ifndef MOD_TITAN_HEROIC_DUNGEONS_H
#define MOD_TITAN_HEROIC_DUNGEONS_H

class Creature;
class SpellInfo;
class Unit;

// Heroic dungeons (heroic_dungeons.cpp): bosses' fury past their enrage time; trash's Heroic abilities and champions.
namespace HeroicDungeons
{
    // The multiplier on a heroic boss's damage from its fury (1 for any other creature, and before it).
    // And a Heroic Champion's (CHAMPION_DAMAGE).
    float DamageMultiplier(Creature const* creature);
    // Whether the spell is one of the attacker's Heroic abilities: its amounts are set already, unscaled.
    bool OwnSpell(Unit const* attacker, SpellInfo const* spellInfo);
}

#endif
