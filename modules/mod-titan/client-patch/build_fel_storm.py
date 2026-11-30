#!/usr/bin/env python3
"""Build the Fel Tempest's storm (patch_runes FelStormFunnel; the rune's Fel Storm, creature 913710): a glowing fel
green tornado of our own, made here. The game's only tornado body is the Sand Vortex, a tan dust devil.

Writes spells/FelStorm/:
- FelStorm.gltf (+ FelStorm.bin): the meshes the spun model turns (models/spell_effects.spun_model):
  0 the outer funnel (narrow at the ground, opening upward, 7 yards high), 1 the inner funnel (tighter, the bright
  core), 2 the swirl at its foot (a flat ring of churned air and embers);
- wind.png: long torn bands of wind (white, their opacity the pattern), tileable both ways, streaked along U (around
  the funnel);
- smoke.png: wispy fel smoke, tileable;
- swirl.png: the foot's churn: curling streaks with sparks.
The model tints them fel green and draws them additive (they glow); the funnels turn and their textures flow upward.

Usage: python3 build_fel_storm.py
"""

import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / 'spells' / 'FelStorm'
SIZE = 256
HEIGHT = 7.0                    # yards (the server scales the storm)
SEGMENTS, RINGS = 40, 22


def funnel(base, top, height, around, up, twist=0.0, spiral=1.2):
    """A funnel's wall: radius from base at the ground to top at height (opening faster near the top), U around
    `around` times, V up `up` times; twist: turns of lean in the wall's seam (a storm's sway); spiral: U slides that
    far from the ground to the top, so the wind's bands wind up the funnel."""
    positions, uvs, triangles = [], [], []
    for ring in range(RINGS + 1):
        t = ring / RINGS
        radius = base + (top - base) * t ** 1.6
        sway = 0.25 * math.sin(t * math.pi * 1.5) * t
        for seg in range(SEGMENTS + 1):
            angle = 2 * math.pi * seg / SEGMENTS + twist * t * 2 * math.pi
            x = radius * math.cos(angle) + sway
            y = radius * math.sin(angle)
            positions.append((x, t * height, -y))           # glTF: Y up
            uvs.append((seg / SEGMENTS * around + t * spiral, t * up))
    row = SEGMENTS + 1
    for ring in range(RINGS):
        for seg in range(SEGMENTS):
            a, b = ring * row + seg, ring * row + seg + 1
            c, d = a + row, b + row
            triangles += [a, c, b, b, c, d]
    return positions, uvs, triangles


def ring(inner, outer, around):
    """A flat ring at the foot: U around, V outward."""
    positions, uvs, triangles = [], [], []
    for step in range(2):
        radius = inner if step == 0 else outer
        for seg in range(SEGMENTS + 1):
            angle = 2 * math.pi * seg / SEGMENTS
            positions.append((radius * math.cos(angle), 0.05, -radius * math.sin(angle)))
            uvs.append((seg / SEGMENTS * around, float(step)))
    row = SEGMENTS + 1
    triangles = []
    for seg in range(SEGMENTS):
        a, b, c, d = seg, seg + 1, row + seg, row + seg + 1
        triangles += [a, c, b, b, c, d]
    return positions, uvs, triangles


def write_gltf(meshes):
    blob, accessors, views, gltf_meshes = b'', [], [], []

    def add(data, kind, count, accessor_type, component, extra=None):
        nonlocal blob
        while len(blob) % 4:
            blob += b'\0'
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)})
        blob += data
        accessor = {'bufferView': len(views) - 1, 'componentType': component, 'count': count, 'type': accessor_type}
        accessor.update(extra or {})
        accessors.append(accessor)
        return len(accessors) - 1

    for positions, uvs, triangles in meshes:
        flat = [c for p in positions for c in p]
        lo = [min(p[k] for p in positions) for k in range(3)]
        hi = [max(p[k] for p in positions) for k in range(3)]
        pos = add(struct.pack(f'<{len(flat)}f', *flat), 'f', len(positions), 'VEC3', 5126, {'min': lo, 'max': hi})
        uv = add(struct.pack(f'<{len(uvs) * 2}f', *[c for t in uvs for c in t]), 'f', len(uvs), 'VEC2', 5126)
        index = add(struct.pack(f'<{len(triangles)}H', *triangles), 'H', len(triangles), 'SCALAR', 5123)
        gltf_meshes.append({'primitives': [{'attributes': {'POSITION': pos, 'TEXCOORD_0': uv}, 'indices': index}]})
    (OUT / 'FelStorm.bin').write_bytes(blob)
    gltf = {'asset': {'version': '2.0', 'generator': 'build_fel_storm.py'},
            'buffers': [{'uri': 'FelStorm.bin', 'byteLength': len(blob)}], 'bufferViews': views,
            'accessors': accessors, 'meshes': gltf_meshes,
            'nodes': [{'mesh': i} for i in range(len(gltf_meshes))],
            'scenes': [{'nodes': list(range(len(gltf_meshes)))}], 'scene': 0}
    (OUT / 'FelStorm.gltf').write_text(json.dumps(gltf, indent=1) + '\n')


def tileable(rng, kmin, kmax, beta, stretch):
    """Tileable noise (a power-law band of waves, a whole number of times across), stretch (along U, along V): below
    1 longer that way."""
    k1 = np.fft.fftfreq(SIZE) * SIZE
    kx, ky = np.meshgrid(k1, k1)
    k = np.hypot(kx / stretch[0], ky / stretch[1])
    amp = np.where((k >= kmin) & (k <= kmax), np.maximum(k, 1) ** -beta, 0.0)
    field = np.real(np.fft.ifft2(amp * np.exp(1j * rng.uniform(0, 2 * np.pi, amp.shape))))
    return (field - field.mean()) / (field.std() + 1e-9)


def rank(field):
    flat = field.ravel()
    ranks = np.empty(flat.size)
    ranks[np.argsort(flat, kind='stable')] = np.linspace(0, 1, flat.size)
    return ranks.reshape(field.shape)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(alpha, name):
    rgba = np.dstack([np.full(alpha.shape + (3,), 255.0), np.clip(alpha, 0, 1) * 255.0])
    Image.fromarray(rgba.astype(np.uint8), 'RGBA').save(OUT / f'{name}.png')


def textures():
    rng = np.random.default_rng(71)
    # Wind: fine lines running around the funnel (along U), each brightening and fading along its length, a few
    # bright crests among them; long wisps between.
    v = (np.arange(SIZE) + 0.5) / SIZE
    lines = np.zeros(SIZE)
    for _ in range(26):
        at, width, strength = rng.uniform(0, 1), rng.uniform(0.004, 0.018), rng.uniform(0.35, 1.0)
        d = np.abs(((v - at + 0.5) % 1.0) - 0.5)
        lines += strength * np.exp(-(d / width) ** 2)
    along = rank(tileable(rng, 1, 8, 1.2, (1.0, 6.0)))     # each line's strength along U (slow, per row)
    wisps = rank(tileable(rng, 2, 50, 1.3, (0.06, 1.0)))
    wind = np.clip(lines[:, None], 0, 1) * smooth(0.25, 0.85, along) + 0.45 * smooth(0.7, 1.0, wisps)
    save(np.clip(wind, 0, 1) * 0.95, 'wind')
    # Smoke: soft wisps.
    wisps = rank(tileable(rng, 2, 40, 1.6, (0.5, 1.0)) + 0.5 * tileable(rng, 6, 80, 1.3, (0.6, 1.0)))
    save(smooth(0.35, 1.0, wisps) * 0.8, 'smoke')
    # Swirl at the foot: curling streaks and sparks.
    curls = rank(tileable(rng, 2, 50, 1.3, (0.2, 1.0)))
    sparks = (rank(tileable(rng, 40, 120, 0.5, (1.0, 1.0))) > 0.985).astype(float)
    fade = np.linspace(1.0, 0.0, SIZE)[:, None] ** 0.7     # V outward: strong inside, gone at the edge
    save((smooth(0.5, 0.95, curls) * 0.8 + sparks) * fade, 'swirl')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write_gltf([funnel(0.35, 2.6, HEIGHT, 3, 2.0, twist=0.15),
                funnel(0.2, 1.5, HEIGHT * 0.9, 2, 2.5, twist=-0.1),
                ring(0.4, 3.0, 2)])
    textures()
    print(f'Wrote {OUT}')


if __name__ == '__main__':
    main()
