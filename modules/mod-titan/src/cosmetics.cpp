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

#include "Player.h"
#include "ScriptMgr.h"
#include "SpellScript.h"
#include "SpellScriptLoader.h"

// Emberforge cosmetics (titan_cosmetics.sql). Seraph Wings (94700, violet 94701, crimson 94702) and the Blazing
// Champion's Wings (94703, the Firepit's wave 105): taught by their
// items, cast to put the wings on, cast again to fold them away; putting on one pair takes off the others.
namespace
{
    constexpr uint32 SPELL_SERAPH_WINGS[] = { 94700, 94701, 94702, 94703 };
}

class spell_titan_seraph_wings : public SpellScript
{
    PrepareSpellScript(spell_titan_seraph_wings);

    // Already wearing these wings: fold them away instead of casting.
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

    void TakeOffOthers()
    {
        if (Unit* caster = GetCaster())
            for (uint32 spellId : SPELL_SERAPH_WINGS)
                if (spellId != GetSpellInfo()->Id)
                    caster->RemoveAurasDueToSpell(spellId);
    }

    void Register() override
    {
        OnCheckCast += SpellCheckCastFn(spell_titan_seraph_wings::CheckCast);
        OnCast += SpellCastFn(spell_titan_seraph_wings::TakeOffOthers);
    }
};

void AddSC_cosmetics()
{
    RegisterSpellScript(spell_titan_seraph_wings);
}
