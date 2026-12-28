/*
 * This file is part of the AzerothCore Project. See AUTHORS file for Copyright information
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by the
 * Free Software Foundation; either version 2 of the License, or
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

#include "ScriptMgr.h"

// The Transmogrifier's window (client-patch/AddOns/Emberforge_Transmog): mod-transmog driven from the add-on instead
// of its gossip menus. Built only with mod-transmog in (its header is on the modules' include path).
#if __has_include("Transmogrification.h")

#include "AllCommandScript.h"
#include "AllCreatureScript.h"
#include "Chat.h"
#include "Creature.h"
#include "DataMap.h"
#include "DatabaseEnv.h"
#include "Item.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "PlayerScript.h"
#include "StringConvert.h"
#include "StringFormat.h"
#include "Tokenize.h"
#include "Transmogrification.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <algorithm>
#include <array>
#include <cctype>
#include <map>
#include <string>
#include <vector>

// Addon whispers with prefix EFTM (like src/collections.cpp's EFCO; the collected appearances themselves come from
// Collections' HELLO / A,... / E).
//
// From the window:
//   HI                         the add-on is installed (at login): the Transmogrifier opens the window from now on
//   GET                        the state: what each slot wears and the outfits
//   APPLY,<slot>:<entry>;...   every pending change at once (entry 0: the item's own look, 1: hidden, else the item
//                              whose look to wear); checked whole before anything changes
//   OSAVE,<id>,<slot>:<entry>;...,<name>   save an outfit (id 255: a new one)
//   ORENAME,<id>,<name>   ODEL,<id>   CLOSE
// To it:
//   CFG,<outfits>,<hide allowed>,<hide free>   (answers HI)
//   OPEN,npc | OPEN,portable   (open: with the Transmogrifier's gossip, which the add-on swallows, or anywhere)
//   S,<slot>,<item>,<fake>,<price>,<display>,<class>,<subclass>,<inventory type>   one per slot (item 0: empty)
//   O,<id>,<slot>:<entry>;...,<name>   one per outfit, then END
//   R,OK,<spent>   R,SAVED,<id>   R,ERR,<text>
//
// Slots are the server's equipment slots (0 head ... 18 tabard). Players without the add-on get mod-transmog's gossip.
namespace TransmogWindow
{
    constexpr char const* PREFIX = "EFTM";
    constexpr size_t PART = 230;                    // an addon whisper carries 255 characters with the prefix
    constexpr uint8 NEW_OUTFIT = 255;
    constexpr float REACH = 15.0f;                  // how far from the Transmogrifier a change is still taken
    constexpr size_t OUTFIT_NAME_MAX = 48;                 // bytes (the window allows 24 characters)

    constexpr std::array<uint8, 14> SLOTS =
    {
        EQUIPMENT_SLOT_HEAD, EQUIPMENT_SLOT_SHOULDERS, EQUIPMENT_SLOT_BODY, EQUIPMENT_SLOT_CHEST,
        EQUIPMENT_SLOT_WAIST, EQUIPMENT_SLOT_LEGS, EQUIPMENT_SLOT_FEET, EQUIPMENT_SLOT_WRISTS, EQUIPMENT_SLOT_HANDS,
        EQUIPMENT_SLOT_BACK, EQUIPMENT_SLOT_MAINHAND, EQUIPMENT_SLOT_OFFHAND, EQUIPMENT_SLOT_RANGED,
        EQUIPMENT_SLOT_TABARD
    };

    // Per player, on the Player itself (no shared map between map threads).
    struct State : DataMap::Base
    {
        bool addon = false;                         // said HI
        bool portable = false;                      // opened with .transmog portable
        ObjectGuid npc;                             // the Transmogrifier the window was opened at
    };

    State* Of(Player* player)
    {
        return player->CustomData.GetDefault<State>("titan_transmog_window");
    }

    void Send(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    void Error(Player* player, std::string const& text)
    {
        Send(player, "R,ERR," + text.substr(0, PART - 6));
    }

    bool IsSlot(uint32 slot)
    {
        return std::find(SLOTS.begin(), SLOTS.end(), slot) != SLOTS.end();
    }

    std::string SlotName(Player* player, uint8 slot)
    {
        char const* name = sTransmogrification->GetSlotName(slot, player->GetSession());
        return name ? name : "slot";
    }

    // mod-transmog's price for changing the look of an item (the gossip's GetTransmogPrice), Ethereal Connection off.
    uint32 Price(Player* player, ItemTemplate const* target)
    {
        auto* t = sTransmogrification;
        int64 price = int64(t->GetSpecialPrice(target) * t->GetScaledCostModifier() * t->GetPriceFactor(player));
        price += t->GetCopperCost();
        return uint32(std::max<int64>(0, price));
    }

    bool Collected(Player* player, uint32 entry)
    {
        auto* t = sTransmogrification;
        if (!t->GetUseCollectionSystem())
            return player->HasItemCount(entry, 1, false);
        auto const found = t->collectionCache.find(player->GetSession()->GetAccountId());
        return found != t->collectionCache.end() && found->second.contains(entry);
    }

    // "<slot>:<entry>;..." -> slot -> entry (false: malformed or a slot twice).
    bool ParseLook(std::string_view text, std::map<uint8, uint32>& look)
    {
        for (std::string_view part : Acore::Tokenize(text, ';', false))
        {
            size_t const colon = part.find(':');
            if (colon == std::string_view::npos)
                return false;
            Optional<uint32> slot = Acore::StringTo<uint32>(part.substr(0, colon));
            Optional<uint32> entry = Acore::StringTo<uint32>(part.substr(colon + 1));
            if (!slot || !entry || !IsSlot(*slot) || look.count(uint8(*slot)))
                return false;
            look[uint8(*slot)] = *entry;
        }
        return true;
    }

    std::string LookText(Transmogrification::slotMap const& look)
    {
        std::string text;
        for (auto const& [slot, entry] : look)
            text += Acore::StringFormat("{}{}:{}", text.empty() ? "" : ";", slot, entry);
        return text;
    }

    void SendOutfits(Player* player)
    {
        auto* t = sTransmogrification;
        ObjectGuid const guid = player->GetGUID();
        if (t->GetEnableSets())
            for (auto const& [id, name] : t->presetByName[guid])
                Send(player, Acore::StringFormat("O,{},{},{}", id, LookText(t->presetById[guid][id]), name));
        Send(player, "END");
    }

    void SendState(Player* player)
    {
        auto* t = sTransmogrification;
        for (uint8 slot : SLOTS)
        {
            Item* item = player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot);
            if (!item)
            {
                Send(player, Acore::StringFormat("S,{},0,0,0,0,0,0,0", slot));
                continue;
            }
            ItemTemplate const* proto = item->GetTemplate();
            Send(player, Acore::StringFormat("S,{},{},{},{},{},{},{},{}", slot, item->GetEntry(),
                t->GetFakeEntry(item->GetGUID()), Price(player, proto), proto->DisplayInfoID, proto->Class,
                proto->SubClass, proto->InventoryType));
        }
        SendOutfits(player);
    }

    bool AtTransmogrifier(Player* player)
    {
        State* state = Of(player);
        if (state->portable)
            return true;
        if (state->npc.IsEmpty())
            return false;
        Creature* npc = player->GetMap()->GetCreature(state->npc);
        return npc && npc->IsAlive() && player->IsWithinDistInMap(npc, REACH);
    }

    struct Change
    {
        uint8 slot;
        Item* item;
        uint32 entry;                               // 0: the item's own look, HIDDEN_ITEM_ID, or the look's item
        uint32 cost;
        bool token;                                 // costs RequireToken's tokens (a new look, as in Transmogrify)
    };

    // Every change checked first; nothing changes unless all of them can be made and paid for.
    void Apply(Player* player, std::string_view list)
    {
        auto* t = sTransmogrification;
        if (!AtTransmogrifier(player))
            return Error(player, "You are too far away from the Transmogrifier.");
        if (player->IsInCombat())
            return Error(player, "You can't transmogrify in combat.");
        std::map<uint8, uint32> wanted;
        if (!ParseLook(list, wanted))
            return Error(player, "That request made no sense.");

        std::vector<Change> changes;
        for (auto const& [slot, asked] : wanted)
        {
            uint32 entry = asked;
            Item* item = player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot);
            if (!item)
                return Error(player, Acore::StringFormat("You wear nothing in your {} slot.", SlotName(player, slot)));
            ItemTemplate const* target = item->GetTemplate();
            uint32 const current = t->GetFakeEntry(item->GetGUID());
            Change change{ slot, item, entry, 0, false };
            if (entry == HIDDEN_ITEM_ID)
            {
                if (!t->GetAllowHiddenTransmog())
                    return Error(player, "Hiding a slot is turned off.");
                change.cost = t->GetHiddenTransmogIsFree() ? 0 : Price(player, target);
            }
            else if (entry)
            {
                ItemTemplate const* source = sObjectMgr->GetItemTemplate(entry);
                if (!source)
                    return Error(player, "That appearance doesn't exist.");
                if (source->DisplayInfoID == target->DisplayInfoID)
                    change.entry = entry = 0;                   // its own look: no transmog
                else
                {
                    if (!Collected(player, entry))
                        return Error(player, Acore::StringFormat("You haven't collected {}.", source->Name1));
                    if (!t->CanTransmogrifyItemWithItem(player, target, source, slot))
                        return Error(player, Acore::StringFormat("{} can't take the look of {}.", target->Name1,
                            source->Name1));
                    change.cost = Price(player, target);
                    change.token = t->GetRequireToken();
                }
            }
            if (entry == current)
                continue;                                       // already so
            changes.push_back(change);
        }

        uint32 money = 0;
        uint32 tokens = 0;
        for (Change const& change : changes)
        {
            money += change.cost;
            tokens += change.token ? t->GetTokenAmount() : 0;
        }
        if (!player->HasEnoughMoney(money))
            return Error(player, "You don't have enough money.");
        if (tokens && !player->HasItemCount(t->GetTokenEntry(), tokens))
            return Error(player, Acore::StringFormat("You need {} x {}.", tokens,
                sObjectMgr->GetItemTemplate(t->GetTokenEntry())->Name1));

        if (money)
            player->ModifyMoney(-int32(money));
        if (tokens)
            player->DestroyItemCount(t->GetTokenEntry(), tokens, true);
        for (Change const& change : changes)
        {
            if (!change.entry)
            {
                if (t->GetFakeEntry(change.item->GetGUID()))
                    t->DeleteFakeEntry(player, change.slot, change.item);
                continue;
            }
            t->SetFakeEntry(player, change.entry, change.slot, change.item);
            if (change.entry == HIDDEN_ITEM_ID)
                continue;
            // as mod-transmog's Transmogrify: the item is the player's for good now
            change.item->UpdatePlayedTime(player);
            change.item->SetOwnerGUID(player->GetGUID());
            change.item->SetNotRefundable(player);
            change.item->ClearSoulboundTradeable(player);
        }
        Send(player, Acore::StringFormat("R,OK,{}", money));
        SendState(player);
    }

    // A name for an outfit: 1-24 characters as the window allows, no quotes, backslashes, pipes or control codes.
    bool ValidName(std::string& name)
    {
        while (!name.empty() && name.back() == ' ')
            name.pop_back();
        while (!name.empty() && name.front() == ' ')
            name.erase(name.begin());
        if (name.empty() || name.size() > OUTFIT_NAME_MAX)
            return false;
        return std::none_of(name.begin(), name.end(), [](char c)
        {
            return c == '"' || c == '\\' || c == '|' || (static_cast<unsigned char>(c) < 0x20);
        });
    }

    bool OwnsOutfit(Player* player, uint32 id)
    {
        auto& names = sTransmogrification->presetByName[player->GetGUID()];
        return id < NEW_OUTFIT && names.find(uint8(id)) != names.end();
    }

    // "OSAVE,<id>,<look>,<name>"
    void SaveOutfit(Player* player, std::string_view args)
    {
        auto* t = sTransmogrification;
        if (!t->GetEnableSets())
            return Error(player, "Outfits are turned off.");
        size_t const first = args.find(',');
        size_t const second = first == std::string_view::npos ? first : args.find(',', first + 1);
        if (second == std::string_view::npos)
            return Error(player, "That request made no sense.");
        Optional<uint32> id = Acore::StringTo<uint32>(args.substr(0, first));
        std::map<uint8, uint32> look;
        std::string name(args.substr(second + 1));
        if (!id || !ParseLook(args.substr(first + 1, second - first - 1), look))
            return Error(player, "That request made no sense.");
        if (!ValidName(name))
            return Error(player, "An outfit's name is 1 to 24 letters, without quotes, backslashes or bars.");

        ObjectGuid const guid = player->GetGUID();
        auto& names = t->presetByName[guid];
        uint8 slotId = NEW_OUTFIT;
        if (*id == NEW_OUTFIT)
        {
            for (uint8 free = 0; free < t->GetMaxSets() && slotId == NEW_OUTFIT; ++free)
                if (names.find(free) == names.end())
                    slotId = free;
            if (slotId == NEW_OUTFIT)
                return Error(player, Acore::StringFormat("All {} outfits are in use.", t->GetMaxSets()));
        }
        else if (*id < t->GetMaxSets())
            slotId = uint8(*id);
        else
            return Error(player, "There is no such outfit.");

        Transmogrification::slotMap kept;
        uint32 cost = 0;
        for (auto const& [slot, entry] : look)
        {
            if (!entry)
                continue;
            if (entry == HIDDEN_ITEM_ID)
            {
                if (t->GetAllowHiddenTransmog())
                    kept[slot] = entry;
                continue;
            }
            ItemTemplate const* proto = sObjectMgr->GetItemTemplate(entry);
            if (!proto || !Collected(player, entry) || !t->SuitableForTransmogrification(player, proto))
                return Error(player, Acore::StringFormat("An outfit can't hold {}.", proto ? proto->Name1 : "that"));
            kept[slot] = entry;
            cost += t->GetSpecialPrice(proto);
        }
        if (kept.empty())
            return Error(player, "An outfit needs at least one look.");
        // the gossip's price for a set (none here: SetCostModifier 0)
        int32 price = int32(cost * t->GetSetCostModifier() * t->GetPriceFactor(player)) + t->GetSetCopperCost();
        if (price > 0 && !player->HasEnoughMoney(price))
            return Error(player, "You don't have enough money.");
        if (price > 0)
            player->ModifyMoney(-price);

        t->presetById[guid][slotId] = kept;
        names[slotId] = name;
        std::string escaped = name;
        CharacterDatabase.EscapeString(escaped);
        std::string data;                                       // mod-transmog's "slot entry slot entry "
        for (auto const& [slot, entry] : kept)
            data += Acore::StringFormat("{} {} ", slot, entry);
        CharacterDatabase.Execute("REPLACE INTO `custom_transmogrification_sets` (`Owner`, `PresetID`, `SetName`, "
            "`SetData`) VALUES ({}, {}, '{}', '{}')", guid.GetCounter(), slotId, escaped, data);
        SendOutfits(player);
        Send(player, Acore::StringFormat("R,SAVED,{}", slotId));
    }

    // "ORENAME,<id>,<name>"
    void RenameOutfit(Player* player, std::string_view args)
    {
        size_t const comma = args.find(',');
        Optional<uint32> id = Acore::StringTo<uint32>(args.substr(0, comma));
        if (comma == std::string_view::npos || !id || !OwnsOutfit(player, *id))
            return Error(player, "There is no such outfit.");
        std::string name(args.substr(comma + 1));
        if (!ValidName(name))
            return Error(player, "An outfit's name is 1 to 24 letters, without quotes, backslashes or bars.");
        sTransmogrification->presetByName[player->GetGUID()][uint8(*id)] = name;
        std::string escaped = name;
        CharacterDatabase.EscapeString(escaped);
        CharacterDatabase.Execute("UPDATE `custom_transmogrification_sets` SET `SetName` = '{}' WHERE `Owner` = {} "
            "AND `PresetID` = {}", escaped, player->GetGUID().GetCounter(), *id);
        SendOutfits(player);
        Send(player, Acore::StringFormat("R,SAVED,{}", *id));
    }

    // "ODEL,<id>"
    void DeleteOutfit(Player* player, std::string_view args)
    {
        Optional<uint32> id = Acore::StringTo<uint32>(args);
        if (!id || !OwnsOutfit(player, *id))
            return Error(player, "There is no such outfit.");
        auto* t = sTransmogrification;
        ObjectGuid const guid = player->GetGUID();
        t->presetById[guid].erase(uint8(*id));
        t->presetByName[guid].erase(uint8(*id));
        CharacterDatabase.Execute("DELETE FROM `custom_transmogrification_sets` WHERE `Owner` = {} AND `PresetID` = {}",
            guid.GetCounter(), *id);
        SendOutfits(player);
        Send(player, "R,OK,0");
    }

    void Hello(Player* player)
    {
        auto* t = sTransmogrification;
        Of(player)->addon = true;
        Send(player, Acore::StringFormat("CFG,{},{},{}", t->GetEnableSets() ? t->GetMaxSets() : 0,
            t->GetAllowHiddenTransmog() ? 1 : 0, t->GetHiddenTransmogIsFree() ? 1 : 0));
    }

    void Close(Player* player)
    {
        State* state = Of(player);
        state->portable = false;
        state->npc.Clear();
    }

    void Request(Player* player, std::string_view request)
    {
        if (!sTransmogrification->IsEnabled())
            return;
        auto starts = [request](std::string_view head) { return request.substr(0, head.size()) == head; };
        if (request == "HI")
            Hello(player);
        else if (request == "GET")
            SendState(player);
        else if (request == "CLOSE")
            Close(player);
        else if (starts("APPLY,"))
            Apply(player, request.substr(6));
        else if (starts("OSAVE,"))
            SaveOutfit(player, request.substr(6));
        else if (starts("ORENAME,"))
            RenameOutfit(player, request.substr(8));
        else if (starts("ODEL,"))
            DeleteOutfit(player, request.substr(5));
    }

    // ".transmog portable" (any abbreviation the command table takes: "trans port", ...)
    bool IsPortableCommand(std::string_view text)
    {
        std::vector<std::string_view> words = Acore::Tokenize(text, ' ', false);
        auto abbreviates = [](std::string_view word, std::string_view full, size_t least)
        {
            if (word.size() < least || word.size() > full.size())
                return false;
            for (size_t i = 0; i < word.size(); ++i)
                if (std::tolower(static_cast<unsigned char>(word[i])) != full[i])
                    return false;
            return true;
        };
        return words.size() == 2 && abbreviates(words[0], "transmog", 5) && abbreviates(words[1], "portable", 4);
    }
}

class titan_transmog_window : public PlayerScript
{
public:
    titan_transmog_window() : PlayerScript("titan_transmog_window", { PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT }) { }

    // Requests from the window: whispers to oneself in the addon language with our prefix, never delivered.
    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(TransmogWindow::PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        TransmogWindow::Request(player, std::string_view(msg).substr(prefix.size()));
        return false;
    }
};

// Talking to the Transmogrifier with the add-on: the window opens. The gossip still goes out after OPEN (the add-on
// swallows it), so the client closes the window on walking away as it closes any gossip.
class titan_transmog_window_npc : public AllCreatureScript
{
public:
    titan_transmog_window_npc() : AllCreatureScript("titan_transmog_window_npc") { }

    bool CanCreatureGossipHello(Player* player, Creature* creature) override
    {
        if (!sTransmogrification->IsEnabled() || !sTransmogrification->IsTransmogVendor(creature->GetEntry()))
            return false;
        TransmogWindow::State* state = TransmogWindow::Of(player);
        if (!state->addon)
            return false;
        state->npc = creature->GetGUID();
        state->portable = false;
        TransmogWindow::Send(player, "OPEN,npc");
        return false;
    }
};

// ".transmog portable" with the add-on opens the window anywhere (mod-transmog's own needs Transmog Plus).
class titan_transmog_window_portable : public AllCommandScript
{
public:
    titan_transmog_window_portable() : AllCommandScript("titan_transmog_window_portable",
        { ALLCOMMANDHOOK_ON_TRY_EXECUTE_COMMAND }) { }

    bool OnTryExecuteCommand(ChatHandler& handler, std::string_view cmdStr) override
    {
        WorldSession* session = handler.GetSession();
        Player* player = session ? session->GetPlayer() : nullptr;
        if (!player || !TransmogWindow::IsPortableCommand(cmdStr) || !sTransmogrification->IsEnabled()
            || !TransmogWindow::Of(player)->addon)
            return true;
        if (player->IsInCombat())
        {
            handler.SendSysMessage("You can't transmogrify in combat.");
            return false;
        }
        TransmogWindow::State* state = TransmogWindow::Of(player);
        state->portable = true;
        state->npc.Clear();
        TransmogWindow::Send(player, "OPEN,portable");
        return false;
    }
};

void AddSC_transmog_window()
{
    new titan_transmog_window();
    new titan_transmog_window_npc();
    new titan_transmog_window_portable();
}

#else

void AddSC_transmog_window() { }

#endif
