#!/usr/bin/env python3
"""Build the Emberforge_Classless window's line icons: AddOns/Emberforge_Classless/Art/.

- Reroll.tga, Shield.tga: cut from icons/ui/ClasslessActions.png (two circling arrows on the left, a shield with a
  bar on the right, gold on transparent).
- Gear.tga: icons/ui/ClasslessGear.png (a gear, gold on transparent).

Each is made white (the addon tints it: gold, dimmed or grey), its faint stray pixels dropped, trimmed, and centred
on a 64 by 64 square with a little room around it.

Usage: python3 build_classless_icons.py [--preview DIR]   (DIR: the same icons as PNGs)
"""

import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ICONS = HERE / 'icons' / 'ui'
OUT = HERE / 'AddOns' / 'Emberforge_Classless' / 'Art'
SIZE, PAD = 64, 3


def icon(image):
    alpha = image.getchannel('A').point(lambda a: 0 if a < 40 else a)
    alpha = alpha.crop(alpha.getbbox())
    side = max(alpha.size)
    square = Image.new('L', (side, side), 0)
    square.paste(alpha, ((side - alpha.width) // 2, (side - alpha.height) // 2))
    inner = SIZE - 2 * PAD
    square = square.resize((inner, inner), Image.LANCZOS)
    out = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    white = Image.new('RGBA', (inner, inner), (255, 255, 255, 255))
    white.putalpha(square)
    out.paste(white, (PAD, PAD))
    return out


def main():
    actions = Image.open(ICONS / 'ClasslessActions.png').convert('RGBA')
    half = actions.width // 2
    pieces = {
        'Reroll': icon(actions.crop((0, 0, half, actions.height))),
        'Shield': icon(actions.crop((half, 0, actions.width, actions.height))),
        'Gear': icon(Image.open(ICONS / 'ClasslessGear.png').convert('RGBA')),
    }
    preview = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == '--preview' else None
    for name, image in pieces.items():
        image.save(OUT / f'{name}.tga')
        if preview:
            preview.mkdir(parents=True, exist_ok=True)
            image.save(preview / f'{name}.png')


if __name__ == '__main__':
    main()
