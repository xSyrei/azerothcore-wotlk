#!/usr/bin/env python3
"""Turn a retail HD character model (wow.export glTF) into a 3.3.5a player model (M2 version 264) and its textures.

Retail lays a character's body texture out at 2048 x 1024: the left half is the 3.3.5a square layout squeezed to
half its width (arms, hands; torso, legs, feet: the same regions, CharComponentTextureSections), the head has the
right half to itself. The 3.3.5a client paints skin, underwear and armor into its own 256 x 256 layout, so the
body's vertices move there (u doubles): old armor textures land where they always did. The head (face, ears, neck)
keeps a texture of its own, the right half at 1024 x 1024, named in the model: painted into the 3.3.5a face regions
it showed the race's old face textures over the new head (in game), and had 128 x 96 texels. So do a race's extras
retail puts below the hands (EXTRA_UV: Draenei tails), where the 3.3.5a face regions are.

Geosets (geosets_of): wow.export names a mesh by its geoset group and number (Gloves1, Ears2). Each goes to the
3.3.5a geoset the client turns on for it; retail-only groups always on for a bare character (feet, torso, hands,
head, neck) and the race's own pieces (horns, tails, jewels) are always shown (0). A mesh wanted as several geosets
is copied once per geoset (the client crashed on submeshes sharing their triangles). The hair is one mesh on
HAIR_GEOSET, facial hair (beards, tendrils) FACIAL_GEOSET of its group: patch_characters.py points the race's every
style there until the exports hold each style's own.

The body keeps the race's own skins (CharSections: they paint the same regions, so skin color still shows on it)
and NPCs their baked skins. Every other texture (hair, eyes, horns, beards) is the export's own, named in the model
(Character\\<Race>\\<Gender>\\HD\\, after the first mesh using it); the eyes' environment-mapped reflection is left out.

Sequences: every animation Blizzard's 3.3.5a model of a character has (the reference model: its flags too), from
the retail ones with the same id and their variations. Attachments and cameras: the reference model's, each moved
with the joint it hangs from (the old and retail skeletons matched by joint, sized by the head's height); the Base
(spells' auras and rings) where it was on the model, at the feet; the point over the head on the new crown; the helm
fitted to the new head (reference()).

A morph (--morph <name>: a creature display's model, Creature\\<name>\\<name>.m2, its textures in HD\\ beside it):
creatures are not painted, so the body's texture (retail's composited one: its left half, 1024 x 1024) is named in the
model too.

Usage: python3 character_gltf_to_m2.py <glTF export dir> <reference 3.3.5a character .m2> <race> <gender> <out dir>
       [--morph <name>] [--dbc <dir with CharHairGeosets.dbc>]
       python3 character_gltf_to_m2.py --stock-helms <dir of the races' 3.3.5a models, with their 00.skin>
"""

import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import blp
from creature_gltf_to_m2 import Export, convert
from retarget_character import ANIMATIONS as DEMON_HUNTER_ANIMATIONS, KEY_BONES, LOOPS as DEMON_HUNTER_LOOPS, Model

HEAD_SIZE = 1024                                        # the 3.3.5a client crashes on textures over 1024
SKIN_SIZE = 512                                         # the body's skin (the client paints at 512 at its top setting)

BODY, HEAD, EXTRA = 'body', 'head', 'extra'           # the parts of the body texture
HAIR_GEOSET = 2                                         # the exported hair's geoset: every style's (patch_characters)
FACIAL_GEOSET = 2                                       # the exported facial hair's: 102, 202, 302 (patch_characters)
# wow.export mesh name -> 3.3.5a geoset ids (None: left out). Names by group and number; GeosetN (numbered by
# position, not id) is the body, or a flat 4-vertex quad over the whole texture (left out). Hair<N> is HAIR_GEOSET,
# Facial<A|B|C><N> 100 / 200 / 300 + FACIAL_GEOSET.
# The bare forearms, shins and thighs are always shown (0) until the exports hold the armor geosets they give way to
# (glove cuffs, boot tops, robe skirts): on their 3.3.5a geosets (401, 501, 1301, with copies for the armor ones) the
# Draenei's shins never showed in game (no boot geoset the client turned on), leaving the hooves standing alone.
GEOSETS = {
    'Gloves1': [0],                                     # forearms
    'Boots1': [0],                                      # shins
    'Ears1': [701],                                     # the stub under a helm (the ears, when no Ears2: 701, 702)
    'Ears2': [702],                                     # the ears
    'Trousers1': [0],                                   # thighs
    'EyeGlowB1': None,                                  # the eyes' reflection (environment mapped, added):
                                                        # a blown-out white spot in the 3.3.5a client
}
# Always shown (0): retail-only groups a bare character shows, and the race's own pieces (horns, tails, jewels).
# Undead build their limbs from retail's Mechagnome groups (flesh or bone) and show bones (Bone/Tail).
ALWAYS = ('Belt', 'Feet', 'Torso', 'HandAttach', 'HeadSwap', 'HeadAttach', 'Headdress', 'Tails', 'Eyes',
          'Eyebrows', 'MiscFeature', 'MiscAccessory', 'Bone/Tail', 'MechagnomeArms', 'MechagnomeLegs')
OPAQUE, CUT_OUT = (0, 0), (0x4, 1)                      # (render flags, blending mode): two-sided, alpha tested
GLOW = (0x1 | 0x4 | 0x10, 4)                            # unlit, two-sided, no depth write; additive
# The Void Elf's tentacles (FacialB): retail paints them from the hair texture (its purple band and, beside it, the
# cyan swirl strip: the UVs land there), not from the body texture their meshes name (on it they showed the face and
# earrings, stretched; the export's other 2048 x 1024 image, data-21, is a second face and body). Each tentacle is two
# meshes: the tentacle (its UVs left of TENTACLE_GLOW_U) and its glow over it (the strip, tiled along it), drawn
# additive with its texture flowing along the tentacle (TENTACLE_FLOW: a texture's height a second, as the glow
# streams in the game). The texture wraps.
TENTACLE_RACES = {'VoidElf'}
TENTACLE_GLOW_U = 0.65
TENTACLE_FLOW = (0.0, -0.35)
TENTACLE_GLOW_WEIGHT = 0.35     # the glow's opacity: added at full strength it burned near white in game
TENTACLES, TENTACLE_GLOW = 'Tentacles', 'TentacleGlow'
# Cloaks (a full export's Cloak geosets) wear the cloak item's texture, as in Blizzard's models: texture type 2, drawn
# two-sided and opaque, on the cape's own UVs (0-1). Their meshes name the body texture; painted from it (split by part
# as the body is) a cape showed the skin, armor and face in patches.
CAPE, CAPE_MATERIAL = 'Cape', (0x4, 0)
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


# A full export (every geoset ticked in wow.export: armor pieces past the bare ones, every hair style): each piece on
# its own 3.3.5a geoset, group x 100 + number (hair: the number), as retail keeps 3.3.5a's numbering (an Undead
# woman's 3.3.5a hair styles 0-14 are geosets 2-16, retail's Hair2-16; boots 501-510, cloaks 1502-1519). Retail-only
# groups (feet, torso, hands, head, limbs) show their first piece always and drop the rest.
GROUPS = {'Hair': 0, 'FacialA': 1, 'FacialB': 2, 'FacialC': 3, 'Gloves': 4, 'Boots': 5, 'Ears': 7, 'Wrists': 8,
          'Kneepads': 9, 'Chest': 10, 'Pants': 11, 'Tabard': 12, 'Trousers': 13, 'Cloak': 15, 'Eyeglow': 17, 'Belt': 18,
          'Piercings': 3}             # earrings: the third facial group, as the Blood Elf woman's
# Pieces of a full export left out by race and sex. The Void Elf: the ear shapes past the first two (701 under a
# helm, 702: the features slider's combinations would be four times as many), the eye glows (retail's Eyeglow:
# additive sprites, drawn alpha-tested here they sat over the eyes as pale patches; the eyes' own texture glows) and
# every tentacle but the ponytail (retail's FacialB6: patch_void_elf.py's TENTACLES).
TENTACLES_LEFT_OUT = {f'FacialB{n}' for n in range(1, 6)}
FULL_LEFT_OUT = {
    ('VoidElf', 'Male'): {'Ears3', 'Ears4', 'Eyeglow'} | TENTACLES_LEFT_OUT,
    ('VoidElf', 'Female'): {'Ears3', 'Ears4', 'Eyeglow'} | TENTACLES_LEFT_OUT,
}
# A full export passes the skin's 65535 indices (a submesh's start is 16 bits: Blizzard's own 3.3.5a models stay near
# 11000, so the client's support for more is unknown): the groups decimated, the share of their triangles kept (their
# original vertices kept, by fast_simplification's collapses: skin weights and texture seams stay exact).
DECIMATE = {'Hair': 0.42, 'FacialA': 0.5, 'Piercings': 0.5, 'Boots': 0.3, 'Cloak': 0.85,
            'Gloves': 0.4, 'Belt': 0.45, 'Pants': 0.45, 'Trousers': 0.45, 'Kneepads': 0.45, 'Wrists': 0.45,
            'Tabard': 0.45}
DECIMATE_RACES = {'VoidElf'}
# Groups whose borders may collapse too (none now: the one tentacle kept, the ponytail, is whole). Hair keeps its
# borders (its strips are mostly border: collapsed, they opened holes), as an armor piece its edges.
DECIMATE_BORDERS = set()
# Hair kept whole over the front of the scalp (its hairline: decimated, the scalp layer opened there): triangles
# centred above the head joint and ahead of it, in yards from it.
HAIRLINE = (-0.05, 0.06)        # x (forward) at least, z (up) at least


def hairline(export):
    head = export.pivots[export.names.index('Head')]
    return lambda centres: (centres[:, 0] > head[0] + HAIRLINE[0]) & (centres[:, 2] > head[2] + HAIRLINE[1])


def decimate(positions, indices, keep, borders=False, protect=None):
    """A mesh's triangles (indices into the export's vertices) reduced to about keep of them, on its original vertices:
    each kept vertex stands for those collapsed into it (the first of them). protect: a test on triangle centres; the
    triangles it holds stay whole (the cut between them and the rest is a border, kept: no crack opens)."""
    import fast_simplification
    tris = indices.reshape(-1, 3)
    if protect is not None:
        held = protect(positions[tris].mean(axis=1))
        if held.any():
            rest = decimate(positions, tris[~held].reshape(-1), keep, borders) if (~held).any() else indices[:0]
            return np.concatenate([tris[held].reshape(-1), rest]).astype(indices.dtype)
    used = np.unique(indices)
    local = np.searchsorted(used, indices).reshape(-1, 3)
    if len(local) < 40:
        return indices
    _, _, collapses = fast_simplification.simplify(positions[used].astype(np.float64), local,
                                                   target_reduction=1.0 - keep, return_collapses=True,
                                                   preserve_border=not borders)
    _, faces, mapping = fast_simplification.replay_simplification(positions[used].astype(np.float64), local,
                                                                  collapses)
    original = np.full(mapping.max() + 1, -1, np.int64)
    for i, j in enumerate(mapping):
        if j >= 0 and original[j] < 0:
            original[j] = i
    return used[original[faces]].reshape(-1).astype(indices.dtype)
# Retail-only groups whose every piece shows (the head is HeadSwap2, its neck HeadSwap1), not only the first.
ALWAYS_ALL = ('HeadSwap',)
# The pieces 3.3.5a items can turn on (the most of each group in ItemDisplayInfo's geoset groups, by slot): retail's
# others (boots 6-10, cloaks 7-19) never show and would pass the skin's 65535 indices. Hair: the race's 3.3.5a styles
# (CharHairGeosets.dbc, --dbc), when known.
ITEM_MOST = {'Gloves': 4, 'Boots': 5, 'Wrists': 3, 'Kneepads': 3, 'Chest': 2, 'Pants': 4, 'Tabard': 2,
             'Trousers': 2, 'Cloak': 6, 'Belt': 2, 'Eyeglow': 3}
RACE_IDS = {'Human': 1, 'Orc': 2, 'Dwarf': 3, 'NightElf': 4, 'Scourge': 5, 'Tauren': 6, 'Gnome': 7, 'Troll': 8,
            'BloodElf': 10, 'Draenei': 11}


def hair_styles(dbc_dir, race, sex):
    """The hair geosets the race's 3.3.5a styles use (None: unknown)."""
    path = Path(dbc_dir) / 'CharHairGeosets.dbc' if dbc_dir else None
    if not path or not path.exists() or race not in RACE_IDS:
        return None
    data = path.read_bytes()
    rows = [struct.unpack_from('<6I', data, 20 + 24 * i) for i in range(struct.unpack_from('<I', data, 4)[0])]
    return {r[4] for r in rows if r[1] == RACE_IDS[race] and r[2] == (0 if sex == 'Male' else 1)}


# An Undead's jaw (a facial piece, 3.3.5a's facial styles do not choose it): the one their single look had.
UNDEAD_JAWS = {'Male': 'FacialA1', 'Female': 'FacialB3'}


def is_full(names):
    return any(n.rstrip('0123456789') in ('Boots', 'Gloves', 'Cloak') and int(n[len(n.rstrip('0123456789')):] or 0) > 1
               for n in names)


def full_geosets_of(name, indices, race, sex, hairs=None):
    group = name.rstrip('0123456789')
    number = int(name[len(group):] or 0)
    if (group == 'Hair' and hairs is not None and number not in hairs) or number > ITEM_MOST.get(group, 99):
        return None
    if {name, group} & FULL_LEFT_OUT.get((race, sex), set()):
        return None
    if group == 'Geoset':
        return None if len(np.unique(indices)) <= 4 else [0]
    if race == 'Scourge' and group in ('FacialA', 'FacialB', 'FacialC'):
        return [0] if name == UNDEAD_JAWS.get(sex) else None
    if group in GROUPS:
        return [number if group == 'Hair' else GROUPS[group] * 100 + number]
    if group in ALWAYS:
        return [0] if number == 1 or group in ALWAYS_ALL else None
    if group.startswith('EyeGlowB'):
        return None
    return 'unknown'


def geosets_of(name, names, indices, race=''):
    """The 3.3.5a geosets a wow.export mesh goes to (None: left out). An Undead's facial piece is their jaw: always
    shown (as facial hair, a jaw choice of none left them without one)."""
    group = name.rstrip('0123456789')
    if name in GEOSETS:
        found = GEOSETS[name]
        return [701, 702] if name == 'Ears1' and 'Ears2' not in names else found
    if group == 'Geoset':
        return None if len(np.unique(indices)) <= 4 else [0]
    if group == 'Hair':
        return [HAIR_GEOSET]
    if group in ('FacialA', 'FacialB', 'FacialC'):
        return [0] if race == 'Scourge' else [100 * ('ABC'.index(group[-1]) + 1) + FACIAL_GEOSET]
    if group in ALWAYS:
        return [0]
    return 'unknown'


# Parts of retail's body texture (2048 x 1024, u and v 0-1) and where a vertex on them goes:
# - body: the left half, the 3.3.5a square layout at half width: u doubles (the client paints it, armor included);
# - head: the right half: a texture of its own (the client's face regions showed the old face over it);
# - extra: the left half's first column below the hand (u < 0.25, v > 0.625), where retail puts a race's extras
#   (Draenei tails): the 3.3.5a face regions are there, so it too gets a texture of its own.
EXTRA_UV = (0.25, 0.625)


def part_of(uv):
    if uv[0] >= 0.5:
        return HEAD
    return EXTRA if uv[0] < EXTRA_UV[0] and uv[1] >= EXTRA_UV[1] else BODY


def part_uvs(uv, part):
    out = uv.copy()
    if part == BODY:
        out[:, 0] = uv[:, 0] * 2
    elif part == HEAD:
        out[:, 0] = (uv[:, 0] - 0.5) * 2
    else:
        out[:, 0] = uv[:, 0] / EXTRA_UV[0]
        out[:, 1] = (uv[:, 1] - EXTRA_UV[1]) / (1 - EXTRA_UV[1])
    return out


def part_texture(retail, part):
    """The head's (the right half) or the extras' part of the export's composited texture, at most 1024 a side."""
    retail = retail.convert('RGBA')
    w, h = retail.size
    box = (w // 2, 0, w, h) if part == HEAD else (0, int(h * EXTRA_UV[1]), int(w * EXTRA_UV[0]), h)
    image = retail.crop(box)
    side = min(HEAD_SIZE, 1 << (max(image.size) - 1).bit_length())
    image = image.resize((side, side), Image.LANCZOS)
    image.putalpha(255)
    return image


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
    if name == 'Waist':                                 # the pelvis: the belt buckle's parent (else the hips)
        return export.parents[export.names.index('Buckle')] if 'Buckle' in export.names else export.names.index('Root')
    return export.names.index(name)


def carry(model, export, scale, old_bone, position, found):
    """(retail bone, position) of a point hanging from an old bone: from the nearest joint above it. A point under no
    joint (the Base at the feet, the point above the head: spells' auras and ground rings) hangs from the retail root
    where it was on the model, sized (carried from the root's pivot, the hips, it rose by their height: every aura
    floated). reference() puts the one above the head over the new head (OVER_HEAD)."""
    bone = old_bone
    while bone not in found and model.parents[bone] >= 0:
        bone = model.parents[bone]
    if bone not in found:
        return retail_joint(export, 'Root'), np.asarray(position) * scale
    target = retail_joint(export, found[bone])
    return target, export.pivots[target] + (np.asarray(position) - model.pivots[bone]) * scale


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


def held_scale(model, bone):
    """The fixed size (x, y, z) of an old attachment bone, or None: a shoulder's bone shrinks or grows the race's
    shoulder pads (a Night Elf female's 0.8, a male's 1.25) by a scale on a global sequence (one key)."""
    track = model.bone_track(bone, 2)
    _, global_seq, _, _, n_values, values_at = struct.unpack_from('<Hh2I2I', model.data, track)
    if global_seq < 0 or not n_values:
        return None
    count, at = struct.unpack_from('<II', model.data, values_at)
    if not count:
        return None
    size = np.array(struct.unpack_from('<3f', model.data, at))
    return None if np.allclose(size, 1, atol=1e-3) else size


def old_head_box(model, model_path):
    """The old model's head boxes (measures'): the body's and bald scalp's (geosets 0, 1) vertices hanging most from
    the head bone itself (the skin profile beside the model tells them from the hair); None without one."""
    skin_path = Path(model_path).with_name(Path(model_path).stem + '00.skin')
    if not skin_path.exists():
        return None
    skin = skin_path.read_bytes()
    data = model.data
    count, offset = struct.unpack_from('<II', data, 0x3C)
    vertices = np.frombuffer(data, np.dtype([('pos', '<f4', 3), ('w', 'u1', 4), ('b', 'u1', 4), ('n', '<f4', 3),
                                            ('uv', '<f4', 4)]), count, offset)
    count, offset = struct.unpack_from('<II', skin, 0x04)
    lookup = np.frombuffer(skin, '<u2', count, offset)
    count, offset = struct.unpack_from('<II', skin, 0x1C)
    rows = [lookup[v_start:v_start + v_count] for sid, _, v_start, v_count in
            (struct.unpack_from('<4H', skin, offset + 48 * i) for i in range(count)) if sid in (0, 1)]
    if not rows:
        return None
    body = vertices[np.unique(np.concatenate(rows))]
    head = model.key_bones.index(KEY_BONES.index('Head'))
    on_head = np.array([v['b'][int(np.argmax(v['w']))] == head for v in body])
    if on_head.sum() < 20:
        return None
    return measures(body['pos'][on_head])


def new_head_box(export, vertices):
    """The new head's boxes (measures'): its vertices hanging most from the head bone itself (ears, jaws, tendrils and
    horns hang from bones of their own)."""
    head = export.names.index('Head')
    on_head = [v for v in vertices if export.bone_ids[v][int(np.argmax(export.weights[v]))] == head]
    return measures(export.positions[on_head])


def measures(pos):
    """A head's two (min, max) boxes: the whole head's, and its skull's (the upper CRANIUM of its height: without
    the jaw, chin and nose; the old Gnome's nose made its head as long as the new one's whole skull)."""
    low, high = pos[:, 2].min(), pos[:, 2].max()
    top = pos[pos[:, 2] >= high - CRANIUM * (high - low)]
    return {'head': (pos.min(axis=0), pos.max(axis=0)), 'cranium': (top.min(axis=0), top.max(axis=0))}


HELM = 11                                               # the helm's attachment
OVER_HEAD = 20                                          # above the head (spells' marks, stuns): over the new crown
CRANIUM = 0.5                                           # the part of a head's height measured for its helm
HELM_AXIS_SPREAD = 0.15                                 # an axis's stretch at most this far off the head's overall
SHOULDERS = (5, 6)                                      # the shoulder pads' (right, left)
# The hands' weapons and the shield on retail's own grip bones (their origin; animated in every sequence to carry the
# grip to the palm, turned as the hand holds it, at retail's weapon scale): carried from the old hand, a weapon hung
# from the bare hand bone with no grip turn (hammers dangling across the fist).
GRIPS = {1: ('WeaponR', False), 2: ('WeaponL', False), 0: ('EXP_L1_Shield1', True)}
# The sheaths (weapons and shield worn on the back, one-handers at the hips), carried from the slim reference, sat in a
# bulkier race's body: the HD Tauren's broad back, hump and mane swallowed its two-handers and shield, its hips (0.43
# yards to a side at the sheath, the reference's 0.21) its daggers and swords. For SHEATH_FIT's races each is pushed
# out to about the reference's own clearance off the skin (its HD Night Elf's, measured in the same band): the back
# ones backwards (each: how far behind the body's rearmost point within SHEATH_BAND of it it stays), the hip ones
# sideways (outside the hip's widest point there).
SHEATH_FIT = {'Tauren'}
BACK_SHEATHS = {26: 0.1, 27: 0.1, 28: 0.1, 30: 0.1, 31: 0.02}
HIP_SHEATHS = {32: 0.01, 33: 0.01}
SHEATH_BAND = 0.08
SHEATH_LEFT_OUT = ('Tail', 'Loin', 'Cape')
# Hair wow.export names by position (GeosetN) rather than Hair<N>: the Tauren's mane, braids and the tuft of its tail
# (its own hair texture), shown always (0) it stood out of every helm. On HAIR_GEOSET as other races' hair (a helm
# hiding the hair hides it), but the tail's tuft (triangles on a joint under a Tail one), still always shown.
HAIR_MESHES = {'Tauren': 'Geoset1'}


def own_helm(model_path):
    """(position, head box) of the helm's attachment on a 3.3.5a character model, or None (stock_helms.json's)."""
    model = Model(Path(model_path).read_bytes())
    count, offset = struct.unpack_from('<II', model.data, 0xF0)
    for i in range(count):
        attachment_id, _ = struct.unpack_from('<IH', model.data, offset + 40 * i)
        if attachment_id == HELM:
            boxes = old_head_box(model, model_path)
            if boxes is None:
                return None
            position = struct.unpack_from('<3f', model.data, offset + 40 * i + 8)
            found = {'helm': [round(v, 4) for v in position]}
            for name, box in boxes.items():
                found[name] = [[round(float(v), 4) for v in corner] for corner in box]
            found.update(own_shoulders(model))
            return found
    return None


def arms_width(pivots_of):
    """The distance across a skeleton's arm joints (ArmL to ArmR, sideways), or None: the pads' measure."""
    left, right = pivots_of('ArmL'), pivots_of('ArmR')
    return None if left is None or right is None else float(abs(left[1] - right[1]))


def own_shoulders(model):
    """A 3.3.5a character's shoulder pads (stock_helms.json's): each pad's joint (the key bone it hangs from), its
    offset from that joint, its size and turn; and the arms' width. Nothing without arm joints (the Blood Elf's,
    the Draenei's): the reference's stands in."""
    keys = {KEY_BONES[k]: b for b, k in enumerate(model.key_bones) if 0 <= k < len(KEY_BONES)}
    width = arms_width(lambda name: model.pivots[keys[name]] if name in keys else None)
    if width is None:
        return {}
    found = joints(model)
    count, offset = struct.unpack_from('<II', model.data, 0xF0)
    pads = {}
    for i in range(count):
        attachment_id, bone = struct.unpack_from('<IH', model.data, offset + 40 * i)
        if attachment_id not in SHOULDERS:
            continue
        at = bone
        while at not in found and model.parents[at] >= 0:
            at = model.parents[at]
        if at not in found:
            continue
        position = np.array(struct.unpack_from('<3f', model.data, offset + 40 * i + 8))
        size, turn = held_scale(model, bone), held_angle(model, bone)
        pads[str(attachment_id)] = {'joint': found[at],
                                    'offset': [round(float(v), 4) for v in position - model.pivots[at]],
                                    'scale': [round(float(v), 4) for v in size] if size is not None else None,
                                    'turn': [round(float(v), 5) for v in turn] if turn is not None else None}
    return {'shoulders': pads, 'arms': round(width, 4)} if pads else {}


# Each race's own 3.3.5a model (Character\<Race>\<Sex>\<Race><Sex>.m2): its helm attachment and head box. Its
# helms (Helm_Plate_D_01_HuM, a model a race and sex) are made around that head, not the reference's (fitted to the
# Night Elf's, a Human's helm sat behind and above the new head). Written by --stock-helms <dir of the race models>.
STOCK_HELMS = Path(__file__).with_name('stock_helms.json')


# Races wearing another's helms (their ChrRaces prefix: patch_void_elf.py), fitted from that race's head.
HELMS_OF = {'VoidElf': 'BloodElf'}


def stock_helm(race, sex):
    if not STOCK_HELMS.exists():
        return None
    found = json.loads(STOCK_HELMS.read_text()).get(f'{HELMS_OF.get(race, race)}{sex}')
    if not found:
        return None
    return (np.array(found['helm']), {name: (np.array(found[name][0]), np.array(found[name][1]))
                                      for name in ('head', 'cranium')},
            {'shoulders': found.get('shoulders', {}), 'arms': found.get('arms')})


def joints_under(export, part):
    """Per joint: whether it is, or hangs under, a joint whose name holds `part`."""
    roots = {j for j, name in enumerate(export.names) if part in name}
    found = np.zeros(len(export.names), bool)
    for joint in range(len(export.names)):
        at = joint
        while at >= 0 and at not in roots:
            at = export.parents[at]
        found[joint] = at >= 0
    return found


def sheath_body(export, vertices):
    """The bare character's vertices a sheathed weapon must clear, for fit_sheath: the body, hair and the race's own
    pieces (a Tauren's mane over its back) bar what hangs free of the torso, any weighing over a quarter on a joint
    under SHEATH_LEFT_OUT's (the arms; the tail, the loincloth and the cape: retail's Tauren tail swings a yard and a
    half behind it)."""
    left_out = joints_under(export, 'ArmL') | joints_under(export, 'ArmR')
    for part in SHEATH_LEFT_OUT:
        left_out |= joints_under(export, part)
    vertices = np.unique(np.asarray(vertices, np.int64))
    free = (left_out[export.bone_ids[vertices]] & (export.weights[vertices] > 64)).any(axis=1)
    return export.positions[vertices[~free]]


def fit_sheath(attachment_id, place, body):
    """A sheath's point pushed out of the body to its clearance (SHEATH_FIT), or as it was."""
    place = np.array(place, float)
    if attachment_id in BACK_SHEATHS:
        near = body[(abs(body[:, 1] - place[1]) < SHEATH_BAND) & (abs(body[:, 2] - place[2]) < SHEATH_BAND)]
        if len(near):
            place[0] = min(place[0], near[:, 0].min() - BACK_SHEATHS[attachment_id])
    elif attachment_id in HIP_SHEATHS and abs(place[1]) > 1e-3:
        side = np.sign(place[1])
        near = body[(abs(body[:, 0] - place[0]) < SHEATH_BAND) & (abs(body[:, 2] - place[2]) < SHEATH_BAND)
                    & (body[:, 1] * side > 0)]
        if len(near):
            place[1] = side * max(abs(place[1]), abs(near[:, 1]).max() + HIP_SHEATHS[attachment_id])
    return place


def reference(model_path, export, head_vertices, own=None, body=None):
    model = Model(Path(model_path).read_bytes())
    data = model.data
    head = model.pivots[model.key_bones.index(KEY_BONES.index('Head'))]
    retail_head = export.pivots[export.names.index('Head')]
    scale = retail_head[2] / head[2]
    found = joints(model)

    # An attachment on a bone holding a fixed angle (the sheaths: a weapon across the back, at the hip) gets a helper
    # bone of its own under the retail joint, holding that angle; the others hang from the joint itself.
    # The helm (made for the old head) is fitted to the new one by a helper bone's scale: the head's overall size (the
    # median of its three axes' stretch), each axis at most HELM_AXIS_SPREAD off it (a Night Elf's ears or a
    # Draenei's tendrils on the head bone widened its box: the helm swept back and up); placed where it sat on the old
    # head from its face and crown, which ears and tendrils leave alone. Measured on the whole head and on the skull
    # alone (the old Gnome's long nose, an old Orc's jaw): the larger fit (a helm too small shows the head through it).
    # The race's own old helm attachment and head (own: stock_helm's) when known: the reference stands in for the rest.
    old_boxes = own[1] if own else old_head_box(model, model_path)
    new_boxes = new_head_box(export, head_vertices) if old_boxes is not None else None
    count, offset = struct.unpack_from('<II', data, 0xF0)
    attachments, helpers = [], []
    for i in range(count):
        attachment_id, bone = struct.unpack_from('<IH', data, offset + 40 * i)
        position = struct.unpack_from('<3f', data, offset + 40 * i + 8)
        joint, place = carry(model, export, scale, bone, position, found)
        angle, stretch = held_angle(model, bone), None
        pad = own[2]['shoulders'].get(str(attachment_id)) if own and attachment_id in SHOULDERS else None
        new_arms = arms_width(lambda name: export.pivots[export.names.index(name)] if name in export.names else None)
        if pad and own[2]['arms'] and new_arms and pad['joint'] in ANCHORS:
            # The race's own pads (stock_helms.json's: Blizzard's Orc wears them at 1.7, the Night Elf
            # reference's 1.25 by the head's height made them 1.16 on an HD Orc's shoulders) from its own joint,
            # by how much wider the new arms are (the HD skeletons keep the old ones' width, near enough).
            ratio = new_arms / own[2]['arms']
            joint = retail_joint(export, pad['joint'])
            place = export.pivots[joint] + np.array(pad['offset']) * ratio
            stretch = np.array(pad['scale'] or [1.0, 1.0, 1.0]) * ratio
            angle = np.array(pad['turn']) if pad['turn'] else None
        elif attachment_id in SHOULDERS and held_scale(model, bone) is not None:
            # The pads at the old race's size, by how much smaller or larger the new race is than the reference's
            # (the old model's own, or the Night Elf one standing in for it): retail's joint holds no size of its own.
            stretch = held_scale(model, bone) * scale
        if attachment_id == HELM and new_boxes is not None:
            if own:
                position = own[0]
            fits = []
            for name in ('head', 'cranium'):
                old_box, new_box = old_boxes[name], new_boxes[name]
                stretch = (new_box[1] - new_box[0]) / np.maximum(old_box[1] - old_box[0], 1e-3)
                fits.append((float(np.median(stretch)), stretch, old_box, new_box))
            overall, stretch, old_box, new_box = max(fits, key=lambda fit: fit[0])
            stretch = np.clip(stretch, overall * (1 - HELM_AXIS_SPREAD), overall * (1 + HELM_AXIS_SPREAD))
            old_anchor = np.array([old_box[1][0], (old_box[0][1] + old_box[1][1]) / 2, old_box[1][2]])
            new_anchor = np.array([new_box[1][0], (new_box[0][1] + new_box[1][1]) / 2, new_box[1][2]])
            joint = export.names.index('Head')
            place = new_anchor + (np.asarray(position) - old_anchor) * stretch
        if attachment_id == OVER_HEAD and new_boxes is not None:
            # on the new crown, over the head's pivot, as Blizzard's own models have it (the Human's 2.03, its crown
            # 2.02): the reference's sat below its own crown, and carried it fell to the new head's middle
            head_pivot = export.pivots[export.names.index('Head')]
            place = np.array([head_pivot[0], head_pivot[1], new_boxes['head'][1][2]])
        if body is not None and len(body):
            place = fit_sheath(attachment_id, place, body)
        grip = GRIPS.get(attachment_id)
        if grip and grip[0] in export.names:
            joint = export.names.index(grip[0])
            attachments.append((attachment_id, joint, export.pivots[joint] if grip[1] else np.zeros(3)))
            continue
        if angle is not None or stretch is not None:
            helpers.append((f'Attachment{attachment_id}', joint, place, angle, stretch))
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

    flags, speeds = {}, {}
    for anim_id, variation, _, speed, sequence_flags, *_ in model.sequences:
        flags.setdefault(anim_id, sequence_flags & ~0x20 & ~0x40)
        if variation == 0:
            speeds.setdefault(anim_id, speed)
    collision = struct.unpack_from('<7f', data, 0xBC)
    collision = {'min': [c * scale for c in collision[:3]], 'max': [c * scale for c in collision[3:6]],
                 'radius': collision[6] * scale}
    return attachments, cameras, flags, collision, helpers, speeds


def add_helpers(export, helpers, used):
    """Appends the helper bones (name, parent, pivot, turn, scale): each holds its turn and scale (None: none) through
    every animation used."""
    for name, parent, pivot, angle, stretch in helpers:
        bone = len(export.names)
        export.names.append(name)
        export.parents.append(parent)
        export.pivots = np.vstack([export.pivots, pivot])
        for key in used:
            if angle is not None:
                export.animations[key][1][(bone, 'rotation')] = (np.array([0]), np.array([angle]))
            if stretch is not None:
                export.animations[key][1][(bone, 'scale')] = (np.array([0]), np.array([stretch]))


def build(export_dir, reference_path, race, gender, out_dir, morph=None, dbc_dir=None):
    """Writes the model, its skin and textures to out_dir; returns {client path: file}."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    export = Export(export_dir)
    names = mesh_names(export)
    sex = 'Male' if gender == 'Male' else 'Female'
    model_name = f'{race}{sex}'
    folder = f'Character\\{race}\\{sex}'
    if morph:
        model_name, folder = morph, f'Creature\\{morph}'
    hd = f'{folder}\\HD'

    # Each mesh: its geosets, and its texture from its material. On the body texture (the 2048 x 1024 composite)
    # its triangles go by part (body, head, extras); the head's and extras' vertices are copies with their own UVs.
    def image_of(material):
        texture = export.gltf['materials'][material]['pbrMetallicRoughness']['baseColorTexture']['index']
        return Path(export_dir) / export.gltf['images'][export.gltf['textures'][texture]['source']]['uri']

    def is_body(image):
        with Image.open(image) as im:
            return im.width == 2 * im.height and im.width >= 1024

    nodes = [n for n in export.gltf['nodes'] if 'mesh' in n]
    body_image, others = None, {}                   # others: image -> texture name
    tentacle_image = next((image_of(export.gltf['meshes'][node['mesh']]['primitives'][0]['material'])
                           for name, node in zip(names, nodes) if name.rstrip('0123456789') == 'Hair'), None)
    meshes, ids, roles = [], [], []
    body_vertices = set()

    def copy_vertices(vertices, part):
        start = len(export.positions)
        for attr in ('positions', 'normals', 'uv1', 'bone_ids', 'weights'):
            setattr(export, attr, np.concatenate([getattr(export, attr), getattr(export, attr)[vertices]]))
        export.uv0 = np.concatenate([export.uv0, part_uvs(export.uv0[vertices], part)])
        return start

    full = is_full(names)
    hairs = hair_styles(dbc_dir, race, sex) if full else None
    for name, node, (_, indices) in zip(names, nodes, export.meshes):
        geosets = (full_geosets_of(name, indices, race, sex, hairs) if full
                   else geosets_of(name, names, indices, race))
        group = name.rstrip('0123456789')
        keep = DECIMATE.get(group) if full and race in DECIMATE_RACES else None
        if keep and geosets not in (None, 'unknown'):
            indices = decimate(export.positions, indices, keep, group in DECIMATE_BORDERS,
                               hairline(export) if group == 'Hair' else None)
        if geosets == 'unknown':
            print(f'  {name}: not a known geoset, left out')
            continue
        if geosets is None:
            continue
        image = image_of(export.gltf['meshes'][node['mesh']]['primitives'][0]['material'])
        if 'eyereflect' in image.name:
            continue
        if group == 'FacialB' and race in TENTACLE_RACES and tentacle_image:
            glow = float(np.mean(np.mod(export.uv0[np.unique(indices)][:, 0], 1.0))) >= TENTACLE_GLOW_U
            pieces = [(TENTACLE_GLOW if glow else TENTACLES, indices)]
        elif group == 'Cloak' and not morph:
            pieces = [(CAPE, indices)]
        elif body_image in (None, image) and is_body(image):
            body_image = image
            tris = indices.reshape(-1, 3)
            centroid = export.uv0[tris].mean(axis=1)
            parts = np.array([part_of(c) for c in centroid])
            pieces = []
            for part in (BODY, HEAD, EXTRA):
                chosen = tris[parts == part]
                if not len(chosen):
                    continue
                if part == BODY:
                    body_vertices.update(np.unique(chosen).tolist())
                    pieces.append((part, chosen.ravel()))
                else:
                    vertices = np.unique(chosen)
                    remap = {int(v): i for i, v in enumerate(vertices)}
                    start = copy_vertices(vertices, part)
                    pieces.append((part, np.array([start + remap[int(v)] for v in chosen.ravel()], np.int64)))
        else:
            if image not in others:
                stem = name.rstrip('0123456789').removesuffix('A').removesuffix('B').removesuffix('C')
                stem = ''.join(c for c in stem if c.isalnum()) or 'Texture'
                taken = set(others.values())
                others[image] = stem if stem not in taken else f'{stem}{len(others)}'
            pieces = [(others[image], indices)]
        if name == HAIR_MESHES.get(race):
            on_tail = joints_under(export, 'Tail')
            split = []
            for role, piece in pieces:
                tris = np.asarray(piece).reshape(-1, 3)
                tail = (on_tail[export.bone_ids[tris]] & (export.weights[tris] > 64)).any(axis=(1, 2))
                split += [(role, tris[tail].ravel(), [0]), (role, tris[~tail].ravel(), [HAIR_GEOSET])]
            pieces = [(role, piece) for role, piece, _ in split if len(piece)]
            geosets_by_piece = [found for _, piece, found in split if len(piece)]
        else:
            geosets_by_piece = [geosets] * len(pieces)
        for (role, piece), geosets in zip(pieces, geosets_by_piece):
            for geoset in geosets:                      # a copy each: submeshes never share triangles
                meshes.append(('', piece))
                ids.append(geoset)
                roles.append(role)
    body_vertices = np.array(sorted(body_vertices), np.int64)
    export.uv0[body_vertices] = part_uvs(export.uv0[body_vertices], BODY)
    export.meshes = meshes

    used_roles = list(dict.fromkeys(roles))
    used_roles.sort(key=lambda r: (r != BODY, r))
    stems = {HEAD: 'Head', EXTRA: 'Extra', TENTACLES: TENTACLES, TENTACLE_GLOW: TENTACLES,
             **{t: t for t in others.values()}}
    stems[BODY] = 'Body'
    item_types = {CAPE: 2} if morph else {BODY: 1, CAPE: 2}   # textures the client supplies
    textures = [{'fileNameInternal': role, 'type': item_types.get(role, 0),
                 'path': '' if role in item_types else f'{hd}\\{model_name}{stems[role]}.blp',
                 'wrap': role not in (BODY, HEAD, EXTRA, CAPE)} for role in used_roles]
    material_order = used_roles
    units = [{'skinSectionIndex': i, 'textureComboIndex': used_roles.index(role), 'textureCount': 1,
              'materialIndex': material_order.index(role), 'priority': 1 if role == TENTACLE_GLOW else 0,
              **({'scroll': TENTACLE_FLOW, 'weight': TENTACLE_GLOW_WEIGHT} if role == TENTACLE_GLOW else {})}
             for i, role in enumerate(roles)]
    head_vertices = sorted({int(v) for (_, piece), role in zip(meshes, roles) if role == HEAD for v in piece})
    attachments, cameras, flags, collision, helpers, speeds = reference(
        reference_path, export, head_vertices, None if morph else stock_helm(race, sex),
        sheath_body(export, [v for (_, piece), geoset in zip(meshes, ids) if geoset in (0, HAIR_GEOSET)
                             for v in np.asarray(piece).ravel()]) if race in SHEATH_FIT else None)
    meta = {
        'textures': textures,
        'textureCombos': list(range(len(used_roles))),
        'materials': [{'flags': m[0], 'blendingMode': m[1]} for m in
                      (OPAQUE if r in (BODY, HEAD, EXTRA) else CAPE_MATERIAL if r == CAPE
                       else GLOW if r == TENTACLE_GLOW else CUT_OUT
                       for r in material_order)],
        'skin': {'textureUnits': units, 'submeshIds': ids},
        'collisionBox': {'min': collision['min'], 'max': collision['max']},
        'collisionSphereRadius': collision['radius'],
    }
    animations = [(anim_id, [(anim_id, v) for v in range(8)]) for anim_id in sorted(flags) if anim_id != 6]
    # The Demon Hunter's animations (Blade Dance, Fel Rush, the glaives: retail's Night Elves have them) in the slots
    # its spell visuals play (retarget_character.ANIMATIONS, as on the old models), for a race whose export has them
    def present(source):
        return all(p in export.animations for p in source) if isinstance(source[0], tuple) else (
            source in export.animations)
    for slot, sources in DEMON_HUNTER_ANIMATIONS:
        found = [s for s in sources if present(s)]
        if found:
            animations = [a for a in animations if a[0] != slot] + [(slot, found)]
            flags[slot] = 0 if slot in DEMON_HUNTER_LOOPS else 1     # once (SEQUENCE_ONCE), but the loops
    used = {part for _, sources in animations for source in sources
            for part in (source if isinstance(source[0], tuple) else (source,)) if part in export.animations}
    for key in [k for k in export.animations if k not in used and k != (1, 0)]:
        del export.animations[key]
    thin_animations(export, used | {(1, 0)} if (1, 0) in export.animations else used)
    add_helpers(export, helpers, used | {(1, 0)} if (1, 0) in export.animations else used)
    files = convert(export_dir, meta, model_name, out_dir, folder, export=export, animations=animations,
                    attachments=attachments, sequence_flags=flags, cameras=cameras, sequence_speeds=speeds)
    result = {f'{folder}\\{f}': out_dir / f for f in files}

    # Textures: the head and extras cut from the body texture (DXT: smoother than 256 colors over a face), the rest
    # as exported (palettized)
    # The body's skin too (retail's: the old one was paler than the head), for the race's CharSections skin rows
    # (patch_characters.py): the left half, 512 x 512, palettized as Blizzard's (the client paints from it).
    written = {}
    with Image.open(body_image) as image:
        for part in (HEAD, EXTRA):
            if part in used_roles:
                written[stems[part]] = blp.encode_dxt(part_texture(image, part))
        skin = image.convert('RGBA').crop((0, 0, image.width // 2, image.height)).resize((SKIN_SIZE, SKIN_SIZE),
                                                                                       Image.LANCZOS)
        skin.putalpha(255)
        if morph:                                   # the body in the model (a creature is not painted)
            body = image.convert('RGBA').crop((0, 0, image.width // 2, image.height))
            body = body.resize((min(HEAD_SIZE, body.width), min(HEAD_SIZE, body.height)), Image.LANCZOS)
            body.putalpha(255)
            written['Body'] = blp.encode_dxt(body)
        else:
            written['Skin'] = blp.encode(skin)
    for image_path, stem in others.items():
        with Image.open(image_path) as image:
            written[stem] = blp.encode(image.convert('RGBA'))
    if TENTACLES in used_roles or TENTACLE_GLOW in used_roles:        # at most 1024 a side (the client's limit)
        with Image.open(tentacle_image) as image:
            image = image.convert('RGBA')
            shrink = min(1.0, HEAD_SIZE / max(image.size))
            image = image.resize((int(image.width * shrink), int(image.height * shrink)), Image.LANCZOS)
            written[TENTACLES] = blp.encode_dxt(image)
    for stem, data in written.items():
        (out_dir / f'{model_name}{stem}.blp').write_bytes(data)
        result[f'{hd}\\{model_name}{stem}.blp'] = out_dir / f'{model_name}{stem}.blp'
    return result


def main():
    args = sys.argv[1:]
    if args[:1] == ['--stock-helms']:
        found = {m.stem: own_helm(m) for m in sorted(Path(args[1]).glob('*.m2'))}
        STOCK_HELMS.write_text(json.dumps({k: v for k, v in found.items() if v}, indent=1) + '\n')
        print(f'{len(found)} models -> {STOCK_HELMS}')
        return
    morph = dbc_dir = None
    if '--morph' in args:
        morph = args[args.index('--morph') + 1]
        del args[args.index('--morph'):args.index('--morph') + 2]
    if '--dbc' in args:
        dbc_dir = args[args.index('--dbc') + 1]
        del args[args.index('--dbc'):args.index('--dbc') + 2]
    if len(args) != 5:
        sys.exit(__doc__)
    for path, file in build(*args, morph=morph, dbc_dir=dbc_dir).items():
        print(f'  {path} ({file.stat().st_size:,} bytes)')


if __name__ == '__main__':
    main()
