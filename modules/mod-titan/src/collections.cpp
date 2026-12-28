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

#include "Bag.h"
#include "Chat.h"
#include "DatabaseEnv.h"
#include "Item.h"
#include "ObjectAccessor.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "PlayerScript.h"
#include "ScriptMgr.h"
#include "StringConvert.h"
#include "StringFormat.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <string>
#include <unordered_set>
#include <vector>

// The Collections window (client-patch/AddOns/Emberforge_Collections): Mounts, Pets, Heirlooms and Appearances.
//
// - Mounts and pets are account-wide spells (src/account_mounts.cpp): the window reads them from the client's own
//   companion list, and the whole catalog from its generated data.
// - Heirlooms are account-wide too (db-auth titan_account_heirlooms.sql): owning one (bags, bank, worn, or from the
//   Keeper of the Ember's shop) learns it for the account, and any character can then create a copy from the window,
//   as many as wanted. A copy goes on if its slot is empty, else into the bags.
// - Appearances are mod-transmog's collection (characters custom_unlocked_appearances, per account): browse only,
//   transmog is still done at the Transmogrifier.
//
// Addon whispers with prefix EFCO. From the window: "HELLO" (opened: learns the heirlooms the character owns, then
// sends what the account has learned), "MAKE,<item>" and "PREVIEW,<creature>". To it: "H,<item>,..." learned heirlooms
// and "A,<item>,..." learned appearances (item entries; both in parts), then "E" (the end of the list); "P,<creature>"
// once a preview's creature is in the client's cache.
namespace Collections
{
    constexpr char const* PREFIX = "EFCO";
    constexpr size_t PART = 230;                        // an addon whisper carries 255 characters with the prefix

    void Send(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    // "<tag>,a,b,c" lines no longer than PART.
    void SendList(Player* player, char tag, std::vector<uint32> const& entries)
    {
        std::string line;
        for (uint32 entry : entries)
        {
            std::string next = Acore::StringFormat(",{}", entry);
            if (!line.empty() && line.size() + next.size() > PART)
            {
                Send(player, line);
                line.clear();
            }
            if (line.empty())
                line = std::string(1, tag);
            line += next;
        }
        if (!line.empty())
            Send(player, line);
    }

    bool IsHeirloom(ItemTemplate const* proto)
    {
        return proto && proto->Quality == ITEM_QUALITY_HEIRLOOM;
    }

    void Keep(uint32 accountId, std::unordered_set<uint32> const& items)
    {
        if (items.empty())
            return;
        std::string values;
        for (uint32 entry : items)
            values += Acore::StringFormat("{}({}, {})", values.empty() ? "" : ", ", accountId, entry);
        LoginDatabase.Execute(Acore::StringFormat("INSERT IGNORE INTO `titan_account_heirlooms` (`account_id`, "
            "`item`) VALUES {}", values));
    }

    // Every heirloom the character has: worn, in the bags, in the bank and its bags.
    std::unordered_set<uint32> Owned(Player* player)
    {
        std::unordered_set<uint32> found;
        auto look = [&found](Item* item)
        {
            if (item && IsHeirloom(item->GetTemplate()))
                found.insert(item->GetEntry());
        };
        for (uint8 slot = EQUIPMENT_SLOT_START; slot < BANK_SLOT_BAG_END; ++slot)
        {
            look(player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot));
            if (Bag* bag = player->GetBagByPos(slot))
                for (uint32 i = 0; i < bag->GetBagSize(); ++i)
                    look(bag->GetItemByPos(uint8(i)));
        }
        return found;
    }

    // The window opened: what the character owns is learned first, then the account's lists go out.
    void Hello(Player* player)
    {
        uint32 accountId = player->GetSession()->GetAccountId();
        std::unordered_set<uint32> owned = Owned(player);
        Keep(accountId, owned);

        ObjectGuid guid = player->GetGUID();
        player->GetSession()->GetQueryProcessor().AddCallback(LoginDatabase.AsyncQuery(Acore::StringFormat(
            "SELECT `item` FROM `titan_account_heirlooms` WHERE `account_id` = {}", accountId))
            .WithCallback([guid, accountId, owned](QueryResult result)
        {
            Player* player = ObjectAccessor::FindPlayer(guid);
            if (!player)
                return;
            std::unordered_set<uint32> learned = owned;
            if (result)
                do
                    learned.insert(result->Fetch()[0].Get<uint32>());
                while (result->NextRow());
            SendList(player, 'H', std::vector<uint32>(learned.begin(), learned.end()));

            player->GetSession()->GetQueryProcessor().AddCallback(CharacterDatabase.AsyncQuery(
                Acore::StringFormat("SELECT `item_template_id` FROM `custom_unlocked_appearances` WHERE "
                "`account_id` = {}", accountId))
                .WithCallback([guid](QueryResult looks)
            {
                Player* player = ObjectAccessor::FindPlayer(guid);
                if (!player)
                    return;
                std::vector<uint32> items;
                if (looks)
                    do
                        items.push_back(looks->Fetch()[0].Get<uint32>());
                    while (looks->NextRow());
                SendList(player, 'A', items);
                Send(player, "E");
            }));
        }));
    }

    // One copy of a learned heirloom: on, if its slot is empty (and not in combat), else into the bags.
    void Create(Player* player, ItemTemplate const* proto)
    {
        ChatHandler chat(player->GetSession());
        uint32 entry = proto->ItemId;
        if (!player->IsInCombat() && proto->InventoryType != INVTYPE_NON_EQUIP
            && player->CanUseItem(proto) == EQUIP_ERR_OK)
        {
            uint8 slot = player->FindEquipSlot(proto, NULL_SLOT, false);
            uint16 dest = 0;
            if (slot != NULL_SLOT && !player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot)
                && player->CanEquipNewItem(slot, dest, entry, false) == EQUIP_ERR_OK)
                if (Item* item = player->EquipNewItem(dest, entry, true))
                {
                    player->AutoUnequipOffhandIfNeed();
                    player->SendNewItem(item, 1, true, true);
                    chat.PSendSysMessage("|cffe6cc80{}|r is yours, and on.", proto->Name1);
                    return;
                }
        }
        ItemPosCountVec dest;
        InventoryResult result = player->CanStoreNewItem(NULL_BAG, NULL_SLOT, dest, entry, 1);
        if (result != EQUIP_ERR_OK)
        {
            player->SendEquipError(result, nullptr, nullptr, entry);
            return;
        }
        if (Item* item = player->StoreNewItem(dest, entry, true))
            player->SendNewItem(item, 1, true, true);
    }

    // "MAKE,<item>": checked against the account's heirlooms first.
    void Make(Player* player, uint32 entry)
    {
        ItemTemplate const* proto = sObjectMgr->GetItemTemplate(entry);
        if (!IsHeirloom(proto))
            return;
        ObjectGuid guid = player->GetGUID();
        player->GetSession()->GetQueryProcessor().AddCallback(LoginDatabase.AsyncQuery(Acore::StringFormat(
            "SELECT 1 FROM `titan_account_heirlooms` WHERE `account_id` = {} AND `item` = {}",
            player->GetSession()->GetAccountId(), entry))
            .WithCallback([guid, proto](QueryResult result)
        {
            Player* player = ObjectAccessor::FindPlayer(guid);
            if (!player)
                return;
            if (!result)
                ChatHandler(player->GetSession()).PSendSysMessage("You haven't collected {} yet.", proto->Name1);
            else
                Create(player, proto);
        }));
    }
}

class titan_collections : public PlayerScript
{
public:
    titan_collections() : PlayerScript("titan_collections", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_STORE_NEW_ITEM,
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT
    }) { }

    void OnPlayerLogin(Player* player) override
    {
        Collections::Keep(player->GetSession()->GetAccountId(), Collections::Owned(player));
    }

    void OnPlayerStoreNewItem(Player* player, Item* item, uint32 /*count*/) override
    {
        if (item && Collections::IsHeirloom(item->GetTemplate()))
            Collections::Keep(player->GetSession()->GetAccountId(), { item->GetEntry() });
    }

    // "PREVIEW,<creature>": the client draws a creature model (a mount or pet not owned) only once it knows the
    // creature, as if it had asked for it: answered the way the client's own query is, then "P" to draw it.
    void Preview(Player* player, uint32 entry)
    {
        if (!sObjectMgr->GetCreatureTemplate(entry))
            return;
        WorldPacket query(CMSG_CREATURE_QUERY, 4 + 8);
        query << uint32(entry) << ObjectGuid::Empty;
        player->GetSession()->HandleCreatureQueryOpcode(query);
        Collections::Send(player, Acore::StringFormat("P,{}", entry));
    }

    // Requests from the window: whispers to oneself in the addon language with our prefix, never delivered.
    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(Collections::PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;

        std::string_view request = std::string_view(msg).substr(prefix.size());
        if (request == "HELLO")
            Collections::Hello(player);
        else if (request.substr(0, 5) == "MAKE,")
        {
            if (Optional<uint32> entry = Acore::StringTo<uint32>(request.substr(5)))
                Collections::Make(player, *entry);
        }
        else if (request.substr(0, 8) == "PREVIEW,")
        {
            if (Optional<uint32> entry = Acore::StringTo<uint32>(request.substr(8)))
                Preview(player, *entry);
        }
        return false;
    }
};

void AddSC_collections()
{
    new titan_collections();
}
