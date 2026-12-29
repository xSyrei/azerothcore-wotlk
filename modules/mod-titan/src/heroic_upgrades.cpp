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

#include "dungeon_gear.h"
#include "firepit.h"
#include "Chat.h"
#include "Creature.h"
#include "DBCStores.h"
#include "Item.h"
#include "ItemEnchantmentMgr.h"
#include "Map.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "ScriptedGossip.h"
#include "StringFormat.h"
#include "Tokenize.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <cmath>
#include <string_view>
#include <unordered_map>

// Heroic Dungeon gear upgrades. A heroic boss's piece (dungeon_loot.cpp's CAP_HEROIC copy, item level
// HEROIC_ITEM_LEVEL, 120) is "Heroic Dungeon 0/8"; Emblems of Heroism take it up a rank at a time, to 8/8 at
// UPGRADE_TOP_ITEM_LEVEL (150), each rank 3 or 4 item levels more (DungeonGear::UpgradeItemLevel; its stats, armor and damage those of the higher item level: the copies of
// DungeonGear::UPGRADE_FIRST's block, made at start-up). A rank costs FIRST_RANK_COST Emblems, every next one
// RANK_COST_STEP more (5, 8, 11 ... 26: 124 from 0 to 8); several ranks go at once at their sum.
// - Emblems: every heroic dungeon's boss gives each Hero in the dungeon BOSS_EMBLEMS, its last boss (the one that
//   finishes it for the dungeon finder: instance_encounters) FINAL_BOSS_EMBLEMS;
// - the upgrade: the Item Upgrade window (the Emberforge_Upgrade addon), opened by talking to the Upgrade
//   Forgemaster (titan_heroic_upgrades.sql: every capital, Shattrath and Dalaran). The piece stays the very item
//   (equipped or in the bags, its enchantments, gems, random suffix, Fireforged effects): only its entry changes,
//   its suffix's numbers following the new item level.
// The addon talks in addon whispers to the player, prefix EFUP:
//   from server  S,<Emblems>,<CAP_FIRST>,<CAP_KINDS>,<CAP_HEROIC>,<UPGRADE_FIRST>,<ranks>,<items>,<item level at 0>,
//                  <item levels a rank>,<first rank's cost>,<cost step>     the state
//                O   open the window
//                R,<entry>,<rank>,<item level>,<armor>,<dps x10>,<stat>=<value>,...   a rank's numbers (a preview)
//                D,<entry>   the preview is all sent
//                U,<entry>   an upgrade is done (the piece is now that entry)
//   to server    PV,<bag>,<slot>,<entry>   a piece's preview: each rank's numbers from its own
//                UP,<bag>,<slot>,<entry>,<rank>   the upgrade to that rank
//   (bag: -1 the equipped slot <slot> 1-19; 0 the backpack; 1-4 the bags; slot from 1, as the client counts them)
namespace
{
    constexpr uint32 ITEM_EMBLEM_OF_HEROISM = 40752;
    constexpr uint32 BOSS_EMBLEMS = 1;
    constexpr uint32 FINAL_BOSS_EMBLEMS = 3;
    constexpr uint32 FIRST_RANK_COST = 5;
    constexpr uint32 RANK_COST_STEP = 3;
    constexpr float NPC_RANGE = 15.0f;          // an upgrade asked from the window: this close to the Forgemaster
    constexpr char const* PREFIX = "EFUP";

    std::unordered_map<ObjectGuid, ObjectGuid> openedAt;    // player -> the Forgemaster they opened the window at

    struct Heroic
    {
        uint32 index;       // in DungeonGear::ITEMS
        uint32 rank;        // 0 to UPGRADE_RANKS
    };

    // A heroic piece's index and rank by its entry.
    Optional<Heroic> HeroicOf(uint32 entry)
    {
        uint32 const items = uint32(std::size(DungeonGear::ITEMS));
        if (entry >= DungeonGear::CAP_FIRST && entry < DungeonGear::CAP_FIRST + items * DungeonGear::CAP_KINDS
            && (entry - DungeonGear::CAP_FIRST) % DungeonGear::CAP_KINDS == DungeonGear::CAP_HEROIC)
            return Heroic{ (entry - DungeonGear::CAP_FIRST) / DungeonGear::CAP_KINDS, 0 };
        if (entry >= DungeonGear::UPGRADE_FIRST
            && entry < DungeonGear::UPGRADE_FIRST + items * DungeonGear::UPGRADE_RANKS)
        {
            uint32 offset = entry - DungeonGear::UPGRADE_FIRST;
            return Heroic{ offset / DungeonGear::UPGRADE_RANKS, offset % DungeonGear::UPGRADE_RANKS + 1 };
        }
        return std::nullopt;
    }

    uint32 EntryOf(uint32 index, uint32 rank)
    {
        if (!rank)
            return DungeonGear::CAP_FIRST + index * DungeonGear::CAP_KINDS + DungeonGear::CAP_HEROIC;
        return DungeonGear::UPGRADE_FIRST + index * DungeonGear::UPGRADE_RANKS + rank - 1;
    }

    // Emblems from rank `from` to rank `to`.
    uint32 Cost(uint32 from, uint32 to)
    {
        uint32 cost = 0;
        for (uint32 rank = from + 1; rank <= to; ++rank)
            cost += FIRST_RANK_COST + (rank - 1) * RANK_COST_STEP;
        return cost;
    }

    void SendAddon(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    void SendState(Player* player)
    {
        SendAddon(player, Acore::StringFormat("S,{},{},{},{},{},{},{},{},{},{},{}",
            player->GetItemCount(ITEM_EMBLEM_OF_HEROISM), DungeonGear::CAP_FIRST, uint32(DungeonGear::CAP_KINDS),
            uint32(DungeonGear::CAP_HEROIC), DungeonGear::UPGRADE_FIRST, DungeonGear::UPGRADE_RANKS,
            uint32(std::size(DungeonGear::ITEMS)), DungeonGear::HEROIC_ITEM_LEVEL, DungeonGear::UPGRADE_TOP_ITEM_LEVEL,
            FIRST_RANK_COST, RANK_COST_STEP));
    }

    // The window's bag and slot (see the header) as the server's position; false if it is none.
    bool PositionOf(int32 bag, int32 slot, uint8& outBag, uint8& outSlot)
    {
        if (bag == -1 && slot >= 1 && slot <= EQUIPMENT_SLOT_END)
        {
            outBag = INVENTORY_SLOT_BAG_0;
            outSlot = uint8(slot - 1);
            return true;
        }
        if (bag == 0 && slot >= 1 && slot <= INVENTORY_SLOT_ITEM_END - INVENTORY_SLOT_ITEM_START)
        {
            outBag = INVENTORY_SLOT_BAG_0;
            outSlot = uint8(INVENTORY_SLOT_ITEM_START + slot - 1);
            return true;
        }
        if (bag >= 1 && bag <= INVENTORY_SLOT_BAG_END - INVENTORY_SLOT_BAG_START && slot >= 1 && slot <= MAX_BAG_SIZE)
        {
            outBag = uint8(INVENTORY_SLOT_BAG_START + bag - 1);
            outSlot = uint8(slot - 1);
            return true;
        }
        return false;
    }

    // The heroic piece the window names, if it is still there.
    Item* PieceAt(Player* player, int32 bag, int32 slot, uint32 entry)
    {
        uint8 serverBag = 0, serverSlot = 0;
        if (!PositionOf(bag, slot, serverBag, serverSlot))
            return nullptr;
        Item* item = player->GetItemByPos(serverBag, serverSlot);
        return item && item->GetEntry() == entry && HeroicOf(entry) ? item : nullptr;
    }

    // A rank's numbers for the piece: its item level, armor, weapon damage a second (x10), and its stats: the
    // template's and its random suffix's (at the suffix factor the rank's item level gives).
    std::string Preview(Item const* item, ItemTemplate const& proto)
    {
        std::unordered_map<uint32, int32> stats;
        for (uint32 i = 0; i < proto.StatsCount && i < MAX_ITEM_PROTO_STATS; ++i)
            if (proto.ItemStat[i].ItemStatValue)
                stats[proto.ItemStat[i].ItemStatType] += proto.ItemStat[i].ItemStatValue;
        int32 property = item->GetItemRandomPropertyId();
        if (property < 0)
        {
            uint32 factor = GenerateEnchSuffixFactor(proto.ItemId);
            if (ItemRandomSuffixEntry const* suffix = sItemRandomSuffixStore.LookupEntry(uint32(-property)))
                for (uint32 k = 0; k < MAX_ITEM_ENCHANTMENT_EFFECTS; ++k)
                    if (SpellItemEnchantmentEntry const* enchant =
                            sSpellItemEnchantmentStore.LookupEntry(suffix->Enchantment[k]))
                        for (uint32 s = 0; s < MAX_SPELL_ITEM_ENCHANTMENT_EFFECTS; ++s)
                            if (enchant->type[s] == ITEM_ENCHANTMENT_TYPE_STAT)
                                stats[enchant->spellid[s]] += enchant->amount[s] ? int32(enchant->amount[s])
                                    : int32(suffix->AllocationPct[k] * factor / 10000);
        }
        else if (property > 0)
        {
            if (ItemRandomPropertiesEntry const* random = sItemRandomPropertiesStore.LookupEntry(uint32(property)))
                for (uint32 k = 0; k < MAX_ITEM_ENCHANTMENT_EFFECTS; ++k)
                    if (SpellItemEnchantmentEntry const* enchant =
                            sSpellItemEnchantmentStore.LookupEntry(random->Enchantment[k]))
                        for (uint32 s = 0; s < MAX_SPELL_ITEM_ENCHANTMENT_EFFECTS; ++s)
                            if (enchant->type[s] == ITEM_ENCHANTMENT_TYPE_STAT)
                                stats[enchant->spellid[s]] += int32(enchant->amount[s]);
        }
        uint32 dps = 0;
        if (proto.Delay)
            dps = uint32(std::lround((proto.Damage[0].DamageMin + proto.Damage[0].DamageMax) / 2.0f
                / (proto.Delay / 1000.0f) * 10.0f));
        std::string text = Acore::StringFormat("{},{},{}", proto.ItemLevel, proto.Armor, dps);
        for (auto const& [stat, value] : stats)
            if (value)
                text += Acore::StringFormat(",{}={}", stat, value);
        return text;
    }

    void SendPreview(Player* player, Item const* item)
    {
        Optional<Heroic> heroic = HeroicOf(item->GetEntry());
        if (!heroic)
            return;
        for (uint32 rank = heroic->rank; rank <= DungeonGear::UPGRADE_RANKS; ++rank)
            if (ItemTemplate const* proto = sObjectMgr->GetItemTemplate(EntryOf(heroic->index, rank)))
                SendAddon(player, Acore::StringFormat("R,{},{},{}", item->GetEntry(), rank, Preview(item, *proto)));
        SendAddon(player, Acore::StringFormat("D,{}", item->GetEntry()));
    }

    // The piece made the entry in place: its bonuses off (worn), the entry, its suffix's factor and durability for
    // the new template, its bonuses on again.
    void Reforge(Player* player, Item* item, uint32 entry, ItemTemplate const& proto)
    {
        bool const worn = item->IsEquipped();
        uint8 const slot = item->GetSlot();
        if (worn)
            player->_ApplyItemMods(item, slot, false);
        uint32 const maxDurability = item->GetUInt32Value(ITEM_FIELD_MAXDURABILITY);
        uint32 const durability = item->GetUInt32Value(ITEM_FIELD_DURABILITY);
        item->SetEntry(entry);
        if (item->GetItemRandomPropertyId() < 0)
            item->SetUInt32Value(ITEM_FIELD_PROPERTY_SEED, GenerateEnchSuffixFactor(entry));
        if (proto.MaxDurability != maxDurability)
        {
            item->SetUInt32Value(ITEM_FIELD_MAXDURABILITY, proto.MaxDurability);
            item->SetUInt32Value(ITEM_FIELD_DURABILITY, maxDurability
                ? uint32(uint64(durability) * proto.MaxDurability / maxDurability) : proto.MaxDurability);
        }
        item->SetState(ITEM_CHANGED, player);
        if (worn)
        {
            player->_ApplyItemMods(item, slot, true);
            player->SetVisibleItemSlot(slot, item);
        }
    }

    bool NearForgemaster(Player* player)
    {
        auto itr = openedAt.find(player->GetGUID());
        Creature* forgemaster = itr != openedAt.end() ? player->GetMap()->GetCreature(itr->second) : nullptr;
        return forgemaster && player->IsWithinDistInMap(forgemaster, NPC_RANGE);
    }

    void Upgrade(Player* player, int32 bag, int32 slot, uint32 entry, uint32 target)
    {
        ChatHandler chat(player->GetSession());
        if (!NearForgemaster(player))
        {
            chat.SendSysMessage("Speak to an Upgrade Forgemaster to upgrade your gear.");
            return;
        }
        Item* item = PieceAt(player, bag, slot, entry);
        Optional<Heroic> heroic = item ? HeroicOf(entry) : std::nullopt;
        if (!item || !heroic || item->IsInTrade())
        {
            chat.SendSysMessage("|cffff2020That piece is no longer there.|r");
            return;
        }
        ItemTemplate const* proto = sObjectMgr->GetItemTemplate(EntryOf(heroic->index, target));
        if (target <= heroic->rank || target > DungeonGear::UPGRADE_RANKS || !proto)
            return;
        uint32 const cost = Cost(heroic->rank, target);
        if (player->GetItemCount(ITEM_EMBLEM_OF_HEROISM) < cost)
        {
            chat.PSendSysMessage("|cffff2020You need {} Emblems of Heroism for that.|r", cost);
            return;
        }
        player->DestroyItemCount(ITEM_EMBLEM_OF_HEROISM, cost, true);
        Reforge(player, item, proto->ItemId, *proto);
        chat.PSendSysMessage("|cffa335ee[{}]|r is now |cff1eff00Heroic Dungeon {}/{}|r (item level {}).", proto->Name1,
            target, DungeonGear::UPGRADE_RANKS, proto->ItemLevel);
        SendAddon(player, Acore::StringFormat("U,{}", proto->ItemId));
        SendState(player);
        SendPreview(player, item);
    }

    // A heroic dungeon (not the Firepit's), as heroic_dungeons.cpp counts them.
    bool IsHeroicDungeon(Map const* map)
    {
        return map && map->IsDungeon() && !map->IsRaid() && map->IsHeroic() && map->GetInstanceId()
            && !Firepit::IsMap(map->GetId());
    }

    bool IsBoss(Creature const* creature)
    {
        if (creature->IsSummon() || creature->IsControlledByPlayer())
            return false;
        if (creature->IsDungeonBoss() || creature->GetCreatureTemplate()->rank == CREATURE_ELITE_WORLDBOSS)
            return true;
        return creature->GetScriptName().rfind("boss_", 0) == 0;
    }

    // The dungeon's last boss: the kill that finishes it for the dungeon finder (instance_encounters'
    // lastEncounterDungeon), on the map's difficulty or its normal one.
    bool IsFinalBoss(Creature const* creature)
    {
        Map const* map = creature->GetMap();
        for (Difficulty difficulty : { map->GetDifficulty(), DUNGEON_DIFFICULTY_NORMAL })
            if (DungeonEncounterList const* encounters = sObjectMgr->GetDungeonEncounterList(map->GetId(), difficulty))
                for (DungeonEncounter const* encounter : *encounters)
                    if (encounter->lastEncounterDungeon && encounter->creditType == ENCOUNTER_CREDIT_KILL_CREATURE
                        && encounter->creditEntry == creature->GetEntry())
                        return true;
        return false;
    }
}

// Every heroic boss's death: Emblems of Heroism for each Hero in the dungeon (game masters aside).
class titan_heroic_emblems : public UnitScript
{
public:
    titan_heroic_emblems() : UnitScript("titan_heroic_emblems", true, { UNITHOOK_ON_UNIT_DEATH }) { }

    void OnUnitDeath(Unit* unit, Unit* /*killer*/) override
    {
        Creature* creature = unit->ToCreature();
        if (!creature || !IsHeroicDungeon(creature->GetMap()) || !IsBoss(creature)
            || creature->CustomData.Get<Emblemed>("titan_heroic_emblems"))
            return;
        creature->CustomData.GetDefault<Emblemed>("titan_heroic_emblems");
        bool const final = IsFinalBoss(creature);
        uint32 const emblems = final ? FINAL_BOSS_EMBLEMS : BOSS_EMBLEMS;
        for (auto const& ref : creature->GetMap()->GetPlayers())
        {
            Player* player = ref.GetSource();
            if (!player || player->IsGameMaster())
                continue;
            if (!player->AddItem(ITEM_EMBLEM_OF_HEROISM, emblems))
                ChatHandler(player->GetSession()).SendSysMessage(
                    "|cffff2020Your bags are full: no room for your Emblems of Heroism.|r");
            else if (final)
                ChatHandler(player->GetSession()).PSendSysMessage("|cffa335eeHeroic dungeon complete:|r {} Emblems "
                    "of Heroism. Upgrade your Heroic gear with an Upgrade Forgemaster in any capital.", emblems);
        }
    }

private:
    struct Emblemed : DataMap::Base { };
};

// Talking to the Forgemaster opens the Item Upgrade window instead of a menu.
class npc_titan_upgrade_forgemaster : public CreatureScript
{
public:
    npc_titan_upgrade_forgemaster() : CreatureScript("npc_titan_upgrade_forgemaster") { }

    bool OnGossipHello(Player* player, Creature* creature) override
    {
        CloseGossipMenuFor(player);
        openedAt[player->GetGUID()] = creature->GetGUID();
        SendState(player);
        SendAddon(player, "O");
        return true;
    }
};

class titan_heroic_upgrades : public PlayerScript
{
public:
    titan_heroic_upgrades() : PlayerScript("titan_heroic_upgrades", {
        PLAYERHOOK_ON_LOGOUT,
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT
    }) { }

    // Requests from the window: whispers to oneself in the addon language with our prefix, never delivered.
    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        std::string_view request = std::string_view(msg).substr(prefix.size());
        std::vector<std::string_view> parts = Acore::Tokenize(request, ',', false);
        if (parts.size() < 4)
            return false;
        Optional<int32> bag = Acore::StringTo<int32>(parts[1]);
        Optional<int32> slot = Acore::StringTo<int32>(parts[2]);
        Optional<uint32> entry = Acore::StringTo<uint32>(parts[3]);
        if (!bag || !slot || !entry)
            return false;
        if (parts[0] == "PV" && parts.size() == 4)
        {
            if (Item* item = PieceAt(player, *bag, *slot, *entry))
                SendPreview(player, item);
        }
        else if (parts[0] == "UP" && parts.size() == 5)
        {
            if (Optional<uint32> rank = Acore::StringTo<uint32>(parts[4]))
                Upgrade(player, *bag, *slot, *entry, *rank);
        }
        return false;
    }

    void OnPlayerLogout(Player* player) override
    {
        openedAt.erase(player->GetGUID());
    }
};

void AddSC_heroic_upgrades()
{
    new titan_heroic_emblems();
    new npc_titan_upgrade_forgemaster();
    new titan_heroic_upgrades();
}
