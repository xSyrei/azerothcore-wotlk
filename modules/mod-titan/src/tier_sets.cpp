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

#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellScript.h"
#include "Unit.h"

namespace
{
    enum TierSetSpells : uint32
    {
        SPELL_UNBREAKING_WARD   = 94722,
        SPELL_UNYIELDING_MEND   = 94730,
    };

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

void AddSC_tier_sets()
{
    RegisterSpellScript(spell_titan_set_unbreaking_guard);
    RegisterSpellScript(spell_titan_set_unyielding_medic);
}
