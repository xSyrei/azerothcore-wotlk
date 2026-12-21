#!/usr/bin/env python3
"""The Rune of the Radiant Blade's art (spells/PAL_RadiantBlade/, see patch_runes.EFFECTS): the painting's light,
drawn here. Its colours are in the textures (white-hot cores, molten gold, a red-orange fringe of fire), each one's
alpha its strength: the models draw them additive (the sword's own blade and hilt blended), untinted.

- lance_flow.png: the Searing Lance's column, wrapped around a cylinder (U around it, V up it): streaks of light
  running up and down it, white at their hearts, gold, orange at their faint ends. It repeats up and down, so it
  scrolls without a seam.
- lance_core.png: the column's core: a smooth white-gold band, a little flicker of streaks in it (also repeating).
- ray_burst.png: a sunburst: rays of uneven length and width from a white-hot heart, gold out along them, orange at
  their tips.
- holy_ring.png: a shockwave ring: a thin white-gold band, a soft gold glow inside it, sparks thrown off it.
- sweep_arc.png: the Radiant Echo's sweep: a crescent of light (its leading edge bright, its tail fading) with
  flames licking off its outer edge.
- sigil.png: a holy circle: two rings, ticks and runes between them, a sun-star in the middle.
- mote.png: a mote of light with a four-pointed glint.
- glow.png: a soft warm glow.
- streak.png: a falling streak of light (bright at its foot), the Blade's trail.
- sword.png: the Radiant Blade as it falls (point down), drawn on a square so the card keeps it whole: a white-hot
  blade, molten gold edges, its crossguard and hilt gold, flames licking up off it.
- sword_atlas.png: the sword model's own skin: the blade down the left half (V along it, U across it), the hilt's
  gold top right, its grip bottom right.
- seared_mark.png: the Seared brand over an enemy's head: a ring of fire around a sun-blade.
- column.gltf (+ .bin): the Lance's meshes: an open cylinder (radius 1, 1 high, the texture 4 times up it, twice
  around) and a flared foot (radius 1 at the bottom, 0.45 at its top), glTF axes (Y up); patch_runes stretches them
  to the column.
- sword.gltf (+ .bin): the Radiant Blade standing point down in the ground: its blade (a diamond cut, 3.2 yards of
  it above the ground, its tip 0.7 under), its crossguard, grip and pommel, and a wider shell of the blade for its
  glow.

Usage: python3 build_radiant_blade_art.py
"""

import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE / 'spells' / 'PAL_RadiantBlade'

WHITE = np.array([1.0, 0.98, 0.9])
GOLD = np.array([1.0, 0.78, 0.3])
MOLTEN = np.array([1.0, 0.55, 0.12])
FIRE = np.array([0.95, 0.28, 0.06])


def heat(level):
    """A colour for each strength (0 to 1): fire red-orange faint, molten, gold, white-hot at the top."""
    level = np.clip(level, 0.0, 1.0)[..., None]
    stops = [(0.0, FIRE), (0.3, MOLTEN), (0.58, GOLD), (0.92, WHITE), (1.0, WHITE)]
    out = np.zeros(level.shape[:-1] + (3,))
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        t = np.clip((level - a) / (b - a), 0.0, 1.0)
        inside = (level >= a) & (level <= b)
        out = np.where(inside, ca * (1 - t) + cb * t, out)
    return out


def save(name, rgb, alpha):
    """RGBA from colours (0 to 1) and strength (0 to 1)."""
    alpha = np.clip(alpha, 0.0, 1.0)
    data = np.concatenate([np.clip(rgb, 0, 1), alpha[..., None]], axis=-1)
    Image.fromarray((data * 255 + 0.5).astype(np.uint8), 'RGBA').save(OUT / f'{name}.png')


def grid(size):
    """Coordinates from -1 to 1 across a square: x, y, radius, angle."""
    axis = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(axis, axis)
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def periodic_noise(rng, width, height, waves_u, waves_v, count=40):
    """Smooth noise repeating across both edges: a sum of waves of whole numbers of turns."""
    u = np.arange(width)[None, :] / width * 2 * math.pi
    v = np.arange(height)[:, None] / height * 2 * math.pi
    out = np.zeros((height, width))
    for _ in range(count):
        ku, kv = rng.integers(*waves_u), rng.integers(*waves_v)
        out += rng.uniform(0.3, 1.0) * np.sin(ku * u + kv * v + rng.uniform(0, 2 * math.pi))
    out -= out.min()
    return out / out.max()


def lance_flow():
    rng = np.random.default_rng(9101)
    w, h = 256, 512
    streaks = periodic_noise(rng, w, h, (4, 18), (0, 3), 50) ** 2.2
    fine = periodic_noise(rng, w, h, (20, 48), (1, 5), 30)
    level = np.clip(streaks * 1.1 + fine * 0.25 - 0.05, 0, 1)
    save('lance_flow', heat(0.35 + 0.65 * level), level * 0.95)


def lance_core():
    rng = np.random.default_rng(9102)
    w, h = 64, 256
    flicker = periodic_noise(rng, w, h, (2, 8), (1, 4), 20)
    level = 0.75 + 0.25 * flicker
    save('lance_core', heat(0.8 + 0.2 * flicker), level)


def ray_burst():
    rng = np.random.default_rng(9103)
    size = 512
    _, _, r, a = grid(size)
    rays = np.zeros_like(r)
    for _ in range(26):
        centre, width = rng.uniform(-math.pi, math.pi), rng.uniform(0.02, 0.07)
        reach = rng.uniform(0.55, 0.98)
        d = np.angle(np.exp(1j * (a - centre)))
        rays = np.maximum(rays, np.exp(-(d / width) ** 2) * np.clip(1 - r / reach, 0, 1) ** 0.8)
    heart = np.exp(-(r / 0.16) ** 2)
    level = np.clip(rays * 0.9 + heart + np.exp(-(r / 0.45) ** 2) * 0.25, 0, 1)
    colour = heat(np.clip(level * 0.7 + (1 - r) * 0.45, 0, 1))
    save('ray_burst', colour, level * np.clip((1 - r) / 0.08, 0, 1))


def holy_ring():
    rng = np.random.default_rng(9104)
    size = 512
    x, y, r, a = grid(size)
    band = np.exp(-((r - 0.9) / 0.025) ** 2)
    inner = np.clip((r - 0.5) / 0.4, 0, 1) ** 2 * (r < 0.92) * 0.35
    sparks = np.zeros_like(r)
    for _ in range(70):
        sa, sr = rng.uniform(-math.pi, math.pi), rng.uniform(0.8, 0.97)
        sx, sy = sr * math.cos(sa), sr * math.sin(sa)
        sparks += np.exp(-(((x - sx) ** 2 + (y - sy) ** 2) / rng.uniform(0.00004, 0.00018)))
    level = np.clip(band + inner + sparks, 0, 1)
    save('holy_ring', heat(0.45 + 0.55 * np.clip(band + sparks, 0, 1)), level * (r < 0.99))


def sweep_arc():
    rng = np.random.default_rng(9105)
    size = 512
    x, y, r, a = grid(size)
    span = math.radians(150)
    along = np.mod(a, 2 * math.pi) / span                  # 0 at the tail, 1 at the leading edge
    inside = along <= 1.0
    radial = np.exp(-((r - 0.78) / (0.03 + 0.09 * np.clip(along, 0, 1))) ** 2)
    lead = np.clip(along, 0, 1) ** 1.6
    flames = periodic_noise(rng, size, size, (6, 20), (6, 20), 30)
    outer = np.clip((r - 0.8) / 0.15, 0, 1) * np.clip(1 - (r - 0.8) / 0.18, 0, 1) * flames * lead
    level = np.where(inside, np.clip(radial * lead * 1.2 + outer * 0.9, 0, 1), 0.0)
    colour = heat(np.clip(radial * lead * 1.1, 0, 1) * 0.7 + 0.3)
    save('sweep_arc', colour, level)


def sigil():
    size = 512
    x, y, r, a = grid(size)

    def ring(radius, width):
        return np.exp(-((r - radius) / width) ** 2)

    level = ring(0.93, 0.012) + ring(0.86, 0.008) + ring(0.58, 0.01) * 0.8 + ring(0.5, 0.006) * 0.7
    ticks = (np.cos(a * 48) > 0.93) * ((r > 0.865) & (r < 0.925)) * 0.8
    glyphs = (np.cos(a * 12) > 0.55) * (np.sin(a * 36) > 0.1) * ((r > 0.64) & (r < 0.8)) * 0.6
    star = np.clip(1 - r / (0.42 * (0.25 + 0.75 * np.abs(np.cos(a * 4)) ** 6)), 0, 1) * 0.9
    star += np.clip(1 - r / (0.3 * (0.3 + 0.7 * np.abs(np.cos(a * 4 + math.pi / 4)) ** 8)), 0, 1) * 0.6
    level = np.clip(level + ticks + glyphs + star, 0, 1)
    soft = np.asarray(Image.fromarray((level * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))) / 255
    level = np.clip(level * 0.8 + soft * 0.6, 0, 1) * (r < 0.98)
    save('sigil', heat(0.5 + 0.5 * level), level)


def mote():
    size = 128
    x, y, r, a = grid(size)
    glint = (np.exp(-(x / 0.035) ** 2) * np.exp(-np.abs(y) / 0.35)
             + np.exp(-(y / 0.035) ** 2) * np.exp(-np.abs(x) / 0.35))
    level = np.clip(np.exp(-(r / 0.22) ** 2) + glint * 0.8 + np.exp(-(r / 0.5) ** 2) * 0.25, 0, 1)
    save('mote', heat(0.55 + 0.45 * level), level * (r < 1))


def glow():
    size = 128
    _, _, r, _ = grid(size)
    level = np.clip(1 - r, 0, 1) ** 2.2
    save('glow', heat(0.6 + 0.4 * level), level)


def streak():
    size = 256
    x, y, r, a = grid(size)
    width = 0.06 + 0.1 * (y + 1) / 2                       # widening to its foot (the bottom)
    level = np.exp(-(x / width) ** 2) * np.clip((y + 1) / 2, 0, 1) ** 1.5 * np.clip((1 - y) / 0.15, 0, 1)
    save('streak', heat(0.5 + 0.5 * level), level)


def sword_shape(x, y):
    """The sword drawn point down on a square (x, y from -1 to 1, y down): blade, guard, grip, pommel, each a mask
    (0 to 1), and how near the blade's middle line it is."""
    tip, guard_y = 0.92, -0.42
    blade_half = 0.095 * np.clip((tip - y) / 0.35, 0, 1) ** 0.6
    in_blade = (y > guard_y) & (y < tip) & (np.abs(x) < blade_half)
    middle = np.where(in_blade, 1 - np.abs(x) / np.maximum(blade_half, 1e-6), 0.0)
    guard = (np.abs(y - (guard_y - 0.03)) < 0.035) & (np.abs(x) < 0.3 - 0.4 * np.abs(y - guard_y + 0.03))
    grip = (y < guard_y - 0.06) & (y > -0.8) & (np.abs(x) < 0.035)
    pommel = np.hypot(x, (y + 0.84) * 1.2) < 0.06
    return in_blade.astype(float), middle, guard.astype(float), grip.astype(float), pommel.astype(float)


def sword():
    rng = np.random.default_rng(9106)
    size = 512
    x, y, r, a = grid(size)
    blade, middle, guard, grip, pommel = sword_shape(x, y)
    flames = periodic_noise(rng, size, size, (8, 26), (3, 9), 30)
    hull = np.asarray(Image.fromarray((blade * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))) / 255
    licks = np.clip(hull * 2.2 - blade, 0, 1) * flames * np.clip((y + 0.5) / 1.4, 0, 1)
    aura = np.asarray(Image.fromarray(((blade + guard) * 255).clip(0, 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(28))) / 255
    metal = blade * (0.55 + 0.45 * middle ** 0.5) + (guard + pommel) * 0.75 + grip * 0.45
    level = np.clip(metal + licks * 0.9 + aura * 0.6, 0, 1)
    colour = heat(np.clip(blade * (0.7 + 0.3 * middle) + (guard + pommel) * 0.62 + grip * 0.4
                          + licks * 0.35 + aura * 0.45, 0, 1))
    save('sword', colour, level)


def sword_atlas():
    rng = np.random.default_rng(9107)
    size = 256
    v, u = np.meshgrid(np.arange(size) / size, np.arange(size) / size, indexing='ij')
    rgb = np.zeros((size, size, 3))
    alpha = np.ones((size, size))
    left = u < 0.5
    across = np.abs(u / 0.5 - 0.5) * 2                       # 0 down the blade's middle, 1 at its edges
    grain = periodic_noise(rng, size, size, (1, 3), (10, 30), 20)
    blade = heat(np.clip(0.98 - across * 0.45 - grain * 0.06, 0, 1))
    edge = np.clip((across - 0.82) / 0.18, 0, 1)[..., None]
    blade = blade * (1 - edge) + MOLTEN * edge
    rgb[left] = blade[left]
    # The hilt's pieces: each in its own cell, kept clear of the others (the box UVs sit inside them), shaded
    # whichever way a face turns: bright at the middle, darker toward the cell's edges like a bevel, no pattern
    # small enough to break up on faces this narrow.
    soft = periodic_noise(rng, size, size, (1, 4), (1, 4), 16)
    for v0, v1, kind in ((0.0, 0.25, 'gold'), (0.25, 0.5, 'gold'), (0.5, 1.0, 'grip')):
        cell = (~left) & (v >= v0) & (v < v1)
        cu = np.clip((u - 0.5) / 0.5, 0, 1)
        cv = np.clip((v - v0) / (v1 - v0), 0, 1)
        bevel = np.clip(np.minimum(np.minimum(cu, 1 - cu), np.minimum(cv, 1 - cv)) * 2, 0, 1) ** 0.6
        if kind == 'gold':
            shade = np.clip(0.6 + 0.4 * bevel + (soft - 0.5) * 0.08, 0, 1)[..., None]
            shine = np.clip((shade - 0.75) / 0.25, 0, 1) ** 2 * 0.6
            colour = GOLD * shade * (1 - shine) + WHITE * shine
        else:
            wrap = 0.5 + 0.5 * np.sin((cv * 14 + cu * 2) * 2 * math.pi)
            shade = 0.6 + 0.3 * bevel + wrap * 0.15 + (soft - 0.5) * 0.06
            colour = np.array([0.5, 0.16, 0.08]) * shade[..., None]
        rgb[cell] = np.clip(colour, 0, 1)[cell]
    save('sword_atlas', rgb, alpha)


def seared_mark():
    rng = np.random.default_rng(9108)
    size = 256
    x, y, r, a = grid(size)
    flames = periodic_noise(rng, size, size, (6, 16), (6, 16), 30)
    ring = np.exp(-((r - 0.7) / 0.06) ** 2) * (0.6 + 0.6 * flames)
    blade, middle, guard, grip, pommel = sword_shape(x * 1.6, y * 1.25)
    rays = np.clip(np.cos(a * 8), 0, 1) ** 6 * np.clip(1 - np.abs(r - 0.48) / 0.12, 0, 1) * 0.6
    level = np.clip(ring + blade + guard + pommel * 0.8 + rays + np.exp(-(r / 0.3) ** 2) * 0.3, 0, 1)
    colour = heat(np.clip(blade * 0.95 + guard * 0.7 + rays * 0.8 + ring * 0.45, 0, 1))
    save('seared_mark', colour, level * (r < 0.98))


# ---- meshes (glTF: Y up) ---------------------------------------------------------------------------------------

def write_gltf(name, meshes):
    """meshes: [(positions [(x, y, z)], uvs [(u, v)], indices)]: one glTF with a mesh each, one buffer."""
    blob, views, accessors, out = b'', [], [], []
    for positions, uvs, indices in meshes:
        refs = {}
        for key, data, fmt, kind, width in (('POSITION', positions, '3f', 'VEC3', 3),
                                            ('TEXCOORD_0', uvs, '2f', 'VEC2', 2),
                                            ('indices', indices, 'H', 'SCALAR', 1)):
            flat = [c for item in data for c in (item if width > 1 else (item,))]
            raw = struct.pack(f'<{len(flat)}{fmt[-1]}', *flat)
            blob += b'\0' * (-len(blob) % 4)
            views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw)})
            accessor = {'bufferView': len(views) - 1, 'componentType': 5123 if key == 'indices' else 5126,
                        'count': len(data), 'type': kind}
            if key == 'POSITION':
                accessor['min'] = [min(p[i] for p in data) for i in range(3)]
                accessor['max'] = [max(p[i] for p in data) for i in range(3)]
            accessors.append(accessor)
            refs[key] = len(accessors) - 1
            blob += raw
        out.append({'primitives': [{'attributes': {'POSITION': refs['POSITION'], 'TEXCOORD_0': refs['TEXCOORD_0']},
                                    'indices': refs['indices']}]})
    (OUT / f'{name}.bin').write_bytes(blob)
    gltf = {'asset': {'version': '2.0', 'generator': 'build_radiant_blade_art.py'},
            'buffers': [{'uri': f'{name}.bin', 'byteLength': len(blob)}], 'bufferViews': views,
            'accessors': accessors, 'meshes': out, 'nodes': [{'mesh': i} for i in range(len(out))],
            'scenes': [{'nodes': list(range(len(out)))}], 'scene': 0}
    (OUT / f'{name}.gltf').write_text(json.dumps(gltf, indent=1) + '\n')


def tube(bottom, top, height, sides=24, rings=16, around=2, up=4):
    """An open tube from radius bottom at y 0 to top at height, in rings bands (so a fading top fades smoothly): U
    around it (around repeats), V from up (its foot) to 0 (its top)."""
    positions, uvs, indices = [], [], []
    for i in range(sides + 1):
        angle = 2 * math.pi * i / sides
        for k in range(rings + 1):
            t = k / rings
            radius = bottom + (top - bottom) * t
            positions.append((radius * math.cos(angle), height * t, radius * math.sin(angle)))
            uvs.append((around * i / sides, up * (1 - t)))
    for i in range(sides):
        for k in range(rings):
            a, b = i * (rings + 1) + k, (i + 1) * (rings + 1) + k
            indices += [a, b, a + 1, a + 1, b, b + 1]
    return positions, uvs, indices


def prism(sections, u_range, v_range):
    """A solid cut along Y from sections [(y, half width (x), half thickness (z))]: a diamond at each, joined
    (UV: u across the width within u_range, v along Y within v_range)."""
    positions, uvs, indices = [], [], []
    ys = [s[0] for s in sections]
    lo, hi = min(ys), max(ys)
    for y, w, t in sections:
        v = v_range[0] + (v_range[1] - v_range[0]) * (hi - y) / (hi - lo)
        for x, z, u in ((-w, 0.0, 0.0), (0.0, t, 0.5), (w, 0.0, 1.0), (0.0, -t, 0.5)):
            positions.append((x, y, z))
            uvs.append((u_range[0] + (u_range[1] - u_range[0]) * u, v))
    for k in range(len(sections) - 1):
        for side in range(4):
            a, b = 4 * k + side, 4 * k + (side + 1) % 4
            c, d = a + 4, b + 4
            indices += [a, b, c, b, d, c]
    return positions, uvs, indices


def box(cx, cy, cz, hx, hy, hz, u_range, v_range):
    positions, uvs, indices = [], [], []
    corners = [(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    faces = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    for face in faces:
        base = len(positions)
        for k, corner in enumerate(face):
            sx, sy, sz = corners[corner]
            positions.append((cx + sx * hx, cy + sy * hy, cz + sz * hz))
            uvs.append((u_range[k in (1, 2)], v_range[k in (2, 3)]))
        indices += [base, base + 1, base + 2, base, base + 2, base + 3]
    return positions, uvs, indices


def merge(*parts):
    positions, uvs, indices = [], [], []
    for p, u, i in parts:
        offset = len(positions)
        positions += p
        uvs += u
        indices += [offset + k for k in i]
    return positions, uvs, indices


def meshes():
    write_gltf('column', [tube(1.0, 1.0, 1.0), tube(1.0, 0.45, 1.0, rings=6, up=1)])
    tip, guard = -0.7, 3.2
    blade = [(tip, 0.0, 0.0), (tip + 0.5, 0.15, 0.04), (tip + 1.6, 0.2, 0.055), (guard, 0.22, 0.06)]
    shell = [(y, w * 1.9 + 0.08, t * 3.0 + 0.06) for y, w, t in blade]
    # UVs kept 6 texels inside each atlas cell, so its neighbours never bleed in as the texture shrinks.
    hilt = merge(box(0.0, guard + 0.08, 0.0, 0.62, 0.08, 0.1, (0.53, 0.97), (0.03, 0.22)),
                 box(0.0, guard + 0.5, 0.0, 0.05, 0.34, 0.05, (0.53, 0.97), (0.53, 0.97)),
                 box(0.0, guard + 0.92, 0.0, 0.11, 0.09, 0.11, (0.53, 0.97), (0.28, 0.47)))
    write_gltf('sword', [prism(blade, (0.02, 0.48), (0.0, 1.0)), hilt, prism(shell, (0.0, 1.0), (0.0, 1.0))])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for make in (lance_flow, lance_core, ray_burst, holy_ring, sweep_arc, sigil, mote, glow, streak, sword,
                 sword_atlas, seared_mark, meshes):
        make()
    print(f'Wrote {OUT}')


if __name__ == '__main__':
    main()
