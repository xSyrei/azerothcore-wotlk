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

#include "Item.h"
#include "Player.h"
#include "PlayerScript.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellScript.h"
#include "SpellScriptLoader.h"
#include <algorithm>
#include <iterator>
#include <vector>

// Emberforge cosmetics (titan_cosmetics.sql), each a spell in the General tab: cast it to put it on, cast again to
// take it off (spell_titan_cosmetic_toggle).
// - Wings, one pair at a time: Seraph Wings (94700, violet 94701, crimson 94702), taught by their items, and the
//   Blazing Champion's Wings (94703, the Firepit's wave 105), and the Firepit legends' wings: Phoenix Wings (94709),
//   Molten Wings (94710), Ashen Wings (94711) and the Wings of the Inferno (94712).
// - Weapon glows, one at a time (spell_titan_weapon_glow): Emberglow (94704), Frostfire Glow (94705), Searing Glow
//   (94706), Runeforged Glow (94714). While one is on, the weapons show a stock enchantment's glow (the visible
//   item's enchantment field: how other clients draw it too) over their own; the Hero's real enchantments are
//   untouched.
// - Ember Footprints (94707), Flamewreath (94708) and Cinderstorm (94713), alongside anything.
// The Firepit's cosmetics are its achievements' rewards (firepit_achievements.cpp).
namespace
{
    constexpr uint32 SPELL_SERAPH_WINGS[] = { 94700, 94701, 94702, 94703, 94709, 94710, 94711, 94712, 94735,
                                             94736 };

    struct Glow
    {
        uint32 spell;
        uint16 enchant;                 // the SpellItemEnchantment whose glow it shows
    };
    constexpr Glow GLOWS[] = {
        { 94704, 803 },                 // Emberglow: Fiery Weapon's flames
        { 94705, 1894 },                // Frostfire Glow: Icy Weapon's cold blue
        { 94706, 3789 },                // Searing Glow: Berserking's crimson
        { 94714, 3368 },                // Runeforged Glow: the Rune of the Fallen Crusader's
    };
    constexpr uint8 GLOW_SLOTS[] = { EQUIPMENT_SLOT_MAINHAND, EQUIPMENT_SLOT_OFFHAND, EQUIPMENT_SLOT_RANGED };

    // The glow the Hero wears (but `leaving`, a glow going away), or 0.
    uint16 GlowOf(Player* player, uint32 leaving = 0)
    {
        for (Glow const& glow : GLOWS)
            if (glow.spell != leaving && player->HasAura(glow.spell))
                return glow.enchant;
        return 0;
    }

    // The weapon in `slot` as the world sees it: in the glow, or in its own enchantments.
    void ShowWeapon(Player* player, uint8 slot, Item* item, uint16 glow)
    {
        if (!item || std::find(std::begin(GLOW_SLOTS), std::end(GLOW_SLOTS), slot) == std::end(GLOW_SLOTS))
            return;
        uint16 permanent = glow ? glow : item->GetEnchantmentId(PERM_ENCHANTMENT_SLOT);
        uint16 temporary = glow ? glow : item->GetEnchantmentId(TEMP_ENCHANTMENT_SLOT);
        player->SetUInt16Value(PLAYER_VISIBLE_ITEM_1_ENCHANTMENT + (slot * 2), 0, permanent);
        player->SetUInt16Value(PLAYER_VISIBLE_ITEM_1_ENCHANTMENT + (slot * 2), 1, temporary);
    }

    void ShowWeapons(Player* player, uint32 leaving = 0)
    {
        uint16 glow = GlowOf(player, leaving);
        for (uint8 slot : GLOW_SLOTS)
            ShowWeapon(player, slot, player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot), glow);
    }
}

class spell_titan_cosmetic_toggle : public SpellScript
{
    PrepareSpellScript(spell_titan_cosmetic_toggle);

    // Already wearing it: take it off instead of casting.
    SpellCastResult CheckCast()
    {
        Unit* caster = GetCaster();
        if (caster && caster->HasAura(GetSpellInfo()->Id))
        {
            caster->RemoveAurasDueToSpell(GetSpellInfo()->Id);
            return SPELL_FAILED_DONT_REPORT;
        }
        return SPELL_CAST_OK;
    }

    // Putting on wings takes off the other wings; a glow, the other glows.
    void TakeOffOthers()
    {
        Unit* caster = GetCaster();
        if (!caster)
            return;
        uint32 id = GetSpellInfo()->Id;
        std::vector<uint32> group(std::begin(SPELL_SERAPH_WINGS), std::end(SPELL_SERAPH_WINGS));
        if (std::find(group.begin(), group.end(), id) == group.end())
        {
            group.clear();
            for (Glow const& glow : GLOWS)
                group.push_back(glow.spell);
        }
        if (std::find(group.begin(), group.end(), id) == group.end())
            return;
        for (uint32 spellId : group)
            if (spellId != id)
                caster->RemoveAurasDueToSpell(spellId);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_cosmetic_toggle::CheckCast);
        OnCast += SpellCastFn(spell_titan_cosmetic_toggle::TakeOffOthers);
    }
};

// A weapon glow's aura: the weapons shown in it as it comes and in their own as it goes; every 5 seconds shown
// again (an enchantment put on meanwhile writes its own over it).
class spell_titan_weapon_glow : public AuraScript
{
    PrepareAuraScript(spell_titan_weapon_glow);

    void Apply(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        if (Player* player = GetTarget()->ToPlayer())
            ShowWeapons(player);
    }

    void Remove(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        if (Player* player = GetTarget()->ToPlayer())
            ShowWeapons(player, GetId());
    }

    void Tick(AuraEffect const* /*aurEff*/)
    {
        if (Player* player = GetTarget()->ToPlayer())
            ShowWeapons(player);
    }

    void Register() override
    {
        AfterEffectApply += AuraEffectApplyFn(spell_titan_weapon_glow::Apply, EFFECT_0, SPELL_AURA_PERIODIC_DUMMY,
            AURA_EFFECT_HANDLE_REAL);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_weapon_glow::Remove, EFFECT_0,
            SPELL_AURA_PERIODIC_DUMMY, AURA_EFFECT_HANDLE_REAL);
        OnEffectPeriodic += AuraEffectPeriodicFn(spell_titan_weapon_glow::Tick, EFFECT_0, SPELL_AURA_PERIODIC_DUMMY);
    }
};

// A weapon put on (or its look set again) while a glow is on: shown in the glow.
class titan_weapon_glows : public PlayerScript
{
public:
    titan_weapon_glows() : PlayerScript("titan_weapon_glows", { PLAYERHOOK_ON_AFTER_SET_VISIBLE_ITEM_SLOT }) { }

    void OnPlayerAfterSetVisibleItemSlot(Player* player, uint8 slot, Item* item) override
    {
        if (uint16 glow = GlowOf(player))
            ShowWeapon(player, slot, item, glow);
    }
};

void AddSC_cosmetics()
{
    RegisterSpellScript(spell_titan_cosmetic_toggle);
    RegisterSpellScript(spell_titan_weapon_glow);
    new titan_weapon_glows();
}
