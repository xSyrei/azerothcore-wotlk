#!/usr/bin/env python3
"""Build the rune trackers' art (AddOns/Emberforge_Runes/Art/Tracker*.tga): the bar textures the trackers offer as
their own (Glaze, Minimal, Striped, Ember), the glow a full tracker pulses with and the diamond a marker sits under.
All are white or grey, tinted in the game (SetStatusBarColor, SetVertexColor), so one texture serves every colour.
Each is drawn four times larger and brought down, so its edges are smooth.

Usage: python3 build_tracker_art.py
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent / 'AddOns' / 'Emberforge_Runes' / 'Art'
S = 4                                                   # supersampling


def save(image, name, w, h):
    image.resize((w, h), Image.LANCZOS).save(OUT / f'{name}.tga')


def shaded(w, h, shade):
    """A white bar whose brightness down its height (0 top, 1 bottom) is shade(y)."""
    image = Image.new('RGBA', (w * S, h * S))
    pixels = image.load()
    for y in range(h * S):
        v = max(0, min(255, int(255 * shade(y / (h * S - 1)))))
        for x in range(w * S):
            pixels[x, y] = (v, v, v, 255)
    return image


def glaze(t):
    # A bright band near the top, the body a step down, darker to the bottom edge: the default UI's glossy bars.
    if t < 0.08:
        return 0.80
    if t < 0.45:
        return 1.0 - (t - 0.08) * 0.25
    return 0.80 - (t - 0.45) * 0.55


def minimal(t):
    return 0.92 + 0.08 * math.cos(t * math.pi)


def striped(w, h):
    image = shaded(w, h, lambda t: 0.98 - 0.22 * t)
    draw = ImageDraw.Draw(image, 'RGBA')
    step = 12 * S
    for x in range(-h * S, w * S + h * S, step):
        draw.polygon([(x, h * S), (x + step // 2, h * S), (x + step // 2 + h * S, 0), (x + h * S, 0)],
                     fill=(0, 0, 0, 52))
    return image


def ember(w, h):
    # Glowing motes over a warm gradient: brighter specks that read as embers in any colour.
    rng = random.Random(1229)
    image = shaded(w, h, lambda t: 0.86 - 0.30 * abs(t - 0.4))
    motes = Image.new('L', (w * S, h * S), 0)
    draw = ImageDraw.Draw(motes)
    for _ in range(70):
        x, y = rng.uniform(0, w * S), rng.uniform(0, h * S)
        r = rng.uniform(1.5, 4.5) * S
        draw.ellipse([x - r, y - r, x + r, y + r], fill=rng.randint(120, 255))
    motes = motes.filter(ImageFilter.GaussianBlur(2.2 * S))
    white = Image.new('RGBA', image.size, (255, 255, 255, 255))
    image.paste(white, (0, 0), motes.point(lambda v: int(v * 0.55)))
    return image


def glow(w, h):
    # A soft ring around a bar: transparent inside, fading outwards.
    mask = Image.new('L', (w * S, h * S), 0)
    draw = ImageDraw.Draw(mask)
    pad = 10 * S
    draw.rounded_rectangle([pad, pad, w * S - pad, h * S - pad], radius=6 * S, outline=255, width=5 * S)
    mask = mask.filter(ImageFilter.GaussianBlur(5 * S))
    image = Image.new('RGBA', (w * S, h * S), (255, 255, 255, 0))
    image.putalpha(mask)
    return image


def diamond(size):
    image = Image.new('RGBA', (size * S, size * S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    c, r = size * S / 2, size * S / 2 - S
    draw.polygon([(c, c - r), (c + r, c), (c, c + r), (c - r, c)], fill=(255, 255, 255, 255),
                 outline=(60, 60, 60, 255))
    return image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    save(shaded(256, 32, glaze), 'TrackerGlaze', 256, 32)
    save(shaded(256, 32, minimal), 'TrackerMinimal', 256, 32)
    save(striped(256, 32), 'TrackerStriped', 256, 32)
    save(ember(256, 32), 'TrackerEmber', 256, 32)
    save(glow(256, 64), 'TrackerGlow', 256, 64)
    save(diamond(16), 'TrackerMarker', 16, 16)


if __name__ == '__main__':
    main()
