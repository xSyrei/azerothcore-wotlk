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

#include "firepit_achievements.h"
#include "AccountMgr.h"
#include "AchievementMgr.h"
#include "DatabaseEnv.h"
#include "DBCStores.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "World.h"
#include "WorldConfig.h"
#include <array>
#include <mutex>
#include <unordered_map>

// The lifetime tallies (titan_firepit_tally): runs finished, killing blows, bosses fallen, the ladder's bosses down
// (a bit each). Kept in memory while the Hero is online, saved as they change.
namespace
{
    enum Tally : uint8 { TALLY_RUNS = 1, TALLY_KILLS, TALLY_BOSSES, TALLY_LADDER, TALLY_END };
    using Tallies = std::array<uint64, TALLY_END>;

    std::mutex talliesLock;
    std::unordered_map<uint32, Tallies> tallies;

    // Each: (the wave, the achievement) for any company, alone, a pair, three, ten.
    struct WaveAward
    {
        uint32 wave;
        uint32 id;
    };
    WaveAward const ANY_COMPANY[] = { { 5, 5100 }, { 10, 5101 }, { 15, 5102 }, { 20, 5103 }, { 25, 5104 },
        { 30, 5105 }, { 40, 5106 }, { 50, 5107 }, { 60, 5108 }, { 75, 5109 }, { 90, 5110 }, { 100, 5111 },
        { 105, 5112 }, { 120, 5113 }, { 150, 5114 }, { 200, 5158 } };
    WaveAward const ALONE[] = { { 15, 5115 }, { 30, 5116 }, { 45, 5117 }, { 60, 5118 }, { 100, 5119 } };
    constexpr uint32 PAIR_WAVE = 30, PAIR = 5120, THREE_WAVE = 45, THREE = 5121, TEN_WAVE = 30, TEN = 5122;
    WaveAward const REALM_FIRSTS[] = { { 50, 5201 }, { 100, 5202 }, { 150, 5203 } };
    constexpr uint32 REALM_FIRST_ALONE_WAVE = 50, REALM_FIRST_ALONE = 5204;

    uint32 const MAJORS[] = { 0, 5123, 5124, 5125, 5126, 5127, 5128, 5162, 5164, 5166 };   // by MajorKind
    constexpr uint32 LORD_OF_THE_FIREPIT = 5129, REALM_FIRST_LORD = 5206;

    WaveAward const RUNS[] = { { 10, 5146 }, { 50, 5147 } };
    WaveAward const KILLS[] = { { 1000, 5148 }, { 10000, 5149 }, { 100000, 5154 }, { 1000000, 5160 } };
    WaveAward const BOSSES[] = { { 25, 5150 }, { 100, 5151 } };

    // The Blazing Champion's Wings: taught on clearing wave 105 (firepit.cpp), as Dragonfire is earned.
    constexpr uint32 SPELL_BLAZING_WINGS = 94703, DRAGONFIRE = 5112;

    // The achievements' rewards: a title (CharTitles.dbc ids, patch_achievements.py's TITLES, chartitles_dbc) or a
    // cosmetic spell (src/cosmetics.cpp: the weapon glows, Ember Footprints, Flamewreath).
    struct Reward
    {
        uint32 achievement;
        uint32 title;
        uint32 spell;
    };
    Reward const REWARDS[] = {
        { 5104, 178, 0 },       // Trial by Ember (wave 25): Firepit Challenger %s
        { 5107, 179, 0 },       // Burning Bright (wave 50): %s the Unburnt
        { 5109, 180, 0 },       // Inferno (wave 75): %s of the Firepit
        { 5110, 0, 94704 },     // Pyre Lord (wave 90): Emberglow
        { 5111, 181, 0 },       // The Hundredth Wave (wave 100): Pitlord %s
        { 5113, 0, 94705 },     // Beyond the Flame (wave 120): Frostfire Glow
        { 5114, 182, 0 },       // Eternal Flame (wave 150): %s of the Depths
        { 5128, 184, 0 },       // Broodmother's End (Onyxia): %s, Onyxia's Bane
        { 5129, 183, 0 },       // Lord of the Firepit (all nine majors): %s, Lord of the Arena
        { 5135, 185, 0 },       // Dragonslayer (Onyxia alone): %s the Queen-Slayer
        { 5151, 0, 94706 },     // Boss Hunter (100 bosses): Searing Glow
        { 5152, 186, 0 },       // Blazing Vanquisher: Blazing Vanquisher %s
        { 5153, 0, 94708 },     // Flamewreath (a deathless run, waves 1 to 130): Flamewreath
        { 5154, 0, 94707 },     // A Hundred Thousand Fallen (100,000 killing blows): Ember Footprints
        { 5155, 187, 94709 },   // Blink of an Ember (wave 100 in a minute): %s the Firestorm, Phoenix Wings
        { 5156, 188, 94710 },   // The Undying (waves 1-100 alone, never falling): %s the Undying, Molten Wings
        { 5157, 0, 94711 },     // Sixfold Crown (six majors in one run): Ashen Wings
        { 5158, 189, 94712 },   // Two Hundred Waves (wave 200): %s, Inferno Incarnate, Wings of the Inferno
        { 5159, 0, 94713 },     // Wildfire Run (wave 50 in 20 min from wave 1): Cinderstorm
        { 5160, 190, 0 },       // A Million Fallen (1,000,000 killing blows): %s the Endless
        { 5161, 0, 94714 },     // Perfect Forge (the Forgewarden, no beam hits): Runeforged Glow
        { 5163, 0, 90621 },     // BONEEEEESTO- (Lord Marrowgar within 4 min): Scorched Frostblood Vanquisher
    };

    // The achievement's reward for a Hero who has it and not yet its title or spell.
    void GiveReward(Player* player, uint32 achievement)
    {
        for (Reward const& reward : REWARDS)
        {
            if (reward.achievement != achievement)
                continue;
            if (CharTitlesEntry const* title = reward.title ? sCharTitlesStore.LookupEntry(reward.title) : nullptr)
                if (!player->HasTitle(title))
                    player->SetTitle(title);
            if (reward.spell && !player->HasSpell(reward.spell))
                player->learnSpell(reward.spell);
        }
    }

    void Save(uint32 guid, uint8 tally, uint64 value)
    {
        CharacterDatabase.Execute("REPLACE INTO `titan_firepit_tally` (`guid`, `tally`, `value`) VALUES ({}, {}, {})",
            guid, tally, value);
    }

    // The Hero's tally after `change` (from its value before), saved.
    template<typename Change>
    uint64 Update(Player* player, uint8 tally, Change change)
    {
        uint32 guid = player->GetGUID().GetCounter();
        uint64 value;
        {
            std::lock_guard guard(talliesLock);
            uint64& stored = tallies[guid][tally];
            stored = change(stored);
            value = stored;
        }
        Save(guid, tally, value);
        return value;
    }
}

namespace FirepitAchievements
{
    void Award(Player* player, uint32 id)
    {
        if (!player || player->HasAchieved(id))
            return;
        AchievementEntry const* entry = sAchievementStore.LookupEntry(id);
        if (!entry)
            return;
        if ((entry->flags & (ACHIEVEMENT_FLAG_REALM_FIRST_REACH | ACHIEVEMENT_FLAG_REALM_FIRST_KILL))
            && sAchievementMgr->IsRealmCompleted(entry))
            return;
        player->CompletedAchievement(entry);
    }

    uint32 GiveAllRewards(Player* player)
    {
        uint32 given = 0;
        for (Reward const& reward : REWARDS)
        {
            if (CharTitlesEntry const* title = reward.title ? sCharTitlesStore.LookupEntry(reward.title) : nullptr)
                if (!player->HasTitle(title))
                {
                    player->SetTitle(title);
                    ++given;
                }
            if (reward.spell && !player->HasSpell(reward.spell))
            {
                player->learnSpell(reward.spell);
                ++given;
            }
        }
        if (!player->HasSpell(SPELL_BLAZING_WINGS))
        {
            player->learnSpell(SPELL_BLAZING_WINGS);
            ++given;
        }
        return given;
    }

    uint32 TakeUnearnedRewards(Player* player)
    {
        uint32 taken = 0;
        auto take = [player, &taken](uint32 spell)
        {
            if (!player->HasSpell(spell))
                return;
            player->RemoveAurasDueToSpell(spell);
            player->removeSpell(spell, SPEC_MASK_ALL, false);
            ++taken;
        };
        for (Reward const& reward : REWARDS)
        {
            if (player->HasAchieved(reward.achievement))
                continue;
            if (CharTitlesEntry const* title = reward.title ? sCharTitlesStore.LookupEntry(reward.title) : nullptr)
                if (player->HasTitle(title))
                {
                    player->SetTitle(title, true);
                    ++taken;
                }
            if (reward.spell)
                take(reward.spell);
        }
        if (!player->HasAchieved(DRAGONFIRE))
            take(SPELL_BLAZING_WINGS);
        return taken;
    }

    void WaveCleared(Player* player, uint32 wave, uint32 groupSize)
    {
        for (WaveAward const& award : ANY_COMPANY)
            if (wave >= award.wave)
                Award(player, award.id);
        for (WaveAward const& award : REALM_FIRSTS)
            if (wave >= award.wave)
                Award(player, award.id);
        if (groupSize == 1)
        {
            for (WaveAward const& award : ALONE)
                if (wave >= award.wave)
                    Award(player, award.id);
            if (wave >= REALM_FIRST_ALONE_WAVE)
                Award(player, REALM_FIRST_ALONE);
        }
        if (groupSize == 2 && wave >= PAIR_WAVE)
            Award(player, PAIR);
        if (groupSize == 3 && wave >= THREE_WAVE)
            Award(player, THREE);
        if (groupSize >= 10 && wave >= TEN_WAVE)
            Award(player, TEN);
    }

    void MajorDown(Player* player, uint8 kind)
    {
        if (!kind || kind >= std::size(MAJORS))
            return;
        Award(player, MAJORS[kind]);
        for (uint8 k = 1; k < std::size(MAJORS); ++k)
            if (!player->HasAchieved(MAJORS[k]))
                return;
        Award(player, LORD_OF_THE_FIREPIT);
        Award(player, REALM_FIRST_LORD);
    }

    void LadderDown(Player* player, uint8 index, uint8 total)
    {
        uint64 all = (uint64(1) << total) - 1;
        uint64 down = Update(player, TALLY_LADDER, [index](uint64 bits) { return bits | (uint64(1) << index); });
        if ((down & all) == all)
            Award(player, LADDER_CLIMBER);
    }

    void RunFinished(Player* player, uint32 kills, uint32 bosses)
    {
        auto check = [player](uint64 value, auto const& awards)
        {
            for (WaveAward const& award : awards)
                if (value >= award.wave)
                    Award(player, award.id);
        };
        check(Update(player, TALLY_RUNS, [](uint64 v) { return v + 1; }), RUNS);
        check(Update(player, TALLY_KILLS, [kills](uint64 v) { return v + kills; }), KILLS);
        check(Update(player, TALLY_BOSSES, [bosses](uint64 v) { return v + bosses; }), BOSSES);
    }
}

// The tallies in and out with the Hero; the realm's first to the level cap (as they level: not at login, where it
// would go to whoever logged in first, not whoever got there first).
class titan_firepit_achievements : public PlayerScript
{
public:
    titan_firepit_achievements() : PlayerScript("titan_firepit_achievements", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LOGOUT,
        PLAYERHOOK_ON_LEVEL_CHANGED,
        PLAYERHOOK_ON_ACHI_COMPLETE
    }) { }

    void OnPlayerAchievementComplete(Player* player, AchievementEntry const* achievement) override
    {
        GiveReward(player, achievement->ID);
    }

    void OnPlayerLogin(Player* player) override
    {
        uint32 guid = player->GetGUID().GetCounter();
        Tallies loaded{};
        if (QueryResult result = CharacterDatabase.Query("SELECT `tally`, `value` FROM `titan_firepit_tally` "
            "WHERE `guid` = {}", guid))
            do
            {
                Field* fields = result->Fetch();
                uint8 tally = fields[0].Get<uint8>();
                if (tally < TALLY_END)
                    loaded[tally] = fields[1].Get<uint64>();
            } while (result->NextRow());
        {
            std::lock_guard guard(talliesLock);
            tallies[guid] = loaded;
        }
        // Rewards for achievements earned before they carried one.
        for (Reward const& reward : REWARDS)
            if (player->HasAchieved(reward.achievement))
                GiveReward(player, reward.achievement);
        // Ember Footprints were briefly A Thousand Fallen's reward: theirs only who have A Hundred Thousand Fallen
        // (a GM keeps a tester's, .firepit rewards).
        constexpr uint32 SPELL_EMBER_FOOTPRINTS = 94707, HUNDRED_THOUSAND_FALLEN = 5154;
        if (player->HasSpell(SPELL_EMBER_FOOTPRINTS) && !player->HasAchieved(HUNDRED_THOUSAND_FALLEN)
            && AccountMgr::IsPlayerAccount(player->GetSession()->GetSecurity()))
        {
            player->RemoveAurasDueToSpell(SPELL_EMBER_FOOTPRINTS);
            player->removeSpell(SPELL_EMBER_FOOTPRINTS, SPEC_MASK_ALL, false);
        }
    }

    void OnPlayerLogout(Player* player) override
    {
        std::lock_guard guard(talliesLock);
        tallies.erase(player->GetGUID().GetCounter());
    }

    void OnPlayerLevelChanged(Player* player, uint8 /*oldLevel*/) override
    {
        if (player->GetLevel() >= sWorld->getIntConfig(CONFIG_MAX_PLAYER_LEVEL))
            FirepitAchievements::Award(player, FirepitAchievements::REALM_FIRST_LEVEL_CAP);
    }
};

void AddSC_firepit_achievements()
{
    new titan_firepit_achievements();
}
