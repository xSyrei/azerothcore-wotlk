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

#include "heroic_dungeons.h"
#include "firepit.h"
#include "Creature.h"
#include "GameObject.h"
#include "Log.h"
#include "Map.h"
#include "Player.h"
#include "Random.h"
#include "ScriptMgr.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "TemporarySummon.h"
#include "World.h"
#include <algorithm>
#include <cmath>
#include <unordered_map>
#include <vector>

// Heroic dungeons' bosses (any 5-player dungeon on heroic, the Classic ones' from patch_heroic_dungeons.py; not the
// Firepit's), once every Hero there is at the level cap. Their health and damage are dungeon_scaling.cpp's (HEROIC_*);
// on top of that each boss:
// - has a fury: from ENRAGE_MS of fighting, FURY_EVERY_MS a stack, each FURY_DAMAGE more damage (at most FURY_MOST),
//   Ashen Empowerment's look on it (a group that cannot kill it in time is ground down, not wiped at once);
// - brings one Heroic mechanic, the same for the same boss every time (by its entry: MECHANICS), each a warned circle
//   on the floor (the Firepit's decals, from firepit_raid.cpp's helpers) that lands WARN_MS later:
//   Molten Ground: a red circle under a random Hero, a big burst on whoever is still in it;
//   Shadow Eruption: a red circle under every Hero at once: spread out and step away;
//   Shockwave: a green circle about the boss: anyone outside it when it lands is hit hard (get in close);
//   Searing Brand: a purple circle where a Hero who is not tanking stands: its damage shared by everyone in it
//   (stack up in it).
// Announced as the boss is pulled (its mechanic and its enrage) and as its fury begins.
namespace
{
    constexpr uint32 TICK_MS = 250;
    constexpr uint32 ENRAGE_MS = 180000;
    constexpr uint32 FURY_EVERY_MS = 20000;
    constexpr float FURY_DAMAGE = 0.2f;
    constexpr uint8 FURY_MOST = 10;
    constexpr uint32 WARN_MS = 3000;
    constexpr uint32 SPELL_FURY_LOOK = 93485;           // Ashen Empowerment (patch_runes.py)
    constexpr uint32 SPELL_LOG_FIRE = 93981;            // Molten Ground (the Firepit's affix's name)
    constexpr uint32 SPELL_LOG_SHADOW = 93983;
    constexpr uint32 SPELL_LOG_PHYSICAL = 93989;
    constexpr uint32 SPELL_BURST_LOOK = 16079;          // Fire Nova's look
    constexpr uint32 NPC_LOOK = 910141;                 // titan_firepit.sql: invisible, a look's source
    // titan_firepit.sql's area decals: GO_DECAL_FIRST + colour x DECALS_A_COLOUR + shape (a circle is shape 0).
    constexpr uint32 GO_DECAL_FIRST = 910160, DECALS_A_COLOUR = 16;
    enum Colour : uint8 { COLOUR_DANGER = 0, COLOUR_SAFE = 1, COLOUR_ARCANE = 4 };
    constexpr float DECAL_LIFT = 0.15f;

    enum class Mechanic : uint8 { MoltenGround, ShadowEruption, Shockwave, SearingBrand };
    constexpr Mechanic MECHANICS[] = { Mechanic::MoltenGround, Mechanic::ShadowEruption, Mechanic::Shockwave,
        Mechanic::SearingBrand };
    struct MechanicInfo
    {
        char const* Name;
        char const* Warning;                            // the boss emote as it starts (%s: the boss)
        uint32 EveryMs;
        float Radius;
        float Share;                                    // of a Hero's maximum health
    };
    constexpr MechanicInfo INFO[] = {
        { "Molten Ground", "The ground beneath a Hero begins to glow!", 12000, 5.0f, 0.35f },
        { "Shadow Eruption", "Shadow wells up beneath every Hero!", 18000, 4.0f, 0.25f },
        { "Shockwave", "%s gathers a shockwave: get close!", 20000, 8.0f, 0.40f },
        { "Searing Brand", "A Searing Brand marks a Hero: share its burn!", 22000, 6.0f, 1.20f },
    };

    MechanicInfo const& InfoOf(Mechanic mechanic)
    {
        return INFO[uint8(mechanic)];
    }

    // A circle on the floor to land: where (it stays there), its decal.
    struct Blast
    {
        Mechanic mechanic;
        Position at;
        ObjectGuid decal;
        uint32 ms = WARN_MS;
    };

    struct Boss
    {
        uint32 combatMs = 0;
        uint32 mechanicMs = 0;
        uint8 fury = 0;
        bool pulled = false;
    };

    struct HeroicInfo : public DataMap::Base
    {
        std::unordered_map<ObjectGuid, Boss> bosses;
        std::vector<Blast> blasts;
        uint32 tickMs = 0;
    };

    // The fury's damage multiplier, on the boss itself (dungeon_scaling.cpp reads it).
    struct Fury : public DataMap::Base
    {
        float damage = 1.0f;
    };

    bool IsHeroicDungeon(Map const* map)
    {
        return map && map->IsDungeon() && !map->IsRaid() && map->IsHeroic() && map->GetInstanceId()
            && !Firepit::IsMap(map->GetId());
    }

    bool IsBoss(Creature const* creature)
    {
        if (!creature || creature->IsSummon() || creature->IsControlledByPlayer())
            return false;
        if (creature->IsDungeonBoss() || creature->GetCreatureTemplate()->rank == CREATURE_ELITE_WORLDBOSS)
            return true;
        return creature->GetScriptName().rfind("boss_", 0) == 0;
    }

    HeroicInfo* InfoOf(Map* map)
    {
        return map->CustomData.GetDefault<HeroicInfo>("titan_heroic_dungeon");
    }

    Mechanic MechanicOf(Creature const* boss)
    {
        return MECHANICS[boss->GetEntry() % std::size(MECHANICS)];
    }

    // Every Hero there at the level cap (a lower one: the dungeon is not at its heroic difficulty for them).
    std::vector<Player*> Heroes(Map* map, bool& allCapped)
    {
        std::vector<Player*> heroes;
        allCapped = true;
        uint8 cap = uint8(sWorld->getIntConfig(CONFIG_MAX_PLAYER_LEVEL));
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (!player->IsGameMaster())
                {
                    allCapped = allCapped && player->GetLevel() >= cap;
                    if (player->IsAlive())
                        heroes.push_back(player);
                }
        return heroes;
    }

    GameObject* Lay(Map* map, uint8 colour, Position const& at, float radius)
    {
        GameObject* go = new GameObject();
        float z = map->GetHeight(at.GetPositionX(), at.GetPositionY(), at.GetPositionZ() + 2.0f);
        if (z <= INVALID_HEIGHT)
            z = at.GetPositionZ();
        if (!go->Create(map->GenerateLowGuid<HighGuid::GameObject>(), GO_DECAL_FIRST + colour * DECALS_A_COLOUR,
            map, PHASEMASK_NORMAL, at.GetPositionX(), at.GetPositionY(), z + DECAL_LIFT, 0.0f,
            G3D::Quat(0.0f, 0.0f, 0.0f, 1.0f), 100, GO_STATE_READY))
        {
            delete go;
            return nullptr;
        }
        go->SetObjectScale(radius);
        go->SetRespawnTime(0);
        go->SetSpawnedByDefault(false);
        if (!map->AddToMap(go))
        {
            delete go;
            return nullptr;
        }
        return go;
    }

    void Unlay(Map* map, ObjectGuid& guid)
    {
        if (GameObject* go = guid ? map->GetGameObject(guid) : nullptr)
            go->Delete();
        guid.Clear();
    }

    void Look(Map* map, Position const& at)
    {
        if (TempSummon* source = map->SummonCreature(NPC_LOOK, at, nullptr, 3000))
        {
            source->SetFaction(35);
            source->CastSpell(source, SPELL_BURST_LOOK, true);
        }
    }

    // A share of the Hero's maximum health under the spell's name in the combat log.
    void Hurt(Unit* attacker, Player* hero, float share, uint32 logSpell, SpellSchoolMask school)
    {
        if (!attacker || !hero->IsAlive())
            return;
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(logSpell);
        float taken = hero->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN, school);
        DamageInfo damage(attacker, hero, uint32(float(hero->GetMaxHealth()) * share * taken), spell, school,
            SPELL_DIRECT_DAMAGE);
        Unit::CalcAbsorbResist(damage);
        attacker->SendSpellNonMeleeDamageLog(hero, spell, damage.GetDamage(), school, damage.GetAbsorb(),
            damage.GetResist(), false, 0);
        Unit::DealDamage(attacker, hero, damage.GetDamage(), nullptr, SPELL_DIRECT_DAMAGE, school, spell, false);
    }

    void Warn(Map* map, HeroicInfo* info, Mechanic mechanic, Position const& at, uint8 colour)
    {
        Blast blast;
        blast.mechanic = mechanic;
        blast.at = at;
        if (GameObject* go = Lay(map, colour, at, InfoOf(mechanic).Radius))
            blast.decal = go->GetGUID();
        info->blasts.push_back(blast);
    }

    // The boss's mechanic begins: its circles laid.
    void Begin(Map* map, HeroicInfo* info, Creature* boss, std::vector<Player*> const& heroes)
    {
        Mechanic mechanic = MechanicOf(boss);
        if (heroes.empty())
            return;
        Unit* tank = boss->GetVictim();
        switch (mechanic)
        {
            case Mechanic::MoltenGround:
            {
                Player* hero = heroes[urand(0, uint32(heroes.size()) - 1)];
                Warn(map, info, mechanic, hero->GetPosition(), COLOUR_DANGER);
                break;
            }
            case Mechanic::ShadowEruption:
                for (Player* hero : heroes)
                    Warn(map, info, mechanic, hero->GetPosition(), COLOUR_DANGER);
                break;
            case Mechanic::Shockwave:
                Warn(map, info, mechanic, boss->GetPosition(), COLOUR_SAFE);
                break;
            case Mechanic::SearingBrand:
            {
                std::vector<Player*> picks;
                for (Player* hero : heroes)
                    if (hero != tank)
                        picks.push_back(hero);
                Player* hero = picks.empty() ? heroes.front() : picks[urand(0, uint32(picks.size()) - 1)];
                Warn(map, info, mechanic, hero->GetPosition(), COLOUR_ARCANE);
                break;
            }
        }
        std::string text = InfoOf(mechanic).Warning;
        if (std::size_t at = text.find("%s"); at != std::string::npos)
            text.replace(at, 2, boss->GetName());
        boss->TextEmote(text, nullptr, true);
    }

    // A circle lands: its damage on those in it (outside it, for Shockwave; shared by those in it, Searing Brand's).
    void Land(Map* map, Blast const& blast, Creature* boss, std::vector<Player*> const& heroes)
    {
        MechanicInfo const& info = InfoOf(blast.mechanic);
        Look(map, blast.at);
        std::vector<Player*> inside, outside;
        for (Player* hero : heroes)
            (hero->GetExactDist2d(&blast.at) <= info.Radius ? inside : outside).push_back(hero);
        switch (blast.mechanic)
        {
            case Mechanic::MoltenGround:
                for (Player* hero : inside)
                    Hurt(boss, hero, info.Share, SPELL_LOG_FIRE, SPELL_SCHOOL_MASK_FIRE);
                break;
            case Mechanic::ShadowEruption:
                for (Player* hero : inside)
                    Hurt(boss, hero, info.Share, SPELL_LOG_SHADOW, SPELL_SCHOOL_MASK_SHADOW);
                break;
            case Mechanic::Shockwave:
                for (Player* hero : outside)
                    Hurt(boss, hero, info.Share, SPELL_LOG_PHYSICAL, SPELL_SCHOOL_MASK_NORMAL);
                break;
            case Mechanic::SearingBrand:
            {
                float share = inside.empty() ? 0.0f : info.Share / float(inside.size());
                for (Player* hero : inside)
                    Hurt(boss, hero, share, SPELL_LOG_FIRE, SPELL_SCHOOL_MASK_FIRE);
                break;
            }
        }
    }

    void SetFury(Creature* boss, uint8 fury)
    {
        boss->CustomData.GetDefault<Fury>("titan_heroic_fury")->damage = 1.0f + FURY_DAMAGE * float(fury);
        if (!fury)
            boss->RemoveAurasDueToSpell(SPELL_FURY_LOOK);
        else if (!boss->HasAura(SPELL_FURY_LOOK))
            boss->AddAura(SPELL_FURY_LOOK, boss);
    }

    void Reset(Map* map, HeroicInfo* info, Creature* boss, Boss& state)
    {
        state = Boss();
        if (boss)
            SetFury(boss, 0);
        for (Blast& blast : info->blasts)
            Unlay(map, blast.decal);
        info->blasts.clear();
    }

    void Tick(Map* map, HeroicInfo* info, uint32 diff)
    {
        bool allCapped = false;
        std::vector<Player*> heroes = Heroes(map, allCapped);
        Creature* fighting = nullptr;
        for (auto& [guid, state] : info->bosses)
        {
            Creature* boss = map->GetCreature(guid);
            if (!boss || !boss->IsAlive() || !boss->IsInCombat() || !allCapped)
            {
                if (state.pulled)
                    Reset(map, info, boss, state);
                continue;
            }
            fighting = boss;
            if (!state.pulled)
            {
                state.pulled = true;
                state.mechanicMs = InfoOf(MechanicOf(boss)).EveryMs / 2;
                boss->TextEmote("Heroic: " + std::string(boss->GetName()) + " brings " + InfoOf(MechanicOf(boss)).Name
                    + ", and grows furious after " + std::to_string(ENRAGE_MS / 60000) + " minutes.", nullptr, true);
            }
            state.combatMs += diff;
            if (state.combatMs >= ENRAGE_MS)
            {
                uint8 fury = uint8(std::min<uint32>(FURY_MOST, 1 + (state.combatMs - ENRAGE_MS) / FURY_EVERY_MS));
                if (fury != state.fury)
                {
                    if (!state.fury)
                        boss->TextEmote(std::string(boss->GetName()) + " grows furious!", nullptr, true);
                    state.fury = fury;
                    SetFury(boss, fury);
                }
            }
            if (state.mechanicMs > diff)
                state.mechanicMs -= diff;
            else
            {
                state.mechanicMs = InfoOf(MechanicOf(boss)).EveryMs;
                Begin(map, info, boss, heroes);
            }
        }

        for (auto blast = info->blasts.begin(); blast != info->blasts.end();)
        {
            if (blast->ms > diff)
            {
                blast->ms -= diff;
                ++blast;
                continue;
            }
            if (fighting)
                Land(map, *blast, fighting, heroes);
            Unlay(map, blast->decal);
            blast = info->blasts.erase(blast);
        }
    }
}

float HeroicDungeons::DamageMultiplier(Creature const* creature)
{
    if (!creature)
        return 1.0f;
    Fury const* fury = creature->CustomData.Get<Fury>("titan_heroic_fury");
    return fury ? fury->damage : 1.0f;
}

class titan_heroic_dungeon_map : public AllMapScript
{
public:
    titan_heroic_dungeon_map() : AllMapScript("titan_heroic_dungeon_map", { ALLMAPHOOK_ON_MAP_UPDATE }) { }

    void OnMapUpdate(Map* map, uint32 diff) override
    {
        if (!IsHeroicDungeon(map))
            return;
        HeroicInfo* info = InfoOf(map);
        if (info->bosses.empty())
            return;
        info->tickMs += diff;
        if (info->tickMs < TICK_MS)
            return;
        Tick(map, info, info->tickMs);
        info->tickMs = 0;
    }
};

// A heroic dungeon's bosses noted as they join the map.
class titan_heroic_dungeon_creature : public AllCreatureScript
{
public:
    titan_heroic_dungeon_creature() : AllCreatureScript("titan_heroic_dungeon_creature") { }

    void OnCreatureAddWorld(Creature* creature) override
    {
        if (IsHeroicDungeon(creature->GetMap()) && IsBoss(creature))
            InfoOf(creature->GetMap())->bosses.emplace(creature->GetGUID(), Boss());
    }
};

void AddSC_heroic_dungeons()
{
    new titan_heroic_dungeon_map();
    new titan_heroic_dungeon_creature();
}
