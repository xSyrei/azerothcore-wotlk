#!/usr/bin/env python3
"""Build the Emberforge Meter's art: AddOns/Emberforge_Meter/Art/.

The meter is flat (its bars and panels are the game's plain white texture, tinted), so the only art is its glyphs:
white on transparent, tinted in game (SetVertexColor). Each is a 32x32 TGA drawn here (PIL) at 4x and scaled down:
Mode (three bars of falling length), Segment (a clock), Report (a speech bubble), Reset (a bin), Close (a cross),
Grip (dots in a corner), Settings (a cog), Lock and Unlock (a padlock, shut and open), Arrow (a submenu's
pointer), Down (a dropdown's) and Check (a tick).

`python3 build_meter_art.py --preview DIR [--scale N] [--compare PNG]` also draws the windows as they look in game,
at N times the size the client shows at a UI scale of 1 with the default settings (main.png: Damage Done, the cursor
over it so its lock button and grip show, and with --compare an in-game screenshot of the meter (its right part,
scaled to match) beside it; joined.png: Healing Done and Damage Done joined; menu.png: the mode menu open on Damage
with its submenu; tooltip.png: the live tooltip beside a hovered row; breakdown.png: one Hero's abilities, targets
and the detail of the selected one; bars.png and text.png: the settings window on its Bars and Text pages, with the
preview). The layout below is copied from Widgets.lua, Tooltip.lua, Window.lua, Breakdown.lua and Options.lua; the
rows use the add-on's own Barlow Semi Condensed (Fonts/), the game's fonts are stood in for (Arial Narrow: Liberation
Sans narrowed; Friz Quadrata: Marcellus) and spell icons are placeholders.

Usage: python3 build_meter_art.py [--preview DIR] [--scale N] [--compare PNG]
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / 'AddOns' / 'Emberforge_Meter' / 'Art'
SIZE, SS = 32, 4


def glyph(draw_fn):
    big = Image.new('L', (SIZE * SS, SIZE * SS), 0)
    draw_fn(ImageDraw.Draw(big), SIZE * SS)
    alpha = big.resize((SIZE, SIZE), Image.LANCZOS)
    image = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    image.putalpha(alpha)
    return image


def draw_mode(d, s):
    u = s / 32
    for i, length in enumerate((24, 18, 11)):
        y = (7 + i * 7) * u
        d.rounded_rectangle((4 * u, y, (4 + length) * u, y + 4.5 * u), radius=1.5 * u, fill=255)


def draw_segment(d, s):
    u = s / 32
    d.ellipse((4 * u, 4 * u, 28 * u, 28 * u), outline=255, width=int(3 * u))
    d.line((16 * u, 16 * u, 16 * u, 9 * u), fill=255, width=int(3 * u))
    d.line((16 * u, 16 * u, 21 * u, 19 * u), fill=255, width=int(3 * u))


def draw_report(d, s):
    u = s / 32
    d.rounded_rectangle((3 * u, 5 * u, 29 * u, 22 * u), radius=5 * u, fill=255)
    d.polygon([(9 * u, 20 * u), (8 * u, 28 * u), (16 * u, 21 * u)], fill=255)
    for x in (10, 16, 22):
        d.ellipse(((x - 1.8) * u, 11.7 * u, (x + 1.8) * u, 15.3 * u), fill=0)


def draw_reset(d, s):
    u = s / 32
    d.rounded_rectangle((7 * u, 9 * u, 25 * u, 29 * u), radius=2 * u, fill=255)
    d.rectangle((5 * u, 6 * u, 27 * u, 8.5 * u), fill=255)
    d.rectangle((12.5 * u, 3 * u, 19.5 * u, 6 * u), fill=255)
    for x in (12, 16, 20):
        d.rectangle(((x - 1) * u, 12 * u, (x + 1) * u, 26 * u), fill=0)


def draw_close(d, s):
    u = s / 32
    d.line((7 * u, 7 * u, 25 * u, 25 * u), fill=255, width=int(4 * u))
    d.line((25 * u, 7 * u, 7 * u, 25 * u), fill=255, width=int(4 * u))


def draw_grip(d, s):
    u = s / 32
    for row in range(3):
        for col in range(row + 1):
            cx, cy = (26 - col * 8) * u, (10 + row * 8) * u
            d.rectangle((cx - 2.5 * u, cy - 2.5 * u, cx + 2.5 * u, cy + 2.5 * u), fill=255)


def draw_settings(d, s):
    """A cog: eight teeth round a ring."""
    u = s / 32
    c = 16 * u
    for i in range(8):
        a = math.pi * 2 * i / 8
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        pts = [(c + dx * 9 * u + px * 2.6 * u, c + dy * 9 * u + py * 2.6 * u),
               (c + dx * 14.5 * u + px * 2.0 * u, c + dy * 14.5 * u + py * 2.0 * u),
               (c + dx * 14.5 * u - px * 2.0 * u, c + dy * 14.5 * u - py * 2.0 * u),
               (c + dx * 9 * u - px * 2.6 * u, c + dy * 9 * u - py * 2.6 * u)]
        d.polygon(pts, fill=255)
    d.ellipse((c - 10.5 * u, c - 10.5 * u, c + 10.5 * u, c + 10.5 * u), fill=255)
    d.ellipse((c - 4.5 * u, c - 4.5 * u, c + 4.5 * u, c + 4.5 * u), fill=0)


def draw_lock(d, s, open_=False):
    u = s / 32
    shift = 7 * u if open_ else 0
    d.arc((9 * u + shift, 3 * u - (3 * u if open_ else 0), 23 * u + shift, 19 * u - (3 * u if open_ else 0)), 180,
          360, fill=255, width=int(3.2 * u))
    top = 11 * u - (3 * u if open_ else 0)
    d.line((9 * u + shift + 1.6 * u, top, 9 * u + shift + 1.6 * u, 15 * u), fill=255, width=int(3.2 * u))
    if not open_:
        d.line((23 * u - 1.6 * u, top, 23 * u - 1.6 * u, 15 * u), fill=255, width=int(3.2 * u))
    d.rounded_rectangle((6 * u, 14 * u, 26 * u, 29 * u), radius=2.5 * u, fill=255)
    d.ellipse((14 * u, 18 * u, 18 * u, 22 * u), fill=0)
    d.rectangle((15 * u, 21 * u, 17 * u, 25 * u), fill=0)


def draw_unlock(d, s):
    draw_lock(d, s, True)


def draw_arrow(d, s):
    u = s / 32
    d.polygon([(10 * u, 5 * u), (24 * u, 16 * u), (10 * u, 27 * u)], fill=255)


def draw_down(d, s):
    u = s / 32
    d.polygon([(5 * u, 10 * u), (27 * u, 10 * u), (16 * u, 24 * u)], fill=255)


def draw_check(d, s):
    u = s / 32
    d.line([(5 * u, 17 * u), (13 * u, 25 * u), (27 * u, 7 * u)], fill=255, width=int(4.5 * u), joint='curve')


GLYPHS = {'Mode': draw_mode, 'Segment': draw_segment, 'Report': draw_report, 'Reset': draw_reset,
          'Close': draw_close, 'Grip': draw_grip, 'Settings': draw_settings, 'Lock': draw_lock,
          'Unlock': draw_unlock, 'Arrow': draw_arrow, 'Down': draw_down, 'Check': draw_check}
ART = {}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in GLYPHS.items():
        ART[name] = glyph(fn)
        ART[name].save(OUT / f'{name}.tga')
        print(f'  {name}.tga {SIZE}x{SIZE}')



# --- preview -------------------------------------------------------------------------------------------------------

# Keep in step with Widgets.lua (S), Window.lua, Breakdown.lua and Options.lua: sizes in game pixels, colours 0..1.
TITLE_H, PAD, ROW_H, ROW_GAP = 22, 2, 20, 1
BUTTON, BUTTON_GAP = 14, 4
TEXT_SIZE, TITLE_SIZE, CLOCK_SIZE = 13, 13, 12
# Settings.lua's defaults: the Bars page (brightness, saturation, opacity, track) and the row text (white, a thin
# outline and a shadow at 80%, the rank and brackets muted).
BAR_BRIGHT, BAR_SAT, BAR_ALPHA, TRACK = 0.6, 1.0, 0.85, 0.05
ROW_WHITE, ROW_MUTED, ROW_SHADOW = (1, 1, 1), (0.80, 0.78, 0.74), 0.8
MENU_ROW, MENU_ICON = 20, 16
METER_W = 300
METER_H = TITLE_H + PAD * 2 + 8 * ROW_H + 7 * ROW_GAP + 2
C = {
    'back': (0.035, 0.032, 0.03, 0.8), 'edge': (0.22, 0.21, 0.20, 0.95), 'title_back': (0.0, 0.0, 0.0, 0.55),
    'title_line': (1, 1, 1, 0.07), 'row_back': (1, 1, 1, 0.035), 'white': (0.97, 0.96, 0.93),
    'muted': (0.78, 0.75, 0.70), 'gold': (1.0, 0.82, 0.38), 'muted_code': (0xd8 / 255, 0xd3 / 255, 0xca / 255),
    'title_muted': (0xcf / 255, 0xc9 / 255, 0xbf / 255), 'glyph': (0.86, 0.84, 0.80, 0.75),
    'panel_back': (0.045, 0.042, 0.04, 0.96), 'panel_edge': (0.26, 0.25, 0.23, 1),
    'highlight': (1.0, 0.82, 0.38, 0.22), 'disabled': (0.5, 0.48, 0.45),
}
SELF_COLOR = (0.98, 0.72, 0.24)
PALETTE = [
    (0.24, 0.58, 0.86), (0.22, 0.68, 0.46), (0.58, 0.40, 0.86), (0.84, 0.32, 0.40),
    (0.48, 0.68, 0.22), (0.16, 0.62, 0.66), (0.78, 0.42, 0.68), (0.40, 0.50, 0.88),
    (0.74, 0.58, 0.28), (0.30, 0.58, 0.36), (0.88, 0.48, 0.26), (0.42, 0.62, 0.78),
]
SCHOOLS = {1: ('Physical', 0.80, 0.70, 0.55), 2: ('Holy', 1.00, 0.88, 0.45), 4: ('Fire', 1.00, 0.42, 0.14),
           8: ('Nature', 0.42, 0.85, 0.30), 16: ('Frost', 0.45, 0.75, 1.00), 32: ('Shadow', 0.62, 0.40, 0.95),
           64: ('Arcane', 0.98, 0.52, 0.92)}
MIXED = ('Mixed', 0.30, 0.85, 0.78)

NARROW = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
SERIF = str(HERE / 'AddOns' / 'Emberforge_Runes' / 'Fonts' / 'Marcellus-Regular.ttf')
FONTS = HERE / 'AddOns' / 'Emberforge_Meter' / 'Fonts'
BARLOW = str(FONTS / 'BarlowSemiCondensed-Regular.ttf')
BARLOW_BOLD = str(FONTS / 'BarlowSemiCondensed-Bold.ttf')
OPEN_SANS = str(FONTS / 'OpenSans-Regular.ttf')
ARIALN_WIDTH = 0.82                     # Arial Narrow against Arial


def name_color(name, mine=False):
    if mine:
        return SELF_COLOR
    h = 7
    for ch in name.encode():
        h = (h * 31 + ch) % 2147483647
    return PALETTE[h % len(PALETTE)]


def school_color(school):
    return SCHOOLS.get(school, MIXED)[1:]


def school_bar(school):
    """Widgets.lua's M.SchoolBar: the school's colour a little deeper, for white text on top."""
    return tuple(x * 0.74 for x in school_color(school))


def bar_color(color, bright=BAR_BRIGHT, sat=BAR_SAT, alpha=BAR_ALPHA):
    """Settings.lua's M.BarColor: saturation towards the colour's grey, then brightness; the fill's alpha."""
    grey = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
    out = [min(1, max(0, (grey + (x - grey) * sat) * bright)) for x in color[:3]]
    return tuple(out) + (alpha,)


def abbrev(v):
    if abs(v) >= 1e9:
        return f'{v / 1e9:.2f}B'
    if abs(v) >= 1e6:
        return f'{v / 1e6:.2f}M'
    if abs(v) >= 1e3:
        return f'{v / 1e3:.1f}K'
    return f'{int(v)}'


def rgba(c, a=None):
    if a is None:
        a = c[3] if len(c) > 3 else 1
    return tuple(int(round(x * 255)) for x in c[:3]) + (int(round(a * 255)),)


class Canvas:
    def __init__(self, w, h, scale):
        self.k = scale
        self.img = Image.new('RGBA', (w * scale, h * scale))
        top, bottom = (34, 40, 32), (16, 19, 17)        # a dim night scene behind the translucency
        d = ImageDraw.Draw(self.img)
        for y in range(h * scale):
            t = y / (h * scale)
            d.line((0, y, w * scale, y), fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))

    def rect(self, x, y, w, h, color):
        k = self.k
        if w <= 0 or h <= 0:
            return
        layer = Image.new('RGBA', (max(1, round(w * k)), max(1, round(h * k))), color)
        self.img.alpha_composite(layer, (round(x * k), round(y * k)))

    def border(self, x, y, w, h, color):
        self.rect(x, y, w, 1, color)
        self.rect(x, y + h - 1, w, 1, color)
        self.rect(x, y, 1, h, color)
        self.rect(x + w - 1, y, 1, h, color)

    def panel(self, x, y, w, h, back=None, edge=None):
        self.rect(x, y, w, h, rgba(back or C['panel_back']))
        self.border(x, y, w, h, rgba(edge or C['panel_edge']))

    def _layer(self, s, size, color, font, narrow, outline=0, shadow=1.0):
        """outline: 0, 1 (OUTLINE) or 2 (THICKOUTLINE) game pixels; shadow: the (1, -1) shadow's alpha."""
        k = self.k
        f = ImageFont.truetype(font, round(size * k))
        box = f.getbbox(s or ' ')
        pad = k * (outline + 1)
        tw, th = max(1, box[2]) + pad, round(size * k * 1.6)
        layer = Image.new('RGBA', (tw + pad, th + pad), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        stroke = max(1, round(outline * k * 0.6)) if outline else 0
        ox = stroke
        if shadow > 0:
            ld.text((ox + k, th // 2 + k), s, font=f, fill=(0, 0, 0, int(255 * shadow)), anchor='lm',
                    stroke_width=stroke, stroke_fill=(0, 0, 0, int(255 * shadow)))
        ld.text((ox, th // 2), s, font=f, fill=rgba(color), anchor='lm', stroke_width=stroke,
                stroke_fill=(0, 0, 0, 255))
        return layer.resize((max(1, round(layer.width * narrow)), layer.height), Image.LANCZOS), th

    def width(self, pieces, size, font=NARROW, narrow=ARIALN_WIDTH, outline=0, shadow=1.0):
        return sum(self._layer(s, size, c, font, narrow, outline, shadow)[0].width for s, c in pieces) / self.k

    def parts(self, x, y, pieces, size, font=NARROW, anchor='l', narrow=ARIALN_WIDTH, max_w=None, outline=0,
              shadow=1.0):
        """(text, colour) pieces in a row, vertical centre at y; anchor l, r or c. Returns the width drawn.
        Too wide for max_w: the last piece is cut and ends in "...", as the game does (no wrapping)."""
        k = self.k
        layers = [self._layer(s, size, c, font, narrow, outline, shadow) for s, c in pieces]
        width = sum(layer.width for layer, _ in layers)
        if max_w is not None and width > max_w * k and len(pieces[-1][0]) > 1:
            text, color = pieces[-1]
            base = text[:-3] if text.endswith('...') else text
            return self.parts(x, y, pieces[:-1] + [(base[:-1].rstrip() + '...', color)], size, font, anchor,
                              narrow, max_w, outline, shadow)
        px = round(x * k) - (0 if anchor == 'l' else width if anchor == 'r' else width // 2)
        for layer, th in layers:
            self.img.alpha_composite(layer, (px, round(y * k) - th // 2))
            px += layer.width
        return width / k

    def text(self, x, y, s, size, color, font=NARROW, anchor='l', narrow=ARIALN_WIDTH, max_w=None, outline=0,
             shadow=1.0):
        return self.parts(x, y, [(s, color)], size, font, anchor, narrow, max_w, outline, shadow)

    def top_text(self, x, y, s, size, color, font=NARROW, anchor='l', max_w=None):
        """A FontString anchored by its top (TOPLEFT): its line's centre sits about 0.65 size lower."""
        narrow = ARIALN_WIDTH if font == NARROW else 1.0
        return self.text(x, y + size * 0.65, s, size, color, font, anchor, narrow, max_w)

    def paste(self, image, x, y, w, h, tint=None):
        k = self.k
        piece = image.resize((round(w * k), round(h * k)), Image.LANCZOS)
        if tint is not None:
            colored = Image.new('RGBA', piece.size, rgba(tint))
            a = tint[3] if len(tint) > 3 else 1
            colored.putalpha(piece.getchannel('A').point(lambda v: int(v * a)))
            piece = colored
        self.img.alpha_composite(piece, (round(x * k), round(y * k)))

    def icon(self, x, y, size, school, letter, inset=True):
        """A placeholder spell icon (border cropped), lit in the school's colour with a letter; in a dark inset."""
        k = self.k
        if inset:
            self.rect(x, y, size, size, (0, 0, 0, int(255 * 0.9)))
            x, y, size = x + 1, y + 1, size - 2
        n = round(size * k)
        r, g, b = school_color(school)
        tile = Image.new('RGBA', (n, n))
        td = ImageDraw.Draw(tile)
        for i in range(n):
            t = i / n
            td.line((0, i, n, i), fill=(int(255 * r * (0.85 - 0.5 * t)), int(255 * g * (0.85 - 0.5 * t)),
                                        int(255 * b * (0.85 - 0.5 * t)), 255))
        f = ImageFont.truetype(SERIF, max(6, round(size * k * 0.6)))
        td.text((n / 2, n / 2), letter, font=f, fill=(255, 246, 225, 225), anchor='mm')
        self.img.alpha_composite(tile, (round(x * k), round(y * k)))


# The meter ---------------------------------------------------------------------------------------------------------

# The row text's look (the Text page's defaults): Barlow Semi Condensed, a thin outline, a shadow.
ROW_TEXT = {'font': BARLOW, 'narrow': 1.0, 'outline': 1, 'shadow': ROW_SHADOW}


def bar_row(c, x, y, w, frac, color, rank, name, main, extra, school, letter, selected=False, rh=ROW_H,
            look=None, text=None):
    """Widgets.lua's row: track, icon in its inset, the bar (M.BarColor), rank and name left, value right.
    look: the Bars page (bright, sat, alpha, track, icons); text: the row text style (font, size, outline...)."""
    look = look or {}
    t = dict(ROW_TEXT, size=TEXT_SIZE, white=ROW_WHITE, muted=ROW_MUTED)
    t.update(text or {})
    c.rect(x, y, w, rh, rgba((1, 1, 1, look.get('track', TRACK))))
    if look.get('icons', True):
        c.icon(x, y, rh, school, letter)
        bx, bw = x + rh + 1, w - rh - 1
    else:
        bx, bw = x, w
    c.rect(bx, y, bw * frac, rh, rgba(bar_color(color, look.get('bright', BAR_BRIGHT), look.get('sat', BAR_SAT),
                                                look.get('alpha', BAR_ALPHA))))
    if selected:
        c.border(x, y, w, rh, rgba(C['gold']))
    mc = t['muted']
    kw = {'font': t['font'], 'narrow': t['narrow'], 'outline': t['outline'], 'shadow': t['shadow']}
    pieces = [(main, t['white'])] + ([(' ' + extra, mc)] if extra else [])
    rw = c.parts(bx + bw - 4, y + rh / 2, pieces, t['size'], anchor='r', **kw)
    left = ([(f'{rank}. ', mc)] if rank else []) + [(name, t['white'])]
    c.parts(bx + 4, y + rh / 2, left, t['size'], max_w=bw - 4 - rw - 6, **kw)


BUTTONS = ['Close', 'Settings', 'Segment', 'Mode']      # right to left: Report and Clear are off by default


def meter(c, x0, y0, mode, segment, clock, rows, hovered=False, w=METER_W, h=METER_H):
    """Window.lua's meter at (x0, y0): returns the mode button's box (x, y, size)."""
    c.panel(x0, y0, w, h, C['back'], C['edge'])
    c.rect(x0 + 1, y0 + 1, w - 2, TITLE_H, rgba(C['title_back']))
    c.rect(x0 + 1, y0 + TITLE_H, w - 2, 1, rgba(C['title_line']))
    bx = x0 + w - 1 - 5 - BUTTON
    by = y0 + 1 + (TITLE_H - BUTTON) / 2
    mode_box = None
    for name in BUTTONS:
        c.paste(ART[name], bx, by, BUTTON, BUTTON, C['glyph'])
        if name == 'Mode':
            mode_box = (bx, by, BUTTON)
        bx -= BUTTON + BUTTON_GAP
    clock_right = bx + BUTTON + BUTTON_GAP - 5
    cw = c.text(clock_right, y0 + 1 + TITLE_H / 2, clock, CLOCK_SIZE, C['muted'], font=SERIF, narrow=1.0,
                anchor='r')
    c.parts(x0 + 1 + 6, y0 + 1 + TITLE_H / 2, [(mode + '  ', C['gold']), (segment, C['title_muted'])], TITLE_SIZE,
            font=SERIF, narrow=1.0, max_w=clock_right - cw - 5 - (x0 + 7))
    top = max(r[1] for r in rows) if rows else 1
    for i, (name, value, mine, school, letter, main, extra) in enumerate(rows):
        y = y0 + TITLE_H + PAD + i * (ROW_H + ROW_GAP)
        bar_row(c, x0 + PAD, y, w - PAD * 2, value / top, name_color(name, mine), i + 1, name, main, extra, school,
                letter)
    if hovered:
        c.paste(ART['Grip'], x0 + w - 1 - 14, y0 + h - 1 - 14, 14, 14, C['glyph'])
        c.paste(ART['Unlock'], x0 + w - 18 - BUTTON, y0 + h - 1 - BUTTON, BUTTON, BUTTON, C['glyph'])
    return mode_box


def damage_rows():
    heroes = [('Syrei', 644800, 28.1, True, 32, 'P'), ('Kaelith', 512300, 27.4, False, 4, 'B'),
              ('Brannoc', 468200, 26.0, False, 1, 'M'), ('Mirelle', 402900, 27.9, False, 16, 'F'),
              ('Thalos', 355400, 25.1, False, 8, 'W'), ('Vexa', 212300, 24.3, False, 32, 'S'),
              ('Orrin', 101800, 20.7, False, 64, 'A'), ('Duskwhisper', 48600, 11.2, False, 1, 'R')]
    total = sum(x[1] for x in heroes)
    return [(n, v, m, s, l, abbrev(v), f'({abbrev(v / a)}, {v / total * 100:.1f}%)') for n, v, a, m, s, l in heroes]


def healing_rows():
    healers = [('Mirelle', 301200, 27.6, False, 2, 'H'), ('Thalos', 188400, 26.2, False, 8, 'R'),
               ('Syrei', 64100, 12.0, True, 2, 'L'), ('Orrin', 22800, 9.5, False, 8, 'E'),
               ('Kaelith', 9300, 4.1, False, 2, 'F')]
    total = sum(x[1] for x in healers)
    return [(n, v, m, s, l, abbrev(v), f'({abbrev(v / a)}, {v / total * 100:.1f}%)') for n, v, a, m, s, l in healers]


def mock_joined(out_dir, scale):
    margin = 18
    c = Canvas(METER_W * 2 + margin * 2, METER_H + margin * 2, scale)
    # Joined: Healing Done flush against Damage Done's left edge (snapped within 12 px).
    meter(c, margin, margin, 'Healing Done', 'Current fight', '0:28', healing_rows())
    meter(c, margin + METER_W, margin, 'Damage Done', 'Cleave Training Dummy', '0:28', damage_rows(), hovered=True)
    c.img.save(out_dir / 'joined.png')
    print(f'  {out_dir / "joined.png"}')


def mock_main(out_dir, scale, compare=None):
    """One meter with the defaults; with `compare`, the in-game screenshot's meter (its right part) beside it,
    scaled so a game pixel is as big as here."""
    margin, gap = 18, 30
    shot = None
    if compare:
        shot = Image.open(compare).convert('RGBA')
        w, h = shot.size
        left = w * 47 // 100
        shot = shot.crop((left, 0, w, h)).resize(((w - left) * scale, h * scale), Image.LANCZOS)
    head = 24
    width = margin * 2 + METER_W + ((shot.width / scale + gap) if shot else 0)
    height = margin * 2 + head + max(METER_H, shot.height / scale if shot else 0)
    c = Canvas(int(width), int(height), scale)
    x = margin
    if shot:
        c.text(x, margin + 8, 'Before (in game)', 13, C['muted'], font=BARLOW, narrow=1.0)
        c.img.alpha_composite(shot, (x * scale, (margin + head) * scale))
        x += shot.width / scale + gap
        c.text(x, margin + 8, 'After (new defaults)', 13, C['gold'], font=BARLOW, narrow=1.0)
    meter(c, x, margin + head, 'Damage Done', 'Cleave Training Dummy', '0:16', damage_rows(), hovered=True)
    c.img.save(out_dir / 'main.png')
    print(f'  {out_dir / "main.png"}')


# Menus -------------------------------------------------------------------------------------------------------------

def menu_width(c, items):
    width = 150
    for item in items:
        if item.get('separator'):
            continue
        w = c.width([(item['text'], C['white'])], 12) + (c.width([(item['right'], C['muted'])], 11)
                                                         if item.get('right') else 0) + MENU_ICON + 56
        width = max(width, w)
    return width + 4


def menu_panel(c, x, y, items, hover=None):
    """Widgets.lua's hover menu panel, its top left at (x, y). Returns (width, rows' tops)."""
    w = menu_width(c, items)
    h = sum(8 if i.get('separator') else MENU_ROW for i in items) + 8
    c.panel(x, y, w, h)
    tops, ry = [], y + 4
    for index, item in enumerate(items):
        tops.append(ry)
        if item.get('separator'):
            c.rect(x + 2 + 8, ry + 4, w - 4 - 16, 1, rgba((1, 1, 1, 0.08)))
            ry += 8
            continue
        if index == hover:
            c.rect(x + 2, ry, w - 4, MENU_ROW, rgba(C['highlight']))
        if item.get('school') is not None:
            c.icon(x + 2 + 6, ry + (MENU_ROW - MENU_ICON) / 2, MENU_ICON, item['school'], item['letter'], False)
        color = C['gold'] if item.get('checked') else C['white']
        c.text(x + 2 + 6 + MENU_ICON + 6, ry + MENU_ROW / 2, item['text'], 12, color)
        if item.get('sub'):
            c.paste(ART['Arrow'], x + w - 2 - 6 - 10, ry + (MENU_ROW - 10) / 2, 10, 10, C['white'])
        elif item.get('checked'):
            c.paste(ART['Check'], x + w - 2 - 6 - 12, ry + (MENU_ROW - 12) / 2, 12, 12, C['gold'])
        if item.get('right'):
            c.text(x + w - 2 - 22, ry + MENU_ROW / 2, item['right'], 11, C['muted'], anchor='r')
        ry += MENU_ROW
    return w, h, tops


def mock_menu(out_dir, scale):
    categories = [
        {'text': 'Damage', 'school': 4, 'letter': 'D', 'sub': True, 'checked': True},
        {'text': 'Heal', 'school': 8, 'letter': 'H', 'sub': True},
        {'text': 'Resources', 'school': 16, 'letter': 'R', 'sub': True},
        {'text': 'Miscellaneous', 'school': 1, 'letter': 'M', 'sub': True},
        {'separator': True},
        {'text': 'New window', 'school': 2, 'letter': '+'},
        {'text': 'Ungroup', 'school': 64, 'letter': 'U'},
        {'text': 'Lock windows', 'school': 1, 'letter': 'L'},
        {'text': 'Settings', 'school': 1, 'letter': 'S'},
    ]
    damage = [('Damage Done', 4, 'D'), ('DPS', 1, 'S'), ('Damage Taken', 1, 'T'), ('Friendly Fire', 32, 'F'),
              ('Frags', 1, 'K'), ('Enemy Damage Taken', 1, 'E'), ('Auras & Void Zones', 32, 'V'),
              ('Damage Taken By Spell', 4, 'B')]
    sub = [{'text': t, 'school': s, 'letter': l, 'checked': i == 0} for i, (t, s, l) in enumerate(damage)]
    w1 = menu_width(Canvas(1, 1, scale), categories)
    w2 = menu_width(Canvas(1, 1, scale), sub)
    h1 = sum(8 if i.get('separator') else MENU_ROW for i in categories) + 8
    margin = 18
    mode_x = METER_W - 1 - 5 - BUTTON - 5 * (BUTTON + BUTTON_GAP)      # the mode button, from the meter's left
    width = margin + max(METER_W, mode_x + w1 + 4 + w2) + margin
    height = margin + h1 + 4 + METER_H + margin
    c = Canvas(int(width), int(height), scale)
    mx, my = margin, margin + h1 + 4
    mode_box = meter(c, mx, my, 'Damage Done', 'Cleave Training Dummy', '0:28', damage_rows(), hovered=True)
    # Opened on hover: its bottom left 4 px above the mode button (the meter sits low on the screen), the submenu
    # beside Damage (on the left instead where the screen's edge is near).
    px = mode_box[0]
    py = mode_box[1] - 4 - h1
    _, _, tops = menu_panel(c, px, py, categories, hover=0)
    menu_panel(c, px + w1 + 4, tops[0] - 4, sub, hover=1)
    c.img.save(out_dir / 'menu.png')
    print(f'  {out_dir / "menu.png"}')


# The breakdown -----------------------------------------------------------------------------------------------------

BD_W, BD_H = 720, 482
BD_TITLE, BD_HEADER = 24, 56
LIST_X, LIST_W, PANEL_X = 8, 356, 372
LIST_ROWS, TARGET_ROWS, LINE_H = 12, 5, 17
BD_TOP = BD_TITLE + BD_HEADER + 4


def detail_grid(lines):
    """Breakdown.lua's M.DetailGrid: sections two a row, each row under the taller section above."""
    out, section, top, heights = [], 0, 0, [0, 0]
    for i, line in enumerate(lines):
        if line[0] == 'h' or i == 0:
            section += 1
            if section % 2 == 1 and section > 1:
                top += max(heights) + 0.6
                heights = [0, 0]
        col = (section - 1) % 2
        out.append((col, top + heights[col]))
        heights[col] += 1.4 if line[0] == 'h' else 1
    return out


def mock_breakdown(out_dir, scale):
    margin = 16
    c = Canvas(BD_W + margin * 2, BD_H + margin * 2, scale)
    x0, y0 = margin, margin
    c.panel(x0, y0, BD_W, BD_H)
    c.rect(x0 + 1, y0 + 1, BD_W - 2, BD_TITLE, rgba(C['title_back']))
    c.text(x0 + BD_W / 2, y0 + 1 + BD_TITLE / 2, 'Emberforge Meter: Breakdown', 12, C['gold'], font=SERIF,
           anchor='c', narrow=1.0)
    c.paste(ART['Close'], x0 + BD_W - 6 - BUTTON, y0 + 1 + (BD_TITLE - BUTTON) / 2, BUTTON, BUTTON, C['glyph'])
    # Header: portrait, "Damage Done of", the name; tabs and the summary on the right.
    px, py = x0 + 10, y0 + BD_TITLE + 7
    c.rect(px - 1, py - 1, 44, 44, (0, 0, 0, 230))
    c.icon(px, py, 42, 2, 'S', False)
    c.top_text(px + 42 + 10, py + 3, 'Damage Done of', 12, C['muted'])
    c.top_text(px + 42 + 10, py + 3 + 12 * 1.15 + 4, 'Syrei', 17, SELF_COLOR, font=SERIF)
    for i, (label, school, letter) in enumerate([('Spells', 4, 'S'), ('Auras', 2, 'A')]):
        tx, ty = x0 + PANEL_X + i * 110, y0 + BD_TITLE + 8
        c.rect(tx, ty, 104, 22, rgba((1, 1, 1, 0.06)))
        if i == 0:
            c.rect(tx, ty + 20, 104, 2, rgba(C['gold']))
        c.icon(tx + 6, ty + 3, 16, school, letter, False)
        c.text(tx + 6 + 16 + 6, ty + 11, label, 12, C['gold'] if i == 0 else C['muted'])
    c.top_text(x0 + BD_W - 12, y0 + BD_TITLE + 38,
               'Cleave Training Dummy  ·  0:28  ·  644.8K  ·  23.0K per sec  ·  active 0:28', 12, C['muted'],
               anchor='r')
    spells = [('Phantom Strike', 159300, 32, 'P'), ('Sinister Strike', 127000, 1, 'S'), ('Pistol Shot', 106200, 1, 'P'),
              ('Broadside', 80200, 4, 'B'), ('Powder Keg', 77300, 4, 'K'), ('Eviscerate', 51700, 1, 'E'),
              ('Demon Blades', 23900, 32, 'D'), ('Melee', 15700, 1, 'M'), ('Deep Wounds', 2200, 1, 'W'),
              ('Deadly Poison', 1300, 8, 'P')]
    total = 644800
    top = spells[0][1]
    for i, (name, dmg, school, letter) in enumerate(spells):
        y = y0 + BD_TOP + i * (ROW_H + ROW_GAP)
        bar_row(c, x0 + LIST_X, y, LIST_W, dmg / top, school_bar(school), i + 1, name, abbrev(dmg),
                f'({dmg / total * 100:.1f}%)', school, letter, selected=(i == 0))
    list_end = BD_TOP + LIST_ROWS * (ROW_H + ROW_GAP)
    c.top_text(x0 + LIST_X + 2, y0 + list_end + 8, 'Targets:', 13, C['gold'], font=SERIF)
    targets = [('Cleave Training Dummy', 601200), ('Cleave Training Dummy 2', 43600)]
    for i, (name, dmg) in enumerate(targets):
        y = y0 + list_end + 28 + i * (ROW_H + ROW_GAP)
        bar_row(c, x0 + LIST_X, y, LIST_W, dmg / targets[0][1], name_color(name), i + 1, name, abbrev(dmg),
                f'({dmg / total * 100:.1f}%)', 1, 'T')
    # The detail panel: the selected ability.
    dx, dy = x0 + PANEL_X, y0 + BD_TOP
    dw, dh = BD_W - PANEL_X - 8, BD_H - BD_TOP - 10
    c.panel(dx, dy, dw, dh, (1, 1, 1, 0.03), (1, 1, 1, 0.08))
    c.icon(dx + 10, dy + 10, 30, 32, 'P', False)
    c.top_text(dx + 50, dy + 10, 'Phantom Strike', 15, school_color(32), font=SERIF)
    c.top_text(dx + 50, dy + 10 + 15 * 1.15 + 2, 'Shadow', 12, C['muted'])
    split_w = dw - 24
    crit_share = 70100 / 159300
    c.rect(dx + 12, dy + 48, split_w * (1 - crit_share), 5, rgba((0.85, 0.83, 0.78, 0.9)))
    c.rect(dx + 12 + split_w * (1 - crit_share), dy + 48, split_w * crit_share, 5, rgba(C['gold']))
    lines = [('h', 'Overview'), ('l', 'Total', '159.3K (24.7%)'), ('l', 'Per second', '5.7K'),
             ('l', 'Hits', '61 of 64'),
             ('h', 'Normal hits'), ('l', 'Count', '42 (68.9%)'), ('l', 'Average', '2.1K'),
             ('l', 'Min / Max', '1.6K / 2.8K'), ('l', 'Total', '89.2K (56.0%)'),
             ('h', 'Critical hits'), ('l', 'Count', '19 (31.1%)', (1, 0.82, 0.4)), ('l', 'Average', '3.7K'),
             ('l', 'Min / Max', '3.1K / 5.4K'), ('l', 'Total', '70.1K (44.0%)'),
             ('h', 'Misses'), ('l', 'Dodges', '2 (3.1%)', (0.92, 0.62, 0.52)),
             ('l', 'Parries', '1 (1.6%)', (0.92, 0.62, 0.52))]
    col_w = (split_w - 16) / 2
    for line, (col, row) in zip(lines, detail_grid(lines)):
        lx, ly = dx + 12 + col * (col_w + 16), dy + 62 + row * LINE_H
        if line[0] == 'h':
            c.top_text(lx, ly, line[1], 13, C['gold'], font=SERIF)
        else:
            c.top_text(lx, ly, line[1], 12, C['muted'])
            c.top_text(lx + col_w, ly, line[2], 12, line[3] if len(line) > 3 else C['white'], anchor='r')
    c.img.save(out_dir / 'breakdown.png')
    print(f'  {out_dir / "breakdown.png"}')


# The tooltip -------------------------------------------------------------------------------------------------------

def tooltip_panel(c, x, y, w, name, color, mode, sections, size=12):
    """Tooltip.lua's panel at (x, y): name and mode, then each section's header bar (gold accent, title, its Shift
    or Ctrl hint, "+N more") and lines (a faint bar for the share, icon, name, value). Returns its height."""
    line_h, header_h, pad = max(16, size + 5), 18, 5
    h = pad + (size + 1) * 1.3 + 3
    for sec in sections:
        h += header_h + 1 + len(sec['lines']) * line_h + 3
    h += 14 + pad - 2
    c.panel(x, y, w, h, (0.02, 0.02, 0.02, 0.94), (0.30, 0.28, 0.25, 1))
    kw = {'font': BARLOW, 'narrow': 1.0, 'outline': 1, 'shadow': ROW_SHADOW}
    yy = y + pad
    c.text(x + pad + 1, yy + (size + 1) * 0.65, name, size + 1, color, **kw)
    c.text(x + w - pad - 1, yy + (size + 1) * 0.65, mode, size - 1, C['muted'], anchor='r', **kw)
    yy += (size + 1) * 1.3 + 3
    for sec in sections:
        c.rect(x + 1, yy, w - 2, header_h, rgba((1, 1, 1, 0.08)))
        c.rect(x + 1, yy, 2, header_h, rgba(C['gold']))
        c.text(x + 1 + pad + 3, yy + header_h / 2, sec['title'], size, C['gold'], **kw)
        hx = x + w - 1 - pad - 34
        c.panel(hx, yy + (header_h - 13) / 2, 34, 13, (0, 0, 0, 0.5), (1, 1, 1, 0.18))
        c.text(hx + 17, yy + header_h / 2, sec['hint'], 10, C['muted'], anchor='c', **kw)
        if sec.get('more'):
            c.text(hx - 6, yy + header_h / 2, f"+{sec['more']} more", 10, C['muted'], anchor='r', **kw)
        yy += header_h + 1
        for line in sec['lines']:
            label, value, share, col = line[0], line[1], line[2], line[3]
            c.rect(x + 1, yy, (w - 2) * share, line_h - 1, rgba(col, 0.2))
            lx = x + pad
            if len(line) > 4:
                c.icon(lx, yy + 1, line_h - 3, line[4], line[5], False)
                lx += line_h
            else:
                lx += 3
            vw = c.text(x + w - pad - 1, yy + (line_h - 1) / 2, value, size, (1.0, 0.86, 0.52), anchor='r', **kw)
            c.text(lx, yy + (line_h - 1) / 2, label, size, C['white'], max_w=x + w - pad - 1 - vw - 8 - lx, **kw)
            yy += line_h
        yy += 3
    c.text(x + pad + 1, yy + 1 + 10 * 0.65, 'Click: breakdown', 10, (0.55, 0.53, 0.50), **kw)
    return h


def mock_tooltip(out_dir, scale):
    spells = [('Phantom Strike', 159300, 32, 'P'), ('Sinister Strike', 127000, 1, 'S'),
              ('Pistol Shot', 106200, 1, 'P'), ('Broadside', 80200, 4, 'B'), ('Powder Keg', 77300, 4, 'K'),
              ('Eviscerate', 51700, 1, 'E')]
    total = 644800
    lines = [(n, f'{abbrev(v)} ({v / total * 100:.1f}%)', v / total, school_color(sc), sc, l)
             for n, v, sc, l in spells]
    targets = [('Cleave Training Dummy', 601200), ('Cleave Training Dummy 2', 43600)]
    tlines = [(n, f'{abbrev(v)} ({v / total * 100:.1f}%)', v / total, name_color(n)) for n, v in targets]
    sections = [{'title': 'Spells', 'hint': 'Shift', 'more': 4, 'lines': lines},
                {'title': 'Targets', 'hint': 'Ctrl', 'lines': tlines}]
    tip_w, margin = 300, 18
    c = Canvas(margin * 2 + tip_w + 5 + METER_W, margin * 2 + 330, scale)
    mx, my = margin + tip_w + 5, margin + 40
    meter(c, mx, my, 'Damage Done', 'Cleave Training Dummy', '0:28', damage_rows(), hovered=True)
    # Hovered: the first row glows; the panel sits beside the window at the row (the window is on the right half).
    row_y = my + TITLE_H + PAD
    c.rect(mx + PAD, row_y, METER_W - PAD * 2, ROW_H, rgba((1, 1, 1, 0.08)))
    tooltip_panel(c, mx + PAD - 3 - PAD - tip_w, row_y, tip_w, 'Syrei', SELF_COLOR, 'Damage Done', sections)
    c.img.save(out_dir / 'tooltip.png')
    print(f'  {out_dir / "tooltip.png"}')


# The settings window -----------------------------------------------------------------------------------------------

OPT_W, OPT_H, OPT_TOP, NAV_W = 800, 540, 28, 170
PAGE_X = NAV_W + 28
COLUMN_2 = PAGE_X + 300
LINE = 30
SECTIONS = ['General', 'Bars', 'Text', 'Title Bar', 'Window', 'Tooltips', 'Windows']
PREVIEW_W = 280

BARS_PAGE = ('Bars', "The rows' bars: how strong, how thick, their texture and colours.", [
    ('header', 'Look'), ('slider', 'Opacity', (0.85 - 0.1) / 0.9, '85%'),
    ('slider', 'Brightness', (0.6 - 0.2) / 1.0, '60%'), ('slider', 'Saturation', 1 / 1.5, '100%'),
    ('slider', 'Thickness', (20 - 12) / 20, '20 px'), ('slider', 'Spacing', 1 / 6, '1 px'),
    ('slider', 'Background', 0.05 / 0.4, '5%'), ('dropdown', 'Texture', 'Flat'), ('preview',),
    ('column',), ('header', 'Colour'), ('dropdown', 'Colour by', 'Player palette'),
    ('swatch', 'One colour', (0.30, 0.45, 0.65)), ('check', 'Your bar in its own colour', True),
    ('swatch', 'Your bar colour', SELF_COLOR), ('header', 'Show'), ('check', 'Icons', True),
    ('slider', 'Icon size', 1.0, '100%'), ('check', 'Rank number', True), ('check', 'Total', True),
    ('check', 'Per second', True), ('check', 'Percent', True)])
TEXT_PAGE = ('Text', 'Fonts, sizes and colours of the rows and the title bar.', [
    ('header', 'Row text'), ('dropdown', 'Font', 'Barlow Semi Condensed'), ('slider', 'Size', 5 / 12, '13'),
    ('check', 'Bold', False), ('check', 'Italic', False), ('dropdown', 'Outline', 'Thin'),
    ('check', 'Shadow', True), ('slider', 'Shadow strength', 0.7 / 0.9, '80%'),
    ('swatch', 'Name and total', ROW_WHITE), ('swatch', 'Rank and brackets', ROW_MUTED),
    ('column',), ('header', 'Title text'), ('dropdown', 'Font', 'Friz Quadrata'), ('slider', 'Size', 0.5, '13'),
    ('check', 'Bold (thick outline)', False), ('check', 'Italic', False, True), ('dropdown', 'Outline', 'None'),
    ('check', 'Shadow', True), ('swatch', 'Colour', C['gold']), ('preview',)])


def mini_meter(c, x, y, w=PREVIEW_W):
    """Options.lua's preview: a title bar and three sample rows with the current settings."""
    h = TITLE_H + PAD * 2 + 3 * ROW_H + 2 * ROW_GAP + 2
    c.panel(x, y, w, h, C['back'], C['edge'])
    c.rect(x + 1, y + 1, w - 2, TITLE_H, rgba(C['title_back']))
    c.text(x + w - 6, y + 1 + TITLE_H / 2, '1:42', CLOCK_SIZE, C['muted'], font=SERIF, narrow=1.0, anchor='r')
    c.parts(x + 1 + 6, y + 1 + TITLE_H / 2, [('Damage Done  ', C['gold']), ('Cleave Training Dummy',
            C['title_muted'])], TITLE_SIZE, font=SERIF, narrow=1.0, max_w=w - 46)
    samples = [('Syrei', 1, True, 32, 'P', '644.8K', '(23.0K, 38.5%)'),
               ('Kaelith', 0.79, False, 4, 'F', '512.3K', '(18.7K, 30.6%)'),
               ('Brannoc', 0.73, False, 1, 'C', '468.2K', '(18.0K, 27.9%)')]
    for i, (name, frac, mine, school, letter, main, extra) in enumerate(samples):
        bar_row(c, x + PAD, y + TITLE_H + PAD + i * (ROW_H + ROW_GAP), w - PAD * 2, frac, name_color(name, mine),
                i + 1, name, main, extra, school, letter)


def mock_page(out_dir, scale, page, current, filename):
    title, text, controls = page
    margin = 16
    c = Canvas(OPT_W + margin * 2, OPT_H + margin * 2, scale)
    x0, y0 = margin, margin
    c.panel(x0, y0, OPT_W, OPT_H)
    c.rect(x0 + 1, y0 + 1, OPT_W - 2, OPT_TOP, rgba(C['title_back']))
    c.text(x0 + OPT_W / 2, y0 + 1 + OPT_TOP / 2, 'Emberforge Meter: Settings', 13, C['gold'], font=SERIF,
           anchor='c', narrow=1.0)
    c.paste(ART['Close'], x0 + OPT_W - 8 - BUTTON, y0 + 1 + (OPT_TOP - BUTTON) / 2, BUTTON, BUTTON, C['glyph'])
    lw = c.top_text(x0 + 12, y0 + 7, 'Scale', 11, C['muted'])
    sx, sy = x0 + 12 + lw + 8, y0 + 1 + OPT_TOP / 2 - 6
    c.rect(sx, sy, 100, 12, rgba((1, 1, 1, 0.14)))
    c.rect(sx + 100 * (1 - 0.7) / 0.8 - 3, sy, 6, 12, rgba(C['gold']))
    c.text(sx + 106, sy + 6, '1.00', 11, C['gold'])
    c.rect(x0 + 1, y0 + OPT_TOP + 1, NAV_W, OPT_H - OPT_TOP - 2, rgba((0, 0, 0, 0.3)))
    for i, name in enumerate(SECTIONS):
        bx, by = x0 + 7, y0 + OPT_TOP + 12 + i * 28
        if name == current:
            c.rect(bx, by, NAV_W - 12, 26, rgba(C['highlight']))
            c.rect(bx, by, 3, 26, rgba(C['gold']))
        c.text(bx + 14, by + 13, name, 13, C['gold'] if name == current else C['white'])
    py = y0 + OPT_TOP
    c.top_text(x0 + PAGE_X, py + 16, title, 17, C['gold'])
    c.top_text(x0 + PAGE_X, py + 40, text, 12, C['muted'])

    def label(x, y, s, color=C['white']):
        c.top_text(x0 + x, py + y + 4, s, 12, color)

    x, y = PAGE_X, 80
    for ctl in controls:
        kind = ctl[0]
        if kind == 'column':
            x, y = COLUMN_2, 80
            continue
        if kind == 'header':
            c.top_text(x0 + x, py + y, ctl[1], 14, C['gold'])
            y += 28
            continue
        if kind == 'slider':
            label(x, y, ctl[1])
            tx, ty = x0 + x + 120, py + y + 5
            c.rect(tx, ty + 4, 120, 6, rgba((1, 1, 1, 0.14)))
            c.rect(tx + 120 * ctl[2] - 4, ty, 8, 14, rgba(C['gold']))
            c.text(tx + 120 + 10, ty + 7, ctl[3], 12, C['gold'])
        elif kind == 'dropdown':
            label(x, y, ctl[1])
            bx, by = x0 + x + 120, py + y
            c.panel(bx, by, 160, 22, (1, 1, 1, 0.07), (1, 1, 1, 0.16))
            c.text(bx + 8, by + 11, ctl[2], 12, C['white'], max_w=136)
            c.paste(ART['Down'], bx + 160 - 6 - 10, by + 6, 10, 10, C['white'])
        elif kind == 'check':
            off = len(ctl) > 3 and ctl[3]
            bx, by = x0 + x, py + y + 2
            c.panel(bx, by, 18, 18, (0, 0, 0, 0.6), (1, 1, 1, 0.3))
            if ctl[2] and not off:
                c.paste(ART['Check'], bx + 2, by + 2, 14, 14, C['gold'])
            c.top_text(bx + 26, py + y + 4, ctl[1], 12, tuple(v * 0.45 for v in C['white']) if off else C['white'])
        elif kind == 'swatch':
            label(x, y, ctl[1])
            bx, by = x0 + x + 120, py + y + 2
            c.panel(bx, by, 40, 18, (0, 0, 0, 1), (1, 1, 1, 0.4))
            c.rect(bx + 2, by + 2, 36, 14, rgba(ctl[2]))
        elif kind == 'preview':
            c.top_text(x0 + x, py + y, 'Preview', 12, C['muted'])
            mini_meter(c, x0 + x, py + y + 18)
        y += LINE
    c.img.save(out_dir / filename)
    print(f'  {out_dir / filename}')


def preview(out_dir, scale, compare=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    mock_main(out_dir, scale, compare)
    mock_joined(out_dir, scale)
    mock_menu(out_dir, scale)
    mock_tooltip(out_dir, scale)
    mock_breakdown(out_dir, scale)
    mock_page(out_dir, scale, BARS_PAGE, 'Bars', 'bars.png')
    mock_page(out_dir, scale, TEXT_PAGE, 'Text', 'text.png')


if __name__ == '__main__':
    build()
    if '--preview' in sys.argv:
        scale = int(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 2
        compare = sys.argv[sys.argv.index('--compare') + 1] if '--compare' in sys.argv else None
        preview(Path(sys.argv[sys.argv.index('--preview') + 1]), scale, compare)
