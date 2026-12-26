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

Run from anywhere: writes both into textures/.
"""

from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
JET_BOX = (0.6026, 0.1843, 0.6623, 0.4283)     # u, v, u, v: zereth_overseer.json's split and uvStretch box
JET_SIZE = (64, 128)
JET_ALPHA = 0.55                                # the mask's alpha at most (T_VFX_FIRE03_A's 139 of 255)
JET_PALE = 0.3                                  # its orange made that much paler (retail's plume a pale gold)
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


if __name__ == '__main__':
    main()
