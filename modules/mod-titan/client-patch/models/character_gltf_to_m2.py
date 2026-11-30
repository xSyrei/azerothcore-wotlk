#!/usr/bin/env python3
"""Turn a retail HD character model (wow.export glTF) into a 3.3.5a player model (M2 version 264) and its textures.

Retail lays a character's body texture out at 2048 x 1024: the left half is the 3.3.5a square layout squeezed to
half its width (arms, hands; torso, legs, feet: the same regions, CharComponentTextureSections), the head has the
right half to itself. The 3.3.5a client paints skin, underwear and armor into its own 256 x 256 layout, so the
body's vertices move there (u doubles): old armor textures land where they always did. The head (face, ears, neck)
keeps a texture of its own, the right half at 1024 x 1024, named in the model: painted into the 3.3.5a face regions
it showed the race's old face textures over the new head (in game), and had 128 x 96 texels.

Geosets: wow.export names a mesh by its geoset group and number (Gloves1, Ears2). Each goes to the 3.3.5a geoset
the client turns on for it (GEOSETS); retail-only groups that are always on for a bare character (feet, torso,
hands, head, neck) join the body (0). A mesh wanted as several geosets is copied once per geoset (the client
crashed on submeshes sharing their triangles). The hair is one mesh on HAIR_GEOSET: patch_characters.py points the
race's every hair style there (CharHairGeosets.dbc) until the exports hold each style's own.

The body keeps the race's own skins (CharSections: they paint the same regions, so skin color still shows on it)
and NPCs their baked skins. Textures written (Character\\<Race>\\<Gender>\\HD\\, named in the model itself): the
head, the hair (hair and eyebrows), the eyes and their reflection. Until the exports hold every customization, the
head and hair are the exported look whatever the choices.

Sequences: every animation Blizzard's 3.3.5a model of a character has (the reference model: its flags too), from
the retail ones with the same id and their variations. Attachments and cameras: the reference model's, each moved
with the joint it hangs from (the old and retail skeletons matched by joint, sized by the head's height).

Usage: python3 character_gltf_to_m2.py <glTF export dir> <reference 3.3.5a character .m2> <race> <gender> <out dir>
"""

import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import blp
from creature_gltf_to_m2 import Export, convert
from retarget_character import KEY_BONES, Model

HEAD_SIZE = 1024                                        # the 3.3.5a client crashes on textures over 1024

BODY, HEAD, HAIR, EYES, REFLECT = 'body', 'head', 'hair', 'eyes', 'reflect'
HAIR_GEOSET = 2                                         # the exported hair's geoset: every style's (patch_characters)
# wow.export mesh name -> (3.3.5a geoset ids, texture). None: left out. Hair<N>: HAIR_GEOSET.
# Until the exports hold every geoset of a group, a bare piece also stands in for the armor ones the client may
# turn on instead (gloves 402-404, boots 502-505, robes 1302-1303): else an item with its own geoset leaves a hole.
# GeosetN (numbered by position, not id) is the body, or a flat 4-vertex quad over the whole texture: left out.
GEOSETS = {
    'Gloves1': ([401, 402, 403, 404], BODY),            # forearms
    'Boots1': ([501, 502, 503, 504, 505], BODY),        # shins
    'Ears1': ([701], HEAD),                             # the stub under a helm
    'Ears2': ([702], HEAD),                             # the ears
    'Trousers1': ([1301, 1302, 1303], BODY),            # thighs
    'Belt1': ([0], BODY),
    'Feet1': ([0], BODY),
    'Torso1': ([0], BODY),
    'HandAttach1': ([0], BODY),
    'HeadSwap1': ([0], HEAD),                           # the neck, joining the body to the head
    'HeadSwap2': ([0], HEAD),                           # the head
    'Eyes1': ([0], EYES),
    'Eyebrows1': ([0], HAIR),
    'EyeGlowB1': None,                                  # the eyes' reflection (environment mapped, added):
                                                        # a blown-out white spot in the 3.3.5a client
}
TEXTURE_ORDER = [BODY, HEAD, HAIR, EYES, REFLECT]
MATERIALS = {                                           # (render flags, blending mode)
    BODY: (0, 0),                                       # opaque
    HEAD: (0, 0),
    HAIR: (0x4, 1),                                     # two-sided, alpha tested
    EYES: (0, 0),
    REFLECT: (0x1, 4),                                  # unlit, added
}
# Old joints (key bones, and the hands and elbows found from the fingers) -> the retail joint of the same name.
ANCHORS = ['Root', 'SpineLow', 'Waist', 'ShoulderL', 'ShoulderR', 'ArmL', 'ArmR', 'Head', 'Jaw', '_Breath',
           '_Name', '_NameMount']


# Keys a straight line between the ones kept reproduces this closely are dropped (retail samples every bone at
# 30 frames a second): yards for movement and scale, quaternion components for rotation.
TOLERANCE = {'translation': 0.003, 'rotation': 0.008, 'scale': 0.004}


def thin(times, values, tolerance):
    """The keys to keep (indices): Ramer-Douglas-Peucker on the track, linear between kept keys."""
    if len(times) <= 2:
        return np.arange(len(times))
    keep = np.zeros(len(times), bool)
    keep[[0, -1]] = True
    stack = [(0, len(times) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        f = ((times[a + 1:b] - times[a]) / max(times[b] - times[a], 1))[:, None]
        line = values[a] * (1 - f) + values[b] * f
        error = np.abs(values[a + 1:b] - line).max(axis=1)
        worst = int(error.argmax())
        if error[worst] > tolerance:
            middle = a + 1 + worst
            keep[middle] = True
            stack += [(a, middle), (middle, b)]
    if np.abs(values - values[0]).max() <= tolerance:    # still: one key
        return np.array([0])
    return np.flatnonzero(keep)


def thin_animations(export, used):
    for key in used:
        _, channels = export.animations[key]
        for track, (times, values) in channels.items():
            values = np.asarray(values)
            if track[1] == 'rotation':                  # one hemisphere, so neighbours compare
                values = values.copy()
                for i in range(1, len(values)):
                    if np.dot(values[i], values[i - 1]) < 0:
                        values[i] = -values[i]
            kept = thin(times, values, TOLERANCE[track[1]])
            channels[track] = (times[kept], values[kept])
        # A track at rest the whole animation (no movement, no turn, scale 1) is the same as none
        rest = {'translation': np.zeros(3), 'rotation': np.array([0.0, 0.0, 0.0, 1.0]), 'scale': np.ones(3)}
        for track in [t for t, (_, v) in channels.items()
                      if np.abs(np.abs(np.asarray(v)) - np.abs(rest[t[1]])).max() <= TOLERANCE[t[1]]]:
            del channels[track]



def mesh_names(export):
    prefix = export.gltf['nodes'][0]['name'] + '_'
    return [node['name'].removeprefix(prefix) for node in export.gltf['nodes'] if 'mesh' in node]


def move_uvs(uv, role):
    """Retail body texture coordinates -> the 3.3.5a body layout (the left half's u doubled), or the head's own
    texture (the right half)."""
    out = uv.copy()
    out[:, 0] = uv[:, 0] * 2 if role == BODY else (uv[:, 0] - 0.5) * 2
    return out


def head_texture(retail):
    """The head: the right half of the export's composited texture (2048 x 1024)."""
    retail = retail.convert('RGBA')
    half = retail.width // 2
    head = retail.crop((half, 0, retail.width, retail.height))
    head = head.resize((min(HEAD_SIZE, head.width), min(HEAD_SIZE, head.height)), Image.LANCZOS)
    head.putalpha(255)
    return head


def joints(model):
    """Old bone -> retail joint name, for the joints attachments and cameras hang from."""
    names = {KEY_BONES[k]: b for b, k in enumerate(model.key_bones) if 0 <= k < len(KEY_BONES)}
    found = {names[n]: n for n in ANCHORS if n in names}
    for side in 'LR':
        finger = next(names[f'{f}Finger{side}'] for f in ('Ring', 'Index', 'Middle', 'Pinky') if
                      f'{f}Finger{side}' in names)
        hand = model.parents[finger]
        found[hand] = f'Hand{side}'
        found[model.parents[hand]] = f'Elbow{side}'
    return found


def retail_joint(export, name):
    if name == 'Waist':                                 # the pelvis: the hips' parent below the spine
        return export.parents[export.names.index('Buckle')]
    return export.names.index(name)


def carry(model, export, scale, old_bone, position, found):
    """(retail bone, position) of a point hanging from an old bone: from the nearest joint above it."""
    bone = old_bone
    while bone not in found and model.parents[bone] >= 0:
        bone = model.parents[bone]
    anchor = found.get(bone, 'Root')
    old_pivot = model.pivots[bone] if bone in found else model.pivots[0]
    target = retail_joint(export, anchor)
    return target, export.pivots[target] + (np.asarray(position) - old_pivot) * scale


def held_angle(model, bone):
    """The fixed turn (x, y, z, w) of an old attachment bone, or None: a sheath's bone holds its weapon's angle in a
    rotation on a global sequence (one key)."""
    track = model.bone_track(bone, 1)
    _, global_seq, n_stamps, _, n_values, values_at = struct.unpack_from('<Hh2I2I', model.data, track)
    if global_seq < 0 or not n_values:
        return None
    count, at = struct.unpack_from('<II', model.data, values_at)
    if not count:
        return None
    q = np.array(struct.unpack_from('<4h', model.data, at), float)
    q = np.where(q < 0, q + 32768, q - 32767) / 32767
    q /= np.linalg.norm(q)
    return None if abs(abs(q[3]) - 1) < 1e-3 else q


def reference(model_path, export):
    model = Model(Path(model_path).read_bytes())
    data = model.data
    head = model.pivots[model.key_bones.index(KEY_BONES.index('Head'))]
    retail_head = export.pivots[export.names.index('Head')]
    scale = retail_head[2] / head[2]
    found = joints(model)

    # An attachment on a bone holding a fixed angle (the sheaths: a weapon across the back, at the hip) gets a helper
    # bone of its own under the retail joint, holding that angle; the others hang from the joint itself.
    count, offset = struct.unpack_from('<II', data, 0xF0)
    attachments, helpers = [], []
    for i in range(count):
        attachment_id, bone = struct.unpack_from('<IH', data, offset + 40 * i)
        position = struct.unpack_from('<3f', data, offset + 40 * i + 8)
        joint, place = carry(model, export, scale, bone, position, found)
        angle = held_angle(model, bone)
        if angle is not None:
            helpers.append((f'Attachment{attachment_id}', joint, place, angle))
            joint = len(export.names) + len(helpers) - 1
        attachments.append((attachment_id, joint, place))

    count, offset = struct.unpack_from('<II', data, 0x110)
    cameras = []
    for i in range(count):
        kind, fov, far, near = struct.unpack_from('<I3f', data, offset + 100 * i)
        position = np.array(struct.unpack_from('<3f', data, offset + 100 * i + 36))
        target = np.array(struct.unpack_from('<3f', data, offset + 100 * i + 68))
        if kind == 0:                                   # the portrait: framed on the head
            position = retail_head + (position - head) * scale
            target = retail_head + (target - head) * scale
        else:
            position, target = position * scale, target * scale
        cameras.append((kind, fov, far, near, position, target))

    flags = {}
    for anim_id, _, _, _, sequence_flags, *_ in model.sequences:
        flags.setdefault(anim_id, sequence_flags & ~0x20 & ~0x40)
    collision = struct.unpack_from('<7f', data, 0xBC)
    collision = {'min': [c * scale for c in collision[:3]], 'max': [c * scale for c in collision[3:6]],
                 'radius': collision[6] * scale}
    return attachments, cameras, flags, collision, helpers


def add_helpers(export, helpers, used):
    """Appends the helper bones (name, parent, pivot, turn): each holds its turn through every animation used."""
    for name, parent, pivot, angle in helpers:
        bone = len(export.names)
        export.names.append(name)
        export.parents.append(parent)
        export.pivots = np.vstack([export.pivots, pivot])
        for key in used:
            export.animations[key][1][(bone, 'rotation')] = (np.array([0]), np.array([angle]))


def build(export_dir, reference_path, race, gender, out_dir):
    """Writes the model, its skin and textures to out_dir; returns {client path: file}."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    export = Export(export_dir)
    names = mesh_names(export)
    sex = 'Male' if gender == 'Male' else 'Female'
    model_name = f'{race}{sex}'
    folder = f'Character\\{race}\\{sex}'
    hd = f'{folder}\\HD'

    # Retail images by role, from the meshes' materials
    images = {}
    materials = export.gltf['materials']
    for node in (n for n in export.gltf['nodes'] if 'mesh' in n):
        name = node['name'].removeprefix(export.gltf['nodes'][0]['name'] + '_')
        spec = GEOSETS.get(name) or (([], HAIR) if name.startswith('Hair') else ([0], BODY) if
                                     name.startswith('Geoset') else None)
        if spec is None or spec[1] == HEAD:             # the head is cut from the body's image
            continue
        material = export.gltf['meshes'][node['mesh']]['primitives'][0]['material']
        texture = materials[material]['pbrMetallicRoughness']['baseColorTexture']['index']
        image = export.gltf['images'][export.gltf['textures'][texture]['source']]['uri']
        images.setdefault(spec[1], Path(export_dir) / image)

    meshes, ids, roles = [], [], []
    moved = {BODY: set(), HEAD: set()}
    for name, (material, indices) in zip(names, export.meshes):
        if name.startswith('Hair') and name not in GEOSETS:
            spec = ([HAIR_GEOSET], HAIR)
        elif name.startswith('Geoset'):
            spec = None if len(np.unique(indices)) <= 4 else ([0], BODY)
        else:
            if name not in GEOSETS:
                print(f'  {name}: not a known geoset, left out')
                continue
            spec = GEOSETS[name]
        if spec is None:
            continue
        geosets, role = spec
        if role in moved:
            moved[role].update(np.unique(indices).tolist())
        for geoset in geosets:                          # a copy each: submeshes never share triangles
            meshes.append((material, indices))
            ids.append(geoset)
            roles.append(role)
    for role, vertices in moved.items():
        vertices = np.array(sorted(vertices), np.int64)
        export.uv0[vertices] = move_uvs(export.uv0[vertices], role)
    export.meshes = meshes

    used_roles = [r for r in TEXTURE_ORDER if r in roles]
    paths = {BODY: '', **{role: f'{hd}\\{model_name}{stem}.blp' for role, stem in
                          ((HEAD, 'Head'), (HAIR, 'Hair'), (EYES, 'Eyes'), (REFLECT, 'EyeReflect'))}}
    types = {BODY: 1, HEAD: 0, HAIR: 0, EYES: 0, REFLECT: 0}
    textures = [{'fileNameInternal': role, 'type': types[role], 'path': paths[role], 'wrap': role == HAIR}
                for role in used_roles]
    material_order = list(dict.fromkeys(roles))
    units = [{'skinSectionIndex': i, 'textureComboIndex': used_roles.index(role), 'textureCount': 1,
              'materialIndex': material_order.index(role), 'priority': 0, **({'uvSet': -1} if role == REFLECT else {})}
             for i, role in enumerate(roles)]
    attachments, cameras, flags, collision, helpers = reference(reference_path, export)
    meta = {
        'textures': textures,
        'textureCombos': list(range(len(used_roles))),
        'materials': [{'flags': MATERIALS[r][0], 'blendingMode': MATERIALS[r][1]} for r in material_order],
        'skin': {'textureUnits': units, 'submeshIds': ids},
        'collisionBox': {'min': collision['min'], 'max': collision['max']},
        'collisionSphereRadius': collision['radius'],
    }
    animations = [(anim_id, [(anim_id, v) for v in range(8)]) for anim_id in sorted(flags) if anim_id != 6]
    used = {source for _, sources in animations for source in sources if source in export.animations}
    for key in [k for k in export.animations if k not in used and k != (1, 0)]:
        del export.animations[key]
    thin_animations(export, used | {(1, 0)} if (1, 0) in export.animations else used)
    add_helpers(export, helpers, used | {(1, 0)} if (1, 0) in export.animations else used)
    files = convert(export_dir, meta, model_name, out_dir, folder, export=export, animations=animations,
                    attachments=attachments, sequence_flags=flags, cameras=cameras)
    result = {f'{folder}\\{f}': out_dir / f for f in files}

    # Textures
    with Image.open(images[BODY]) as image:
        written = {f'{model_name}Head': head_texture(image)}
    for role, stem in ((HAIR, 'Hair'), (EYES, 'Eyes'), (REFLECT, 'EyeReflect')):
        if role in images:
            with Image.open(images[role]) as image:
                written[f'{model_name}{stem}'] = image.convert('RGBA')
    for stem, image in written.items():
        # The head in DXT (smoother than 256 colors over a face, and a quarter the size); the rest palettized
        data = blp.encode_dxt(image) if stem.endswith('Head') else blp.encode(image)
        (out_dir / f'{stem}.blp').write_bytes(data)
        result[f'{hd}\\{stem}.blp'] = out_dir / f'{stem}.blp'
    return result


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    for path, file in build(*sys.argv[1:]).items():
        print(f'  {path} ({file.stat().st_size:,} bytes)')


if __name__ == '__main__':
    main()
