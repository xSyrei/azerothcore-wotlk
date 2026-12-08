// Spell modifiers by class family (spellmods.cpp): a classless Hero's talents for every class's spells, in the
// client's costs, cooldowns, cast times and tooltips.
#pragma once

namespace SpellMods
{
    // Wow.exe 3.3.5a (12340) only: the client's spell modifier lookup replaced (DllMain).
    void Install();
    // Each frame: the server's list (opcode 0x51A), and the Suite's opcodes, listened for while the game is connected.
    void Tick();
    // The game is closing: the engine's handlers are left alone from now on.
    void Closing(const char *why);
}
