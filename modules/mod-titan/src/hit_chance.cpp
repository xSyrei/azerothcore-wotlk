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


// Hit Chance, the gear's white stat ("+2% Hit Chance"): a random suffix's stat of our own (HIT_CHANCE_STAT, an
// enchantment tools/scaling/scaled_gear.py writes; its amount from the suffix as any stat's). The game has no such
// stat: the wearer's total is kept here as their items' stats come and go, and given to them as one hidden passive
// aura (94740: melee and ranged hit chance, spell hit chance; client-patch/patch_tier_sets.py), its amounts the total.

#include "Item.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"

namespace
{
    constexpr uint32 HIT_CHANCE_STAT = 200;
    constexpr uint32 SPELL_HIT_CHANCE = 94740;

    struct HitChance : DataMap::Base
    {
        int32 Total = 0;
    };

    void Refresh(Player* player)
    {
        int32 total = player->CustomData.GetDefault<HitChance>("titan_hit_chance")->Total;
        Aura* aura = player->GetAura(SPELL_HIT_CHANCE);
        if (total <= 0)
        {
            if (aura)
                aura->Remove();
            return;
        }
        if (!aura)
            aura = player->AddAura(SPELL_HIT_CHANCE, player);
        if (!aura)
            return;
        for (uint8 i = EFFECT_0; i <= EFFECT_1; ++i)
            if (AuraEffect* effect = aura->GetEffect(i); effect && effect->GetAmount() != total)
                effect->ChangeAmount(total);
    }
}

class titan_hit_chance : public PlayerScript
{
public:
    titan_hit_chance() : PlayerScript("titan_hit_chance", {
        PLAYERHOOK_ON_APPLY_ENCHANTMENT_ITEM_MODS_BEFORE,
        PLAYERHOOK_ON_LOGIN
    }) { }

    void OnPlayerApplyEnchantmentItemModsBefore(Player* player, Item* /*item*/, EnchantmentSlot /*slot*/, bool apply,
        uint32 stat, uint32& amount) override
    {
        if (stat != HIT_CHANCE_STAT || !amount)
            return;
        player->CustomData.GetDefault<HitChance>("titan_hit_chance")->Total += apply ? int32(amount) : -int32(amount);
        if (player->IsInWorld())
            Refresh(player);
    }

    void OnPlayerLogin(Player* player) override
    {
        Refresh(player);
    }
};

void AddSC_hit_chance()
{
    new titan_hit_chance();
}
