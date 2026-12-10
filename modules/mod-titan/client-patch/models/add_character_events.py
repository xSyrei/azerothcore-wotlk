#!/usr/bin/env python3
"""Give an HD character model (version 264) the events of Blizzard's 3.3.5a model of the same race and gender.

The HD models are built without events (the M2's named points: $CSL and $CSR, the hands a spell is cast
from, $CAH, $CST, $FSD and the other footstep, sound and spell points). Without them the client launches
every missile (Arcane Missiles, Frostbolt) from the model's origin, at the character's feet.

Each event is copied from the old model:
- its bone is the HD bone with the same key bone ($CSL, $CSR, $BTH, Head...); an event on a bone that has
  none goes up its parents to the first that has one (the origin if none does);
- its position keeps its offset from that bone's pivot, scaled by the models' heights (to the head);
- its timestamps per sequence are the old model's for the same animation (and variation, else the first),
  stretched to the HD sequence's length. Only sequences kept in the model files have them; the others
  (in .anim files) get none, as their data is not in the .m2.

The HD models' $CSR and $CSL bones (the key bones a spell is cast from) are also broken: they sit at the
origin, unanimated, under a helper bone. Each is moved to its hand: the parent and rest point of the
model's HandRight or HandLeft attachment (whose bone is placed by its translation, its pivot being 0).

The events go after the end of the file and the header points at them; nothing else moves.

Usage: python3 add_character_events.py <HD model.m2> <3.3.5a model.m2> [<out.m2>]   (default: in place)
"""

import struct
import sys

import numpy as np

from retarget_character import KEY_BONES, TRACK, Model, arr

EVENT = struct.Struct('<4sIHH3fHhII')
EVENTS = 0x100
SEQUENCE_IN_MODEL = 0x20
ATTACHMENTS = 0xF0
CAST_BONES = (('$CSR', 1), ('$CSL', 2))     # key bone, its hand's attachment (HandRight, HandLeft)


def key_bone_of(model, bone):
    """The first bone from `bone` up its parents that is a key bone, or -1 (the origin)."""
    while bone >= 0:
        if model.key_bones[bone] >= 0:
            return bone
        bone = model.parents[bone]
    return -1


def rest_point(model, bone, position):
    """Where a point of a bone is in the model at rest: a bone with a pivot of 0 is placed by its translation
    (its first key of the first sequence)."""
    if any(abs(model.pivots[bone]) > 1e-4):
        return np.array(position)
    _, _, _, _, count, values = TRACK.unpack_from(model.data, model.bone_track(bone, 0))
    if not count or not arr(model.data, values)[0]:
        return np.array(position)
    return np.add(position, struct.unpack_from('<3f', model.data, arr(model.data, values)[1]))


def fix_cast_bones(model):
    count, offset = arr(model.data, ATTACHMENTS)
    attachments = {}
    for i in range(count):
        ident, bone = struct.unpack_from('<IH', model.data, offset + 40 * i)
        attachments[ident] = (bone, struct.unpack_from('<3f', model.data, offset + 40 * i + 8))
    for name, ident in CAST_BONES:
        bone = model.key_bones.index(KEY_BONES.index(name))
        hand, position = attachments[ident]
        point = rest_point(model, hand, position)
        model.parents[bone] = model.parents[hand]
        model.pivots[bone] = point
        struct.pack_into('<h', model.data, model.bones_at + 88 * bone + 8, model.parents[hand])
        struct.pack_into('<3f', model.data, model.bones_at + 88 * bone + 76, *point)


def add_events(hd, old):
    if arr(hd.data, EVENTS)[0]:
        raise ValueError('the model already has events')
    head = KEY_BONES.index('Head')
    scale = hd.pivots[hd.key_bones.index(head), 2] / old.pivots[old.key_bones.index(head), 2]
    by_animation = {}
    for i, s in enumerate(old.sequences):
        if s[4] & SEQUENCE_IN_MODEL:
            by_animation.setdefault((s[0], s[1]), i)
    count, offset = arr(old.data, EVENTS)
    records = []
    for e in range(count):
        ident, data, bone, unk, x, y, z, interp, global_seq, n, times_at = EVENT.unpack_from(old.data, offset + 36 * e)
        anchor = key_bone_of(old, bone)
        if anchor < 0:
            new_bone, old_pivot, new_pivot = 0, old.pivots[0], hd.pivots[0]
        else:
            new_bone = hd.key_bones.index(old.key_bones[anchor]) if old.key_bones[anchor] in hd.key_bones else 0
            old_pivot, new_pivot = old.pivots[anchor], hd.pivots[new_bone]
        position = new_pivot + ((x, y, z) - old_pivot) * scale
        per_sequence = []
        for s in hd.sequences:
            source = by_animation.get((s[0], s[1]), by_animation.get((s[0], 0)))
            if source is None or not s[4] & SEQUENCE_IN_MODEL or source >= n:
                per_sequence.append([])
                continue
            times, at = arr(old.data, times_at + 8 * source)
            stretch = s[2] / max(1, old.sequences[source][2])
            per_sequence.append([round(t * stretch) for t in struct.unpack_from(f'<{times}I', old.data, at)])
        records.append((ident, data, new_bone, unk, position, interp, global_seq, per_sequence))
    # Timestamps first, then each event's array of per-sequence arrays, then the events
    headers = []
    for record in records:
        arrays = []
        for times in record[7]:
            arrays.append((len(times), hd.append(struct.pack(f'<{len(times)}I', *times)) if times else 0))
        headers.append(hd.append(b''.join(struct.pack('<II', *a) for a in arrays)))
    events = b''
    for record, at in zip(records, headers):
        ident, data, bone, unk, position, interp, global_seq, per_sequence = record
        events += EVENT.pack(ident, data, bone, unk, *position, interp, global_seq, len(per_sequence), at)
    struct.pack_into('<II', hd.data, EVENTS, len(records), hd.append(events))
    return len(records)


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    target = sys.argv[3] if len(sys.argv) == 4 else sys.argv[1]
    hd = Model(open(sys.argv[1], 'rb').read())
    old = Model(open(sys.argv[2], 'rb').read())
    fix_cast_bones(hd)
    added = add_events(hd, old)
    with open(target, 'wb') as f:
        f.write(hd.data)
    print(f'{target}: {added} events')


if __name__ == '__main__':
    main()
