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

#ifndef MOD_TITAN_FIREFORGED_H
#define MOD_TITAN_FIREFORGED_H

#include "Define.h"

class Item;
class Player;

// The Fireforged bonus effects (fireforged.cpp, fireforged_effects.h), rolled for a Hero's piece.
namespace Fireforged
{
    // The enchantments' item level tier for a piece of the item level.
    uint32 TierOf(uint32 itemLevel);

    // A bonus effect's enchantment for the Hero's piece (0: none fits), from their role's pool and the Hybrid one,
    // never one their build cannot use (caster: they cast, else they fight with weapons). minor: a minor effect's
    // (a small steady stat, MINOR_SHARE of its numbers); except: an effect it may not be (the piece's other, or -1);
    // skip: the steady stats it may not add (STEADY_*: those the piece's white stats or its other effect have, so a
    // piece never carries spell power or attack power twice).
    uint32 RollEffect(Player* player, uint8 role, bool caster, uint32 tier, bool minor, int32 except = -1,
        uint8 skip = 0);

    // The steady stats an effect adds as an equip aura (spell power, attack power), else 0.
    enum SteadyStat : uint8
    {
        STEADY_SPELL_POWER = 1,
        STEADY_ATTACK_POWER = 2,
    };
    uint8 SteadyStatOf(int32 effect);

    // The steady stats an item's random suffix gives as white stats (STEADY_*), else 0.
    uint8 SteadyStatsOfItem(Item const* item);

    // The effect an enchantment is (a bonus effect's or a minor's), else -1.
    int32 EffectOfEnchant(uint32 enchant);

    // The enchantment is a minor effect's (the first version's block or the new one).
    bool IsMinorEnchant(uint32 enchant);
}

#endif
