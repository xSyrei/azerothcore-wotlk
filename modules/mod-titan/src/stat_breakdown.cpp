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

#include "Chat.h"
#include "DBCStores.h"
#include "Player.h"
#include "PlayerScript.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringFormat.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <array>
#include <map>
#include <string>

// The character window's stat breakdown (client-patch/AddOns/Emberforge_Resources/StatPanel.lua): where each of the
// Hero's bonuses comes from, so a player can see what their talents give without adding them up by hand.
//
// Every aura on the Hero that changes a stat the column shows is counted by its source:
// - talents: a talent's own spell (any rank, a Talent Card's too) or a spell a talent teaches;
// - runes: Emberforge's own passive spells (90000 on: the Legendary Runes, their options, the Hero's own bonuses);
// - gear: an aura an item gives (its Equip: spells, enchants, gems, set bonuses);
// - buffs: anything that wears off, or that someone else cast;
// - forms: what the Hero keeps up on themselves (stances, presences, forms, auras);
// - other: every other passive (racials, class passives).
// Percent bonuses add up within a source as the game adds them (crit, dodge, hit...), damage taken and done multiply
// (as the core multiplies them); attack and spell power that come from a stat count what that stat gives now.
//
// Addon whispers with prefix EFST. From the window: "STATS". To it: "B" (a new breakdown), then lines
// "<key>,<talents>,<runes>,<gear>,<buffs>,<forms>,<other>" (only those with something), then
// "D,<school>,<taken>,<counted>" for each school the Hero takes less (or more) damage of: the core's multiplier and
// what the tank rule (hero_resources.cpp, titan_tank_mitigation) leaves of it against a creature; then
// "A,<armor>,<reduction>,<counted>": the Hero's armor, the share of a level-60 creature's blow it takes, and what the
// rule's 65% leaves of it; then "E".
namespace StatBreakdown
{
    constexpr char const* PREFIX = "EFST";
    constexpr size_t PART = 230;                    // an addon whisper carries 255 characters with the prefix
    // The tank rule (hero_resources.cpp, titan_tank_mitigation): the same numbers.
    constexpr float MITIGATION_FULL = 0.15f, MITIGATION_PAST = 1.0f / 3.0f, ARMOR_MOST = 0.65f;
    constexpr uint32 OWN_FIRST = 90000, OWN_LAST = 99999;

    enum Source : uint8 { TALENTS, RUNES, GEAR, BUFFS, FORMS, OTHER, SOURCES };
    // How a stat's bonuses add up: summed (a percent or a number), or multiplied (a "% more" or "% less").
    enum Kind : uint8 { SUM, PRODUCT };

    struct Line
    {
        Kind How = SUM;
        std::array<float, SOURCES> Value{};
    };

    using Lines = std::map<std::string, Line>;

    void Send(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    Source SourceOf(Player* player, AuraEffect const* effect)
    {
        Aura const* aura = effect->GetBase();
        uint32 const id = aura->GetId();
        if (aura->GetCastItemGUID())
            return GEAR;
        if (GetTalentSpellPos(id) || sSpellMgr->IsAdditionalTalentSpell(id))
            return TALENTS;
        if (aura->GetCasterGUID() != player->GetGUID() || aura->GetMaxDuration() > 0)
            return BUFFS;
        if (id >= OWN_FIRST && id <= OWN_LAST)
            return RUNES;
        if (!aura->IsPassive())
            return FORMS;
        return OTHER;
    }

    void Add(Lines& lines, std::string const& key, Kind how, Source source, float amount)
    {
        if (amount == 0.0f)
            return;
        Line& line = lines[key];
        line.How = how;
        if (how == PRODUCT)                         // kept as the multiplier's percent: 1.1 x 0.9 is -1%
        {
            float const was = 1.0f + line.Value[source] / 100.0f;
            line.Value[source] = (was * (1.0f + amount / 100.0f) - 1.0f) * 100.0f;
        }
        else
            line.Value[source] += amount;
    }

    // Every aura of a type, by source: amount(effect) its value (0 to leave it out).
    template <typename Fn>
    void Each(Player* player, AuraType type, Fn amount, Lines& lines, std::string const& key, Kind how = SUM)
    {
        for (AuraEffect const* effect : player->GetAuraEffectsByType(type))
            Add(lines, key, how, SourceOf(player, effect), amount(effect));
    }

    float Amount(AuraEffect const* effect)
    {
        return float(effect->GetAmount());
    }

    // The schools as the window names them.
    constexpr std::array<std::pair<SpellSchools, char const*>, MAX_SPELL_SCHOOL> SCHOOLS = { {
        { SPELL_SCHOOL_NORMAL, "physical" }, { SPELL_SCHOOL_HOLY, "holy" }, { SPELL_SCHOOL_FIRE, "fire" },
        { SPELL_SCHOOL_NATURE, "nature" }, { SPELL_SCHOOL_FROST, "frost" }, { SPELL_SCHOOL_SHADOW, "shadow" },
        { SPELL_SCHOOL_ARCANE, "arcane" } } };

    bool IsMagic(int32 schoolMask)
    {
        return (schoolMask & SPELL_SCHOOL_MASK_MAGIC) != 0;
    }

    Lines Build(Player* player)
    {
        Lines lines;
        // Defenses: damage taken by school, armor, avoidance, defense, health.
        for (auto const& [school, name] : SCHOOLS)
            Each(player, SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN, [school](AuraEffect const* e)
                { return (e->GetMiscValue() & (1 << school)) ? Amount(e) : 0.0f; }, lines,
                std::string("taken_") + name, PRODUCT);
        Each(player, SPELL_AURA_MOD_RESISTANCE, [](AuraEffect const* e)
            { return (e->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL) ? Amount(e) : 0.0f; }, lines, "armor");
        for (AuraType type : { SPELL_AURA_MOD_RESISTANCE_PCT, SPELL_AURA_MOD_BASE_RESISTANCE_PCT })
            Each(player, type, [](AuraEffect const* e)
                { return (e->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL) ? Amount(e) : 0.0f; }, lines, "armor_pct");
        Each(player, SPELL_AURA_MOD_RESISTANCE_OF_STAT_PERCENT, [player](AuraEffect const* e)
            {
                if (!(e->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL))
                    return 0.0f;
                Stats const stat = Stats(e->GetSpellInfo()->Effects[e->GetEffIndex()].MiscValueB);
                return stat < MAX_STATS ? player->GetStat(stat) * Amount(e) / 100.0f : 0.0f;
            }, lines, "armor");
        Each(player, SPELL_AURA_MOD_DODGE_PERCENT, Amount, lines, "dodge");
        Each(player, SPELL_AURA_MOD_PARRY_PERCENT, Amount, lines, "parry");
        Each(player, SPELL_AURA_MOD_BLOCK_PERCENT, Amount, lines, "block");
        Each(player, SPELL_AURA_MOD_SHIELD_BLOCKVALUE_PCT, Amount, lines, "block_value_pct");
        Each(player, SPELL_AURA_MOD_SKILL, [](AuraEffect const* e)
            { return e->GetMiscValue() == SKILL_DEFENSE ? Amount(e) : 0.0f; }, lines, "defense");
        Each(player, SPELL_AURA_MOD_INCREASE_HEALTH_PERCENT, Amount, lines, "health_pct", PRODUCT);
        // Attributes.
        static char const* const STAT_KEYS[MAX_STATS] = { "strength", "agility", "stamina", "intellect", "spirit" };
        for (uint8 stat = STAT_STRENGTH; stat < MAX_STATS; ++stat)
        {
            Each(player, SPELL_AURA_MOD_STAT, [stat](AuraEffect const* e)
                { return (e->GetMiscValue() == -1 || e->GetMiscValue() == stat) ? Amount(e) : 0.0f; }, lines,
                STAT_KEYS[stat]);
            Each(player, SPELL_AURA_MOD_TOTAL_STAT_PERCENTAGE, [stat](AuraEffect const* e)
                { return (e->GetMiscValue() == -1 || e->GetMiscValue() == stat) ? Amount(e) : 0.0f; }, lines,
                std::string(STAT_KEYS[stat]) + "_pct", PRODUCT);
        }
        // Melee and ranged.
        Each(player, SPELL_AURA_MOD_ATTACK_POWER, Amount, lines, "ap");
        Each(player, SPELL_AURA_MOD_ATTACK_POWER_PCT, Amount, lines, "ap_pct", PRODUCT);
        Each(player, SPELL_AURA_MOD_ATTACK_POWER_OF_STAT_PERCENT, [player](AuraEffect const* e)
            {
                Stats const stat = Stats(e->GetMiscValue());
                return stat < MAX_STATS ? player->GetStat(stat) * Amount(e) / 100.0f : 0.0f;
            }, lines, "ap");
        Each(player, SPELL_AURA_MOD_ATTACK_POWER_OF_ARMOR, [player](AuraEffect const* e)
            { return e->GetAmount() > 0 ? float(player->GetArmor()) / Amount(e) : 0.0f; }, lines, "ap");
        Each(player, SPELL_AURA_MOD_RANGED_ATTACK_POWER, Amount, lines, "rap");
        Each(player, SPELL_AURA_MOD_RANGED_ATTACK_POWER_PCT, Amount, lines, "rap_pct", PRODUCT);
        for (AuraType type : { SPELL_AURA_MOD_WEAPON_CRIT_PERCENT, SPELL_AURA_MOD_CRIT_PCT })
            Each(player, type, Amount, lines, "melee_crit");
        Each(player, SPELL_AURA_MOD_HIT_CHANCE, Amount, lines, "melee_hit");
        Each(player, SPELL_AURA_MOD_EXPERTISE, Amount, lines, "expertise");
        for (AuraType type : { SPELL_AURA_MOD_MELEE_HASTE, SPELL_AURA_MOD_MELEE_RANGED_HASTE,
            SPELL_AURA_MOD_MELEE_HASTE_2 })
            Each(player, type, Amount, lines, "melee_haste", PRODUCT);
        for (AuraType type : { SPELL_AURA_MOD_RANGED_HASTE, SPELL_AURA_MOD_MELEE_RANGED_HASTE,
            SPELL_AURA_HASTE_RANGED })
            Each(player, type, Amount, lines, "ranged_haste", PRODUCT);
        Each(player, SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, [](AuraEffect const* e)
            { return (e->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL) ? Amount(e) : 0.0f; }, lines, "done_physical",
            PRODUCT);
        // Spells: the best school's (the window shows one spell power).
        Each(player, SPELL_AURA_MOD_DAMAGE_DONE, [](AuraEffect const* e)
            { return IsMagic(e->GetMiscValue()) ? Amount(e) : 0.0f; }, lines, "sp");
        Each(player, SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT, [player](AuraEffect const* e)
            {
                Stats const stat = Stats(e->GetSpellInfo()->Effects[e->GetEffIndex()].MiscValueB);
                return IsMagic(e->GetMiscValue()) && stat < MAX_STATS ? player->GetStat(stat) * Amount(e) / 100.0f
                    : 0.0f;
            }, lines, "sp");
        Each(player, SPELL_AURA_MOD_SPELL_DAMAGE_OF_ATTACK_POWER, [player](AuraEffect const* e)
            {
                return IsMagic(e->GetMiscValue()) ? player->GetTotalAttackPowerValue(BASE_ATTACK) * Amount(e) / 100.0f
                    : 0.0f;
            }, lines, "sp");
        Each(player, SPELL_AURA_MOD_HEALING_DONE, Amount, lines, "heal");
        Each(player, SPELL_AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT, [player](AuraEffect const* e)
            {
                Stats const stat = Stats(e->GetMiscValue());
                return stat < MAX_STATS ? player->GetStat(stat) * Amount(e) / 100.0f : 0.0f;
            }, lines, "heal");
        Each(player, SPELL_AURA_MOD_SPELL_HEALING_OF_ATTACK_POWER, [player](AuraEffect const* e)
            { return player->GetTotalAttackPowerValue(BASE_ATTACK) * Amount(e) / 100.0f; }, lines, "heal");
        Each(player, SPELL_AURA_MOD_DAMAGE_PERCENT_DONE, [](AuraEffect const* e)
            { return IsMagic(e->GetMiscValue()) ? Amount(e) : 0.0f; }, lines, "done_spell", PRODUCT);
        Each(player, SPELL_AURA_MOD_HEALING_DONE_PERCENT, Amount, lines, "healing_pct", PRODUCT);
        Each(player, SPELL_AURA_MOD_SPELL_CRIT_CHANCE, Amount, lines, "spell_crit");
        Each(player, SPELL_AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL, [](AuraEffect const* e)
            { return IsMagic(e->GetMiscValue()) ? Amount(e) : 0.0f; }, lines, "spell_crit");
        Each(player, SPELL_AURA_MOD_SPELL_HIT_CHANCE, [](AuraEffect const* e)
            { return IsMagic(e->GetMiscValue()) ? Amount(e) : 0.0f; }, lines, "spell_hit");
        for (AuraType type : { SPELL_AURA_MOD_CASTING_SPEED_NOT_STACK, SPELL_AURA_HASTE_SPELLS })
            Each(player, type, Amount, lines, "spell_haste", PRODUCT);
        return lines;
    }

    std::string Number(float value)
    {
        std::string text = Acore::StringFormat("{:.2f}", value);
        while (!text.empty() && text.back() == '0')
            text.pop_back();
        if (!text.empty() && text.back() == '.')
            text.pop_back();
        return text == "-0" ? "0" : text;
    }

    // What the tank rule leaves of a damage-taken multiplier against a creature (titan_tank_mitigation::Scale).
    float Counted(float taken)
    {
        if (taken > 0.0f && taken < 1.0f - MITIGATION_FULL)
            return 1.0f - (MITIGATION_FULL + (1.0f - taken - MITIGATION_FULL) * MITIGATION_PAST);
        return taken;
    }

    void Answer(Player* player)
    {
        Send(player, "B");
        for (auto const& [key, line] : Build(player))
        {
            bool any = false;
            std::string text = key;
            for (float value : line.Value)
            {
                any = any || value > 0.005f || value < -0.005f;
                text += ',' + Number(value);
            }
            if (any && text.size() <= PART)
                Send(player, text);
        }
        for (auto const& [school, name] : SCHOOLS)
        {
            float const taken = player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN,
                1 << school);
            if (taken != 1.0f)
                Send(player, Acore::StringFormat("D,{},{},{}", name, Number(taken), Number(Counted(taken))));
        }
        // Armor against a creature of the Hero's level (Unit::CalcArmorReducedDamage's 3.3.5 rule: 75% at most).
        float const armor = float(player->GetArmor());
        uint8 const level = player->GetLevel();
        float const against = level < 60 ? 400.0f + 85.0f * float(level) : 467.5f * float(level) - 22167.5f;
        float const reduction = armor > 0.0f ? std::min(0.75f, armor / (armor + against)) : 0.0f;
        Send(player, Acore::StringFormat("A,{},{},{}", Number(armor), Number(reduction),
            Number(std::min(reduction, ARMOR_MOST))));
        Send(player, "E");
    }
}

class titan_stat_breakdown : public PlayerScript
{
public:
    titan_stat_breakdown() : PlayerScript("titan_stat_breakdown", { PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT }) { }

    // Requests from the window: whispers to oneself in the addon language with our prefix, never delivered.
    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(StatBreakdown::PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        if (msg.compare(prefix.size(), std::string::npos, "STATS") == 0)
            StatBreakdown::Answer(player);
        return false;
    }
};

void AddSC_stat_breakdown()
{
    new titan_stat_breakdown();
}
