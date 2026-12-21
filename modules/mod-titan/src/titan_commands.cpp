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

#include "wildcard.h"
#include "firepit.h"
#include "emberspark.h"
#include "runes.h"
#include "rune_tiers.h"
#include "Chat.h"
#include "Config.h"
#include "Log.h"
#include "Map.h"
#include "MotionMaster.h"
#include "GameTime.h"
#include "Timer.h"
#include "WorldPacket.h"
#include "WorldSession.h"
#include "WorldSessionMgr.h"
#include "WorldScript.h"
#include "Weather.h"
#include "ServerScript.h"
#include "Opcodes.h"
#include <mutex>
#include "AllCommandScript.h"
#include "CommandScript.h"
#include "PlayerScript.h"
#include <algorithm>
#include <array>
#include <cctype>
#include <unordered_map>
#include "DBCStores.h"
#include "ObjectAccessor.h"
#include "Player.h"
#include "SpellAuraEffects.h"
#include "SpellInfo.h"
#include "SpellMgr.h"

using namespace Acore::ChatCommands;

// GM commands for testing Wildcard builds.
//
// - .learnability <spell id or link>: teaches the selected player (or yourself) an ability or talent the way
//   Wildcard does: an ability at its best rank for their level, with its companion spells (Tame Beast's pet spells);
//   a talent rank as a talent (plain .learn cannot give a Hero talents). Requirements, role and level are ignored.
// - .spellids [on|off]: shows the spell id on every spell tooltip (Classless window, spellbook, action bars, talents,
//   buffs), for .learnability. Kept per character; the Emberforge_Classless addon draws it.
// - .emberspark [amount] (anyone): adds amount Emberspark to your account; without one, shows the balance. A GM's
//   acts on the selected player's account (else their own).
// - .runes: the selected player's (or your) runes as the server sees them: each one's type and how long until it is
//   ready (0: ready). Tells a server-side rune problem from a client-side one: runes the server has ready that the
//   game still refuses are the client's.
// - .runedebug (anyone): the newest runes' steps told in chat, on or off (finding why one does nothing).
// - .unbindrune [1|2] (Game Masters): lets go of the active specialization's Legendary Runes (1 the first, 2 the
//   second, none given both) and their modifiers, and opens the rune panel to bind again (out of combat); with a
//   Hero selected, theirs. Players unbind with the Runic Enhancement Unlearning Scroll (the Keeper of the Ember's).
// - .runeoffer [level]: offers the selected Hero (or you) a choice of 3 Runes of Enhancement now, as the level
//   offers do (level: the one the offer shows; the Hero's own without one).
// - .daytime [hour]: your own client's time of day (0-23), for looking at the lighting, water and fog at any hour;
//   no one else's changes, and the clock runs on from there. Without an hour: back to the real time.
// - .ees (Administrators only): opens the Emberforge Effect Suite on your own computer. The server sends opcode 0x51B,
//   which the client's Emberforge Engine (d3d9.dll) answers by starting the launcher's Suite window: every spell visual
//   and effect model of the game, effects kept in <install>\Emberforge\Effects.
// - .titandiag (anyone: their own; a GM's the selected Hero's): what the server holds for the Hero and for itself,
//   for when something works again only after a restart: its uptime and map threads, Blood Presence's heal aura, the
//   Hollow Congregation's echoes, the Bound Spell's modifiers, and in the Firepit the run's and its major boss's
//   state (Onyxia's phase, sequence, victim, combat, AI). Shown in chat and written to the server log (Server.log,
//   "titandiag"), so an admin can read a player's later. A player's once every 10 seconds.
// - .teleport <city> (players; titan_player_teleport below): Orgrimmar, Stormwind, Dalaran and the other cities only.
// - .efex [on|off] (emberforgeexperimental; Game Masters): the Emberforge Engine's experimental lighting on your own
//   client (sun shafts, light scattered toward the sun, low ground fog, a filmic grade), or back to the current look.
//   Without on/off it flips. The server sends opcode 0x513 (a client-to-server opcode the client never handles; the
//   engine listens for it). Kept for the account until the server restarts: sent again at each login.
//   With it on the engine also gets the zone's fog (its colour, thickness, how low it hangs, its wisps: the table in
//   EmberforgeExperimental below) and the weather (the zone's, as the game rolls it; fog, rain, snow, sandstorm,
//   storm), checked every second and sent as either changes. .efex weather <clear|fog|rain|snow|sand|storm> [1-100]
//   previews a weather on your own client only (the zone's own is untouched; .efex weather zone follows it again).
//   The packet: uint8 on, uint8 weather (0 clear, 1 fog, 2 rain, 3 snow, 4 sandstorm, 5 storm), uint8 intensity
//   (0-255), uint32 zone, uint8 fog red, green, blue, uint8 how much the fog takes that colour (0-255), uint8 its
//   thickness (x the day's haze, 50 = 1), uint8 how low it hangs (yards), uint8 its wisps (0-255), uint8 indoors
//   (in an instance, or under a roof or in a cave: WorldObject::IsOutdoors; the engine then stops reading the dark
//   haze of a dungeon as night and lifts the dark), uint16 the client's time of day in minutes (0-1439; as the
//   client was last told it, SMSG_LOGIN_SETTIMESPEED: at login, or .daytime; the engine runs its own clock from
//   it and takes the night from it).

// The accounts with the experimental lighting on (.efex), sent again as they log in (titan_engine_panel), and what
// each was last sent (titan_engine_weather checks every second).
namespace EmberforgeExperimental
{
    static constexpr uint16 SMSG_EMBERFORGE_EXPERIMENTAL = 0x513;

    enum Kind : uint8 { KIND_CLEAR = 0, KIND_FOG, KIND_RAIN, KIND_SNOW, KIND_SAND, KIND_STORM, KIND_ZONE = 255 };

    // A zone's fog: its colour, how much the haze takes it, its thickness (x the day's haze), how low it hangs
    // (yards: the height over which it thins), its drifting wisps. Lush forests green, swamps teal, deserts sand.
    struct ZoneFog
    {
        uint32 zone;
        float r, g, b, tint, density, height, mist;
    };

    static constexpr ZoneFog kDefaultFog = { 0, 1.0f, 1.0f, 1.0f, 0.0f, 1.0f, 25.0f, 0.35f };

    static constexpr ZoneFog kZoneFogs[] =
    {
        // Eastern Kingdoms
        { 12, 0.95f, 0.90f, 0.75f, 0.15f, 1.0f, 25.0f, 0.30f },   // Elwynn Forest: warm, light
        { 40, 0.95f, 0.82f, 0.60f, 0.30f, 0.9f, 30.0f, 0.25f },   // Westfall: golden dust
        { 44, 0.90f, 0.85f, 0.75f, 0.15f, 1.0f, 25.0f, 0.30f },   // Redridge Mountains
        { 10, 0.45f, 0.55f, 0.55f, 0.55f, 2.2f, 18.0f, 0.70f },   // Duskwood: grey-green gloom
        { 33, 0.60f, 0.80f, 0.60f, 0.40f, 1.6f, 20.0f, 0.50f },   // Stranglethorn Vale: humid green
        { 11, 0.60f, 0.70f, 0.62f, 0.45f, 1.9f, 15.0f, 0.60f },   // Wetlands: grey-green, low
        { 38, 0.85f, 0.88f, 0.90f, 0.10f, 1.0f, 30.0f, 0.30f },   // Loch Modan
        { 1, 0.82f, 0.90f, 1.00f, 0.35f, 1.3f, 30.0f, 0.40f },    // Dun Morogh: icy
        { 3, 0.90f, 0.62f, 0.42f, 0.45f, 1.3f, 35.0f, 0.30f },    // Badlands: red dust
        { 51, 0.85f, 0.50f, 0.30f, 0.50f, 1.8f, 30.0f, 0.50f },   // Searing Gorge: ash
        { 46, 0.80f, 0.38f, 0.22f, 0.55f, 2.0f, 30.0f, 0.60f },   // Burning Steppes: smoke and embers
        { 8, 0.35f, 0.62f, 0.60f, 0.65f, 2.6f, 10.0f, 0.80f },    // Swamp of Sorrows: low teal
        { 4, 0.85f, 0.45f, 0.30f, 0.50f, 1.6f, 30.0f, 0.40f },    // Blasted Lands
        { 41, 0.45f, 0.45f, 0.50f, 0.55f, 2.2f, 20.0f, 0.60f },   // Deadwind Pass
        { 85, 0.60f, 0.68f, 0.50f, 0.50f, 1.8f, 15.0f, 0.60f },   // Tirisfal Glades: sickly
        { 130, 0.55f, 0.62f, 0.68f, 0.50f, 1.9f, 15.0f, 0.60f },  // Silverpine Forest: blue-grey
        { 267, 0.85f, 0.90f, 0.85f, 0.15f, 1.1f, 25.0f, 0.30f },  // Hillsbrad Foothills
        { 36, 0.80f, 0.85f, 0.95f, 0.35f, 1.5f, 25.0f, 0.50f },   // Alterac Mountains
        { 45, 0.92f, 0.88f, 0.75f, 0.20f, 1.0f, 30.0f, 0.30f },   // Arathi Highlands
        { 47, 0.70f, 0.85f, 0.70f, 0.30f, 1.3f, 22.0f, 0.45f },   // The Hinterlands
        { 28, 0.65f, 0.70f, 0.45f, 0.50f, 1.7f, 18.0f, 0.55f },   // Western Plaguelands
        { 139, 0.60f, 0.62f, 0.45f, 0.55f, 2.0f, 15.0f, 0.60f },  // Eastern Plaguelands
        { 3430, 1.00f, 0.85f, 0.60f, 0.30f, 1.0f, 30.0f, 0.30f }, // Eversong Woods: golden
        { 3433, 0.55f, 0.50f, 0.62f, 0.50f, 1.8f, 18.0f, 0.60f }, // Ghostlands
        { 1519, 0.95f, 0.90f, 0.80f, 0.10f, 0.9f, 30.0f, 0.20f }, // Stormwind City
        { 1537, 0.95f, 0.75f, 0.50f, 0.20f, 0.8f, 30.0f, 0.10f }, // Ironforge
        { 1497, 0.50f, 0.70f, 0.45f, 0.45f, 1.5f, 15.0f, 0.50f }, // Undercity
        { 3487, 1.00f, 0.88f, 0.65f, 0.25f, 0.9f, 30.0f, 0.20f }, // Silvermoon City
        // Kalimdor
        { 141, 0.55f, 0.60f, 0.75f, 0.40f, 1.5f, 20.0f, 0.55f },  // Teldrassil
        { 148, 0.50f, 0.58f, 0.75f, 0.45f, 1.6f, 20.0f, 0.50f },  // Darkshore
        { 331, 0.42f, 0.65f, 0.50f, 0.55f, 1.9f, 18.0f, 0.60f },  // Ashenvale: deep green
        { 14, 0.95f, 0.70f, 0.48f, 0.35f, 1.1f, 35.0f, 0.25f },   // Durotar: red dust
        { 17, 0.95f, 0.80f, 0.55f, 0.30f, 1.0f, 35.0f, 0.25f },   // The Barrens: warm dust
        { 215, 0.90f, 0.90f, 0.75f, 0.15f, 0.9f, 30.0f, 0.25f },  // Mulgore
        { 406, 0.75f, 0.75f, 0.70f, 0.30f, 1.3f, 25.0f, 0.40f },  // Stonetalon Mountains
        { 400, 0.95f, 0.78f, 0.60f, 0.30f, 1.0f, 35.0f, 0.20f },  // Thousand Needles
        { 405, 0.70f, 0.68f, 0.65f, 0.40f, 1.5f, 25.0f, 0.45f },  // Desolace
        { 357, 0.50f, 0.75f, 0.55f, 0.50f, 1.8f, 18.0f, 0.60f },  // Feralas: lush green
        { 15, 0.40f, 0.60f, 0.58f, 0.60f, 2.4f, 12.0f, 0.75f },   // Dustwallow Marsh: low teal
        { 440, 0.95f, 0.80f, 0.55f, 0.40f, 1.2f, 40.0f, 0.30f },  // Tanaris: sand
        { 490, 0.62f, 0.82f, 0.55f, 0.55f, 2.2f, 15.0f, 0.70f },  // Un'Goro Crater: steam
        { 361, 0.45f, 0.65f, 0.35f, 0.60f, 2.2f, 15.0f, 0.70f },  // Felwood: toxic green
        { 16, 0.80f, 0.65f, 0.75f, 0.30f, 1.3f, 25.0f, 0.40f },   // Azshara
        { 618, 0.85f, 0.92f, 1.00f, 0.40f, 1.5f, 30.0f, 0.50f },  // Winterspring
        { 493, 0.60f, 0.60f, 0.85f, 0.40f, 1.4f, 20.0f, 0.50f },  // Moonglade
        { 1377, 0.90f, 0.75f, 0.45f, 0.50f, 1.6f, 35.0f, 0.45f }, // Silithus
        { 3524, 0.70f, 0.75f, 0.95f, 0.30f, 1.1f, 25.0f, 0.35f }, // Azuremyst Isle
        { 3525, 0.85f, 0.50f, 0.55f, 0.45f, 1.4f, 25.0f, 0.45f }, // Bloodmyst Isle
        { 1637, 1.00f, 0.75f, 0.50f, 0.35f, 1.2f, 40.0f, 0.25f }, // Orgrimmar: warm haze
        { 1638, 0.95f, 0.88f, 0.72f, 0.15f, 0.9f, 30.0f, 0.20f }, // Thunder Bluff
        { 1657, 0.60f, 0.68f, 0.82f, 0.35f, 1.3f, 20.0f, 0.45f }, // Darnassus
        { 3557, 0.80f, 0.80f, 1.00f, 0.20f, 0.9f, 30.0f, 0.20f }, // The Exodar
    };

    ZoneFog const& FogFor(uint32 zone)
    {
        for (ZoneFog const& fog : kZoneFogs)
            if (fog.zone == zone)
                return fog;
        return kDefaultFog;
    }

    struct Sent
    {
        uint8 kind = KIND_ZONE;         // the preview (.efex weather), or KIND_ZONE: the zone's own weather
        uint8 previewIntensity = 0;
        uint32 zone = 0;
        uint8 lastKind = 0, lastIntensity = 0;
        bool indoors = false;
        int32 dayOffset = 0;
        bool sent = false;
    };

    std::unordered_map<uint32, Sent>& Accounts()
    {
        static std::unordered_map<uint32, Sent> accounts;
        return accounts;
    }

    uint8 KindOf(WeatherState state)
    {
        switch (state)
        {
            case WEATHER_STATE_FOG: return KIND_FOG;
            case WEATHER_STATE_LIGHT_RAIN: case WEATHER_STATE_MEDIUM_RAIN: case WEATHER_STATE_HEAVY_RAIN:
            case WEATHER_STATE_BLACKRAIN: return KIND_RAIN;
            case WEATHER_STATE_LIGHT_SNOW: case WEATHER_STATE_MEDIUM_SNOW: case WEATHER_STATE_HEAVY_SNOW:
            case WEATHER_STATE_BLACKSNOW: return KIND_SNOW;
            case WEATHER_STATE_LIGHT_SANDSTORM: case WEATHER_STATE_MEDIUM_SANDSTORM:
            case WEATHER_STATE_HEAVY_SANDSTORM: return KIND_SAND;
            case WEATHER_STATE_THUNDERS: return KIND_STORM;
            default: return KIND_CLEAR;
        }
    }

    // The weather each account's client was last told (SMSG_WEATHER, seen as it is sent: a zone entered, the game's
    // rolls, .wchange). Map threads send it, so it is kept under a lock; the world thread reads it each second.
    std::mutex& WeatherLock()
    {
        static std::mutex lock;
        return lock;
    }

    std::unordered_map<uint32, std::pair<uint8, uint8>>& SeenWeather()
    {
        static std::unordered_map<uint32, std::pair<uint8, uint8>> seen;
        return seen;
    }

    void SawWeather(uint32 account, WeatherState state, float grade)
    {
        uint8 kind = KindOf(state);
        uint8 intensity = kind == KIND_CLEAR ? 0 : uint8(std::clamp(grade, 0.0f, 1.0f) * 255.0f);
        std::lock_guard<std::mutex> guard(WeatherLock());
        SeenWeather()[account] = { kind, intensity };
    }

    // Each client's time of day as last told (SMSG_LOGIN_SETTIMESPEED, packed: hour << 6 | minute), as minutes
    // ahead of the real time of day: 0 unless .daytime moved it.
    std::unordered_map<uint32, int32>& SeenDayOffset()
    {
        static std::unordered_map<uint32, int32> seen;
        return seen;
    }

    int32 RealMinuteOfDay()
    {
        tm local = Acore::Time::TimeBreakdown(GameTime::GetGameTime().count());
        return local.tm_hour * 60 + local.tm_min;
    }

    void SawTime(uint32 account, uint32 packed)
    {
        int32 shown = int32((packed >> 6) & 0x1F) * 60 + int32(packed & 0x3F);
        std::lock_guard<std::mutex> guard(WeatherLock());
        SeenDayOffset()[account] = ((shown - RealMinuteOfDay()) % 1440 + 1440) % 1440;
    }

    int32 DayOffset(uint32 account)
    {
        std::lock_guard<std::mutex> guard(WeatherLock());
        auto it = SeenDayOffset().find(account);
        return it == SeenDayOffset().end() ? 0 : it->second;
    }

    // The weather the player stands in: the preview, else the zone's as the client was last told.
    void WeatherOf(uint32 account, Sent const& sent, uint8& kind, uint8& intensity)
    {
        kind = KIND_CLEAR;
        intensity = 0;
        if (sent.kind != KIND_ZONE)
        {
            kind = sent.kind;
            intensity = sent.previewIntensity;
            return;
        }
        std::lock_guard<std::mutex> guard(WeatherLock());
        auto it = SeenWeather().find(account);
        if (it != SeenWeather().end())
        {
            kind = it->second.first;
            intensity = it->second.second;
        }
    }

    bool Indoors(Player* player)
    {
        return player->GetMap()->Instanceable() || !player->IsOutdoors();
    }

    uint8 Byte(float value, float scale)
    {
        return uint8(std::clamp(value * scale, 0.0f, 255.0f) + 0.5f);
    }

    void Send(WorldSession* session, bool on)
    {
        WorldPacket data(SMSG_EMBERFORGE_EXPERIMENTAL, 18);
        data << uint8(on ? 1 : 0);
        Player* player = session->GetPlayer();
        auto& accounts = Accounts();
        auto it = accounts.find(session->GetAccountId());
        uint8 kind = KIND_CLEAR, intensity = 0;
        uint32 zone = 0;
        if (on && player && player->IsInWorld() && it != accounts.end())
        {
            WeatherOf(session->GetAccountId(), it->second, kind, intensity);
            zone = player->GetZoneId();
            it->second.zone = zone;
            it->second.lastKind = kind;
            it->second.lastIntensity = intensity;
            it->second.indoors = Indoors(player);
            it->second.dayOffset = DayOffset(session->GetAccountId());
            it->second.sent = true;
        }
        ZoneFog const& fog = FogFor(zone);
        data << uint8(kind) << uint8(intensity) << uint32(zone);
        data << Byte(fog.r, 255.0f) << Byte(fog.g, 255.0f) << Byte(fog.b, 255.0f) << Byte(fog.tint, 255.0f);
        data << Byte(fog.density, 50.0f) << Byte(fog.height, 1.0f) << Byte(fog.mist, 255.0f);
        data << uint8(on && player && player->IsInWorld() && Indoors(player) ? 1 : 0);
        data << uint16((RealMinuteOfDay() + DayOffset(session->GetAccountId())) % 1440);
        session->SendPacket(&data);
    }

    // Five times a second: what changed (the zone, its weather, indoors) sent to each account with it on.
    void Check()
    {
        for (auto& [account, sent] : Accounts())
        {
            WorldSession* session = sWorldSessionMgr->FindSession(account);
            Player* player = session ? session->GetPlayer() : nullptr;
            if (!player || !player->IsInWorld())
            {
                sent.sent = false;
                continue;
            }
            uint8 kind = 0, intensity = 0;
            WeatherOf(account, sent, kind, intensity);
            bool weatherMoved = kind != sent.lastKind || std::abs(int(intensity) - int(sent.lastIntensity)) > 6;
            if (!sent.sent || player->GetZoneId() != sent.zone || weatherMoved || Indoors(player) != sent.indoors ||
                DayOffset(account) != sent.dayOffset)
                Send(session, true);
        }
    }
}

class titan_commandscript : public CommandScript
{
public:
    titan_commandscript() : CommandScript("titan_commandscript") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable experimentalTable =
        {
            { "weather", HandleExperimentalWeather, SEC_GAMEMASTER, Console::No },
            { "", HandleExperimentalLighting, SEC_GAMEMASTER, Console::No },
        };
        static ChatCommandTable commandTable =
        {
            { "learnability", HandleLearnAbility, SEC_GAMEMASTER, Console::No },
            { "spellids", HandleSpellIds, SEC_GAMEMASTER, Console::No },
            { "emberspark", HandleEmberspark, SEC_PLAYER, Console::No },
            { "runes", HandleRunes, SEC_GAMEMASTER, Console::No },
            { "daytime", HandleDaytime, SEC_GAMEMASTER, Console::No },
            { "runeoffer", HandleRuneOffer, SEC_GAMEMASTER, Console::No },
            { "unbindrune", HandleUnbindRune, SEC_GAMEMASTER, Console::No },
            { "runedebug", HandleRuneDebug, SEC_PLAYER, Console::No },
            { "wildcardroles", HandleWildcardRoles, SEC_GAMEMASTER, Console::Yes },
            { "armorinfo", HandleArmorInfo, SEC_GAMEMASTER, Console::No },
            { "critinfo", HandleCritInfo, SEC_GAMEMASTER, Console::No },
            { "ees", HandleEffectSuite, SEC_ADMINISTRATOR, Console::No },
            { "efex", experimentalTable },
            { "emberforgeexperimental", experimentalTable },
            { "titandiag", HandleDiag, SEC_PLAYER, Console::No },
        };
        return commandTable;
    }

    static bool HandleLearnAbility(ChatHandler* handler, SpellInfo const* spell)
    {
        Player* target = handler->getSelectedPlayerOrSelf();
        if (!target)
        {
            handler->SendErrorMessage(LANG_NO_CHAR_SELECTED);
            return false;
        }

        uint32 spellId = spell->Id;
        char const* name = spell->SpellName[LOCALE_enUS] ? spell->SpellName[LOCALE_enUS] : "?";
        if (TalentSpellPos const* position = GetTalentSpellPos(spellId))
        {
            TalentEntry const* talent = sTalentStore.LookupEntry(position->talent_id);
            if (!talent || !Wildcard::LearnTalentRank(target, talent, position->rank, false))
            {
                handler->SendErrorMessage("That talent rank could not be learned.", false);
                return false;
            }
            target->InitTalentForLevel();
            handler->PSendSysMessage("{} learned the talent {} (rank {}).", target->GetName(), name,
                uint32(position->rank) + 1);
        }
        else if (Wildcard::Ability const* ability = Wildcard::FindAbility(sSpellMgr->GetFirstSpellInChain(spellId)))
        {
            if (Wildcard::KnownRank(target, *ability) >= 0)
            {
                handler->PSendSysMessage("{} already knows {}.", target->GetName(), name);
                return true;
            }
            // Below its first rank's level: the spell asked for.
            if (ability->Ranks.front().Level > target->GetLevel())
                target->learnSpell(spellId);
            else
                Wildcard::Learn(target, *ability, "learned (GM)");
            handler->PSendSysMessage("{} learned the ability {}.", target->GetName(), name);
        }
        else
        {
            target->learnSpell(spellId);
            handler->PSendSysMessage("{} learned {} (not a Wildcard ability or talent).", target->GetName(), name);
        }

        Classless::SendKnown(target);
        Classless::SendState(target);
        return true;
    }

    static bool HandleEmberspark(ChatHandler* handler, Optional<uint32> amount)
    {
        // A player's own account; a GM's, the selected player's.
        Player* target = handler->GetSession()->GetSecurity() >= SEC_GAMEMASTER
            ? handler->getSelectedPlayerOrSelf() : handler->GetSession()->GetPlayer();
        if (!target)
        {
            handler->SendErrorMessage(LANG_NO_CHAR_SELECTED);
            return false;
        }

        if (amount && *amount)
        {
            bool gm = handler->GetSession()->GetSecurity() >= SEC_GAMEMASTER;
            Emberspark::Add(target->GetSession()->GetAccountId(), *amount, gm ? "gm" : "command");
            handler->PSendSysMessage("Added {} Emberspark to {}'s account.", Emberspark::Format(*amount),
                target->GetName());
            return true;
        }

        // Read without blocking; the answer goes to the GM, if still online.
        ObjectGuid gm = handler->GetSession()->GetPlayer()->GetGUID();
        std::string name = target->GetName();
        Emberspark::Query(target, [gm, name](Player* /*online*/, uint32 balance)
        {
            if (Player* asker = ObjectAccessor::FindConnectedPlayer(gm))
                ChatHandler(asker->GetSession()).PSendSysMessage("{}'s account: {} Emberspark.", name,
                    Emberspark::Format(balance));
        });
        return true;
    }

    static bool HandleUnbindRune(ChatHandler* handler, Optional<uint8> which)
    {
        if (which && *which > 2)
        {
            handler->SendErrorMessage(".unbindrune [1|2]: the first rune, the second, or both (none given).", false);
            return false;
        }
        Player* player = handler->GetSession()->GetPlayer();
        Player* target = player;
        if (Player* selected = handler->getSelectedPlayer())
            target = selected;
        if (!Wildcard::IsHero(target))
        {
            handler->SendErrorMessage("Only a Hero has Legendary Runes.", false);
            return false;
        }
        if (target->IsInCombat())
        {
            handler->SendErrorMessage("A rune can't be unbound in combat.", false);
            return false;
        }
        if (!LegendaryRunes::Unbind(target, which.value_or(0)))
        {
            handler->SendErrorMessage("This specialization has no such Legendary Rune bound.", false);
            return false;
        }
        if (target != player)
            handler->PSendSysMessage("{}'s rune is unbound.", target->GetName());
        return true;
    }

    // .wildcardroles melee|ranged|healer|tank: every ability that role rolls, its own (three times as likely) and the
    // others it may also take, to find one tagged for the wrong role (Avenger's Shield never came to a tank).
    static bool HandleWildcardRoles(ChatHandler* handler, std::string const& roleName)
    {
        static constexpr std::array<std::pair<char const*, Wildcard::Role>, 4> ROLES = { {
            { "melee", Wildcard::ROLE_MELEE }, { "ranged", Wildcard::ROLE_RANGED },
            { "healer", Wildcard::ROLE_HEALER }, { "tank", Wildcard::ROLE_TANK } } };
        auto found = std::find_if(ROLES.begin(), ROLES.end(), [&](auto const& r) { return roleName == r.first; });
        if (found == ROLES.end())
        {
            handler->SendSysMessage("Usage: .wildcardroles melee|ranged|healer|tank");
            return true;
        }
        auto [own, other] = Wildcard::RolePool(found->second);
        auto list = [handler](char const* title, std::vector<std::string> const& names)
        {
            handler->PSendSysMessage("{} ({}):", title, names.size());
            std::string line;
            for (std::string const& name : names)
            {
                if (line.size() + name.size() > 220)
                {
                    handler->SendSysMessage(line);
                    line.clear();
                }
                line += (line.empty() ? "" : ", ") + name;
            }
            if (!line.empty())
                handler->SendSysMessage(line);
        };
        list("Its own (x3)", own);
        list("Also rolls (x1)", other);
        return true;
    }

    static bool HandleRuneDebug(ChatHandler* handler)
    {
        Player* player = handler->GetSession()->GetPlayer();
        handler->SendSysMessage(LegendaryRunes::ToggleDebug(player)
            ? "Rune debug on: the Splintered Crown's, Phoenix Wake's and Fel Tempest's steps show here. "
            ".runedebug again to stop."
            : "Rune debug off.");
        return true;
    }

    // .armorinfo: where the selected Hero's (or your own) armor comes from, every source by spell: their items' armor
    // (and how much of it is cloth and leather), the "armor from items" percentages, Agility's, the flat bonuses and
    // the percentages on all of it, as Player::UpdateArmor and titan_hero_item_armor add them up.
    static bool HandleArmorInfo(ChatHandler* handler)
    {
        Player* target = handler->getSelectedPlayerOrSelf();
        if (!target)
            return false;
        LocaleConstant locale = handler->GetSessionDbcLocale();
        auto name = [locale](AuraEffect const* effect)
        {
            char const* spell = effect->GetSpellInfo()->SpellName[locale];
            return Acore::StringFormat("{} ({})", spell && *spell ? spell : "?", effect->GetId());
        };
        float soft = 0.0f, all = 0.0f;
        for (uint8 slot = EQUIPMENT_SLOT_START; slot < EQUIPMENT_SLOT_END; ++slot)
            if (Item* item = target->GetItemByPos(INVENTORY_SLOT_BAG_0, slot))
                if (ItemTemplate const* proto = item->GetTemplate(); proto->Class == ITEM_CLASS_ARMOR && proto->Armor)
                {
                    all += float(proto->Armor);
                    if (proto->SubClass == ITEM_SUBCLASS_ARMOR_CLOTH || proto->SubClass == ITEM_SUBCLASS_ARMOR_LEATHER)
                        soft += float(proto->Armor);
                }
        handler->PSendSysMessage("|cffff7f2aArmor of {}:|r {}", target->GetName(), target->GetArmor());
        handler->PSendSysMessage("Items: {} ({}% of it cloth and leather)",
            int32(target->GetFlatModifierValue(UNIT_MOD_ARMOR, BASE_VALUE)), all > 0.0f ? int32(soft * 100 / all) : 0);
        for (AuraEffect const* effect : target->GetAuraEffectsByType(SPELL_AURA_MOD_BASE_RESISTANCE_PCT))
            if (effect->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL)
                handler->PSendSysMessage("  items +{}%: {}", effect->GetAmount(), name(effect));
        handler->PSendSysMessage("Agility: +{}", int32(target->GetStat(STAT_AGILITY) * 2.0f));
        for (AuraEffect const* effect : target->GetAuraEffectsByType(SPELL_AURA_MOD_RESISTANCE))
            if (effect->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL)
                handler->PSendSysMessage("  flat {:+}: {}", effect->GetAmount(), name(effect));
        for (AuraEffect const* effect : target->GetAuraEffectsByType(SPELL_AURA_MOD_RESISTANCE_OF_STAT_PERCENT))
            if (effect->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL)
                handler->PSendSysMessage("  {}% of a stat: {}", effect->GetAmount(), name(effect));
        handler->PSendSysMessage("Flat in all: {}", int32(target->GetFlatModifierValue(UNIT_MOD_ARMOR, TOTAL_VALUE)));
        for (AuraEffect const* effect : target->GetAuraEffectsByType(SPELL_AURA_MOD_RESISTANCE_PCT))
            if (effect->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL)
                handler->PSendSysMessage("  all {:+}%: {}", effect->GetAmount(), name(effect));
        handler->PSendSysMessage("Core multipliers: items x{:.2f}, all x{:.2f}",
            target->GetPctModifierValue(UNIT_MOD_ARMOR, BASE_PCT),
            target->GetPctModifierValue(UNIT_MOD_ARMOR, TOTAL_PCT));
        return true;
    }

    // .critinfo: the selected Hero's (or your own) melee crit, as Player::UpdateCritPercentage adds it up: Agility's
    // (by class and level), the crit auras', rating's, and the weapon skill's difference from the level's maximum
    // (0.04% a point), with the weapon and its skill.
    static bool HandleCritInfo(ChatHandler* handler)
    {
        Player* target = handler->getSelectedPlayerOrSelf();
        if (!target)
            return false;
        Item* weapon = target->GetWeaponForAttack(BASE_ATTACK, true);
        uint32 skill = weapon ? weapon->GetSkill() : uint32(SKILL_UNARMED);
        int32 weaponSkill = int32(target->GetWeaponSkillValue(BASE_ATTACK));
        int32 most = int32(target->GetMaxSkillValueForLevel());
        handler->PSendSysMessage("|cffff7f2aMelee crit of {}:|r {:.2f}% (class {}, level {}, in a feral form: {})",
            target->GetName(), target->GetFloatValue(PLAYER_CRIT_PERCENTAGE), target->getClass(), target->GetLevel(),
            target->IsInFeralForm() ? "yes" : "no");
        handler->PSendSysMessage("Agility's: {:.2f}%  auras' (flat): {:.2f}%  base pct: {:.2f}%  rating's: {:.2f}%",
            target->GetMeleeCritFromAgility(), target->GetBaseModValue(CRIT_PERCENTAGE, FLAT_MOD),
            target->GetBaseModValue(CRIT_PERCENTAGE, PCT_MOD), target->GetRatingBonusValue(CR_CRIT_MELEE));
        handler->PSendSysMessage("Weapon: {} (skill {}: {} of {}, the max {}) -> {:+.2f}%",
            weapon ? weapon->GetTemplate()->Name1 : std::string("none"), skill, target->GetSkillValue(skill),
            target->GetMaxSkillValue(skill), most, (weaponSkill - most) * 0.04f);
        return true;
    }

    static bool HandleDiag(ChatHandler* handler)
    {
        static constexpr uint32 BLOOD_PRESENCE = 48266, BLOOD_PRESENCE_HEAL = 63611;
        static constexpr Seconds EVERY = 10s;
        static std::unordered_map<ObjectGuid, Seconds> lastAsked;   // a player's own: once in EVERY, for the log
        Player* player = handler->GetSession()->GetPlayer();
        bool gm = handler->GetSession()->GetSecurity() >= SEC_GAMEMASTER;
        Player* target = gm ? handler->getSelectedPlayerOrSelf() : player;
        if (!target)
            return false;
        Seconds now = GameTime::GetGameTime();
        if (!gm)
        {
            auto [itr, first] = lastAsked.try_emplace(player->GetGUID(), now);
            if (!first && now - itr->second < EVERY)
            {
                handler->SendErrorMessage("Once every 10 seconds.", false);
                return false;
            }
            itr->second = now;
        }
        uint32 up = GameTime::GetUptime().count();
        std::vector<std::string> lines;
        lines.push_back(Acore::StringFormat("Diagnosis of {} (asked by {}): server up {}d {}h {}m, map threads {}, "
            "map {} instance {}", target->GetName(), player->GetName(), up / 86400, up % 86400 / 3600, up % 3600 / 60,
            sConfigMgr->GetOption<int32>("MapUpdate.Threads", 1, false), target->GetMapId(), target->GetInstanceId()));
        lines.push_back(Acore::StringFormat("Blood Presence: {}, its heal aura: {}", target->HasAura(BLOOD_PRESENCE),
            target->HasAura(BLOOD_PRESENCE_HEAL)));
        for (std::string const& line : LegendaryRunes::Diagnose(target))
            lines.push_back(line);
        for (std::string const& line : Firepit::Diagnose(target))
            lines.push_back(line);
        for (std::string const& line : lines)
        {
            handler->SendSysMessage(line);
            LOG_INFO("module", "mod-titan: titandiag: {}", line);
        }
        handler->SendSysMessage("|cffff7f2aSaved to the server's log for the admins.|r");
        return true;
    }

    static bool HandleRunes(ChatHandler* handler)
    {
        Player* target = handler->getSelectedPlayerOrSelf();
        if (!target || !target->IsClass(CLASS_DEATH_KNIGHT, CLASS_CONTEXT_ABILITY))
        {
            handler->SendErrorMessage("No runes: select a Hero.");
            return false;
        }
        static char const* const TYPES[] = { "Blood", "Unholy", "Frost", "Death" };
        for (uint8 i = 0; i < MAX_RUNES; ++i)
        {
            uint8 type = target->GetCurrentRune(i);
            handler->PSendSysMessage("Rune {}: {}, {} ms until ready (base {} ms)", i + 1,
                type < 4 ? TYPES[type] : "?", target->GetRuneCooldown(i), target->GetRuneBaseCooldown(i, true));
        }
        return true;
    }

    static bool HandleRuneOffer(ChatHandler* handler, Optional<uint32> level)
    {
        Player* target = handler->getSelectedPlayerOrSelf();
        if (!target || !Wildcard::IsHero(target))
        {
            handler->SendErrorMessage("Only a Hero is offered runes.", false);
            return false;
        }
        if (!RuneTiers::GrantOffer(target, uint8(std::min<uint32>(level.value_or(target->GetLevel()), 255))))
        {
            handler->SendErrorMessage("There is no rune to offer: the Hero knows no ability with runes left.", false);
            return false;
        }
        handler->PSendSysMessage("{} is offered a choice of runes.", target->GetName());
        return true;
    }

    static bool HandleDaytime(ChatHandler* handler, Optional<uint32> hour)
    {
        time_t now = GameTime::GetGameTime().count();
        time_t shown = now;
        if (hour)
        {
            if (*hour > 23)
            {
                handler->SendErrorMessage("An hour from 0 to 23.");
                return false;
            }
            tm local = Acore::Time::TimeBreakdown(now);
            shown = now - (local.tm_hour * 3600 + local.tm_min * 60 + local.tm_sec) + *hour * 3600;
        }
        // As at login (Player::SendInitialPacketsAfterAddToMap): the client lights the world by this time.
        WorldPacket data(SMSG_LOGIN_SETTIMESPEED, 4 + 4 + 4);
        data.AppendPackedTime(shown);
        data << float(0.01666667f);
        data << uint32(0);
        handler->GetSession()->SendPacket(&data);
        if (hour)
            handler->PSendSysMessage("Your time of day: {}:00 (only yours). .daytime puts it back.", *hour);
        else
            handler->SendSysMessage("Your time of day is the real time again.");
        return true;
    }

    // The client-to-server opcode the Emberforge Engine listens on for the Suite (the client itself never handles it).
    static constexpr uint16 SMSG_EMBERFORGE_EFFECT_SUITE = 0x51B;

    static bool HandleEffectSuite(ChatHandler* handler)
    {
        WorldSession* session = handler->GetSession();
        if (session->GetSecurity() < SEC_ADMINISTRATOR)
        {
            handler->SendErrorMessage("The Effect Suite is for Administrators.");
            return false;
        }
        WorldPacket data(SMSG_EMBERFORGE_EFFECT_SUITE, 0);
        session->SendPacket(&data);
        handler->SendSysMessage("Opening the Emberforge Effect Suite (it needs the Emberforge Engine: Lighting on in the "
            "launcher).");
        return true;
    }

    static bool HandleExperimentalLighting(ChatHandler* handler, Optional<bool> enable)
    {
        WorldSession* session = handler->GetSession();
        auto& accounts = EmberforgeExperimental::Accounts();
        bool on = enable ? *enable : !accounts.count(session->GetAccountId());
        if (on)
            accounts.try_emplace(session->GetAccountId());
        EmberforgeExperimental::Send(session, on);
        if (!on)
            accounts.erase(session->GetAccountId());
        handler->PSendSysMessage(on ? "Experimental lighting on (needs the Emberforge Engine: Lighting on in the "
            "launcher), with the zone's fog and weather. .efex weather <clear|fog|rain|snow|sand|storm> [1-100] "
            "previews a weather; .efex off puts the current look back."
            : "Experimental lighting off: the current look.");
        return true;
    }

    // .efex weather <clear|fog|rain|snow|sand|storm|zone> [1-100]: a weather previewed on your own client only.
    static bool HandleExperimentalWeather(ChatHandler* handler, std::string kind, Optional<uint32> intensity)
    {
        using namespace EmberforgeExperimental;
        static std::pair<char const*, uint8> const kinds[] = {
            { "clear", KIND_CLEAR }, { "fog", KIND_FOG }, { "rain", KIND_RAIN }, { "snow", KIND_SNOW },
            { "sand", KIND_SAND }, { "sandstorm", KIND_SAND }, { "storm", KIND_STORM }, { "zone", KIND_ZONE },
        };
        WorldSession* session = handler->GetSession();
        auto& accounts = Accounts();
        auto it = accounts.find(session->GetAccountId());
        if (it == accounts.end())
        {
            handler->SendSysMessage("Turn the experimental lighting on first (.efex).");
            return true;
        }
        std::transform(kind.begin(), kind.end(), kind.begin(), ::tolower);
        for (auto const& [name, value] : kinds)
        {
            if (kind != name)
                continue;
            it->second.kind = value;
            it->second.previewIntensity = uint8(std::clamp<uint32>(intensity.value_or(70), 1, 100) * 255 / 100);
            Send(session, true);
            if (value == KIND_ZONE)
                handler->SendSysMessage("Experimental weather: the zone's own again.");
            else
                handler->PSendSysMessage("Experimental weather preview: {} at {}% (your client only; .efex weather "
                    "zone follows the zone again).", name, std::clamp<uint32>(intensity.value_or(70), 1, 100));
            return true;
        }
        handler->SendSysMessage("Usage: .efex weather <clear|fog|rain|snow|sand|storm|zone> [1-100]");
        return true;
    }

    static bool HandleSpellIds(ChatHandler* handler, Optional<bool> enable)
    {
        Player* player = handler->GetSession()->GetPlayer();
        bool on = enable ? *enable : !Classless::ShowsSpellIds(player);
        Classless::SetShowSpellIds(player, on);
        handler->PSendSysMessage("Spell ids on tooltips: {}.", on ? "on" : "off");
        return true;
    }
};

// The Emberforge Engine's panel (Home in the game: the looks' sliders) is a Game Master's: as one logs in the server
// sends opcode 0x519 (a client-to-server opcode the client never handles; the engine listens for it). Players never
// get it: the engine keeps its looks as locked in, and Home does nothing.
// What weather each client is told (SMSG_WEATHER: uint32 state, float intensity, uint8 abrupt) and what time of day
// (SMSG_LOGIN_SETTIMESPEED), for the
// experimental lighting's weather (EmberforgeExperimental::SawWeather: a pair of bytes per account; only the
// accounts with .efex on are ever sent it).
class titan_engine_weather_seen : public ServerScript
{
public:
    titan_engine_weather_seen() : ServerScript("titan_engine_weather_seen", { SERVERHOOK_ON_PACKET_SENT }) { }

    void OnPacketSent(WorldSession* session, WorldPacket const& packet) override
    {
        if (session && packet.GetOpcode() == SMSG_LOGIN_SETTIMESPEED && packet.size() >= 4)
        {
            EmberforgeExperimental::SawTime(session->GetAccountId(), packet.read<uint32>(0));
            return;
        }
        if (!session || packet.GetOpcode() != SMSG_WEATHER || packet.size() < 8)
            return;
        uint32 state = packet.read<uint32>(0);
        float grade = packet.read<float>(4);
        EmberforgeExperimental::SawWeather(session->GetAccountId(), WeatherState(state), grade);
    }
};

// With the experimental lighting on, the zone's fog and weather follow the player (EmberforgeExperimental::Check).
class titan_engine_weather : public WorldScript
{
public:
    titan_engine_weather() : WorldScript("titan_engine_weather", { WORLDHOOK_ON_UPDATE }) { }

    void OnUpdate(uint32 diff) override
    {
        _timer += diff;
        if (_timer < 200)                                // five times a second: indoors and out turn quickly
            return;
        _timer = 0;
        EmberforgeExperimental::Check();
    }

private:
    uint32 _timer = 0;
};

class titan_engine_panel : public PlayerScript
{
public:
    titan_engine_panel() : PlayerScript("titan_engine_panel", { PLAYERHOOK_ON_LOGIN }) { }

    static constexpr uint16 SMSG_EMBERFORGE_ENGINE_PANEL = 0x519;

    void OnPlayerLogin(Player* player) override
    {
        WorldSession* session = player->GetSession();
        if (session->GetSecurity() < SEC_GAMEMASTER)
            return;
        WorldPacket data(SMSG_EMBERFORGE_ENGINE_PANEL, 0);
        session->SendPacket(&data);
        if (EmberforgeExperimental::Accounts().count(session->GetAccountId()))
            EmberforgeExperimental::Send(session, true);
    }
};

// The player's own Emberforge FX choices (the game's Interface Options tab, client-patch AddOns/Emberforge_FX): the
// add-on whispers them to the player themself in the addon language, prefix EFFX ("key=value" pairs apart by commas);
// the server sends them straight back on opcode 0x517 (a client-to-server move acknowledgement the client never
// handles; the Emberforge Engine listens for it: uint32 length, then the text) and drops the whisper. Only letters,
// digits and = . , _ - pass, 512 characters at most.
class titan_engine_prefs : public PlayerScript
{
public:
    titan_engine_prefs() : PlayerScript("titan_engine_prefs", { PLAYERHOOK_CAN_PLAYER_USE_PRIVATE_CHAT }) { }

    static constexpr uint16 SMSG_EMBERFORGE_ENGINE_PREFS = 0x517;
    static constexpr std::size_t PREFS_MOST = 512;

    bool OnPlayerCanUseChat(Player* player, uint32 /*type*/, uint32 language, std::string& msg,
        Player* receiver) override
    {
        static std::string const prefix = "EFFX\t";
        if (language != LANG_ADDON || receiver != player || msg.compare(0, prefix.size(), prefix) != 0)
            return true;
        std::string text;
        for (char c : msg.substr(prefix.size(), PREFS_MOST))
            if (std::isalnum(static_cast<unsigned char>(c)) || c == '=' || c == '.' || c == ',' || c == '_'
                || c == '-')
                text += c;
        WorldPacket data(SMSG_EMBERFORGE_ENGINE_PREFS, 4 + text.size());
        data << uint32(text.size());
        data.append(text.data(), text.size());
        player->GetSession()->SendPacket(&data);
        return false;
    }
};

// .teleport for players (.tele, .tel): only to the cities below, alive, out of combat and not in a battleground or
// arena. A Game Master's .teleport is the core's, every place in game_tele. A player's never reaches the core's command
// (not theirs to use: it stops at "no such command" before its handler), so the hook answers it and stops it there.
class titan_player_teleport : public AllCommandScript
{
public:
    titan_player_teleport() : AllCommandScript("titan_player_teleport", { ALLCOMMANDHOOK_ON_TRY_EXECUTE_COMMAND }) { }

    struct City
    {
        char const* Name;
        std::vector<char const*> Aliases;           // also matched whole, after the names' beginnings
        uint32 Map;
        float X, Y, Z, O;
    };

    // Where game_tele puts each (its rows Orgrimmar, Stormwind, Ironforge, ...).
    static std::vector<City> const& Cities()
    {
        static std::vector<City> const cities =
        {
            { "Orgrimmar", { "org", "orgri" }, 1, 1629.85f, -4373.64f, 31.5573f, 3.69762f },
            { "Thunder Bluff", { "tb" }, 1, -1277.37f, 124.804f, 131.287f, 5.22274f },
            { "Undercity", { "uc" }, 0, 1584.14f, 240.308f, -52.1534f, 0.041793f },
            { "Silvermoon", { "smc", "silvermoon city" }, 530, 9487.69f, -7279.2f, 14.2866f, 6.16478f },
            { "Stormwind", { "sw" }, 0, -8833.38f, 628.628f, 94.0066f, 1.06535f },
            { "Ironforge", { "if" }, 0, -4918.88f, -940.406f, 501.564f, 5.42347f },
            { "Darnassus", { "darn" }, 1, 9949.56f, 2284.21f, 1341.4f, 1.59587f },
            { "Exodar", { "the exodar" }, 530, -3965.7f, -11653.6f, -138.844f, 0.852154f },
            { "Shattrath", { "shatt", "shattrath city" }, 530, -1838.16f, 5301.79f, -12.428f, 5.9517f },
            { "Dalaran", { "dal", "dala" }, 571, 5807.98f, 588.487f, 660.94f, 1.66594f },
        };
        return cities;
    }

    // Lower case, letters and spaces only, spaces single.
    static std::string Plain(std::string_view text)
    {
        std::string plain;
        for (char c : text)
        {
            if (std::isalpha(static_cast<unsigned char>(c)))
                plain += char(std::tolower(static_cast<unsigned char>(c)));
            else if (c == ' ' && !plain.empty() && plain.back() != ' ')
                plain += ' ';
        }
        while (!plain.empty() && plain.back() == ' ')
            plain.pop_back();
        return plain;
    }

    // The city asked for: a name or alias whole, else the one name it begins (none if it begins several).
    static City const* Find(std::string const& asked)
    {
        if (asked.empty())
            return nullptr;
        for (City const& city : Cities())
        {
            if (Plain(city.Name) == asked)
                return &city;
            for (char const* alias : city.Aliases)
                if (asked == alias)
                    return &city;
        }
        City const* found = nullptr;
        for (City const& city : Cities())
            if (Plain(city.Name).compare(0, asked.size(), asked) == 0)
            {
                if (found)
                    return nullptr;
                found = &city;
            }
        return found;
    }

    static std::string CityList()
    {
        std::string list;
        for (City const& city : Cities())
            list += (list.empty() ? "" : ", ") + std::string(city.Name);
        return list;
    }

    bool OnTryExecuteCommand(ChatHandler& handler, std::string_view cmdStr) override
    {
        WorldSession* session = handler.GetSession();
        if (!session || session->GetSecurity() >= SEC_GAMEMASTER)
            return true;
        while (!cmdStr.empty() && cmdStr.front() == ' ')
            cmdStr.remove_prefix(1);
        std::size_t const space = cmdStr.find(' ');
        std::string const command = Plain(cmdStr.substr(0, space));
        static std::string const TELEPORT = "teleport";
        if (command.size() < 3 || TELEPORT.compare(0, command.size(), command) != 0)
            return true;
        std::string const asked = space == std::string_view::npos ? "" : Plain(cmdStr.substr(space + 1));

        City const* city = Find(asked);
        if (!city)
        {
            handler.SendSysMessage(asked.empty() ? "Usage: .teleport <city>" : "You can only teleport to a city.");
            handler.PSendSysMessage("Cities: {}.", CityList());
            return false;
        }
        Player* player = session->GetPlayer();
        if (!player->IsAlive())
            handler.SendSysMessage("You can't teleport while dead.");
        else if (player->IsInCombat())
            handler.SendSysMessage("You can't teleport in combat.");
        else if (player->InBattleground() || player->InArena() || player->GetMap()->IsBattlegroundOrArena())
            handler.SendSysMessage("You can't teleport from a battleground or arena.");
        else
        {
            if (player->IsInFlight())
            {
                player->GetMotionMaster()->MovementExpired();
                player->CleanupAfterTaxiFlight();
            }
            else
                player->SaveRecallPosition();
            player->TeleportTo(city->Map, city->X, city->Y, city->Z, city->O);
        }
        return false;
    }
};

void AddSC_titan_commands()
{
    new titan_commandscript();
    new titan_engine_panel();
    new titan_engine_weather();
    new titan_engine_weather_seen();
    new titan_engine_prefs();
    new titan_player_teleport();
}
