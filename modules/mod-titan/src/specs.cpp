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

#include "specs.h"
#include "cards.h"
#include "emberspark.h"
#include "prestige.h"
#include "runes.h"
#include "wildcard.h"
#include "Chat.h"
#include "DBCStores.h"
#include "DatabaseEnv.h"
#include "Player.h"
#include "Random.h"
#include "ScriptMgr.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringConvert.h"
#include "StringFormat.h"
#include "Tokenize.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <algorithm>
#include <array>
#include <map>
#include <set>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

// Specializations: a Hero's loadouts of Wildcard abilities and talents (characters database: titan_specs, and
// titan_spec_entries for what each holds).
//
// - Fourteen (MAX_SPECS): Specialization I and II free, III to XIV bought from Silas Darkmoon (the Darkmoon window,
//   PRICES). One is active: its abilities and talents are the Hero's. Activating another (out of combat; the
//   Classless window's Specializations page) keeps the active one's, takes them away and puts the other's back. One never built
//   is empty (dormant): no abilities, talents, rune or bars, nothing rolled into it, until the Hero prestiges in it,
//   which builds it from level 1 as a new Hero's (the other specs keep their builds). A spec put back gets what its
//   level is owed since.
// - Each has a name and an icon, chosen in the Classless window.
// - A reroll (the die on an ability or talent in the Classless window) spends an Eye of Unlearning (cards.cpp): the
//   ability for another the Hero can learn (a capstone for another capstone), the talent's ranks for as many of other
//   talents. Several can be rerolled at once (an Eye each), and a targeted reroll rerolls one ability (or talent)
//   again and again (an Eye each time, up to a number the Hero sets) until the one they searched for comes.
// - Locks: a locked ability or talent is never rerolled; a locked specialization's none are. Nothing locked can be
//   prestiged: the Hero unlocks first. A prestige starts the active specialization over; the others keep their builds
//   (names, icons and the bought ones stay).
// - Card slots (titan_spec_cards): each specialization has CARD_SLOTS, each holding a card of the account's collection
//   (cards.cpp: a Skill or Talent Card) and a Golden Card besides. A card is in one place of a specialization at a
//   time: slotted again, it moves. Slotted cards stay through a prestige. The level-up rolls follow them (wildcard.cpp:
//   each ability roll gives the next slotted Skill Card unlocked by then, each talent roll the next Talent Card). They
//   lock with the kit (Wildcard::LOCK_LEVEL) in a built specialization: the active one until a prestige takes it back
//   to level 1, an inactive one built already for good; one never built stays open until the prestige that builds it.
//
// Addon whispers, prefix EFSP, to and from the Classless and Darkmoon windows:
//   from server   P,<active>,<eyes>   S,<spec>,<owned>,<locked>,<used>,<price>,<icon>,<name>   (each of them)
//                 C,<spec>,<locked 0|1>,<slot>.<golden 0|1>.<kind>.<id>;...   the slotted cards, and whether they are
//                   locked (one line at least for each spec; the client clears them on P)
//                 L0 / L,<kind>.<id>;...   the active spec's locks (kind: 0 ability by first rank, 1 talent)   PE
//   to server     LIST, ACTIVATE,<spec>, LOCK,<spec>,<0|1>, NAME,<spec>,<name>, ICON,<spec>,<icon>, BUY,<spec>,
//                 LOCKENTRY,<kind>,<id>,<0|1>, REROLL,<kind>,<id>, UNLEARN,<ability> (free, before the kit locks),
//                 MREROLL,<kind>,<id>.<id>... (several at once, an Eye each), TREROLL,<ability>,<target>,<max Eyes>
//                   (one ability rerolled until the target comes or max Eyes are spent), TREROLL,<id>,<target>,
//                   <max Eyes>,<kind> (kind 1: a talent, by talent id, rerolled until the talent whose first rank is
//                   target comes),
//                 SLOT,<spec>,<slot>,<golden 0|1>,<kind>,<id> (id 0: the slot emptied)
namespace
{
    constexpr char const* PREFIX = "EFSP";
    constexpr std::size_t MAX_PAYLOAD = 230;
    constexpr char const* SETTING_SOURCE = "mod-titan-specs";
    constexpr uint32 SETTING_ACTIVE = 0;
    constexpr uint32 SETTING_DORMANT = 1;       // the active spec is empty until the next prestige
    constexpr std::size_t MAX_MULTI_REROLL = 40;  // abilities (or talents) in one multi-reroll
    // A targeted reroll's try costs TARGETED_EYE_COST Eyes (1 for now, as a plain reroll; to go back up to 5 near
    // release, with Window.lua's TARGETED_COST); one targeted reroll makes at most the tries its guarantee is sure by.
    constexpr uint32 TARGETED_EYE_COST = 1;
    constexpr uint32 MAX_TARGETED_EYES = Wildcard::HUNT_GUARANTEE * TARGETED_EYE_COST;
    constexpr char const* WILDCARD_SOURCE = "mod-titan-wildcard";       // wildcard.cpp's settings
    constexpr uint32 WILDCARD_GRANTED = 0, WILDCARD_PICKS = 1, WILDCARD_CAPSTONE = 3;
    using Specs::MAX_SPECS;
    constexpr uint8 FREE_SPECS = 2;
    // Emberspark: III 25,000, then 25,000 more each, up to XIV's 300,000.
    constexpr std::array<uint32, MAX_SPECS> PRICES = { 0, 0, 25000, 50000, 75000, 100000, 125000, 150000, 175000,
        200000, 225000, 250000, 275000, 300000 };
    constexpr std::array<char const*, MAX_SPECS> NUMERALS = { "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX",
        "X", "XI", "XII", "XIII", "XIV" };
    constexpr std::size_t MAX_NAME = 24, MAX_ICON = 64;
    constexpr uint8 CARD_SLOTS = 8;

    enum EntryKind : uint8
    {
        ENTRY_ABILITY,
        ENTRY_TALENT,
    };

    struct Entry
    {
        uint8 Rank = 0;         // a talent's ranks (an inactive spec's); 0 for an ability
        bool Locked = false;
    };

    // A slotted card: kind 0 a Skill Card (its first rank), 1 a Talent Card (its talent); Id 0 an empty place.
    struct SlotCard
    {
        uint8 Kind = 0;
        uint32 Id = 0;
    };

    struct Spec
    {
        std::string Name;
        std::string Icon;
        bool Owned = false;
        bool Locked = false;
        bool Used = false;      // has been active: holds abilities and talents
        uint32 Granted = 0, Picks = 0, Capstone = 0;            // Wildcard's counts, while inactive
        std::map<std::pair<uint8, uint32>, Entry> Entries;      // inactive: all it holds; active: its locks
        std::map<uint8, std::pair<uint32, uint8>> Actions;      // inactive: its action bars (button: action, type)
        std::array<std::array<SlotCard, 2>, CARD_SLOTS> Cards;  // [slot][0 the card, 1 the Golden Card]
    };

    struct Loadouts
    {
        uint8 Pending = 4;
        uint8 Active = 0;
        std::array<Spec, MAX_SPECS> Specs;
    };

    std::unordered_map<ObjectGuid, Loadouts> loadouts;
    std::unordered_map<ObjectGuid, uint8> building;     // a spec being put back (Activate): its rolls follow its cards

    Loadouts* Loaded(Player* player)
    {
        auto itr = loadouts.find(player->GetGUID());
        return itr != loadouts.end() && !itr->second.Pending ? &itr->second : nullptr;
    }

    uint32 Wild(Player* player, uint32 index)
    {
        return player->GetPlayerSetting(WILDCARD_SOURCE, index).value;
    }

    std::string DefaultName(uint8 spec)
    {
        return std::string("Specialization ") + NUMERALS[spec];
    }

    // Names: letters, digits, spaces, ' and -; icons: an icon file's name.
    std::string Clean(std::string_view text, bool icon)
    {
        std::string out;
        for (char c : text)
        {
            bool ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')
                || (icon ? c == '_' : (c == ' ' || c == '\'' || c == '-'));
            if (ok && out.size() < (icon ? MAX_ICON : MAX_NAME))
                out += c;
        }
        while (!out.empty() && out.back() == ' ')
            out.pop_back();
        while (!out.empty() && out.front() == ' ')
            out.erase(out.begin());
        return out;
    }

    void SendAddon(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    // A built specialization's cards lock with the kit: the active one's at LOCK_LEVEL (open again after a prestige),
    // an inactive one's once built.
    bool CardsLocked(Player* player, Loadouts const& data, uint8 index)
    {
        return data.Specs[index].Used && (index != data.Active || Wildcard::IsKitLocked(player));
    }

    void Send(Player* player)
    {
        Loadouts* data = Loaded(player);
        if (!data)
            return;
        SendAddon(player, Acore::StringFormat("P,{},{},{}", data->Active, Cards::Eyes(player),
            Prestige::ReachedCap(player) ? 1 : 0));
        std::vector<std::string> locks;
        for (uint8 i = 0; i < MAX_SPECS; ++i)
        {
            Spec const& spec = data->Specs[i];
            SendAddon(player, Acore::StringFormat("S,{},{},{},{},{},{},{}", i, spec.Owned ? 1 : 0, spec.Locked ? 1 : 0,
                spec.Used || i == data->Active ? 1 : 0, spec.Owned ? 0 : PRICES[i], spec.Icon, spec.Name));
            std::string head = Acore::StringFormat("C,{},{},", i, CardsLocked(player, *data, i) ? 1 : 0);
            std::string payload = head;
            for (uint8 slot = 0; slot < CARD_SLOTS; ++slot)
                for (uint8 golden = 0; golden < 2; ++golden)
                    if (SlotCard const& card = spec.Cards[slot][golden]; card.Id)
                    {
                        std::string item = Acore::StringFormat("{}.{}.{}.{}", slot, golden, card.Kind, card.Id);
                        if (payload.size() > head.size() && payload.size() + item.size() + 1 > MAX_PAYLOAD)
                        {
                            SendAddon(player, payload);
                            payload = head;
                        }
                        payload += (payload.size() > head.size() ? ";" : "") + item;
                    }
            SendAddon(player, payload);
        }
        for (auto const& [key, entry] : data->Specs[data->Active].Entries)
            if (entry.Locked)
                locks.push_back(Acore::StringFormat("{}.{}", key.first, key.second));
        SendAddon(player, "L0");
        std::string payload = "L,";
        for (std::string const& lock : locks)
        {
            if (payload.size() > 2 && payload.size() + lock.size() + 1 > MAX_PAYLOAD)
            {
                SendAddon(player, payload);
                payload = "L,";
            }
            payload += (payload.size() > 2 ? ";" : "") + lock;
        }
        if (payload.size() > 2)
            SendAddon(player, payload);
        SendAddon(player, "PE");
    }

    void SaveSpec(Player* player, uint8 index, Spec const& spec)
    {
        std::string name = spec.Name, icon = spec.Icon;
        CharacterDatabase.EscapeString(name);
        CharacterDatabase.EscapeString(icon);
        CharacterDatabase.Execute(Acore::StringFormat("REPLACE INTO `titan_specs` (`guid`, `spec`, `name`, `icon`, "
            "`owned`, `locked`, `used`, `granted`, `picks`, `capstone`) "
            "VALUES ({}, {}, '{}', '{}', {}, {}, {}, {}, {}, {})", player->GetGUID().GetCounter(), index, name, icon,
            spec.Owned ? 1 : 0, spec.Locked ? 1 : 0, spec.Used ? 1 : 0, spec.Granted, spec.Picks, spec.Capstone));
    }

    void SaveEntries(Player* player, uint8 index, Spec const& spec)
    {
        uint32 guid = player->GetGUID().GetCounter();
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        trans->Append(Acore::StringFormat("DELETE FROM `titan_spec_entries` WHERE `guid` = {} AND `spec` = {}", guid,
            index));
        for (auto const& [key, entry] : spec.Entries)
            trans->Append(Acore::StringFormat("INSERT INTO `titan_spec_entries` (`guid`, `spec`, `kind`, `id`, `rank`, "
                "`locked`) VALUES ({}, {}, {}, {}, {}, {})", guid, index, key.first, key.second, entry.Rank,
                entry.Locked ? 1 : 0));
        CharacterDatabase.CommitTransaction(trans);
    }

    void SaveActions(Player* player, uint8 index, Spec const& spec)
    {
        uint32 guid = player->GetGUID().GetCounter();
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        trans->Append(Acore::StringFormat("DELETE FROM `titan_spec_actions` WHERE `guid` = {} AND `spec` = {}", guid,
            index));
        for (auto const& [button, action] : spec.Actions)
            trans->Append(Acore::StringFormat("INSERT INTO `titan_spec_actions` (`guid`, `spec`, `button`, `action`, "
                "`type`) VALUES ({}, {}, {}, {}, {})", guid, index, button, action.first, action.second));
        CharacterDatabase.CommitTransaction(trans);
    }

    void SaveCards(Player* player, uint8 index, Spec const& spec)
    {
        uint32 guid = player->GetGUID().GetCounter();
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        trans->Append(Acore::StringFormat("DELETE FROM `titan_spec_cards` WHERE `guid` = {} AND `spec` = {}", guid,
            index));
        for (uint8 slot = 0; slot < CARD_SLOTS; ++slot)
            for (uint8 golden = 0; golden < 2; ++golden)
                if (SlotCard const& card = spec.Cards[slot][golden]; card.Id)
                    trans->Append(Acore::StringFormat("INSERT INTO `titan_spec_cards` (`guid`, `spec`, `slot`, "
                        "`golden`, `kind`, `card_id`) VALUES ({}, {}, {}, {}, {}, {})", guid, index, slot, golden,
                        card.Kind, card.Id));
        CharacterDatabase.CommitTransaction(trans);
    }

    void Load(Player* player)
    {
        ObjectGuid guid = player->GetGUID();
        Loadouts& data = loadouts[guid];
        data = Loadouts();
        data.Active = uint8(std::min<uint32>(player->GetPlayerSetting(SETTING_SOURCE, SETTING_ACTIVE).value,
            MAX_SPECS - 1));
        for (uint8 i = 0; i < MAX_SPECS; ++i)
        {
            data.Specs[i].Name = DefaultName(i);
            data.Specs[i].Owned = i < FREE_SPECS;
        }
        bool dormant = player->GetPlayerSetting(SETTING_SOURCE, SETTING_DORMANT).value != 0;
        data.Specs[data.Active].Used = !dormant;
        QueryCallbackProcessor& queries = player->GetSession()->GetQueryProcessor();
        queries.AddCallback(CharacterDatabase.AsyncQuery(Acore::StringFormat("SELECT `spec`, `name`, `icon`, `owned`, "
            "`locked`, `used`, `granted`, `picks`, `capstone` FROM `titan_specs` WHERE `guid` = {}", guid.GetCounter()))
            .WithCallback([guid, dormant](QueryResult result)
        {
            auto itr = loadouts.find(guid);
            if (itr == loadouts.end())
                return;
            if (result)
                do
                {
                    Field* fields = result->Fetch();
                    uint8 index = fields[0].Get<uint8>();
                    if (index >= MAX_SPECS)
                        continue;
                    Spec& spec = itr->second.Specs[index];
                    std::string name = Clean(fields[1].Get<std::string>(), false);
                    spec.Name = name.empty() ? DefaultName(index) : name;
                    spec.Icon = Clean(fields[2].Get<std::string>(), true);
                    spec.Owned = fields[3].Get<uint8>() || index < FREE_SPECS;
                    spec.Locked = fields[4].Get<uint8>();
                    spec.Used = fields[5].Get<uint8>() || (index == itr->second.Active && !dormant);
                    spec.Granted = fields[6].Get<uint32>();
                    spec.Picks = fields[7].Get<uint32>();
                    spec.Capstone = fields[8].Get<uint32>();
                } while (result->NextRow());
            --itr->second.Pending;
        }));
        queries.AddCallback(CharacterDatabase.AsyncQuery(Acore::StringFormat("SELECT `spec`, `kind`, `id`, `rank`, "
            "`locked` FROM `titan_spec_entries` WHERE `guid` = {}", guid.GetCounter()))
            .WithCallback([guid](QueryResult result)
        {
            auto itr = loadouts.find(guid);
            if (itr == loadouts.end())
                return;
            if (result)
                do
                {
                    Field* fields = result->Fetch();
                    uint8 index = fields[0].Get<uint8>();
                    if (index >= MAX_SPECS)
                        continue;
                    auto key = std::make_pair(fields[1].Get<uint8>(), fields[2].Get<uint32>());
                    Entry& entry = itr->second.Specs[index].Entries[key];
                    entry.Rank = fields[3].Get<uint8>();
                    entry.Locked = fields[4].Get<uint8>();
                } while (result->NextRow());
            // The active spec's rows are only its locks (what it holds is the Hero's own).
            auto& active = itr->second.Specs[itr->second.Active].Entries;
            for (auto entry = active.begin(); entry != active.end();)
                entry = entry->second.Locked ? std::next(entry) : active.erase(entry);
            --itr->second.Pending;
        }));
        queries.AddCallback(CharacterDatabase.AsyncQuery(Acore::StringFormat("SELECT `spec`, `button`, `action`, "
            "`type` FROM `titan_spec_actions` WHERE `guid` = {}", guid.GetCounter()))
            .WithCallback([guid](QueryResult result)
        {
            auto itr = loadouts.find(guid);
            if (itr == loadouts.end())
                return;
            if (result)
                do
                {
                    Field* fields = result->Fetch();
                    uint8 index = fields[0].Get<uint8>();
                    // The active spec's bars are the Hero's own.
                    if (index >= MAX_SPECS || index == itr->second.Active)
                        continue;
                    itr->second.Specs[index].Actions[fields[1].Get<uint8>()] = { fields[2].Get<uint32>(),
                        fields[3].Get<uint8>() };
                } while (result->NextRow());
            --itr->second.Pending;
        }));
        queries.AddCallback(CharacterDatabase.AsyncQuery(Acore::StringFormat("SELECT `spec`, `slot`, `golden`, "
            "`kind`, `card_id` FROM `titan_spec_cards` WHERE `guid` = {}", guid.GetCounter()))
            .WithCallback([guid](QueryResult result)
        {
            auto itr = loadouts.find(guid);
            if (itr == loadouts.end())
                return;
            if (result)
                do
                {
                    Field* fields = result->Fetch();
                    uint8 index = fields[0].Get<uint8>(), slot = fields[1].Get<uint8>();
                    uint8 golden = fields[2].Get<uint8>(), kind = fields[3].Get<uint8>();
                    if (index >= MAX_SPECS || slot >= CARD_SLOTS || golden > 1 || kind > ENTRY_TALENT)
                        continue;
                    itr->second.Specs[index].Cards[slot][golden] = { kind, fields[4].Get<uint32>() };
                } while (result->NextRow());
            --itr->second.Pending;
        }));
    }

    // The Hero's action bars, into the spec.
    void KeepActions(Player* player, Spec& spec)
    {
        spec.Actions.clear();
        for (uint8 button = 0; button < MAX_ACTION_BUTTONS; ++button)
            if (ActionButton const* action = player->GetActionButton(button))
                spec.Actions[button] = { action->GetAction(), uint8(action->GetType()) };
    }

    // The spec's action bars, the Hero's (after its spells are learned: a button needs its spell known), and the
    // client told.
    void PutBackActions(Player* player, Spec& spec)
    {
        for (uint8 button = 0; button < MAX_ACTION_BUTTONS; ++button)
        {
            auto itr = spec.Actions.find(button);
            bool placed = itr != spec.Actions.end()
                && player->addActionButton(button, itr->second.first, itr->second.second);
            // Not placed (its spell not known yet): emptied, never left holding the other spec's action.
            if (!placed && player->GetActionButton(button))
                player->removeActionButton(button);
        }
        spec.Actions.clear();
        player->SendActionButtons(1);
    }

    // The spec's spell buttons PutBackActions could not place (their spell not known yet: a Legendary Rune's
    // replacements, Recall Glaive, Trueshot and the like, are taught once the runes apply), placed now.
    void PutBackRuneActions(Player* player, std::map<uint8, std::pair<uint32, uint8>> const& actions)
    {
        bool placed = false;
        for (auto const& [button, action] : actions)
        {
            if (action.second != ACTION_BUTTON_SPELL || !player->HasSpell(action.first))
                continue;
            ActionButton const* now = player->GetActionButton(button);
            if (now && now->GetAction() == action.first && now->GetType() == ACTION_BUTTON_SPELL)
                continue;
            placed = player->addActionButton(button, action.first, action.second) || placed;
        }
        if (placed)
            player->SendActionButtons(1);
    }

    TalentEntry const* HeroTalent(uint32 talentId)
    {
        TalentEntry const* talent = sTalentStore.LookupEntry(talentId);
        if (!talent)
            return nullptr;
        TalentTabEntry const* tab = sTalentTabStore.LookupEntry(talent->TalentTab);
        return tab && !tab->petTalentMask && (tab->ClassMask & Wildcard::HERO_TALENT_CLASSMASK) ? talent : nullptr;
    }

    // What the Hero holds now, into the spec (its locks kept on what is still there), with Wildcard's counts.
    void Keep(Player* player, Spec& spec)
    {
        std::map<std::pair<uint8, uint32>, Entry> entries;
        for (Wildcard::Ability const& ability : Wildcard::Abilities())
            if (ability.Offered && Wildcard::KnownRank(player, ability) >= 0)
            {
                auto key = std::make_pair(uint8(ENTRY_ABILITY), ability.Ranks.front().SpellId);
                auto old = spec.Entries.find(key);
                entries[key].Locked = old != spec.Entries.end() && old->second.Locked;
            }
        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
            if (TalentEntry const* talent = HeroTalent(i))
                if (uint8 rank = Wildcard::TalentRank(player, talent))
                {
                    auto key = std::make_pair(uint8(ENTRY_TALENT), talent->TalentID);
                    auto old = spec.Entries.find(key);
                    Entry& entry = entries[key];
                    entry.Rank = rank;
                    entry.Locked = old != spec.Entries.end() && old->second.Locked;
                }
        spec.Entries = std::move(entries);
        spec.Granted = Wild(player, WILDCARD_GRANTED);
        spec.Picks = Wild(player, WILDCARD_PICKS);
        spec.Capstone = Wild(player, WILDCARD_CAPSTONE);
    }

    // The spec's abilities and talents the Hero's, then what its level is owed since (a spec never used is first
    // made a copy of the one left: Activate).
    void PutBack(Player* player, Spec& spec)
    {
        Wildcard::SetQuiet(true);
        Wildcard::Reset(player);
        // A spec never built: empty, nothing rolled into it, until a prestige in it.
        if (!spec.Used)
        {
            for (uint32 setting : { WILDCARD_GRANTED, WILDCARD_PICKS, WILDCARD_CAPSTONE })
                player->UpdatePlayerSetting(WILDCARD_SOURCE, setting, 0);
            player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_DORMANT, 1);
            player->InitTalentForLevel();
            Wildcard::SetQuiet(false);
            spec.Entries.clear();
            return;
        }
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_DORMANT, 0);
        if (spec.Used)
        {
            for (auto const& [key, entry] : spec.Entries)
            {
                if (key.first == ENTRY_ABILITY)
                {
                    if (Wildcard::Ability const* ability = Wildcard::FindAbility(key.second))
                        Wildcard::LearnQuiet(player, *ability);
                }
                else if (TalentEntry const* talent = HeroTalent(key.second))
                {
                    uint8 rank = std::min<uint8>(entry.Rank, MAX_TALENT_RANK);
                    while (rank && !talent->RankID[rank - 1])
                        --rank;
                    if (rank)
                        Wildcard::LearnTalentRank(player, talent, rank - 1, false);
                }
            }
            player->UpdatePlayerSetting(WILDCARD_SOURCE, WILDCARD_GRANTED, spec.Granted);
            player->UpdatePlayerSetting(WILDCARD_SOURCE, WILDCARD_PICKS, spec.Picks);
            player->UpdatePlayerSetting(WILDCARD_SOURCE, WILDCARD_CAPSTONE, spec.Capstone);
        }
        player->InitTalentForLevel();
        Wildcard::CatchUpNow(player);
        Wildcard::SetQuiet(false);
        player->InitTalentForLevel();
        // Now the Hero's own: only its locks stay here.
        for (auto entry = spec.Entries.begin(); entry != spec.Entries.end();)
            entry = entry->second.Locked ? std::next(entry) : spec.Entries.erase(entry);
        spec.Used = true;
    }

    void Activate(Player* player, uint8 index)
    {
        Loadouts* data = Loaded(player);
        ChatHandler handler(player->GetSession());
        if (!data || index >= MAX_SPECS || index == data->Active)
            return;
        Spec& target = data->Specs[index];
        // Every specialization but the first opens once the Hero has reached the level cap (or prestiged).
        if (index > 0 && !Prestige::ReachedCap(player))
        {
            handler.SendSysMessage("Your other specializations open once you reach level 60 for the first time.");
            return;
        }
        if (!target.Owned)
        {
            handler.PSendSysMessage("Buy {} from Silas Darkmoon first.", target.Name);
            return;
        }
        if (player->IsInCombat() || !player->IsAlive() || player->InBattleground() || player->IsInFlight())
        {
            handler.SendSysMessage("Not now: you must be alive, out of combat and out of battlegrounds.");
            return;
        }
        // A prestige run keeps its specialization to the end (the role can change).
        if (Prestige::IsOnRun(player))
        {
            handler.SendSysMessage("Your specialization is locked for this prestige. Reach the level cap to change "
                "it.");
            return;
        }
        Spec& current = data->Specs[data->Active];
        Keep(player, current);
        KeepActions(player, current);
        SaveEntries(player, data->Active, current);
        SaveSpec(player, data->Active, current);
        SaveActions(player, data->Active, current);
        // A spec never built is empty: no abilities, talents, rune or bars until the Hero prestiges in it.
        bool dormant = !target.Used;
        if (dormant)
        {
            target.Entries.clear();
            target.Actions.clear();
            target.Granted = target.Picks = target.Capstone = 0;
        }
        player->SendActionButtons(2);                     // the client's bars cleared while the spells change
        std::vector<Wildcard::KeptAura> kept = Wildcard::BeginSpecChange(player);
        building[player->GetGUID()] = index;
        PutBack(player, target);
        building.erase(player->GetGUID());
        auto const actions = target.Actions;
        PutBackActions(player, target);
        Wildcard::EndSpecChange(player, kept);            // shared buffs, pet and totems stay; the rest go
        data->Active = index;
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_ACTIVE, index);
        SaveSpec(player, index, target);
        SaveEntries(player, index, target);
        SaveActions(player, index, target);
        handler.PSendSysMessage("|cffff8000Specialization:|r {} is active{}.", target.Name,
            dormant ? ": it is empty until you prestige in it, which builds it from level 1" : "");
        Send(player);
        Classless::SendKnown(player);
        Classless::SendState(player);
        LegendaryRunes::OnSpecChanged(player);
        PutBackRuneActions(player, actions);
    }

    bool IsKnown(Player* player, uint8 kind, uint32 id)
    {
        if (kind == ENTRY_ABILITY)
        {
            Wildcard::Ability const* ability = Wildcard::FindAbility(id);
            return ability && ability->Offered && Wildcard::KnownRank(player, *ability) >= 0;
        }
        TalentEntry const* talent = HeroTalent(id);
        return talent && Wildcard::TalentRank(player, talent);
    }

    void SetEntryLock(Player* player, uint8 kind, uint32 id, bool locked)
    {
        Loadouts* data = Loaded(player);
        if (!data || kind > ENTRY_TALENT || !IsKnown(player, kind, id))
            return;
        Spec& spec = data->Specs[data->Active];
        if (locked)
            spec.Entries[{ kind, id }].Locked = true;
        else
            spec.Entries.erase({ kind, id });
        SaveEntries(player, data->Active, spec);
        Send(player);
    }

    // Before the kit locks (Wildcard::LOCK_LEVEL) an ability is unlearned for free: its pick comes back, to pick
    // another in the Classless window. No Eye of Unlearning: those are for rerolls once the kit is locked.
    void UnlearnFree(Player* player, uint32 id)
    {
        Loadouts* data = Loaded(player);
        ChatHandler handler(player->GetSession());
        Wildcard::Ability const* ability = Wildcard::FindAbility(id);
        if (!data || !ability || !ability->Offered || !IsKnown(player, ENTRY_ABILITY, id))
            return;
        if (Wildcard::IsKitLocked(player))
        {
            handler.SendSysMessage("Your abilities are locked: reroll it with an Eye of Unlearning instead.");
            return;
        }
        Spec& spec = data->Specs[data->Active];
        auto entry = spec.Entries.find({ ENTRY_ABILITY, id });
        if (spec.Locked || (entry != spec.Entries.end() && entry->second.Locked))
        {
            handler.SendSysMessage("Unprotect it first (the shield on it in the Classless window).");
            return;
        }
        if (player->IsInCombat())
        {
            handler.SendSysMessage("Not in combat.");
            return;
        }
        Wildcard::Unlearn(player, *ability);
        // Back to KIT_SIZE with the picks: never more (unlearning twice gave a fifth ability).
        uint32 known = Wildcard::KitAbilities(player);
        Wildcard::SetPicks(player, known < Wildcard::KIT_SIZE ? Wildcard::KIT_SIZE - known : 0);
        handler.SendSysMessage("Unlearned. Pick another ability in the Classless window.");
        Classless::SendKnown(player);
        Classless::SendState(player);
        Send(player);
    }

    // The Eyes of Unlearning ran out: where they come from, in chat and on screen.
    void NoEyes(Player* player)
    {
        char const* text = "You don't have any Eyes of Unlearning. Visit Silas Darkmoon in any of the Main Cities.";
        ChatHandler(player->GetSession()).SendSysMessage(text);
        WorldPacket error(SMSG_NOTIFICATION, strlen(text) + 1);
        error << text;
        player->SendDirectMessage(&error);
    }

    // Too few Eyes for one targeted try (TARGETED_EYE_COST): where they come from, in chat and on screen.
    void FewEyes(Player* player, uint32 eyes)
    {
        std::string text = Acore::StringFormat("A targeted reroll costs {} Eye(s) of Unlearning a try; you have {}. "
            "Visit Silas Darkmoon in any of the Main Cities.", TARGETED_EYE_COST, eyes);
        ChatHandler(player->GetSession()).SendSysMessage(text);
        WorldPacket error(SMSG_NOTIFICATION, text.size() + 1);
        error << text;
        player->SendDirectMessage(&error);
    }

    // Whether an ability or talent of the Hero's may be rerolled now (it says why not): the specializations loaded,
    // the entry the Hero's, neither it nor the specialization locked, out of combat.
    bool MayReroll(Player* player, uint8 kind, uint32 id)
    {
        Loadouts* data = Loaded(player);
        ChatHandler handler(player->GetSession());
        if (!data)
        {
            handler.SendSysMessage("Your specializations are still loading. Try again in a moment.");
            return false;
        }
        if (kind > ENTRY_TALENT || !IsKnown(player, kind, id))
            return false;
        Spec& spec = data->Specs[data->Active];
        auto entry = spec.Entries.find({ kind, id });
        if (spec.Locked || (entry != spec.Entries.end() && entry->second.Locked))
        {
            handler.SendSysMessage("Unprotect it first (the shield on it in the Classless window).");
            return false;
        }
        if (player->IsInCombat())
        {
            handler.SendSysMessage("Not in combat.");
            return false;
        }
        return true;
    }

    // One ability rerolled for an Eye: another learned in its place (a capstone for another capstone; forced: that
    // one, a targeted reroll's bad-luck protection). Nothing to roll into: nothing changes, no Eye is spent, and it
    // gives nullptr.
    Wildcard::Ability const* RerollAbility(Player* player, Wildcard::Ability const* old,
        Wildcard::Ability const* forced = nullptr)
    {
        // The new one first: the old one, still known, cannot come again; nor can its name for 25 rerolls.
        std::string gone = Wildcard::Blacklist(player, old->Ranks.front().SpellId);
        // A slotted Skill Card not come yet (more slotted than levelling gave) comes before any random one.
        // Nothing needing the old one comes in its place (Wildcard::SetRerolling).
        Wildcard::SetRerolling(old);
        Wildcard::Ability const* rolled = nullptr;
        if (forced)
        {
            Wildcard::LearnQuiet(player, *forced);
            if (Wildcard::KnownRank(player, *forced) >= 0)
                rolled = forced;
        }
        else if (old->Capstone)
            rolled = Wildcard::GrantNewCapstone(player);
        else if (!(rolled = Wildcard::GrantSlotted(player)))
            rolled = Wildcard::GrantRandom(player, "rerolled into");
        Wildcard::SetRerolling(nullptr);
        if (!rolled)
        {
            Wildcard::Unblacklist(player, gone);
            return nullptr;
        }
        Wildcard::Unlearn(player, *old);
        // The new one survives the old one going (they can share a spell: unlearning one took the other).
        Wildcard::Relearn(player, *rolled);
        Wildcard::CountReroll(player);
        Cards::SpendEye(player, false);
        return rolled;
    }

    // A talent's top rank (index into RankID).
    uint8 TopTalentRank(TalentEntry const* talent)
    {
        uint8 top = 0;
        for (uint8 rank = 0; rank < MAX_TALENT_RANK; ++rank)
            if (talent->RankID[rank])
                top = rank;
        return top;
    }

    // One talent rerolled for an Eye: its ranks for another talent's (a roll gives a talent at its top rank; forced:
    // that one, a targeted reroll's bad-luck protection). Nothing else to roll into: the talent comes back, no Eye is
    // spent, and it gives false. reveal: the Classless window spins for the new one.
    bool RerollTalent(Player* player, uint32 id, bool reveal = true, TalentEntry const* forced = nullptr)
    {
        TalentEntry const* talent = HeroTalent(id);
        uint8 rank = Wildcard::RemoveTalent(player, talent);
        if (!rank)
            return false;
        // Every talent of its name (Toughness of any tree) stays out for 25 rerolls.
        std::string gone = Wildcard::Blacklist(player, talent->RankID[0]);
        // A slotted Talent Card not come yet comes before any random one.
        bool granted = forced ? Wildcard::LearnTalentRank(player, forced, TopTalentRank(forced), reveal)
            : Wildcard::GrantSlottedTalent(player, reveal) || Wildcard::GrantTalentExcept(player, id, reveal);
        if (!granted)
        {
            Wildcard::Unblacklist(player, gone);
            Wildcard::SetQuiet(true);
            Wildcard::LearnTalentRank(player, talent, rank - 1, false);
            Wildcard::SetQuiet(false);
            return false;
        }
        player->InitTalentForLevel();
        Wildcard::CountReroll(player);
        Cards::SpendEye(player, true);
        return true;
    }

    void Reroll(Player* player, uint8 kind, uint32 id)
    {
        if (!MayReroll(player, kind, id))
            return;
        if (!Cards::Eyes(player))
        {
            NoEyes(player);
            return;
        }
        ChatHandler handler(player->GetSession());
        if (kind == ENTRY_ABILITY)
        {
            Wildcard::Ability const* rolled = RerollAbility(player, Wildcard::FindAbility(id));
            if (!rolled)
                handler.SendSysMessage("There is nothing else to reroll it into.");
            else
                Classless::Reveal(player, *rolled, player->GetLevel());
        }
        else if (!RerollTalent(player, id))
            handler.SendSysMessage("There is nothing else to reroll it into.");
        Classless::SendKnown(player);
        Send(player);
    }

    // Several abilities (or talents) rerolled at once, an Eye each: all of them may be rerolled and the Eyes cover
    // them all, or none is. Each new one is revealed in turn.
    void MultiReroll(Player* player, uint8 kind, std::vector<uint32> ids)
    {
        std::sort(ids.begin(), ids.end());
        ids.erase(std::unique(ids.begin(), ids.end()), ids.end());
        if (ids.empty() || ids.size() > MAX_MULTI_REROLL || kind > ENTRY_TALENT)
            return;
        for (uint32 id : ids)
            if (!MayReroll(player, kind, id))
                return;
        ChatHandler handler(player->GetSession());
        uint32 eyes = Cards::Eyes(player);
        if (!eyes)
        {
            NoEyes(player);
            return;
        }
        if (eyes < ids.size())
        {
            handler.PSendSysMessage("Rerolling {} needs {} Eyes of Unlearning; you have {}.",
                kind == ENTRY_ABILITY ? "these abilities" : "these talents", ids.size(), eyes);
            return;
        }
        uint32 done = 0;
        for (uint32 id : ids)
        {
            // An earlier reroll can take one away (two abilities sharing a spell).
            if (!IsKnown(player, kind, id))
                continue;
            if (kind == ENTRY_TALENT)
            {
                done += RerollTalent(player, id) ? 1 : 0;
                continue;
            }
            if (Wildcard::Ability const* rolled = RerollAbility(player, Wildcard::FindAbility(id)))
            {
                Classless::Reveal(player, *rolled, player->GetLevel());
                ++done;
            }
        }
        if (done)
            handler.PSendSysMessage("|cffff8000Wildcard:|r rerolled {} {} for {} {}.", done,
                kind == ENTRY_ABILITY ? (done == 1 ? "ability" : "abilities") : (done == 1 ? "talent" : "talents"),
                done, done == 1 ? "Eye of Unlearning" : "Eyes of Unlearning");
        else
            handler.SendSysMessage("There is nothing else to reroll them into.");
        Classless::SendKnown(player);
        Send(player);
    }

    // A chat link to an ability (its first rank).
    std::string AbilityLink(Wildcard::Ability const* ability)
    {
        uint32 spellId = ability->Ranks.front().SpellId;
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        return Acore::StringFormat("|cff71d5ff|Hspell:{}|h[{}]|h|r", spellId, info ? info->SpellName[0] : "?");
    }

    // A targeted reroll: one ability rerolled again and again, TARGETED_EYE_COST Eyes a try, until the one the Hero
    // is after comes, or maxEyes are spent (or the Eyes run out). Only the last roll is revealed and announced. Any
    // ability the level allows (capstones left out): one a reroll can't give now at Wildcard::HuntOutsideChance a try.
    void TargetedReroll(Player* player, uint32 id, uint32 targetId, uint32 maxEyes)
    {
        if (!MayReroll(player, ENTRY_ABILITY, id))
            return;
        ChatHandler handler(player->GetSession());
        Wildcard::Ability const* old = Wildcard::FindAbility(id);
        Wildcard::Ability const* target = Wildcard::FindAbility(targetId);
        if (!target || !target->Offered || target == old)
            return;
        std::string const targetName = AbilityLink(target);
        if (old->Capstone || target->Capstone)
        {
            handler.SendSysMessage("Capstones can't be targeted: reroll them one at a time.");
            return;
        }
        if (Wildcard::KnownRank(player, *target) >= 0)
        {
            handler.PSendSysMessage("You already have {}.", targetName);
            return;
        }
        uint32 const eyes = Cards::Eyes(player);
        if (eyes < TARGETED_EYE_COST)
        {
            FewEyes(player, eyes);
            return;
        }
        // The odds as this reroll sees them: nothing needing the ability rerolled away.
        Wildcard::OddsSummary summary;
        Wildcard::SetRerolling(old);
        std::vector<Wildcard::AbilityOdds> odds = Wildcard::NextAbilityOdds(player, summary);
        Wildcard::SetRerolling(nullptr);
        // Any ability the level allows: one a roll can't give now (what it needs is missing) at a lower chance.
        if (target->Ranks.front().Level > player->GetLevel())
        {
            handler.PSendSysMessage("{} comes at level {}.", targetName, target->Ranks.front().Level);
            return;
        }
        if (!Wildcard::FitsPlayer(player, *target))
            return;
        // A Hero keeps one kind of pet: a beast tamer can't summon demons too.
        if (Wildcard::PetConflict(player, *target))
        {
            handler.PSendSysMessage("{} summons another kind of pet than the one you have.", targetName);
            return;
        }
        bool possible = std::any_of(odds.begin(), odds.end(), [target](Wildcard::AbilityOdds const& entry)
        {
            return entry.Entry == target && entry.Chance > 0.0f;
        });
        float const outside = possible ? 0.0f : Wildcard::HuntOutsideChance(std::size_t(std::count_if(odds.begin(),
            odds.end(), [](Wildcard::AbilityOdds const& entry) { return entry.Chance > 0.0f; })));

        uint32 const budget = std::min({ maxEyes, eyes, MAX_TARGETED_EYES }) / TARGETED_EYE_COST;     // tries
        uint32 spent = 0;
        uint32 const targetSpell = target->Ranks.front().SpellId;
        uint32 hunted = Wildcard::HuntSpent(player, false, targetSpell);
        Wildcard::Ability const* current = old;
        Wildcard::SetQuiet(true);
        while (spent < budget && current != target)
        {
            bool force = frand(0.0f, 1.0f) < Wildcard::HuntForce(hunted + 1) || frand(0.0f, 1.0f) < outside;
            Wildcard::Ability const* rolled = RerollAbility(player, current, force ? target : nullptr);
            if (!rolled)
                break;
            Cards::TakeEyes(player, TARGETED_EYE_COST - 1);     // the roll spent one
            ++spent;
            ++hunted;
            current = rolled;
        }
        Wildcard::SetQuiet(false);
        Wildcard::SetHuntSpent(player, false, targetSpell, current == target ? 0 : hunted);
        if (!spent)
            handler.SendSysMessage("There is nothing else to reroll it into.");
        else
        {
            std::string const got = AbilityLink(current);
            if (current == target)
                handler.PSendSysMessage("|cffff8000Wildcard:|r targeted reroll found {} after {} {} ({} Eyes of "
                    "Unlearning).", got, spent, spent == 1 ? "try" : "tries", spent * TARGETED_EYE_COST);
            else
                handler.PSendSysMessage("|cffff8000Wildcard:|r targeted reroll: no {} after {} {} ({} Eyes of "
                    "Unlearning). You now have {}. {} of {} tries toward it: it is sure to come by the last.",
                    targetName, spent, spent == 1 ? "try" : "tries", spent * TARGETED_EYE_COST, got, hunted,
                    Wildcard::HUNT_GUARANTEE);
            Classless::Reveal(player, *current, player->GetLevel());
        }
        Classless::SendKnown(player);
        Send(player);
    }

    // The Hero talents the player holds (any rank), by talent id.
    std::set<uint32> HeldTalents(Player* player)
    {
        std::set<uint32> held;
        for (TalentEntry const* talent : sTalentStore)
            if (talent && HeroTalent(talent->TalentID) && Wildcard::TalentRank(player, talent))
                held.insert(talent->TalentID);
        return held;
    }

    // A chat link to a talent (its first rank's spell).
    std::string TalentLink(TalentEntry const* talent)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(talent->RankID[0]);
        return Acore::StringFormat("|cff71d5ff|Hspell:{}|h[{}]|h|r", talent->RankID[0],
            info ? info->SpellName[0] : "?");
    }

    // A targeted talent reroll: one talent rerolled again and again, TARGETED_EYE_COST Eyes a try, until the talent
    // the Hero is after (targetSpell: its first rank) comes, or maxEyes are spent (or the Eyes run out). Only the last
    // roll is revealed and announced. Any talent: one a talent roll can't give now at Wildcard::HuntOutsideChance a
    // try.
    void TargetedTalentReroll(Player* player, uint32 id, uint32 targetSpell, uint32 maxEyes)
    {
        if (!MayReroll(player, ENTRY_TALENT, id))
            return;
        ChatHandler handler(player->GetSession());
        TalentEntry const* target = nullptr;
        for (TalentEntry const* talent : sTalentStore)
            if (talent && talent->RankID[0] == targetSpell && HeroTalent(talent->TalentID))
                target = talent;
        if (!target || target->TalentID == id || Wildcard::TalentAbility(target->TalentID))
            return;
        std::string const targetName = TalentLink(target);
        if (Wildcard::TalentRank(player, target))
        {
            handler.PSendSysMessage("You already have {}.", targetName);
            return;
        }
        uint32 const eyes = Cards::Eyes(player);
        if (eyes < TARGETED_EYE_COST)
        {
            FewEyes(player, eyes);
            return;
        }
        Wildcard::TalentOddsSummary summary;
        std::vector<Wildcard::TalentOdds> odds = Wildcard::NextTalentOdds(player, summary);
        // Any talent: one a roll can't give now (what it needs is missing) at a lower chance.
        bool possible = std::any_of(odds.begin(), odds.end(), [target](Wildcard::TalentOdds const& entry)
        {
            return entry.Entry == target && entry.Chance > 0.0f;
        });
        float const outside = possible ? 0.0f : Wildcard::HuntOutsideChance(std::size_t(std::count_if(odds.begin(),
            odds.end(), [](Wildcard::TalentOdds const& entry) { return entry.Chance > 0.0f; })));

        uint32 const budget = std::min({ maxEyes, eyes, MAX_TARGETED_EYES }) / TARGETED_EYE_COST;     // tries
        uint32 spent = 0, current = id;
        uint32 hunted = Wildcard::HuntSpent(player, true, targetSpell);
        Wildcard::SetQuiet(true);
        while (spent < budget && current != target->TalentID)
        {
            std::set<uint32> before = HeldTalents(player);
            bool force = frand(0.0f, 1.0f) < Wildcard::HuntForce(hunted + 1) || frand(0.0f, 1.0f) < outside;
            if (!RerollTalent(player, current, false, force ? target : nullptr))
                break;
            Cards::TakeEyes(player, TARGETED_EYE_COST - 1);     // the roll spent one
            ++spent;
            ++hunted;
            uint32 rolled = 0;
            for (uint32 held : HeldTalents(player))
                if (!before.count(held))
                    rolled = held;
            if (!rolled)                // the new talent is not one to reroll again (nothing new held)
                break;
            current = rolled;
        }
        Wildcard::SetQuiet(false);
        Wildcard::SetHuntSpent(player, true, targetSpell, current == target->TalentID ? 0 : hunted);
        TalentEntry const* got = sTalentStore.LookupEntry(current);
        if (!spent)
            handler.SendSysMessage("There is nothing else to reroll it into.");
        else if (got)
        {
            if (current == target->TalentID)
                handler.PSendSysMessage("|cffff8000Wildcard:|r targeted reroll found {} after {} {} ({} Eyes of "
                    "Unlearning).", targetName, spent, spent == 1 ? "try" : "tries", spent * TARGETED_EYE_COST);
            else
                handler.PSendSysMessage("|cffff8000Wildcard:|r targeted reroll: no {} after {} {} ({} Eyes of "
                    "Unlearning). You now have {}. {} of {} tries toward it: it is sure to come by the last.",
                    targetName, spent, spent == 1 ? "try" : "tries", spent * TARGETED_EYE_COST, TalentLink(got),
                    hunted, Wildcard::HUNT_GUARANTEE);
            if (uint8 rank = Wildcard::TalentRank(player, got))
                Classless::RevealTalent(player, got->TalentID, got->RankID[rank - 1], rank, player->GetLevel());
        }
        Classless::SendKnown(player);
        Send(player);
    }

    // A card into a specialization's slot (id 0: the place emptied). It must be the account's (its Golden copy for
    // the Golden place); already elsewhere in that specialization, it moves here.
    void SlotCardIn(Player* player, uint8 index, uint8 slot, uint8 golden, uint8 kind, uint32 id)
    {
        Loadouts* data = Loaded(player);
        ChatHandler handler(player->GetSession());
        if (!data || index >= MAX_SPECS || slot >= CARD_SLOTS || golden > 1 || kind > ENTRY_TALENT)
            return;
        Spec& spec = data->Specs[index];
        if (!spec.Owned)
        {
            handler.PSendSysMessage("Buy {} from Silas Darkmoon first.", spec.Name);
            return;
        }
        if (CardsLocked(player, *data, index))
        {
            handler.PSendSysMessage("{}'s cards are locked: they lock at level {}. Prestige to change them.", spec.Name,
                Wildcard::LOCK_LEVEL);
            Send(player);
            return;
        }
        if (id)
        {
            if (!Cards::IsLoaded(player))
            {
                handler.SendSysMessage("Your card collection is still loading. Try again.");
                return;
            }
            if (!Cards::Owns(player, kind, id, golden == 1))
            {
                handler.SendSysMessage(golden ? "You don't have that Golden Card." : "You don't have that card.");
                return;
            }
            for (auto& places : spec.Cards)
                for (SlotCard& place : places)
                    if (place.Id == id && place.Kind == kind)
                        place = SlotCard();
        }
        spec.Cards[slot][golden] = { kind, id };
        SaveCards(player, index, spec);
        Send(player);
    }

    void Buy(Player* player, uint8 index)
    {
        Loadouts* data = Loaded(player);
        if (!data || index >= MAX_SPECS || data->Specs[index].Owned || !Cards::BesideSilas(player))
            return;
        uint32 price = PRICES[index];
        Emberspark::Spend(player, price, "specialization", [index, price](Player* online, bool paid)
        {
            Loadouts* owner = Loaded(online);
            if (!owner)
                return;
            ChatHandler handler(online->GetSession());
            if (!paid)
                handler.PSendSysMessage("You need {} Emberspark for that.", Emberspark::Format(price));
            else
            {
                owner->Specs[index].Owned = true;
                SaveSpec(online, index, owner->Specs[index]);
                handler.PSendSysMessage("|cffff8000Specialization:|r {} is yours. Activate it in the Classless "
                    "window.", owner->Specs[index].Name);
            }
            Send(online);
        });
    }
}

namespace Specs
{
    // Locks in the specialization a prestige is for (the active one): the others' keep their builds, locks and all.
    bool HasLocks(Player* player)
    {
        Loadouts* data = Loaded(player);
        if (!data)
            return true;
        // The spec alone: its locked abilities and talents are cleared with the rest of it by the prestige.
        return data->Specs[ActiveSpec(player)].Locked;
    }

    bool IsDormant(Player* player)
    {
        return player->GetPlayerSetting(SETTING_SOURCE, SETTING_DORMANT).value != 0;
    }

    std::vector<std::pair<uint8, uint32>> SlottedCards(Player* player)
    {
        std::vector<std::pair<uint8, uint32>> cards;
        Loadouts* data = Loaded(player);
        if (!data)
            return cards;
        auto itr = building.find(player->GetGUID());
        Spec const& spec = data->Specs[itr != building.end() ? itr->second : data->Active];
        for (auto const& places : spec.Cards)
            for (SlotCard const& card : places)
                if (card.Id)
                    cards.emplace_back(card.Kind, card.Id);
        return cards;
    }

    void ConsumeCard(Player* player, uint8 kind, uint32 id)
    {
        Loadouts* data = Loaded(player);
        if (!data || !id)
            return;
        auto itr = building.find(player->GetGUID());
        uint8 index = itr != building.end() ? itr->second : data->Active;
        Spec& spec = data->Specs[index];
        bool emptied = false;
        for (auto& places : spec.Cards)
            for (SlotCard& place : places)
                if (place.Id == id && place.Kind == kind)
                {
                    place = SlotCard();
                    emptied = true;
                }
        if (!emptied)
            return;
        SaveCards(player, index, spec);
        Send(player);
    }

    std::vector<std::pair<uint8, uint32>> CardPlaces(Player* player)
    {
        std::vector<std::pair<uint8, uint32>> places;
        if (Loadouts* data = Loaded(player))
            for (auto const& slot : data->Specs[data->Active].Cards)
                places.emplace_back(slot[0].Kind, slot[0].Id);
        return places;
    }

    bool CanSlotCards(Player* player)
    {
        Loadouts* data = Loaded(player);
        return data && !CardsLocked(player, *data, data->Active);
    }

    void PutCard(Player* player, uint8 slot, uint8 kind, uint32 id)
    {
        if (Loadouts* data = Loaded(player))
            SlotCardIn(player, data->Active, slot, 0, kind, id);
    }

    uint8 ActiveSpec(Player* player)
    {
        return uint8(std::min<uint32>(player->GetPlayerSetting(SETTING_SOURCE, SETTING_ACTIVE).value, MAX_SPECS - 1));
    }

    void OnPrestige(Player* player)
    {
        Loadouts* data = Loaded(player);
        if (!data)
            return;
        // The active spec starts over (built from level 1 by the new Hero's rolls, a dormant one included); the
        // others keep their builds.
        uint8 active = data->Active;
        CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `titan_spec_entries` WHERE `guid` = {} AND "
            "`spec` = {}", player->GetGUID().GetCounter(), active));
        CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `titan_spec_actions` WHERE `guid` = {} AND "
            "`spec` = {}", player->GetGUID().GetCounter(), active));
        Spec& spec = data->Specs[active];
        spec.Entries.clear();
        spec.Actions.clear();
        spec.Used = true;
        spec.Granted = spec.Picks = spec.Capstone = 0;
        SaveSpec(player, active, spec);
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_DORMANT, 0);
    }
}

class titan_specs : public PlayerScript
{
public:
    titan_specs() : PlayerScript("titan_specs", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LOGOUT,
        PLAYERHOOK_ON_DELETE,
        PLAYERHOOK_ON_LEVEL_CHANGED,
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT
    }) { }

    void OnPlayerLogin(Player* player) override
    {
        if (Wildcard::IsHero(player))
            Load(player);
    }

    void OnPlayerLogout(Player* player) override
    {
        loadouts.erase(player->GetGUID());
        building.erase(player->GetGUID());
    }

    // The cards lock at LOCK_LEVEL (and open again when a prestige takes the Hero back below it): the windows told.
    void OnPlayerLevelChanged(Player* player, uint8 oldLevel) override
    {
        if ((oldLevel < Wildcard::LOCK_LEVEL) != (player->GetLevel() < Wildcard::LOCK_LEVEL) && Loaded(player))
            Send(player);
    }

    void OnPlayerDelete(ObjectGuid guid, uint32 /*accountId*/) override
    {
        CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `titan_specs` WHERE `guid` = {}",
            guid.GetCounter()));
        CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `titan_spec_entries` WHERE `guid` = {}",
            guid.GetCounter()));
        CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `titan_spec_actions` WHERE `guid` = {}",
            guid.GetCounter()));
        CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `titan_spec_cards` WHERE `guid` = {}",
            guid.GetCounter()));
    }

    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;

        std::string_view request = std::string_view(msg).substr(prefix.size());
        std::vector<std::string_view> parts = Acore::Tokenize(request, ',', true);
        auto number = [&parts](std::size_t index) -> uint32
        {
            Optional<uint32> value = index < parts.size() ? Acore::StringTo<uint32>(parts[index]) : Optional<uint32>();
            return value ? *value : UINT32_MAX;
        };
        Loadouts* data = Loaded(player);
        if (parts.empty() || !data)
            return false;
        std::string_view command = parts[0];
        uint32 spec = number(1);
        if (command == "LIST")
            Send(player);
        else if (command == "ACTIVATE")
            Activate(player, uint8(std::min<uint32>(spec, MAX_SPECS)));
        else if (command == "BUY" && spec < MAX_SPECS)
            Buy(player, uint8(spec));
        else if (command == "LOCK" && spec < MAX_SPECS && data->Specs[spec].Owned)
        {
            data->Specs[spec].Locked = number(2) == 1;
            SaveSpec(player, uint8(spec), data->Specs[spec]);
            Send(player);
        }
        else if ((command == "NAME" || command == "ICON") && spec < MAX_SPECS && parts.size() >= 3)
        {
            // A name may hold commas: the rest of the line.
            std::size_t at = request.find(',', request.find(',') + 1);
            std::string value = Clean(request.substr(at + 1), command == "ICON");
            if (command == "NAME")
                data->Specs[spec].Name = value.empty() ? DefaultName(uint8(spec)) : value;
            else
                data->Specs[spec].Icon = value;
            SaveSpec(player, uint8(spec), data->Specs[spec]);
            Send(player);
        }
        else if (command == "LOCKENTRY" && parts.size() == 4)
            SetEntryLock(player, uint8(std::min<uint32>(spec, 2)), number(2), number(3) == 1);
        else if (command == "REROLL" && parts.size() == 3)
            Reroll(player, uint8(std::min<uint32>(spec, 2)), number(2));
        else if (command == "MREROLL" && parts.size() == 3)
        {
            std::vector<uint32> ids;
            for (std::string_view part : Acore::Tokenize(parts[2], '.', false))
                if (Optional<uint32> id = Acore::StringTo<uint32>(part))
                    ids.push_back(*id);
            MultiReroll(player, uint8(std::min<uint32>(spec, 2)), std::move(ids));
        }
        else if (command == "TREROLL" && parts.size() == 4)
            TargetedReroll(player, spec, number(2), number(3));
        else if (command == "TREROLL" && parts.size() == 5 && number(4) == ENTRY_TALENT)
            TargetedTalentReroll(player, spec, number(2), number(3));
        else if (command == "TREROLL" && parts.size() == 5 && number(4) == ENTRY_ABILITY)
            TargetedReroll(player, spec, number(2), number(3));
        else if (command == "UNLEARN" && parts.size() == 2)
            UnlearnFree(player, spec);
        else if (command == "SLOT" && parts.size() == 6 && number(5) != UINT32_MAX)
            SlotCardIn(player, uint8(std::min<uint32>(spec, MAX_SPECS)), uint8(std::min<uint32>(number(2), 255)),
                uint8(std::min<uint32>(number(3), 2)), uint8(std::min<uint32>(number(4), 2)), number(5));
        return false;
    }
};

void AddSC_specs()
{
    new titan_specs();
}
