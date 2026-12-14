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

// The Hero's totem bar (Emberforge_Resources' Totems.lua). The client shows its own totem bar (the multi-cast bar)
// to Shamans only, so a Hero could not choose what Call of the Elements, the Ancestors and the Spirits drop. The
// add-on draws a bar of its own; this tells it the Hero's Calls, Totemic Recall and best known totem of every rank
// chain by element, and keeps its choices where the Calls read them: the multi-cast action buttons (132-143, four
// a Call, Earth, Fire, Water, Air: Spell::EffectCastButtons, which drops the best totem of an empty one's element).
//
// Requests (whispers to oneself in the addon language, prefix EFTB): LIST; SET,<slot 0-11>,<spell or 0>.
// Answers: C,<call>,... (the Calls known), R,<Totemic Recall or 0>, T,<element>,<totem>,... (each element's totems,
// best ranks), A,<spell>,... (the 12 slots, 0 empty).

#include <algorithm>
#include <array>
#include "Chat.h"
#include "DBCStores.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringConvert.h"
#include "StringFormat.h"
#include "Tokenize.h"
#include "runes.h"

namespace
{
    constexpr char const* PREFIX = "EFTB";
    constexpr uint8 FIRST_BUTTON = 132;     // the multi-cast buttons: Call of the Elements' 132-135, then 136, 140
    constexpr uint8 SLOTS = 12;
    constexpr uint32 ELEMENTS = 4;          // the bar's order: Earth, Fire, Water, Air
    constexpr uint32 CALLS[] = { 66842, 66843, 66844 };     // of the Elements, the Ancestors, the Spirits
    constexpr uint32 TOTEMIC_RECALL = 36936;

    void Send(Player* player, std::string const& payload)
    {
        WorldPacket data;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player,
            std::string(PREFIX) + '\t' + payload);
        player->SendDirectMessage(&data);
    }

    // A totem the Calls can drop: its element on the bar (0-3), or -1.
    int32 Element(SpellInfo const* info)
    {
        if (!info || !info->HasAttribute(SPELL_ATTR7_CAN_BE_MULTI_CAST))
            return -1;
        // A rune's totem in a totem's place (the Rising Tide's Tidewell Totem): the element of the one it stands for.
        if (uint32 const base = LegendaryRunes::StandsFor(info->Id); base && base != info->GetFirstRankSpell()->Id)
            return Element(sSpellMgr->GetSpellInfo(base));
        for (SpellEffectInfo const& effect : info->Effects)
        {
            if (effect.Effect != SPELL_EFFECT_SUMMON)
                continue;
            SummonPropertiesEntry const* properties = sSummonPropertiesStore.LookupEntry(effect.MiscValueB);
            if (!properties)
                continue;
            switch (properties->Slot)
            {
                case SUMMON_SLOT_TOTEM_EARTH: return 0;
                case SUMMON_SLOT_TOTEM_FIRE: return 1;
                case SUMMON_SLOT_TOTEM_WATER: return 2;
                case SUMMON_SLOT_TOTEM_AIR: return 3;
                default: break;
            }
        }
        return -1;
    }

    // The Hero's best rank of every totem, by element, sorted by spell for a steady order.
    std::array<std::vector<uint32>, ELEMENTS> KnownTotems(Player* player)
    {
        std::array<std::vector<uint32>, ELEMENTS> totems;
        for (auto const& [spellId, spell] : player->GetSpellMap())
        {
            if (spell->State == PLAYERSPELL_REMOVED || !spell->Active)    // a rune's stand-in hides its base
                continue;
            int32 const element = Element(sSpellMgr->GetSpellInfo(spellId));
            if (element < 0)
                continue;
            uint32 const next = sSpellMgr->GetNextSpellInChain(spellId);
            if (next && player->HasSpell(next))
                continue;
            totems[element].push_back(spellId);
        }
        for (std::vector<uint32>& list : totems)
            std::sort(list.begin(), list.end(), [](uint32 a, uint32 b)
            {
                return sSpellMgr->GetFirstSpellInChain(a) < sSpellMgr->GetFirstSpellInChain(b);
            });
        return totems;
    }

    void SendList(Player* player)
    {
        std::string calls = "C";
        for (uint32 call : CALLS)
            if (player->HasSpell(call))
                calls += Acore::StringFormat(",{}", call);
        Send(player, calls);
        Send(player, Acore::StringFormat("R,{}", player->HasSpell(TOTEMIC_RECALL) ? TOTEMIC_RECALL : 0));

        std::array<std::vector<uint32>, ELEMENTS> const totems = KnownTotems(player);
        for (uint32 element = 0; element < ELEMENTS; ++element)
        {
            std::string line = Acore::StringFormat("T,{}", element);
            for (uint32 totem : totems[element])
                line += Acore::StringFormat(",{}", totem);
            Send(player, line);
        }

        std::string slots = "A";
        for (uint8 slot = 0; slot < SLOTS; ++slot)
        {
            ActionButton const* button = player->GetActionButton(FIRST_BUTTON + slot);
            uint32 const spell = button && button->GetType() == ACTION_BUTTON_SPELL ? button->GetAction() : 0;
            slots += Acore::StringFormat(",{}", spell);
        }
        Send(player, slots);
    }

    // A slot set to a totem of its element the Hero knows (or emptied: the Call drops the element's best).
    void SetSlot(Player* player, uint32 slot, uint32 spellId)
    {
        if (slot >= SLOTS)
            return;
        if (!spellId)
            player->removeActionButton(FIRST_BUTTON + slot);
        else if (player->HasSpell(spellId) && Element(sSpellMgr->GetSpellInfo(spellId)) == int32(slot % ELEMENTS))
            player->addActionButton(FIRST_BUTTON + slot, spellId, ACTION_BUTTON_SPELL);
        SendList(player);
    }
}

class titan_totem_bar : public PlayerScript
{
public:
    titan_totem_bar() : PlayerScript("titan_totem_bar", { PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT }) { }

    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;

        std::string_view const request = std::string_view(msg).substr(prefix.size());
        if (request == "LIST")
            SendList(player);
        else if (request.starts_with("SET,"))
        {
            std::vector<std::string_view> const fields = Acore::Tokenize(request.substr(4), ',', false);
            if (fields.size() == 2)
            {
                Optional<uint32> const slot = Acore::StringTo<uint32>(fields[0]);
                Optional<uint32> const spell = Acore::StringTo<uint32>(fields[1]);
                if (slot && spell)
                    SetSlot(player, *slot, *spell);
            }
        }
        return false;
    }
};

void AddSC_totem_bar()
{
    new titan_totem_bar();
}
