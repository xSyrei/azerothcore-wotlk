#!/usr/bin/env python3
"""The Zereth Overseer's thruster jets, two textures of a two-layer batch (zereth_overseer.json):

- progenitorbotmount_flow: retail's caustic scroll texture (progenitorbotmount_4325101) as a flow multiplied into
  the jets (white, its caustic lines in the alpha from FLOW_FLOOR up): it scrolls along each jet on UV set 1
  (retail's UV set 2, swapped: the 3.3.5a client scrolls only a batch's first layer), streaks running off the tail.
- progenitorbotmount_jet: the jets' glow sprite cut out of the atlas (JET_BOX, the cards' UV set 1 box, which the
  meta's uvStretch maps onto the whole texture), held still on UV set 2 as the mask: a white-hot core at the nozzle
  fading out to nothing at the tail (its alpha), at JET_STRENGTH of its alpha (the cards overlap), its orange made
  JET_PALE paler (retail's plume is a pale gold).

Run from anywhere: writes both into textures/.
"""

from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
JET_BOX = (0.6026, 0.1843, 0.6623, 0.4283)     # u, v, u, v: zereth_overseer.json's split and uvStretch box
JET_SIZE = (64, 128)
JET_STRENGTH = 0.8
JET_PALE = 0.3                                  # its orange made that much paler (retail's plume a pale gold)
FLOW_FLOOR = 0.1


def main():
    textures = HERE / 'textures'
    with Image.open(textures / 'progenitorbotmount.png') as image:
        atlas = image.convert('RGBA')
    w, h = atlas.size
    sprite = atlas.crop((JET_BOX[0] * w, JET_BOX[1] * h, JET_BOX[2] * w, JET_BOX[3] * h)).resize(JET_SIZE,
                                                                                                  Image.LANCZOS)
    rgba = np.array(sprite).astype(np.float64)
    rgba[..., :3] += (255 - rgba[..., :3]) * JET_PALE
    rgba[..., 3] *= JET_STRENGTH
    Image.fromarray(np.rint(rgba).astype(np.uint8), 'RGBA').save(textures / 'progenitorbotmount_jet.png')

    with Image.open(textures / 'progenitorbotmount_4325101.png') as image:
        caustic = np.array(image.convert('RGBA')).astype(np.float64)
    lines = np.minimum(caustic[..., 3] / 255.0 / np.percentile(caustic[..., 3] / 255.0, 95), 1.0)
    flow = np.full(caustic.shape, 255.0)
    flow[..., 3] = 255 * (FLOW_FLOOR + (1 - FLOW_FLOOR) * lines)
    Image.fromarray(np.rint(flow).astype(np.uint8), 'RGBA').save(textures / 'progenitorbotmount_flow.png')


if __name__ == '__main__':
    main()
