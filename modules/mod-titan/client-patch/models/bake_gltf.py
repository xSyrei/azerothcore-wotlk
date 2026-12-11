#!/usr/bin/env python3
"""Pose a skinned wow.export glTF as its Stand has it at one moment and write it as a plain static glTF (no skin, no
bones, no animation): each chosen mesh its own primitive, positions and UVs only, for spun_model (spell_effects.py),
whose models carry no skinning.

Retail grows and twists some effects with their bones (the Glacial Storm's tornado: its funnel a flat ring its bones
scale up). Converted with their bones they drew flat, then nothing, in the 3.3.5 client; spun_model's simple models
(the Fel Storm's, the monk's) draw.

Usage: python3 bake_gltf.py <export.gltf> <out.gltf> <ms into the Stand> <mesh> [<mesh> ...]
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

import creature_gltf_to_m2 as converter


def bake(source, out, at, meshes):
    source, out = Path(source), Path(out)
    # Export reads a folder's one glTF: the source and its buffers alone in a folder of their own.
    with tempfile.TemporaryDirectory() as tmp:
        gltf = json.loads(source.read_text())
        for name in [source.name] + [buffer['uri'] for buffer in gltf['buffers']]:
            shutil.copy(source.parent / name, Path(tmp) / name)
        export = converter.Export(tmp)
    mats = converter.pose(export, (0, 0), at)
    weights = export.weights.astype(np.float64)
    weights[weights.sum(axis=1) == 0, 0] = 1.0
    weights /= weights.sum(axis=1, keepdims=True)
    blend = np.einsum('vk,vkij->vij', weights, mats[export.bone_ids])
    posed = np.einsum('vij,vj->vi', blend[:, :3, :3], export.positions) + blend[:, :3, 3]
    gltf_axes = np.stack([posed[:, 0], posed[:, 2], -posed[:, 1]], axis=1)   # M2 axes back to the glTF's (Y up)

    data = bytearray()
    views, accessors, out_meshes = [], [], []

    def add(array, kind, target=None):
        while len(data) % 4:
            data.append(0)
        views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': array.nbytes,
                      **({'target': target} if target else {})})
        data.extend(array.tobytes())
        accessor = {'bufferView': len(views) - 1, 'componentType': 5125 if kind == 'SCALAR' else 5126,
                    'count': len(array), 'type': kind}
        if kind == 'VEC3':
            accessor['min'], accessor['max'] = array.min(axis=0).tolist(), array.max(axis=0).tolist()
        accessors.append(accessor)
        return len(accessors) - 1

    for mesh in meshes:
        _, indices = export.meshes[mesh]
        used = np.unique(indices)
        local = np.searchsorted(used, indices).astype(np.uint32)
        position = add(gltf_axes[used].astype(np.float32), 'VEC3', 34962)
        uv = add(export.uv0[used].astype(np.float32), 'VEC2', 34962)
        index = add(local, 'SCALAR', 34963)
        out_meshes.append({'name': export.meshes[mesh][0], 'primitives': [
            {'attributes': {'POSITION': position, 'TEXCOORD_0': uv}, 'indices': index}]})
    out.with_suffix('.bin').write_bytes(bytes(data))
    out.write_text(json.dumps({
        'asset': {'version': '2.0', 'generator': 'bake_gltf.py'},
        'buffers': [{'uri': out.with_suffix('.bin').name, 'byteLength': len(data)}],
        'bufferViews': views, 'accessors': accessors, 'meshes': out_meshes,
        'nodes': [{'mesh': i} for i in range(len(out_meshes))], 'scenes': [{'nodes': list(range(len(out_meshes)))}],
        'scene': 0}, indent=1) + '\n')
    print(f'Wrote {out}: {len(out_meshes)} meshes, posed {at} ms into the Stand')


if __name__ == '__main__':
    bake(sys.argv[1], sys.argv[2], float(sys.argv[3]), [int(m) for m in sys.argv[4:]])
