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

#include "dungeon_scaling.h"
#include "heroic_dungeons.h"
#include "firepit.h"
#include "onyxia_raid.h"
#include "Chat.h"
#include "CommandScript.h"
#include "Creature.h"
#include "DBCStores.h"
#include "WorldScript.h"
#include "Log.h"
#include "DatabaseEnv.h"
#include "Formulas.h"
#include "Group.h"
#include "Map.h"
#include "Pet.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "SpellInfo.h"
#include "World.h"
#include "wildcard.h"
#include <algorithm>
#include <cmath>
#include <unordered_map>

// Dungeon scaling, Dragonflight's way: every 5-player dungeon is fought at every Hero's own level (and the Firepit's
// test raid, firepit_raid.cpp, as one: its own multipliers on top, its spells never capped, no experience).
//
// The dungeon's creatures are at the group's lowest level (bosses BOSS_LEVELS over): the core's own stats for that
// level (Creature::SelectLevel, through OnBeforeCreatureSelectLevel: health, mana, armor, melee damage), set when a
// creature spawns or respawns and again for every creature out of combat whenever a player enters. Their spells
// (damage, healing, their own buffs' damage: Lightning Shield) carry their native level's amounts, so are scaled by
// the class damage (healing: health) at the level they are at over the native one. Then, for every player in a
// 5-player dungeon:
// - the creature is as if at the player's own level (the same offset from the group's lowest level): in a group of
//   one level that is the level it is at, and nothing changes; a Hero above the group's lowest sees it at theirs, the
//   damage they and their pets deal matched to it (the creature's health at its level over its health at theirs,
//   and their level's factors over the group's) and the damage they take by the creature's damage there over its own
//   (creature_classlevelstats, its class), so a level 45 Hero with a level 12 meets the level 12's creatures as level
//   45 ones;
// - healing between players of different levels by their health the same way (a level 45's heal on a level 12);
// - easier the lower the group: at level 10 creatures have half their health and deal
//   75% of their damage, evenly up to the intended difficulty at the level cap (heroics: always);
// - and twice the health throughout (HEALTH_PASS). Every health factor (the ease, HEALTH_PASS, a Firepit wave's) is the
//   creature's own, real health (ApplyHealth, at the group's lowest level): players' damage is never lowered to make
//   a creature harder, so what they see dealt is what they deal;
//   their damage 65% more (DAMAGE_PASS); a boss's damage the same on every role (BOSS_DAMAGE_TANK,
//   BOSS_DAMAGE_OTHERS: both 1, the tank's extra damage reverted);
// - experience for kills as if the creature were at their level: the core's (none for a creature gray to them) is
//   replaced by Acore::XP::Gain's at that level, split evenly over the group's members in range.
namespace
{
    constexpr uint8 EASE_LEVEL = 10;            // the level the ease is greatest at (and below)
    constexpr float EASE_HEALTH = 0.5f;         // creatures' health there
    constexpr float EASE_DAMAGE = 0.75f;        // creatures' damage there
    constexpr float SPELL_HIT_SWINGS = 3.0f;    // a creature's spell hit on a player: at most 3 of its swings
    constexpr float SPELL_TICK_SWINGS = 1.0f;   // a tick of its: at most 1
    // A Firepit enemy's: half of that (1.5 swings a hit, half a swing a tick). Casting nonstop from range, a pack of
    // casters out-damaged its fighters twice over, and every hit at a damage dealer or healer once it turned.
    constexpr float FIREPIT_SPELL_SHARE = 0.5f;
    // Every scaled creature's health on top of all that (Heroes melted them at the intended difficulty).
    constexpr float HEALTH_PASS = 2.0f;
    // And their damage on top of all that.
    constexpr float DAMAGE_PASS = 1.65f;
    // A dungeon at the level cap on top of all that (its gear item level 95, Dungeon Scaled's level 60 copies):
    // health 20% more, damage 18% more; a heroic one (from item level 120 gear) that again times HEROIC_*. Not the
    // Firepit's maps nor its test raid: they have their own.
    constexpr float CAP_HEALTH = 1.2f, CAP_DAMAGE = 1.18f;
    // HEROIC_DAMAGE 4 until 2026-12-29, then 15% less (3.4), as its area and spell shares (2 to 1.7): heroics owned
    // the Heroes once tanks no longer shrugged everything off.
    constexpr float HEROIC_HEALTH = 4.0f, HEROIC_DAMAGE = 3.4f;
    // A 5-player dungeon at the cap is the end game: its creatures' health (CapHealthOf) and damage (CAP_DAMAGE_PASS)
    // multiplied, every creature keeping its own; heroic damage again HEROIC_DAMAGE, its health its own
    // (HEROIC_*_PASS). Not raids (Onyxia's Lair has its
    // own) nor the Firepit's. Health on top of today's at the cap (HealthFactor, CAP_HEALTH): non-elites and elites
    // CAP_HEALTH_PASS (elites about 250K), a boss CAP_BOSS_HEALTH_PASS, at least CAP_BOSS_HEALTH_MIN (most 800K to
    // 1M).
    constexpr float CAP_HEALTH_PASS = 11.5f;
    constexpr float CAP_BOSS_HEALTH_PASS = 4.0f;
    constexpr float CAP_BOSS_HEALTH_MIN = 800000.0f;
    // A heroic dungeon's own (not normal's times HEROIC_HEALTH): elites about 1.5M, bosses at least 7.5M (3M and 20M
    // took far too long to kill).
    constexpr float HEROIC_HEALTH_PASS = 70.0f;
    constexpr float HEROIC_BOSS_HEALTH_PASS = 60.0f;
    constexpr float HEROIC_BOSS_HEALTH_MIN = 7500000.0f;
    // And every heroic creature's health, bosses' and their floor included, 30% less of all that (still too slow).
    constexpr float HEROIC_HEALTH_CUT = 0.7f;
    // Under this today, a creature built to fall to a hit (eggs, bombs, a boss's swarm): left as it is. Bosses always
    // get theirs.
    constexpr float HEALTH_PASS_FLOOR = 1000.0f;
    // What a creature summons (a boss's adds, a caller's help): this share of it.
    constexpr float SUMMON_HEALTH_SHARE = 0.25f;
    // Their damage (melee and spells) CAP_DAMAGE_PASS times more on top of CAP_DAMAGE, every creature alike, so
    // each keeps its own: trash swings about 1K to 2K (some more), a boss's about 3K to 5K.
    constexpr float CAP_DAMAGE_PASS = 4.0f;
    // A spell that hits several (an area, a chain: Chain Lightning, Volatile Infection) takes AOE_DAMAGE_PASS of the
    // cap's pass, not CAP_DAMAGE_PASS, and heroic's AOE_HEROIC_DAMAGE, not HEROIC_DAMAGE: a pack's or a boss's area
    // spells on top of its blows melted whole groups at once (a Utgarde Pinnacle burst 6K on everyone); none of the
    // passes left them at a hundred. A non-boss's at most AOE_HIT_SWINGS of its swings a hit (AOE_TICK_SWINGS a tick).
    constexpr float AOE_DAMAGE_PASS = 2.5f;
    constexpr float AOE_HEROIC_DAMAGE = 1.7f;
    constexpr float AOE_HIT_SWINGS = 1.5f;
    constexpr float AOE_TICK_SWINGS = 0.75f;
    // A heroic creature's spell of any school but Physical takes HEROIC_SPELL_DAMAGE of heroic's pass, not
    // HEROIC_DAMAGE: the pass was sized for blows, which the Hero's armor (their gear) cuts down, and a spell goes past
    // armor whole: at item level 120 (a damage dealer's 10-15K health) Grand Warlock Nethekurse's Death Coil hit for
    // 4K, a crit 6K, enraged 9K and more. A Physical one (Mortal Strike, a weapon strike) keeps it: armor takes it.
    constexpr float HEROIC_SPELL_DAMAGE = 1.7f;
    // A boss's damage on a Hero by their role. Both 1: tanks took 2.25 times (others 85%), reverted.
    constexpr float BOSS_DAMAGE_TANK = 1.0f;
    constexpr float BOSS_DAMAGE_OTHERS = 1.0f;
    // A heroic 5-player dungeon's boss (and what it summons) at the cap: this share of its damage, on top of the
    // heroic cut (HEROIC_DAMAGE 3.4): bosses still one-shot groups (2026-12-29).
    constexpr float HEROIC_BOSS_DAMAGE = 0.75f;
    // A boss kill's experience: this share of the Hero's level, for every member alike.
    constexpr float BOSS_EXPERIENCE_SHARE = 0.75f;
    constexpr uint8 HEALTH_PROXY_CLASS = CLASS_WARRIOR;         // players' health by level: a warrior creature's
    constexpr uint8 HIGHEST_STATS_LEVEL = 83;
    constexpr uint8 BOSS_LEVELS = 2;            // bosses over the group's lowest level
    // The most a creature's DamageModifier counts for (creature_template; trash, bosses): each expansion tuned its own
    // (dungeon elites: Classic's about 4.6, Wrath's 7.5 to 15), which at a level 20's base damage made a pack of
    // Wrath trash hit for hundreds. Melee and spells alike.
    constexpr float MAX_DAMAGE_MODIFIER = 3.0f;
    constexpr float MAX_BOSS_DAMAGE_MODIFIER = 5.0f;
    constexpr uint8 NATIVE_LEVEL_SPREAD = 10;   // a creature this far from the dungeon's level counts as at it

    // A dungeon's scaling, on its map (its own thread's).
    struct ScalingInfo : public DataMap::Base
    {
        uint8 target = 0;                       // the level the creatures are at (0: no player yet, native levels)
        int16 native = -1;                      // the dungeon's own level (LFGDungeons.dbc; -1 not looked up, 0 none)
        uint8 expansion = 0;                    // and its expansion (creature_classlevelstats' damage column)
    };

    bool granting = false;                      // our own experience, through OnPlayerGiveXP

    // A 5-player dungeon, the Firepit's test raid (firepit_raid.cpp) or Onyxia's Lair (onyxia_raid.cpp).
    bool IsScaled(Map const* map)
    {
        return map && map->IsDungeon() && map->GetInstanceId()
            && (!map->IsRaid() || FirepitRaid::IsRaid(map) || OnyxiaRaid::IsRaid(map));
    }

    uint8 MaxLevel()
    {
        return uint8(sWorld->getIntConfig(CONFIG_MAX_PLAYER_LEVEL));
    }

    // How far along from the ease to the intended difficulty a level is (0 at EASE_LEVEL, 1 at the cap).
    float Progress(uint8 level)
    {
        uint8 cap = MaxLevel();
        if (cap <= EASE_LEVEL)
            return 1.0f;
        return std::clamp(float(int32(level) - EASE_LEVEL) / float(cap - EASE_LEVEL), 0.0f, 1.0f);
    }

    float HealthFactor(uint8 level)
    {
        return (EASE_HEALTH + (1.0f - EASE_HEALTH) * Progress(level)) * HEALTH_PASS;
    }

    // The level cap's and heroic's difficulty on a dungeon (CAP_*, HEROIC_*): 1 below the cap or in the Firepit.
    bool AtCapDifficulty(Map const* map, uint8 level)
    {
        return map && level >= MaxLevel() && !Firepit::IsMap(map->GetId()) && !FirepitRaid::IsRaid(map);
    }

    float CapHealth(Map const* map, uint8 level)
    {
        return AtCapDifficulty(map, level)
            ? CAP_HEALTH * (map->IsHeroic() ? HEROIC_HEALTH * HEROIC_HEALTH_CUT : 1.0f) : 1.0f;
    }

    float CapDamage(Map const* map, uint8 level)
    {
        if (!AtCapDifficulty(map, level))
            return 1.0f;
        return CAP_DAMAGE * (map->IsRaid() ? 1.0f : CAP_DAMAGE_PASS) * (map->IsHeroic() ? HEROIC_DAMAGE : 1.0f);
    }

    // A spell that hits several: an area or a chain (Chain Lightning).
    bool IsAreaSpell(SpellInfo const* spellInfo)
    {
        if (!spellInfo)
            return false;
        if (spellInfo->IsAffectingArea())
            return true;
        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
            if (effect.ChainTarget > 1)
                return true;
        return false;
    }

    // An area spell's share of the cap's damage (CapDamage): the passes taken off, heroic's its own. Any other: in a
    // heroic, a spell armor does not take HEROIC_SPELL_DAMAGE of heroic's; else 1.
    float AreaShare(Map const* map, uint8 level, SpellInfo const* spellInfo)
    {
        if (!map || !AtCapDifficulty(map, level) || map->IsRaid() || !spellInfo)
            return 1.0f;
        if (IsAreaSpell(spellInfo))
            return (AOE_DAMAGE_PASS / CAP_DAMAGE_PASS) * (map->IsHeroic() ? AOE_HEROIC_DAMAGE / HEROIC_DAMAGE : 1.0f);
        if (map->IsHeroic() && spellInfo->GetSchoolMask() != SPELL_SCHOOL_MASK_NORMAL)
            return HEROIC_SPELL_DAMAGE / HEROIC_DAMAGE;
        return 1.0f;
    }

    // The level squish (tools/squish/squish.py) lowered the Burning Crusade's and Wrath's creatures' levels (their
    // stats Classic's at the new one), not their spells' amounts: those stay their original level's. Each squished
    // creature's original level and expansion (titan_squish_creature_original; the expansion by the level where the
    // template has it 0), loaded at start-up.
    struct Original
    {
        uint8 level;
        uint8 expansion;
    };
    std::unordered_map<uint32, Original> originals;

    void LoadOriginals()
    {
        originals.clear();
        if (!WorldDatabase.Query("SHOW TABLES LIKE 'titan_squish_creature_original'"))
            return;
        QueryResult result = WorldDatabase.Query("SELECT `entry`, `maxlevel`, `exp` FROM "
            "`titan_squish_creature_original`");
        if (!result)
            return;
        do
        {
            Field* fields = result->Fetch();
            uint32 entry = fields[0].Get<uint32>();
            uint8 level = fields[1].Get<uint8>();
            CreatureTemplate const* info = sObjectMgr->GetCreatureTemplate(entry);
            if (!info || level <= info->maxlevel || level > HIGHEST_STATS_LEVEL)
                continue;
            uint8 expansion = uint8(std::clamp<int32>(fields[2].Get<int16>(), 0, EXPANSION_WRATH_OF_THE_LICH_KING));
            expansion = std::max<uint8>(expansion, level > 70 ? EXPANSION_WRATH_OF_THE_LICH_KING
                : level > 60 ? EXPANSION_THE_BURNING_CRUSADE : 0);
            originals[entry] = { level, expansion };
        } while (result->NextRow());
        LOG_INFO("module", "mod-titan: {} squished creatures' spells scaled from their original level",
            originals.size());
    }

    // A creature's health factor for a player at that level (bosses alike: no health of their own on top), the level
    // cap's and heroic's (CapHealth), and a Firepit wave's on it.
    float HealthFactorOf(Creature const* creature, uint8 level)
    {
        return HealthFactor(level) * CapHealth(creature->GetMap(), level) * Firepit::HealthMultiplier(creature);
    }

    uint8 TargetLevel(Map* map);
    bool IsDungeonCreature(Creature const* creature);

    // A dungeon boss: flagged so (an encounter of the dungeon's, instance_encounters), a boss by rank, or one by its
    // script (boss_*: the optional bosses no encounter names, Rhahk'Zor's kin).
    bool IsBoss(Creature const* creature)
    {
        if (!creature)
            return false;
        if (creature->IsDungeonBoss() || creature->GetCreatureTemplate()->rank == CREATURE_ELITE_WORLDBOSS)
            return true;
        std::string script = creature->GetScriptName();
        return script.rfind("boss_", 0) == 0;
    }

    // A boss, or what a boss summoned (its void zones, its adds' triggers).
    bool FromBoss(Creature const* creature)
    {
        if (IsBoss(creature))
            return true;
        if (!creature || !creature->IsSummon())
            return false;
        Unit* summoner = creature->ToTempSummon()->GetSummonerUnit();
        return summoner && IsBoss(summoner->ToCreature());
    }

    // A 5-player dungeon's creature's health at the cap (the multipliers above, heroic's own); 0: not raised
    // (not at the cap, a raid, a critter, totem or trigger, or one built to fall to a hit), its health worked out as
    // below the cap.
    float CapHealthOf(Creature const* creature, uint8 target)
    {
        Map const* map = creature->GetMap();
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        if (map->IsRaid() || !AtCapDifficulty(map, target) || info->type == CREATURE_TYPE_CRITTER
            || info->type == CREATURE_TYPE_TOTEM || (info->flags_extra & CREATURE_FLAG_EXTRA_TRIGGER))
            return 0.0f;
        bool boss = IsBoss(creature);
        float health = float(creature->GetCreateHealth()) * HealthFactor(target) * CAP_HEALTH;
        if (!boss && health < HEALTH_PASS_FLOOR)
            return 0.0f;
        bool heroic = map->IsHeroic();
        float const cut = heroic ? HEROIC_HEALTH_CUT : 1.0f;
        if (boss)
            return cut * std::max(health * (heroic ? HEROIC_BOSS_HEALTH_PASS : CAP_BOSS_HEALTH_PASS),
                heroic ? HEROIC_BOSS_HEALTH_MIN : CAP_BOSS_HEALTH_MIN);
        return cut * health * (heroic ? HEROIC_HEALTH_PASS : CAP_HEALTH_PASS)
            * (creature->IsSummon() ? SUMMON_HEALTH_SHARE : 1.0f);
    }

    // A boss's damage on a player (or their pet) by the player's role: a tank (the player themself) takes
    // BOSS_DAMAGE_TANK, anyone else BOSS_DAMAGE_OTHERS; in a heroic at the cap, HEROIC_BOSS_DAMAGE of that.
    float BossRoleScale(Unit* target, Unit* attacker)
    {
        Creature* enemy = attacker ? attacker->ToCreature() : nullptr;
        if (!enemy || enemy->IsControlledByPlayer() || enemy->IsPet() || !FromBoss(enemy) || !target
            || !target->GetCharmerOrOwnerPlayerOrPlayerItself())
            return 1.0f;
        Player* player = target->ToPlayer();
        Map const* map = enemy->GetMap();
        Player const* owner = target->GetCharmerOrOwnerPlayerOrPlayerItself();
        float heroic = map && map->IsHeroic() && !map->IsRaid() && AtCapDifficulty(map, owner->GetLevel())
            ? HEROIC_BOSS_DAMAGE : 1.0f;
        return heroic
            * (player && Wildcard::GetRole(player) == Wildcard::ROLE_TANK ? BOSS_DAMAGE_TANK : BOSS_DAMAGE_OTHERS);
    }

    float DamageFactor(uint8 level)
    {
        return (EASE_DAMAGE + (1.0f - EASE_DAMAGE) * Progress(level)) * DAMAGE_PASS;
    }

    ScalingInfo* Info(Map* map)
    {
        return map->CustomData.GetDefault<ScalingInfo>("titan_dungeon_scaling");
    }

    // The lowest player's level (GMs aside).
    uint8 LowestPlayer(Map* map)
    {
        uint8 lowest = 0;
        for (auto const& ref : map->GetPlayers())
            if (Player* player = ref.GetSource())
                if (!player->IsGameMaster() && (!lowest || player->GetLevel() < lowest))
                    lowest = player->GetLevel();
        return lowest;
    }

    // The level the creatures are scaled to.
    uint8 TargetLevel(Map* map)
    {
        uint8 target = Info(map)->target;
        return target ? target : LowestPlayer(map);
    }

    // The dungeon's own creature (not a player's pet, guardian, totem or charm).
    bool IsDungeonCreature(Creature const* creature)
    {
        return !creature->IsPet() && !creature->IsControlledByPlayer() && !creature->GetCharmerOrOwnerGUID().IsPlayer();
    }

    uint8 LevelInDungeon(Creature const* creature, uint8 target)
    {
        int32 level = int32(target) + (creature->IsDungeonBoss() ? BOSS_LEVELS : 0);
        return uint8(std::clamp<int32>(level, 1, HIGHEST_STATS_LEVEL));
    }

    // The level a creature is to a player: the player's, with the creature's offset from the group's lowest level.
    uint8 LevelFor(Creature const* creature, uint8 playerLevel, uint8 target)
    {
        int32 level = int32(playerLevel) + int32(creature->GetLevel()) - int32(target ? target : creature->GetLevel());
        return uint8(std::clamp<int32>(level, 1, HIGHEST_STATS_LEVEL));
    }

    CreatureBaseStats const* Stats(uint8 level, uint8 unitClass)
    {
        return sObjectMgr->GetCreatureBaseStats(std::min(level, HIGHEST_STATS_LEVEL), unitClass);
    }

    float Health(uint8 level, uint8 unitClass, uint8 expansion)
    {
        CreatureBaseStats const* stats = Stats(level, unitClass);
        return stats ? float(stats->BaseHealth[expansion]) : 0.0f;
    }

    float Damage(uint8 level, uint8 unitClass, uint8 expansion)
    {
        CreatureBaseStats const* stats = Stats(level, unitClass);
        return stats ? stats->BaseDamage[expansion] : 0.0f;
    }

    // The player behind a unit (itself, or its pet's, totem's or guardian's owner).
    Player* PlayerOf(Unit* unit)
    {
        return unit ? unit->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
    }

    // A creature fighting for the dungeon (not one a player controls).
    Creature* EnemyOf(Unit* unit)
    {
        Creature* creature = unit ? unit->ToCreature() : nullptr;
        return creature && !creature->IsControlledByPlayer() && !creature->IsPet() ? creature : nullptr;
    }

    // A vehicle a player rides (the Oculus' drakes): its fights are its own, at the level they were made for.
    Creature* RiddenVehicle(Unit* unit)
    {
        Creature* creature = unit ? unit->ToCreature() : nullptr;
        return creature && creature->IsVehicle() && creature->GetCharmerGUID().IsPlayer() ? creature : nullptr;
    }

    // A creature's original level and expansion (the squish's, else its template's).
    Original OriginalOf(Creature const* creature)
    {
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        if (auto original = originals.find(info->Entry); original != originals.end())
            return original->second;
        return { std::max(info->minlevel, info->maxlevel), info->expansion };
    }

    // A creature's health now over the health it was made with: what fixed amounts made for it (a drake's spells,
    // Varos' beams on a drake) are worth now.
    float HealthNowOverMade(Creature const* creature)
    {
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        Original original = OriginalOf(creature);
        float made = Health(original.level, info->unit_class, original.expansion) * info->ModHealth;
        return made > 0.0f ? float(creature->GetMaxHealth()) / made : 1.0f;
    }

    // Damage between a ridden vehicle and a dungeon creature, as the fight was made (both at their original
    // levels) and then by each one's health now: a drake's spell by its target's health, the creature's spell on a
    // drake by the drake's (its blow first back to its original level's). 0: not such a fight.
    float VehicleScale(Unit* target, Unit* attacker, bool melee)
    {
        if (!target || !attacker || !IsScaled(target->GetMap()))
            return 0.0f;
        if (RiddenVehicle(attacker))
            if (Creature* enemy = EnemyOf(target))
                return HealthNowOverMade(enemy);
        if (Creature* drake = RiddenVehicle(target))
            if (Creature* enemy = EnemyOf(attacker))
            {
                float scale = HealthNowOverMade(drake);
                if (melee)
                {
                    CreatureTemplate const* info = enemy->GetCreatureTemplate();
                    Original original = OriginalOf(enemy);
                    float made = Damage(original.level, info->unit_class, original.expansion);
                    float now = Damage(enemy->GetLevel(), info->unit_class, info->expansion);
                    scale *= now > 0.0f && made > 0.0f ? made / now : 1.0f;
                }
                return scale;
            }
        return 0.0f;
    }

    // Damage between two dungeon creatures (the Arcatraz' Defenders and the Protean Horrors they hold back, an
    // escort's guards and their ambushers), as the fight was made: by its target's health now over what it was made
    // with (both carry the dungeon's health factors, damage between them none: the Defenders' blows barely
    // scratched the Horrors, which piled up), a blow first back to its attacker's original level's. 0: not such a
    // fight.
    float CreatureFightScale(Unit* target, Unit* attacker, bool melee)
    {
        Creature* hit = EnemyOf(target);
        Creature* enemy = EnemyOf(attacker);
        if (!hit || !enemy || hit == enemy || !IsScaled(hit->GetMap()) || !IsDungeonCreature(hit)
            || !IsDungeonCreature(enemy))
            return 0.0f;
        float scale = HealthNowOverMade(hit);
        if (melee)
        {
            CreatureTemplate const* info = enemy->GetCreatureTemplate();
            Original original = OriginalOf(enemy);
            float made = Damage(original.level, info->unit_class, original.expansion);
            float now = Damage(enemy->GetLevel(), info->unit_class, info->expansion);
            scale *= now > 0.0f && made > 0.0f ? made / now : 1.0f;
        }
        return scale;
    }

    // The level the dungeon was made for: its Dungeon Finder target level (this difficulty's, else any), 0 if none.
    uint8 DungeonLevel(Map* map)
    {
        ScalingInfo* scaling = Info(map);
        if (scaling->native < 0)
        {
            scaling->native = 0;
            for (LFGDungeonEntry const* dungeon : sLFGDungeonStore)
                if (dungeon->MapID == map->GetId() && dungeon->TargetLevel
                    && (!scaling->native || dungeon->Difficulty == uint32(map->GetDifficulty())))
                {
                    scaling->native = int16(dungeon->TargetLevel);
                    scaling->expansion = uint8(std::min<uint32>(dungeon->ExpansionLevel,
                        EXPANSION_WRATH_OF_THE_LICH_KING));
                }
        }
        return uint8(scaling->native);
    }

    // A creature's native level, its spells' amounts are for: its template's; the dungeon's for a trigger, or for one
    // far from it (invisible stalkers and helpers are often level 1 or 80, whatever the dungeon).
    uint8 NativeLevel(Creature* creature)
    {
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        uint8 native = std::max(info->minlevel, info->maxlevel);
        uint8 dungeon = DungeonLevel(creature->GetMap());
        if (dungeon && (creature->HasFlagsExtra(CREATURE_FLAG_EXTRA_TRIGGER)
            || std::abs(int32(native) - int32(dungeon)) > NATIVE_LEVEL_SPREAD))
            return dungeon;
        return native;
    }

    // A dungeon creature's spell, from its native level's amount to the level it is at: by its class damage there
    // over its own (healing: health). Spells by a share of health stay as they are.
    float SpellScale(Unit* caster, SpellInfo const* spellInfo, bool healing)
    {
        Creature* creature = caster ? caster->ToCreature() : nullptr;
        if (!creature || !spellInfo || !IsDungeonCreature(creature) || !IsScaled(creature->GetMap())
            || spellInfo->HasAura(SPELL_AURA_PERIODIC_DAMAGE_PERCENT))
            return 1.0f;
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        uint8 native = NativeLevel(creature);
        uint8 nativeExpansion = info->expansion;
        // A squished creature's spells: from its original level's (a level 80's at 60: a fifth).
        if (auto original = originals.find(info->Entry); original != originals.end()
            && !creature->HasFlagsExtra(CREATURE_FLAG_EXTRA_TRIGGER))
        {
            native = original->second.level;
            nativeExpansion = original->second.expansion;
        }
        if (native == creature->GetLevel() && nativeExpansion == info->expansion)
            return 1.0f;
        float own = healing ? Health(native, info->unit_class, nativeExpansion)
            : Damage(native, info->unit_class, nativeExpansion);
        float now = healing ? Health(creature->GetLevel(), info->unit_class, info->expansion)
            : Damage(creature->GetLevel(), info->unit_class, info->expansion);
        return own > 0.0f && now > 0.0f ? now / own : 1.0f;
    }

    // A boss mechanic a player deals to another (a spell they don't know: Krystallus' Shatter, cast by each stoned
    // player on those around them; a pulse from a tank's debuff): from the dungeon's level to the one hit's, as a
    // creature's spell, and the ease; and always BOSS_DAMAGE_OTHERS, never a tank's (a pulse from the tank would
    // otherwise shred those about them).
    float MechanicScale(Unit* target, Unit* attacker, SpellInfo const* spellInfo)
    {
        Player* caster = attacker ? attacker->ToPlayer() : nullptr;
        Player* hit = PlayerOf(target);
        if (!caster || !hit || !spellInfo || target == attacker || !IsScaled(caster->GetMap())
            || caster->HasSpell(spellInfo->Id))
            return 1.0f;
        if (spellInfo->HasAura(SPELL_AURA_PERIODIC_DAMAGE_PERCENT))
            return BOSS_DAMAGE_OTHERS;
        uint8 native = DungeonLevel(caster->GetMap());
        if (!native || native <= hit->GetLevel())
            return BOSS_DAMAGE_OTHERS;
        uint8 expansion = Info(caster->GetMap())->expansion;
        float own = Damage(native, HEALTH_PROXY_CLASS, expansion);
        // At the level hit, Classic's rows: the squish gave every creature those.
        float now = Damage(hit->GetLevel(), HEALTH_PROXY_CLASS, 0);
        return (own > 0.0f && now > 0.0f ? now / own * DamageFactor(hit->GetLevel())
            * CapDamage(caster->GetMap(), hit->GetLevel())
            * AreaShare(caster->GetMap(), hit->GetLevel(), spellInfo) : 1.0f) * BOSS_DAMAGE_OTHERS;
    }

    // A dungeon creature's damage (melee and spells) with its DamageModifier capped (MAX_DAMAGE_MODIFIER; a raid
    // boss's of the test raid a dungeon boss's).
    float ModifierCap(Unit* attacker)
    {
        Creature* creature = attacker ? attacker->ToCreature() : nullptr;
        if (!creature || !IsDungeonCreature(creature) || !IsScaled(creature->GetMap()))
            return 1.0f;
        float modifier = creature->GetCreatureTemplate()->DamageModifier;
        float cap = creature->IsDungeonBoss() || (FirepitRaid::IsRaid(creature->GetMap()) && IsBoss(creature))
            ? MAX_BOSS_DAMAGE_MODIFIER : MAX_DAMAGE_MODIFIER;
        return modifier > cap ? cap / modifier : 1.0f;
    }

    // A spell's: ModifierCap, but in the test raid only for one off the weapon (Saber Lash): its boss's own spells
    // carry their amounts (Bone Storm, Coldflame), not cut by a raid boss's huge modifier.
    float SpellModifierCap(Unit* attacker, SpellInfo const* spellInfo)
    {
        if (spellInfo && attacker && FirepitRaid::IsRaid(attacker->GetMap())
            && !spellInfo->HasEffect(SPELL_EFFECT_WEAPON_DAMAGE)
            && !spellInfo->HasEffect(SPELL_EFFECT_WEAPON_DAMAGE_NOSCHOOL)
            && !spellInfo->HasEffect(SPELL_EFFECT_WEAPON_PERCENT_DAMAGE)
            && !spellInfo->HasEffect(SPELL_EFFECT_NORMALIZED_WEAPON_DMG))
            return 1.0f;
        return ModifierCap(attacker);
    }

    // A creature's level and the stats the core gives it there (Creature::UpdateEntry's armor, then every stat).
    void Rescale(Creature* creature)
    {
        creature->SelectLevel(true);
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        if (CreatureBaseStats const* stats = sObjectMgr->GetCreatureBaseStats(creature->GetLevel(), info->unit_class))
            creature->SetStatFlatModifier(UNIT_MOD_ARMOR, BASE_VALUE, stats->GenerateArmor(info));
        creature->UpdateAllStats();
    }

    // Every creature of the dungeon out of combat to the group's lowest level (a fight in progress keeps its own).
    void ScaleTo(Map* map, uint8 target)
    {
        ScalingInfo* info = Info(map);
        if (!target || info->target == target)
            return;
        info->target = target;
        for (auto const& [spawnId, creature] : map->GetCreatureBySpawnIdStore())
            if (creature->IsInWorld() && creature->IsAlive() && !creature->IsInCombat() && IsDungeonCreature(creature))
                Rescale(creature);
    }

    // Every dungeon creature's level and health sent again (a player leveled: their view of each changed).
    void Resend(Map* map)
    {
        for (auto const& [spawnId, creature] : map->GetCreatureBySpawnIdStore())
            if (creature->IsInWorld() && IsDungeonCreature(creature))
                for (uint16 index : { UNIT_FIELD_LEVEL, UNIT_FIELD_HEALTH, UNIT_FIELD_MAXHEALTH })
                    creature->ForceValuesUpdateAtIndex(index);
    }

    // Damage a player (or their pet) deals to a creature, or takes from one.
    float DamageScale(Unit* target, Unit* attacker)
    {
        if (!attacker || !target || !IsScaled(target->GetMap()))
            return 1.0f;

        if (Creature* enemy = EnemyOf(target))
            if (Player* player = PlayerOf(attacker))
            {
                CreatureTemplate const* info = enemy->GetCreatureTemplate();
                uint8 at = LevelFor(enemy, player->GetLevel(), TargetLevel(enemy->GetMap()));
                float own = Health(enemy->GetLevel(), info->unit_class, info->expansion);
                float there = Health(at, info->unit_class, info->expansion);
                float scale = there > 0.0f ? own / there : 1.0f;
                // The creature's own health carries the dungeon's factors (ApplyHealth, at the group's level): the
                // Hero's damage is never lowered for them, only matched to their level against the group's (1 in a
                // group of one level).
                uint8 target = TargetLevel(enemy->GetMap());
                return scale * (target ? HealthFactor(target) / HealthFactor(player->GetLevel()) : 1.0f);
            }

        if (Creature* enemy = EnemyOf(attacker))
            if (Player* player = PlayerOf(target))
            {
                CreatureTemplate const* info = enemy->GetCreatureTemplate();
                uint8 at = LevelFor(enemy, player->GetLevel(), TargetLevel(enemy->GetMap()));
                float own = Damage(enemy->GetLevel(), info->unit_class, info->expansion);
                float there = Damage(at, info->unit_class, info->expansion);
                float scale = own > 0.0f ? there / own : 1.0f;
                return scale * DamageFactor(player->GetLevel()) * CapDamage(enemy->GetMap(), player->GetLevel())
                    * Firepit::DamageMultiplier(enemy)
                    * FirepitRaid::DamageMultiplier(enemy) * HeroicDungeons::DamageMultiplier(enemy)
                    * OnyxiaRaid::DamageMultiplier(enemy)
                    * Firepit::RoleDamageTaken(player);
            }

        return 1.0f;
    }

    // A dungeon creature's area spell on a player: AreaShare (DamageScale gave it the cap's whole).
    float CreatureAreaShare(Unit* target, Unit* attacker, SpellInfo const* spellInfo)
    {
        Creature* enemy = EnemyOf(attacker);
        Player* player = PlayerOf(target);
        if (!enemy || !player || !IsScaled(enemy->GetMap()))
            return 1.0f;
        return AreaShare(enemy->GetMap(), player->GetLevel(), spellInfo);
    }

    // A dungeon creature's spell on a player, at most so many of its own swings at them (SPELL_HIT_SWINGS a hit,
    // SPELL_TICK_SWINGS a tick): a caster's spells carried far more than its blows (1,200-1,500 a cast against
    // swings of 100 in the Firepit at level 15). A boss's are its mechanics: not capped (the test raid's: none, its
    // Coldflames' and Bone Spikes' alike), nor an invisible trigger's (Skadi's Freezing Cloud: a trigger's swing is
    // next to nothing). 0: no cap.
    float SpellCap(Unit* target, Unit* attacker, float swings)
    {
        Creature* enemy = EnemyOf(attacker);
        if (!enemy || !PlayerOf(target) || !IsScaled(enemy->GetMap()) || enemy->IsDungeonBoss()
            || enemy->HasFlagsExtra(CREATURE_FLAG_EXTRA_TRIGGER) || enemy->HasUnitFlag(UNIT_FLAG_NOT_SELECTABLE)
            || enemy->isWorldBoss() || Firepit::IsBoss(enemy) || FirepitRaid::IsRaid(enemy->GetMap()))
            return 0.0f;
        float swing = (enemy->GetFloatValue(UNIT_FIELD_MINDAMAGE) + enemy->GetFloatValue(UNIT_FIELD_MAXDAMAGE)) / 2.0f;
        swing *= DamageScale(target, attacker) * ModifierCap(attacker);
        if (Firepit::IsEnemy(enemy))
            swings *= FIREPIT_SPELL_SHARE;
        return swing > 0.0f ? swing * swings : 0.0f;
    }

    // How a dungeon creature looks to a player: at their level, its health as much as their damage takes to empty it
    // (DamageScale's own over there, and the ease), so a level 60 sees a level 60 creature with a level 60's health.
    struct View
    {
        uint8 level;
        float health;                           // the factor on its health and maximum health
    };

    View ViewFor(Creature const* creature, Player const* viewer)
    {
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        uint8 at = LevelFor(creature, viewer->GetLevel(), TargetLevel(creature->GetMap()));
        float own = Health(creature->GetLevel(), info->unit_class, info->expansion);
        float there = Health(at, info->unit_class, info->expansion);
        uint8 target = TargetLevel(creature->GetMap());
        float factor = own > 0.0f ? there / own * (target ? HealthFactor(viewer->GetLevel()) / HealthFactor(target)
            : 1.0f) : 1.0f;
        return { at, factor };
    }

    uint32 Shown(uint32 health, float factor)
    {
        return health ? std::max<uint32>(1, uint32(float(health) * factor + 0.5f)) : 0;
    }

    template <typename T>
    void Scale(T& amount, float scale)
    {
        if (scale != 1.0f && amount > 0)
            amount = T(std::max(1.0f, float(amount) * scale + 0.5f));
    }

    // Experience for a kill, as if the creature were at the player's level (Acore::XP::Gain's and KillRewarder's).
    uint32 KillExperience(Player* player, Creature* creature, uint8 target, uint32 members, float groupRate)
    {
        uint8 level = player->GetLevel();
        uint32 gain = Acore::XP::BaseGain(level, LevelFor(creature, level, target),
            GetContentLevelsForMapAndZone(creature->GetMapId(), creature->GetZoneId()));
        if (!gain)
            return 0;

        CreatureTemplate const* info = creature->GetCreatureTemplate();
        float xp = float(gain) * info->ModExperience * sWorld->getRate(RATE_XP_KILL);
        if (creature->isElite())
            xp *= 2.0f;
        if (info->ModHealth <= 0.75f && info->ModHealth >= 0.0f)  // weak creatures give less (KillRewarder)
            xp *= info->ModHealth;
        xp *= groupRate / float(std::max<uint32>(members, 1));
        xp *= player->GetTotalAuraMultiplier(SPELL_AURA_MOD_XP_PCT);
        return uint32(xp);
    }

    // The player the kill rewards, as Unit::Kill finds them: the creature's tapper, else its tapping group's first
    // member in range.
    Player* Rewarded(Creature* creature)
    {
        if (!creature->IsDamageEnoughForLootingAndReward() || creature->IsLootRewardDisabled())
            return nullptr;
        if (Player* tapper = creature->GetLootRecipient())
            if (tapper->IsInMap(creature))
                return tapper;
        if (Group* group = creature->GetLootRecipientGroup())
            for (GroupReference* itr = group->GetFirstMember(); itr; itr = itr->next())
                if (Player* member = itr->GetSource())
                    if (member->IsAtLootRewardDistance(creature))
                        return member;
        return nullptr;
    }

    void RewardKill(Creature* creature)
    {
        if (creature->IsTotem() || creature->IsPet() || creature->IsCritter()
            || creature->HasFlagsExtra(CREATURE_FLAG_EXTRA_NO_XP))
            return;
        Player* player = Rewarded(creature);
        if (!player)
            return;

        std::vector<Player*> members;
        Group* group = player->GetGroup();
        if (group)
        {
            for (GroupReference* itr = group->GetFirstMember(); itr; itr = itr->next())
                if (Player* member = itr->GetSource())
                    if (member == player || member->IsAtGroupRewardDistance(creature))
                        members.push_back(member);
        }
        else
            members.push_back(player);

        uint32 alive = uint32(std::count_if(members.begin(), members.end(), [](Player* m) { return m->IsAlive(); }));
        float groupRate = group ? Acore::XP::xp_in_group_rate(alive, false) : 1.0f;
        uint8 target = TargetLevel(creature->GetMap());
        for (Player* member : members)
        {
            if (!member->IsAlive() || member->GetLevel() >= MaxLevel())
                continue;
            // A boss: BOSS_EXPERIENCE_SHARE of the member's level, whatever the boss (their own experience rates
            // differ wildly: some gave a level's worth, some a trash pack's).
            uint32 xp = IsBoss(creature)
                ? uint32(float(member->GetUInt32Value(PLAYER_NEXT_LEVEL_XP)) * BOSS_EXPERIENCE_SHARE)
                : KillExperience(member, creature, target, group ? alive : 1, groupRate);
            if (!xp)
                continue;
            granting = true;
            sScriptMgr->OnPlayerGiveXP(member, xp, creature, XPSOURCE_KILL);
            granting = false;
            member->GiveXP(xp, creature, groupRate);
            if (Pet* pet = member->GetPet())
                pet->GivePetXP(group ? xp / 2 : xp);
        }
    }
}

class titan_dungeon_scaling_unit : public UnitScript
{
public:
    titan_dungeon_scaling_unit() : UnitScript("titan_dungeon_scaling_unit", true, {
        UNITHOOK_MODIFY_MELEE_DAMAGE,
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN,
        UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK,
        UNITHOOK_MODIFY_HEAL_RECEIVED,
        UNITHOOK_ON_UNIT_DEATH,
        UNITHOOK_SHOULD_TRACK_VALUES_UPDATE_POS_BY_INDEX,
        UNITHOOK_ON_PATCH_VALUES_UPDATE
    }) { }

    // A dungeon creature's level, health and maximum health go to each player as they see it (ViewFor): the core
    // builds the fields once and patches these per receiver.
    bool ShouldTrackValuesUpdatePosByIndex(Unit const* unit, uint8 /*updateType*/, uint16 index) override
    {
        if (index != UNIT_FIELD_LEVEL && index != UNIT_FIELD_HEALTH && index != UNIT_FIELD_MAXHEALTH)
            return false;
        Creature const* creature = unit->ToCreature();
        return creature && IsDungeonCreature(creature) && IsScaled(creature->GetMap());
    }

    void OnPatchValuesUpdate(Unit const* unit, ByteBuffer& buffer, BuildValuesCachePosPointers& positions,
        Player* target) override
    {
        if (positions.other.empty() || !target)
            return;
        Creature const* creature = unit->ToCreature();
        if (!creature || !IsDungeonCreature(creature) || !IsScaled(creature->GetMap()))
            return;
        View view = ViewFor(creature, target);
        for (auto const& [index, position] : positions.other)
        {
            if (index == UNIT_FIELD_LEVEL)
                buffer.put<uint32>(position, view.level);
            else if (index == UNIT_FIELD_HEALTH)
                buffer.put<uint32>(position, Shown(creature->GetHealth(), view.health));
            else if (index == UNIT_FIELD_MAXHEALTH)
                buffer.put<uint32>(position, Shown(creature->GetMaxHealth(), view.health));
        }
    }

    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        // The test raid's Marrowgar and Onyxia's Lair's Onyxia and brood swing for a set amount (armor still
        // taken off after).
        if (uint32 swing = std::max(FirepitRaid::MeleeSwing(target, attacker),
            OnyxiaRaid::MeleeSwing(target, attacker)))
        {
            damage = swing;
            return;
        }
        if (float vehicle = VehicleScale(target, attacker, true); vehicle > 0.0f)
        {
            Scale(damage, vehicle);
            return;
        }
        if (float fight = CreatureFightScale(target, attacker, true); fight > 0.0f)
        {
            Scale(damage, fight);
            return;
        }
        Scale(damage, DamageScale(target, attacker) * ModifierCap(attacker) * BossRoleScale(target, attacker));
    }

    void ModifySpellDamageTaken(Unit* target, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        if (HeroicDungeons::OwnSpell(attacker, spellInfo))
            return;
        if (float vehicle = VehicleScale(target, attacker, false); vehicle > 0.0f)
        {
            Scale(damage, vehicle);
            return;
        }
        if (float fight = CreatureFightScale(target, attacker, false); fight > 0.0f)
        {
            Scale(damage, fight);
            return;
        }
        Scale(damage, DamageScale(target, attacker) * SpellScale(attacker, spellInfo, false)
            * SpellModifierCap(attacker, spellInfo) * MechanicScale(target, attacker, spellInfo)
            * BossRoleScale(target, attacker) * CreatureAreaShare(target, attacker, spellInfo));
        bool area = IsAreaSpell(spellInfo);
        if (float most = SpellCap(target, attacker, area ? AOE_HIT_SWINGS : SPELL_HIT_SWINGS);
            most > 0.0f && float(damage) > most)
            damage = int32(most);
    }

    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage,
        SpellInfo const* spellInfo) override
    {
        if (HeroicDungeons::OwnSpell(attacker, spellInfo))
            return;
        if (float vehicle = VehicleScale(target, attacker, false); vehicle > 0.0f)
        {
            Scale(damage, vehicle);
            return;
        }
        if (float fight = CreatureFightScale(target, attacker, false); fight > 0.0f)
        {
            Scale(damage, fight);
            return;
        }
        Scale(damage, DamageScale(target, attacker) * SpellScale(attacker, spellInfo, false)
            * SpellModifierCap(attacker, spellInfo) * MechanicScale(target, attacker, spellInfo)
            * BossRoleScale(target, attacker) * CreatureAreaShare(target, attacker, spellInfo));
        bool area = IsAreaSpell(spellInfo);
        if (float most = SpellCap(target, attacker, area ? AOE_TICK_SWINGS : SPELL_TICK_SWINGS);
            most > 0.0f && float(damage) > most)
            damage = uint32(most);
    }

    // A heal between players of different levels: by their health at each level.
    void ModifyHealReceived(Unit* target, Unit* healer, uint32& heal, SpellInfo const* spellInfo) override
    {
        if (!target || !IsScaled(target->GetMap()))
            return;
        // A creature's heal: from its native level, as its damage.
        if (Creature* creature = healer ? healer->ToCreature() : nullptr; creature && IsDungeonCreature(creature))
        {
            Scale(heal, SpellScale(healer, spellInfo, true));
            return;
        }
        Player* from = PlayerOf(healer);
        Player* to = PlayerOf(target);
        if (!from || !to || from->GetLevel() == to->GetLevel())
            return;
        float own = Health(from->GetLevel(), HEALTH_PROXY_CLASS, 0);
        float there = Health(to->GetLevel(), HEALTH_PROXY_CLASS, 0);
        if (own > 0.0f)
            Scale(heal, there / own);
    }

    void OnUnitDeath(Unit* unit, Unit* killer) override
    {
        if (Creature* creature = EnemyOf(unit))
            if (killer && IsScaled(creature->GetMap()) && !FirepitRaid::IsRaid(creature->GetMap()))
                RewardKill(creature);
    }
};

// A scaled dungeon's creature's health: its level's (the core's, SelectLevel: its create health) times the dungeon's
// factors at the group's level (HealthFactorOf: the ease, HEALTH_PASS, a Firepit wave's). The health is the
// creature's own, so players see their real damage on it (it was once their damage lowered instead).
void DungeonScaling::ApplyHealth(Creature* creature)
{
    Map* map = creature ? creature->GetMap() : nullptr;
    if (!IsScaled(map) || !IsDungeonCreature(creature))
        return;
    uint8 target = TargetLevel(map);
    if (!target)
        return;
    bool full = creature->IsFullHealth();
    float pct = creature->GetHealthPct();
    float health = float(creature->GetCreateHealth()) * HealthFactorOf(creature, target);
    if (float raised = CapHealthOf(creature, target); raised > 0.0f)
        health = raised;                        // a 5-player dungeon at the cap
    if (float fixed = FirepitRaid::FixedHealth(creature); fixed > 0.0f)
        health = fixed;                         // the test raid's boss: his own, set outright
    else if (float lair = OnyxiaRaid::FixedHealth(creature); lair > 0.0f)
        health = lair;                          // Onyxia by the raid's size, her whelps and guards a share of her
    creature->SetStatFlatModifier(UNIT_MOD_HEALTH, BASE_VALUE, std::max(1.0f, health));
    creature->UpdateMaxHealth();
    if (full)
        creature->SetFullHealth();
    else
        creature->SetHealth(std::max<uint32>(1, uint32(creature->GetMaxHealth() * pct / 100.0f)));
}

// A dungeon creature's level as it spawns or respawns (the core then gives it that level's stats), then its health.
class titan_dungeon_scaling_creature : public AllCreatureScript
{
public:
    titan_dungeon_scaling_creature() : AllCreatureScript("titan_dungeon_scaling_creature") { }

    void OnCreatureSelectLevel(CreatureTemplate const* /*cinfo*/, Creature* creature) override
    {
        DungeonScaling::ApplyHealth(creature);
    }

    void OnBeforeCreatureSelectLevel(CreatureTemplate const* /*cinfo*/, Creature* creature, uint8& level) override
    {
        Map* map = creature->GetMap();
        if (!IsScaled(map) || !IsDungeonCreature(creature))
            return;
        if (uint8 target = Info(map)->target)
            level = LevelInDungeon(creature, target);
    }
};

// A player entering: the dungeon at the lowest level of those in it.
class titan_dungeon_scaling_map : public AllMapScript
{
public:
    titan_dungeon_scaling_map() : AllMapScript("titan_dungeon_scaling_map", { ALLMAPHOOK_ON_PLAYER_ENTER_ALL }) { }

    void OnPlayerEnterAll(Map* map, Player* player) override
    {
        if (!IsScaled(map) || player->IsGameMaster())
            return;
        ScaleTo(map, LowestPlayer(map));
        Resend(map);
    }
};

class titan_dungeon_scaling_player : public PlayerScript
{
public:
    titan_dungeon_scaling_player() : PlayerScript("titan_dungeon_scaling_player", {
        PLAYERHOOK_ON_GIVE_EXP,
        PLAYERHOOK_ON_LEVEL_CHANGED
    }) { }

    // A player leveling in a dungeon: the dungeon follows the lowest level (every creature out of combat).
    void OnPlayerLevelChanged(Player* player, uint8 /*oldLevel*/) override
    {
        Map* map = player->GetMap();
        if (IsScaled(map) && !player->IsGameMaster())
            ScaleTo(map, LowestPlayer(map));
    }

    // The core's experience for a kill in a scaled dungeon: none, ours instead (RewardKill).
    void OnPlayerGiveXP(Player* player, uint32& amount, Unit* victim, uint8 xpSource) override
    {
        if (!granting && xpSource == XPSOURCE_KILL && EnemyOf(victim) && IsScaled(player->GetMap()))
            amount = 0;
    }
};

using namespace Acore::ChatCommands;

// .dungeonscale (GM): what the scaling does here, for you and the creature selected: whether the map is scaled, the
// level its creatures are at and whether you count for it (a GM does not: entering in GM mode leaves the creatures at
// their own levels), the creature's own, current and seen levels, and the factors on your damage to it and its to you.
class titan_dungeon_scaling_commands : public CommandScript
{
public:
    titan_dungeon_scaling_commands() : CommandScript("titan_dungeon_scaling_commands") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable commandTable =
        {
            { "dungeonscale", HandleDungeonScale, SEC_GAMEMASTER, Console::No },
        };
        return commandTable;
    }

    static bool HandleDungeonScale(ChatHandler* handler)
    {
        Player* player = handler->GetSession()->GetPlayer();
        Map* map = player->GetMap();
        if (!IsScaled(map))
        {
            handler->PSendSysMessage("Not a scaled map (5-player dungeons only): {}.", map->GetMapName());
            return true;
        }
        handler->PSendSysMessage("{}: scaled; creatures at level {} (the lowest player's: {}); its own level {}.",
            map->GetMapName(), TargetLevel(map), LowestPlayer(map), DungeonLevel(map));
        if (player->IsGameMaster())
            handler->PSendSysMessage("You are in GM mode: you do not count. Entering in GM mode leaves the creatures "
                "at their own levels; turn it off (.gm off) and enter again to test the scaling.");
        handler->PSendSysMessage("At your level {}: creatures' health x{:.2f}, their damage x{:.2f}.",
            player->GetLevel(), HealthFactor(player->GetLevel()), DamageFactor(player->GetLevel()));
        Creature* creature = handler->getSelectedCreature();
        if (!creature)
            return true;
        // Its loot as the server holds it (a dead boss with nothing to loot: which step held it back).
        Player* recipient = creature->GetLootRecipient();
        handler->PSendSysMessage("Loot: table {}, reward {} (players' damage still owed {} of {} health{}), "
            "recipient {}; {} item(s), {} copper, lootable flag {}.", creature->GetCreatureTemplate()->lootid,
            creature->IsDamageEnoughForLootingAndReward() ? "allowed" : "NOT allowed", creature->GetPlayerDamageReq(),
            creature->GetMaxHealth(), creature->IsLootRewardDisabled() ? ", reward disabled by its script" : "",
            recipient ? recipient->GetName() : "none", creature->loot.items.size(), creature->loot.gold,
            creature->HasDynamicFlag(UNIT_DYNFLAG_LOOTABLE) ? "on" : "off");
        if (!EnemyOf(creature))
            return true;
        CreatureTemplate const* info = creature->GetCreatureTemplate();
        uint8 seen = LevelFor(creature, player->GetLevel(), TargetLevel(map));
        handler->PSendSysMessage("{}: template levels {}-{}, now {}, to you {}{}; its health x{:.2f}.",
            creature->GetName(), info->minlevel, info->maxlevel, creature->GetLevel(), seen,
            creature->IsDungeonBoss() ? " (a boss)" : "", HealthFactorOf(creature, player->GetLevel()));
        handler->PSendSysMessage("Your damage to it x{:.3f}; its melee to you x{:.3f} (its damage modifier capped "
            "x{:.2f}).", DamageScale(creature, player), DamageScale(player, creature) * ModifierCap(creature),
            ModifierCap(creature));
        return true;
    }
};

float DungeonScaling::HeroDamageScale(Unit* target, Unit* attacker)
{
    return EnemyOf(target) && PlayerOf(attacker) ? DamageScale(target, attacker) : 1.0f;
}

float DungeonScaling::Unscaled(Unit* target, Unit* attacker, float damage)
{
    float scale = HeroDamageScale(target, attacker);
    return scale > 0.0f ? damage / scale : damage;
}

class titan_dungeon_scaling_world : public WorldScript
{
public:
    titan_dungeon_scaling_world()
        : WorldScript("titan_dungeon_scaling_world", { WORLDHOOK_ON_BEFORE_WORLD_INITIALIZED }) { }

    void OnBeforeWorldInitialized() override
    {
        LoadOriginals();
    }
};

void AddSC_dungeon_scaling()
{
    new titan_dungeon_scaling_world();
    new titan_dungeon_scaling_commands();
    new titan_dungeon_scaling_unit();
    new titan_dungeon_scaling_player();
    new titan_dungeon_scaling_creature();
    new titan_dungeon_scaling_map();
}
