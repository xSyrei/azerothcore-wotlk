#!/usr/bin/env python3
"""The Zereth Overseer's thruster jets, two textures of a two-layer batch (zereth_overseer.json), prepared as
Kil'jaeden's scrolling fires are (KilJaeden.m2's batch 8: T_VFX_FIRE_ANIM02_128_FULL_DESAT scrolling on UV set 1,
the still T_VFX_FIRE03_A on UV set 2, alpha blended; the client multiplies the two, colour and alpha):

- progenitorbotmount_flow: retail's caustic scroll texture (progenitorbotmount_4325101) as the scrolling layer: a
  pale grey, its caustic lines in the alpha from FLOW_FLOOR up (the streaks; the floor keeps the plume whole). It
  scrolls along each jet on UV set 1 (retail's UV set 2, swapped: the 3.3.5a client scrolls only a batch's first
  layer), streaks running off the tail.
- progenitorbotmount_jet: the jets' glow sprite cut out of the atlas (JET_BOX, the cards' UV set 1 box, which the
  meta's uvStretch maps onto the whole texture), held still on UV set 2 as the mask: a white-hot core at the nozzle
  fading out to nothing at the tail (its alpha), its orange made JET_PALE paler (retail's plume is a pale gold),
  its alpha at most JET_ALPHA (as T_VFX_FIRE03_A's, 139 of 255: the plume stays translucent).
- progenitorbotmount_sparkmask: the still mask of the sparkle cards (section 0, the same setup: the sparkle,
  progenitorbotmount_4325100, scrolling on UV set 1), drawn in their UV set 2 box (SPARK_BOX, every card's the
  same): pale gold, its alpha at most SPARK_ALPHA near the nozzle end, fading out to the tail, to both long edges and
  over the last SPARK_NOZZLE_FADE at the nozzle, clear outside the box, so the sparkle reads as faint motes in the
  plume, never a sheet.

The two masks are the second layer of batches whose combiner is the model's texture combiner combo 1 (Mod: the two
layers multiplied, as the stock waterfalls' scrolling foam under SPELLS\\T_VFX_BORDER, a white mask whose alpha fades
at its edges): stored as meant.

Run from anywhere: writes them into textures/.
"""

from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
JET_BOX = (0.6026, 0.1843, 0.6623, 0.4283)     # u, v, u, v: zereth_overseer.json's split and uvStretch box
JET_SIZE = (64, 128)
JET_ALPHA = 0.55                                # the mask's alpha at most (T_VFX_FIRE03_A's 139 of 255)
JET_PALE = 0.3                                  # its orange made that much paler (retail's plume a pale gold)
SPARK_BOX = (0.08, 0.2, 0.92, 0.8)              # u, v, u, v: the sparkle cards' UV set 2 (v grows to the nozzle)
SPARK_ALPHA = 0.3
SPARK_NOZZLE_FADE = 0.15                         # the nozzle end's fade, a share of the box
SPARK_COLOUR = (255, 232, 176)
FLOW_FLOOR = 0.35                               # the flow's alpha in its gaps
FLOW_GREY = (0.7, 1.0)                          # the flow's brightness, from its gaps to its lines


def main():
    textures = HERE / 'textures'
    with Image.open(textures / 'progenitorbotmount.png') as image:
        atlas = image.convert('RGBA')
    w, h = atlas.size
    sprite = atlas.crop((JET_BOX[0] * w, JET_BOX[1] * h, JET_BOX[2] * w, JET_BOX[3] * h)).resize(JET_SIZE,
                                                                                                  Image.LANCZOS)
    rgba = np.array(sprite).astype(np.float64)
    rgba[..., :3] += (255 - rgba[..., :3]) * JET_PALE
    rgba[..., 3] *= JET_ALPHA / max(rgba[..., 3].max() / 255.0, 1e-6)
    Image.fromarray(np.rint(rgba).astype(np.uint8), 'RGBA').save(textures / 'progenitorbotmount_jet.png')

    with Image.open(textures / 'progenitorbotmount_4325101.png') as image:
        caustic = np.array(image.convert('RGBA')).astype(np.float64)
    lines = np.minimum(caustic[..., 3] / 255.0 / np.percentile(caustic[..., 3] / 255.0, 95), 1.0)
    flow = np.empty(caustic.shape)
    flow[..., :3] = 255 * (FLOW_GREY[0] + (FLOW_GREY[1] - FLOW_GREY[0]) * lines)[..., None]
    flow[..., 3] = 255 * (FLOW_FLOOR + (1 - FLOW_FLOOR) * lines)
    Image.fromarray(np.rint(flow).astype(np.uint8), 'RGBA').save(textures / 'progenitorbotmount_flow.png')


    size = 64
    centres = (np.arange(size) + 0.5) / size
    across = np.clip((centres - SPARK_BOX[0]) / (SPARK_BOX[2] - SPARK_BOX[0]), 0, 1)
    along = np.clip((centres - SPARK_BOX[1]) / (SPARK_BOX[3] - SPARK_BOX[1]), 0, 1)  # 0 at the tail, 1 the nozzle
    nozzle = np.clip((1 - along) / SPARK_NOZZLE_FADE, 0, 1)  # the last stretch fades too: clear at every edge
    alpha = SPARK_ALPHA * np.sin(np.pi * across)[None, :] ** 1.5 * (along ** 1.5 * nozzle)[:, None]
    mask = np.zeros((size, size, 4))
    mask[..., :3] = SPARK_COLOUR
    mask[..., 3] = 255 * alpha
    Image.fromarray(np.rint(mask).astype(np.uint8), 'RGBA').save(textures / 'progenitorbotmount_sparkmask.png')


if __name__ == '__main__':
    main()
