#!/usr/bin/env python3
"""Wings of the Elysian: great feathered wings of ivory and gold, as an animated 3.3.5a model (M2 264) for a spell
visual kit's chest slot (patch_spells.py: the Wings of the Elysian cosmetic's).

Not light like the other wings (angel_wings.py's tendrils): sculpted wings, every feather its own card, laid as a
bird's are. Off a shoulder, an elbow and a wrist up the leading edge hang the flight feathers (ten primaries fanning
off the hand, twelve secondaries off the forearm, tertials by the body), ivory with a gold rim, shaft and tip; over
their roots lie rows of coverts (greater and median: white in broad gold; lesser and marginal along the leading edge:
plates of engraved gold), scapulars over the shoulder and an alula at the wrist. Feathers are alpha-keyed and write
depth, so they hide one another as a wing's do.

On them, all additive:

- a wave of golden light rolls out across the flight feathers, root to tip, lighting their rims and shafts;
- a sun stands behind the head: an engraved ring turning slowly, two fans of rays turning against each other;
- golden sparks rise off the wings; feathers of light spiral slowly down around the wearer;
- the shoulders glow where the wings leave the back.

It all moves on global sequences (the model's one Stand loops underneath): the wings beat slowly, the beat rolling
out from shoulder to elbow to wrist; each primary flutters on its own bone.

Model space (the chest attachment's): X forward, Y left, Z up. Usage: python3 elysian_wings.py <out dir>
"""

import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blp                                                                           # noqa: E402
from spell_effects import (ANIM_STAND, BLEND_ADD, BONE_TRANSFORMED, NO_DEPTH_WRITE, TWO_SIDED, UNLIT,  # noqa: E402
                           comp_quat)
from wowexport_to_m2 import SEQUENCE_IN_MODEL, Blob, empty_track, track                 # noqa: E402

NAME = 'Elysian_Wings'
CLIENT_DIR = 'Spells\\Emberforge'
BLEND_ALPHA_KEY = 1
SAMPLES = 24                        # keys per loop of a motion

# Where the wing's surface sits: its plane leaves the back at ORIGIN (the left wing; the right mirrors it), runs out
# along U (swept back) and up along W (leaning back), cupping back toward the tips.
ORIGIN = (-0.31, 0.10, -0.14)
SWEEP, LEAN, CUP = 0.16, 0.10, 0.05
# The leading edge, in the wing's plane (u out, w up, yards): shoulder, elbow, wrist, the hand's end.
SHOULDER, ELBOW, WRIST, HAND = (0.0, 0.0), (0.50, 0.56), (0.98, 1.18), (1.36, 1.66)
# Flight feathers: their angle in the plane (degrees up from straight out) along the leading edge (s: 0 shoulder,
# 1 elbow, 2 wrist, 3 the hand's end)
ANGLES = ((0.0, -112), (1.0, -100), (2.0, -62), (2.02, -55), (3.0, 40))
PRIMARIES = (1.00, 1.08, 1.16, 1.24, 1.31, 1.37, 1.41, 1.42, 1.38, 1.28)     # inner to outer
SECONDARIES = 12
SECONDARY_LENGTH = (0.98, 1.06)     # at the elbow, at the wrist
TERTIALS = ((0.30, 0.86), (0.52, 0.94), (0.72, 0.99), (0.90, 1.02))       # (s, length)
FLIGHT_WIDTH = 0.23
# Covert rows: (count, s from, s to, length, width, offset down the feather from the edge, layer, style)
COVERTS = [
    (20, 0.95, 3.0, 0.60, 0.20, 0.10, 1, 'covert'),     # greater
    (24, 0.40, 3.0, 0.38, 0.17, 0.04, 2, 'covert'),     # median
    (28, 0.15, 2.95, 0.25, 0.13, 0.00, 3, 'scale'),     # lesser
    (26, 0.05, 2.90, 0.15, 0.10, -0.05, 4, 'scale'),    # marginal: right on the leading edge
]
SCAPULARS = 6

# Motion
BEAT_MS = 4400                      # one slow beat
BEAT = (7.0, 5.0, 6.5)              # degrees the shoulder, elbow and wrist lift
BEAT_LAG = 0.7                      # radians each joint runs behind the one before
SWAY = 2.5                          # degrees the wing sweeps forward and back
FLUTTER_MS = 1900
FLUTTER = 2.6                       # degrees each primary spreads and closes
WAVE_MS = 3200                      # the golden wave across the feathers
WAVE_BANDS = 8
HALO_MS, RAYS_MS = (36000, 52000), (24000, -31000)
HALO_CENTER, HALO_R = (-0.44, 0.0, 0.46), 0.62
SPARKS = ((22, 2300, 3), (22, 2900, 8), (20, 3600, 13))     # count, ms per rise, seed
SPARK_RISE = 1.5
FALLING = ((10, 5200, 15000, 4), (9, 6400, -19000, 9))     # count, ms per fall, ms per turn, seed
FALL = 1.9

# Colors
IVORY = np.array([0.99, 0.975, 0.94])
GOLD_DEEP, GOLD, GOLD_BRIGHT = np.array([0.55, 0.34, 0.08]), np.array([0.90, 0.66, 0.24]), np.array([1.0, 0.91, 0.60])
LIGHT = (1.0, 0.86, 0.48)           # the additive light's color (times each texture's own)

FLIGHT_T, COVERT_T, SCALE_T, RIM_T, HALO_T, RAYS_T, SPARK_T, MOTE_T, BLOOM_T = range(9)
MATERIALS = [(UNLIT | TWO_SIDED, BLEND_ALPHA_KEY), (UNLIT | TWO_SIDED | NO_DEPTH_WRITE, BLEND_ADD)]
SOLID, GLOW = 0, 1


# ---------------------------------------------------------------------------------------------------------------
# The wing's surface

def _norm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def basis(side):
    u = _norm((-SWEEP, side, 0.0))
    w = _norm((-LEAN, 0.0, 1.0))
    n = _norm(np.cross(u, w))
    return u, w, (n if n[0] < 0 else -n)            # the dorsal normal faces back (-X)


def surface(side, u, w):
    """The point of the left (1) or right (-1) wing's surface at (u, w)."""
    bu, bw, dorsal = basis(side)
    origin = np.array([ORIGIN[0], ORIGIN[1] * side, ORIGIN[2]])
    return origin + u * bu + w * bw + dorsal * CUP * u * u


EDGE = (SHOULDER, ELBOW, WRIST, HAND)


def edge_point(s):
    """The leading edge s of the way along (0 shoulder ... 3 the hand's end), in the plane (Catmull-Rom)."""
    s = min(max(s, 0.0), 3.0)
    i = min(int(s), 2)
    t = s - i
    p = [np.array(EDGE[max(0, min(3, k))]) for k in (i - 1, i, i + 1, i + 2)]
    return 0.5 * (2 * p[1] + (-p[0] + p[2]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t
                  + (-p[0] + 3 * p[1] - 3 * p[2] + p[3]) * t ** 3)


def flight_angle(s):
    for (s0, a0), (s1, a1) in zip(ANGLES, ANGLES[1:]):
        if s <= s1:
            return a0 + (a1 - a0) * (s - s0) / (s1 - s0)
    return ANGLES[-1][1]


def feather(side, base, angle, length, width, lift=0.0, curl=0.06, twist=10.0, segments=5):
    """A feather's card from base (u, w) along angle (degrees, in the plane), lift yards off the surface (dorsal):
    vertices along it in pairs (leading, trailing edge), u across (0 leading, 1 trailing), v along (0 at the quill)."""
    _, _, dorsal = basis(side)
    a = math.radians(angle)
    direction = np.array([math.cos(a), math.sin(a)])
    trailing = np.array([math.sin(a), -math.cos(a)])
    verts, uvs = [], []
    for i in range(segments + 1):
        t = i / segments
        p2 = np.array(base) + direction * length * t
        p = surface(side, *p2) + dorsal * (lift + curl * length * t * t)
        across = surface(side, *(p2 + trailing * 0.01)) - surface(side, *p2)
        across = _norm(across)
        tw = math.radians(twist) * t
        across = across * math.cos(tw) + dorsal * math.sin(tw)
        half = width / 2
        verts += [tuple(p - across * half), tuple(p + across * half)]
        uvs += [(0.0, t), (1.0, t)]
    tris = []
    for i in range(segments):
        a0 = 2 * i
        tris += [a0, a0 + 1, a0 + 2, a0 + 2, a0 + 1, a0 + 3]
    return verts, uvs, tris


QUAD_UVS = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
QUAD_TRIS = [0, 1, 2, 2, 1, 3]


def card(center, a, b, size_a, size_b):
    """A quad about center spanning a and b (unit vectors), v along b."""
    c, a, b = np.array(center), np.array(a), np.array(b)
    return [tuple(c + sa * a * size_a + sb * b * size_b) for sa, sb in ((-1, -1), (1, -1), (-1, 1), (1, 1))]


# ---------------------------------------------------------------------------------------------------------------
# Bones: parent, pivot and motion: ('rot', ms, f(t) -> (axis, radians)), ('move', ms, f(t) -> xyz) or None.

def axis_angle(axis, angle):
    s = math.sin(angle / 2)
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(angle / 2))


def beat(t, j):
    """A joint's lift (0 to 1 of its amplitude) t of the way through the beat: a slow rise, a stronger stroke down."""
    w = 2 * math.pi * t - j * BEAT_LAG
    return math.sin(w) + 0.22 * math.sin(2 * w - 0.6)


def rig():
    bones = [{'parent': -1, 'pivot': (0.0, 0.0, 0.0), 'motion': None}]
    joints, primaries = {}, {}
    for side in (1, -1):
        _, _, dorsal = basis(side)
        parent = 0
        for j, point in enumerate((SHOULDER, ELBOW, WRIST)):
            pivot = tuple(surface(side, *point))

            def motion(t, s=side, j=j):
                lift = s * math.radians(BEAT[j]) * beat(t, j)
                sway = math.radians(SWAY) * math.sin(2 * math.pi * t - j * BEAT_LAG + 1.3) if j == 0 else 0.0
                size = math.hypot(lift, sway) or 1e-9
                return (lift / size, 0.0, sway / size), size
            bones.append({'parent': parent, 'pivot': pivot, 'motion': ('rot', BEAT_MS, motion)})
            parent = len(bones) - 1
            joints[(side, j)] = parent
        for i in range(len(PRIMARIES)):
            s = 2.0 + i / (len(PRIMARIES) - 1)
            pivot = tuple(surface(side, *edge_point(s)))

            def flutter(t, i=i, d=tuple(dorsal)):
                return d, math.radians(FLUTTER) * math.sin(2 * math.pi * t + i * 0.7) * (0.5 + i / 18)
            bones.append({'parent': joints[(side, 2)], 'pivot': pivot, 'motion': ('rot', FLUTTER_MS, flutter)})
            primaries[(side, i)] = len(bones) - 1
    halo = []
    for period in HALO_MS[:1] + RAYS_MS:
        halo.append(len(bones))
        way = 1 if period > 0 else -1
        bones.append({'parent': 0, 'pivot': HALO_CENTER,
                      'motion': ('rot', abs(period), lambda t, w=way: ((1.0, 0.0, 0.0), w * 2 * math.pi * t))})
    sparks = []
    for _, period, _ in SPARKS:
        sparks.append(len(bones))
        bones.append({'parent': 0, 'pivot': (0.0, 0.0, 0.0),
                      'motion': ('move', period, lambda t: (-0.25 * t, 0.0, SPARK_RISE * t))})
    falling = []
    for _, period, turn, _ in FALLING:
        way = 1 if turn > 0 else -1
        bones.append({'parent': 0, 'pivot': (0.0, 0.0, 0.0),
                      'motion': ('rot', abs(turn), lambda t, w=way: ((0.0, 0.0, 1.0), w * 2 * math.pi * t))})
        bones.append({'parent': len(bones) - 1, 'pivot': (0.0, 0.0, 0.0),
                      'motion': ('move', period, lambda t: (0.0, 0.0, -FALL * t))})
        falling.append(len(bones) - 1)
    return bones, joints, primaries, halo, sparks, falling


def wave_alpha(band):
    """A wave band's light t of the way through the wave: a glow, a bright crest passing (root bands first)."""
    phase = band / WAVE_BANDS * 0.55

    def f(t):
        d = (t - phase + 0.5) % 1.0 - 0.5
        return 0.22 + 0.78 * math.exp(-(d / 0.075) ** 2)
    return f


def rise_alpha(t):
    return min(1.0, t / 0.15) * min(1.0, (1.0 - t) / 0.5)


def fall_alpha(t):
    return min(1.0, t / 0.2) * min(1.0, (1.0 - t) / 0.35)


def breathe(low, ms_phase=0.0):
    return lambda t: low + (1 - low) * (0.5 + 0.5 * math.sin(2 * math.pi * t + ms_phase))


# ---------------------------------------------------------------------------------------------------------------
# Geometry: batches {texture, material, alpha, tint, pulse: (ms, f) or None, plane, verts, uvs, tris, skin}

def geometry():
    batches, order = {}, []

    def batch(key, **spec):
        if key not in batches:
            batches[key] = {'verts': [], 'uvs': [], 'tris': [], 'skin': [], 'tint': (1.0, 1.0, 1.0),
                            'pulse': None, 'alpha': 1.0, 'plane': 0, **spec}
            order.append(key)
        return batches[key]

    def add(b, mesh, bone):
        verts, uvs, tris = mesh
        base = len(b['verts'])
        b['verts'] += list(verts)
        b['uvs'] += list(uvs)
        b['tris'] += [base + t for t in tris]
        b['skin'] += [[(bone, 1.0)]] * len(verts)

    bones, joints, primaries, halo, sparks, falling = rig()

    def joint_of(s):
        return joints[(SIDE, 0 if s < 1.0 else 1 if s < 2.0 else 2)]

    rng = np.random.default_rng(11)
    flight_tips = []
    for SIDE in (1, -1):
        _, _, dorsal = basis(SIDE)
        flight = batch(('flight', SIDE), texture=FLIGHT_T, material=SOLID)
        covert = batch(('covert', SIDE), texture=COVERT_T, material=SOLID)
        scale = batch(('scale', SIDE), texture=SCALE_T, material=SOLID)

        def rimmed(mesh, s, bone):
            """The feather's light: its card a little larger, a hair either side of it, in its wave band."""
            band = min(WAVE_BANDS - 1, int(s / 3.0 * WAVE_BANDS))
            b = batch(('rim', SIDE, band), texture=RIM_T, material=GLOW, alpha=1.0, tint=LIGHT, plane=1,
                      pulse=(WAVE_MS, wave_alpha(band)))
            verts, uvs, tris = mesh
            pts = np.array(verts)
            for k in (-1, 1):
                add(b, ([tuple(p + dorsal * 0.012 * k) for p in pts], uvs, tris), bone)

        # Flight feathers, each a hair over the one inside it (no shimmer where they overlap).
        n = 0
        for s, length in TERTIALS:
            mesh = feather(SIDE, edge_point(s), flight_angle(s), length, FLIGHT_WIDTH, lift=0.004 * n, twist=6)
            add(flight, mesh, joint_of(s))
            rimmed(mesh, s, joint_of(s))
            n += 1
        for k in range(SECONDARIES):
            s = 1.0 + (k + 0.3) / SECONDARIES
            length = SECONDARY_LENGTH[0] + (SECONDARY_LENGTH[1] - SECONDARY_LENGTH[0]) * k / (SECONDARIES - 1)
            length *= 1 + rng.uniform(-0.03, 0.03)
            mesh = feather(SIDE, edge_point(s), flight_angle(s), length, FLIGHT_WIDTH, lift=0.004 * n, twist=8)
            add(flight, mesh, joint_of(s))
            rimmed(mesh, s, joint_of(s))
            flight_tips.append((SIDE, mesh[0][-1]))
            n += 1
        for i, length in enumerate(PRIMARIES):
            s = 2.0 + i / (len(PRIMARIES) - 1)
            width = FLIGHT_WIDTH * (1.0 - 0.22 * i / (len(PRIMARIES) - 1))
            mesh = feather(SIDE, edge_point(s), flight_angle(s), length, width, lift=0.004 * n, curl=0.09,
                           twist=14)
            add(flight, mesh, primaries[(SIDE, i)])
            rimmed(mesh, s, primaries[(SIDE, i)])
            flight_tips.append((SIDE, mesh[0][-1]))
            n += 1
        # Coverts, row over row, each feather a hair over its neighbour.
        for count, s0, s1, length, width, down, layer, style in COVERTS:
            target = covert if style == 'covert' else scale
            for k in range(count):
                s = s0 + (s1 - s0) * (k + 0.5) / count
                a = flight_angle(s) + rng.uniform(-3, 3)
                r = math.radians(a)
                base = edge_point(s) + np.array([math.cos(r), math.sin(r)]) * down
                grow = 1.15 if s > 2.0 and style == 'covert' else 1.0      # the primary coverts a little longer
                mesh = feather(SIDE, base, a, length * grow * rng.uniform(0.94, 1.06), width,
                               lift=0.03 + 0.026 * layer + 0.0015 * k, curl=0.03, twist=4, segments=3)
                add(target, mesh, joint_of(s))
        # Scapulars: long coverts over the shoulder, hiding the tertials' roots.
        for k in range(SCAPULARS):
            base = (0.02 + 0.06 * k, -0.02 - 0.05 * k)
            mesh = feather(SIDE, base, -100 + 4 * k, 0.62 - 0.03 * k, 0.19, lift=0.11 + 0.004 * k, twist=4,
                           segments=4)
            add(covert, mesh, joints[(SIDE, 0)])
        # The alula: three small gold feathers at the wrist, pointing out along the edge.
        for k in range(3):
            mesh = feather(SIDE, edge_point(1.95 + 0.04 * k), 38 - 9 * k, 0.40 - 0.06 * k, 0.11,
                           lift=0.16 + 0.004 * k, twist=6, segments=4)
            add(scale, mesh, joints[(SIDE, 2)])
        # The shoulder's glow, where the wing leaves the back.
        root = batch(('root',), texture=BLOOM_T, material=GLOW, alpha=0.55, tint=LIGHT, plane=1,
                     pulse=(WAVE_MS, breathe(0.55)))
        center = surface(SIDE, 0.08, 0.06) + dorsal * 0.14
        bu, bw, _ = basis(SIDE)
        add(root, (card(center, bu, bw, 0.30, 0.30), QUAD_UVS, QUAD_TRIS), joints[(SIDE, 0)])
        add(root, (card(center, (1, 0, 0), (0, 0, 1), 0.26, 0.26), QUAD_UVS, QUAD_TRIS), joints[(SIDE, 0)])

    # The sun behind the head: its soft glow, the engraved ring, two fans of rays (faint, wide).
    facing_a, facing_b = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    glow = batch(('sun',), texture=BLOOM_T, material=GLOW, alpha=0.35, tint=LIGHT, plane=1,
                 pulse=(5000, breathe(0.7)))
    add(glow, (card(np.array(HALO_CENTER) + (0.02, 0, 0), facing_a, facing_b, HALO_R * 1.25, HALO_R * 1.25),
               QUAD_UVS, QUAD_TRIS), 0)
    for n, (bone, size, alpha) in enumerate(zip(halo, (HALO_R, HALO_R * 2.3, HALO_R * 1.9), (1.0, 0.45, 0.36))):
        b = batch(('halo', n), texture=HALO_T if n == 0 else RAYS_T, material=GLOW, alpha=alpha, tint=LIGHT,
                  plane=1, pulse=None if n == 0 else (4200 + 1700 * n, breathe(0.55, n)))
        add(b, (card(np.array(HALO_CENTER) - (0.006 * n, 0, 0), facing_a, facing_b, size, size), QUAD_UVS,
                QUAD_TRIS), bone)

    # Sparks rising off the wings (three crossed cards each), each swarm on its bone.
    for (count, period, seed), bone in zip(SPARKS, sparks):
        r = np.random.default_rng(seed)
        b = batch(('spark', bone), texture=SPARK_T, material=GLOW, alpha=1.0, tint=LIGHT, plane=1,
                  pulse=(period, rise_alpha))
        for _ in range(count):
            side, tip = flight_tips[r.integers(len(flight_tips))]
            root = np.array(surface(side, 0.4, 0.4))
            p = root + (np.array(tip) - root) * r.uniform(0.2, 1.0) + r.uniform(-0.15, 0.15, 3)
            size = 0.06 * r.uniform(0.6, 1.5)
            for a_, b_ in (((0, 1, 0), (0, 0, 1)), ((1, 0, 0), (0, 0, 1)), ((1, 0, 0), (0, 1, 0))):
                add(b, (card(p, a_, b_, size, size), QUAD_UVS, QUAD_TRIS), bone)

    # Feathers of light spiralling down about the wearer (two crossed cards each, tilted every way).
    for (count, period, _, seed), bone in zip(FALLING, falling):
        r = np.random.default_rng(seed)
        b = batch(('fall', bone), texture=MOTE_T, material=GLOW, alpha=0.9, tint=LIGHT, plane=1,
                  pulse=(period, fall_alpha))
        for _ in range(count):
            a = r.uniform(0, 2 * math.pi)
            reach = r.uniform(0.7, 1.8)
            p = np.array([math.cos(a) * reach * 0.8 - 0.3, math.sin(a) * reach, r.uniform(0.2, 1.4)])
            along = _norm(r.normal(size=3) * (1, 1, 0.4) + (0, 0, 1.2))
            across = _norm(np.cross(along, r.normal(size=3)))
            other = _norm(np.cross(along, across))
            for side_vec in (across, other):
                add(b, (card(p, side_vec, along, 0.05, 0.15), QUAD_UVS, QUAD_TRIS), bone)

    solid = [k for k in order if batches[k]['material'] == SOLID]
    glow = [k for k in order if batches[k]['material'] == GLOW]
    return bones, [batches[k] for k in solid + glow]


# ---------------------------------------------------------------------------------------------------------------
# Posing (the client's bone math, for previews)

def _quat_matrix(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def pose(bones, ms):
    mats = []
    for bone in bones:
        local = np.eye(4)
        if bone['motion']:
            kind, period, f = bone['motion']
            t = (ms % period) / period
            m = np.eye(4)
            if kind == 'rot':
                axis, angle = f(t)
                m[:3, :3] = _quat_matrix(axis_angle(np.array(axis) / np.linalg.norm(axis), angle))
            else:
                m[:3, 3] = f(t)
            to, back = np.eye(4), np.eye(4)
            to[:3, 3] = bone['pivot']
            back[:3, 3] = [-c for c in bone['pivot']]
            local = to @ m @ back
        mats.append(local if bone['parent'] < 0 else mats[bone['parent']] @ local)
    return mats


# ---------------------------------------------------------------------------------------------------------------
# Textures

def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _rgba(rgb, alpha):
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 1) * 255, np.clip(alpha, 0, 1)[..., None] * 255])
                           .astype('uint8'))


def _gold(shine):
    """Polished gold: deep in the shadow, bright where it catches the light (shine 0 to 1)."""
    shine = np.clip(shine, 0, 1)[..., None]
    low = GOLD_DEEP + (GOLD - GOLD_DEEP) * np.clip(shine * 2, 0, 1)
    return low + (GOLD_BRIGHT - low) * np.clip(shine * 2 - 1, 0, 1)


def _vane(width, height, profile, lead, rng, splits=0):
    """A feather's shape: (u -1..1 across, v 0..1 along) grids, the inside (soft), the distance in from its edge
    (0 at the edge, 1 at the shaft) and the side (-1 leading, 1 trailing). profile(v) is the trailing vane's
    half-width; the leading vane is lead times it."""
    u = ((np.arange(width) + 0.5) / width * 2 - 1)[None, :]
    v = ((np.arange(height) + 0.5) / height)[:, None]
    shaft = -0.10 + 0.06 * v                    # the shaft a little toward the leading edge
    half = profile(v)
    side = np.where(u >= shaft, 1.0, -1.0)
    reach = np.where(side > 0, half, half * lead)
    off = np.abs(u - shaft)
    inside = np.clip((reach - off) * width * 0.5, 0, 1) * (v > 0.02) * (v < 0.995)
    depth = np.clip(1 - off / np.maximum(reach, 1e-3), 0, 1)
    for _ in range(splits):                     # gaps where the barbs part: thin wedges in from the edge
        sv, sd = rng.uniform(0.25, 0.85), rng.choice((-1.0, 1.0))
        along = v - sv - off * 0.55             # the barbs run out and toward the tip
        gap = (np.abs(along) < 0.004 + 0.012 * (1 - depth)) & (depth < rng.uniform(0.35, 0.7)) & (side == sd)
        inside = inside * ~gap
    return u, v, shaft, inside, depth, side, off


def flight_texture(seed=1):
    """An ivory flight feather: fine barbs, a gold shaft, a thin gold rim, its tip dipped in gold, shaded darker at
    the quill (under the coverts)."""
    rng = np.random.default_rng(seed)
    w_, h_ = 128, 512

    def profile(v):
        rise = np.sin(np.pi / 2 * np.clip((v - 0.02) / 0.40, 0, 1)) ** 0.7
        tip = np.sqrt(np.clip(1 - ((v - 0.72) / 0.28) ** 2, 0, 1)) * (v > 0.72) + (v <= 0.72)
        return 0.86 * rise * tip
    u, v, shaft, inside, depth, side, off = _vane(w_, h_, profile, 0.55, rng, splits=5)
    barbs = 0.5 + 0.5 * np.sin(2 * np.pi * (v * 120 - off * 38))
    shade = 0.55 + 0.45 * _smooth(v, 0.0, 0.42)                          # the quill end in the coverts' shadow
    shade = shade * (0.90 + 0.10 * depth) * (0.93 + 0.07 * barbs)
    sheen = np.exp(-((v - 0.55 - (u * 0.25)) / 0.18) ** 2) * 0.08          # a soft highlight across the vane
    rgb = IVORY * shade[..., None] + sheen[..., None]
    rim = np.clip(1 - depth / 0.16, 0, 1) * _smooth(v, 0.15, 0.35)
    tip = _smooth(v, 0.84, 0.97)
    gold_amount = np.clip(np.maximum(rim, tip * (0.55 + 0.45 * (1 - depth))), 0, 1)[..., None]
    rgb = rgb * (1 - gold_amount) + _gold(0.35 + 0.65 * depth * (0.6 + 0.4 * barbs)) * gold_amount
    stem = (np.exp(-(off / 0.035) ** 2) * (v > 0.03))[..., None]
    rgb = rgb * (1 - stem) + _gold(0.55 + 0.45 * np.exp(-(off / 0.012) ** 2)) * stem
    return _rgba(rgb, inside)


def covert_texture(seed=2):
    """A covert: rounder, white at the heart, a broad gold border with a fine line inset in it."""
    rng = np.random.default_rng(seed)
    w_, h_ = 128, 256

    def profile(v):
        rise = np.sin(np.pi / 2 * np.clip((v - 0.02) / 0.35, 0, 1)) ** 0.6
        tip = np.sqrt(np.clip(1 - ((v - 0.55) / 0.45) ** 2, 0, 1)) * (v > 0.55) + (v <= 0.55)
        return 0.90 * rise * tip
    u, v, shaft, inside, depth, side, off = _vane(w_, h_, profile, 0.75, rng, splits=2)
    barbs = 0.5 + 0.5 * np.sin(2 * np.pi * (v * 70 - off * 26))
    shade = (0.72 + 0.28 * _smooth(v, 0.0, 0.5)) * (0.92 + 0.08 * barbs)
    rgb = IVORY * shade[..., None]
    border = np.clip(1 - depth / 0.34, 0, 1) ** 0.7
    line = np.exp(-((depth - 0.42) / 0.025) ** 2) * _smooth(v, 0.2, 0.4)
    amount = np.clip(border + line, 0, 1)[..., None]
    rgb = rgb * (1 - amount) + _gold(0.3 + 0.7 * (1 - border) + 0.25 * barbs) * amount
    stem = (np.exp(-(off / 0.03) ** 2) * (v < 0.8))[..., None]
    rgb = rgb * (1 - stem) + _gold(0.8) * stem
    return _rgba(rgb, inside)


def scale_texture(seed=3):
    """A plate of engraved gold (the lesser and marginal coverts, the alula): a rounded scale, a raised rim, a
    filigree line inset following it, a center rib, burnished bright in the middle."""
    rng = np.random.default_rng(seed)
    w_, h_ = 128, 256

    def profile(v):
        rise = np.sin(np.pi / 2 * np.clip((v - 0.02) / 0.30, 0, 1)) ** 0.5
        tip = np.sqrt(np.clip(1 - ((v - 0.50) / 0.50) ** 2, 0, 1)) * (v > 0.50) + (v <= 0.50)
        return 0.92 * rise * tip
    u, v, shaft, inside, depth, side, off = _vane(w_, h_, profile, 0.9, rng)
    dome = np.sin(np.pi / 2 * depth) * _smooth(v, 0.0, 0.5)
    shine = 0.25 + 0.6 * dome + 0.15 * np.sin(2 * np.pi * (v * 3 + u * 0.8))
    groove = (np.exp(-((depth - 0.30) / 0.022) ** 2) + np.exp(-((depth - 0.62) / 0.018) ** 2) * 0.7)
    rim = np.exp(-((depth - 0.05) / 0.05) ** 2)
    shine = shine - groove * 0.55 + rim * 0.35
    rgb = _gold(shine)
    white = np.exp(-(off / 0.05) ** 2) * _smooth(v, 0.1, 0.3) * 0.6 + np.clip(dome - 0.85, 0, 1) * 2
    rgb = rgb + (1 - rgb) * np.clip(white, 0, 1)[..., None]
    return _rgba(rgb, inside)


def rim_texture():
    """A flight feather's light (additive, on a card 1.0x the feather's): its outline glowing, out past the edge
    and in a little, its shaft lit, brightest toward the tip."""
    shape = flight_texture()
    a = np.asarray(shape.getchannel('A')).astype(float) / 255
    img = Image.fromarray((a * 255).astype('uint8'))
    outer = np.asarray(img.filter(ImageFilter.GaussianBlur(5))).astype(float) / 255
    inner = np.asarray(img.filter(ImageFilter.MinFilter(9))).astype(float) / 255
    glow_ring = np.clip(outer * 1.6 - inner * 1.2, 0, 1)
    v = ((np.arange(a.shape[0]) + 0.5) / a.shape[0])[:, None]
    u = ((np.arange(a.shape[1]) + 0.5) / a.shape[1] * 2 - 1)[None, :]
    shaft = -0.10 + 0.06 * v
    stem = np.exp(-((u - shaft) / 0.03) ** 2) * a * 0.8
    light = np.clip(glow_ring + stem, 0, 1) * (0.35 + 0.65 * _smooth(v, 0.1, 0.8))
    white = np.clip(stem + inner * glow_ring, 0, 1)
    rgb = np.ones(a.shape + (3,)) * (0.75 + 0.25 * white[..., None])
    return _rgba(rgb * light[..., None], light)


def halo_texture():
    """The sun's ring: two fine bright rings, a broad band between them engraved with ticks and diamonds, an inner
    ring of runic dashes, a soft fill fading in."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = (xx - n / 2 + 0.5) / (n / 2), (yy - n / 2 + 0.5) / (n / 2)
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)

    def ring(radius, width):
        return np.exp(-((r - radius) / width) ** 2)
    light = ring(0.95, 0.014) * 1.4 + ring(0.80, 0.012) * 1.2 + ring(0.66, 0.009) * 0.9
    band = (r > 0.80) & (r < 0.95)
    ticks = (np.abs(((a / (2 * np.pi) * 48) % 1.0) - 0.5) < 0.06) & band
    light += ticks * 0.8 * np.exp(-((r - 0.875) / 0.05) ** 2)
    for k in range(12):                         # diamonds about the band
        ang = 2 * np.pi * k / 12
        cx, cy = 0.875 * math.cos(ang), 0.875 * math.sin(ang)
        d = np.abs(dx - cx) * abs(math.cos(ang)) + np.abs(dy - cy) * abs(math.sin(ang))
        e = np.abs(-(dx - cx) * math.sin(ang) + (dy - cy) * math.cos(ang))
        light += np.clip(1 - (d / 0.06 + e / 0.03), 0, 1) * 1.6
    rng = np.random.default_rng(21)
    dashes = np.zeros_like(r)
    edges = np.cumsum(rng.uniform(0.04, 0.14, 80))
    edges = edges / edges[-1] * 2 * np.pi
    frac = (a + np.pi) % (2 * np.pi)
    which = np.searchsorted(edges, frac)
    dashes = (which % 2 == 0) * np.exp(-((r - 0.725) / 0.02) ** 2)
    light += dashes * 1.0
    light += np.exp(-((r - 0.0) / 0.6) ** 2) * 0.16 * (r < 0.8) + np.exp(-((r - 0.88) / 0.09) ** 2) * 0.25
    light = np.clip(light, 0, 1)
    white = np.clip(light - 0.5, 0, 1) * 1.6
    rgb = np.ones((n, n, 3)) * (0.7 + 0.3 * white[..., None])
    return _rgba(rgb * light[..., None], light * (r < 1.0))


def rays_texture(count=28, seed=5):
    """A fan of soft rays of uneven length and width, fading out from the center."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = (xx - n / 2 + 0.5) / (n / 2), (yy - n / 2 + 0.5) / (n / 2)
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    rng = np.random.default_rng(seed)
    light = np.zeros_like(r)
    for k in range(count):
        ang = 2 * np.pi * (k + rng.uniform(-0.3, 0.3)) / count
        d = np.abs((a - ang + np.pi) % (2 * np.pi) - np.pi)
        width = rng.uniform(0.015, 0.05)
        reach = rng.uniform(0.6, 1.0)
        light += np.exp(-(d / width) ** 2) * np.clip(1 - r / reach, 0, 1) ** 1.4 * _smooth(r, 0.15, 0.35)
    light = np.clip(light, 0, 1)
    rgb = np.ones((n, n, 3)) * (0.8 + 0.2 * light[..., None])
    return _rgba(rgb * light[..., None], light)


def spark_texture():
    yy, xx = np.mgrid[0:64, 0:64]
    dx, dy = (xx - 31.5) / 32, (yy - 31.5) / 32
    d = np.hypot(dx, dy)
    glint = (np.exp(-np.abs(dx) / 0.04) * np.exp(-np.abs(dy) / 0.6)
             + np.exp(-np.abs(dy) / 0.04) * np.exp(-np.abs(dx) / 0.6))
    light = np.clip(np.exp(-(d / 0.22) ** 2) + glint * 0.7, 0, 1) * (d < 1)
    rgb = np.ones((64, 64, 3)) * (0.8 + 0.2 * np.exp(-(d / 0.12) ** 2))[..., None]
    return _rgba(rgb * light[..., None], light)


def mote_texture():
    """A small feather of light (the falling ones): the flight feather's shape, softly lit, its shaft bright."""
    shape = flight_texture(seed=7).resize((64, 128), Image.LANCZOS)
    a = np.asarray(shape.getchannel('A')).astype(float) / 255
    soft = np.asarray(Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(2))) / 255
    u = ((np.arange(64) + 0.5) / 64 * 2 - 1)[None, :]
    stem = np.exp(-((u + 0.08) / 0.06) ** 2) * a
    light = np.clip(soft * 0.75 + stem * 0.6, 0, 1)
    rgb = np.ones(a.shape + (3,)) * (0.85 + 0.15 * stem[..., None])
    return _rgba(rgb * light[..., None], light)


def bloom_texture():
    yy, xx = np.mgrid[0:128, 0:128]
    d = np.hypot(xx - 63.5, yy - 63.5) / 64
    light = np.exp(-(d / 0.45) ** 2) * (d < 1)
    rgb = np.ones((128, 128, 3)) * (0.75 + 0.25 * np.exp(-(d / 0.2) ** 2))[..., None]
    return _rgba(rgb * light[..., None], light)


def textures():
    return [flight_texture(), covert_texture(), scale_texture(), rim_texture(), halo_texture(), rays_texture(),
            spark_texture(), mote_texture(), bloom_texture()]


# ---------------------------------------------------------------------------------------------------------------
# The M2: bones on global sequences; each batch its own skin section (its bones its palette), its material, its
# color (tint, opacity, pulse).

def _on_global(track_bytes, index):
    return track_bytes[:2] + struct.pack('<h', index) + track_bytes[4:]


def wings(out_dir, name=NAME, client_dir=CLIENT_DIR):
    """Writes <name>.m2, its skin and BLPs into out_dir (their textures named for client_dir); returns their names."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    images = textures()
    for number, image in enumerate(images):
        (out_dir / f'{name}_{number}.blp').write_bytes(blp.encode(image))
    bones, batches = geometry()

    blob = Blob(0x130)
    globals_ms = []

    def global_sequence(ms):
        if ms not in globals_ms:
            globals_ms.append(ms)
        return globals_ms.index(ms)

    bone_data = b''
    for bone in bones:
        translation, rotation = empty_track(), empty_track()
        if bone['motion']:
            kind, period, f = bone['motion']
            times = [round(period * i / SAMPLES) for i in range(SAMPLES + 1)]
            if kind == 'rot':
                quats = []
                for i in range(SAMPLES + 1):
                    axis, angle = f(i / SAMPLES)
                    norm = math.sqrt(sum(c * c for c in axis))
                    q = axis_angle(tuple(c / norm for c in axis), angle)
                    if quats and sum(a * b for a, b in zip(q, quats[-1])) < 0:
                        q = tuple(-c for c in q)
                    quats.append(q)
                rotation = _on_global(track(blob, 1, [(times, [tuple(comp_quat(c) for c in q) for q in quats])],
                                            '4h'), global_sequence(period))
            else:
                moves = [tuple(map(float, f(i / SAMPLES))) for i in range(SAMPLES + 1)]
                translation = _on_global(track(blob, 1, [(times, moves)], '3f'), global_sequence(period))
        bone_data += struct.pack('<iIhHHH', -1, BONE_TRANSFORMED, bone['parent'], 0, 0, 0)
        bone_data += translation + rotation + empty_track() + struct.pack('<3f', *map(float, bone['pivot']))
    bones_ref = blob.add(bone_data, len(bones))

    vertex_data, skin_props, tris_all, sections, combos, every = b'', [], [], [], [], []
    for b in batches:
        first, start = len(vertex_data) // 48, len(tris_all)
        palette = sorted({bone for skin in b['skin'] for bone, w in skin if w > 0})
        local = {bone: i for i, bone in enumerate(palette)}
        for p, uv, skin in zip(b['verts'], b['uvs'], b['skin']):
            vertex_data += struct.pack('<3f4B4B3f2f2f', *map(float, p), 255, 0, 0, 0, skin[0][0], 0, 0, 0,
                                       0.0, 0.0, 1.0, *uv, 0.0, 0.0)
            skin_props.append((local[skin[0][0]], 0, 0, 0))
            every.append(p)
        tris_all += [first + t for t in b['tris']]
        pts = np.array(b['verts'], float)
        center = pts.mean(axis=0)
        sections.append((first, len(b['verts']), start, len(b['tris']), len(palette), len(combos), 1,
                         palette[0], tuple(map(float, center)), float(np.linalg.norm(pts - center, axis=1).max())))
        combos += palette
    vertex_count = len(vertex_data) // 48
    if vertex_count > 0xFFFF or len(tris_all) > 0xFFFF:
        raise ValueError(f'{name}: {vertex_count} vertices, {len(tris_all)} indices: over 65535')
    every = np.array(every, float)
    lo = tuple(float(c) - 1.0 for c in every.min(axis=0))      # room for the beat and the drifting motes
    hi = tuple(float(c) + 1.0 for c in every.max(axis=0))
    radius = math.dist(lo, hi) / 2

    colors = b''
    for b in batches:
        colors += track(blob, 0, [([0], [tuple(map(float, b['tint']))])], '3f')
        full = b['alpha'] * 0x7FFF
        if b['pulse']:
            period, f = b['pulse']
            times = [round(period * i / SAMPLES) for i in range(SAMPLES + 1)]
            values = [round(full * f(i / SAMPLES)) for i in range(SAMPLES + 1)]
            colors += _on_global(track(blob, 1, [(times, values)], 'h'), global_sequence(period))
        else:
            colors += track(blob, 0, [([0], [round(full)])], 'h')

    name_ref = blob.add(name.encode() + b'\0', len(name) + 1)
    globals_ref = blob.array('I', globals_ms)
    sequences = blob.add(struct.pack('<HHIfIhHIII6ffhH', ANIM_STAND, 0, 4000, 0.0, SEQUENCE_IN_MODEL, 0x7FFF,
                                     0, 0, 0, 0, *lo, *hi, radius, -1, 0), 1)
    key_bones = blob.array('h', [-1])
    vertices_ref = blob.add(vertex_data, vertex_count)
    colors_ref = blob.add(colors, len(batches))
    textures_blob = b''
    for number in range(len(images)):
        texture_path = f'{client_dir}\\{name}_{number}.blp'
        ref = blob.add(texture_path.encode() + b'\0', len(texture_path) + 1)
        textures_blob += struct.pack('<II2I', 0, 0, *ref)
    textures_ref = blob.add(textures_blob, len(images))
    weights_ref = blob.add(track(blob, 0, [([0], [0x7FFF])], 'h'), 1)
    transforms_ref = blob.add(empty_track() * 3, 1)
    replaceable_lookup = blob.array('h', [-1])
    materials_ref = blob.array('HH', MATERIALS)
    bone_lookup = blob.array('H', combos)
    texture_lookup = blob.array('H', list(range(len(images))))
    texture_unit_lookup = blob.array('H', [0])
    transparency_lookup = blob.array('H', [0])
    transform_lookup = blob.array('H', [0])

    header = struct.pack('<4sI', b'MD20', 264)
    header += struct.pack('<2I', *name_ref) + struct.pack('<I', 0)
    header += struct.pack('<2I', *globals_ref)
    header += struct.pack('<2I', *sequences) + struct.pack('<2I', 0, 0)
    header += struct.pack('<2I', *bones_ref) + struct.pack('<2I', *key_bones)
    header += struct.pack('<2I', *vertices_ref) + struct.pack('<I', 1)
    header += struct.pack('<2I', *colors_ref) + struct.pack('<2I', *textures_ref)
    header += struct.pack('<2I', *weights_ref) + struct.pack('<2I', *transforms_ref)
    header += struct.pack('<2I', *replaceable_lookup) + struct.pack('<2I', *materials_ref)
    header += struct.pack('<2I', *bone_lookup) + struct.pack('<2I', *texture_lookup)
    header += struct.pack('<2I', *texture_unit_lookup) + struct.pack('<2I', *transparency_lookup)
    header += struct.pack('<2I', *transform_lookup)
    header += struct.pack('<7f', *lo, *hi, radius) + struct.pack('<7f', *[0.0] * 7)
    header += struct.pack('<2I', 0, 0) * 3                                          # collision
    header += struct.pack('<2I', 0, 0) * 2                                          # attachments
    header += struct.pack('<2I', 0, 0) * 2                                          # events, lights
    header += struct.pack('<2I', 0, 0) * 2                                          # cameras
    header += struct.pack('<2I', 0, 0) * 2                                          # ribbons, particles
    assert len(header) == 0x130
    blob.data[:0x130] = header
    (out_dir / f'{name}.m2').write_bytes(bytes(blob.data))

    skin = Blob(48)
    lookup = skin.array('H', list(range(vertex_count)))
    tris_ref = skin.array('H', tris_all)
    props = skin.array('4B', skin_props)
    section_data, batch_data = b'', b''
    for number, (first, count, start, index_count, bone_count, combo, influence, center_bone, center,
                 sort_radius) in enumerate(sections):
        section_data += struct.pack('<10H3f3ff', 0, 0, first, count, start, index_count, bone_count, combo,
                                    influence, center_bone, *center, *center, sort_radius)
        b = batches[number]
        color = 0xFFFF if b['material'] == SOLID else number         # the feathers as they are: no color track
        batch_data += struct.pack('<Bb11H', 16, b['plane'], 0, number, number, color, b['material'], 0, 1,
                                  b['texture'], 0, 0, 0)
    sections_ref = skin.add(section_data, len(sections))
    batches_ref = skin.add(batch_data, len(sections))
    most_bones = max(section[4] for section in sections)
    skin.data[:48] = struct.pack('<4s2I2I2I2I2II', b'SKIN', *lookup, *tris_ref, *props, *sections_ref,
                                 *batches_ref, max(21, most_bones))
    (out_dir / f'{name}00.skin').write_bytes(bytes(skin.data))
    return [f'{name}.m2', f'{name}00.skin'] + [f'{name}_{number}.blp' for number in range(len(images))]


if __name__ == '__main__':
    print('\n'.join(wings(sys.argv[1])))
