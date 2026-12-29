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
#include "DatabaseEnv.h"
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
#include "SpellInfo.h"
#include "SpellMgr.h"
#include <algorithm>
#include <cmath>
#include <unordered_map>
#include <unordered_set>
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
// - every boss gives at least one of its dungeon's own items (a world drop from the shared tables does not count):
//   with none in its loot, its own table is rolled again until one comes, then made as above (a boss with none of
//   its own: any piece of gear);
// - at level 60 a dungeon's own items drop as their level 60 copies of a second block (DungeonGear::CAP_FIRST): item
//   level NORMAL_CAP_ITEM_LEVEL (95) in a normal dungeon, and from a heroic dungeon's boss HEROIC_ITEM_LEVEL (120),
//   always Epic (its trash still the normal ones). A heroic copy upgrades with Emblems of Heroism (heroic_upgrades.cpp)
//   to a third block's copies, rising to UPGRADE_TOP_ITEM_LEVEL (150) at the last rank;
// - the world's BoEs that drop in dungeons (the greens, blues and purples: DungeonGear::BOES) drop as their copy at
//   that level, a fourth block's: an uncommon's at BOE_ITEM_LEVELS[0] over the level's item level (every
//   GREEN_STEP levels: the step's at or under the level; under the first step, as any world piece), a rare's
//   BOE_ITEM_LEVELS[1], an epic's BOE_ITEM_LEVELS[2] and Epic's budget, better than anything else at its level. At
//   level 60 their own item levels (BOE_CAP_ITEM_LEVELS). A random property (a Classic green's "of the Bear": fixed
//   amounts) becomes a Leveling Scaled suffix of its kind, scaled by the copy's item level.
// Every copy's steady "Equip:" spells (spell power, attack power, mana per 5 sec, a rating, block value, ...: fixed
// amounts that never followed the item level) become the stats they give (EquipStats), scaled with the rest.
namespace
{
    constexpr int32 LEVEL_ITEM_LEVEL = 5;           // a level's own item level over it (tools/scaling/scaled_gear.py)
    constexpr int32 DUNGEON_ITEM_LEVELS = 15;       // what a dungeon's own item is worth over that
    // A dungeon BoE's over the level's item level by its quality (uncommon, rare, epic), and at level 60.
    constexpr int32 BOE_ITEM_LEVELS[] = { 10, 20, 35 };
    constexpr uint32 BOE_CAP_ITEM_LEVELS[] = { 85, 95, 110 };
    // Leveling Scaled gear's suffix group (tools/scaling/scaled_gear.py SUFFIX_GROUP): a random property's copy's.
    constexpr uint32 SCALED_SUFFIX_GROUP = 9110;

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

    // The dungeons' BoEs: each listed item's index (its copies' entries).
    std::unordered_map<uint32, uint32> const& BoeIndex()
    {
        static std::unordered_map<uint32, uint32> const index = []
        {
            std::unordered_map<uint32, uint32> items;
            for (uint32 i = 0; i < std::size(DungeonGear::BOES); ++i)
                items.emplace(DungeonGear::BOES[i], i);
            return items;
        }();
        return index;
    }

    // A dungeon BoE's copy for the level (an uncommon's: the step's at or under it), 0 if none (an uncommon under
    // the first step); and its item level.
    uint32 BoeLevel(uint32 quality, uint32 level)
    {
        level = std::min<uint32>(level, DungeonGear::LEVELS);
        if (quality <= ITEM_QUALITY_UNCOMMON)
            return level - level % DungeonGear::GREEN_STEP;
        return level;
    }

    uint32 BoeItemLevel(uint32 quality, uint32 level)
    {
        uint32 const rank = std::clamp<uint32>(quality, ITEM_QUALITY_UNCOMMON, ITEM_QUALITY_EPIC)
            - ITEM_QUALITY_UNCOMMON;
        if (level >= DungeonGear::LEVELS)
            return BOE_CAP_ITEM_LEVELS[rank];
        return uint32(int32(level) + LEVEL_ITEM_LEVEL + BOE_ITEM_LEVELS[rank]);
    }

    uint32 BoeEntry(uint32 index, uint32 level)
    {
        return level ? DungeonGear::BOE_FIRST + index * DungeonGear::LEVELS + level - 1 : 0;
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

    // The item stat a rating aura's ratings (SPELL_AURA_MOD_RATING's mask of CombatRating) are, 0 if none: one
    // rating its own, a few of a kind (hit, crit, haste, resilience) the kind's.
    uint32 RatingStat(uint32 mask)
    {
        auto within = [mask](uint32 first, uint32 last)
        {
            uint32 const kind = ((1u << (last + 1)) - 1) & ~((1u << first) - 1);
            return mask && !(mask & ~kind);
        };
        for (uint32 rating = CR_DEFENSE_SKILL; rating <= CR_CRIT_SPELL; ++rating)
            if (mask == 1u << rating)
                return ITEM_MOD_DEFENSE_SKILL_RATING + rating - CR_DEFENSE_SKILL;
        if (within(CR_HIT_MELEE, CR_HIT_SPELL))
            return ITEM_MOD_HIT_RATING;
        if (within(CR_CRIT_MELEE, CR_CRIT_SPELL))
            return ITEM_MOD_CRIT_RATING;
        if (within(CR_HIT_TAKEN_MELEE, CR_CRIT_TAKEN_SPELL))
            return ITEM_MOD_RESILIENCE_RATING;
        if (within(CR_HASTE_MELEE, CR_HASTE_SPELL))
            return ITEM_MOD_HASTE_RATING;
        if (mask == 1u << CR_EXPERTISE)
            return ITEM_MOD_EXPERTISE_RATING;
        if (mask == 1u << CR_ARMOR_PENETRATION)
            return ITEM_MOD_ARMOR_PENETRATION_RATING;
        return 0;
    }

    // An on-equip spell's steady stats as item stats (type, amount), empty if it is anything else (a proc, a
    // school's damage, a resistance to a mechanic...). Spell power: its damage or healing, the higher; attack power:
    // melee and ranged alike as the stat gives (ranged alone: ranged attack power).
    std::vector<std::pair<uint32, int32>> EquipStatsOf(uint32 spellId)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        if (!info)
            return {};
        int32 damage = 0, healing = 0, melee = 0, ranged = 0;
        std::vector<std::pair<uint32, int32>> stats;
        for (SpellEffectInfo const& effect : info->GetEffects())
        {
            if (!effect.Effect)
                continue;
            if (effect.Effect != SPELL_EFFECT_APPLY_AURA)
                return {};
            int32 const amount = effect.BasePoints + 1;
            switch (effect.ApplyAuraName)
            {
                case SPELL_AURA_MOD_DAMAGE_DONE:
                    if ((effect.MiscValue & SPELL_SCHOOL_MASK_MAGIC) != SPELL_SCHOOL_MASK_MAGIC)
                        return {};
                    damage = amount;
                    break;
                case SPELL_AURA_MOD_HEALING_DONE:
                    healing = amount;
                    break;
                case SPELL_AURA_MOD_ATTACK_POWER:
                    melee = amount;
                    break;
                case SPELL_AURA_MOD_RANGED_ATTACK_POWER:
                    ranged = amount;
                    break;
                case SPELL_AURA_MOD_POWER_REGEN:
                    if (effect.MiscValue != POWER_MANA)
                        return {};
                    stats.emplace_back(ITEM_MOD_MANA_REGENERATION, amount);
                    break;
                case SPELL_AURA_MOD_RATING:
                    if (uint32 stat = RatingStat(uint32(effect.MiscValue)))
                        stats.emplace_back(stat, amount);
                    else
                        return {};
                    break;
                case SPELL_AURA_MOD_SHIELD_BLOCKVALUE:
                    stats.emplace_back(ITEM_MOD_BLOCK_VALUE, amount);
                    break;
                case SPELL_AURA_MOD_HEALTH_REGEN_IN_COMBAT:
                    stats.emplace_back(ITEM_MOD_HEALTH_REGEN, amount);
                    break;
                case SPELL_AURA_MOD_TARGET_RESISTANCE:
                    if ((effect.MiscValue & SPELL_SCHOOL_MASK_SPELL) != SPELL_SCHOOL_MASK_SPELL || amount >= 0)
                        return {};
                    stats.emplace_back(ITEM_MOD_SPELL_PENETRATION, -amount);
                    break;
                default:
                    return {};
            }
        }
        if (damage || healing)
            stats.emplace_back(ITEM_MOD_SPELL_POWER, std::max(damage, healing));
        if (melee)
            stats.emplace_back(ITEM_MOD_ATTACK_POWER, std::max(melee, ranged));
        else if (ranged)
            stats.emplace_back(ITEM_MOD_RANGED_ATTACK_POWER, ranged);
        for (auto const& stat : stats)
            if (stat.second <= 0)
                return {};
        return stats;
    }

    // The item's steady on-equip spells made the stats they give, times ratio (on its free stat slots; a stat it has
    // already grows), so they scale as its stats do. A spell that does anything else, or with no room left, stays.
    void EquipStats(ItemTemplate& item, float ratio = 1.0f)
    {
        for (_Spell& spell : item.Spells)
        {
            if (!spell.SpellId || spell.SpellTrigger != ITEM_SPELLTRIGGER_ON_EQUIP)
                continue;
            auto stats = EquipStatsOf(spell.SpellId);
            if (stats.empty())
                continue;
            ItemTemplate grown = item;
            bool room = true;
            for (auto const& [type, value] : stats)
            {
                _ItemStat* slot = nullptr;
                for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS && !slot; ++i)
                    if (i < grown.StatsCount && grown.ItemStat[i].ItemStatType == type)
                        slot = &grown.ItemStat[i];
                int32 const amount = Scaled(value, ratio);
                if (slot)
                    slot->ItemStatValue += amount;
                else if (grown.StatsCount < MAX_ITEM_PROTO_STATS)
                    grown.ItemStat[grown.StatsCount++] = { type, amount };
                else
                    room = false;
            }
            if (!room)
                continue;
            for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
                item.ItemStat[i] = grown.ItemStat[i];
            item.StatsCount = grown.StatsCount;
            spell = _Spell();
        }
    }

    // A slot's stat budget at an item level and quality (RandPropPoints.dbc: its column for the slot, as
    // GenerateEnchSuffixFactor reads it), 0 for slots with none.
    float SlotBudget(uint32 itemLevel, uint32 quality, uint32 inventoryType)
    {
        uint32 column;
        switch (inventoryType)
        {
            case INVTYPE_HEAD: case INVTYPE_BODY: case INVTYPE_CHEST: case INVTYPE_LEGS: case INVTYPE_2HWEAPON:
            case INVTYPE_ROBE:
                column = 0;
                break;
            case INVTYPE_SHOULDERS: case INVTYPE_WAIST: case INVTYPE_FEET: case INVTYPE_HANDS: case INVTYPE_TRINKET:
                column = 1;
                break;
            case INVTYPE_NECK: case INVTYPE_WRISTS: case INVTYPE_FINGER: case INVTYPE_SHIELD: case INVTYPE_CLOAK:
            case INVTYPE_HOLDABLE:
                column = 2;
                break;
            case INVTYPE_WEAPON: case INVTYPE_WEAPONMAINHAND: case INVTYPE_WEAPONOFFHAND:
                column = 3;
                break;
            case INVTYPE_RANGED: case INVTYPE_THROWN: case INVTYPE_RANGEDRIGHT:
                column = 4;
                break;
            default:
                return 0.0f;
        }
        RandomPropertiesPointsEntry const* points = sRandomPropertiesPointsStore.LookupEntry(std::min(itemLevel, 299u));
        if (!points)
            return 0.0f;
        switch (quality)
        {
            case ITEM_QUALITY_EPIC: return float(points->EpicPropertiesPoints[column]);
            case ITEM_QUALITY_RARE: return float(points->RarePropertiesPoints[column]);
            default: return float(points->UncommonPropertiesPoints[column]);
        }
    }

    // What a stat point costs of the budget (Blizzard's itemization weights): attack power half a point, spell power
    // 0.86, mana or health regeneration 2.5, ...; the primary stats and ratings 1.
    float StatCost(uint32 type)
    {
        switch (type)
        {
            case ITEM_MOD_ATTACK_POWER: case ITEM_MOD_RANGED_ATTACK_POWER: return 0.5f;
            case ITEM_MOD_SPELL_POWER: return 0.86f;
            case ITEM_MOD_MANA_REGENERATION: case ITEM_MOD_HEALTH_REGEN: return 2.5f;
            case ITEM_MOD_SPELL_PENETRATION: return 0.8f;
            case ITEM_MOD_BLOCK_VALUE: return 0.65f;
            default: return 1.0f;
        }
    }

    // The budget an item's stats and resistances spend: their costs summed as Blizzard's budget sums them (each to
    // the power 1.5, the total to the power 2/3).
    float Spent(ItemTemplate const& item)
    {
        float sum = 0.0f;
        for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
            if (item.ItemStat[i].ItemStatValue > 0)
                sum += std::pow(item.ItemStat[i].ItemStatValue * StatCost(item.ItemStat[i].ItemStatType), 1.5f);
        for (int32 resistance : { item.HolyRes, item.FireRes, item.NatureRes, item.FrostRes, item.ShadowRes,
                 item.ArcaneRes })
            if (resistance > 0)
                sum += std::pow(float(resistance), 1.5f);
        return std::pow(sum, 2.0f / 3.0f);
    }

    // The Burning Crusade's and Wrath's items (the squish's, titan_squish_item_original): their caster weapons carry
    // spell power far past their slot's budget (Wrath's one-handers five times it, Singing Dagger's 233 at item level
    // 170), on top of the weapon's own damage. Such an item's stats (and its copies') spend at most so many times
    // its slot's budget: a one-hander Classic's caster one-handers' (WEAPON_SPEND), a two-hander or ranged
    // TWO_HAND_SPEND, anything else OTHER_SPEND (Classic's own: 2.8, 1.3 and 1.15 at the three quarters mark).
    constexpr float WEAPON_SPEND = 2.5f, TWO_HAND_SPEND = 1.5f, OTHER_SPEND = 1.3f;
    std::unordered_set<uint32> squishedItems;

    void CapSpend(ItemTemplate& item)
    {
        float most;
        switch (item.InventoryType)
        {
            case INVTYPE_WEAPON: case INVTYPE_WEAPONMAINHAND: case INVTYPE_WEAPONOFFHAND:
                most = WEAPON_SPEND;
                break;
            case INVTYPE_2HWEAPON: case INVTYPE_RANGED: case INVTYPE_THROWN: case INVTYPE_RANGEDRIGHT:
                most = TWO_HAND_SPEND;
                break;
            default:
                most = OTHER_SPEND;
                break;
        }
        most *= SlotBudget(item.ItemLevel, item.Quality, item.InventoryType);
        float const spent = Spent(item);
        if (most <= 0.0f || spent <= most)
            return;
        for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
            if (item.ItemStat[i].ItemStatValue > 0)
                item.ItemStat[i].ItemStatValue = std::max(1, Scaled(item.ItemStat[i].ItemStatValue, most / spent));
    }

    // A dungeon's own item's copy, over the plain scaling: one whose stats spend less than its slot's budget at its
    // item level (Naglering: a little stamina and defense, the rest in a thorns aura worth nothing at 60) has them
    // all raised in proportion to spend it whole; then its primary stats (strength, agility, stamina, intellect,
    // spirit) PRIMARY_BOOST more. A piece with no stats at all (its worth in a proc, a resistance) stays.
    constexpr float PRIMARY_BOOST = 1.2f;

    void DungeonBoost(ItemTemplate& copy)
    {
        float const budget = SlotBudget(copy.ItemLevel, copy.Quality, copy.InventoryType);
        float const spent = Spent(copy);
        bool stats = false;
        for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
            stats = stats || copy.ItemStat[i].ItemStatValue > 0;
        if (stats && budget > 0.0f && spent > 0.0f && spent < budget)
            for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
                if (copy.ItemStat[i].ItemStatValue > 0)
                    copy.ItemStat[i].ItemStatValue = Scaled(copy.ItemStat[i].ItemStatValue, budget / spent);
        for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
            switch (copy.ItemStat[i].ItemStatType)
            {
                case ITEM_MOD_AGILITY: case ITEM_MOD_STRENGTH: case ITEM_MOD_INTELLECT: case ITEM_MOD_SPIRIT:
                case ITEM_MOD_STAMINA:
                    if (copy.ItemStat[i].ItemStatValue > 0)
                        copy.ItemStat[i].ItemStatValue = Scaled(copy.ItemStat[i].ItemStatValue, PRIMARY_BOOST);
                    break;
                default:
                    break;
            }
    }

    // An item's copy: required level the level, item level as given (else the level's plus DUNGEON_ITEM_LEVELS), its
    // quality as given (else its own), stats and block by the stat budget's ratio (the new quality's at the new item
    // level over its own), armor and damage by the item level's (as tools/squish/squish.py does).
    ItemTemplate DungeonCopy(ItemTemplate const& original, uint32 entry, uint32 level, uint32 itemLevel = 0,
        uint32 quality = 0)
    {
        ItemTemplate proto = original;
        EquipStats(proto);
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
        if (squishedItems.count(original.ItemId))
            CapSpend(copy);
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
        // A random property's copy: a suffix its kind's Leveling Scaled pieces take (fit for the armor), else any;
        // the base one of that mix, whole (the cache's own are a share of it).
        ItemTemplate const* proto = sObjectMgr->GetItemTemplate(entry);
        if (!proto || proto->RandomSuffix != SCALED_SUFFIX_GROUP || entry < DungeonGear::BOE_FIRST)
            return;
        uint32 kind = Kind(proto);
        auto pieces = kind ? Pool().find(kind) : Pool().end();
        if (pieces == Pool().end() || pieces->second.empty())
            return;
        ScaledGear::Item const* piece = pieces->second.front();
        if (piece->SuffixCount)
            item.randomPropertyId = -int32(piece->Suffixes[urand(0, piece->SuffixCount - 1)]
                - ScaledGear::CACHE_SUFFIX_OFFSET);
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
        auto boe = BoeIndex().find(item.itemid);
        if (boe != BoeIndex().end())
        {
            uint32 entry = BoeEntry(boe->second, BoeLevel(proto->Quality, level));
            if (entry && sObjectMgr->GetItemTemplate(entry))
            {
                Renew(item, entry);
                return true;
            }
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

// Blizzard's badges and emblems in a dungeon boss's loot (the Burning Crusade heroics' Badges of Justice, Wrath's
// Emblems of Heroism, Valor, Conquest, Triumph and Frost): taken out. A heroic boss's Emblems of Heroism come from
// heroic_upgrades.cpp alone (titan_heroic_emblems: so many a boss, more for the last), not its loot on top.
static bool StockCurrency(uint32 itemId)
{
    switch (itemId)
    {
        case 29434: case 40752: case 40753: case 45624: case 47241: case 49426:
            return true;
        default:
            return false;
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
        // Each piece made Dungeon Scaled, Leveling Scaled (EMBER_CHANCE of the time), or taken out; whether one of the
        // dungeon's own items came (before its copy renames it).
        bool own = false;
        for (std::size_t i = 0; i < loot->items.size();)
        {
            own = own || DungeonIndex().count(loot->items[i].itemid);
            if (!StockCurrency(loot->items[i].itemid) && Convert(loot->items[i], level, false, heroicBoss))
            {
                ++i;
                continue;
            }
            loot->items.erase(loot->items.begin() + i);
            if (loot->unlootedCount)
                --loot->unlootedCount;
        }

        // A boss always gives one of its own items (a world drop from the shared tables does not count): its table
        // rolled again until one comes. A boss with none of its own gives any piece of gear instead.
        if (!tab || !IsBoss(boss) || own)
            return;
        bool gear = std::any_of(loot->items.begin(), loot->items.end(),
            [](LootItem const& item) { return IsGear(item.itemid); });
        uint32 fallback = 0;
        for (uint32 attempt = 0; attempt < BOSS_ROLLS; ++attempt)
        {
            Loot roll;
            tab->Process(roll, store, lootMode, lootOwner);
            uint32 pick = 0;
            for (LootItem const& item : roll.items)
            {
                if (DungeonIndex().count(item.itemid))
                    pick = item.itemid;
                else if (!fallback && IsGear(item.itemid))
                    fallback = item.itemid;
            }
            if (pick)
            {
                Guarantee(loot, pick, level, heroicBoss);
                return;
            }
        }
        if (!gear && fallback)
            Guarantee(loot, fallback, level, heroicBoss);
    }

private:
    // The boss's guaranteed piece added, made as the rest (kept, a world piece always Leveling Scaled).
    static void Guarantee(Loot* loot, uint32 pick, uint8 level, bool heroicBoss)
    {
        loot->AddItem(LootStoreItem(pick, 0, 100.0f, false, LOOT_MODE_DEFAULT, 0, 1, 1));
        for (LootItem& item : loot->items)
            if (item.itemid == pick)
                Convert(item, level, true, heroicBoss);
    }
};

// Dungeon Scaled gear's copies, made once the item templates are loaded (before any player's items are).
// The level squish (tools/squish/squish.py) scales a Burning Crusade or Wrath item's stats by the stat budget's ratio
// (its new item level's over its own), but its steady "Equip:" spells (most of such an item's spell power, attack
// power and ratings: Victorious Spellblade's 209 spell power at level 53) kept their level 80 amounts. Those become
// the stats they give, by the same ratio (the squish keeps every item's own values in titan_squish_item_original).
static void ScaleSquishedSpells()
{
    if (!WorldDatabase.Query("SHOW TABLES LIKE 'titan_squish_item_original'"))
        return;
    QueryResult result = WorldDatabase.Query("SELECT `entry`, `Quality`, `ItemLevel` FROM `titan_squish_item_original`");
    if (!result)
        return;
    uint32 scaled = 0;
    do
    {
        Field* fields = result->Fetch();
        uint32 const oldLevel = fields[2].Get<uint16>();
        auto* proto = const_cast<ItemTemplate*>(sObjectMgr->GetItemTemplate(fields[0].Get<uint32>()));
        if (!proto || !oldLevel || proto->ItemLevel >= oldLevel)
            continue;
        squishedItems.insert(proto->ItemId);
        uint32 const quality = std::clamp<uint32>(fields[1].Get<uint8>(), ITEM_QUALITY_UNCOMMON, ITEM_QUALITY_EPIC);
        float const own = Budget(std::min(oldLevel, 299u), quality);
        float const now = Budget(std::min(proto->ItemLevel, 299u), quality);
        float const ratio = own > 0.0f && now > 0.0f ? std::min(1.0f, now / own)
            : float(proto->ItemLevel) / float(oldLevel);
        uint32 spells = 0;
        for (_Spell const& spell : proto->Spells)
            spells += spell.SpellId && spell.SpellTrigger == ITEM_SPELLTRIGGER_ON_EQUIP;
        EquipStats(*proto, ratio);
        CapSpend(*proto);
        for (_Spell const& spell : proto->Spells)
            spells -= spell.SpellId && spell.SpellTrigger == ITEM_SPELLTRIGGER_ON_EQUIP;
        scaled += spells ? 1 : 0;
    } while (result->NextRow());
    LOG_INFO("module", "mod-titan: {} squished items' Equip spells made their stats, scaled", scaled);
}

// Classic's single-stat gear (a green with only Stamina, a blue with only Spirit): every such piece, uncommon to
// epic, gets a second stat, in place at start-up (so its dungeon copies have it too). Not the squished Burning
// Crusade's and Wrath's (squishedItems) nor the module's own items. The second stat: Stamina beside a primary stat
// or anything else; Intellect beside Spirit; beside Stamina the piece's own primary (cloth, wands and staves
// Intellect; leather, mail, daggers, fist weapons and ranged Agility; plate, shields and other weapons Strength;
// jewelry, cloaks and held items one of the three by the entry). It comes at SECOND_STAT_SHARE of the first's worth,
// the first kept, and the two then raised together to the slot's whole budget if they spend less.
namespace
{
    constexpr float SECOND_STAT_SHARE = 0.67f;
    constexpr uint32 CLASSIC_LAST_ITEM = 100000;    // the module's own items are above

    uint32 OwnPrimary(ItemTemplate const& item)
    {
        if (item.Class == ITEM_CLASS_WEAPON)
            switch (item.SubClass)
            {
                case ITEM_SUBCLASS_WEAPON_WAND: case ITEM_SUBCLASS_WEAPON_STAFF:
                    return ITEM_MOD_INTELLECT;
                case ITEM_SUBCLASS_WEAPON_DAGGER: case ITEM_SUBCLASS_WEAPON_FIST: case ITEM_SUBCLASS_WEAPON_BOW:
                case ITEM_SUBCLASS_WEAPON_GUN: case ITEM_SUBCLASS_WEAPON_CROSSBOW: case ITEM_SUBCLASS_WEAPON_THROWN:
                    return ITEM_MOD_AGILITY;
                default:
                    return ITEM_MOD_STRENGTH;
            }
        switch (item.SubClass)
        {
            case ITEM_SUBCLASS_ARMOR_CLOTH:
                if (item.InventoryType != INVTYPE_CLOAK)
                    return ITEM_MOD_INTELLECT;
                break;
            case ITEM_SUBCLASS_ARMOR_LEATHER: case ITEM_SUBCLASS_ARMOR_MAIL:
                return ITEM_MOD_AGILITY;
            case ITEM_SUBCLASS_ARMOR_PLATE: case ITEM_SUBCLASS_ARMOR_SHIELD:
                return ITEM_MOD_STRENGTH;
            default:
                break;
        }
        constexpr uint32 ANY[] = { ITEM_MOD_STRENGTH, ITEM_MOD_AGILITY, ITEM_MOD_INTELLECT };
        return ANY[item.ItemId % std::size(ANY)];
    }

    bool SecondStat(ItemTemplate& item)
    {
        if (item.ItemId >= CLASSIC_LAST_ITEM || squishedItems.count(item.ItemId) || !IsGear(item.ItemId)
            || item.InventoryType == INVTYPE_BODY || item.InventoryType == INVTYPE_TABARD)
            return false;
        float const budget = SlotBudget(item.ItemLevel, item.Quality, item.InventoryType);
        if (budget <= 0.0f)
            return false;
        _ItemStat* only = nullptr;
        uint32 count = 0;
        for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
            if (item.ItemStat[i].ItemStatValue > 0)
            {
                ++count;
                only = &item.ItemStat[i];
            }
        if (count != 1 || item.StatsCount >= MAX_ITEM_PROTO_STATS)
            return false;
        uint32 second;
        switch (only->ItemStatType)
        {
            case ITEM_MOD_STAMINA: second = OwnPrimary(item); break;
            case ITEM_MOD_SPIRIT: second = ITEM_MOD_INTELLECT; break;
            default: second = ITEM_MOD_STAMINA; break;
        }
        float const worth = float(only->ItemStatValue) * StatCost(only->ItemStatType);
        int32 const value = std::max(1, int32(std::lround(worth * SECOND_STAT_SHARE / StatCost(second))));
        // Its first free slot (a template's stats can sit anywhere among the ten).
        uint32 slot = 0;
        while (slot < MAX_ITEM_PROTO_STATS && item.ItemStat[slot].ItemStatValue > 0)
            ++slot;
        if (slot >= MAX_ITEM_PROTO_STATS)
            return false;
        item.ItemStat[slot] = { second, value };
        item.StatsCount = std::max(item.StatsCount, slot + 1);
        float const spent = Spent(item);
        if (spent > 0.0f && spent < budget)
            for (uint32 i = 0; i < MAX_ITEM_PROTO_STATS; ++i)
                if (item.ItemStat[i].ItemStatValue > 0)
                    item.ItemStat[i].ItemStatValue = Scaled(item.ItemStat[i].ItemStatValue, budget / spent);
        return true;
    }
}

static void SecondStats()
{
    uint32 given = 0;
    for (auto const& [entry, proto] : *sObjectMgr->GetItemTemplateStore())
        given += SecondStat(const_cast<ItemTemplate&>(proto)) ? 1 : 0;
    LOG_INFO("module", "mod-titan: {} single-stat Classic items given a second stat", given);
}

// The dungeon finder's Satchel of Helpful Goods (the first random dungeon of the day's): its gear at the item level
// of the levels each satchel is for, between the Smoldering Adventurer's Cache's (level + 5) and the dungeons' own
// (level + 20); at the cap SATCHEL_CAP_ITEM_LEVEL, under a normal dungeon's 95. Rescaled in place, as a copy is.
static void ScaleSatchels()
{
    constexpr std::pair<uint32, uint32> SATCHELS[] = {
        { 51999, 30 }, { 52000, 40 }, { 52001, 50 }, { 52002, 65 }, { 52003, 85 } };
    QueryResult result = WorldDatabase.Query("SELECT il.`Entry`, r.`Item` FROM `item_loot_template` il "
        "JOIN `reference_loot_template` r ON r.`Entry` = il.`Reference` WHERE il.`Entry` BETWEEN 51999 AND 52003 "
        "AND il.`Reference` > 0");
    if (!result)
        return;
    std::unordered_map<uint32, uint32> targets;
    do
    {
        Field* fields = result->Fetch();
        for (auto const& [satchel, itemLevel] : SATCHELS)
            if (satchel == fields[0].Get<uint32>())
            {
                uint32& target = targets[fields[1].Get<uint32>()];
                target = std::max(target, itemLevel);
            }
    } while (result->NextRow());
    for (auto const& [entry, itemLevel] : targets)
        if (auto* proto = const_cast<ItemTemplate*>(sObjectMgr->GetItemTemplate(entry)); proto && IsGear(entry))
            *proto = DungeonCopy(*proto, entry, proto->RequiredLevel, itemLevel);
    LOG_INFO("module", "mod-titan: {} Satchel of Helpful Goods pieces rescaled", targets.size());
}

class titan_dungeon_gear : public WorldScript
{
public:
    titan_dungeon_gear() : WorldScript("titan_dungeon_gear", { WORLDHOOK_ON_BEFORE_WORLD_INITIALIZED }) { }

    void OnBeforeWorldInitialized() override
    {
        // First the templates the copies are made from: a squished item's spells as its stats are.
        ScaleSquishedSpells();
        SecondStats();
        ScaleSatchels();
        std::vector<ItemTemplate> copies;
        copies.reserve(std::size(DungeonGear::ITEMS)
            * (DungeonGear::LEVELS + DungeonGear::CAP_KINDS + DungeonGear::UPGRADE_RANKS)
            + std::size(DungeonGear::BOES) * DungeonGear::LEVELS);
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
            // Its upgrades (heroic_upgrades.cpp): rank by rank up to UPGRADE_TOP_ITEM_LEVEL.
            for (uint32 rank = 1; rank <= DungeonGear::UPGRADE_RANKS; ++rank)
                copies.push_back(DungeonCopy(*proto, DungeonGear::UPGRADE_FIRST + i * DungeonGear::UPGRADE_RANKS
                    + rank - 1, DungeonGear::LEVELS, DungeonGear::UpgradeItemLevel(rank), ITEM_QUALITY_EPIC));
        }
        for (ItemTemplate& copy : copies)
            DungeonBoost(copy);
        std::size_t const own = copies.size();
        // The dungeons' BoEs: an uncommon's every GREEN_STEP levels, a rare's or an epic's every level.
        uint32 missingBoes = 0;
        for (uint32 i = 0; i < std::size(DungeonGear::BOES); ++i)
        {
            ItemTemplate const* proto = sObjectMgr->GetItemTemplate(DungeonGear::BOES[i]);
            if (!proto)
            {
                ++missingBoes;
                continue;
            }
            for (uint32 level = 1; level <= DungeonGear::LEVELS; ++level)
            {
                if (BoeLevel(proto->Quality, level) != level)
                    continue;
                ItemTemplate copy = DungeonCopy(*proto, BoeEntry(i, level), level,
                    BoeItemLevel(proto->Quality, level));
                if (copy.RandomProperty)
                {
                    copy.RandomProperty = 0;
                    copy.RandomSuffix = SCALED_SUFFIX_GROUP;
                }
                copies.push_back(std::move(copy));
            }
        }
        sObjectMgr->AddItemTemplates(copies);
        LOG_INFO("module", "mod-titan: {} Dungeon Scaled items ({} copies; {} not in item_template), {} dungeon "
            "BoEs ({} copies; {} not in item_template)", std::size(DungeonGear::ITEMS) - missing, own, missing,
            std::size(DungeonGear::BOES) - missingBoes, copies.size() - own, missingBoes);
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
