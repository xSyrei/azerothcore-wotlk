#!/usr/bin/env python3
"""Build the Item Upgrade window's art: AddOns/Emberforge_Upgrade/Art/.

The window is drawn after the later Item Upgrade frame: a grey stone frame with a round portrait and a thin title
bar; a carved stone header (the piece's icon in a square bronze frame, its name, level and "Upgrade To:" with a dark
dropdown); a carved divider; two navy panels (Current, Upgrade) with a gold chevron between them; the cost, a grey
Upgrade button, a black currency strip at the bottom, and faint runic circles carved in the bottom corners. 3.3.5a
ships none of it, so every piece is drawn here (PIL), with build_collections_art.py's helpers (the Collections window
was matched to its own reference the same way), never cut from a screenshot.

The frame (everything that does not move: stone, title bar, header, divider, panels, strip) is one DXT BLP, cropped
by the window with SetTexCoord; the pieces drawn over it are uncompressed TGAs. Every size is a power of two.

`python3 build_upgrade_art.py --preview DIR` also composes the window (placeholder icon, a stand-in serif for the
game's font, the layout L copied from Emberforge_Upgrade.lua) to compare with the reference screenshot.

Usage: python3 build_upgrade_art.py [--preview DIR]
"""

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'models'))

from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

import blp  # noqa: E402
from build_collections_art import noise, vgradient, rounded, glow_edge  # noqa: E402

OUT = HERE / 'AddOns' / 'Emberforge_Upgrade' / 'Art'
W, H = 820, 560          # wider than tall (the reference is square)

# The layout (x right, y down from the frame's top left). Keep in step with Emberforge_Upgrade.lua's L table.
L = {
    'title': 11, 'close': (W - 26, 1, 24), 'portrait': (-16, -16, 78),
    'icon': (250, 50, 64), 'name': (346, 46), 'level': (346, 96), 'to': (346, 126), 'drop': (438, 114, 128, 28),
    'divider': 174,
    'left': (24, 196, 362, 230), 'right': (W - 24 - 362, 196, 362, 230), 'chevron': (W // 2, 289, 26, 44),
    'cost': 446, 'button': ((W - 188) // 2, 468, 188, 24), 'strip': (10, 524, W - 20, 22),
}
HEADER_TOP, HEADER_BOTTOM = 24, 172
STONE = (52, 49, 45)
NAVY, NAVY_EDGE = (10, 12, 26), (118, 124, 140)
ART = {}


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


# --- the frame -----------------------------------------------------------------------------------------------------

def runes(size, color, seed):
    """A carved runic circle: rings, tick marks and short rune strokes between two of them (faint, for the stone)."""
    rng = np.random.default_rng(seed)
    image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    c = size / 2
    for r, w in ((0.49, 5), (0.44, 2), (0.31, 4), (0.27, 2), (0.12, 3)):
        d.ellipse((c - r * size, c - r * size, c + r * size, c + r * size), outline=color, width=w)
    for k in range(48):                                         # tick marks on the outer band
        a = k / 48 * 2 * math.pi
        r0, r1 = 0.44 * size, (0.47 if k % 4 else 0.49) * size
        d.line((c + math.cos(a) * r0, c + math.sin(a) * r0, c + math.cos(a) * r1, c + math.sin(a) * r1),
               fill=color, width=2)
    for k in range(20):                                         # rune strokes between the middle rings
        a = k / 20 * 2 * math.pi
        r0, r1 = 0.32 * size, 0.42 * size
        bx, by = c + math.cos(a) * (r0 + r1) / 2, c + math.sin(a) * (r0 + r1) / 2
        for _ in range(3):
            dx, dy = rng.uniform(-9, 9, 2) * size / 400
            ex, ey = rng.uniform(-9, 9, 2) * size / 400
            d.line((bx + dx, by + dy, bx + ex, by + ey), fill=color, width=3)
    for k in range(6):                                          # spokes to the hub
        a = k / 6 * 2 * math.pi + 0.3
        d.line((c + math.cos(a) * 0.12 * size, c + math.sin(a) * 0.12 * size,
                c + math.cos(a) * 0.27 * size, c + math.sin(a) * 0.27 * size), fill=color, width=3)
    return image.filter(ImageFilter.GaussianBlur(0.8))


def carve(image, art, xy, light=(120, 112, 100, 70), dark=(6, 4, 2, 120)):
    """Stamp art into the stone as a carving: a dark groove with a light lip below it."""
    alpha = art.getchannel('A')
    for offset, color in (((1, 2), light), ((0, 0), dark)):
        layer = Image.new('RGBA', art.size, color)
        layer.putalpha(Image.eval(alpha, lambda v, a=color[3]: v * a // 255))
        image.alpha_composite(layer, (xy[0] + offset[0], xy[1] + offset[1]))


def panel(image, box):
    x, y, w, h = box
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((x - 1, y - 1, x + w, y + h), 5, fill=(4, 4, 6))
    body = vgradient((w - 2, h - 2), [(0, (14, 16, 32)), (1, NAVY)])
    image.paste(body, (x + 1, y + 1), rounded((w - 2, h - 2), 4, (255, 255, 255, 255)))
    d.rounded_rectangle((x, y, x + w - 1, y + h - 1), 5, outline=NAVY_EDGE, width=1)
    d.rounded_rectangle((x + 1, y + 1, x + w - 2, y + h - 2), 4, outline=(40, 44, 60), width=1)


def frame():
    """The whole frame at W x H. Opaque; the portrait, close button, icon frame, dropdown, chevron and button are
    drawn over it."""
    image = noise((W, H), STONE, 10, seed=21)
    arr = np.asarray(image, float)
    yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    vignette = 1 - 0.35 * np.clip((np.maximum(abs(xx - 0.5), abs(yy - 0.55)) * 2) ** 3, 0, 1)
    arr[..., :3] *= vignette[..., None]
    image = Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(image)
    # the header: a warmer, lighter stone, carved arcs behind the piece
    header = noise((W - 8, HEADER_BOTTOM - HEADER_TOP), (66, 60, 52), 9, seed=22)
    image.paste(header, (4, HEADER_TOP))
    arcs = Image.new('RGBA', (W, HEADER_BOTTOM - HEADER_TOP), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arcs)
    for cx, r in ((W * 0.18, 150), (W * 0.82, 150), (W * 0.5, 260)):
        ad.ellipse((cx - r, 40 - r, cx + r, 40 + r), outline=(255, 255, 255, 255), width=3)
        ad.ellipse((cx - r + 14, 40 - r + 14, cx + r - 14, 40 + r - 14), outline=(255, 255, 255, 255), width=2)
    carve(image, arcs, (0, HEADER_TOP), light=(130, 120, 104, 40), dark=(10, 8, 4, 70))
    shade = vgradient((W - 8, 18), [(0, (0, 0, 0, 150)), (1, (0, 0, 0, 0))])
    image.alpha_composite(shade, (4, HEADER_TOP))
    # the runic circles in the bottom corners, mostly cut off by the frame
    circle = runes(360, (255, 255, 255, 255), 5)
    carve(image, circle, (-150, H - 230), light=(120, 112, 100, 45), dark=(8, 6, 4, 80))
    carve(image, circle.transpose(Image.FLIP_LEFT_RIGHT), (W - 210, H - 230), light=(120, 112, 100, 45),
          dark=(8, 6, 4, 80))
    # the divider under the header: a groove, gold-bronze brackets at its ends, a pointed ornament in its middle
    y = L['divider']
    d.line((4, y - 2, W - 5, y - 2), fill=(96, 88, 76))
    d.line((4, y - 1, W - 5, y - 1), fill=(20, 16, 12))
    d.line((4, y, W - 5, y), fill=(8, 6, 4))
    d.line((4, y + 1, W - 5, y + 1), fill=(82, 76, 66))
    bronze, dark = (176, 138, 72), (40, 28, 12)
    for x0, s in ((6, 1), (W - 7, -1)):
        pts = [(x0, y - 7), (x0 + 22 * s, y - 1), (x0 + 22 * s, y + 1), (x0, y + 7)]
        d.polygon(pts, fill=bronze, outline=dark)
        d.line((x0 + 3 * s, y, x0 + 18 * s, y), fill=(240, 206, 130))
    cx = W // 2
    d.polygon([(cx - 30, y - 4), (cx + 30, y - 4), (cx, y + 14)], fill=(34, 30, 26), outline=(8, 6, 4))
    d.polygon([(cx - 18, y - 4), (cx + 18, y - 4), (cx, y + 9)], fill=bronze, outline=dark)
    d.polygon([(cx - 7, y - 4), (cx + 7, y - 4), (cx, y + 3)], fill=(240, 206, 130))
    # the two panels
    panel(image, L['left'])
    panel(image, L['right'])
    # the currency strip
    x, sy, w, h = L['strip']
    d.rectangle((x - 1, sy - 1, x + w, sy + h), fill=(98, 82, 54))
    d.rectangle((x, sy, x + w - 1, sy + h - 1), fill=(6, 6, 6))
    d.line((x + 1, sy + 1, x + w - 2, sy + 1), fill=(22, 20, 18))
    # the title bar: dark, lighter in its middle, a bright line above and below
    bar = vgradient((W, 22), [(0, (16, 15, 13)), (0.45, (48, 44, 40)), (0.8, (38, 34, 30)), (1, (24, 21, 18))])
    image.paste(bar, (0, 1))
    d.line((0, 0, W, 0), fill=(150, 146, 140))
    d.line((0, 23, W, 23), fill=(4, 2, 0))
    d.line((0, 24, W, 24), fill=(120, 116, 110))
    d.line((0, 25, W, 25), fill=(10, 8, 6))
    # the rim
    for i, color in enumerate([(6, 4, 3), (104, 100, 94), (22, 20, 17), (58, 54, 48)]):
        d.rectangle((i, i, W - 1 - i, H - 1 - i), outline=color)
    d.line((0, 0, W, 0), fill=(150, 146, 140))
    canvas = Image.new('RGBA', (1024, 1024), (0, 0, 0, 255))
    canvas.paste(image, (0, 0))
    save_blp(canvas, 'Frame')


# --- pieces --------------------------------------------------------------------------------------------------------

def portrait_ring():
    """The round portrait's ring: dark metal with a bronze band (the portrait is drawn round under it)."""
    s = 256
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    c = s / 2
    for r, color in [(127, (6, 4, 2, 255)), (123, (120, 100, 62, 255)), (118, (64, 50, 26, 255)),
                     (110, (182, 146, 80, 255)), (105, (70, 52, 22, 255)), (100, (8, 6, 2, 255))]:
        d.ellipse((c - r, c - r, c + r, c + r), fill=color)
    d.ellipse((c - 96, c - 96, c + 96, c + 96), fill=(0, 0, 0, 0))
    hl = Image.new('L', (s, s), 0)
    ImageDraw.Draw(hl).arc((c - 116, c - 116, c + 116, c + 116), 160, 290, fill=140, width=6)
    light = Image.new('RGBA', (s, s), (255, 240, 200, 0))
    light.putalpha(hl.filter(ImageFilter.GaussianBlur(3)))
    image.alpha_composite(light)
    save_tga(image.resize((128, 128), Image.LANCZOS), 'PortraitRing')


def close_button():
    """A red square with a gold rim and a gold X (the pressed one darker)."""
    for name, fill, x in (('Close', (168, 22, 10), (255, 214, 70)), ('CloseDown', (116, 12, 6), (220, 176, 46))):
        image = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((1, 1, 30, 30), 5, fill=(30, 20, 6), outline=(8, 6, 2))
        d.rounded_rectangle((2, 2, 29, 29), 4, outline=(222, 176, 70), width=2)
        body = vgradient((22, 22), [(0, tuple(min(255, v + 60) for v in fill)), (1, fill)])
        image.paste(body, (5, 5), rounded((22, 22), 3, (255, 255, 255, 255)))
        d.line((10, 10, 21, 21), fill=(60, 30, 0), width=5)
        d.line((21, 10, 10, 21), fill=(60, 30, 0), width=5)
        d.line((10, 10, 21, 21), fill=x, width=3)
        d.line((21, 10, 10, 21), fill=x, width=3)
        save_tga(image, name)
    hilite = glow_edge((32, 32), 5, (255, 220, 120), 1.5, 2)
    save_tga(hilite, 'CloseHilite')


def icon_frame():
    """The piece's square frame: dark bronze, beveled, small studs at the corners (drawn at 88 over a 64 icon)."""
    s = 256
    image = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((4, 4, s - 5, s - 5), 22, fill=(10, 8, 4, 255))
    d.rounded_rectangle((10, 10, s - 11, s - 11), 18, fill=(92, 72, 40, 255), outline=(190, 152, 86, 255), width=6)
    d.rounded_rectangle((24, 24, s - 25, s - 25), 10, fill=(30, 22, 10, 255), outline=(150, 116, 60, 255), width=4)
    d.rectangle((34, 34, s - 35, s - 35), fill=(0, 0, 0, 0))
    for cx, cy in ((22, 22), (s - 23, 22), (22, s - 23), (s - 23, s - 23)):
        d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=(214, 176, 100, 255), outline=(50, 34, 12, 255), width=4)
        d.ellipse((cx - 5, cy - 7, cx + 3, cy + 1), fill=(255, 236, 180, 255))
    save_tga(image.resize((128, 128), Image.LANCZOS), 'IconFrame')


def dropdown():
    """The Upgrade To: box (128 x 28 of a 128 x 32: the window crops it) and its gold arrow button."""
    image = Image.new('RGBA', (128, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((0, 0, 127, 27), 4, fill=(2, 2, 2, 255))
    g = vgradient((124, 24), [(0, (30, 28, 26)), (0.5, (18, 17, 16)), (1, (10, 9, 8))])
    image.paste(g, (2, 2), rounded((124, 24), 3, (255, 255, 255, 255)))
    d.rounded_rectangle((1, 1, 126, 26), 4, outline=(96, 90, 80, 255), width=1)
    save_tga(image, 'Dropdown')
    for name, rim in (('DropButton', (196, 160, 70)), ('DropButtonLit', (255, 220, 120))):
        image = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((1, 1, 30, 30), 4, fill=(36, 30, 20, 255), outline=(6, 4, 2, 255))
        d.rounded_rectangle((3, 3, 28, 28), 3, outline=rim + (255,), width=2)
        d.polygon([(9, 12), (23, 12), (16, 22)], fill=(255, 210, 40, 255), outline=(110, 70, 0, 255))
        save_tga(image, name)
    hilite = Image.new('RGBA', (128, 32), (0, 0, 0, 0))
    ImageDraw.Draw(hilite).rounded_rectangle((1, 1, 126, 26), 4, outline=(255, 220, 140, 140), width=1)
    save_tga(hilite, 'DropdownHilite')


def chevron():
    """The gold double chevron between the panels."""
    s = 128
    image = Image.new('RGBA', (s, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for x0, alpha in ((10, 170), (52, 255)):
        pts = [(x0, 20), (x0 + 30, 20), (x0 + 72, 128), (x0 + 30, 236), (x0, 236), (x0 + 42, 128)]
        d.polygon([(px + 3, py + 4) for px, py in pts], fill=(30, 18, 0, alpha // 2))
        d.polygon(pts, fill=(236, 182, 40, alpha), outline=(110, 70, 0, alpha))
        d.line([(x0 + 8, 30), (x0 + 48, 128)], fill=(255, 240, 160, alpha), width=4)
    save_tga(image.resize((64, 128), Image.LANCZOS), 'Chevron')


def buttons():
    """The Upgrade button: retail's red when it can be pressed, brighter lit, flat grey when it cannot."""
    for name, top, bottom, edge in (('Button', (164, 34, 22), (84, 12, 8), (14, 6, 4)),
                                    ('ButtonLit', (206, 56, 36), (112, 22, 14), (14, 6, 4)),
                                    ('ButtonOff', (60, 58, 56), (40, 38, 36), (14, 12, 10))):
        image = Image.new('RGBA', (256, 32), (0, 0, 0, 0))
        g = vgradient((250, 26), [(0, top), (0.5, tuple((a + b) // 2 for a, b in zip(top, bottom))), (1, bottom)])
        image.paste(g, (3, 3), rounded((250, 26), 4, (255, 255, 255, 255)))
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((0, 0, 255, 31), 6, outline=edge + (255,), width=2)
        d.rounded_rectangle((2, 2, 253, 29), 5, outline=(226, 128, 92, 255) if name != 'ButtonOff'
                            else (96, 92, 88, 255), width=1)
        save_tga(image, name)


def build():
    print(f'Item Upgrade art -> {OUT}')
    frame()
    portrait_ring()
    close_button()
    icon_frame()
    dropdown()
    chevron()
    buttons()


# --- preview -------------------------------------------------------------------------------------------------------

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
GOLD, WHITE, GREEN, GREY, PURPLE = (255, 209, 0), (255, 255, 255), (30, 255, 0), (150, 150, 150), (163, 53, 238)


def preview(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    img = Image.new('RGBA', (W + 60, H + 60), (40, 70, 60, 255))
    ox, oy = 30, 30
    img.alpha_composite(ART['Frame'].crop((0, 0, W, H)), (ox, oy))
    d = ImageDraw.Draw(img)

    def text(xy, s, color=WHITE, size=13, anchor='la'):
        f = ImageFont.truetype(FONT, size)
        d.text((ox + xy[0] + 1, oy + xy[1] + 1), s, fill=(0, 0, 0), font=f, anchor=anchor)
        d.text((ox + xy[0], oy + xy[1]), s, fill=color, font=f, anchor=anchor)

    def put(name, box, crop=None):
        x, y, w, h = box
        piece = ART[name] if not crop else ART[name].crop(crop)
        img.alpha_composite(piece.resize((w, h), Image.LANCZOS), (ox + x, oy + y))

    px, py, ps = L['portrait']
    inner = int(ps * 0.8)
    disc = Image.new('RGBA', (inner, inner), (90, 40, 140, 255))
    mask = Image.new('L', (inner, inner), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, inner - 1, inner - 1), fill=255)
    img.paste(disc, (ox + px + (ps - inner) // 2, oy + py + (ps - inner) // 2), mask)
    put('PortraitRing', (px, py, ps, ps))
    text((W // 2, L['title']), 'Item Upgrade', GOLD, 12, 'mm')
    put('Close', L['close'] + (L['close'][2],))
    ix, iy, isz = L['icon']
    d.rectangle((ox + ix, oy + iy, ox + ix + isz, oy + iy + isz), fill=(140, 40, 30))
    put('IconFrame', (ix - 12, iy - 12, isz + 24, isz + 24))
    text(L['name'], "The Bladefist's Breadth", PURPLE, 19)
    text(L['level'], 'Level 1/8  122', WHITE, 13)
    text((L['level'][0] + 112, L['level'][1]), '(120-136)', GREY, 13)
    text((L['to'][0], L['to'][1] - 4), 'Upgrade To:', WHITE, 13)
    dx, dy, dw, dh = L['drop']
    put('Dropdown', (dx, dy, dw, dh), (0, 0, 128, 28))
    text((dx + 10, dy + 7), 'Level 2/8', WHITE, 12)
    put('DropButton', (dx + dw - 24, dy + 3, 22, 22))
    for key, head, up in (('left', 'Current:', False), ('right', 'Upgrade:', True)):
        x, y, w, h = L[key]
        lines = [(head, (200, 200, 200)), ("The Bladefist's Breadth", PURPLE),
                 ('Item Level 124 (+2)' if up else 'Item Level 122', GOLD),
                 ('Upgrade Level: 2/8' if up else 'Upgrade Level: 1/8', GOLD),
                 ('98.1 (+2.5) Damage per Second' if up else '95.6 Damage per Second', WHITE),
                 ('52 (+2) Strength' if up else '50 Strength', WHITE),
                 ('62 (+2) Stamina' if up else '60 Stamina', WHITE)]
        for i, (s, c) in enumerate(lines):
            text((x + 10, y + 10 + i * 20), s, GREEN if up and '(+' in s and c == WHITE else c, 13)
    cx, cy, cw, ch = L['chevron']
    put('Chevron', (cx - cw // 2, cy - ch // 2, cw, ch))
    text((W // 2 - 4, L['cost']), 'Total Cost:', WHITE, 13, 'rm')
    text((W // 2 + 4, L['cost']), '5', (255, 80, 64), 13, 'lm')
    d.rectangle((ox + W // 2 + 18, oy + L['cost'] - 8, ox + W // 2 + 34, oy + L['cost'] + 8), fill=(120, 60, 160))
    put('ButtonOff', L['button'])
    bx, by, bw, bh = L['button']
    text((bx + bw // 2, by + bh // 2), 'Upgrade', GREY, 13, 'mm')
    sx, sy, sw, sh = L['strip']
    text((sx + sw - 26, sy + sh // 2), '3', WHITE, 12, 'rm')
    d.rectangle((ox + sx + sw - 22, oy + sy + 3, ox + sx + sw - 6, oy + sy + 19), fill=(120, 60, 160))
    img.save(out_dir / 'upgrade_mock.png')
    print(f'  {out_dir / "upgrade_mock.png"}')


if __name__ == '__main__':
    build()
    if '--preview' in sys.argv:
        preview(Path(sys.argv[sys.argv.index('--preview') + 1]))
