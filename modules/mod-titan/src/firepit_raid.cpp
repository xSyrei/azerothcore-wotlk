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

#include "firepit.h"
#include "Chat.h"
#include "CommandScript.h"
#include "Creature.h"
#include "GameObject.h"
#include "Group.h"
#include "InstanceSaveMgr.h"
#include "Map.h"
#include "MapMgr.h"
#include "ObjectAccessor.h"
#include "Player.h"
#include "Random.h"
#include "ScriptMgr.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "TemporarySummon.h"
#include "Containers.h"
#include <algorithm>
#include <cmath>
#include <mutex>
#include <unordered_map>
#include <vector>

// The Firepit's test raid (.fpraid, GM): the GM's group (10 at most) taken into a fresh Icecrown Citadel 10 (normal)
// of its own, straight into Lord Marrowgar's room, whatever their level (the map's own entry rules aside: the core's
// InstanceOverride::Destination sends them to it, through firepit.cpp's). Only Marrowgar is there: the hallway's
// trash is gone, his room's ice walls stay shut, and the run ends with him (60 sec after he dies or the group wipes,
// everyone is sent back where they stood, alive; a Hero who releases their spirit at once). Nothing drops, no
// experience; each .fpraid is a new instance.
//
// The raid is scaled as a dungeon is (dungeon_scaling.cpp: the group's lowest level, its damage passes), then by
// the test's: his health set outright, BOSS_HEALTH (150 million) for a full 10, times .fpraid's health (1 unless
// given), by the group's size (GroupShare); all of the raid's damage DAMAGE_DEFAULT times (or .fpraid's). His spells
// are not capped (dungeon_scaling's SpellCap), and his own (Bone Storm, Coldflame) not cut by his damage modifier
// (only Saber Lash, a weapon's).
//
// Over the core's fight (boss_lord_marrowgar.cpp, untouched), supercharged:
// - Bone Spike Barrage: another Bone Spike Graveyard every 12 sec, Bone Storm or not;
// - Coldflame Nova: every 25 sec (not in Bone Storm), 2 sec after his warning, eight lines of Coldflame from him;
// - Storm Surge: in Bone Storm, every 5 sec four more lines from where he is, turned from his own;
// - Bone Shrapnel: every 16 sec three Heroes (never his target) under a 6 yard circle, 3 sec: 45% of the health of
//   everyone in it;
// - Splintering Spikes: a Bone Spike broken bursts 3 sec later, 8 yards about it: 35%;
// - Splintered Fury: at 75%, 50% and 25% health his damage 15% more (each time), and a Bone Quake: 4 sec to get
//   within 16 yards of where he stands (the safe circle) or take 75%, then a Coldflame Nova from him;
// - Death Throes: under 20%, Bone Shrapnel every 8 sec on five.
// The shares grow with the damage multiplier (over its default) and his fury, never past 95%.
namespace
{
    constexpr uint32 MAP_ICC = 631;
    constexpr uint32 NPC_MARROWGAR = 36612;
    constexpr uint32 NPC_BONE_SPIKES[] = { 36619, 38711, 38712 };
    constexpr uint32 GO_ICEWALLS[] = { 201910, 201911 };     // his room's way on (opened as he dies)
    constexpr uint8 MOST_PLAYERS = 10;
    constexpr float BOSS_HEALTH = 150000000.0f;     // his, a full 10's (whatever their level)
    constexpr float HEALTH_DEFAULT = 1.0f, DAMAGE_DEFAULT = 1.5f;
    constexpr float MULTIPLIER_LEAST = 0.01f, MULTIPLIER_MOST = 20.0f;
    constexpr char const* DATA_KEY = "titan_fpraid";

    // His room: west of its gate (his own script's line), the group set down inside it facing him.
    constexpr float GATE_X = -337.0f;
    Position const ARRIVAL(-352.0f, 2211.0f, 42.6f, float(M_PI));
    constexpr float ARRIVAL_SPREAD = 2.5f;

    constexpr uint32 RETURN_MS = 60000;         // after the kill or the wipe
    constexpr uint32 IDLE_MS = 20 * 60000;      // no pull this long: everyone home

    // The core's spells he casts for us.
    constexpr uint32 SPELL_BONE_SPIKE_GRAVEYARD = 69057;
    constexpr uint32 SPELL_BONE_STORM = 69076;
    constexpr uint32 SPELL_COLDFLAME_LINE = 72701;      // 72701-72704: a Coldflame summoned at a point, off his facing
    constexpr uint32 SPELL_LOG_SHRAPNEL = 69062;        // the combat log's names: Impale
    constexpr uint32 SPELL_LOG_QUAKE = 69075;           // Bone Storm
    constexpr uint32 SPELL_EXPLOSION = 60081, SPELL_DUST_BLAST = 63360;
    constexpr uint32 SPELL_SHAKE_SMALL = 47533, SPELL_SHAKE_MEDIUM = 44762;
    constexpr uint32 NPC_ERUPTION = 910141;             // titan_firepit.sql: invisible, a look's source

    // The Firepit's floor decals (titan_firepit.sql): a circle's outline in red (danger) or green (safe), and its
    // timer filling to the edge over the warning (3 or 4 sec).
    constexpr uint32 GO_DANGER_CIRCLE = 910160, GO_SAFE_CIRCLE = 910176;
    constexpr uint32 GO_DANGER_TIMER_3S = 910642, GO_DANGER_TIMER_4S = 910690, GO_SAFE_TIMER_4S = 910698;
    constexpr float DECAL_LIFT = 0.15f;

    constexpr uint32 SPIKE_EVERY_MS = 12000;
    constexpr uint32 NOVA_EVERY_MS = 25000, NOVA_WARNING_MS = 2000;
    constexpr uint32 SURGE_EVERY_MS = 5000;
    constexpr uint32 SHRAPNEL_EVERY_MS = 16000, SHRAPNEL_THROES_MS = 8000;
    constexpr uint8 SHRAPNEL_TARGETS = 3, SHRAPNEL_THROES_TARGETS = 5;
    constexpr float SHRAPNEL_RADIUS = 6.0f, SHRAPNEL_SHARE = 0.45f;
    constexpr uint32 SHRAPNEL_MS = 3000;
    constexpr float SPLINTER_RADIUS = 8.0f, SPLINTER_SHARE = 0.35f;
    constexpr uint32 SPLINTER_MS = 3000;
    constexpr float QUAKE_SAFE_RADIUS = 16.0f, QUAKE_SHARE = 0.75f;
    constexpr uint32 QUAKE_MS = 4000;
    constexpr uint8 FURY_THRESHOLDS[] = { 75, 50, 25 };
    constexpr float FURY_DAMAGE = 0.15f;
    constexpr uint8 THROES_BELOW = 20;
    constexpr float SHARE_MOST = 0.95f;

    // What .fpraid set up for an instance (until its map is made), and who goes where (the core's hook asks, from
    // any thread).
    struct Setup
    {
        float health = HEALTH_DEFAULT;
        float damage = DAMAGE_DEFAULT;
        uint8 players = 1;
    };

    std::mutex registryLock;
    std::unordered_map<uint32, Setup> setups;
    std::unordered_map<ObjectGuid, uint32> destinations;
    std::unordered_map<ObjectGuid, WorldLocation> homes;
    std::vector<ObjectGuid> released;                       // ghosts to bring back (the world's thread)
    std::vector<std::pair<ObjectGuid, uint32>> unbinds;     // their binds to the test's instance to drop

    enum class Stage : uint8
    {
        Waiting,
        Fighting,
        Over,
    };

    struct Blast
    {
        Position at;
        float radius = 0.0f;
        float share = 0.0f;
        uint32 ms = 0;
        bool safe = false;                      // the circle the only safety: everyone outside it is hit
        bool nova = false;                      // a Coldflame Nova from him as it lands
        uint32 log = SPELL_LOG_SHRAPNEL;
        SpellSchoolMask school = SPELL_SCHOOL_MASK_NORMAL;
        std::vector<ObjectGuid> markers;
    };

    // The test raid's own state, on its map (its thread's).
    struct Raid : public DataMap::Base
    {
        float health = BOSS_HEALTH;             // his, the group's share counted
        float damage = DAMAGE_DEFAULT;
        float fury = 0.0f;                      // Splintered Fury's damage on top
        Stage stage = Stage::Waiting;
        ObjectGuid boss;
        std::vector<ObjectGuid> hallway;        // trash to take away (seen as each was added)
        uint32 idleMs = 0, overMs = 0;
        uint32 spikeMs = 0, novaMs = 0, novaWarnMs = 0, surgeMs = 0, shrapnelMs = 0;
        uint8 furyPassed = 0;
        bool killed = false;
        std::vector<Blast> blasts;
    };

    // A full 10 takes all of his health, fewer less: (2 + players) / 12 (5: 58%; one: 25%).
    float GroupShare(uint8 players)
    {
        return float(2 + std::clamp<uint8>(players, 1, MOST_PLAYERS)) / float(2 + MOST_PLAYERS);
    }

    Raid* RaidOf(Map const* map)
    {
        return map && map->GetId() == MAP_ICC ? map->CustomData.Get<Raid>(DATA_KEY) : nullptr;
    }

    bool IsBoneSpike(uint32 entry)
    {
        return std::find(std::begin(NPC_BONE_SPIKES), std::end(NPC_BONE_SPIKES), entry) != std::end(NPC_BONE_SPIKES);
    }

    void Announce(Map* map, std::string const& text)
    {
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                ChatHandler(player->GetSession()).SendSysMessage("|cffff7f27Firepit Raid:|r " + text);
    }

    std::vector<Player*> Living(Map* map)
    {
        std::vector<Player*> heroes;
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (player->IsAlive() && !player->IsGameMaster())
                    heroes.push_back(player);
        return heroes;
    }

    float FloorAt(Map* map, Position const& at)
    {
        float z = map->GetHeight(at.GetPositionX(), at.GetPositionY(), at.GetPositionZ() + 2.0f);
        return std::fabs(z - at.GetPositionZ()) > 4.0f ? at.GetPositionZ() : z;
    }

    // A floor decal at its size (set before it joins the map: the client draws it at the size first sent).
    GameObject* Lay(Map* map, uint32 entry, Position const& at, float scale)
    {
        GameObject* go = new GameObject();
        if (!go->Create(map->GenerateLowGuid<HighGuid::GameObject>(), entry, map, PHASEMASK_NORMAL,
            at.GetPositionX(), at.GetPositionY(), FloorAt(map, at) + DECAL_LIFT, 0.0f,
            G3D::Quat(0.0f, 0.0f, 0.0f, 1.0f), 100, GO_STATE_READY))
        {
            delete go;
            return nullptr;
        }
        go->SetObjectScale(scale);
        go->SetRespawnTime(0);
        go->SetSpawnedByDefault(false);
        if (!map->AddToMap(go))
        {
            delete go;
            return nullptr;
        }
        return go;
    }

    void Look(Map* map, Position const& at, uint32 spell)
    {
        if (TempSummon* source = map->SummonCreature(NPC_ERUPTION, at, nullptr, 3000))
        {
            source->SetFaction(35);
            source->CastSpell(source, spell, true);
        }
    }

    // A warned circle on the floor: danger (get out) or safe (get in).
    void Warn(Map* map, Raid* raid, Position const& at, float radius, uint32 ms, float share, bool safe, uint32 log,
        SpellSchoolMask school, bool nova = false)
    {
        Blast blast;
        blast.at = at;
        blast.radius = radius;
        blast.share = share;
        blast.ms = ms;
        blast.safe = safe;
        blast.nova = nova;
        blast.log = log;
        blast.school = school;
        uint32 timer = safe ? GO_SAFE_TIMER_4S : ms >= 4000 ? GO_DANGER_TIMER_4S : GO_DANGER_TIMER_3S;
        for (uint32 entry : { safe ? GO_SAFE_CIRCLE : GO_DANGER_CIRCLE, timer })
            if (GameObject* go = Lay(map, entry, at, radius))
                blast.markers.push_back(go->GetGUID());
        raid->blasts.push_back(blast);
    }

    // A share of the Hero's maximum health, under the spell's name in the combat log.
    void Hurt(Unit* attacker, Player* hero, float share, uint32 logSpell, SpellSchoolMask school)
    {
        if (!attacker || !hero->IsAlive())
            return;
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        DamageInfo damage(attacker, hero, uint32(float(hero->GetMaxHealth()) * share), spell, school,
            SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
            damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
    }

    // A mechanic's share: grown by the damage multiplier over its default and his fury.
    float Share(Raid const* raid, float share)
    {
        return std::min(SHARE_MOST, share * raid->damage / DAMAGE_DEFAULT * (1.0f + raid->fury));
    }

    // Lines of Coldflame from him (the core's own: each runs off his facing as it is summoned), `count` evenly about
    // him from `offset`.
    void ColdflameLines(Creature* boss, uint8 count, float offset)
    {
        float x = boss->GetPositionX(), y = boss->GetPositionY(), z = boss->GetPositionZ() + 2.5f;
        float facing = boss->GetOrientation();
        for (uint8 i = 0; i < count; ++i)
        {
            float angle = Position::NormalizeOrientation(offset + 2.0f * float(M_PI) * float(i) / float(count));
            float nx = x + 2.5f * std::cos(angle), ny = y + 2.5f * std::sin(angle);
            if (!boss->IsWithinLOS(nx, ny, z))
                continue;
            boss->SetOrientation(angle);
            boss->CastSpell(nx, ny, z, SPELL_COLDFLAME_LINE + (i % 4), true);
        }
        boss->SetOrientation(facing);
    }

    void Detonate(Map* map, Raid* raid, Blast const& blast)
    {
        for (ObjectGuid const& guid : blast.markers)
            if (GameObject* go = map->GetGameObject(guid))
                go->Delete();
        Creature* boss = map->GetCreature(raid->boss);
        if (!boss || !boss->IsAlive() || raid->stage != Stage::Fighting)
            return;
        Look(map, blast.at, blast.safe ? SPELL_DUST_BLAST : SPELL_EXPLOSION);
        for (Player* hero : Living(map))
        {
            bool inside = hero->GetExactDist2d(&blast.at) <= blast.radius;
            if (inside != blast.safe)
                Hurt(boss, hero, Share(raid, blast.share), blast.log, blast.school);
            if (inside || blast.safe)
                hero->CastSpell(hero, blast.safe ? SPELL_SHAKE_MEDIUM : SPELL_SHAKE_SMALL, true);
        }
        if (blast.nova)
            ColdflameLines(boss, 8, frand(0.0f, float(M_PI) / 4.0f));
    }

    void ClearBlasts(Map* map, Raid* raid)
    {
        for (Blast const& blast : raid->blasts)
            for (ObjectGuid const& guid : blast.markers)
                if (GameObject* go = map->GetGameObject(guid))
                    go->Delete();
        raid->blasts.clear();
    }

    void Shrapnel(Map* map, Raid* raid, Creature* boss, uint8 count)
    {
        std::vector<Player*> targets;
        for (Player* hero : Living(map))
            if (hero != boss->GetVictim() && hero->GetExactDist2d(boss) < 150.0f)
                targets.push_back(hero);
        Acore::Containers::RandomShuffle(targets);
        if (targets.size() > count)
            targets.resize(count);
        for (Player* hero : targets)
            Warn(map, raid, hero->GetPosition(), SHRAPNEL_RADIUS, SHRAPNEL_MS, SHRAPNEL_SHARE, false,
                SPELL_LOG_SHRAPNEL, SPELL_SCHOOL_MASK_NORMAL);
        if (!targets.empty())
            boss->TextEmote("Lord Marrowgar hurls |cffff0000Bone Shrapnel|r! Get out of the circles!", nullptr, true);
    }

    void Fury(Map* map, Raid* raid, Creature* boss)
    {
        raid->fury += FURY_DAMAGE;
        boss->Yell("The bones splinter... and so will you!", LANG_UNIVERSAL);
        boss->TextEmote("Lord Marrowgar's |cffff0000Splintered Fury|r shakes the room! Get close to him!", nullptr,
            true);
        Warn(map, raid, boss->GetPosition(), QUAKE_SAFE_RADIUS, QUAKE_MS, QUAKE_SHARE, true, SPELL_LOG_QUAKE,
            SPELL_SCHOOL_MASK_NORMAL, true);
    }

    // Everyone back where they stood when it began (alive), their bind to it dropped once they are out.
    void SendHome(Player* player, uint32 instanceId)
    {
        if (!player->IsAlive())
        {
            player->ResurrectPlayer(1.0f);
            player->SpawnCorpseBones();
        }
        player->CombatStop(true);
        WorldLocation home;
        bool known = false;
        {
            std::lock_guard guard(registryLock);
            if (auto found = homes.find(player->GetGUID()); found != homes.end())
            {
                home = found->second;
                known = true;
                homes.erase(found);
            }
            destinations.erase(player->GetGUID());
            unbinds.emplace_back(player->GetGUID(), instanceId);
        }
        if (known)
            player->TeleportTo(home);
        else
            player->TeleportTo(player->m_homebindMapId, player->m_homebindX, player->m_homebindY,
                player->m_homebindZ, player->GetOrientation());
    }

    // His room's ice walls shut again (the instance opens them as he dies): no way on.
    void ShutWalls(Map* map)
    {
        for (auto const& [spawnId, go] : map->GetGameObjectBySpawnIdStore())
            if (std::find(std::begin(GO_ICEWALLS), std::end(GO_ICEWALLS), go->GetEntry()) != std::end(GO_ICEWALLS))
                go->SetGoState(GO_STATE_READY);
    }

    void End(Map* map, Raid* raid, bool killed)
    {
        if (killed)
            ShutWalls(map);
        raid->stage = Stage::Over;
        raid->killed = killed;
        raid->overMs = RETURN_MS;
        ClearBlasts(map, raid);
        Announce(map, killed ? "|cff00ff00Lord Marrowgar is defeated!|r You will be returned in 60 seconds."
            : "|cffff0000The raid has fallen.|r You will be returned in 60 seconds.");
    }

    void Fight(Map* map, Raid* raid, Creature* boss, uint32 diff)
    {
        auto due = [diff](uint32& ms, uint32 every) {
            if (ms > diff)
            {
                ms -= diff;
                return false;
            }
            ms = every;
            return true;
        };
        bool storm = boss->HasAura(SPELL_BONE_STORM);
        bool throes = boss->GetHealthPct() < float(THROES_BELOW);

        if (raid->furyPassed < std::size(FURY_THRESHOLDS)
            && boss->GetHealthPct() <= float(FURY_THRESHOLDS[raid->furyPassed]))
        {
            ++raid->furyPassed;
            Fury(map, raid, boss);
        }
        if (due(raid->spikeMs, SPIKE_EVERY_MS))
            boss->CastSpell(boss, SPELL_BONE_SPIKE_GRAVEYARD, true);
        if (raid->novaWarnMs)
        {
            if (raid->novaWarnMs > diff)
                raid->novaWarnMs -= diff;
            else
            {
                raid->novaWarnMs = 0;
                ColdflameLines(boss, 8, frand(0.0f, float(M_PI) / 4.0f));
            }
        }
        else if (!storm && due(raid->novaMs, NOVA_EVERY_MS))
        {
            raid->novaWarnMs = NOVA_WARNING_MS;
            boss->TextEmote("Lord Marrowgar's bones blaze with |cff69ccf0Coldflame|r!", nullptr, true);
        }
        if (storm && due(raid->surgeMs, SURGE_EVERY_MS))
            ColdflameLines(boss, 4, float(M_PI) / 8.0f + frand(0.0f, float(M_PI) / 4.0f));
        if (due(raid->shrapnelMs, throes ? SHRAPNEL_THROES_MS : SHRAPNEL_EVERY_MS))
            Shrapnel(map, raid, boss, throes ? SHRAPNEL_THROES_TARGETS : SHRAPNEL_TARGETS);
        if (raid->shrapnelMs > SHRAPNEL_THROES_MS && throes)
            raid->shrapnelMs = SHRAPNEL_THROES_MS;

        for (std::size_t i = 0; i < raid->blasts.size();)
        {
            if (raid->blasts[i].ms > diff)
            {
                raid->blasts[i].ms -= diff;
                ++i;
                continue;
            }
            Blast landing = raid->blasts[i];
            raid->blasts.erase(raid->blasts.begin() + i);
            Detonate(map, raid, landing);
        }
    }

    void Begin(Map* map, Raid* raid)
    {
        raid->stage = Stage::Fighting;
        raid->fury = 0.0f;
        raid->furyPassed = 0;
        raid->spikeMs = SPIKE_EVERY_MS / 2;
        raid->novaMs = NOVA_EVERY_MS;
        raid->novaWarnMs = 0;
        raid->surgeMs = SURGE_EVERY_MS;
        raid->shrapnelMs = SHRAPNEL_EVERY_MS / 2;
        Announce(map, "Lord Marrowgar is |cffff0000supercharged|r. Good luck.");
    }

    void Update(Map* map, Raid* raid, uint32 diff)
    {
        for (ObjectGuid const& guid : raid->hallway)
            if (Creature* creature = map->GetCreature(guid); creature && creature->IsAlive()
                && !creature->IsInCombat())
                creature->DespawnOrUnsummon(0ms, 7 * 24h);
        raid->hallway.clear();

        Creature* boss = map->GetCreature(raid->boss);
        switch (raid->stage)
        {
            case Stage::Waiting:
                if (boss && boss->IsAlive() && boss->IsInCombat())
                {
                    Begin(map, raid);
                    break;
                }
                if (map->GetPlayers().IsEmpty())
                    break;
                raid->idleMs += diff;
                if (raid->idleMs >= IDLE_MS)
                {
                    raid->stage = Stage::Over;
                    raid->overMs = 0;
                }
                break;
            case Stage::Fighting:
                if (!boss || !boss->IsAlive())
                    End(map, raid, true);
                else if (!boss->IsInCombat() || boss->IsInEvadeMode())
                    End(map, raid, false);
                else
                    Fight(map, raid, boss, diff);
                break;
            case Stage::Over:
                if (raid->overMs > diff)
                {
                    uint32 left = raid->overMs - diff;
                    if (raid->overMs > 10000 && left <= 10000)
                        Announce(map, "Returning in 10 seconds.");
                    raid->overMs = left;
                    break;
                }
                raid->overMs = 0;
                {
                    std::vector<Player*> leaving;
                    for (auto const& ref : map->GetPlayers())
                        if (Player* player = ref.GetSource(); player && !player->IsBeingTeleported())
                            leaving.push_back(player);
                    for (Player* player : leaving)
                        SendHome(player, map->GetInstanceId());
                }
                break;
        }
    }
}

namespace FirepitRaid
{
    bool IsRaid(Map const* map)
    {
        return RaidOf(map) != nullptr;
    }

    float FixedHealth(Creature const* creature)
    {
        Raid const* raid = creature ? RaidOf(creature->FindMap()) : nullptr;
        return raid && creature->GetEntry() == NPC_MARROWGAR ? raid->health : 0.0f;
    }

    float DamageMultiplier(Creature const* creature)
    {
        Raid const* raid = creature ? RaidOf(creature->FindMap()) : nullptr;
        return raid ? raid->damage * (1.0f + raid->fury) : 1.0f;
    }

    uint32 Destination(Player* player, uint32 mapId)
    {
        if (mapId != MAP_ICC)
            return 0;
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(player->GetGUID());
        return destination != destinations.end() ? destination->second : 0;
    }
}

namespace
{
    // The GM's group (or the GM alone): online, alive, out of combat and of any instance, 10 at most.
    bool Gather(Player* leader, std::vector<Player*>& members, std::string& why)
    {
        members.clear();
        if (Group* group = leader->GetGroup())
        {
            for (GroupReference* ref = group->GetFirstMember(); ref; ref = ref->next())
                if (Player* member = ref->GetSource(); member && member->IsInWorld() && member->GetSession())
                    members.push_back(member);
        }
        else
            members.push_back(leader);
        if (members.size() > MOST_PLAYERS)
        {
            why = "The test raid takes at most 10.";
            return false;
        }
        for (Player* member : members)
            if (!member->IsAlive() || member->IsInCombat() || member->GetMap()->Instanceable()
                || member->IsBeingTeleported())
            {
                why = member->GetName() + " must be alive, out of combat and out of any instance.";
                return false;
            }
        return true;
    }

    bool StartRaid(Player* leader, float health, float damage, std::string& why)
    {
        std::vector<Player*> members;
        if (!Gather(leader, members, why))
            return false;
        uint32 instanceId = sMapMgr->GenerateInstanceId();
        if (!sInstanceSaveMgr->AddInstanceSave(MAP_ICC, instanceId, RAID_DIFFICULTY_10MAN_NORMAL))
        {
            why = "Icecrown Citadel could not be opened.";
            return false;
        }
        {
            std::lock_guard guard(registryLock);
            Setup& setup = setups[instanceId];
            setup.health = health;
            setup.damage = damage;
            setup.players = uint8(members.size());
            for (Player* member : members)
            {
                homes[member->GetGUID()] = member->GetWorldLocation();
                destinations[member->GetGUID()] = instanceId;
            }
        }
        // The map's difficulty is the entering player's (ICC's four share the map): 10 normal for everyone.
        if (Group* group = leader->GetGroup())
            group->SetRaidDifficulty(RAID_DIFFICULTY_10MAN_NORMAL);
        for (Player* member : members)
        {
            member->SetRaidDifficulty(RAID_DIFFICULTY_10MAN_NORMAL);
            if (!member->GetGroup())
                member->SendRaidDifficulty(false);
        }
        // GM mode's teleport: the map's own rules (level 80, a raid group) not asked.
        for (std::size_t i = 0; i < members.size(); ++i)
        {
            float offset = (float(i) - float(members.size() - 1) / 2.0f) * ARRIVAL_SPREAD;
            members[i]->TeleportTo(MAP_ICC, ARRIVAL.GetPositionX() + (i % 2 ? 2.0f : 0.0f),
                ARRIVAL.GetPositionY() + offset, ARRIVAL.GetPositionZ(), ARRIVAL.GetOrientation(), TELE_TO_GM_MODE);
            ChatHandler(members[i]->GetSession()).PSendSysMessage("|cffff7f27Firepit Raid:|r Lord Marrowgar, "
                "supercharged: {:.0f} million health, {:.2f}x damage. Nothing drops; you return 60 seconds after the "
                "fight.", BOSS_HEALTH * health * GroupShare(uint8(members.size())) / 1000000.0f, damage);
        }
        return true;
    }
}

// The test raid's map: its state made as it is created, its fight run every update, its trash taken away.
class titan_firepit_raid_map : public AllMapScript
{
public:
    titan_firepit_raid_map() : AllMapScript("titan_firepit_raid_map", { ALLMAPHOOK_ON_CREATE_MAP,
        ALLMAPHOOK_ON_DESTROY_INSTANCE, ALLMAPHOOK_ON_MAP_UPDATE, ALLMAPHOOK_ON_PLAYER_ENTER_ALL }) { }

    void OnCreateMap(Map* map) override
    {
        if (map->GetId() != MAP_ICC || !map->GetInstanceId())
            return;
        Setup setup;
        {
            std::lock_guard guard(registryLock);
            auto found = setups.find(map->GetInstanceId());
            if (found == setups.end())
                return;
            setup = found->second;
        }
        Raid* raid = new Raid();
        raid->health = BOSS_HEALTH * setup.health * GroupShare(setup.players);
        raid->damage = setup.damage;
        map->CustomData.Set(DATA_KEY, raid);
    }

    void OnDestroyInstance(MapInstanced* /*mapInstanced*/, Map* map) override
    {
        if (map->GetId() != MAP_ICC)
            return;
        std::lock_guard guard(registryLock);
        setups.erase(map->GetInstanceId());
        for (auto destination = destinations.begin(); destination != destinations.end();)
            destination = destination->second == map->GetInstanceId() ? destinations.erase(destination)
                : std::next(destination);
    }

    void OnMapUpdate(Map* map, uint32 diff) override
    {
        if (Raid* raid = RaidOf(map))
            Update(map, raid, diff);
    }

    // Anyone in it who did not come with .fpraid (a GM aside): sent home.
    void OnPlayerEnterAll(Map* map, Player* player) override
    {
        if (!RaidOf(map) || player->IsGameMaster())
            return;
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(player->GetGUID());
        if (destination == destinations.end() || destination->second != map->GetInstanceId())
            released.push_back(player->GetGUID());
    }
};

// Marrowgar found, the hallway's trash marked to go (both as they join the map).
class titan_firepit_raid_creature : public AllCreatureScript
{
public:
    titan_firepit_raid_creature() : AllCreatureScript("titan_firepit_raid_creature") { }

    void OnCreatureAddWorld(Creature* creature) override
    {
        Raid* raid = RaidOf(creature->GetMap());
        if (!raid)
            return;
        if (creature->GetEntry() == NPC_MARROWGAR)
        {
            raid->boss = creature->GetGUID();
            return;
        }
        if (creature->GetPositionX() > GATE_X && !creature->IsSummon() && !creature->IsTrigger()
            && creature->IsHostileToPlayers())
            raid->hallway.push_back(creature->GetGUID());
    }
};

// Nothing drops; a Bone Spike broken bursts.
class titan_firepit_raid_unit : public UnitScript
{
public:
    titan_firepit_raid_unit() : UnitScript("titan_firepit_raid_unit", true, { UNITHOOK_ON_UNIT_DEATH }) { }

    void OnUnitDeath(Unit* unit, Unit* /*killer*/) override
    {
        Creature* creature = unit ? unit->ToCreature() : nullptr;
        Raid* raid = creature ? RaidOf(creature->GetMap()) : nullptr;
        if (!raid)
            return;
        creature->loot.clear();
        creature->RemoveDynamicFlag(UNIT_DYNFLAG_LOOTABLE);
        creature->RemoveUnitFlag(UNIT_FLAG_SKINNABLE);
        if (IsBoneSpike(creature->GetEntry()) && raid->stage == Stage::Fighting)
        {
            Warn(creature->GetMap(), raid, creature->GetPosition(), SPLINTER_RADIUS, SPLINTER_MS, SPLINTER_SHARE,
                false, SPELL_LOG_SHRAPNEL, SPELL_SCHOOL_MASK_NORMAL);
            creature->TextEmote("The Bone Spike |cffff0000splinters|r!", nullptr, true);
        }
    }
};

// A Hero who releases their spirit in it is out: brought back alive (on the world's thread).
class titan_firepit_raid_player : public PlayerScript
{
public:
    titan_firepit_raid_player() : PlayerScript("titan_firepit_raid_player", {
        PLAYERHOOK_ON_PLAYER_RELEASED_GHOST }) { }

    void OnPlayerReleasedGhost(Player* player) override
    {
        if (!RaidOf(player->GetMap()))
            return;
        std::lock_guard guard(registryLock);
        released.push_back(player->GetGUID());
    }
};

class titan_firepit_raid_world : public WorldScript
{
public:
    titan_firepit_raid_world() : WorldScript("titan_firepit_raid_world", { WORLDHOOK_ON_UPDATE }) { }

    void OnUpdate(uint32 /*diff*/) override
    {
        std::vector<ObjectGuid> ghosts;
        std::vector<std::pair<ObjectGuid, uint32>> pending;
        {
            std::lock_guard guard(registryLock);
            if (released.empty() && unbinds.empty())
                return;
            ghosts.swap(released);
            pending.swap(unbinds);
        }
        std::vector<ObjectGuid> ghostsLater;
        for (ObjectGuid const& guid : ghosts)
        {
            Player* player = ObjectAccessor::FindConnectedPlayer(guid);
            if (!player)
                continue;
            if (player->IsBeingTeleported() || !player->IsInWorld())
            {
                ghostsLater.push_back(guid);
                continue;
            }
            SendHome(player, player->GetMapId() == MAP_ICC ? player->GetInstanceId() : Destination(guid));
        }
        std::vector<std::pair<ObjectGuid, uint32>> later;
        for (auto const& [guid, instanceId] : pending)
        {
            if (!instanceId)
                continue;
            Player* player = ObjectAccessor::FindConnectedPlayer(guid);
            if (player && player->GetMapId() == MAP_ICC && player->GetInstanceId() == instanceId)
                continue;
            if (player && player->IsBeingTeleported())
            {
                later.emplace_back(guid, instanceId);
                continue;
            }
            for (Difficulty difficulty : { RAID_DIFFICULTY_10MAN_NORMAL, RAID_DIFFICULTY_25MAN_NORMAL,
                RAID_DIFFICULTY_10MAN_HEROIC, RAID_DIFFICULTY_25MAN_HEROIC })
            {
                InstancePlayerBind* bind = sInstanceSaveMgr->PlayerGetBoundInstance(guid, MAP_ICC, difficulty);
                if (bind && bind->save && bind->save->GetInstanceId() == instanceId)
                    sInstanceSaveMgr->PlayerUnbindInstance(guid, MAP_ICC, difficulty, true, player);
            }
        }
        if (ghostsLater.empty() && later.empty())
            return;
        std::lock_guard guard(registryLock);
        released.insert(released.end(), ghostsLater.begin(), ghostsLater.end());
        unbinds.insert(unbinds.end(), later.begin(), later.end());
    }

private:
    static uint32 Destination(ObjectGuid guid)
    {
        std::lock_guard guard(registryLock);
        auto destination = destinations.find(guid);
        return destination != destinations.end() ? destination->second : 0;
    }
};

using namespace Acore::ChatCommands;

// .fpraid [health] [damage] (GM): the test raid, for the GM's group.
class titan_firepit_raid_commands : public CommandScript
{
public:
    titan_firepit_raid_commands() : CommandScript("titan_firepit_raid_commands") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable commandTable =
        {
            { "fpraid", HandleRaid, SEC_GAMEMASTER, Console::No },
        };
        return commandTable;
    }

    static bool HandleRaid(ChatHandler* handler, Optional<float> health, Optional<float> damage)
    {
        float h = std::clamp(health.value_or(HEALTH_DEFAULT), MULTIPLIER_LEAST, MULTIPLIER_MOST);
        float d = std::clamp(damage.value_or(DAMAGE_DEFAULT), MULTIPLIER_LEAST, MULTIPLIER_MOST);
        std::string why;
        if (!StartRaid(handler->GetSession()->GetPlayer(), h, d, why))
            handler->SendSysMessage(why);
        return true;
    }
};

void AddSC_firepit_raid()
{
    new titan_firepit_raid_map();
    new titan_firepit_raid_creature();
    new titan_firepit_raid_unit();
    new titan_firepit_raid_player();
    new titan_firepit_raid_world();
    new titan_firepit_raid_commands();
}
