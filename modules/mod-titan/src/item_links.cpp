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
#include "Item.h"
#include "Player.h"
#include "ScriptMgr.h"
#include <array>
#include <charconv>
#include <string>
#include <string_view>
#include <vector>

// Our items' extra effects in chat links. A Fireforged piece's modifiers and a Smoldering Cache piece's minor effect
// are enchantments in its random property slots 3 and 4 (firepit.cpp MODIFIER_SLOTS, smoldering_cache.cpp), which an
// item link does not carry (|Hitem:id:enchant:gem1:gem2:gem3:gem4:suffix:seed:level|h): the client shows them on
// the piece in one's bags and not on a link. As a player sends a message, each link to one of their own pieces
// (ours: entry from FIRST_OWN_ITEM) carries those two in its second and third gem fields, which our pieces never
// fill (one socket at most) and the core's link check takes (only the fourth must be 0). The Emberforge_Firepit
// addon (LinkEffects.lua) shows them on the linked piece's tooltip.
namespace
{
    constexpr uint32 FIRST_OWN_ITEM = 900000;
    constexpr EnchantmentSlot EFFECT_SLOTS[] = { EnchantmentSlot(PROP_ENCHANTMENT_SLOT_0 + 3),
        EnchantmentSlot(PROP_ENCHANTMENT_SLOT_0 + 4) };
    constexpr std::string_view LINK = "|Hitem:";
    constexpr std::size_t FIELDS = 9;       // id, enchant, 4 gems, suffix, seed, level
    constexpr std::size_t GEM_2 = 3, GEM_3 = 4, SUFFIX = 6, SEED = 7;

    template <typename T>
    bool Parse(std::string_view text, T& value)
    {
        auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), value);
        return error == std::errc() && end == text.data() + text.size();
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

    // One link's data (after "|Hitem:", before "|h"), its effects added if it names a piece of the player's.
    bool Carry(Player* player, std::string& data)
    {
        std::vector<std::string> fields;
        std::size_t start = 0;
        while (true)
        {
            std::size_t colon = data.find(':', start);
            fields.push_back(data.substr(start, colon == std::string::npos ? std::string::npos : colon - start));
            if (colon == std::string::npos)
                break;
            start = colon + 1;
        }
        uint32 entry = 0, seed = 0;
        int32 suffix = 0;
        if (fields.size() != FIELDS || !Parse(fields[0], entry) || entry < FIRST_OWN_ITEM
            || fields[GEM_2] != "0" || fields[GEM_3] != "0" || !Parse(fields[SUFFIX], suffix))
            return false;
        // The seed is sent signed by some clients: either reading of its bits.
        int32 signedSeed = 0;
        if (!Parse(fields[SEED], seed))
        {
            if (!Parse(fields[SEED], signedSeed))
                return false;
            seed = uint32(signedSeed);
        }
        Item* item = LinkedPiece(player, entry, suffix, seed);
        if (!item)
            return false;
        fields[GEM_2] = std::to_string(item->GetEnchantmentId(EFFECT_SLOTS[0]));
        fields[GEM_3] = std::to_string(item->GetEnchantmentId(EFFECT_SLOTS[1]));
        data.clear();
        for (std::size_t i = 0; i < fields.size(); ++i)
            data += (i ? ":" : "") + fields[i];
        return true;
    }
}

class titan_item_links : public PlayerScript
{
public:
    titan_item_links() : PlayerScript("titan_item_links", { PLAYERHOOK_ON_BEFORE_SEND_CHAT_MESSAGE }) { }

    void OnPlayerBeforeSendChatMessage(Player* player, uint32& /*type*/, uint32& lang, std::string& msg) override
    {
        if (!player || lang == LANG_ADDON || msg.find(LINK) == std::string::npos)
            return;
        std::size_t at = 0;
        while ((at = msg.find(LINK, at)) != std::string::npos)
        {
            std::size_t begin = at + LINK.size();
            std::size_t end = msg.find("|h", begin);
            if (end == std::string::npos)
                break;
            std::string data = msg.substr(begin, end - begin);
            if (Carry(player, data))
                msg.replace(begin, end - begin, data);
            at = begin;
        }
    }
};

void AddSC_item_links()
{
    new titan_item_links();
}
