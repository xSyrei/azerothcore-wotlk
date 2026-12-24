#!/usr/bin/env python3
"""The Progenitor's Guise: retail's Sepulcher rogue armor (leather, raidrogueprogenitor_d_01) as a cosmetic set in
six colours, from the user's wow.export exports in models/progenitor/.

- Hood (per race and sex) and shoulders: item models (convert_item: wow.export's glTF on creature_gltf_to_m2's
  writer, moved to the bone they hang from as gltf_to_wowexport.py --pivot does), one per colour, each naming its
  colour's texture outright (type 0, as every other Emberforge item model: a type 2 texture named by the display
  drew black in the client). The hood's face glow and the shoulders' wisps are additive and scroll (retail animates
  them); the left shoulder takes a mirror of the right's wisp (the export has it on the right only). Every vertex
  hangs from the root bone (rigid: retail's mantle spikes are chains of bones its physics swings, which 3.3.5a
  lacks; on their bones the spikes broke apart at their joints while the character moved).
- The wisps are retail's two textures, as its material has them: the flow (shoulder_wisp_flow, a tiling noise)
  rising on UV set 1, under the flame (shoulder_wisp, a glow fading out to every edge) held still on UV set 2 as a
  mask, as 3.3.5a's own two-texture batches do (Kil'jaeden's fires: the first layer scrolls, the second, still, a
  border mask; the client moves no second layer: scrolled there, the flow stood still in game). The flame is
  painted into UV set 2's space (wisp_mask) as it lay on UV set 1, which frames it whole on each sheet. Scrolled
  itself, the flame slid off the sheets' upper ends and wrapped: its bright middle ended in a hard line there.
- Textures: retail's alpha is a specular mask, not a cut-out; the client's alpha test (about 88%) punched holes
  through a third of the pieces and ate their edges. The opaque textures are made fully solid, the UV islands'
  colours bled over the empty texture about them (bleed).
- Cloak: retail's cape texture on the HD character model's cape (its UVs retail's).
- The set's skinned pieces (chest plates, pants' flaps, gauntlets, boot cuffs): retail's "collections" model, put
  into each HD character model as geosets (models/collection_armor.py), each colour its own.
- Chest, legs, wrists, hands, waist and feet paint the body (item texture components, as retail's).

COLOURS are the six variants, in the order of their texture file ids; DIFFICULTY names them for
`.cosmetics progue <name>` (src/cosmetics.cpp: CosmeticSets, the same order).
The items (ITEM_FIRST + colour x 10 + slot) are data/sql/db-world/titan_progenitor_set.sql; their item sets
(ITEM_SET_FIRST + colour) the client's ItemSet.dbc (patch_items.py) and itemset_dbc.
"""

from pathlib import Path

import numpy as np
from PIL import Image

import blp

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'models' / 'progenitor'

COLOURS = ['blue', 'dark', 'gold', 'green', 'orange', 'red']
DIFFICULTY = {'blue': 'Normal', 'dark': 'PvP', 'gold': 'Elite', 'green': 'Raid Finder', 'orange': 'Mythic',
              'red': 'Heroic'}
ITEM_FIRST, DISPLAY_FIRST, ITEM_SET_FIRST = 911000, 90300, 960
SET_NAME = "Progenitor's Guise"
HEAD_DIR, SHOULDER_DIR = 'Item\\ObjectComponents\\Head', 'Item\\ObjectComponents\\Shoulder'
COLLECTIONS_DIR = 'Item\\ObjectComponents\\Collections'
HELM_MODEL, SHOULDER_MODEL = 'Helm_Leather_RaidRogueProgenitor_D_01', 'Shoulder_Leather_RaidRogueProgenitor_D_01'
CAPE_DIR, CAPE_TEXTURE = 'Item\\ObjectComponents\\Cape', 'Cape_Leather_RaidRogueProgenitor_D_01'
WISP_SCROLL, GLOW_SCROLL = [0.0, 0.6], [0.12, 0.0]       # texture widths a second (the flow rises, the band drifts)
WISP_FLOW_FLOOR = 0.25                                  # the flow's darkest, of the flame's brightness (its mean: 0.6)
GLOW_STRENGTH = 0.9                                     # the hood's face sparks, over the face's glow
FACE_STRENGTH = 0.6                                     # the face's glow (full: the sparks over it lost in it)
FACE_STRIP = 0.1                                        # the face's UVs span less of the texture's width than this
HOOD_CROWN_GAP = 0.20                                   # the hood's roof over the crown (of the head's height)
HOOD_BACK = 0.15                                        # the hood moved back, of the head's depth
# HelmetGeosetVisData (male, female): retail's raid hoods' (248, 306: hair hidden) with the ears hidden for every
# race (they let a Blood Elf's through the hood); patch_items.py writes them.
HELM_VIS = (960, 961)
HELM_VIS_FROM = (248, 306)
RACES = {'bloodelf': 'Be', 'draenei': 'Dr', 'dwarf': 'Dw', 'gnome': 'Gn', 'human': 'Hu', 'nightelf': 'Ni',
         'orc': 'Or', 'scourge': 'Sc', 'tauren': 'Ta', 'troll': 'Tr'}
# The races whose HD model takes another's pieces (the Void Elf's skeleton is the Blood Elf's).
SAME_AS = {'voidelf': 'bloodelf'}   # (too full for them so far: dress_character)

# Slots: (key, name, InventoryType, icon)
SLOTS = [('head', 'Hood', 1, 'INV_Helmet_08'), ('shoulder', 'Mantle', 3, 'INV_Shoulder_23'),
         ('chest', 'Vest', 5, 'INV_Chest_Leather_03'), ('wrist', 'Bindings', 9, 'INV_Bracer_07'),
         ('hands', 'Grips', 10, 'INV_Gauntlets_21'), ('waist', 'Belt', 6, 'INV_Belt_03'),
         ('legs', 'Legguards', 7, 'INV_Pants_Leather_09'), ('feet', 'Boots', 8, 'INV_Boots_05'),
         ('back', 'Cloak', 16, 'INV_Misc_Cape_18')]
# The body's textures: retail's file id of each colour's first (the belt's) and each piece's place after it. The red
# has no belt of its own (its pieces start one id earlier): it wears the dark's.
COMPONENT_FIRST = {'blue': 3865502, 'dark': 3865516, 'gold': 3865530, 'green': 3865544, 'orange': 3865558,
                   'red': 3865571}
BELT_OF = {'red': 'dark'}
REGIONS = {'AU': 'ArmUpperTexture', 'AL': 'ArmLowerTexture', 'HA': 'HandTexture', 'TU': 'TorsoUpperTexture',
           'TL': 'TorsoLowerTexture', 'LU': 'LegUpperTexture', 'LL': 'LegLowerTexture', 'FO': 'FootTexture'}
# piece -> [(region, offset from COMPONENT_FIRST, gendered)]
PIECES = {
    'waist': [('LU', 0, False)],
    'feet': [('FO', 1, False), ('LL', 2, False)],
    'wrist': [('AL', 3, False)],
    'chest': [('TL', 4, True), ('TU', 6, True), ('AL', 12, False), ('AU', 13, False)],
    'hands': [('AL', 8, False), ('HA', 9, False)],
    'legs': [('LL', 10, False), ('LU', 11, False)],
}
# The geoset group values of each slot's display (collection_armor.GEOSETS, each geosetGroup[0]); the chest's plates
# are the grips' (the client sets nothing from a chest's geosetGroup[1]).
GEOSET_FIELD = {'legs': 0, 'hands': 0, 'feet': 0}
TEXTURE_FIELD = {'AU': 15, 'AL': 16, 'HA': 17, 'TU': 18, 'TL': 19, 'LU': 20, 'LL': 21, 'FO': 22}


def item_id(colour, slot):
    return ITEM_FIRST + COLOURS.index(colour) * 10 + [s[0] for s in SLOTS].index(slot)


def display_id(colour, slot):
    return DISPLAY_FIRST + COLOURS.index(colour) * 10 + [s[0] for s in SLOTS].index(slot)


def component_name(colour, slot, region):
    return f'Leather_RaidRogueProgenitor_{colour.capitalize()}_{slot.capitalize()}_{region}'


def component_source(colour, offset):
    """The PNG of a colour's body texture (offset after its first)."""
    if offset == 0 and colour in BELT_OF:
        colour = BELT_OF[colour]
    file_id = COMPONENT_FIRST[colour] + offset
    return next((SOURCE / 'components').rglob(f'*_{file_id}.png'))


def displays(valid_vis=HELM_VIS):
    """ItemDisplayInfo rows: (id, {field: value or string}) for patch_items.py."""
    from collection_armor import VALUE_FIRST
    rows = []
    for colour in COLOURS:
        c = COLOURS.index(colour)
        for slot, _, _, icon in SLOTS:
            row = {5: icon}
            cap = colour.capitalize()
            if slot == 'head':
                row.update({1: f'{HELM_MODEL}_{cap}.mdx', 13: valid_vis[0], 14: valid_vis[1]})
            elif slot == 'shoulder':
                row.update({1: f'L{SHOULDER_MODEL}_{cap}.mdx', 2: f'R{SHOULDER_MODEL}_{cap}.mdx'})
            elif slot == 'back':
                row.update({3: f'{CAPE_TEXTURE}_{cap}'})
            for region, _, _ in PIECES.get(slot, []):
                row[TEXTURE_FIELD[region]] = component_name(colour, slot, region)
            if slot in GEOSET_FIELD:
                row[7 + GEOSET_FIELD[slot]] = VALUE_FIRST + c
            rows.append((display_id(colour, slot), row))
    return rows


def mirrored_wisp(right_dir, left):
    """The right shoulder's wisp (its last mesh) mirrored onto the left export (left/right is M2's y): appended to its
    vertex pool, about the left's root pivot as it was about the right's."""
    import creature_gltf_to_m2 as c2m
    right = c2m.Export(right_dir)
    _, idx = right.meshes[-1]
    verts = np.unique(idx)
    remap = {v: i + len(left.positions) for i, v in enumerate(verts)}
    flip = np.array([1.0, -1.0, 1.0])
    left.positions = np.concatenate([left.positions, (right.positions[verts] - root_pivot(right)) * flip
                                     + root_pivot(left)])
    left.normals = np.concatenate([left.normals, right.normals[verts] * flip])
    for attr in ('uv0', 'uv1', 'bone_ids', 'weights'):
        setattr(left, attr, np.concatenate([getattr(left, attr), getattr(right, attr)[verts]]))
    tris = np.vectorize(remap.get)(idx).reshape(-1, 3)[:, ::-1].ravel()     # mirrored: the winding turned back
    left.meshes.append((right.meshes[-1][0], tris.astype(np.int64)))


def without_shell(export):
    """An export without its retail "gold" material's mesh (the hood's Geoset2, the mantle's Geoset0): a shell of one
    colour (its UVs a tiny patch) that retail leaves hidden."""
    export.meshes = [(name, index) for name, index in export.meshes if not name.endswith('_gold')]


def root_pivot(export):
    """The point the item hangs from: the pivot of its root bone's parent node (the attachment), M2 axes."""
    import creature_gltf_to_m2 as c2m
    nodes = export.gltf['nodes']
    joint = export.gltf['skins'][0]['joints'][0]
    parent = next((n for n in nodes if joint in n.get('children', [])), None)
    return c2m.to_m2(np.array((parent or {}).get('translation', [0.0, 0.0, 0.0])))


def convert_item(export_dir, name, folder, textures, out_dir, origin=None, extend=None, scale=None):
    """A static item model (a hood, a shoulder) from wow.export's glTF. textures: per mesh (in the export's order),
    (texture path, glow?, scroll or None), or (layers, glow?, None): a batch of two textures, layers [(texture path,
    UV set 0 or 1, scroll or None)], UV set 0's first (the client multiplies them, and scrolls only the first).
    origin: the export's point that is the model's origin (M2 axes), else its root bone's pivot. extend(export):
    meshes added first. scale: the attachment's own scale (its helper bone's), taken back out. Every vertex hangs
    from the root bone: nothing of the item moves on its own. The model's files (name -> bytes)."""
    import creature_gltf_to_m2 as c2m
    export = c2m.Export(export_dir)
    if extend:
        extend(export)
    # Rigid: retail's mantle has its spikes on chains of bones of their own, which its physics swings (they have no
    # keys); the 3.3.5a client has no physics, and the spikes broke apart at their joints while the character moved.
    export.bone_ids = np.zeros_like(export.bone_ids)
    export.weights = np.zeros_like(export.weights)
    export.weights[:, 0] = 255
    pivot = root_pivot(export) if origin is None else origin
    export.positions = export.positions - pivot
    export.pivots = export.pivots - pivot
    if scale is not None:
        export.positions = export.positions / scale
        export.pivots = export.pivots / scale
        normals = export.normals * scale
        export.normals = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-6)
    export.animations = {(0, 0): (1000, {})}
    layered = [t if isinstance(t, list) else [(t, 0, scroll)] for t, _, scroll in textures]
    paths = sorted({path for layers in layered for path, _, _ in layers})
    # Wrapped: retail's hood has its UVs at 1-2 and 2-3 (a repeat of the texture); clamped, they sampled the corner,
    # clear, and the alpha test took the whole hood away (only its glow, at 0-1, showed).
    meta = {'textures': [{'fileNameInternal': f't{i}', 'path': p, 'wrap': True} for i, p in enumerate(paths)],
            'materials': [{'flags': 0x4, 'blendingMode': 1}, {'flags': 0x1 | 0x4 | 0x10, 'blendingMode': 4}],
            'textureCombos': list(range(len(paths))),
            'skin': {'textureUnits': [{'skinSectionIndex': i, 'textureComboIndex': paths.index(layers[0][0]),
                                       'textureCount': 1, 'materialIndex': int(glow), 'priority': int(glow),
                                       **({'layers': [{'texture': paths.index(path), 'uvSet': uv,
                                                       **({'scroll': sc} if sc else {})}
                                                      for path, uv, sc in layers]} if len(layers) > 1
                                          else {'scroll': layers[0][2]} if layers[0][2] else {})}
                                      for i, (layers, (_, glow, _)) in enumerate(zip(layered, textures))]}}
    lo, hi = export.positions.min(axis=0), export.positions.max(axis=0)
    meta['collisionBox'] = {'min': [float(v) for v in lo], 'max': [float(v) for v in hi]}
    meta['collisionSphereRadius'] = float(np.linalg.norm(hi - lo) / 2)
    files = c2m.convert(export_dir, meta, name, out_dir, folder, export=export, animations=[(0, [(0, 0)])],
                        attachments=[], sequence_flags={})
    return {f: (Path(out_dir) / f).read_bytes() for f in files}


def bleed(rgba, islands, steps=64):
    """The islands' colours carried out over the empty texture around them (each empty pixel takes the average of
    its filled neighbours, ring by ring), so filtering and smaller mip levels at an island's edge blend with its own
    colour, not the black around it (black seams)."""
    rgb = rgba[..., :3].astype(np.float64) * islands[..., None]
    filled = islands.astype(np.float64)
    for _ in range(steps):
        if filled.all():
            break
        total = np.zeros_like(rgb)
        count = np.zeros_like(filled)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            total += np.roll(rgb * filled[..., None], (dy, dx), (0, 1))
            count += np.roll(filled, (dy, dx), (0, 1))
        grow = (filled == 0) & (count > 0)
        rgb[grow] = total[grow] / count[grow][:, None]
        filled[grow] = 1.0
    out = rgba.copy()
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return out


def dimmed(png, strength):
    """An additive texture at strength of its brightness (its alpha: the client's additive blend weighs by it)."""
    with Image.open(png) as image:
        rgba = np.array(image.convert('RGBA'))
    rgba[..., 3] = (rgba[..., 3] * strength).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def wisp_flow(png, floor=WISP_FLOW_FLOOR):
    """The wisps' flow, under their flame (the client multiplies the two): white, its noise in the alpha
    from floor up (retail's own a dim lilac, its alpha mostly faint: multiplied in, the flame all but went out)."""
    with Image.open(png) as image:
        rgba = np.array(image.convert('RGBA'))
    noise = np.minimum(rgba[..., 3] / 255.0 / np.percentile(rgba[..., 3] / 255.0, 95), 1.0)
    rgba[..., :3] = 255
    rgba[..., 3] = np.rint(255 * (floor + (1 - floor) * noise)).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def wisp_mask(export_dir, png, size=256):
    """The wisps' flame as their still mask on UV set 2: each texel of it the flame where the sheets (the export's
    last mesh) have it on UV set 1 (the flame's own layout), clear off the sheets."""
    import creature_gltf_to_m2 as c2m
    export = c2m.Export(export_dir)
    with Image.open(png) as image:
        flame = np.array(image.convert('RGBA')).astype(np.float64)
    out = np.zeros((size, size, 4))
    covered = np.zeros((size, size), bool)
    for tri in export.meshes[-1][1].reshape(-1, 3):
        dst = export.uv1[tri] * size - 0.5                 # texel centres
        src = export.uv0[tri]
        lo = np.maximum(np.floor(dst.min(axis=0)).astype(int), 0)
        hi = np.minimum(np.ceil(dst.max(axis=0)).astype(int), size - 1)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        (x0, y0), (x1, y1), (x2, y2) = dst
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        w1 = ((gx - x0) * (y2 - y0) - (x2 - x0) * (gy - y0)) / area
        w2 = ((x1 - x0) * (gy - y0) - (gx - x0) * (y1 - y0)) / area
        w0 = 1 - w1 - w2
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        uv = w0[..., None] * src[0] + w1[..., None] * src[1] + w2[..., None] * src[2]
        px = np.clip(np.rint(uv * flame.shape[1::-1] - 0.5).astype(int), 0, np.array(flame.shape[1::-1]) - 1)
        out[gy[inside], gx[inside]] = flame[px[..., 1][inside], px[..., 0][inside]]
        covered[gy[inside], gx[inside]] = True
    rgba = out.astype(np.uint8)
    rgba = bleed(rgba, covered)                            # colour about the sheets, still clear
    rgba[~covered, 3] = 0
    return Image.fromarray(rgba, 'RGBA')


def encode(png, size=None, opaque=False):
    """opaque: fully solid. Retail's alpha is a specular mask, and the empty texture about the UV islands clear: the
    client's alpha test (about 88%) cut holes through the pieces, and their edges and smaller mip levels away (the
    islands' edges blend with the clear). The islands' colours are bled out over the empty texture, alpha 255."""
    with (png if isinstance(png, Image.Image) else Image.open(png)) as image:
        image = image.convert('RGBA')
        if size and image.size != size:
            image = image.resize(size, Image.LANCZOS)
        if opaque:
            rgba = np.array(image)
            rgba = bleed(rgba, rgba[..., 3] >= 32)
            rgba[..., 3] = 255
            image = Image.fromarray(rgba, 'RGBA')
        return blp.encode(image)


def client_files(tmp):
    """(client path, bytes) of the set's models and textures (patch-6's models)."""
    import json
    tmp = Path(tmp)
    out = []
    glow = f'{HEAD_DIR}\\{HELM_MODEL}_Glow.blp'
    wisp = f'{SHOULDER_DIR}\\{SHOULDER_MODEL}_Wisp.blp'
    flow = f'{SHOULDER_DIR}\\{SHOULDER_MODEL}_WispFlow.blp'
    for colour in COLOURS:
        cap = colour.capitalize()
        hood = f'{HEAD_DIR}\\{HELM_MODEL}_{cap}.blp'
        face = f'{HEAD_DIR}\\{HELM_MODEL}_{cap}_Face.blp'
        for race, prefix in RACES.items():
            for sex in ('male', 'female'):
                source = SOURCE / 'helm' / f'{race}_{sex}'
                name = f'{HELM_MODEL}_{cap}_{prefix}{sex[0].upper()}'
                # By the meshes' retail material (their order is the race's own): the hood (Geoset0) the colour's
                # texture; its face (Geoset1: the hood's material, on a thin strip of its texture, a gradient fading
                # out in its alpha) that strip glowing, as retail draws it: unlit and additive, from the texture with
                # its alpha kept (drawn as the hood, lit from inside the hood, it was a dark grey sheet); the face's
                # sparks (Helm2) the glow. Geoset2 (retail's "gold"
                # material) is an alternate shell retail does not show: drawn, it covered the hood, black
                # (without_shell).
                import creature_gltf_to_m2 as c2m
                export = c2m.Export(source)
                without_shell(export)
                textures = [(glow, 1, GLOW_SCROLL) if 'raidpriest' in material
                            else (face, 1, None) if np.ptp(export.uv0[np.unique(index)][:, 0]) < FACE_STRIP
                            else (hood, 0, None)
                            for material, index in export.meshes]
                roof = export.positions[np.unique(np.concatenate([index for _, index in export.meshes]))][:, 2].max()
                origin, scale = helm_origin(race, sex, roof)
                for f, data in convert_item(source, name, HEAD_DIR, textures, tmp / name, origin,
                                            extend=without_shell, scale=scale).items():
                    out.append((f'{HEAD_DIR}\\{f}', data))
        mantle = f'{SHOULDER_DIR}\\{SHOULDER_MODEL}_{cap}.blp'
        # The mantle (Geoset1) and its wisp (Shoulders2; the left's a mirror of the right's): the flow rising on UV
        # set 1 (the scrolling layer first: the client scrolls no other), under the flame still on UV set 2 (the
        # whole of it on each sheet, faded out to the sheet's edges). Geoset0 (retail's "gold" material) is a
        # hidden shell, as the hood's: drawn, it stained the plates black.
        textures = [(mantle, False, None), ([(flow, 0, WISP_SCROLL), (wisp, 1, None)], True, None)]
        for side, folder in (('L', 'left'), ('R', 'right')):
            name = f'{side}{SHOULDER_MODEL}_{cap}'

            def extend(export, side=side):
                without_shell(export)
                if side == 'L':
                    mirrored_wisp(SOURCE / 'shoulder' / 'right', export)
            for f, data in convert_item(SOURCE / 'shoulder' / folder, name, SHOULDER_DIR, textures, tmp / name,
                                        extend=extend).items():
                out.append((f'{SHOULDER_DIR}\\{f}', data))
        out.append((hood, encode(SOURCE / 'textures' / f'hood_{colour}.png', opaque=True)))
        out.append((face, encode(dimmed(SOURCE / 'textures' / f'hood_{colour}.png', FACE_STRENGTH))))
        out.append((mantle, encode(SOURCE / 'textures' / f'shoulder_{colour}.png', opaque=True)))
        out.append((f'{CAPE_DIR}\\{CAPE_TEXTURE}_{cap}.blp', encode(SOURCE / 'textures' / f'cape_{colour}.png')))
        out.append((collections_texture(colour),
                    encode(SOURCE / 'textures' / f'collections_{colour}.png', opaque=True)))
        for slot, pieces in PIECES.items():
            for region, offset, gendered in pieces:
                name = component_name(colour, slot, region)
                folder = f'Item\\TextureComponents\\{REGIONS[region]}'
                if gendered:
                    for sex in ('m', 'f'):
                        file_id = COMPONENT_FIRST[colour] + offset + (1 if sex == 'm' else 0)
                        png = next((SOURCE / 'components').rglob(f'*_{file_id}.png'))
                        out.append((f'{folder}\\{name}_{sex.upper()}.blp', encode(png)))
                else:
                    out.append((f'{folder}\\{name}_U.blp', encode(component_source(colour, offset))))
    out.append((glow, encode(dimmed(SOURCE / 'textures' / 'hood_glow.png', GLOW_STRENGTH))))
    out.append((wisp, encode(wisp_mask(SOURCE / 'shoulder' / 'right', SOURCE / 'textures' / 'shoulder_wisp.png'))))
    out.append((flow, encode(wisp_flow(SOURCE / 'textures' / 'shoulder_wisp_flow.png'))))
    return out


def helm_origin(race, sex, roof):
    """Where the hood's origin is, in its export: the HD models' helm point (character_gltf_to_m2.py: fitted for the
    old helms) is the head joint, at the skull's base, and retail's hood has its own origin. So the hood is placed on
    the head: across, by the head's middle (its skin's box, head joint and below), HOOD_BACK of its depth back (the
    back of the head showed behind it); up, its roof (roof: the hood's
    highest point in the export) HOOD_CROWN_GAP of the head's height over the crown (centred on the
    head's middle, it sat a tenth of a yard high and stopped at the chin; retail's drapes onto the chest).
    The helm point hangs from a helper bone whose scale fits the old helms (made for the old heads) to the new head;
    retail's hood is made for the new head already, so that scale is returned to be taken back out (it was twice the
    size): (origin, scale)."""
    import struct
    import collection_armor as ca
    folder = HERE / 'models' / 'characters_hd' / f'{race}_{sex}'
    m2 = next(folder.glob('*.m2')).read_bytes()
    skin = next(folder.glob('*00.skin')).read_bytes()
    count, offset = struct.unpack_from('<2I', m2, 0xF0)
    point, helper = next((np.array(struct.unpack_from('<3f', m2, offset + i * 40 + 8)),
                          struct.unpack_from('<H', m2, offset + i * 40 + 4)[0]) for i in range(count)
                         if struct.unpack_from('<I', m2, offset + i * 40)[0] == 11)
    count, offset = struct.unpack_from('<2I', m2, ca.BONES)
    bone = offset + helper * ca.BONE_SIZE
    pivot = np.array(struct.unpack_from('<3f', m2, bone + 76))
    scale = np.ones(3)
    values, at = struct.unpack_from('<2I', m2, bone + 68)       # the scale track's values (one key)
    if values and struct.unpack_from('<I', m2, at)[0]:
        scale = np.array(struct.unpack_from('<3f', m2, struct.unpack_from('<I', m2, at + 4)[0]))
    point = pivot + scale * (point - pivot)                     # where the helm point is, the bone's scale on it
    _, parents = ca.character_bones(m2)
    count, offset = struct.unpack_from('<2I', m2, ca.BONES)
    head = next(i for i in range(count) if struct.unpack_from('<i', m2, offset + i * ca.BONE_SIZE)[0] == 6)
    under = set()
    for bone in range(len(parents)):
        b = bone
        while b >= 0 and b != head:
            b = parents[b]
        if b == head:
            under.add(bone)
    count, offset = struct.unpack_from('<2I', m2, ca.VERTICES)
    vertices = np.frombuffer(m2, np.dtype([('pos', '<f4', 3), ('w', 'u1', 4), ('b', 'u1', 4), ('n', '<f4', 3),
                                           ('uv', '<f4', 4)]), count, offset)
    lookup = np.frombuffer(skin, '<u2', struct.unpack_from('<I', skin, 4)[0], struct.unpack_from('<I', skin, 8)[0])
    count, offset = struct.unpack_from('<2I', skin, 0x1C)
    body = set()
    for i in range(count):
        section = struct.unpack_from('<10H', skin, offset + i * 48)
        if section[0] == 0:
            body.update(lookup[section[2]:section[2] + section[3]].tolist())
    body = np.array(sorted(body))
    strongest = vertices['b'][body, np.argmax(vertices['w'][body], axis=1)]
    pts = vertices['pos'][body[np.isin(strongest, list(under))]]
    middle = (pts.min(axis=0) + pts.max(axis=0)) / 2
    up = pts.max(axis=0)[2] + HOOD_CROWN_GAP * (pts.max(axis=0)[2] - pts.min(axis=0)[2]) - roof
    back = HOOD_BACK * (pts.max(axis=0)[0] - pts.min(axis=0)[0])
    return point - np.array([middle[0] - back, 0.0, up]), scale


def collections_texture(colour):
    return f'{COLLECTIONS_DIR}\\Collections_Leather_RaidRogueProgenitor_D_01_{colour.capitalize()}.blp'


def dress_character(race, sex, m2, skin):
    """An HD character model with the set's skinned pieces (unchanged for a race without them, or whose skin is too
    full for them: a section starts at a 16 bit index, and the Void Elf's skin is near that already)."""
    from collection_armor import add_collection
    source = SOURCE / 'collections' / f'{SAME_AS.get(race.lower(), race.lower())}_{sex.lower()}'
    if not source.is_dir():
        return m2, skin
    try:
        return add_collection(m2, skin, source, [collections_texture(c) for c in COLOURS])
    except OverflowError as error:
        print(f'Progenitor pieces left off {race} {sex}: {error}')
        return m2, skin
