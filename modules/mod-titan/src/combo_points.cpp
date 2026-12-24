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

#include "combo_points.h"
#include "Player.h"
#include "runes.h"
#include "ScriptMgr.h"
#include "Spell.h"
#include "SpellAuraEffects.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellScript.h"
#include <array>

namespace
{
    // The talents' ranks (client-patch/patch_talents.py, patch_monk_talents.py), each rank's % in it.
    constexpr std::array<uint32, 3> TALENT_ANCIENT_TEACHINGS = { 90579, 90580, 90581 };
    constexpr std::array<uint32, 3> TALENT_SHATTERED_SOULS = { 90529, 90530, 90531 };
    constexpr std::array<uint32, 2> TALENT_ENERGY_BURST = { 90481, 90482 };
    constexpr uint32 RELENTLESS_STRIKES_ICON = 559;     // its ranks' (the core's own test: Spell.cpp)
    constexpr uint8 ENERGY_BURST_POINTS = 5;

    template <std::size_t N>
    int32 TalentValue(Unit const* unit, std::array<uint32, N> const& ranks)
    {
        int32 value = 0;
        for (uint32 rank : ranks)
            if (AuraEffect const* effect = unit->GetAuraEffect(rank, EFFECT_0))
                value = effect->GetAmount();
        return value;
    }
}

int32 ComboPoints::RefundChance(Unit const* unit)
{
    return std::max(TalentValue(unit, TALENT_ANCIENT_TEACHINGS), TalentValue(unit, TALENT_SHATTERED_SOULS));
}

void ComboPoints::Refund(Unit* unit, Unit* target, uint8 points)
{
    // A player's combo points are their own (Unit::RetargetComboPoints): back even when the target died.
    if (points && roll_chance_i(RefundChance(unit)))
        unit->AddComboPoints(target && target->IsAlive() ? target : nullptr, points);
}

void ComboPoints::Spent(Unit* unit, uint8 points, SpellInfo const* finisher)
{
    if (!points)
        return;
    // Relentless Strikes: the core's target trigger reaches the Rogue's own finishers only.
    for (AuraEffect const* effect : unit->GetAuraEffectsByType(SPELL_AURA_ADD_TARGET_TRIGGER))
    {
        SpellInfo const* talent = effect->GetSpellInfo();
        if (talent->SpellIconID != RELENTLESS_STRIKES_ICON || (finisher && effect->IsAffectedOnSpell(finisher)))
            continue;
        SpellEffectInfo const& info = talent->Effects[effect->GetEffIndex()];
        float chance = float(info.BasePoints + 1) + info.PointsPerComboPoint * float(points);
        if (info.TriggerSpell && roll_chance_f(chance))
            unit->CastSpell(unit, info.TriggerSpell, true);
    }
    if (points >= ENERGY_BURST_POINTS)
        if (int32 energy = TalentValue(unit, TALENT_ENERGY_BURST))
            unit->EnergizeBySpell(unit, TALENT_ENERGY_BURST[0], energy, POWER_ENERGY);
    // The Duelist's Rounds in the Chamber.
    LegendaryRunes::FinisherSpent(unit, points);
}

// The game's own finishers (Eviscerate, Ferocious Bite, Slice and Dice...): it takes their combo points after the
// cast, so the refund comes a moment later, on whatever the player targets then.
class titan_combo_point_refund : public PlayerScript
{
public:
    titan_combo_point_refund() : PlayerScript("titan_combo_point_refund", { PLAYERHOOK_ON_SPELL_CAST }) { }

    void OnPlayerSpellCast(Player* player, Spell* spell, bool /*skipCheck*/) override
    {
        if (spell->IsTriggered() || !spell->GetSpellInfo()->NeedsComboPoints())
            return;
        uint8 points = player->GetComboPoints();
        if (!points)
            return;
        ComboPoints::Spent(player, points, spell->GetSpellInfo());
        if (!roll_chance_i(ComboPoints::RefundChance(player)))
            return;
        player->m_Events.AddEventAtOffset([player, points]()
        {
            Unit* target = player->GetSelectedUnit();
            player->AddComboPoints(target && target->IsAlive() && target != player ? target : nullptr, points);
        }, 1ms);
    }
};

// Honor Among Thieves (51698, 51700, 51701; with the core's spell_rog_honor_among_thieves): a party member's critical
// strike awards the rogue a combo point. A Hero's own critical strikes do not: a Hero crits with every class's spells,
// so their own crits filled the combo points by themselves.
class spell_titan_honor_among_thieves : public AuraScript
{
    PrepareAuraScript(spell_titan_honor_among_thieves);

    bool PartyOnly(ProcEventInfo& /*eventInfo*/)
    {
        Unit* caster = GetCaster();
        return !caster || GetTarget() != caster || caster->getClass() != CLASS_PALADIN;
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_honor_among_thieves::PartyOnly);
    }
};

void AddSC_combo_points()
{
    new titan_combo_point_refund();
    RegisterSpellScript(spell_titan_honor_among_thieves);
}
