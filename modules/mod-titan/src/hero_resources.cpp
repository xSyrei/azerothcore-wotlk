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
#include "cooldown_groups.h"
#include "hero_tuning.h"
#include "DBCStores.h"
#include "Chat.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "Spell.h"
#include "SpellAuraEffects.h"
#include "SpellScript.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "TemporarySummon.h"
#include "Unit.h"
#include "World.h"
#include "WorldPacket.h"
#include <algorithm>
#include <array>
#include <map>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <vector>

// Classless Hero: every class resource at once.
//
// The Hero is the hidden base class (Paladin, see data/sql/db-world/hero_class.sql). Its display
// bar stays mana; this script makes the core also run rage (gain from combat, decay out of
// combat), energy (regen) and runes for Heroes, and
// treats a Hero as every class for ability mechanics (runes, combo points, reactive abilities like
// Overpower and Revenge, form power swaps), and as a Hunter and a Warlock for pets (taming, resummoning,
// stables, demons). Class contexts that are not about abilities (starting zone, quests, trainers, stats,
// equipment) keep the Hero's real class.
class hero_resources : public PlayerScript
{
public:
    hero_resources() : PlayerScript("hero_resources", {
        PLAYERHOOK_ON_PLAYER_IS_CLASS,
        PLAYERHOOK_ON_PLAYER_HAS_ACTIVE_POWER_TYPE,
        PLAYERHOOK_ON_BEFORE_GUARDIAN_INIT_STATS_FOR_LEVEL
    }) { }

    static constexpr uint8 HERO_CLASS = CLASS_PALADIN;

    static bool IsHero(Player const* player)
    {
        return player->getClass() == HERO_CLASS;
    }

    Optional<bool> OnPlayerIsClass(Player const* player, Classes playerClass, ClassContext context) override
    {
        if (!IsHero(player))
            return {};

        if (context == CLASS_CONTEXT_ABILITY || context == CLASS_CONTEXT_ABILITY_REACTIVE)
            return true;

        // Relics: Heroes can equip librams, idols, totems and sigils (see hero_equipment.cpp).
        if (context == CLASS_CONTEXT_EQUIP_RELIC)
            return true;

        // Hunter pets: Heroes can tame (Wildcard's Tame Beast) and keep, revive and stable their pets.
        if (context == CLASS_CONTEXT_PET && playerClass == CLASS_HUNTER)
            return true;

        // Warlock demons: a Hero's summoned demon is their permanent pet (Pet::IsPermanentPetFor), so it takes the
        // owner's pet auras (Master Demonologist, Demonic Knowledge) and shows its spellbook and pet tab.
        if (context == CLASS_CONTEXT_PET && playerClass == CLASS_WARLOCK)
            return true;

        return {};
    }

    // Guardian::InitStatsForLevel asks for the Warlock before the Hunter and would now init every Hero pet, tamed
    // beasts too, as a demon: keep it on the Hunter pet stats a Hero's pets always had.
    void OnPlayerBeforeGuardianInitStatsForLevel(Player* player, Guardian* guardian, CreatureTemplate const* /*cinfo*/,
        PetType& petType) override
    {
        if (IsHero(player) && guardian->IsPet())
            petType = HUNTER_PET;
    }

    bool OnPlayerHasActivePowerType(Player const* player, Powers power) override
    {
        if (!IsHero(player))
            return false;

        switch (power)
        {
            case POWER_MANA:
            case POWER_RAGE:
            case POWER_ENERGY:
            case POWER_RUNE:
                return true;
            default:
                return false;
        }
    }
};

// Emberforged Hero (90600, client-patch/patch_player.py): every stat counts for a Hero. The buff and its two hidden
// halves (90601, 90602) go on every Hero at login, and back after anything took them off (a resurrection).
class hero_emberforged : public PlayerScript
{
public:
    hero_emberforged() : PlayerScript("hero_emberforged", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_PLAYER_RESURRECT
    }) { }

    static constexpr std::array<uint32, 3> SPELLS = { 90600, 90601, 90602 };

    // fresh (at login): put on again even if there, so a buff saved before its spell gained an effect (the
    // pushback cut) has it: a loaded aura keeps the effects it was saved with.
    static void Forge(Player* player, bool fresh = false)
    {
        if (player->getClass() != hero_resources::HERO_CLASS)
            return;
        for (uint32 spellId : SPELLS)
        {
            if (fresh)
                player->RemoveAurasDueToSpell(spellId);
            if (!player->HasAura(spellId))
                player->AddAura(spellId, player);
        }
    }

    void OnPlayerLogin(Player* player) override
    {
        Forge(player, true);
    }

    void OnPlayerResurrect(Player* player, float /*restorePercent*/, bool& /*applySickness*/) override
    {
        Forge(player);
    }
};

// Runes for Heroes. The server recharges them (Player::RegenerateAll treats a Hero as a Death Knight), but the
// client only counts a spent rune's cooldown down for a real Death Knight: for a Hero it stays spent on the rune bar
// and the client refuses rune spells. So while a Hero has a rune cooling down, the server sends the runes' state
// every half second (SMSG_RESYNC_RUNES: each rune's type and how much of its cooldown has passed, 0-255), and the
// moment one is spent or ready, at once. A ready rune's state goes out before its SMSG_ADD_RUNE_POWER: the client
// casts from the resynced cooldown, so a rune that only got SMSG_ADD_RUNE_POWER looked ready on the rune bar but
// stayed spent for casting, the last resync having found it still cooling down (until a relog reset the runes).
class hero_runes : public PlayerScript
{
public:
    hero_runes() : PlayerScript("hero_runes", {
        PLAYERHOOK_ON_UPDATE,
        PLAYERHOOK_ON_LOGOUT
    }) { }

    static constexpr uint32 RESYNC_INTERVAL = 500;
    // While no rune cools, the state goes again this often: the client knows a Hero's runes only from these (none
    // came before the first rune was spent, so the rune bar stood empty after a login or a reload).
    static constexpr uint32 IDLE_RESYNC_INTERVAL = 10000;

    struct State
    {
        uint32 Timer = 0;
        uint32 IdleTimer = IDLE_RESYNC_INTERVAL;     // the first update sends them
        uint8 Cooling = 0;      // runes cooling down at the last update, a bit each
        int16 ComboPoints = -1; // the combo points last sent (-1: none sent yet)
        std::string Runes;      // the rune state last sent to the addon (empty: none sent yet)
    };

    // Combo points, likewise: the client keeps them only for a Rogue or Druid, so a Hero's never showed. The
    // Emberforge_Resources addon (Combo.lua) gets them (prefix EFCP, the count) and shows them on the combo frame.
    static void SendComboPoints(Player* player, State& state)
    {
        uint8 points = player->GetComboPoints();
        if (state.ComboPoints == points)
            return;
        state.ComboPoints = points;
        WorldPacket data;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player,
            "EFCP\t" + std::to_string(points));
        player->SendDirectMessage(&data);
    }

    // The runes for the Emberforge_Resources addon (Runes.lua: rune spells dim on the action bars while their runes
    // are not ready): prefix EFRN, then each rune's type (0 Blood, 1 Unholy, 2 Frost, 3 Death) and r (ready) or -.
    // The client's own GetRuneCooldown cannot tell: SMSG_RESYNC_RUNES gives every rune, ready ones too, a start
    // time, and the client calls a rune ready only without one (it clears that only for a real Death Knight's).
    // Sent when it changes and with every resync (an addon reloaded since hears it within 10 sec).
    static void SendRunes(Player* player, State& state, bool force)
    {
        std::string runes;
        for (uint8 i = 0; i < MAX_RUNES; ++i)
        {
            runes += char('0' + player->GetCurrentRune(i));
            runes += player->GetRuneCooldown(i) ? '-' : 'r';
        }
        if (!force && runes == state.Runes)
            return;
        state.Runes = runes;
        WorldPacket data;
        ChatHandler::BuildChatPacket(data, CHAT_MSG_WHISPER, LANG_ADDON, player, player, "EFRN\t" + runes);
        player->SendDirectMessage(&data);
    }

    void OnPlayerUpdate(Player* player, uint32 diff) override
    {
        if (!hero_resources::IsHero(player) || !player->IsInWorld())
            return;

        State& state = _states[player->GetGUID().GetCounter()];
        SendComboPoints(player, state);
        uint8 cooling = 0;
        for (uint8 i = 0; i < MAX_RUNES; ++i)
            if (player->GetRuneCooldown(i))
                cooling |= 1 << i;

        uint8 ready = state.Cooling & ~cooling;
        bool changed = cooling != state.Cooling;
        state.Cooling = cooling;

        state.Timer += diff;
        bool resynced = false;
        if (changed || (cooling && state.Timer >= RESYNC_INTERVAL))
        {
            state.Timer = 0;
            Resync(player);
            resynced = true;
        }
        if (!cooling)
        {
            state.Timer = 0;
            state.IdleTimer += diff;
            if (state.IdleTimer >= IDLE_RESYNC_INTERVAL)
            {
                state.IdleTimer = 0;
                Resync(player);
                resynced = true;
            }
        }
        SendRunes(player, state, resynced && !changed);

        for (uint8 i = 0; i < MAX_RUNES; ++i)
            if (ready & (1 << i))
                player->AddRunePower(i);
    }

    // Every rune's type and how much of its cooldown has passed (255: ready).
    static void Resync(Player* player)
    {
        WorldPacket data(SMSG_RESYNC_RUNES, 4 + MAX_RUNES * 2);
        data << uint32(MAX_RUNES);
        for (uint8 i = 0; i < MAX_RUNES; ++i)
        {
            uint32 cooldown = player->GetRuneCooldown(i);
            uint32 base = std::max<uint32>(1, player->GetRuneBaseCooldown(i, true));
            data << uint8(player->GetCurrentRune(i));
            data << uint8(cooldown >= base ? 0 : 255 * (base - cooldown) / base);
        }
        player->SendDirectMessage(&data);
    }

    void OnPlayerLogout(Player* player) override
    {
        _states.erase(player->GetGUID().GetCounter());
    }

private:
    std::unordered_map<ObjectGuid::LowType, State> _states;
};

// Emberforge has no Runic Power: every spell costing it costs Rage (the same tenths), and every effect giving, taking
// or raising it does so to Rage, as the client patch does (client-patch/patch_spells.py, convert_runic_power). Runes
// give Rage instead too (a core change in Spell::TakeRunePower).
// A mana cost's share kept: 35%, rounded half up; a heal's 50% (as patch_spells.py's reduce_mana_costs).
constexpr uint32 MANA_SHARE_PCT = 35, HEAL_MANA_SHARE_PCT = 50;

static uint32 ManaShare(uint32 cost, uint32 pct)
{
    return (cost * pct + 50) / 100;
}

// A heal (its mana cost the larger share): not passive, one of its effects healing or shielding someone besides the
// caster (a heal, a heal over time, an absorb). The client patch tells them apart the same way (patch_spells.py,
// is_heal).
static bool IsHealSpell(SpellInfo const* spellInfo)
{
    if (spellInfo->IsPassive())
        return false;
    for (SpellEffectInfo const& effect : spellInfo->GetEffects())
    {
        if (effect.TargetA.GetTarget() == TARGET_UNIT_CASTER)
            continue;
        if (effect.Effect == SPELL_EFFECT_HEAL || effect.Effect == SPELL_EFFECT_HEAL_MAX_HEALTH
            || effect.Effect == SPELL_EFFECT_HEAL_PCT)
            return true;
        if (effect.Effect == SPELL_EFFECT_APPLY_AURA && (effect.ApplyAuraName == SPELL_AURA_PERIODIC_HEAL
            || effect.ApplyAuraName == SPELL_AURA_SCHOOL_ABSORB))
            return true;
    }
    return false;
}

// Class buffs last 30 min: a spell of a class's skill line, not passive, lasting 2 min to an hour, at most a 30 sec
// cooldown, every effect an aura on the caster or friends (Battle Shout, Horn of Winter, Mage Armor, Power Word:
// Fortitude, the Blessings, Gift of the Wild...). Not Feign Death, Lesser Invisibility nor the QA spell. The client
// patch does the same (patch_spells.py, buff_durations).
constexpr uint32 BUFF_DURATION_INDEX = 30;          // SpellDuration.dbc: 30 min
// Ranged weapon ranges (SpellRange.dbc, flagged ranged: no shot inside melee range) -> the same reach unflagged.
constexpr std::array<std::pair<uint32, uint32>, 3> POINT_BLANK_RANGES = { {
    { 114, 35 },                                    // Hunter Range, 35 yd (Auto Shot, the shots and stings)
    { 74, 4 },                                      // Ranged Weapon, 30 yd (Shoot, Throw)
    { 155, 36 },                                    // Hunter Range (Long), 45 yd
} };
constexpr std::array<uint32, 4> RANGED_WEAPON_SPELLS = { 75, 3018, 2764, 5019 };   // Auto Shot, Shoot, Throw, Shoot
constexpr int32 BUFF_SHORTEST_MS = 2 * MINUTE * IN_MILLISECONDS, BUFF_LONGEST_MS = HOUR * IN_MILLISECONDS;
constexpr uint32 BUFF_MOST_COOLDOWN_MS = 30 * IN_MILLISECONDS;
constexpr std::array<uint32, 3> NOT_BUFFS = { 5384, 7870, 45659 };

// The spells of the classes' skill lines.
static std::unordered_set<uint32> const& ClassSpells()
{
    static std::unordered_set<uint32> const classSpells = []
    {
        std::unordered_set<uint32> spells;
        for (uint32 i = 0; i < sSkillLineAbilityStore.GetNumRows(); ++i)
            if (SkillLineAbilityEntry const* ability = sSkillLineAbilityStore.LookupEntry(i))
                if (SkillLineEntry const* line = sSkillLineStore.LookupEntry(ability->SkillLine);
                    line && line->categoryId == SKILL_CATEGORY_CLASS)
                    spells.insert(ability->Spell);
        return spells;
    }();
    return classSpells;
}

static bool IsClassBuff(SpellInfo const* spellInfo)
{
    if (!ClassSpells().count(spellInfo->Id) || spellInfo->IsPassive() || !spellInfo->DurationEntry
        || std::find(NOT_BUFFS.begin(), NOT_BUFFS.end(), spellInfo->Id) != NOT_BUFFS.end())
        return false;
    int32 duration = spellInfo->DurationEntry->Duration[0];
    if (duration < BUFF_SHORTEST_MS || duration > BUFF_LONGEST_MS
        || std::max(spellInfo->RecoveryTime, spellInfo->CategoryRecoveryTime) > BUFF_MOST_COOLDOWN_MS)
        return false;
    bool any = false;
    for (SpellEffectInfo const& effect : spellInfo->Effects)
    {
        if (!effect.Effect)
            continue;
        switch (effect.Effect)
        {
            case SPELL_EFFECT_APPLY_AURA: case SPELL_EFFECT_APPLY_AREA_AURA_PARTY:
            case SPELL_EFFECT_APPLY_AREA_AURA_RAID: case SPELL_EFFECT_APPLY_AREA_AURA_PET:
            case SPELL_EFFECT_APPLY_AREA_AURA_FRIEND:
                break;
            default:
                return false;
        }
        switch (effect.TargetA.GetTarget())
        {
            // No target: an area aura's own (Horn of Winter's second, cleared by the core's stacking fix,
            // SpellInfoCorrections; the client patch reads the game's and made it 30 min there).
            case Targets(0):
            case TARGET_UNIT_CASTER: case TARGET_UNIT_CASTER_AREA_PARTY: case TARGET_UNIT_TARGET_ALLY:
            case TARGET_UNIT_TARGET_ANY: case TARGET_UNIT_SRC_AREA_ALLY: case TARGET_UNIT_DEST_AREA_ALLY:
            case TARGET_UNIT_SRC_AREA_PARTY: case TARGET_UNIT_LASTTARGET_AREA_PARTY:
            case TARGET_UNIT_TARGET_CHAINHEAL_ALLY:
            case TARGET_UNIT_CASTER_AREA_RAID: case TARGET_UNIT_TARGET_RAID: case TARGET_UNIT_TARGET_AREA_RAID_CLASS:
                break;
            default:
                return false;
        }
        any = true;
    }
    return any;
}

// Damage spells cast 35% faster: a class's spell (or one of Emberforge's own, 90000-94999, of a class's family), not
// passive, with a cast time, dealing damage (directly, by weapon, or over time) and healing nobody. Heals keep theirs.
// Its cast time entry is replaced by one of 65% the time, rounded half up, keeping the entry's id; the client patch
// does the same (patch_spells.py, faster_damage_casts).
constexpr uint32 OWN_SPELLS_FIRST = 90000, OWN_SPELLS_LAST = 94999;

static bool IsHeroDamageCast(SpellInfo const* spellInfo)
{
    bool const own = spellInfo->Id >= OWN_SPELLS_FIRST && spellInfo->Id <= OWN_SPELLS_LAST
        && spellInfo->SpellFamilyName;
    if ((!own && !ClassSpells().count(spellInfo->Id)) || spellInfo->IsPassive() || !spellInfo->CastTimeEntry
        || spellInfo->CastTimeEntry->CastTime <= 0)
        return false;
    bool damage = false;
    for (SpellEffectInfo const& effect : spellInfo->Effects)
    {
        switch (effect.Effect)
        {
            case SPELL_EFFECT_HEAL: case SPELL_EFFECT_HEAL_PCT: case SPELL_EFFECT_HEAL_MAX_HEALTH:
                return false;
            case SPELL_EFFECT_SCHOOL_DAMAGE: case SPELL_EFFECT_HEALTH_LEECH: case SPELL_EFFECT_WEAPON_DAMAGE_NOSCHOOL:
            case SPELL_EFFECT_WEAPON_PERCENT_DAMAGE: case SPELL_EFFECT_WEAPON_DAMAGE:
            case SPELL_EFFECT_NORMALIZED_WEAPON_DMG:
                damage = true;
                break;
            default:
                break;
        }
        if (!effect.IsAura())
            continue;
        switch (effect.ApplyAuraName)
        {
            case SPELL_AURA_PERIODIC_HEAL:
                return false;
            case SPELL_AURA_PERIODIC_DAMAGE: case SPELL_AURA_PERIODIC_LEECH: case SPELL_AURA_PERIODIC_DAMAGE_PERCENT:
                damage = true;
                break;
            default:
                break;
        }
    }
    return damage;
}

static SpellCastTimesEntry const* FasterCast(SpellCastTimesEntry const* entry)
{
    static std::unordered_map<uint32, SpellCastTimesEntry> faster;   // a node's address never changes
    auto [it, added] = faster.try_emplace(entry->ID);
    if (added)
    {
        it->second.ID = entry->ID;
        it->second.CastTime = (entry->CastTime * 65 + 50) / 100;
    }
    return &it->second;
}

// Righteous Fury: its threat (effect 1) for every school.
static constexpr uint32 RIGHTEOUS_FURY = 25780;

class titan_runic_power_to_rage : public GlobalScript
{
public:
    titan_runic_power_to_rage() : GlobalScript("titan_runic_power_to_rage", {
        GLOBALHOOK_ON_LOAD_SPELL_CUSTOM_ATTR
    }) { }

    static bool IsPowerEffect(SpellEffectInfo const& effect)
    {
        switch (effect.Effect)
        {
            case SPELL_EFFECT_POWER_DRAIN:
            case SPELL_EFFECT_ENERGIZE:
            case SPELL_EFFECT_POWER_BURN:
            case SPELL_EFFECT_ENERGIZE_PCT:
                return true;
            case SPELL_EFFECT_APPLY_AURA:
                switch (effect.ApplyAuraName)
                {
                    case SPELL_AURA_PERIODIC_ENERGIZE:
                    case SPELL_AURA_MOD_INCREASE_ENERGY:
                    case SPELL_AURA_MOD_POWER_REGEN:
                    case SPELL_AURA_MOD_POWER_REGEN_PERCENT:
                    case SPELL_AURA_MOD_INCREASE_ENERGY_PERCENT:
                        return true;
                    default:
                        return false;
                }
            default:
                return false;
        }
    }

    // Class abilities need no reagents, tools or totems (Rune of Portals, Soul Shards, a Fire Totem...): a Hero has
    // every class's. Professions keep theirs (their spells have no class family). The client patch does the same
    // (client-patch/patch_spells.py, drop_class_reagents).
    static bool IsClassFamily(uint32 family)
    {
        return family != SPELLFAMILY_GENERIC && family != SPELLFAMILY_UNK1 && family != SPELLFAMILY_UNK2
            && family != SPELLFAMILY_POTION && family != SPELLFAMILY_PET;
    }

    static constexpr std::array<uint32, 9> THUNDER_CLAP = { 6343, 8198, 8204, 8205, 11580, 11581, 25264, 47501,
        47502 };
    static constexpr uint32 THUNDER_CLAP_RAGE = 100;            // in tenths
    // Sinister Strike (every rank a Hero learns) costs 30 Energy, not 45.
    static constexpr std::array<uint32, 12> SINISTER_STRIKE = { 1752, 1757, 1758, 1759, 1760, 8621, 11293, 11294,
        26861, 26862, 48637, 48638 };
    static constexpr uint32 SINISTER_STRIKE_ENERGY = 30;
    // Vigor: 40 more maximum Energy, not 10 (50 with Glyph of Vigor's 10, held with the talent: talent_glyphs.cpp).
    static constexpr uint32 VIGOR = 14983;
    static constexpr int32 VIGOR_ENERGY = 40;
    // Vitality (the Rogue's ranks): Energy regenerating 20/40/60% faster, not 8/16/25% (the Spectral Blade's Phantom
    // Rush, Energy twice as fast, made that rune a must for every Energy build: it is gone).
    static constexpr std::array<std::pair<uint32, int32>, 3> VITALITY = { { { 31122, 20 }, { 31123, 40 },
        { 61329, 60 } } };
    // Hits dealt as a share of a hit that armor already reduced (the Raptor Pack's Raptor Strike rake): armor doesn't
    // reduce them again. (Trueshot's pierce, 93379, is a share of its shot before armor: armor reduces it.)
    static constexpr std::array<uint32, 1> MITIGATED_SHARES = { 94929 };
    // The runes' bleeds' ticks (Ember's Wrath's Blazing Bleed, the Spectral Blade's Open Wound, the Raptor Pack's
    // Raptor Rend; the Wild Hunt's Ghostfang, 91134, retired): bleeds like Rake's and Rip's, armor never reduces them.
    // Each is the direct damage spell the script deals every second, which armor reduces whatever its mechanic
    // (Unit::IsDamageReducedByArmor checks the bleed only for an aura's own tick), so it ignores armor.
    static constexpr uint32 BLAZING_BLEED_TICK = 91466;
    static constexpr std::array<uint32, 3> BLEED_TICKS = { BLAZING_BLEED_TICK, 90984, 94928 };
    static constexpr uint32 HEARTHSTONE = 8690;
    static constexpr uint32 BLINK = 1953;
    static constexpr uint32 BLINK_COOLDOWN_MS = 15 * IN_MILLISECONDS;
    static constexpr uint32 HEARTHSTONE_COOLDOWN_MS = 5 * MINUTE * IN_MILLISECONDS;
    static constexpr uint32 ELEMENTAL_MASTERY = 16166;
    // Envenom's ranks: any poison opens it (hero_equipment.cpp, spell_titan_envenom), not Deadly Poison's aura state.
    static constexpr std::array<uint32, 4> ENVENOM = { 32645, 32684, 57992, 57993 };
    // Maelstrom Weapon's talent ranks (51528-51532).
    static constexpr uint32 MAELSTROM_WEAPON_FIRST = 51528, MAELSTROM_WEAPON_LAST = 51532;
    static constexpr uint32 LAVA_LASH = 60103;
    // The caster forms' balance: Furor's ranks (its Intellect in Moonkin Form, effect 2), Shadowform, Improved
    // Shadowform's ranks.
    static constexpr std::array<uint32, 5> FUROR = { 17056, 17058, 17059, 17060, 17061 };
    static constexpr int32 FUROR_INTELLECT_PER_RANK = 1;
    static constexpr uint32 SHADOWFORM = 15473;
    static constexpr int32 SHADOWFORM_SHADOW_DAMAGE = 20;
    static constexpr std::array<uint32, 2> IMPROVED_SHADOWFORM = { 47569, 47570 };
    static constexpr int32 IMPROVED_SHADOWFORM_SPELL_DAMAGE_PER_RANK = 4;

    // A Hero in Cat Form uses any class's Energy abilities (a Rogue's, a Monk's), in Bear or Dire Bear Form any class's
    // Rage abilities (a Warrior's, a Death Knight's, Runic Power being Rage): those the game keeps out of every form
    // ("not while shapeshifted") are allowed in that form too, and still out of it; Emberforge's own that cost nothing
    // in every physical form. The client patch does the same
    // (patch_spells.py, physical_forms).
    static void PhysicalForms(SpellInfo* spellInfo)
    {
        constexpr uint32 OWN_FIRST = 90000, OWN_END = 95000;            // Emberforge's own (the Monk's, the DH's...)
        bool own = spellInfo->Id >= OWN_FIRST && spellInfo->Id < OWN_END;
        if ((!IsClassFamily(spellInfo->SpellFamilyName) && !own) || spellInfo->SpellFamilyName == SPELLFAMILY_DRUID
            || spellInfo->IsPassive() || !spellInfo->HasAttribute(SPELL_ATTR0_NOT_SHAPESHIFTED))
            return;
        // Emberforge's own costing nothing (the Demon Hunter's Immolation Aura, Fel Rush, Fiery Brand...): every
        // physical form.
        bool const free = own && spellInfo->PowerType == POWER_MANA && !spellInfo->ManaCost
            && !spellInfo->ManaCostPercentage;
        if (free)
            spellInfo->Stances |= (1 << (FORM_CAT - 1)) | (1 << (FORM_BEAR - 1)) | (1 << (FORM_DIREBEAR - 1));
        else if (spellInfo->PowerType == POWER_ENERGY)
            spellInfo->Stances |= 1 << (FORM_CAT - 1);
        else if (spellInfo->PowerType == POWER_RAGE)
            spellInfo->Stances |= (1 << (FORM_BEAR - 1)) | (1 << (FORM_DIREBEAR - 1));
        else
            return;
        spellInfo->AttributesEx2 |= SPELL_ATTR2_ALLOW_WHILE_NOT_SHAPESHIFTED;
    }

    // No dead zone: a Hero's shots (the Hunter's, Auto Shot, Shoot, Throw) can be fired at a target in melee range,
    // the ranged weapon's minimum range (a ranged-flagged range adds the melee reach to it, Spell::CheckRange) gone.
    // The client patch does the same (patch_spells.py, point_blank).
    static void PointBlank(SpellInfo* spellInfo)
    {
        constexpr uint32 OWN_FIRST = 90000, OWN_END = 95000;
        bool own = spellInfo->Id >= OWN_FIRST && spellInfo->Id < OWN_END;
        bool weapon = std::find(RANGED_WEAPON_SPELLS.begin(), RANGED_WEAPON_SPELLS.end(), spellInfo->Id)
            != RANGED_WEAPON_SPELLS.end();
        if (!spellInfo->RangeEntry || (!IsClassFamily(spellInfo->SpellFamilyName) && !own && !weapon))
            return;
        for (auto const& [ranged, unflagged] : POINT_BLANK_RANGES)
            if (spellInfo->RangeEntry->ID == ranged)
            {
                if (SpellRangeEntry const* range = sSpellRangeStore.LookupEntry(unflagged))
                    spellInfo->RangeEntry = range;
                return;
            }
    }

    // An effect's amount set to exactly this (its base points one under it, one die side).
    static void SetPoints(SpellEffectInfo& effect, int32 amount)
    {
        effect.BasePoints = amount - 1;
        effect.DieSides = 1;
        effect.RealPointsPerLevel = 0.0f;
    }

    static void MoveCooldownCategory(SpellInfo* spellInfo)
    {
        auto move = std::lower_bound(std::begin(CooldownGroups::MOVES), std::end(CooldownGroups::MOVES),
            spellInfo->Id, [](std::pair<uint32, uint32> const& entry, uint32 id) { return entry.first < id; });
        if (move == std::end(CooldownGroups::MOVES) || move->first != spellInfo->Id)
            return;
        SpellCategoryEntry const* category = sSpellCategoryStore.LookupEntry(move->second);
        if (!category)
        {
            LOG_ERROR("module", "mod-titan: cooldown category {} is missing (titan_cooldown_groups.sql): spell {} "
                "keeps its shared one", move->second, spellInfo->Id);
            return;
        }
        // The category's spells are listed once, as the DBC loaded (their cooldowns go out to all of them).
        if (uint32 old = spellInfo->GetCategory())
            if (auto list = sSpellsByCategoryStore.find(old); list != sSpellsByCategoryStore.end())
                list->second.erase({ false, spellInfo->Id });
        sSpellsByCategoryStore[move->second].emplace(false, spellInfo->Id);
        spellInfo->CategoryEntry = category;
    }

    void OnLoadSpellCustomAttr(SpellInfo* spellInfo) override
    {
        if (IsClassFamily(spellInfo->SpellFamilyName))
        {
            spellInfo->Reagent.fill(0);
            spellInfo->ReagentCount.fill(0);
            spellInfo->Totem.fill(0);
            spellInfo->TotemCategory.fill(0);
        }

        // A Warrior's abilities need no stance (their passives keep theirs: a stance's own applies only in it), as
        // the client patch does (patch_spells.py, free_warrior_stances).
        if (spellInfo->SpellFamilyName == SPELLFAMILY_WARRIOR && !spellInfo->IsPassive())
            spellInfo->Stances = 0;

        // A buff cast at the caster's own pet (Bestial Wrath, Kill Command's...) is never downranked to the pet's
        // level: a Hero's pet may be far below the spell (titan_hero_low_level_buffs), and with no rank for its
        // level the core would assert (Spell::DoSpellHitOnUnit, GetAuraRankForLevel).
        for (SpellEffectInfo const& effect : spellInfo->Effects)
            if (effect.TargetA.GetTarget() == TARGET_UNIT_PET)
            {
                spellInfo->AttributesEx2 |= SPELL_ATTR2_ALLOW_LOW_LEVEL_BUFF;
                break;
            }

        if (spellInfo->PowerType == POWER_RUNIC_POWER)
            spellInfo->PowerType = POWER_RAGE;

        // Righteous Fury: more threat from every ability and attack (any school, melee too), not only Holy spells, as
        // the client patch says (patch_spells.py, RIGHTEOUS_FURY).
        if (spellInfo->Id == RIGHTEOUS_FURY)
            spellInfo->Effects[EFFECT_0].MiscValue = SPELL_SCHOOL_MASK_ALL;

        // Maelstrom Weapon (every rank) with any weapon: the talent asks for the Shaman's own (no two-handed sword,
        // polearm...), and a Hero wields what they like. Passive, so the core would neither apply nor proc it
        // otherwise.
        if (spellInfo->Id >= MAELSTROM_WEAPON_FIRST && spellInfo->Id <= MAELSTROM_WEAPON_LAST)
        {
            spellInfo->EquippedItemClass = -1;
            spellInfo->EquippedItemSubClassMask = 0;
            spellInfo->EquippedItemInventoryTypeMask = 0;
            spellInfo->AttributesEx3 |= SPELL_ATTR3_NO_PROC_EQUIP_REQUIREMENT;
        }

        // Lava Lash with any weapon, as Stormstrike: a two-hander, or one weapon and a shield. No off-hand weapon
        // needed, so it strikes with the main hand (the core's attack type without the attribute). The client patch
        // does the same (patch_spells.py, lava_lash_any_weapon).
        if (spellInfo->Id == LAVA_LASH)
        {
            spellInfo->AttributesEx3 &= ~SPELL_ATTR3_REQUIRES_OFF_HAND_WEAPON;
            spellInfo->EquippedItemInventoryTypeMask = 0;
        }

        // A dagger ability (not a passive: Dagger Specialization stays the dagger's) takes a fist weapon too, in the
        // main hand (titan_main_hand_daggers); the client patch does the same (patch_spells.py, dagger_or_fist).
        if (spellInfo->EquippedItemClass == ITEM_CLASS_WEAPON
            && spellInfo->EquippedItemSubClassMask == (1 << ITEM_SUBCLASS_WEAPON_DAGGER) && !spellInfo->IsPassive())
            spellInfo->EquippedItemSubClassMask |= 1 << ITEM_SUBCLASS_WEAPON_FIST;

        PhysicalForms(spellInfo);
        PointBlank(spellInfo);

        if (IsHeroDamageCast(spellInfo))
            spellInfo->CastTimeEntry = FasterCast(spellInfo->CastTimeEntry);

        if (IsClassBuff(spellInfo))
            if (SpellDurationEntry const* thirtyMinutes = sSpellDurationStore.LookupEntry(BUFF_DURATION_INDEX))
                spellInfo->DurationEntry = thirtyMinutes;

        // Thunder Clap (every rank) costs 10 Rage, not 20; Sinister Strike 30 Energy, not 45; the Hearthstone cools
        // down in 5 minutes, not 30. The client patch does the same (patch_spells.py, hero_tuning).
        if (std::find(THUNDER_CLAP.begin(), THUNDER_CLAP.end(), spellInfo->Id) != THUNDER_CLAP.end())
            spellInfo->ManaCost = THUNDER_CLAP_RAGE;
        if (std::find(SINISTER_STRIKE.begin(), SINISTER_STRIKE.end(), spellInfo->Id) != SINISTER_STRIKE.end())
            spellInfo->ManaCost = SINISTER_STRIKE_ENERGY;
        if (std::find(MITIGATED_SHARES.begin(), MITIGATED_SHARES.end(), spellInfo->Id) != MITIGATED_SHARES.end()
            || std::find(BLEED_TICKS.begin(), BLEED_TICKS.end(), spellInfo->Id) != BLEED_TICKS.end())
            spellInfo->AttributesCu |= SPELL_ATTR0_CU_IGNORE_ARMOR;
        // Blazing Bleed's tick is a bleed (shown so, and raised by what raises bleeds: Mangle, Trauma), as Open
        // Wound's is; patch_runes.py's copy has it too.
        if (spellInfo->Id == BLAZING_BLEED_TICK)
            spellInfo->_GetEffect(EFFECT_0).Mechanic = MECHANIC_BLEED;
        if (spellInfo->Id == HEARTHSTONE)
            spellInfo->CategoryRecoveryTime = HEARTHSTONE_COOLDOWN_MS;
        // Holy Nova's heal is an area heal, not a direct heal: nothing procs from it (its 5 targets set off every
        // "critical heal" and "your heals" proc 5 times a cast: Divine Aegis, Inspiration, the Seraphic Form's
        // Radiance...). Its damage still procs.
        if (HeroTuning::IsHolyNova(spellInfo) && spellInfo->HasEffect(SPELL_EFFECT_HEAL))
            spellInfo->AttributesEx3 |= SPELL_ATTR3_SUPPRESS_CASTER_PROCS;
        if (spellInfo->Id == VIGOR)
            spellInfo->_GetEffect(EFFECT_0).BasePoints = VIGOR_ENERGY - 1;
        for (auto const& [rank, pct] : VITALITY)
            if (spellInfo->Id == rank)
                spellInfo->_GetEffect(EFFECT_0).BasePoints = pct - 1;
        // Blink keeps its 15 second cooldown but leaves category 44, which it shared with Sprint and Dash: the client
        // greys every spell of a category, so a Hero who sprinted saw Blink locked for 3 minutes. The client patch
        // does the same (patch_spells.py, hero_tuning).
        if (spellInfo->Id == BLINK)
        {
            spellInfo->CategoryEntry = nullptr;
            spellInfo->RecoveryTime = BLINK_COOLDOWN_MS;
            spellInfo->CategoryRecoveryTime = 0;
        }
        // Every player ability of a cooldown category another class's ability shares has one of its own, with the
        // same cooldown (the shocks, Fire Blast, Icy Touch, Mind Blast and Exorcism no longer lock each other; the
        // utility groups stay: client-patch/cooldown_groups.py). Its categories are spellcategory_dbc's
        // (titan_cooldown_groups.sql); the client patch moves the same spells.
        MoveCooldownCategory(spellInfo);
        // Elemental Mastery's cooldown starts as it is cast, not once its instant cast is used: unused (a Hero with no
        // Lightning Bolt, Chain Lightning or Lava Burst to spend it on) it stayed unusable. The client patch does the
        // same (patch_spells.py, hero_tuning).
        if (spellInfo->Id == ELEMENTAL_MASTERY)
            spellInfo->Attributes &= ~SPELL_ATTR0_COOLDOWN_ON_EVENT;
        if (std::find(ENVENOM.begin(), ENVENOM.end(), spellInfo->Id) != ENVENOM.end())
            spellInfo->TargetAuraState = 0;
        // The caster forms' balance, as the client patch has it (patch_spells.py, caster_forms). Furor raises
        // Intellect in Moonkin Form by 1% a rank (5% at 5/5; it was 2% a rank, 10%). Shadowform raises Shadow damage
        // by 20% (was 15%). Improved Shadowform works in Shadowform only (both its effects were for Shadowform
        // anyway: the core casts a passive talent with the form's stance as the form starts, and drops it as the
        // form ends) and also raises the damage of every spell school but Physical by 4% a rank.
        if (auto furor = std::find(FUROR.begin(), FUROR.end(), spellInfo->Id); furor != FUROR.end())
            SetPoints(spellInfo->_GetEffect(EFFECT_1), int32(furor - FUROR.begin() + 1) * FUROR_INTELLECT_PER_RANK);
        if (spellInfo->Id == SHADOWFORM)
            SetPoints(spellInfo->_GetEffect(EFFECT_1), SHADOWFORM_SHADOW_DAMAGE);
        if (auto rank = std::find(IMPROVED_SHADOWFORM.begin(), IMPROVED_SHADOWFORM.end(), spellInfo->Id);
            rank != IMPROVED_SHADOWFORM.end())
        {
            spellInfo->Stances = 1 << (FORM_SHADOW - 1);
            SpellEffectInfo& damage = spellInfo->_GetEffect(EFFECT_2);
            damage.Effect = SPELL_EFFECT_APPLY_AURA;
            damage.ApplyAuraName = SPELL_AURA_MOD_DAMAGE_PERCENT_DONE;
            damage.MiscValue = SPELL_SCHOOL_MASK_MAGIC;
            damage.TargetA = SpellImplicitTargetInfo(TARGET_UNIT_CASTER);
            int32 ranks = int32(rank - IMPROVED_SHADOWFORM.begin() + 1);
            SetPoints(damage, ranks * IMPROVED_SHADOWFORM_SPELL_DAMAGE_PER_RANK);
        }
        // The Warlock's Death Coil is Mortal Coil: the Death Knight's shares its name, and Wildcard tells abilities
        // apart by name (its lists, the reroll blacklist). The client patch renames it too (patch_spells.py).
        if (spellInfo->SpellFamilyName == SPELLFAMILY_WARLOCK && spellInfo->SpellName[0]
            && std::string_view(spellInfo->SpellName[0]) == "Death Coil")
            spellInfo->SpellName[0] = "Mortal Coil";

        // Mana costs are 35% of the game's (spells needing mana cost too much for a Hero of every class's spells),
        // heals' 50% (healers ran out of nothing), rounded to the nearest; the client patch cuts its copy the same way
        // (patch_spells.py, reduce_mana_costs).
        if (spellInfo->PowerType == POWER_MANA)
        {
            uint32 const pct = IsHealSpell(spellInfo) ? HEAL_MANA_SHARE_PCT : MANA_SHARE_PCT;
            spellInfo->ManaCost = ManaShare(spellInfo->ManaCost, pct);
            spellInfo->ManaCostPerlevel = ManaShare(spellInfo->ManaCostPerlevel, pct);
            spellInfo->ManaCostPercentage = ManaShare(spellInfo->ManaCostPercentage, pct);
        }
        for (SpellEffectInfo& effect : spellInfo->_GetEffects())
            if (effect.MiscValue == POWER_RUNIC_POWER && IsPowerEffect(effect))
                effect.MiscValue = POWER_RAGE;
    }
};

// Death Knight abilities come from level 1 for a Hero (wildcard.cpp, LEVEL_ONE_ABILITIES), but their numbers are a
// level-55 class's: Icy Touch hit a level-1 wolf for about 236. Below level 40 a Hero's Death Knight abilities with
// those numbers (Spell.dbc level 55 and up) deal a share of their damage: the spells (Icy Touch, Death Coil, Death and
// Decay's ticks) 15% at level 1, 25% at 10, 45% at 20, 70% at 30; the weapon strikes (Plague Strike, Blood Strike,
// Heart Strike...), whose weapon part is already the Hero's, 35%, 50%, 70%, 85%; all of it from 40. The diseases
// (Frost Fever, Blood Plague: level 0, their ticks from attack power) and the heals (a share of maximum health) stay
// whole.
class titan_dk_low_level : public UnitScript
{
public:
    titan_dk_low_level() : UnitScript("titan_dk_low_level", true, {
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN,
        UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK
    }) { }

    struct Point
    {
        uint8 Level;
        float Share;
    };

    using Curve = std::array<Point, 5>;
    static constexpr Curve SPELLS = { { { 1, 0.15f }, { 10, 0.25f }, { 20, 0.45f }, { 30, 0.7f }, { 40, 1.0f } } };
    static constexpr Curve STRIKES = { { { 1, 0.35f }, { 10, 0.5f }, { 20, 0.7f }, { 30, 0.85f }, { 40, 1.0f } } };
    // The level the Death Knight's own abilities start at: below it (the diseases, 0) nothing is scaled.
    static constexpr uint32 DEATH_KNIGHT_LEVEL = 55;

    static float Share(Curve const& curve, uint8 level)
    {
        if (level <= curve.front().Level)
            return curve.front().Share;
        for (std::size_t i = 1; i < curve.size(); ++i)
            if (level < curve[i].Level)
            {
                Point const& low = curve[i - 1];
                Point const& high = curve[i];
                return low.Share + (high.Share - low.Share) * (level - low.Level) / float(high.Level - low.Level);
            }
        return 1.0f;
    }

    static bool IsWeaponStrike(SpellInfo const* spellInfo)
    {
        return spellInfo->HasEffect(SPELL_EFFECT_WEAPON_DAMAGE)
            || spellInfo->HasEffect(SPELL_EFFECT_WEAPON_PERCENT_DAMAGE)
            || spellInfo->HasEffect(SPELL_EFFECT_NORMALIZED_WEAPON_DMG)
            || spellInfo->HasEffect(SPELL_EFFECT_WEAPON_DAMAGE_NOSCHOOL);
    }

    // The share for a Hero's Death Knight spell, 1 for anything else.
    static float ShareFor(Unit* attacker, SpellInfo const* spellInfo)
    {
        if (!attacker || !spellInfo || spellInfo->SpellFamilyName != SPELLFAMILY_DEATHKNIGHT
            || spellInfo->SpellLevel < DEATH_KNIGHT_LEVEL)
            return 1.0f;
        Player* player = attacker->ToPlayer();
        if (!player || !hero_resources::IsHero(player))
            return 1.0f;
        return Share(IsWeaponStrike(spellInfo) ? STRIKES : SPELLS, player->GetLevel());
    }

    void ModifySpellDamageTaken(Unit* /*target*/, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        float share = ShareFor(attacker, spellInfo);
        if (share < 1.0f && damage > 0)
            damage = std::max<int32>(1, int32(damage * share));
    }

    void ModifyPeriodicDamageAurasTick(Unit* /*target*/, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        // The core runs periodic heals through this hook too.
        if (spellInfo && (spellInfo->HasAura(SPELL_AURA_PERIODIC_HEAL)
            || spellInfo->HasAura(SPELL_AURA_OBS_MOD_HEALTH)))
            return;
        float share = ShareFor(attacker, spellInfo);
        if (share < 1.0f && damage > 0)
            damage = std::max<uint32>(1, uint32(damage * share));
    }
};

// A Hero's damage tuning by ability (players' reports): Soul Cleave 25% less, Blade Dance (its strikes) 15% less, every
// Feral Combat ability 87.5% more (25%, then 50% on top), every Rogue ability 30% more and then 300% more on top
// (x4; its poisons 100% more, x2 since 2027-01-01; hero_tuning.h: not the runes' strikes, a Rogue family spell's
// only), Deep Wounds' bleed 50% less,
// Flamestrike 15% more (its blast and its burning ground). Direct damage and ticks; by first rank, so every rank.
// Holy Nova half its damage and half its healing (2026-12-28: a damage and healing AoE out-doing both kinds; spell
// power's part too, every rank: the client's tooltip halves its numbers, patch_spells.py hero_tuning).
class titan_hero_damage_tuning : public UnitScript
{
public:
    titan_hero_damage_tuning() : UnitScript("titan_hero_damage_tuning", true, {
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN,
        UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK,
        UNITHOOK_MODIFY_HEAL_RECEIVED
    }) { }

    static constexpr float HOLY_NOVA_SHARE = 0.5f;

    void ModifyHealReceived(Unit* /*target*/, Unit* healer, uint32& heal, SpellInfo const* spellInfo) override
    {
        Player* player = healer ? healer->GetCharmerOrOwnerPlayerOrPlayerItself() : nullptr;
        if (heal && player && hero_resources::IsHero(player) && HeroTuning::IsHolyNova(spellInfo))
            heal = std::max<uint32>(1, uint32(heal * HOLY_NOVA_SHARE + 0.5f));
    }

    static constexpr uint32 SOUL_CLEAVE = 90125;
    static constexpr std::array<uint32, 3> BLADE_DANCE = { 90102, 90107, 90108 };
    static constexpr float SOUL_CLEAVE_SHARE = 0.75f, BLADE_DANCE_SHARE = 0.85f;
    // Rising Sun Kick 20% less; Demon's Bite and Chaos Strike 25% less; Death and Decay (every rank, and the
    // damage its ground deals) 15% less.
    static constexpr uint32 RISING_SUN_KICK = 90322, DEMONS_BITE = 90100, CHAOS_STRIKE = 90101;
    static constexpr uint32 DEATH_AND_DECAY = 43265, DEATH_AND_DECAY_DAMAGE = 52212;
    static constexpr float RISING_SUN_KICK_SHARE = 0.8f, DEMON_HUNTER_STRIKE_SHARE = 0.75f;
    static constexpr float DEATH_AND_DECAY_SHARE = 0.85f;
    static constexpr float FERAL_SHARE = 1.25f * 1.5f;
    // The Rogue's builders (first ranks: Sinister Strike, Backstab, Ghostly Strike, Mutilate's two hits) and Envenom
    // 50% more on top: they trailed the finishers and the runes' payoffs on every meter. Hemorrhage left it on
    // 2027-01-01: on a Hero's spare Energy in any build it topped the meters with no Rogue rune (no rune's simulation
    // has it).
    static constexpr std::array<uint32, 5> ROGUE_BUILDERS = { 1752, 53, 14278, 5374, 27576 };
    static constexpr uint32 ENVENOM = 32645;
    static constexpr float ROGUE_BUILDER_MORE = 1.5f, ENVENOM_MORE = 1.5f;
    static constexpr uint32 FLAMESTRIKE = 2120;
    static constexpr float FLAMESTRIKE_SHARE = 1.15f;
    // Deep Wounds' bleed (its ticks) 50% less: a Hero crits with every class's abilities, so it never fell off.
    static constexpr uint32 DEEP_WOUNDS_BLEED = 12721;
    static constexpr float DEEP_WOUNDS_SHARE = 0.5f;

    static bool IsFeral(SpellInfo const* spellInfo)
    {
        if (spellInfo->SpellFamilyName != SPELLFAMILY_DRUID)
            return false;
        SkillLineAbilityMapBounds bounds = sSpellMgr->GetSkillLineAbilityMapBounds(spellInfo->Id);
        return std::any_of(bounds.first, bounds.second,
            [](auto const& pair) { return pair.second->SkillLine == SKILL_FERAL_COMBAT; });
    }

    static float Factor(Unit* attacker, SpellInfo const* spellInfo)
    {
        Player* player = attacker ? attacker->ToPlayer() : nullptr;
        if (!player || !spellInfo || !hero_resources::IsHero(player))
            return 1.0f;
        SpellInfo const* first = spellInfo->GetFirstRankSpell();
        if (first->Id == SOUL_CLEAVE)
            return SOUL_CLEAVE_SHARE;
        if (first->Id == RISING_SUN_KICK)
            return RISING_SUN_KICK_SHARE;
        if (first->Id == DEMONS_BITE || first->Id == CHAOS_STRIKE)
            return DEMON_HUNTER_STRIKE_SHARE;
        if (first->Id == DEATH_AND_DECAY || first->Id == DEATH_AND_DECAY_DAMAGE)
            return DEATH_AND_DECAY_SHARE;
        if (first->Id == FLAMESTRIKE)
            return FLAMESTRIKE_SHARE;
        if (first->Id == DEEP_WOUNDS_BLEED)
            return DEEP_WOUNDS_SHARE;
        if (HeroTuning::IsHolyNova(spellInfo))
            return HOLY_NOVA_SHARE;
        if (std::find(BLADE_DANCE.begin(), BLADE_DANCE.end(), first->Id) != BLADE_DANCE.end())
            return BLADE_DANCE_SHARE;
        if (HeroTuning::RogueBoosted(spellInfo))
        {
            float share = HeroTuning::ROGUE_ABILITY_SHARE * HeroTuning::RogueBoost(spellInfo);
            if (std::find(ROGUE_BUILDERS.begin(), ROGUE_BUILDERS.end(), first->Id) != ROGUE_BUILDERS.end())
                return share * ROGUE_BUILDER_MORE;
            if (first->Id == ENVENOM)
                return share * ENVENOM_MORE;
            return share;
        }
        if (spellInfo->SpellFamilyName == SPELLFAMILY_ROGUE)
            return HeroTuning::ROGUE_ABILITY_SHARE;     // a rune's own Rogue spell (Sabre Slash...): no 300%
        if (IsFeral(first))
            return FERAL_SHARE;
        return 1.0f;
    }

    void ModifySpellDamageTaken(Unit* /*target*/, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        float factor = Factor(attacker, spellInfo);
        if (factor != 1.0f && damage > 0)
            damage = std::max<int32>(1, int32(damage * factor + 0.5f));
    }

    void ModifyPeriodicDamageAurasTick(Unit* /*target*/, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        if (spellInfo && (spellInfo->HasAura(SPELL_AURA_PERIODIC_HEAL)
            || spellInfo->HasAura(SPELL_AURA_OBS_MOD_HEALTH)))
            return;
        float factor = Factor(attacker, spellInfo);
        if (factor != 1.0f && damage > 0)
            damage = std::max<uint32>(1, uint32(damage * factor + 0.5f));
    }
};

// A Hero's buff on their own pet or summon more than 10 levels below the spell (Bestial Wrath, Spell.dbc level 40, on
// a level-12 pet): the core drops the target and the cast fails with "Target is too low level". A Hero learns any
// spell at any level, so it lands on their own minions anyway (other players still get the core's rule).
class titan_hero_low_level_buffs : public AllSpellScript
{
public:
    titan_hero_low_level_buffs() : AllSpellScript("titan_hero_low_level_buffs",
        { ALLSPELLHOOK_ON_SCALE_AURA_UNIT_ADD }) { }

    void OnScaleAuraUnitAdd(Spell* spell, Unit* target, uint32 /*effectMask*/, bool /*checkIfValid*/,
        bool /*implicit*/, uint8 auraScaleMask, TargetInfo& targetInfo) override
    {
        if (!auraScaleMask || targetInfo.scaleAura || targetInfo.effectMask != auraScaleMask || !target)
            return;
        Unit* caster = spell->GetCaster() ? spell->GetCaster()->ToUnit() : nullptr;
        Player* player = caster ? caster->ToPlayer() : nullptr;
        // Only when the core finds a rank of it for the target's level (pet spells always: their attribute above);
        // with none, Spell::DoSpellHitOnUnit asserts and the world server stops.
        if (player && hero_resources::IsHero(player) && target->GetCharmerOrOwnerGUID() == player->GetGUID()
            && spell->GetSpellInfo()->GetAuraRankForLevel(target->GetLevel()))
            targetInfo.scaleAura = true;
    }
};

// A Hero's spell above their level: Wildcard gives many abilities' first rank from level 1 (wildcard.cpp,
// LEVEL_ONE_ABILITIES; talent abilities from their tier's level), with the numbers of the rank's own level: Greater
// Heal's first rank (a level-40 spell) healed a level-10 Hero's party for about 900. Below the spell's level its damage
// and healing are (level + 2) / (spell level + 2) of it (a class's spell power grows about so with level: Lesser Heal
// at 1, Heal at 16, Greater Heal at 40): a level-10 Hero's Greater Heal heals 29%, a level-30's 76%. A spell past the
// level cap (a Burning Crusade or Wrath rank: Shield of Righteousness, 75) counts as at the cap. Blizzard's class
// spells only (the runes' and items' are the Hero's own already); the Death Knight's have their own curve
// (titan_dk_low_level).
class titan_hero_low_level_spells : public UnitScript
{
public:
    titan_hero_low_level_spells() : UnitScript("titan_hero_low_level_spells", true, {
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN,
        UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK,
        UNITHOOK_MODIFY_HEAL_RECEIVED
    }) { }

    static constexpr uint32 FIRST_CUSTOM_SPELL = 90000;    // Emberforge's own spells start here
    static constexpr float LEVEL_OFFSET = 2.0f;

    static float Share(Unit* caster, SpellInfo const* spellInfo)
    {
        Player* player = caster ? caster->ToPlayer() : nullptr;
        if (!player || !spellInfo || spellInfo->Id >= FIRST_CUSTOM_SPELL || !hero_resources::IsHero(player))
            return 1.0f;
        if (spellInfo->SpellFamilyName == SPELLFAMILY_GENERIC || spellInfo->SpellFamilyName == SPELLFAMILY_DEATHKNIGHT
            || spellInfo->SpellFamilyName == SPELLFAMILY_POTION)
            return 1.0f;
        uint32 cap = sWorld->getIntConfig(CONFIG_MAX_PLAYER_LEVEL);
        uint32 spellLevel = std::min(std::max(spellInfo->SpellLevel, spellInfo->BaseLevel), cap);
        uint32 level = player->GetLevel();
        if (spellLevel <= level)
            return 1.0f;
        return (float(level) + LEVEL_OFFSET) / (float(spellLevel) + LEVEL_OFFSET);
    }

    template <typename T>
    static void Apply(T& amount, float share)
    {
        if (share < 1.0f && amount > 0)
            amount = std::max<T>(1, T(float(amount) * share + 0.5f));
    }

    void ModifySpellDamageTaken(Unit* /*target*/, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        Apply(damage, Share(attacker, spellInfo));
    }

    void ModifyPeriodicDamageAurasTick(Unit* /*target*/, Unit* attacker, uint32& damage, SpellInfo const* spellInfo)
        override
    {
        // Heals over time come through here too, and again through ModifyHealReceived: scaled there only.
        if (spellInfo && (spellInfo->HasAura(SPELL_AURA_PERIODIC_HEAL)
            || spellInfo->HasAura(SPELL_AURA_OBS_MOD_HEALTH)))
            return;
        Apply(damage, Share(attacker, spellInfo));
    }

    // The heal's caster: the core passes (target, healer) for direct heals and heals over time alike (Unit.cpp,
    // HealBySpell, once passed them the other way round).
    void ModifyHealReceived(Unit* /*target*/, Unit* healer, uint32& heal, SpellInfo const* spellInfo) override
    {
        if (spellInfo && healer)
            Apply(heal, Share(healer, spellInfo));
    }
};

// A Hero's racials of a class the game keeps them from: Heroes are Paladins to the game (wildcard.h, HERO_CLASS), and
// no Orc nor Night Elf Paladin was ever meant to be, so Blood Fury (Warriors', Hunters', Rogues', Shamans', Warlocks'
// only) and Elusiveness never came. A Hero gets the one that suits every role (Blood Fury: the Shaman's, attack power
// and spell power) at login and on a level change.
class titan_hero_racials : public PlayerScript
{
public:
    titan_hero_racials() : PlayerScript("titan_hero_racials", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LEVEL_CHANGED
    }) { }

    struct Racial
    {
        uint8 Race;
        std::array<uint32, 3> Versions;                 // any of them known: nothing to do
        uint32 Teach;
    };

    static constexpr std::array<Racial, 2> RACIALS = { {
        { RACE_ORC, { 20572, 33697, 33702 }, 33697 },   // Blood Fury
        { RACE_NIGHTELF, { 21009, 0, 0 }, 21009 },      // Elusiveness
    } };

    static void Teach(Player* player)
    {
        if (!hero_resources::IsHero(player))
            return;
        for (Racial const& racial : RACIALS)
        {
            if (player->getRace() != racial.Race)
                continue;
            if (std::none_of(racial.Versions.begin(), racial.Versions.end(),
                    [player](uint32 spell) { return spell && player->HasSpell(spell); }))
                player->learnSpell(racial.Teach);
        }
    }

    void OnPlayerLogin(Player* player) override
    {
        Teach(player);
    }

    void OnPlayerLevelChanged(Player* player, uint8 /*oldLevel*/) override
    {
        Teach(player);
    }
};

// A Hero's armor from items, as the classes' talents meant it. The core multiplies every "armor from items" bonus
// together (SPELL_AURA_MOD_BASE_RESISTANCE_PCT), and the forms' bonuses apply to all of a druid's item armor (a druid
// wore cloth and leather only): a Hero in Dire Bear Form (370%) with Frost Presence (60%), every Toughness (10% each)
// and Thick Hide (10%) wore about 11 times their plate's armor, over 100,000. Here the bonuses add together, and the
// Bear, Dire Bear and Moonkin Forms' count on the armor of cloth and leather pieces only, as their tooltips say (a
// leather bear keeps about what a druid had; a plate one about twice its items' armor; a plate Moonkin wore 4.7 times
// its plate's armor before).
class titan_hero_item_armor : public PlayerScript
{
public:
    titan_hero_item_armor() : PlayerScript("titan_hero_item_armor", { PLAYERHOOK_ON_AFTER_UPDATE_ARMOR }) { }

    // The Bear, Dire Bear and Moonkin Forms' armor (their passives).
    static constexpr uint32 BEAR_FORM_ARMOR = 1178, DIRE_BEAR_FORM_ARMOR = 9635, MOONKIN_FORM_ARMOR = 24905;

    // The share of the Hero's item armor on cloth and leather pieces (the cloak included): 1 if none has armor.
    static float SoftShare(Player* player)
    {
        float soft = 0.0f, all = 0.0f;
        for (uint8 slot = EQUIPMENT_SLOT_START; slot < EQUIPMENT_SLOT_END; ++slot)
            if (Item* item = player->GetItemByPos(INVENTORY_SLOT_BAG_0, slot))
            {
                ItemTemplate const* proto = item->GetTemplate();
                if (proto->Class != ITEM_CLASS_ARMOR || !proto->Armor)
                    continue;
                all += float(proto->Armor);
                if (proto->SubClass == ITEM_SUBCLASS_ARMOR_CLOTH || proto->SubClass == ITEM_SUBCLASS_ARMOR_LEATHER)
                    soft += float(proto->Armor);
            }
        return all > 0.0f ? soft / all : 1.0f;
    }

    void OnPlayerAfterUpdateArmor(Player* player, float& value) override
    {
        float items = player->GetFlatModifierValue(UNIT_MOD_ARMOR, BASE_VALUE);
        if (items <= 0.0f)
            return;
        float everything = 0.0f, forms = 0.0f;              // percent: on all item armor, on cloth and leather's
        for (AuraEffect const* effect : player->GetAuraEffectsByType(SPELL_AURA_MOD_BASE_RESISTANCE_PCT))
        {
            if (!(effect->GetMiscValue() & SPELL_SCHOOL_MASK_NORMAL))
                continue;
            uint32 id = effect->GetId();
            bool form = id == BEAR_FORM_ARMOR || id == DIRE_BEAR_FORM_ARMOR || id == MOONKIN_FORM_ARMOR;
            (form ? forms : everything) += float(effect->GetAmount());
        }
        float wanted = items * std::max(0.0f, 1.0f + everything / 100.0f) + items * SoftShare(player) * forms / 100.0f;
        float core = items * player->GetPctModifierValue(UNIT_MOD_ARMOR, BASE_PCT);
        value = std::max(0.0f, value + (wanted - core) * player->GetPctModifierValue(UNIT_MOD_ARMOR, TOTAL_PCT));
    }
};

// Fel Armor (every rank) adds spell damage only (its share of Spirit and its flat bonus), though its tooltip says
// spell power: a hidden aura (90609, client-patch/patch_player.py) adds as much healing while it lasts. Kept equal to
// Fel Armor's own numbers whenever they change, not only when it is cast: a recast over it, or Demonic Aegis coming
// while it is up (titan_effect_modifier_refresh), raised its spell damage and left the healing at the old numbers.
class spell_titan_fel_armor_healing : public AuraScript
{
    PrepareAuraScript(spell_titan_fel_armor_healing);

    static constexpr uint32 SPELL_FEL_ARMOR_HEALING = 90609;

    void Sync(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Unit* target = GetTarget();
        Aura* healing = target->GetAura(SPELL_FEL_ARMOR_HEALING, target->GetGUID());
        if (!healing)
            healing = target->AddAura(SPELL_FEL_ARMOR_HEALING, target);
        if (!healing)
            return;
        AuraEffect const* spirit = GetAura()->GetEffect(EFFECT_0);
        AuraEffect const* flat = GetAura()->GetEffect(EFFECT_2);
        if (AuraEffect* share = healing->GetEffect(EFFECT_0); share && spirit)
            share->ChangeAmount(spirit->GetAmount());
        if (AuraEffect* bonus = healing->GetEffect(EFFECT_1); bonus && flat)
            bonus->ChangeAmount(flat->GetAmount());
    }

    void Remove(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        GetTarget()->RemoveAurasDueToSpell(SPELL_FEL_ARMOR_HEALING);
    }

    void Register() override
    {
        // Cast, recalculated (a modifier changed) or cast again over it.
        constexpr AuraEffectHandleModes CHANGES = AuraEffectHandleModes(AURA_EFFECT_HANDLE_CHANGE_AMOUNT_MASK
            | AURA_EFFECT_HANDLE_REAPPLY);
        AfterEffectApply += AuraEffectApplyFn(spell_titan_fel_armor_healing::Sync, EFFECT_0,
            SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT, CHANGES);
        AfterEffectApply += AuraEffectApplyFn(spell_titan_fel_armor_healing::Sync, EFFECT_2,
            SPELL_AURA_MOD_DAMAGE_DONE, CHANGES);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_fel_armor_healing::Remove, EFFECT_0,
            SPELL_AURA_MOD_SPELL_DAMAGE_OF_STAT_PERCENT, AURA_EFFECT_HANDLE_REAL);
    }
};

// A talent changing spells' numbers (Frost Warding's Ice Armor, Improved Devotion Aura, Demonic Aegis's Demon Armor:
// a percent or flat modifier on their effects) reaches the buffs already up, as it comes and as it goes. The core
// recalculates passive and permanent auras alone then, and a Hero's talents come and go in play (a level's roll, a
// reroll) with their 30-minute buffs up, saved over logouts with their numbers: Ice Armor's tooltip said 840 armor
// with Frost Warding and the buff gave 560 until it ran out. Every player's, any of their auras the modifier names
// (the core's spell_warl_demonic_aegis still takes the warlock's armors off as Demonic Aegis goes). Replaces
// spell_titan_demonic_aegis, which did so for Demonic Aegis alone.
class titan_effect_modifier_refresh : public UnitScript
{
public:
    titan_effect_modifier_refresh() : UnitScript("titan_effect_modifier_refresh", true,
        { UNITHOOK_ON_AURA_APPLY, UNITHOOK_ON_AURA_REMOVE }) { }

    // The effects of an aura a modifier on SPELLMOD_ALL_EFFECTS or SPELLMOD_EFFECT1-3 changes (0: none).
    static uint8 ChangedEffects(SpellModifier const* mod)
    {
        if (!mod)
            return 0;
        switch (mod->op)
        {
            case SPELLMOD_ALL_EFFECTS: return (1 << MAX_SPELL_EFFECTS) - 1;
            case SPELLMOD_EFFECT1: return 1 << EFFECT_0;
            case SPELLMOD_EFFECT2: return 1 << EFFECT_1;
            case SPELLMOD_EFFECT3: return 1 << EFFECT_2;
            default: return 0;
        }
    }

    static void Refresh(Unit* unit, Aura const* talent)
    {
        Player* player = unit ? unit->ToPlayer() : nullptr;
        // Passive ones only (talents, set bonuses): a proc's short modifier leaves the buffs be.
        if (!player || !talent || !talent->IsPassive() || talent->GetOwner() != player)
            return;
        std::vector<std::pair<AuraEffect*, SpellModifier const*>> mods;
        for (uint8 i = 0; i < MAX_SPELL_EFFECTS; ++i)
            if (AuraEffect* effect = talent->GetEffect(i); effect && ChangedEffects(effect->GetSpellModifier()))
                mods.emplace_back(effect, effect->GetSpellModifier());
        if (mods.empty())
            return;
        // Gathered first: a recalculation may add an aura (Fel Armor's healing half).
        std::vector<AuraEffect*> changed;
        for (auto const& [spellId, aura] : player->GetOwnedAuras())
        {
            if (aura == talent || aura->IsRemoved() || aura->GetCasterGUID() != player->GetGUID())
                continue;
            uint8 effects = 0;
            for (auto const& [effect, mod] : mods)
                if (aura->GetSpellInfo()->IsAffectedBySpellMod(mod))
                    effects |= ChangedEffects(mod);
            // A shield keeps what is left of it.
            for (uint8 i = 0; i < MAX_SPELL_EFFECTS; ++i)
                if (AuraEffect* effect = (effects & (1 << i)) ? aura->GetEffect(i) : nullptr;
                    effect && effect->GetAuraType() != SPELL_AURA_SCHOOL_ABSORB
                    && effect->GetAuraType() != SPELL_AURA_MANA_SHIELD)
                    changed.push_back(effect);
        }
        for (AuraEffect* effect : changed)
            effect->RecalculateAmount();
    }

    void OnAuraApply(Unit* unit, Aura* aura) override
    {
        Refresh(unit, aura);
    }

    // The modifier is off the Hero by now (the aura's effects are removed first).
    void OnAuraRemove(Unit* unit, AuraApplication* aurApp, AuraRemoveMode /*mode*/) override
    {
        Refresh(unit, aurApp ? aurApp->GetBase() : nullptr);
    }
};

// Deep Wounds (12834, 12849, 12867): its bleed only from a single target's critical hit. An area ability's crits
// started one on every target each tick (Fel Storm, Steel Cyclone, Blade Dance, Immolation Aura: a third of such a
// build's damage on a pack, Deep Wounds itself). A second script beside the core's spell_warr_deep_wounds_aura.
class spell_titan_deep_wounds_single_target : public AuraScript
{
    PrepareAuraScript(spell_titan_deep_wounds_single_target);

    bool CheckProc(ProcEventInfo& eventInfo)
    {
        SpellInfo const* spellInfo = eventInfo.GetSpellInfo();
        return !spellInfo || !spellInfo->IsAffectingArea();
    }

    void Register() override
    {
        DoCheckProc += AuraCheckProcFn(spell_titan_deep_wounds_single_target::CheckProc);
    }
};

// Focused Rage (every rank): "reduces the Rage cost of your offensive abilities". Its modifier names the Warrior's
// abilities only (its class family's flags), and a Hero's other Rage abilities are another class's: Bear Form's, the
// Death Knight's (their Runic Power is Rage) and the Demon Hunter's kept their full cost, on the server and in the
// client. For a Hero it cuts theirs as much: one modifier for each of those families, on the flags its offensive Rage
// abilities carry (FOCUSED_RAGE_ABILITIES; a flag that any other ability of the family with a cost has too is left
// out, so nothing else gets cheaper). They are real spell modifiers of that family, so the client is told them with
// the others (Player::SendSpellModifiersByFamily): tooltips, buttons and its own "not enough rage" check agree.
class spell_titan_focused_rage : public AuraScript
{
    PrepareAuraScript(spell_titan_focused_rage);

    // Other classes' offensive Rage abilities (by name, every rank), as the talent's own reach the Warrior's strikes,
    // shouts on enemies and interrupts; not their cooldown summons (Dancing Rune Weapon, Summon Gargoyle) nor the
    // defensives (Anti-Magic Shell, Demon Spikes...). Corpse Explosion carries no family flag: it keeps its cost.
    static constexpr std::array<std::string_view, 18> FOCUSED_RAGE_ABILITIES = {
        "Maul", "Swipe (Bear)", "Mangle (Bear)", "Lacerate", "Bash", "Demoralizing Roar", "Challenging Roar",
        "Feral Charge - Bear", "Death Coil", "Frost Strike", "Rune Strike", "Mind Freeze", "Hungering Cold",
        "Chaos Strike", "Blade Dance", "Eye Beam", "Chaos Nova", "Fel Barrage",
    };

    struct FamilyMod
    {
        uint32 SpellId;     // one of the family's abilities: the modifier's family is its spell's
        flag96 Mask;
    };

    static bool Costs(SpellInfo const* spellInfo)
    {
        return spellInfo->ManaCost || spellInfo->ManaCostPercentage || spellInfo->ManaCostPerlevel;
    }

    static std::vector<FamilyMod> const& Families()
    {
        static std::vector<FamilyMod> const families = []
        {
            std::map<uint32, FamilyMod> reached;           // family -> its abilities' flags
            std::map<uint32, flag96> others;               // family -> every other ability with a cost's flags
            for (Wildcard::Ability const& ability : Wildcard::Abilities())
            {
                SpellInfo const* first = sSpellMgr->GetSpellInfo(ability.Ranks.front().SpellId);
                char const* name = first ? first->SpellName[LOCALE_enUS] : nullptr;
                bool listed = name && std::find(FOCUSED_RAGE_ABILITIES.begin(), FOCUSED_RAGE_ABILITIES.end(),
                    std::string_view(name)) != FOCUSED_RAGE_ABILITIES.end();
                for (Wildcard::Rank const& rank : ability.Ranks)
                {
                    SpellInfo const* spellInfo = sSpellMgr->GetSpellInfo(rank.SpellId);
                    if (!spellInfo || spellInfo->SpellFamilyName == SPELLFAMILY_GENERIC
                        || spellInfo->SpellFamilyName == SPELLFAMILY_WARRIOR || !Costs(spellInfo))
                        continue;
                    if (listed && spellInfo->PowerType == POWER_RAGE)
                    {
                        FamilyMod& mod = reached[spellInfo->SpellFamilyName];
                        if (!mod.SpellId)
                            mod.SpellId = spellInfo->Id;
                        mod.Mask |= spellInfo->SpellFamilyFlags;
                    }
                    else
                        others[spellInfo->SpellFamilyName] |= spellInfo->SpellFamilyFlags;
                }
            }
            std::vector<FamilyMod> list;
            for (auto& [family, mod] : reached)
            {
                mod.Mask &= ~others[family];
                if (mod.Mask)
                    list.push_back(mod);
            }
            LOG_INFO("module", "mod-titan: Focused Rage reaches the offensive Rage abilities of {} other families",
                list.size());
            return list;
        }();
        return families;
    }

    void Apply(AuraEffect const* aurEff, AuraEffectHandleModes /*mode*/)
    {
        Player* player = GetTarget()->ToPlayer();
        if (!player || !hero_resources::IsHero(player))
            return;
        for (FamilyMod const& family : Families())
        {
            SpellModifier* mod = new SpellModifier();
            mod->op = SPELLMOD_COST;
            mod->type = SPELLMOD_FLAT;
            mod->value = aurEff->GetAmount();       // tenths of Rage, as the costs: -10, -20, -30
            mod->mask = family.Mask;
            mod->spellId = family.SpellId;
            player->AddSpellMod(mod, true);
            _mods.push_back(mod);
        }
    }

    void Remove(AuraEffect const* /*aurEff*/, AuraEffectHandleModes /*mode*/)
    {
        Player* player = GetTarget()->ToPlayer();
        for (SpellModifier* mod : _mods)
        {
            if (player)
                player->AddSpellMod(mod, false);    // deletes it (no aura owns it)
            else
                delete mod;
        }
        _mods.clear();
    }

    void Register() override
    {
        AfterEffectApply += AuraEffectApplyFn(spell_titan_focused_rage::Apply, EFFECT_0, SPELL_AURA_ADD_FLAT_MODIFIER,
            AURA_EFFECT_HANDLE_REAL);
        AfterEffectRemove += AuraEffectRemoveFn(spell_titan_focused_rage::Remove, EFFECT_0,
            SPELL_AURA_ADD_FLAT_MODIFIER, AURA_EFFECT_HANDLE_REAL);
    }

    std::vector<SpellModifier*> _mods;
};

// Tank mitigation, tuned down: a tank stacked every "% less damage taken" it could roll (Bone Shield, Frost Presence,
// Improved Defensive Stance, the Tank role's own 5%, Righteous Fury...) and wore armor well past the 75% cap; they
// took almost nothing, and only a missing healer let one die. Against a creature (not another player):
// - percent reductions (SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN for the hit's school, multiplied as the core does)
//   count in full up to MITIGATION_FULL, past it at MITIGATION_PAST: 40% stacked counts 23%, 60% 30% (20% in full
//   and half past it until 2026-12-28: 40% counted 30%);
// - armor takes at most ARMOR_MOST of a blow (the core's cap 75%): past it, the armor still counts for Black
//   Covenant's Overcap, not against the blow itself.
// A hook may run before the core applies either (periodic damage) or after (a swing's auras): either way the
// damage is multiplied by what the rule leaves over what the core takes, so the order does not matter.
class titan_tank_mitigation : public UnitScript
{
public:
    titan_tank_mitigation() : UnitScript("titan_tank_mitigation", true, { UNITHOOK_MODIFY_MELEE_DAMAGE,
        UNITHOOK_MODIFY_SPELL_DAMAGE_TAKEN, UNITHOOK_MODIFY_PERIODIC_DAMAGE_AURAS_TICK }) { }

    static constexpr float MITIGATION_FULL = 0.15f, MITIGATION_PAST = 1.0f / 3.0f, ARMOR_MOST = 0.65f;

    void ModifyMeleeDamage(Unit* target, Unit* attacker, uint32& damage) override
    {
        damage = uint32(float(damage) * Scale(target, attacker, nullptr, SPELL_SCHOOL_MASK_NORMAL));
    }

    void ModifySpellDamageTaken(Unit* target, Unit* attacker, int32& damage, SpellInfo const* spellInfo) override
    {
        if (damage > 0 && spellInfo)
            damage = int32(float(damage) * Scale(target, attacker, spellInfo, spellInfo->GetSchoolMask()));
    }

    void ModifyPeriodicDamageAurasTick(Unit* target, Unit* attacker, uint32& damage, SpellInfo const* spellInfo) override
    {
        if (spellInfo)
            damage = uint32(float(damage) * Scale(target, attacker, spellInfo, spellInfo->GetSchoolMask()));
    }

private:
    static float Scale(Unit* target, Unit* attacker, SpellInfo const* spellInfo, SpellSchoolMask school)
    {
        Player* player = target ? target->ToPlayer() : nullptr;
        if (!player || !attacker || attacker->GetCharmerOrOwnerPlayerOrPlayerItself())
            return 1.0f;
        float scale = 1.0f;
        float const taken = player->GetTotalAuraMultiplierByMiscMask(SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN, school);
        if (taken > 0.0f && taken < 1.0f - MITIGATION_FULL)
        {
            float const kept = MITIGATION_FULL + (1.0f - taken - MITIGATION_FULL) * MITIGATION_PAST;
            scale *= (1.0f - kept) / taken;
        }
        if (Unit::IsDamageReducedByArmor(school, spellInfo))
        {
            constexpr uint32 PROBE = 100000;
            float const armor = 1.0f - float(Unit::CalcArmorReducedDamage(attacker, player, PROBE, spellInfo))
                / float(PROBE);
            if (armor > ARMOR_MOST && armor < 1.0f)
                scale *= (1.0f - ARMOR_MOST) / (1.0f - armor);
        }
        return scale;
    }
};

// A dagger ability (Backstab, Ambush, Mutilate...: a spell that asked for a dagger and nothing else, a fist weapon now
// too: the spell corrections above) wants it in the main hand. The core takes one in any weapon slot
// (Player::HasItemFitToSpellRequirements), so a Hero with a sword in the main hand and a dagger in the off hand could
// Backstab. The client's text says so: "Requires Fist Weapon, Dagger in Main Hand" (patch_items.py,
// item_subclasses).
class titan_main_hand_daggers : public AllSpellScript
{
public:
    titan_main_hand_daggers() : AllSpellScript("titan_main_hand_daggers", { ALLSPELLHOOK_ON_SPELL_CHECK_CAST }) { }

    void OnSpellCheckCast(Spell* spell, bool /*strict*/, SpellCastResult& res) override
    {
        SpellInfo const* spellInfo = spell->GetSpellInfo();
        Player* player = spell->GetCaster() ? spell->GetCaster()->ToPlayer() : nullptr;
        if (res != SPELL_CAST_OK || !player || spell->IsTriggered()
            || spellInfo->EquippedItemClass != ITEM_CLASS_WEAPON
            || spellInfo->EquippedItemSubClassMask
                != ((1 << ITEM_SUBCLASS_WEAPON_DAGGER) | (1 << ITEM_SUBCLASS_WEAPON_FIST)))
            return;
        Item* weapon = player->GetUseableItemByPos(INVENTORY_SLOT_BAG_0, EQUIPMENT_SLOT_MAINHAND);
        if (!weapon || !weapon->IsFitToSpellRequirements(spellInfo))
            res = SPELL_FAILED_EQUIPPED_ITEM_CLASS;
    }
};

void AddSC_hero_resources()
{
    RegisterSpellScript(spell_titan_fel_armor_healing);
    new titan_effect_modifier_refresh();
    RegisterSpellScript(spell_titan_focused_rage);
    RegisterSpellScript(spell_titan_deep_wounds_single_target);
    new titan_hero_item_armor();
    new hero_resources();
    new hero_emberforged();
    new titan_runic_power_to_rage();
    new hero_runes();
    new titan_dk_low_level();
    new titan_hero_damage_tuning();
    new titan_hero_low_level_buffs();
    new titan_main_hand_daggers();
    new titan_tank_mitigation();
    new titan_hero_low_level_spells();
    new titan_hero_racials();
}
