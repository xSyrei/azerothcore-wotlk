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

#ifndef MOD_TITAN_HERO_TUNING_H
#define MOD_TITAN_HERO_TUNING_H

#include "SharedDefines.h"
#include "SpellInfo.h"
#include <algorithm>
#include <iterator>

// A Hero's damage tuning shared by more than one file.
namespace HeroTuning
{
    // Every Rogue ability's damage (hero_resources.cpp, titan_hero_damage_tuning): 30% more, then 300% more on top
    // (x4). The runes keep to the 30%: their own spells get no 300%, and what reads a Rogue ability's hit as dealt
    // (runes.cpp HitDamage: an AfterHit's GetHitDamage is the damage dealt) takes it back out.
    constexpr float ROGUE_ABILITY_SHARE = 1.3f;
    constexpr float ROGUE_ABILITY_BOOST = 4.0f;
    constexpr uint32 FIRST_RUNE_SPELL = 90000;      // Emberforge's own spells (the runes') from here: no boost
    // The Scarlet Craving's Bloody poisons (runes.cpp BLOODY_POISONS): the poisons themselves as bleeds, boosted as
    // they are.
    constexpr uint32 FIRST_BLOODY_POISON = 95561, LAST_BLOODY_POISON = 95585;

    // Holy Nova, every rank: its damage (15237's line) and its heal (23455's, linked to it: spell_linked_spell).
    // Half of each (hero_resources.cpp); an area heal, never a direct heal (runes.cpp, the heal procs).
    inline bool IsHolyNova(SpellInfo const* spellInfo)
    {
        static constexpr uint32 RANKS[] = { 15237, 15430, 15431, 27799, 27800, 27801, 25331, 48077, 48078,
            23455, 23458, 23459, 27803, 27804, 27805, 25329, 48075, 48076 };
        return spellInfo && std::find(std::begin(RANKS), std::end(RANKS), spellInfo->Id) != std::end(RANKS);
    }

    // A spell the 300% is on: the game's own Rogue abilities (their bleeds and poisons too), never a rune's spell.
    inline bool RogueBoosted(SpellInfo const* spellInfo)
    {
        if (!spellInfo || spellInfo->SpellFamilyName != SPELLFAMILY_ROGUE)
            return false;
        uint32 first = spellInfo->GetFirstRankSpell()->Id;
        return first < FIRST_RUNE_SPELL || (first >= FIRST_BLOODY_POISON && first <= LAST_BLOODY_POISON);
    }
}

#endif
