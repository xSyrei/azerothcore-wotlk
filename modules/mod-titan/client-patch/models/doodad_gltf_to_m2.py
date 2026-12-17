#!/usr/bin/env python3
"""Convert a static glTF doodad with several textures (a tree: bark, canopy, leaf cards) to a WoW 3.3.5a M2
(version 264), to replace a Blizzard doodad at its own path.

Every primitive becomes a submesh with one texture unit: its material's base color texture, lit; an alpha-mask
material (leaves) is drawn alpha-keyed and two-sided. The mesh sits on one still bone with one Stand (any bone
animation of the glTF, a tree's sway, is left out). Collision is not made from the mesh: the doodad keeps the
original's (its trunk), passed as a dict of 'tris', 'verts', 'normals' and 'box' (see extract_collision), so the
player still bumps into the trunk where they did, and not into every leaf.

Positions are converted from glTF's Y up to the M2's Z up (glTF (x, y, z) = M2 (X, Z, -Y), as wow.export writes
them); UVs are kept as they are (a glTF's V runs down, as the M2's).

Textures are resized to the nearest power of two each way, at most max_texture pixels (DXT1/DXT5 BLPs with full
mipmaps).
"""

import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

import blp
from wowexport_to_m2 import Blob, empty_track, track

M2_VERSION = 264
NONE16 = 0xFFFF
SEQUENCE_IN_MODEL = 0x20
TEXTURE_WRAP_XY = 0x3
MATERIAL_TWO_SIDED = 0x4
BLEND_OPAQUE, BLEND_ALPHA_KEY = 0, 1
COMPONENTS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
DTYPES = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def _accessor(gltf, buffers, index):
    acc = gltf['accessors'][index]
    view = gltf['bufferViews'][acc['bufferView']]
    width = COMPONENTS[acc['type']]
    dtype = np.dtype(DTYPES[acc['componentType']])
    start = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
    stride = view.get('byteStride', 0) or dtype.itemsize * width
    data = buffers[view['buffer']]
    if stride == dtype.itemsize * width:
        out = np.frombuffer(data, dtype, acc['count'] * width, start)
    else:
        out = np.stack([np.frombuffer(data, dtype, width, start + i * stride) for i in range(acc['count'])])
    return out.reshape(acc['count'], width) if width > 1 else out


def extract_collision(m2_bytes):
    """The collision of a 3.3.5a M2 (its triangles, vertices, normals and collision box) as plain lists."""
    d = m2_bytes
    if d[:4] != b'MD20':
        raise ValueError('not an M2')
    box = struct.unpack_from('<7f', d, 0xBC)        # collision box (min, max) and radius, after the bounding box

    def array(offset, fmt, size):
        count, start = struct.unpack_from('<2I', d, offset)
        return [list(struct.unpack_from('<' + fmt, d, start + i * size)) for i in range(count)]
    tris = [t[0] for t in array(0xD8, 'H', 2)]
    verts = array(0xE0, '3f', 12)
    normals = array(0xE8, '3f', 12)
    return {'tris': tris, 'verts': verts, 'normals': normals, 'box': list(box)}


def _tuck_roots(positions, added, collision, base=1.0, top=6.0):
    """Draws the geometry added to the original (a node not named *_Geoset*: new roots) in towards the trunk near
    the ground, so it reaches no farther than the original tree did: as far as its collision goes on the ground
    (the roots' own). The original's geoset is left as it is. Below base yards (model Z) each new vertex's
    distance from the trunk axis beyond pivot is scaled down by one factor, easing back to its true place by top
    yards. Edits positions in place."""
    ground = [v for v in collision['verts'] if v[2] < 2]
    if not ground or not added.any():
        return
    reach = max(math.hypot(v[0], v[1]) for v in ground)
    pivot = 0.4 * reach
    new = positions[added]
    r = np.hypot(new[:, 0], new[:, 1])
    low = new[:, 2] < base
    if not low.any() or r[low].max() <= reach:
        return
    scale = (reach - pivot) / (r[low].max() - pivot)
    t = np.clip((new[:, 2] - base) / (top - base), 0, 1)
    f = scale + (1 - scale) * t * t * (3 - 2 * t)
    far = r > pivot
    k = np.ones_like(r)
    k[far] = (pivot + (r[far] - pivot) * f[far]) / r[far]
    new[:, 0] *= k
    new[:, 1] *= k
    positions[added] = new


def convert(gltf_path, client_dir, name, out_dir, collision, max_texture=1024, texture_dir=None):
    """Writes <out_dir>/<name>.m2, <name>00.skin and its textures (named as their PNGs, at texture_dir in the client,
    client_dir\\HD by default: models sharing a texture share the file). Returns [(client path, bytes)] of every
    file."""
    texture_dir = texture_dir or f'{client_dir}\\HD'
    gltf_path, out_dir = Path(gltf_path), Path(out_dir)
    gltf = json.loads(gltf_path.read_text())
    buffers = [(gltf_path.parent / b['uri']).read_bytes() for b in gltf['buffers']]

    # Each node's mesh (no transforms expected beyond the identity: wow.export's doodads have none).
    positions, normals, uvs, sections, indices = [], [], [], [], []
    section_materials, added = [], []
    vertex_total = 0
    for node in gltf['nodes']:
        if 'mesh' not in node:
            continue
        if any(k in node for k in ('matrix', 'rotation', 'scale')) or any(node.get('translation', [0, 0, 0])):
            raise ValueError(f'{gltf_path.name}: node {node.get("name")} is transformed; expected model space')
        for primitive in gltf['meshes'][node['mesh']]['primitives']:
            attrs = primitive['attributes']
            pos = _accessor(gltf, buffers, attrs['POSITION']).astype(np.float64)
            nrm = _accessor(gltf, buffers, attrs['NORMAL']).astype(np.float64)
            uv = _accessor(gltf, buffers, attrs['TEXCOORD_0']).astype(np.float64)
            idx = _accessor(gltf, buffers, primitive['indices']).astype(np.int64)
            positions.append(np.stack([pos[:, 0], -pos[:, 2], pos[:, 1]], axis=1))
            normals.append(np.stack([nrm[:, 0], -nrm[:, 2], nrm[:, 1]], axis=1))
            uvs.append(uv)
            sections.append((vertex_total, len(pos), len(indices), len(idx)))
            indices.extend((idx + vertex_total).tolist())
            section_materials.append(primitive['material'])
            added.append(np.full(len(pos), '_Geoset' not in node.get('name', '')))
            vertex_total += len(pos)
    positions = np.concatenate(positions)
    normals = np.concatenate(normals)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    uvs = np.concatenate(uvs)
    _tuck_roots(positions, np.concatenate(added), collision)
    if vertex_total > 0xFFFF:
        raise ValueError(f'{gltf_path.name}: {vertex_total} vertices, a skin holds at most 65535')

    # Textures (one per material image) and materials (render flags, blend mode).
    files = []
    texture_paths, texture_of_image, cut_out = [], {}, {}
    materials, unit_specs = [], []
    for material_index in section_materials:
        material = gltf['materials'][material_index]
        image_index = gltf['textures'][material['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
        if image_index not in texture_of_image:
            uri = gltf['images'][image_index]['uri']
            with Image.open(gltf_path.parent / uri) as image:
                image = image.convert('RGBA')
                cut_out[image_index] = image.getchannel('A').getextrema()[0] < 128
                # The nearest power of two each way (the client's textures must be), at most max_texture.
                size = tuple(min(max_texture, 1 << max(2, round(math.log2(side)))) for side in image.size)
                if size != image.size:
                    image = blp.resize_straight(image, size)
                data = blp.encode_dxt(image)
            client_path = f'{texture_dir}\\{Path(uri).stem}.blp'
            texture_of_image[image_index] = len(texture_paths)
            texture_paths.append(client_path)
            files.append((client_path, data))
        # MASK, or no alpha mode given (wow.export writes none) on a texture with see-through texels: leaf cards.
        masked = material.get('alphaMode', 'MASK' if cut_out[image_index] else 'OPAQUE') == 'MASK'
        materials.append((MATERIAL_TWO_SIDED if masked or material.get('doubleSided') else 0,
                          BLEND_ALPHA_KEY if masked else BLEND_OPAQUE))
        unit_specs.append((masked, texture_of_image[image_index]))

    lo, hi = positions.min(axis=0), positions.max(axis=0)
    radius = float(np.linalg.norm(positions, axis=1).max())

    blob = Blob(0x130)
    name_ref = blob.add(name.encode() + b'\0', len(name) + 1)
    sequence = struct.pack('<HHIfIhHIII6ffhH', 0, 0, 3000, 0.0, SEQUENCE_IN_MODEL, 0x7FFF, 0, 0, 0, 150,
                           *lo, *hi, radius, -1, 0)
    sequences = blob.add(sequence, 1)
    sequence_lookup = blob.array('H', [0])
    bone = struct.pack('<iIhHHH', -1, 0, -1, 0, 0, 0) + empty_track() * 3 + struct.pack('<3f', 0, 0, 0)
    bones = blob.add(bone, 1)
    vertex_data = b''.join(struct.pack('<3f4B4B3f2f2f', *p, 255, 0, 0, 0, 0, 0, 0, 0, *n, *uv, 0.0, 0.0)
                           for p, n, uv in zip(positions.tolist(), normals.tolist(), uvs.tolist()))
    vertices = blob.add(vertex_data, vertex_total)
    texture_data = b''
    for path in texture_paths:
        ref = blob.add(path.encode() + b'\0', len(path) + 1)
        texture_data += struct.pack('<II2I', 0, TEXTURE_WRAP_XY, *ref)
    textures = blob.add(texture_data, len(texture_paths))
    weights = blob.add(track(blob, 0, [([0], [0x7FFF])], 'h'), 1)
    replaceable_lookup = blob.array('h', [-1])
    materials_ref = blob.array('HH', materials)
    bone_lookup = blob.array('H', [0])
    texture_lookup = blob.array('H', list(range(len(texture_paths))))
    texture_unit_lookup = blob.array('H', [0])
    transparency_lookup = blob.array('H', [0])
    transform_lookup = blob.array('H', [NONE16])
    collision_tris = blob.array('H', collision['tris'])
    collision_verts = blob.array('3f', [tuple(v) for v in collision['verts']])
    collision_normals = blob.array('3f', [tuple(n) for n in collision['normals']])

    header = struct.pack('<4sI', b'MD20', M2_VERSION)
    header += struct.pack('<2I', *name_ref) + struct.pack('<I', 0)          # name, global flags
    header += struct.pack('<2I', 0, 0)                                      # global sequences
    header += struct.pack('<2I', *sequences) + struct.pack('<2I', *sequence_lookup)
    header += struct.pack('<2I', *bones) + struct.pack('<2I', 0, 0)         # bones, key bone lookup
    header += struct.pack('<2I', *vertices) + struct.pack('<I', 1)          # vertices, skin profiles
    header += struct.pack('<2I', 0, 0) + struct.pack('<2I', *textures)      # colors, textures
    header += struct.pack('<2I', *weights) + struct.pack('<2I', 0, 0)       # weights, texture transforms
    header += struct.pack('<2I', *replaceable_lookup) + struct.pack('<2I', *materials_ref)
    header += struct.pack('<2I', *bone_lookup) + struct.pack('<2I', *texture_lookup)
    header += struct.pack('<2I', *texture_unit_lookup) + struct.pack('<2I', *transparency_lookup)
    header += struct.pack('<2I', *transform_lookup)
    header += struct.pack('<6ff', *lo, *hi, radius) + struct.pack('<7f', *collision['box'])
    header += struct.pack('<2I', *collision_tris) + struct.pack('<2I', *collision_verts)
    header += struct.pack('<2I', *collision_normals)
    header += struct.pack('<2I', 0, 0) * 2                                  # attachments + lookup
    header += struct.pack('<2I', 0, 0) * 2                                  # events, lights
    header += struct.pack('<2I', 0, 0) * 2                                  # cameras + lookup
    header += struct.pack('<2I', 0, 0) * 2                                  # ribbons, particles
    assert len(header) == 0x130
    blob.data[:0x130] = header
    m2 = bytes(blob.data)

    # Skin profile: opaque units first, then the alpha-keyed leaves.
    skin = Blob(48)
    lookup = skin.array('H', list(range(vertex_total)))
    tris = skin.array('H', indices)
    props = skin.add(b'\0\0\0\0' * vertex_total, vertex_total)
    section_data = b''
    for vstart, vcount, istart, icount in sections:
        if istart > 0xFFFF:
            raise ValueError(f'{gltf_path.name}: a submesh starts past index 65535')
        part = positions[vstart:vstart + vcount]
        center = part.mean(axis=0)
        sort_radius = float(np.linalg.norm(part - center, axis=1).max())
        section_data += struct.pack('<10H3f3ff', 0, 0, vstart, vcount, istart, icount, 1, 0, 1, 0,
                                    *center, *center, sort_radius)
    sections_ref = skin.add(section_data, len(sections))
    order = sorted(range(len(sections)), key=lambda i: unit_specs[i][0])
    batch_data = b''
    for i in order:
        batch_data += struct.pack('<Bb11H', 16, 0, 0, i, i, NONE16, i, 0, 1, unit_specs[i][1], 0, 0, 0)
    batches_ref = skin.add(batch_data, len(order))
    skin_header = struct.pack('<4s2I2I2I2I2II', b'SKIN', *lookup, *tris, *props, *sections_ref, *batches_ref, 21)
    assert len(skin_header) == 48
    skin.data[:48] = skin_header

    files[:0] = [(f'{client_dir}\\{name}.m2', m2), (f'{client_dir}\\{name}00.skin', bytes(skin.data))]
    out_dir.mkdir(parents=True, exist_ok=True)
    for path, data in files:
        (out_dir / path.split('\\')[-1]).write_bytes(data)
    print(f'{name}: {vertex_total} vertices, {len(indices) // 3} triangles, {len(sections)} submeshes, '
          f'{len(texture_paths)} textures, {len(collision["tris"]) // 3} collision triangles')
    return files

