#!/usr/bin/env python3
"""Compose mockups of the Collections window's four tabs from the art build_collections_art.py draws, at the
positions Emberforge_Collections.lua puts each piece (LAYOUT below mirrors the add-on's numbers), with placeholder
icons and models and a stand-in serif for the game's Friz Quadrata. For comparing with reference screenshots only:
nothing here ships.

Usage: python3 build_collections_art.py --preview DIR   (writes DIR/collections_mock_<tab>.png)
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 703, 606
TAB_H = 32
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
GOLD, WHITE, GREEN, GREY = (255, 209, 0), (255, 255, 255), (30, 255, 0), (128, 128, 128)
BLUE_NAME = (0, 112, 221)

# The add-on's layout (top-left origin, y down; the Lua anchors TOPLEFT with negative y). Keep in step with
# Emberforge_Collections.lua's L table.
L = {
    'portrait': (-6, -6, 62),          # x, y, size (the ring; the portrait inside it is 0.84 of that)
    'close': (W - 26, 2, 24),
    'total': (72, 37, 128, 20),
    'random': (W - 40, 28, 34),
    'list': (5, 64, 263, 514),         # the list's inset
    'scroll': (270, 64, 16, 514),
    'display': (288, 64, W - 293, 514),
    'search': (14, 73, 148, 19),
    'filter': (168, 73, 88, 19),
    'rows': (10, 100, 46, 11),         # x, first row y, step, rows shown
    'icon': 37,
    'rowbody': (47, 2, 208, 42),       # x offset from the icon's left, y offset, w, h
    'mountbtn': (7, 582, 138, 20),
    'tabs': (10, W - 0, 4),
    # appearances
    'inset': (5, 64, W - 10, 536),
    'bar': (250, 40, 170, 14),
    'wsearch': (470, 38, 116, 19),
    'wfilter': (592, 38, 92, 19),
    'slots': (32, 86, 28),             # first x, y, size
    'cells': (66, 146, 82, 114, 94, 126),  # x, y, w, h, x step, y step
    'page': (W // 2, 551),
}
SLOT_X = [32, 66, 99, 131, 163, 197, 230, 283, 317, 349, 382, 436, 470]
DROPDOWN = (514, 89, 160, 20)


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def text(img, xy, s, color=GOLD, size=12, anchor='la', bold=False, shadow=True):
    d = ImageDraw.Draw(img)
    f = font(size, bold)
    if shadow:
        d.text((xy[0] + 1, xy[1] + 1), s, fill=(0, 0, 0), font=f, anchor=anchor)
    d.text(xy, s, fill=color, font=f, anchor=anchor)


def put(img, art, name, box):
    x, y, w, h = box
    piece = art[name].resize((w, h), Image.LANCZOS)
    img.alpha_composite(piece, (x, y))


def icon(size, seed):
    """A placeholder spell icon: a colored gradient with a shape."""
    rnd = random.Random(seed)
    base = [rnd.randint(40, 200) for _ in range(3)]
    im = Image.new('RGBA', (size, size))
    d = ImageDraw.Draw(im)
    for y in range(size):
        k = y / size
        d.line((0, y, size, y), fill=tuple(int(c * (1.1 - k * 0.6)) for c in base) + (255,))
    d.ellipse((size * 0.2, size * 0.15, size * 0.85, size * 0.8), fill=tuple(min(255, c + 60) for c in base[::-1]))
    return im


def horse(size):
    """A placeholder mount model: a dark horse silhouette."""
    w, h = size
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    body = (60, 62, 70, 255)
    d.ellipse((w * 0.22, h * 0.32, w * 0.78, h * 0.62), fill=body)
    for x in (0.28, 0.38, 0.62, 0.72):
        d.rectangle((w * x, h * 0.55, w * x + w * 0.05, h * 0.92), fill=body)
        d.ellipse((w * x - 4, h * 0.9, w * x + w * 0.05 + 4, h * 0.95), fill=(220, 220, 230, 255))
    d.polygon([(w * 0.66, h * 0.4), (w * 0.8, h * 0.08), (w * 0.9, h * 0.12), (w * 0.78, h * 0.45)], fill=body)
    d.ellipse((w * 0.78, h * 0.06, w * 0.94, h * 0.2), fill=body)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def head(size, seed):
    """A placeholder helm on a head."""
    rnd = random.Random(seed)
    w, h = size
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    metal = tuple(rnd.randint(70, 190) for _ in range(3)) + (255,)
    d.ellipse((w * 0.25, h * 0.25, w * 0.75, h * 0.75), fill=(200, 190, 200, 255))
    d.pieslice((w * 0.2, h * 0.15, w * 0.8, h * 0.75), 180, 360, fill=metal)
    d.polygon([(w * 0.2, h * 0.45), (w * 0.35, h * 0.45), (w * 0.3, h * 0.8)], fill=metal)
    d.polygon([(w * 0.8, h * 0.45), (w * 0.65, h * 0.45), (w * 0.7, h * 0.8)], fill=metal)
    d.rectangle((w * 0.38, h * 0.47, w * 0.62, h * 0.52), fill=(80, 200, 255, 255))
    d.rectangle((w * 0.2, h * 0.82, w * 0.8, h), fill=(40, 36, 40, 255))
    return im


def round_icon(im, size):
    """SetPortraitToTexture: the icon cut to a circle."""
    im = im.resize((size, size), Image.LANCZOS)
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def window(art, title, portrait_seed, picked_tab):
    canvas = Image.new('RGBA', (W + 30, H + TAB_H + 30), (40, 60, 80, 255))
    img = Image.new('RGBA', (W, H + TAB_H + 20), (0, 0, 0, 0))
    img.alpha_composite(art['Frame'].crop((0, 0, W, H)))
    x, y, s = L['portrait']
    inner = int(s * 0.84)
    img.alpha_composite(round_icon(icon(64, portrait_seed), inner), (x + (s - inner) // 2, y + (s - inner) // 2))
    put(img, art, 'PortraitRing', (x, y, s, s))
    text(img, (W // 2, 12), title, GOLD, 12, 'mm')
    cx, cy, cs = L['close']
    put(img, art, 'Close', (cx, cy - 1, cs, cs))
    names = ['Mounts', 'Pet Journal', 'Heirlooms', 'Appearances']
    tx = 12
    for i, n in enumerate(names):
        tw = int(font(11).getlength(n)) + 34
        picked = i == picked_tab
        put(img, art, 'TabPicked' if picked else 'Tab', (tx, H - 2, tw, TAB_H + (4 if picked else 0)))
        text(img, (tx + tw // 2, H + 13 + (2 if picked else 0)), n, WHITE if picked else GOLD, 11, 'mm')
        tx += tw + 2
    return canvas, img


def finish(canvas, img, path):
    canvas.alpha_composite(img, (15, 15))
    canvas.convert('RGB').save(path)
    print(f'  {path}')


def journal(art, out, kind):
    """Mounts and the Pet Journal share the list-and-display layout."""
    title = {'mounts': 'Mounts', 'pets': 'Pet Journal'}[kind]
    tab = ['mounts', 'pets'].index(kind)
    canvas, img = window(art, title, 3 + tab, tab)
    names = {
        'mounts': ['Acherus Deathcharger', 'Amani War Bear', 'Armored Brown Bear', 'Black War Raptor',
                   'Blazing Champion\'s Wings', 'Bronze Drake', 'Brown Horse', 'Cenarion War Hippogryph',
                   'Chestnut Mare', 'Deathcharger', 'Dreadsteed', 'Ebon Gryphon'],
        'pets': ['Ammen Vale Lashling', 'Baby Blizzard Bear', 'Black Tabby Cat', 'Blue Moth', 'Bombay Cat',
                 'Brown Prairie Dog', 'Calico Cat', 'Cockatiel', 'Crimson Snake', 'Disgusting Oozeling',
                 'Dragon Kite', 'Ethereal Soul-Trader'],
    }[kind]
    owned = {0, 1, 2, 3, 4, 5, 6}         # favorites, then the rest of yours, then the others
    favorites = {0, 1}

    # totals and the random favorite button
    tx, ty, tw, th = L['total']
    put(img, art, 'Box', (tx, ty, tw, th))
    label = {'mounts': 'Total Mounts', 'pets': 'Total Pets'}[kind]
    text(img, (tx + 10, ty + th // 2), label, GOLD, 10, 'lm')
    text(img, (tx + tw - 10, ty + th // 2), str(len(owned)), WHITE, 10, 'rm')
    rx, ry, rs = L['random']
    put(img, art, 'IconFrameGold', (rx - 2, ry - 2, rs + 4, rs + 4))
    img.alpha_composite(icon(rs - 4, 77).resize((rs - 4, rs - 4)), (rx + 2, ry + 2))
    what = 'Mount' if kind == 'mounts' else 'Pet'
    text(img, (rx - 8, ry + 9), 'Summon Random', WHITE, 11, 'rm')
    text(img, (rx - 8, ry + 23), f'Favorite {what}', WHITE, 11, 'rm')

    # the list's inset, search and filter
    lx, ly, lw, lh = L['list']
    ImageDraw.Draw(img).rectangle((lx, ly, lx + lw, ly + lh), fill=(10, 9, 8, 255), outline=(2, 2, 2, 255))
    sx, sy, sw, sh = L['search']
    put(img, art, 'Box', (sx, sy, sw, sh))
    put(img, art, 'Magnifier', (sx + 5, sy + 2, 14, 14))
    text(img, (sx + 22, sy + sh // 2), 'Search', GREY, 10, 'lm', shadow=False)
    fx, fy, fw, fh = L['filter']
    put(img, art, 'ButtonGrey', (fx, fy, fw, fh))
    text(img, (fx + fw // 2 - 4, fy + fh // 2), 'Filter', GOLD, 10, 'mm')
    put(img, art, 'Arrow', (fx + fw - 16, fy + 2, 14, 14))

    rx, ry, step, shown = L['rows']
    isz = L['icon']
    bx, by, bw, bh = L['rowbody']
    under = img.copy()       # the list clips its last row at the inset's bottom
    for i in range(shown):
        y = ry + i * step
        n = names[i]
        have = i in owned
        put(img, art, 'RowPicked' if i == 0 else 'Row', (rx + bx, y + by - 2, bw, bh + 4))
        ic = icon(isz, i * 13 + tab)
        if not have:
            ic = Image.blend(ic, Image.new('RGBA', ic.size, (30, 30, 30, 255)), 0.55)
        img.alpha_composite(ic, (rx, y + 3))
        put(img, art, 'IconFrame', (rx - 1, y + 2, isz + 2, isz + 2))
        if i in favorites:
            put(img, art, 'Star', (rx - 6, y - 3, 18, 18))
        f = font(12)
        color = GOLD if have else GREY
        words, line, lines = n.split(), '', []
        for wd in words:
            if f.getlength((line + ' ' + wd).strip()) > bw - 20:
                lines.append(line)
                line = wd
            else:
                line = (line + ' ' + wd).strip()
        lines.append(line)
        cy = y + by + bh // 2 - (len(lines) - 1) * 7
        for k, ln in enumerate(lines):
            text(img, (rx + bx + 9, cy + k * 14), ln, color, 12, 'lm')
    bottom = ly + lh
    img.paste(under.crop((0, bottom, lx + lw + 1, H)), (0, bottom))

    # the scroll bar
    scx, scy, scw, sch = L['scroll']
    put(img, art, 'ScrollTrack', (scx, scy + 14, scw, sch - 28))
    put(img, art, 'ScrollUp', (scx, scy, scw, scw))
    put(img, art, 'ScrollDown', (scx, scy + sch - scw, scw, scw))
    put(img, art, 'ScrollThumb', (scx + 1, scy + 18, scw - 2, 22))

    # the display
    dx, dy, dw, dh = L['display']
    put(img, art, 'MountBackdrop', (dx, dy, dw, dh))
    ImageDraw.Draw(img).rectangle((dx, dy, dx + dw, dy + dh), outline=(4, 2, 2, 255))
    img.alpha_composite(icon(34, tab), (dx + 28, dy + 34))
    put(img, art, 'IconFrame', (dx + 27, dy + 33, 36, 36))
    text(img, (dx + 74, dy + 51), names[0], WHITE, 15, 'lm')
    src = {'mounts': ('Vendor:', 'Dread Commander Thalanor'), 'pets': ('Vendor:', 'Breanni')}[kind]
    text(img, (dx + 26, dy + 82), src[0], GOLD, 11)
    text(img, (dx + 26 + int(font(11).getlength(src[0])) + 4, dy + 82), src[1], WHITE, 11)
    flavor = {'mounts': ['Some horses merely adopt the dark. This horse was', 'born in it, molded by it.'],
              'pets': ['Does not like to be held for very long.']}[kind]
    for k, ln in enumerate(flavor):
        text(img, (dx + 26, dy + 96 + k * 13), ln, GOLD, 11)
    model = horse((300, 300)) if kind == 'mounts' else horse((160, 160))
    img.alpha_composite(model, (dx + dw // 2 - model.width // 2, dy + dh - 40 - model.height))
    for k, name in enumerate(('RotateLeft', 'RotateRight')):
        put(img, art, name, (dx + dw // 2 - 30 + k * 34, dy + dh - 34, 26, 26))

    mx, my, mw, mh = L['mountbtn']
    put(img, art, 'ButtonGrey', (mx, my, mw, mh))
    btn = {'mounts': 'Mount', 'pets': 'Summon'}[kind]
    text(img, (mx + mw // 2, my + mh // 2), btn, GOLD, 11, 'mm')
    finish(canvas, img, out / f'collections_mock_{kind}.png')


def stone_inset(art, img):
    ix, iy, iw, ih = L['inset']
    put(img, art, 'Stone', (ix, iy, iw, ih))
    ImageDraw.Draw(img).rectangle((ix, iy, ix + iw, iy + ih), outline=(4, 3, 2, 255))
    corner = art['Corner'].resize((96, 96), Image.LANCZOS)
    img.alpha_composite(corner, (ix + iw - 96 - 2, iy + ih - 96 - 2))
    img.alpha_composite(corner.transpose(Image.FLIP_LEFT_RIGHT), (ix + 2, iy + ih - 96 - 2))


def bar_and_search(art, img, have, total, with_filter=True):
    bx, by, bw, bh = L['bar']
    put(img, art, 'Bar', (bx, by, bw, bh))
    put(img, art, 'BarFill', (bx + 2, by + 2, max(2, int((bw - 4) * have / total)), bh - 4))
    text(img, (bx + bw // 2, by + bh // 2), f'{have}/{total}', WHITE, 10, 'mm')
    sx, sy, sw, sh = L['wsearch']
    put(img, art, 'Box', (sx, sy, sw, sh))
    put(img, art, 'Magnifier', (sx + 5, sy + 2, 14, 14))
    text(img, (sx + 22, sy + sh // 2), 'Search', GREY, 10, 'lm', shadow=False)
    if with_filter:
        fx, fy, fw, fh = L['wfilter']
        put(img, art, 'ButtonGrey', (fx, fy, fw, fh))
        text(img, (fx + fw // 2 - 4, fy + fh // 2), 'Filter', GOLD, 10, 'mm')
        put(img, art, 'Arrow', (fx + fw - 16, fy + 2, 14, 14))


def page_buttons(art, img, label, first):
    px, py = L['page']
    text(img, (px - 22, py), label, WHITE, 12, 'mm')
    put(img, art, 'PagePrevOff' if first else 'PagePrev', (px + 28, py - 11, 22, 22))
    put(img, art, 'PageNext', (px + 54, py - 11, 22, 22))


def heirlooms(art, out):
    """Item cards by kind of piece, three to a line (the add-on's CARD_* numbers)."""
    canvas, img = window(art, 'Heirlooms', 7, 2)
    stone_inset(art, img)
    bar_and_search(art, img, 3, 39, with_filter=False)
    groups = [('Head', ["Tolvir Hero's Headguard"]),
              ('Shoulder', ["Champion Herod's Shoulder", 'Polished Spaulders of Valor',
                            'Preened Ironfeather Shoulders', 'Mystical Pauldrons of Elements',
                            'Stained Shadowcraft Spaulders', 'Tattered Dreadmist Mantle']),
              ('Chest', ['Champion\'s Deathdealer Breastplate', 'Mystical Vest of Elements',
                         'Polished Breastplate of Valor']),
              ('Trinkets', ['Discerning Eye of the Beast', 'Swift Hand of Justice'])]
    y, n = 100, 0
    for label, names in groups:
        text(img, (36, y + 4), label, GOLD, 15)
        y += 26
        for first in range(0, len(names), 3):
            for col, name in enumerate(names[first:first + 3]):
                x = 36 + col * 214
                have = n in (0, 2, 7)
                ic = icon(36, 300 + n)
                if not have:
                    ic = Image.blend(ic, Image.new('RGBA', ic.size, (40, 40, 40, 255)), 0.6)
                img.alpha_composite(ic, (x + 4, y + 4))
                put(img, art, 'IconFrameGold', (x + 1, y + 1, 42, 42))
                f = font(11)
                words, line, lines = name.split(), '', []
                for wd in words:
                    if f.getlength((line + ' ' + wd).strip()) > 146:
                        lines.append(line)
                        line = wd
                    else:
                        line = (line + ' ' + wd).strip()
                lines.append(line)
                for k, ln in enumerate(lines):
                    text(img, (x + 50, y + 22 + (k - (len(lines) - 1) / 2) * 13), ln,
                         (230, 204, 128) if have else GREY, 11, 'lm')
                n += 1
            y += 50
    page_buttons(art, img, 'Page 1 / 2', True)
    finish(canvas, img, out / 'collections_mock_heirlooms.png')


def appearances(art, out):
    canvas, img = window(art, 'Appearances', 99, 3)
    stone_inset(art, img)
    bar_and_search(art, img, 10, 338)

    _, sy, ss = L['slots']
    for k, x in enumerate(SLOT_X):
        ic = round_icon(icon(32, 200 + k), ss - 6)
        img.alpha_composite(ic, (x + 3, sy + 3))
        put(img, art, 'SlotRingPicked' if k == 0 else 'SlotRing', (x, sy, ss, ss))
    ddx, ddy, ddw, ddh = DROPDOWN
    put(img, art, 'Box', (ddx, ddy, ddw - 20, ddh))
    put(img, art, 'DropArrow', (ddx + ddw - 22, ddy, ddh, ddh))

    cx, cy, cw, ch, xs, ys = L['cells']
    for r in range(3):
        for c in range(6):
            n = r * 6 + c
            have = n in (0, 1, 2, 6, 7, 8, 9)
            x, y = cx + c * xs, cy + r * ys
            put(img, art, 'Cell' if have else 'CellMissing', (x, y, cw, ch))
            model = head((cw - 8, ch - 12), n)
            if not have:
                model = Image.blend(model, Image.new('RGBA', model.size, (40, 50, 70, 0)), 0.45)
            img.alpha_composite(model, (x + 4, y + 8))
            if n == 8:
                put(img, art, 'CellPicked', (x - 4, y - 4, cw + 8, ch + 8))

    page_buttons(art, img, 'Page 1 / 19', True)

    # the tooltip over the picked cell's row
    tip = Image.new('RGBA', (252, 140), (0, 0, 0, 0))
    ImageDraw.Draw(tip).rounded_rectangle((0, 0, 251, 139), 4, fill=(8, 8, 16, 235), outline=(140, 140, 150, 255))
    text(tip, (8, 6), 'Reinforced Crash Helmet', BLUE_NAME, 12)
    text(tip, (8, 21), 'Collected', GREEN, 11)
    text(tip, (8, 44), 'Other items using this appearance:', GOLD, 11)
    rows = [('Reinforced Crash Helmet', 'Collected', BLUE_NAME, GREEN), ('Thunderpeak Greathelm', 'Quest', BLUE_NAME,
            WHITE), ('Thunderpeak Faceguard', 'Quest', BLUE_NAME, WHITE), ('Ettinbone Helm', 'World Drop',
                                                                         GREEN, WHITE)]
    for k, (n, s, nc, sc) in enumerate(rows):
        if k == 0:
            put(tip, art, 'Arrow', (8, 60, 9, 9))
        text(tip, (18, 58 + k * 13), n, nc, 11)
        text(tip, (244, 58 + k * 13), s, sc, 11, 'ra')
        _ = k
    text(tip, (8, 118), 'Press Tab to cycle through items.', GREY, 10)
    img.alpha_composite(tip, (cx + 2 * xs + cw + 6, cy - 30))
    finish(canvas, img, out / 'collections_mock_appearances.png')


def main(out, art):
    out.mkdir(parents=True, exist_ok=True)
    print(f'Collections mockups -> {out}')
    for kind in ('mounts', 'pets'):
        journal(art, out, kind)
    heirlooms(art, out)
    appearances(art, out)


if __name__ == '__main__':
    raise SystemExit('run build_collections_art.py --preview DIR')
