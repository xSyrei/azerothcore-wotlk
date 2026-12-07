#!/usr/bin/env python3
"""Seraph Wings: wings of flowing light on the back (an original design: fans of glowing tendrils, white at the core,
sky blue at the edge), as a 3.3.5a model (M2 264) for a spell visual kit's chest slot, shown for as long as the
wearer's aura lasts (patch_spells.py: the Seraph Wings cloak's).

wings() draws each wing as a fan of tendrils that rise from the shoulder blades, arch out and droop at the tips, every
tendril a ribbon in the wing's plane (seen from behind and the front) and a softer, wider glow along the same path
in the plane and across it (seen from the side). The light flows from the back out along every tendril (the textures
scroll), and each tendril fades in from the back and out toward its tip: its length cut into pieces, each piece in
the layer of its strength (spun_model draws a layer at one opacity). A soft glow sits where they meet the back.

The geometry goes through a glTF (spell_effects.spun_model reads glTF meshes), written next to the model's files.

Model space (the chest attachment's): X forward, Y left, Z up. Usage: python3 angel_wings.py <out dir> [preview.png]
"""

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spell_effects import BLEND_ADD, spun_model     # noqa: E402

NAME = 'Seraph_Wings'
CLIENT_DIR = 'Spells\\Emberforge'
CORE = (1.0, 1.0, 1.0)              # the tendrils' heart
EDGE = (0.42, 0.80, 1.0)            # their glow
LEVELS = 6                          # opacity steps along a tendril
ROOT = (-0.30, 0.10, 0.18)          # where a wing leaves the back (the left one; the right mirrors it)
# Each tendril: angle up from straight out (degrees), length (yards), how far it bends down by its tip (degrees),
# its width at the back (yards), its wave's phase, and where on the back it starts (yards up from ROOT).
TENDRILS = [
    (12, 2.40, 52, 0.15, 0.0, -0.10),
    (28, 2.95, 70, 0.19, 1.3, -0.04),
    (44, 3.30, 88, 0.21, 2.1, 0.02),
    (60, 3.45, 98, 0.20, 0.7, 0.07),
    (76, 3.25, 108, 0.17, 2.9, 0.11),
    (92, 2.80, 118, 0.14, 1.7, 0.14),
]
# Each tendril's wisp: a thinner, fainter strand beside it (its angle, bend and length shifted, its wave its own).
WISP = {'angle': 7, 'bend': -10, 'length': 0.78, 'width': 0.45, 'phase': 2.4}
CURL = 26                           # degrees a tendril's tip flicks back up
STEPS = 28                          # pieces along a tendril
SWEEP_BACK = 0.32                   # yards a tendril leans back per yard along it


def strength(t):
    """A tendril's opacity a share t of the way out: in over the first 10%, out over the last 45%."""
    return min(1.0, t / 0.10) * min(1.0, (1.0 - t) / 0.45)


def path(side, angle, length, bend, phase, rise):
    """Points (M2 axes) along a tendril and the in-plane sideways direction at each: side 1 left, -1 right."""
    points, sideways = [], []
    x, y, z = ROOT[0], ROOT[1] * side, ROOT[2] + rise
    step = length / STEPS
    for i in range(STEPS + 1):
        t = i / STEPS
        a = (math.radians(angle - bend * t ** 1.2 + CURL * t ** 6)
             + 0.20 * math.sin(2 * math.pi * 1.2 * t + phase) * t)
        out, up = math.cos(a), math.sin(a)
        points.append((x, y, z))
        sideways.append((0.0, -up * side, out))         # in the wing's plane, square to the tendril
        x -= SWEEP_BACK * step
        y += out * side * step
        z += up * step
    return points, sideways


def ribbon(points, across, widths, length):
    """A strip along points, widths[i] wide along across[i]: per piece (vertices, uvs, triangles); u across, v along
    (one texture repeat per yard)."""
    pieces = []
    for i in range(len(points) - 1):
        verts, uvs = [], []
        for j in (i, i + 1):
            p, d, w = points[j], across[j], widths[j] / 2
            v = j / (len(points) - 1) * length
            verts += [tuple(p[k] - d[k] * w for k in range(3)), tuple(p[k] + d[k] * w for k in range(3))]
            uvs += [(0.0, v), (1.0, v)]
        pieces.append((verts, uvs, [0, 1, 2, 2, 1, 3]))
    return pieces


def geometry():
    """The meshes, by layer: core and glow at each opacity level, and the glow at the root."""
    layers = {(kind, level): ([], [], []) for kind in ('core', 'glow') for level in range(1, LEVELS + 1)}

    def add(key, piece):
        verts, uvs, tris = layers[key]
        base = len(verts)
        verts += piece[0]
        uvs += piece[1]
        tris += [base + t for t in piece[2]]

    for side in (1, -1):
        strands = []
        for angle, length, bend, width, phase, rise in TENDRILS:
            strands.append((angle, length, bend, width, phase, rise))
            strands.append((angle + WISP['angle'], length * WISP['length'], bend + WISP['bend'],
                            width * WISP['width'], phase + WISP['phase'], rise))
        for angle, length, bend, width, phase, rise in strands:
            points, sideways = path(side, angle, length, bend, phase, rise)
            ts = [i / STEPS for i in range(STEPS + 1)]
            core_w = [width * (1.0 - 0.85 * t) for t in ts]
            glow_w = [w * 3.4 + 0.06 for w in core_w]
            backward = [(1.0, 0.0, 0.0)] * len(points)  # across the wing's plane (seen from the side)
            for kind, strips in (('core', [ribbon(points, sideways, core_w, length)]),
                                 ('glow', [ribbon(points, sideways, glow_w, length),
                                           ribbon(points, backward, [w * 0.6 for w in glow_w], length)])):
                for strip in strips:
                    for i, piece in enumerate(strip):
                        level = round(strength((i + 0.5) / STEPS) * LEVELS)
                        if level:
                            add((kind, level), piece)
    # The glow where the wings leave the back: a card facing back over both roots.
    r = 0.26
    cx, cz = ROOT[0] - 0.02, ROOT[2] + 0.05
    layers[('root', LEVELS)] = ([(cx, r, cz - r), (cx, -r, cz - r), (cx, r, cz + r), (cx, -r, cz + r)],
                                [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)], [0, 1, 2, 2, 1, 3])
    return {key: mesh for key, mesh in layers.items() if mesh[2]}


def textures(out_dir):
    """The tendril core (a bright line with flowing streaks: tiling along its length), the glow (soft, faint
    streaks) and the root's round glow; RGB already lit (drawn additive)."""
    rng = np.random.default_rng(7)
    size_u, size_v = 64, 256
    u = (np.arange(size_u) + 0.5) / size_u * 2 - 1
    v = np.arange(size_v) / size_v
    # Streaks: a few waves along the length (whole numbers of them: it tiles), shifting a little across.
    streak = np.zeros((size_v, size_u))
    for freq in (2, 3, 5, 7, 11):
        phase = rng.uniform(0, 2 * np.pi, size=size_u)
        phase = np.convolve(np.tile(phase, 3), np.ones(9) / 9, 'same')[size_u:2 * size_u]
        streak += np.sin(2 * np.pi * freq * v[:, None] + phase[None, :]) / freq ** 0.6
    streak = (streak - streak.min()) / (streak.max() - streak.min())
    made = []
    for name, sigma, line, flow, gain in (('core', 0.30, 0.10, 0.55, 1.0), ('glow', 0.55, 0.0, 0.45, 0.55)):
        across = np.exp(-(u / sigma) ** 2)
        heart = np.exp(-(u / line) ** 2) if line else np.zeros_like(u)
        alpha = across[None, :] * ((1 - flow) + flow * streak) * gain
        alpha = np.clip(alpha + heart[None, :] * 0.6, 0, 1)
        white = np.clip(heart[None, :] * 1.2 + streak * across[None, :] * 0.25, 0, 1)[..., None]
        rgb = np.array(EDGE)[None, None, :] * (1 - white) + np.array(CORE)[None, None, :] * white
        rgba = np.dstack([rgb * 255, alpha[..., None] * 255]).astype('uint8')
        path = out_dir / f'src_{name}.png'
        Image.fromarray(rgba).save(path)
        made.append(path)
    yy, xx = np.mgrid[0:128, 0:128]
    d = np.hypot(xx - 63.5, yy - 63.5) / 64
    alpha = np.clip(np.exp(-(d / 0.42) ** 2) * 0.9, 0, 1)
    white = np.exp(-(d / 0.18) ** 2)[..., None]
    rgb = np.array(EDGE)[None, None, :] * (1 - white) + np.array(CORE)[None, None, :] * white
    path = out_dir / 'src_root.png'
    Image.fromarray(np.dstack([rgb * 255, alpha[..., None] * 255]).astype('uint8')).save(path)
    made.append(path)
    return made


def write_gltf(meshes, path):
    """meshes (M2 axes) as a glTF (X forward, Y up, Z right) of one primitive each."""
    data, views, accessors, out = b'', [], [], []
    for verts, uvs, tris in meshes:
        index = len(accessors)
        for values, kind, fmt in (([(x, z, -y) for x, y, z in verts], 'VEC3', '3f'), (uvs, 'VEC2', '2f'),
                                  (tris, 'SCALAR', 'I')):
            flat = [c for value in values for c in (value if isinstance(value, tuple) else (value,))]
            chunk = struct.pack(f'<{len(flat)}{fmt[-1]}', *flat)
            views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(chunk)})
            accessors.append({'bufferView': len(views) - 1, 'count': len(values), 'type': kind,
                              'componentType': 5125 if kind == 'SCALAR' else 5126})
            data += chunk
        out.append({'primitives': [{'attributes': {'POSITION': index, 'TEXCOORD_0': index + 1},
                                    'indices': index + 2}]})
    path.with_suffix('.bin').write_bytes(data)
    path.write_text(json.dumps({'asset': {'version': '2.0'}, 'buffers': [{'uri': path.with_suffix('.bin').name,
                                'byteLength': len(data)}], 'bufferViews': views, 'accessors': accessors,
                                'meshes': out}))


def wings(out_dir, name=NAME, client_dir=CLIENT_DIR):
    """Writes <name>.m2, its skin and BLPs into out_dir (their textures named for client_dir); returns their names."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    core, glow, root = textures(out_dir)
    meshes = geometry()
    keys = list(meshes)
    gltf = out_dir / 'src_wings.gltf'
    write_gltf([meshes[key] for key in keys], gltf)
    texture_of = {'core': 0, 'glow': 1, 'root': 2}
    alpha_of = {'core': 1.0, 'glow': 0.55, 'root': 0.7}
    flow = {'core': (0.0, -0.9), 'glow': (0.0, -0.55), 'root': None}  # outward, a yard a second and a bit less
    layers = [{'mesh': n, 'texture': texture_of[kind], 'alpha': alpha_of[kind] * level / LEVELS,
               'scroll': flow[kind], 'blend': BLEND_ADD}
              for n, (kind, level) in enumerate(keys)]
    # Glow first, then the cores over it, the root glow last.
    order = sorted(range(len(layers)), key=lambda n: ('glow', 'core', 'root').index(keys[n][0]))
    return spun_model(core, glow, root, out_dir, name, client_dir, export=str(gltf),
                      layers=[layers[n] for n in order], duration=4000)


if __name__ == '__main__':
    files = wings(sys.argv[1])
    print('\n'.join(files))
