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

#include "rune_power.h"
#include "runes.h"
#include "wildcard.h"
#include "Chat.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include <algorithm>
#include <array>
#include <unordered_set>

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
    // Healing for healers is 30% less, whoever casts it: the healer's abilities (Wildcard::IsHealerHeal: tagged for
    // the Healer role, and what they trigger) and the heals and shields of a healer's rune (HoldsHealerRune). A
    // tank's or a damage dealer's own healing (Death Strike, leech, potions) is not cut. (It was the Healer role's
    // aura, 30% less healing done: it cut a healer's every heal, and only a healer's.)
    constexpr float HEALER_HEALING = 0.7f;
    // A rune heal (one hit, or one tick) restores at most this share of its target's maximum health, whatever is
    // stacked behind it (rune power, crits, every healing bonus of every class a Hero gathers): reports of 100,000
    // heals.
    constexpr float RUNE_HEAL_MOST = 0.40f;
    // A tank deals 15% more on top, everything they (and their pets) deal to a creature: their abilities, swings and
    // runes (the rework left a tank's damage short; most of it is their own abilities): the Hero holding one of the
    // tank runes (their marker auras: Echoing Thunder, Ursoc's Champion, Red Communion, the Primal Worldwarden, the
    // Black Covenant, Iron Reckoning, the Sworn Aegis, the Soul Reliquary).
    constexpr float TANK_DAMAGE = 1.15f;
    constexpr std::array<uint32, 8> TANK_RUNES = { 90770, 91340, 91490, 91510, 91530, 93450, 93750, 93870 };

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

    // The last rune heal that landed on this thread (its spell, its amount after every bonus): a rune that shields
    // as a share of its heal reads it right after casting that heal (LandedHeal).
    thread_local uint32 lastHealSpell = 0, lastHealAmount = 0;

    template <typename T>
    void Raise(T& amount, float power)
    {
        amount = T(std::lround(double(amount) * power));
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
            if (float power = DamagePower(target, attacker, spellInfo); power != 1.0f)
                Raise(damage, power);
    }

    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage,
        SpellInfo const* spellInfo) override
    {
        if (damage)
            if (float power = DamagePower(target, attacker, spellInfo); power != 1.0f)
                Raise(damage, power);
    }

    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        if (damage && OnCreature(target, attacker))
            Raise(damage, PLAYER_DAMAGE_POWER * TankPower(target, attacker));
    }

    void ModifyHealReceived(Unit* target, Unit* healer, uint32& heal, SpellInfo const* spellInfo) override
    {
        Player* player = healer ? healer->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        bool rune = heal && spellInfo && HEALING.count(spellInfo->Id) && player;
        uint32 uncapped = 0;
        if (rune)
        {
            Raise(heal, RUNE_HEALING_POWER * (LegendaryRunes::HoldsHealerRune(player) ? HEALER_HEALING : 1.0f));
            uncapped = heal;
            if (target)
                heal = std::min<uint32>(heal, uint32(float(target->GetMaxHealth()) * RUNE_HEAL_MOST));
            lastHealSpell = spellInfo->Id;
            lastHealAmount = heal;
        }
        else if (heal && spellInfo && player && Wildcard::IsHealerHeal(spellInfo->Id))
            Raise(heal, HEALER_HEALING);
        TraceHeal(target, healer, uncapped > heal ? uncapped : heal, spellInfo, rune, uncapped > heal);
    }

    // .runedebug: every heal of the Hero's (or what is theirs) worth a tenth of its target's health or more, told to
    // the Hero: its spell, its amount, and whether the runes' power raised it (3 times).
    static void TraceHeal(Unit* target, Unit* healer, uint32 heal, SpellInfo const* spellInfo, bool raised,
        bool capped = false)
    {
        Player* player = healer ? healer->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        if (!player || !target || !spellInfo || !LegendaryRunes::IsDebugging(player)
            || heal * 10 < target->GetMaxHealth())
            return;
        ChatHandler(player->GetSession()).PSendSysMessage("|cff66ff66[heal]|r {} ({}) on {}: {}{}{}",
            spellInfo->SpellName[0], spellInfo->Id, target->GetName(), heal, raised ? " (rune power x3)" : "",
            capped ? " (cut to 40% of their health)" : "");
    }

    // A shield of the runes', as it is made (or made again: the core recalculates its amount before this).
    void OnAuraApply(Unit* /*unit*/, Aura* aura) override
    {
        if (!aura || !SHIELDS.count(aura->GetId()) || !aura->GetCaster())
            return;
        Player* player = aura->GetCaster()->GetCharmerOrOwnerPlayerOrPlayerItself();
        if (!player)
            return;
        float power = RUNE_SHIELD_POWER * (LegendaryRunes::HoldsHealerRune(player) ? HEALER_HEALING : 1.0f);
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

    float ShieldPower(Player* player)
    {
        return RUNE_SHIELD_POWER * (LegendaryRunes::HoldsHealerRune(player) ? HEALER_HEALING : 1.0f);
    }
}

void AddSC_rune_power()
{
    new titan_rune_power();
}
