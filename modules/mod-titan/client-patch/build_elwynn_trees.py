#!/usr/bin/env python3
"""Build the Elwynn HD trees test patch: dist/patch-7.MPQ (copied by hand into the client's Data\\ folder).

The 12 refined Elwynn tree models (models/elwynn_trees_hd/, glTF with 2048 px textures) converted to 3.3.5a M2s by
models/doodad_gltf_to_m2.py, written over Blizzard's own models at World\\Azeroth\\Elwynn\\PassiveDoodads\\Trees\\
(every placed Elwynn tree then shows the new one), their textures at Trees\\HD\\ (1024 px DXT, one file each
however many trees use it). Each keeps its original's trunk collision (models/elwynn_trees_hd/collision.json,
read from the client's models once with mpq_fetch.py), so players and the server's vmaps bump into the same trunks
as before.

Kept apart from build_patch.py on purpose: a test. publish-client.ps1 does not upload patch-7, so it reaches no
player until it is moved into patch-6 (MODELS in build_patch.py) once approved. To try it: copy dist/patch-7.MPQ
to <WoW>\\Data\\ and restart the game; to go back, delete it. The trees do not sway (the glTF's bone animation is
left out).

usage: python3 build_elwynn_trees.py
"""

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'models'))

import doodad_gltf_to_m2  # noqa: E402
import make_mpq  # noqa: E402

SOURCE = HERE / 'models' / 'elwynn_trees_hd'
TREES = 'World\\Azeroth\\Elwynn\\PassiveDoodads\\Trees'
# (glTF, Blizzard's model name, its folder under TREES)
MODELS = [
    ('canopylesstree01.gltf', 'CanopylessTree01', ''),
    ('canopylesstree02.gltf', 'CanopylessTree02', ''),
    ('canopylesstree03.gltf', 'CanopylessTree03', ''),
    ('canopylesstree04.gltf', 'CanopylessTree04', ''),
    ('elwynnfirtree01.gltf', 'ElwynnFirTree01', ''),
    ('elwynntree01/elwynnpine01.gltf', 'ElwynnPine01', 'ElwynnTree01'),
    ('elwynntree01/elwynnpine02.gltf', 'ElwynnPine02', 'ElwynnTree01'),
    ('elwynntreecanopy01.gltf', 'ElwynnTreeCanopy01', ''),
    ('elwynntreecanopy02.gltf', 'ElwynnTreeCanopy02', ''),
    ('elwynntreecanopy03.gltf', 'ElwynnTreeCanopy03', ''),
    ('elwynntreecanopy04.gltf', 'ElwynnTreeCanopy04', ''),
    ('elwynntreemid01.gltf', 'ElwynnTreeMid01', ''),
]


def main():
    collisions = json.loads((SOURCE / 'collision.json').read_text())
    entries, seen = [], set()
    with tempfile.TemporaryDirectory() as tmp:
        for gltf, name, folder in MODELS:
            client_dir = TREES + ('\\' + folder if folder else '')
            for path, data in doodad_gltf_to_m2.convert(SOURCE / gltf, client_dir, name, Path(tmp) / name,
                                                        collisions[name.lower()], texture_dir=TREES + '\\HD'):
                if path not in seen:            # a texture several trees share goes in once
                    seen.add(path)
                    entries.append((path, data))
    out = HERE / 'dist' / 'patch-7.MPQ'
    data = make_mpq.build(entries)
    if not out.exists() or out.read_bytes() != data:
        out.write_bytes(data)
    print(f'Wrote {out}: {len(entries)} files, {len(data):,} bytes')


if __name__ == '__main__':
    main()
