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

#include "BattlefieldMgr.h"
#include "SpellAuraEffects.h"
#include "DBCStores.h"
#include "Player.h"
#include "PlayerScript.h"
#include "ScriptMgr.h"
#include "SpellInfo.h"

// Any mount anywhere: a flying mount can be summoned in Azeroth (and in a no-fly area, or in Northrend without Cold
// Weather Flying) as a ground mount, at its ground speed (every flying mount also carries
// SPELL_AURA_MOD_INCREASE_MOUNTED_SPEED). It flies only in Outland and Northrend, where flying is allowed there:
// - its SPELL_ATTR4_ONLY_FLYING_AREAS goes at startup (here), and from the client's Spell.dbc
//   (client-patch/patch_spells.py, clear_mount_flying_areas), which refuses it by that too;
// - Spell::CheckCast no longer refuses a mount in a no-fly area, and AuraEffect::HandleAuraModIncreaseFlightSpeed
//   lets it fly only if Player::canFlyInZone (its hook below: Outland or Northrend, the area flyable, no
//   battlefield forbidding it; the core then asks Cold Weather Flying in Northrend);
// - crossing into or out of a no-fly area on one turns its flight off or back on.
namespace MountAnywhere
{
    // Flying allowed for a flying mount here: Outland or Northrend, a flyable area, no battlefield against it.
    bool Flyable(Player* player, uint32 mapId, uint32 zoneId)
    {
        uint32 map = GetVirtualMapForMapAndZone(mapId, zoneId);
        if (map != 530 && map != 571)
            return false;
        AreaTableEntry const* area = sAreaTableStore.LookupEntry(player->GetAreaId());
        if (!area)
            area = sAreaTableStore.LookupEntry(zoneId);
        if (!area || !area->IsFlyable() || (area->flags & AREA_FLAG_NO_FLY_ZONE))
            return false;
        Battlefield* battlefield = sBattlefieldMgr->GetBattlefieldToZoneId(zoneId);
        return !battlefield || battlefield->CanFlyIn();
    }

    // The flying mount the player is on, if any.
    SpellInfo const* FlyingMount(Player* player)
    {
        for (AuraEffect const* effect : player->GetAuraEffectsByType(SPELL_AURA_MOD_INCREASE_MOUNTED_FLIGHT_SPEED))
            if (effect->GetSpellInfo()->HasAura(SPELL_AURA_MOUNTED))
                return effect->GetSpellInfo();
        return nullptr;
    }
}

class titan_mount_anywhere_spells : public GlobalScript
{
public:
    titan_mount_anywhere_spells() : GlobalScript("titan_mount_anywhere_spells",
        { GLOBALHOOK_ON_LOAD_SPELL_CUSTOM_ATTR }) { }

    void OnLoadSpellCustomAttr(SpellInfo* spellInfo) override
    {
        if (spellInfo->HasAttribute(SPELL_ATTR4_ONLY_FLYING_AREAS) && spellInfo->HasAura(SPELL_AURA_MOUNTED))
            spellInfo->AttributesEx4 &= ~SPELL_ATTR4_ONLY_FLYING_AREAS;
    }
};

class titan_mount_anywhere : public PlayerScript
{
public:
    titan_mount_anywhere() : PlayerScript("titan_mount_anywhere",
        { PLAYERHOOK_ON_CAN_PLAYER_FLY_IN_ZONE, PLAYERHOOK_ON_UPDATE_AREA }) { }

    bool OnPlayerCanFlyInZone(Player* player, uint32 mapId, uint32 zoneId, SpellInfo const* bySpell) override
    {
        if (!bySpell || !bySpell->HasAura(SPELL_AURA_MOUNTED))
            return true;
        return MountAnywhere::Flyable(player, mapId, zoneId);
    }

    void OnPlayerUpdateArea(Player* player, uint32 /*oldArea*/, uint32 /*newArea*/) override
    {
        if (player->IsGameMaster() || !player->IsMounted())
            return;
        SpellInfo const* mount = MountAnywhere::FlyingMount(player);
        if (!mount)
            return;
        bool fly = player->canFlyInZone(player->GetMapId(), player->GetZoneId(), mount);
        if (fly != player->CanFly())
            player->SetCanFly(fly);
    }
};

void AddSC_titan_mount_anywhere()
{
    new titan_mount_anywhere_spells();
    new titan_mount_anywhere();
}
