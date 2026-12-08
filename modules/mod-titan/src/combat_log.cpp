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

#include "combat_log.h"
#include "wildcard.h"
#include "Chat.h"
#include "ChatCommand.h"
#include "Creature.h"
#include "DBCStores.h"
#include "DatabaseEnv.h"
#include "Group.h"
#include "InstanceScript.h"
#include "Map.h"
#include "ObjectAccessor.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "Spell.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringFormat.h"
#include "Timer.h"
#include "Unit.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include <algorithm>
#include <atomic>
#include <cstdlib>
#include <deque>
#include <map>
#include <memory>
#include <mutex>
#include <set>
#include <string>
#include <tuple>
#include <unordered_map>
#include <vector>

using namespace Acore::ChatCommands;

// The Emberforge Log: /emberforge_log (the Emberforge_Log addon, prefix EFLG; or .eflog) turns recording on for a
// character, kept across logins. While it is on, the fights of the character and everyone recorded with them are
// written into a report, saved to titan_combat_logs (db-characters) and shown on the website (the accounts API,
// GET /v1/logs).
//
// - Who: a recording is per scope: an instance (everyone in it), else a group (its members), else the player alone.
//   Every logger in a scope shares its one report and owns it (titan_combat_log_owners). A logger's scope is checked
//   every second (map changes, groups): a scope no logger is in any more has its report saved.
// - What: the core passes every combat log entry the game sends (CombatLogObserver, Unit.cpp: damage, swings, ticks,
//   heals, energizes, misses); auras come from the aura hooks, casts from the spell cast hook, deaths from the death
//   hook. Nothing is kept as an event: each encounter adds them up as they come (per ability: total, hits, crits,
//   ticks, misses, absorbed, blocked, resisted, overkill or overheal, biggest; damage taken by source and ability;
//   healing by target; resources gained; every cast; buff uptime on the Heroes, their debuff uptime on enemies; one
//   second buckets of damage, healing and damage taken; each death with the 15 hits and heals before it).
// - Encounters: the Firepit marks each wave, dungeons each boss pull (CombatLog::BeginSegment / EndSegment), anything
//   else is split by combat: an encounter opens with the first hit and closes after 5 sec without one.
// - Size: an encounter is serialized (compact JSON, ids into the report's name and spell tables) as it closes; the
//   report is compressed by MySQL (COMPRESS) as it is saved. A report past 16 MB is saved and a new one started.
//   Each account keeps its newest 25 reports, none older than 60 days.
//
// Addon protocol (prefix EFLG; the Emberforge_Log window):
//   to server     ON, OFF, TOGGLE, STATE, SAVE (save the log now, go on in a new one), LIST (the account's newest
//                 logs), MODE,<0 everywhere|1 instances|2 the Firepit>, NAME,<name> (the log being recorded, or the
//                 next one; empty: the usual title), RENAME,<log id>,<name> (a saved log)
//   from server   S,<on>,<mode>; R,<recording>,<fights>,<seconds>,<Heroes>,<KB>,<fight open>,<named>,<title>;
//                 L,<id>,<started>,<seconds>,<fights>,<kind>,<title> for each listed log, then LE
namespace
{
    constexpr char const* PREFIX = "EFLG";
    constexpr char const* SETTING_SOURCE = "mod-titan-combat-log";
    constexpr uint32 SETTING_ON = 0;
    constexpr uint32 SETTING_MODE = 1;
    // Where a logger records: everywhere, only in instances (dungeons, raids, the Firepit), only in the Firepit.
    enum RecordMode : uint8 { MODE_EVERYWHERE, MODE_INSTANCES, MODE_FIREPIT, MODE_COUNT };
    constexpr std::size_t MAX_NAME = 48;                // bytes in a log's name
    constexpr uint32 LIST_LOGS = 8;                     // logs the window lists
    constexpr uint32 IDLE_MS = 5000;                    // an encounter split by combat closes this long after a hit
    constexpr uint32 RECONCILE_MS = 1000;
    constexpr std::size_t MAX_REPORT_BYTES = 16 * 1024 * 1024;
    constexpr std::size_t RECENT = 15;                  // the events kept for a death recap
    constexpr std::size_t MAX_SPANS = 400;              // aura intervals kept per aura per encounter
    constexpr std::size_t MAX_CASTS = 20000;            // casts kept per Hero per encounter
    constexpr uint32 MAX_SECONDS = 4 * 3600;            // the longest encounter graphed
    constexpr uint32 KEEP_PER_ACCOUNT = 25;
    constexpr uint32 KEEP_DAYS = 60;
    constexpr uint32 MAP_FIREPIT = 760, MAP_DEPTHS = 761;     // the Firepit and its Depths (firepit.cpp)

    enum ReportKind : uint8 { REPORT_WORLD, REPORT_DUNGEON, REPORT_FIREPIT, REPORT_RAID };

    // An ability: its spell id (0 a melee swing) twice, plus 1 when a pet, totem or guardian of the Hero used it.
    uint32 Key(uint32 spellId, bool pet) { return (spellId << 1) | (pet ? 1 : 0); }

    struct Hit
    {
        uint64 total = 0;           // damage: dealt and absorbed, overkill left out; healing: effective
        uint32 hits = 0, crits = 0, ticks = 0, misses = 0, max = 0;
        uint64 absorbed = 0, blocked = 0, resisted = 0, over = 0;
    };

    struct AuraTrack
    {
        uint32 ms = 0, apps = 0;
        std::vector<std::pair<uint32, uint32>> spans;   // tenths of a second from the encounter's start
    };

    struct Seconds
    {
        std::vector<uint32> v;
        void Add(uint32 second, uint32 amount)
        {
            if (second >= MAX_SECONDS)
                return;
            if (second >= v.size())
                v.resize(second + 1, 0);
            v[second] += amount;
        }
    };

    struct ActorSeg
    {
        std::map<uint32, Hit> damage, healing;
        std::map<uint64, Hit> taken;                    // source name << 32 | ability
        std::map<uint32, uint64> damageTo;              // enemy name -> amount
        std::map<uint32, uint64> healTo;                // actor -> amount
        std::map<uint64, uint64> gains;                 // power << 32 | ability -> amount
        std::vector<std::pair<uint32, uint32>> casts;   // tenths of a second, ability
        std::map<uint32, AuraTrack> buffs, debuffs;     // spell id
        Seconds dps, hps, dtps;
    };

    struct Recent
    {
        uint32 at = 0;          // ms in the report
        uint8 kind = 0;         // 0 damage taken, 1 healed
        uint32 ability = 0, amount = 0, source = 0;
        uint8 health = 0;       // percent before it
    };

    struct Death
    {
        uint32 at = 0, actor = 0, killer = 0;
        std::vector<Recent> recent;
    };

    struct Segment
    {
        std::string name, note;
        CombatLog::SegmentKind kind = CombatLog::SEGMENT_COMBAT;
        bool marked = false;                            // opened by BeginSegment: not closed by idling
        uint32 start = 0, end = 0;                      // ms in the report
        std::map<uint32, ActorSeg> actors;
        std::map<uint32, uint32> enemyHealth;           // name -> the most health seen on an enemy the Heroes hit
        std::vector<Death> deaths;
        bool any = false;
    };

    struct ActorInfo
    {
        ObjectGuid guid;
        std::string name;
        uint8 role = 0, level = 0, race = 0, gender = 0;
    };

    struct LiveAura
    {
        uint32 start = 0;
        uint32 actor = 0;
        bool debuff = false;
    };

    struct Recording
    {
        uint64 key = 0;
        uint32 mapId = 0;
        ReportKind kind = REPORT_WORLD;
        std::string zone;
        std::string name;                               // a name a logger gave it; else Title() makes one
        time_t started = 0;                             // unix time at startMs
        uint32 startMs = 0, lastEvent = 0;
        std::set<ObjectGuid> loggers;
        std::set<std::pair<uint32, ObjectGuid::LowType>> owners;
        std::vector<ActorInfo> actors;
        std::unordered_map<ObjectGuid, uint32> actorIndex;
        std::vector<std::string> names;
        std::unordered_map<std::string, uint32> nameIndex;
        std::set<uint32> spells;
        std::unique_ptr<Segment> open;
        std::vector<std::string> done;
        std::size_t bytes = 0;
        uint32 firstStart = 0, lastEnd = 0;
        uint32 waveLow = 0, waveHigh = 0;
        std::map<std::tuple<ObjectGuid, uint32, ObjectGuid>, LiveAura> live;
        std::map<std::pair<uint32, uint32>, std::pair<uint32, uint32>> debuffUnion;   // actor, spell -> count, start
        std::unordered_map<uint32, std::deque<Recent>> recent;

        uint32 Now() const { return getMSTimeDiff(startMs, getMSTime()); }

        uint32 Name(std::string const& name)
        {
            auto [it, added] = nameIndex.try_emplace(name, uint32(names.size()));
            if (added)
                names.push_back(name);
            return it->second;
        }
    };

    std::mutex lock;
    std::atomic<uint32> recordingCount{ 0 };
    std::unordered_map<uint64, std::unique_ptr<Recording>> recordings;
    std::unordered_map<ObjectGuid, uint8> loggersOn;    // online characters with logging on -> RecordMode
    std::unordered_map<ObjectGuid, std::string> pendingNames;   // a name given before the logger's report began
    std::unordered_map<ObjectGuid, uint64> attached;    // logger -> scope

    // ---------- Who and where ----------

    // The player behind a unit: itself, or the owner of its pet, totem or guardian; nobody for anything else.
    Player* Owner(Unit* unit)
    {
        if (!unit)
            return nullptr;
        if (Player* player = unit->ToPlayer())
            return player;
        if (unit->IsControlledByPlayer())
            return unit->GetCharmerOrOwnerPlayerOrPlayerItself();
        return nullptr;
    }

    uint64 ScopeOf(Player* player)
    {
        Map* map = player->GetMap();
        if (map && map->Instanceable())
            return (uint64(1) << 62) | (uint64(map->GetId()) << 32) | map->GetInstanceId();
        if (Group* group = player->GetGroup())
            return (uint64(2) << 62) | group->GetGUID().GetCounter();
        return (uint64(3) << 62) | player->GetGUID().GetCounter();
    }

    uint64 ScopeOf(Map* map)
    {
        return (uint64(1) << 62) | (uint64(map->GetId()) << 32) | map->GetInstanceId();
    }

    Recording* RecordingOf(Player* player)
    {
        auto it = recordings.find(ScopeOf(player));
        return it == recordings.end() ? nullptr : it->second.get();
    }

    std::string UnitName(Unit* unit)
    {
        return unit ? unit->GetName() : std::string("Unknown");
    }

    bool TracksAura(Aura const* aura)
    {
        return aura && !aura->IsPassive() && !aura->GetSpellInfo()->HasAttribute(SPELL_ATTR1_NO_AURA_ICON);
    }

    // ---------- Encounters ----------

    void AddSpan(AuraTrack& track, uint32 from, uint32 to, uint32 segStart)
    {
        if (to <= from)
            return;
        track.ms += to - from;
        if (track.spans.size() < MAX_SPANS)
            track.spans.emplace_back((from - segStart) / 100, (to - segStart) / 100);
    }

    uint32 ActorOf(Recording& rec, Player* player);

    Segment& Open(Recording& rec, uint32 now)
    {
        if (!rec.open)
        {
            rec.open = std::make_unique<Segment>();
            rec.open->start = now;
            // Auras already up when it opens count from its start (their own start is kept for the next one).
        }
        return *rec.open;
    }

    void AppendJsonString(std::string& out, std::string const& text)
    {
        out += '"';
        for (unsigned char c : text)
        {
            switch (c)
            {
                case '"': out += "\\\""; break;
                case '\\': out += "\\\\"; break;
                case '\n': out += "\\n"; break;
                case '\r': out += "\\r"; break;
                case '\t': out += "\\t"; break;
                default:
                    if (c < 0x20)
                        out += Acore::StringFormat("\\u{:04x}", uint32(c));
                    else
                        out += char(c);
            }
        }
        out += '"';
    }

    template <typename T>
    void AppendNumbers(std::string& out, std::initializer_list<T> values)
    {
        out += '[';
        bool first = true;
        for (T value : values)
        {
            if (!first)
                out += ',';
            first = false;
            out += std::to_string(value);
        }
        out += ']';
    }

    void AppendSeconds(std::string& out, Seconds const& seconds)
    {
        out += '[';
        for (std::size_t i = 0; i < seconds.v.size(); ++i)
        {
            if (i)
                out += ',';
            out += std::to_string(seconds.v[i]);
        }
        out += ']';
    }

    void AppendAuras(std::string& out, std::map<uint32, AuraTrack> const& auras)
    {
        out += '[';
        bool first = true;
        for (auto const& [spell, track] : auras)
        {
            if (!first)
                out += ',';
            first = false;
            out += '[' + std::to_string(spell) + ',' + std::to_string(track.ms) + ','
                + std::to_string(track.apps) + ",[";
            for (std::size_t i = 0; i < track.spans.size(); ++i)
            {
                if (i)
                    out += ',';
                out += '[' + std::to_string(track.spans[i].first) + ',' + std::to_string(track.spans[i].second) + ']';
            }
            out += "]]";
        }
        out += ']';
    }

    // The encounter as JSON (the website's lib/logs.ts reads it):
    // {"n":name,"k":kind,"o":note,"s":start ms,"d":duration ms,"r":result,"top":toughest enemy name,
    //  "a":{actor:{"dd":[[ability,total,hits,crits,ticks,misses,absorbed,blocked,resisted,overkill,max]],
    //              "hd":[[ability,effective,hits,crits,ticks,overheal,absorbed,max]],
    //              "dt":[[source,ability,total,hits,crits,misses,absorbed,blocked,max]],
    //              "to":[[enemy,amount]],"ht":[[actor,amount]],"pg":[[power,ability,amount]],
    //              "c":[[tenths,ability]],"b":[[spell,ms,applications,[[from,to]]]],"db":(the same),
    //              "ts":[damage a second],"th":[healing],"tt":[taken]}},
    //  "x":[[at ms,actor,killer,[[at ms,kind,ability,amount,source,health %]]]]}
    std::string Serialize(Segment const& seg, CombatLog::SegmentResult result)
    {
        std::string out;
        out.reserve(8192);
        out += "{\"n\":";
        AppendJsonString(out, seg.name);
        out += ",\"k\":" + std::to_string(uint32(seg.kind));
        out += ",\"o\":";
        AppendJsonString(out, seg.note);
        out += ",\"s\":" + std::to_string(seg.start) + ",\"d\":" + std::to_string(seg.end - seg.start);
        out += ",\"r\":" + std::to_string(uint32(result));

        int64 top = -1;
        uint32 topHealth = 0;
        for (auto const& [name, health] : seg.enemyHealth)
            if (health > topHealth)
            {
                topHealth = health;
                top = name;
            }
        out += ",\"top\":" + std::to_string(top);

        out += ",\"a\":{";
        bool firstActor = true;
        for (auto const& [actor, a] : seg.actors)
        {
            if (!firstActor)
                out += ',';
            firstActor = false;
            out += '"' + std::to_string(actor) + "\":{\"dd\":[";
            bool first = true;
            for (auto const& [key, h] : a.damage)
            {
                out += first ? "" : ",";
                first = false;
                AppendNumbers<uint64>(out, { key, h.total, h.hits, h.crits, h.ticks, h.misses, h.absorbed, h.blocked,
                    h.resisted, h.over, h.max });
            }
            out += "],\"hd\":[";
            first = true;
            for (auto const& [key, h] : a.healing)
            {
                out += first ? "" : ",";
                first = false;
                AppendNumbers<uint64>(out, { key, h.total, h.hits, h.crits, h.ticks, h.over, h.absorbed, h.max });
            }
            out += "],\"dt\":[";
            first = true;
            for (auto const& [key, h] : a.taken)
            {
                out += first ? "" : ",";
                first = false;
                AppendNumbers<uint64>(out, { key >> 32, key & 0xFFFFFFFF, h.total, h.hits, h.crits, h.misses,
                    h.absorbed, h.blocked, h.max });
            }
            out += "],\"to\":[";
            first = true;
            for (auto const& [name, amount] : a.damageTo)
            {
                out += first ? "" : ",";
                first = false;
                AppendNumbers<uint64>(out, { name, amount });
            }
            out += "],\"ht\":[";
            first = true;
            for (auto const& [target, amount] : a.healTo)
            {
                out += first ? "" : ",";
                first = false;
                AppendNumbers<uint64>(out, { target, amount });
            }
            out += "],\"pg\":[";
            first = true;
            for (auto const& [key, amount] : a.gains)
            {
                out += first ? "" : ",";
                first = false;
                AppendNumbers<uint64>(out, { key >> 32, key & 0xFFFFFFFF, amount });
            }
            out += "],\"c\":[";
            for (std::size_t i = 0; i < a.casts.size(); ++i)
            {
                out += i ? "," : "";
                AppendNumbers<uint32>(out, { a.casts[i].first, a.casts[i].second });
            }
            out += "],\"b\":";
            AppendAuras(out, a.buffs);
            out += ",\"db\":";
            AppendAuras(out, a.debuffs);
            out += ",\"ts\":";
            AppendSeconds(out, a.dps);
            out += ",\"th\":";
            AppendSeconds(out, a.hps);
            out += ",\"tt\":";
            AppendSeconds(out, a.dtps);
            out += '}';
        }
        out += "},\"x\":[";
        for (std::size_t i = 0; i < seg.deaths.size(); ++i)
        {
            Death const& death = seg.deaths[i];
            out += i ? "," : "";
            out += '[' + std::to_string(death.at) + ',' + std::to_string(death.actor) + ','
                + std::to_string(death.killer) + ",[";
            for (std::size_t j = 0; j < death.recent.size(); ++j)
            {
                Recent const& r = death.recent[j];
                out += j ? "," : "";
                AppendNumbers<uint32>(out, { r.at, r.kind, r.ability, r.amount, r.source, r.health });
            }
            out += "]]";
        }
        out += "]}";
        return out;
    }

    void SaveReport(Recording& rec);

    void Close(Recording& rec, uint32 end, CombatLog::SegmentResult result)
    {
        if (!rec.open)
            return;
        Segment& seg = *rec.open;
        seg.end = std::max(end, seg.start);
        // Auras still up are counted to its end; their own start stays for the next encounter.
        for (auto const& [key, aura] : rec.live)
            if (!aura.debuff)
            {
                uint32 spell = std::get<1>(key);
                AddSpan(seg.actors[aura.actor].buffs[spell], std::max(aura.start, seg.start), seg.end, seg.start);
            }
        for (auto const& [key, value] : rec.debuffUnion)
            if (value.first)
                AddSpan(seg.actors[key.first].debuffs[key.second], std::max(value.second, seg.start), seg.end,
                    seg.start);

        if (seg.any)
        {
            std::string json = Serialize(seg, result);
            rec.bytes += json.size();
            rec.done.push_back(std::move(json));
            if (rec.done.size() == 1)
                rec.firstStart = seg.start;
            rec.lastEnd = seg.end;
        }
        rec.open.reset();
        if (rec.bytes > MAX_REPORT_BYTES)
            SaveReport(rec);
    }

    // ---------- Actors ----------

    uint32 ActorOf(Recording& rec, Player* player)
    {
        auto it = rec.actorIndex.find(player->GetGUID());
        if (it != rec.actorIndex.end())
            return it->second;
        uint32 index = uint32(rec.actors.size());
        ActorInfo info;
        info.guid = player->GetGUID();
        info.name = player->GetName();
        info.role = uint8(Wildcard::GetRole(player));
        info.level = player->GetLevel();
        info.race = player->getRace();
        info.gender = player->getGender();
        rec.actors.push_back(info);
        rec.actorIndex[player->GetGUID()] = index;
        // The auras they already wear count from now.
        uint32 now = rec.Now();
        for (auto const& [spellId, app] : player->GetAppliedAuras())
        {
            Aura const* aura = app->GetBase();
            if (!TracksAura(aura))
                continue;
            auto key = std::make_tuple(player->GetGUID(), spellId, aura->GetCasterGUID());
            if (rec.live.try_emplace(key, LiveAura{ now, index, false }).second)
                rec.spells.insert(spellId);
        }
        return index;
    }

    void Remember(Recording& rec, uint32 actor, Recent const& recent)
    {
        std::deque<Recent>& list = rec.recent[actor];
        list.push_back(recent);
        if (list.size() > RECENT)
            list.pop_front();
    }

    // ---------- The combat log ----------

    bool IsMiss(CombatLogObserver::Event const& event)
    {
        if (event.Type == CombatLogObserver::Kind::Miss)
            return true;
        if (event.Type != CombatLogObserver::Kind::Melee || event.Amount || event.Absorbed)
            return false;
        return (event.HitInfo & HITINFO_MISS) || event.TargetState == VICTIMSTATE_DODGE
            || event.TargetState == VICTIMSTATE_PARRY || event.TargetState == VICTIMSTATE_EVADES
            || event.TargetState == VICTIMSTATE_IS_IMMUNE;
    }

    void OnCombatLog(CombatLogObserver::Event const& event)
    {
        if (!recordingCount.load(std::memory_order_relaxed))
            return;
        using Kind = CombatLogObserver::Kind;
        Player* source = Owner(event.Source);
        Player* target = Owner(event.Target);
        if (!source && !target)
            return;

        std::lock_guard<std::mutex> guard(lock);
        Recording* rec = source ? RecordingOf(source) : nullptr;
        if (!rec && target)
            rec = RecordingOf(target);
        if (!rec)
            return;
        bool sourceIn = source && ScopeOf(source) == rec->key;
        bool targetIn = target && ScopeOf(target) == rec->key;
        bool heal = event.Type == Kind::Heal || event.Type == Kind::PeriodicHeal;
        bool damage = event.Type == Kind::SpellDamage || event.Type == Kind::Melee
            || event.Type == Kind::PeriodicDamage || event.Type == Kind::Miss;
        // Energizes and heals alone do not start an encounter (a buff out of combat, regeneration).
        if (!rec->open && !damage)
            return;

        uint32 now = rec->Now();
        rec->lastEvent = getMSTime();
        Segment& seg = Open(*rec, now);
        uint32 second = (now - seg.start) / 1000;
        bool pet = event.Source && source && event.Source != source;
        uint32 ability = Key(event.SpellId, pet);
        rec->spells.insert(event.SpellId);

        if (damage)
        {
            bool miss = IsMiss(event);
            uint32 dealt = event.Amount > event.Over ? event.Amount - event.Over : 0;
            uint32 effective = dealt + event.Absorbed;
            if (sourceIn && !targetIn)
            {
                uint32 actor = ActorOf(*rec, source);
                ActorSeg& a = seg.actors[actor];
                Hit& h = a.damage[ability];
                seg.any = true;
                if (miss)
                    ++h.misses;
                else
                {
                    h.total += effective;
                    ++(event.Type == Kind::PeriodicDamage ? h.ticks : h.hits);
                    h.crits += event.Critical ? 1 : 0;
                    h.absorbed += event.Absorbed;
                    h.blocked += event.Blocked;
                    h.resisted += event.Resisted;
                    h.over += event.Over;
                    h.max = std::max(h.max, effective);
                    a.dps.Add(second, effective);
                    if (event.Target)
                    {
                        uint32 name = rec->Name(UnitName(event.Target));
                        a.damageTo[name] += effective;
                        uint32& health = seg.enemyHealth[name];
                        health = std::max(health, event.Target->GetMaxHealth());
                    }
                }
            }
            // Damage taken: the Heroes themselves (their pets' is not theirs).
            if (targetIn && event.Target && event.Target->ToPlayer() && !sourceIn)
            {
                uint32 actor = ActorOf(*rec, target);
                ActorSeg& t = seg.actors[actor];
                uint32 sourceName = rec->Name(UnitName(event.Source));
                Hit& h = t.taken[(uint64(sourceName) << 32) | Key(event.SpellId, false)];
                seg.any = true;
                if (miss)
                    ++h.misses;
                else
                {
                    uint32 taken = event.Amount + event.Absorbed;
                    h.total += taken;
                    ++h.hits;
                    h.crits += event.Critical ? 1 : 0;
                    h.absorbed += event.Absorbed;
                    h.blocked += event.Blocked;
                    h.max = std::max(h.max, taken);
                    t.dtps.Add(second, taken);
                    Recent recent;
                    recent.at = now;
                    recent.kind = 0;
                    recent.ability = Key(event.SpellId, false);
                    recent.amount = taken;
                    recent.source = sourceName;
                    recent.health = uint8(event.Target->GetHealthPct());
                    Remember(*rec, actor, recent);
                }
            }
        }
        else if (heal && sourceIn)
        {
            uint32 actor = ActorOf(*rec, source);
            ActorSeg& a = seg.actors[actor];
            Hit& h = a.healing[ability];
            uint32 effective = event.Amount > event.Over ? event.Amount - event.Over : 0;
            seg.any = true;
            h.total += effective;
            ++(event.Type == Kind::PeriodicHeal ? h.ticks : h.hits);
            h.crits += event.Critical ? 1 : 0;
            h.over += event.Over;
            h.absorbed += event.Absorbed;
            h.max = std::max(h.max, effective);
            a.hps.Add(second, effective);
            if (targetIn && event.Target && event.Target->ToPlayer())
            {
                uint32 healed = ActorOf(*rec, target);
                a.healTo[healed] += effective;
                if (effective)
                {
                    Recent recent;
                    recent.at = now;
                    recent.kind = 1;
                    recent.ability = ability;
                    recent.amount = effective;
                    recent.source = rec->Name(UnitName(event.Source));
                    recent.health = uint8(event.Target->GetHealthPct());
                    Remember(*rec, healed, recent);
                }
            }
        }
        else if (event.Type == Kind::Energize && sourceIn && event.Amount)
        {
            ActorSeg& a = seg.actors[ActorOf(*rec, source)];
            a.gains[(uint64(event.Power) << 32) | ability] += event.Amount;
        }
    }

    // ---------- Reports ----------

    std::string Title(Recording const& rec)
    {
        if (!rec.name.empty())
            return rec.name;
        if (rec.kind == REPORT_FIREPIT && rec.waveHigh)
            return rec.waveLow == rec.waveHigh ? Acore::StringFormat("The Firepit: wave {}", rec.waveHigh)
                : Acore::StringFormat("The Firepit: waves {}-{}", rec.waveLow, rec.waveHigh);
        return rec.zone;
    }

    void SaveReport(Recording& rec)
    {
        if (rec.open)
            Close(rec, rec.Now(), CombatLog::RESULT_NONE);
        if (rec.done.empty() || rec.owners.empty())
        {
            rec.done.clear();
            rec.bytes = 0;
            return;
        }

        std::string json;
        json.reserve(rec.bytes + 4096 + rec.spells.size() * 48);
        json += "{\"v\":1,\"kind\":" + std::to_string(uint32(rec.kind)) + ",\"map\":" + std::to_string(rec.mapId);
        json += ",\"zone\":";
        AppendJsonString(json, rec.zone);
        json += ",\"title\":";
        AppendJsonString(json, Title(rec));
        json += ",\"start\":" + std::to_string(uint64(rec.started)) + ",\"actors\":[";
        for (std::size_t i = 0; i < rec.actors.size(); ++i)
        {
            ActorInfo const& actor = rec.actors[i];
            json += i ? "," : "";
            json += "{\"n\":";
            AppendJsonString(json, actor.name);
            json += Acore::StringFormat(",\"r\":{},\"l\":{},\"race\":{},\"g\":{}}}", actor.role, actor.level,
                actor.race, actor.gender);
        }
        json += "],\"names\":[";
        for (std::size_t i = 0; i < rec.names.size(); ++i)
        {
            json += i ? "," : "";
            AppendJsonString(json, rec.names[i]);
        }
        // Spells: id -> [name, icon (SpellIcon.dbc id), school mask, cooldown ms].
        json += "],\"spells\":{";
        bool first = true;
        for (uint32 id : rec.spells)
        {
            std::string name = "Melee";
            uint32 icon = 0, school = 1, cooldown = 0;
            if (id)
            {
                SpellInfo const* info = sSpellMgr->GetSpellInfo(id);
                if (!info)
                    continue;
                name = info->SpellName[LOCALE_enUS] ? info->SpellName[LOCALE_enUS] : "Unknown";
                icon = info->SpellIconID;
                school = info->SchoolMask;
                cooldown = std::max(info->RecoveryTime, info->CategoryRecoveryTime);
            }
            json += first ? "" : ",";
            first = false;
            json += '"' + std::to_string(id) + "\":[";
            AppendJsonString(json, name);
            json += Acore::StringFormat(",{},{},{}]", icon, school, cooldown);
        }
        json += "},\"segments\":[";
        for (std::size_t i = 0; i < rec.done.size(); ++i)
        {
            json += i ? "," : "";
            json += rec.done[i];
        }
        json += "]}";

        std::string actorNames;
        for (ActorInfo const& actor : rec.actors)
            actorNames += (actorNames.empty() ? "" : ", ") + actor.name;
        if (actorNames.size() > 250)
            actorNames = actorNames.substr(0, 247) + "...";
        std::string title = Title(rec);
        uint32 duration = (rec.lastEnd - rec.firstStart) / 1000;
        time_t started = rec.started + rec.firstStart / 1000;
        std::size_t raw = json.size();
        CharacterDatabase.EscapeString(json);
        CharacterDatabase.EscapeString(title);
        CharacterDatabase.EscapeString(actorNames);

        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        trans->Append(Acore::StringFormat("INSERT INTO `titan_combat_logs` (`map_id`, `kind`, `title`, `started`, "
            "`duration`, `segments`, `actors`, `bytes`, `data`) VALUES ({}, {}, '{}', {}, {}, {}, '{}', {}, ",
            rec.mapId, uint32(rec.kind), title, uint64(started), duration, uint32(rec.done.size()), actorNames,
            uint64(raw)) + "COMPRESS('" + json + "'))");
        std::string owners;
        for (auto const& [account, guid] : rec.owners)
            owners += (owners.empty() ? "" : ", ") + Acore::StringFormat("(LAST_INSERT_ID(), {}, {})", account, guid);
        trans->Append("INSERT INTO `titan_combat_log_owners` (`log_id`, `account_id`, `guid`) VALUES " + owners);
        // Each account keeps its newest reports; a report nobody owns any more goes.
        std::set<uint32> accounts;
        for (auto const& owner : rec.owners)
            accounts.insert(owner.first);
        for (uint32 account : accounts)
            trans->Append(Acore::StringFormat("DELETE o FROM `titan_combat_log_owners` o JOIN (SELECT `log_id` FROM "
                "`titan_combat_log_owners` WHERE `account_id` = {} ORDER BY `log_id` DESC LIMIT 100000 OFFSET {}) old "
                "ON old.`log_id` = o.`log_id` WHERE o.`account_id` = {}", account, KEEP_PER_ACCOUNT, account));
        trans->Append("DELETE l FROM `titan_combat_logs` l LEFT JOIN `titan_combat_log_owners` o "
            "ON o.`log_id` = l.`id` WHERE o.`log_id` IS NULL");
        CharacterDatabase.CommitTransaction(trans);

        // Whoever still logs here goes on in a fresh report.
        rec.done.clear();
        rec.bytes = 0;
        rec.firstStart = rec.lastEnd = 0;
        rec.waveLow = rec.waveHigh = 0;
        rec.actors.clear();
        rec.actorIndex.clear();
        rec.names.clear();
        rec.nameIndex.clear();
        rec.spells.clear();
        rec.live.clear();
        rec.debuffUnion.clear();
        rec.recent.clear();
        rec.owners.clear();
        rec.name.clear();
        rec.startMs = getMSTime();
        rec.started = time(nullptr);
        for (ObjectGuid const& guid : rec.loggers)
            if (Player* player = ObjectAccessor::FindConnectedPlayer(guid))
                rec.owners.emplace(player->GetSession()->GetAccountId(), guid.GetCounter());
    }

    void Detach(ObjectGuid guid)
    {
        auto it = attached.find(guid);
        if (it == attached.end())
            return;
        auto rec = recordings.find(it->second);
        attached.erase(it);
        if (rec == recordings.end())
            return;
        rec->second->loggers.erase(guid);
        if (rec->second->loggers.empty())
        {
            SaveReport(*rec->second);
            recordings.erase(rec);
            recordingCount.store(uint32(recordings.size()));
        }
    }

    void Attach(Player* player, uint64 key)
    {
        std::unique_ptr<Recording>& slot = recordings[key];
        if (!slot)
        {
            slot = std::make_unique<Recording>();
            Recording& rec = *slot;
            rec.key = key;
            Map* map = player->GetMap();
            rec.mapId = map->GetId();
            rec.kind = map->GetId() == MAP_FIREPIT || map->GetId() == MAP_DEPTHS ? REPORT_FIREPIT
                : map->IsRaid() ? REPORT_RAID
                : map->IsDungeon() ? REPORT_DUNGEON : REPORT_WORLD;
            if (rec.kind == REPORT_FIREPIT)
                rec.zone = "The Firepit";
            else if (rec.kind != REPORT_WORLD)
                rec.zone = map->GetMapName();
            else if (AreaTableEntry const* area = sAreaTableStore.LookupEntry(player->GetZoneId()))
                rec.zone = area->area_name[LOCALE_enUS] ? area->area_name[LOCALE_enUS] : map->GetMapName();
            else
                rec.zone = map->GetMapName();
            rec.startMs = getMSTime();
            rec.started = time(nullptr);
            recordingCount.store(uint32(recordings.size()));
        }
        slot->loggers.insert(player->GetGUID());
        slot->owners.emplace(player->GetSession()->GetAccountId(), player->GetGUID().GetCounter());
        attached[player->GetGUID()] = key;
        // A name given while not recording names the report the logger joins (unless it has one).
        auto pending = pendingNames.find(player->GetGUID());
        if (pending != pendingNames.end())
        {
            if (slot->name.empty())
                slot->name = pending->second;
            pendingNames.erase(pending);
        }
    }

    bool Records(Map* map, uint8 mode)
    {
        if (mode == MODE_FIREPIT)
            return map->GetId() == MAP_FIREPIT || map->GetId() == MAP_DEPTHS;
        if (mode == MODE_INSTANCES)
            return map->Instanceable();
        return true;
    }

    // Every logger in the scope they are in now; a scope left by its last logger is saved.
    void Reconcile()
    {
        for (auto const& [guid, mode] : loggersOn)
        {
            Player* player = ObjectAccessor::FindPlayer(guid);
            if (!player || !player->IsInWorld() || player->IsBeingTeleported() || !player->GetMap())
                continue;
            // Somewhere this logger does not record: their report (if any) is left, and saved if they were its last.
            if (!Records(player->GetMap(), mode))
            {
                Detach(guid);
                continue;
            }
            uint64 key = ScopeOf(player);
            auto it = attached.find(guid);
            if (it != attached.end() && it->second == key)
                continue;
            Detach(guid);
            Attach(player, key);
        }
        // Encounters split by combat close once the fighting stops.
        uint32 now = getMSTime();
        for (auto& [key, rec] : recordings)
            if (rec->open && !rec->open->marked && getMSTimeDiff(rec->lastEvent, now) >= IDLE_MS)
                Close(*rec, rec->Now() - std::min(rec->Now(), getMSTimeDiff(rec->lastEvent, now)),
                    CombatLog::RESULT_NONE);
    }

    // ---------- On and off ----------

    void SendAddon(Player* player, std::string const& payload)
    {
        WorldPacket data;
        std::string const message = std::string(PREFIX) + '\t' + payload;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, message);
        player->SendDirectMessage(&data);
    }

    bool IsOn(Player* player)
    {
        return player->GetPlayerSetting(SETTING_SOURCE, SETTING_ON).value != 0;
    }

    uint8 ModeOf(Player* player)
    {
        uint32 mode = player->GetPlayerSetting(SETTING_SOURCE, SETTING_MODE).value;
        return mode < MODE_COUNT ? uint8(mode) : MODE_EVERYWHERE;
    }

    // A name as a player typed it, made safe for chat, the addon protocol and the website: printable, no |, at most
    // MAX_NAME bytes (not cutting a UTF-8 character), trimmed.
    std::string CleanName(std::string_view text)
    {
        std::string name;
        for (unsigned char c : text)
            if (c >= 0x20 && c != '|' && c != 0x7F)
                name += char(c);
        if (name.size() > MAX_NAME)
        {
            std::size_t cut = MAX_NAME;
            while (cut > 0 && (static_cast<unsigned char>(name[cut]) & 0xC0) == 0x80)
                --cut;
            name.resize(cut);
        }
        std::size_t first = name.find_first_not_of(' ');
        if (first == std::string::npos)
            return "";
        return name.substr(first, name.find_last_not_of(' ') - first + 1);
    }

    // The window's state: S,<on>,<mode>, then the logger's report:
    // R,<recording 0|1>,<fights>,<seconds>,<Heroes>,<KB>,<fight open 0|1>,<named 0|1>,<title>
    // (when not recording, its title is the name waiting for the next report).
    void SendState(Player* player)
    {
        std::string report;
        {
            std::lock_guard<std::mutex> guard(lock);
            auto it = attached.find(player->GetGUID());
            auto rec = it == attached.end() ? recordings.end() : recordings.find(it->second);
            if (rec != recordings.end())
            {
                Recording const& r = *rec->second;
                bool open = r.open && r.open->any;
                report = Acore::StringFormat("R,1,{},{},{},{},{},{},{}", r.done.size() + (open ? 1 : 0),
                    r.Now() / 1000, r.actors.size(), r.bytes / 1024, open ? 1 : 0, r.name.empty() ? 0 : 1, Title(r));
            }
            else
            {
                auto pending = pendingNames.find(player->GetGUID());
                std::string name = pending == pendingNames.end() ? "" : pending->second;
                report = Acore::StringFormat("R,0,0,0,0,0,0,{},{}", name.empty() ? 0 : 1, name);
            }
        }
        SendAddon(player, Acore::StringFormat("S,{},{}", IsOn(player) ? 1 : 0, ModeOf(player)));
        SendAddon(player, report);
    }

    void SetOn(Player* player, bool on, bool tell)
    {
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_ON, on ? 1 : 0);
        {
            std::lock_guard<std::mutex> guard(lock);
            if (on)
                loggersOn[player->GetGUID()] = ModeOf(player);
            else
            {
                loggersOn.erase(player->GetGUID());
                Detach(player->GetGUID());
            }
        }
        SendState(player);
        if (tell)
            ChatHandler(player->GetSession()).SendSysMessage(on
                ? "|cffff8000Emberforge Log|r is |cff00ff00on|r: your fights, and your group's, are recorded. See them "
                  "on the website under Account, Combat Logs. /eflog stops it; /emberforge_log opens its window."
                : "|cffff8000Emberforge Log|r is |cffff0000off|r. The log so far is saved: see it on the website "
                  "under Account, Combat Logs.");
    }

    void SetMode(Player* player, uint8 mode)
    {
        if (mode >= MODE_COUNT)
            return;
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_MODE, mode);
        {
            std::lock_guard<std::mutex> guard(lock);
            auto it = loggersOn.find(player->GetGUID());
            if (it != loggersOn.end())
                it->second = mode;
        }
        SendState(player);
    }

    // Names the log being recorded, or (not recording) the next one; an empty name gives back the usual title.
    void SetName(Player* player, std::string_view text)
    {
        std::string name = CleanName(text);
        {
            std::lock_guard<std::mutex> guard(lock);
            auto it = attached.find(player->GetGUID());
            auto rec = it == attached.end() ? recordings.end() : recordings.find(it->second);
            if (rec != recordings.end())
                rec->second->name = name;
            else if (name.empty())
                pendingNames.erase(player->GetGUID());
            else
                pendingNames[player->GetGUID()] = name;
        }
        SendState(player);
    }

    // Saves the log being recorded now; recording goes on into a new one.
    void SaveNow(Player* player)
    {
        bool saved = false;
        {
            std::lock_guard<std::mutex> guard(lock);
            auto it = attached.find(player->GetGUID());
            auto rec = it == attached.end() ? recordings.end() : recordings.find(it->second);
            if (rec != recordings.end())
            {
                Recording& r = *rec->second;
                saved = !r.done.empty() || (r.open && r.open->any);
                SaveReport(r);
            }
        }
        ChatHandler(player->GetSession()).SendSysMessage(saved
            ? "|cffff8000Emberforge Log|r: log saved. Recording goes on in a new one."
            : "|cffff8000Emberforge Log|r: nothing to save yet: no fights recorded since the last log.");
        SendState(player);
    }

    // The account's newest logs: L,<id>,<started>,<seconds>,<fights>,<kind>,<title> each, then LE.
    void SendList(Player* player)
    {
        uint32 account = player->GetSession()->GetAccountId();
        QueryResult result = CharacterDatabase.Query(Acore::StringFormat("SELECT l.`id`, l.`started`, l.`duration`, "
            "l.`segments`, l.`kind`, l.`title` FROM `titan_combat_log_owners` o JOIN `titan_combat_logs` l "
            "ON l.`id` = o.`log_id` WHERE o.`account_id` = {} GROUP BY l.`id` ORDER BY l.`id` DESC LIMIT {}",
            account, LIST_LOGS));
        if (result)
        {
            do
            {
                Field* fields = result->Fetch();
                SendAddon(player, Acore::StringFormat("L,{},{},{},{},{},{}", fields[0].Get<uint32>(),
                    fields[1].Get<uint32>(), fields[2].Get<uint32>(), fields[3].Get<uint16>(), fields[4].Get<uint8>(),
                    CleanName(fields[5].Get<std::string>())));
            } while (result->NextRow());
        }
        SendAddon(player, "LE");
    }

    // Renames one of the account's saved logs (the website shows the new name too).
    void Rename(Player* player, std::string_view request)
    {
        std::size_t comma = request.find(',');
        if (comma == std::string_view::npos)
            return;
        uint32 id = uint32(std::strtoul(std::string(request.substr(0, comma)).c_str(), nullptr, 10));
        std::string name = CleanName(request.substr(comma + 1));
        if (!id || name.empty())
            return;
        CharacterDatabase.EscapeString(name);
        CharacterDatabase.DirectExecute(Acore::StringFormat("UPDATE `titan_combat_logs` l JOIN "
            "`titan_combat_log_owners` o ON o.`log_id` = l.`id` AND o.`account_id` = {} SET l.`title` = '{}' "
            "WHERE l.`id` = {}", player->GetSession()->GetAccountId(), name, id));
        SendList(player);
    }
}

namespace CombatLog
{
    void BeginSegment(Map* map, std::string const& name, SegmentKind kind, std::string const& note)
    {
        if (!map || !recordingCount.load(std::memory_order_relaxed))
            return;
        std::lock_guard<std::mutex> guard(lock);
        auto it = recordings.find(ScopeOf(map));
        if (it == recordings.end())
            return;
        Recording& rec = *it->second;
        uint32 now = rec.Now();
        if (rec.open)
        {
            SegmentKind was = rec.open->kind;
            // A wave gives way to the next when its time is up; a boss wave only once its boss is dead.
            Close(rec, now, was == SEGMENT_WAVE ? RESULT_CLEARED
                : (was == SEGMENT_BOSS_WAVE || was == SEGMENT_MAJOR_BOSS) ? RESULT_KILL : RESULT_NONE);
        }
        Segment& seg = Open(rec, now);
        seg.name = name;
        seg.kind = kind;
        seg.note = note;
        seg.marked = true;
        if (kind == SEGMENT_WAVE || kind == SEGMENT_BOSS_WAVE || kind == SEGMENT_MAJOR_BOSS)
        {
            uint32 wave = 0;
            if (name.rfind("Wave ", 0) == 0)
                wave = uint32(std::strtoul(name.c_str() + 5, nullptr, 10));
            if (wave)
            {
                rec.waveLow = rec.waveLow ? std::min(rec.waveLow, wave) : wave;
                rec.waveHigh = std::max(rec.waveHigh, wave);
            }
        }
    }

    void EndSegment(Map* map, SegmentResult result)
    {
        if (!map || !recordingCount.load(std::memory_order_relaxed))
            return;
        std::lock_guard<std::mutex> guard(lock);
        auto it = recordings.find(ScopeOf(map));
        if (it != recordings.end() && it->second->open)
            Close(*it->second, it->second->Now(), result);
    }

    void EndReport(Map* map)
    {
        if (!map || !recordingCount.load(std::memory_order_relaxed))
            return;
        std::lock_guard<std::mutex> guard(lock);
        auto it = recordings.find(ScopeOf(map));
        if (it != recordings.end())
            SaveReport(*it->second);
    }
}

// The combat log observer, auras, casts and deaths.
class titan_combat_log_unit : public UnitScript
{
public:
    titan_combat_log_unit() : UnitScript("titan_combat_log_unit", true, {
        UNITHOOK_ON_AURA_APPLY,
        UNITHOOK_ON_AURA_REMOVE,
        UNITHOOK_ON_UNIT_DEATH,
    }) { }

    void OnAuraApply(Unit* unit, Aura* aura) override
    {
        if (!recordingCount.load(std::memory_order_relaxed) || !TracksAura(aura))
            return;
        Player* wearer = unit->ToPlayer();
        // Debuffs: what the Heroes put on their enemies.
        Player* caster = wearer || unit->IsControlledByPlayer() || aura->GetSpellInfo()->IsPositive() ? nullptr
            : Owner(aura->GetCaster());
        if (!wearer && !caster)
            return;
        std::lock_guard<std::mutex> guard(lock);
        Recording* rec = RecordingOf(wearer ? wearer : caster);
        if (!rec)
            return;
        uint32 now = rec->Now();
        uint32 actor = ActorOf(*rec, wearer ? wearer : caster);
        auto key = std::make_tuple(unit->GetGUID(), aura->GetId(), aura->GetCasterGUID());
        bool added = rec->live.try_emplace(key, LiveAura{ now, actor, !wearer }).second;
        rec->spells.insert(aura->GetId());
        if (!wearer && added)
        {
            auto& [count, start] = rec->debuffUnion[{ actor, aura->GetId() }];
            if (!count++)
                start = now;
        }
        if (rec->open)
        {
            ActorSeg& a = rec->open->actors[actor];
            ++(wearer ? a.buffs : a.debuffs)[aura->GetId()].apps;
        }
    }

    void OnAuraRemove(Unit* unit, AuraApplication* app, AuraRemoveMode /*mode*/) override
    {
        if (!recordingCount.load(std::memory_order_relaxed) || !app)
            return;
        Aura const* aura = app->GetBase();
        if (!TracksAura(aura))
            return;
        auto key = std::make_tuple(unit->GetGUID(), aura->GetId(), aura->GetCasterGUID());
        std::lock_guard<std::mutex> guard(lock);
        for (auto& [scope, rec] : recordings)
        {
            auto it = rec->live.find(key);
            if (it == rec->live.end())
                continue;
            LiveAura live = it->second;
            rec->live.erase(it);
            uint32 now = rec->Now();
            if (!live.debuff)
            {
                if (rec->open)
                    AddSpan(rec->open->actors[live.actor].buffs[aura->GetId()], std::max(live.start, rec->open->start),
                        now, rec->open->start);
            }
            else
            {
                auto u = rec->debuffUnion.find({ live.actor, aura->GetId() });
                if (u != rec->debuffUnion.end() && u->second.first && !--u->second.first && rec->open)
                    AddSpan(rec->open->actors[live.actor].debuffs[aura->GetId()],
                        std::max(u->second.second, rec->open->start), now, rec->open->start);
            }
            return;
        }
    }

    void OnUnitDeath(Unit* unit, Unit* killer) override
    {
        if (!recordingCount.load(std::memory_order_relaxed))
            return;
        Player* player = unit->ToPlayer();
        if (!player)
            return;
        std::lock_guard<std::mutex> guard(lock);
        Recording* rec = RecordingOf(player);
        if (!rec || !rec->open)
            return;
        Death death;
        death.at = rec->Now();
        death.actor = ActorOf(*rec, player);
        death.killer = rec->Name(UnitName(killer));
        auto recent = rec->recent.find(death.actor);
        if (recent != rec->recent.end())
            death.recent.assign(recent->second.begin(), recent->second.end());
        rec->open->deaths.push_back(std::move(death));
        rec->open->any = true;
    }
};

class titan_combat_log_spells : public AllSpellScript
{
public:
    titan_combat_log_spells() : AllSpellScript("titan_combat_log_spells", { ALLSPELLHOOK_ON_CAST }) { }

    void OnSpellCast(Spell* spell, Unit* caster, SpellInfo const* spellInfo, bool /*skipCheck*/) override
    {
        if (!recordingCount.load(std::memory_order_relaxed) || !caster || !spell || spell->IsTriggered())
            return;
        Player* player = Owner(caster);
        if (!player)
            return;
        std::lock_guard<std::mutex> guard(lock);
        Recording* rec = RecordingOf(player);
        if (!rec || !rec->open)
            return;
        ActorSeg& a = rec->open->actors[ActorOf(*rec, player)];
        if (a.casts.size() < MAX_CASTS)
            a.casts.emplace_back((rec->Now() - rec->open->start) / 100, Key(spellInfo->Id, caster != player));
        rec->spells.insert(spellInfo->Id);
    }
};

// Dungeon and raid bosses: a pull opens an encounter, a kill or a reset ends it.
class titan_combat_log_bosses : public GlobalScript
{
public:
    titan_combat_log_bosses() : GlobalScript("titan_combat_log_bosses", { GLOBALHOOK_ON_BEFORE_SET_BOSS_STATE }) { }

    void OnBeforeSetBossState(uint32 /*id*/, EncounterState newState, EncounterState oldState, Map* map) override
    {
        if (!map || map->GetId() == MAP_FIREPIT || map->GetId() == MAP_DEPTHS || newState == oldState)
            return;
        if (newState == IN_PROGRESS)
            CombatLog::BeginSegment(map, "", CombatLog::SEGMENT_BOSS);
        else if (oldState == IN_PROGRESS)
            CombatLog::EndSegment(map, newState == DONE ? CombatLog::RESULT_KILL : CombatLog::RESULT_WIPE);
    }
};

class titan_combat_log_player : public PlayerScript
{
public:
    titan_combat_log_player() : PlayerScript("titan_combat_log_player", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LOGOUT,
        PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT,
    }) { }

    void OnPlayerLogin(Player* player) override
    {
        if (!IsOn(player))
            return;
        {
            std::lock_guard<std::mutex> guard(lock);
            loggersOn[player->GetGUID()] = ModeOf(player);
        }
        SendState(player);
        ChatHandler(player->GetSession()).SendSysMessage("|cffff8000Emberforge Log|r is on: your fights are recorded. "
            "/eflog stops it; /emberforge_log opens its window.");
    }

    void OnPlayerLogout(Player* player) override
    {
        std::lock_guard<std::mutex> guard(lock);
        loggersOn.erase(player->GetGUID());
        pendingNames.erase(player->GetGUID());
        Detach(player->GetGUID());
    }

    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        std::string const prefix = std::string(PREFIX) + '\t';
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        std::string_view request = std::string_view(msg).substr(prefix.size());
        if (request == "ON")
            SetOn(player, true, true);
        else if (request == "OFF")
            SetOn(player, false, true);
        else if (request == "TOGGLE")
            SetOn(player, !IsOn(player), true);
        else if (request == "STATE")
            SendState(player);
        else if (request == "SAVE")
            SaveNow(player);
        else if (request == "LIST")
            SendList(player);
        else if (request.rfind("MODE,", 0) == 0 && request.size() > 5)
            SetMode(player, uint8(request[5] - '0'));
        else if (request.rfind("NAME,", 0) == 0)
            SetName(player, request.substr(5));
        else if (request.rfind("RENAME,", 0) == 0)
            Rename(player, request.substr(7));
        return false;
    }
};

class titan_combat_log_world : public WorldScript
{
public:
    titan_combat_log_world() : WorldScript("titan_combat_log_world", {
        WORLDHOOK_ON_STARTUP,
        WORLDHOOK_ON_UPDATE,
        WORLDHOOK_ON_SHUTDOWN,
    }) { }

    void OnStartup() override
    {
        CombatLogObserver::Observer = &OnCombatLog;
        // Nothing older than KEEP_DAYS.
        CharacterDatabase.Execute(Acore::StringFormat("DELETE FROM `titan_combat_logs` WHERE `started` < "
            "UNIX_TIMESTAMP() - {}", KEEP_DAYS * 86400));
        CharacterDatabase.Execute("DELETE o FROM `titan_combat_log_owners` o LEFT JOIN `titan_combat_logs` l "
            "ON l.`id` = o.`log_id` WHERE l.`id` IS NULL");
    }

    void OnUpdate(uint32 diff) override
    {
        _timer += diff;
        if (_timer < RECONCILE_MS)
            return;
        _timer = 0;
        std::lock_guard<std::mutex> guard(lock);
        if (!loggersOn.empty() || !recordings.empty())
            Reconcile();
    }

    void OnShutdown() override
    {
        std::lock_guard<std::mutex> guard(lock);
        for (auto& [key, rec] : recordings)
            SaveReport(*rec);
        recordings.clear();
        attached.clear();
        recordingCount.store(0);
        CombatLogObserver::Observer = nullptr;
    }

private:
    uint32 _timer = 0;
};

// .eflog: the same switch as /emberforge_log; .eflog status: what is being recorded now.
class titan_combat_log_commands : public CommandScript
{
public:
    titan_combat_log_commands() : CommandScript("titan_combat_log_commands") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable commandTable =
        {
            { "eflog", HandleLog, SEC_PLAYER, Console::No },
        };
        return commandTable;
    }

    static bool HandleLog(ChatHandler* handler, Optional<std::string> argument)
    {
        Player* player = handler->GetSession()->GetPlayer();
        if (!argument || argument->empty())
        {
            SetOn(player, !IsOn(player), true);
            return true;
        }
        if (*argument != "status")
        {
            handler->SendSysMessage("Usage: .eflog (turns the Emberforge Log on or off), .eflog status");
            return true;
        }
        std::lock_guard<std::mutex> guard(lock);
        Recording* rec = RecordingOf(player);
        if (!rec)
        {
            handler->PSendSysMessage("Emberforge Log: {}; no report open here.", IsOn(player) ? "on" : "off");
            return true;
        }
        handler->PSendSysMessage("Emberforge Log: {} ({}), {} encounters saved ({} KB before compression), {} Heroes, "
            "{} loggers; {}.", rec->zone, Title(*rec), rec->done.size(), rec->bytes / 1024, rec->actors.size(),
            rec->loggers.size(), rec->open ? "an encounter is open (" + std::to_string(rec->open->actors.size())
            + " Heroes in it)" : "no encounter open");
        return true;
    }
};

void AddSC_combat_log()
{
    new titan_combat_log_unit();
    new titan_combat_log_spells();
    new titan_combat_log_bosses();
    new titan_combat_log_player();
    new titan_combat_log_world();
    new titan_combat_log_commands();
}
