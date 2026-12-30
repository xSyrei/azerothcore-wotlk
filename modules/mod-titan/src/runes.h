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

#ifndef MOD_TITAN_RUNES_H
#define MOD_TITAN_RUNES_H

#include "Define.h"
#include <string>
#include <vector>

class Player;
class Spell;
class SpellInfo;
class Unit;

// Legendary Runes (runes.cpp): two runes per specialization (the first from level 5, the second from level 30),
// kept until a prestige or .unbindrune; each one's three modifiers change freely out of combat.
namespace LegendaryRunes
{
    // rune_power.cpp: the rune heal of this spell that last landed (on this thread: right after casting it), after
    // every bonus, 0 if the last was another's; what a rune's shield is multiplied by as it is made.
    uint32 LandedHeal(uint32 spellId);
    // A shield spell's whole power as it lands (rune power's for a rune shield, the balancing plan's): its amount
    // before it, from a heal that landed with all of its own.
    float ShieldPower(Player* player, uint32 shieldSpell);
    // Any rune's own damage spell (rune_power.h's list: what rune power raises as rune damage).
    bool IsRuneDamage(uint32 spellId);
    // Everything rune power and the balancing plan multiply a damage spell of the player's on this target by.
    float DamagePowerOn(Unit* target, Player* player, uint32 spellId);

    // The active specialization changed: its rune's auras on, the last one's (stacks, summons) gone.
    void OnSpecChanged(Player* player);
    // A prestige: every specialization's rune is cleared, to be chosen again from level 5.
    void OnPrestige(Player* player);
    // The active specialization's runes let go of (which: 1 the first, 2 the second, 0 both; modifiers too, their
    // auras and actions gone), the panel opened to bind again. false: none was bound.
    bool Unbind(Player* player, uint8 which);
    // .runedebug: the newest runes' steps (Icicles, the Ember, the phoenix) told to the Hero in chat, or no more.
    // true: now on.
    bool ToggleDebug(Player* player);
    // .titandiag: the rune state the server holds for the Hero (their Hollow Echoes, their Bound Spell's modifiers),
    // and the whole server's (players kept, modifiers watched), for finding what a restart puts right.
    std::vector<std::string> Diagnose(Player* player);
    // Whether .runedebug is on for the Hero.
    bool IsDebugging(Player* player);
    // Whether the Hero's bound rune is a healer's (its heals and shields 30% less: rune_power.cpp).
    bool HoldsHealerRune(Player* player);
    // A rune's taught ability in place of one the Hero knows (bases: first ranks, any one of them): taught while on
    // and a base is known (any rank), the base's buttons becoming it; else forgotten, its buttons the base's highest
    // known rank again.
    void ReplaceAbility(Player* player, uint32 taught, std::vector<uint32> const& bases, bool on);
    // The bases' ranks hidden (inactive: out of the spellbook, not castable, still known) or shown again as they were.
    void Conceal(Player* player, std::vector<uint32> const& bases, bool hide);
    // Every first rank a rune's taught ability stands in for (learning or forgetting one teaches again).
    bool IsReplacedBase(uint32 firstRank);
    // A rune's replacement ability counts as the one it replaces on its main target: while the hit spellId lands
    // there, it is base (Thunderbomb Stormstrike's main-hand hit, Magma Breaker Lava Lash, Ball Lightning Lightning
    // Bolt, Storm Lance Earth Shock), so whatever reacts to the base (other runes, the runes' wildcard effects)
    // reacts to it. CountHitAs(0, 0) ends it.
    void CountHitAs(uint32 spellId, uint32 base);
    // The first rank a spell's hit stands for: the base while it counts as one, else its own first rank.
    uint32 CountsAs(SpellInfo const* spellInfo);
    // Execute at any health on the target: Executioner's Crescendo (the Crimson Tempo) on the Hero, or the target
    // their Condemned with the Wounds the Sentence needs.
    bool FreesExecute(Player* player, Unit* target);
    // Kill Shot at any health on the target: the Coiled Serpent's Serpent's Mercy (10 Venom, once every 15 sec).
    bool FreesKillShot(Player* player, Unit* target);
    // Hammer of Wrath at any health on the target: the Final Verdict's Hammer's Sentence (8 sec on the target of a
    // Verdict that spent 5 Zeal). Without a target: whether such a window is open on any enemy.
    bool FreesHammerOfWrath(Player* player, Unit* target);
    // Backstab from any side: the Scarlet Craving's Unseen Blade (its client spell adds 15 to Backstab's cost), and
    // FreesPosition.
    bool FreesBackstab(Player* player);
    // Backstab, Ambush and Garrote from any side: the Veilblade's Secret Technique and Predator's Fury.
    bool FreesPosition(Player* player);
    // An original cast (not triggered), or a replacement's hit counting as its base.
    bool IsOriginal(Spell const* spell);
    // The ability (first rank) a spell stands for: a rune's replacement ability, and its own hit on one target, the
    // ability it replaces (Trueshot and its shot Aimed Shot, Reversion and its heals Renew...); else its own first
    // rank. What raises or reacts to the base (the runes' tiers and their effects) does the same to them.
    uint32 StandsFor(uint32 spellId);
    // The rune's replacement the Hero is taught for a base (first rank), else 0.
    uint32 TaughtFor(Player* player, uint32 firstRank);
    // A finisher spent points (any finisher, whichever class's or rune's: combo_points.cpp's Spent): the Duelist
    // loads a Round in the Chamber for each.
    void FinisherSpent(Unit* unit, uint8 points);
}

#endif
