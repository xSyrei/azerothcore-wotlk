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


#include "CombatManager.h"
#include "PassiveAI.h"
#include "DBCStores.h"
#include "ObjectMgr.h"
#include "Player.h"
#include "ScriptMgr.h"
#include "ScriptedCreature.h"
#include "Chat.h"
#include "CommandScript.h"
#include "GameObject.h"
#include "Map.h"
#include <cmath>
#include <list>
#include <unordered_map>
#include <unordered_set>

// The starting areas (titan_starter_zones.sql): their training dummy, a mount from level 1, and every flight point
// the player's faction can use known from the start (taught at login: the taxi mask is saved with the character).
//
// The training dummy (910130, data/sql/db-world/titan_starter_zones.sql): as the core's
// npc_training_dummy (never damaged, so the hits still show; combat with an attacker ends 5 sec after their last
// hit), and at the level of whoever engages it (with that level's armor), so a level 1 Hero's swings land as on a
// creature of their own level.
struct npc_titan_training_dummy : NullCreatureAI
{
    npc_titan_training_dummy(Creature* creature) : NullCreatureAI(creature) { }

    void JustEnteredCombat(Unit* who) override
    {
        _combatTimer[who->GetGUID()] = 5s;
        if (Unit* attacker = who->GetCharmerOrOwnerOrSelf())
            if (attacker->GetLevel() != me->GetLevel())
            {
                // That level's armor too (as a scaled dungeon creature's, dungeon_scaling.cpp's Rescale): a
                // physical hit lands on the dummy as on the Firepit's bosses at the Hero's level.
                me->SetLevel(attacker->GetLevel());
                CreatureTemplate const* info = me->GetCreatureTemplate();
                if (CreatureBaseStats const* stats = sObjectMgr->GetCreatureBaseStats(me->GetLevel(), info->unit_class))
                    me->SetStatFlatModifier(UNIT_MOD_ARMOR, BASE_VALUE, stats->GenerateArmor(info));
                me->UpdateArmor();
            }
    }

    void DamageTaken(Unit* attacker, uint32& damage, DamageEffectType damageType, SpellSchoolMask) override
    {
        damage = 0;
        if (!attacker || damageType == DOT)
            return;
        _combatTimer[attacker->GetGUID()] = 5s;
        if (Unit* owner = attacker->GetCharmerOrOwner())
            if (me->GetCombatManager().IsInCombatWith(owner))
                _combatTimer[owner->GetGUID()] = 5s;
    }

    void UpdateAI(uint32 diff) override
    {
        for (auto itr = _combatTimer.begin(); itr != _combatTimer.end();)
        {
            itr->second -= Milliseconds(diff);
            if (itr->second <= 0s)
            {
                auto const& pveRefs = me->GetCombatManager().GetPvECombatRefs();
                auto it = pveRefs.find(itr->first);
                if (it != pveRefs.end())
                    it->second->EndCombat();
                itr = _combatTimer.erase(itr);
            }
            else
                ++itr;
        }
    }

private:
    std::unordered_map<ObjectGuid, Milliseconds> _combatTimer;
};

// The healing dummy (910992 one, 910993 a group of four; the training grounds, .trainingground): friendly to all, it
// keeps losing health for a healer to mend. Its size follows whoever heals it (their own maximum health, twice it for
// the lone one, a tank's), so a heal does as much to it at level 10 as at 60. The lone one bleeds steadily and takes
// a heavy hit every 12 sec; the group's four lose health in uneven bursts. Never below 10%.
struct npc_titan_healing_dummy : NullCreatureAI
{
    npc_titan_healing_dummy(Creature* creature) : NullCreatureAI(creature) { }

    static constexpr uint32 LONE = 910992;
    static constexpr float FLOOR_PCT = 10.0f;

    bool Lone() const { return me->GetEntry() == LONE; }

    void InitializeAI() override
    {
        me->SetRegeneratingHealth(false);
        me->SetHealth(me->CountPctFromMaxHealth(50));
    }

    void HealReceived(Unit* healer, uint32& /*heal*/) override
    {
        Unit* owner = healer ? healer->GetCharmerOrOwnerOrSelf() : nullptr;
        Player* player = owner ? owner->ToPlayer() : nullptr;
        if (!player)
            return;
        uint32 size = player->GetMaxHealth() * (Lone() ? 2 : 1);
        if (!size || size == me->GetMaxHealth())
            return;
        float pct = me->GetHealthPct();
        if (player->GetLevel() != me->GetLevel())
            me->SetLevel(player->GetLevel());
        me->SetCreateHealth(size);
        me->SetMaxHealth(size);
        me->SetHealth(std::max<uint32>(1, uint32(size * pct / 100.0f)));
    }

    void UpdateAI(uint32 diff) override
    {
        _tick += diff;
        if (_tick < 1000)
            return;
        _tick -= 1000;
        float loss = Lone() ? 3.0f : float(urand(0, 5));
        if (Lone() && ++_beats >= 12)
        {
            _beats = 0;
            loss += 20.0f;
        }
        uint32 floor = me->CountPctFromMaxHealth(FLOOR_PCT);
        uint32 health = me->GetHealth();
        if (health <= floor)
            return;
        uint32 cut = me->CountPctFromMaxHealth(loss);
        me->SetHealth(health > floor + cut ? health - cut : floor);
    }

private:
    uint32 _tick = 0;
    uint32 _beats = 0;
};

// A mount from level 1: Apprentice Riding and the race's first mount (its trainer's), taught at login (and again a
// few seconds in, after the Hero's own login has settled their spells) and at every level change (a prestige takes
// every spell away and sets the level to 1) while the player lacks them; and every flight point of their faction.
class titan_starter_mount : public PlayerScript
{
public:
    titan_starter_mount() : PlayerScript("titan_starter_mount", { PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LEVEL_CHANGED }) { }

    static constexpr uint32 APPRENTICE_RIDING = 33388;

    static uint32 RaceMount(uint8 race)
    {
        switch (race)
        {
            case RACE_HUMAN:         return 458;        // Brown Horse
            case RACE_ORC:           return 580;        // Timber Wolf
            case RACE_DWARF:         return 6899;       // Brown Ram
            case RACE_NIGHTELF:      return 8394;       // Striped Frostsaber
            case RACE_UNDEAD_PLAYER: return 17464;      // Brown Skeletal Horse
            case RACE_TAUREN:        return 18990;      // Brown Kodo
            case RACE_GNOME:         return 10873;      // Red Mechanostrider
            case RACE_TROLL:         return 8395;       // Emerald Raptor
            case RACE_BLOODELF:      return 35020;      // Blue Hawkstrider
            case RACE_VOID_ELF:      return 35020;      // Blue Hawkstrider (retail's Void Elf rides a voidstrider)
            case RACE_DRAENEI:       return 34406;      // Brown Elekk
            default:                 return 458;
        }
    }

    static void Teach(Player* player)
    {
        if (!player->HasSpell(APPRENTICE_RIDING))
            player->learnSpell(APPRENTICE_RIDING);
        uint32 mount = RaceMount(player->getRace());
        if (!player->HasSpell(mount))
            player->learnSpell(mount);
    }

    void OnPlayerLogin(Player* player) override
    {
        Teach(player);
        ObjectGuid guid = player->GetGUID();
        player->m_Events.AddEventAtOffset([player, guid]()
        {
            if (player->IsInWorld() && player->GetGUID() == guid)
                Teach(player);
        }, 3s);

        // Every flight point with a mount for the player's faction (theirs and the neutral ones).
        uint8 side = player->GetTeamId() == TEAM_ALLIANCE ? 1 : 0;
        for (uint32 i = 0; i < sTaxiNodesStore.GetNumRows(); ++i)
            if (TaxiNodesEntry const* node = sTaxiNodesStore.LookupEntry(i))
                if (node->MountCreatureID[side])
                    player->m_taxi.SetTaximaskNode(node->ID);
    }

    void OnPlayerLevelChanged(Player* player, uint8 /*oldLevel*/) override
    {
        Teach(player);
    }
};

// Every training dummy (ours and the game's: their script the core's npc_training_dummy or ours) stays where it
// was placed. Knockback immunity (flags_extra) misses what moves it otherwise: grips, pulls, jumps and the runes'
// scripted pulls. Moved more than a yard from its spawn, it is put back at once (and a dummy moved before this
// returns as soon as it is next updated).
class titan_training_dummy_anchor : public AllCreatureScript
{
public:
    titan_training_dummy_anchor() : AllCreatureScript("titan_training_dummy_anchor") { }

    void OnAllCreatureUpdate(Creature* creature, uint32 /*diff*/) override
    {
        static std::unordered_set<uint32> const dummies = []
        {
            std::unordered_set<uint32> entries;
            for (auto const& [entry, info] : *sObjectMgr->GetCreatureTemplates())
            {
                std::string const& script = sObjectMgr->GetScriptName(info.ScriptID);
                if (script == "npc_training_dummy" || script == "npc_titan_training_dummy"
                    || script == "npc_titan_healing_dummy")
                    entries.insert(entry);
            }
            return entries;
        }();
        if (!dummies.contains(creature->GetEntry()) || !creature->IsAlive())
            return;
        Position const& home = creature->GetHomePosition();
        if (creature->GetExactDist(&home) <= 1.0f)
            return;
        creature->GetMotionMaster()->Clear();
        creature->StopMoving();
        creature->NearTeleportTo(home.GetPositionX(), home.GetPositionY(), home.GetPositionZ(), home.GetOrientation());
    }
};

// The training grounds (.trainingground [spacing]): four stations laid out around the GM, saved as spawns. Ahead, a
// lone Training Dummy (left) and a cleave pack of four (right); behind, a lone Healing Dummy (left) and a group of
// four (right). Stations stand `spacing` yards apart (30 by default, wider than any cleave or rune blast), so no one
// hits a neighbour's dummies. Each faces the middle and stands on the ground. Run again to move it (the old layout
// within 100 yd goes first); .trainingground remove takes it away.
//
// Dressed as a Stormwind drill yard (gameobjects 911850 on, titan_starter_zones.sql): each station stands in a glowing
// runic circle with a bright rim (the client patch's Firepit decals: gold for single target, red for the cleave pack,
// green for healing), a banner behind it (a warrior's for damage, a holy one for healing) between two braziers, and
// its props at its sides (weapon racks, an archery target, hay; first aid crates and benches for the healers). In the
// middle, a Stormwind rug under a griffon banner; between the stations, four lampposts light the yard at night.
class titan_training_grounds_commands : public CommandScript
{
public:
    titan_training_grounds_commands() : CommandScript("titan_training_grounds_commands") { }

    static constexpr uint32 LONE_DUMMY = 910990, PACK_DUMMY = 910991, LONE_HEAL = 910992, GROUP_HEAL = 910993;
    static constexpr float PACK_RADIUS = 2.5f, CLEAR_RANGE = 100.0f;

    // The decoration (titan_starter_zones.sql): circles and rims in two sizes (the lone station's, the pack's).
    enum Decor : uint32
    {
        GOLD_CIRCLE = 911850, GOLD_RIM, RED_CIRCLE, RED_RIM, GREEN_CIRCLE_SMALL, GREEN_RIM_SMALL, GREEN_CIRCLE,
        GREEN_RIM, BRAZIER, WARRIOR_BANNER, HOLY_BANNER, WEAPON_RACK, ARCHERY_TARGET, FIRST_AID, LAMPPOST,
        GRIFFON_BANNER, RUG, HAYSTACK, CRATE, BENCH,
        DECOR_FIRST = GOLD_CIRCLE, DECOR_LAST = BENCH,
    };
    static constexpr float LONE_SIZE = 4.0f, PACK_SIZE = 6.0f;   // the circles' radius (their templates' size)

    Acore::ChatCommands::ChatCommandTable GetCommands() const override
    {
        using namespace Acore::ChatCommands;
        static ChatCommandTable groundsTable =
        {
            { "remove", HandleRemove, SEC_GAMEMASTER, Console::No },
            { "", HandleBuild, SEC_GAMEMASTER, Console::No },
        };
        static ChatCommandTable commandTable =
        {
            { "trainingground", groundsTable },
            { "traininggrounds", groundsTable },
        };
        return commandTable;
    }

    static uint32 Clear(Player* gm)
    {
        std::list<Creature*> found;
        gm->GetCreatureListWithEntryInGrid(found, { LONE_DUMMY, PACK_DUMMY, LONE_HEAL, GROUP_HEAL }, CLEAR_RANGE);
        for (Creature* creature : found)
        {
            creature->CombatStop();
            creature->DeleteFromDB();
            creature->AddObjectToRemoveList();
        }
        std::vector<uint32> decor;
        for (uint32 entry = DECOR_FIRST; entry <= DECOR_LAST; ++entry)
            decor.push_back(entry);
        std::list<GameObject*> objects;
        gm->GetGameObjectListWithEntryInGrid(objects, decor, CLEAR_RANGE);
        for (GameObject* object : objects)
        {
            object->SetRespawnTime(0);
            object->Delete();
            object->DeleteFromDB();
        }
        return uint32(found.size() + objects.size());
    }

    // A point `forward` yards ahead of the GM and `left` yards to their left, on the ground.
    static Position Spot(Player* gm, float forward, float left)
    {
        float o = gm->GetOrientation();
        float x = gm->GetPositionX() + forward * std::cos(o) - left * std::sin(o);
        float y = gm->GetPositionY() + forward * std::sin(o) + left * std::cos(o);
        float z = gm->GetMap()->GetHeight(gm->GetPhaseMask(), x, y, gm->GetPositionZ() + 10.0f, true, 50.0f);
        if (z <= INVALID_HEIGHT)
            z = gm->GetPositionZ();
        return Position(x, y, z);
    }

    // A decoration at (forward, left) facing the point (faceForward, faceLeft), saved as a spawn.
    static bool PlaceObject(Player* gm, uint32 entry, float forward, float left, float faceForward, float faceLeft)
    {
        GameObjectTemplate const* info = sObjectMgr->GetGameObjectTemplate(entry);
        if (!info || (info->displayId && !sGameObjectDisplayInfoStore.LookupEntry(info->displayId)))
            return false;
        Map* map = gm->GetMap();
        Position at = Spot(gm, forward, left);
        Position face = Spot(gm, faceForward, faceLeft);
        float o = Position::NormalizeOrientation(std::atan2(face.GetPositionY() - at.GetPositionY(),
            face.GetPositionX() - at.GetPositionX()));
        GameObject* object = new GameObject();
        G3D::Quat rotation = G3D::Quat::fromAxisAngleRotation(G3D::Vector3::unitZ(), o);
        if (!object->Create(map->GenerateLowGuid<HighGuid::GameObject>(), entry, map, gm->GetPhaseMaskForSpawn(),
                at.GetPositionX(), at.GetPositionY(), at.GetPositionZ(), o, rotation, 0, GO_STATE_READY))
        {
            delete object;
            return false;
        }
        object->SaveToDB(map->GetId(), (1 << map->GetSpawnMode()), gm->GetPhaseMaskForSpawn());
        ObjectGuid::LowType spawnId = object->GetSpawnId();
        delete object;
        object = new GameObject();
        if (!object->LoadGameObjectFromDB(spawnId, map, true))
        {
            delete object;
            return false;
        }
        sObjectMgr->AddGameobjectToGrid(spawnId, sObjectMgr->GetGameObjectData(spawnId));
        return true;
    }

    // A station's dressing, its middle at (f, l): the circle and rim under it, then around its outer half (away from
    // the yard's middle) the banner, two braziers and its two side props, all at `reach` yards (past the circle).
    static uint32 Dress(Player* gm, float f, float l, uint32 circle, uint32 rim, uint32 banner, uint32 sideA,
        uint32 sideB, float radius)
    {
        uint32 placed = 0;
        auto put = [&](uint32 entry, float angle, float reach, bool faceStation)
        {
            // The outer direction (from the yard's middle through the station), turned by `angle`.
            float out = std::atan2(l, f) + angle;
            float pf = f + reach * std::cos(out), pl = l + reach * std::sin(out);
            placed += PlaceObject(gm, entry, pf, pl, faceStation ? f : 0.0f, faceStation ? l : 0.0f) ? 1 : 0;
        };
        put(circle, 0.0f, 0.0f, false);
        put(rim, 0.0f, 0.0f, false);
        put(banner, 0.0f, radius + 2.5f, false);
        put(BRAZIER, float(M_PI) / 3.0f, radius + 1.5f, true);
        put(BRAZIER, -float(M_PI) / 3.0f, radius + 1.5f, true);
        put(sideA, float(M_PI) * 0.55f, radius + 2.5f, true);
        put(sideB, -float(M_PI) * 0.55f, radius + 2.5f, true);
        return placed;
    }

    static uint32 DressYard(Player* gm, float half)
    {
        uint32 placed = 0;
        placed += Dress(gm, half, half, GOLD_CIRCLE, GOLD_RIM, WARRIOR_BANNER, WEAPON_RACK, ARCHERY_TARGET,
            LONE_SIZE);
        placed += Dress(gm, half, -half, RED_CIRCLE, RED_RIM, WARRIOR_BANNER, HAYSTACK, WEAPON_RACK, PACK_SIZE);
        placed += Dress(gm, -half, half, GREEN_CIRCLE_SMALL, GREEN_RIM_SMALL, HOLY_BANNER, FIRST_AID, BENCH,
            LONE_SIZE);
        placed += Dress(gm, -half, -half, GREEN_CIRCLE, GREEN_RIM, HOLY_BANNER, BENCH, FIRST_AID, PACK_SIZE);
        // The middle: a rug under the griffon banner, a crate by it; the lampposts between the stations.
        placed += PlaceObject(gm, RUG, 0.0f, 0.0f, 1.0f, 0.0f) ? 1 : 0;
        placed += PlaceObject(gm, GRIFFON_BANNER, 0.0f, 0.0f, 1.0f, 0.0f) ? 1 : 0;
        placed += PlaceObject(gm, CRATE, 1.5f, 2.0f, 0.0f, 0.0f) ? 1 : 0;
        static float const SIDES[4][2] = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } };
        for (auto const& side : SIDES)
            placed += PlaceObject(gm, LAMPPOST, side[0] * half, side[1] * half, 0.0f, 0.0f) ? 1 : 0;
        return placed;
    }

    // A spawn `forward` yards ahead of the GM and `left` yards to their left, on the ground, facing the middle.
    static bool Place(Player* gm, uint32 entry, float forward, float left)
    {
        Map* map = gm->GetMap();
        Position at = Spot(gm, forward, left);
        float x = at.GetPositionX(), y = at.GetPositionY(), z = at.GetPositionZ();
        float facing = Position::NormalizeOrientation(std::atan2(gm->GetPositionY() - y, gm->GetPositionX() - x));

        Creature* creature = new Creature();
        if (!creature->Create(map->GenerateLowGuid<HighGuid::Unit>(), map, gm->GetPhaseMaskForSpawn(), entry, 0, x, y,
                z, facing))
        {
            delete creature;
            return false;
        }
        creature->SaveToDB(map->GetId(), (1 << map->GetSpawnMode()), gm->GetPhaseMaskForSpawn());
        ObjectGuid::LowType spawnId = creature->GetSpawnId();
        creature->CleanupsBeforeDelete();
        delete creature;
        creature = new Creature();
        if (!creature->LoadCreatureFromDB(spawnId, map, true, true))
        {
            delete creature;
            return false;
        }
        sObjectMgr->AddCreatureToGrid(spawnId, sObjectMgr->GetCreatureData(spawnId));
        return true;
    }

    // Four in a diamond around a station's middle, PACK_RADIUS yards out: all inside one cleave.
    static uint32 PlacePack(Player* gm, uint32 entry, float forward, float left)
    {
        static float const OFFSETS[4][2] = { { 1, 0 }, { 0, 1 }, { -1, 0 }, { 0, -1 } };
        uint32 placed = 0;
        for (auto const& offset : OFFSETS)
            placed += Place(gm, entry, forward + offset[0] * PACK_RADIUS, left + offset[1] * PACK_RADIUS) ? 1 : 0;
        return placed;
    }

    static bool HandleBuild(ChatHandler* handler, Optional<float> spacing)
    {
        Player* gm = handler->GetSession()->GetPlayer();
        if (gm->GetTransport())
        {
            handler->SendErrorMessage("Step off the transport first.");
            return false;
        }
        float half = std::clamp(spacing.value_or(30.0f), 15.0f, 80.0f) / 2.0f;
        uint32 removed = Clear(gm);
        uint32 placed = (Place(gm, LONE_DUMMY, half, half) ? 1 : 0) + PlacePack(gm, PACK_DUMMY, half, -half)
            + (Place(gm, LONE_HEAL, -half, half) ? 1 : 0) + PlacePack(gm, GROUP_HEAL, -half, -half);
        uint32 dressed = DressYard(gm, half);
        handler->PSendSysMessage("Training grounds laid out around you: {} dummies and {} decorations placed ({} yd"
            " between stations), {} old pieces removed. Ahead: single target (left), cleave pack (right). Behind:"
            " single heal (left), group heal (right).", placed, dressed, uint32(half * 2.0f), removed);
        return true;
    }

    static bool HandleRemove(ChatHandler* handler)
    {
        uint32 removed = Clear(handler->GetSession()->GetPlayer());
        handler->PSendSysMessage("Training grounds removed: {} pieces within {} yd.", removed, uint32(CLEAR_RANGE));
        return true;
    }
};

void AddSC_starter_zones()
{
    RegisterCreatureAI(npc_titan_training_dummy);
    RegisterCreatureAI(npc_titan_healing_dummy);
    new titan_training_grounds_commands();
    new titan_starter_mount();
    new titan_training_dummy_anchor();
}
