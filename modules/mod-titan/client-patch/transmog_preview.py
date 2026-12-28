#!/usr/bin/env python3
"""Compose a mockup of the Transmogrifier window from the art build_transmog_art.py draws, at the positions
Emberforge_Transmog.lua's L table gives (passed in by build_transmog_art.py, which reads it from the add-on), with
placeholder icons and models and a stand-in serif for the game's Friz Quadrata. With a reference screenshot, also a
side by side comparison at the same size. For comparing only: nothing here ships.

Usage: python3 build_transmog_art.py --preview DIR [--reference PNG]
       (writes DIR/transmog_mock_items.png, _sets.png, _custom.png and, with a reference, DIR/transmog_compare.png)
"""

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Stand-ins for Friz Quadrata (closest in width among the fonts at hand).
FONT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
GOLD, WHITE, GREEN, GREY = (255, 209, 0), (255, 255, 255), (64, 255, 64), (140, 140, 140)
# The mockups have a margin around the window (the portrait sticks out of it); the reference screenshot's window with
# the same margin, in its own pixels (scaled to the mockup's size to compare: the screenshot is at 2/3 the size).
MARGIN = 12
REFERENCE_BOX = (2, 1, 651, 361)


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def text(img, xy, s, color=GOLD, size=11, anchor='la', bold=False):
    d = ImageDraw.Draw(img)
    f = font(size, bold)
    d.text((xy[0] + 1, xy[1] + 1), s, fill=(0, 0, 0), font=f, anchor=anchor)
    d.text(xy, s, fill=color, font=f, anchor=anchor)


def put(img, art, name, box, alpha=1.0):
    x, y, w, h = box
    piece = art[name].resize((max(1, w), max(1, h)), Image.LANCZOS)
    if alpha < 1:
        piece.putalpha(piece.getchannel('A').point(lambda v: int(v * alpha)))
    img.alpha_composite(piece, (int(x), int(y)))


def icon(size, seed):
    """A placeholder item icon: a colored gradient with a shape."""
    rnd = random.Random(seed)
    base = [rnd.randint(50, 210) for _ in range(3)]
    im = Image.new('RGBA', (size, size))
    d = ImageDraw.Draw(im)
    for y in range(size):
        k = y / size
        d.line((0, y, size, y), fill=tuple(int(c * (1.1 - k * 0.6)) for c in base) + (255,))
    d.polygon([(size * 0.5, size * 0.12), (size * 0.88, size * 0.5), (size * 0.5, size * 0.88),
               (size * 0.12, size * 0.5)], fill=tuple(min(255, c + 70) for c in base[::-1]) + (255,))
    return im


def round_icon(im, size):
    im = im.resize((size, size), Image.LANCZOS)
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def figure(seed=0, scale=4):
    """A placeholder armored character (about 90 x 200 at scale 1), standing in for the 3D model."""
    rnd = random.Random(seed)
    palette = [tuple(rnd.randint(60, 200) for _ in range(3)) for _ in range(6)]
    w, h = 90 * scale, 200 * scale
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def s(*v):
        return [x * scale for x in v]
    skin = (196, 150, 120, 255)
    d.rectangle(s(30, 120, 43, 190), fill=palette[3] + (255,))          # legs
    d.rectangle(s(47, 120, 60, 190), fill=palette[3] + (255,))
    d.rectangle(s(27, 182, 44, 198), fill=palette[4] + (255,))          # boots
    d.rectangle(s(46, 182, 63, 198), fill=palette[4] + (255,))
    d.polygon(s(26, 50, 64, 50, 60, 122, 30, 122), fill=palette[0] + (255,))   # chest
    d.rectangle(s(28, 104, 62, 112), fill=palette[5] + (255,))          # belt
    d.rectangle(s(14, 54, 24, 112), fill=palette[1] + (255,))           # arms
    d.rectangle(s(66, 54, 76, 112), fill=palette[1] + (255,))
    d.ellipse(s(10, 40, 34, 62), fill=palette[2] + (255,))              # shoulders
    d.ellipse(s(56, 40, 80, 62), fill=palette[2] + (255,))
    d.ellipse(s(33, 16, 57, 46), fill=skin)                             # head
    d.chord(s(31, 12, 59, 44), 180, 360, fill=palette[2] + (255,))      # helm
    d.line(s(78, 30, 78, 150), fill=(200, 200, 210, 255), width=3 * scale)   # a staff
    return im.filter(ImageFilter.GaussianBlur(scale * 0.6))


# The part of the figure each slot's camera looks at (fractions of the figure: x0, y0, x1, y1).
CROPS = {
    'head': (0.25, 0.03, 0.75, 0.26), 'shoulder': (0.05, 0.12, 0.95, 0.42), 'chest': (0.12, 0.18, 0.88, 0.62),
    'legs': (0.2, 0.5, 0.8, 1.0), 'staff': (0.55, 0.1, 1.0, 0.8),
}


def model_crop(seed, part, size):
    fig = figure(seed)
    x0, y0, x1, y1 = CROPS[part]
    W0, H0 = fig.size
    crop = fig.crop((int(x0 * W0), int(y0 * H0), int(x1 * W0), int(y1 * H0)))
    crop.thumbnail(size, Image.LANCZOS)
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    out.alpha_composite(crop, ((size[0] - crop.width) // 2, (size[1] - crop.height) // 2))
    return out


def money(img, art, right, cy, g, s, c):
    """Gold, silver, copper amounts with round coin marks, right-aligned at `right`."""
    x = right
    for value, color in ((c, (196, 110, 50)), (s, (190, 190, 200)), (g, (240, 190, 30))):
        d = ImageDraw.Draw(img)
        d.ellipse((x - 9, cy - 4, x - 1, cy + 4), fill=color, outline=(60, 40, 10))
        label = str(value)
        f = font(10)
        tw = d.textlength(label, font=f)
        text(img, (x - 11 - tw, cy - 6), label, WHITE, 10)
        x -= 11 + tw + 5


def window(art, W, H, L, tab):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    img.alpha_composite(art['Frame'].crop((0, 0, W, H)), (0, 0))
    text(img, (W / 2, 2), 'Transmogrify', (245, 237, 220), 12, 'ma')

    # left: equipped row, outfit rows, buttons, money
    ex, ey, ew, eh = L['equipped']
    img.alpha_composite(icon(24, 99), (ex + 3, ey + 4))
    put(img, art, 'IconFrame', (ex + 1, ey + 2, 28, 28))
    text(img, (ex + 36, ey + eh / 2), 'Show currently equipped gear', GOLD, 11, 'lm')
    rx, ry, ricon, rstep = L['rows']
    bx, by, bw, bh = L['rowBody']
    names = ['Sunfire Vestments', 'Wanderer', 'Grim Harvest', 'Tidecaller', 'Emberforged Plate', 'Moonlit Hunt',
             'Festival Best', 'Rune Warden', 'Frostbound']
    for i, name in enumerate(names):
        y = ry + i * rstep
        picked = i == 1
        img.alpha_composite(icon(ricon - 2, i + 3), (rx + 1, y + 1))
        put(img, art, 'IconFrameGold' if picked else 'IconFrame', (rx - 1, y - 1, ricon + 2, ricon + 2))
        put(img, art, 'RowPicked' if picked else 'Row', (rx + bx, y + by, bw, bh))
        if i == 4:
            text(img, (rx + bx + 10, y + bh / 2), name, GOLD, 11, 'ls')
            text(img, (rx + bx + 10, y + bh / 2 + 1), 'Currently worn', GREY, 9, 'la')
        else:
            text(img, (rx + bx + 10, y + bh / 2), name, GOLD, 11, 'lm')
    nx, ny, nw, nh = L['newOutfit']
    put(img, art, 'ButtonDark', L['newOutfit'])
    put(img, art, 'Plus', (nx + 10, ny + (nh - 13) // 2, 13, 13))
    text(img, (nx + 28, ny + nh / 2), 'New Outfit', GREEN, 11, 'lm')
    text(img, (nx + nw - 10, ny + nh / 2), f'{len(names)} / 20', GREY, 10, 'rm')
    sx, sy, sw, sh = L['save']
    put(img, art, 'ButtonRed', L['save'])
    text(img, (sx + sw / 2, sy + sh / 2), 'Save Outfit', GOLD, 10, 'mm')
    mx, my, mw, mh = L['money']
    put(img, art, 'Box', L['money'])
    money(img, art, mx + mw - 4, my + mh / 2, 894, 52, 38)

    # middle: the character, tool buttons, slots, Apply
    mx, my, mw, mh = L['model']
    fig = figure(7, 4)
    fig = fig.resize((int(mh * 0.42), int(mh * 0.93)), Image.LANCZOS)
    img.alpha_composite(fig, (mx + (mw - fig.width) // 2, my + mh - fig.height - 6))
    tx, ty, tsize, tstep = L['tools']
    for i, g in enumerate(['GlyphZoomIn', 'GlyphZoomOut', 'GlyphTurnLeft', 'GlyphTurnRight', 'GlyphReset']):
        put(img, art, 'Tool', (tx + i * tstep, ty, tsize, tsize))
        put(img, art, g, (tx + i * tstep + 2, ty + 2, tsize - 4, tsize - 4))
    tx, ty, tsize, tstep = L['tools2']
    for i, g in enumerate(['GlyphClear', 'GlyphReset']):
        put(img, art, 'Tool', (tx + i * tstep, ty, tsize, tsize))
        put(img, art, g, (tx + i * tstep + 2, ty + 2, tsize - 4, tsize - 4))

    def slot(x, y, size, seed, applied=False, picked=False, pending=False, hidden=False, empty=False):
        if empty:
            im = Image.new('RGBA', (size - 2, size - 2), (30, 26, 24, 255))
        else:
            im = icon(size - 2, seed)
        img.alpha_composite(im, (x + 1, y + 1))
        put(img, art, 'SlotApplied' if applied else 'Slot', (x - 4, y - 4, size + 8, size + 8))
        if picked:
            put(img, art, 'SlotPicked', (x - 8, y - 8, size + 16, size + 16))
        if pending:
            put(img, art, 'Check', (x + size - 12, y - 8, 20, 20))
            put(img, art, 'Undo', (x - 9, y - 9, 16, 16))
        if hidden:
            put(img, art, 'Hidden', (x + size - 14, y + size - 12, 18, 18))

    x, y, size, step = L['slotsLeft']
    for i in range(7):
        slot(x, y + i * step, size, 20 + i, applied=i in (0, 3), picked=i == 0, pending=i == 3, hidden=i == 5,
             empty=i == 4)
    x, y, size, step = L['slotsRight']
    for i in range(4):
        slot(x, y + i * step, size, 30 + i, applied=i == 2)
    x, y, size, step = L['weapons']
    for i in range(3):
        slot(x + i * step, y, size, 40 + i, applied=i == 0, empty=i == 1)
    ax, ay, aw, ah = L['apply']
    put(img, art, 'ButtonRed', L['apply'])
    text(img, (ax + aw / 2, ay + ah / 2), 'Apply', GOLD, 11, 'mm')
    money(img, art, ax - 8, ay + ah / 2, 3, 12, 0)

    # right: tabs, search, Sources
    x, y, height, gap = L['tabs']
    for name, width in (('Items', 52), ('Sets', 54), ('Custom Sets', 70)):
        picked = name == tab
        put(img, art, 'TabPicked' if picked else 'Tab', (x, y - (2 if picked else 0), width, height + (2 if picked
                                                                                                     else 0)))
        text(img, (x + width / 2, y + height / 2 - (1 if picked else 0)), name, WHITE if picked else GOLD,
             11 if picked else 10, 'mm')
        x += width + gap
    sx, sy, sw, sh = L['search']
    put(img, art, 'Box', L['search'])
    put(img, art, 'Magnifier', (sx + 5, sy + (sh - 12) // 2, 12, 12))
    text(img, (sx + 20, sy + sh / 2), 'Search', GREY, 10, 'lm')
    return img


def decorate(art, img, L):
    """The window on a margin, with what sticks out of it: the portrait (a placeholder crest) and the close button."""
    W, H = img.size
    canvas = Image.new('RGBA', (W + MARGIN * 2, H + MARGIN * 2), (6, 4, 5, 255))
    canvas.alpha_composite(img, (MARGIN, MARGIN))
    px, py, psize = L['portrait']
    crest = Image.new('RGBA', (64, 64), (60, 20, 90, 255))
    d = ImageDraw.Draw(crest)
    d.polygon([(32, 6), (54, 20), (48, 56), (32, 62), (16, 56), (10, 20)], fill=(150, 60, 220, 255))
    d.polygon([(32, 16), (44, 24), (40, 48), (32, 52), (24, 48), (20, 24)], fill=(40, 10, 60, 255))
    canvas.alpha_composite(round_icon(crest, psize - 12), (px + 6 + MARGIN, py + 6 + MARGIN))
    put(canvas, art, 'PortraitRing', (px + MARGIN, py + MARGIN, psize, psize))
    cx, cy, csize = L['close']
    put(canvas, art, 'Close', (cx + MARGIN, cy + MARGIN, csize, csize))
    return canvas


def items(art, W, H, L):
    img = window(art, W, H, L, 'Items')
    sx, sy, sw, sh = L['sources']
    put(img, art, 'ButtonDark', L['sources'])
    text(img, (sx + sw / 2 - 5, sy + sh / 2), 'Sources', GOLD, 10, 'mm')
    put(img, art, 'Arrow', (sx + sw - 14, sy + (sh - 10) // 2, 10, 10))
    hx, hy, hw, hh = L['header']
    text(img, (hx, hy + hh / 2), 'Head', (247, 242, 230), 15, 'lm', bold=True)
    put(img, art, 'HeaderLine', L['headerLine'])
    cx, cy, cw, ch, step = L['chips']
    for i, label in enumerate(['Unassigned', 'Show Equipped Gear']):
        x = cx + i * step
        put(img, art, 'Chip', (x, cy, cw, ch))
        img.alpha_composite(round_icon(icon(64, 60 + i), ch + 2), (x - 3, cy - 1))
        put(img, art, 'ChipRing', (x - 5, cy - 3, ch + 6, ch + 6))
        text(img, (x + ch + 6, cy + ch / 2), label, GOLD, 10, 'lm')
    x0, y0, w, h, xs, ys = L['cells']
    for i in range(20):
        col, row = i % 5, i // 5
        x, y = x0 + col * xs, y0 + row * ys
        collected = i < 16
        put(img, art, 'Cell' if collected else 'CellMissing', (x, y, w, h))
        if i == 0:
            put(img, art, 'Hidden', (x + (w - 30) // 2, y + (h - 30) // 2, 30, 30))
        else:
            m = model_crop(100 + i, 'head', (w - 6, h - 6))
            if not collected:
                m = Image.alpha_composite(m, Image.new('RGBA', m.size, (5, 8, 15, 150)))
            img.alpha_composite(m, (x + 3, y + 3))
        if i == 6:
            put(img, art, 'CellPicked', (x - 4, y - 4, w + 8, h + 8))
        if i == 3:
            put(img, art, 'Eye', (x + w - 18, y + 3, 15, 15))
    px, py, psize, pstep = L['page']
    text(img, (px, py + psize / 2), 'Page 1 / 3', WHITE, 11, 'mm')
    put(img, art, 'PagePrevOff', (px + 50, py, psize, psize))
    put(img, art, 'PageNext', (px + 50 + pstep, py, psize, psize))
    return img


def cards(art, W, H, L, tab):
    img = window(art, W, H, L, tab)
    hx, hy, hw, hh = L['header']
    text(img, (hx, hy + hh / 2), tab, (247, 242, 230), 15, 'lm', bold=True)
    put(img, art, 'HeaderLine', L['headerLine'])
    x0, y0, w, h, xs, ys = L['cards']
    names = ['Absolution Regalia', 'Adamantite Battlegear', 'Aegis Battlegear', 'Battlegear of Wrath',
             'Bloodfang Armor', 'Cryptstalker Armor']
    for i in range(6):
        col, row = i % 3, i // 3
        x, y = x0 + col * xs, y0 + row * ys
        put(img, art, 'Cell', (x, y, w, h))
        fig = figure(200 + i, 3).resize((int((h - 46) * 0.45), h - 46), Image.LANCZOS)
        img.alpha_composite(fig, (x + (w - fig.width) // 2, y + 4))
        label = names[i] if tab == 'Sets' else ['Wanderer', 'Grim Harvest', 'Tidecaller', 'Rune Warden',
                                                 'Frostbound', 'Moonlit Hunt'][i]
        text(img, (x + w / 2, y + h - 30), label, GOLD, 9, 'mm')
        if tab == 'Sets':
            have, total = [(3, 8), (5, 5), (0, 5), (2, 8), (8, 8), (1, 9)][i]
            put(img, art, 'Bar', (x + 10, y + h - 16, w - 20, 9))
            put(img, art, 'BarFill', (x + 11, y + h - 15, max(1, (w - 22) * have // total), 7))
            text(img, (x + w / 2, y + h - 12), f'{have} / {total}', GREY, 8, 'mm')
        elif i == 0:
            put(img, art, 'CellPicked', (x - 4, y - 4, w + 8, h + 8))
    px, py, psize, pstep = L['page']
    text(img, (px, py + psize / 2), 'Page 1 / 80' if tab == 'Sets' else 'Page 1 / 2', WHITE, 11, 'mm')
    put(img, art, 'PagePrevOff', (px + 50, py, psize, psize))
    put(img, art, 'PageNext', (px + 50 + pstep, py, psize, psize))
    return img


def main(out, art, W, H, L, reference=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    shots = {'items': items(art, W, H, L), 'sets': cards(art, W, H, L, 'Sets'),
             'custom': cards(art, W, H, L, 'Custom Sets')}
    shots = {name: decorate(art, img, L) for name, img in shots.items()}
    W, H = shots['items'].size
    for name, img in shots.items():
        path = out / f'transmog_mock_{name}.png'
        img.convert('RGB').save(path)
        print(f'  {path}')
    if reference:
        ref = Image.open(reference).convert('RGBA').crop(REFERENCE_BOX).resize((W, H), Image.LANCZOS)
        mock = shots['items']
        pad = 16
        side = Image.new('RGBA', (W * 2 + pad * 3, H + pad * 2 + 20), (40, 40, 44, 255))
        side.alpha_composite(ref, (pad, pad + 20))
        side.alpha_composite(mock, (W + pad * 2, pad + 20))
        text(side, (pad, 4), 'reference (scaled to the window size)', WHITE, 12)
        text(side, (W + pad * 2, 4), 'Emberforge_Transmog (mockup: placeholder icons and models)', WHITE, 12)
        path = out / 'transmog_compare.png'
        side.convert('RGB').save(path)
        print(f'  {path}')
        stacked = Image.new('RGBA', (W + pad * 2, H * 2 + pad * 3), (40, 40, 44, 255))
        stacked.alpha_composite(ref, (pad, pad))
        stacked.alpha_composite(mock, (pad, H + pad * 2))
        path = out / 'transmog_compare_stacked.png'
        stacked.convert('RGB').save(path)
        print(f'  {path}')
