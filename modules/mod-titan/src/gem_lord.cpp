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

// The Gem Lord, Orous: Dalaran's vendor of every Wrath gem and enchantment (data/sql/db-world/titan_gem_lord.sql,
// written by tools/gem_lord/gem_lord.py). A vendor list holds 150 items at most and his wares are some 450, so they
// are kept under list keys of their own, one per menu option; SendListInventory opens one by its key, and buying
// from it reads the same list (WorldSession's current vendor).
//
// Wrath's enchantments, at the level 60 cap: some ask for a higher level than the cap (spellthreads and the
// Titanium spike and plating 70, Earthen Leg Armor 80, ...); those are capped at 60 on startup, so they apply.

#include "Creature.h"
#include "DBCStores.h"
#include "Log.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "ScriptedGossip.h"
#include "WorldSession.h"

namespace
{
    constexpr uint32 LIST = 9101180;    // the lists' keys: LIST + the option's index (gem_lord.py's LISTS)
    constexpr uint32 MAX_ENCHANT_LEVEL = 60;

    char const* const OPTIONS[] =
    {
        "Meta and prismatic gems",
        "Red, yellow and blue gems",
        "Purple and green gems",
        "Orange gems",
        "Enchanting scrolls",
        "Arcanums, inscriptions and more",
    };
}

class npc_titan_gem_lord : public CreatureScript
{
public:
    npc_titan_gem_lord() : CreatureScript("npc_titan_gem_lord") { }

    bool OnGossipHello(Player* player, Creature* creature) override
    {
        ClearGossipMenuFor(player);
        for (uint32 i = 0; i < std::size(OPTIONS); ++i)
            AddGossipItemFor(player, GOSSIP_ICON_VENDOR, OPTIONS[i], GOSSIP_SENDER_MAIN, GOSSIP_ACTION_INFO_DEF + i);
        SendGossipMenuFor(player, DEFAULT_GOSSIP_MESSAGE, creature->GetGUID());
        return true;
    }

    bool OnGossipSelect(Player* player, Creature* creature, uint32 /*sender*/, uint32 action) override
    {
        CloseGossipMenuFor(player);
        uint32 const index = action - GOSSIP_ACTION_INFO_DEF;
        if (index < std::size(OPTIONS))
            player->GetSession()->SendListInventory(creature->GetGUID(), LIST + index);
        return true;
    }
};

// Enchantments asking for more than the cap's level ask for the cap's (Player::ApplyEnchantment skips one above the
// player's level; Item::GetEnchantRequiredLevel). The client's own SpellItemEnchantment.dbc has the same cap
// (client-patch/patch_scaled_gear.py), for its tooltips.
class titan_gem_lord_world : public WorldScript
{
public:
    titan_gem_lord_world() : WorldScript("titan_gem_lord_world", { WORLDHOOK_ON_BEFORE_WORLD_INITIALIZED }) { }

    void OnBeforeWorldInitialized() override
    {
        uint32 capped = 0;
        for (uint32 i = 0; i < sSpellItemEnchantmentStore.GetNumRows(); ++i)
        {
            SpellItemEnchantmentEntry const* enchant = sSpellItemEnchantmentStore.LookupEntry(i);
            if (!enchant || enchant->requiredLevel <= MAX_ENCHANT_LEVEL)
                continue;
            const_cast<SpellItemEnchantmentEntry*>(enchant)->requiredLevel = MAX_ENCHANT_LEVEL;
            ++capped;
        }
        LOG_INFO("server.loading", ">> Titan: {} enchantments' level requirements capped at {}", capped,
            MAX_ENCHANT_LEVEL);
    }
};

void AddSC_gem_lord()
{
    new npc_titan_gem_lord();
    new titan_gem_lord_world();
}
