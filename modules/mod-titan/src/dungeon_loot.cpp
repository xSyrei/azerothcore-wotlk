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
#include "scaled_gear.h"
#include "DBCStores.h"
#include "Item.h"
#include "ItemEnchantmentMgr.h"
#include "Log.h"
#include "LootMgr.h"
#include "Creature.h"
#include "Map.h"
#include "ObjectAccessor.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "Random.h"
#include "ScriptMgr.h"
#include <algorithm>
#include <cmath>
#include <unordered_map>
#include <vector>

// Dungeon drops at the party's level. Dungeons scale their creatures to the lowest player's level
// (dungeon_scaling.cpp), and their loot follows:
// - a dungeon's own items (Dungeon Scaled gear: tools/scaling/dungeon_gear.py lists them, dungeon_gear.h) drop as
//   their copy at that level, up or down (at its own level too): the same item at the level's item level
//   (LEVEL_ITEM_LEVEL over it, a green's there, as Leveling Scaled gear's) plus DUNGEON_ITEM_LEVELS, its stats,
//   armor, weapon damage and block scaled from its own item level to that one. The copies are made at start-up
//   (one per item and level, 1-60);
// - any other piece (the world's random greens) that asks for a higher level than that is swapped for a Leveling
//   Scaled piece (scaled_gear.h, the Smoldering Adventurer's Cache's pool) of the same slot and armor or weapon type
//   at that level (EMBER_CHANCE of the time; else it is taken out), with a random suffix as its template gives. A
//   piece with no such match (a relic, a thrown weapon, a shirt) stays as it is;
// - every boss gives at least one piece of gear: with none in its loot, its own table is rolled again (its dungeon's
//   items first) until one comes, then made as above;
// - at level 60 a dungeon's own items drop as their level 60 copies of a second block (DungeonGear::CAP_FIRST): item
//   level NORMAL_CAP_ITEM_LEVEL (95) in a normal dungeon, and from a heroic dungeon's boss HEROIC_ITEM_LEVEL (120),
//   always Epic (its trash still the normal ones). A heroic copy upgrades with Emblems of Heroism (heroic_upgrades.cpp)
//   to a third block's copies, UPGRADE_ITEM_LEVELS item levels a rank.
namespace
{
    constexpr int32 LEVEL_ITEM_LEVEL = 5;           // a level's own item level over it (tools/scaling/scaled_gear.py)
    constexpr int32 DUNGEON_ITEM_LEVELS = 15;       // what a dungeon's own item is worth over that

    // What a piece is, for the match: the slot (a robe is a chest) and, for armor, its type; for a weapon, its kind
    // (a crossbow is a bow). Cloaks, necks, rings, trinkets and off-hands match whatever their type. 0: no match.
    uint32 Kind(ItemTemplate const* proto)
    {
        if (proto->Class == ITEM_CLASS_WEAPON)
        {
            uint32 subClass = proto->SubClass == ITEM_SUBCLASS_WEAPON_CROSSBOW ? ITEM_SUBCLASS_WEAPON_BOW
                : proto->SubClass;
            return 0x10000 | subClass;
        }
        if (proto->Class != ITEM_CLASS_ARMOR)
            return 0;
        uint32 slot = proto->InventoryType == INVTYPE_ROBE ? INVTYPE_CHEST : proto->InventoryType;
        switch (slot)
        {
            case INVTYPE_CLOAK:
            case INVTYPE_NECK:
            case INVTYPE_FINGER:
            case INVTYPE_TRINKET:
            case INVTYPE_HOLDABLE:
            case INVTYPE_SHIELD:
                return slot << 8;
            default:
                break;
        }
        if (proto->SubClass < ITEM_SUBCLASS_ARMOR_CLOTH || proto->SubClass > ITEM_SUBCLASS_ARMOR_PLATE)
            return 0;
        return (slot << 8) | proto->SubClass;
    }

    // The Leveling Scaled pieces by kind (their level 1 template's). Built on first use.
    std::unordered_map<uint32, std::vector<ScaledGear::Item const*>> const& Pool()
    {
        static std::unordered_map<uint32, std::vector<ScaledGear::Item const*>> const pool = []
        {
            std::unordered_map<uint32, std::vector<ScaledGear::Item const*>> items;
            for (ScaledGear::Item const& scaled : ScaledGear::ITEMS)
                if (ItemTemplate const* proto = sObjectMgr->GetItemTemplate(scaled.First))
                    if (uint32 kind = Kind(proto))
                        items[kind].push_back(&scaled);
            return items;
        }();
        return pool;
    }

    // Dungeon Scaled gear: each listed item's index (its copies' entries).
    std::unordered_map<uint32, uint32> const& DungeonIndex()
    {
        static std::unordered_map<uint32, uint32> const index = []
        {
            std::unordered_map<uint32, uint32> items;
            for (uint32 i = 0; i < std::size(DungeonGear::ITEMS); ++i)
                items.emplace(DungeonGear::ITEMS[i], i);
            return items;
        }();
        return index;
    }

    // A quality's stat budget at an item level (RandPropPoints.dbc, the head and chest's: every slot's is the same
    // share of it).
    float Budget(uint32 itemLevel, uint32 quality)
    {
        RandomPropertiesPointsEntry const* points = sRandomPropertiesPointsStore.LookupEntry(itemLevel);
        if (!points)
            return 0.0f;
        switch (quality)
        {
            case ITEM_QUALITY_EPIC: return float(points->EpicPropertiesPoints[0]);
            case ITEM_QUALITY_RARE: return float(points->RarePropertiesPoints[0]);
            default: return float(points->UncommonPropertiesPoints[0]);
        }
    }

    int32 Scaled(int32 value, float ratio)
    {
        if (!value)
            return 0;
        int32 scaled = int32(std::lround(value * ratio));
        return value > 0 ? std::max(1, scaled) : std::min(-1, scaled);
    }

    // An item's copy: required level the level, item level as given (else the level's plus DUNGEON_ITEM_LEVELS), its
    // quality as given (else its own), stats and block by the stat budget's ratio (the new quality's at the new item
    // level over its own), armor and damage by the item level's (as tools/squish/squish.py does).
    ItemTemplate DungeonCopy(ItemTemplate const& proto, uint32 entry, uint32 level, uint32 itemLevel = 0,
        uint32 quality = 0)
    {
        ItemTemplate copy = proto;
        if (!itemLevel)
            itemLevel = uint32(int32(level) + LEVEL_ITEM_LEVEL + DUNGEON_ITEM_LEVELS);
        if (!quality)
            quality = proto.Quality;
        float levelRatio = proto.ItemLevel ? float(itemLevel) / float(proto.ItemLevel) : 1.0f;
        float own = Budget(proto.ItemLevel, proto.Quality);
        float statRatio = own > 0.0f ? Budget(itemLevel, quality) / own : levelRatio;
        if (statRatio <= 0.0f)
            statRatio = levelRatio;
        copy.ItemId = entry;
        copy.ItemLevel = itemLevel;
        copy.RequiredLevel = level;
        copy.Quality = quality;
        for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
            copy.ItemStat[i].ItemStatValue = Scaled(proto.ItemStat[i].ItemStatValue, statRatio);
        for (uint32 i = 0; i < MAX_ITEM_PROTO_DAMAGES; ++i)
        {
            copy.Damage[i].DamageMin = proto.Damage[i].DamageMin * levelRatio;
            copy.Damage[i].DamageMax = proto.Damage[i].DamageMax * levelRatio;
        }
        copy.Armor = uint32(std::max<int32>(0, Scaled(int32(proto.Armor), levelRatio)));
        copy.Block = uint32(std::max<int32>(0, Scaled(int32(proto.Block), statRatio)));
        copy.SellPrice = uint32(std::lround(proto.SellPrice * statRatio));
        copy.BuyPrice = int32(std::lround(proto.BuyPrice * statRatio));
        return copy;
    }

    // A world piece above the party's level becomes Leveling Scaled gear this share of the time; else it is taken
    // out (they came from every dungeon pack). A boss's guaranteed piece always does.
    constexpr int32 EMBER_CHANCE = 30;
    constexpr uint32 BOSS_ROLLS = 30;               // tries at a boss's table for a piece of gear

    // Gear: weapons and armor that go on, uncommon to epic.
    bool IsGear(uint32 itemId)
    {
        ItemTemplate const* proto = sObjectMgr->GetItemTemplate(itemId);
        return proto && (proto->Class == ITEM_CLASS_WEAPON || proto->Class == ITEM_CLASS_ARMOR)
            && proto->InventoryType != INVTYPE_NON_EQUIP && proto->Quality >= ITEM_QUALITY_UNCOMMON
            && proto->Quality <= ITEM_QUALITY_EPIC;
    }

    // A dungeon boss (as dungeon_scaling.cpp counts them): an encounter's, a boss by rank, or one by its script.
    bool IsBoss(Creature const* creature)
    {
        if (!creature)
            return false;
        if (creature->IsDungeonBoss() || creature->GetCreatureTemplate()->rank == CREATURE_ELITE_WORLDBOSS)
            return true;
        return creature->GetScriptName().rfind("boss_", 0) == 0;
    }

    void Renew(LootItem& item, uint32 entry)
    {
        item.itemid = entry;
        item.randomPropertyId = Item::GenerateItemRandomPropertyId(entry);
        item.randomSuffix = GenerateEnchSuffixFactor(entry);
    }

    // A piece for the party's level: a dungeon's own item its copy (at level 60 its level 60 copy of the kind: a
    // heroic boss's or a normal one); a world piece above that level Leveling Scaled gear, EMBER_CHANCE of the time
    // (always: keep). False: take it out.
    bool Convert(LootItem& item, uint8 level, bool keep, bool heroicBoss)
    {
        ItemTemplate const* proto = sObjectMgr->GetItemTemplate(item.itemid);
        if (!proto)
            return true;
        auto own = DungeonIndex().find(item.itemid);
        if (own != DungeonIndex().end())
        {
            uint32 entry = level >= DungeonGear::LEVELS
                ? DungeonGear::CAP_FIRST + own->second * DungeonGear::CAP_KINDS
                    + (heroicBoss ? DungeonGear::CAP_HEROIC : DungeonGear::CAP_NORMAL)
                : DungeonGear::FIRST + own->second * DungeonGear::LEVELS + std::max<uint32>(level, 1) - 1;
            if (sObjectMgr->GetItemTemplate(entry))
                Renew(item, entry);
            return true;
        }
        if (proto->RequiredLevel <= level)
            return true;
        uint32 kind = Kind(proto);
        auto pieces = kind ? Pool().find(kind) : Pool().end();
        if (pieces == Pool().end() || pieces->second.empty())
            return true;
        if (!keep && !roll_chance_i(EMBER_CHANCE))
            return false;
        ScaledGear::Item const* scaled = pieces->second[urand(0, uint32(pieces->second.size()) - 1)];
        uint32 entry = ScaledGear::Entry(*scaled, level);
        if (sObjectMgr->GetItemTemplate(entry))
            Renew(item, entry);
        return true;
    }

    // The level the dungeon is at: its lowest player's (game masters aside), as dungeon_scaling.cpp scales it.
    uint8 PartyLevel(Map* map, Player const* owner)
    {
        uint8 lowest = 0;
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (!player->IsGameMaster() && (!lowest || player->GetLevel() < lowest))
                    lowest = player->GetLevel();
        return lowest ? lowest : owner->GetLevel();
    }
}

class titan_dungeon_loot : public MiscScript
{
public:
    titan_dungeon_loot() : MiscScript("titan_dungeon_loot", { MISCHOOK_ON_AFTER_LOOT_TEMPLATE_PROCESS }) { }

    void OnAfterLootTemplateProcess(Loot* loot, LootTemplate const* tab, LootStore const& store, Player* lootOwner,
        bool /*personal*/, bool /*noEmptyError*/, uint16 lootMode) override
    {
        if (!loot || !lootOwner || (&store != &LootTemplates_Creature && &store != &LootTemplates_Gameobject))
            return;
        Map* map = lootOwner->GetMap();
        if (!map || !map->IsDungeon())
            return;

        uint8 level = PartyLevel(map, lootOwner);
        Creature* boss = &store == &LootTemplates_Creature
            ? ObjectAccessor::GetCreature(*lootOwner, loot->sourceWorldObjectGUID) : nullptr;
        bool heroicBoss = map->IsHeroic() && IsBoss(boss);
        // Each piece made Dungeon Scaled, Leveling Scaled (EMBER_CHANCE of the time), or taken out.
        for (std::size_t i = 0; i < loot->items.size();)
        {
            if (Convert(loot->items[i], level, false, heroicBoss))
            {
                ++i;
                continue;
            }
            loot->items.erase(loot->items.begin() + i);
            if (loot->unlootedCount)
                --loot->unlootedCount;
        }

        // A boss always gives a piece: its own table rolled again (its dungeon's items first) until one comes.
        if (!tab || !IsBoss(boss) || std::any_of(loot->items.begin(), loot->items.end(),
                [](LootItem const& item) { return IsGear(item.itemid); }))
            return;
        for (uint32 attempt = 0; attempt < BOSS_ROLLS; ++attempt)
        {
            Loot roll;
            tab->Process(roll, store, lootMode, lootOwner);
            uint32 pick = 0;
            for (LootItem const& item : roll.items)
                if (IsGear(item.itemid) && (!pick || DungeonIndex().count(item.itemid)))
                    pick = item.itemid;
            if (!pick)
                continue;
            loot->AddItem(LootStoreItem(pick, 0, 100.0f, false, LOOT_MODE_DEFAULT, 0, 1, 1));
            for (LootItem& item : loot->items)
                if (item.itemid == pick)
                    Convert(item, level, true, heroicBoss);
            return;
        }
    }
};

// Dungeon Scaled gear's copies, made once the item templates are loaded (before any player's items are).
class titan_dungeon_gear : public WorldScript
{
public:
    titan_dungeon_gear() : WorldScript("titan_dungeon_gear", { WORLDHOOK_ON_BEFORE_WORLD_INITIALIZED }) { }

    void OnBeforeWorldInitialized() override
    {
        std::vector<ItemTemplate> copies;
        copies.reserve(std::size(DungeonGear::ITEMS)
            * (DungeonGear::LEVELS + DungeonGear::CAP_KINDS + DungeonGear::UPGRADE_RANKS));
        uint32 missing = 0;
        for (uint32 i = 0; i < std::size(DungeonGear::ITEMS); ++i)
        {
            ItemTemplate const* proto = sObjectMgr->GetItemTemplate(DungeonGear::ITEMS[i]);
            if (!proto)
            {
                ++missing;
                continue;
            }
            for (uint32 level = 1; level <= DungeonGear::LEVELS; ++level)
                copies.push_back(DungeonCopy(*proto, DungeonGear::FIRST + i * DungeonGear::LEVELS + level - 1, level));
            uint32 const cap = DungeonGear::CAP_FIRST + i * DungeonGear::CAP_KINDS;
            copies.push_back(DungeonCopy(*proto, cap + DungeonGear::CAP_NORMAL, DungeonGear::LEVELS,
                DungeonGear::NORMAL_CAP_ITEM_LEVEL));
            copies.push_back(DungeonCopy(*proto, cap + DungeonGear::CAP_HEROIC, DungeonGear::LEVELS,
                DungeonGear::HEROIC_ITEM_LEVEL, ITEM_QUALITY_EPIC));
            // Its upgrades (heroic_upgrades.cpp): rank by rank UPGRADE_ITEM_LEVELS over the heroic copy.
            for (uint32 rank = 1; rank <= DungeonGear::UPGRADE_RANKS; ++rank)
                copies.push_back(DungeonCopy(*proto, DungeonGear::UPGRADE_FIRST + i * DungeonGear::UPGRADE_RANKS
                    + rank - 1, DungeonGear::LEVELS, DungeonGear::HEROIC_ITEM_LEVEL
                    + rank * DungeonGear::UPGRADE_ITEM_LEVELS, ITEM_QUALITY_EPIC));
        }
        sObjectMgr->AddItemTemplates(copies);
        LOG_INFO("module", "mod-titan: {} Dungeon Scaled items ({} copies; {} not in item_template)",
            std::size(DungeonGear::ITEMS) - missing, copies.size(), missing);
    }
};

// A random dungeon piece of the quality (a rare's if there is none) as its copy at the level: its item entry, 0 if
// none (the Firepit's spoils).
uint32 DungeonLoot::RandomPiece(uint8 level, uint32 quality)
{
    static std::unordered_map<uint32, std::vector<uint32>> const byQuality = []
    {
        std::unordered_map<uint32, std::vector<uint32>> pieces;
        for (uint32 i = 0; i < std::size(DungeonGear::ITEMS); ++i)
            if (ItemTemplate const* proto = sObjectMgr->GetItemTemplate(DungeonGear::ITEMS[i]))
                if (IsGear(proto->ItemId))
                    pieces[proto->Quality].push_back(i);
        return pieces;
    }();
    auto pieces = byQuality.find(quality);
    if (pieces == byQuality.end() || pieces->second.empty())
        pieces = byQuality.find(ITEM_QUALITY_RARE);
    if (pieces == byQuality.end() || pieces->second.empty())
        return 0;
    uint32 index = pieces->second[urand(0, uint32(pieces->second.size()) - 1)];
    uint32 entry = DungeonGear::FIRST + index * DungeonGear::LEVELS
        + std::clamp<uint32>(level, 1, DungeonGear::LEVELS) - 1;
    return sObjectMgr->GetItemTemplate(entry) ? entry : 0;
}

void AddSC_dungeon_loot()
{
    new titan_dungeon_loot();
    new titan_dungeon_gear();
}
