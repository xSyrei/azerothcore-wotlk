// Macro targets for spells cast on the ground: /cast [@cursor] Blizzard, /cast [@player] Death and Decay,
// /cast [@target] Rain of Fire (and @self, @focus, @mouseover, @party1...: any unit the game knows). @mouse is
// @cursor too (the name players reach for; the client knows neither).
//
// The 3.3.5 client ignores a macro's unit for a ground spell: it shows the targeting circle and waits for a click.
// "cursor" it does not know at all: CastSpellByName (the Lua function every /cast ends in) refuses the unit and casts
// nothing. Its C function is wrapped here: given a unit, the spell is cast as without one, and if the client is then
// waiting for a ground click, the engine gives it one: at the unit's feet, or where the mouse points into the world.
//
// Wow.exe 3.3.5a (12340) addresses, found in its code:
// - 0x540310 CastSpellByName (Lua C function, cdecl lua_State*; first bytes push ebp; mov ebp, esp; sub esp, 0x2D0),
//   0x84DBD0 lua_gettop, 0x84DBF0 lua_settop, 0x84E0E0 lua_tolstring, 0x84E350 lua_pushstring.
// - 0xD3F4E4 the spell waiting for a ground click (0: none) and 0xD3F4E0 what it waits for (0x20 its destination,
//   0x40 its source); 0x80C340 Spell_C_HandleTerrainClick (cdecl: { guid, x, y, z } as the world frame's click
//   passes it, 0x527360); 0x806200 the cancel SpellStopTargeting calls (spell, 1, 1, 0x1B).
// - 0x60ABF0 a unit token to its guid (cdecl: token, uint64 *guid, 0; as UnitGUID), 0x4D4DB0 an object by guid
//   (cdecl: guid low, high, type mask, file, line), the object's GetPosition at its vtable + 0x2C (thiscall:
//   C3Vector *out, returns out).
// - 0xB7436C the world frame; the ray through the mouse its last hover test cast (0x4F9DA0, into the frame + 0x2E0:
//   start at + 0x2F8, end at + 0x304), and 0x77F310 the world's line test it used (cdecl: start, end, hit, float
//   *fraction (in: 1), flags 0x1000124, 0): what the mouse points at on the ground, as a click there would find.
//   The client casts that ray only when a mouse button goes down over the world (0x5FC610, 0x5FC6C0, 0x5FC780
//   call 0x4FA570), so a key press after moving the mouse found the last click's point: 0x4FA570 (thiscall on the
//   world frame, no arguments; the cursor's position from the frame's top + 0x1224) casts it afresh first.
#include "macros.h"

#include <windows.h>

#include <cstdint>
#include <cstring>

namespace
{
    void Log(const char *format, ...);

    constexpr uintptr_t CAST_SPELL_BY_NAME = 0x540310;
    constexpr uint8_t CAST_PROLOGUE[9] = { 0x55, 0x8B, 0xEC, 0x81, 0xEC, 0xD0, 0x02, 0x00, 0x00 };

    constexpr uintptr_t LUA_GETTOP = 0x84DBD0, LUA_SETTOP = 0x84DBF0, LUA_TOLSTRING = 0x84E0E0,
                        LUA_PUSHSTRING = 0x84E350;
    constexpr uintptr_t PENDING_SPELL = 0xD3F4E4, PENDING_NEEDS = 0xD3F4E0;
    constexpr uint32_t NEEDS_GROUND = 0x20 | 0x40;
    constexpr uintptr_t TERRAIN_CLICK = 0x80C340, CANCEL_TARGETING = 0x806200;
    constexpr uintptr_t UNIT_GUID = 0x60ABF0, OBJECT_BY_GUID = 0x4D4DB0;
    constexpr uint32_t TYPEMASK_UNIT = 0x8;
    constexpr uintptr_t WORLD_FRAME = 0xB7436C, RAY_START = 0x2F8, RAY_END = 0x304, CAST_MOUSE_RAY = 0x4FA570;
    constexpr uintptr_t LINE_TEST = 0x77F310;
    constexpr uint32_t LINE_TEST_FLAGS = 0x1000124;

    using LuaFunction = int(__cdecl *)(void *L);
    using GetTop = int(__cdecl *)(void *L);
    using SetTop = void(__cdecl *)(void *L, int index);
    using ToLString = char const *(__cdecl *)(void *L, int index, size_t *length);
    using PushString = void(__cdecl *)(void *L, char const *text);
    using TerrainClick = bool(__cdecl *)(void const *event);
    using CancelTargeting = void(__cdecl *)(void *spell, int, int, int);
    using UnitGuid = bool(__cdecl *)(char const *token, uint64_t *guid, int);
    using ObjectByGuid = void *(__cdecl *)(uint32_t low, uint32_t high, uint32_t mask, char const *file, int line);
    using GetPosition = float *(__thiscall *)(void *object, float *out);
    using CastMouseRay = void(__thiscall *)(void *frame);
    using LineTest = bool(__cdecl *)(float const *start, float const *end, float *hit, float *fraction,
                                     uint32_t flags, int);

    struct TerrainClickEvent
    {
        uint64_t Guid;
        float X, Y, Z;
        uint32_t Button;
    };

    LuaFunction g_castSpellByName = nullptr;

    bool GroundSpellPending()
    {
        return *reinterpret_cast<void **>(PENDING_SPELL)
            && (*reinterpret_cast<uint32_t *>(PENDING_NEEDS) & NEEDS_GROUND);
    }

    // Where the mouse points on the ground (false: at the sky, or no world).
    bool CursorPoint(float out[3])
    {
        auto frame = *reinterpret_cast<uintptr_t *>(WORLD_FRAME);
        if (!frame)
            return false;
        reinterpret_cast<CastMouseRay>(CAST_MOUSE_RAY)(reinterpret_cast<void *>(frame));   // where it is now
        float const *start = reinterpret_cast<float const *>(frame + RAY_START);
        float const *end = reinterpret_cast<float const *>(frame + RAY_END);
        if (start[0] == end[0] && start[1] == end[1] && start[2] == end[2])
            return false;
        float hit[3] = {}, fraction = 1.0f;
        if (!reinterpret_cast<LineTest>(LINE_TEST)(start, end, hit, &fraction, LINE_TEST_FLAGS, 0))
            return false;
        for (int i = 0; i < 3; ++i)
            out[i] = start[i] + (end[i] - start[i]) * fraction;
        return true;
    }

    // A unit's feet (false: no such unit near).
    bool UnitPoint(char const *token, float out[3])
    {
        uint64_t guid = 0;
        if (!reinterpret_cast<UnitGuid>(UNIT_GUID)(token, &guid, 0) || !guid)
            return false;
        void *object = reinterpret_cast<ObjectByGuid>(OBJECT_BY_GUID)(uint32_t(guid), uint32_t(guid >> 32),
                                                                     TYPEMASK_UNIT, __FILE__, __LINE__);
        if (!object)
            return false;
        auto position = (*reinterpret_cast<GetPosition **>(object))[0x2C / 4];
        float *at = position(object, out);
        if (at != out)
            memcpy(out, at, sizeof(float) * 3);
        return true;
    }

    int __cdecl CastSpellByNameHook(void *L)
    {
        auto getTop = reinterpret_cast<GetTop>(LUA_GETTOP);
        char const *given = getTop(L) >= 2 ? reinterpret_cast<ToLString>(LUA_TOLSTRING)(L, 2, nullptr) : nullptr;
        if (!given || !*given)
            return g_castSpellByName(L);

        // The unit, kept: the Lua string may go with the stack.
        char unit[64] = {};
        strncpy(unit, given, sizeof(unit) - 1);
        bool cursor = _stricmp(unit, "cursor") == 0 || _stricmp(unit, "mouse") == 0;
        if (cursor || _stricmp(unit, "self") == 0)
        {
            // The client knows neither: cast as without a unit (cursor) or on the player (self).
            reinterpret_cast<SetTop>(LUA_SETTOP)(L, 1);
            if (!cursor)
            {
                strcpy(unit, "player");
                reinterpret_cast<PushString>(LUA_PUSHSTRING)(L, unit);
            }
        }

        // Another ground spell still waiting for its click gives way to this one.
        if (GroundSpellPending())
            reinterpret_cast<CancelTargeting>(CANCEL_TARGETING)(*reinterpret_cast<void **>(PENDING_SPELL), 1, 1,
                                                                0x1B);

        int results = g_castSpellByName(L);
        if (!GroundSpellPending())
            return results;

        float point[3] = {};
        if (cursor ? CursorPoint(point) : UnitPoint(unit, point))
        {
            TerrainClickEvent click = { 0, point[0], point[1], point[2], 1 };
            reinterpret_cast<TerrainClick>(TERRAIN_CLICK)(&click);
        }
        // Nowhere to put it (the sky, no such unit): the circle stays for a click, as without a unit.
        return results;
    }
}

namespace Macros
{
    void Install()
    {
        if (reinterpret_cast<uintptr_t>(GetModuleHandleA(nullptr)) != 0x400000
            || memcmp(reinterpret_cast<void *>(CAST_SPELL_BY_NAME), CAST_PROLOGUE, sizeof(CAST_PROLOGUE)) != 0)
        {
            Log("macro ground targets: not Wow.exe 3.3.5a (12340), left alone");
            return;
        }
        // The original's first instructions (no relative ones), then a jump to the rest of it.
        auto *trampoline = static_cast<uint8_t *>(VirtualAlloc(nullptr, 32, MEM_COMMIT | MEM_RESERVE,
                                                                PAGE_EXECUTE_READWRITE));
        if (!trampoline)
            return;
        memcpy(trampoline, CAST_PROLOGUE, sizeof(CAST_PROLOGUE));
        trampoline[9] = 0xE9;
        int32_t back = int32_t(CAST_SPELL_BY_NAME + sizeof(CAST_PROLOGUE)
                               - (reinterpret_cast<uintptr_t>(trampoline) + 14));
        memcpy(trampoline + 10, &back, 4);
        g_castSpellByName = reinterpret_cast<LuaFunction>(trampoline);

        DWORD old = 0;
        auto *code = reinterpret_cast<uint8_t *>(CAST_SPELL_BY_NAME);
        if (!VirtualProtect(code, 5, PAGE_EXECUTE_READWRITE, &old))
            return;
        int32_t to = int32_t(reinterpret_cast<uintptr_t>(&CastSpellByNameHook) - (CAST_SPELL_BY_NAME + 5));
        code[0] = 0xE9;
        memcpy(code + 1, &to, 4);
        VirtualProtect(code, 5, old, &old);
        FlushInstructionCache(GetCurrentProcess(), code, 5);
        Log("macro ground targets: CastSpellByName wrapped (@cursor, @player, @target...)");
    }
}
