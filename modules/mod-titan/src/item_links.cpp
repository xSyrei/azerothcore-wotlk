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
#include "Item.h"
#include "Player.h"
#include "ScriptMgr.h"
#include <charconv>
#include <deque>
#include <mutex>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <vector>

// Our items' extra effects on chat links. A Fireforged piece's modifiers and a Smoldering Cache piece's minor effect
// are enchantments in its random property slots 3 and 4 (firepit.cpp MODIFIER_SLOTS, smoldering_cache.cpp), which an
// item link does not carry (|Hitem:id:enchant:gem1:gem2:gem3:gem4:suffix:seed:level|h): the client shows them on
// the piece in one's bags and not on a link. The link itself stays as the client made it: the gem fields hold gem
// enchantments, and the client's item comparison reads the gem item of each (a crash for any other enchantment, as
// these were once sent). Instead, as a player sends a message, each link to one of their own pieces (ours: entry
// from FIRST_OWN_ITEM) that has effects is remembered by its entry, suffix and seed; the Emberforge_Firepit addon
// (LinkEffects.lua) asks for a linked piece's effects (an addon whisper to oneself, "EFLK\t?entry:suffix:seed") and
// gets "EFLK\tentry:suffix:seed:effect1:effect2" (0 for none, both 0 for a link it does not know).
namespace
{
    constexpr uint32 FIRST_OWN_ITEM = 900000;
    constexpr EnchantmentSlot EFFECT_SLOTS[] = { EnchantmentSlot(PROP_ENCHANTMENT_SLOT_0 + 3),
        EnchantmentSlot(PROP_ENCHANTMENT_SLOT_0 + 4) };
    constexpr std::string_view LINK = "|Hitem:";
    constexpr std::size_t FIELDS = 9;       // id, enchant, 4 gems, suffix, seed, level
    constexpr std::size_t SUFFIX = 6, SEED = 7;
    constexpr char const* PREFIX = "EFLK";
    constexpr std::size_t KEPT = 4096;      // links remembered, the oldest forgotten first

    using Effects = std::pair<uint32, uint32>;

    std::mutex linksLock;
    std::unordered_map<std::string, Effects> links;     // "entry:suffix:seed" -> its effects
    std::deque<std::string> order;                      // the keys, oldest first

    template <typename T>
    bool Parse(std::string_view text, T& value)
    {
        auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), value);
        return error == std::errc() && end == text.data() + text.size();
    }

    // The seed is sent signed by some clients: either reading of its bits.
    bool ParseSeed(std::string_view text, uint32& seed)
    {
        if (Parse(text, seed))
            return true;
        int32 signedSeed = 0;
        if (!Parse(text, signedSeed))
            return false;
        seed = uint32(signedSeed);
        return true;
    }

    std::string Key(uint32 entry, int32 suffix, uint32 seed)
    {
        return std::to_string(entry) + ':' + std::to_string(suffix) + ':' + std::to_string(seed);
    }

    std::vector<std::string_view> Split(std::string_view text)
    {
        std::vector<std::string_view> fields;
        while (true)
        {
            std::size_t colon = text.find(':');
            fields.push_back(text.substr(0, colon));
            if (colon == std::string_view::npos)
                return fields;
            text.remove_prefix(colon + 1);
        }
    }

    // Every item the player holds: worn, in the backpack and bags, in the bank and its bags.
    template <typename F>
    void ForEachItem(Player* player, F&& f)
    {
        for (uint8 slot = EQUIPMENT_SLOT_START; slot < INVENTORY_SLOT_ITEM_END; ++slot)
            if (Item* item = player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot))
                f(item);
        for (uint8 slot = BANK_SLOT_ITEM_START; slot < BANK_SLOT_ITEM_END; ++slot)
            if (Item* item = player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot))
                f(item);
        auto bag = [&](uint8 slot)
        {
            if (Bag* container = player->GetBagByPos(slot))
                for (uint32 i = 0; i < container->GetBagSize(); ++i)
                    if (Item* item = container->GetItemByPos(uint8(i)))
                        f(item);
        };
        for (uint8 slot = INVENTORY_SLOT_BAG_START; slot < INVENTORY_SLOT_BAG_END; ++slot)
            bag(slot);
        for (uint8 slot = BANK_SLOT_BAG_START; slot < BANK_SLOT_BAG_END; ++slot)
            bag(slot);
    }

    // The player's piece a link names (its entry, suffix and seed), if it carries an extra effect.
    Item* LinkedPiece(Player* player, uint32 entry, int32 suffix, uint32 seed)
    {
        Item* found = nullptr;
        ForEachItem(player, [&](Item* item)
        {
            if (found || item->GetEntry() != entry || item->GetItemRandomPropertyId() != suffix
                || item->GetItemSuffixFactor() != seed)
                return;
            for (EnchantmentSlot slot : EFFECT_SLOTS)
                if (item->GetEnchantmentId(slot))
                    found = item;
        });
        return found;
    }

    // One link's data (after "|Hitem:", before "|h"): its piece's effects remembered if it is one of the player's.
    void Remember(Player* player, std::string_view data)
    {
        std::vector<std::string_view> fields = Split(data);
        uint32 entry = 0, seed = 0;
        int32 suffix = 0;
        if (fields.size() != FIELDS || !Parse(fields[0], entry) || entry < FIRST_OWN_ITEM
            || !Parse(fields[SUFFIX], suffix) || !ParseSeed(fields[SEED], seed))
            return;
        Item* item = LinkedPiece(player, entry, suffix, seed);
        if (!item)
            return;
        Effects effects(item->GetEnchantmentId(EFFECT_SLOTS[0]), item->GetEnchantmentId(EFFECT_SLOTS[1]));
        std::string key = Key(entry, suffix, seed);
        std::lock_guard guard(linksLock);
        auto [at, added] = links.insert_or_assign(key, effects);
        if (!added)
            return;
        order.push_back(std::move(key));
        if (order.size() > KEPT)
        {
            links.erase(order.front());
            order.pop_front();
        }
    }

    // The addon's question: "?entry:suffix:seed".
    void Answer(Player* player, std::string_view request)
    {
        if (request.empty() || request.front() != '?')
            return;
        std::vector<std::string_view> fields = Split(request.substr(1));
        uint32 entry = 0, seed = 0;
        int32 suffix = 0;
        if (fields.size() != 3 || !Parse(fields[0], entry) || !Parse(fields[1], suffix) || !ParseSeed(fields[2], seed))
            return;
        std::string key = Key(entry, suffix, seed);
        Effects effects;
        {
            std::lock_guard guard(linksLock);
            if (auto found = links.find(key); found != links.end())
                effects = found->second;
        }
        std::string const message = std::string(PREFIX) + '\t' + key + ':' + std::to_string(effects.first) + ':'
            + std::to_string(effects.second);
        WorldPacket packet;
        ChatHandler::BuildChatPacket(packet, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&packet);
    }
}

class titan_item_links : public PlayerScript
{
public:
    titan_item_links() : PlayerScript("titan_item_links", {
        PLAYERHOOK_ON_BEFORE_SEND_CHAT_MESSAGE,
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT
    }) { }

    void OnPlayerBeforeSendChatMessage(Player* player, uint32& /*type*/, uint32& lang, std::string& msg) override
    {
        if (!player || lang == LANG_ADDON)
            return;
        std::size_t at = 0;
        while ((at = msg.find(LINK, at)) != std::string::npos)
        {
            std::size_t begin = at + LINK.size();
            std::size_t end = msg.find("|h", begin);
            if (end == std::string::npos)
                break;
            Remember(player, std::string_view(msg).substr(begin, end - begin));
            at = end;
        }
    }

    // The addon's questions: whispers to oneself in the addon language with our prefix, handled here and never
    // delivered.
    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        Answer(player, std::string_view(msg).substr(prefix.size()));
        return false;
    }
};

void AddSC_item_links()
{
    new titan_item_links();
}
