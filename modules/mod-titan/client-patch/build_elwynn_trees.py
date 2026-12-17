#!/usr/bin/env python3
"""Build the Elwynn HD trees test patch: dist/patch-7.MPQ (copied by hand into the client's Data\\ folder).

From the "original models, HD textures" pack (models/elwynn_trees_hd/), two ways:

- The four canopy oaks (ElwynnTreeCanopy01-04): the pack's glTFs use their own 2048 px bark and leaf atlases
  (elwynntreecanopy_base02 / _leaves01, laid out unlike the client's), so they are converted to M2s by
  models/doodad_gltf_to_m2.py and written over Blizzard's at World\\Azeroth\\Elwynn\\PassiveDoodads\\Trees\\, their
  textures at Trees\\HD\\. Each keeps its original's trunk collision (models/elwynn_trees_hd/collision.json).
- Every other tree keeps Blizzard's model: its HD textures (models/elwynn_trees_hd/textures/, same layout as the
  originals, checked against them) are written over the original texture paths in TEXTURES. The pack's
  ElwynnTreeTallComp_01 and ElwynnTreeTallCanopy_New01 are not the client's textures (another layout), so those two
  stay Blizzard's: CanopylessTree01, ElwynnTreeMid01 and the fir's trunk keep their old bark and leaves.

None of these trees sways in 3.3.5a (one bone each), so converting the oaks loses nothing.

Kept apart from build_patch.py on purpose: a test. publish-client.ps1 does not upload patch-7, so it reaches no
player until it is moved into patch-6 (MODELS in build_patch.py) once approved. To try it: copy dist/patch-7.MPQ
to <WoW>\\Data\\ and restart the game; to go back, delete it.

usage: python3 build_elwynn_trees.py
"""

import json
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'models'))

import blp  # noqa: E402
import doodad_gltf_to_m2  # noqa: E402
import make_mpq  # noqa: E402

SOURCE = HERE / 'models' / 'elwynn_trees_hd'
TREES = 'World\\Azeroth\\Elwynn\\PassiveDoodads\\Trees'
MAX_TEXTURE = 1024
# (glTF, Blizzard's model name)
MODELS = [
    ('elwynntreecanopy01.gltf', 'ElwynnTreeCanopy01'),
    ('elwynntreecanopy02.gltf', 'ElwynnTreeCanopy02'),
    ('elwynntreecanopy03.gltf', 'ElwynnTreeCanopy03'),
    ('elwynntreecanopy04.gltf', 'ElwynnTreeCanopy04'),
]
# HD texture (textures/) -> the client texture it replaces, as Blizzard's models name it
TEXTURES = {
    'elwynntreefirtop.png': f'{TREES}\\ElwynnTreeFirTop.blp',
    'elwynntreetalltrunk.png': f'{TREES}\\ElwynnTreeTallTrunk.blp',
    'elwynntreetalltrunk_new01a.png': f'{TREES}\\ElwynnTreeTallTrunk_New01a.blp',
    'elwynntreetalltrunk_new02.png': f'{TREES}\\ElwynnTreeTallTrunk_New02.blp',
    'elwynntreetalltrunk_new02_red.png': f'{TREES}\\ElwynnTreeTallTrunk_New02_red.blp',
    'piinetree01.png': 'Dungeons\\TEXTURES\\BRIAN\\ABBEY\\PIINETREE01.BLP',
    'piinetree01_green.png': f'{TREES}\\ElwynnTree01\\PiineTree01_Green.blp',
}


def texture(path):
    """A DXT BLP of the PNG, shrunk (its shape kept) so its longer side is at most MAX_TEXTURE."""
    with Image.open(path) as image:
        image = image.convert('RGBA')
        scale = min(1.0, MAX_TEXTURE / max(image.size))
        if scale < 1:
            image = blp.resize_straight(image, tuple(int(side * scale) for side in image.size))
        return blp.encode_dxt(image)


def main():
    collisions = json.loads((SOURCE / 'collision.json').read_text())
    entries, seen = [], set()
    with tempfile.TemporaryDirectory() as tmp:
        for gltf, name in MODELS:
            for path, data in doodad_gltf_to_m2.convert(SOURCE / gltf, TREES, name, Path(tmp) / name,
                                                        collisions[name.lower()], max_texture=MAX_TEXTURE,
                                                        texture_dir=TREES + '\\HD'):
                if path not in seen:            # a texture several trees share goes in once
                    seen.add(path)
                    entries.append((path, data))
    for png, client_path in TEXTURES.items():
        entries.append((client_path, texture(SOURCE / 'textures' / png)))
    out = HERE / 'dist' / 'patch-7.MPQ'
    data = make_mpq.build(entries)
    if not out.exists() or out.read_bytes() != data:
        out.write_bytes(data)
    print(f'Wrote {out}: {len(entries)} files, {len(data):,} bytes')


if __name__ == '__main__':
    main()
