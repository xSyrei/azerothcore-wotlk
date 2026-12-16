#!/usr/bin/env python3
"""Build the Firepit's danger decals (src/firepit.cpp Telegraph): spells/FP_Decals/*.png, flat ground textures the
decal models (patch_runes.py FIREPIT_DECALS, ground zones) lie on the floor with.

Painted the way the game's own ground spells are (Consecration, a boss's fire on the floor, Frost Nova's rime): soft,
smoky, alive; no vector-sharp shapes. Two colours only, as the arena's own light: red (danger: the pit's fire, get
out) and light blue (everything else: safe ground, soaks, frost, cracked earth). Each shape has four white textures
(their opacity the shape), shared by both colours: the decal models tint them with PALETTES (danger, safe, soak, heal,
arcane, frost: the server's six, the five but danger all light blue).

- <shape>_fill: the area's smoky fill, darkest in the middle and thickening toward the edge (the game's boss
  circles), its smoke drifting in wisps;
- <shape>_core and <shape>_glow: its rim (drawn additive): a ragged, flickering hot line (licked by flame) in a wide
  soft glow that bleeds inward;
- <shape>_timer: the fill that grows from the middle (a cone's apex, a line's axis) to the edge as the blow comes
  (in its model: patch_runes FirepitTimer<ms>), smoky, with a bright front;
- <shape>_<style>: a texture laid over the fill (STYLES), drawn additive in the colour's glow, kept off the rim:
  runic, a painted sigil (rings of runes, spokes, a star) worn and glowing; cracked, the ground split open (branching
  fissures of uneven width, hot at their hearts, heat bleeding out of them, embers in the seams); hazard, scorched
  streaks raked across the area (a physical blow's swipe); swirl, smoke curling inward on itself.

Shapes, each 1 yard of radius at 92% of the texture's half (the rest the glow's room), facing +X (the texture's
right: the decal object's facing): circle, ring (its inner edge at half the radius), cone90, cone180 and their large
cuts (cone180L, cone120L, cone60L: thinner rims for the arena's halves, thirds and sixths, 52 yards), line_mid (a
line's middle: a square 2 yards across, its rims along its long sides) and line_cap (its end, rimmed at +X too). A
line's textures repeat every 2 yards along X (its noise and cracks periodic), so its pieces join without a seam.

Usage: python3 build_firepit_decals.py [--preview DIR]   (DIR: every shape on the Firepit's scorched floor, a look)
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE / 'spells' / 'FP_Decals'
SIZE = 512
REACH = 0.92                                    # the shape's radius, of the texture's half
# Each colour's fill, timer, rim core and rim glow. Red: the pit's fire, deep and hot (a white-gold core); light blue:
# cold, clear light (a near-white core). The roster's control zones (src/firepit.cpp ControlCast), each its own: yellow
# a stun, purple an interrupt, deep blue a silence (the slots soak, heal and frost: their names kept for the models').
RED = ((150, 26, 8), (235, 64, 18), (255, 214, 160), (255, 66, 14))
LIGHT_BLUE = ((40, 112, 190), (96, 184, 255), (226, 246, 255), (84, 178, 255))
YELLOW = ((165, 128, 8), (255, 212, 36), (255, 250, 206), (255, 214, 34))
PURPLE = ((92, 26, 150), (178, 82, 255), (242, 218, 255), (170, 70, 255))
BLUE = ((12, 34, 170), (36, 84, 255), (204, 218, 255), (34, 92, 255))
# Toxic green: Heigan the Unclean's plague (wave 130). A colour of its own objects (patch_runes FIREPIT_TOXIC, the
# server's DECAL_TOXIC), not one of the six: their objects' ids run on without room for a seventh.
TOXIC = ((44, 120, 12), (112, 222, 32), (228, 255, 176), (124, 255, 44))
PALETTES = {
    'danger': RED,
    'safe': LIGHT_BLUE,
    'soak': YELLOW,             # DECAL_STUN
    'heal': PURPLE,             # DECAL_INTERRUPT
    'arcane': LIGHT_BLUE,
    'frost': BLUE,              # DECAL_SILENCE
}
# (name, kind, its rim's width and the fill's edge band, in yards of a 1 yard radius)
SHAPES = [
    ('circle', 'circle', 0.035), ('ring', 'ring', 0.035), ('cone90', ('cone', 45), 0.03),
    ('cone180', ('cone', 90), 0.03), ('cone180L', ('cone', 90), 0.012), ('cone120L', ('cone', 60), 0.012),
    ('line_mid', 'line_mid', 0.07), ('line_cap', 'line_cap', 0.07),
    ('cone60L', ('cone', 30), 0.012),           # a sixth of the arena (toxic only: Heigan's wedges)
]
# The glows' breathing in the models (patch_runes: the rim's glow and the style's overlay), seconds a breath and the
# least of it.
PULSE = (1.8, 0.7)


def grid():
    """Each pixel's point, in yards of a 1 yard radius (x right, y up)."""
    c = (np.arange(SIZE) + 0.5) / SIZE * 2.0 - 1.0
    x, y = np.meshgrid(c / REACH, -c / REACH)
    return x, y


def inside(kind, x, y):
    """The signed distance to the shape's edge (yards of a 1 yard radius): positive inside."""
    r = np.hypot(x, y)
    if kind == 'circle':
        return 1.0 - r
    if kind == 'ring':
        return np.minimum(1.0 - r, r - 0.5)
    if is_line(kind):
        side = 1.0 - np.abs(y)
        if kind == 'line_cap':
            return np.minimum(side, 1.0 - x)
        if kind == 'line_start':                # a long line's start: its end at X -3 (the strip's X -1 is 2 on)
            return np.minimum(side, x + 3.0)
        if isinstance(kind, tuple):             # a long line's end: at X 1 + its phase along the strip
            return np.minimum(side, 1.0 + kind[1] - x)
        return side
    half = np.radians(kind[1])
    angle = np.abs(np.arctan2(y, x))
    edge = np.where(angle <= half, r * np.sin(np.clip(half - angle, 0, None)), -r * np.sin(angle - half))
    if kind[1] >= 90:                           # a half: its straight edge through the apex
        edge = x if kind[1] == 90 else edge
    return np.minimum(1.0 - r, edge)


def is_line(kind):
    return kind in ('line_mid', 'line_cap', 'line_start') or (isinstance(kind, tuple) and kind[0] == 'line_end')


def rgba(color, alpha):
    image = np.zeros(alpha.shape + (4,), np.uint8)
    image[..., :3] = np.broadcast_to(np.asarray(color, float), alpha.shape + (3,)).astype(np.uint8)
    image[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(image, 'RGBA')


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def blur(field, radius):
    """A field (0 to 1) blurred by radius pixels."""
    image = Image.fromarray(np.clip(field * 255.0, 0, 255).astype(np.uint8), 'L')
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), float) / 255.0


# The period along X the noise repeats at (a line's textures): 2 yards of a 1 yard radius for the decals, LINE_PERIOD
# for the long lines' strips (set while they are drawn: Period).
_PERIOD = [2.0]
LINE_PERIOD = 8.0


class Period:
    """Draw with the noise repeating every `period` along X."""

    def __init__(self, period):
        self.period = period

    def __enter__(self):
        self.before, _PERIOD[0] = _PERIOD[0], self.period

    def __exit__(self, *_):
        _PERIOD[0] = self.before


def noise(x, y, seed, scale=1.0, octaves=6, period=None):
    """Smooth fractal noise (0 to 1) at each point: waves of rising frequency, each a whole number of times across
    `period` yards along X (a line's: so its texture repeats without a seam), at random angles and phases."""
    period = period or _PERIOD[0]
    rng = np.random.default_rng(seed)
    total, weight = np.zeros_like(x), 0.0
    for octave in range(octaves):
        frequency = scale * 1.9 ** octave
        amplitude = 0.55 ** octave
        for _ in range(4):
            angle = rng.uniform(0, np.pi)
            kx = max(1, round(frequency * np.cos(angle) * 1.5))
            ky = frequency * np.sin(angle) * 1.5 * rng.choice((-1, 1))
            total += amplitude * np.sin(np.pi * kx * x * 2.0 / period + np.pi * ky * y + rng.uniform(0, 2 * np.pi))
            weight += amplitude
    return 0.5 + 0.5 * total / weight * 1.8


def smoke(x, y, seed, period=None):
    """Wispy smoke (0 to 1): fractal noise warped by itself."""
    warp_x = noise(x, y, seed + 1, 0.8, 4, period) - 0.5
    warp_y = noise(x, y, seed + 2, 0.8, 4, period) - 0.5
    return np.clip(noise(x + warp_x * 0.7, y + warp_y * 0.7, seed, 1.2, 6, period), 0, 1)


WHITE = (255, 255, 255)
# The textures laid over a decal's fill (its "style"): a white pattern, in yards of a 1 yard radius.
STYLES = ('runic', 'cracked', 'hazard', 'swirl')


def cracks(x, y, line):
    """The ground split open: fissures (0 to 1) of uneven width, hot at their hearts, heat bleeding out of them,
    embers caught in them. The walls of a warped Voronoi tiling, opening and closing along their length (broken
    cracks, not a net)."""
    rng = np.random.default_rng(11)
    wx = x + (noise(x, y, 31, 1.4, 4) - 0.5) * 0.28
    wy = y + (noise(x, y, 32, 1.4, 4) - 0.5) * 0.28
    step = 0.3
    g = np.arange(-1.4, 1.4 + step, step)
    sx, sy = np.meshgrid(g, g)
    seeds = np.stack([sx.ravel(), sy.ravel()], 1) + rng.uniform(-step * 0.45, step * 0.45, (sx.size, 2))
    if line:                                    # repeat along X with the noise: the line's texture joins
        period = _PERIOD[0]
        g = np.arange(-period / 2, period / 2, step)
        sx, sy = np.meshgrid(g, np.arange(-1.4, 1.4 + step, step))
        base = np.stack([sx.ravel(), sy.ravel()], 1) + rng.uniform(-step * 0.45, step * 0.45, (sx.size, 2))
        seeds = np.concatenate([base + (shift, 0.0) for shift in (-period, 0.0, period)])
    best, second = np.full(x.shape, 9.0), np.full(x.shape, 9.0)
    for px, py in seeds:
        d = np.hypot(wx - px, wy - py)
        second = np.where(d < best, best, np.minimum(second, d))
        best = np.minimum(best, d)
    edge = second - best
    # Open here, closed there, along each wall; wide and narrow by turns.
    opening = smooth((noise(x, y, 35, 1.8, 3) - 0.3) / 0.25)
    pinch = 0.45 + 1.1 * noise(x, y, 33, 3.0, 3)
    heart = np.exp(-(edge / (0.014 * pinch)) ** 2)
    bleed = np.exp(-(edge / (0.055 * pinch)) ** 2) * 0.45
    heat = blur(np.exp(-(edge / 0.12) ** 2) * opening, 6.0) * 0.18
    # Embers: sparks caught in the seams, flaring here and there.
    sparks = (noise(x, y, 34, 9.0, 2) > 0.84) * np.exp(-(edge / 0.03) ** 2) * 0.7
    return np.clip((heart + bleed + sparks) * opening + heat, 0, 1)


def runes(x, y, line):
    """A painted sigil, worn and glowing: rings, a band of runes, spokes and a star (a line: runes between rails)."""
    r, angle = np.hypot(x, y), np.arctan2(y, x)
    if line:
        rails = np.exp(-((np.abs(y) - 0.62) / 0.025) ** 2) + 0.55 * np.exp(-((np.abs(y) - 0.42) / 0.018) ** 2)
        cell = np.floor((x + 1.0) * 4.0)
        within = (x + 1.0) * 4.0 - cell
        bits = (np.sin((cell + 3) * 12.9898) * 43758.5453) % 1.0
        h1, h2 = (bits * 7) % 1.0 * 0.5 - 0.25, (bits * 13) % 1.0 * 0.5 - 0.25
        stem = (np.abs(y) < 0.3) & (np.abs(within - 0.5) < 0.05)
        right = (np.abs(y - h1 - (within - 0.5) * 0.5) < 0.045) & (within > 0.5) & (within < 0.82)
        left = (np.abs(y - h2 + (within - 0.5) * 0.5) < 0.045) & (within > 0.18) & (within < 0.5) \
            & ((bits * 29) % 1.0 > 0.3)
        sigil = np.clip(rails + (stem | right | left) * 0.9, 0, 1)
    else:
        ring = lambda at, w: np.exp(-((r - at) / w) ** 2)  # noqa: E731
        rings = ring(0.86, 0.014) + ring(0.72, 0.014) + 0.8 * ring(0.46, 0.012) + 0.6 * ring(0.2, 0.012)
        cell = np.floor((angle + np.pi) / (2 * np.pi) * 28)
        within = (angle + np.pi) / (2 * np.pi) * 28 - cell
        bits = (np.sin(cell * 12.9898) * 43758.5453) % 1.0
        band = (r > 0.745) & (r < 0.835)
        mark = np.where(r < 0.79, (bits * 8) % 1.0 > 0.4, (bits * 3) % 1.0 > 0.35)
        glyphs = band & (within > 0.2) & (within < 0.75) & mark
        upright = band & (np.abs(within - 0.47) < 0.06)
        spoke_cell = (angle + np.pi) / (2 * np.pi) * 8
        spokes = np.exp(-(((spoke_cell % 1.0) - 0.5) * r * 6.0 / 0.02) ** 2 / 400) * ((r > 0.46) & (r < 0.72))
        star = np.exp(-(np.abs(np.sin(4 * angle)) * r / 0.018) ** 2) * (r < 0.46) * (r > 0.2) * 0.7
        sigil = np.clip(rings + glyphs * 0.85 + upright * 0.5 + spokes * 0.7 + star, 0, 1)
    # Painted, not drawn: softened, a glow around it, worn away in patches.
    soft = blur(sigil, 1.6)
    halo = blur(sigil, 9.0) * 0.8
    wear = 0.3 + 0.9 * smooth((noise(x, y, 41, 2.5, 5) - 0.3) / 0.45)
    return np.clip((soft + halo) * wear, 0, 1)


def streaks(x, y, line=False):
    """Claw gashes torn across the area (a physical blow's swipe): four great rakes, curving a little, tapering at
    their ends, burnt bright down their middles. A line: two gouges ploughed along it, torn open and closed."""
    if line:
        bend = 0.1 * np.sin(x * np.pi * 2.0 / _PERIOD[0] * 2.0) + (noise(x, y, 51, 1.2, 3) - 0.5) * 0.12
        off = np.abs(y + bend) - 0.38
        width = 0.13 * (0.6 + 0.8 * noise(x, y, 52, 2.5, 3))
        torn = smooth((noise(x, y, 53, 1.6, 3) - 0.25) / 0.3)
        gouge = np.exp(-(off / width) ** 2) * 0.4 + np.exp(-(off / (width * 0.3)) ** 2) * 0.65
        return np.clip(gouge * torn + blur(gouge * torn, 5.0) * 0.25, 0, 1)
    along, across = x * 0.8 + y * 0.6, -x * 0.6 + y * 0.8
    bend = 0.12 * np.sin(along * 1.6) + (noise(x, y, 51, 1.2, 3) - 0.5) * 0.08
    lane = (across + bend) / 0.3 + 0.5
    index, within = np.floor(lane), lane - np.floor(lane)
    reach = 0.92 - 0.12 * np.abs(index - 0.5)   # the middle rakes the longest
    taper = smooth((reach - np.abs(along)) / 0.35)
    width = 0.11 * (0.6 + 0.4 * taper) * (0.7 + 0.6 * noise(x, y, 52, 4.0, 3))
    gash = np.exp(-((within - 0.5) / width) ** 2) * (np.abs(index - 0.5) <= 2) * taper
    heart = np.exp(-((within - 0.5) / (width * 0.3)) ** 2) * (np.abs(index - 0.5) <= 2) * taper
    return np.clip(gash * 0.45 + heart * 0.6, 0, 1)


def curls(x, y, line=False):
    """Smoke curling inward on itself: arms of a spiral, warped and wispy (a line: smoke rolling along it in
    billows)."""
    if line:
        wisp = smoke(x, y, 61)
        rolls = 0.5 + 0.5 * np.sin(x * np.pi * 2.0 / _PERIOD[0] * 3.0 + y * 2.5 + (wisp - 0.5) * 5.0)
        return np.clip(rolls ** 2 * (0.35 + 0.65 * wisp), 0, 1)
    r, angle = np.hypot(x, y), np.arctan2(y, x)
    wisp = smoke(x, y, 61)
    arms = 0.5 + 0.5 * np.sin(4 * angle + 8 * r + (wisp - 0.5) * 4.5)
    return np.clip(arms ** 2.5 * (0.35 + 0.65 * wisp) * (0.3 + 0.7 * smooth(r / 0.45)), 0, 1)


def pattern(style, x, y, line=False):
    """The style's pattern (0 to 1) at each point (line: a line's piece, its pattern running on from piece to
    piece)."""
    if style == 'cracked':
        return cracks(x, y, line)
    if style == 'runic':
        return runes(x, y, line)
    if style == 'hazard':
        return streaks(x, y, line)
    return curls(x, y, line)


def styled(kind, rim, style, points=None):
    """The style's texture for a shape: its pattern inside the shape, kept off the rim (points: the texture's own
    points, else grid())."""
    x, y = points or grid()
    d = inside(kind, x, y)
    keep = smooth((d - rim * 1.5) / (rim * 3.0))
    return rgba(WHITE, pattern(style, x, y, is_line(kind)) * keep)


def build(kind, rim, points=None):
    x, y = points or grid()
    d = inside(kind, x, y)
    pixel = 2.0 / SIZE / REACH                  # a pixel's yards (about: the strips' are as fine)
    # The edge, ragged: worn in and out by a little (a flame's licks along it), steadier on the large cuts.
    lick = (noise(x, y, 21, 5.0, 4) - 0.5) * rim * 1.1
    ragged = d + lick
    covered = smooth(ragged / (pixel * 1.5) + 0.5)
    wisps = smoke(x, y, 22)
    # The fill: thin in the middle, thickening to the edge (a boss circle's), its smoke drifting in wisps.
    toward_edge = np.exp(-np.clip(ragged, 0, None) / (rim * 7.0))
    fill = rgba(WHITE, covered * (0.07 + 0.22 * toward_edge + 0.16 * wisps * (0.4 + 0.6 * toward_edge)))
    # The rim: a hot line, brighter and dimmer along its length, in a wide glow bleeding inward.
    flicker = 0.6 + 0.4 * noise(x, y, 23, 7.0, 3)
    core = np.exp(-(ragged / (rim * 0.8)) ** 2) * flicker
    inner = np.exp(-np.clip(ragged, 0, None) / (rim * 4.0)) * (ragged > 0)
    outer = np.exp(-(np.clip(-ragged, 0, None) / (rim * 1.6)) ** 2) * (ragged <= 0)
    glow = (inner * 0.5 + outer * 0.3) * (0.7 + 0.3 * wisps)
    # The timer: smoky, with a bright front at its growing edge.
    front = np.exp(-(ragged / (rim * 3.0)) ** 2)
    timer = rgba(WHITE, covered * np.clip(0.26 + 0.2 * wisps + 0.55 * front, 0, 1))
    return fill, rgba(WHITE, np.clip(core, 0, 1)), rgba(WHITE, np.clip(glow, 0, 1)), timer


def tinted(image, colour):
    """A white texture in a colour (as the game tints it), for the preview."""
    data = np.asarray(image, float).copy()
    data[..., :3] = data[..., :3] * np.array(colour, float) / 255.0
    return Image.fromarray(data.astype(np.uint8), 'RGBA')


def floor():
    """The Firepit's floor for the preview: scorched dark stone and planks under a red light."""
    x, y = grid()
    grain = noise(x * 0.4, y * 3.0, 71, 3.0, 5)
    planks = 0.75 + 0.25 * np.sin(y * 9.0) ** 8
    base = (52, 30, 22)
    shade = (0.7 + 0.5 * grain) * planks
    rgb = np.stack([base[i] * shade for i in range(3)], -1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


def compose(colour, name, kind, rim, style=None, timer_part=0.5):
    """A shape on the floor as the game lays it: fill, half grown timer, the style, the rim's glow and core."""
    fill_c, timer_c, core_c, glow_c = PALETTES[colour]
    fill, core, glow, timer = build(kind, rim)
    lit = floor()
    lit = Image.alpha_composite(lit, tinted(fill, fill_c))
    if timer_part:
        size = int(SIZE * timer_part)
        across_only = is_line(kind)             # a line's piece grows across, its length kept
        small = tinted(timer, timer_c).resize((SIZE if across_only else size, size), Image.LANCZOS)
        grown = Image.new('RGBA', (SIZE, SIZE))
        grown.paste(small, (0 if across_only else (SIZE - size) // 2, (SIZE - size) // 2))
        lit = Image.alpha_composite(lit, grown)
    lit = np.asarray(lit, float)
    adds = [(glow, glow_c), (core, core_c)]
    if style:
        adds.insert(0, (styled(kind, rim, style), tuple(v * 0.8 for v in glow_c)))
    for layer, c in adds:
        add = np.asarray(tinted(layer, c), float)
        lit[..., :3] = np.clip(lit[..., :3] + add[..., :3] * add[..., 3:4] / 255.0, 0, 255)
    return Image.fromarray(lit.astype(np.uint8), 'RGBA')


def preview(out_dir):
    """Every shape in both colours on the Firepit's floor, with and without its likeliest style; and a sheet."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tiles = []
    for colour in ('danger', 'frost'):
        for name, kind, rim in SHAPES:
            image = compose(colour, name, kind, rim)
            image.save(out_dir / f'{colour}_{name}.png')
            tiles.append(image)
        for style in STYLES:
            image = compose(colour, 'circle', 'circle', 0.035, style, 0)
            image.save(out_dir / f'{colour}_circle_{style}.png')
            tiles.append(image)
    columns, cell = 6, 256
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new('RGBA', (columns * cell, rows * cell), (20, 12, 9, 255))
    for index, tile in enumerate(tiles):
        sheet.paste(tile.resize((cell, cell), Image.LANCZOS), ((index % columns) * cell, (index // columns) * cell))
    sheet.save(out_dir / 'sheet.png')


# The long lines (patch_runes FIREPIT_LINES): one model a line, of an even number of yards of a 1 yard half-width.
# Its middle a strip repeating every LINE_PERIOD (line_strip_*, 1024 x 256: X -1 to LINE_PERIOD - 1, edge to edge
# across), from 2 to its length less 2; its start (line_start_*: the line's first 2, its end at 0, with the strip's
# noise, so they join where the strip begins); and its end (line_end<phase>_*: its last 2 past the strip's, the phase
# where the strip stops along its period: the length less 4, of LINE_PERIOD; 0, 2, 4 or 6). Each the decal square's
# size (a 1 yard half-width at 92%).
STRIP_W, STRIP_H = 1024, 256
LINE_PHASES = (0, 2, 4, 6)


def strip_points():
    x = -1.0 + (np.arange(STRIP_W) + 0.5) / STRIP_W * LINE_PERIOD
    y = -((np.arange(STRIP_H) + 0.5) / STRIP_H * 2.0 - 1.0) / REACH
    return tuple(np.meshgrid(x, y))


def lines():
    """The long lines' strip, start and end textures."""
    rim = dict((name, r) for name, _, r in SHAPES)['line_mid']
    x, y = grid()
    pieces = [('line_strip', 'line_mid', strip_points()), ('line_start', 'line_start', (x - 2.0, y))]
    pieces += [(f'line_end{k}', ('line_end', k), (x + k, y)) for k in LINE_PHASES]
    with Period(LINE_PERIOD):
        for prefix, kind, points in pieces:
            for part, image in zip(('fill', 'core', 'glow', 'timer'), build(kind, rim, points)):
                image.save(OUT / f'{prefix}_{part}.png')
            for style in STYLES:
                styled(kind, rim, style, points).save(OUT / f'{prefix}_{style}.png')


# Onyxia's bait pad (src/onyxia_raid.cpp ClutchLook; patch_runes OnyxiaBaitBeacon): "send the breath here", after
# retail's marker for a spot to bait a blow to. beacon_vortex: a vortex of five spiral arms turning in on a bright
# eye, wispy, fading at the eye's edge and the rim (white: the model tints and turns two copies, violet and cyan,
# against each other); beacon_beam: a beam of light standing on the pad, bright at its foot and fading upward, its
# edges soft and streaked.
def beacon_vortex():
    x, y = grid()
    r, angle = np.hypot(x, y), np.arctan2(y, x)
    wisp = smoke(x, y, 83)
    arms = (0.5 + 0.5 * np.cos(5 * angle - 10.0 * r + (wisp - 0.5) * 2.5)) ** 3.5
    reach = smooth(r / 0.25) * (1 - smooth((r - 0.72) / 0.26))
    eye = np.exp(-(r / 0.16) ** 2)
    return rgba(WHITE, np.clip(arms * reach * (0.45 + 0.55 * wisp) + eye * 0.9, 0, 1))


def beacon_beam():
    width, height = 64, 256
    across = np.abs((np.arange(width) + 0.5) / width * 2.0 - 1.0)
    down = (np.arange(height) + 0.5) / height                  # 0 at the top, 1 at the foot
    soft = np.clip(1 - across, 0, 1) ** 1.6
    rise = down ** 1.4 * smooth((1 - down) / 0.04)
    streaks = 0.75 + 0.25 * np.sin(np.arange(width)[None, :] * 0.9 + down[:, None] * 6.0)
    alpha = soft[None, :] * rise[:, None] * streaks
    return rgba(WHITE, np.clip(alpha, 0, 1))


BEACON = {'beacon_vortex': beacon_vortex, 'beacon_beam': beacon_beam}


def main():
    if '--preview' in sys.argv:
        preview(sys.argv[sys.argv.index('--preview') + 1])
        return
    OUT.mkdir(parents=True, exist_ok=True)
    lines()
    for name, kind, rim in SHAPES:
        for part, image in zip(('fill', 'core', 'glow', 'timer'), build(kind, rim)):
            image.save(OUT / f'{name}_{part}.png')
        for style in STYLES:
            styled(kind, rim, style).save(OUT / f'{name}_{style}.png')
    for name, paint in BEACON.items():
        paint().save(OUT / f'{name}.png')
    print(f'{(len(SHAPES) + 2 + len(LINE_PHASES)) * (4 + len(STYLES))} textures in {OUT}')


if __name__ == '__main__':
    main()
