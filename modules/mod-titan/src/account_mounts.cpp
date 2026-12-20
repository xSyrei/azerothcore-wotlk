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

#include "Chat.h"
#include "DBCStores.h"
#include "CommandScript.h"
#include "DatabaseEnv.h"
#include "GameTime.h"
#include "Item.h"
#include "Mail.h"
#include "ObjectAccessor.h"
#include "Player.h"
#include "PlayerScript.h"
#include "ScriptMgr.h"
#include "SpellInfo.h"
#include "SpellMgr.h"
#include "StringFormat.h"
#include "WorldSession.h"
#include <string>

using namespace Acore::ChatCommands;

// Account-wide mounts and companion pets, and the founders' gift (db-auth titan_account_mounts.sql).
//
// - A mount any character learns (a learned spell with a Mounted aura: reins, class mounts, vendor and drop mounts)
//   or a companion pet (a spell summoning a minipet) is kept on the account (`titan_account_mounts`), and every
//   character of the account knows the account's mounts and pets from its next login. At login a character's own are
//   added first, so collections made before this merge. Riding still decides what a character can ride. The
//   Collections window (src/collections.cpp) lists them.
// - The founders' gift: every account created before release gets Reins of the Swift Phantom Stalker in the mailbox
//   of the first of its characters to log in (once an account, `titan_founder_gifts`). An account that already knows
//   the Stalker is marked as given without a mail. Release is the moment a GM runs `.founders close`
//   (`titan_settings` 'release'); until then every account counts. `.founders` alone tells where it stands.
namespace AccountMounts
{
    constexpr uint32 ITEM_PHANTOM_STALKER_REINS = 910030;
    constexpr uint32 SPELL_PHANTOM_STALKER = 90620;
    constexpr uint32 NPC_KEEPER_OF_THE_EMBER = 910100;

    bool teaching = false;                              // the account's mounts being taught: not new to the account

    bool IsMount(uint32 spellId)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        return info && !info->IsPassive() && info->HasAura(SPELL_AURA_MOUNTED);
    }

    // A companion pet: a spell summoning a minipet (SummonProperties type 5).
    bool IsCompanion(uint32 spellId)
    {
        SpellInfo const* info = sSpellMgr->GetSpellInfo(spellId);
        if (!info)
            return false;
        for (SpellEffectInfo const& effect : info->GetEffects())
            if (effect.Effect == SPELL_EFFECT_SUMMON)
                if (SummonPropertiesEntry const* props = sSummonPropertiesStore.LookupEntry(effect.MiscValueB))
                    if (props->Type == SUMMON_TYPE_MINIPET)
                        return true;
        return false;
    }

    // What the account keeps: mounts and companion pets.
    bool IsKept(uint32 spellId)
    {
        return IsMount(spellId) || IsCompanion(spellId);
    }

    void Keep(uint32 accountId, std::string const& values)
    {
        if (!values.empty())
            LoginDatabase.Execute(Acore::StringFormat("INSERT IGNORE INTO `titan_account_mounts` (`account_id`, "
                "`spell`) VALUES {}", values));
    }

    void MailGift(Player* player)
    {
        Item* reins = Item::CreateItem(ITEM_PHANTOM_STALKER_REINS, 1, player);
        if (!reins)
            return;
        CharacterDatabaseTransaction trans = CharacterDatabase.BeginTransaction();
        reins->SaveToDB(trans);
        MailDraft("A gift for our founders", "You were with us before the forge was lit. Thank you.\n\nThe Swift "
            "Phantom Stalker is yours, and every character of your account will know it once it is learned.")
            .AddItem(reins)
            .SendMailTo(trans, player, MailSender(MAIL_CREATURE, NPC_KEEPER_OF_THE_EMBER), MAIL_CHECK_MASK_COPIED);
        CharacterDatabase.CommitTransaction(trans);
        ChatHandler(player->GetSession()).SendSysMessage("A founder's gift waits in your mailbox: Reins of the Swift "
            "Phantom Stalker.");
    }

    void Gift(Player* player, uint32 accountId, bool known)
    {
        ObjectGuid guid = player->GetGUID();
        player->GetSession()->GetQueryProcessor().AddCallback(LoginDatabase.AsyncQuery(Acore::StringFormat(
            "SELECT UNIX_TIMESTAMP(a.`joindate`), (SELECT `value` FROM `titan_settings` WHERE `name` = 'release'), "
            "(SELECT COUNT(*) FROM `titan_founder_gifts` g WHERE g.`account_id` = a.`id`) FROM `account` a "
            "WHERE a.`id` = {}", accountId))
            .WithCallback([guid, accountId, known](QueryResult result)
        {
            if (!result)
                return;
            Field* fields = result->Fetch();
            uint64 joined = fields[0].Get<uint64>();
            bool open = fields[1].IsNull() || joined < fields[1].Get<uint64>();
            if (!open || fields[2].Get<uint64>())
                return;
            Player* player = ObjectAccessor::FindPlayer(guid);
            if (!player)
                return;
            bool has = known || player->HasSpell(SPELL_PHANTOM_STALKER);
            LoginDatabase.Execute(Acore::StringFormat("INSERT IGNORE INTO `titan_founder_gifts` (`account_id`, "
                "`character_guid`, `mailed`) VALUES ({}, {}, {})", accountId, player->GetGUID().GetCounter(),
                has ? 0 : 1));
            if (!has)
                MailGift(player);
        }));
    }

    void Login(Player* player)
    {
        uint32 accountId = player->GetSession()->GetAccountId();
        std::string values;
        for (auto const& [spellId, spell] : player->GetSpellMap())
            if (spell->State != PLAYERSPELL_REMOVED && IsKept(spellId))
                values += Acore::StringFormat("{}({}, {})", values.empty() ? "" : ", ", accountId, spellId);
        Keep(accountId, values);

        ObjectGuid guid = player->GetGUID();
        player->GetSession()->GetQueryProcessor().AddCallback(LoginDatabase.AsyncQuery(Acore::StringFormat(
            "SELECT `spell` FROM `titan_account_mounts` WHERE `account_id` = {}", accountId))
            .WithCallback([guid, accountId](QueryResult result)
        {
            Player* player = ObjectAccessor::FindPlayer(guid);
            if (!player)
                return;
            bool known = false;
            uint32 taught = 0;
            if (result)
            {
                teaching = true;
                do
                {
                    uint32 spellId = result->Fetch()[0].Get<uint32>();
                    known = known || spellId == SPELL_PHANTOM_STALKER;
                    if (player->HasSpell(spellId) || !IsKept(spellId))
                        continue;
                    player->learnSpell(spellId);
                    taught += player->HasSpell(spellId) ? 1 : 0;
                } while (result->NextRow());
                teaching = false;
            }
            if (taught)
                ChatHandler(player->GetSession()).PSendSysMessage("{} {} from your other characters joined your "
                    "collection.", taught, taught == 1 ? "mount or pet" : "mounts and pets");
            Gift(player, accountId, known);
        }));
    }
}

class titan_account_mounts : public PlayerScript
{
public:
    titan_account_mounts() : PlayerScript("titan_account_mounts", {
        PLAYERHOOK_ON_LOGIN,
        PLAYERHOOK_ON_LEARN_SPELL
    }) { }

    void OnPlayerLogin(Player* player) override
    {
        AccountMounts::Login(player);
    }

    void OnPlayerLearnSpell(Player* player, uint32 spellId) override
    {
        if (AccountMounts::teaching || !AccountMounts::IsKept(spellId))
            return;
        uint32 accountId = player->GetSession()->GetAccountId();
        AccountMounts::Keep(accountId, Acore::StringFormat("({}, {})", accountId, spellId));
    }
};

// .founders: whether the founders' gift is still open (and how many accounts got it); .founders close: release, from
// now on new accounts are not founders (once; undone only in the database, `titan_settings`).
class titan_founders_commandscript : public CommandScript
{
public:
    titan_founders_commandscript() : CommandScript("titan_founders_commandscript") { }

    ChatCommandTable GetCommands() const override
    {
        static ChatCommandTable commandTable =
        {
            { "founders", HandleFounders, SEC_ADMINISTRATOR, Console::Yes },
        };
        return commandTable;
    }

    static bool HandleFounders(ChatHandler* handler, Optional<std::string> action)
    {
        QueryResult release = LoginDatabase.Query("SELECT `value` FROM `titan_settings` WHERE `name` = 'release'");
        QueryResult given = LoginDatabase.Query("SELECT COUNT(*), COALESCE(SUM(`mailed`), 0) FROM "
            "`titan_founder_gifts`");
        uint64 accounts = given ? given->Fetch()[0].Get<uint64>() : 0;
        uint64 mailed = given ? given->Fetch()[1].Get<uint64>() : 0;

        if (!action)
        {
            if (release)
                handler->PSendSysMessage("Founders' gift: closed at release ({}). Accounts created before then get "
                    "it at their next login.", Acore::Time::TimeToHumanReadable(Seconds(release->Fetch()[0]
                    .Get<uint64>())));
            else
                handler->SendSysMessage("Founders' gift: open, every account gets it. Run .founders close at "
                    "release.");
            handler->PSendSysMessage("{} accounts handled so far, {} reins mailed.", accounts, mailed);
            return true;
        }
        if (*action != "close")
        {
            handler->SendErrorMessage("Use .founders, or .founders close at release.", false);
            return false;
        }
        if (release)
        {
            handler->SendErrorMessage("The founders' gift is already closed.", false);
            return false;
        }
        uint64 now = uint64(GameTime::GetGameTime().count());
        LoginDatabase.DirectExecute(Acore::StringFormat("INSERT IGNORE INTO `titan_settings` (`name`, `value`) "
            "VALUES ('release', {})", now));
        handler->PSendSysMessage("Founders' gift closed: accounts created from now on are not founders. Accounts "
            "created before ({}) still get it at their next login.", Acore::Time::TimeToHumanReadable(Seconds(now)));
        return true;
    }
};

void AddSC_account_mounts()
{
    new titan_account_mounts();
    new titan_founders_commandscript();
}
