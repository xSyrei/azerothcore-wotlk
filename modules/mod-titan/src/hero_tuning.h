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

// A Hero's damage tuning shared by more than one file.
namespace HeroTuning
{
    // Every Rogue ability's damage (hero_resources.cpp, titan_hero_damage_tuning): 30% more, then 300% more on top
    // (x4). The runes keep to the 30%: what reads a Rogue ability's damage as dealt (a Nightmantle clone's mirror)
    // takes the 300% back out (the rest read it before the tuning: SpellScript::GetHitDamage).
    constexpr float ROGUE_ABILITY_SHARE = 1.3f;
    constexpr float ROGUE_ABILITY_BOOST = 4.0f;
}

#endif
