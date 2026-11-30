#!/usr/bin/env python3
"""Point the races with an HD model at it (CreatureModelData.dbc), every hair style and facial hair of theirs at the
one exported (CharHairGeosets.dbc, CharacterFacialHairStyles.dbc), and their skins at retail's (CharSections.dbc: the
old ones were paler than the HD head). Client only: the server reads the paths and geosets of none of them (its
CharSections checks the choices, which do not change).

- The HD models (models/character_gltf_to_m2.py, models/characters_hd/) go in the patch at paths of their own
  (Character\\<Race>\\<Sex>\\HD\\<Race><Sex>HD.m2, build_patch.py): a model at Blizzard's own path
  (Character\\BloodElf\\Male\\BloodElfMale.m2) never won over Blizzard's patches in Data\\ (patch.MPQ to patch-3.MPQ
  outrank patch-enUS-4.MPQ for it: the game kept the old model). Every CreatureModelData row naming the race's model
  (the players' displays, ChrRaces, and the race's NPCs) names the HD one instead.
- An HD model holds one hair mesh, on geoset HAIR_GEOSET (drawn as each style's geoset as well, one submesh each
  over the same triangles, it crashed the client). Until the exports hold every style's own hair, each style of the
  race turns on that geoset. Facial hair likewise (a Dwarf's beard, a Draenei's tendrils): each style turns on
  geoset FACIAL_GEOSET of all three facial groups (102, 202, 302), whichever group the exported piece is in.

Runs after patch_creatures.py (it reads that script's CreatureModelData.dbc from the output folder).
Usage: python3 patch_characters.py <dir with original DBCs> <output dir>
"""

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'models'))

from character_gltf_to_m2 import FACIAL_GEOSET, HAIR_GEOSET  # noqa: E402
from patch_items import Dbc  # noqa: E402

HAIR_FIELDS = 6                     # ID, Race, Sex, Variation (the style), Geoset, ShowScalp
MODEL_FIELDS = 28                   # CreatureModelData: ID, Flags, ModelName, ...
# (race id, race folder, sex): the races and sexes with an HD model (build_patch.py's HD_CHARACTERS)
HD_CHARACTERS = [(10, 'BloodElf', 0), (10, 'BloodElf', 1), (11, 'Draenei', 0), (11, 'Draenei', 1), (3, 'Dwarf', 0),
                 (3, 'Dwarf', 1), (7, 'Gnome', 1), (1, 'Human', 0), (1, 'Human', 1), (4, 'NightElf', 0),
                 (4, 'NightElf', 1), (2, 'Orc', 0), (2, 'Orc', 1), (5, 'Scourge', 0), (5, 'Scourge', 1), (6, 'Tauren', 0),
                 (6, 'Tauren', 1), (7, 'Gnome', 0), (8, 'Troll', 0), (8, 'Troll', 1)]
SECTION_FIELDS = 10                 # CharSections: ID, Race, Sex, Section (0 skin), Texture[3], Flags, Variation, Color
FACIAL_FIELDS = 8                   # CharacterFacialHairStyles: Race, Sex, Variation, Geoset[5] (the first 3: groups)


def model_paths(folder, sex):
    gender = 'Male' if sex == 0 else 'Female'
    return (f'Character\\{folder}\\{gender}\\{folder}{gender}.mdx',
            f'Character\\{folder}\\{gender}\\HD\\{folder}{gender}HD.mdx')


def patch(source, out):
    out.mkdir(parents=True, exist_ok=True)
    models_path = out / 'CreatureModelData.dbc'
    models = Dbc(models_path if models_path.exists() else source / 'CreatureModelData.dbc', MODEL_FIELDS)
    moved = 0
    for _, folder, sex in HD_CHARACTERS:
        old, new = model_paths(folder, sex)
        for key, row in list(models.rows.items()):
            name = models.strings[row[2]:models.strings.index(b'\0', row[2])].decode()
            if name.lower() == old.lower():
                models.rows[key] = row[:2] + (models.add_string(new),) + row[3:]
                moved += 1
    models.save(models_path)

    # The body's skin: retail's (models/character_gltf_to_m2.py: <Race><Sex>Skin.blp), every skin color (the old
    # ones were paler than the HD head)
    sections = Dbc(source / 'CharSections.dbc', SECTION_FIELDS)
    skins = 0
    for race, folder, sex in HD_CHARACTERS:
        gender = 'Male' if sex == 0 else 'Female'
        skin = sections.add_string(f'Character\\{folder}\\{gender}\\HD\\{folder}{gender}Skin.blp')
        for key, row in list(sections.rows.items()):
            if row[1] == race and row[2] == sex and row[3] == 0:
                sections.rows[key] = row[:4] + (skin,) + row[5:]
                skins += 1
    sections.save(out / 'CharSections.dbc')

    hair = Dbc(source / 'CharHairGeosets.dbc', HAIR_FIELDS)
    styles = 0
    races = {(race, sex) for race, _, sex in HD_CHARACTERS}
    for key, row in list(hair.rows.items()):
        if (row[1], row[2]) in races and row[4]:
            hair.rows[key] = row[:4] + (HAIR_GEOSET,) + row[5:]
            styles += 1
    hair.save(out / 'CharHairGeosets.dbc')

    # CharacterFacialHairStyles has no ID column: rows are written back in file order
    data = (source / 'CharacterFacialHairStyles.dbc').read_bytes()
    count = struct.unpack_from('<I', data, 4)[0]
    rows = [list(struct.unpack_from(f'<{FACIAL_FIELDS}I', data, 20 + 4 * FACIAL_FIELDS * i)) for i in range(count)]
    facial = 0
    for row in rows:
        if (row[0], row[1]) in races:
            row[3:6] = [FACIAL_GEOSET] * 3
            facial += 1
    body = b''.join(struct.pack(f'<{FACIAL_FIELDS}I', *row) for row in rows)
    (out / 'CharacterFacialHairStyles.dbc').write_bytes(data[:20] + body + data[20 + len(body):])
    return moved, styles, facial, skins


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    moved, styles, facial, skins = patch(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f'Wrote CreatureModelData.dbc ({moved} models on their HD files), CharHairGeosets.dbc ({styles} hair '
          f'styles), CharacterFacialHairStyles.dbc ({facial} facial hair styles) and CharSections.dbc ({skins} skins) '
          'on the HD ones')


if __name__ == '__main__':
    main()
