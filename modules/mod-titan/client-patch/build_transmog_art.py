#!/usr/bin/env python3
"""Build the Transmogrifier window's art: AddOns/Emberforge_Transmog/Art/.

The window is drawn after the later retail Transmogrify window: a near-black frame with a grey title bar and a round
gold-ringed portrait; outfits on the left (dark rows, a gold edge on the one picked), the character in the middle on a
dark backdrop that warms to a red-brown floor under its feet, slot buttons with bronze corner brackets (purple once
transmogrified), and on the right a dark brown panel with gold tabs, a search box, round-icon chips and black model
cells with thin bronze edges (purple glow on the one picked). 3.3.5a ships none of it, so every piece is drawn here
(PIL), never cut or traced from a screenshot; the colors and proportions were sampled from a reference screenshot.

The frame's insets (the outfit column, the backdrop, the right panel) are drawn into Frame.blp at the positions of
the add-on's layout table L, which this script reads from Emberforge_Transmog.lua itself, so art and layout can't
drift apart. Small pieces are uncompressed TGAs, the frame a DXT BLP (models/blp.py); every size is a power of two.

`python3 build_transmog_art.py --preview DIR` also composes the window from these pieces (transmog_preview.py) and
puts it beside the reference screenshot for comparison.

Usage: python3 build_transmog_art.py [--preview DIR [--reference PNG]]
"""

import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'models'))
sys.path.insert(0, str(HERE))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import blp  # noqa: E402
from build_collections_art import glow_edge, noise, rounded, vgradient  # noqa: E402

ADDON = HERE / 'AddOns' / 'Emberforge_Transmog'
OUT = ADDON / 'Art'
ART = {}                              # name -> image, for the preview


def read_layout():
    """The add-on's layout: WIDTH, HEIGHT and the L table (plain integers) from Emberforge_Transmog.lua."""
    text = (ADDON / 'Emberforge_Transmog.lua').read_text()
    size = re.search(r'local WIDTH, HEIGHT = (\d+), (\d+)', text)
    block = re.search(r'\nlocal L = \{\n(.*?)\n\}\n', text, re.S).group(1)
    layout = {}
    for key, values in re.findall(r'(\w+) = \{([-\d, ]+)\}', block):
        layout[key] = tuple(int(v) for v in values.split(','))
    return int(size.group(1)), int(size.group(2)), layout


W, H, L = read_layout()

# colors sampled from the reference
GOLD = (255, 209, 0)
BRONZE = (120, 78, 30)
BRONZE_LIGHT = (176, 122, 48)
PURPLE = (176, 70, 230)
BLACKISH = (6, 3, 2)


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


def box_of(key):
    x, y, w, h = L[key][:4]
    return x, y, x + w, y + h


# --- the frame -----------------------------------------------------------------------------------------------------

TITLE_H = 15                          # the title bar's height


def radial(size, center, radius, inner, outer, power=1.6):
    """A soft radial blend from inner (at center) to outer."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - center[0]) / radius[0]) ** 2 + ((yy - center[1]) / radius[1]) ** 2)
    k = np.clip(1 - d, 0, 1) ** power
    out = np.zeros((h, w, 4))
    for c in range(3):
        out[..., c] = outer[c] + (inner[c] - outer[c]) * k
    out[..., 3] = 255
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')


def backdrop(size):
    """The character's backdrop: near black, warming to a red-brown floor under the feet, darker at its edges, with
    faint diagonal light."""
    w, h = size
    image = radial(size, (w * 0.52, h * 0.80), (w * 0.62, h * 0.42), (46, 28, 27), (16, 10, 10), 1.3)
    top = vgradient(size, [(0, (20, 16, 16, 200)), (0.45, (16, 11, 11, 90)), (0.7, (0, 0, 0, 0)),
                           (1, (8, 2, 3, 140))])
    image.alpha_composite(top)
    # faint diagonal streaks of light across the floor
    streak = Image.new('L', size, 0)
    d = ImageDraw.Draw(streak)
    for k in range(5):
        x0 = w * (0.05 + k * 0.2)
        d.line((x0, h, x0 + w * 0.35, h * 0.55), fill=14, width=int(w * 0.05))
    streak = streak.filter(ImageFilter.GaussianBlur(18))
    light = Image.new('RGBA', size, (120, 80, 70, 0))
    light.putalpha(streak)
    image.alpha_composite(light)
    edge = Image.new('L', size, 0)
    ImageDraw.Draw(edge).rectangle((0, 0, w - 1, h - 1), outline=255, width=10)
    edge = edge.filter(ImageFilter.GaussianBlur(14))
    shade = Image.new('RGBA', size, (2, 0, 0, 0))
    shade.putalpha(edge.point(lambda v: min(255, v * 2)))
    image.alpha_composite(shade)
    return image


def panel_corner(draw, x, y, mirror):
    """The small bronze ornament on the right panel's top corners."""
    s = -1 if mirror else 1
    pts = [(x, y + 7), (x, y), (x + s * 7, y)]
    draw.line(pts, fill=(98, 72, 40, 255), width=2)
    draw.polygon([(x - s * 2, y - 2), (x + s * 3, y - 2), (x - s * 2, y + 3)], fill=(140, 104, 58, 255))
    draw.point((x + s * 9, y), fill=(70, 50, 28, 255))


def frame():
    """The whole window at W x H, opaque: rim, title bar, the outfit column, the backdrop and the right panel."""
    image = noise((W, H), (8, 4, 3), 3, seed=21)
    draw = ImageDraw.Draw(image)

    # the character's backdrop between the outfit column and the right panel
    mx0, my0, mx1, my1 = box_of('backdrop')
    image.paste(backdrop((mx1 - mx0, my1 - my0)), (mx0, my0))

    # the outfit column: near black, a hair warmer at the top; its bottom strip (buttons) a dark grey
    lx0, ly0, lx1, ly1 = box_of('column')
    image.paste(vgradient((lx1 - lx0, ly1 - ly0), [(0, (8, 3, 1)), (0.8, (9, 5, 4)), (1, (14, 12, 12))]), (lx0, ly0))
    sx0, sy0, sx1, _ = box_of('separator')
    draw.line((sx0, sy0, sx1, sy0), fill=(52, 47, 44))
    draw.line((sx0, sy0 + 1, sx1, sy0 + 1), fill=(14, 12, 11))
    fx0, fy0, fx1, fy1 = box_of('footer')
    image.paste(vgradient((fx1 - fx0, fy1 - fy0), [(0, (20, 19, 19)), (1, (30, 29, 29))]), (fx0, fy0))
    draw.line((fx0, fy0, fx1, fy0), fill=(6, 4, 4))
    # the divider between the column and the backdrop
    draw.line((lx1, ly0, lx1, ly1), fill=(3, 1, 1))
    draw.line((lx1 + 1, ly0, lx1 + 1, ly1), fill=(30, 18, 18))
    draw.line((lx1 + 2, ly0, lx1 + 2, ly1), fill=(8, 3, 3))

    # the right panel: warm dark brown, a thin bronze-grey border, corner ornaments
    px0, py0, px1, py1 = box_of('panel')
    body = vgradient((px1 - px0, py1 - py0), [(0, (27, 20, 15)), (0.5, (25, 17, 12)), (1, (24, 14, 8))])
    grain = noise((px1 - px0, py1 - py0), (0, 0, 0), 4, seed=8)
    arr = np.asarray(body, float)
    arr[..., :3] += (np.asarray(grain, float)[..., :3] - 0) * 0.6
    image.paste(Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA'), (px0, py0))
    draw.rectangle((px0 - 1, py0 - 1, px1, py1), outline=(4, 2, 1))
    draw.rectangle((px0, py0, px1 - 1, py1 - 1), outline=(52, 40, 28))
    draw.line((px0 + 1, py0 + 1, px1 - 2, py0 + 1), fill=(36, 28, 20))
    panel_corner(draw, px0 + 2, py0 + 2, False)
    panel_corner(draw, px1 - 3, py0 + 2, True)

    # the title bar: grey-brown, lighter in its middle, dark lines above and below
    bar = vgradient((W, TITLE_H), [(0, (40, 37, 34)), (0.35, (58, 53, 50)), (0.7, (52, 48, 45)), (1, (38, 36, 34))])
    image.paste(bar, (0, 0))
    draw.line((0, TITLE_H, W, TITLE_H), fill=(2, 1, 1))
    draw.line((0, TITLE_H + 1, W, TITLE_H + 1), fill=(24, 20, 18))
    draw.line((0, 0, W, 0), fill=(70, 66, 62))

    # the rim: black, a faint bronze line inside, all around below the title bar
    draw.rectangle((0, 0, W - 1, H - 1), outline=(1, 0, 0))
    draw.rectangle((1, TITLE_H + 2, W - 2, H - 2), outline=(40, 30, 24))
    draw.rectangle((2, TITLE_H + 3, W - 3, H - 3), outline=(4, 2, 2))
    canvas = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
    canvas.paste(image, (0, 0))
    save_blp(canvas, 'Frame')


def portrait_ring():
    """The round portrait's ring: thin gold on a dark lip (the portrait itself is drawn under it)."""
    s = 256
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    c = s / 2
    for r, color in [(126, (14, 10, 4, 255)), (121, (118, 86, 20, 255)), (116, (232, 186, 70, 255)),
                     (110, (150, 108, 30, 255)), (104, (20, 14, 6, 255))]:
        draw.ellipse((c - r, c - r, c + r, c + r), fill=color)
    draw.ellipse((c - 100, c - 100, c + 100, c + 100), fill=(0, 0, 0, 0))
    hl = Image.new('L', (s, s), 0)
    ImageDraw.Draw(hl).arc((c - 117, c - 117, c + 117, c + 117), 190, 290, fill=170, width=5)
    light = Image.new('RGBA', (s, s), (255, 240, 190, 0))
    light.putalpha(hl.filter(ImageFilter.GaussianBlur(2)))
    image.alpha_composite(light)
    save_tga(image.resize((64, 64), Image.LANCZOS), 'PortraitRing')


def close_button():
    """The red close button with a gold X and rim."""
    for name, fill, cross in (('Close', (170, 22, 12), (255, 214, 90)), ('CloseDown', (120, 12, 6), (220, 170, 60))):
        s = 128
        image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((4, 4, s - 5, s - 5), 26, fill=(30, 20, 8, 255))
        d.rounded_rectangle((12, 12, s - 13, s - 13), 20, fill=(200, 150, 50, 255))
        body = radial((s - 40, s - 40), ((s - 40) * 0.45, (s - 40) * 0.4), ((s - 40) * 0.7, (s - 40) * 0.7),
                      tuple(min(255, v + 70) for v in fill), fill, 1.0)
        image.paste(body, (20, 20), rounded((s - 40, s - 40), 14, (255, 255, 255, 255)))
        d.line((42, 42, s - 43, s - 43), fill=(60, 20, 0, 255), width=18)
        d.line((s - 43, 42, 42, s - 43), fill=(60, 20, 0, 255), width=18)
        d.line((42, 42, s - 43, s - 43), fill=cross + (255,), width=11)
        d.line((s - 43, 42, 42, s - 43), fill=cross + (255,), width=11)
        save_tga(image.resize((32, 32), Image.LANCZOS), name)


# --- tabs, rows, buttons -------------------------------------------------------------------------------------------

def tabs():
    """A tab: dark grey with a grey-brown rim and gold text; the picked one gold from the top, darker below."""
    for name, rim, stops in (
            ('Tab', (70, 60, 48), [(0, (36, 34, 34)), (1, (20, 19, 19))]),
            ('TabPicked', (238, 196, 92), [(0, (190, 140, 30)), (0.45, (120, 80, 14)), (1, (44, 28, 8))])):
        image = Image.new('RGBA', (128, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((0, 0, 127, 31), 4, fill=(4, 3, 2, 255))
        body = vgradient((124, 28), [(p, c) for p, c in stops])
        image.paste(body, (2, 2), rounded((124, 28), 3, (255, 255, 255, 255)))
        d.rounded_rectangle((1, 1, 126, 30), 4, outline=rim + (255,), width=2)
        save_tga(image, name)


def rows():
    """An outfit row's body (drawn at about 122 x 24), the picked one's gold edge and warm body, and the hover."""
    body = Image.new('RGBA', (256, 64), (0, 0, 0, 0))
    grad = vgradient((252, 60), [(0, (22, 20, 20)), (0.5, (13, 12, 12)), (1, (9, 9, 9))])
    body.paste(grad, (2, 2), rounded((252, 60), 6, (255, 255, 255, 255)))
    ImageDraw.Draw(body).rounded_rectangle((1, 1, 254, 62), 7, outline=(30, 27, 26, 255), width=2)
    save_tga(body, 'Row')
    picked = Image.new('RGBA', (256, 64), (0, 0, 0, 0))
    grad = vgradient((250, 58), [(0, (60, 46, 12)), (0.5, (36, 28, 8)), (1, (22, 16, 4))])
    picked.paste(grad, (3, 3), rounded((250, 58), 6, (255, 255, 255, 255)))
    ImageDraw.Draw(picked).rounded_rectangle((1, 1, 254, 62), 7, outline=(196, 160, 60, 255), width=3)
    save_tga(picked, 'RowPicked')
    hilite = glow_edge((256, 64), 7, (170, 150, 110), 3, 2)
    hilite.putalpha(Image.eval(hilite.getchannel('A'), lambda v: v // 2))
    save_tga(hilite, 'RowHilite')
    # the outfit icon's dark grey square frame, and its gold one when picked
    icon = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(icon)
    d.rounded_rectangle((0, 0, 63, 63), 6, outline=(10, 8, 8, 255), width=4)
    d.rounded_rectangle((3, 3, 60, 60), 5, outline=(84, 82, 80, 255), width=3)
    save_tga(icon, 'IconFrame')
    gold = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(gold)
    d.rounded_rectangle((0, 0, 63, 63), 6, outline=(60, 44, 10, 255), width=3)
    d.rounded_rectangle((3, 3, 60, 60), 5, outline=(236, 204, 110, 255), width=4)
    save_tga(gold, 'IconFrameGold')


def button(name, size, stops, rim, radius=5, glow=None):
    w, h = size
    image = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius + 1, fill=(3, 2, 2, 255))
    body = vgradient((w - 4, h - 4), stops)
    image.paste(body, (2, 2), rounded((w - 4, h - 4), radius, (255, 255, 255, 255)))
    d.rounded_rectangle((1, 1, w - 2, h - 2), radius, outline=rim + (255,), width=2)
    if glow:
        hl = vgradient((w - 8, (h - 4) // 2), [(0, glow + (90,)), (1, glow + (0,))])
        image.alpha_composite(hl, (4, 3))
    save_tga(image, name)


def buttons():
    # the dark buttons (Sources, New Outfit, the chips' bodies): near black, a grey rim
    button('ButtonDark', (256, 32), [(0, (34, 32, 32)), (0.5, (20, 19, 19)), (1, (12, 11, 11))], (66, 62, 60))
    button('ButtonDarkLit', (256, 32), [(0, (54, 50, 48)), (0.5, (34, 32, 30)), (1, (22, 20, 20))], (110, 100, 86))
    # the red buttons (Save Outfit, Apply): dark red, a steel-grey rim, a little light on top
    button('ButtonRed', (128, 32), [(0, (150, 10, 8)), (0.5, (112, 4, 4)), (1, (78, 2, 2))], (96, 104, 110),
           glow=(255, 120, 90))
    button('ButtonRedLit', (128, 32), [(0, (190, 26, 18)), (0.5, (146, 10, 8)), (1, (104, 4, 4))], (140, 148, 150),
           glow=(255, 150, 110))
    button('ButtonRedOff', (128, 32), [(0, (70, 34, 32)), (0.5, (54, 26, 24)), (1, (40, 18, 18))], (70, 70, 72))
    # the search and money boxes: black, a grey rim
    image = Image.new('RGBA', (256, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((0, 0, 255, 31), 6, fill=(2, 2, 3, 255), outline=(60, 58, 58, 255), width=2)
    save_tga(image, 'Box')
    # the gold right-pointing triangle (Sources, menus) and the search box's magnifier
    arrow = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(arrow).polygon([(18, 8), (52, 32), (18, 56)], fill=GOLD + (255,), outline=(120, 90, 0, 255))
    save_tga(arrow.resize((16, 16), Image.LANCZOS), 'Arrow')
    mag = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(mag)
    d.ellipse((8, 8, 40, 40), outline=(150, 150, 150, 255), width=6)
    d.line((36, 36, 56, 56), fill=(150, 150, 150, 255), width=9)
    save_tga(mag.resize((16, 16), Image.LANCZOS), 'Magnifier')
    # the green plus of New Outfit
    plus = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(plus)
    for off, col in ((3, (0, 40, 0, 255)), (0, (40, 230, 40, 255))):
        d.rectangle((24 + off, 6 + off, 40 + off, 58 + off), fill=col)
        d.rectangle((6 + off, 24 + off, 58 + off, 40 + off), fill=col)
    save_tga(plus.resize((16, 16), Image.LANCZOS), 'Plus')


def chips():
    """The chips under the slot's name (Unassigned, Show Equipped Gear): a dark pill and a round gold ring for the
    icon on its left."""
    button('Chip', (256, 32), [(0, (40, 38, 38)), (0.5, (22, 21, 21)), (1, (12, 12, 12))], (70, 66, 64), radius=8)
    button('ChipLit', (256, 32), [(0, (62, 58, 54)), (0.5, (36, 34, 32)), (1, (22, 21, 20))], (120, 108, 88),
           radius=8)
    s = 256
    ring = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(ring)
    c = s / 2
    for r, color in [(126, (10, 6, 2, 255)), (120, (130, 74, 14, 255)), (112, (226, 150, 40, 255)),
                     (104, (120, 66, 10, 255)), (98, (14, 8, 2, 255))]:
        d.ellipse((c - r, c - r, c + r, c + r), fill=color)
    d.ellipse((c - 94, c - 94, c + 94, c + 94), fill=(0, 0, 0, 0))
    save_tga(ring.resize((64, 64), Image.LANCZOS), 'ChipRing')


# --- slot buttons --------------------------------------------------------------------------------------------------

def bevel_frame(accent, accent_light, tint=None, size=128):
    """A slot button's frame (drawn 4 px around the button at 1/8 of this size): black outside, a dark bevel lit from
    the top left, a black line around the icon, and short corner accents (bronze, or purple once transmogrified)."""
    s = size
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, s - 1, s - 1), fill=(2, 1, 1, 255))
    ring = 13                                   # the bevel's width
    yy, xx = np.mgrid[0:s, 0:s]
    k = 1 - (xx + yy) / (2 * s)                 # 1 at the top left, 0 at the bottom right
    lo = np.array(tint or (24, 17, 12), float)
    hi = np.array(tint and tuple(min(255, v + 70) for v in tint) or (96, 74, 52), float)
    bevel = np.zeros((s, s, 4))
    for c in range(3):
        bevel[..., c] = lo[c] + (hi[c] - lo[c]) * k
    bevel[..., 3] = 255
    bevel_img = Image.fromarray(bevel.clip(0, 255).astype(np.uint8), 'RGBA')
    mask = Image.new('L', (s, s), 0)
    ImageDraw.Draw(mask).rectangle((4, 4, s - 5, s - 5), fill=255)
    ImageDraw.Draw(mask).rectangle((4 + ring, 4 + ring, s - 5 - ring, s - 5 - ring), fill=0)
    image.paste(bevel_img, (0, 0), mask)
    d.rectangle((4 + ring, 4 + ring, s - 5 - ring, s - 5 - ring), outline=(0, 0, 0, 255), width=4)
    d.rectangle((4 + ring + 4, 4 + ring + 4, s - 9 - ring, s - 9 - ring), fill=(0, 0, 0, 0))
    # corner accents along the bevel
    arm, t = 34, 7
    for cx, cy, sx, sy in ((6, 6, 1, 1), (s - 7, 6, -1, 1), (6, s - 7, 1, -1), (s - 7, s - 7, -1, -1)):
        d.polygon([(cx, cy), (cx + sx * arm, cy), (cx + sx * arm, cy + sy * t), (cx + sx * t, cy + sy * t),
                   (cx + sx * t, cy + sy * arm), (cx, cy + sy * arm)], fill=accent + (255,))
        d.line((cx, cy, cx + sx * (arm - 2), cy), fill=accent_light + (255,), width=2)
        d.line((cx, cy, cx, cy + sy * (arm - 2)), fill=accent_light + (255,), width=2)
    return image.resize((64, 64), Image.LANCZOS)


def slots():
    save_tga(bevel_frame((168, 92, 30), (232, 160, 70)), 'Slot')
    save_tga(bevel_frame((176, 70, 230), (230, 160, 255), tint=(50, 18, 66)), 'SlotApplied')
    # picked: a bright gold square around the button with a soft glow
    s = 128
    glow = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    mask = Image.new('L', (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((10, 10, s - 11, s - 11), 10, outline=255, width=8)
    soft = mask.filter(ImageFilter.GaussianBlur(6))
    alpha = np.maximum(np.asarray(soft, float) * 1.6, np.asarray(mask, float)).clip(0, 255)
    arr = np.zeros((s, s, 4))
    arr[..., :3] = (255, 224, 80)
    arr[..., 3] = alpha
    glow = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    save_tga(glow.resize((64, 64), Image.LANCZOS), 'SlotPicked')
    hl = Image.new('RGBA', (64, 64), (255, 255, 255, 0))
    ImageDraw.Draw(hl).rectangle((8, 8, 55, 55), fill=(255, 240, 200, 50))
    save_tga(hl, 'SlotHilite')
    # the green check of a pending change
    check = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(check)
    pts = [(14, 66), (46, 98), (116, 22)]
    d.line(pts, fill=(0, 40, 0, 255), width=26, joint='curve')
    d.line(pts, fill=(64, 236, 64, 255), width=15, joint='curve')
    save_tga(check.resize((32, 32), Image.LANCZOS), 'Check')
    # the small round undo button on a pending slot
    undo = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(undo)
    d.ellipse((6, 6, 121, 121), fill=(20, 14, 8, 255), outline=(170, 130, 50, 255), width=8)
    d.arc((36, 36, 94, 94), 200, 470, fill=GOLD + (255,), width=11)
    d.polygon([(26, 58), (54, 58), (40, 82)], fill=GOLD + (255,))
    save_tga(undo.resize((32, 32), Image.LANCZOS), 'Undo')


def eyes():
    """The crossed-out eye of a hidden slot (purple, as on the hidden appearance's cell) and the small gold eye on the
    look a slot wears now."""
    for name, color, crossed in (('Hidden', (214, 120, 255), True), ('Eye', (255, 214, 90), False)):
        s = 128
        image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        for off, col in ((4, (20, 0, 30, 220)), (0, color + (255,))):
            d.chord((10 + off, 30 + off, 118 + off, 110 + off), 180, 360, fill=None, outline=col, width=10)
            d.chord((10 + off, 18 + off, 118 + off, 98 + off), 0, 180, fill=None, outline=col, width=10)
            d.ellipse((44 + off, 44 + off, 84 + off, 84 + off), fill=col)
            if crossed:
                d.line((22 + off, 108 + off, 106 + off, 20 + off), fill=col, width=12)
        save_tga(image.resize((32, 32), Image.LANCZOS), name)


# --- the model's buttons -------------------------------------------------------------------------------------------

def tool_buttons():
    """The small square buttons over the model (zoom in, zoom out, turn left, turn right, reset) and beside the
    slots (clear every slot, revert every change): dark, a faint bronze rim, a gold glyph."""
    s = 128
    for name, rim in (('Tool', (60, 44, 24)), ('ToolLit', (130, 96, 44))):
        image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((4, 4, s - 5, s - 5), 26, fill=(6, 4, 3, 255))
        body = vgradient((s - 24, s - 24), [(0, (28, 22, 18)), (1, (14, 11, 9))])
        image.paste(body, (12, 12), rounded((s - 24, s - 24), 20, (255, 255, 255, 255)))
        d.rounded_rectangle((10, 10, s - 11, s - 11), 22, outline=rim + (255,), width=5)
        save_tga(image.resize((32, 32), Image.LANCZOS), name)
    gold, dark = (232, 178, 40, 255), (40, 24, 0, 255)

    def glyph(name, paint):
        image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        for off, col in ((4, dark), (0, gold)):
            paint(ImageDraw.Draw(image), off, col)
        save_tga(image.resize((32, 32), Image.LANCZOS), name)

    def magnifier(sign):
        def paint(d, o, c):
            d.ellipse((28 + o, 24 + o, 80 + o, 76 + o), outline=c, width=11)
            d.line((72 + o, 68 + o, 100 + o, 96 + o), fill=c, width=15)
            d.line((40 + o, 50 + o, 68 + o, 50 + o), fill=c, width=9)
            if sign > 0:
                d.line((54 + o, 36 + o, 54 + o, 64 + o), fill=c, width=9)
        return paint

    def turn(mirror):
        def paint(d, o, c):
            if mirror:
                d.line((40 + o, 44 + o, 70 + o, 44 + o), fill=c, width=11)
                d.arc((44 + o, 44 + o, 96 + o, 96 + o), 270, 450, fill=c, width=11)
                d.line((70 + o, 96 + o, 48 + o, 96 + o), fill=c, width=11)
                d.polygon([(26 + o, 44 + o), (46 + o, 26 + o), (46 + o, 62 + o)], fill=c)
            else:
                d.line((88 + o, 44 + o, 58 + o, 44 + o), fill=c, width=11)
                d.arc((32 + o, 44 + o, 84 + o, 96 + o), 90, 270, fill=c, width=11)
                d.line((58 + o, 96 + o, 80 + o, 96 + o), fill=c, width=11)
                d.polygon([(102 + o, 44 + o), (82 + o, 26 + o), (82 + o, 62 + o)], fill=c)
        return paint

    def reset(d, o, c):
        d.arc((30 + o, 30 + o, 98 + o, 98 + o), 300, 600, fill=c, width=11)
        d.polygon([(76 + o, 18 + o), (98 + o, 36 + o), (72 + o, 48 + o)], fill=c)

    def chest(d, o, c):
        d.rounded_rectangle((24 + o, 40 + o, 104 + o, 96 + o), 6, outline=c, width=10)
        d.line((24 + o, 60 + o, 104 + o, 60 + o), fill=c, width=8)
        d.rectangle((56 + o, 54 + o, 72 + o, 72 + o), fill=c)
        d.arc((30 + o, 20 + o, 98 + o, 70 + o), 180, 360, fill=c, width=8)

    glyph('GlyphZoomIn', magnifier(1))
    glyph('GlyphZoomOut', magnifier(-1))
    glyph('GlyphTurnLeft', turn(False))
    glyph('GlyphTurnRight', turn(True))
    glyph('GlyphReset', reset)
    glyph('GlyphClear', chest)


# --- the right panel -----------------------------------------------------------------------------------------------

def cells():
    """A model cell: black with a thin bronze edge; the picked one's purple glow; the hover; an uncollected cell's
    cold grey edge; and the line under the slot's name."""
    s = 128
    for name, edge in (('Cell', (92, 64, 22)), ('CellMissing', (60, 62, 70))):
        image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((0, 0, s - 1, s - 1), 6, fill=(0, 0, 0, 255), outline=(14, 9, 4, 255), width=2)
        d.rounded_rectangle((2, 2, s - 3, s - 3), 5, outline=edge + (255,), width=2)
        save_tga(image, name)
    picked = glow_edge((s, s), 6, (210, 80, 255), 4, 3)
    ImageDraw.Draw(picked).rounded_rectangle((2, 2, s - 3, s - 3), 5, outline=(220, 110, 255, 255), width=3)
    save_tga(picked, 'CellPicked')
    hilite = glow_edge((s, s), 6, (230, 200, 140), 3, 2)
    hilite.putalpha(Image.eval(hilite.getchannel('A'), lambda v: v // 2))
    save_tga(hilite, 'CellHilite')
    line = Image.new('RGBA', (256, 8), (0, 0, 0, 0))
    arr = np.zeros((8, 256, 4))
    fade = np.clip(1 - np.linspace(0, 1, 256) ** 1.5, 0, 1)
    arr[3:5, :, :3] = (110, 92, 70)
    arr[3:5, :, 3] = fade * 200
    line = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    save_tga(line, 'HeaderLine')


def scroll_and_pages():
    """The outfit list's thin scroll bar, and the page buttons under the cells."""
    track = Image.new('RGBA', (16, 128), (0, 0, 0, 0))
    ImageDraw.Draw(track).rectangle((6, 0, 9, 127), fill=(26, 24, 24, 255))
    save_tga(track, 'ScrollTrack')
    thumb = Image.new('RGBA', (16, 64), (0, 0, 0, 0))
    ImageDraw.Draw(thumb).rounded_rectangle((4, 0, 11, 63), 3, fill=(70, 66, 62, 255), outline=(16, 14, 12, 255))
    save_tga(thumb, 'ScrollThumb')
    for name, up in (('ScrollUp', True), ('ScrollDown', False)):
        image = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        tri = [(16, 9), (26, 21), (6, 21)] if up else [(16, 23), (26, 11), (6, 11)]
        ImageDraw.Draw(image).line([tri[1], tri[0], tri[2]], fill=(120, 116, 110, 255), width=3)
        save_tga(image, name)
    for name, rim, arrow, left in (('PagePrev', (110, 90, 50), (255, 209, 0), True),
                                   ('PageNext', (110, 90, 50), (255, 209, 0), False),
                                   ('PagePrevOff', (60, 58, 54), (110, 108, 104), True),
                                   ('PageNextOff', (60, 58, 54), (110, 108, 104), False)):
        image = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((1, 1, 30, 30), 6, fill=(20, 18, 16, 255), outline=(3, 2, 2, 255), width=1)
        d.rounded_rectangle((3, 3, 28, 28), 5, outline=rim + (255,), width=2)
        tri = [(19, 9), (19, 23), (11, 16)] if left else [(13, 9), (13, 23), (21, 16)]
        d.polygon(tri, fill=arrow + (255,))
        save_tga(image, name)
    # the set cards' progress bar
    bar = Image.new('RGBA', (128, 16), (0, 0, 0, 0))
    ImageDraw.Draw(bar).rounded_rectangle((0, 0, 127, 15), 4, fill=(4, 3, 2, 255), outline=(70, 58, 40, 255))
    save_tga(bar, 'Bar')
    save_tga(vgradient((64, 16), [(0, (220, 160, 40)), (0.5, (170, 110, 20)), (1, (110, 64, 10))]), 'BarFill')


def build():
    print(f'Transmogrify art -> {OUT}')
    frame()
    portrait_ring()
    close_button()
    tabs()
    rows()
    buttons()
    chips()
    slots()
    eyes()
    tool_buttons()
    cells()
    scroll_and_pages()


if __name__ == '__main__':
    build()
    if '--preview' in sys.argv:
        import transmog_preview
        reference = None
        if '--reference' in sys.argv:
            reference = Path(sys.argv[sys.argv.index('--reference') + 1])
        transmog_preview.main(Path(sys.argv[sys.argv.index('--preview') + 1]), ART, W, H, L, reference)
