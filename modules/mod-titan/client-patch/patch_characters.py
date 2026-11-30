#!/usr/bin/env python3
"""Point the HD races' customization rows at their HD textures (CharSections.dbc), and let the client paint their NPCs
itself (CreatureDisplayInfoExtra.dbc).

The HD models (models/character_gltf_to_m2.py, files in models/characters_hd/) draw the head from the face regions
of the body texture, so whatever the client paints there must be the HD head:
- skin (section 0): the HD skin, which holds the body and the head;
- face (1): its face regions cut out (FaceLower, FaceUpper);
- facial hair (2) and the scalp (hair rows' second and third textures): nothing (they would paint the old face's
  layout over the head);
- hair (3): the HD hair texture (the hair and eyebrows);
- underwear (4): left as it is (it paints the body regions, which have not moved).
Until the exports hold every customization, each choice shows the exported look.

A humanoid NPC's baked skin (CreatureDisplayInfoExtra's BakeName) was painted in the old layout: an HD race's
rows lose it, and the client paints them from their skin, face, hair and items as it does a player.
Emberforge's own NPCs (patch_creatures.py's HUMANOIDS) keep theirs.

Runs after patch_creatures.py (it reads that script's CreatureDisplayInfoExtra.dbc from the output folder).
Usage: python3 patch_characters.py <dir with original DBCs> <output dir>
"""

import sys
from pathlib import Path

from patch_items import Dbc

SECTION_FIELDS = 10
EXTRA_FIELDS = 21
SKIN, FACE, FACIAL_HAIR, HAIR, UNDERWEAR = range(5)
# (race id, race folder, sex): the races with HD models
HD_CHARACTERS = [(10, 'BloodElf', 0), (10, 'BloodElf', 1)]
OWN_DISPLAYS = range(90000, 100000)                 # Emberforge's own displays: their bakes are ours


def textures(folder, sex):
    name = f'{folder}{"Male" if sex == 0 else "Female"}'
    hd = f'Character\\{folder}\\{"Male" if sex == 0 else "Female"}\\HD\\{name}'
    return {SKIN: (f'{hd}Skin.blp', '', ''), FACE: (f'{hd}FaceLower.blp', f'{hd}FaceUpper.blp', ''),
            FACIAL_HAIR: ('', '', ''), HAIR: (f'{hd}Hair.blp', '', '')}


def patch(source, out):
    sections = Dbc(source / 'CharSections.dbc', SECTION_FIELDS)
    changed = 0
    for race, folder, sex in HD_CHARACTERS:
        names = textures(folder, sex)
        for key, row in list(sections.rows.items()):
            if row[1] != race or row[2] != sex or row[3] not in names:
                continue
            row = list(row)
            row[4:7] = [sections.add_string(t) for t in names[row[3]]]
            sections.rows[key] = tuple(row)
            changed += 1
    out.mkdir(parents=True, exist_ok=True)
    sections.save(out / 'CharSections.dbc')

    extras_path = out / 'CreatureDisplayInfoExtra.dbc'
    extras = Dbc(extras_path if extras_path.exists() else source / 'CreatureDisplayInfoExtra.dbc', EXTRA_FIELDS)
    races = {(race, sex) for race, _, sex in HD_CHARACTERS}
    unbaked = 0
    for key, row in list(extras.rows.items()):
        if (row[1], row[2]) in races and row[20] and key not in OWN_DISPLAYS:
            extras.rows[key] = row[:20] + (0,)
            unbaked += 1
    extras.save(extras_path)
    return changed, unbaked


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    changed, unbaked = patch(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f'Wrote CharSections.dbc ({changed} rows on HD textures) and CreatureDisplayInfoExtra.dbc '
          f'({unbaked} NPC looks painted by the client)')


if __name__ == '__main__':
    main()
