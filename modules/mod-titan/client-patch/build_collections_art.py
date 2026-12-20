#!/usr/bin/env python3
"""Build the Collections window's art: AddOns/Emberforge_Collections/Art/.

The window is drawn after the later Collections journal (Mounts, Pet Journal, Heirlooms, Appearances): a grey stone
frame with a round portrait, a title bar and bottom tabs; dark insets; the mount display's red-brown backdrop; gold
corner filigree; list rows with a gold edge for the one picked; round slot buttons and rounded model cells. 3.3.5a
ships none of it, so every piece is drawn here (PIL), never cut from a screenshot. The colors were sampled from
reference screenshots of that window.

Small pieces are uncompressed TGAs (sharp edges at any tint); the frame and the two backdrops are DXT BLPs
(models/blp.py). Every size is a power of two (the 3.3.5a client loads nothing else); the window draws each piece
at its own size, or crops it with SetTexCoord.

`python3 build_collections_art.py --preview DIR` also composes each tab from these pieces (collections_preview.py:
placeholder icons and models, a stand-in serif for the game's font, the layout table L copied from
Emberforge_Collections.lua) to compare with the reference screenshots.

Usage: python3 build_collections_art.py [--preview DIR]
"""

import math
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'models'))

from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

import blp  # noqa: E402

OUT = HERE / 'AddOns' / 'Emberforge_Collections' / 'Art'
W, H = 703, 606                       # the window (the frame; the tabs hang below it)
GOLD = (255, 209, 0)
GOLD_EDGE = (196, 160, 62)
random.seed(7)


# --- helpers -------------------------------------------------------------------------------------------------------

def noise(size, base, amount, blur=1.2, seed=1):
    """A stone surface: base color with soft grain."""
    rng = np.random.default_rng(seed)
    w, h = size
    grain = rng.normal(0, 1, (h, w))
    grain = np.asarray(Image.fromarray(((grain * 40) + 128).clip(0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(blur)), float) - 128
    blotch = rng.normal(0, 1, (h // 16 + 1, w // 16 + 1))
    blotch = np.asarray(Image.fromarray(((blotch * 40) + 128).clip(0, 255).astype(np.uint8)).resize(
        (w, h), Image.BICUBIC), float) - 128
    out = np.zeros((h, w, 4))
    for c in range(3):
        out[..., c] = base[c] + (grain * 0.6 + blotch * 0.5) * amount / 40
    out[..., 3] = 255
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')


def vgradient(size, stops):
    """A vertical gradient through (position 0..1, color) stops."""
    w, h = size
    out = np.zeros((h, w, 4))
    pos = np.linspace(0, 1, h)
    for c in range(4):
        values = [(s[1] + (255,))[c] for s in stops]
        out[:, :, c] = np.interp(pos, [s[0] for s in stops], values)[:, None]
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')


def rounded(size, radius, fill, outline=None, width=1, inset=0):
    image = Image.new('RGBA', size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    box = (inset, inset, size[0] - 1 - inset, size[1] - 1 - inset)
    draw.rounded_rectangle(box, radius, fill=fill, outline=outline, width=width)
    return image


def glow_edge(size, radius, color, spread, inset):
    """A soft colored edge just inside a rounded box (the picked row's gold, the picked cell's blue)."""
    w, h = size
    mask = Image.new('L', size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((inset, inset, w - 1 - inset, h - 1 - inset), radius, outline=255,
                                           width=2)
    soft = mask.filter(ImageFilter.GaussianBlur(spread))
    alpha = np.maximum(np.asarray(soft, float) * 2.2, np.asarray(mask, float)).clip(0, 255)
    out = np.zeros((h, w, 4))
    out[..., :3] = color
    out[..., 3] = alpha
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


ART = {}                              # name -> image, for the preview


def save_tga(image, name):
    ART[name] = image
    OUT.mkdir(parents=True, exist_ok=True)
    image.save(OUT / f'{name}.tga')
    print(f'  {name}.tga {image.width}x{image.height}')


def save_blp(image, name):
    ART[name] = image
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{name}.blp').write_bytes(blp.encode_dxt(image.convert('RGBA'), mips=False))
    print(f'  {name}.blp {image.width}x{image.height}')


def pad(image, size):
    canvas = Image.new('RGBA', size, (0, 0, 0, 0))
    canvas.paste(image, (0, 0))
    return canvas


# --- the frame -----------------------------------------------------------------------------------------------------

TITLE_TOP, TITLE_BOTTOM = 3, 22       # the title bar's rows in the frame
BOTTOM_BAR = 28                       # the bottom bar's height (the Mount button's strip)


def frame():
    """The whole frame at W x H: metal rim, title bar, the stone around the insets. Opaque; the portrait ring and the
    insets are drawn over it."""
    image = noise((W, H), (42, 38, 34), 9, seed=3)
    draw = ImageDraw.Draw(image)
    # the stone darkens just under the title bar (its shadow)
    shade = vgradient((W, 14), [(0, (5, 3, 0, 255)), (1, (5, 3, 0, 0))])
    image.alpha_composite(shade, (0, TITLE_BOTTOM + 3))
    # the title bar: dark at its edges, lighter in its middle
    bar = vgradient((W, TITLE_BOTTOM - TITLE_TOP), [(0, (14, 14, 12)), (0.45, (50, 46, 41)), (0.8, (40, 36, 32)),
                                                     (1, (27, 23, 20))])
    image.paste(bar, (0, TITLE_TOP))
    draw.line((0, TITLE_TOP - 1, W, TITLE_TOP - 1), fill=(172, 174, 176))
    draw.line((0, TITLE_BOTTOM, W, TITLE_BOTTOM), fill=(4, 0, 0))
    draw.line((0, TITLE_BOTTOM + 1, W, TITLE_BOTTOM + 1), fill=(145, 141, 138))
    draw.line((0, TITLE_BOTTOM + 2, W, TITLE_BOTTOM + 2), fill=(3, 0, 0))
    # the bottom bar is a lighter stone
    bottom = noise((W, BOTTOM_BAR), (57, 51, 48), 8, seed=5)
    image.paste(bottom, (0, H - BOTTOM_BAR))
    # the rim: black, a grey highlight, a dark line, all around
    for i, color in enumerate([(6, 4, 3), (110, 106, 100), (24, 22, 19), (60, 56, 50)]):
        draw.rectangle((i, i if i else 0, W - 1 - i, H - 1 - i), outline=color)
    draw.line((0, 0, W, 0), fill=(10, 8, 6))
    # small rivets where the title bar meets the rim
    for x in (8, W - 9):
        draw.ellipse((x - 3, TITLE_BOTTOM - 2, x + 3, TITLE_BOTTOM + 4), fill=(120, 116, 108), outline=(10, 8, 6))
    save_blp(pad(image, (1024, 1024)), 'Frame')


def portrait_ring():
    """The round portrait's metal ring (the portrait itself is drawn under it, SetPortraitToTexture)."""
    s = 256
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    c = s / 2
    # outer dark, a bright bevel, a gold-brown band, a dark inner lip
    for r, color in [(126, (8, 6, 4, 255)), (122, (95, 92, 84, 255)), (117, (52, 46, 30, 255)),
                     (110, (124, 112, 80, 255)), (106, (40, 34, 20, 255)), (101, (10, 8, 4, 255))]:
        draw.ellipse((c - r, c - r, c + r, c + r), fill=color)
    draw.ellipse((c - 97, c - 97, c + 97, c + 97), fill=(0, 0, 0, 0))
    # a soft highlight on the ring's top left
    hl = Image.new('L', (s, s), 0)
    ImageDraw.Draw(hl).arc((c - 116, c - 116, c + 116, c + 116), 160, 280, fill=120, width=6)
    hl = hl.filter(ImageFilter.GaussianBlur(3))
    light = Image.new('RGBA', (s, s), (255, 245, 210, 0))
    light.putalpha(hl)
    image.alpha_composite(light)
    save_tga(image.resize((128, 128), Image.LANCZOS), 'PortraitRing')


def close_button():
    for name, fill, x in (('Close', (150, 16, 8), (255, 200, 60)), ('CloseDown', (110, 10, 5), (220, 170, 40))):
        image = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((2, 2, 29, 29), 4, fill=(20, 16, 12), outline=(150, 146, 140))
        body = vgradient((24, 24), [(0, tuple(min(255, v + 50) for v in fill)), (1, fill)])
        image.paste(body, (4, 4), rounded((24, 24), 3, (255, 255, 255, 255)))
        draw.line((10, 10, 21, 21), fill=x, width=3)
        draw.line((21, 10, 10, 21), fill=x, width=3)
        save_tga(image, name)


# --- insets and panels ---------------------------------------------------------------------------------------------

def mount_backdrop():
    """The mount display: dark red, glowing amber at the bottom middle, near black at its edges, faint scrollwork in
    the top corners."""
    w, h = 512, 512
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    glow = np.exp(-(((xx - 0.48) / 0.42) ** 2 + ((yy - 1.02) / 0.38) ** 2))
    mid = np.exp(-(((xx - 0.5) / 0.6) ** 2 + ((yy - 0.55) / 0.6) ** 2))
    edge = np.clip(1 - (np.maximum(abs(xx - 0.5), abs(yy - 0.5)) * 2) ** 6, 0, 1)
    out = np.zeros((h, w, 4))
    base = np.array([16, 1, 2])
    red = np.array([46, 2, 2])
    amber = np.array([125, 70, 10])
    for c in range(3):
        out[..., c] = (base[c] + (red[c] - base[c]) * mid) * (0.55 + 0.45 * edge) + amber[c] * glow
    out[..., 3] = 255
    out[..., :3] += np.random.default_rng(9).normal(0, 1.5, (h, w, 1))
    image = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
    swirl = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    filigree(ImageDraw.Draw(swirl), (w - 40, 40), 1.0, (70, 18, 10, 70), mirror=True)
    filigree(ImageDraw.Draw(swirl), (40, 40), 1.0, (70, 18, 10, 50), mirror=False)
    image.alpha_composite(swirl.filter(ImageFilter.GaussianBlur(0.8)))
    save_blp(image, 'MountBackdrop')


def filigree(draw, origin, scale, color, mirror):
    """Scrollwork curls growing from a corner (the backdrop's faint corner ornaments)."""
    ox, oy = origin
    sx = -1 if mirror else 1
    for k in range(5):
        r = (18 + k * 11) * scale
        cx, cy = ox + sx * (k * 22) * scale, oy + (k % 2) * 14 * scale
        start, end = (200, 340) if not mirror else (200, 340)
        draw.arc((cx - r, cy - r, cx + r, cy + r), start + k * 10, end + k * 6, fill=color, width=3)
        draw.arc((cx - r / 2, cy - r / 2 + r / 3, cx + r / 2, cy + r / 2 + r / 3), 0, 250, fill=color, width=2)


def corner_ornament():
    """The gold filigree in an inset's bottom right corner (flipped for the bottom left)."""
    s = 512
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    gold, dark = (190, 132, 62, 255), (70, 40, 14, 255)

    def curl(cx, cy, r, a0, a1, w):
        for off, col in ((2, dark), (0, gold)):
            draw.arc((cx - r + off, cy - r + off, cx + r + off, cy + r + off), a0, a1, fill=col, width=w)

    # two arms along the edges, ending in curls, and a leaf cluster in the corner
    for off, col in ((3, dark), (0, gold)):
        draw.line((s - 30 + off, 60 + off, s - 30 + off, s - 40 + off), fill=col, width=14)
        draw.line((60 + off, s - 30 + off, s - 40 + off, s - 30 + off), fill=col, width=14)
    curl(s - 70, 70, 40, 180, 450, 12)
    curl(70, s - 70, 40, 90, 360, 12)
    curl(s - 150, s - 150, 70, 120, 330, 14)
    curl(s - 120, s - 240, 46, 90, 300, 12)
    curl(s - 240, s - 120, 46, 150, 360, 12)
    curl(s - 200, s - 200, 30, 0, 300, 10)
    for k in range(7):
        a = math.radians(200 + k * 12)
        x, y = s - 90 + math.cos(a) * 120, s - 90 + math.sin(a) * 120
        draw.ellipse((x - 14, y - 9, x + 14, y + 9), fill=gold, outline=dark, width=3)
    # highlights
    hl = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(hl).line((s - 36, 70, s - 36, s - 60), fill=(255, 220, 150, 160), width=3)
    ImageDraw.Draw(hl).line((70, s - 36, s - 60, s - 36), fill=(255, 220, 150, 160), width=3)
    image.alpha_composite(hl.filter(ImageFilter.GaussianBlur(1)))
    save_tga(image.resize((128, 128), Image.LANCZOS), 'Corner')


def stone():
    """The dark inset stone (Appearances, Heirlooms): stretched over an inset, under its corner filigree."""
    image = noise((512, 512), (33, 28, 21), 6, blur=1.5, seed=11)
    yy = np.linspace(0, 1, 512)[:, None]
    shade = (1 - 0.25 * np.exp(-((yy - 0.0) / 0.06) ** 2))
    arr = np.asarray(image, float)
    arr[..., :3] *= shade[..., None]
    save_blp(Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA'), 'Stone')


# --- list rows, buttons, boxes -------------------------------------------------------------------------------------

def rows():
    # the row's dark body (the list draws it at 208 x 42) with a faint edge
    body = Image.new('RGBA', (256, 64), (0, 0, 0, 0))
    grad = vgradient((252, 60), [(0, (20, 18, 17)), (0.5, (11, 10, 10)), (1, (7, 6, 6))])
    body.paste(grad, (2, 2), rounded((252, 60), 5, (255, 255, 255, 255)))
    ImageDraw.Draw(body).rounded_rectangle((1, 1, 254, 62), 6, outline=(40, 36, 30, 255), width=2)
    save_tga(body, 'Row')
    # picked: a warm brown body with a bright gold edge
    picked = Image.new('RGBA', (256, 64), (0, 0, 0, 0))
    grad = vgradient((248, 56), [(0, (44, 26, 6)), (0.5, (30, 14, 2)), (1, (44, 26, 6))])
    picked.paste(grad, (4, 4), rounded((248, 56), 5, (255, 255, 255, 255)))
    picked.alpha_composite(glow_edge((256, 64), 7, (222, 190, 70), 3, 3))
    save_tga(picked, 'RowPicked')
    hilite = glow_edge((256, 64), 7, (180, 160, 110), 3, 3)
    hilite.putalpha(Image.eval(hilite.getchannel('A'), lambda v: v // 2))
    save_tga(hilite, 'RowHilite')
    # the icon's dark square frame
    icon = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(icon).rectangle((0, 0, 63, 63), outline=(14, 10, 8, 255), width=4)
    ImageDraw.Draw(icon).rectangle((3, 3, 60, 60), outline=(100, 90, 70, 255), width=2)
    save_tga(icon, 'IconFrame')
    gold = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(gold).rounded_rectangle((0, 0, 63, 63), 6, outline=(60, 44, 10, 255), width=3)
    ImageDraw.Draw(gold).rounded_rectangle((3, 3, 60, 60), 5, outline=(220, 180, 70, 255), width=3)
    save_tga(gold, 'IconFrameGold')


def star():
    s = 128
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    pts = []
    for k in range(10):
        r = 58 if k % 2 == 0 else 25
        a = math.radians(-90 + k * 36)
        pts.append((s / 2 + math.cos(a) * r, s / 2 + 4 + math.sin(a) * r))
    d = ImageDraw.Draw(image)
    d.polygon([(x + 3, y + 4) for x, y in pts], fill=(30, 20, 0, 200))
    d.polygon(pts, fill=(238, 190, 70, 255), outline=(120, 80, 20, 255), width=5)
    inner = [(s / 2 + (x - s / 2) * 0.55, s / 2 + 4 + (y - s / 2 - 4) * 0.55) for x, y in pts]
    d.polygon(inner, fill=(255, 226, 130, 255))
    save_tga(image.resize((32, 32), Image.LANCZOS), 'Star')


def box(name, size, fill, edge, radius=4):
    image = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=(4, 3, 2, 255))
    d.rounded_rectangle((1, 1, size[0] - 2, size[1] - 2), radius, fill=fill, outline=edge, width=1)
    save_tga(image, name)


def boxes():
    box('Box', (256, 32), (8, 8, 8, 255), (88, 82, 72, 255), radius=5)      # search, filter, totals, dropdown
    # buttons: the dark Filter look, and the grey stone of the bottom bar's Mount button
    grey = Image.new('RGBA', (256, 32), (0, 0, 0, 0))
    g = vgradient((252, 28), [(0, (74, 74, 74)), (0.5, (56, 56, 56)), (1, (40, 40, 40))])
    grey.paste(g, (2, 2), rounded((252, 28), 5, (255, 255, 255, 255)))
    ImageDraw.Draw(grey).rounded_rectangle((0, 0, 255, 31), 6, outline=(12, 10, 8, 255), width=2)
    save_tga(grey, 'ButtonGrey')
    lit = Image.new('RGBA', (256, 32), (0, 0, 0, 0))
    g = vgradient((252, 28), [(0, (96, 96, 96)), (0.5, (76, 76, 76)), (1, (56, 56, 56))])
    lit.paste(g, (2, 2), rounded((252, 28), 5, (255, 255, 255, 255)))
    ImageDraw.Draw(lit).rounded_rectangle((0, 0, 255, 31), 6, outline=(12, 10, 8, 255), width=2)
    save_tga(lit, 'ButtonGreyLit')
    # a gold right-pointing triangle (Filter, the dropdowns' menus)
    arrow = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(arrow).polygon([(18, 8), (52, 32), (18, 56)], fill=(255, 209, 0, 255), outline=(120, 90, 0, 255))
    save_tga(arrow.resize((16, 16), Image.LANCZOS), 'Arrow')
    # the search box's magnifier
    mag = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(mag)
    d.ellipse((8, 8, 40, 40), outline=(170, 170, 170, 255), width=6)
    d.line((36, 36, 56, 56), fill=(170, 170, 170, 255), width=9)
    save_tga(mag.resize((16, 16), Image.LANCZOS), 'Magnifier')
    # the dropdown's square arrow button
    drop = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(drop)
    d.rounded_rectangle((1, 1, 30, 30), 3, fill=(46, 44, 40, 255), outline=(110, 104, 96, 255))
    d.polygon([(10, 12), (22, 12), (16, 21)], fill=(220, 216, 208, 255))
    save_tga(drop, 'DropArrow')


def tabs():
    # a tab: dark body, grey rim, cut corners at the bottom; the picked one taller with a gold rim and warm glow
    for name, h, rim, body, glow in (('Tab', 32, (82, 76, 66), (6, 4, 4), None),
                                     ('TabPicked', 32, (226, 186, 80), (30, 20, 10), (120, 80, 20))):
        image = Image.new('RGBA', (128, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        poly = [(0, 0), (127, 0), (127, h - 6), (121, h - 1), (6, h - 1), (0, h - 6)]
        d.polygon(poly, fill=(2, 2, 2, 255))
        inner = [(2, 0), (125, 0), (125, h - 7), (120, h - 3), (7, h - 3), (2, h - 7)]
        d.polygon(inner, fill=body + (255,), outline=rim + (255,))
        if glow:
            g = vgradient((120, h - 6), [(0, glow + (0,)), (1, glow + (150,))])
            image.alpha_composite(g, (4, 2))
            d.line(inner + [inner[0]], fill=rim + (255,), width=2)
        save_tga(image, name)


def scroll_parts():
    # thin track, an ornate grey thumb, round up/down buttons with a gold gem
    track = Image.new('RGBA', (32, 128), (0, 0, 0, 0))
    ImageDraw.Draw(track).rectangle((0, 0, 31, 127), fill=(19, 17, 15, 255), outline=(52, 48, 42, 255))
    save_tga(track, 'ScrollTrack')
    thumb = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(thumb)
    d.rounded_rectangle((3, 2, 28, 29), 4, fill=(84, 80, 74, 255), outline=(20, 18, 16, 255), width=2)
    d.line((8, 6, 23, 6), fill=(150, 146, 138, 255), width=2)
    save_tga(thumb, 'ScrollThumb')
    for name, up in (('ScrollUp', True), ('ScrollDown', False)):
        image = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.ellipse((2, 2, 29, 29), fill=(72, 68, 62, 255), outline=(20, 18, 16, 255), width=2)
        d.ellipse((6, 6, 25, 25), outline=(140, 134, 124, 255), width=2)
        tri = [(16, 9), (23, 19), (9, 19)] if up else [(16, 23), (23, 13), (9, 13)]
        d.polygon(tri, fill=(150, 96, 30, 255), outline=(240, 200, 100, 255))
        save_tga(image, name)
    # the model's round rotate buttons: dark metal with a gold curved arrow (the right one is its mirror)
    s = 128
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((6, 6, s - 7, s - 7), 22, fill=(26, 18, 10, 255), outline=(8, 6, 4, 255), width=6)
    d.rounded_rectangle((14, 14, s - 15, s - 15), 18, outline=(120, 92, 40, 255), width=4)
    gold = (236, 186, 60, 255)
    d.arc((36, 38, 92, 94), 200, 470, fill=gold, width=10)
    d.polygon([(28, 56), (54, 56), (40, 80)], fill=gold)
    image = image.resize((32, 32), Image.LANCZOS)
    save_tga(image, 'RotateLeft')
    save_tga(image.transpose(Image.FLIP_LEFT_RIGHT), 'RotateRight')


def wardrobe_parts():
    # the progress bar's well and its fill
    bar = Image.new('RGBA', (256, 16), (0, 0, 0, 0))
    ImageDraw.Draw(bar).rounded_rectangle((0, 0, 255, 15), 3, fill=(4, 2, 2, 255), outline=(70, 66, 60, 255))
    save_tga(bar, 'Bar')
    fill = vgradient((64, 16), [(0, (40, 150, 40)), (0.5, (16, 96, 16)), (1, (8, 60, 8))])
    save_tga(fill, 'BarFill')
    # the round slot button's metal ring (the slot's art is drawn round under it) and its picked gold ring
    for name, colors in (('SlotRing', [(10, 8, 6), (84, 80, 72), (30, 26, 22)]),
                         ('SlotRingPicked', [(30, 20, 0), (236, 196, 90), (120, 84, 20)])):
        s = 128
        image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        c = s / 2
        for r, col in zip((62, 58, 53), colors):
            d.ellipse((c - r, c - r, c + r, c + r), fill=col + (255,))
        d.ellipse((c - 49, c - 49, c + 49, c + 49), fill=(0, 0, 0, 0))
        save_tga(image.resize((64, 64), Image.LANCZOS), name)
    # model cells: rounded, black with a brown-grey edge (collected), blue-grey (not), and the picked blue glow
    for name, top, bottom, edge in (('Cell', (2, 2, 4), (6, 6, 8), (58, 50, 38)),
                                    ('CellMissing', (12, 15, 18), (30, 35, 42), (62, 70, 80))):
        image = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
        g = vgradient((124, 124), [(0, top), (1, bottom)])
        image.paste(g, (2, 2), rounded((124, 124), 8, (255, 255, 255, 255)))
        ImageDraw.Draw(image).rounded_rectangle((1, 1, 126, 126), 9, outline=edge + (255,), width=2)
        ImageDraw.Draw(image).rounded_rectangle((0, 0, 127, 127), 10, outline=(6, 5, 4, 255), width=1)
        save_tga(image, name)
    picked = glow_edge((128, 128), 9, (150, 170, 235), 3, 2)
    save_tga(picked, 'CellPicked')
    hilite = glow_edge((128, 128), 9, (200, 200, 200), 3, 2)
    hilite.putalpha(Image.eval(hilite.getchannel('A'), lambda v: v // 3))
    save_tga(hilite, 'CellHilite')
    # page buttons: a dark square with a gold rim and a gold arrow; grey when there is no page that way
    for name, rim, arrow, left in (('PagePrev', (150, 120, 50), (240, 200, 60), True),
                                   ('PageNext', (150, 120, 50), (240, 200, 60), False),
                                   ('PagePrevOff', (80, 78, 74), (150, 150, 150), True),
                                   ('PageNextOff', (80, 78, 74), (150, 150, 150), False)):
        image = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((1, 1, 30, 30), 4, fill=(14, 12, 10, 255), outline=(4, 3, 2, 255), width=1)
        d.rounded_rectangle((3, 3, 28, 28), 3, outline=rim + (255,), width=2)
        tri = [(20, 9), (20, 23), (11, 16)] if left else [(12, 9), (12, 23), (21, 16)]
        d.polygon(tri, fill=arrow + (255,))
        save_tga(image, name)


def build():
    print(f'Collections art -> {OUT}')
    frame()
    portrait_ring()
    close_button()
    mount_backdrop()
    corner_ornament()
    stone()
    rows()
    star()
    boxes()
    tabs()
    scroll_parts()
    wardrobe_parts()


if __name__ == '__main__':
    build()
    if '--preview' in sys.argv:
        import collections_preview
        collections_preview.main(Path(sys.argv[sys.argv.index('--preview') + 1]), ART)
