#!/usr/bin/env python3
"""HD waterfalls: new textures for Northrend's generic waterfalls (world\\expansion02\\doodads\\generic\\waterfalls\\:
the falling sheets WaterCascade_*, the foam bands WaterFoamLoop*, and the foam laid over the pool at a fall's foot,
WaterFoamLoop2 on WaterFalls_Set1_*_Ripples), made for the reflective water (patch-enUS-7, the Emberforge Engine's).

The originals were painted for the old dark, flat water: grey, low resolution, with dark holes, and the pool's foam
nearly opaque. Over the new water they read as a tan, blotchy mat (their models are lit: Sholazar's dusk light tints
them) hiding the water under them. These are made, not upscaled: tileable noise (each wave a whole number of times
across the tile: the models scroll them one tile a loop along u): the falls torn sheets of water, bright crests over
dark, see-through gaps; the foam clean white-blue with no dark holes; at 512x512. Each keeps its original's shape
across the flow (its alpha's mean by row, waterfall_stats.json: 64 values each; statistics, not the textures), so the
falls' edges fade where they did; the pool's foam is made sparse and light (crests over a clear surface) so the
water shows through it.

Usage: python3 make_waterfalls.py <out dir> [--preview]
       python3 make_waterfalls.py --stats <dir with the original BLPs>   (writes waterfall_stats.json)
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'models'))
import blp  # noqa: E402

SIZE = 512
FOLDER = 'World\\Expansion02\\Doodads\\Generic\\Waterfalls\\'
STATS_FILE = HERE / 'waterfall_stats.json'
PROFILE_SAMPLES = 64

# Name -> (kind, seed). falls: a falling sheet, dense and streaky; foam: a foam band (the falls' white water);
# pool: the foam over the pool at the foot of a fall, sparse and light.
TEXTURES = {
    'WaterCascade_Sharp_Directional': ('falls', 41),
    'WaterCascade_Soft_Directional': ('falls', 42),
    'WaterCascade_Soft_Universal': ('falls', 43),
    'WaterFoamLoop': ('foam', 44),
    'WaterFoamLoop3': ('foam', 45),
    'WaterFoamLoopMask': ('foam', 46),
    'WaterFoamLoop2': ('pool', 47),
    # Sholazar Basin's own falls (WaterFalls_Set2_*: WaterChop and WaterChop5 are their sheets; the Dirty ones the
    # same in murkier water): the shape across the flow from the painted ones (their alpha by row).
    'WaterChop': ('falls', 51, 'scholazar'),
    'WaterChop5': ('falls', 52, 'scholazar'),
    'WaterChopDirty': ('falls', 53, 'scholazar'),
    'WaterChopDirty2': ('falls', 54, 'scholazar'),
}
SHOLAZAR = 'World\\Expansion02\\Doodads\\Scholazar\\Waterfalls\\'
FOLDERS = {'': FOLDER, 'scholazar': SHOLAZAR}

# Foam's colour: white with a little of the water's blue (the models are lit: the scene's light tints it).
FOAM = np.array([236.0, 244.0, 252.0])


def stats(source):
    """Each original's alpha mean by row (64 samples, across the flow), from its BLP."""
    out = json.loads(STATS_FILE.read_text()) if STATS_FILE.exists() else {}
    for name in TEXTURES:
        if len(TEXTURES[name]) > 2:
            continue                      # Sholazar's: from the painted ones (kept as they are)
        matches = [p for p in Path(source).iterdir() if p.stem.lower() == name.lower()]
        if not matches:
            sys.exit(f'{name}.blp not found in {source}')
        image = Image.open(matches[0]).convert('RGBA')
        alpha = np.asarray(image, dtype=float)[..., 3] / 255.0
        rows = alpha.mean(axis=1)
        edges = np.linspace(0, len(rows), PROFILE_SAMPLES + 1).astype(int)
        out[name] = [round(float(rows[a:b].mean()), 4) for a, b in zip(edges[:-1], edges[1:])]
    STATS_FILE.write_text(json.dumps(out, indent=1) + '\n')
    print(f'Wrote {STATS_FILE}')


def tileable(rng, kmin, kmax, beta, stretch):
    """Tileable noise (a power-law band of waves, a whole number of times across), stretch: (along u, along v),
    below 1 longer that way."""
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


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def profile(name):
    """The original's alpha mean by row, at every row of the new texture (interpolated)."""
    samples = np.asarray(json.loads(STATS_FILE.read_text())[name])
    rows = (np.arange(SIZE) + 0.5) / SIZE * len(samples) - 0.5
    return np.interp(rows, np.arange(len(samples)), samples)[:, None]


def make(name):
    kind, seed = TEXTURES[name][:2]
    rng = np.random.default_rng(seed)
    shape = profile(name)
    if len(TEXTURES[name]) > 2:
        # The painted ones are faint: their shape, as solid as a fall's sheet.
        shape = shape / max(float(shape.max()), 1e-3) * 0.92
    # Streaks along u (the flow) over finer churn.
    streaks = tileable(rng, 3, 120, 1.3, (0.18, 1.0))
    churn = tileable(rng, 12, 240, 1.1, (0.5, 1.0))
    # Round puffs of white water among the streaks.
    puffs = tileable(rng, 4, 60, 1.6, (1.0, 1.0))
    if kind == 'pool':
        # Thin crests over a clear surface: the water shows through, the foam drifts on it.
        crest = rank(streaks * 0.7 + churn * 0.5)
        alpha = shape / max(float(shape.max()), 1e-3) * (0.06 + 0.4 * smoothstep(0.6, 0.97, crest))
        light = crest
    elif kind == 'foam':
        body = rank(streaks * 0.6 + puffs * 0.6 + churn * 0.4)
        alpha = np.clip(shape * (0.75 + 0.6 * body ** 1.2), 0, 1)
        light = body
    else:  # falls
        # Long sheets of falling water: ribbons across the fall (each its own brightness), stretched far along the
        # flow, their ends torn into ragged fingers (the ribbons shifted along the flow by finer noise), bright
        # crests over dark, see-through gaps between them.
        ribbons = tileable(rng, 2, 160, 1.3, (0.12, 1.0))
        gusts = tileable(rng, 2, 40, 1.6, (0.3, 1.0))      # where the sheets thicken and thin along the fall
        tear = tileable(rng, 6, 120, 1.5, (0.6, 1.0))
        u = np.arange(SIZE)[None, :]
        shift = np.round(tear * 18).astype(int)
        torn = np.take_along_axis(ribbons + gusts * 0.7, (u + shift) % SIZE, axis=1)
        fine = tileable(rng, 16, 160, 1.3, (0.1, 1.0))
        sheet = rank(torn + fine * 0.18)
        alpha = np.clip(shape * (0.16 + 1.1 * smoothstep(0.32, 0.9, sheet)), 0, 1)
        light = smoothstep(0.5, 1.0, sheet)
        rgb = FOAM[None, None, :] * (0.62 + 0.38 * light[..., None])
        rgba = np.dstack([rgb, alpha * 255.0])
        return Image.fromarray(np.clip(np.round(rgba), 0, 255).astype(np.uint8), 'RGBA')
    rgb = FOAM[None, None, :] * (0.84 + 0.16 * light[..., None])
    rgba = np.dstack([rgb, alpha * 255.0])
    return Image.fromarray(np.clip(np.round(rgba), 0, 255).astype(np.uint8), 'RGBA')


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == '--stats':
        stats(sys.argv[2])
        return
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    preview = '--preview' in sys.argv
    for name in TEXTURES:
        image = make(name)
        if preview:
            # Over the water's teal, as the game lays it.
            water = Image.new('RGBA', image.size, (28, 70, 80, 255))
            Image.alpha_composite(water, image).convert('RGB').save(out / f'{name}.png')
            continue
        folder = FOLDERS[TEXTURES[name][2] if len(TEXTURES[name]) > 2 else '']
        path = out / (folder + name + '.blp').replace('\\', '/')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blp.encode_dxt(image))
        print(f'{name}: {SIZE}x{SIZE}')


if __name__ == '__main__':
    main()
