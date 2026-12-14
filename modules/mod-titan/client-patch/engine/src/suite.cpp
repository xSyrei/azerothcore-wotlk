// The Emberforge Effect Suite from the game: the server's .ees command (accounts of the highest clearance only) sends
// opcode 0x51B (another client-to-server opcode the client never handles), and the engine opens the Suite: it runs
// the launcher (its path in <game>\Emberforge\launcher.path, written by the launcher) with --ees. The launcher, one
// at a time, opens its Suite window, which reads this game's own files and keeps effects in <game>\Emberforge\Effects.
// Set up with the spell modifiers' handler (spellmods.cpp: same connection, same Wow.exe 3.3.5a (12340) check).
#include <shellapi.h>

namespace
{
    constexpr uint32_t SUITE_OPCODE = 0x51B;
    // As a Game Master logs in the server sends opcode 0x519 (another client-to-server opcode the client never
    // handles): the engine's panel (Home) is theirs. Players never get it: Home does nothing, the looks stay locked.
    constexpr uint32_t GM_OPCODE = 0x519;
    bool g_gameMaster = false;
    // The player's own choices (the game's Emberforge FX tab, Interface Options): the add-on whispers them to the
    // server, which sends them back on opcode 0x517 (a client-to-server move acknowledgement the client never
    // handles): uint32 length, then that many bytes of text, "key=value" pairs apart by commas.
    constexpr uint32_t PREFS_OPCODE = 0x517;
    Suite::Prefs g_prefs;
    uint32_t g_prefsVersion = 0;
    // A Game Master's .efex (emberforgeexperimental): the experimental lighting on or off, on opcode 0x513 (a
    // client-to-server opcode the client never handles). Sent again by the server as they log in, and whenever the
    // zone or its weather changes: uint8 on, uint8 weather (Suite::WeatherKind), uint8 intensity (0-255), uint32 zone,
    // uint8 fog red, green, blue, how much the haze takes that colour (0-255), its thickness (x the day's haze,
    // 50 = 1), how low it hangs (yards), its wisps (0-255), indoors (0/1: an instance, under a roof,
    // a cave), uint16 the client's time of day in minutes (the engine's own clock runs on from it).
    // src/titan_commands.cpp, EmberforgeExperimental.
    constexpr uint32_t EXPERIMENTAL_OPCODE = 0x513;
    bool g_experimental = false;
    Suite::Weather g_weather;

    int __cdecl OnExperimental(void * /*param*/, uint32_t /*opcode*/, uint32_t /*time*/, void *message)
    {
        auto get8 = reinterpret_cast<GetU8>(GET_U8);
        auto get32 = reinterpret_cast<GetU32>(GET_U32);
        uint8_t on = 0, kind = 0, intensity = 0, bytes[10] = {};
        uint32_t zone = 0;
        get8(message, &on);
        get8(message, &kind);
        get8(message, &intensity);
        get32(message, &zone);
        for (uint8_t &b : bytes)
            get8(message, &b);
        if ((on != 0) != g_experimental)
            Log("experimental lighting: %s (the server's .efex)", on ? "on" : "off");
        g_experimental = on != 0;
        Suite::Weather w;
        w.kind = kind <= Suite::WEATHER_STORM ? kind : Suite::WEATHER_CLEAR;
        w.intensity = intensity / 255.0f;
        w.zone = zone;
        for (int i = 0; i < 3; ++i)
            w.fog[i] = bytes[i] / 255.0f;
        w.fogTint = bytes[3] / 255.0f;
        w.fogDensity = bytes[4] / 50.0f;
        w.fogHeight = bytes[5] > 0 ? float(bytes[5]) : 25.0f;
        w.fogMist = bytes[6] / 255.0f;
        w.indoors = bytes[7] != 0;
        int minute = bytes[8] | (bytes[9] << 8);
        if (minute < 1440)
        {
            w.minuteOfDay = minute;
            w.minuteAt = GetTickCount();
        }
        if (on && w.indoors != g_weather.indoors)
            Log("experimental lighting: %s", w.indoors ? "indoors" : "outdoors");
        if (on && (w.zone != g_weather.zone || w.kind != g_weather.kind))
            Log("experimental weather: zone %u, weather %u at %.2f", w.zone, unsigned(w.kind), w.intensity);
        g_weather = w;
        return 1;
    }

    int __cdecl OnPrefs(void * /*param*/, uint32_t /*opcode*/, uint32_t /*time*/, void *message)
    {
        auto get8 = reinterpret_cast<GetU8>(GET_U8);
        auto get32 = reinterpret_cast<GetU32>(GET_U32);
        uint32_t length = 0;
        get32(message, &length);
        if (length > 1024)
            return 1;
        std::string text(length, '\0');
        for (uint32_t i = 0; i < length; ++i)
            get8(message, reinterpret_cast<uint8_t *>(&text[i]));
        Suite::Prefs prefs;
        size_t at = 0;
        while (at < text.size())
        {
            size_t end = text.find(',', at);
            if (end == std::string::npos)
                end = text.size();
            std::string pair = text.substr(at, end - at);
            at = end + 1;
            size_t equals = pair.find('=');
            if (equals == std::string::npos)
                continue;
            std::string key = pair.substr(0, equals);
            float value = static_cast<float>(atof(pair.c_str() + equals + 1));
            float clamped = value < 0.0f ? 0.0f : value > 2.0f ? 2.0f : value;
            if (key == "engine") prefs.engine = value != 0.0f;
            else if (key == "water") prefs.water = value != 0.0f;
            else if (key == "atmosphere") prefs.atmosphere = value != 0.0f;
            else if (key == "lamps") prefs.lamps = value != 0.0f;
            else if (key == "waves") prefs.waves = clamped;
            else if (key == "rings") prefs.rings = clamped;
            else if (key == "bloom") prefs.bloom = clamped;
            else if (key == "haze") prefs.haze = clamped;
            else if (key == "night") prefs.night = clamped;
            else if (key == "light") prefs.light = clamped;
            else if (key == "grade") prefs.grade = clamped;
            else if (key == "vignette") prefs.vignette = clamped;
            else if (key == "ao") prefs.ao = clamped;
        }
        g_prefs = prefs;
        ++g_prefsVersion;
        return 1;
    }

    int __cdecl OnGameMaster(void * /*param*/, uint32_t /*opcode*/, uint32_t /*time*/, void * /*message*/)
    {
        if (!g_gameMaster)
            Log("game master: the server says so");
        g_gameMaster = true;
        return 1;
    }

    std::wstring Widen(std::string const &text)
    {
        int n = MultiByteToWideChar(CP_UTF8, 0, text.c_str(), int(text.size()), nullptr, 0);
        std::wstring out(n > 0 ? n : 0, L'\0');
        if (n > 0)
            MultiByteToWideChar(CP_UTF8, 0, text.c_str(), int(text.size()), &out[0], n);
        return out;
    }

    int __cdecl OnOpenSuite(void * /*param*/, uint32_t /*opcode*/, uint32_t /*time*/, void * /*message*/)
    {
        static DWORD last = 0;
        DWORD now = GetTickCount();
        if (last && now - last < 3000)
            return 1;                                       // one window, however often it is asked
        last = now;
        std::string launcher;
        if (FILE *file = fopen((GameFolder() + "Emberforge\\launcher.path").c_str(), "rb"))
        {
            char buffer[1024] = {};
            size_t n = fread(buffer, 1, sizeof(buffer) - 1, file);
            fclose(file);
            launcher.assign(buffer, n);
            while (!launcher.empty() && (launcher.back() == '\r' || launcher.back() == '\n' || launcher.back() == ' '))
                launcher.pop_back();
        }
        if (launcher.empty())
        {
            Log("effect suite: no Emberforge\\launcher.path (start the game from the launcher once)");
            return 1;
        }
        auto result = reinterpret_cast<intptr_t>(ShellExecuteW(nullptr, L"open", Widen(launcher).c_str(), L"--ees",
                                                               nullptr, SW_SHOWNORMAL));
        Log("effect suite: launcher started (%d)", int(result));
        return 1;
    }
}

namespace Suite
{
    // Each frame, before the spell modifiers' keeper runs: the Suite's opcodes handed to it, once.
    void Tick()
    {
        static bool kept = false;
        if (kept || !g_installed)
            return;
        kept = true;
        Keep(SUITE_OPCODE, &OnOpenSuite);
        Keep(GM_OPCODE, &OnGameMaster);
        Keep(PREFS_OPCODE, &OnPrefs);
        Keep(EXPERIMENTAL_OPCODE, &OnExperimental);
    }

    bool Experimental()
    {
        return g_experimental && g_gameMaster;
    }

    Weather const &CurrentWeather()
    {
        return g_weather;
    }

    bool GameMaster()
    {
        return g_gameMaster;
    }

    Prefs const &Preferences()
    {
        return g_prefs;
    }

    uint32_t PrefsVersion()
    {
        return g_prefsVersion;
    }
}
