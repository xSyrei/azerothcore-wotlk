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

// Firepit Tier II's tier sets (tools/scaling/firepit_gear.py, client-patch/patch_tier_sets.py): the two 6 piece
// bonuses the game's auras cannot do by themselves. The others are plain auras and procs (titan_tier_sets.sql).
// - Unbreaking Guard (94721): a dodge, parry or block wards the wearer for the aura's % of their maximum health (the
//   ward: 94722), once every 6 sec (spell_proc's cooldown).
// - Unyielding Medic (94729): a critical heal restores the aura's % of the amount healed again over 6 sec, on the one
//   healed (94730: a tick a second, its amount set here).
// - Brilliant Scholar (94724): the wearer's spell global cooldowns are halved, after haste and the game's 1 sec floor
//   (so 0.75 sec unhasted, 0.5 sec at most). The aura's own -50% global cooldown modifier tells the client (its
//   prediction of the cooldown); the game would floor that at 1 sec again, so the global cooldown is set here.

#include "Player.h"
#include "ScriptMgr.h"
#include "Spell.h"
#include "SpellAuraEffects.h"
#include "SpellScript.h"
#include "Unit.h"

namespace
{
    enum TierSetSpells : uint32
    {
        SPELL_UNBREAKING_WARD   = 94722,
        SPELL_UNYIELDING_MEND   = 94730,
        SPELL_SCHOLAR_FOUR      = 94724,
    };

    constexpr uint32 GCD_CATEGORY = 133;
    constexpr int32 GCD_BASE = 1500, GCD_FLOOR = 1000;

    constexpr int32 MEND_TICKS = 6;                     // 6 sec, a tick a second (patch_tier_sets.py)
}

class spell_titan_set_unbreaking_guard : public AuraScript
{
    PrepareAuraScript(spell_titan_set_unbreaking_guard);

    bool Validate(SpellInfo const* /*spellInfo*/) override
    {
        return ValidateSpellInfo({ SPELL_UNBREAKING_WARD });
    }

    void Ward(AuraEffect const* aurEff, ProcEventInfo& /*eventInfo*/)
    {
        PreventDefaultAction();
        Unit* wearer = GetTarget();
        int32 amount = int32(CalculatePct(wearer->GetMaxHealth(), aurEff->GetAmount()));
        if (amount > 0)
            wearer->CastCustomSpell(SPELL_UNBREAKING_WARD, SPELLVALUE_BASE_POINT0, amount, wearer, true);
    }

    void Register() override
    {
        OnEffectProc += AuraEffectProcFn(spell_titan_set_unbreaking_guard::Ward, EFFECT_0, SPELL_AURA_DUMMY);
    }
};

class spell_titan_set_unyielding_medic : public AuraScript
{
    PrepareAuraScript(spell_titan_set_unyielding_medic);

    bool Validate(SpellInfo const* /*spellInfo*/) override
    {
        return ValidateSpellInfo({ SPELL_UNYIELDING_MEND });
    }

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        HealInfo* heal = eventInfo.GetHealInfo();
        return heal && heal->GetHeal() && eventInfo.GetProcTarget()
            && (!heal->GetSpellInfo() || heal->GetSpellInfo()->Id != SPELL_UNYIELDING_MEND);
    }

    void Mend(AuraEffect const* aurEff, ProcEventInfo& eventInfo)
    {
        PreventDefaultAction();
        int32 tick = int32(CalculatePct(eventInfo.GetHealInfo()->GetHeal(), aurEff->GetAmount())) / MEND_TICKS;
        if (tick > 0)
            GetTarget()->CastCustomSpell(SPELL_UNYIELDING_MEND, SPELLVALUE_BASE_POINT0, tick,
                eventInfo.GetProcTarget(), true);
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_set_unyielding_medic::CheckProc);
        OnEffectProc += AuraEffectProcFn(spell_titan_set_unyielding_medic::Mend, EFFECT_0, SPELL_AURA_DUMMY);
    }
};

// Brilliant Scholar's 4 piece: a spell's global cooldown (one haste shortens: the game's own test in
// Spell::TriggerGlobalCooldown) halved, once the game has set it.
class titan_set_brilliant_scholar : public AllSpellScript
{
public:
    titan_set_brilliant_scholar() : AllSpellScript("titan_set_brilliant_scholar", { ALLSPELLHOOK_ON_PREPARE }) { }

    void OnSpellPrepare(Spell* spell, Unit* caster, SpellInfo const* info) override
    {
        Player* player = caster ? caster->ToPlayer() : nullptr;
        if (!player || spell->IsTriggered() || !player->HasAura(SPELL_SCHOLAR_FOUR))
            return;
        if (info->StartRecoveryCategory != GCD_CATEGORY || info->StartRecoveryTime != GCD_BASE
            || info->DmgClass == SPELL_DAMAGE_CLASS_MELEE || info->DmgClass == SPELL_DAMAGE_CLASS_RANGED
            || info->HasAttribute(SPELL_ATTR0_USES_RANGED_SLOT) || info->HasAttribute(SPELL_ATTR0_IS_ABILITY))
            return;
        if (!player->GetGlobalCooldownMgr().HasGlobalCooldown(info))
            return;
        int32 gcd = int32(float(GCD_BASE) * player->GetFloatValue(UNIT_MOD_CAST_SPEED));
        gcd = std::clamp(gcd, GCD_FLOOR, GCD_BASE) / 2;
        player->GetGlobalCooldownMgr().AddGlobalCooldown(info, uint32(gcd));
    }
};

void AddSC_tier_sets()
{
    new titan_set_brilliant_scholar();
    RegisterSpellScript(spell_titan_set_unbreaking_guard);
    RegisterSpellScript(spell_titan_set_unyielding_medic);
}
