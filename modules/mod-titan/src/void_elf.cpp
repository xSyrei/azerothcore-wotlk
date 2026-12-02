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

#include "Creature.h"
#include "DataMap.h"
#include "GameTime.h"
#include "MotionMaster.h"
#include "ObjectAccessor.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "ScriptedCreature.h"
#include "SpellScript.h"
#include "SpellScriptLoader.h"
#include "TemporarySummon.h"

// The Void Elf (race 9, the Goblin's ChrRaces row: client-patch/patch_void_elf.py, titan_void_elf.sql) and its
// racials (client-patch/patch_player.py): taught at every login, so a change reaches every Void Elf.
// - Spatial Rift: the first cast opens a rift that drifts up to 35 yards ahead (stopping at walls) and lasts 8 sec;
//   the second steps through it. Its 2 min cooldown starts once the rift is used or collapses (8 sec, or the Hero
//   more than 50 yards from it), not on opening it.
// - Entropic Embrace (a proc, spell_proc: 1.5 a minute), Chill of Night, Preternatural Calm: their auras.
// - Ethereal Connection (transmogrification 50% cheaper): taught once ETHEREAL_CONNECTION is on, when the server has
//   transmogrification (it reads the aura's amount, 50); off until then, and taken from anyone who has it.
namespace
{
    constexpr uint32 SPELL_SPATIAL_RIFT = 94600, SPELL_ENTROPIC_EMBRACE = 94601, SPELL_CHILL_OF_NIGHT = 94603,
        SPELL_PRETERNATURAL_CALM = 94604, SPELL_ETHEREAL_CONNECTION = 94605;
    constexpr uint32 NPC_SPATIAL_RIFT = 913700;
    constexpr bool ETHEREAL_CONNECTION = false;             // on once transmogrification exists
    constexpr float RIFT_RANGE = 35.0f, RIFT_LEASH = 50.0f;
    constexpr float RIFT_SPEED = 14.0f;                     // yards a second: 35 yards in 2.5 sec
    constexpr float BASE_RUN_SPEED = 7.0f;                  // a creature's run speed at a rate of 1
    constexpr uint32 RIFT_MS = 8000, RIFT_COOLDOWN_MS = 120000;
    constexpr Milliseconds RIFT_WATCH = 250ms;

    struct Rift : DataMap::Base
    {
        ObjectGuid Body;
        uint32 Until = 0;
    };

    Rift* RiftOf(Player* player)
    {
        return player->CustomData.GetDefault<Rift>("titan_spatial_rift");
    }

    Creature* OpenRift(Player* player)
    {
        Rift* rift = RiftOf(player);
        if (!rift->Body || GameTime::GetGameTimeMS().count() >= rift->Until)
            return nullptr;
        Creature* body = ObjectAccessor::GetCreature(*player, rift->Body);
        return body && body->IsInWorld() ? body : nullptr;
    }

    // The rift gone (used or collapsed): its body away and Spatial Rift's cooldown begun, on the client too.
    void Close(Player* player)
    {
        Rift* rift = RiftOf(player);
        if (Creature* body = rift->Body ? ObjectAccessor::GetCreature(*player, rift->Body) : nullptr)
            body->DespawnOrUnsummon();
        rift->Body.Clear();
        rift->Until = 0;
        player->AddSpellCooldown(SPELL_SPATIAL_RIFT, 0, RIFT_COOLDOWN_MS);
        WorldPacket data;
        player->BuildCooldownPacket(data, SPELL_COOLDOWN_FLAG_NONE, SPELL_SPATIAL_RIFT, RIFT_COOLDOWN_MS);
        player->SendDirectMessage(&data);
    }

    // While the rift stands: it collapses at its end or once the Hero is too far from it.
    void Watch(ObjectGuid playerGuid, ObjectGuid body)
    {
        Player* player = ObjectAccessor::FindPlayer(playerGuid);
        if (!player || RiftOf(player)->Body != body)
            return;
        Creature* rift = OpenRift(player);
        if (!rift || rift->GetMapId() != player->GetMapId() || player->GetExactDist(rift) > RIFT_LEASH)
        {
            Close(player);
            return;
        }
        player->m_Events.AddEventAtOffset([playerGuid, body]() { Watch(playerGuid, body); }, RIFT_WATCH);
    }

    void Open(Player* player)
    {
        Position dest = player->GetFirstCollisionPosition(RIFT_RANGE, 0.0f);
        TempSummon* body = player->SummonCreature(NPC_SPATIAL_RIFT, player->GetPosition(),
            TEMPSUMMON_TIMED_DESPAWN, RIFT_MS);
        if (!body)
            return;
        body->SetSpeed(MOVE_RUN, RIFT_SPEED / BASE_RUN_SPEED);
        body->GetMotionMaster()->MovePoint(0, dest);
        Rift* rift = RiftOf(player);
        rift->Body = body->GetGUID();
        rift->Until = GameTime::GetGameTimeMS().count() + RIFT_MS;
        ObjectGuid playerGuid = player->GetGUID(), bodyGuid = body->GetGUID();
        player->m_Events.AddEventAtOffset([playerGuid, bodyGuid]() { Watch(playerGuid, bodyGuid); }, RIFT_WATCH);
    }

    void Step(Player* player, Creature* rift)
    {
        player->NearTeleportTo(rift->GetPositionX(), rift->GetPositionY(), rift->GetPositionZ(),
            player->GetOrientation());
        Close(player);
    }

    void TeachRacials(Player* player)
    {
        if (player->getRace(true) != RACE_VOID_ELF)
            return;
        for (uint32 spellId : { SPELL_SPATIAL_RIFT, SPELL_ENTROPIC_EMBRACE, SPELL_CHILL_OF_NIGHT,
                SPELL_PRETERNATURAL_CALM })
            if (!player->HasSpell(spellId))
                player->learnSpell(spellId);
        if (ETHEREAL_CONNECTION && !player->HasSpell(SPELL_ETHEREAL_CONNECTION))
            player->learnSpell(SPELL_ETHEREAL_CONNECTION);
        else if (!ETHEREAL_CONNECTION && player->HasSpell(SPELL_ETHEREAL_CONNECTION))
            player->removeSpell(SPELL_ETHEREAL_CONNECTION, SPEC_MASK_ALL, false);
    }
}

// Spatial Rift: open the rift, or step through the open one.
class spell_titan_spatial_rift : public SpellScript
{
    PrepareSpellScript(spell_titan_spatial_rift);

    void HandleDummy(SpellEffIndex /*effIndex*/)
    {
        Player* player = GetCaster() ? GetCaster()->ToPlayer() : nullptr;
        if (!player)
            return;
        if (Creature* rift = OpenRift(player))
            Step(player, rift);
        else
            Open(player);
    }

    void Register() override
    {
        OnEffectHit += SpellEffectFn(spell_titan_spatial_rift::HandleDummy, EFFECT_0, SPELL_EFFECT_DUMMY);
    }
};

// The rift: drifts where Spatial Rift sends it, out of reach, does nothing else.
struct npc_titan_spatial_rift : public ScriptedAI
{
    npc_titan_spatial_rift(Creature* creature) : ScriptedAI(creature) { }

    void Reset() override { }
    void AttackStart(Unit* /*who*/) override { }
    void MoveInLineOfSight(Unit* /*who*/) override { }
    void UpdateAI(uint32 /*diff*/) override { }
};

class titan_void_elf_player : public PlayerScript
{
public:
    titan_void_elf_player() : PlayerScript("titan_void_elf_player", { PLAYERHOOK_ON_LOGIN }) { }

    void OnPlayerLogin(Player* player) override
    {
        TeachRacials(player);
    }
};

void AddSC_void_elf()
{
    RegisterSpellScript(spell_titan_spatial_rift);
    RegisterCreatureAI(npc_titan_spatial_rift);
    new titan_void_elf_player();
}
