#!/usr/bin/env python3
"""Every hair style of a race with an HD model shows its one exported hair (CharHairGeosets.dbc).

The HD models (models/character_gltf_to_m2.py, models/characters_hd/) hold one hair mesh, on geoset HAIR_GEOSET:
drawn as each style's geoset as well (one submesh each over the same triangles), it crashed the client. Until the
exports hold every style's own hair, each style of the race turns on that geoset. Client only: the server does not
read this file.

Usage: python3 patch_characters.py <dir with original DBCs> <output dir>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'models'))

from character_gltf_to_m2 import HAIR_GEOSET  # noqa: E402
from patch_items import Dbc  # noqa: E402

HAIR_FIELDS = 6                     # ID, Race, Sex, Variation (the style), Geoset, ShowScalp
# (race id, sex): the races and sexes with an HD model (build_patch.py's HD_CHARACTERS)
HD_RACES = [(10, 0), (10, 1)]


def patch(source, out):
    hair = Dbc(source / 'CharHairGeosets.dbc', HAIR_FIELDS)
    changed = 0
    for key, row in list(hair.rows.items()):
        if (row[1], row[2]) in HD_RACES and row[4]:
            hair.rows[key] = row[:4] + (HAIR_GEOSET,) + row[5:]
            changed += 1
    out.mkdir(parents=True, exist_ok=True)
    hair.save(out / 'CharHairGeosets.dbc')
    return changed


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    changed = patch(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f'Wrote CharHairGeosets.dbc ({changed} hair styles on the HD hair)')


if __name__ == '__main__':
    main()
