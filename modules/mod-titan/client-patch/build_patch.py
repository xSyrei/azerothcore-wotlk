#!/usr/bin/env python3
"""Build Emberforge's game client patch, split by how often each part changes:

- dist/patch-enUS-4.MPQ (installed as Data\\enUS\\patch-enUS-4.MPQ): the DBC tables, icons and UI files, which
  change with almost every update. It is a language patch: the client reads its DBC tables from the language
  archives, which outrank patches placed directly in Data\\.
- dist/patch-5.MPQ (installed as Data\\patch-5.MPQ): the spell effect models, their textures and the spell sounds,
  which change when new visuals are added.
- dist/patch-6.MPQ (installed as Data\\patch-6.MPQ): the custom models (items, creatures, the login scene, mount and
  NPC textures), which rarely change.
- dist/patch-4.MPQ (installed as Data\\patch-4.MPQ): the HD character models.

Everything in patch-4/5/6 sits at Emberforge's own paths, so which archive outranks which never matters for them,
except the edited map tiles in patch-6 (maps/, build_northshire_yard.py), which replace the client's own: patch-6
outranks the client's patch-3. Seething Grotto's map (maps/World/Maps/SeethingGrotto/, build_seething_grotto.py) is
new. An archive is only rewritten when its bytes change, so an update leaves the others alone (git and the launcher
both compare the file).

What goes in:

- DBFilesClient: ChrClasses / CharBaseInfo (Hero class, patch_hero_class.py),
  Item / ItemDisplayInfo / ItemSet / ItemExtendedCost / CurrencyTypes (custom items, Firepit Tier II's tier sets,
  the Emberspark token's prices and Currency tab entry: patch_items.py),
  ItemRandomSuffix and SpellItemEnchantment
  (Leveling Scaled gear, Fireforged gear: patch_scaled_gear.py), Spell / SpellIcon / SpellVisual /
  SpellVisualKit / SpellVisualEffectName (Emberforge's own spells, the Demon Hunter's, patch_spells.py),
  SpellCategory (the abilities' own cooldown categories: cooldown_groups.py, from patch_spells.py)
  ChrRaces / Faction / SkillRaceClassInfo / SkillLineAbility / NameGen / EmotesTextSound / VocalUISounds (the Void
  Elf, race 9, and its customization rows: patch_void_elf.py)
- spell effect models (Spells\\Emberforge: trails and the Eye Beam beam, models/spell_effects.py, from spells/*.png)
- spell sounds (Sound\\Spells\\Emberforge, from sounds/*.wav)
- custom models converted from wow.export exports (models/, see MODELS below)
- character models with the Demon Hunter's animations added (models/retarget_character.py, see CHARACTERS below)
- animated creature models from wow.export glTF exports (models/creature_gltf_to_m2.py, see CREATURES below),
  with their CreatureModelData / CreatureDisplayInfo rows (patch_creatures.py)
- the login screen scene, the Seat of the Pantheon (models/build_login_scene.py)
- inventory icons (icons/*.png) and spell icons (icons/spells/*.png)
- the login screen: interface/GlueXML/* (Hero text, retail-style character creation) and its art
  (interface/art/*.png, made by interface/make_art.py)
- the spellbook's class tabs: interface/FrameXML/SpellBookFrame.* (patched) and EmberforgeSpellClasses.lua
  (interface/spell_classes.py)
- the stable window: interface/FrameXML/PetStable.lua (patched: a Hero's tamed beast is a hunter's pet)
- the Emberforge add-ons always on: interface/GlueXML/AddonList.lua and interface/FrameXML/EmberforgeAddOns.lua
- Dungeon and Raid Difficulty in the portrait's menu from level 60: interface/FrameXML/EmberforgeDifficulty.lua

Usage: python3 build_patch.py <dir with the original 3.3.5a DBCs>
(e.g. `docker cp ac-worldserver:/azerothcore/env/dist/data/dbc ./dbc`)
"""

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'models'))
sys.path.insert(0, str(HERE / 'interface'))

from PIL import Image  # noqa: E402

import angel_wings  # noqa: E402
import blp  # noqa: E402
import build_login_scene  # noqa: E402
import creature_gltf_to_m2  # noqa: E402
import make_mpq  # noqa: E402
import retarget_character  # noqa: E402
import spell_classes  # noqa: E402
import patch_spells  # noqa: E402
import progenitor_set  # noqa: E402
import spell_effects  # noqa: E402
import suite_effect  # noqa: E402
import wowexport_to_m2  # noqa: E402

# (wow.export folder, exported model name, Emberforge model name, client folder)
MODELS = [
    ('models/veridus/source', 'sword_1h_artifactskywall_d_06', 'Sword_1H_Veridus', 'Item\\ObjectComponents\\Weapon'),
    # The Keeper of the Ember's top hat (gltf_to_wowexport.py made its OBJ from wow.export's glTF)
    ('models/gilneashat/source', 'helm_cloth_gilneashat_a_01_dwm', 'Helm_Cloth_EFTopHat_DwM',
     'Item\\ObjectComponents\\Head'),
]
# (wow.export glTF folder, Emberforge model name, client folder, options): the Demon Hunter's demon forms, and
# their Blade Dance variants (the dance in every stance and movement animation; the base form's textures)
BLADE_DANCE = {'replace': creature_gltf_to_m2.BLADE_DANCE_EVERYWHERE,
               'move_speeds': creature_gltf_to_m2.BLADE_DANCE_SPEEDS}
# A cat's own animations (3.3.5a has them too: the Cat Form plays them), and its stealth, rest and emotes.
CAT_ANIMATIONS = {anim: [(anim, 0)] for anim in (9, 50, 55, 60, 61, 69, 96, 97, 98, 99, 100, 101, 118, 119, 120,
                                                 143, 170, 171, 172, 173, 174, 175, 187, 223, 225)}
# A flying mount's animations: retail's mount flight (MountFlightIdle 548, Backwards 550, Left 552, Right 554, Run 556,
# Sprint 558, Walk 560, WalkBackwards 562, Start 564, Land 572, LandRun 574) on 3.3.5a's Fly variants (AnimationData
# 229 on: FlyStand, FlyWalk, FlyRun, ...) and its Fly (135) and Hover (193); and the drake's other ground ones.
VANQUISHER_ANIMATIONS = {
    9: [(9, 0)], 92: [(92, 0)], 93: [(93, 0)], 94: [(94, 0)], 118: [(118, 0)], 183: [(183, 0)], 184: [(184, 0)],
    193: [(548, 0), (548, 1)], 229: [(548, 0), (548, 1)], 135: [(556, 0), (556, 1)], 234: [(556, 0), (556, 1)],
    233: [(560, 0)], 242: [(562, 0)], 240: [(552, 0)], 241: [(554, 0)], 321: [(554, 0)], 322: [(552, 0)],
    372: [(558, 0), (558, 1)], 236: [(564, 0)], 200: [(572, 0)], 429: [(572, 0)], 416: [(574, 0)],
}
# Their move speeds (yards a second the animation is made for): flight at the 310% mount's 28.7.
VANQUISHER_SPEEDS = {92: 7.0, 93: 7.0, 135: 28.7, 234: 28.7, 372: 28.7, 321: 28.7, 322: 28.7, 233: 2.5, 242: 4.5,
                     240: 7.0, 241: 7.0}
# Its attachments (M2 axes, yards): the rider on the saddle's seat (0, the mount point), and the head's, breath's and
# name's on their bones.
VANQUISHER_ATTACHMENTS = [(0, 'Chest', (0.75, 0.0, 2.95)), (11, 'Head', (2.12, 0.0, 3.3)),
                          (17, '_Breath', (3.25, 0.0, 3.07)), (18, '_Name', (0.14, 0.0, 5.03)),
                          (19, 'Root', (0.0, 0.0, 0.0)), (20, 'Head', (2.12, 0.0, 3.13))]
# The Zereth Overseer's flight: the same Fly slots on retail's mount flight (its export has no LandRun, 574: Land
# plays there too), its MountSpecial and strafing runs; its walk, run, jumps and swimming are ANIMATIONS' own.
ZERETH_ANIMATIONS = {
    92: [(92, 0)], 93: [(93, 0)], 94: [(94, 0)],
    193: [(548, 0)], 229: [(548, 0)], 135: [(556, 0)], 234: [(556, 0)], 233: [(560, 0)], 242: [(562, 0)],
    240: [(552, 0)], 241: [(554, 0)], 321: [(554, 0)], 322: [(552, 0)], 372: [(558, 0)], 236: [(564, 0)],
    200: [(572, 0)], 429: [(572, 0)], 416: [(572, 0)],
}
# Its attachments: the rider on the seat in its open top (on its body's bone, Head: retail's seat helper, bone 46),
# the base on the ground under it (it hovers), the head's on its brow, the breath's and name's on their bones.
ZERETH_ATTACHMENTS = [(0, 'Head', (0.04, 0.0, 1.81)), (11, 'Head', (1.06, 0.0, 2.98)),
                      (17, '_Breath', (1.99, 0.0, 1.04)), (18, '_Name', (0.36, 0.0, 4.38)),
                      (19, 'Main', (0.0, 0.0, 0.0)), (20, 'Head', (1.06, 0.0, 2.98))]
CREATURES = [
    # The Firepit's end-of-run cache (retail's challenge chest, a gameobject: patch_creatures.GAMEOBJECTS), its open,
    # opened and close animations; Closed is its Stand.
    ('models/firepit_cache', 'FirepitCache', 'World\\Emberforge',
     {'meta': 'firepit_cache.json', 'replace': {146: [(146, 0)], 147: [(0, 0)], 148: [(148, 0)], 149: [(149, 0)]}}),
    ('models/demonhunter_meta/male', 'DHMetaMale', 'Creature\\DemonHunterMeta', {}),
    ('models/demonhunter_meta/female', 'DHMetaFemale', 'Creature\\DemonHunterMeta', {}),
    ('models/demonhunter_meta/male', 'DHMetaMaleBladeDance', 'Creature\\DemonHunterMeta',
     dict(BLADE_DANCE, texture_name='DHMetaMale')),
    ('models/demonhunter_meta/female', 'DHMetaFemaleBladeDance', 'Creature\\DemonHunterMeta',
     dict(BLADE_DANCE, texture_name='DHMetaFemale')),
    # Chi-Ji, the Red Crane (Invoke Chi-Ji's guardian); its meta data written by hand (see the file)
    ('models/chiji', 'ChiJi', 'Creature\\ChiJi', {'meta': 'monk_chiji_low.json'}),
    # The Flame Cat and the Ice Cat, the Cat Form of a Hero bound to Ember's Wrath or Whitefang (retail's Archdruid
    # of the Flame; the Ice Cat its blue skin): their cat animations, meta data written by hand
    ('models/flamecat', 'FlameCat', 'Creature\\FlameCat', {'meta': 'flamecat.json', 'replace': CAT_ANIMATIONS}),
    ('models/flamecat', 'IceCat', 'Creature\\FlameCat',
     {'meta': 'flamecat.json', 'replace': CAT_ANIMATIONS, 'texture_dir': 'models/flamecat/ice'}),
    # The Ashfleet Deckhand: retail's Freehold Shipmate (its animations trimmed to a fighter's), meta data by hand
    ('models/freehold_shipmate', 'FreeholdShipmate', 'Creature\\FreeholdShipmate',
     {'meta': 'freehold_shipmate.json'}),
    # The Scorched Frostblood Vanquisher (a flying mount: BONEEEEESTO-'s reward): the user's melted Frostbrood
    # Vanquisher, its meta data by hand (embers an unlit additive layer), flight on 3.3.5a's Fly animations
    ('models/frostblood_vanquisher', 'FrostbloodVanquisher', 'Creature\\FrostbloodVanquisher',
     {'meta': 'frostblood_vanquisher.json', 'replace': VANQUISHER_ANIMATIONS, 'move_speeds': VANQUISHER_SPEEDS,
      'attachments': VANQUISHER_ATTACHMENTS}),
    # The Zereth Overseer (a flying mount, a GM's gift): retail's golden Progenitor bot, its meta data by hand (its
    # flame jets and sparkle additive, a reflection streak environment mapped), flight on 3.3.5a's Fly animations
    ('models/zereth_overseer', 'ZerethOverseer', 'Creature\\ZerethOverseer',
     {'meta': 'zereth_overseer.json', 'replace': ZERETH_ANIMATIONS, 'move_speeds': VANQUISHER_SPEEDS,
      'attachments': ZERETH_ATTACHMENTS}),
    # Arctic Ascension's Glacial Guardian: retail's primal ice elemental, its meta data by hand (its effect cards left
    # out: see the file)
    ('models/glacial_guardian', 'GlacialGuardian', 'Creature\\GlacialGuardian', {'meta': 'glacial_guardian.json'}),
]
# (retail glTF folder, Blizzard's 3.3.5a model, client path): character models given the Demon Hunter's
# animations (models/retarget_character.py)
# None now: written over Blizzard's own path they never won over Blizzard's patches in Data\\ (the game kept the old
# model), and the HD Night Elves (HD_CHARACTERS) carry the Demon Hunter's animations themselves.
CHARACTERS = []
# Races and sexes with retail's HD model (models/characters_hd/<race>_<sex>/, models/character_gltf_to_m2.py)
HD_CHARACTERS = [('BloodElf', 'Male'), ('BloodElf', 'Female'), ('Draenei', 'Male'), ('Draenei', 'Female'),
                 ('Dwarf', 'Male'), ('Dwarf', 'Female'), ('Gnome', 'Female'), ('Human', 'Male'), ('Human', 'Female'),
                 ('NightElf', 'Male'), ('NightElf', 'Female'), ('Orc', 'Male'), ('Orc', 'Female'), ('Scourge', 'Male'),
                 ('Scourge', 'Female'), ('Tauren', 'Male'), ('Tauren', 'Female'), ('Gnome', 'Male'), ('Troll', 'Male'),
                 ('Troll', 'Female'), ('VoidElf', 'Male'), ('VoidElf', 'Female')]
# Races Blizzard has no model of (the Void Elf, race 9): their model at the path the client builds from the race's
# file name (Character\\VoidElf\\Male\\VoidElfMale.m2), which nothing outranks; their textures in HD\\ as the model
# names them.
OWN_PATH_RACES = {'VoidElf'}
# (folder in models/morphs, model name): morph displays (patch_creatures.py: 90212 the Void Elf woman)
MORPHS = [('voidelf_female', 'VoidElfFemale')]
# Mount textures (mounts/<name>.png): in the model's folder, beside Blizzard's own, as a retextured display names them
# (patch_creatures.py's RETEXTURES): the Swift Phantom Stalker's body and saddle on the Swift Spectral Tiger.
MOUNT_TEXTURES = [('PhantomStalkerArmored', 'Creature\\SpectralTiger'),
                  ('PhantomStalkerSaddle', 'Creature\\SpectralTiger')]
DBCS = ['ChrClasses.dbc', 'CharBaseInfo.dbc', 'CharStartOutfit.dbc', 'Item.dbc', 'ItemDisplayInfo.dbc',
        'Spell.dbc', 'SpellIcon.dbc', 'SpellVisual.dbc', 'SpellVisualKit.dbc', 'SpellVisualEffectName.dbc',
        'SoundEntries.dbc', 'CreatureModelData.dbc', 'CreatureDisplayInfo.dbc', 'GameObjectDisplayInfo.dbc',
        'AnimationData.dbc', 'Talent.dbc', 'TalentTab.dbc', 'SpellChainEffects.dbc', 'CreatureDisplayInfoExtra.dbc',
        'ItemRandomSuffix.dbc', 'SpellItemEnchantment.dbc', 'CharHairGeosets.dbc', 'CharacterFacialHairStyles.dbc',
        'CharSections.dbc', 'ChrRaces.dbc', 'Faction.dbc', 'SkillRaceClassInfo.dbc', 'SkillLineAbility.dbc',
        'NameGen.dbc', 'EmotesTextSound.dbc', 'VocalUISounds.dbc', 'Achievement.dbc', 'Achievement_Category.dbc',
        'CharTitles.dbc', 'ItemSet.dbc', 'SpellCastTimes.dbc', 'LFGDungeons.dbc', 'DungeonEncounter.dbc',
        'AreaTable.dbc', 'SpellCategory.dbc', 'ItemExtendedCost.dbc', 'CurrencyTypes.dbc',
        'ItemSubClass.dbc', 'HelmetGeosetVisData.dbc']


def minimap_names():
    """{'azeroth\\map31_49.blp': '<md5>.blp'} from the client's md5translate.trs (cached in .cache)."""
    cache = HERE / '.cache' / 'md5translate.trs'
    if not cache.exists():
        import build_seething_grotto as grotto
        from mpq_fetch import RemoteMPQ
        data = next(d for d in (RemoteMPQ(a).read('textures\\Minimap\\md5translate.trs') for a in grotto.ARCHIVES)
                    if d)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
    names = {}
    for line in cache.read_bytes().decode('latin1').splitlines():
        if '\t' in line and not line.startswith('dir:'):
            plain, md5 = line.split('\t', 1)
            names[plain.strip().lower()] = md5.strip()
    return names


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dbc_dir = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for script in ('patch_hero_class.py', 'patch_items.py', 'patch_scaled_gear.py', 'patch_spells.py',
                       'patch_creatures.py', 'patch_characters.py', 'patch_void_elf.py', 'patch_achievements.py',
                       'patch_heroic_dungeons.py', 'patch_areas.py'):
            subprocess.run([sys.executable, str(HERE / script), str(dbc_dir), str(tmp / 'dbc')], check=True)
        # patch-enUS-4: the DBC tables, icons and UI; patch-5: spell effects and sounds; patch-6: models.
        entries = [(f'DBFilesClient\\{name}', (tmp / 'dbc' / name).read_bytes()) for name in DBCS]
        effects, models = [], []

        for source, base, name, folder in MODELS:
            wowexport_to_m2.convert(HERE / source, base, name, tmp / name, folder)
            for suffix in ('.m2', '00.skin', '.blp'):
                models.append((f'{folder}\\{name}{suffix}', (tmp / name / f'{name}{suffix}').read_bytes()))

        for source, name, folder, options in CREATURES:
            options = dict(options)
            meta = HERE / source / options.pop('meta', 'Metamorphosis.json')
            if 'texture_dir' in options:
                options['texture_dir'] = HERE / options['texture_dir']
            files = creature_gltf_to_m2.convert(HERE / source, meta, name, tmp / name, folder, **options)
            for f in files:
                models.append((f'{folder}\\{f}', (tmp / name / f).read_bytes()))

        for retail, model, path in CHARACTERS:
            models.append((path, retarget_character.build(HERE / retail, HERE / model)))
        # Retail's HD character models (models/character_gltf_to_m2.py's output, kept as built), at paths of their own
        # (Character\\<Race>\\<Sex>\\HD\\<Race><Sex>HD.m2): a file at Blizzard's path never won over Blizzard's
        # own patches in Data\\. patch_characters.py points the race's model rows there. They go in an archive of
        # their own, dist/patch-4.MPQ (installed as Data\\patch-4.MPQ).
        characters = []
        # Morphs: retail models converted as creatures (models/morphs/<folder>/, character_gltf_to_m2.py --morph):
        # Creature\\<name>\\, their textures in HD\\ (patch_creatures.py's displays name them)
        for source, name in MORPHS:
            for f in sorted((HERE / 'models' / 'morphs' / source).iterdir()):
                sub = '\\HD' if f.suffix == '.blp' else ''
                characters.append((f'Creature\\{name}{sub}\\{f.name}', f.read_bytes()))
        for race, sex in HD_CHARACTERS:
            source = HERE / 'models' / 'characters_hd' / f'{race.lower()}_{sex.lower()}'
            # The Progenitor's Guise's skinned pieces (progenitor_set.py), geosets of the model.
            dressed = dict(zip(('.m2', '.skin'), progenitor_set.dress_character(
                race, sex, (source / f'{race}{sex}.m2').read_bytes(), (source / f'{race}{sex}00.skin').read_bytes())))
            for f in sorted(source.iterdir()):
                data = dressed.get(f.suffix, f.read_bytes()) if f.suffix in ('.m2', '.skin') else f.read_bytes()
                if race in OWN_PATH_RACES and f.suffix in ('.m2', '.skin'):
                    characters.append((f'Character\\{race}\\{sex}\\{f.name}', data))
                    continue
                name = f.name.replace(f'{race}{sex}', f'{race}{sex}HD', 1) if f.suffix in ('.m2', '.skin') else f.name
                characters.append((f'Character\\{race}\\{sex}\\HD\\{name}', data))
        # Its hoods, shoulders and textures.
        models += progenitor_set.client_files(tmp / 'progenitor')
        # The Void Elf's underwear (models/make_void_underwear.py: the Blood Elf's cloth on its own skin), in HD\\
        # beside its skin (patch_void_elf.py's CharSections rows name them)
        for png in sorted((HERE / 'models' / 'voidelf_underwear').glob('*.png')):
            sex = 'Female' if 'Female' in png.stem else 'Male'
            with Image.open(png) as image:
                characters.append((f'Character\\VoidElf\\{sex}\\HD\\{png.stem}.blp', blp.encode(image.convert('RGBA'))))

        for name, folder in MOUNT_TEXTURES:
            with Image.open(HERE / 'mounts' / f'{name}.png') as image:
                models.append((f'{folder}\\{name}.blp', blp.encode_dxt(image)))

        for spec in patch_spells.EFFECTS.values():
            shape = spec.get('shape', 'weapon')
            make = {'weapon': spell_effects.weapon_trail, 'body': spell_effects.body_trail,
                    'ribbon': spell_effects.ribbon_trail,
                    'beam': spell_effects.beam, 'burst': spell_effects.ground_burst,
                    'zone': spell_effects.ground_zone, 'missile': spell_effects.exported_model,
                    'model': spell_effects.exported_model, 'mist': spell_effects.mist,
                    'spun': spell_effects.spun_model, 'retail': spell_effects.retail_effect,
                    'suite': suite_effect.suite_effect, 'recolor': spell_effects.recolored,
                    'wings': angel_wings.wings}[shape]
            textures = [HERE / 'spells' / f'{t}.png' if t else None for t in spec.get('textures', (spec['model'],))]
            options = dict(spec.get('options', {}))
            if 'spec' in options:                       # an Effect Suite design (spells/<folder>/<name>.json)
                options['spec'] = HERE / 'spells' / options['spec']
            if 'export' in options:
                exports = options['export']
                options['export'] = ([HERE / 'spells' / e for e in exports] if isinstance(exports, (list, tuple))
                                     else HERE / 'spells' / exports)
            files = make(*textures, tmp / 'effects', spec['model'], patch_spells.EFFECTS_DIR, **options)
            for f in files:
                effects.append((f'{patch_spells.EFFECTS_DIR}\\{f}', (tmp / 'effects' / f).read_bytes()))

        for spec in patch_spells.CHAIN_EFFECTS.values():
            with Image.open(HERE / 'spells' / f'{spec["texture"]}.png') as image:
                data = blp.encode(image.convert('RGBA'))
            effects.append((f'{patch_spells.EFFECTS_DIR}\\{spec["texture"]}.blp', data))

        for spec in patch_spells.SOUNDS.values():
            for name in spec['files']:
                data = (HERE / 'sounds' / f'{name}.wav').read_bytes()
                # A damaged file (bytes lost or added, e.g. to line-ending conversion) plays as static.
                if data[:4] != b'RIFF' or int.from_bytes(data[4:8], 'little') + 8 != len(data):
                    raise ValueError(f'sounds/{name}.wav: size does not match its RIFF header (damaged?)')
                effects.append((f'{patch_spells.SOUNDS_DIR}\\{name}.wav', data))

        # Edited map tiles (the Northshire drill yard) and Seething Grotto's map (build_seething_grotto.py: tiles,
        # WDT, WDL), at their client paths.
        for tile in sorted(f for f in (HERE / 'maps').rglob('*') if f.suffix.lower() in ('.adt', '.wdt', '.wdl')):
            models.append(('\\'.join(tile.relative_to(HERE / 'maps').parts), tile.read_bytes()))

        # Minimap tiles (minimap/<World>/mapX_Y.png or .blp, rendered in Noggit). The client finds a tile through
        # textures\\Minimap\\md5translate.trs (Azeroth\\map31_49.blp -> <md5>.blp), and Blizzard's list points many
        # ocean tiles, across every map, at one shared file. So each of our tiles goes in under the md5 of its own
        # data, and we ship the client's list with those lines changed (or added, for tiles it never had).
        tiles = sorted(f for f in (HERE / 'minimap').rglob('map*_*.*') if f.suffix.lower() in ('.png', '.blp'))
        if tiles:
            minimap_names()                                         # makes sure .cache holds the client's list
            ours = {}
            for tile in tiles:
                if tile.suffix.lower() == '.blp':
                    data = tile.read_bytes()
                else:
                    with Image.open(tile) as image:
                        data = blp.encode_dxt(blp.resize_straight(image.convert('RGBA'), (256, 256)))
                md5 = hashlib.md5(data).hexdigest() + '.blp'
                ours[f'{tile.parent.name}\\{tile.stem}.blp'] = md5
                if not any(name == f'textures\\Minimap\\{md5}' for name, _ in models):
                    models.append((f'textures\\Minimap\\{md5}', data))
            old = (HERE / '.cache' / 'md5translate.trs').read_bytes().decode('latin1').split('\r\n')
            known = {line.split('\t', 1)[0].lower() for line in old if '\t' in line}
            lower = {k.lower(): v for k, v in ours.items()}
            added = {k: v for k, v in ours.items() if k.lower() not in known}
            lines = []
            for line in old:
                plain = line.split('\t', 1)[0]
                if '\t' in line and plain.lower() in lower:
                    line = f'{plain}\t{lower[plain.lower()]}'
                lines.append(line)
                if line.startswith('dir: '):                       # tiles the client never had go under their map
                    world = line[5:].strip().lower()
                    for k in sorted(k for k in added if k.split('\\')[0].lower() == world):
                        lines.append(f'{k}\t{added.pop(k)}')
            if added:
                raise SystemExit(f'no dir: section in md5translate.trs for {sorted(added)[:3]}')
            models.append(('textures\\Minimap\\md5translate.trs', '\r\n'.join(lines).encode('latin1')))

        # Our NPCs' baked skins (bake_npc.py)
        for png in sorted((HERE / 'textures' / 'BakedNpcTextures').glob('*.png')):
            with Image.open(png) as image:
                models.append((f'Textures\\BakedNpcTextures\\{png.stem}.blp', blp.encode(image.convert('RGBA'))))

        for png in sorted((HERE / 'icons').glob('INV_*.png')) + sorted((HERE / 'icons' / 'spells').glob('*.png')):
            with Image.open(png) as image:
                entries.append((f'Interface\\Icons\\{png.stem}.blp', blp.encode(image)))

        scene_dir = tmp / 'login_scene'
        build_login_scene.build(scene_dir)
        for f in sorted(scene_dir.iterdir()):
            models.append((f'{build_login_scene.CLIENT_DIR}\\{f.name}', f.read_bytes()))

        for source in sorted((HERE / 'interface' / 'GlueXML').iterdir()):
            entries.append((f'Interface\\GlueXML\\{source.name}', source.read_bytes()))
        for png in sorted((HERE / 'interface' / 'art').glob('*.png')):
            with Image.open(png) as image:
                entries.append((f'Interface\\Glues\\Emberforge\\{png.stem}.blp', blp.encode(image)))
        # The spellbook's class tabs: the patched SpellBookFrame and its spell -> class table.
        for source in sorted((HERE / 'interface' / 'FrameXML').iterdir()):
            entries.append((f'Interface\\FrameXML\\{source.name}', source.read_bytes()))
        monk = {spell['id'] for spell in patch_spells.patch_monk.SPELLS} | {
            spell['id'] for spell in patch_spells.patch_talents.patch_monk_talents.HELPERS} | {
            spell_id for _, tree, _, first_rank, family in patch_spells.patch_talents.TREES
            if family == patch_spells.patch_monk.MONK_FAMILY
            for _, ranks in patch_spells.patch_talents.ranked(tree, first_rank) for spell_id in ranks}
        monk |= {spell_id for first, chain in patch_spells.RANK_CHAINS.items() if first in monk for spell_id in chain}
        own = {spell['id']: 'MONK' if spell['id'] in monk else 'DEMONHUNTER' for spell in patch_spells.SPELLS}
        own.update(patch_spells.patch_runes.SPELL_CLASSES)         # the abilities runes teach, their class's
        own.update(patch_spells.patch_player.SPELL_CLASSES)        # Wildcard's own abilities (Poisons: the Rogue's)
        for spell_id in patch_spells.patch_player.GENERAL_SPELLS:  # no class: the General tab
            own.pop(spell_id, None)
        spell_classes_lua = spell_classes.build(dbc_dir, own)
        entries.append(('Interface\\FrameXML\\EmberforgeSpellClasses.lua', spell_classes_lua.encode()))

        for name, files in (('patch-enUS-4.MPQ', entries), ('patch-5.MPQ', effects), ('patch-6.MPQ', models),
                            ('patch-4.MPQ', characters)):
            write_archive(HERE / 'dist' / name, files)


def write_archive(out, entries):
    """Pack entries into out, rewriting it only when its bytes change."""
    # A file several models share (the Firepit decals' textures) goes in once.
    entries = list(dict(entries).items())
    data = make_mpq.build(entries)
    out.parent.mkdir(exist_ok=True)
    unchanged = out.exists() and out.read_bytes() == data
    if not unchanged:
        out.write_bytes(data)
    print(f'{"Unchanged" if unchanged else "Wrote"} {out}: {len(entries)} files, {len(data):,} bytes')
    for name, file in entries:
        print(f'  {name} ({len(file):,} bytes)')


if __name__ == '__main__':
    main()
