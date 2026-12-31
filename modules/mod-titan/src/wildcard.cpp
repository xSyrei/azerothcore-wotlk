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
#include "cards.h"
#include "specs.h"
#include "global_talents.h"
#include "resource_talents.h"
#include "talent_mentions.h"
#include "Chat.h"
#include "DBCStores.h"
#include "DatabaseEnv.h"
#include "ObjectMgr.h"
#include "Pet.h"
#include "Player.h"
#include "Random.h"
#include "ScriptMgr.h"
#include "SpellAuras.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringFormat.h"
#include "Totem.h"
#include "Trainer.h"
#include "World.h"
#include "WorldSession.h"
#include <algorithm>
#include <array>
#include <bit>
#include <functional>
#include <set>
#include <span>
#include <string_view>
#include <unordered_map>
#include <unordered_set>

// Wildcard: how the classless Hero progresses.
//
// - Starting kit (levels 1-7): KIT_SIZE random abilities. The Tome of Randomization rerolls them and
//   the Tome of Selection clears them for KIT_SIZE picks in the Classless window (item_titan_tomes.cpp).
//   At LOCK_LEVEL the kit locks: unspent picks are filled at random and both tomes vanish.
// - From FIRST_ROLL_LEVEL the level-up rolls alternate: a random talent rank at 8, a random ability
//   at 9, a talent at 10, an ability at 11, and so on. A card slotted in the specialization (specs.cpp) takes a
//   roll's place once unlocked (AbilityUnlockLevel, TalentUnlockLevel): the next ability roll for a Skill Card, the
//   next talent roll for a Talent Card, the earliest unlocked first. Abilities come from every class trainer's list
//   (all 10 classes); talents from any class's trees (tier and prerequisite rules do not apply). The
//   talent UI cannot spend points on a Hero.
// - The role (Melee, Ranged, Healer, Tank: Classless window) puts on a buff changing the threat caused, and steers
//   the rolls: abilities are tagged by what they do (melee or ranged physical damage, magic damage, heals, taunts and
//   threat; ROLE_ABILITIES by name), and only those suiting the role are rolled (a tank any damage too); untagged
//   ones (buffs, utility, crowd control) suit everyone. Each is weighed by role (RoleWeight): the role's own work
//   three times as likely as the other damage a tank or healer may take, utility half. Tank-only abilities (Shear,
//   Shield Slam) never come to a damage dealer. Tome of Selection picks are free.
// - What an ability needs (Requires: a form, Stealth, a pet, a partner, Paired) is checked as it is rolled or
//   picked: an ability is never offered without it. Nothing the Hero has is ever taken for a need: rerolling away
//   what another needed (Stealth under Ambush) leaves that one known.
//   A talent the core scripts must name an ability the Hero knows in its words (talent_mentions.h).
// - Talent ranks go to talents for abilities the Hero knows: a talent modifying spells (its class masks) needs a
//   known ability it modifies; a scripted one (no masks, a dummy) a known ability of its class. When none is left,
//   generic ones: stat, damage, crit, healing, defense talents suiting the role, and talents teaching an ability
//   suiting it.
// - Talents' abilities (TALENT_ABILITIES) are abilities: rolled with them from their tier's level, never as talents.
//   Capstones (CAPSTONE_ABILITIES, CUSTOM_CAPSTONES) are rolled at CAPSTONE_LEVEL only: its roll is a capstone of
//   the Hero's role, not a talent rank.
// - Owned abilities upgrade to the best rank for the Hero's level by themselves.
// - An ability cast only in a form or stance (Swipe (Cat): Cat Form, Overpower: Battle Stance), only
//   in stealth (Ambush) or on a pet (Kill Command: Tame Beast) is only rolled or picked once the Hero
//   knows an ability giving that form, stealth or pet.
//
// Grants are caught up at login and on every level change, so a multi-level jump or a character
// that predates Wildcard gets everything it is owed. The number of abilities granted and the picks
// left are kept in the character's settings (EnablePlayerSettings = 1); talents are counted from the
// talents known. Spells of other classes' skill lines survive a relog only with
// ValidateSkillLearnedBySpells = 0.
namespace
{
    using namespace Wildcard;

    constexpr char const* SETTING_SOURCE = "mod-titan-wildcard";
    constexpr uint32 SETTING_ABILITIES_GRANTED = 0;
    constexpr uint32 SETTING_PICKS_LEFT = 1;
    constexpr uint32 SETTING_ROLE = 2;
    constexpr uint32 SETTING_CAPSTONE_GRANTED = 3;
    constexpr uint32 SETTING_REROLLS = 4;           // rerolls made: the blacklist's clock
    constexpr uint32 SETTING_COOLDOWN_STREAK = 5;   // ability rolls in a row that gave a cooldown
    constexpr uint32 SETTING_HUNT_TARGET = 6;       // a targeted reroll's target (HuntSpent): its first rank's spell
    constexpr uint32 SETTING_HUNT_SPENT = 7;        // and the Eyes spent on it so far
    constexpr uint32 HUNT_TALENT_BIT = 0x80000000;  // the target a talent's
    constexpr uint32 BLACKLIST_REROLLS = 25;        // a name rerolled away is not rolled for this many rerolls

    // Each Hero's blacklist: name (English, first rank's) -> the reroll count it lasts until (titan_reroll_blacklist).
    std::unordered_map<ObjectGuid::LowType, std::unordered_map<std::string, uint32>> blacklists;

    std::string FirstRankName(uint32 spellId)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
        return spellInfo && spellInfo->SpellName[0] ? spellInfo->GetFirstRankSpell()->SpellName[0] : "";
    }

    std::string EscapeName(std::string name)
    {
        CharacterDatabase.EscapeString(name);
        return name;
    }

    bool IsBlacklisted(Player* player, std::string const& name)
    {
        auto itr = blacklists.find(player->GetGUID().GetCounter());
        if (itr == blacklists.end())
            return false;
        auto entry = itr->second.find(name);
        return entry != itr->second.end()
            && player->GetPlayerSetting(SETTING_SOURCE, SETTING_REROLLS).value < entry->second;
    }

    // The roles' buffs, by Role (ROLE_NONE has none).
    constexpr std::array<uint32, MAX_ROLES> ROLE_SPELLS = { 0, 90603, 90604, 90605, 90606 };

    // Ability lists match spell names (English): every rank and faction version of a name counts. A
    // name that matches nothing is logged at startup.

    // Removed from the game for Heroes: never granted or listed, and unlearned at login from anyone
    // who has them (with a random replacement). Everything in the Runeforging skill line goes too.
    constexpr char const* BANNED_ABILITIES[] = {
        // Class mounts.
        "Summon Charger", "Charger", "Summon Warhorse", "Warhorse", "Summon Felsteed", "Felsteed",
        "Summon Dreadsteed", "Dreadsteed",
        // Tracking and scouting.
        "Track Beasts", "Track Humanoids", "Track Undead", "Track Hidden", "Track Elementals", "Track Demons",
        "Track Dragonkin", "Track Giants", "Sense Undead", "Sense Demons", "Eagle Eye", "Beast Lore",
        "Mind Vision", "Far Sight", "Eye of Kilrogg", "Sentry Totem",
        // Runeforging and its runes (also banned by skill line).
        "Runeforging", "Rune of Cinderglacier", "Rune of Razorice", "Rune of Spellbreaking",
        "Rune of Spellshattering", "Rune of Lichbane", "Rune of Swordbreaking", "Rune of Swordshattering",
        "Rune of the Fallen Crusader", "Rune of the Nerubian Carapace", "Rune of the Stoneskin Gargoyle",
        // Travel forms: movement only, nothing a build gets stronger from (every Hero rides from level 1).
        "Travel Form", "Aquatic Form", "Flight Form", "Swift Flight Form",
        // Others.
        "Ritual of Refreshment", "Divine Intervention", "Lesser Heal", "Disarm Trap", "Create Firestone",
    };

    // Available from level 1 (their first rank; later ranks keep their trainer levels). This includes
    // passives and talent abilities, which are otherwise never offered.
    constexpr char const* LEVEL_ONE_ABILITIES[] = {
        // Death Knight
        "Blood Strike", "Blood Presence", "Blood Boil", "Dark Command", "Icy Touch", "Frost Presence",
        "Runic Focus", "Death and Decay", "Plague Strike", "Death Coil", "Unholy Presence", "Death Strike",
        // Druid
        "Entangling Roots", "Thorns", "Wrath", "Moonfire", "Nature's Grasp", "Teleport: Moonglade",
        "Demoralizing Roar", "Cat Form", "Swipe (Bear)", "Rip", "Claw", "Prowl", "Bear Form", "Growl", "Maul",
        "Feral Charge", "Swipe (Cat)", "Rejuvenation", "Mark of the Wild", "Healing Touch",
        // Hunter
        "Auto Shot", "Hunter's Mark", "Serpent Sting", "Arcane Shot", "Concussive Shot", "Steady Shot",
        "Mongoose Bite", "Raptor Strike", "Tame Beast", "Aspect of the Monkey", "Aspect of the Hawk",
        // Mage
        "Frostbolt", "Frost Nova", "Frost Armor", "Fireball", "Fire Blast", "Polymorph", "Conjure Food",
        "Arcane Intellect", "Arcane Missiles", "Conjure Water", "Mage Armor",
        // Paladin
        "Devotion Aura", "Divine Protection", "Hammer of Justice", "Hand of Protection", "Righteous Fury",
        "Shield of Righteousness", "Blessing of Might", "Judgement of Light", "Crusader Strike", "Lay on Hands",
        "Holy Light", "Purify", "Seal of Wisdom", "Seal of Righteousness", "Consecration",
        // Priest
        "Renew", "Smite", "Resurrection", "Greater Heal", "Power Word: Shield", "Power Word: Fortitude", "Fade",
        "Shadow Word: Pain", "Mind Blast",
        // Rogue
        "Backstab", "Sinister Strike", "Gouge", "Sprint", "Evasion", "Pick Pocket", "Stealth", "Sap", "Mutilate",
        "Eviscerate", "Slice and Dice",
        // Shaman
        "Lightning Bolt", "Earthbind Totem", "Searing Totem", "Stoneclaw Totem", "Earth Shock", "Flame Shock",
        "Lightning Shield", "Rockbiter Weapon", "Flametongue Weapon", "Stoneskin Totem", "Strength of Earth Totem",
        "Stormstrike", "Healing Wave",
        // Warlock
        "Corruption", "Curse of Weakness", "Drain Soul", "Life Tap", "Fear", "Immolate", "Shadow Bolt",
        "Demon Skin", "Summon Imp", "Summon Voidwalker", "Summon Succubus", "Summon Felhunter", "Create Healthstone",
        // Warrior
        "Heroic Strike", "Charge", "Rend", "Hamstring", "Battle Stance", "Thunder Clap", "Battle Shout",
        "Victory Rush", "Defensive Stance", "Berserker Stance", "Taunt", "Shield Block", "Bloodrage", "Sunder Armor",
    };

    // Names in LEVEL_ONE_ABILITIES another class's ability shares: only this class's comes at level 1 (the Warlock's
    // Death Coil keeps its level, 32).
    struct LevelOneClass
    {
        char const* Name;
        uint8 ClassId;
    };

    constexpr LevelOneClass LEVEL_ONE_CLASS_ONLY[] = {
        { "Death Coil", CLASS_DEATH_KNIGHT },
    };

    // Talents learned as abilities (by name; their talent's rank 1 spell, or what it teaches: Mangle's Cat and Bear
    // versions), never as talents: rolled with the abilities from their tier's level (row 1: 10, ... row 11: 60) and
    // lit on their talent tree in the Classless window when known.
    constexpr char const* TALENT_ABILITIES[] = {
        // Death Knight
        "Mark of Blood", "Rune Tap", "Hysteria", "Heart Strike", "Dancing Rune Weapon", "Lichborne", "Deathchill",
        "Hungering Cold", "Unbreakable Armor", "Frost Strike", "Howling Blast", "Corpse Explosion", "Ghoul Frenzy",
        "Anti-Magic Zone", "Bone Shield", "Scourge Strike", "Summon Gargoyle", "Vampiric Blood",
        // Druid
        "Insect Swarm", "Moonkin Form", "Typhoon", "Force of Nature", "Starfall", "Feral Charge",
        "Mangle", "Berserk", "Survival Instincts", "Nature's Swiftness", "Swiftmend", "Tree of Life", "Wild Growth",
        // Hunter
        "Intimidation", "Bestial Wrath", "Beast Mastery", "Aimed Shot", "Readiness", "Trueshot Aura", "Silencing Shot",
        "Chimera Shot", "Scatter Shot", "Counterattack", "Wyvern Sting", "Black Arrow", "Explosive Shot",
        // Mage
        "Focus Magic", "Presence of Mind", "Arcane Power", "Slow", "Arcane Barrage", "Pyroblast", "Blast Wave",
        "Combustion", "Dragon's Breath", "Living Bomb", "Icy Veins", "Cold Snap", "Ice Barrier",
        "Summon Water Elemental", "Deep Freeze",
        // Paladin
        "Aura Mastery", "Divine Favor", "Holy Shock", "Divine Illumination", "Beacon of Light", "Divine Sacrifice",
        "Blessing of Sanctuary", "Holy Shield", "Avenger's Shield", "Hammer of the Righteous", "Seal of Command",
        "Repentance", "Divine Storm",
        // Priest
        "Inner Focus", "Power Infusion", "Pain Suppression", "Penance", "Desperate Prayer", "Lightwell",
        "Circle of Healing", "Guardian Spirit", "Mind Flay", "Silence", "Vampiric Embrace", "Shadowform",
        "Psychic Horror", "Vampiric Touch", "Dispersion",
        // Rogue
        "Cold Blood", "Hunger For Blood", "Riposte", "Blade Flurry", "Adrenaline Rush", "Killing Spree",
        "Ghostly Strike", "Preparation", "Hemorrhage", "Premeditation", "Shadowstep", "Shadow Dance",
        // Shaman
        "Elemental Mastery", "Totem of Wrath", "Thunderstorm", "Feral Spirit", "Riptide", "Earth Shield",
        "Tidal Force", "Mana Tide Totem", "Shamanistic Rage", "Lava Lash", "Cleanse Spirit",
        // Warlock
        "Curse of Exhaustion", "Dark Pact", "Unstable Affliction", "Haunt", "Soul Link", "Fel Domination",
        "Demonic Empowerment", "Summon Felguard", "Metamorphosis", "Shadowburn", "Conflagrate", "Shadowfury",
        "Chaos Bolt",
        // Warrior
        "Sweeping Strikes", "Mortal Strike", "Bladestorm", "Piercing Howl", "Death Wish", "Bloodthirst", "Heroic Fury",
        "Titan's Grip", "Last Stand", "Concussion Blow", "Vigilance", "Devastate", "Shockwave",
    };

    // Capstones: rolled at CAPSTONE_LEVEL only, and that level's roll is one of them (not a talent rank), one of the
    // Hero's role's. By name (the class abilities; Metamorphosis is the warlock's), and our own classes' by spell id.
    constexpr uint8 CAP_TANK = RoleMask(ROLE_TANK), CAP_HEALER = RoleMask(ROLE_HEALER);
    constexpr uint8 CAP_RANGED = RoleMask(ROLE_RANGED), CAP_MELEE = RoleMask(ROLE_MELEE);
    struct CapstoneName
    {
        char const* Name;
        uint8 Roles;
    };
    constexpr CapstoneName CAPSTONE_ABILITIES[] = {
        // Tank (Howling Blast and Summon Gargoyle: Melee too)
        { "Dancing Rune Weapon", CAP_TANK }, { "Howling Blast", CAP_TANK | CAP_MELEE },
        { "Hammer of the Righteous", CAP_TANK }, { "Shockwave", CAP_TANK }, { "Summon Gargoyle", CAP_TANK | CAP_MELEE },
        // Healer
        { "Wild Growth", CAP_HEALER }, { "Beacon of Light", CAP_HEALER }, { "Penance", CAP_HEALER },
        { "Guardian Spirit", CAP_HEALER }, { "Riptide", CAP_HEALER },
        // Ranged
        { "Starfall", CAP_RANGED }, { "Beast Mastery", CAP_RANGED }, { "Chimera Shot", CAP_RANGED },
        { "Explosive Shot", CAP_RANGED }, { "Arcane Barrage", CAP_RANGED }, { "Living Bomb", CAP_RANGED },
        { "Deep Freeze", CAP_RANGED }, { "Dispersion", CAP_RANGED }, { "Thunderstorm", CAP_RANGED },
        { "Chaos Bolt", CAP_RANGED }, { "Metamorphosis", CAP_RANGED }, { "Haunt", CAP_RANGED },
        // Melee
        { "Berserk", CAP_MELEE }, { "Divine Storm", CAP_MELEE }, { "Hunger For Blood", CAP_MELEE },
        { "Killing Spree", CAP_MELEE }, { "Shadow Dance", CAP_MELEE }, { "Feral Spirit", CAP_MELEE },
        { "Bladestorm", CAP_MELEE }, { "Titan's Grip", CAP_MELEE },
    };
    struct CustomCapstone
    {
        uint32 SpellId;
        uint8 Roles;
    };
    constexpr CustomCapstone CUSTOM_CAPSTONES[] = {
        { 90135, CAP_TANK },        // Spirit Bomb (Demon Hunter, Vengeance)
        { 90311, CAP_HEALER },      // Invoke Chi-Ji, the Red Crane (Monk, Mistweaver)
        { 90121, CAP_MELEE },       // Fel Barrage (Demon Hunter, Havoc)
        { 90329, CAP_MELEE },       // Storm, Earth, and Fire (Monk, Windwalker)
    };

    // Learned together with Tame Beast (and removed with it), at level 1 as it is, so a tamed pet can be called back,
    // dismissed, revived, healed and fed. They are not offered on their own.
    constexpr char const* TAME_BEAST = "Tame Beast";
    constexpr char const* TAME_BEAST_COMPANIONS[] = { "Call Pet", "Dismiss Pet", "Revive Pet", "Mend Pet", "Feed Pet" };
    // Call Pet and Dismiss Pet come from a quest, not a trainer, so they are not Wildcard abilities (found by name
    // above): taught with Tame Beast (TamerSpells) and gone with it. Revive Pet too, from level 1 (its trainer's
    // level is 30, which left a Hero below it with no way to bring a dead pet back).
    constexpr uint32 SPELL_TAME_BEAST = 1515;
    constexpr uint32 SPELL_COLD_BLOOD = 14177;     // "your next offensive ability": every class's (GlobalReach)
    // Talents (first ranks) whose words name a resource beside an effect needing none (resource_talents.h aside):
    // Predatory Strikes, Quick Recovery, Fel Vitality, Furor (its Rage and Energy come with the form itself, its
    // Intellect in Moonkin Form).
    constexpr uint32 RESOURCE_WORDS_ASIDE[] = { 16972, 31244, 18731, 17056 };
    constexpr uint32 TAMER_SPELLS[] = { 883, 2641, 982 }; // Call Pet, Dismiss Pet, Revive Pet

    // Group versions of a buff: learned with the buff once the Hero's level reaches them (the rank-ups give them, as a
    // trainer would), never rolled on their own, and gone with it.
    struct GroupVersion
    {
        char const* Single;
        char const* Group;
    };
    constexpr GroupVersion GROUP_VERSIONS[] = {
        { "Arcane Intellect", "Arcane Brilliance" }, { "Dalaran Intellect", "Dalaran Brilliance" },
        { "Power Word: Fortitude", "Prayer of Fortitude" }, { "Divine Spirit", "Prayer of Spirit" },
        { "Shadow Protection", "Prayer of Shadow Protection" }, { "Mark of the Wild", "Gift of the Wild" },
        { "Blessing of Might", "Greater Blessing of Might" }, { "Blessing of Wisdom", "Greater Blessing of Wisdom" },
        { "Blessing of Kings", "Greater Blessing of Kings" },
        { "Blessing of Sanctuary", "Greater Blessing of Sanctuary" },
        { "Demon Skin", "Demon Armor" },        // its later form, from Demon Armor's level
        { "Frost Armor", "Ice Armor" },         // its later form, from Ice Armor's level
    };

    // Abilities that need a pet without targeting it (those that do are found by their targets): the
    // abilities giving that pet.
    constexpr char const* HUNTER_PETS[] = { "Tame Beast" };
    constexpr char const* DEMONS[] = { "Summon Imp", "Summon Voidwalker", "Summon Succubus", "Summon Felhunter",
        "Summon Felguard" };
    constexpr char const* UNDEAD_MINIONS[] = { "Raise Dead" };
    struct NeedsPet
    {
        char const* Name;
        std::span<char const* const> Pets;
    };
    // Finishers whose scripts take the combo points (the Monk's, the Demon Hunter's: src/monk.cpp,
    // src/demon_hunter.cpp); the game's own say so in their spell (SpellInfo::NeedsComboPoints).
    constexpr char const* SCRIPTED_FINISHERS[] = {
        "Spinning Crane Kick", "Soul Cleave", "Spirit Bomb", "Soul Barrier",
    };
    // Not finishers though their spell says so: Overpower's point comes from the target dodging, not a builder.
    constexpr char const* NOT_FINISHERS[] = { "Overpower" };
    // Builders the core awards combo points for in code (SpellEffects.cpp), not by their spell's effect.
    constexpr char const* CODE_BUILDERS[] = { "Mangle (Cat)", "Hemorrhage" };

    constexpr NeedsPet PET_ABILITIES[] = {
        { "Kill Command", HUNTER_PETS }, { "Bestial Wrath", HUNTER_PETS }, { "Intimidation", HUNTER_PETS },
        { "Master's Call", HUNTER_PETS }, { "Eyes of the Beast", HUNTER_PETS },
        { "Health Funnel", DEMONS }, { "Demonic Empowerment", DEMONS }, { "Soul Link", DEMONS },
        { "Death Pact", UNDEAD_MINIONS }, { "Ghoul Frenzy", UNDEAD_MINIONS },
    };

    // Abilities that only work with another: rolled once the Hero knows one of its partners (as a finisher waits for a
    // combo point builder). By name, every rank and faction version.
    constexpr char const* IMMOLATES[] = { "Immolate", "Shadowflame" };
    constexpr char const* FROST_CHILLS[] = { "Frostbolt", "Frost Nova", "Cone of Cold", "Blizzard", "Frostfire Bolt" };
    constexpr char const* DISEASES[] = { "Icy Touch", "Plague Strike" };
    constexpr char const* HEALS_OVER_TIME[] = { "Rejuvenation", "Regrowth" };
    constexpr char const* FLAME_SHOCK[] = { "Flame Shock" };
    // Envenom spends the Deadly Poison on the target: the Poisons ability gives it (Deadly Poison is an item's spell).
    constexpr char const* POISONS[] = { "Poisons" };
    constexpr char const* CORRUPTIONS[] = { "Corruption", "Unstable Affliction" };
    constexpr char const* SHADOW_WORD_PAIN[] = { "Shadow Word: Pain" };
    // Fire Nova bursts from the shaman's fire totem: none down, it does nothing.
    constexpr char const* FIRE_TOTEMS[] = { "Searing Totem", "Magma Totem", "Flametongue Totem", "Fire Elemental Totem",
        "Totem of Wrath", "Frost Resistance Totem" };
    // Savage Roar is a Cat Form finisher (its data names no form: the client patch freed the stances).
    constexpr char const* CAT_FORM[] = { "Cat Form" };
    // A Judgement unleashes the Seal on the Paladin: with none up it does nothing. Every Seal a Hero can learn (the
    // factions' Seal of Vengeance and Corruption, Seal of Blood and of the Martyr).
    constexpr char const* SEALS[] = { "Seal of Righteousness", "Seal of Justice", "Seal of Light", "Seal of Wisdom",
        "Seal of Command", "Seal of Vengeance", "Seal of Corruption", "Seal of Blood", "Seal of the Martyr" };
    // Stealth's own openers; Cat Form's; demons; totems; the Hunter's shots (a bow's or gun's abilities); heals;
    // the Rogue's cooldowns Preparation finishes; the feral forms; magic damage spells for a caster's cooldown.
    constexpr char const* STEALTH[] = { "Stealth" };
    constexpr char const* ANY_TOTEM[] = { "Searing Totem", "Magma Totem", "Flametongue Totem", "Fire Elemental Totem",
        "Totem of Wrath", "Frost Resistance Totem", "Stoneskin Totem", "Stoneclaw Totem", "Strength of Earth Totem",
        "Earthbind Totem", "Tremor Totem", "Earth Elemental Totem", "Healing Stream Totem", "Mana Spring Totem",
        "Mana Tide Totem", "Poison Cleansing Totem", "Disease Cleansing Totem", "Cleansing Totem",
        "Fire Resistance Totem", "Windfury Totem", "Grace of Air Totem", "Wrath of Air Totem",
        "Nature Resistance Totem", "Grounding Totem", "Windwall Totem" };
    constexpr char const* HUNTER_SHOTS[] = { "Auto Shot", "Steady Shot", "Arcane Shot", "Aimed Shot", "Multi-Shot",
        "Serpent Sting", "Chimera Shot", "Explosive Shot", "Kill Shot", "Volley", "Concussive Shot", "Silencing Shot",
        "Scatter Shot", "Black Arrow" };
    constexpr char const* HEALS[] = { "Healing Wave", "Lesser Healing Wave", "Chain Heal", "Riptide", "Holy Light",
        "Flash of Light", "Holy Shock", "Heal", "Greater Heal", "Flash Heal", "Renew", "Prayer of Healing",
        "Circle of Healing", "Penance", "Binding Heal", "Prayer of Mending", "Healing Touch", "Regrowth",
        "Rejuvenation", "Nourish", "Lifebloom", "Wild Growth", "Swiftmend", "Vivify", "Soothing Mist",
        "Enveloping Mist", "Renewing Mist", "Essence Font" };
    constexpr char const* ROGUE_COOLDOWNS[] = { "Vanish", "Sprint", "Evasion", "Cold Blood", "Shadowstep" };
    constexpr char const* FERAL_FORMS[] = { "Cat Form", "Bear Form", "Dire Bear Form" };
    constexpr char const* MAGE_SPELLS[] = { "Fireball", "Frostbolt", "Arcane Missiles", "Arcane Blast", "Arcane Barrage",
        "Pyroblast", "Frostfire Bolt", "Fire Blast", "Scorch", "Ice Lance", "Living Bomb", "Arcane Explosion",
        "Blizzard", "Flamestrike", "Cone of Cold" };
    constexpr NeedsPet PAIRED_ABILITIES[] = {
        { "Ambush", STEALTH }, { "Garrote", STEALTH }, { "Cheap Shot", STEALTH }, { "Premeditation", STEALTH },
        { "Dash", CAT_FORM }, { "Fel Domination", DEMONS }, { "Totemic Recall", ANY_TOTEM },
        { "Aspect of the Dragonhawk", HUNTER_SHOTS }, { "Aspect of the Hawk", HUNTER_SHOTS },
        { "Trueshot Aura", HUNTER_SHOTS }, { "Tidal Force", HEALS }, { "Divine Favor", HEALS },
        { "Divine Illumination", HEALS }, { "Preparation", ROGUE_COOLDOWNS }, { "Leader of the Pack", FERAL_FORMS },
        { "Survival Instincts", FERAL_FORMS },
        { "Arcane Power", MAGE_SPELLS }, { "Presence of Mind", MAGE_SPELLS }, { "Icy Veins", MAGE_SPELLS },
        { "Combustion", MAGE_SPELLS },
        { "Conflagrate", IMMOLATES }, { "Ice Lance", FROST_CHILLS }, { "Deep Freeze", FROST_CHILLS },
        { "Obliterate", DISEASES }, { "Scourge Strike", DISEASES },
        { "Pestilence", DISEASES }, { "Heart Strike", DISEASES }, { "Swiftmend", HEALS_OVER_TIME },
        { "Lava Burst", FLAME_SHOCK }, { "Envenom", POISONS }, { "Haunt", CORRUPTIONS },
        { "Mind Flay", SHADOW_WORD_PAIN }, { "Fire Nova", FIRE_TOTEMS }, { "Savage Roar", CAT_FORM },
        { "Judgement of Light", SEALS }, { "Judgement of Wisdom", SEALS }, { "Judgement of Justice", SEALS },
    };

    // Abilities that belong with their class's others: rolled once the Hero knows any other ability of their class
    // (Poisons: a Rogue ability). The Classless window says "Requires a Rogue ability" (Ability::ClassGroup).
    constexpr char const* CLASS_ABILITIES[] = { "Poisons" };

    // A pet targeted by a class's ability: that class's pets.
    std::span<char const* const> ClassPets(uint8 classId)
    {
        switch (classId)
        {
            case CLASS_HUNTER: return HUNTER_PETS;
            case CLASS_WARLOCK: return DEMONS;
            case CLASS_DEATH_KNIGHT: return UNDEAD_MINIONS;
            default: return { };
        }
    }

    constexpr uint8 TAG_MELEE = RoleMask(ROLE_MELEE), TAG_RANGED = RoleMask(ROLE_RANGED);
    constexpr uint8 TAG_HEALER = RoleMask(ROLE_HEALER), TAG_TANK = RoleMask(ROLE_TANK);
    // A Healer's rolls: this share of them (abilities and talents) is a heal's, the rest anything a Healer takes.
    constexpr uint32 HEALER_HEALING_PCT = 70;

    // Roles tagged by hand where the spell data says too little (forms and stances, scripted spells). They replace
    // what the data says.
    struct RoleAbility
    {
        char const* Name;
        uint8 Roles;
    };
    constexpr RoleAbility ROLE_ABILITIES[] = {
        { "Defensive Stance", TAG_TANK }, { "Shield Block", TAG_TANK }, { "Shield Wall", TAG_TANK },
        { "Last Stand", TAG_TANK }, { "Bear Form", TAG_TANK }, { "Dire Bear Form", TAG_TANK },
        { "Frost Presence", TAG_TANK }, { "Righteous Fury", TAG_TANK }, { "Holy Shield", TAG_TANK },
        { "Righteous Defense", TAG_TANK }, { "Demon Spikes", TAG_TANK }, { "Soul Barrier", TAG_TANK },
        { "Holy Shock", TAG_HEALER | TAG_RANGED }, { "Penance", TAG_HEALER | TAG_RANGED },
        { "Invoke Chi-Ji, the Red Crane", TAG_HEALER }, { "Thunder Focus Tea", TAG_HEALER },
        { "Battle Stance", TAG_MELEE | TAG_TANK }, { "Berserker Stance", TAG_MELEE },
        { "Cat Form", TAG_MELEE }, { "Moonkin Form", TAG_RANGED }, { "Tree of Life", TAG_HEALER },
        { "Shadowform", TAG_RANGED }, { "Conjure Food", TAG_RANGED }, { "Conjure Water", TAG_RANGED },
        { "Conjure Refreshment", TAG_RANGED }, { "Cleanse Spirit", TAG_HEALER },
        // Buffs, auras and totems for one kind of fighting: their spells deal no damage and heal no one, so they
        // had no role and suited every Hero (Devotion Aura for a Ranged one).
        { "Devotion Aura", TAG_TANK | TAG_MELEE }, { "Retribution Aura", TAG_TANK | TAG_MELEE },
        { "Concentration Aura", TAG_HEALER | TAG_RANGED }, { "Blessing of Might", TAG_MELEE | TAG_TANK },
        { "Blessing of Wisdom", TAG_HEALER | TAG_RANGED }, { "Seal of Wisdom", TAG_HEALER | TAG_RANGED },
        { "Battle Shout", TAG_MELEE | TAG_TANK }, { "Commanding Shout", TAG_TANK | TAG_MELEE },
        { "Horn of Winter", TAG_MELEE | TAG_TANK }, { "Trueshot Aura", TAG_RANGED },
        { "Aspect of the Hawk", TAG_RANGED }, { "Aspect of the Monkey", TAG_MELEE | TAG_TANK },
        { "Aspect of the Viper", TAG_RANGED }, { "Thorns", TAG_TANK },
        { "Stoneskin Totem", TAG_TANK | TAG_MELEE }, { "Strength of Earth Totem", TAG_MELEE | TAG_TANK },
        { "Windfury Totem", TAG_MELEE | TAG_TANK }, { "Grace of Air Totem", TAG_MELEE },
        { "Mana Spring Totem", TAG_HEALER | TAG_RANGED }, { "Wrath of Air Totem", TAG_RANGED | TAG_HEALER },
        { "Flametongue Totem", TAG_RANGED | TAG_HEALER }, { "Totem of Wrath", TAG_RANGED },
        { "Rockbiter Weapon", TAG_MELEE | TAG_TANK }, { "Windfury Weapon", TAG_MELEE },
        { "Frostbrand Weapon", TAG_MELEE }, { "Earthliving Weapon", TAG_HEALER },
        { "Water Shield", TAG_HEALER | TAG_RANGED }, { "Arcane Intellect", TAG_RANGED | TAG_HEALER },
        { "Arcane Brilliance", TAG_RANGED | TAG_HEALER }, { "Divine Spirit", TAG_HEALER | TAG_RANGED },
        { "Inner Fire", TAG_HEALER | TAG_RANGED }, { "Frost Armor", TAG_RANGED }, { "Ice Armor", TAG_RANGED },
        { "Mage Armor", TAG_RANGED | TAG_HEALER }, { "Molten Armor", TAG_RANGED },
        { "Demon Skin", TAG_RANGED }, { "Demon Armor", TAG_RANGED }, { "Fel Armor", TAG_RANGED },
        // A tank's own (their data reads as a fighter's: Rage, a weapon's blow): a tank rolls them, a damage dealer
        // never. The Demon Hunter's Vengeance abilities are a tank's too (below), but Immolation Aura, anyone's.
        { "Shield Slam", TAG_TANK }, { "Revenge", TAG_TANK }, { "Devastate", TAG_TANK }, { "Taunt", TAG_TANK },
        { "Mocking Blow", TAG_TANK }, { "Challenging Shout", TAG_TANK }, { "Vigilance", TAG_TANK },
        { "Spell Reflection", TAG_TANK }, { "Avenger's Shield", TAG_TANK }, { "Hammer of the Righteous", TAG_TANK },
        { "Hand of Reckoning", TAG_TANK }, { "Rune Tap", TAG_TANK }, { "Vampiric Blood", TAG_TANK },
        { "Dark Command", TAG_TANK }, { "Bone Shield", TAG_TANK }, { "Maul", TAG_TANK }, { "Swipe (Bear)", TAG_TANK },
        { "Lacerate", TAG_TANK }, { "Growl", TAG_TANK }, { "Challenging Roar", TAG_TANK },
        { "Frenzied Regeneration", TAG_TANK }, { "Shear", TAG_TANK }, { "Soul Cleave", TAG_TANK },
        { "Spirit Bomb", TAG_TANK }, { "Fiery Brand", TAG_TANK }, { "Torment", TAG_TANK },
        { "Sigil of Chains", TAG_TANK }, { "Darkness", TAG_TANK }, { "Immolation Aura", TAG_TANK | TAG_MELEE },
        // A tank's threat tools whose damage is magic (Holy, Shadow, Frost): read as a caster's (Ranged), a tank
        // never rolled them (Avenger's Shield in over a thousand rolls). The tank's own, and a melee fighter's too.
        { "Consecration", TAG_TANK | TAG_MELEE }, { "Holy Wrath", TAG_TANK | TAG_MELEE },
        { "Shield of Righteousness", TAG_TANK }, { "Judgement of Light", TAG_TANK | TAG_MELEE },
        { "Judgement of Wisdom", TAG_TANK | TAG_MELEE }, { "Judgement of Justice", TAG_TANK | TAG_MELEE },
        { "Exorcism", TAG_TANK | TAG_MELEE | TAG_RANGED }, { "Death and Decay", TAG_TANK | TAG_MELEE },
        { "Blood Boil", TAG_TANK | TAG_MELEE }, { "Icy Touch", TAG_TANK | TAG_MELEE },
        { "Heart Strike", TAG_TANK | TAG_MELEE }, { "Rune Strike", TAG_TANK }, { "Thunder Clap", TAG_TANK | TAG_MELEE },
        { "Demoralizing Shout", TAG_TANK }, { "Demoralizing Roar", TAG_TANK }, { "Death Strike", TAG_TANK | TAG_MELEE },
        { "Pestilence", TAG_TANK | TAG_MELEE }, { "Cleave", TAG_TANK | TAG_MELEE },
        // Cooldowns for one kind of fighting (no damage or heal of their own: they suited everyone, Arcane Power for a
        // Melee Hero).
        { "Arcane Power", TAG_RANGED }, { "Icy Veins", TAG_RANGED }, { "Combustion", TAG_RANGED },
        { "Presence of Mind", TAG_RANGED }, { "Elemental Mastery", TAG_RANGED }, { "Evocation", TAG_RANGED },
        { "Inner Focus", TAG_HEALER | TAG_RANGED }, { "Power Infusion", TAG_HEALER | TAG_RANGED },
        { "Divine Favor", TAG_HEALER }, { "Tidal Force", TAG_HEALER }, { "Mana Tide Totem", TAG_HEALER },
        { "Nature's Swiftness", TAG_HEALER | TAG_RANGED }, { "Innervate", TAG_HEALER | TAG_RANGED },
        { "Divine Illumination", TAG_HEALER }, { "Aura Mastery", TAG_HEALER },
        { "Preparation", TAG_MELEE }, { "Adrenaline Rush", TAG_MELEE }, { "Blade Flurry", TAG_MELEE },
        { "Killing Spree", TAG_MELEE }, { "Cold Blood", TAG_MELEE }, { "Shadow Dance", TAG_MELEE },
        { "Recklessness", TAG_MELEE }, { "Death Wish", TAG_MELEE }, { "Sweeping Strikes", TAG_MELEE | TAG_TANK },
        { "Hysteria", TAG_MELEE | TAG_TANK }, { "Leader of the Pack", TAG_MELEE | TAG_TANK },
        { "Aspect of the Dragonhawk", TAG_RANGED }, { "Rapid Fire", TAG_RANGED }, { "Readiness", TAG_RANGED },
    };

    // What a spell does, as role tags: its damage (melee: Melee; ranged, a bow's or a gun's as a spell's: Ranged),
    // heals and shields on others (Healer), taunts and threat (Tank); spells it triggers count too.
    uint8 SpellRoles(SpellInfo const* spellInfo, uint8 depth = 0)
    {
        uint8 roles = 0;
        uint8 damage = spellInfo->DmgClass == SPELL_DAMAGE_CLASS_MELEE ? TAG_MELEE : TAG_RANGED;
        uint8 weapon = spellInfo->DmgClass == SPELL_DAMAGE_CLASS_RANGED ? TAG_RANGED : TAG_MELEE;
        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
        {
            bool onOthers = effect.TargetA.GetTarget() != TARGET_UNIT_CASTER;
            switch (effect.Effect)
            {
                case SPELL_EFFECT_SCHOOL_DAMAGE:
                case SPELL_EFFECT_HEALTH_LEECH:
                    roles |= damage;
                    break;
                case SPELL_EFFECT_WEAPON_DAMAGE:
                case SPELL_EFFECT_WEAPON_DAMAGE_NOSCHOOL:
                case SPELL_EFFECT_NORMALIZED_WEAPON_DMG:
                case SPELL_EFFECT_WEAPON_PERCENT_DAMAGE:
                    roles |= weapon;
                    break;
                case SPELL_EFFECT_HEAL:
                case SPELL_EFFECT_HEAL_PCT:
                case SPELL_EFFECT_HEAL_MAX_HEALTH:
                    if (onOthers)
                        roles |= TAG_HEALER;
                    break;
                case SPELL_EFFECT_ATTACK_ME:
                case SPELL_EFFECT_THREAT:
                    roles |= TAG_TANK;
                    break;
                case SPELL_EFFECT_TRIGGER_SPELL:
                    if (depth < 2)
                        if (SpellInfo const* triggered = sSpellMgr->GetSpellInfo(effect.TriggerSpell))
                            roles |= SpellRoles(triggered, depth + 1);
                    break;
                case SPELL_EFFECT_APPLY_AURA:
                    switch (effect.ApplyAuraName)
                    {
                        case SPELL_AURA_PERIODIC_DAMAGE:
                        case SPELL_AURA_PERIODIC_LEECH:
                        case SPELL_AURA_PERIODIC_DAMAGE_PERCENT:
                            roles |= damage;
                            break;
                        case SPELL_AURA_PERIODIC_HEAL:
                        case SPELL_AURA_SCHOOL_ABSORB:
                            if (onOthers)
                                roles |= TAG_HEALER;
                            break;
                        case SPELL_AURA_MOD_TAUNT:
                            roles |= TAG_TANK;
                            break;
                        case SPELL_AURA_MOD_THREAT:
                            if (effect.BasePoints > 0)
                                roles |= TAG_TANK;
                            break;
                        case SPELL_AURA_PERIODIC_TRIGGER_SPELL:
                            if (depth < 2)
                                if (SpellInfo const* triggered = sSpellMgr->GetSpellInfo(effect.TriggerSpell))
                                    roles |= SpellRoles(triggered, depth + 1);
                            break;
                        default:
                            break;
                    }
                    break;
                default:
                    break;
            }
        }
        return roles;
    }

    // An ability whose data shows no damage, heal or threat (Execute's script, Rapid Fire's haste, Bloodrage's Rage,
    // Readiness, a shout) still belongs to a kind of fighting, or it went to every role, a Healer's Execute: Melee and
    // Tank for what spends Rage, runes or Runic Power and the Warrior's and Death Knight's; Melee for what spends
    // Energy, the Rogue's and melee attacks; Ranged for the Hunter's (theirs is the bow: Rapid Fire, Readiness,
    // Concussive Shot, traps), what spends Focus and ranged attacks; Healer and Ranged for a heal on oneself
    // (Desperate Prayer). The rest (the casters' buffs and utility) stays for everyone.
    uint8 FallbackRoles(uint8 classId, SpellInfo const* spellInfo)
    {
        switch (spellInfo->PowerType)
        {
            case POWER_RAGE:
            case POWER_RUNIC_POWER:
                return TAG_MELEE | TAG_TANK;
            case POWER_ENERGY:
                return TAG_MELEE;
            case POWER_FOCUS:
                return TAG_RANGED;
            default:
                break;
        }
        if (spellInfo->RuneCostID)
            return TAG_MELEE | TAG_TANK;
        switch (classId)
        {
            case CLASS_WARRIOR:
            case CLASS_DEATH_KNIGHT:
                return TAG_MELEE | TAG_TANK;
            case CLASS_ROGUE:
                return TAG_MELEE;
            case CLASS_HUNTER:
                return TAG_RANGED;
            default:
                break;
        }
        if (spellInfo->DmgClass == SPELL_DAMAGE_CLASS_MELEE)
            return TAG_MELEE;
        if (spellInfo->DmgClass == SPELL_DAMAGE_CLASS_RANGED)
            return TAG_RANGED;
        if (spellInfo->HasEffect(SPELL_EFFECT_HEAL) || spellInfo->HasEffect(SPELL_EFFECT_HEAL_PCT)
            || spellInfo->HasEffect(SPELL_EFFECT_HEAL_MAX_HEALTH) || spellInfo->HasAura(SPELL_AURA_PERIODIC_HEAL))
            return TAG_HEALER | TAG_RANGED;
        return 0;
    }

    // Magic damage read as a caster's (Ranged) though the class fights in melee with it: the Death Knight's Icy Touch
    // and Death Coil, the Paladin's Judgements and Exorcism, the Shaman's shocks, the Demon Hunter's fel. A melee
    // class's (Death Knight, Warrior, Rogue, Demon Hunter): its fighter's roles instead (a tank's too but the
    // Rogue's); the Paladin's: a fighter's and a tank's besides; a hybrid caster's instant one (Shaman, Druid, Monk:
    // a shock, Moonfire): a fighter's besides. A spell with a cast time stays a caster's. ROLE_ABILITIES still has the
    // last word.
    uint8 HybridRoles(uint8 classId, SpellInfo const* spellInfo, uint8 roles)
    {
        if (!(roles & TAG_RANGED) || spellInfo->DmgClass != SPELL_DAMAGE_CLASS_MAGIC)
            return roles;
        switch (classId)
        {
            case CLASS_DEATH_KNIGHT:
            case CLASS_WARRIOR:
            case CLASS_DEMON_HUNTER:
                return uint8((roles & ~TAG_RANGED) | TAG_MELEE | TAG_TANK);
            case CLASS_ROGUE:
                return uint8((roles & ~TAG_RANGED) | TAG_MELEE);
            case CLASS_PALADIN:
                return uint8(roles | TAG_MELEE | TAG_TANK);
            case CLASS_SHAMAN:
            case CLASS_DRUID:
            case CLASS_MONK:
                return spellInfo->CastTimeEntry && spellInfo->CastTimeEntry->CastTime <= 0 && !spellInfo->IsChanneled()
                    ? uint8(roles | TAG_MELEE) : roles;
            default:
                return roles;
        }
    }

    // Whether a spell heals and whether it damages, by its own effects or (viaTriggers) the spells it triggers too:
    // Arcane Missiles' and Penance's bolts, Tranquility's and Hurricane's ticks.
    void HealsAndDamages(SpellInfo const* spell, bool viaTriggers, bool& heals, bool& damages, uint8 depth = 0)
    {
        heals = heals || spell->HasEffect(SPELL_EFFECT_HEAL) || spell->HasEffect(SPELL_EFFECT_HEAL_PCT)
            || spell->HasAura(SPELL_AURA_PERIODIC_HEAL);
        damages = damages || spell->HasEffect(SPELL_EFFECT_SCHOOL_DAMAGE)
            || spell->HasAura(SPELL_AURA_PERIODIC_DAMAGE) || spell->HasAura(SPELL_AURA_PERIODIC_LEECH)
            || spell->HasEffect(SPELL_EFFECT_HEALTH_LEECH);
        if (!viaTriggers || depth >= 1)
            return;
        for (SpellEffectInfo const& effect : spell->GetEffects())
            if (effect.IsEffect(SPELL_EFFECT_TRIGGER_SPELL) || effect.IsEffect(SPELL_EFFECT_TRIGGER_MISSILE)
                || effect.IsAura(SPELL_AURA_PERIODIC_TRIGGER_SPELL)
                || effect.IsAura(SPELL_AURA_PERIODIC_TRIGGER_SPELL_WITH_VALUE))
                if (SpellInfo const* triggered = sSpellMgr->GetSpellInfo(effect.TriggerSpell))
                    HealsAndDamages(triggered, true, heals, damages, depth + 1);
    }

    // A talent whose words reach every spell of a kind (global_talents.h): -1 when it is not one, else whether its
    // modifiers reach checkSpell (any class's: titan_global_talents). viaTriggers (the Wildcard pool): a spell
    // dealing its damage or healing through the spells it triggers counts too; its modifiers reach those.
    int GlobalReach(uint32 talentSpellId, SpellInfo const* checkSpell, bool viaTriggers = false)
    {
        static std::unordered_map<uint32, GlobalTalents::Entry> const entries = []
        {
            std::unordered_map<uint32, GlobalTalents::Entry> map;
            for (GlobalTalents::Entry const& entry : GlobalTalents::ENTRIES)
                map[entry.SpellId] = entry;
            return map;
        }();
        // Cold Blood: "your next offensive ability", every class's (a direct hit of any kind, melee or spell).
        if (talentSpellId == SPELL_COLD_BLOOD)
        {
            if (checkSpell->IsPassive())
                return 0;
            for (SpellEffectInfo const& effect : checkSpell->GetEffects())
                if (effect.IsEffect(SPELL_EFFECT_SCHOOL_DAMAGE) || effect.IsEffect(SPELL_EFFECT_WEAPON_DAMAGE)
                    || effect.IsEffect(SPELL_EFFECT_WEAPON_DAMAGE_NOSCHOOL)
                    || effect.IsEffect(SPELL_EFFECT_NORMALIZED_WEAPON_DMG)
                    || effect.IsEffect(SPELL_EFFECT_WEAPON_PERCENT_DAMAGE))
                    return 1;
            return 0;
        }
        auto itr = entries.find(talentSpellId);
        if (itr == entries.end())
            return -1;
        if (checkSpell->IsPassive())
            return 0;

        bool heals = false, damages = false;
        HealsAndDamages(checkSpell, viaTriggers, heals, damages);
        switch (itr->second.Kind)
        {
            case GlobalTalents::HEALING:
                return heals ? 1 : 0;
            case GlobalTalents::SPELLS:
                return checkSpell->DmgClass == SPELL_DAMAGE_CLASS_MAGIC && (heals || damages) ? 1 : 0;
            case GlobalTalents::SCHOOL:
                return damages && (checkSpell->SchoolMask & itr->second.School) ? 1 : 0;
            case GlobalTalents::MELEE:
                return checkSpell->DmgClass == SPELL_DAMAGE_CLASS_MELEE ? 1 : 0;
            case GlobalTalents::RANGED:
                return checkSpell->DmgClass == SPELL_DAMAGE_CLASS_RANGED ? 1 : 0;
            case GlobalTalents::PERIODIC:
                return checkSpell->HasAura(SPELL_AURA_PERIODIC_DAMAGE) || checkSpell->HasAura(SPELL_AURA_PERIODIC_LEECH)
                    || checkSpell->HasAura(SPELL_AURA_PERIODIC_HEAL) ? 1 : 0;
            case GlobalTalents::HOT:
                return checkSpell->HasAura(SPELL_AURA_PERIODIC_HEAL) ? 1 : 0;
        }
        return 0;
    }

    // The resources a talent gives or raises (1 << power type): energizing (itself or a spell it triggers), more of a
    // resource or its regeneration. 0: none.
    uint32 ResourcePowers(SpellInfo const* spellInfo, uint8 depth = 0)
    {
        uint32 powers = 0;
        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
        {
            auto power = [&effect]() -> uint32
            {
                return effect.MiscValue >= 0 && effect.MiscValue < MAX_POWERS ? 1u << effect.MiscValue : 0u;
            };
            switch (effect.Effect)
            {
                case SPELL_EFFECT_ENERGIZE:
                case SPELL_EFFECT_ENERGIZE_PCT:
                    powers |= power();
                    break;
                case SPELL_EFFECT_TRIGGER_SPELL:
                    if (depth < 1)
                        if (SpellInfo const* triggered = sSpellMgr->GetSpellInfo(effect.TriggerSpell))
                            powers |= ResourcePowers(triggered, depth + 1);
                    break;
                case SPELL_EFFECT_APPLY_AURA:
                    switch (effect.ApplyAuraName)
                    {
                        case SPELL_AURA_MOD_INCREASE_ENERGY:
                        case SPELL_AURA_MOD_INCREASE_ENERGY_PERCENT:
                        case SPELL_AURA_MOD_POWER_REGEN:
                        case SPELL_AURA_MOD_POWER_REGEN_PERCENT:
                        case SPELL_AURA_PERIODIC_ENERGIZE:
                            powers |= power();
                            break;
                        case SPELL_AURA_PROC_TRIGGER_SPELL:
                        case SPELL_AURA_PERIODIC_TRIGGER_SPELL:
                            if (depth < 1)
                                if (SpellInfo const* triggered = sSpellMgr->GetSpellInfo(effect.TriggerSpell))
                                    powers |= ResourcePowers(triggered, depth + 1);
                            break;
                        default:
                            break;
                    }
                    break;
                default:
                    break;
            }
        }
        return powers;
    }

    // Talents for a resource whose data shows none (a dummy the core scripts): the powers they are for, any of them.
    std::pair<char const*, uint32> const SCRIPTED_RESOURCE_TALENTS[] = {
        { "Relentless Strikes", 1u << POWER_ENERGY },
        { "Endless Rage", 1u << POWER_RAGE },
        { "King of the Jungle", (1u << POWER_ENERGY) | (1u << POWER_RAGE) },
        { "Primal Precision", 1u << POWER_ENERGY },
        { "Overkill", 1u << POWER_ENERGY },
    };

    bool WearsShield(Player* player)
    {
        Item* offhand = player->GetItemByPos(INVENTORY_SLOT_BAG_0, EQUIPMENT_SLOT_OFFHAND);
        return offhand && offhand->GetTemplate()->Class == ITEM_CLASS_ARMOR
            && offhand->GetTemplate()->SubClass == ITEM_SUBCLASS_ARMOR_SHIELD;
    }

    bool WieldsThrown(Player* player)
    {
        Item* ranged = player->GetItemByPos(INVENTORY_SLOT_BAG_0, EQUIPMENT_SLOT_RANGED);
        return ranged && ranged->GetTemplate()->Class == ITEM_CLASS_WEAPON
            && ranged->GetTemplate()->SubClass == ITEM_SUBCLASS_WEAPON_THROWN;
    }

    // A generic talent's role tags, from the stats it raises (0: any role).
    uint8 StatTalentRoles(SpellInfo const* spellInfo)
    {
        uint8 roles = 0;
        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
        {
            if (!effect.IsEffect(SPELL_EFFECT_APPLY_AURA))
                continue;
            switch (effect.ApplyAuraName)
            {
                case SPELL_AURA_MOD_DAMAGE_DONE:
                case SPELL_AURA_MOD_DAMAGE_PERCENT_DONE:
                    if (effect.MiscValue & SPELL_SCHOOL_MASK_NORMAL)
                        roles |= TAG_MELEE | TAG_TANK;
                    if (effect.MiscValue & SPELL_SCHOOL_MASK_MAGIC)
                        roles |= TAG_RANGED | TAG_HEALER;
                    break;
                case SPELL_AURA_MOD_HEALING_PCT:
                case SPELL_AURA_MOD_HEALING_DONE:
                case SPELL_AURA_MOD_HEALING_DONE_PERCENT:
                    roles |= TAG_HEALER;
                    break;
                // Spell power from a stat (MiscValueB the damage's, MiscValue the healing's): from Strength
                // (Touched by the Light) a Tank's or melee fighter's, from any other a caster's.
                case SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT:
                case SPELL_AURA_MOD_SPELL_HEALING_OF_STAT_PERCENT:
                {
                    int32 stat = effect.ApplyAuraName == SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT
                        ? effect.MiscValueB : effect.MiscValue;
                    if (stat == STAT_STRENGTH)
                        roles |= TAG_TANK | TAG_MELEE;
                    else
                        roles |= effect.ApplyAuraName == SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT
                            ? TAG_RANGED | TAG_HEALER : TAG_HEALER;
                    break;
                }
                case SPELL_AURA_MOD_SPELL_CRIT_CHANCE:
                case SPELL_AURA_MOD_SPELL_CRIT_CHANCE_SCHOOL:
                case SPELL_AURA_MOD_SPELL_HIT_CHANCE:
                case SPELL_AURA_MOD_CASTING_SPEED_NOT_STACK:
                    roles |= TAG_RANGED | TAG_HEALER;
                    break;
                case SPELL_AURA_MOD_WEAPON_CRIT_PERCENT:
                case SPELL_AURA_MOD_HIT_CHANCE:
                case SPELL_AURA_MOD_ATTACK_POWER_PCT:
                case SPELL_AURA_MOD_MELEE_HASTE:
                case SPELL_AURA_MOD_EXPERTISE:
                case SPELL_AURA_MOD_ATTACK_POWER_OF_STAT_PERCENT:
                    roles |= TAG_MELEE | TAG_TANK;
                    break;
                // A bow's or a gun's: the Hunter's, a Ranged Hero's.
                case SPELL_AURA_MOD_RANGED_ATTACK_POWER_PCT:
                case SPELL_AURA_MOD_RANGED_ATTACK_POWER_OF_STAT_PERCENT:
                case SPELL_AURA_MOD_RANGED_HASTE:
                    roles |= TAG_RANGED;
                    break;
                case SPELL_AURA_MOD_RESISTANCE_PCT:
                case SPELL_AURA_MOD_BASE_RESISTANCE_PCT:
                case SPELL_AURA_MOD_DODGE_PERCENT:
                case SPELL_AURA_MOD_PARRY_PERCENT:
                case SPELL_AURA_MOD_BLOCK_PERCENT:
                case SPELL_AURA_MOD_SHIELD_BLOCKVALUE_PCT:
                case SPELL_AURA_MOD_INCREASE_HEALTH_PERCENT:
                case SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN:
                    roles |= TAG_TANK;
                    break;
                case SPELL_AURA_MOD_TOTAL_STAT_PERCENTAGE:
                case SPELL_AURA_MOD_PERCENT_STAT:
                    switch (effect.MiscValue)
                    {
                        case STAT_STRENGTH: roles |= TAG_MELEE | TAG_TANK; break;
                        case STAT_AGILITY: roles |= TAG_MELEE; break;
                        case STAT_STAMINA: roles |= TAG_TANK; break;
                        case STAT_INTELLECT: roles |= TAG_RANGED | TAG_HEALER; break;
                        case STAT_SPIRIT: roles |= TAG_HEALER; break;
                        default: break;
                    }
                    break;
                default:
                    break;
            }
        }
        return roles;
    }

    // A passive defensive talent: dodge, parry, block, armor, health, Stamina, or "% less damage taken". Several
    // classes share these names (Toughness in five trees, Anticipation and Deflection in four, Thick Hide in two),
    // and a Hero rolling from every tree stacked them: a Hero holds one talent of each such name (BuildTalentPool,
    // DropDuplicateDefenses).
    bool DefensiveTalent(SpellInfo const* spellInfo)
    {
        if (!spellInfo || !spellInfo->IsPassive())
            return false;
        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
        {
            if (!effect.IsEffect(SPELL_EFFECT_APPLY_AURA) || effect.SpellClassMask)
                continue;
            switch (effect.ApplyAuraName)
            {
                case SPELL_AURA_MOD_RESISTANCE_PCT:
                case SPELL_AURA_MOD_BASE_RESISTANCE_PCT:
                case SPELL_AURA_MOD_DODGE_PERCENT:
                case SPELL_AURA_MOD_PARRY_PERCENT:
                case SPELL_AURA_MOD_BLOCK_PERCENT:
                case SPELL_AURA_MOD_SHIELD_BLOCKVALUE_PCT:
                case SPELL_AURA_MOD_INCREASE_HEALTH_PERCENT:
                case SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN:
                    return true;
                case SPELL_AURA_MOD_TOTAL_STAT_PERCENTAGE:
                case SPELL_AURA_MOD_PERCENT_STAT:
                    if (effect.MiscValue == STAT_STAMINA)
                        return true;
                    break;
                default:
                    break;
            }
        }
        return false;
    }

    // Every player always knows Pick Lock, with Lockpicking at its maximum for their level.
    constexpr uint32 SPELL_PICK_LOCK = 1804;
    constexpr uint32 SPELL_DRUID_GROWL = 6795;
    constexpr uint32 SPELL_CALL_PET = 883;

    // Emberforge's own abilities (no trainer teaches them): the spells are in spell_dbc
    // (data/sql/db-world/titan_demon_hunter_spells.sql) and the client patch (patch_spells.py). Their levels follow
    // their power, over the whole 1-60 the way the classes' own do: the builders and spenders from 1, the major
    // cooldowns late (Metamorphosis and Revival at 50, as the classes' big talent abilities), the capstones at 60.
    struct CustomAbility
    {
        uint32 SpellId;
        uint8 ClassId;
        uint32 SkillLine;
        uint8 Level;
    };
    constexpr CustomAbility CUSTOM_ABILITIES[] = {
        { 90100, CLASS_DEMON_HUNTER, SKILL_HAVOC, 1 },      // Demon's Bite
        { 90101, CLASS_DEMON_HUNTER, SKILL_HAVOC, 1 },      // Chaos Strike
        { 90103, CLASS_DEMON_HUNTER, SKILL_HAVOC, 1 },      // Fel Rush
        { 90111, CLASS_DEMON_HUNTER, SKILL_HAVOC, 6 },      // Throw Glaive
        { 90102, CLASS_DEMON_HUNTER, SKILL_HAVOC, 16 },     // Blade Dance
        { 90114, CLASS_DEMON_HUNTER, SKILL_HAVOC, 20 },     // Consume Magic
        { 90109, CLASS_DEMON_HUNTER, SKILL_HAVOC, 22 },     // Vengeful Retreat
        { 90113, CLASS_DEMON_HUNTER, SKILL_HAVOC, 28 },     // Blur
        { 90112, CLASS_DEMON_HUNTER, SKILL_HAVOC, 30 },     // Chaos Nova
        { 90105, CLASS_DEMON_HUNTER, SKILL_HAVOC, 34 },     // Eye Beam
        { 90116, CLASS_DEMON_HUNTER, SKILL_HAVOC, 50 },     // Fel Metamorphosis
        { 90121, CLASS_DEMON_HUNTER, SKILL_HAVOC, 60 },     // Fel Barrage
        { 90119, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 1 },  // Immolation Aura
        { 90124, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 1 },  // Shear
        { 90125, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 1 },  // Soul Cleave
        { 90129, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 8 },  // Torment
        { 90127, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 14 }, // Demon Spikes
        { 90117, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 24 }, // Felblade
        { 90132, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 32 }, // Sigil of Chains
        { 90128, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 36 }, // Fiery Brand
        { 90138, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 44 }, // Soul Barrier
        { 90118, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 48 }, // Darkness
        { 90135, CLASS_DEMON_HUNTER, SKILL_VENGEANCE, 60 }, // Spirit Bomb
        { 90300, CLASS_MONK, SKILL_MISTWEAVER, 1 },         // Soothing Mist
        { 90301, CLASS_MONK, SKILL_MISTWEAVER, 1 },         // Vivify
        { 90302, CLASS_MONK, SKILL_MISTWEAVER, 6 },         // Renewing Mist
        { 90309, CLASS_MONK, SKILL_MISTWEAVER, 12 },        // Detox
        { 90303, CLASS_MONK, SKILL_MISTWEAVER, 18 },        // Enveloping Mist
        { 90308, CLASS_MONK, SKILL_MISTWEAVER, 26 },        // Thunder Focus Tea
        { 90306, CLASS_MONK, SKILL_MISTWEAVER, 32 },        // Life Cocoon
        { 90304, CLASS_MONK, SKILL_MISTWEAVER, 38 },        // Essence Font
        { 90313, CLASS_MONK, SKILL_MISTWEAVER, 42 },        // Refreshing Jade Wind
        { 90307, CLASS_MONK, SKILL_MISTWEAVER, 50 },        // Revival
        { 90311, CLASS_MONK, SKILL_MISTWEAVER, 60 },        // Invoke Chi-Ji, the Red Crane (the capstone)
        { 90320, CLASS_MONK, SKILL_WINDWALKER, 1 },         // Tiger Palm
        { 90321, CLASS_MONK, SKILL_WINDWALKER, 1 },         // Blackout Kick
        { 90325, CLASS_MONK, SKILL_WINDWALKER, 1 },         // Spinning Crane Kick
        { 90322, CLASS_MONK, SKILL_WINDWALKER, 16 },        // Rising Sun Kick
        { 90323, CLASS_MONK, SKILL_WINDWALKER, 30 },        // Fists of Fury
        { 90327, CLASS_MONK, SKILL_WINDWALKER, 44 },        // Whirling Dragon Punch
        { 90329, CLASS_MONK, SKILL_WINDWALKER, 60 },        // Storm, Earth, and Fire (the capstone)
        // Poisons (passive, client-patch/patch_player.py): the rogues' poisons are the Hero's (hero_equipment.cpp). No
        // trainer teaches it since poisons came from vendors (3.1): it is ours. Level 20, as the poisons'.
        { 90610, CLASS_ROGUE, SKILL_ASSASSINATION, 20 },
        // Death Grip: every Death Knight starts with it (no trainer teaches it), so the trainers never brought it.
        { 49576, CLASS_DEATH_KNIGHT, SKILL_DK_UNHOLY, 10 },
    };
    constexpr std::pair<uint32, char const*> CUSTOM_SKILL_LINES[] = {
        { SKILL_HAVOC, "Havoc" },
        { SKILL_VENGEANCE, "Vengeance" },
        { SKILL_BREWMASTER, "Brewmaster" },
        { SKILL_MISTWEAVER, "Mistweaver" },
        { SKILL_WINDWALKER, "Windwalker" },
    };

    // The spells a trainer entry teaches: itself, or what it learns when it is a wrapper.
    std::vector<uint32> TaughtSpells(uint32 trainerSpellId)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(trainerSpellId);
        if (!spellInfo)
            return { };

        if (!spellInfo->HasEffect(SPELL_EFFECT_LEARN_SPELL))
            return { trainerSpellId };

        std::vector<uint32> taught;
        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
            if (effect.IsEffect(SPELL_EFFECT_LEARN_SPELL) && effect.TriggerSpell)
                taught.push_back(effect.TriggerSpell);

        return taught;
    }

    std::string_view SpellName(uint32 spellId)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
        char const* name = spellInfo ? spellInfo->SpellName[LOCALE_enUS] : nullptr;
        return name ? name : "";
    }

    // The class skill line (spec) a spell belongs to, 0 if none.
    uint32 ClassSkillLine(uint32 spellId)
    {
        SkillLineAbilityMapBounds bounds = sSpellMgr->GetSkillLineAbilityMapBounds(spellId);
        for (auto itr = bounds.first; itr != bounds.second; ++itr)
            if (SkillLineEntry const* skill = sSkillLineStore.LookupEntry(itr->second->SkillLine))
                if (skill->categoryId == SKILL_CATEGORY_CLASS)
                    return skill->id;

        return 0;
    }

    // Spells limited to some races (faction versions such as Heroism / Bloodlust) by their skill line: a Hero takes
    // their faction's (Bloodlust is the Orc's, Tauren's and Troll's, Heroism the Draenei's: an Undead or Human Hero
    // has their faction's too).
    bool FitsRace(Player const* player, uint32 spellId)
    {
        SkillLineAbilityMapBounds bounds = sSpellMgr->GetSkillLineAbilityMapBounds(spellId);
        if (bounds.first == bounds.second)
            return true;

        uint32 factionMask = 0;
        for (uint8 race = RACE_HUMAN; race <= RACE_DRAENEI; ++race)
            if (sChrRacesStore.LookupEntry(race) && Player::TeamIdForRace(race) == player->GetTeamId(true))
                factionMask |= 1 << (race - 1);

        for (auto itr = bounds.first; itr != bounds.second; ++itr)
            if (!itr->second->RaceMask || (itr->second->RaceMask & factionMask))
                return true;

        return false;
    }

    // An ability first learned past level 60 (the Burning Crusade's and Wrath's: Obliterate at 61, Mirror Image at
    // 80), or at 60 (whose roll is a capstone), comes earlier: 61-80 to 41-59 (40 + its level past 60), 60 to 59.
    // Its later ranks keep their levels (past 60: never learned, the game ending on Classic's power).
    uint8 Reachable(uint8 level)
    {
        if (level > CAPSTONE_LEVEL)
            level = uint8(40 + (level - CAPSTONE_LEVEL));
        return std::min<uint8>(level, CAPSTONE_LEVEL - 1);
    }

    // Index of the best rank available at the player's level, or -1.
    int32 BestRank(Player const* player, Ability const& ability)
    {
        int32 best = -1;
        for (int32 i = 0; i < int32(ability.Ranks.size()); ++i)
            if (ability.Ranks[i].Level <= player->GetLevel())
                best = i;

        return best;
    }

    // Set while a specialization is put back (specs.cpp): no chat line for each ability and talent.
    bool quiet = false;
    bool keepSummons = false;   // a specialization change: Unlearn leaves the pet (EndSpecChange decides)
    // A talent the next talent roll may not give (a reroll's: it gives another).
    uint32 excludedTalent = 0;

    void Announce(Player* player, uint32 spellId, char const* what)
    {
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
        if (!spellInfo || quiet)
            return;

        char const* name = spellInfo->SpellName[player->GetSession()->GetSessionDbcLocale()];
        ChatHandler(player->GetSession()).PSendSysMessage("|cffff8000Wildcard:|r {} |cff71d5ff|Hspell:{}|h[{}]|h|r",
            what, spellId, name ? name : "?");
    }

    // The Paladin's own skill lines (Holy, Protection, Retribution) teach their spells at every login to whoever has
    // the skill (Player::learnSkillRewardedSpells: Holy Light and Seal of Righteousness, as temporary spells); a Hero
    // created before hero_cleanup.sql kept them, and Wildcard then counted those spells as known and ranked them up.
    // Learning one of the Paladin's spells gives its skill, so it happens again in play: Seal of Righteousness picked,
    // Holy Light came as a temporary spell, which the core takes for known (Player::_addSpell does nothing for it), so
    // Holy Light could no longer be picked and went at the next login. Only the temporary ones go, at login and
    // before every learn (UpgradeRanks): a Hero's own, rolled Holy Light stays.
    void DropSkillLineSpells(Player* player)
    {
        static constexpr std::array<uint32, 3> PALADIN_SKILLS = { 184, 267, 594 };
        std::vector<uint32> temporary;
        for (auto const& [spellId, spell] : player->GetSpellMap())
        {
            if (spell->State != PLAYERSPELL_TEMPORARY)
                continue;
            auto bounds = sSpellMgr->GetSkillLineAbilityMapBounds(spellId);
            for (auto itr = bounds.first; itr != bounds.second; ++itr)
                if (std::find(PALADIN_SKILLS.begin(), PALADIN_SKILLS.end(), itr->second->SkillLine)
                    != PALADIN_SKILLS.end())
                {
                    temporary.push_back(spellId);
                    break;
                }
        }
        for (uint32 spellId : temporary)
            player->removeSpell(spellId, SPEC_MASK_ALL, true);
    }

    // A tamed pet put away when Tame Beast went (RemoveAbility: not in a slot) comes back as the current pet once the
    // Hero has Tame Beast again: else Call Pet found no pet and Tame Beast refused another ("too many pets"), with
    // the stable full nothing could be done.
    void RestoreUnslottedPet(Player* player)
    {
        PetStable* stable = player->GetPetStable();
        if (!stable || stable->CurrentPet || player->GetPetGUID())
            return;
        auto pet = std::find_if(stable->UnslottedPets.begin(), stable->UnslottedPets.end(),
            [](PetStable::PetInfo const& info) { return info.Type == HUNTER_PET; });
        if (pet == stable->UnslottedPets.end())
            return;
        CharacterDatabase.Execute("UPDATE `character_pet` SET `slot` = {} WHERE `id` = {} AND `owner` = {}",
            uint32(PET_SAVE_AS_CURRENT), pet->PetNumber, player->GetGUID().GetCounter());
        stable->CurrentPet = std::move(*pet);
        stable->UnslottedPets.erase(pet);
    }

    // Call Pet, Dismiss Pet and Revive Pet for a Hero with Tame Beast.
    void TamerSpells(Player* player)
    {
        if (!player->HasSpell(SPELL_TAME_BEAST))
            return;
        for (uint32 spellId : TAMER_SPELLS)
            if (!player->HasSpell(spellId))
                player->learnSpell(spellId);
        RestoreUnslottedPet(player);
    }

    // Every ability the Hero knows: every rank its level allows, learned (as a trainer teaches them, each one), from
    // the lowest one missing; nothing pending is left. Run after every level, login and learn.
    void UpgradeRanks(Player* player)
    {
        DropSkillLineSpells(player);
        TamerSpells(player);
        for (Ability const& ability : Abilities())
        {
            if (KnownRank(player, ability) < 0)
                continue;
            int32 best = BestRank(player, ability);
            for (int32 i = 0; i <= best; ++i)
                if (!player->HasSpell(ability.Ranks[i].SpellId))
                    player->learnSpell(ability.Ranks[i].SpellId);
        }
        // Companions the Hero's level now reaches (a group buff: Arcane Brilliance with Arcane Intellect).
        for (Ability const& ability : Abilities())
            if (ability.Offered && KnownRank(player, ability) >= 0)
                for (uint32 companionId : ability.Companions)
                    if (Ability const* companion = FindAbility(companionId))
                        if (int32 best = BestRank(player, *companion); best >= 0 && KnownRank(player, *companion) < 0)
                        {
                            for (int32 i = 0; i <= best; ++i)
                                player->learnSpell(companion->Ranks[i].SpellId);
                            Announce(player, companion->Ranks[best].SpellId, "came with your ability:");
                        }
    }

    // The talent points a Hero has spent, counted the way the core counts them (Player::addTalent at loading: every
    // talent row of the active specialization, its rank + 1). Wildcard's own grants keep the core's count equal to it
    // (SyncTalentCount), and CalculateTalentsPoints returns it: the core's "more talents than allowed" reset
    // (InitTalentForLevel) never fires for a Hero. It fired on a reroll into a talent of fewer ranks and at login,
    // wiping every talent.
    uint32 SpentTalentPoints(Player const* player)
    {
        uint32 spent = 0;
        for (auto const& [spellId, talent] : player->GetTalentMap())
            if (talent->State != PLAYERSPELL_REMOVED && talent->IsInSpec(player->GetActiveSpec()))
                if (TalentSpellPos const* talentPos = GetTalentSpellPos(spellId))
                    spent += talentPos->rank + 1;

        return spent;
    }

    void SyncTalentCount(Player* player)
    {
        player->SetUsedTalentCount(SpentTalentPoints(player));
    }

    // The talents rolled (each roll gives one, at its top rank): a Hero's talents, but those learned as abilities.
    uint32 RolledTalents(Player const* player)
    {
        uint32 rolled = 0;
        for (auto const& [spellId, talent] : player->GetTalentMap())
            if (talent->State != PLAYERSPELL_REMOVED && talent->IsInSpec(player->GetActiveSpec()))
                if (TalentSpellPos const* talentPos = GetTalentSpellPos(spellId))
                    if (!TalentAbility(talentPos->talent_id))
                        ++rolled;

        return rolled;
    }

    // A talent's top rank (index into RankID).
    uint8 TopRank(TalentEntry const* talentInfo)
    {
        uint8 top = 0;
        for (uint8 rank = 0; rank < MAX_TALENT_RANK; ++rank)
            if (talentInfo->RankID[rank])
                top = rank;
        return top;
    }

    constexpr uint32 FIRST_EMBERFORGE_SPELL = 90000;   // the custom classes' talents (Demon Hunter, Monk) and on

    // The talent it builds on (Eternal Reaping on Chaos Cleave), at the rank it needs, is known.
    bool HasPrerequisite(Player const* player, TalentEntry const* talentInfo)
    {
        if (!talentInfo->DependsOn)
            return true;
        TalentEntry const* required = sTalentStore.LookupEntry(talentInfo->DependsOn);
        if (!required)
            return false;
        // A talent a Hero learns as an ability (Tree of Life, Mangle, Moonkin Form): knowing the ability is having it.
        // Its talent rank stays 0, so the talents built on it (Improved Tree of Life) never rolled.
        if (Ability const* ability = TalentAbility(required->TalentID))
            return KnownRank(player, *ability) >= 0;
        // A stock tree's arrow only placing it deeper (Heart of the Wild under Predatory Strikes 3/3, Expose Weakness
        // under Lightning Reflexes): no tree to climb here, so none. Still kept: Emberforge's own talents (built on
        // their arrows) and one improving the talent it names (Improved Demonic Tactics, Improved Icy Talons).
        if (talentInfo->RankID[0] < FIRST_EMBERFORGE_SPELL
            && FirstRankName(talentInfo->RankID[0]).find(FirstRankName(required->RankID[0])) == std::string::npos)
            return true;
        return TalentRank(player, required) > talentInfo->DependsOnRank;
    }

    // A talent known at two ranks (an older rank left by the rank-up before this fix): only the higher stays.
    void DropStaleRanks(Player* player)
    {
        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
            if (TalentEntry const* talentInfo = sTalentStore.LookupEntry(i))
                if (uint8 known = TalentRank(player, talentInfo); known > 1)
                    for (uint8 rank = 0; rank + 1 < known; ++rank)
                    {
                        uint32 spellId = talentInfo->RankID[rank];
                        if (spellId && player->HasTalent(spellId, player->GetActiveSpec()))
                            player->_removeTalent(spellId, player->GetActiveSpecMask());
                    }
        SyncTalentCount(player);
        player->InitTalentForLevel();
    }

    // A talent learned at a lower rank (rolled before rolls gave the top one) goes to its top rank.
    bool UpgradeTalents(Player* player)
    {
        bool upgraded = false;
        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
        {
            TalentEntry const* talentInfo = sTalentStore.LookupEntry(i);
            if (!talentInfo || TalentAbility(talentInfo->TalentID))
                continue;
            uint8 rank = TalentRank(player, talentInfo);
            uint8 top = TopRank(talentInfo);
            if (rank && rank <= top)
                upgraded |= LearnTalentRank(player, talentInfo, top, false);
        }
        return upgraded;
    }

    // The Demon Hunter's scripted talents (a dummy aura: no spell class mask names their ability), each with the
    // abilities it improves, so it counts as linked to them, not to every Demon Hunter ability.
    struct TalentFor
    {
        char const* Talent;
        std::array<char const*, 2> Abilities;
    };
    constexpr TalentFor SCRIPTED_TALENTS[] = {
        // Havoc
        { "Blind Fury", { "Eye Beam" } }, { "Demonic Appetite", { "Chaos Strike" } },
        { "Prepared", { "Vengeful Retreat" } }, { "Bloodlet", { "Throw Glaive" } },
        { "Momentum", { "Fel Rush", "Vengeful Retreat" } },
        { "Chaos Cleave", { "Chaos Strike" } }, { "Cycle of Hatred", { "Chaos Strike", "Eye Beam" } },
        { "Trail of Ruin", { "Blade Dance" } }, { "Unbound Chaos", { "Immolation Aura", "Fel Rush" } },
        { "Demonic", { "Eye Beam" } }, { "Eternal Reaping", { "Chaos Strike" } }, { "Inertia", { "Fel Rush" } },
        // Vengeance
        { "Shear Fury", { "Shear" } }, { "Infernal Armor", { "Immolation Aura" } },
        { "Razor Spikes", { "Demon Spikes" } }, { "Painbringer", { "Soul Cleave", "Spirit Bomb" } },
        { "Concentrated Sigils", { "Sigil of Chains" } }, { "Charred Flesh", { "Fiery Brand" } },
        { "Fallout", { "Immolation Aura" } }, { "Cover of Darkness", { "Darkness" } },
        { "Burning Alive", { "Fiery Brand" } }, { "Feed the Demon", { "Demon Spikes" } },
        { "Feast of Souls", { "Soul Cleave" } }, { "Fiery Demise", { "Fiery Brand" } },
        { "Ruinous Bulwark", { "Soul Barrier" } }, { "Void Reaver", { "Soul Cleave" } },
        { "Vulnerability", { "Spirit Bomb" } }, { "Fel Flame Fortification", { "Immolation Aura" } },
    };

    // Other classes' scripted talents (their data names no ability: a dummy, a proc the core scripts) with what they
    // need, any one of: without it they did nothing (Improved Hamstring without Hamstring, Shatter without a frost
    // spell, Spirit Bond without a pet). They were "for their class": any of its abilities let them roll.
    constexpr char const* NEED_HAMSTRING[] = { "Hamstring" };
    constexpr char const* NEED_KICK[] = { "Kick" };
    constexpr char const* NEED_BLOOD_STRIKE[] = { "Blood Strike" };
    constexpr char const* NEED_STEALTH[] = { "Stealth" };
    constexpr char const* NEED_HUNTER_PET[] = { "Tame Beast" };
    constexpr char const* NEED_FERAL_FORM[] = { "Cat Form", "Bear Form", "Dire Bear Form" };
    constexpr char const* NEED_SHAPESHIFT[] = { "Cat Form", "Bear Form", "Dire Bear Form", "Moonkin Form" };
    constexpr char const* NEED_DEFENSIVE_STANCE[] = { "Defensive Stance" };
    constexpr char const* NEED_FROST_SPELL[] = { "Frostbolt", "Ice Lance", "Frost Nova", "Cone of Cold", "Blizzard",
        "Frostfire Bolt", "Deep Freeze", "Frost Shock", "Icy Touch", "Howling Blast" };
    constexpr char const* NEED_FIRE_SPELL[] = { "Fireball", "Fire Blast", "Scorch", "Flamestrike", "Pyroblast",
        "Living Bomb", "Blast Wave", "Dragon's Breath", "Frostfire Bolt", "Flame Shock", "Lava Burst", "Immolate",
        "Incinerate", "Soul Fire", "Searing Pain", "Conflagrate", "Chaos Bolt", "Rain of Fire", "Hellfire" };
    constexpr char const* NEED_AMBUSH_BACKSTAB[] = { "Ambush", "Backstab" };
    constexpr char const* NEED_MAGE_BOLTS[] = { "Frostbolt", "Fireball", "Frostfire Bolt", "Pyroblast",
        "Arcane Missiles", "Arcane Barrage" };
    constexpr char const* NEED_LIGHTNING[] = { "Lightning Bolt", "Chain Lightning" };
    constexpr char const* NEED_INTERVENE[] = { "Intervene" };
    constexpr char const* NEED_REND[] = { "Rend" };
    constexpr char const* NEED_FROSTBOLT[] = { "Frostbolt" };
    constexpr char const* NEED_DRAIN_LIFE[] = { "Drain Life" };
    constexpr char const* NEED_SHOTS[] = { "Auto Shot", "Steady Shot", "Arcane Shot", "Aimed Shot", "Multi-Shot",
        "Chimera Shot", "Explosive Shot", "Kill Shot", "Silencing Shot", "Scatter Shot", "Black Arrow" };
    constexpr char const* NEED_EXECUTE[] = { "Execute" };
    constexpr char const* NEED_FIRE_BLAST[] = { "Fire Blast" };
    constexpr char const* NEED_RENEW[] = { "Renew" };
    constexpr char const* NEED_SHADOWFORM[] = { "Shadowform" };
    constexpr char const* NEED_ANY_HEAL[] = { "Healing Wave", "Lesser Healing Wave", "Chain Heal", "Riptide",
        "Holy Light", "Flash of Light", "Holy Shock", "Heal", "Greater Heal", "Flash Heal", "Renew",
        "Prayer of Healing", "Circle of Healing", "Penance", "Binding Heal", "Healing Touch", "Regrowth",
        "Rejuvenation", "Nourish", "Lifebloom", "Wild Growth", "Vivify", "Soothing Mist", "Enveloping Mist" };
    struct TalentNeeds
    {
        char const* Talent;
        std::span<char const* const> Abilities;
    };
    constexpr TalentNeeds TALENT_NEEDS[] = {
        { "Improved Hamstring", NEED_HAMSTRING }, { "Improved Kick", NEED_KICK }, { "Desolation", NEED_BLOOD_STRIKE },
        { "Master of Deception", NEED_STEALTH }, { "Master of Subtlety", NEED_STEALTH },
        { "Spirit Bond", NEED_HUNTER_PET }, { "Feral Swiftness", NEED_FERAL_FORM },
        { "Tactical Mastery", NEED_DEFENSIVE_STANCE },
        { "Shatter", NEED_FROST_SPELL }, { "Ignite", NEED_FIRE_SPELL }, { "Ancestral Healing", NEED_ANY_HEAL },
        { "Waylay", NEED_AMBUSH_BACKSTAB }, { "Torment the Weak", NEED_MAGE_BOLTS },
        { "Lightning Overload", NEED_LIGHTNING }, { "Safeguard", NEED_INTERVENE },
        { "Winter's Chill", NEED_FROST_SPELL }, { "Taste for Blood", NEED_REND },
        { "Empowered Frostbolt", NEED_FROSTBOLT }, { "Death's Embrace", NEED_DRAIN_LIFE },
        { "Lethal Shots", NEED_SHOTS }, { "Sudden Death", NEED_EXECUTE }, { "Kindred Spirits", NEED_HUNTER_PET },
        { "Impact", NEED_FIRE_BLAST }, { "Empowered Renew", NEED_RENEW },
        { "Tidal Focus", NEED_ANY_HEAL }, { "Healing Focus", NEED_ANY_HEAL },
    };
    // Talents for a resource the Hero uses rather than an ability (Turn the Tables: any combo point move).
    std::pair<char const*, uint32> const TALENT_RESOURCE_NEEDS[] = {
        { "Turn the Tables", ResourceTalents::COMBO_POINTS },
        { "Setup", ResourceTalents::COMBO_POINTS },
        { "Shattered Souls", ResourceTalents::COMBO_POINTS },
        { "Ancient Teachings", ResourceTalents::COMBO_POINTS },
        { "Energy Burst", ResourceTalents::COMBO_POINTS },
    };

    // Talents improving what an ability makes rather than the ability itself (its damage's own spell, the poison or
    // imbue it applies, its form's passive, the disease it spreads, a pet or demon), with what they need, any one of.
    // Their modifiers reached no ability's own spell, so they never rolled. By first rank: some share a name with
    // another class's talent (the Hunter's Ferocity, the Druid's).
    constexpr char const* NEED_BERSERKER_STANCE[] = { "Berserker Stance" };
    constexpr char const* NEED_JUDGEMENT[] = { "Judgement of Light", "Judgement of Wisdom", "Judgement of Justice" };
    constexpr char const* NEED_POISONS[] = { "Poisons" };
    constexpr char const* NEED_DISEASE[] = { "Icy Touch", "Plague Strike" };
    constexpr char const* NEED_UNHOLY_PRESENCE[] = { "Unholy Presence" };
    constexpr char const* NEED_SHAMAN_SPELL[] = { "Lightning Bolt", "Chain Lightning", "Earth Shock", "Flame Shock",
        "Frost Shock", "Lava Burst" };
    constexpr char const* NEED_RESTORATIVE_TOTEM[] = { "Mana Spring Totem", "Healing Stream Totem" };
    constexpr char const* NEED_IMBUE[] = { "Windfury Weapon", "Flametongue Weapon", "Earthliving Weapon" };
    constexpr char const* NEED_ENHANCING_TOTEM[] = { "Strength of Earth Totem", "Flametongue Totem" };
    constexpr char const* NEED_FROSTBRAND[] = { "Frostbrand Weapon" };
    constexpr char const* NEED_WINDFURY_TOTEM[] = { "Windfury Totem" };
    constexpr char const* NEED_SPELLSTONE[] = { "Create Spellstone" };
    constexpr char const* NEED_HEALTHSTONE[] = { "Create Healthstone" };
    constexpr char const* NEED_SOUL_FIRE[] = { "Shadow Bolt", "Incinerate", "Soul Fire" };
    constexpr char const* NEED_DEMON[] = { "Summon Imp", "Summon Voidwalker", "Summon Succubus", "Summon Felhunter",
        "Summon Felguard" };
    constexpr char const* NEED_TRAP[] = { "Frost Trap", "Snake Trap" };
    constexpr char const* NEED_BEAR_FORM[] = { "Bear Form", "Dire Bear Form" };
    constexpr char const* NEED_CAT_FORM[] = { "Cat Form" };
    constexpr char const* NEED_HUNTER_SHOTS[] = { "Aimed Shot", "Arcane Shot", "Chimera Shot", "Kill Shot",
        "Multi-Shot", "Steady Shot" };
    constexpr char const* NEED_BEAST_COOLDOWNS[] = { "Bestial Wrath", "Intimidation", "Tame Beast" };
    constexpr char const* NEED_BLADE_DANCE[] = { "Blade Dance" };
    constexpr char const* NEED_FEL_RUSH[] = { "Fel Rush" };
    constexpr char const* NEED_EYE_BEAM[] = { "Eye Beam" };
    constexpr char const* NEED_IMMOLATION_AURA[] = { "Immolation Aura" };
    constexpr char const* NEED_VIVIFY[] = { "Vivify" };
    constexpr char const* NEED_ESSENCE_FONT[] = { "Essence Font" };
    constexpr char const* NEED_CHI_JI[] = { "Invoke Chi-Ji, the Red Crane" };
    constexpr char const* NEED_JADE_WIND[] = { "Refreshing Jade Wind", "Invoke Chi-Ji, the Red Crane" };
    constexpr char const* NEED_CRANE_KICK[] = { "Spinning Crane Kick" };
    constexpr char const* NEED_FISTS_OF_FURY[] = { "Fists of Fury" };
    constexpr char const* NEED_FURY_OR_DRAGON[] = { "Fists of Fury", "Whirling Dragon Punch" };
    constexpr char const* NEED_DRAGON_PUNCH[] = { "Whirling Dragon Punch" };
    constexpr char const* NEED_SEF[] = { "Storm, Earth, and Fire" };
    struct TalentNeedsById
    {
        uint32 FirstRank;
        std::span<char const* const> Abilities;
    };
    constexpr TalentNeedsById TALENT_NEEDS_BY_ID[] = {
        { 29759, NEED_BERSERKER_STANCE },   // Improved Berserker Stance
        { 20335, NEED_JUDGEMENT },          // Heart of the Crusader
        { 14113, NEED_POISONS },            // Improved Poisons
        { 51625, NEED_POISONS },            // Deadly Brew
        { 58426, NEED_STEALTH },            // Overkill
        { 49036, NEED_DISEASE },            // Epidemic
        { 50391, NEED_UNHOLY_PRESENCE },    // Improved Unholy Presence
        { 30160, NEED_SHAMAN_SPELL },       // Elemental Devastation
        { 16187, NEED_RESTORATIVE_TOTEM },  // Restorative Totems
        { 16266, NEED_IMBUE },              // Elemental Weapons
        { 16259, NEED_ENHANCING_TOTEM },    // Enhancing Totems
        { 63373, NEED_FROSTBRAND },         // Frozen Power
        { 29192, NEED_WINDFURY_TOTEM },     // Improved Windfury Totem
        { 18767, NEED_SPELLSTONE },         // Master Conjuror (the Firestone is banned)
        { 18692, NEED_HEALTHSTONE },        // Improved Healthstone
        { 63156, NEED_SOUL_FIRE },          // Decimation
        { 19184, NEED_TRAP },               // Entrapment
        // The Hunter's pet: Tame Beast.
        { 34453, NEED_HUNTER_PET },         // Animal Handler
        { 19590, NEED_HUNTER_PET },         // Bestial Discipline
        { 19598, NEED_HUNTER_PET },         // Ferocity (the Hunter's)
        { 19621, NEED_HUNTER_PET },         // Frenzy
        { 34466, NEED_HUNTER_PET },         // Serpent's Swiftness
        { 19616, NEED_HUNTER_PET },         // Unleashed Fury
        // The Warlock's demon: any of their summons.
        { 35691, NEED_DEMON },              // Demonic Knowledge
        { 47230, NEED_DEMON },              // Fel Synergy
        { 18769, NEED_DEMON },              // Unholy Power
        { 23785, NEED_DEMON },              // Master Demonologist
        // The Druid's forms (their passives).
        { 57878, NEED_BEAR_FORM },          // Natural Reaction
        { 57873, NEED_BEAR_FORM },          // Protector of the Pack
        { 33859, NEED_CAT_FORM },           // Predatory Instincts
        { 17056, NEED_SHAPESHIFT },         // Furor (Rage, Energy or, in Moonkin Form, Intellect)
        { 16972, NEED_FERAL_FORM },         // Predatory Strikes (its finisher part reaches only finishers)
        { 17003, NEED_FERAL_FORM },         // Heart of the Wild (its Intellect read as a caster's)
        // The Priest's: Improved Shadowform works only in Shadowform (hero_resources.cpp).
        { 47569, NEED_SHADOWFORM },         // Improved Shadowform
        // The Hunter's: Marked for Death's data reaches Distracting Shot, Longevity's (a stray mask) Wing Clip.
        { 53241, NEED_HUNTER_SHOTS },       // Marked for Death
        { 53262, NEED_BEAST_COOLDOWNS },    // Longevity
        // Demon Hunter and Monk: their abilities' damage and healing spells.
        { 90215, NEED_BLADE_DANCE },        // Dancing with Fate
        { 90231, NEED_FEL_RUSH },           // Fel Mastery
        { 90249, NEED_EYE_BEAM },           // Looks Can Kill
        { 90256, NEED_IMMOLATION_AURA },    // Agonizing Flames
        { 90434, NEED_VIVIFY },             // Tear of Morning
        { 90418, NEED_ESSENCE_FONT },       // Upwelling
        { 90439, NEED_JADE_WIND },          // Jade Bond
        { 90446, NEED_CHI_JI },             // Celestial Flock
        { 90474, NEED_CRANE_KICK },         // Dance of Chi-Ji
        { 90462, NEED_CRANE_KICK },         // Fast Feet
        { 90466, NEED_FISTS_OF_FURY },      // Open Palm Strikes
        { 90495, NEED_FURY_OR_DRAGON },     // Transfer the Power
        { 90479, NEED_DRAGON_PUNCH },       // Whirling Dragon
        { 90490, NEED_SEF },                // Storm's Fury
    };

    // General talents the stat rules cannot read (regeneration, armor penetration, defensive procs, utility): the
    // Generic pool, for the roles given (0: any). They named no ability, so they never rolled. By first rank.
    struct GeneralTalent
    {
        uint32 FirstRank;
        uint8 Roles;
    };
    constexpr uint8 FIGHTER = TAG_MELEE | TAG_TANK, CASTER = TAG_RANGED | TAG_HEALER;
    constexpr GeneralTalent GENERAL_TALENTS[] = {
        // Warrior
        { 12296, FIGHTER },         // Anger Management
        { 29623, FIGHTER },         // Endless Rage
        { 12300, FIGHTER },         // Iron Will
        { 12284, FIGHTER },         // Mace Specialization
        { 20504, FIGHTER },         // Weapon Mastery
        { 16487, FIGHTER },         // Blood Craze
        { 23584, TAG_MELEE },       // Dual Wield Specialization
        { 12317, FIGHTER },         // Enrage
        { 29801, TAG_MELEE },       // Rampage
        { 61216, FIGHTER },         // Armored to the Teeth
        // Paladin
        { 9799, TAG_TANK },         // Eye for an Eye
        { 26022, 0 },               // Pursuit of Justice
        { 53501, TAG_MELEE },       // Sheath of Light
        { 9453, 0 },                // Unyielding Faith
        { 20177, FIGHTER },         // Reckoning
        { 31785, TAG_TANK },        // Spiritual Attunement
        { 9452, FIGHTER },          // Vindication
        // Hunter
        { 34500, TAG_RANGED },      // Expose Weakness
        { 19290, 0 },               // Surefooted
        // Rogue
        { 13715, TAG_MELEE },       // Dual Wield Specialization
        { 13709, TAG_MELEE },       // Mace Specialization
        { 31130, TAG_MELEE },       // Nerves of Steel
        { 31122, TAG_MELEE },       // Vitality
        { 31208, 0 },               // Fleet Footed
        { 14983, TAG_MELEE },       // Vigor
        { 31228, FIGHTER },         // Cheat Death
        { 31211, FIGHTER },         // Enveloping Shadows
        // Priest
        { 47509, TAG_HEALER },      // Divine Aegis
        { 14521, CASTER },          // Meditation
        { 14522, 0 },               // Unbreakable Will
        { 27811, 0 },               // Blessed Recovery
        { 15270, CASTER },          // Spirit Tap
        // Death Knight
        { 48978, FIGHTER },         // Bladed Armor
        { 49004, FIGHTER },         // Scent of Blood
        { 49145, TAG_TANK },        // Spell Deflection
        { 49015, FIGHTER },         // Vendetta
        { 49186, TAG_TANK },        // Frigid Dreadplate
        // Mage
        { 28574, CASTER },          // Arcane Fortitude
        { 18462, CASTER },          // Arcane Meditation
        // Monk, Demon Hunter
        { 90556, CASTER },          // Meditative Breathing
        { 90285, FIGHTER },         // Last Resort
        // For everyone, though their class's words or data tied them to its abilities: what they do needs none
        // (a pet's or demon's half aside, the Hero's own half works alone).
        { 90241, 0 },               // Soul Rending (heals off any damage)
        { 90218, FIGHTER },         // Desperate Instincts (Blur comes whether known or not)
        { 19583, TAG_TANK },        // Endurance Training (your health)
        { 19609, TAG_TANK },        // Thick Hide, the Hunter's (your armor)
        { 30319, TAG_TANK },        // Demonic Resilience (crits against you)
        { 30242, 0 },               // Demonic Tactics (your melee and spell crit)
        { 18731, 0 },               // Fel Vitality (your health and mana)
        { 33853, TAG_TANK },        // Survival of the Fittest (attributes, crits against you)
        { 14531, CASTER },          // Martyrdom (Focused Casting when crit)
        { 30894, FIGHTER },         // Heightened Senses (spells and ranged attacks against you)
        { 31244, 0 },               // Quick Recovery (healing on you)
        { 31871, FIGHTER },         // Divine Purpose (spells and ranged attacks against you)
        { 51685, FIGHTER },         // Prey on the Weak (your critical damage)
    };

    // How much likelier a talent improving an ability the Hero knows is than one only for a class they have an
    // ability of (a scripted talent of another kind): reports had the Demon Hunter's barely ever rolling, lost
    // among every class's.
    constexpr uint32 SPECIFIC_WEIGHT = 4;
    // And a talent quickening an ability the Hero knows (its cast time cut, or spell haste), this many times as likely
    // again: casting faster is what Heroes asked for most.
    constexpr uint32 SPEED_WEIGHT = 3;
    // No roll's weight (ability or talent improving one) falls below this share of the pool's average: the rare ones
    // (no role, a class's scripted talent among quickening ones) came once in a thousand rolls. Utility aside.
    constexpr float WEIGHT_FLOOR = 0.5f;

    // A talent quickening casts: a cast time cut (a spell modifier) or spell haste.
    bool SpeedTalent(SpellInfo const* spellInfo)
    {
        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
        {
            if ((effect.ApplyAuraName == SPELL_AURA_ADD_FLAT_MODIFIER
                || effect.ApplyAuraName == SPELL_AURA_ADD_PCT_MODIFIER) && effect.MiscValue == SPELLMOD_CASTING_TIME)
                return true;
            if (effect.ApplyAuraName == SPELL_AURA_MOD_CASTING_SPEED_NOT_STACK
                || effect.ApplyAuraName == SPELL_AURA_HASTE_SPELLS)
                return true;
        }
        return false;
    }

    uint32 TalentWeight(TalentEntry const* talentInfo, int kind)
    {
        if (kind != 3)
            return 1;
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(talentInfo->RankID[0]);
        return SPECIFIC_WEIGHT * (spellInfo && SpeedTalent(spellInfo) ? SPEED_WEIGHT : 1);
    }

    // The class abilities a talent's words name (talent_mentions.h, its first rank), none if it names none.
    std::vector<std::string> const& TalentNames(uint32 firstRank)
    {
        static std::unordered_map<uint32, std::vector<std::string>> const byTalent = []
        {
            std::unordered_map<uint32, std::vector<std::string>> map;
            for (TalentMentions::Entry const& entry : TalentMentions::ENTRIES)
            {
                std::vector<std::string>& names = map[entry.SpellId];
                std::string_view all(entry.Names);
                for (std::size_t start = 0; start <= all.size();)
                {
                    std::size_t bar = all.find('|', start);
                    if (bar == std::string_view::npos)
                        bar = all.size();
                    if (bar > start)
                        names.emplace_back(all.substr(start, bar - start));
                    start = bar + 1;
                }
            }
            return map;
        }();
        static std::vector<std::string> const none;
        auto itr = byTalent.find(firstRank);
        return itr != byTalent.end() ? itr->second : none;
    }

    // What a talent roll draws from (GrantTalent; NextTalentOdds shows the same odds): the talents improving what
    // the Hero knows (Candidates: kind 3 an ability's own, 2 a scripted one of a class they have an ability of; each
    // weighted by TalentWeight) and the ones for everyone that suit the role (Generic, each as likely).
    struct TalentPool
    {
        std::vector<std::pair<TalentEntry const*, uint8>> Candidates, Generic;     // each with its top rank
        std::vector<uint32> Weights;                    // Candidates': SPECIFIC_WEIGHT for an ability's own
        std::vector<uint8> Kinds;                       // Candidates': 3 or 2
        std::vector<SpellInfo const*> KnownHeals;       // the heals the Hero knows (a Healer's healing talents)
        bool Bear = false;                              // Bear Form or Dire Bear Form known
    };

    TalentPool BuildTalentPool(Player* player)
    {
        // The spells of the abilities the Hero knows (their known ranks), and their classes.
        std::vector<SpellInfo const*> knownSpells;
        std::unordered_set<std::string> knownNames;
        uint32 knownClasses = 0;
        uint32 knownPowers = 0;             // 1 << every power type the known abilities spend (POWER_RUNE: runes)
        for (Ability const& ability : Abilities())
            if (int32 rank = KnownRank(player, ability); rank >= 0)
            {
                knownSpells.push_back(sSpellMgr->AssertSpellInfo(ability.Ranks[rank].SpellId));
                SpellInfo const* known = knownSpells.back();
                if (known->ManaCost || known->ManaCostPercentage || known->ManaCostPerlevel)
                    knownPowers |= 1 << known->PowerType;
                if (known->RuneCostID)
                    knownPowers |= 1 << POWER_RUNE;
                knownNames.insert(FirstRankName(ability.Ranks.front().SpellId));
                if (ability.ClassId)
                    knownClasses |= 1 << (ability.ClassId - 1);
                if (ability.ComboGroup >= 0 || known->HasEffect(SPELL_EFFECT_ADD_COMBO_POINTS))
                    knownPowers |= ResourceTalents::COMBO_POINTS;
            }
        if (player->HasSpell(SPELL_TAME_BEAST))
            knownPowers |= ResourceTalents::PET_FOCUS;

        // Relevant: for a known ability (3: that ability's own; 2: a scripted talent of a class the Hero has an
        // ability of). Generic (1): stats and the like suiting the role, or teaching an ability that does.
        auto relevance = [&](TalentEntry const* talentInfo, TalentTabEntry const* tabInfo) -> int
        {
            SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(talentInfo->RankID[0]);
            if (!spellInfo || TalentAbility(talentInfo->TalentID))
                return 0;

            std::string const name = FirstRankName(talentInfo->RankID[0]);

            // A weapon's or shield's talent (Two-Handed Weapon Specialization, Mace Specialization, Shield
            // Specialization...): only while the Hero wields what it asks for; Dual Wield Specialization with a
            // weapon in each hand.
            if (spellInfo->EquippedItemClass >= 0 && !player->HasItemFitToSpellRequirements(spellInfo))
                return 0;
            if (name.find("Dual Wield") != std::string::npos && !player->GetWeaponForAttack(OFF_ATTACK, true))
                return 0;
            // The shield's and thrown weapon's talents whose data names no item: by name.
            if ((name == "Shield Specialization" || name == "Shield Mastery") && !WearsShield(player))
                return 0;
            if (name == "Throwing Specialization" && !WieldsThrown(player))
                return 0;
            // A resource's talent (more Energy, faster Rage, Energy back on a hit...): only for a Hero who spends
            // that resource; the scripted ones whose data names none (Relentless Strikes...) by name, any of theirs.
            if (uint32 powers = ResourcePowers(spellInfo); powers & ~knownPowers)
                return 0;
            for (auto const& [scriptedName, powers] : SCRIPTED_RESOURCE_TALENTS)
                if (name == scriptedName && !(powers & knownPowers))
                    return 0;
            // The resources its words name (Energy, Rage, mana, combo points, a pet's Focus: resource_talents.h,
            // for the dummies and procs whose data names none): the Hero uses one of them.
            // Not those whose words name a resource beside what works without it (Predatory Strikes' combo points,
            // Quick Recovery's Energy, Fel Vitality's mana).
            for (ResourceTalents::Entry const& entry : ResourceTalents::ENTRIES)
                if (entry.SpellId == talentInfo->RankID[0] && !(entry.Uses & knownPowers)
                    && std::find(std::begin(RESOURCE_WORDS_ASIDE), std::end(RESOURCE_WORDS_ASIDE), entry.SpellId)
                        == std::end(RESOURCE_WORDS_ASIDE))
                    return 0;

            // Built on a talent the Hero has as an ability (Improved Tree of Life on Tree of Life): it improves that
            // ability, as a talent with its spell modifiers would.
            if (talentInfo->DependsOn)
                if (TalentEntry const* required = sTalentStore.LookupEntry(talentInfo->DependsOn))
                    if (Ability const* ability = TalentAbility(required->TalentID);
                        ability && KnownRank(player, *ability) >= 0)
                        return 3;
            for (TalentFor const& scripted : SCRIPTED_TALENTS)
                if (name == scripted.Talent)
                {
                    for (char const* ability : scripted.Abilities)
                        if (ability && knownNames.count(ability))
                            return 3;
                    return 0;
                }
            for (TalentNeeds const& needs : TALENT_NEEDS)
                if (name == needs.Talent)
                    return std::any_of(needs.Abilities.begin(), needs.Abilities.end(),
                        [&](char const* ability) { return knownNames.count(ability) != 0; }) ? 3 : 0;
            for (auto const& [needsName, powers] : TALENT_RESOURCE_NEEDS)
                if (name == needsName)
                    return (powers & knownPowers) ? 3 : 0;
            for (TalentNeedsById const& needs : TALENT_NEEDS_BY_ID)
                if (talentInfo->RankID[0] == needs.FirstRank)
                    return std::any_of(needs.Abilities.begin(), needs.Abilities.end(),
                        [&](char const* ability) { return knownNames.count(ability) != 0; }) ? 3 : 0;
            for (GeneralTalent const& general : GENERAL_TALENTS)
                if (talentInfo->RankID[0] == general.FirstRank)
                    return SuitsRole(player, general.Roles) ? 1 : 0;

            // A talent for every spell of a kind ("all means all"): for a Hero knowing any of that kind.
            if (GlobalReach(spellInfo->Id, spellInfo) >= 0)
            {
                for (SpellInfo const* known : knownSpells)
                    if (GlobalReach(spellInfo->Id, known, true) == 1)
                        return 3;
                return 0;
            }

            bool masked = false;
            for (SpellEffectInfo const& effect : spellInfo->GetEffects())
            {
                // Teaching an ability: never when it is a Wildcard ability (Mutilate, Stormstrike...): those come
                // as abilities, not talents.
                if (effect.IsEffect(SPELL_EFFECT_LEARN_SPELL))
                {
                    SpellInfo const* taught = sSpellMgr->GetSpellInfo(effect.TriggerSpell);
                    Ability const* ability = taught ? FindAbility(taught->GetFirstRankSpell()->Id) : nullptr;
                    if (!taught || (ability && ability->Offered))
                        return 0;
                    return SuitsRole(player, SpellRoles(taught)) ? 1 : 0;
                }
                // Spell power from a stat carries a stray class mask in the stock data (Touched by the Light's
                // names Hammer of Justice) that the core never reads: judged by its stat below instead.
                if (!effect.SpellClassMask || effect.ApplyAuraName == SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT)
                    continue;
                masked = true;
                for (SpellInfo const* known : knownSpells)
                    if (known->IsAffected(spellInfo->SpellFamilyName, effect.SpellClassMask))
                        return 3;
            }
            // Reaching no ability the Hero knows: one with an effect for everyone besides (Malediction's spell
            // damage, Enlightenment's Spirit and haste, Blood Frenzy's attack speed) still comes for its role.
            if (masked)
            {
                uint8 roles = StatTalentRoles(spellInfo);
                return roles && SuitsRole(player, roles) ? 1 : 0;
            }

            if (uint8 roles = StatTalentRoles(spellInfo))
                return SuitsRole(player, roles) ? 1 : 0;

            // A proc the core scripts on certain spells (spell_proc): only for a Hero who knows one of them, by their
            // class family's flags, else by their school (Ignite's fire, Shatter's frost).
            if (SpellProcEntry const* proc = sSpellMgr->GetSpellProcEntry(spellInfo->Id))
            {
                if (proc->SpellFamilyMask)
                {
                    for (SpellInfo const* known : knownSpells)
                        if (known->IsAffected(proc->SpellFamilyName, proc->SpellFamilyMask))
                            return 3;
                    return 0;
                }
                if (proc->SchoolMask)
                {
                    for (SpellInfo const* known : knownSpells)
                        if ((known->SchoolMask & proc->SchoolMask) && (known->HasEffect(SPELL_EFFECT_SCHOOL_DAMAGE)
                            || known->HasAura(SPELL_AURA_PERIODIC_DAMAGE)
                            || known->HasEffect(SPELL_EFFECT_HEALTH_LEECH)))
                            return 3;
                    return 0;
                }
            }

            std::vector<std::string> const& named = TalentNames(talentInfo->RankID[0]);

            // A proc on any melee swing naming no ability (Deep Wounds, Trauma, Flurry, Unbridled Wrath): every Hero
            // swings a weapon, so a fighter's (Melee or Tank) for the role, needing no ability.
            if (named.empty() && (spellInfo->ProcFlags & PROC_FLAG_DONE_MELEE_AUTO_ATTACK))
                return SuitsRole(player, FIGHTER) ? 1 : 0;

            // Scripted (a dummy): its words name an ability the Hero knows ("Your Ambush and Backstab ..."). Any ability
            // of its class let them roll before: Waylay with Sinister Strike, Taste for Blood without Rend.
            if (!(tabInfo->ClassMask & knownClasses))
                return 0;
            for (std::string const& ability : named)
                if (knownNames.count(ability))
                    return 2;
            return 0;
        };

        // The defensive talents' names the Hero holds (from any tree): no second of a name (DefensiveTalent).
        std::unordered_set<std::string> heldDefenses;
        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
            if (TalentEntry const* held = sTalentStore.LookupEntry(i); held && TalentRank(player, held)
                && DefensiveTalent(sSpellMgr->GetSpellInfo(held->RankID[0])))
                heldDefenses.insert(FirstRankName(held->RankID[0]));

        TalentPool pool;
        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
        {
            TalentEntry const* talentInfo = sTalentStore.LookupEntry(i);
            if (!talentInfo || talentInfo->TalentID == excludedTalent)
                continue;
            // (its own next rank still comes: only another tree's of the name is skipped)
            if (heldDefenses.count(FirstRankName(talentInfo->RankID[0])) && !TalentRank(player, talentInfo)
                && DefensiveTalent(sSpellMgr->GetSpellInfo(talentInfo->RankID[0])))
                continue;

            TalentTabEntry const* tabInfo = sTalentTabStore.LookupEntry(talentInfo->TalentTab);
            if (!tabInfo || tabInfo->petTalentMask || !(tabInfo->ClassMask & HERO_TALENT_CLASSMASK))
                continue;

            if (TalentRank(player, talentInfo) || !HasPrerequisite(player, talentInfo)
                || IsBlacklisted(player, FirstRankName(talentInfo->RankID[0])))
                continue;

            uint8 top = TopRank(talentInfo);
            int kind = relevance(talentInfo, tabInfo);
            if (kind >= 2)
            {
                pool.Candidates.emplace_back(talentInfo, top);
                pool.Weights.push_back(TalentWeight(talentInfo, kind));
                pool.Kinds.push_back(uint8(kind));
            }
            else if (kind == 1)
                pool.Generic.emplace_back(talentInfo, top);
        }

        // None below WEIGHT_FLOOR of the average (a class's scripted talent at 1 among quickening ones at 12).
        if (!pool.Weights.empty())
        {
            uint32 total = 0;
            for (uint32 weight : pool.Weights)
                total += weight;
            uint32 floor = uint32(std::ceil(WEIGHT_FLOOR * float(total) / float(pool.Weights.size())));
            for (uint32& weight : pool.Weights)
                weight = std::max(weight, floor);
        }

        for (SpellInfo const* known : knownSpells)
            if (SpellRoles(known) & TAG_HEALER)
                pool.KnownHeals.push_back(known);
        pool.Bear = knownNames.count("Bear Form") || knownNames.count("Dire Bear Form");
        return pool;

    }

    // A Healer's rolls: HEALER_HEALING_PCT of them a healing talent (healing stats, all healing, or improving a heal
    // the Hero knows), each as likely, but one quickening a heal the Hero knows SPEED_WEIGHT times as likely.
    void HealingTalents(TalentPool const& pool, std::vector<std::pair<TalentEntry const*, uint8>>& heals,
        std::vector<uint32>& healWeights)
    {
        auto healing = [&](TalentEntry const* talentInfo)
        {
            SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(talentInfo->RankID[0]);
            if (!spellInfo)
                return false;
            if (StatTalentRoles(spellInfo) & TAG_HEALER)
                return true;
            for (SpellInfo const* heal : pool.KnownHeals)
            {
                if (GlobalReach(spellInfo->Id, heal, true) == 1)
                    return true;
                for (SpellEffectInfo const& effect : spellInfo->GetEffects())
                    if (effect.SpellClassMask && heal->IsAffected(spellInfo->SpellFamilyName, effect.SpellClassMask))
                        return true;
            }
            return false;
        };
        for (std::size_t i = 0; i < pool.Candidates.size(); ++i)
            if (healing(pool.Candidates[i].first))
            {
                heals.push_back(pool.Candidates[i]);
                healWeights.push_back(pool.Weights[i] == SPECIFIC_WEIGHT * SPEED_WEIGHT ? SPEED_WEIGHT : 1);
            }
        for (auto const& entry : pool.Generic)
            if (healing(entry.first))
            {
                heals.push_back(entry);
                healWeights.push_back(1);
            }
    }

    // A bear tank's own (Survival of the Fittest, Natural Reaction): with Bear Form known, BEAR_TALENT_PCT of the rolls
    // go to one of them while either is still to come.
    constexpr char const* BEAR_TALENTS[] = { "Survival of the Fittest", "Natural Reaction" };
    constexpr uint32 BEAR_TALENT_PCT = 30;
    std::vector<std::pair<TalentEntry const*, uint8>> BearTalents(TalentPool const& pool)
    {
        std::vector<std::pair<TalentEntry const*, uint8>> bear;
        if (!pool.Bear)
            return bear;
        for (auto const* list : { &pool.Candidates, &pool.Generic })
            for (auto const& entry : *list)
            {
                std::string const name = FirstRankName(entry.first->RankID[0]);
                if (std::any_of(std::begin(BEAR_TALENTS), std::end(BEAR_TALENTS),
                    [&name](char const* bearTalent) { return name == bearTalent; }))
                    bear.push_back(entry);
            }
        return bear;
    }

    // About 60% of the rolls improve an ability the Hero knows (one for an ability's own SPECIFIC_WEIGHT times as
    // likely as a scripted talent only for its class), the rest are talents for everyone that suit the role
    // (stats, all damage or healing, defense...); either pool stands in when the other is empty.
    constexpr uint32 LINKED_PCT = 60;

    // Learns a random talent from any class tree at its top rank, the way Player::LearnTalent does once its checks
    // pass; with reveal the player's Classless window spins for it.
    bool GrantTalent(Player* player, bool reveal, uint8 rollLevel)
    {
        TalentPool const pool = BuildTalentPool(player);

        if (GetRole(player) == ROLE_HEALER && urand(1, 100) <= HEALER_HEALING_PCT)
        {
            std::vector<std::pair<TalentEntry const*, uint8>> heals;
            std::vector<uint32> healWeights;
            HealingTalents(pool, heals, healWeights);
            if (!heals.empty())
            {
                uint32 healTotal = 0;
                for (uint32 weight : healWeights)
                    healTotal += weight;
                uint32 roll = urand(1, healTotal);
                std::size_t chosen = 0;
                for (; chosen + 1 < heals.size() && roll > healWeights[chosen]; ++chosen)
                    roll -= healWeights[chosen];
                auto [talentInfo, currentRank] = heals[chosen];
                LOG_DEBUG("module", "Wildcard: {} rolled talent {} (healer's healing, {} of them)", player->GetName(),
                    FirstRankName(talentInfo->RankID[0]), heals.size());
                return LearnTalentRank(player, talentInfo, currentRank, reveal, rollLevel);
            }
        }

        if (pool.Bear && urand(1, 100) <= BEAR_TALENT_PCT)
        {
            std::vector<std::pair<TalentEntry const*, uint8>> bear = BearTalents(pool);
            if (!bear.empty())
            {
                auto [talentInfo, currentRank] = bear[urand(0, uint32(bear.size() - 1))];
                LOG_DEBUG("module", "Wildcard: {} rolled talent {} (bear tank)", player->GetName(),
                    FirstRankName(talentInfo->RankID[0]));
                return LearnTalentRank(player, talentInfo, currentRank, reveal, rollLevel);
            }
        }

        bool linked = !pool.Candidates.empty() && (pool.Generic.empty() || urand(1, 100) <= LINKED_PCT);
        std::vector<std::pair<TalentEntry const*, uint8>> const& from = linked ? pool.Candidates : pool.Generic;
        if (from.empty())
            return false;

        std::size_t pick = urand(0, uint32(from.size() - 1));
        if (linked)
        {
            uint32 total = 0;
            for (uint32 weight : pool.Weights)
                total += weight;
            uint32 roll = urand(1, total);
            for (pick = 0; pick + 1 < pool.Weights.size() && roll > pool.Weights[pick]; ++pick)
                roll -= pool.Weights[pick];
        }
        auto [talentInfo, currentRank] = from[pick];
        LOG_DEBUG("module", "Wildcard: {} rolled talent {} ({}; {} linked, {} for the role)", player->GetName(),
            FirstRankName(talentInfo->RankID[0]), linked ? "linked" : "role", pool.Candidates.size(),
            pool.Generic.size());
        return LearnTalentRank(player, talentInfo, currentRank, reveal, rollLevel);
    }
}

namespace Wildcard
{
    bool LearnTalentRank(Player* player, TalentEntry const* talentInfo, uint8 rank, bool reveal, uint8 level)
    {
        uint8 currentRank = rank;
        uint32 spellId = talentInfo->RankID[currentRank];
        SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
        if (!spellInfo)
            return false;
        uint8 known = TalentRank(player, talentInfo);     // the rank known (1 up), 0 for none
        bool upgrade = known > 0;

        bool learned = false;
        if (talentInfo->addToSpellBook && !spellInfo->HasAttribute(SPELL_ATTR0_PASSIVE)
            && !spellInfo->HasEffect(SPELL_EFFECT_LEARN_SPELL))
        {
            player->learnSpell(spellId);
            learned = true;
        }

        if (!learned)
            player->SendLearnPacket(spellId, true);

        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
            if (effect.IsEffect(SPELL_EFFECT_LEARN_SPELL) && sSpellMgr->IsAdditionalTalentSpell(effect.TriggerSpell))
                player->learnSpell(effect.TriggerSpell);

        // The rank known goes (addTalent removes it), and any lower one left from before.
        for (uint8 i = 0; known && i + 1 < known; ++i)
            if (talentInfo->RankID[i] && player->HasTalent(talentInfo->RankID[i], player->GetActiveSpec()))
                player->_removeTalent(talentInfo->RankID[i], player->GetActiveSpecMask());
        player->addTalent(spellId, player->GetActiveSpecMask(), known);
        SyncTalentCount(player);
        Announce(player, spellId, upgrade ? "talent rank up" : "new talent");
        UpgradeRanks(player);                   // an ability the talent teaches: every rank the level allows
        if (reveal)
            Classless::RevealTalent(player, talentInfo->TalentID, spellId, currentRank + 1,
                level ? level : player->GetLevel());
        return true;
    }

    uint8 AbilityUnlockLevel(Ability const& ability)
    {
        return std::max<uint8>(ability.Ranks.front().Level, FIRST_ROLL_LEVEL + 1);
    }

    uint8 TalentUnlockLevel(TalentEntry const* talentInfo)
    {
        return uint8(std::max<uint32>(TALENT_TIER_LEVEL + TALENT_TIER_LEVELS * talentInfo->Row, FIRST_ROLL_LEVEL));
    }
}

namespace
{
    void DestroyTomes(Player* player)
    {
        for (uint32 entry : { TOME_OF_RANDOMIZATION, TOME_OF_SELECTION })
            if (uint32 count = player->GetItemCount(entry, true))
                player->DestroyItemCount(entry, count, true);
    }

    // Unlearns banned abilities; returns how many the player had.
    uint32 RemoveBanned(Player* player)
    {
        uint32 removed = 0;
        for (Ability const& ability : Abilities())
        {
            if (!ability.Banned || KnownRank(player, ability) < 0)
                continue;

            for (Rank const& rank : ability.Ranks)
                if (player->HasSpell(rank.SpellId))
                    player->removeSpell(rank.SpellId, SPEC_MASK_ALL, false);

            ++removed;
        }

        return removed;
    }

    // Learns a random capstone of the player's role (no role: any) they can learn; another role's only when none of
    // theirs can be (a form or pet it needs); nullptr if none.
    Ability const* GrantCapstone(Player* player)
    {
        Role role = GetRole(player);
        std::vector<Ability const*> candidates, others;
        for (Ability const& ability : Abilities())
            if (ability.Capstone && CanLearn(player, ability)
                && !IsBlacklisted(player, FirstRankName(ability.Ranks.front().SpellId)))
                (role == ROLE_NONE || (ability.CapstoneRoles & RoleMask(role)) ? candidates : others)
                    .push_back(&ability);

        if (candidates.empty())
            candidates = std::move(others);
        if (candidates.empty())
            return nullptr;

        Ability const* ability = candidates[urand(0, uint32(candidates.size() - 1))];
        Learn(player, *ability, "capstone ability");
        return ability;
    }

    // Card slots (specs.cpp): a roll gives the specialization's next slotted card instead of a random one, the earliest
    // unlock level first (slot order among equals): a Skill Card for an ability roll, a Talent Card for a talent roll.
    // A card the Hero cannot learn yet only for what it needs (its form, stance, pet or partner) has the roll bring
    // that need, and comes on the next. A card that has given what it holds leaves its slot (Specs::ConsumeCard): a
    // reroll never brings it back. A Skill Card is
    // every version of its ability (Cards::Versions): it comes once one can be learned (Mangle for a Hero with Cat
    // Form or Dire Bear Form, Bloodlust's card as Heroism for the Alliance), unless one is known already, and
    // teaches every version the Hero's faction and level allow, in whatever form it is cast (as the Mangle talent
    // teaches Mangle (Cat) and Mangle (Bear)).
    Ability const* GrantSlottedAbility(Player* player, uint8 rollLevel)
    {
        Ability const* chosen = nullptr;
        std::vector<Ability const*> const* chosenVersions = nullptr;
        uint8 chosenLevel = 0;
        uint32 chosenCard = 0;
        Ability const* waiting = nullptr;       // a card its level allows, held back by what it needs
        for (auto const& [kind, id] : Specs::SlottedCards(player))
        {
            if (kind != 0)
                continue;
            std::vector<Ability const*> const& versions = Cards::Versions(id);
            if (std::any_of(versions.begin(), versions.end(),
                [player](Ability const* version) { return KnownRank(player, *version) >= 0; }))
                continue;
            for (Ability const* ability : versions)
            {
                if (ability->Capstone || AbilityUnlockLevel(*ability) > rollLevel)
                    continue;
                if (CanLearn(player, *ability))
                {
                    if (uint8 unlock = AbilityUnlockLevel(*ability); !chosen || unlock < chosenLevel)
                    {
                        chosen = ability;
                        chosenVersions = &versions;
                        chosenLevel = unlock;
                        chosenCard = id;
                    }
                }
                else if (!waiting && ability->Offered && BestRank(player, *ability) >= 0
                    && KnownRank(player, *ability) < 0 && FitsPlayer(player, *ability)
                    && !PetConflict(player, *ability))
                    waiting = ability;
            }
        }
        // No card can come yet, one only for what it needs (Ambush without Stealth): the roll brings that need, so
        // the card comes on the next (it waited for a reroll before).
        if (!chosen && waiting)
            for (std::vector<uint32> const& givers : waiting->Requires)
            {
                if (std::any_of(givers.begin(), givers.end(), [player](uint32 firstRank)
                    {
                        Ability const* giver = FindAbility(firstRank);
                        return giver ? KnownRank(player, *giver) >= 0 : player->HasSpell(firstRank);
                    }))
                    continue;
                for (uint32 firstRank : givers)
                    if (Ability const* giver = FindAbility(firstRank); giver && !giver->Capstone
                        && CanLearn(player, *giver))
                    {
                        LOG_DEBUG("module", "Wildcard: {} got {} for slotted card {}", player->GetName(),
                            FirstRankName(firstRank), FirstRankName(waiting->Ranks.front().SpellId));
                        Learn(player, *giver, "for a slotted card");
                        return giver;
                    }
            }
        if (chosen)
        {
            LOG_DEBUG("module", "Wildcard: {} got slotted ability {} at level {}", player->GetName(),
                FirstRankName(chosen->Ranks.front().SpellId), rollLevel);
            Learn(player, *chosen, "slotted card");
            for (Ability const* version : *chosenVersions)
                if (version != chosen && !version->Capstone && KnownRank(player, *version) < 0
                    && BestRank(player, *version) >= 0 && FitsPlayer(player, *version)
                    && !PetConflict(player, *version))
                    Learn(player, *version, "slotted card");
            Specs::ConsumeCard(player, 0, chosenCard);
        }
        return chosen;
    }

    bool GrantSlottedTalent(Player* player, bool reveal, uint8 rollLevel)
    {
        TalentEntry const* chosen = nullptr;
        uint8 chosenLevel = 0;
        for (auto const& [kind, id] : Specs::SlottedCards(player))
            if (TalentEntry const* talentInfo = kind == 1 ? sTalentStore.LookupEntry(id) : nullptr;
                talentInfo && talentInfo->RankID[0] && !TalentAbility(id) && !TalentRank(player, talentInfo))
                if (uint8 unlock = TalentUnlockLevel(talentInfo); unlock <= rollLevel
                    && (!chosen || unlock < chosenLevel))
                {
                    chosen = talentInfo;
                    chosenLevel = unlock;
                }
        if (!chosen)
            return false;
        LOG_DEBUG("module", "Wildcard: {} got slotted talent {} at level {}", player->GetName(),
            FirstRankName(chosen->RankID[0]), rollLevel);
        if (!LearnTalentRank(player, chosen, TopRank(chosen), reveal, rollLevel))
            return false;
        Specs::ConsumeCard(player, 1, chosen->TalentID);
        return true;
    }

    // A Hero holding two or more defensive talents of one name (Toughness from the Warrior's and the Paladin's trees;
    // DefensiveTalent) keeps the first in the talent list and loses the others: CatchUp rolls them anew.
    bool DropDuplicateDefenses(Player* player)
    {
        std::unordered_set<std::string> held;
        bool dropped = false;
        for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
        {
            TalentEntry const* talentInfo = sTalentStore.LookupEntry(i);
            if (!talentInfo || !TalentRank(player, talentInfo)
                || !DefensiveTalent(sSpellMgr->GetSpellInfo(talentInfo->RankID[0])))
                continue;
            if (held.insert(FirstRankName(talentInfo->RankID[0])).second)
                continue;
            LOG_INFO("module", "mod-titan: {} loses a second {} (talent {}): one defensive talent of a name",
                player->GetName(), FirstRankName(talentInfo->RankID[0]), talentInfo->TalentID);
            Wildcard::RemoveTalent(player, talentInfo);
            dropped = true;
        }
        return dropped;
    }

    // Grants what the player's level is owed. Level-ups (levelUp) play a spin in the Classless window
    // for each ability and talent; catching up at login does not.
    void CatchUp(Player* player, bool grantAbilities, bool levelUp)
    {
        // A dormant specialization (never built) holds nothing until the Hero prestiges in it.
        if (Specs::IsDormant(player))
            return;
        uint8 level = player->GetLevel();

        // Banned abilities go, and are owed again (rolled anew below).
        if (uint32 removed = RemoveBanned(player))
        {
            uint32 granted = player->GetPlayerSetting(SETTING_SOURCE, SETTING_ABILITIES_GRANTED).value;
            player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_ABILITIES_GRANTED,
                granted > removed ? granted - removed : 0);
        }

        // The kit locks: picks never spent are rolled at random, and the tomes are gone.
        if (IsKitLocked(player))
        {
            for (uint32 picks = GetPicks(player); picks; --picks)
                if (!GrantRandom(player, "kit ability"))
                    break;

            SetPicks(player, 0);
            DestroyTomes(player);
        }

        if (grantAbilities)
        {
            // Odd levels from FIRST_ROLL_LEVEL + 1 (9, 11, ...).
            uint32 owed = KIT_SIZE + (level > FIRST_ROLL_LEVEL ? (level - FIRST_ROLL_LEVEL + 1) / 2 : 0);
            uint32 granted = player->GetPlayerSetting(SETTING_SOURCE, SETTING_ABILITIES_GRANTED).value;
            uint32 const before = granted;
            // Kit abilities come without a roll (the tomes handle them).
            while (granted < owed)
            {
                bool kit = granted < KIT_SIZE;
                // The roll's level: the odd ones from FIRST_ROLL_LEVEL + 1, one each.
                uint8 rollLevel = kit ? 0 : uint8(FIRST_ROLL_LEVEL + 1 + 2 * (granted - KIT_SIZE));
                Ability const* ability = kit ? nullptr : GrantSlottedAbility(player, rollLevel);
                if (!ability)
                    ability = GrantRandom(player, kit ? "kit ability" : "new ability");
                if (!ability)
                    break;

                ++granted;
                if (!kit && levelUp)
                    Classless::Reveal(player, *ability, std::min(rollLevel, level));
            }

            if (granted != before)
                player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_ABILITIES_GRANTED, granted);

            // CAPSTONE_LEVEL's roll: a capstone. A Hero past it holding none (a capstone reroll lost one) has one
            // rolled anew.
            if (level >= CAPSTONE_LEVEL && (!player->GetPlayerSetting(SETTING_SOURCE, SETTING_CAPSTONE_GRANTED).value
                || !KnowsCapstone(player)))
                if (Ability const* capstone = GrantCapstone(player))
                {
                    player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_CAPSTONE_GRANTED, 1);
                    if (levelUp)
                        Classless::Reveal(player, *capstone, CAPSTONE_LEVEL);
                }
        }

        UpgradeRanks(player);

        // A second defensive talent of a name (rolled before 2026-12-28) goes; its roll is owed again (below).
        bool talentsDropped = DropDuplicateDefenses(player);

        // Even levels from FIRST_ROLL_LEVEL (8, 10, ...), but CAPSTONE_LEVEL's (a capstone, above).
        uint32 lastTalentLevel = std::min<uint32>(level, CAPSTONE_LEVEL - 1);
        uint32 owedTalents = level >= FIRST_ROLL_LEVEL ? (lastTalentLevel - FIRST_ROLL_LEVEL) / 2 + 1 : 0;
        bool talentsChanged = UpgradeTalents(player) || talentsDropped;
        // The roll's level: the even ones from FIRST_ROLL_LEVEL, one each.
        for (uint32 spent = RolledTalents(player); spent < owedTalents; ++spent)
        {
            uint8 rollLevel = uint8(std::min<uint32>(FIRST_ROLL_LEVEL + 2 * spent, level));
            if (!GrantSlottedTalent(player, levelUp, rollLevel) && !GrantTalent(player, levelUp, rollLevel))
                break;
            talentsChanged = true;
        }

        if (talentsChanged)
            player->InitTalentForLevel();

        Classless::SendKnown(player);
        Classless::SendState(player);
    }
}

namespace Wildcard
{
    bool IsHero(Player const* player)
    {
        return player->getClass() == HERO_CLASS;
    }

    // Every class trainer spell, grouped into rank chains with the level each rank needs, plus the
    // level 1 abilities no trainer teaches (talent and starting spells). Built on first use, after the
    // world database is loaded.
    std::vector<Ability> const& Abilities()
    {
        static std::vector<Ability> const abilities = []
        {
            std::unordered_map<uint32, uint8> trainerLevel;
            std::unordered_map<uint32, uint8> trainerClass;
            for (uint8 classId = CLASS_WARRIOR; classId < MAX_CLASSES; ++classId)
            {
                if (!sChrClassesStore.LookupEntry(classId))
                    continue;

                for (Trainer::Trainer const* trainer : sObjectMgr->GetClassTrainers(classId))
                    for (Trainer::Spell const& trainerSpell : trainer->GetSpells())
                        for (uint32 spellId : TaughtSpells(trainerSpell.SpellId))
                        {
                            auto [itr, isNew] = trainerLevel.emplace(spellId, trainerSpell.ReqLevel);
                            if (!isNew)
                                itr->second = std::min(itr->second, trainerSpell.ReqLevel);
                            trainerClass.emplace(spellId, classId);
                        }
            }

            std::vector<Ability> result;
            std::unordered_set<uint32> chains;
            auto addChain = [&](uint32 firstRank, uint8 classId)
            {
                if (!chains.insert(firstRank).second)
                    return;

                Ability ability { };
                ability.ClassId = classId;
                for (uint32 rank = firstRank; rank; rank = sSpellMgr->GetNextSpellInChain(rank))
                {
                    SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(rank);
                    if (!spellInfo)
                        break;

                    // Ranks no trainer teaches (a class's starting rank 1) use the spell's own level.
                    auto itr = trainerLevel.find(rank);
                    uint8 level = itr != trainerLevel.end() ? itr->second
                        : uint8(std::max<uint32>(1, spellInfo->SpellLevel));
                    ability.Ranks.push_back({ rank, level });

                    if (!ability.ClassId)
                        if (auto classItr = trainerClass.find(rank); classItr != trainerClass.end())
                            ability.ClassId = classItr->second;
                }

                if (!ability.Ranks.empty())
                {
                    ability.SkillLine = ClassSkillLine(firstRank);
                    result.push_back(std::move(ability));
                }
            };

            for (auto const& [spellId, level] : trainerLevel)
                addChain(sSpellMgr->GetFirstSpellInChain(spellId), 0);

            std::unordered_map<uint32, uint8> skillClass;      // class skill line -> class
            for (Ability const& ability : result)
                if (ability.SkillLine && ability.ClassId)
                    skillClass.emplace(ability.SkillLine, ability.ClassId);

            auto hasName = [](Ability const& ability, std::string_view name)
            {
                return std::any_of(ability.Ranks.begin(), ability.Ranks.end(),
                    [name](Rank const& rank) { return SpellName(rank.SpellId) == name; });
            };

            // Level 1 abilities no trainer teaches: found in the class skill lines (talents, starting spells).
            // What a found spell teaches counts as that ability (Feral Charge: its Bear and Cat versions).
            std::unordered_set<std::string_view> found;
            std::unordered_set<uint32> foundLevelOne;
            for (char const* name : LEVEL_ONE_ABILITIES)
            {
                if (std::any_of(result.begin(), result.end(), [&](Ability const& a) { return hasName(a, name); }))
                    continue;

                // The first spell of that name in a class skill line: the others are its parts (Tame Beast's
                // channel, Stormstrike's two hits), which would show as more abilities of the same name.
                SkillLineAbilityEntry const* first = nullptr;
                for (uint32 i = 0; i < sSkillLineAbilityStore.GetNumRows(); ++i)
                {
                    SkillLineAbilityEntry const* entry = sSkillLineAbilityStore.LookupEntry(i);
                    if (!entry || SpellName(entry->Spell) != name)
                        continue;

                    SkillLineEntry const* skill = sSkillLineStore.LookupEntry(entry->SkillLine);
                    if (!skill || skill->categoryId != SKILL_CATEGORY_CLASS)
                        continue;

                    if (!first || sSpellMgr->GetFirstSpellInChain(entry->Spell)
                        < sSpellMgr->GetFirstSpellInChain(first->Spell))
                        first = entry;
                }
                if (!first)
                    continue;

                auto classItr = skillClass.find(first->SkillLine);
                for (uint32 spellId : TaughtSpells(first->Spell))
                {
                    uint32 firstRank = sSpellMgr->GetFirstSpellInChain(spellId);
                    addChain(firstRank, classItr != skillClass.end() ? classItr->second : 0);
                    foundLevelOne.insert(firstRank);
                    found.insert(name);
                }
            }

            // The talents' abilities: their chains (what the talent's rank 1 teaches, or itself), at their tier's
            // level.
            std::unordered_map<uint32, std::pair<uint32, uint8>> talentAbilities;  // first rank -> talent, level
            // What else a talent teaches, learned along with its ability (Metamorphosis: Shadow Cleave and its
            // hidden aura; Tree of Life: its passive).
            std::unordered_map<uint32, std::vector<uint32>> talentCompanions;     // ability -> companions
            std::unordered_set<uint32> talentExtras;
            for (uint32 i = 0; i < sTalentStore.GetNumRows(); ++i)
            {
                TalentEntry const* talent = sTalentStore.LookupEntry(i);
                if (!talent || !talent->RankID[0])
                    continue;

                TalentTabEntry const* tab = sTalentTabStore.LookupEntry(talent->TalentTab);
                if (!tab || tab->petTalentMask || !(tab->ClassMask & HERO_TALENT_CLASSMASK))
                    continue;

                // Listed, or a talent among the level 1 abilities (Crusader Strike, Mutilate, Stormstrike): either way
                // an ability, never a talent roll.
                std::string_view name = SpellName(talent->RankID[0]);
                auto listed = std::find_if(std::begin(TALENT_ABILITIES), std::end(TALENT_ABILITIES),
                    [name](char const* listedName) { return name == listedName; });
                bool levelOneTalent = std::any_of(std::begin(LEVEL_ONE_ABILITIES), std::end(LEVEL_ONE_ABILITIES),
                    [name](char const* listedName) { return name == listedName; });
                if (listed == std::end(TALENT_ABILITIES) && !levelOneTalent)
                    continue;
                // The Hunter's Survival Instincts (a passive) shares the Druid's name: it stays a talent.
                if ((tab->ClassMask & (1 << (CLASS_HUNTER - 1))) && name == "Survival Instincts")
                    continue;

                if (listed != std::end(TALENT_ABILITIES))
                    found.insert(*listed);
                uint8 classId = 0;
                for (uint8 c = CLASS_WARRIOR; c <= CLASS_DEMON_HUNTER; ++c)
                    if (tab->ClassMask & (1 << (c - 1)))
                        classId = c;
                uint8 level = uint8(std::min<uint32>(CAPSTONE_LEVEL, 10 + 5 * talent->Row));
                // Its abilities: what it teaches by its own name, shown and cast (Mangle (Cat), Mangle (Bear)); the
                // rest come along.
                std::vector<uint32> taught = TaughtSpells(talent->RankID[0]), mains, extras;
                for (uint32 spellId : taught)
                {
                    SpellInfo const* taughtInfo = sSpellMgr->AssertSpellInfo(spellId);
                    bool main = taught.size() == 1 || (!taughtInfo->IsPassive()
                        && !taughtInfo->HasAttribute(SPELL_ATTR0_DO_NOT_DISPLAY) && SpellName(spellId).starts_with(name)
                        && std::none_of(mains.begin(), mains.end(),
                            [&](uint32 other) { return SpellName(other) == SpellName(spellId); }));
                    uint32 firstRank = sSpellMgr->GetFirstSpellInChain(spellId);
                    addChain(firstRank, classId);
                    (main ? mains : extras).push_back(firstRank);
                }
                for (uint32 firstRank : mains)
                {
                    talentAbilities[firstRank] = { talent->TalentID, level };
                    talentCompanions[firstRank] = extras;
                }
                talentExtras.insert(extras.begin(), extras.end());
            }

            auto matches = [&](Ability const& ability, auto const& names)
            {
                bool matched = false;
                for (std::string_view name : names)
                    if (hasName(ability, name))
                    {
                        found.insert(name);
                        matched = true;
                    }
                return matched;
            };

            std::vector<uint32> companions;
            for (Ability& ability : result)
            {
                uint32 firstRank = ability.Ranks.front().SpellId;
                bool runeforging = std::any_of(ability.Ranks.begin(), ability.Ranks.end(), [](Rank const& rank)
                {
                    SkillLineAbilityMapBounds bounds = sSpellMgr->GetSkillLineAbilityMapBounds(rank.SpellId);
                    return std::any_of(bounds.first, bounds.second,
                        [](auto const& pair) { return pair.second->SkillLine == SKILL_RUNEFORGING; });
                });
                ability.Banned = matches(ability, BANNED_ABILITIES) || runeforging;
                // A pet's own ability a Hunter's trainer lists (the pet's Growl, 2649): never the Hero's, whatever
                // class it was filed under. The Druid's (6795) stays.
                if (hasName(ability, "Growl") && firstRank != SPELL_DRUID_GROWL)
                    ability.Banned = true;
                bool levelOne = matches(ability, LEVEL_ONE_ABILITIES) || foundLevelOne.count(firstRank);
                for (LevelOneClass const& only : LEVEL_ONE_CLASS_ONLY)
                    if (hasName(ability, only.Name) && ability.ClassId != only.ClassId)
                        levelOne = false;
                ability.Companion = matches(ability, TAME_BEAST_COMPANIONS);
                if (ability.Companion)
                {
                    companions.push_back(firstRank);
                    levelOne = true;
                }
                if (talentExtras.count(firstRank) && !talentAbilities.count(firstRank))
                    ability.Companion = true;

                if (auto talentItr = talentAbilities.find(firstRank); talentItr != talentAbilities.end())
                {
                    ability.TalentId = talentItr->second.first;
                    ability.Ranks.front().Level = talentItr->second.second;
                }

                if (levelOne)
                    ability.Ranks.front().Level = 1;

                if (ability.TalentId)
                    for (CapstoneName const& capstone : CAPSTONE_ABILITIES)
                        if (hasName(ability, capstone.Name))
                        {
                            found.insert(capstone.Name);
                            ability.Capstone = true;
                            ability.CapstoneRoles = capstone.Roles;
                        }
                if (ability.Capstone)
                    ability.Ranks.front().Level = CAPSTONE_LEVEL;
                else
                    ability.Ranks.front().Level = Reachable(ability.Ranks.front().Level);

                SpellInfo const* firstInfo = sSpellMgr->AssertSpellInfo(firstRank);
                ability.Offered = !ability.Banned && !ability.Companion && firstRank != SPELL_PICK_LOCK
                    && (levelOne || ability.TalentId || (!GetTalentSpellCost(firstRank) && !firstInfo->IsPassive()));
            }

            for (Ability& ability : result)
            {
                if (hasName(ability, TAME_BEAST))
                    ability.Companions = companions;
                if (auto itr = talentCompanions.find(ability.Ranks.front().SpellId); itr != talentCompanions.end())
                    ability.Companions = itr->second;
            }

            // Group buffs: their single-target buff's companions, never offered on their own.
            for (GroupVersion const& pair : GROUP_VERSIONS)
            {
                std::vector<Ability*> singles, groups;
                for (Ability& ability : result)
                {
                    if (hasName(ability, pair.Single))
                        singles.push_back(&ability);
                    else if (hasName(ability, pair.Group))
                        groups.push_back(&ability);
                }
                if (singles.empty() || groups.empty())
                    LOG_WARN("module", "mod-titan: Wildcard group version \"{}\" / \"{}\" matches no ability",
                        pair.Single, pair.Group);
                for (Ability* group : groups)
                {
                    group->Companion = true;
                    group->Offered = false;
                    for (Ability* single : singles)
                        if (single->ClassId == group->ClassId)
                            single->Companions.push_back(group->Ranks.front().SpellId);
                }
            }

            for (CustomAbility const& custom : CUSTOM_ABILITIES)
            {
                if (!sSpellMgr->GetSpellInfo(custom.SpellId))
                {
                    LOG_ERROR("module", "mod-titan: Wildcard ability spell {} is missing (is "
                        "titan_demon_hunter_spells.sql applied?)", custom.SpellId);
                    continue;
                }

                // Later ranks (spell_ranks, client-patch/patch_ranks.py) at their spells' levels.
                Ability ability { };
                ability.Ranks.push_back({ custom.SpellId, custom.Level });
                for (uint32 rank = sSpellMgr->GetNextSpellInChain(custom.SpellId); rank;
                    rank = sSpellMgr->GetNextSpellInChain(rank))
                    ability.Ranks.push_back({ rank, uint8(sSpellMgr->AssertSpellInfo(rank)->SpellLevel) });
                ability.ClassId = custom.ClassId;
                ability.SkillLine = custom.SkillLine;
                ability.Offered = true;
                for (CustomCapstone const& capstone : CUSTOM_CAPSTONES)
                    if (capstone.SpellId == custom.SpellId)
                    {
                        ability.Capstone = true;
                        ability.CapstoneRoles = capstone.Roles;
                    }
                if (ability.Capstone)
                    ability.Ranks.front().Level = CAPSTONE_LEVEL;
                result.push_back(std::move(ability));
            }

            // Requirements. Forms and stances: the abilities whose spells give each form (any rank).
            // Stealth: those that stealth. Pets: by name or class. Combo points: those awarding them.
            std::unordered_map<uint32, std::vector<uint32>> formGivers;
            std::vector<uint32> stealthGivers;
            std::vector<uint32> comboGivers;
            for (Ability const& ability : result)
            {
                uint32 firstRank = ability.Ranks.front().SpellId;
                for (Rank const& rank : ability.Ranks)
                    for (SpellEffectInfo const& effect : sSpellMgr->AssertSpellInfo(rank.SpellId)->GetEffects())
                    {
                        if (effect.ApplyAuraName == SPELL_AURA_MOD_SHAPESHIFT && effect.MiscValue > 0)
                        {
                            std::vector<uint32>& givers = formGivers[effect.MiscValue];
                            if (std::find(givers.begin(), givers.end(), firstRank) == givers.end())
                                givers.push_back(firstRank);
                        }
                        else if (effect.ApplyAuraName == SPELL_AURA_MOD_STEALTH
                            && std::find(stealthGivers.begin(), stealthGivers.end(), firstRank) == stealthGivers.end())
                            stealthGivers.push_back(firstRank);
                        if (effect.Effect == SPELL_EFFECT_ADD_COMBO_POINTS && ability.Offered && !ability.Banned
                            && std::find(comboGivers.begin(), comboGivers.end(), firstRank) == comboGivers.end())
                            comboGivers.push_back(firstRank);
                    }
                if (ability.Offered && !ability.Banned
                    && std::any_of(std::begin(CODE_BUILDERS), std::end(CODE_BUILDERS),
                        [&](char const* name) { return hasName(ability, name); })
                    && std::find(comboGivers.begin(), comboGivers.end(), firstRank) == comboGivers.end())
                    comboGivers.push_back(firstRank);
            }

            auto byNames = [&](std::span<char const* const> names)
            {
                std::vector<uint32> givers;
                for (Ability const& ability : result)
                    if (std::any_of(names.begin(), names.end(),
                        [&](char const* name) { return hasName(ability, name); }))
                        givers.push_back(ability.Ranks.front().SpellId);
                return givers;
            };

            uint32 unreachable = 0, finishers = 0;
            for (Ability& ability : result)
            {
                if (!ability.Offered)
                    continue;

                SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(ability.Ranks.front().SpellId);
                if (spellInfo->Stances && !spellInfo->HasAttribute(SPELL_ATTR2_ALLOW_WHILE_NOT_SHAPESHIFTED))
                {
                    std::vector<uint32> givers;
                    for (auto const& [form, formAbilities] : formGivers)
                        if (spellInfo->Stances & (1 << (form - 1)))
                            givers.insert(givers.end(), formAbilities.begin(), formAbilities.end());
                    ability.Requires.push_back(std::move(givers));
                }

                // Stealth that works with its form: Prowl (in Cat Form) for Pounce, Stealth for Ambush.
                if (spellInfo->HasAttribute(SPELL_ATTR0_ONLY_STEALTHED))
                {
                    std::vector<uint32> givers;
                    for (uint32 giver : stealthGivers)
                    {
                        uint32 giverStances = sSpellMgr->AssertSpellInfo(giver)->Stances;
                        bool givesForm = std::any_of(formGivers.begin(), formGivers.end(), [&](auto const& pair)
                        {
                            return (spellInfo->Stances & (1 << (pair.first - 1)))
                                && std::find(pair.second.begin(), pair.second.end(), giver) != pair.second.end();
                        });
                        bool sameForm = spellInfo->Stances ? (giverStances & spellInfo->Stances) != 0 : !giverStances;
                        if (givesForm || sameForm)
                            givers.push_back(giver);
                    }
                    ability.Requires.push_back(std::move(givers));
                }

                std::span<char const* const> pets;
                for (NeedsPet const& needs : PET_ABILITIES)
                    if (hasName(ability, needs.Name))
                        pets = needs.Pets;
                if (pets.empty())
                    for (SpellEffectInfo const& effect : spellInfo->GetEffects())
                        if (effect.TargetA.GetTarget() == TARGET_UNIT_PET
                            || effect.TargetB.GetTarget() == TARGET_UNIT_PET)
                            pets = ClassPets(ability.ClassId);
                if (!pets.empty())
                    ability.Requires.push_back(byNames(pets));
                for (NeedsPet const& pair : PAIRED_ABILITIES)
                    if (hasName(ability, pair.Name))
                        ability.Requires.push_back(byNames(pair.Pets));
                for (char const* name : CLASS_ABILITIES)
                    if (hasName(ability, name))
                    {
                        std::vector<uint32> givers;
                        for (Ability const& other : result)
                            if (&other != &ability && other.ClassId == ability.ClassId && other.Offered && !other.Banned
                                && !other.Companion)
                                givers.push_back(other.Ranks.front().SpellId);
                        ability.ClassGroup = int8(ability.Requires.size());
                        ability.Requires.push_back(std::move(givers));
                    }

                // A finisher (it spends combo points): only with an ability awarding them.
                auto named = [&](auto const& names)
                {
                    return std::any_of(std::begin(names), std::end(names),
                        [&](char const* name) { return hasName(ability, name); });
                };
                bool finisher = (std::any_of(ability.Ranks.begin(), ability.Ranks.end(), [](Rank const& rank)
                {
                    return sSpellMgr->AssertSpellInfo(rank.SpellId)->NeedsComboPoints();
                }) || named(SCRIPTED_FINISHERS)) && !named(NOT_FINISHERS);
                if (finisher)
                {
                    ability.ComboGroup = int8(ability.Requires.size());
                    ability.Requires.push_back(comboGivers);
                    ++finishers;
                }

                if (std::any_of(ability.Requires.begin(), ability.Requires.end(),
                    [](std::vector<uint32> const& givers) { return givers.empty(); }))
                    ++unreachable;
            }

            // Roles.
            for (Ability& ability : result)
            {
                SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(ability.Ranks.front().SpellId);
                ability.Roles = HybridRoles(ability.ClassId, spellInfo, SpellRoles(spellInfo));
                for (RoleAbility const& tagged : ROLE_ABILITIES)
                    if (hasName(ability, tagged.Name))
                        ability.Roles = tagged.Roles;
                if (!ability.Roles)
                    ability.Roles = FallbackRoles(ability.ClassId, spellInfo);
                // The Demon Hunter's Vengeance is a tank's: its damage serves a tank too.
                if (ability.SkillLine == SKILL_VENGEANCE && ability.Roles)
                    ability.Roles |= TAG_TANK;
            }

            if (unreachable)
                LOG_INFO("module", "mod-titan: Wildcard: {} abilities need a form, stealth or pet no ability gives; "
                    "they are never rolled", unreachable);
            LOG_INFO("module", "mod-titan: Wildcard: {} finishers need one of {} combo point builders", finishers,
                comboGivers.size());
            for (char const* name : SCRIPTED_FINISHERS)
                if (std::none_of(result.begin(), result.end(), [&](Ability const& a) { return hasName(a, name); }))
                    LOG_WARN("module", "mod-titan: Wildcard scripted finisher \"{}\" matches no ability", name);

            for (char const* name : BANNED_ABILITIES)
                if (!found.count(name))
                    LOG_WARN("module", "mod-titan: Wildcard banned ability \"{}\" matches no class spell", name);
            for (char const* name : TALENT_ABILITIES)
                if (!found.count(name))
                    LOG_WARN("module", "mod-titan: Wildcard talent ability \"{}\" matches no talent", name);
            for (CapstoneName const& capstone : CAPSTONE_ABILITIES)
                if (!found.count(capstone.Name))
                    LOG_WARN("module", "mod-titan: Wildcard capstone \"{}\" matches no talent ability",
                        capstone.Name);
            for (char const* name : LEVEL_ONE_ABILITIES)
                if (!found.count(name))
                    LOG_WARN("module", "mod-titan: Wildcard level 1 ability \"{}\" matches no class spell", name);

            LOG_INFO("module", "mod-titan: Wildcard pool has {} abilities ({} rank chains, {} banned, {} from talents, "
                "{} capstones)",
                std::count_if(result.begin(), result.end(), [](Ability const& a) { return a.Offered; }), result.size(),
                std::count_if(result.begin(), result.end(), [](Ability const& a) { return a.Banned; }),
                std::count_if(result.begin(), result.end(), [](Ability const& a) { return a.TalentId != 0; }),
                std::count_if(result.begin(), result.end(), [](Ability const& a) { return a.Capstone; }));
            return result;
        }();

        return abilities;
    }

    char const* CustomSkillLineName(uint32 skillLine)
    {
        for (auto const& [id, name] : CUSTOM_SKILL_LINES)
            if (id == skillLine)
                return name;

        return nullptr;
    }

    Ability const* FindAbility(uint32 firstRankSpellId)
    {
        static std::unordered_map<uint32, Ability const*> const byFirstRank = []
        {
            std::unordered_map<uint32, Ability const*> map;
            for (Ability const& ability : Abilities())
                map.emplace(ability.Ranks.front().SpellId, &ability);
            return map;
        }();

        auto itr = byFirstRank.find(firstRankSpellId);
        return itr != byFirstRank.end() ? itr->second : nullptr;
    }

    // The heals of the healer's abilities (an ability tagged for the Healer role: every rank, and the spells their
    // effects and auras trigger, two deep), and the ones a script or a totem casts for them: Prayer of Mending's
    // heal, Vivify's splash, Earthliving's heal, Healing Stream's, Lightwell's Renew, Beacon of Light's.
    bool IsHealerHeal(uint32 spellId)
    {
        static std::unordered_set<uint32> const heals = []
        {
            std::unordered_set<uint32> set;
            std::function<void(uint32, uint8)> add = [&](uint32 id, uint8 depth)
            {
                SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(id);
                if (!spellInfo || !set.insert(id).second || depth >= 2)
                    return;
                for (SpellEffectInfo const& effect : spellInfo->GetEffects())
                    if (effect.TriggerSpell)
                        add(effect.TriggerSpell, depth + 1);
            };
            for (Ability const& ability : Abilities())
                if (ability.Roles & TAG_HEALER)
                    for (Rank const& rank : ability.Ranks)
                        add(rank.SpellId, 0);
            // Their scripted and summoned heals, every rank.
            for (uint32 first : { 33110u, 90310u, 51945u, 7001u, 53652u, 53654u })
                for (uint32 id = first; id; id = sSpellMgr->GetNextSpellInChain(id))
                    set.insert(id);
            for (uint32 id : { 52041u, 52042u, 52046u, 52047u, 52048u, 52049u, 52050u, 58759u, 58760u, 58761u })
                set.insert(id);
            return set;
        }();
        return heals.contains(spellId);
    }

    // Index of the highest rank the player knows, or -1.
    int32 KnownRank(Player const* player, Ability const& ability)
    {
        for (int32 i = int32(ability.Ranks.size()) - 1; i >= 0; --i)
            if (player->HasSpell(ability.Ranks[i].SpellId))
                return i;

        return -1;
    }

    GearStat GearStatOf(Player* player)
    {
        Role role = GetRole(player);
        if (role == ROLE_HEALER)
            return GEAR_STAT_INTELLECT;
        if (role == ROLE_NONE)
            return GEAR_STAT_UNKNOWN;
        uint32 one = 0, other = 0;                  // ranged: hunter / caster; else agility / strength
        for (Ability const& ability : Abilities())
        {
            if (!ability.Offered || !(ability.Roles & RoleMask(role)) || KnownRank(player, ability) < 0)
                continue;
            if (role == ROLE_RANGED)
            {
                ++(ability.ClassId == CLASS_HUNTER ? one : other);
                continue;
            }
            switch (ability.ClassId)
            {
                case CLASS_ROGUE: case CLASS_HUNTER: case CLASS_DRUID: case CLASS_SHAMAN:
                case CLASS_DEMON_HUNTER: case CLASS_MONK: ++one; break;
                case CLASS_WARRIOR: case CLASS_PALADIN: case CLASS_DEATH_KNIGHT: ++other; break;
                default: break;
            }
        }
        if (!one && !other)
            return GEAR_STAT_UNKNOWN;
        if (role == ROLE_RANGED)
            return one > other ? GEAR_STAT_AGILITY : GEAR_STAT_INTELLECT;
        return one > other ? GEAR_STAT_AGILITY : GEAR_STAT_STRENGTH;
    }

    thread_local Ability const* rerolling = nullptr;

    void SetRerolling(Ability const* ability)
    {
        rerolling = ability;
    }

    bool MeetsRequirements(Player const* player, Ability const& ability)
    {
        return std::all_of(ability.Requires.begin(), ability.Requires.end(), [player](std::vector<uint32> const& givers)
        {
            return std::any_of(givers.begin(), givers.end(), [player](uint32 firstRank)
            {
                Ability const* giver = FindAbility(firstRank);
                if (giver && giver == rerolling)
                    return false;
                return giver ? KnownRank(player, *giver) >= 0 : player->HasSpell(firstRank);
            });
        });
    }

    // A pet ability's family by name: 1 a hunter pet (Tame Beast), 2 a demon, 3 an undead minion; 0 none.
    uint8 PetFamilyByName(std::string const& name)
    {
        auto in = [&name](std::span<char const* const> names)
        {
            return std::any_of(names.begin(), names.end(), [&name](char const* n) { return name == n; });
        };
        return in(HUNTER_PETS) ? 1 : in(DEMONS) ? 2 : in(UNDEAD_MINIONS) ? 3 : 0;
    }

    // The family of the pets a Hero summons (0: none): a Hero keeps one, so a demon summoner never tames a beast.
    uint8 KnownPetFamily(Player const* player)
    {
        static std::vector<std::pair<Ability const*, uint8>> const summons = []
        {
            std::vector<std::pair<Ability const*, uint8>> list;
            for (Ability const& ability : Abilities())
                if (uint8 family = PetFamilyByName(FirstRankName(ability.Ranks.front().SpellId)))
                    list.emplace_back(&ability, family);
            return list;
        }();
        for (auto const& [ability, family] : summons)
            if (KnownRank(player, *ability) >= 0)
                return family;
        return 0;
    }

    bool PetConflict(Player const* player, Ability const& ability)
    {
        uint8 family = PetFamilyByName(FirstRankName(ability.Ranks.front().SpellId));
        uint8 known = family ? KnownPetFamily(player) : 0;
        return family && known && family != known;
    }

    bool CanLearn(Player const* player, Ability const& ability)
    {
        return ability.Offered && BestRank(player, ability) >= 0 && KnownRank(player, ability) < 0
            && (!ability.Capstone || player->GetLevel() >= CAPSTONE_LEVEL)
            && FitsRace(player, ability.Ranks.front().SpellId) && MeetsRequirements(player, ability)
            && !PetConflict(player, ability);
    }

    bool FitsPlayer(Player const* player, Ability const& ability)
    {
        return FitsRace(player, ability.Ranks.front().SpellId);
    }

    Ability const* TalentAbility(uint32 talentId)
    {
        static std::unordered_map<uint32, Ability const*> const byTalent = []
        {
            std::unordered_map<uint32, Ability const*> map;
            for (Ability const& ability : Abilities())
                if (ability.TalentId && ability.Offered)
                    map.emplace(ability.TalentId, &ability);
            return map;
        }();

        auto itr = byTalent.find(talentId);
        return itr != byTalent.end() ? itr->second : nullptr;
    }

    void Learn(Player* player, Ability const& ability, char const* what)
    {
        // Every rank up to the best the level allows (not the best alone: a reroll left Heroes at rank 1), then
        // every other ability checked for ranks still pending.
        DropSkillLineSpells(player);
        int32 best = BestRank(player, ability);
        for (int32 i = 0; i <= best; ++i)
            if (!player->HasSpell(ability.Ranks[i].SpellId))
                player->learnSpell(ability.Ranks[i].SpellId);
        Announce(player, ability.Ranks[best].SpellId, what);

        for (uint32 companionId : ability.Companions)
            if (Ability const* companion = FindAbility(companionId))
                if (int32 top = BestRank(player, *companion); top >= 0 && KnownRank(player, *companion) < 0)
                    for (int32 i = 0; i <= top; ++i)
                        player->learnSpell(companion->Ranks[i].SpellId);
        UpgradeRanks(player);
    }

    namespace
    {
        // What the Hero's known abilities already do, for weighing a roll.
        struct RollFacts
        {
            std::array<uint8, MAX_SPELL_SCHOOL> SchoolCounts = {};  // damage abilities dealing each school
            uint32 Powers = 0;          // 1 << power type of every resource they spend (POWER_RUNE: runes)
            uint8 PetFamily = 0;        // 1 hunter pet, 2 demons, 3 undead minions; 0 none
            std::array<uint8, 8> RoleCounts = {};   // known abilities with each role tag
        };

        uint8 PetFamilyOf(Ability const& ability)
        {
            SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(ability.Ranks.front().SpellId);
            char const* name = spellInfo->SpellName[0];
            if (!name)
                return 0;
            auto in = [name](std::span<char const* const> names)
            {
                return std::any_of(names.begin(), names.end(), [name](char const* n) { return !strcmp(n, name); });
            };
            if (in(HUNTER_PETS) || !strcmp(name, "Call Pet"))
                return 1;
            if (in(DEMONS))
                return 2;
            if (in(UNDEAD_MINIONS))
                return 3;
            return 0;
        }

        bool IsCooldown(uint32 spellId)
        {
            SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(spellId);
            return spellInfo->RecoveryTime >= 10000 || spellInfo->CategoryRecoveryTime >= 10000;
        }

        // The resources a spell spends, as 1 << power type (POWER_RUNE for a rune cost).
        uint32 PowersOf(SpellInfo const* spellInfo)
        {
            uint32 powers = 0;
            if (spellInfo->ManaCost || spellInfo->ManaCostPercentage)
                powers |= 1 << spellInfo->PowerType;
            if (spellInfo->RuneCostID)
                powers |= 1 << POWER_RUNE;
            return powers;
        }

        // The schools a spell deals damage in (0 if it deals none).
        uint32 DamageSchools(SpellInfo const* spellInfo)
        {
            return (SpellRoles(spellInfo) & (TAG_MELEE | TAG_RANGED)) ? spellInfo->SchoolMask : 0;
        }

        RollFacts Facts(Player* player)
        {
            RollFacts facts;
            for (Ability const& ability : Abilities())
            {
                if (KnownRank(player, ability) < 0)
                    continue;
                SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(ability.Ranks.front().SpellId);
                uint32 schools = DamageSchools(spellInfo);
                for (uint8 school = 0; school < MAX_SPELL_SCHOOL; ++school)
                    if (schools & (1 << school))
                        ++facts.SchoolCounts[school];
                facts.Powers |= PowersOf(spellInfo);
                if (uint8 family = PetFamilyOf(ability))
                    facts.PetFamily = family;
                for (uint8 bit = 0; bit < 8; ++bit)
                    if (ability.Roles & (1 << bit))
                        ++facts.RoleCounts[bit];
            }
            return facts;
        }

        bool PetAllowed(RollFacts const& facts, Ability const& ability)
        {
            uint8 family = PetFamilyOf(ability);
            return !family || !facts.PetFamily || family == facts.PetFamily;
        }

        // The role tags the kit still lacks (0: none): 2 abilities doing the role's work.
        uint8 KitNeed(Player* player, RollFacts const& facts)
        {
            auto count = [&](uint8 tags)
            {
                uint8 n = 0;
                for (uint8 bit = 0; bit < 8; ++bit)
                    if (tags & (1 << bit))
                        n = std::max(n, facts.RoleCounts[bit]);
                return n;
            };
            switch (GetRole(player))
            {
                case ROLE_MELEE: return count(TAG_MELEE) < 2 ? TAG_MELEE : 0;
                case ROLE_RANGED: return count(TAG_RANGED) < 2 ? TAG_RANGED : 0;
                case ROLE_HEALER: return count(TAG_HEALER) < 2 ? TAG_HEALER : 0;
                case ROLE_TANK:
                    if (count(TAG_TANK) < 1)
                        return TAG_TANK;
                    return count(TAG_MELEE) < 1 ? TAG_MELEE : 0;
                default:
                    return count(TAG_MELEE | TAG_RANGED) < 2 ? uint8(TAG_MELEE | TAG_RANGED) : 0;
            }
        }

        float Weight(RollFacts const& facts, Ability const& ability)
        {
            SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(ability.Ranks.front().SpellId);
            float weight = 1.0f;
            uint32 schools = DamageSchools(spellInfo);
            uint8 matching = 0;
            for (uint8 school = 0; school < MAX_SPELL_SCHOOL; ++school)
                if (schools & (1 << school))
                    matching = std::max(matching, facts.SchoolCounts[school]);
            // A light lean only: a strong one (25% a matching ability up to 4, 40% a resource) narrowed every roll to
            // the same few abilities of the same school and resource.
            weight *= 1.0f + 0.1f * std::min<uint8>(matching, 3);
            if (uint32 powers = PowersOf(spellInfo); powers && (powers & facts.Powers))
                weight *= 1.15f;
            return weight;
        }
    }

    // Utility spells: the Mage's conjured food and water (rolled only for a Ranged Hero), and every class's
    // teleports and portals. A Mage's are rolled only for a Hero who knows another Mage ability that is not one of
    // them; all are a quarter as likely as any other ability (Weight).
    constexpr char const* CONJURES[] = { "Conjure Food", "Conjure Water", "Conjure Refreshment" };
    constexpr float UTILITY_WEIGHT = 0.25f;

    bool IsUtility(std::string const& name)
    {
        return name.rfind("Teleport", 0) == 0 || name.rfind("Portal", 0) == 0
            || std::any_of(std::begin(CONJURES), std::end(CONJURES),
                [&name](char const* conjure) { return name == conjure; });
    }

    bool ConjureAllowed(Player* player, Ability const& ability)
    {
        std::string const name = FirstRankName(ability.Ranks.front().SpellId);
        if (!IsUtility(name))
            return true;
        bool conjure = std::any_of(std::begin(CONJURES), std::end(CONJURES),
            [&name](char const* spell) { return name == spell; });
        if (conjure && GetRole(player) != ROLE_RANGED)
            return false;
        if (ability.ClassId != CLASS_MAGE)
            return true;
        for (Ability const& other : Abilities())
            if (other.ClassId == CLASS_MAGE && KnownRank(player, other) >= 0
                && !IsUtility(FirstRankName(other.Ranks.front().SpellId)))
                return true;
        return false;
    }

    // How a role weighs an ability it may roll: its own work three times over (a tank's tanking, a healer's heals, a
    // fighter's or caster's damage), the damage a tank or healer may also take once, a spell for everyone (no role:
    // a buff, utility) at half. An ability building on what the Hero knows (its need met: a finisher with its
    // builder, Swiftmend with a heal over time) half again.
    constexpr float PRIMARY_ROLE_WEIGHT = 3.0f, OTHER_ROLE_WEIGHT = 1.0f, ANY_ROLE_WEIGHT = 0.5f;
    constexpr float BUILDS_ON_WEIGHT = 1.5f;

    float RoleWeight(Player* player, Ability const& ability)
    {
        static constexpr std::array<uint8, MAX_ROLES> PRIMARY = { 0, TAG_MELEE, TAG_RANGED, TAG_HEALER, TAG_TANK };
        Role role = GetRole(player);
        float weight = 1.0f;
        if (role != ROLE_NONE)
            weight = !ability.Roles ? ANY_ROLE_WEIGHT
                : (ability.Roles & PRIMARY[role]) ? PRIMARY_ROLE_WEIGHT : OTHER_ROLE_WEIGHT;
        if (!ability.Requires.empty())
            weight *= BUILDS_ON_WEIGHT;
        return weight;
    }

    // An ability a role may roll: SuitsRole's, and a tank any damage too (all of it holds threat: Fire Blast as much
    // as Shield Slam), weighed below its own (RoleWeight). A damage dealer never rolls a tank's own (Shear).
    bool AbilitySuitsRole(Player* player, uint8 roles)
    {
        if (GetRole(player) == ROLE_TANK && (roles & TAG_RANGED))
            return true;
        return SuitsRole(player, roles);
    }

    // Rolled only while the Hero holds a bow, gun or crossbow: a ranged fighter's ability whose other half (the dodge
    // of Aspect of the Dragonhawk) would have it rolled by anyone, and rerolled by a tank. Known or slotted as a card,
    // it stays and comes as any other.
    constexpr char const* RANGED_WEAPON_ABILITIES[] = { "Aspect of the Dragonhawk" };

    // A weapon a few kinds only (Backstab, Ambush and Mutilate's dagger): rolled only while the Hero wields one.
    // RANGED_WEAPON_ABILITIES: only with a bow, gun or crossbow equipped.
    bool WeaponReady(Player* player, Ability const& ability)
    {
        std::string name = FirstRankName(ability.Ranks.front().SpellId);
        if (std::any_of(std::begin(RANGED_WEAPON_ABILITIES), std::end(RANGED_WEAPON_ABILITIES),
            [&name](char const* ranged) { return name == ranged; }))
        {
            Item const* weapon = player->GetItemByPos(INVENTORY_SLOT_BAG_0, EQUIPMENT_SLOT_RANGED);
            ItemTemplate const* proto = weapon ? weapon->GetTemplate() : nullptr;
            return proto && proto->Class == ITEM_CLASS_WEAPON && (proto->SubClass == ITEM_SUBCLASS_WEAPON_BOW
                || proto->SubClass == ITEM_SUBCLASS_WEAPON_GUN || proto->SubClass == ITEM_SUBCLASS_WEAPON_CROSSBOW);
        }
        SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(ability.Ranks.front().SpellId);
        if (spellInfo->EquippedItemClass != ITEM_CLASS_WEAPON || spellInfo->EquippedItemSubClassMask <= 0)
            return true;
        if (std::popcount(uint32(spellInfo->EquippedItemSubClassMask)) > 2)
            return true;
        return player->HasItemFitToSpellRequirements(spellInfo);
    }

    // An ability roll (the kit's, a level's, a reroll's), steered so a build takes shape:
    // - those suiting the Hero's role (any when none does), never one blacklisted by a reroll; conjured food and
    //   water only for a Ranged Hero, a Mage's teleports and portals only with another Mage ability (ConjureAllowed),
//   and every utility spell a tenth as likely;
    // - one pet family: once the Hero summons a hunter pet, a demon or a ghoul, the other families' summons stay out;
    // - the kit (before LOCK_LEVEL) gets 2 abilities doing the role's work first (Healer: heals; Tank: a threat
    //   ability, then a melee one; no role: damage);
    // - after 2 rolls in a row gave a cooldown (10 sec or more), the next is one to press on repeat;
    // - weighted toward the damage schools the Hero's abilities already deal (+25% a matching ability, up to 4) and
    //   the resources they already spend (+40%).
    namespace
    {
        // An ability roll's candidates (see GrantRandom), with healOnly: the Healer's heal-only share of rolls.
        struct RollPool
        {
            std::vector<Ability const*> Candidates;
            char const* Reason = "role";
            bool OffRole = false;       // none suited the role: any
            bool HealOnly = false;      // narrowed to heals (a Healer's HEALER_HEALING_PCT)
            uint8 KitNeed = 0;          // narrowed to these role tags (the kit floor)
            bool NoCooldown = false;    // narrowed to abilities with no cooldown (after 2 cooldowns in a row)
        };

        RollPool Pool(Player* player, RollFacts const& facts, bool healOnly)
        {
            RollPool pool;
            std::vector<Ability const*> others;
            for (Ability const& ability : Abilities())
                if (!ability.Capstone && CanLearn(player, ability) && PetAllowed(facts, ability)
                    && ConjureAllowed(player, ability) && WeaponReady(player, ability)
                    && !IsBlacklisted(player, FirstRankName(ability.Ranks.front().SpellId)))
                    (AbilitySuitsRole(player, ability.Roles) ? pool.Candidates : others).push_back(&ability);

            if (pool.Candidates.empty())
            {
                pool.Candidates = std::move(others);
                pool.OffRole = !pool.Candidates.empty();
            }

            auto narrow = [&](auto keep, char const* why)
            {
                std::vector<Ability const*> kept;
                std::copy_if(pool.Candidates.begin(), pool.Candidates.end(), std::back_inserter(kept), keep);
                if (kept.empty())
                    return false;
                pool.Candidates = std::move(kept);
                pool.Reason = why;
                return true;
            };
            if (healOnly)
                pool.HealOnly = narrow([](Ability const* ability) { return (ability->Roles & TAG_HEALER) != 0; },
                    "healer's heal");
            if (player->GetLevel() < LOCK_LEVEL)
                if (uint8 need = KitNeed(player, facts))
                    if (narrow([need](Ability const* ability) { return (ability->Roles & need) != 0; }, "kit floor"))
                        pool.KitNeed = need;
            if (player->GetPlayerSetting(SETTING_SOURCE, SETTING_COOLDOWN_STREAK).value >= 2)
                pool.NoCooldown = narrow([](Ability const* ability)
                    { return !IsCooldown(ability->Ranks.front().SpellId); }, "no cooldown");
            return pool;
        }

        float RollWeight(Player* player, RollFacts const& facts, Ability const& ability)
        {
            return Weight(facts, ability) * RoleWeight(player, ability)
                * (IsUtility(FirstRankName(ability.Ranks.front().SpellId)) ? UTILITY_WEIGHT : 1.0f);
        }

        // A pool's weights (RollWeight), none but utility below WEIGHT_FLOOR of the average.
        std::vector<float> PoolWeights(Player* player, RollFacts const& facts,
            std::vector<Ability const*> const& candidates)
        {
            std::vector<float> weights;
            std::vector<bool> utility;
            float total = 0.0f;
            for (Ability const* ability : candidates)
            {
                weights.push_back(RollWeight(player, facts, *ability));
                utility.push_back(IsUtility(FirstRankName(ability->Ranks.front().SpellId)));
                total += weights.back();
            }
            if (weights.empty())
                return weights;
            float floor = WEIGHT_FLOOR * total / float(weights.size());
            for (std::size_t i = 0; i < weights.size(); ++i)
                if (!utility[i])
                    weights[i] = std::max(weights[i], floor);
            return weights;
        }
    }

    std::vector<TalentOdds> NextTalentOdds(Player* player, TalentOddsSummary& summary)
    {
        TalentPool const pool = BuildTalentPool(player);
        summary = TalentOddsSummary();
        summary.HeroRole = GetRole(player);
        summary.Linked = uint32(pool.Candidates.size());
        summary.ForRole = uint32(pool.Generic.size());

        std::vector<TalentOdds> odds;
        std::unordered_map<TalentEntry const*, std::size_t> index;
        auto add = [&](std::pair<TalentEntry const*, uint8> const& entry, float chance) -> TalentOdds&
        {
            auto [it, added] = index.emplace(entry.first, odds.size());
            if (added)
            {
                TalentOdds talent;
                talent.Entry = entry.first;
                talent.Rank = entry.second;
                talent.Kind = 1;
                talent.Weight = 1.0f;
                SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(entry.first->RankID[0]);
                talent.Speed = spellInfo && SpeedTalent(spellInfo);
                odds.push_back(talent);
            }
            odds[it->second].Chance += chance;
            return odds[it->second];
        };
        for (std::size_t i = 0; i < pool.Candidates.size(); ++i)
        {
            TalentOdds& talent = add(pool.Candidates[i], 0.0f);
            talent.Kind = pool.Kinds[i];
            talent.Weight = float(pool.Weights[i]);
        }
        for (auto const& entry : pool.Generic)
            add(entry, 0.0f);

        // GrantTalent's branches in turn: a Healer's healing ones, a bear tank's, then linked or for the role.
        float rest = 1.0f;
        if (summary.HeroRole == ROLE_HEALER)
        {
            std::vector<std::pair<TalentEntry const*, uint8>> heals;
            std::vector<uint32> healWeights;
            HealingTalents(pool, heals, healWeights);
            if (!heals.empty())
            {
                summary.Heals = uint32(heals.size());
                summary.HealPct = HEALER_HEALING_PCT;
                float share = HEALER_HEALING_PCT / 100.0f, total = 0.0f;
                for (uint32 weight : healWeights)
                    total += float(weight);
                for (std::size_t i = 0; i < heals.size(); ++i)
                    add(heals[i], share * rest * float(healWeights[i]) / total).Healing = true;
                rest *= 1.0f - share;
            }
        }
        std::vector<std::pair<TalentEntry const*, uint8>> bear = BearTalents(pool);
        if (!bear.empty())
        {
            summary.BearPct = BEAR_TALENT_PCT;
            float share = BEAR_TALENT_PCT / 100.0f;
            for (auto const& entry : bear)
                add(entry, share * rest / float(bear.size())).Bear = true;
            rest *= 1.0f - share;
        }
        float linked = pool.Candidates.empty() ? 0.0f : pool.Generic.empty() ? 1.0f : LINKED_PCT / 100.0f;
        summary.LinkedPct = uint8(linked * 100.0f + 0.5f);
        if (linked > 0.0f)
        {
            float total = 0.0f;
            for (uint32 weight : pool.Weights)
                total += float(weight);
            for (std::size_t i = 0; i < pool.Candidates.size(); ++i)
                add(pool.Candidates[i], rest * linked * float(pool.Weights[i]) / total);
        }
        if (linked < 1.0f && !pool.Generic.empty())
            for (auto const& entry : pool.Generic)
                add(entry, rest * (1.0f - linked) / float(pool.Generic.size()));

        odds.erase(std::remove_if(odds.begin(), odds.end(), [](TalentOdds const& talent)
            { return talent.Chance <= 0.0f; }), odds.end());
        std::sort(odds.begin(), odds.end(), [](TalentOdds const& a, TalentOdds const& b)
        {
            if (a.Chance != b.Chance)
                return a.Chance > b.Chance;
            return a.Entry->RankID[0] < b.Entry->RankID[0];
        });
        return odds;
    }

    std::vector<AbilityOdds> NextAbilityOdds(Player* player, OddsSummary& summary)
    {
        RollFacts facts = Facts(player);
        summary = OddsSummary();
        summary.HeroRole = GetRole(player);
        // A Healer's rolls go two ways (heals only, or anything); every other Hero's one.
        std::vector<std::pair<RollPool, float>> branches;
        if (summary.HeroRole == ROLE_HEALER)
        {
            branches.emplace_back(Pool(player, facts, true), HEALER_HEALING_PCT / 100.0f);
            branches.emplace_back(Pool(player, facts, false), 1.0f - HEALER_HEALING_PCT / 100.0f);
        }
        else
            branches.emplace_back(Pool(player, facts, false), 1.0f);

        std::vector<AbilityOdds> odds;
        std::unordered_map<Ability const*, std::size_t> index;
        for (auto const& [pool, share] : branches)
        {
            summary.OffRole |= pool.OffRole;
            if (pool.HealOnly)
                summary.HealOnlyPct = HEALER_HEALING_PCT;
            summary.KitNeed |= pool.KitNeed;
            summary.NoCooldown |= pool.NoCooldown;
            std::vector<float> const weights = PoolWeights(player, facts, pool.Candidates);
            float total = 0.0f;
            for (float weight : weights)
                total += weight;
            if (total <= 0.0f)
                continue;
            for (std::size_t i = 0; i < pool.Candidates.size(); ++i)
            {
                Ability const* ability = pool.Candidates[i];
                auto [it, added] = index.emplace(ability, odds.size());
                if (added)
                {
                    AbilityOdds entry;
                    entry.Entry = ability;
                    entry.Weight = weights[i];
                    SpellInfo const* spellInfo = sSpellMgr->AssertSpellInfo(ability->Ranks.front().SpellId);
                    uint32 schools = DamageSchools(spellInfo);
                    for (uint8 school = 0; school < MAX_SPELL_SCHOOL; ++school)
                        if (schools & (1 << school))
                            entry.SchoolMatches = std::max(entry.SchoolMatches, facts.SchoolCounts[school]);
                    entry.SchoolMatches = std::min<uint8>(entry.SchoolMatches, 3);
                    uint32 powers = PowersOf(spellInfo);
                    entry.ResourceMatch = powers && (powers & facts.Powers);
                    entry.RoleFactor = RoleWeight(player, *ability)
                        / (ability->Requires.empty() ? 1.0f : BUILDS_ON_WEIGHT);
                    entry.BuildsOn = !ability->Requires.empty();
                    entry.Utility = IsUtility(FirstRankName(ability->Ranks.front().SpellId));
                    entry.Cooldown = IsCooldown(ability->Ranks.front().SpellId);
                    odds.push_back(entry);
                }
                odds[it->second].Chance += share * weights[i] / total;
            }
            summary.Candidates = std::max<uint32>(summary.Candidates, pool.Candidates.size());
        }
        std::sort(odds.begin(), odds.end(), [](AbilityOdds const& a, AbilityOdds const& b)
        {
            if (a.Chance != b.Chance)
                return a.Chance > b.Chance;
            return a.Entry->Ranks.front().SpellId < b.Entry->Ranks.front().SpellId;
        });
        return odds;
    }

    Ability const* GrantRandom(Player* player, char const* what)
    {
        RollFacts facts = Facts(player);
        // A Healer: most rolls a heal.
        RollPool pool = Pool(player, facts, GetRole(player) == ROLE_HEALER && urand(1, 100) <= HEALER_HEALING_PCT);
        std::vector<Ability const*> const& candidates = pool.Candidates;
        char const* reason = pool.Reason;
        if (candidates.empty())
            return nullptr;

        std::vector<float> const weights = PoolWeights(player, facts, candidates);
        float total = 0.0f;
        for (float weight : weights)
            total += weight;
        float roll = frand(0.0f, total);
        std::size_t chosen = 0;
        for (; chosen + 1 < candidates.size() && roll >= weights[chosen]; ++chosen)
            roll -= weights[chosen];

        Ability const* ability = candidates[chosen];
        bool cooldown = IsCooldown(ability->Ranks.front().SpellId);
        uint32 streak = player->GetPlayerSetting(SETTING_SOURCE, SETTING_COOLDOWN_STREAK).value;
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_COOLDOWN_STREAK, cooldown ? streak + 1 : 0);
        LOG_DEBUG("module", "Wildcard: {} rolled ability {} ({}; weight {:.2f} of {:.2f}, {} candidates)",
            player->GetName(), FirstRankName(ability->Ranks.front().SpellId), reason, weights[chosen], total,
            candidates.size());
        Learn(player, *ability, what);
        return ability;
    }

    void Unlearn(Player* player, Ability const& ability)
    {
        // The spells going, and what they cast (Raise Dead's ghoul comes from the spell it triggers).
        std::unordered_set<uint32> gone;
        auto remove = [&](Ability const& unlearned)
        {
            for (Rank const& rank : unlearned.Ranks)
            {
                gone.insert(rank.SpellId);
                if (SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(rank.SpellId))
                    for (SpellEffectInfo const& effect : spellInfo->GetEffects())
                        if (effect.TriggerSpell)
                            gone.insert(effect.TriggerSpell);
                if (player->HasSpell(rank.SpellId))
                    player->removeSpell(rank.SpellId, SPEC_MASK_ALL, false);
            }
        };
        remove(ability);
        for (uint32 companionId : ability.Companions)
            if (Ability const* companion = FindAbility(companionId))
                remove(*companion);
        if (!player->HasSpell(SPELL_TAME_BEAST))
            for (uint32 spellId : TAMER_SPELLS)
                if (player->HasSpell(spellId))
                    player->removeSpell(spellId, SPEC_MASK_ALL, false);

        // The pet it summoned goes too: a demon or ghoul from these spells, or a tamed beast once Call Pet is gone
        // (Tame Beast's companion). It stays in the stable.
        if (Pet* pet = keepSummons ? nullptr : player->GetPet())
            if (gone.count(pet->GetUInt32Value(UNIT_CREATED_BY_SPELL))
                || (pet->getPetType() == HUNTER_PET && !player->HasSpell(SPELL_CALL_PET)))
                player->RemovePet(pet, PET_SAVE_NOT_IN_SLOT);
    }

    uint32 KitAbilities(Player* player)
    {
        uint32 known = 0;
        for (Ability const& ability : Abilities())
            if (ability.Offered && KnownRank(player, ability) >= 0)
                ++known;
        return known;
    }

    uint32 ClearAbilities(Player* player)
    {
        uint32 cleared = 0;
        for (Ability const& ability : Abilities())
        {
            if (!(ability.Offered || ability.Companion) || KnownRank(player, ability) < 0)
                continue;

            Unlearn(player, ability);
            if (ability.Offered)
                ++cleared;
        }

        return cleared;
    }

    void Reset(Player* player)
    {
        ClearAbilities(player);
        player->resetTalents(true);
        for (uint32 setting : { SETTING_ABILITIES_GRANTED, SETTING_PICKS_LEFT, SETTING_CAPSTONE_GRANTED })
            player->UpdatePlayerSetting(SETTING_SOURCE, setting, 0);
    }

    uint32 GetPicks(Player* player)
    {
        return player->GetPlayerSetting(SETTING_SOURCE, SETTING_PICKS_LEFT).value;
    }

    void SetPicks(Player* player, uint32 picks)
    {
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_PICKS_LEFT, picks);
    }

    void SetQuiet(bool on)
    {
        quiet = on;
    }

    namespace
    {
        // Every spell of the abilities the Hero knows, and what they trigger (Raise Dead's ghoul, a totem's spell).
        std::unordered_set<uint32> KnownCasts(Player* player)
        {
            std::unordered_set<uint32> known;
            for (Ability const& ability : Abilities())
            {
                if (KnownRank(player, ability) < 0)
                    continue;
                for (Rank const& rank : ability.Ranks)
                {
                    known.insert(rank.SpellId);
                    if (SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(rank.SpellId))
                        for (SpellEffectInfo const& effect : spellInfo->GetEffects())
                            if (effect.TriggerSpell)
                                known.insert(effect.TriggerSpell);
                }
            }
            return known;
        }
    }

    std::vector<KeptAura> BeginSpecChange(Player* player)
    {
        keepSummons = true;
        std::unordered_set<uint32> known = KnownCasts(player);
        std::vector<KeptAura> kept;
        for (auto const& [spellId, application] : player->GetAppliedAuras())
        {
            Aura const* aura = application->GetBase();
            if (aura->GetCasterGUID() != player->GetGUID() || aura->IsPassive() || !application->IsPositive()
                || !(known.count(spellId) || player->HasSpell(spellId)))
                continue;
            kept.push_back({ spellId, aura->GetDuration(), aura->GetMaxDuration(), aura->GetCharges(),
                aura->GetStackAmount() });
        }
        return kept;
    }

    void EndSpecChange(Player* player, std::vector<KeptAura> const& auras)
    {
        keepSummons = false;
        std::unordered_set<uint32> known = KnownCasts(player);
        auto stillKnown = [&](uint32 spellId)
        {
            return spellId && (known.count(spellId) || player->HasSpell(spellId));
        };

        for (KeptAura const& kept : auras)
        {
            if (!stillKnown(kept.SpellId) || player->HasAura(kept.SpellId))
                continue;
            if (Aura* aura = player->AddAura(kept.SpellId, player))
            {
                aura->SetMaxDuration(kept.MaxDuration);
                aura->SetDuration(kept.Duration);
                if (kept.Charges)
                    aura->SetCharges(kept.Charges);
                if (kept.Stacks > 1)
                    aura->SetStackAmount(kept.Stacks);
            }
        }

        // The pet: a tamed beast while Call Pet is known, another while the spell that summoned it is.
        if (Pet* pet = player->GetPet())
        {
            bool keep = pet->getPetType() == HUNTER_PET ? player->HasSpell(SPELL_CALL_PET)
                : stillKnown(pet->GetUInt32Value(UNIT_CREATED_BY_SPELL));
            if (!keep)
                player->RemovePet(pet, PET_SAVE_NOT_IN_SLOT);
        }

        // Totems while the spell that put them down is known.
        for (uint8 slot = SUMMON_SLOT_TOTEM_FIRE; slot < MAX_TOTEM_SLOT; ++slot)
            if (ObjectGuid guid = player->m_SummonSlot[slot])
                if (Creature* totem = player->GetMap()->GetCreature(guid))
                    if (totem->IsTotem() && !stillKnown(totem->GetUInt32Value(UNIT_CREATED_BY_SPELL)))
                        totem->ToTotem()->UnSummon();
    }

    void CatchUpNow(Player* player)
    {
        CatchUp(player, true, false);
    }

    uint32 HuntSpent(Player* player, bool talent, uint32 targetSpell)
    {
        uint32 key = targetSpell | (talent ? HUNT_TALENT_BIT : 0);
        if (player->GetPlayerSetting(SETTING_SOURCE, SETTING_HUNT_TARGET).value != key)
            return 0;
        return player->GetPlayerSetting(SETTING_SOURCE, SETTING_HUNT_SPENT).value;
    }

    void SetHuntSpent(Player* player, bool talent, uint32 targetSpell, uint32 spent)
    {
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_HUNT_TARGET, spent ? targetSpell | (talent ? HUNT_TALENT_BIT
            : 0) : 0);
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_HUNT_SPENT, spent);
    }

    void HuntState(Player* player, bool& talent, uint32& targetSpell, uint32& spent)
    {
        uint32 key = player->GetPlayerSetting(SETTING_SOURCE, SETTING_HUNT_TARGET).value;
        talent = (key & HUNT_TALENT_BIT) != 0;
        targetSpell = key & ~HUNT_TALENT_BIT;
        spent = targetSpell ? player->GetPlayerSetting(SETTING_SOURCE, SETTING_HUNT_SPENT).value : 0;
    }

    float HuntOutsideChance(std::size_t possible)
    {
        return HUNT_OUTSIDE_SHARE / float(std::max<std::size_t>(possible, 1));
    }

    float HuntForce(uint32 spent)
    {
        float share = std::min(1.0f, float(spent) / float(HUNT_GUARANTEE));
        return share * share;
    }

    void LearnQuiet(Player* player, Ability const& ability)
    {
        if (BestRank(player, ability) < 0 || KnownRank(player, ability) >= 0)
            return;
        bool was = quiet;
        quiet = true;
        Learn(player, ability, "");
        quiet = was;
    }

    bool GrantTalentExcept(Player* player, uint32 talentId, bool reveal)
    {
        excludedTalent = talentId;
        bool granted = GrantTalent(player, reveal, player->GetLevel());
        excludedTalent = 0;
        return granted;
    }

    Ability const* GrantSlotted(Player* player)
    {
        return GrantSlottedAbility(player, player->GetLevel());
    }

    bool GrantSlottedTalent(Player* player, bool reveal)
    {
        return ::GrantSlottedTalent(player, reveal, player->GetLevel());
    }

    Ability const* GrantNewCapstone(Player* player)
    {
        return GrantCapstone(player);
    }

    bool KnowsCapstone(Player* player)
    {
        for (Ability const& ability : Abilities())
            if (ability.Capstone && KnownRank(player, ability) >= 0)
                return true;
        return false;
    }

    void Relearn(Player* player, Ability const& ability)
    {
        if (KnownRank(player, ability) < 0)
            Learn(player, ability, "kept");
    }

    // The reroll blacklist: a spell's name (any rank, any class's talent of that name) kept out of every roll for the
    // next BLACKLIST_REROLLS rerolls.
    std::string Blacklist(Player* player, uint32 spellId)
    {
        std::string name = FirstRankName(spellId);
        if (name.empty())
            return name;
        uint32 until = player->GetPlayerSetting(SETTING_SOURCE, SETTING_REROLLS).value + 1 + BLACKLIST_REROLLS;
        blacklists[player->GetGUID().GetCounter()][name] = until;
        CharacterDatabase.Execute("REPLACE INTO `titan_reroll_blacklist` (`guid`, `name`, `until_reroll`) VALUES "
            "({}, '{}', {})", player->GetGUID().GetCounter(), EscapeName(name), until);
        return name;
    }

    void Unblacklist(Player* player, std::string const& name)
    {
        if (name.empty())
            return;
        blacklists[player->GetGUID().GetCounter()].erase(name);
        CharacterDatabase.Execute("DELETE FROM `titan_reroll_blacklist` WHERE `guid` = {} AND `name` = '{}'",
            player->GetGUID().GetCounter(), EscapeName(name));
    }

    void CountReroll(Player* player)
    {
        uint32 count = player->GetPlayerSetting(SETTING_SOURCE, SETTING_REROLLS).value + 1;
        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_REROLLS, count);
        auto& names = blacklists[player->GetGUID().GetCounter()];
        for (auto itr = names.begin(); itr != names.end();)
            itr = itr->second <= count ? names.erase(itr) : std::next(itr);
        CharacterDatabase.Execute("DELETE FROM `titan_reroll_blacklist` WHERE `guid` = {} AND `until_reroll` <= {}",
            player->GetGUID().GetCounter(), count);
    }

    uint8 TalentRank(Player const* player, TalentEntry const* talentInfo)
    {
        uint8 rank = 0;
        for (uint8 i = 0; i < MAX_TALENT_RANK; ++i)
            if (talentInfo->RankID[i] && player->HasTalent(talentInfo->RankID[i], player->GetActiveSpec()))
                rank = i + 1;
        return rank;
    }

    uint8 RemoveTalent(Player* player, TalentEntry const* talentInfo)
    {
        // As Player::resetTalents does it, for this talent's ranks only.
        uint8 removed = TalentRank(player, talentInfo);
        for (uint8 i = 0; i < MAX_TALENT_RANK; ++i)
        {
            uint32 spellId = talentInfo->RankID[i];
            if (!spellId || !player->HasTalent(spellId, player->GetActiveSpec()))
                continue;
            SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(spellId);
            if (!spellInfo)
                continue;
            player->_removeTalentAurasAndSpells(spellId);
            if (talentInfo->addToSpellBook && !spellInfo->HasAttribute(SPELL_ATTR0_PASSIVE)
                && !spellInfo->HasEffect(SPELL_EFFECT_LEARN_SPELL))
                player->removeSpell(spellId, player->GetActiveSpecMask(), false);
            else
                player->SendLearnPacket(spellId, false);
            for (SpellEffectInfo const& effect : spellInfo->GetEffects())
                if (effect.IsEffect(SPELL_EFFECT_LEARN_SPELL)
                    && sSpellMgr->IsAdditionalTalentSpell(effect.TriggerSpell))
                    player->removeSpell(effect.TriggerSpell, player->GetActiveSpecMask(), false);
            player->_removeTalent(spellId, player->GetActiveSpecMask());
        }
        SyncTalentCount(player);
        return removed;
    }

    bool IsKitLocked(Player const* player)
    {
        return player->GetLevel() >= LOCK_LEVEL;
    }

    bool SuitsRole(Player* player, uint8 roles)
    {
        static constexpr std::array<uint8, MAX_ROLES> ACCEPTS = {
            0xFF,                       // none: everything
            TAG_MELEE,                  // Melee: melee
            TAG_RANGED,                 // Ranged: magic damage, and bows and guns (the Hunter's)
            TAG_HEALER | TAG_RANGED,    // Healer: heals, and magic damage to level with
            TAG_TANK | TAG_MELEE,       // Tank: tanking and melee
        };
        return !roles || (roles & ACCEPTS[GetRole(player)]);
    }

    std::pair<std::vector<std::string>, std::vector<std::string>> RolePool(Role role)
    {
        static constexpr std::array<uint8, MAX_ROLES> PRIMARY = { 0, TAG_MELEE, TAG_RANGED, TAG_HEALER, TAG_TANK };
        static constexpr std::array<uint8, MAX_ROLES> ACCEPTS = { 0xFF, TAG_MELEE, TAG_RANGED, TAG_HEALER | TAG_RANGED,
            TAG_TANK | TAG_MELEE | TAG_RANGED };
        std::set<std::string> own, other;
        for (Ability const& ability : Abilities())
        {
            if (!ability.Offered || ability.Capstone || !ability.Roles)
                continue;
            std::string name = FirstRankName(ability.Ranks.front().SpellId);
            if (ability.Roles & PRIMARY[role])
                own.insert(name);
            else if (ability.Roles & ACCEPTS[role])
                other.insert(name);
        }
        return { { own.begin(), own.end() }, { other.begin(), other.end() } };
    }

    Role GetRole(Player* player)
    {
        uint32 role = player->GetPlayerSetting(SETTING_SOURCE, SETTING_ROLE).value;
        return role < MAX_ROLES ? Role(role) : ROLE_NONE;
    }

    bool SetRole(Player* player, Role role)
    {
        if (role >= MAX_ROLES || player->IsInCombat())
            return false;

        player->UpdatePlayerSetting(SETTING_SOURCE, SETTING_ROLE, role);
        ApplyRole(player, true);
        return true;
    }

    void ApplyRole(Player* player, bool fresh)
    {
        Role role = GetRole(player);
        for (uint8 i = ROLE_MELEE; i < MAX_ROLES; ++i)
        {
            if (i != role || fresh)
                player->RemoveAurasDueToSpell(ROLE_SPELLS[i]);
            if (i == role && !player->HasAura(ROLE_SPELLS[i]))
                player->AddAura(ROLE_SPELLS[i], player);
        }
    }
}

namespace
{
    // Pick Lock for everyone. Lockpicking is a Rogue skill: the core drops it at every login for any
    // other class (it is invalid for the race/class), so it is set again each time, at its maximum.
    void EnsurePickLock(Player* player)
    {
        if (!player->HasSpell(SPELL_PICK_LOCK))
            player->learnSpell(SPELL_PICK_LOCK);

        uint16 maxValue = uint16(player->GetLevel()) * 5;
        if (player->GetPureSkillValue(SKILL_LOCKPICKING) != maxValue
            || player->GetPureMaxSkillValue(SKILL_LOCKPICKING) != maxValue)
            player->SetSkill(SKILL_LOCKPICKING, 0, maxValue, maxValue);
    }
}

class titan_wildcard : public PlayerScript
{
public:
    titan_wildcard() : PlayerScript("titan_wildcard", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LEVEL_CHANGED,
        PLAYERHOOK_ON_PLAYER_RESURRECT,
        PLAYERHOOK_ON_CALCULATE_TALENTS_POINTS,
        PLAYERHOOK_CAN_LEARN_TALENT,
        PLAYERHOOK_ON_LOGOUT,
        PLAYERHOOK_ON_DELETE
    }) { }

    void OnPlayerLogout(Player* player) override
    {
        blacklists.erase(player->GetGUID().GetCounter());
    }

    void OnPlayerDelete(ObjectGuid guid, uint32 /*accountId*/) override
    {
        blacklists.erase(guid.GetCounter());
        CharacterDatabase.Execute("DELETE FROM `titan_reroll_blacklist` WHERE `guid` = {}", guid.GetCounter());
    }

    void OnPlayerLogin(Player* player) override
    {
        EnsurePickLock(player);
        if (!IsHero(player))
            return;

        // The reroll blacklist, for the rolls to come (the login's own catch-up rolls run before it is in: they
        // only give what the level is owed).
        ObjectGuid::LowType low = player->GetGUID().GetCounter();
        blacklists.erase(low);
        player->GetSession()->GetQueryProcessor().AddCallback(CharacterDatabase.AsyncQuery(Acore::StringFormat(
            "SELECT `name`, `until_reroll` FROM `titan_reroll_blacklist` WHERE `guid` = {}", low))
            .WithCallback([low](QueryResult result)
        {
            if (result)
                do
                    blacklists[low][(*result)[0].Get<std::string>()] = (*result)[1].Get<uint32>();
                while (result->NextRow());
        }));

        // Without saved settings the ability count resets every login and would be granted again.
        bool settingsSaved = sWorld->getBoolConfig(CONFIG_PLAYER_SETTINGS_ENABLED);
        static bool warned = false;
        if (!warned)
        {
            warned = true;
            if (!settingsSaved)
                LOG_ERROR("module", "mod-titan: Wildcard needs EnablePlayerSettings = 1 in worldserver.conf; "
                    "abilities are only granted on level up until then");
            if (sWorld->getBoolConfig(CONFIG_VALIDATE_SKILL_LEARNED_BY_SPELLS))
                LOG_ERROR("module", "mod-titan: Wildcard needs ValidateSkillLearnedBySpells = 0 in worldserver.conf; "
                    "other classes' spells are deleted at login until then");
        }

        DropSkillLineSpells(player);
        DropStaleRanks(player);
        CatchUp(player, settingsSaved, false);
        ApplyRole(player, true);
    }

    void OnPlayerResurrect(Player* player, float /*restorePercent*/, bool& /*applySickness*/) override
    {
        if (IsHero(player))
            ApplyRole(player);
    }

    void OnPlayerLevelChanged(Player* player, uint8 /*oldLevel*/) override
    {
        EnsurePickLock(player);
        if (IsHero(player))
            CatchUp(player, true, true);
    }

    // A Hero's talents all come from Wildcard: as many points as are spent, none left to spend,
    // and the "more talents than allowed" reset never triggers.
    void OnPlayerCalculateTalentsPoints(Player const* player, uint32& talentPointsForLevel) override
    {
        if (IsHero(player))
            talentPointsForLevel = SpentTalentPoints(player);
    }

    bool OnPlayerCanLearnTalent(Player* player, TalentEntry const* /*talent*/, uint32 /*rank*/) override
    {
        return !IsHero(player);
    }
};

// "All means all": a talent whose words reach every spell of a kind ("all your healing spells", "your spells", "your
// Frost spells": global_talents.h, tools/wildcard/global_talents.py) has its spell modifiers apply to every class's
// spells of that kind, not only its own class's (SpellInfo::IsAffectedBySpellMod: false here means affected). A Hero
// has every class's spells; the talent's own class's keep its own masks too.
class titan_global_talents : public GlobalScript
{
public:
    titan_global_talents() : GlobalScript("titan_global_talents", { GLOBALHOOK_ON_IS_AFFECTED_BY_SPELL_MOD_CHECK }) { }

    bool OnIsAffectedBySpellModCheck(SpellInfo const* affectSpell, SpellInfo const* checkSpell,
        SpellModifier const* /*mod*/) override
    {
        return GlobalReach(affectSpell->Id, checkSpell) != 1;
    }
};

void AddSC_wildcard()
{
    new titan_global_talents();
    new titan_wildcard();
}
