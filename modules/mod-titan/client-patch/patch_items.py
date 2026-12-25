#!/usr/bin/env python3
"""Add Emberforge's custom items to the client's Item.dbc and ItemDisplayInfo.dbc (WoW 3.3.5a), and the Emberspark
token's prices (ItemExtendedCost.dbc) and Currency tab entry (CurrencyTypes.dbc).

Without a row in Item.dbc the client shows a custom item with a red "?" icon. Each row mirrors
the item's `item_template` values (see data/sql/db-world/). Items with their own model also need
an ItemDisplayInfo row naming the model, its texture and the inventory icon.

Usage: python3 patch_items.py <dir with original DBCs> <output dir>
"""

import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'models'))
import progenitor_set  # noqa: E402

# (entry, class, subclass, SoundOverrideSubclass, Material, displayid, InventoryType, sheath)
ITEMS = [
    (910001, 0, 8, -1, 1, 6689, 0, 0),     # Titan Soul of Rested Experience
    (910002, 2, 7, -1, 1, 90001, 13, 1),   # Veridus (one-handed sword)
    (910003, 0, 8, -1, 1, 1103, 0, 0),     # Titan Tome of Randomization (book, like Blizzard's tomes)
    (910004, 0, 8, -1, 1, 1103, 0, 0),     # Titan Tome of Selection
    (910005, 15, 0, -1, 1, 12644, 0, 0),   # Smoldering Adventurer's Cache (a box, INV_Box_02)
    (910010, 15, 0, -1, 1, 31755, 0, 0),   # Skill Card Pack (a tarot stack)
    (910011, 15, 0, -1, 1, 44704, 0, 0),   # Talent Card Pack (the Furies card)
    (910012, 15, 0, -1, 1, 56181, 0, 0),   # Golden Skill Card Pack (the Greatness card)
    (910013, 15, 0, -1, 1, 56264, 0, 0),   # Golden Talent Card Pack (the Lords card)
    (910020, 1, 0, -1, 7, 34796, 18, 0),   # Emberforged Satchel (a 30-slot bag, the Glacial Bag's look)
    (910021, 15, 0, -1, 1, 9515, 0, 0),    # Prestige Gear Cache (an ornate box)
    (910030, 15, 5, -1, 4, 59462, 0, 0),   # Reins of the Swift Phantom Stalker (the Swift Spectral Tiger's reins)
    (910034, 15, 5, -1, 4, 90005, 0, 0),   # Reins of the Zereth Overseer (its own icon)
    (910040, 0, 8, -1, 4, 12931, 0, 0),    # Seraph Wings (teaches its spell: Spell_Holy_DivineIntervention's icon)
    (910041, 0, 8, -1, 4, 12931, 0, 0),    # Violet Seraph Wings
    (910042, 0, 8, -1, 4, 12931, 0, 0),    # Crimson Seraph Wings
    (910043, 0, 8, -1, 4, 12931, 0, 0),    # Blazing Champion's Wings (the Firepit's wave 105)
    (910044, 0, 8, -1, 4, 12931, 0, 0),    # Wings of the Elysian
    (910050, 10, 0, -1, -1, 90003, 0, 0),  # Emberspark (the account's balance as a currency token)
    (910060, 0, 8, -1, 1, 90004, 0, 0),    # Runic Enhancement Unlearning Scroll
]

# The Keeper of the Ember's prices in Emberspark (titan_emberspark_token.sql, npc_vendor in titan_prestige.sql):
# (id, token item, count)
EXTENDED_COSTS = [(3901, 910050, 500), (3902, 910050, 5000), (3903, 910050, 7500)]
# The Currency tab: (id, item, category (1 Miscellaneous), bit index), as titan_emberspark_token.sql
CURRENCIES = [(901, 910050, 1, 40)]
EXTENDED_COST_FIELDS = 16   # ID, honor, arena, bracket, ItemID[5], ItemCount[5], arena rating, purchase group
CURRENCY_FIELDS = 4

# Custom displays: (id, model file, model texture, inventory icon, item group sound, helmet geoset visibility)
# The model lives in Item\ObjectComponents\Weapon\ (weapons) or Head\ (helms: the client adds the race's suffix,
# _DwM...), the icon in Interface\Icons\.
DISPLAYS = [
    (90001, 'Sword_1H_Veridus.mdx', 'Sword_1H_Veridus', 'INV_Sword_1H_Veridus', 8, 0),
    # The Keeper of the Ember's top hat (a dwarf male's only: Helm_Cloth_EFTopHat_DwM). Visibility 249, a cloth hat's:
    # the hair goes, the beard stays.
    (90002, 'Helm_Cloth_EFTopHat.mdx', 'Helm_Cloth_EFTopHat_DwM', 'INV_Helmet_33', 0, 249),
    (90003, '', '', 'INV_Emberforge_Emberspark', 0, 0),     # the Emberspark token: an icon only
    (90004, '', '', 'INV_Emberforge_RuneUnlearningScroll', 0, 0),   # the Runic Enhancement Unlearning Scroll
    (90005, '', '', 'INV_Emberforge_ZerethOverseer', 0, 0),     # Reins of the Zereth Overseer: an icon only
]

ITEM_FIELDS = 8
DISPLAY_FIELDS = 25
ITEM_SET_FIELDS = 53     # ID, Name_Lang[16] + mask, ItemID[17], SetSpellID[8], SetThreshold[8], skill, rank
LANG_MASK = 16712190


class Dbc:
    def __init__(self, path, fields):
        data = Path(path).read_bytes()
        magic, count, n_fields, record_size, string_size = struct.unpack_from('<4s4I', data)
        if magic != b'WDBC' or n_fields != fields or record_size != fields * 4:
            raise ValueError(f'{path}: unexpected layout ({n_fields} fields / {record_size} bytes). '
                             'Is this a 3.3.5a file?')
        self.fields = fields
        self.rows = {}
        for i in range(count):
            row = struct.unpack_from(f'<{fields}I', data, 20 + i * record_size)
            self.rows[row[0]] = row
        start = 20 + count * record_size
        self.strings = bytearray(data[start:start + string_size])

    def add_string(self, text):
        if not text:
            return 0
        encoded = text.encode('utf-8') + b'\0'
        found = self.strings.find(b'\0' + encoded)
        if found != -1:
            return found + 1
        offset = len(self.strings)
        self.strings += encoded
        return offset

    def save(self, path):
        body = b''.join(struct.pack(f'<{self.fields}I', *self.rows[key]) for key in sorted(self.rows))
        header = struct.pack('<4s4I', b'WDBC', len(self.rows), self.fields, self.fields * 4, len(self.strings))
        Path(path).write_bytes(header + body + self.strings)


def item_subclasses(source, out):
    """ItemSubClass.dbc: the plurals (VerboseName, enUS, field 27) the client lists in a spell's requirement, by
    subclass ("Requires Daggers"). A dagger ability takes a fist weapon too, in the main hand (patch_spells.py
    dagger_or_fist; hero_resources.cpp, titan_main_hand_daggers): Fist Weapons "Fist Weapon", Daggers "Dagger in
    Main Hand", so it reads "Requires Fist Weapon, Dagger in Main Hand". Its rows have no id of their own (class,
    subclass): read as is."""
    data = bytearray((source / 'ItemSubClass.dbc').read_bytes())
    magic, count, fields, size, string_size = struct.unpack_from('<4s4I', data)
    if magic != b'WDBC' or fields != 44 or size != 176:
        raise ValueError('ItemSubClass.dbc: unexpected layout. Is this a 3.3.5a file?')
    strings = bytearray(data[20 + count * size:])
    names = {15: 'Dagger in Main Hand', 13: 'Fist Weapon'}     # Weapon: Dagger, Fist Weapon
    offsets = {}
    for subclass, name in names.items():
        offsets[subclass] = len(strings)
        strings += name.encode() + b'\0'
    rows = bytearray(data[20:20 + count * size])
    for i in range(count):
        item_class, subclass = struct.unpack_from('<2I', rows, i * size)
        if item_class == 2 and subclass in offsets:
            struct.pack_into('<I', rows, i * size + 27 * 4, offsets[subclass])
    header = struct.pack('<4s4I', b'WDBC', count, fields, size, len(strings))
    (out / 'ItemSubClass.dbc').write_bytes(header + rows + strings)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)

    # The Smoldering Adventurer's Cache's Leveling Scaled pool (tools/scaling/scaled_gear.py)
    scaled = [tuple(row) for row in json.loads((HERE / 'scaled_gear.json').read_text())['items']]
    # Dungeon Scaled gear (tools/scaling/dungeon_gear.py): each dungeon item's copies for levels 1-60, made by the
    # server at start-up, look as the item does.
    dungeon = json.loads((HERE / 'dungeon_gear.json').read_text())
    for _, index, *look in dungeon['items']:
        for level in range(1, dungeon['levels'] + 1):
            scaled.append((dungeon['first'] + index * dungeon['levels'] + level - 1, *look))
        # Level 60's own copies (normal at item level 95, a heroic boss's at 120): cap_kinds an item.
        for kind in range(dungeon.get('cap_kinds', 0)):
            scaled.append((dungeon['cap_first'] + index * dungeon['cap_kinds'] + kind, *look))
        # The heroic copy's upgrades, ranks 1-8 (src/heroic_upgrades.cpp).
        for rank in range(dungeon.get('upgrade_ranks', 0)):
            scaled.append((dungeon['upgrade_first'] + index * dungeon['upgrade_ranks'] + rank, *look))
    # The dungeons' BoEs: each one's copies from its first level (an uncommon's every green_step levels, others every
    # level), made by the server at start-up, look as the item does.
    for _, index, first, *look in dungeon.get('boes', []):
        step = dungeon['green_step'] if first > 1 else 1
        for level in range(first, dungeon['levels'] + 1, step):
            scaled.append((dungeon['boe_first'] + index * dungeon['levels'] + level - 1, *look))
    # Fireforged gear, the Firepit's spoils (tools/scaling/firepit_gear.py): its templates, Titanforged's too.
    firepit = json.loads((HERE / 'firepit_gear.json').read_text())
    scaled += [tuple(row) for row in firepit['items']]
    # Its second version's blocks: count templates from first (each tier's socket layouts, the server making all
    # but layout 0 at start-up) that all look alike.
    for first, count, *look in firepit['blocks']:
        scaled += [(first + i, *look) for i in range(count)]
    # The Progenitor's Guise (progenitor_set.py): leather (material 8; the cloak cloth, 7), each piece its colour's
    # display.
    progenitor = [(progenitor_set.item_id(colour, slot), 4, 1 if slot == 'back' else 2, -1, 7 if slot == 'back' else 8,
                   progenitor_set.display_id(colour, slot), inventory, 0)
                  for colour in progenitor_set.COLOURS for slot, _, inventory, _ in progenitor_set.SLOTS]
    scaled += progenitor
    items = Dbc(source / 'Item.dbc', ITEM_FIELDS)
    for row in ITEMS + scaled:
        items.rows[row[0]] = tuple(v & 0xFFFFFFFF for v in row)
    items.save(out / 'Item.dbc')
    print(f'Wrote {out / "Item.dbc"} ({len(ITEMS) + len(scaled)} custom items)')

    # Firepit Tier II's tier sets (tools/scaling/firepit_gear.py): the set's name, its pieces (the tooltip lists them)
    # and its 2, 4 and 6 piece bonuses' spells (patch_tier_sets.py).
    sets = Dbc(source / 'ItemSet.dbc', ITEM_SET_FIELDS)
    tier_sets = firepit['sets']
    for set_id, name, pieces, spells, thresholds in tier_sets:
        row = [0] * ITEM_SET_FIELDS
        row[0] = set_id
        row[1] = sets.add_string(name)              # Name_Lang enUS
        row[17] = LANG_MASK
        row[18:18 + len(pieces)] = pieces           # ItemID[17]
        row[35:35 + len(spells)] = spells           # SetSpellID[8]
        row[43:43 + len(thresholds)] = thresholds   # SetThreshold[8]
        sets.rows[set_id] = tuple(row)
    for index, colour in enumerate(progenitor_set.COLOURS):
        row = [0] * ITEM_SET_FIELDS
        row[0] = progenitor_set.ITEM_SET_FIRST + index
        row[1] = sets.add_string(f"{progenitor_set.SET_NAME} ({progenitor_set.DIFFICULTY[colour]})")
        row[17] = LANG_MASK
        row[18:18 + len(progenitor_set.SLOTS)] = [progenitor_set.item_id(colour, slot)
                                                  for slot, _, _, _ in progenitor_set.SLOTS]
        sets.rows[row[0]] = tuple(row)
    sets.save(out / 'ItemSet.dbc')
    print(f'Wrote {out / "ItemSet.dbc"} ({len(tier_sets)} tier sets)')

    displays = Dbc(source / 'ItemDisplayInfo.dbc', DISPLAY_FIELDS)
    for display_id, model, texture, icon, group_sound, helmet_vis in DISPLAYS:
        row = [0] * DISPLAY_FIELDS
        row[0] = display_id
        row[1] = displays.add_string(model)         # ModelName[0]
        row[3] = displays.add_string(texture)       # ModelTexture[0]
        row[5] = displays.add_string(icon)          # InventoryIcon[0]
        row[12] = group_sound                       # GroupSoundIndex
        row[13] = row[14] = helmet_vis              # HelmetGeosetVisID (male, female)
        displays.rows[display_id] = tuple(row)
    for display_id, fields in progenitor_set.displays():
        row = [0] * DISPLAY_FIELDS
        row[0] = display_id
        for field, value in fields.items():
            row[field] = displays.add_string(value) if isinstance(value, str) else value
        displays.rows[display_id] = tuple(row)
    displays.save(out / 'ItemDisplayInfo.dbc')
    print(f'Wrote {out / "ItemDisplayInfo.dbc"} ({len(DISPLAYS)} custom displays)')

    costs = Dbc(source / 'ItemExtendedCost.dbc', EXTENDED_COST_FIELDS)
    for cost_id, item, count in EXTENDED_COSTS:
        row = [0] * EXTENDED_COST_FIELDS
        row[0], row[4], row[9] = cost_id, item, count
        costs.rows[cost_id] = tuple(row)
    costs.save(out / 'ItemExtendedCost.dbc')
    currencies = Dbc(source / 'CurrencyTypes.dbc', CURRENCY_FIELDS)
    for row in CURRENCIES:
        currencies.rows[row[0]] = row
    currencies.save(out / 'CurrencyTypes.dbc')
    item_subclasses(source, out)
    vis = Dbc(source / 'HelmetGeosetVisData.dbc', 8)
    for row, copy in zip(progenitor_set.HELM_VIS, progenitor_set.HELM_VIS_FROM):
        fields = (row, *vis.rows[copy][1:5], -1, *vis.rows[copy][6:])         # field 5: ears, every race
        vis.rows[row] = tuple(v & 0xFFFFFFFF for v in fields)
    vis.save(out / 'HelmetGeosetVisData.dbc')
    print(f'Wrote ItemExtendedCost.dbc ({len(EXTENDED_COSTS)} prices) and CurrencyTypes.dbc (Emberspark)')


if __name__ == '__main__':
    main()
