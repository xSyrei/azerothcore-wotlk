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

#ifndef MOD_TITAN_WILDCARD_H
#define MOD_TITAN_WILDCARD_H

#include "SharedDefines.h"
#include <string>
#include <vector>

class Player;
struct TalentEntry;

// Wildcard: how the classless Hero progresses (see wildcard.cpp), and the Classless window that
// shows it (classless.cpp, with the Emberforge_Classless client addon).
namespace Wildcard
{
    constexpr uint8 HERO_CLASS = CLASS_PALADIN;
    constexpr uint8 KIT_SIZE = 4;                   // abilities in the starting kit
    constexpr uint8 LOCK_LEVEL = 8;                 // the kit locks here and the tomes vanish (7: their last level)
    constexpr uint8 FIRST_ROLL_LEVEL = 8;           // level-up rolls alternate from here: a talent rank on even
                                                    // levels (8, 10...), an ability on odd ones (9, 11...)
    constexpr uint32 TALENT_TIER_LEVEL = 10, TALENT_TIER_LEVELS = 5;   // a talent tier's level: 10, 15, 20...
    constexpr uint8 CAPSTONE_LEVEL = 60;            // its roll is a capstone ability instead of a talent rank, and
                                                    // capstones are rolled there only
    constexpr uint32 TOME_OF_RANDOMIZATION = 910003;
    constexpr uint32 TOME_OF_SELECTION = 910004;
    // Classes the game lacks, with abilities of Emberforge's own (retail class ids). Their spec tabs
    // are skill lines of our own too, past the game's.
    constexpr uint8 CLASS_DEMON_HUNTER = 12;
    constexpr uint32 SKILL_HAVOC = 2000;
    constexpr uint32 SKILL_VENGEANCE = 2001;
    constexpr uint8 CLASS_MONK = 10;
    constexpr uint32 SKILL_BREWMASTER = 2002;
    constexpr uint32 SKILL_MISTWEAVER = 2003;
    constexpr uint32 SKILL_WINDWALKER = 2004;
    // Talent trees Heroes draw from: every playable class's, the Demon Hunter's and the Monk's (TalentTab rows of our
    // own, client-patch/patch_talents.py and patch_monk_talents.py).
    constexpr uint32 CLASSMASK_DEMON_HUNTER = 1 << (CLASS_DEMON_HUNTER - 1);
    constexpr uint32 CLASSMASK_MONK = 1 << (CLASS_MONK - 1);
    constexpr uint32 HERO_TALENT_CLASSMASK = CLASSMASK_ALL_PLAYABLE | CLASSMASK_DEMON_HUNTER | CLASSMASK_MONK;

    // The role a Hero plays, chosen in the Classless window: a buff that changes the threat they cause
    // (client-patch/patch_player.py). Kept in the character's settings.
    enum Role : uint8
    {
        ROLE_NONE,
        ROLE_MELEE,     // threat -50%
        ROLE_RANGED,    // threat -50%
        ROLE_HEALER,    // threat unchanged
        ROLE_TANK,      // threat +200%
        MAX_ROLES
    };

    constexpr uint8 RoleMask(Role role) { return uint8(1 << role); }
    // An ability or talent tagged with roles (RoleMask bits, 0: neutral) suits the player's role: Melee takes melee,
    // Ranged magic damage and bows and guns (the Hunter's), Healer heals and magic damage, Tank tanking and melee.
    // No role: all.
    bool SuitsRole(Player* player, uint8 roles);

    struct Rank
    {
        uint32 SpellId;
        uint8 Level;
    };

    struct Ability
    {
        std::vector<Rank> Ranks;    // in chain order, first rank first
        uint8 ClassId;              // a class whose trainer teaches it
        uint32 SkillLine;           // its class skill line (spec tab), 0 if none
        bool Offered;               // grantable / pickable; talent chains are only upgraded
        bool Banned;                // removed from the game for Heroes (see wildcard.cpp)
        bool Companion;             // only learned along with another ability (Tame Beast's pet spells)
        std::vector<uint32> Companions; // first ranks learned along with this one
        // What it needs first, as groups of first ranks: one ability of every group must be known (the
        // form or stance it is cast in, stealth, a pet, a combo point builder). Empty: nothing.
        std::vector<std::vector<uint32>> Requires;
        int8 ComboGroup = -1;       // the group of Requires that is "awards combo points" (a finisher's), or -1
        int8 ClassGroup = -1;       // the group of Requires that is "any other ability of its class" (Poisons'), or -1
        uint8 Roles = 0;            // RoleMask() bits of the roles it serves; 0: every role (buffs, utility)
        uint32 TalentId = 0;        // a talent's ability (Mortal Strike...): learned as an ability, never as a talent
        bool Capstone = false;      // rolled at CAPSTONE_LEVEL only (Bladestorm, Divine Storm...)
        uint8 CapstoneRoles = 0;    // RoleMask() bits of the roles whose capstone roll can give it
    };

    bool IsHero(Player const* player);
    std::vector<Ability> const& Abilities();
    // Name of one of our own skill lines (SKILL_HAVOC...), or nullptr.
    char const* CustomSkillLineName(uint32 skillLine);
    Ability const* FindAbility(uint32 firstRankSpellId);
    // A heal of an ability for the Healer role (its ranks, the spells they trigger, their scripted heals): the
    // healer's 30% less (rune_power.cpp).
    bool IsHealerHeal(uint32 spellId);

    int32 KnownRank(Player const* player, Ability const& ability);
    // The main stat a Hero's gear should carry for their role, from the abilities they know for it (not from what
    // they wear: a Hero who changes role still wears the old role's gear). Ranged: Agility if more of them are the
    // hunter's than a caster's, else Intellect; Melee and Tank: Agility if more are the rogue's, hunter's, druid's,
    // shaman's, Demon Hunter's or Monk's than the warrior's, paladin's or death knight's, else Strength; Healer:
    // Intellect. GEAR_STAT_UNKNOWN: no ability of the role known (or no role); go by their stats then.
    enum GearStat : uint8 { GEAR_STAT_STRENGTH, GEAR_STAT_AGILITY, GEAR_STAT_INTELLECT, GEAR_STAT_UNKNOWN };
    GearStat GearStatOf(Player* player);
    // Every group of ability.Requires has a known ability.
    bool MeetsRequirements(Player const* player, Ability const& ability);
    // The ability a reroll is taking away (nullptr: none): counted as gone by MeetsRequirements while its
    // replacement is rolled, so nothing needing it comes in its place (Ambush for the Stealth being rerolled).
    void SetRerolling(Ability const* ability);
    // Offered, not known, allowed for the player's race, available at the player's level and its
    // requirements met.
    bool CanLearn(Player const* player, Ability const& ability);
    // A pet summon of another family than the Hero's (Tame Beast for a demon summoner, and so on): one family.
    bool PetConflict(Player const* player, Ability const& ability);
    void Learn(Player* player, Ability const& ability, char const* what);
    // Learns a random learnable ability (not a capstone); the ability, or nullptr if none is left.
    Ability const* GrantRandom(Player* player, char const* what);
    // The odds of the next random ability roll (GrantRandom; not a capstone, a slotted card or a reroll's), every
    // ability that can come, likeliest first: its weight and its chance (0-1, a Healer's heal-only and any-ability
    // rolls combined). For the Classless window's odds panel.
    struct AbilityOdds
    {
        Ability const* Entry = nullptr;
        float Weight = 0.0f;
        float Chance = 0.0f;
        float RoleFactor = 1.0f;    // the role's own work (3), other work it may take (1), no role (0.5)
        bool BuildsOn = false;      // builds on what the Hero knows (x1.5)
        uint8 SchoolMatches = 0;    // known damage abilities of its school, up to 3 (x1.1 each)
        bool ResourceMatch = false; // spends a resource the Hero's abilities spend (x1.15)
        bool Utility = false;       // a teleport, portal or conjure (x0.1)
        bool Cooldown = false;      // a cooldown of 10 sec or more
    };
    struct OddsSummary
    {
        Role HeroRole = ROLE_NONE;
        uint32 Candidates = 0;      // abilities that can come
        bool OffRole = false;       // none suits the role: any
        uint8 HealOnlyPct = 0;      // a Healer's rolls: this share are heals only
        uint8 KitNeed = 0;          // the kit floor: only these role tags (RoleMask bits)
        bool NoCooldown = false;    // two cooldowns in a row: no cooldown next
    };
    std::vector<AbilityOdds> NextAbilityOdds(Player* player, OddsSummary& summary);
    // The same for the next talent roll (GrantTalent; a slotted Talent Card waiting comes first, as for abilities).
    struct TalentOdds
    {
        TalentEntry const* Entry = nullptr;
        uint8 Rank = 0;             // the rank it comes at (from 0: its top)
        float Weight = 0.0f;        // in its pool: an ability's own 4 (12 quickening casts), a class's scripted 1,
                                    // one for the role 1
        float Chance = 0.0f;
        uint8 Kind = 0;             // 3 improves an ability the Hero knows, 2 a scripted one of a class they have,
                                    // 1 for everyone that suits the role
        bool Speed = false;         // quickens casts (x3)
        bool Healing = false;       // in a Healer's healing pool
        bool Bear = false;          // a bear tank's own
    };
    struct TalentOddsSummary
    {
        Role HeroRole = ROLE_NONE;
        uint32 Linked = 0;          // talents improving what the Hero knows
        uint32 ForRole = 0;         // talents for everyone that suit the role
        uint32 Heals = 0;           // a Healer's healing talents
        uint8 HealPct = 0;          // the share of rolls a healing one (a Healer with any)
        uint8 BearPct = 0;          // the share of rolls a bear tank's own (Bear Form known, one still to come)
        uint8 LinkedPct = 0;        // of the rest, the share improving what the Hero knows
    };
    std::vector<TalentOdds> NextTalentOdds(Player* player, TalentOddsSummary& summary);
    // The active specialization's next slotted card not yet come (a Skill Card for GrantSlotted, a Talent Card for
    // GrantSlottedTalent), as a level-up roll gives it: the ability (nullptr: none waiting the Hero can learn now) /
    // whether one came. Rerolls give these first, until every slotted card has come.
    Ability const* GrantSlotted(Player* player);
    bool GrantSlottedTalent(Player* player, bool reveal);
    // Its faction's version for the player's race (Bloodlust or Heroism, Teleport: Shattrath's two): one each.
    bool FitsPlayer(Player const* player, Ability const& ability);
    // The talent's ability, when it is learned as one (TalentId), or nullptr.
    Ability const* TalentAbility(uint32 talentId);
    // Unlearns every rank of an ability, and its companion spells.
    void Unlearn(Player* player, Ability const& ability);
    // Unlearns every offered ability (the kit and later Wildcard abilities; talents stay).
    uint32 ClearAbilities(Player* player);
    // The Wildcard abilities the Hero knows (what picks and rolls give; not companions). Before the kit locks: the
    // kit, never more than KIT_SIZE with the picks left.
    uint32 KitAbilities(Player* player);
    // Prestige: forgets every Wildcard ability and talent and the count of what was granted, so the next level
    // change rolls a new kit, then every roll again (prestige.cpp).
    void Reset(Player* player);

    // Learns rank (from 0) of a talent the way Player::LearnTalent does once its checks pass; with reveal the
    // Classless window spins for it.
    // level: the level the roll is for (0: the player's).
    bool LearnTalentRank(Player* player, TalentEntry const* talentInfo, uint8 rank, bool reveal, uint8 level = 0);

    // Card slots (specs.cpp): the level a slotted card can come at. A Skill Card: its ability's first rank's level,
    // the first ability roll (FIRST_ROLL_LEVEL + 1) at the earliest. A Talent Card: its tier's (10, 15, 20...),
    // FIRST_ROLL_LEVEL at the earliest. Each roll from there gives the next slotted card of its kind instead of a
    // random one.
    uint8 AbilityUnlockLevel(Ability const& ability);
    uint8 TalentUnlockLevel(TalentEntry const* talentInfo);

    // Specializations (specs.cpp): learning without the chat lines, the catch-up of what the level is owed, a talent
    // roll that may not give one talent, a capstone roll, and one talent's ranks taken away.
    void SetQuiet(bool on);

    // A specialization change (specs.cpp): the buffs, pet and totems of abilities both specializations know stay;
    // the rest go. BeginSpecChange before the abilities are swapped (it returns the Hero's own buffs, which
    // unlearning removes), EndSpecChange after (the buffs still known put back, the summons no longer known gone).
    struct KeptAura
    {
        uint32 SpellId;
        int32 Duration;
        int32 MaxDuration;
        uint8 Charges;
        uint8 Stacks;
    };
    std::vector<KeptAura> BeginSpecChange(Player* player);
    void EndSpecChange(Player* player, std::vector<KeptAura> const& auras);
    void CatchUpNow(Player* player);
    void LearnQuiet(Player* player, Ability const& ability);
    bool GrantTalentExcept(Player* player, uint32 talentId, bool reveal);
    Ability const* GrantNewCapstone(Player* player);
    // Whether the Hero knows a capstone.
    bool KnowsCapstone(Player* player);

    // A targeted reroll's bad-luck protection (specs.cpp): the Eyes spent hunting one target (talent: a talent's,
    // else an ability's; targetSpell its first rank), kept until it comes or the Hero hunts another. Each try forces
    // it in with chance (spent / HUNT_GUARANTEE) squared, so it comes by HUNT_GUARANTEE Eyes at the latest.
    constexpr uint32 HUNT_GUARANTEE = 300;
    uint32 HuntSpent(Player* player, bool talent, uint32 targetSpell);
    // A target no roll gives now (what it needs is missing: Burnout with no spell, Furor with no form): a targeted
    // reroll still forces it in at this share of an average entry's chance each try (HUNT_OUTSIDE_SHARE / the
    // entries the roll can give), the pity on top. Window.lua shows the same.
    constexpr float HUNT_OUTSIDE_SHARE = 0.5f;
    float HuntOutsideChance(std::size_t possible);
    void SetHuntSpent(Player* player, bool talent, uint32 targetSpell, uint32 spent);
    float HuntForce(uint32 spent);
    // The target hunted now (0: none) and the Eyes spent on it.
    void HuntState(Player* player, bool& talent, uint32& targetSpell, uint32& spent);
    // Learns the ability again if it is not known (a reroll's new one, lost as the old one was unlearned).
    void Relearn(Player* player, Ability const& ability);
    uint8 TalentRank(Player const* player, TalentEntry const* talentInfo);
    uint8 RemoveTalent(Player* player, TalentEntry const* talentInfo);
    // The reroll blacklist (titan_reroll_blacklist): a name rerolled away is not rolled again for 25 rerolls.
    // Blacklist returns the name kept out ("" if none), Unblacklist takes it back, CountReroll counts one.
    std::string Blacklist(Player* player, uint32 spellId);
    void Unblacklist(Player* player, std::string const& name);
    void CountReroll(Player* player);

    uint32 GetPicks(Player* player);
    void SetPicks(Player* player, uint32 picks);
    bool IsKitLocked(Player const* player);

    Role GetRole(Player* player);
    // What a role rolls (.wildcardroles): its own abilities (weighed three times) and the others it may also take, by
    // name; capstones and abilities with no role (utility, for everyone) left out.
    std::pair<std::vector<std::string>, std::vector<std::string>> RolePool(Role role);
    // Sets the role and its buff; false (and nothing changed) in combat.
    bool SetRole(Player* player, Role role);
    // Puts the role's buff on, and takes the others off (login, resurrection).
    // The role's buff on the Hero, the others' off. fresh: put on again even if there (at login, on a change), so a
    // buff saved before its spell gained an effect has it (a loaded aura keeps the effects it was saved with).
    void ApplyRole(Player* player, bool fresh = false);
}

namespace Classless
{
    void SendState(Player* player);
    void SendKnown(Player* player);
    void Open(Player* player);
    // Plays the Wildcard roll for a granted ability.
    // level: the level the roll is for (several rolls from a jump of levels each say theirs).
    void Reveal(Player* player, Wildcard::Ability const& ability, uint8 level);
    // Shows the spin for a talent rank (rank counts from 1).
    void RevealTalent(Player* player, uint32 talentId, uint32 spellId, uint8 rank, uint8 level);
    // GMs only: spell ids on the tooltips (.spellids), kept per character.
    bool ShowsSpellIds(Player* player);
    void SetShowSpellIds(Player* player, bool show);
}

#endif
