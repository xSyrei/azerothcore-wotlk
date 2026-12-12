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

#ifndef TITAN_FIREPIT_ACHIEVEMENTS_H
#define TITAN_FIREPIT_ACHIEVEMENTS_H

#include "Define.h"

class Player;

// Emberforge's achievements: the Firepit's (5100-5168) and the realm's firsts (5200-5206). Their names, texts,
// points and icons are client-patch/patch_achievements.py's (the client's tables and titan_achievements.sql's
// achievement_dbc rows); none has criteria: they are granted here, from the Firepit's moments (firepit.cpp).
namespace FirepitAchievements
{
    enum : uint32
    {
        // Feats of the pit.
        UNTOUCHABLE = 5137, NOT_TODAY = 5138, PRESSURE_COOKER = 5139, SPOILS_OF_WAR = 5140,
        LAST_ONE_STANDING = 5141, WHELP_WRANGLER = 5142, DAMAGE_DEALER = 5143, HEALING_HANDS = 5144,
        UNBREAKABLE = 5145, BLAZING_VANQUISHER = 5152, FLAMEWREATH = 5153,
        // The pit's legends: the hardest.
        BLINK_OF_AN_EMBER = 5155, THE_UNDYING = 5156, SIXFOLD_CROWN = 5157, WILDFIRE_RUN = 5159,
        PERFECT_FORGE = 5161, BONESTORM_AWKWARD = 5163, ACROSS_SIX = 5165, SHATTERED = 5167,
        STOKIN_THE_FURNACE = 5168,
        // The bosses.
        LADDER_CLIMBER = 5130, TIME_TO_SPARE = 5131, DOWN_TO_THE_WIRE = 5132, EGG_SMASHER = 5133,
        HOLDING_YOUR_BREATH = 5134, DRAGONSLAYER = 5135, CROWD_GOES_WILD = 5136,
        // The realm's firsts.
        REALM_FIRST_LEVEL_CAP = 5200, REALM_FIRST_ONYXIA = 5205,
    };

    // The achievement for the Hero, unless they have it (or, a realm first, the realm has). Some carry a reward: a
    // title (CharTitles 178-190, patch_achievements.py's TITLES) or a cosmetic spell (src/cosmetics.cpp), given as
    // they are earned and, at login, to whoever earned the achievement before it had one.
    void Award(Player* player, uint32 id);

    // Every reward above (titles and cosmetic spells) and the Blazing Champion's Wings, without the achievements: a
    // GM's test (.firepit rewards). How many were new.
    uint32 GiveAllRewards(Player* player);

    // Takes back every reward whose achievement the Hero has not earned (.firepit resetrewards; the Blazing
    // Champion's Wings: Dragonfire, wave 105). How many were taken.
    uint32 TakeUnearnedRewards(Player* player);

    // A wave cleared in a run of `groupSize` Heroes: the wave achievements (alone, a pair, three, ten too) and the
    // realm's firsts for it.
    void WaveCleared(Player* player, uint32 wave, uint32 groupSize);

    // A major boss down (its MajorKind: 1 the Ashfleet Captain ... 6 Onyxia), and with every one: Lord of the Firepit.
    void MajorDown(Player* player, uint8 kind);

    // A ladder boss down (its place in the ladder, of `total`): every one: Ladder Climber.
    void LadderDown(Player* player, uint8 index, uint8 total);

    // A run over: its killing blows and the bosses that fell in it, added to the Hero's lifetime tallies.
    void RunFinished(Player* player, uint32 kills, uint32 bosses);
}

#endif
