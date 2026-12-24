#!/usr/bin/env python3
"""Build the Emberforge Meter's art: AddOns/Emberforge_Meter/Art/.

The meter is flat (its bars and panels are the game's plain white texture, tinted), so the only art is the title
bar's glyphs and the resize grip: white on transparent, tinted in game (SetVertexColor). Each is a 32x32 TGA drawn
here (PIL) at 4x and scaled down: Mode (three bars of falling length), Segment (a clock), Report (a speech bubble),
Reset (a bin), Close (a cross), Grip (dots in a corner).

`python3 build_meter_art.py --preview DIR [--scale N]` also draws both windows as they look in game (main.png: the
meter with eight Heroes in Damage Done; breakdown.png: one Hero's abilities with a tooltip), from the layout L,
copied from Window.lua and Emberforge_Meter.lua, with stand-ins for the game's fonts (Arial Narrow: Liberation Sans
narrowed; Friz Quadrata: Marcellus) and placeholder spell icons.

Usage: python3 build_meter_art.py [--preview DIR] [--scale N]
"""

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


GLYPHS = {'Mode': draw_mode, 'Segment': draw_segment, 'Report': draw_report, 'Reset': draw_reset,
          'Close': draw_close, 'Grip': draw_grip}
ART = {}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in GLYPHS.items():
        ART[name] = glyph(fn)
        ART[name].save(OUT / f'{name}.tga')
        print(f'  {name}.tga {SIZE}x{SIZE}')


# --- preview -------------------------------------------------------------------------------------------------------

# Keep in step with Window.lua (sizes in game pixels, colours 0..1) and Emberforge_Meter.lua (palette, schools).
TITLE_H, ROW_H, ROW_GAP, PAD = 18, 18, 1, 2
BREAKDOWN_ROWS, SUMMARY_H = 12, 18
L = {
    'width': 260, 'height': TITLE_H + PAD * 2 + 8 * ROW_H + 7 * ROW_GAP + 2,
    'title_h': TITLE_H, 'row_h': ROW_H, 'row_gap': ROW_GAP, 'pad': PAD, 'button': 12, 'button_gap': 6,
    'text_size': 11, 'title_size': 9, 'summary_size': 10, 'summary_h': SUMMARY_H, 'breakdown_w': 340,
    'breakdown_h': TITLE_H + SUMMARY_H + PAD * 2 + BREAKDOWN_ROWS * ROW_H + (BREAKDOWN_ROWS - 1) * ROW_GAP + 2,
    'back': (0.03, 0.028, 0.028, 0.72), 'edge': (0.16, 0.155, 0.15, 0.9), 'title_back': (0.012, 0.011, 0.011, 0.88),
    'title_line': (1, 1, 1, 0.05), 'row_back': (1, 1, 1, 0.022), 'bar_alpha': 0.92, 'shadow_alpha': 0.9,
    'white': (0.93, 0.92, 0.89), 'muted': (0.55, 0.53, 0.50), 'muted_code': (0xc4 / 255, 0xc0 / 255, 0xb8 / 255),
    'title_muted': (0x8c / 255, 0x87 / 255, 0x80 / 255),
    'soft_gold': (0.90, 0.75, 0.45), 'glyph': (0.8, 0.8, 0.8, 0.6),
    'tip_back': (0.03, 0.028, 0.028, 0.94), 'tip_edge': (0.20, 0.19, 0.18, 1), 'tip_label': (0.60, 0.58, 0.55),
}
SELF_COLOR = (0.96, 0.62, 0.16)
PALETTE = [
    (0.26, 0.62, 0.86), (0.30, 0.72, 0.52), (0.62, 0.44, 0.86), (0.84, 0.36, 0.44),
    (0.52, 0.72, 0.28), (0.20, 0.66, 0.68), (0.80, 0.48, 0.70), (0.44, 0.54, 0.88),
    (0.74, 0.62, 0.34), (0.36, 0.60, 0.40), (0.86, 0.50, 0.32), (0.50, 0.66, 0.78),
]
SCHOOLS = {1: ('Physical', 0.80, 0.70, 0.55), 2: ('Holy', 1.00, 0.88, 0.45), 4: ('Fire', 1.00, 0.42, 0.14),
           8: ('Nature', 0.42, 0.85, 0.30), 16: ('Frost', 0.45, 0.75, 1.00), 32: ('Shadow', 0.62, 0.40, 0.95),
           64: ('Arcane', 0.98, 0.52, 0.92)}
MIXED = ('Mixed', 0.30, 0.85, 0.78)

NARROW = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
SERIF = str(HERE / 'AddOns' / 'Emberforge_Runes' / 'Fonts' / 'Marcellus-Regular.ttf')
TOOLTIP_FONT = str(HERE / 'AddOns' / 'Emberforge_Runes' / 'Fonts' / 'AlegreyaSans-Medium.ttf')


def muted(c, mine=False):
    """Window.lua's M.Muted: a little toward grey, then darker (your own bar a little less so)."""
    grey = sum(c[:3]) / 3
    k = 0.8 if mine else 0.72
    return tuple((x * 0.8 + grey * 0.2) * k for x in c[:3])


def name_color(name, mine=False):
    if mine:
        return SELF_COLOR
    h = 7
    for ch in name.encode():
        h = (h * 31 + ch) % 2147483647
    return PALETTE[h % len(PALETTE)]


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
        top, bottom = (58, 64, 52), (30, 34, 30)        # a dim outdoor scene behind the translucency
        d = ImageDraw.Draw(self.img)
        for y in range(h * scale):
            t = y / (h * scale)
            d.line((0, y, w * scale, y), fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))

    def rect(self, x, y, w, h, color):
        k = self.k
        layer = Image.new('RGBA', (max(1, round(w * k)), max(1, round(h * k))), color)
        self.img.alpha_composite(layer, (round(x * k), round(y * k)))

    def gradient(self, x, y, w, h, top, bottom):
        """A vertical gradient of RGBA tuples, top to bottom (SetGradientAlpha)."""
        k = self.k
        layer = Image.new('RGBA', (max(1, round(w * k)), max(1, round(h * k))))
        d = ImageDraw.Draw(layer)
        for i in range(layer.height):
            t = i / max(1, layer.height - 1)
            d.line((0, i, layer.width, i), fill=tuple(int(top[j] * (1 - t) + bottom[j] * t) for j in range(4)))
        self.img.alpha_composite(layer, (round(x * k), round(y * k)))

    def border(self, x, y, w, h, color):
        self.rect(x, y, w, 1, color)
        self.rect(x, y + h - 1, w, 1, color)
        self.rect(x, y, 1, h, color)
        self.rect(x + w - 1, y, 1, h, color)

    def _layer(self, s, size, color, font, narrow):
        k = self.k
        f = ImageFont.truetype(font, round(size * k))
        box = f.getbbox(s)
        tw, th = max(1, box[2]) + k, round(size * k * 1.6)
        layer = Image.new('RGBA', (tw + k, th + k), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        # A thin shadow: offset (1, -1) in game pixels at 90%.
        ld.text((k, th // 2 + k), s, font=f, fill=(0, 0, 0, int(255 * L['shadow_alpha'])), anchor='lm')
        ld.text((0, th // 2), s, font=f, fill=rgba(color), anchor='lm')
        return layer.resize((max(1, round(layer.width * narrow)), layer.height), Image.LANCZOS), th

    def parts(self, x, y, pieces, size, font=NARROW, anchor='l', narrow=0.82, max_w=None):
        """Draw (text, colour) pieces in a row with their vertical centre at y; anchor l or r. Returns the width."""
        k = self.k
        layers = [self._layer(s, size, c, font, narrow) for s, c in pieces]
        width = sum(layer.width for layer, _ in layers)
        if max_w is not None and width > max_w * k and len(pieces[-1][0]) > 4:
            text, color = pieces[-1]                    # the game cuts a string too long with "..."
            base = text[:-3] if text.endswith('...') else text
            return self.parts(x, y, pieces[:-1] + [(base[:-1].rstrip() + '...', color)], size, font, anchor,
                              narrow, max_w)
        px = round(x * k) if anchor == 'l' else round(x * k) - width
        for layer, th in layers:
            self.img.alpha_composite(layer, (px, round(y * k) - th // 2))
            px += layer.width
        return width / k

    def text(self, x, y, s, size, color, font=NARROW, anchor='l', narrow=0.82, max_w=None):
        return self.parts(x, y, [(s, color)], size, font, anchor, narrow, max_w)

    def paste(self, image, x, y, w, h, tint=None):
        k = self.k
        piece = image.resize((round(w * k), round(h * k)), Image.LANCZOS)
        if tint is not None:
            colored = Image.new('RGBA', piece.size, rgba(tint))
            a = tint[3] if len(tint) > 3 else 1
            colored.putalpha(piece.getchannel('A').point(lambda v: int(v * a)))
            piece = colored
        self.img.alpha_composite(piece, (round(x * k), round(y * k)))

    def icon(self, x, y, size, school, letter):
        """A placeholder spell icon (border cropped) in a 1px dark inset: lit in the school's colour, a letter."""
        k = self.k
        self.rect(x, y, size, size, (0, 0, 0, int(255 * 0.85)))
        n = round((size - 2) * k)
        r, g, b = SCHOOLS.get(school, MIXED)[1:]
        tile = Image.new('RGBA', (n, n))
        td = ImageDraw.Draw(tile)
        for i in range(n):
            t = i / n
            td.line((0, i, n, i), fill=(int(255 * r * (0.75 - 0.45 * t)), int(255 * g * (0.75 - 0.45 * t)),
                                        int(255 * b * (0.75 - 0.45 * t)), 255))
        f = ImageFont.truetype(SERIF, round(size * k * 0.56))
        td.text((n / 2, n / 2), letter, font=f, fill=(255, 246, 225, 215), anchor='mm')
        self.img.alpha_composite(tile, (round((x + 1) * k), round((y + 1) * k)))


def window_back(c, x, y, w, h):
    c.rect(x, y, w, h, rgba(L['back']))
    c.border(x, y, w, h, rgba(L['edge']))


def title_bar(c, x, y, w, pieces, glyphs):
    th = L['title_h']
    c.rect(x + 1, y + 1, w - 2, th, rgba(L['title_back']))
    c.rect(x + 1, y + th, w - 2, 1, rgba(L['title_line']))
    bx = x + w - 1 - 4 - L['button']
    for name in glyphs:
        c.paste(ART[name], bx, y + 1 + (th - L['button']) / 2, L['button'], L['button'], L['glyph'])
        bx -= L['button'] + L['button_gap']
    c.parts(x + 1 + 6, y + 1 + th / 2, pieces, L['title_size'], font=SERIF, narrow=1.0)


def bar_row(c, x, y, w, frac, color, rank, name, main, extra, icon_school, letter, glow=False):
    rh = L['row_h']
    c.rect(x, y, w, rh, rgba(L['row_back']))
    c.icon(x, y, rh, icon_school, letter)
    bx, bw = x + rh + 1, w - rh - 1
    fw = bw * frac
    c.rect(bx, y, fw, rh, rgba(color, L['bar_alpha']))
    c.gradient(bx, y, fw, rh / 2, (255, 255, 255, int(255 * 0.09)), (255, 255, 255, 0))
    c.gradient(bx, y + rh / 2, fw, rh / 2, (0, 0, 0, 0), (0, 0, 0, int(255 * 0.28)))
    if glow:
        c.rect(bx, y, bw, rh, (255, 255, 255, int(255 * 0.06)))
    mc = L['muted_code']
    rw = c.parts(bx + bw - 4, y + rh / 2, [(main + ' ', L['white']), (extra, mc)], L['text_size'], anchor='r')
    c.parts(bx + 4, y + rh / 2, [(f'{rank}. ', mc), (name, L['white'])], L['text_size'], max_w=bw - 4 - rw - 6)


def mock_main(out_dir, scale):
    W, H = L['width'], L['height']
    margin = 16
    c = Canvas(W + margin * 2, H + margin * 2, scale)
    x0, y0 = margin, margin
    window_back(c, x0, y0, W, H)
    title_bar(c, x0, y0, W, [('Damage Done  ', L['soft_gold']), ('Current fight 1:42', L['title_muted'])],
              ['Close', 'Reset', 'Report', 'Segment', 'Mode'])
    heroes = [('Syrei', 1312000, 98, True, 32, 'P'), ('Kaelith', 1104500, 101, False, 4, 'B'),
              ('Brannoc', 968200, 96, False, 1, 'M'), ('Mirelle', 802900, 99, False, 16, 'F'),
              ('Thalos', 655400, 88, False, 8, 'W'), ('Vexa', 512300, 94, False, 32, 'S'),
              ('Orrin', 301800, 70, False, 64, 'A'), ('Duskwhisper', 148600, 41, False, 1, 'R')]
    total = sum(h[1] for h in heroes)
    top = heroes[0][1]
    rh, gap, pad = L['row_h'], L['row_gap'], L['pad']
    for i, (name, dmg, active, mine, school, letter) in enumerate(heroes):
        y = y0 + L['title_h'] + pad + i * (rh + gap)
        bar_row(c, x0 + pad, y, W - pad * 2, dmg / top, muted(name_color(name, mine), mine), i + 1, name,
                abbrev(dmg), f'({abbrev(dmg / active)}, {dmg / total * 100:.1f}%)', school, letter)
    # No grip: it shows only while the cursor is over the meter.
    c.img.save(out_dir / 'main.png')
    print(f'  {out_dir / "main.png"}')


def mock_breakdown(out_dir, scale):
    W, H = L['breakdown_w'], L['breakdown_h']
    tip_w, margin = 196, 16
    c = Canvas(W + 8 + tip_w + margin * 2, H + margin * 2, scale)
    x0, y0 = margin, margin
    window_back(c, x0, y0, W, H)
    title_bar(c, x0, y0, W, [('Syrei  ', L['soft_gold']), ('Damage Done, Current fight', L['title_muted'])],
              ['Close'])
    c.text(x0 + 7, y0 + L['title_h'] + 4 + 6,
           'Total 1.31M   ·   13.4K per sec   ·   active 1:38   ·   fight 1:42', L['summary_size'], L['muted'])
    spells = [('Phantom Strike', 402100, 32, 'P'), ('Sinister Strike', 251800, 1, 'S'), ('Eviscerate', 198400, 1, 'E'),
              ('Broadside', 162900, 4, 'B'), ('Pistol Shot', 121700, 1, 'P'), ('Melee', 74300, 1, 'M'),
              ('Deadly Poison', 52600, 8, 'D'), ('Claw (Ashpaw)', 29800, 1, 'C'), ('Rupture', 9100, 1, 'R'),
              ('Arcane Torrent', 4400, 64, 'A'), ('Frost Shock', 3000, 16, 'F'), ('Holy Wrath', 1900, 2, 'H')]
    total = 1312000
    top = spells[0][1]
    rh, gap, pad = L['row_h'], L['row_gap'], L['pad']
    rows_top = y0 + L['title_h'] + L['summary_h']
    hover_y = None
    for i, (name, dmg, school, letter) in enumerate(spells):
        y = rows_top + pad + i * (rh + gap)
        bar_row(c, x0 + pad, y, W - pad * 2, dmg / top, muted(SCHOOLS.get(school, MIXED)[1:]), i + 1, name,
                abbrev(dmg), f'({dmg / total * 100:.1f}%)', school, letter, glow=(i == 0))
        if i == 0:
            hover_y = y
    # The meter's own tooltip on Phantom Strike, in its palette (anchored 8px right of the row).
    tx, ty = x0 + W - pad + 8, hover_y
    school = SCHOOLS[32][1:]
    lines = [('Phantom Strike', 'Shadow', school, L['muted']),
             ('Total', '402.1K (30.6%)', None, None), ('Per second', '4.1K', None, None),
             ('Hits', '61', None, None), ('Crits', '19 (31.1%)', None, None), ('Average', '6.6K', None, None),
             ('Min / Max', '3.9K / 14.2K', None, None), ('Dodges', '2 (3.1%)', None, (0.86, 0.58, 0.50)),
             ('Parries', '1 (1.6%)', None, (0.86, 0.58, 0.50))]
    line_h = 14
    tip_h = 10 + line_h * len(lines) + 4
    c.rect(tx, ty, tip_w, tip_h, rgba(L['tip_back']))
    c.border(tx, ty, tip_w, tip_h, rgba(L['tip_edge']))
    for i, (left, right, lc, rc) in enumerate(lines):
        y = ty + 6 + line_h / 2 + i * line_h + (0 if i == 0 else 3)
        size = 13 if i == 0 else 11
        c.text(tx + 9, y, left, size, lc or L['tip_label'], font=TOOLTIP_FONT, narrow=1.0)
        c.text(tx + tip_w - 9, y, right, 11, rc or L['white'], font=TOOLTIP_FONT, anchor='r', narrow=1.0)
    c.img.save(out_dir / 'breakdown.png')
    print(f'  {out_dir / "breakdown.png"}')


def compare(out_dir):
    """main_before.png beside main.png, if the before exists."""
    before = out_dir / 'main_before.png'
    if not before.exists():
        return
    a, b = Image.open(before).convert('RGBA'), Image.open(out_dir / 'main.png').convert('RGBA')
    gap = 24
    out = Image.new('RGBA', (a.width + b.width + gap, max(a.height, b.height) + 40), (22, 22, 22, 255))
    out.alpha_composite(a, (0, 40))
    out.alpha_composite(b, (a.width + gap, 40))
    d = ImageDraw.Draw(out)
    f = ImageFont.truetype(NARROW, 22)
    d.text((16, 20), 'Before', font=f, fill=(200, 200, 200), anchor='lm')
    d.text((a.width + gap + 16, 20), 'After', font=f, fill=(200, 200, 200), anchor='lm')
    out.save(out_dir / 'compare.png')
    print(f'  {out_dir / "compare.png"}')


def preview(out_dir, scale):
    out_dir.mkdir(parents=True, exist_ok=True)
    mock_main(out_dir, scale)
    mock_breakdown(out_dir, scale)
    compare(out_dir)


if __name__ == '__main__':
    build()
    if '--preview' in sys.argv:
        scale = int(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 2
        preview(Path(sys.argv[sys.argv.index('--preview') + 1]), scale)
