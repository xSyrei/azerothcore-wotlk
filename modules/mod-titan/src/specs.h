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

#ifndef MOD_TITAN_SPECS_H
#define MOD_TITAN_SPECS_H

#include "Define.h"
#include <utility>
#include <vector>

class Player;

// Specializations (specs.cpp): a Hero's loadouts of Wildcard abilities and talents, rerolls and locks.
namespace Specs
{
    // How many specializations a Hero can have: I and II free, III to XIV bought from Silas Darkmoon (specs.cpp).
    constexpr uint8 MAX_SPECS = 14;

    // A locked (active) specialization: the Hero cannot prestige until it is unlocked. Locked abilities and talents do
    // not stop it (the prestige starts the spec over, them with it).
    bool HasLocks(Player* player);
    // A prestige: the active specialization starts over (the new Hero's, built from level 1); the others keep their
    // builds. Names, icons and the ones bought stay.
    void OnPrestige(Player* player);
    // The active specialization was never built: empty (no abilities, talents, rune or rolls) until a prestige.
    bool IsDormant(Player* player);
    // The active specialization's index (0 to MAX_SPECS - 1).
    uint8 ActiveSpec(Player* player);
    // The cards slotted in the specialization the level-up rolls are for (the active one, or the one being switched
    // to), as (kind 0 a Skill Card by first rank | 1 a Talent Card by talent, id), slot by slot, each slot's card
    // before its Golden Card. Empty until the specializations have loaded.
    std::vector<std::pair<uint8, uint32>> SlottedCards(Player* player);
    // A slotted card has given what it holds (its ability or talent): it leaves its slot (the account keeps it), so a
    // reroll never brings it back and the build is the Hero's to change.
    void ConsumeCard(Player* player, uint8 kind, uint32 id);
    // The active specialization's card slots, each slot's card (not its Golden Card) as (kind, id); id 0 empty.
    // Empty until the specializations have loaded.
    std::vector<std::pair<uint8, uint32>> CardPlaces(Player* player);
    // The active specialization's cards can change (loaded, not locked).
    bool CanSlotCards(Player* player);
    // A card into the active specialization's slot (its card's place), as the Darkmoon window does it: the account
    // must own it; slotted elsewhere already, it moves. The windows are told.
    void PutCard(Player* player, uint8 slot, uint8 kind, uint32 id);
}

#endif
