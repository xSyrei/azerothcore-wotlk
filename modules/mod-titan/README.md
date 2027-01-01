# mod-titan

Project Emberforge custom content for AzerothCore.

## Classless Hero
Every character is created as the **Hero**: the hidden base class (Paladin, ID 2) renamed on the
client. `data/sql/db-world/hero_class.sql` opens it to all 11 races (the Void Elf's rows are
`titan_void_elf.sql`'s), `hero_outfit.sql` gives every Hero the Paladin starting outfit (the one the client's creation
preview shows) plus a Recruit's Tunic for the chest, and `CharacterCreating.Disabled.ClassMask = 1533` in
`worldserver.conf` blocks every other class (GM accounts can still create any class for testing).
The matching client patch is built with `client-patch/` (see its README).

**Starting areas.** Every Alliance Hero (Human, Dwarf, Night Elf, Gnome, Void Elf, Draenei) starts in **Northshire
Valley** at the Human's start point, every Horde Hero (Orc, Undead, Tauren, Troll, Blood Elf) in the **Valley of
Trials** at the Orc's (`playercreateinfo`, `hero_class.sql`; the hearthstone's first home and a prestige's trip home
read the same rows; characters made before keep their homes). Another class (a GM's test character) still starts in
its race's own zone. Both quest chains are the whole faction's already: Northshire's quests take every Alliance race
(the Void Elf through the Human's race bit), the Valley's every Horde race. The class letters stay as they were (a
Hero is a Paladin to them): Marshal McBride's Consecrated Letter goes to Human and Void Elf Heroes only, and the
Valley has no Paladin letter. The race's intro cinematic still shows its own homeland (`SkipCinematics = 2` in
`worldserver.conf` turns them off). Sunstrider Isle's chain, stock the Blood Elf's alone, takes every Horde race
(`titan_sunstrider_quests.sql`) but Thirst Unending (8346), which needs Arcane Torrent.
**Portals** (`src/starter_zones.cpp`, `go_titan_start_portal`; `data/sql/db-world/titan_start_portals.sql`,
gameobjects 911820-911827, spawns 9118200-9118211): a row of three in each hub leads to the faction's other starting
areas, each arriving at that race's own start point, and one in each of those leads back. A click takes the Hero
through (usable mounted; never in combat or dead; only the Hero's own faction's portals, a GM in GM mode any). Each
wears the mage portal of the capital it leads toward; the way back wears Stormwind's or Orgrimmar's.

| Portal | Stands in | Position (map: x, y, z, facing) |
| --- | --- | --- |
| Portal to Shadowglen (911821) | Northshire Valley, left | 0: -8937.07, -114.69, 82.47, 4.0861 |
| Portal to Coldridge Valley (911820) | Northshire Valley, middle | 0: -8932.20, -119.56, 82.02, 3.7713 |
| Portal to Ammen Vale (911822) | Northshire Valley, right | 0: -8929.08, -125.69, 81.85, 3.4567 |
| Portal to Northshire Valley (911823) | Coldridge Valley | 0: -6246.00, 338.00, 382.75, 5.3964 |
| Portal to Northshire Valley (911823) | Shadowglen | 1: 10318.50, 840.50, 1326.63, 3.9819 |
| Portal to Northshire Valley (911823) | Ammen Vale | 530: -3957.50, -13938.00, 101.15, 2.1177 |
| Portal to Deathknell (911824) | Valley of Trials, left | 1: -592.20, -4242.10, 38.96, 3.4904 |
| Portal to Camp Narache (911825) | Valley of Trials, middle | 1: -590.50, -4251.70, 38.96, 3.1405 |
| Portal to Sunstrider Isle (911826) | Valley of Trials, right | 1: -592.20, -4261.20, 38.96, 2.7942 |
| Portal to the Valley of Trials (911827) | Deathknell | 0: 1670.00, 1668.00, 120.72, 0.9938 |
| Portal to the Valley of Trials (911827) | Camp Narache | 1: -2919.50, -248.50, 53.30, 4.9122 |
| Portal to the Valley of Trials (911827) | Sunstrider Isle | 530: 10344.00, -6362.00, 33.87, 0.6993 |

Northshire's row is an arc 22 yd north-west of the start point, behind Silas Darkmoon and the Keeper of the Ember:
north of the drill yard and left of the path to the abbey's steps. The Valley's is an arc 28 yd north of the start,
beyond the training dummies and the campfire. Each faces the start point; the way back stands 7-12 yd beside or
behind each start point (Deathknell's in the crypt's hall, on the left as one rises), facing it. **To move one in
game**, as a GM: `.gobject near` beside it gives its guid (9118200-9118211, the table's order); stand where it
should be and `.gobject move <guid>` (it comes to your feet, keeping its facing), face the way it should face and
`.gobject turn <guid>`. The new spot is saved to the database, but `titan_start_portals.sql` puts it back the next
time the file runs: copy the new position (`.gps` where you stood, or the `gameobject` row) into the file's rows,
with the rotation's `rotation2` = sin(facing / 2) and `rotation3` = cos(facing / 2). A destination is the script's
`DESTINATIONS` table.

Heroes use **every class resource**: mana, rage, energy and runes, with combo points
on any target. `src/hero_resources.cpp` turns these on through AzerothCore's classless hooks
(`OnPlayerHasActivePowerType`, and `OnPlayerIsClass` for ability mechanics only). Starting zone
and stats still follow the real base class. The `Emberforge_Resources` addon (in
`client-patch/AddOns/`) shows the extra bars in game and colors Heroes ember orange. A talent's glyph is part of the
talent (`src/talent_glyphs.cpp`: its effect, a hidden passive, rides on a Hero who knows any rank; the tooltip says so,
`patch_spells.bake_talent_glyphs`): a Hero, a Paladin to the game, could inscribe no other class's glyphs. With ElvUI (which hides the
player frame they hang from) its `ElvUI.lua` shows them, ElvUI-styled, under ElvUF_Player on a mover ("Hero
Resources"), and lights ElvUI's target combo bar with the Hero's combo points (its Rogue/Druid check overridden).

**Every ability its own cooldown.** Blizzard reused cooldown categories across classes (no class knew another's
spells), so a Hero's Fire Blast, Icy Touch, Mind Blast or Exorcism locked the three shocks, Mortal Strike locked
Mangle, Lay on Hands locked Power Word: Shield for 20 minutes. Every category with a category cooldown that holds more
than one player ability is split: each ability (a name within a spell family, every rank of it) has a category of its
own from 4000 on, with the cooldown it had (93 abilities, 565 spells; the shocks, Judgements and Recklessness /
Retaliation / Shield Wall too). The utility groups stay shared (`KEPT`): stances, aspects, presences, tracking,
interrupts, taunts, stuns and crowd control, stealth, sprints, disarms, rituals, Feral Charge's two forms, the pets'
taunts. `client-patch/cooldown_groups.py` works it out from the client's data (run by `patch_spells.py`, which moves
the spells in Spell.dbc and writes SpellCategory.dbc); with `--sql` it writes the server's copy: `src/cooldown_groups.h`
(applied as the spells load, `hero_resources.cpp` `MoveCooldownCategory`) and `titan_cooldown_groups.sql`
(`spellcategory_dbc`, the categories the server must know).

The client shows its own **totem bar** (the multi-cast bar) to Shamans only, so `Emberforge_Resources`' `Totems.lua`
draws one for a Hero who knows Call of the Elements, the Ancestors or the Spirits: the Call, its four totems (Earth,
Fire, Water, Air; left-click drops it, right-click chooses it out of combat, an empty one is the element's best),
arrows to the other Calls (each keeps its own four) and Totemic Recall; shift-drag moves it. `src/totem_bar.cpp`
(prefix `EFTB`: `LIST`, `SET,<slot>,<spell>`) sends the Calls known, the best rank of every totem by element (the
multi-cast attribute and its summon slot) and the 12 slots, and keeps a choice where the Calls read it: the multi-cast
action buttons 132-143 (`Spell::EffectCastButtons`, below). Test offline: `cd AddOns/tests && lua5.1 totems_test.lua`.

The character window's **stat column** (`Emberforge_Resources`' `StatPanel.lua`) says where each stat's bonuses come
from. Opened (and as the Hero's auras change, once a second at most) it asks `src/stat_breakdown.cpp` (addon whispers
`EFST`), which counts every aura on the Hero that changes a stat the column shows, by its source: talents (a talent's
spell, or one a talent teaches), runes and Emberforge's own passives (90000 on), gear (Equip: spells, enchants, gems,
set bonuses), buffs (anything that wears off or that someone else cast), stances and forms, other passives (racials,
class passives). Percent bonuses add up within a source, damage taken and done multiply (as the core does), and attack
or spell power from a stat counts what that stat gives now. Each line's tooltip lists them under Blizzard's own;
Armor and Defense also show what armor takes off a level-matched creature's blow (65% at most), the physical and
spell damage taken by source, and what the tank rule (`titan_tank_mitigation`: past 15% at a third) leaves of it. Not
counted: talents that change one ability (spell modifiers) and bonuses the server adds in code (the Hero's own
attack power from Strength and Agility). Test offline: `cd AddOns/tests && lua5.1 statpanel_test.lua`.

Heroes **equip anything**: every weapon type (one- and two-handed, daggers, fist weapons, staves, polearms, bows, guns,
crossbows, thrown, wands), every armor type (cloth, leather, mail, plate, shields, and librams, idols, totems and sigils
in the relic slot), a weapon in each hand (Dual Wield) and a ranged weapon with ammo. `src/hero_equipment.cpp` teaches
the proficiencies and sets the weapon and armor skills at every login and level (the core drops the ones a Paladin
cannot have); `Emberforge_Resources` shows the ammo slot, which the character sheet hides for a Paladin. Fishing poles
still need the Fishing profession. Runes recharge on the server, but the client only shows a real Death Knight's
recharging, so `hero_runes` (`src/hero_resources.cpp`) sends a Hero's rune state while any is cooling down (every half
second, and at once when one is spent or ready) and each rune as it comes back. Death Knight abilities come from level 1
but hit like a level-55 class's, so below level 40 a Hero's Death Knight abilities deal a share of their damage
(`titan_dk_low_level`, same file): the spells (Icy Touch, Death Coil, Death and Decay) 15% at level 1, 25% at 10, 45% at
20, 70% at 30; the weapon strikes (Plague Strike, Blood Strike...) 35%, 50%, 70%, 85%; all from 40. The diseases (their
ticks are attack power's) and the heals stay whole. Unholy Presence's 0.5 sec off the global cooldown reaches the client
through the spell modifiers by family (below). Stances, presences and forms (every class's, Stealth and Shadowform too)
toggle off for a Hero, in or out of combat: casting one again while in it, or right-clicking its buff, has the Classless
addon ask the server to leave it (`CANCEL`, `classless.cpp`), since the client (a Paladin's) neither toggles another
class's forms nor lets a stance or presence go. Tuning by ability (`titan_hero_damage_tuning`, same file): Soul Cleave
deals 25% less, Blade Dance's strikes 15% less, every Feral Combat ability 25% more and every Rogue ability 30% more and
then 300% more on top (x4, `hero_tuning.h`; not a rune's own spell, and runes read a Rogue hit without it: `HitDamage`,
`RogueBoost`; the poisons 100% more, x2, since 2027-01-01: `RoguePoison`; the builders 50% more again, Hemorrhage out of
them since 2027-01-01), Rising Sun Kick 20% less, Demon's Bite and Chaos Strike 25% less, Death and Decay 15% less, Deep
Wounds' bleed 50% less, Holy Nova's damage and healing 50% less (2026-12-28, every rank, spell power's part too; the
client patch halves its tooltip's numbers: `hero_tuning`; its heal procs nothing, `SPELL_ATTR3_SUPPRESS_CASTER_PROCS`,
and Fireforged's direct-heal effects skip it) (Soul Cleave heals, for each enemy struck, half of 8% and 3% a combo point
of maximum health, never critically; Fel Rush dashes 15% farther and faster); Thunder Clap costs 10 Rage and the
Hearthstone cools down in 5 minutes (server and client patch: `hero_tuning`). Spell modifiers by family: the client
applies a spell modifier (talents' cost, cooldown, cast time, range cuts) only to its own class's spells, and a Hero is
a Paladin to it. The server sends every modifier the player has, totalled by class family, on opcode 0x51A whenever they
change (`Player::SendSpellModifiersByFamily`), and the Emberforge engine (`client-patch/engine/src/spellmods.cpp`)
replaces the client's lookup with one by the spell's own family: tooltips, buttons, the client's resource check and its
cooldowns show the talents. Talents made global on the server ("all means all") are not mirrored. Focused Rage cuts a
Hero's other classes' offensive Rage abilities too (Bear Form's, the Death Knight's, the Demon Hunter's) with real
modifiers of their families, so the client shows those (`hero_resources.cpp`, `spell_titan_focused_rage`). As a fallback
for clients without the engine, the server tells the client a cooldown once more just after a cast when a talent
shortened it (`Player.cpp`, `AddSpellAndCategoryCooldowns`). At first login a Hero also finds one of each weapon kind in
the bags: a Battleworn Claymore, two Shortswords and two Worn Daggers (all one-hand, to dual wield either), a Bent
Staff, a Worn Wooden Shield, a Worn Shortbow. Ammo comes by itself: with a bow, crossbow or gun, the arrows or bullets
of the Hero's level are put in the ammo slot (Rough, Sharp, Razor, Jagged and Wicked Arrows; Light, Heavy and Solid
Shot, Accurate Slugs, Impact Shot: levels 1, 10, 25, 40, 55) with a stack of them in the bags, at login, level-up, when
a ranged weapon goes on and every few seconds, and never run out (`InfiniteAmmo.Enabled`, docker-compose.yml; topped up
if it runs low). Other arrows and bullets are taken away. It is real ammo: the client checks the ammo slot before a shot
leaves (Requires No Ammo, Thori'dal's aura, only the server honors).

**No reagents**: class abilities need no reagents, tools or totems (Rune of Portals, Soul Shards, Ankh, a Fire
Totem...), on the server (`hero_resources.cpp`) and in the client patch (`patch_spells.py`, `drop_class_reagents`).
Professions keep theirs.

Every Hero wears four **Emberforged Satchels** (item 910020, 30 slots, `data/sql/db-world/titan_satchels.sql`): at
every login `src/hero_equipment.cpp` puts one in each empty bag slot, and replaces any other bag: its contents go
into the backpack and the satchels, and the old bag comes by mail from the Keeper of the Ember. A bag whose contents
do not fit stays until a later login. The client knows the item from `client-patch/patch_items.py`.

Every character (Hero or not) keeps its weapon skills, Defense and Unarmed at the cap for its
level: `src/max_skills.cpp` fills them at login and after every level up.

Nothing else comes from the base class (`data/sql/db-world/hero_cleanup.sql`):
- no starting class spells (the Paladin skill lines are removed) and no Paladin action buttons;
- Paladin trainers no longer train, and Paladin-only class quests are disabled;
- no talent points to spend: Wildcard grants talents (below).

## Wildcard
How a Hero progresses (`src/wildcard.cpp`): random, steered so a build takes shape (the decisions:
`.agents/plans/wildcard-pass/`).
- **Starting kit (levels 1-7)**: every Hero starts with 4 random abilities and two tomes in its
  bags (`data/sql/db-world/titan_tomes.sql`, `src/item_titan_tomes.cpp`), both usable any number of
  times through level 7:
  - **Titan Tome of Randomization** (910003) rerolls the 4 abilities;
  - **Titan Tome of Selection** (910004) clears them and opens the Classless window with 4 picks.
  At **level 8 the kit locks**: picks never spent are rolled at random and both tomes vanish.
- **From level 8 the level-up rolls alternate**: a random talent at 8, a random ability at 9, a
  talent at 10, an ability at 11, and so on. Abilities come from every class trainer's list (all 10
  classes; passives and hunter pet handling are left out); talents from any class's talent trees, each at its top
  rank (talents rolled at a lower rank before go to their top rank at login). Tier rules do not apply; a talent
  building on another (Eternal Reaping on Chaos Cleave) only comes once that one is known. Heroes have no talent points to spend in the UI. Characters that already had
  more than this keep them, and roll again once their level catches up.
- **Talent abilities are abilities** (`TALENT_ABILITIES`, and any talent among `LEVEL_ONE_ABILITIES`: Crusader
  Strike, Mutilate, Stormstrike; Mortal Strike, Shadowform, Mangle, Titan's Grip...): about
  130 talents are learned as abilities, rolled with the ability rolls from their tier's level (row 1: 10, row 11:
  60), never by a talent roll. They stay on their talent tree in the Classless window, lit when known. Ones rolled
  as talents before are kept, and their points no longer count, so another talent is owed.
- **Every ability by level 59**: one first learned past level 60 in the game (the Burning Crusade's and Wrath's:
  Obliterate at 61, Kill Shot at 71, Mirror Image at 80) comes at 40 plus its level past 60 (41-59), one at 60 at
  59 (60's roll is a capstone). Later ranks keep their levels. A talent's other spells come with its ability
  (Metamorphosis: Shadow Cleave), and faction pairs are one ability, the Hero's faction's (Bloodlust for the Horde,
  Heroism for the Alliance; Teleport: Shattrath).
- **Capstones at level 60** (`CAPSTONE_ABILITIES`, `CUSTOM_CAPSTONES`: Bladestorm, Divine Storm, Fel Barrage,
  Storm, Earth, and Fire...): rolled only by level 60's roll, which is a capstone of the Hero's role instead of a
  talent rank (Tank: Dancing Rune Weapon, Howling Blast, Hammer of the Righteous, Shockwave, Summon Gargoyle, Spirit
  Bomb; Healer: Wild Growth, Invoke Chi-Ji, Beacon of Light, Penance, Guardian Spirit, Riptide; Ranged and Melee:
  the rest, Howling Blast and Summon Gargoyle Melee's too). No other roll or pick gives one.
- **Rolls follow the role**: abilities are tagged by what they do (melee damage: Melee; magic damage, and a bow's or
  gun's: Ranged; heals and shields on others: Healer; taunts and threat: Tank; `ROLE_ABILITIES` by hand for forms,
  stances and scripted spells), and a level-up or kit roll only gives one suiting the Hero's role: Melee takes
  Melee, Ranged takes Ranged, Healer takes Healer and Ranged, Tank takes Tank and Melee. An ability whose data shows
  none of those takes a role from what it spends and whose it is (`FallbackRoles`: Rage, runes, the Warrior's and
  Death Knight's Melee and Tank; Energy and the Rogue's Melee; Focus and the Hunter's Ranged; a heal on oneself
  Healer and Ranged); the casters' buffs and utility suit every role. A Healer's rolls lean to healing
  (`HEALER_HEALING_PCT`, 70%): that share of the ability rolls is drawn from the heals, and of the talent rolls from
  the healing talents (healing stats, all healing, improving a known heal), while there are any. With no role, or nothing left that suits,
  anything goes. Tome of Selection picks are free.
- **Ability rolls are steered** (`GrantRandom`): one pet family (once a Hero summons a hunter pet, a demon or a
  ghoul, the other families' summons stay out); the kit (before level 8) first gets 2 abilities doing the role's
  work (Healer: heals; Tank: a threat ability, then a melee one; no role: damage); after 2 rolls in a row gave a
  cooldown of 10 sec or more, the next is one to press on repeat; and the pick is weighted toward the damage schools
  the Hero's abilities already deal (+25% a matching ability, up to 4) and the resources they spend (+40%).
  Abilities that only work with another wait for it (`PAIRED_ABILITIES`: Conflagrate for Immolate, Ice Lance for a
  Frost chill, Obliterate and Scourge Strike for a disease, Swiftmend for a heal over time, the Judgements for any
  Seal, Envenom for Poisons...), and Poisons for any Rogue ability (`CLASS_ABILITIES`).
- **No roll is absurdly rare** (`WEIGHT_FLOOR`): no ability's weight, nor a linked talent's, falls below half its
  pool's average (utility aside, at a quarter).
- **Talents**: about 60% of the talent rolls improve an ability the Hero knows (one its class masks modify; a
  scripted talent: one of its class's abilities), the rest are talents for everyone suiting the role (stats, all
  damage or healing, armor and avoidance, talents teaching an ability for the role); either pool stands in for the
  other. A talent whose spell modifiers reach no ability the Hero knows still comes for the role when it also does
  something for everyone (Malediction's spell damage, Enlightenment's Spirit and haste). One defensive talent of a
  name (2026-12-28, `DefensiveTalent`: dodge, parry, block, armor, health, Stamina or "% less damage taken"): a Hero
  holding Toughness from one tree no longer rolls another tree's Toughness (Anticipation, Deflection, Thick Hide...),
  and one who held two loses the later ones at login, rolled again (`DropDuplicateDefenses`). A melee-swing proc
  (Flurry, Vengeance, Bloody Vengeance) comes for any Melee or Tank; and the class talents whose own half needs nothing
  (Soul Rending, Demonic Tactics, Fel Vitality, Survival of the Fittest, Endurance Training, Quick Recovery...) are
  in `GENERAL_TALENTS` for their role. **"All means all"**: a talent whose words reach every spell of a kind ("all
  your healing spells", "your spells", "your Frost spells", and by name "your abilities", "your ranged abilities",
  "your periodic effects", "your healing over time spells": 50 of the game's talents, `src/global_talents.h` from
  `tools/wildcard/global_talents.py`) applies to every class's spells of that kind (`titan_global_talents`), and is
  rolled for a Hero knowing one; Grace of the Crane (all healing), Any Means Necessary (all Shadow damage) and
  Demonic Wards (all damage taken) too. A talent's changed cooldown is told to the client (Player.cpp), which
  applies spell modifiers only to its own class's spells.
- **Reroll blacklist**: a name rerolled away (an ability, or a talent of that name in every tree: Toughness) is not
  rolled again for 25 rerolls (`titan_reroll_blacklist`, db-characters).
- **Roles**: Melee, Ranged, Healer or Tank, picked with the Classless window's Role chip (not in
  combat; kept per character). Each is a buff (90603-90606, `client-patch/patch_player.py`): Melee and
  Ranged cause 50% less threat, Tank 200% more (and takes 5% less damage, with 5% more armor), Healer
  unchanged (its healing cut on the server: below).
- **Mitigation** (`titan_tank_mitigation`, `src/hero_resources.cpp`): against creatures, stacked percent reductions
  (every "% less damage taken" aura, multiplied) count in full to 15%, past it at a third (40% counts 23%); armor takes
  at most 65% of a blow (the core's 75%; armor past it still feeds Black Covenant's Overcap). Dodge, parry and block
  from what a Hero has passively (base chance, Agility, Defense, gear, talents) give at most 15% each (core
  `StatSystem.cpp`, `PASSIVE_AVOIDANCE_CAP`; 25% until 2026-12-28); abilities and procs (Shield Block, Holy Shield,
  Evasion) add on top.
  A Hero with no role is asked for one: the Classless addon's **role picker** (`EmberforgeRolePicker`) shows the
  four side by side, each with its stat priority (what `smoldering_cache.cpp`'s `StatWeight` favors), what it rolls,
  its armor types, what it holds and its buff, and a button that sends `ROLE`. It opens when the state (`S`) says
  role 0, waits out combat, closes once a role is set, and "Decide later" puts it away until the next login. The role
  row's tooltips show the same. Its texts live in the addon's `ROLE_INFO`: change them with the weights.
- Owned abilities upgrade to the best rank for the Hero's level by themselves, no trainer needed: every rank up to it
  is learned, as a trainer teaches them, and after every learn (a roll, reroll, pick, spec switch or talent) all the
  Hero's abilities are checked for ranks still pending, so none is left behind. Group buffs come the
  same way (`GROUP_VERSIONS`): Arcane Brilliance with Arcane Intellect, Prayer of Fortitude, Spirit and Shadow
  Protection with their single-target buffs, Gift of the Wild with Mark of the Wild, Dalaran Brilliance with Dalaran
  Intellect, the Greater Blessings with the Blessings, each once the Hero's level reaches it; never rolled on their
  own, and gone with the buff.
- **Requirements**: an ability cast only in a form (Swipe (Cat): Cat Form; a Warrior's abilities need no stance:
  `hero_resources.cpp` and `free_warrior_stances`, `patch_spells.py`), only in stealth (Ambush: Stealth; Pounce: Prowl) or on a pet (Mend Pet, Kill Command: Tame
  Beast; Health Funnel: a demon; Death Pact: Raise Dead) is rolled or picked only once the Hero knows an
  ability giving it. Forms, stances and stealth are read from the spells; pets from their targets and
  `PET_ABILITIES`. The Classless window shows them on the ability ("Requires Cat Form", red until met).
  A finisher (it spends combo points: the game's own by their spell, the Monk's and Demon Hunter's by name,
  `SCRIPTED_FINISHERS`) needs an ability awarding combo points (by its spell's effect, or `CODE_BUILDERS`: Mangle
  (Cat), Hemorrhage); Overpower is not one (its point comes from a dodge). The window says "Requires an ability that
  awards combo points".
- **Ability lists** (`src/wildcard.cpp`, by spell name, every rank and faction version; a name that
  matches nothing is logged at startup):
  - `BANNED_ABILITIES`: taken out of the game for Heroes (class mounts, tracking and scouting,
    Runeforging and every rune, Ritual of Refreshment, Divine Intervention, Lesser Heal, Disarm Trap,
    Create Firestone). Never granted or listed; a Hero who has one loses it at login and gets a
    random replacement. Everything in the Runeforging skill line is banned too.
  - `LEVEL_ONE_ABILITIES`: available from level 1 (first rank; later ranks keep their trainer
    levels), including talent and starting abilities such as Mutilate, Stormstrike, Crusader Strike
    and Feral Charge. Everything else unlocks at its trainer level.
  - Tame Beast also teaches Call Pet, Dismiss Pet, Revive Pet, Mend Pet and Feed Pet (all at level 1;
    unlearning Tame Beast unlearns them), and Heroes count as Hunters for pets (taming, resummoning, stables;
    `src/hero_resources.cpp`). The stable window is the client's, which took a Hero's beast for a warlock's demon
    (`HasPetUI` asks the player's class): `client-patch/interface/FrameXML/PetStable.lua` counts a pet using Focus.
  - **Poisons** (90610, a passive, level 20; `client-patch/patch_player.py`): Wildcard's own Rogue ability, for a
    Hero knowing any other Rogue ability (no trainer teaches it: poisons come from vendors since 3.1). The rogues'
    poisons (Instant, Deadly, Wound, Crippling, Mind-numbing, Anesthetic) are made the Hero's too
    (`hero_class.sql`: their items name the Rogue alone), and `src/hero_equipment.cpp` refuses them to a Hero
    without Poisons ("required proficiency"). Poison vendors sell to anyone. A melee ability hitting several enemies
    (Cleave, Whirlwind, Fan of Knives, Divine Storm) rolls the weapons' poisons and enchants once a cast, on its
    primary target (2027-01-01: `rune_effects.cpp` `WeaponProcs::Primary`, through the core's `WeaponProcFilter`,
    which now also passes the target the hit landed on).
  - A Hero's pets and demons know all their abilities from level 1 (each one's first rank; later ranks at their
    levels; `src/pets.cpp`). Unlearning or rerolling the ability that summoned a pet dismisses it (a tamed beast
    once Call Pet is gone; it stays in the stable).
- **Pick Lock for everyone**: every player always knows Pick Lock, with Lockpicking at its maximum
  for their level (5 per level). The core drops the Rogue-only Lockpicking skill at each login for
  other classes ("invalid for the race/class" in the log), so it is set again every login.
- Grants are caught up at login and on every level change, so multi-level jumps and characters
  made before Wildcard get everything they are owed. Each grant is announced in chat.

**Classless window** (**N**, the minimap button, `/classless` or `/cl`): one screen, no pages. The header carries
chips for the role (a menu to change it) and the Eyes of Unlearning, one search that filters all three columns, and
the gear (Hide protected, Instant rolls, Show roll odds, ElvUI look, reset size and position). Below it:
- **Specialization tabs**: one per ready specialization (a click switches), then Rename and Protect for the active
  one, and **+** when some are empty or still to buy (a menu: activate an empty one, or where to buy the next).
- **Your abilities** (two to a line, grouped by the class each comes from, or A-Z) and **your talents** (one to a
  line with rank and tree; before level 10, how far off the first is). Each has a die on hover (reroll; an X, free
  unlearn, before the kit locks) and a shield (protect).
- **Selecting**: click any of yours to select it (several for several; a talent on a Codex tree too). The bar along
  the bottom rerolls the selection, an Eye each, one confirmation (`MREROLL`); **Targeted** (one ability or talent
  selected) rerolls it again and again until the one you searched for comes, an Eye a try, up to the Eyes you allow
  (`TREROLL`; the targets and their chances are the next roll's odds); **Protect** and **Clear**. Selecting one
  points the Codex at its class (a talent opens its tree).
- **Codex** (the right-hand column): the twelve classes as icons, then **Abilities** (by tree, Known / Learnable /
  Later with filters) or **Talents** (a tab per tree: held lit, the rest dimmed, prerequisite arrows). With a search,
  every class's matching abilities and talents. Picking the starting kit after a Tome of Selection happens here
  (click an ability).

Escape closes a menu or dialog first, then the selection, then the window; the window moves by its header and scales by
its grip, both kept per character. With ElvUI loaded it takes ElvUI's flat look unless the gear turns it off. Each
random ability and talent rank from a level-up (level 8 on) is rolled on screen: a die shatters, the track opens between
two gryphons and the icons spin down onto the prize, then the die re-forms and it all fades away; with **Instant rolls**
(the gear, or `/cl instant`) the track opens straight on the prize. Catching up at login grants without rolling. It is
the `Emberforge_Classless` addon (`client-patch/AddOns/`: `Window.lua` the layout, `Odds.lua` the roll odds panel); the
server side is `src/classless.cpp` and `src/specs.cpp`, talking to it in addon whispers (prefixes `EFCL` and `EFSP`,
protocol in the files).

**GM commands** (`src/titan_commands.cpp`, GM accounts):
- `.spellids [on|off]`: shows the spell id on every spell tooltip (the Classless window's abilities and talent
  ranks, the spellbook, action bars, buffs; the talent frame shows its talent id). Kept per character.
- `.emberspark [amount]` (anyone): adds Emberspark to your own account; without an amount, shows its balance (see
  Emberspark). A GM's acts on the selected player's account (else their own); a player's, only on their own (logged
  as `command`).
- `.teleport <city>` (anyone): a player's goes only to Orgrimmar, Thunder Bluff, Undercity, Silvermoon, Stormwind,
  Ironforge, Darnassus, the Exodar, Shattrath or Dalaran (alive, out of combat, not from a battleground or arena;
  short names such as `org`, `sw`, `dal` work). A GM's is the core's, to any place in `game_tele`.
- `.daytime [hour]`: your own client's time of day, 0-23 (only yours; the clock runs on from there), to look at the
  lighting, water and fog at any hour. Without an hour: back to the real time.
- `.runes`: the selected Hero's (or your) runes as the server sees them, each one's type and time until ready. If
  the server says a rune is ready but the game still refuses a rune spell, the problem is on the client.
- `.learnability <spell id or link>`: teaches the selected player (or yourself) that ability the way Wildcard
  does (best rank for the level, with its companion spells), or that talent rank as a talent (plain `.learn`
  cannot give a Hero talents). Requirements, role and level are not checked.
- `.trainingground [spacing]` (`src/starter_zones.cpp`): lays out the training grounds around you and saves them as
  spawns. Ahead of you: a single-target Training Dummy (left) and a cleave pack of four (right). Behind you: a single
  Healing Dummy (left) and a group of four (right). Stations stand `spacing` yards apart (default 30, 15 to 80), so
  cleaves don't reach a neighbour's dummies; each dummy stands on the ground and faces the middle. Run it again to
  move them (the old ones within 100 yd go first); `.trainingground remove` takes them away.
  **The dummies** (also for placing by hand, `.npc add <entry>`): 910994 Training Dummy, 910995 Cleave Training
  Dummy (place several together for a pack), 910996 Healing Training Dummy, 910997 Cleave Healing Training Dummy
  (several for group healing), 910998 Heroic Training Dummy (a raid boss: 3 levels above its attacker, skull, 1.5x
  as large), 910999 Heroic Healing Training Dummy (1.5x as large). The damage dummies are never damaged and take
  their attacker's level and its armor. The healing ones are friendly, keep losing health (the single one 3% a sec
  with a 20% hit every 12 sec, the Heroic 4% a sec and 30% every 10 sec, the Cleave ones in uneven bursts; never
  below 10%) and size themselves to whoever heals them (their maximum health; twice for the single one, three times
  for the Heroic), so heals feel the same at any level. They replace 910990-910993, whose spawns the SQL deletes.
  The yard is dressed too (gameobjects 911850-911869): each station stands in a glowing runic circle with a bright rim
  (the Firepit's decals: gold single target, red cleave pack, green healing), with a banner behind it (warrior's or
  holy) between two braziers and props at its sides (weapon racks, an archery target, hay, first aid crates,
  benches); a Stormwind rug and griffon banner mark the middle and four lampposts light it at night.
  **Props for placing by hand** (`.gobject add <entry>`, gameobjects 911870-911899, the game's own models):
  fences 911870 (Elwynn wood fence), 911871 (simple fence), 911872 (Westfall post), 911873 (wooden post), 911874
  (rock wall rubble); wooden dummies 911875-911876; hay 911877-911879; targets 911880 (shooting), 911881 (straw);
  911882 scarecrow; tents 911883-911885; wagons 911886 (hay), 911887 (Westfall); camp 911888 campfire, 911889 barrel,
  911890 beer keg, 911891 firewood, 911892 anvil, 911893 round table, 911894 inn bench, 911895 flagpole, 911896 tall
  torch, 911897 magic brazier, 911898 battle shield, 911899 supply crate. `.trainingground remove` takes them away
  with the rest (within 100 yd); running `.trainingground` again leaves them. Dummies placed by hand (910994-910997)
  count as the layout's and go with a rebuild nearby; the Heroic ones never do.
  **The Northshire drill yard** (the abbey lawn south of Silas Darkmoon and the Keeper of the Ember, within 60 yd of
  (-8975, -146)) is built by hand: its map tile, `client-patch/maps/World/Maps/Azeroth/Azeroth_32_48.adt`, is
  Syrei's, made in Noggit (ground, paths, fences, hay, targets, wagon), and its dummies are placed one by one with
  `.npc add`. `.trainingground` and `.trainingground remove` refuse to run there. (`client-patch/build_northshire_
  yard.py`, which levelled the lawn first, is retired: it won't run without `--force`, which would overwrite the
  Noggit tile.) **The server keeps its own copy of the ground:** after a new tile, run
  `bash modules/mod-titan/tools/rebuild-server-maps.sh` on the server (from the repository's root). It downloads
  the client from the CDN (about 13 GB, once), lays the committed client patch over it, extracts maps and vmaps with
  the tools image built from this source (its map_extractor reads `patch-6.MPQ`, which stock AzerothCore's skips),
  regenerates the changed tiles' mmaps, copies `maps/0004832.map`, `mmaps/0004832.mmtile` and the vmaps into the
  data volume and restarts the worldserver. Until then creatures stand on the old ground, under the new one
  (wolves seem to fall through the map), and the tile's fences don't block line of sight. New tiles go in the
  script's `TILES` list (today Northshire, Goldshire's Azeroth 31_49 and 32_49, and the Valley of Trials' Kalimdor
  39_33 and 40_33). The spawns on those tiles follow the new ground and moved buildings through
  `data/sql/db-world/titan_terrain_spawns.sql`, written by `client-patch/audit_spawns.py` (the client patch's README).
  **Goldshire's guards** (`data/sql/db-world/titan_goldshire.sql`, written by
  `client-patch/build_goldshire_life.py`): ten more Stormwind Guards standing at their posts (the square by the
  fountain, before the inn, the market wagons, and in pairs where the Northshire, Westfall and Redridge roads come
  in), each snapped to open ground on the edited tile. The same file holds the hand placements the audit couldn't
  judge (Remy, Tharynn, Marshal Dughan's facing, the smithy's guard, the wolves moved out of the new houses); spawns
  set from a `titan_` file are left alone by the audit. Wandering townsfolk and guard patrols were tried and retired
  (walking NPCs kept clipping through the new buildings); the file removes what they left.
  **Elwynn HD trees (a test, not published):** `client-patch/build_elwynn_trees.py` builds `dist/patch-7.MPQ`
  from the "original models, HD textures" pack (`client-patch/models/elwynn_trees_hd/`): the four canopy oaks are
  converted from glTF by `models/doodad_gltf_to_m2.py` (their own 2048 px atlases, at 1024; original trunk
  collision kept), every other Elwynn tree keeps Blizzard's model with HD textures over its original texture paths.
  ElwynnTreeTallComp_01 and ElwynnTreeTallCanopy_New01 stay Blizzard's: the pack's versions use another layout.
  publish-client.ps1 doesn't upload patch-7: copy it into `Data\` by hand to look, delete it to go back. Once
  approved, move it into patch-6.

It needs two settings in `worldserver.conf` (set in the `.dist`, and by `docker-compose.yml`'s environment, which
wins over an existing config; elsewhere by hand, and the server log says so at the first Hero login when missing):
- `ValidateSkillLearnedBySpells = 0`, or other classes' spells are deleted at every login;
- `EnablePlayerSettings = 1`, where each Hero's count of granted abilities is kept.

## Demon Hunter

The Demon Hunter is one of Wildcard's classes, with spells of Emberforge's own (the game has no
Demon Hunter): spell ids 90100 and up in `data/sql/db-world/titan_demon_hunter_spells.sql`, the same
spells in the client patch (`client-patch/patch_spells.py`, see its README). They join the Wildcard
pool (`CUSTOM_ABILITIES` in `src/wildcard.cpp`) and the Classless window's Havoc and Vengeance tabs.
Emberforge has no Runic Power: every spell that cost or gave it costs or gives Rage (the same tenths), on the
client (`convert_runic_power` in `client-patch/patch_spells.py`) and the server (`titan_runic_power_to_rage` in
`src/hero_resources.cpp`), and every text that named it says Rage. Death Knight abilities and the Demon Hunter's
(Fury before) build and spend Rage, the Warrior's pool. The Demon Hunter's damage is Shadow (Chaos, every school,
before): it grows with Shadow spell power and Shadow damage bonuses.
In **Cat Form** a Hero uses any class's Energy abilities, in **Bear** and **Dire Bear Form** any class's Rage
abilities (a Warrior's, a Death Knight's): those the game keeps out of every form ("not while shapeshifted") get the
form in their Stances and stay usable out of form (`SPELL_ATTR2_ALLOW_WHILE_NOT_SHAPESHIFTED`), on the client
(`physical_forms` in `client-patch/patch_spells.py`) and the server (`PhysicalForms` in `src/hero_resources.cpp`).

| Spell | Ability | Level | Notes |
|---|---|---|---|
| 90100 | Demon's Bite | 1 | Weapon strike; generates 20-30 Rage |
| 90101 | Chaos Strike | 1 | 200% weapon damage as Shadow; costs 40 |
| 90103 | Fel Rush | 1 | Dashes 15 yards forward along the ground in about 0.08 sec (180 yards/sec, `spell_titan_dh_fel_rush`), Shadow damage to enemies in the path (90104); 10 sec cooldown |
| 90111 | Throw Glaive | 4 | 30-yard throw of the main-hand weapon (Heroic Throw's visual) for 45% of attack power, ricochets to 1 more enemy within 10 yards; 9 sec cooldown |
| 90102 | Blade Dance | 10 | Four strikes within 8 yards over 0.75 sec: three for 24.75% of attack power, the last for 74.2% (90107, 90108); dodges all attacks for 1 sec; costs 35 |
| 90114 | Consume Magic | 12 | 20-yard interrupt (3 sec school lockout, Counterspell) that also removes 1 magic buff and generates 20 Rage; 15 sec cooldown |
| 90109 | Vengeful Retreat | 14 | Clears snares and leaps back (Disengage; a hunter-family spell, as the core only leaps hunter spells backward); enemies within 8 yards take 40% of attack power and are slowed by 70% for 3 sec (90110); 25 sec cooldown |
| 90113 | Blur | 18 | 50% dodge and 35% less damage taken for 10 sec (Evasion); 60 sec cooldown, off the global cooldown |
| 90105 | Eye Beam | 20 | 2 sec channel, Shadow damage every 0.2 sec to enemies along the beam (20 yards, 2.5 each side; 90106); can move at 5% speed while channeling; costs 30 |
| 90112 | Chaos Nova | 24 | 40% of attack power as Shadow damage to enemies within 8 yards, stunned 2 sec; costs 30, 60 sec cooldown |
| 90117 | Felblade | 16 (Vengeance) | Charges a target up to 15 yards away; on arrival 50% of attack power as Fire damage and 40 Rage; 15 sec cooldown |
| 90118 | Darkness | 26 (Vengeance) | 8-yard zone for 8 sec: allies in it avoid all damage from a hit 20% of the time (`spell_titan_dh_darkness`); 3 min cooldown |
| 90116 | Metamorphosis | 30 | Demon form for 30 sec: 25% attack speed, 20% damage; 3 min cooldown |
| 90121 | Fel Barrage | 30 | Havoc's capstone: for 3 sec, every 0.25 sec (90122) enemies within 8 yards take 15% of attack power as Shadow damage while fel balls rain down on the ground around the Demon Hunter (90123, only a look, `spell_titan_dh_fel_barrage_pulse`); each pulse drains 5 Rage, ending it when Rage runs out (`spell_titan_dh_fel_barrage`); costs 10, 90 sec cooldown |
| 90119 | Immolation Aura | 1 (Vengeance) | 10% of attack power as Fire damage to enemies within 8 yards at once and every sec for 6 sec (90120); 20 Rage; 15 sec cooldown |
| 90124 | Shear | 1 (Vengeance) | Weapon strike; 10 Rage and 1 combo point (Vengeance's generator; Soul Fragments, 90126, are retired) |
| 90125 | Soul Cleave | 1 (Vengeance) | Finisher: a base and 15% of attack power a combo point to up to 5 enemies in front, heals 8% of maximum health plus 3% a point (90131, `spell_titan_dh_soul_cleave`); no Rage |
| 90129 | Torment | 6 (Vengeance) | Taunt, 30 yards, 8 sec cooldown |
| 90127 | Demon Spikes | 10 (Vengeance) | 20% parry and 30% more armor for 6 sec, off the global cooldown; costs 20, 15 sec cooldown |
| 90128 | Fiery Brand | 20 (Vengeance) | 50% of attack power as Fire damage, and the target deals 40% less damage for 8 sec; 60 sec cooldown |
| 90135 | Spirit Bomb | 30 (Vengeance) | Finisher: spends every combo point for 30% of attack power each as Fire damage within 8 yards (90136) and Frailty for 8 sec (90137: damage you deal them heals you for 8%, `spell_titan_dh_frailty`; every hit, triggered ones too: its `spell_proc` row since 2026-12-28); no Rage |
| 90132 | Sigil of Chains | 16 (Vengeance) | Ground-targeted sigil, 30 yards; after 1.5 sec pulls every enemy within 8 yards to its center (90133, the core's pull to a point) and slows them 70% for 6 sec (`spell_titan_dh_sigil_of_chains`); 60 sec cooldown |
| 90138 | Soul Barrier | 24 (Vengeance) | Absorbs 20% of maximum health for 12 sec, 5% more per combo point spent (all, `spell_titan_dh_soul_barrier`); 30 sec cooldown |

Every attack above needs a one-handed weapon in each hand (two one-handed weapons, or a main-hand
and an off-hand weapon; not a shield or held-in-off-hand item); Fel Rush, Vengeful Retreat, Chaos Nova, Blur,
Consume Magic, Darkness, Demon Spikes, Fiery Brand, Torment and Sigil of Chains need no weapon. The main hand is checked by the
spells themselves, the off hand by `spell_titan_dh_dual_weapons` (`src/demon_hunter.cpp`, bound in
`titan_demon_hunter_scripts.sql`). Every Hero can dual wield (see Equipment).

Learn one in game with `.learn 90100` (needs the client patch for its name and icon).

### Havoc talents

The Demon Hunter's talent tree (`client-patch/patch_talents.py`): TalentTab 412 (ClassMask `1 << 11`, the
Demon Hunter) with talents 2300-2324, ranks 90200-90252, in the client's Talent.dbc / TalentTab.dbc and the
server's `talent_dbc` / `talenttab_dbc` (written with the spells into `titan_demon_hunter_spells.sql`). Wildcard
grants their ranks like any class's talents and the Classless window shows the tree. Talents only amplify:
nothing in the tree is an ability to press.

The Demon Hunter's spells are spell family 14 (unused by the game), each with a flag bit
(`FAMILY_FLAGS`), so damage, cost, cooldown and critical strike talents are the game's own spell
modifiers aimed at them (tooltips in game show the change). The rest are dummy auras holding a number,
read by `src/demon_hunter.cpp` (Blind Fury, Demonic Appetite, Prepared, Bloodlet, Master of the Glaive's
slow, Desperate Instincts, Momentum, Chaos Cleave, Fel Mastery's Fury, Cycle of Hatred, Trail of Ruin,
Soul Rending, Unbound Chaos, Demonic, Eternal Reaping, Inertia), with helper spells 90150-90160; Demon Blades is
a proc the game runs. Some talents lead to a follow-up that takes part of their power (Blind Fury to Looks Can
Kill, Chaos Cleave to Eternal Reaping, Unbound Chaos to Inertia); the tree's arrows show what needs what.

### Vengeance talents

TalentTab 413, talents 2325-2347, ranks 90253-90299, built the same way (`VENGEANCE` in `patch_talents.py`), one
theme a column, row after row: strikes (Improved Shear, Shear Fury, Focused Cleave, Feast of Souls, Void Reaver),
fire (Agonizing Flames, Infernal Armor, Fel Flame Fortification, Charred Flesh, Burning Alive, Fiery Demise,
Vulnerability under Spirit Bomb, Vengeance's capstone at level 60), souls and spikes (Demonic Wards, Razor Spikes,
Painbringer, Calcified Spikes, Fallout, Feed the Demon, Last Resort), sigils and shields (Quickened and
Concentrated Sigils, Cover of Darkness, Ruinous Bulwark). Fiery Demise, Vulnerability and Last Resort (a killing
blow leaves 40% health, then Uncontained Fel for 3 min) are a UnitScript's (`titan_dh_damage_taken`); helpers
90161-90167.

**Never delete a talent or a rank spell players have**: the server asserts on loading a character with a
talent spell it does not know. Retire one by leaving its rows and taking it out of the tree another way.

## Monk

The Monk (class 10, spec tabs Brewmaster, Mistweaver and Windwalker: skill lines 2002-2004) is built spec by
spec, Mistweaver first: spells 90300 and up (`client-patch/patch_monk.py`, a spell family of its own, 16),
copies of Blizzard healing spells (their timing and animations) with retail's icons and sounds and jade effects
of our own (no Druid or Priest look left), with what the copies cannot do in
`src/monk.cpp` (bound in `titan_monk_scripts.sql`, with the spells' share of spell power).
Windwalker's effects are retail's (`client-patch/spells/WW_*`, built by `spell_effects.retail_effect`: the glTF's
meshes and bone animation, textures recolored), in each strike's color, with retail's sounds and icons.
Mistweaver runs on mana; Windwalker on Energy and combo points: Tiger Palm awards them, Spinning Crane Kick (the
finisher; Rising Sun Kick and Fists of Fury are cooldowns, no points) takes them all
(from 1 to 5) and hits as hard as the points spent (`spell_titan_monk_finisher`, `_finisher_channel`). The Monk has no
Chi.

| Spell | Ability | Level | Notes |
|---|---|---|---|
| 90300 | Soothing Mist | 1 | Channeled heal on an ally, every sec for 8 sec |
| 90301 | Vivify | 1 | 1.5 sec heal; every ally with your Renewing Mist is healed for half as much (90310) |
| 90302 | Renewing Mist | 4 | Heal over 20 sec; jumps to the most injured ally within 20 yards once its target is at full health; 9 sec cooldown |
| 90309 | Detox | 8 | Removes a Magic, Poison and Disease effect; 8 sec cooldown |
| 90303 | Enveloping Mist | 10 | 2 sec cast, heal over 6 sec; your healing on the target is 30% stronger meanwhile (`titan_monk_healing`) |
| 90308 | Thunder Focus Tea | 14 | The next Vivify is free or the next Enveloping Mist instant; 30 sec cooldown |
| 90306 | Life Cocoon | 18 | Shield of 30% of your maximum health for 12 sec; 2 min cooldown |
| 90304 | Essence Font | 20 | 3 sec channel: heals up to 6 allies within 30 yards every sec (90305); 12 sec cooldown |
| 90313 | Refreshing Jade Wind | 22 | A whirlwind around the Monk for 6 sec: every 0.75 sec (90314) heals the 6 most injured allies within 10 yards (`spell_titan_monk_jade_wind_heal`); retail's whirlwind (`client-patch/spells/MONK_JadeWind`); 45 sec cooldown |
| 90307 | Revival | 26 | Heals the raid within 40 yards and clears a Magic, Poison and Disease effect from each; 3 min cooldown |
| 90311 | Invoke Chi-Ji, the Red Crane | 30 | Mistweaver's capstone: Chi-Ji (creature 90311, `npc_titan_chi_ji`) follows the Monk for 25 sec, healing the 2 most injured allies within 40 yards every 2 sec with Crane's Gust (90312), and 1 more on each healing spell the Monk casts (any class's, `titan_monk_chi_ji_casts`); Enveloping Mist costs 50% less and casts 50% faster meanwhile; 3 min cooldown. Chi-Ji is retail's crane (`client-patch/models/chiji`, display 90205) |
| 90320 | Tiger Palm | 1 | Windwalker: weapon damage plus a little, awards 2 combo points; 50 Energy |
| 90321 | Blackout Kick | 3 | No cost, 4 sec cooldown: a base and 40% of attack power, Rising Sun Kick's and Fists of Fury's cooldowns 1 sec shorter (`spell_titan_monk_blackout_kick`) |
| 90322 | Rising Sun Kick | 10 | No combo points: a base and 140% of attack power, and Mortal Wounds (healing taken -25%, 10 sec); 10 sec cooldown |
| 90325 | Spinning Crane Kick | 12 | Finisher: 1.5 sec spin, moving allowed: a base and 4.5% of attack power a combo point to all enemies within 8 yards every 0.5 sec (90326, `spell_titan_monk_finisher_strike`) |
| 90323 | Fists of Fury | 16 | No combo points: 4 sec channel: a base and 30% of attack power to all enemies in a 120 degree cone 10 yards deep every sec (90324, `spell_cone`); 24 sec cooldown |
| 90327 | Whirling Dragon Punch | 24 | 90% weapon damage to all enemies within 8 yards three times in a second (90328); 24 sec cooldown, no other requirement |
| 90329 | Storm, Earth, and Fire | 30 | Windwalker's capstone: an Earth and a Fire spirit (creatures 90330, 90331, `npc_titan_monk_sef_spirit`, the Monk's look cloned onto them) fight at the Monk's side for 15 sec, each echoing every Windwalker strike the Monk lands for 35% of its damage (90330, 90331: Nature, Fire; `spell_titan_monk_sef_echo`); 90 sec cooldown |

### Monk talents

The Mistweaver and Windwalker trees (`client-patch/patch_monk_talents.py`, built with the Demon Hunter's by
`patch_talents.py`): TalentTabs 415 and 416 (ClassMask `1 << 9`, the Monk; 414 left for Brewmaster), talents
2400-2445, ranks 90400-90497, of the Monk's spell family so their spell modifiers aim at its spells. As the Demon
Hunter's, they only amplify, spread over the 11 rows. Nine are scripted in `src/monk.cpp` (dummy auras read by
`TalentValue`):

| Talent | Tree | Script |
|---|---|---|
| Rising Mist | Mistweaver | Vivify extends your Renewing Mists (`spell_titan_monk_vivify`) |
| Cocooned in Light | Mistweaver | Life Cocoon absorbs more (`spell_titan_monk_life_cocoon`) |
| Secret Infusion | Mistweaver | Thunder Focus Tea grants haste (90360, `spell_titan_monk_thunder_focus_tea`) |
| Dancing Mists | Mistweaver | Renewing Mist may settle on a second ally (`spell_titan_monk_renewing_mist_cast`) |
| Celestial Flock | Mistweaver | Chi-Ji's Crane's Gust heals one more ally (`npc_titan_chi_ji`) |
| Teachings of the Monastery | Windwalker | Blackout Kick may reset Rising Sun Kick (`spell_titan_monk_blackout_kick`) |
| Combo Breaker | Windwalker | Tiger Palm may award 2 more combo points (`spell_titan_monk_tiger_palm`) |
| Energy Burst | Windwalker | 5-point finishers restore Energy (`spell_titan_monk_finisher`) |
| Thunderfist | Windwalker | Rising Sun Kick adds a Nature strike (90361, `spell_titan_monk_thunderfist`) |
| Ancient Teachings | Windwalker | Any class's finishers may refund the combo points spent (`src/combo_points.cpp`) |

Each tree also has a few broad talents, WotLK's kind (Agility, Stamina or Intellect %, physical or all damage, healing
done, melee crit, casting speed, armor, dodge, mana regeneration while casting). They and Vengeance's Shattered Souls
(the same refund as Ancient Teachings; the two do not add up, the better chance counts: `src/combo_points.cpp`, for
every finisher, the game's own too) came after the trees, so they
have id runs of their own (talents 2350-2363 and 2450-2463, ranks 90500-90531 and 90550-90581: `patch_talents.TREES`):
a talent's ids never change once players may have it.

### Ability ranks
The Demon Hunter's and Monk's abilities whose own numbers grow with level have a rank every 10 levels
from the level they are learned at, like the game's class spells (`client-patch/patch_ranks.py`):
Demon's Bite, Shear, Soul Cleave, Soothing Mist, Vivify, Renewing Mist, Enveloping Mist, Revival, Tiger
Palm, Blackout Kick and Rising Sun Kick (Tiger Palm: ranks at 1, 11, 21 ... 71; Revival: 26 ... 76).
Each rank starts with the value the ability had at its level and grows the same per level up to the
next one, so damage and healing follow the curve they always had; Wildcard learns the best rank by
itself. The rank spells are 91000-91106, chained in `spell_ranks` (written with the spells to
`titan_demon_hunter_spells.sql`); their scripts are bound to every rank (negative ids). Abilities that
hit for weapon damage, attack power or a script's amount, and the utility ones, keep one rank.

## Smoldering Adventurer's Cache
A Hero gets a **Smoldering Adventurer's Cache** (910005, stacks to 200; `src/smoldering_cache.cpp`,
`data/sql/db-world/titan_smoldering_cache.sql`) for every level gained and every quest turned in (by mail when the
bags are full). Opening one gives a piece of **Leveling Scaled** gear for the Hero's level in the slot of their lowest
item level piece (an empty slot counts as 0; a scaled piece counts at the level it was made for):
- the cache has its own pool (no Blizzard gear; `src/scaled_gear.h`, `data/sql/db-world/titan_scaled_gear.sql`, both
  made by `tools/scaling/scaled_gear.py`): a cloth, leather, mail and plate set (Emberweave, Emberhide, Emberlink,
  Emberforged), a cloak, neck, ring, trinket, shield, off-hand, one weapon of each kind and two casters' main-hand
  weapons (Ember Scepter, Ember Spellblade), uncommon and soulbound;
- every piece has a template per level (912000 + piece x 60 + level - 1): item level `level + 5` (level 60's: 65),
  required level `level`, and a green's armor and weapon damage at that item level, so the tooltip and the Character
  window show the piece's real item level. Its stats come from a nameless suffix, one per stat mix (Bear, Monkey,
  Eagle, Owl, Tiger, Sorcerer, Elder, Champion, Hunt; suffixes 2000-2008, the client has them too:
  `client-patch/patch_scaled_gear.py`), scaled by the template's item level as any green's, at 70% of those mixes'
  stats (the cache's own suffixes, 2100-2112, group 9111: the base ones, 2000-2012, stay whole for the Firepit's
  spoils and the dungeons' BoEs; `data/sql/db-characters/titan_cache_suffixes.sql` moved pieces made before); a suffix that would show
  a "+0" line is not given (a green's stat budget is too small at the lowest levels: those pieces have armor and
  damage only). The core rolls a random suffix itself for any template with a suffix group when it is made with none
  (`Item::CreateItem`: the cache's no-suffix pick, `.additem`, loot), so `FixScaledSuffix` (on every item stored)
  swaps a scaled piece's "+0" suffix for one of its own that shows, or clears it. The tooltip tags the piece
  "Leveling Scaled" in green under its name, above its item level (as a
  tier piece's tag; the `Emberforge_Resources` addon, by item id);
- scored for the role: Melee strength or agility (whichever the Hero's melee abilities use: a warrior's, paladin's or
  death knight's strength, the others' agility), attack power and weapon damage; Ranged intellect and spell power;
  Healer intellect, spirit, spell power and mana regeneration; Tank stamina, strength, armor and defense; no role a
  bit of everything. Armor type is whatever scores best among the role's two: Tank plate or mail, Melee leather or
  mail, Ranged cloth or mail, Healer leather or plate. A random pick within 90% of the best is given. The main hand
  gets a one-hand weapon or a two-hander, half the time each (two-handers would always score higher).

**Empty slots fill themselves**: gear a Hero gets (loot, quest rewards, purchases, crafting, caches) is put on at
once when its slot is empty and the Hero can wear it.

## Prestige
At level 60 a Hero can start again from level 1 at the **Keeper of the Ember** (creature 910100, "Prestige": Stormwind's
Trade District and Orgrimmar's Valley of Strength; `src/prestige.cpp`, `data/sql/db-world/titan_prestige.sql`).
Talking to it opens the **Prestige window** (the `Emberforge_Prestige` addon, in the Classless window's look; addon
whispers with prefix `EFPR`, protocol in both files): the Emberspark balance, the Hero's prestige, a level ring
(a dot a level, filling with their experience to the cap), this run's
time and the fastest run, what a prestige takes, keeps and gives, and level 60's reward. Its Prestige button asks for
confirmation; the server checks again that the Hero is beside the Keeper (15 yards), alive, out of combat and not in
a dungeon, battleground or queue.
- **Lost:** the level (back to 1, at the race's starting point); every Wildcard ability and talent (a new random kit
  and both tomes, as a new Hero: `Wildcard::Reset`); every quest, in the log or done (dailies, weeklies and monthlies
  too), so all can be done and rewarded again (but the game's hidden tracking quests).
- **Kept:** gear, gold, Emberspark, professions, mounts, reputation, achievements and the role. Every piece worn is
  packed into a **Prestige Gear Cache** (910021, `titan_prestige.sql`; one bag slot, by mail when the bags are full):
  the very items stay in the database (`item_instance`, listed by the cache in `titan_prestige_gear`,
  `data/sql/db-characters/`). Used, the cache gives them back into the bags (what does not fit stays in it; empty, it
  is gone), and each piece goes back on in its old slot as soon as its level allows, whatever is worn there then (to
  the bags). Destroying the cache destroys the gear in it (its tooltip says so).
  A piece's level (`Prestige::EquipLevel`) is its required level, or for a weapon or armor (uncommon or better)
  with none (the squish gives most one: below) its item level less 10, up to item level 70 (none when soulbound:
  dungeon drops and rewards come at the Hero's own level), else the level cap. A
  Hero cannot put on gear above their level, and gear worn above it at login comes off into the bags (ratings are
  worth far more at low levels: TBC rewards on a level 1 Hero gave hundreds of percent of critical strike).
- **Given:** a new Hero's gear (the race's starting outfit, worn, and the starter weapons in the bags,
  `HeroEquipment::StarterBagKit`), 500 Emberspark, 2 Titan Souls of Rested Experience (910001), **Prestigious**
  (90607: 10% more experience from everything, until level 60; the bonus is `OnPlayerGiveXP`'s, the buff shows
  it) and the quest **Trial of Ember: Prestigious** (910100, `titan_prestige.sql`). Reaching level 60 again ends
  the run (the fastest run is kept) and completes the quest; turned in to the Keeper (who offers it before his
  menu), it gives 5,000 Emberspark. A run started before the quest existed gets them at level 60. Both are
  announced to the realm. Talking to the Keeper offers **Let me browse your goods** and **Tell me about
  Prestiging** (the Prestige window). His goods are the client's own merchant window (npcflag vendor, `npc_vendor` in
  `titan_prestige.sql`): a Titan Soul for 500 Emberspark, a Runic Enhancement Unlearning Scroll for 7,500, every
  heirloom for 5,000. The prices show in the Emberspark
  token (below); each purchase is taken over by the script (`OnPlayerBeforeBuyItemFromVendor`) and paid from the
  account's balance at `GOODS`' prices (keep them alike with the `npc_vendor` rows). An heirloom is sold **once per
  account**: bought, it is recorded in `titan_account_heirlooms` and chat says "[Heirloom] has been added to your
  collection"; the list (sent by the script, `SendGoods`) leaves out heirlooms the account has collected, however it
  got them, and buying one anyway is refused with a pointer to the Collections window, whose Heirlooms tab makes
  copies for free.
- **Specialization locked** during a run (`specs.cpp`); the role can change.

It is all kept in the character's settings (`mod-titan-prestige`: rank, run, its start, the fastest run, the stashed
gear by slot). Still to come: the rank on the name or tooltip.

The Keeper is a grey-bearded dwarf in the Black Tuxedo, its pants, Dress Shoes and a Gilneas top hat (display 90206):
its skin is baked by `client-patch/bake_npc.py` (the dwarf's skin, face, beard and the clothes' textures, from the
3.3.5a client) into `textures/BakedNpcTextures/EF-Keeper.png`; the display rows are `patch_creatures.py`'s
(`HUMANOIDS`, with `creaturedisplayinfoextra_dbc` for the server); the hat is retail's dwarf male model
(`models/gilneashat`, made static by `models/gltf_to_wowexport.py --pivot`), item display 90002 (`patch_items.py`).

## Specializations
A Hero has fourteen loadouts of Wildcard abilities and talents (`Specs::MAX_SPECS`, `src/specs.cpp`; characters
database: `titan_specs`, `titan_spec_entries`, `data/sql/db-characters/titan_specs.sql`). Specialization I and II are
free; III to XIV are bought from Silas Darkmoon, in the Darkmoon window: III for 25,000 Emberspark, each one after it
25,000 more (IV 50,000 and so on, XIV 300,000). The Darkmoon window's list shows seven at a time and scrolls (mouse
wheel); the Classless window has a tab for each ready one (the empty and the unbought behind its **+**).
- **Switching** (out of combat, not in a battleground): the Classless window's specialization tabs (or its **+** for an
  empty one, or the Darkmoon window's Specializations page). The active spec's abilities, talents and action bars are
  kept and the other's put back, with what its level is owed since. A spec never built is empty (dormant: no abilities,
  talents, rune or bars, nothing rolled into it, no picks, `Specs::IsDormant`) until the Hero prestiges while it is
  active: the prestige builds it from level 1 and the other specs keep their builds. Action bars: `titan_spec_actions`
  (`data/sql/db-characters/titan_spec_actions.sql`).
- **Names and icons**: Rename beside the Classless window's specialization tabs (the active one): a name and any of the
  macro icons.
- **Card slots**: each spec has 8, each holding one card of the account's collection (a Skill or Talent Card) and one
  Golden Card besides (`titan_spec_cards`, `data/sql/db-characters/titan_spec_cards.sql`). The server takes only cards
  the account owns (`Cards::Owns`); a card is in one place of a spec at a time (slotted again, it moves). They stay
  through a prestige. Edited in the Darkmoon window (Specializations, Edit Cards); addon messages `SLOT` and `C`
  (`src/specs.cpp`). **They steer the level-up rolls** (`src/wildcard.cpp`, `CatchUp`): each ability roll (odd levels
  from 9) gives the spec's next slotted Skill Card unlocked by then, each talent roll (even levels from 8) its next
  Talent Card at its top rank, the lowest unlock level first and slot order among equals (a slot's card before its
  Golden Card), so three unlocked at 9 come at 9, 11 and 13; with none unlocked, the roll is random. Unlock levels
  (`Wildcard::AbilityUnlockLevel`, `TalentUnlockLevel`, sent with the catalog): an ability's first rank's level, 9 at
  the earliest; a talent's tier (10, 15, 20...), 8 at the earliest. A card the Hero cannot learn yet (its form,
  stance or pet unknown) or knows already is passed over. **They lock at level 8** (`Wildcard::LOCK_LEVEL`) in a built
  spec: the active one until a prestige takes it below 8, an inactive one built already for good; one never built
  stays open until the prestige that builds it.
- **Rerolls**: the die on one of your abilities or talents (Classless window): an Eye of Unlearning for another ability
  the Hero can learn (a capstone for another capstone), or the talent for another talent. Before the kit locks (level 8)
  an ability is **unlearned for free** instead (the X): its pick comes back, to pick another.
  - **Several at once** (select them, then the bar's Reroll; `MREROLL,<kind>,<id>.<id>...`): each must be rerollable and
    the Eyes must cover them all, or none is rerolled; each new one is revealed.
  - **Targeted** (`TREROLL,<id>,<target>,<max Eyes>,<kind>`, kind 0 an ability, 1 a talent): it is rerolled,
    quietly, an Eye a try (`TARGETED_EYE_COST`, 1 for now; it goes back to 5 near release), until the
    target comes or the Eyes allowed (at most 300, 300 tries) run out; only the last roll is revealed and a chat line
    says how it went. **Bad-luck protection**: the tries spent hunting one target are kept (`Wildcard::HuntSpent`, the
    character's settings) until it comes or another is hunted, and each try forces it in with chance (tries / 300)
    squared, so it is sure to come by 300 tries (`HUNT_GUARANTEE`); the window's odds count
    it (`WH,<talent>,<target>,<spent>,<300>` with the odds). **Anything can be targeted**: what a roll can give now
    (in `Wildcard::NextAbilityOdds` with the ability counted as gone, or `Wildcard::NextTalentOdds`) comes at its own
    odds; any other is forced in each try at `HUNT_OUTSIDE_SHARE` (0.5) of an average entry's chance (0.5 / the
    entries the roll can give: `Wildcard::HuntOutsideChance`), the pity on top. The window lists those after the rest,
    their chance greyed. An ability still needs the level of its first rank, the Hero's race, and no pet of another
    kind; capstones can't be targeted or targeted away. A talent (its first rank's spell) can be any not held and not a
    talent's ability; the talent's points go to each new one as in a plain reroll. The talent reroll popup offers it
    too (Targeted...).
- **Protection** ("locks" in the code): the shield on an ability or talent, Protect on a spec: a protected ability
  or talent is never rerolled, a protected spec's none are; a shield shows on them. A protected spec cannot be
  prestiged: unprotect it first (protected abilities and talents do not stop a prestige; it
  clears them with the rest). A prestige starts the active spec over (a dormant one is built
  by it); the other specs keep their builds (names, icons and the ones bought stay).

## Legendary Runes

Area hits of the tank and caster runes (and the DPS runes ranged Heroes can take: Stormbound Conduit, Wild Hunt) have
no enemy cap: every enemy in reach (`UNCAPPED` in `src/runes.cpp` and `src/tank_runes.cpp`; the counts below that
say otherwise are their old caps). Chains, bounces, placed objects and the melee and healer runes keep theirs.

From level 1 a Hero binds a **Legendary Rune** to each specialization (the panel opens by itself from level 5 while
none is bound) (`src/runes.cpp`; the design: the
"Emberforge Legendary Runes" doc). A rune is a loop: a builder makes a resource, a spender cashes it in with an
empowered effect; three modifier slots (Invocation: how you build; Manifestation: what the spender does; Adaptation:
utility or a tradeoff) take one pick each, from three.
- **The panel** (`Emberforge_Runes`, `/runes`; addon whispers with prefix `EFRN`, protocol in both files) is the
  redesign's three mockups over the dimmed world (a 1600 x 900 stage): **Recommended for you** (up to three suggested
  runes, each a gold-ringed medallion with name, roles, its loop and Preview rune; Browse all runes), **Browse
  legendary runes** (a search over names, abilities and keywords, All / Damage / Healing / Tank, Usable now, a
  four-row list with Preview and Choose) and **the build** (the medallion with its three slot nodes, a slot opening
  once the one before has its modifier; "Choose your <slot>", three modifiers with radio marks; select, then Confirm
  modifier, which sends `MOD`). A preview tries picks locally and ends with Choose this rune (its picks sent once
  bound). Binding asks first; a rune missing a required ability can still be bound after a warning naming what it
  lacks (`PICK,<rune>,1`). Its tooltip (`EmberforgeRunesTip`) and questions are its own: the game's tooltip and popups
  are never moved (moving GameTooltip broke tooltips until a reload). Its pieces are `Art/Ui*.tga`
  (`client-patch/build_rune_ui.py`); its fonts Marcellus (titles, names, buttons), Cinzel (eyebrows, slot names) and
  Alegreya Sans (`Fonts/`, SIL Open Font License). The runes' words are `Catalog.lua` and `Art.lua`
  (`client-patch/build_rune_art.py`; of the first design's baked art it writes only what is still drawn: the
  Soft glow and the rune button's ring).
- **While the panel is open the rest of the UI is hidden** (UIParent hidden, the panel on WorldFrame at the UI's
  scale). It opens out of combat only (asked in combat, after it);
  combat starting closes it, and so does the UI coming back (Escape, Alt+Z). With no suggestion it opens on the search.
  **Suggestions count the slotted Skill Cards** (`Specs::SlottedCards`): a rune they complete is suggested after the
  usable ones and says what the cards bring (`R`'s third field). **Unlearn** (`UNBIND`) frees a bound rune before
  level 8. **Learn Available** (`PLAN` / `APPLY`, the plan in `L`): while no rune is usable, a rune whose missing
  abilities can each be learned now (a kit pick, else in place of a kit ability the rune does not need) or have their
  owned Skill Card slotted (an empty slot, else in place of a card the rune does not need) offers it; the plan is
  shown before anything changes, what it replaces in red. It works until level 8 (abilities and cards lock).
- **Two runes per specialization**, each with its own three modifiers and at full power: **Rune I** from level 5
  (`titan_runes`, db-characters), **Rune II** from level 30 (`titan_runes_second`). Each is chosen once: only a
  prestige clears them (chosen again from levels 5 and 30). The two cannot be the same rune. Modifiers change freely
  out of combat. A modifier that plays into a named ability needs it (`ModifierNeeds`: chosen only with it, and one
  whose ability a reroll took sleeps, its pick kept and the panel saying "Needs", until it is learned again:
  `ModifierAwake` in `Apply`, `SyncModifiers` on every spell learned or forgotten). A new specialization picks its
  own. The panel's medallion is split down the middle, Rune I's half
  on the left and Rune II's on the right (a small one top left outside the build): a click on a half shows that
  rune; it opens by itself on whichever open slot is empty (Rune II at level 30). Both runes' scripts run side
  by side: each rune's aura and markers are its own spells.
- **Every rune is one trigger and one payoff** (all but the Sanctified Paragon, simplified together): nothing to
  stand in, no marks or vows to keep up, effects follow the Hero or the target; each rune is worth about 15-20% of its
  role's output on one target, AoE on top. Every modifier is one plain sentence. Numbers live in `runes.cpp`.
- **Trackers** (`Trackers.lua`, `TrackerData.lua`; `/runes bars` or `/runebars`): a bar for each value a bound rune
  builds up (stacks, charges, a fill in %, a window's time left, a cooldown's return). The server sends them
  (`TrackTick` in `runes.cpp`, `T,<rune>:<key>:<value>:<most>:<sec left>;...`, checked every 250 ms, sent on a change
  or a timer off by more than 0.6 sec; the client counts timers down itself). The Tank Collection's come from
  `TankRunes::Track` (`tank_runes.cpp` keeps their state): Red Communion's links and Sanguine Recall's return, the
  Primal Worldwarden's command to echo, enemies held and anchoring, the Black Covenant's Dark Intercession and
  Hollowed. Not tracked: Wandering Mist (nothing builds). The editor is laid out like WeakAuras: a list on the
  left (grouped by rune, each row with its look and live value), the selected tracker on the right with a live
  preview and tabs (Display, Text, Markers, Conditions, Load); a toolbar for the skin, unlock, test values, scale
  and spacing; every slider has a box to type the value; token buttons fill the texts. It
  styles each tracker: texture, colours, size, icon, spark, smoothing, break lines (auto: one per step up to 10),
  markers with labels (each rune's thresholds by default), left/center/right texts with tokens (`{name} {value}
  {max} {pct} {missing} {time} {remain}`), font, outline, a colour from a value on, a glow when full, when to show
  (always, in combat, when not empty) and **Display as buff** (an icon with its count by the buffs instead). Skins:
  the default UI's bronze trim or ElvUI's flat one (Auto picks ElvUI when it is loaded, and its texture and font).
  Textures and fonts other add-ons share through LibSharedMedia are listed too (marked shared), and ours are
  registered there. Share strings (`EFT1:`) copy a style between trackers or players; an import keeps only known
  settings of the right type. Art: `client-patch/build_tracker_art.py`. Saved in `EmberforgeTrackersDB`. Test:
  `AddOns/tests/trackers_test.lua`.
- **The Rune of the Sanctified Paragon** (rune 22, its own concept doc and its revised balance draft; laid out in three
  choices a slot (2026-12-24) as a tank and healer rune; its slots Manifestation, Many or one, How it plays, the panel's
  labels follow a rune's own `slots` in `Art.lua`). Needs Consecration; suggested to tanks and healers. Consecration
  becomes **Sanctified Paragon** (90731): cast it to turn a lasting aura on (Consecration's mana and cooldown; no ground
  left behind), again to turn it off (free). It costs 1% of base mana a second and ends when that cannot be paid.
  Turning it on bursts for 2 sec of its damage on every enemy within 8 yards (once every 15 sec, so toggling gains
  nothing), and an enemy in it 3 sec in a row takes 10% more from it (`ParagonAwaken`, `ParagonTick`). Every second it
  always deals a Consecration tick to each enemy within 8 yards (90732; 5% more for each other enemy, up to 4; as the
  core makes one: the Hero's rank, Consecration's share of spell power and attack power, every talent and bonus raising
  it, plus 15% of the higher of Holy spell power and half attack power; in the Tank role, since 2026-12-30, 4% of
  maximum health instead, 1% more for every 10 Defense rating, 30% at most: `TankHealth`); its heal and shield are 40%
  of that to one enemy plus 8% of healing power a tick (`ParagonSupport`; rune power's damage x2 and healing and shields
  x3 make them the cards' 60% and, for Shelter's 2.5 pulses, 1.5 times). Manifestation: Bulwark of the Paragon (Bastion
  of Faith's place and marker: 2% less Physical damage taken an enemy in the aura, 10% at most, 90735; the aura's damage
  100% more threat, 200% on an enemy not attacking the Hero), Merciful Ground (every injured party member in it healed,
  90734) or Paragon's Mercy (that heal 25% less, and Consecration cast with a party member selected places the aura on
  them for up to 20 sec, once every 60 sec; cast again to bring it back; `ParagonPlace`, `ParagonReturn`,
  `ParagonCenter`). Many or one: Boundless Sanctity (12 yards, 8% more an other enemy, its healing and reduction too),
  Shelter of the Paragon (every 5 sec the most injured in it shielded for 2.5 pulses, 90737, one shield of the aura's at
  a time), Seat of the Paragon (still 3 sec: 20% more of all it does, 90738). How it plays: Measured Devotion (half the
  upkeep), Rekindled Presence (turned on: free, 60% more for 6 sec, its burst every 10 sec), Tithe of the Throng (half
  the upkeep while it hits 3 or more). Hallowed Footsteps, Sanctified Condemnation, Radiant Pulse, Weight of the
  Unworthy, Dawnward and Paragon's Aegis are gone (90733, 90736, 90739, 93066-93068 never cast again). Spells
  90730-90749 (`patch_runes.py`); its look: retail's Remorseless Winter (`client-patch/spells/PAL_SanctifiedParagon`,
  two wow.export glTFs): the state's storm in its own smoke, blades of light and aura01's rising light, spread out to a
  low wall at the aura's edge with the middle clear, gold and see-through, no floor; flakes of light tumbling up through
  the aura (retail's flipping snowflake), embers and sparks, a crown of light above the head, a golden shockwave and
  flash as it turns on (90749); Seat's sigil and the footsteps' glyphs are ours (`client-patch/build_paragon_art.py`).
- **The Rune of the Stormbound Conduit** (rune 23; DPS; needs Lightning Bolt, Lightning Shield and Earth Shock; its
  second redesign, then the rework, then "you are the battery" (2026-12-25): charge, then dump). A caster's rune, a
  melee's through Stormstrike. Lightning Bolt adds a Lightning Shield charge (2 cast instantly), Chain Lightning 1 for
  each enemy it hits (`ConduitHit`), Stormstrike 3 (`ConduitStormstrike`, from Stormstrike's script; Thunderbomb's
  too, with the Stormreaver); the shield holds 9 (Overflow 12). Earth Shock releases every charge above 3 as
  Fulmination (93240): 32% (40%, then 35%, until 2026-12-26) of the higher of Nature spell power and attack power each, the strike 10% stronger a
  charge released (6: 307%), 50% more from a full shield (Overflow 60%); a full shield makes the next Earth Shock free
  (Full Charge 93246). Lightning Bolt's arc to another enemy and Static Field are gone. Its options, three a slot (the
  Layout; picks cleared by `titan_runes_zz_extended_reset28.sql`): the pack, Chain Fulmination (35% of each
  Fulmination on every other enemy within 10 yards), Ball Lightning (an orb, creature 910128, for every 3 charges
  Fulmination releases, each to a different other enemy within 10 yards, bursting 93243 for 85% of power on every
  enemy within 8 yards but Fulmination's target; no zap, 93242 retired), Forked Conduit (Chain Lightning jumps to 2
  more: a flat SPELLMOD_JUMP_TARGETS effect on its marker 93227; each enemy jumped to struck for 200% of power,
  Stormbound Arc 90752); one enemy, Overflow, Galvanize (93248, 4% a charge over 3), Maelstrom Conduit (2 charges a
  Lightning Bolt, a crit 1 more); the play, Static Surge (93247: 5 charges or more released, the next Lightning Bolt
  instant), Reflux (charges past full struck at the Hero's target, 50% each), Grounded Current (Stormstrike 5
  charges; Static Field's marker; needs Stormstrike). Overload, Supercharge, Lightning Rod (95460), Storm Battery,
  Storm Lance (93244-93245, its script gone), Aftershock (95461-95462) and Static Field are retired, as are Shared
  Current, Charged Blades and Thunderstorm Release (93249). Simulated in `tools/sim/runes/stormbound_conduit.py` (both
  control sheets, melee and caster; scored on their mean). Its plan entry is hand-tuned (2026-12-26, `plan.py`'s
  `PINNED`, kept by a re-solve): amplify 1.0 (the solve's 1.077 lifted Lightning Bolt and Chain Lightning over the
  rune's own strikes in game) and rune scale 0.365 (from 0.344: the same total), Ball Lightning 100% -> 110%. Then (the owner) rune scale 0.64, Ball Lightning
  85%, and Chain Lightning 5.1x / Lightning Bolt 3.75x / Earth Shock 2.5x
  its amplify and rune scale 1.6 (the owner: 60-100K damage a second on a pack) (plan amplify_by,
  rune_plan.h TUNES). The Magma Heart and the Kindled Effigy (2026-12-26, the owner): scale 0.84 / 2.83 and
  amplify 1.56 (25% more twice), Lava Burst 2.5x, Flame Shock 3x (either rune), Lava Pool 4.8x, the Effigy Bolt
  4x, Lava Bolt 1.5x (plan amplify_by/own_by, rune_plan.h TUNES). The Stormreaver and the Forgebrand (2026-12-26,
  the owner): scale 1.83 / 2.22, amplify 6.0 / 5.13, Thunderbomb 1.5x, Lava Lash 4x, Flame Shock 3x, Molten
  Wound 1.5x (plan amplify_by, rune_plan.h TUNES); the balance pass (2026-12-28): the Stormreaver's scale 2.9.
- **The Rune of Echoing Thunder** (rune 24; Tanks; Revenge and Thunder Clap, and a shield; its redesign, the
  avoidance tank). Each attack the Hero dodges or parries charges Thunder with 27% of the blow, each one they block
  13% (40% as much from enemies other than their target; the rune's aura 90770 procs on them, `ThunderAvoided`);
  Thunder holds 20% of maximum health (30% in the Thunderfield), shown as stacks of 90771. While it holds any,
  Stormstep (90773): the Hero's dodge and parry against their target's swings 3% higher (the roll's
  `OnBeforeRollMeleeOutcomeAgainst` hook). Revenge releases it all as Thunder Ward (90776, tripled by rune power,
  10 sec, what is left added) with a Thunder Strike on its target (90774: 6% of maximum health + 50% of the Thunder;
  50% AP until 2026-12-30); Thunder Clap releases it the same way, its strike on every enemy about the Hero (3% +
  25%), and lays the
  Thunderfield (93215, 16 sec). Shield Slam is not the rune's. Deafening Peal 90777, Commanding Thunder 90778.
  Three choices a slot since 2026-12-24 (picks cleared by `titan_runes_zz_three_choices_tanks.sql`): the pack, Eye of
  the Storm (22% more Thunder in the Thunderfield), Deafening Peal (9% slower attacks), Deafening Impact (the Clap's
  slowed deal 6% less physical damage); one big enemy, Rumbling Heart (a blow not avoided adds 4%, once every 2 sec;
  `ThunderLanded`), Storm Reflexes (Stormstep 7%), Commanding Thunder (Revenge's target 10% less for 6 sec); the
  release, Resounding Ward (a broken ward gives back 9% of what it absorbed, once every 6 sec; `ThunderWardBroken`),
  Rolling Front (the Clap charges 2.5% first), Revenge of the Storm (Revenge's ward 70% larger, 10 Rage). Bulwark
  Thunder, Reverberating Impact, Focused Peal, Grounding Echo (93218-93219), Heavy Peal (93220-93221) and Sheltering
  Reverberation are retired.
- **The Rune of the Wellspring** (rune 25; Healers; Chain Heal, and Healing Wave, Lesser Healing Wave or Riptide;
  reworked again 2026-12-25, `wellspring.py`). Healing Wave, Lesser Healing Wave or Riptide places the Hero's
  **Wellspring** (93190) on its target for 20 sec (renewed there, moved by one on another ally, what it holds with
  it; `WellTouch` from the Extended Options' hit script, -8004 added). Every heal of theirs on the bearer fills it
  with 100% of the heal, overhealing too, up to 600% of spell power (stored a third: rune power triples it; out of
  combat it runs dry). **Spring Burst** (`SpringBurst`, the Hero's tick): the bearer below 40% health, it heals them
  for all it holds at once (90792), up to their full health (what does not fit goes back in, read from the landed
  heal), once every 10 sec. **The pour** (`PourWell`, Chain Heal's script): Chain Heal cast on the bearer pours all
  it holds into Chain Heal's other targets (its hit list), split evenly (none: the bearer). The mark's stacks show
  how full it is (`ShowWell`). Three choices a slot (options in `WellFill`, `SpringBurst`, `PourWell`, `WellHeal`,
  the heal hook): the pour, Tidal Shelter (25% of each pour heal as a 4 sec shield), Renewing Current (25% again
  over 4 sec), Wide Spring (in Brimming Current's marker: 2 more injured allies within 12.5 yards); the
  burst, Deep Current (at 50%, 20% more), Concentrated Current (50% more), Still Waters (the Hero's heals on the
  bearer 20% stronger); how it plays, Lasting Spring (it holds 50% more), Ebb and Flow (after a burst or a pour half
  of what it spent flows back and the next Chain Heal is 50% faster, 93194), Overflow (50% of what does not fit heals
  the most injured other ally). The Riptide charge, Chain Heal's 20% on the bearer and its kept Riptide are gone.
  Flowing Waters, Widening Waters, Bursting Spring, Undying Tide, Split Tributary, Long Reach, Spillway Shield and
  Brimming Current are retired (93191-93193, 93195 with them). Picks cleared by `titan_runes_zz_extended_reset29.sql`.
- **The Rune of the Wandering Mist** (rune 26; Healers; Soothing Mist; reworked). Every heal of the Hero's on their
  Soothing Mist target while they channel it (its ticks, Vivify and Enveloping Mist woven into it, anything) spills
  over: a **Wandering Mist** (90811) heals the most injured other ally within 20 yards for 60% of it (`Wander`, from
  titan_runes_unit's heal hook; `MistHeal` its follow-ups), 15% more on an ally with the Hero's Enveloping Mist (once
  Renew). No other class's heal is woven in any more. Three choices a slot (2026-12-24): group healing, Rippling Mist
  (every fifth Mist also heals one near it for 125%, 93140), Drifting Mist (2 allies, 60% each), Jade Shelter (25% of
  every Mist as a shield, 90814); single target, Vivacious Flow (a woven Vivify 15% more), Peaceful Focus (Soothing
  Mist 75% more on an Enveloping Mist), Earthen Cocoon (a Mist below half health shields for 80%, 93142); how it
  plays, Surging Thread (a woven Vivify's Mist 50% more, once every 8 sec), Deepening Channel (every third second on
  the same ally doubles its Mist), Rolling Mist (a quick switch leaves 8 sec of ticks on the last ally, 90813, once
  every 8 sec). Flowing Currents, Gathering Mists, Clinging Mist, Comforting Veil, Lingering Mist and Enveloped Breath
  are retired (90812 and 93143 with them).
- **The caster's opener** (`OpenerTick`, `TakeOpener`; `State::Primed`, one `OpenerFlag` bit a rune). After 3 sec out
  of combat and alive, every opener is readied; one not spent in the first 15 sec of combat is lost. Each is spent by
  its rune's first trigger in the pull: Penitent Flame, Holy Fire lights at full Fervor and absolves at once (the
  Fervor kept); the Exorcist, the first Exorcism hallows with full Sanctity; the Infernal Legion, the first call brings
  4 more Wild Imps; the Hollow Congregation, Mind Flay raises 3 acolytes; the Deathcaller, the first raise is 5 Wraiths;
  Elune's Guardian, the first Starfire calls 3 owls (0.3 sec apart); the Hungering Rift, Shadow Bolt opens a Rift on
  an enemy without one (no Corruption needed) that lashes at once; the Thousand Whispers, the first Whisper lands 8;
  Astral Convergence, the first Starfire on an unlit enemy collides anyway; the Magma Heart (`OPENER_MAGMA`, in
  Elemental Mastery's place), the Heart filled to 10 Magma, lost if not erupted in the first 15 sec. Soul Harvest has
  no flag: its Fragments are set to 10 each time the opener is readied. Melee runes pay out on their first swings; these
  ten took 8 to 12 sec of dots and summons to start (the sim's 5 sec pack DPS: 400 to 2,500 before, 1,400 to 22,000
  after).
- **Changing a rune:** before level 8 the panel's Unlearn does it for free. After that, a **Runic Enhancement
  Unlearning Scroll** (910060, `titan_rune_unlearning_scroll.sql`, `item_titan_rune_unlearning_scroll.cpp`; 7,500
  Emberspark at the Keeper of the Ember) lets go of both of the active specialization's runes and their modifiers and
  opens the panel to bind again; it is kept in combat or with nothing bound. `.unbindrune [1|2]` (Game Masters, out
  of combat; with a Hero selected, theirs) does the same for one rune (1 the first, 2 the second) or both.
- **The Rune of the Unbroken Onslaught** (rune 28; Melee DPS; Mortal Strike or Bloodthirst). Either cuts a **Weapon
  Wake** through its target (6 sec); the next other melee ability (on any enemy) rips it open: 60% of a normalized
  swing to each enemy in it (up to 6), the first 25% more, 0.6 sec later. Executioner's Cut, Whirling Steel, Raking
  Passage; Overpowering Echo, Bloodletting (30% of the hit a second for 4 sec, a bleed: no armor), Aftershock;
  Relentless, Battlefield Claim, Second Wind (1% health per enemy hit, 90865).
- **The Rune of the Dawnbound Crusader** (rune 29; Healer; reworked). Dawn Vow (90891) in Beacon of Light's place;
  Judgment, Crusader Strike or Holy Shock marks its enemy (93290) and sends a **Dawn Echo** (3 sec apart; Holy
  Shock's heal echoes too). Every echo heals the most injured ally near the vow (90894: 140% of power) and strikes
  the mark (90895: 15%), the Doctrine changing the mix (`DawnEcho`). Three choices a slot (2026-12-24), healer only:
  group healing, Sunburst (2 more allies, 20% each), Dawnwave, Sacred Ground (20% a second); the Doctrines, Mercy
  (heal 145%), Aegis (heal 125% and a shield of 30% on the vow), Communion (by turns 160% with the 15% strike, then
  130% with a 100% strike: the damage it keeps); how it plays, Steadfast (25%), Searing Vow (the first trigger on an
  unmarked enemy echoes past the 3 sec limit, once every 6 sec), Passing the Torch (a moved vow healed for 40%).
  Retribution, Sunfire (96004), Dawnfire (93292), Reaffirmation, Shared Pilgrimage and Lasting Dawn are retired.
- **The Rune of the Hollow Congregation** (rune 30; Ranged DPS; Mind Flay, Mind Blast, Shadow Word: Death; v2 "The
  Congregation Grows", 2026-12-13). Mind Flay raises a **Hollow Acolyte** (creature 910122, `RaiseAcolyte`) for 20 sec,
  6 at most: it follows the Hero and casts Hollow Bolt (90923) at their target every 1.5 sec in combat, 8% of Shadow
  spell power, 10% more for each of their damage over time effects there (3 at most; `AcolyteBolt`). Mind Blast is the
  **Sermon** (`HollowSermon`): each acolyte casts its own Mind Blast (90924, 27%) and its 20 sec start over. Shadow
  Word: Death is **Last Rites** (`HollowRites`, from the Thousand Whispers' spell script's hit): every acolyte
  sacrificed, detonating on the target (90925, 55%; half to every other enemy within 8 yards). Its options, three a
  slot since 2026-12-24 (the Layout): the pack, Unholy Detonation (12 yards, the splash 75%), Twin Shadows (2 a
  Flay, their bolts 10% less), Accusation (the Sermon a scream along a line, 130% to each on it); one enemy, Rising
  Again (the 3 newest spared), Zealots (a bolt every sec, 13 sec acolytes), Litany (bolts 80% more for 6 sec after a
  Sermon); the play, Swelling Choir (7), Void Communion (Last Rites readies Mind Blast, the next Flay raises 3), Last
  Word (reworked: 14 sec acolytes the Sermon does not renew; one fading detonates for 130% of Last Rites).
  Fervor, Haunted Ground, Unison, Dissonance, Procession and Martyrdom (90926) are retired. Controlled test (v2):
  best 7,297 single, 12,052 pack (the plan's scale 1).
- **The Rune of the Shattered Sun** (rune 31; Ranged DPS; Fireball and Frostbolt; its third rework, the Mage v3
  concepts). A sun turns over the Hero (`SunBegin`, `SunTick`): the first Fire or Frost spell raises it, then Dawn
  (90951) and Dusk (90958), 8 sec each, with a 2 sec Eclipse (93265) between; 6 sec out of combat it sets
  (`SunDown`). Dawn: Fire 25% more (`SunMore`), Fireball 20% quicker (its aura's spell modifier), Fireball and Fire
  Blast sear their target and every enemy within 8 yards for 15% of the hit (Sear 90955). Dusk: Frost 25% more,
  Frostbolt 20% quicker, Frostbolt and Ice Lance strike again as Moonfrost (93266) for 30% (`SunHit`). The first
  Fire or Frost cast in the Eclipse (`SunCast`, the PlayerScript's spell cast hook) shatters it (`SunShatter`: 90%
  of spell power, 90953, every enemy within 10 yards of its target) and its school picks the next half. Fire Blast
  and Ice Lance push a half 3 sec on, once a half. Options, three a slot (2026-12-24; slots Shatter, Halves,
  Turning): Burning Ice (90957, 93267: 12% of spell power a second for 4 sec), Orbiting Shards (93273, 93268: 32% of
  spell power each), Total Eclipse (every third shatter 250% more); Kindling Dawn (93271: 6% a Fireball, 30% at
  most), Wildfire Dawn (Sear 21%, 10 yards), Midwinter (Frost 50% more at Dusk); Long Eclipse (3 sec, both halves'
  25% in it, two shatters, the second double), Blazing Dawn (93269), Howling Dusk. Cut: Warm Dawn (93272), Midsummer,
  Deep Dusk, Shattering Dusk, Twilight Ward (93270), Frostfire Eclipse (their markers retired). Ignite (12654, a
  share of hits that took Dawn's more already) takes none of its own.
- **The Rune of the Spectral Blade** (rune 32, doc "Phantom Edge"; Melee DPS; Eviscerate). Eviscerate keeps its place
  and calls a phantom behind its victim: 0.6 sec later it strikes for 70% of Eviscerate's damage as dealt (Phantom Strike
  90981: Shadow, cannot crit, triggers no poisons), sweeping every other enemy within 8 yards for 15% of it
  (`PhantomSweep`); no Energy of its own (Phantom Rush is gone: Vitality gives more instead). Three a slot
  (2026-12-24, its Catalog entry `Laid`). Burst: Executioner (25% more), Marked for Murder (the 5-point mark 50% instead
  of 25%, 10 sec, 90986), Coup de Grace (50% more below 35%). Sustained: Second Shadow (a strike again 3 sec on for
  40%), Lingering Edge (the next Eviscerate 15% more, no time limit, 91743), Thousand Cuts (3 cuts, 25% more in all,
  each sweeping a third; with Executioner both count). How it plays: Cutthroat Tempo (the next builder a combo point
  more, 91744), Perfect Ambush (2 sec, 30% more), Open Wound (a refreshing bleed instead, 35% more over 4 sec, 90983,
  the swept too). Shadow Cleave, Shadow Twin, Fatal Opening, Death Follows, Vanishing Act (90985) and Blood Price
  (91741) are cut, their markers retired. It plays on combo points, Eviscerate and the phantom only.
- **The Rune of the Wild Hunt** (rune 33; DPS with a pet; Kill Command, Bestial Wrath or Multi-Shot). Kill Command
  keeps its effect and unleashes a **Spectral Beast** (910123: the pet's look, Ghost Visual, no threat) on the pet's
  target (else the Hero's) for 10 sec, and Multi-Shot one at each enemy it hits (`HuntMultiShot`); each bites every
  1.5 sec for 11% of the Hero's ranged attack power (Spectral Bite 91132) and tears every other enemy within 5
  yards for 90% as much (raised by what raises the pet's damage and not the Hero's: `PetBonus`); its prey dead, it
  hunts on (the Hero's target, else the nearest enemy); 8 out at most (the oldest goes). During **Bestial Wrath** (on
  the pet), Kill Command recovers in 5 sec and a 4 sec beast joins every second. A bite on the pet's enemy deals 15%
  more, and Multi-Shot on a beast's prey makes its next bite there within 6 sec 20% more. Its options, three a slot
  (2026-12-24), play on the pet, Kill Command and Multi-Shot only. As a beast fades (burst): Return to Master (a
  pounce on the pet's enemy, 36% of ranged attack power, half to those within 5 yd), Final Pounce (a bite at 200%)
  or Frenzied Farewell (4 bites at 50%). Sustained: Alpha Predator (25% more), Long Hunt (13 sec, Bestial Wrath's 6),
  Scattering Volley (its marker 93157 also gives Multi-Shot one more target, 4: a spell modifier). How the pack
  plays: Call of the Pack (Kill Command sends every beast to the pet's enemy, 50% on its next bite, once every 6
  sec), Parting Howl (a fading beast takes 0.4 sec off Multi-Shot, its farewell still given; 91135, its old aura on
  the pet, retired), Volley Hunt (Multi-Shot's next bite 120%). Pack Ravager, Ghostfang (91133-91134), Pack Leader,
  Pack Tactics, Fixed Prey and Spirit Bond (93166-93167) are retired, their markers kept.
- **Five from their own dossiers** (runes 34 to 38; spells 91200 to 91298, each rune's markers 10 on from its
  first). Their numbers are shares of the ability that drives them (the dossiers' % spell power, kept in ratio);
  `.agents/plans/new-lres/` has the redesign notes.
  - **Arcane Mind** (34; Ranged; Arcane Blast and Arcane Missiles; v3, its picks reset by
    `titan_runes_zz_extended_reset15.sql`): Pressure (`Pressure`, `MindPressure` in `titan_runes_unit`'s direct and
    periodic hooks) raises the Hero's Arcane damage up to 60% as their mana falls (all of it at 20% or less; Mind
    Unbound holds it at 60%; the rune's shares of hits, Mind Echo 91202, Splitting Missiles 91208 and Arcane Ripple
    91209, left out), shown as 91201's stacks (`MindTick`) and on the tracker. Arcane Blast burns 4% of maximum mana,
    1.5% more a stack of its own debuff (36032) (`MindBurn`/`MindCast`; its CheckCast fails with no power below it);
    Arcane Blast and Missiles deal 20% more. Arcane Explosion and Arcane Barrage are no longer the rune's. Arcane
    Missiles is free (91200's cost modifier, family 3) and each missile gives 3% back (`MindMissile`). Mind Unbound
    (91207, `TeachMind`: in Evocation's place, or learned alone without it; 1 min) gives all the mana back and 10 sec
    of 91205: Arcane spells free (cost -1000%, above Arcane Blast's stacking cost), Arcane Blast instant, each echoed
    for 100% and striking every other enemy within 10 yards for 50% (`MindBlast`). Options (markers 91670), three a
    slot since 2026-12-24 (the Layout): the pack, Arcane Ripple (3 stacks or more: Arcane Blast every other enemy
    within 8 yards for 30%), Collapse (91204: Mind Unbound's splash 100%, and 150% of spell power as it ends),
    Splitting Missiles (every other enemy within 8 yards for 85%); one enemy, Heavy Blast (2% more burn and 6% more
    damage a stack), Perfect Echo (150%), Last Reserve (falling to 20%: a free 10-missile volley, 12 sec apart); the
    play, Overdraw (91203: at 10% or less Arcane Blast costs 8% of health instead, above 40%), Mind Rush (a Missiles
    channel begun at the bottom and run out, 4 sec off Mind Unbound; `MissilesFromBottom`), Long Unbound (15 sec, an
    80 sec cooldown). Steep Descent, Brink, Deep Focus (91206), Downward Spiral, Restful Missiles and Unbidden Mind are
    retired; Insight and its spells (91685-91690, 91203's echo) earlier. Arcane Missiles is the bottom-of-mana
    spell (`MindBottom`, `MindMissileMore`, `MindMissile`): at 20% or less or in Mind Unbound it deals 30% more,
    and its refund (3% a missile) comes only there and never lifts the mana above the bottom. With Astral
    Horizon, Mind Unbound no longer counts as Arcane Power: Barrage's 2% of maximum mana a charge is Horizon's own.
  - **The Splintered Crown** (35; Ranged; Frostbolt and Ice Lance; reworked three times: Frostbolt builds the
    crown, Ice Lance spends it). A Frostbolt hit (`CrownFrostbolt`, from `spell_titan_rune_frostbolt_icicle`) forms
    2 Icicles (8 waiting at most), loosed 1 sec later for 30% of its damage each (91221; 2 more with the crown already
    full), and adds 2 Splinters (`AddSplinters`: 91222's stacks, the tracker, and the ring round the Hero's back: one
    hidden aura a Splinter, 94960-94974, each its own small icicle model at its place in a loose half circle at
    shoulder height), 4 on a crit or for the empowered Frostbolt. Ice Lance (`CrownIceLance` / `LooseCrown`) looses
    the crown: an Icicle a Splinter (91223, flying from the ring 50 ms apart, the ring emptying as they go; each flies
    as its own look, 94975-94989), 36% of the crown's power each, each shattering (`CrownShatter`, 91228) onto every
    other enemy within 8 yards for 10%. The crown's power (`CrownPower`, single target first since its fifth tuning) is
    the Hero's Frostbolt: `State::CrownBolt`, each Frostbolt hit moving it a quarter of the way to that hit (every
    talent, bonus and crit in it), never less than an untalented hit (Frost spell power or half the attack power,
    times 1.3); Frozen Field takes 8% of it. A full crown
    loosed gives Cold Front (91227, a family-3 cast-time modifier; 1 charge, 3 with the Cold Front option): the next
    Frostbolt instant, worth 4 Splinters (the script reads the aura at BeforeCast, before the core drops its
    charge). Out of combat the crown refills, one every 200 ms (`CrownRestTick`). Blizzard is no longer the rune's
    (`BlizzardTick`, `CrownFormation` and `spell_titan_rune_blizzard_hit` are gone): only Frostbolt and Ice Lance build
    and spend Splinters. Its options, three a slot since 2026-12-24 (the Layout, `CrownBoltDamage`, `IcicleStrike`,
    `CrownFieldTick`): the pack, Splitting Bolt (a Frostbolt also forms an Icicle over each of the 2 nearest other
    enemies within 8 yards, 30% of it and a Splinter), Shatterpoint (the shatters 120% more, 22% of the crown's power),
    Frozen Field (a full crown lays Frost Trap's ice, 91224, for 6 sec: 21% a second, 91225, slowed 50%, 91811); one
    enemy, Deepening Frostbite (Icicles leave Frostbite, 91810, 5 stacks: Frostbolt and Ice Lance 3.5% more a stack),
    Frozen Echo (each Frostbolt's first Icicle adds a Splinter), Avalanche (the crown's Icicles 45% more); the play,
    Refreeze (the next crown starts at 4), Cold Front (3 charges), Swift Formation (96100: Frostbolt 0.4 sec faster
    every 3 Splinters). Shard Volley, Crystal Burst, Glacial Spear, Splintering Ice, Permafrost and Shatter (its freeze
    96101; `CrownWinter`) are retired; picks were kept by option.
  - **Phoenix Wake** (36; Ranged; Fireball, Fire Blast, Pyroblast and Combustion; v4, single-target burst,
    `tools/sim/runes/phoenix_wake.py`): Fireball and Fire Blast build Kindling (91252's stacks, 10 at most;
    `PhoenixFireball` 2, a crit 3; `PhoenixBlastHit` 3). Fire Blast holds 2 charges kept by the server
    (`ReadyBlasts`, `GainBlast`, 8 sec one at a time; 91251's stacks; at none the button waits the recharge,
    `ShowBlastCharges`; `spell_titan_rune_fire_blast_phoenix` refuses a cast without one and spends one AfterCast,
    after the core set its cooldown); a Fire Blast crit casts Hot Streak (48108). A Pyroblast spends all the Kindling
    (`SpendKindling` at BeforeCast; 10% more each at OnHit) and one at full Kindling calls the Phoenix (`CallPhoenix`,
    910125 diving from behind the Hero, 91242: 100% of the Pyroblast's hit, `PHOENIX_RUNE_POWER` taken out).
    Combustion becomes Rise of the Phoenix (91255, `TeachPhoenix`/`GrantAbility`, 2 min): 12 sec in the form (91253,
    the PhoenixForm look, 100% Fire crit chance), Kindling full and never spent, Fire Blast recharging 4 times as
    fast, every Pyroblast calling the Phoenix; what the Hero deals each enemy in it is kept (`PhoenixDealt`) and as
    it ends (`EndRise`) the Phoenix dives through the enemy hurt most for 60% of it (Phoenix Wake 91248), every other
    enemy struck for its own 60%. Phoenix Strike (91250) and Phoenix Flight (91254) are retired and taken back.
    Three a slot (2026-12-24, its Catalog entry `Laid`): burst Twin Phoenix (a second bird for half, 0.25 sec later),
    Phoenix Fury (the Wake 100%), Long Rise (15 sec); sustained Searing Talon 91256 (Pyroblasts 15% more on the
    target, 8 sec), Blazing Talon 91635-91636 (the dive burns 50% more over 6 sec), Pyromaniac (a Pyroblast gives a
    charge back); how it plays Ember Heart (13 Kindling), Lingering Heat (half kept), Reborn (a Pyroblast crit 6 sec
    off Rise). Searing Blast, Firestarter, Fuel the Fire, Heat Wave, Ashes to Ashes and Cinder Storm (91258) are cut;
    their markers stay retired.
  - **Flame Speaker** (85; Ranged; Flamestrike and Blast Wave, with Dragon's Breath; Fire AoE,
    `tools/sim/runes/flame_speaker.py`): a Flamestrike lays a Word of Flame where it lands
    (`spell_titan_rune_speaker_word`, `LayWord`; 94668's decals, 8 yards, 12 sec, 3 at once, the oldest goes), every
    second 4.5% of Fire spell power to every enemy in it (`WordBurn`, 94669). Blast Wave speaks them (`SpeakWords`):
    every Word within 30 yards erupts (`Erupt`, 94670, look 94677: 60%) and grows 2 yards (3 times). Living Bomb is
    no longer the rune's (`SpeakerBomb` and `spell_titan_rune_speaker_bomb` are gone). Dragon's Breath becomes the
    Inferno Sermon (94666, `TeachSpeaker`, 1.5 min; `spell_titan_rune_inferno_sermon`): a 12 yard cone (94671, 100%), a
    Word under the enemies struck; for 10 sec (94667, a Flamestrike cast-time modifier: instant) the Words burn twice as
    fast (`SpeakerTick`). Tracker: Words. Options, three a slot (2026-12-24; slots Eruption, Word, Sermon; markers
    94651-94665 by their Extended Options' index): Final Word (as the Sermon ends every Word erupts twice), Molten
    Burst (eruptions 50% more), Pillar of Flame (94672-94673, 15% a second); Fourth Word, Last Words (a Word replaced
    erupts for 40%), Kindled Ground (20% a second it has burned, 200% at most); Echoing Speech (Blast Wave 20%
    sooner), Long Sermon (18 sec), Measured Speech (new, Sermon of Ash's marker 94665: Blast Wave's cooldown 50%
    longer, eruptions 80% more). Cut: Wide Words, Searing Ground (94674), Chain Eruption, Searing Brand (96102),
    Dragon Tongue (94675-94676), Ashen Litany, Sermon of Ash. Its set is The Ashbringer (was The Bombardier).
  - **Runes 86-90** (the 86-90 dossiers, 2026-12-14; each its own section in `runes.cpp` beside its sibling rune,
    its sim in `tools/sim/runes/`). Heal and shield amounts are stored before rune power's tripling
    (`rune_power.h`), so the cards show three times the constants:
    - **Crane's Teachings** (86; Healer; Tiger Palm, Blackout Kick and Rising Sun Kick; `cranes_teachings.py`): a
      Tiger Palm hit gives a Teaching (94766, 4 at most, 20 sec). Blackout Kick spends them: a Teaching Kick
      (94767, 60% of the kick, the Hero's own damage) for each, and every kick sends a Gust of Mist (94768, look
      94769) to the most injured ally within 30 yards (225% of spell power, 20% more on the Hero's Renewing Mist).
      Rising Sun Kick heals every ally with the Hero's Renewing or Enveloping Mist within 40 yards (Rising Mist
      94770, 150%) and stretches those mists 4 sec (up to twice their length). A kick spending a full 4 Teachings
      makes its gusts 30% stronger (Thunder Focus Tea and its 94774 no longer count; Chi-Ji is out), a gust renews a
      Renewing Mist with 3 sec or less left, and Spinning Crane Kick is a Crane Spin (96001: 40% to each injured ally
      within 8 yards; a spin hitting 3 enemies gives a Teaching). Options (markers 94751-94765), three a slot
      (2026-12-24): group healing, Twin Gusts (35%), Rising Echo (60% again over 6 sec, 96002), Mist Burst (12% an
      ally, 60% at most); single target, Risen Gust (40% on an ally Rising Mist healed), Cocooning Rise (below 35% a
      shield of 60% of the heal, 15 sec apart, 96003), Crane Wings (45%); how it plays, Diligent Student (every other
      Tiger Palm gives 2, 6 at most), Quickened Lesson (Rising Sun Kick gives 1; its old instant-Vivify buff 94773 is
      retired), Turning Wheel (an extra kick 3 sec off Rising Sun Kick). Palm of the Crane (94771), Patient Lessons,
      Sharp Lesson, Sheltering Gust (94772), Renewing Gust and Deep Rising are retired.
    - **Rising Tide** (87; Healer; Healing Stream Totem and Healing Wave; `rising_tide.py`): Healing Stream Totem
      becomes the Tidewell Totem (94806, a plain summon 913870 wearing the Hero's Healing Stream Totem rank, 15
      sec, 20 sec cooldown; on the totem bar in Healing Stream's place, `totem_bar.cpp`). While it stands, heals
      the Hero casts on allies within 30 yards of it store Tide (100%, Healing Wave 200%, each Chain Heal jump its
      own heal; overhealing too; Earth Shield no longer counts), up to 1200% of spell power (stored a third), shown
      as 94807's stacks in percent. The Tidal Surge (94808, ring 94809) splits the Tide among the 6 most injured
      allies within 30 yards, the lowest getting most: as it fades, is replanted or recalled (Totemic Recall), and
      by itself (since 2026-12-25, `TideAnswers` in `TideTick`) the first time 3 allies within 30 yards of it are
      below 60% health while the Tide is at least half full (once a totem; it stands on, empty). One from a Tide 75%
      full or more also gives each ally it heals 2% of their mana. The core's multi-cast Calls skip a concealed base
      totem (`SpellEffects.cpp`). Options (94791-94805), three a slot (reworked 2026-12-25, picks cleared by
      `titan_runes_zz_extended_reset29.sql`): group healing, Living Tide (the totem's own heals store 300%),
      Breaking Wave (half the surge's overhealing a shield, 94811), Full Tide (in Spring Tide's marker: from 75%
      full, 25% more and 3% mana); single target, Wave Anchor (a Healing Wave target counts as near the totem for 10
      sec, its waves 400%), Lingering Swell (the 2 most injured healed 30% again over 6 sec, 96000), Swift Tide (a
      Healing Wave crit stores five times); when the surge lands, Rooted Spring (25 sec), Tidal Recall (a recalled
      surge 20% more), High Water (in Deep Well's marker: 2400%, 30% stronger, never by itself). Overflow, Cresting
      Surge, Undertow (94812), Wandering Spring, Cleansing Spring, Spring of Plenty (94814), Spring Tide and Deep
      Well are retired.
    - **Infernal Bastion** (88; Tank; Immolation Aura and Fiery Brand; `infernal_bastion.py`): while Immolation
      Aura burns, every melee attack landed on the Hero, dodged or parried adds an Ember (94846, 10 at most, 20 sec, 1%
      less damage taken each). Fiery Brand spends them: its target and one more enemy within 8 yards every 2 Embers are
      branded (94847, 10 sec: 30% less damage to the Hero, 0.5% of maximum health an Ember a second as Fire, 94848: 1%
      for every 2; 4% of attack power an Ember until 2026-12-30); a branded enemy dying passes its brand and time left
      to the nearest unbranded enemy within 10 yards (look 94852). A branded enemy's blows add Embers even without
      Immolation Aura, and casting the aura adds one an enemy within 8 yards (3 at most); Shear, Demon Spikes, Torment
      and Sigil of Chains no longer feed it. Options (94831-94845), three a slot since 2026-12-24 (picks cleared by
      `titan_runes_zz_three_choices_tanks.sql`): the pack, Banked Coals (14), Blazing Bastion (in the aura 15 Embers of
      1.5%), Brand Wall (brands 20 sec; 3.5% less a branded enemy near, 14% at most); one big enemy, Molten Bulwark
      (94850, 4.8% an Ember shown), Cauterize (94851), Searing Brand (reworked: the selected enemy, branded, deals 42%
      less instead of 30%; Fiery Brand's brand on its target 15 sec at least); the furnace, Aura Brand (the aura brands
      2 sec at the Embers held, unspent), Smoldering Retreat (keeps 7), Stoked Aura (6 sec longer). Searing Skin
      (94849), Fanned Embers, Smoldering Coals, Wide Brand, Brand of Ruin and Spreading Brand are retired.
    - **Coiled Serpent** (89; Ranged; Serpent Sting and Chimera Shot; `coiled_serpent.py`): each Steady Shot hit
      casts the Hero's own Serpent Sting rank on its target (triggered, free, no periodic reset so it keeps
      ticking). Sting ticks and Arcane or Steady Shot hits on a stung enemy add Venom (94886, 10 at most, gone
      with the sting): the Hero's Nature damage 2% stronger there each. Chimera Shot bites (94887: 45% of ranged
      attack power and 15% a Venom as Nature), keeps 2 and renews the sting; below 20% health it bites 25% harder and
      spends none (Kill Shot is no longer the rune's); Steady Shot at 10 Venom takes 1 sec off Chimera Shot, and for
      6 sec after a bite the sting's ticks build 50% faster. Options (94871-94885), three a slot (2026-12-24, its
      Catalog entry `Laid`): burst Gaping Fang (20% a Venom), Serpent's Patience (at 10 the next Chimera Shot ready
      and 60% harder, once every 15 sec), Festering Bite (at 10 a burn of 30% over 6 sec, 94889); sustained Coiled
      Strike (a free bite at 20%), Black Venom (at 10 the sting's ticks three times as fast), Potent Venom (new, on
      Venom Surge's marker 94884: 3% a Venom instead of 2%); how it plays Rearming Fang (7 or more: 3 sec off Chimera
      Shot, the next Steady Shot 2 Venom), Deep Coil (15 at most; every "10 Venom" stays at 10), Lingering Venom.
      Twin Fangs, Lingering Toxin, Venom Splash, Spitting Cobra (94890), Paralytic Fang (94888) and Shed Skin are
      cut, their markers retired; the rune's aura procs no more and Venom has no script (titan_runes.sql).
    - **Raptor Pack** (90; Melee; Raptor Strike and Mongoose Bite; `raptor_pack.py`): Raptor Strike rakes every
      enemy within 5 yards in front for 50% (94929), each bleeding (Raptor Rend 94927/94928, 15% of attack power
      over 6 sec) and giving Ferocity (94926, 10 at most, 20 sec). Mongoose Bite spends it: a Raptor (913900, the
      Hero's guardian, 10 sec, 5 at most) for every 2. Every 1.5 sec each leaps to a bleeding enemy within 15
      yards and rakes it and every enemy within 4 yards (94930, 16% of attack power), renewing the bleed. With the
      Wildfire Trapper bound too, Mongoose Bite throws the bombs only below 2 Ferocity. Wing Clip, Counterattack,
      Explosive Trap and Disengage no longer feed the pack. Options, three a slot (2026-12-24; slots Call, Pack,
      Hunt; markers 94911-94925 by their Extended Options' index): Matriarch (scale 1.6, her rakes 60% more), Pack
      Pounce (Mongoose Bite sends every Raptor at its target, those rakes double), Alpha Leap (Mongoose Bite calls
      Raptors only at 10 Ferocity, leaping the Hero to its target; those Raptors rake 70% harder); Pack Tactics (a
      leap every 1.2 sec), Savage Rakes (new, Wide Rake's marker 94911: rakes 20% more), Marked Prey (Raptors leap
      first to the last Raptor Strike target, 50% harder); Torn Flesh (2 Ferocity an enemy already bleeding), Primal
      Bond, Long Hunt (18 sec). Cut: Wide Rake, Deep Rend, Blood Frenzy, Blood Scent, Feeding Frenzy (94933),
      Circling Pack (96600), Bloodlust; Alpha Leap's stun (94932) is gone. The rune aura's script
      (`spell_titan_rune_raptor_pack_aura`) stays, proccing nothing, while the world database names it.
  - **Radiant Blade** (91; Melee, Paladin; Crusader Strike, Judgements, Divine Storm and Holy Shock; 2026-12-16;
    `radiant_blade.py`, art `build_radiant_blade_art.py`, `spells/PAL_RadiantBlade/`): Crusader Strike and
    Judgements give 2 Divine Guidance (95486, 10 at most, 20 sec; look 95487 at 5 or more), any other melee ability
    1 a cast; a Judgement also Sears its target (95496, 10 sec). Divine Storm spends it all: 0.5 sec later the
    Radiant Echo (95488, look 95489) hits every enemy within 8 yards for 100% of Divine Storm's average hit plus 15%
    a Guidance spent, as Holy. Crusader Strike at 5 or more calls a Radiant Blade (fall 95495, 0.45 sec later the
    strike 95494 on the target and 95501 within 5 yards, 70% of power). Holy Shock becomes Light Sear (95490, 6 sec,
    18% base mana): a Searing Lance (95491, 110%, counts as Holy Shock) on a lone enemy, a Sunburst (95492, look
    95493) on it and every enemy within 8 yards among others (50% of the Lance, 5% less an enemy past the second,
    25% at least), both on a Seared one; 4% more a Guidance held. Power is the higher of Holy spell power and half
    attack power. A hybrid rune (three choices, 2026-12-24; slots Pack, Target, Guidance; markers 95471-95485 by
    their Extended Options' index): Twin Echo (60%), Searing Echo, Scorched Ground (95499/95500, 4% of the Lance a
    second); Exposing Light (95498, 20%), Piercing Lance (40%), Consuming Light (up to 5 Guidance, 42% each);
    Boundless Guidance (15, 35% an Echo Guidance), Crusader's Calling, Patient Light. Cut: Judged by Light, Guided
    Fervor, Blade Tempest, Mending Echo (95497), Wide Sunburst, Echoing Sear.
  - **Veilblade** (92; Melee, Rogue; Blade Flurry and Vanish; 2026-12-22; `veilblade.py`, plan
    `.agents/plans/veilblade`): Blade Flurry becomes Secret Technique (95526, 2 min, 15 sec): generators that hit give
    5 combo points; damaging finishers strike up to 5 more enemies within 10 yards in its front half for 50% of their
    hit (95528, no crit), Rupture lays a Veiled Rupture (95530/95531) of 50% of its bleed on them; finishers cost 20%
    less Energy (refunded after the cast); no positional rules (`FreesPosition`). Vanish becomes Predator's Fury (95527,
    Shadow Stalker once; 90 sec, 15 sec, 15% more damage), from any side (the stealth abilities out of Stealth no
    more: `FreesStealth` gone, Garrote and Premeditation out of `RUNE_FREED`). Each combo
    point a finisher spends takes 1 sec off both cooldowns (`VeilCast`). Generators: Sinister Strike, Sabre Slash,
    Backstab, Hemorrhage, Ghostly Strike, Gouge, Ambush, Garrote, Shiv, Mutilate (its hits give no points of their
    own), in Cat Form Claw, Rake, Shred, Mangle (Cat), Ravage and Pounce; spenders: Eviscerate, Envenom, Rupture, Deadly
    Throw, Slice and Dice, Kidney Shot, Expose Armor and Crimson Tempest, in Cat Form Rip, Ferocious Bite, Maim and
    Savage Roar (`spell_titan_rune_veilblade`, titan_veilblade.sql). All three abilities work in Cat Form. Options
    (markers 95511-95525, three a slot since 2026-12-24): the pack: Crimson Tempest (95536 in Slice and Dice's place, 35
    Energy: Crimson Haste 95539, 30% attack speed for 6 sec + 3 a point; and every finisher, its own too, lays a stack a
    point on its target, 10 at most, 4 sec + 2 a point, every 2 sec 2% of attack power a stack there, small,
    95537/95538, `CrimsonBleed`; during Secret Technique on 5 more enemies ahead at 4% a stack, which carries the AoE),
    Death from Every Direction (3 within 8 yards, 40%), Sweeping Shadows (95529, 3 enemies, 60%); one enemy: Predator's
    Opportunity (20% Energy back, 12% more), Veiled Mark (95540, 35% more from the Hero for 15 sec, passed on at death
    to the next hostile target), Crimson Opening (95532/95533, 60% over 6 sec); the windows: Relentless Tempo (10 Energy
    at 5 points), Lingering Shadows (2 sec more a 5-point finisher, 12 at most), Quickened Veil (each point spent 1.5
    sec off both, not 1). Retired: Throat Slit, Crimson Crescendo (95534/95535), Fan of Blades, Severance, Veil of Blood
    (95541), Final Performance (95542). Its shares are of the hit as dealt, the Rogue tuning in it
    (`VEIL_ROGUE_TUNING`). The replaced abilities' talents carry over: Elusiveness (whatever cuts Vanish's 3 min) the
    same share off Shadow Stalker's 90 sec, Master of Subtlety and Overkill as from Stealth (`StalkerTalents`); Improved
    Slice and Dice, its glyph and set bonuses on Crimson Haste's time, Cut to the Chase renewing it (`CrimsonHasteMs`).
  - **Scarlet Craving** (68; Melee, Rogue; Rupture; 2026-12-23, the Nightmantle rebuilt, then its Cravings and
    Scarlet Clones dropped; `scarlet_craving.py`, plan `.agents/plans/nightmantle-rework`): each different bleed of the
    Hero's on an enemy (mechanic bleed, each first rank once whatever its stacks: `BleedCount`) makes their bleeds on it
    deal 20% more (15% until 2027-01-01; `CravingBleedMore`: the periodic damage hook, and the runes' own bleeds'
    ticks); Open Wounds (94046, on the Hero) shows the count on their target, renewed every 500 ms in `StrikerTick`.
    Shadow Dance becomes Bloody Dosage (95560, 1 min, 10 sec, `spell_titan_rune_bloody_dosage`): while it is up, every
    poison the Hero casts (weapon procs, Assassin's Edge) is turned in its cast's check
    (`spell_titan_rune_bloody_poison` on every rank of Instant, Deadly and Wound Poison) into its Bloody copy
    (95561-95585, `BLOODY_POISONS`: Physical, mechanic bleed, Rupture's red, the family flags kept so poison talents
    still apply, boosted as Rogue spells): Deadly Poison's bleeds as it poisons (the poison's doses already on the enemy
    join it), Instant and Wound Poison's hit bleeds over 4 sec (Wound's healing cut dropped). Envenom eats converted
    Deadly Poison as its own (the flags kept), and the copies add Venomweaver Toxin as their poisons (on
    spell_titan_rune_extended_hit, `UnbloodiedPoison`), though as Physical they miss Cruel Venom's Nature bonus. Three a
    slot (2026-12-24, its Catalog entry `Laid`): burst Hemorrhagic Fever (bleeds 20% more during it), Red Harvest
    (Dosage ending: 80% of attack power a bleed, 94052), Blood in the Water (25% more below 35% health); sustained
    Serrated Edge (generators bleed 25% over 6 sec, 20% until 2027-01-01, 94050/94051), Sanguine Pact (30% a bleed, was
    25%), Virulent Blood (poisons' bleeds 30% more); how it plays Quickened Dosage (40 sec cooldown), Lingering Dosage
    (15 sec), Sanguine Toxin (each counts 2). Lacerate (95586/95587), Deep Gash, Open Veins, Crimson Fuel, Bursting
    Veins and Blood Frenzy are cut, their markers retired. Shadow Ambush (94049) retired: taken back where held, Ambush
    given back. Plan: own spells 0.5, Rupture and the Bloody poisons amplified. Picks cleared by
    `titan_runes_zz_extended_reset25.sql`, then `reset26`.
  - **Astral Horizon** (37; Ranged; Arcane Barrage with Arcane Blast or Missiles; its fourth rework, Astral
    Charges): an Arcane Blast hit gives an Astral Charge (`HorizonBlast`; 91661's stacks, each a small Star circling
    the Hero, hidden auras 94940-94946 with the orbit's new `phase`), a finished Arcane Missiles channel 1
    (`spell_titan_rune_arcane_missiles_channel`, `HorizonMissiles`); up to 5, fading 20 sec after the last
    (`HorizonTick`). Arcane Barrage spends them all (`HorizonBarrageCast`): 25% more a charge (`BarrageMore`), and
    with one or more 50% of its hit to every other enemy within 8 yards (Astral Cleave 91263); at 5 a Starburst
    (`HorizonBarrageHit`, `Burst`: a Star 91261 following the target, 2 sec later 25% of the hit within 10 yards,
    91265, look 91269). In Arcane Power (taught as 94947 to a Hero without it, `TeachHorizon`) Barrage counts as
    fully charged and spends nothing (`HorizonPower`). Options, three a slot (2026-12-24, its Catalog entry `Laid`):
    burst Empowered Cleave (110% in Arcane Power), Endless Power, Bigger Starburst (40%); sustained Star Field
    (91266-91267, 5% of the hit a second), Ricochet (Star Bolt 91262, 30%), Wide Barrage (80%, 10 yards); how it
    plays Quick Start, Focused Barrage (35% a charge, the cleave 20% less: the boss pick), Recharged Power (6 sec).
    Deep Charge, Overcharged Blast, Missile Charge, Steady Charge, Afterglow and Free Power are cut. Place Star
    (91268) is retired: `TeachHorizon` takes it back and puts Arcane Barrage on its buttons; 91660, 91662-91665 and
    91264 are retired. Picks reset by `titan_runes_zz_extended_reset18.sql`.
  - **Guiding Light** (38; Healer; Prayer of Mending, Flash Heal or Greater Heal; reworked as a tank healer's):
    Prayer of Mending places the Guiding Star (91281) instead of its prayer: a pulse every 2 sec (45% of a Prayer of
    Mending), 10% more a pulse on the same bearer up to 30% (kept by a new star on them: `GrownPulse`,
    `StarPulseNow`); only Greater Heal on another ally moves it (0.5 sec on the way, at most once every 3 sec,
    shielding the new bearer: Guiding Ward 91711), and Greater Heal on the bearer heals 15% more. Three choices a
    slot (2026-12-24): group healing, Starburst Farewell (the star's end: 60% of the grown pulse on the bearer and all
    injured near them), Shared Light (55%), Seeking Light (every other pulse 120% to the lowest near the bearer);
    single target, Rising Star (growth up to 90%), Sheltering Light (35%), Steady Light (25%); how it plays, Steady
    Passage (a move keeps the growth), Trail of Light (a move heals 3 near the old bearer for 35%), Quickened Light
    (Greater Heal on the bearer 40% more and a pulse at once, every 4 sec). Desperate Light, Lingering Light (91710),
    Final Benediction, Afterglow (91287), Parting Grace (91288-91289) and Greater Farewell (96104) are retired. Its
    sim moves the star now: Greater Heal on the most injured other ally 6 sec after the star came.
  - **Elune's Guardian** (39; Ranged; Starfire): a Starfire hit calls a lunar owl (91301, 3 waiting at most) that
    dives 1 sec later for 30% of its damage (91302; Lunar Wound 91303). Starfire on its Moonlit Prey calls the owl
    back (Wrath, Moonfire and Hunter's Mark no longer play a part).
  - **Astral Convergence** (40; Ranged; Wrath and Starfire; its rework made it the druid family's AoE rune):
    Wrath's Sunlight (91321), Starfire's collision (91323, 100% of Arcane spell power, 90% of it on every other enemy
    within 8 yards: `Collide`) and Moonlight (91322), Wrath's flare (91324, 40% of Nature spell power, 75% of it on
    every other enemy within 8 yards) and fresh Sunlight; 5 enemies marked at most. The spell power is never less than
    the known Starfire rank's average damage (`ConvergencePower`), with the school's damage done bonuses. The first
    rune with its **Extended Options**: 5 choices a slot (`RuneDef::Choices`), markers 91600 + slot * 5 + choice
    (91330-91338 retired; the old three stay first in each slot, so saved picks keep their meaning), new spells 91615
    (Starfall Shards' shard, once Flame Eclipse) and 91619 (Lunar Aftershock; 91616-91618, Frozen Eclipse, Insect
    Renewal's haste and Astral Ward, retired with the rework, Lunar Aftershock and Total Eclipse in their slots).
    Eventide's fields overlap (`EventideField`, 4 at most). It no longer reads Moonfire, Insect Swarm, Lightning Bolt,
    Flame Shock or Frostbolt: a collision with no other enemy within 8 yards deals 30% more instead. Three a slot
    (2026-12-24, its Catalog entry `Laid`): burst Perfect Alignment (30% more), Converging Skies, Lunar Aftershock;
    sustained Eventide (10% a second), Astral Rupture (a flare deals the rupture's next tick at once and shortens it a
    tick), Solar Return (100% more); how it plays Crossed Horizons, Long Twilight, Steady Orbit (the next Wrath or
    Starfire 50% faster, 91327). Starfall Shards (91615), Dawn Chorus, Shared Light (its unit hook gone), Lunar
    Dominance (91328), Solar Scorch (96200, 96201) and Total Eclipse are cut, their markers retired.
  - **Extended Options, Arcane Mind, Phoenix Wake, Astral Horizon, Guiding Light**: markers 91670
    (Mind), 91620 (Phoenix), 91645 (Horizon), 91695 (Guiding), each + slot * 5 + choice (their first nine blocks
    retired), and their new spells after them (25 ids a rune). The rule: cores take the document's numbers where they
    raise ours (Phoenix host 55%, Guiding arrival two pulses, Horizon's two-bolt launch; Arcane Mind's 40% missiles stay
    above its 30%); the nine first options keep their tuning; the interactions and new options follow the
    document, a "% spell power" through `RunePower` (spell power, never less than the core spell's known rank's
    average; the school's damage bonuses), or as a share of the rune's own pulse or bolt where it has one.
    The other abilities reach them through `spell_titan_rune_extended_hit` (Lightning Bolt, Frostbolt, Lava Burst,
    Scorch, Arcane Shot, Fire Blast, Chain Heal, Holy Shock; Evocation's script retired); Starfire, Arcane Blast, Arcane
    Explosion, Arcane Barrage and Pyroblast through their rune scripts. "Castable while moving" is instant (Mind
    Flow 91685, the next Arcane Blast).
    - Arcane Mind (v3): see its entry above; its options no longer reach other classes' spells.
    - Phoenix Wake: three a slot since 2026-12-24, see its entry above. v3's Nest (91642-91643), Nest Call
      (91257), Scorched Path (91244-91245) and Healing Ashes are retired.
    - Astral Horizon (v4, its picks reset by `titan_runes_zz_extended_reset18.sql`): see its entry above.
    - Guiding Light: Greater Heal's ward 91711; 91710 is Lingering Light's glow (once the Renew trail). Earthen Star,
      Moonlit Star, Chain Guidance, Holy Passage, Tidal Farewell and Renewed Farewell (other classes' spells) are gone.
  - **Extended Options, Spectral Blade, Elune's Guardian, Hollow Congregation**: markers 91720 (Blade), 91745
    (Elune), 91770 (Hollow), new spells after each block (Blade 91735-91744, Elune 91760-91764, Hollow 91785-91788;
    Renewed Witness reuses Shadow Mend's heal 90926). Picks whose options left are cleared once by
    `db-characters/titan_runes_zz_extended_reset.sql` (Hollow's Congregation and Command slots; Elune's Moonlit
    Pursuit). The helpers they share with the later sections are declared before the Hollow section.
    - Spectral Blade: reaching 5 combo points marks the target (6 sec; Backstab no longer does, and
      `spell_titan_rune_marked_strike` is gone), the phantom spends it for 25% (Marked for Murder 50%); after the
      phantom, Phantom Opening 91742 (the next combo point builder -10 Energy). 91735-91740 (Phantom Wound, Frost and
      Flame Phantom, Corrupted Blade) are retired; 91743 is Lingering Edge now. Patient Killer is Perfect Ambush.
    - Elune's Guardian (its rework): owls 50% of the Starfire (75% until 2026-12-22), every strike cleaving 12% to every
      other within 6 yards (30%, then 15%); the first strike lays Moonlit Prey 91760, which a Starfire (no longer Wrath)
      spends for the return strike 91761, 30% of spell power (`OwlReturn`); Moonfire and Hunter's Mark no longer
      count. Watchful Flight is Lunar Flock. Three a slot (2026-12-24, its Catalog entry `Laid`): burst Moonpiercer,
      Talons of Night (50% more below 35%), Gathering Flight (owls hold for 3 or 4 sec, then dive 35% harder; the hold
      decides when they dive, Swift Judgment's and Patient Vigil's delays not added); sustained Twin Moons (the return
      strike calls an owl at 20% and the next Starfire 10% more, 91308), Lunar Wound (80%), Lunar Flock (3 strikes at
      50%); how it plays Swift Judgment (0.1 sec, the next Starfire 15% faster, 91304), Patient Vigil (3 sec, 30%
      more), Guiding Wings (every fourth owl). Silver Wings, Elder Sentinel, Watchful Owl, Sun and Moon, Hunted by
      Moonlight and Elune's Chosen are cut, their markers retired. Frostfeather, Lunar Guidance, Command the Hunt,
      Twilight Hunt and Hunter's Pursuit are gone (`OwlShot`, Exposed Prey 91764 and Moonfrost 91763 retired).
    - Hollow Congregation (a redesign): 5% more an echo tick for each distinct damage over time of the Hero's on its
      target (5 at most); Shadow Word: Pain patch 91785-91786 at a barrage's end (`BarrageDone`), Corruption split on
      the first bolt (`HollowBolt`). Gathering, Lasting Echoes, Fervor, Shadow Mend and Swift Command are gone; Last
      Word moved to Command. Haunted Ground stays put (50 yards), Possession follows its target (one an enemy: the
      echo AI's GetGUID); Devouring Command and Frostbound Sermon (`HollowStrike`).
  - **Extended Options, Splintered Crown, Duelist, Ember's Wrath** (redesigns; their picks cleared once by
    `titan_runes_zz_extended_reset2.sql`): markers 91795 (Crown), 91820 (Duelist), 91845 (Ember's), new spells after
    each. Our cores' numbers stay where above the document's (the Icicle's 30% of the Frostbolt, Pistol Shot's 60%,
    Cinder Wound's 150% AP + 100% SP); the Duelist takes its cadence (every third Slash) and 10 Energy.
    - Crown: since reworked again (Splinters and the Crown Volley, above).
    - Duelist: since reworked (2026-12-24, its own entry below).
    - Ember's: Searing Wound 91860 (was Searing Shred), Rip's extension, Fire Blast's wound copy (`SpreadCinder`);
      Burning Claws is Blazing Strike. Phoenix Scar (91863) in the dot script's removal. No Flame Shock, Pyroblast or
      Icy Touch: Kindled Claws, Flashpoint, Smoldering Rake, Searing Rend and Cauterize (91864) play on the wound,
      Rake and Blazing Strike; Ember Rush gives 10 Energy back.
  - **Extended Options, Whitefang, Ursoc's Champion** (redesigns; their picks cleared once by
    `titan_runes_zz_extended_reset3.sql`): markers 91870 (Whitefang), 91895 (Ursoc's), new spells after each; our
    cores' numbers kept (the shatter's 150% of attack power; the guard's 30% and 6 sec, the impact's 75% plus all
    absorbed).
    - Whitefang: Frozen Wound is Winter Wound's dot (91444) left by a Mangle shatter; a second Icy Touch on the
      prey empowers it (`PreyChilled`). Lingering Frost 91887 and Cold Pursuit 91888 (was Clawing Cold) are spell
      modifiers (druid family). No Frost Shock, Flame Shock, Frostbolt or Moonfire: Brittle Bones (Frost Fever cashed
      in, 91885), Winter's Echo (91886), Stalking Chill, Pack Prey, Rime Trail, Feast of Winter (91889); the
      Frostcaller set is The Stalker.
    - Ursoc's: the impact is `Release(player, left, scale)` (Maul through `MaulRelease`; Unbroken Champion from
      `GuardTick` at the guard's end); Ursoc's Mark 91910 (now left by the impact). No Earth Shock, Thunder Clap,
      Regrowth or Rejuvenation (Earthen Fury 91913 retired; `UrsocAbility` gone): Heavy Paws, Ursine Quake (91914,
      slow 96202), Bark Mantle, Hibernating Heart (96203), Rooted Stance (91917). Ancient Hide, Lasting Stand, Moving
      Mountain, Ursoc's Bite, Mountain's Roar, Earthbreaker, Enduring Champion, Challenger's Roar and Unbroken are gone.
  - **Extended Options, the updated compendium's (Sanctified Paragon, Stormreaver, Red Communion, Primal
    Worldwarden)**: 91920-91999 being full, the blocks go on at 93000 (Red Communion 93000, Primal Worldwarden 93025,
    Sanctified Paragon 93050, Stormreaver 93075; 25 ids a rune); "our own spells" now end at 94000
    (`patch_spells.OWN_SPELLS`, `hero_resources.cpp` OWN_END). The tank runes' markers move with them
    (`tank_runes.h`); their other abilities reach them through `spell_titan_tank_extended`, their needs are in
    runes.cpp's ModifierNeeds by number. The Paragon plays on its own aura only (no Judgment, Crusader Strike, Holy
    Shock or Shield of Righteousness lines): `ParagonTick`, `ParagonAwaken`, `ParagonDawnward`; Bastion of Faith and
    Weight of the Unworthy need a damaging Manifestation (Condemnation or Radiant Pulse). The Stormreaver's:
    `StormAbility`.
  - **Hungering Rift** (49; Ranged; Shadow Bolt, Corruption), **Howling North** (50; Melee; Howling Blast,
    Obliterate), **Trueshot** (51; Ranged; Aimed Shot): the updated compendium's, blocks 93300, 93325 and 93360 (the
    rune, its 15 markers, its spells), their own icons (icons/spells/Ability_Rune_HungeringRift, _HowlingNorth,
    _Trueshot, and large/). The Rifts (its rework: up to 3, a new one past them closing the
    oldest; `OpenRift`, `CloseRift`, `RiftTick`, `Lash`, `RiftHit`) live in the Hero's state with their aura 93316 on
    each host; each lash strikes the host and every Corruption target within 8 yards of it (30%). Seed of
    Corruption's detonation (`spell_titan_rune_seed_detonation`, -27285: `SeedCorruption`, `RiftSeed`) leaves the
    Hero's Corruption on every enemy it strikes and opens a Rift on the seeded one; Collapsing Rift 93324 (Siphon
    Conduit's heal 93323 retired). A host below 25% health is lashed every 1.5 sec; Immolate, Haunt, Shadow Word:
    Pain, Curse of Agony, Death Coil and Drain Soul no longer play a part. Its options, three a slot (2026-12-24):
    Glutton's Echo (every third lash 30% of spell power to the Corrupted), Seeded Ground (a Seed detonation's Rift,
    opened or renewed, lashes at once for 80% more; Brood Maw folded in), Collapsing Rift (36%); Gaping Maw (60%
    within 12 yd), Devouring Maw (45% on the host), Lingering Torment; Open Wound (8% a lash in a row, 24% at most),
    Endless Appetite, Lingering Rift (10 sec). Brood Maw, Rending Maw, Starving Maw, Fourth Mouth, Corrupt Anchor and
    Last Gasp (93320-93321 with Rending Maw's strike) are retired.
    Howling North (`NorthHit`, `NorthGale`, `NorthStorm`, `NorthTick`) marks with Northwind 93341, and a marked
    enemy's death freezes the ground (93344, its tick 93345; `NorthFallen`); its options, three a slot since
    2026-12-24: the pack, Deepening Cold (the gale 5% more each second marked, 100% at most), Eye of the Storm (60%),
    Shattering Sentence (15% of each storm hit to every other enemy within 8 yards); one enemy, Rimeblade (45% AP,
    piercing for half), Glacial Edge (35%), Winter's Return (40%); the play, Winter's Herald (reworked: 8 sec after the
    storm the gale 200% harder, whipped full by the first Howling Blast, Icy Touch or Frost Strike), Relentless North,
    Deep Winter (new: Gale Force up to 8); Trueshot (v2, 2026-12-13: the single-target
    hunter rune) is taught in Rapid Fire's place (95463, instant, 20 sec; `TeachTrueshot`, which also takes back
    v1's windups 93376-93377 in Aimed Shot's place); Steady Shot and Arcane Shot give Aim (93383,
    `TrueshotAimShot`) and load plain arrows (2026-12-14: Arcane Shot 3, a critical Steady Shot 2; `LoadQuickArrows`,
    Snap Shot: at the held Aim's strength), Aimed Shot spends it (`TrueshotDamage`) and loads an arrow of that
    strength (`TrueshotLoad`; a full quiver swaps out its weakest for a stronger one; shown as Loaded Arrows 95464),
    and Trueshot's script looses them all at its target 0.2 sec apart (93382 each,
    `ReleaseTrueshot`, `LooseArrow`). Trueshot leaves Exposed Target (93378: the next Arcane Shot 20% more and an
    arrow more), and a 5-Aim Aimed Shot charges the next Trueshot with 30% of ranged attack power as Arcane (Charged
    Payload 93380). Three a slot (2026-12-24, its Catalog entry `Laid`): burst Full Quiver (7 arrows), Perfect Shot
    (arrows 25% more), Executioner (60% more below 35%); sustained Steady Hand (an Aim 22%), Follow-Up Shot, Marked
    Weakness (two Arcane Shots, 75%); how it plays Snap Shot, Focused Aim (8 Aim), Quick Recovery. Rapid Reload,
    Overflowing Aim, Arcane Arrow, Splintering Arrow (93381), Deadeye (93385) and Steady Recovery (93384) are cut,
    their markers and spells retired.
  **The Rune Rework** (2026-11-29): every rune redesigned to a target band from the combat simulator (design docs in
    `.agents/plans/rune-rework/`, one per rune, with its simulator prototype; `tools/sim` models each). Every saved pick
    of runes 22-26 and 29-66 was cleared by `titan_runes_zz_extended_reset10.sql`. Twelve new runes, their spells 93600
    + (rune id - 55) x 30 (30 each), their own painted icons (icons/spells/Ability_Rune_<Name>, and large/): **Crimson
    Tempo** (55; Warrior; Mortal Strike or Bloodthirst: Beats from different strikes, a Crescendo Wave over the pack),
    **Festering Host** (56; Death Knight; every 2nd disease tick and Scourge Strike raise Festering Ghouls, 25 at most,
    creature 913560 (`RaiseHusk`, `HostDiseaseTick`; `HUSKS_GUARD` 25: a new one replaces the oldest), that Death Coil
    and Blood Boil consume for 25% more apiece, Death Coil also 60% AP a Ghoul (2026-12-17, its Ghouls' swings 16% to
    12% AP, 10.8% on 2026-12-21, 9% on 2027-01-01) (`HostFeast`, `HostCoil`, `HostHit`); 8 Ghouls out frenzy on their
    own (150% faster for 5 sec, once every 30 sec), and a Death Coil eating 5 is a full feast, a 3-coil disease volley
    (`HostVolleyHit`; since 2026-12-24 a coil diseases only an enemy with none of the Hero's diseases). Three a slot
    (2026-12-24): burst Plague Volley (20%, a Ghoul a coil), Bursting Feast (20% AP), Endless Frenzy (12 sec, 8 Ghouls);
    sustained Plagueborn (its Ghouls 5 sec), Gnawing Ghouls (also 0.1 sec off the frenzy's wait a swing), Swollen Ghouls
    (50%); how it plays Shambling Horde (3), Runic Feast, Corpse Echo (10%). Enduring Ghouls, Gluttonous Feast, Grave
    Feast, Frenzied Feast, Ebon Plague and Restless Legion (its cooldown script with it) are cut. Ghoul Frenzy and Army
    of the Dead are no longer the rune's (`HostArmy`, Restless Legion and `titan_runes_restless_legion` are gone;
    `spell_titan_rune_ghoul_frenzy` does nothing now); reworked again 2026-12-07, picks cleared by
    `titan_runes_zz_extended_reset13.sql`), **Returning Glaive** (57; Demon Hunter; Throw Glaive anchors, Chaos Strike
    charges, Recall Glaive tears back through the line; since 2026-12-24 three options a slot: Wide, Ricochet and
    Shattering Recall (4 Charges, 55% around); Rending Recall, Twin Glaives, Whetted Edge; Barbed Anchor, Deep Anchor (7
    Charges, 28% AP each), Rebound Throw), **Condemned** (58; Warrior; Rend marks, strikes carve Wounds, Execute passes
    the Sentence; three a slot: Public Execution, Twin Gallows and Bloodbath (new); Heavy, Bleeding and Final Sentence;
    Patient Blade, Wrathful Oath, Cruel Strikes), **Final Verdict** (59; Paladin; Zeal from Crusader Strike, Divine
    Storm, Exorcism and Hammer of Wrath, a crit Crusader Strike one more, spent by Judgement; three a slot: Storm
    Verdict, Consecrated Verdict (new, its ground 97000, ticks 97001), Storm of Zeal; Exorcist, Crusader and Echoing
    Verdict; Swift Judgement, Fervent Strikes, Hammer's Sentence), **Sworn Aegis** (60; Paladin tank; the Oath takes a
    share of the party's damage into a Burden that Avenger's Shield turns into wards; Holy Shield's blocks speed
    Avenger's Shield, no other class's spells; its strike 1% more for every 10 Defense rating since 2026-12-30, 30% at
    most, `DefenseMore`), **Ashen Pyre** (61; Warlock; Immolate raises a Pyre, Cinders from Incinerate and Shadow Bolt,
    Conflagrate collapses it; three choices a slot since 2026-12-24, picks cleared by
    `titan_runes_zz_three_choices_hybrid_b.sql`: the pack, Wildfire 65%, Rain of Ash, Smoldering Ash 70%; one enemy,
    Cataclysm 35%, Kindled Soul 4% a Cinder to 20%, Roaring Pyre 150% more at 3; the rhythm, Deep Pyre 7, Rekindle 3,
    Chaos Collapse 45%; Dry Tinder and its aura's crit script, Fanned Flames, Smoldering Brand, Updraft 93804, Soul Ash
    93805 and Ashen Brand retired), **Silver Aegis** (62; Priest healer; broken shields give Vigils, Penance spends them
    as a group shield; Penance's bolts lay Wards, and once a minute Power Word: Shield on an ally below 35% fills the
    Vigils), **Rising Dragon** (63; Monk; different strikes coil a jade dragon that Rising Sun Kick releases), **Soul
    Reliquary** (64; Demon Hunter tank; Soul Fragments torn from the pack, eaten for heals), **Thousand Whispers** (65;
    Priest; v2 "Contagion of Madness", 2026-12-13: Whispers from Shadow Word: Pain, Mind Flay and Mind Sear, each 3%
    more of the Hero's Shadow damage on that enemy (`WhisperTaken`); at 10 the mind Breaks, Psychic Shatter 93924 and 3
    Whispers leaping to those near, Broken Mind 93927 for 12 sec; Mind Blast's Psychic Tide strikes with them and adds 3
    to all around; Shadow Word: Death's Final Whisper 93926 spends them; controlled test best 7,401 single, 24,840 pack,
    the plan's scale 1; three a slot since 2026-12-24, below) and **Seraphic Form** (66; Priest/Druid healer; a
    permanent seraph: crit heals light Radiance that Seraphic Flare, Guardian Spirit's button, spends; a party-wide save
    every 5 min; it needs Guardian Spirit only since 2026-12-28: Tree of Life stays the Hero's own, the look button
    93953 that stood in its place is taken back and the seraph wears its wings).
    - The Rising Dragon in three choices (2026-12-24; single target; slots Dragon, Coils, Flow; markers 93841-93855
      by their Extended Options' index; `rising_dragon.py`): Dragon's Spirit (serpent 7.5% of attack power),
      Serpent's Wake (175% more), Dragon's Breath (50%); Coiling Dragon (93858/93862, 15% over 6 sec on every enemy
      within 8 yards of the target), Dragon Scales (new, Blackout Combo's marker: 7% a Coil instead of 2%), Inner
      Peace (50 Energy and 3 combo points); Unbroken Flow (repeats add a Coil, no more 3% a Coil), Tiger Flow, Fists
      of the Dragon. Cut: Blackout Combo, Crane Flow, Greater Dragon, Twin Dragons, Blackout Strike (93860), Dragon
      Combo (into Inner Peace), Ancient Dragon.
    - Their own-kit options (no other class's spells; spells 96300-96309, 96400-96408): Crimson Tempo's Rolling
      Thunder (a second Crescendo at 50%; Accelerando cut with its three a slot, 2026-12-24); the Festering
      Host's Plague Volley (the feast's coils 20% more, a Ghoul each; Grave Feast, 96307, and Restless Legion cut
      2026-12-24); the Returning Glaive's Dancing Anchor, Barbed Anchor, Ricochet
      Recall, Shattering Recall (a stun at 5 Charges), Whetted Edge (4% crit a Charge, 96308), Rebound Throw and Glaive
      Frenzy (3% attack speed a Charge, 96309), with a crit Chaos Strike adding 2 Charges and a full recall when the
      Anchored enemy dies (Eye Beam and Fel Rush out); the Condemned's Headsman's Due, Bloodsworn Oath and Wrathful
      Oath (every other Rend tick carves a Wound, no longer Overpower or Whirlwind); the Final Verdict's Hammer's
      Fervor, Storm Verdict and Hammer's Sentence (in place of the seal, Consecration and Avenging Wrath options);
      the Sworn Aegis's Many Hands, Returning Burden, Renewed Aegis, Oathbound (96402), Vow of Shelter and Humbling
      Aegis (93771; 93772 removed); the Ashen Pyre's Fanned Flames and Roaring Pyre (for the Searing Pain and Doom
      options); the Silver Aegis's Passing Ward, Penitent Vigil and Heart of the Nova, in three choices a slot
      (2026-12-24): group healing, Radiant Penance (35%), Passing Ward (30%), Mending Penance (70%); single target,
      Tempered Ward (15%), Heart of the Nova (125% a Vigil, its own 800% cap), Hallowed Ward (45%); how it plays,
      Steadfast Vigil, Swift Penance (8 sec, its bolts' Wards 100%), Penitent Vigil (Layered Ward, Shared Ward, Deep
      Vigil, Echoing Vigil, Last Vigil and Wide Nova retired); the Rising Dragon's Dragon's Spirit (96400, its
      serpent 96401; for the Storm, Earth, and Fire link);
      the Soul Reliquary's Death Harvest, Rekindled Souls, Thorned Harvest, Full Reliquary and Soul Shroud (93890; for
      the Metamorphosis and Blur options); the Thousand Whispers' Echoing Pain and Deep Flay (for the Vampiric Touch
      and Devouring Plague options); the Seraphic Form's Afterglow (96403), Ascending Light (96407-96408), Guardian's
      Grace (96406), Blessed Echo (96404) and Radiant Cascade, its Radiance now only from its own crits. The Seraphic
      Form in three choices a slot (2026-12-24): group healing, Wide Wings (every crit, 4 allies, 50%), Radiant
      Presence, Guardian Flare (25% more); single target, Afterglow (10% over 3 sec, a quarter of a Radiance a
      critical tick), Guardian's Grace (225%), Blessed Echo (180% again); how it plays, Ascension (60% more crit),
      Radiant Cascade, Ascending Light (every 7 sec). Searing Halo (its Druid half 93959 taken off), Radiant Surge,
      Gathering Feathers, Sheltering Wings, Blinding Flare and Lingering Flare (96405) are retired.
    - The Sworn Aegis, three choices a slot since 2026-12-24 (picks cleared by
      `titan_runes_zz_three_choices_tanks.sql`): the pack, Many Hands (0.3%, 1.2% a tick at most), Humbling Aegis (10%,
      14% from a heavy Burden), Returning Burden (4% an enemy, 12% at most); one big enemy, Martyr's Resolve (40%),
      Bulwark of Faith (5%), Lasting Aegis; the Oath, Heavy Oath (its Burden 150%), Unbroken Vow (6%), Shared Aegis (in
      Renewed Aegis's place, judged by the party's kept health; with Bulwark of Faith the party's wards as before).
      Shield of Grace, Renewed Aegis, Avenger's Return, Oathbound (96402, still cleared), Vow of Shelter and Sanctified
      Oath are retired. The Soul Reliquary, the same way: the pack, Volatile Souls (2% of maximum health a fragment,
      the core's 1%: 8% and 14% of attack power until 2026-12-30; 90% of a fragment's heal), Thorned
      Harvest (each attacker but the target, 4 at most), Death Harvest (4); one big enemy, Searing Harvest, Rending
      Shear, Lingering Feast (3.6%); the reliquary, Ripened Souls, Full Reliquary (40%), Spiked Feast. Rekindled Souls,
      Deep Reliquary, Soul Ward (93892), Soul Shroud (93890), Gorge and Bulwark of Souls are retired.
  - **The second batch's new runes** (67-83; spells 94000 + (rune id - 67) x 30, creatures 913000 + rune id x 10):
    **Magma Heart** (73; Shaman, Elemental, AoE; 94180 on): Chain Lightning and Lightning Bolt add Magma (94196, the
    Hero's stacks, `AddMagma`) for each Flame Shocked enemy they strike; Lava Burst on a Flame Shocked enemy erupts
    (`MagmaErupt`, 94197) and lays a Lava Pool (94199, `MagmaTick`) that burns (94200) and spreads the Hero's Flame
    Shock (`SpreadShock`); `spell_titan_rune_magma_heart`; Elemental Mastery is replaced by its opener (above).
    **Infernal Legion** (74; Warlock, Demonology; 94210 on): Shadow Bolt and Incinerate call Wild Imps (913740;
    `CallImps`, `LegionTick`: their Fel Firebolts 94227 the Hero's strikes, the imps passive looks), Soul Fire casts
    faster for each (the Legion buff 94226, a spell modifier
    the server sets) and implodes them (`LegionImplode`, 94229); Felguard Vanguard's and Felguard's Arrival's Felguard
    913741; `spell_titan_rune_infernal_legion`. Chaos Bolt and Metamorphosis no longer call imps. Three choices a
    slot since 2026-12-24 (picks cleared by `titan_runes_zz_three_choices_hybrid_b.sql`): the pack, Wide Implosion
    70%, Felguard Vanguard (every 5th imp), Felguard's Arrival (4 imploded, 14 sec); one enemy, Demonic Pact 4% an
    imp, Rising Legion, Frenzied Imps (every 0.9 sec); the legion's size, Brood Call (every 6th bolt 1 more), Legion's
    Reach, Fel Frenzy (the 6th imp: double attack speed for 6 sec, once every 20 sec). Twin Summons, Culling Brood,
    Violent Implosion, Soul Harvest, Burning Legion (94232, 94233) and Seared Mark (96501) are retired. **Penitent
    Flame** (75; Priest,
    Holy damage; 94240 on): Holy Fire lights the Penitent Flame (94256, a stack a Fervor; `LightFlame`, its burn 94257
    in `PenitentTick`), Smite adds Fervor, the next Holy Fire absolves it (`Absolve`, 94258);
    `spell_titan_rune_penitent_flame`. Mind Blast and Shadow Word: Pain no longer give Fervor. Three choices a slot
    since 2026-12-24 (picks cleared by `titan_runes_zz_three_choices_hybrid_b.sql`): the pack, Spreading Penance 50%,
    Smoldering Penance 55%, Hallowed Embers (new, Searing Brand's marker: 6 sec of embers where the absolved enemy
    stood, 8% of Holy spell power a second to every enemy within 8 yards; its ground 97100, `EmbersTick`, its strikes
    the Absolution's); one enemy, Sacred Fire 18%, Wrath of the Light 45%, Martyr's Mark 12%; the rhythm, Deep
    Penitence 7, Lingering Zeal (3 kept, and a Smite on a full Flame absolves it at 25%), Kindled Censer. Zealous
    Fire, Penitent's Litany, Consuming Flame, Sacred Kindling, Lashing Penance (Penance's channel script
    `spell_titan_rune_penitent_penance` gone with it) and Surging Flame (94262) are retired. Their crits are read from
    the spell's target info (`HitCrit`); their icons are Blizzard's until painted.
  - **Three choices a slot** (2026-12-24, batch aoe-b2; runes.cpp's `Laid`): Spirit Triad, the Deathcaller, the
    Hungering Rift, the Magma Heart, the Thornstorm, the Thousand Whispers and the Wild Hunt offer 9 options, three a
    slot (burst, sustained, how the build plays); the cut ones' code is gone, their markers kept (retired), and
    `tools/sim/runes/` holds each slot's three within a few points. **Spirit Triad**: Greater Triad (45%), Triad Echo,
    Triad Harmony (echoes 120% more for 8 sec); Raging Storm, Fierce Spirits, Earthen Resonance; Earthen Fists,
    Crane's Call (any Spinning Crane Kick strike that hits calls an away spirit, Earth first, else Fire; once every 10
    sec), Triad Flow (14 sec). **Deathcaller** (single target): Howling Legion (5% of a hurled Wraith's strike, once
    every 12 sec), Wraith Bomb (every 3rd hurled, 190% of a hurled strike: `WRAITH_BOMB_SHARE`; the old text's 51% and
    the server's 0.35 of the measure were one share), Death's Chorus (110%, every 15 sec); Long Ricochet, Restless
    Dead (15%), Soul Harvest (4% a stack, 94328); Festering Coil, Rotting Ricochet, Wraith Hoard (new, on Hungering
    Dead's marker 94301: 7 Wraiths, 45 sec each; the Wraith buffs stack to 7). **Hungering Rift** and **Thousand
    Whispers**: above and below. **Magma Heart** (reworked lightly on 2026-12-25, `.agents/plans/shaman-runes`;
    picks cleared by `titan_runes_zz_extended_reset29.sql`): Aftershock (35%, struck as the eruption 94197: one meter
    line; 94201 retired), Seismic Eruption (Violent Eruption's marker: 12 yards, 10% more for each enemy struck),
    Molten Core (70%); Searing Pool (80%), Conductive Pool (and 30% more Chain Lightning on enemies in the pool),
    Obsidian Pool (15%); Fulgurite, Smoldering Core (2 Magma a second at most), Flowing Lava (5 sec, its marker
    94190). Violent Eruption is retired. **Thornstorm**: Barbed Gale (80% more), Into the Thicket (3), Raging Storm
    (25%); Lingering Barbs, Gathering Storm, Gale of Thorns (100%); Swarming Thorns, Rebounding Briars, Moonthorn (4).
    **Thousand Whispers**: Shadowy Apparitions, Deathly Silence, Echoing Madness (40%); Undertow, Tide of Pain,
    Insidious Whispers; Restless Whispers (Shatter 10% more), Contagion (7), Deep Flay. **Wild Hunt**: above. Retired
    spells: 94202, 94474-94475, 96500, 94322-94324, 94327, 94348, 94351-94353, 93919-93920, 93925, 91133-91134,
    93166-93167, 93320-93321.
  - **Scarlet Benediction** (52; Healer; Holy Shock, Power Word: Shield or Renew, then a direct heal), **the Evergrove**
    (53; Healer; Rejuvenation; Emberforge's own design), **Iron Reckoning** (54; Tank; Shield Block, Shield Slam):
    blocks 93400, 93425 and 93450, their own icons (icons/spells/Ability_Rune_ScarletBenediction, _Evergrove,
    _IronReckoning, and large/). Scarlet Benediction's redesign (The Firepit Ignites; the Preservation Evoker's Echo):
    the Echo 93386 (`AddEcho`, `TakeEcho`; the Hero's 4 in their state, oldest first), Benediction 93387
    (`GainBenediction`, `SpendBenediction`) and the Crimson Burst 93388 (`ScarletDirectHeal`, from `ScarletHit` in the
    extended hit, which also takes Holy Light, Flash of Light and Prayer of Mending's landing). It teaches nothing since
    the three choices: `TeachScarlet` takes back Verdant Embrace 93389 and Dream Breath 93393 (the own-kit rework),
    Reversion 93391 and Spiritbloom 93396 (their scripts and heals, 93392, 93423, 93397, 93422, are retired). Temporal
    Anomaly's bubble is 910157 (`LaunchAnomaly`, `AnomalyTick`); Stasis is 93398 and 93421 (one family each, kept in
    step by `SpendStasis`). Its looks are the Evoker's (spells/EVO_*, icons/spells/Ability_Evoker_*), recolored the
    rune's reds (patch_runes `SCARLET_CRIMSON`, `SCARLET_RED`, `SCARLET_ROSE`; the retail meshes by `SCARLET_TINT`); its
    shares are a third of what the game shows (`RUNE_THIRD`: rune healing x3). A direct heal's amount is the one cast
    (`_castHeal`, taken in the extended hit's OnHit): by AfterHit the core keeps only what it healed, nothing on a full
    ally, which spent no Echo and built no Benediction. Holy Shock on an enemy places an Echo on the most injured ally
    within 15 yards. Its options, three a slot (2026-12-24): group healing, Crimson Tide (the Burst reaches 8 and Echoes
    2 of them), Crimson Absolution (the Burst 90% more and a cleanse), Temporal Anomaly; single target, Echo Chamber
    (one Echo stays, once every 6 sec), Vow of the Wounded (175% below 35%), Renewing Echo (a released Echo renews
    Renew); how it plays, Echoing Shock (Holy Shock on an ally 400% of spell power more and echoes one near, once every
    8 sec; 96301), Drifting Petals (the first release drifts on to 2 new allies, once every 7 sec), Stasis. Resonant
    Echo, Scarlet Bloom, Shielded Echo (96302), Reversion, Lingering Light (93419) and Spiritbloom are retired. The
    Evergrove's extra Rejuvenations are their own heals over time (93441-93443, every 3 sec, half again as much as the
    Hero's Rejuvenation ticks: stored as thirds since the rework); `GrowStack`, `GroveRejuvenation` (its stacks taken in
    the extended hit's BeforeHit; it no longer seeks the injured: it grows where it is cast); Swiftmend sends a stack
    seeking. Lifebloom no longer plays a part (its bloom script is a leftover the world database still binds). Three
    choices a slot (2026-12-24): group healing, Overgrowth (Swiftmend on a full stack heals 4 more for 50%, 93445),
    Evergreen (18 sec), Seed Drift (an expiring extra drifts on with 9 sec); single target, Deep Roots (the extras 15%
    more), Heartwood (their own 25% more an extra), Verdant Swiftmend (60% an extra); how it plays, Fourfold Grove (4
    deep, and Swiftmend on a full stack seeks twice), Verdant Surge (filling a stack frees the next Rejuvenation for 2
    stacks, 96304), Quickening Grove (Swiftmend on a full stack keeps their own). Tending Roots, Barkwoven, Far Seeking,
    Swift Seeding, Grove Shelter and Blooming Ground are retired (93444 and 96303 with them). Iron Reckoning, redesigned
    2026-12-30 (the owner's: one health payoff, the Iron impact; everything else feeds it Iron, a count, never a
    health-scaled amount): Shield Block raises the Iron Bulwark (93466, 12 sec, 10% of maximum health, survival only:
    its aura script `spell_titan_rune_iron_bulwark` keeps only Immovable's release as it ends); each attack the Hero
    blocks, dodges or parries gives 1 Iron, at any time (`IronAvoided`, the rune's aura 93450 procs on them, its
    `spell_proc` HitMask 8304), and each Shield Slam 3, before it releases (`GainIron`; 10 at most; shown as the
    stacking aura Iron 96310 and on the rune's tracker, Iron then the bulwark's time). Shield Slam releases the impact
    (`IronImpact`, `IronStrike`) on its target and up to 5 others within 8 yards: 6% of maximum health an Iron on the
    target, half on the others (60% and 30% with 10 Iron; 2% until the owner's second pass the same day), as it lands
    (`HealthExact` divides out rune power, the tank's 15% and the plan's scale; 93467 ignores armor,
    `titan_runes_iron_reckoning.sql`), spending all the Iron, at most once every 6 sec (a Shield Slam before only adds
    its 3 Iron); it heals 1% of maximum health an enemy hit, 2 at least (2% to 6%, 93472, the plan's sustain 1.0). Every
    Shield Slam takes 3 sec off Shield Block. Its options (the same nine, the same markers, picks kept): Last Bastion (2
    Iron a block, dodge or parry below 50%), Commanding Force (60% more threat, 10% less from those hit for 6 sec,
    93473), Wide Reckoning (the others take the full amount, each 1 sec off Shield Block); Shielded Advance (unchanged),
    Wall of Iron (1% more healing, 2% below 35%), Fortified Bulwark (25% more, 4 sec longer); Immovable (released as the
    bulwark ends, timed out or broken, 25% stronger, its healing too), Retaliation (14 Iron), Echoing Slam (the next
    Shield Slam within 6 sec strikes again for half the Iron spent, past the 6 sec, no healing). Its plan scale is 1.0
    (`band.py` `TANK_SCALE_KEPT`: nothing of it is scaled). The simulation models Iron from the attack table (every
    enemy swings every 2.0 sec; 5% missed, the sheet's dodge and parry, then its block chance, everything left under
    Shield Block: 75% of swings give Iron on the control sheet, 95% under Shield Block). Before the redesign: blocks
    mended, the bulwark's absorbed total fed the impact (twice it), blocks made it stronger and wider; Crushing
    Reprisal, Aftershock (96305), Iron Brand (96306), Shaking Ground, Stored Force and Rending Impact were retired
    before.
  - **School bonuses**: a rune strike ignores the Hero's damage modifiers (the share of a hit it repeats already
    carries them), so a strike from raw attack power or spell power is multiplied by `SchoolBonus` of its school at
    its source (tank_runes: `AttackPower` and `SpellPower` take the school); `RunePower` includes it already.
  - **Howling North** after its first playtest: 2 blades a Howling Blast, loosed by Obliterate (60% AP) or Frost
    Strike (35%), 1.5 sec apart; the three new runes' options use their own classes' abilities (picks cleared once by
    `titan_runes_zz_extended_reset6.sql`). Its rework, a frost storm: Howling Blast's marks call the Northwind gale
    (93350 on every marked enemy each second, 7% AP, 8% more a stack of Gale Force 93354, up to 5); Obliterate and
    Frost Strike on a mark whip it up a stack (Icy Touch 2), Frost Strike's wind 93343 (12% AP); Obliterate at 5
    unleashes the Howling Storm (93349, 100% AP on every marked enemy) and the gale calms; a marked enemy's death
    freezes the ground (one patch at a time; no longer Chains of Ice). Rimeblade 93342, Rime Shards 93347; Horn of
    the North's gust 93348 retired, Rallying Gust (Howling Blast renews every mark; hitting 3, the next Frost Strike
    free, 96300), Frozen Ground (the ground 50% more, a slow, and marks) and Deepening Cold (4% a second marked, 40%
    at most) in their places.
    **v2** (2026-12-17, rune starvation): Howling Blast gives back the Unholy rune it spent (`NorthRuneBack`, the
    freshest-spent of the kind, else a Death rune) and whips a stack an enemy it hits (3 at most a cast); Frost
    Strike is the generator (2 stacks, its wind 20% AP), Icy Touch 2; Obliterate on a mark spends every stack on the
    storm (`NorthStorm(stacks)`, 40% AP a stack). The third slot is the Sentence: Shattering Sentence (93355, 25% of
    each struck enemy's storm to every other enemy within 8 yd), Icy Wound, Cold Recovery (2 kept), Relentless North
    (Howling Blast's cooldown reset, the next gives back both runes), Winter's Herald (93353, was Northern Endurance:
    the next Howling Blast / Icy Touch / Frost Strike within 10 sec 100% more and 5 stacks, `NorthHerald`). Glacial
    Flow and Winter's Mending retired; third-slot picks cleared by `titan_runes_zz_extended_reset22.sql`.
  - **Borrowed visuals** (`patch_runes.BORROWED_VISUALS`): the runes' spells that had no SpellVisual take an
    existing Blizzard spell's, by kind and school (hits, damage and healing over time, slows, marks, buffs); damage
    over time ticks and the ground's ticks stay without one (their aura or ground shows).
  - **Extended Options, the redesigns (Wellspring, Echoing Thunder, Stormbound Conduit, Shattered Sun, Dawnbound
    Crusader)**: markers 93175, 93200, 93225, 93250, 93275 (their 3-choice blocks retired); every pick cleared once by
    `titan_runes_zz_extended_reset5.sql`. The Wellspring: its mark 93190 on its bearer (`PlaceWell`,
    `SpringBurst`, `PourWell`, `WellTouch`, `WellFill`). Echoing Thunder (redesigned again: the avoidance tank, above):
    `ChargeThunder`, `ThunderAvoided`, `StormstepChance`, `ReleaseThunder`, `ThunderStrike`, `ThunderClap`,
    `ThunderAbility`, `ThunderTakenShare` (the Thunderfield ground 93215; 90772 unused). The Stormbound Conduit:
    its charges and release (`ConduitHit`, `ConduitCast`, `ConduitStormstrike`, `Fulminate`); its aura no longer
    procs. The
    Shattered Sun (reworked again, Dawn, Dusk and Eclipse: above; picks cleared by
    `titan_runes_zz_extended_reset17.sql`). The Dawnbound Crusader: Dawn Vow 90891
    taught in Beacon of Light's place (`TeachDawn`), the vow 90892, Judgment's mark 93290 (`DawnAbility`,
    `DawnEcho`). Extended hit now also on Riptide, Renew, Revenge, Chain Lightning, Lava Lash and Starfire.
  - **Taught abilities replace the Hero's own** (`LegendaryRunes::ReplaceAbility`, runes.h): each is taught only
    while the Hero knows its base (any rank), whose buttons become it; unbound or the base forgotten, it goes and the
    buttons are the base's again. Learning or forgetting a base (`IsReplacedBase`) teaches again
    (`titan_runes_player`). A replacement stands for its base (`LegendaryRunes::StandsFor`, `TaughtFor`, the
    `STAND_INS` list, with its hits on one target): the rune tiers' modifiers, bonuses and effects (rune_tiers.cpp,
    rune_effects.cpp `First`, `CutCooldown`) treat it as the base; its client spells carry the base's family where
    the base's talents should raise it (Trueshot and its shot 93382 Aimed Shot's, raw power the core raises;
    Reversion's heal Renew's). Pistol Shot
    for Arcane Shot, Broadside for Rapid Fire;
    Sanguine Recall for Death Strike, the Worldheart Totem for Stoneskin Totem (also the Worldwarden's need), Place
    Worldheart for Totemic Recall, Dark Intercession for Shadow Ward, Challenge for a taunt (Taunt, Growl, Dark
    Command, Righteous Defense), Bind: Voidwalker for Summon Voidwalker (forgotten: unbound, and it fails without
    it). Covenant Lash, Soul Siphon and Crimson Communion swap as before. Another bound rune's own reaction to the
    base fires for the replacement too: Phoenix Strike's lead phoenix as Fire Blast and Phoenix Flight's first hit as
    Fireball (the Shattered Sun's Sear, push, Kindling and Fire cast; Ember's Wrath's ignition; `PhoenixImpact`,
    `PhoenixDash`, `SunCast`), Pistol Shot as Arcane Shot (`DuelistAsArcaneShot`: Trueshot's Aim; once a shot), Void
    Lash as Mind Flay (the Hollow Congregation's echo, `HollowFlay`), Ball Lightning's and Storm Lance's main hits for
    the Magma Heart (93243, 93245 bound), the Scarlet Benediction's Spiritbloom as Greater Heal for Guiding Light
    (`ScarletAsBase`), and Reversion as a Renew wherever a rune looks for one (`OwnRenew`). Since the own-kit rework no
    rune's option reads another class's spell, so the Wild Hunt, Elune's Guardian, the Wildfire Trapper, the Soul
    Reliquary (Spell Sigil), the Sworn Aegis, the Silver Aegis and the Seraphic Form no longer react to these.
  - **Extended Options, Black Covenant, Wandering Mist, Wild Hunt**: markers 93100 (Covenant; 91531-91539 retired),
    93125 (Mist; 90820-90828 retired), 93150 (Hunt; 91150-91158 retired). Picks whose options left or moved are
    cleared once by `titan_runes_zz_extended_reset4.sql`. Black Covenant: the Siphon's options in `SiphonTick` (Soul
    Siphon's own range is 30 yards; without Unfettered Drain the channel ends beyond 25); the Pacts and Blood
    Intercession (other classes' spells) are gone. Wandering Mist: `MistHeal` (each Mist's follow-ups); Rolling Mist
    (90813, once Lingering Mist) on a channel begun on another ally within a second. Wild Hunt: no longer reads Arcane
    Shot (Arcane Hunt and Storm Hunt are gone).
  - **Ursoc's Champion** (41; Tank; Bear Form, Barkskin; Maul optional: without it the guard's end releases the
    impact, as Unbroken Champion does at 100%): Barkskin in Bear Form raises Ursoc's Guard (91341, 16% of maximum
    health, 16 sec; Barkskin's cooldown 30 sec shorter, each main-hand swing in Bear Form 3 sec more: the rune's aura
    91340 procs on the Hero's swings, Maul's through its script); main-hand swings during the guard grow it, 9% of
    maximum health at most (`GrowGuard`; no longer Swipe or Earth Shock); Maul releases the impact once a guard (91342,
    a 10-yard cone, every enemy in it): 9% of maximum health (75% AP until 2026-12-30) plus all it absorbed (that part
    at most 40% of maximum health), and the guard stays. The impact leaves Ursoc's Mark (91910, 6 sec; once Mangle's) on
    every enemy it strikes: 5% less to the Hero (`UrsocTakenShare`, the `titan_runes_taken` hooks), and Maul on a marked
    enemy hits every enemy within 8 yards of it for 2% of maximum health (20% AP until 2026-12-30). Three choices a slot
    since 2026-12-24 (picks cleared by `titan_runes_zz_three_choices_tanks.sql`): the pack, Rooted Stance (91917, 7%
    less), Restoring Force (18% at most), Packbreaker (also 9% of maximum health to the guard an enemy past the first);
    one big enemy, Rolling Guard (6% a swing, 54% a guard), Earthen Hide (15%), Ursoc's Challenge (16%); the guard's
    end, Unbroken Champion (Barkskin 5 sec sooner too), Hibernating Heart (45%, 24% at most), Bark Mantle (24%).
    Crushing Champion, Heavy Paws, Ursine Quake, Rending Maul, Defiant Roar and Bear's Momentum are retired.
  - **Duelist** (42; Melee; Arcane Shot and Rapid Fire; reworked 2026-12-24, three choices a slot): it feeds on any
    rune's combo points and finishers. The rune teaches Pistol Shot (91382, Arcane Shot's place: 40 Energy, no
    cooldown, 20 yards; 500% AP as Physical, 91383, and a combo point) and Broadside (91371, Rapid Fire's place: no
    Energy, 10 sec, needs a Round: its `CasterAuraSpell`). Every combo point the Hero gains, whatever gave it
    (`DuelistTick` watches the count every update; none past 5), has a 15% chance to fire Pistol Shot on its own
    (`FirePistol`, automatic: free, the same shot, not as Arcane Shot for Trueshot); that shot's point fires none.
    Every finisher, any class's or rune's (`ComboPoints::Spent` calls `LegendaryRunes::FinisherSpent`, as
    Relentless Strikes and Energy Burst), loads a Round in the Chamber a point spent (`LoadRounds`, 15 at most;
    97050, a stack each, also the rune tracker's one value). They stay until fired; 30 sec out of combat they leave.
    Broadside fires them all (`FireBroadside`): a cannonball (91372) every 0.2 sec, 120% AP as Fire on a random enemy
    within 10 yards of the Hero or the one targeted (alone: all on it). Sabre Slash (91370) is gone: taken back from
    those who have it, Sinister Strike's buttons with it (`TeachDuelist`); Opening Shot and the old options' spells
    (91381, 91399, 91835, 91836, 91839, 91841-91844) are retired.
    Its slots: Volley (AoE): Grapeshot (each cannonball 55% to every other enemy within 4 yards, 91838), Scattershot
    (Pistol Shot's cone, 30% to the others), Powder Keg (the volley's last cannonball bursts for 2 cannonballs within
    8 yards, 91837, its look 91373). Aim (single target): Heavy Caliber (Pistol Shot 25% more), Between the Eyes (a
    cannonball on the enemy the one before it struck 10% more a cannonball in a row, 100% at most), Coup de Grâce
    (Pistol Shot and cannonballs below 35% health 50% more). Chamber (how it plays): Quick Draw (the shot's chance
    25%, the chamber 8), Deep Magazine (the chamber 25, cannonballs 30% more, Broadside 25 sec), Hair Trigger (a
    5-point finisher loads 1 more, the Rounds gone 20 sec after the last loaded). Markers: the Extended Options'
    (91820 on; Grapeshot, Powder Keg, Deep Magazine and Hair Trigger in Gunslinger's, Flame Pistol's, Loaded
    Powder's and Cut and Run's places), laid out three a slot (`Laid`). Simulated in `tools/sim/runes/duelist.py`.
  - **Stormreaver** (43; Melee; Stormstrike; redesigned, then pure lightning on 2026-12-25: Lava Lash's half went to
    the Forgebrand): Stormbringer (a melee swing's 20% chance, `ModifyMeleeDamage`, to reset Stormstrike, the next
    free: 93095). Storm Charged: Stormstrike charges the Hero for 10 sec (96204), and meanwhile every melee hit, swings
    included (the swing hook; abilities through the aura's procs), looses a Discharge (91407) at its target once a
    second: 30% AP + 30% Nature SP, arcing to 2 other enemies within 8 yards for half (`Discharge`, `StormArc`).
    Molten Charge (93090), Magma Surge, Eruption (91403) and the Lava Lash script are gone. Three choices a slot (its
    picks cleared by `titan_runes_zz_extended_reset28.sql`): the pack, Chain Discharge (the arcs reach every enemy
    within 8 yards; Violent Grounding's marker), Thunderbomb (Stormstrike's place, 93091, its fuse 93098 and burst
    93092: 150% of weapon damage within 8 yards; the burst discharges as a melee hit), Thunderhead (96205: 3
    Stormbringer resets, then a 200% AP blast within 8 yards, 96206); one enemy, Static Strikes (2 Discharges at once),
    Rolling Thunder (Tempo's marker and buff 93096: each Discharge at the same enemy 10% more, up to 80%),
    Crackling Blade (a Nature strike, 93097, of 50% AP with each Stormstrike, 100% when Stormbringer made it free:
    `CracklingReady` as it is cast); the play, Overcharge (Stormbringer 50%), Long Charge (20 sec, a Discharge at most
    every 2 sec, 80% more), Quickened Bolt (93099: every 4th Discharge, the next Lightning Bolt instant and 50% more,
    and it looses a Discharge, uncounted; needs Lightning Bolt). The abilities it teaches: `TeachStormreaver`
    (Magma Breaker, 93093-93094, retired and taken back). Magma Breaker, White-Hot (91405-91406), Hot Hand, Tempo,
    Violent Grounding, Eye of the Tempest, Echoing Strike (91404), Molten Brand, Cinder Echo, Stormfront (91401, 91402)
    and Ride the Lightning (91408) are retired (Crackling Blade, Long Charge and Quickened Bolt took the markers of
    Eye of the Tempest, Echoing Strike and Molten Brand). Simulated in `tools/sim/runes/stormreaver.py`.
    The replacements count as their bases: their hits (93092, 93094, 93243, 93245; Fulmination 93240 too)
    carry their bases' Shaman family and take the Hero's modifiers (no spell
    power of their own: spell_bonus_data), and the hit on the main target counts as the base while it lands (`StrikeAs`,
    `LegendaryRunes::CountHitAs`, `CountsAs`, `IsOriginal`), the base's scripts bound to those hits (extended_hit,
    tier_hit, the Primal Worldwarden's). Thunderbomb: Stormstrike's mark (17364's aura) on what it hits; its missile and
    burst (`ThunderbombThrow`, `ThunderbombBurst`: retail's Shrapnel Bomb in `client-patch/spells/SHA_ThunderbombObj`),
    its icon `icons/spells/Ability_Shaman_Thunderbomb.png`.
  - **Forgebrand** (93; Melee, Shaman; Lava Lash; new on 2026-12-25, `.agents/plans/shaman-runes`, `forgebrand.py`):
    the fire half of the Shaman melee pair (the Stormreaver the lightning), a steady heavy rhythm. Brands (95610, the
    Hero's own stacks on an enemy): each swing that lands brands its target (1, 5 at most, 15 sec, all renewed), Flame
    Shock gives 2 (the rune aura 95600's procs, 65540: swings and harmful spells landed, `ForgeSwing`,
    `ForgeFlameShock`, through `AfterProcs`). Forge Burst (95611): Lava Lash on a branded enemy (`ForgeStruck` as it
    hits, `ForgeBurst` after, in `spell_titan_rune_extended_hit`) strikes 30% AP a Brand as Fire, the Brands spent;
    sparks to every other enemy within 8 yards for half, each bursting its own Brands with it (30% each, spent) and
    gaining 1. Molten Wound (95612/95613, rune damage over time): a burst of 5 adds 200% AP over 6 sec (`AddDot`).
    Options (markers 95601-95609, slot x 3 + choice, no Layout: three a slot from the start): the pack, Wildfire Sparks
    (12 yards, 2 Brands), Forge Fire (a burst of 5 lays ground 95614 for 6 sec, 15% AP a second within 8 yards, its
    tick 95615: `ForgeFireTick`), Searing Shock (Flame Shock 3 on its target, 2 on every other enemy within 8 yards;
    needs Flame Shock); one enemy, White-Hot (every burst wounds, 40% AP a Brand struck, 50% more at the most, in the
    wound's place), Tempered Steel (Brands up to 7, the wound needs 7 and is 2.5 times as strong), Quench (Lava Lash
    20% more a Brand struck); the rhythm, Hot Hand (Lava Lash strikes 1 Brand more than its target holds, up to the most;
    a swing at a branded enemy 10% to finish Lava Lash's cooldown, 1.5 sec apart), Slow Forge (Brands 30 sec; a burst
    only at the most, fewer stay; 50% more), Storm and Forge (the bridge: Nature spells landed and the Stormreaver's
    Discharges brand their target, once a second an enemy, `ForgeStorm`). No new button. Its tracker: the Brands on
    the target. SQL: titan_forgebrand.sql. Its icon and card art (`Ability_Rune_Forgebrand`) are the owner's painting of
    a flaming molten rock.
  - **Kindled Effigy** (94; Ranged, Shaman; Searing Totem and Flame Shock; new on 2026-12-25,
    `.agents/plans/shaman-runes`, `kindled_effigy.py`): the single-target fire caster of the Shaman pair (the Magma
    Heart the AoE one), a turret kept hot. Searing Totem becomes the Kindled Effigy (95650, `ReplaceAbility` and a
    stand-in, so the totem bar's fire element and Call of the Elements cast it; `spell_titan_rune_kindled_effigy`,
    `PlantEffigy`): a real totem in the Hero's fire slot (NPC 913940 summoned with Searing Totem's SummonProperties
    63: the earlier fire totem goes, the totem frame, Totemic Recall and Fire Nova know it; the race's fire totem,
    1.5 times as large, out of reach), 1 min. Every 2 sec (`EffigyTick`, `EffigyBolt`) it hurls an Effigy Bolt
    (95652, its missile 95653 Searing Totem's own) at the Hero's target (selected, else attacked) within 30 yards of
    it: 10% of Fire spell power, 10% more a Heat. Heat (the state's, shown as 95651's stacks; kept between Effigies):
    each Fire hit of the Hero's on an enemy stokes 1 (`EffigyHit` in `ReworkedHit`, Lava Burst 3; `EffigyDotTick`
    in `ReworkedTick`, every Fire tick 1; spells 95640-95679 never), 10 at most; it cools 1 every 3 sec. Blazing: a
    Lava Burst landing on the Effigy's target at 10 Heat makes it hurl a Lava Bolt (95654, missile 95655), 60% of
    Fire spell power (`EffigyLavaBolt`, after the hit's procs). Options (markers 95641-95649, slot x 3 + choice): the
    pack, Spitfire (40% to every other enemy within 5 yards), Wildfire Idol (a second bolt, 300%, at the nearest
    enemy within 10 yards without the Hero's Flame Shock, lighting it: `SpreadShock`), Effigy Nova (a bolt at 10 Heat
    explodes, 95656 and Fire Nova's ring 95657: 200% to its target and every enemy within 8 yards, the Heat down to
    5); one enemy, White Heat (15), Branding Bolts (95658, the Hero's stacks on the target: 2% more of their Fire
    damage a stack, 5 at most, 6 sec), Stoked Fury (Lava Burst 5 Heat, the Lava Bolt 150%; needs Lava Burst); how it
    plays, Quick Kindling (Flame Shock's ticks 2, cooling every 1.5 sec), Slow Burn (no cooling in combat, every
    other Fire hit stokes), Walking Flame (the Effigy follows the Hero, 4 yards behind: `MoveFollow`). Its tracker:
    the Heat (Blazing at 10). SQL: titan_kindled_effigy.sql. Its icon and card art (`Ability_Rune_KindledEffigy`) are
    the owner's painting of a burning carved totem.
  - **Gathering Squall** (95; Ranged, Shaman; Lightning Bolt and Chain Lightning; new on 2026-12-25,
    `.agents/plans/shaman-runes`, `gathering_squall.py`): the AoE lightning caster of the Shaman pair (the Stormbound
    Conduit the single-target one), a storm that rains by itself; it uses no Shock (it pairs with the Magma Heart). No
    button: the Hero's own Lightning Bolt and Chain Lightning (`SquallHit` in `spell_titan_rune_extended_hit`, their
    own casts) add Static (the state's, shown as 95690's stacks): Lightning Bolt 2, each enemy Chain Lightning hits 1,
    10 at most; with none added for 3 sec it fades 1 every 2 sec. They also put the Squall over the enemy struck (Chain
    Lightning's first): a cloud (NPC 913941, the game's lightning storm cloud 23310, `npc_titan_rune_flier`) 9 yards
    over it (`SquallDrift`: sent on once its place moves 2 yards; it keeps the place of an enemy that fell), one a
    Hero, moving to the next enemy with its Static; it fades with the last Static. Once every 2 sec for every 2 Static
    (`SquallTick`: evenly, a fraction carried; 5 at 10), it strikes (`SquallRound`) every enemy within 10 yards of its
    place: 95691 "Squall" (a strike from the sky, the one meter line), 5% of Nature spell power. Options (markers
    95681-95689, slot x 3 + choice): the pack, Wide Squall (15 yards, 10% more for every other enemy struck), Forking
    Strikes (each strike forks to the nearest other enemy within 8 yards for 40%), Downpour (its marker lets Chain
    Lightning jump to 2 more enemies; those it jumps to are Drenched, 95692, the Hero's own, 6 sec: the strikes on
    them 50% more); one enemy, Eye of the Squall (40% more on its own enemy), Heavy Static (14), Thunderous Bolt
    (Lightning Bolt 3 Static and a strike of 300% at once at its target); how it plays, Lingering Squall (fades 1
    every 5 sec), Racing Squall (twice as often, half the Static: 5, 7 with Heavy Static), Quickening Squall (every
    20th time it strikes, 95693: the next Lightning Bolt or Chain Lightning instant, one charge). Its tracker: the
    Static. SQL: titan_gathering_squall.sql. Its icon and card art (`Ability_Rune_GatheringSquall`) are the owner's
    painting of a lightning storm swirl.
  - **Ember's Wrath** (44; Melee; Cat Form, Fire Blast, Rake or Rip): the Hero's own Fire Blast (every rank, its
    mana and cooldown) works in Cat Form: its "not while shapeshifted" rule is gone from both copies of the spell
    (patch_spells.RUNE_FREED, runes.cpp titan_runes_load) and `spell_titan_rune_embers_fire_blast` keeps it for
    everyone but a Cat with the rune. On the Hero's own Rake or Rip victim it ignites Cinder Wound (91421, 150% AP +
    100% SP over 6 sec, a tick 91422 every 2 sec: rune damage over time ticks at its aura's period). Rake, Mangle,
    Shred, Ferocious Bite and Swipe (Cat) carry its and Whitefang's modifiers (`spell_titan_rune_cat_strike`,
    `_ferocious_bite`, `_cat_swipe`). Since 2026-12-24 Blazing Strike also lays a Cinder Wound (91423) 50% stronger
    than a fresh one on its target, the kindled Claw's strike for one enemy (Fiery Explosion's for a pack). Its
    options, three a slot (the Layout): the pack, Searing Rend (Fiery Explosion's Blazing Bleed at 70% on all it hits),
    Phoenix Scar (a wound running out bursts for 35% AP on it and every other enemy within 8 yards), Firestorm Pounce
    (reworked: an ignition lays 45% of its wound on every other enemy within 8 yards); one enemy, Cinderclaw
    (reworked: Blazing Strike's wound 65%), Flame-Tipped Claws (80% more), Burning Rake (91865: 85% more); the play,
    Smoldering Rake, Flashpoint (a crit's wound 50% stronger), Kindled Claws (reworked: every second ignition kindles,
    the kindled strike twice as strong; `EmberIgnitions`). Wildfire Claws, Living Flame, Ember Rush (91427-91428),
    Wildfire Swipe, Ashen Renewal and Cauterize (91864) are retired.
  - **Whitefang** (45; Melee; Cat Form, Icy Touch, Shred or Mangle): the Hero's own Icy Touch (its Frost rune; no
    form rule to lift) lays Frozen Prey (91441, one at a time), which the next direct Shred or Mangle shatters (91443,
    150% AP Frost). The Cat Form copies both runes first taught (91420, 91440) are retired: a Hero's buttons for them
    become the real spells.
  - Both: igniting a Cinder Wound (Ember's Wrath) or a shatter (Whitefang) empowers the next Claw or Swipe (Kindled
    91463, Frostbitten 91468, 10 sec); Flame Shock and Frost Shock no longer take part and stay barred in Cat Form
    (`CatFormGate`, `spell_titan_rune_cat_shock`): Blazing Strike (91464, a second enemy; Blazing Bleed 91465, 100% AP
    over 6 sec, counts as the Hero's bleed for the ignition) or Fiery Explosion (91467, 75% AP to 8 within 8 yards, half
    a Cinder Wound each); Frostfang Strike (91469; Frostbite 91470 and its slow 91472) or Glacial Burst (91473, 40% AP,
    a 50% slow, no shatter; Whitefang's option, three a slot since 2026-12-24: the pack Glacial Claws 12%, Glacial
    Burst, Pack Prey every 6 sec; one enemy Winter's Echo 25%, Frozen Wound 160% more, Killing Frost 70%; the ripening
    Stalking Chill, Cold Pursuit, Brittle Bones 50%; Predator's Fang, Cold Blood, Rime Trail, Winter's Recovery,
    Lingering Frost and Feast of Winter retired).
  - Looks: a Hero in Cat Form with Ember's Wrath shows the Flame Cat (display 90207), with Whitefang the Ice Cat
    (90208), both from the Archdruid of the Flame model (`client-patch/models/flamecat`, the Ice Cat on the blue
    textures in `ice/`). `spell_titan_rune_cat_form` (768) sets it once the form has, and a rune change in Cat Form
    swaps it (`RefreshCatLook`); a transform on top is left alone.
  - **The Tank Collection** (their compendium; `src/tank_runes.cpp`, Rank I values: the server has no rune ranks).
    Each wears Tank Foundation (91543: NPC attacks never critically strike) while bound; Red Communion and the
    Primal Worldwarden also teach Challenge (91542: a free 30-yard taunt off the global cooldown, 8 sec).
    - **Red Communion** (46; Tank; Blood Boil): Blood Boil links every enemy it hits (Crimson Link 91480, 10 sec; the
      selected enemy first, the oldest other link replaced). Blood Reclamation is a leech: 7.5% of all the damage the
      Hero deals their links (`UnitScript::OnDamage`, after absorbs) heals them once a second through 91485 (rune
      power triples it), at most 3% of maximum health a second before rune power (what the cap holds back waits,
      one second's worth at most; `LeechDamage`, `LeechTick`). An original Blood Strike on a link deals Crimson Strike
      (91488, 55% AP Shadow) and pulses 30% AP Shadow to the others (91481), once every 2 sec. Sanguine Recall
      (91482, taught; 18 sec): 30% AP to each link in range (91483), an absorb of 3% + 0.5% a further link (5% cap;
      91484, 5 sec). Shared Weakness 91486, Arterial Echo 91487 (its unpaid damage carried, 200% cap). Blood Boil
      (91544, taught; its buttons swapped): 20 Rage, 6 sec, casting the Hero's own rank of Blood Boil paid for (the
      client checks a Blood rune itself, so the real one would say "Not enough runes"). Blood Strike on a link renews
      it (once every 2 sec). Its options read no other class's spell (Corruption, Thorns, Rend, Earth Shield, Death
      Coil and Holy Shock are out): Crimson Tithe (Communion strikes each link for 25% AP, Rage an extra enemy,
      93015), Blood Chain (a dying link jumps to the unlinked near it), Overflowing Veins (overhealing a 6% absorb,
      93016), Pulse Ward (1% absorb a pulsed enemy, 93017), Bloodburst (the Recall absorb used up bursts for 25% AP,
      96207), Crimson Bulwark (the Recall's links deal the Hero 8% less for 6 sec, 96208).
      Three choices a slot since 2026-12-24 (picks cleared by `titan_runes_zz_three_choices_tanks.sql`): the pack,
      Crimson Tithe (15% AP), Blood Chain (a link's death also heals 6% of maximum health; a rolling pull's rune),
      Crimson Bulwark (10%); one big enemy, Arterial Echo, Sovereign Bond (4%), Crimson Feast (the leech 30%); the
      Recall, Rapid Recall, Coagulated Throne, Bloodburst (50% AP). Bloodbound Court, Long Veins, Shared Weakness,
      Overflowing Veins, Pulse Ward and Blood for Blood are retired.
    - **Primal Worldwarden** (47; Tank; Earth, Flame or Frost Shock): Worldheart Totem (91500, taught; creature
      910127, follows 3 yards in front since 2026-12-25, teleported back past 30) gives Worldguard (91502: +200%
      threat, 8% less damage) while a shield is on. Original Shocks command it: Frost a hold on every enemy within
      10 yards of it for 12 sec (91505, a 35% slow; 6% less damage to the Hero plus 1% an enemy held, 6% more at
      most, kept server-side as it was set), Earth an absorb (91503, the larger kept), Flame 40% AP to 5 enemies
      within 8 yards of it (91504).
      Stormstrike repeats the last command (10 sec) at 60%, once every 6 sec; Lava Lash lays a magma line through
      the totem, 8 yards ahead while it follows, to it while anchored (91507 looks, 91506 ticks: 20% AP to every
      enemy within 1.5 yards, 4 sec). Place Worldheart (91501,
      taught) anchors it at the target within 20 yards for 6 sec. Its options play on the totem, Shocks and Lava Lash
      only (no Blood Strike, Judgement, Consecration, Earth Shield or Death Coil): Rippling Commands (a different
      Shock within 8 sec 20% stronger), Echoing Totem (Place Worldheart repeats the last command at 75%), Heartstone
      Ward (near the placed totem a 6% absorb, 93041), Worldguard Surge (a heavy hit makes the next command 20%
      stronger), Totemic Surge (Stormstrike near the totem repeats at 80%), Emberline Ward (the magma line's hits
      stack an absorb, 93040).
      Three choices a slot since 2026-12-24 (picks cleared by `titan_runes_zz_three_choices_tanks.sql`, again by
      `titan_runes_zz_extended_reset29.sql` for the light rework of 2026-12-25): the pack, Winter Command (10%),
      Wide Communion (2% an enemy, 10% at most), Flame Dominion (9% healed plus 2% an enemy); one big enemy,
      Earthen Command, Stoneblood Lash (5%), Emberline Ward (1% a second, 6% at most); the commands, Rippling
      Commands (20%, 8 sec), Striding Heart (7%), Echoing Totem (75%). Place Worldheart is optional now.
      Deepstone Heart, Heartstone Ward (93041), Worldguard Surge, Resonant Strikes, Molten Causeway and Totemic Surge
      are retired.
    - **Black Covenant** (48; Tank; Summon Voidwalker, Searing Pain): Summon Voidwalker's buttons become Bind:
      Voidwalker's (91520, taught; 2 sec cast), which binds a Voidwalker as Covenant Armor (a pet out is
      dismissed; 91521: +50% armor (a flat amount the script keeps at half the armor before percentages, so it
      never multiplies other bonuses), +15% health, Shadowform's look tinted purple with Shadow Dance's wisps, visual
      16808 / kit 15747; 91522: +200% threat and 2,500 armor at 60), health share kept; cast again, or a pet
      summoned, unbinds. Armor past the 75% cap (against the attacker's level) takes 0.8% a 1,000 more off physical
      damage, 10% at most (`OvercapShare`). While bound Searing Pain's buttons are Covenant Lash (91523: 8% of base
      mana, 80% SP Shadowflame 91524, its threat doubled) and, for a Hero who knows Drain Life, Drain Life's Soul
      Siphon (91525: 3 sec channel while moving at 70%, 15 sec, 45% SP and 1.25% health (Deep Extraction 2.25%) a
      tick; its victim Hollowed, 93119, 15 sec: 16% less damage to the Hero). Dark Intercession (91529, taught; 91540
      15% less damage, the Lash's cleave). Covenant Lash scars its target (Covenant Scar 96209, 8 sec: 6% less damage
      to the Hero), in place of the old curse bonus. No Challenge: its Hero's taunt comes from Wildcard. Options: Void
      Shell (below 50% a 15% absorb, once every 45 sec, 93115), Ablative Void (50 armor a melee hit taken, 10 stacks,
      96210), Deepening Drain (each Siphon second 15% more), Hollow Hunger (the Lash on a Hollowed enemy 3 sec off
      Soul Siphon), Void Rebuke (melee attackers lashed in Dark Intercession), Petitioner's Lash (the Lash 1 sec off
      Dark Intercession; in it a 2% absorb, 93118).
      Three choices a slot since 2026-12-24 (picks cleared by `titan_runes_zz_three_choices_tanks.sql`): the pack,
      Abyssal Plate (1.4% a 1,000, 16% at most), Nether Insulation (22%), Void Rebuke (reworked: whenever bound, each
      melee attacker lashed and scarred as by Covenant Lash, once every 4 sec an enemy); one big enemy, Hollow Hunger
      (0.75% healed), Unfettered Drain (22%), Guardian Manifest (32%); the rhythm, Frequent Petition, Petitioner's Lash,
      Hungry Covenant. Void Shell (93115), Ablative Void (96210), Deep Extraction, Siphoning Ward (91528), Deepening
      Drain and Legion's Rebuke are retired.
    - Spellbook tabs: Sanguine Recall the Death Knight's, the Worldheart's two the Shaman's, the Covenant's the
      Warlock's, Challenge the Warrior's (`patch_runes.SPELL_CLASSES`).
  - `.armorinfo` (GM) lists where the selected Hero's armor comes from: item armor and its cloth and leather share,
    each "armor from items" percentage, Agility's, each flat bonus and each percentage on all of it, by spell.
  - `.critinfo` (GM): the selected Hero's melee crit piece by piece (Agility's, auras', rating's, the weapon skill's
    difference from the level's maximum) with their weapon and its skill.
  - `.runedebug` (anyone) tells the Splintered Crown's and Phoenix Wake's steps in chat (Icicle formed and loosed,
    the Ember placed, Fire Blast on its host, the phoenix summoned, its strike, why it went), to find where one stops.
  - `.titandiag` (anyone: their own Hero; a GM's: the selected one), for what works again only after a restart: the
    server's uptime and map threads, the Hero's Blood Presence heal aura (63611), Hollow Congregation echoes and Bound
    Spell modifiers, and in the Firepit the run's and its major boss's state (Onyxia's phase, sequence, victim,
    combat, AI). Run it while it is broken: shown in chat and written to the server log (`Server.log` and
    `docker logs ac-worldserver`, lines `titandiag`), once every 10 seconds for a player.
- A Hero's buff on their own pet or summon lands whatever its level (`hero_resources.cpp`): the core drops a positive
  aura's target more than 10 levels below the spell ("Target is too low level": Bestial Wrath, level 40).
- Scripts in `titan_runes.sql`; spells 90750-91543 (`patch_runes.py`); their looks from the curated VFX library
  (`client-patch/spells/RUNE_VFX`).

## Runes of Enhancement
Epic, Rare and Uncommon runes beside the Legendary Rune (`src/rune_tiers.cpp`), shown in the Halo window.
- **Catalog** (`titan_rune_catalog`, world; the window's `Emberforge_Runes/Tiers.lua`): written by
  `tools/rune_tiers/generate.py <patch_spells output> <DBC dir> [--doc]` from `runes.py` (68 Epics, 2 a spec; 60
  Rares) and `pool.py` (the Wildcard pool's 416 combat abilities and their prefixes: 952 Uncommons). Ids are stable:
  Epics 1001 on, Rares 2001 on (append only), an Uncommon 1000000 + its ability's first rank x 8 + its prefix (0 Rapid,
  1 Aggressive, 2 Mending, 3 Critical, 4 Refreshing, 5 Provoking).
- **Offers**: every 5 levels a choice of 3 (each Uncommon 60%, Rare 30%, Epic 10%), from runes on abilities the Hero
  knows and holds none of, none already waiting in another offer; Provoking for Tanks only; with 10 abilities holding
  Uncommons, only on those. Offers wait until taken (`titan_rune_offers`). Levels reached before the system (or while
  away) are owed and made at login, told once. A prestige keeps the runes; its level 1 starts the offers again.
  `.runeoffer [level]` (GM) makes one now.
- **Sockets**: 5 Epic, 10 Rare (a full set: the window names the one to replace); Uncommons on up to 10 abilities.
  Releasing a rune or an ability's Uncommons is free (`titan_rune_owned`).
- **Dormancy**: a rune on an ability the Hero no longer knows is dormant; checked a second after spells change, told
  once per ability ("your runes on X are dormant"), and when it wakes.
- **The Halo** (`Emberforge_Runes/Halo.lua`, art by `client-patch/build_halo_art.py`): the rune button and `/runes` open
  it. The Legendary Rune in the centre (clicked: its own panel), 5 Epic sockets on the inner ring, 10 Rare on the outer
  (each held rune shows its ability's icon), the Uncommons by ability on the right under the selected rune's words
  (Release asks first); the Legendary selected shows its build slot by slot. A window over the world (clicks around it
  reach the game): dragged to move, the corner grip sizes it (kept per character). An offer shows on its own in the
  middle of the screen (`EmberforgeRuneOffer`, the Halo shut; again from the Halo's offers button): 3 cards (each says
  what taking it does: the socket it fills, the ability slot it takes, a Resonance it completes); a full set of sockets
  opens the Halo to ask which one to replace; no closing it: a rune is taken or Skip (in the middle; a second click
  within 4 sec, `SKIP`) throws the offer away. Tests: `AddOns/tests/halo_test.lua`.
- **Uncommon effects**: Rapid (cast time -10%), Critical (critical strikes +20%) and Provoking (threat +50%) are spell
  modifiers named after spell 91170 (family 99, so the core matches it to nothing; `titan_rune_tiers_mods` matches
  each to its rune's ability, every rank; nothing is sent to the client). Refreshing takes 10% off the cooldown just
  after the cast (server and client alike). Aggressive (+10% damage) and Mending (+10% healing) act on the hits, the
  ticks and the heals. Dormant runes do nothing.
- **Resonance**: an ability holding an Epic, a Rare and an Uncommon (none dormant) deals and heals 10% more.
- **Epic and Rare effects** (`src/rune_effects.cpp`, `titan_rune_effects.sql`; helper spells 91171-91184): every
  class's runes. Lasting spell modifiers and auras (durations, targets,
  cast times, Penance's tick rate) are applied with the Uncommons'; cooldowns a rune halves or removes are cut just
  after the cast. The usability a rune lifts (Revenge without a block, Execute at 35%, Hammer of Wrath at any health,
  Deep Freeze on any target, Ambush out of Stealth, Backstab from the front) is gone from the spell for everyone at
  load (server and client, `patch_spells.py rune_usability`) and checked by `titan_rune_effects_checks` for anyone
  without the rune. Extra hits and heals are shares of the Hero's own hit (strikes 91171-91177, heal 91178).
  Runes that keep what a spell consumes (Conflagrate's Immolate, Swiftmend's heal over time) snapshot it before the
  hit and put it back after. Backdraft speeds the next two Incinerates or Shadow Bolts.
- Protocol: addon whispers, prefix `EFRT` (see `rune_tiers.cpp`).

## Cards and Silas Darkmoon
Every Wildcard ability but the capstones (they stay the level 60 roll's, something to chase) is a **Skill Card**, and
every talent a **Talent Card** (the talent at its top rank: one card, bought or opened, and it is complete), each
Common, Rare, Epic or Legendary (Skill Cards by their power: the fight-changing cooldowns, forms and summons
Legendary, Metamorphosis, Icy Veins, Power Infusion, Bloodlust and the like, and each spec's signature (Frost Strike,
Bloodthirst, Mortal Strike, Holy Shock...); strong cooldowns, defensives and talent
abilities Epic; abilities from level 30 Rare. Talent Cards the same way: Legendary the talents a spec is built
around (Hot Streak, The Art of War, Sudden Death...), the rest by their tree row: 0-2 Common, 3-5 Rare, deeper Epic.
The lists are in `src/cards.cpp`; a talent that is a Skill Card already is no Talent Card). The versions of one
ability are one card: a talent's (the Mangle card, shown as the Mangle talent), a form's (Swipe), a faction's
(Bloodlust and Heroism). Slotted, it comes once the Hero can learn one of them and teaches every version the Hero's
faction and level allow (`Cards::Versions`: Mangle (Cat) and (Bear) both, Heroism for the Alliance). A card opened is
the **account's**
forever, for every character on it (`titan_cards` in the auth database, `data/sql/db-auth/titan_cards.sql`;
`src/cards.cpp`). Cards are slotted into Specializations' card slots (see Specializations).
- **Packs** (items: Skill Card Pack 910010, Talent Card Pack 910011, Golden Skill Card Pack 910012, Golden Talent
  Card Pack 910013) hold 5 cards of their kind: a rarity rolled for each (Common 70%, Rare 24%, Epic 5%, Legendary 1%),
  then a card of it, 3 times in 4 one suiting the Hero's role. Golden Packs hold Golden Cards only, one the account has
  no Golden copy of when it can.
- **Duplicates** (a card already owned) pay Emberspark back: 40, 120, 400 or 1,200 by rarity, 2,000 for
  a Golden Card. Every 10th duplicate of the account gives a free pack of the same kind, every 50th a Golden Pack of it
  and 2,000 Emberspark (`titan_card_tallies`).
- **Eyes of Unlearning** are the character's (its settings, `mod-titan-darkmoon`): one for every level from 8 to 60, four
  at the milestones (8, 10, 20, 30, 40, 50, 60), 74 in all, claimed in the window; past that two at a time for
  Emberspark, at level 60 only, on the climbing price (100, 125 ...). A prestige lets the levels be claimed again and
  starts the price over; the Eyes owed and not claimed before it are banked (setting 9) and come with the next claim. Spending them (rerolling an ability, a talent or a card just opened) comes with the
  Specializations.
- **Silas Darkmoon** (creature 910110, "Cards & Specializations", beside the Keeper of the Ember;
  `data/sql/db-world/titan_darkmoon.sql`) opens the **Darkmoon window** (the `Emberforge_Darkmoon` addon, prefix `EFDM`;
  `/darkmoon` opens it anywhere to look):
  - **Specializations**, the first page: the loadouts with their 8 card slots, the Eyes' leveling track and the Eyes
    for sale. **Edit Cards** opens the card editor: the 8 slots over the cards the account owns, Abilities (Skill
    Cards) and Talents (Talent Cards) side by side under one search bar, and a Golden tab with the Golden Cards. Click
    a card to put it in the chosen slot (the next empty one is chosen after); click a slot to choose it, right-click
    it to empty it. Each card shows its unlock level, each slot the level its card is expected at; locked, the editor
    only shows them. Filters:
    Role and School (Skill Cards; the catalog sends each card's role tags and school mask), Rarity (both lists).
    Searches (here and on the Cards tab) match every word against the card's name and tooltip text, read once by a
    hidden tooltip and cached (the client has no call for a spell's description); "quoted" phrases match exactly.
  - **Packs**: the duplicate tallies; the packs in the bags, opened here (the pack rips open and its five cards turn
    over; "Open all" opens up to 50 at once and lists the new cards) or from the bags; Skill and Talent Packs for
    Emberspark, at prices that climb with each purchase (1,000, 1,250, 1,500 ... 20,000, then 2,500 more each) and
    start over at a prestige; Skill Packs for 75 gold too (5 a week an account); Golden Packs for 20,000.
  - **Cards**: every card (by kind, rarity, not owned, Golden, a search) with what the account owns, any one but a
    Golden one bought at a fixed price: Common 500, Rare 5,000, Epic 12,000, Legendary 30,000.

  Its art (card frames and backs, packs, the border and background: `client-patch/darkmoon_art/`) is in the addon,
  `Art/`, made by `client-patch/build_darkmoon_art.py`.

## Emberspark
Project Emberforge's server currency, one balance per **account** (`titan_emberspark` in the auth database,
`data/sql/db-auth/titan_emberspark.sql`; `src/emberspark.cpp`), so the shop can sell and spend it too. Every change is
one atomic statement, logged in `titan_emberspark_log` with its reason. Earned by prestiges for now. GMs:
`.emberspark [amount]` adds to the selected player's (or their own) account, or shows its balance.

The balance also shows as an item, **Emberspark** (910050, `titan_emberspark_token.sql`): a currency token in the
currency slots (the Currency tab: `CurrencyTypes` 901) that the client's own windows can price goods in
(`ItemExtendedCost` 3901, 3902 and 3903: 500, 5,000 and 7,500, the Keeper of the Ember's). It only mirrors the balance: set to it on
login and before the Keeper's goods are shown (`Emberspark::Sync`), lowered by every `Spend` (an `Add` leaves it
for the next Sync: it may run off the player's map thread); nothing spends the item itself. The client side (`Item`, `ItemDisplayInfo` 90003 with the Emberspark icon, `ItemExtendedCost`,
`CurrencyTypes`) is `client-patch/patch_items.py`.


| Entry | Item | Effect |
|---|---|---|
| 910001 | Titan Soul of Rested Experience | Grants 4 levels of rested experience (kill XP doubled across the next 4 levels' worth of XP). Can exceed the normal `Rate.Rest.MaxBonus` cap. Does nothing at max level. |
| 910060 | Runic Enhancement Unlearning Scroll | Unbinds both of the current specialization's Legendary Runes (out of combat; kept if none is bound). 7,500 Emberspark at the Keeper of the Ember. Icon `icons/INV_Emberforge_RuneUnlearningScroll.png` (display 90004). |
| 910002 | Veridus | Epic one-handed sword with a custom model (display 90001) converted from a Legion artifact export. Placeholder stats for testing. |

Get one in game with `.additem 910001` (or `910002`).

The item SQL in `data/sql/db-world/` is applied automatically by the database updater.

### Client patch
New item entries also need a row in the client's `Item.dbc`, otherwise players see a red "?"
icon: add them to `client-patch/patch_items.py` and rebuild `patch-enUS-4.MPQ` (see
`client-patch/README.md`, which also covers custom models). The item borrows spell 3361 only so the
3.3.5 client lets it be used; the script intercepts the use and the spell is never cast.
A dedicated spell in the client patch gives it a proper "Use:" tooltip line.

## Emberforged Hero

Every Hero wears the Emberforged Hero buff (90600, with two hidden halves 90601 and 90602:
`client-patch/patch_player.py`), put on at login and after a resurrection (`hero_emberforged` in
`src/hero_resources.cpp`). It makes every stat count whatever the Hero rolled. On top of the Paladin base class's own
Strength to 2 attack power and Agility to 1 ranged attack power:

- Agility: 2 attack power, and 2 more ranged attack power (3 in all);
- Intellect: 3 ranged attack power, 2 spell power (damage and healing);
- Spirit: 0.25 spell power (damage and healing).

It also cuts the pushback of being hit while casting to 10% of the usual (90602: Reduce Pushback 90%): a cast is
delayed by 0.05 sec a hit instead of 0.5, a channel loses 2.5% of its time instead of 25%. Heroes are pulled from far
off and hit often; the full pushback left casters unable to finish a spell.

Energy in place of the Spectral Blade's Phantom Rush (it made that rune a must for every Energy build): Vitality (the
Rogue's, 31122/31123/61329) makes Energy regenerate 20/40/60% faster, not 8/16/25%, and Vigor gives 40 more maximum
Energy, not 10, 50 with Glyph of Vigor's (`hero_resources.cpp`; the client patch's `hero_tuning`).

The role chosen in the Classless window puts on its own buff (90603-90606, `client-patch/patch_player.py`) that only
shows it: since 2027-01-01 no role changes threat, damage taken or armor (Melee and Ranged had -50% threat, Tank +200%
threat, 5% less damage taken and 5% more armor). Healing
(`rune_power.cpp`, after every other bonus): the healer's heals are 58% less whoever casts them and whatever their role
(`HEALER_HEALING_POWER`: the heals of abilities tagged for the Healer role, `Wildcard::IsHealerHeal`, and of a
healer rune, `LegendaryRunes::HoldsHealerRune`; a role is changed at will, so it carries no cut); no heal is capped and shields are unchanged. Ranged keeps the usual cast times.

## Dungeon Journal
`/journal` or `/dj` (the `Emberforge_Journal` addon, `client-patch/AddOns/`; server side `src/journal.cpp`, addon
whispers with prefix `EFDJ`), laid out as Cataclysm's: a home page per expansion (its name the title, Dungeons and
Raids tabs, a search box, a grid of tiles), then an open book per instance (left: its plate and details, creature
levels as the world database has them after the level squish, map, each difficulty with its size, queue levels and
dungeon ID; right, by the tabs on the book's edge: its bosses, each with its creature's model as portrait, or all
its loot), and a page per boss (left: its model, level, classification and health; right: its abilities or its
loot). Abilities are the spells of the boss's C++ script file (`titan_journal_abilities`, written by
`tools/journal/abilities.py`) and its SmartAI casts, shown with the client's own descriptions; loot is its creature
and reference loot, uncommon gear and up. The server sends every boss's creature query response with the list, so
the client can draw the models.

The art and texts are the Mists of Pandaria client's own Journal (`Emberforge_Journal/Data.lua` and `Art/`, written by
`tools/journal/mop_journal.py` from what `tools/extract/EmberforgeExtract.exe` takes out of that client): each
dungeon's tile art, picture and story, each boss's portrait and story, and its abilities as the Journal has them
(headings, icons, flags such as tank, heroic or interruptible, their numbers from the spell tables, 3.3.5a's where the
spell is there). The addon matches the server's boss names to the Journal's; a boss it has no entry for keeps its
model and the spells of its script. Raids that Journal does not have (Classic's, the Burning Crusade's, Wrath's) get
the dungeon finder's art; Deadmines and Shadowfang Keep, rebuilt by Cataclysm, keep only their art. The bosses the
Journal has no portrait for get head shots in its style (`Art/EF-BOSS-*`, `Headshots.lua`), rendered by
`tools/journal/portraits.py` from the 3.3.5a client's own models: a creature's model, or a humanoid's character model
with its baked skin, hair, beard, helmet and shoulders, posed at the start of its Stand animation.

## Level and power squish
The game ends on Classic's numbers: the new level 60 is today's level 60 in power (`MaxPlayerLevel = 60`). Classic
stays as it is, 1-60; the Burning Crusade and Wrath both squish into 40-60, beside Classic's own 40-60
(`data/sql/db-world/zz_titan_squish.sql`, written by `tools/squish/squish.py`, which says how):

| Old levels | New levels | Content |
|---|---|---|
| 1-60 | 1-60 | Classic (unchanged) |
| 58-70 | 40-60 | Burning Crusade |
| 68-80 | 40-60 | Wrath |

- **Items** (weapons and armor): Classic's unchanged; the others' required level by that map, their item level onto
  Classic's curve there (a level 60 green is item level 65 whatever its expansion), stats and block by the stat budget ratio, armor and weapon
  damage by the item level ratio; random "of the ..." stats follow the item level.
  Items with no required level (many quest rewards: the quest has it) get one from where they come from: the
  lowest of the quests that reward them (a Burning Crusade or Wrath quest's level: Icecrown's rewards land at 57-60;
  a Classic quest's minimum level), else, past Classic's item levels, where their expansion's curve reaches their item
  level. They are then squished as the others; Classic's keep their power and get the required level.
- **Creatures**: their level by the map (the level decides the band, their expansion only where bands overlap), and
  Classic's stats rows at the new level: a Northrend mob at 55 is as strong as a Classic level 55 mob.
- **Quests**: their levels by the map (where bands overlap, by their zone's expansion).

It keeps every original value in `titan_squish_*_original` the first time and always computes from those, so it can
run any number of times. After an update puts original values back (a core update, another module's SQL), bump
`VERSION` in the script and regenerate: the updater runs a changed file again. Not squished yet: spells (ranks above
60 are simply out of reach; Death Knight abilities learned above 60 too), items
with no required level, and dungeon level ranges (with the dungeon scaling).

The squished items' steady "Equip:" spells (most of a Burning Crusade or Wrath item's spell power, attack power and
ratings, which the SQL cannot scale) become the stats they give at start-up, by the same stat budget ratio
(`ScaleSquishedSpells` in `src/dungeon_loot.cpp`, from `titan_squish_item_original`): Victorious Spellblade, a level 53
quest dagger, had 209 spell power, now 58. Procs and the like stay as they are.

## Dungeon scaling
Every 5-player dungeon is fought at every Hero's own level, Dragonflight's way (`src/dungeon_scaling.cpp`; it
replaced mod-autobalance):
- **The creatures are at the group's lowest level**, bosses 2 over (`BOSS_LEVELS`), with the core's own stats for that
  level (`Creature::SelectLevel`, through `OnBeforeCreatureSelectLevel`: health, mana, armor, melee damage). A creature
  gets its level as it spawns or respawns; whenever a player enters, every creature out of combat is set again to the
  lowest level of those in the dungeon. Their spells carry their native level's amounts (the template's level), so
  damage (their own buffs' too: Lightning Shield, damage shields) is scaled by their class damage at the level they
  are at over the native one, healing by their health; spells by a share of health stay. A dungeon is as strong as
  for 5 players, whoever comes. It follows the lowest level as players level up too (creatures out of combat).
- **Each player sees the creatures at their own level**: their level, health and maximum health are patched per
  receiver (`OnPatchValuesUpdate`): the level the player meets them at, and the health their damage takes to empty
  (a level 60 with a level 25 sees level 60 creatures with a level 60's health). Sent again when someone levels. In
  a group of one level, the health they see is the creature's own.
- **Boss mechanics players deal each other** (a spell they don't know: Krystallus' Shatter, cast by each stoned
  player on those around) scale from the dungeon's level (its Dungeon Finder target level) to the one hit's, with the
  ease. Triggers and creatures more than 10 levels from the dungeon's level (invisible stalkers, often level 1 or 80)
  have their spells scaled from the dungeon's level, not their own.
- **Creature damage multipliers are capped** at 3 (bosses 5: `MAX_DAMAGE_MODIFIER`, `MAX_BOSS_DAMAGE_MODIFIER`), melee
  and spells alike: each expansion tuned its own `DamageModifier` (dungeon elites: Classic's about 4.6, Wrath's 7.5 to
  15), so a level 20 pack of Wrath trash hit for hundreds.
- **Every player meets the creatures at their own level**: a creature counts as at the player's level, with its offset
  from the group's lowest. The damage a player above the group's lowest (and their pets) deals is scaled by the
  creature's health at its level over its health at theirs, and the group's level's health factors over theirs, the
  damage they take by its damage there over its own (`creature_classlevelstats`, its class): a level 45 with a level 12
  deals about 16% and takes about 4 times as much, as against level 45 creatures. Heals between players of different
  levels go by their health the same way.
- **Easier the lower the group**: at level 10 (and below) creatures have half their health and deal 75% of their
  damage, evenly up to the intended difficulty at level 60. Heroics are level 60: as intended.
- **Twice the health** throughout (`HEALTH_PASS` 2): on top of the above, every scaled creature has double its
  health: level 10 creatures have their whole health, level 60 ones twice it.
- **Health is health, never less damage**: every health factor (the ease, `HEALTH_PASS`, a Firepit wave's and group
  size's) is put on the creature's real health (`DungeonScaling::ApplyHealth`, at the group's lowest level, after the
  core sets its level's stats; the Firepit again once it sets a creature's wave). A Hero's damage is never lowered
  to make a creature harder: in a group of one level they deal and see their real numbers (it was once their damage
  divided instead, which showed them a fraction of it). Only a Hero above the group's lowest level has theirs matched
  to the level they meet the creature at.
- **65% more damage** throughout (`DAMAGE_PASS` 1.65): every scaled creature's damage to Heroes, and boss
  mechanics between players.
- **Bosses: 4.5 times the health again** (`BOSS_HEALTH_PASS`, +350%): a level 60 boss has 9 times its health.
- **Level 60 normal dungeons** (every Hero at the cap; 5-player dungeons only, not raids or the Firepit's maps): the
  end game. Health and damage are multiplied, so each creature keeps its own. Health on top of today's at the cap
  (`CapHealthOf`): non-elites and elites `CAP_HEALTH_PASS` 11.5 (elites mostly about 250K to 400K, some more;
  non-elites about 80K to 140K), bosses `CAP_BOSS_HEALTH_PASS` 4, at least 800K (`CAP_BOSS_HEALTH_MIN`; most 800K
  to 1M, Nefarius and Murmur about 2.9M). A creature built to fall to a hit (under 1,000 today,
  `HEALTH_PASS_FLOOR`; bosses always raised), critters, totems and triggers keep the formula; what a creature
  summons gets a quarter (`SUMMON_HEALTH_SHARE`).
  Damage is multiplied, so each creature keeps its own: `CAP_DAMAGE` 1.18 times `CAP_DAMAGE_PASS` 4 (trash swings
  about 1K to 2K, some more; bosses about 3K to 5K). Their gear is item level 95 there.
- **Heroic dungeons** (5-player, at the cap: health its own, `HEROIC_HEALTH_PASS` 70 for elites and non-elites
  (elites about 1.5M, some much more), `HEROIC_BOSS_HEALTH_PASS` 60 for bosses, at least 7.5M, all of it then 30% less
  (`HEROIC_HEALTH_CUT`: elites about 1M, bosses at least 5.25M); `HEROIC_DAMAGE` 3.4 over
  the normal level 60's damage (4 until 2026-12-29): trash swings about 3.4K to 7K; a boss and its summons a further
  25% less (`HEROIC_BOSS_DAMAGE` 0.75), its swings about 7.5K to 13K), for item level 120 gear. Classic
  dungeons get a heroic mode of their own
  (`client-patch/patch_heroic_dungeons.py`, which writes `titan_heroic_dungeons.sql` and the client's LFGDungeons.dbc
  and DungeonEncounter.dbc; MapDifficulty.dbc through `hd/make_atmosphere.py`): each of the 28 Classic Dungeon Finder
  entries gets a heroic one (LFGDungeons 295-322: Difficulty 1, TypeID 5, the heroics' group, level 60, the normal
  entry's target level), its map a heroic difficulty (mapdifficulty_dbc 758-776, a day's lockout), its encounters
  heroic copies (dungeonencounter_dbc and instance_encounters from 895, a last encounter ending the heroic entry: a
  Random Heroic rewards), its Dungeon Finder entrance, and the maps' creature and gameobject spawns `spawnMask | 2`.
  They join Random Heroic with the Burning Crusade's and Wrath's. **Open**: queued (each, or Random Heroic) or walked
  into at level 60 (`dungeon_access_template` 200-218, heroic, in `zzz_titan_dungeon_finder.sql`: the core had no door
  rule for them); `titan_heroic_dungeons_closed.sql` takes away the disables that kept them closed before release.
- **Heroic bosses** (`src/heroic_dungeons.cpp`, every Hero at the cap): a fury from 3 minutes of fighting
  (`ENRAGE_MS`), +20% damage every 20 sec, at most +200% (Ashen Empowerment's look). (Until 2026-12-29 each boss
  also brought one of four warned floor circles; removed.) Announced at the pull and as the fury begins.
- **Heroic trash** (`src/heroic_dungeons.cpp`, every elite but a boss): each knows one Heroic ability by its kind,
  the same creature always the same (`PoolOf`): casters by type (undead and demons Shadow Bolt, Shadow Word: Pain or
  Power Word: Shield; elementals and dragonkin Fireball, Lightning Bolt or Frostbolt; humanoids any of those or Heal),
  fighters too (beasts Rend, Poison or Enrage; humanoids Rend, Crippling Strike or Enrage; undead Crippling Strike,
  Poison or Rend; demons Crippling Strike, Enrage or Stomp; elementals, giants, mechanicals, dragonkin Stomp,
  Crippling Strike or Enrage). Amounts are a share of the target's maximum health (bolts 12-15%, damage over time
  12-18% in all, Crippling Strike 8% and a 40% slow, Stomp 12% around it after a 2 sec warning, Heal 20% of an ally
  under 60%, a shield 15%, Enrage +20% damage and haste under half health), outside the dungeon's scaling
  (`HeroicDungeons::OwnSpell`); casts can be interrupted. One elite in five is a **Heroic Champion**: 30% larger,
  60% more health, 25% more damage, a second ability, and an Emblem of Heroism for every Hero when it dies.
- **Classic's single-stat gear** (`SecondStats` in `src/dungeon_loot.cpp`, at start-up, before the dungeon copies):
  every Classic weapon or armor piece, uncommon to epic, with only one stat gets a second: Stamina beside a primary
  stat or anything else, Intellect beside Spirit, and beside Stamina the piece's own primary (cloth, wands, staves
  Intellect; leather, mail, daggers, fist weapons, ranged Agility; plate, shields, other weapons Strength; jewelry,
  cloaks, held items one of the three by the entry), at two thirds of the first's worth, then both raised together
  to the slot's whole stat budget if they spend less. Not the squished Burning Crusade and Wrath items.
- **Dungeon gear at 60** (`src/dungeon_loot.cpp`, `DungeonGear::CAP_FIRST`): with the party at the cap, a dungeon's own
  items drop as their level 60 copies of a second block (1200000 on, two an item): item level 95 with the item's own
  quality in a normal dungeon (and from a heroic one's trash), item level 120 and Epic from a heroic boss. Levels 1-59
  keep level + 20 (the old level 60 copies, item level 80, stay as they are).
- **Releasing in a dungeon** (`src/dungeon_release.cpp`): a Hero who releases their spirit in a 5-player dungeon
  (normal or heroic) comes back to life at its entrance, inside (its entrance area trigger's target), at full health
  and mana; in a dungeon of several wings on one map (Scarlet Monastery, Dire Maul, Maraudon) at the entrance they came
  in by (the trigger target nearest where they arrived, remembered for the instance), else the one nearest where they
  fell; their corpse turns to bones. Not in raids, battlegrounds or the Firepit, nor when logging out dead.
- **Area spells** (`AreaShare` in `src/dungeon_scaling.cpp`): a creature's spell that hits several (an area or a chain:
  Chain Lightning, Volatile Infection) takes 2.5x of the cap's 4x damage and 1.7x of heroic's 3.4x, and a non-boss's hits
  at most one and a half of its swings (a tick three quarters of one). In a heroic every other creature spell armor
  does not take (any school but Physical) takes 1.7x of heroic's 3.4x too (`HEROIC_SPELL_DAMAGE`): the pass was sized
  for blows, which armor cuts; Nethekurse's Death Coil hit item level 120 Heroes for 4K to 9K. A squished creature's spells (the Burning Crusade's
  and Wrath's, whose levels the squish lowered but not their spells' amounts) scale from its original level
  (`titan_squish_creature_original`): a level 80's at 60 about a fifth. Boss mechanics a player casts on the others
  (Volatile Infection's burst) alike.
- **Triggers' spells uncapped**: the trash spell cap (at most so many of a creature's swings) skips invisible triggers,
  whose swing is next to nothing: Skadi's Freezing Cloud on the floor did no damage.
- **Spend cap** (`CapSpend` in `src/dungeon_loot.cpp`): a Burning Crusade or Wrath item's stats (and its Dungeon Scaled
  copies') spend at most 2.5 times its slot's stat budget on a one-hander, 1.5 on a two-hander or ranged weapon, 1.3 on
  anything else: their caster weapons carried spell power far past it (Wrath's one-handers five times; Singing Dagger 93
  at item level 85, now about 46). Classic's items keep theirs.
- **Ridden vehicles** (`VehicleScale` in `src/dungeon_scaling.cpp`): a fight between a drake a player rides (the Oculus)
  and a dungeon creature runs as it was made, both sides at their original levels, then by each one's health now over
  its health then: a drake's spell by its target's, the creature's on a drake by the drake's (its blow first back to its
  original level's). None of the dungeon's damage factors, passes or caps.
- **Skadi's harpoons** (core: `spell_skadi_launch_harpoon` in `boss_skadi.cpp`): each Launch Harpoon that hits Grauf
  takes a third of his health after every damage modifier (the dungeon's scaling, runes), the third killing him: always
  three, as on retail.
- **Queueing again** (core: `LFGMgr::JoinLfg`): a full dungeon finder group queues anew, whether or not its last dungeon
  counted as done; only one short of members looks for the rest for its own dungeon. A full group whose run never
  counted as finished (a server restart, a dungeon walked into instead) was told a party member did not meet the
  requirements until it disbanded.
- **Walking out** (core: `WorldSession::HandleAreaTriggerOpcode`): a dungeon finder group's member who walks out of a
  dungeon goes back where they queued, as before; one with no such place (they walked in, or it was used already) comes
  out at the dungeon's doorstep, by the exit's own target, not at their hearthstone.
- **No dungeon keys** (`titan_dungeon_keys.sql`): the doors that asked for a key (Scholomance's Skeleton Key,
  Stratholme's Key to the City, Blackrock Depths' Shadowforge and Grim Guzzler keys, Dire Maul's Crescent Key, The
  Scarlet Key, Gnomeregan's Workshop Key, Blackrock Depths' Prison Cell Key, the Burning Crusade's Shadow Labyrinth,
  Arcatraz and Shattered Halls keys) need none: plain ones start open, those whose opening runs an event (Uldaman's
  Keystone, the Shadowforge Lock, Stratholme's Gauntlet and Service Entrance gates, Dire Maul's Gordok doors, the
  Scarlet Chapel Door, Blackrock Depths' prison Cell Doors) open with a click. A client with the old lock in its cache
  (Cache/WDB) still asks for the key on those until it is cleared.
- **No entry requirements** (`titan_dungeon_requirements.sql`): no 5-player dungeon asks for a key, a quest or an
  achievement to enter, walking in or by the dungeon finder (the Burning Crusade heroics' Flamewrought, Reservoir,
  Warpforged, Auchenai keys and Key of Time; the Caverns of Time's attunements; Pit of Saron's and Halls of Reflection's
  quests). The raids' heroic achievements stay.
- **Dungeon BoEs** (`src/dungeon_loot.cpp`, `DungeonGear::BOES`, `tools/scaling/dungeon_gear.py`): the world's
  uncommon to epic gear that binds when equipped and drops in dungeons (4,359 items) drops there again as itself, at
  the party's level (a fourth block, 1300000 on, 60 entries an item): an uncommon's every 5 levels from 5 at level
  + 15 (under level 5 as any world piece), a rare's every level at level + 25, an epic's at level + 40 with an epic's
  budget (above anything else at its level); at 60 item level 85, 95 and 110 (over a normal dungeon's 95, under a
  heroic boss's 120). A Classic green's random property (fixed amounts) becomes a Leveling Scaled suffix of its kind
  on the copy. They were Leveling Scaled pieces 30% of
  the time and gone otherwise. Tagged **Dungeon Scaled** under the item name (`Emberforge_Resources`), as are the
  dungeons' own copies.
- **Equip lines scale** (`EquipStats` in `src/dungeon_loot.cpp`): every Dungeon Scaled copy's steady "Equip:" spells
  (spell power, attack power, mana per 5 sec, a rating, block value, health per 5 sec, spell penetration) become the
  item stats they give, scaled with its other stats (they kept their fixed amounts: a level 36 piece's +20 attack
  power on its level 10 copy). About 93% of the dungeon items' equip spells convert; procs, one school's damage and
  the like stay as they are.
- **Dungeon gear's stats** (`DungeonBoost` in `src/dungeon_loot.cpp`): every copy of a dungeon's own item (not the BoEs)
  whose stats spend less than its slot's stat budget at its item level (RandPropPoints.dbc's column for the slot; the
  stats weighed as Blizzard's budget weighs them: attack power half a point, spell power 0.86, mana per 5 sec 2.5,
  resistances counted) has them all raised in proportion to spend it whole (Naglering: a little stamina and defense, the
  rest in a thorns aura worth nothing at 60), then its primary stats (strength, agility, stamina, intellect, spirit) 20%
  more. A piece with no stats at all (its worth in a proc or a resistance) stays.
- **Satchel of Helpful Goods** (`ScaleSatchels` in `src/dungeon_loot.cpp`): the dungeon finder's first random dungeon of
  the day's bag gives its gear (rescaled in place at start-up, as a copy is) at the item level of the levels each
  satchel is for, between the Smoldering Adventurer's Cache's and the dungeons' own: 30, 40, 50 and 65 for the lower
  satchels (51999-52002), item level 85 for the one at the cap (52003), under a normal dungeon's 95.
- **Heroic Dungeon upgrades** (`src/heroic_upgrades.cpp`, `titan_heroic_upgrades.sql`, the `Emberforge_Upgrade`
  addon): a heroic boss's piece is **Heroic Dungeon 0/8** (its tooltip says so under its item level:
  `Emberforge_Resources`), and Emblems of Heroism (40752) take it up to 8/8, 3 or 4 item levels a rank (124, 128, 131, 135, 139, 143, 146, 150: `DungeonGear::UpgradeItemLevel`,
  `UPGRADE_TOP_ITEM_LEVEL`; 2 a rank, to 136, before 2026-12-29), its
  stats, armor and damage those of the higher item level (a third block of copies, `DungeonGear::UPGRADE_FIRST`
  1210000 on, eight an item, made at start-up beside the others; the client's Item.dbc rows from
  `client-patch/patch_items.py`). A rank costs 5 Emblems, each next one 3 more (5, 8, 11 ... 26: 124 from 0 to 8);
  several ranks go at once. The piece stays the very item, worn or in the bags: only its entry changes (its
  enchantments, gems, random suffix, its suffix's numbers following the new item level, and durability kept).
  - **Emblems**: every heroic boss gives each Hero in the dungeon 1, its last boss (the one ending it for the
    Dungeon Finder: `instance_encounters`) 3. Game masters get none.
  - **The Item Upgrade window**, opened by talking to the **Upgrade Forgemaster** (911800, an Ethereal: placed by
    hand with `.npc add 911800`, the SQL spawns none): the piece's icon (click it for a grid of every Heroic piece
    you wear or carry), its name and rank, **Upgrade To:** (any rank above, each with its item level and cost), the
    piece's numbers now and at that rank side by side (the server sends them: item level, armor, damage per
    second, its stats and suffix's), the total cost and **Upgrade** (confirmed first). The upgrade itself is checked
    again on the server, within 15 yards of the Forgemaster it was opened at. Addon whispers, prefix `EFUP` (the
    header of `heroic_upgrades.cpp` lists them).
- **`.dungeonscale`** (GM): what the scaling does here: the creatures' level, whether you count (GMs do not:
  entering in GM mode leaves the creatures at their own levels), and for the creature selected its levels (template,
  now, to you) and the factors on your damage to it and its to you.
- **Experience** for a kill is each member's own: what `Acore::XP::Gain` gives for the creature at their level, split
  evenly over the group's members in range (the core's, nothing for a creature gray to them, is replaced). Prestige's
  bonus and experience auras apply.
- Not converted: absorb shields across levels (a level 45's shield on a level 12 is a level 45's; a creature's absorb
  shields keep their native amounts), and the level
  difference in hit, dodge and crit chances (the higher players fight creatures below them: a small edge).

## The Firepit

An endless wave arena on a map of its own (760, Trial of the Champion's arena: see **The map** below), solo or for a
group of up to 10, and the rune testbed (`src/firepit.cpp`, `data/sql/db-world/titan_firepit.sql`, the
`Emberforge_Firepit` addon).
- **The queue** is a tab of the group finder (The Firepit, beside Dungeons and Player vs. Player:
  `Emberforge_Journal/MicroMenu.lua`; it opens in the screen's middle at 1.5 times a panel's size, draggable, Escape
  closes it), the Firepit addon's 16:9 window over a painting of the ring under a dark veil,
  thin bronze lines and ember-lit headers (its art from `client-patch/build_firepit_art.py`: `Background.blp` from
  `icons/ui/FirepitBackground.png`, `Chrome.blp` the veil and lines drawn at the addon's layout, the button). Two
  tabs in its header: **Tier I, the Arena** (waves 1-105) and **Tier II, the Depths** (106-210: sealed, saying why,
  until the Hero has cleared 105; the painting tinted crimson). The window opens on the tier last played
  (`EmberforgeFirepitTier`). Each tier its own page: on the left its rules, its potential rewards (the Depths: their
  spoils, Tier II gear, the tier sets, Marrowgar's mount) and the group (a slot a member: portrait, level, answer); on
  the right the Hero's records for the tier by bracket (solo, duo, trio, a group of 4-10: `titan_firepit_records`,
  split by the add-on: up to 105 the Arena's, a check at 105; past it the Depths'), how far into the tier they are (a
  bar to 105; below, the deepest wave and the next major), where the run starts within the tier (the Arena wave 1 or
  any 5th wave every member has reached; the Depths 110 on, or 105 until 110 is reached) and the button; along the
  bottom, the monsters' health and numbers for the group's size. **Leaderboards** (a record, or the Leaderboard
  link): in the window's place, the tier's, by bracket along the top; runs, each row naming every Hero who was in the
  run (`titan_firepit_runs`, `titan_firepit_run_members`: `SaveRun` writes the run's row with each wave cleared;
  `SendBoard` answers BOARD,<tier>,<bracket>). The Arena ranks runs that cleared 105 from wave 1 first, the fastest
  clear on top, then by wave, then by the time it was reached; the Depths by the deepest wave, then the shortest time
  since the Depths began (a run come down from 105 and one started at 110 on the same board). Each Hero once a board,
  on their best run (a run with a Hero already on it is left out), 25 rows (8 shown, the wheel scrolls); the viewer's
  best pinned along the bottom with its rank when they are not on it. The records kept before the boards came over as
  legacy rows (one Hero, no time, after the timed at the same standing). Alone, the Hero goes straight in; a group's leader queues and
  every member is asked to accept (40 sec, a ready-check popup); once all have, everyone goes from wherever they are.
  From level 10, every
  member; alive, out of combat and out of any instance, 10 at most. The requests (STATE, QUEUE, ACCEPT, DECLINE,
  LEAVE, BOARD) are answered on the world's thread (members on other maps are teleported from there). The **Firepit Keeper**
  (910140, Grimstone's look) beside Silas Darkmoon in Stormwind and Orgrimmar opens the tab, and shows the leaderboard
  in chat. Everyone goes to a fresh instance of map 760. `InstanceOverride` (core) sends them there and lets 10
  in; the instance's script is the Firepit's own (`FirepitInstance`), which sends away any creature the map loads.
- **The map** (760, "The Firepit"): Trial of the Champion's (650) under its own name, sky and loading screen. The
  client patch (`client-patch/hd/make_atmosphere.py`, patch-enUS-8) adds its Map.dbc row (map 650's Directory, so
  the same terrain), its MapDifficulty rows, a LoadingScreens row (the Firepit's painting) and a Light for the whole
  map. The server: `titan_firepit.sql` (`map_dbc`, `mapdifficulty_dbc`, `instance_template`) and the
  `ac-firepit-map` service in docker-compose.yml, which copies map 650's terrain, collision and navigation files as
  map 760's in the data volume before the worldserver starts (`tools/firepit-map.sh`; by hand outside Docker:
  `tools/firepit-map.sh <DataDir>`). The arena: centre (746.5, 618.5), floor 54 yards out; the enemies come in on the
  floor around its edge (38-46 yards out: the gates' tunnels are not all walkable). The zone name the client shows
  is still the terrain's own.
- **The Depths and Tier 2** (761, "The Firepit Depths": `MAP_DEPTHS`, `DESCENT_WAVE`, `BeginDescent`,
  `DescentTick`, `Descend`, `OpenRun`, `Carry`): wave 105 cleared, the Firepit falls. A 10 sec scene: rings of cracks
  run out from the pit a second at a time with eruptions and quakes, the crowd roars, then a great blast throws the
  Heroes up (Slow Fall) and the run goes down. The world's thread opens a new instance of map 761 (Trial of the
  Crusader's lower ring, where Anub'arak is fought) with everything the run carries (each Hero's record, so the spoils
  they earned, the kills, the time, the cleared wave and the achievements' counts); they come in high over its ring
  and fall slowly into it, and wave 106 starts 15 sec later. The old instance lets them go without a fall or a
  mailed spoil, and ends the run for anyone still there after 30 sec. A run started past wave 105 (the 110
  checkpoint on) starts down there. Tier 2: every wave past 105 has twice the health and twice the damage
  (`TIER2_HEALTH`, `TIER2_DAMAGE`, in `WaveHealth` and `WaveDamage`). The map: Map.dbc row with 649's Directory as
  a dungeon, the Firepit's difficulties and loading screen and a bright icy blue light (`make_atmosphere.py`; its
  braziers and pit burn blue, `DepthsDecor`), the server's rows in `titan_firepit.sql`, and `tools/firepit-map.sh` copies map 649's files as 761's. The ring (`Arena`: each
  instance's own `CENTER`, `ARENA_RADIUS`, `SPAWN_RADIUS_*`): centre (738, 140, 142.2), 48 yards, enemies in 34-42
  yards out (worked out from Anub'arak's burrows: to be checked in game). No stands or crowd down there; the braziers
  follow the ring's size. The Firepit add-on knows the map by its name.
- **The arena dressed**: each run places the client's own fire (`DECOR_RINGS`, game objects 910141-910147): a low
  fire pit in the middle, sixteen Dark Iron braziers along the wall, embers and smoke rising by it, lava pillars at both
  gates (nothing tall or bright where the fighting is). The Heroes arrive around the pit, and
  the addon shows the Firepit's own title as they do. The client's lighting patch gives the map a warm ember light
  under a red sky (`client-patch/hd/make_atmosphere.py`).
- **Waves** (The Firepit Ignites) every 75 sec (or 10 sec after the last enemy dies), around the arena's edge: wave n
  brings min(24, 4 + n/3) enemies plus one for each Hero past the first (32 at most), from the roster
  (`src/firepit_roster.h`, generated by `tools/firepit/firepit_roster.py` from the world DB): a chapter of 5 waves per
  dungeon in leveling order, Ragefire Chasm to the Halls of Reflection (49 dungeons, 189 kinds, waves 1-245; past it,
  the last's), each bringing up to 4 of its most common ordinary enemies (no C++ script, no boss, trigger, civilian,
  vendor, vehicle, critter or totem, nothing unattackable), one a wave, the newest six in a wave; its first wave's news
  names it. Healers (by name) come one a wave at most, two alive at once at most (`IsHealer`); casters (mage or paladin
  class) one alive at once to wave 30, two after (`MostRanged`; a pick past a cap becomes a fighter).
  Health (`WaveHealth`) is (0.70 + S (0.05 (n-1) + 0.0008 (n-1)^2 + 0.003 max(0, n-45)^2)) x 0.8 of a level-scaled
  dungeon enemy's (each a fifth less: the waves bring many more; `DENSITY_HEALTH`), 80% more for each Hero past the
  first; damage (`WaveDamage`) 1 + S (0.015 a wave from 30 to 45, 0.02 a wave after), 10% more a Hero; S = 1 + 0.12 a
  Hero past the first (a group's curve is steeper). The pressure is density, sustained damage from many, not one-shots.
  Alone wave 45 is 3.6x health and 1.23x damage, 65 6.7x and 1.63x; five Heroes at 65 40.5x and 2.7x. A boss's warned
  blows on the floor punish hard (`BossGround`): their share of health times 1.6 at waves 5-15, 2.2 at 20-30, 2.6 at
  35-45, 3.0 from 50, 85% of a Hero's health at most (nearly a one-shot when caught low). Every 5th wave is a boss (with
  whatever the wave before left alive; a boss enters past the field's cap) (`BOSSES`), 2.0x health and 1.1x damage at
  waves 5-25, 2.2x and 1.15x at 30-40, 2.5x and 1.2x from 45 (`BossHealth`, `BossDamage`); the waves' timer waits while
  it lives, 20 sec after it falls. Survivors stay. At the field's cap (12 alive and 5 more a Hero: `MostAlive`) the rest
  wait as **reinforcements**, one entering 2 sec after room opens; and **Pressure** builds: the cap full 30 sec running,
  enemies deal 5% more, 5% more every 30 sec after (20% at most), cleared by 10 sec under the cap (`Enemy::pressure`).
  No one is killed by it. **Before a boss** the wave's timer runs on, the field clear or not; its last 20 sec are the
  warning (`_preparing`). Only a boss alive stops the timer; a cleared boss wave with a Hero standing revives the fallen
  at the pit's edge (half health and mana, 5 sec protected: `Recover`, `IsProtected`). Records and checkpoints use the
  highest fully cleared wave (`_clearedWave`). **Tank priority** (`Tank`, `Prioritize`): at a wave's start and as each
  enemy enters, it turns to the run's first living tank, its threat there raised to the most of its own, 500, or 150% of
  anyone else's, and so again every second while the tank lives (not over another's taunt). The H message's last three
  fields: Pressure's stacks, the cap, the reinforcements waiting. Enemies that stray off the floor (past 52 yards, or up
  in the stands) are put back on its edge.
- **Damage by role, solo** (`RoleDamageTaken`, `ROLE_DAMAGE_*`): in a run started alone, every hit and mechanic on the
  Hero (or their pet) is scaled by their role: a Healer takes all of it, a Tank 75%, Melee, Ranged or no role 25% (a
  damage dealer could not get past wave 10). A group's run takes it all, whatever the role. It stacks with the wave's multipliers and dungeons' boss factors; health is unchanged.
- **Nothing restores between waves**: what a wave took stays taken (a boss wave's fallen still rise at half).
- **Party tactics** (`PartyTactics`, three Heroes or more: `PARTY_FROM`): a tank holding everything was the whole
  fight, so the enemies spread their harm over the party, each ability on its own timer, by an enemy of the kind
  (melee: tanks and fighters; casters: the ranged, casters and healers; a lone boss does all; never a major boss),
  shares of max health times `PartyScale` (1 + wave / 40, 2.5 at most): **Rending Wound** (93493, wave 1+, every 10
  sec: a Bleed on 1 + Heroes / 4 within 10 yd of a melee enemy, 1% a second a stack, 3 stacks, 10 sec, no dispel),
  **Ground Slam** (1+, every 14 sec, a melee enemy near 2 Heroes: 8 yd around it, 2.5 sec warning, 15% Physical; a
  minor blast, not spaced), **Searing Hex** (93494, 5+, every 12 sec: 1 + Heroes / 3 Heroes, 1.5% a second as Fire,
  12 sec, Magic), **Mortal Wound** (93495, 10+, every 15 sec: a melee enemy's target, healing taken -40%, 8 sec),
  **Flame Wave** (93497, 10+, every 25 sec: a caster's 2.5 sec cast, interruptible; done, 10% Fire on every Hero:
  `spell_titan_firepit_flame_wave`, `titan_firepit_party.sql`), **Curse of Ash** (93496, 15+, every 20 sec: 1 +
  Heroes / 4 Heroes, damage done -20%, 15 sec, a Curse). The bleeds and hexes burn once a second from the server.
- **World affixes** (`Affix`, `AffixesAt`, `UpdateAffixes`, `Affixes`): the Affix Compendium's sixteen (the old pool
  retired). A new one at waves 10, 20, 30, 40; from 50 every 10 waves the oldest replaced; four at most; the order a
  shuffle seeded by the week (`AffixRotation`), so every group (and a checkpoint start) gets the same set for a wave;
  each one's timer fresh as it enters. Damage is a share of max health from an invisible source (`AffixSource`, `Burn`,
  `PartyHurt`); two dangers may resolve together, a third within 3 sec of them waits (`Spaced`, `MAJOR_STACK`). Each has
  its own spell, 93981 on in the enum's order (`SpellOf`: a mark, debuff or buff, and its blows' name in the combat
  log), with the Compendium's icon (`icons/spells/Firepit_Affix_*.png`, 64x64). Blazing Winds and Necrotic never
  together (`Incompatible`). In the Depths (`Deep`: past wave 105) every affix but Falling Debris hits 50% harder
  (`AffixHarm`, by its log spell, in `Burn`, `PartyHurt` and a blast's landing, soaks too) and comes a quarter
  sooner (`AffixEvery`); Fortified gives 50% more health, Necrotic stacks once a second up to 35 (70%), and
  Vengeful has no ghost cap (`DEPTHS_*`). **Molten Ground** (20 sec: one Hero, two of 4+, none in a pool, marked 3 sec; then a 6 yd
  pool where they stand, 20 sec at 3%/sec; `Mark`, `MarksTick`, `LayPool` with `POOL_MOLTEN`: two solo, six in a group);
  **Inferno** (30 sec: a firestorm along a marked path from near the wall, 3 sec warned, 9 yd/sec: 25% and knocked
  aside, once a Hero; `Storm`, `StormsTick`); **Vengeful** (no timer: every enemy a Hero kills, `Killed`, sends a ghost,
  910129, from the arena's edge on the far half from them, not selectable or attackable and immune to all, following
  them 15 sec at 50% speed; reaching them, 20% Shadow and gone; at most 5 out at once, `VENGEFUL_MOST`, until
  `DESCENT_WAVE` (105), none past that; `Ghost`, `GhostsTick`); **Burning Trail** (24 sec: a
  Hero, two of 4+, 8 sec, a 3 yd patch under them each second at 3%/sec until the wave clears, 32 at most; `TrailsTick`,
  `WaveAffixesEnd`); **Necrotic** (an enemy's melee hit, bosses' too: a stack every 1.5 sec at most, 2% less healing
  received a stack, 25 at most, 7 sec; `DealDamage` on `DIRECT_DAMAGE`, `ModifyHealReceived`); **Fortified** (the wave's
  enemies but its bosses 25% more health and the 93986 buff; the forces badge); **Blazing Winds** (40 sec: 3 sec warned,
  then 8%/sec on every Hero for 8 sec); **Eruption** (30 sec: a quarter of the ring, 4 sec, 10%, then burning 15 sec at
  6%/sec; `Hazard`, `LayHazard`, `HazardsTick`); **Stampede** (28 sec: one of four gates, a 12 yd lane marked 5 sec; a
  war beast, 910104, charges down it at 28 yd/sec: 35% Physical and knocked aside); **Falling Debris** (26 sec: a 4 yd
  circle under every Hero and one more, 4 sec, 25%; rubble where each lands, 910149, solid for 15 sec; `RubbleTick`);
  **Ashen Winds** (35 sec: three ember lanes, 4 yd either side, shown 5 sec; then the gust burns down them for 6 sec,
  6%/sec on every Hero in one; no push, which stopped casts; `GustTick`); **Rupture** (32 sec: the ring in thirds,
  erupting in turn from 3 sec, 3 sec apart, 25% and thrown into the air; only the next section to go off is marked,
  its warning laid as the one before erupts); **Marked for Destruction** (30 sec: an 8 yd
  circle under a Hero, 5 sec, a soak of 90%, 45% solo, split among those in it; empty, half of it on everyone;
  `Blast::soakName`); **Soul Tethers** (25 sec, two Heroes or more: a pair, two of 4+, 8 sec, 5%/sec Shadow each while
  over 10 yd apart; `TethersTick`); **Flame Jets** (22 sec: three of eight vents on the wall, four among 4+, never the
  last ones, a 5 yd stream to the revival ring: 4 sec, 10%, then 10%/sec for 6 sec); **Shattered Ground** (26 sec: a 10
  yd circle, under a Hero where a crater may lie, 5 sec, 20% Physical and 40% slower 3 sec, then a crater 15 sec at
  4%/sec; `POOL_CRATER`). The Forgewarden keeps the old Searing Brand as his own (`BrandHero`, `BrandsTick`). The
  tracker's X message lists them: the add-on shows each one's icon with what it does on hover, their names beside.
- **Control zones** (`ControlCast`, `titan_firepit_control`): a roster creature's spell that would stun, silence or
  interrupt a Hero (a stun or silence aura, or an interrupt, on anyone but itself) is never cast. A zone is laid on the
  floor instead, under its target (or at its aim, or around the caster for one around itself; the spell's reach, 4 to
  12 yards): yellow a stun, blue a silence, purple an interrupt (the decal slots soak, frost and heal, repainted in
  `build_firepit_decals.PALETTES`; what used them before is light blue as it was). 2 sec later every Hero still in it is
  stunned 1-3 sec or silenced 2-4 sec (the spell's own length; Stun 56, Silence 15487), or, if casting, has the cast
  stopped and its school locked 3 sec. One zone a caster every 6 sec. A stun or silence a creature puts on a Hero any
  other way (a script's aura, a proc) is taken off at once (`OnAuraApply`).
- **Fireforged looks** (tools/scaling/firepit_gear.py `FIREPIT_LOOKS`): the Firepit's armor is its own set, not the
  Leveling Scaled pool's: by armor and slot, the Blackwing Lair sets' displays (cloth Nemesis, leather Bloodfang, mail
  Dragonstalker, plate Wrath); weapons, cloaks and jewelry keep the pool's.
- **Creature textures** (`creature_gltf_to_m2.MAX_TEXTURE`): a glTF creature's textures are shrunk to 1024 pixels a
  side at most; the 3.3.5 client crashes loading a larger (uncompressed, palettized) BLP. Decals sit on the arena's
  floor as `FloorAt` finds it, probed from just above the centre's height (never the stands or the rim's fences).
- **Decal sizes and timers** (`Lay`, `LayTimers`, `TIMER_WIND_UPS_MS`): a decal object is sized before it joins
  the map (AddToMap sends it at once; the client draws it at the size first sent, and takes a later change
  unreliably). Each timer grows in its own model (ground_zone `grow`: a Stand of the wind-up plus a 2 minute hold, a
  bone scale from 6% to all; a line's piece across only), over the longest of 11 wind-ups (1 to 12 sec; GO 910450
  + 48 x wind-up + 8 x colour + shape, displays 9989 on) that fits the warning, laid when that much is left. A
  line's pieces are cut to their 2 yards in the model (`x_range`), their textures running on past it, so they meet
  at hard edges (a texture's faded end blurs into a dark seam at a distance).
- **Disconnects and restarts**: an arena with no run in it (a restart; a run ended while away) sends a Hero who
  enters it home and unbound (`OnPlayerEnterAll`, STRANDED). Records are saved at every cleared wave (`SaveRecords`).
  A Hero logging out mid-run gets their earned spoils mailed (`MailSpoils`), or their unclaimed ones after the end.
- **Minor effects** (`firepit_effects.py` `MINOR_*`, `Fireforged::RollEffect`): every Firepit piece and every
  Emberforge Cache piece (`smoldering_cache.cpp` `AddMinorEffect`, enchantment slot after the suffix's three) carries
  a steady-stat effect of the Hero's role at 35% of its numbers: its own enchantments (43000 + effect x 37 + tier,
  named "Equip: ..."), the effect's equip spell, its amount cut by `MinorOn` (fireforged.cpp). Never a stat the piece
  already has: no spell power with a Sorcerer suffix or a spell power bonus effect, no attack power with Hunt or
  Hawk or an attack power one (`SteadyStatsOf`, `Fireforged::SteadyStatOf`, `SteadyStatsOfItem`). Healers roll Owl
  (Spirit) too; plate takes Owl. A spawn waiting with the reinforcements keeps its wave (`Spawn::wave`: a loot
  boss's spoils, a major's fight), and a boss waiting there holds the waves; spoils earned are mailed on any leave.
- **Heals as cast**: the rune and Monk scripts that answer a heal in AfterHit take its amount in OnHit
  (`_castHeal`), as by AfterHit the core keeps only what it healed (nothing on a full ally).
- **Item armor** (`hero_resources.cpp`, `titan_hero_item_armor`, on a core hook `OnPlayerAfterUpdateArmor` in
  `Player::UpdateArmor`): the "armor from items" percentages (`SPELL_AURA_MOD_BASE_RESISTANCE_PCT`), which the core
  multiplies, add together; the Bear and Dire Bear Forms' (1178, 9635) count the cloth and leather pieces' share of
  item armor only.
- **Class fixes** (`hero_resources.cpp`): Maelstrom Weapon (51528-51532) needs no weapon type; Fel Armor keeps a
  hidden healing aura (90609, `spell_titan_fel_armor_healing`) of its Spirit share and flat bonus; Magma Breaker
  drops Lava Lash's off-hand need; Berserker Stance, Summon Succubus and Summon Felhunter (quest spells, no trainer)
  are in `LEVEL_ONE_ABILITIES`; the Demon Hunter's 90116 is Fel Metamorphosis (one name, one spell in the client).
- **Prestige per specialization**: `LegendaryRunes::OnPrestige` and `Specs::HasLocks` take the active
  specialization's only. Talent rolls weight a cast-time or spell haste talent for a known ability x3
  (`SPEED_WEIGHT`). The Classless window's known abilities and talent ranks come as K0/R0, batches, KE/RE (shown
  once whole); Hide locked (`EmberforgeClasslessDB.hideLocked`); talents sorted by their first rank's name.
- **The Ashfleet Captain's fight** (wave 45; `RunOutTheGuns`, `CannonShot`, `LaunchCannonballs`, `Volley`): six
  cannons (910448) and kegs (910449) round the rim; cannonballs (93492) fired from the nearest so they land as their
  warnings fill. Lit Powder Kegs (creature 910159, display 26252; `RollKeg`): a 12 sec fuse as a danger decal, its
  blast `Blast::keg`; destroyed first, no blast (`Defused`), and within 8 yd of him it blasts and stuns him. Ashfleet
  Deckhands (910158, display 90209: retail's Freehold Shipmate, client-patch models/freehold_shipmate, its animations
  trimmed to a fighter's) board from the cannons (`Boarders`, spawned as wave enemies by `SpawnOne`'s place); stray
  shots every 7 sec (`StrayFire`). Trial by Fire is `Volley`; Final Stand speeds the kegs and boarders and fires a
  Broadside every 9 sec. Every blast lands by its shape (`LandLook`: a line's chain, a cone's dust, a ring, an arena
  half's eruptions), with camera shakes (`Shake`) and timed looks (`Queue`, `FxTick`).
- **The end-of-run cache**: the spoils' chest (gameobject 910140) is retail's challenge chest
  (`client-patch/models/firepit_cache`, converted by creature_gltf_to_m2.py with its Open, Opened and Close
  animations), display 9700 (patch_creatures.py GAMEOBJECTS: the client's GameObjectDisplayInfo.dbc and
  `gameobjectdisplayinfo_dbc`).
- **Enemy Forces and the Spectators** (The Firepit Ignites): each enemy's role set at its spawn (`RoleOf`: Boss, Healer
  by name, Ranged for a mage-class creature, else Melee; `Enemy::role`, the waves' mix) and its look (`LookOf`: boss,
  tank by an off-hand shield or 4x health, ranged by a bow, gun, crossbow or thrown weapon, caster by a mana class,
  healer, else melee; `Enemy::look`), sent each tick as the F message (the looks' counts of the living, the
  reinforcements and queue, a Fortified badge; Vengeful's ghosts, web anchors and spectators never count), shown
  by the add-on as icons (Art/Role*.tga, cut by build_firepit_art.py from icons/ui/FirepitRoles.png). Across waves at most `MostHealers` healers (1, then 2 from wave 16) and `MostRanged` ranged (2, 3 from 16, 4
  from 31) alive, a pick past it a frontliner. The Spectators (910156, unselectable): one in each of Trial of the
  Champion's 63 stand seats (`SEATS`), dressed as roster enemies (`SeatCrowd`), cheering (`Cheer`) at waves, boss
  entries and kills, Carnage's last 30 sec, and a wipe.
- **Fireforged gear, reforged** (The Firepit Ignites): Rare templates (930000 on, `RARE_OFFSET`) for waves 15 and 30,
  Epic from 45 (`EPIC_FROM`) with one bonus effect (`RollEffect`: the role's pool and the Hybrid pool, filtered by the
  build's needs: block, parry, shield, mana, Energy, healing, spells, a ranged weapon); Titanforged is an Epic whose
  suffix raises one of its stats by 35% (the old prismatic-socket, doubled-stat pieces are kept as they are). The 58
  effects live in `tools/scaling/firepit_effects.py` (the client spells 93500-93595 through patch_runes.py, the
  enchantments one per effect and tier with its numbers, through firepit_gear.py: 40100 and 43000 on for the first
  version's 37 tiers, 50000 and 54000 on for the 57 of item levels 12-180; and `src/fireforged_effects.h`);
  `src/fireforged.cpp` sets the equip auras from the piece's item level (L = clamp(item level / 90, 0.25, 2), P 25 L,
  A 37.5 L, R 27 L, crit and haste ratings Q 11 L, the crit bursts a sixth of L; Thundering Strike's damage S 225 L;
  a minor effect 35%), raises the percentage effects' hits and runs the procs (15%, 30 sec apart, a roll a cast). At
  item level 180: +50 spell power, +75 attack power, +22 crit or haste rating (2026-12-13: a sixth of the first
  version's +300 spell power, which outweighed every other piece of gear).
- **Firepit gear, second version** (the gear pass): `firepit_gear.py` writes a new block of templates from 1100000
  (`NEW_FIRST`; a piece's is `First + tier x 8 + layout`, 57 tiers, item level 12-180) and the tier sets' from
  1130000 (`SET2_FIRST`). Layout 0 (no socket) is in item_template; the worldserver copies it at start-up into
  layouts 1-7 (`titan_firepit_gear`, `LAYOUT_COLORS`): one socket red, yellow or blue; two of them; three; a head's
  first socket is a meta socket. Each copy gets a socket bonus by the piece's armor (`Piece::Bonus`, `SET_BONUS`):
  cloth spell power, leather and mail attack power, plate and the rest stamina, by item level and sockets
  (SpellItemEnchantment 58000 on, `SocketBonusOf`). An Epic spoil has two sockets 1 time in 25, else one 1 time in 6 (about 80% have none), a
  Titanforged one three 1 time in 7 (`RollSockets`). Stats: the Firepit's own mixes (`FIRE_SUFFIX`, 22400 on: the
  Leveling Scaled mixes x0.85), Tier II's (`TIER2_SUFFIX`, 22100 on: the same allocations, Tier II's higher item
  levels its only rise; Fireforged stays under Onyxia's raid gear of the same item level), Titanforged's (22200 on
  for Tier I, 22300 for Tier II: three per mix, one stat x1.35, which Emberforge_Resources paints green in the
  tooltip).
  `titan_firepit_suffixes.sql` (characters DB) moves existing Tier I pieces onto the trimmed mixes. The client's
  Item.dbc rows come from `firepit_gear.json`'s `blocks` (patch_items.py), the suffixes and socket bonuses through
  patch_scaled_gear.py.
- **Kill Your Hundred** (wave 100: `HUNDRED_*`, `HundredBoss`, `HundredFell`, `HundredStatus`): no major, a
  hundred of the roster's enemies (each at half the wave's health) and three of the ladder's bosses (the ladder's of
  waves 100, 95 and 85): the first as the wave opens, the second as a third of the Hundred fall, the third at two
  thirds. The field holds half again as many, reinforcements enter every 0.6 sec, no Pressure builds, and the next
  wave waits until all of it is down. The boss mods add-on's status line counts the Hundred and the champions.
- **Marked for Carnage and the major bosses** (`IsCarnage`, `MajorAt`, `BossAt`, `StartMajor`, `MajorTick`,
  `MajorSecond`): waves 45, 60, 75, 90, 105, then in the Depths every 10 from 120 (110 stays a ladder boss: runs
  started below open on it), bring a major boss (910150-910153 at 45-90: the Ashfleet Captain, the Ironbound
  Colossus, the Cinder Matron, the Forgewarden; 910132 at 105: Onyxia; 910138 at 120: Lord Marrowgar; 910111 at 130:
  Heigan the Unclean; 910116 at 140: Ignis the Furnace Master; 910154 at 150: the Firepit Champion; then the nine in
  turn every 10 waves, the cycle starting with Onyxia at 105: `MAJOR_CYCLE`, `TIER2_FIRST_MAJOR`, `TIER2_EVERY`) and a
  5 min limit from its entry (Onyxia's, Marrowgar's, Heigan's and Ignis's 10) (the H message's 12th field), at
  zero every Hero standing dies. Each is scripted on
  the Blast system, its dangers telegraphed by shape (`Telegraph`, `InShape`: circles, cones, lines, rings, halves and
  thirds of the arena): timed abilities, health phases queued one at a time (Trial by Fire, Shatter the Core and its
  Exposed Core, Webstorm, Overload, the Champion's weapons), and an enrage (Final Stand, Unstable Forge, Meltdown,
  the Firepit Answers' burning edge). The Matron's Cinderweb: three lines with Web Anchors (910155, 10% of the Matron's
  health) and the slow 93491. Their damage taken is `MajorTaken`'s. The bosses yell (`MAJOR_LINES`: entry, phases
  or weapons, enrage, fall; `LADDER_LINES` for the ladder's on entry).
- **Boss adds** (`ADD_SHARE`, `ShareBossHealth`): every creature a boss brings (the Captain's deckhands, Slag
  Cores, Web Anchors, Onyxia's whelps, Broodguards and Brood Commanders, the Bonelord's soldiers) has 10%
  of its boss's maximum health, so each is a threat; what is broken rather than fought (eggs, kegs, ice tombs) keeps
  its own small share.
- **The Ironbound Colossus** (wave 60, `Ironbreaker`, `ForgeHammer`, `MagmaConduits`, `ColossusAlways`,
  `RaiseCores`, `ShatterTick`, `LayForgeEdge`): the group of five's wall. Forge Heat on everyone every 2 sec (1.5%,
  0.5% more each 30 sec, 4% at most; half again once broken open); Ironbreaker, a cone of 55% exact that leaves its
  victims Brittle 25 sec (twice on the Brittle); Molten Rupture under 3 Heroes with pools; the Forge Hammer, a soak of
  160% split among those in it (unsoaked: 80% on everyone; solo 50%); Magma Conduits, lines to 2 Heroes. Core Shatter
  (70%, 35%): rooted in the middle, no damage taken, 3 Slag Cores (910131, 10% of its own health each, channelling)
  and shockwaves rolling out in 10 yd bands; all cores down in 20 sec exposes it (20% more taken, 12 sec), else
  Overpressure (50% to all, it 25% stronger). At 25% the forge breaks open: the edge burns inward 4 yd every 8 sec to
  18 yd, 10% a second beyond it. Flame Vents (`FlameVents`, `RaiseVents`, `VentsTick`, `InVent`): every 55 sec it runs
  to the middle and roots; three walls from there to the edge a third apart, rows of burning markers (910141 with
  51195) that ignite after 3 sec and stay put for 15 sec, 25% a second; its other area abilities wait while they burn
  (and while it runs to them). Its health is 2.5
  times a major's; immune while shielded (and `MajorTaken` x0); Overpressure 90%. Blasts carry `exact` (no
  BossGround), `brittle` and `soak`.
- **The Cinder Matron** (wave 75): 2.5 times a major's health (`MATRON_HEALTH`); Spit at 3 Heroes every 12 sec,
  Rending Mandibles every 11, Cinderweb every 22 (`MATRON_*`).
- **The Forgewarden** (wave 90, 910153: `RaiseRuneforges`, `RuneBlasts`, `MoltenBolts`, `Overload`): 3 times a
  major's health (`WARDEN_HEALTH`); six runeforges (910978, Acherus's model) round the rim, their mouths in
  `_major.cannons`. Forge Crush, a 120 degree cone of 35% every 16 sec; Rune Blast every 14 sec (9 in its Meltdown,
  two at once): a 6 yd beam from the forge farthest from a Hero, across the arena, 30%; Molten Bolts every 18 sec
  (12): from the nearest forges at 1-3 Heroes, 20% within 5 yd, each leaving a 6 yd pool (6% a second) for the rest
  of the fight (`Blast::forgePool`, `Pool::lasting`, 18 at most of its own: the floor shrinks); a Searing Brand every
  30 sec. Overload (70%, 35%): rooted in the middle, three times 4 sec apart two forges fire beams crossing on a Hero
  (35%). Meltdown at 25%. Its pools go out with it.
- **Boss mechanics** from wave 15 (`MECHANICS_FROM`), each a share of the Hero's own health (it is about moving, not
  gear): **Molten Eruption** (15+, every 14 sec): a ring of flame under up to 3 Heroes, erupting 3 sec later, 30% to
  anyone within 6 yd (its source the invisible Molten Eruption, 910141). **Searing Nova** (30+, every 22 sec): the
  boss roots itself over a fire rift and, 4 sec later, hits everyone within 12 yd for 50%. **Enrage** (45+): under
  30% health, the boss's damage x1.5. Each warning is on the wave tracker, the nova's in red.
- **Starting later**: a run's setup (its Heroes, start wave, homes) is taken as its instance script is made (the
  instance has a save, so the core loads it and never calls `Initialize` for a module's script).
- **Difficulty**: the creatures are at the group's lowest level, as any dungeon's (`dungeon_scaling.cpp`); on top,
  `Firepit::HealthMultiplier` and `DamageMultiplier` (read there): 35% at wave 1, 10% more each wave (compounding:
  wave 20 x2.1, wave 50 x37), health 40% more for each player past the first.
- **The fallen** stay where they fell (no release: `OnPlayerCanRepopAtGraveyard`); a battle resurrection brings them
  back. The last fall ends the run: everyone is resurrected at full, the results go to the addon and the Keeper appears
  to lead them out (back where they came from). **Spoils**: a spoils wave's boss falling (`IsLootWave`: every 15th to 105, every 10th
  in the Depths; all of them: `CheckLoot`) earns
  every Hero still in the run a piece, standing or fallen; never the wave the run started at (a run from 15 earns
  nothing for 15). At the end one great chest (910140, Arena Spoils' look at three times its size) stands by the pit;
  each Hero takes their own Fireforged pieces from it (the mailbox when the bags are full); it goes once all are taken.
  **Ember Sparks**: every Hero in the run earns 25 for each wave cleared and 200 for each boss killed
  (`SPARKS_PER_WAVE`, `SPARKS_PER_BOSS`), paid to their account from the same chest; one who leaves without collecting
  them (mid-run, or before opening the chest) gets them anyway, with a letter from the Keeper saying so.
- **Hero power** (`src/rune_power.cpp`): the Legendary Runes' own output, raised: their damage x2, healing x3, shields
  x3 (the spells of `client-patch/patch_runes.py` that deal damage, heal or absorb: `src/rune_power.h`, generated by
  `tools/runes/rune_power.py`; from a player or what is theirs); what the runes add to the Hero's own abilities is not
  raised by it. Everything else a player or their pet deals to a creature, 30% more (their abilities, swings, pets);
  nothing more against players. Run the generator again when patch_runes.py gains spells.
- **The balancing plan** (`src/rune_plan.h`, applied in `rune_power.cpp` on top of the Hero power): each rune solved
  against the controlled test by `tools/sim/plan.py` (`tools/sim/plan_1201.json`: damage runes 4,000 a second on one
  enemy and at most 12,000 on a pack, healers twice their kit, the rune's own share about half), three multipliers a
  rune, while it is bound: its **rune scale** on its own output (its spells, by id block or by the name its simulation
  gives them, and the player abilities used only with it), its **amplify** on the kit abilities it names, its **kit
  bonus** on the rest of the Hero's output of its role (damage, or healing and shields); a tank rune its scale alone.
  Two runes bound: a rune's own spell (Emberforge's, 90000 on) takes its rune's scale; a class ability (Eviscerate) the
  larger of what each bound rune gives it, one rune's scale if it counts it as its own beside the other's amplify or kit
  bonus (the first rune in the plan's order to own it won before: the Spectral Blade's amplified Eviscerate fell to the
  Nightmantle's 34% beside it). Damage on creatures only (as simulated); heals and shields on anyone. A tank rune's
  **sustain** (`Rune::Sustain`, `plan.py` `TANK_SUSTAIN`) multiplies its own heals and shields in place of its scale
  (2026-12-30; on top of it since 2026-12-28), so they cover about 10% of what a typical tank takes, the mean of a boss
  and a pack (`tools/sim/survive.py`; about 15% before): Black Covenant 0.41, Echoing Thunder 0.037, Infernal Bastion
  0.7, Iron Reckoning 1.0 (folded into its own numbers: its card reads what it heals and shields), Primal Worldwarden
  0.275, Red Communion 0.111, Soul Reliquary 0.117, Sworn Aegis 0.222, Ursoc's Champion 0.116. The scale then moves a
  tank rune's damage and threat alone: `band.py` sets it so the best build (by the tank score) deals the **tank damage
  band**, a third of the 'both' damage band (4,500 a second on one enemy, 10,000 on a pack, controlled sim; about 6,000
  and 13,500 in game), within the scale's 0.1-15: Black Covenant 2.672, Echoing Thunder 6.263, Infernal Bastion 5.588,
  Iron Reckoning 15, Primal Worldwarden 11.146, Red Communion 11.472, Soul Reliquary 15, Sworn Aegis 15, Ursoc's
  Champion 13.317 (the Sanctified Paragon's tank keeps the healer entry's 1.8, what the game gives it, its damage set by
  its own share of health). Since 2026-12-30 the damage of Echoing Thunder, Iron Reckoning, Ursoc's Champion, the
  Infernal Bastion and the Soul Reliquary is a share of the Hero's maximum health as the hit lands (`TankHealth`, in
  place of attack power, which tanks do not stack; converted at equal damage on the controlled tank sheet, 9,000 health
  and 1,028 attack power), and the Sworn Aegis's and the Paragon tank's take 1% more for every 10 Defense rating, 30% at
  most (`DefenseMore`: all the rating counts, the Defense skill itself sits at its cap); Red Communion, the Black
  Covenant and the Primal Worldwarden keep attack power. The simulation's tank modules lay the plan into their heals and
  shields as they land (a shield the plan cuts absorbs less, and what the Iron impact or Ursoc's impact releases with
  it), and a tank rune's own damage reductions are not scaled (as in game). **The tank hotfix (2026-12-30, the same day;
  `HealthCapped` in runes.cpp, `LegendaryRunes::DamagePowerOn` in rune_power.cpp, the sim's `hit(cap=...)`):** a
  health-based tank rune hit is capped as it lands, after rune power, the tank's 15% and the plan's scale (the cap
  divides them out): Iron Reckoning's impact 20% / 8% (its redesign the same day made it exact, above); Ursoc's impact
  15% and 6%, its Mark's Maul 2%; Echoing Thunder's Thunder Strike 40%, Thunder Clap's 15%; Spirit Bomb's burst 10% a
  fragment (Volatile Souls 20%); the Infernal Bastion's brand 1% an Ember a second; the Sworn Aegis's strike 100% (the
  Defense bonus on it); the Paragon tank's tick 5% (and the bonus; its burst twice). Before it, a health share, and the
  absorbed or stored amount feeding it (itself health-based: the bulwark, Ursoc's guard, Thunder, the Burden, fragments,
  Embers), was capped before the x2, x1.15 and x15 multipliers: Iron Reckoning and Ursoc's Champion read 1.24M a second
  on 5 enemies (Iron Reckoning 230K a hit, 58 hits in 17 sec, about 11 impacts where the sim has one every half minute
  or so: the sim does not reproduce that cadence, and its bulwark and guard absorb little, so band.py had raised their
  scales to 15 and 13). `tools/sim/plan_to_server.py <plan> <its After run> <Spell.dbc dir>` writes the header and the
  Runes window's account of it (`AddOns/Emberforge_Runes/Plan.lua`: hovering a rune's medallion shows its tuning). One
  ability's own tuning (a plan entry's `amplify_by` / `own_by`, by its Spell.dbc name) is written into the header too
  (`RunePlan::TUNES`; it was a hand-kept `SPELL_TUNES` table in `rune_power.cpp` before 2026-12-28). **The balance pass
  (2026-12-28, `tools/sim/band.py`)** re-solved every rune not hand-tuned into one band a kind, calibrated on the
  owner's in-game readings (the game reads about 1.35x the controlled sim: a pack of 4 Cleave Training Dummies against
  the sim's 5): single-target damage runes 15,000 a second on one enemy (at most 25,000 on a pack), runes for both
  13,500 and 30,000, pack runes 33,000 on a pack (at least 9,000 on one), healers by their ceiling (below), tanks as
  before (their damage band since 2026-12-30, above); the rune's own share 45-65% of its best build, its largest line
  kept under about 45% (55% on a pack); amplify 1.0-3.0, kit bonus 1.0-2.0 (3.0 until 2026-12-29) (an amplified
  Eviscerate is read "as dealt" by the Spectral Blade and the Veilblade). Two runes of the band bound read 75-90K a
  second on a pack in game (the owner's 70-100K). The Duelist names no kit ability (`plan.py` `NO_AMPLIFY`, the owner's
  2026-12-24 request), and the Stormreaver's scale went 1.83 -> 2.9 while the Forgebrand's Quench went 50% -> 20% a
  Brand (its Lava Lash was 70% of it): the owner's pair keeps its total. **Healers under 6,000 a second (2026-12-28, the
  owner: keeping a reckless tank alive should take real effort).** The simulation scores a healer as the game counts it
  (`run.py`: heals after `HEALER_HEALING_POWER`'s 0.42, shields whole; it counted heals uncut before). A healer binds
  two healer runes over one kit, so each rune's best build is its kit alone plus 1,150 a second in game (`band.py`
  `HEAL_OWN`): one rune 3,500-4,600 in game, any two 4,700-5,700 (est.: no healing reading from the game, the damage
  readings' 1.35). A healer rune's kit bonus is 1.0, so no kit heal the simulation leaves out climbs past it; where a
  rune's own options lift the kit's heals by themselves (the Seraphic Form, the Scarlet Benediction, the Silver Aegis),
  its named heals are tuned under 1.0 (`amplify_by`); the Sanctified Paragon by its heals' and shield's own tuning
  (`own_by` 0.26), its scale kept for its tank. The Spellblade's Shadow and Holy Mend at half (`own_by`: 15% of a
  Spellstrike they heal, the balance pass had tripled them). The Runes of Enhancement's strikes and Rune Mend
  (91170-91184, in the Wild Hunt's id block) no longer take the Wild Hunt's scale (`plan_to_server.py` `ENHANCEMENT`).
  **The Tempest of Steel and the Fel Tempest (2026-12-29)** are pinned on the owner's reading of the pair (327K a second
  on 4 dummies, Steel Cyclone 48%, Fel Storm 18%; the band's pair about 75K): scale 0.87 / 0.294, amplify 1.71 / 1.37,
  kit bonus 1.0 each, its lines stacked close (Steel Cyclone 16K, Fel Storm 15K, Whirlwind and Blade Dance 12K, the rest
  21K). Their simulations carry the reading's corrections (`GAME_CYCLONE` 1.9, `GAME_WHIRLWIND` 4.5, `GAME_STORM` 1.35):
  the controlled Warrior swings a two-hander, a Hero dual-wields with Windfury and the pair's Rage (whips on most cuts,
  Whirlwind about 2.8 times as often, both hands), and the Fel Storms were off in game when the earlier readings were
  taken. **The Veilblade and the Spectral Blade (2026-12-29)** are pinned on the owner's reading of the pair (4.21M in 8
  sec of their own time on two Creeping Sludges, Maraudon): their strikes copy a share of a hit as dealt (`HitDamage`:
  the other rune's amplify and the kit bonus already in it), then take their own scale, so Secret Technique's half of an
  Eviscerate read 4.65 times it; scale 1.5 / 0.3, amplify and kit bonus 1.0. **Kit bonus at most 2.0 (2026-12-29,
  `band.py` `KIT_BONUS`):** with two runes bound the larger one lifts both kits; the 17 runes over it were re-solved
  (their scale or amplify up, each alone within a few percent). **Rogue abilities and poisons take only a Rogue
  rune's kit bonus (2027-01-01, `rune_power.cpp` `ROGUE_RUNES`):** no other rune's simulation has them, and their own
  x4 under a Death Knight rune's 2.0 put Hemorrhage at 30% of a meter with no Rogue rune bound (twice what it dealt
  beside the Spectral Blade or the Veilblade, at 1.0). With the poisons' boost halved the same day, the Scarlet
  Craving (bleeds 20% more each, Serrated Edge 25%, Sanguine Pact 30%) and the Venomweaver (the others' burst 50%,
  Poison Bomb 35%) were raised on their own effects back into their bands: the Scarlet Craving 15,893 to 13,209 to
  15,116 on one enemy; the Venomweaver 14,049 / 30,349 to 12,823 / 24,771 to 13,369 / 29,582 (one enemy / a pack;
  its simulation's Venom Burst and Poison Bomb brought to the server's 15% and 22% first). The Festering Host's
  Ghouls 9% (was 10.8%): its pack 39,119 to 36,912, one enemy 7,040 to 6,923.
- **Fireforged gear** (`tools/scaling/firepit_gear.py`: `titan_firepit_gear.sql`, `src/firepit_gear.h`, the client
  patch's Item, ItemRandomSuffix and SpellItemEnchantment rows): each spoil made for the Hero who earned it
  (`Fireforged` in `firepit.cpp`). The slot: one of their 3 weakest (lowest item level worn; empty lowest) among those
  their role uses (no off hand behind a two-hander, a ranged slot only for hunters and casters' wands). The piece: the
  kind worn there (its armor type, weapon kind), else their role's; a caster's (Intellect or healer, not a tank)
  weapon is any of theirs for the hand (`CasterWeapon`): after a two-hander a staff or two-handed mace, after a
  one-hander a main-hand Pyre Scepter or Pyre Spellblade, a mace or a dagger, an empty main hand any of these, and the
  off hand a tome, or a mace or dagger if they can dual wield (its stats are the suffix's, so all are a caster's; the
  scepter and spellblade, appended to the pool, have only the new block and Rare templates: `OLD_PIECES`). Its item level: what is worn there (an heirloom
  counts as a dungeon piece of their level), at least a dungeon piece of their level's (level + 20), plus 9 or 12% if
  more, rounded up to a tier (12-120, every 3: 37 templates a piece, epic, soulbound, required level 10), but at most
  their level + 30, 3 more for each 15 waves past the 15th (`FIREFORGED_CAP_*`): the spoils follow the Hero's level,
  never an endless climb; the slots still under that cap are chosen first. Tier I's spoils stop at item level 120;
  Tier II's climb from 120 at wave 105 to 180 at wave 210 (`CapAt`), 6 more on the level cap per spoils wave.
  Its stats: a random suffix of their role's
  stat mixes (tank strength/stamina/defense or agility; melee strength or agility; ranged spell power or attack power;
  healer spell power or mp5; by their role and strongest stat), sized by the core from the item level. **Hit Chance**:
  melee and ranged damage dealers' spoils from item level 40 may take a Precision mix instead (Falcon, Wolf, Seer, Hawk:
  stamina, their main stat and "+N% Hit Chance", a white stat as the others: a small boost, +1% a piece, +2% on a
  head, chest or legs near item level 180; the mix is offered only where the piece shows at least +1%, `HitPercentOf`,
  and Titanforged never boosts it). The stat is our own (suffix enchantment 46000, stat 200): `src/hit_chance.cpp`
  totals what the Hero wears
  into one hidden aura (94740: melee, ranged and spell hit chance). One in 200 is
  Titanforged: its own template and suffixes, every stat doubled (the run's news says so). Modifiers from wave 30: a
  spoil earned at wave w has a first with chance (w - 30) / 60, a second (w - 75) / 60 (`MODIFIER_*`), in
  random-property slots 3 and 4: famous procs (Hand of Justice, Dragonspine Trophy, Thunderfury, the Darkmoon Cards, 43
  of ours, SpellItemEnchantment 40000 on) and the game's own weapon enchantments, by role, a weapon's chance on hit only
  on weapons; the Burning Crusade's from level 40, Wrath's from 50. The tooltip tags them (Emberforge_Resources):
  "Fireforged", "Titanforged Fireforged".
- **Records**: each character's best wave (`titan_firepit_best`, characters DB); the Keeper's leaderboard shows the
  top 10 solo and in groups.
- **The way out**: inside the Firepit (its map name, or the server's INTRO and H), the addon shows the minimap's dungeon
  finder eye (`MiniMapLFGFrame`, its own scripts kept for the dungeon finder's groups); its menu's Teleport out asks,
  then sends EXIT: a Hero still up falls (the run goes on without them), a fallen one is brought back, and they go
  home to where they came in from. The Firepit Keeper's "Take me out" does the same after a run.
- **The addon** (`Emberforge_Firepit`, prefix EFFP): a wave tracker on the right under the minimap (the tier on a chip,
  crimson in the Depths; the wave, its time on a bar; five pips to the next boss and the waves to it, a major's said
  so; enemies alive, Heroes standing; the enemy forces as each kind's icon and count; the Hero's best for the tier,
  PB, and how far off it is; and the run's news: the server's announcements come to it, A, a boss's in red with the
  raid warning's sound) and the recap: the run in big numbers (wave, time, kills, Heroes, enemy health),
  who stood out (top damage, healing, kills, last standing), and per Hero their peak wave, enemies at
  their peak and the most at once, damage, healing, damage taken, kills, boss kills, biggest hit dealt and taken, falls
  (and the wave of the last), resurrections, spoils and what felled them; sortable, with a Share button. `/firepit`
  opens the last results.
- **Onyxia, Queen of the Firepit** (wave 105; `OnyxiaTick`, the header comment in `firepit.cpp` has every number): a
  scripted 10 min fight on one clock (`_major.fightMs`; the Carnage clock its limit, `ONYXIA_CARNAGE_MS`), its events
  at fixed times (`Timeline`), each a step machine (`SeqTick`: `GateStep`, `FlightStep`, `DanceStep`, `RingStep`,
  `DoubleStep`) that holds her rotation (`OnyRotation`: Royal Bite with Scorched Armor, Tail Sweep then Wing Buffet,
  each wedge holding her still; Searing Spit at the Hero farthest from her, two from 5 Heroes) while it runs.
  Between sequences she follows her tank; a bait sequence first takes her to the middle, facing north, and holds her
  there till it ends (`Anchor`, `AnchorTick`, `Release`). Baits (`OnyBait`, `OnyLock`): a marked Hero (not her tank,
  unless alone) stands on a lit pad, and at lock its lane (`LaneBlast`: the gates' lane, north-south, the diagonals,
  the offset diagonals through the flank pockets) is laid and fires 2 sec later; a dead mark is replaced while
  2.5 sec are left (`BaitWatch`). **Eggs** (910135; `LayEggs`, `EggsTick`): 14 and 2 a Hero (34 at most) all over the
  floor, clear of the pads, untargetable; a Hero who steps within 1.75 yd hatches one (a whelp at them, two in the
  Last Breath); her bait breath over an egg (`BreathEggs`) hatches it; every 30 sec up to 6 more are laid, clear of
  the Heroes. **Brood Commanders** (910137, `SpawnCommander`: 0:20, 2:40, 5:05, 7:40, through alternate gates, into
  the fight with Flame Cleave, immune to stuns, fears, knockbacks and taunts): while any live, Brood Command
  (`BroodCommand`; 93962 shows the stacks): she takes 25% less damage a commander (`MajorTaken`, 75% at most) and
  every enemy deals 5% more (`Commanded` in the damage hook; her script's blows in `OnyHurt`). The Pit Ignites'
  flights are Searing Dives (`LanePass`, `LaneSweep`: 3, 4, then 5 lanes laid red for 2 sec, never the same twice
  running, and she races down each); the Safety Dance (`DanceStrips`, 5:05) erupts every strip of four but the blue
  one, which marches across and back. Her adds (`OnySpawn`, `OnyScale`: a share of her health, her damage,
  `Enemy::scripted` keeping the tick's Engage off them): Onyxian Whelps (910133) attack the Heroes; Onyxian
  Broodguards (910134: `GuardTick`, Flame Cleave in the fight). Floor fire (`Major::Fire`, `FiresTick`: the rim from
  phase 3, the Ring of Cinders with its gaps) burns 12% a second. Her blows are whole (`Blast::full`, `OnyHurt`: no
  role's cut) and leave Charred Flesh (`Blast::charred`, `Char`). The tracker: boss-mod bars and warnings, and status
  lines (`OnyStatus`: EFBM `S`/`Z`). At 9:40 she casts The Firepit Falls; at 10:00 the clock kills every Hero
  standing.
- **Lord Marrowgar, The Bone Tempest** (wave 120, always in the Depths; `MarrowTick`, the constants block after
  `LANE_NAMES` in `firepit.cpp` has every number): a scripted 10 min fight on one clock (`_major.fightMs`; the Carnage
  clock its limit, `MARROW_CLOCK_MS`), health 3.5x a major's (15M alone); his combat reach set to 10 yd (`MgSetup`:
  his model's own, 16 yd at his scale, let him strike from afar without moving). Phases at fixed times (`MgTimeline`):
  Bones of the Fallen (0:00), Bone Storm (2:00), The Graveyard Rises (5:15), The Last Bone Storm (7:30), Nothing
  Remains (9:40: his last cast, 93976; at 10:00 the clock kills every Hero standing). With 4 Heroes or more, **Creeping
  Death** (93972, `Creep`) takes 5% of each Hero's maximum health every 3 sec from 0:03. His rotation (`MgRotation`,
  held while a sequence runs and while a lone Hero is held, `MgHold`): **Bone Slice** (`BoneSlice`, `SliceTick`: a 1.75
  sec wedge, 90% of a Hero's health alone, 130% split evenly by everyone in it), **Bone Spike Graveyard**
  (`Graveyard`, `RaiseSpike`: Bone Spikes, 910139, impale a Hero, 1 alone or 2 in a group; their health 10% of his,
  15% and larger for a spike that caught no one; the spike stays as an obstacle until broken,
  `BreakSpike`). **Impaled** (93973, `Impale`, `ImpalesTick`: 35%) roots the Hero (4 sec alone, nothing else
  striking them meanwhile; 6 in a group, stunned too, where the others can break the spike's Cracked Base); a
  **Break Free** button (EFBM `A`, at once alone,
  after 2 sec in a group; clicked: EFFP `FREE`, `MgFreeRequests`) shatters it. **Risen Bones** (`RisenTick`): every
  30 sec each spike on the floor raises a Risen Skeleton (910105, passive, 0.5% of his health, 0.25% alone; 8 at
  most) that walks to him; one that reaches him heals him 2% and makes his blows 5% harder for the fight.
  **Coldflame** (`Coldflame`, `Ignite`: 40%, burning 10% a second; the first aimed through a spike, a line that
  stops at the first spike it meets and branches ±90° from it, the branches ending there; its look 93977, harmless,
  the server burns: `ColdsBurn`); from The Graveyard Rises on, a **Coldflame Cross** of four seams a quarter turn
  apart. **Calcification** (`Calcify`): him above 75%, 50% and 25% as phases 2, 3 and 4 begin, a stack of Calcified
  Bone each (his blows 20% harder, 10% less damage taken: `MgDealt`, `Marrowed`, `MajorTaken`; on the tracker).
  **Bone Storm** (93974's look on him; `StormStep`: six sequences of six charges, 1.2 sec previews, 5 yd either
  side of his line, 60%): he charges between the cardinal pads (`MgCharge`, `ChargeTick`,
  `Sweep`: swept hits, the orbiting spikes shattered in his path), a Hero **Marked for the Storm** (93975, `MgBait`)
  choosing between two pads (the charge 80%); spikes orbit him (`RiseSpikes`, `OrbitTick`: 2 alone, 4 in a group,
  45%), and at the wall he
  is stunned and takes more damage for 6 sec (`Recover`). The Graveyard Rises (`RisesStep`): spikes erupt in waves
  (`EruptionsTick`). The Last Bone Storm (`LastStep`): two routes previewed (`MgPreview`), the outer ring burning
  with a marked crossing (`LightRing`, `InCrossing`). The tracker: boss-mod bars and warnings, and four status lines
  (`MgStatus`).
  Readability: the bait's pads are **gold** (`DECAL_STUN` runic, a harmless blast whose timer fills to the
  lock, a gold halo about each; a raid warning names the bait), apart from Coldflame's light blue. Coldflame's
  decals are plain (no swirl, no runic previews) and its fire models sparse (`COLD_FLAME_STEP` 10 yd,
  `COLD_TRAIL_STEP` 15 yd for a charge's trail, the burning ring's one every 24 yd).
  Defeating him: **The Bone Tempest** (5162).
- **Heigan the Unclean, The Plague Dancer** (wave 130, always in the Depths; `HeiganTick`, the constants block after
  `MG_PHASES` in `firepit.cpp` has every number; his creatures, 910111-910115, and decals in
  `titan_firepit_heigan.sql`): a 10 min fight on his own clock (`HEIGAN_CLOCK_MS`), health 3.5x a major's (12M
  alone). Every sign of his is **toxic green** (`DECAL_TOXIC`: objects of their own, 911600-911743, after the six
  colours'; `OutlineEntry`, `StyleEntry`, `TimerEntry`; a large 60 degree wedge, `DECAL_CONE60_LARGE`, for his
  sections; client-patch `patch_runes` `FIREPIT_TOXIC`, `build_firepit_decals.py`'s `TOXIC`). The floor: six sections
  of 60 degrees about his 12 yd platform, numbered clockwise from 1 at the entrance (`HgAngle`, `HgSection`; the
  entrance the arena centre's facing). On the floor (`HgFloor`): **Plague Brand** (93997, `HgBrand`: a Hero marked, a
  5 yd puddle where they stand 4 sec later, 8% a second, lasting until its section erupts), **Rupture** (`HgRupture`:
  a locked line from his feet to the wall, 45%; a Rot Clutch on it hatches), **Rot Clutches** (910115, `HgClutches`:
  2 near the rim, 3 in a group, made up each floor phase; one still standing hatches Rot Grubs the first time its
  section is the safe one). His adds (`HgAddsTick`; alone, one Sludgeguard or Attendant at a time): the
  **Sludgeguard** (910112, `HgSludge`, `HgPlant`: fixed on a Hero, slow; a 90 degree slam, 60%; planted in a dance it
  stays until the next eruption, which kills it), the **Plague Attendant** (910113, `HgAttendant`, `HgSpoil`: Spoil
  the Floor, 93998, a 5 sec cast; done, `spell_titan_firepit_spoil` lays a puddle under its target, Plague Brand on
  them meanwhile; cut short, nothing), **Rot Grubs** (910114, `HgGrubs`: from the two side grates, at the nearest
  Hero). **The dances** (`HgDanceStart`, `HgBeatShow`, `HgErupt`, `HgDanceEnd`) every 45 sec of floor: The Sweep
  (1 2 3 4 5 6 5 4 3 2 1) and Around the Ring (1 2 3 4 5 6 1) in turn; he teleports to his platform (rooted, still
  attackable; its plague 15% a second), and each 4 sec beat the next safe section is lit (a blue ring, the five
  others' green wedges filling as their timer) before every other section and the platform erupt (70%), killing the
  adds caught and burning the puddles away. At 40% **The Last Dance** (1 2 3 4 4 5 6 1 6, 3 sec beats), rotated to
  start where most Heroes stand: both grates open, a Sludgeguard behind (spared until it slams, the step before the
  hold), "Again!" on the hold (a Plague Attendant with three or more Heroes, alone after the hold), "Across six. Back
  to one." on the wrap; then a 40 sec burn window. The tracker: bars for the clock, the next dance and the dance, and
  four status lines (`HgStatus`). Defeating him: **The Unclean** (5164); with no one caught by an eruption: **Across
  Six, Back to One** (5165).
- **Ignis the Furnace Master** (wave 140, always in the Depths; `IgnisTick`, the constants block after `HgAddKind` in
  `firepit.cpp` has every number; his creatures, 910116 and 910117, in `titan_firepit_ignis.sql`, no ScriptName): a 10
  min fight on his own clock (`IGNIS_CLOCK_MS`), health 3.5x a major's (12M alone). Ulduar's own auras show his state
  (Strength of the Creator 64473, Heat 65667, Brittle 62382, Slag Imbued 63536) and its spell names his blows in the
  combat log (`SPELL_LOG_IG_*`). Set up on his first tick (`IgSetup`): two **Coolant Pools** (6 yd, blue, either side of
  the entrance) and eight dormant **Iron Constructs** (910117, `IgDormant`: stunned, unselectable) about the rim.
  **Activate Construct** (`IgWake`: every 40 sec, 50 alone, from 20 sec; four awake at most, two alone) wakes one at a
  Hero; each awake gives him a stack of **Strength of the Creator** (`IgStrength`: 20% more damage, his swings by the
  aura, his scripted blows by `MgDealt`). **Heat** (`IgHeat`): a construct heats a stack a second in his Scorched Ground
  and 3 for each Scorch or Flame Jet that catches it; at 10 it is **Molten** for 20 sec (Ashen Empowerment's look; 3% a
  second to Heroes within 6 yd). Led Molten into a pool it turns **Brittle** (`IgBrittle`: 15 sec, stunned, its health
  cut to 4%); killed then it **Shatters** (`IgShatter`: 20% to Heroes within 8 yd, his stack gone). Left Molten it
  cools; left Brittle it wakes again, healed back. **Scorch** (`IgScorch`, `IgScorchLands`: every 25 sec, 18 from 30%; a
  12 yd 90 degree cone, 2.5 sec, 35%) leaves **Scorched Ground** (`IgLayGround`: 7 yd, 45 sec, 5% a second; four at
  most). **Flame Jets** (`IgJets`: every 30 sec, a 5 yd circle under every Hero, 3 sec, 40%). **Slag Pot** (`IgPot`:
  every 30 sec a Hero not the tank, alone the Hero, taken to his side and stunned 6 sec, no hold alone; 6% a second; out
  alive, Slag Imbued, 100% haste for 10 sec). At 30% **The Furnace Roars**: two constructs wake at a time, Scorch every
  18 sec. The tracker: bars for the clock and each ability, four status lines (`IgStatus`). Defeating him: **The Furnace
  Master** (5166); two constructs Shattered within 5 sec of each other: **Shattered** (5167); within 4 min of the pull:
  **Stokin' the Furnace** (5168).
- **Achievements** (`firepit_achievements.h/.cpp`; their names, texts, points and icons in
  `client-patch/patch_achievements.py`, which writes the client's `Achievement.dbc` and `Achievement_Category.dbc`
  and `titan_achievements.sql`'s `achievement_dbc` rows): 55 in a category of their own, **The Firepit** (Waves,
  Bosses, Feats of the Pit; ids 5100-5154), and seven realm firsts in Feats of Strength (5200-5206: Level 60,
  Firepit waves 50, 100 and 150, wave 50 alone, Onyxia (a kill: the whole group), all nine major bosses). None has
  criteria: the run grants them as they happen (`AchieveWave`, `AchieveFallen`, `AchieveMajor`, `AchieveRun`; the
  realm first to the level cap as a Hero levels), a realm first only while the realm has none (the core's
  `IsRealmCompleted`, its kill window for the group). Waves count from wherever the run started (a checkpoint too).
  Lifetime counts (runs, killing blows, bosses, the ladder's bosses) in `titan_firepit_tally`. As the core does,
  accounts of Moderator rank and up never earn realm firsts, and no one earns achievements in GM mode.
  **Blazing Vanquisher** (5152): a Hero's own 100,000 killing blows and 1,000,000,000 damage in one run;
  **Flamewreath** (5153): a run of 5 Heroes or more begun at wave 1 clearing wave 130 with no Hero ever fallen (the Depths' half counted: the records come
  down). **Titles** (CharTitles 178-186, bits 143-151: the client's `CharTitles.dbc` and `chartitles_dbc` rows, both
  from `patch_achievements.py`'s `TITLES`): Firepit Challenger (wave 25), the Unburnt (50), of the Firepit (75),
  Pitlord (100), of the Depths (150), Lord of the Arena (all nine majors), Onyxia's Bane (Onyxia), the Queen-Slayer
  (Onyxia alone), Blazing Vanquisher. The cosmetics above too; each shows as the achievement's reward line. Given as
  the achievement is earned (`OnPlayerAchievementComplete`) and at login to whoever earned it before.
- **GM**: `.firepit [wave]` or `.firepit start [wave]` (the GM's group wherever they are, into a fresh run from that
  wave), `.firepit next` (the next wave
  now), `.firepit stop` (the run ends), `.firepit rewards` (every Firepit title and cosmetic, and the Blazing
  Champion's Wings, to the GM or the player they target, without the achievements: to test them),
  `.firepit resetrewards` (takes back every one of those whose achievement they have not earned; the wings: wave
  105's Dragonfire). GMs in GM mode do not count as standing: test with `.gm off`.
- **Anyone**: `.gear <melee|ranged|caster|healer|tank> [1h|2h|mh] [staff|mace|weapon]` (`titan_gear_command`; the words
  after the role in any order; it replaced `.firepit gear` and `.firepit tierset`) gives the player a whole
  Fireforged set for the role at item level 120 (Tier I stats, no effects, sockets rolled as a drop's): its armor
  (melee and tank plate, ranged mail, caster and healer cloth), cloak, neck, two rings, two trinkets and weapons.
  For melee, tank and ranged a weapon word picks the weapons: `dagger`, `sword`, `mace`, `axe` or `fist` (one-handers,
  `1h` unless `mh` is given), or `greatsword`, `maul`, `greataxe`, `polearm` or `staff` (two-handers, `2h`).
  Weapons by style: `1h` two one-handers, `2h` two two-handers (Titan's Grip), `mh` a main hand and an off hand
  (shield, or a tome for casters and healers); the default is the role's usual (melee, ranged, caster 2h; tank,
  healer mh). Melee and tank get swords/greatswords, ranged swords/halberds plus a longbow, casters and healers
  maces plus a wand, their 2h two staves or two two-handed maces (`staff`/`mace` picks, else either). No
  Titanforged, effects or tier sets. The mix names (tiger, monkey, champion, bear, hunt, sorcerer, eagle, owl,
  elder) still work as their role with their own stats; monkey is leather and daggers.

### Firepit Tier II tier sets

Five 8-piece sets (head, shoulders, chest, wrists, hands, waist, legs, feet), each with 2/4/6-piece bonuses, on
existing looks. Made by `tools/scaling/firepit_gear.py` (`TIER_SETS`): item templates from `TIER_SET_FIRST`
(1040000; a piece is `TIER_SET_FIRST + (set x 8 + slot) x TIERS + tier`, Epic, armor as the matching Fireforged
piece's, a prismatic socket as a Titanforged one's; item level 130 at least, else 10 above the spoil it replaces:
`SET_ITEM_LEVEL_MIN`, `SET_OVER`),
`itemset_dbc` rows and the client's `ItemSet.dbc` (950-954, `patch_items.py`). The bonuses are hidden
passive spells 94715-94734 (`client-patch/patch_tier_sets.py`); their procs in `titan_tier_sets.sql`, the Guard and
Medic 6-piece in `src/tier_sets.cpp`.

| Set | Role, armor | 2 piece | 4 piece | 6 piece |
| --- | --- | --- | --- | --- |
| Bloodied Contender | Melee, plate | +4% physical damage | +3% critical strike | Melee crits: Blood Frenzy, +15% melee haste for 8 sec |
| Unbreaking Guard | Tank, plate | +6% Stamina | -4% damage taken | Dodge, parry or block: a ward of 4% max health for 8 sec (6 sec cooldown) |
| Brilliant Scholar | Caster, cloth | +4% spell damage | Spell global cooldowns 50% shorter (0.5 sec at best) | Spell crits: Brilliance, +10% spell damage for 8 sec |
| Unyielding Medic | Healer, cloth | +4% healing | +4% spell crit | Critical heals: 20% of the heal again over 6 sec on the target |
| Trained Sniper | Ranged, mail | +6% ranged attack power | +3% critical strike | Ranged crits: Steady Aim, +15% ranged haste for 8 sec |

**Drops**: an Epic Firepit spoil (wave 45 on) for one of the eight armor slots is, 1 time in 5
(`TIER_SET_ONE_IN`), the Hero's set piece for that slot instead: Tank Guard, Healer Medic, Melee Contender, Ranged
Scholar (Intellect) or Sniper, with an Epic spoil's effects. Never Titanforged: its socket and higher item level
already put it above a Titanforged piece of the item level it replaces, its set bonuses on top. **Firepit Tier II affix**: every spoil past wave 105 (the Depths)
rolls its mix's Tier II suffix (`TIER2_SUFFIX`, 22100-22112: the same names and allocations, a tag only). The Depths
end at wave
210 (`FINAL_WAVE`): clearing it ends the run as cleared. Emberforge_Resources tags
a tier set piece or a Tier II suffix "Firepit Tier II" on the tooltip.

### The test raid: Lord Marrowgar, supercharged (`.fpraid`)

`firepit_raid.cpp`. A GM's test of a raid boss at level 60:

- **`.fpraid [health] [damage]`** (GM) asks first: the GM's group gets the Firepit's ready check (`Firepit::Propose`,
  the queue's own proposal: 40 sec, QP with a sixth field naming it, so Emberforge_Firepit shows a Ready / Not
  Ready popup of its own; a decline or the time running out cancels it, and the GM is told who was not asked).
  Once all have readied, it takes the group as it is then (the GM alone: at once), the whole party or raid (up to
  40), into a fresh Icecrown Citadel 10 normal of its own, set down in rows of five inside Lord Marrowgar's room.
  Everyone comes as they are: the fallen
  are brought back, everyone is taken out of combat, off any flight and out of any other instance (they return to
  where the GM stood, or their hearth if the GM was in one too); only those offline, in a battleground or already
  teleporting are left, and the GM is told who. ICC's own entry rules (level 80, a raid group, 10 players) are
  skipped: the core's `InstanceOverride::Destination` sends them to it, its `MaxPlayers` lets 40 in (both through the
  Firepit's), and the teleport is GM mode's. Every `.fpraid` is a new instance; the raid difficulty is set to 10
  normal. Each Hero's other ICC locks (any difficulty) and pending lock are dropped first, as the core would turn
  them away at the door (`InstanceMap::AddPlayerToMap`, to their hearth). ICC stays closed (`titan_locked_raids.sql`);
  `Player::TeleportTo` skips the map's disable for a player the core's `InstanceOverride::Destination` has an instance
  for, as only GMs (`RBAC_PERM_SKIP_CHECK_DISABLE_MAP`) got past it before.
- **Only Marrowgar.** The hallway's trash is taken away; his room's ice walls stay shut after he dies. An instance
  loads all its grids before `OnCreateMap`, so the raid's state is made there and the creatures already loaded are
  looked over then (Marrowgar found, the trash marked); any loaded later as they join the map.
- **His swing** is set outright before armor: 5,000 at the default `damage` (scaled by `damage` / 1.5 and his fury,
  ±5%), in place of dungeon scaling's (`FirepitRaid::MeleeSwing`, from `ModifyMeleeDamage`).
- **Scaled as a dungeon** (Dungeon scaling above: the group's lowest level, its damage passes), but his health is
  set outright: **150 million** for a full 10, times `health` (1 unless given), by the group's size ((2 + Heroes) /
  12: 5 get 58%, 87.5 million; one 25%, 37.5 million; 25 get 225%, 337.5 million). All of the raid's damage times `damage` (1.5 unless given);
  both from 0.01 to 20. His spells are never
  capped (Bone Storm, Coldflame, the Bone Spikes'), and only Saber Lash (a weapon's) is cut by his damage modifier.
  GMs in GM mode don't count for the level: test with `.gm off`.
- **Supercharged**, over the core's fight (untouched):
  - **Bone Spike Barrage**: another Bone Spike Graveyard every 12 sec, during Bone Storm too.
  - **Coldflame Nova**: every 25 sec (not in Bone Storm), 2 sec after the warning, eight lines of Coldflame from him.
  - **Storm Surge**: in Bone Storm, every 5 sec four more lines from where he is, turned from his own cross.
  - **Bone Shrapnel**: every 16 sec, red 6 yard circles under three Heroes (never his target) for 3 sec: 45% of the
    health of everyone in one.
  - **Splintering Spikes**: a Bone Spike broken leaves an 8 yard circle, 3 sec: 35%.
  - **Splintered Fury**: at 75%, 50% and 25% health his damage 15% more each time, and a **Bone Quake**: a green 16
    yard circle where he stands for 4 sec; anyone outside it takes 75%, then a Coldflame Nova from him.
  - **Death Throes**: under 20% health, Bone Shrapnel every 8 sec on five.
- **Lockdowns** (none starts within 8 sec of another; one due then waits 5 sec, its bar sent again):
  - **Bone Prison**: every 40 sec (first at 20), two Heroes (never his target) stunned in an Ice Tomb (Sindragosa's
    tomb and ice, its AI left idle) of 0.4% of his health. Break it within 10 sec or it shatters: 40% to everyone,
    80% to the one inside.
  - **Marrow Shackles**: every 35 sec (first at 28), a red 12 yard circle about him; 1.5 sec later everyone is rooted
    for 3 sec, and 1.5 sec after that it blasts: 70% to everyone in it but his target.
  - **Grip of the Ossuary**: every 60 sec (first at 55; 40 in Bonelord Ascendant; never in Bone Storm) everyone is
    pulled onto him, and 1.5 sec later he spins an 8 sec Bone Storm (the core's spell) where he stands: run.
- **The rest**:
  - **Bone Chains**: every 60 sec (first at 10), the Heroes chained in pairs (each told whom to) for 15 sec: 8% a
    second to both while over 12 yards apart.
  - **Ossuary Collapse**: every 30 sec (first at 15), 35% to everyone and a stack of **Brittle Bones** (10% more
    damage taken a stack, 8 at most, never gone: the fight's soft enrage; the core's spells count it too).
  - **Closing Grave**: every 75 sec (first at 65), a green circle about the room's middle, shrinking from 55 to 25
    yards over 15 sec and held 15 more: 10% a second outside it.
  - **Femur Sweep**: every 50 sec (first at 38), for 10 sec, two lines of Coldflame from him every 1.25 sec, turning.
  - **Soul Splinter**: every 45 sec (first at 33), a purple 5 yard soak circle under two Heroes for 4 sec: three or
    more in one share it (25% each); fewer and it bursts (25% to those in it, 40% to everyone else).
  - **Bonelord Ascendant** (50%): two Ancient Skeletal Soldiers (3% of his health each) join, the grave is never
    wider than 45 yards again (10% a second outside it for the rest of the fight), and Grip comes every 40 sec.
  - The shares grow with `damage` over 1.5 and with his fury, 95% at most (Brittle Bones on top). They use the
    Firepit's floor decals. The new debuffs and the combat log's names are client spells 93474-93479 and
    93446-93448 (`patch_runes.py`; their `spell_dbc` rows in `titan_demon_hunter_spells.sql`).
- **Indicators** (the Firepit's floor decals and their timers, as `firepit.cpp`'s `Telegraph` lays them: the same
  objects): every warning's timer fills to its edge as it lands, over the longest of the Firepit's wind-ups (1 to 12
  sec) that fits. Red hazard circles for Bone Shrapnel and Marrow Shackles, red cracked ones for a splintering Bone
  Spike, green runic for Bone Quake, purple runic for Soul Splinter. Coldflame (the Nova, Storm Surge, every Femur
  Sweep step, the Nova after a Bone Quake) is warned as long red swirling lines from where it starts, cut to the room
  (`DecalLine`, `InRoom`), and runs from exactly there (`ColdflameLines` from a point). A frost circle under each
  Bone Prison, its 10 sec timer the shatter's; a red swirling circle where Grip's storm will spin; an arcane mark
  under each chained Hero, laid again each second, red while too far from their partner; Closing Grave's green
  runic circle as it is now, and the plain one it closes to. Decals lie on his room's floor (42.08, as the core's
  Coldflame takes it) unless the map's height is within 1.5 yards of it; one the server can't create or add is logged
  (`module`, "Firepit Raid: decal ...").
- **Boss mods** (the `Emberforge_BossMods` add-on, prefix `EFBM`; shipped like every add-on, its own `--add` in the
  launcher's `prepare-client.js`, fields split by `~`): a timer bar for every
  mechanic above, Bone Storm (from the one seen) and Berserk (10 min), soonest at the top, red under 5 sec; a raid
  warning style message and sound as each comes (Bone Shrapnel and Bone Chains only to those they're on). The server
  sends `B~id~ms~label~icon` (a bar), `X~id`, `W~text~rrggbb`, `S~id~text`/`Z~id` (status lines),
  `A~ms~label~icon` (a big action button for that long, Marrowgar's Break Free: clicked or `/efbm free`, it whispers
  EFFP `FREE` back), `H` (the button gone) and `E` (all cleared, as the fight begins and ends).
  `/efbm move` unlocks the bars to drag (again to lock), `/efbm reset`, `/efbm test`, `/efbm free`.
- **The end**: 60 sec after he dies or the group wipes (no pull for 20 min: at once), everyone is sent back where
  they stood when it began, brought back if fallen; a Hero who releases their spirit goes at once. Their bind to the
  instance is dropped. Nothing drops and there is no experience.

## Onyxia's Lair, the first raid

`onyxia_raid.cpp`, `titan_onyxia_raid.sql`. Emberforge's first raid: a flex raid of 10 to 40 Heroes at level 60.

- **The way in, for now: `.fpraid onyxia [normal|heroic]`** (GM; `firepit_raid.cpp`'s command table, the work in
  `OnyxiaRaid::Command`). It works as `.fpraid` does: the GM alone goes straight in, a group gets the Firepit's
  ready check (`Firepit::Propose`), then the whole party or raid (up to 40) goes into a fresh lair of its own, set
  down in rows of five inside the entrance (GM mode's teleport: the map's own rules not asked). Left behind, and the
  GM told who: those offline, in a battleground or teleporting, under level 60, or already locked to that
  difficulty this week (a GM account's lock is dropped instead, to test again). A lair they were only passing
  through (not locked) is dropped first. A teleport the core refuses is told to that player and named to the GM
  (the worldserver log, `module`, has each lair opened and each refusal). The lair stays closed
  to everyone else (`titan_locked_raids.sql`): `OnyxiaRaid::Destination` (chained after the Firepit's in the core's
  `InstanceOverride::Destination`) lets those it sent past the closed door, by the entrance too (a corpse run;
  the core's raid group rule still holds there), for as long as the instance's save lasts (the weekly reset ends
  it). The Dungeon Journal lists the lair anyway (`journal.cpp`).
- **Difficulty:** Normal is the map's "10 Player" raid difficulty, Heroic its "25 Player" one (the command sets the
  group's). Both let in up to 40 (`OnyxiaRaid::MaxPlayers`, chained after the Firepit's in the core's
  `InstanceOverride::MaxPlayers`), and each has its own weekly lockout: a lock is saved once she dies.
- **Scaling:** the lair is scaled as a dungeon is (`dungeon_scaling.cpp`: Warders, whelps and guards at level 60).
  Onyxia's health is set outright (`OnyxiaRaid::FixedHealth`): 95M on Normal, 150M on Heroic for a raid of 10,
  times `(2 + N) / 12` for N Heroes (10 to 40) counted at the pull and locked for the attempt (40 Heroes: 3.5 times
  as much, 332.5M and 525M). Whelps get 0.25% of her health, Lair Guards 1.5% (a whelp 237,500 and a guard 1.43M on
  Normal for 10). Her swing and her brood's are set outright (`OnyxiaRaid::MeleeSwing`, 10% spread): hers 5,500
  Normal and 7,400 Heroic, a whelp's 1,300 and a guard's 3,000 (Heroic's 25% more). Every other blow deals a set
  amount too (`Hurt`, fire ones resisted as a spell; Heroic 20% more), sized for a damage dealer's 10-15K health at
  item level 150 so that gear counts (2026-12-14; they were shares of the struck Hero's health, which a Hero of any
  gear survived alike): Cleave 6,000 to her tank and 9,000 to anyone else, Flame Breath 9,000 and 20,000, Tail
  Sweep and Wing Gust 7,000, Wing Buffet 3,500, Fireball 5,500 and 4,000 splash, Blast Nova 8,000, a fissure
  11,000, an erupting lane 14,000, a scorched lane 1,000 a second, Deep Breath 40,000. Deadly ones stay deadly:
  Deep Breath and a Flame Breath outside her tank kill anyone. Berserk at 10 minutes: everything she and hers deal
  is 5 times as much (`OnyxiaRaid::DamageMultiplier`).
- **Loot:** her own, rolled for by the group: the stock tables (Normal's on 10184, Heroic's on 36538), and the stock
  gold; her Warders' too (`titan_onyxia_raid.sql`). Her gear (squished to about item level 70 with every other Wrath
  item, `zz_titan_squish.sql`) is raised in place at start-up (`titan_onyxia_raid_loot`): Normal's to item level 150,
  Heroic's to 162, Epic, level 60, its stats by the Epic stat budget's ratio, armor and damage by the item level's. Normal is tuned for heroic dungeon gear (item level 120), Heroic for about 150.
- **The clutches:** the stock eggs are gathered into six clutches in a horseshoe on the lair's south side. Each has
  a bait pad 22 yards in from its mouth and a Deep Breath lane: from a hover point across the room, through the
  pad, into the clutch, passing about 10 yards beside the middle so the landing spot stays clear. A lit clutch's pad
  wears a marker that says "send the breath here" (911744, `GO_BAIT_BEACON`; client-patch `OnyxiaBaitBeacon`): a
  violet and cyan vortex turning on the floor, a breathing cyan rim, a pink beam of light standing on it. A clutch is
  cold, warmed, cracking (Heroic's 15%) or burned (its eggs gone until the encounter resets). A warmed clutch
  hatches a whelp pack when she takes off and when she lands, then goes cold.

**100-70%, ground.** Cleave (7 sec) and Flame Breath (every 14 sec, a 30-yard cone) before her, for her tank;
Tail Sweep behind (every 17 sec, knocked back 25 yards, Heroic 32: into the alcoves). Normal: Wing Buffet before
her. Heroic: Wing Gust instead, on a marked flank, 3 sec to leave it. A Lair Guard at the pull; Heroic sends one
every 40 sec that walks to a clutch and casts **Stoke the Clutch** (5 sec): interrupt it, or taunt or pull it away
(it fights for 15 sec, then goes back), or the clutch warms. A Hero standing in a clutch for 3 sec (a Tail Sweep)
warms it too.

**70-40%, air.** She rises. Fireballs at random Heroes every 4 sec (Heroic 3.3; an 8-yard splash: spread), whelp packs
every 30 sec (Heroic 25), Lair Guards with Blast Nova (12 yards, out of the circle). **Deep Breath** every 35 sec: one
clutch lit (Heroic: two), one Hero marked. The marked Hero stands on a lit clutch's pad (7 sec, Heroic 8); 3 sec before
she breathes the lane locks and is drawn on the floor, and the breath runs down it and burns the clutch (if no lit pad
is held, a lit clutch, the warm one first, hatches instead). Normal's lane cools; Heroic's stays **scorched** (1,000
damage a second while standing in it), every pass is timed to meet a guard or a whelp pack, and she dips into
melee reach for 6 sec after each breath. She lands below 40%; on Heroic only after two breaths.

**40-0%, ground.** She lands in the middle. **Bellowing Roar** every 25 sec fears the raid for 3 sec. Normal:
fissures are laid as she roars and erupt 3 sec after the fear ends. Heroic: the scorched lanes light up and erupt
one after the other (2.5 sec apart) in the order they were burned.

**15%, the Last Clutch (Heroic).** Lair Guards pour in from the west tunnel, every surviving clutch cracks, and
she rises for one last breath. The marked Hero picks: an occupied clutch's pad (burn it: its lane erupts once) or
a scorched lane's (keep the floor open). She lands, the surviving clutches hatch, she roars, the lanes erupt, and
the guards' Blast Novas follow 5 sec after the fear.

Emberforge_BossMods shows the timers (breath, roar, guards, packs) and warns the marked Hero. The casts and blows
Heroes see are client spells 92000-92010 (`patch_runes.py`, "Onyxia's Lair"): Stoke the Clutch, Deep Breath,
Flame Breath, Tail Sweep, Wing Gust, Fireball, Blast Nova, Eruption, Scorched, Cleave and Wing Buffet; the
Dungeon Journal lists them (`tools/journal/abilities.py` reads `onyxia_raid.cpp`), the lair with the Classic raids at
level 60, 10-40 players, Normal and Heroic (`journal.cpp` overrides the finder entries' Wrath, 80-83, 10/25). The tuning
is untested in game: the health and damage numbers are first estimates from the sim's roughly 6,000 damage per Hero.

## Flying in Dalaran

`dalaran_flight.cpp`, `titan_dalaran_flight.sql`, `client-patch/patch_areas.py`. Wrath made Dalaran a no-fly zone:
`AREA_FLAG_NO_FLY_ZONE` (0x20000000) on the city (4395) and most of its subzones in AreaTable.dbc, which both the
client (no flying mount summoned there, none flown) and the server (`SpellInfo::CheckLocation`'s strict check,
Restricted Flight Area 58600's `spell_area` rows dismounting a flyer) go by. The server clears the flag on Dalaran and
every area in it at startup (`OnBeforeWorldInitialized`), the client's AreaTable.dbc the same (patch-enUS-4), and
the 58600 rows go (kept in `titan_spell_area_dalaran_original`). Northrend still asks for Cold Weather Flying.

## Any mount anywhere

`mount_anywhere.cpp`, `client-patch/patch_spells.py` (`clear_mount_flying_areas`), and two core lines. A flying
mount can be summoned anywhere a ground mount can: in Azeroth (and in a no-fly area, or in Northrend without Cold
Weather Flying) it is a ground mount at its ground speed (every flying mount also carries
`SPELL_AURA_MOD_INCREASE_MOUNTED_SPEED`), and it flies only in Outland and Northrend where flying is allowed.
- `SPELL_ATTR4_ONLY_FLYING_AREAS` goes from every spell with `SPELL_AURA_MOUNTED`: the server's at startup
  (`OnLoadSpellCustomAttr`), the client's Spell.dbc in patch-enUS-4 (108 mounts), as the client refused it by that.
- Core: `Spell::CheckCast` no longer refuses a mount in a no-fly area, and
  `AuraEffect::HandleAuraModIncreaseFlightSpeed` sets the mount flying only if `Player::canFlyInZone`.
- `OnPlayerCanFlyInZone` (for mount spells): Outland or Northrend, a flyable area without the no-fly flag, no
  battlefield forbidding it; the core then asks Cold Weather Flying in Northrend. `OnPlayerUpdateArea` turns a
  flyer's flight off or back on as it crosses into or out of a no-fly area.


A playable Alliance race in the Goblin's place: race 9, a ChrRaces row the client and the core already know but
never let anyone play. AzerothCore's `RaceMgr` builds the playable, Alliance and Horde masks from ChrRaces, so making
the row playable is most of it.

- Client (`client-patch/patch_void_elf.py`, after `patch_characters.py` in `build_patch.py`): ChrRaces row 9 is the
  Void Elf (playable, Alliance, Common, the Human's faction template, file name `VoidElf`). In Faction,
  SkillRaceClassInfo and SkillLineAbility, wherever the Human's bit is in a race mask, the Void Elf's (256) is too:
  starting reputations (Stormwind at Honored, as a Human), weapon and armor skills, Common, the Alliance's mage
  portals; never the Human's racials (skill line 754). Thalassian is added as the Blood Elf's. The look (CharSections,
  CharHairGeosets, CharacterFacialHairStyles) is its own (below); random names and voice are the Blood Elf's rows
  copied. The race prefix is the Blood Elf's (`Be`): helms are chosen by it, and there are no Void Elf helms in
  3.3.5a. `patch_hero_class.py` lists race 9 for the Hero and its starting outfit.
- Models: retail's HD Void Elf, man and woman, exported with every geoset (`models/characters_hd/voidelf_*`,
  displays 90214 and 90215 in `patch_creatures.py`; helms fitted from the Blood Elf's stock head). A full export
  passes the skin's 65535 indices (Blizzard's own 3.3.5a models stay near 11000), so `character_gltf_to_m2.py`
  decimates its heavy groups (`DECIMATE`: hair, armor pieces) with `fast_simplification`'s collapses, on their
  original vertices (skin weights and texture seams exact). Hair keeps its borders and its hairline whole
  (`HAIRLINE`: decimated there, the scalp layer opened). Left out (`FULL_LEFT_OUT`): ear shapes past the first two,
  the eye glows (additive sprites, drawn as pale patches) and every tentacle but the ponytail (retail's FacialB6).
  The tentacle is painted from the hair texture, as in retail (its purple band and cyan swirl strip; on the body
  texture its meshes name it showed the face and earrings, stretched), wrapping; its glow layer (UVs past
  `TENTACLE_GLOW_U`) additive, its swirl flowing along it (`TENTACLE_FLOW`, a texture transform on a global
  sequence). Every hair style stays (13 and 11), with the man's 7 beards or the woman's 4 earrings. The cloaks
  (`CAPE`) wear the cloak item's texture (type 2, two-sided, as in Blizzard's models) on their own UVs: their meshes
  name the body texture, and painted from it a cape showed the skin, armor and face in patches. Cloaks keep 85% of
  their triangles (`DECIMATE`; at 30% long slivers fanned out from the shoulders). The tentacle's glow is drawn at
  `TENTACLE_GLOW_WEIGHT` (35%: at full strength it burned near white), a texture unit `weight` in
  `creature_gltf_to_m2.py` (a transparency track of its own).
  `patch_void_elf.py` writes a style for each (`HAIR`, `FEATURES`, `TENTACLES`): CharHairGeosets, and in
  CharacterFacialHairStyles the features slider (labelled Features: each beard or earring with and without the
  ponytail, 16 and 10); the Blood Elf's CharSections rows, the skin the model's, the underwear its own
  (`models/make_void_underwear.py`: the Blood Elf's cloth on the Void Elf's skin).
- Server: the same DBC rows, `--sql` into `titan_void_elf_dbc.sql` (`chrraces_dbc`, `faction_dbc`,
  `skillraceclassinfo_dbc`, `skilllineability_dbc`). `titan_void_elf.sql`: creation in Northshire, the Hero's outfit
  and action bar, the Blood Elf's base stats, Thalassian; the same Human-bit rule on quests, items, `spell_area`,
  race conditions, level mail and creation skills. Core: `PlayerInfo`'s display ids are 32 bits (`Player.h`: 90214
  in 16 bits was 24678, an HD Orc: Void Elves were Orcs in the world), `RACE_VOID_ELF` (`SharedDefines.h`) and
  Stormwind's starting flight path (`PlayerTaxi.cpp`); the starter mount is the Blue Hawkstrider (`starter_zones.cpp`).
- Character creation (`interface/GlueXML`): an 11th race button (`MAX_RACES` 11), the Void Elf's own icon pair
  (`interface/art/RaceVoidElf.png`: Blizzard's Blood Elf icons in void colours, `RACE_ICON_TEXTURES`), Northshire's
  background (`RACE_BACKGROUNDS`: Blizzard made none for race 9), its lore and racials (`GlueStrings.lua`).
- Racials (`client-patch/patch_player.py`, `src/void_elf.cpp`, taught at every login; Entropic Embrace's, Chill of
  Night's and Ethereal Connection's icons are retail's, `icons/spells/Ability_Racial_*.png`):
  - **Spatial Rift** (94600): opens a rift (913700, a small shadow portal) that drifts up to 35 yards ahead,
    stopping at walls; cast again within 8 sec to step through it. The 2 min cooldown starts when the rift is used
    or collapses (after 8 sec, or the Hero more than 50 yards from it).
  - **Entropic Embrace** (94601 → 94602): spells and abilities may give 5% more damage and healing for 12 sec
    (`spell_proc`: 1.5 a minute).
  - **Chill of Night** (94603): 1% less Shadow damage taken.
  - **Preternatural Calm** (94604): casts never delayed by damage (pushback reduced 100%).
  - **Ethereal Connection** (94605): transmogrification 50% cheaper (its aura's amount, read by mod-transmog's
    `GetPriceFactor`). `ETHEREAL_CONNECTION` in `void_elf.cpp` turns it off (then it is taken from anyone who has it).

## Seraph Wings
A cosmetic, Seraph Wings (910040, `data/sql/db-world/titan_cosmetics.sql`, given out with `.additem 910040`): a
consumable that teaches spell 94700 for good, shown in the spellbook's General tab. Cast, the spell puts on a buff
(through death too, until cancelled) whose state visual (17150, kit 16100) puts wings of flowing light on the back;
cast again, it folds them away (`spell_titan_cosmetic_toggle`, `src/cosmetics.cpp`). The same in violet (910041, spell
94701) and crimson (910042, 94702); putting on one pair takes off the others. An original design: each wing is five
thick streamers of light, white at the heart and sky blue at the edge, bunched on the lower back and trailing out side
by side and gently up. They are animated: each wing slowly lifts and settles, every streamer bends and ripples in a
wave running out from the back and sways back away from it (a chain of six bones, its vertices weighted between
them), the light flows outward and the glow breathes, comets of light race out along the streamers, faint light rays
turn behind the back, and a few sparks drift down. The wings are a spell effect model
(`Spells\Emberforge\Seraph_Wings.m2`, effect 8950) on the chest attachment, generated by
`client-patch/models/angel_wings.py` at patch build time (`build_patch.py`'s `wings` shape): a skinned M2 of its
own, everything moving on global sequences (texture scrolls move one whole repeat a loop, so nothing jumps).

The **Blazing Champion's Wings** (spell 94703, item 910043, effect 8953, visual 17153, kit 16103,
`Spells\Emberforge\Blazing_Champion_Wings.m2`) are the wings ablaze: `angel_wings.py`'s `BLAZE` profile (`blaze`
option) makes them bigger and longer, faster rippling, a quicker flicker of glow, and embers rising off them instead
of sparks falling, white-gold at the heart and orange-red at the edge. Every Hero in the run learns them on clearing
the Firepit's wave 105 (`AwardBlazingWings`, `src/firepit.cpp`); the item is for a GM's hand. They share
`spell_titan_cosmetic_toggle`, so they take off the Seraph Wings and back.

The **Wings of the Frozen Monstrosity** (spell 94735, effect 8961, visual 17161, kit 16111, icon
Achievement_Boss_LordMarrowgar, `Spells\Emberforge\Frozen_Monstrosity_Wings.m2`) are no wings at all: five frozen
spines of bone a side reaching out from the shoulder blades like a spider's legs, jointed vertebrae with hooked tips
and rime (`angel_wings.py`'s `frozen` profile; its `BONE` core is `bone_strip`, a chain of vertebrae, not flowing
light), frost-white at the heart and cold blue at the edge, frost motes falling. Every Hero in the run learns them
when Lord Marrowgar falls in the Firepit (`AwardFrozenWings` in `EndMajor`, `src/firepit.cpp`). They fold the other
wings away as those do.

The **Wings of the Elysian** (spell 94736, effect 8962, visual 17173, kit 16123, icon Spell_Emberforge_ElysianWings,
item 910044, `Spells\Emberforge\Elysian_Wings.m2`) are a seraph's: six wings of light a side in three tiers
(`angel_wings.py`'s `elysian` profile), two arching up over the head, two great blades straight out, two drooping
toward the knees, each shaped like a sword to a fine point (`VANE = 'blade'`). Its light is its own
(`STYLE = 'radiant'`): each blade white at its heart and gold at its edge, a white-hot shaft down its middle, chevrons
of light swept back off it like a feather's barbs flowing outward, a bright rim along either edge (`radiant_strip`),
in a glittering gold haze (`glitter_strip`); comets of light race out along them and a star twinkles near every tip
(`TIP_STARS`, `star_glint`). Behind the head two runic halos turn against each other (`HALOS`, `halo_ring`: rings,
runic marks, twelve diamonds) inside two counter-turning fans of rays (`RAY_CENTER`), and motes of gold rise. A
slow, stately beat. For now only the GM item teaches them; they fold the other wings away as those do.

### The Progenitor's Guise
Retail's Sepulcher of the First Ones rogue armor (leather, `raidrogueprogenitor_d_01`) as a cosmetic set, in its
six colours: nine pieces each (911000 + colour x 10 + slot: hood, mantle, vest, bindings, grips, belt, legguards,
boots, cloak; no stats, Bind on Pickup; item sets 960-965), `data/sql/db-world/titan_progenitor_set.sql`. Given by a GM:
`.cosmetics progue <variant>` (`src/cosmetics.cpp`, to the selected player or the GM): RF green, N blue, H red, M
orange (white and gold), PvP dark, Elite gold; the colour's name works too. There is no Gladiator colour (retail
made six). The client's side is `client-patch/progenitor_set.py`, from the user's wow.export exports in
`client-patch/models/progenitor/`:
- The hood (one per race and sex) and the mantle (left and right) are item models (`convert_item`), one per colour
  naming its texture outright (a type 2 texture, named by the display, drew black); the hood's face (Geoset1, a
  thin strip of the hood texture holding a gradient that fades out in its alpha: `FACE_STRIP`) is drawn unlit and
  additive from that texture with its alpha kept (`_Face.blp`; drawn as the hood, lit from inside it, it was a dark
  grey sheet); the face's sparks and the mantle's wisps are additive and scroll (`GLOW_SCROLL`, `WISP_SCROLL`), and the left mantle wears a mirror of the
  right's wisp (`mirrored_wisp`: retail's export has it on the right only). Retail's alpha is a specular mask: the
  opaque textures' alpha is made all or nothing, or the client's alpha test cut holes through them. Retail centres a hood on the head, the
  HD models' helm point is the head joint, so each hood is placed on its race's head (`helm_origin`: across by the head's middle, up by its lining's roof just over the
  crown, `HOOD_CROWN_GAP`). The helm point's
  helper bone scales the old helms up to the HD heads; retail's hood is made for them, so that scale is taken back
  out. Geoset2 (an alternate shell retail leaves hidden) is left out: drawn, it covered the hood black. Hair and ears
  hidden (HelmetGeosetVisData 960 / 961: retail's raid hoods' 248 / 306 with the ears hidden for every race).
- The skinned plates, flaps, gauntlets and boot cuffs are retail's "collections" model put into each HD character
  model as geosets (`models/collection_armor.py`, matched to the character's bones by their pivots): pants 1161+c,
  gloves 461+c (the chest's plates too: the client sets nothing from a chest's geosetGroup[1], so on 1061+c they
  never showed; lowered 55% of their height down the body, their gap over it kept, `LOWERED`: retail's sat at the
  collar, the vest's painting has their place lower), boots 561+c, each colour's texture its own. The Void Elf's skin is too full for them
  (a skin section starts at a 16 bit index); it wears the rest. Sections sharing one copy of a piece's triangles
  (to make room) broke the client: the pieces vanished, then the terrain, then a fatal error.
- The vest, bindings, grips, belt, legguards and boots paint the body with retail's texture components (the red
  wears the dark's belt: retail has none). The cloak is retail's cape texture on the HD models' cape. The belt's
  buckle model is not in.

### The Firepit's cosmetics
Rewards of Firepit achievements (`REWARDS`, `src/firepit_achievements.cpp`), toggles in the General tab as the wings
are (`spell_titan_cosmetic_toggle`):
- **Weapon glows**, one at a time: **Emberglow** (94704, Pyre Lord, wave 90), **Frostfire Glow** (94705, Beyond the
  Flame, wave 120) and **Searing Glow** (94706, Boss Hunter, 100 bosses). No visual of their own: while one is on,
  the main hand, off hand and ranged weapon show a stock enchantment's glow (Fiery Weapon 803, Icy Weapon 1894,
  Berserking 3789) in the visible item's enchantment field, both halves (`spell_titan_weapon_glow`, and the
  `titan_weapon_glows` PlayerScript for weapons put on later); the real enchantments are untouched. The aura ticks
  every 5 seconds to show it again over an enchantment applied meanwhile (the core writes that field directly).
- **Ember Footprints** (94707, A Hundred Thousand Fallen: 100,000 Firepit killing blows): a ribbon of glowing
  embers left behind the feet, lifted 0.2 yards (effect 8954, visual 17154, kit 16104, base slot; `build_patch.py`'s
  `ribbon` shape, `spells/FP_Cosmetics/` textures).
- **Flamewreath** (94708, the Flamewreath achievement): a halo of fire over the head, a thin golden ring lying flat
  with small flames standing up all around it, the runes' fire flipbooks (effect 8955, visual 17155, kit 16105,
  head slot; a `mist` model).
- **The legends' rewards** (the Firepit's hardest achievements, 5155-5161; checked in `AchieveWave`,
  `AchieveMajor`, `WaveCleared` and `RunFinished`):
  - **Blink of an Ember** (5155): wave 100 cleared within 60 sec of its start (`_waveStartMs`). Title *the
    Firestorm* (187) and **Phoenix Wings** (94709).
  - **The Undying** (5156): waves 1 to 100 in one run alone, never falling. Title *the Undying* (188) and **Molten
    Wings** (94710).
  - **Sixfold Crown** (5157): six major bosses in one run (`SIXFOLD_MAJORS`). **Ashen Wings** (94711).
  - **Two Hundred Waves** (5158): wave 200. Title *Inferno Incarnate* (189) and the **Wings of the Inferno** (94712).
  - **Wildfire Run** (5159): wave 50 within 20 min of a run begun at wave 1 (the run's clock, breathers counted).
    **Cinderstorm** (94713): a whirlwind of fire about the body (effect 8960, visual 17160, kit 16110, base slot; a
    `mist` model of the runes' fire flipbooks and sparks).
  - **A Million Fallen** (5160): 1,000,000 Firepit killing blows. Title *the Endless* (190).
  - **Perfect Forge** (5161): the Forgewarden down with no one struck by a beam (`Major::forgeHit`).
    **Runeforged Glow** (94714), a weapon glow (the Rune of the Fallen Crusader's, 3368).
  - **BONEEEEESTO- Well that was awkward** (5163): Lord Marrowgar down within 4 min of his pull (`Major::fightMs`
    under `MARROW_SWIFT_MS`). **Scorched Frostblood Vanquisher** (spell 90621), a 310% flying mount (the Icebound
    Frostbrood Vanquisher's spell, 72807, on creature 910032, display 90216: `titan_mounts.sql`). Its model is the
    user's melted Frostbrood Vanquisher (`client-patch/models/frostblood_vanquisher`: wow.export's glTF trimmed to a
    mount's animations, meta data by hand), converted by `creature_gltf_to_m2.py`: torso, wings and head alpha keyed
    (their rotted holes), armor and saddle opaque, each part's embers a second unlit additive unit (masked to the
    body); retail's mount flight (MountFlightIdle, Run, ...) on 3.3.5a's Fly animations (`build_patch.py`'s
    `VANQUISHER_ANIMATIONS`), the rider on the saddle's seat (attachment 0, `VANQUISHER_ATTACHMENTS`).
  The four wings are one pair at a time with the others: `models/angel_wings.py`'s `PROFILES` (phoenix: seven swept
  feathers a side and fire comets; molten: five heavy slow slabs, slag dripping; ashen: six ragged smoke plumes, ash
  falling; inferno: eight tongues a side, fire comets, two turning fans of light, four ember swarms), effects
  8956-8959, visuals 17156-17159, kits 16106-16109, chest slot.

**Zereth Overseer** (spell 90622), a 310% flying mount beside the Scorched Frostblood Vanquisher: the same spell
(72807, its summon visual) on creature 910033, display 90218 (model 3518, Mimiron's Head's sounds), taught by **Reins
of the Zereth Overseer** (910034, its icon `icons/INV_Emberforge_ZerethOverseer.png` for the spell too;
`titan_mounts.sql`). A GM's gift only for now: no drop, vendor or store; a GM gives it with `.additem 910034` (or
`.learn 90622` on the selected player), and the account keeps it. The Collections window lists it, uncollected (with
its model's preview) until learned. Its model is retail's golden Progenitor bot
(`client-patch/models/zereth_overseer`: wow.export's glTF pruned to a mount's animations, meta data by hand): the shell
opaque with an environment-mapped streak of light (retail's black inner sphere over the carved bowl left undrawn),
the beams and the glow under it unlit additive glow cards (at 0.3 weight), the thrusters' 16 flame jets and their
sparkle two-layer batches set up as Kil'jaeden's scrolling fires (the meta's `split` / `swapUV` / `batchFlags`:
retail's caustic flowing along each jet over its still flame sprite, the sparkle drifting under a soft mask, alpha
blended, `jet_textures.py`), the model carrying texture combiner combos as every stock model with two-texture batches
does (`textureCombinerCombos` [1, 1]: without them the client draws such a batch's first texture alone); mount flight
on the Fly animations (`ZERETH_ANIMATIONS`), the rider seated in its open top (attachment 0 on its body, retail's seat
helper: `ZERETH_ATTACHMENTS`), full size. Retail's particles and ribbons (its flare and ribbon glows) are not carried.

## Collections

The **Collections window** (`Emberforge_Collections`, `/collections` or its key under Key Bindings, Project
Emberforge) shows every mount, companion pet, heirloom and transmog appearance in the game beside the ones the
account has. It is drawn after the later Collections journal: a grey stone frame with a round portrait (the tab's
icon), a title bar and a red close button, dark insets, gold corner filigree, and tabs along the bottom (Mounts, Pet
Journal, Heirlooms, Appearances; no Toy Box). All of its art is its own (`Emberforge_Collections/Art/`, TGAs and DXT
BLPs drawn by `client-patch/build_collections_art.py` with PIL from colors sampled off reference screenshots, never
cut from them); it borrows nothing from other add-ons, so it looks the same with or without ElvUI.
`python3 build_collections_art.py --preview DIR` also composes a mockup of each tab from that art
(`collections_preview.py`, whose layout table mirrors the add-on's `L`).

- **Mounts** and **Pet Journal**: "Total Mounts" / "Total Pets" top left, "Summon Random Favorite Mount / Pet" top
  right; a search box and a Filter menu (Collected, Not Collected, and by source: Vendor, Quest, Drop, Other); the
  list (tall rows: the icon, a gold star on its corner for a favorite, the name on a dark row, a gold edge on the one
  picked; favorites first, then the rest of yours, then every other one in the game, each alphabetical, uncollected
  ones greyed). Right-click one of yours to make it a favorite or not: favorites are the account's
  (`EmberforgeCollectionsDB`, SavedVariables), and the random button summons one of them, or any of yours if there
  are none. The one picked shows on the right on a dark red backdrop: its icon and name, where it comes from
  ("Vendor: Breanni", "Quest: ...", "Drop: ...", else the item that teaches it), the teaching item's flavor text in
  gold, and its model with two round rotate buttons (or drag it). Mount / Summon (Dismount / Dismiss) sits under the
  list. Mounts and pets are account-wide (see [Accounts](#accounts)), so what is collected is the game's own companion
  list. Uncollected ones show their model too: a creature the client has never seen isn't in its cache, so the window
  asks the server for it (`PREVIEW,<creature>`, once a session); the server sends the creature's query response and
  answers `P,<creature>`, and the model is set again.
- **Heirlooms**: on the stone inset, a green progress bar (collected / all) and a search box; item cards (the icon in
  a gold edge, the name beside it) under a header per kind (Head, Shoulder, Chest, Trinkets, Rings, One-Handed,
  Two-Handed, Ranged...), three to a line, in pages; collected ones in full color, the rest greyed out. Owning an
  heirloom once (in the bags, the bank, worn, or bought from the Keeper of the Ember) collects it for the account
  (`titan_account_heirlooms`, checked at login, when a new item is stored and when the window opens). Left-click a
  collected one to create a copy, as many as wanted: it goes on if its slot is empty (and you are out of combat), else
  into the bags.
- **Appearances**: mod-transmog's collection (`custom_unlocked_appearances`, per account), browse only. A green
  progress bar ("10/338" for the open slot), a search box and a Filter menu (Collected, Not Collected); round slot
  buttons in groups (head, shoulder, back, chest, shirt, tabard, wrist | hands, waist, legs, feet | main hand, off
  hand) with a weapon type menu beside the hands (each weapon type; shields and held in off-hand); eighteen looks a
  page (6 x 3, "Page 1 / 19" with gold page buttons), each in a dark rounded cell, tried on the character undressed
  but for that piece, with the camera on it: a close-up of the head, the shoulders, the torso, the belt, legs, boots,
  the back turned for cloaks, the weapon side turned to the camera for weapons. The camera values are a table in the
  add-on (`CAMERA`, scaled by the race's height); `/collections camera <x> <y> <z> [facing]` tries values on the open
  slot in game, and `/collections camera` prints the ones in use. Collected looks first; the rest in blue-grey cells,
  dimmed; a clicked look glows blue. Items that look the same (same slot and display) are one entry. Its tooltip: the
  item's name, Collected (or not), "Other items using this appearance:" with each item (up to eight) and where it
  comes from on the right (Collected, Quest, Vendor, Drop, World Drop), and "Press Tab to cycle through items.": Tab,
  while over the look, moves the arrow to the next item and tries that one on the model. Looks are changed at the
  Transmogrifier (its window, below, reuses this tab's catalog, cameras and tooltip through
  `EmberforgeCollections_API`).

The catalogs are generated by `client-patch/build_collections.py` from the patched client DBCs and `item_template`
(the base dump and this module's SQL), with sources from the base dumps (a quest reward: `quest_template`; sold:
`npc_vendor`; dropped by a creature itself: `creature_loot_template`; else, for gear, a World Drop) and the teaching
items' flavor text (`description`): `Emberforge_Collections/Data.lua` (270 mounts, 168 pets, 39 heirlooms) and the
load-on-demand `Emberforge_Collections_Looks/DataLooks.lua` (17,264 looks from 41,091 items of every quality, and the
game's 477 item sets that have two or more pieces with a look, from `ItemSet.dbc`; loaded when the Appearances tab or
the Transmogrifier's window opens). Rerun it after adding mounts, pets or gear. The server side is `src/collections.cpp`: addon
whispers, prefix `EFCO` (`HELLO`, `MAKE,<item>` and `PREVIEW,<creature>` from the window; `H,...` collected
heirlooms, `A,...` collected appearances, `E` and `P,<creature>` back).

## Transmogrification
`modules/mod-transmog` (AzerothCore's module, added with its history; AGPL-3.0) through a Transmogrifier
(190010, `npc_transmogrifier`) beside the Keeper of the Ember in Stormwind and Orgrimmar
(`data/sql/db-world/titan_transmog.sql`), or anywhere with `.transmog portable`. Appearances are collected per account
from items looted, bought or worn (and those owned before it, once).

**No restriction but the collection.** Any collected look fits any piece of its kind: cloth, leather, mail and plate on
anything; any weapon's look on any weapon (a sword's on a staff, a one-hander's on a two-hander, a dagger's on a
polearm, fishing poles too); bows, guns, crossbows, wands and thrown weapons among themselves; shields, held in
off-hand items and any melee weapon on the off hand; any quality; class, race, level, skill, spell, faction and
reputation ignored. What the client can't draw stays out: a look stays in its slot family (armor in its own slot,
cloaks on cloaks, melee looks on melee weapons, ranged on ranged; only the off hand mixes weapons, shields and held
items). Mostly mod-transmog's own settings, set in `docker-compose.yml` (`AC_TRANSMOGRIFICATION_*`: every
`Allow<Quality>`, `AllowMixedArmorTypes`, `AllowMixedOffhandArmorTypes`, `AllowMixedWeaponTypes` = 2,
`AllowMixedWeaponHandedness`, `AllowFishingPoles`, every `IgnoreReq*`; sets on, 20 a character, free). What it had no
setting for is ours, two new options in its `transmog.conf.dist` (off by default, as upstream): `IgnoreReqFaction`
(Horde- and Alliance-only items) and `AllowMixedOffhandWeapons` (melee weapons, shields and held in off-hand items
share the off hand; the look is kept on the item and shown only in the off hand, `IsFakeShownInSlot`, so a shield's
look never shows on a weapon moved to the main hand). `AllowMixedWeaponTypes` 2 (loose) compares ranged weapons by
slot, so a wand's look fits a bow. Our other change to it: `GetPriceFactor`, every price lowered by Ethereal
Connection's amount.

**The window** (`AddOns/Emberforge_Transmog`, always on and shipped by the launcher like every `Emberforge_*`
add-on): talking to the Transmogrifier with the add-on opens it in place of the gossip menu, and so does
`.transmog portable` (anywhere, out of combat; no longer tied to mod-transmog's Plus tiers for add-on users);
walking away, Escape or the X closes it. Without the add-on the Transmogrifier gives mod-transmog's gossip as before.
Drawn after the later retail Transmogrify window with its own art (`Emberforge_Transmog/Art/`, drawn by
`client-patch/build_transmog_art.py` with PIL from colors sampled off a reference screenshot, never cut or traced),
its own fonts (the client's Friz Quadrata), menus, dialogs and tooltip, so it looks the same with or without a UI
replacement. It opens as large as retail's relative to the screen (scaled to about 84% of the UI's height, at most
1.3 times its layout size, within the player's UI scale). Every model in it (the character, the cells, the cards) is
set to the player when the window opens and dressed again a few times over the next seconds, with the items
queried from the server first: the client loads a unit's model a few frames after `SetUnit` and drops what was done
to it before (undressing, trying on, the camera), and an item it hasn't cached tries on as nothing.
`python3 build_transmog_art.py --preview DIR [--reference PNG]` composes mockups of each tab (and a side
by side with the reference) from that art at the positions of the add-on's own layout table `L`, which the art
script reads from the Lua (the frame's insets are drawn where it says).

- **Left**: "Show currently equipped gear" (drops every change not applied yet); the outfits (an icon and a gold
  name on a dark row, "Currently worn" under the one worn now, a gold edge on the one picked; click: its looks become
  pending changes; right-click: load, save the current look over it, rename, delete); New Outfit (asks a name; "9 /
  20"); Save Outfit (over the outfit picked, else a new one); the character's money. Outfits are free, 20 a
  character (mod-transmog's sets, `custom_transmogrification_sets`, also in its gossip).
- **Middle**: the character in the looks picked (drag to turn it, the wheel or the buttons above it to zoom, turn
  and reset; beside the slots, "show every slot's own look" and "undo every change"). Slot buttons: head, shoulder,
  back, chest, shirt, tabard, wrist on the left; hands, waist, legs, feet on the right; main hand, off hand and ranged
  below. Each shows its look's icon in bronze corner brackets (purple once transmogrified), a gold glow on the slot
  picked, a green check on a change not applied yet with a round arrow to undo it (right-click undoes too), a
  crossed-out eye on a hidden slot. Apply, bottom right, sends every pending change at once, its cost beside it (each
  new look costs the slot's price, a piece's own look nothing, hiding nothing).
- **Items**: the slot's name, a search box, Sources (Collected, Not Collected, Quest, Vendor, Drop, World Drop),
  "Unassigned" (undo this slot's change) and "Show Equipped Gear" (the item's own look); for a weapon slot a menu of
  the weapon types it takes (at first the worn weapon's). Twenty looks a page (5 x 4, "Page 1 / 3"), each on the
  character with Collections' camera for that piece; the first cell hides the slot. Collected looks first, in full
  color, then the rest, dimmed (they can't be picked; Sources can hide them). Purple frame: the look picked; a small
  eye: the look worn now. Collections' tooltip (the items with that look and where each comes from; Tab cycles them
  on the model, and the one cycled to is the one used).
- **Sets**: the game's item sets as cards (the set on the character, its name, "3 / 8" pieces collected). Click: the
  pieces you have become pending changes on the slots they fit.
- **Custom Sets**: your outfits as cards on the character; click to wear one as pending changes, right-click for
  the outfit menu.

Server side: `src/transmog_window.cpp`, addon whispers with prefix `EFTM` (the collected list itself is Collections'
`HELLO` / `A,...` / `E`). The add-on says `HI` at login; from then on the Transmogrifier's gossip hello sends
`OPEN,npc` before the gossip (the add-on keeps the stock gossip window from showing it, so the client's closing of
gossip on walking away closes the window), and `.transmog portable` sends `OPEN,portable` instead of running the
command. `GET` answers `S,<slot>,<item>,<fake>,<price>,<display>,<class>,<subclass>,<inventory type>` for each of the
14 slots and the outfits (`O,<id>,<slot>:<entry>;...,<name>`, then `END`); `CFG,<outfits>,<hide allowed>,<hide free>`
answers `HI`. `APPLY,<slot>:<entry>;...` (0: the item's own look, 1: hidden, else the item whose look to wear) is
checked whole before anything changes: near the Transmogrifier (15 yards) or portable, out of combat, the item worn,
the look collected by the account, mod-transmog's `CanTransmogrifyItemWithItem` for that slot, the money (and tokens,
if mod-transmog asks for them); then each change is made as mod-transmog's own (`SetFakeEntry`, the item bound and no
longer refundable) and `R,OK,<spent>` and the new state go back. `OSAVE,<id or 255>,<look>,<name>`,
`ORENAME,<id>,<name>`, `ODEL,<id>` (answered `R,SAVED,<id>` or `R,OK,0`) work on mod-transmog's sets and its
in-memory copy; `R,ERR,<text>` explains a refusal. `CLOSE` ends the session. Logic.lua (the add-on's state: pending
changes, prices, outfits, sets) and the window are tested by `AddOns/tests/transmog_test.lua`.

## The Gem Lord, Orous
Dalaran's vendor of every Wrath gem and enchantment (910118, `npc_titan_gem_lord`, `src/gem_lord.cpp`), an Ethereal in
the jewelers' shop between its trainers. A vendor list holds 150 items at most and his wares are 445, so his menu has
six lists, each kept under a list key of its own (9101180-9101185): meta and prismatic gems; red, yellow and blue;
purple and green; orange; enchanting scrolls; arcanums, inscriptions and more (shoulder inscriptions, leg armors, armor
kits, spellthreads, the buckle, the Titanium chain, spike and plating, scopes). `SendListInventory` opens a list by its
key, and buying reads the same one (`WorldSession::GetCurrentVendor`). Not sold: Dragon's Eyes (Jewelcrafters' own),
profession-only enchantments (fur linings, tinkers, embroideries, Leatherworkers' leg armors) and the reputation copies
of the arcanums. Prices (most of these items had none): gems 1g / 4g / 12g by quality, metas 10g, scrolls 3-15g,
arcanums and the rest 2-20g; sell prices are kept at a quarter of that at most.

`data/sql/db-world/titan_gem_lord.sql` is written by `tools/gem_lord/gem_lord.py` from the base `item_template`. The
items he sells that asked for a level above the cap (70 or 80: arcanums, inscriptions, leg armors, spellthreads,
scopes, ...) ask for 60, and so do the enchantments themselves (`SpellItemEnchantment` field 37): spellthreads,
the Titanium spike and plating, Earthen Leg Armor and two weapon scrolls asked for 70-80 and would not apply at the
cap. The server caps them on startup, the client's DBC the same (`client-patch/patch_scaled_gear.py`). Gems and
enchantments keep Wrath's numbers (the squish only scales gear, creatures and quests). Most enchanting scrolls still
need a level 60 item (their spells' `BaseLevel`, as in Wrath), judged by its **item level** or its required level,
whichever is higher (the core's check asks only the required level): Leveling Scaled, Dungeon Scaled and Fireforged
gear is required level 10 at any item level, so a level 60's item level 90+ piece takes Wrath's enchantments. Lifted
from the spells at load (`SPELL_ATTR2_ALLOW_LOW_LEVEL_BUFF`) and checked in `titan_enchant_item_level_check`.

## Accounts
Accounts are invite-only while the realm is tested. Players make their own on the website from an invite link,
sign in to the launcher, and the game logs them in by itself when they press Play.

- **API** (`accounts/`, docker compose service `ac-accounts`, Node 22): sign-in, account page, password change and
  emailed reset, display names, profile pictures, invites and the game's launch tickets. It writes `acore_auth`
  directly, with the same SRP6 salt + verifier as the authserver (`npm test` checks them against `account.sh`).
  Tables: `data/sql/db-auth/titan_accounts.sql`. Caddy (`ac-caddy`, ports 80 and 443) gives it HTTPS at
  `ACCOUNTS_DOMAIN` (default `account.projectemberforge.com`; the DNS record must point at the server, not proxied).
- **Names**: the account name (what the game's login takes) is permanent. The display name (forums, website) can
  change any time and is unique. Profile pictures are for staff only (GM level 2+; the API refuses anyone else and
  deletes pictures left on other accounts every hour). They are framed (drag and zoom), sent as 256 x 256 and
  stored as PNG, JPEG or WebP (checked by their first bytes), served at `/v1/avatar/<account id>`.
- **Sign-up**: players apply on the website (`/register` without an invite, also the launcher's Sign up link) with
  their email and a few answers (`titan_application`, `data/sql/db-auth/titan_applications.sql`). Staff (GM level 2
  and up in `account_access`; `STAFF_GMLEVEL` changes it) review them on the website's `/staff` page, from a computer
  or a phone. Approving makes a one-use invite that only works with the applicant's email and emails them the link;
  denying emails them the reason. Set `STAFF_NOTIFY_EMAIL` (comma-separated) in the server's `.env` to be emailed
  about each new application. If an email cannot be sent, the page shows the link to pass on by hand.
- **Invites by hand**: `bash modules/mod-titan/invite.sh [count] [note]` prints one-use links valid 14 days;
  `invite.sh list` shows them and who used each.
- **Password resets** are emailed through Resend: set `RESEND_API_KEY` (and optionally `MAIL_FROM`) in the
  server's `.env`. Without it the API logs that the mail was not sent.
- **News in Discord**: set `DISCORD_NEWS_WEBHOOK` in the server's `.env` to a Discord channel webhook's URL (the
  channel's Settings, Integrations, Webhooks, Copy Webhook URL) and restart `ac-accounts`. Every 5 minutes it reads
  the website's newest posts (`/api/v1/news`) and posts each new one to the channel once: "New mail from the Forge!
  Read about it here:" and its link, then a card (title, snippet, cover); `titan_news_announced` remembers them. Its
  first check only marks the posts already there.
- **Game auto-login**: Play asks for a one-time 16-character ticket (2 minutes). The launcher writes
  `NAME:TICKET` into `WTF/Config.wtf`; `GlueXML/AccountLogin.lua` splits it, clears it from the config and logs in.
  The authserver (`AuthSession.cpp`, `LOGIN_SEL_LOGONCHALLENGE`) checks a waiting ticket instead of the password and
  deletes it on the first try, right or wrong.
- **Account-wide mounts and pets** (`src/account_mounts.cpp`, `data/sql/db-auth/titan_account_mounts.sql`): a mount
  (a learned spell with a Mounted aura) or companion pet (a spell summoning a minipet, SummonProperties type 5) any
  character learns is kept on the account, and each character of the account is taught the account's mounts and pets
  at login (its own added first, so those from before this merge). Riding still decides what a character can ride.
- **Account-wide heirlooms** (`src/collections.cpp`, `data/sql/db-auth/titan_account_heirlooms.sql`): see
  [Collections](#collections).
- **Founders' gift**: every account created before release gets Reins of the Swift Phantom Stalker (910030) mailed
  to the first of its characters to log in, once an account (`titan_founder_gifts`; an account already knowing the
  mount is marked without a mail). Release is when an administrator runs `.founders close` (once; stored in
  `titan_settings` as `release`); until then every account counts. `.founders` tells whether it is open and how
  many accounts got it.

## The Emberforge Log
Combat logging, Warcraft Logs style, on for a character until turned off, across logins (player setting
`mod-titan-combat-log`: index 0 on or off, index 1 where it records). `/eflog` (or `.eflog`) turns it on and off. A red
"Logging" marker under the minimap shows it is on; `.eflog status` says what is being recorded.

- **Window** (`/emberforge_log`, or a click on the marker; the `Emberforge_Log` add-on, prefix `EFLG`): Start or Stop
  logging; the log being recorded (fights, time, Heroes, size, ticking while open); a name for it (kept for the next log
  if none is open); **Save log now** (closes the report, the next fight starts a new one); where it records
  (**Everywhere**, **Dungeons, raids and the Firepit**, **The Firepit only**: elsewhere the logger is detached and
  waits); the marker shown or hidden (shift-drag moves it); and the newest 6 logs, a click renames one. Protocol
  (whisper, add-on language, both ways): client `ON`, `OFF`, `TOGGLE`, `STATE`, `SAVE`, `LIST`, `MODE,<n>`,
  `NAME,<text>`, `RENAME,<id>,<text>`; server `S,<on>,<mode>`,
  `R,<recording>,<fights>,<sec>,<heroes>,<kb>,<open>,<named>,<title>` (`<open>`: a fight is open), and
  `L,<id>,<started>,<sec>,<fights>,<kind>,<title>` per log, then `LE`. Names are printable text without `|`, at most
  48 bytes.
- **Recorder** (`src/combat_log.cpp`): a report per scope: an instance (everyone in it), else a group (its members),
  else the player alone. Every logger in the scope shares it and owns it. Fed by the core's `CombatLogObserver` (every
  combat log entry the client is sent), the aura apply and remove hooks, the spell cast hook (not triggered casts) and
  the death hook. Nothing is kept as events: each encounter adds up, per Hero, damage and healing per ability (total,
  hits, ticks, crits, misses, absorbed, blocked, resisted, overkill or overheal, biggest), damage taken per source and
  ability, damage per enemy, healing per Hero healed, resources gained, every cast, buff uptime and the Hero's debuff
  uptime on enemies (with when), per-second damage, healing and damage taken, and deaths with the 15 hits and heals
  before them.
- **Encounters**: the Firepit marks each wave (`CombatLog::BeginSegment` in `StartWave`: wave, boss wave or major boss,
  with its affixes) and saves the report when the run ends (`Finish`). Dungeon and raid boss pulls are encounters
  (`OnBeforeSetBossState`: kill or wipe). Anything else is split by combat: an encounter opens with the first hit and
  closes 5 sec after the last.
- **Saving**: a report is saved when its run ends, when its last logger leaves the scope or turns logging off, and at
  16 MB (a new one starts). It is compact JSON, compressed by MySQL (`COMPRESS`) into `titan_combat_logs`, owners in
  `titan_combat_log_owners` (`data/sql/db-characters/titan_combat_logs.sql`). Each account keeps its newest 25; none
  older than 60 days (deleted at startup). A 2-hour Firepit run is about 1 MB of JSON, a few hundred KB stored.
- **Website**: the accounts API serves them (`GET /v1/logs`, `GET /v1/logs/<id>` for an owner, `POST
  /v1/logs/<id>/share`, `/unshare`, `/delete`, `/rename` (`{title}`), and `GET /v1/logs/shared/<code>` for anyone with
  a share link). The website's `/logs` lists them (rename, delete) and `/logs/<id>` shows one: a fight picker (every
  wave and boss, kills and wipes), Summary, Damage Done, Healing, Damage Taken, Buffs, Debuffs, Casts (cooldowns with
  their uses) and Deaths (recaps).

## Emberforge Meter
A damage meter in the client, laid out like the popular meters (the `Emberforge_Meter` add-on, client only: no
server side, no prefix; shipped like every add-on, its own `--add` in the launcher's `prepare-client.js`). It reads the
combat log (3.3.5a layout: no hideCaster, no raid flags) and counts you, your party or raid, their pets, and the
enemies you fight. Files: `Emberforge_Meter.lua` (combat log, fights, tallies), `Modes.lua` (what each mode ranks and
how a row and a breakdown read), `Settings.lua` (saved settings, migration, fonts, bar colour maths), `Widgets.lua`
(look, rows, hover menus), `Tooltip.lua` (the live row tooltip), `Window.lua` (meter windows, snapping, group
resizing, slash), `Breakdown.lua`, `Options.lua` (settings window), `Fonts/` (shipped fonts and their licences).

- **Windows**: as many as you like (up to 10, `/meters new`), each with its own mode and fight. Dark and translucent
  with a 1px edge; a 22px title bar with the mode (gold, Friz Quadrata 13) and the fight on one line (cut with "..."
  when too long, never wrapped), the fight's clock, then grey buttons 4px apart: mode and fight open their menus on
  hover, settings and close; report and clear all fights are off by default (Title Bar page) to leave the fight's name
  room, and stay in the mode menu (Report submenu) and the fight menu (Clear all fights). A bar per row (20px; white
  Barlow Semi Condensed 13 with a thin outline and a shadow, the rank and brackets muted): icon, rank, name,
  `total (per second, percent)` (`644.8K (23.0K, 100.0%)`). Bars are flat and darkened by default (60% brightness,
  85% opaque) so white text stands out; your bar ember gold (a setting), everyone else's a stable colour picked from
  their name (no class colours: every Hero is the same hidden class), spells their school's (a little deeper).
  Drag from anywhere (title, bars, empty space; the game starts a drag only after the mouse moves a few pixels, so a
  click on a row still opens the breakdown); the lock button and the resize grip show at the bottom right while the
  cursor is over the window. Dropped within 12px of another window's edge, a window snaps flush against it (the other
  edge aligned when close) and joins it: joined windows move together until ungrouped (mode menu, or the Windows
  settings page). Resizing a joined window with its grip resizes the whole group live: every member takes the same
  width and height and keeps its place in the group's grid (columns by left edge, rows by top edge), flush against
  its neighbours, the resized window's top left corner fixed (`M.GroupGrid`, `M.GroupResize`); all sizes and places
  are saved. The Window page's scale applies to every window. Right-click: the mode menu; the wheel scrolls.
- **Row tooltip** (`Tooltip.lua`, laid out like the popular meters'): a dark panel attached beside the window at the
  hovered row (toward the screen's middle; or above the row, or at the cursor: Tooltips page), the name in its colour
  and the mode, then two sections under small header bars: the abilities (icon, name, amount and share in gold, a
  faint bar in the school's colour behind each line for its share) and their targets (same format). Per mode:
  Spells + Targets, Spells + Targets healed, Abilities + Sources (Damage Taken), Sources + Players hit (spell
  modes), Spells + the mode's own list (Interrupted, Removed, From...), Last events for Deaths, Auras for uptimes
  (`M.TipHeaders`). Folded to the Tooltips page's count (6) and 5 targets with "+N more"; holding Shift lists every
  ability, Ctrl every target (up to 40; the headers' hints say so and light up). It follows the Text page's row
  font and size. While the cursor stays on the row it is rebuilt in place at the update interval, and at once when
  Shift or Ctrl changes (`M.TipTick`), following the row's current item; "Click: breakdown" is a faint footer.
- **Hover menus** (the meter's own, not UIDropDownMenu): a menu opens when the cursor reaches its button, a submenu
  when it reaches its entry; it stays while the cursor is over the button, the menu or a submenu, and closes 0.3 sec
  after it leaves. Mode: Damage, Heal, Resources, Miscellaneous, each a submenu of modes with icons, then New window,
  Ungroup, Lock and Settings. Fight: current, Overall, the past fights with their length, Clear all fights. Report:
  Say, Party, Raid, Guild, whisper your target, and how many lines.
- **Modes** (per second over the Hero's active time, the gaps between their hits up to 3.5 sec each, or the fight's:
  a setting):
  - Damage Done, DPS: damage to anyone outside the group, by ability (pets as `Spell (Pet)`) and target.
  - Damage Taken: by group players, by source and ability. Friendly Fire: group members' damage to other group
    members (not to themselves). Frags: killing blows (`PARTY_KILL`) by enemy name.
  - Enemy Damage Taken: enemies (by name) ranked by the group's damage to them, by attacker and ability.
  - Auras & Void Zones: damage to group players from periodic ticks of outsiders and from objects and unowned
    guardians (ground effects' triggers), by spell. Damage Taken By Spell: every hit on group players, by spell, then
    by source and player hit.
  - Healing Done, HPS, Overhealing (by ability and target), Healing Taken (by healer), Enemy Healing Done.
  - Damage Prevented: absorbs on group players (`SWING_MISSED`/`SPELL_MISSED` ABSORB amounts and the absorbed field of
    damage events), credited to the last group member who put a known absorb (`M.ABSORBS`: Power Word: Shield,
    Divine Aegis, Sacred Shield, Ice Barrier, wards, Anti-Magic Shell, ...; `M.ABSORB_IDS` for rune spells) on that
    player, else to the player as "Absorbs". Heal Absorbed: the absorbed part of heals, by healer and spell.
  - Mana Restored, Rage, Energy and Runic Power Generated: `SPELL_ENERGIZE` and `SPELL_PERIODIC_ENERGIZE` received, by
    spell and giver.
  - CC Breaks (`SPELL_AURA_BROKEN`, `_BROKEN_SPELL`: the aura and what broke it), Ress (`SPELL_RESURRECT`, counted in
    the current or last fight, since most come after it), Interrupts (what interrupted, and what was interrupted),
    Dispels (`SPELL_DISPEL`, `SPELL_STOLEN`: what was removed), Cooldowns (`SPELL_CAST_SUCCESS` of a list of defensive
    and raid cooldowns, `M.COOLDOWNS` by name, `M.COOLDOWN_IDS` for rune spells).
  - Deaths: group players' `UNIT_DIED`, first to fall first, with the killing blow; the tooltip and breakdown show the
    last 10 hits and heals before it (time before death, amount, source, health after when the player is a group
    unit; kept in a ring of reused slots, so nothing is allocated per event).
  - Buff Uptime: buffs on group players (applied, refreshed, removed; those already up when a fight starts are read
    from the units, and ones no longer there dropped). Debuff Uptime: debuffs group members keep on enemies (up while
    on at least one). Both as a share of the fight.
- **Limits of the 3.3.5a log**: absorbs are only seen as amounts on the hit, not per shield, so a player with two
  shields credits the last one cast; buffs applied and removed out of combat log range (about 50 yards) are missed
  until the next fight checks the units; void zones are told apart only by their source (periodic, object or
  guardian), so an enemy's plain DoT counts as an aura; energize events only exist for effects that grant power (no
  regeneration, no rage from hits); deaths out of a fight (a fall out of combat) are not kept; a Feign Death reads
  as a death if the server logs one.
- **Fights**: one starts on hostile damage dealt or taken by the group (or entering combat) and ends once nobody in
  the group (pets included) is in combat (`UnitAffectingCombat`, every 0.5 sec, at least 2 sec after the last hostile
  hit); it lasts from the first hit to the last and is named after the enemy that took the most damage. Kept: the
  current fight, the last few (10, a setting) and Overall, until cleared or a reload. Healing out of a fight is not
  counted, and a fight with nothing in it is dropped.
- **Breakdown** (click a row): header with the portrait (group players) or icon, "Damage Done of" and the name, the
  fight's summary; tabs Spells and Auras. Spells: the abilities as bars (12 rows, wheel to scroll; for Deaths the
  last events), a section under them with the mode's targets (who was hit, who healed, what was interrupted...), and
  on the right the detail of the selected ability: total and share, per second, hits of attempts, periodic ticks,
  normal and critical hits (count, average, min / max, total) with a split bar, misses by type, overhealing. Auras:
  the buffs on them and the debuffs they kept on enemies, with uptime.
- **Settings** (`/meters`, or the cog; its own scale at the top): General (update interval, wheel speed, numbers
  `12.3K` / `12.35K` / `12,345`, time measure active or fight, fights kept, erase data manually / on entering an
  instance / ask in an instance), Bars, Text, Title Bar (which buttons show), Window (background, border, scale,
  lock, click-through in combat), Tooltips (anchor, abilities shown), Windows (each window: show or hide, reset
  place, ungroup, delete; create). Changes apply at once to every window; the Bars and Text pages show a live
  preview (a small meter with three sample rows).
  - **Bars**: opacity (the fill's alpha), brightness and saturation (multipliers on the bar's colour: saturation
    towards its Rec. 601 grey, then brightness, kept in 0..1: `M.BarColor`), thickness (row height), spacing,
    background (the track behind each bar), texture (Flat, Gradient, and the game's
    `TargetingFrame\UI-StatusBar`, `RaidFrame\Raid-Bar-Hp-Fill`, `PaperDollInfoFrame\UI-Character-Skills-Bar`),
    colour by (player palette, or one colour for everyone), your bar in its own colour (and which), icons and their
    size (a share of the row), rank, total, per second, percent.
  - **Text**: row text and title text each: font (the add-on's Barlow Semi Condensed and Open Sans; the game's Friz
    Quadrata, Arial Narrow, Skurri, Morpheus), size, bold, italic, outline (none, thin, thick, monochrome), shadow
    (and its strength, for rows), colour (rows: name and total, and the rank and brackets' muted colour; colour
    pickers use `ColorPickerFrame`). 3.3.5a FontStrings have no bold or italic, so the shipped families have a file
    per style (`M.FontFile`: family + bold + italic); for a game font Bold falls back to a thick outline and Italic
    is greyed out. A font the client cannot load falls back to Arial Narrow.
  - The breakdown's lists take the Bars and Text pages' look too (opacity, brightness, saturation, texture,
    background, icon size, row font), at their fixed 20px height and with their school colours.
- **Fonts** (`Fonts/`, about 1 MB, shipped by the launcher like every add-on file): Barlow Semi Condensed by Jeremy
  Tribby (The Barlow Project Authors, https://github.com/jpt/barlow) and Open Sans by Steve Matteson (The Open Sans
  Project Authors, https://github.com/googlefonts/opensans), Regular, Bold, Italic and Bold Italic each, both under
  the SIL Open Font License 1.1 (`OFL-Barlow.txt`, `OFL-OpenSans.txt`).
- **Saved** per character (`EmberforgeMeterDB`, version 3): the settings and each window's mode, fight (current or
  Overall), place (bottom left corner), size, shown and group. The first version's single window (place, size, mode,
  lock, shown) becomes window 1. Version 2's row font size and edge move to the Text page (`text`), its title size to
  `title.size`; values left at the old defaults take the new ones (title 13, outlined row text, report and clear off
  the title bar when all six buttons were on), choices are kept, and the new bar settings start at their defaults.
- **Slash**: `/meters` (settings), `/meters new`, `reset` (clears every fight at once), `show`, `hide`, `toggle`,
  `lock`, `unlock`.
- Each window redraws at most every update interval (0.25 sec), only while shown and only after a change or during a
  live fight. The glyphs are `Art/*.tga` (white, tinted), drawn by `client-patch/build_meter_art.py`; `--preview DIR
  --scale N [--compare PNG]` draws the windows from the same layout with the default settings and the shipped row
  font (one meter, beside an in-game screenshot with `--compare`; two joined meters; the mode menu; the tooltip; the
  breakdown; the Bars and Text settings pages).
  Check changes offline with `cd client-patch/AddOns/tests && lua5.1 meter_test.lua`.

## Core changes this module relies on
- `CombatLogObserver` (`Unit.h`): one module callback where the game builds the client's combat log
  (`Unit::SendSpellNonMeleeDamageLog`, `SendAttackStateUpdate`, `SendPeriodicAuraLog`, `SendHealSpellLog`,
  `SendEnergizeSpellLog`, `WorldObject::SendSpellMiss`), with what the packet carries: the Emberforge Log. Nothing is
  done when no module set it.
- `LFGMgr::LoadLFGDungeons`, `DungeonFinder.MinLevel` and `DungeonFinder.OneRandom` (`docker-compose.yml`): every
  normal dungeon can be queued for from level 10 to the cap and every heroic at 60, in one Random Dungeon and one
  Random Heroic Dungeon (raids keep their levels; the retired dungeons stay closed); `zzz_titan_dungeon_finder.sql`
  opens their entrances the same, with no gear score. Both factions queue together (`AllowTwoSide.Interaction.Group`).
- Both factions as one: chat, channels, groups and the auction house (one for both) across factions are settings
  (`AllowTwoSide.Interaction.*`, `docker-compose.yml`); mail, `/who`, friends and trade across factions are RBAC
  permissions, which the stock data gives only to staff, so `data/sql/db-auth/titan_two_side.sql` links them (27,
  28, 29, 51) to the Player role (199). The client's own level filters are lifted by
  `Emberforge_Journal/MicroMenu.lua`. Finishing a random dungeon gives
  100 Emberspark (500 for a heroic), and its experience is a quarter of what the Hero's level takes, times
  `Rate.XP.Quest`
  (`src/dungeon_rewards.cpp`; `LFGHandler.cpp` shows the dungeon finder that amount, asking the quest experience
  hook). Every other quest gives 3 times its experience on turn-in, on top of `Rate.XP.Quest` (5), shown so in the
  quest window too (`QUEST_XP_MULTIPLIER`, same file).
  The dungeon finder gives no Deserter (`DungeonFinder.CastDeserter` 0, `docker-compose.yml`) and no Random Dungeon
  Cooldown (`LFGMgr.cpp`): the next random can be queued at once (both auras, still given elsewhere, last 5 minutes:
  same file). A teleport in refused for the player's state (in combat as the group formed, dead, falling) is tried
  again every 2 sec for 2 min; back in a dungeon finder group after a relog or a restart, the client is told again
  (its eye offers the teleport in: `LFGScripts.cpp`), and such a group may walk into any dungeon (`MapMgr.cpp`).
- Creatures' spells in a scaled dungeon (`dungeon_scaling.cpp`, `SpellCap`): a non-boss creature's spell hit on a player
  at most 3 of its own swings at them, a tick at most 1 (casters hit for 12-15 swings in the Firepit at level 15); a
  Firepit enemy's half that (`FIREPIT_SPELL_SHARE`: 1.5 swings a hit, half a swing a tick).
  `Spell::EffectCastButtons` (Call of the Elements and its kin): an empty totem bar button casts the Hero's best known
  totem of its element (Strength of Earth, Searing, Healing Stream, Windfury, else their alternatives): a Hero has no
  totem bar. Tundra Stalker's bonus (`Unit.cpp`): its own rank's (3-15%), another class's modifier (Magic Suppression's)
  no longer adding to it.
- `InstanceOverride::KeepsDurability` (`InstanceSaveMgr.h`, `Player::DurabilityPointsLoss`): a module's instance may
  spare gear wear: none in the Firepit (deaths and hits alike).
- `Unit::DealDamageShieldDamage`: a damage shield's damage goes through the spell damage hook with the one hit as its
  target and the shield's bearer as its attacker (it was the other way round: level scaling treated a Hero's Molten
  Armor as a creature's blow on them).
- `DIMINISHING_CREATURE_CONTROL` (`SharedDefines.h`, `Spell::DoSpellHitOnUnit`): control a creature lands on a
  player (or their pet) diminishes, which the game's did not: every loss of control (stun, fear, sleep, silence,
  disorient, horror, charm, banish, cyclone ...) shares this group (100%, 50%, 25%, then immune until 15 sec after the
  last ends), roots and disarms their own groups; 6 sec at most (`ApplyDiminishingToDuration`); and for 3 sec after
  one ends, Resolve (`Unit::HasCreatureControlResolve`): no other lands. A world boss's are left as they were.
- `Unit::HasNeutralizedDefenses` (`Unit.h`): a creature no player controls has no resistances and no immunities. It
  resists nothing (`GetEffectiveResistChance` 0: no partial or binary resists; no mechanic or debuff resist chance in
  `MagicSpellHitResult`), keeps no immunity it is given (`ApplySpellImmune`: its template's `creature_immunities`,
  `CREATURE_FLAG_EXTRA_NO_TAUNT`, a script's or an aura's), none from its template (mechanics, area and chained
  spells: `HasMechanicTemplateImmunity`, the area/chain target checks) and can be knocked back (a boss, a giant, a
  knockback-immune flag). Kept: a full invulnerability (every school, as scripted encounter phases use) and an
  immunity to one particular spell (`IMMUNITY_ID`). Player pets and charmed creatures keep theirs. Spell hit (a miss
  from the level gap) is unchanged.
- `InstanceOverride` (`InstanceSaveMgr.h`): a module may name the instance a player entering an instanced map goes to
  (`InstanceSaveMgr::PlayerGetDestinationInstanceId`) and raise an instance's player cap (`InstanceMap::GetMaxPlayers`):
  the Firepit's runs, 10 on its map, the test raid's Icecrown Citadel (`.fpraid`) and Onyxia's Lair
  (`.fpraid onyxia`). A player it has an instance for also gets past the map's `disables` row, in
  `Player::TeleportTo` and at the door (`Player::Satisfy`, so a corpse run gets back in).
- `RACE_VOID_ELF` (9, `SharedDefines.h`; `// SKIP`, so the generated enum names are unchanged) and its starting
  flight path, Stormwind's (`PlayerTaxi.cpp`): the Void Elf.
- `PlayerInfo::displayId_m` / `displayId_f` (`Player.h`) 32 bits, not 16: the Void Elf's displays (90214, 90215) were
  cut to 24678 and 24679, HD Orcs.
- `Player::SetRestBonus(float, bool allowAboveCap)`: lets items grant rested experience above
  the cap, and keeps natural resting from trimming it back down.
- `Spell::TakeRunePower`: runes give Rage instead of Runic Power (Emberforge has none; see Demon Hunter).
- Universal combo points (`Unit::RetargetComboPoints`, `Unit::AddComboPoints`, `Unit::ClearComboPoints`,
  `Unit::ClearComboPointHolders`, `Player::SetSelection`): a player's combo points are their own, not their
  target's. Gaining points on a new target adds to them; changing target moves them onto it (shown there, its
  finishers using them); the target dying keeps them for the next one. Pets and creatures are unchanged.
