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
#include "item_use.h"
#include "Player.h"
#include "runes.h"
#include "ScriptMgr.h"
#include "wildcard.h"

// Runic Enhancement Unlearning Scroll (910060, titan_rune_unlearning_scroll.sql): lets go of both of the active
// specialization's Legendary Runes and their modifiers (LegendaryRunes::Unbind), and the rune panel opens to bind
// again. Sold by the Keeper of the Ember for 7,500 Emberspark (prestige.cpp). Kept when there is nothing to unbind,
// or in combat.
class item_titan_rune_unlearning_scroll : public ItemScript
{
public:
    item_titan_rune_unlearning_scroll() : ItemScript("item_titan_rune_unlearning_scroll") { }

    bool OnUse(Player* player, Item* item, SpellCastTargets const& /*targets*/) override
    {
        EndItemUse(player, item);
        ChatHandler chat(player->GetSession());
        char const* refused = nullptr;
        if (!Wildcard::IsHero(player))
            refused = "Only a Hero has Legendary Runes.";
        else if (player->IsInCombat())
            refused = "You can't unbind your runes in combat.";
        else if (!LegendaryRunes::Unbind(player, 0))
            refused = "Your current specialization has no Legendary Rune bound.";
        if (refused)
        {
            chat.SendSysMessage(refused);
            player->SendEquipError(EQUIP_ERR_CANT_DO_RIGHT_NOW, item, nullptr);
            return true;
        }
        uint32 count = 1;
        player->DestroyItemCount(item, count, true);
        return true;
    }
};

void AddSC_item_titan_rune_unlearning_scroll()
{
    new item_titan_rune_unlearning_scroll();
}
