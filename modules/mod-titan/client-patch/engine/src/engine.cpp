// Emberforge Engine: Project Emberforge's own lighting engine for the WoW 3.3.5a client.
//
// It is the game's d3d9.dll: it loads Windows' real one, hands the game a device of its own that passes every call on,
// and so sees all the game draws. The game makes a "pure" device (it answers no questions about its state), so the
// engine keeps its own copy of everything the game sets: render targets, depth, render states, shaders (fingerprinted
// when created), textures, shader constants (the camera), the viewport.
//
// Home opens its panel: what it sees each frame, every look on a slider (kept in Emberforge.ini in the game's folder),
// and "Capture one frame", which writes every draw of the next frame to Emberforge_capture.txt.
//
// The water: the game's depth buffer is swapped for one that can be read (INTZ); at the frame's first water draw the
// engine copies the scene drawn so far and turns the depth into distances (src/distance.hlsl), then draws the water
// with its own shader (src/water.hlsl) in place of the game's.

#include <windows.h>
#include <initguid.h>   // defines the interface IDs d3d9.h declares
#include <d3d9.h>

#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include <imgui.h>
#include <backends/imgui_impl_dx9.h>
#include <backends/imgui_impl_win32.h>

#include "forward.h"
#include "known_shaders.h"
#include "shaders.h"
#include "macros.h"
#include "spellmods.h"
namespace Suite
{
    void Tick();
    bool GameMaster();
    bool Experimental();                    // a Game Master's .efex: the experimental lighting (opcode 0x513)
    // A player's own choices for the looks (the game's Emberforge FX options tab; through the server, opcode 0x517:
    // suite.cpp): toggles and strengths over the looks locked in (1: as locked in). A Game Master's panel ignores
    // them: theirs is the locked look itself.
    struct Prefs
    {
        bool engine = true, water = true, atmosphere = true, lamps = true;
        float waves = 1.0f, rings = 1.0f, bloom = 1.0f, haze = 1.0f, night = 1.0f, light = 1.0f, grade = 1.0f,
              vignette = 1.0f, ao = 1.0f;
    };
    Prefs const &Preferences();
    uint32_t PrefsVersion();                // grows each time the player's choices change
    // With .efex on, the server's word on the zone's fog and the weather (opcode 0x513; suite.cpp).
    enum WeatherKind : uint8_t { WEATHER_CLEAR = 0, WEATHER_FOG, WEATHER_RAIN, WEATHER_SNOW, WEATHER_SAND,
                                 WEATHER_STORM };
    struct Weather
    {
        uint8_t kind = WEATHER_CLEAR;
        float intensity = 0.0f;             // 0-1
        uint32_t zone = 0;
        float fog[3] = {1.0f, 1.0f, 1.0f};  // the zone's fog colour
        float fogTint = 0.0f;               // how much the haze takes it
        float fogDensity = 1.0f;            // x the day's haze
        float fogHeight = 25.0f;            // yards over which it thins
        float fogMist = 0.35f;              // its drifting wisps
        bool indoors = false;               // an instance, under a roof, a cave: no night from the haze
        int minuteOfDay = -1;               // the client's time of day as sent (-1: not yet)
        uint32_t minuteAt = 0;              // GetTickCount() as it came
    };
    Weather const &CurrentWeather();
}

extern IMGUI_IMPL_API LRESULT ImGui_ImplWin32_WndProcHandler(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam);

#define EMBERFORGE_ENGINE_VERSION "0.40"

namespace
{
    // ---- Windows' real d3d9.dll ----

    HMODULE RealModule()
    {
        static HMODULE module = [] {
            char path[MAX_PATH] = {};
            GetSystemDirectoryA(path, MAX_PATH);   // SysWOW64 for the 32-bit game on 64-bit Windows
            strcat(path, "\\d3d9.dll");
            return LoadLibraryA(path);
        }();
        return module;
    }

    template <typename F>
    F Real(const char *name)
    {
        HMODULE module = RealModule();
        return module ? reinterpret_cast<F>(reinterpret_cast<void *>(GetProcAddress(module, name))) : nullptr;
    }

    std::string GameFolder()
    {
        char path[MAX_PATH] = {};
        GetModuleFileNameA(nullptr, path, MAX_PATH);
        std::string folder = path;
        size_t slash = folder.find_last_of("\\/");
        return slash == std::string::npos ? std::string() : folder.substr(0, slash + 1);
    }

    void Log(const char *format, ...)
    {
        // Appended to: the game loads and unloads d3d9.dll more than once (one log per game start: see DllMain).
        static FILE *file = fopen((GameFolder() + "Emberforge.log").c_str(), "a");
        if (!file)
            return;
        va_list args;
        va_start(args, format);
        vfprintf(file, format, args);
        va_end(args);
        fputc('\n', file);
        fflush(file);
    }

    uint32_t Fnv(const void *data, size_t size);
}

// Every call the game makes on its IDirect3D9 (few, at start-up), with what it returned.
void EngineTrace(const char *call, unsigned long result)
{
    Log("  %s -> %08lx", call, result);
}

namespace
{
    uint32_t Fnv(const void *data, size_t size)
    {
        const uint8_t *bytes = static_cast<const uint8_t *>(data);
        uint32_t hash = 2166136261u;
        for (size_t i = 0; i < size; ++i)
            hash = (hash ^ bytes[i]) * 16777619u;
        return hash;
    }

    // A shader's bytecode length: tokens up to and including the end token (0x0000FFFF), skipping comments' contents.
    size_t BytecodeSize(const DWORD *code)
    {
        size_t i = 1;                                   // the version token
        while (code[i] != 0x0000FFFF)
        {
            DWORD token = code[i];
            if ((token & 0xFFFF) == 0xFFFE)             // a comment: its length in bits 16-30
                i += 1 + ((token >> 16) & 0x7FFF);
            else
                ++i;
            if (i > (1u << 20))                         // never runs away on bad data
                return 0;
        }
        return (i + 1) * sizeof(DWORD);
    }

    // The game's water pixel shader, by what it declares (whatever its exact bytecode, Blizzard's or a patch's): a
    // ps_3_0 shader with cube maps in s0 and s1 (refraction and sky), 2D maps in s2-s5, and the fog as an input.
    bool LooksLikeWater(const DWORD *code)
    {
        if (!code || code[0] != 0xFFFF0300)
            return false;
        int cubes = 0, maps = 0;
        bool fog = false;
        for (size_t i = 1; code[i] != 0x0000FFFF && i < (1u << 20);)
        {
            DWORD token = code[i];
            DWORD op = token & 0xFFFF;
            if (op == 0xFFFE)
            {
                i += 1 + ((token >> 16) & 0x7FFF);
                continue;
            }
            if (op == 31)                                            // dcl: its kind, then the register
            {
                DWORD kind = code[i + 1], reg = code[i + 2];
                DWORD type = ((reg >> 28) & 7) | ((reg >> 8) & 0x18), number = reg & 0x7FF;
                if (type == 10 && ((kind >> 27) & 0xF) == 3 && number <= 1)
                    ++cubes;
                else if (type == 10 && ((kind >> 27) & 0xF) == 2 && number >= 2 && number <= 5)
                    ++maps;
                else if (type == 1 && (kind & 0x1F) == 11)
                    fog = true;
            }
            i += 1 + ((token >> 24) & 0xF);
        }
        return cubes == 2 && maps == 4 && fog;
    }

    const D3DFORMAT kIntz = static_cast<D3DFORMAT>(MAKEFOURCC('I', 'N', 'T', 'Z'));

    double Seconds()
    {
        static LARGE_INTEGER frequency = [] {
            LARGE_INTEGER f;
            QueryPerformanceFrequency(&f);
            return f;
        }();
        LARGE_INTEGER now;
        QueryPerformanceCounter(&now);
        return static_cast<double>(now.QuadPart) / static_cast<double>(frequency.QuadPart);
    }

    // ---- The looks, on the panel's sliders, kept in Emberforge.ini ----

    struct Settings
    {
        bool water = true, waterCity = true, waterShow = false;
        // The defaults: the look locked in for everyone (tuned in game; only a Game Master's panel changes it).
        float tint[3] = {0.0f, 0.1333f, 0.4118f};
        float tintAmount = 1.0f;
        float hue = 1.5359f, saturation = 1.716f, brightness = 0.188f, murk = 0.10f;
        float waveSize = 20.0f, waveHeight = 0.48f, waveSpeed = 0.264f, wind = 0.9948f;
        float spread = 0.176f, ripples = 0.0f, detail = 0.211f, detailSize = 10.7f;
        float reflectDown = 0.217f, reflectGlance = 0.9f, reflectBrightness = 0.9f, distortion = 1.0f;
        float skyBrightness = 2.2f, sparkle = 0.397f, sparkleSize = 0.093f;
        float sunAzimuth = 6.2134f, sunHeight = 0.4712f;
        float shading = 1.0f, refraction = 3.0f, opacity = 0.85f;
        // Shallow water: how much the water tints the bottom seen through it (a pool a foot deep still reads as
        // water, not as the sunlit ground under it), and the least of its reflection there.
        float shallows = 0.333f;
        // Rings where the water meets what stands in it (rocks, shores, a Hero's legs): how bright, how far apart
        // (yards), how fast they drift out, how far they reach (yards).
        float rings = 1.0f, ringSpacing = 1.02f, ringSpeed = 0.843f, ringReach = 1.0f;
        // The atmosphere: the whole world's light, haze and colour (src/atmosphere.hlsl), alike in every direction
        // (nothing follows the sun or the moon). Its keys are new (atmosphere_*), so an older Emberforge.ini's
        // light-shaft settings are left behind.
        // On: the look locked in for everyone (only a Game Master's panel changes it).
        bool atmosphere = true, nightAuto = true, hazeOwn = false;
        float show = 0.0f;                                     // 0 all, 1 bloom, 2 haze, 3 night, 4 spill
        // Bloom: what shines brighter than the threshold (lower by night, so lamps and windows stand out).
        float bloom = 1.0f, bloomThreshold = 0.7f, bloomNightThreshold = 0.42f, bloomKnee = 0.2f;
        float bloomSky = 0.12f, bloomColour = 1.25f, bloomReach = 0.9f;
        // Night: by the brightness of the game's haze colour (set by zone and hour): day above nightFrom, full night
        // below nightTo. The dark gets darker and colder; what is brighter than keepTo keeps its light.
        float nightForce = 0.0f, nightFrom = 0.32f, nightTo = 0.12f, nightDark = 0.68f, keepFrom = 0.3f,
              keepTo = 0.7f, nightDesaturate = 0.55f;
        float nightBlue[3] = {0.62f, 0.76f, 1.0f};
        // The same mood by day, milder: the shade darker and cool, what the sun lights kept bright and warm.
        float dayDark = 0.7f, dayKeepFrom = 0.32f, dayKeepTo = 0.78f, dayDesaturate = 0.12f;
        float dayShade[3] = {0.86f, 0.93f, 1.06f};
        // The scene's own lamps (everything that shines on screen: lamps, windows, fire, spells) lighting what is
        // about them in 3D: past a threshold (lower by night) and standing out from what is about them, within a
        // reach. Its keys, the spill's and the night bloom's were renamed when they were calmed (engine 0.23), so
        // an Emberforge.ini that saved the old, glaring values does not bring them back.
        bool lamps = true;
        float lampStrength = 1.0f, lampReach = 10.0f, lampStep = 1.0f, lampThreshold = 0.92f,
              lampNightThreshold = 0.6f;
        // The lights by night: their spill on the ground and walls around them, their halos in the haze.
        float spill = 0.6f, halos = 0.6f, hazeNightLight = 0.45f;
        // Haze: subtle by day (colours nearby kept), in the game's colour.
        float hazeDensity = 0.25f, hazeStart = 20.0f, hazeFalloff = 0.03f, hazeMost = 0.6f, hazeBelow = 0.0f;
        // By day its own: thick, starting close, the air lit (the night's above; mixed by the night amount).
        float dayHazeDensity = 0.75f, dayHazeStart = 8.0f, dayHazeFalloff = 0.018f, dayHazeMost = 0.82f,
              dayHazeGlow = 1.3f;
        float hazeColour[3] = {0.55f, 0.62f, 0.7f};
        float mist = 0.0f, mistSize = 59.0f, mistSpeed = 0.0f;
        // The colour grade: a warm day, a cool night.
        float dayTint[3] = {1.0f, 0.95f, 0.86f}, nightTint[3] = {0.72f, 0.84f, 1.0f};
        float gradeTint = 0.35f, gradeSaturation = 1.15f, contrast = 1.1f, vignette = 0.25f, exposure = 1.0f,
              shoulder = 0.82f;
        // Point lights (street lamps once the engine knows them; the test light ahead of the camera): how strongly
        // they light the surfaces about them and glow in the air, how far they reach, how much they show by day.
        bool lights = true, testLight = false;
        float lightStrength = 1.4f, lightGlow = 0.8f, lightReach = 12.0f, lightsByDay = 0.15f;
        float lightColour[3] = {1.0f, 0.7f, 0.38f};
        // Ambient occlusion (soft contact shadows from the depth); by day warm highlights, cool shadows, and the air
        // a little brighter (sunlit).
        bool compare = false;
        // The game's anti-aliasing (multisampling) kept: its depth then cannot be read, and the water and the
        // atmosphere cannot run. Off by default: the engine draws without it (see PlainSamples).
        bool keepAntialiasing = false;
        float ao = 0.65f, aoRadius = 2.5f, aoNight = 0.4f, warmth = 0.08f, coolness = 0.08f, dayAir = 0.35f;
        // The experimental lighting (a Game Master's .efex; keys experimental_*): what follows the sun, found on
        // screen as the sky's hottest spot. Its shafts through the gaps against the sky (strength, how far toward
        // the sun each pixel looks, the sky's threshold, the decay per step, colour); the light scattered toward it
        // (strength, how wide, colour); how quickly the sun's place follows the camera, how slowly it fades.
        // Over the look locked in: vibrance, a filmic curve, a warmer day, low drifting ground fog.
        float expShafts = 0.9f, expShaftReach = 0.85f, expShaftThreshold = 0.3f, expShaftDecay = 0.965f;
        float expShaftColour[3] = {1.0f, 0.88f, 0.66f};
        float expScatter = 0.7f, expScatterWidth = 1.0f;
        float expScatterColour[3] = {1.0f, 0.74f, 0.45f};
        float expFollow = 0.35f, expFade = 0.08f;
        float expVibrance = 0.35f, expFilmic = 0.4f, expWarmth = 0.15f, expCoolness = 0.1f;
        float expDayTint[3] = {1.0f, 0.92f, 0.78f};
        float expTint = 0.4f, expMist = 0.35f, expMistSpeed = 0.4f, expGroundFog = 1.3f, expFogFalloff = 0.04f;
        // With it, the zone's fog (its colour, thickness, how low it hangs, its wisps: the server's table) and the
        // weather (keys weather_*): each a strength over what the server says (1: as tuned).
        float zoneFog = 1.0f;                                  // how much the zone's fog replaces the plain haze
        float wxFog = 1.0f, wxWet = 1.0f, wxPuddles = 1.0f, wxRainStreaks = 0.6f, wxSnowCover = 1.0f,
              wxSand = 1.0f, wxLightning = 1.0f, wxOvercast = 1.0f;
        float wxSandColour[3] = {0.84f, 0.64f, 0.42f};
        // Indoors (dungeons, caves, under a roof; the server says): the game's dark haze there is no night, so the
        // night's darkening is off, the haze thinner, and the dark lifted (a curve on the brightness: the shadows
        // opened, the lights kept).
        float indoorLift = 0.4f, indoorHaze = 0.3f, indoorExposure = 1.1f;

        struct Entry
        {
            const char *name;
            float *number;
            bool *flag;
        };

        template <typename F>
        void Each(F f)
        {
            const Entry entries[] = {
                {"water", nullptr, &water}, {"water_city", nullptr, &waterCity},
                {"water_tint_r", &tint[0]}, {"water_tint_g", &tint[1]}, {"water_tint_b", &tint[2]},
                {"water_tint_amount", &tintAmount}, {"water_hue", &hue}, {"water_saturation", &saturation},
                {"water_brightness", &brightness}, {"water_murk", &murk}, {"wave_size", &waveSize},
                {"wave_height", &waveHeight}, {"wave_speed", &waveSpeed}, {"wave_wind", &wind},
                {"wave_spread", &spread}, {"wave_ripples", &ripples}, {"wave_detail", &detail},
                {"wave_detail_size", &detailSize}, {"reflect_down", &reflectDown},
                {"reflect_glance", &reflectGlance}, {"reflect_brightness", &reflectBrightness},
                {"reflect_distortion", &distortion}, {"sky_brightness", &skyBrightness}, {"sparkle", &sparkle},
                {"sparkle_size", &sparkleSize}, {"sun_azimuth", &sunAzimuth}, {"sun_height", &sunHeight},
                {"wave_shading", &shading}, {"refraction", &refraction},
                {"opacity", &opacity}, {"water_shallows", &shallows}, {"water_rings", &rings},
                {"water_ring_spacing", &ringSpacing}, {"water_ring_speed", &ringSpeed},
                {"water_ring_reach", &ringReach}, {"atmosphere_paused", nullptr, &atmosphere},
                {"atmosphere_bloom", &bloom}, {"atmosphere_bloom_threshold", &bloomThreshold},
                {"atmosphere_bloom_threshold_night", &bloomNightThreshold}, {"atmosphere_bloom_knee", &bloomKnee},
                {"atmosphere_bloom_sky", &bloomSky}, {"atmosphere_bloom_colour", &bloomColour},
                {"atmosphere_bloom_reach", &bloomReach}, {"atmosphere_night_auto", nullptr, &nightAuto},
                {"atmosphere_night_force", &nightForce}, {"atmosphere_night_from", &nightFrom},
                {"atmosphere_night_to", &nightTo}, {"atmosphere_night_dark", &nightDark},
                {"atmosphere_keep_from", &keepFrom}, {"atmosphere_keep_to", &keepTo},
                {"atmosphere_night_desaturate", &nightDesaturate}, {"atmosphere_night_blue_r", &nightBlue[0]},
                {"atmosphere_night_blue_g", &nightBlue[1]}, {"atmosphere_night_blue_b", &nightBlue[2]},
                {"atmosphere_day_dark", &dayDark}, {"atmosphere_day_keep_from", &dayKeepFrom},
                {"atmosphere_day_keep_to", &dayKeepTo}, {"atmosphere_day_desaturate", &dayDesaturate},
                {"atmosphere_day_shade_r", &dayShade[0]}, {"atmosphere_day_shade_g", &dayShade[1]},
                {"atmosphere_day_shade_b", &dayShade[2]}, {"lamps", nullptr, &lamps},
                {"atmosphere_lamp_strength", &lampStrength}, {"lamp_reach", &lampReach}, {"lamp_step", &lampStep},
                {"atmosphere_lamp_threshold", &lampThreshold},
                {"atmosphere_lamp_threshold_night", &lampNightThreshold}, {"atmosphere_spill_light", &spill},
                {"atmosphere_halos", &halos},
                {"atmosphere_haze_night_light", &hazeNightLight}, {"atmosphere_haze_density", &hazeDensity},
                {"atmosphere_haze_start", &hazeStart}, {"atmosphere_haze_falloff", &hazeFalloff},
                {"atmosphere_haze_most", &hazeMost}, {"atmosphere_haze_below", &hazeBelow},
                {"atmosphere_day_haze_density", &dayHazeDensity}, {"atmosphere_day_haze_start", &dayHazeStart},
                {"atmosphere_day_haze_falloff", &dayHazeFalloff}, {"atmosphere_day_haze_most", &dayHazeMost},
                {"atmosphere_day_haze_glow", &dayHazeGlow},
                {"atmosphere_haze_own", nullptr, &hazeOwn}, {"atmosphere_haze_r", &hazeColour[0]},
                {"atmosphere_haze_g", &hazeColour[1]}, {"atmosphere_haze_b", &hazeColour[2]},
                {"atmosphere_mist", &mist}, {"atmosphere_mist_size", &mistSize},
                {"atmosphere_mist_speed", &mistSpeed}, {"atmosphere_day_tint_r", &dayTint[0]},
                {"atmosphere_day_tint_g", &dayTint[1]}, {"atmosphere_day_tint_b", &dayTint[2]},
                {"atmosphere_night_tint_r", &nightTint[0]}, {"atmosphere_night_tint_g", &nightTint[1]},
                {"atmosphere_night_tint_b", &nightTint[2]}, {"atmosphere_tint", &gradeTint},
                {"atmosphere_saturation", &gradeSaturation}, {"atmosphere_contrast", &contrast},
                {"atmosphere_vignette", &vignette}, {"atmosphere_exposure", &exposure},
                {"atmosphere_shoulder", &shoulder}, {"lights", nullptr, &lights},
                {"light_strength", &lightStrength}, {"light_glow", &lightGlow}, {"light_reach", &lightReach},
                {"lights_by_day", &lightsByDay}, {"light_colour_r", &lightColour[0]},
                {"light_colour_g", &lightColour[1]}, {"light_colour_b", &lightColour[2]},
                {"atmosphere_ao", &ao}, {"atmosphere_ao_radius", &aoRadius}, {"atmosphere_ao_night", &aoNight},
                {"atmosphere_warmth", &warmth}, {"atmosphere_coolness", &coolness},
                {"atmosphere_day_air", &dayAir}, {"keep_antialiasing", nullptr, &keepAntialiasing},
                {"experimental_shafts", &expShafts}, {"experimental_shaft_reach", &expShaftReach},
                {"experimental_shaft_threshold", &expShaftThreshold}, {"experimental_shaft_decay", &expShaftDecay},
                {"experimental_shaft_r", &expShaftColour[0]}, {"experimental_shaft_g", &expShaftColour[1]},
                {"experimental_shaft_b", &expShaftColour[2]}, {"experimental_scatter", &expScatter},
                {"experimental_scatter_width", &expScatterWidth}, {"experimental_scatter_r", &expScatterColour[0]},
                {"experimental_scatter_g", &expScatterColour[1]}, {"experimental_scatter_b", &expScatterColour[2]},
                {"experimental_follow", &expFollow}, {"experimental_fade", &expFade},
                {"experimental_vibrance", &expVibrance}, {"experimental_filmic", &expFilmic},
                {"experimental_warmth", &expWarmth}, {"experimental_coolness", &expCoolness},
                {"experimental_day_tint_r", &expDayTint[0]}, {"experimental_day_tint_g", &expDayTint[1]},
                {"experimental_day_tint_b", &expDayTint[2]}, {"experimental_tint", &expTint},
                {"experimental_mist", &expMist}, {"experimental_mist_speed", &expMistSpeed},
                {"experimental_ground_fog", &expGroundFog}, {"experimental_fog_falloff", &expFogFalloff},
                {"experimental_zone_fog", &zoneFog}, {"weather_fog", &wxFog}, {"weather_wet", &wxWet},
                {"weather_puddles", &wxPuddles}, {"weather_rain_streaks", &wxRainStreaks},
                {"weather_snow_cover", &wxSnowCover}, {"weather_sand", &wxSand},
                {"weather_lightning", &wxLightning}, {"weather_overcast", &wxOvercast},
                {"weather_sand_r", &wxSandColour[0]}, {"weather_sand_g", &wxSandColour[1]},
                {"weather_sand_b", &wxSandColour[2]}, {"indoor_lift", &indoorLift},
                {"indoor_haze", &indoorHaze}, {"indoor_exposure", &indoorExposure},
            };
            for (const Entry &e : entries)
                f(e);
        }

        static std::string Path()
        {
            return GameFolder() + "Emberforge.ini";
        }

        void Load()
        {
            FILE *file = fopen(Path().c_str(), "r");
            if (!file)
                return;
            char line[256];
            while (fgets(line, sizeof(line), file))
            {
                char *equals = strchr(line, '=');
                if (!equals)
                    continue;
                *equals = 0;
                float value = static_cast<float>(atof(equals + 1));
                Each([&](const Entry &e) {
                    if (strcmp(e.name, line) != 0)
                        return;
                    if (e.number)
                        *e.number = value;
                    else
                        *e.flag = value != 0.0f;
                });
            }
            fclose(file);
        }

        bool Save()
        {
            FILE *file = fopen(Path().c_str(), "w");
            if (!file)
                return false;
            fprintf(file, "; Emberforge Engine settings (the panel's Save writes them; Home opens the panel)\n");
            Each([&](const Entry &e) {
                fprintf(file, "%s=%g\n", e.name, e.number ? *e.number : (*e.flag ? 1.0 : 0.0));
            });
            fclose(file);
            return true;
        }
    };

    // The game's multisampling turned off before its device is made or reset (unless the panel keeps it): a
    // multisampled depth buffer cannot be read in Direct3D 9, so with it on (8x is common on AMD cards) the water's
    // depth and the whole atmosphere were off ("readable depth off (anti-aliasing)" in Emberforge.log).
    void PlainSamples(D3DPRESENT_PARAMETERS *params)
    {
        if (!params || params->MultiSampleType == D3DMULTISAMPLE_NONE)
            return;
        Settings settings;
        settings.Load();
        if (settings.keepAntialiasing)
            return;
        Log("the game's anti-aliasing (%u samples) turned off: the engine reads the depth",
            static_cast<unsigned>(params->MultiSampleType));
        params->MultiSampleType = D3DMULTISAMPLE_NONE;
        params->MultiSampleQuality = 0;
    }

    // ---- The device the game gets ----

    constexpr int kVertexConstants = 256, kPixelConstants = 64, kRenderStates = 256, kStages = 8;
    constexpr int kSamplers = 16, kSamplerStates = 14;
    constexpr DWORD kPassStages = 7;                          // the stages an engine pass binds (and puts back)
    constexpr UINT kPassConstants = 39;                       // the pixel constants it sets (c0-c38)
    constexpr int kLights = 8;                                // point lights a frame (src/atmosphere.hlsl)
    constexpr float kLampGain = 9.0f;                         // the scene's lamps' light, as gathered (calibrated)
    constexpr UINT kWaterConstants = 12, kWaterConstantCount = 18;   // the water shader's c12-c29 (src/water.hlsl)
    // Render states an engine pass turns off (and puts back after).
    const D3DRENDERSTATETYPE kPassStates[] = {
        D3DRS_ZENABLE, D3DRS_ZWRITEENABLE, D3DRS_ALPHABLENDENABLE, D3DRS_ALPHATESTENABLE, D3DRS_STENCILENABLE,
        D3DRS_SCISSORTESTENABLE, D3DRS_FOGENABLE, D3DRS_SRGBWRITEENABLE, D3DRS_CLIPPLANEENABLE,
        D3DRS_SEPARATEALPHABLENDENABLE,
    };

    // How many of count registers from start fit below limit.
    UINT Clamp(UINT start, UINT count, int limit)
    {
        return start + count > static_cast<UINT>(limit) ? limit - start : count;
    }

    class Device;
    Device *g_device = nullptr;
    WNDPROC g_gameWndProc = nullptr;
    bool g_panel = false;

    LRESULT CALLBACK PanelWndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam)
    {
        // Home belongs to the engine (read in Present): the game does not see it.
        if ((msg == WM_KEYDOWN || msg == WM_KEYUP) && wParam == VK_HOME)
            return 0;
        if (g_panel && ImGui::GetCurrentContext())
        {
            ImGui_ImplWin32_WndProcHandler(hwnd, msg, wParam, lParam);
            const ImGuiIO &io = ImGui::GetIO();
            bool mouse = msg >= WM_MOUSEFIRST && msg <= WM_MOUSELAST;
            bool keys = msg >= WM_KEYFIRST && msg <= WM_KEYLAST;
            if ((mouse && io.WantCaptureMouse) || (keys && io.WantCaptureKeyboard))
                return 0;
        }
        return CallWindowProcA(g_gameWndProc, hwnd, msg, wParam, lParam);
    }

    // The game's window watched for its end (destroyed, or Windows ending the session): from then on the engine leaves
    // the game's connection alone (SpellMods::Closing). Its close button alone is not the end: the game may ask first.
    struct Watched
    {
        HWND Window;
        WNDPROC Next;
    };
    Watched g_watched[4] = {};

    LRESULT CALLBACK CloseWatchWndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam)
    {
        if (msg == WM_DESTROY)
            SpellMods::Closing("its window destroyed");
        else if (msg == WM_ENDSESSION && wParam)
            SpellMods::Closing("Windows ending the session");
        for (const Watched &watched : g_watched)
            if (watched.Window == hwnd && watched.Next)
                return CallWindowProcA(watched.Next, hwnd, msg, wParam, lParam);
        return DefWindowProcA(hwnd, msg, wParam, lParam);
    }

    void WatchClose(HWND window)
    {
        if (!window)
            return;
        for (const Watched &watched : g_watched)
            if (watched.Window == window)
                return;
        for (Watched &watched : g_watched)
            if (!watched.Window)
            {
                watched.Window = window;
                watched.Next = reinterpret_cast<WNDPROC>(
                    SetWindowLongPtrA(window, GWLP_WNDPROC, reinterpret_cast<LONG_PTR>(CloseWatchWndProc)));
                return;
            }
    }

    class Device final : public Device9Forward
    {
    public:
        Device(IDirect3DDevice9 *device, HWND window, DWORD behavior, const D3DPRESENT_PARAMETERS *params)
            : Device9Forward(device), m_window(window)
        {
            m_pure = (behavior & D3DCREATE_PUREDEVICE) != 0;
            g_device = this;
            WatchClose(window);
            // Players see the looks locked in here; only a Game Master's own saved ones (Emberforge.ini) are read,
            // once the server has said so (DrawPanel).
            Defaults(params);
            Log("device created: window %p, %s", static_cast<void *>(window), m_pure ? "pure" : "not pure");
            CreateShaders();
            CreateTargets(params);
        }

        ~Device() override
        {
            ReleaseTargets();
            if (m_waterPs)
                m_waterPs->Release();
            for (IDirect3DPixelShader9 *shader : {m_distancePs, m_brightPs, m_downPs, m_upPs, m_finalPs, m_emitPs,
                                                  m_wherePs, m_gatherPs})
                if (shader)
                    shader->Release();
            if (m_passVs)
                m_passVs->Release();
            ShutdownPanel();
            if (g_device == this)
                g_device = nullptr;
        }

        // ---- Lifetime: our own count, so the panel's resources on the real device do not keep it alive ----

        HRESULT STDMETHODCALLTYPE QueryInterface(REFIID riid, void **object) override
        {
            if (riid == IID_IUnknown || riid == IID_IDirect3DDevice9)
            {
                AddRef();
                *object = this;
                return S_OK;
            }
            return real->QueryInterface(riid, object);
        }

        ULONG STDMETHODCALLTYPE AddRef() override
        {
            return ++m_refs;
        }

        ULONG STDMETHODCALLTYPE Release() override
        {
            ULONG refs = --m_refs;
            if (refs == 0)
            {
                IDirect3DDevice9 *device = real;
                delete this;                             // frees the panel's resources first
                device->Release();
            }
            return refs;
        }

        // ---- State the game sets, kept here (a pure device answers no Get* calls) ----

        HRESULT STDMETHODCALLTYPE SetRenderTarget(DWORD index, IDirect3DSurface9 *surface) override
        {
            if (!m_recordingBlock && index < 4)
            {
                m_rt[index] = surface;
                if (index == 0)
                    TargetSize(surface);
                ++m_frame.targetChanges;
                if (m_capture == Capture::Recording)
                    Write("target %lu = %s", static_cast<unsigned long>(index), Describe(surface).c_str());
            }
            return real->SetRenderTarget(index, surface);
        }

        HRESULT STDMETHODCALLTYPE SetDepthStencilSurface(IDirect3DSurface9 *surface) override
        {
            // The game's own depth buffer (the automatic one) is swapped for the engine's, which can be read.
            if (surface && surface == m_autoDepth && m_intzSurface)
                surface = m_intzSurface;
            if (!m_recordingBlock)
            {
                m_ds = surface;
                if (m_capture == Capture::Recording)
                    Write("depth = %s", Describe(surface).c_str());
            }
            return real->SetDepthStencilSurface(surface);
        }

        HRESULT STDMETHODCALLTYPE SetVertexDeclaration(IDirect3DVertexDeclaration9 *declaration) override
        {
            if (!m_recordingBlock)
            {
                m_declaration = declaration;
                m_fvfLast = false;
            }
            return real->SetVertexDeclaration(declaration);
        }

        HRESULT STDMETHODCALLTYPE SetStreamSource(UINT stream, IDirect3DVertexBuffer9 *buffer, UINT offset,
                                                  UINT stride) override
        {
            if (!m_recordingBlock && stream == 0)
            {
                m_stream = buffer;
                m_streamOffset = offset;
                m_streamStride = stride;
            }
            return real->SetStreamSource(stream, buffer, offset, stride);
        }

        HRESULT STDMETHODCALLTYPE SetSamplerState(DWORD sampler, D3DSAMPLERSTATETYPE type, DWORD value) override
        {
            if (!m_recordingBlock && sampler < kSamplers && type < kSamplerStates)
                m_ss[sampler][type] = value;
            return real->SetSamplerState(sampler, type, value);
        }

        HRESULT STDMETHODCALLTYPE SetRenderState(D3DRENDERSTATETYPE state, DWORD value) override
        {
            if (!m_recordingBlock && state < kRenderStates)
                m_rs[state] = value;
            return real->SetRenderState(state, value);
        }

        HRESULT STDMETHODCALLTYPE SetTexture(DWORD stage, IDirect3DBaseTexture9 *texture) override
        {
            if (!m_recordingBlock && stage < kStages)
                m_tex[stage] = texture;
            return real->SetTexture(stage, texture);
        }

        HRESULT STDMETHODCALLTYPE SetVertexShader(IDirect3DVertexShader9 *shader) override
        {
            if (!m_recordingBlock)
                m_vs = shader;
            return real->SetVertexShader(shader);
        }

        HRESULT STDMETHODCALLTYPE SetPixelShader(IDirect3DPixelShader9 *shader) override
        {
            if (!m_recordingBlock)
                m_ps = shader;
            return real->SetPixelShader(shader);
        }

        HRESULT STDMETHODCALLTYPE CreateVertexShader(const DWORD *code, IDirect3DVertexShader9 **shader) override
        {
            HRESULT hr = real->CreateVertexShader(code, shader);
            if (SUCCEEDED(hr) && code && shader && *shader)
            {
                size_t size = BytecodeSize(code);
                m_hashes[*shader] = Fnv(code, size);
                m_code[*shader].assign(code, code + size / sizeof(DWORD));
            }
            return hr;
        }

        HRESULT STDMETHODCALLTYPE CreatePixelShader(const DWORD *code, IDirect3DPixelShader9 **shader) override
        {
            HRESULT hr = real->CreatePixelShader(code, shader);
            if (SUCCEEDED(hr) && code && shader && *shader)
            {
                size_t size = BytecodeSize(code);
                uint32_t hash = Fnv(code, size);
                m_hashes[*shader] = hash;
                m_code[*shader].assign(code, code + size / sizeof(DWORD));
                // A new shader may reuse a freed one's address: it is water or not by its own code.
                if (LooksLikeWater(code) || hash == kWaterShader || hash == kWaterShaderReShade)
                {
                    if (m_waterShaders.insert(*shader).second)
                        Log("water shader found: %08x", hash);
                }
                else
                {
                    m_waterShaders.erase(*shader);
                }
            }
            return hr;
        }

        HRESULT STDMETHODCALLTYPE SetVertexShaderConstantF(UINT start, const float *data, UINT count) override
        {
            if (!m_recordingBlock && data && start < kVertexConstants)
                memcpy(m_vsc[start], data, sizeof(float) * 4 * Clamp(start, count, kVertexConstants));
            return real->SetVertexShaderConstantF(start, data, count);
        }

        HRESULT STDMETHODCALLTYPE SetPixelShaderConstantF(UINT start, const float *data, UINT count) override
        {
            if (!m_recordingBlock && data && start < kPixelConstants)
                memcpy(m_psc[start], data, sizeof(float) * 4 * Clamp(start, count, kPixelConstants));
            return real->SetPixelShaderConstantF(start, data, count);
        }

        HRESULT STDMETHODCALLTYPE SetViewport(const D3DVIEWPORT9 *viewport) override
        {
            if (!m_recordingBlock && viewport)
                m_viewport = *viewport;
            return real->SetViewport(viewport);
        }

        HRESULT STDMETHODCALLTYPE SetFVF(DWORD fvf) override
        {
            if (!m_recordingBlock)
            {
                m_fvf = fvf;
                m_fvfLast = true;
            }
            return real->SetFVF(fvf);
        }

        HRESULT STDMETHODCALLTYPE SetTransform(D3DTRANSFORMSTATETYPE type, const D3DMATRIX *matrix) override
        {
            if (!m_recordingBlock && matrix)
            {
                if (type == D3DTS_VIEW)
                    m_view = *matrix;
                else if (type == D3DTS_PROJECTION)
                    m_projection = *matrix;
                else if (type == D3DTS_WORLD)
                    m_world = *matrix;
            }
            return real->SetTransform(type, matrix);
        }

        // State blocks set state without the calls above: counted, so a capture shows whether the game uses them.
        HRESULT STDMETHODCALLTYPE BeginStateBlock() override
        {
            m_recordingBlock = true;
            return real->BeginStateBlock();
        }

        HRESULT STDMETHODCALLTYPE EndStateBlock(IDirect3DStateBlock9 **block) override
        {
            m_recordingBlock = false;
            ++m_frame.stateBlocks;
            return real->EndStateBlock(block);
        }

        HRESULT STDMETHODCALLTYPE CreateStateBlock(D3DSTATEBLOCKTYPE type, IDirect3DStateBlock9 **block) override
        {
            ++m_frame.stateBlocks;
            return real->CreateStateBlock(type, block);
        }

        // ---- Frame events ----

        HRESULT STDMETHODCALLTYPE Clear(DWORD count, const D3DRECT *rects, DWORD flags, D3DCOLOR color, float z,
                                        DWORD stencil) override
        {
            if (flags & D3DCLEAR_ZBUFFER)
                ++m_frame.depthClears;
            if (m_capture == Capture::Recording)
                Write("clear (before draw %u)%s%s%s colour %08lx depth %.3f, target %s, depth %s", m_frame.draws,
                        (flags & D3DCLEAR_TARGET) ? " target" : "", (flags & D3DCLEAR_ZBUFFER) ? " depth" : "",
                        (flags & D3DCLEAR_STENCIL) ? " stencil" : "", static_cast<unsigned long>(color), z,
                        Describe(m_rt[0]).c_str(), Describe(m_ds).c_str());
            return real->Clear(count, rects, flags, color, z, stencil);
        }

        HRESULT STDMETHODCALLTYPE BeginScene() override
        {
            ++m_frame.scenes;
            if (m_capture == Capture::Recording)
                Write("begin scene (before draw %u)", m_frame.draws);
            return real->BeginScene();
        }

        HRESULT STDMETHODCALLTYPE EndScene() override
        {
            if (m_capture == Capture::Recording)
                Write("end scene (after draw %u)", m_frame.draws);
            return real->EndScene();
        }

        HRESULT STDMETHODCALLTYPE DrawPrimitive(D3DPRIMITIVETYPE type, UINT start, UINT count) override
        {
            BeforeDraw();
            OnDraw("draw", type, count);
            bool water = BeginWater();
            HRESULT hr = real->DrawPrimitive(type, start, count);
            if (water)
                EndWater();
            return hr;
        }

        HRESULT STDMETHODCALLTYPE DrawIndexedPrimitive(D3DPRIMITIVETYPE type, INT base, UINT minIndex, UINT vertices,
                                                       UINT start, UINT count) override
        {
            BeforeDraw();
            OnDraw("indexed", type, count);
            bool water = BeginWater();
            HRESULT hr = real->DrawIndexedPrimitive(type, base, minIndex, vertices, start, count);
            if (water)
                EndWater();
            return hr;
        }

        HRESULT STDMETHODCALLTYPE DrawPrimitiveUP(D3DPRIMITIVETYPE type, UINT count, const void *data,
                                                  UINT stride) override
        {
            BeforeDraw();
            OnDraw("draw-up", type, count);
            return real->DrawPrimitiveUP(type, count, data, stride);
        }

        HRESULT STDMETHODCALLTYPE DrawIndexedPrimitiveUP(D3DPRIMITIVETYPE type, UINT minIndex, UINT vertices,
                                                         UINT count, const void *indices, D3DFORMAT format,
                                                         const void *data, UINT stride) override
        {
            BeforeDraw();
            OnDraw("indexed-up", type, count);
            return real->DrawIndexedPrimitiveUP(type, minIndex, vertices, count, indices, format, data, stride);
        }

        HRESULT STDMETHODCALLTYPE Present(const RECT *source, const RECT *dest, HWND window,
                                          const RGNDATA *dirty) override
        {
            SpellMods::Tick();
            Suite::Tick();
            ApplyPrefs();
            if (!m_presentedByDevice)
            {
                m_presentedByDevice = true;
                Log("first frame shown (device Present) after %u draws", m_frame.draws);
            }
            OnPresent();
            return real->Present(source, dest, window, dirty);
        }

        // A frame is about to be shown (by the device or a swap chain): the frame ends, the panel is drawn.
        void OnPresent()
        {
            EndFrame();
            DrawPanel();
        }

        // Frames shown through a swap chain come to OnPresent too.
        HRESULT STDMETHODCALLTYPE GetSwapChain(UINT index, IDirect3DSwapChain9 **chain) override;
        HRESULT STDMETHODCALLTYPE CreateAdditionalSwapChain(D3DPRESENT_PARAMETERS *params,
                                                            IDirect3DSwapChain9 **chain) override;

        HRESULT STDMETHODCALLTYPE Reset(D3DPRESENT_PARAMETERS *params) override
        {
            if (m_panelReady)
                ImGui_ImplDX9_InvalidateDeviceObjects();
            ReleaseTargets();                            // a reset fails while video-memory resources live
            PlainSamples(params);
            HRESULT hr = real->Reset(params);
            if (m_panelReady && SUCCEEDED(hr))
                ImGui_ImplDX9_CreateDeviceObjects();
            Defaults(params);                            // a reset sets every state back to its default
            Log("device reset: %s", SUCCEEDED(hr) ? "ok" : "failed");
            if (SUCCEEDED(hr))
                CreateTargets(params);
            return hr;
        }

        // ---- The panel's requests ----

        void RequestCapture()
        {
            if (m_capture == Capture::Idle)
                m_capture = Capture::Armed;
        }

    private:
        enum class Capture { Idle, Armed, Recording };

        // Direct3D's state before the game sets any: the back buffer and the automatic depth buffer bound, the
        // default render states, a viewport over the whole back buffer.
        // The player's own choices (Suite::Prefs) over the looks locked in, as they change: each a toggle or a strength
        // (1: as locked in; 0: none). Off, the engine draws nothing of its own. Not for a Game Master (their panel's
        // looks are the locked ones).
        void ApplyPrefs()
        {
            uint32_t version = Suite::PrefsVersion();
            if (version == m_prefsVersion || Suite::GameMaster())
                return;
            m_prefsVersion = version;
            const Suite::Prefs &p = Suite::Preferences();
            Settings s;
            s.keepAntialiasing = m_settings.keepAntialiasing;
            s.water = s.water && p.engine && p.water;
            s.waveHeight *= p.waves;
            s.rings *= p.rings;
            s.atmosphere = s.atmosphere && p.engine && p.atmosphere;
            s.bloom *= p.bloom;
            s.hazeDensity *= p.haze;
            s.dayHazeDensity *= p.haze;
            s.hazeMost = std::min(1.0f, s.hazeMost * p.haze);
            s.dayHazeMost = std::min(1.0f, s.dayHazeMost * p.haze);
            s.mist *= p.haze;
            s.nightDark = 1.0f - (1.0f - s.nightDark) * p.night;
            s.dayDark = 1.0f - (1.0f - s.dayDark) * p.night;
            s.nightDesaturate *= p.night;
            s.dayDesaturate *= p.night;
            s.lamps = s.lamps && p.lamps;
            s.lights = s.lights && p.lamps;
            s.lampStrength *= p.light;
            s.spill *= p.light;
            s.halos *= p.light;
            s.lightStrength *= p.light;
            s.lightGlow *= p.light;
            s.gradeTint *= p.grade;
            s.gradeSaturation = 1.0f + (s.gradeSaturation - 1.0f) * p.grade;
            s.contrast = 1.0f + (s.contrast - 1.0f) * p.grade;
            s.vignette *= p.vignette;
            s.ao *= p.ao;
            m_settings = s;
            Log("the player's Emberforge FX: engine %s, water %s, atmosphere %s", p.engine ? "on" : "off",
                s.water ? "on" : "off", s.atmosphere ? "on" : "off");
        }

        void Defaults(const D3DPRESENT_PARAMETERS *params)
        {
            memset(m_rs, 0, sizeof(m_rs));
            memset(m_tex, 0, sizeof(m_tex));
            memset(m_rt, 0, sizeof(m_rt));
            m_vs = m_ps = nullptr;
            m_ds = nullptr;
            bool depth = params && params->EnableAutoDepthStencil;
            m_rs[D3DRS_ZENABLE] = depth ? D3DZB_TRUE : D3DZB_FALSE;
            m_rs[D3DRS_ZWRITEENABLE] = TRUE;
            m_rs[D3DRS_ZFUNC] = D3DCMP_LESSEQUAL;
            m_rs[D3DRS_SRCBLEND] = D3DBLEND_ONE;
            m_rs[D3DRS_DESTBLEND] = D3DBLEND_ZERO;
            m_rs[D3DRS_CULLMODE] = D3DCULL_CCW;
            m_rs[D3DRS_COLORWRITEENABLE] = 0xF;
            m_rs[D3DRS_LIGHTING] = TRUE;
            for (auto &sampler : m_ss)
            {
                memset(sampler, 0, sizeof(sampler));
                sampler[D3DSAMP_ADDRESSU] = sampler[D3DSAMP_ADDRESSV] = sampler[D3DSAMP_ADDRESSW] = D3DTADDRESS_WRAP;
                sampler[D3DSAMP_MAGFILTER] = sampler[D3DSAMP_MINFILTER] = D3DTEXF_POINT;
                sampler[D3DSAMP_MAXANISOTROPY] = 1;
            }
            m_declaration = nullptr;
            m_fvf = 0;
            m_fvfLast = false;
            m_stream = nullptr;
            m_streamOffset = m_streamStride = 0;
            m_autoDepth = nullptr;
            // The surfaces are only pointers for telling targets apart: no reference kept.
            IDirect3DSurface9 *surface = nullptr;
            if (SUCCEEDED(real->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &surface)) && surface)
            {
                m_rt[0] = surface;
                TargetSize(surface);
                D3DSURFACE_DESC desc = {};
                surface->GetDesc(&desc);
                m_viewport = {0, 0, desc.Width, desc.Height, 0.0f, 1.0f};
                surface->Release();
            }
            if (depth && SUCCEEDED(real->GetDepthStencilSurface(&surface)) && surface)
            {
                m_ds = m_autoDepth = surface;
                surface->Release();
            }
        }

        // ---- The engine's own resources ----

        void CreateShaders()
        {
            // The engine's passes draw with ps_3_0, which Direct3D 9 defines only beside a vs_3_0 vertex shader.
            // NVIDIA's driver also runs it after the fixed-function pipeline (pre-transformed vertices); AMD's and
            // Intel's do not (nothing, or garbage, was drawn), so every pass has this vertex shader: the position
            // (already in clip space) and the texture coordinate passed through.
            static const DWORD kPassVertexShader[] = {
                0xFFFE0300,                                  // vs_3_0
                0x0200001F, 0x80000000, 0x900F0000,          // dcl_position v0
                0x0200001F, 0x80000005, 0x900F0001,          // dcl_texcoord v1
                0x0200001F, 0x80000000, 0xE00F0000,          // dcl_position o0
                0x0200001F, 0x80000005, 0xE00F0001,          // dcl_texcoord o1
                0x02000001, 0xE00F0000, 0x90E40000,          // mov o0, v0
                0x02000001, 0xE00F0001, 0x90E40001,          // mov o1, v1
                0x0000FFFF,                                  // end
            };
            if (FAILED(real->CreateVertexShader(kPassVertexShader, &m_passVs)))
                m_passVs = nullptr;
            if (FAILED(real->CreatePixelShader(kWaterPixelShader, &m_waterPs)))
                m_waterPs = nullptr;
            if (FAILED(real->CreatePixelShader(kDistancePixelShader, &m_distancePs)))
                m_distancePs = nullptr;
            bool bright = SUCCEEDED(real->CreatePixelShader(kAtmosphereBrightPixelShader, &m_brightPs));
            bool down = SUCCEEDED(real->CreatePixelShader(kAtmosphereDownPixelShader, &m_downPs));
            bool up = SUCCEEDED(real->CreatePixelShader(kAtmosphereUpPixelShader, &m_upPs));
            bool finished = SUCCEEDED(real->CreatePixelShader(kAtmosphereFinalPixelShader, &m_finalPs));
            if (FAILED(real->CreatePixelShader(kAtmosphereEmitPixelShader, &m_emitPs)) ||
                FAILED(real->CreatePixelShader(kAtmosphereWherePixelShader, &m_wherePs)) ||
                FAILED(real->CreatePixelShader(kAtmosphereGatherPixelShader, &m_gatherPs)))
                m_emitPs = m_wherePs = m_gatherPs = nullptr;
            if (FAILED(real->CreatePixelShader(kAtmosphereSunCellsPixelShader, &m_sunCellsPs)) ||
                FAILED(real->CreatePixelShader(kAtmosphereSunBlocksPixelShader, &m_sunBlocksPs)) ||
                FAILED(real->CreatePixelShader(kAtmosphereSunFindPixelShader, &m_sunFindPs)) ||
                FAILED(real->CreatePixelShader(kAtmosphereShaftsPixelShader, &m_shaftsPs)))
                m_sunCellsPs = m_sunBlocksPs = m_sunFindPs = m_shaftsPs = nullptr;
            if (!bright || !down || !up || !finished)
                m_brightPs = m_downPs = m_upPs = m_finalPs = nullptr;
            if (!m_passVs)                                   // no pass can draw without it
                for (IDirect3DPixelShader9 **shader : {&m_distancePs, &m_brightPs, &m_downPs, &m_upPs, &m_finalPs,
                                                       &m_emitPs, &m_wherePs, &m_gatherPs, &m_sunCellsPs,
                                                       &m_sunBlocksPs, &m_sunFindPs, &m_shaftsPs})
                    if (*shader)
                    {
                        (*shader)->Release();
                        *shader = nullptr;
                    }
            Log("engine shaders: water %s, distance %s, atmosphere %s, passes' vertex shader %s",
                m_waterPs ? "ok" : "failed", m_distancePs ? "ok" : "failed", m_finalPs ? "ok" : "failed",
                m_passVs ? "ok" : "failed");
        }

        // The readable depth buffer (in place of the automatic one), the scene's copy and the distances: the size of
        // the back buffer, made again after every reset.
        void CreateTargets(const D3DPRESENT_PARAMETERS *params)
        {
            IDirect3DSurface9 *back = nullptr;
            if (FAILED(real->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &back)) || !back)
                return;
            D3DSURFACE_DESC desc = {};
            back->GetDesc(&desc);
            back->Release();
            m_width = desc.Width;
            m_height = desc.Height;
            if (FAILED(real->CreateTexture(desc.Width, desc.Height, 1, D3DUSAGE_RENDERTARGET, desc.Format,
                                           D3DPOOL_DEFAULT, &m_scene, nullptr)))
                m_scene = nullptr;
            if (FAILED(real->CreateTexture(desc.Width, desc.Height, 1, D3DUSAGE_RENDERTARGET, desc.Format,
                                           D3DPOOL_DEFAULT, &m_clear, nullptr)))
                m_clear = nullptr;
            if (FAILED(real->CreateTexture(desc.Width, desc.Height, 1, D3DUSAGE_RENDERTARGET, D3DFMT_R32F,
                                           D3DPOOL_DEFAULT, &m_distance, nullptr)))
                m_distance = nullptr;
            // The light's levels (a half, a quarter... a 32nd of the screen), down and back up: half floats, or 8
            // bits where not.
            for (int level = 0; level < kLevels; ++level)
            {
                m_levelWidth[level] = std::max(1u, desc.Width >> (level + 1));
                m_levelHeight[level] = std::max(1u, desc.Height >> (level + 1));
                for (IDirect3DTexture9 **texture : {&m_down[level], &m_up[level]})
                {
                    if (texture == &m_up[level] && level == kLevels - 1)
                        continue;                            // the smallest has no way up into it
                    if (FAILED(real->CreateTexture(m_levelWidth[level], m_levelHeight[level], 1,
                                                   D3DUSAGE_RENDERTARGET, D3DFMT_A16B16G16R16F, D3DPOOL_DEFAULT,
                                                   texture, nullptr)) &&
                        FAILED(real->CreateTexture(m_levelWidth[level], m_levelHeight[level], 1,
                                                   D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, texture,
                                                   nullptr)))
                        *texture = nullptr;
                }
            }
            // The light picked out last frame (the first level's twin): this frame's is eased with it, so a small bright
            // spark or a glow moving across pixels does not make its bloom, spill and halos jump.
            if (FAILED(real->CreateTexture(m_levelWidth[0], m_levelHeight[0], 1, D3DUSAGE_RENDERTARGET,
                                           D3DFMT_A16B16G16R16F, D3DPOOL_DEFAULT, &m_brightLast, nullptr)) &&
                FAILED(real->CreateTexture(m_levelWidth[0], m_levelHeight[0], 1, D3DUSAGE_RENDERTARGET,
                                           D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &m_brightLast, nullptr)))
                m_brightLast = nullptr;
            m_brightFresh = true;
            // The scene's lamps: 64-pixel cells (their light; where it is), and the light they cast at a quarter:
            // half floats only (the distances do not fit in 8 bits).
            m_emitWidth = std::max(1u, desc.Width / 64);
            m_emitHeight = std::max(1u, desc.Height / 64);
            for (IDirect3DTexture9 **texture : {&m_emit, &m_where})
                if (FAILED(real->CreateTexture(m_emitWidth, m_emitHeight, 1, D3DUSAGE_RENDERTARGET,
                                               D3DFMT_A16B16G16R16F, D3DPOOL_DEFAULT, texture, nullptr)))
                    *texture = nullptr;
            // The lamps' light twice: this frame's and the last, eased together (it no longer jumps frame to frame).
            for (IDirect3DTexture9 **texture : {&m_gather, &m_gatherLast})
                if (FAILED(real->CreateTexture(std::max(1u, desc.Width / 4), std::max(1u, desc.Height / 4), 1,
                                               D3DUSAGE_RENDERTARGET, D3DFMT_A16B16G16R16F, D3DPOOL_DEFAULT, texture,
                                               nullptr)))
                    *texture = nullptr;
            if (!m_gatherLast && m_gather)
            {
                m_gather->Release();
                m_gather = nullptr;
            }
            m_gatherFresh = true;
            // The experimental lighting's: the sun's search (64 x 36 cells, 8 x 6 blocks, one pixel twice: this frame's
            // and the last), and its shafts at a quarter. The sun starts unfound (black).
            struct Small
            {
                IDirect3DTexture9 **texture;
                UINT width, height;
            };
            const Small smalls[] = {
                {&m_sunCells, kSunCellsX, kSunCellsY}, {&m_sunBlocks, 8, 6}, {&m_sun[0], 1, 1}, {&m_sun[1], 1, 1},
                {&m_shafts, std::max(1u, desc.Width / 4), std::max(1u, desc.Height / 4)},
            };
            for (const Small &small : smalls)
            {
                if (FAILED(real->CreateTexture(small.width, small.height, 1, D3DUSAGE_RENDERTARGET,
                                               D3DFMT_A16B16G16R16F, D3DPOOL_DEFAULT, small.texture, nullptr)))
                {
                    *small.texture = nullptr;
                    continue;
                }
                IDirect3DSurface9 *surface = nullptr;
                if (SUCCEEDED((*small.texture)->GetSurfaceLevel(0, &surface)) && surface)
                {
                    real->ColorFill(surface, nullptr, 0);
                    surface->Release();
                }
            }
            bool intz = false;
            IDirect3D9 *d3d = nullptr;
            D3DDEVICE_CREATION_PARAMETERS creation = {};
            if (SUCCEEDED(real->GetDirect3D(&d3d)) && d3d)
            {
                real->GetCreationParameters(&creation);
                intz = SUCCEEDED(d3d->CheckDeviceFormat(creation.AdapterOrdinal, creation.DeviceType, D3DFMT_X8R8G8B8,
                                                        D3DUSAGE_DEPTHSTENCIL, D3DRTYPE_TEXTURE, kIntz));
                d3d->Release();
            }
            bool plain = desc.MultiSampleType == D3DMULTISAMPLE_NONE;
            if (intz && plain && m_autoDepth && params && params->EnableAutoDepthStencil &&
                SUCCEEDED(real->CreateTexture(desc.Width, desc.Height, 1, D3DUSAGE_DEPTHSTENCIL, kIntz,
                                              D3DPOOL_DEFAULT, &m_intz, nullptr)))
            {
                m_intz->GetSurfaceLevel(0, &m_intzSurface);
                // Bound now, before the game draws: it starts as the depth buffer the game sees.
                real->SetDepthStencilSurface(m_intzSurface);
                m_ds = m_intzSurface;
                real->Clear(0, nullptr, D3DCLEAR_ZBUFFER | D3DCLEAR_STENCIL, 0, 1.0f, 0);
            }
            Log("engine targets %ux%u: scene %s, distance %s, readable depth %s", desc.Width, desc.Height,
                m_scene ? "ok" : "failed", m_distance ? "ok" : "failed",
                m_intz ? "ok" : (!intz ? "not supported" : (!plain ? "off (anti-aliasing)" : "failed")));
        }

        void ReleaseTargets()
        {
            if (m_intzSurface)
            {
                // The automatic depth buffer back in place (a reset expects it bound).
                if (m_autoDepth && m_ds == m_intzSurface)
                    real->SetDepthStencilSurface(m_autoDepth);
                m_intzSurface->Release();
                m_intzSurface = nullptr;
            }
            for (IDirect3DTexture9 **texture : {&m_intz, &m_scene, &m_clear, &m_distance, &m_emit, &m_where, &m_gather,
                                                &m_gatherLast, &m_brightLast,
                                                &m_sunCells, &m_sunBlocks, &m_sun[0], &m_sun[1], &m_shafts})
            {
                if (*texture)
                    (*texture)->Release();
                *texture = nullptr;
            }
            for (int level = 0; level < kLevels; ++level)
                for (IDirect3DTexture9 **texture : {&m_down[level], &m_up[level]})
                {
                    if (*texture)
                        (*texture)->Release();
                    *texture = nullptr;
                }
        }

        // ---- The water ----

        // The camera, from the water's vertex shader constants: the projection in c0-c3 (x and y scales, then an
        // infinite far plane: (0, 0, 1, 1) and (0, 0, -near, 0)) and the view in c5-c8 (rows: a world point times
        // them). Checked each frame: false if they are not there.
        bool Camera(float view[4][4], float projection[4]) const
        {
            const float (*c)[4] = m_vsc;
            bool infinite = std::fabs(c[2][2] - 1.0f) < 1e-3f && std::fabs(c[2][3] - 1.0f) < 1e-3f &&
                            std::fabs(c[3][3]) < 1e-4f && c[3][2] < 0.0f && c[0][0] > 0.0f && c[1][1] > 0.0f;
            if (!infinite)
                return false;
            for (int row = 0; row < 3; ++row)
            {
                float length = c[5 + row][0] * c[5 + row][0] + c[5 + row][1] * c[5 + row][1] +
                               c[5 + row][2] * c[5 + row][2];
                if (std::fabs(length - 1.0f) > 0.02f)
                    return false;
            }
            if (std::fabs(c[8][3] - 1.0f) > 1e-3f)
                return false;
            memcpy(view, c[5], sizeof(float) * 16);
            projection[0] = c[0][0];
            projection[1] = c[1][1];
            projection[2] = -c[3][2];
            projection[3] = 1.0f;
            return true;
        }

        // Before a draw: the game's water is drawn with the engine's shader.
        bool BeginWater()
        {
            if (!m_settings.water || !m_waterPs || m_recordingBlock || !IsWater())
                return false;
            // The engine's shader is shader model 3: it needs a shader model 3 vertex shader (the game's water has
            // one, whether its pixel shader is 2.0 or 3.0).
            if (Version(m_vs) != 0xFFFE0300)
            {
                if (!m_waterVersionLogged)
                {
                    m_waterVersionLogged = true;
                    Log("water not replaced: its vertex shader is %08lx (needs 3.0)",
                        static_cast<unsigned long>(Version(m_vs)));
                }
                return false;
            }
            float view[4][4] = {}, projection[4] = {};
            bool camera = Camera(view, projection);
            if (!m_waterPrepared)
            {
                m_waterPrepared = true;
                m_waterCopied = camera && CopyScene(projection[2], m_viewport.MinZ, m_viewport.MaxZ);
                if (!m_waterLogged)
                {
                    m_waterLogged = true;
                    Log("first water: camera %s, depth bound %s, scene and depth copied %s",
                        camera ? "found" : "not found", m_ds && m_ds == m_intzSurface ? "the engine's" : "another",
                        m_waterCopied ? "yes" : "no");
                }
            }
            float constants[kWaterConstantCount][4] = {};
            memcpy(constants[0], view, sizeof(view));
            memcpy(constants[4], projection, sizeof(projection));
            float seconds = static_cast<float>(std::fmod(Seconds() - m_epoch, 3600.0));
            const Settings &s = m_settings;
            bool clear = m_waterCopied && m_clearCopied;
            float screen[4] = {1.0f / m_width, 1.0f / m_height, seconds, m_waterCopied ? (clear ? 2.0f : 1.0f) : 0.0f};
            float rows[8][4] = {
                {s.tint[0], s.tint[1], s.tint[2], s.tintAmount},
                {s.hue, s.saturation, s.brightness, s.murk},
                {s.waveSize, s.waveHeight, s.waveSpeed, s.wind},
                {s.spread, s.ripples, s.detail, s.detailSize},
                {s.reflectDown, s.reflectGlance, s.reflectBrightness, s.distortion},
                {s.skyBrightness, s.waterCity ? 1.0f : 0.0f, s.sparkle, s.sparkleSize},
                {s.shading, s.refraction, s.opacity, s.waterShow ? 1.0f : 0.0f},
            };
            memcpy(constants[5], screen, sizeof(screen));
            memcpy(constants[6], rows, sizeof(float) * 4 * 7);
            // The fog colour the game set for its fixed-function fog (the 2.0 water's), the sun from the panel,
            // and the glint: white by day, fading with the fog's brightness at night.
            DWORD fog = m_rs[D3DRS_FOGCOLOR];
            float fr = ((fog >> 16) & 0xFF) / 255.0f, fg = ((fog >> 8) & 0xFF) / 255.0f, fb = (fog & 0xFF) / 255.0f;
            float day = std::fmin(1.0f, (0.2126f * fr + 0.7152f * fg + 0.0722f * fb) * 2.5f);
            float ch = std::cos(s.sunHeight);
            float sun[3][4] = {
                {fr, fg, fb, 1.0f},
                {ch * std::cos(s.sunAzimuth), ch * std::sin(s.sunAzimuth), std::sin(s.sunHeight), 0.0f},
                {day * (0.8f + 0.2f * fr), day * (0.8f + 0.2f * fg), day * (0.8f + 0.2f * fb), 1.0f},
            };
            memcpy(constants[13], sun, sizeof(sun));
            const float shallow[4] = {s.shallows, 0.0f, 0.0f, 0.0f};
            memcpy(constants[16], shallow, sizeof(shallow));
            const float rings[4] = {s.rings, s.ringSpacing, s.ringSpeed, s.ringReach};
            memcpy(constants[17], rings, sizeof(rings));
            real->SetPixelShader(m_waterPs);
            real->SetPixelShaderConstantF(kWaterConstants, constants[0], kWaterConstantCount);
            if (m_waterCopied)
            {
                real->SetTexture(12, m_distance);
                real->SetTexture(13, m_scene);
                real->SetTexture(14, clear ? m_clear : m_scene);
                for (DWORD sampler : {12u, 13u, 14u})
                {
                    DWORD filter = sampler == 12 ? D3DTEXF_POINT : D3DTEXF_LINEAR;
                    real->SetSamplerState(sampler, D3DSAMP_MINFILTER, filter);
                    real->SetSamplerState(sampler, D3DSAMP_MAGFILTER, filter);
                    real->SetSamplerState(sampler, D3DSAMP_MIPFILTER, D3DTEXF_NONE);
                    real->SetSamplerState(sampler, D3DSAMP_ADDRESSU, D3DTADDRESS_CLAMP);
                    real->SetSamplerState(sampler, D3DSAMP_ADDRESSV, D3DTADDRESS_CLAMP);
                    real->SetSamplerState(sampler, D3DSAMP_SRGBTEXTURE, FALSE);
                }
            }
            ++m_frame.waterReplaced;
            return true;
        }

        // After it: the game's shader and constants back.
        void EndWater()
        {
            real->SetPixelShader(static_cast<IDirect3DPixelShader9 *>(m_ps));
            real->SetPixelShaderConstantF(kWaterConstants, m_psc[kWaterConstants], kWaterConstantCount);
            if (m_waterCopied)
            {
                real->SetTexture(12, nullptr);
                real->SetTexture(13, nullptr);
                real->SetTexture(14, nullptr);
            }
        }

        // At the frame's first water draw: the scene drawn so far (no water yet), and the depth buffer turned into
        // distances in yards. The game's state is put back as it was after.
        bool CopyScene(float nearPlane, float minZ, float maxZ)
        {
            if (!m_scene || !m_distance || !m_distancePs || !m_intzSurface || m_ds != m_intzSurface || !m_rt[0])
                return false;
            D3DSURFACE_DESC desc = {};
            m_rt[0]->GetDesc(&desc);
            if (desc.Width != m_width || desc.Height != m_height)
                return false;
            IDirect3DSurface9 *scene = nullptr, *distance = nullptr;
            m_scene->GetSurfaceLevel(0, &scene);
            m_distance->GetSurfaceLevel(0, &distance);
            bool ok = scene && distance && SUCCEEDED(real->StretchRect(m_rt[0], nullptr, scene, nullptr, D3DTEXF_NONE));
            if (ok)
            {
                real->SetRenderTarget(0, distance);
                real->SetDepthStencilSurface(nullptr);
                real->SetVertexShader(m_passVs);
                real->SetPixelShader(m_distancePs);
                real->SetFVF(D3DFVF_XYZW | D3DFVF_TEX1);
                real->SetTexture(0, m_intz);
                real->SetSamplerState(0, D3DSAMP_MINFILTER, D3DTEXF_POINT);
                real->SetSamplerState(0, D3DSAMP_MAGFILTER, D3DTEXF_POINT);
                real->SetSamplerState(0, D3DSAMP_MIPFILTER, D3DTEXF_NONE);
                real->SetSamplerState(0, D3DSAMP_ADDRESSU, D3DTADDRESS_CLAMP);
                real->SetSamplerState(0, D3DSAMP_ADDRESSV, D3DTADDRESS_CLAMP);
                real->SetSamplerState(0, D3DSAMP_SRGBTEXTURE, FALSE);
                for (D3DRENDERSTATETYPE state : kPassStates)
                    real->SetRenderState(state, FALSE);
                real->SetRenderState(D3DRS_CULLMODE, D3DCULL_NONE);
                real->SetRenderState(D3DRS_COLORWRITEENABLE, 0xF);
                float params[4] = {nearPlane, minZ, maxZ, 0.0f};
                real->SetPixelShaderConstantF(0, params, 1);
                DrawFullScreen(m_width, m_height);
                RestoreAfterPass();
            }
            if (scene)
                scene->Release();
            if (distance)
                distance->Release();
            return ok;
        }

        void DrawFullScreen(UINT width, UINT height)
        {
            // In clip space, moved half a pixel up and left: pixel centres on texel centres (Direct3D 9's
            // half-pixel offset).
            float x = 1.0f / static_cast<float>(width), y = 1.0f / static_cast<float>(height);
            const float quad[4][6] = {
                {-1.0f - x, 1.0f + y, 0.0f, 1.0f, 0.0f, 0.0f}, {1.0f - x, 1.0f + y, 0.0f, 1.0f, 1.0f, 0.0f},
                {-1.0f - x, -1.0f + y, 0.0f, 1.0f, 0.0f, 1.0f}, {1.0f - x, -1.0f + y, 0.0f, 1.0f, 1.0f, 1.0f},
            };
            real->DrawPrimitiveUP(D3DPT_TRIANGLESTRIP, 2, quad, sizeof(quad[0]));
        }

        // Puts back what an engine pass changed, from the state the engine keeps.
        void RestoreAfterPass()
        {
            real->SetRenderTarget(0, m_rt[0]);
            real->SetDepthStencilSurface(m_ds);
            real->SetViewport(&m_viewport);                  // a render target change resets it
            real->SetVertexShader(static_cast<IDirect3DVertexShader9 *>(m_vs));
            real->SetPixelShader(static_cast<IDirect3DPixelShader9 *>(m_ps));
            if (m_fvfLast || !m_declaration)
                real->SetFVF(m_fvf);
            else
                real->SetVertexDeclaration(m_declaration);
            real->SetStreamSource(0, m_stream, m_streamOffset, m_streamStride);   // DrawPrimitiveUP cleared it
            for (DWORD stage = 0; stage < kPassStages; ++stage)
            {
                real->SetTexture(stage, m_tex[stage]);
                for (D3DSAMPLERSTATETYPE type : {D3DSAMP_MINFILTER, D3DSAMP_MAGFILTER, D3DSAMP_MIPFILTER,
                                                 D3DSAMP_ADDRESSU, D3DSAMP_ADDRESSV, D3DSAMP_SRGBTEXTURE})
                    real->SetSamplerState(stage, type, m_ss[stage][type]);
            }
            for (D3DRENDERSTATETYPE state : kPassStates)
                real->SetRenderState(state, m_rs[state]);
            real->SetRenderState(D3DRS_CULLMODE, m_rs[D3DRS_CULLMODE]);
            real->SetRenderState(D3DRS_COLORWRITEENABLE, m_rs[D3DRS_COLORWRITEENABLE]);
            real->SetPixelShaderConstantF(0, m_psc[0], kPassConstants);
        }

        // A texture for an engine pass, read with clamping, filtered or not.
        void Bind(DWORD stage, IDirect3DTexture9 *texture, bool filtered)
        {
            DWORD filter = filtered ? D3DTEXF_LINEAR : D3DTEXF_POINT;
            real->SetTexture(stage, texture);
            real->SetSamplerState(stage, D3DSAMP_MINFILTER, filter);
            real->SetSamplerState(stage, D3DSAMP_MAGFILTER, filter);
            real->SetSamplerState(stage, D3DSAMP_MIPFILTER, D3DTEXF_NONE);
            real->SetSamplerState(stage, D3DSAMP_ADDRESSU, D3DTADDRESS_CLAMP);
            real->SetSamplerState(stage, D3DSAMP_ADDRESSV, D3DTADDRESS_CLAMP);
            real->SetSamplerState(stage, D3DSAMP_SRGBTEXTURE, FALSE);
        }

        // The state every engine pass draws with (no depth, blending, tests or clipping).
        void PassState()
        {
            real->SetDepthStencilSurface(nullptr);
            real->SetVertexShader(m_passVs);
            real->SetFVF(D3DFVF_XYZW | D3DFVF_TEX1);
            for (D3DRENDERSTATETYPE state : kPassStates)
                real->SetRenderState(state, FALSE);
            real->SetRenderState(D3DRS_CULLMODE, D3DCULL_NONE);
            real->SetRenderState(D3DRS_COLORWRITEENABLE, 0xF);
        }

        void DrawInto(IDirect3DTexture9 *target, IDirect3DPixelShader9 *shader, UINT width, UINT height)
        {
            IDirect3DSurface9 *surface = nullptr;
            if (target && SUCCEEDED(target->GetSurfaceLevel(0, &surface)) && surface)
            {
                real->SetRenderTarget(0, surface);
                surface->Release();
            }
            else
            {
                real->SetRenderTarget(0, m_rt[0]);
            }
            real->SetPixelShader(shader);
            DrawFullScreen(width, height);
        }

        // ---- The atmosphere ----

        // The camera, from the game's vertex shader constants as each draw goes by: the terrain's and the
        // buildings' shaders hold the view in c0-c3 (rows: a world point times them) and the projection in c4-c7
        // (infinite: (0, 0, 1, 1) and (0, 0, -near, 0)). Only for the haze's height: the rest needs no camera.
        // Other draws can pass the same test with their own model's placement in c0-c3 (a doodad's world and
        // view): taking the frame's last such draw made the haze's height and wisps jump as the camera moved and
        // other things came into view. So each frame keeps the views it sees with how many draws used each, and
        // the camera is the one most draws agree on (the terrain's many chunks all share the pure view).
        struct CameraCandidate
        {
            float view[4][4];
            float projection[3];
            unsigned draws;
        };
        static constexpr int kCameraCandidates = 16;

        void WatchConstants()
        {
            const float (*c)[4] = m_vsc;
            auto near0 = [](float a, float b) { return std::fabs(a - b) < 1e-3f; };
            auto unit = [](const float *v) {
                return std::fabs(v[0] * v[0] + v[1] * v[1] + v[2] * v[2] - 1.0f) < 0.02f;
            };
            if (near0(c[6][2], 1.0f) && near0(c[6][3], 1.0f) && near0(c[7][3], 0.0f) && c[7][2] < 0.0f &&
                c[4][0] > 0.0f && c[5][1] > 0.0f && near0(c[3][3], 1.0f) && unit(c[0]) && unit(c[1]) && unit(c[2]))
            {
                auto same = [&](const CameraCandidate &k) {
                    for (int i = 0; i < 4; ++i)
                        for (int j = 0; j < 4; ++j)
                            if (std::fabs(k.view[i][j] - c[i][j]) > 1e-3f * (i == 3 ? 100.0f : 1.0f))
                                return false;
                    return true;
                };
                for (int k = 0; k < m_cameraCandidateCount; ++k)
                    if (same(m_cameraCandidates[k]))
                    {
                        ++m_cameraCandidates[k].draws;
                        return;
                    }
                // Full (many models before the terrain): a view only one draw used makes room.
                int slot = m_cameraCandidateCount;
                if (slot >= kCameraCandidates)
                {
                    slot = -1;
                    for (int k = 0; k < kCameraCandidates && slot < 0; ++k)
                        if (m_cameraCandidates[k].draws == 1)
                            slot = k;
                    if (slot < 0)
                        return;
                }
                else
                    ++m_cameraCandidateCount;
                CameraCandidate &k = m_cameraCandidates[slot];
                memcpy(k.view, c[0], sizeof(k.view));
                k.projection[0] = c[4][0];
                k.projection[1] = c[5][1];
                k.projection[2] = -c[7][2];
                k.draws = 1;
            }
        }

        // The frame's camera: the view most draws used (WatchConstants).
        bool ChooseCamera()
        {
            int best = -1;
            for (int k = 0; k < m_cameraCandidateCount; ++k)
                if (best < 0 || m_cameraCandidates[k].draws > m_cameraCandidates[best].draws)
                    best = k;
            m_cameraViews = m_cameraCandidateCount;
            if (best < 0)
                return false;
            memcpy(m_camera, m_cameraCandidates[best].view, sizeof(m_camera));
            for (int i = 0; i < 3; ++i)
                m_cameraProjection[i] = m_cameraCandidates[best].projection[i];
            m_cameraEver = true;
            return true;
        }

        // The sky pass (fixed function, the depth range at 1): its dome is drawn with the camera's rotation (and no
        // translation), kept for frames that draw no terrain or buildings (looking up, or at water and models only).
        void WatchSky(UINT count)
        {
            if (m_viewport.MinZ < 0.999f || count <= 100 || m_rs[D3DRS_ALPHABLENDENABLE])
                return;
            for (int i = 0; i < 3; ++i)
                for (int j = 0; j < 3; ++j)
                    m_skyRotation[i][j] = (&m_view._11)[i * 4 + j];
            m_skyProjection[0] = m_projection._11;
            m_skyProjection[1] = m_projection._22;
            m_skySeen = true;
        }

        // A frame with no terrain or buildings drawn: the camera from the sky dome's rotation and the last position.
        bool CameraFromSky()
        {
            if (!m_skySeen || !m_cameraEver)
                return false;
            float eye[3];
            for (int i = 0; i < 3; ++i)
                eye[i] = -(m_camera[i][0] * m_camera[3][0] + m_camera[i][1] * m_camera[3][1] +
                           m_camera[i][2] * m_camera[3][2]);
            for (int i = 0; i < 3; ++i)
            {
                for (int j = 0; j < 3; ++j)
                    m_camera[i][j] = m_skyRotation[i][j];
                m_camera[i][3] = 0.0f;
            }
            for (int j = 0; j < 3; ++j)
                m_camera[3][j] = -(eye[0] * m_skyRotation[0][j] + eye[1] * m_skyRotation[1][j] +
                                   eye[2] * m_skyRotation[2][j]);
            m_camera[3][3] = 1.0f;
            m_cameraProjection[0] = m_skyProjection[0];
            m_cameraProjection[1] = m_skyProjection[1];
            return true;
        }

        // Once the world is drawn and the interface is about to be: the atmosphere over the world.
        void BeforeDraw()
        {
            if (m_recordingBlock || m_atmosphereDone)
                return;
            bool screen = m_rt0Width == m_width && m_rt0Height == m_height && m_width != 0;
            if (!screen)
                return;
            WatchSeeThrough();
            if (m_rs[D3DRS_ZFUNC] == D3DCMP_ALWAYS)
            {
                if (!m_worldDrawn)
                    return;
                m_atmosphereDone = true;
                m_cameraSeen = ChooseCamera();
                if (!m_cameraSeen)
                    m_cameraSeen = CameraFromSky();
                UpdateNight();
                if ((m_settings.atmosphere || Suite::Experimental()) && m_finalPs && LevelsReady())
                    Atmosphere();
                return;
            }
            // The world: drawn with depth into the engine's depth buffer, in its depth range (the sky is drawn at 1).
            // Its depth range is the widest any of it used (one odd draw does not skew the distances).
            if (m_rs[D3DRS_ZENABLE] && m_rs[D3DRS_ZWRITEENABLE] && m_ds && m_ds == m_intzSurface &&
                m_viewport.MaxZ < 0.999f)
            {
                if (!m_worldDrawn)
                {
                    m_worldMinZ = m_viewport.MinZ;
                    m_worldMaxZ = m_viewport.MaxZ;
                }
                m_worldDrawn = true;
                m_worldMinZ = std::fmin(m_worldMinZ, m_viewport.MinZ);
                m_worldMaxZ = std::fmax(m_worldMaxZ, m_viewport.MaxZ);
            }
            // The fog's colour from opaque fogged draws only (the sky dome): the game sets it black or grey for
            // blended draws (particles, glows) so they are not fogged, which washed the view in the wrong colour.
            // Kept from frame to frame (indoors no sky is drawn).
            if (m_rs[D3DRS_FOGENABLE] && !m_rs[D3DRS_ALPHABLENDENABLE])
                m_worldFog = m_rs[D3DRS_FOGCOLOR];
        }

        // Waterfalls and their foam are drawn before the water, blended and without depth: in the scene the water
        // copies, they would sink under it (bent by the waves, tinted like the bottom) and vanish from its surface.
        // So the scene is also copied as the see-through draws begin (the first one after the last draw that wrote
        // depth), while the frame before had water: the water shows the bottom from that copy and lays what those
        // draws added on top of itself.
        void WatchSeeThrough()
        {
            if (m_waterPrepared || !m_clear || !m_rt[0] || m_ds != m_intzSurface || !m_rs[D3DRS_ZENABLE] ||
                m_last.waterDraws == 0)
                return;
            if (m_rs[D3DRS_ZWRITEENABLE])
            {
                m_afterOpaque = true;
                return;
            }
            if (!m_rs[D3DRS_ALPHABLENDENABLE] || !m_afterOpaque)
                return;
            m_afterOpaque = false;
            IDirect3DSurface9 *clear = nullptr;
            if (SUCCEEDED(m_clear->GetSurfaceLevel(0, &clear)) && clear)
            {
                m_clearCopied = SUCCEEDED(real->StretchRect(m_rt[0], nullptr, clear, nullptr, D3DTEXF_NONE));
                clear->Release();
            }
        }

        bool LevelsReady() const
        {
            for (int level = 0; level < kLevels; ++level)
                if (!m_down[level] || (level < kLevels - 1 && !m_up[level]))
                    return false;
            return true;
        }

        // How far into the night it is, from the brightness of the game's haze colour (the game sets it by zone and
        // hour, the same whichever way the camera turns), eased over a couple of seconds.
        void UpdateNight()
        {
            const Settings &s = m_settings;
            double now = Seconds();
            float dt = m_nightTime > 0.0 ? static_cast<float>(std::fmin(now - m_nightTime, 1.0)) : 1.0f;
            m_nightTime = now;
            DWORD fog = m_worldFog;
            float r = ((fog >> 16) & 0xFF) / 255.0f, g = ((fog >> 8) & 0xFF) / 255.0f, b = (fog & 0xFF) / 255.0f;
            m_hazeBrightness = 0.2126f * r + 0.7152f * g + 0.0722f * b;
            float target = s.nightForce;
            if (s.nightAuto && !m_worldFog)
                target = 0.0f;                                   // no haze seen yet (the login screen): day
            else if (s.nightAuto)
            {
                float span = std::fmax(s.nightFrom - s.nightTo, 0.01f);
                float t = std::fmin(1.0f, std::fmax(0.0f, (s.nightFrom - m_hazeBrightness) / span));
                target = t * t * (3.0f - 2.0f * t);
            }
            m_night += (target - m_night) * std::fmin(1.0f, dt * 1.5f);
        }

        bool ExperimentalReady() const
        {
            return m_sunCellsPs && m_sunBlocksPs && m_sunFindPs && m_shaftsPs && m_sunCells && m_sunBlocks &&
                   m_sun[0] && m_sun[1] && m_shafts;
        }

        // The look the atmosphere draws: the one locked in, or with the experimental lighting (a Game Master's
        // .efex) laid over it: a warmer, more golden day, low drifting ground fog.
        Settings Profile(bool experimental) const
        {
            Settings s = m_settings;
            if (!experimental)
                return s;
            s.warmth = s.expWarmth;
            s.coolness = s.expCoolness;
            for (int i = 0; i < 3; ++i)
                s.dayTint[i] = s.expDayTint[i];
            s.gradeTint = s.expTint;
            s.mist = s.expMist;
            s.mistSpeed = s.expMistSpeed;
            s.dayHazeDensity *= s.expGroundFog;
            s.dayHazeFalloff = s.expFogFalloff;
            s.hazeFalloff = s.expFogFalloff;
            return s;
        }

        // The weather as drawn: what the server says (or the panel's preview), eased so nothing pops: the zone's fog
        // over a few seconds, the ground wetting over 20 seconds and drying over 90, snow settling over 90 seconds
        // and melting over 3 minutes. A storm's lightning flashes every 5-18 seconds, a bright pulse and an echo.
        void UpdateWeather()
        {
            double now = Seconds();
            float dt = m_weatherTime > 0.0 ? static_cast<float>(std::fmin(now - m_weatherTime, 0.5)) : 0.0f;
            m_weatherTime = now;
            Suite::Weather w = Suite::CurrentWeather();
            if (m_wxPreview > 0)
            {
                w.kind = static_cast<uint8_t>(m_wxPreview - 1);
                w.intensity = m_wxPreviewIntensity;
            }
            if (m_fogOverride)
            {
                for (int i = 0; i < 3; ++i)
                    w.fog[i] = m_fogOwn.fog[i];
                w.fogTint = m_fogOwn.fogTint;
                w.fogDensity = m_fogOwn.fogDensity;
                w.fogHeight = m_fogOwn.fogHeight;
                w.fogMist = m_fogOwn.fogMist;
            }
            m_wxShown = w;
            auto ease = [dt](float &value, float target, float riseSeconds, float fallSeconds) {
                float seconds = target > value ? riseSeconds : fallSeconds;
                float k = dt <= 0.0f ? 1.0f : 1.0f - std::exp(-dt / std::fmax(seconds, 0.01f));
                value += (target - value) * k;
            };
            float i = std::fmin(std::fmax(w.intensity, 0.0f), 1.0f);
            bool storm = w.kind == Suite::WEATHER_STORM;
            float rain = w.kind == Suite::WEATHER_RAIN ? i : storm ? std::fmax(i, 0.7f) : 0.0f;
            float snow = w.kind == Suite::WEATHER_SNOW ? i : 0.0f;
            float sand = w.kind == Suite::WEATHER_SAND ? i : 0.0f;
            float fog = w.kind == Suite::WEATHER_FOG ? std::fmax(i, 0.35f) : 0.0f;
            ease(m_wxRain, rain, 3.0f, 6.0f);
            ease(m_wxWet, rain, 20.0f, 90.0f);
            ease(m_wxSnow, snow, 4.0f, 8.0f);
            ease(m_wxCover, snow, 90.0f, 180.0f);
            ease(m_wxSand, sand, 4.0f, 8.0f);
            ease(m_wxFog, fog, 6.0f, 10.0f);
            ease(m_wxStorm, storm ? 1.0f : 0.0f, 3.0f, 6.0f);
            ease(m_indoor, w.indoors ? 1.0f : 0.0f, 0.2f, 0.3f);      // a doorway: quick
            for (int c = 0; c < 3; ++c)
                ease(m_zone.fog[c], w.fog[c], 3.0f, 3.0f);
            ease(m_zone.fogTint, w.fogTint, 3.0f, 3.0f);
            ease(m_zone.fogDensity, w.fogDensity, 3.0f, 3.0f);
            ease(m_zone.fogHeight, w.fogHeight, 3.0f, 3.0f);
            ease(m_zone.fogMist, w.fogMist, 3.0f, 3.0f);
            // Lightning.
            if (storm && now >= m_nextFlash)
            {
                m_flashAt = now;
                m_nextFlash = now + 5.0 + (std::rand() % 1300) / 100.0;
            }
            float t = static_cast<float>(now - m_flashAt);
            m_flash = 0.0f;
            if (m_flashAt > 0.0 && t < 1.5f)
                m_flash = std::exp(-t * 12.0f) + (t > 0.18f ? std::exp(-(t - 0.18f) * 9.0f) * 0.7f : 0.0f);
            m_flash *= m_wxStorm;
        }

        // How much it is night by the client's clock (the server sends its time of day; the engine runs on from it):
        // full night 21:30-4:30, coming over the two hours before and going over the two after. Before the server's
        // word (or with the panel's night by hand), as the plain look reads it.
        float NightByClock() const
        {
            const Suite::Weather &w = Suite::CurrentWeather();
            if (w.minuteOfDay < 0 || !m_settings.nightAuto)
                return m_night;
            float minute = std::fmod(w.minuteOfDay + (GetTickCount() - w.minuteAt) / 60000.0f, 1440.0f);
            auto smooth = [](float a, float b, float x) {
                float t = std::fmin(std::fmax((x - a) / (b - a), 0.0f), 1.0f);
                return t * t * (3.0f - 2.0f * t);
            };
            float dusk = smooth(19.5f * 60.0f, 21.5f * 60.0f, minute);
            float dawn = 1.0f - smooth(4.5f * 60.0f, 6.5f * 60.0f, minute);
            return minute >= 12.0f * 60.0f ? dusk : dawn;
        }

        // The zone's fog and the weather over the experimental look: the haze's colour (the zone's, kept as bright
        // as the game's own haze at this hour), thickness, start and height; rain and snow grey and whiten it, a
        // sandstorm turns it to blowing sand; what overcasts the sky dims the sun's shafts and its warmth.
        void Weatherize(Settings &s) const
        {
            DWORD fog = m_worldFog;
            float base[3] = {((fog >> 16) & 0xFF) / 255.0f, ((fog >> 8) & 0xFF) / 255.0f, (fog & 0xFF) / 255.0f};
            if (s.hazeOwn)
                for (int i = 0; i < 3; ++i)
                    base[i] = s.hazeColour[i];
            auto luma = [](const float c[3]) { return c[0] * 0.2126f + c[1] * 0.7152f + c[2] * 0.0722f; };
            auto lerp = [](float a, float b, float t) { return a + (b - a) * t; };
            float lum = luma(base);
            float colour[3];
            float zone = std::fmin(std::fmax(s.zoneFog, 0.0f), 2.0f);
            float take = std::fmin(m_zone.fogTint * zone, 1.0f);
            float zoneLum = std::fmax(luma(m_zone.fog), 0.05f);
            for (int i = 0; i < 3; ++i)
                colour[i] = lerp(base[i], m_zone.fog[i] * lum / zoneLum, take);
            float density = lerp(1.0f, m_zone.fogDensity, std::fmin(zone, 1.0f)) * (zone > 1.0f ? zone : 1.0f);
            s.dayHazeDensity *= density;
            s.hazeDensity *= density;
            float falloff = 1.0f / std::fmax(m_zone.fogHeight, 2.0f);
            s.dayHazeFalloff = lerp(s.dayHazeFalloff, falloff, std::fmin(zone, 1.0f));
            s.hazeFalloff = lerp(s.hazeFalloff, falloff, std::fmin(zone, 1.0f));
            s.mist = lerp(s.mist, m_zone.fogMist, std::fmin(zone, 1.0f));
            // Fog: thick, close, tall, pale.
            float f = m_wxFog * s.wxFog;
            float rain = m_wxRain * s.wxWet;
            float snow = m_wxSnow * s.wxSnowCover;
            float sand = m_wxSand * s.wxSand;
            float grow = 1.0f + 3.0f * f + 1.5f * rain + 2.0f * snow + 5.0f * sand;
            s.dayHazeDensity *= grow;
            s.hazeDensity *= grow;
            float closer = std::fmax(1.0f - 0.85f * f - 0.5f * rain - 0.6f * snow - 0.9f * sand, 0.05f);
            s.dayHazeStart *= closer;
            s.hazeStart *= closer;
            float most = std::fmin(f + sand + rain * 0.5f + snow * 0.6f, 1.0f);
            s.dayHazeMost = lerp(s.dayHazeMost, 0.98f, most);
            s.hazeMost = lerp(s.hazeMost, 0.95f, most);
            float taller = std::fmax(1.0f - 0.6f * f - 0.7f * sand - 0.4f * snow, 0.1f);
            s.dayHazeFalloff *= taller;
            s.hazeFalloff *= taller;
            s.mist = std::fmin(s.mist + 0.3f * f + 0.2f * rain + 0.5f * sand, 1.0f);
            s.mistSpeed += 6.0f * sand + 1.0f * rain;
            float grey = luma(colour);
            const float rainy[3] = {0.85f, 0.9f, 1.0f}, snowy[3] = {0.92f, 0.95f, 1.0f};
            for (int i = 0; i < 3; ++i)
            {
                colour[i] = lerp(colour[i], grey * 1.05f, 0.4f * f);
                colour[i] = lerp(colour[i], grey * rainy[i], 0.6f * rain);
                colour[i] = lerp(colour[i], grey * 1.15f * snowy[i], 0.7f * snow);
                colour[i] = lerp(colour[i], s.wxSandColour[i] * std::fmax(grey, 0.25f) * 1.3f, 0.85f * sand);
            }
            s.hazeOwn = true;
            for (int i = 0; i < 3; ++i)
                s.hazeColour[i] = colour[i];
            // Overcast: the sun hidden.
            float overcast = std::fmin(std::fmax(std::fmax(rain * 0.9f, snow * 0.6f),
                                                 std::fmax(std::fmax(sand * 0.5f, f * 0.5f), m_wxStorm)), 1.0f)
                             * s.wxOvercast;
            overcast = std::fmin(overcast, 1.0f);
            s.expShafts *= 1.0f - overcast;
            s.expScatter *= 1.0f - overcast;
            s.expVibrance *= 1.0f - 0.5f * overcast;
            s.exposure *= (1.0f - 0.12f * overcast) * (1.0f + 0.05f * snow);
            s.gradeSaturation *= 1.0f - 0.15f * overcast;
            s.warmth *= 1.0f - overcast;
            s.gradeTint *= 1.0f - 0.6f * overcast;
            // Indoors: thinner haze, no wisps, no sun, a little brighter, the vignette lighter.
            float in = m_indoor;
            float thin = lerp(1.0f, s.indoorHaze, in);
            s.dayHazeDensity *= thin;
            s.hazeDensity *= thin;
            s.mist *= 1.0f - in;
            s.expShafts *= 1.0f - in;
            s.expScatter *= 1.0f - in;
            // By night no sun: what shines in the dark sky is a lamp, a fire or a spell, not something to cast shafts.
            float dark = NightByClock();
            s.expShafts *= 1.0f - dark;
            s.expScatter *= 1.0f - dark;
            s.exposure *= lerp(1.0f, s.indoorExposure, in);
            s.vignette *= 1.0f - 0.5f * in;
        }

        // The experimental lighting's sun: found on screen as the sky's hottest spot (cells, blocks, one pixel eased
        // with the last frame's), then its shafts at a quarter of the screen. The scene and distances are bound.
        void SunPasses(const Settings &s)
        {
            double now = Seconds();
            float dt = m_sunTime > 0.0 ? static_cast<float>(std::fmin(now - m_sunTime, 0.5)) : 1.0f;
            m_sunTime = now;
            float frames = dt * 60.0f;
            float follow = 1.0f - std::pow(1.0f - std::fmin(std::fmax(s.expFollow, 0.01f), 1.0f), frames);
            float fade = 1.0f - std::pow(1.0f - std::fmin(std::fmax(s.expFade, 0.01f), 1.0f), frames);
            float cells[4] = {1.0f / kSunCellsX, 1.0f / kSunCellsY, 0.0f, 0.0f};
            real->SetPixelShaderConstantF(0, cells, 1);
            DrawInto(m_sunCells, m_sunCellsPs, kSunCellsX, kSunCellsY);
            Bind(2, m_sunCells, false);
            DrawInto(m_sunBlocks, m_sunBlocksPs, 8, 6);
            float find[4] = {1.0f / kSunCellsX, 1.0f / kSunCellsY, follow, fade};
            real->SetPixelShaderConstantF(0, find, 1);
            int next = 1 - m_sunLast;
            Bind(2, m_sun[m_sunLast], false);
            Bind(3, m_sunBlocks, false);
            DrawInto(m_sun[next], m_sunFindPs, 1, 1);
            m_sunLast = next;
            float shape[4] = {std::fmax(s.expShaftReach, 0.05f), s.expShaftThreshold, s.expShaftDecay,
                              static_cast<float>(m_height) / std::max(1u, m_width)};
            real->SetPixelShaderConstantF(0, shape, 1);
            Bind(6, m_sun[m_sunLast], false);
            DrawInto(m_shafts, m_shaftsPs, std::max(1u, m_width / 4), std::max(1u, m_height / 4));
        }

        void Atmosphere()
        {
            const bool experimental = Suite::Experimental() && ExperimentalReady();
            if (experimental != m_experimentalShown)
            {
                Log("experimental lighting %s", experimental ? "drawn" : "off: the look locked in");
                m_experimentalShown = experimental;
            }
            Settings s = Profile(experimental);
            if (experimental)
            {
                UpdateWeather();
                Weatherize(s);
            }
            // The distances need the near plane: the camera's, the last seen, or the game's usual.
            float nearPlane = m_cameraEver ? m_cameraProjection[2] : 0.2f;
            if (!CopyScene(nearPlane, m_worldMinZ, m_worldMaxZ))
                return;
            // Experimental: the night from the client's time of day (the haze's brightness misread a zone whose night
            // haze is pale, or a dungeon's dark haze), and none indoors.
            const float night = experimental ? NightByClock() * (1.0f - m_indoor) : m_night;
            PassState();
            // The light in the scene, at half the screen.
            float threshold = s.bloomThreshold + (s.bloomNightThreshold - s.bloomThreshold) * night;
            float bright[2][4] = {
                {1.0f / m_width, 1.0f / m_height, threshold, std::fmax(s.bloomKnee, 0.01f)},
                {s.bloomSky, s.bloomColour, m_brightLast && !m_brightFresh ? kBrightEase : 1.0f, 0.0f},
            };
            real->SetPixelShaderConstantF(0, bright[0], 2);
            if (m_brightLast)
                std::swap(m_down[0], m_brightLast);
            Bind(0, m_scene, true);
            Bind(1, m_distance, false);
            Bind(2, m_brightLast, false);
            DrawInto(m_down[0], m_brightPs, m_levelWidth[0], m_levelHeight[0]);
            m_brightFresh = false;
            // Down the levels.
            for (int level = 1; level < kLevels; ++level)
            {
                float texel[4] = {1.0f / m_levelWidth[level - 1], 1.0f / m_levelHeight[level - 1], 0.0f, 0.0f};
                real->SetPixelShaderConstantF(0, texel, 1);
                Bind(2, m_down[level - 1], true);
                DrawInto(m_down[level], m_downPs, m_levelWidth[level], m_levelHeight[level]);
            }
            // And back up: each level plus the smaller one spread over it.
            for (int level = kLevels - 2; level >= 0; --level)
            {
                IDirect3DTexture9 *smaller = level == kLevels - 2 ? m_down[level + 1] : m_up[level + 1];
                float texel[4] = {1.0f / m_levelWidth[level + 1], 1.0f / m_levelHeight[level + 1], s.bloomReach,
                                  0.0f};
                real->SetPixelShaderConstantF(0, texel, 1);
                Bind(2, m_down[level], true);
                Bind(3, smaller, true);
                DrawInto(m_up[level], m_upPs, m_levelWidth[level], m_levelHeight[level]);
            }
            // Over the screen.
            const float (*view)[4] = m_camera;
            float eye[3];
            for (int i = 0; i < 3; ++i)
                eye[i] = -(view[i][0] * view[3][0] + view[i][1] * view[3][1] + view[i][2] * view[3][2]);
            DWORD fog = m_worldFog;
            float tint[3];
            for (int i = 0; i < 3; ++i)
                tint[i] = s.dayTint[i] + (s.nightTint[i] - s.dayTint[i]) * night;
            float seconds = static_cast<float>(std::fmod(Seconds() - m_epoch, 3600.0));
            auto mix = [night](float day, float dark) { return day + (dark - day) * night; };
            float constants[kPassConstants][4] = {
                {night, mix(s.dayDark, s.nightDark), mix(s.dayKeepFrom, s.keepFrom),
                 std::fmax(mix(s.dayKeepTo, s.keepTo), mix(s.dayKeepFrom, s.keepFrom) + 0.01f)},
                {mix(s.dayDesaturate, s.nightDesaturate), mix(s.dayShade[0], s.nightBlue[0]),
                 mix(s.dayShade[1], s.nightBlue[1]), mix(s.dayShade[2], s.nightBlue[2])},
                {s.hazeOwn ? s.hazeColour[0] : ((fog >> 16) & 0xFF) / 255.0f,
                 s.hazeOwn ? s.hazeColour[1] : ((fog >> 8) & 0xFF) / 255.0f,
                 s.hazeOwn ? s.hazeColour[2] : (fog & 0xFF) / 255.0f, mix(s.dayHazeDensity, s.hazeDensity)},
                {mix(s.dayHazeStart, s.hazeStart), mix(s.dayHazeFalloff, s.hazeFalloff),
                 mix(s.dayHazeMost, s.hazeMost), s.hazeBelow},
                {m_cameraProjection[0], m_cameraProjection[1], nearPlane, m_cameraSeen ? 1.0f : 0.0f},
                {view[0][0], view[0][1], view[0][2], 0.0f},
                {view[1][0], view[1][1], view[1][2], 0.0f},
                {view[2][0], view[2][1], view[2][2], 0.0f},
                {eye[0], eye[1], eye[2], s.show},
                {s.bloom, s.spill, s.halos, s.hazeNightLight},
                {tint[0], tint[1], tint[2], s.gradeTint},
                {s.gradeSaturation, s.contrast, s.vignette, s.exposure},
                {s.mist, s.mistSize, s.mistSpeed, seconds},
                {1.0f / m_width, 1.0f / m_height, static_cast<float>(m_width) / m_height, s.shoulder},
            };
            if (!m_cameraSeen)                                   // a sane projection for the rays' lengths
                constants[4][0] = constants[4][1] = 1.0f;
            // The point lights, in view space: the test light ahead of the camera, low (where the path is).
            int count = 0;
            auto add = [&](const float at[3], float reach) {
                if (count >= kLights)
                    return;
                float *row = constants[15 + count * 2];
                row[0] = at[0];
                row[1] = at[1];
                row[2] = at[2];
                row[3] = reach;
                float *colour = constants[16 + count * 2];
                colour[0] = s.lightColour[0];
                colour[1] = s.lightColour[1];
                colour[2] = s.lightColour[2];
                colour[3] = 0.0f;
                ++count;
            };
            if (s.lights && s.testLight)
            {
                const float ahead[3] = {0.0f, -1.2f, 9.0f};
                add(ahead, s.lightReach);
            }
            constants[14][0] = static_cast<float>(count);
            constants[14][1] = s.lightStrength;
            constants[14][2] = s.lightGlow;
            constants[14][3] = s.lightsByDay;
            constants[31][0] = s.ao;
            constants[31][1] = std::fmax(s.aoRadius, 0.25f);
            constants[31][2] = s.aoNight;
            constants[31][3] = s.compare ? 1.0f : 0.0f;
            constants[32][0] = s.warmth;
            constants[32][1] = s.coolness;
            constants[32][2] = s.dayAir;
            constants[32][3] = s.dayHazeGlow;
            bool lamps = s.lamps && m_emitPs && m_wherePs && m_gatherPs && m_emit && m_where && m_gather;
            if (!lamps)
                m_gatherFresh = true;
            constants[33][0] = s.lampStrength;
            constants[33][1] = s.lightsByDay;
            constants[33][2] = lamps ? 1.0f : 0.0f;
            constants[33][3] = 0.0f;
            constants[34][0] = experimental ? 1.0f : 0.0f;
            constants[34][1] = s.expShafts;
            constants[34][2] = s.expScatter;
            constants[34][3] = s.expVibrance;
            for (int i = 0; i < 3; ++i)
            {
                constants[35][i] = s.expShaftColour[i];
                constants[36][i] = s.expScatterColour[i];
            }
            constants[35][3] = s.expFilmic;
            constants[36][3] = s.expScatterWidth;
            constants[37][0] = experimental ? m_wxWet * s.wxWet : 0.0f;
            constants[37][1] = experimental ? m_wxCover * s.wxSnowCover : 0.0f;
            constants[37][2] = experimental ? m_wxRain * s.wxRainStreaks : 0.0f;
            constants[37][3] = experimental ? std::fmin(m_flash * s.wxLightning, 2.0f) : 0.0f;
            constants[38][0] = s.wxPuddles;
            constants[38][1] = experimental ? m_wxSnow : 0.0f;
            constants[38][2] = experimental ? m_wxSand * s.wxSand : 0.0f;
            constants[38][3] = experimental ? m_indoor * s.indoorLift : 0.0f;
            // The scene's lamps: where they shine (a 16th of the screen), then the light they cast (half).
            if (lamps)
            {
                real->SetPixelShaderConstantF(0, constants[0], kPassConstants);
                float threshold = s.lampThreshold + (s.lampNightThreshold - s.lampThreshold) * night;
                float emit[4] = {1.0f / m_width, 1.0f / m_height, threshold, 0.12f};
                real->SetPixelShaderConstantF(0, emit, 1);
                Bind(0, m_scene, true);                      // filtered: each tap the average of 2 x 2 pixels
                Bind(1, m_distance, false);
                DrawInto(m_emit, m_emitPs, m_emitWidth, m_emitHeight);
                Bind(2, m_emit, false);                      // Where reads each cell's mean brightness
                DrawInto(m_where, m_wherePs, m_emitWidth, m_emitHeight);
                float gather[4] = {1.0f / m_emitWidth, 1.0f / m_emitHeight, kLampGain, std::fmax(s.lampReach, 1.0f)};
                real->SetPixelShaderConstantF(0, gather, 1);
                // How much of this frame's light is taken (the rest the last frame's): all of it when there is none.
                float ease[4] = {m_gatherFresh ? 1.0f : 0.35f, 0.0f, 0.0f, 0.0f};
                real->SetPixelShaderConstantF(1, ease, 1);
                std::swap(m_gather, m_gatherLast);
                Bind(2, m_emit, false);
                Bind(3, m_where, false);
                Bind(4, m_gatherLast, false);
                DrawInto(m_gather, m_gatherPs, std::max(1u, m_width / 4), std::max(1u, m_height / 4));
                m_gatherFresh = false;
            }
            if (experimental)
            {
                Bind(0, m_scene, true);
                Bind(1, m_distance, false);
                SunPasses(s);
            }
            real->SetPixelShaderConstantF(0, constants[0], kPassConstants);
            Bind(0, m_scene, false);
            Bind(1, m_distance, false);
            Bind(5, experimental ? m_shafts : nullptr, true);
            Bind(6, experimental ? m_sun[m_sunLast] : nullptr, false);
            Bind(2, m_up[0], true);
            Bind(3, m_up[2], true);
            Bind(4, lamps ? m_gather : nullptr, true);
            DrawInto(nullptr, m_finalPs, m_width, m_height);
            RestoreAfterPass();
            ++m_frame.atmosphere;
        }

        struct Counters
        {
            unsigned draws = 0, waterDraws = 0, waterReplaced = 0, targetChanges = 0, depthClears = 0, scenes = 0,
                     stateBlocks = 0, atmosphere = 0;
        };

        uint32_t Hash(void *shader) const
        {
            if (!shader)
                return 0;
            auto found = m_hashes.find(shader);
            return found == m_hashes.end() ? 1 : found->second;
        }

        bool IsWater() const
        {
            return m_ps && m_waterShaders.count(m_ps) != 0;
        }

        void TargetSize(IDirect3DSurface9 *surface)
        {
            D3DSURFACE_DESC desc = {};
            if (surface)
                surface->GetDesc(&desc);
            m_rt0Width = desc.Width;
            m_rt0Height = desc.Height;
        }

        static bool IsCube(IDirect3DBaseTexture9 *texture)
        {
            return texture && texture->GetType() == D3DRTYPE_CUBETEXTURE;
        }

        // The shader declares cube samplers in s0 and s1.
        bool ReadsCubes(void *shader) const
        {
            auto found = m_code.find(shader);
            if (found == m_code.end())
                return false;
            const std::vector<DWORD> &code = found->second;
            int cubes = 0;
            for (size_t i = 1; i + 2 < code.size() && code[i] != 0x0000FFFF;)
            {
                DWORD token = code[i], op = token & 0xFFFF;
                if (op == 0xFFFE)
                {
                    i += 1 + ((token >> 16) & 0x7FFF);
                    continue;
                }
                DWORD reg = code[i + 2];
                if (op == 31 && (((reg >> 28) & 7) | ((reg >> 8) & 0x18)) == 10 && (reg & 0x7FF) <= 1 &&
                    ((code[i + 1] >> 27) & 0xF) == 3)
                    ++cubes;
                i += 1 + ((token >> 24) & 0xF);
            }
            return cubes == 2;
        }

        DWORD Version(void *shader) const
        {
            auto found = m_code.find(shader);
            return found == m_code.end() || found->second.empty() ? 0 : found->second[0];
        }

        // A shader's bytecode to a file in the game's folder, and its declarations to the log.
        void DumpShader(void *shader, const char *name)
        {
            auto found = shader ? m_code.find(shader) : m_code.end();
            if (found == m_code.end() || found->second.empty())
            {
                Log("%s: no shader bound (fixed function) or its code unknown", name);
                return;
            }
            const std::vector<DWORD> &code = found->second;
            if (FILE *file = fopen((GameFolder() + name).c_str(), "wb"))
            {
                fwrite(code.data(), sizeof(DWORD), code.size(), file);
                fclose(file);
            }
            std::string decls;
            for (size_t i = 1; i < code.size() && code[i] != 0x0000FFFF;)
            {
                DWORD token = code[i], op = token & 0xFFFF;
                if (op == 0xFFFE)
                {
                    i += 1 + ((token >> 16) & 0x7FFF);
                    continue;
                }
                if (op == 31 && i + 2 < code.size())
                {
                    char text[48];
                    DWORD kind = code[i + 1], reg = code[i + 2];
                    DWORD type = ((reg >> 28) & 7) | ((reg >> 8) & 0x18);
                    const char *prefix = type == 10 ? "s" : (type == 1 ? "v" : (type == 3 ? "t" : "o"));
                    snprintf(text, sizeof(text), " %s%lu(%lu/%lu)", prefix,
                             static_cast<unsigned long>(reg & 0x7FF),
                             static_cast<unsigned long>(type == 10 ? (kind >> 27) & 0xF : kind & 0x1F),
                             static_cast<unsigned long>((kind >> 16) & 0xF));
                    decls += text;
                }
                i += 1 + ((token >> 24) & 0xF);
            }
            Log("%s: hash %08x, version %08lx, %u words, declares%s", name, Hash(shader),
                static_cast<unsigned long>(code[0]), static_cast<unsigned>(code.size()), decls.c_str());
        }

        static std::string Describe(IDirect3DSurface9 *surface)
        {
            if (!surface)
                return "none";
            D3DSURFACE_DESC desc = {};
            surface->GetDesc(&desc);
            char text[96];
            snprintf(text, sizeof(text), "%p:%ux%u:fmt%u:ms%u", static_cast<void *>(surface), desc.Width,
                     desc.Height, static_cast<unsigned>(desc.Format), static_cast<unsigned>(desc.MultiSampleType));
            return text;
        }

        void Write(const char *format, ...)
        {
            if (!m_file)
                return;
            va_list args;
            va_start(args, format);
            vfprintf(m_file, format, args);
            va_end(args);
            fputc('\n', m_file);
        }

        void OnDraw(const char *kind, D3DPRIMITIVETYPE type, UINT count)
        {
            if (!m_firstDraw)
            {
                m_firstDraw = true;
                Log("first draw (%s)", kind);
            }
            // Water by what is bound, whatever else its code says: the game's liquids read cube maps (the
            // reflections) in s0 and s1, with cube maps bound there.
            if (m_ps && !m_recordingBlock && !IsWater() && IsCube(m_tex[0]) && IsCube(m_tex[1]) &&
                ReadsCubes(m_ps))
            {
                m_waterShaders.insert(m_ps);
                Log("water found by its textures: pixel shader %08x, vertex shader %08x", Hash(m_ps), Hash(m_vs));
            }
            if (IsWater())
            {
                ++m_frame.waterDraws;
                if (!m_waterDumped)
                {
                    m_waterDumped = true;
                    DumpShader(m_ps, "Emberforge_water_ps.bin");
                    DumpShader(m_vs, "Emberforge_water_vs.bin");
                }
            }
            if (m_vs && !m_recordingBlock)
                WatchConstants();
            else if (!m_vs && !m_recordingBlock)
                WatchSky(count);
            if (m_capture == Capture::Recording)
                WriteDraw(kind, type, count);
            ++m_frame.draws;
        }

        void WriteDraw(const char *kind, D3DPRIMITIVETYPE type, UINT count)
        {
            FILE *f = m_file;
            if (!f)
                return;
            fprintf(f, "draw %u %s type%d n=%u rt=%s ds=%s", m_frame.draws, kind, static_cast<int>(type), count,
                    Describe(m_rt[0]).c_str(), Describe(m_ds).c_str());
            static const struct
            {
                int state;
                const char *name;
            } states[] = {
                {D3DRS_ZENABLE, "z"}, {D3DRS_ZWRITEENABLE, "zw"}, {D3DRS_ZFUNC, "zf"},
                {D3DRS_ALPHABLENDENABLE, "blend"}, {D3DRS_SRCBLEND, "src"}, {D3DRS_DESTBLEND, "dst"},
                {D3DRS_ALPHATESTENABLE, "atest"}, {D3DRS_CULLMODE, "cull"}, {D3DRS_FOGENABLE, "fog"},
                {D3DRS_COLORWRITEENABLE, "cw"}, {D3DRS_STENCILENABLE, "stencil"}, {D3DRS_LIGHTING, "light"},
            };
            for (const auto &s : states)
                fprintf(f, " %s=%lu", s.name, static_cast<unsigned long>(m_rs[s.state]));
            uint32_t vs = Hash(m_vs), ps = Hash(m_ps);
            fprintf(f, " vs=%08x ps=%08x fvf=%lx vp=%lu,%lu,%lux%lu,%.2f-%.2f", vs, ps,
                    static_cast<unsigned long>(m_fvf), static_cast<unsigned long>(m_viewport.X),
                    static_cast<unsigned long>(m_viewport.Y), static_cast<unsigned long>(m_viewport.Width),
                    static_cast<unsigned long>(m_viewport.Height), m_viewport.MinZ, m_viewport.MaxZ);
            if (IsWater())
                fprintf(f, " WATER");
            for (int stage = 0; stage < kStages; ++stage)
            {
                IDirect3DBaseTexture9 *tex = m_tex[stage];
                if (!tex)
                    continue;
                if (tex->GetType() == D3DRTYPE_TEXTURE)
                {
                    D3DSURFACE_DESC desc = {};
                    static_cast<IDirect3DTexture9 *>(tex)->GetLevelDesc(0, &desc);
                    fprintf(f, " t%d=%p:%ux%u:fmt%u%s:fp%08x", stage, static_cast<void *>(tex), desc.Width,
                            desc.Height, static_cast<unsigned>(desc.Format),
                            (desc.Usage & D3DUSAGE_RENDERTARGET) ? ":rt" : "",
                            Fingerprint(static_cast<IDirect3DTexture9 *>(tex)));
                }
                else
                {
                    fprintf(f, " t%d=%p:type%u", stage, static_cast<void *>(tex),
                            static_cast<unsigned>(tex->GetType()));
                }
            }
            fputc('\n', f);
            if (vs)
            {
                fprintf(f, "  vc:");
                for (int i = 0; i < 16; ++i)
                    fprintf(f, "%s %.4g,%.4g,%.4g,%.4g", i ? " |" : "", m_vsc[i][0], m_vsc[i][1], m_vsc[i][2],
                            m_vsc[i][3]);
                fputc('\n', f);
                // Every other constant that changed since the last draw written (the models' bones live there).
                bool any = false;
                for (int i = 16; i < kVertexConstants; ++i)
                {
                    if (memcmp(m_vsc[i], m_vscWritten[i], sizeof(m_vsc[i])) == 0)
                        continue;
                    fprintf(f, "%s c%d=%.5g,%.5g,%.5g,%.5g", any ? "" : "  vc+:", i, m_vsc[i][0], m_vsc[i][1],
                            m_vsc[i][2], m_vsc[i][3]);
                    memcpy(m_vscWritten[i], m_vsc[i], sizeof(m_vsc[i]));
                    any = true;
                }
                if (any)
                    fputc('\n', f);
            }
            else
            {
                const D3DMATRIX *matrices[] = {&m_world, &m_view, &m_projection};
                const char *names[] = {"world", "view", "proj"};
                for (int t = 0; t < 3; ++t)
                {
                    fprintf(f, "  %s:", names[t]);
                    for (int i = 0; i < 16; ++i)
                        fprintf(f, "%s%.4g", i % 4 == 0 ? (i ? " | " : " ") : ",", (&matrices[t]->_11)[i]);
                    fputc('\n', f);
                }
            }
            if (IsWater())
            {
                fprintf(f, "  pc:");
                for (int i = 0; i < 12; ++i)
                    fprintf(f, "%s %.4g,%.4g,%.4g,%.4g", i ? " |" : "", m_psc[i][0], m_psc[i][1], m_psc[i][2],
                            m_psc[i][3]);
                fputc('\n', f);
            }
        }

        // A texture's fingerprint for a capture: a hash of its smallest level, read where the texture is
        // readable (the managed ones; 0 otherwise). Kept per texture.
        uint32_t Fingerprint(IDirect3DTexture9 *texture)
        {
            auto found = m_fingerprints.find(texture);
            if (found != m_fingerprints.end())
                return found->second;
            uint32_t hash = 0;
            DWORD levels = texture->GetLevelCount();
            D3DSURFACE_DESC desc = {};
            D3DLOCKED_RECT locked = {};
            if (levels && SUCCEEDED(texture->GetLevelDesc(levels - 1, &desc)) && desc.Pool == D3DPOOL_MANAGED &&
                SUCCEEDED(texture->LockRect(levels - 1, &locked, nullptr, D3DLOCK_READONLY | D3DLOCK_NOSYSLOCK)))
            {
                bool blocks = desc.Format == D3DFMT_DXT1 || desc.Format == D3DFMT_DXT3 || desc.Format == D3DFMT_DXT5;
                UINT rows = blocks ? (desc.Height + 3) / 4 : desc.Height;
                hash = Fnv(locked.pBits, static_cast<size_t>(locked.Pitch) * rows) ^ (desc.Width << 16) ^ desc.Height;
                texture->UnlockRect(levels - 1);
            }
            m_fingerprints[texture] = hash;
            return hash;
        }

        void EndFrame()
        {
            if (m_capture == Capture::Recording)
            {
                m_fingerprints.clear();
                Write("present after %u draws (%u water, %u target changes, %u depth clears, %u scenes, %u state "
                        "blocks)", m_frame.draws, m_frame.waterDraws, m_frame.targetChanges, m_frame.depthClears,
                        m_frame.scenes, m_frame.stateBlocks);
                fclose(m_file);
                m_file = nullptr;
                m_capture = Capture::Idle;
            }
            else if (m_capture == Capture::Armed)
            {
                m_capturePath = GameFolder() + "Emberforge_capture.txt";
                m_file = fopen(m_capturePath.c_str(), "w");
                if (m_file)
                {
                    IDirect3DSurface9 *back = nullptr;
                    real->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &back);
                    Write("Emberforge Engine %s frame capture. pure device: %s. back buffer: %s. water shaders: "
                            "%08x %08x", EMBERFORGE_ENGINE_VERSION, m_pure ? "yes" : "no", Describe(back).c_str(),
                            kWaterShader, kWaterShaderReShade);
                    if (back)
                        back->Release();
                    m_capture = Capture::Recording;
                    memset(m_vscWritten, 0, sizeof(m_vscWritten));
                }
                else
                {
                    m_capturePath = "could not write " + m_capturePath;
                    m_capture = Capture::Idle;
                }
            }
            m_last = m_frame;
            m_cameraSeenLast = m_cameraSeen;
            // Why the atmosphere was or was not drawn this frame, for the panel.
            if (!m_settings.atmosphere)
                m_atmosphereWhy = "off";
            else if (m_last.atmosphere)
                m_atmosphereWhy = "drawn";
            else if (!m_finalPs)
                m_atmosphereWhy = "not drawn: its shaders failed";
            else if (!LevelsReady())
                m_atmosphereWhy = "not drawn: its targets failed";
            else if (!m_worldDrawn)
                m_atmosphereWhy = "not drawn: no world seen (depth not the engine's?)";
            else if (!m_atmosphereDone)
                m_atmosphereWhy = "not drawn: the interface never started";
            else
                m_atmosphereWhy = "not drawn: the scene copy failed";
            m_frame = Counters();
            m_waterPrepared = false;
            m_afterOpaque = m_clearCopied = false;
            m_worldDrawn = m_atmosphereDone = m_cameraSeen = false;
            m_skySeen = false;
            m_cameraCandidateCount = 0;
        }

        // ---- The panel (Home) ----

        bool InitPanel()
        {
            if (m_panelReady)
                return true;
            if (m_panelFailed || !m_window)
                return false;
            IMGUI_CHECKVERSION();
            ImGui::CreateContext();
            ImGuiIO &io = ImGui::GetIO();
            io.IniFilename = nullptr;
            ImGui::StyleColorsDark();
            bool win32 = ImGui_ImplWin32_Init(m_window);
            bool dx9 = win32 && ImGui_ImplDX9_Init(real);
            if (!win32 || !dx9)
            {
                Log("panel: could not start (window %p: %s, Direct3D: %s)", static_cast<void *>(m_window),
                    win32 ? "ok" : "failed", dx9 ? "ok" : "failed");
                ImGui::DestroyContext();
                m_panelFailed = true;
                return false;
            }
            g_gameWndProc = reinterpret_cast<WNDPROC>(
                SetWindowLongPtrA(m_window, GWLP_WNDPROC, reinterpret_cast<LONG_PTR>(PanelWndProc)));
            m_panelReady = true;
            Log("panel ready");
            return true;
        }

        void ShutdownPanel()
        {
            if (!m_panelReady)
                return;
            if (g_gameWndProc)
                SetWindowLongPtrA(m_window, GWLP_WNDPROC, reinterpret_cast<LONG_PTR>(g_gameWndProc));
            ImGui_ImplDX9_Shutdown();
            ImGui_ImplWin32_Shutdown();
            ImGui::DestroyContext();
            m_panelReady = false;
        }

        void DrawPanel()
        {
            if (!InitPanel())
                return;
            // Home, read from the keyboard directly (the game may not pass every key to its window), while the game's
            // window is in front.
            // The panel is a Game Master's (the server says so as they log in): Home does nothing for players, and
            // the looks stay as locked in. A Game Master's own saved looks are read once, then.
            bool gm = Suite::GameMaster();
            if (gm && !m_gmLoaded)
            {
                m_gmLoaded = true;
                m_settings.Load();
                Log("game master: the panel (Home) and Emberforge.ini");
            }
            bool home = (GetAsyncKeyState(VK_HOME) & 0x8000) != 0;
            if (home && !m_homeDown && gm && GetForegroundWindow() == m_window)
                g_panel = !g_panel;
            if (!gm)
                g_panel = false;
            m_homeDown = home;
            // For the first seconds of play, a note that the engine is on.
            if (m_started == 0)
                m_started = GetTickCount();
            bool note = GetTickCount() - m_started < 10000;
            if (!g_panel && !note)
                return;
            ImGui_ImplDX9_NewFrame();
            ImGui_ImplWin32_NewFrame();
            ImGui::NewFrame();
            if (!g_panel)
            {
                ImGui::SetNextWindowPos(ImVec2(12, 12));
                ImGui::SetNextWindowBgAlpha(0.6f);
                ImGui::Begin("##note", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_AlwaysAutoResize |
                                 ImGuiWindowFlags_NoInputs | ImGuiWindowFlags_NoFocusOnAppearing);
                ImGui::TextUnformatted("Emberforge Engine " EMBERFORGE_ENGINE_VERSION " on. Home: its panel.");
                ImGui::End();
                ImGui::EndFrame();
                ImGui::Render();
                if (SUCCEEDED(real->BeginScene()))
                {
                    ImGui_ImplDX9_RenderDrawData(ImGui::GetDrawData());
                    real->EndScene();
                }
                return;
            }
            ImGui::GetIO().MouseDrawCursor = true;
            ImGui::SetNextWindowPos(ImVec2(40, 40), ImGuiCond_FirstUseEver);
            ImGui::SetNextWindowSize(ImVec2(540, 680), ImGuiCond_FirstUseEver);
            ImGui::Begin("Emberforge Engine " EMBERFORGE_ENGINE_VERSION, &g_panel);
            ImGui::TextUnformatted("What it sees each frame (Home: open/close)");
            ImGui::Separator();
            ImGui::Text("Device: Direct3D 9%s", m_pure ? " (pure: kept by the engine)" : "");
            ImGui::Text("Draws: %u in %u scenes", m_last.draws, m_last.scenes);
            ImGui::Text("Water draws: %u (%u drawn by the engine%s)", m_last.waterDraws, m_last.waterReplaced,
                        m_last.waterReplaced && !m_waterCopied ? ", no depth: plain" : "");
            ImGui::Text("Readable depth: %s", m_intz ? "yes" : "no (Emberforge.log says why)");
            ImGui::Checkbox("Keep the game's anti-aliasing (no water depth or atmosphere; Save, then restart)",
                            &m_settings.keepAntialiasing);
            ImGui::Text("Atmosphere: %s; camera %s (the haze's height; %d views seen)", m_atmosphereWhy,
                        m_cameraSeenLast ? "found" : "not found", m_cameraViews);
            WaterPanel();
            AtmospherePanel();
            ExperimentalPanel();
            if (ImGui::CollapsingHeader("Diagnostics"))
            {
                ImGui::Text("Render target changes: %u, depth clears: %u", m_last.targetChanges, m_last.depthClears);
                ImGui::Text("State blocks: %u", m_last.stateBlocks);
                if (ImGui::Button(m_capture == Capture::Idle ? "Capture one frame" : "Capturing..."))
                    RequestCapture();
                if (!m_capturePath.empty())
                    ImGui::TextWrapped("Last capture: %s", m_capturePath.c_str());
            }
            ImGui::Separator();
            if (ImGui::Button("Save"))
                m_settingsSaved = m_settings.Save();
            ImGui::SameLine();
            if (ImGui::Button("Load saved"))
                m_settings.Load();
            ImGui::SameLine();
            if (ImGui::Button("Defaults"))
                m_settings = Settings();
            if (m_settingsSaved)
            {
                ImGui::SameLine();
                ImGui::TextUnformatted("saved to Emberforge.ini");
            }
            ImGui::End();
            ImGui::EndFrame();
            ImGui::Render();
            if (SUCCEEDED(real->BeginScene()))
            {
                ImGui_ImplDX9_RenderDrawData(ImGui::GetDrawData());
                real->EndScene();
            }
        }

        void AtmospherePanel()
        {
            Settings &s = m_settings;
            if (!ImGui::CollapsingHeader("Atmosphere", ImGuiTreeNodeFlags_DefaultOpen))
                return;
            ImGui::PushItemWidth(220);
            ImGui::Checkbox("Engine atmosphere", &s.atmosphere);
            int show = static_cast<int>(s.show + 0.5f);
            ImGui::SameLine();
            ImGui::SetNextItemWidth(150);
            if (ImGui::Combo("Show", &show, "Everything\0Bloom alone\0Haze alone\0Night (blue: darkened)\0"
                                             "Lights' spill alone\0Point lights alone\0"
                                             "Ambient occlusion alone\0Experimental: shafts, sunward light\0"
                                             "Experimental: puddles (red), wet (green), snow (blue)\0"))
                s.show = static_cast<float>(show);
            ImGui::Checkbox("Compare: the left half untouched", &s.compare);
            ImGui::SeparatorText("Day and night");
            ImGui::Text("The game's haze brightness now: %.3f; night %.0f%%", m_hazeBrightness, m_night * 100.0f);
            ImGui::Checkbox("Night by the haze's brightness", &s.nightAuto);
            if (!s.nightAuto)
                ImGui::SliderFloat("Night (by hand)", &s.nightForce, 0.0f, 1.0f);
            ImGui::SliderFloat("Day above", &s.nightFrom, 0.0f, 1.0f, "%.3f");
            ImGui::SliderFloat("Full night below", &s.nightTo, 0.0f, 1.0f, "%.3f");
            ImGui::SliderFloat("Day's shade", &s.dayDark, 0.05f, 1.0f, "%.2f (1: none)");
            ImGui::SliderFloat("Sunlit kept from", &s.dayKeepFrom, 0.0f, 1.0f);
            ImGui::SliderFloat("Sunlit kept fully at", &s.dayKeepTo, 0.0f, 1.0f);
            ImGui::SliderFloat("Day shade's colour loss", &s.dayDesaturate, 0.0f, 1.0f);
            ImGui::ColorEdit3("Day shade's colour", s.dayShade, ImGuiColorEditFlags_NoInputs);
            ImGui::SliderFloat("Night's darkness", &s.nightDark, 0.05f, 1.0f, "%.2f (1: none)");
            ImGui::SliderFloat("Lights kept from", &s.keepFrom, 0.0f, 1.0f);
            ImGui::SliderFloat("Lights kept fully at", &s.keepTo, 0.0f, 1.0f);
            ImGui::SliderFloat("Night's colour loss", &s.nightDesaturate, 0.0f, 1.0f);
            ImGui::ColorEdit3("Night's blue", s.nightBlue, ImGuiColorEditFlags_NoInputs);
            ImGui::SeparatorText("Lights and bloom");
            ImGui::SliderFloat("Bloom", &s.bloom, 0.0f, 3.0f);
            ImGui::SliderFloat("Bloom threshold by day", &s.bloomThreshold, 0.0f, 1.0f);
            ImGui::SliderFloat("Bloom threshold by night", &s.bloomNightThreshold, 0.0f, 1.0f);
            ImGui::SliderFloat("Threshold softness", &s.bloomKnee, 0.01f, 0.5f);
            ImGui::SliderFloat("Sky's bloom", &s.bloomSky, 0.0f, 1.0f);
            ImGui::SliderFloat("Glow colour", &s.bloomColour, 0.0f, 2.0f);
            ImGui::SliderFloat("Glow reach", &s.bloomReach, 0.3f, 1.5f);
            ImGui::SliderFloat("Lights on the paths", &s.spill, 0.0f, 3.0f);
            ImGui::SliderFloat("Lights' halos in the haze", &s.halos, 0.0f, 3.0f);
            ImGui::SeparatorText("The scene's lamps (lamps, windows, fire, spells light what is about them)");
            ImGui::Checkbox("Lamps light their surroundings", &s.lamps);
            if (!m_emit || !m_where || !m_gather || !m_emitPs)
                ImGui::TextUnformatted("(not available: this card has no half-float targets)");
            ImGui::SliderFloat("Lamp light", &s.lampStrength, 0.0f, 5.0f);
            ImGui::SliderFloat("Lamp reach", &s.lampReach, 2.0f, 30.0f, "%.0f yards");
            ImGui::SliderFloat("Lamp threshold by day", &s.lampThreshold, 0.0f, 1.0f);
            ImGui::SliderFloat("Lamp threshold by night", &s.lampNightThreshold, 0.0f, 1.0f);
            ImGui::SeparatorText("Point lights (test)");
            ImGui::TextWrapped("Street lamps are found once a capture beside one shows their draw; the test light "
                               "stands ahead of the camera to judge the look.");
            ImGui::Checkbox("Point lights", &s.lights);
            ImGui::SameLine();
            ImGui::Checkbox("Test light ahead", &s.testLight);
            ImGui::ColorEdit3("Lamp colour", s.lightColour, ImGuiColorEditFlags_NoInputs);
            ImGui::SliderFloat("Light on surfaces", &s.lightStrength, 0.0f, 5.0f);
            ImGui::SliderFloat("Glow in the air", &s.lightGlow, 0.0f, 5.0f);
            ImGui::SliderFloat("Reach", &s.lightReach, 2.0f, 40.0f, "%.0f yards");
            ImGui::SliderFloat("Shown by day", &s.lightsByDay, 0.0f, 1.0f);
            ImGui::SeparatorText("Haze");
            float game[3] = {((m_worldFog >> 16) & 0xFF) / 255.0f, ((m_worldFog >> 8) & 0xFF) / 255.0f,
                             (m_worldFog & 0xFF) / 255.0f};
            ImGui::ColorEdit3("The game's haze colour now", game, ImGuiColorEditFlags_NoInputs |
                              ImGuiColorEditFlags_NoPicker);
            ImGui::Checkbox("Own haze colour", &s.hazeOwn);
            if (s.hazeOwn)
            {
                ImGui::SameLine();
                ImGui::ColorEdit3("##hazecolour", s.hazeColour, ImGuiColorEditFlags_NoInputs);
            }
            ImGui::TextUnformatted("By day");
            ImGui::SliderFloat("Day haze density", &s.dayHazeDensity, 0.0f, 3.0f, "%.2f per 100 yards");
            ImGui::SliderFloat("Day haze start", &s.dayHazeStart, 0.0f, 200.0f, "%.0f yards");
            ImGui::SliderFloat("Day haze most", &s.dayHazeMost, 0.0f, 1.0f);
            ImGui::SliderFloat("Day height falloff", &s.dayHazeFalloff, 0.0f, 0.2f, "%.3f per yard");
            ImGui::SliderFloat("Light glowing through the day haze", &s.dayHazeGlow, 0.0f, 4.0f);
            ImGui::TextUnformatted("By night");
            ImGui::SliderFloat("Haze density", &s.hazeDensity, 0.0f, 2.0f, "%.2f per 100 yards");
            ImGui::SliderFloat("Haze start", &s.hazeStart, 0.0f, 200.0f, "%.0f yards");
            ImGui::SliderFloat("Haze most", &s.hazeMost, 0.0f, 1.0f);
            ImGui::SliderFloat("Height falloff", &s.hazeFalloff, 0.0f, 0.2f, "%.3f per yard");
            ImGui::SliderFloat("Thickest below the eye", &s.hazeBelow, -50.0f, 100.0f, "%.0f yards");
            ImGui::SliderFloat("Haze's light by night", &s.hazeNightLight, 0.0f, 1.0f);
            ImGui::SliderFloat("Drifting mist", &s.mist, 0.0f, 1.0f);
            ImGui::SliderFloat("Mist size", &s.mistSize, 2.0f, 100.0f, "%.0f yards");
            ImGui::SliderFloat("Mist speed", &s.mistSpeed, 0.0f, 5.0f);
            ImGui::SeparatorText("Shading");
            ImGui::SliderFloat("Ambient occlusion", &s.ao, 0.0f, 1.5f);
            ImGui::SliderFloat("Its radius", &s.aoRadius, 0.5f, 8.0f, "%.1f yards");
            ImGui::SliderFloat("Its share by night", &s.aoNight, 0.0f, 1.0f);
            ImGui::SliderFloat("Warm highlights by day", &s.warmth, 0.0f, 0.3f);
            ImGui::SliderFloat("Cool shadows by day", &s.coolness, 0.0f, 0.3f);
            ImGui::SliderFloat("Sunlit air by day", &s.dayAir, 0.0f, 1.0f);
            ImGui::SeparatorText("Colour");
            ImGui::ColorEdit3("Day tint", s.dayTint, ImGuiColorEditFlags_NoInputs);
            ImGui::SameLine();
            ImGui::ColorEdit3("Night tint", s.nightTint, ImGuiColorEditFlags_NoInputs);
            ImGui::SliderFloat("Tint amount", &s.gradeTint, 0.0f, 1.0f);
            ImGui::SliderFloat("Saturation", &s.gradeSaturation, 0.0f, 2.0f);
            ImGui::SliderFloat("Contrast", &s.contrast, 0.5f, 1.5f);
            ImGui::SliderFloat("Exposure", &s.exposure, 0.5f, 2.0f);
            ImGui::SliderFloat("Highlights roll off from", &s.shoulder, 0.5f, 1.0f);
            ImGui::SliderFloat("Vignette", &s.vignette, 0.0f, 1.0f);
            ImGui::PopItemWidth();
        }

        void ExperimentalPanel()
        {
            Settings &s = m_settings;
            if (!ImGui::CollapsingHeader("Experimental lighting (.efex)"))
                return;
            ImGui::PushItemWidth(220);
            ImGui::Text("Now: %s", !Suite::Experimental() ? "off (.efex in chat turns it on)"
                                   : ExperimentalReady() ? "on" : "on, but this card cannot draw it (half floats)");
            ImGui::TextWrapped("The sun is found on screen as the sky's hottest spot; Show: Experimental marks it "
                               "red. Save keeps these for this computer.");
            ImGui::SeparatorText("Sun shafts");
            ImGui::SliderFloat("Shafts", &s.expShafts, 0.0f, 3.0f);
            ImGui::SliderFloat("Toward the sun", &s.expShaftReach, 0.1f, 1.0f);
            ImGui::SliderFloat("Sky brighter than", &s.expShaftThreshold, 0.0f, 0.95f);
            ImGui::SliderFloat("Decay per step", &s.expShaftDecay, 0.85f, 1.0f, "%.3f");
            ImGui::ColorEdit3("Shafts' colour", s.expShaftColour, ImGuiColorEditFlags_NoInputs);
            ImGui::SeparatorText("Light scattered toward the sun");
            ImGui::SliderFloat("Sunward light", &s.expScatter, 0.0f, 3.0f);
            ImGui::SliderFloat("How wide", &s.expScatterWidth, 0.25f, 3.0f);
            ImGui::ColorEdit3("Sunward colour", s.expScatterColour, ImGuiColorEditFlags_NoInputs);
            ImGui::SliderFloat("Sun follows the camera", &s.expFollow, 0.05f, 1.0f);
            ImGui::SliderFloat("Sun fades in and out", &s.expFade, 0.01f, 1.0f);
            ImGui::SeparatorText("Over the locked look");
            ImGui::SliderFloat("Vibrance", &s.expVibrance, 0.0f, 1.5f);
            ImGui::SliderFloat("Filmic curve", &s.expFilmic, 0.0f, 1.0f);
            ImGui::SliderFloat("Warm highlights", &s.expWarmth, 0.0f, 0.4f);
            ImGui::SliderFloat("Cool shadows", &s.expCoolness, 0.0f, 0.4f);
            ImGui::ColorEdit3("Golden day tint", s.expDayTint, ImGuiColorEditFlags_NoInputs);
            ImGui::SliderFloat("Its amount", &s.expTint, 0.0f, 1.0f);
            ImGui::SliderFloat("Ground fog (x the day haze)", &s.expGroundFog, 0.0f, 4.0f);
            ImGui::SliderFloat("Ground fog hugs the ground", &s.expFogFalloff, 0.0f, 0.2f, "%.3f per yard");
            ImGui::SliderFloat("Drifting wisps", &s.expMist, 0.0f, 1.0f);
            ImGui::SliderFloat("Wisps' speed", &s.expMistSpeed, 0.0f, 5.0f);
            WeatherPanel();
            ImGui::PopItemWidth();
        }

        void WeatherPanel()
        {
            Settings &s = m_settings;
            static const char *const kKinds[] = {"clear", "fog", "rain", "snow", "sandstorm", "storm"};
            const Suite::Weather &server = Suite::CurrentWeather();
            ImGui::SeparatorText("The zone's fog");
            ImGui::Text("Zone %u (the server's table, src/titan_commands.cpp)", server.zone);
            ImGui::SliderFloat("Zone's fog (1: as tuned)", &s.zoneFog, 0.0f, 2.0f);
            ImGui::Checkbox("Own fog for this zone (to tune it)", &m_fogOverride);
            if (m_fogOverride)
            {
                ImGui::ColorEdit3("Fog colour", m_fogOwn.fog, ImGuiColorEditFlags_NoInputs);
                ImGui::SliderFloat("Takes the colour", &m_fogOwn.fogTint, 0.0f, 1.0f);
                ImGui::SliderFloat("Thickness (x the haze)", &m_fogOwn.fogDensity, 0.0f, 5.0f);
                ImGui::SliderFloat("Hangs low (yards)", &m_fogOwn.fogHeight, 2.0f, 120.0f);
                ImGui::SliderFloat("Wisps", &m_fogOwn.fogMist, 0.0f, 1.0f);
                if (ImGui::Button("Write it to the log"))
                    Log("zone fog for zone %u: { %u, %.2ff, %.2ff, %.2ff, %.2ff, %.1ff, %.1ff, %.2ff }", server.zone,
                        server.zone, m_fogOwn.fog[0], m_fogOwn.fog[1], m_fogOwn.fog[2], m_fogOwn.fogTint,
                        m_fogOwn.fogDensity, m_fogOwn.fogHeight, m_fogOwn.fogMist);
            }
            else
                m_fogOwn = m_zone;
            if (server.minuteOfDay >= 0)
            {
                float minute = std::fmod(server.minuteOfDay + (GetTickCount() - server.minuteAt) / 60000.0f,
                                         1440.0f);
                ImGui::Text("The client's clock %02d:%02d: night %.0f%% (the haze reads %.0f%%)",
                            int(minute) / 60, int(minute) % 60, NightByClock() * 100.0f, m_night * 100.0f);
            }
            ImGui::SeparatorText("Indoors");
            ImGui::Text("Now: %s (%.0f%%)", server.indoors ? "indoors" : "outdoors", m_indoor * 100.0f);
            ImGui::SliderFloat("Lift the dark", &s.indoorLift, 0.0f, 1.5f);
            ImGui::SliderFloat("Haze indoors (x)", &s.indoorHaze, 0.0f, 1.0f);
            ImGui::SliderFloat("Exposure indoors", &s.indoorExposure, 0.5f, 2.0f);
            ImGui::SeparatorText("Weather");
            ImGui::Text("The server says: %s at %.0f%%", kKinds[server.kind <= 5 ? server.kind : 0],
                        server.intensity * 100.0f);
            ImGui::Combo("Preview", &m_wxPreview, "The server's\0Clear\0Fog\0Rain\0Snow\0Sandstorm\0Storm\0");
            if (m_wxPreview > 0)
                ImGui::SliderFloat("Preview's intensity", &m_wxPreviewIntensity, 0.0f, 1.0f);
            ImGui::Text("Wet %.0f%%, snow settled %.0f%%, fog %.0f%%, sand %.0f%%", m_wxWet * 100.0f,
                        m_wxCover * 100.0f, m_wxFog * 100.0f, m_wxSand * 100.0f);
            ImGui::SliderFloat("Fog weather", &s.wxFog, 0.0f, 2.0f);
            ImGui::SliderFloat("Rain: wet, darker ground", &s.wxWet, 0.0f, 2.0f);
            ImGui::SliderFloat("Puddles", &s.wxPuddles, 0.0f, 2.0f);
            ImGui::SliderFloat("Rain streaks", &s.wxRainStreaks, 0.0f, 2.0f);
            ImGui::SliderFloat("Snow settling", &s.wxSnowCover, 0.0f, 2.0f);
            ImGui::SliderFloat("Sandstorm", &s.wxSand, 0.0f, 2.0f);
            ImGui::ColorEdit3("Sand's colour", s.wxSandColour, ImGuiColorEditFlags_NoInputs);
            ImGui::SliderFloat("Lightning", &s.wxLightning, 0.0f, 2.0f);
            ImGui::SliderFloat("Clouds hide the sun", &s.wxOvercast, 0.0f, 1.0f);
        }

        void WaterPanel()
        {
            Settings &s = m_settings;
            if (!ImGui::CollapsingHeader("Water", ImGuiTreeNodeFlags_DefaultOpen))
                return;
            ImGui::PushItemWidth(220);
            ImGui::Checkbox("Engine water", &s.water);
            ImGui::SameLine();
            ImGui::Checkbox("Show it", &s.waterShow);
            ImGui::SeparatorText("Colour");
            ImGui::ColorEdit3("Tint colour", s.tint);
            ImGui::SliderFloat("Tint amount", &s.tintAmount, 0.0f, 1.0f);
            ImGui::SliderAngle("Hue shift", &s.hue, -180.0f, 180.0f);
            ImGui::SliderFloat("Saturation", &s.saturation, 0.0f, 2.0f);
            ImGui::SliderFloat("Brightness", &s.brightness, 0.0f, 2.0f);
            ImGui::SliderFloat("Murkiness", &s.murk, 0.0f, 3.0f, "%.2f per yard");
            ImGui::SliderFloat("Wave shading", &s.shading, 0.0f, 1.0f);
            ImGui::SliderFloat("Shallow water", &s.shallows, 0.0f, 1.0f);
            ImGui::SeparatorText("Rings (rocks, shores, you)");
            ImGui::SliderFloat("Rings", &s.rings, 0.0f, 1.0f);
            ImGui::SliderFloat("Ring spacing", &s.ringSpacing, 0.1f, 1.5f, "%.2f yards");
            ImGui::SliderFloat("Ring speed", &s.ringSpeed, 0.0f, 2.0f);
            ImGui::SliderFloat("Ring reach", &s.ringReach, 0.2f, 5.0f, "%.1f yards");
            ImGui::SeparatorText("Waves");
            ImGui::SliderFloat("Wave size", &s.waveSize, 0.5f, 20.0f, "%.1f yards");
            ImGui::SliderFloat("Wave height", &s.waveHeight, 0.0f, 1.0f);
            ImGui::SliderFloat("Wave speed", &s.waveSpeed, 0.0f, 3.0f);
            ImGui::SliderAngle("Wind direction", &s.wind, 0.0f, 360.0f);
            ImGui::SliderFloat("Spread", &s.spread, 0.0f, 1.0f);
            ImGui::SliderFloat("Small ripples", &s.ripples, 0.0f, 1.0f);
            ImGui::SliderFloat("Wave texture", &s.detail, 0.0f, 1.0f);
            ImGui::SliderFloat("Wave texture size", &s.detailSize, 0.5f, 30.0f, "%.1f yards");
            ImGui::SeparatorText("Reflections");
            ImGui::Checkbox("Mirror the city", &s.waterCity);
            ImGui::SliderFloat("Reflectiveness looking down", &s.reflectDown, 0.0f, 1.0f);
            ImGui::SliderFloat("Reflectiveness at a glance", &s.reflectGlance, 0.0f, 1.0f);
            ImGui::SliderFloat("Reflection brightness", &s.reflectBrightness, 0.0f, 2.0f);
            ImGui::SliderFloat("Distortion", &s.distortion, 0.0f, 3.0f);
            ImGui::SliderFloat("Sky brightness", &s.skyBrightness, 0.0f, 4.0f);
            ImGui::SliderFloat("Refraction", &s.refraction, 0.0f, 3.0f);
            ImGui::SliderFloat("Opacity (no depth)", &s.opacity, 0.0f, 1.0f);
            ImGui::SeparatorText("Sparkle");
            ImGui::SliderFloat("Sparkle", &s.sparkle, 0.0f, 3.0f);
            ImGui::SliderFloat("Sparkle size", &s.sparkleSize, 0.0f, 1.0f);
            ImGui::SliderAngle("Sun direction", &s.sunAzimuth, 0.0f, 360.0f);
            ImGui::SliderAngle("Sun height", &s.sunHeight, 5.0f, 90.0f);
            ImGui::PopItemWidth();
        }

        HWND m_window;
        bool m_pure = false;
        ULONG m_refs = 1;
        bool m_recordingBlock = false;

        IDirect3DSurface9 *m_rt[4] = {};
        IDirect3DSurface9 *m_ds = nullptr;
        DWORD m_rs[kRenderStates] = {};
        IDirect3DBaseTexture9 *m_tex[kStages] = {};
        void *m_vs = nullptr;
        void *m_ps = nullptr;
        std::unordered_map<void *, uint32_t> m_hashes;
        std::unordered_map<void *, std::vector<DWORD>> m_code;
        bool m_waterDumped = false, m_waterVersionLogged = false;
        uint32_t m_prefsVersion = 0;                        // the player's choices last applied (ApplyPrefs)
        bool m_gmLoaded = false;
        float m_vsc[kVertexConstants][4] = {};
        float m_vscWritten[kVertexConstants][4] = {};        // a capture's: the constants as last written
        std::unordered_map<void *, uint32_t> m_fingerprints;
        float m_psc[kPixelConstants][4] = {};
        D3DVIEWPORT9 m_viewport = {};
        DWORD m_fvf = 0;
        bool m_fvfLast = false;
        IDirect3DVertexDeclaration9 *m_declaration = nullptr;
        IDirect3DVertexBuffer9 *m_stream = nullptr;
        UINT m_streamOffset = 0, m_streamStride = 0;
        DWORD m_ss[kSamplers][kSamplerStates] = {};
        D3DMATRIX m_world = {}, m_view = {}, m_projection = {};
        std::unordered_set<void *> m_waterShaders;

        Settings m_settings;
        bool m_settingsSaved = false;
        IDirect3DSurface9 *m_autoDepth = nullptr;            // the game's automatic depth buffer (no reference kept)
        IDirect3DTexture9 *m_intz = nullptr, *m_scene = nullptr, *m_clear = nullptr, *m_distance = nullptr;
        IDirect3DSurface9 *m_intzSurface = nullptr;
        IDirect3DPixelShader9 *m_waterPs = nullptr, *m_distancePs = nullptr;
        UINT m_width = 0, m_height = 0;
        bool m_waterPrepared = false, m_waterCopied = false, m_waterLogged = false;
        // The see-through draws before the water (waterfalls, foam, spray): the scene copied as they begin (after the
        // last draw that wrote depth), so the water knows what they added.
        bool m_afterOpaque = false, m_clearCopied = false;
        double m_epoch = Seconds();
        IDirect3DPixelShader9 *m_brightPs = nullptr, *m_downPs = nullptr, *m_upPs = nullptr, *m_finalPs = nullptr;
        IDirect3DPixelShader9 *m_emitPs = nullptr, *m_wherePs = nullptr, *m_gatherPs = nullptr;
        IDirect3DVertexShader9 *m_passVs = nullptr;           // every pass's (CreateShaders)
        IDirect3DTexture9 *m_emit = nullptr, *m_where = nullptr, *m_gather = nullptr, *m_gatherLast = nullptr;
        bool m_gatherFresh = true;
        IDirect3DTexture9 *m_brightLast = nullptr;
        bool m_brightFresh = true;
        static constexpr float kBrightEase = 0.4f;          // how much of this frame's light is taken
        // The experimental lighting (.efex): the sun's search and its shafts.
        static constexpr UINT kSunCellsX = 64, kSunCellsY = 36;
        IDirect3DPixelShader9 *m_sunCellsPs = nullptr, *m_sunBlocksPs = nullptr, *m_sunFindPs = nullptr,
                              *m_shaftsPs = nullptr;
        IDirect3DTexture9 *m_sunCells = nullptr, *m_sunBlocks = nullptr, *m_sun[2] = {}, *m_shafts = nullptr;
        int m_sunLast = 0;                                   // which of m_sun holds the last frame's
        double m_sunTime = 0.0;
        // The weather as drawn (UpdateWeather): eased amounts, the zone's fog eased, the panel's preview and own fog.
        double m_weatherTime = 0.0, m_flashAt = 0.0, m_nextFlash = 0.0;
        float m_wxRain = 0.0f, m_wxWet = 0.0f, m_wxSnow = 0.0f, m_wxCover = 0.0f, m_wxSand = 0.0f, m_wxFog = 0.0f,
              m_wxStorm = 0.0f, m_flash = 0.0f, m_indoor = 0.0f;
        Suite::Weather m_zone, m_fogOwn, m_wxShown;
        bool m_fogOverride = false;
        int m_wxPreview = 0;
        float m_wxPreviewIntensity = 0.7f;
        bool m_experimentalShown = false;
        UINT m_emitWidth = 1, m_emitHeight = 1;
        static constexpr int kLevels = 5;                    // the light's levels: a half of the screen to a 32nd
        IDirect3DTexture9 *m_down[kLevels] = {}, *m_up[kLevels] = {};
        UINT m_levelWidth[kLevels] = {}, m_levelHeight[kLevels] = {};
        float m_night = 0.0f, m_hazeBrightness = 0.0f;
        double m_nightTime = 0.0;
        UINT m_rt0Width = 0, m_rt0Height = 0;
        bool m_worldDrawn = false, m_atmosphereDone = false, m_cameraSeen = false;
        bool m_cameraSeenLast = false;
        CameraCandidate m_cameraCandidates[kCameraCandidates] = {};
        int m_cameraCandidateCount = 0, m_cameraViews = 0;   // this frame's views; the last frame's count (panel)
        const char *m_atmosphereWhy = "not drawn yet";
        bool m_skySeen = false, m_cameraEver = false;
        float m_skyRotation[3][3] = {}, m_skyProjection[2] = {};
        float m_worldMinZ = 0.0f, m_worldMaxZ = 1.0f;
        DWORD m_worldFog = 0;
        float m_camera[4][4] = {}, m_cameraProjection[3] = {1.0f, 1.0f, 0.2f};

        Counters m_frame, m_last;
        Capture m_capture = Capture::Idle;
        FILE *m_file = nullptr;
        std::string m_capturePath;

        bool m_panelReady = false, m_panelFailed = false;
        bool m_homeDown = false;
        bool m_presentedByDevice = false, m_firstDraw = false;
        DWORD m_started = 0;
    };

    // ---- A swap chain: its Present shows a frame too ----

    class SwapChain final : public SwapChain9Forward
    {
    public:
        SwapChain(IDirect3DSwapChain9 *chain, Device *device) : SwapChain9Forward(chain), m_device(device) {}

        ULONG STDMETHODCALLTYPE Release() override
        {
            ULONG refs = real->Release();
            if (refs == 0)
                delete this;
            return refs;
        }

        HRESULT STDMETHODCALLTYPE Present(const RECT *source, const RECT *dest, HWND window, const RGNDATA *dirty,
                                          DWORD flags) override
        {
            SpellMods::Tick();
            Suite::Tick();
            if (!m_logged)
            {
                m_logged = true;
                Log("first frame shown (swap chain Present)");
            }
            if (g_device == m_device)
                m_device->OnPresent();
            return real->Present(source, dest, window, dirty, flags);
        }

        HRESULT STDMETHODCALLTYPE GetDevice(IDirect3DDevice9 **device) override
        {
            if (!device)
                return D3DERR_INVALIDCALL;
            m_device->AddRef();
            *device = m_device;
            return D3D_OK;
        }

    private:
        Device *m_device;
        bool m_logged = false;
    };

    HRESULT STDMETHODCALLTYPE Device::GetSwapChain(UINT index, IDirect3DSwapChain9 **chain)
    {
        HRESULT hr = real->GetSwapChain(index, chain);
        if (SUCCEEDED(hr) && chain && *chain)
        {
            Log("swap chain %u asked for", index);
            *chain = new SwapChain(*chain, this);
        }
        return hr;
    }

    HRESULT STDMETHODCALLTYPE Device::CreateAdditionalSwapChain(D3DPRESENT_PARAMETERS *params,
                                                                IDirect3DSwapChain9 **chain)
    {
        HRESULT hr = real->CreateAdditionalSwapChain(params, chain);
        if (SUCCEEDED(hr) && chain && *chain)
        {
            Log("additional swap chain created");
            *chain = new SwapChain(*chain, this);
        }
        return hr;
    }

    // ---- IDirect3D9: hands out our device ----

    class Direct3D9 final : public Direct3D9Forward
    {
    public:
        using Direct3D9Forward::Direct3D9Forward;

        HRESULT STDMETHODCALLTYPE QueryInterface(REFIID riid, void **object) override
        {
            Log("  IDirect3D9::QueryInterface %08lx-%04x", static_cast<unsigned long>(riid.Data1), riid.Data2);
            if (riid == IID_IUnknown || riid == IID_IDirect3D9)
            {
                AddRef();
                *object = this;
                return S_OK;
            }
            return real->QueryInterface(riid, object);
        }

        ULONG STDMETHODCALLTYPE Release() override
        {
            ULONG refs = real->Release();
            Log("  IDirect3D9::Release -> %lu", static_cast<unsigned long>(refs));
            if (refs == 0)
                delete this;
            return refs;
        }

        HRESULT STDMETHODCALLTYPE CreateDevice(UINT adapter, D3DDEVTYPE type, HWND focus, DWORD behavior,
                                               D3DPRESENT_PARAMETERS *params, IDirect3DDevice9 **device) override
        {
            PlainSamples(params);
            HRESULT hr = real->CreateDevice(adapter, type, focus, behavior, params, device);
            if (SUCCEEDED(hr) && device && *device)
            {
                HWND window = params && params->hDeviceWindow ? params->hDeviceWindow : focus;
                Log("CreateDevice: %ux%u %s, flags %08lx, focus %p, device window %p",
                    params ? params->BackBufferWidth : 0, params ? params->BackBufferHeight : 0,
                    params && params->Windowed ? "windowed" : "full screen", static_cast<unsigned long>(behavior),
                    static_cast<void *>(focus), params ? static_cast<void *>(params->hDeviceWindow) : nullptr);
                *device = new Device(*device, window, behavior, params);
            }
            else
            {
                Log("CreateDevice failed: %08lx", static_cast<unsigned long>(hr));
            }
            return hr;
        }
    };
}

// ---- Spell modifiers by class family (a classless Hero's talents in the client's costs and cooldowns) ----

#include "spellmods.cpp"

// ---- Macro targets for ground spells (/cast [@cursor] Blizzard) ----

#include "macros.cpp"

// ---- The Emberforge Effect Suite (.ees: the launcher's Suite window) ----

#include "suite.cpp"

// ---- Loaded ----

// The client keeps what the server told it about items, creatures and quests in Cache\WDB and never asks again: an
// answer from before an update (the Hearthstone's 30 min cooldown) outlived it. When the client patch changes
// (Data\enUS\patch-enUS-4.MPQ: its size and write time, kept in Cache\Emberforge.patch), Cache\WDB is cleared once,
// before the game reads it; the client asks the server afresh.
namespace
{
    void ClearFolder(const std::string &folder)
    {
        WIN32_FIND_DATAA found;
        HANDLE search = FindFirstFileA((folder + "\\*").c_str(), &found);
        if (search == INVALID_HANDLE_VALUE)
            return;
        do
        {
            std::string name = found.cFileName;
            if (name == "." || name == "..")
                continue;
            std::string path = folder + "\\" + name;
            if (found.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
                ClearFolder(path);
            else
                DeleteFileA(path.c_str());
        } while (FindNextFileA(search, &found));
        FindClose(search);
    }

    void FreshCacheOnNewPatch()
    {
        std::string game = GameFolder();
        WIN32_FILE_ATTRIBUTE_DATA info;
        if (!GetFileAttributesExA((game + "Data\\enUS\\patch-enUS-4.MPQ").c_str(), GetFileExInfoStandard, &info))
            return;
        char stamp[64];
        snprintf(stamp, sizeof(stamp), "%lu %lu %lu", info.nFileSizeLow, info.ftLastWriteTime.dwLowDateTime,
                 info.ftLastWriteTime.dwHighDateTime);
        std::string marker = game + "Cache\\Emberforge.patch";
        char last[64] = {};
        if (FILE *file = fopen(marker.c_str(), "r"))
        {
            if (!fgets(last, sizeof(last), file))
                last[0] = 0;
            fclose(file);
        }
        if (strcmp(last, stamp) == 0)
            return;
        ClearFolder(game + "Cache\\WDB");
        CreateDirectoryA((game + "Cache").c_str(), nullptr);
        if (FILE *file = fopen(marker.c_str(), "w"))
        {
            fputs(stamp, file);
            fclose(file);
        }
        Log("new client patch: Cache\\WDB cleared (the client asks the server afresh)");
    }
}

BOOL APIENTRY DllMain(HMODULE module, DWORD reason, LPVOID reserved)
{
    if (reason == DLL_PROCESS_ATTACH)
    {
        // The game loads d3d9.dll by name, checks the graphics card through it and frees it (FreeLibrary) before it
        // loads it again to draw: unloaded in between, the engine lost its place. Pinned, it stays for the game's life.
        HMODULE pinned = nullptr;
        GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_PIN | GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,
                           reinterpret_cast<LPCSTR>(&DllMain), &pinned);
        // A fresh log for each game start (the log is appended to while it runs).
        std::string path = GameFolder() + "Emberforge.log";
        if (FILE *fresh = fopen(path.c_str(), "w"))
            fclose(fresh);
        char exe[MAX_PATH] = {};
        GetModuleFileNameA(nullptr, exe, MAX_PATH);
        Log("Emberforge Engine %s loaded by %s%s", EMBERFORGE_ENGINE_VERSION, exe, pinned ? " (pinned)" : "");
        // Once: the game loads d3d9.dll more than once, but pinned, this runs at the first load only.
        static bool spellModsInstalled = false;
        if (!spellModsInstalled)
        {
            spellModsInstalled = true;
            FreshCacheOnNewPatch();
            SpellMods::Install();
            Macros::Install();
        }
    }
    else if (reason == DLL_PROCESS_DETACH)
    {
        SpellMods::Closing(reserved ? "the game ended" : "the engine unloaded");
        Log(reserved ? "game closed" : "unloaded");
    }
    (void)module;
    return TRUE;
}

// ---- What the game imports from d3d9.dll ----

extern "C"
{
    __declspec(dllexport) IDirect3D9 *WINAPI Direct3DCreate9(UINT sdk)
    {
        auto create = Real<IDirect3D9 *(WINAPI *)(UINT)>("Direct3DCreate9");
        if (!create)
        {
            Log("Windows' d3d9.dll not found");
            return nullptr;
        }
        IDirect3D9 *d3d = create(sdk);
        Log("Emberforge Engine %s started (Direct3DCreate9 %u: %s)", EMBERFORGE_ENGINE_VERSION, sdk,
            d3d ? "ok" : "failed");
        return d3d ? new Direct3D9(d3d) : nullptr;
    }

    __declspec(dllexport) HRESULT WINAPI Direct3DCreate9Ex(UINT sdk, IDirect3D9Ex **d3d)
    {
        // Not wrapped: frames drawn this way pass the engine by (the launcher sets the game's gxApi to "d3d9").
        Log("Direct3DCreate9Ex asked for: the game draws past the engine (its gxApi should be \"d3d9\")");
        auto create = Real<HRESULT(WINAPI *)(UINT, IDirect3D9Ex **)>("Direct3DCreate9Ex");
        return create ? create(sdk, d3d) : E_NOTIMPL;
    }

    __declspec(dllexport) int WINAPI D3DPERF_BeginEvent(D3DCOLOR color, LPCWSTR name)
    {
        auto f = Real<int(WINAPI *)(D3DCOLOR, LPCWSTR)>("D3DPERF_BeginEvent");
        return f ? f(color, name) : 0;
    }

    __declspec(dllexport) int WINAPI D3DPERF_EndEvent()
    {
        auto f = Real<int(WINAPI *)()>("D3DPERF_EndEvent");
        return f ? f() : 0;
    }

    __declspec(dllexport) DWORD WINAPI D3DPERF_GetStatus()
    {
        auto f = Real<DWORD(WINAPI *)()>("D3DPERF_GetStatus");
        return f ? f() : 0;
    }

    __declspec(dllexport) BOOL WINAPI D3DPERF_QueryRepeatFrame()
    {
        auto f = Real<BOOL(WINAPI *)()>("D3DPERF_QueryRepeatFrame");
        return f ? f() : FALSE;
    }

    __declspec(dllexport) void WINAPI D3DPERF_SetMarker(D3DCOLOR color, LPCWSTR name)
    {
        auto f = Real<void(WINAPI *)(D3DCOLOR, LPCWSTR)>("D3DPERF_SetMarker");
        if (f)
            f(color, name);
    }

    __declspec(dllexport) void WINAPI D3DPERF_SetOptions(DWORD options)
    {
        auto f = Real<void(WINAPI *)(DWORD)>("D3DPERF_SetOptions");
        if (f)
            f(options);
    }

    __declspec(dllexport) void WINAPI D3DPERF_SetRegion(D3DCOLOR color, LPCWSTR name)
    {
        auto f = Real<void(WINAPI *)(D3DCOLOR, LPCWSTR)>("D3DPERF_SetRegion");
        if (f)
            f(color, name);
    }
}
