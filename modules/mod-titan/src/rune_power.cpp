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

#include "rune_plan.h"
#include "rune_power.h"
#include "runes.h"
#include "wildcard.h"
#include "Chat.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include <algorithm>
#include <array>
#include <cstring>
#include <unordered_map>
#include <unordered_set>
#include <vector>

// The Heroes' power. The Legendary Runes' own output, raised across the board (they were too weak to build around):
// their damage RUNE_DAMAGE_POWER times, their healing RUNE_HEALING_POWER times, their shields RUNE_SHIELD_POWER
// times. Theirs: the spells of client-patch/patch_runes.py (rune_power.h, tools/runes/rune_power.py), from a player
// or what is theirs (an echo, an orb, a beast). What the runes add to the Hero's own abilities is not raised by it.
// Everything else a player (or what is theirs) deals to a creature, PLAYER_DAMAGE_POWER times: their own abilities,
// swings and pets (the runes' damage leaned on too much against it). Players and their pets take nothing more.
namespace
{
    constexpr float RUNE_DAMAGE_POWER = 2.0f, RUNE_HEALING_POWER = 3.0f, RUNE_SHIELD_POWER = 3.0f;
    constexpr float PLAYER_DAMAGE_POWER = 1.3f;
    // Healing (after every other bonus), whoever casts it and whatever their role (a role is changed at will, so it
    // cannot carry a cut): the healer's abilities' heals (Wildcard::IsHealerHeal: abilities tagged for the Healer
    // role, every rank, what they trigger, their scripted and totem heals) and a healer rune's heals
    // (LegendaryRunes::HoldsHealerRune) HEALER_HEALING_POWER times; a tank's or a damage dealer's own healing (Death
    // Strike, leech, potions) is not cut, and no heal is capped. Shields are left as they are.
    constexpr float HEALER_HEALING_POWER = 0.42f;    // 0.6, then 30% less (2026-12-22)
    // A tank deals 15% more on top, everything they (and their pets) deal to a creature: their abilities, swings and
    // runes (the rework left a tank's damage short; most of it is their own abilities): the Hero holding one of the
    // tank runes (their marker auras: Echoing Thunder, Ursoc's Champion, Red Communion, the Primal Worldwarden, the
    // Black Covenant, Iron Reckoning, the Sworn Aegis, the Soul Reliquary, the Infernal Bastion).
    constexpr float TANK_DAMAGE = 1.15f;
    constexpr std::array<uint32, 9> TANK_RUNES = { 90770, 91340, 91490, 91510, 91530, 93450, 93750, 93870, 94830 };

    bool HoldsTankRune(Unit* attacker)
    {
        Player* player = attacker ? attacker->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        if (!player)
            return false;
        for (uint32 rune : TANK_RUNES)
            if (player->HasAura(rune))
                return true;
        return false;
    }

    std::unordered_set<uint32> const DAMAGE(std::begin(RunePower::DAMAGE), std::end(RunePower::DAMAGE));
    std::unordered_set<uint32> const HEALING(std::begin(RunePower::HEALING), std::end(RunePower::HEALING));
    std::unordered_set<uint32> const SHIELDS(std::begin(RunePower::SHIELDS), std::end(RunePower::SHIELDS));

    bool PlayersOwn(Unit* unit)
    {
        return unit && unit->GetCharmerOrOwnerPlayerOrPlayerItself();
    }

    // A player's (or their pet's) blow on a creature no player controls.
    bool OnCreature(Unit* target, Unit* attacker)
    {
        return target && PlayersOwn(attacker) && !target->IsCharmedOwnedByPlayerOrPlayer();
    }

    // A tank's more, on a creature.
    float TankPower(Unit* target, Unit* attacker)
    {
        return OnCreature(target, attacker) && HoldsTankRune(attacker) ? TANK_DAMAGE : 1.0f;
    }

    // The power of a damage spell (none: a swing) of a player's on a creature: the rune's, else a player's.
    float DamagePower(Unit* target, Unit* attacker, SpellInfo const* spellInfo)
    {
        if (spellInfo && DAMAGE.count(spellInfo->Id))
            return PlayersOwn(attacker) ? RUNE_DAMAGE_POWER * TankPower(target, attacker) : 1.0f;
        if (spellInfo && spellInfo->IsPositive())
            return 1.0f;
        return OnCreature(target, attacker) ? PLAYER_DAMAGE_POWER * TankPower(target, attacker) : 1.0f;
    }

    // Emberforge's own spells begin here; below are the game's (the class abilities).
    constexpr uint32 FIRST_EMBERFORGE_SPELL = 90000;

    // The last rune heal that landed on this thread (its spell, its amount after every bonus): a rune that shields
    // as a share of its heal reads it right after casting that heal (LandedHeal).
    thread_local uint32 lastHealSpell = 0, lastHealAmount = 0;

    template <typename T>
    void Raise(T& amount, float power)
    {
        amount = T(std::lround(double(amount) * power));
    }

    // The balancing plan (tools/sim/plan.py, its numbers in rune_plan.h: tools/sim/plan_to_server.py), on top of the
    // runes' power: each bound rune's own output (its spells, and the abilities used only with it) its rune scale;
    // the kit abilities it names its amplify, the rest of the Hero's output of its role (damage, or healing and
    // shields) its kit bonus. A tank rune: its scale alone. Two runes bound: a spell of either's its own rune's
    // scale; anything else the larger of what the bound runes of that role give it (each was planned alone). Damage
    // on creatures only, as planned (the controlled test's enemies); heals and shields on anyone.
    enum class Output { Damage, Heal, Shield };

    std::unordered_map<uint32, std::vector<uint8>> BuildPlanMap(uint32 const (*pairs)[2], std::size_t count)
    {
        std::unordered_map<uint32, std::vector<uint8>> map;
        for (std::size_t i = 0; i < count; ++i)
            map[pairs[i][0]].push_back(uint8(pairs[i][1]));
        return map;
    }

    std::unordered_map<uint32, std::vector<uint8>> const PLAN_OWNED =
        BuildPlanMap(RunePlan::OWNED, std::size(RunePlan::OWNED));
    std::unordered_map<uint32, std::vector<uint8>> const PLAN_AMPLIFIED =
        BuildPlanMap(RunePlan::AMPLIFIED, std::size(RunePlan::AMPLIFIED));

    bool PlanHas(std::unordered_map<uint32, std::vector<uint8>> const& map, uint32 spellId, uint8 rune)
    {
        auto itr = map.find(spellId);
        return itr != map.end() && std::find(itr->second.begin(), itr->second.end(), rune) != itr->second.end();
    }

    // Hand tuning, one ability at a time (the owner, in game), on top of the plan: a kit ability a bound rune names
    // takes its amplify times this, a rune's own spell its scale times this. Matched by the spell's name, as the plan
    // matches its abilities, so every rank and triggered copy (Lightning Overload's) counts. Mirrored by the plan's
    // "amplify_by" and "own_by" (tools/sim/plan.py PINNED, read by tools/sim/run.py and shown in the rune panel).
    struct SpellTune
    {
        uint32 Marker;
        char const* Name;
        float Power;
    };

    constexpr uint32 MARKER_STORMBOUND_CONDUIT = 90750, MARKER_MAGMA_HEART = 94180, MARKER_KINDLED_EFFIGY = 95640,
        MARKER_STORMREAVER = 91400, MARKER_FORGEBRAND = 95600;

    constexpr std::array<SpellTune, 14> SPELL_TUNES = { {
        // The Stormbound Conduit (2026-12-26, the owner: 60-100K damage a second on a pack in game): Chain Lightning
        // 5.1x, Lightning Bolt 3.75x, Earth Shock 2.5x its amplify (before: 1.5x/1.2x, 2.1x/1.8x, 5x/4.5x, 6x).
        { MARKER_STORMBOUND_CONDUIT, "Chain Lightning", 5.1f },
        { MARKER_STORMBOUND_CONDUIT, "Lightning Bolt", 3.75f },
        { MARKER_STORMBOUND_CONDUIT, "Earth Shock", 2.5f },
        // The Magma Heart and the Kindled Effigy (2026-12-26, the owner: Flame Shock, Lava Burst, the Effigy Bolt and
        // Lava Pool up, the lines stacked tight; then 25% more on everything the runes touch, twice, in their scale
        // and amplify). Each names Flame Shock and Lava Burst, so either alone lifts them as much.
        { MARKER_MAGMA_HEART, "Lava Burst", 2.5f },
        { MARKER_MAGMA_HEART, "Flame Shock", 3.0f },
        { MARKER_MAGMA_HEART, "Lava Pool", 4.8f },
        { MARKER_KINDLED_EFFIGY, "Lava Burst", 2.5f },
        { MARKER_KINDLED_EFFIGY, "Flame Shock", 3.0f },
        { MARKER_KINDLED_EFFIGY, "Effigy Bolt", 4.0f },
        { MARKER_KINDLED_EFFIGY, "Lava Bolt", 1.5f },
        // The Stormreaver and the Forgebrand (2026-12-26, the owner in game: 16.6K a second on a pack): Lava Lash 4x,
        // Flame Shock 3x, Molten Wound and Thunderbomb 1.5x, the lines stacked tight; then 3x on everything the runes
        // touch, in their scale and amplify.
        { MARKER_STORMREAVER, "Thunderbomb", 1.5f },
        { MARKER_FORGEBRAND, "Lava Lash", 4.0f },
        { MARKER_FORGEBRAND, "Flame Shock", 3.0f },
        { MARKER_FORGEBRAND, "Molten Wound", 1.5f },
    } };

    float SpellTunePower(uint32 marker, uint32 spellId)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
        if (!spellInfo || !spellInfo->SpellName[0])
            return 1.0f;
        for (SpellTune const& tune : SPELL_TUNES)
            if (tune.Marker == marker && !std::strcmp(spellInfo->SpellName[0], tune.Name))
                return tune.Power;
        return 1.0f;
    }

    float PlanPower(Unit* source, uint32 spellId, Output output)
    {
        Player* player = source ? source->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        if (!player)
            return 1.0f;
        // A class ability one bound rune counts as its own (used only with it in its simulation: Eviscerate for the
        // Nightmantle) may be another bound rune's amplified ability (Eviscerate for the Spectral Blade): it takes
        // the larger of the two, as anything else does. Before, the first rune in the plan's order to own it won,
        // and the Spectral Blade's Eviscerate fell to the Nightmantle's 34% beside it.
        // A bound rune that amplifies the ability sets its power: another bound rune's kit bonus does not raise it
        // past that (the Duelist's 1.38 had kept the Spectral Blade's Eviscerate, cut to 0.94, at 1.38).
        float kit = 0.0f, own = 0.0f, amplified = 0.0f;
        for (uint8 i = 0; i < std::size(RunePlan::RUNES); ++i)
        {
            RunePlan::Rune const& rune = RunePlan::RUNES[i];
            if (!player->HasAura(rune.Marker))
                continue;
            if (spellId && PlanHas(PLAN_OWNED, spellId, i))
            {
                if (spellId >= FIRST_EMBERFORGE_SPELL)      // a rune's own spell: its rune's scale alone
                    return rune.Scale * SpellTunePower(rune.Marker, spellId);
                own = std::max(own, rune.Scale);
                continue;
            }
            bool role = rune.RuneRole == RunePlan::ROLE_DAMAGE ? output == Output::Damage
                : rune.RuneRole == RunePlan::ROLE_HEAL && output != Output::Damage;
            if (!role)
                continue;
            if (spellId && PlanHas(PLAN_AMPLIFIED, spellId, i))
                amplified = std::max(amplified, rune.Amplify * SpellTunePower(rune.Marker, spellId));
            else
                kit = std::max(kit, rune.KitBonus);
        }
        if (amplified > 0.0f)
            kit = amplified;
        if (own > 0.0f)
            return std::max(own, kit);
        return kit > 0.0f ? kit : 1.0f;
    }

    // The plan's damage power: on a creature only.
    float PlanDamage(Unit* target, Unit* attacker, SpellInfo const* spellInfo)
    {
        if (!OnCreature(target, attacker) || (spellInfo && spellInfo->IsPositive()))
            return 1.0f;
        return PlanPower(attacker, spellInfo ? spellInfo->Id : 0, Output::Damage);
    }
}

class titan_rune_power : public UnitScript
{
public:
    titan_rune_power() : UnitScript("titan_rune_power", true, { UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN,
        UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK, UNITHOOK_MODIFY_MELEE_DAMAGE, UNITHOOK_MODIFY_HEAL_RECEIVED,
        UNITHOOK_ON_AURA_APPLY }) { }

    void ModifySpellDamageTaken(Unit* target, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        if (damage > 0)
            if (float power = DamagePower(target, attacker, spellInfo) * PlanDamage(target, attacker, spellInfo);
                power != 1.0f)
                Raise(damage, power);
    }

    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage,
        SpellInfo const* spellInfo) override
    {
        if (damage)
            if (float power = DamagePower(target, attacker, spellInfo) * PlanDamage(target, attacker, spellInfo);
                power != 1.0f)
                Raise(damage, power);
    }

    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        if (damage && OnCreature(target, attacker))
            Raise(damage, PLAYER_DAMAGE_POWER * TankPower(target, attacker) * PlanDamage(target, attacker, nullptr));
    }

    void ModifyHealReceived(Unit* target, Unit* healer, uint32& heal, SpellInfo const* spellInfo) override
    {
        Player* player = healer ? healer->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        bool rune = heal && spellInfo && HEALING.count(spellInfo->Id) && player;
        if (heal && spellInfo && player)
            if (float plan = PlanPower(healer, spellInfo->Id, Output::Heal); plan != 1.0f)
                Raise(heal, plan);
        if (rune)
            Raise(heal, RUNE_HEALING_POWER);
        if (heal && player && (rune ? LegendaryRunes::HoldsHealerRune(player) : Wildcard::IsHealerHeal(spellInfo->Id)))
            Raise(heal, HEALER_HEALING_POWER);
        if (rune)
        {
            lastHealSpell = spellInfo->Id;
            lastHealAmount = heal;
        }
        TraceHeal(target, healer, heal, spellInfo, rune);
    }

    // .runedebug: every heal of the Hero's (or what is theirs) worth a tenth of its target's health or more, told to
    // the Hero: its spell, its amount, and whether the runes' power raised it (3 times).
    static void TraceHeal(Unit* target, Unit* healer, uint32 heal, SpellInfo const* spellInfo, bool raised)
    {
        Player* player = healer ? healer->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        if (!player || !target || !spellInfo || !LegendaryRunes::IsDebugging(player)
            || heal * 10 < target->GetMaxHealth())
            return;
        ChatHandler(player->GetSession()).PSendSysMessage("|cff66ff66[heal]|r {} ({}) on {}: {}{}",
            spellInfo->SpellName[0], spellInfo->Id, target->GetName(), heal, raised ? " (rune power x3)" : "");
    }

    // A shield of the runes', as it is made (or made again: the core recalculates its amount before this).
    // Any shield of a Hero's: the plan's power on it too (a rune's own, or the kit's of a healer rune's).
    void OnAuraApply(Unit* /*unit*/, Aura* aura) override
    {
        if (!aura || !aura->GetCaster() || !aura->GetSpellInfo()->HasAura(SPELL_AURA_SCHOOL_ABSORB))
            return;
        Player* player = aura->GetCaster()->GetCharmerOrOwnerPlayerOrPlayerItself();
        if (!player)
            return;
        float power = (SHIELDS.count(aura->GetId()) ? RUNE_SHIELD_POWER : 1.0f)
            * PlanPower(aura->GetCaster(), aura->GetId(), Output::Shield);
        if (power == 1.0f)
            return;
        for (uint8 i = 0; i < MAX_SPELL_EFFECTS; ++i)
            if (AuraEffect* effect = aura->GetEffect(i); effect && effect->GetAuraType() == SPELL_AURA_SCHOOL_ABSORB)
                effect->SetAmount(int32(std::lround(effect->GetAmount() * power)));
    }
};

namespace LegendaryRunes
{
    uint32 LandedHeal(uint32 spellId)
    {
        return lastHealSpell == spellId ? lastHealAmount : 0;
    }

    float ShieldPower(Player* player, uint32 shieldSpell)
    {
        return (SHIELDS.count(shieldSpell) ? RUNE_SHIELD_POWER : 1.0f) * PlanPower(player, shieldSpell, Output::Shield);
    }

    bool IsRuneDamage(uint32 spellId)
    {
        return DAMAGE.count(spellId) != 0;
    }
}

void AddSC_rune_power()
{
    new titan_rune_power();
}
