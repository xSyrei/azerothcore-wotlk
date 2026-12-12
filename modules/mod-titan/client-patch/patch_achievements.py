#!/usr/bin/env python3
"""Emberforge's achievements: the Firepit's own (a category of their own, three sub-categories) and the realm's
firsts that fit a level 60 realm (Feats of Strength). One list, two outputs:

- the client's Achievement.dbc and Achievement_Category.dbc (the achievement window shows them);
- the server's achievement_dbc rows (data/sql/db-world/titan_achievements.sql), so it knows them: the Firepit grants
  them from code (src/firepit_achievements.cpp), none has criteria.

Some carry a reward (the achievement window's reward line): a title (TITLES: the client's CharTitles.dbc and the
server's chartitles_dbc rows, in the same SQL file) or a cosmetic spell (COSMETICS). src/firepit_achievements.cpp's
REWARDS gives them: keep the three in step.

The ids here are the ones src/firepit_achievements.h names: keep the two in step.

Usage: python3 patch_achievements.py <dbc dir> <out dir>
"""

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from patch_spells import Dbc  # noqa: E402

HERE = Path(__file__).resolve().parent
SQL = HERE.parent / 'data' / 'sql' / 'db-world' / 'titan_achievements.sql'

ACHIEVEMENT_FIELDS, CATEGORY_FIELDS, TITLE_FIELDS = 62, 20, 37
LOCALES = 16                                    # the string columns' locales, then their mask
ENUS_MASK = 0x00FF01FE                          # the client's own rows' mask with only enUS set
REALM_FIRST_REACH, REALM_FIRST_KILL = 0x100, 0x200
FEATS_OF_STRENGTH = 81

# Categories: (id, parent (-1: top), name, order).
FIREPIT, WAVES, BOSSES, FEATS = 15100, 15101, 15102, 15103
CATEGORIES = [
    (FIREPIT, -1, 'The Firepit', 10),
    (WAVES, FIREPIT, 'Waves', 1),
    (BOSSES, FIREPIT, 'Bosses', 2),
    (FEATS, FIREPIT, 'Feats of the Pit', 3),
]

# Achievements: (id, category, points, icon (SpellIcon.dbc id), name, description, flags).
ACHIEVEMENTS = [
    # Waves cleared, in any company.
    (5100, WAVES, 10, 11, 'Into the Fire', 'Clear wave 5 of the Firepit.', 0),
    (5101, WAVES, 10, 678, 'Kindling', 'Clear wave 10 of the Firepit.', 0),
    (5102, WAVES, 10, 31, 'Stoking the Flames', 'Clear wave 15 of the Firepit.', 0),
    (5103, WAVES, 10, 33, 'Heat Rising', 'Clear wave 20 of the Firepit.', 0),
    (5104, WAVES, 10, 937, 'Trial by Ember', 'Clear wave 25 of the Firepit.', 0),
    (5105, WAVES, 10, 816, 'Ashwalker', 'Clear wave 30 of the Firepit.', 0),
    (5106, WAVES, 10, 184, 'Ignited', 'Clear wave 40 of the Firepit.', 0),
    (5107, WAVES, 20, 1137, 'Burning Bright', 'Clear wave 50 of the Firepit.', 0),
    (5108, WAVES, 20, 876, 'Forged in Fire', 'Clear wave 60 of the Firepit.', 0),
    (5109, WAVES, 20, 45, 'Inferno', 'Clear wave 75 of the Firepit.', 0),
    (5110, WAVES, 25, 1920, 'Pyre Lord', 'Clear wave 90 of the Firepit.', 0),
    (5111, WAVES, 25, 3819, 'The Hundredth Wave', 'Clear wave 100 of the Firepit.', 0),
    (5112, WAVES, 25, 1548, 'Dragonfire', 'Clear wave 105 of the Firepit.', 0),
    (5113, WAVES, 50, 2366, 'Beyond the Flame', 'Clear wave 120 of the Firepit.', 0),
    (5114, WAVES, 50, 2128, 'Eternal Flame', 'Clear wave 150 of the Firepit.', 0),
    # Alone.
    (5115, WAVES, 10, 37, 'Lone Ember', 'Clear wave 15 of the Firepit alone.', 0),
    (5116, WAVES, 10, 3036, 'Solitary Blaze', 'Clear wave 30 of the Firepit alone.', 0),
    (5117, WAVES, 25, 2006, 'One-Hero Army', 'Clear wave 45 of the Firepit alone.', 0),
    (5118, WAVES, 25, 2005, 'Alone in the Inferno', 'Clear wave 60 of the Firepit alone.', 0),
    (5119, WAVES, 50, 3601, 'The Unbroken', 'Clear wave 100 of the Firepit alone.', 0),
    # In company.
    (5120, WAVES, 10, 3036, 'Better Together', 'Clear wave 30 of the Firepit as a pair of Heroes.', 0),
    (5121, WAVES, 10, 3047, 'Trial of Three', 'Clear wave 45 of the Firepit as a group of three.', 0),
    (5122, WAVES, 10, 3043, 'Full House', 'Clear wave 30 of the Firepit with ten Heroes.', 0),
    # The major bosses.
    (5123, BOSSES, 10, 656, 'Scuttled', 'Defeat the Ashfleet Captain in the Firepit.', 0),
    (5124, BOSSES, 10, 3859, 'Iron Will', 'Defeat the Ironbound Colossus in the Firepit.', 0),
    (5125, BOSSES, 10, 1256, 'Web Breaker', 'Defeat the Cinder Matron in the Firepit.', 0),
    (5126, BOSSES, 10, 2132, 'Furnace Cooled', 'Defeat the Forgewarden in the Firepit.', 0),
    (5127, BOSSES, 10, 1648, 'Champion of the Pit', 'Defeat the Firepit Champion.', 0),
    (5128, BOSSES, 25, 3820, "Broodmother's End", 'Defeat Onyxia, the Broodmother of the Firepit.', 0),
    (5129, BOSSES, 50, 3849, 'Lord of the Firepit', 'Defeat all nine of the Firepit\'s major bosses.', 0),
    (5130, BOSSES, 25, 3582, 'Ladder Climber',
     'Defeat every one of the Firepit\'s thirteen ladder bosses, from Gorosh the Dervish to Emperor Dagran '
     'Thaurissan.', 0),
    (5131, BOSSES, 10, 1784, 'With Time to Spare',
     'Defeat a major boss of the Firepit with at least 3 minutes left on the Carnage clock.', 0),
    (5132, BOSSES, 10, 58, 'Down to the Wire',
     'Defeat a major boss of the Firepit with 10 seconds or less left on the Carnage clock.', 0),
    (5133, BOSSES, 10, 1514, 'Walking on Eggshells',
     'Defeat Onyxia in the Firepit without anyone stepping on one of her eggs.', 0),
    (5134, BOSSES, 25, 2328, 'Holding Your Breath',
     'Defeat Onyxia in the Firepit without anyone being caught in a Deep Breath.', 0),
    (5135, BOSSES, 50, 1699, 'Dragonslayer', 'Defeat Onyxia in the Firepit alone.', 0),
    (5136, BOSSES, 25, 278, 'The Crowd Goes Wild', 'Defeat three major bosses of the Firepit in one run.', 0),
    # Feats of the pit: in a run.
    (5137, FEATS, 10, 281, 'Untouchable', 'Clear wave 25 of the Firepit without any Hero falling in the run.', 0),
    (5138, FEATS, 10, 121, 'Not Today', 'Be brought back from death three times in one Firepit run.', 0),
    (5139, FEATS, 10, 1755, 'Pressure Cooker', 'Clear a wave of the Firepit with its Pressure at its peak.', 0),
    (5140, FEATS, 10, 2993, 'Spoils of War', 'Earn five pieces of spoils in one Firepit run.', 0),
    (5141, FEATS, 10, 134, 'Last One Standing',
     'Clear a wave of the Firepit as the last Hero standing of a group of three or more.', 0),
    (5142, FEATS, 10, 1536, 'Whelp Wrangler', 'Defeat 10 Onyxian Whelps in one Firepit run.', 0),
    (5143, FEATS, 10, 1762, 'Damage Dealer', 'Deal 10,000,000 damage in one Firepit run.', 0),
    (5144, FEATS, 10, 242, 'Healing Hands', 'Heal 5,000,000 health in one Firepit run.', 0),
    (5145, FEATS, 10, 276, 'Unbreakable', 'Take 5,000,000 damage in one Firepit run without falling.', 0),
    # Feats of the pit: over all your runs.
    (5146, FEATS, 10, 3602, 'Regular', 'Finish 10 runs of the Firepit.', 0),
    (5147, FEATS, 25, 4127, 'Veteran of the Pit', 'Finish 50 runs of the Firepit.', 0),
    (5148, FEATS, 10, 3372, 'A Thousand Fallen', 'Land the killing blow on 1,000 enemies in the Firepit.', 0),
    (5149, FEATS, 25, 3139, 'Ten Thousand Fallen', 'Land the killing blow on 10,000 enemies in the Firepit.', 0),
    (5150, FEATS, 10, 3442, 'Bossbreaker', 'Defeat 25 bosses in the Firepit.', 0),
    (5151, FEATS, 25, 45, 'Boss Hunter', 'Defeat 100 bosses in the Firepit.', 0),
    # The pit's crowns: one run each.
    (5152, FEATS, 50, 3819, 'Blazing Vanquisher',
     'Land 100,000 killing blows and deal 1,000,000,000 damage in one Firepit run.', 0),
    (5153, FEATS, 50, 192, 'Flamewreath',
     'With at least 5 Heroes, clear waves 1 to 130 of the Firepit in one run without a single Hero falling.', 0),
    (5154, FEATS, 50, 2127, 'A Hundred Thousand Fallen',
     'Land the killing blow on 100,000 enemies in the Firepit.', 0),
    # The pit's legends: the hardest it asks.
    (5155, FEATS, 50, 1920, 'Blink of an Ember',
     'Clear wave 100 of the Firepit, Kill Your Hundred, within 60 seconds of its start.', 0),
    (5156, FEATS, 50, 3601, 'The Undying',
     'Clear waves 1 to 100 of the Firepit in one run alone, without falling once.', 0),
    (5157, FEATS, 50, 3849, 'Sixfold Crown', 'Defeat six major bosses of the Firepit in one run.', 0),
    (5158, WAVES, 50, 2128, 'Two Hundred Waves', 'Clear wave 200 of the Firepit.', 0),
    (5159, FEATS, 50, 1784, 'Wildfire Run',
     'Clear wave 50 of the Firepit within 20 minutes of starting the run at wave 1.', 0),
    (5160, FEATS, 50, 3372, 'A Million Fallen', 'Land the killing blow on 1,000,000 enemies in the Firepit.', 0),
    (5161, BOSSES, 25, 2132, 'Perfect Forge',
     'Defeat the Forgewarden in the Firepit without anyone being struck by a Rune Blast or an Overload beam.', 0),
    (5162, BOSSES, 25, 4159, 'The Bone Tempest', 'Defeat Lord Marrowgar in the Firepit Depths.', 0),
    (5163, BOSSES, 25, 3913, 'BONEEEEESTO- Well that was awkward',
     'Defeat Lord Marrowgar in the Firepit Depths within 4 minutes of the pull.', 0),
    (5164, BOSSES, 25, 97, 'The Unclean', 'Defeat Heigan the Unclean in the Firepit Depths.', 0),
    (5165, BOSSES, 25, 1737, 'Across Six, Back to One',
     'Defeat Heigan the Unclean in the Firepit Depths without anyone being caught by an Eruption.', 0),
    (5166, BOSSES, 25, 3855, 'The Furnace Master', 'Defeat Ignis the Furnace Master in the Firepit Depths.', 0),
    (5167, BOSSES, 25, 3998, 'Shattered',
     'Shatter two Iron Constructs within 5 seconds of each other, then defeat Ignis the Furnace Master in the '
     'Firepit Depths.', 0),
    (5168, BOSSES, 25, 1784, "Stokin' the Furnace",
     'Defeat Ignis the Furnace Master in the Firepit Depths within 4 minutes of the pull.', 0),
    # The realm's firsts (Feats of Strength): one Hero each (a kill's: the whole group in the moment).
    (5200, FEATS_OF_STRENGTH, 0, 3273, 'Realm First! Level 60', 'First Hero on the realm to reach level 60.',
     REALM_FIRST_REACH),
    (5201, FEATS_OF_STRENGTH, 0, 1137, 'Realm First! Firepit Wave 50',
     'First on the realm to clear wave 50 of the Firepit.', REALM_FIRST_REACH),
    (5202, FEATS_OF_STRENGTH, 0, 3819, 'Realm First! Firepit Wave 100',
     'First on the realm to clear wave 100 of the Firepit.', REALM_FIRST_REACH),
    (5203, FEATS_OF_STRENGTH, 0, 2128, 'Realm First! Firepit Wave 150',
     'First on the realm to clear wave 150 of the Firepit.', REALM_FIRST_REACH),
    (5204, FEATS_OF_STRENGTH, 0, 37, 'Realm First! Lone Flame',
     'First on the realm to clear wave 50 of the Firepit alone.', REALM_FIRST_REACH),
    (5205, FEATS_OF_STRENGTH, 0, 3820, 'Realm First! Broodmother of the Firepit',
     'Participated in the realm first defeat of Onyxia in the Firepit.', REALM_FIRST_KILL),
    (5206, FEATS_OF_STRENGTH, 0, 3849, 'Realm First! Lord of the Firepit',
     'First on the realm to defeat all nine of the Firepit\'s major bosses.', REALM_FIRST_REACH),
]

# Titles: (CharTitles id, its bit (the player's known titles), name (%s: the Hero's), the achievement granting it).
# After the client's own (ids to 177, bits to 142; at most 191 bits).
TITLES = [
    (178, 143, 'Firepit Challenger %s', 5104),
    (179, 144, '%s the Unburnt', 5107),
    (180, 145, '%s of the Firepit', 5109),
    (181, 146, 'Pitlord %s', 5111),
    (182, 147, '%s of the Depths', 5114),
    (183, 148, '%s, Lord of the Arena', 5129),
    (184, 149, "%s, Onyxia's Bane", 5128),
    (185, 150, '%s the Queen-Slayer', 5135),
    (186, 151, 'Blazing Vanquisher %s', 5152),
    (187, 152, '%s the Firestorm', 5155),
    (188, 153, '%s the Undying', 5156),
    (189, 154, '%s, Inferno Incarnate', 5158),
    (190, 155, '%s the Endless', 5160),
]
# Cosmetic spells (src/cosmetics.cpp) and mounts, by the achievement granting each.
COSMETICS = {5110: 'Emberglow', 5113: 'Frostfire Glow', 5154: 'Ember Footprints', 5151: 'Searing Glow',
             5153: 'Flamewreath', 5155: 'Phoenix Wings', 5156: 'Molten Wings', 5157: 'Ashen Wings',
             5158: 'Wings of the Inferno', 5159: 'Cinderstorm', 5161: 'Runeforged Glow',
             5163: 'Scorched Frostblood Vanquisher'}


def reward_text(aid):
    """The achievement window's reward line (a title, a cosmetic, or both)."""
    title = next((name.replace('%s', '<Name>') for _, _, name, achievement in TITLES if achievement == aid), None)
    if title and aid in COSMETICS:
        return f'Reward: {COSMETICS[aid]} and the title {title}'
    if title:
        return 'Title Reward: ' + title
    return f'Reward: {COSMETICS[aid]}' if aid in COSMETICS else ''


def lang(dbc, text):
    """A localized string's columns: enUS, the other locales empty, the mask."""
    return [dbc.add_string(text)] + [0] * (LOCALES - 1) + [ENUS_MASK]


def build(source, out):
    categories = Dbc(source / 'Achievement_Category.dbc', CATEGORY_FIELDS)
    for cid, parent, name, order in CATEGORIES:
        categories.rows[cid] = tuple([cid, parent & 0xFFFFFFFF] + lang(categories, name) + [order])
    achievements = Dbc(source / 'Achievement.dbc', ACHIEVEMENT_FIELDS)
    order = {}
    for aid, category, points, icon, name, description, flags in ACHIEVEMENTS:
        if aid in achievements.rows:
            raise ValueError(f'achievement {aid} is the client\'s own')
        order[category] = order.get(category, 0) + 1
        row = ([aid, 0xFFFFFFFF, 0xFFFFFFFF, 0] + lang(achievements, name) + lang(achievements, description)
               + [category, points, order[category], flags, icon] + lang(achievements, reward_text(aid)) + [0, 0])
        assert len(row) == ACHIEVEMENT_FIELDS
        achievements.rows[aid] = tuple(row)
    titles = Dbc(source / 'CharTitles.dbc', TITLE_FIELDS)
    bits = {row[-1] for row in titles.rows.values()}
    for tid, bit, name, _ in TITLES:
        if tid in titles.rows or bit in bits or bit >= 192:
            raise ValueError(f'title {tid} (bit {bit}) is taken')
        row = [tid, 0] + lang(titles, name) + lang(titles, name) + [bit]      # the same for her
        assert len(row) == TITLE_FIELDS
        titles.rows[tid] = tuple(row)
    out.mkdir(parents=True, exist_ok=True)
    categories.save(out / 'Achievement_Category.dbc')
    achievements.save(out / 'Achievement.dbc')
    titles.save(out / 'CharTitles.dbc')


def sql():
    def text(value):
        return "'" + value.replace("'", "''") + "'"
    lines = []
    order = {}
    for aid, category, points, icon, name, _, flags in ACHIEVEMENTS:
        order[category] = order.get(category, 0) + 1
        lines.append(f'({aid}, -1, -1, 0, {text(name)}, {category}, {points}, {order[category]}, {flags}, {icon}, '
                     '0, 0)')
    first, last = ACHIEVEMENTS[0][0], ACHIEVEMENTS[-1][0]
    titles = [f'({tid}, 0, {text(name)}, {ENUS_MASK}, {text(name)}, {ENUS_MASK}, {bit})'
              for tid, bit, name, _ in TITLES]
    return ('-- Emberforge\'s achievements (client-patch/patch_achievements.py writes this file, and the client\'s '
            'tables):\n-- the Firepit\'s and the realm\'s firsts. The server grants them from code '
            '(src/firepit_achievements.cpp).\n'
            f'DELETE FROM `achievement_dbc` WHERE `ID` BETWEEN {first} AND {last};\n'
            'INSERT INTO `achievement_dbc` (`ID`, `Faction`, `Instance_Id`, `Supercedes`, `Title_Lang_enUS`, '
            '`Category`, `Points`,\n    `Ui_Order`, `Flags`, `IconID`, `Minimum_Criteria`, `Shares_Criteria`) '
            'VALUES\n' + ',\n'.join(lines) + ';\n\n'
            '-- The titles some of them grant (src/firepit_achievements.cpp gives them).\n'
            f'DELETE FROM `chartitles_dbc` WHERE `ID` BETWEEN {TITLES[0][0]} AND {TITLES[-1][0]};\n'
            'INSERT INTO `chartitles_dbc` (`ID`, `Condition_ID`, `Name_Lang_enUS`, `Name_Lang_Mask`, '
            '`Name1_Lang_enUS`, `Name1_Lang_Mask`, `Mask_ID`) VALUES\n' + ',\n'.join(titles) + ';\n')


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(Path(sys.argv[1]), Path(sys.argv[2]))
    SQL.write_text(sql())


if __name__ == '__main__':
    main()
