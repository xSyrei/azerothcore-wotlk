#!/usr/bin/env python3
"""Seraph Wings: wings of flowing light on the back (an original design: fans of glowing tendrils, white at the core,
sky blue at the edge), as an animated 3.3.5a model (M2 264) for a spell visual kit's chest slot, shown for as long as
the wearer's aura lasts (patch_spells.py: the Seraph Wings cloak's).

Each wing is a stack of broad, soft ribbons of light, one above another up the back, all sweeping the same way:
up off the back, then a long run out to the side, their tips easing level (the look of a feathered wing drawn in
light). Every ribbon is a soft band in the wing's plane (seen from behind and the front) with a fainter glow along
it, in the plane and across it (seen from the side). It all moves:

- the wings breathe: each wing slowly lifts and settles on its root bone;
- the ribbons ripple: each rides a chain of JOINTS bones that sway in a wave running out from the back, every
  ribbon on its own beat, the vertices weighted between neighbouring joints so they bend smoothly;
- the light flows: the core and glow textures scroll outward, the glow breathes brighter and dimmer.

(Comet pulses, light rays and sparks are built when PULSES, RAYS and SPARK_GROUPS ask for them; off for now.)

Each tendril fades in from the back and out toward its tip: its length cut into pieces, each piece drawn in the
batch of its strength (a batch has one opacity). Everything moves on global sequences (the model's one Stand loops
underneath), so the state kit can play it as long as it likes.

Model space (the chest attachment's): X forward, Y left, Z up. Usage: python3 angel_wings.py <out dir>
"""

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blp                                                               # noqa: E402
from spell_effects import (ANIM_STAND, BLEND_ADD, BONE_TRANSFORMED, NO_DEPTH_WRITE, TWO_SIDED, UNLIT,  # noqa: E402
                           WRAP_U, comp_quat, spun_model)
from wowexport_to_m2 import SEQUENCE_IN_MODEL, Blob, empty_track, track     # noqa: E402

NAME = 'Seraph_Wings'
CLIENT_DIR = 'Spells\\Emberforge'
CORE = (1.0, 1.0, 1.0)              # the tendrils' heart
EDGE = (0.42, 0.80, 1.0)            # their glow
LEVELS = 6                          # opacity steps along a tendril
ROOT = (-0.30, 0.06, -0.22)         # where a wing leaves the back (the left one; the right mirrors it): mid-back
# Each tendril: angle up from straight out (degrees), length (yards), how far it bends down by its tip (degrees;
# negative: it curves up), its width at its start (yards), its wave's phase, and where on the back it starts (yards up
# from ROOT). Streamers of light, bunched on the lower back, trailing out side by side and gently up.
TENDRILS = [
    (60, 2.45, 68, 0.44, 0.0, 0.24),        # stacked up the back, all sweeping the same way: up, then a long run out
    (54, 2.30, 64, 0.44, 1.9, 0.08),        # (the top tips end about a third of a yard above the head)
    (48, 2.10, 60, 0.42, 3.4, -0.08),
    (42, 1.90, 56, 0.38, 0.9, -0.24),
]
# Each tendril's wisp: a thinner, fainter strand beside it (its angle, bend and length shifted, its wave its own).
WISP = {'angle': -6, 'bend': 8, 'length': 0.88, 'width': 0.55, 'phase': 2.4}
CURL = 0                            # degrees a tendril's tip flicks back up
BEND_LATE = 0.65                     # how late along a tendril its bend comes (1: evenly)
WAVE = 0.10                         # radians a tendril snakes (growing toward its tip)
STEPS = 28                          # pieces along a tendril
SWEEP_BACK = 0.22                   # yards a tendril leans back per yard along it

# Motion
JOINTS = 6                          # bones along a tendril
FLUTTER = 0.8                       # the backward swing, times RIPPLE
TRAIL = 2.5                         # degrees each joint leans back (they add up toward the tip)
RIPPLE_MS = 3600                    # one sway of the tendrils
RIPPLE = (2.5, 3.5, 4.5, 5.5, 6.5, 7.5)       # degrees each joint sways (they add up toward the tip)
RIPPLE_LAG = 0.8                    # radians the wave runs behind, joint to joint
BREATH_MS = 4800                    # a wing lifting and settling
BREATH = 5.0                        # degrees it lifts
GLOW_MS = 2400                      # the glow's brightening and dimming
GLOW_LOW = 0.7                      # its dimmest (times its opacity)
CORE_FLOW = -0.9                    # texture repeats a second (one a yard): outward
GLOW_FLOW = -0.55
PULSE_SPACING = 2.4                 # yards between pulses on a tendril
PULSES = False                      # comets racing out along the main tendrils
PULSE_FLOW = -0.75                  # pulses a second passing a point (about 1.8 yards a second)
RAYS = ()   # count, ms per turn (negative: the other way), alpha, seed
RAY_FLICKER_MS = 2600
SPARK_GROUPS = ()   # motes, ms per drift, seed
SPARK_FALL = 0.9                    # yards a mote drifts down
SPARK_SIZE = 0.07
BLOOM = 0.16                        # half-size of the bloom on each shoulder blade
FADE_IN, FADE_OUT = 0.35, 0.40      # a tendril's opacity: in over its first share, out over its last
BONE = False                        # the core a chain of vertebrae (bone_strip), not flowing light
STYLE = 'strands'                   # the light's look: 'strands' (flowing light) or 'radiant' (blades of light)
HALOS = ()                          # (radius, ms per turn (negative: the other way), alpha, center): runic rings
VANE = 'leaf'                       # a tendril's outline: 'leaf' (widest a third out) or 'blade' (to a point)
TIP_STARS = None                    # (size, (ms, ms), alpha): a twinkling star near each main tendril's tip
RAY_CENTER = None                   # where the rays fan from (None: the middle of the back)
SAMPLES = 16                        # keys per loop of a motion

CORE_T, GLOW_T, ROOT_T, PULSE_T, RAY_T, SPARK_T, HALO_T, STAR_T = range(8)

# The Blazing Champion's Wings (the Firepit's wave 105): the same wings ablaze. Five longer, broader tongues of
# flame a side, licking fast and restless (a quick ripple, a deeper wave), their fire racing out along them and
# flickering bright and dim, the wings beating harder; embers rise off them in three swarms. Its colors are its
# visual's (patch_spells.py): a white-gold heart, an orange-red glow.
BLAZE = {
    'TENDRILS': [
        (66, 2.70, 70, 0.50, 0.0, 0.30),
        (58, 2.55, 66, 0.50, 1.9, 0.13),
        (50, 2.35, 62, 0.48, 3.4, -0.03),
        (43, 2.10, 58, 0.44, 0.9, -0.19),
        (36, 1.80, 52, 0.38, 2.6, -0.33),
    ],
    'WAVE': 0.17, 'RIPPLE_MS': 1500, 'RIPPLE': (3.5, 4.5, 5.5, 6.5, 7.5, 8.5), 'RIPPLE_LAG': 1.1,
    'BREATH_MS': 2600, 'BREATH': 6.5, 'GLOW_MS': 700, 'GLOW_LOW': 0.55, 'CORE_FLOW': -2.4, 'GLOW_FLOW': -1.7,
    'SPARK_GROUPS': ((16, 1500, 7), (16, 1900, 11), (14, 2400, 3)), 'SPARK_FALL': -1.6, 'SPARK_SIZE': 0.06,
    'BLOOM': 0.22,
}


def strength(t):
    """A tendril's opacity a share t of the way out: in softly over the first FADE_IN, out over the last FADE_OUT."""
    return min(1.0, t / FADE_IN) ** 1.5 * min(1.0, (1.0 - t) / FADE_OUT)


def start_of(side, rise):
    """Where a tendril starts: rise yards up the back from ROOT."""
    return ROOT[0], ROOT[1] * side, ROOT[2] + rise


def path(side, angle, length, bend, phase, rise):
    """Points (M2 axes) along a tendril and the in-plane sideways direction at each: side 1 left, -1 right."""
    points, sideways = [], []
    x, y, z = start_of(side, rise)
    step = length / STEPS
    for i in range(STEPS + 1):
        t = i / STEPS
        a = (math.radians(angle - bend * t ** BEND_LATE + CURL * t ** 6)
             + WAVE * math.sin(2 * math.pi * 1.7 * t + phase) * t ** 0.7)
        out, up = math.cos(a), math.sin(a)
        points.append((x, y, z))
        sideways.append((0.0, -up * side, out))         # in the wing's plane, square to the tendril
        x -= SWEEP_BACK * step
        y += out * side * step
        z += up * step
    return points, sideways


# ---------------------------------------------------------------------------------------------------------------
# Bones: parent, pivot and motion: ('rot', ms per loop, f(t in 0..1) -> (axis, radians)), ('move', ms per loop,
# f(t) -> (x, y, z)) or None (still).

def axis_angle(axis, angle):
    s = math.sin(angle / 2)
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(angle / 2))


def rig():
    """The bones; per side and main tendril, its joints' bone numbers; the rays' and sparks' bones. Bone 0 is the
    still root."""
    bones = [{'parent': -1, 'pivot': (0.0, 0.0, 0.0), 'motion': None}]
    chains = {}
    for side in (1, -1):
        wing = len(bones)
        # Lifting about X: the left wing's tips up for a positive turn, the right's for a negative one.
        bones.append({'parent': 0, 'pivot': (ROOT[0], ROOT[1] * side, ROOT[2]),
                      'motion': ('rot', BREATH_MS,
                                 lambda t, s=side: ((1.0, 0.0, 0.0),
                                                    s * math.radians(BREATH) * math.sin(2 * math.pi * t)))})
        for k, (angle, length, bend, width, phase, rise) in enumerate(TENDRILS):
            points, _ = path(side, angle, length, bend, phase, rise)
            parent, chain = wing, []
            for j in range(JOINTS):
                amp = math.radians(RIPPLE[j])

                def sway(t, s=side, a=amp, j=j, ph=phase):
                    # Up and down in the wing's plane (with a faster second wave on it), and back and forth away
                    # from the back around a lean back: a wave running out along the streamer.
                    w = 2 * math.pi * t + ph - j * RIPPLE_LAG
                    lift = s * a * (math.sin(w) + 0.35 * math.sin(2 * w + 1.1))
                    back = s * (math.radians(TRAIL) + FLUTTER * a * math.sin(w + 1.4))
                    size = math.hypot(lift, back)
                    return (lift / size, 0.0, back / size), size
                bones.append({'parent': parent, 'pivot': points[round(j * STEPS / JOINTS)],
                              'motion': ('rot', RIPPLE_MS, sway)})
                parent = len(bones) - 1
                chain.append(parent)
            chains[(side, k)] = chain
    rays = []
    ray_center = RAY_CENTER or (ROOT[0] - 0.1, 0.0, ROOT[2] + 0.05)
    for _, period, _, _ in RAYS:
        rays.append(len(bones))
        way = 1 if period > 0 else -1
        bones.append({'parent': 0, 'pivot': ray_center,
                      'motion': ('rot', abs(period), lambda t, w=way: ((1.0, 0.0, 0.0), w * 2 * math.pi * t))})
    sparks = []
    for _, period, _ in SPARK_GROUPS:
        sparks.append(len(bones))
        bones.append({'parent': 0, 'pivot': (0.0, 0.0, 0.0),
                      'motion': ('move', period, lambda t: (-0.12 * t, 0.0, -SPARK_FALL * t))})
    for n, (_, period, _, center) in enumerate(HALOS):
        way = 1 if period > 0 else -1
        bones.append({'parent': 0, 'pivot': center, 'halo': n,
                      'motion': ('rot', abs(period), lambda t, w=way: ((1.0, 0.0, 0.0), w * 2 * math.pi * t))})
    return bones, chains, rays, sparks


def spark_alpha(t):
    """A mote's opacity a share t through its drift: in quickly, out slowly."""
    return min(1.0, t / 0.12) * min(1.0, (1.0 - t) / 0.55)


def glow_alpha(t):
    return GLOW_LOW + (1 - GLOW_LOW) * (0.5 + 0.5 * math.sin(2 * math.pi * t))


def star_alpha(t):
    """A tip star's twinkle: a quick flare, then a long low shimmer."""
    return 0.35 + 0.65 * math.exp(-((t - 0.25) / 0.09) ** 2) + 0.1 * math.sin(6 * math.pi * t)


def ray_alpha(t):
    return 0.6 + 0.4 * (0.5 + 0.5 * math.sin(2 * math.pi * t)) * (0.85 + 0.15 * math.sin(6 * math.pi * t))


# ---------------------------------------------------------------------------------------------------------------
# Geometry: batches, each {texture, alpha, pulse: (ms, f(t) -> opacity factor) or None, scroll: V repeats a second
# or None, verts, uvs, tris, skin: per vertex [(bone, weight), ...]}, in drawing order.

def ribbon(points, across, widths, v_of):
    """A strip along points, widths[i] wide along across[i]: per piece (vertices, uvs, triangles, the share of the
    way along at each vertex); u across, v = v_of(share)."""
    pieces = []
    n = len(points) - 1
    for i in range(n):
        verts, uvs, shares = [], [], []
        for j in (i, i + 1):
            p, d, w = points[j], across[j], widths[j] / 2
            share = j / n
            verts += [tuple(p[k] - d[k] * w for k in range(3)), tuple(p[k] + d[k] * w for k in range(3))]
            uvs += [(0.0, v_of(share)), (1.0, v_of(share))]
            shares += [share, share]
        pieces.append((verts, uvs, [0, 1, 2, 2, 1, 3], shares))
    return pieces


def chain_skin(chain, share):
    """A tendril vertex a share of the way out, weighted between the joints either side of it."""
    position = share * JOINTS
    j = min(JOINTS - 1, int(position))
    frac = position - j
    if j + 1 < JOINTS:
        return [(chain[j], 1.0 - frac), (chain[j + 1], frac)]
    return [(chain[j], 1.0)]


QUAD_UVS = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
QUAD_TRIS = [0, 1, 2, 2, 1, 3]


def geometry():
    """The bones and the batches."""
    batches = {}

    def batch(key, **spec):
        if key not in batches:
            batches[key] = {'verts': [], 'uvs': [], 'tris': [], 'skin': [], **spec}
        return batches[key]

    def add(b, verts, uvs, tris, skins):
        base = len(b['verts'])
        b['verts'] += verts
        b['uvs'] += uvs
        b['tris'] += [base + t for t in tris]
        b['skin'] += skins

    bones, chains, rays, sparks = rig()
    kinds = {'core': dict(texture=CORE_T, alpha=1.0, scroll=CORE_FLOW, pulse=None),
             'glow': dict(texture=GLOW_T, alpha=0.32, scroll=GLOW_FLOW, pulse=(GLOW_MS, glow_alpha)),
             'pulse': dict(texture=PULSE_T, alpha=0.95, scroll=PULSE_FLOW, pulse=None)}
    rng = np.random.default_rng(5)
    order = []
    for side in (1, -1):
        order += [(kind, side, level) for kind in ('glow', 'pulse', 'core') for level in range(1, LEVELS + 1)]
        for k, tendril in enumerate(TENDRILS):
            angle, length, bend, width, phase, rise = tendril
            chain = chains[(side, k)]
            offset = rng.uniform(0, 1)                      # this tendril's pulses, out of step with the others
            strands = [(tendril, True),
                       ((angle + WISP['angle'], length * WISP['length'], bend + WISP['bend'],
                         width * WISP['width'], phase + WISP['phase'], rise), False)]
            for (angle, length, bend, width, phase, rise), main in strands:
                points, sideways = path(side, angle, length, bend, phase, rise)
                ts = [i / STEPS for i in range(STEPS + 1)]
                # A feather's vane: narrow at the quill, widest a third of the way out, to a point at the tip.
                if VANE == 'blade':                             # a sword's: swelling to a third out, then to a point
                    core_w = [width * (0.30 + 0.70 * min(1.0, t / 0.3) ** 0.7) * (1.0 - t) ** 0.75 for t in ts]
                else:                                           # thick, thinning as it trails out
                    core_w = [width * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.25 + t))) * (1.0 - 0.6 * t ** 2)
                              for t in ts]
                glow_w = [w * 2.6 + 0.06 for w in core_w]
                backward = [(1.0, 0.0, 0.0)] * len(points)       # across the wing's plane (seen from the side)

                def along(s, n=length):                         # one repeat a yard
                    return s * n
                strips = [('core', ribbon(points, sideways, core_w, along)),
                          ('glow', ribbon(points, sideways, glow_w, along)),
                          ('glow', ribbon(points, backward, [w * 0.6 for w in glow_w], along))]
                if main and PULSES:
                    def spaced(s, n=length, o=offset):          # one pulse every PULSE_SPACING yards
                        return s * n / PULSE_SPACING + o
                    strips += [('pulse', ribbon(points, sideways, [w * 2.2 + 0.04 for w in core_w], spaced)),
                               ('pulse', ribbon(points, backward, [w * 1.4 + 0.03 for w in core_w], spaced))]
                for kind, strip in strips:
                    for i, (verts, uvs, tris, shares) in enumerate(strip):
                        level = round(strength((i + 0.5) / STEPS) * LEVELS)
                        if level:
                            spec = kinds[kind]
                            b = batch((kind, side, level), **{**spec, 'alpha': spec['alpha'] * level / LEVELS})
                            add(b, verts, uvs, tris, [chain_skin(chain, s) for s in shares])

    # Light rays: thin beams fanning out behind the back in its plane, each fan on its turning bone.
    cx, _, cz = RAY_CENTER or (ROOT[0] - 0.1, 0.0, ROOT[2] + 0.05)
    for (count, _, alpha, seed), bone in zip(RAYS, rays):
        r = np.random.default_rng(seed)
        b = batch(('ray', bone), texture=RAY_T, alpha=alpha, scroll=None, pulse=(RAY_FLICKER_MS, ray_alpha))
        for i in range(count):
            a = 2 * math.pi * (i + r.uniform(-0.3, 0.3)) / count
            reach, half = r.uniform(0.6, 1.25), r.uniform(0.04, 0.08)
            dy, dz = math.cos(a), math.sin(a)                   # in the Y-Z plane
            ny, nz = -dz, dy
            x = cx - 0.004 * i                                  # a hair apart: no shimmer where they cross
            verts = [(x, ny * 0.015, cz + nz * 0.015), (x, -ny * 0.015, cz - nz * 0.015),
                     (x, dy * reach + ny * half, cz + dz * reach + nz * half),
                     (x, dy * reach - ny * half, cz + dz * reach - nz * half)]
            add(b, verts, QUAD_UVS, QUAD_TRIS, [[(bone, 1.0)]] * 4)

    # The glow where the wings leave the back: a card facing back over both roots, breathing with the glow.
    # Then a hot bloom on each shoulder blade, where the ribbons pour out of it.
    r_ = 0.30
    gx, gz = ROOT[0] - 0.02, ROOT[2] + 0.05
    b = batch(('root',), texture=ROOT_T, alpha=0.35, scroll=None, pulse=(GLOW_MS, glow_alpha))
    add(b, [(gx, r_, gz - r_), (gx, -r_, gz - r_), (gx, r_, gz + r_), (gx, -r_, gz + r_)], QUAD_UVS, QUAD_TRIS,
        [[(0, 1.0)]] * 4)
    for side in (1, -1):
        cy, cz, h = (ROOT[1] + 0.08) * side, ROOT[2] - 0.28, BLOOM     # mid-back, among the streamers' roots
        for a_ in ((0, 1, 0), (1, 0, 0)):                # facing back, and facing the side
            verts = [(gx - 0.03 + (sa * a_[0]) * h, cy + sa * a_[1] * h, cz + sb * h)
                     for sa, sb in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
            add(b, verts, QUAD_UVS, QUAD_TRIS, [[(0, 1.0)]] * 4)

    # Sparks: motes scattered along the tendrils (three crossed cards each: they read from any side), each swarm
    # drifting down and fading on its bone.
    for (motes, period, seed), bone in zip(SPARK_GROUPS, sparks):
        r = np.random.default_rng(seed)
        b = batch(('spark', bone), texture=SPARK_T, alpha=1.0, scroll=None, pulse=(period, spark_alpha))
        for _ in range(motes):
            side = 1 if r.uniform() < 0.5 else -1
            angle, length, bend, width, phase, rise = TENDRILS[r.integers(len(TENDRILS))]
            points, _ = path(side, angle, length, bend, phase, rise)
            p = points[int(r.uniform(0.25, 0.95) * STEPS)]
            p = (p[0] + r.uniform(-0.1, 0.1), p[1] + r.uniform(-0.15, 0.15), p[2] + r.uniform(-0.15, 0.15))
            size = SPARK_SIZE * r.uniform(0.6, 1.4)
            for a_, b_ in (((0, 1, 0), (0, 0, 1)), ((1, 0, 0), (0, 0, 1)), ((1, 0, 0), (0, 1, 0))):
                verts = [tuple(p[k] + (sa * a_[k] + sb * b_[k]) * size for k in range(3))
                         for sa, sb in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
                add(b, verts, QUAD_UVS, QUAD_TRIS, [[(bone, 1.0)]] * 4)

    # The halos: ring cards facing back behind the head, each turning on its bone, a hair apart.
    halo_bones = {bone['halo']: n for n, bone in enumerate(bones) if 'halo' in bone}
    for n, (radius, _, alpha, (hx, hy, hz)) in enumerate(HALOS):
        b = batch(('halo', n), texture=HALO_T, alpha=alpha, scroll=None, pulse=(GLOW_MS, glow_alpha))
        hx -= 0.01 * n
        add(b, [(hx, hy + radius, hz - radius), (hx, hy - radius, hz - radius), (hx, hy + radius, hz + radius),
                (hx, hy - radius, hz + radius)], QUAD_UVS, QUAD_TRIS, [[(halo_bones[n], 1.0)]] * 4)

    # Stars: a glint near each main tendril's tip (crossed cards, facing back and the side), riding its last joints,
    # every other tendril's on the other beat.
    if TIP_STARS:
        size, beats, alpha = TIP_STARS
        for side in (1, -1):
            for k, tendril in enumerate(TENDRILS):
                angle, length, bend, _, phase, rise = tendril
                points, _ = path(side, angle, length, bend, phase, rise)
                share = 0.86
                p = points[round(share * STEPS)]
                ms = beats[k % 2]
                b = batch(('star', ms), texture=STAR_T, alpha=alpha, scroll=None,
                          pulse=(ms, lambda t, k=k: star_alpha(t)))
                h = size * (1.15 - 0.08 * k)
                skin = chain_skin(chains[(side, k)], share)
                for a_ in ((0, 1, 0), (1, 0, 0)):
                    verts = [(p[0] + sa * a_[0] * h, p[1] + sa * a_[1] * h, p[2] + sb * h)
                             for sa, sb in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
                    add(b, verts, QUAD_UVS, QUAD_TRIS, [skin] * 4)

    order = ([('ray', r) for r in rays] + [('halo', n) for n in range(len(HALOS))] + [('root',)] + order
             + [('spark', s) for s in sparks] + sorted(key for key in batches if key[0] == 'star'))
    return bones, [batches[key] for key in order if key in batches]


# ---------------------------------------------------------------------------------------------------------------
# Posing (the client's bone math, for previews): each bone's model-space matrix at a time in ms.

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
# Textures (RGB already lit: drawn additive), in the order of CORE_T...SPARK_T

def _colored(alpha, white, colors):
    core, edge = colors
    rgb = np.array(edge)[None, None, :] * (1 - white) + np.array(core)[None, None, :] * white
    return Image.fromarray(np.dstack([rgb * 255, alpha[..., None] * 255]).astype('uint8'))


SOURCES = Path(__file__).resolve().parent / 'seraph_textures'      # the hand-made greyscale sources


def _source(name, size_u, size_v, repeat_v=1):
    """A source image's light (white over black: its grey times its alpha), 0 to 1, resized to size_u x size_v with
    repeat_v whole copies along v (the sources tile, so the result does too)."""
    image = Image.open(SOURCES / name).convert('RGBA')
    image = image.resize((size_u, size_v // repeat_v), Image.LANCZOS)
    a = np.asarray(image).astype(float) / 255
    light = a[..., :3].mean(axis=2) * a[..., 3]
    light = np.tile(light, (repeat_v, 1))
    return light / max(light.max(), 1e-6)


def _strip(sigma, line, source, repeat_v, base, gain, colors):
    """A tendril's texture: a soft band across (u) filled with a source's flowing light along (v), tiling along v."""
    size_u, size_v = 64, 256
    u = (np.arange(size_u) + 0.5) / size_u * 2 - 1
    light = _source(source, size_u, size_v, repeat_v)
    across = np.exp(-(u / sigma) ** 2)
    heart = np.exp(-(u / line) ** 2) if line else np.zeros_like(u)
    alpha = np.clip(across[None, :] * (base + (1 - base) * light) * gain + heart[None, :] * 0.5, 0, 1)
    white = np.clip(heart[None, :] * 1.1 + light ** 2 * across[None, :] * 0.8, 0, 1)[..., None]
    return _colored(alpha, white, colors)


def bone_strip(colors, segments=4):
    """A tendril's core as bone: segments vertebrae a repeat along v (a yard), each a rounded body pinched at its
    joints, a thin spur either side at its middle, pale bone (the heart's color) at the center darkening to frost
    (the glow's) at the rim, rimed with the energy web's veins; it tiles along v."""
    size_u, size_v = 64, 256
    u = (np.arange(size_u) + 0.5) / size_u * 2 - 1
    v = (np.arange(size_v) + 0.5) / size_v
    seg = (v * segments) % 1.0                              # 0 to 1 through each vertebra
    body = np.sin(np.pi * seg) ** 0.6                       # round in the middle, pinched at the joints
    half = 0.30 + 0.30 * body                               # the body's half-width (across u)
    joint = np.exp(-((seg - 0.0) / 0.05) ** 2) + np.exp(-((seg - 1.0) / 0.05) ** 2)
    edge = np.clip((half[:, None] - np.abs(u)[None, :]) / 0.10, 0, 1)
    shade = np.clip(1 - (np.abs(u)[None, :] / half[:, None]) ** 2, 0, 1)
    spur_v = np.exp(-((seg - 0.5) / 0.06) ** 2)[:, None]    # the spurs: thin, at mid-vertebra, tapering out
    spur = spur_v * np.exp(-((np.abs(u)[None, :] - 0.62) / 0.18) ** 2) * (np.abs(u)[None, :] < 0.95)
    rime = _source('energy_web.png', size_u, size_v, 2)
    alpha = np.clip(edge * (0.75 + 0.25 * shade) * (1 - 0.65 * joint[:, None]) + spur * 0.7, 0, 1)
    alpha = np.clip(alpha + rime * edge * 0.15, 0, 1)
    white = np.clip(shade ** 1.5 * (1 - 0.6 * joint[:, None]) * 0.95 + rime * 0.1, 0, 1)[..., None]
    return _colored(alpha, white, colors)


def radiant_strip(colors, barbs=5):
    """A tendril's core as a blade of light: a white-hot shaft down the middle, chevrons of light swept back off it
    like a feather's barbs (barbs a repeat along v, a yard; their points lead outward as the texture scrolls), a
    crisp bright rim along either edge and the strands' light faint inside; it tiles along v."""
    size_u, size_v = 64, 256
    u = (np.arange(size_u) + 0.5) / size_u * 2 - 1
    v = (np.arange(size_v) + 0.5) / size_v
    au = np.abs(u)[None, :]
    blade = np.clip((0.86 - au) / 0.08, 0, 1)                       # hard-edged, not a soft band
    shaft = np.exp(-(au / 0.07) ** 2)
    phase = (v[:, None] * barbs + au * 0.9) % 1.0                    # chevrons swept back from the shaft
    barb = np.exp(-(np.minimum(phase, 1 - phase) / 0.07) ** 2) * (au > 0.06)
    rim = np.exp(-((au - 0.80) / 0.04) ** 2)
    light = _source('strands.png', size_u, size_v, 2)
    alpha = np.clip(blade * (0.28 + 0.55 * barb * (1.1 - au) + 0.25 * light) + shaft + rim * 0.75, 0, 1)
    white = np.clip(shaft * 1.2 + barb * np.exp(-(au / 0.35) ** 2) * 0.8 + blade * (1 - au) ** 1.5 * 0.55, 0, 1)
    return _colored(alpha, white[..., None], colors)


def glitter_strip(colors, seed=3):
    """A tendril's glow: a soft haze across (u) strewn with glittering specks of light, tiling along v."""
    size_u, size_v = 64, 256
    u = (np.arange(size_u) + 0.5) / size_u * 2 - 1
    haze = (np.exp(-(u / 0.55) ** 2) * (1 - u ** 2))[None, :] * np.ones((size_v, 1))     # to nothing at its edges
    r = np.random.default_rng(seed)
    specks = np.zeros((size_v, size_u))
    yy, xx = np.mgrid[0:size_v, 0:size_u]
    for _ in range(70):
        cy, cx = r.uniform(0, size_v), r.normal(size_u / 2, size_u / 5)
        dy = np.minimum(np.abs(yy - cy), size_v - np.abs(yy - cy))      # wrapping along v
        specks = np.maximum(specks, np.exp(-((dy / r.uniform(1.0, 2.2)) ** 2 + ((xx - cx) / 1.4) ** 2))
                            * r.uniform(0.5, 1.0))
    specks *= (1 - u ** 2)[None, :]
    alpha = np.clip(haze * 0.35 + specks * 0.9, 0, 1)
    white = np.clip(specks * 1.1, 0, 1)
    return _colored(alpha, white[..., None], colors)


def halo_ring(colors):
    """The halo: a bright ring with a fainter one inside it, a band of runic dashes between them, twelve diamonds
    of light around the outside and a faint glow filling it."""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = (xx - (n - 1) / 2) / (n / 2), (yy - (n - 1) / 2) / (n / 2)
    d = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    outer = np.exp(-((d - 0.80) / 0.018) ** 2)
    inner = np.exp(-((d - 0.62) / 0.012) ** 2)
    glow = np.exp(-((d - 0.72) / 0.16) ** 2) * 0.22
    k = (a / (2 * np.pi) * 48) % 1.0                                 # 48 runic marks
    lengths = (np.sin(np.floor(a / (2 * np.pi) * 48) * 12.9898) * 43758.5453) % 1.0
    mark = ((np.abs(k - 0.5) < 0.18) & (np.abs(d - 0.71) < 0.025 + 0.035 * lengths[...])).astype(float)
    diamonds = np.zeros_like(d)
    for i in range(12):
        t = 2 * np.pi * i / 12
        px, py = 0.90 * math.cos(t), 0.90 * math.sin(t)
        rx = (dx - px) * math.cos(t) + (dy - py) * math.sin(t)
        ry = -(dx - px) * math.sin(t) + (dy - py) * math.cos(t)
        diamonds = np.maximum(diamonds, np.clip(1 - (np.abs(rx) / 0.07 + np.abs(ry) / 0.03), 0, 1) ** 0.6)
    fill = np.exp(-(d / 0.55) ** 2) * 0.12
    alpha = np.clip(outer + inner * 0.8 + glow + mark * 0.85 + diamonds + fill, 0, 1) * (d < 1)
    white = np.clip(outer * 0.9 + diamonds * 0.8 + mark * 0.3, 0, 1)
    return _colored(alpha, white[..., None], colors)


def star_glint(colors):
    """A tip star: a white-hot point, a long four-pointed glint (the upright arms longest) and a fainter diagonal
    cross, in a soft glow."""
    n = 128
    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = (xx - (n - 1) / 2) / (n / 2), (yy - (n - 1) / 2) / (n / 2)
    d = np.hypot(dx, dy)
    arm = lambda a, b, w, l: np.exp(-np.abs(a) / w) * np.clip(1 - np.abs(b) / l, 0, 1) ** 2      # noqa: E731
    cross = np.maximum(arm(dx, dy, 0.025, 1.0), arm(dy, dx, 0.025, 0.75))
    u, v = (dx + dy) / math.sqrt(2), (dx - dy) / math.sqrt(2)
    diag = np.maximum(arm(u, v, 0.02, 0.4), arm(v, u, 0.02, 0.4)) * 0.6
    core = np.exp(-(d / 0.08) ** 2)
    glow = np.exp(-(d / 0.3) ** 2) * 0.35
    alpha = np.clip(cross + diag + core + glow, 0, 1) * (d < 1)
    white = np.clip(core * 1.2 + cross * 0.7 + diag * 0.4, 0, 1)
    return _colored(alpha, white[..., None], colors)


def textures(colors=(CORE, EDGE)):
    """The images; colors: the heart's and the glow's (red, green, blue, 0 to 1)."""
    # Core: the strands' flowing light (or bone's vertebrae); glow: the energy web's veins around it.
    if STYLE == 'radiant':
        made = [radiant_strip(colors), glitter_strip(colors)]
    else:
        made = [bone_strip(colors) if BONE else _strip(0.62, 0.16, 'strands.png', 2, 0.55, 1.0, colors),
                _strip(0.85, 0.0, 'energy_web.png', 1, 0.7, 0.55, colors)]
    # Root: a round glow, veined with the energy web.
    yy, xx = np.mgrid[0:128, 0:128]
    d = np.hypot(xx - 63.5, yy - 63.5) / 64
    web = _source('energy_web.png', 128, 128)
    alpha = np.exp(-(d / 0.42) ** 2) * (0.55 + 0.6 * web)
    made.append(_colored(np.clip(alpha, 0, 1), np.clip(np.exp(-(d / 0.18) ** 2) + web * 0.1, 0, 1)[..., None],
                         colors))
    # Pulse: one comet a repeat, a white head with a blue tail trailing behind it (the texture scrolls toward
    # smaller v, so the head leads at larger v).
    u = (np.arange(32) + 0.5) / 32 * 2 - 1
    v = np.arange(256) / 256
    behind = (0.3 - v) % 1.0                            # how far back along the tail
    ahead = 1.0 - behind                                # how far in front of the head
    tail = np.exp(-behind / 0.10) * np.exp(-(ahead / 0.025) ** 2 * (ahead < 0.2)) * (behind < 0.5)
    tail = np.maximum(tail, np.exp(-(ahead / 0.025) ** 2))          # the head's soft front
    narrow = 0.28 + 0.25 * np.clip(behind / 0.3, 0, 1)              # the tail spreads a little
    alpha = np.clip(tail[:, None] * np.exp(-(u[None, :] / narrow[:, None]) ** 2) * 1.2, 0, 1)
    head = np.exp(-(np.minimum(behind, ahead) / 0.03) ** 2)
    white = np.clip(head[:, None] * np.exp(-(u / 0.2) ** 2)[None, :] * 1.3, 0, 1)[..., None]
    made.append(_colored(alpha, white, colors))
    # Ray: a smoky beam (the smoke column), bright at the base (v 0), fading out to its tip.
    v = (np.arange(128) + 0.5) / 128
    smoke = _source('smoke.png', 32, 128)
    fade = ((1 - v) ** 1.6 * np.minimum(1, v / 0.08))[:, None]
    alpha = (np.exp(-(u / 0.5) ** 2)[None, :] * 0.35 + smoke * 0.9) * fade
    white = np.clip(smoke ** 2 * ((1 - v) ** 3)[:, None] * 1.2, 0, 1)[..., None]
    made.append(_colored(np.clip(alpha, 0, 1), white, colors))
    # Spark: a round point of light with a little four-pointed glint.
    yy, xx = np.mgrid[0:64, 0:64]
    dx, dy = (xx - 31.5) / 32, (yy - 31.5) / 32
    d = np.hypot(dx, dy)
    glint = (np.exp(-np.abs(dx) / 0.05) * np.exp(-np.abs(dy) / 0.5)
             + np.exp(-np.abs(dy) / 0.05) * np.exp(-np.abs(dx) / 0.5))
    alpha = np.clip(np.exp(-(d / 0.3) ** 2) + glint * 0.6, 0, 1) * (d < 1)
    made.append(_colored(alpha, np.clip(np.exp(-(d / 0.15) ** 2) + glint * 0.4, 0, 1)[..., None], colors))
    if HALOS or TIP_STARS:
        made += [halo_ring(colors), star_glint(colors)]
    return made


# ---------------------------------------------------------------------------------------------------------------
# The M2: every bone, opacity and scroll on a global sequence; each batch its own skin section, its bones that
# section's palette.

def _on_global(track_bytes, index):
    return track_bytes[:2] + struct.pack('<h', index) + track_bytes[4:]


def _write_gltf(meshes, path):
    """meshes (M2 axes) as a glTF (X forward, Y up, Z right) of one primitive each, for spun_model."""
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


def _spun(images, batches, out_dir, name, client_dir):
    """The wings still (as rigged, no bone motion) through spell_effects.spun_model: a bone per batch, its texture
    scrolling; the layout of the first Seraph Wings."""
    paths = []
    for number, image in enumerate(images):
        path = out_dir / f'src_{name}_{number}.png'
        image.save(path)
        paths.append(path)
    gltf = out_dir / f'src_{name}.gltf'
    _write_gltf([(b['verts'], b['uvs'], b['tris']) for b in batches], gltf)
    layers = [{'mesh': n, 'texture': b['texture'], 'alpha': b['alpha'], 'blend': BLEND_ADD,
               'scroll': (0.0, b['scroll']) if b['scroll'] is not None else None} for n, b in enumerate(batches)]
    return spun_model(*paths, out_dir, name, client_dir, export=str(gltf), layers=layers, duration=4000)


# The Firepit legends' wings (its hardest achievements): each a PROFILES entry, its shape and motion over the
# defaults; their colors their visuals' (patch_spells.py).
PROFILES = {
    'blaze': BLAZE,
    # Phoenix Wings (Blink of an Ember): seven long, swept feathers of flame a side, comets of fire racing out along
    # them, a slow proud beat, embers streaming up.
    'phoenix': {
        'TENDRILS': [
            (72, 2.95, 74, 0.46, 0.0, 0.36),
            (65, 2.85, 70, 0.48, 1.3, 0.22),
            (58, 2.70, 66, 0.48, 2.6, 0.08),
            (51, 2.50, 62, 0.46, 0.4, -0.06),
            (44, 2.25, 58, 0.42, 1.9, -0.20),
            (37, 1.95, 53, 0.38, 3.1, -0.33),
            (30, 1.60, 48, 0.32, 0.8, -0.45),
        ],
        'WAVE': 0.13, 'RIPPLE_MS': 2200, 'RIPPLE': (3.0, 4.0, 5.0, 6.0, 7.0, 8.0), 'RIPPLE_LAG': 1.0,
        'BREATH_MS': 3400, 'BREATH': 8.0, 'GLOW_MS': 1100, 'GLOW_LOW': 0.6, 'CORE_FLOW': -1.8, 'GLOW_FLOW': -1.2,
        'PULSES': True, 'PULSE_FLOW': -1.1, 'PULSE_SPACING': 2.0,
        'SPARK_GROUPS': ((18, 1700, 5), (18, 2100, 13), (16, 2700, 9)), 'SPARK_FALL': -1.9, 'SPARK_SIZE': 0.06,
        'BLOOM': 0.26,
    },
    # Molten Wings (The Undying): five heavy slabs of molten rock a side, broad and slow, their white-hot heart
    # crawling outward, the glow throbbing like a forge; drips of slag falling off them.
    'molten': {
        'TENDRILS': [
            (62, 2.55, 66, 0.62, 0.0, 0.26),
            (54, 2.40, 62, 0.62, 1.7, 0.10),
            (46, 2.20, 58, 0.58, 3.2, -0.06),
            (38, 1.95, 54, 0.52, 0.7, -0.22),
            (30, 1.65, 50, 0.44, 2.3, -0.36),
        ],
        'WISP': {'angle': -5, 'bend': 6, 'length': 0.82, 'width': 0.45, 'phase': 2.0},
        'WAVE': 0.06, 'RIPPLE_MS': 4600, 'RIPPLE': (1.5, 2.0, 2.5, 3.0, 3.5, 4.0), 'RIPPLE_LAG': 0.6,
        'BREATH_MS': 5600, 'BREATH': 4.0, 'GLOW_MS': 1800, 'GLOW_LOW': 0.45, 'CORE_FLOW': -0.5, 'GLOW_FLOW': -0.3,
        'SPARK_GROUPS': ((12, 2200, 4), (12, 2900, 8)), 'SPARK_FALL': 1.3, 'SPARK_SIZE': 0.08, 'BLOOM': 0.24,
    },
    # Ashen Wings (Sixfold Crown): six long, ragged plumes of drifting smoke a side, lit by embers at the edge, a
    # lazy beat; ash falling off them.
    'ashen': {
        'TENDRILS': [
            (68, 2.80, 72, 0.50, 0.0, 0.32),
            (60, 2.65, 68, 0.50, 2.1, 0.17),
            (52, 2.45, 64, 0.48, 0.8, 0.02),
            (44, 2.20, 60, 0.44, 2.9, -0.13),
            (36, 1.90, 55, 0.40, 1.4, -0.27),
            (28, 1.55, 50, 0.34, 3.4, -0.40),
        ],
        'WAVE': 0.15, 'RIPPLE_MS': 4200, 'RIPPLE': (3.0, 4.0, 5.0, 6.0, 7.0, 8.0), 'RIPPLE_LAG': 1.2,
        'BREATH_MS': 6000, 'BREATH': 6.0, 'GLOW_MS': 3000, 'GLOW_LOW': 0.75, 'CORE_FLOW': -0.6, 'GLOW_FLOW': -0.4,
        'SPARK_GROUPS': ((16, 3200, 6), (16, 4100, 10), (14, 5000, 2)), 'SPARK_FALL': 1.1, 'SPARK_SIZE': 0.05,
        'BLOOM': 0.18,
    },
    # Wings of the Inferno (Two Hundred Waves): the greatest, eight towering tongues of hellfire a side beating
    # hard, fire racing out along them, two fans of light turning behind, a storm of embers.
    'inferno': {
        'TENDRILS': [
            (76, 3.20, 76, 0.52, 0.0, 0.40),
            (69, 3.10, 72, 0.54, 1.2, 0.27),
            (62, 2.95, 68, 0.54, 2.5, 0.14),
            (55, 2.75, 64, 0.52, 0.3, 0.01),
            (48, 2.50, 60, 0.48, 1.7, -0.12),
            (41, 2.20, 56, 0.44, 3.0, -0.25),
            (34, 1.85, 51, 0.38, 0.9, -0.37),
            (27, 1.50, 46, 0.32, 2.2, -0.48),
        ],
        'WAVE': 0.18, 'RIPPLE_MS': 1300, 'RIPPLE': (4.0, 5.0, 6.0, 7.0, 8.0, 9.0), 'RIPPLE_LAG': 1.2,
        'BREATH_MS': 2200, 'BREATH': 9.0, 'GLOW_MS': 600, 'GLOW_LOW': 0.5, 'CORE_FLOW': -2.8, 'GLOW_FLOW': -2.0,
        'PULSES': True, 'PULSE_FLOW': -1.6, 'PULSE_SPACING': 1.8,
        'RAYS': ((9, 14000, 0.35, 3), (7, -19000, 0.25, 8)),
        'SPARK_GROUPS': ((20, 1300, 7), (20, 1700, 11), (18, 2200, 3), (16, 2800, 5)), 'SPARK_FALL': -2.2,
        'SPARK_SIZE': 0.065, 'BLOOM': 0.30,
    },
}


# The Wings of the Frozen Monstrosity (Lord Marrowgar's): no wings at all, but tendrils of frozen bone, spines of
# vertebrae reaching off the back at every angle (one arching up like a horn, the lowest drooping), hooked at their
# tips, snaking slowly as if feeling the air; frost drifting down off them. Its colors its visual's: pale bone at the
# heart, a cold blue rim.
PROFILES['frozen'] = {
    'TENDRILS': [
        (86, 1.95, 58, 0.22, 0.0, 0.34),        # a horn arching up and out
        (66, 2.35, 78, 0.24, 1.6, 0.20),        # up, then out and down
        (42, 2.25, 96, 0.22, 3.0, 0.06),        # out, drooping hard
        (18, 1.95, 74, 0.20, 0.7, -0.08),
        (-8, 1.55, 40, 0.18, 2.2, -0.22),       # the lowest, hanging off the lower back
    ],
    'WISP': {'angle': 14, 'bend': -18, 'length': 0.55, 'width': 0.55, 'phase': 1.3},     # a shorter spur off each
    'CURL': 85, 'BEND_LATE': 0.9, 'SWEEP_BACK': 0.42, 'WAVE': 0.24,
    'RIPPLE_MS': 5600, 'RIPPLE': (2.0, 3.0, 4.0, 5.0, 6.0, 7.0), 'RIPPLE_LAG': 1.5, 'FLUTTER': 0.5, 'TRAIL': 3.5,
    'BREATH_MS': 7000, 'BREATH': 3.0, 'GLOW_MS': 3400, 'GLOW_LOW': 0.55, 'CORE_FLOW': None, 'GLOW_FLOW': -0.3,
    'SPARK_GROUPS': ((14, 3200, 4), (14, 4100, 12), (12, 5000, 7)), 'SPARK_FALL': 1.0, 'SPARK_SIZE': 0.05,
    'BLOOM': 0.08, 'FADE_IN': 0.24, 'FADE_OUT': 0.12, 'BONE': True,
    'ROOT': (-0.30, 0.15, -0.22),               # off the shoulder blades, not the spine
}


# The Wings of the Elysian: a seraph's six wings of radiant light a side in three tiers: two crown plumes rising
# almost straight up, three great blades sweeping out, two lower blades drooping toward the knees; each a blade of
# light, a white-hot shaft and chevrons of light flowing out along it (STYLE 'radiant'), a glittering gold haze around
# it, comets of light racing out. Behind the head a runic halo turns slowly inside two counter-turning fans of rays;
# motes of gold drift down. A slow, stately beat. Its colors its visual's: white at the heart, gold at the edge.
PROFILES['elysian'] = {
    'TENDRILS': [
        (86, 2.45, 66, 0.40, 0.0, 0.40),        # the upper wings: arching up over the head and out
        (78, 2.25, 62, 0.34, 2.2, 0.32),
        (40, 3.20, 30, 0.52, 0.9, 0.10),        # the great wings: long blades straight out
        (32, 2.95, 28, 0.44, 3.0, 0.02),
        (-2, 2.10, 26, 0.40, 1.6, -0.20),       # the lower wings: drooping toward the knees
        (-20, 1.75, 24, 0.34, 2.7, -0.32),
    ],
    'WISP': {'angle': -5, 'bend': 6, 'length': 0.78, 'width': 0.22, 'phase': 1.7},
    'BEND_LATE': 0.8, 'SWEEP_BACK': 0.26, 'WAVE': 0.06,
    'RIPPLE_MS': 4400, 'RIPPLE': (1.5, 2.0, 2.5, 3.0, 3.5, 4.0), 'RIPPLE_LAG': 0.7, 'FLUTTER': 0.5, 'TRAIL': 1.5,
    'BREATH_MS': 5200, 'BREATH': 6.0, 'GLOW_MS': 2600, 'GLOW_LOW': 0.65, 'CORE_FLOW': -1.0, 'GLOW_FLOW': -0.45,
    'PULSES': True, 'PULSE_FLOW': -0.9, 'PULSE_SPACING': 2.2,
    'RAYS': ((14, 26000, 0.30, 4), (10, -34000, 0.22, 9)), 'RAY_CENTER': (-0.46, 0.0, 0.62),
    'HALOS': ((0.74, 40000, 1.0, (-0.46, 0.0, 0.62)), (0.50, -28000, 0.8, (-0.46, 0.0, 0.62))),
    'VANE': 'blade', 'TIP_STARS': (0.30, (2300, 3100), 1.0),
    'SPARK_GROUPS': ((16, 3400, 5), (16, 4300, 12), (14, 5200, 8)), 'SPARK_FALL': -1.4, 'SPARK_SIZE': 0.055,
    'BLOOM': 0.12, 'FADE_IN': 0.22, 'FADE_OUT': 0.30, 'STYLE': 'radiant',
}


def wings(out_dir, name=NAME, client_dir=CLIENT_DIR, core=CORE, edge=EDGE, mode='full', blaze=False,
          profile=None):
    """The wings (blaze, or a PROFILES name: its shape and motion for the module's own while they are made)."""
    profile = PROFILES[profile] if profile else BLAZE if blaze else None
    if not profile:
        return _wings(out_dir, name, client_dir, core, edge, mode)
    kept = {key: globals()[key] for key in profile}
    globals().update(profile)
    try:
        return _wings(out_dir, name, client_dir, core, edge, mode)
    finally:
        globals().update(kept)


def _wings(out_dir, name=NAME, client_dir=CLIENT_DIR, core=CORE, edge=EDGE, mode='full'):
    """Writes <name>.m2, its skin and BLPs into out_dir (their textures named for client_dir), in the colors core (the
    tendrils' heart) and edge (their glow); returns their names. mode (in-game test builds): 'full' (the rig,
    tendrils weighted between joints), 'rigid' (each vertex on one bone), 'still' (no bones but the root, nothing
    moving) or 'spun' (still, written by spell_effects.spun_model)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    images = textures((core, edge))
    bones, batches = geometry()
    if mode == 'spun':
        return _spun(images, batches, out_dir, name, client_dir)
    for number, image in enumerate(images):
        (out_dir / f'{name}_{number}.blp').write_bytes(blp.encode(image))
    if mode == 'rigid':
        for b in batches:
            b['skin'] = [[max(skin, key=lambda bw: bw[1])[:1] + (1.0,)] for skin in b['skin']]
    elif mode == 'still':
        bones = [dict(bones[0], motion=None)]
        for b in batches:
            b['skin'] = [[(0, 1.0)]] * len(b['skin'])

    blob = Blob(0x130)
    globals_ms = []

    def global_sequence(ms):
        if ms not in globals_ms:
            globals_ms.append(ms)
        return globals_ms.index(ms)

    bone_data = b''
    for bone in bones:
        translation, rotation, flags = empty_track(), empty_track(), BONE_TRANSFORMED   # as spell_effects' bones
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
                        q = tuple(-c for c in q)            # the short way between keys
                    quats.append(q)
                rotation = _on_global(track(blob, 1, [(times, [tuple(comp_quat(c) for c in q) for q in quats])],
                                            '4h'), global_sequence(period))
            else:
                moves = [tuple(map(float, f(i / SAMPLES))) for i in range(SAMPLES + 1)]
                translation = _on_global(track(blob, 1, [(times, moves)], '3f'), global_sequence(period))
        bone_data += struct.pack('<iIhHHH', -1, flags, bone['parent'], 0, 0, 0)
        bone_data += translation + rotation + empty_track() + struct.pack('<3f', *bone['pivot'])
    bones_ref = blob.add(bone_data, len(bones))

    vertex_data, skin_props, tris_all, sections, combos, every = b'', [], [], [], [], []
    for b in batches:
        first, start = len(vertex_data) // 48, len(tris_all)
        palette = sorted({bone for skin in b['skin'] for bone, w in skin if w > 0})
        local = {bone: i for i, bone in enumerate(palette)}
        influence = 1
        for p, uv, skin in zip(b['verts'], b['uvs'], b['skin']):
            skin = [(bone, w) for bone, w in skin if w > 0][:4]
            weights = [round(w * 255) for _, w in skin]
            weights[0] += 255 - sum(weights)
            influence = max(influence, len(skin))
            pad = [0] * (4 - len(skin))
            vertex_data += struct.pack('<3f4B4B3f2f2f', *p, *weights, *pad, *[bone for bone, _ in skin], *pad,
                                       0.0, 0.0, 1.0, *uv, 0.0, 0.0)
            skin_props.append(tuple([local[bone] for bone, _ in skin] + pad))
            every.append(p)
        tris_all += [first + t for t in b['tris']]
        pts = np.array(b['verts'])
        center = pts.mean(axis=0)
        sections.append((first, len(b['verts']), start, len(b['tris']), len(palette), len(combos), influence,
                         palette[0], tuple(map(float, center)), float(np.linalg.norm(pts - center, axis=1).max())))
        combos += palette
    vertex_count = len(vertex_data) // 48
    if vertex_count > 0xFFFF or len(tris_all) > 0xFFFF:
        raise ValueError(f'{name}: {vertex_count} vertices, {len(tris_all)} indices: over 65535')
    every = np.array(every)
    lo = tuple(float(c) - 0.8 for c in every.min(axis=0))   # room for the sway and the drifting motes
    hi = tuple(float(c) + 0.8 for c in every.max(axis=0))
    radius = math.dist(lo, hi) / 2

    colors, scrolls = b'', []
    for b in batches:
        colors += track(blob, 0, [([0], [(1.0, 1.0, 1.0)])], '3f')
        full = b['alpha'] * 0x7FFF
        if b['pulse']:
            period, f = b['pulse']
            times = [round(period * i / SAMPLES) for i in range(SAMPLES + 1)]
            values = [round(full * f(i / SAMPLES)) for i in range(SAMPLES + 1)]
            colors += _on_global(track(blob, 1, [(times, values)], 'h'), global_sequence(period))
        else:
            colors += track(blob, 0, [([0], [round(full)])], 'h')
        if b['scroll'] is not None and b['scroll'] not in scrolls:
            scrolls.append(b['scroll'])
    transforms = b''
    for speed in scrolls:
        # One whole repeat per loop (1/|speed| seconds): the texture is the same at either end, so nothing jumps
        # when the loop starts over.
        period = round(1000 / abs(speed))
        moving = track(blob, 1, [([0, period], [(0.0, 0.0, 0.0), (0.0, math.copysign(1.0, speed), 0.0)])], '3f')
        transforms += _on_global(moving, global_sequence(period)) + empty_track() + empty_track()
    still = len(scrolls)                                    # a transform that never moves, for the rest
    transforms += empty_track() * 3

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
        wrap = WRAP_U | 0x2 if number in (CORE_T, GLOW_T, PULSE_T) else 0     # the scrolling ones repeat
        textures_blob += struct.pack('<II2I', 0, wrap, *ref)
    textures_ref = blob.add(textures_blob, len(images))
    weights_ref = blob.add(track(blob, 0, [([0], [0x7FFF])], 'h'), 1)
    transforms_ref = blob.add(transforms, len(scrolls) + 1)
    replaceable_lookup = blob.array('h', [-1])
    materials_ref = blob.array('HH', [(UNLIT | TWO_SIDED | NO_DEPTH_WRITE, BLEND_ADD)])
    bone_lookup = blob.array('H', combos)
    texture_lookup = blob.array('H', list(range(len(images))))
    texture_unit_lookup = blob.array('H', [0])
    transparency_lookup = blob.array('H', [0])
    transform_lookup = blob.array('H', list(range(len(scrolls) + 1)))

    header = struct.pack('<4sI', b'MD20', 264)
    header += struct.pack('<2I', *name_ref) + struct.pack('<I', 0)
    header += struct.pack('<2I', *globals_ref)
    header += struct.pack('<2I', *sequences) + struct.pack('<2I', 0, 0)            # no sequence lookup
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
        transform = scrolls.index(b['scroll']) if b['scroll'] is not None else still
        batch_data += struct.pack('<Bb11H', 16, 0, 0, number, number, number, 0, 0, 1, b['texture'], 0, 0,
                                  transform)
    sections_ref = skin.add(section_data, len(sections))
    batches_ref = skin.add(batch_data, len(sections))
    # The most bones any section uses (as the creature converter writes it): a header under a section's count (21
    # with 24-bone sections) kept the wings from showing in game.
    most_bones = max(section[4] for section in sections)
    skin.data[:48] = struct.pack('<4s2I2I2I2I2II', b'SKIN', *lookup, *tris_ref, *props, *sections_ref,
                                 *batches_ref, max(21, most_bones))
    (out_dir / f'{name}00.skin').write_bytes(bytes(skin.data))
    return [f'{name}.m2', f'{name}00.skin'] + [f'{name}_{number}.blp' for number in range(len(images))]


if __name__ == '__main__':
    print('\n'.join(wings(sys.argv[1])))
