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
#include "Log.h"
#include "Chat.h"
#include "Map.h"
#include "Player.h"
#include "Random.h"
#include "ScriptMgr.h"
#include "SpellAuraEffects.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "World.h"
#include <algorithm>
#include <unordered_map>
#include <vector>

// Heroic dungeons' bosses (any 5-player dungeon on heroic, the Classic ones' from patch_heroic_dungeons.py; not the
// Firepit's), once every Hero there is at the level cap. Their health and damage are dungeon_scaling.cpp's (HEROIC_*);
// on top of that each boss:
// - has a fury: from ENRAGE_MS of fighting, FURY_EVERY_MS a stack, each FURY_DAMAGE more damage (at most FURY_MOST),
//   Ashen Empowerment's look on it (a group that cannot kill it in time is ground down, not wiped at once).
// Announced as the boss is pulled (its enrage) and as its fury begins. (Until 2026-12-29 each boss also brought one
// of four warned floor circles, Molten Ground, Shadow Eruption, Shockwave and Searing Brand: removed.)
//
// And their trash (every elite but a boss, not a summon): each knows one Heroic ability by its kind (ABILITIES; a
// caster's by its creature type, a fighter's too), the same for the same creature every time. Its amounts are a
// share of the hit Hero's (or helped ally's) maximum health, outside the dungeon's scaling (OwnSpell): casts can be
// interrupted, a Stomp is warned first. One elite in CHAMPION_ONE_IN is a Heroic Champion: larger, CHAMPION_HEALTH
// more health and CHAMPION_DAMAGE more damage, a second ability, and an Emblem of Heroism for every Hero when it
// dies.
namespace
{
    constexpr uint32 TICK_MS = 250;
    constexpr uint32 ENRAGE_MS = 180000;
    constexpr uint32 FURY_EVERY_MS = 20000;
    constexpr float FURY_DAMAGE = 0.2f;
    constexpr uint8 FURY_MOST = 10;
    constexpr uint32 SPELL_FURY_LOOK = 93485;           // Ashen Empowerment (patch_runes.py)

    // Trash's Heroic abilities: the creature spell cast (its look, cast time and aura), how, how often, and its
    // amount, a share of the target's maximum health (a periodic one's over all its ticks); extra: a second effect's
    // amount (a slow), the third's for a Stomp.
    enum class Kind : uint8 { Bolt, Dot, VictimDot, Strike, Stomp, Heal, Shield, Enrage };
    struct Ability
    {
        uint32 Spell;
        Kind How;
        uint32 EveryMs;
        float Share;
        int32 Extra = 0;
        int32 Extra2 = 0;
    };
    enum AbilityId : uint8
    {
        SHADOW_BOLT, FROSTBOLT, FIREBALL, LIGHTNING_BOLT, SHADOW_WORD_PAIN, HEAL, SHIELD, REND, POISON, CRIPPLE,
        STOMP, ENRAGE
    };
    constexpr Ability ABILITIES[] = {
        { 9613, Kind::Bolt, 12000, 0.15f },                     // Shadow Bolt, 3 sec cast
        { 9672, Kind::Bolt, 12000, 0.12f, -30 },                // Frostbolt, 3 sec cast, 30% slow
        { 9053, Kind::Bolt, 12000, 0.15f },                     // Fireball, 3 sec cast
        { 9532, Kind::Bolt, 12000, 0.15f },                     // Lightning Bolt, 3 sec cast
        { 11639, Kind::Dot, 20000, 0.18f },                     // Shadow Word: Pain, 18 sec
        { 12039, Kind::Heal, 16000, 0.20f },                    // Heal, 3 sec cast, an ally under HEAL_BELOW
        { 17139, Kind::Shield, 22000, 0.15f },                  // Power Word: Shield, an ally
        { 13443, Kind::VictimDot, 18000, 0.15f },               // Rend, 15 sec bleed
        { 11918, Kind::VictimDot, 15000, 0.12f },               // Poison, 15 sec
        { 26141, Kind::Strike, 14000, 0.08f, -40 },             // Hamstring (Crippling Strike), 40% slow
        { 8078, Kind::Stomp, 20000, 0.12f, -30, -30 },          // Thunderclap, warned STOMP_WARN_MS first
        { 8599, Kind::Enrage, 0, 0.0f, 20, 20 },                // Enrage under ENRAGE_BELOW: +20% damage, haste
    };
    constexpr float HEAL_BELOW = 60.0f, ENRAGE_BELOW = 50.0f;
    constexpr float ABILITY_RANGE = 30.0f, HELP_RANGE = 30.0f;
    constexpr uint32 STOMP_WARN_MS = 2000;
    constexpr uint32 CHAMPION_ONE_IN = 5;
    constexpr int32 CHAMPION_HEALTH = 60;                   // percent
    constexpr float CHAMPION_DAMAGE = 1.25f, CHAMPION_SCALE = 1.3f;
    constexpr uint32 SPELL_CHAMPION_HEALTH = 43833;         // Increase Health (hidden), its amount set
    constexpr uint32 ITEM_EMBLEM_OF_HEROISM = 40752;

    // A trash creature's kit, on it: its abilities, their timers, and whether it is a champion.
    struct Kit : public DataMap::Base
    {
        uint8 abilities[2] = { 0, 0 };
        uint8 count = 0;
        uint32 cooldownMs[2] = { 0, 0 };
        uint32 stompMs = 0;
        bool champion = false;
        bool enraged = false;
        bool fighting = false;
        bool rewarded = false;
    };

    // Its abilities to pick from: a caster's (one with mana, not a beast) by its type, a fighter's too.
    std::vector<uint8> PoolOf(Creature const* creature)
    {
        uint32 type = creature->GetCreatureTemplate()->type;
        bool caster = creature->GetMaxPower(POWER_MANA) > 0 && type != CREATURE_TYPE_BEAST;
        if (caster)
            switch (type)
            {
                case CREATURE_TYPE_UNDEAD: case CREATURE_TYPE_DEMON:
                    return { SHADOW_BOLT, SHADOW_WORD_PAIN, SHIELD };
                case CREATURE_TYPE_ELEMENTAL: case CREATURE_TYPE_DRAGONKIN:
                    return { FIREBALL, LIGHTNING_BOLT, FROSTBOLT };
                default:
                    return { SHADOW_BOLT, FROSTBOLT, FIREBALL, LIGHTNING_BOLT, HEAL, SHIELD, SHADOW_WORD_PAIN };
            }
        switch (type)
        {
            case CREATURE_TYPE_BEAST: return { REND, POISON, ENRAGE };
            case CREATURE_TYPE_HUMANOID: return { REND, CRIPPLE, ENRAGE };
            case CREATURE_TYPE_UNDEAD: return { CRIPPLE, POISON, REND };
            case CREATURE_TYPE_DEMON: return { CRIPPLE, ENRAGE, STOMP };
            case CREATURE_TYPE_ELEMENTAL: case CREATURE_TYPE_GIANT: case CREATURE_TYPE_MECHANICAL:
            case CREATURE_TYPE_DRAGONKIN:
                return { STOMP, CRIPPLE, ENRAGE };
            default: return { CRIPPLE };
        }
    }

    struct Boss
    {
        uint32 combatMs = 0;
        uint8 fury = 0;
        bool pulled = false;
    };

    struct HeroicInfo : public DataMap::Base
    {
        std::unordered_map<ObjectGuid, Boss> bosses;
        std::vector<ObjectGuid> trash;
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

    // Every Hero there at the level cap (a lower one: the dungeon is not at its heroic difficulty for them).
    bool AllCapped(Map* map)
    {
        uint8 cap = uint8(sWorld->getIntConfig(CONFIG_MAX_PLAYER_LEVEL));
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (!player->IsGameMaster() && player->GetLevel() < cap)
                    return false;
        return true;
    }

    void SetFury(Creature* boss, uint8 fury)
    {
        boss->CustomData.GetDefault<Fury>("titan_heroic_fury")->damage = 1.0f + FURY_DAMAGE * float(fury);
        if (!fury)
            boss->RemoveAurasDueToSpell(SPELL_FURY_LOOK);
        else if (!boss->HasAura(SPELL_FURY_LOOK))
            boss->AddAura(SPELL_FURY_LOOK, boss);
    }

    void Reset(Creature* boss, Boss& state)
    {
        state = Boss();
        if (boss)
            SetFury(boss, 0);
    }

    bool IsTrash(Creature const* creature)
    {
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        return !IsBoss(creature) && !creature->IsSummon() && !creature->IsControlledByPlayer() && !creature->IsPet()
            && info->rank >= CREATURE_ELITE_ELITE && info->type != CREATURE_TYPE_CRITTER;
    }

    void Equip(Creature* creature)
    {
        Kit* kit = creature->CustomData.GetDefault<Kit>("titan_heroic_kit");
        std::vector<uint8> pool = PoolOf(creature);
        kit->champion = urand(1, CHAMPION_ONE_IN) == 1;
        kit->abilities[0] = pool[creature->GetEntry() % pool.size()];
        kit->count = 1;
        if (kit->champion && pool.size() > 1)
            kit->abilities[kit->count++] = pool[(creature->GetEntry() + 1) % pool.size()];
        if (kit->champion)
            creature->SetObjectScale(creature->GetObjectScale() * CHAMPION_SCALE);
    }

    void ChampionHealth(Creature* creature)
    {
        if (creature->HasAura(SPELL_CHAMPION_HEALTH))
            return;
        if (Aura* aura = creature->AddAura(SPELL_CHAMPION_HEALTH, creature))
            if (AuraEffect* effect = aura->GetEffect(EFFECT_0))
                effect->ChangeAmount(CHAMPION_HEALTH);
    }

    // A random living Hero it may hit, in range and sight.
    Unit* RandomHero(Creature* creature)
    {
        std::vector<Unit*> picks;
        for (auto const& ref : creature->GetMap()->GetPlayers())
            if (Player* player = ref.GetSource())
                if (player->IsAlive() && !player->IsGameMaster() && creature->IsValidAttackTarget(player)
                    && creature->IsWithinDistInMap(player, ABILITY_RANGE) && creature->IsWithinLOSInMap(player))
                    picks.push_back(player);
        return picks.empty() ? nullptr : picks[urand(0, uint32(picks.size()) - 1)];
    }

    // The ally (itself included) most hurt, in range and fighting; with below, only one under that health.
    Creature* HurtAlly(Map* map, HeroicInfo* info, Creature* creature, float below, uint32 withoutAura)
    {
        Creature* best = nullptr;
        for (ObjectGuid const& guid : info->trash)
        {
            Creature* ally = map->GetCreature(guid);
            if (!ally || !ally->IsAlive() || !ally->IsInCombat() || (ally != creature && (!creature->IsFriendlyTo(ally)
                || !creature->IsWithinDistInMap(ally, HELP_RANGE))) || (withoutAura && ally->HasAura(withoutAura)))
                continue;
            if (below > 0.0f && ally->GetHealthPct() >= below)
                continue;
            if (!best || ally->GetHealthPct() < best->GetHealthPct())
                best = ally;
        }
        return best;
    }

    int32 Amount(Unit const* target, float share)
    {
        return std::max<int32>(1, int32(float(target->GetMaxHealth()) * share));
    }

    // A periodic spell's ticks (at least one).
    int32 Ticks(SpellInfo const* spell)
    {
        int32 amplitude = spell->Effects[EFFECT_0].Amplitude;
        int32 duration = spell->GetMaxDuration();
        return amplitude > 0 && duration > 0 ? std::max(1, duration / amplitude) : 1;
    }

    // Tries its ability now: whether it was used (else it waits for a target).
    bool Use(Map* map, HeroicInfo* info, Creature* creature, Kit* kit, Ability const& ability)
    {
        SpellInfo const* spell = sSpellMgr->GetSpellInfo(ability.Spell);
        if (!spell)
            return true;
        int32 bp0 = 0, bp1 = ability.Extra, bp2 = ability.Extra2;
        switch (ability.How)
        {
            case Kind::Bolt: case Kind::Dot:
            {
                Unit* target = RandomHero(creature);
                if (!target)
                    return false;
                bp0 = Amount(target, ability.Share) / (ability.How == Kind::Dot ? Ticks(spell) : 1);
                creature->CastCustomSpell(target, ability.Spell, &bp0, ability.Extra ? &bp1 : nullptr, nullptr,
                    false);
                return true;
            }
            case Kind::VictimDot: case Kind::Strike:
            {
                Unit* target = creature->GetVictim();
                if (!target || !creature->IsWithinMeleeRange(target))
                    return false;
                bp0 = Amount(target, ability.Share) / (ability.How == Kind::VictimDot ? Ticks(spell) : 1);
                creature->CastCustomSpell(target, ability.Spell, &bp0, ability.Extra ? &bp1 : nullptr, nullptr,
                    true);
                return true;
            }
            case Kind::Stomp:
                if (!creature->GetVictim() || !creature->IsWithinMeleeRange(creature->GetVictim()))
                    return false;
                kit->stompMs = STOMP_WARN_MS;
                creature->TextEmote(std::string(creature->GetName()) + " rears back to stomp!", nullptr, false);
                return true;
            case Kind::Heal:
            {
                Creature* ally = HurtAlly(map, info, creature, HEAL_BELOW, 0);
                if (!ally)
                    return false;
                bp0 = Amount(ally, ability.Share);
                creature->CastCustomSpell(ally, ability.Spell, &bp0, nullptr, nullptr, false);
                return true;
            }
            case Kind::Shield:
            {
                Creature* ally = HurtAlly(map, info, creature, 0.0f, ability.Spell);
                if (!ally)
                    return false;
                bp0 = Amount(ally, ability.Share);
                creature->CastCustomSpell(ally, ability.Spell, &bp0, nullptr, nullptr, true);
                return true;
            }
            case Kind::Enrage:
                if (kit->enraged || creature->GetHealthPct() >= ENRAGE_BELOW)
                    return false;
                kit->enraged = true;
                bp0 = ability.Extra;
                bp1 = ability.Extra2;
                creature->CastCustomSpell(creature, ability.Spell, &bp0, &bp1, nullptr, true);
                creature->TextEmote(std::string(creature->GetName()) + " becomes enraged!", nullptr, false);
                return true;
        }
        return true;
    }

    // A warned Stomp lands: about the creature, on every Hero in its reach (its amount by the group's health).
    void Stomp(Map* map, Creature* creature)
    {
        Ability const& ability = ABILITIES[STOMP];
        uint32 health = 0, heroes = 0;
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (player->IsAlive() && !player->IsGameMaster())
                {
                    health += player->GetMaxHealth();
                    ++heroes;
                }
        if (!heroes)
            return;
        int32 bp0 = std::max<int32>(1, int32(float(health / heroes) * ability.Share));
        int32 bp1 = ability.Extra, bp2 = ability.Extra2;
        creature->CastCustomSpell(creature, ability.Spell, &bp0, &bp1, &bp2, true);
    }

    void TrashTick(Map* map, HeroicInfo* info, uint32 diff)
    {
        for (ObjectGuid const& guid : info->trash)
        {
            Creature* creature = map->GetCreature(guid);
            Kit* kit = creature ? creature->CustomData.Get<Kit>("titan_heroic_kit") : nullptr;
            if (!kit || !creature->IsAlive())
                continue;
            if (!creature->IsInCombat())
            {
                kit->fighting = false;
                kit->enraged = false;
                kit->stompMs = 0;
                if (kit->champion)
                    ChampionHealth(creature);
                continue;
            }
            if (!kit->fighting)
            {
                kit->fighting = true;
                for (uint8 i = 0; i < kit->count; ++i)
                    kit->cooldownMs[i] = ABILITIES[kit->abilities[i]].EveryMs / 3 + urand(0, 3000);
            }
            if (kit->stompMs)
            {
                kit->stompMs = kit->stompMs > diff ? kit->stompMs - diff : 0;
                if (!kit->stompMs)
                    Stomp(map, creature);
                continue;
            }
            if (creature->HasUnitState(UNIT_STATE_CASTING | UNIT_STATE_CONTROLLED)
                || creature->IsNonMeleeSpellCast(false))
                continue;
            for (uint8 i = 0; i < kit->count; ++i)
            {
                if (kit->cooldownMs[i] > diff)
                {
                    kit->cooldownMs[i] -= diff;
                    continue;
                }
                kit->cooldownMs[i] = 0;
                Ability const& ability = ABILITIES[kit->abilities[i]];
                if (Use(map, info, creature, kit, ability))
                {
                    kit->cooldownMs[i] = ability.EveryMs ? ability.EveryMs : 3600000;
                    break;                                  // one a tick: a cast or a stomp's warning holds it
                }
            }
        }
    }

    void Tick(Map* map, HeroicInfo* info, uint32 diff)
    {
        bool allCapped = AllCapped(map);
        if (allCapped)
            TrashTick(map, info, diff);
        for (auto& [guid, state] : info->bosses)
        {
            Creature* boss = map->GetCreature(guid);
            if (!boss || !boss->IsAlive() || !boss->IsInCombat() || !allCapped)
            {
                if (state.pulled)
                    Reset(boss, state);
                continue;
            }
            if (!state.pulled)
            {
                state.pulled = true;
                boss->TextEmote("Heroic: " + std::string(boss->GetName()) + " grows furious after "
                    + std::to_string(ENRAGE_MS / 60000) + " minutes.", nullptr, true);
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
        }
    }
}

float HeroicDungeons::DamageMultiplier(Creature const* creature)
{
    if (!creature)
        return 1.0f;
    Fury const* fury = creature->CustomData.Get<Fury>("titan_heroic_fury");
    Kit const* kit = creature->CustomData.Get<Kit>("titan_heroic_kit");
    return (fury ? fury->damage : 1.0f) * (kit && kit->champion ? CHAMPION_DAMAGE : 1.0f);
}

bool HeroicDungeons::OwnSpell(Unit const* attacker, SpellInfo const* spellInfo)
{
    Creature const* creature = attacker && spellInfo ? attacker->ToCreature() : nullptr;
    Kit const* kit = creature ? creature->CustomData.Get<Kit>("titan_heroic_kit") : nullptr;
    if (!kit)
        return false;
    for (uint8 i = 0; i < kit->count; ++i)
        if (ABILITIES[kit->abilities[i]].Spell == spellInfo->Id)
            return true;
    return false;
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
        if (info->bosses.empty() && info->trash.empty())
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
        if (!IsHeroicDungeon(creature->GetMap()))
            return;
        if (IsBoss(creature))
            InfoOf(creature->GetMap())->bosses.emplace(creature->GetGUID(), Boss());
        else if (IsTrash(creature) && !creature->CustomData.Get<Kit>("titan_heroic_kit"))
        {
            Equip(creature);
            InfoOf(creature->GetMap())->trash.push_back(creature->GetGUID());
        }
    }
};

// A Heroic Champion's death: an Emblem of Heroism for each Hero in the dungeon.
class titan_heroic_champion : public UnitScript
{
public:
    titan_heroic_champion() : UnitScript("titan_heroic_champion", true, { UNITHOOK_ON_UNIT_DEATH }) { }

    void OnUnitDeath(Unit* unit, Unit* /*killer*/) override
    {
        Creature* creature = unit->ToCreature();
        Kit* kit = creature ? creature->CustomData.Get<Kit>("titan_heroic_kit") : nullptr;
        if (!kit || !kit->champion || kit->rewarded || !IsHeroicDungeon(creature->GetMap()))
            return;
        kit->rewarded = true;
        for (auto const& ref : creature->GetMap()->GetPlayers())
        {
            Player* player = ref.GetSource();
            if (!player || player->IsGameMaster())
                continue;
            if (!player->AddItem(ITEM_EMBLEM_OF_HEROISM, 1))
                ChatHandler(player->GetSession()).SendSysMessage(
                    "|cffff2020Your bags are full: no room for your Emblem of Heroism.|r");
        }
    }
};

void AddSC_heroic_dungeons()
{
    new titan_heroic_dungeon_map();
    new titan_heroic_dungeon_creature();
    new titan_heroic_champion();
}
