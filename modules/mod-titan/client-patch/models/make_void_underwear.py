#!/usr/bin/env python3
"""The Void Elf's underwear textures (CharSections section 4: NakedPelvisSkin, NakedTorsoSkin), made from the Blood
Elf's: each paints a body region whole, the underwear and the skin around it, so the Blood Elf's showed its tan
skin over the Void Elf. The cloth is kept (the red pieces, the man's grey loincloth) and the skin around it is the
Void Elf's own, cut from its body texture's same region (the 3.3.5a layout at 512: the torso's upper part, the upper
legs).

Usage: python3 make_void_underwear.py <dir with BloodElf<Sex>Naked{Pelvis,Torso}Skin00_00.png and Skin00_00.png>
       <Void Elf man's export dir> <Void Elf woman's export dir>
Writes models/voidelf_underwear/VoidElf<Sex>Naked{Pelvis,Torso}Skin.png (build_patch.py packs them).
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE / 'voidelf_underwear'
REGIONS = {'NakedTorsoSkin': (256, 0, 256, 128), 'NakedPelvisSkin': (256, 192, 256, 128)}


def cloth_mask(image, bare):
    """1 on the cloth, 0 on the skin, softened at the edge: where the texture differs from the Blood Elf's bare skin
    there (the underwear is painted over it)."""
    rgb = np.asarray(image.convert('RGB')).astype(float)
    skin = np.asarray(bare.convert('RGB')).astype(float)
    differs = np.abs(rgb - skin).sum(axis=2) > 60
    mask = Image.fromarray((differs * 255).astype(np.uint8))
    # closed (holes where a cloth's color comes near the skin's filled), then pulled in a pixel (no tan rim)
    mask = mask.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.MinFilter(15)).filter(ImageFilter.MinFilter(3))
    mask = mask.filter(ImageFilter.GaussianBlur(0.7))
    return np.asarray(mask).astype(float)[..., None] / 255


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    blood, exports = Path(sys.argv[1]), {'Male': Path(sys.argv[2]), 'Female': Path(sys.argv[3])}
    OUT.mkdir(exist_ok=True)
    for sex, export in exports.items():
        with Image.open(blood / f'BloodElf{sex}Skin00_00.png') as bare:
            bare = bare.convert('RGB').resize((512, 512), Image.LANCZOS)
        with Image.open(export / 'data-1.png') as body:
            skin = body.convert('RGB').crop((0, 0, body.width // 2, body.height)).resize((512, 512), Image.LANCZOS)
        for part, (x, y, w, h) in REGIONS.items():
            with Image.open(blood / f'BloodElf{sex}{part}00_00.png') as original:
                cloth = original.convert('RGB').resize((w, h), Image.LANCZOS)
            mask = cloth_mask(cloth, bare.crop((x, y, x + w, y + h)))
            own = np.asarray(skin.crop((x, y, x + w, y + h))).astype(float)
            out = np.asarray(cloth).astype(float) * mask + own * (1 - mask)
            Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(OUT / f'VoidElf{sex}{part}.png')
            print(f'{sex} {part}: {mask.mean():.0%} cloth')


if __name__ == '__main__':
    main()
