#!/usr/bin/env python3
"""Add a retail armor set's "collections" model (wow.export glTF) to a converted HD character model as geosets.

Retail draws an armor set's skinned pieces (a chest's plates, pants' flaps, gloves' gauntlets, boots' cuffs) as a
model of their own on the character's skeleton, its pieces switched on by the worn items. The 3.3.5a client has no
such model: here its meshes go into the character's own model (models/characters_hd/, character_gltf_to_m2.py's
output, kept as built), each piece once per colour on a geoset of its own (patch_items.py's progenitor displays turn
them on: GEOSETS, VALUE_FIRST + the colour), drawn with that colour's texture (a path in the model).

The pieces' joints are the character's (the same retail skeleton): each is matched to the character's bone at its
pivot. Several bones can share a pivot (an elbow and its twist): among those, the one under the joint's matched
parent whose subtree also holds the joint's children's matches; a leaf twist then takes one not taken yet, in order.

Usage (a check): python3 collection_armor.py <character .m2> <collection glTF folder>
"""

import struct
import sys
from pathlib import Path

import numpy as np

from creature_gltf_to_m2 import BONES_PER_SECTION, Export, NONE16

BONE_SIZE = 88
VERTEX_SIZE = 48
# Header offsets of the M2 arrays touched (count, offset)
VERTICES, TEXTURES, MATERIALS, COMBOS, TEXTURE_LOOKUP = 0x3C, 0x50, 0x70, 0x78, 0x80
BONES, TRANSPARENCY_LOOKUP, TRANSFORM_LOOKUP, UV_LOOKUP = 0x2C, 0x90, 0x98, 0x88
CUT_OUT = (0x4, 1)                                      # two-sided, alpha tested
# A collections mesh (wow.export's name, its number dropped) -> the 3.3.5a geoset group the client sets from the item:
# pants [0] (11xx), boots [0] (5xx), gloves [0] (4xx). Its geoset: group x 100 + 1 + VALUE_FIRST + colour (the items'
# geoset group values never pass 5). The chest's plates (Torso) go with the gloves: the client set nothing from a
# chest's geosetGroup[1] (10xx), and they never showed there.
GEOSETS = {'Torso': 4, 'Pants': 11, 'Boots': 5, 'Gloves': 4, 'HandAttach': 4}
VALUE_FIRST = 60
# Pieces moved down the body, by this share of their own height, keeping their gap over its surface: the chest's
# plate sat at the collar, over the neck, while the vest's painting has its place lower, between collarbone and chest.
LOWERED = {'Torso': 0.55}
# And made larger (across and up, about its middle once lowered): the plate was small for the vest, Syrei's sketch
# had it reaching out under the collar's points and down the chest.
GROWN = {'Torso': 1.35}


def geoset_of(piece, colour):
    return GEOSETS[piece] * 100 + 1 + VALUE_FIRST + colour


def read_array(data, at):
    return struct.unpack_from('<2I', data, at)


def character_bones(m2):
    count, offset = read_array(m2, BONES)
    pivots, parents = np.zeros((count, 3)), []
    for i in range(count):
        at = offset + i * BONE_SIZE
        parents.append(struct.unpack_from('<h', m2, at + 8)[0])
        pivots[i] = struct.unpack_from('<3f', m2, at + 76)
    return pivots, parents


def match_bones(export, pivots, parents, tolerance=1e-3):
    """The character's bone for each of the export's joints."""
    def ancestors(bone):
        seen = []
        while bone >= 0:
            seen.append(bone)
            bone = parents[bone]
        return seen

    candidates = [list(np.flatnonzero(np.linalg.norm(pivots - p, axis=1) < tolerance)) for p in export.pivots]
    for joint, found in enumerate(candidates):
        if not found:                                   # (none at its pivot: the nearest)
            candidates[joint] = [int(np.linalg.norm(pivots - export.pivots[joint], axis=1).argmin())]
    children = [[c for c, p in enumerate(export.parents) if p == j] for j in range(len(export.parents))]

    def subtree(joint):
        out = []
        for child in children[joint]:
            out += [child] + subtree(child)
        return out

    mapping = [None] * len(export.names)
    # Joints with children first (their children decide among shared pivots), then the leaves, in order.
    order = sorted(range(len(mapping)), key=lambda j: (not children[j], j))
    used = set()
    for joint in order:
        above = export.parents[joint]
        parent_bone = mapping[above] if above >= 0 else None

        def score(bone):
            under = parent_bone is None or (parent_bone in ancestors(bone) and bone != parent_bone)
            support = sum(any(bone in ancestors(c) for c in candidates[d]) for d in subtree(joint))
            return (under, support, bone not in used, -bone)
        best = max(candidates[joint], key=score)
        mapping[joint] = int(best)
        used.add(int(best))
    return mapping


class Blob:
    def __init__(self, data):
        self.data = bytearray(data)

    def add(self, payload, count):
        while len(self.data) % 16:
            self.data.append(0)
        offset = len(self.data)
        self.data += payload
        return count, offset


def body_points(m2, skin):
    """The character's body (geoset 0) vertex positions."""
    count, offset = read_array(m2, VERTICES)
    positions = np.frombuffer(m2, '<f4', count * VERTEX_SIZE // 4, offset).reshape(count, VERTEX_SIZE // 4)[:, :3]
    lookup = np.frombuffer(skin, '<u2', *struct.unpack_from('<I', skin, 4), struct.unpack_from('<I', skin, 8)[0])
    count, offset = struct.unpack_from('<2I', skin, 0x1C)
    body = set()
    for i in range(count):
        section = struct.unpack_from('<10H', skin, offset + i * 48)
        if section[0] == 0:
            body.update(lookup[section[2]:section[2] + section[3]].tolist())
    return positions[sorted(body)]


CLEARANCE = 0.006                                       # how far a lowered piece stays in front of the body
DEPTH = 0.08                                            # how far from a piece's point (forward, back) the body is


def lower_onto_body(points, body, share, grow=1.0, reach=0.03, surface=0.012):
    """points moved down by share of their height and grown by grow about their middle (across and up), each
    keeping its gap in front of the body's surface (the body's frontmost point near it across and up), then pushed
    out to CLEARANCE in front of the surface right behind it (within surface across and up) where it was under it:
    half the chest's plate was inside the chest, the body showing through it."""
    def front(at, radius):                          # (not a jaw or snout ahead of it: the surface near it)
        near = (np.linalg.norm(body[:, 1:] - at[1:], axis=1) < radius) & (np.abs(body[:, 0] - at[0]) < DEPTH)
        return body[near, 0].max() if near.any() else None
    drop = share * (points[:, 2].max() - points[:, 2].min())
    middle = (points.min(axis=0) + points.max(axis=0)) / 2 - np.array([0.0, 0.0, drop])
    out = points.copy()
    for i, p in enumerate(points):
        lowered = p - np.array([0.0, 0.0, drop])
        lowered[1:] = middle[1:] + (lowered[1:] - middle[1:]) * grow
        was, now = front(p, reach), front(lowered, reach)
        out[i] = lowered + (np.array([now - was, 0.0, 0.0]) if was is not None and now is not None else 0.0)
        for _ in range(4):                          # (pushed out, more of the surface can come within DEPTH)
            behind = front(out[i], surface)
            if behind is None or out[i][0] >= behind + CLEARANCE:
                break
            out[i][0] = behind + CLEARANCE
    return out


def add_collection(m2, skin, export_dir, textures):
    """m2, skin: the character's files (bytes). textures: each colour's texture path (the client's). The new files."""
    export = Export(export_dir)
    pivots, parents = character_bones(m2)
    bone_of = np.array(match_bones(export, pivots, parents))
    m2 = Blob(m2)
    vcount, voffset = read_array(m2.data, VERTICES)
    old_vertices = bytes(m2.data[voffset:voffset + vcount * VERTEX_SIZE])

    # The pieces' vertices (each used once, in mesh order) after the character's.
    pieces = []                                        # (piece name, triangles as new vertex indices)
    used = np.unique(np.concatenate([idx for _, idx in export.meshes]))
    remap = np.full(len(export.positions), -1, np.int64)
    remap[used] = np.arange(len(used))
    prefix = export.gltf['nodes'][0]['name'] + '_'
    names = [n['name'].removeprefix(prefix) for n in export.gltf['nodes'] if 'mesh' in n]
    for name, (_, idx) in zip(names, export.meshes):
        piece = name.rstrip('0123456789')
        if piece in GEOSETS:
            pieces.append((piece, remap[idx].reshape(-1, 3)))
            if piece in LOWERED:
                moved = np.unique(idx)
                export.positions[moved] = lower_onto_body(export.positions[moved], body_points(bytes(m2.data), skin),
                                                          LOWERED[piece], GROWN.get(piece, 1.0))
    weights = export.weights[used].copy()
    weights[weights.sum(axis=1) == 0, 0] = 255
    fix = weights.sum(axis=1) != 255
    weights[fix, np.argmax(weights[fix], axis=1)] += 255 - weights[fix].sum(axis=1)
    bones = bone_of[export.bone_ids[used]]
    bones[weights == 0] = 0
    new_vertices = b''.join(struct.pack('<3f4B4B3f2f2f', *export.positions[v], *weights[i], *bones[i],
                                        *export.normals[v], *export.uv0[v], *export.uv1[v])
                            for i, v in enumerate(used))
    struct.pack_into('<2I', m2.data, VERTICES, *m2.add(old_vertices + new_vertices, vcount + len(used)))

    # Textures (type 0, the path in the model), a material, lookups.
    tcount, toffset = read_array(m2.data, TEXTURES)
    texture_data = bytes(m2.data[toffset:toffset + tcount * 16])
    for path in textures:
        name_ref = m2.add(path.encode() + b'\0', len(path) + 1)
        texture_data += struct.pack('<II2I', 0, 0, *name_ref)
    struct.pack_into('<2I', m2.data, TEXTURES, *m2.add(texture_data, tcount + len(textures)))
    lcount, loffset = read_array(m2.data, TEXTURE_LOOKUP)
    lookup = list(struct.unpack_from(f'<{lcount}H', m2.data, loffset)) + list(range(tcount, tcount + len(textures)))
    struct.pack_into('<2I', m2.data, TEXTURE_LOOKUP, *m2.add(struct.pack(f'<{len(lookup)}H', *lookup), len(lookup)))
    first_lookup = lcount
    mcount, moffset = read_array(m2.data, MATERIALS)
    materials = bytes(m2.data[moffset:moffset + mcount * 4]) + struct.pack('<HH', *CUT_OUT)
    struct.pack_into('<2I', m2.data, MATERIALS, *m2.add(materials, mcount + 1))
    material = mcount
    # A unit with no texture transform and full weight: the character's own first entries are those (a lookup of
    # NONE16, a weight of 0), else one is added.
    fcount, foffset = read_array(m2.data, TRANSFORM_LOOKUP)
    transforms = list(struct.unpack_from(f'<{fcount}H', m2.data, foffset))
    if NONE16 in transforms:
        transform_at = transforms.index(NONE16)
    else:
        transform_at = len(transforms)
        transforms.append(NONE16)
        struct.pack_into('<2I', m2.data, TRANSFORM_LOOKUP,
                         *m2.add(struct.pack(f'<{len(transforms)}H', *transforms), len(transforms)))
    wcount, woffset = read_array(m2.data, TRANSPARENCY_LOOKUP)
    weights_lookup = list(struct.unpack_from(f'<{wcount}H', m2.data, woffset))
    weight_at = weights_lookup.index(0) if 0 in weights_lookup else None
    if weight_at is None:
        raise ValueError('the character has no full-weight transparency entry')
    ucount, uoffset = read_array(m2.data, UV_LOOKUP)
    uv_at = list(struct.unpack_from(f'<{ucount}h', m2.data, uoffset)).index(0)

    # Skin: every piece once per colour, split so no part uses more than BONES_PER_SECTION bones.
    ccount, coffset = read_array(m2.data, COMBOS)
    combos = list(struct.unpack_from(f'<{ccount}H', m2.data, coffset))
    header = struct.unpack_from('<4s2I2I2I2I2II', skin)
    (lk_n, lk_o), (tr_n, tr_o), (pr_n, pr_o), (sm_n, sm_o), (bt_n, bt_o) = [header[i:i + 2] for i in range(1, 11, 2)]
    skin_vertices = list(struct.unpack_from(f'<{lk_n}H', skin, lk_o))
    skin_indices = list(struct.unpack_from(f'<{tr_n}H', skin, tr_o))
    skin_props = bytearray(skin[pr_o:pr_o + pr_n * 4])
    sections = bytearray(skin[sm_o:sm_o + sm_n * 48])
    batches = bytearray(skin[bt_o:bt_o + bt_n * 24])
    section_count, batch_count = sm_n, bt_n
    new_weights = weights
    for colour in range(len(textures)):
        for piece, tris in pieces:
            parts, current, palette = [], [], set()
            for tri in tris:
                need = {int(b) for v in tri for b, w in zip(bones[v], new_weights[v]) if w}
                if len(palette | need) > BONES_PER_SECTION:
                    parts.append((current, sorted(palette)))
                    current, palette = [], set()
                current.append(tri)
                palette |= need
            if current:
                parts.append((current, sorted(palette)))
            for part, palette in parts:
                local = {b: i for i, b in enumerate(palette)}
                order = sorted({int(v) for tri in part for v in tri})
                vstart = len(skin_vertices)
                at = {v: vstart + i for i, v in enumerate(order)}
                skin_vertices += [vcount + v for v in order]
                for v in order:
                    skin_props += bytes(local[int(b)] if w else 0 for b, w in zip(bones[v], new_weights[v]))
                istart = len(skin_indices)
                skin_indices += [at[int(v)] for tri in part for v in tri]
                pts = export.positions[used[order]]
                center = pts.mean(axis=0)
                influence = max(int((new_weights[v] > 0).sum()) for v in order)
                if max(istart, vstart + len(order)) > 0xFFFF:
                    raise OverflowError('the skin has no room left under its 16 bit section starts')
                sections += struct.pack('<10H3f3ff', geoset_of(piece, colour), 0, vstart, len(order), istart,
                                        len(part) * 3, len(palette), len(combos), influence, palette[0],
                                        *center, *center, float(np.linalg.norm(pts - center, axis=1).max()))
                combos += palette
                batches += struct.pack('<Bb11H', 16, 0, 0, section_count, section_count, NONE16, material, 0, 1,
                                       first_lookup + colour, uv_at, weight_at, transform_at)
                section_count += 1
                batch_count += 1
    if len(skin_vertices) > 0xFFFF or len(skin_indices) > 0xFFFF:
        raise ValueError(f'{len(skin_vertices)} skin vertices / {len(skin_indices)} indices: over 65535')
    struct.pack_into('<2I', m2.data, COMBOS, *m2.add(struct.pack(f'<{len(combos)}H', *combos), len(combos)))

    out = Blob(bytes(48))
    refs = [out.add(struct.pack(f'<{len(skin_vertices)}H', *skin_vertices), len(skin_vertices)),
            out.add(struct.pack(f'<{len(skin_indices)}H', *skin_indices), len(skin_indices)),
            out.add(bytes(skin_props), len(skin_props) // 4),
            out.add(bytes(sections), section_count),
            out.add(bytes(batches), batch_count)]
    out.data[:48] = struct.pack('<4s2I2I2I2I2II', b'SKIN', *[x for r in refs for x in r], header[11])
    return bytes(m2.data), bytes(out.data)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    m2 = Path(sys.argv[1]).read_bytes()
    export = Export(sys.argv[2])
    pivots, parents = character_bones(m2)
    for name, bone in zip(export.names, match_bones(export, pivots, parents)):
        print(f'{name:28} -> {bone}')


if __name__ == '__main__':
    main()
