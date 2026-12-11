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

#include "wildcard.h"
#include "prestige.h"
#include "specs.h"
#include "Chat.h"
#include "DBCStores.h"
#include "GameTime.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellAuraDefines.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringConvert.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <algorithm>
#include <map>
#include <string>
#include <unordered_map>

// Server side of the Classless window (client addon: client-patch/AddOns/Emberforge_Classless).
//
// Both sides talk in addon whispers the player sends to and receives from themself, prefix EFCL:
//   client -> server   LIST                      send the ability list
//                      PICK,<first rank id>      spend a Selection pick on that ability
//                      ROLE,<role>               play that role (Wildcard::Role; not in combat)
//                      CANCEL,<spell id>         leave that stance, presence or form (the game will not)
//                      CASTAT,<spell id>         cast that ground spell where the player stands (/castplayer)
//                      ODDS                      send the next ability roll's odds
//   server -> client   B / T,<class>,<skill line>,<name>
//                      A,<class>.<skill line>.<level>.<id>[.<needs>];...   needs: groups by '+', each one of
//                                                its abilities by '/' (first ranks: a form, stealth, a pet)
//                      U,<class>,<tree order>,<tab id>
//                      N,<tab>.<talent>.<row>.<col>.<rank1>+<rank2>....<requires talent>.<its rank>;...
//                      Q,<first rank id>.<talent id>.<capstone roles>;...   abilities from talents (talent id 0:
//                                                none) and capstones (the RoleMask() bits of the roles they come
//                                                to, at the capstone level only; 0: not one) / E
//                                                the list (begin, spec tabs, abilities, talent trees, end)
//                      K0 / K,<id>,...           known abilities (clear, then first rank ids)
//                      R0 / R,<talent id>:<rank>,...   owned talent ranks (clear, then talents)
//                      S,<picks left>,<locked>,<lock level>,<role>
//                      G,<spell id>,<first rank id>,<level>   ability spin (for that level's roll)
//                      H,<talent id>,<spell id>,<rank>,<level>   talent spin
//                      O                         open the window
//                      I,<0|1>                   spell ids on tooltips (GMs: .spellids)
//                      W0,<role>,<candidates>,<heal-only %>,<kit need>,<no cooldown>,<off role>
//                      W,<first rank id>.<weight x100>.<chance per million>.<role factor x10>.<school matches>.<bits>;...
//                      WE                        the next ability roll's odds (Wildcard::NextAbilityOdds), likeliest
//                                                first; bits: 1 builds on, 2 resource match, 4 utility, 8 cooldown
namespace
{
    constexpr char const* PREFIX = "EFCL";
    constexpr char const* SPELL_IDS_SETTING = "mod-titan-spell-ids";
    constexpr std::size_t MAX_PAYLOAD = 230;    // the client caps prefix + message at 254 characters

    void SendAddon(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    // Sends items as "<head><item><sep><item>..." in as few messages as fit.
    void SendBatched(Player* player, std::string const& head, std::vector<std::string> const& items, char sep)
    {
        std::string payload = head;
        for (std::string const& item : items)
        {
            if (payload.size() > head.size() && payload.size() + 1 + item.size() > MAX_PAYLOAD)
            {
                SendAddon(player, payload);
                payload = head;
            }

            if (payload.size() > head.size())
                payload += sep;
            payload += item;
        }

        if (payload.size() > head.size())
            SendAddon(player, payload);
    }

    // Every playable class's talent trees: tabs (class, order, id), then talents.
    void SendTalentTrees(Player* player)
    {
        std::vector<std::string> talents;
        for (uint32 i = 0; i < sTalentTabStore.GetNumRows(); ++i)
        {
            TalentTabEntry const* tab = sTalentTabStore.LookupEntry(i);
            if (!tab || tab->petTalentMask || !(tab->ClassMask & Wildcard::HERO_TALENT_CLASSMASK))
                continue;

            uint8 classId = 0;
            for (uint8 c = CLASS_WARRIOR; c <= Wildcard::CLASS_DEMON_HUNTER; ++c)
                if (tab->ClassMask & (1 << (c - 1)))
                    classId = c;
            SendAddon(player, Acore::StringFormat("U,{},{},{}", classId, tab->tabpage, tab->TalentTabID));
        }

        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
        {
            TalentEntry const* talent = sTalentStore.LookupEntry(i);
            if (!talent)
                continue;

            TalentTabEntry const* tab = sTalentTabStore.LookupEntry(talent->TalentTab);
            if (!tab || tab->petTalentMask || !(tab->ClassMask & Wildcard::HERO_TALENT_CLASSMASK))
                continue;

            std::string ranks;
            for (uint32 rankSpell : talent->RankID)
                if (rankSpell)
                    ranks += (ranks.empty() ? "" : "+") + std::to_string(rankSpell);

            // Prerequisite talent and the rank it needs (DependsOnRank counts from 0), for the tree's arrows.
            talents.push_back(Acore::StringFormat("{}.{}.{}.{}.{}.{}.{}", talent->TalentTab, talent->TalentID,
                talent->Row, talent->Col, ranks, talent->DependsOn, talent->DependsOn ? talent->DependsOnRank + 1 : 0));
        }

        SendBatched(player, "N,", talents, ';');

        std::vector<std::string> special;
        for (Wildcard::Ability const& ability : Wildcard::Abilities())
            if (ability.Offered && (ability.TalentId || ability.Capstone))
                special.push_back(Acore::StringFormat("{}.{}.{}", ability.Ranks.front().SpellId, ability.TalentId,
                    ability.Capstone ? ability.CapstoneRoles : 0));
        SendBatched(player, "Q,", special, ';');
    }

    void SendTalentRanks(Player* player)
    {
        std::vector<std::string> owned;
        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
            if (TalentEntry const* talent = sTalentStore.LookupEntry(i))
            {
                // A talent learned as an ability: lit while the ability is known (any rank, or what it teaches).
                if (Wildcard::Ability const* ability = Wildcard::TalentAbility(talent->TalentID);
                    ability && Wildcard::KnownRank(player, *ability) >= 0)
                {
                    owned.push_back(Acore::StringFormat("{}:1", talent->TalentID));
                    continue;
                }

                for (uint8 rank = MAX_TALENT_RANK; rank > 0; --rank)
                    if (uint32 rankSpell = talent->RankID[rank - 1];
                        rankSpell && (player->HasTalent(rankSpell, player->GetActiveSpec())
                            || player->HasSpell(rankSpell)))
                    {
                        owned.push_back(Acore::StringFormat("{}:{}", talent->TalentID, rank));
                        break;
                    }
            }

        // R0, the batches, RE: the addon shows the ranks once they are all in (Emberforge_Classless).
        SendAddon(player, "R0");
        SendBatched(player, "R,", owned, ',');
        SendAddon(player, "RE");
    }

    void SendList(Player* player)
    {
        LocaleConstant locale = player->GetSession()->GetSessionDbcLocale();
        std::map<uint32, uint8> tabs;   // skill line -> class
        std::vector<std::string> abilities;
        for (Wildcard::Ability const& ability : Wildcard::Abilities())
        {
            // One of a faction's pair (Bloodlust or Heroism): the player's.
            if (!ability.Offered || !Wildcard::FitsPlayer(player, ability))
                continue;

            if (ability.SkillLine)
                tabs.emplace(ability.SkillLine, ability.ClassId);

            std::string entry = Acore::StringFormat("{}.{}.{}.{}", ability.ClassId, ability.SkillLine,
                ability.Ranks.front().Level, ability.Ranks.front().SpellId);
            // Its requirements: groups (+) of givers (/). The combo point group leads with a 0 (the window names it
            // "an ability that awards combo points" instead of listing every builder); a class's group (Poisons: any
            // Rogue ability) is c<class> alone, the window knowing every ability's class.
            for (std::size_t group = 0; group < ability.Requires.size(); ++group)
            {
                entry += group ? '+' : '.';
                if (int(group) == ability.ClassGroup)
                {
                    entry += "c" + std::to_string(ability.ClassId);
                    continue;
                }
                if (int(group) == ability.ComboGroup)
                    entry += "0/";
                for (std::size_t i = 0; i < ability.Requires[group].size(); ++i)
                    entry += (i ? "/" : "") + std::to_string(ability.Requires[group][i]);
            }
            abilities.push_back(std::move(entry));
        }

        SendAddon(player, "B");
        for (auto const& [skillLine, classId] : tabs)
            if (SkillLineEntry const* skill = sSkillLineStore.LookupEntry(skillLine))
            {
                char const* name = skill->name[locale] ? skill->name[locale] : "";
                SendAddon(player, Acore::StringFormat("T,{},{},{}", classId, skillLine, name));
            }
            else if (char const* name = Wildcard::CustomSkillLineName(skillLine))
                SendAddon(player, Acore::StringFormat("T,{},{},{}", classId, skillLine, name));

        SendBatched(player, "A,", abilities, ';');
        SendTalentTrees(player);
        SendAddon(player, "E");
        Classless::SendKnown(player);
        Classless::SendState(player);
    }

    void Pick(Player* player, uint32 spellId)
    {
        if (Specs::IsDormant(player))
        {
            ChatHandler(player->GetSession()).SendSysMessage("This specialization is empty until you prestige in it.");
            return;
        }
        ChatHandler handler(player->GetSession());
        Wildcard::Ability const* ability = Wildcard::FindAbility(spellId);
        uint32 picks = Wildcard::GetPicks(player);
        // The kit holds KIT_SIZE abilities, whatever picks are left over.
        if (picks && Wildcard::KitAbilities(player) >= Wildcard::KIT_SIZE)
        {
            picks = 0;
            Wildcard::SetPicks(player, 0);
        }
        if (!Wildcard::IsHero(player) || Wildcard::IsKitLocked(player) || !picks)
            handler.SendSysMessage("You have no ability picks. Use the Titan Tome of Selection first.");
        else if (ability && Wildcard::PetConflict(player, *ability))
            handler.SendSysMessage("A Hero keeps one kind of pet: your demons, beast or undead minion rule it out.");
        else if (ability && !Wildcard::MeetsRequirements(player, *ability))
            handler.SendSysMessage("You need its form, stance, stealth, pet or combo point ability first.");
        else if (!ability || !Wildcard::CanLearn(player, *ability))
            handler.SendSysMessage("You cannot learn that ability yet.");
        else
        {
            Wildcard::Learn(player, *ability, "picked");
            Wildcard::SetPicks(player, picks - 1);
        }

        Classless::SendKnown(player);
        Classless::SendState(player);
    }

    // /castplayer (the Classless addon): a ground-targeted spell the player knows (Death and Decay, Blizzard, Rain of
    // Fire...) cast where they stand, as if they had clicked their own feet: a normal cast, its cost, cast time and
    // cooldowns as ever. The 3.3.5 client has no @player or @cursor for ground spells.
    void CastAtFeet(Player* player, uint32 spellId)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
        if (!spellInfo || !player->HasActiveSpell(spellId) || !player->IsAlive())
            return;
        if (!(spellInfo->GetExplicitTargetMask() & TARGET_FLAG_DEST_LOCATION))
        {
            ChatHandler(player->GetSession()).SendSysMessage("/castplayer is for spells cast on the ground.");
            return;
        }
        player->CastSpell(player->GetPositionX(), player->GetPositionY(), player->GetPositionZ(), spellId, false);
    }

    // The Death Knight's presences: auras the game never lets go (SPELL_ATTR0_NO_AURA_CANCEL), every rank.
    constexpr uint32 PRESENCES[] = { 48263, 48265, 48266 };

    // Leaves a stance, presence or form the player is in. The game keeps a warrior in a stance (their forms are
    // not toggleable: SpellShapeshiftForm.dbc) and a death knight in a presence; a Hero need not stay in either:
    // the Classless addon asks for it when one is cast again while it is up, or its buff is right-clicked.
    // When each Hero's stance, presence or form aura was put up (ms), and which aura: a warrior's stances show no buff,
    // so the addon asks to leave one whenever it is cast (it cannot tell whether the Hero was in it); the ask that
    // follows the cast entering it finds the aura just made and is ignored. Casting the stance the Hero is in only
    // refreshes the aura (the same one), which keeps its time.
    struct FormTime
    {
        Aura const* FormAura = nullptr;
        uint64 AppliedMs = 0;
    };
    std::unordered_map<ObjectGuid, FormTime> formTimes;
    constexpr uint64 JUST_ENTERED_MS = 400;

    bool JustEntered(Player* player, uint32 spellId)
    {
        auto itr = formTimes.find(player->GetGUID());
        Aura const* aura = player->GetAura(spellId);
        return aura && itr != formTimes.end() && itr->second.FormAura == aura
            && GameTime::GetGameTimeMS().count() - itr->second.AppliedMs < JUST_ENTERED_MS;
    }

    void CancelForm(Player* player, uint32 spellId)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
        if (!Wildcard::IsHero(player) || !spellInfo || !spellInfo->IsPositive() || spellInfo->IsPassive())
            return;

        uint32 firstRank = spellInfo->GetFirstRankSpell()->Id;
        bool presence = std::find(std::begin(PRESENCES), std::end(PRESENCES), firstRank) != std::end(PRESENCES);
        if (!presence && !spellInfo->HasAura(SPELL_AURA_MOD_SHAPESHIFT) && !spellInfo->HasAura(SPELL_AURA_MOD_STEALTH))
            return;

        if (JustEntered(player, spellId))
            return;
        player->RemoveOwnedAura(spellId, ObjectGuid::Empty, 0, AURA_REMOVE_BY_CANCEL);
    }
}

namespace Classless
{
    void SendState(Player* player)
    {
        SendAddon(player, Acore::StringFormat("S,{},{},{},{}", Wildcard::GetPicks(player),
            Wildcard::IsKitLocked(player) ? 1 : 0, Wildcard::LOCK_LEVEL, uint32(Wildcard::GetRole(player))));
        SendAddon(player, ShowsSpellIds(player) ? "I,1" : "I,0");
    }

    bool ShowsSpellIds(Player* player)
    {
        return player->GetSession()->GetSecurity() >= SEC_GAMEMASTER
            && player->GetPlayerSetting(SPELL_IDS_SETTING, 0).value;
    }

    void SetShowSpellIds(Player* player, bool show)
    {
        player->UpdatePlayerSetting(SPELL_IDS_SETTING, 0, show ? 1 : 0);
        SendAddon(player, ShowsSpellIds(player) ? "I,1" : "I,0");
    }

    void SendKnown(Player* player)
    {
        std::vector<std::string> known;
        for (Wildcard::Ability const& ability : Wildcard::Abilities())
            if (ability.Offered && Wildcard::KnownRank(player, ability) >= 0)
                known.push_back(std::to_string(ability.Ranks.front().SpellId));

        // K0, the batches, KE: the addon shows them once they are all in.
        SendAddon(player, "K0");
        SendBatched(player, "K,", known, ',');
        SendAddon(player, "KE");
        SendTalentRanks(player);
    }

    // A targeted reroll's bad-luck protection (the targeted reroll window's odds): WH,<talent 0|1>,<target's first
    // rank>,<Eyes spent on it>,<the Eyes it is sure by>.
    void SendHunt(Player* player)
    {
        bool talent = false;
        uint32 target = 0, spent = 0;
        Wildcard::HuntState(player, talent, target, spent);
        SendAddon(player, Acore::StringFormat("WH,{},{},{},{}", talent ? 1 : 0, target, spent,
            Wildcard::HUNT_GUARANTEE));
    }

    // The odds panel: every ability the next ability roll can give, its weight and chance.
    void SendOdds(Player* player)
    {
        if (!Wildcard::IsHero(player))
            return;
        Wildcard::OddsSummary summary;
        std::vector<Wildcard::AbilityOdds> odds = Wildcard::NextAbilityOdds(player, summary);
        std::vector<std::string> items;
        items.reserve(odds.size());
        for (Wildcard::AbilityOdds const& entry : odds)
        {
            uint8 bits = (entry.BuildsOn ? 1 : 0) | (entry.ResourceMatch ? 2 : 0) | (entry.Utility ? 4 : 0)
                | (entry.Cooldown ? 8 : 0);
            items.push_back(Acore::StringFormat("{}.{}.{}.{}.{}.{}", entry.Entry->Ranks.front().SpellId,
                uint32(entry.Weight * 100.0f + 0.5f), uint32(entry.Chance * 1000000.0f + 0.5f),
                uint32(entry.RoleFactor * 10.0f + 0.5f), entry.SchoolMatches, bits));
        }
        SendAddon(player, Acore::StringFormat("W0,{},{},{},{},{},{}", uint32(summary.HeroRole), summary.Candidates,
            summary.HealOnlyPct, summary.KitNeed, summary.NoCooldown ? 1 : 0,
            summary.OffRole ? 1 : 0));
        SendBatched(player, "W,", items, ';');
        SendHunt(player);
        SendAddon(player, "WE");
    }

    // The next talent roll's odds (the panel's Talents view): WT0,<role>,<linked>,<for the role>,<heals>,<heal %>,
    // <bear %>,<linked %>, then WT,<first rank spell>.<rank>.<weight x100>.<chance per million>.<kind>.<bits>;...
    // (rank from 1; kind 3 an ability's own, 2 its class's, 1 the role's; bits 1 quickens casts, 2 a Healer's
    // healing one, 4 a bear tank's), then WTE.
    void SendTalentOdds(Player* player)
    {
        if (!Wildcard::IsHero(player))
            return;
        Wildcard::TalentOddsSummary summary;
        std::vector<Wildcard::TalentOdds> odds = Wildcard::NextTalentOdds(player, summary);
        std::vector<std::string> items;
        items.reserve(odds.size());
        for (Wildcard::TalentOdds const& entry : odds)
        {
            uint8 bits = (entry.Speed ? 1 : 0) | (entry.Healing ? 2 : 0) | (entry.Bear ? 4 : 0);
            items.push_back(Acore::StringFormat("{}.{}.{}.{}.{}.{}", entry.Entry->RankID[0], entry.Rank + 1,
                uint32(entry.Weight * 100.0f + 0.5f), uint32(entry.Chance * 1000000.0f + 0.5f), entry.Kind, bits));
        }
        SendAddon(player, Acore::StringFormat("WT0,{},{},{},{},{},{},{}", uint32(summary.HeroRole), summary.Linked,
            summary.ForRole, summary.Heals, summary.HealPct, summary.BearPct, summary.LinkedPct));
        SendBatched(player, "WT,", items, ';');
        SendHunt(player);
        SendAddon(player, "WTE");
    }

    void Open(Player* player)
    {
        SendAddon(player, "O");
    }

    void Reveal(Player* player, Wildcard::Ability const& ability, uint8 level)
    {
        int32 known = Wildcard::KnownRank(player, ability);
        if (known < 0)
            return;

        SendAddon(player, Acore::StringFormat("G,{},{},{}", ability.Ranks[known].SpellId,
            ability.Ranks.front().SpellId, level));
    }

    void RevealTalent(Player* player, uint32 talentId, uint32 spellId, uint8 rank, uint8 level)
    {
        SendAddon(player, Acore::StringFormat("H,{},{},{},{}", talentId, spellId, rank, level));
    }
}

class titan_classless : public PlayerScript
{
public:
    titan_classless() : PlayerScript("titan_classless", {
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT
    }) { }

    // Requests from the addon: whispers to oneself in the addon language with our prefix. They are
    // handled here and never delivered.
    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;

        std::string_view request = std::string_view(msg).substr(prefix.size());
        if (request == "LIST")
            SendList(player);
        else if (request == "ODDS")
            Classless::SendOdds(player);
        else if (request == "TODDS")
            Classless::SendTalentOdds(player);
        else if (request.starts_with("PICK,"))
        {
            if (Optional<uint32> spellId = Acore::StringTo<uint32>(request.substr(5)))
                Pick(player, *spellId);
        }
        else if (request.starts_with("CANCEL,"))
        {
            if (Optional<uint32> spellId = Acore::StringTo<uint32>(request.substr(7)))
                CancelForm(player, *spellId);
        }
        else if (request.starts_with("CASTAT,"))
        {
            if (Optional<uint32> spellId = Acore::StringTo<uint32>(request.substr(7)))
                CastAtFeet(player, *spellId);
        }
        else if (request.starts_with("ROLE,"))
        {
            Optional<uint32> role = Acore::StringTo<uint32>(request.substr(5));
            if (Wildcard::IsHero(player) && role && *role < Wildcard::MAX_ROLES)
            {
                // The role can change during a prestige run too (the specialization cannot: specs.cpp).
                if (!Wildcard::SetRole(player, Wildcard::Role(*role)))
                    ChatHandler(player->GetSession()).SendSysMessage("You can't change your role in combat.");
                Classless::SendState(player);
            }
        }

        return false;
    }
};

// Notes when a Hero's stance, presence or form aura is made (not when it is refreshed): CancelForm's JustEntered.
class titan_classless_forms : public UnitScript
{
public:
    titan_classless_forms() : UnitScript("titan_classless_forms", true, { UNITHOOK_ON_AURA_APPLY }) { }

    void OnAuraApply(Unit* unit, Aura* aura) override
    {
        Player* player = unit->ToPlayer();
        if (!player || !aura || aura->GetCasterGUID() != player->GetGUID()
            || !aura->GetSpellInfo()->HasAura(SPELL_AURA_MOD_SHAPESHIFT) || !Wildcard::IsHero(player))
            return;
        FormTime& time = formTimes[player->GetGUID()];
        if (time.FormAura == aura)
            return;
        time.FormAura = aura;
        time.AppliedMs = GameTime::GetGameTimeMS().count();
    }
};

void AddSC_classless()
{
    new titan_classless();
    new titan_classless_forms();
}
