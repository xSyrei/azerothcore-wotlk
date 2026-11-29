#!/usr/bin/env python3
"""Builds the HD graphics patch, dist/patch-enUS-6.MPQ: the HD liquids (make_liquids.py), the HD waterfalls
(make_waterfalls.py) and HD skies
(make_skies.py, when present). Its own archive, beside the gameplay patches (patch-enUS-4/5): rebuilt only when
these change.

Usage: python3 build_hd.py
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import make_liquids  # noqa: E402
import make_waterfalls  # noqa: E402
import blp  # noqa: E402
from PIL import Image  # noqa: E402
import make_mpq  # noqa: E402

OUT = HERE.parent / 'dist' / 'patch-enUS-6.MPQ'


# Painted water textures (art/water/<name>.png): they take the place of the made ones of the same name, and of the
# game's own. The waterfalls' in their folder (make_waterfalls.FOLDER, the same spelling, so they replace the made
# ones), the Hero's ripple ring and wake in Spells\\.
# Sholazar Basin's own waterfalls (Blizzard spells the folder Scholazar): art/water/scholazar/.
SHOLAZAR = 'World\\Expansion02\\Doodads\\Scholazar\\Waterfalls\\'
PAINTED_SPELLS = {'shockwavewater1': 'Spells\\ShockwaveWater1', 'waterwake3': 'Spells\\WaterWake3',
                  'waterwakeanim': 'Spells\\WaterWakeAnim'}


def painted(out):
    folders = {'': make_waterfalls.FOLDER, 'scholazar': SHOLAZAR}
    for png in sorted((HERE / 'art' / 'water').rglob('*.png')):
        folder = png.parent.relative_to(HERE / 'art' / 'water').as_posix().replace('.', '')
        if folder == 'game' or folder.startswith('game/'):
            # Under game/: its path is the game's own (any zone's water).
            target = png.relative_to(HERE / 'art' / 'water' / 'game').with_suffix('').as_posix().replace('/', '\\')
        else:
            target = PAINTED_SPELLS.get(png.stem, folders[folder] + png.stem)
        path = out / (target + '.blp').replace('\\', '/')
        path.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(png) as image:
            path.write_bytes(blp.encode_dxt(image.convert('RGBA')))
        print(f'painted: {target}.blp')


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        sys.argv = ['make_liquids.py', str(tmp)]
        make_liquids.main()
        sys.argv = ['make_waterfalls.py', str(tmp)]
        make_waterfalls.main()
        painted(tmp)
        if (HERE / 'make_skies.py').exists():
            import make_skies
            make_skies.build(tmp)
        entries = []
        for path in sorted(tmp.rglob('*.blp')) + sorted(tmp.rglob('*.m2')):
            name = str(path.relative_to(tmp)).replace('/', '\\')
            entries.append((name, path.read_bytes()))
        OUT.write_bytes(make_mpq.build(entries))
    print(f'Wrote {OUT} ({len(entries)} files, {OUT.stat().st_size / 2 ** 20:.1f} MB)')


if __name__ == '__main__':
    main()
